# Dashboard Sensor Presentation Plan

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

> Current wiring authority: [20_current_wiring_map.md](20_current_wiring_map.md), adopted 2026-10-11. Its single 16-channel relay numbering, external supply and PC817 signal-to-ground wiring supersede earlier proposals. Historical machine measurements remain evidence, not emulator connection instructions.

This file defines how the current HIL dashboard should present the simulated sensor inputs. It is the UI-facing companion to [`15_arduino_connection.md`](15_arduino_connection.md).

The current dashboard version should focus on:

- Temperature / heat sensor.
- Water level sensor.
- Group 1 water flow sensor.
- Group 2 water flow sensor.
- Read-only board output status: `EV1`, `EV2`, `EVL`, `EVHW`, `PM`, and Pressure Switch / heating demand.

Button inputs are intentionally out of scope for this dashboard version. Group 1, Group 2, Hot Water, and steam/manual controls can be added later in a separate manual-controls view or workflow.

## Dashboard Rule

The dashboard controls simulated board inputs and reads real board outputs.

| Direction | Examples | Dashboard Behavior |
|---|---|---|
| Board output read by HIL | `EV1`, `EV2`, `EVL`, `EVHW`, `PM`, heating demand | Show status only. Do not let the user force these ON/OFF. |
| Simulated input sent to board | Temperature sensor, water level, flowmeter pulses | Let the user select the simulated state. |
| Automatic derived state | Pressure Switch | Show status computed from virtual pressure/temperature and confirmed by telemetry when available. |

## Temperature / Heat Sensor Card

### Dashboard Presentation

Show one card named:

```text
Temperature Sensor
```

or:

```text
Heat Sensor
```

Use three selectable states:

| Dashboard State | Meaning |
|---|---|
| `Cold` | Board should think boiler is not hot enough. |
| `Hot` | Board should think boiler reached a hot/ready condition. |
| `Missing` | Board should see an open/disconnected temperature sensor. |

### Dashboard Command

```text
temperature = cold
temperature = hot
temperature = missing
```

### Arduino / Hardware Action

Use two relay channels:

| Dashboard State | Relay 1: `150 kOhm` | Relay 2: `200 kOhm` | Board Sees |
|---|---:|---:|---|
| `Cold` | OFF | ON | About `200 kOhm` between pin 18 and pin 15 |
| `Hot` | ON | OFF | About `150 kOhm` between pin 18 and pin 15 |
| `Missing` | OFF | OFF | Open circuit |

Only one temperature relay may be ON at the same time.

### Wiring Summary

```text
Relay 2 COM -> board pin 18
Relay 2 NO  -> 200 kOhm resistor -> board pin 15

Relay 1 COM -> board pin 18
Relay 1 NO  -> 150 kOhm resistor -> board pin 15
```

The Arduino controls only the relay input side. Do not connect Arduino GPIO directly to board pin 18 or pin 15.

## Water Level Sensor Card

### Dashboard Presentation

Show one card named:

```text
Water Level Sensor
```

Use two selectable states:

| Dashboard State | Meaning |
|---|---|
| `Full` / `Present` | Board should think boiler water level is satisfied. |
| `Low` / `Missing` | Board should think boiler level is not satisfied. |

### Dashboard Command

```text
level = full
level = low
```

### Arduino / Hardware Action

Use one relay channel:

| Dashboard State | Level Relay | Board Sees |
|---|---:|---|
| `Full` / `Present` | ON | `LP` pin 13 connected to `GND` pin 14 |
| `Low` / `Missing` | OFF | `LP` pin 13 open |

### Wiring Summary

```text
Board pin 13 LP  -> relay COM
Board pin 14 GND -> relay NO
```

Expected board behavior:

| Dashboard State | Expected Board Response |
|---|---|
| `Low` / `Missing` | Board should request refill: `EVL=ON` and usually `PM=ON`. |
| `Full` / `Present` | Board should stop or avoid refill and should not raise refill error. |

Do not connect Arduino directly to pin 13 or pin 14.

## Water Flow Sensor Cards

### Dashboard Presentation

Show two cards:

```text
Group 1 Water Flow
Group 2 Water Flow
```

For the first dashboard version, use only two states:

| Dashboard State | Meaning |
|---|---|
| `Good Flow` | Arduino sends normal flowmeter pulses. |
| `No Flow` | Arduino sends no pulses. |

Do not include `Low Flow` in the first version. Add it later only after measuring what pulse rate the board treats as too slow.

### Dashboard Commands

```text
flow_g1 = good
flow_g1 = no_flow

flow_g2 = good
flow_g2 = no_flow
```

### Arduino / Hardware Action

Use two PC817 optocoupler channels:

| Dashboard State | PC817 Action | Board Sees |
|---|---|---|
| `Good Flow` | Generate pulses | Flowmeter activity |
| `No Flow` | Stop pulses | Missing/no waterflow |

### Wiring Summary

```text
Group 1:
PC817 OUT1 -> board pin 26 DOS1; output G -> pin 25 GND1

Group 2:
PC817 OUT2 -> board pin 23 DOS2; output G -> pin 22 GND2
```

Arduino-side example:

```text
Arduino D5 -> PC817 IN1 for Group 1 pulses
Arduino D6 -> PC817 IN2 for Group 2 pulses
Arduino GND -> both PC817 input G terminals
No separate PC817 VCC feed; board pin 27 unused by emulator
```

Verify PC817 OUT/G topology, jumpers and board pulse-to-ground acceptance before powering this selected circuit.

Expected board behavior:

| Scenario | Expected Board Response |
|---|---|
| Group 1 running + `Good Flow` | Board sees Group 1 flow pulses. |
| Group 1 running + `No Flow` | Board should eventually show `DOSER ERR. GR.1`. |
| Group 2 running + `Good Flow` | Board sees Group 2 flow pulses. |
| Group 2 running + `No Flow` | Board should eventually show `DOSER ERR. GR.2`. |

Do not use mechanical relays for flow pulses. Use PC817 optocouplers or another suitable isolated pulse interface.

## Read-Only Solenoid And Pump Cards

These cards show outputs commanded by the real `04900714` board. The dashboard must not let the user manually force them ON/OFF.

Show five read-only cards:

```text
EV1 - Group 1 Solenoid
EV2 - Group 2 Solenoid
EVL - Refill Solenoid
EVHW - Hot Water Solenoid
PM - Pump
```

Use these display states:

| Dashboard State | Meaning |
|---|---|
| `ON` | Arduino Mega telemetry says the isolated detector sees the board output active. |
| `OFF` | Arduino Mega telemetry says the isolated detector sees the board output inactive. |
| `Unknown` | Serial is disconnected, detector is not wired, or the channel is not validated yet. |

### Arduino / Hardware Action

The Arduino Mega reads these signals through rated isolated AC detector inputs. It does not drive these outputs.

| Dashboard Card | Board Output | Detection Method |
|---|---|---|
| `EV1` | Group 1 valve / solenoid | Isolated AC detector input |
| `EV2` | Group 2 valve / solenoid | Isolated AC detector input |
| `EVL` | Boiler refill valve / solenoid | Isolated AC detector input |
| `EVHW` | Hot-water valve / solenoid | Isolated AC detector input |
| `PM` | Pump motor command | Isolated AC detector input |

Measured output behavior from the earlier wiring notes:

```text
Output OFF = about 0-1 VAC
Output ON  = about 230-237 VAC
```

Most AC detector modules may output inverted logic:

```text
AC present = Arduino input LOW
AC absent  = Arduino input HIGH
```

The firmware should normalize this before sending telemetry to the dashboard:

```json
{
  "ev1": 1,
  "ev2": 0,
  "evl": 0,
  "evhw": 0,
  "pm": 1
}
```

In the dashboard:

```text
1 = ON
0 = OFF
null / missing = Unknown
```

Safety rule: do not connect these board outputs directly to Arduino Mega pins. They are high-voltage machine outputs and must go through rated isolation.

## Pressure Switch Card

The Pressure Switch card should be read-only or automatic. It should not be a manual user control.

Show one card named:

```text
Pressure Switch
```

Use these states:

| Dashboard State | Meaning |
|---|---|
| `OK` | Pressure/temperature is satisfied, or telemetry reports ready state. |
| `Heating Demand` / `Pressure Low` | Pressure/temperature is below target, or telemetry reports heating demand. |
| `Unknown` | Pressure-switch state is not available or not validated. |

### Logic Code Representation

For the dashboard code, represent the pressure switch as an automatic ON/OFF logic value:

| Logic Value | Dashboard Label | Meaning |
|---:|---|---|
| `1` / `ON` | `Heating Demand` / `Pressure Low` | Virtual pressure/temperature is below target, so heating should be requested. |
| `0` / `OFF` | `OK` | Virtual pressure/temperature has reached target, so heating demand is not needed. |
| `null` | `Unknown` | Pressure-switch logic or telemetry is not available. |

The user should not click this card to change it. The simulation code changes it automatically.

Measured behavior from previous docs:

```text
Pressure switch about 0 VAC = pressure OK / no heating demand
Pressure switch about 228-237 VAC = heating demand active / pressure low
```

Dashboard logic:

```text
Virtual pressure/temp below target -> pressure_switch = 1 / ON / heating demand
Virtual pressure/temp reaches target -> pressure_switch = 0 / OFF / OK
Heater command active but virtual pressure/temp does not rise -> heater_no_rise fault evidence
```

## Recommended Dashboard Layout

For this dashboard version, the main sensor area should show:

| Card | User Can Change? | States |
|---|---:|---|
| Temperature / Heat Sensor | Yes | `Cold`, `Hot`, `Missing` |
| Water Level Sensor | Yes | `Full`, `Low` |
| Group 1 Water Flow | Yes | `Good Flow`, `No Flow` |
| Group 2 Water Flow | Yes | `Good Flow`, `No Flow` |
| Pressure Switch | No | `OK`, `Heating Demand`, `Unknown` |

The read-only board-output area should show:

| Card | User Can Change? |
|---|---:|
| `EV1` Group 1 solenoid | No |
| `EV2` Group 2 solenoid | No |
| `EVL` refill solenoid | No |
| `EVHW` hot-water solenoid | No |
| `PM` pump | No |
| Heater / heating demand | No |

## Minimal Serial State

The dashboard can send one combined state message to Arduino Mega:

```json
{
  "temperature": "cold",
  "level": "full",
  "flow_g1": "good",
  "flow_g2": "no_flow"
}
```

The Arduino Mega can report telemetry back to the dashboard:

```json
{
  "ev1": 0,
  "ev2": 0,
  "evl": 0,
  "evhw": 0,
  "pm": 0,
  "heater": 0,
  "pressure_switch": null,
  "flow1_hz": 0,
  "flow2_hz": 0
}
```

Use newline-delimited JSON for the first prototype so each message can be logged as one line.
