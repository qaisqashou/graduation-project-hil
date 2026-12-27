/**
 * Text for the machine screen on the Interactive page.
 *
 * The dashboard cannot read the real Aurelia display. These messages are worked out from the board
 * valves, the sensor values the dashboard sends and the documented times, so the real display is
 * the reference if the two ever differ. Group 2 is left out because EV2 is not monitored.
 */

export const DOSER_WINDOW_MS = 3000;     // no flow pulse this soon after EV1 opens -> DOSER ERR.
export const DELIVERY_LIMIT_MS = 120000; // dose not complete -> DELIVERY ERROR
export const REFILL_LIMIT_MS = 90000;    // level not reached (about 92 s measured from power-on)
// The board closes the valve at its limit, and telemetry arrives every 0.5 s, so a valve seen
// closing this close to the limit also counts as having reached it.
const LIMIT_TOLERANCE_MS = 1500;

export const DISPLAY_IDLE = {
  brewSince: null,      // when EV1 was seen opening
  pulsesSeen: false,    // a flow pulse was sent during this delivery
  doserCleared: false,  // DOSER ERR. already cleared during this delivery
  brewError: null,      // null | 'doser' | 'delivery', stays until cleared
  refillSince: null,    // when EVL was seen opening
  refillError: false,   // stays until the board works again or the screen is restarted
};

/** Next display state. Returns prev itself when nothing changed. */
export function stepDisplay(prev, { live, ev1Open, evlOpen, flowing, lpFull }, now) {
  if (!live) return DISPLAY_IDLE;
  const next = { ...prev };

  if (ev1Open && prev.brewSince === null) {
    // A new delivery also shows that the board is working, so older errors are gone.
    Object.assign(next, { brewSince: now, pulsesSeen: flowing, doserCleared: false, brewError: null, refillError: false });
  } else if (prev.brewSince !== null) {
    const elapsed = now - prev.brewSince;
    if (ev1Open) {
      if (flowing) next.pulsesSeen = true;
      if (elapsed >= DELIVERY_LIMIT_MS) next.brewError = 'delivery';
      else if (elapsed >= DOSER_WINDOW_MS && !next.pulsesSeen && !prev.doserCleared) next.brewError = 'doser';
    } else {
      if (elapsed >= DELIVERY_LIMIT_MS - LIMIT_TOLERANCE_MS) next.brewError = 'delivery';
      next.brewSince = null;
    }
  }

  if (evlOpen && prev.refillSince === null) {
    Object.assign(next, { refillSince: now, refillError: false });
  } else if (prev.refillSince !== null) {
    const elapsed = now - prev.refillSince;
    if (evlOpen) {
      if (elapsed >= REFILL_LIMIT_MS) next.refillError = true;
    } else {
      if (!lpFull && elapsed >= REFILL_LIMIT_MS - LIMIT_TOLERANCE_MS) next.refillError = true;
      next.refillSince = null;
    }
  }

  return Object.keys(next).every((k) => next[k] === prev[k]) ? prev : next;
}

/** RESET or a coffee key clears a brew error. REFILL ERROR needs a restart. */
export function clearBrewError(display) {
  return display.brewError === null ? display : { ...display, brewError: null, doserCleared: true };
}

const DAYS = ['SUNDAY', 'MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY', 'SATURDAY'];
// Italian month names, as on the machine ("08-MAG-03" in the manual).
const MONTHS = ['GEN', 'FEB', 'MAR', 'APR', 'MAG', 'GIU', 'LUG', 'AGO', 'SET', 'OTT', 'NOV', 'DIC'];
const two = (n) => String(n).padStart(2, '0');

/** Two screen lines: an error or the clock on top, the machine status below. */
export function getDisplayLines(display, temperature, date) {
  if (display.refillError) return { top: 'REFILL ERROR', status: '', error: true, flash: false };
  // The board only knows the probe value it receives: the 5 kOhm "hot" resistor makes it ready.
  const status = temperature === 'missing' ? 'BOIL. PROBE N.C.' : temperature === 'hot' ? 'MACHINE READY' : 'HEATING';
  if (display.brewError === 'doser') return { top: 'DOSER ERR. GR.1', status, error: true, flash: false };
  if (display.brewError === 'delivery') return { top: 'DELIVERY ERROR', status, error: true, flash: true };
  return { top: `${DAYS[date.getDay()]} ${two(date.getHours())}.${two(date.getMinutes())}`, status, error: false, flash: false };
}

// ─── DATE/HOUR menu ──────────────────────────────────────────────────────────

export const CLOCK_FIELDS = ['hour', 'minute', 'day', 'month', 'year'];

export function getClockParts(date) {
  return {
    weekday: DAYS[date.getDay()],
    hour: two(date.getHours()),
    minute: two(date.getMinutes()),
    day: two(date.getDate()),
    month: MONTHS[date.getMonth()],
    year: two(date.getFullYear() % 100),
  };
}

/** Change one clock field by one step. Returns a new Date. */
export function adjustClock(date, field, step) {
  const d = new Date(date);
  if (field === 'hour') d.setHours(d.getHours() + step);
  else if (field === 'minute') d.setMinutes(d.getMinutes() + step);
  else if (field === 'day') d.setDate(d.getDate() + step);
  else {
    // Keep 31 January from jumping to March when the month or year changes.
    const day = d.getDate();
    d.setDate(1);
    if (field === 'month') d.setMonth(d.getMonth() + step);
    else d.setFullYear(d.getFullYear() + step);
    d.setDate(Math.min(day, new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate()));
  }
  return d;
}
