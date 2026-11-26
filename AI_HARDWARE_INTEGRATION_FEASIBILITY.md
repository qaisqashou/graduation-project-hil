# AI hardware integration feasibility for the Aurelia HIL bench

**Decision as of 24 November 2026 — PARTIALLY.** Build a read-only diagnostic assistant for the Nuova Simonelli Aurelia Plus `04900714 / 8NS00714`. Your Arduino Mega already sends five useful board-output indications to a computer over USB. Codex can analyze exported evidence today. A small host service would let it inspect fresh observations and explain anomalies while a test is running. Keep pulse timing on the Mega and keep authority for physical tests and firmware deployment with the bench operator. [Current wiring][map] · [Mega firmware][fw] · [Existing log export][logs] · [Project scope][scope]

**No new controller or radio is needed for the first prototype.** Use the current Windows computer and a USB data cable. For a wireless operator station, leave the Mega on USB at the bench and access the host over the LAN. The project blueprint already specifies a **Raspberry Pi 5, 4 GB** for exactly this host role. Its physical availability, power supply and deployment were not established in this review. A networked bench PC can do the same job. [Connection blueprint][blueprint] · [Pi 5 specifications][pi]

**The limiting factor is the evidence available at each terminal.** The bench can report a Group 1 valve demand, a pump demand and a nominal generated flow rate. The critical missing observation is whether the pulse reached the Aurelia doser input and was accepted. The software can narrow that fault to a short list. A board-side capture and an operator’s observation of the display can distinguish causes that yield identical USB telemetry. This distinction is what makes the assistant worth building for a graduation project. [Flow generator][flow] · [Circuit audit][audit] · [Observed and expected brew scenarios][scenarios]

This is a design review of the working tree based on commit `b52e479`, including the existing uncommitted firmware, flow header, dashboard and wiring edits. No port was opened, hardware energized, build run, configuration changed or firmware uploaded for this report. Installed software and earlier bench records are identified separately from observations that still need a supervised run. [Prior validation record][projectref]

## 1. What is actually connected

The original controller is the device under test. The Mega stands in for machine inputs and samples an isolated detector. The pump, valves, water path, boiler and heater are simulated loads in the HIL design. The two earlier simulator applications are standalone demos. The serial-connected implementation is `hil-dashboard`. The Quartus sheets are wiring drawings. [Project overview][overview] · [Protected interface][safety] · [Quartus drawings][quartus] · [Dashboard][dash]

| Signal group | Selected physical route and reference | Evidence available to the assistant |
|---|---|---|
| Group 1 and 2 valve demands | Aurelia **AC Outputs 1 / 2** → detector L5 / L4, each paired with machine Neutral → isolated SO5 / SO4 → Mega D22 / D23 | `ev1` / `ev2` indicate the sampled logic level, normalized so LOW means AC detected. Validate detector response for both active and idle conditions. |
| Pump, refill and hot-water demands | **AC Outputs 5 / 6 / 7** → L3 / L2 / L1 against machine Neutral → SO3 / SO2 / SO1 → D26 / D24 / D25 | `pm`, `evl`, `evhw` can support timed response checks. A bit gives neither AC amplitude nor motor current, water movement or valve position. |
| Boiler-temperature emulation | Mega D3 / IN1 selects 5 kΩ hot, D2 / IN2 selects 150 kΩ cold. Isolated contacts switch between Aurelia **sensor Inputs 18 and 15**. Both open represents missing. | `temp_c` is 92 for hot and 20 otherwise, so cold and missing can have identical telemetry. The UI also holds a requested state. No calibrated temperature or contact readback. |
| Level-probe emulation | D4 / IN3 switches a dry contact between **sensor Inputs 13 LP and 14 GND**. | Firmware `lp` echoes its command state. EVL and PM give indirect evidence of the board response. Boiler percentage comes from the host model. |
| Group 1 and 2 flow | D5 / D6 drive PC817 IN1 / IN2 against Mega GND. Isolated OUT1/G returns to **sensor Inputs 26 DOS1 / 25 GND1** and OUT2/G to **23 DOS2 / 22 GND2**. | `flow*_mode` and `flow*_hz` report the Mega generator state and its calculated frequency. There is no return counter on either Aurelia input. Historical measurements against pin 27 use a different reference. Pin 27 is disconnected in this design. |
| Buttons and relay status | One active-low 16-channel board. D30–34 drive IN4–8 for G1, D35–39 drive IN9–13 for G2, D40 drives IN14 for hot water. IN15–16 are spare. G1 Single closes **BTN20 1–5**, G1 Stop **BTN20 1–7** on the separate button ribbon. | The sketch times individual presses for 250 ms. No telemetry confirms the coil, contact closure or keypad acceptance. Different relays can overlap. |
| Heater, pressure, alarm/display | SO6 and detector AC pair 6 are unused. D27 is configured as an input with pull-up. No alarm/display or pressure channel is wired in the selected map. | `heater=0` can be an idle pull-up. `pressure_switch="unknown"`, `pressure_bar=0` and `fault="unknown"` are firmware defaults. Dashboard boiler temperature and pressure are modeled. Report these channels as unavailable for a physical verdict. |

Signal assignments and field interpretations come from the [selected terminal map][map], [user corrections and traced drawing][audit], [sketch][fw], [pulse implementation][flow] and [dashboard state handling][ctx].

**Electrical boundary.** The external 5 V, 2 A supply feeds the relay and detector logic. Mega USB supplies the Mega. The relay logic, detector logic and PC817 input side share a logic reference. External +5 V stays separate from the USB-powered Mega 5 V rail. Machine Neutral on N1–N5, the isolated sensor references, and the dry button contacts must stay on their respective board sides. Verify detector rating and polarity, logic-ground continuity, worst-case simultaneous current, and PC817 jumpers and isolation on the installed modules. The supply label alone does not establish headroom. [Power and ground map][map] · [Electrical safety design][safety]

**Three sources of uncertainty matter before allowing writes.**

- The circuit audit records 14 terminal routes needing verification. In particular, relay 8 is the G1 Stop path. The corrected COM8/NO8 pair is BTN20 **1/7** while the associated drawn routes reach **2/5**. Relay 14 is intended to use NO14 to BTN20 17, but the drawing review identified a possible NC14. The drawing also has small gaps on N2–N5. Verify affected paths with all sources isolated and the circuit de-energized. A layout discrepancy is evidence to check, not a diagnosis of a miswire. [Circuit audit, sections 9–11][audit]
- Historical G1 testing recorded 233.7 VAC at AC Output 1 and 233.6 VAC at AC Output 5 relative to machine Neutral, with missing flow feedback and a visible `DOSER ERR. GR.1 HEATING`. Refill records include 234.4 VAC at each of Outputs 5 and 6 relative to Neutral. Unloaded readings around 155–166 VAC also occurred. An operator must establish that the installed detector distinguishes these conditions before using its bits to judge a fault. The pump was disconnected in the documented measurements. [Measurement checklist][measure] · [G1 observed timeline][scenarios]
- Some scope and blueprint text describes a single G1 button restriction. Current source sets `G1_BUTTON1_ONLY = false`. Current host code gives G1 Single a **180-second** duration and sends a separate Stop press. Neither a 250 ms contact release nor stopping pulses proves the brew stopped. The November software record reports an AVR simulation and a simulated Web Serial test. The image currently flashed and the G1 Stop contact still need independent confirmation. [Sketch][fw] · [Brew policy][brew] · [Historical checks][projectref] · [Original scope][scope]

## 2. Software, timing and evidence gaps

| Layer | Implemented now | Consequence for integration |
|---|---|---|
| USB protocol | The Mega sends newline-delimited JSON at 115200 baud, nominally every 500 ms, with device uptime `t_ms`. The sketch parses bounded lines, discards oversized input, and limits bytes consumed per pass. It accepts `set_temp`, `set_lp`, `set_flow1`, `set_flow2`, `flow_keepalive` and `btn_press`. | Reuse the protocol for a live reader. Add schema/build identity, boot/session identity, command IDs, explicit rejection and acknowledgements before supervised automation. Unrecognized values can silently select missing, low or off. The `hw` button branch ignores index. [Firmware][fw] · [Parser and command definitions][protocol] |
| Local timing | Normal flow uses a 27 ms half-period, about 18.52 Hz. A group needs PM and its own EV indication. A running brew generator stops on loss of that path or after a 3 s host lease expires. Meter mode toggles every 2 s for at most 12 s and does not require PM/EV. | 2 Hz snapshots cannot resolve 27 ms edges or reliably capture a 250 ms press. Host scheduling, transport and model latency add variable delay. Use local timestamped transitions or counters for short events. Even a Mega output counter would only prove the generator side. Treat meter mode as active stimulation. [Flow generator][flow] · [Sketch][fw] |
| Browser and ownership | React/Vite calls Web Serial `requestPort()` and opens the port. It queues writes and validates key telemetry bits. Read errors can lead to a retry. Control logic uses a 2 s freshness limit and 3 s valve-open/close timeouts. | A browser viewing a remotely served page selects a port on the **browser’s machine**. Serving Vite on the Pi does not grant a laptop access to the Pi’s USB. Use one serial owner. The retry targets an existing port and does not establish device identity after reconnect. [Serial hook][serial] · [Brew checks][brew] · [Chrome Web Serial][chrome] |
| Observation side effects | On fresh telemetry the provider sends flow keepalives. Observed EV + PM can automatically arm flow, and virtual level thresholds can send `set_lp`. Some UI state changes before confirmation. USB port opening can itself toggle DTR and reset a Mega. | A dashboard tab left open is an active HIL participant. A passive observer must subscribe downstream of the port owner with writes disabled for that role. Validate opening, power loss and reset on a disconnected fixture before an energized session. [Dashboard provider][ctx] · [Arduino auto-reset][reset] · [Serial control-line behavior][pyserial] |
| Test and diagnostic logic | Seven test definitions cover startup, G1/G2 brew, G1 no-flow, low/stuck level and heater-no-rise. Test Runner advances steps and allows the operator to select a result. The interactive brew path separately checks fresh valve/pump responses. “AI Diagnostics” runs a local rule table. | Reuse expectations, rule explanations and safety labels. Preserve who generated each verdict. The active G1 no-flow diagnostic consults `boardOutputs.flow1Hz`, while the actual field lives in `simulatedInputs`. A heater test cannot establish a physical result with D27 unwired. [Test definitions][tests] · [Runner][runner] · [Diagnostic UI][diagui] · [Rule table][rules] · [State model][ctx] |
| Storage and services | React keeps event/test rows in memory. Logs exports JSON/CSV on demand. Rows contain snapshots. The active app manifest and source provide no persistent telemetry backend, database, equipment-facing HTTP API, WebSocket/MQTT broker or agent connector. | Exported JSON is enough for an initial manual analysis. A continuous investigation needs raw time-ordered evidence across refreshes, rejected frames, command history, version identity and gap detection. A simple append-only local file per run is sufficient for one bench. [Exports][logs] · [Provider][ctx] · [Application manifest][pkg] |

A “connected” board in the dashboard means that a valid Mega frame arrived. A USB-powered Mega can transmit while the Aurelia is off. Some board bits initialize to zero or persist across a disconnect. Preserve the distinctions among *fresh bit low*, *stale*, *never sampled*, *unwired*, *simulated* and *operator observed*. A `REFILL` pass logged at virtual LP full means the host requested full. Verify later EVL/PM behavior separately. [Dashboard provider][ctx] · [Protocol parser][protocol]

## 3. Capability decisions

The classifications refer to the stated capability on this bench. **Existing** = Fully feasible with my existing project. **Software** = Feasible with software modifications. **Hardware** = Feasible with additional hardware, usually also requiring software. **Decline** = Not feasible or not recommended. Existing denotes an available mechanism under its prerequisites. Electrical validation and the actual flashed version are separate questions.

| Proposed capability | Class | What can be demonstrated, or what is missing |
|---|---|---|
| Review exported logs, wiring records and source with Codex or Claude Code | **Existing** | Give the local agent a JSON export and its scenario. It can explain the recorded fields, identify contradictions and draft a report. [Logs][logs] · [Codex CLI][codex] · [Claude Code tools][claudetools] |
| Receive live USB telemetry in the dashboard | **Existing** | A permitted Chromium browser can read the five mapped detector indications via the Mega. Confirm the installed sketch and detector mapping before trusting the physical interpretation. [Serial hook][serial] · [Wiring][map] |
| Let an agent monitor USB during a run and automatically produce a dated diagnostic report | **Software** | A single owner captures frames, records arrivals and gives the agent read-only access to recent history. An inexpensive local rule can trigger an explanation. There is no bench-specific serial or MCP tool connected in this session. [Dashboard provider][ctx] · [Codex MCP][codexmcp] |
| Monitor relay requests, flow-generator state and simulated inputs | **Existing** | Can inspect recorded requests, selected flow modes and modeled values to the extent they were logged. Existing snapshots omit some button actions and relay states. Complete request history and acknowledgment need software. [Firmware][fw] · [Export][logs] |
| Confirm relay contact position, board-side pulse shape, physical temperature, actual pressure, current or motion automatically | **Hardware** | Add a suitable independently isolated measurement channel for the exact quantity. An instrumented test fixture or an operator with suitable equipment can answer a narrower question. Real pump/water operation is outside this HIL rig. [Map][map] · [Safety design][safety] |
| Detect communication loss, stale data, malformed frames or unexpected output sequences and rank causes live | **Software** | Reuse freshness checks and rules. Keep raw rejected lines, distinguish host/USB loss from controller behavior, and correlate timestamped state changes. Offline review of existing records is already possible. [Serial hook][serial] · [Rules][rules] · [Provider][ctx] |
| Flag a likely wiring error or defective component | **Existing** for evidence-based hypotheses | E.g., no transition in SO5/D22 after a G1 command fits several causes. Compare with a known-good trace and request a distinguishing observation. Identifying the exact failed terminal or component from identical observations is **Decline**. [Circuit audit][audit] · [Rules][rules] |
| Run a simulated diagnostic, inspect source and propose a firmware/dashboard fix | **Existing** | Reproduce a parser, model or state bug on preserved input or a mock serial stream. Review source and compile the HIL sketch offline with its dependencies. Physical fault confirmation is a separate step. [Historical software checks][projectref] · [Arduino compile][compile] |
| Run a supervised physical test and automatically evaluate the wired response | **Software** | Add a bounded scenario runner, device-side timeout and human gate. A qualified operator must first validate all affected circuits, power isolation and stop behavior. If protection is missing, additional hardware is a prerequisite. [Test cases][tests] · [Connection audit][audit] · [Safety blueprint][blueprint] |
| Upload an approved correction to the **Mega** by local USB | **Existing** for attended CLI upload | Pin target, port and binary and release the serial owner. Agent-assisted release, auditable approvals, independent verification and controlled recovery are **Software**. [Arduino upload][upload] · [Port contention][busy] · [Sketch][fw] |
| Access the rig over Wi-Fi with a networked bench host and USB-attached Mega | **Software** | Serve read-only telemetry from the USB owner on the PC or specified Pi 5. If the only computer must leave the bench and the Pi is unavailable, a gateway becomes **Hardware**. [Pi blueprint][blueprint] · [Pi specifications][pi] |
| Add Wi-Fi or Bluetooth directly to a bare Mega installation without a networked host | **Hardware** | Standard Mega 2560 Rev3 provides USB and UARTs. A compatible radio/gateway, power/logic-level design and firmware would be needed. [Arduino hardware][mega] · [ESP32 datasheet][esp] |
| Direct model-to-pin connection, hard-real-time AI control, original Aurelia firmware flashing, physical self-repair or unattended safety-critical control | **Decline** | The repository exposes a Mega transport and HIL-owned sketch. It provides no Aurelia service/programming interface, internal fault-memory API, qualified autonomous shutdown or physical means of repairing a bad connection. Keep deterministic timing and protection local. [Firmware][fw] · [Protected interface][safety] · [Two-semester scope][scope] |

## 4. Connectivity and available tools

| Approach | Fit on this bench | Recommendation |
|---|---|---|
| USB serial on the Windows PC | **Existing** for the dashboard. The Mega already uses USB for power and newline JSON. Its 500 ms sampling report gives a useful near-real-time human view. | Use it as the physical link. Hand the port to one process for a session. A browser, CLI serial monitor, uploader and agent cannot each independently own it. [Serial hook][serial] · [Arduino port guidance][busy] |
| Wi-Fi through the PC or Pi | **Software** with an existing LAN-capable host. Bench host stays on USB. A laptop can run Codex or Claude Code on Wi-Fi while the host captures data. Local capture continues through a wireless outage. | Preferred wireless design. Serving exported files is enough for retrospective use. Live views need a host-side API. Keep active tests attended at the bench. [Connection blueprint][blueprint] · [Pi 5][pi] |
| Wi-Fi module or ESP32 next to the Mega | **Hardware** if there is no bench host. A separate module can bridge a spare hardware UART, but the sketch currently uses `Serial`. | Additional firmware, 5 V/3.3 V compatibility checks, secure updates and power budgeting. Retain the Mega pin map. A radio alone does not provide an approved remote Mega flashing path. [Mega specifications][mega] · [ESP32 specifications][esp] · [Sketch][fw] |
| Bluetooth | **Hardware** for a direct Mega link. A Pi 5 already offers Bluetooth if deployed, making a host proxy **Software**. Bluetooth Classic serial and BLE characteristics require different host interfaces. | Little benefit over USB locally or Wi-Fi to the Pi. Pairing, reconnects and OS/client support add work. The current browser code only implements Web Serial and has no BLE/GATT application protocol. [Pi specifications][pi] · [Browser implementation][serial] |
| HTTP REST | **Software** on the host. A small authenticated API can serve the current snapshot, freshness, run history and evidence windows. | Start with named read operations. Polling is adequate for a 2 Hz source. Keep any later approval and control endpoints separate from read access. [Existing frame schema][protocol] |
| WebSocket | **Software** on the host. Many views can subscribe to the same stream while one process owns USB. | Add if the live React view needs pushed updates. Use a bounded buffer, sequence or cursor, freshness and a reconnect snapshot. A fast network cannot restore detector transitions missed by the Mega’s telemetry. [Firmware cadence][fw] · [Dashboard state][ctx] |
| MQTT | **Software** with a local broker such as Mosquitto and a serial publisher. | Consider for multiple benches or many independent subscribers. Topic authorization, TLS, broker operations, retained messages and duplicate deliveries complicate a single bench. Keep commands off retained topics. [Eclipse Mosquitto][mqtt] |
| Custom diagnostic CLI / MCP | **Software**. A constrained CLI reading run files is the cheapest first agent interface. A local MCP server can wrap the same operations and give both coding agents structured results. | Use local stdio for the agent adapter. Initially expose only run listing, signal descriptions and bounded evidence reads. MCP is a tool interface on the host. USB still carries the actual Mega protocol. [MCP transports][mcp] · [Codex MCP][codexmcp] · [Claude Code MCP][claudemcp] |

**What is available upstream.** Codex can inspect and edit a checkout and invoke permitted tools from its execution environment. Its MCP client can use local stdio or a configured remote service. Claude Code provides file, shell and MCP tools with permission rules. Its Remote Control feature allows access to a local session from another device. In both cases the machine that owns the serial interface, or a deliberately connected gateway, must actually be reachable. A cloud coding session has no inherent route to the Windows COM port. The coding agents can iterate on source, compile and replay failures, but neither vendor documents a built-in Aurelia driver or sensor-level debugger for this rig. Keep the collector running independently of an interactive model session. [Codex CLI][codex] · [Codex MCP][codexmcp] · [Claude Code tools][claudetools] · [Claude permissions][claudeperm] · [Claude Remote Control][clauderemote]

**Reusable open-source components.** Node SerialPort supplies Windows/Linux bindings and a mock binding. It is the closest fit for the JavaScript team and allows replay tests without hardware. pySerial is a reasonable Python alternative. Arduino CLI already separates compile and upload. The `hardware-mcp/arduino-mcp-server` project demonstrates serial sessions, compile and upload through MCP. Treat it as an implementation reference. Its generic write/upload tools and wiring preflight cannot establish this bench’s physical state or constrain every available shell path. A small adapter over the project’s own evidence store gives the agent a narrower and easier-to-test interface. None of these upstream tools was integrated or exercised on the bench during this assessment. [Node SerialPort][nodeport] · [pySerial][pyserial] · [Arduino CLI upload][upload] · [Arduino MCP server repository][community]

**Local toolchain evidence.** This Windows machine has Arduino CLI **1.4.1** bundled with Arduino IDE, although `arduino-cli` was not found on the shell PATH. The AVR core directory is **1.8.8**, ArduinoJson declares **7.4.3**, and Codex and Claude Code launchers are present. The project’s November validation record reports a successful Mega compile with those core/library versions. For a later release, record the actual target `arduino:avr:mega` with ATmega2560 selection, board/USB identifiers, current port, source and binary hashes, CLI and dependency versions. No current port, flashed identity or recovery image has been verified. [Historical toolchain and results][projectref] · [Arduino CLI compile][compile] · [Arduino CLI upload][upload]

## 5. Recommended architecture

Run the first collector on Windows. Use one owner for USB and preserve the existing JSON messages and their timing. Present a read-only view of each run to the agent. When migrating the dashboard, replace its Web Serial transport with a client of that same service, or use it in exclusive standalone mode in a separate session. Let the existing machine simulation remain the single source of normal HIL stimulus. If the dose/level controller is later moved to the host service, disable the corresponding browser writer so two controllers cannot act on one test. [Serial hook][serial] · [Automatic level and dose control][ctx] · [Firmware interface][fw]

```mermaid
flowchart LR
  subgraph Bench["Existing physical bench"]
    A["Aurelia Plus board under test"] -->|"Five AC demands"| D["Rated isolated detector"]
    D -->|"Five logic bits"| M["Arduino Mega 2560"]
    M -->|"D2–D6 and D30–D40"| E["Relay contacts and PC817s"]
    E -->|"Sensor and BTN20 stimuli"| A
  end
  subgraph Host["Proposed USB host on Windows or Pi 5"]
    H["Single serial owner"] --> L["Timestamped run files"]
    L --> R["Evidence reader and scenario rules"]
    R --> T["Read-only CLI or MCP tools"]
    H --> V["Local or authenticated LAN dashboard"]
    V --> G["Operator gate and bounded scenarios"]
    G -->|"Approved HIL commands"| H
    U["Separate release tool and known-good images"]
  end
  M <-->|"USB JSON at 115200"| H
  T <--> AI["Codex or Claude Code"]
  AI -->|"Report, test request or proposed patch"| O["Bench operator"]
  O -->|"Local arm and approval"| G
  O -->|"Approve exact release or recovery image"| U
  U -.->|"Exclusive USB handoff while disarmed"| M
  O --> S["Independent physical disconnect"]
  S -.->|"Removes hazardous bench power"| A
```

The disconnect is specified in the blueprint. Its presence, rating, accessibility and operation need local confirmation. The diagram shows separate **operating** and **maintenance** modes. Only one can own the port at a time. The operator can remove hazardous power even if Windows, the Pi, the network, the Mega or the agent is unavailable. Removing USB or stopping a browser is insufficient for that purpose. [Blueprint component list][blueprint] · [Electrical boundary][map]

**Data contract.** For each run record the mode (`real_hil`, `emulator_physical`, `emulator_virtual`, or explicitly labeled replay), board revision, wiring revision, software/firmware identity, initial state and scenario version. Retain raw frames, normalized fields, host monotonic arrival time, wall-clock time, Mega `t_ms`, invalid frames and gaps. Start a new session on reset/reconnect and account for `millis()` wrap. For each stimulus distinguish UI request, host write, firmware acceptance, generator state, independent measurement and observed board response. Label each field with its origin, units and availability. Archive operator display observations, authorization identity/scope, artifact hashes and final verdict alongside the trace. Keep a bounded live buffer and append local run files with a retention policy. [Existing protocol][protocol] · [Current export fields][logs] · [Scope data contract][scope]

**Agent interface.** Proposed read operations are `list_runs`, `describe_signal`, `get_snapshot` and `read_window`. Return timestamp, origin, freshness and signal definition with every value. Example: “G1 flow generator reported 18.52 Hz, age 0.4 s, board receipt unknown.” A separate request can ask the operator to consider a named scenario. Only a local, privileged runner can approve and execute bounded actions. The read adapter has no COM handle, raw write operation, flasher, approval credential or writable path to the runner’s policy. [Firmware telemetry][fw] · [MCP specification][mcp]

### From anomaly to verified correction

```mermaid
sequenceDiagram
  participant B as Mega and isolated bench
  participant H as Host collector and rules
  participant A as Coding agent
  participant O as Bench operator
  participant U as Isolated build and release tool
  B-->>H: Timestamped frames from an attended run
  H->>H: Detect mismatch and preserve pre/post window
  H-->>A: Read-only event, trace and version identity
  A->>A: Compare expected sequence, source and replay
  alt Evidence cannot distinguish electrical causes
    A-->>O: Identify disputed terminals and missing observation
    O-->>H: Attach independent reading or record inconclusive
  else Reproduced HIL software fault
    A-->>O: Propose scoped correction and acceptance test
    O-->>A: Authorize candidate change
    A->>U: Build candidate and replay failing and known-good runs
    U-->>O: Diff, evidence, target and artifact hash
    O->>U: Disarm fixture and approve exact image
    U->>B: Exclusive USB upload to Mega
    O->>H: Authorize supervised verification after restart checks
    B-->>H: Fresh independent response to same scenario
    alt Acceptance criteria met
      H-->>O: Record pass with timing, scope and evidence
    else Verification fails or telemetry is lost
      H-->>O: Inhibit further tests and preserve failure
      O->>U: Authorize known-good recovery when bench is safe
      U-->>O: Reflash if reachable, verify baseline or require service
    end
  end
```

| Workflow step | Realistic allocation of responsibility |
|---|---|
| 1–2. Detect abnormal behavior and collect evidence | Automate locally with versioned rules, bounded event windows and timestamps. Silence means telemetry lost. If there is no observation, preserve “unknown.” |
| 3–5. Analyze, rank causes and propose a fix | Agent reads run files, circuit records and source. It should give the strongest and competing explanations and the observation that distinguishes them. The operator supplies physical evidence. |
| 6–7. Modify and review | On permission, the agent can prepare a small HIL firmware/dashboard patch in an isolated checkout, replay the failure and run regression checks. The operator reviews the diff, test evidence and affected outputs. |
| 8. Deploy | A separate release tool may perform an approved dashboard release or Mega upload. Bind approval to target identity, exact artifact hash, scope and expiry. No original Aurelia update path is documented. |
| 9–10. Test and decide | A local runner may repeat a pre-approved scenario. Require fresh expected transitions and an independent observation for every board-side claim. The agent summarizes pass, fail or inconclusive and cites the evidence. |
| 11. Recover | Automate stopping the scenario, inhibiting writes, retaining evidence and preparing rollback. A human establishes safe conditions before an approved physical reflash. Dashboard software can revert to a versioned release. A failed or unreachable bootloader may need local service or an AVR programmer. |

This workflow combines the project’s independent-run validation method with Arduino’s separate build/upload stages. Automatic rollback on a live, unverified Mega is **not recommended**. Source control alone cannot recover a previously flashed image that was never identified or archived. [Project validation contract][scope] · [Arduino compile][compile] · [Arduino upload][upload] · [Mega hardware and programming interfaces][mega]

## 6. What a useful diagnosis would look like

| Scenario | Observation and likely explanations | Verification that changes the verdict |
|---|---|---|
| **G1 no-flow** | EV1 and PM are fresh and active. If `flow1_mode=no_flow`, first check intentional fault injection, a lost host lease or an unarmed generator. If `good` and about 18.52 Hz persist but the operator sees the doser error, the Mega believes it is pulsing. PC817 jumper topology, isolation-side signal, pulse acceptance and board input remain candidates. | A qualified operator can compare a suitably isolated low-voltage capture on D5 relative to Mega GND with DOS1 **sensor Inputs 26 relative to 25**, recording levels in V, frequency in Hz and edge timing in ms. A generator-side waveform alone cannot settle the board-side question. Compare the display and controller sequence against a no-flow run with the same initial conditions. [Pulse code][flow] · [Terminals][map] · [Historical G1 fault][scenarios] |
| **Refill never ends** | A `REFILL` event records virtual level reaching full. Subsequent fresh `evl=1` means the detector still sees refill demand. Possible causes include missing command delivery, LP relay/contact/reference, an unrecognized board state or a detector stuck active. Shared PM can legitimately serve another valve. | Correlate requested LP, firmware echo, later EVL/PM and other active valves. Verify the isolated LP contact path between **sensor Inputs 13 and 14** on a de-energized/disconnected fixture. Historical operator observations with LP valid give a useful comparison. [Auto-level logic][ctx] · [Wiring][map] · [Bench history][measure] |
| **USB stops during a dose** | A new USB connection state or a gap over the current 2 s freshness limit makes later output claims inconclusive. Distinguish a frozen UI from absent raw frames and a reset `t_ms`. The 3 s brew lease limits the generator, but does not stop the Aurelia or release every latched emulator state. | Reproduce loss in replay or on an isolated fixture. Require the monitor to mark stale, retain the last *timestamped* observation, block writes, and require deliberate rearming after recovery. A renewed heartbeat cannot prove continuity across the gap. [Dose controller][ctx] · [Flow lease][flow] |
| **A software fault looks like a hardware fault** | The active diagnostic reads G1 flow from `boardOutputs`, while the reducer stores it under `simulatedInputs`. Another example is an unwired heater displayed as zero. Both can mislead a report even with a working USB link. | Replay the same input and fault context before/after a candidate dashboard fix. Require correct generator provenance, unavailable heater, and consistent log and live verdicts. This fix would require no Mega upload. [Diagnostic UI][diagui] · [Reducer][ctx] · [Map][map] |

## 7. Safety, security and recovery requirements

| Risk | Existing protection or gap | Design condition for the proposed system |
|---|---|---|
| Live mains or a failed isolation boundary | Five selected AC sense paths, isolated contacts and optocouplers. Module ratings, actual isolation, PC817 jumpers, detector idle behavior and supply headroom remain bench questions. | Qualified local review, enclosed hazardous terminals and a tested independent disconnect before energized tests. Keep real loads out of the HIL fixture. Continuity and resistance checks require de-energized, isolated circuits. Use suitable isolated instruments for board-side evidence. No scope ground or USB ground across the isolation boundary. [Safety design][safety] · [Terminal audit][audit] |
| Startup, crash or a lost host leaves a stimulus active | Firmware preloads inactive relay levels, then selects **cold, LP low, no flow, buttons released**. Low level can request refill. Temperature/LP can remain at their last commands on link loss. Brew flow has a lease and buttons have release timers. | Treat reset behavior and the resulting board demands as test cases. Establish a bench-specific disarmed state with the operator. Require local arm/expiry, bounded scenarios and a separate physical stop. Verify pin behavior during bootloader, brownout, disconnect and recovery. “All relays off” and “no hazardous power” are different conditions. [Setup and command handling][fw] · [Flow state machine][flow] · [Blueprint][blueprint] |
| A stalled loop defeats a software timer | Flow timeouts and button releases run in the main loop. The dashboard pump watchdog logs an anomaly. No MCU hardware watchdog configuration or independent actuator cutout is demonstrated by that code. | A later firmware watchdog can recover a hung loop only after reset/power-up behavior is validated. Add a hardwired enable/interlock if needed for active testing. Failure to receive data must stop new tests and require local intervention if board state is uncertain. Timing-critical protection stays independent of the model and WLAN. [Firmware][fw] · [Dashboard watchdog][ctx] |
| Dangerous or repeated AI-generated commands | Direct serial JSON can sidestep UI checks. Writes have no authenticated sender, command ID or positive acceptance response. Timed Stop and automatic LP/flow can originate in the browser. | Default to observe-only. Enforce strict enums, interlocks, time limits, one run at a time, target/mode checks and one-shot approvals in a separate runner. Reject unsupported buttons and conflicting temperature relays. Reject duplicates by ID. Never blindly retry a button press after an ambiguous disconnect. No raw JSON, free-form pins or shell on the control account. [Sketch][fw] · [Browser checks][brew] · [Serial writer][serial] |
| Unauthorized remote access or malicious input in logs | The existing Web Serial chooser grants browser access. It does not authenticate callers of a future LAN service. Coding agents can execute tools under their process permissions. | Start with OS-restricted local files/stdio and a loopback service. For LAN use, require authenticated users, TLS or an authenticated encrypted tunnel, origin checks, firewall restrictions and separate observer/operator roles. No public port forward. Keep credentials off the Mega and out of browser bundles, prompts and logs. Treat raw device text as untrusted data. Restrict the agent’s OS account so shell access cannot reach the port, flasher, approval secrets or writable deployed software. [Web Serial][chrome] · [MCP transport security][mcp] · [Claude permissions][claudeperm] |
| Wrong image, reset during upload, or failed recovery | Arduino upload is a separate bootloader operation. No version handshake, dual-image updater, automatic revert or known-good deployed artifact is established here. USB reset can change relay states. | Archive and verify a known-good binary and dependencies **before** the first managed update. Record any relevant persistent configuration separately. Test recovery with the target disarmed. Close the port, verify target/hash, upload, reopen once, wait for identity and fresh idle frames, then authorize the physical verification. On failure hold disarmed, preserve traces and use approved recovery. Reverting code cannot undo physical actions. [Arduino upload][upload] · [Auto-reset][reset] · [Project build record][projectref] |

## 8. Cost, difficulty and project value

The estimates below are **incremental planning estimates** for one developer familiar with this repository, in engineer-days and USD. They assume the documented Mega, a USB host and a usable project bench. Labor, existing hardware, taxes, shipping and university electrical sign-off are excluded from cash estimates. Time ranges are per level, after the preceding level works. An unresolved electrical issue can dominate the schedule.

| Implementation level | Feasibility and changes | Incremental cost and difficulty | Benefit, risk and practical limit |
|---|---|---|---|
| **1. AI monitoring** | **Existing** for manual JSON export and analysis. **Software** for continuous monitoring. Add passive capture, run IDs, freshness, field provenance and a local read tool. Use the PC/Mega. | **$0 new hardware**, about **2–4 days** for a replayable live reader. Low to moderate. | Immediately useful for remote viewing and trace retention. Main risks are mistaking stale data for OFF and resetting the Mega on port open. No new physical signal coverage. |
| **2. AI diagnostics** | **Software**. Add timeline rules, replay fixtures and an evidence-linked report. Reuse the existing rules, scenarios and measured histories. | **$0 required new hardware**, **3–7 days** for a few credible scenarios. Moderate. Model use is separate. | Distinguishes communication faults, intentional stimulus and board-response mismatches. Independent measurements are necessary to distinguish some electrical causes. |
| **3. AI-assisted repair** | **Existing** for human-reviewed edits and manual Mega upload. **Software** for a repeatable build, approval, artifact store, disarmed release and verification workflow. | **$0 required new hardware** if a verified safe fixture and recovery tools are available. **5–10 days**. Moderate to high. | Demonstrates a reproducible HIL software repair. Highest risks are the wrong target/image, unexpected reset behavior and false confirmation from the same defective code. |
| **4. Supervised self-healing** | **Software** for detecting faults, preparing fixes and orchestrating an attended test. **Hardware** where independent sensing, a local enable or recovery equipment is missing. **Decline** unattended physical recovery. | **10–25+ days**, high difficulty. Software-only rehearsal can be **$0 hardware**. Powered validation needs a fixture-specific quote. | Worthwhile as a later research extension on one known fault. Current blind channels, lack of a verified rollback image and physical stop evidence preclude a general autonomous repair claim. |

**What to buy.** For Levels 1–2, order nothing for AI connectivity. Use or borrow the project’s planned Pi 5 only if a separate wireless operator station is needed. If a purchase becomes necessary, cost the whole gateway locally, including storage, dedicated supply, USB data cable and enclosure. A spare networked PC avoids that purchase. Budget independent sensing, an accessible disconnect, protection and qualified setup separately from the AI feature. There is no supported parts total for mains-rated instrumentation until the exact module, voltage category, channel count and lab inventory are known. [Pi 5 and supplies in the design][blueprint] · [Vendor specifications][pi] · [Open electrical checks][map]

**Operating cost.** Local capture, deterministic rules and replay require no model calls. An existing eligible Codex plan may cover interactive analysis within its allowance. API-key use has separate metered billing. As an illustration, at $2 per million input tokens and $10 per million output tokens, a 5,000-input/1,000-output report costs **$0.02**, or **$2 for 100** before retries, extra tools or taxes. These are illustrative single-call reports. A multi-turn repair investigation can cost more. Summarize anomalous windows locally instead of sending all 7,200 nominal frames per hour to a model. [Codex plan and API billing][plans] · [OpenAI API rates][pricing] · [Firmware cadence][fw]

## 9. Roadmap and minimum viable demonstration

1. **Establish the baseline.** Use historical logs and source first. Record the board, firmware, wiring and dashboard revisions associated with each capture. List the five selected detector channels and mark all unknown channels. Reconcile affected contact routes, particularly G1 Stop, before powered control. Record detector polarity, power margin and isolation checks with the operator. **Completion evidence** includes a signed-off signal list for the selected scenario, with remaining uncertainties explicit. [Map][map] · [Audit][audit]
2. **Build the read-only MVP after approval.** Start on the existing Windows PC. For the smallest change, have the existing dashboard serial owner copy raw RX/TX lines and timestamps into a local trace for export. The agent reads the exported trace and gets no serial permission. This preserves the normal controller that sends flow and keepalives. A standalone RX-only collector can be checked against replay or a disconnected fixture, but substituting it for the active dashboard changes a normal brew experiment. Capture one G1 run and one known no-flow run under operator control. Give Codex a bounded evidence window and the map. Save a report with run ID, timing, specific observations, likely causes and the next distinguishing check. **Exit evidence** is two reproducible classifications, an unavailable heater channel, and zero serial writes by the observation tool. Exercise missing/malformed/stale data and demonstrate that the reader cannot issue a stimulus. Archive operator-run traces separately from simulated fixtures. [G1 scenarios][scenarios] · [Protocol][protocol] · [Rules][rules]
3. **Add reliable live diagnostics.** Introduce the shared serial service before simultaneous dashboard and agent access. Record both port directions, invalid frames, reset sessions and host/device timestamps. Reuse the same rules for live and replay. Start with G1 flow, refill and link loss. **Completion evidence** includes with the agent or Wi-Fi disconnected, the host still records; with USB stale, the agent reports loss of evidence. Replaying the same run reproduces the rule verdict. [Dashboard transport][serial] · [Current dose/level behavior][ctx]
4. **Authorize bounded tests individually.** Start with replay and disconnected low-voltage fixture tests. Before the first physical scenario, demonstrate the local cutoff, validated Stop path, correct startup/expiry behavior, single writer and verified target. Use a declared short test window. Do not inherit the current G1 Single 180 s setting as the first automated test. **Completion evidence** includes a fresh EV1/PM sequence, generator status, a fresh response to Stop, and an operator display observation for any alarm claim. A missing observation yields “inconclusive.” [G1 timer policy][brew] · [Dose verification][ctx] · [Bench scenario][scenarios]
5. **Demonstrate one supervised software repair.** Start with a replayable dashboard defect such as incorrect flow-field provenance. Freeze the failing trace and a known-good trace, review the patch, rerun both and retain the before/after evidence. Only then extend the release process to a benign, reproducible Mega-side defect. Rehearse a known-good reflash on a disarmed fixture and verify the baseline afterward. **Completion evidence** includes reviewed diff, pinned build, matched target and artifact hashes, verified behavior and demonstrated recovery. [Diagnostic UI][diagui] · [State model][ctx] · [Build record][projectref]
6. **Extend when evidence justifies it.** Reuse the same service on the Pi for authenticated read-only LAN access. Add board-side pulse capture or independent contact sensing only for ambiguity that repeatedly blocks diagnosis. Add G2 and stuck-level runs, then evaluate the physical emulator and virtual interface using separate mode identifiers and held-out runs. The semester scope already proposes **9 of 10** successful runs per scenario and evidence-linked explanations for **at least 80% of failed tests**. Track correct diagnoses separately using known injected faults, plus false alarms, inconclusive results and time to diagnosis. **Completion evidence** includes measured improvement over the existing rule-only dashboard on independent recordings. [Scope and proposed acceptance targets][scope]

**For the semester deliverable, implement Levels 1 and 2 plus one reviewed Level 3 repair.** The distinguishing feature is a report that can say *which side of the interface the evidence reaches*, link that conclusion to a timestamp and terminal pair, and reproduce it from the same run. That gives an examiner a verifiable result even when an exact physical cause remains open. An ESP32 migration or a general-purpose autonomous repair system would spend time without resolving the missing measurements. [Semester objectives and validation contract][scope]

## Final verdict — PARTIALLY

**Yes** to USB-based observation now, indirect agent access and near-real-time diagnosis with a host service, wireless viewing through a networked bench PC or the specified Pi 5, and approved fixes to your own dashboard and Mega firmware. **Additional sensing or operator evidence** is required to confirm board-side flow, actual contacts, heat, pressure or displayed alarms. **Keep safety-critical control, mains isolation and physical recovery under local human authority.** The existing project is a practical foundation for an evidence-based diagnostic assistant. The first investment should be reliable capture and the Group 1 validation pair. The hardware purchase decision can wait for a specific unresolved measurement. [Firmware][fw] · [Circuit evidence][audit] · [Measurements][measure] · [Scope][scope]

[overview]: docs/project/PROJECT_OVERVIEW.md
[scope]: docs/project/TWO_SEMESTER_SCOPE.md
[projectref]: docs/project/PROJECT_AGENT_REFERENCE.md
[map]: docs/aurelia-hil/20_current_wiring_map.md
[audit]: docs/aurelia-hil/CIRCUIT_CONNECTIONS.md
[safety]: docs/aurelia-hil/06_hil_interface_and_safety.md
[blueprint]: docs/aurelia-hil/18_full_hil_connection_blueprint.md
[measure]: docs/aurelia-hil/11_data_collection_checklists.md
[scenarios]: docs/aurelia-hil/14_machine_operation_scenarios.md
[quartus]: docs/aurelia-hil/quartus-blueprint/README.md
[dash]: hil-dashboard/README.md
[pkg]: hil-dashboard/package.json
[fw]: hil_firmware/hil_firmware.ino
[flow]: hil_firmware/FlowPulse.h
[serial]: hil-dashboard/src/hooks/useSerial.js
[protocol]: hil-dashboard/src/domain/serialProtocol.js
[ctx]: hil-dashboard/src/context/HilContext.jsx
[brew]: hil-dashboard/src/domain/brewControl.js
[tests]: hil-dashboard/src/domain/testCases.js
[rules]: hil-dashboard/src/domain/diagnosisRules.js
[runner]: hil-dashboard/src/components/TestRunner.jsx
[logs]: hil-dashboard/src/components/Logs.jsx
[diagui]: hil-dashboard/src/components/AIDiagnostics.jsx
[mega]: https://docs.arduino.cc/hardware/mega-2560/
[reset]: https://store.arduino.cc/products/arduino-mega-2560-rev3
[pi]: https://www.raspberrypi.com/products/raspberry-pi-5/
[esp]: https://documentation.espressif.com/esp32_datasheet_en.pdf
[chrome]: https://developer.chrome.com/docs/capabilities/serial/
[busy]: https://support.arduino.cc/hc/en-us/articles/4401874331410--Error-avrdude-when-uploading
[compile]: https://docs.arduino.cc/arduino-cli/commands-reference/arduino-cli_compile
[upload]: https://docs.arduino.cc/arduino-cli/commands-reference/arduino-cli_upload
[nodeport]: https://serialport.io/docs/
[pyserial]: https://pyserial.readthedocs.io/en/stable/pyserial_api.html
[mqtt]: https://mosquitto.org/
[mcp]: https://modelcontextprotocol.io/specification/2025-11-25/basic/transports
[community]: https://github.com/hardware-mcp/arduino-mcp-server
[codex]: https://developers.openai.com/codex/cli
[codexmcp]: https://developers.openai.com/codex/mcp
[claudemcp]: https://code.claude.com/docs/en/mcp
[claudetools]: https://code.claude.com/docs/en/how-claude-code-works
[claudeperm]: https://code.claude.com/docs/en/permissions
[clauderemote]: https://code.claude.com/docs/en/remote-control
[pricing]: https://developers.openai.com/api/docs/pricing
[plans]: https://developers.openai.com/codex/pricing
