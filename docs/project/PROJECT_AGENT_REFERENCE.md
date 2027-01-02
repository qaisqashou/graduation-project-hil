# ECB-HIL-AI: Reference for Future AI Instructions

**Original review · 20 November 2026.** This reference summarizes the project for future contributors. For current behavior consult the linked source and [bench record](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status).

The findings describe the reviewed working tree, including existing uncommitted changes. Recheck mutable details before converting them into instructions. This document records discrepancies; it does not authorize silently changing code, wiring, scope, or acceptance targets to resolve them.

## 1. Essential project context

**ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards** is a graduation project using the Nuova Simonelli Aurelia Plus main board **04900714 / 8NS00714** as its case study. The initial environment models a two-group espresso machine. The selected board is associated with a Plus 3/4-group variant; the two-group prototype does not establish the board's exact configuration or make other variants interchangeable.

Keep these roles separate:

- **Real control board:** device under test; the original machine component retained in the HIL loop.
- **Arduino Mega and protected interface:** physical test equipment bridging host commands, emulated inputs, and isolated output sensing.
- **Virtual machine:** model of flow, boiler level, temperature and other machine behavior.
- **Board emulator:** separate controller candidate with a host-tested Group 1 implementation. Its behavior still needs independent physical comparison.
- **Dashboard:** host application controlling tests, displaying signals, modeling the machine and exporting evidence.
- **Diagnostics:** currently local deterministic rules, not an implemented LLM service.

The serial-connected application lives in `hil-dashboard/`. The two `other-projects/prototypes/` folders are separate local-state demonstrations, not the current serial HIL application.

## 2. Critical findings to retain

| Topic | Reviewed evidence | Implication for future assistants |
|---|---|---|
| Real-board operation | Operator report, 19 December 2026 | Both groups and other in-scope functions work. The only reported issue is [PM staying ON on the dashboard and detector LED](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status). |
| Button commands | The Mega sketch sets `G1_BUTTON1_ONLY = false` | Both groups and hot water are enabled in source |
| Flow frequency | Brew uses 27 ms per half-cycle (about 18.5 Hz). Meter test uses 2 s per half-cycle (0.25 Hz). | Telemetry reports the generator setting. Board pulse count is unknown. |
| Heater | Selected map puts Heater Enable on detector channel 4: Outputs pin 10, L4, SO4, D27 | No bench reading is recorded. With no detector signal the pull-up also reports zero. |
| G1 duration | The Aurelia controls G1 Single | A second press during delivery sends Group 1 Stop |
| AI | `diagnosisRules.js` implements local rules | Do not describe an LLM/API/knowledge-retrieval service as completed |
| Acceptance criteria | Shared scope says 80% evidence-linked explanations; root presentation/PDF says 75%; notes and an output variant say 80% | Record the conflict and source; do not invent agreement or approval |
| Validation | [Group 1 Single](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result) finished normally in about five seconds with the LCA710, per operator report | Check the physical display for alarms during repeat runs |

## 3. Authority and evidence

Use authority by subject rather than treating a single document as universally correct.

| Question | Starting source | Qualification |
|---|---|---|
| Current planned scope | [Two-semester scope](TWO_SEMESTER_SCOPE.md) | Planned deliverables and proposed targets, not completion claims |
| Selected wiring | [Current wiring map](../aurelia-hil/20_current_wiring_map.md) | Distinguish functional reports from electrical characterization |
| Actual sketch behavior | [Firmware](../../hil_firmware/hil_firmware.ino) | Source behavior does not prove this version is flashed |
| Actual dashboard behavior | [HIL context](../../hil-dashboard/src/context/HilContext.jsx), domain modules, hook and components | Check execution paths against comments and README claims |
| Measurements | Dated observations in documents 10, 11 and 14, with original image evidence | Retain measurement reference, setup, units, date and operating state |
| Manufacturer information | Original PDFs and converted text | Verify model applicability; text extraction loses diagram relationships |
| Previous defects | Documents 16 and 19 | Historical reviews, not a current unresolved-issue list |
| Slides and proposal | `docs/presentations/`, `docs/project/` and `output/` variants | Can disagree with scope, source, notes and each other |

Label consequential facts as **measured**, **manufacturer-documented**, **selected design**, **implemented in source**, **simulation assumption**, **planned**, or **unknown**. Catalog identity is not connector verification. A meter photograph alone does not establish pulse timing, reference terminals or a validated interface.

When sources conflict, name both and identify the practical consequence and missing decision/evidence. Do not convert missing data into zero, OFF, pass, or a confident diagnosis.

## 4. Scope and architecture

The shared scope was updated on 13 October 2026. Semester 1 includes the physical HIL rig, machine simulation, faults, logs and troubleshooting, plus generated behavioral board emulation on separate execution hardware with a suitable physical I/O adapter. Semester 2 adds a virtual interface, fully virtual Aurelia tests and one additional board with its own data and matching environment.

```text
Semester 1: select one controller for a run
  Real board OR generated board emulator on separate hardware + adapter
                  <-> protected physical interface / Arduino Mega
                  <-> virtual machine / dashboard / logging

Semester 2:
  Board emulator <-> virtual interface <-> matching virtual machine

Measured traces + documents -> generation/tuning -> frozen emulator
Separate recordings -> independent sequence/timing comparison
Logs + evidence -> troubleshooting explanations
```

The emulator, physical adapter, virtual interface, additional-board workflow and independent validation report are **planned**, not established by the existing frontend or bridge sketch. Behavioral emulation does not recover original firmware. A software virtual interface does not provide electrical isolation.

Proposed targets include 9 successful runs out of 10 per scenario, complete timestamped expected/actual logs, 80% evidence-linked explanations of failed tests, and independent emulator comparisons against predeclared event/timing limits. These are targets, not achieved results. The proposed semester 1 demo date is **13 January 2027**; semester 2 dates are not fixed.

Separate generation/tuning and final validation by complete runs. Record initial state, board revision, software/configuration versions, capture resolution, prompts, generated code, manual corrections and all missing/unexpected transitions. If validation informs another code revision, reserve fresh final validation data. Matching idle samples is insufficient.

Outside the first prototype: real high-power loads, full display emulation, Group 3/4 behavior, service/programming control, commercial enclosure, deep thermodynamics and complete automatic repair diagnosis. Heating/pressure work depends on verified interfaces. Individual-work planning does not silently move physical HIL or generated emulation out of semester 1.

## 5. Software file map

Paths below are relative to the repository root.

| Path | Responsibility |
|---|---|
| `hil_firmware/hil_firmware.ino` | Command parsing, relay control, button release timers, flow output, detector sensing and telemetry |
| `hil-dashboard/src/main.jsx` | React entry |
| `hil-dashboard/src/App.jsx` | Application shell, provider and page selection |
| `hil-dashboard/src/context/HilContext.jsx` | Shared reducer/state, serial integration, physics, refill automation, delivery controller and event logging |
| `hil-dashboard/src/hooks/useSerial.js` | Browser port connection/read/write/cleanup and message dispatch |
| `hil-dashboard/src/domain/serialProtocol.js` | NDJSON parser/builders, baud rate, signal constants and labels |
| `hil-dashboard/src/domain/brewControl.js` | Buttons, group mapping, duration override, brew preconditions and timeouts |
| `hil-dashboard/src/domain/testCases.js` | Seven scenario definitions, steps, expected outputs and fault metadata |
| `hil-dashboard/src/domain/diagnosisRules.js` | Deterministic diagnostic rules |
| `hil-dashboard/src/components/Dashboard.jsx` | Overview and status |
| `hil-dashboard/src/components/TestRunner.jsx` | Scenario selection, step application, evaluation and verdict recording |
| `hil-dashboard/src/components/LiveSignals.jsx` | Signal state, direction, wiring and evidence presentation |
| `hil-dashboard/src/components/InteractiveMachine.jsx` | Machine buttons and delivery interactions |
| `hil-dashboard/src/components/Simulation.jsx` | Virtual state, emulated inputs and fault controls |
| `hil-dashboard/src/components/Logs.jsx` | Evidence display and JSON/CSV export |
| `hil-dashboard/src/components/AIDiagnostics.jsx` | Rule results and explanations |
| `hil-dashboard/src/components/Sidebar.jsx` | Navigation and connection controls |
| `hil-dashboard/src/index.css` | Styling |
| `hil-dashboard/src/assets/`, `public/` | Imagery, icons and starter assets; not hardware measurements |
| `hil-dashboard/package.json`, `package-lock.json` | Scripts, declared and resolved dependencies |
| `hil-dashboard/vite.config.js`, `eslint.config.js`, `postcss.config.js`, `tailwind.config.js`, `index.html` | Build, lint, styling and HTML configuration |
| `other-projects/prototypes/simulator-original/` | Earlier local-state React demo with independent package, entry, App, CSS and assets |
| `other-projects/prototypes/simulator-revised/` | Separate revised local-state demo |

The dashboard uses JavaScript/JSX, React, Vite, Tailwind/PostCSS and lucide icons. There is no root monorepo runner. Prototype volume/dose assumptions are not HIL firmware requirements. The dashboard README lists `Interactive.jsx`, but the actual component is `InteractiveMachine.jsx`.

## 6. Documentation and artifact map

| Path | Purpose |
|---|---|
| `README.md` | Repository guide, HIL dashboard launch instructions and team workflow |
| `docs/project/PROJECT_OVERVIEW.md` | Broad architecture, scope and responsibilities |
| `docs/project/TWO_SEMESTER_SCOPE.md` | Current shared scope, validation contract and proposed targets |
| `docs/project/AI_Assisted_HIL_Testing_Troubleshooting_Nuova_Simonelli_Aurelia.md` | Concise proposal narrative |
| `docs/aurelia-hil/Aurelia_MCD_Project_Data_Table.md` | Consolidated parts, sources, gaps and historical status rows |
| `docs/project/First_Professor_Meeting_Preparation.md` | Historical meeting package and questions |
| `docs/project/Solo_Two_Semester_Project_Preparation.md` | Individual execution planning; does not itself change team membership |
| `docs/aurelia-hil/README.md` | Detailed documentation index |

All numbered files below are `.md` files inside `docs/aurelia-hil/`:

| Filename stem | Purpose |
|---|---|
| `01_machine_profile` | Machine family and profile |
| `02_source_documents` | Sources and reliability limits |
| `03_electrical_symbols_and_parts` | Electrical legend and parts |
| `04_control_board_04900714` | Board identity, variants and photo evidence |
| `05_signal_mapping_and_measurement` | Mapping and measurement templates |
| `06_hil_interface_and_safety` | Protected interface and isolation boundaries |
| `07_simulation_model` | Intended machine behavior |
| `08_ai_knowledge_base` | Evidence organization and planned knowledge/log schema |
| `09_troubleshooting_rules` | Manual and project troubleshooting knowledge |
| `10_test_scenarios_and_fault_injection` | Scenarios and dated observations |
| `11_data_collection_checklists` | Lab checklist and measurements |
| `12_revised_requirements_specifications` | Requirements, including emulation and virtualization |
| `13_missing_before_travel` | Historical capture priorities |
| `14_machine_operation_scenarios` | Operation sequences and complete-machine observations |
| `15_arduino_connection` | Connection tutorial; its pseudocode is not the production sketch |
| `16_hil_dashboard_review` | Historical initial review |
| `17_dashboard_sensor_presentation` | UI/sensor presentation design |
| `18_full_hil_connection_blueprint` | Full connection design |
| `19_hil_dashboard_followup_review` | Historical follow-up review |
| `20_current_wiring_map` | Selected current connections and pending checks |

Older TBD tables and previous defect reports coexist with later evidence and source changes. Check chronology before treating them as present status.

Other material:

- `docs/references/manuals/` contains two user-manual copies, electrical diagrams, the 2-group spec sheet, the 2008 and MCD parts books, and the 2023 parts-price list.
- `docs/references/transcripts/` contains seven converted sources plus `PDF_CONVERSION_REPORT.md`. Conversion markers flag lost graphics/table relationships. Searchable labels do not constitute a complete schematic.
- `docs/references/photos/` contains board, component, button-panel, schematic and connector references. Preserve original names and provenance.
- `docs/aurelia-hil/drawings/` holds the local Drawio XML, PDF export and earlier `conections.pdf`. The [connection audit](../aurelia-hil/CIRCUIT_CONNECTIONS.md) records the traced routes and corrections.
- `docs/project/Graduation-Project-Idea.pdf` is an earlier proposal, not a completion report.
- `docs/presentations/` holds the first and second decks. The first PDF and GTU template stay local. The reviewed PDF had nine pages.
- `output/presentations/` contains four deck variants covering slide 3, slides 3–4, timeline and criteria/references. “Updated” in a name does not establish authority.
- `output/diagrams/` contains three architecture images and prompts. These illustrate intent, not electrical validation.
- `tmp/` contains extraction text, proposal renders, editing scripts, backups and probing work. These are task-specific intermediates, not a supported build pipeline.
- `tmp/scope-review/` contains meter/oscilloscope frames and contact sheets, not structured final validation traces.
- `.agents/skills/markitdown/` and `skills-lock.json` describe conversion tooling, not application requirements.
- No active workflow/configuration files were found in `.github/workflows/` or `.codex/` during the initial inventory.

## 7. Dashboard behavior and software limitations

The context separates `connection`, `boardOutputs`, `simulatedInputs`, `simulation`, `dose`, `activeTest` and `log`. Preserve those distinctions in UI and exports. Requested inputs are not confirmed applied hardware state.

Current behavior:

- Physics updates once per second; delivery checks run every 100 ms.
- Virtual level rises only with `EVL` and `PM`; full/low thresholds are 86%/20%. Default fill rate is 6.6 percentage points per second, with automatic LP commands.
- Temperature and pressure are simple simulation values, not calibrated live measurements.
- A dose button (index 0–3) is sent only with a serial connection, telemetry no older than 2 seconds, LP full, no refill and an idle group. Button 5 (index 4) skips the LP and refill checks.
- A virtual boiler below 110 °C or 0.4 bar, or a temperature sensor that is not Hot, gives a warning for coffee and hot water. The press is still sent, so the board decides.
- The group valve must open within 3 seconds of a start press and close within 1.5 seconds of a second press. Pump-only activity is logged after 2 seconds; this is not a physical interlock.
- Indices 0–4 mean Single, Double, Long, Too long (two long coffees) and Stop. The Aurelia ends the doses of indices 0–3 in both groups. Pressing the same button again during delivery sends that button again, and the flow pulses continue until the board closes the valve. The real board's answer to a second press of buttons 1–4 is not tested yet.
- Button 5 (Stop) pours until it is pressed again (user report, 26 December 2026). During a coffee, the first press of button 5 keeps the water on and the next press stops it (user report, 28 December 2026).
- The on-screen steam follows the virtual pressure: none below 0.4 bar, weak up to 0.7 bar, full from 0.9 bar.
- Delivery timing starts after valve-plus-pump detection. It does not reprogram the board's stored dose. Early board shutdown stops emulated flow.
- External valve-plus-pump activation can start flow automatically; fault injection must account for this automation.

Known limitations to investigate when relevant:

1. `parseTelemetry` lacks strict schema validation; unrelated JSON objects can refresh connection status with null fields.
2. Outputs initialize to zero and can retain old values after partial messages/disconnect. Unknown, stale and measured OFF need distinct handling.
3. Commands update requested state optimistically, without firmware ACK; incoming input fields are not reconciled into confirmed state.
4. Telemetry older than two seconds ends dashboard flow emulation. Check the display and physical valve state independently after a communication loss.
5. TestRunner does not automatically apply `selectedTest.faultMode` on start; explicit fault steps do. Automatic flow/refill can interfere with no-flow/stuck-level tests. Inspect the actual steps before trusting results.
6. Logs are held in React state and exported manually, not persisted in a database or recorded as a complete high-resolution event stream.
7. Some comments are stale: context comments deny automatic level recovery while the code implements refill and LP automation.

## 8. Serial contract

Sources: sketch, `serialProtocol.js`, `useSerial.js` and context. Transport is **115200 baud, newline-delimited JSON**, one command per line. Older combined-state examples in documents are not the current protocol.

```json
{"cmd":"set_temp","value":"hot"}
{"cmd":"set_lp","value":"full"}
{"cmd":"set_flow1","value":"good"}
{"cmd":"set_flow2","value":"no_flow"}
{"cmd":"btn_press","group":"g1","btn_index":0}
```

| Command | Intended values |
|---|---|
| `set_temp` | `cold`, `hot`, `missing` |
| `set_lp` | `full`, `low` |
| `set_flow1`, `set_flow2` | `good`, `no_flow`, `meter_test` |
| `flow_keepalive` | Renews armed brew channels without restarting them |
| `btn_press` | Group `g1`, `g2`, `hw`; index 0–4 for group buttons; hot-water branch ignores index |

Firmware uses a 512-byte buffer, consumes at most 64 bytes per loop and discards oversized lines until newline. Invalid JSON is ignored. Value validation is permissive: unrecognized temperature selects open, LP selects open, and flow selects off. Brew flow has a three-second watchdog. The protocol lacks an ACK, structured error, version and session handshake.

Telemetry arrives about every 500 ms and contains `t_ms`, `pm`, `ev1`, `ev2`, `evl`, `heater`, `evhw`, `lp`, `flow1_hz`, `flow2_hz`, `flow1_mode`, `flow2_mode`, `temp_c`, `pressure_switch`, `pressure_bar`, `fault`. The parser maps snake_case to camelCase.

- `t_ms` is MCU uptime, not wall-clock time.
- Detector bits normalize active-low input to `1 = active`.
- LP and flow describe emulation/requested state, not independent sensor measurements.
- Temperature is state-derived: hot gives 92, otherwise 20, including missing.
- Pressure switch is unknown, pressure is placeholder zero, fault is placeholder none.
- Unwired heater state needs separate availability handling.

Protocol changes must update firmware, parser/builders, state mapping, components, scenario definitions and documentation together. Preserve units, direction, polarity and unknown-state semantics.

## 9. Firmware and hardware contracts

This is a navigation summary of [document 20](../aurelia-hil/20_current_wiring_map.md), not a live wiring procedure. `P` denotes board terminals in that map; `BTN20` is the separate button connector. Arduino D pins are a third numbering system.

| Function | Arduino/module | Selected connection |
|---|---|---|
| Hot | D3 / relay IN1 / 5 kOhm | P18–P15 sensor pair |
| Cold | D2 / relay IN2 / 150 kOhm | P18–P15 sensor pair |
| LP full | D4 / relay IN3 | P13–P14 contact |
| G1 flow | D5 / LCA710 | Aurelia Inputs 26 DOS1 / 25 GND1 |
| G2 flow | D6 / operation reported, driver model unspecified | Aurelia Inputs 23 DOS2 / 22 GND2 |
| G1 buttons | D30–D34 / IN4–IN8 | BTN20: 1–5, 12–5, 3–5, 2–5, 1–7 |
| G2 buttons | D35–D39 / IN9–IN13 | BTN20: 1–16, 12–16, 16–3, 16–2, 1–18 |
| Hot-water button | D40 / IN14 | BTN20: 13–17 |
| EVHW detector | D25 / SO1 | L1 from P7 |
| EVL detector | D24 / SO2 | L2 from P6 |
| PM detector | D26 / SO3 | L3 from P5 |
| EV2 detector | None (D23 unwired) | Not monitored |
| EV1 detector | D22 / SO5 | L5 from P1 |
| Heater detector | D27 / SO4 | L4 from P10 |

IN15/IN16 and flow supply P27 are unused by the selected emulator connections. Button-matrix commons are not logic ground. Detector N1–N5 belong to AC neutral, not MCU ground.

Sketch behavior to preserve or explicitly revise:

- Relay inactive levels are preloaded before output mode; startup is cold, level low, no flow, buttons released.
- Temperature switching is break-before-make.
- Buttons use independent 250 ms release timers. An already-active button ignores a repeat; distinct buttons can overlap. Relay release does not stop a brew.
- Brew pulses require PM and the group valve. The dashboard sends `flow_keepalive` about once per second while flow is requested and telemetry is live. The Mega disarms on loss of the active water path or after three seconds without renewal.
- A browser's attempted stop after disconnect cannot replace an MCU watchdog.

Project-established electrical constraints:

- No direct board mains/unknown-pin connection to Arduino, USB or the host. Outputs require the selected rated isolation interface.
- External 5 V / 2 A powers relay screw VCC and detector logic VCC; Arduino remains USB-powered. Shared logic ground is not board ground or neutral. Do not casually bridge external power onto Mega 5 V.
- Keep Mega logic ground isolated from the Aurelia flow references. The original PC817 drawing predates the Group 1 LCA710.
- Never select both temperature resistors together. NTC resistance direction was observed; that does not calibrate the chosen hot threshold.
- Historical unloaded 155–166 VAC readings do not establish active load drive. Keep measurement context.
- Real high-power loads and pressurized water are outside the first prototype.
- A physical emulator must be the alternative controller, not electrically paralleled with the real board. Low-voltage GPIO cannot directly replace AC detector inputs; document any bypassed stage as untested.

## 10. Tests and evidence

| Scenario | Purpose |
|---|---|
| `POWER_ON_001` | Startup |
| `G1_BREW_001` | Group 1 normal brew |
| `G2_BREW_001` | Group 2 normal brew |
| `G1_NO_FLOW_001` | Missing Group 1 flow feedback |
| `LEVEL_LOW_001` | Refill demand |
| `LEVEL_STUCK_LOW_001` | Sustained low-level fault |
| `HEATER_NO_RISE_001` | Heating fault, conditional on valid sensing |

Current export fields: `test_id`, `timestamp`, `machine_state`, `expected_outputs`, `actual_outputs`, `simulated_inputs`, `fault_injected`, `result`, `note`, `ai_diagnosis`. Preserve meanings when extending exports. The shared scope also calls for run mode, identities/versions and capture provenance; these are not all implemented.

Keep pass, fail, needs-review and unsafe-to-test distinct. Sending a command is not proof of applied input. An injected simulation fault is not proof the board reported that fault.

## 11. Commands and verified baseline

From repository root in PowerShell:

```powershell
Set-Location -LiteralPath '.\hil-dashboard'
npm ci
npm run dev
# Stop the server before using this terminal for other commands.
npm run build
npm run lint
npm run preview
```

`npm ci` is the lockfile-based installation option; it was not needed/run for this review. Avoid reinstalling dependencies for documentation-only changes. There is no dashboard `npm test` script. Use Vite's printed URL: README mentions 5174, but the config does not pin that port.

For the earlier prototype, use its own directory and package:

```powershell
Set-Location -LiteralPath '.\other-projects\prototypes\simulator-original'
npm install
npm run dev
```

For the revised demo, use `other-projects/prototypes/simulator-revised/`. Each prototype declares its available scripts in its own `package.json`.

| Check | Review result |
|---|---|
| Tool versions | Node v24.13.0, npm 11.8.0, Python 3.11.9 observed; not a declared minimum-support matrix |
| Dashboard build | Passed: Vite 5.4.21, 1917 modules. Initial sandbox esbuild `spawn EPERM` was resolved by a permitted retry |
| Dashboard lint | Failed: 12 errors, 1 warning; includes unused declarations, `Date.now` render purity, hook declaration/dependency issues, empty catches and context/export organization |
| Generated drawing consistency | Read-only regeneration matched four BDFs, four preview SVGs and two wiring SVGs after line-ending normalization |
| Native blueprint validator | ENOENT: required `aurelia_hil_blueprint.v` missing |
| Firmware compile | Not run; arduino-cli absent from PATH; ArduinoJson version not pinned by sketch |
| Browser/serial/bench testing | Not performed; no firmware upload or powered hardware interaction |

Do not fix unrelated lint issues during instruction-document work. Later code work should compare with the current baseline instead of treating every failure as newly introduced.

### Drawing generation

`docs/aurelia-hil/quartus-blueprint/` is a wiring drawing project, not a working FPGA design. QPF/QSF device settings are scaffolding. Four BDFs cover overview, sensor/relay contacts, power/isolation and buttons.

```powershell
# These overwrite generated files; use for an intended drawing update only.
node .\docs\aurelia-hil\quartus-blueprint\generate-blueprint.cjs
node .\docs\aurelia-hil\quartus-blueprint\generate-wiring-guides.cjs

# Requires native Quartus conversion outputs; consult the local README.
node .\docs\aurelia-hil\quartus-blueprint\validate-blueprint.cjs
```

The blueprint generator owns BDF/layout/preview output. The wiring-guide generator derives parent relay/detector SVGs from document 20. `render-previews.ps1` optionally renders generated layout with Windows System.Drawing. Update generator inputs rather than only generated copies. Consistency checking is not electrical validation.

## 12. Worktree and artifact discipline

The tree already contained edits to scope/overview/preparation documents, HIL README, InteractiveMachine, context, brewControl and firmware, plus untracked presentation/scope/output artifacts. Preserve existing work. Do not reset, stage, commit, reformat or rewrite it merely to create instructions.

The root `.gitignore` excludes dependencies, builds, environment files, local tooling, `tmp/`, `output/` and selected wiring exports. Check `git status --short` before staging.

README recommends task branches, small commits and PR review before merging to main. This is workflow guidance, not permission to push, publish or merge without a corresponding request.

Historical deck inconsistencies include 75% versus 80% on success criteria; three manufacturer references in the root versus ten in the criteria output; a Turkish template footer on slide 5; and October “Today” markers. Team lists also vary across artifacts. Do not infer current membership, approval or progress from those snapshots.

Inspect temporary editing scripts before rerunning them, especially `tmp/update_scope_docs.py` and slide-edit scripts. Hardcoded historical content and targets are not a reliable regeneration source.

## 13. Turning this into the two instruction files later

Keep always-loaded instructions concise. Use this document as supporting context rather than copying it wholesale into both files.

**Shared core:** identity, role distinctions, active application path, authority by subject, evidence labels, hardware boundaries, protocol compatibility, preservation of user work and appropriate validation/reporting.

**Tool-specific layer:** only verified conventions for the intended Claude or ChatGPT/Codex environment: filename/location, instruction loading, shell/workspace and available tools. Do not assume `AGENT.md` and `AGENTS.md` are interchangeable or that a plain ChatGPT conversation automatically reads repository files. Verify conventions when those files are actually created.

Link changing pin maps, dependencies and review baselines instead of making them permanent rules. Do not invent team policies, blanket approval requirements, coding standards, testing frameworks, cloud infrastructure or LLM providers.

Suggested request for later:

> Read docs/project/PROJECT_AGENT_REFERENCE.md, then recheck current source, scope, wiring and existing instruction files. Draft separate files for Claude and my intended ChatGPT/Codex environment. Verify each product's filename and loading conventions. Keep project facts consistent, distinguish requirements from recommendations, preserve current edits, and link detailed sources. Retain the distinction between measured, simulated, implemented, planned and unknown behavior. Do not change application code or wiring while writing the instructions.

Draft acceptance checklist:

- [ ] Correct filenames/locations for the intended tools; no accidental conflicting instruction files.
- [ ] Dashboard and demos clearly distinguished.
- [ ] No planned LLM/emulator/virtual-interface capability labeled implemented.
- [ ] Wiring authority stated without claiming all connections validated.
- [ ] Firmware flags, diagnostic pulse rate and duration overrides rechecked.
- [ ] Commands use correct directories; no nonexistent test command.
- [ ] Unknown/stale/placeholder state cannot become confident measured evidence.
- [ ] Software checks and physical validation remain distinct.
- [ ] User changes and generator ownership are preserved.
- [ ] Task reports explain changes, checks and remaining limits.

## 14. Coverage and limits of this review

This is a repository-wide review of authored software/configuration, project documents, hardware design sources, prototypes and reference artifacts. It does **not** claim manual validation of every dependency file, catalog price or image label.

| Material | Coverage |
|---|---|
| Dashboard | Source/configuration review across context, hook, domains and components; package metadata, build and lint |
| Firmware and HIL docs | Full sketch and documents 01–20 plus index; generators/config/validator and generated-text consistency |
| Root/planning docs | Content and scope/status conflict review |
| Both prototypes | Source/package review; distinction from serial-connected operation |
| PDFs | All 11 opened and text extracted; converted references and relevant parts/alarm sections consulted; dense catalog rows not individually validated |
| PPTX | Slide text extracted across nine decks including template, outputs and backups; version differences inspected, not complete visual QA of every slide |
| Raster material | All 131 non-dist images in the review inventory surveyed through contact sheets; no fresh measurements or full-resolution transcription of every label |
| Temporary/drawing artifacts | Artifact roles and authored generation sources examined; derivative extracts are not independent evidence |
| Dependencies/builds/Git internals | Excluded from detailed source reading; manifests/lockfiles and relevant build output provide context |

PDF extraction loses drawing connectivity and some table layout; several MCD pages contain little extractable text. The conversion report flags these limitations. Meter/oscilloscope frames need setup context before numerical findings become validated contracts. This reference does not derive new wiring or calibrated pulse behavior from thumbnails.

Refresh the date and evidence after protocol/pin changes, diagnostic-mode changes, scope decisions, new measured data, architecture additions or check-baseline changes. Do not carry old validation results forward as if they were rerun.
