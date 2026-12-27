# ECB-HIL-AI Quartus HIL Blueprint

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

The sheets show the original PC817 module. The [current flow map](../20_current_wiring_map.md#flowmeter-interface) records the LCA710 now used for Group 1. The sheets also show EV2 on detector channel 4. That channel now reads Heater Enable, from Outputs pin 10 to Mega D27.

Open **aurelia_hil_blueprint.qpf** in Quartus Prime Lite 25.1, then double-click
**aurelia_hil_blueprint.bdf** in the Project Navigator's Files tab. Use the
schematic editor's **Zoom to Fit** command to see the full sheet, then zoom in
to inspect pins. Hover over toolbar buttons to find the zoom commands.

You can also use **File > Open** to open any of the BDF files directly.

| File | Contents |
|---|---|
| [aurelia_hil_blueprint.bdf](aurelia_hil_blueprint.bdf) | Full overview: Pi, Arduino, two functional portions of one 16-channel relay board, PC817 module, AC detector and Aurelia board. |
| [relay_sensor_detail.bdf](relay_sensor_detail.bdf) | Individual relay COM/NO terminals, both temperature resistor branches and LP level contact. |
| [power_and_isolation.bdf](power_and_isolation.bdf) | Pi USB-C supply, USB serial/power, external relay/detector supply and PC817 input ground without a separate VCC feed. |
| [button_panel_detail.bdf](button_panel_detail.bdf) | All 11 button relays, Arduino D30-D40, COM/NO terminals and shared 20-pin matrix lines. |
| [previews/aurelia_hil_blueprint.svg](previews/aurelia_hil_blueprint.svg) | Browser-readable overview preview. |
| [previews/relay_sensor_detail.svg](previews/relay_sensor_detail.svg) | Browser-readable relay wiring preview. |
| [previews/power_and_isolation.svg](previews/power_and_isolation.svg) | Browser-readable power preview. |
| [previews/button_panel_detail.svg](previews/button_panel_detail.svg) | Browser-readable button relay preview. |

## Editing

Use the Selection Tool to select and move boxes. The Orthogonal Node Tool
creates individual connections between ports. A junction dot means wires join;
crossings without dots do not join. The graphic symbols and their ports are
embedded in each BDF, so the sheets remain viewable without importing a library.

To generate optional reusable symbols, run `node generate-blueprint.cjs`.
The generated `symbols` directory is excluded from Git because each BDF embeds
its required symbols. To reuse a block, insert its BSF from that directory through the
schematic editor's Symbol Tool. Port directions describe the external device's
role. Bidirectional ports are also used for contacts, supply/reference lines,
and isolated physical terminals; they do not imply an FPGA bidirectional buffer.

This is a **connection documentation project**, with external hardware symbols.
The boxes have no HDL implementations. Compilation will report undefined
entities, and the diagram cannot generate an FPGA bitstream or simulate the
espresso machine. The Cyclone V project setting is an editor placeholder, not
a replacement for the Arduino or a claim that an FPGA is required.

## Validation

The four BDFs were read by the installed Quartus Prime Lite **25.1std.0 Build
1129** using its native BDF-to-Verilog converter. Each conversion completed
with **zero errors and zero warnings**. The temporary converter output is
used only to inspect connectivity; it is not an implementation of the boxes.

`validate-blueprint.cjs` checks 46 independent overview connections, 9 sensor
relay detail groups, 21 button detail groups and 4 power groups against the native
converter output. It also checks that optional D27 and unused flow supply P27
remain disconnected and that distinct rails are not shorted together.

The generated visual previews were inspected for framing, readable labels and
wire placement. This validation uses the native command-line reader and
rendered previews; the Quartus GUI was not automated. Electrical bench tests
remain necessary for the proposed board/module wiring.

## Drawing sources and electrical checks

The [bench record](../10_test_scenarios_and_fault_injection.md#current-bench-status) tracks the PM indication. The checks here cover drawing accuracy and module specifications.

Sensor/output source: [18_full_hil_connection_blueprint.md](../18_full_hil_connection_blueprint.md).
Button matrix source: [15_arduino_connection.md](../15_arduino_connection.md),
"Verified 20-Pin Button Mapping." That document records the machine tests of
the contact pairs. D30-D40 match the existing firmware button pins and connect
to IN4-IN14 on the same 16-channel relay board. This package does not
independently bench-verify the board or module wiring.

- Relay CH1/D3 is hot (5k); CH2/D2 is cold (150k); CH3/D4 is LP full. Cold/hot channels must
  never close together. The detail sheet includes 150k and 5k resistors.
- One 16-channel relay board is used: IN1-IN3 are sensors, IN4-IN14 are
  buttons and IN15-IN16 are spare. Overview boxes represent functional portions
  of that same board; they are not independently numbered or powered boards.
- PC817 IN1/IN2 are driven by digital D5/D6; both input G terminals join
  Arduino GND. The pictured module has no separate VCC feed. Isolated OUT1/G
  connect to P26/P25 and OUT2/G to P23/P22; P27 is unused by the emulator.
  Verify isolated collector/emitter topology, jumpers, input drive and board
  pulse-to-ground acceptance before powered hardware connection.
- Detector inputs are as built: L1/L2/L3/L4/L5 connect to EVHW/EVL/PM/EV2/EV1
  (board pins 7/6/5/2/1), and outputs SO1/SO2/SO3/SO4/SO5 connect to
  D25/D24/D26/D23/D22, so each signal keeps its Arduino pin. N1-N5 are joined
  to the machine's main Neutral; `N_ALL_CHANNELS` is the diagram shorthand for
  that joined neutral.
- D27 and optional AC detector L6/N6 (SO6) are unwired. The initial pressure-switch
  value remains computed by the Raspberry Pi simulation.
- External +5 V powers the relay's separate VCC screw terminal and detector
  VCC; external 0 V joins their logic grounds and Arduino GND. Relay header
  5V and the duplicate detector VCC are unused. PC817 input G terminals share
  this reference, but their outputs do not. Arduino stays USB-powered. Check
  detector 5 V compatibility and total load against the selected 2 A supply.
- Arduino/Pi logic ground is isolated from relay contacts, PC817 outputs,
  detector high-voltage inputs, and board sensor ground. Board mains power,
  protective earth and emergency disconnect wiring require the service diagram.

## Button Relay Assignments

| Function | Arduino Output | Single Relay Board Input | COM: 20-Pin Ribbon | NO: 20-Pin Ribbon |
|---|---|---|---|---|
| Group 1 button 1, star | D30 | IN4 | Pin 1 | Pin 5 |
| Group 1 button 2, triangle | D31 | IN5 | Pin 12 | Pin 5 |
| Group 1 button 3, square | D32 | IN6 | Pin 3 | Pin 5 |
| Group 1 button 4, hash | D33 | IN7 | Pin 2 | Pin 5 |
| Group 1 button 5, star | D34 | IN8 | Pin 1 | Pin 7 |
| Group 2 button 1, star | D35 | IN9 | Pin 1 | Pin 16 |
| Group 2 button 2, triangle | D36 | IN10 | Pin 12 | Pin 16 |
| Group 2 button 3, square | D37 | IN11 | Pin 16 | Pin 3 |
| Group 2 button 4, hash | D38 | IN12 | Pin 16 | Pin 2 |
| Group 2 button 5, star | D39 | IN13 | Pin 1 | Pin 18 |
| Hot water | D40 | IN14 | Pin 13 | Pin 17 |

`BTN20` labels identify the separate 20-pin button ribbon connector; for
example, `BTN20_P1` is not the AC-output connector's `P1_EV1`. Pin 1 is the
red-stripe side according to the source document. Shared matrix/common lines
are explicitly joined on sheet 4, and their common pins are not assumed to
be ground. Use isolated COM/NO closures only, with NC terminals unused.

The Mega issues momentary presses. The current sketch sets
`G1_BUTTON1_ONLY = false` and accepts both groups and hot water.
Check command handling and serial-loss behavior separately from this drawing.

## Regeneration

`node generate-blueprint.cjs` regenerates the BDF, BSF and SVG files from the
layout definition. This **overwrites diagram edits**; use it only when changing
the generator or rebuilding the original layout. Normal edits can be made
directly in Quartus without running this command.

After converting all four BDFs with `quartus_map`, run
`node validate-blueprint.cjs` to check the temporary `.v` outputs. The optional
`render-previews.ps1` creates PNG previews using Windows System.Drawing; the
SVG previews are generated directly by `generate-blueprint.cjs`. Generated PNGs,
layout JSON, reusable BSF copies, converter output and Quartus caches are excluded
from Git; only the sheets, project settings, source scripts and SVG previews are kept.

`node generate-wiring-guides.cjs` generates the standalone relay and detector
SVG guides in the parent folder from the canonical Markdown tables. PDF exports
and the user's Drawio drawing are local files excluded from Git. Superseded
drawing archives and redundant raster copies were removed.
