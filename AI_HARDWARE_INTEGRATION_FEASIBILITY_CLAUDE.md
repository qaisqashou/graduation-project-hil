# AI-Powered Hardware Diagnostics, Monitoring and Self-Repair: Feasibility Report

**Project:** ECB-HIL-AI, the HIL test rig for the Nuova Simonelli Aurelia Plus board `04900714 / 8NS00714`
**Date:** 24 November 2026
**Status:** Research and feasibility analysis only. No code, firmware, wiring or configuration was changed. The only new file is this report.

**Question:** Can Codex, Claude Code or another AI agent communicate with this rig's hardware, monitor it, diagnose problems and help repair them in real time? If so, what is the best way to do it with the existing architecture?

**Short answer: PARTIALLY.** An AI agent can be connected *indirectly* through the existing USB serial link. With a small host-side software bridge and no new hardware, it can monitor the rig, diagnose problems, run approved low-voltage tests and propose, deploy and roll back firmware fixes. It cannot see what the Aurelia actually received, read the board's own alarms, confirm wiring or component faults, or repair hardware. Fully autonomous self-repair of the physical loop is not recommended, and the project's scope currently excludes it. Section 16 gives the full verdict.

---

## How to read this report

**Feasibility classes** (used throughout):

| Class | Meaning |
|---|---|
| **A** | Fully feasible with the existing project, as it stands today |
| **B** | Feasible with software modifications (firmware, dashboard or a new host program), no new hardware |
| **C** | Feasible with additional hardware |
| **D** | Not feasible, or not recommended |

**Evidence labels** follow the project convention in [PROJECT_AGENT_REFERENCE.md §3](docs/project/PROJECT_AGENT_REFERENCE.md):

- **measured**: on the bench, with the date.
- **implemented in source**: true of the code, not proof of what is flashed.
- **selected design**: from the wiring map, with bench checks still pending.
- **verified in this review**: something I ran on this PC on 24 Nov 2026.
- **external doc**: a cited official source.
- **community source**: forums or small repositories.
- **inferred**.
- **planned**.
- **unknown**.

---

## 1. Executive summary

1. **Connection path.** The AI agent runs on the PC that is USB-connected to the Arduino Mega. It reaches the hardware only through software on that PC, never directly. The Mega runs the deterministic real-time loop. The agent is a *supervisor* that works on a timescale of seconds, not part of the control loop.
2. **Main architectural blocker.** Today the dashboard owns the serial port inside the browser via Web Serial ([useSerial.js:30-31](hil-dashboard/src/hooks/useSerial.js#L30-L31)), and a Windows COM port can be opened by only one process. Opening the port also resets the Mega, which drops the temperature, level and flow inputs that the board sees. An agent therefore cannot attach alongside the dashboard. The fix is a small **HIL bridge**: one long-running local program that owns the port, records every event to disk and serves both the dashboard and the AI agent.
3. **Agent interface.** The agent talks to the bridge through a project-specific **MCP server** with an allowlisted set of tools. Claude Code and Codex both support local MCP servers and per-tool approval. The repository already gives both agents the same instructions: [CLAUDE.md](CLAUDE.md) and [AGENTS.md](AGENTS.md) both point to [AGENT.md](AGENT.md).
4. **Existing hardware is sufficient** for Levels 1–3. No ESP32, Raspberry Pi, Wi-Fi module or MQTT broker is required. Two cheap optional additions would add real value:
   - **a USB camera aimed at the Aurelia display**, because the board's own alarms (for example `DOSER ERR`, `REFILL ERROR`) appear only there. The HIL has no alarm input.
   - **a physical "AI control enable" switch**, so write actions need a person at the bench.
5. **What the AI can and cannot know.** It can directly verify code, builds, what the Mega reports and command acceptance. It can only *infer* what the Aurelia received and whether wiring or components are faulty. Confirming those needs physical measurement. The project rule in [AGENT.md](AGENT.md) already says this: "A dashboard value can show what was commanded. Confirming what the Aurelia received requires evidence from the board side."
6. **Firmware repair loop.** This is practical today on the build side. In this review the current sketch compiled with the Arduino IDE's bundled `arduino-cli` 1.4.1, using **19,484 B flash (7%)** and **1,160 B RAM (14%)** (verified in this review). Upload, verification and rollback need a version banner in telemetry, an archive of flashed builds and human approval gates.
7. **Recommended scope.** For semester 1, build Level 1 plus read-only Level 2: the bridge, persistent event logs, firmware identity and read-only MCP tools. This also closes the logging gap already recorded in [doc 19, F09](docs/aurelia-hil/19_hil_dashboard_followup_review.md#L151-L163) and produces the event-timestamped data the emulator validation contract requires ([TWO_SEMESTER_SCOPE.md:84](docs/project/TWO_SEMESTER_SCOPE.md#L84)). Approved actuation (Level 3) can follow if time allows. Keep Level 4 for the semester 2 virtual (software-in-the-loop) path, where no hardware is at risk.

---

## 2. Current project architecture

### 2.1 As-built data path

```mermaid
flowchart LR
  AUR["Aurelia board 04900714<br/>mains-powered, no real loads"]
  subgraph IF["Protected interface - selected design"]
    DET["8-ch AC detector<br/>L1-L5 / SO1-SO5"]
    REL["16-ch relay board<br/>IN1-IN14, dry contacts"]
    OPT["PC817 module<br/>CH1-CH2"]
  end
  MEGA["Arduino Mega 2560<br/>hil_firmware.ino"]
  WEB["Chrome or Edge<br/>React dashboard<br/>Web Serial, state in memory"]
  OP(("Operator"))
  AUR -->|"AC outputs P1, P2, P5, P6, P7"| DET
  DET -->|"D22-D26, active LOW"| MEGA
  MEGA -->|"D2-D4, D30-D40"| REL
  REL -->|"sensor P13-P18, BTN20 pairs"| AUR
  MEGA -->|"D5, D6"| OPT
  OPT -->|"OUT/G to P26/P25, P23/P22"| AUR
  MEGA <-->|"USB serial 115200, NDJSON<br/>exclusive port"| WEB
  OP --> WEB
  OP -.->|"reads display alarms"| AUR
```

Sources: [20_current_wiring_map.md](docs/aurelia-hil/20_current_wiring_map.md), [hil_firmware.ino](hil_firmware/hil_firmware.ino), [hil-dashboard/README.md](hil-dashboard/README.md).

### 2.2 Component inventory relevant to AI integration

| Layer | What exists | Relevance to AI | Evidence |
|---|---|---|---|
| Device under test | Aurelia `04900714`. Outputs EV1, EV2, PM, EVL and EVHW measured at about 234 V AC when active | The AI only ever sees these through isolated detectors | measured 2026-08-26, [doc 10:99-117](docs/aurelia-hil/10_test_scenarios_and_fault_injection.md#L99-L117) |
| Output sensing | Detector SO1–SO5 to D25, D24, D26, D23, D22. SO6–SO8 spare. Heater D27 reserved but **unwired** | The only genuine *measurements* the AI can read. An unwired D27 always reads "off" through its pull-up | selected design, [wiring map:33-48](docs/aurelia-hil/20_current_wiring_map.md#L33-L48); [firmware:57](hil_firmware/hil_firmware.ino#L57) |
| Input emulation | Temperature hot/cold relays (IN1/IN2), level LP (IN3), 11 button relays (IN4–IN14), 2 PC817 flow channels | AI tests would actuate these. There is **no readback**: telemetry `lp` and `temp_c` repeat the commanded state | [firmware:288, 293](hil_firmware/hil_firmware.ino#L288); [wiring map:13-29](docs/aurelia-hil/20_current_wiring_map.md#L13-L29) |
| Microcontroller | Arduino Mega 2560 on USB power, 115200 baud, line-based JSON | The transport the agent would use, through the bridge | implemented in source, [firmware:125](hil_firmware/hil_firmware.ino#L125) |
| Firmware safeguards | Inactive levels preloaded at boot; break-before-make temperature switching; 250 ms button releases; flow only while PM and the group valve are on; 3 s host-loss timeout for normal flow; 12 s meter-test limit; oversize and invalid line rejection | Good base for hard interlocks below the AI | [firmware:128-152, 176-188, 84](hil_firmware/hil_firmware.ino#L128-L152); [FlowPulse.h:27-28, 59](hil_firmware/FlowPulse.h#L27-L28) |
| Telemetry | Every 500 ms: `t_ms`, the 5 detector bits plus heater, LP, flow Hz and mode, `temp_c`, placeholders. No version, sequence number, ACK or edge events | Sampling limits time resolution. No way to prove which firmware is running | [firmware:122, 277-300](hil_firmware/hil_firmware.ino#L277-L300); [agent reference:211](docs/project/PROJECT_AGENT_REFERENCE.md#L211) |
| Dashboard | React and Vite. Web Serial; reducer state; 1 s physics tick; 100 ms dose controller; refill automation; pump-alone and valve-timeout checks; 7 test cases; rule-based diagnosis | The rules and test definitions are plain ES modules that a Node bridge could reuse | [HilContext.jsx](hil-dashboard/src/context/HilContext.jsx), [diagnosisRules.js](hil-dashboard/src/domain/diagnosisRules.js), [testCases.js](hil-dashboard/src/domain/testCases.js) |
| Logs | Held in React memory; manual JSON/CSV export; rows created only when a result is clicked | No history the AI can query. Lost on page refresh | [Logs.jsx:41-74](hil-dashboard/src/components/Logs.jsx#L41-L74); [doc 19 F09](docs/aurelia-hil/19_hil_dashboard_followup_review.md#L151-L163) |
| "AI" today | Local deterministic rules with evidence labels and safety levels. LLM integration marked "Planned" | Already the structure an LLM should extend | [AIDiagnostics.jsx:266-273](hil-dashboard/src/components/AIDiagnostics.jsx#L266-L273); [diagnosisRules.js:12-25](hil-dashboard/src/domain/diagnosisRules.js#L12-L25) |
| Host | Windows 11 laptop with Node 24.13.0, Python 3.11.9 (no `pyserial`) and the Arduino IDE's bundled `arduino-cli` 1.4.1, `arduino:avr` 1.8.8 and ArduinoJson 7.4.3. No board was connected during the review. Doc 18 names a Raspberry Pi 5 (4 GB) as the host, but ownership is not confirmed, and the data table says "Laptop first, Raspberry Pi optional" | The agent, bridge and build tools would all run here | verified in this review; [doc 18:32](docs/aurelia-hil/18_full_hil_connection_blueprint.md#L32); [data table:63](docs/aurelia-hil/Aurelia_MCD_Project_Data_Table.md#L63) |
| Wireless | None. The Mega has no radio; the only link is USB | Any wireless access has to go to the *host* | [wiring map:99](docs/aurelia-hil/20_current_wiring_map.md#L99) |

---

## 3. Technical feasibility analysis

### 3.1 Direct answers to your questions

| Question | Answer |
|---|---|
| Can Codex connect directly or indirectly to my hardware? | **Indirectly, yes (B).** The agent runs on the USB-attached PC and reaches the Mega through a bridge program. A direct connection is not possible: an AI agent cannot run on a microcontroller with 8 KB of RAM. It must never be connected to the Aurelia itself. |
| Can it communicate through Wi-Fi or USB in real time? | **USB: yes (A link, B software).** **Wi-Fi to the Mega: no.** It has no radio, and adding one is not recommended (§3.4). **Wirelessly from another computer: yes, with no new hardware**, by reaching the *host* through Claude Code Remote Control or SSH. "Real time" here means supervisory: 2 Hz telemetry now, millisecond-stamped events after a firmware change, and AI decisions in seconds. The Mega keeps the millisecond loop, such as the 27 ms flow half-period ([FlowPulse.h:60](hil_firmware/FlowPulse.h#L60)). |
| Can it monitor sensors, relays, inputs and outputs? | **Partly (B).** It can monitor board outputs on 5 of 6 detector channels; heater is unwired. Relays and other inputs are visible only as *commanded* state, because nothing reads them back. The rig has no physical sensors; the "sensors" are emulations. |
| Can it diagnose hardware, wiring, communication and software problems? | **Software and communication: yes (A/B).** **Wiring and hardware: it can rank hypotheses and design tests that tell them apart (B), but confirmation needs physical inspection.** |
| Can it run safe diagnostic tests and verify the results? | **Yes, with software modifications (B)**, limited to allowlisted actions on the low-voltage side with human approval. Verification is limited to what the detectors show, plus the board display read by a person or an optional camera. |
| Can it find firmware bugs, propose fixes and deploy approved corrections? | **Finding and proposing: yes today (A).** **Compiling: yes today (A, verified).** **Deploying safely: B.** The upload mechanism exists, but verification needs firmware identity in telemetry, an approval gate and an archived build for rollback. |
| Existing hardware, or additional components? | **The existing hardware is sufficient for Levels 1–3.** Optional additions: a USB camera for the display and an enable switch (§8). |
| Limitations, risks, costs and difficulty? | See §3.6 (levels), §11 (safety) and §12 (cost). |
| Best architecture? | A local **HIL bridge** owning the COM port, plus a **project MCP server**, plus a local Claude Code or Codex session, with gates in firmware, the bridge and the agent (§9). |

### 3.2 Capability classification

| # | Capability | Class | How it would work in this project | Evidence |
|---|---|---|---|---|
| 1 | Communicate with the hardware in real time | **B** | The bridge owns the port and the agent calls tools. Responses are supervisory (seconds), not closed-loop | [useSerial.js:30-31](hil-dashboard/src/hooks/useSerial.js#L30-L31); §3.7 |
| 2 | Read sensor measurements | **B (limited)** | The only measurements are the detector bits. `lp` and `temp_c` repeat commands, and `pressure_*` and `fault` are placeholders. Tools must label each field's source | [firmware:288-296](hil_firmware/hil_firmware.ino#L288-L296); [agent reference:213-220](docs/project/PROJECT_AGENT_REFERENCE.md#L213-L220) |
| 3 | Monitor component and module status | **B (inferred)**; **C** for direct health signals | Modules report no health. The AI infers it from loop behavior, such as "button pressed, so EV1 and PM should follow within 3 s" | [brewControl.js:39](hil-dashboard/src/domain/brewControl.js#L39) |
| 4 | Read the current state of inputs and outputs | Outputs **B**; inputs **B** as commanded only, **C** for measured readback (not recommended now) | Readback of the board-side pins would need new isolation design | [wiring map:85](docs/aurelia-hil/20_current_wiring_map.md#L85) |
| 5 | Detect unexpected behavior | **B** | Reuse the existing checks (pump alone more than 2 s, valve open/close timeouts) and add an event log and AI review | [HilContext.jsx:413-425, 466-476](hil-dashboard/src/context/HilContext.jsx#L413-L425) |
| 6 | Identify communication failures | **B** (partly **A**) | Stale-telemetry detection exists (2 s). Add sequence numbers, a boot banner with reset cause, and parse-error counters | [brewControl.js:37](hil-dashboard/src/domain/brewControl.js#L37); [HilContext.jsx:406-411](hil-dashboard/src/context/HilContext.jsx#L406-L411) |
| 7 | Analyze serial output and logs | **A** for exported logs; **B** for live | The agent can read JSON/CSV exports today. Live analysis needs the bridge's event log | [Logs.jsx:41-74](hil-dashboard/src/components/Logs.jsx#L41-L74) |
| 8 | Detect incorrect wiring or configuration | Static cross-checks **A**; behavioral **B** (inferred); confirmation needs physical checks | This review already found stale documents and an untestable expectation (Appendix B). Behavioral signatures are listed in §10 | [CIRCUIT_CONNECTIONS.md §9](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md#L567-L590) |
| 9 | Identify defective components | Hypotheses **B**; confirmation by AI **D** | Needs a meter, scope or substitution, done by a person | [doc 09:30-39](docs/aurelia-hil/09_troubleshooting_rules.md#L30-L39) |
| 10 | Run safe diagnostic tests | **B** | Allowlisted scenario and signal tools; per-call approval; operator-granted control | [testCases.js](hil-dashboard/src/domain/testCases.js) |
| 11 | Identify firmware bugs | **A** | Static review plus compiling. An AVR simulation of the compiled sketch has run before | [agent reference:314-316](docs/project/PROJECT_AGENT_REFERENCE.md#L314-L316) |
| 12 | Modify and improve source code | **A** | Edits on a Git branch, reviewed as diffs | [AGENT.md](AGENT.md) |
| 13 | Compile and upload firmware with approval | Compile **A** (verified); upload **A** mechanically, **B** for safe gating | `arduino-cli compile`, then `upload --verify` and `upload -i <archived.hex>` for rollback (flags verified on v1.4.1) | §7.3 |
| 14 | Verify that a fix worked | **B** | Needs a firmware version in telemetry (the dashboard field exists but is always null) and scripted re-runs. The board's side is only partly observable | [HilContext.jsx:22](hil-dashboard/src/context/HilContext.jsx#L22) |
| 15 | Generate automatic diagnostic reports | **A** from exports; **B** live | Directly supports the semester target: "At least 80% of failed tests receive an explanation tied to actual log evidence" | [TWO_SEMESTER_SCOPE.md:95](docs/project/TWO_SEMESTER_SCOPE.md#L95) |
| 16 | Read the Aurelia's own alarm and display messages | **C** (camera) or a person | The HIL has no alarm input; messages appear only on the display | [firmware:296](hil_firmware/hil_firmware.ino#L296); [doc 10:80-83, 168-170](docs/aurelia-hil/10_test_scenarios_and_fault_injection.md#L80-L83) |
| 17 | Autonomous repair of hardware or wiring | **D** | Physical work stays with a person, using de-energized checks | [PROJECT_OVERVIEW.md:344-359](docs/project/PROJECT_OVERVIEW.md#L344-L359) |
| 18 | Firmware deployment without human approval | **D** (not recommended) | Changes what the device under test receives; see §11 | — |

### 3.3 What the AI can verify, what it can only infer, and what needs physical inspection

| AI can verify directly | AI can only infer | Requires physical inspection or measurement |
|---|---|---|
| Source code, diffs, build success, flash and RAM use | Whether a relay contact actually closed on BTN20 or the sensor pins | Continuity of each relay COM/NO route. 14 rows are flagged *NEEDS VERIFICATION* ([CIRCUIT_CONNECTIONS.md:606](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md#L606)) |
| What the Mega reports: detector bits, generator mode and rate, uptime | Whether the board accepted the PC817 pulses | Relay 14 contact type, NO14 or NC14 ([CIRCUIT_CONNECTIONS.md:552](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md#L552)) |
| That a command was parsed and accepted, *once ACKs exist* | Whether "all outputs OFF" means the board is idle, the detector is unpowered or the board is off | PC817 output topology and jumpers ([wiring map:85](docs/aurelia-hil/20_current_wiring_map.md#L85)) |
| Which firmware is running, *once a version banner exists* | Heater state (input unwired) | Detector rating, active-LOW polarity and shared-rail continuity ([wiring map:48](docs/aurelia-hil/20_current_wiring_map.md#L48)) |
| Timing between logged events, at the log's resolution | Root cause of board-side behavior, such as why the doser error occurred | Whether the external 5 V / 2 A supply is adequate ([wiring map:7](docs/aurelia-hil/20_current_wiring_map.md#L7)) |
| Consistency between code, wiring map and docs | Defective modules or components | Board display text, unless a camera is added |
| Rule matches against documented troubleshooting rules | | Anything on the mains side |

### 3.4 Connectivity options

| Option | Fit with the existing rig | Extra hardware | Assessment | Recommendation |
|---|---|---|---|---|
| **USB serial**: the existing 115200 baud line-based JSON link | Already wired and on the isolated logic side; the protocol already exists | None | Reliable and deterministic. Exclusive port; opening it resets the Mega | **Use it** as the only link to the Mega |
| **Wi-Fi at the host**: laptop or Pi on the LAN | No change to the rig | None | Remote *viewing* and *conversation* through Claude Code Remote Control (runs locally, controlled from a phone or browser) or SSH | **Use it** for remote monitoring. Keep write actions local (§11) |
| **Wi-Fi at the Mega**: ESP32 or Wi-Fi shield on Serial1 (D18/D19 are free) | New wiring on the logic side; ESP32 3.3 V logic needs level shifting from the Mega's 5 V TX; changes the canonical wiring map | ESP32 board and level shifter | Adds firmware, credentials and an attack surface for no gain, because the host is already beside the rig | **Not recommended (D)** |
| **Bluetooth**: HC-05 or BLE on the Mega UART | Same wiring impact as above | Module | Low bandwidth, pairing and security issues; no benefit | **Not recommended (D)** |
| **HTTP REST**: bridge on `127.0.0.1` | Software only | None | Simple request/response for status, run records and scenarios | **Use it** between the MCP server and the bridge |
| **WebSocket**: bridge to dashboard | Software only; replaces Web Serial in the dashboard | None | Push stream of telemetry and events; same message format | **Use it** for the dashboard |
| **MQTT** | Needs a broker | None (software broker) | Suits many rigs and remote fleets; excess complexity for one bench | **Not now.** Revisit for multi-rig work in semester 2 or later |
| **MCP**: Model Context Protocol | Software only | None | Supported by both Claude Code and Codex; typed tools; per-tool approval | **Use it** as the AI interface |
| **Custom CLI tools**, such as `hil status` | Software only | None | Works with any agent through its shell. Approvals depend on shell-command rules, which are easier to bypass | **Fallback** and for scripting or CI |
| **Generic third-party serial MCP servers** | Each would open the COM port itself, conflicting with the dashboard and resetting the Mega | None | Expose raw writes. One offers a `serial_force_release` tool that terminates the process holding the port, which could kill the dashboard mid-test | **Not recommended** for this rig (D). At most, one-off bench experiments with the dashboard closed |

**Can the rig be reached wirelessly while Codex or Claude Code is running?** Yes, through the host. The agent and bridge run on the USB-attached laptop. You connect from another device with Claude Code Remote Control, where the session keeps running on your machine and its MCP servers and tools stay available (Pro/Max/Team/Enterprise plans; API keys not supported), or through SSH. The Codex CLI and IDE run locally too. **Cloud agents (Codex cloud tasks, Claude Code on the web) run in remote containers and cannot reach a local USB device.** The Mega needs no radio.

### 3.5 The proposed 11-step self-diagnosis and repair workflow

| Step | Can it be automated? | Who or what | Notes for this project |
|---|---|---|---|
| 1. Detect an abnormal condition | **Yes** | Firmware, bridge rules and dashboard rules | Existing checks cover pump-alone, valve timeouts and stale telemetry. Add edge events and reset detection |
| 2. Collect diagnostic information | **Yes** | Bridge | Run record, event slice, firmware version, configuration, recent commands, optional display image |
| 3. AI receives and analyzes it | **Yes**, human-triggered recommended | Agent | An always-on agent costs money and is not needed on one bench |
| 4. Identify the most likely root cause | **Partly** | Agent | Ranked hypotheses with evidence labels. Hardware causes stay hypotheses until measured |
| 5. Propose a solution | **Yes** | Agent | Physical check steps for hardware; a code diff for software |
| 6. Modify software or firmware | **Yes**, on a branch | Agent | Interlock code gets extra scrutiny (§11) |
| 7. Review and approve | **No, human only** | Operator or developer | Mandatory |
| 8. Deploy | **Mechanically yes**, after approval | `arduino-cli` and the bridge | Needs the operator to release the port (maintenance state) and the Aurelia in an agreed state |
| 9. Safe verification test | **Partly** | Agent through allowlisted tools, operator present | Board-side outcome visible through the detectors; display read by a person or camera |
| 10. Confirm resolution | **Partly** | Agent proposes, human decides | Before-and-after comparison of event sequences and timing |
| 11. Roll back if verification fails | **Yes** for firmware and dashboard | `arduino-cli upload -i <archived.hex> --verify`, `git revert` | Confirmed by the version banner after rollback. The bootloader is never touched |

**Software self-repair versus hardware repair.** Steps 6 to 11 apply only to firmware, dashboard and bridge faults. For a wiring or component fault, the workflow ends at step 5: the AI gives the operator a numbered physical check (connector, pin, probe points, units, expected reading, de-energized continuity) in the format [AGENT.md](AGENT.md) already requires.

### 3.6 Implementation levels

| | **Level 1: Monitoring** | **Level 2: Diagnostics** | **Level 3: AI-assisted repair** | **Level 4: Supervised self-healing** |
|---|---|---|---|---|
| Feasibility now | **B**: small software additions | **B** (+ optional **C** camera) | **B**: build side **A** today | Physical loop: **D**. Software-only faults and the semester 2 virtual loop: **B** |
| Required hardware | None new | None. Optional USB camera | None. Optional enable switch | Same as Level 3 |
| Required software | Bridge (port owner, JSONL log, WebSocket), read-only MCP tools, dashboard transport adapter | Level 1 plus edge events, ACKs, reset cause, run records, diagnosis tool reusing `diagnosisRules.js`, report template | Level 2 plus control lock, allowlisted actuation tools, firmware archive, approval rules and hooks, verification scenarios | Level 3 plus automatic trigger, automatic rollback policy and regression suite. Simulation strongly advised |
| Required modifications | Firmware: version, sequence and boot fields (small). Dashboard: Web Serial to WebSocket | Firmware protocol additions. Bridge rules | Scenario requests routed through the dashboard's existing precondition checks. Host-loss safe-state policy | Scope change: currently excluded ([PROJECT_OVERVIEW.md:294](docs/project/PROJECT_OVERVIEW.md#L294), [TWO_SEMESTER_SCOPE.md:124](docs/project/TWO_SEMESTER_SCOPE.md#L124)) |
| Estimated cost | $0 hardware; existing AI plan | $0 (camera about $20–40 if added, estimate) | $0 (switch about $1–5, estimate) | $0 hardware; more AI usage |
| Difficulty | Low–medium | Medium | Medium–high | High |
| Key limitations | 500 ms sampling until edge events exist; commanded versus measured state | Board-side receipt and display remain inferred | Upload resets the Mega and changes the board's inputs; verification only partly observable | Cannot repair hardware; autonomous decisions on a mains-powered device under test are not justified |
| Safety risk | Very low (read-only). Only the one-time port reset at bridge start | Low | Medium: wrong inputs to the board, accidental button combinations, a bad flash | High for the physical loop; low for the virtual loop |
| Practical benefit | Persistent evidence; live AI-readable state; fixes doc 19 F09 | Evidence-linked failure explanations for the 80% target | Faster fix-test-verify cycles with an audit trail | Strong demonstration for semester 2 in the virtual interface |

### 3.7 Existing decisions that block or constrain integration

1. **The dashboard owns the serial port in the browser.** Web Serial is a browser API that needs a secure context and a user gesture. Windows COM ports are opened for exclusive access. The dashboard README already tells users to close the dashboard's port before using Serial Monitor ([README:109](hil-dashboard/README.md#L109)). → *Blocking for live AI access; solved by the bridge.*
2. **Opening the port resets the Mega.** Standard Arduino auto-reset on DTR (community sources, see Appendix A). After a reset the firmware restores cold temperature, low level, no flow and released buttons ([firmware:141-152](hil_firmware/hil_firmware.ino#L141-L152)). The board under test therefore sees its inputs change: temperature hot to cold, level full to low. → *Any tool that reopens the port invalidates a running test.* The bridge must open the port once and keep it open.
3. **The virtual machine model and dose logic live inside React** (in-browser state, [HilContext.jsx](hil-dashboard/src/context/HilContext.jsx)). If an agent writes signals behind the simulation's back, it will conflict with the dashboard's automatic level and flow logic ([HilContext.jsx:306-314, 437-453](hil-dashboard/src/context/HilContext.jsx#L306-L314)). → AI test requests should go *through* the dashboard's existing `pressGroupButton` precondition path in semester 1. The machine model should move to a shared headless module in semester 2, which the virtual interface needs anyway.
4. **Logs exist only in memory**, and a row is created only when a result is clicked ([doc 19 F09](docs/aurelia-hil/19_hil_dashboard_followup_review.md#L155-L157)). → The AI has no history to query.
5. **500 ms periodic telemetry.** Short events can be missed; the scope document requires event timestamps where timing matters ([TWO_SEMESTER_SCOPE.md:84](docs/project/TWO_SEMESTER_SCOPE.md#L84)).
6. **No firmware identity** in telemetry. → A deployment cannot be verified.
7. **No alarm or display input.** → The board's own diagnosis is invisible to software.
8. **Requested state is reported as if it were state.** `lp` echoes the command; `temp_c` is 92 or 20 depending on the command; heater is an unwired pull-up. → An AI could treat these as measurements unless tools label where each value comes from.
9. **Scope.** "Complete automatic repair diagnosis" is outside the first prototype. → Level 4 on hardware needs a supervisor decision; Levels 1–3 fit the existing "AI troubleshooting" deliverable.

---

## 4. Existing capabilities that can be reused

- **Isolated, low-voltage-only actuation.** Every action an AI could take happens on the logic side: relay coils, PC817 LEDs and detector reads. The board's 230 V outputs drive no real loads ([doc 06:33-36](docs/aurelia-hil/06_hil_interface_and_safety.md#L33-L36)). This bounds the physical risk of automated tests.
- **Defensive command parser.** Bounded buffer and per-loop work; invalid JSON ignored; a missing button index never defaults to button 1 ([firmware:94-118, 212-213](hil_firmware/hil_firmware.ino#L94-L118)).
- **Firmware-level timing safeguards.** 250 ms button release, flow gated by PM and the group valve, a 3 s host-loss timeout and a 12 s meter-test limit ([FlowPulse.h](hil_firmware/FlowPulse.h)).
- **Uptime in every telemetry line** (`t_ms`). A drop back to zero already reveals a Mega reset.
- **Test definitions with expected outputs** ([testCases.js](hil-dashboard/src/domain/testCases.js)) and **diagnosis rules with evidence and safety levels** ([diagnosisRules.js](hil-dashboard/src/domain/diagnosisRules.js)). Both are plain JavaScript modules a Node bridge can import.
- **A knowledge base that fits AI use.** Documents 08–10 define evidence labels, answer rules, a log format and dated bench observations ([08_ai_knowledge_base.md:102-112](docs/aurelia-hil/08_ai_knowledge_base.md#L102-L112)). AGENT.md already tells agents how to troubleshoot.
- **Agent instructions for both tools** ([CLAUDE.md](CLAUDE.md) → [AGENT.md](AGENT.md) ← [AGENTS.md](AGENTS.md)) and the installed `arduino-cli-skill` and `systematic-debugging` skills ([skills-lock.json](skills-lock.json)).
- **A working local toolchain** (verified in this review), with large memory headroom for protocol additions.
- **Spare channels:** relay IN15–IN16, detector SO6–SO8, PC817 CH3–CH4, and many unused Mega pins (all except D2–D6, D22–D27 and D30–D40).

## 5. Missing capabilities

| Missing item | Impact | Needed for |
|---|---|---|
| A persistent port owner (bridge) | **Blocking** for live AI access | All levels |
| Persistent event log and run records | **Blocking** for evidence-based diagnosis; already a review finding | All levels |
| Firmware identity: version, Git hash, build time, boot banner, reset cause | **Blocking** for verifying a deployment | Levels 3–4 |
| Command ACK/NAK with reason | Important: "sent" is not "accepted" | Levels 2–4 |
| Edge-triggered detector events with `t_ms` | Important: timing resolution, emulator validation | Levels 2–4 |
| Telemetry sequence numbers | Detects dropped lines | Level 1+ |
| Source labels on every field (measured, commanded, derived, unwired) | Prevents overconfident AI conclusions | Level 1+ |
| A defined safe state after host loss for *all* outputs. Today only normal flow times out; the temperature and level relays hold their last state | Needs a decision with you (Appendix C) | Level 3+ |
| A control lock (who may write: dashboard, agent or nobody) | Prevents conflicting commands | Level 3+ |
| Archive of flashed builds and a rollback procedure | Required for repair | Levels 3–4 |
| Board alarm or display capture | Board's own diagnosis invisible | Optional (camera) |
| Heater detector channel (SO6/D27 wiring) | `POWER_ON_001` and `HEATER_NO_RISE_001` cannot be verified (Appendix B) | Planned hardware task, independent of AI |
| MCU watchdog for firmware hangs | Not present; see §11 for the Mega bootloader caveat | Level 3+ (investigate) |

## 6. Hardware compatibility

| Component | Compatible as is? | Notes |
|---|---|---|
| Arduino Mega 2560 | **Yes** | USB serial is enough. 7% flash and 14% RAM used, leaving room for the protocol additions. Serial1 (D18/D19) is free but not needed. Whether the board is genuine or a clone is unknown; auto-reset behavior and the bootloader version may differ on clones |
| 16-channel relay board (low-level trigger) | **Yes** | AI actions map onto existing commands. During any Mega reset its pins float, which *should* release every relay on a low-level-trigger module (inferred; verify on the bench). The board under test will see "temperature missing, level low" until setup runs |
| PC817 module | **Yes** | Output topology and jumpers still need bench verification. The AI must label pulse acceptance as inferred until then |
| 8-channel AC detector | **Yes** | Active-LOW behavior to be verified on the real module. Spare SO6 can carry the planned heater signal |
| External 5 V / 2 A supply | **Yes, capacity unverified** | If switching relays browns out the logic side, reset-cause reporting would show it |
| Host laptop (Windows 11) | **Yes** (verified) | Runs the agent, bridge, dashboard and `arduino-cli`. Recommended host for semester 1 |
| Raspberry Pi 5, 4 GB (named in doc 18) | **Yes, if owned** | Claude Code supports ARM64 with at least 4 GB RAM (external doc), so a 4 GB Pi meets the minimum but is tight with a browser, bridge and agent. Not needed if the laptop is used |
| Aurelia board | **No change** | No new connection of any kind. The camera, if used, only looks at the display |

## 7. Software requirements

### 7.1 Components to build (proposed, not implemented)

| Component | Proposed implementation | Why |
|---|---|---|
| **HIL bridge daemon** | Node.js 24 with `serialport` (v13.0.0) and `ws` (v8.23.0), listening on `127.0.0.1` only | Same language as the dashboard, so it can import `serialProtocol.js`, `testCases.js` and `diagnosisRules.js` as the single source of truth. Python with `pyserial` is an equal alternative but `pyserial` is not installed here |
| **Event log and run records** | JSONL files per day and per run: raw lines, commands with origin (dashboard, agent, operator), ACKs, edges, resets, firmware version, operating mode (`real_hil`, `emulator_physical`, `emulator_virtual`) | Satisfies doc 19 F09 and the scope's data contract ([TWO_SEMESTER_SCOPE.md:80-84](docs/project/TWO_SEMESTER_SCOPE.md#L80-L84)) |
| **HIL MCP server** | `@modelcontextprotocol/sdk` (v1.32.2), stdio transport. A thin client of the bridge's HTTP API that never opens the COM port | Agent restarts must not reopen the port and reset the Mega |
| **Dashboard transport adapter** | A WebSocket hook with the same `{connect, disconnect, sendCommand}` interface as [useSerial.js](hil-dashboard/src/hooks/useSerial.js). Keep Web Serial as a fallback mode | Minimal change to the rest of the dashboard |
| **Firmware protocol additions** | Boot banner (`fw`, `git`, `build`, `reset_cause`), `seq` on telemetry, ACK/NAK lines, edge events for detector changes, an `info` command | Verification, reset diagnosis, timing resolution |
| **Agent configuration** | `.mcp.json` (Claude Code) and `.codex/config.toml` (Codex); permission rules; a PreToolUse hook for uploads | Approval gates (§11) |
| **Firmware archive and scripts** | `firmware-releases/<version>/` with `.hex`, manifest, compiler and library versions, flash and RAM size | Rollback and traceability |
| **Optional: simulation regression** | Re-run the AVR simulation done earlier ([agent reference:315](docs/project/PROJECT_AGENT_REFERENCE.md#L315)) before every flash. Wokwi CI is possible but uploads firmware to the cloud | Catches regressions before hardware |

### 7.2 Proposed MCP tool surface

| Tool | Type | Level | Notes |
|---|---|---|---|
| `hil_status` | read | 1 | Latest values, each labeled by source (example below), data age, firmware version, reset count, control mode |
| `hil_events` (since, signals) | read | 1 | Slice of the event log |
| `hil_runs` / `hil_get_run` | read | 1 | Run records with commands, edges, verdicts |
| `hil_config` | read | 1 | Pin constants parsed from the firmware, plus links into the wiring map |
| `hil_diagnose` (run) | read | 2 | Runs the existing rules and returns matches with evidence and safety levels |
| `hil_display_snapshot` | read | 2 (optional C) | Camera image of the Aurelia display |
| `hil_run_scenario` (test_id) | write | 3 | Closed set from `testCases.js`. Executed through the dashboard's precondition checks |
| `hil_set_input` (signal, value) | write | 3 | Fixed value lists only: temperature `cold`/`hot`/`missing`; `lp` `full`/`low`; flow `good`/`no_flow`; `meter_test` separately gated |
| `hil_press_button` (group, index) | write | 3 | Fixed values only; the firmware enforces 250 ms; one button at a time |
| `hil_safe_state` | write, always allowed | 3 | Releases buttons, stops flow, applies the agreed safe state |
| *(none)* | — | — | **No raw serial write. No arbitrary durations. No combined button presses. No upload tool.** Uploads go through `arduino-cli` behind a separate gate |

Example of the source labels that `hil_status` would return:

```json
{
  "ev1":    {"value": 1,      "source": "measured: AC detector SO5 -> D22 (isolated)"},
  "pm":     {"value": 1,      "source": "measured: AC detector SO3 -> D26 (isolated)"},
  "lp":     {"value": "full", "source": "commanded: relay IN3, no readback"},
  "temp_c": {"value": 92,     "source": "derived from command, not measured"},
  "heater": {"value": null,   "source": "unwired: D27 has no detector connection"},
  "age_ms": 180, "fw": "hil-fw 0.4.0+abc1234", "mode": "OBSERVE"
}
```

### 7.3 Agent-side capabilities (verified against official docs, Appendix A)

- **Claude Code:** local stdio, HTTP and WebSocket MCP servers, scoped through `.mcp.json`. PreToolUse hooks can return `allow`, `deny`, `ask` or `defer` and can match `mcp__<server>__.*`. Permission rules are evaluated deny, then ask, then allow; `ask` rules still prompt in auto mode. Bash rules match command text and do not catch, for example, `bash -c '...'`, so they cannot be the only safety barrier. Remote Control keeps execution local. The Agent SDK (Python and TypeScript) offers the same tools, hooks, MCP and permissions, using API-key authentication for products you build.
- **Codex:** MCP servers live in `config.toml` (`[mcp_servers.<name>]` with `command`/`args`, or `url`), with per-tool `approval_mode` and `enabled_tools`/`disabled_tools`. Sandbox modes are `read-only`, `workspace-write` and `danger-full-access`; approval policies include `on-request`, `never` and `granular`. Network access is off by default. On Windows the sandbox is MXC or WSL2. **The documentation does not cover serial or device access from the sandbox, so test it.** Cloud tasks run in OpenAI containers. One GitHub issue reports that MCP tool calls in non-interactive `codex exec` were cancelled because approvals could not be answered.
- **`arduino-cli` 1.4.1** (installed): `compile --build-path/--output-dir`, `upload -p COMx -b arduino:avr:mega --verify`, `upload -i <file.hex>` for rollback, and `monitor --timestamp`. This review compiled the current sketch to the scratchpad successfully.

### 7.4 Existing solutions surveyed

| Solution | What it offers | Status | Fit |
|---|---|---|---|
| `niradler/arduino-mcp` (Python, FastMCP, MIT) | `compile_sketch`, `upload_sketch`, port listing, serial monitor | Community; small (2 stars); no approval features | Useful reference; not for actuation here |
| `alxgmpr/serial-mcp` (Python, MIT) | Buffered serial sessions, `serial_force_release` | Community (7 stars) | Raw writes and force-release are unsafe for this rig |
| Other serial MCP servers found in search (Rust, Swift, PyPI) | Port read/write, PTY mirroring | Community, not individually verified | Same concern |
| Wokwi CI / `wokwi-cli` | Cloud simulation with serial assertions; scenarios in alpha | Commercial service | Optional pre-flash regression; consider data policy |
| Claude Code, Codex, MCP spec, `serialport`, `pyserial` | Official, maintained tooling | Generally available | Basis of the recommended design |

**No established product does "LLM-driven self-repair of a HIL rig".** That combination is an experimental concept, which is also what makes it a distinctive contribution if it is scoped carefully.

---

## 8. Additional component requirements

| Item | Required? | Purpose | Estimated cost | Wiring impact |
|---|---|---|---|---|
| None | — | Levels 1–3 work with the current rig | $0 | None |
| USB camera aimed at the Aurelia display | Optional, high value | Lets the AI read `DOSER ERR`, `REFILL ERROR` and `BOIL. PROBE` messages; turns "check the display" into evidence | about $20–40 (typical retail estimate, not verified) | None: no electrical contact with the board |
| "AI control enable" toggle or key switch on a spare Mega input (e.g. to logic GND) | Optional, recommended for Level 3 | Hardware interlock: write commands are refused unless a person at the bench enables them | about $1–5 (estimate) | One new logic-side input; would need a wiring map update and approval |
| Raspberry Pi 5 (4 GB) | Not required | Dedicated host only if you want the laptop free | $85–110 (2026 reports conflict; check the official price) | None |
| ESP32 or Bluetooth module | **Not recommended** | — | — | New logic-side wiring, level shifting |
| Mains emergency disconnect for the Aurelia | **Already a planned safety block**; status unknown | The real emergency stop. Software must never be the emergency stop | — | Mains side; follow existing rules ([doc 06:107](docs/aurelia-hil/06_hil_interface_and_safety.md#L107), [doc 18:127](docs/aurelia-hil/18_full_hil_connection_blueprint.md#L127)) |

---

## 9. Proposed architecture

### 9.1 Layers

| Layer | Proposed design |
|---|---|
| Hardware communication | The existing USB serial link. The bridge is the only process that opens the COM port |
| Data collection | The bridge writes every received line and every command to JSONL, with host time and `t_ms` |
| Diagnostics | Existing rules (`diagnosisRules.js`) run in the bridge and the dashboard. The LLM adds explanation, correlation with docs and test design |
| AI agent integration | Local Claude Code or Codex, connected to the HIL MCP server, with AGENT.md as instructions |
| Command execution | Allowlisted MCP tools → bridge control lock → dashboard precondition checks → firmware validation |
| Firmware update | `arduino-cli` behind an approval rule plus hook. The bridge releases the port only in MAINTENANCE mode, which only the operator can set |
| Verification and testing | Re-run scenarios from `testCases.js`; compare event sequences and timing; version banner check |
| Safety and permissions | Four layers: firmware interlocks, bridge modes and lock, agent permission rules and hooks, human approval. The optional hardware enable switch sits beneath all of them |
| Logging and monitoring | JSONL audit log of every agent tool call, approval and deployment |
| Backup and rollback | Archived `.hex` per version, `upload --verify`, Git for source. The bootloader is never modified |

### 9.2 Architecture diagram

```mermaid
flowchart TB
  subgraph MAINS["Board side - unchanged, never touched by software"]
    AUR["Aurelia 04900714"]
  end
  subgraph ISO["Existing isolation modules"]
    DET["AC detector SO1-SO5"]
    REL["Relay board IN1-IN14"]
    OPT["PC817 CH1-CH2"]
  end
  subgraph MCU["Arduino Mega - hard interlocks"]
    FW["HIL firmware<br/>allowed values only, 250 ms presses<br/>flow only with PM and EVx, host-loss timeout<br/>version banner, edge events, ACK/NAK"]
  end
  subgraph HOST["Host PC, USB-attached - laptop recommended"]
    BR["HIL bridge daemon<br/>sole COM-port owner<br/>modes: OBSERVE / CONTROL / MAINTENANCE"]
    LOG[("Event log JSONL<br/>run records, audit trail")]
    DASH["Dashboard<br/>WebSocket client, machine model"]
    MCPS["HIL MCP server<br/>allowlisted tools"]
    AG["Claude Code or Codex<br/>local session"]
    GATE["Permission rules<br/>PreToolUse hook"]
    BUILD["arduino-cli 1.4.1<br/>compile, upload with verify"]
    ARCH[("Firmware archive<br/>hex + manifest")]
    GIT[("Git branch<br/>reviewed diffs")]
  end
  OP(("Operator at bench"))
  CAM["Optional USB camera"]
  REMOTE["Phone or browser<br/>Remote Control or SSH"]

  AUR -->|"AC outputs"| DET
  DET -->|"D22-D26"| FW
  FW -->|"D2-D4, D30-D40"| REL
  REL -->|"dry contacts"| AUR
  FW -->|"D5, D6"| OPT
  OPT -->|"isolated pulses"| AUR
  FW <-->|"USB serial NDJSON"| BR
  BR --> LOG
  BR <-->|"WebSocket 127.0.0.1"| DASH
  MCPS <-->|"HTTP 127.0.0.1 + token"| BR
  AG <-->|"MCP stdio"| MCPS
  AG --> GATE
  GATE --> BUILD
  BR -.->|"releases port only in MAINTENANCE"| BUILD
  BUILD -->|"upload"| FW
  BUILD --> ARCH
  AG --> GIT
  OP -->|"grant control, release port"| DASH
  OP -->|"approve prompts"| AG
  AUR -.->|"display image"| CAM
  CAM -.->|"snapshot tool"| MCPS
  REMOTE -.->|"view and chat, writes need operator"| AG
```

### 9.3 Detect, investigate and resolve: sequence diagram

This example uses a realistic failure for this rig. Group 1 starts, the board closes EV1 after about 3 s, and the display shows `DOSER ERR`. The manual's doser rule mentions no doser signal "within first 3 seconds from delivery onset" ([doc 09:10](docs/aurelia-hil/09_troubleshooting_rules.md#L10)), and PC817 pulse acceptance is still unverified ([wiring map:85](docs/aurelia-hil/20_current_wiring_map.md#L85)).

```mermaid
sequenceDiagram
  autonumber
  actor OP as Operator
  participant DB as Dashboard
  participant BR as HIL bridge
  participant MG as Arduino Mega
  participant AU as Aurelia board
  participant AG as Claude Code or Codex
  OP->>DB: Start G1_BREW_001
  DB->>BR: btn_press g1 index 0, set_flow1 good
  BR->>MG: NDJSON commands, logged with origin
  MG->>AU: Relay IN4 closes BTN20 pins 1-5 for 250 ms
  AU-->>MG: EV1 and PM on via SO5 and SO3
  MG->>AU: PC817 CH1 pulses about 18.5 Hz on P26 to P25
  AU-->>MG: EV1 and PM off after about 3 s
  MG-->>BR: Edge events with t_ms
  BR->>BR: Rule flags early stop, saves run record
  Note over OP,AU: Display shows DOSER ERR, seen by operator or camera
  OP->>AG: Investigate the last run
  AG->>BR: hil_get_run and hil_events, read-only
  BR-->>AG: Timeline, firmware version, source labels
  AG->>AG: Match manual 3 s doser rule and open wiring checks
  AG-->>OP: Ranked causes with evidence labels and one safe test
  OP->>AG: Approve the slow meter test on flow 1
  AG->>BR: hil_set_input flow1 meter_test, approval prompt
  BR->>MG: set_flow1 meter_test, ACK returned
  OP->>OP: Measure DC volts PC817 OUT1 to output G, report readings
  alt Reading shows no switching
    AG-->>OP: Physical checks - jumpers, OUT1 and G routes, de-energized continuity
  else Switching is fine but board rejects pulses
    AG-->>OP: Evidence report, pulse format still unverified, propose scope capture
  else Fault traced to firmware or dashboard
    AG->>AG: Patch on branch, compile, simulate
    AG-->>OP: Diff for review
    OP->>BR: Set MAINTENANCE, port released
    AG->>MG: Upload with verify flag, approval prompt
    MG-->>BR: Boot banner with new version
    AG->>BR: Re-run G1_BREW_001, approval prompt
    alt Pass
      AG-->>OP: Before and after evidence report
    else Fail
      AG->>MG: Upload archived hex
      AG-->>OP: Rollback confirmed by version banner
    end
  end
```

For the meter step, the probe points are PC817 OUT1 (Aurelia P26 DOS1) and the output G beside it (P25 GND1), measured in DC volts. **Expected only if the selected pulse-to-ground topology is correct (unverified):** about 11.4 V while the optocoupler is off, the idle level measured on 2026-08-26 ([doc 10:232](docs/aurelia-hil/10_test_scenarios_and_fault_injection.md#L232)), and near 0 V while it conducts, alternating every 2 s for 12 s.

### 9.4 Firmware deployment and rollback gate

```mermaid
flowchart TD
  A["AI proposes patch on a branch"] --> B["Compile with arduino-cli<br/>record flash and RAM"]
  B --> C{"Builds and passes<br/>simulation or regression?"}
  C -- No --> A
  C -- Yes --> D["Human reviews diff<br/>interlock changes flagged"]
  D --> E{"Approved?"}
  E -- No --> A
  E -- Yes --> F["Archive current and new hex<br/>with manifest"]
  F --> G["Operator sets MAINTENANCE<br/>Aurelia in agreed state"]
  G --> H["Upload with verify"]
  H --> I{"Boot banner shows<br/>expected version?"}
  I -- No --> R["Re-upload archived hex"]
  I -- Yes --> J["Run allowlisted<br/>verification scenario"]
  J --> K{"Pass criteria met,<br/>no new anomalies?"}
  K -- No --> R
  K -- Yes --> L["Keep, log result,<br/>human signs off"]
  R --> M["Confirm previous version,<br/>log rollback"]
```

---

## 10. Realistic project-specific use cases

| # | Use case | Level | What the AI does | Limit |
|---|---|---|---|---|
| 1 | **Early stop or doser error after a brew** (§9.3) | 2–3 | Builds a timeline, matches the 3 s doser rule, separates "pulses not generated" (reported generator mode) from "pulses not accepted" (inferred), proposes the meter test | Board acceptance needs a meter or scope reading |
| 2 | **Detector liveness check.** "All outputs OFF" is ambiguous: board idle, detector unpowered, or board off | 2–3 | Runs an end-to-end check: set LP low, then expect EVL and PM. The board attempted refill within the first 30 s and raised `REFILL ERROR` after about 1 min 32 s ([doc 10:101-102, 135](docs/aurelia-hil/10_test_scenarios_and_fault_injection.md#L101-L102)) | Needs approval; changes the board's inputs |
| 3 | **Pump-alone flag triage.** The dashboard logs a fail when PM is on with no valve for 2 s ([HilContext.jsx:413-425](hil-dashboard/src/context/HilContext.jsx#L413-L425)) | 2 | Flags that this may be real board behavior. PM measured 234 V after `REFILL ERROR` while the EVL reading was an ambiguous 155 V ([doc 10:114-117](docs/aurelia-hil/10_test_scenarios_and_fault_injection.md#L114-L117)). Asks for a load-safe reading before blaming the detector | Root cause stays inferred |
| 4 | **Button mapping sweep** across the 11 button relays | 3 | Presses one approved button at a time, waits for the board to be ready, records which outputs respond (EV1 or EV2 plus PM, EVHW plus PM), presses Stop, and builds a mapping table. Mismatches become a de-energized continuity checklist covering the 7 relay routes and the Relay 14 NC/NO question flagged in [CIRCUIT_CONNECTIONS.md §9](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md#L567-L590) | Never press multiple buttons. Service and programming entry is out of scope. The reviewed manual reaches dose programming through menu keys, not the emulated group keys ([manual transcript:746-756](docs/references/transcripts/Aurelia%20User%20Manual.md#L746-L756)), but behavior on this exact board is unverified |
| 5 | **Static consistency audit** of firmware, dashboard and docs | 2 (A today) | Finds stale text and untestable expectations (Appendix B) | None |
| 6 | **Reset and brownout correlation** | 2 | With a reset-cause banner, correlates Mega resets with relay activity. A pattern would point to the unverified 5 V / 2 A supply or ground continuity | Needs the firmware addition; confirmation by measurement |
| 7 | **Evidence report for the 80% target** | 2 | For each failed run, writes an explanation tied to log lines, with uncertainty stated, and stores it in the run record (`ai_diagnosis` is null today, [doc 19:157](docs/aurelia-hil/19_hil_dashboard_followup_review.md#L157)) | Measures evidence coverage, not diagnosis accuracy |
| 8 | **Emulator comparison support** (semester 1) | 2 | Uses the same event logs and run modes to compare emulator and real-board sequences against frozen tolerances | Keep the reserved validation recordings **outside the agent's workspace**: read-only shell commands such as `cat` run without prompts, so permission rules are not a reliable barrier |

---

## 11. Safety and security requirements

**Principle: enforce safety at the lowest layer that can enforce it.** Agent permission rules are the weakest layer, because they match command text. The bridge holding the COM port exclusively turns a blocker into a safety feature: the agent cannot upload or write unless the bridge allows it.

| Requirement | Design for this rig |
|---|---|
| Read-only diagnostic mode | The bridge starts in **OBSERVE**, where write tools return an error. Level 1–2 deliverables contain no write tools at all |
| Human approval before hardware control | CONTROL is granted only from the dashboard by the operator (optionally only with the physical enable switch on). Each write tool is set to `ask` in Claude Code, or `approval_mode` in Codex. Never use `bypassPermissions` or auto-approval for hardware sessions; set `permissions.disableBypassPermissionsMode` to `"disable"` |
| Human approval before firmware deployment | (1) The bridge releases the port only in MAINTENANCE, set by the operator. (2) An `ask` rule for `Bash(arduino-cli upload *)`. (3) A PreToolUse hook that checks the bridge mode and the approved build hash. Layer 1 is the real barrier; layers 2–3 catch mistakes |
| Unauthorized remote access | Bridge and MCP listen on `127.0.0.1` only, with a random token. The WebSocket **checks `Origin`**, because any website open in the browser could otherwise talk to a localhost server. No port forwarding. Remote access only through Claude Code Remote Control (account-authenticated, local execution) or SSH keys. Write tools stay disabled while nobody is at the bench |
| Authentication and encryption | Localhost needs a token but not TLS. If LAN dashboard access is ever added: TLS plus authentication. No cloud agent, broker or relay |
| Emergency shutdown | The **physical mains disconnect** for the Aurelia remains the emergency stop. `hil_safe_state` is a convenience, not an emergency stop, and the AI is never the emergency stop |
| Electrical isolation | Unchanged. No new connection to board pins. The AI must follow the existing rules ([PROJECT_OVERVIEW.md:344-359](docs/project/PROJECT_OVERVIEW.md#L344-L359), [doc 09:41-49](docs/aurelia-hil/09_troubleshooting_rules.md#L41-L49)); mains-side work is never proposed as an AI action |
| Safe relay and actuator states | Keep the startup defaults ([firmware:141-152](hil_firmware/hil_firmware.ino#L141-L152)). Never both temperature relays (break-before-make exists, [firmware:176-188](hil_firmware/hil_firmware.ino#L176-L188)). Define a host-loss policy for the temperature and level relays (decision needed) |
| Hardware and software interlocks | Firmware: allowed-value checks, single-button presses, 250 ms limit, flow only with PM and EVx, meter-test limit. Bridge: control lock, rate limits, scenario allowlist, origin tags. Hardware (optional): enable switch |
| Watchdog timers | Host-loss: extend beyond flow and add a bridge heartbeat. MCU: the AVR watchdog is attractive, but some Mega 2560 bootloaders reportedly loop forever after a watchdog reset (community sources). Check the bootloader on *this* board first, or the board may need an ISP reflash |
| Communication failure handling | Sequence numbers, reset detection (`t_ms` restart or boot banner), stale flags in the data, reconnect without reopening the port. Mark runs with a reset as invalid |
| Firmware backup and rollback | Archive every flashed `.hex` with its manifest; `upload --verify`; confirm by banner; never touch the bootloader |
| Prevention of unsafe AI-generated commands | No raw serial tool; fixed value lists. Unknown values must be refused, not mapped to a default: today an unrecognized temperature value opens both relays, a "missing" sensor state ([agent reference:211](docs/project/PROJECT_AGENT_REFERENCE.md#L211)). Uploads are **not** routine: any reset changes the board's inputs (§3.7) |
| AI-specific risks | Treat device output and logs as data, not instructions. Changes to interlock code need explicit human review. Restrict file access around the reserved validation data (use case 8). Keep a full audit log of agent tool calls |

---

## 12. Estimated implementation cost

| Item | Cost | Basis |
|---|---|---|
| New hardware for Levels 1–3 | **$0** | Existing rig and laptop |
| Optional USB camera | about $20–40 | Retail estimate, not verified |
| Optional enable switch | about $1–5 | Estimate |
| Raspberry Pi 5, 4 GB (only if not owned and wanted) | $85–110 plus power supply | 2026 reports conflict; confirm on raspberrypi.com |
| Software libraries | $0 | Open source (`serialport`, `ws`, MCP SDK) |
| Claude Code | Included in Claude Pro ($20/month, or $17/month billed annually) and Max ($100/month) | claude.com/pricing, checked 24 Nov 2026 |
| Codex | Included in ChatGPT Plus ($20/month); higher tiers $100 and $200 | Codex pricing page |
| Optional AI inside the dashboard (API, per diagnosis) | Assume about 40k input and 3–10k output tokens: **Opus 5.5** about $0.22–0.36; **Sonnet 5.5** about $0.11–0.18; **Haiku 5.5** below $0.01. Prompt caching of the stable docs reduces input cost | Anthropic list prices ($/1M tokens, input/output): Opus 5.5 $4/$20, Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50 |
| Development effort (one developer, part-time, rough) | Level 1: about 1 week. Level 2: +1–2 weeks. Level 3: +1–2 weeks. Level 4: several weeks, best done on the virtual path | Estimate; depends on familiarity with Node and MCP |

If you already have a plan that includes Claude Code or Codex, the recommended MVP has **no additional monetary cost**. An API is only needed if you embed an assistant in the dashboard for other users.

## 13. Step-by-step implementation roadmap

These steps are proposed and none has started; they wait for your approval. The semester 1 schedule already runs emulator generation until 20 Dec 2026 and the demo on 13 Jan 2027 ([TWO_SEMESTER_SCOPE.md:104-116](docs/project/TWO_SEMESTER_SCOPE.md#L104-L116)), so Phases 1–2 are sized to *support* those deliverables rather than compete with them.

**Phase 0: Decisions (no code)**
1. Choose the host (laptop or Pi), the agent (Claude Code, Codex or both), the host-loss safe state, and whether to add the camera and the enable switch (Appendix C).
2. Confirm with the supervisor that AI monitoring and diagnosis count toward the "AI troubleshooting" deliverable, and that Level 4 on hardware stays out of scope.

**Phase 1: Level 1, AI monitoring (about 1 week)**
1. Add the firmware identity fields (`fw`, `git`, `build`, `reset_cause` banner; `seq`). Compile, note flash and RAM, archive the `.hex`.
   - **Expect:** RAM stays well below 50%. If not, reduce `String` use first.
2. Build the bridge: open the port once, write JSONL, serve a WebSocket on `127.0.0.1` with a token and an Origin check.
   - **Expect:** one boot banner per bridge start. If banners appear mid-run, investigate resets (use case 6).
3. Add a WebSocket transport to the dashboard alongside Web Serial.
   - **Expect:** identical behavior on the Interactive page. If it differs, compare message timing in the log.
4. Write the read-only MCP server (`hil_status`, `hil_events`, `hil_runs`, `hil_config`) and register it in the agent configuration.
   - **Exit criterion:** the agent answers "what is the current state and what happened in the last run" from live data, and restarting the agent does **not** reset the Mega (no new boot banner).

**Phase 2: Level 2, AI diagnostics (1–2 weeks)**
1. Add ACK/NAK and detector edge events to the firmware. Store run records per the scope's data contract.
2. Add `hil_diagnose`, reusing `diagnosisRules.js`, and a report template that writes `ai_diagnosis` into the run record.
3. Optional: the camera snapshot tool.
   - **Exit criterion:** for a deliberate `G1_NO_FLOW_001` run, the agent produces a report citing event lines, labeling every value by source, and naming the next physical check with probe points and units.

**Phase 3: Level 3, supervised actuation and repair (1–2 weeks, only if Phases 1–2 are stable)**
1. Add the control lock and the CONTROL and MAINTENANCE modes. Write tools go through the dashboard's precondition path. Optionally add the enable switch (wiring map update first).
2. Configure the approval rules, the upload hook, the firmware archive and the rollback script.
3. Run a mock fault: an intentional, reviewed firmware defect on a branch, such as a deliberately wrong telemetry field. Detect, fix, upload, verify by banner and scenario, then roll back once on purpose.
   - **Exit criterion:** every step is in the audit log, with each approval recorded.

**Phase 4 (semester 2): Level 4 on the virtual interface**
1. Move the machine model into a shared headless module (needed for the virtual interface anyway).
2. Let the agent iterate on emulator or dashboard code against automated software-in-the-loop tests, with automatic rollback, while hardware runs stay at Level 3.

## 14. Recommended minimum viable prototype

**"AI Bench Observer": Level 1 plus read-only Level 2.**

- **Includes:**
  - the firmware identity banner and sequence numbers;
  - the bridge, as sole port owner, writing JSONL;
  - the dashboard over WebSocket;
  - a read-only MCP server with `hil_status`, `hil_events`, `hil_runs`, `hil_config` and `hil_diagnose`;
  - one Claude Code (or Codex) configuration;
  - an AI-written diagnostic report for a real failed run.
- **Excludes:** all write tools, uploads, the camera, the switch and any wiring change.
- **Success criteria:**
  1. Over a full test session, the AI reads live state without causing a single Mega reset; banner count equals bridge starts.
  2. 100% of runs are persisted with commands, edges, verdicts and firmware version.
  3. For a deliberately injected `G1_NO_FLOW_001`, the report cites log lines, labels each value's source, and separates "commanded" from "board-received".
  4. The original manual workflow (dashboard plus Interactive page) behaves exactly as before.
- **Value:** closes doc 19 F09, creates emulator validation data, and gives a demonstrable "AI connected to physical hardware" feature with essentially zero added hardware risk.

## 15. Long-term development opportunities

- **Semester 2 software-in-the-loop self-healing.** With the virtual interface, the agent can run, fix and re-run the emulator and dashboard code automatically, and roll back on failure, with no hardware at risk. This is where Level 4 is realistic and impressive.
- **AI-assisted emulator generation** using the same tools: generate, compile, run against traces, compare. Respect the data split.
- **Another-board profile:** the bridge and MCP tools become board-agnostic once pin maps and signal profiles are configuration.
- **Display reading:** camera plus vision model to turn board alarms into log events, after validating readability.
- **Regression suite before every flash:** local AVR simulation, or Wokwi CI if cloud upload is acceptable.
- **Multi-rig or remote fleet monitoring:** this is where MQTT or a central log store would start to pay off.
- **Differentiation:** a HIL rig whose AI layer cites evidence, labels uncertainty and is gated by hardware-enforced approvals is unusual. The safety design is part of the contribution, not overhead.

## 16. Final recommendation and verdict

### Verdict: **PARTIALLY**

**Why not NO:** the essential pieces exist. There is a USB link carrying structured telemetry, isolated sensing of five board outputs, a defensive firmware command parser, documented test cases and rules, a knowledge base built for evidence-based AI, a working local compiler and uploader (verified today), and instruction files for both Claude Code and Codex. An agent can connect indirectly with **no new hardware**, monitor what the Mega reports, diagnose software and communication faults, design and run approved low-voltage tests, and propose, compile, deploy, verify and roll back firmware fixes. Levels 1–3 are realistic within the project's resources.

**Why not YES:**
1. The current browser-owned serial design blocks live AI access. A host-side bridge must come first.
2. The AI cannot observe what the Aurelia *received*. There is no readback of relay contacts or pulses, no alarm input, and the heater channel is unwired. Wiring and component faults therefore stay hypotheses until measured.
3. "Real time" means supervisory decisions in seconds, not control.
4. Self-repair applies to software only. Physical faults need a person.
5. Fully autonomous repair on a mains-powered device under test is neither safe nor within the current scope.

**Recommendation:**
1. Approve the MVP in §14, Level 1 plus read-only Level 2, for semester 1. It directly supports the logging finding, the 80% evidence target and the emulator validation data.
2. Add Level 3 supervised actuation and the firmware fix loop only after the MVP is stable, with the four safety layers in §11.
3. Place Level 4 in semester 2 on the virtual interface.
4. Do not add an ESP32, Bluetooth or MQTT.
5. Consider a camera on the display as the single most useful hardware addition.

---

## Appendix A. External sources

| Topic | Source | Type |
|---|---|---|
| Claude Code MCP (transports, scopes, `.mcp.json`, security notes) | https://code.claude.com/docs/en/mcp | Official, current |
| Claude Code hooks (`PreToolUse`, `permissionDecision`, MCP matchers) | https://code.claude.com/docs/en/hooks | Official, current |
| Claude Code permissions (deny→ask→allow, Bash rule limits, modes) | https://code.claude.com/docs/en/permissions | Official, current |
| Claude Code Remote Control (local execution, plans) | https://code.claude.com/docs/en/remote-control | Official, current |
| Claude Code setup (ARM64, 4 GB RAM minimum) | https://code.claude.com/docs/en/setup | Official, from search result |
| Claude Agent SDK (Python and TypeScript, MCP, hooks, permissions) | https://code.claude.com/docs/en/agent-sdk/overview | Official, current |
| Claude plans and pricing | https://claude.com/pricing | Official, checked 24 Nov 2026 |
| Claude API model pricing | https://platform.claude.com/docs/en/about-claude/pricing | Official |
| Codex MCP configuration | https://developers.openai.com/codex/mcp (now redirects to learn.chatgpt.com) | Official |
| Codex sandbox, approvals, cloud versus local | https://learn.chatgpt.com/docs/agent-approvals-security.md | Official |
| Codex configuration reference | https://developers.openai.com/codex/config-reference | Official |
| Codex pricing | https://developers.openai.com/codex/pricing | Official |
| Reported Codex `exec` MCP approval issue | https://github.com/openai/codex/issues/24135 | Issue report, unverified |
| MCP tools specification (human in the loop, untrusted annotations) | https://modelcontextprotocol.io/specification/2025-06-18/server/tools | Official specification |
| Web Serial API (secure context, user activation, browser-only) | https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API | Reference |
| Windows COM ports opened exclusively | https://learn.microsoft.com/en-us/windows/win32/devio/communications-resource-handles | Official |
| Arduino Mega 2560 hardware page | https://docs.arduino.cc/hardware/mega-2560/ | Official |
| Auto-reset on serial open (DTR) | https://forum.arduino.cc/t/should-serial-dis-connections-reset-my-arduino-mega-2560/170864 ; https://arduino.cc/playground/Main/DisablingAutoResetOnSerialConnection/ | Community |
| Mega 2560 watchdog and bootloader issue | https://github.com/arduino/Arduino/pull/1183 ; https://www.switchdoc.com/2013/12/bootloader-issues-with-arduino-mega-2560/ | Community; status unresolved |
| `arduino-cli` (upload, compile, monitor flags) | Installed v1.4.1 `--help`; https://arduino.github.io/arduino-cli/ | Verified locally |
| `niradler/arduino-mcp` | https://github.com/niradler/arduino-mcp | Community, experimental |
| `alxgmpr/serial-mcp` | https://github.com/alxgmpr/serial-mcp | Community, experimental |
| Wokwi CI and CLI | https://docs.wokwi.com/wokwi-ci/getting-started ; https://github.com/wokwi/wokwi-cli | Commercial; scenarios in alpha |
| Raspberry Pi 2026 price changes | https://raspberrypi.com/news/more-memory-driven-price-rises | Official news; figures conflict across reports |
| npm `serialport` 13.0.0, `ws` 8.23.0, `@modelcontextprotocol/sdk` 1.32.2 | `npm view` on 24 Nov 2026 | Package registry |

## Appendix B. Findings noticed during this review (report only, not fixed)

| Finding | Evidence | Suggested follow-up |
|---|---|---|
| Three documents still say the firmware limits buttons to Group 1 button 1, but the firmware sets `G1_BUTTON1_ONLY = false` | [TWO_SEMESTER_SCOPE.md:122](docs/project/TWO_SEMESTER_SCOPE.md#L122), [PROJECT_OVERVIEW.md:126](docs/project/PROJECT_OVERVIEW.md#L126), [doc 18:49](docs/aurelia-hil/18_full_hil_connection_blueprint.md#L49) versus [firmware:36](hil_firmware/hil_firmware.ino#L36) and [wiring map:105](docs/aurelia-hil/20_current_wiring_map.md#L105) | Update the three documents when convenient |
| `POWER_ON_001` expects `heater: 1`, but D27/SO6 is unwired, so the test cannot pass as designed | [testCases.js:40](hil-dashboard/src/domain/testCases.js#L40), [firmware:57](hil_firmware/hil_firmware.ino#L57), [wiring map:46](docs/aurelia-hil/20_current_wiring_map.md#L46) | Mark the expectation as unverifiable until SO6 is wired |
| The dashboard has a `firmwareVersion` field that nothing sets | [HilContext.jsx:22](hil-dashboard/src/context/HilContext.jsx#L22) | Populate it from the proposed banner |
| A protocol comment lists `lp` values as `'normal'|'low'`; the firmware sends `full`/`low` | [serialProtocol.js:50](hil-dashboard/src/domain/serialProtocol.js#L50), [firmware:288](hil_firmware/hil_firmware.ino#L288) | Comment fix |

## Appendix C. Open decisions for you

1. **Host:** laptop (recommended) or a Raspberry Pi 5? Is a Pi actually owned?
2. **Agent:** Claude Code, Codex or both? The MCP design works for both, but Codex sandbox access to localhost and devices needs a quick test.
3. **Host-loss safe state:** when the host disappears, should the temperature and level relays hold their state (current behavior) or move to a defined state? Each choice changes what the Aurelia sees.
4. **Optional hardware:** a camera on the display, and a physical enable switch (a wiring map change)?
5. **Scope:** does the supervisor accept Levels 1–2 as part of the AI troubleshooting deliverable, with Level 4 limited to the semester 2 virtual path?

## Appendix D. Review coverage

- **Read:**
  - project overview and scope;
  - wiring map and connection audit;
  - docs 06, 08, 09, 10 (observations), 12, 18 (host and power) and 19 (F09);
  - agent reference;
  - the firmware and `FlowPulse.h`;
  - the dashboard context, serial hook, protocol, brew control, rules, tests, AI and Logs pages;
  - READMEs, instruction files and the user manual's programming section.
- **Checks in this review:** toolchain inventory; `arduino-cli board list`, which found no board connected; a scratchpad compile of the current sketch; `pyserial` availability; npm package versions.
- **Not performed:** any bench test, serial connection, upload or measurement. All hardware statements come from the documents or are labeled as inferred.
