# ECB-HIL-AI Project Overview and Scope

**Group 1 Single - 17 December 2026.** The operator reports normal simulated water flow through the LCA710 interface and automatic closure after about five seconds. The Aurelia display stayed clear of doser and delivery errors. [Bench result](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result)

> Wiring authority: [Canonical HIL wiring map](../aurelia-hil/20_current_wiring_map.md). Use this map for current relay channel numbering, flowmeter signal pairs and external 5 V power; earlier architecture descriptions are background.

> Scope updated 13 October 2026: [Two-semester scope, schedule and acceptance targets](TWO_SEMESTER_SCOPE.md). The new emulator and virtual-interface capabilities below are planned work.

## Project Title

**ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

Case study: **Nuova Simonelli Aurelia commercial espresso machine control board**

Target board: **Nuova Simonelli Aurelia Plus main electronic unit `04900714 / 8NS00714`**

Team: Qais Qashou, Muhammad Pasa, and new team members

Supervisor: Doc. Dr. Yakup Genc

## Purpose Of This Document

This file is written for new teammates joining the graduation project. It explains what the project is, what problem it solves, what is inside the project scope, what is outside the first prototype, and what work still needs to be done.

After reading this file, a new teammate should understand:

- The main idea of the project.
- The hardware and software parts.
- The safety limits.
- The first prototype goal.
- The expected final deliverables.
- Where to find the detailed documentation.

## Short Summary

The project builds a safe testing and troubleshooting platform for an espresso machine control board.

Normally, testing this kind of board requires the complete real machine: boiler, heater, pump, valves, sensors, buttons, water path, and high-voltage wiring. That is expensive, hard to move, and risky.

Our project keeps only the **real control board** and replaces the rest of the espresso machine with:

- A protected hardware interface.
- An Arduino or ESP32.
- A software simulation of the espresso machine.
- A web or dashboard interface.
- An AI troubleshooting assistant that reads project data and test logs.
- AI-generated board-emulation code validated against measured behavior.
- A physical emulator adapter in semester 1, followed by a virtual interface and another-board demonstration in semester 2.

This approach is called **Hardware-in-the-Loop (HIL)**. The real hardware stays in the test loop, but the dangerous or unavailable physical machine parts are simulated.

## Problem The Project Solves

Electronic control boards are used in coffee machines, washing machines, heating systems, elevators, motor controllers, and many other systems. Testing them usually needs the full physical machine.

For this project, the full espresso machine includes:

- 230 V AC outputs.
- High-power heater.
- Pump motor.
- Solenoid valves.
- Boiler and water pressure.
- Flowmeters.
- Temperature and level sensors.
- Front button panels and display.

Testing directly on the full machine creates problems:

- Safety risks from high voltage, heat, and pressurized water.
- More difficult debugging because many physical components are involved.
- Need for the machine to be available all the time.
- Harder repeatable testing.
- Manual troubleshooting depends heavily on technician experience.

The project solves this by creating a controlled HIL environment where the board can be tested using simulated machine behavior and recorded test logs.

## Main Objective

The main objective is to develop an **AI-assisted HIL platform** that can:

1. Connect safely to the real Nuova Simonelli Aurelia control board.
2. Read board output commands through isolation circuits.
3. Send simulated sensor and button inputs back to the board.
4. Run virtual espresso machine scenarios.
5. Record expected and actual behavior.
6. Detect mismatches or failures.
7. Use AI to help explain possible causes and troubleshooting steps.
8. Generate runnable code for selected board behaviors and test it through the physical safe interface.
9. Virtualize the interface and apply the generation/validation method to another board using its own data.

## Target Hardware

The selected board is:

```text
Nuova Simonelli Aurelia Plus Main Electronic Unit
Part number: 04900714 / 8NS00714
```

The project focuses on **2-group espresso machine behavior** for the first prototype, even though the selected board may support more groups.

The main control board is the only original espresso-machine component required for the HIL loop. Arduino, protected circuits and the host are physical test equipment. The machine components are simulated or emulated. A generated board emulator is an alternative test subject, not another machine model.

## Two-Semester Scope and Architecture

| Semester | Scope |
|---|---|
| 1 | Original real-board HIL system, fault tests, logs and AI troubleshooting, plus AI-generated board emulation connected through a physical I/O adapter |
| 2 | Virtual interface, fully virtual testing and demonstration on one additional board with its own data and matching environment |

```text
Semester 1:
Real board OR emulator on separate hardware + suitable I/O adapter
                   <-> Physical safe interface (Arduino + protected circuits)
                   <-> Virtual espresso machine / dashboard / logger

Semester 2:
Generated board emulator <-> Virtual interface <-> Matching virtual machine / dashboard

Measured board traces + documents -> AI code generation -> Emulator -> Independent tests
Test logs + documents -> AI troubleshooting -> Explanation to tester
```

The board emulator reproduces selected controller decisions and timing; it does not recover original firmware. The virtual interface models signal mappings, messages and relevant delays, not physical electrical isolation.

Software alone cannot replace board-side electrical signals. Specify both directions of the physical adapter and its tested boundary. Low-voltage GPIO is not a direct substitute for an AC detector input. Report any bypassed hardware stage. The HIL Arduino and emulator execution device have separate roles.

See the [shared scope](TWO_SEMESTER_SCOPE.md) for required deliverables, data separation, timing comparisons, the first-semester schedule and proposed success targets. Start with Group 1 and extend measured coverage; the current Mega sketch supports both groups and hot water.

## Main System Parts

### 1. Real Control Board

The real `04900714 / 8NS00714` board is the hardware under test.

It produces output commands such as:

- Pump command `PM`.
- Group 1 valve command `EV1`.
- Group 2 valve command `EV2`.
- Boiler fill valve command `EVL`.
- Heater or pressure/heating demand signal.
- Optional hot water valve `EVHW`.
- Optional cup warmer output `EVC`.

It expects inputs such as:

- Group 1 and Group 2 button presses.
- Flowmeter pulses.
- Water level signal `LP`.
- Temperature sensor feedback.
- Pressure or heating feedback.
- Machine state signals.

### 2. Protected Hardware Interface

The hardware interface protects the Arduino/ESP32 and computer from unsafe board signals.

Examples of interface components:

- Relay modules for button/contact simulation.
- Relay contacts plus resistors for simple temperature states.
- LCA710 isolated solid-state relay for Group 1 flowmeter pulses.
- Rated 220/230 VAC input detector modules for AC output detection.
- Resistor networks, DAC modules, or filtered PWM only if the signal type is measured and safe.

Important rule:

```text
Never connect Arduino, ESP32, Raspberry Pi, USB, or laptop directly to 230 V signals or unknown board pins.
```

### 3. Arduino Or ESP32 Firmware

The Arduino/ESP32 acts as the real-time bridge between the board and the software simulation.

It should:

- Turn relays on and off to simulate button presses.
- Generate flowmeter pulses through isolated outputs.
- Simulate level and temperature states through safe circuits.
- Read isolated AC detector outputs for pump, valves, and heater demand.
- Send signal states and events to the computer.
- Receive commands from the simulation dashboard.

### 4. Software Simulation

The simulation represents the espresso machine behavior.

Examples:

- If the board activates `EV1` and `PM`, the simulation starts a Group 1 brewing state.
- If Group 1 is brewing, the simulation sends flowmeter pulses back to the board.
- If the water level is low, the board should request filling using `EVL`.
- If temperature is cold, the board should request heating.
- If a fault is injected, the simulation changes feedback behavior and logs the result.

The serial dashboard is in `hil-dashboard/src/`. The original standalone simulator is in:

```text
other-projects/prototypes/simulator-original/
```

### 5. Test Logger

Every test should record:

- Test ID.
- Timestamp.
- Machine state.
- Expected board outputs.
- Actual board outputs.
- Simulated inputs sent to the board.
- Fault mode, if any.
- Pass, fail, needs review, or unsafe to test.
- AI diagnosis or explanation.

### 6. AI Troubleshooting Assistant

The AI assistant should use project evidence, not guesses.

It should read from:

- Manuals.
- Electrical diagrams.
- Board photos.
- Measured voltages.
- Signal maps.
- Test logs.
- Troubleshooting rules.

The AI should help answer questions like:

- Why did Group 1 show a doser error?
- Why did the board request refill?
- Which signal mismatch happened during a failed test?
- What safe check should be done next?
- Is this fact measured, from a PDF, or still only an assumption?

### 7. AI Board Emulator and Virtual Interface

In semester 1, generate runnable code from board signal definitions and measured traces. Retain prompts, versions and manual corrections, execute the emulator on separate hardware and connect it to the physical interface through a suitable adapter. Compare event sequences and timing using independent recordings.

In semester 2, implement the virtual interface and reuse the tests without the physical rig. Adapt another board using its own signal profile, measured data and matching environment. These are planned deliverables, not completed features.

## First Prototype Scope

The first prototype must be realistic and safe. It should focus on a small number of useful signals instead of trying to emulate the entire espresso machine.

### Included In The First Prototype

The first prototype should include:

- Real `04900714 / 8NS00714` control board.
- Arduino or ESP32 interface.
- Safe isolated sensing of:
  - `EV1` Group 1 valve command.
  - `EV2` Group 2 valve command.
  - `PM` pump command.
  - `EVL` boiler fill valve command.
  - Heater or pressure/heating demand, if safely measured.
- Emulation of:
  - Group 1 button presses.
  - Group 2 button presses.
  - Group 1 flowmeter pulses.
  - Group 2 flowmeter pulses.
  - Water level low/full state.
  - Basic temperature cold/hot/missing state.
- Software simulation for:
  - Group 1 brew.
  - Group 2 brew.
  - No-flow fault.
  - Boiler refill behavior.
  - Basic heating behavior.
- Test logging.
- AI troubleshooting explanation based on logs and project rules.

### Additional Semester 1 Deliverables

- AI-generated emulator for selected brew, flow and level behaviors.
- Separate execution hardware and documented physical I/O adapter.
- Event traces and a generation/tuning versus validation data split.
- Independent comparisons with real-board sequences and predeclared timing limits.

The first working brew loop is an intermediate milestone, not the complete semester 1 deliverable. The virtual interface and another-board demonstration belong to semester 2.

### Not Included In The First Prototype

These are outside the first prototype unless the supervisor asks for them later:

- Full display emulation.
- Full 3-group or 4-group machine behavior.
- Real pump, heater, valves, boiler, or water path.
- Direct high-voltage load driving.
- Commercial enclosure.
- Complete automatic repair diagnosis.
- Deep thermodynamic model of the boiler.
- Unknown signals that have not been measured.
- Service/programming button emulation, unless needed for the demo.

## Minimum Demo Goal

The minimum strong demo should show at least one complete HIL loop.

Example Group 1 brew demo:

1. User starts a Group 1 brew test from the software.
2. Arduino closes the relay pair that simulates the Group 1 button.
3. The real board activates `EV1` and `PM`.
4. AC detector modules safely report those outputs to the Arduino.
5. The software simulation enters Group 1 brewing mode.
6. Arduino generates Group 1 flowmeter pulses through the LCA710.
7. The board receives the pulses and continues or stops brewing normally.
8. The test logger records expected behavior and actual behavior.
9. The AI assistant explains the result.

After the real-board loop works, repeat normal and fault scenarios with the generated emulator through the physical adapter. Show independent comparison results and AI evidence.

The first demo test set should include:

- `POWER_ON_001`
- `G1_BREW_001`
- `G2_BREW_001`
- `G1_NO_FLOW_001`
- `LEVEL_LOW_001`
- `LEVEL_STUCK_LOW_001`
- `HEATER_NO_RISE_001`

## Current Measured And Known Facts

These facts are already documented in the project files:

- Physical board photos confirm board code `04900714`.
- `EV1` becomes active around 230 V AC during Group 1 command.
- `EV2` becomes active around 230 V AC during Group 2 command.
- `PM` pump command has been observed around 230 V AC.
- `EVL` refill valve command has been observed active during refill attempt.
- Missing flowmeter feedback can produce doser errors for Group 1 or Group 2.
- `LP` grounded to `GND` can satisfy level state enough to avoid refill error.
- The temperature sensor behaves like an NTC sensor: resistance decreases when warmed.
- Flowmeter/doser area uses low-voltage DC behavior around 10.5-12 V based on measurements.
- The button panel uses a 20-pin flat cable with verified button pairs for Group 1, Group 2, and hot water.

Important: measured facts should always be treated as stronger than assumptions from PDFs.

## Safety Rules

Safety is a core part of the project, not an optional detail.

Rules:

1. Do not connect Arduino, ESP32, Raspberry Pi, USB, or laptop directly to 230 V outputs.
2. Do not connect unknown board pins to microcontroller pins.
3. Measure voltage, polarity, and signal type before designing an interface.
4. Use isolation for all board outputs.
5. Use dry relay contacts or optocouplers for board inputs.
6. Treat 155-166 V readings as unconfirmed until verified with the correct reference or load-safe detector.
7. Do not power real pump, heater, valves, or high-current loads in the first prototype.
8. Keep wiring diagrams and photos updated before changing connections.
9. Mark every signal as confirmed, to be measured, optional, or unsafe before using it.
10. When unsure, do not connect the signal.

## Work To Be Done

### Hardware Tasks

- Finalize the connector map.
- Label all board pins used in the prototype.
- Build relay interface for button simulation.
- Build relay/resistor interface for temperature states.
- Build relay interface for water level state.
- Record the Group 1 LCA710 connections and verify Group 2 independently.
- Build AC detector interface for `EV1`, `EV2`, `PM`, `EVL`, and heater demand.
- Test each module alone before connecting it to the board.
- Document final wiring with photos and tables.

### Firmware Tasks

- Create Arduino/ESP32 code to control relays.
- Generate non-blocking flowmeter pulses.
- Read isolated AC detector inputs.
- Send status data to the PC.
- Receive commands from the simulation software.
- Add safety default states on startup.
- Log raw signal state changes.

### Software Tasks

- Improve the existing React simulator or create a focused HIL dashboard.
- Add controls for:
  - Power/start test.
  - Group 1 button.
  - Group 2 button.
  - Level low/full.
  - Temperature cold/hot/missing.
  - Flow normal/no-flow/slow-flow.
- Show board output states live.
- Show current virtual machine state.
- Save test logs.
- Add pass/fail evaluation.

### AI Tasks

- Organize the knowledge base.
- Separate measured facts from PDF facts and assumptions.
- Create troubleshooting rules.
- Read test logs and explain mismatches.
- Warn when evidence is incomplete.
- Never suggest unsafe wiring.

### Board Emulation and Semester 2 Tasks

- Capture timestamped transitions and initial state with measured capture resolution.
- Define the board input/output contract and generate emulator code from representative traces.
- Review generated code, record manual edits and implement the physical adapter.
- Reserve independent validation runs and freeze code/tolerances before evaluation.
- Model the virtual interface's logical behavior in semester 2.
- Adapt one additional board with suitable data and a matching environment model.

### Documentation Tasks

- Keep `docs/aurelia-hil/` updated.
- Create final system architecture diagram.
- Create final signal map.
- Create final test scenario table.
- Create final report and presentation.
- Record team member contributions.

## Suggested Team Distribution

This can change depending on each member's strength.

| Area | Main Responsibility |
|---|---|
| Hardware and measurements | Connector mapping, safe sensing, relay/optocoupler circuits, wiring documentation. |
| Firmware | Arduino/ESP32 code, serial protocol, pulse generation, detector reading. |
| Software dashboard | React simulator/dashboard, UI controls, live states, test execution. |
| AI and documentation | Knowledge base, troubleshooting rules, report writing, final presentation. |

All members should understand the safety rules, even if they are not working directly on hardware.

## Main Deliverables

By the end of the project, the team should deliver:

- Working HIL prototype for the selected board.
- Safe interface circuit documentation.
- Arduino/ESP32 firmware.
- Software simulator or dashboard.
- Test logs for normal and fault scenarios.
- AI troubleshooting assistant or AI-assisted diagnosis workflow.
- Knowledge base built from manuals, measurements, and logs.
- Runnable board emulator, generation records and physical adapter documentation (semester 1).
- Independent real-board/emulator comparison report (semester 1).
- Virtual interface and fully virtual Aurelia test loop (semester 2).
- Another-board demonstration and reusable generation/validation workflow (semester 2).
- Final report.
- Final presentation.
- Demo video or live demonstration.

## Recommended Reading Order For New Teammates

Start with these files:

1. `docs/project/PROJECT_OVERVIEW.md`
2. `docs/aurelia-hil/README.md`
3. `docs/aurelia-hil/12_revised_requirements_specifications.md`
4. `docs/aurelia-hil/15_arduino_connection.md`
5. `docs/aurelia-hil/10_test_scenarios_and_fault_injection.md`
6. `docs/aurelia-hil/08_ai_knowledge_base.md`
7. `other-projects/prototypes/simulator-original/README.md`

Use the PDFs and extracted PDF Markdown files as references, but confirm critical hardware facts from real measurements and board photos.

## Project Success Criteria

The project is successful if it can show:

- A real control board connected to a safe HIL interface.
- At least one complete brew loop working.
- At least one fault injection case detected.
- Test logs showing expected versus actual behavior.
- AI explanation based on project evidence.
- Clear documentation that another engineer can follow safely.
- Generated board-emulation code connected through the physical interface and checked on independent recordings.
- A fully virtual loop and another-board demonstration in semester 2.

Use the [proposed acceptance targets](TWO_SEMESTER_SCOPE.md#proposed-semester-1-acceptance-targets) for measurable criteria. The existing basic HIL demo alone does not complete the expanded first-semester scope.

The most important point is not to emulate every single espresso machine detail. The most important point is to prove a reusable method for safe board testing, simulation, logging, and AI-assisted troubleshooting.
