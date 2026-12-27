/** Small number and noise helpers shared by the drawn effects (steam, hot water and espresso). */

export const clamp01 = (v) => Math.min(1, Math.max(0, v));
/** 0 before `from`, 1 after `to`, eased in between. */
export const smooth = (from, to, v) => { const t = clamp01((v - from) / (to - from)); return t * t * (3 - 2 * t); };
export const between = (min, max) => min + (max - min) * Math.random();

/** Repeatable random number for a grid point: 0 or more, always below 1. */
export function hash(x, y, z) {
  let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 1440662683);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** Smooth random field, 0..1. */
export function noise(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  let u = x - xi, v = y - yi, w = z - zi;
  u *= u * (3 - 2 * u); v *= v * (3 - 2 * v); w *= w * (3 - 2 * w);
  const slice = (zz) => {
    const p = hash(xi, yi, zz), q = hash(xi + 1, yi, zz), r = hash(xi, yi + 1, zz);
    return p + (q - p) * u + (r - p) * v + (p - q - r + hash(xi + 1, yi + 1, zz)) * u * v;
  };
  const near = slice(zi);
  return w === 0 ? near : near + (slice(zi + 1) - near) * w;
}

/** Several layers of noise from coarse to fine, 0..1: the lumpy look of a cloud. */
export function clouds(x, y, seed, layers) {
  let sum = 0, weight = 0.5, total = 0;
  for (let i = 0; i < layers; i++) {
    sum += weight * noise(x, y, seed + i * 17);
    total += weight;
    x *= 2.03; y *= 2.03; weight *= 0.43;
  }
  return sum / total;
}
