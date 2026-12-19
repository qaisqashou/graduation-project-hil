# Working on the Aurelia HIL project

This graduation project tests a real Nuova Simonelli Aurelia Plus control board. An Arduino Mega and a protected interface connect the board to a simulated espresso machine and a dashboard that records its responses. The project also aims to reproduce selected board behaviors in a separately validated emulator.

## Answering project questions

Use the root `hil-dashboard/src/` and `hil_firmware/` as the working bench pair. Keep alternate sketches, demos and snapshots under `other-projects/`. Open those versions only for work on those projects or for an explicit comparison.

- Before answering each request, check the relevant part of the [project overview](docs/project/PROJECT_OVERVIEW.md) and open the current files that can answer the question. Use the [two-semester scope](docs/project/TWO_SEMESTER_SCOPE.md) for goals, planned deliverables and acceptance targets.
- For wiring, compare the [selected wiring map](docs/aurelia-hil/20_current_wiring_map.md) with the [connection tables and user corrections](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md). Name the connector as well as the pin. If a drawing, a user correction and a bench reading disagree, say exactly which terminal or observation is in dispute.
- For software behavior, trace the command through the [serial-connected dashboard](hil-dashboard/src/) and the [Arduino sketch](hil_firmware/hil_firmware.ino) as relevant. The two standalone simulator folders are earlier demos. Check the running version when a symptom depends on what was flashed or deployed.
- Give the direct answer first, in plain language. Link the file or measurement behind it. Make clear what was measured on the board, reported by the user, simulated, or inferred whenever that distinction affects the answer.

## Troubleshooting a reported problem

1. **Problem.** Give the issue its own section in the reply. Name the affected component or channel, the expected behavior, what actually happened and the conditions already known. Give separate symptoms their own sections when they need different tests.
2. **Questions.** Read the files and previous answers first. Ask a few focused questions together, usually two or three, whose answers would change the diagnosis. For a flow-pulse fault, useful questions include “Which two pins were the meter probes on?”, “Was the reading steady during the slow test or averaged during normal pulses?” and “Which sketch was running?” Choose questions for the actual symptom and skip facts already established.
3. **Diagnosis.** Use the answers and the project evidence to narrow the likely causes. Explain which observation supports the leading cause and which check would distinguish it from the next possibility. If a missing answer changes the remedy, wait for it before prescribing a change.
4. **Fix and verification.** Give the fix in numbered steps. For each diagnostic step, say what result to expect and what to do if it differs. Finish by repeating the original failing scenario and defining what counts as success. Report which checks you performed and which still need a bench measurement.

## Making changes

- For hardware work, identify the signal and its reference on each side of the isolation boundary. Specify both probe points and units for a voltage reading. Use de-energized hardware for continuity checks.
- When a requested change affects a pin assignment or signal behavior, search for its uses in the firmware, dashboard and current documentation. Preserve original measurement records and unrelated edits.
- Validate through the affected feature or connection. A dashboard value can show what was commanded. Confirming what the Aurelia received requires evidence from the board side.
