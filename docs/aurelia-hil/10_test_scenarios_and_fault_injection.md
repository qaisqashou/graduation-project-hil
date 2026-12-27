# Test Scenarios And Fault Injection

## Current bench status

**19 December 2026 · Operator report · Aurelia 04900714**

The operator can run all functions in the current two-group HIL setup. **Pump shutoff is the only reported issue.** The dashboard continues to show `PM = ON` and the pump channel LED on the AC detector stays lit when the pump should be off.

| Function | Current result |
|---|---|
| Group 1 and Group 2 | Both groups operate. The [Group 1 Single run](#group-1-bench-result) documents the earlier flow fix and the observed dose time. |
| Hot water, level, refill and temperature controls | Working according to the operator. Pump shutoff is tracked separately from valve and sensor operation. |
| Pump indication (PM) | **Open.** Both indicators stay ON. No cause has been established. |

### Pump evidence

The [wiring map](20_current_wiring_map.md) shows the Aurelia AC Outputs connector pin 5 (PM) and machine Neutral at detector L3/N3. The same channel feeds the [Mega](../../hil_firmware/hil_firmware.ino) through SO3 on D26 relative to Mega GND. The firmware reports a LOW input as `pm: 1`. The [dashboard](../../hil-dashboard/src/context/HilContext.jsx) displays that value. The LED and dashboard therefore share a sensing path.

The report establishes what both indicators show. It does not establish motor operation or the cause. On 26 December 2026 the operator reported that a multimeter always reads about 220 VAC at pin 5. Pin 5 has not been tested with a load, and the real pump is not connected. Earlier voltage readings below belong to their original test setups.

**What would close this issue?** A repeat run showing both indicators return to OFF when pump demand ends. Record the display state and fresh PM, EV1, EV2, EVL and EVHW readings together before, during and after the operation. A closed valve alone confirms only that the valve closed.

The following tables describe test procedures and expected results. Fault injection, emulator validation and formal test verdicts have separate records.

## Group 1 bench result

**G1_BREW_001 - Normal flow - Operator report updated 17 December 2026**

The operator reports that Group 1 Single now runs with simulated water flow, ends automatically after about five seconds and returns without an error on the Aurelia display. Both the early doser alarm and the later delivery timeout are resolved in this run.

| Bench configuration | Observed result |
|---|---|
| Earlier PC817 setup | The display showed `DOSER ERR. GR.1` shortly after delivery began. |
| LCA710 before dashboard renewal | The early alarm cleared. The display showed a delivery error at about 120 seconds. |
| LCA710 with the current dashboard | The operator saw normal flow and automatic closure at about five seconds, with no error displayed. |

The [dashboard](../../hil-dashboard/src/context/HilContext.jsx) requests flow when EV1 and PM are active and renews it about once per second. The [Mega](../../hil_firmware/FlowPulse.h) generates nominal 18.5 Hz pulses and expires brew flow after three seconds without renewal. The earlier missing renewal explains how pulses could stop early. The earlier run has no synchronized trace confirming that sequence.

The Aurelia controls the programmed dose. Five seconds is the observed duration for this run. The operator read the display directly. The Mega has no alarm input, so the dashboard records automatic completion as `needs_review`. This run did not measure pulse count or volume, time Group 2, or exercise a second press.

For a repeat run, select Group 1 Single with normal flow and let the board finish. Record EV1, PM, `flow1_hz`, elapsed time and the display. Check that EV1 closes automatically before the 120-second limit and the display stays clear. Use `G1_NO_FLOW_001` separately to test missing feedback.

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**


## Expanded Emulator Validation Scope

The scenarios below first establish real-board behavior, then test the generated emulator through the physical interface in semester 1. Semester 2 repeats applicable scenarios through the virtual interface and adds board-specific tests for another board. See the [shared scope](../project/TWO_SEMESTER_SCOPE.md).

1. Capture the real board's identity, initial conditions, input events, output transitions, faults and timestamps. Record capture resolution and software/configuration versions.
2. Reserve complete runs for final validation before generation/tuning. Use actual event timestamps or counters when periodic telemetry cannot capture the behavior.
3. Freeze code, test cases, expected sequences and per-signal timing limits before evaluating the reserved recordings.
4. For each scenario, compare the real board and emulator under matched inputs and initial state. Record missing/unexpected transitions, timing error and pass/fail. Do not rely only on matching idle samples.
5. Use at least ten independent runs per required scenario for the proposed 9/10 target. Keep coverage limits and every mismatch in the report. Use fresh reserved data after tuning changes.
6. Label the mode `real_hil`, `emulator_physical` or `emulator_virtual`, and record adapter stages that were bypassed. Logical agreement is not electrical validation.

Suggested additional test IDs: `EMU_GENERATE_001` (runnable code and provenance), `EMU_PHYSICAL_001` (bidirectional adapter connection), `EMU_COMPARE_001` (independent sequences/timing), `VIRTUAL_INTERFACE_001` (semester 2 contract), and `SECOND_BOARD_001` (semester 2 adaptation). These are planned test definitions, not executed results.


## Normal Behavior Tests

| Test ID | Scenario | Setup | Expected Board Outputs | Simulated Feedback | Pass Criteria |
|---|---|---|---|---|---|
| `POWER_ON_001` | Board startup | Safe isolated power setup, no active fault, no real sensors or loads. | Display/status active, no unexpected output commands. | Normal emulated level/pressure states. | Board enters stable standby. |
| `G1_BREW_001` | Group 1 brew | Emulate Group 1 button command. | `EV1=ON`, `PM=ON`, `EV2=OFF`. | Flowmeter 1 emulator sends pulses while active. | Board accepts pulses and stops normally. |
| `G2_BREW_001` | Group 2 brew | Emulate Group 2 button command. | `EV2=ON`, `PM=ON`, `EV1=OFF`. | Flowmeter 2 emulator sends pulses while active. | Board accepts pulses and stops normally. |
| `LEVEL_LOW_001` | Boiler low level | Level emulator reports low. | `EVL=ON`, pump command according to board setting. | Level emulator changes to full after fill delay. | Board stops fill after level restored. |
| `HEAT_001` | Heating control | Pressure/temp emulator reports low. | Heater command path active. | Virtual pressure/temp rises to target. | Board stops heating at expected feedback point. |
| `HOT_WATER_001` | Hot water/mixer optional | Trigger hot water function if included. | `EVHW` or related command active. | Optional virtual water flow model. | Output and timeout match expected behavior. |

## Fault Injection Tests

| Test ID | Fault | Injected Behavior | Expected Board / AI Result |
|---|---|---|---|
| `G1_NO_FLOW_001` | Group 1 no flow | `EV1` and pump commands active, but flowmeter 1 emulator sends no pulses. | AI reports possible pulse-emulator, wiring, signal-map, or board-input issue. |
| `G2_NO_FLOW_001` | Group 2 no flow | `EV2` and pump commands active, but flowmeter 2 emulator sends no pulses. | AI reports same emulator/signal path for Group 2. |
| `FLOW_TOO_SLOW_001` | Slow flow | Pulses are lower than normal during delivery. | AI maps to long delivery/fine-grinding style behavior. |
| `FLOW_TOO_FAST_001` | Fast flow | Pulses are higher than normal during delivery. | AI maps to short delivery/coarse-grinding style behavior. |
| `LEVEL_STUCK_LOW_001` | Level not restored | `LP` emulator remains low while fill command is active. | AI reports level emulator, `EVL` command, pump command, wiring, or board logic. |
| `EVL_MISSING_001` | Fill output missing | Level low but `EVL` output not detected. | AI reports board output, driver, connector, or wrong mapping. |
| `HEATER_NO_RISE_001` | Heater ineffective | Heater command active but virtual pressure/temp does not rise. | AI reports heater-command sensing, pressure/temp emulator, relay/contactor command, or board logic. |
| `PRESSURE_STUCK_HIGH_001` | Pressure feedback stuck high | Pressure high feedback before heating. | AI reports pressostat/transducer/emulator calibration or wiring. |
| `OUTPUT_MISMATCH_001` | Expected output not detected | Test expects output but isolated input remains off. | AI reports measurement channel, connector map, board output, or driver fault. |
| `OVERCURRENT_SIM_001` | Load fault evidence | Simulated overcurrent/log flag. | AI reports virtual load-fault scenario, output driver behavior, relay path, or wiring. |

## Test Case Template

```text
Test ID:
Purpose:
Source rule:
Preconditions:
Board connections:
Simulation settings:
Fault injected:
Steps:
Expected outputs:
Expected simulated inputs:
Pass criteria:
Fail evidence:
AI diagnosis expected:
Notes:
```

## Observed Test Results

**August 2026 records.** The verdicts and open questions below describe each original setup. See [current bench status](#current-bench-status) for the working rig.

### `POWER_ON_001` - 2026-08-26

```text
Purpose:
Initial power-on check for the physically confirmed 04900714 board.

Board connections:
Original machine harness/display connected as-is. No Arduino Mega, laptop, or HIL interface connected.

Observed startup:
Display powered on successfully.
Board accepted power and screen/touch panel was responsive enough to show messages.

Observed messages:
1. Boiler-probe message: "MONDAY 12.01 BOIL. PROBE V.C."
2. Battery message: "MONDAY 12.01 DEAD BATTERY"
3. After a couple of minutes: "REFILL ERROR"

Interpretation:
Power-on behavior is useful and the board/display are alive.
The dead-battery message is consistent with the physical board coin-cell/backup battery needing replacement or service.
The boiler-probe message should be treated as an observed startup/warning message until the exact probe meaning is confirmed from the manual and measurements.
The refill error is plausible/expected when the boiler level/fill system cannot restore normal level, especially in a partial machine or test setup.

Result:
Needs review, not a board-identity failure. Continue with controlled output measurements.

Next evidence needed:
Measure whether `EVL` and `PM` are commanded during the refill period.
Record the timeout duration from power-on or fill request to "REFILL ERROR".
Measure standby and active voltages on output pins 1-12 using a multimeter only.

Follow-up measurements:
PWR1 to PWR2 measured 234.4 VAC.
During the first 30 seconds of the refill attempt, `EVL` pin 6 to Neutral measured 234.4 VAC.
During the first 30 seconds of the refill attempt, `PM` pin 5 to Neutral measured 234.4 VAC.
Before "REFILL ERROR", output pins to Neutral measured:
Pin 1 `EV1`: 166.0 VAC.
Pin 2 `EV2`: 164.6 VAC.
Pin 3 `EV3`: 160.0 VAC.
Pin 4 `EV4`: 161.0 VAC.
Pin 5 `PM`: 234.4 VAC.
Pin 6 `EVL`: 234.4 VAC.
Pin 7 `EVHW`: 159.2 VAC.
Pin 8 `EVC`: 234.4 VAC.
Pin 10 `ON/OFF`: 0.040 VAC.
Pin 12 `EVV`: 163.3 VAC.
During refill/refill-error condition, `EVL` pin 6 to Neutral measured 155.4 VAC.
During refill/refill-error condition, `PM` pin 5 to Neutral measured 233.7 VAC.
After "REFILL ERROR", `EVL` pin 6 to Neutral measured 155.5 VAC.
After "REFILL ERROR", `PM` pin 5 to Neutral measured 234.4 VAC.
During "REFILL ERROR", output pins to Neutral measured:
Pin 1 `EV1`: 165.8 VAC.
Pin 2 `EV2`: 164.2 VAC.
Pin 3 `EV3`: 162.0 VAC.
Pin 4 `EV4`: 161.6 VAC.
Pin 5 `PM`: 233.7 VAC.
Pin 6 `EVL`: 156.2 VAC.
Pin 7 `EVHW`: 159.7 VAC.
Pin 8 `EVC`: 158.0 VAC.
Pin 10 `ON/OFF`: 0.040 VAC.
Pin 12 `EVV`: 163.0 VAC.
After pressing RESET, the screen turned off and no buzzer sound was heard.
After pressing RESET, `EVL` pin 6 to Neutral measured 155.8 VAC.
After pressing RESET, `PM` pin 5 to Neutral measured 234.9 VAC.
After pressing RESET again, the screen turned on similar to a power-cycle/startup sequence.
No error message appeared immediately after restart.
After a couple of minutes, "REFILL ERROR" appeared again.
Measured time from turn-on/startup until "REFILL ERROR": 01.32.17 as reported, interpreted as approximately 1 minute 32 seconds.

Measurement note:
The first-30-second readings confirm the board commands both the refill valve output `EVL` and pump output `PM` at mains voltage during the refill attempt.
`EVC` also measured 234.4 VAC before the refill error, but this should be confirmed before treating it as an intentional active output because the machine state and load connections are incomplete.
Pins measuring around 159-166 VAC should be treated as unconfirmed/floating/leakage or reference-dependent readings until checked with a load-safe indicator, low-impedance meter mode, or measurement across the actual output/load pair.
The later 155.4-155.5 VAC `EVL` reading should be treated as an error-state, leakage/phantom, or transition-state value until confirmed across the real EVL output/load pair.
The pump output `PM` still measured full mains after the refill error and after RESET. The pump motor is physically disconnected, so this confirms a live output/reference measurement, not actual pump operation. Confirm later with a load-safe indicator or isolated AC input module before treating it as a final control-state truth.
The repeated delayed refill error supports the expected logic: board starts, attempts boiler refill, waits for level feedback, then faults when level is not restored.
The future level-probe emulator should transition `LP` from low to full before this timeout, for example within 10-30 seconds during a normal-fill simulation.

Level-probe measurement:
`LP` pin 13 to `GND` pin 14 measured 1.949 VAC.
`LP` pin 13 to `GND` pin 14 measured 0.002 VDC.
This suggests the level-probe input may use AC excitation or a non-DC sensing method. Do not connect this input directly to Arduino Mega and do not short it until the expected wet/full behavior is confirmed.
```

### `G1_BREW_001` - 2026-08-26 Initial Manual Output Check

```text
Purpose:
Check whether Group 1 command activates the expected board outputs before the refill timeout.

Board connections:
Original machine harness/display connected as-is. No Arduino Mega, laptop, or HIL interface connected.

Test action:
Before "REFILL ERROR", Group 1 was pressed briefly.

Observed measurements:
Pin 1 `EV1` to Neutral: 234 VAC.
Pin 5 `PM` to Neutral: 233.5 VAC.

Observed display message:
"DOSER ERR. G.1"
"BOIL. PROBE V.C."

Interpretation:
Group 1 command successfully drives `EV1` to mains voltage and pump output `PM` remains/live measures at mains voltage.
The doser error is expected/informative when flowmeter/doser feedback is missing or not accepted during delivery.
The boiler-probe message remains an unresolved warning to confirm from manual/measurements.

Result:
Partial pass for output activation. Feedback path is not yet validated.

Next evidence needed:
Measure Group 2 using the same method.
Measure flowmeter/doser input voltage and pulse expectations before any emulator is connected.

Follow-up with sensors connected / heating state:
During heating state, Group 1 was pressed.
Pin 1 `EV1` to Neutral: 233.7 VAC.
Pin 5 `PM` to Neutral: 233.6 VAC.
Display message: "DOSER ERR. GR.1 HEATING".
This confirms Group 1 brew output activation also works after the refill error path is cleared.
```

### `G2_BREW_001` - 2026-08-26 Initial Manual Output Check

```text
Purpose:
Check whether Group 2 command activates the expected board outputs before the refill timeout.

Board connections:
Original machine harness/display connected as-is. No Arduino Mega, laptop, or HIL interface connected.

Test action:
Before "REFILL ERROR", one Group 2 button was pressed briefly.

Observed measurements:
Pin 2 `EV2` to Neutral: 234.8 VAC.
Pin 5 `PM` to Neutral: 234.6 VAC.

Observed display message:
"DOSER ERR. G.2"
"BOIL. PROBE N.C."

Interpretation:
Group 2 command successfully drives `EV2` to mains voltage and pump output `PM` remains/live measures at mains voltage.
The doser error is expected/informative when flowmeter/doser feedback is missing or not accepted during delivery.
The boiler-probe message appears with a different suffix (`N.C.` here versus `V.C.` previously), so it should be tracked as unresolved until the boiler probe/level/temperature inputs are mapped.

Result:
Partial pass for output activation. Feedback path is not yet validated.

Next evidence needed:
Measure flowmeter/doser input voltage and pulse expectations before any emulator is connected.
Measure `LP` level probe behavior to understand the refill timeout.

Follow-up with sensors connected / heating state:
During heating state, Group 2 was pressed.
Pin 2 `EV2` to Neutral: 233.3 VAC.
Pin 5 `PM` to Neutral: 233.5 VAC.
Display message: "DOSER ERR. GR.2 HEATING".
This confirms Group 2 brew output activation also works after the refill error path is cleared.

Flowmeter/doser input measurements:
`DOS1` to `GND1` measured 11.43 VDC and 0.010 VAC.
`DOS2` to `GND2` measured 11.43 VDC and 0.010 VAC.
During Group 1 command, `DOS1` to `GND1` remained 11.43 VDC.
During Group 2 command, `DOS2` to `GND2` remained 11.43 VDC.
Pin 27 `+12` to pin 25 `GND1` measured 12.11 VDC.
Pin 27 `+12` to pin 22 `GND2` measured 12.11 VDC.
These readings suggest the doser/flowmeter inputs are low-voltage DC inputs, likely idle-high around 12 V. Pulse behavior is not yet confirmed.
```

### `LEVEL_LOW_001` / Startup With TP Sensor And LP-Ground Bypass - 2026-08-26

```text
Purpose:
Check whether connecting the original heat sensor and forcing the LP level input to ground changes startup behavior and clears the refill error path.

Board connections:
Original heat sensor connected.
Water level sensor was not connected.
LP pin 13 was manually connected to ground to simulate/force an accepted level state.
No Arduino Mega, laptop, or HIL interface connected.

Observed startup:
Display message: "heating".

Observed measurements:
`EVL` pin 6 during startup: 156.1 VAC.
`PM` pin 5 during startup: 233.3 VAC.
After waiting longer than the previous 01:32.17 refill timeout, "REFILL ERROR" did not appear.
Display after 2 minutes: "heating".
During standby/heating state with no refill error, output pins to Neutral measured:
Pin 1 `EV1`: 164.3 VAC.
Pin 2 `EV2`: 163.2 VAC.
Pin 3 `EV3`: 160.0 VAC.
Pin 4 `EV4`: 160.1 VAC.
Pin 5 `PM`: 232.5 VAC.
Pin 6 `EVL`: 155.2 VAC.
Pin 7 `EVHW`: 158.2 VAC.
Pin 8 `EVC`: 159.3 VAC.
Pin 10 `ON/OFF`: 233.2 VAC.
Pin 12 `EVV`: 164.1 VAC.
With display showing "heating", `LP` pin 13 to `GND` pin 14 measured 0.007 VAC and 0.001 VDC.
With display showing "heating", `TP` pin 15 to `GND` pin 14 measured 0.660 VDC and 0.010 VAC.
With display showing "heating", pin 18 to pin 16 measured 5.09 VDC and 0.010 VAC, but pin 16 is empty on the physical board/harness, so this reference is questionable and should not be treated as confirmed TP behavior.
Pin 18 to pin 14 `GND` measured 5.090 VDC and 0.010 VAC.
Pin 18 to pin 22 `GND2` measured 5.090 VDC and 0.010 VAC.
Pin 18 to pin 25 `GND1` measured 5.090 VDC and 0.010 VAC.
Temperature/heater sensor wiring observed: blue wire connected to pin 18, brown wire connected to pin 15.
Temperature/heater sensor pair measured directly: pin 18 blue wire to pin 15 brown wire measured 4.416 VDC and 0.010 VAC while display showed "heating".
With power OFF and machine unplugged while still connected to the board, temperature/heater sensor pair resistance measured 28.93 ohms between pin 18 blue wire and pin 15 brown wire. This is an in-circuit reading and may include board paths.
With the sensor disconnected from the board, the sensor measured 195.8 kOhms between the blue and brown wires.
During a later disconnected resistance check, the sensor measured around 181 kOhms before hand warming.
After hand warming for 30 seconds, the disconnected sensor measured 166.5 kOhms.
After hand warming for 60 seconds, the disconnected sensor measured 163.5 kOhms.
Latest 2026-08-27 bench check with heat sensor connected and `LP` grounded:
Power ON display message: "Heating".
After 2 minutes, "REFILL ERROR" did not appear.
After 2 minutes, display still showed "Heating".

Interpretation:
Connecting the heat sensor and grounding `LP` moved the board away from immediate refill error behavior and into heating state.
Grounding `LP` appears to satisfy the board level feedback enough to prevent REFILL ERROR.
The accepted level state changes the measured `LP` to `GND` voltage from the earlier 1.949 VAC / 0.002 VDC to near-zero voltage, suggesting the level probe path is being pulled/loaded differently when valid.
`EVL` at about 156 VAC should be treated as not-confirmed-active/phantom/leakage/reference-dependent unless verified across the actual load pair.
`PM` still measures near mains; because the pump motor is disconnected, this confirms a live measurement at the output/reference, not actual pump operation.
The heating baseline again shows many inactive or reference-dependent outputs around 155-164 VAC. For HIL design, these should not be treated as active commands unless they rise to full mains in the correct operating state or are confirmed with a load-safe detector.

Result:
Pass for clearing the previous refill timeout condition. Heat-sensor connection plus `LP` grounded satisfies enough startup conditions for the board to show heating instead of refill error.

Next evidence needed:
Measure heater command/output state from the safe control/output point identified on the board diagram.
Measure/limit the `LP` input current before using a permanent emulator; do not connect Arduino Mega directly to `LP`.
Confirm the physical TP/temperature probe pin pair from the harness before designing a temperature emulator. Current best candidate is pin 15 relative to pin 14 because it produced a plausible analog DC value while the board was in heating state.
Pin 18 appears to be a stable 5 V-level line relative to multiple real grounds; treat it as a likely supply/reference or separate sensor line until confirmed from connector/harness tracing.
The temperature/heater sensor pair behaves as a low-voltage DC circuit during heating; do not replace it with a simple fixed resistor/emulator until sensor type and resistance/voltage behavior are confirmed with power off.
The disconnected 195.8 kOhm reading is the cleaner sensor-identification value. The earlier 28.93 ohm reading was in-circuit and should not be used as the standalone sensor resistance.
Resistance decreases when warmed, so the temperature/heater sensor behaves like an NTC-style temperature probe.
Latest bench check confirms the `LP` grounded setup remains stable past the previous refill timeout and keeps the board in heating state.
```

### Disconnected Heater Element Resistance - 2026-08-27

```text
Purpose:
Record heater element resistance on a completely disconnected heater assembly before travel.

Power state:
Power OFF. Heater disconnected.

Terminal labels used:
Top row: T1, T2, T3.
Bottom row: B1, B2, B3.

Observed bridges:
T1, T2, and B1 are bridged/common.

Measured resistance:
T1 to B1 = 0.8 ohms.
T2 to B2 = 37.4 ohms.
T3 to B3 = 73.7 ohms.
T1 to T2 = 0.8 ohms.
T2 to T3 = 36.9 ohms.
T1 to T3 = 36.8 ohms.
B1 to B2 = 37.2 ohms.
B2 to B3 = 74.1 ohms.
B1 to B3 = 37.7 ohms.

Interpretation:
Near-0.8-ohm readings correspond to the bridged/common terminals.
Heater element paths appear around 37 ohms and 74 ohms depending on measured pair.
This identifies heater element resistance only; heater command/control measurement from the board is still missing.
```

### Installed Heater Wiring Explanation - 2026-08-27

```text
Purpose:
Record installed heater wire role explanation before measuring live voltage.

Reported wire roles:
Yellow = phase.
White = phase.
Red = phase.
Blue = neutral.

Expected while display shows "heating", not yet measured:
Yellow phase to Blue neutral = about 240 VAC.
White phase to Blue neutral = about 240 VAC.
Red phase to Blue neutral = about 240 VAC.

Interpretation:
The heater appears to use three phase feeds plus neutral.
The ~240 VAC values are expected values from wiring explanation, not measured values.
Actual heater voltage while heating is still missing.
For HIL, heater command sensing should still be isolated and preferably taken from a safe relay/contactor control point if available.
```

## First Demo Test Set

Use these tests for the first project demonstration:

1. `POWER_ON_001`
2. `G1_BREW_001`
3. `G2_BREW_001`
4. `G1_NO_FLOW_001`
5. `LEVEL_LOW_001`
6. `LEVEL_STUCK_LOW_001`
7. `HEATER_NO_RISE_001`

This set demonstrates the full project idea without needing every optional machine feature.

## Required Evidence For Each Test

| Evidence | Why It Matters |
|---|---|
| Test start/end timestamp | Allows reproducible logs. |
| Board output states | Shows what the real board commanded. |
| Simulated input states | Shows what the HIL system returned. |
| Fault mode | Proves whether the failure was injected or unexpected. |
| Expected vs actual result | Main input for AI diagnosis. |
| Source rule | Connects the test to manual behavior or measured project logic. |

## Pass/Fail Language

Use simple labels:

| Result | Meaning |
|---|---|
| Pass | Expected output and feedback behavior occurred. |
| Fail | Expected behavior did not occur and evidence is clear. |
| Needs review | Data is incomplete, noisy, or signal mapping is uncertain. |
| Unsafe to test | Required isolation or measurement is missing. |
