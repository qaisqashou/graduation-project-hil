import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium } from 'playwright';
import { createServer } from '../../hil-dashboard/node_modules/vite/dist/node/index.js';
import { bench } from './fixture.mjs';

const root = fileURLToPath(new URL('../../hil-dashboard/',import.meta.url));
const frames = (await readFile(new URL('./fixtures/g1-serial.ndjson',import.meta.url),'utf8')).trim().split('\n').map(JSON.parse);

async function setup(t) {
  const origins = [];
  const b = await bench(t,{origins});
  const vite = await createServer({root,logLevel:'error',server:{host:'127.0.0.1',port:0,
    proxy:{'/hil-observe/':{target:'http://127.0.0.1:'+b.c.producerPort,changeOrigin:true,
      rewrite:path=>path.replace(/^\/hil-observe/,'')}}}});
  await vite.listen();
  const url='http://127.0.0.1:'+vite.httpServer.address().port;
  origins.push(url);
  t.after(()=>vite.close());
  const browser=await chromium.launch({headless:true,
    ...(process.env.HIL_BROWSER_CHANNEL ? {channel:process.env.HIL_BROWSER_CHANNEL} :
      process.platform==='win32' ? {channel:'msedge'} : {})});
  t.after(()=>browser.close());
  return {...b,browser,url};
}

async function dashboard(browser,url,controlled) {
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  page.setDefaultTimeout(8000);
  await page.addInitScript(()=>{
    const mock = window.usb = {opens:0,writes:[],asks:0};
    Object.defineProperty(navigator,'serial',{value:{requestPort:async()=>{
      mock.asks++;
      const stream = () => new ReadableStream({start(controller){
        mock.receive=str=>controller.enqueue(new TextEncoder().encode(str));
        mock.readError=()=>{controller.error(new Error('Mock recoverable read error')); readable=stream();};
      }});
      let readable=stream();
      return {
        open:async()=>{mock.opens++;},
        get readable(){return readable;},
        writable:new WritableStream({write(bytes){
          if(mock.failWrite) throw Error('Mock writer failure');
          mock.writes.push({line:new TextDecoder().decode(bytes),at:Date.now()});
        }}),
        close:async()=>{},
      };
    }}});
  });
  if(controlled) {
    await page.clock.install({time:new Date(2026,0,1)});
    await page.clock.pauseAt(new Date(2026,0,1,0,0,1));
  }
  await page.goto(url,{waitUntil:'networkidle'});
  return page;
}
const nav = (page,name)=>page.getByRole('link',{name,exact:true}).click({force:true});
async function pair(page,code,commit) {
  await nav(page,'AI Diagnostics');
  await page.getByLabel('Collector pairing code').fill(code);
  await page.getByLabel('Run mode').selectOption('mock');
  if(commit) {
    await page.getByText('Firmware upload record (optional)').click();
    await page.getByLabel('Git commit').fill(commit);
  }
  await page.getByRole('button',{name:'Start observation'}).click({force:true});
  await page.getByRole('button',{name:'Stop observation'}).waitFor();
  await nav(page,'Overview');
}
async function emit(page,t,active) {
  const json=JSON.stringify({...frames[active?1:0],t_ms:t})+'\n';
  await page.evaluate(text=>{
    window.usb.receive(text.slice(0,7));
    window.usb.receive(text.slice(7));
  },json);
}
async function until(fn,ms=5000) {
  const end=performance.now()+ms;
  do {if(await fn()) return; await delay(20);} while(performance.now()<end);
  throw Error('Observation deadline elapsed');
}

test('identical timed G1 brew TX, keepalives, flow cutoff and Stop with five observer conditions',async t=>{
  const {browser,url}=await setup(t);
  let baseline;
  for(const mode of ['disabled','enabled','stopped','disk-full','slow']) {
    const page=await dashboard(browser,url,true);
    try {
      if(mode!=='disabled') {
        await page.route(/\/hil-observe\/v1\/pair$/,route=>route.fulfill({json:{run:'mock-controlled',token:'mock'}}));
        await page.route(/\/hil-observe\/v1\/events$/,async route=>{
          if(mode==='stopped') return route.abort();
          if(mode==='slow') return; // Hold the observer request until timeout or tab close.
          return route.fulfill({json:{state:'fresh',archive:mode==='disk-full'?'unarchived (ENOSPC)':'ok'}});
        });
        await pair(page,'test-only');
      }
      await page.getByTitle('Connect serial').click({force:true});
      await emit(page,500,false);
      await page.getByText('TEMPERATURE SENSOR',{exact:false}).first().click({force:true});
      await page.getByText('WATER LEVEL',{exact:false}).first().click({force:true});
      await nav(page,'Interactive');
      // Exercise the actual React button handler while the virtual animation clock is paused.
      await page.getByTitle('G1 Double').dispatchEvent('click');
      for(let i=0;i<20;i++) {
        await page.clock.runFor(500);
        await emit(page,1000+i*500,i<18);
        await until(async()=>await page.evaluate(()=>window.usb.writes.filter(x=>x.line.includes('keepalive')).length)>=i+2);
      }
      const trace=await page.evaluate(()=>({opens:window.usb.opens,asks:window.usb.asks,writes:window.usb.writes}));
      const commands=trace.writes.map(x=>JSON.parse(x.line));
      assert.equal(trace.opens,1);assert.equal(trace.asks,1);
      assert.ok(commands.some(x=>x.cmd==='btn_press' && x.btn_index===1),JSON.stringify(commands));
      assert.ok(commands.some(x=>x.cmd==='set_flow1' && x.value==='good'));
      const stop=commands.findIndex(x=>x.cmd==='btn_press' && x.btn_index===4);
      assert.ok(stop>0);assert.deepEqual(commands[stop-1],{cmd:'set_flow1',value:'no_flow'});
      const beats=trace.writes.filter(x=>x.line.includes('flow_keepalive')).map(x=>x.at);
      const intervals=beats.slice(1).map((x,i)=>x-beats[i]);
      assert.equal(Math.max(...intervals),500);
      const actual={lines:trace.writes.map(x=>x.line),intervals};
      if(!baseline) baseline=actual;
      else assert.deepEqual(actual,baseline,mode+' altered USB traffic');
    } finally {await page.close();}
  }
});

test('live browser through proxy to query, wall-clock latency, reconnect and observer-only stop',async t=>{
  const {browser,url,c,get}=await setup(t);
  const page=await dashboard(browser,url,false);
  await pair(page,c.newCode());
  await page.getByTitle('Connect serial').click({force:true});
  const samples=[];
  const count=100;
  for(let i=1;i<=count;i++) {
    if(i===51) await page.evaluate(()=>{
      window.loadTimer=setInterval(()=>{
        const end=performance.now()+25;
        while(performance.now()<end) { /* Occupy the mock dashboard's main thread. */ }
      },100);
    });
    const start=Date.now();
    await emit(page,i*500,false);
    let observed;
    try {
      await until(async()=>{
        observed=await (await get('/v1/runs/active/snapshot?signals=pm')).json();
        return observed.deviceMs===i*500 && observed.state==='fresh';
      });
    } catch (error) {
      throw new Error('Frame '+i+' failed to become fresh. Last reader reply: '+JSON.stringify(observed),{cause:error});
    }
    samples.push(Date.now()-start);
    await delay(Math.max(0,500-(Date.now()-start)));
  }
  await page.evaluate(()=>clearInterval(window.loadTimer));
  await page.evaluate(()=>window.usb.receive('bad frame\n'));
  await until(async()=>c.store.window(c.store.active,{kind:'rx.invalid'}).events.length>0);
  const run=c.store.active;
  const first=c.store.status().connection;
  const beats=await page.evaluate(()=>window.usb.writes.filter(x=>x.line.includes('keepalive')).map(x=>x.at));
  assert.equal(beats.length,count);
  const worst=Math.max(...beats.slice(1).map((x,i)=>x-beats[i]));
  const p95=samples.sort((a,b)=>a-b)[Math.ceil(samples.length*.95)-1];
  t.diagnostic(count+' x 500 ms mock frames (last 50 with 25 ms/100 ms synthetic UI load), wall clock: p50 '+samples[Math.ceil(count*.50)-1]+' ms, p95 '+p95+' ms, max '+samples.at(-1)+' ms emit-to-reader; maximum keepalive gap '+worst+' ms');
  assert.ok(p95<1000);assert.ok(worst<2000);
  await page.getByTitle('Disconnect serial').click({force:true});
  await until(async()=>c.store.status().serial==='DISCONNECTED');
  await page.getByTitle('Connect serial').click({force:true});
  await emit(page,10,false);
  await until(async()=>c.store.status().deviceMs===10 && c.store.status().connection!==first);
  await nav(page,'AI Diagnostics');
  await page.getByRole('button',{name:'Stop observation'}).click({force:true});
  await until(async()=>c.store.active===null);
  await page.getByText('Last observed run').waitFor();
  assert.ok((await page.getByText('Last observed run').textContent()).includes(run));
  assert.equal(await page.evaluate(()=>window.usb.opens),2);
  await emit(page,510,false);
  assert.ok(c.store.window(run,{kind:'tx.written'}).events.length>=20);
  await page.close();
});

test('resumed telemetry on the same mock USB port exposes fresh evidence alongside the dashboard error',async t=>{
  const {browser,url,c}=await setup(t);
  const page=await dashboard(browser,url,false);
  await pair(page,c.newCode(),'abcdef1');
  assert.deepEqual(c.store.status().firmwareClaim,{commit:'abcdef1',confidence:'operator-declared'});
  await page.getByTitle('Connect serial').click({force:true});
  await emit(page,500,false);
  await until(async()=>c.store.status().state==='fresh');
  const connection=c.store.status().connection;
  await page.evaluate(()=>window.usb.readError());
  await until(async()=>c.store.status().serial==='ERROR');
  await until(async()=>c.store.status().frameState==='stale');
  const writes=await page.evaluate(()=>window.usb.writes.length);
  await emit(page,4000,false);
  await until(async()=>c.store.status().deviceMs===4000);
  const snapshot=c.store.snapshot(c.store.active,['pm']);
  assert.equal(snapshot.serial,'ERROR');
  assert.equal(snapshot.state,'stale');
  assert.equal(snapshot.signals.pm.quality,'fresh');
  assert.equal(snapshot.connection,connection);
  await nav(page,'AI Diagnostics');
  await page.getByText(/Keepalives may have stopped/).waitFor();
  assert.equal(await page.evaluate(()=>window.usb.writes.length),writes);
  assert.equal(await page.evaluate(()=>window.usb.opens),1);
  await page.close();
});

test('skipped and rejected writes stay distinct from success; closing the tab expires live evidence',async t=>{
  const {browser,url,c}=await setup(t);
  const page=await dashboard(browser,url,false);
  await pair(page,c.newCode());
  const temp=page.getByText('TEMPERATURE SENSOR',{exact:false}).first();
  await temp.click({force:true});
  const failed=()=>c.store.window(c.store.active,{kind:'tx.failed'}).events;
  await until(async()=>failed().length===1);
  assert.match(failed()[0].data.reason,/unavailable/);
  await page.getByTitle('Connect serial').click({force:true});
  await emit(page,500,false);
  await until(async()=>c.store.status().state==='fresh');
  await page.evaluate(()=>{window.usb.failWrite=true;});
  await temp.click({force:true});
  await until(async()=>failed().length===2);
  const problem=failed()[1];
  assert.equal(problem.data.source,'overview');
  assert.equal(c.store.window(c.store.active,{kind:'tx.written'}).events.some(row=>row.data.id===problem.data.id),false);
  await page.close();
  await until(async()=>c.store.status().producer==='stale');
  assert.equal(c.store.status().state,'stale');
});
