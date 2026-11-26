import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { z } from 'zod';
import { describeSignal, signalNames } from './signals.mjs';
import { dataRoot } from './paths.mjs';

const server = new McpServer({name:'aurelia-hil',version:'0.1.0'});
const port = z.coerce.number().int().min(1).max(65535).parse(process.env.HIL_READ_PORT ?? 43172);
const run = z.union([z.literal('active'),z.string().uuid()]).default('active');
const signal = z.enum(signalNames);
async function read(path, query = {}) {
  const key = process.env.HIL_READ_TOKEN || (await readFile(join(dataRoot(),'observer.key'),'utf8')).trim();
  const url = new URL(path, 'http://127.0.0.1:' + port);
  for (const [k,v] of Object.entries(query)) if (v !== undefined) url.searchParams.set(k,String(v));
  const response = await fetch(url,{headers:{Authorization:'Bearer '+key},redirect:'error',signal:AbortSignal.timeout(2500)});
  if (!response.ok) throw new Error('Reader returned '+response.status);
  return response.json();
}
function tool(name,description,inputSchema,fn) {
  server.registerTool(name,{description,inputSchema,annotations:{readOnlyHint:true,destructiveHint:false}},
    async args => {
      try {
        const data = await fn(args);
        return {content:[{type:'text',text:JSON.stringify(data)}],structuredContent:data};
      } catch {
        return {isError:true,content:[{type:'text',text:'Observation unavailable. Check the run, query bounds, local collector and observer credential.'}]};
      }
    });
}
tool('bench_status','Read collector, USB, producer, archive and frame health. recentRuns lists retained run IDs, including after capture stops.',{},() => read('/v1/status'));
tool('get_snapshot','Read the most recent frame with evidence source, age and availability.',
  {run, signals:z.array(signal).max(signalNames.length).optional()},args => read('/v1/runs/'+args.run+'/snapshot',{signals:args.signals?.join(',')}));
tool('describe_signal','Look up the selected signal route and physical measurement limits.',
  {signal},args => describeSignal(args.signal));
tool('read_window','Read up to 200 observations after a cursor or within a 60 second wall-clock interval.',
  {run,after:z.number().int().nonnegative().optional(),limit:z.number().int().min(1).max(200).optional(),
    kind:z.enum(['rx.telemetry','rx.invalid','tx.request','tx.written','tx.failed','context','gap','link']).optional(),
    signal:signal.optional(),from:z.number().nonnegative().optional(),to:z.number().nonnegative().optional()},
  ({run,...query}) => read('/v1/runs/'+run+'/events',query));
await server.connect(new StdioServerTransport());
