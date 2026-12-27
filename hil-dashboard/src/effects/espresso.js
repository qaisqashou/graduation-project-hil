/**
 * Espresso from the double spout into the glass. Two thin streams fall, waver and thin out, the
 * coffee rises in the bowl under its crema, and the last drops fall after the valve has closed.
 *
 * As with the hot water, every ripple belongs to the moment its coffee left the spout. The glass is a
 * round bowl seen from slightly above, so each pixel shows either the top of the crema, or the front
 * of the bowl with crema above and coffee below.
 */
import { BOWL_BOTTOM, RIM_Y, TILT, bowlAt, createGlass } from './glass';
import { between, clamp01, clouds, hash, noise, smooth } from './noise';
import { createVapour } from './vapour';

const START_SPEED = 120;  // out of the spout, units/s
const GRAVITY = 1700;     // units/s², as for the hot water
const HALF_WIDTH = 2.4;   // of one stream at the spout
const SIDE = 39;          // half width of the area the coffee is computed in
const DRIPS_AFTER = [0.3, 0.75, 1.5, 2.7]; // s after closing, from each spout

// The bench has no cup scale, so the level is drawn from the pour time: fast at first and slowing
// down, so a 5 s single already shows coffee and a long dose ends at the full level.
const FILL_TAU = 9;       // s
const FULL_HEIGHT = 59.9; // of the coffee above the bottom of the bowl
const heightAfter = (seconds) => FULL_HEIGHT * (1 - Math.exp(-seconds / FILL_TAU));

const COFFEE = [13, 6, 4];
const COFFEE_GLOW = [92, 38, 15]; // thin coffee lets warm light through
const CREMA_DEEP = [116, 73, 36];
const CREMA = [170, 121, 70];
const CREMA_PALE = [214, 177, 130];
const FOAM = [247, 234, 212];

/** Time the coffee needs to fall y units. */
const fallTime = (y) => (Math.sqrt(START_SPEED ** 2 + 2 * GRAVITY * Math.max(0, y)) - START_SPEED) / GRAVITY;
/** A soft bump of height 1 around 0. */
const bump = (d) => Math.exp(-d * d);

/** Round spots scattered at random, for bubbles: 1 inside a spot, 0 between them. share: cells that hold one. */
function spots(x, y, seed, share) {
  const col = Math.floor(x), row = Math.floor(y);
  if (hash(col, row, seed) > share) return 0;
  const size = 0.16 + 0.3 * hash(col, row, seed + 1);
  const dx = x - col - size - (1 - 2 * size) * hash(col, row, seed + 2);
  const dy = y - row - size - (1 - 2 * size) * hash(col, row, seed + 3);
  return smooth(size, size * 0.4, Math.hypot(dx, dy));
}

// ── Painting one pixel: choose a colour, change it, put it down ──────────────
const ink = [0, 0, 0];
const start = (color) => { ink[0] = color[0]; ink[1] = color[1]; ink[2] = color[2]; };
const towards = (color, t) => { for (let c = 0; c < 3; c++) ink[c] += (color[c] - ink[c]) * t; };
const light = (k) => { for (let c = 0; c < 3; c++) ink[c] *= k; };

/** Puts the colour over what is already in the pixel at i. */
function put(data, i, alpha) {
  const under = (data[i + 3] / 255) * (1 - alpha);
  const sum = alpha + under;
  if (sum === 0) return;
  for (let c = 0; c < 3; c++) data[i + c] = (ink[c] * alpha + data[i + c] * under) / sum;
  data[i + 3] = 255 * sum;
}

/** The picture the coffee is painted in, with all that stays the same while the glass fills. */
function makePicture(scale, top) {
  const canvas = document.createElement('canvas');
  const width = canvas.width = 2 * Math.ceil(SIDE * scale);
  const height = canvas.height = Math.ceil((BOWL_BOTTOM + 1 - top) * scale);
  const ctx = canvas.getContext('2d');
  const inside = new Float32Array(width * height); // how much of the pixel lies in the bowl
  const front = new Float32Array(width * height);  // spot seen on the front of the bowl: height above the bottom
  const around = new Float32Array(width * height); // and -1 .. 1 around it
  const black = new Float32Array(width * height * 4); // the coffee there without any crema

  for (let row = Math.floor((RIM_Y - top) * scale); row < height; row++) {
    const y = (row + 0.5) / scale + top;
    const half = bowlAt(BOWL_BOTTOM - y);
    const steep = Math.hypot(1, (half - bowlAt(BOWL_BOTTOM - y - 1 / scale)) * scale); // smooth edge at the flat bottom too
    for (let col = 0; col < width; col++) {
      const x = (col + 0.5 - width / 2) / scale;
      const i = row * width + col;
      inside[i] = clamp01(((half - Math.abs(x)) * scale) / steep + 0.5);
      if (inside[i] === 0) continue;
      let h = BOWL_BOTTOM - y;
      for (let n = 0; n < 6; n++) h = BOWL_BOTTOM - y + TILT * Math.sqrt(Math.max(0, bowlAt(h) ** 2 - x * x));
      const u = Math.min(1, Math.max(-1, x / Math.max(1, bowlAt(h))));
      front[i] = h;
      around[i] = u;
      // Nearly black, warmer where it is thin, with two soft windows reflected in it.
      const thin = 1 - Math.sqrt(1 - u * u);
      const reflected = smooth(6, 20, h) * (24 * bump((u + 0.6) / 0.17) + 15 * bump((u - 0.64) / 0.15));
      start(COFFEE);
      towards(COFFEE_GLOW, clamp01(0.75 * thin ** 1.3 + 0.3 * smooth(13, 0, h)));
      for (let c = 0; c < 3; c++) black[i * 4 + c] = ink[c] + reflected;
      black[i * 4 + 3] = 1 - 0.4 * thin * thin;
    }
  }
  return { scale, canvas, ctx, width, height, image: ctx.createImageData(width, height), inside, front, around, black };
}

// Clouds of crema in the coffee are soft, so they are worked out on a coarse grid.
const CELL = 2.6;
const GRID_COLS = Math.ceil((2 * SIDE) / CELL) + 2;
const GRID_ROWS = 18;

function createEspresso(place, redraw) {
  // Spout outlets relative to the glass. A stream starts along the round tip of its spout, or along
  // the slanted edge that hides it.
  const spouts = place.spouts.map((s) => ({ slant: 0, round: s.slant ? 0 : 0.14, ...s }));
  const top = Math.min(...spouts.map((s) => s.y)) - 3;
  const longestFall = fallTime(BOWL_BOTTOM - top);
  const drawGlass = createGlass(place, redraw);
  const vapour = createVapour({ swirl: 900, draught: 12 });
  const cloud = new Float32Array(GRID_COLS * GRID_ROWS);

  let time = Math.random() * 100;
  let wasOpen = false;
  let openedAt = 0;
  let amount = 0;     // coffee leaving the spouts now: 0 none .. 1 full
  let history = [];   // the same over the last moments, newest first: { time, amount }
  let poured = 0;     // s of coffee that has reached the glass
  let clearing = 0;   // the previous coffee fading away as a new pour starts: 1 .. 0
  let stir = 0;       // movement in the glass: 1 while coffee lands, then settling to 0
  let flow = 0;       // clock of the crema's pattern: it stops when the coffee has settled
  let warm = 0;       // s the coffee keeps steaming
  let landings = spouts.map((s) => s.x); // where the streams meet the coffee
  let drips = [];     // the last few after closing
  let drops = [];     // splash droplets
  let rings = [];     // on the crema, from the drips
  let picture = null;
  let painted = false; // the picture shows the coffee as it is now

  /** Coffee that left the spouts at a given moment. Ask from new to old and pass the same cursor. */
  function amountLeftAt(moment, cursor) {
    while (cursor.i < history.length && history[cursor.i].time > moment) cursor.i++;
    const older = history[cursor.i];
    const newer = history[cursor.i - 1];
    if (!older) return 0;
    if (!newer) return older.amount;
    return older.amount + ((newer.amount - older.amount) * (moment - older.time)) / (newer.time - older.time);
  }

  /** Middle of a stream at height y: it leans inwards a little, sways, and runs down the glass if it touches it. */
  function pathAt(spout, y, left) {
    const side = Math.sign(spout.x);
    const fall = fallTime(y - spout.y);
    const sway = (noise(left * 1.7, side + 3, 0) - 0.5) * 3 + (noise(left * 9, side + 6, 0) - 0.5) * 1.3;
    const x = spout.x - side * 13 * fall + sway * fall * 3.4;
    const wall = y > RIM_Y ? Math.max(0, bowlAt(BOWL_BOTTOM - y) - 1.2) : Infinity;
    return Math.min(wall, Math.max(-wall, x));
  }

  const moving = () => stir > 0.02 || clearing > 0 || rings.length > 0 || history.some((h) => h.amount > 0.02);

  function step(dt, open) {
    time += dt;
    if (open && !wasOpen) { openedAt = time; drips = []; clearing = poured > 0 ? 1 : 0; }
    if (!open && wasOpen) {
      drips = spouts.flatMap((spout) => DRIPS_AFTER.map((after) => ({ spout, wait: after * between(0.8, 1.25), y: 0, speed: 0 })));
    }
    wasOpen = open;
    if (clearing > 0) {
      clearing = Math.max(0, clearing - dt / 0.22);
      if (clearing === 0) poured = 0;
    }

    // The first coffee comes in drops that join into a stream within a second.
    const target = open ? smooth(-0.2, 1, time - openedAt) * (0.9 + 0.2 * noise(time * 1.9, 7, 0)) : 0;
    amount += (target - amount) * (1 - Math.exp(-dt * (open ? 40 : 10)));
    history.unshift({ time, amount });
    history = history.filter((h) => h.time > time - longestFall - 0.1);

    const surfaceY = BOWL_BOTTOM - heightAfter(poured);
    landings = spouts.map((s) => pathAt(s, surfaceY, time - fallTime(surfaceY - s.y)));
    const lands = amountLeftAt(time - fallTime(surfaceY - spouts[0].y), { i: 0 }) > 0.05;
    if (lands && clearing === 0) poured += dt;
    stir += ((lands ? 1 : 0) - stir) * (1 - Math.exp(-dt * (lands ? 4 : 0.5)));
    flow += dt * stir;
    warm = lands ? 11 : Math.max(0, warm - dt);

    // Coffee splashes while there is little in the glass.
    if (lands && Math.random() < dt * 60 * Math.exp(-heightAfter(poured) / 7)) {
      const x = landings[Math.floor(Math.random() * landings.length)];
      drops.push({ x, y: surfaceY, vx: between(-34, 34), vy: -between(40, 135), size: between(0.35, 0.85) });
    }
    for (const d of drops) { d.vy += 900 * dt; d.x += d.vx * dt; d.y += d.vy * dt; }
    drops = drops.filter((d) => (d.vy < 0 || d.y < surfaceY) && Math.abs(d.x) < bowlAt(BOWL_BOTTOM - d.y) - 0.5);

    for (const drip of drips) {
      drip.wait -= dt;
      if (drip.wait > 0) continue;
      drip.speed += GRAVITY * dt;
      drip.y += drip.speed * dt;
      if (drip.spout.y + drip.y >= surfaceY) { rings.push({ x: drip.spout.x, age: 0 }); stir = Math.max(stir, 0.2); }
    }
    drips = drips.filter((d) => d.spout.y + d.y < surfaceY);
    for (const ring of rings) ring.age += dt;
    rings = rings.filter((ring) => ring.age < 0.9);

    if (Math.random() < dt * 5 * Math.min(1, warm / 5)) {
      vapour.add({
        x: between(-22, 22), y: Math.min(surfaceY - 2, 12), vx: between(-5, 5), vy: -between(4, 12), rise: between(16, 30),
        from: between(5, 9), to: between(16, 28), life: between(1.6, 3), alpha: between(0.07, 0.17), floor: surfaceY,
      });
    }
    vapour.step(dt);
    if (moving()) painted = false;
  }

  // ── Coffee in the bowl ──
  /** The top of the crema. x, z: place on the surface. r: 0 in the middle, 1 at the glass. back: distance to its far edge. */
  function paintSurface(x, z, r, back, golden) {
    const drift = 2.5 * noise(x * 0.05, z * 0.05, flow * 0.3);
    const marble = 0.6 * noise(x * 0.13 + drift, z * 0.09 - drift, flow * 0.7) + 0.4 * noise(x * 0.5 + drift, z * 0.24, flow * 1.2 + 9);
    start(CREMA);
    towards(CREMA_DEEP, 0.75 * smooth(0.5, 0.2, marble));
    towards(CREMA_PALE, 0.7 * smooth(0.48, 0.82, marble));
    towards(CREMA_DEEP, 0.5 * (1 - golden));
    let shine = 1 - 0.16 * smooth(0.8, 1, r);
    for (const land of landings) {
      const d = Math.hypot(x - land, z);
      if (stir < 0.02 || d > 30) continue;
      shine += stir * 0.1 * Math.sin(d * 1.3 - time * 22) * Math.exp(-d / 10);
      if (d > 13) continue;
      towards(COFFEE_GLOW, 0.5 * stir * bump(d / 2.6)); // the stream opens the crema, and foams around it
      towards(CREMA_PALE, 0.75 * stir * bump((d - 5.5) / 3) * noise(x * 0.6, z * 0.3, flow * 6));
    }
    for (const ring of rings) {
      const d = Math.hypot(x - ring.x, z) - 2 - 24 * ring.age;
      shine += 0.3 * (1 - ring.age / 0.9) * (bump(d / 1.3) - bump((d - 2.2) / 1.3));
    }
    light(shine);
    // Bubbles gather where the far side of the crema meets the glass.
    if (back < 3.4) towards(FOAM, 0.75 * smooth(3.4, 1.2, back) * Math.max(spots(x * 0.42, back * 0.42, 60, 0.55), 0.7 * spots(x * 0.9 + 7, back * 0.8, 70, 0.6)));
  }

  /** The front of the bowl where there is crema (0 .. 1), over the coffee already in the ink. */
  function paintCrema(crema, u, depth, down, golden) {
    towards(COFFEE_GLOW, 0.75 * smooth(0, 0.4, crema)); // coffee and foam mixed
    towards(CREMA_DEEP, smooth(0.2, 0.75, crema));
    const solid = smooth(0.55, 1, crema);
    if (solid > 0) {
      towards(CREMA, solid * (1 - 0.45 * down));
      towards(CREMA_PALE, solid * (0.35 * u * u + 0.6 * smooth(0.4, 0, down)));
      towards(CREMA_DEEP, 0.45 * (1 - golden) * solid);
      const pores = Math.max(spots(u * 27, depth * 0.75, 20, 0.4), spots(u * 12 + 5, depth * 0.34 + 3, 24, 0.22));
      towards(CREMA_DEEP, 0.7 * solid * pores * smooth(0.1, 0.35, down));
    }
    light(0.86 + 0.34 * u * u + 0.12 * (noise(u * 16, depth * 0.7, 12) - 0.5));
    towards(FOAM, 0.4 * bump((depth - 0.5) / 0.8)); // where it touches the glass
  }

  /** Where the streams plunge in, they drag clouds of crema down into the coffee. */
  function updateClouds(layer) {
    for (let row = 0, i = 0; row < GRID_ROWS; row++) {
      const depth = row * CELL;
      const fade = 0.8 * stir * Math.exp(-Math.max(0, depth - layer) / 9);
      for (let col = 0; col < GRID_COLS; col++, i++) {
        const x = col * CELL - SIDE;
        let plunge = 0.22;
        for (const land of landings) plunge += bump((x - land) / 10);
        cloud[i] = fade < 0.02 ? 0 : fade * Math.min(1, plunge) * smooth(0.34, 0.8, clouds(x * 0.15, depth * 0.11 - time * 1.9, time * 0.7, 3));
      }
    }
  }

  function cloudAt(x, depth) {
    const row = depth / CELL, col = (x + SIDE) / CELL;
    const r = Math.floor(row), c = Math.floor(col), v = row - r, u = col - c;
    if (r > GRID_ROWS - 2) return 0;
    const i = r * GRID_COLS + c, below = i + GRID_COLS;
    return (cloud[i] * (1 - u) + cloud[i + 1] * u) * (1 - v) + (cloud[below] * (1 - u) + cloud[below + 1] * u) * v;
  }

  function paintCoffee(fill) {
    const { scale, width, height, image: { data }, inside, front, around, black } = picture;
    const surfaceY = BOWL_BOTTOM - fill;
    const radius = bowlAt(fill);
    const layer = 12.5 * (1 - Math.exp(-fill / 16)); // thickness of the settled crema
    const soft = 0.6 + 2.6 * stir;
    const golden = smooth(0, 8, poured);             // the first coffee is darker
    const shown = clearing > 0 ? clearing : 1;
    const stirred = stir > 0.02;
    if (stirred) updateClouds(layer);
    // Fresh crema is thicker, and its lower edge heaves until the coffee has settled.
    const edges = Float32Array.from({ length: width }, (_, col) => layer
      * (1 + stir * (0.15 + 0.5 * (noise(((col - width / 2) / scale) * 0.085, 5, time * 0.8) - 0.5))));

    for (let row = Math.max(0, Math.floor((surfaceY - TILT * radius - top) * scale) - 1); row < height; row++) {
      const y = (row + 0.5) / scale + top;
      for (let col = 0; col < width; col++) {
        const i = row * width + col;
        const cover = inside[i] * shown;
        if (cover === 0) continue;
        const x = (col + 0.5 - width / 2) / scale;
        const depth = fill - front[i];
        const below = clamp01(depth * scale + 0.5); // 1 under the front edge of the surface, 0 above it
        if (below < 1) {
          const z = (y - surfaceY) / TILT;
          const r = Math.hypot(x, z) / radius;
          const on = clamp01((1 - r) * radius * TILT * 1.5 * scale + 0.5);
          if (on > 0) {
            paintSurface(x, z, r, y - surfaceY + TILT * Math.sqrt(Math.max(0, radius * radius - x * x)), golden);
            put(data, i * 4, cover * on);
          }
        }
        if (below > 0) {
          const k = i * 4;
          const deep = Math.max(0, depth);
          let crema = 1 - smooth(edges[col] - soft, edges[col] + soft, deep);
          if (stirred && crema < 1) crema += (1 - crema) * cloudAt(x, deep);
          ink[0] = black[k]; ink[1] = black[k + 1]; ink[2] = black[k + 2];
          if (crema > 0.01) paintCrema(crema, around[i], deep, clamp01(deep / Math.max(1, layer)), golden);
          put(data, k, cover * below * (black[k + 3] + (1 - black[k + 3]) * crema));
        }
      }
    }
  }

  // ── The two streams ──
  function paintStream(spout, surfaceY) {
    const { scale, width, height, image: { data } } = picture;
    const seed = spout.x > 0 ? 50 : 0;
    const cursor = { i: 0 };
    let before = null; // middle of the stream one row higher
    for (let row = Math.max(0, Math.floor((spout.y - top - 2 * spout.slant - 1) * scale)); row < height; row++) {
      const y = (row + 0.5) / scale + top;
      if (y > surfaceY) break;
      const fall = fallTime(y - spout.y);
      const left = time - fall; // when this coffee left the spout
      const coffee = amountLeftAt(left, cursor);
      if (coffee < 0.02) continue;

      const s = clamp01((y - spout.y) / 100);
      const swell = noise(left * 12, seed + 1, 0) - 0.5;
      const ripple = noise(left * 37, seed + 2, time * 2) - 0.5;
      const twist = noise(left * 6, seed + 6, time * 0.6) - 0.5;
      let half = HALF_WIDTH * Math.sqrt((START_SPEED / (START_SPEED + GRAVITY * fall)) * coffee);
      half *= 1 + (0.2 + 0.8 * s) * (0.55 * swell + 0.35 * ripple);
      // With little coffee left it pulls together into separate drops.
      half *= 1 - smooth(0.6, 0.12, coffee) * smooth(0.36, 0.58, noise(left * 27, seed + 5, 0));
      half *= 1 + 0.35 * smooth(surfaceY - 2.5, surfaceY, y);
      const front = ((left - openedAt) * (START_SPEED + GRAVITY * fall)) / 6; // round first drop
      if (front > 0 && front < 1) half *= Math.sqrt(front * (2 - front));
      const path = pathAt(spout, y, left);
      if (before !== null) half += Math.abs(path - before) / 2; // stays joined where it runs sideways along the glass
      before = path;

      // Dark at first, then lighter as the coffee runs out of the grounds.
      const age = smooth(0, 14, left - openedAt);
      const gloss = (0.35 + 0.45 * noise(left * 21, seed + 8, 0));
      const underSpout = 0.55 + 0.45 * smooth(0, 5, y - spout.y);
      const landing = smooth(surfaceY - 4, surfaceY, y);
      const middle = width / 2 + path * scale;
      const last = Math.min(width - 1, Math.ceil(middle + half * scale + 1));
      for (let col = Math.max(0, Math.floor(middle - half * scale - 1)); col <= last; col++) {
        const offset = (col + 0.5 - middle) / scale;
        const tip = spout.y + spout.slant * offset - spout.round * offset * offset;
        const cover = clamp01((half - Math.abs(offset)) * scale + 0.5) * clamp01((y - tip) * scale + 0.5) * (1 - 0.6 * landing ** 3);
        if (cover === 0) continue;
        const u = Math.min(1, Math.max(-1, offset / half));
        const streak = noise(u * 1.8 + twist * 3 + 9, left * 8, seed);
        ink[0] = 62 + 34 * age; ink[1] = 28 + 24 * age; ink[2] = 11 + 11 * age;
        towards(CREMA, (0.3 + 0.55 * age) * smooth(0.35, 0.75, streak));
        light((1 - 0.5 * smooth(0.35, 1, Math.abs(u))) * underSpout);
        towards(FOAM, gloss * bump((u + 0.34 - twist * 0.3) / 0.2) * underSpout); // glossy on the lit side
        towards(CREMA_PALE, 0.35 * gloss * bump((u - 0.5) / 0.22) * underSpout);
        towards(CREMA_DEEP, 0.6 * landing);
        put(data, (row * width + col) * 4, cover);
      }
    }
  }

  function drawDrop(ctx, x, y, r, tail) {
    ctx.fillStyle = '#5b2c11';
    ctx.beginPath();
    ctx.moveTo(x, y - r - tail);
    ctx.quadraticCurveTo(x + r, y - r * 0.8, x + r, y);
    ctx.arc(x, y, r, 0, Math.PI);
    ctx.quadraticCurveTo(x - r, y - r * 0.8, x, y - r - tail);
    ctx.fill();
    ctx.fillStyle = 'rgba(255, 232, 200, .85)';
    ctx.beginPath(); ctx.arc(x - r * 0.35, y - r * 0.25, r * 0.32, 0, 2 * Math.PI); ctx.fill();
  }

  return {
    step,
    /** Time that passed while the page was hidden: the streams ran on and the glass kept filling. */
    skip(seconds, open) {
      if (!open) return;
      openedAt -= seconds;
      poured += seconds;
      painted = false;
    },
    busy: () => moving() || drips.length > 0 || drops.length > 0 || !vapour.empty,

    draw(ctx, scale) {
      ctx.globalAlpha = 1;
      drawGlass(ctx, scale);
      if (picture?.scale !== scale) { picture = makePicture(scale, top); painted = false; }
      if (!painted) {
        const fill = heightAfter(poured);
        picture.image.data.fill(0);
        if (fill > 0.2) paintCoffee(fill);
        for (const spout of spouts) paintStream(spout, BOWL_BOTTOM - fill);
        picture.ctx.putImageData(picture.image, 0, 0);
        painted = true;
      }
      ctx.drawImage(picture.canvas, -picture.width / 2 / scale, top, picture.width / scale, picture.height / scale);
      for (const d of drops) drawDrop(ctx, d.x, d.y, d.size, 0);
      for (const d of drips) {
        const r = 1.35 * smooth(0.3, 0, d.wait);
        if (r > 0.1) drawDrop(ctx, d.spout.x, d.spout.y + d.y, r, r * 0.8 + Math.min(2.5, d.speed * 0.006));
      }
      vapour.draw(ctx);
    },
  };
}

export const espresso = {
  view: { width: 130, height: 190, x: 65, y: 98 },
  maxPixelRatio: 2,
  create: createEspresso,
};
