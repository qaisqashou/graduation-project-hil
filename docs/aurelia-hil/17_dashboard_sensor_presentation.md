# Dashboard Sensor Presentation Plan

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

> [Current wiring map](20_current_wiring_map.md) · [Real-board status and pump evidence](10_test_scenarios_and_fault_injection.md#current-bench-status)

This file defines how the current HIL dashboard should present the simulated sensor inputs. It is the UI-facing companion to [`15_arduino_connection.md`](15_arduino_connection.md).

The current dashboard version should focus on:

- Temperature / heat sensor.
- Water level sensor.
- Group 1 water flow sensor.
- Group 2 water flow sensor.
- Read-only board output status: `EV1`, `EVL`, `EVHW`, `PM` and Heater Enable. The Pressure Switch and Heater Demand are simulated.

The Interactive page provides Group 1, Group 2 and Hot Water controls. Keep PM read-only. The AC detector LED and dashboard both stay ON in the current report.

## Dashboard Rule

The dashboard controls simulated board inputs and reads real board outputs.

| Direction | Examples | Dashboard Behavior |
|---|---|---|
| Board output read by HIL | `EV1`, `EVL`, `EVHW`, `PM`, Heater Enable | Show status only. Do not let the user force these ON/OFF. |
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

| Dashboard State | Relay 1: `5 kOhm` | Relay 2: `150 kOhm` | Board Sees |
|---|---:|---:|---|
| `Cold` | OFF | ON | About `150 kOhm` between pin 18 and pin 15 |
| `Hot` | ON | OFF | About `5 kOhm` between pin 18 and pin 15 |
| `Missing` | OFF | OFF | Open circuit |

Only one temperature relay may be ON at the same time.

### Wiring Summary

```text
Relay 2 COM -> board pin 18
Relay 2 NO  -> 150 kOhm resistor -> board pin 15

Relay 1 COM -> board pin 18
Relay 1 NO  -> 5 kOhm resistor -> board pin 15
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

### Flow commands and feedback

The Group 1 bench uses an LCA710 solid-state relay. The [flow interface map](20_current_wiring_map.md#flowmeter-interface) gives the signal and reference for each side. The original PC817 drawings predate this change.

| Group | Mega output relative to Mega GND | Aurelia Inputs pair | Brew condition |
|---|---|---|---|
| 1 | D5 | 26 DOS1 and 25 GND1 | PM and EV1 active |
| 2 | D6 | 23 DOS2 and 22 GND2 | PM and EV2 active |

The dashboard sends `set_flow1` or `set_flow2` with `good` when the pump and group valve are active. The Mega alternates 27 ms HIGH and 27 ms LOW, about 18.5 Hz. The dashboard renews active flow with `flow_keepalive` about once per second. Pulses stop on `no_flow`, loss of the active water path or three seconds without renewal. The separate `meter_test` command toggles every two seconds for 12 seconds without requiring the pump or valve.

Both groups are reported working. The [five-second observation](10_test_scenarios_and_fault_injection.md#group-1-bench-result) applies to Group 1 Single. Flow can stop when the valve closes even while the pump indication stays ON.

The flow card shows requested flow. Check the physical display for alarms.

Expected board behavior:

| Scenario | Expected Board Response |
|---|---|
| Group 1 running + `Good Flow` | Board sees Group 1 flow pulses. |
| Group 1 running + `No Flow` | Board should eventually show `DOSER ERR. GR.1`. |
| Group 2 running + `Good Flow` | Board sees Group 2 flow pulses. |
| Group 2 running + `No Flow` | Board should eventually show `DOSER ERR. GR.2`. |

Use isolated solid-state switching for flow pulses.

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
| Heater Enable | `ON/OFF`, Outputs pin 10 | Isolated AC detector input, channel 4 (`SO4` to D27) |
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
Virtual pressure below 1.0 bar -> pressure_switch = 1 / ON / heating demand, Heater Demand ON
Virtual pressure reaches 1.2 bar -> pressure_switch = 0 / OFF / OK, Heater Demand OFF
Between the limits -> both keep their previous state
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
| `EVL` refill solenoid | No |
| `EVHW` hot-water solenoid | No |
| `PM` pump | No |
| Heater Enable (`ON/OFF`, Outputs pin 10), `NOT WIRED` until connected | No |

Heater Demand is simulated and belongs with the Pressure Switch, outside the board-output area.

## Minimal Serial State

Send one JSON command per line. During a brew, send the keepalive about once a second while flow is requested and the water path is active.

```jsonl
{"cmd":"set_flow1","value":"good"}
{"cmd":"flow_keepalive"}
{"cmd":"set_flow1","value":"no_flow"}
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
