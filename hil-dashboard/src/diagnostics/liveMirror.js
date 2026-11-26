const CAPACITY = 256;
const BATCH = 32;
const HEARTBEAT_MS = 800;

export class LiveMirror {
  constructor({ request = (...args) => fetch(...args), mono = () => performance.now(),
    wall = Date.now, uuid = () => crypto.randomUUID() } = {}) {
    this.request = request;
    this.mono = mono;
    this.wall = wall;
    this.uuid = uuid;
    this.session = null;
    this.connection = 'none';
    this.link = 'DISCONNECTED';
    this.context = {};
    this.health = { state: 'off' };
  }

  // Stays synchronous and bounded. A broken observer must never unwind the USB callback.
  observe = (kind, data = {}, connection = this.connection) => {
    try {
      if (kind === 'link') {
        this.link = data.state;
        if (data.state === 'CONNECTED') this.connection = this.uuid();
        connection = this.connection;
        if (this.session && data.state !== 'ERROR') this.session.head = null;
      }
      if (kind === 'context') this.context = data;
      const s = this.session;
      if (!s || s.ending) return;
      const event = { seq: ++s.seq, mono: this.mono(), wall: this.wall(), connection, kind, data };
      if (data.line !== undefined) {
        event.data = { ...data, line: data.line.slice(0, 2048), truncated: data.line.length > 2048 };
      }
      if (kind === 'rx.telemetry' && !event.data.truncated) s.head = event;
      s.queue.push(event);
      if (s.queue.length > CAPACITY) s.queue.shift();
    } catch {
      // Capture is best effort. It has no reference to a serial port or writer.
    }
  };

  async start(code, mode = 'real_hil', build) {
    if (this.session || this.pairing) throw new Error('Capture already running or pairing');
    this.pairing = true;
    try {
      const response = await this.request('/hil-observe/v1/pair', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, mode, build }), signal: AbortSignal.timeout(3000),
      });
      if (response.status === 409) throw new Error((await response.json()).error);
      if (!response.ok) throw new Error('Pairing failed. Check the collector, build fields and current code.');
      const { run, token } = await response.json();
      const s = { run, token, mode, seq: 0, queue: [], head: null, busy: false, lastSent: -Infinity };
      this.session = s;
      this.health = { state: 'connecting', run, mode };
      this.observe('context', this.context);
      s.timer = setInterval(() => { void this.flush(s); }, 100);
    } finally { this.pairing = false; }
  }

  async flush(s = this.session) {
    if (!s || s !== this.session || s.busy) return;
    const now = this.mono();
    if (!s.queue.length && now - s.lastSent < HEARTBEAT_MS) return;
    if (s.retryAt > now) return;
    s.busy = true;
    const events = s.queue.slice(0, BATCH);
    s.lastSent = now;
    try {
      const response = await this.request('/hil-observe/v1/events', {
        method: 'POST', headers: { Authorization: 'Bearer ' + s.token, 'Content-Type': 'application/json' },
        body: JSON.stringify({ run: s.run, connection: this.connection, link: this.link, sent: now,
          wall: this.wall(), head: s.head, events }), signal: AbortSignal.timeout(1500),
      });
      if (!response.ok) throw new Error(response.status === 401 ? 'Pairing expired' : 'Collector unavailable');
      const status = await response.json();
      if (s !== this.session) return;
      if (events.length) {
        const acknowledged = events.at(-1).seq;
        s.queue = s.queue.filter(event => event.seq > acknowledged);
      }
      this.health = { ...status, hardware: status.frameState ?? status.state, state: 'paired', run: s.run, mode: s.mode };
    } catch (err) {
      if (s === this.session) this.health = { state: 'offline', run: s.run, message: err.message };
      s.retryAt = this.mono() + 500;
    } finally {
      s.busy = false;
    }
  }

  async stop() {
    const s = this.session;
    if (!s || s.ending) return;
    s.ending = true;
    clearInterval(s.timer);
    const deadline = performance.now() + 2200;
    while ((s.busy || s.queue.length) && performance.now() < deadline) {
      await this.flush(s);
      if (s.busy || s.queue.length) await new Promise(resolve => setTimeout(resolve, 30));
    }
    try {
      await this.request('/hil-observe/v1/end', { method: 'POST',
        headers: { Authorization: 'Bearer ' + s.token, 'Content-Type': 'application/json' },
        body: JSON.stringify({ last: s.seq }), signal: AbortSignal.timeout(1500) });
    } catch {
      // A vanished tab or collector is also detected by the producer heartbeat deadline.
    } finally {
      this.session = null;
      this.health = { state: 'off', lastRun: s.run };
    }
  }
}

export const liveMirror = new LiveMirror();
