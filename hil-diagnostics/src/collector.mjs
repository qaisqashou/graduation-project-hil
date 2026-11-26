import http from 'node:http';
import { randomBytes, randomUUID, timingSafeEqual } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { z } from 'zod';
import { RunStore, kinds, idPattern } from './runStore.mjs';
import { signalNames } from './signals.mjs';
import { dataRoot } from './paths.mjs';

const uuid = z.string().regex(idPattern);
const clock = z.number().finite().nonnegative();
const line = z.object({ line: z.string().max(2048), truncated: z.boolean().optional(),
  id: z.number().int().optional(), source: z.string().max(64).optional(), reason: z.string().max(100).optional() });
const link = z.enum(['CONNECTED','DISCONNECTED','CONNECTING','ERROR']);
const event = z.object({ seq: z.number().int().positive().safe(), connection: z.union([uuid,z.literal('none')]),
  mono: clock, wall: clock, kind: z.enum(kinds.filter(k => k !== 'gap')),
  data: z.record(z.string().max(64), z.union([z.string().max(2048),z.number(),z.boolean(),z.null()])) })
  .refine(e => !/^(rx|tx)\./.test(e.kind) || line.safeParse(e.data).success);
const batchSchema = z.object({ run: uuid, connection: z.union([uuid,z.literal('none')]), sent: clock, wall: clock,
  link, events: z.array(event).max(32), head: event.nullable() })
  .refine(b => (!b.head || (b.head.kind === 'rx.telemetry' && b.head.mono <= b.sent)) &&
    b.events.every(e => e.mono <= b.sent));
const sha256 = z.string().regex(/^[a-f\d]{64}$/i);
const buildSchema = z.object({commit:z.string().regex(/^[a-f\d]{7,64}$/i).optional(),
  inoSha256:sha256.optional(), headerSha256:sha256.optional(), uploadDate:z.iso.date().optional()}).strict();
const pairSchema = z.object({code: z.string().max(128), mode: z.enum(['real_hil','mock']), build:buildSchema.optional()});
const equal = (a,b) => typeof a === 'string' && typeof b === 'string'
  && Buffer.byteLength(a) === Buffer.byteLength(b) && timingSafeEqual(Buffer.from(a), Buffer.from(b));
const token = () => randomBytes(32).toString('base64url');
const fail = (status,message) => Object.assign(new Error(message), {status});

async function jsonBody(req) {
  if (req.headers['content-type']?.split(';')[0] !== 'application/json') throw fail(415,'Expected JSON');
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > 512 * 1024) throw fail(413,'Batch too large');
    chunks.push(chunk);
  }
  try { return JSON.parse(Buffer.concat(chunks).toString()); }
  catch { throw fail(400,'Invalid JSON'); }
}

function listener(handler) {
  let started = Date.now(), count = 0;
  const server = http.createServer(async (req,res) => {
    res.setHeader('Content-Type','application/json');
    res.setHeader('Cache-Control','no-store');
    try {
      if (req.headers.host !== '127.0.0.1:' + server.address().port) throw fail(403,'Unexpected host');
      if (Date.now() - started >= 1000) { count = 0; started = Date.now(); }
      if (++count > 100) throw fail(429,'Rate limit');
      const data = await handler(req,new URL(req.url,'http://localhost'));
      res.end(JSON.stringify(data));
    } catch (err) {
      res.statusCode = err.status ?? (err instanceof z.ZodError ? 400 : 500);
      res.end(JSON.stringify({ error: res.statusCode === 500 ? 'Internal collector error' :
        err instanceof z.ZodError ? 'Invalid fields' : err.message }));
    }
  });
  server.requestTimeout = 5000;
  server.headersTimeout = 5000;
  return server;
}
const listen = (server,port) => new Promise((resolve,reject) => {
  server.once('error',reject).listen(port,'127.0.0.1',resolve);
});

export async function createCollector({dir, readerToken, producerPort = 43171, readerPort = 43172,
  origins = ['http://localhost:5173','http://127.0.0.1:5173','http://localhost:5174','http://127.0.0.1:5174'],
  store = new RunStore(dir), now = Date.now } = {}) {
  if (!readerToken || readerToken.length < 24) throw new Error('A strong reader credential is required');
  let ready = false;
  let code, codeUntil, session, pairing = false;
  function newCode() { code = randomBytes(12).toString('hex'); codeUntil = now()+600000; return code; }
  function expireSession() {
    if (session && now() >= session.until) { session = null; store.active = null; }
  }
  const producer = listener(async (req,url) => {
    if (!ready) throw fail(503,'Opening evidence store');
    expireSession();
    if (req.method !== 'POST' || !origins.includes(req.headers.origin)) throw fail(403,'Producer origin/method denied');
    if (url.pathname === '/v1/pair') {
      const body = pairSchema.parse(await jsonBody(req));
      if (!equal(body.code,code) || now() >= codeUntil) throw fail(401,'Pairing code unavailable');
      if (pairing) throw fail(409,'Another pairing is in progress');
      pairing = true;
      code = null;
      const run = randomUUID();
      try {
        await store.begin(run,body.mode,body.build);
        session = { token: token(), run, until: now()+4*3600000 };
        return {run, token: session.token};
      } finally { pairing = false; }
    }
    const owner = session;
    if (!owner || !equal(req.headers.authorization,'Bearer '+owner.token))
      throw fail(401,'Pair again with a new code');
    if (url.pathname === '/v1/end') {
      const {last} = z.object({last:z.number().int().nonnegative().safe()}).parse(await jsonBody(req));
      if (session !== owner) throw fail(403,'Session changed');
      const run = store.runs.get(owner.run);
      if (last > run.high) {
        run.missing.push([run.high + 1,last]);
        store.record(run,{mode:run.mode,kind:'gap',seq:last,cursor:run.cursor+1,received:Date.now(),
          connection:run.connection,data:{from:run.high+1,to:last,terminal:true}});
      }
      session = null;
      store.active = null;
      return {ended:true};
    }
    if (url.pathname !== '/v1/events') throw fail(404,'Unknown producer endpoint');
    const batch = batchSchema.parse(await jsonBody(req));
    if (session !== owner || batch.run !== owner.run) throw fail(403,'Run mismatch');
    return store.ingest(batch);
  });
  const reader = listener(async (req,url) => {
    if (!ready) throw fail(503,'Opening evidence store');
    if (req.method !== 'GET' || req.headers.origin) throw fail(403,'Local read client required');
    if (!equal(req.headers.authorization,'Bearer '+readerToken)) throw fail(401,'Invalid read credential');
    expireSession();
    if (url.pathname === '/v1/status') return {...store.status(), recentRuns:[...store.runs.values()].reverse()
      .map(run => ({run:run.id, mode:run.mode, through:run.cursor, active:run.id === store.active}))};
    if (url.pathname === '/v1/runs') return {runs:[...store.runs.keys()]};
    const match = /^\/v1\/runs\/(active|[a-f0-9-]{36})\/(snapshot|events)$/.exec(url.pathname);
    if (!match) throw fail(404,'Unknown read endpoint');
    const id = match[1] === 'active' ? store.active : match[1];
    if (!id) return store.status();
    if (!store.runs.has(id)) throw fail(404,'Unknown run');
    const query = Object.fromEntries(url.searchParams);
    if (match[2] === 'snapshot') {
      const names = query.signals ? z.array(z.enum(signalNames)).max(signalNames.length).parse(query.signals.split(',')) : undefined;
      return store.snapshot(id,names);
    }
    const params = z.object({ after:z.coerce.number().int().nonnegative().optional(),
      limit:z.coerce.number().int().min(1).max(200).optional(), kind:z.enum(kinds).optional(),
      signal:z.enum(signalNames).optional(), from:z.coerce.number().nonnegative().optional(),
      to:z.coerce.number().nonnegative().optional() }).strict().parse(query);
    if ((params.from !== undefined || params.to !== undefined) &&
        !(params.to >= params.from && params.to-params.from <= 60000)) throw fail(400,'Window must be 0–60 seconds');
    return store.window(id,params);
  });
  // First claim both endpoints. A second launch must not repair the active writer's files.
  try {
    await listen(producer,producerPort);
    await listen(reader,readerPort);
    await store.open();
    ready = true;
  }
  catch (err) { producer.close(); reader.close(); throw err; }
  return { store, newCode, producerPort: producer.address().port, readerPort: reader.address().port,
    async close() {
      await Promise.all([producer,reader].map(s => new Promise(resolve => { s.close(resolve); s.closeAllConnections(); })));
      await store.writer;
    } };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const root = dataRoot();
  await mkdir(root,{recursive:true,mode:0o700});
  const readKey = join(root,'observer.key');
  try { await writeFile(readKey,token(),{flag:'wx',mode:0o600}); }
  catch (err) { if (err.code !== 'EEXIST') throw err; }
  const collector = await createCollector({dir:join(root,'runs'),
    readerToken:process.env.HIL_READ_TOKEN || (await readFile(readKey,'utf8')).trim()});
  const printCode = () => console.log('Pair this dashboard within 10 minutes:',collector.newCode());
  console.log('Loopback collector ready. Press Enter for a new pairing code. Ctrl+C exits.');
  printCode();
  process.stdin.on('data',printCode);
  process.once('SIGINT', async () => { process.stdin.pause(); await collector.close(); process.exit(0); });
}
