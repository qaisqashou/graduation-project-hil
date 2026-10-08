# Arduino Connection Guide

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
| 5 V relay module | 1 module with at least 2 channels | Selects which resistor is connected between pin 18 and pin 15 |
| Precision resistor, `200 kOhm`, 1 percent preferred | 1 | Cold sensor value |
| Precision resistor, `120 kOhm` or `150 kOhm`, 1 percent preferred | 1 | Hot sensor value |
| Jumper wires / terminal wires | As needed | Wiring between relay contacts and board sensor pins |
| External 5 V supply, if relay board current is high | Optional but recommended | Powers relay coils without overloading Arduino |

An 8-channel relay module is acceptable even though only two channels are needed for temperature. The extra channels can later be used for `LP` level emulation or other simulated contacts.

### Temperature States

| Website State | Relay 1 | Relay 2 | Board Sees |
|---|---|---|---|
| Cold | ON | OFF | Cold resistor connected, about `200 kOhm` |
| Hot | OFF | ON | Hot resistor connected, about `120-150 kOhm` |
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
Board pin 18 ---- COM Relay 1
NO Relay 1 ------ 200 kOhm resistor ------ Board pin 15

Board pin 18 ---- COM Relay 2
NO Relay 2 ------ 120 kOhm or 150 kOhm resistor ------ Board pin 15
```

Equivalent layout:

```text
Pin 18 connects to COM1 and COM2.

NO1 -> 200 kOhm resistor -> Pin 15
NO2 -> 120/150 kOhm resistor -> Pin 15
```

When Relay 1 closes, the board sees the cold resistor.  
When Relay 2 closes, the board sees the hot resistor.  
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
Relay module VCC -> Arduino 5V
Relay module GND -> Arduino GND
Relay module IN1 -> Arduino D2
Relay module IN2 -> Arduino D3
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
Relay 1 ON
Relay 2 OFF

Hot:
Relay 1 OFF
Relay 2 ON

Missing:
Relay 1 OFF
Relay 2 OFF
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
   Cold = about 200 kOhm
   Hot = about 120-150 kOhm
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
| 5 V relay module | 1 channel | Opens/closes the `LP` to `GND` contact |
| Jumper wires / terminal wires | As needed | Wiring between relay contact and board pins |

If using the same 8-channel relay module as the temperature emulator, use one extra relay channel for `LP`.

Example channel assignment:

```text
Relay 1 = temperature cold resistor
Relay 2 = temperature hot resistor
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
Relay module VCC -> Arduino 5V
Relay module GND -> Arduino GND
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

The exact numbering follows the right-side 13-27 connector drawing, but the final HIL wiring should follow the measured real-machine pulse pairs above.

### How The Optocoupler Works

The Arduino side turns on a small LED inside the PC817. The espresso board side sees an isolated transistor close briefly.

```text
Arduino pulse ON  -> PC817 output closes -> DOS connected to GND
Arduino pulse OFF -> PC817 output opens  -> DOS returns idle-high
```

So the Arduino does not send voltage into the board. It only makes an isolated switch pulse.

### Optocoupler Output Wiring

Use one PC817 channel for `DOS1` and one channel for `DOS2`.

```text
PC817 Channel 1 output:
Output terminal 1 -> Board pin 27 shared flowmeter supply
Output terminal 2 -> Board DOS1 pin 26

PC817 Channel 2 output:
Output terminal 1 -> Board pin 27 shared flowmeter supply
Output terminal 2 -> Board DOS2 pin 23
```

If the module labels are different, confirm which two terminals are the isolated transistor output before connecting it to the espresso board.

Do not connect Arduino ground directly to `GND1`, `GND2`, pin 27, or any board pin.

### Arduino Control Wiring

The PC817 module input side usually has pins like:

```text
VCC
GND
IN1
IN2
IN3
IN4
```

Example Arduino wiring:

```text
PC817 VCC -> Arduino 5V
PC817 GND -> Arduino GND
PC817 IN1 -> Arduino D5 for Group 1 pulses
PC817 IN2 -> Arduino D6 for Group 2 pulses
```

Some PC817 modules are active-low and some are active-high. Test the module alone first with a multimeter continuity/diode-style check or an LED test before connecting to the espresso board.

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
7. Only after this works, connect the isolated output side to the measured pulse pairs:
   Group 1 = pin 27 to pin 26.
   Group 2 = pin 27 to pin 23.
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

### Safety Notes

```text
Do not connect Arduino pins directly to DOS1 or DOS2.
Do not connect Arduino ground directly to GND1, GND2, or pin 27.
Use the optocoupler output as an isolated switch only.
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
Relay CH1 COM -> 20-pin pin 1
Relay CH1 NO  -> 20-pin pin 5
Arduino turns CH1 ON = Group 1 button 1 pressed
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

### Relay Dry-Contact Outputs

These relay contacts simulate board inputs. The Arduino controls the relay coil side only. The relay contact side connects to the espresso board pins.

| HIL Function | Interface | Board Connection |
|---|---|---|
| Temperature cold | Relay dry contact + `200 kOhm` resistor | Pin 18 to pin 15 through `200 kOhm` |
| Temperature hot | Relay dry contact + `120 kOhm` or `150 kOhm` resistor | Pin 18 to pin 15 through hot resistor |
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

### PC817 Flowmeter Pulse Outputs

These channels simulate the two flowmeters. Use PC817 optocoupler channels, not mechanical relays.

| HIL Function | Interface | Board Connection |
|---|---|---|
| Group 1 flowmeter pulses | PC817 channel 1 output | Pin 27 to pin 26 |
| Group 2 flowmeter pulses | PC817 channel 2 output | Pin 27 to pin 23 |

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

Use one external 5 V supply for the Arduino-side modules.

```text
External 5 V + -> relay module VCC/JD-VCC and PC817 VCC
External 5 V - -> relay module GND and PC817 GND
Arduino GND    -> external 5 V supply GND
Arduino pins   -> relay IN pins and PC817 IN pins
```

The relay contact side, PC817 output side, and AC detector high-voltage side remain separate from Arduino power.

Recommended supply:

```text
5 V, minimum 2 A
Better: 5 V, 3 A
```
