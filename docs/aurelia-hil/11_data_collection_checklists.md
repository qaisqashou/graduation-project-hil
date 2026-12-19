# Data Collection Checklists

**Pump follow-up.** For the [only reported board issue](10_test_scenarios_and_fault_injection.md#current-bench-status), record the detector LED and dashboard PM together with EV1, EV2, EVL and EVHW at idle, during operation and after demand ends. Include timestamps and the Aurelia display.

The tables below track photos and measurements. A missing photo or partial reading describes the evidence available for that setup.

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

Use this file during lab work. Do not rely on memory for connector names, voltage, or timing.

## Board Photo Checklist

| Photo | Required Detail | Done |
|---|---|---|
| Full board front | Entire PCB, straight angle, readable connector positions. | Yes |
| Full board back | Entire solder side, no glare. | No |
| Board sticker | Part number, revision, serial/date if present. | Yes: `04900714`, AVR4VIP-220V, Rel. 6.3 visible |
| Power input area | Fuse, switch input, transformer/supply, safety markings. | Partial |
| Low-voltage regulator area | Regulator numbers, capacitors, ground references. | Partial |
| Relay/contactor/triac area | Driver parts and load routing. | Partial |
| Every connector close-up | Printed labels and pin numbers if present. | No |
| Display/touchpad connectors | Ribbon cable orientation and labels. | No |
| Connector/harness reference | Wire colors, connector orientation, or reference harness if available. | No |
| Machine label | Model, voltage, serial, group count. | No |

## Measurement Checklist

| Measurement | Tool | Required Result | Done |
|---|---|---|---|
| Mains input voltage | Multimeter | Supply voltage and AC/DC confirmation. | Yes: `PWR1` to `PWR2` = 234.4 VAC |
| Low-voltage rails | Multimeter | 5 V, 12 V, 24 V, ground if present. | No |
| `PM` output inactive/active | Multimeter/scope with isolation | Voltage and timing. | Earlier machine readings: ready about 0.290 VAC, active about 236 VAC. The current bench report concerns the indicators. |
| `EV1` output inactive/active | Multimeter/scope with isolation | Voltage and timing. | Yes: ready about 0.065 VAC; active about 236 VAC |
| `EV2` output inactive/active | Multimeter/scope with isolation | Voltage and timing. | Yes: ready about 0.066 VAC; active about 235.8 VAC |
| `EVL` output inactive/active | Multimeter/scope with isolation | Voltage and timing. | Partly: expected refill active about 230-237 VAC; ready about 0.060 VAC |
| `EVHW` output inactive/active | Multimeter/scope with isolation | Voltage and timing. | Yes: ready about 0.040 VAC; active about 237 VAC |
| Heater control signal | Meter/scope on safe control side | Control voltage and active state. | Yes: pressure switch across terminals 228-237 VAC while heating, 0 VAC when ready |
| Board flowmeter input supply | Multimeter | Supply voltage expected by flowmeter emulator. | Yes: pin 27 shared supply; pulses measured against pins 26 and 23 |
| Flowmeter emulator pulse behavior | Oscilloscope/logic analyzer with protection | Pulse voltage, polarity, frequency accepted by board input. | Partly: real flow pulses measured as 5-10 VDC changing on pin 27-to-26 and pin 27-to-23 |
| Level-probe input behavior | Meter/scope with caution | Board expected low/full signal type and normal states. | Yes: LP open starts refill; LP pin 13 to GND pin 14 accepted as full |
| Pressure-feedback input behavior | Meter/scope | Switch state or analog range expected by board. | Yes: pressostat/pressure-switch behavior measured |
| Touchpad button signal | Meter/scope | Active state and wiring type. | Yes: verified 20-pin matrix pairs for Group 1, Group 2, and Hot Water |

## Connector Map Checklist

For each connector, record:

| Field | Example |
|---|---|
| Connector name | `CN1`, `J2`, printed label, or temporary photo label. |
| Pin count | Number of pins. |
| Pin numbering direction | Left-to-right, top-to-bottom, keyed side. |
| Wire colors | One row per pin. |
| Board-facing function | Pump command, valve command, flowmeter input, level input, display, etc. |
| Direction | Output, input, power, communication, unknown. |
| Voltage class | Logic, low-voltage DC, mains AC, unknown. |
| Isolation plan | Required circuit before MCU connection. |

## AI Knowledge Checklist

| Data | Where To Store |
|---|---|
| Confirmed machine specs | [01_machine_profile.md](01_machine_profile.md) |
| Source PDF notes | [02_source_documents.md](02_source_documents.md) |
| Electrical symbol list | [03_electrical_symbols_and_parts.md](03_electrical_symbols_and_parts.md) |
| Board verification notes | [04_control_board_04900714.md](04_control_board_04900714.md) |
| Signal measurements | [05_signal_mapping_and_measurement.md](05_signal_mapping_and_measurement.md) |
| Interface circuit decisions | [06_hil_interface_and_safety.md](06_hil_interface_and_safety.md) |
| Simulation behavior | [07_simulation_model.md](07_simulation_model.md) |
| Troubleshooting rules | [09_troubleshooting_rules.md](09_troubleshooting_rules.md) |
| Test cases and results | [10_test_scenarios_and_fault_injection.md](10_test_scenarios_and_fault_injection.md) |

## Evidence for reproduction and reporting

| Record | Priority | Purpose |
|---|---|---|
| Final connector photos and wire-color labels | High | Needed to rebuild wiring correctly after travel. |
| Final isolation schematic | High | Keep the isolation details with the [wiring map](20_current_wiring_map.md) for rebuilds. |
| Optional steam/service button mapping | Low | Not required for first scope if only Group 1, Group 2, and Hot Water are simulated. |
| Board component markings | Medium | Helps component-level troubleshooting. |
| Test logs | High | Required for AI diagnosis. |
| AI rule validation | Medium | Required before final project claims. |

## Lab Session Notes

These entries preserve the observations and next steps as recorded in August 2026.

### 2026-08-26 Power-On Observation

```text
Board code observed:
04900714

Harness:
Original machine harness/display connected as-is.

Power condition:
Powered on. No Arduino Mega, laptop, or HIL interface connected.

Measurements completed:
PWR1 to PWR2: 234.4 VAC.
`EVL` pin 6 to Neutral during first 30 seconds of refill attempt: 234.4 VAC.
`PM` pin 5 to Neutral during first 30 seconds of refill attempt: 234.4 VAC.
Before REFILL ERROR, output pins to Neutral: pin 1 `EV1` 166.0 VAC; pin 2 `EV2` 164.6 VAC; pin 3 `EV3` 160.0 VAC; pin 4 `EV4` 161.0 VAC; pin 5 `PM` 234.4 VAC; pin 6 `EVL` 234.4 VAC; pin 7 `EVHW` 159.2 VAC; pin 8 `EVC` 234.4 VAC; pin 10 `ON/OFF` 0.040 VAC; pin 12 `EVV` 163.3 VAC.
`EVL` pin 6 to Neutral during refill/refill-error condition: 155.4 VAC.
`PM` pin 5 to Neutral during refill/refill-error condition: 233.7 VAC.
After REFILL ERROR, `EVL` pin 6 to Neutral: 155.5 VAC.
After REFILL ERROR, `PM` pin 5 to Neutral: 234.4 VAC.
During REFILL ERROR, output pins to Neutral: pin 1 `EV1` 165.8 VAC; pin 2 `EV2` 164.2 VAC; pin 3 `EV3` 162.0 VAC; pin 4 `EV4` 161.6 VAC; pin 5 `PM` 233.7 VAC; pin 6 `EVL` 156.2 VAC; pin 7 `EVHW` 159.7 VAC; pin 8 `EVC` 158.0 VAC; pin 10 `ON/OFF` 0.040 VAC; pin 12 `EVV` 163.0 VAC.
After pressing RESET, screen turned off and no buzzer sound was heard.
After pressing RESET, `EVL` pin 6 to Neutral: 155.8 VAC.
After pressing RESET, `PM` pin 5 to Neutral: 234.9 VAC.
After pressing RESET again, screen turned on like a restart/power-cycle; no immediate error; REFILL ERROR returned after a couple of minutes.
Time from turn-on/startup until REFILL ERROR: 01.32.17 as reported, interpreted as approximately 1 minute 32 seconds.
Before REFILL ERROR, Group 1 pressed briefly: `EV1` pin 1 to Neutral 234 VAC; `PM` pin 5 to Neutral 233.5 VAC; display showed `DOSER ERR. G.1` and `BOIL. PROBE V.C.`
Before REFILL ERROR, one Group 2 button pressed briefly: `EV2` pin 2 to Neutral 234.8 VAC; `PM` pin 5 to Neutral 234.6 VAC; display showed `DOSER ERR. G.2` and `BOIL. PROBE N.C.`
`LP` pin 13 to `GND` pin 14: 1.949 VAC and 0.002 VDC.
`DOS1` to `GND1`: 11.43 VDC and 0.010 VAC.
`DOS2` to `GND2`: 11.43 VDC and 0.010 VAC.
During Group 1 command, `DOS1` to `GND1`: 11.43 VDC.
During Group 2 command, `DOS2` to `GND2`: 11.43 VDC.
Pin 27 `+12` to pin 25 `GND1`: 12.11 VDC.
Pin 27 `+12` to pin 22 `GND2`: 12.11 VDC.
After connecting original heat sensor and manually connecting `LP` pin 13 to ground, display showed `heating`; `EVL` pin 6 during startup measured 156.1 VAC; `PM` pin 5 during startup measured 233.3 VAC. Water level sensor was not connected for this test.
After waiting longer than 01:32.17, REFILL ERROR did not appear; display after 2 minutes still showed `heating`.
During standby/heating state with no refill error, output pins to Neutral: pin 1 `EV1` 164.3 VAC; pin 2 `EV2` 163.2 VAC; pin 3 `EV3` 160.0 VAC; pin 4 `EV4` 160.1 VAC; pin 5 `PM` 232.5 VAC; pin 6 `EVL` 155.2 VAC; pin 7 `EVHW` 158.2 VAC; pin 8 `EVC` 159.3 VAC; pin 10 `ON/OFF` 233.2 VAC; pin 12 `EVV` 164.1 VAC.
With display showing `heating`, `LP` pin 13 to `GND` pin 14 measured 0.007 VAC and 0.001 VDC.
With display showing `heating`, `TP` pin 15 to `GND` pin 14 measured 0.660 VDC and 0.010 VAC.
With display showing `heating`, pin 18 to pin 16 measured 5.09 VDC and 0.010 VAC; pin 16 is empty on the physical board/harness, so this reference is not confirmed.
Pin 18 to pin 14 `GND`: 5.090 VDC and 0.010 VAC.
Pin 18 to pin 22 `GND2`: 5.090 VDC and 0.010 VAC.
Pin 18 to pin 25 `GND1`: 5.090 VDC and 0.010 VAC.
Temperature/heater sensor wiring observed: blue wire to pin 18, brown wire to pin 15.
Temperature/heater sensor pair pin 18 blue wire to pin 15 brown wire measured 4.416 VDC and 0.010 VAC while display showed `heating`.
With power OFF and machine unplugged while still connected to the board, temperature/heater sensor pair resistance measured 28.93 ohms between pin 18 blue wire and pin 15 brown wire; this is an in-circuit reading.
With the sensor disconnected from the board, the sensor measured 195.8 kOhms between the blue and brown wires.
During a later disconnected resistance check, the sensor measured around 181 kOhms before hand warming; after 30 seconds hand warming it measured 166.5 kOhms; after 60 seconds hand warming it measured 163.5 kOhms.
During heating state, Group 1 pressed: `EV1` pin 1 to Neutral 233.7 VAC; `PM` pin 5 to Neutral 233.6 VAC; display showed `DOSER ERR. GR.1 HEATING`.
During heating state, Group 2 pressed: `EV2` pin 2 to Neutral 233.3 VAC; `PM` pin 5 to Neutral 233.5 VAC; display showed `DOSER ERR. GR.2 HEATING`.

Signals confirmed:
Display powers on and shows machine messages.
During refill attempt, board commands `EVL` and `PM` at mains voltage.
Group 1 command drives `EV1` at mains voltage.
Group 2 command drives `EV2` at mains voltage.
With original heat sensor connected and `LP` grounded, display entered heating state; Group 1 and Group 2 still drive `EV1`/`EV2` and `PM` at mains voltage.
`LP` level probe input shows AC-like behavior, not normal DC logic.
`DOS1` and `DOS2` show low-voltage DC behavior, likely idle-high around 12 V and unchanged when no flowmeter pulses are present. Pin 27 provides about 12.11 VDC relative to both `GND1` and `GND2`.
Connecting the original heat sensor and grounding `LP` appears to clear the immediate refill-error path and allows the board to enter heating state.
REFILL ERROR stayed absent beyond the previous timeout once `LP` was grounded.
Accepted/valid level state measured near-zero at `LP` pin 13 to `GND` pin 14.
Temperature/probe candidate pin 15 to pin 14 measured as a low-voltage analog-like DC signal during heating.
Pin 18 behaves as a stable 5 V-level line relative to multiple grounds; exact function still needs connector/harness tracing.
Temperature/heater sensor pair behaves as a low-voltage DC circuit during heating.
Temperature/heater sensor measured 195.8 kOhms when disconnected from the board; exact sensor type still needs confirmation before emulation.
Temperature/heater sensor resistance decreases when warmed, consistent with NTC behavior.
Disconnected heater element resistance map collected: T1/B1 0.8 ohms; T2/B2 37.4 ohms; T3/B3 73.7 ohms; T1/T2 0.8 ohms; T2/T3 36.9 ohms; T1/T3 36.8 ohms; B1/B2 37.2 ohms; B2/B3 74.1 ohms; B1/B3 37.7 ohms. T1, T2, and B1 are bridged/common.
Installed heater wiring explanation: yellow, white, and red are phase wires; blue is neutral. Expected phase-to-neutral voltage while heating is about 240 VAC, but this has not been measured yet.
Latest 2026-08-27 bench check with heat sensor connected and `LP` grounded: power-on display showed `Heating`; after 2 minutes REFILL ERROR did not appear; display still showed `Heating`.
After REFILL ERROR and after RESET, `PM` still measured at mains voltage with pump motor disconnected; this requires confirmation with a load-safe indicator or isolated AC sensing circuit.

Observed messages:
BOIL. PROBE V.C.
DEAD BATTERY.
REFILL ERROR after a couple of minutes.

Interpretation:
Board/display startup is confirmed. Refill error likely points to boiler level/fill feedback not being restored in the current test condition.
Repeated delayed refill error after reset supports the need to emulate or restore `LP` level feedback for the HIL refill loop.
The `LP` emulator must report full before the refill timeout during normal tests.

Next session tasks:
Re-measure `EVL` and `PM` before refill timeout and after refill error.
Record exact time to refill error.
Measure output pins 1-12 in standby/error state.
```

## Lab Session Notes Template

```text
Date:
People:
Board code observed (`04900714`, `04900714.T`, or other):
Machine label:
Power condition:
Measurements completed:
Signals confirmed:
Signals still unknown:
Problems:
Next session tasks:
Photos added:
Files updated:
```



