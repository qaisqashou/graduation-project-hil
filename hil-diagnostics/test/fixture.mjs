import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { randomUUID } from 'node:crypto';
import { createCollector } from '../src/collector.mjs';
import { RunStore } from '../src/runStore.mjs';

export const key = 'local-test-reader-token-for-mocks-only';
export const origin = 'http://localhost:5173';
export const connection = randomUUID();
export function rx(seq, tMs = seq*500, mono = seq*500) {
  return {seq,mono,wall:Date.now(),connection,kind:'rx.telemetry',data:{line:JSON.stringify({
    t_ms:tMs,pm:1,ev1:1,ev2:0,evl:0,heater:0,flow1_hz:18.52,flow1_mode:'good'})}};
}
export function batch(run,events,head=events.at(-1),sent=head?.mono ?? 0) {
  return {run,events,head,sent,wall:Date.now(),connection,link:'CONNECTED'};
}
export async function bench(t, options={}) {
  const dir = await mkdtemp(join(tmpdir(),'aurelia-test-'));
  const store = new RunStore(dir, options.storeOptions);
  const c = await createCollector({dir,store,readerToken:key,producerPort:0,readerPort:0,
    origins:options.origins ?? [origin], now:options.now});
  t.after(async()=>{await c.close();await rm(dir,{recursive:true,force:true});});
  const send = (path,body,token,overrides={}) => fetch('http://127.0.0.1:'+c.producerPort+path,
    {method:'POST',headers:{origin,'Content-Type':'application/json',Authorization:'Bearer '+token,...overrides},
      body:JSON.stringify(body)});
  const get = (path,auth=key) => fetch('http://127.0.0.1:'+c.readerPort+path,{headers:{Authorization:'Bearer '+auth}});
  const pair = async()=> {
    const res=await send('/v1/pair',{code:c.newCode(),mode:'mock'});
    if(!res.ok) throw Error('Mock pairing failed: '+res.status);
    return res.json();
  };
  return {c,dir,send,get,pair};
}
