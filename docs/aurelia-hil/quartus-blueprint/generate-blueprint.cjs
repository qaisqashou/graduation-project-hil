const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

const root = __dirname;
const quote = (value) => JSON.stringify(value);
const pt = ([x, y]) => `(pt ${x} ${y})`;
const textWidth = (value, size) => Math.ceil(value.length * size * 0.9);
const textHeight = (size) => Math.ceil(size * 1.7);

function textNode(value, x, y, size = 10, bold = false, invisible = false) {
  return `(text ${quote(value)} (rect ${x} ${y} ${x + textWidth(value, size)} ${y + textHeight(size)})` +
    `(font "Arial" (font_size ${size})${bold ? '(bold)' : ''})${invisible ? '(invisible)' : ''})`;
}

function lineNode(a, b, width = 1) {
  return `(line ${pt(a)}${pt(b)}(line_width ${width}))`;
}

function port(name, side, y, type = 'bidir') {
  return { name, side, y, type };
}

function box(name, instance, x, y, w, h, ports = [], notes = [], isolation = false) {
  return { name, instance, x, y, w, h, ports, notes, isolation };
}

function symbolNode(block, library = false) {
  const { name, instance, x, y, w, h, ports, notes, isolation } = block;
  const compactHeader = ports.some((p) => p.y < 64);
  const titleY = compactHeader ? 8 : 14;
  const headerY = compactHeader ? 32 : 48;
  const rect = library ? `64 64 ${64 + w} ${64 + h}` : `${x} ${y} ${x + w} ${y + h}`;
  const parts = [
    `(symbol (rect ${rect})`,
    textNode(name, 32, titleY, 10, true),
    textNode(library ? 'inst' : instance, 32, h - 24, 8),
  ];
  for (const p of ports) {
    const px = p.side === 'left' ? 0 : w;
    const tx = p.side === 'left' ? 32 : w - 32 - textWidth(p.name, 8);
    assert(tx >= 32, `Port label too wide: ${name}.${p.name}`);
    const end = p.side === 'left' ? 16 : w - 16;
    parts.push(`(port ${pt([px, p.y])}(${p.type})` +
      textNode(p.name, tx, p.y - 8, 8, false, true) +
      textNode(p.name, tx, p.y - 8, 8) +
      lineNode([px, p.y], [end, p.y]) + ')');
  }
  // Quartus requires drawing text records before the line/shape records.
  const drawing = notes.map((note) => {
    assert(note.x + textWidth(note.value, note.size || 9) <= w - 24,
      `Note too wide: ${name}: ${note.value}`);
    return textNode(note.value, note.x, note.y, note.size || 9, note.bold);
  });
  drawing.push(
    lineNode([16, 0], [w - 16, 0]),
    lineNode([w - 16, 0], [w - 16, h]),
    lineNode([w - 16, h], [16, h]),
    lineNode([16, h], [16, 0]),
    lineNode([16, headerY], [w - 16, headerY]),
  );
  if (isolation) {
    const isolationEnd = Math.min(h - 40, Math.max(...ports.map((p) => p.y)) + 32);
    for (let iy = 64; iy < isolationEnd; iy += 24) {
      drawing.push(lineNode([w / 2, iy], [w / 2, Math.min(iy + 10, isolationEnd)]));
    }
  }
  parts.push(`(drawing ${drawing.join('\n')})`, ')');
  return parts.join('\n');
}

class Sheet {
  constructor(name, title, subtitle, width, height) {
    Object.assign(this, { name, width, height });
    this.blocks = [];
    this.wires = [];
    this.labels = [];
    this.dots = [];
    this.label(title, 64, 32, 18, true);
    this.label(subtitle, 64, 76, 11);
    this.label('ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards', 64, 108, 10);
    this.label('CONNECTION BLUEPRINT / EXTERNAL HARDWARE / NOT AN FPGA IMPLEMENTATION', 64, 132, 8);
  }

  add(block) {
    assert(!this.blocks.some((b) => b.instance === block.instance), 'Duplicate instance');
    this.blocks.push(block);
    return block;
  }

  endpoint(block, name) {
    const p = block.ports.find((candidate) => candidate.name === name);
    assert(p, `Missing port: ${block.name}.${name}`);
    return [block.x + (p.side === 'left' ? 0 : block.w), block.y + p.y];
  }

  connect(a, ap, b, bp, bends = []) {
    const points = [this.endpoint(a, ap), ...bends, this.endpoint(b, bp)];
    for (let i = 1; i < points.length; i++) {
      assert(points[i - 1][0] === points[i][0] || points[i - 1][1] === points[i][1], 'Non-orthogonal wire');
      this.wires.push({ a: points[i - 1], b: points[i] });
    }
  }

  label(value, x, y, size = 10, bold = false) {
    this.labels.push({ value, x, y, size, bold });
  }

  junction(x, y) {
    this.dots.push([x, y]);
  }

  save() {
    // The embedded symbol graphics make the BDF independent of library search paths.
    const bdf = [
      '// ECB-HIL-AI documentation diagram. Edit using the Quartus schematic editor.',
      '(header "graphic" (version "1.1"))',
      ...this.blocks.map((b) => symbolNode(b)),
      ...this.wires.map(({ a, b }) => `(connector ${pt(a)}${pt(b)})`),
      ...this.dots.map((p) => `(junction ${pt(p)})`),
      ...this.labels.map((t) => textNode(t.value, t.x, t.y, t.size, t.bold)),
    ].join('\n') + '\n';
    fs.writeFileSync(path.join(root, this.name + '.bdf'), bdf);
    for (const block of this.blocks) {
      fs.writeFileSync(path.join(root, 'symbols', block.name + '.bsf'),
        '(header "symbol" (version "1.1"))\n' + symbolNode(block, true) + '\n');
    }
    fs.writeFileSync(path.join(root, 'previews', this.name + '.svg'), this.svg());
  }

  svg() {
    const escape = (s) => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
    const items = [`<svg xmlns="http://www.w3.org/2000/svg" width="${this.width}" height="${this.height}" viewBox="0 0 ${this.width} ${this.height}">`,
      '<rect width="100%" height="100%" fill="white"/>'];
    const line = (a, b, color = '#454b50', extra = '') => items.push(
      `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="${color}" stroke-width="1.5" ${extra}/>`);
    const text = (t, ox = 0, oy = 0, color = '#24292d') => items.push(
      `<text x="${ox + t.x}" y="${oy + t.y + t.size * 1.3}" font-family="Arial, sans-serif" font-size="${t.size * 1.333}" font-weight="${t.bold ? '700' : '400'}" fill="${color}">${escape(t.value)}</text>`);
    for (const wire of this.wires) line(wire.a, wire.b);
    for (const b of this.blocks) {
      const compactHeader = b.ports.some((p) => p.y < 64);
      const titleY = compactHeader ? 8 : 14;
      const headerY = compactHeader ? 32 : 48;
      items.push(`<rect x="${b.x + 16}" y="${b.y}" width="${b.w - 32}" height="${b.h}" fill="white" stroke="#454b50" stroke-width="1.5"/>`);
      items.push(`<rect x="${b.x + 17}" y="${b.y + 1}" width="${b.w - 34}" height="${headerY - 2}" fill="#edf3f3"/>`);
      line([b.x + 16, b.y + headerY], [b.x + b.w - 16, b.y + headerY]);
      text({ value: b.name, x: 32, y: titleY, size: 10, bold: true }, b.x, b.y);
      text({ value: b.instance, x: 32, y: b.h - 24, size: 8 }, b.x, b.y, '#697278');
      if (b.isolation) {
        const end = Math.min(b.h - 40, Math.max(...b.ports.map((p) => p.y)) + 32);
        line([b.x + b.w / 2, b.y + 64], [b.x + b.w / 2, b.y + end], '#a04136', 'stroke-dasharray="10 14"');
      }
      for (const p of b.ports) {
        const px = p.side === 'left' ? 0 : b.w;
        const ex = p.side === 'left' ? 16 : b.w - 16;
        line([b.x + px, b.y + p.y], [b.x + ex, b.y + p.y]);
        const tx = p.side === 'left' ? 32 : b.w - 32 - textWidth(p.name, 8);
        text({ value: p.name, x: tx, y: p.y - 8, size: 8 }, b.x, b.y);
      }
      for (const note of b.notes) text({ ...note, size: note.size || 9 }, b.x, b.y);
    }
    for (const p of this.dots) items.push(`<circle cx="${p[0]}" cy="${p[1]}" r="4" fill="#24292d"/>`);
    for (const t of this.labels) text(t);
    return items.join('\n') + '\n</svg>\n';
  }
}

const note = (value, x, y, size = 8, bold = false) => ({ value, x, y, size, bold });
fs.mkdirSync(path.join(root, 'symbols'), { recursive: true });
fs.mkdirSync(path.join(root, 'previews'), { recursive: true });

// Button contact pairs follow the verified 20-pin mapping in document 15.
// Canonical single 16-channel board: sensors IN1-IN3, buttons IN4-IN14.
const buttonMapping = [
  { id: 'G1_B1', arduino: 30, channel: 4, comPin: 1, noPin: 5 },
  { id: 'G1_B2', arduino: 31, channel: 5, comPin: 12, noPin: 5 },
  { id: 'G1_B3', arduino: 32, channel: 6, comPin: 3, noPin: 5 },
  { id: 'G1_B4', arduino: 33, channel: 7, comPin: 2, noPin: 5 },
  { id: 'G1_B5', arduino: 34, channel: 8, comPin: 1, noPin: 7 },
  { id: 'G2_B1', arduino: 35, channel: 9, comPin: 1, noPin: 16 },
  { id: 'G2_B2', arduino: 36, channel: 10, comPin: 12, noPin: 16 },
  { id: 'G2_B3', arduino: 37, channel: 11, comPin: 16, noPin: 3 },
  { id: 'G2_B4', arduino: 38, channel: 12, comPin: 16, noPin: 2 },
  { id: 'G2_B5', arduino: 39, channel: 13, comPin: 1, noPin: 18 },
  { id: 'HOT_WATER', arduino: 40, channel: 14, comPin: 13, noPin: 17 },
];
const buttonMatrixPins = [
  [1, 'STAR_COMMON'], [12, 'TRIANGLE_COMMON'], [3, 'SQUARE_COMMON'], [2, 'HASH_COMMON'],
  [13, 'HW_COMMON'], [5, 'G1_B1_4'], [7, 'G1_B5'], [16, 'G2_B1_4'], [18, 'G2_B5'], [17, 'HW_LINE'],
].map(([number, label]) => ({ number, name: `BTN20_P${number}_${label}` }));
const buttonArduinoPort = (button) => `D${button.arduino}_${button.id}`;
const buttonInputPort = (button) => `IN${button.channel}_${button.id}`;

const overview = new Sheet('aurelia_hil_blueprint', 'ECB-HIL-AI - Aurelia 04900714 Full Connection Blueprint',
  'Sheet 1 of 4 | Canonical wiring: document 20 | One 16-channel relay board; buttons IN4-IN14 / D30-D40', 2320, 2656);
overview.label('DASHBOARD', 80, 160, 12, true);
overview.label('REAL-TIME CONTROLLER', 496, 160, 12, true);
overview.label('ISOLATED INTERFACES', 1096, 160, 12, true);
overview.label('BOARD UNDER TEST', 1816, 160, 12, true);

const pi = overview.add(box('Raspberry_Pi_5', 'pi_dashboard', 64, 224, 288, 336,
  [port('USB_SERIAL', 'right', 96)], [
    note('4 GB RAM', 32, 64), note('Dashboard / simulation / logs', 32, 144),
    note('Commands + telemetry: JSON', 32, 176), note('Dedicated USB-C power', 32, 224),
    note('USB is a cable interface;', 32, 256), note('not a GPIO TX/RX wire.', 32, 280),
  ]));
const mega = overview.add(box('Arduino_Mega', 'mega_controller', 480, 224, 360, 2176,
  [port('USB_SERIAL', 'left', 96),
    port('D2_TEMP_COLD', 'right', 96, 'output'), port('D3_TEMP_HOT', 'right', 144, 'output'),
    port('D4_LEVEL_FULL', 'right', 192, 'output'), port('D5_FLOW_G1', 'right', 544, 'output'),
    port('D6_FLOW_G2', 'right', 592, 'output'), port('D22_SENSE_EV1', 'right', 976, 'input'),
    port('D27_SENSE_HEATER', 'right', 1024, 'input'), port('D26_SENSE_PM', 'right', 1072, 'input'),
    port('D24_SENSE_EVL', 'right', 1120, 'input'), port('D25_SENSE_EVHW', 'right', 1168, 'input'),
    port('D23_UNWIRED', 'right', 1264, 'input'),
    ...buttonMapping.map((button, i) => port(buttonArduinoPort(button), 'right', 1536 + i * 48, 'output'))], [
    note('DIGITAL OUTPUTS -> RELAYS', 32, 56, 10, true),
    note('Never enable D2 + D3 together.', 32, 248), note('Normalize module active level.', 32, 280),
    note('DIGITAL OUTPUTS -> PULSES', 32, 488, 10, true),
    note('Good flow: regular pulses.', 32, 672), note('No flow: stop pulses.', 32, 704),
    note('DIGITAL INPUTS <- DETECTORS', 32, 920, 10, true),
    note('D23: unwired.', 32, 1304), note('Power / logic GND: sheet 3.', 32, 1336),
    note('BUTTON OUTPUTS -> RELAYS', 32, 1456, 10, true),
    note('D30-D40: relay IN4-IN14.', 32, 2064),
    note('Momentary press; default released.', 32, 2096),
  ]));
const relay = overview.add(box('Relay_16CH_CH1_to_CH3', 'sensor_contacts', 1080, 248, 440, 352,
  [port('IN2_COLD', 'left', 72, 'input'), port('IN1_HOT', 'left', 120, 'input'),
    port('IN3_LEVEL', 'left', 168, 'input'), port('TEMP_P18', 'right', 72),
    port('TEMP_P15', 'right', 120), port('LP_P13', 'right', 168), port('LP_GND_P14', 'right', 216)], [
    note('LOGIC SIDE', 32, 50, 7, true), note('CONTACT SIDE', 272, 50, 7, true),
    note('CH2: 150k cold', 32, 256), note('CH1: 5k hot', 232, 256),
    note('Same 16CH board; CH3: LP full', 32, 288),
  ], true));
const pc = overview.add(box('PC817_Module_2CH', 'flow_emulator', 1080, 688, 440, 368,
  [port('IN1_G1', 'left', 80, 'input'), port('IN2_G2', 'left', 128, 'input'),
    port('P26_DOS1', 'right', 80), port('P25_GND1', 'right', 128),
    port('P23_DOS2', 'right', 176), port('P22_GND2', 'right', 224)], [
    note('LED INPUTS', 32, 52, 8, true), note('ISOLATED OUTPUTS', 252, 52, 8, true),
    note('SELECTED FLOW WIRING', 32, 256, 9, true),
    note('Verify OUT/G, jumpers and pulse acceptance.', 32, 288),
    note('CH1: P26-P25; CH2: P23-P22', 32, 320),
  ], true));
const detector = overview.add(box('AC_Detector_5CH', 'output_telemetry', 1080, 1120, 440, 464,
  [port('SO5_EV1', 'left', 80, 'output'), port('SO4_HEATER', 'left', 128, 'output'),
    port('SO3_PM', 'left', 176, 'output'), port('SO2_EVL', 'left', 224, 'output'),
    port('SO1_EVHW', 'left', 272, 'output'), port('L5_EV1', 'right', 80),
    port('L4_HEATER', 'right', 128), port('L3_PM', 'right', 176),
    port('L2_EVL', 'right', 224), port('L1_EVHW', 'right', 272),
    port('N_ALL_CHANNELS', 'right', 320)], [
    note('LOGIC OUTPUTS', 32, 52, 8, true), note('220/230 VAC INPUTS', 248, 52, 8, true),
    note('As built: L1-L5 <- P7,P6,P5,P10,P1; N1-N5 -> main N.', 32, 368),
    note('Rated isolation required; read-only.', 32, 400),
  ], true));
const buttonBank = overview.add(box('Relay_16CH_CH4_to_CH14', 'button_contacts', 1080, 1680, 440, 704,
  [...buttonMapping.map((button, i) => port(buttonInputPort(button), 'left', 80 + i * 48, 'input')),
    ...buttonMatrixPins.map((pin, i) => port(pin.name, 'right', 80 + i * 48))], [
    note('LOGIC INPUTS', 32, 52, 8, true), note('20-PIN DRY CONTACTS', 248, 52, 8, true),
    note('11 used button relay channels; detail: sheet 4.', 32, 608),
    note('Five Group 1, five Group 2, one hot water.', 32, 640),
    note('Same board as sensor CH1-CH3; CH15/16 spare.', 32, 664),
  ], true));
const board = overview.add(box('Aurelia_Board_04900714', 'board_under_test', 1800, 224, 440, 2176,
  [port('P18_TEMP_LINE', 'left', 96), port('P15_TEMP_SIGNAL', 'left', 144),
    port('P13_LP', 'left', 192), port('P14_LP_GND', 'left', 240),
    port('P26_DOS1', 'left', 544, 'input'), port('P25_GND1', 'left', 592),
    port('P23_DOS2', 'left', 640, 'input'), port('P22_GND2', 'left', 688),
    port('P27_FLOW_SUPPLY_UNUSED', 'left', 736), port('P1_EV1', 'left', 976, 'output'),
    port('P10_ON_OFF', 'left', 1024, 'output'), port('P5_PM', 'left', 1072, 'output'),
    port('P6_EVL', 'left', 1120, 'output'), port('P7_EVHW', 'left', 1168, 'output'),
    port('NEUTRAL', 'left', 1216),
    ...buttonMatrixPins.map((pin, i) => port(pin.name, 'left', 1536 + i * 48))], [
    note('TEMPERATURE / WATER LEVEL', 32, 56, 10, true),
    note('Pin numbers follow source blueprint.', 32, 304),
    note('FLOWMETER INTERFACE', 32, 488, 10, true),
    note('P27 unused; isolated G -> P25/P22.', 32, 800),
    note('AC OUTPUTS -> HIL (READ-ONLY)', 32, 920, 10, true),
    note('Board power: use service diagram.', 32, 1304),
    note('Board GND is not Arduino GND.', 32, 1336),
    note('20-PIN BUTTON CONNECTOR', 32, 1456, 10, true),
    note('BTN20 pins are ribbon-cable pins.', 32, 2064),
    note('Dry contacts only; no injected 5V.', 32, 2096),
  ]));

overview.connect(pi, 'USB_SERIAL', mega, 'USB_SERIAL');
overview.label('USB serial', 368, 288, 9);
for (const [from, to] of [['D2_TEMP_COLD', 'IN2_COLD'], ['D3_TEMP_HOT', 'IN1_HOT'], ['D4_LEVEL_FULL', 'IN3_LEVEL']]) {
  overview.connect(mega, from, relay, to);
}
for (const [from, to] of [['TEMP_P18', 'P18_TEMP_LINE'], ['TEMP_P15', 'P15_TEMP_SIGNAL'], ['LP_P13', 'P13_LP'], ['LP_GND_P14', 'P14_LP_GND']]) {
  overview.connect(relay, from, board, to);
}
overview.connect(mega, 'D5_FLOW_G1', pc, 'IN1_G1');
overview.connect(mega, 'D6_FLOW_G2', pc, 'IN2_G2');
for (const [from, to] of [['P26_DOS1', 'P26_DOS1'], ['P25_GND1', 'P25_GND1'], ['P23_DOS2', 'P23_DOS2'], ['P22_GND2', 'P22_GND2']]) {
  overview.connect(pc, from, board, to);
}
const acMapping = [
  ['SO5_EV1', 'D22_SENSE_EV1', 'L5_EV1', 'P1_EV1'],
  ['SO4_HEATER', 'D27_SENSE_HEATER', 'L4_HEATER', 'P10_ON_OFF'],
  ['SO3_PM', 'D26_SENSE_PM', 'L3_PM', 'P5_PM'],
  ['SO2_EVL', 'D24_SENSE_EVL', 'L2_EVL', 'P6_EVL'],
  ['SO1_EVHW', 'D25_SENSE_EVHW', 'L1_EVHW', 'P7_EVHW'],
];
for (const [out, input, hv, source] of acMapping) {
  overview.connect(mega, input, detector, out);
  overview.connect(detector, hv, board, source);
}
overview.connect(detector, 'N_ALL_CHANNELS', board, 'NEUTRAL');
for (const button of buttonMapping) {
  overview.connect(mega, buttonArduinoPort(button), buttonBank, buttonInputPort(button));
}
for (const pin of buttonMatrixPins) overview.connect(buttonBank, pin.name, board, pin.name);
overview.label('SIGNAL DIRECTION: Arduino -> relay/PC817 -> board inputs; board AC outputs -> detector -> Arduino.', 64, 2448, 11, true);
overview.label('Dashed lines represent isolation. BTN20 means the separate 20-pin button ribbon, not the AC-output connector.', 64, 2488, 11);
overview.label('Mega D23 and detector SO6-SO8 are unwired. One 16CH relay board: IN1-IN3 sensors, IN4-IN14 buttons, IN15-IN16 spare.', 64, 2528, 11);
overview.label('Sheet 2: sensor contacts. Sheet 3: power. Sheet 4: all 11 button COM/NO pairs. Wiring authority: document 20.', 64, 2568, 11);
overview.label('Physical button mapping follows document 15. Firmware/dashboard button commands are not implemented by this drawing.', 64, 2608, 11);

const contacts = new Sheet('relay_sensor_detail', 'ECB-HIL-AI - Temperature and Water-Level Contacts',
  'Sheet 2 of 4 | Two temperature resistor branches and one LP contact | Contacts shown as isolated module terminals', 2192, 1264);
contacts.label('ARDUINO LOGIC SIDE', 80, 176, 12, true);
contacts.label('RELAY CHANNELS', 696, 176, 12, true);
contacts.label('RESISTORS', 1176, 176, 12, true);
contacts.label('BOARD SENSOR PINS', 1752, 176, 12, true);
const control = contacts.add(box('Arduino_Relay_Control', 'mega_relay_pins', 64, 256, 352, 672,
  [port('D2_TEMP_COLD', 'right', 64, 'output'), port('D3_TEMP_HOT', 'right', 320, 'output'),
    port('D4_LEVEL_FULL', 'right', 560, 'output')], [
    note('D2 controls relay CH2.', 32, 128), note('D3 controls relay CH1.', 32, 384),
    note('D4 controls relay CH3.', 32, 600),
  ]));
const relayBlock = (name, instance, y) => contacts.add(box(name, instance, 680, y, 320, 176,
  [port('IN', 'left', 64, 'input'), port('COM', 'right', 48), port('NO', 'right', 128)], [
    note('CONTROL', 32, 96, 8), note('CONTACT', 200, 80, 8),
  ], true));
const coldRelay = relayBlock('Relay_CH2_Cold', 'cold_contact', 256);
const hotRelay = relayBlock('Relay_CH1_Hot', 'hot_contact', 512);
const levelRelay = relayBlock('Relay_CH3_Level', 'level_contact', 752);
const resistor = (name, instance, y, value) => contacts.add(box(name, instance, 1160, y, 240, 96,
  [port('A', 'left', 48), port('B', 'right', 48)], [note(value, 72, 58, 8)]));
const coldResistor = resistor('R_Cold_150k', 'r_cold', 336, '150k, 1%');
const hotResistor = resistor('R_Hot_5k', 'r_hot', 592, '5k, 1%');
const sensors = contacts.add(box('Aurelia_Sensor_Pins', 'board_sensor_connector', 1736, 256, 400, 672,
  [port('P18_TEMP_LINE', 'left', 48), port('P15_TEMP_SIGNAL', 'left', 128),
    port('P13_LP', 'left', 544), port('P14_LP_GND', 'left', 624)], [
    note('CH2 ON: cold resistance.', 32, 192), note('CH1 ON: hot resistance.', 32, 224),
    note('Both OFF: sensor missing.', 32, 256), note('Never turn both ON.', 32, 288, 10, true),
    note('CH3 ON: LP full.', 32, 448), note('CH3 OFF: LP low/open.', 32, 480),
  ]));
contacts.connect(control, 'D2_TEMP_COLD', coldRelay, 'IN');
contacts.connect(control, 'D3_TEMP_HOT', hotRelay, 'IN');
contacts.connect(control, 'D4_LEVEL_FULL', levelRelay, 'IN');
contacts.connect(coldRelay, 'COM', sensors, 'P18_TEMP_LINE', [[1520, 304]]);
contacts.connect(hotRelay, 'COM', sensors, 'P18_TEMP_LINE', [[1520, 560], [1520, 304]]);
contacts.junction(1520, 304);
contacts.connect(coldRelay, 'NO', coldResistor, 'A');
contacts.connect(hotRelay, 'NO', hotResistor, 'A');
contacts.connect(coldResistor, 'B', sensors, 'P15_TEMP_SIGNAL', [[1568, 384]]);
contacts.connect(hotResistor, 'B', sensors, 'P15_TEMP_SIGNAL', [[1568, 640], [1568, 384]]);
contacts.junction(1568, 384);
contacts.connect(levelRelay, 'COM', sensors, 'P13_LP');
contacts.connect(levelRelay, 'NO', sensors, 'P14_LP_GND');
contacts.label('A dot marks a joined wire. Crossings without dots are separate wires. COM/NO do not share Arduino logic ground.', 64, 992, 11, true);
contacts.label('Cold: P18 -> CH2 COM/NO -> 150k -> P15. Hot: P18 -> CH1 COM/NO -> 5k -> P15.', 64, 1032, 11);
contacts.label('Full: P13 LP -> CH3 COM/NO -> P14 board GND. Low: CH3 open. NC terminals are not used.', 64, 1072, 11);
contacts.label('Switch cold/hot with break-before-make. Confirm active-low/high behavior and actual resistance before board connection.', 64, 1112, 11);
contacts.label('Separate relay VCC/GND screw power is shown on sheet 3. Header 5V is unused; board sensor ground stays isolated.', 64, 1152, 11);
contacts.label('These are external relay/resistor symbols for documentation; no HDL relay model is supplied.', 64, 1192, 11);

const power = new Sheet('power_and_isolation', 'ECB-HIL-AI - Power and Ground Boundaries',
  'Sheet 3 of 4 | Dedicated Pi power, USB-powered Arduino | External 5V/2A powers one 16CH relay board and detector', 1776, 1872);
const piPsu = power.add(box('Pi_USB_C_Supply', 'pi_dedicated_supply', 64, 224, 320, 192,
  [port('USB_C_POWER', 'right', 80)], [note('Dedicated Raspberry Pi 5 supply', 32, 128)]));
const piPower = power.add(box('Raspberry_Pi_Power', 'pi_usb_host', 608, 224, 384, 192,
  [port('USB_C_POWER', 'left', 80), port('USB_TO_MEGA', 'right', 128)], [
    note('USB-C: Pi power', 32, 96),
  ]));
const megaPower = power.add(box('Arduino_Mega_Power', 'mega_usb_power', 1160, 224, 448, 304,
  [port('USB_FROM_PI', 'left', 128), port('GND_LOGIC', 'left', 224)], [
    note('USB: serial + Arduino logic power', 32, 64),
    note('External 5V is NOT wired to Mega 5V.', 32, 176),
    note('Confirm common low-voltage GND.', 32, 256),
  ]));
const external = power.add(box('Interface_5V_Supply', 'external_5v_2a', 64, 640, 320, 256,
  [port('PLUS_5V', 'right', 64), port('GND_LOGIC', 'right', 112)], [
    note('Selected: 5V / 2A; verify load', 32, 160),
    note('Relay/module power', 32, 192),
  ]));
const relayPower = power.add(box('Relay_16CH_Power', 'relay_logic_and_coils', 1160, 640, 448, 176,
  [port('VCC_SCREW', 'left', 64), port('GND_LOGIC', 'left', 112)], [
    note('Header GND -> Mega GND; header 5V unused.', 32, 136),
  ]));
const pcPower = power.add(box('PC817_Input_Ground', 'pc817_input_side_only', 1160, 896, 448, 176,
  [port('GND_LOGIC', 'left', 112)], [
    note('IN1/IN2 driven by D5/D6; no VCC feed.', 32, 64),
    note('Only input G terminals share logic ground.', 32, 136),
  ]));
const acPower = power.add(box('AC_Detector_Logic_Power', 'detector_low_voltage_side', 1160, 1152, 448, 176,
  [port('VCC_5V', 'left', 64), port('GND_LOGIC', 'left', 112)], [
    note('Left GND -> Mega GND; left VCC unused.', 32, 136),
  ]));
power.connect(piPsu, 'USB_C_POWER', piPower, 'USB_C_POWER');
power.connect(piPower, 'USB_TO_MEGA', megaPower, 'USB_FROM_PI');
power.connect(external, 'PLUS_5V', relayPower, 'VCC_SCREW', [[832, 704]]);
power.connect(external, 'GND_LOGIC', relayPower, 'GND_LOGIC', [[928, 752]]);
power.connect(external, 'GND_LOGIC', pcPower, 'GND_LOGIC', [[928, 752], [928, 1008]]);
power.connect(external, 'PLUS_5V', acPower, 'VCC_5V', [[832, 704], [832, 1216]]);
power.connect(external, 'GND_LOGIC', acPower, 'GND_LOGIC', [[928, 752], [928, 1264]]);
power.connect(external, 'GND_LOGIC', megaPower, 'GND_LOGIC', [[928, 752], [928, 448]]);
for (const [x, y] of [[832, 704], [928, 752], [928, 1008]]) power.junction(x, y);
power.label('+5V interface rail', 496, 672, 10);
power.label('GND_LOGIC rail', 496, 776, 10);
power.label('One external 5V/2A supply powers relay screw VCC and detector VCC. PC817 input pairs have no separate VCC feed.', 64, 1632, 11, true);
power.label('11 button + 3 sensor relay channels = 14 used contacts. Check coil current and total supply capacity for the chosen boards.', 64, 1672, 11);
power.label('No shared logic GND with relay contacts, PC817 output terminals, AC detector HV terminals, or board sensor ground.', 64, 1712, 11);
power.label('Board mains supply, fuse, protective earth and emergency disconnect must follow the machine service diagram.', 64, 1752, 11);
power.label('Do not power relay coils from Raspberry Pi USB. Only crossings with junction dots represent electrical joins.', 64, 1792, 11);

const buttons = new Sheet('button_panel_detail', 'ECB-HIL-AI - Group 1, Group 2 and Hot-Water Button Contacts',
  'Sheet 4 of 4 | Canonical document 20 | Arduino D30-D40 -> IN4-IN14 of the same 16-channel relay board', 2528, 2944);
buttons.label('ARDUINO MEGA OUTPUTS', 80, 176, 12, true);
buttons.label('11 ISOLATED RELAY CHANNELS', 816, 176, 12, true);
buttons.label('20-PIN BUTTON RIBBON CONNECTOR', 1896, 176, 12, true);
const buttonControl = buttons.add(box('Arduino_Button_Control', 'mega_button_pins', 64, 224, 400, 2416,
  buttonMapping.map((button, i) => port(buttonArduinoPort(button), 'right', 96 + i * 208, 'output')), [
    note('Group 1 buttons: D30-D34.', 32, 224),
    note('Group 2 buttons: D35-D39.', 32, 1264),
    note('Hot water: D40.', 32, 2304),
    note('Momentary closure, then release.', 32, 2344),
    note('Startup / serial loss: all released.', 32, 2376),
  ]));
const buttonRelays = buttonMapping.map((button, i) => buttons.add(box(
  `Button_Relay_CH${button.channel}_${button.id}`, `button_${button.id.toLowerCase()}`, 800, 256 + i * 208, 400, 176,
  [port('IN', 'left', 64, 'input'), port('COM', 'right', 48), port('NO', 'right', 128)], [
    note(`IN${button.channel}: D${button.arduino}`, 32, 96),
    note(`BTN20: P${button.comPin}-P${button.noPin}`, 224, 88),
  ], true)));
const buttonEndpoints = new Map(buttonMatrixPins.map((pin) => [pin.number, []]));
for (let i = 0; i < buttonMapping.length; i++) {
  const button = buttonMapping[i];
  const relay = buttonRelays[i];
  buttons.connect(buttonControl, buttonArduinoPort(button), relay, 'IN');
  buttonEndpoints.get(button.comPin).push({ block: relay, name: 'COM' });
  buttonEndpoints.get(button.noPin).push({ block: relay, name: 'NO' });
}
const firstButtonY = (number) => buttons.endpoint(buttonEndpoints.get(number)[0].block, buttonEndpoints.get(number)[0].name)[1];
const buttonConnector = buttons.add(box('Aurelia_Button_20Pin', 'board_button_connector', 1880, 224, 560, 2416,
  buttonMatrixPins.map((pin) => port(pin.name, 'left', firstButtonY(pin.number) - 224)), [
    note('Separate 20-pin button connector.', 264, 160),
    note('P1 is the red-stripe side.', 264, 208),
    note('Shared common/row lines are', 264, 320),
    note('joined only at junction dots.', 264, 352),
    note('Use COM/NO dry contacts.', 264, 480),
    note('NC terminals unused.', 264, 512),
    note('No GPIO or 5V injection here.', 264, 720),
    note('Common pins are matrix lines;', 264, 880),
    note('do not assume they are GND.', 264, 912),
    note('Default: every contact open.', 264, 1200),
    note('Avoid overlapping button presses.', 264, 1248),
  ]));
for (let i = 0; i < buttonMatrixPins.length; i++) {
  const pin = buttonMatrixPins[i];
  const branchX = 1264 + i * 40;
  const firstY = firstButtonY(pin.number);
  for (const endpoint of buttonEndpoints.get(pin.number)) {
    const y = buttons.endpoint(endpoint.block, endpoint.name)[1];
    const bends = y === firstY ? [[branchX, y]] : [[branchX, y], [branchX, firstY]];
    buttons.connect(endpoint.block, endpoint.name, buttonConnector, pin.name, bends);
    if (buttonEndpoints.get(pin.number).length > 1) buttons.junction(branchX, y);
  }
}
buttons.label('11 button relay contacts are additional to the 3 temperature/level contacts: 14 used relay channels total.', 64, 2704, 11, true);
buttons.label('Group 1: P1-P5, P12-P5, P3-P5, P2-P5, P1-P7. Group 2: P1-P16, P12-P16, P3-P16, P2-P16, P1-P18.', 64, 2744, 11);
buttons.label('Hot water: P13-P17. All pin numbers on this sheet belong to the 20-pin button ribbon, not the mains connector.', 64, 2784, 11);
buttons.label('A dot marks a join. Crossings without dots remain separate. Relay input power/logic ground is shown on sheet 3.', 64, 2824, 11);
buttons.label('Momentary press timing and active-high/low module behavior must be confirmed in firmware. This drawing supplies no firmware.', 64, 2864, 11);

const sheets = [overview, contacts, power, buttons];
for (const sheet of sheets) sheet.save();
fs.writeFileSync(path.join(root, 'previews', 'layout.json'), JSON.stringify(sheets, null, 2) + '\n');

console.log(`Generated ${sheets.length} native Quartus BDF sheets and reusable BSF symbols.`);
console.log(`Overview: ${overview.blocks.length} blocks, ${overview.wires.length} wire segments.`);
