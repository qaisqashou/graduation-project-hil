/**
 * Steam from one wand, as strong as the boiler pressure allows. Strong steam is a fast jet from the
 * nozzle to the drip tray, then a dense cloud that spreads over the tray, billows up around the wand
 * and thins into wisps. Weak steam is a short, thin jet that is lost in the air above the tray.
 * Closing the valve cuts the jet, and the cloud that is already out clears on its own.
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
  let power = 0;    // how hard the pressure drives the steam, up to 1; kept while the jet dies away
  let strength = 0; // of the jet itself: 0 closed .. about 1, sputtering
  let openFor = 0;
  let closedFor = 0;
  let time = Math.random() * 100;
  let due = 0;      // puffs waiting to be released

  const reach = () => Math.min(drop + 7, drop * (0.3 + 0.86 * power));

  // Strong: the jet hits the tray and is thrown out to both sides, hugging the grate before it lifts.
  // One puff in three is caught in the updraught by the wand and climbs much higher.
  const addTrayPuff = () => {
    const side = Math.random() < 0.5 ? -1 : 1;
    const start = { x: side * between(0, 9), y: drop + between(-5, 4), floor: drop + between(-2, 6) };
    if (Math.random() < 0.34) {
      cloud.add({
        ...start, vx: side * between(20, 140), vy: -between(30, 110), rise: between(105, 190),
        from: between(11, 17), to: between(54, 90), life: between(1.8, 3.3), alpha: between(0.36, 0.62),
      });
    } else {
      cloud.add({
        ...start, vx: side * (40 + 260 * Math.random() ** 1.5), vy: -between(5, 60), rise: between(62, 120),
        from: between(10, 16), to: between(40, 72), life: between(1.3, 2.7), alpha: between(0.5, 0.85),
      });
    }
  };

  // Weak: the jet has lost its speed before the tray, and its end curls away in thin wisps.
  const addLoosePuff = () => cloud.add({
    x: between(-5, 5), y: reach() * between(0.7, 1), vx: between(-55, 55), vy: between(0, 45), rise: between(45, 85),
    from: between(5, 8), to: between(20, 40), life: between(1, 2.1), alpha: between(0.4, 0.65), floor: drop,
  });

  // Small wisps torn off the side of the jet, or drifting from the nozzle just after closing.
  const addWisp = (y, alpha) => cloud.add({
    x: between(-5, 5), y, vx: between(-26, 26), vy: between(-10, 30), rise: between(50, 90),
    from: between(4, 7), to: between(16, 30), life: between(0.6, 1.3), alpha, floor: drop,
  });

  return {
    busy: () => !cloud.empty || strength > 0.02,

    /** open: 0 closed, up to 1 for steam at full pressure. */
    step(dt, open) {
      time += dt;
      // Opening the valve starts at the present pressure. While it stays open the pressure changes slowly.
      if (open) power = openFor === 0 ? open : power + (open - power) * (1 - Math.exp(-dt * 4));
      if (open) { openFor += dt; closedFor = 0; } else { openFor = 0; closedFor += dt; }
      // The valve sputters for a moment before the jet settles, then keeps pulsing slightly.
      const sputter = openFor < 0.5 ? 0.45 + 0.55 * noise(time * 14, 0, 0) : 1;
      const target = open ? sputter * (0.82 + 0.36 * noise(time * 3.1, 5, 0)) : 0;
      strength += (target - strength) * (1 - Math.exp(-dt * (open ? 12 : 16)));

      const onTray = smooth(0.5, 0.95, power); // share of the steam that still reaches the tray
      due += dt * strength * (28 + 42 * onTray);
      while (due >= 1) { due -= 1; if (Math.random() < onTray) addTrayPuff(); else addLoosePuff(); }
      if (Math.random() < dt * 14 * strength) addWisp(between(8, reach() * 0.8), 0.3);
      if (!open && closedFor < 0.9 && Math.random() < dt * 22 * (1 - closedFor / 0.9)) addWisp(3, 0.34);
      cloud.step(dt);
    },

    draw(ctx) {
      cloud.draw(ctx);
      if (strength < 0.02) return;
      // Two layers of the jet, swapped many times a second: it hisses instead of standing still.
      const width = 14 + 20 * power;
      for (let layer = 0; layer < 2; layer++) {
        const pick = hash(Math.floor(time * 45), layer, 3);
        ctx.save();
        ctx.translate(0, -1);
        ctx.rotate((pick - 0.5) * 0.09);
        ctx.scale((pick * 8) % 1 < 0.5 ? -1 : 1, 1);
        ctx.globalAlpha = clamp01(strength) * (0.45 + 0.5 * power);
        ctx.drawImage(getJets()[Math.floor(pick * JET_SHAPES)], -width / 2, 0, width, reach());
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
