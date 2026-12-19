# Arduino Connection Guide

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

> See the [current wiring map](20_current_wiring_map.md) for the LCA710 interface and the [Group 1 bench result](10_test_scenarios_and_fault_injection.md#group-1-bench-result) for the latest run.

This file describes how the Arduino Mega should connect to the `04900714` board through safe interface circuits.

Do not connect Arduino pins directly to espresso-machine board sensor pins or 230 VAC outputs. The Arduino should control or read interface circuits only.

## Temperature Sensor

### Goal

Simulate the boiler temperature sensor connected between:

```text
Pin 18 = blue temperature sensor wire / about 5.09 V line
Pin 15 = brown temperature sensor wire / temperature signal path
```

The real sensor behaves like an NTC temperature probe:

```text
Cool/room sensor resistance: about 181-196 kOhms
After hand warming: about 163.5 kOhms
Warmer temperature = lower resistance
```

For the first prototype, use only three website-controlled states:

```text
Cold
Hot
Missing
```

### Components Needed

| Component | Quantity | Purpose |
|---|---:|---|
| Arduino Mega | 1 | Controls the relay module from the website/controller |
| 16-channel 5 V relay module | 1; CH1-CH2 used for temperature | Selects which resistor is connected between pin 18 and pin 15 |
| Precision resistor, `150 kOhm`, 1 percent preferred | 1 | Cold sensor value |
| Precision resistor, `5 kOhm`, 1 percent preferred | 1 | Hot sensor value |
| Jumper wires / terminal wires | As needed | Wiring between relay contacts and board sensor pins |
| External 5 V supply | 1, selected 5 V / 2 A; capacity to verify | Powers relay coils without overloading Arduino |

The selected hardware is one 16-channel 5 V relay board: IN1-IN2 are temperature, IN3 is level and IN4-IN14 are buttons. IN15-IN16 are spare.

### Temperature States

| Website State | Relay 1 (hot) | Relay 2 (cold) | Board Sees |
|---|---|---|---|
| Cold | OFF | ON | Cold resistor connected, about `150 kOhm` |
| Hot | ON | OFF | Hot resistor connected, about `5 kOhm` |
| Missing | OFF | OFF | Open circuit, no temperature sensor |

Only one temperature relay should be ON at a time.

### Relay Contact Wiring

Use the relay contact side, not the Arduino control pins, for the board sensor circuit.

Each relay channel usually has:

```text
COM = common
NO  = normally open
NC  = normally closed
```

Use only `COM` and `NO`.

Wire it like this:

```text
Board pin 18 ---- COM Relay 2
NO Relay 2 ------ 150 kOhm resistor ------ Board pin 15

Board pin 18 ---- COM Relay 1
NO Relay 1 ------ 5 kOhm resistor ------ Board pin 15
```

Equivalent layout:

```text
Pin 18 connects to COM1 and COM2.

NO2 -> 150 kOhm resistor -> Pin 15
NO1 -> 5 kOhm resistor -> Pin 15
```

When Relay 2 closes, the board sees the cold resistor.

When Relay 1 closes, the board sees the hot resistor.

When both relays are open, the board sees a missing/disconnected sensor.

### Arduino Control Wiring

The relay module control header usually has:

```text
VCC
GND
IN1
IN2
IN3
...
```

Example Arduino wiring:

```text
Relay screw terminal VCC -> external supply +5 V
Relay screw terminal GND -> external supply negative / 0 V
Relay header GND -> Arduino GND
Relay header 5V -> disconnected
Relay module IN1 -> Arduino D3 (hot)
Relay module IN2 -> Arduino D2 (cold)
```

Many relay modules are active-low:

```text
Arduino LOW  = relay ON
Arduino HIGH = relay OFF
```

Test the relay module alone before connecting it to the espresso board.

### Website Control Logic

The website sends one of three commands:

```text
temperature = cold
temperature = hot
temperature = missing
```

Arduino behavior:

```text
Cold:
Relay 2 ON
Relay 1 OFF

Hot:
Relay 2 OFF
Relay 1 ON

Missing:
Relay 2 OFF
Relay 1 OFF
```

### Arduino Pseudocode

```cpp
const int TEMP_COLD_RELAY = 2;
const int TEMP_HOT_RELAY = 3;

// Change this if the relay module is active-high.
const bool RELAY_ON = LOW;
const bool RELAY_OFF = HIGH;

void setup() {
  pinMode(TEMP_COLD_RELAY, OUTPUT);
  pinMode(TEMP_HOT_RELAY, OUTPUT);
  setTemperatureMissing();
}

void setTemperatureCold() {
  digitalWrite(TEMP_HOT_RELAY, RELAY_OFF);
  digitalWrite(TEMP_COLD_RELAY, RELAY_ON);
}

void setTemperatureHot() {
  digitalWrite(TEMP_COLD_RELAY, RELAY_OFF);
  digitalWrite(TEMP_HOT_RELAY, RELAY_ON);
}

void setTemperatureMissing() {
  digitalWrite(TEMP_COLD_RELAY, RELAY_OFF);
  digitalWrite(TEMP_HOT_RELAY, RELAY_OFF);
}
```

### First Test Procedure

Do this before connecting to the espresso board:

```text
1. Connect Arduino to relay module only.
2. Send Cold / Hot / Missing commands.
3. Confirm relay clicks and LEDs match the selected state.
4. With power OFF, measure resistance between the future pin 18 and pin 15 wires:
   Cold = about 150 kOhm
   Hot = about 5 kOhm
   Missing = open circuit / OL
5. Only after this works, connect the relay contact side to board pins 18 and 15.
```

### Safety Notes

```text
Do not connect board pin 18 to an Arduino input/output pin.
Do not connect board pin 15 to an Arduino input/output pin.
Do not connect Arduino ground to board sensor ground unless the interface design requires and verifies it.
Do not let both temperature relays turn ON together.
Do not use a potentiometer alone without a fixed safety limit, because it can accidentally reach near 0 ohms.
```

For the first HIL demo, this temperature emulator is enough to show:

```text
Cold -> board should continue heating
Hot -> board should stop heating or become satisfied
Missing -> board should show temperature/probe fault
```

## Water Level Sensor

### Goal

Simulate the boiler water level input `LP`.

Measured board behavior:

```text
LP pin 13 not grounded / invalid:
Board starts refill.
EVL pin 6 = about 234 VAC.
PM pin 5 = about 234 VAC.
After about 01:32.17, display shows REFILL ERROR.

LP pin 13 connected to GND pin 14:
LP to GND becomes near 0 V.
REFILL ERROR does not appear.
Display can stay in Heating state.
```

So the first HIL emulator only needs two level states:

```text
Level low / missing = LP open
Level full / OK = LP connected to GND
```

### Components Needed

| Component | Quantity | Purpose |
|---|---:|---|
| Arduino Mega | 1 | Controls the level relay from the website/controller |
| Same 16-channel 5 V relay module | CH3 | Opens/closes the `LP` to `GND` contact |
| Jumper wires / terminal wires | As needed | Wiring between relay contact and board pins |

Use CH3 of the same 16-channel relay board for `LP`; CH1-CH2 remain the temperature channels.

Example channel assignment:

```text
Relay 2 = temperature cold resistor
Relay 1 = temperature hot resistor
Relay 3 = LP level full contact
```

### Level States

| Website State | LP Relay | Board Sees |
|---|---|---|
| Low / missing | OFF | `LP` open, level not satisfied |
| Full / OK | ON | `LP` connected to `GND`, level satisfied |

### Relay Contact Wiring

Each relay channel usually has:

```text
COM = common
NO  = normally open
NC  = normally closed
```

Use only `COM` and `NO`.

Wire the level relay like this:

```text
Board pin 13 LP ---- COM Relay 3
Board pin 14 GND --- NO Relay 3
```

Behavior:

```text
Relay 3 OFF = COM and NO disconnected = LP open = level low/missing
Relay 3 ON = COM and NO connected = LP grounded = level full/OK
```

Do not connect `LP` directly to an Arduino pin.

### Arduino Control Wiring

If Relay 3 is used for level:

```text
Relay module IN3 -> Arduino D4
Relay screw terminal VCC -> external supply +5 V
Relay screw terminal GND -> external supply negative / 0 V
Relay header GND -> Arduino GND
Relay header 5V -> disconnected
```

The relay module may be active-low:

```text
Arduino LOW = relay ON
Arduino HIGH = relay OFF
```

### Website Control Logic

The website sends one of two level commands:

```text
level = low
level = full
```

Arduino behavior:

```text
Level low / missing:
Relay 3 OFF

Level full / OK:
Relay 3 ON
```

### Arduino Pseudocode

```cpp
const int LEVEL_FULL_RELAY = 4;

// Change this if the relay module is active-high.
const bool RELAY_ON = LOW;
const bool RELAY_OFF = HIGH;

void setup() {
  pinMode(LEVEL_FULL_RELAY, OUTPUT);
  setLevelLow();
}

void setLevelLow() {
  digitalWrite(LEVEL_FULL_RELAY, RELAY_OFF);
}

void setLevelFull() {
  digitalWrite(LEVEL_FULL_RELAY, RELAY_ON);
}
```

If this code is combined with the temperature code, define `RELAY_ON` and `RELAY_OFF` only once.

### First Test Procedure

Test the relay module before connecting it to the espresso board:

```text
1. Connect Arduino to the relay module only.
2. Select level low from the website.
3. Confirm Relay 3 is OFF.
4. Select level full from the website.
5. Confirm Relay 3 turns ON.
6. With the espresso board powered OFF, use continuity mode only on the relay contact side:
   Level low = pin 13 wire and pin 14 wire should be open.
   Level full = pin 13 wire and pin 14 wire should be connected through relay contact.
7. Only after this works, connect relay COM/NO to board pin 13 and pin 14.
```

### Expected Board Behavior

```text
Website level = low:
Board should start refill.
EVL and PM should turn ON.
If level stays low too long, REFILL ERROR appears after about 01:32.17.

Website level = full:
Board should see level satisfied.
REFILL ERROR should not appear.
Board can continue to Heating state.
```

### Safety Notes

```text
Do not connect board pin 13 LP to Arduino directly.
Do not connect board pin 14 GND to Arduino ground directly.
Use relay contacts as an isolated switch.
Keep the default startup state as level low or missing unless the website selects full.
Before final hardware, consider measuring or limiting LP current.
```

## Flowmeter / Waterflow Sensors

### Goal

Simulate the Group 1 and Group 2 flowmeter pulses.

Measured board behavior:

```text
Pin 27 is the shared flowmeter supply/power line.

Group 1 real-machine pulse pair:
Pin 27 to pin 26 changes while Group 1 is running.

Group 2 real-machine pulse pair:
Pin 27 to pin 23 changes while Group 2 is running.

Earlier idle checks showed about 10.5-11.43 VDC on the flowmeter/doser area,
depending on which reference pair was measured.
```

The board expects pulse signals while a group is running. If the group output and pump are active but no pulses arrive, the board can show:

```text
DOSER ERR. GR.1
DOSER ERR. GR.2
```

For the first HIL emulator, use these website-controlled states:

```text
No flow / missing = no pulses
Normal flow = regular pulses
Slow flow = slower pulses, optional
```

### Current flow interface

The Group 1 bench uses an LCA710 solid-state relay. The [flow interface map](20_current_wiring_map.md#flowmeter-interface) gives the signal and reference for each side. The original PC817 drawings predate this change.

| Group | Mega output relative to Mega GND | Aurelia Inputs pair | Brew condition |
|---|---|---|---|
| 1 | D5 | 26 DOS1 and 25 GND1 | PM and EV1 active |
| 2 | D6 | 23 DOS2 and 22 GND2 | PM and EV2 active |

The dashboard sends `set_flow1` or `set_flow2` with `good` when the pump and group valve are active. The Mega alternates 27 ms HIGH and 27 ms LOW, about 18.5 Hz. The dashboard renews active flow with `flow_keepalive` about once per second. Pulses stop on `no_flow`, loss of the active water path or three seconds without renewal. The separate `meter_test` command toggles every two seconds for 12 seconds without requiring the pump or valve.

The operator reports that Group 1 Single completed in about five seconds with no display error. Group 2 confirmation is pending. See the [Group 1 bench result](10_test_scenarios_and_fault_injection.md#group-1-bench-result).

<details>
<summary>Historical PC817 design and test sketch, superseded for Group 1</summary>

### Components Needed

| Component | Quantity | Purpose |
|---|---:|---|
| Arduino Mega | 1 | Generates flowmeter pulse timing from the website/controller |
| PC817 optocoupler module, 4 channel | 1 | Isolates Arduino from board `DOS` inputs |
| Jumper wires / terminal wires | As needed | Wiring between optocoupler output and board pins |
| External 5 V supply | Optional | Useful if powering multiple modules |

Use a PC817 optocoupler module for flowmeters instead of a relay module. Relays are mechanical and are not ideal for repeated fast pulses.

### Board Pins

```text
Shared flowmeter supply:
+12 / flowmeter power = pin 27

Group 1 flowmeter:
DOS1 / Group 1 pulse line = pin 26
GND1 = pin 25
Measured pulse pair = pin 27 to pin 26

Group 2 flowmeter:
DOS2 / Group 2 pulse line = pin 23
GND2 = pin 22
Measured pulse pair = pin 27 to pin 23
```

Numbering follows the right-side 13-27 sensor connector drawing. The readings above describe the original machine measurements. Current emulator wiring uses DOS1/GND1 (26/25) and DOS2/GND2 (23/22), as specified in document 20; it does not connect to pin 27.

### How The Optocoupler Works

The Arduino side turns on a small LED inside the PC817. The espresso board side sees an isolated transistor close briefly.

```text
Arduino pulse ON  -> PC817 output closes -> DOS connected to GND
Arduino pulse OFF -> PC817 output opens  -> DOS returns idle-high
```

So the Arduino does not send voltage into the board. It only makes an isolated switch pulse.

### Optocoupler Output Wiring

Use the selected pulse-to-ground wiring:

```text
PC817 OUT1 -> board pin 26 DOS1
PC817 output G beside OUT1 -> board pin 25 GND1
PC817 OUT2 -> board pin 23 DOS2
PC817 output G beside OUT2 -> board pin 22 GND2
Board pin 27 (+12 V) -> not connected to PC817
```

This replaces the earlier supply-to-signal proposal. Verify that OUT/G expose isolated collector/emitter outputs with the selected jumpers and that the board accepts pulses to its own ground before powering this connection. Do not connect Arduino GND to either output G or to any machine-board pin.

### Arduino Control Wiring

The pictured PC817 module has individual IN/G input pairs, with no separate input VCC connection:

```text
Arduino digital D5 -> PC817 IN1 (Group 1)
Arduino digital D6 -> PC817 IN2 (Group 2)
Arduino GND -> input G beside IN1 and input G beside IN2
PC817 channels 3 and 4 -> unused
```

The module's existing circuitry limits its LED input current. Do not add an external +5 V connection to an output terminal. Firmware currently uses HIGH = ON; verify actual LED drive and pulse operation on the purchased module before connecting the machine side.

### Website Control Logic

The website can send commands like:

```text
flow_g1 = missing
flow_g1 = normal
flow_g1 = slow

flow_g2 = missing
flow_g2 = normal
flow_g2 = slow
```

Arduino behavior:

```text
Missing / no flow:
No pulses are generated.

Normal flow:
Generate regular pulses on the selected DOS channel while the group is active.

Slow flow:
Generate pulses at a lower rate to simulate weak waterflow.
```

### Arduino Pseudocode

```cpp
const int FLOW_G1_OPTO = 5;
const int FLOW_G2_OPTO = 6;

// Change these after testing the PC817 module.
const bool OPTO_ON = HIGH;
const bool OPTO_OFF = LOW;

void setup() {
  pinMode(FLOW_G1_OPTO, OUTPUT);
  pinMode(FLOW_G2_OPTO, OUTPUT);
  digitalWrite(FLOW_G1_OPTO, OPTO_OFF);
  digitalWrite(FLOW_G2_OPTO, OPTO_OFF);
}

void sendFlowPulse(int pin) {
  digitalWrite(pin, OPTO_ON);
  delay(10);
  digitalWrite(pin, OPTO_OFF);
}

void simulateNormalFlowG1() {
  sendFlowPulse(FLOW_G1_OPTO);
  delay(90);
}

void simulateNormalFlowG2() {
  sendFlowPulse(FLOW_G2_OPTO);
  delay(90);
}
```

This is only first-test pseudocode. The final project should generate pulses without blocking delays so the website and other sensors can update at the same time.

### First Test Procedure

Test before connecting to the espresso board:

```text
1. Connect Arduino to the PC817 module input side only.
2. Send flow_g1 normal from the website.
3. Confirm Channel 1 LED blinks/pulses.
4. Send flow_g2 normal from the website.
5. Confirm Channel 2 LED blinks/pulses.
6. Confirm missing/no-flow mode keeps the channel OFF.
7. Verify output isolation, collector/emitter topology, jumper settings and board pulse-to-ground acceptance.
8. Then connect the selected isolated outputs:
   Group 1 = OUT1 to pin 26; output G to pin 25.
   Group 2 = OUT2 to pin 23; output G to pin 22.
   Pin 27 remains unused by the emulator.
```

After connecting to the espresso board:

```text
Group 1 pressed + no DOS1 pulses:
Board should eventually show DOSER ERR. GR.1.

Group 1 pressed + DOS1 pulses:
Board should see waterflow pulses.

Group 2 pressed + no DOS2 pulses:
Board should eventually show DOSER ERR. GR.2.

Group 2 pressed + DOS2 pulses:
Board should see waterflow pulses.
```

</details>

### Safety Notes

```text
Do not connect Arduino pins directly to DOS1 or DOS2.
Do not connect Arduino ground directly to GND1, GND2, or pin 27.
Use the isolated output as a switch only.
Start with slow pulse tests before high-frequency testing.
Keep flowmeter simulation separate from 230 VAC output sensing.
```

## Button Panels / 20-Pin Flat Cable

### Goal

Simulate the front-panel buttons that normally connect to the main control board through the 20-pin flat cable chain.

The real machine has multiple front button boards connected by a flat ribbon cable. These include:

```text
Group 1 button board
Group 2 button board
Service/function button board
Additional function buttons, depending on machine configuration
```

These buttons are board inputs. In the final HIL setup, they must be simulated so the website can command actions such as:

```text
Start Group 1
Start Group 2
Hot water
```

The first prototype does not emulate the display, service/programming buttons, extra optional function buttons, or the dead-battery condition. The original display may remain connected as a visual diagnostic output from the real control board.

### Observed Hardware

```text
Button boards use a 20-pin flat cable.
The flat cable passes through multiple button boards and then connects to the main control board.
Each group board has an 8-position DIP switch used as an address/configuration selector.
```

Observed DIP switch settings:

```text
Group 1 DIP:
1 = ON
2 = OFF
3 = OFF
4 = OFF
5 = ON
6 = OFF
7 = OFF
8 = OFF

Group 2 DIP:
1 = OFF
2 = ON
3 = OFF
4 = OFF
5 = OFF
6 = ON
7 = OFF
8 = OFF
```

The DIP switch identifies which board is Group 1, Group 2, or another function board on the same 20-pin cable.

### Verified 20-Pin Button Mapping

This mapping was verified by shorting each common line to the related button line and confirming that the real machine reacted as the selected button.

Pin 1 is the red-stripe side of the flat cable.

```text
Pin 1  = common for asterisk (*) buttons
Pin 2  = common for hash (#) buttons
Pin 3  = common for square buttons
Pin 12 = common for triangle buttons
Pin 13 = common for empty-set / hot-water type buttons

Pin 5  = Group 1 buttons 1-4 line
Pin 7  = Group 1 button 5 line
Pin 16 = Group 2 buttons 1-4 line
Pin 18 = Group 2 button 5 line
Pin 17 = Hot Water line
```

Verified button pairs:

| Function | Button Mark | Relay Contact Pair |
|---|---|---|
| Group 1 button 1 | `*` | Pin 1 to pin 5 |
| Group 1 button 2 | Triangle | Pin 12 to pin 5 |
| Group 1 button 3 | Square | Pin 3 to pin 5 |
| Group 1 button 4 | `#` | Pin 2 to pin 5 |
| Group 1 button 5 | `*` | Pin 1 to pin 7 |
| Group 2 button 1 | `*` | Pin 1 to pin 16 |
| Group 2 button 2 | Triangle | Pin 12 to pin 16 |
| Group 2 button 3 | Square | Pin 3 to pin 16 |
| Group 2 button 4 | `#` | Pin 2 to pin 16 |
| Group 2 button 5 | `*` | Pin 1 to pin 18 |
| Hot Water | Empty set | Pin 13 to pin 17 |

### Recommended HIL Approach

Use relay dry contacts across the verified 20-pin button pairs.

```text
Arduino output -> relay module input
Relay COM/NO contact -> closes the same two 20-pin pins as the selected button
```

Example:

```text
Relay CH4 COM -> 20-pin pin 1
Relay CH4 NO  -> 20-pin pin 5
Arduino D30 -> IN4; CH4 ON = Group 1 button 1 pressed
```

For the current scope, the HIL needs 11 button relay channels:

```text
5 channels = Group 1 buttons
5 channels = Group 2 buttons
1 channel  = Hot Water button
```

Other service/function buttons, programming buttons, and display emulation are optional and are not required for the first HIL scope.

### Measurements Still Optional

These are useful but no longer blocking for the Group 1, Group 2, and Hot Water button emulator:

```text
Button cable supply voltage = ___ VDC
Button cable ground pin(s) = ___
Steam/service button active pins = ___
Other optional button active pins = ___
```

### Safety Notes

```text
Do not connect Arduino GPIO directly to any flat-cable pin.
Do not inject 5 V into the 20-pin cable.
Use relay dry contacts only for the verified button pairs.
Keep the original button boards available as the known-good reference.
Photograph DIP switch settings before changing anything.
```

## Final Connection Summary

This is the first-prototype wiring map. Use it as the main checklist before connecting the Arduino/HIL interface.

### Canonical Single-Board Relay Assignments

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

### Relay Dry-Contact Outputs

These relay contacts simulate board inputs. The Arduino controls the relay coil side only. The relay contact side connects to the espresso board pins.

| HIL Function | Interface | Board Connection |
|---|---|---|
| Temperature cold | Relay dry contact + `150 kOhm` resistor | Pin 18 to pin 15 through `150 kOhm` |
| Temperature hot | Relay dry contact + `5 kOhm` resistor | Pin 18 to pin 15 through hot resistor |
| Temperature missing | Both temperature relays OFF | Pin 18 to pin 15 open |
| Water level full | Relay dry contact | `LP` pin 13 to `GND` pin 14 |
| Water level low/missing | Level relay OFF | `LP` pin 13 open |
| Group 1 button 1 | Relay dry contact | 20-pin pin 1 to pin 5 |
| Group 1 button 2 | Relay dry contact | 20-pin pin 12 to pin 5 |
| Group 1 button 3 | Relay dry contact | 20-pin pin 3 to pin 5 |
| Group 1 button 4 | Relay dry contact | 20-pin pin 2 to pin 5 |
| Group 1 button 5 | Relay dry contact | 20-pin pin 1 to pin 7 |
| Group 2 button 1 | Relay dry contact | 20-pin pin 1 to pin 16 |
| Group 2 button 2 | Relay dry contact | 20-pin pin 12 to pin 16 |
| Group 2 button 3 | Relay dry contact | 20-pin pin 3 to pin 16 |
| Group 2 button 4 | Relay dry contact | 20-pin pin 2 to pin 16 |
| Group 2 button 5 | Relay dry contact | 20-pin pin 1 to pin 18 |
| Hot Water button | Relay dry contact | 20-pin pin 13 to pin 17 |

Relay channel count:

```text
Buttons: 11 channels
Water level: 1 channel
Temperature: 2 channels
Total used: 14 relay channels
```

### Flowmeter pulse outputs

The Group 1 LCA710 switches the signal to its own board reference.

| HIL Function | Interface | Board Connection |
|---|---|---|
| Group 1 flowmeter pulses | D5 / LCA710 | Inputs pin 26 DOS1 / pin 25 GND1 |
| Group 2 flowmeter pulses | D6 / interface pending confirmation | Inputs pin 23 DOS2 / pin 22 GND2 |

Known flowmeter references:

```text
Pin 27 = shared flowmeter supply/power line
Pin 26 = Group 1 pulse line
Pin 23 = Group 2 pulse line
Pin 25 = GND1
Pin 22 = GND2
```

### AC Output Detection Inputs

These are board outputs that the Arduino reads through a rated 220/230 VAC optocoupler input module. Do not connect these directly to Arduino.

| Board Output | Board Pin / Point | AC Detector Input |
|---|---|---|
| Group 1 valve `EV1` | Pin 1 to Neutral | `L5` (output `SO5` -> D22) |
| Group 2 valve `EV2` | Pin 2 to Neutral | `L4` (output `SO4` -> D23) |
| Pump `PM` | Pin 5 to Neutral | `L3` (output `SO3` -> D26) |
| Refill valve `EVL` | Pin 6 to Neutral | `L2` (output `SO2` -> D24) |
| Hot-water valve `EVHW` | Pin 7 to Neutral | `L1` (output `SO1` -> D25) |
| Heating demand | Pressure-switch two terminals | Optional `L6/N6` (output `SO6` -> D27) |

`N1` to `N5` are joined to the machine's main Neutral. Full as-built wiring: [18_full_hil_connection_blueprint.md](18_full_hil_connection_blueprint.md).

Measured logic:

```text
Real machine OFF output = about 0-1 VAC
Real machine ON output = about 230-237 VAC

Pressure switch heating demand active = 228-237 VAC across terminals
Pressure OK / machine ready = 0 VAC across terminals
```

Most AC detector modules output inverted logic:

```text
AC present = Arduino input LOW
AC absent  = Arduino input HIGH
```

Confirm the module behavior before final code.

### Arduino-Side Power

Use the selected external supply for the relay and detector. D5 and D6 drive the logic side of the flow interfaces.

| Connection | Destination |
|---|---|
| External +5 V | Relay board's separate VCC screw terminal |
| External negative / 0 V | Relay board's separate GND screw terminal |
| Relay header GND | Arduino GND |
| Relay header 5V | Disconnected |
| External +5 V | Detector right VCC |
| External negative / 0 V | Detector right GND |
| Detector left GND | Arduino GND |
| Arduino GND | Flow driver logic references |
| Arduino USB | USB host / Raspberry Pi for power and serial |

Keep relay contacts, isolated flow outputs and detector high-voltage terminals isolated from Arduino power. The external +5 V rail is not connected to the USB-powered Arduino 5V pin.

Selected supply: **5 V, 2 A**. Confirm the maximum simultaneous relay-board and detector current stays within its rating; this documentation change does not establish the load budget.
