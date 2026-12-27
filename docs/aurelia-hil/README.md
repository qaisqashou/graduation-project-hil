# ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

**Real board · 19 December 2026.** The operator reports that all functions in the two-group HIL setup work except pump shutoff. **PM stays ON** on both the dashboard and the AC detector LED. [Bench status and evidence](10_test_scenarios_and_fault_injection.md#current-bench-status)

This folder separates the project data into focused Markdown files. The original combined table remains available at [Aurelia_MCD_Project_Data_Table.md](Aurelia_MCD_Project_Data_Table.md), but this folder is intended to be easier to review, update, and use during implementation.

Current/original wiring authority: [20_current_wiring_map.md](20_current_wiring_map.md). Use its selected connections when implementing or reviewing the rig.

The [circuit connection audit](CIRCUIT_CONNECTIONS.md) lists each terminal pair, the user’s wiring corrections, and the drawing discrepancies that still need a bench check.

Current diagrams: [Quartus sheets and SVG previews](quartus-blueprint/README.md), [relay wiring guide](relay_module_wiring.svg), and [AC detector wiring guide](ac_detector_wiring.svg). The repository keeps editable/text diagram sources; local Drawio files, PDF exports, raster copies and generated caches are excluded from Git. Superseded drawing archives and redundant PNG copies were removed. Original manufacturer PDFs and measurement records remain supporting evidence.

## Expanded Project Scope

See the [two-semester scope](../project/TWO_SEMESTER_SCOPE.md). Semester 1 retains physical HIL and AI troubleshooting and adds generated board emulation through a physical adapter. Semester 2 adds the virtual interface, fully virtual testing and another-board demonstration. The emulator firmware has passed host replay. Independent comparisons with the physical board are a separate milestone.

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
| [16_hil_dashboard_review.md](16_hil_dashboard_review.md) | Historical review of the dashboard and recommended changes. |
| [17_dashboard_sensor_presentation.md](17_dashboard_sensor_presentation.md) | How the dashboard should present temperature, water level, water flow, pressure-switch status, and read-only board outputs. |
| [18_full_hil_connection_blueprint.md](18_full_hil_connection_blueprint.md) | End-to-end wiring blueprint for the board, Raspberry Pi 5, Arduino Mega, relay module, isolated flow interface, AC detectors, and sensor emulators. |
| [19_hil_dashboard_followup_review.md](19_hil_dashboard_followup_review.md) | Follow-up review of the implemented dashboard, reproduced behavior bugs, requirement coverage, and work identified at that revision. |
| [20_current_wiring_map.md](20_current_wiring_map.md) | Canonical single 16-channel relay map, detector inputs/outputs, flowmeter connections, external 5 V power and electrical checks. |
| [21_photo_wiring.md](21_photo_wiring.md) | Photo-style wiring picture of the main-board bench for Group 1 and hot water, with open items and photo credits. |

## Bench configuration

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
| Only reported issue | Pump indication stays ON. See [pump evidence](10_test_scenarios_and_fault_injection.md#pump-evidence). |

## Using these records

- For current operation, start with the [bench status](10_test_scenarios_and_fault_injection.md#current-bench-status). For connections, use the [wiring map](20_current_wiring_map.md).
- For testing, use the [scenarios](10_test_scenarios_and_fault_injection.md#normal-behavior-tests) and [recording checklist](11_data_collection_checklists.md). Keep the original readings with their test conditions.
- The travel checklist and October dashboard reviews document earlier stages. Their task lists describe those versions.
- The [emulator study](../aurelia-emulator/07_firmware_build_and_test.md) has its own build results and validation criteria.

## Source Caution

The PDF text was extracted automatically. Some text is clean, but some older PDFs have OCR spacing and character issues. Use these Markdown files as the project working base, then visually confirm critical facts in the original PDFs before final report submission or hardware wiring.
