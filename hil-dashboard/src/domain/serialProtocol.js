/**
 * Shared serial protocol definitions for HIL dashboard <-> Arduino Mega communication.
 *
 * Incoming telemetry (Arduino Mega -> Browser):
 *   {"t_ms":12345,"pm":1,"ev1":1,"ev2":0,"evl":0,"heater":0,
 *    "pressure_switch":"heating_demand","lp":"normal",
 *    "flow1_hz":18.5185,"flow1_mode":"good","flow2_hz":0,"flow2_mode":"no_flow","fault":"unknown"}
 *
 * Outgoing commands (Browser -> Arduino Mega):
 *   {"cmd":"set_temp","value":"hot"}
 *   {"cmd":"set_lp","value":"full"}
 *   {"cmd":"set_flow1","value":"good"}
 *   {"cmd":"set_flow2","value":"no_flow"}
 */

// Nominal relay-selected resistance between Aurelia sensor pins 18 and 15.
export const TEMP_COLD_KOHM = 150;
export const TEMP_HOT_KOHM = 5;

// Serial baud rate
export const BAUD_RATE = 115200;

// Outgoing command names
export const CMD = {
  SET_TEMP:  'set_temp',   // values: 'cold' | 'hot' | 'missing'
  SET_LP:    'set_lp',     // values: 'full' | 'low'
  SET_FLOW1: 'set_flow1',  // values: 'good' | 'no_flow' | 'meter_test'
  SET_FLOW2: 'set_flow2',
  FLOW_KEEPALIVE: 'flow_keepalive',
};

/**
 * Parse an incoming JSON telemetry line from the Arduino Mega.
 * Returns a structured object, or null if the line is not valid telemetry.
 */
export function parseTelemetry(line) {
  try {
    const obj = JSON.parse(line.trim());
    if (!Number.isInteger(obj?.t_ms) || obj.t_ms < 0 ||
        ![obj.pm, obj.ev1, obj.ev2, obj.evl].every(bit => bit === 0 || bit === 1)) return null;
    return {
      tMs:              obj.t_ms            ?? null,
      pm:               obj.pm              ?? null,   // 1=on, 0=off
      ev1:              obj.ev1             ?? null,   // 1=open, 0=closed
      ev2:              obj.ev2             ?? null,
      evl:              obj.evl             ?? null,
      heater:           obj.heater          ?? null,   // 1=on, 0=off
      evhw:             obj.evhw            ?? null,
      pressureSwitch:   obj.pressure_switch ?? null,   // 'ok'|'heating_demand'|'unknown'
      lp:               obj.lp              ?? null,   // 'normal'|'low'
      flow1Hz:          Number.isFinite(obj.flow1_hz) && obj.flow1_hz >= 0 ? obj.flow1_hz : null,
      flow2Hz:          Number.isFinite(obj.flow2_hz) && obj.flow2_hz >= 0 ? obj.flow2_hz : null,
      flow1Mode:        obj.flow1_mode      ?? null,
      flow2Mode:        obj.flow2_mode      ?? null,
      pressureBar:      obj.pressure_bar    ?? null,
      tempC:            obj.temp_c          ?? null,
      fault:            obj.fault           ?? null,
    };
  } catch {
    return null;
  }
}

/**
 * Build a newline-terminated sensor command string to send to the Arduino Mega.
 * @param {string} cmd  - one of CMD.SET_TEMP, CMD.SET_LP, etc.
 * @param {string} value - the command value
 */
export function buildSensorCommand(cmd, value) {
  return JSON.stringify({ cmd, value }) + '\n';
}

/** The Mega reports the nominal rate of its active generator. */
export function flowLabel(hz) {
  if (hz == null) return 'Unknown';
  return hz === 0 ? '0 Hz' : `${Number(hz.toFixed(2))} Hz`;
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
