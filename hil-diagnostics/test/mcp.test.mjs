import test from 'node:test';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import { bench,batch,rx,key } from './fixture.mjs';

test('stdio discovery, source lookup, two advancing snapshots and bounded read-only queries',async t=>{
  const {c,send,pair}=await bench(t);
  const client=new Client({name:'hil-test',version:'1'});
  await client.connect(new StdioClientTransport({command:process.execPath,
    args:[fileURLToPath(new URL('../src/mcp.mjs',import.meta.url))],
    env:{HIL_READ_PORT:String(c.readerPort),HIL_READ_TOKEN:key}}));
  t.after(()=>client.close());
  const names=(await client.listTools()).tools;
  assert.ok(names.every(x=>x.annotations.readOnlyHint && !x.annotations.destructiveHint));
  assert.deepEqual(names.map(x=>x.name).sort(),['bench_status','describe_signal','get_snapshot','read_window']);
  const invoke=async(name,args={})=>(await client.callTool({name,arguments:args})).structuredContent;
  assert.equal((await invoke('bench_status')).state,'no_active_run');
  assert.equal((await invoke('describe_signal',{signal:'heater'})).origin,'unwired');
  const {run,token}=await pair();
  for(const seq of [1,2]) {
    await send('/v1/events',batch(run,[rx(seq)]),token);
    const data=await invoke('get_snapshot',{signals:['pm','flow1_hz']});
    assert.equal(data.evidenceSeq,seq);assert.equal(data.signals.pm.value,1);
  }
  assert.equal((await invoke('read_window',{after:0,limit:1})).events.length,1);
  const bad=await client.callTool({name:'read_window',arguments:{limit:201}});
  assert.equal(bad.isError,true);
  await send('/v1/end',{last:2},token);
  const ended=await invoke('bench_status');
  assert.equal(ended.state,'no_active_run');
  assert.equal(ended.recentRuns[0].run,run);
  assert.equal((await invoke('read_window',{run:ended.recentRuns[0].run})).events.length,2);
});
