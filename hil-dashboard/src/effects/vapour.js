/**
 * Soft puffs of vapour: the steam cloud and the haze over the hot water. A puff drifts, rolls with
 * its neighbours, grows and thins into wisps until it is gone.
 */
import { between, clamp01, clouds, noise, smooth } from './noise';

const SIZE = 80;    // pixels of one puff picture
const SHAPES = 6;   // different puffs, so a cloud never shows a repeated shape
const STAGES = 5;   // each puff from dense and lumpy (young) to thin and wispy (old)
const WHITE = [255, 255, 255];
const SHADE = [172, 183, 197]; // cool shadow side: without it white vapour vanishes against the steel

/** Draws a picture pixel by pixel. alphaAt and lightAt give 0..1; light 0 is the shade colour, 1 is white. */
export function picture(width, height, alphaAt, lightAt) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  const image = ctx.createImageData(width, height);
  for (let y = 0, i = 0; y < height; y++) {
    for (let x = 0; x < width; x++, i += 4) {
      const light = lightAt(x, y);
      for (let c = 0; c < 3; c++) image.data[i + c] = SHADE[c] + (WHITE[c] - SHADE[c]) * light;
      image.data[i + 3] = 255 * alphaAt(x, y);
    }
  }
  ctx.putImageData(image, 0, 0);
  return canvas;
}

/** One puff at every stage of its life. It is lit from the upper left, like the machine photo. */
function makePuff(seed) {
  const n = SIZE;
  const body = new Float32Array(n * n); // > 0 inside the puff, with a ragged edge
  const rim = new Float32Array(n * n);  // 1 in the middle, 0 at the picture's edge
  const light = new Float32Array(n * n);
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      const u = ((x + 0.5) / n) * 2 - 1;
      const v = ((y + 0.5) / n) * 2 - 1;
      const bendX = clouds(u * 1.3 + 3.1, v * 1.3, seed, 2) - 0.5;
      const bendY = clouds(u * 1.3, v * 1.3 + 8.7, seed + 40, 2) - 0.5;
      const lumps = clouds(u * 1.9 + bendX * 1.6, v * 1.9 + bendY * 1.6, seed + 80, 4) - 0.5;
      const r = Math.hypot(u, v);
      body[y * n + x] = (1 - r) * 1.15 + lumps * 1.55;
      rim[y * n + x] = smooth(0, 0.4, 1 - r);
    }
  }
  const at = (x, y) => body[Math.min(n - 1, Math.max(0, y)) * n + Math.min(n - 1, Math.max(0, x))];
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      light[y * n + x] = clamp01(0.7 + (at(x + 6, y) - at(x - 6, y)) * 0.3 + (at(x, y + 6) - at(x, y - 6)) * 0.55);
    }
  }
  return Array.from({ length: STAGES }, (_, stage) => {
    const age = stage / (STAGES - 1);
    const edge = 0.16 + 0.36 * age;
    const softness = 0.75 + 0.4 * age;
    return picture(n, n,
      (x, y) => smooth(edge, edge + softness, body[y * n + x]) * rim[y * n + x],
      (x, y) => light[y * n + x]);
  });
}

let shapes = null; // made once, shared by every effect
const getShapes = () => (shapes ??= Array.from({ length: SHAPES }, (_, i) => makePuff(i * 131 + 7)));

/** swirl: how strongly puffs roll around each other. draught: sideways air speed, units/s. */
export function createVapour({ swirl, draught }) {
  let puffs = [];
  let time = Math.random() * 100;

  return {
    get empty() { return puffs.length === 0; },

    /** x, y, vx, vy: start. rise: upward speed it settles at. from, to: radius. life in s. floor: lowest y. */
    add(p) {
      puffs.push({
        age: 0, turn: between(-0.6, 0.6), spin: between(-0.5, 0.5),
        shape: Math.floor(Math.random() * SHAPES), flip: Math.random() < 0.5 ? -1 : 1, ...p,
      });
    },

    step(dt) {
      time += dt;
      const wind = (noise(time * 0.3, 9, 0) - 0.5) * draught;
      // Swirl: the curl of a slowly changing noise field, so neighbouring puffs roll together.
      const field = (x, y) => noise(x * 0.017, y * 0.017 + time * 0.35, time * 0.45);
      for (const p of puffs) {
        p.age += dt;
        const t = p.age / p.life;
        p.vx += (wind * t - p.vx) * (1 - Math.exp(-dt * 2.7));
        p.vy += (-p.rise - p.vy) * (1 - Math.exp(-dt * 1.7));
        const roll = swirl * (0.3 + 0.7 * Math.min(1, t * 1.6));
        p.x += (p.vx + ((field(p.x, p.y + 5) - field(p.x, p.y - 5)) / 10) * roll) * dt;
        p.y += (p.vy - ((field(p.x + 5, p.y) - field(p.x - 5, p.y)) / 10) * roll) * dt;
        p.y = Math.min(p.y, p.floor);
        p.turn += p.spin * dt;
      }
      puffs = puffs.filter((p) => p.age < p.life);
    },

    draw(ctx) {
      for (const p of puffs) {
        const t = p.age / p.life;
        const r = p.from + (p.to - p.from) * (1 - Math.exp(-2.1 * p.age));
        const alpha = p.alpha * smooth(0, 0.09, p.age) * (1 - t) ** 1.3;
        const stage = t * (STAGES - 1);
        const young = Math.floor(stage);
        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.turn);
        ctx.scale(p.flip, 1);
        ctx.globalAlpha = alpha * (1 - (stage - young));
        ctx.drawImage(getShapes()[p.shape][young], -r, -r, 2 * r, 2 * r);
        if (young + 1 < STAGES) {
          ctx.globalAlpha = alpha * (stage - young);
          ctx.drawImage(getShapes()[p.shape][young + 1], -r, -r, 2 * r, 2 * r);
        }
        ctx.restore();
      }
    },
  };
}
