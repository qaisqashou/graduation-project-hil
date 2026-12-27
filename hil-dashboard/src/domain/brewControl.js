/**
 * Group button behaviour and brew preconditions for the Interactive Machine.
 *
 * Source: docs/aurelia-hil/14_machine_operation_scenarios.md and 07_simulation_model.md
 *   - Power on -> refill (EVL + PM) until LP is satisfied -> heat until temperature reached -> READY.
 *   - Only a READY machine accepts a group selection.
 *   - Group brew: board opens EVx and turns PM on; the flowmeter pulses only while water flows
 *     (EVx AND PM active). When the dose ends the pulses stop and EVx / PM turn off.
 */

// Per-group button layout (btn_index sent to the Arduino Mega), the same for both groups.
// Every dose key runs the dose programmed on the Aurelia: pour times differ per key and are
// reprogrammed as needed, so the board decides when to stop. The dashboard feeds flow pulses
// until the board closes the valve; pressing the same key again while it pours sends Stop.
export const GROUP_BUTTONS = [
  { index: 0, label: 'Single',   mode: 'board' },
  { index: 1, label: 'Double',   mode: 'board' },
  { index: 2, label: 'Long',     mode: 'board' },
  { index: 3, label: 'Too long', mode: 'board' }, // two long coffees, not manual (user, 26 Dec 2026)
  { index: 4, label: 'Stop',     mode: 'stop' },  // always accepted, ends any delivery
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
// After the dose ends, EVx must close within this window.
export const VALVE_CLOSE_TIMEOUT_MS = 3000;

/**
 * Conditions the machine must satisfy before a group may start brewing.
 * Returns a list of { id, label, ok } so the UI can show every check, not only the failures.
 */
export function getBrewChecks(hilState, group, nowMs) {
  const { connection, boardOutputs, simulatedInputs, dose } = hilState;
  const g = GROUPS[group];
  const telemetryAge = connection.lastTelemetryAt ? nowMs - connection.lastTelemetryAt : Infinity;

  return [
    {
      id: 'serial',
      label: 'Arduino Mega connected',
      ok: connection.serial === 'connected',
    },
    {
      id: 'telemetry',
      label: 'Board telemetry live',
      ok: telemetryAge <= TELEMETRY_STALE_MS,
    },
    {
      id: 'level',
      label: 'Boiler water level OK (LP full)',
      ok: simulatedInputs.lp === 'full',
    },
    {
      id: 'refill',
      label: 'No refill in progress (EVL off)',
      ok: boardOutputs.evl !== 1,
    },
    {
      id: 'temperature',
      label: 'Boiler at temperature (NTC hot)',
      ok: simulatedInputs.temperature === 'hot',
    },
    {
      id: 'group_idle',
      label: `${g.label} idle`,
      ok: !dose[group] && boardOutputs[g.valve] !== 1,
    },
  ];
}

export function failedBrewChecks(hilState, group, nowMs) {
  return getBrewChecks(hilState, group, nowMs).filter((c) => !c.ok);
}
