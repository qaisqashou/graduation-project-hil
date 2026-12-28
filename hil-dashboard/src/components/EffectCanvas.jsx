import { useEffect, useRef } from 'react';
import { playEffect } from '../effects/playEffect';

// The machine picture in effect units: 1024 wide, 4:3.
const PICTURE = { width: 1024, height: 768 };
const across = (percent) => (percent / 100) * PICTURE.width;
const down = (percent) => (percent / 100) * PICTURE.height;

/**
 * Draws one effect (steam, hot water or espresso) over the machine picture while `open` is true. For
 * steam `open` is its strength, 0 (closed) to 1.
 * x, y is the nozzle, or the top middle of the espresso glass. tray is the drip tray under a nozzle,
 * and spouts are the outlets above a glass (a constant list, as a new one starts the effect again).
 * All in % of the picture. Keep it mounted: what is already in the air then falls or clears by itself
 * after closing, and a glass keeps its coffee. Visual only.
 */
export default function EffectCanvas({ effect, className, x, y, tray = y, spouts, open }) {
  const canvasRef = useRef(null);
  const playerRef = useRef(null);
  const { view } = effect;

  useEffect(() => {
    const player = playEffect(canvasRef.current, effect, {
      x: across(x),
      y: down(y),
      drop: down(tray - y),
      spouts: spouts?.map((spout) => ({ ...spout, x: across(spout.x - x), y: down(spout.y - y) })),
    });
    playerRef.current = player;
    return () => player.stop();
  }, [effect, x, y, tray, spouts]);

  useEffect(() => {
    playerRef.current.setOpen(open);
  }, [effect, x, y, tray, spouts, open]);

  return (
    <canvas
      ref={canvasRef}
      className={className}
      style={{
        left: `${x - (view.x / PICTURE.width) * 100}%`,
        top: `${y - (view.y / PICTURE.height) * 100}%`,
        width: `${(view.width / PICTURE.width) * 100}%`,
        height: `${(view.height / PICTURE.height) * 100}%`,
      }}
      aria-hidden="true"
    />
  );
}
