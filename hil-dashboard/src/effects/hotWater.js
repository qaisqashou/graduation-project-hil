/**
 * Hot water from the tap: a clear stream that bends what is behind it, splashes on the drip tray and
 * gives off a little vapour. When the valve closes the tail falls away and the tap drips a few times.
 *
 * Every ripple belongs to the moment its water left the tap, so the pattern speeds up and stretches
 * on the way down, as falling water does.
 */
import machineImage from '../assets/espresso-machine.png';
import { between, clamp01, noise, smooth } from './noise';
import { createVapour } from './vapour';

const START_SPEED = 420;  // out of the tap, units/s
const GRAVITY = 1700;     // units/s²: slower than real water, so the eye can follow it
const HALF_WIDTH = 4.5;   // of the stream at the tap
const STRIP = 11;         // half width of the strip the stream is computed in
const DRIP_GRAVITY = 2600;
const DRIPS_AFTER = [0.32, 0.66, 1.15, 2]; // s after closing
const TINT = [0.93, 0.985, 1.02];          // clear water, very slightly cool

/** Time the water needs to fall y units. */
const fallTime = (y) => (Math.sqrt(START_SPEED ** 2 + 2 * GRAVITY * y) - START_SPEED) / GRAVITY;

// ── What is behind the stream ────────────────────────────────────────────────
const PANEL_GAP = 150; // from the stream back to the steel panel
const REACH = 168;     // how far to each side the stream shows its surroundings
const CELL = 8;        // sideways blur: that whole width is squeezed into a few pixels
const COLS = (2 * REACH) / CELL;

/**
 * The backdrop column seen through each part of the stream, from its left edge (first) to its right
 * edge (last). A round stream bends light like a glass rod, so left and right come out swapped.
 */
const SEEN = Float32Array.from({ length: 129 }, (_, i) => {
  const lean = 0.98 * (i / 64 - 1);
  const sideways = -PANEL_GAP * Math.tan(2 * (Math.asin(lean) - Math.asin(lean / 1.33)));
  return Math.min(COLS - 1.01, Math.max(0, (sideways + REACH) / CELL - 0.5));
});

/** The machine photo around the stream. Returns the brightness seen at a lean (-1 .. 1) and height. */
function loadBackdrop({ x, y, drop }) {
  const rows = Math.ceil(drop);
  const light = new Float32Array(COLS * rows).fill(212); // plain steel until the photo is loaded
  const image = new Image();
  image.onload = () => {
    const canvas = document.createElement('canvas');
    canvas.width = COLS;
    canvas.height = rows;
    const ctx = canvas.getContext('2d');
    const k = image.naturalWidth / 1024;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(image, (x - REACH) * k, y * k, 2 * REACH * k, drop * k, 0, 0, COLS, rows);
    // Brightness only: the green and red brochure labels would show up as stray coloured pixels.
    const { data } = ctx.getImageData(0, 0, COLS, rows);
    for (let i = 0; i < light.length; i++) light[i] = (data[i * 4] + data[i * 4 + 1] + data[i * 4 + 2]) / 3;
  };
  image.src = machineImage;

  return (lean, height) => {
    const at = SEEN[Math.round((Math.min(1, Math.max(-1, lean)) + 1) * 64)];
    const col = Math.floor(at);
    const i = Math.min(rows - 1, Math.max(0, Math.floor(height))) * COLS + col;
    return light[i] + (light[i + 1] - light[i]) * (at - col);
  };
}

/** A narrow bump around 0, for highlights. */
const peak = (d) => 1 / (1 + d * d) ** 2;

// ── The effect ───────────────────────────────────────────────────────────────
function createHotWater(place) {
  const { drop } = place;
  const behind = loadBackdrop(place);
  const vapour = createVapour({ swirl: 1500, draught: 16 });
  const wholeFall = fallTime(drop);

  let time = Math.random() * 100;
  let wasOpen = false;
  let openedAt = 0;
  let amount = 0;      // water leaving the tap now: 0 none .. 1 full
  let history = [];    // the same over the last moments, newest first: { time, amount }
  let landing = 0;     // water reaching the tray now
  let wet = 0;         // sheen on the grate
  let splashDue = 0;
  let drops = [];      // splash droplets in the air
  let rings = [];
  let drips = [];      // the last few after closing
  let strip = null;

  /** Water that left the tap at a given moment. Ask from new to old and pass the same cursor. */
  function amountLeftAt(moment, cursor) {
    while (cursor.i < history.length && history[cursor.i].time > moment) cursor.i++;
    const older = history[cursor.i];
    const newer = history[cursor.i - 1];
    if (!older) return 0;
    if (!newer) return older.amount;
    return older.amount + ((newer.amount - older.amount) * (moment - older.time)) / (newer.time - older.time);
  }

  const splash = (x, strength) => {
    const up = (45 + 150 * Math.random() ** 2) * strength;
    drops.push({
      x, y: drop + between(-3, 3), vx: (Math.random() < 0.5 ? -1 : 1) * between(8, 78) * strength,
      vy: -up, size: 0.45 + 1.05 * Math.random() ** 1.7, floor: drop + between(-6, 8),
    });
  };

  function step(dt, open) {
    time += dt;
    if (open && !wasOpen) { openedAt = time; drips = []; }
    if (!open && wasOpen) drips = DRIPS_AFTER.map((after) => ({ wait: after * between(0.85, 1.15), y: 0, speed: 0 }));
    wasOpen = open;

    // The tap spits for a moment before it runs smoothly.
    const spit = time - openedAt < 0.35 ? 0.3 + 0.7 * noise(time * 22, 0, 0) : 1;
    const target = open ? spit * (0.92 + 0.16 * noise(time * 2.3, 7, 0)) : 0;
    amount += (target - amount) * (1 - Math.exp(-dt * (open ? 90 : 11)));
    history.unshift({ time, amount });
    history = history.filter((h) => h.time > time - wholeFall - 0.1);

    landing = amountLeftAt(time - wholeFall, { i: 0 });
    wet += ((landing > 0.05 ? 1 : 0) - wet) * (1 - Math.exp(-dt * (landing > 0.05 ? 6 : 1.1)));
    splashDue += dt * 110 * landing;
    while (splashDue >= 1) { splashDue -= 1; splash(between(-3.5, 3.5), 1); }
    if (Math.random() < dt * 9 * landing) rings.push({ x: between(-4, 4), age: 0 });

    for (const drip of drips) {
      drip.wait -= dt;
      if (drip.wait > 0) continue;
      drip.speed += DRIP_GRAVITY * dt;
      drip.y += drip.speed * dt;
      if (drip.y >= drop) {
        for (let i = 0; i < 4; i++) splash(0, 0.7);
        rings.push({ x: 0, age: 0 });
        wet = Math.max(wet, 0.35);
      }
    }
    drips = drips.filter((d) => d.y < drop);

    for (const d of drops) {
      d.vy += 1000 * dt;
      d.x += d.vx * dt;
      d.y += d.vy * dt;
    }
    drops = drops.filter((d) => d.vy < 0 || d.y < d.floor);
    for (const ring of rings) ring.age += dt;
    rings = rings.filter((ring) => ring.age < 0.45);

    // It is hot: haze lifts off the tray, and a little off the stream itself.
    if (Math.random() < dt * (13 * landing + 4 * wet)) {
      vapour.add({
        x: between(-14, 14), y: drop - between(0, 6), vx: between(-16, 16), vy: -between(5, 25), rise: between(26, 52),
        from: between(5, 9), to: between(22, 40), life: between(1.5, 2.9), alpha: between(0.22, 0.42), floor: drop,
      });
    }
    if (Math.random() < dt * 9 * landing) {
      vapour.add({
        x: between(-3, 3), y: between(0.15, 0.95) * drop, vx: between(-14, 14), vy: between(0, 30), rise: between(14, 34),
        from: between(6, 10), to: between(18, 32), life: between(0.9, 1.7), alpha: between(0.08, 0.2), floor: drop,
      });
    }
    vapour.step(dt);
  }

  /** Computes the stream pixel by pixel, at the screen's own resolution. */
  function paintStream(scale) {
    if (strip?.scale !== scale) {
      const canvas = document.createElement('canvas');
      canvas.width = 2 * Math.ceil(STRIP * scale);
      canvas.height = Math.ceil(drop * scale);
      strip = { scale, canvas, ctx: canvas.getContext('2d') };
      strip.image = strip.ctx.createImageData(canvas.width, canvas.height);
    }
    const { width, height, data } = strip.image;
    const cursor = { i: 0 };
    data.fill(0);
    for (let row = 0; row < height; row++) {
      const y = (row + 0.5) / scale;
      const s = y / drop;
      const fall = fallTime(y);
      const left = time - fall; // when this water left the tap
      const water = amountLeftAt(left, cursor);
      if (water < 0.02) continue;

      const rough = 0.25 + 0.75 * s; // livelier on the way down
      const swell = noise(left * 11, 1, 0) - 0.5;
      const ripple = noise(left * 34, 2, time * 2) - 0.5;
      const twist = noise(left * 7, 6, time * 0.7) - 0.5;
      const centre = s * ((noise(left * 5, 3, 0) - 0.5) * 3.4 + (noise(left * 17, 4, 0) - 0.5) * 1.6);
      let half = HALF_WIDTH * Math.sqrt((START_SPEED / (START_SPEED + GRAVITY * fall)) * water);
      half *= 1 + rough * (0.5 * swell + 0.35 * ripple);
      // When little water is left it pulls together into separate drops.
      half *= 1 - smooth(0.55, 0.1, water) * smooth(0.4, 0.62, noise(left * 30, 5, 0));
      half *= 1 + 0.7 * smooth(drop - 5, drop, y); // spreads as it hits the tray
      // The first water out has a round front, 9 units long.
      const front = ((left - openedAt) * (START_SPEED + GRAVITY * fall)) / 9;
      if (front > 0 && front < 1) half *= Math.sqrt(front * (2 - front));
      const underRim = 0.55 + 0.45 * smooth(0, 6, y);
      // Two highlights that wander sideways and flicker as the surface turns.
      const glintAt = twist * 0.5 - 0.38, glint = 0.25 + 1.1 * noise(left * 24, 8, 0);
      const faintAt = twist * 0.4 + 0.5, faint = 0.6 * noise(left * 31, 9, 0);

      const middle = width / 2 + centre * scale;
      const first = Math.max(0, Math.floor(middle - half * scale - 1));
      const last = Math.min(width - 1, Math.ceil(middle + half * scale + 1));
      for (let col = first; col <= last; col++) {
        const offset = (col + 0.5 - middle) / scale;
        const cover = clamp01((half - Math.abs(offset)) * scale + 0.5);
        if (cover === 0) continue;
        const u = Math.min(1, Math.max(-1, offset / half));
        const bump = noise(u * 1.7 + 9, left * 26, 0) - 0.5;
        const seen = behind(u * 0.9 + rough * bump + twist * 0.3, y + bump * 9);
        const air = 0.1 + rough * 0.4 * smooth(0, 0.3, bump); // fine bubbles, whiter lower down
        const shade = (1 - 0.42 * smooth(0.5, 1, Math.abs(u))) * underRim;
        const shine = (glint * peak((u - glintAt) / 0.2) + faint * peak((u - faintAt) / 0.14)) * underRim;
        const i = (row * width + col) * 4;
        for (let c = 0; c < 3; c++) {
          data[i + c] = (seen * TINT[c] * (1 - air) + 246 * air) * shade + 255 * shine;
        }
        data[i + 3] = 255 * cover;
      }
    }
    strip.ctx.putImageData(strip.image, 0, 0);
    return strip.canvas;
  }

  /** Wet sheen, froth and rings on the grate, seen almost from the side. */
  function drawTray(ctx) {
    ctx.save();
    ctx.translate(0, drop + 1);
    ctx.scale(1, 0.22);
    if (wet > 0.02) {
      const sheen = ctx.createRadialGradient(0, 0, 0, 0, 0, 19);
      sheen.addColorStop(0, 'rgba(238, 245, 250, .8)');
      sheen.addColorStop(0.55, 'rgba(214, 226, 236, .4)');
      sheen.addColorStop(1, 'rgba(214, 226, 236, 0)');
      ctx.globalAlpha = wet * 0.75;
      ctx.fillStyle = sheen;
      ctx.fillRect(-19, -19, 38, 38);
    }
    ctx.lineWidth = 1.2;
    for (const ring of rings) {
      const t = ring.age / 0.45;
      const r = 3 + 17 * t;
      ctx.globalAlpha = (1 - t) * 0.55;
      ctx.strokeStyle = 'rgba(70, 86, 100, .4)';
      ctx.beginPath(); ctx.arc(ring.x, 2.5, r, 0, 2 * Math.PI); ctx.stroke();
      ctx.strokeStyle = 'rgba(255, 255, 255, .95)';
      ctx.beginPath(); ctx.arc(ring.x, 0, r, 0, 2 * Math.PI); ctx.stroke();
    }
    ctx.restore();
    ctx.fillStyle = '#fff';
    for (let i = 0; landing > 0.05 && i < 6; i++) {
      ctx.globalAlpha = 0.6 * landing * noise(time * 16, i, 20);
      ctx.beginPath();
      ctx.ellipse((noise(time * 9, i, 21) - 0.5) * 15, drop + (noise(time * 9, i, 22) - 0.5) * 4, 2.6, 1.1, 0, 0, 2 * Math.PI);
      ctx.fill();
    }
  }

  /** A splash droplet as a short streak: dark rim so it shows on steel, bright core so it shows on black. */
  function drawDroplet(ctx, { x, y, vx, vy, size }) {
    const dx = vx * 0.013, dy = vy * 0.013;
    ctx.lineCap = 'round';
    ctx.strokeStyle = 'rgba(66, 80, 94, .38)';
    ctx.lineWidth = size * 1.5;
    ctx.beginPath(); ctx.moveTo(x - dx, y - dy); ctx.lineTo(x, y); ctx.stroke();
    ctx.strokeStyle = 'rgba(255, 255, 255, .9)';
    ctx.lineWidth = size * 0.8;
    ctx.beginPath(); ctx.moveTo(x - dx - 0.2, y - dy - 0.2); ctx.lineTo(x - 0.2, y - 0.2); ctx.stroke();
  }

  /** A drip gathers at the rim, lets go and stretches a little as it falls. Dark above, bright below. */
  function drawDrip(ctx, { wait, y, speed }) {
    const r = 1.6 * smooth(0.28, 0, wait);
    if (r < 0.1) return;
    const tail = r * 2.2 + Math.min(3, speed * 0.006);
    const body = ctx.createLinearGradient(0, y - tail, 0, y + r);
    body.addColorStop(0, 'rgba(78, 92, 106, .5)');
    body.addColorStop(0.6, 'rgba(150, 166, 180, .85)');
    body.addColorStop(1, 'rgba(250, 253, 255, 1)');
    ctx.fillStyle = body;
    ctx.beginPath();
    ctx.moveTo(0, y - tail);
    ctx.quadraticCurveTo(r, y - r, r, y);
    ctx.arc(0, y, r, 0, Math.PI);
    ctx.quadraticCurveTo(-r, y - r, 0, y - tail);
    ctx.fill();
    ctx.fillStyle = '#fff';
    ctx.beginPath(); ctx.arc(-r * 0.35, y - r * 0.2, r * 0.3, 0, 2 * Math.PI); ctx.fill();
  }

  return {
    step,
    busy: () => history.some((h) => h.amount > 0.02) || drips.length > 0 || drops.length > 0
      || rings.length > 0 || wet > 0.02 || !vapour.empty,

    draw(ctx, scale) {
      drawTray(ctx);
      ctx.globalAlpha = 1;
      const stream = paintStream(scale);
      ctx.drawImage(stream, -stream.width / 2 / scale, 0, stream.width / scale, stream.height / scale);
      for (const d of drips) drawDrip(ctx, d);
      for (const d of drops) drawDroplet(ctx, d);
      vapour.draw(ctx);
    },
  };
}

export const hotWater = {
  view: { width: 200, height: 250, x: 100, y: 30 },
  maxPixelRatio: 2,
  create: createHotWater,
};
