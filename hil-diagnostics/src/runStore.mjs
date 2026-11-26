import { mkdir, readdir, stat, readFile, appendFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { parseTelemetry } from '../../hil-dashboard/src/domain/serialProtocol.js';
import { describeSignal, signalNames } from './signals.mjs';

export const idPattern = /^[a-f0-9-]{36}$/;
const MAX_RUNS = 12;
const MAX_ROWS = 2048;
const FILE_LIMIT = 8 * 1024 * 1024;
const PART_LIMIT = 8;
export const kinds = ['link','context','rx.telemetry','rx.invalid','tx.request','tx.written','tx.failed','gap'];

function newRun(id, mode) {
  return { id, mode, rows: [], high: 0, cursor: 0, missing: [], segment: 0, previous: null,
    archive: 'ok', size: 0, part: 1, head: null, lastBatch: -Infinity, seenAt: -Infinity,
    connection: 'none', link: 'UNKNOWN', wall: null };
}

// Keep inclusive missing ranges; a delayed event can fill a hole once without moving the live head.
function accept(run, seq) {
  if (seq > run.high) {
    if (seq > run.high + 1) run.missing.push([run.high + 1, seq - 1]);
    // The bounded live view may forget old holes. Their gap events remain in the archive.
    if (run.missing.length > MAX_ROWS) run.olderGapsThrough = run.missing.shift()[1];
    run.high = seq;
    return true;
  }
  const i = run.missing.findIndex(([lo, hi]) => lo <= seq && seq <= hi);
  if (i < 0) return false;
  const [lo, hi] = run.missing[i];
  const rest = [];
  if (lo < seq) rest.push([lo, seq - 1]);
  if (seq < hi) rest.push([seq + 1, hi]);
  run.missing.splice(i, 1, ...rest);
  if (run.missing.length > MAX_ROWS) run.olderGapsThrough = run.missing.shift()[1];
  return true;
}

export class RunStore {
  constructor(dir, { append = appendFile, mono = () => performance.now(), wall = Date.now,
    partBytes = FILE_LIMIT, maxParts = PART_LIMIT } = {}) {
    Object.assign(this, { dir, append, mono, wall, partBytes, maxParts });
    this.runs = new Map();
    this.active = null;
    this.writer = Promise.resolve();
    this.pending = 0;
    this.recoveryWarnings = [];
  }

  async open() {
    await mkdir(this.dir, { recursive: true, mode: 0o700 });
    const groups = new Map();
    for (const name of await readdir(this.dir)) {
      const match = /^([a-f0-9-]{36})(?:\.part([2-8]))?\.ndjson$/.exec(name);
      if (!match) continue;
      const [, id, number] = match;
      const file = join(this.dir, name);
      if (!groups.has(id)) groups.set(id, []);
      groups.get(id).push({ file, info: await stat(file), part: Number(number ?? 1) });
    }
    const groupsByTime = [...groups.entries()].map(([id, files]) => ({
      id, files: files.sort((a,b) => a.part - b.part), modified: Math.max(...files.map(f => f.info.mtimeMs)),
    })).sort((a,b) => a.modified - b.modified);
    for (const {id, files} of groupsByTime.slice(-MAX_RUNS)) {
      const run = newRun(id, 'unknown');
      run.archive = 'recovered archive only';
      this.runs.set(id, run);
      for (const [index, entry] of files.entries()) {
        if (entry.part !== index + 1) this.warn(id);
        await this.recoverPart(run, entry);
      }
    }
    return this;
  }

  warn(id) {
    if (!this.recoveryWarnings.includes(id)) this.recoveryWarnings.push(id);
  }

  async recoverPart(run, {file, info, part}) {
    const id = run.id;
    run.part = part;
    if (info.size > FILE_LIMIT) { this.warn(id); return; }
    const bytes = await readFile(file);
    const end = bytes.lastIndexOf(10) + 1;
    run.size = end;
    if (end < bytes.length) this.warn(id);
    for (const line of bytes.subarray(0,end).toString().split('\n')) {
      if (!line) continue;
      try {
        const row = JSON.parse(line);
        if (row.type === 'run' && row.id === id && part === 1) {
          run.mode = row.mode;
          run.firmwareClaim = row.firmwareClaim;
          continue;
        }
        if (!Number.isSafeInteger(row.seq) || !Number.isSafeInteger(row.cursor)) throw new Error();
        if (run.mode === 'unknown') run.mode = row.mode;
        if (row.kind !== 'gap') accept(run, row.seq);
        else if (row.data.terminal) run.missing.push([row.data.from,row.data.to]);
        this.remember(run, row);
        if (row.parsed && row.seq > (run.head?.seq ?? 0)) run.head = row;
        if (row.kind === 'context' && row.seq > (run.contextSeq ?? 0)) {
          run.context = row.data;
          run.contextSeq = row.seq;
        }
        if (row.timingSegment) run.segment = Math.max(run.segment,row.timingSegment);
        run.connection = row.connection;
        run.wall = row.received;
      } catch { this.warn(id); }
    }
  }

  async begin(id, mode, build) {
    if (!idPattern.test(id) || this.runs.has(id)) throw new Error('Invalid or reused run ID');
    if (this.runs.size >= MAX_RUNS) {
      throw Object.assign(new Error('Evidence store holds 12 runs. Stop the collector and move a verified, backed-up run and all its parts before pairing again.'), {status:409});
    }
    const run = newRun(id, mode);
    run.firmwareClaim = build && Object.keys(build).length ? {...build, confidence:'operator-declared'} : null;
    const header = JSON.stringify({type:'run', schema:1, id, mode, firmwareClaim:run.firmwareClaim}) + '\n';
    this.runs.set(id, run);
    try {
      await writeFile(join(this.dir,id+'.ndjson'), header, {flag:'wx',mode:0o600});
    } catch (err) {
      this.runs.delete(id);
      throw err;
    }
    run.size = Buffer.byteLength(header);
    this.active = id;
  }

  remember(run, row) {
    run.cursor = Math.max(run.cursor, row.cursor);
    run.rows.push(row);
    if (run.rows.length > MAX_ROWS) run.rows.shift();
  }

  record(run, row) {
    this.remember(run, row);
    const line = JSON.stringify(row) + '\n';
    const size = Buffer.byteLength(line);
    if (run.archive !== 'ok') return;
    if (run.size + size > this.partBytes && run.part < this.maxParts && size <= this.partBytes) {
      run.part++;
      run.size = 0;
    }
    if (run.size + size > this.partBytes || this.pending >= 256) {
      run.archive = 'unarchived from cursor ' + row.cursor;
      return;
    }
    run.size += size;
    const suffix = run.part === 1 ? '' : '.part' + run.part;
    const file = join(this.dir, run.id + suffix + '.ndjson');
    this.pending++;
    this.writer = this.writer.then(async () => {
      try {
        if (!run.writeFailed) await this.append(file, line, { mode: 0o600 });
      } catch (err) {
        run.writeFailed = true;
        run.archive = 'unarchived from cursor ' + row.cursor + ' (' + (err.code ?? 'IO error') + ')';
      }
      finally { this.pending--; }
    });
  }

  ingest(batch) {
    const run = this.runs.get(batch.run);
    const received = this.wall();
    const arrived = this.mono();
    for (const event of batch.events) {
      const previousHigh = run.high;
      if (!accept(run, event.seq)) continue;
      const base = { mode: run.mode, received, arrivalMono: arrived };
      if (event.seq > previousHigh + 1) {
        this.record(run, { ...base, ...event, kind: 'gap', data: { from: previousHigh + 1, to: event.seq - 1 }, cursor: run.cursor + 1 });
      }
      const row = { ...event, ...base, cursor: run.cursor + 1 };
      if (row.kind === 'context' && row.seq > (run.contextSeq ?? 0)) {
        run.context = row.data;
        run.contextSeq = row.seq;
      }
      if (row.kind === 'rx.telemetry') {
        row.parsed = !row.data.truncated && parseTelemetry(row.data.line);
        if (!row.parsed) row.kind = 'rx.invalid';
        else if (row.seq > previousHigh) {
          if (run.previous?.connection !== row.connection || row.parsed.tMs < run.previous.tMs) run.segment++;
          run.previous = { connection: row.connection, tMs: row.parsed.tMs };
          row.timingSegment = run.segment;
        }
      }
      this.record(run, row);
    }

    // History cannot set the live head. Only the newest producer envelope can update health.
    if (batch.sent > run.lastBatch) {
      run.lastBatch = batch.sent;
      run.wall = received;
      const delay = received - batch.wall; // Browser and collector are on this same PC.
      run.seenAt = delay < -100 ? -Infinity : arrived - Math.max(0, delay);
      run.connection = batch.connection;
      run.link = batch.link;
      const head = batch.head;
      const parsed = head && !head.data.truncated && parseTelemetry(head.data.line);
      if (parsed && head.connection === batch.connection && ['CONNECTED','ERROR'].includes(batch.link)) {
        run.head = { ...head, parsed };
        run.frameAt = run.seenAt - (batch.sent - head.mono);
      } else {
        run.head = null;
        run.frameAt = -Infinity;
      }
    }
    return this.status(run.id);
  }

  status(id = this.active) {
    const run = this.runs.get(id);
    if (!run) return { collector: 'online', state: 'no_active_run', recoveryWarnings: this.recoveryWarnings };
    const age = Math.max(0, this.mono() - (run.frameAt ?? -Infinity));
    const producerAge = Math.max(0, this.mono() - run.seenAt);
    const producer = run.id === this.active && producerAge <= 2000 ? 'online' : 'stale';
    const frameFresh = producer === 'online' && age <= 2000;
    const fresh = frameFresh && run.link === 'CONNECTED';
    return { run: id, mode: run.mode, connection: run.connection, collector: 'online', producer,
      serial: run.link, state: fresh ? 'fresh' : 'stale', frameState: frameFresh ? 'fresh' : 'stale',
      archive: run.archive, archivePart: run.part, pendingWrites: this.pending,
      frameAgeMs: Number.isFinite(age) ? Math.round(age) : null, received: run.wall,
      through: run.cursor, producerThrough: run.high, evidenceSeq: run.head?.seq ?? null,
      frameWall: run.head?.wall ?? null, deviceMs: run.head?.parsed?.tMs ?? null,
      timingSegment: run.segment, context: run.context ?? null, olderGapsThrough: run.olderGapsThrough ?? null,
      firmware: 'unknown', firmwareClaim: run.firmwareClaim ?? null,
      wiring: 'selected map 20; installed revision unverified', missing: run.missing,
      recoveryWarnings: this.recoveryWarnings };
  }

  snapshot(id, names = signalNames) {
    const status = this.status(id);
    const run = this.runs.get(id);
    if (!run) return status;
    const signals = {};
    for (const name of names) {
      const spec = describeSignal(name);
      let raw = run.head?.parsed?.[spec.field];
      if (spec.unit === 'bit' && raw !== 0 && raw !== 1) raw = null;
      const unavailable = spec.origin === 'unwired';
      signals[name] = { value: unavailable ? null : raw ?? null, unit: spec.unit, origin: spec.origin,
        quality: unavailable ? 'unwired' : raw == null ? 'unknown' : status.frameState };
    }
    return { ...status, signals };
  }

  window(id, { after = 0, limit = 50, kind, signal, from, to } = {}) {
    const run = this.runs.get(id);
    if (!run) return this.status(id);
    const field = signal && describeSignal(signal).field;
    const events = run.rows.filter(row => row.cursor > after && (!kind || row.kind === kind)
      && (!field || row.parsed?.[field] != null) && (from == null || row.wall >= from)
      && (to == null || row.wall <= to)).slice(0,limit);
    const firstAvailable = run.rows[0]?.cursor ?? 0;
    return { ...this.status(id), firstAvailable, truncated: after + 1 < firstAvailable, events,
      next: events.at(-1)?.cursor ?? run.cursor };
  }
}
