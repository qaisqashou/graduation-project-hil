# Machine Operation Scenarios

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

> Current wiring authority: [20_current_wiring_map.md](20_current_wiring_map.md), adopted 2026-10-11. Its single 16-channel relay numbering, external supply and PC817 signal-to-ground wiring supersede earlier proposals. Historical machine measurements remain evidence, not emulator connection instructions.

This file describes what should happen from the moment the Aurelia board starts until each main function runs. It combines measured board behavior, expected machine behavior, and HIL emulator behavior.

Use this as the scenario source for the simulation, logs, and AI troubleshooting demo.

## Normal Machine Operation Summary

When the machine is turned on, the motor/pump and the boiler water-filling solenoid valve are activated if the boiler water level is not satisfied. They remain ON until the water level sensor detects that the correct water level has been reached.

Once the correct water level is detected, the machine turns OFF the motor/pump and the filling solenoid valve. The machine then starts heating. It continues heating until the required temperature is reached, which is detected by the temperature sensor.

Once the machine is ready, the main functions are available.

### First Group

When the first group is activated:

```text
Group 1 solenoid valve opens.
Motor/pump turns ON.
Group 1 water flowmeter starts counting the water passing through the group.
```

### Second Group

When the second group is activated:

```text
Group 2 solenoid valve opens.
Motor/pump turns ON.
Group 2 water flowmeter starts counting the water passing through the group.
```

### Hot Water

When the hot-water function is activated:

```text
Hot-water solenoid valve opens.
Motor/pump turns ON to supply hot water.
```

### Steam

When the steam function is used, the steam valve opens mechanically. If the boiler pressure drops below the required level, the pressure switch/heating control activates the heating system. The machine continues heating until the correct boiler pressure or temperature condition is restored.

## Machine Operating Sequence Diagram

```plantuml
@startuml
title Machine Operating Sequence

start
:Power ON;
:Check boiler water level;

if (Water level OK?) then (yes)
  :Start heating;
else (no)
  :Turn ON pump;
  :Turn ON refill valve;

  while (Water level not OK?)
    :Continue filling;
  endwhile

  :Turn OFF pump;
  :Turn OFF refill valve;
  :Start heating;
endif

while (Temperature not reached?)
  :Continue heating;
endwhile

:Machine ready;
:Selected function?;

fork
  :Group 1;
  :Open Group 1 solenoid valve;
  :Turn ON pump;
  :Read Group 1 flowmeter pulses;
  :Continue Group 1 brewing until dose complete;
  :Count Group 1 waterflow;
  :Close Group 1 solenoid valve;
  :Turn OFF pump;
  :Return to ready;

fork again
  :Group 2;
  :Open Group 2 solenoid valve;
  :Turn ON pump;
  :Read Group 2 flowmeter pulses;
  :Continue Group 2 brewing until dose complete;
  :Count Group 2 waterflow;
  :Close Group 2 solenoid valve;
  :Turn OFF pump;
  :Return to ready;

fork again
  :Hot Water;
  :Open hot-water solenoid valve;
  :Turn ON pump;
  :Dispense hot water while button active;
  :Close hot-water solenoid valve;
  :Turn OFF pump;
  :Return to ready;

fork again
  :Steam;
  :Open steam valve;
  :Dispense steam while valve active;
  :If pressure/temperature is low, activate heating;
  :If target reached, keep heating OFF;
  :Close steam valve;
  :Return to ready;

fork again
  :None;
  :Stay ready;
end fork

stop
@enduml
```

## Signal Reference

| Signal | Board Pin / Area | Meaning | Measured / Known Behavior |
|---|---|---|---|
| `PWR1/PWR2` | Power input | Board mains supply | 234.4 VAC measured |
| `EV1` | Pin 1 | Group 1 brew valve output | Active around 233-234 VAC |
| `EV2` | Pin 2 | Group 2 brew valve output | Active around 233-235 VAC |
| `PM` | Pin 5 | Pump output | Active/live around 233-234 VAC |
| `EVL` | Pin 6 | Boiler refill valve output | Active around 234 VAC during refill attempt |
| `LP` | Pin 13 to pin 14 `GND` | Boiler level input | Open/invalid around 1.949 VAC; grounded/valid near 0 VAC |
| `DOS1` | Pin 26 | Group 1 flow pulse line | Real machine pulses measured between pin 27 and pin 26 |
| `DOS2` | Pin 23 | Group 2 flow pulse line | Real machine pulses measured between pin 27 and pin 23 |
| `+12` | Pin 27 | Shared flowmeter/doser supply | Shared power line for both group flowmeters |
| `TP` | Pin 15 / pin 18 pair | Temperature sensor pair | Pin 18 to pin 15 = 4.416 VDC while heating |
| Heater / pressure switch | Pressure switch terminals | Heating demand indicator | Across switch: 228-237 VAC while heating, 0 VAC when ready |

### 20-Pin Button Reference

The Group 1, Group 2, and Hot Water button pairs were verified by shorting the common pin to the related button line and confirming that the machine reacted as the selected button.

```text
Pin 1  = red-stripe side / common for asterisk (*) buttons
Pin 2  = common for hash (#) buttons
Pin 3  = common for square buttons
Pin 12 = common for triangle buttons
Pin 13 = common for empty-set / hot-water type buttons

G1.1 (*)        = pin 1  to pin 5
G1.2 triangle   = pin 12 to pin 5
G1.3 square     = pin 3  to pin 5
G1.4 (#)        = pin 2  to pin 5
G1.5 (*)        = pin 1  to pin 7

G2.1 (*)        = pin 1  to pin 16
G2.2 triangle   = pin 12 to pin 16
G2.3 square     = pin 3  to pin 16
G2.4 (#)        = pin 2  to pin 16
G2.5 (*)        = pin 1  to pin 18

Hot Water       = pin 13 to pin 17
```

## Full Machine Measurements

These values were measured with the board installed in a complete working machine.

### Ready Baseline

```text
Display state: MACHINE READY
Nothing pressed.

EV1 pin 1 to Neutral = 0.065 VAC
EV2 pin 2 to Neutral = 0.066 VAC
EVL pin 6 to Neutral = 0.060 VAC
EVHW pin 7 to Neutral = 0.040 VAC
PM pin 5 to Neutral = 0.290 VAC
Pressure switch across terminals = 0 VAC
```

Interpretation:

```text
Ready and idle = pump and valve outputs are OFF.
For real-machine measurements, about 0-1 VAC means OFF.
About 230-237 VAC means ON.
```

### Heating State

```text
Display state: Heating

Pressure switch across terminals = 228-237 VAC
Contactor coil A1-A2 = 228.7 VAC
PM pin 5 to Neutral = 0.310 VAC
EVL pin 6 to Neutral = 0.061 VAC
EV1 pin 1 to Neutral = 0.063 VAC
EV2 pin 2 to Neutral = 0.066 VAC
```

Interpretation:

```text
Heating state = pressure-switch heating demand active.
Pump and valve outputs are OFF during normal heating.
Contactor coil A1-A2 stays energized around 228-237 VAC even when machine is ready, so A1-A2 alone is not the final heater ON/OFF signal.
```

### Group 1 Running

```text
Display message: counting 1, 2, 3

EV1 pin 1 to Neutral = 236 VAC
PM pin 5 to Neutral = 236.1 VAC
Flowmeter pulse pair pin 27 to pin 26 = 5-10 VDC changing/pulsing
```

### Group 2 Running

```text
Display message: counting 1, 2, 3

EV2 pin 2 to Neutral = 235.8 VAC
PM pin 5 to Neutral = 236.1 VAC
Flowmeter pulse pair pin 27 to pin 23 = 5-10 VDC changing/pulsing
```

### Hot Water Running

```text
Display message: MACHINE READY

EVHW pin 7 to Neutral = 237 VAC
PM pin 5 to Neutral = 236.2 VAC
```

### Expected Remaining Behaviors

These values are expected from the confirmed machine behavior, but were not all captured as natural live events.

```text
Real refill while fully connected:
EVL pin 6 to Neutral = about 230-237 VAC
PM pin 5 to Neutral = about 230-237 VAC

Real refill not active:
EVL pin 6 to Neutral = about 0 VAC
PM pin 5 to Neutral = about 0 VAC, unless another function needs the pump

Steam use, pressure still OK:
Pressure switch across terminals = about 0 VAC

Steam use, pressure low / heating demand active:
Pressure switch across terminals = about 228-237 VAC
```

HIL interpretation:

```text
EVL ON + PM ON = boiler refill active.
Pressure switch about 0 VAC = no heating demand / pressure OK.
Pressure switch about 228-237 VAC = heating demand active / pressure low.
```

## Scenario 1: Power On With Level Not Satisfied

### Purpose

Show what happens when the board starts but the boiler level input does not report full/valid.

### Setup

```text
Board powered.
Display connected.
Heat sensor connected or not connected depending on test.
LP not grounded / level feedback not satisfied.
No Arduino Mega or HIL interface connected.
```

### Observed Timeline

| Time / Step | Board Behavior | Measured Evidence |
|---|---|---|
| Power on | Display turns on | Board/display alive |
| Startup | Board checks boiler/level/probe state | Messages included `BOIL. PROBE V.C.` / `BOIL. PROBE N.C.` depending on state |
| Refill attempt | Board commands fill valve and pump | `EVL` pin 6 = 234.4 VAC; `PM` pin 5 = 234.4 VAC |
| Level not restored | Board waits for `LP` to become valid | `LP` pin 13 to `GND` pin 14 = 1.949 VAC, 0.002 VDC |
| Timeout | Board reports refill fault | `REFILL ERROR` after about 01:32.17 |

### HIL Meaning

```text
If LP remains low/open/invalid for about 92 seconds, the HIL log should report LEVEL_STUCK_LOW_001.
Expected AI diagnosis: level probe/emulator not reporting full, EVL path, pump path, wiring, or water supply problem.
```

## Scenario 2: Power On With Level Forced Valid

### Purpose

Show what happens when the board sees a valid boiler level condition.

### Setup

```text
Board powered.
Display connected.
Heat sensor connected.
Water level sensor not connected.
LP pin 13 manually connected to ground to force accepted level state.
```

### Observed Timeline

| Time / Step | Board Behavior | Measured Evidence |
|---|---|---|
| Power on | Display turns on | Display message: `Heating` |
| Startup | Board accepts level state | `LP` pin 13 to `GND` pin 14 = 0.007 VAC, 0.001 VDC |
| After previous timeout window | No refill fault appears | After 2 minutes: `REFILL ERROR = no`, display still `Heating` |
| Heating state | Board enters heating behavior | Heater command/output still needs live confirmation |

### HIL Meaning

```text
LP grounded behaves like accepted/full level for this board setup.
The future HIL emulator can reproduce this with an isolated relay/contact-style output, not with a direct MCU pin.
```

## Scenario 3: Group 1 Brew With Missing Flowmeter Pulses

### Purpose

Show what happens when Group 1 starts but the board does not receive flowmeter/doser pulses.

### Setup

```text
Board in heating state.
LP forced valid.
Temperature sensor connected.
Flowmeter not connected or no pulses arriving.
```

### Observed Timeline

| Time / Step | Board Behavior | Measured Evidence |
|---|---|---|
| Group 1 button pressed | Board opens Group 1 valve | `EV1` pin 1 = 233.7 VAC |
| Brew starts | Board commands pump | `PM` pin 5 = 233.6 VAC |
| Flow feedback missing | `DOS1` remains idle/no-pulse | Earlier idle checks in doser area were about 10.5-11.43 VDC |
| Fault/report | Board reports doser fault | Display: `DOSER ERR. GR.1 HEATING` |

### HIL Meaning

```text
The HIL emulator must generate DOS1 pulses while EV1 and PM are active.
If EV1 and PM are active but DOS1 pulse count stays zero, log G1_NO_FLOW_001.
```

## Scenario 4: Group 1 Brew With Simulated Normal Flow

### Purpose

Target behavior for the first HIL demo after the pulse emulator is built.

### Expected Timeline

| Time / Step | Board Command | HIL Response | Expected Result |
|---|---|---|---|
| Group 1 button pressed | `EV1=ON`, `PM=ON` | Detect both through isolated AC inputs | Virtual Group 1 flow starts |
| Flow active | Board waits for flowmeter pulses | HIL pulses DOS1 pin 26 to GND1 pin 25 through PC817 CH1, after interface verification | Board accepts delivery feedback |
| Dose complete / stop | Board stops `EV1` and/or `PM` | HIL stops pulses | No `DOSER ERR. GR.1` |

### HIL Meaning

```text
This is the first complete proof-of-concept loop:
real board output -> isolated sensing -> simulated flow -> emulated flowmeter pulses -> board accepts behavior.
```

## Scenario 5: Group 2 Brew With Missing Flowmeter Pulses

### Purpose

Show what happens when Group 2 starts but the board does not receive flowmeter/doser pulses.

### Setup

```text
Board in heating state.
LP forced valid.
Temperature sensor connected.
Flowmeter not connected or no pulses arriving.
```

### Observed Timeline

| Time / Step | Board Behavior | Measured Evidence |
|---|---|---|
| Group 2 button pressed | Board opens Group 2 valve | `EV2` pin 2 = 233.3 VAC |
| Brew starts | Board commands pump | `PM` pin 5 = 233.5 VAC |
| Flow feedback missing | `DOS2` remains idle/no-pulse | Earlier idle checks in doser area were about 10.5-11.43 VDC |
| Fault/report | Board reports doser fault | Display: `DOSER ERR. GR.2 HEATING` |

### HIL Meaning

```text
The HIL emulator must generate DOS2 pulses while EV2 and PM are active.
If EV2 and PM are active but DOS2 pulse count stays zero, log G2_NO_FLOW_001.
```

## Scenario 6: Group 2 Brew With Simulated Normal Flow

### Purpose

Target behavior for the second HIL brew loop.

### Expected Timeline

| Time / Step | Board Command | HIL Response | Expected Result |
|---|---|---|---|
| Group 2 button pressed | `EV2=ON`, `PM=ON` | Detect both through isolated AC inputs | Virtual Group 2 flow starts |
| Flow active | Board waits for flowmeter pulses | HIL pulses DOS2 pin 23 to GND2 pin 22 through PC817 CH2, after interface verification | Board accepts delivery feedback |
| Dose complete / stop | Board stops `EV2` and/or `PM` | HIL stops pulses | No `DOSER ERR. GR.2` |

## Scenario 7: Boiler Refill Normal HIL Behavior

### Purpose

Show the future normal refill behavior after `LP` emulation is implemented.

### Expected Timeline

| Time / Step | Board Command | HIL Response | Expected Result |
|---|---|---|---|
| Virtual boiler level low | Board sees `LP` not satisfied | HIL opens/releases LP contact state | Board starts refill |
| Refill active | `EVL=ON`, `PM=ON` | HIL logs fill command and increases virtual level | Fill simulation progresses |
| Virtual level full before timeout | Board waits for level feedback | HIL grounds/closes `LP` through isolated contact | Board stops refill before `REFILL ERROR` |

### Timing Rule

```text
Measured fault timeout is about 01:32.17.
For normal simulation, make LP become valid well before timeout, for example after 10-30 seconds.
```

## Scenario 8: Boiler Refill Fault

### Purpose

Show the level fault for the AI troubleshooting demo.

### Fault Injection

```text
Keep LP open/invalid while EVL and PM are active.
```

### Expected Timeline

| Time / Step | Board Command | HIL Response | Expected Result |
|---|---|---|---|
| Board starts refill | `EVL=ON`, `PM=ON` | HIL logs outputs | Refill attempt begins |
| Fault active | LP remains invalid | HIL does not ground/close LP | Board cannot confirm full level |
| Timeout | Refill lasts too long | HIL logs timeout evidence | Display shows `REFILL ERROR` |

### Expected AI Diagnosis

```text
Possible causes:
LP emulator not switching to full.
Level probe wiring wrong.
Fill valve output path problem.
Pump/fill path problem.
Water supply missing.
Board level input problem.
```

## Scenario 9: Heating Normal Behavior

### Purpose

Show expected heating behavior once heater command sensing is measured and isolated.

### Current Evidence

```text
Display can enter `Heating` when heat sensor is connected and LP is grounded.
Pressure switch across terminals = 228-237 VAC while heating.
Pressure switch across terminals = 0 VAC when machine is ready.
Contactor coil A1-A2 = 228.7 VAC while heating.
Contactor coil A1-A2 stays around 227-237 VAC when machine is ready, so it is not enough alone to identify heater ON/OFF.
Temperature sensor:
Pin 18 blue to pin 15 brown = 4.416 VDC while heating.
Disconnected sensor resistance around 181-195.8 kOhms at room/cool condition.
Resistance decreases when warmed, down to about 163.5 kOhms after 60 seconds hand warming.
```

### Expected HIL Timeline

| Time / Step | Board Command | HIL Response | Expected Result |
|---|---|---|---|
| Temperature/pressure low | Board enters heating | HIL detects heater command through isolation | Virtual boiler temperature rises |
| Temperature/pressure reaches target | Board should stop heating | HIL changes temperature/pressure feedback | Heater command turns off |

### Heater Sensing Note

```text
For HIL heater-state detection, the pressure-switch behavior is more useful than the contactor coil A1-A2 voltage.
Use an isolated 220/230 VAC input detector only.
Do not connect Arduino directly to the pressure switch, contactor, or heater terminals.
```

## Scenario 10: Heater Fault / No Temperature Rise

### Purpose

Show a heating fault for the AI troubleshooting demo.

### Fault Injection

```text
Board heater command is detected, but virtual temperature/pressure does not rise.
```

### Expected AI Diagnosis

```text
Possible causes:
Heater output not detected correctly.
Heater relay/contactor fault.
Heater element open/faulty.
Temperature probe/emulator wrong.
Pressure/temperature feedback stuck.
Safety thermostat or wiring issue.
```

## Scenario 11: Missing Temperature Sensor

### Purpose

Show what happens when the temperature/heater sensor path is missing or invalid.

### Known Evidence

```text
The display has shown boiler-probe messages:
BOIL. PROBE V.C.
BOIL. PROBE N.C.
```

### Expected HIL Meaning

```text
If the TP/temperature emulator is disconnected, out of range, or wired incorrectly, the board should show a boiler probe fault or refuse normal heating.
```

### Evidence Still Needed

```text
Repeat with TP sensor disconnected intentionally, if safe:
Display message = ___
Pin 18 to pin 15 = ___ VDC
Pin 15 to GND pin 14 = ___ VDC
Heating command active? yes / no
```

## Scenario 12: Missing Flowmeter

### Purpose

General scenario for either group when flowmeter pulses are missing.

### Expected Timeline

| Step | Board Output | Input Feedback | Result |
|---|---|---|---|
| Group selected | `EV1` or `EV2` active | `DOS1` or `DOS2` remains idle/no-pulse | Brew starts but no pulses counted |
| No pulses | `PM` active | No low/high pulse transitions | Board reports doser error |

### Known Evidence

```text
Pin 27 is the shared flowmeter supply/power line.
Historical Group 1 readings used pin 27 to pin 26.
Historical Group 2 readings used pin 27 to pin 23.
Current PC817 connections use OUT1/G -> pin 26/pin 25 and OUT2/G -> pin 23/pin 22.
Pin 27 is not connected to the emulator. Verify pulse-to-ground behavior and module jumpers first.
Earlier idle checks in the doser area were around 10.5-11.43 VDC.
Group 1 missing pulses produced `DOSER ERR. GR.1 HEATING`.
Group 2 missing pulses produced `DOSER ERR. GR.2 HEATING`.
```

## Recommended First Demo Scenarios

Use these in the final HIL presentation:

1. Power-on with `LP` invalid: board starts refill, `EVL` + `PM` active, then `REFILL ERROR`.
2. Power-on with `LP` valid: board enters `Heating`, no refill error after timeout.
3. Group 1 missing flow: `EV1` + `PM` active, no `DOS1` pulses, `DOSER ERR. GR.1`.
4. Group 1 normal HIL flow: `EV1` + `PM` active, HIL generates `DOS1` pulses, no doser error.
5. Group 2 missing flow: `EV2` + `PM` active, no `DOS2` pulses, `DOSER ERR. GR.2`.
6. Group 2 normal HIL flow: `EV2` + `PM` active, HIL generates `DOS2` pulses, no doser error.
7. Heater no-rise fault: heater command active, virtual temperature does not rise, AI explains likely causes.

## Scenario Log Template

```text
Scenario ID:
Date:
Board:
Setup:
Initial display:
Initial sensor/emulator state:
Action:
Expected board outputs:
Measured board outputs:
Expected board inputs:
Measured board inputs:
Display/result:
Pass/fail/needs review:
AI diagnosis expected:
Notes:
```
