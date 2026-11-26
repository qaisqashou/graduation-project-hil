import test from 'node:test';
import assert from 'node:assert/strict';
import { LiveMirror } from './liveMirror.js';

test('ring is bounded while delivery stalls, newest snapshot precedes backfill, never overlaps delivery',async t=>{
  let now=0,release;
  const batches=[];
  const mirror=new LiveMirror({mono:()=>now,uuid:()=>'USB-A',request:async(path,opt)=>{
    if(path.endsWith('/pair')) return Response.json({run:'run',token:'token'});
    batches.push(JSON.parse(opt.body));
    if(batches.length===1) await new Promise(resolve=>{release=resolve;});
    return Response.json({state:'fresh'});
  }});
  await mirror.start('code','mock');
  clearInterval(mirror.session.timer);
  t.after(()=>clearInterval(mirror.session?.timer));
  mirror.observe('link',{state:'CONNECTED'});
  const first=mirror.flush();
  for(let i=0;i<400;i++) {now++;mirror.observe('rx.telemetry',{line:String(i)});}
  await mirror.flush();
  assert.equal(batches.length,1);
  assert.equal(mirror.session.queue.length,256);
  release();await first;
  await mirror.flush();
  assert.equal(batches[1].events.length,32);
  assert.equal(batches[1].head.data.line,'399');
  assert.ok(batches[1].events[0].seq>100);
  assert.equal(mirror.health.state,'paired');
});

test('failed forwarding retries only observation copies; oversized input and faults are bounded',async()=>{
  let now=0;
  const mirror=new LiveMirror({mono:()=>now,request:async path=>{
    if(path.endsWith('/pair')) return Response.json({run:'r',token:'t'});
    throw Error('collector stopped');
  }});
  await mirror.start('code');
  clearInterval(mirror.session.timer);
  mirror.observe('rx.invalid',{line:'a'.repeat(4096)});
  await mirror.flush();now+=1000;await mirror.flush();
  assert.equal(mirror.health.state,'offline');
  assert.equal(mirror.session.queue.at(-1).data.line.length,2048);
  assert.equal(mirror.session.queue.at(-1).data.truncated,true);
  assert.doesNotThrow(()=>mirror.observe('rx.invalid',{get line(){throw Error('copy failed');}}));
});
