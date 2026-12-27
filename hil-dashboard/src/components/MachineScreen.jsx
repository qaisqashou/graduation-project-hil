import { useEffect, useRef, useState } from 'react';
import { useHil } from '../context/HilContext';
import { CLOCK_FIELDS, adjustClock, getClockParts, getDisplayLines } from '../domain/displayModel';

const RESET_HOLD_MS = 2000;

// The four small keys under the display on the photo.
const KEYS = [
  { id: 'enter', x: 25.6, label: 'ENTER: open the DATE/HOUR menu, confirm' },
  { id: 'down',  x: 27.7, label: 'Down: decrease the value' },
  { id: 'up',    x: 29.8, label: 'Up: increase the value' },
  { id: 'reset', x: 31.9, label: 'RESET: clear a brew error or leave the menu. Hold 2 s to restart this screen (the real board is not reset)' },
];

/** Machine display and its keys. They change this screen only; nothing is sent to the Aurelia. */
export default function MachineScreen({ now }) {
  const { hilState, dispatch } = useHil();
  const { display, simulation, simulatedInputs } = hilState;
  const on = simulation.boilerLive;
  // null = normal screen, -1 = menu title, 0.. = clock field being changed
  const [menu, setMenu] = useState(null);
  const holdTimer = useRef(null);
  const wasHeld = useRef(false);
  useEffect(() => () => clearTimeout(holdTimer.current), []);

  const date = new Date(now + simulation.clockOffsetMs);

  const startHold = () => {
    wasHeld.current = false;
    clearTimeout(holdTimer.current);
    holdTimer.current = setTimeout(() => {
      wasHeld.current = true;
      setMenu(null);
      dispatch({ type: 'DISPLAY_RESTART' });
    }, RESET_HOLD_MS);
  };
  const endHold = () => clearTimeout(holdTimer.current);

  const pressKey = (id) => {
    if (!on) return;
    if (id === 'enter') {
      setMenu(menu === null ? -1 : menu + 1 < CLOCK_FIELDS.length ? menu + 1 : null);
    } else if (id === 'reset') {
      if (wasHeld.current) wasHeld.current = false; // the hold already restarted the screen
      else if (menu !== null) setMenu(null);
      else dispatch({ type: 'DISPLAY_CLEAR' });
    } else if (menu !== null && menu >= 0) {
      const changed = adjustClock(date, CLOCK_FIELDS[menu], id === 'up' ? 1 : -1);
      dispatch({ type: 'SET_SIMULATION', payload: { clockOffsetMs: simulation.clockOffsetMs + changed.getTime() - date.getTime() } });
    }
  };

  let content;
  if (!on) {
    content = <strong className="screen-off">OFF</strong>;
  } else if (menu === -1) {
    content = <strong>DATE/HOUR</strong>;
  } else if (menu !== null) {
    const parts = getClockParts(date);
    const part = (field) => <span className={CLOCK_FIELDS[menu] === field ? 'screen-flash' : undefined}>{parts[field]}</span>;
    content = (
      <>
        <strong>{parts.weekday} {part('hour')}:{part('minute')}</strong>
        <strong>{part('day')}-{part('month')}-{part('year')}</strong>
      </>
    );
  } else {
    const lines = getDisplayLines(display, simulatedInputs.temperature, date);
    content = (
      <>
        <strong className={`${lines.error ? 'screen-error' : ''} ${lines.flash ? 'screen-flash' : ''}`}>{lines.top}</strong>
        {lines.status && <strong className={lines.status.startsWith('BOIL.') ? 'screen-error' : undefined}>{lines.status}</strong>}
      </>
    );
  }

  return (
    <>
      <div className="live-machine-screen" style={{ left: '23.5%', top: '14.8%', width: '13%', height: '3.5%', transform: 'none', padding: '0.1vw' }}>
        {content}
      </div>
      {KEYS.map((key) => (
        <button
          key={key.id}
          className="machine-hotspot"
          style={{ left: `${key.x}%`, top: '20.4%', width: '2%', height: '1.9%' }}
          title={key.label}
          aria-label={key.label}
          onClick={() => pressKey(key.id)}
          {...(key.id === 'reset' ? { onPointerDown: startHold, onPointerUp: endHold, onPointerLeave: endHold } : {})}
        />
      ))}
    </>
  );
}
