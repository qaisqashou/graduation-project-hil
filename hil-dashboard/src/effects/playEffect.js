/**
 * Plays one drawn effect on a canvas. The canvas follows the size it is shown at, and it is only
 * redrawn while there is something moving. With reduced motion it shows still pictures instead.
 *
 * effect.view: the area the canvas covers and where the nozzle (0, 0) sits in it. Lengths are in
 * units of 1 px on a machine picture 1024 px wide; times are in seconds.
 * effect.create(place, redraw) returns { step(dt, open), draw(ctx, scale), busy() }. open is true or
 * false, or a strength from 0 to 1. The scene calls redraw when an image it needs has loaded. One that
 * fills up also has skip(seconds, open), for time in which nothing was drawn.
 */
const LONGEST_FRAME = 0.25; // s played after a pause; anything longer is skipped
const STILL_AHEAD = 2.5;    // s a still picture is run ahead, so the flow has settled

export function playEffect(canvas, effect, place) {
  const { view, maxPixelRatio } = effect;
  const ctx = canvas.getContext('2d');
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const scene = effect.create(place, draw);
  let open = false;
  let frame = 0;
  let timer = 0;
  let last = 0; // moment the scene has been played up to, ms

  function draw() {
    const scale = canvas.width / view.width;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    // On a whole pixel, so a picture made at screen resolution stays sharp.
    ctx.setTransform(scale, 0, 0, scale, Math.round(view.x * scale), Math.round(view.y * scale));
    scene.draw(ctx, scale);
  }

  /** Keeps real time when frames come slowly, or not at all while the page is hidden. */
  function playUntil(now) {
    const passed = (now - last) / 1000;
    if (passed <= 0) return;
    // In steps small enough to stay smooth.
    for (let left = Math.min(LONGEST_FRAME, passed); left > 0; left -= 0.033) scene.step(Math.min(0.033, left), open);
    if (passed > LONGEST_FRAME) scene.skip?.(passed - LONGEST_FRAME, open);
    last = now;
  }

  function tick(now) {
    playUntil(now);
    draw();
    frame = open || scene.busy() ? requestAnimationFrame(tick) : 0;
  }

  /** Reduced motion: the settled flow, or what is left after it. Something that fills up is shown again every second. */
  function showStill() {
    clearInterval(timer);
    timer = 0;
    for (let t = 0; open ? t < STILL_AHEAD : scene.busy() && t < 20; t += 1 / 60) scene.step(1 / 60, open);
    draw();
    if (open && scene.skip) {
      last = performance.now() + STILL_AHEAD * 1000;
      timer = setInterval(() => { playUntil(performance.now()); draw(); }, 1000);
    }
  }

  const observer = new ResizeObserver(() => {
    const ratio = Math.min(window.devicePixelRatio || 1, maxPixelRatio);
    canvas.width = Math.max(1, Math.round(canvas.clientWidth * ratio));
    canvas.height = Math.max(1, Math.round(canvas.clientHeight * ratio));
    draw();
  });
  observer.observe(canvas);

  return {
    setOpen(next) {
      if (frame || timer) playUntil(performance.now());
      open = next;
      if (still) {
        showStill();
      } else if (open && !frame) {
        last = performance.now();
        frame = requestAnimationFrame(tick);
      }
    },
    stop() {
      cancelAnimationFrame(frame);
      clearInterval(timer);
      observer.disconnect();
    },
  };
}
