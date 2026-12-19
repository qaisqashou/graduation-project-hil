# ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

## Case Study: Nuova Simonelli Aurelia Plus Control Board `04900714`

**Updated: 13 October 2026.** This project spans two semesters. See the [shared scope, schedule and acceptance targets](TWO_SEMESTER_SCOPE.md) and the [current wiring map](../aurelia-hil/20_current_wiring_map.md).

## Project Description

The project builds a platform for testing, troubleshooting and reproducing selected behaviors of a control board without requiring the complete machine. The first case study is the Nuova Simonelli Aurelia Plus main board `04900714 / 8NS00714`, with two-group espresso-machine behavior as the prototype target.

During physical Hardware-in-the-Loop (HIL) testing, the real board remains the device under test. A software machine model and electrical emulators replace the pump, valves, heater, boiler, water path, sensors and buttons. Arduino, the protected interface and the computer are also physical equipment, but they belong to the test rig.

AI has two roles:

1. **Troubleshooting:** read manuals, wiring information, measurements and logs to explain mismatches and suggest checks.
2. **Code generation:** use measured input/output traces and signal definitions to generate a behavioral board emulator, then compare it against independent recordings.

The **board emulator** represents controller decisions and timing. The **virtual espresso machine** represents the controlled machine. Generated code does not recover original firmware or prove behavior outside the validated scope.

## Semester 1: Physical HIL and Generated Board Emulation

Keep the original project scope: real board, protected circuits, Arduino Mega, virtual machine, dashboard, fault injection, logs and AI troubleshooting. Add runnable AI-generated board-emulation code and a suitable physical adapter.

```text
Real board OR board emulator on separate hardware + I/O adapter
                          <-> Physical safe interface
                          <-> Virtual espresso machine / dashboard
                                           |
                                  Test logs and AI diagnosis
```

Select one controller for each run. Collect measured behavior, generate and review emulator code, run it on separate execution hardware, and connect it through the physical interface. Compare identical scenarios with matched initial conditions against recordings not used for generation or tuning.

The adapter must match signal direction, electrical behavior and timing. Low-voltage emulator outputs cannot directly replace AC signals expected by the existing detectors. Identify any bypassed stage in the report. The emulator runtime/device and adapter design remain implementation work.

## Semester 2: Fully Virtual Testing and Another Board

Replace the physical interface with software that models signal mappings, communication and relevant delays. Connect the emulator to the virtual interface and the matching virtual machine. This is the software-in-the-loop stage.

```text
Board-specific documents + measurements + signal definitions
                            |
                     AI code generation
                            |
                     Board emulator
                            <-> Virtual safe interface
                            <-> Matching virtual machine / dashboard
```

Demonstrate the process on one additional board using its own data and environment model. The reusable outcome is a method for preparing data, generating code and validating behavior. Automatic support for arbitrary boards from any dataset is outside the claimed scope.

## Validation and Demonstration

1. Run the real-board brew loop and capture pump/valve commands, sensor feedback and event timing.
2. Collect normal, no-flow and level/refill scenarios with initial conditions and signal definitions.
3. Generate and review code using designated generation/tuning recordings.
4. Run the emulator through its physical adapter using matched scenarios.
5. Compare event sequences and timing with separate real-board recordings, including fault cases.
6. In semester 2, repeat through the virtual interface and then adapt another board.

Freeze the emulator version and timing tolerances before final validation. Retain prompts, source data, generated code, manual corrections and all mismatches. Keep measurements distinct from simulated outputs and AI assumptions.

## Deliverables and Limits

| Semester | Deliverables |
|---|---|
| 1 | Physical HIL rig, simulation/dashboard, board data, AI troubleshooting, generated emulator, physical adapter, validation report and demo |
| 2 | Virtual interface, fully virtual Aurelia tests, another-board demonstration, reusable workflow and final report |

The [real-board bench](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) supports both groups. Pump shutoff is the only reported issue. The emulator has passed host tests. Physical comparison and virtualization are separate milestones. Heating and pressure measurements require verified interfaces. Display emulation, Group 3/4 behavior and real high-power loads remain outside the first prototype.
