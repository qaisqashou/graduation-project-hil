/**
 * Steam from one wand: a fast jet from the nozzle to the drip tray, then a cloud that spreads over
 * the tray, billows up around the wand and thins into wisps. Closing the valve cuts the jet, and
 * the cloud that is already out clears on its own.
 */
import { between, clamp01, clouds, hash, noise, smooth } from './noise';
import { createVapour, picture } from './vapour';

const JET_SHAPES = 4;

/** The jet: clear right at the nozzle, then a widening cone full of fast streaks. */
function makeJet(seed) {
  const w = 48, h = 128;
  return picture(w, h, (x, y) => {
    const along = (y + 0.5) / h;
    const across = ((x + 0.5) / w) * 2 - 1;
    const half = 0.16 + 0.55 * along;
    const cone = Math.exp(-((across / half) ** 2) * 2.2) * smooth(0, 0.2, 1 - Math.abs(across));
    const streaks = clouds((across / half) * 3 + 20, along * 4.5, seed, 4);
    return clamp01(cone * smooth(0.02, 0.26, along) * smooth(0, 0.3, 1 - along) * (0.3 + 1.4 * streaks));
  }, () => 1);
}

let jets = null; // made once, shared by both wands
const getJets = () => (jets ??= Array.from({ length: JET_SHAPES }, (_, i) => makeJet(i * 97 + 1000)));

function createSteam({ drop }) {
  const cloud = createVapour({ swirl: 4800, draught: 30 });
  let strength = 0; // 0 closed .. 1 full jet
  let openFor = 0;
  let closedFor = 0;
  let time = Math.random() * 100;
  let due = 0;      // puffs waiting to be released

  // The jet hits the tray and is thrown out to both sides, hugging the grate before it lifts.
  // One puff in three is caught in the updraught by the wand and climbs much higher.
  const addTrayPuff = () => {
    const side = Math.random() < 0.5 ? -1 : 1;
    const start = { x: side * between(0, 9), y: drop + between(-5, 4), floor: drop + between(-2, 6) };
    if (Math.random() < 0.34) {
      cloud.add({
        ...start, vx: side * between(20, 130), vy: -between(20, 80), rise: between(95, 175),
        from: between(9, 14), to: between(46, 80), life: between(1.7, 3.2), alpha: between(0.22, 0.4),
      });
    } else {
      cloud.add({
        ...start, vx: side * (35 + 230 * Math.random() ** 1.6), vy: -between(5, 60), rise: between(62, 118),
        from: between(8, 13), to: between(34, 66), life: between(1.2, 2.6), alpha: between(0.3, 0.55),
      });
    }
  };

  // Small wisps torn off the side of the jet, or drifting from the nozzle just after closing.
  const addWisp = (y, alpha) => cloud.add({
    x: between(-5, 5), y, vx: between(-26, 26), vy: between(-10, 30), rise: between(50, 90),
    from: between(4, 7), to: between(16, 30), life: between(0.6, 1.3), alpha, floor: drop,
  });

  return {
    busy: () => !cloud.empty || strength > 0.02,

    step(dt, open) {
      time += dt;
      if (open) { openFor += dt; closedFor = 0; } else { openFor = 0; closedFor += dt; }
      // The valve sputters for a moment before the jet settles, then keeps pulsing slightly.
      const sputter = openFor < 0.5 ? 0.45 + 0.55 * noise(time * 14, 0, 0) : 1;
      const target = open ? sputter * (0.82 + 0.36 * noise(time * 3.1, 5, 0)) : 0;
      strength += (target - strength) * (1 - Math.exp(-dt * (open ? 12 : 16)));

      due += dt * 58 * strength;
      while (due >= 1) { due -= 1; addTrayPuff(); }
      if (Math.random() < dt * 14 * strength) addWisp(between(8, drop * 0.8), 0.3);
      if (!open && closedFor < 0.9 && Math.random() < dt * 22 * (1 - closedFor / 0.9)) addWisp(3, 0.34);
      cloud.step(dt);
    },

    draw(ctx) {
      cloud.draw(ctx);
      if (strength < 0.02) return;
      // Two layers of the jet, swapped many times a second: it hisses instead of standing still.
      for (let layer = 0; layer < 2; layer++) {
        const pick = hash(Math.floor(time * 45), layer, 3);
        ctx.save();
        ctx.translate(0, -1);
        ctx.rotate((pick - 0.5) * 0.09);
        ctx.scale((pick * 8) % 1 < 0.5 ? -1 : 1, 1);
        ctx.globalAlpha = clamp01(strength) * 0.7;
        ctx.drawImage(getJets()[Math.floor(pick * JET_SHAPES)], -13, 0, 26, drop + 7);
        ctx.restore();
      }
    },
  };
}

export const steam = {
  view: { width: 340, height: 440, x: 170, y: 360 },
  maxPixelRatio: 1.5, // steam is soft: more pixels add nothing
  create: createSteam,
};
