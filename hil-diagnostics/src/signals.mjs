const signals = {};
const detector = (name, pin, channel, input) => {
  signals[name] = { field: name, origin: 'isolated AC detector', unit: 'bit', active: 'LOW at Mega input',
    terminals: `Aurelia AC Outputs ${pin} / machine Neutral → L${channel}/N${channel} → SO${channel} / Mega GND → D${input}`,
    limit: 'Selected wiring. A detector indication cannot establish load current, motion or actual voltage.' };
};
detector('ev1', 1, 5, 22);
detector('ev2', 2, 4, 23);
detector('pm', 5, 3, 26);
detector('evl', 6, 2, 24);
detector('evhw', 7, 1, 25);
for (const [group, pin, terminals] of [[1, 5, '26/25'], [2, 6, '23/22']]) {
  for (const [suffix, field, unit] of [['hz', 'Hz', 'Hz'], ['mode', 'Mode', 'mode']]) {
    signals[`flow${group}_${suffix}`] = { field: `flow${group}${field}`, origin: 'Mega pulse generator', unit,
      terminals: `D${pin}/Mega GND → PC817 CH${group} → Aurelia sensor Inputs ${terminals} (DOS/GND)`,
      active: 'HIGH drives opto input', limit: 'Generator state only. No board-side pulse counter.' };
  }
}
Object.assign(signals, {
  lp: { field: 'lp', origin: 'firmware commanded LP', unit: 'state', terminals: 'D4/IN3 → sensor Inputs 13/14', limit: 'No contact feedback.' },
  temp_c: { field: 'tempC', origin: 'firmware temperature preset', unit: '°C', terminals: 'D2/D3 → sensor Inputs 18/15', limit: 'Preset, missing and cold can both read 20.' },
  heater: { field: 'heater', origin: 'unwired', terminals: 'SO6/D27 unused', unit: 'bit' },
  pressure_bar: { field: 'pressureBar', origin: 'unwired', terminals: 'No pressure transducer', unit: 'bar' },
  pressure_switch: { field: 'pressureSwitch', origin: 'unwired', terminals: 'No selected pressure input', unit: 'state' },
  fault: { field: 'fault', origin: 'unwired', terminals: 'No Aurelia display/alarm input', unit: 'state' },
});
export const signalNames = Object.keys(signals);
export function describeSignal(name) {
  if (!Object.hasOwn(signals, name)) throw new Error('Unknown signal');
  return { name, ...signals[name], verification: 'not verified by this observer',
    reference: 'docs/aurelia-hil/20_current_wiring_map.md', firmware: 'hil_firmware/hil_firmware.ino' };
}
