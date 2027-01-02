# Two-Semester Project Scope

**Project:** ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards  
**Case study:** Nuova Simonelli Aurelia Plus `04900714 / 8NS00714`  
**Scope adopted:** 13 October 2026 · **Bench status updated:** 19 December 2026

This is the shared scope reference for the overview, proposal and preparation notes. It records planned deliverables, not completed features or supervisor approval. The [current wiring map](../aurelia-hil/20_current_wiring_map.md) remains the authority for physical connections and pending bench checks.

## Main Idea

Test a real control board without the complete espresso machine, collect its behavior, and use AI to diagnose faults and generate code that reproduces selected board behaviors. Then virtualize the test interface and demonstrate the method on another board with suitable data.

The **board emulator** accepts sensor/button inputs and produces controller commands based on state and timing. The **virtual machine** models the controlled machine, such as its flow and boiler level. These are separate components. Generated emulation does not recover original firmware or establish correctness outside the measured and validated scope.

## Semester Split

| Area | Semester 1 | Semester 2 |
|---|---|---|
| Real-board testing | Original physical HIL scope, including fault tests | Retain as reference and collect additional evidence as needed |
| Interface | Physical Arduino Mega and protected circuits | Software model of signal mapping, communication and relevant timing |
| Simulation/dashboard | Espresso-machine model, controls and logs | Reuse the framework with a matching environment for another board |
| AI troubleshooting | Evidence-based fault explanations | Reuse with additional board data |
| AI code generation | Generate and validate selected Aurelia board behavior | Apply the workflow to another board |
| Emulator connection | Separate execution hardware and a suitable I/O adapter | Software connection through the virtual interface |
| Validation | Compare physical emulator and real-board responses | Compare physical and virtual paths, then validate another board |

## Semester 1: Physical HIL and Board Emulation

Retain the original scope: real board, protected interface, Arduino firmware, virtual espresso machine, dashboard, fault injection, logs and AI troubleshooting. Add AI-generated runnable board-emulation code and its connection to the physical interface.

```text
Select one controller for each run:
  Real control board
       OR
  Board emulator on separate hardware <-> suitable I/O adapter
                         |
                         <-> Physical safe interface
                         <-> Virtual espresso machine / dashboard
```

Do not connect the real board and emulator outputs together. The loop exchanges controller outputs and simulated sensor/button inputs in both directions.

Required work:

1. Establish the physical HIL loop and record real-board inputs, outputs, initial conditions and timing.
2. Demonstrate normal brew, no-flow, refill and stuck-level cases. Record both groups separately. Heating/pressure work remains conditional on verified sensing and emulation.
3. Provide AI troubleshooting explanations tied to recorded evidence.
4. Give the code generator representative traces, signal definitions and documented behavior. Retain prompts, generated source, configuration and manual corrections.
5. Run the emulator on suitable separate execution hardware and connect it through a documented I/O adapter to the physical safe interface.
6. Compare responses against separate recordings not used for generation or tuning. Deliver code, adapter documentation, the comparison report and demo.

### Physical Adapter Boundary

The emulator must receive emulated sensor/button signals and supply compatible controller outputs. Software alone cannot reproduce electrical signals. The emulator execution device and the Arduino running HIL firmware have different roles. The selected emulator target is an Uno-compatible ATmega328P board.

The current interface contains AC detectors. Low-voltage GPIO cannot directly replace their AC input signals. Define the adapter and test boundary before implementation. If a low-voltage test connection bypasses a detector, report that the detector stage was not tested. A logical behavior comparison does not establish electrical equivalence.

## Semester 2: Virtual Interface and Another Board

```text
AI-generated board emulator
          <-> Virtual safe interface
          <-> Matching virtual machine / dashboard
                         |
                  Logs and comparisons
```

The virtual interface models logical mappings, active levels, message formats, timestamps and relevant delays. It does not provide physical isolation or prove hardware safety. This fully virtual stage is software-in-the-loop testing.

Deliver:

- A virtual interface with an explicit signal/timing contract.
- A fully virtual Aurelia loop reusing the scenarios and log format.
- Comparison of physical and virtual paths under matched inputs and initial conditions.
- One additional board demonstration using its own documents, measured traces, signal profile and matching machine/environment model.
- A reusable generation/validation workflow and report of coverage, mismatches and limitations.

Supporting another board requires sufficient data about startup, normal operation, faults, state transitions and timing. Reuse the framework where appropriate, but adapt the signal profile and environment. Do not promise that arbitrary boards can be reconstructed from any dataset.

## Data and Validation Contract

Record board identity/revision, scenario/run ID, operating mode (`real_hil`, `emulator_physical`, `emulator_virtual`), model/software versions, initial state, configuration, timestamped inputs/outputs, injected faults, expected behavior, verdict and evidence sources.

Use event timestamps or pulse counters when timing matters. Periodic telemetry may miss short events; document capture resolution. Separate generation/tuning data from final validation data by complete runs. Freeze the emulator version, expected sequences and per-signal timing limits before evaluation. Count missing/unexpected transitions as well as timing errors. Matching many idle samples is not sufficient evidence of equivalent behavior.

### Proposed Semester 1 Acceptance Targets

These match the presentation and are proposed targets, not achieved results.

| Criterion | Target / evidence |
|---|---|
| Safe interface | No direct mains connections to Arduino/PC; document isolation for every tested board signal. |
| HIL operation | Brew, no-flow, refill and stuck-level scenarios each meet expected responses in at least 9 of 10 runs. |
| Logs | Every run records timestamped inputs, outputs, expected behavior and pass/fail. |
| AI troubleshooting | At least 80% of failed tests receive an explanation tied to actual log evidence, with uncertainty stated. This measures evidence coverage, not diagnosis accuracy. |
| Generated emulator | Runnable code covers selected brew, flow and level behaviors, with generation/revision records. |
| Physical integration | Emulator runs on separate hardware through a suitable adapter and the physical safe interface. |
| Independent validation | At least 9 of 10 separate runs per scenario match real-board event sequences and predeclared timing limits. Report all mismatches. |

Keep final validation recordings out of generation/tuning. If validation leads to code changes, reserve fresh data for the final reported result. Define board-specific coverage and tolerances before validating the semester 2 board.

## Semester 1 Schedule

The proposed presentation schedule retains **13 January 2027** as the semester 1 demo target. Planning windows overlap; they are not completion claims.

| Activity | Planned window |
|---|---|
| Board research, measurements and signal mapping | September to early October 2026 |
| Physical HIL interface and Arduino firmware | Mid-September to end of October 2026 |
| Dashboard and machine simulation | October to mid-November 2026 |
| Fault tests and recorded input/output data | Mid-October to mid-December 2026 |
| Knowledge base and AI troubleshooting | November to mid-December 2026 |
| AI-generated board-emulation code | Mid-November to 20 December 2026 |
| Emulator hardware and I/O adapter | Mid-November to 20 December 2026 |
| Emulator integration and comparison tests | 10 December 2026 to 8 January 2027 |
| Final validation, report and demo | 1–13 January 2027 |

Semester 2 milestones are interface modeling, virtual Aurelia integration, physical/virtual comparison, another-board adaptation and final validation. Calendar dates remain to be planned.

## Limits and Current Status

- **Real board · 19 December 2026.** The operator reports that all functions in the two-group HIL setup work except pump shutoff. **PM stays ON** on both the dashboard and the AC detector LED. [Bench status and evidence](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) The Mega sketch enables Group 1, Group 2 and hot water (`G1_BUTTON1_ONLY = false`).
- The [emulator firmware](../aurelia-emulator/08_group1_five_buttons.md) covers all five Group 1 buttons and hot water, compiles and passes its 150 host replay tests. Physical comparison, the virtual interface and the other-board demonstration require separate validation.
- Full display emulation, service/programming controls, Group 3/4 behavior, real high-power loads and complete automatic repair diagnosis remain outside the first prototype.
- Keep measured evidence separate from simulated outputs and AI-generated assumptions.

## Method References

- [M. Bacic, On hardware-in-the-loop simulation, IEEE CDC-ECC 2005](https://skoge.folk.ntnu.no/prost/proceedings/cdc-ecc05/pdffiles/papers/2665.pdf).
- [M. Chen et al., Evaluating Large Language Models Trained on Code, 2021](https://arxiv.org/abs/2107.03374). Background on testing generated code, not proof of board reconstruction.
- [MathWorks, Select Data for Estimation](https://www.mathworks.com/help/ident/select-data-for-estimation.html). Separate estimation and validation data.
