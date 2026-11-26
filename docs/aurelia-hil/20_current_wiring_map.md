# Canonical HIL Wiring Map

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

Adopted on 2026-10-11 from the user's terminal-by-terminal list. The temperature resistors were updated on 2026-11-23. This is the current connection map for the project and takes precedence over earlier wiring proposals. Documents 15 and 18, the Quartus diagrams, dashboard resistor references and current SVG guides follow this map. Arduino numbers below are **digital pins**, not analog pins.

This records the selected design; it does not claim completed electrical bench verification. PC817 output topology, jumper settings and accepted pulse behavior still need confirmation. The external supply is the user's **5 V, 2 A** supply; its capacity must be checked against the maximum simultaneous relay and detector current.

## Single 16-Channel Relay Board

The selected hot resistor is **5 kOhm**; cold is **150 kOhm**. The temperature, level and button channels all belong to **one** 16-channel board. Each input number controls the corresponding relay contact channel.

| Relay input | Arduino Mega | Function | Isolated COM/NO connection |
|---|---|---|---|
| IN1 | D3 | Temperature hot | Aurelia sensor pin 18 -> COM1; NO1 -> 5 kOhm -> sensor pin 15 |
| IN2 | D2 | Temperature cold | Aurelia sensor pin 18 -> COM2; NO2 -> 150 kOhm -> sensor pin 15 |
| IN3 | D4 | Water level full | Aurelia sensor pin 13 LP -> COM3; NO3 -> sensor pin 14 GND |
| IN4 | D30 | Group 1 button 1 | BTN20 pin 1 -> COM4; NO4 -> BTN20 pin 5 |
| IN5 | D31 | Group 1 button 2 | BTN20 pin 12 -> COM5; NO5 -> BTN20 pin 5 |
| IN6 | D32 | Group 1 button 3 | BTN20 pin 3 -> COM6; NO6 -> BTN20 pin 5 |
| IN7 | D33 | Group 1 button 4 | BTN20 pin 2 -> COM7; NO7 -> BTN20 pin 5 |
| IN8 | D34 | Group 1 button 5 | BTN20 pin 1 -> COM8; NO8 -> BTN20 pin 7 |
| IN9 | D35 | Group 2 button 1 | BTN20 pin 1 -> COM9; NO9 -> BTN20 pin 16 |
| IN10 | D36 | Group 2 button 2 | BTN20 pin 12 -> COM10; NO10 -> BTN20 pin 16 |
| IN11 | D37 | Group 2 button 3 | BTN20 pin 16 -> COM11; NO11 -> BTN20 pin 3 |
| IN12 | D38 | Group 2 button 4 | BTN20 pin 16 -> COM12; NO12 -> BTN20 pin 2 |
| IN13 | D39 | Group 2 button 5 | BTN20 pin 1 -> COM13; NO13 -> BTN20 pin 18 |
| IN14 | D40 | Hot-water button | BTN20 pin 13 -> COM14; NO14 -> BTN20 pin 17 |
| IN15-IN16 | Disconnected | Spare | Unused |

BTN20 means the **separate 20-pin button ribbon**, not the AC-output connector or the 13-27 sensor connector. Use dry COM/NO contacts with NC unused. The relay board is marked Low Level Trigger: LOW = ON, HIGH = OFF. Never enable temperature relays 1 and 2 together. COM/NO assignments above follow the user's exact terminal list, including COM11/COM12 on BTN20 pin 16. These isolated mechanical contact pairs have no polarity.

## AC Detector: Low-Voltage Header

| Detector header | Connection | Signal |
|---|---|---|
| Right VCC | External supply +5 V | Logic power |
| Right GND | External supply negative / 0 V | Logic ground |
| Left GND | Arduino GND | Shared logic reference |
| SO1 | Arduino D25 | Hot-water valve EVHW |
| SO2 | Arduino D24 | Refill valve EVL |
| SO3 | Arduino D26 | Pump PM |
| SO4 | Arduino D23 | Group 2 valve EV2 |
| SO5 | Arduino D22 | Group 1 valve EV1 |
| Left VCC | Disconnected | Duplicate power terminal unused |
| SO6-SO8 | Disconnected | Spare; optional heating telemetry not wired |

Confirm the detector accepts 5 V and the two header GND terminals share a rail. The current firmware expects detector LOW = AC present; verify that behavior on the actual module.

## AC Detector: Machine Side

| Aurelia AC output | Function | Detector input | Drawing wire color |
|---|---|---|---|
| Pin 7 | Hot-water valve EVHW | L1 | Orange |
| Pin 6 | Refill valve EVL | L2 | Green |
| Pin 5 | Pump PM | L3 | Red |
| Pin 2 | Group 2 valve EV2 | L4 | Purple |
| Pin 1 | Group 1 valve EV1 | L5 | Cyan |

Join detector **N1-N5 to machine Neutral (N)**. Machine Neutral is separate from Arduino GND and external supply 0 V. L6-L8/N6-N8 remain unused. Use a detector rated for the measured machine AC voltage.

## PC817 Input Side

The pictured module has individual **IN/G pairs**, not a separate input VCC terminal.

| Arduino Mega | PC817 | Drawing wire color |
|---|---|---|
| D5 | IN1 | Orange |
| D6 | IN2 | Purple |
| GND | Input G beside IN1 and input G beside IN2 | Green |

There is no separate external +5 V connection to this module in the selected wiring. D5/D6 drive its LED inputs through the module's existing circuitry. Channels 3 and 4 remain unused. Firmware currently uses HIGH = pulse ON; verify LED operation and sufficient drive on the purchased module.

## PC817 Isolated Output Side

| PC817 | Aurelia sensor connector | Drawing wire color |
|---|---|---|
| OUT1 | Pin 26 DOS1 | Pink |
| Output G beside OUT1 | Pin 25 GND1 | Blue |
| OUT2 | Pin 23 DOS2 | Dark green |
| Output G beside OUT2 | Pin 22 GND2 | Dark red |

**Pin 27 (+12 V) is not connected to the PC817 in this design.** Earlier pin 27-to-26/23 readings remain historical measurements, not emulator wiring instructions.

This is the selected pulse-to-ground circuit. Before connecting powered hardware, verify that OUT/G expose an isolated collector/emitter path with the chosen jumper settings, and that the board accepts pulses to its own GND1/GND2 references. Module terminal labels alone do not prove that topology. Do not join either PC817 output G to Arduino GND or external supply 0 V.

## External Power And Common Logic Ground

| Connection | Destination |
|---|---|
| External +5 V | Relay board's separate VCC screw terminal |
| External negative / 0 V | Relay board's separate GND screw terminal |
| Relay header GND | Arduino GND |
| Relay header 5V | Disconnected |
| External +5 V | Detector right VCC |
| External negative / 0 V | Detector right GND |
| Detector left GND | Arduino GND |
| Arduino GND | Both PC817 input G terminals |
| Arduino USB | USB host / Raspberry Pi for power and serial |

The Arduino, relay logic, detector logic and PC817 **input** grounds share the same reference. Keep external +5 V disconnected from the USB-powered Arduino 5V pin. Relay contacts, PC817 outputs and detector high-voltage terminals remain isolated from this logic ground.

## Firmware And Verification Status

The digital pin constants in `hil_firmware/hil_firmware.ino` match this map. The physical resistor order is IN1 / relay 1 = hot (5 kOhm) / D3 and IN2 / relay 2 = cold (150 kOhm) / D2. Button inputs IN4–IN14 use D30–D40. The sketch sets `G1_BUTTON1_ONLY = false`, so Group 1 Single (D30 / IN4) and Stop (D34 / IN8) are both available for the timed brew test. Group 1 brew pulses on D5 require the pump detector on D26 and EV1 detector on D22. EVL on D24 identifies boiler refill.

Check the actual module ratings, shared logic-ground continuity, relay resistance states, PC817 isolation/jumpers and pulse acceptance before considering the design electrically validated. Original PDFs, measurement logs and the user's source drawing are supporting evidence rather than rewritten records of bench results.

## File Synchronization

Current wiring references use relay 1 / IN1 / D3 with the selected 5 kOhm resistor and relay 2 / IN2 / D2 with 150 kOhm. All 14 COM/NO assignments are explicit above; relay 11 COM and relay 12 COM both go to BTN20 pin 16. Detector N1-N5 go to AC Neutral, while relay/detector logic power comes from the separate external 5 V supply. PC817 signal/ground pairs remain 26/25 and 23/22.

Superseded drawing archives and redundant PNG copies were removed. Current PDF exports and the user's Drawio source stay local and are excluded from Git; the repository keeps the current Markdown, SVG and Quartus sources. Manufacturer PDFs, original machine measurements and dated dashboard reviews are source/history records, not alternative current wiring instructions.
