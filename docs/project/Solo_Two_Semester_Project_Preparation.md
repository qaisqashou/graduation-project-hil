# Solo Two-Semester Project Preparation

**Project:** ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards  
**Case study:** Nuova Simonelli Aurelia Plus `04900714 / 8NS00714`  
**Prepared by:** Qais Qashou  
**Supervisor:** Doc. Dr. Yakup Genc  
**Purpose:** Planning if the project continues individually  
**Updated:** 13 October 2026

The [shared two-semester scope](TWO_SEMESTER_SCOPE.md) defines the current project. This replaces the earlier split that deferred hardware and AI until semester 2. Individual execution affects sequencing and workload, not the semester split. This document does not change team membership elsewhere.

## Main Project Idea

Test the real control board through a protected HIL rig without the complete espresso machine. Record its behavior and use AI for troubleshooting and generating board-emulation code. Test the emulator through the physical interface in semester 1. In semester 2, virtualize the interface and demonstrate the method on another board with suitable data.

## Semester 1: Physical HIL and AI-Generated Emulation

Keep the original scope: real board, protected circuits, Arduino Mega firmware, virtual machine, dashboard, faults, logs and AI troubleshooting. Add a runnable board emulator and its physical I/O adapter.

| Deliverable | Evidence |
|---|---|
| Physical HIL loop | Real-board brew cycle with isolated outputs and returned flow feedback |
| Simulation/dashboard | Live signals, scenario controls, faults and complete logs |
| Scenario coverage | Brew, no-flow, refill and stuck-level tests; record both groups and track [pump shutoff](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) separately |
| AI troubleshooting | Explanations tied to log evidence and stated uncertainty |
| Board emulator | Generated code, source data, prompts, configuration and revision record |
| Physical emulator connection | Separate execution hardware and a documented adapter to the physical interface |
| Independent validation | Separate real-board recordings and event/timing comparison report |
| Report and demo | Repeatable procedure, results and limitations |

A manually written mock can help develop the dashboard, but it does not demonstrate AI-generated, validated emulation. A software-only demo does not satisfy the physical HIL deliverable.

### Work Sequence for One Student

1. Complete one measured Group 1 loop and reliable logs.
2. Add flow faults and level/refill tests, then expand the measured two-group scope.
3. Organize the knowledge base while collecting traces.
4. Define the emulator's input/output, state and timing contract.
5. Generate and review code, then test it off hardware.
6. Connect separate emulator hardware through a suitable I/O adapter.
7. Freeze a version and compare against independent real-board recordings.

The HIL Arduino and emulator execution hardware have different roles. Low-voltage GPIO does not directly substitute for the AC signals expected by the existing detectors. Document any sensing stage bypassed by the adapter.

### Example Demo

Run a brew test on the real board, show recorded feedback and outputs, then select the generated emulator as the alternative test subject. Repeat the test through the physical interface and compare the results. Include an injected fault and an AI explanation tied to actual logs.

## Semester 2: Virtual Interface and Another Board

| Deliverable | Evidence |
|---|---|
| Virtual interface | Software signal mappings, messages and relevant delays |
| Fully virtual Aurelia loop | Emulator, virtual interface and machine model communicating |
| Physical/virtual comparison | Matched scenarios and independent reference recordings |
| Another-board demonstration | Its own measured data, signal profile and matching environment |
| Reusable workflow | Data preparation, code generation and validation procedure |
| Final report | Coverage, mismatches and limits across both semesters |

Start with the validated Aurelia emulator. Demonstrate the virtual loop before adapting another board. The virtual interface models behavior, not physical electrical isolation. Supporting another board requires board-specific data and configuration.

## Architecture

```text
Semester 1:
Real board OR emulator on separate hardware + I/O adapter
                   <-> Physical safe interface
                   <-> Virtual espresso machine / dashboard

Semester 2:
Board emulator <-> Virtual safe interface <-> Matching machine model / dashboard

Shared workflow:
Measured board data + documents -> AI code generation -> Emulator -> Independent tests
Test logs + documents -> AI troubleshooting -> Evidence-based explanation
```

## Workload and Dependencies

- Start with measured signals. Heating/pressure work depends on verified sensing and emulation.
- Capture reliable event timing and initial states before evaluating behavior matches.
- Prototype the adapter early enough to resolve electrical incompatibility before the demo.
- Reserve complete test runs for validation and keep them out of generation/tuning.
- Obtain access to another board or a suitable measured dataset for semester 2.
- If individual workload is too large, discuss reducing optional scenario breadth with the supervisor. Do not silently move physical HIL or AI emulation out of semester 1.

## Timeline and Acceptance

Follow the [shared semester 1 schedule](TWO_SEMESTER_SCOPE.md#semester-1-schedule), retaining the **13 January 2027** demo target, and the [proposed acceptance targets](TWO_SEMESTER_SCOPE.md#proposed-semester-1-acceptance-targets).

Semester 2 dates are not fixed. Its milestones are interface modeling, virtual Aurelia integration, comparison with recorded evidence, another-board adaptation and final validation.

## Questions for the Professor

1. Which measured behaviors must the semester 1 emulator reproduce?
2. Are the proposed repeatability and independent-validation targets appropriate?
3. What timing tolerances and measurement resolution should determine equivalence?
4. Which separate execution device and adapter fit the available equipment?
5. Which additional board or dataset should be used in semester 2?
6. How should generated code and manual corrections be assessed?
7. Which optional features can be deferred if the project continues individually?

## Short Meeting Explanation

> In semester 1, I will test the real board through a protected HIL interface, record its behavior and use AI to generate an emulator for selected functions. I will connect that emulator to the physical interface and compare it with separate real-board tests. In semester 2, I will replace the interface with software, demonstrate a fully virtual loop and apply the method to another board using its own data.
