# HIL Interface And Safety

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**


## Emulator Connection and Virtual Interface

The [expanded scope](../project/TWO_SEMESTER_SCOPE.md) adds a generated controller as an alternative test subject in semester 1. Run it on separate execution hardware and define an I/O adapter for both the incoming sensor/button signals and outgoing board commands. Select one controller for a run; do not join real-board and emulator outputs.

The existing AC detectors expect their rated input signals. Low-voltage GPIO cannot directly substitute for those inputs. Define a compatible adapter or documented low-voltage test boundary before connection. If a detector stage is bypassed, identify it as untested. This scope addition does not authorize new wiring or change the [canonical map](20_current_wiring_map.md).

Semester 2's virtual interface is software for signal mappings, communication and relevant delays. It does not provide electrical isolation or prove the physical interface safe. The HIL firmware device and emulator execution device have distinct roles; their arrangement remains a design decision.


## Architecture

The HIL rig uses the `04900714` main control board as the only real espresso-machine hardware. Everything normally connected around the board is simulated or electrically emulated.

| Layer | Role |
|---|---|
| Real control board | Original Nuova Simonelli `04900714` board under test. |
| Protection and signal-conditioning hardware | Isolates dangerous voltages and converts board signals to safe logic. |
| Input emulator hardware | Emulates flowmeters, level probe, pressure/temperature feedback, and button/touchpad states. |
| Arduino Mega | Reads isolated board outputs and generates simulated board inputs. |
| PC or Raspberry Pi | Runs the virtual machine simulation, logs, dashboard, and AI assistant. |
| AI assistant | Uses documents, measured data, logs, and rules to explain faults. |

## What Is Real Versus Simulated

| Item | HIL Status | Note |
|---|---|---|
| `04900714` main board | Real physical hardware | Main hardware under test. |
| Pump motor `PM` | Simulated load | Read the board pump command through isolation; do not require a real pump. |
| Group valves `EV1`, `EV2` | Simulated loads | Read valve commands through isolation; virtual flow starts in software. |
| Boiler fill valve `EVL` | Simulated load | Read fill command through isolation; virtual boiler level changes in software. |
| Heater `HE` | Simulated load | Sense only a safe command/control point; do not connect a real heater. |
| Flowmeters | Emulated board inputs | Arduino Mega generates compatible pulses after voltage and polarity are measured. |
| Level probe `LP` | Emulated board input | Use relay/resistor/conductivity emulator after board input behavior is measured. |
| Pressure feedback | Emulated board input | Use relay contact for pressostat-style input or analog emulator for transducer-style input. |
| Temperature feedback `TP` | Emulated board input if required | Use resistor network, digital potentiometer, PWM filter, or DAC only after identifying the expected sensor type. |
| Buttons/touchpad | Emulated board input | Use isolated contact emulation or a dedicated button-emulator circuit; no real touchpad is required. |

## Safety Principles

| Rule | Meaning |
|---|---|
| Unknown equals unsafe. | Treat every connector as unsafe until measured and documented. |
| Do not connect mains to MCU hardware. | No 208-240 V or 230 V path may go directly to Arduino Mega, USB, Raspberry Pi, or laptop. |
| The real board does not mean real loads. | Do not connect real pump, valves, heater, boiler, water path, or sensors for the first HIL prototype. |
| Prefer isolation. | Optocouplers, isolated sensing modules, relays, isolated DC/DC, or proper industrial input modules should separate board power from MCU logic. |
| Sense control side where possible. | For heater and relay paths, read low-voltage command/control signals instead of high-current load terminals. |
| One signal at a time. | Bring up the HIL interface slowly, starting with one brew loop. |
| Log every test state. | AI troubleshooting needs expected state, actual state, and time history. |

## Reading Board Outputs

| Board Output Type | Safer Read Strategy | Notes |
|---|---|---|
| Low-voltage DC logic | Divider plus protection, or optocoupler if grounds are uncertain. | Only if voltage and ground are verified. |
| 12 V or 24 V DC command/output | Optocoupler or isolated digital input module. | Choose resistor/current based on measured voltage. |
| 208-240 V / 230 V AC load command/output | Rated AC optocoupler module or isolated AC sensing module. | Treat as dangerous even when no real load is connected. |
| Relay/contactor command state | Prefer sensing relay coil/control signal. | Avoid heater load terminals. |
| Unknown waveform | Oscilloscope or meter first, through safe probe/isolation. | Do not connect logic analyzer directly. |

## Simulating Board Inputs

| Board Input Type | Possible Emulation | Verification Needed |
|---|---|---|
| Simple switch input | Dry relay contact or optocoupler transistor. | Active state, pull-up voltage, current. |
| Flowmeter pulse input | Group 1 uses an isolated LCA710 switch. | Supply voltage, expected pulse rate, pulse polarity. |
| Level probe | Relay/resistor/conductivity emulator. | Probe excitation type and wet/dry behavior expected by the board. |
| Pressostat switch | Dry relay contact. | Normally open/closed state and voltage. |
| Pressure transducer | DAC, filtered PWM, or sensor emulator circuit. | Voltage range, impedance, transfer curve. |
| Temperature probe | Precision resistor network or digital potentiometer. | Sensor type, curve, fault limits. |
| Touchpad buttons | Isolated contact emulation or dedicated button-emulator circuit. | Matrix wiring and scanning behavior. |

## Selected Controller: Arduino Mega

The project will use an Arduino Mega as the HIL interface controller.

| Selected Board | Reason | Cautions |
|---|---|---|
| Arduino Mega | Many GPIO pins, simple 5 V logic, enough channels for relays, isolated flow outputs, and isolated AC detector inputs. | Needs isolation and may need level shifting; it is not protected by itself. |

The Arduino Mega acts only as the protected interface between the real control board and the dashboard/simulation software. It must not be connected directly to unknown board pins or any 208-240 V / 230 V circuit.

## First prototype loop

The two-group bench is in use. See the [current bench status](10_test_scenarios_and_fault_injection.md#current-bench-status) for the pump indication. The following steps describe the original integration sequence and retain the safety checks for a rebuild.

1. Use a safe button emulator to start Group 1.
2. Read isolated `EV1` and `PM` command states from the board.
3. When both are active, the simulation marks Group 1 virtual water flow as active.
4. Generate safe flowmeter pulses back to the board.
5. Log whether the board stops delivery normally.
6. Repeat for Group 2 after Group 1 is stable.
7. Add `LP` level emulation, `EVL` command sensing, and pressure/heater behavior after the brew loop works.

## Minimum Hardware Blocks

| Block | Purpose |
|---|---|
| Isolated output-sense board | Reads `PM`, `EV1`, `EV2`, `EVL`, and heater-command state safely. |
| Pulse generator channels | Send flowmeter pulses to board inputs. |
| Level probe emulator | Switches between boiler low and full states. |
| Pressure or pressostat emulator | Gives board a safe pressure feedback state. |
| Temperature emulator, if needed | Gives board a safe temperature feedback value. |
| Button/touchpad emulator | Starts tests without needing the full machine panel, if practical. |
| Emergency disconnect | Allows power removal without touching live wiring. |
| Enclosure and labels | Prevents accidental contact and wiring mistakes. |

## Documentation Required Before Wiring

| Required Item | File To Update |
|---|---|
| Connector pin map | [05_signal_mapping_and_measurement.md](05_signal_mapping_and_measurement.md) |
| Isolation circuit for each board output | This file and schematic file when created |
| Emulator circuit for each board input | This file and schematic file when created |
| Measured voltage table | [05_signal_mapping_and_measurement.md](05_signal_mapping_and_measurement.md) |
| Test logs | [08_ai_knowledge_base.md](08_ai_knowledge_base.md) |
| Fault cases | [10_test_scenarios_and_fault_injection.md](10_test_scenarios_and_fault_injection.md) |
