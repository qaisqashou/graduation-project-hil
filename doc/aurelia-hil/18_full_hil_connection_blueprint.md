# Full HIL Connection Blueprint

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

> Current wiring authority: [20_current_wiring_map.md](20_current_wiring_map.md), adopted 2026-10-11. Its single 16-channel relay numbering, external supply and PC817 signal-to-ground wiring supersede earlier proposals. Historical machine measurements remain evidence, not emulator connection instructions.

This file is the full connection blueprint for the first practical HIL build.

It combines the hardware details from:

- [`06_hil_interface_and_safety.md`](06_hil_interface_and_safety.md)
- [`15_arduino_connection.md`](15_arduino_connection.md)
- [`17_dashboard_sensor_presentation.md`](17_dashboard_sensor_presentation.md)

## Project Scope For This Blueprint

The real hardware under test is:

```text
Nuova Simonelli Aurelia main board 04900714
```

The interface controller is:

```text
Arduino Mega
```

The computer running the dashboard/simulation is:

```text
Raspberry Pi 5, 4 GB RAM
```

The current dashboard version includes:

| Signal / Function | Direction | Included Now? |
|---|---|---:|
| `EV1` Group 1 solenoid output | Board -> HIL | Yes, read-only |
| `EV2` Group 2 solenoid output | Board -> HIL | Yes, read-only |
| `EVL` refill solenoid output | Board -> HIL | Yes, read-only |
| `EVHW` hot-water solenoid output | Board -> HIL | Yes, read-only |
| `PM` pump output | Board -> HIL | Yes, read-only |
| Pressure Switch / heating demand | Software logic, optional telemetry | Yes, automatic |
| Temperature / heat sensor emulator | HIL -> Board | Yes |
| Water level `LP` emulator | HIL -> Board | Yes |
| Group 1 flowmeter emulator | HIL -> Board | Yes |
| Group 2 flowmeter emulator | HIL -> Board | Yes |
| Group 1 / Group 2 / Hot Water buttons | HIL -> Board | Wiring included on IN4-IN14; firmware currently limits bench commands to Group 1 button 1 |
| Steam levers / service buttons | HIL -> Board | No, deferred |

## High-Level Block Diagram

```text
Raspberry Pi 5, 4 GB RAM
  - Runs dashboard
  - Runs simulation logic
  - Stores logs
  - Sends JSON commands
          |
          | USB serial
          v
Arduino Mega
  - Reads dashboard commands
  - Controls relay module inputs
  - Controls PC817 pulse inputs
  - Reads isolated AC detector outputs
  - Reports telemetry back to Raspberry Pi
          |
          +------------------ relay module input side
          |                     |
          |                     +-- relay contact side -> board sensor/contact pins
          |
          +------------------ PC817 input side
          |                     |
          |                     +-- isolated PC817 output side -> board flowmeter pins
          |
          +------------------ AC detector logic side
                                |
                                +-- isolated AC detector high-voltage side -> board outputs

04900714 control board
  - Real board under test
  - No real pump, valves, heater, boiler, flowmeters, water path, or sensors required
```

## Critical Safety Boundary

Never connect Arduino Mega, Raspberry Pi, USB, or laptop hardware directly to machine 208-240 V / 230 V wiring.

Use this rule:

```text
Board high-voltage side -> rated isolated module -> Arduino Mega logic side
```

For every connection:

| Side | Can Share Arduino Ground? | Notes |
|---|---:|---|
| Relay module input side | Yes | Arduino controls relay coils/module inputs. |
| Relay contact side | No | This side touches board pins only. |
| PC817 input side | Yes | Arduino generates LED/input pulses. |
| PC817 isolated output side | No | This side touches board flowmeter pins only. |
| AC detector logic output side | Yes | Arduino reads low-voltage detector output. |
| AC detector high-voltage input side | No | This side touches board AC outputs only. |
| Raspberry Pi USB side | Yes through USB serial | Only talks to Arduino Mega, not to board pins. |

## Component List

Based on the current docs, the first build needs these blocks.

| Component | Quantity | Purpose |
|---|---:|---|
| Raspberry Pi 5, 4 GB RAM | 1 | Runs dashboard, simulation, logs, and AI helper. |
| Arduino Mega | 1 | Real-time interface controller. |
| USB cable, Raspberry Pi to Arduino Mega | 1 | Serial communication and possibly Arduino logic power. |
| 16-channel 5 V relay module | 1; 14 channels used | IN1-IN2 temperature, IN3 level, IN4-IN14 buttons; IN15-IN16 spare. |
| PC817 optocoupler module | 2 channels used | Group 1 and Group 2 flowmeter pulses. |
| Rated 220/230 VAC detector / optocoupler input module | 5 channels required, 6 if pressure telemetry is added | Reads `EV1`, `EV2`, `EVL`, `EVHW`, `PM`, optional pressure/heating telemetry. |
| Precision resistor `200 kOhm`, 1 percent preferred | 1 | Cold temperature sensor emulation. |
| Precision resistor `150 kOhm`, 1 percent preferred | 1 | Hot temperature sensor emulation. |
| External 5 V supply | 1, selected 5 V / 2 A; capacity to verify | Powers relay board and detector logic; PC817 input pairs are driven by Arduino D5/D6. |
| Terminal blocks / screw terminals | As needed | Safer connection than loose jumpers near the board. |
| Labels / wire markers | As needed | Prevents pin mistakes. |
| Enclosure / insulated mounting plate | 1 | Keeps high-voltage and low-voltage sections separated. |
| Emergency disconnect / safe power switch | 1 | Lets power be removed without touching live wiring. |

Items to confirm from the exact modules you bought:

| Item To Confirm | Why It Matters |
|---|---|
| Relay module active-low or active-high | Firmware must know whether `LOW` or `HIGH` turns a relay ON. |
| Relay power and ground continuity | Selected board uses separate VCC/GND screw terminals; header 5V is unused and header GND joins Arduino GND. |
| PC817 module active-low or active-high | Firmware must know whether `LOW` or `HIGH` turns the optocoupler ON. |
| PC817 output terminal labels | Must identify the isolated transistor output before connecting to board pins. |
| AC detector input rating | Must be rated for 220/230 VAC. |
| AC detector output logic | Many modules output `LOW` when AC is present; firmware must normalize this. |
| Raspberry Pi power supply | Raspberry Pi 5 should have a stable supply and should not power relay coils. |

## Power Blueprint

### Raspberry Pi 5

```text
Raspberry Pi 5 power -> dedicated Raspberry Pi USB-C power supply
```

The Raspberry Pi should run:

```text
Dashboard / web app
Simulation logic
Test logs
Serial communication to Arduino Mega
```

### Arduino Mega

```text
Raspberry Pi USB -> Arduino Mega USB
```

The USB connection is for:

```text
Serial communication
Arduino programming
Arduino logic power if stable
```

Do not power relay coils or high-current modules from the Raspberry Pi USB port.

### External 5 V Supply For Interface Modules

Selected supply: **5 V, 2 A**, shared by the relay board and detector logic. Confirm the total load before declaring the supply sufficient.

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

Only the relay/detector logic side and PC817 input side share Arduino ground. Keep relay contacts, PC817 outputs and detector high-voltage inputs separate. Do not connect external +5 V to the USB-powered Mega 5V pin.

## Raspberry Pi To Arduino Mega Communication

Use USB serial.

Possible Linux device names:

```text
/dev/ttyACM0
/dev/ttyACM1
/dev/ttyUSB0
```

Use newline-delimited JSON.

Dashboard -> Arduino Mega example:

```json
{"temperature":"cold","level":"full","flow_g1":"good","flow_g2":"no_flow"}
```

Arduino Mega -> Dashboard example:

```json
{"ev1":0,"ev2":0,"evl":0,"evhw":0,"pm":0,"heater":0,"pressure_switch":null,"flow1_hz":0,"flow2_hz":0}
```

Use this meaning:

```text
1 = ON / active
0 = OFF / inactive
null = unknown / not wired / not validated
```

## Canonical Arduino Mega Pin Plan

The current authority is document 20. The complete single-board relay mapping is:

| Relay input | Arduino Mega | Function | Isolated COM/NO connection |
|---|---|---|---|
| IN1 | D3 | Temperature hot | Aurelia sensor pin 18 -> COM1; NO1 -> 150 kOhm -> sensor pin 15 |
| IN2 | D2 | Temperature cold | Aurelia sensor pin 18 -> COM2; NO2 -> 200 kOhm -> sensor pin 15 |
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

### Arduino Digital Outputs

| Arduino Pin | Signal Name | Module Input | Purpose |
|---|---|---|---|
| D2 | `TEMP_COLD_RELAY` | Relay CH2 IN | Connects `200 kOhm` cold resistor. |
| D3 | `TEMP_HOT_RELAY` | Relay CH1 IN | Connects `150 kOhm` hot resistor. |
| D4 | `LEVEL_FULL_RELAY` | Relay CH3 IN | Bridges `LP` to `GND` for level full. |
| D5 | `FLOW_G1_OPTO` | PC817 CH1 IN | Generates Group 1 flowmeter pulses. |
| D6 | `FLOW_G2_OPTO` | PC817 CH2 IN | Generates Group 2 flowmeter pulses. |

### Arduino Digital Inputs

Use pullups or module-defined logic as required by the detector board.

| Arduino Pin | Signal Name | Module Output | Meaning After Firmware Normalization |
|---|---|---|---|
| D22 | `SENSE_EV1` | AC detector SO5 | `EV1` Group 1 solenoid ON/OFF |
| D23 | `SENSE_EV2` | AC detector SO4 | `EV2` Group 2 solenoid ON/OFF |
| D24 | `SENSE_EVL` | AC detector SO2 | Refill solenoid ON/OFF |
| D25 | `SENSE_EVHW` | AC detector SO1 | Hot-water solenoid ON/OFF |
| D26 | `SENSE_PM` | AC detector SO3 | Pump ON/OFF |
| D27 | `SENSE_HEATING_DEMAND` | Optional AC detector output | Pressure-switch / heating demand telemetry, if wired |

If the Pressure Switch is software-only in the current version, leave D27 unwired and report `pressure_switch` from simulation logic.

## Temperature / Heat Sensor Wiring

Purpose:

```text
Simulate the boiler temperature sensor.
```

Board pins:

```text
Pin 18 = blue temperature sensor wire / about 5.09 V line
Pin 15 = brown temperature sensor wire / temperature signal path
```

Relay channels:

```text
Relay CH2 = cold resistor
Relay CH1 = hot resistor
```

Contact-side wiring:

```text
Board pin 18 -> Relay CH2 COM
Relay CH2 NO -> 200 kOhm resistor -> Board pin 15

Board pin 18 -> Relay CH1 COM
Relay CH1 NO -> 150 kOhm resistor -> Board pin 15
```

Arduino-side wiring:

```text
Relay CH2 IN -> Arduino Mega D2
Relay CH1 IN -> Arduino Mega D3
Relay screw VCC -> external +5 V; screw GND -> external 0 V
Relay header GND -> Arduino GND; header 5V -> unused
Relay module GND -> external 5 V GND and Arduino GND
```

State table:

| Dashboard State | D2 / CH2 | D3 / CH1 | Board Sees |
|---|---|---|---|
| `cold` | ON | OFF | About `200 kOhm` |
| `hot` | OFF | ON | About `150 kOhm` |
| `missing` | OFF | OFF | Open circuit |

Firmware rule:

```text
Never turn CH2 and CH1 ON together.
```

Test before board connection:

```text
1. Connect relay module only.
2. Command cold/hot/missing from dashboard.
3. Confirm relay LEDs/clicks.
4. On the contact-side wires, measure:
   cold = about 200 kOhm
   hot = about 150 kOhm
   missing = open circuit / OL
5. Only then connect to board pins 18 and 15.
```

## Water Level Sensor Wiring

Purpose:

```text
Simulate boiler level probe `LP`.
```

Board pins:

```text
Pin 13 = LP level input
Pin 14 = GND reference for LP
```

Relay channel:

```text
Relay CH3 = level full contact
```

Contact-side wiring:

```text
Board pin 13 LP  -> Relay CH3 COM
Board pin 14 GND -> Relay CH3 NO
```

Arduino-side wiring:

```text
Relay CH3 IN -> Arduino Mega D4
Relay screw VCC -> external +5 V; screw GND -> external 0 V
Relay header GND -> Arduino GND; header 5V -> unused
Relay module GND -> external 5 V GND and Arduino GND
```

State table:

| Dashboard State | D4 / CH3 | Board Sees |
|---|---|---|
| `level = full` | ON | `LP` connected to `GND` |
| `level = low` | OFF | `LP` open |

Expected board behavior:

| Level State | Expected Board Response |
|---|---|
| `low` | Board should request refill: `EVL=ON`, usually `PM=ON`. |
| `full` | Board should see level satisfied and avoid refill error. |

Test before board connection:

```text
1. Connect relay module only.
2. Command level low/full.
3. Confirm CH3 changes state.
4. With board powered OFF and unplugged, check continuity on contact wires:
   low = open
   full = continuity
5. Only then connect to board pins 13 and 14.
```

## Water Flowmeter Wiring

Purpose:

```text
Simulate Group 1 and Group 2 flowmeter pulses.
```

Use PC817 optocoupler channels, not mechanical relays.

Board pins:

```text
Pin 27 = shared flowmeter supply / power line
Pin 26 = DOS1 / Group 1 pulse line
Pin 23 = DOS2 / Group 2 pulse line
Pin 25 = GND1
Pin 22 = GND2
```

PC817 isolated output side (selected pulse-to-ground design):

```text
PC817 OUT1 -> board pin 26 DOS1
PC817 output G beside OUT1 -> board pin 25 GND1
PC817 OUT2 -> board pin 23 DOS2
PC817 output G beside OUT2 -> board pin 22 GND2
Board pin 27 (+12 V) -> unused by this emulator
```

Verify isolated OUT/G collector/emitter topology, jumper settings and board pulse-to-ground acceptance before powered connection. This selected circuit replaces the earlier pin 27-to-signal proposal; it is not a record of completed bench verification.

Arduino-side wiring:

```text
PC817 IN1 -> Arduino digital D5
PC817 IN2 -> Arduino digital D6
Both PC817 input G terminals -> Arduino GND
No separate PC817 VCC feed; channels 3 and 4 unused
```

PC817 output G terminals remain isolated from Arduino/external-supply ground.

Dashboard states:

| Dashboard State | Arduino Action | Board Sees |
|---|---|---|
| `flow_g1 = good` | Pulse D5 / PC817 CH1 | Group 1 flow pulses |
| `flow_g1 = no_flow` | Stop D5 pulses | No Group 1 flow |
| `flow_g2 = good` | Pulse D6 / PC817 CH2 | Group 2 flow pulses |
| `flow_g2 = no_flow` | Stop D6 pulses | No Group 2 flow |

First firmware pulse behavior:

```text
Good flow = regular pulses
No flow = no pulses
Low flow = not included yet
```

Expected board behavior:

| Scenario | Expected Board Response |
|---|---|
| Group 1 active + good flow | Board accepts Group 1 flow. |
| Group 1 active + no flow | Board should eventually show `DOSER ERR. GR.1`. |
| Group 2 active + good flow | Board accepts Group 2 flow. |
| Group 2 active + no flow | Board should eventually show `DOSER ERR. GR.2`. |

Test before board connection:

```text
1. Connect Arduino Mega to PC817 module input side only.
2. Command Group 1 good flow.
3. Confirm PC817 CH1 LED/output activity.
4. Command Group 2 good flow.
5. Confirm PC817 CH2 LED/output activity.
6. Command no flow and confirm no pulses.
7. Only then connect the isolated output side to board pins.
```

## Read-Only Solenoid And Pump Detection

Purpose:

```text
Read board output commands without connecting real loads to Arduino Mega.
```

Use a rated 220/230 VAC detector / optocoupler input module.

Module terminals: high-voltage inputs `L1/N1` to `L8/N8`; low-voltage header `VCC, GND, SO1-SO8, GND, VCC`.

Board output mapping (as built):

| Board Output | Board Point | AC Detector High-Voltage Side |
|---|---|---|
| `EVHW` hot-water solenoid | Pin 7 | `L1` |
| `EVL` refill solenoid | Pin 6 | `L2` |
| `PM` pump | Pin 5 | `L3` |
| `EV2` Group 2 solenoid | Pin 2 | `L4` |
| `EV1` Group 1 solenoid | Pin 1 | `L5` |

`N1` to `N5` are joined together and connected to the machine's main Neutral (`N`).

Arduino low-voltage side:

| Detector Output | Arduino Mega Pin | Telemetry Field |
|---|---|---|
| `SO1` | D25 | `evhw` |
| `SO2` | D24 | `evl` |
| `SO3` | D26 | `pm` |
| `SO4` | D23 | `ev2` |
| `SO5` | D22 | `ev1` |
| Right `VCC` / right `GND` | External +5 V / external 0 V | Detector logic power |
| Left `GND` | Arduino GND | Shared logic reference |
| Left `VCC`; `SO6-SO8` | Disconnected | Duplicate supply / spare outputs |

This detector order is the canonical/original project connection order:
L1-L5 = EVHW, EVL, PM, EV2, EV1; SO1-SO5 = D25, D24, D26, D23, D22.
Confirm the printed SO labels, 5 V rating and continuity between the two header GND terminals.

Measured output behavior:

```text
Board output OFF = about 0-1 VAC
Board output ON  = about 230-237 VAC
```

Most detector modules use inverted logic:

```text
AC present = Arduino input LOW
AC absent  = Arduino input HIGH
```

Firmware should normalize this:

```text
Telemetry 1 = board output ON
Telemetry 0 = board output OFF
Telemetry null = unknown / not wired / not validated
```

Dashboard behavior:

```text
EV1, EV2, EVL, EVHW, PM are read-only.
The user cannot force them ON/OFF from the dashboard.
```

## Pressure Switch / Heating Demand Logic

Current decision:

```text
Pressure Switch is software logic, not a manual dashboard switch.
```

Dashboard logic value:

| Logic Value | Dashboard Label | Meaning |
|---:|---|---|
| `1` / `ON` | `Heating Demand` / `Pressure Low` | Virtual pressure/temperature is below target. |
| `0` / `OFF` | `OK` | Virtual pressure/temperature reached target. |
| `null` | `Unknown` | Logic or telemetry is unavailable. |

Software behavior:

```text
If virtual pressure/temp is below target:
  pressure_switch = 1

If virtual pressure/temp reaches target:
  pressure_switch = 0

If heater command is active but virtual pressure/temp does not rise:
  fault = heater_no_rise
```

Optional read-only telemetry later:

| Signal | Board Point | Detector | Arduino Pin |
|---|---|---|---|
| Heating demand / pressure-switch telemetry | Pressure-switch two terminals | Rated AC detector `L6/N6` -> `SO6` | D27 |

Measured behavior from previous docs:

```text
Pressure switch about 0 VAC = pressure OK / no heating demand
Pressure switch about 228-237 VAC = heating demand active / pressure low
```

If CH6 is not wired, the dashboard should still compute pressure-switch state from simulation logic.

## Raspberry Pi Dashboard Responsibilities

The Raspberry Pi 5 should run:

```text
Dashboard UI
Serial service to Arduino Mega
Virtual machine state
Pressure-switch logic
Test logs
Fault-state evaluation
AI helper / knowledge lookup later
```

The dashboard should let the user change only:

```text
temperature = cold / hot / missing
level = full / low
flow_g1 = good / no_flow
flow_g2 = good / no_flow
```

The dashboard should show as read-only:

```text
EV1
EV2
EVL
EVHW
PM
Pressure Switch
Heater / heating demand if telemetry exists
```

## Arduino Mega Firmware Responsibilities

Arduino Mega should:

```text
1. Read JSON commands from Raspberry Pi over USB serial.
2. Switch temperature relays safely.
3. Switch water-level relay safely.
4. Generate or stop flowmeter pulses through PC817 channels.
5. Read isolated AC detector outputs.
6. Normalize active-low/active-high module behavior.
7. Send telemetry JSON back to Raspberry Pi.
8. Default to safe states on startup or serial loss.
```

Recommended default safe states:

| Function | Startup State |
|---|---|
| Temperature | `missing` or `cold`, depending on test plan |
| Water level | `low` |
| Flow G1 | `no_flow` |
| Flow G2 | `no_flow` |
| Output telemetry | `null` until detector readings are valid |

## Bring-Up Procedure

Use this order. Do not connect everything at once.

### Stage 1: Raspberry Pi To Arduino Only

```text
1. Power Raspberry Pi 5.
2. Connect Arduino Mega by USB.
3. Confirm serial port appears.
4. Send test JSON.
5. Confirm Arduino replies with telemetry JSON.
```

### Stage 2: Relay Module Only

```text
1. Connect relay module input side to Arduino/external 5 V.
2. Do not connect relay contacts to board.
3. Test D2, D3, D4.
4. Confirm relay LEDs/clicks.
5. Confirm active-low or active-high behavior.
```

### Stage 3: Temperature Contact Test

```text
1. Keep espresso board disconnected.
2. Wire resistors to relay contacts.
3. Measure contact-side resistance.
4. Confirm cold/hot/missing values.
5. Only then connect to board pins 18 and 15.
```

### Stage 4: Level Contact Test

```text
1. Keep espresso board disconnected.
2. Wire CH3 contact pair.
3. Measure continuity.
4. Confirm low = open and full = continuity.
5. Only then connect to board pins 13 and 14.
```

### Stage 5: PC817 Flow Test

```text
1. Keep PC817 output side disconnected from board.
2. Generate Group 1 and Group 2 pulses.
3. Confirm output behavior with safe test equipment.
4. Only then connect to board flowmeter pins.
```

### Stage 6: AC Detector Test

```text
1. Confirm AC detector module is rated for 220/230 VAC.
2. Keep Arduino on low-voltage detector output side only.
3. Connect one detector channel at a time.
4. Start with one output, such as EV1.
5. Confirm detector logic and firmware normalization.
6. Repeat for EV2, EVL, EVHW, and PM.
```

### Stage 7: Full Dashboard Loop

```text
1. Dashboard selects sensor states.
2. Arduino applies relay/opto states.
3. Board responds by commanding outputs.
4. AC detectors report outputs to Arduino.
5. Arduino sends telemetry to Raspberry Pi.
6. Dashboard logs expected vs actual behavior.
```

## Current Channel Count

For the canonical connection map (document 20):

| Block | Channels Used Now |
|---|---:|
| Relay outputs | 14 on one 16-channel board; IN15-IN16 spare |
| PC817 pulse outputs | 2 |
| AC detector inputs | 5 connected; CH6-CH8 unused |
| Arduino digital outputs | 16: D2-D6 and D30-D40 |
| Arduino digital inputs | 5: D22-D26; D27 unwired |

The 11 button channels are included in the selected wiring:

```text
Group 1 buttons: 5 relay channels
Group 2 buttons: 5 relay channels
Hot Water button: 1 relay channel
Total button channels: 11 (IN4-IN14)
```

All 14 relay assignments are documented, but the firmware still restricts bench button commands with `G1_BUTTON1_ONLY = true`. Wiring documentation does not enable the other commands or establish completed bench tests.

## Do Not Connect In This Version

Do not connect:

```text
Arduino Mega GPIO directly to board pins
Raspberry Pi GPIO directly to board pins
Arduino/Raspberry Pi ground to board high-voltage or unknown ground
Real pump motor load
Real solenoid valve loads
Real heater load
Real boiler/water path
```

## Final Pre-Wiring Checklist

Before connecting to the `04900714` board:

| Check | Done? |
|---|---|
| All board pins are labeled on physical wires. | |
| Relay active-low/active-high behavior is known. | |
| PC817 active-low/active-high behavior is known. | |
| AC detector module is confirmed rated for 220/230 VAC. | |
| AC detector output logic is known and normalized in firmware. | |
| Temperature resistor relay output measures correctly. | |
| Level relay contact measures correctly. | |
| PC817 flow pulse output has been tested without the board. | |
| Raspberry Pi and Arduino serial messages work. | |
| Emergency disconnect is reachable. | |
| High-voltage and low-voltage wiring are physically separated. | |
| No loose jumper wires are used on high-voltage paths. | |
| Photos of wiring are saved before power-up. | |

## Data Still Needed From The Physical Modules

The docs define the project wiring, but the exact bought module details still need confirmation:

| Needed Data | Where To Get It |
|---|---|
| Relay module model and active-low/active-high behavior | Module label, seller page, or bench test |
| PC817 module terminal labels and active logic | Module label, seller page, or bench test |
| AC detector module model, input rating, output logic | Module label, seller page, or bench test |
| Raspberry Pi power supply rating | Power supply label |
| Whether AC detector has enough channels | Count module channels |
| Whether relay module has enough channels for future buttons | Count module channels |

After those are confirmed, update this blueprint with the exact module names and terminal labels.
