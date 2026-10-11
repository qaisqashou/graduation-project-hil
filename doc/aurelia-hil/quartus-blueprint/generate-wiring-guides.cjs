// Code-native SVG guides derived from the canonical Markdown wiring tables.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(root, '20_current_wiring_map.md'), 'utf8');
const rows = source.split(/\r?\n/).filter((line) => line.startsWith('|'))
  .map((line) => line.split('|').slice(1, -1).map((cell) => cell.trim()));
const escape = (s) => String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

function guide(title, subtitle, height) {
  const parts = [`<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="${height}" viewBox="0 0 1600 ${height}">`,
    '<rect width="1600" height="100%" fill="#f3f6fb"/>'];
  function rect(x, y, w, h, fill) { parts.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" fill="${fill}"/>`); }
  function text(s, x, y, size = 21, bold = false, color = '#172b4d') {
    parts.push(`<text x="${x}" y="${y}" font-family="Arial" font-size="${size}" font-weight="${bold ? 'bold' : 'normal'}" fill="${color}">${escape(s)}</text>`);
  }
  function table(headers, data, x, y, widths, rowHeight = 52) {
    rect(x, y, widths.reduce((a, b) => a + b), rowHeight, '#102d57');
    headers.forEach((s, i) => text(s, x + widths.slice(0, i).reduce((a, b) => a + b, 0) + 16, y + 34, 20, true, '#ffffff'));
    data.forEach((row, index) => {
      const rowY = y + (index + 1) * rowHeight;
      rect(x, rowY, widths.reduce((a, b) => a + b), rowHeight - 2, index % 2 ? '#edf3fa' : '#ffffff');
      row.forEach((s, i) => text(s, x + widths.slice(0, i).reduce((a, b) => a + b, 0) + 16, rowY + 34, 20));
    });
  }
  rect(32, 24, 1536, 116, '#102d57');
  text(title, 58, 74, 34, true, '#ffffff');
  text(subtitle, 58, 113, 20, false, '#dbe7fa');
  return { text, rect, table, save(name) { parts.push('</svg>'); fs.writeFileSync(path.join(root, name + '.svg'), parts.join('\n') + '\n'); } };
}

const relayRows = rows.filter((row) => /^IN\d+$/.test(row[0]));
assert.equal(relayRows.length, 14);
const relay = guide('16-Channel Relay Module - Current Wiring',
  'Arduino Mega digital pins | One relay board | Source: 20_current_wiring_map.md', 1530);
relay.text('Contact assignments: main-board sensor connector for relays 1-3; separate BTN20 ribbon for relays 4-14.', 48, 185, 21, true);
const contactData = relayRows.map(([input, digital, label, connection]) => {
  const sensor = connection.match(/Aurelia sensor pin (\d+)(?: LP)? -> COM\d+; NO\d+ -> (.+)/);
  const button = connection.match(/BTN20 pin (\d+) -> COM\d+; NO\d+ -> BTN20 pin (\d+)/);
  assert(sensor || button, `Unparsed contact: ${connection}`);
  const com = sensor ? `Main-board pin ${sensor[1]}` : `BTN20 pin ${button[1]}`;
  const no = sensor ? sensor[2].replace(' -> sensor pin ', ' -> board pin ').replace('sensor pin ', 'Main-board pin ') : `BTN20 pin ${button[2]}`;
  return [input, digital, label, com, no];
});
relay.table(['Relay input', 'Arduino', 'Function', 'COM connects to', 'NO connects to'], contactData, 48, 216, [156, 120, 280, 288, 660]);
relay.text('Power and shared logic ground', 48, 1060, 26, true);
relay.table(['Relay terminal', 'Connection'], [
  ["Separate VCC screw", 'External supply +5 V'],
  ["Separate GND screw", 'External supply negative / 0 V'],
  ["GND beside IN1-IN16", 'Arduino GND'],
  ["5V beside IN1-IN16", 'Unused; Arduino remains USB-powered'],
], 48, 1086, [520, 984]);
relay.text('IN15-IN16 and all NC contacts are unused. Never activate temperature relays 1 and 2 together.', 48, 1394, 21, true);
relay.text('Resistors are in series with NO1/NO2. BTN20 pin 1 is the red-stripe side; matrix pins are not logic GND.', 48, 1434, 21);
relay.text('Selected design; verify module ratings, contact identity and actual resistance before connecting the main board.', 48, 1474, 20);
relay.save('relay_module_wiring');

const detector = guide('220/230 VAC Detector - Current Wiring',
  'AC input side isolated from Arduino logic | Source: 20_current_wiring_map.md', 1170);
detector.text('Machine AC side: all N1-N5 connect to confirmed AC Neutral (N).', 48, 185, 26, true);
const outputs = rows.filter((row) => /^Pin [76521]$/.test(row[0]) && /^L[1-5]$/.test(row[2]));
assert.equal(outputs.length, 5);
const signals = rows.filter((row) => /^SO[1-5]$/.test(row[0]));
detector.table(['Main-board output', 'Function', 'Detector L', 'Detector N', 'Signal', 'Arduino'],
  outputs.map(([pin, label, l]) => {
    const n = l.slice(1);
    const signal = signals.find((row) => row[0] === 'SO' + n);
    assert(signal);
    return [pin, label, l, `N${n} -> AC Neutral`, signal[0], signal[1].replace('Arduino ', '')];
  }), 48, 216, [250, 380, 180, 310, 180, 204]);
detector.text('AC Neutral is separate from sensor GND, Arduino GND, external supply 0 V and protective earth.', 48, 570, 21, true, '#a32727');
detector.text('Low-voltage header: logic power and Arduino reference', 48, 640, 26, true);
const power = rows.filter((row) => ['Right VCC', 'Right GND', 'Left GND', 'Left VCC'].includes(row[0]));
detector.table(['Detector header terminal', 'Connection'], power.map((row) => row.slice(0, 2)), 48, 670, [520, 984]);
detector.text('SO6-SO8 and AC inputs L6-L8/N6-N8 are unused in the selected wiring.', 48, 1000, 21, true);
detector.text('Verify 5 V logic compatibility, both header GND terminals sharing a rail, and the actual AC input rating.', 48, 1042, 21);
detector.text('Firmware expects LOW = AC present. Confirm this on the purchased detector.', 48, 1082, 21);
detector.text('Selected design; connect mains wiring only with power disconnected. Never connect AC inputs to Arduino.', 48, 1122, 20);
detector.save('ac_detector_wiring');
console.log('Generated both current SVG wiring guides from the canonical tables.');
