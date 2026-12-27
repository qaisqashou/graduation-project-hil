# Circuit Connections

> **Drawing history.** The PC817 labels below describe the source drawing. The operator replaced the Group 1 interface with an LCA710. Detector channel 4 reads Heater Enable (Outputs 10 to L4, S04 to D27). The tables below use this connection. The source drawing still shows the earlier route. See the [current map](20_current_wiring_map.md#flowmeter-interface) and [Group 1 bench result](10_test_scenarios_and_fault_injection.md#group-1-bench-result).

## 1. Circuit Overview

The diagram shows the Aurelia HIL interface. An Arduino Mega 2560 sends relay-control and flowmeter-emulation signals. The relay contacts connect to the Aurelia temperature inputs, level inputs and button header. The PC817 module connects the flowmeter signals to the Aurelia sensor inputs. An AC detector routes five board output indications back to the Arduino. A box marked `power supply 5V 2A` feeds the detector logic header and the relay module's screw-terminal power input.

The wiring tables incorporate the user's manual corrections to relay assignments and supply polarities. The XML and PDF document the drawn routes. The project map supplies connector aliases and context. Section 9 records where the corrected assignments and the drawing still disagree. [Source XML](drawings/Circuit_Connections.drawio.xml) · [Visual export](drawings/Circuit_Connections.drawio.pdf) · [Project wiring map](20_current_wiring_map.md)

The XML contains one page, `Page-1`, with 204 edge objects, 74 vertices and two root/layer cells. Of the edges, 141 use coordinates for both ends, 43 attach one end by ID and 24 attach both ends by ID. The review accumulated nested group offsets, followed intermediate waypoints and compared the resulting paths to the 204 rendered edge paths. The seven embedded images were inspected independently to read terminal markings that wires cover in the composite view. The source file was read without modification.

### Reading the tables

- `D` prefixes identify the Mega digital pin numbers on the diagram callouts. `Input 1` through `Input 14` denote the relay logic header callouts.
- `Inputs`, `Outputs`, `Power Input` and `BTN20` are separate Aurelia connectors. `BTN20` is the project name for the connector annotated `Signals (1 → 10)` and `Header (11 → 20)` in the image.
- The detector logic labels read `S01`–`S08` in the XML. The AC screw pairs are numbered left to right in the depicted orientation. `L1`–`L5` and `N1`–`N5` are project-map aliases for the left and right screws of those pairs. The AC screw numbers and L/N labels are absent from the embedded detector image.
- Section 7 traces the XML routes. Section 9 flags route discrepancies and gaps, and Section 11 records the manual corrections. A documented assignment does not establish electrical continuity.

## 2. Component Inventory

| Component | Type and visible labels | Drawn power or reference | Drawn signals and unused positions |
|---|---|---|---|
| Arduino Mega 2560 | Blue Mega board image A86, with `POWER`, `ANALOG IN`, digital and communication headers. External callouts show `2`–`6`, `22`–`26` and `30`–`40`. | `GND` of the `POWER` header carries the shared logic reference. No external USB, barrel or 5V power wire is drawn. | D2–D4 and D30–D40 go to the relay input callouts. D5/D6 go to the PC817. D22–D26 receive detector outputs. No D27 route is drawn. |
| 16 Relay Module Low Level Trigger | Main image A3. The input-header close-up A192 displays `5V`, numbered input callouts and `GND`. A270 is the same module's two-screw power close-up marked `VCC` and `GND`. The main photo displays `NO`, `COM` and `NC` markings. Some lower-row positions are unlabeled or irregularly numbered. | The screw `VCC` and `GND` route to the positive and negative upper leads of the 5 V supply. The input-header `GND` routes to the Mega. The header's `5V` pin has no drawn lead. | Logic inputs 1–14 have external callouts and wiring. Inputs 15–16 are unused. Both contact rows contain wires to the Aurelia board. The tables use the user-confirmed contact names for corrected assignments, with route conflicts flagged in Section 9. |
| Aurelia control board | Main board image A2. Visible connector annotations `Inputs (27 → 13)`, `Outputs (12 → 1)`, `Signals (1 → 10)`, `Header (11 → 20)` and `Power Input` with `+`, `−`, `+`. | Only the middle `−` on `Power Input` has an external lead. Its route goes to the detector's five right-hand AC screws. | Connected `Inputs` are 13, 14, 15, 18, 22, 23, 25, 26. Connected `Outputs` are 1, 2, 5, 6, 7. The wiring table assigns BTN20 pins 1, 2, 3, 5, 7, 12, 13, 16, 17 and 18. The other numbered positions have no external wire on this sheet. |
| 817 Module | Image A1 marked `817 Module` and `4 Channel Isolation`. Four PC817 devices and jumpers are visible. Input screws read `IN1`–`IN4` with a `G` each. Output screws read `OUT1`–`OUT4` with a `G` each. | Each used input-side `G` is drawn to Mega GND. The two used output-side `G` terminals go individually to Aurelia flow-input references. No separate supply lead is drawn. | IN1 and IN2 are driven by the Mega. OUT1 and OUT2 go to the Aurelia inputs. Channel 3 and 4 terminals have no external wires. |
| 8-channel AC detector | Image A87 has eight two-screw AC terminal blocks, numbered by position in this report. The diagram overlays `VCC`, `GND`, `S01`–`S08`, `GND`, `VCC` along its logic header, left to right. | Right `VCC` and `GND` route to the 5 V supply box. Left `GND` routes to Mega GND. The left `VCC` is an open stub. | AC pairs 1–5 have both screws drawn. Pairs 6–8 lack external leads. S01–S05 route to the Mega. S06–S08 end as open stubs. The module's voltage rating and PCB-level rail continuity are outside the drawing. |
| power supply 5V 2A | Rectangular box A174 labeled `power supply` and `5V 2A`. The user confirmed the polarity of each lead. | Upper-left positive and upper-right negative feed the relay. Lower-left positive and lower-right negative feed the detector. Internal links and the power source feeding this box are unspecified. | No signal wires are drawn. |
| 5Khom resistor | Two-lead zigzag A24, with the `5Khom` text in A27. The project calls it the hot branch. | Between relay `NO1` and `Inputs 15` through the shared branch. | The user identified the relay-side terminal as `NO1`. Its paired `COM1` goes to `Inputs 18`. |
| 150Khom resistor | Two-lead zigzag A23, with the `150Khom` text in A12. The project calls it the cold branch. | Between relay `NO2` and `Inputs 15` through the shared branch. | Its paired channel-2 contact `COM2` goes to `Inputs 18`. |

The remaining vertices are 52 callout/text objects, four drawing groups, nine stencil marks in the detector image area, and two rectangular vertices, including the supply. The close-up photos depict sections of the relay module already in the inventory. An empty rectangle A173 and the stencil marks supply no wiring terminal.

## 3. Complete Wiring Table

| From | Pin | To | Pin |
|---|---|---|---|
| Arduino Mega 2560 | D3 | 16 Relay Module Low Level Trigger | Input 1 |
| Arduino Mega 2560 | D2 | 16 Relay Module Low Level Trigger | Input 2 |
| Arduino Mega 2560 | D4 | 16 Relay Module Low Level Trigger | Input 3 |
| Arduino Mega 2560 | D30 | 16 Relay Module Low Level Trigger | Input 4 |
| Arduino Mega 2560 | D31 | 16 Relay Module Low Level Trigger | Input 5 |
| Arduino Mega 2560 | D32 | 16 Relay Module Low Level Trigger | Input 6 |
| Arduino Mega 2560 | D33 | 16 Relay Module Low Level Trigger | Input 7 |
| Arduino Mega 2560 | D34 | 16 Relay Module Low Level Trigger | Input 8 |
| Arduino Mega 2560 | D35 | 16 Relay Module Low Level Trigger | Input 9 |
| Arduino Mega 2560 | D36 | 16 Relay Module Low Level Trigger | Input 10 |
| Arduino Mega 2560 | D37 | 16 Relay Module Low Level Trigger | Input 11 |
| Arduino Mega 2560 | D38 | 16 Relay Module Low Level Trigger | Input 12 |
| Arduino Mega 2560 | D39 | 16 Relay Module Low Level Trigger | Input 13 |
| Arduino Mega 2560 | D40 | 16 Relay Module Low Level Trigger | Input 14 |
| Arduino Mega 2560 | D5 | 817 Module | IN1 |
| Arduino Mega 2560 | D6 | 817 Module | IN2 |
| Arduino Mega 2560 | GND (POWER header) | 16 Relay Module Low Level Trigger | GND (input header) |
| Arduino Mega 2560 | GND (POWER header) | 817 Module | G (input beside IN1) |
| Arduino Mega 2560 | GND (POWER header) | 817 Module | G (input beside IN2) |
| Arduino Mega 2560 | GND (POWER header) | 8-channel AC detector | GND (left end of logic header) |
| 817 Module | OUT1 | Aurelia control board | Inputs 26 |
| 817 Module | G (output beside OUT1) | Aurelia control board | Inputs 25 |
| 817 Module | OUT2 | Aurelia control board | Inputs 23 |
| 817 Module | G (output beside OUT2) | Aurelia control board | Inputs 22 |
| 8-channel AC detector | S01 | Arduino Mega 2560 | D25 |
| 8-channel AC detector | S02 | Arduino Mega 2560 | D24 |
| 8-channel AC detector | S03 | Arduino Mega 2560 | D26 |
| 8-channel AC detector | S04 | Arduino Mega 2560 | D27 |
| 8-channel AC detector | S05 | Arduino Mega 2560 | D22 |
| 16 Relay Module Low Level Trigger | NO1 | 5Khom resistor | Relay-side lead |
| 5Khom resistor | Board-side lead | Aurelia control board | Inputs 15 |
| 16 Relay Module Low Level Trigger | NO2 | 150Khom resistor | Relay-side lead |
| 150Khom resistor | Board-side lead | Aurelia control board | Inputs 15 |
| 16 Relay Module Low Level Trigger | COM1 | Aurelia control board | Inputs 18 |
| 16 Relay Module Low Level Trigger | COM2 | Aurelia control board | Inputs 18 |
| 16 Relay Module Low Level Trigger | COM3 | Aurelia control board | Inputs 13 |
| 16 Relay Module Low Level Trigger | NO3 | Aurelia control board | Inputs 14 |
| 16 Relay Module Low Level Trigger | COM4 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | NO4 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | COM5 | Aurelia control board | BTN20 12 |
| 16 Relay Module Low Level Trigger | NO5 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | COM7 | Aurelia control board | BTN20 2 |
| 16 Relay Module Low Level Trigger | NO7 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | COM8 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | NO8 | Aurelia control board | BTN20 7 |
| 16 Relay Module Low Level Trigger | COM6 | Aurelia control board | BTN20 3 |
| 16 Relay Module Low Level Trigger | NO6 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | NO9 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | COM9 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | COM10 | Aurelia control board | BTN20 12 |
| 16 Relay Module Low Level Trigger | NO10 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | COM11 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | NO11 | Aurelia control board | BTN20 3 |
| 16 Relay Module Low Level Trigger | COM12 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | NO12 | Aurelia control board | BTN20 2 |
| 16 Relay Module Low Level Trigger | COM13 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | NO13 | Aurelia control board | BTN20 18 |
| 16 Relay Module Low Level Trigger | COM14 | Aurelia control board | BTN20 13 |
| 16 Relay Module Low Level Trigger | NO14 (intended contact) | Aurelia control board | BTN20 17 |
| Aurelia control board | Outputs 7 | 8-channel AC detector | AC pair 1, left screw (L1) |
| Aurelia control board | Outputs 6 | 8-channel AC detector | AC pair 2, left screw (L2) |
| Aurelia control board | Outputs 5 | 8-channel AC detector | AC pair 3, left screw (L3) |
| Aurelia control board | Outputs 10 | 8-channel AC detector | AC pair 4, left screw (L4) |
| Aurelia control board | Outputs 1 | 8-channel AC detector | AC pair 5, left screw (L5) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 1, right screw (N1) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 2, right screw (N2) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 3, right screw (N3) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 4, right screw (N4) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 5, right screw (N5) |
| power supply 5V 2A | Positive (upper-left, VCC lead) | 16 Relay Module Low Level Trigger | VCC (power screw) |
| power supply 5V 2A | Negative (upper-right, GND lead) | 16 Relay Module Low Level Trigger | GND (power screw) |
| power supply 5V 2A | Positive (lower-left, VCC lead) | 8-channel AC detector | VCC (right end of logic header) |
| power supply 5V 2A | Negative (lower-right, GND lead) | 8-channel AC detector | GND (right end of logic header) |
| 8-channel AC detector | VCC (left end of logic header) | Open end | Unknown |
| 8-channel AC detector | S06 | Open end | Unknown |
| 8-channel AC detector | S07 | Open end | Unknown |
| 8-channel AC detector | S08 | Open end | Unknown |

## 4. Connections Grouped by Component

### Arduino Mega 2560 Connections

D-numbers follow the diagram’s external number callouts. See Section 8 for photo alignment discrepancies.

| From | Pin | To | Pin |
|---|---|---|---|
| Arduino Mega 2560 | D3 | 16 Relay Module Low Level Trigger | Input 1 |
| Arduino Mega 2560 | D2 | 16 Relay Module Low Level Trigger | Input 2 |
| Arduino Mega 2560 | D4 | 16 Relay Module Low Level Trigger | Input 3 |
| Arduino Mega 2560 | D30 | 16 Relay Module Low Level Trigger | Input 4 |
| Arduino Mega 2560 | D31 | 16 Relay Module Low Level Trigger | Input 5 |
| Arduino Mega 2560 | D32 | 16 Relay Module Low Level Trigger | Input 6 |
| Arduino Mega 2560 | D33 | 16 Relay Module Low Level Trigger | Input 7 |
| Arduino Mega 2560 | D34 | 16 Relay Module Low Level Trigger | Input 8 |
| Arduino Mega 2560 | D35 | 16 Relay Module Low Level Trigger | Input 9 |
| Arduino Mega 2560 | D36 | 16 Relay Module Low Level Trigger | Input 10 |
| Arduino Mega 2560 | D37 | 16 Relay Module Low Level Trigger | Input 11 |
| Arduino Mega 2560 | D38 | 16 Relay Module Low Level Trigger | Input 12 |
| Arduino Mega 2560 | D39 | 16 Relay Module Low Level Trigger | Input 13 |
| Arduino Mega 2560 | D40 | 16 Relay Module Low Level Trigger | Input 14 |
| Arduino Mega 2560 | D5 | 817 Module | IN1 |
| Arduino Mega 2560 | D6 | 817 Module | IN2 |
| Arduino Mega 2560 | GND (POWER header) | 16 Relay Module Low Level Trigger | GND (input header) |
| Arduino Mega 2560 | GND (POWER header) | 817 Module | G (input beside IN1) |
| Arduino Mega 2560 | GND (POWER header) | 817 Module | G (input beside IN2) |
| Arduino Mega 2560 | GND (POWER header) | 8-channel AC detector | GND (left end of logic header) |
| 8-channel AC detector | S01 | Arduino Mega 2560 | D25 |
| 8-channel AC detector | S02 | Arduino Mega 2560 | D24 |
| 8-channel AC detector | S03 | Arduino Mega 2560 | D26 |
| 8-channel AC detector | S04 | Arduino Mega 2560 | D27 |
| 8-channel AC detector | S05 | Arduino Mega 2560 | D22 |

### 16 Relay Module Low Level Trigger Connections

Both relay close-ups belong to this module. The corrected contact names follow the user's manual inspection. See Section 9 for the remaining differences between the assignments and the drawn routes.

| From | Pin | To | Pin |
|---|---|---|---|
| Arduino Mega 2560 | D3 | 16 Relay Module Low Level Trigger | Input 1 |
| Arduino Mega 2560 | D2 | 16 Relay Module Low Level Trigger | Input 2 |
| Arduino Mega 2560 | D4 | 16 Relay Module Low Level Trigger | Input 3 |
| Arduino Mega 2560 | D30 | 16 Relay Module Low Level Trigger | Input 4 |
| Arduino Mega 2560 | D31 | 16 Relay Module Low Level Trigger | Input 5 |
| Arduino Mega 2560 | D32 | 16 Relay Module Low Level Trigger | Input 6 |
| Arduino Mega 2560 | D33 | 16 Relay Module Low Level Trigger | Input 7 |
| Arduino Mega 2560 | D34 | 16 Relay Module Low Level Trigger | Input 8 |
| Arduino Mega 2560 | D35 | 16 Relay Module Low Level Trigger | Input 9 |
| Arduino Mega 2560 | D36 | 16 Relay Module Low Level Trigger | Input 10 |
| Arduino Mega 2560 | D37 | 16 Relay Module Low Level Trigger | Input 11 |
| Arduino Mega 2560 | D38 | 16 Relay Module Low Level Trigger | Input 12 |
| Arduino Mega 2560 | D39 | 16 Relay Module Low Level Trigger | Input 13 |
| Arduino Mega 2560 | D40 | 16 Relay Module Low Level Trigger | Input 14 |
| Arduino Mega 2560 | GND (POWER header) | 16 Relay Module Low Level Trigger | GND (input header) |
| 16 Relay Module Low Level Trigger | NO1 | 5Khom resistor | Relay-side lead |
| 16 Relay Module Low Level Trigger | NO2 | 150Khom resistor | Relay-side lead |
| 16 Relay Module Low Level Trigger | COM1 | Aurelia control board | Inputs 18 |
| 16 Relay Module Low Level Trigger | COM2 | Aurelia control board | Inputs 18 |
| 16 Relay Module Low Level Trigger | COM3 | Aurelia control board | Inputs 13 |
| 16 Relay Module Low Level Trigger | NO3 | Aurelia control board | Inputs 14 |
| 16 Relay Module Low Level Trigger | COM4 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | NO4 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | COM5 | Aurelia control board | BTN20 12 |
| 16 Relay Module Low Level Trigger | NO5 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | COM7 | Aurelia control board | BTN20 2 |
| 16 Relay Module Low Level Trigger | NO7 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | COM8 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | NO8 | Aurelia control board | BTN20 7 |
| 16 Relay Module Low Level Trigger | COM6 | Aurelia control board | BTN20 3 |
| 16 Relay Module Low Level Trigger | NO6 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | NO9 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | COM9 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | COM10 | Aurelia control board | BTN20 12 |
| 16 Relay Module Low Level Trigger | NO10 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | COM11 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | NO11 | Aurelia control board | BTN20 3 |
| 16 Relay Module Low Level Trigger | COM12 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | NO12 | Aurelia control board | BTN20 2 |
| 16 Relay Module Low Level Trigger | COM13 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | NO13 | Aurelia control board | BTN20 18 |
| 16 Relay Module Low Level Trigger | COM14 | Aurelia control board | BTN20 13 |
| 16 Relay Module Low Level Trigger | NO14 (intended contact) | Aurelia control board | BTN20 17 |
| power supply 5V 2A | Positive (upper-left, VCC lead) | 16 Relay Module Low Level Trigger | VCC (power screw) |
| power supply 5V 2A | Negative (upper-right, GND lead) | 16 Relay Module Low Level Trigger | GND (power screw) |

### Aurelia control board Connections

Inputs, Outputs, BTN20 and Power Input are separate connector groups. The printed `−` belongs to Power Input.

| From | Pin | To | Pin |
|---|---|---|---|
| 817 Module | OUT1 | Aurelia control board | Inputs 26 |
| 817 Module | G (output beside OUT1) | Aurelia control board | Inputs 25 |
| 817 Module | OUT2 | Aurelia control board | Inputs 23 |
| 817 Module | G (output beside OUT2) | Aurelia control board | Inputs 22 |
| 5Khom resistor | Board-side lead | Aurelia control board | Inputs 15 |
| 150Khom resistor | Board-side lead | Aurelia control board | Inputs 15 |
| 16 Relay Module Low Level Trigger | COM1 | Aurelia control board | Inputs 18 |
| 16 Relay Module Low Level Trigger | COM2 | Aurelia control board | Inputs 18 |
| 16 Relay Module Low Level Trigger | COM3 | Aurelia control board | Inputs 13 |
| 16 Relay Module Low Level Trigger | NO3 | Aurelia control board | Inputs 14 |
| 16 Relay Module Low Level Trigger | COM4 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | NO4 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | COM5 | Aurelia control board | BTN20 12 |
| 16 Relay Module Low Level Trigger | NO5 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | COM7 | Aurelia control board | BTN20 2 |
| 16 Relay Module Low Level Trigger | NO7 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | COM8 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | NO8 | Aurelia control board | BTN20 7 |
| 16 Relay Module Low Level Trigger | COM6 | Aurelia control board | BTN20 3 |
| 16 Relay Module Low Level Trigger | NO6 | Aurelia control board | BTN20 5 |
| 16 Relay Module Low Level Trigger | NO9 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | COM9 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | COM10 | Aurelia control board | BTN20 12 |
| 16 Relay Module Low Level Trigger | NO10 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | COM11 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | NO11 | Aurelia control board | BTN20 3 |
| 16 Relay Module Low Level Trigger | COM12 | Aurelia control board | BTN20 16 |
| 16 Relay Module Low Level Trigger | NO12 | Aurelia control board | BTN20 2 |
| 16 Relay Module Low Level Trigger | COM13 | Aurelia control board | BTN20 1 |
| 16 Relay Module Low Level Trigger | NO13 | Aurelia control board | BTN20 18 |
| 16 Relay Module Low Level Trigger | COM14 | Aurelia control board | BTN20 13 |
| 16 Relay Module Low Level Trigger | NO14 (intended contact) | Aurelia control board | BTN20 17 |
| Aurelia control board | Outputs 7 | 8-channel AC detector | AC pair 1, left screw (L1) |
| Aurelia control board | Outputs 6 | 8-channel AC detector | AC pair 2, left screw (L2) |
| Aurelia control board | Outputs 5 | 8-channel AC detector | AC pair 3, left screw (L3) |
| Aurelia control board | Outputs 10 | 8-channel AC detector | AC pair 4, left screw (L4) |
| Aurelia control board | Outputs 1 | 8-channel AC detector | AC pair 5, left screw (L5) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 1, right screw (N1) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 2, right screw (N2) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 3, right screw (N3) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 4, right screw (N4) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 5, right screw (N5) |

### 817 Module Connections

G terminals on the input and output sides are distinct in the drawing. Channels 3 and 4 have no external wires.

| From | Pin | To | Pin |
|---|---|---|---|
| Arduino Mega 2560 | D5 | 817 Module | IN1 |
| Arduino Mega 2560 | D6 | 817 Module | IN2 |
| Arduino Mega 2560 | GND (POWER header) | 817 Module | G (input beside IN1) |
| Arduino Mega 2560 | GND (POWER header) | 817 Module | G (input beside IN2) |
| 817 Module | OUT1 | Aurelia control board | Inputs 26 |
| 817 Module | G (output beside OUT1) | Aurelia control board | Inputs 25 |
| 817 Module | OUT2 | Aurelia control board | Inputs 23 |
| 817 Module | G (output beside OUT2) | Aurelia control board | Inputs 22 |

### 8-channel AC detector Connections

AC terminal pairs count left to right in the orientation shown. L/N names come from the project wiring map. The low-voltage labels in the XML read `S01` through `S08`.

| From | Pin | To | Pin |
|---|---|---|---|
| Arduino Mega 2560 | GND (POWER header) | 8-channel AC detector | GND (left end of logic header) |
| 8-channel AC detector | S01 | Arduino Mega 2560 | D25 |
| 8-channel AC detector | S02 | Arduino Mega 2560 | D24 |
| 8-channel AC detector | S03 | Arduino Mega 2560 | D26 |
| 8-channel AC detector | S04 | Arduino Mega 2560 | D27 |
| 8-channel AC detector | S05 | Arduino Mega 2560 | D22 |
| Aurelia control board | Outputs 7 | 8-channel AC detector | AC pair 1, left screw (L1) |
| Aurelia control board | Outputs 6 | 8-channel AC detector | AC pair 2, left screw (L2) |
| Aurelia control board | Outputs 5 | 8-channel AC detector | AC pair 3, left screw (L3) |
| Aurelia control board | Outputs 10 | 8-channel AC detector | AC pair 4, left screw (L4) |
| Aurelia control board | Outputs 1 | 8-channel AC detector | AC pair 5, left screw (L5) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 1, right screw (N1) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 2, right screw (N2) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 3, right screw (N3) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 4, right screw (N4) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 5, right screw (N5) |
| power supply 5V 2A | Positive (lower-left, VCC lead) | 8-channel AC detector | VCC (right end of logic header) |
| power supply 5V 2A | Negative (lower-right, GND lead) | 8-channel AC detector | GND (right end of logic header) |
| 8-channel AC detector | VCC (left end of logic header) | Open end | Unknown |
| 8-channel AC detector | S06 | Open end | Unknown |
| 8-channel AC detector | S07 | Open end | Unknown |
| 8-channel AC detector | S08 | Open end | Unknown |

### power supply 5V 2A Connections

The four wire positions use the user-confirmed positive and negative assignments. Internal rail ties remain unverified.

| From | Pin | To | Pin |
|---|---|---|---|
| power supply 5V 2A | Positive (upper-left, VCC lead) | 16 Relay Module Low Level Trigger | VCC (power screw) |
| power supply 5V 2A | Negative (upper-right, GND lead) | 16 Relay Module Low Level Trigger | GND (power screw) |
| power supply 5V 2A | Positive (lower-left, VCC lead) | 8-channel AC detector | VCC (right end of logic header) |
| power supply 5V 2A | Negative (lower-right, GND lead) | 8-channel AC detector | GND (right end of logic header) |

### 5Khom resistor Connections

The label reads `5Khom`. The user identified `NO1` as its relay-side contact. The route continues through the resistor symbol A24 between its two leads.

| From | Pin | To | Pin |
|---|---|---|---|
| 16 Relay Module Low Level Trigger | NO1 | 5Khom resistor | Relay-side lead |
| 5Khom resistor | Board-side lead | Aurelia control board | Inputs 15 |

### 150Khom resistor Connections

The label reads `150Khom`. The route continues through the resistor symbol A23 between its two leads.

| From | Pin | To | Pin |
|---|---|---|---|
| 16 Relay Module Low Level Trigger | NO2 | 150Khom resistor | Relay-side lead |
| 150Khom resistor | Board-side lead | Aurelia control board | Inputs 15 |

## 5. Power Connections

The first four rows show the external 5 V supply leads with user-confirmed polarity. The last five show switched board outputs routed to the detector for sensing. Internal links between the supply's upper and lower terminals remain unverified.

| Power Source | Source Terminal | Destination | Destination Pin |
|---|---|---|---|
| power supply 5V 2A | Positive (upper-left, VCC lead) | 16 Relay Module Low Level Trigger | VCC (power screw) |
| power supply 5V 2A | Negative (upper-right, GND lead) | 16 Relay Module Low Level Trigger | GND (power screw) |
| power supply 5V 2A | Positive (lower-left, VCC lead) | 8-channel AC detector | VCC (right end of logic header) |
| power supply 5V 2A | Negative (lower-right, GND lead) | 8-channel AC detector | GND (right end of logic header) |
| Aurelia control board (AC sense source) | Outputs 7 | 8-channel AC detector | AC pair 1, left screw (L1) |
| Aurelia control board (AC sense source) | Outputs 6 | 8-channel AC detector | AC pair 2, left screw (L2) |
| Aurelia control board (AC sense source) | Outputs 5 | 8-channel AC detector | AC pair 3, left screw (L3) |
| Aurelia control board (AC sense source) | Outputs 10 | 8-channel AC detector | AC pair 4, left screw (L4) |
| Aurelia control board (AC sense source) | Outputs 1 | 8-channel AC detector | AC pair 5, left screw (L5) |

There is no drawn feed to the Mega USB port, barrel jack or 5V pin. The relay input header's `5V` position has no external wire. The detector's unused left `VCC` is an open stub. The PC817 photo shows individual `IN`/`G` pairs and no dedicated supply lead. The outer Aurelia `Power Input` positions labeled `+` lack external wires. The board's middle `−` position connects to the detector neutral routing described below.

## 6. Ground Connections

The Mega GND, relay input-header GND, detector left GND and two PC817 input-side G terminals share a drawn logic-ground trunk. The confirmed negative upper and lower supply leads reach the relay power-screw GND and detector right GND, respectively. No external wire on the sheet joins these returns to the Mega trunk. Continuity between the module ground pins and between the supply return terminals depends on internal wiring that is outside the drawing.

| From | Ground Terminal | To | Ground Terminal |
|---|---|---|---|
| Arduino Mega 2560 | GND (POWER header) | 16 Relay Module Low Level Trigger | GND (input header) |
| Arduino Mega 2560 | GND (POWER header) | 817 Module | G (input beside IN1) |
| Arduino Mega 2560 | GND (POWER header) | 817 Module | G (input beside IN2) |
| Arduino Mega 2560 | GND (POWER header) | 8-channel AC detector | GND (left end of logic header) |
| 817 Module | G (output beside OUT1) | Aurelia control board | Inputs 25 |
| 817 Module | G (output beside OUT2) | Aurelia control board | Inputs 22 |
| 16 Relay Module Low Level Trigger | NO3 | Aurelia control board | Inputs 14 |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 1, right screw (N1) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 2, right screw (N2) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 3, right screw (N3) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 4, right screw (N4) |
| Aurelia control board | Power Input − (middle) | 8-channel AC detector | AC pair 5, right screw (N5) |
| power supply 5V 2A | Negative (upper-right, GND lead) | 16 Relay Module Low Level Trigger | GND (power screw) |
| power supply 5V 2A | Negative (lower-right, GND lead) | 8-channel AC detector | GND (right end of logic header) |

Aurelia `Inputs 14`, `Inputs 22` and `Inputs 25` serve the level and flow input circuits. They have separate drawn leads and share no external junction on this sheet. `Power Input − (middle)` is a different terminal. The project map identifies its detector-side route as machine neutral. There is no drawn connection from that route to the low-voltage ground trunk or supply return leads. [Project wiring map](20_current_wiring_map.md#external-power-and-common-logic-ground)

## 7. Electrical Net and Junction Analysis

Edge IDs use `A` plus the numeric suffix. For example, `A98` is `K7_DUA-RgurAdyzsdgNc-98`. Coordinates are in the XML drawing space after adding the parent-group offsets. The conductor scan separates straight legs within an edge, deliberate retraces, component symbols and open stubs. A numbered label can interrupt the drawn line. The route continues at the opposite side of the label when the position, number and route agree. The 5 V supply box boundary and relay/PC817 internals are excluded from the external conductor trace.

### Junctions and crossings

| Route | Junction or separation | Evidence in the drawing |
|---|---|---|
| `G-LOG` | One external logic-ground trunk | A113 runs at x = −1020. A268 joins it at y = 0 and routes to relay input-header `GND`. A114 and A115 branch at y = 930 and 1210 to the PC817 input-side `G` terminals. A177 extends the same trunk to detector left `GND` near y = 3954.68. |
| `P15` | Shared resistor output | The two resistor lower leads A7 and A25 meet A26 at y = 180, near x = 700 and 920. Each resistor remains between its upper and lower lead. |
| `P18` | Shared relay contact route | A30 returns to `Inputs 18` from the A11 end at (750, 140), identified by the user as `COM1`. A10 finishes at y = 138.18, within the width of the A30 line near x = 970, and leads to `COM2`. The resistor zigzags cross the vertical A11 and A10 routes without a marked junction. |
| `B01` | Four drawn branches to BTN20 pin 1 | A31 takes pin 1 to the lower terminal route A16. A46/A47 reach x = 2000. A50/A51 and the A49 rail at y = −1120 run to A48 and A74. A47 and A48 are the paths compared with the `COM6` and `NO9` corrections in Section 9. |
| `B02`, `B03` | Two BTN20 buses, each with two relay branches | B02 splits around (1830, 120) along A42 and A58. B03 splits around (1800, −80) along A38 and A57. |
| `B05` | Four relay contact branches on BTN20 pin 5 | A32 runs through y = −30. A17 terminates at its left end. A37, A40 and A43 branch near x = 1430, 1600 and 1770. |
| `B12` | BTN20 pin 12 connects to two COM terminals | A33–A35 lead into the joint at (2480, 40). A36 goes to `COM5`. A55/A56/A62/A63 go to `COM10`. |
| `B16` | Four drawn routes toward BTN20 pin 16 | A61/A54 connect to the A65/A67 upper rail at y = −1200. A64, A68 and A69 go to `NO10`, `COM11` and `COM12`. A53 approaches A60, the route compared with the `COM9` correction, with a 5.75-unit centerline separation between the rail and lead end. |
| `AC-N` | Shared intended AC return for five detector channels | A99 crosses the A98 bus endpoint at x = 1790 and overlaps it at y = 2395. A90 reaches the other end at x = 650. A88, A93, A95 and A97 end at y = 2400, 5 drawing units from the A98 centerline. The four fine gaps are visible at high zoom. |
| `V-REL`, `G-REL`, `V-DET`, `G-DET` | Four independent external runs to the same supply box | The user confirmed the left upper and lower exits as positive, and the right upper and lower exits as negative. The sheet supplies no internal joins. The VCC and GND upper leads visibly cross without a junction. |
| Other route crossings | Segments pass through each other in the drawing | No conductor endpoint lies within 8.6 drawing units of a segment assigned to another route group. Inspected crossings include the high relay button buses, the detector AC return bus crossing the separate AC signal legs and the Arduino callout wiring. The conductors are kept separate where a crossing supplies no junction evidence. |

Route groups describe the XML geometry. Where the XML and rendered line end short, the drawn branch is retained under its route group and explicitly flagged. The BTN20 number in a route group identifies the drawn board endpoint. Switched contacts, resistors, optocouplers and undocumented internal grounds do not merge separate external wire groups by themselves.

### Route groups and edge inventory

| Route group | Connector or reference endpoint | XML wire edges |
|---|---|---|
| K01 | Input 1 | A277, A193, A234, A237, A238 |
| K02 | Input 2 | A190, A278, A235, A242, A243 |
| K03 | Input 3 | A189, A196, A191, A236, A240 |
| K04 | Input 4 | A179, A198, A247 |
| K05 | Input 5 | A210, A245, A178 |
| K06 | Input 6 | A180, A200, A249 |
| K07 | Input 7 | A212, A251, A181 |
| K08 | Input 8 | A185, A202, A259 |
| K09 | Input 9 | A214, A253, A186 |
| K10 | Input 10 | A184, A204, A261 |
| K11 | Input 11 | A216, A255, A187 |
| K12 | Input 12 | A183, A206, A263 |
| K13 | Input 13 | A218, A257, A188 |
| K14 | Input 14 | A182, A208, A265 |
| F-I1 | IN1 | A123, A230, A120, A110, A111, A112 |
| F-I2 | IN2 | A122, A232, A121, A116, A117, A118 |
| F-O1 | Inputs 26 | A20, A19 |
| F-G1 | Inputs 25 | A119, A18 |
| F-O2 | Inputs 23 | A125, A21 |
| F-G2 | Inputs 22 | A124, A22 |
| G-LOG | 16 Relay Module Low Level Trigger GND (input header), 817 Module G (input beside IN1), 817 Module G (input beside IN2), 8-channel AC detector GND (left end of logic header) | A113, A114, A115, A177, A267, A268 |
| S01 | D25 | A127, A166, A164, A158, A226 |
| S02 | D24 | A128, A171, A168, A224, A159 |
| S03 | D26 | A129, A172, A169, A228, A160 |
| S04 | D27 (drawn to D23) | A130, A165, A163, A162, A222 |
| S05 | D22 | A131, A170, A167, A220, A161 |
| T-H | `NO1` to the `5Khom` resistor's relay-side lead | A6 |
| T-C | Relay-side lead | A8 |
| P15 | Inputs 15 | A7, A25, A26 |
| P18 | Inputs 18 | A10, A11, A30 |
| P13 | Inputs 13 | A14, A28 |
| P14 | Inputs 14 | A15, A29 |
| B01 | BTN20 1 | A16, A31, A46, A47, A48, A49, A50, A51, A74 |
| B02 | BTN20 2 | A41, A42, A58, A72, A73 |
| B03 | BTN20 3 | A38, A39, A57, A70, A71 |
| B05 | BTN20 5 | A17, A32, A37, A40, A43 |
| B07 | BTN20 7 | A44, A45 |
| B12 | BTN20 12 | A33, A34, A35, A36, A55, A56, A62, A63 |
| B13 | BTN20 13 | A78, A79, A80, A81 |
| B16 | BTN20 16 | A53, A54, A60, A61, A64, A65, A66, A67, A68, A69 |
| B17 | BTN20 17 | A82, A83, A84, A85 |
| B18 | BTN20 18 | A59, A75, A76, A77 |
| AC1 | AC pair 1, left screw (L1) | A101, A100, A91 |
| AC2 | AC pair 2, left screw (L2) | A103, A102, A89 |
| AC3 | AC pair 3, left screw (L3) | A105, A104, A92 |
| AC4 | AC pair 4, left screw (L4), from Outputs 10 (drawn from Outputs 2) | A106, A107, A94 |
| AC5 | AC pair 5, left screw (L5) | A108, A109, A96 |
| AC-N | 8-channel AC detector AC pair 1, right screw (N1), 8-channel AC detector AC pair 2, right screw (N2), 8-channel AC detector AC pair 3, right screw (N3), 8-channel AC detector AC pair 4, right screw (N4), 8-channel AC detector AC pair 5, right screw (N5) | A88, A90, A93, A95, A97, A98, A99 |
| V-REL | Supply positive, upper-left → VCC (power screw) | A275, A274 |
| G-REL | Supply negative, upper-right → GND (power screw) | A272, A271 |
| V-DET | Supply positive, lower-left → VCC (right end of logic header) | A175, A135 |
| G-DET | Supply negative, lower-right → GND (right end of logic header) | A176, A148 |

| Class | XML edge | Evidence |
|---|---|---|
| Open stub | A126 | VCC left |
| Open stub | A132 | S06 |
| Open stub | A133 | S07 |
| Open stub | A134 | S08 |
| Decorative link | A4 | Floating link shape above the Aurelia Signals callouts |
| 150Khom resistor symbol | A23 | Component symbol |
| 5Khom resistor symbol | A24 | Component symbol |

<details>
<summary>XML trace associated with each row in the main wiring table</summary>

Where an assignment and its associated drawing path differ, the row below gives the XML endpoint and Section 9 explains the comparison. The reported edge sequence follows the drawing.

| Main table row | XML route group | Drawn edge sequence from the associated first endpoint |
|---|---|---|
| 1 | K01 | A277, A193, A234, A237, A238 |
| 2 | K02 | A190, A278, A235, A242, A243 |
| 3 | K03 | A189, A196, A191, A236, A240 |
| 4 | K04 | A179, A198, A247 |
| 5 | K05 | A210, A245, A178 |
| 6 | K06 | A180, A200, A249 |
| 7 | K07 | A212, A251, A181 |
| 8 | K08 | A185, A202, A259 |
| 9 | K09 | A214, A253, A186 |
| 10 | K10 | A184, A204, A261 |
| 11 | K11 | A216, A255, A187 |
| 12 | K12 | A183, A206, A263 |
| 13 | K13 | A218, A257, A188 |
| 14 | K14 | A182, A208, A265 |
| 15 | F-I1 | A123, A230, A120, A110, A111, A112 |
| 16 | F-I2 | A122, A232, A121, A116, A117, A118 |
| 17 | G-LOG | A113, A268, A267 |
| 18 | G-LOG | A113, A114 |
| 19 | G-LOG | A113, A115 |
| 20 | G-LOG | A113, A177 |
| 21 | F-O1 | A20, A19 |
| 22 | F-G1 | A119, A18 |
| 23 | F-O2 | A125, A21 |
| 24 | F-G2 | A124, A22 |
| 25 | S01 | A127, A166, A164, A158, A226 |
| 26 | S02 | A128, A171, A168, A224, A159 |
| 27 | S03 | A129, A172, A169, A228, A160 |
| 28 | S04 | A130, A165, A163, A162, A222 |
| 29 | S05 | A131, A170, A167, A220, A161 |
| 30 | T-H | A6 |
| 31 | P15 | A7, A26 |
| 32 | T-C | A8 |
| 33 | P15 | A25, A26 |
| 34 | P18 | A11, A30 |
| 35 | P18 | A10, A30 |
| 36 | P13 | A14, A28 |
| 37 | P14 | A15, A29 |
| 38 | B01 | A16, A31 |
| 39 | B05 | A17, A32 |
| 40 | B12 | A36, A35, A34, A33 |
| 41 | B05 | A37, A32 |
| 42 | B03 | A39, A38 → BTN20 3 in the XML |
| 43 | B05 | A40, A32 |
| 44 | B02 | A42, A41 → BTN20 2 in the XML |
| 45 | B05 | A43, A32 → BTN20 5 in the XML |
| 46 | B01 | A47, A46, A31 → BTN20 1 in the XML. Candidate path for the corrected row. |
| 47 | B07 | A44, A45 → BTN20 7 in the XML. Candidate path for the corrected row. |
| 48 | B01 | A48, A49, A50, A51, A46, A31 → BTN20 1 in the XML |
| 49 | B16 | A60, A53, A54, A61 → BTN20 16 in the XML, with the gap noted above |
| 50 | B12 | A63, A62, A56, A55, A35, A34, A33 |
| 51 | B16 | A64, A65, A66, A54, A61 |
| 52 | B16 | A68, A67, A65, A66, A54, A61 |
| 53 | B03 | A71, A70, A57, A38 |
| 54 | B16 | A69, A67, A65, A66, A54, A61 |
| 55 | B02 | A73, A72, A58, A41 |
| 56 | B01 | A74, A49, A50, A51, A46, A31 |
| 57 | B18 | A77, A76, A75, A59 → BTN20 18 in the XML |
| 58 | B13 | A81, A80, A78, A79 |
| 59 | B17 | A85, A84, A83, A82 → BTN20 17. See Section 9 for the relay-side contact. |
| 60 | AC1 | A101, A100, A91 |
| 61 | AC2 | A103, A102, A89 |
| 62 | AC3 | A105, A104, A92 |
| 63 | AC4 | A106, A107, A94 |
| 64 | AC5 | A108, A109, A96 |
| 65 | AC-N | A99, A98, A90 |
| 66 | AC-N | A99, A98, A88 |
| 67 | AC-N | A99, A98, A93 |
| 68 | AC-N | A99, A98, A95 |
| 69 | AC-N | A99, A98, A97 |
| 70 | V-REL | A275, A274 |
| 71 | G-REL | A272, A271 |
| 72 | V-DET | A175, A135 |
| 73 | G-DET | A176, A148 |
| 74 | Stub VCC left | A126 |
| 75 | Stub S06 | A132 |
| 76 | Stub S07 | A133 |
| 77 | Stub S08 | A134 |

</details>

## 8. Drawing discrepancies

These checks compare the drawing with the selected connections. They do not identify current operating faults. The [reported pump indication](10_test_scenarios_and_fault_injection.md#current-bench-status) follows Outputs pin 5 and Neutral through detector L3/N3, then S03 (SO3) to Mega D26 relative to Mega GND.

### Confirmed diagram discrepancies

The user confirmed both button pairs on the Aurelia ribbon. Relay 13 uses BTN20 pin 1 as common and pin 18 for Group 2 button 5. Relay 14 uses pin 13 as common and pin 17 for hot water. Both pairs agree with the drawing’s board endpoints and the recorded button tests. The project map specifies `NO14` for the hot-water lead. The earlier drawing review identified `NC14` at the relay end, so that screw still needs a physical check. Seven other relay assignments have different board endpoints in the drawing, as detailed in Section 9. [Button test record](15_arduino_connection.md#verified-20-pin-button-mapping) · [Project relay table](20_current_wiring_map.md#single-16-channel-relay-board)

The Arduino number callouts and the relay input-header close-up include physical alignment differences. For example, the D2 callout's downward lead is near printed `0` on the Mega photo. Several evenly spaced `2`–`14` leaders on the relay close-up do not align with the corresponding numbers printed across the underlying photo. The main table uses the explicit logical callouts. Photo positions alone are insufficient to identify those physical sockets.

### Potential electrical risks

| Item | Why it matters |
|---|---|
| Relay 14 contact type | The hot-water pair should be open at idle. A lead on `NC14` would close pins 13 and 17 while the relay is de-energized. |
| AC-side identity and isolation | The diagram routes the detector's common AC return to the middle Aurelia terminal marked `−`, and the project map calls this machine neutral. The middle terminal's role and the AC detector's voltage rating are not established by the photos. There is no diagram evidence of a link to Arduino GND. |
| 5 V / 2 A distribution | The supply rating appears on the box. The relay and detector requirements, current draw under simultaneous operation and the ties between their return terminals are not specified by the figure. No polarity reversal or power-to-ground short is confirmed in the drawing. |
| Flowmeter isolation and reference | The separate PC817 input and output grounds are drawn. The image leaves jumper configuration, output behavior and the Aurelia board's acceptance of the pulses unverified. |

### Connections requiring manual verification

- Check the seven relay routes with conflicting endpoints in Section 9 against the physical harness. Verify the Relay 14 contact at the module and the Mega and relay input pin identities against their board markings.
- Check the gap between A60 and A53 on the drawn BTN20 16 route and the gaps on the four detector neutral branches. Check the D2 and D33 routes where a lead stops short of its callout.
- Verify the internal ties between the upper and lower supply terminals, between relay screw/header GND, and between detector left/right GND. The lead polarities are user-confirmed. Internal continuity remains open.
- Confirm that the Aurelia middle `Power Input` terminal serves the intended machine neutral reference and that the real detector inputs match the depicted left/right terminal assignment.
- Confirm PC817 output-side `OUT` and `G` behavior, jumper positions and pulse acceptance on the bench when flowmeter troubleshooting resumes.

Four detector logic leads are intentionally open in the figure. Its left `VCC` and `S06`–`S08` end without a mating wire. The absence of wires on relay inputs 15–16, detector AC pairs 6–8, PC817 channels 3–4 and the other unassigned board pins is consistent with their unused status in the project map.

## 9. Drawing routes requiring verification

`NEEDS VERIFICATION` flags an assignment that differs from its associated XML route, a relay contact whose physical identity is uncertain, or a drawn gap. The connections below use the current wiring table labels. XML route endpoints are stated in the evidence column. Shared internal supply and ground continuity still requires an electrical check across the relevant modules. Open stubs have no second component.

| Main table row | Documented connection | Status | Reason to verify |
|---|---|---|---|
| 2 | Arduino Mega 2560 D2 → 16 Relay Module Low Level Trigger Input 2 | **NEEDS VERIFICATION** | A278 stops 10 drawing units before the upper edge of the D2 callout. Its alignment indicates D2. The underlying board-photo socket also differs from the callout. |
| 7 | Arduino Mega 2560 D33 → 16 Relay Module Low Level Trigger Input 7 | **NEEDS VERIFICATION** | A251 begins 10 drawing units beyond the right edge of the D33 callout. Its alignment supports the route to relay input 7. |
| 28 | 8-channel AC detector S04 → Arduino Mega 2560 D27 | **NEEDS VERIFICATION** | The XML route A130/A165/A163/A162/A222 ends at D23. No bench reading of the D27 connection is recorded. |
| 42 | `COM7` → BTN20 2 | **NEEDS VERIFICATION** | The associated XML path A39/A38 ends at BTN20 3. |
| 44 | `COM8` → BTN20 1 | **NEEDS VERIFICATION** | The associated XML path A42/A41 ends at BTN20 2. |
| 45 | `NO8` → BTN20 7 | **NEEDS VERIFICATION** | The associated XML path A43/A32 ends at BTN20 5. The separate A40 branch remains documented for NO7 → BTN20 5. |
| 46 | `COM6` → BTN20 3 | **NEEDS VERIFICATION** | The candidate XML path A47/A46/A31 ends at BTN20 1. Verify whether A47 corresponds to COM6. A48 is a separate branch on the same drawn bus. |
| 47 | `NO6` → BTN20 5 | **NEEDS VERIFICATION** | The candidate XML path A44/A45 ends at BTN20 7. Verify whether A44 corresponds to NO6. |
| 48 | `NO9` → BTN20 16 | **NEEDS VERIFICATION** | The XML route from A48 ends at BTN20 1. |
| 49 | `COM9` → BTN20 1 | **NEEDS VERIFICATION** | The XML route from A60 approaches BTN20 16. A60 stops 5.75 drawing units from the A53 rail centerline. |
| 59 | `NO14` (intended contact) → BTN20 17 | **NEEDS VERIFICATION** | The user confirmed BTN20 pin 17 for hot water. A85/A84/A83/A82 reaches pin 17. Verify which relay screw carries A85. The drawing review identified `NC14`, while the project map specifies `NO14`. |
| 63 | Aurelia control board Outputs 10 → 8-channel AC detector AC pair 4, left screw (L4) | **NEEDS VERIFICATION** | The XML route A106/A107/A94 starts at Outputs 2. No bench reading of the Outputs 10 connection is recorded. |
| 66 | Aurelia control board Power Input − (middle) → 8-channel AC detector AC pair 2, right screw (N2) | **NEEDS VERIFICATION** | A88 stops at y=2400, 5 drawing units below the A98 bus centerline. The rendered end has a fine gap. Check continuity to the board-side neutral. |
| 67 | Aurelia control board Power Input − (middle) → 8-channel AC detector AC pair 3, right screw (N3) | **NEEDS VERIFICATION** | A93 stops at y=2400, 5 drawing units below the A98 bus centerline. The rendered end has a fine gap. Check continuity to the board-side neutral. |
| 68 | Aurelia control board Power Input − (middle) → 8-channel AC detector AC pair 4, right screw (N4) | **NEEDS VERIFICATION** | A95 stops at y=2400, 5 drawing units below the A98 bus centerline. The rendered end has a fine gap. Check continuity to the board-side neutral. |
| 69 | Aurelia control board Power Input − (middle) → 8-channel AC detector AC pair 5, right screw (N5) | **NEEDS VERIFICATION** | A97 stops at y=2400, 5 drawing units below the A98 bus centerline. The rendered end has a fine gap. Check continuity to the board-side neutral. |
| 74 | 8-channel AC detector VCC (left end of logic header) → Open end Unknown | **Open stub** | A126 ends in free space next to the detector logic-header label. There is no drawn second component. |
| 75 | 8-channel AC detector S06 → Open end Unknown | **Open stub** | A132 ends in free space next to the detector logic-header label. There is no drawn second component. |
| 76 | 8-channel AC detector S07 → Open end Unknown | **Open stub** | A133 ends in free space next to the detector logic-header label. There is no drawn second component. |
| 77 | 8-channel AC detector S08 → Open end Unknown | **Open stub** | A134 ends in free space next to the detector logic-header label. There is no drawn second component. |

Rows 45 and 47 need reconciliation. A43/A32 ends at BTN20 5 and A44/A45 ends at BTN20 7. The supplied assignments reverse those destinations. Several other BTN20 pins already serve multiple branches. The corrected rows retain separate branch references and the original route groups.

## 10. Connection Verification Summary

A **wire segment** is one draw.io conductor edge object and can contain several straight legs. A **net** is a group of wire segments that route a common signal or reference. A **component-to-component connection** is one table row between two terminals. Shared nets use several rows, and each resistor separates the wires at its two leads.

| Metric | Total | What is counted |
|---|---|---|
| XML edge objects scanned | 204 | 201 wire edge objects, two resistor symbols and one decorative link. |
| Relevant XML wire segments | 201 | 197 route edge objects plus 4 open-stub edge objects. |
| Non-zero straight wire legs in the XML | 289 | 291 stored wire legs, with two zero-length legs from repeated waypoints. Retraced legs are stored strokes, not extra wires. |
| Distinct routed electrical nets identified | 52 | Route groups shown in Section 7. The five small gaps in the neutral and BTN20 16 routes are flagged. Open stubs are excluded. |
| Component-to-component routes documented | 73 | Each pair of external terminals is represented once. One shared route group can produce several rows. |
| Connections documented without a row-level discrepancy | 57 | Assignments supported by the drawing or the user's manual inspection, with no open discrepancy in the row. |
| Connections requiring manual verification | 16 | Seven corrected relay routes differ from their XML endpoints, including the Relay 9 route with a gap. The two detector channel 4 rows also differ from the drawing. One Relay 14 contact type and six additional rows with drawn gaps also need verification. |
| Unresolved terminal labels in the wiring table | 0 | The user supplied the contact IDs for the three formerly unnamed relay entries. Route pairing and continuity are tracked separately. |
| Rows with user-confirmed wiring information | 22 | The user confirmed 21 complete assignments and the BTN20 endpoint of row 59. These rows overlap the two row-level status counts above. |
| Open stubs | 4 | Four additional table rows end without a second component. |

Every XML edge is assigned exactly once to a route group, an open stub or a non-wire symbol. The main, component, power and ground tables use the same documented assignments. The route index keeps the original edge sequences and identifies the drawn destination where it differs. Each main-table terminal pair is unique. Physical continuity, module ratings and live behavior remain unmeasured by this review.

## 11. User-Confirmed Wiring Corrections

These entries record the user’s wiring corrections and confirmations. For Relay 14, the user confirmed the two BTN20 pins, and the project map identifies the intended normally open contact. Section 9 tracks the physical screw identification.

| Component | Previous Assignment | Corrected Assignment | Status |
|---|---|---|---|
| 16 Relay Module Low Level Trigger | Unknown → 5Khom resistor Relay-side lead | NO1 → 5Khom resistor Relay-side lead | User-confirmed |
| 16 Relay Module Low Level Trigger | NO1 → Aurelia Inputs 18 | COM1 → Aurelia Inputs 18 | User-confirmed |
| 16 Relay Module Low Level Trigger | COM7 → Aurelia BTN20 3 | COM7 → Aurelia BTN20 2 | User-confirmed · XML route discrepancy open |
| 16 Relay Module Low Level Trigger | COM8 → Aurelia BTN20 2 | COM8 → Aurelia BTN20 1 | User-confirmed · XML route discrepancy open |
| 16 Relay Module Low Level Trigger | NO8 → Aurelia BTN20 5 | NO8 → Aurelia BTN20 7 | User-confirmed · XML route discrepancy open |
| 16 Relay Module Low Level Trigger | Unnamed A47 lead → Aurelia BTN20 1 (candidate XML match) | COM6 → Aurelia BTN20 3 | User-confirmed · XML route discrepancy open |
| 16 Relay Module Low Level Trigger | Unnamed A44 lead → Aurelia BTN20 7 (candidate XML match) | NO6 → Aurelia BTN20 5 | User-confirmed · XML route discrepancy open |
| 16 Relay Module Low Level Trigger | NO9 → Aurelia BTN20 1 | NO9 → Aurelia BTN20 16 | User-confirmed · XML route discrepancy open |
| 16 Relay Module Low Level Trigger | COM9 → Aurelia BTN20 16 | COM9 → Aurelia BTN20 1 | User-confirmed · XML route discrepancy open |
| 16 Relay Module Low Level Trigger | NC10 → Aurelia BTN20 16 | NO10 → Aurelia BTN20 16 | User-confirmed |
| 16 Relay Module Low Level Trigger | NC11 → Aurelia BTN20 3 | NO11 → Aurelia BTN20 3 | User-confirmed |
| 16 Relay Module Low Level Trigger | NC12 → Aurelia BTN20 2 | NO12 → Aurelia BTN20 2 | User-confirmed |
| 16 Relay Module Low Level Trigger | COM13 → Aurelia BTN20 1 | COM13 → Aurelia BTN20 1 (Group 2 button 5 common) | User-confirmed · reconfirmed |
| 16 Relay Module Low Level Trigger | Originally NC13 → BTN20 18, then NO13 → BTN20 17 | NO13 → Aurelia BTN20 18 (Group 2 button 5) | User-confirmed · matches XML endpoint |
| 16 Relay Module Low Level Trigger | COM14 → Aurelia BTN20 13 | COM14 → Aurelia BTN20 13 (hot-water common) | User-confirmed · reconfirmed |
| 16 Relay Module Low Level Trigger | NC14 → Aurelia BTN20 17 in the drawing review | NO14 (intended contact) → Aurelia BTN20 17 (hot water) | User-confirmed BTN20 pin · physical relay screw unverified |
| 8-channel AC detector | S04 → Arduino Mega 2560 D23 | S04 → Arduino Mega 2560 D27 (Heater Enable) | User-confirmed · XML route discrepancy open |
| 8-channel AC detector | Aurelia Outputs 2 → AC pair 4, left screw (L4) | Aurelia Outputs 10 → AC pair 4, left screw (L4) | User-confirmed · XML route discrepancy open |
| power supply 5V 2A | Unknown (upper-left, VCC lead) → Relay module VCC (power screw) | Positive (upper-left, VCC lead) → Relay module VCC (power screw) | User-confirmed |
| power supply 5V 2A | Unknown (upper-right, GND lead) → Relay module GND (power screw) | Negative (upper-right, GND lead) → Relay module GND (power screw) | User-confirmed |
| power supply 5V 2A | Unknown (lower-left, VCC lead) → 8-channel AC detector VCC (right end of logic header) | Positive (lower-left, VCC lead) → 8-channel AC detector VCC (right end of logic header) | User-confirmed |
| power supply 5V 2A | Unknown (lower-right, GND lead) → 8-channel AC detector GND (right end of logic header) | Negative (lower-right, GND lead) → 8-channel AC detector GND (right end of logic header) | User-confirmed |
