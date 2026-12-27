const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

// This reads only the flat instance/port subset emitted by Quartus's BDF converter.
// It is not an HDL evaluator; the native Quartus reader validates the file format.
function readConvertedSheet(name) {
  const source = fs.readFileSync(path.join(__dirname, name + '.v'), 'utf8');
  const instances = new Map();
  for (const instance of source.matchAll(/^\w+\s+b2v_(\w+)\s*\(([\s\S]*?)\);/gm)) {
    const ports = new Map();
    for (const p of instance[2].matchAll(/\.(\w+)\((\w+)\)/g)) ports.set(p[1], p[2]);
    instances.set(instance[1], ports);
  }
  return instances;
}

function verify(name, count, groups) {
  const instances = readConvertedSheet(name);
  assert.equal(instances.size, count, `${name}: missing/extra native symbol`);
  const nets = [];
  for (const group of groups) {
    const mapped = group.map(([instance, port]) => {
      const net = instances.get(instance)?.get(port);
      assert(net, `${name}: missing connection ${instance}.${port}`);
      return net;
    });
    assert(mapped.every((net) => net === mapped[0]), `${name}: disconnected group ${JSON.stringify(group)}`);
    nets.push(mapped[0]);
  }
  assert.equal(new Set(nets).size, groups.length, `${name}: unrelated wires shorted together`);
  console.log(`${name}: ${count} symbols and ${groups.length} independent connection groups verified.`);
  return instances;
}

const expectedButtons = [
  ['G1_B1', 30, 4, 1, 5], ['G1_B2', 31, 5, 12, 5], ['G1_B3', 32, 6, 3, 5],
  ['G1_B4', 33, 7, 2, 5], ['G1_B5', 34, 8, 1, 7],
  ['G2_B1', 35, 9, 1, 16], ['G2_B2', 36, 10, 12, 16], ['G2_B3', 37, 11, 16, 3],
  ['G2_B4', 38, 12, 16, 2], ['G2_B5', 39, 13, 1, 18], ['HOT_WATER', 40, 14, 13, 17],
];
const expectedMatrixPins = [
  [1, 'BTN20_P1_STAR_COMMON'], [12, 'BTN20_P12_TRIANGLE_COMMON'],
  [3, 'BTN20_P3_SQUARE_COMMON'], [2, 'BTN20_P2_HASH_COMMON'], [13, 'BTN20_P13_HW_COMMON'],
  [5, 'BTN20_P5_G1_B1_4'], [7, 'BTN20_P7_G1_B5'], [16, 'BTN20_P16_G2_B1_4'],
  [18, 'BTN20_P18_G2_B5'], [17, 'BTN20_P17_HW_LINE'],
];

const overview = verify('aurelia_hil_blueprint', 7, [
  [['pi_dashboard', 'USB_SERIAL'], ['mega_controller', 'USB_SERIAL']],
  [['mega_controller', 'D2_TEMP_COLD'], ['sensor_contacts', 'IN2_COLD']],
  [['mega_controller', 'D3_TEMP_HOT'], ['sensor_contacts', 'IN1_HOT']],
  [['mega_controller', 'D4_LEVEL_FULL'], ['sensor_contacts', 'IN3_LEVEL']],
  [['sensor_contacts', 'TEMP_P18'], ['board_under_test', 'P18_TEMP_LINE']],
  [['sensor_contacts', 'TEMP_P15'], ['board_under_test', 'P15_TEMP_SIGNAL']],
  [['sensor_contacts', 'LP_P13'], ['board_under_test', 'P13_LP']],
  [['sensor_contacts', 'LP_GND_P14'], ['board_under_test', 'P14_LP_GND']],
  [['mega_controller', 'D5_FLOW_G1'], ['flow_emulator', 'IN1_G1']],
  [['mega_controller', 'D6_FLOW_G2'], ['flow_emulator', 'IN2_G2']],
  [['flow_emulator', 'P26_DOS1'], ['board_under_test', 'P26_DOS1']],
  [['flow_emulator', 'P25_GND1'], ['board_under_test', 'P25_GND1']],
  [['flow_emulator', 'P23_DOS2'], ['board_under_test', 'P23_DOS2']],
  [['flow_emulator', 'P22_GND2'], ['board_under_test', 'P22_GND2']],
  [['output_telemetry', 'SO5_EV1'], ['mega_controller', 'D22_SENSE_EV1']],
  [['output_telemetry', 'SO4_HEATER'], ['mega_controller', 'D27_SENSE_HEATER']],
  [['output_telemetry', 'SO3_PM'], ['mega_controller', 'D26_SENSE_PM']],
  [['output_telemetry', 'SO2_EVL'], ['mega_controller', 'D24_SENSE_EVL']],
  [['output_telemetry', 'SO1_EVHW'], ['mega_controller', 'D25_SENSE_EVHW']],
  [['output_telemetry', 'L5_EV1'], ['board_under_test', 'P1_EV1']],
  [['output_telemetry', 'L4_HEATER'], ['board_under_test', 'P10_ON_OFF']],
  [['output_telemetry', 'L3_PM'], ['board_under_test', 'P5_PM']],
  [['output_telemetry', 'L2_EVL'], ['board_under_test', 'P6_EVL']],
  [['output_telemetry', 'L1_EVHW'], ['board_under_test', 'P7_EVHW']],
  [['output_telemetry', 'N_ALL_CHANNELS'], ['board_under_test', 'NEUTRAL']],
  ...expectedButtons.map(([id, pin, channel]) => [
    ['mega_controller', `D${pin}_${id}`], ['button_contacts', `IN${channel}_${id}`],
  ]),
  ...expectedMatrixPins.map(([, name]) => [['button_contacts', name], ['board_under_test', name]]),
]);
assert(!overview.get('mega_controller').has('D23_UNWIRED'), 'D23 must remain disconnected');
assert(!overview.get('board_under_test').has('P27_FLOW_SUPPLY_UNUSED'), 'Flow supply P27 must remain disconnected');

verify('relay_sensor_detail', 7, [
  [['mega_relay_pins', 'D2_TEMP_COLD'], ['cold_contact', 'IN']],
  [['mega_relay_pins', 'D3_TEMP_HOT'], ['hot_contact', 'IN']],
  [['mega_relay_pins', 'D4_LEVEL_FULL'], ['level_contact', 'IN']],
  [['board_sensor_connector', 'P18_TEMP_LINE'], ['cold_contact', 'COM'], ['hot_contact', 'COM']],
  [['cold_contact', 'NO'], ['r_cold', 'A']],
  [['hot_contact', 'NO'], ['r_hot', 'A']],
  [['r_cold', 'B'], ['r_hot', 'B'], ['board_sensor_connector', 'P15_TEMP_SIGNAL']],
  [['level_contact', 'COM'], ['board_sensor_connector', 'P13_LP']],
  [['level_contact', 'NO'], ['board_sensor_connector', 'P14_LP_GND']],
]);

verify('button_panel_detail', 13, [
  ...expectedButtons.map(([id, pin]) => [
    ['mega_button_pins', `D${pin}_${id}`], [`button_${id.toLowerCase()}`, 'IN'],
  ]),
  ...expectedMatrixPins.map(([number, name]) => {
    const contacts = [['board_button_connector', name]];
    for (const [id, , , common, line] of expectedButtons) {
      if (common === number) contacts.push([`button_${id.toLowerCase()}`, 'COM']);
      if (line === number) contacts.push([`button_${id.toLowerCase()}`, 'NO']);
    }
    return contacts;
  }),
]);

const power = verify('power_and_isolation', 7, [
  [['pi_dedicated_supply', 'USB_C_POWER'], ['pi_usb_host', 'USB_C_POWER']],
  [['pi_usb_host', 'USB_TO_MEGA'], ['mega_usb_power', 'USB_FROM_PI']],
  [['external_5v_2a', 'PLUS_5V'], ['relay_logic_and_coils', 'VCC_SCREW'],
    ['detector_low_voltage_side', 'VCC_5V']],
  [['external_5v_2a', 'GND_LOGIC'], ['mega_usb_power', 'GND_LOGIC'],
    ['relay_logic_and_coils', 'GND_LOGIC'], ['pc817_input_side_only', 'GND_LOGIC'],
    ['detector_low_voltage_side', 'GND_LOGIC']],
]);
assert(!power.get('pc817_input_side_only').has('VCC_AS_REQUIRED'), 'PC817 must not have a separate VCC feed');
console.log('All native connectivity checks passed. This does not validate physical hardware wiring.');
