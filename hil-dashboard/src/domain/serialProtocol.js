/**
 * Shared serial protocol definitions for HIL dashboard <-> Arduino Mega communication.
 *
 * Incoming telemetry (Arduino Mega -> Browser), every 500 ms:
 *   {"t_ms":12345,"pm":1,"ev1":1,"ev2":0,"evl":0,"evhw":0,"heater":0,
 *    "pressure_switch":"heating_demand","lp":"normal",
 *    "flow1_hz":18.5,"flow2_hz":0,"pressure_bar":1.2,"temp_c":92.0,"fault":"none"}
 *   evhw = hot-water valve: board Outputs pin 7 -> detector L1 -> SO1 -> Mega D25.
 *
 * Outgoing commands (Browser -> Arduino Mega):
 *   {"cmd":"set_temp","value":"hot"}
 *   {"cmd":"set_lp","value":"full"}
 *   {"cmd":"set_flow1","value":"good"}
 *   {"cmd":"set_flow2","value":"no_flow"}
 *   {"cmd":"flow_keepalive"}
 *   {"cmd":"btn_press","group":"g1"|"g2","btn_index":0-4}  (relay closed for 250 ms)
 *   {"cmd":"btn_press","group":"hw","btn_index":0}         (hot-water key: IN14 / D40, BTN20 13-17)
 */

// Good flow pulse rate (optocoupler pulses via PC817)
export const FLOW_GOOD_HZ = 18.5;
export const FLOW_NONE_HZ = 0;

// Nominal relay-selected resistance between Aurelia sensor pins 18 and 15.
export const TEMP_COLD_KOHM = 150;
export const TEMP_HOT_KOHM = 5;

// Heater Enable: board Outputs pin 10 (ON/OFF) -> detector L4 -> SO4 -> Mega D27 (telemetry "heater").
// Wired by the operator on 27 December 2026. Set to false if the channel is disconnected: D27 then
// floats high and always reads 0, which would look like a real OFF.
export const HEATER_ENABLE_WIRED = true;

// Serial baud rate
export const BAUD_RATE = 115200;

// Outgoing command names
export const CMD = {
  SET_TEMP:  'set_temp',   // values: 'cold' | 'hot' | 'missing'
  SET_LP:    'set_lp',     // values: 'full' | 'low'
  SET_FLOW1: 'set_flow1',  // values: 'good' | 'no_flow'
  SET_FLOW2: 'set_flow2',  // values: 'good' | 'no_flow'
  FLOW_KEEPALIVE: 'flow_keepalive', // renews brew channels already armed by the Mega
};

/**
 * Parse an incoming JSON telemetry line from the Arduino Mega.
 * Returns a structured object, or null if the line is not valid telemetry.
 */
export function parseTelemetry(line) {
  try {
    const obj = JSON.parse(line.trim());
    return {
      tMs:              obj.t_ms            ?? null,
      pm:               obj.pm              ?? null,   // 1=on, 0=off
      ev1:              obj.ev1             ?? null,   // 1=open, 0=closed
      ev2:              obj.ev2             ?? null,
      evl:              obj.evl             ?? null,
      heater:           obj.heater          ?? null,   // D27, see HEATER_ENABLE_WIRED
      evhw:             obj.evhw            ?? null,
      pressureSwitch:   obj.pressure_switch ?? null,   // 'ok'|'heating_demand'|'unknown'
      lp:               obj.lp              ?? null,   // 'normal'|'low'
      flow1Hz:          obj.flow1_hz        ?? null,
      flow2Hz:          obj.flow2_hz        ?? null,
      pressureBar:      obj.pressure_bar    ?? null,
      tempC:            obj.temp_c          ?? null,
      fault:            obj.fault           ?? null,   // 'none' | fault id string
    };
  } catch {
    return null;
  }
}

/**
 * Build a newline-terminated sensor command string to send to the Arduino Mega.
 * @param {string} cmd  - one of CMD.SET_TEMP, CMD.SET_LP, etc.
 * @param {string} [value] - the command value, when required
 */
export function buildSensorCommand(cmd, value) {
  return JSON.stringify({ cmd, value }) + '\n';
}

/**
 * Map a flow UI state string to Hz value.
 * Only two states are valid in this dashboard version (low-flow threshold not yet measured).
 */
export function flowStateToHz(state) {
  return state === 'good' ? FLOW_GOOD_HZ : FLOW_NONE_HZ;
}

/** Map a flow Hz value back to a UI state label. */
export function flowHzToState(hz) {
  return hz > 0 ? 'good' : 'no_flow';
}

/** Map a board output integer (0/1) to a readable ON/OFF label. */
export function boardOutputLabel(value) {
  if (value === null || value === undefined) return 'UNKNOWN';
  return value === 1 ? 'ON' : 'OFF';
}

/** Map a valve integer (0/1) to a readable OPEN/CLOSED label. */
export function valveLabel(value) {
  if (value === null || value === undefined) return 'UNKNOWN';
  return value === 1 ? 'OPEN' : 'CLOSED';
}
