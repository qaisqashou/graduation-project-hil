/**
 * The espresso glass: its shape, and the machine seen through it. The picture espresso-cup-glass.png
 * holds only the glass's own dark lines and reflections. What stands behind it is bent here from the
 * machine photo, so the glass looks right wherever it is placed.
 *
 * Lengths are effect units (1 px on a machine picture 1024 px wide): x from the middle of the glass,
 * y down from the top of its picture.
 */
import machineImage from '../assets/espresso-machine.png';
import { clamp01, smooth } from './noise';

export const RIM_Y = 9.66;        // middle of the round opening
export const BOWL_BOTTOM = 74.85; // lowest point of the inner bowl
export const TILT = 0.2;          // seen from slightly above, a level circle is this flat

const HALF = 44;    // half width and height of the area the glass covers
const HEIGHT = 90;
const REACH = 124;  // how far to each side the walls pick up their surroundings

/** Half width of the inner bowl, h above its bottom. */
export const bowlAt = (h) => (h <= 0 ? 0 : 35.1 * (1 - Math.exp(-((h / 10) ** 0.655))) + 0.054 * h);

/** Half width of the outer glass. */
function glassAt(y) {
  if (y < RIM_Y) return 38.7 * Math.max(0, 1 - ((RIM_Y - y) / 8.5) ** 2) ** 0.62;
  if (y < 30) return 41.8 - 0.0075 * (30 - y) ** 2;
  return 41.8 * Math.max(0, 1 - ((y - 30) / 58.9) ** 2.2) ** 0.4255;
}

/** The photo around the glass. `across` is its sideways resolution in pixels per unit: less is softer. */
function readPhoto(photo, place, scale, across) {
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(2 * REACH * across);
  canvas.height = Math.round(HEIGHT * scale);
  const ctx = canvas.getContext('2d');
  const k = photo.naturalWidth / 1024;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(photo, (place.x - REACH) * k, place.y * k, 2 * REACH * k, HEIGHT * k, 0, 0, canvas.width, canvas.height);
  const { data, width, height } = ctx.getImageData(0, 0, canvas.width, canvas.height);
  return (x, y, channel) => {
    const px = Math.min(width - 1.01, Math.max(0, (x + REACH) * across - 0.5));
    const py = Math.min(height - 1.01, Math.max(0, y * scale - 0.5));
    const col = Math.floor(px), row = Math.floor(py), u = px - col, v = py - row;
    const i = (row * width + col) * 4 + channel, below = i + width * 4;
    return (data[i] * (1 - u) + data[i + 4] * u) * (1 - v) + (data[below] * (1 - u) + data[below + 4] * u) * v;
  };
}

function bendPhoto(photo, place, scale) {
  const canvas = document.createElement('canvas');
  canvas.width = Math.ceil(2 * HALF * scale);
  canvas.height = Math.ceil(HEIGHT * scale);
  const ctx = canvas.getContext('2d');
  const image = ctx.createImageData(canvas.width, canvas.height);
  const sharp = readPhoto(photo, place, scale, scale);
  const soft = readPhoto(photo, place, scale, 0.3);
  for (let row = 0, i = 0; row < canvas.height; row++) {
    const y = (row + 0.5) / scale;
    const outer = glassAt(y);
    const inner = bowlAt(BOWL_BOTTOM - y);
    for (let col = 0; col < canvas.width; col++, i += 4) {
      const x = (col + 0.5) / scale - HALF;
      const cover = clamp01((outer - Math.abs(x)) * scale + 0.5);
      if (cover === 0 || outer < 0.5) continue;
      // 1 where the view goes through the bowl or its opening, 0 in the walls and the thick base
      const opening = (1 - Math.hypot(x / 36.2, (y - RIM_Y) / 7.3)) * 7.3;
      const bowl = clamp01(Math.max(opening, y > RIM_Y ? inner - Math.abs(x) : -1) * scale + 0.5);
      // Thin walls push the view outwards near the edge; the solid base turns it upside down.
      const edge = Math.sign(x) * 70 * (Math.abs(x) / outer) ** 9 - 0.05 * x;
      const through = edge + Math.sign(x) * 3 * Math.min(1, Math.abs(x) / Math.max(1, inner)) ** 6;
      const seenY = y + (y - 50) * 0.03;
      const flipped = seenY + smooth(72, 82, y) * (166 - 2 * y);
      const strong = smooth(0.74, 0.9, Math.abs(x) / outer); // a strongly bent view is a blurred one
      for (let c = 0; c < 3; c++) {
        const wall = bowl < 1 ? soft(x + edge, flipped, c) * 0.9 : 0;
        let clear = bowl > 0 ? sharp(x + through, seenY, c) * 0.94 : 0;
        if (bowl > 0 && strong > 0) clear += (soft(x + through, seenY, c) * 0.94 - clear) * strong;
        image.data[i + c] = wall + (clear - wall) * bowl;
      }
      image.data[i + 3] = 255 * cover;
    }
  }
  ctx.putImageData(image, 0, 0);
  return { scale, canvas };
}

/** Returns draw(ctx, scale) for the bent view through a glass at `place`. onReady: the photo is loaded. */
export function createGlass(place, onReady) {
  const photo = new Image();
  let loaded = false; // its size is known earlier, but until then it would be drawn black
  photo.onload = () => { loaded = true; onReady(); };
  photo.src = machineImage;
  let view = null; // made once for each size on screen

  return (ctx, scale) => {
    if (!loaded) return;
    if (view?.scale !== scale) view = bendPhoto(photo, place, scale);
    ctx.drawImage(view.canvas, -HALF, 0, view.canvas.width / scale, view.canvas.height / scale);
  };
}
