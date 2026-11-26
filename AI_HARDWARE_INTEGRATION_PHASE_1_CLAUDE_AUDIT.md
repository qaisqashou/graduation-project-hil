# Phase 1 independent audit: live read-only AI observation

**24 November 2026 · Reviewer: Claude Code (Opus 5.5) · Subject: Codex's Phase 1 implementation in the working tree (HEAD `2f03029` plus uncommitted changes) · Review only: no project file was modified, reverted or replaced, and no physical hardware was accessed**

## Verdict

**Ready for supervised physical validation: YES, with conditions.**
- **No Critical issue was found.** Phase 1 adds no serial write, no serial open and no firmware change. The only change to the command path is a source label passed alongside each existing command.
- **All automated results reproduced.** I reran Codex's test, build and lint results on this PC and got the same outcomes.
- **Two High findings need preparation, not code.** Before the physical run, restrict the observing agent's session (H1) and back up each run file (H2).

**Ready for Phase 2: NO, not yet.**
- Before Phase 2, fix H2, M1, M2, M4 and M5, decide on M3, and complete and review one supervised physical trace. See [section 8](#8-corrections-required-before-phase-2).
- **Keep Codex's architecture.** It is the right design for Phases 1–3; replacing it with the bridge from my feasibility report would add risk without benefit at this stage. [Section 6](#6-architecture-comparison-and-reuse-of-my-recommendations) lists five of my recommendations that fit into it without any architectural change.

| Priority | Count | Meaning in this audit |
|---|---|---|
| Critical | 0 | Could cause unsafe physical behavior, or changes USB/control behavior. Blocks physical validation. |
| High | 2 | Realistic risk of unsafe agent action or loss of physical evidence. Mitigate before physical validation; fix in code before Phase 2. |
| Medium | 5 | Correctness, reliability or coverage gap that has a workaround. Fix before Phase 2. |
| Low | 11 | Hardening, clarity or forward-compatibility items. |

---

## 1. Scope and method

**Read in full:**
- **Reports:**
  - my [feasibility report](AI_HARDWARE_INTEGRATION_FEASIBILITY_CLAUDE.md);
  - Codex's [implementation plan](AI_HARDWARE_INTEGRATION_IMPLEMENTATION_PLAN.md), [progress checkpoint](AI_HARDWARE_INTEGRATION_PHASE_1_PROGRESS.md) and [Phase 1 report](AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md).
- **New source:**
  - every file in [hil-diagnostics/](hil-diagnostics/): source, tests, fixture and example configuration;
  - [liveMirror.js](hil-dashboard/src/diagnostics/liveMirror.js) and its test;
  - [LiveObservation.jsx](hil-dashboard/src/components/LiveObservation.jsx).
- **Modified dashboard files:**
  - every Phase 1 line in [useSerial.js](hil-dashboard/src/hooks/useSerial.js), [HilContext.jsx](hil-dashboard/src/context/HilContext.jsx), [AIDiagnostics.jsx](hil-dashboard/src/components/AIDiagnostics.jsx), `Dashboard.jsx`, `Simulation.jsx`, `TestRunner.jsx`, [vite.config.js](hil-dashboard/vite.config.js) and the dashboard [README](hil-dashboard/README.md).
- **Cross-checked against:**
  - the [firmware](hil_firmware/hil_firmware.ino) and [FlowPulse.h](hil_firmware/FlowPulse.h);
  - the [selected wiring map](docs/aurelia-hil/20_current_wiring_map.md) and the [circuit connection audit](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md).

**Evidence labels used below:**

| Label | Meaning |
|---|---|
| **Re-run** | I executed the command on this PC during this review. |
| **Code** | Established by reading source; file and line are linked. |
| **Measured** | Scratch measurement using the project's own code in a temporary folder. |
| **Probe** | Claude Code session against Codex's mock collector fixture. |
| **Inferred** | Reasoned, not yet tested. The text says what would confirm it. |

**How the Phase 1 diff was isolated from your earlier edits.** Before Phase 1 began, the working tree already held uncommitted changes in the same 16 dashboard and documentation files. A plain `git diff` therefore mixes your work with Codex's.
- **Recovered baseline.** This review session read 11 of those files at 08:00 today, before Phase 1 started. I rebuilt their exact text from those reads and diffed it against the current files.
- **Changed by Phase 1:**
  - **`useSerial.js`:** an optional `observer` argument and nine observation calls.
  - **`HilContext.jsx`:** the mirror import, a context-reporting effect and five source labels.
  - **`AIDiagnostics.jsx`:** two lines mounting the panel.
  - **Dashboard README:** two lines.
- **Not changed by Phase 1:** apart from a trailing newline introduced by my extraction, these are byte-for-byte identical to this morning's versions.
  - **Dashboard:** `serialProtocol.js`, `brewControl.js`, `diagnosisRules.js`, `Logs.jsx` and the dashboard `package.json`.
  - **Firmware:** `hil_firmware.ino` and `FlowPulse.h`; `git status hil_firmware/` is also clean.
- **No baseline for three files.** I have no morning copy of `Dashboard.jsx`, `Simulation.jsx` or `TestRunner.jsx`. Their diff against HEAD also contains a flow-mode refactor (`setFlow` replacing `flowStateToHz`). That refactor matches your earlier edits in `serialProtocol.js`, which Phase 1 did not touch. I reviewed every changed line in those three files regardless: each command still produces the same JSON, with only the source label added.

---

## 2. Independent re-verification

| Check | Codex reported | This audit | Label |
|---|---|---|---|
| `npm.cmd test` in `hil-diagnostics` | 11/11 pass | **11/11 pass** (2.8 s) | Re-run |
| `npm.cmd run test:browser` (headless Edge, fake Web Serial) | 3/3; 129 ms p95; 516 ms worst keepalive gap | **3/3 pass; 136 ms p95; 519 ms worst gap** | Re-run |
| Dashboard production build | 1,919 modules | **1,919 modules**, built into a scratch folder so the project's `dist/` was untouched | Re-run |
| Whole-dashboard lint | 12 errors, 1 warning (baseline) | **12 errors, 1 warning**. All are in `Dashboard.jsx`, `TestRunner.jsx`, `HilContext.jsx` and `useSerial.js`. The four Phase 1 dashboard files lint clean. | Re-run |
| Firmware unchanged | No firmware diff | **Confirmed**: Git shows no change, and the files match the 08:00 copies | Re-run |
| Serial capability in the host package | None | **None.** No serial, USB, HID or process-spawning API in `hil-diagnostics/src/`; none among the 97 locked packages | Re-run |
| Codex discovery and live calls | PASS | **Not rerun** (it needs Codex's app-server). Registration confirmed in the user-level config. | Code |
| **Claude Code compatibility** | Not tested | **PASS**: discovered all four tools; `bench_status` and `get_snapshot` returned the fixture's run ID, `evidenceSeq` 2, `deviceMs` 1000, `ev1` 1 and `heater` unwired | Probe |
| **How long one paired run's archive lasts** | "8 MiB per run" | **2,656 bytes per second, so the 8 MiB quota lasts 52.6 minutes.** The live query window of 2,048 rows covers about **341 seconds**. | Measured |
| Disk append cost | — | 0.32 ms median, 0.53 ms p99, 19.6 ms max over 2,000 appends | Measured |
| `npm audit` | 0 production vulnerabilities | Not rerun | — |

**How the Claude Code probe ran.** It used Codex's unmodified adapter and its pipe-only mock fixture, which uses temporary storage and a random loopback port. The configuration was a throwaway `--mcp-config` file, so no persistent Claude Code or Codex setting changed. The session ran on Haiku and was restricted to the two read tools. Claude Code first loaded the tools through `ToolSearch`, then called them; this is normal behavior. The snapshot quality read `stale` because the fixture stops heartbeating after it advances, which is the correct result. The archive figures come from feeding firmware-format frames, with the dashboard's matching keepalive request and written records, through the real `RunStore`.

---

## 3. Assessment by area

| Area | Verdict | Basis |
|---|---|---|
| **Architecture quality and correctness** | Sound | The dashboard keeps sole ownership of the port. Copies are bounded, timestamped and taken synchronously, then forwarded through a same-origin proxy to a loopback collector. The producer and reader listeners are separate, and the MCP adapter can only read. The design follows the approved plan, keeps control timing as it was, and never opens the port a second time, so the Mega cannot be reset by the observer. |
| **Existing functionality preservation** | Sound | Only labels and observation calls were added to command paths. Each `observe()` call runs synchronously inside `try/catch` and adds no `await` to the read loop or writer ([liveMirror.js:20-41](hil-dashboard/src/diagnostics/liveMirror.js#L20-L41), [useSerial.js:63-88](hil-dashboard/src/hooks/useSerial.js#L63-L88)). Bytes and keepalive intervals were identical under all five observer conditions (Re-run). |
| **USB serial ownership** | Sound in code; not enforced for the agent | No new opener exists anywhere in the code. The agent session itself, however, can still reach the port by other routes (H1). |
| **Telemetry accuracy and reliability** | Sound, with gaps | Each signal's `origin` and wiring text matches the firmware pin constants and map 20 (detail below). Frame age is measured from browser receipt, not HTTP arrival. A late batch cannot refresh the live view, and resets and counter wraps start new timing segments. One gap: after a resumed read error the snapshot reports stale while frames are still arriving (M3). |
| **MCP implementation and security** | Sound | Inputs are enumerated and bounded, and `structuredContent` is returned alongside the text copy. The adapter can only send GET requests to a fixed loopback address. The reader rejects any request that carries a browser `Origin` header. Gaps: every failure produces the same message (L1), and an ended run cannot be discovered (M2). |
| **Electrical and operational safety** | No new electrical path; one operational gap | No pin, wiring or firmware change, and no new command. The operational risk is the observing agent's other tools (H1). |
| **Performance and timing** | Sound | 136 ms p95 from frame to reader; worst keepalive gap 519 ms, against the 2 s dashboard freshness limit and the 3 s Mega flow lease. Disk writes have ample headroom. Two frames per second cannot resolve the 27 ms pulse edges or the 250 ms button press, as Codex states. |
| **Error handling and recovery** | Sound, with gaps | Handled and tested: collector stop and restart, disk full, file quota, torn archive tail, duplicate or reordered batches, rejected writes, tab close. Gaps: the archive stops after about 53 minutes (M1), a cleanly ended run cannot be told apart from a crashed one (L5), and the resumed-read-error case (M3). |
| **Automated test coverage** | Good for the stated Phase 1 criteria | Missing coverage is listed in M5. |
| **Bugs and regressions** | No control-path regression found | All findings are in observation, evidence handling or agent configuration. |
| **Claude Code and Codex compatibility** | Both verified | Codex was verified by Codex's own app-server probe. Claude Code was verified by my probe. Both use the same stdio adapter, with no code change. |
| **Future phases** | Needs M2, M4 and L4 before Phase 2; L9 before Phase 3 | Run discovery, build identity and a schema version are prerequisites for incident rules and comparing runs. |

**Signal map verified.** I checked [signals.mjs](hil-diagnostics/src/signals.mjs) against the [firmware pin constants](hil_firmware/hil_firmware.ino#L52-L57) and the [wiring map](docs/aurelia-hil/20_current_wiring_map.md) detector table.
- **Detectors.** Every detector is active LOW with `INPUT_PULLUP`, matching the firmware.

  | Signal | Aurelia AC output pin | Detector input | Isolated output | Mega pin |
  |---|---|---|---|---|
  | EV1 | 1 | L5 | SO5 | D22 |
  | EV2 | 2 | L4 | SO4 | D23 |
  | PM | 5 | L3 | SO3 | D26 |
  | EVL | 6 | L2 | SO2 | D24 |
  | EVHW | 7 | L1 | SO1 | D25 |

- **Flow outputs.** D5 drives PC817 CH1 into sensor inputs 26/25, and D6 drives CH2 into 23/22.
- **Simulated inputs.** LP is relay IN3 on D4, switching sensor inputs 13/14. Temperature is selected by relays on D2/D3 across sensor inputs 18/15.
- **Unwired channels.** The heater input D27/SO6 is correctly marked unwired. The firmware reports its pulled-up input as `0`, which the snapshot turns into `null`.
- **Commanded, not measured.** `lp` is the firmware's copy of the last command, and `temp_c` is the preset value for the selected resistor ([firmware:286-295](hil_firmware/hil_firmware.ino#L286-L295)). Both are labeled accordingly.
- **The G1 Stop dispute is cited accurately.** The user-corrected contact pair is COM8/NO8 to BTN20 pins 1/7, while the drawing paths reach pins 2/5 ([CIRCUIT_CONNECTIONS.md:576-577](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md#L576-L577), [:622-623](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md#L622-L623)).

**Verified strengths worth keeping:**
- **Pairing and listener protection:**
  - one-use pairing codes valid for 10 minutes, with timing-safe comparison;
  - an exact `Host` check, which blocks DNS rebinding;
  - an `Origin` allowlist on the producer. A browser preflight from any other website is refused, because the producer accepts only `POST` and answers every other method with 403.
- **Limits:** separate size limits on request bodies, queries, read windows and the request rate.
- **Archive startup:** the collector claims both ports before it touches any archive file, so a second launch cannot repair or truncate a live archive ([collector.mjs:132-139](hil-diagnostics/src/collector.mjs#L132-L139)).
- **Freshness:** time is measured from the frame itself ([runStore.mjs:160-176](hil-diagnostics/src/runStore.mjs#L160-L176)), so a producer heartbeat or delayed backfill cannot make old data look live.
- **Write provenance:** `tx.written` is recorded only after the actual writer completes. Skipped and rejected writes are recorded as `tx.failed` ([useSerial.js:68-84](hil-dashboard/src/hooks/useSerial.js#L68-L84)).

---

## 4. Findings register

Each finding gives its location, evidence, impact, fix and timing. "Before validation" means before the supervised physical run.

### H1 — High · The observing agent's own tools can still operate the bench

- **Location:** the security paragraph of the [Phase 1 report](AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md#L129) and its [operator checklist](AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md#L165-L172). The user-level Codex configuration, `%USERPROFILE%\.codex\config.toml`.
- **Evidence:** Code and configuration.
  - Codex marks this project as `trusted`, and no `sandbox_mode` or `approval_policy` is set.
  - The same configuration registers the Codex desktop app's `node_repl` server. Its environment names browser-use backends, including `chrome`, and a computer-use pipe.
  - Claude Code sessions on this PC have shell access and can load browser and computer-use tools.
  - The Phase 1 report acknowledges in one sentence that application restrictions do not remove OS permissions, but its checklist has no step that restricts the agent.
- **Impact:** Inferred. "Read-only" holds only inside the `aurelia_hil` tools. During a physical run, an observing session could, without calling any MCP tool:
  - press actuation buttons in the paired dashboard tab;
  - stop the browser, which releases the port, then open the port from PowerShell. Opening resets the Mega, which restores cold, LP-low and no-flow inputs;
  - run `arduino-cli upload`.

  Codex's own plan notes that a read-only file sandbox alone is not enough ([plan:96](AI_HARDWARE_INTEGRATION_IMPLEMENTATION_PLAN.md#L96)).
- **Fix:** configuration only, no code change. Run the observing session restricted, and make that the first checklist step.
  - **Claude Code.** This is the configuration my probe tested. Save the `aurelia_hil` entry alone in a file such as `bench-mcp.json` and start:

    ```powershell
    claude --mcp-config bench-mcp.json --strict-mcp-config `
      --allowedTools mcp__aurelia_hil__bench_status mcp__aurelia_hil__get_snapshot mcp__aurelia_hil__describe_signal mcp__aurelia_hil__read_window `
      --disallowedTools Bash PowerShell Edit Write NotebookEdit WebFetch
    ```

    Leave `ToolSearch` allowed, because Claude Code uses it to load the MCP tools. Do not use bypass or auto-approval modes in a bench session.
  - **Codex.**
    - Create a `[profiles.bench]` profile with `sandbox_mode = "read-only"` and `approval_policy = "untrusted"`, and disable `node_repl` for it (`mcp_servers.node_repl.enabled = false`).
    - Start it with `codex --profile bench`. Codex CLI 0.91.0 also accepts `-s read-only -a untrusted` directly.
    - Confirm with `/mcp` that only `aurelia_hil` is listed before you begin.
    - Use the CLI or IDE session for the bench, not the desktop app with computer use.
  - **During the run.** Deny any command proposal that mentions a COM port, `arduino-cli`, `taskkill` or `Stop-Process`, or the browser.
- **When:** before validation.

### H2 — High · Retention silently deletes physical evidence

- **Location:** [runStore.mjs:93-98](hil-diagnostics/src/runStore.mjs#L93-L98). The retention test asserts this deletion as intended behavior ([collector.test.mjs:131-152](hil-diagnostics/test/collector.test.mjs#L131-L152)).
- **Evidence:** Code.
  - When 12 runs are loaded, a new pairing first deletes the oldest run file.
  - The run's mode is ignored, so a `mock` pairing can delete a `real_hil` run.
  - A new run is created by every Stop/Start, every page reload, and every collector restart followed by re-pairing.
  - Neither the UI nor the terminal warns.
- **Impact:** [AGENT.md](AGENT.md) requires original measurement records to be preserved. A bench day with retries can easily reach 12 pairings. The 13th removes the earliest physical trace, perhaps the one the Phase 2 decision depends on.
- **Fix:** never delete `real_hil` runs automatically.
  - Either refuse a new pairing at the limit, with a clear terminal message, or move the oldest file out of the managed folder.
  - Prune `mock` runs only.
  - Rewrite the retention test to assert that physical runs are preserved.
- **When:** workaround before validation (copy `%LOCALAPPDATA%\AureliaHIL\runs\` after each scenario). Code fix before Phase 2.

### M1 — Medium · A paired run stops archiving after about 53 minutes

- **Location:** [runStore.mjs:9](hil-diagnostics/src/runStore.mjs#L9) and [runStore.mjs:114-116](hil-diagnostics/src/runStore.mjs#L114-L116).
- **Evidence:** Measured.
  - Every 500 ms the archive gains one telemetry row of 740 bytes and two keepalive rows of 280 bytes each. That totals 2,656 bytes per second, which fills the 8 MiB quota in 52.6 minutes.
  - A paired session lasts four hours.
  - Each telemetry row stores both the raw line and its parsed copy, which roughly doubles its size.
- **Impact:**
  - After about 53 minutes, rows stay readable only in the live window, which holds the last 341 seconds, and are no longer saved.
  - Status reports `unarchived from cursor N`, but the operator guide gives the limit only as 8 MiB, not as a duration.
  - Re-pairing to work around the quota adds runs, which makes H2 worse.
- **Fix:**
  - Roll over to numbered segment files instead of stopping at a hard limit.
  - Archive the raw line only, and parse it again on recovery.
  - State the duration in the operator guide.
- **When:** document before validation; fix before Phase 2.

### M2 — Medium · After a run ends, the agent cannot find it

- **Location:**
  - [collector.mjs:99-101](hil-diagnostics/src/collector.mjs#L99-L101) clears the active run;
  - [collector.mjs:113](hil-diagnostics/src/collector.mjs#L113) already serves `/v1/runs`;
  - [mcp.mjs:32-41](hil-diagnostics/src/mcp.mjs#L32-L41) has no listing tool;
  - [liveMirror.js:108-109](hil-dashboard/src/diagnostics/liveMirror.js#L108-L109) and [LiveObservation.jsx:37](hil-dashboard/src/components/LiveObservation.jsx#L37) hide the run ID once observation stops.
- **Evidence:** Code. After Stop observation, or after a collector restart, `bench_status` and `get_snapshot` on the active run both return `no_active_run` with no run ID. Only a UUID copied beforehand can retrieve the run.
- **Impact:** Analysing the finished physical trace, the main purpose of keeping archives, depends on a manual note. Phase 2's planned run comparison needs a way to discover runs.
- **Fix:** add a read-only `list_runs` tool. It should return each run's ID, mode, first and last wall time, row count, archive state, and whether it ended cleanly or stopped mid-run (L5). Keep the last run ID visible after Stop. This is my report's `hil_runs`/`hil_get_run` ([§7.2](AI_HARDWARE_INTEGRATION_FEASIBILITY_CLAUDE.md#L270-L285)), and it needs no architectural change.
- **When:** before Phase 2. The checklist already asks the operator to record the run ID.

### M3 — Medium · Pre-existing, made more confusing by Phase 1: after a recovered read error, the link stays in ERROR, keepalives stop, and the observer reports stale

- **Location:**
  - [useSerial.js:122-133](hil-dashboard/src/hooks/useSerial.js#L122-L133);
  - [HilContext.jsx:273-278](hil-dashboard/src/context/HilContext.jsx#L273-L278) and [HilContext.jsx:417-418](hil-dashboard/src/context/HilContext.jsx#L417-L418);
  - [FlowPulse.h:59](hil_firmware/FlowPulse.h#L59);
  - [runStore.mjs:169](hil-diagnostics/src/runStore.mjs#L169).
- **Evidence:** Code.
  - **Dashboard.** After a recoverable Web Serial read error, the read loop resumes on the same port 3 s later but never sets the state back to CONNECTED. The keepalive effect and the dose controller both require `serial === 'connected'`. Keepalives therefore stop, and any active delivery ends as "Lost live telemetry".
  - **Mega.** Brew flow disarms 3 s after the last keepalive, while the Aurelia may still demand flow.
  - **Collector.** A frame counts as live only when the batch's link is CONNECTED. `get_snapshot` therefore shows stale or unknown, while `read_window` still shows `rx.telemetry` arriving with no matching keepalive writes.
- **Impact:** Inferred. A framing or buffer-overrun error is the most likely USB anomaly on a real bench. It would produce a possible doser alarm, and an evidence picture that an agent could misread. Phase 1 did not cause this, but its observer reports it unclearly.
- **Fix:** this changes the existing dashboard, so it needs separate authorization.
  - Restore CONNECTED, or a distinct `RESUMED` state, after a successful resume, and add a browser test that injects a read error.
  - In the observer, report the age of the last valid frame independently of the link state, so an agent can say "frames arriving, link flagged ERROR".
- **When:** decide before Phase 2. During validation, end the scenario if the USB status shows ERROR.

### M4 — Medium · Evidence records no firmware or build identity

- **Location:** [runStore.mjs:193](hil-diagnostics/src/runStore.mjs#L193). [Plan:78](AI_HARDWARE_INTEGRATION_IMPLEMENTATION_PLAN.md#L78) called for "claimed build and confidence in identity".
- **Evidence:** Code. The values `firmware: 'unknown'` and a fixed wiring string are hard-coded. The checklist asks the operator to confirm the flashed sketch verbally, but the run file records nothing about it. The current sketch has no version banner.
- **Impact:** Phase 2 rules and run comparisons cannot detect runs made with different firmware.
- **Fix:** no firmware change is needed.
  - At pairing, record a build claim from the operator: git commit, SHA-256 of the uploaded `.ino` and `.h`, and upload date. Label it `operator-declared`.
  - The firmware banner from my report ([§11](AI_HARDWARE_INTEGRATION_FEASIBILITY_CLAUDE.md#L496-L515)) belongs in Phase 4.
- **When:** before Phase 2.

### M5 — Medium · Test gaps that matter for the next phases

- **Location:** [hil-diagnostics/test/](hil-diagnostics/test/).
- **Evidence:** Code. The suite covers the stated acceptance list well. Not covered:
  - a read error followed by resume (M3);
  - archive duration and rollover (M1);
  - preservation of physical runs under retention (H2);
  - finding a run after it ends (M2);
  - a second MCP client (I covered Claude Code with a probe, not a committed test);
  - main-thread load while the dashboard is busy;
  - the four-hour session expiry (acknowledged by Codex);
  - latency percentiles from more than 20 samples.
- **Fix:** add these tests alongside the H2 and M1–M4 fixes. Report p50, p95 and maximum over at least 100 frames.
- **When:** before Phase 2.

### Low findings

| ID | Finding | Location | Fix | When |
|---|---|---|---|---|
| L1 | Every MCP failure returns the same "Observation unavailable" text, whether the collector is down, the key is wrong, the run is unknown, the query is invalid (for example `from` without `to`) or the rate limit was hit. The agent cannot correct its own query. | [mcp.mjs:27-29](hil-diagnostics/src/mcp.mjs#L27-L29) | Return a short error code for each status class, without internal detail | Before Phase 2 |
| L2 | The run mode defaults to *Physical bench* and is declared by the operator. A mock session left on the default is labelled physical, and it also counts toward H2. | [LiveObservation.jsx:6](hil-dashboard/src/components/LiveObservation.jsx#L6) | Make the operator choose explicitly, with no default | Before Phase 2 |
| L3 | The source label `heartbeat` on the Mega's `flow_keepalive` can be confused with the observer's HTTP "producer heartbeat". | [HilContext.jsx:276](hil-dashboard/src/context/HilContext.jsx#L276) | Rename it `flow keepalive` | Before Phase 2 |
| L4 | Events and archive rows carry no schema version. | [collector.mjs:16-23](hil-diagnostics/src/collector.mjs#L16-L23) | Add `schema: 1` before Phase 2 rules read archives | Before Phase 2 |
| L5 | A cleanly ended run cannot be told apart from a crashed one. Ending a run writes only a terminal gap, and only when events are missing. | [collector.mjs:90-101](hil-diagnostics/src/collector.mjs#L90-L101) | Write an explicit end record | Before Phase 2 |
| L6 | Inferred: browsers slow down timers in hidden tabs. This could make the producer read stale, and could also delay the dashboard's own 100 ms dose timer, which predates Phase 1. Whether an open serial port exempts the tab is unverified. | [liveMirror.js:3](hil-dashboard/src/diagnostics/liveMirror.js#L3), [:57](hil-dashboard/src/diagnostics/liveMirror.js#L57) | Keep the tab visible during physical runs. Check on the bench by hiding it for 6 minutes. | Before validation (procedure) |
| L7 | Every 100 ms flush receives the full status in reply, including up to 2,048 missing ranges, which the browser parses each time. | [runStore.mjs:177](hil-diagnostics/src/runStore.mjs#L177) | Return a compact acknowledgement to the producer | Later |
| L8 | More than 256 queued appends ends archiving for the rest of the run, and every row opens and closes the file. The measured append rate (about 3,000 rows per second against a worst-case backlog of about 320 per second) makes this unlikely in practice. My first measurement, which fed 600 rows without letting the writer run, did trigger it. | [runStore.mjs:114-128](hil-diagnostics/src/runStore.mjs#L114-L128) | Use a persistent write stream. Resume archiving after the backlog clears, with an explicit gap record. | Later |
| L9 | The `Host` header must be exactly `127.0.0.1:<port>`. This is a correct defense, but Phase 3 SSH forwards must keep the same port number, and clients that use `localhost` are refused. | [collector.mjs:49](hil-diagnostics/src/collector.mjs#L49) | Document it, or make the accepted host configurable | Before Phase 3 |
| L10 | Windows ignores POSIX file modes (`0o600`, `0o700`). Protection relies on the user-profile permissions, and any process running as that user can read `observer.key` and the archives, including an agent's shell. | [collector.mjs:149-151](hil-diagnostics/src/collector.mjs#L149-L151) | Document it. For the Phase 2 worker under its own account, grant the read key explicitly. | Before Phase 2 |
| L11 | Startup recovery truncates a torn final line in place, which alters the original record. | [runStore.mjs:60-64](hil-diagnostics/src/runStore.mjs#L60-L64) | Copy the torn bytes to a sidecar file before truncating | Later |

### Pre-existing issues relevant to the physical run (not Phase 1 regressions)

| Issue | Location | Note |
|---|---|---|
| The diagnosis view reads `boardOutputs.flow1Hz`, which is never set, so the no-flow mismatch is never raised. Codex also reported this. | [AIDiagnostics.jsx:72](hil-dashboard/src/components/AIDiagnostics.jsx#L72) | Low |
| Twelve baseline lint errors, including `readLoop` used before its declaration. `connect` therefore keeps the first render's read loop. This is harmless today because the observer object never changes. | [useSerial.js:37](hil-dashboard/src/hooks/useSerial.js#L37) | Low |
| `POWER_ON_001` expects heater = 1, but D27 is unwired, so the test cannot pass. | [testCases.js](hil-dashboard/src/domain/testCases.js) | Low; noted in my feasibility report, Appendix B |
| The README Quick Start says to open port 5174; Vite's default and the Phase 1 report use 5173. Pairing accepts both. | [hil-dashboard/README.md:23](hil-dashboard/README.md#L23) | Low; use the report's `--port 5173 --strictPort` |
| The recovered-read-error behavior described in M3. | See M3 | Medium |

---

## 5. What I did not verify

- **Physical evidence and Codex's own probes:** nothing physical (detector polarity, isolation, board-side pulses, real USB timing, Windows COM behavior), and I did not rerun Codex's app-server probe or `npm audit`.
- **Long durations:** the four-hour session expiry and a full 53-minute archive fill on real time.
- **Background-tab throttling (L6):** inferred from browser behavior in general, not measured here.
- **Whether Codex's Windows read-only sandbox blocks COM-port access:** not tested. H1 assumes it might not, as Codex's plan also does.

---

## 6. Architecture comparison and reuse of my recommendations

**Codex's design is the better choice for Phases 1–3.** My feasibility report proposed a bridge daemon that would be the only program holding the COM port. That would have meant moving the dashboard's control logic (keepalives, dose controller, LP controller) onto a WebSocket client and retesting all of its timing. Codex instead mirrors what the existing serial owner already sees and does. This keeps the timing that was already validated and never re-opens the port. It also makes the MCP layer read-only by construction: nothing in the package can open a port. The dashboard's 5-condition byte-identity test is exactly the evidence a noninterference claim needs.

**Where the bridge would still help.** It would allow observation with no browser open, and give ownership a single place. Both matter only when a test runner needs the port (Phase 5). Codex's plan already handles that with an explicit, awaited handoff. Do not change the architecture now.

**My recommendations that fit Codex's design without architectural change:**

| From my report | Adoption in the current design | Finding |
|---|---|---|
| Agent-side permission layer: deny rules, restricted sessions, no bypass modes ([§7.3](AI_HARDWARE_INTEGRATION_FEASIBILITY_CLAUDE.md#L299-L303), [§11](AI_HARDWARE_INTEGRATION_FEASIBILITY_CLAUDE.md#L496-L515)) | A documented bench profile for each agent, using the commands in H1 | H1 |
| `hil_runs` / `hil_get_run` | `list_runs` over the existing `/v1/runs` endpoint | M2 |
| Firmware identity banner | Operator-declared build at pairing now; firmware banner in Phase 4 | M4 |
| Machine-readable source classes (measured, commanded, derived, unwired) | Add an `evidence_class` value next to Codex's free-text `origin`, so Phase 2 rules can filter without parsing text | Low (new) |
| Host-loss safe-state decision for the temperature and LP relays | Still open from my Appendix C; needed before Phase 5, not Phase 2 | — |

Already covered by Codex: timing segments for resets and counter wraps, `tx.written` provenance, the no-raw-serial rule, and archived artifacts with rollback (Phase 4).

**One finding for Phase 2.** My probe showed Claude Code can run the same tools non-interactively (`claude -p` with a pinned tool allowlist and JSON output). Phase 2's explanation worker could therefore use either agent. For Codex, check that `codex exec` can call MCP tools without an approval prompt that nobody is there to answer. My report cites one GitHub issue where such calls were cancelled ([§7.3](AI_HARDWARE_INTEGRATION_FEASIBILITY_CLAUDE.md#L302)).

---

## 7. Additions to the supervised physical checklist

Add these to the [Phase 1 report's checklist](AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md#L165-L172). None requires a code change.

1. **Before pairing, start the observing agent restricted (H1).** Confirm the tool list shows only `aurelia_hil`, and that shell and browser or computer-use tools are unavailable or set to ask.
2. **Run each scenario in its own pairing, keep it under 50 minutes (M1), and keep the dashboard tab visible (L6).**
3. **After each scenario,** record the run ID and the operator-declared build (M2, M4). Copy the run's `.ndjson` file out of `%LOCALAPPDATA%\AureliaHIL\runs\` (H2).
4. **If the USB status shows ERROR during a scenario,** end the scenario and record it as a USB event (M3). Reopen the port only deliberately, noting that this resets the Mega.
5. **Physical noninterference check.** During an approved G1 delivery, close the collector terminal.
   - **Expected:** no change in dose behavior, no new Aurelia display alarm, the dashboard keeps receiving frames, and the observation panel shows offline.
   - **Afterwards:** re-pair, which creates a new run.
   - **If dose behavior changes:** stop, preserve both runs, and treat it as a blocker.
6. **Keep Codex's existing items,** including resolving the COM8/NO8 BTN20 1/7 versus 2/5 dispute before any Stop scenario.

**Success for the physical validation.**
- Two `get_snapshot` calls during one approved scenario return advancing sequence numbers and device uptimes, with frame age under 2 s.
- `read_window` shows each command request alongside its `tx.written` record.
- Keepalive gaps in the real trace stay under 2 s.
- Step 5 shows no change in dose behavior.
- The run file is preserved outside the managed folder.

---

## 8. Corrections required before Phase 2

1. **H2:** physical runs are never deleted automatically, and the retention test is rewritten to assert that.
2. **M1:** archive rollover, with the duration documented.
3. **M2:** a `list_runs` tool, and the last run ID kept visible after Stop.
4. **M4:** an operator-declared build recorded at pairing.
5. **M5:** tests for the cases listed under M5.
6. **M3:** a decision on whether to fix the recovered-read-error state in the dashboard (separately authorized). At minimum, the observer reports frame age independently of the link state.
7. **H1 written down:** a bench profile and example configuration for Claude Code and Codex, kept next to [codex-mcp.example.toml](hil-diagnostics/config/codex-mcp.example.toml).
8. **Low items:** L1, L2, L3, L4 and L5, which Phase 2's rules and worker depend on.
9. **One supervised physical trace,** passing the success criteria in section 7 and reviewed against the mock reference, as Codex's report already requires.

---

## 9. Final verdict

**Phase 1 is ready for supervised physical validation, provided the observing agent is restricted (H1) and each run file is backed up (H2).**
- **The core claim holds.** I reran every automated result, and the dashboard remains the only USB owner.
- **Observation does not alter the serial traffic.** Commands and keepalive timing were identical under all five observer conditions.
- **The evidence is labeled honestly.** It distinguishes detector indications, generated stimulus and requested values, and it marks unwired channels as unavailable.
- **The MCP tools work with both agents.** Claude Code and Codex use the same unchanged adapter.

**Phase 2 should wait** until physical runs cannot be deleted automatically, archives cover long sessions, ended runs can be found, the build is recorded with each run, the missing tests exist, and one physical trace has been reviewed. Keep Codex's architecture throughout. Adopt the five recommendations in section 6 within it.
