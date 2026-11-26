import { createInterface } from 'node:readline';
import { bench, batch, rx, key } from './fixture.mjs';

// Pipe-only lifecycle for the Codex app-server acceptance probe. Never touches a serial device.
let cleanup;
const { c, pair, send } = await bench({after(fn) { cleanup = fn; }});
try {
  const {run, token} = await pair();
  console.log(JSON.stringify({port:c.readerPort, readToken:key, run}));
  let seq = 0;
  for await (const command of createInterface({input:process.stdin})) {
    if (command !== 'advance') break;
    const frame = rx(++seq);
    const response = await send('/v1/events',batch(run,[frame]),token);
    if (!response.ok) throw Error('Fixture write failed');
    console.log(JSON.stringify({seq}));
  }
} finally {
  await cleanup();
}
