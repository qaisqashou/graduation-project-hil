# Troubleshooting Rules

**Current issue.** [Pump indication stays ON](10_test_scenarios_and_fault_injection.md#current-bench-status). The other rules below cover past symptoms and fault-injection scenarios.

These rules combine manual behavior with project HIL logic. Treat them as working rules until physical measurements and real tests confirm them.

## Manual-Based Function Messages

| Message / Symptom | Manual Cause Summary | Manual Effect Summary | HIL Evidence To Check | AI Rule |
|---|---|---|---|---|
| Diagnosis of error | Faults inside control unit EPROM during diagnosis. | Machine will not heat and functions are blocked. | Startup state, display message, no normal output activity. | Suspect control unit memory/firmware or board fault; power-cycle only after safe checks. |
| Doser error | Expected feedback missing in the first three seconds. | Delivery may continue to the time limit. | Check EV1 or EV2, PM and the first flow command. | Check for an injected no-flow fault and whether pulses reach the selected input. |
| Delivery error | Programmed dose incomplete at 120 seconds. | The group indicator and continuous key flash. | Compare the flow rate and keepalives throughout delivery. | If pulses stop after about three seconds, check dashboard renewal and telemetry freshness. |
| Level error | Water level is not restored after the manual timeout conditions. | Pump/heater/functions may be stopped depending on version. | `LP` remains low; `EVL` and pump behavior; timeout. | Check level probe, level valve, pump, water supply, and level-emulator wiring. |
| Pressure error / high temperature | Manual describes machine temperature higher than 130 C. | Display flashes and heater/resistor is deactivated; safety thermostat may need qualified service. | Heater command, pressure/temp feedback, thermostat state. | Check heater control, pressure/temperature feedback, safety thermostat, relay/contactor. |
| Fine grinding | Delivery time is much longer than set values. | Display/key indication, dose timing abnormal. | Flow pulses too slow during brew. | In HIL, simulate low flow rate and verify AI explains slow flow/grind equivalent. |
| Coarse grinding | Delivery time is much shorter than set values. | Display/key indication, dose timing abnormal. | Flow pulses too fast during brew. | In HIL, simulate high flow rate and verify AI explains fast flow/grind equivalent. |
| Overcurrent error | Incorrect electrical input caused by malfunction in one of the machine loads. | Display flashes; pump switches off; heating element and all functions disabled. | Load output fault state, shutdown behavior, overcurrent message. | Suspect shorted load, valve, pump, heater circuit, relay/driver, or wiring fault. Do not bypass protection. |

## Project Output Fault Rules

| Fault | Evidence | Likely Causes | Safe Checks |
|---|---|---|---|
| Board has no power | No display, no low-voltage rails, no output activity. | Main switch `MS`, fuse, power input, transformer/supply, regulator, board fault. | Verify supply safely, inspect fuse/switch, measure isolated low-voltage rails. |
| PM stays ON | The dashboard and the AC detector LED stay ON after pump demand should end. | Cause unknown. The LED and dashboard share a detector channel. | Compare fresh PM with EV1, EV2, EVL and EVHW before, during and after the operation. Record whether both indicators clear. |
| Pump does not run | Brew or fill expected, but `PM` output not detected. | Pump output driver, relay/triac, pump motor, wiring, board logic, pressure/level condition blocking pump. | Confirm test state, measure output with isolation, check pump path and interlocks. |
| Group 1 valve does not open | Group 1 command active, `EV1` output missing. | `EV1` driver, valve coil, connector, wrong pin mapping, board fault. | Verify touchpad command, measure `EV1` output, inspect connector and coil. |
| Group 2 valve does not open | Group 2 command active, `EV2` output missing. | `EV2` driver, valve coil, connector, wrong pin mapping, board fault. | Same as Group 1 with `EV2`. |
| Flow/doser fault | Pump and valve active, no flowmeter pulses counted. | Flowmeter, pulse input, water path, pump, valve, wiring, simulation pulse generator. | Confirm pulse voltage/frequency, check simulated pulse log, isolate flowmeter channel. |
| Level fault | Level remains low while fill should happen. | `LP`, `EVL`, pump, water supply, level emulator, wiring. | Verify `EVL` output, pump output, and level feedback transition. |
| Heater/pressure fault | Heater command active but pressure/temp does not rise. | Heater element, relay/contactor, safety thermostat, pressure sensor, pressostat, emulator. | Sense safe control-side signal, check pressure feedback path, do not probe heater load directly. |
| Display/touchpad fault | Board works but display/buttons do not respond. | Touchpad board, display board, ribbon cable, low-voltage supply, communication line. | Check cables and low-voltage supply; keep optional for first HIL version. |

## AI Diagnosis Priority

When multiple faults are possible, the AI should order checks like this:

1. Safety and power state.
2. Exact test state and expected behavior.
3. Output detected or not detected.
4. Feedback signal present or missing.
5. Connector/pin mapping correctness.
6. Component or board-level fault.

## Unsafe Suggestions To Avoid

| Do Not Suggest | Safer Alternative |
|---|---|
| Connect valve output directly to Arduino. | Use an isolated input circuit rated for measured voltage. |
| Probe heater load with USB logic analyzer. | Sense relay/contactor control side through isolation. |
| Short level probe wires without knowing excitation type. | Measure probe behavior first, then emulate with correct circuit. |
| Replace the control board before checking wiring and signals. | Compare expected and actual signals first. |
| Assume `04900714` pinout from another board photo or related variant. | Verify actual connector labels and measurements on the selected physical board. |


> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**
