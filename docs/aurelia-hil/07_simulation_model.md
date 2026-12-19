# Simulation Model

The simulation replaces the complete physical espresso machine while the real `04900714` control board remains connected through the protected interface. No real pump, solenoid valves, heater, boiler, flowmeters, level probe, pressure sensor, temperature sensor, touchpad, buttons, or water path is required for the HIL prototype.


## Controller, Interface and Machine Model Boundaries

Under the [two-semester scope](../project/TWO_SEMESTER_SCOPE.md), the machine model below remains separate from the generated board emulator. The emulator maps sensor/button inputs to controller outputs; the machine model reacts to those outputs and produces feedback.

| Mode | Controller | Interface | Environment |
|---|---|---|---|
| `real_hil` | Real board | Physical protected Arduino interface | Virtual espresso machine |
| `emulator_physical` | Generated emulator on separate hardware | Suitable I/O adapter and physical interface | Same virtual espresso machine |
| `emulator_virtual` | Generated emulator | Software interface model | Matching virtual machine |

The first two modes are semester 1 deliverables. The third belongs to semester 2. Reuse scenario IDs, initial-state/configuration definitions and logging semantics. Model logical conversions, active levels, protocol messages and relevant delays in the virtual interface. It provides no physical isolation. A second board requires its own signal profile and, where necessary, a different machine model.


## Core State Variables

| State | Type | Example Values | Used By |
|---|---|---|---|
| `machine_power` | Boolean | off, on | Whole simulation |
| `group1_command` | Boolean | inactive, active | Group 1 brew model |
| `group2_command` | Boolean | inactive, active | Group 2 brew model |
| `pump_command` | Boolean | off, on | Command read from board |
| `ev1_command` | Boolean | closed, open | Command read from board |
| `ev2_command` | Boolean | closed, open | Command read from board |
| `boiler_level` | Numeric/enum | low, normal, high | Level-probe emulator |
| `evl_command` | Boolean | closed, open | Command read from board |
| `heater_command` | Boolean | off, on | Command read from board |
| `boiler_pressure` | Numeric | bar | Virtual pressure model and pressure emulator |
| `boiler_temperature` | Numeric | C | Virtual temperature model and temperature emulator if used |
| `flowmeter1_rate` | Numeric | pulses/second | Group 1 pulse emulator |
| `flowmeter2_rate` | Numeric | pulses/second | Group 2 pulse emulator |
| `fault_mode` | Enum | none, no_flow, stuck_level_low, heater_no_rise | AI diagnosis and tests |

## Group Brew Behavior

**Current exception.** [PM stays ON](10_test_scenarios_and_fault_injection.md#current-bench-status) on the dashboard and detector LED. The Mega requires the group valve as well as PM for brew pulses. A closed valve ends the simulated flow even if PM stays ON.

| Board Command Condition | Simulation Response |
|---|---|
| `EV1` command active and pump command active | Group 1 virtual flow starts. |
| `EV2` command active and pump command active | Group 2 virtual flow starts. |
| Valve command active but pump command inactive | No virtual flow; log output mismatch. |
| Pump command active but no group valve command active | Possible fill, hot water, or abnormal state depending on `EVL` and other outputs. |
| Virtual flow active | Generate flowmeter pulses at configured rate. |
| Board stops valve/pump command | Stop pulses and record elapsed time. For G1 Single check the physical display before confirming success. |

## Boiler Level Behavior

| Simulation Condition | Board-Facing Emulation |
|---|---|
| Virtual boiler level low | Emulate `LP` low state. |
| Board activates `EVL` and pump commands | Increase virtual boiler level. |
| Virtual boiler level reaches normal/full | Emulate `LP` full state. |
| Virtual level remains low too long | Trigger level-fault evidence for AI. |
| `EVL` command active but pump command inactive | Log possible pump/fill mismatch. |

## Boiler Heating And Pressure Behavior

| Simulation Condition | Board-Facing Emulation |
|---|---|
| Heater command active and pressure feedback low | Increase virtual temperature/pressure gradually. |
| Pressure reaches target | Emulate pressostat/transducer state that should stop heating. |
| Heater command active but virtual pressure does not rise | Fault evidence: heater command path, pressure emulator, or board behavior. |
| Temperature/pressure exceeds safety threshold | Trigger overtemperature/pressure fault evidence. |

The user manual mentions advisable service pressure of 1-1.4 bar and pump pressure of 9 bar. Treat these as operating references, not final emulator thresholds, until the board's expected pressure/temperature inputs are measured.

## Fault Modes

| Fault Mode | Simulation Change | Expected AI Diagnosis Area |
|---|---|---|
| `no_flow_g1` | `EV1` and pump commands active, but flowmeter 1 emulator sends no pulses. | Flowmeter emulator, pulse wiring, board input, or board output logic. |
| `no_flow_g2` | `EV2` and pump commands active, but flowmeter 2 emulator sends no pulses. | Flowmeter emulator, pulse wiring, board input, or board output logic. |
| `stuck_level_low` | Level emulator remains low even while fill command is active. | `LP` emulator, `EVL` command, pump command, or board logic. |
| `evl_not_detected` | Board should fill but `EVL` command is not detected. | Board output, relay/driver, connector, level logic, or signal map. |
| `heater_no_rise` | Heater command active but virtual pressure/temp does not increase. | Heater command sensing, pressure/temp emulator, or board logic. |
| `pressure_stuck_high` | Pressure emulator reports high pressure at wrong time. | Emulator calibration, wiring, or board pressure input. |
| `overcurrent_simulated` | Log simulated load-fault condition. | Shorted virtual load scenario, output driver behavior, or fault rule validation. |
| `output_mismatch` | Expected board output command is not detected during a test. | Board output path or incorrect signal mapping. |

## Serial Message Sketch

Use simple newline-delimited JSON or CSV during the first prototype.

```json
{"t_ms":12345,"pm":1,"ev1":1,"ev2":0,"evl":0,"heater":0,"lp":"normal","flow1_hz":18.5,"flow2_hz":0,"fault":"none"}
```

Minimum fields:

| Field | Meaning |
|---|---|
| `t_ms` | Timestamp in milliseconds from test start. |
| `pm`, `ev1`, `ev2`, `evl`, `heater` | Board outputs after isolation. |
| `lp` | Simulated level feedback state. |
| `flow1_hz`, `flow2_hz` | Pulses sent back to board. |
| `pressure_bar` | Virtual boiler pressure if modeled. |
| `temp_c` | Virtual boiler temperature if modeled. |
| `fault` | Active injected fault. |

## First Version Acceptance

The simulation is good enough for the first demo when it can:

1. Start Group 1 and Group 2 tests.
2. Detect pump and group valve commands from the real board.
3. Generate flowmeter pulses only when virtual flow should exist.
4. Emulate boiler low/full level.
5. Emulate pressure or temperature feedback well enough for heater/pressure tests.
6. Produce at least three clear fault reports: no flow, level not restored, and heater/pressure not rising.
7. Export logs that the AI assistant can read.

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**
