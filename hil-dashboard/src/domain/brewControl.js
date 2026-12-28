import { MIN_PRESSURE_BAR, READY_TEMP_C } from './boilerModel';

/**
 * Group button behaviour and brew preconditions for the Interactive Machine.
 *
 * Source: docs/aurelia-hil/14_machine_operation_scenarios.md and 07_simulation_model.md
 *   - Power on -> refill (EVL + PM) until LP is satisfied -> heat until temperature reached -> READY.
 *   - Only a READY machine should be used for a group selection (see boilerWarning).
 *   - Group brew: board opens EVx and turns PM on; the flowmeter pulses only while water flows
 *     (EVx AND PM active). When the dose ends the pulses stop and EVx / PM turn off.
 */

// Per-group button layout (btn_index sent to the Arduino Mega), the same for both groups.
// Every dose key runs the dose programmed on the Aurelia: pour times differ per key and are
// reprogrammed as needed, so the board decides when to stop. The dashboard feeds flow pulses
// until the board closes the valve. Pressing the same key again while it pours sends that key a
// second time, to stop the coffee. Whether the Aurelia does stop is not yet seen on the real board.
export const GROUP_BUTTONS = [
  { index: 0, label: 'Single',   mode: 'board' },
  { index: 1, label: 'Double',   mode: 'board' },
  { index: 2, label: 'Long',     mode: 'board' },
  { index: 3, label: 'Too long', mode: 'board' }, // two long coffees, not manual (user, 26 Dec 2026)
  // Pours until it is pressed again (user, 26 Dec 2026). It did not end a button 3 dose (28 Dec 2026).
  { index: 4, label: 'Stop',     mode: 'manual' },
];

export function getGroupButton(group, index) {
  return GROUP_BUTTONS[index];
}

export const STOP_BUTTON_INDEX = 4;

export const GROUPS = {
  g1: { label: 'Group 1', valve: 'ev1', flowCmd: 'set_flow1', flowInput: 'flow1Hz', noFlowFault: 'no_flow_g1' },
  g2: { label: 'Group 2', valve: 'ev2', flowCmd: 'set_flow2', flowInput: 'flow2Hz', noFlowFault: 'no_flow_g2' },
};

// Hot-water key. The Mega's "hw" button closes relay IN14 (D40), joining BTN20 pins 13 and 17.
// The Aurelia answers on EVHW (Outputs pin 7 -> detector L1 / SO1 -> D25).
export const HOT_WATER_GROUP = 'hw';

// Telemetry older than this is treated as "board not reporting".
export const TELEMETRY_STALE_MS = 2000;
// After a start button, EVx + PM must be detected within this window.
export const VALVE_OPEN_TIMEOUT_MS = 3000;
// After a second press the valve must close within this window: press, debounce and one 500 ms frame.
export const VALVE_CLOSE_TIMEOUT_MS = 1500;

/**
 * Warning for coffee or hot water from a boiler that is not ready, or null. It never holds a press
 * back: the real Aurelia opened EV1 while its display still showed Heating (26 Aug 2026,
 * docs/aurelia-hil/14_machine_operation_scenarios.md, scenario 3), so the board is left to answer.
 */
export function boilerWarning({ simulation, simulatedInputs }) {
  const { boilerTempC, boilerPressureBar } = simulation;
  if (simulatedInputs.temperature === 'missing') {
    return 'Temperature sensor MISSING: the Aurelia cannot tell if the boiler is hot.';
  }
  if (boilerTempC < READY_TEMP_C || boilerPressureBar < MIN_PRESSURE_BAR) {
    return `Boiler not hot enough: ${boilerTempC.toFixed(1)} °C, ${boilerPressureBar.toFixed(2)} bar (needs ${READY_TEMP_C} °C and ${MIN_PRESSURE_BAR} bar).`;
  }
  return simulatedInputs.temperature === 'hot' ? null : 'Temperature sensor set to COLD: the Aurelia still shows HEATING.';
}

/**
 * Conditions for starting a group. Returns a list of { id, label, problem, ok, warnOnly } so the UI
 * can show every check, not only the failures. A warnOnly check never holds a press back.
 */
export function getBrewChecks(hilState, group, nowMs) {
  const { connection, boardOutputs, simulatedInputs, dose } = hilState;
  const g = GROUPS[group];
  const telemetryAge = connection.lastTelemetryAt ? nowMs - connection.lastTelemetryAt : Infinity;

  return [
    {
      id: 'serial',
      label: 'Arduino Mega connected',
      problem: 'Arduino Mega not connected',
      ok: connection.serial === 'connected',
    },
    {
      id: 'telemetry',
      label: 'Board telemetry live',
      problem: 'No live telemetry from the board',
      ok: telemetryAge <= TELEMETRY_STALE_MS,
    },
    {
      id: 'level',
      label: 'Boiler water level OK (LP full)',
      problem: 'Boiler water level is low (LP)',
      ok: simulatedInputs.lp === 'full',
    },
    {
      id: 'refill',
      label: 'No refill in progress (EVL off)',
      problem: 'The boiler is refilling (EVL on)',
      ok: boardOutputs.evl !== 1,
    },
    {
      id: 'boiler',
      label: `Boiler hot and under pressure (${READY_TEMP_C} °C, ${MIN_PRESSURE_BAR} bar)`,
      ok: boilerWarning(hilState) === null,
      warnOnly: true,
    },
    {
      id: 'group_idle',
      label: `${g.label} idle`,
      problem: `${g.label} is busy`,
      ok: !dose[group] && boardOutputs[g.valve] !== 1,
    },
  ];
}

/** Checks that hold back a press that would start the water. Button 5 is not held back by the water level. */
export function failedBrewChecks(hilState, group, index, nowMs) {
  const skip = index === STOP_BUTTON_INDEX ? ['level', 'refill'] : [];
  return getBrewChecks(hilState, group, nowMs).filter((c) => !c.ok && !c.warnOnly && !skip.includes(c.id));
}
