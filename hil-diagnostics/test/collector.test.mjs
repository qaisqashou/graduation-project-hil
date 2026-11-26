import test from 'node:test';
import assert from 'node:assert/strict';
import { appendFile, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { bench, rx, batch, key, origin, connection } from './fixture.mjs';
import { RunStore } from '../src/runStore.mjs';
import { randomUUID } from 'node:crypto';
import http from 'node:http';
import { createCollector } from '../src/collector.mjs';
import { LiveMirror } from '../../hil-dashboard/src/diagnostics/liveMirror.js';

test('one-use producer pairing, separate listeners, host/origin/method checks and query limits',async t=>{
  const {c,get,send,pair}=await bench(t);
  assert.equal((await (await get('/v1/status')).json()).state,'no_active_run');
  const code=c.newCode();
  const payload={code,mode:'mock'};
  assert.equal((await send('/v1/pair',payload,'',{origin:'http://other.test'})).status,403);
  const wrongHost = await new Promise((resolve,reject) => {
    http.get({host:'127.0.0.1',port:c.readerPort,path:'/v1/status',headers:{host:'other.test'}},res=>{
      res.resume();
      resolve(res.statusCode);
    }).on('error',reject);
  });
  assert.equal(wrongHost,403);
  assert.equal((await send('/v1/pair',payload)).status,200);
  assert.equal((await send('/v1/pair',payload)).status,401);
  const {run,token}=await pair();
  assert.equal((await get('/v1/status',token)).status,401);
  assert.equal((await send('/v1/events',batch(run,[rx(1)]),key)).status,401);
  assert.equal((await send('/v1/events',batch(randomUUID(),[rx(1)]),token)).status,403);
  assert.equal((await send('/v1/events',{run},token)).status,400);
  assert.equal((await send('/v1/events',{padding:'x'.repeat(525000)},token)).status,413);
  assert.equal((await get('/v1/runs/active/events?limit=201')).status,400);
  assert.equal((await get('/v1/runs/active/events?from=0&to=60001')).status,400);
  assert.equal((await get('/v1/runs/active/snapshot?signals=constructor')).status,400);
  assert.equal((await fetch('http://127.0.0.1:'+c.readerPort+'/v1/events',{method:'POST'})).status,403);
  assert.equal((await fetch('http://127.0.0.1:'+c.readerPort+'/v1/status',{headers:{origin,Authorization:'Bearer '+key}})).status,403);
});

test('freshness, unavailable channels, producer-only heartbeat, invalid/late data and closed browser', async t=>{
  let clock=100;
  const {get,send,pair}=await bench(t,{storeOptions:{mono:()=>clock}});
  const {run,token}=await pair();
  const frame=rx(1);
  const post=async b=>{assert.equal((await send('/v1/events',b,token)).status,200);};
  const snapshot=async()=> (await get('/v1/runs/active/snapshot')).json();
  await post(batch(run,[frame]));
  let s=await snapshot();
  assert.equal(s.signals.ev1.value,1);assert.equal(s.state,'fresh');
  assert.equal(s.signals.evhw.quality,'unknown');assert.equal(s.signals.heater.value,null);
  assert.equal(s.signals.heater.quality,'unwired');assert.equal(s.signals.flow1_hz.origin,'Mega pulse generator');
  clock+=2200;
  await post(batch(run,[{...rx(2),kind:'rx.invalid',data:{line:'oops'}}],frame,2700));
  s=await snapshot();
  assert.equal(s.producer,'online');assert.equal(s.state,'stale');assert.equal(s.evidenceSeq,1);
  await post(batch(run,[frame],frame,500));
  assert.equal((await snapshot()).state,'stale');
  clock+=2100;
  assert.equal((await snapshot()).producer,'stale');
  const delayed=batch(run,[rx(3)],rx(3),3000);
  delayed.wall-=6000;
  await post(delayed);
  assert.equal((await snapshot()).state,'stale');
  await post({...batch(run,[],null,4000),link:'DISCONNECTED'});
  assert.equal((await snapshot()).frameAgeMs,null);
});

test('pair code and four-hour producer expiry reject at the boundary and preserve the last run',async t=>{
  let now=0;
  const {c,send,get,pair}=await bench(t,{now:()=>now});
  const code=c.newCode();
  now=600000;
  assert.equal((await send('/v1/pair',{code,mode:'mock'})).status,401);
  const {run,token}=await pair();
  now+=4*3600000-1;
  assert.equal((await send('/v1/events',batch(run,[rx(1)]),token)).status,200);
  now++;
  assert.equal((await send('/v1/events',batch(run,[rx(2)]),token)).status,401);
  const status=await (await get('/v1/status')).json();
  assert.equal(status.state,'no_active_run');
  assert.deepEqual(status.recentRuns,[{run,mode:'mock',through:1,active:false}]);
});

test('historical retries fill gaps once, preserve uptime boundaries, recover NDJSON after torn last line',async t=>{
  const {dir,c,get,send,pair}=await bench(t);
  const {run,token}=await pair();
  for(const events of [[rx(1),rx(3)],[rx(2),rx(3)],[rx(4,12)],[{...rx(5),connection:randomUUID()}]]) {
    await send('/v1/events',batch(run,events),token);
  }
  let s=await (await get('/v1/runs/active/events')).json();
  assert.equal(s.events.filter(e=>e.kind==='rx.telemetry').length,5);
  assert.deepEqual(s.events.find(e=>e.kind==='gap').data,{from:2,to:2});
  assert.deepEqual(s.missing,[]);
  assert.deepEqual(s.events.filter(e=>[1,4,5].includes(e.seq)).map(e=>e.timingSegment),[1,2,3]);
  const page=await (await get('/v1/runs/active/events?after=2&limit=1&signal=ev1')).json();
  assert.equal(page.events.length,1);assert.ok(page.next>2);
  await c.store.writer;
  const path=join(dir,run+'.ndjson');
  await appendFile(path,'{"incomplete"');
  const recovered=await new RunStore(dir).open();
  assert.deepEqual(recovered.recoveryWarnings,[run]);
  assert.equal(recovered.status().state,'no_active_run');
  assert.equal(recovered.window(run).events.length,s.events.length);
  assert.equal(recovered.status(run).state,'stale');
  assert.ok((await readFile(path,'utf8')).endsWith('{"incomplete"'));
  recovered.ingest(batch(run,[rx(2)]));
  assert.equal(recovered.window(run).events.length,s.events.length);
});

test('disk-full failure preserves online queries, reports unarchived evidence and bounded window',async t=>{
  const {c,pair}=await bench(t,{storeOptions:{append:async()=>{throw Object.assign(new Error(),{code:'ENOSPC'});}}});
  const {run}=await pair();
  for(let i=1;i<=2055;i++) c.store.ingest(batch(run,[rx(i)]));
  await c.store.writer;
  const s=c.store.snapshot(run,['pm']);
  assert.equal(s.state,'fresh'); assert.match(s.archive,/unarchived/);
  assert.equal(s.signals.pm.value,1);assert.equal(c.store.window(run).truncated,true);
  assert.equal(c.store.window(run).firstAvailable,8);
});

test('terminal loss and USB disconnect have explicit evidence and stale historical state',async t=>{
  const {c,send,pair}=await bench(t);
  const {run,token}=await pair();
  await send('/v1/events',batch(run,[rx(1)]),token);
  await send('/v1/end',{last:6},token);
  assert.equal(c.store.active,null);
  assert.deepEqual(c.store.window(run).missing,[[2,6]]);
  assert.equal((await send('/v1/events',batch(run,[],null,2500),token)).status,401);
  assert.equal(c.store.status(run).connection,connection);
});

test('explicit 32-bit uptime rollover and stale envelope cannot revive or rewind newer USB evidence',async t=>{
  const {c,pair}=await bench(t);
  const {run}=await pair();
  const before=rx(1,4294967290);
  const after=rx(2,4);
  c.store.ingest(batch(run,[before]));
  c.store.ingest(batch(run,[after]));
  c.store.ingest(batch(run,[before]));
  const snap=c.store.snapshot(run,['heater','pm']);
  assert.equal(snap.timingSegment,2);
  assert.equal(snap.evidenceSeq,2);
  assert.equal(snap.deviceMs,4);
  assert.equal(snap.signals.heater.value,null);
});

test('a thirteenth pairing is refused and leaves all original evidence and the active producer intact',async t=>{
  const {c,pair,dir,send}=await bench(t);
  const {run}=await (await send('/v1/pair',{code:c.newCode(),mode:'real_hil'})).json();
  c.store.ingest(batch(run,[rx(1)]));
  await c.store.writer;
  const file=join(dir,run+'.ndjson');
  const original=await readFile(file);
  let active;
  for(let i=1;i<12;i++) active=await pair();
  const denied=await send('/v1/pair',{code:c.newCode(),mode:'mock'});
  assert.equal(denied.status,409);
  assert.match((await denied.json()).error,/12 runs/);
  assert.equal((await send('/v1/events',batch(active.run,[rx(1)]),active.token)).status,200);
  await c.store.writer;
  assert.deepEqual(await readFile(file),original);
  const recovered=await new RunStore(dir).open();
  assert.equal(recovered.runs.size,12);
  await assert.rejects(recovered.begin(randomUUID(),'mock'),/12 runs/);
});

test('rollover keeps cursor order and operator-declared build after restart, with a bounded total quota',async t=>{
  const {c,dir,get,send}=await bench(t,{storeOptions:{partBytes:1100,maxParts:3}});
  const build={commit:'abcdef1',inoSha256:'1'.repeat(64),headerSha256:'2'.repeat(64),uploadDate:'2026-11-24'};
  const {run,token}=await (await send('/v1/pair',{code:c.newCode(),mode:'mock',build})).json();
  for(let seq=1;seq<=12;seq++) c.store.ingest(batch(run,[rx(seq)]));
  await c.store.writer;
  const status=c.store.status();
  assert.equal(status.archivePart,3);
  assert.match(status.archive,/unarchived from cursor/);
  assert.equal(status.evidenceSeq,12);
  await send('/v1/end',{last:12},token);
  const ended=await (await get('/v1/status')).json();
  assert.equal(ended.recentRuns[0].run,run);
  assert.equal(ended.state,'no_active_run');
  const reopened=await new RunStore(dir).open();
  assert.deepEqual(reopened.status(run).firmwareClaim,{...build,confidence:'operator-declared'});
  const saved=reopened.window(run).events;
  assert.ok(saved.length>=3 && saved.length<12);
  assert.deepEqual(saved.map(e=>e.seq),saved.map((_,i)=>i+1));
  assert.equal(reopened.status(run).state,'stale');
});

test('pre-audit headerless archives remain queryable without a build claim or a rewrite',async t=>{
  const {dir}=await bench(t);
  const id=randomUUID(), file=join(dir,id+'.ndjson');
  const old=JSON.stringify({...rx(1),cursor:1,mode:'real_hil',received:1234})+'\n';
  await appendFile(file,old);
  const reopened=await new RunStore(dir).open();
  assert.equal(reopened.status(id).mode,'real_hil');
  assert.equal(reopened.status(id).firmwareClaim,null);
  assert.equal(reopened.window(id).events[0].seq,1);
  assert.equal(await readFile(file,'utf8'),old);
});

test('second launch cannot touch the live archive; collector stop and restart require a new pairing',async t=>{
  const {c,dir}=await bench(t);
  let opened=false;
  await assert.rejects(createCollector({dir,readerToken:key,producerPort:c.producerPort,readerPort:0,
    store:{open:async()=>{opened=true;}}}),{code:'EADDRINUSE'});
  assert.equal(opened,false);
  const address='http://127.0.0.1:'+c.producerPort;
  const mirror=new LiveMirror({request:(path,opt)=>fetch(address+path.replace('/hil-observe',''),
    {...opt,headers:{...opt.headers,origin}})});
  await mirror.start(c.newCode(),'mock');
  clearInterval(mirror.session.timer);
  const old=mirror.session.run;
  mirror.observe('link',{state:'CONNECTED'});
  mirror.observe('rx.telemetry',rx(1).data);
  await mirror.flush();
  assert.equal(c.store.snapshot(old).state,'fresh');
  await c.close();
  mirror.observe('rx.telemetry',rx(2).data);
  await mirror.flush();
  assert.equal(mirror.health.state,'offline');
  const restored=await createCollector({dir,readerToken:key,producerPort:c.producerPort,readerPort:0,origins:[origin]});
  try {
    assert.equal(restored.store.status().state,'no_active_run');
    assert.equal(restored.store.status(old).state,'stale');
    await mirror.stop();
    await mirror.start(restored.newCode(),'mock');
    clearInterval(mirror.session.timer);
    mirror.observe('rx.telemetry',rx(3).data);
    await mirror.flush();
    assert.equal(restored.store.status().deviceMs,1500);
    assert.notEqual(restored.store.active,old);
    await mirror.stop();
  } finally {
    clearInterval(mirror.session?.timer);
    await restored.close();
  }
});
