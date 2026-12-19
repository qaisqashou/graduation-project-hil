# ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

**Group 1 Single - 17 December 2026.** The operator reports normal simulated water flow through the LCA710 interface and automatic closure after about five seconds. The Aurelia display stayed clear of doser and delivery errors. [Bench result](10_test_scenarios_and_fault_injection.md#group-1-bench-result)

This folder separates the project data into focused Markdown files. The original combined table remains available at [Aurelia_MCD_Project_Data_Table.md](Aurelia_MCD_Project_Data_Table.md), but this folder is intended to be easier to review, update, and use during implementation.

Current/original wiring authority: [20_current_wiring_map.md](20_current_wiring_map.md). Use its selected connections when implementing or reviewing the rig.

The [circuit connection audit](CIRCUIT_CONNECTIONS.md) lists each terminal pair, the user’s wiring corrections, and the drawing discrepancies that still need a bench check.

Current diagrams: [Quartus sheets and SVG previews](quartus-blueprint/README.md), [relay wiring guide](relay_module_wiring.svg), and [AC detector wiring guide](ac_detector_wiring.svg). The repository keeps editable/text diagram sources; local Drawio files, PDF exports, raster copies and generated caches are excluded from Git. Superseded drawing archives and redundant PNG copies were removed. Original manufacturer PDFs and measurement records remain supporting evidence.

## Expanded Project Scope

See the [two-semester scope](../project/TWO_SEMESTER_SCOPE.md). Semester 1 retains physical HIL and AI troubleshooting and adds generated board emulation through a physical adapter. Semester 2 adds the virtual interface, fully virtual testing and another-board demonstration. New emulator features remain planned work; existing wiring and bench-verification requirements still apply.

## Document Map

| File | Purpose |
|---|---|
| [01_machine_profile.md](01_machine_profile.md) | Confirmed machine facts, useful specifications, and project assumptions. |
| [02_source_documents.md](02_source_documents.md) | What each PDF contains and how reliable it is for the project. |
| [03_electrical_symbols_and_parts.md](03_electrical_symbols_and_parts.md) | Electrical diagram codes and important MCD spare-part codes. |
| [04_control_board_04900714.md](04_control_board_04900714.md) | Control board facts, selected `04900714` evidence, the 2GR versus 3-4GR risk, and board-photo checklist. |
| [05_signal_mapping_and_measurement.md](05_signal_mapping_and_measurement.md) | Tables to fill after measuring connectors, pins, voltage, and signal behavior. |
| [06_hil_interface_and_safety.md](06_hil_interface_and_safety.md) | Safe hardware interface approach between the board and Arduino Mega. |
| [07_simulation_model.md](07_simulation_model.md) | Virtual espresso machine behavior to simulate. |
| [08_ai_knowledge_base.md](08_ai_knowledge_base.md) | Suggested AI data structure, logs, and evidence rules. |
| [09_troubleshooting_rules.md](09_troubleshooting_rules.md) | Manual-based and project-based troubleshooting rules. |
| [10_test_scenarios_and_fault_injection.md](10_test_scenarios_and_fault_injection.md) | HIL test cases and fault injection cases. |
| [11_data_collection_checklists.md](11_data_collection_checklists.md) | Practical checklist for photos, measurements, and final missing data. |
| [12_revised_requirements_specifications.md](12_revised_requirements_specifications.md) | Revised requirements/specifications responding to professor feedback about board inputs, board outputs, and off-the-shelf signal limits. |
| [13_missing_before_travel.md](13_missing_before_travel.md) | Focused checklist of measurements and photos to collect before leaving the real machine and sensors. |
| [14_machine_operation_scenarios.md](14_machine_operation_scenarios.md) | Timeline-style machine behavior scenarios from power-on through refill, heating, brewing, and missing-sensor faults. |
| [15_arduino_connection.md](15_arduino_connection.md) | Arduino Mega interface guide, starting with the relay-based temperature sensor emulator. |
| [16_hil_dashboard_review.md](16_hil_dashboard_review.md) | Review of the current HIL dashboard and recommended changes. |
| [17_dashboard_sensor_presentation.md](17_dashboard_sensor_presentation.md) | How the dashboard should present temperature, water level, water flow, pressure-switch status, and read-only board outputs. |
| [18_full_hil_connection_blueprint.md](18_full_hil_connection_blueprint.md) | End-to-end wiring blueprint for the board, Raspberry Pi 5, Arduino Mega, relay module, isolated flow interface, AC detectors, and sensor emulators. |
| [19_hil_dashboard_followup_review.md](19_hil_dashboard_followup_review.md) | Follow-up review of the implemented dashboard, reproduced behavior bugs, requirement coverage, and remaining work. |
| [20_current_wiring_map.md](20_current_wiring_map.md) | Canonical single 16-channel relay map, detector inputs/outputs, flowmeter connections, external 5 V power and pending hardware verification. |

## Current High-Priority Truths

| Item | Current Position |
|---|---|
| Target machine | Nuova Simonelli Aurelia MCD, 2 group project target. |
| Machine source | MCD spare-parts book version 09-2019, older Aurelia Plus parts data, user screenshot, Aurelia manuals, and electrical diagrams. |
| Control board | Physical board sticker photos dated 2026-08-26 confirm board code `04900714`; screenshot and older Aurelia parts data identify it as an Aurelia Plus 3/4GR main electronic unit. Key 2-group HIL pins are now measured and documented. |
| Physical HIL hardware | The `04900714` board is the only original machine component required for the test loop; Arduino, interface circuits and the host are physical test equipment. The pump, valves, heater, flowmeters, level probe, pressure feedback, temperature feedback, buttons, and machine behavior are simulated or emulated through protected interface circuits. |
| Current wiring scope | Five detector inputs, two flow outputs and 14 relay channels. The Mega accepts both groups and hot water. Group 1 uses the LCA710. |
| Out of first prototype scope | Display emulation, service/programming buttons, extra optional function buttons, and dead-battery behavior. The real display may stay connected only as a visual diagnostic output. |
| Professor-feedback scope | Include only board inputs and outputs that can be generated, sensed, isolated, and logged using practical off-the-shelf controllers and interface components. |
| Safety rule | Never connect 208-240 V or 230 V machine wiring directly to Arduino Mega, Raspberry Pi, USB, or a laptop. Use isolation and measure first. |
| Biggest remaining data | Final connector photos, harness wire colors, and the final isolation schematic before wiring Arduino Mega hardware. |

## Recommended Work Order

1. Create the connector map from board photos before powering anything.
2. Measure low-voltage rails and identify isolated safe test points.
3. Measure each board output and input electrical behavior with no real machine loads or sensors connected.
4. Repeat the working Group 1 loop and capture the valve, pump, pulse telemetry and display together.
5. Add boiler level, fill valve, and heater/pressure emulation after the first brew loop is stable.
6. Feed measurement results into the AI knowledge base and troubleshooting rules.
7. Generate the board emulator and test it through a documented physical adapter in semester 1.
8. Validate against separate recordings before modeling the virtual interface and adapting another board in semester 2.

## Source Caution

The PDF text was extracted automatically. Some text is clean, but some older PDFs have OCR spacing and character issues. Use these Markdown files as the project working base, then visually confirm critical facts in the original PDFs before final report submission or hardware wiring.
