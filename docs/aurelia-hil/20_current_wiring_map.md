# Canonical HIL Wiring Map

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

The 11 October 2026 map records the selected terminal pairs. Temperature resistor values were updated on 23 November. The Group 1 interface changed to an LCA710 after the original drawing. Arduino pin numbers below are digital pins.

For a picture of the Group 1 and hot-water wiring, see the [photo wiring](21_photo_wiring.md).

**Pump channel.** The operator reports that PM stays ON on the dashboard and the channel 3 LED stays lit. See [current bench status](10_test_scenarios_and_fault_injection.md#current-bench-status). The map below records connections, not a diagnosis.

The external supply is rated 5 V, 2 A. Check capacity against simultaneous relay and detector demand.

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
| SO4 | Arduino D27 | Heater Enable (ON/OFF) |
| SO5 | Arduino D22 | Group 1 valve EV1 |
| Left VCC | Disconnected | Duplicate power terminal unused |
| SO6-SO8 | Disconnected | Spare |

Confirm the detector accepts 5 V and the two header GND terminals share a rail. The current firmware expects detector LOW = AC present; verify that behavior on the actual module.

## AC Detector: Machine Side

| Aurelia AC output | Function | Detector input | Drawing wire color |
|---|---|---|---|
| Pin 7 | Hot-water valve EVHW | L1 | Orange |
| Pin 6 | Refill valve EVL | L2 | Green |
| Pin 5 | Pump PM | L3 | Red |
| Pin 10 | Heater Enable (ON/OFF) | L4 | Not recorded |
| Pin 1 | Group 1 valve EV1 | L5 | Cyan |

Detector channel 4 (L4, SO4) reads Heater Enable from Outputs pin 10. The operator made this connection on 27 December 2026. No bench reading of it is recorded yet. Outputs pin 2 and Mega D23 are not connected to the detector, so the Group 2 valve EV2 is not monitored.

Join detector **N1-N5 to machine Neutral (N)**. Machine Neutral is separate from Arduino GND and external supply 0 V. L6-L8/N6-N8 remain unused. Use a detector rated for the measured machine AC voltage.

## Flowmeter interface

| Group | Mega output relative to Mega GND | Aurelia Inputs signal and reference | Evidence |
|---|---|---|---|
| 1 | D5, active HIGH | 26 DOS1 and 25 GND1 | LCA710 replaced the PC817. The operator reports a normal brew with no alarm. |
| 2 | D6, active HIGH | 23 DOS2 and 22 GND2 | Group 2 operation reported. The installed driver model was not specified. |

The pairs above follow the [connection audit](CIRCUIT_CONNECTIONS.md). Its PC817 OUT/G labels and wire colors describe the original drawing. The operator reported on 27 December 2026 that the LCA710 uses pins 1, 2, 4 and 6: D5 through a series resistor to pin 1, Mega GND to pin 2, pin 6 to Inputs 26 and pin 4 to Inputs 25. The operator recalls the resistor as 240 Ohm. It has not been measured. The isolated output switches the signal to its own group reference. Keep both references separate from Mega GND and external supply 0 V. Inputs pin 27 (+12 V) is unused by the emulator.

See the [Group 1 bench result](10_test_scenarios_and_fault_injection.md#group-1-bench-result) for the pulse timing and outcome.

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
| Arduino GND | Logic-side reference for the flow drivers |
| Arduino USB | USB host / Raspberry Pi for power and serial |

The Arduino, relay logic, detector logic and flow driver **input** grounds share the same reference. Keep external +5 V disconnected from the USB-powered Arduino 5V pin. Relay contacts, isolated flow outputs and detector high-voltage terminals remain isolated from this logic ground.

## Firmware And Verification Status

The digital pin constants in `hil_firmware/hil_firmware.ino` match this map. The physical resistor order is IN1 / relay 1 = hot (5 kOhm) / D3 and IN2 / relay 2 = cold (150 kOhm) / D2. Firmware comments follow that assignment. Button inputs IN4-IN14 use D30-D40. The sketch sets `G1_BUTTON1_ONLY = false`. Both groups and hot water are enabled in source.

Check the actual module ratings, shared logic-ground continuity, relay resistance states, flow driver isolation and pulse levels before considering the design electrically validated. Original PDFs, measurement logs and the user's source drawing are supporting evidence rather than rewritten records of bench results.

## File Synchronization

Current wiring references use relay 1 / IN1 / D3 with the selected 5 kOhm resistor and relay 2 / IN2 / D2 with 150 kOhm. All 14 COM/NO assignments are explicit above; relay 11 COM and relay 12 COM both go to BTN20 pin 16. Detector N1-N5 go to AC Neutral, while relay/detector logic power comes from the separate external 5 V supply. Aurelia Inputs signal/reference pairs are 26/25 and 23/22.

Superseded drawing archives and redundant PNG copies were removed. Current PDF exports and the user's Drawio source stay local and are excluded from Git; the repository keeps the current Markdown, SVG and Quartus sources. Manufacturer PDFs, original machine measurements and dated dashboard reviews are source/history records, not alternative current wiring instructions.
