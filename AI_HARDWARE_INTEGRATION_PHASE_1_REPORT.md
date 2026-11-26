# Phase 1 report — Live read-only diagnostics for the Aurelia HIL bench

**Revised 25 November 2026 after independent review · Software acceptance PASS · Physical validation pending**

Codex can query an ongoing dashboard session through four read-only MCP tools. The dashboard remains the sole USB owner. The **IDE-bundled Codex app-server** discovered and called all four tools against an isolated mock run after the audit corrections. It retrieved two fresh snapshots with device uptime advancing from **500 to 1,000 ms** and read both events back by cursor. The original 20-frame browser test measured **129 ms p95 frame-to-reader visibility** and a **516 ms maximum keepalive gap**.

The software is ready for an attended physical validation. No physical COM port was opened, no hardware command was issued to the real bench, and this work made no firmware, pin assignment or wiring change. An examiner can reproduce the software results without a Mega. A successful test on the installed Aurelia requires a separate operator run. [Approved Phase 1 criteria](AI_HARDWARE_INTEGRATION_IMPLEMENTATION_PLAN.md) · [Progress checkpoint](AI_HARDWARE_INTEGRATION_PHASE_1_PROGRESS.md)

The [independent audit](AI_HARDWARE_INTEGRATION_PHASE_1_CLAUDE_AUDIT.md) reproduced the original 20-frame result at 136 ms p95 and a 519 ms worst keepalive gap, and reported successful Claude Code reads from a mock collector. The revised checklist starts with a restricted observer. Use the [audit corrections](#audit-corrections) and the updated checklist for the next bench session.

## Audit corrections

**25 November verification.** The service and MCP suite passed 14/14 and the browser suite passed 4/4. The 100-frame mock test measured 84 ms p50, 128 ms p95 and 130 ms maximum from frame emission to a readable response. The longest keepalive interval was 535 ms. The second half included 25 ms of synthetic main-thread work every 100 ms. One earlier run timed out waiting for a frame before the load began. The test now records the frame number and last reader response on failure. Its timing thresholds are unchanged. These are host measurements; model response time and physical USB timing remain outside the test.

A separate repeat of the same 100-frame test passed at 69 ms p50, 129 ms p95, 130 ms maximum and a 539 ms maximum keepalive gap. The earlier timeout did not reproduce and its cause remains unknown.

The production dashboard build passed (1,919 modules), and `npm.cmd audit --omit=dev --json` reported zero known diagnostics production dependency vulnerabilities. Whole-dashboard lint reproduced the baseline of 12 errors and one warning. The IDE app-server called all four tools using mock data, and the restricted CLI passed the separate tool-menu preflight. No physical device was opened.

| Finding | Current behavior and remaining limits |
|---|---|
| H1 · Observer permissions | The first physical checklist step verifies a dedicated CLI tool inventory. The unrestricted IDE and desktop sessions remain development environments. The preflight inspects the tools advertised to a dummy model on loopback. Windows COM-device isolation remains untested. |
| H2 · Physical evidence retention | At 12 retained runs, the collector rejects the next pairing with an operator-facing explanation. All modes receive this protection, including mislabeled or empty sessions. Refusal preserves the existing producer. A mock test verifies the original physical-labeled file byte for byte after refusal and checks retention after restart. |
| M1 · Archive duration | Each run now rolls from its base NDJSON into up to seven numbered parts of 8 MiB each. At the audit’s measured 2,656 bytes/s, one part covers about 53 minutes and 64 MiB about seven hours. These are estimates. The four-hour producer session, available disk, write backlog and actual event rate can limit capture earlier. The 2,048-event query window covers about 5.7 minutes at the measured rate. Use the archived files for older evidence. |
| M2 · Ended run discovery | After **Stop observation**, the tab displays the last observed UUID. After a reload or collector restart, ask for `bench_status.recentRuns`, then call `read_window` with an explicit UUID. `active: false` means the run is historical. It does not establish a clean shutdown. |
| M3 · USB read error | The mock browser reproduced continued valid RX on the same connection while the dashboard remained in ERROR and stopped keepalives. The observer exposes `serial`, `frameState` and `frameAgeMs` independently. The overall state stays degraded (`stale`). The UI warns the operator. Restoring keepalives changes the pre-existing hardware control policy and requires separate approval. |
| M4 · Firmware identity | At pairing, the operator may enter the source commit, separate SHA-256 hashes for the uploaded sketch and header, and the upload date. The archive header and MCP expose this as `firmwareClaim` with `operator-declared` confidence. Omitted claims and legacy archives have unknown identity. The checkout alone cannot identify what was flashed. |
| M5 · Coverage | Tests cover refusal at capacity, segment replay and final quota, legacy evidence, end-of-run MCP lookup, resumed RX, firmware claims from the UI, and the exact four-hour expiry using an injected clock. The timed browser test now measures 100 frames, including 50 with synthetic main-thread load. Claude compatibility is attributed to the independent review. |

## Implemented architecture

```text
Aurelia ↔ isolated interface ↔ Mega ↔ USB ↔ dashboard serial reader / queued writer
                                                   │
                                      bounded observation copies
                                                   ↓
                          Vite same-origin proxy → producer listener (43171)
                                                   │
                                        live state + NDJSON writer
                                                   │
Codex IDE / CLI ↔ stdio MCP adapter → reader listener (43172) ─┘
```

1. **Capture.** The existing reader still decodes complete lines and the existing writer still serializes commands. The mirror copies raw decoded lines, classifies valid/invalid frames, and records requested, completed, skipped and failed host writes. Source tags identify UI, test-runner, flow, level, button and heartbeat activity. Capture includes scenario, step, injection context and group phases. A `tx.written` record confirms the host write completed. Board receipt and relay movement require other evidence. [Serial hook](hil-dashboard/src/hooks/useSerial.js) · [Controller](hil-dashboard/src/context/HilContext.jsx)
2. **Isolation from control timing.** Capture is opt-in. The callback only timestamps and enqueues bounded observations. HTTP, file writes and Codex calls run outside the hardware callbacks. The ring holds 256 events with 32-event batches, a 100 ms flush timer and one request in flight. Observation copies can be dropped under pressure. Sequence gaps identify lost evidence. The observation heartbeat uses HTTP during USB silence. It never generates a Mega keepalive. [Mirror](hil-dashboard/src/diagnostics/liveMirror.js)
3. **Live health and chronology.** One paired producer owns one UUID run; its sequence increases across USB connections, each identified separately. The newest envelope includes the latest valid frame independently of historical backfill. Producer heartbeat, serial state, age of the last valid frame, host arrival, device uptime, and archive status are available separately. The 2 s freshness limit applies to observed evidence. Duplicate events are ignored, and delayed events can fill missing ranges without refreshing an old hardware frame. A new connection or decreasing uptime starts a timing segment. Reboot versus counter wrap can remain ambiguous. [Run store](hil-diagnostics/src/runStore.mjs)
4. **Persistence.** A single asynchronous writer appends to the run’s current NDJSON part. The live query window retains 2,048 events per run. Full disk, writer backlog or total quota marks an incomplete archive while live reads continue. On startup the service reads complete lines in part order, flags torn tails, and preserves the original bytes. Restored evidence is historical. After a crash the missing tail can be of unknown length. [Collector](hil-diagnostics/src/collector.mjs)
5. **MCP.** The adapter exposes `bench_status`, `get_snapshot`, `describe_signal`, and `read_window`. Its network client makes GET requests to a fixed loopback host. It has no serial library, device handle, actuator operation, uploader or arbitrary command endpoint. Signal descriptions distinguish detector indications, generator state, temperature presets and unwired channels. [MCP adapter](hil-diagnostics/src/mcp.mjs) · [Signal definitions](hil-diagnostics/src/signals.mjs)

## Original acceptance results, 24 November

All tests below ran on Windows using Node 24.13.0. The host package pins MCP SDK 1.32.2 and Zod 4.6.7; the browser tests use Playwright 1.65.1 and headless Microsoft Edge. CLI discovery used Codex 0.91.0. The direct call probe used an installed VS Code extension app-server with `mcpServer/tool/call` support. Each collector test uses temporary storage and mock credentials. The hardware-facing browser tests replace `navigator.serial` before dashboard code runs.

| Criterion | Result | Evidence and scope |
|---|---|---|
| Original dashboard, observation disabled vs enabled | PASS | The real dashboard entry point ran a timed mock G1 Double dose in five controlled conditions: disabled, healthy, collector unavailable, disk-full status, and slow/hung observation. All produced identical serial lines in identical order and identical keepalive intervals. One chooser request and one USB open per scenario. |
| Flow, Stop and keepalives | PASS | The timed path emitted `set_flow1=good`, then `set_flow1=no_flow` immediately before G1 Stop (button index 4). Maximum controlled keepalive interval was 500 ms. Byte/order comparison found zero extra observer-originated writes. |
| Collector failure, stop/restart and storage failures | PASS | Browser tests stall/abort only the observation path. Service tests separately stop and reopen real loopback listeners, inject an `ENOSPC` writer failure, reach the file quota, exercise bounded memory and check recovery with a new pairing. Live data remains readable on archive failure. |
| Freshness, latency and producer heartbeat | PASS | In the real-time browser → proxy → collector → authenticated HTTP reader path, 20 mock frames at nominal 500 ms spacing gave 129 ms p95 from test emission to visible query response, below the 1 s target. The longest keepalive gap was 516 ms, below both the 2 s dashboard freshness window and 3 s Mega flow lease. The emitter timestamp precedes browser receipt; the measurement includes polling overhead. Model response time is outside this measurement. |
| Malformed/fragmented lines, omitted fields and stale data | PASS | Browser tests split frames, send malformed data and observe `rx.invalid`. Service tests show missing optional fields as unknown, an unwired heater as unavailable, and a producer heartbeat that cannot renew a hardware sample. |
| Disconnect, reconnect, reset/wrap and tab loss | PASS | Reopening the mock port changed the connection ID. Closing the browser expired producer and hardware freshness. Explicit 32-bit rollover opened a new timing segment. A stale envelope could not rewind the live snapshot. |
| Gaps, duplicates, reordering and persistence | PASS | Retried events appeared once. Backfill filled a known gap. Recovery read a valid archive prefix, reported a torn tail, retained cursor order, and left the restored run stale. Terminal undelivered events are marked when the final acknowledgement path is available. |
| Host write provenance | PASS | Browser tests exercised disconnected/skipped writes and a rejecting mock writer. Neither acquired a `tx.written` record for the failed request ID. |
| Authentication and read-only restrictions | PASS | One-use pairing, wrong origin/Host, role separation, wrong run, expired/ended session behavior, oversized body, query limits, and read-listener method rejection were covered by tests or explicit code review. The suite exercises ended-session rejection; the four-hour expiry is enforced in source and was not wall-clock soaked for four hours. |
| MCP discovery and live tool invocation | PASS | `codex mcp get` found the registration. The CLI app-server listed exactly four tools. An SDK client exercised them, then the IDE app-server invoked all four on an ephemeral mock thread, retrieved two fresh advancing snapshots and both event IDs. No model turn or device access was required. |
| Dashboard production build | PASS | Vite 5.4.21 built 1,919 modules successfully. |
| Whole-dashboard lint, separate existing baseline | FAIL | 12 errors and one warning, matching the previously documented count. They concern unused dashboard declarations, test-runner render purity, existing reducer assignments/exports and serial-hook declaration/dependency/empty-catch issues. No unrelated lint repair was made. [Prior project checks](docs/project/PROJECT_AGENT_REFERENCE.md) |
| Detector polarity, electrical isolation, board-side pulses, real USB timing, and two Codex queries on the physical run | NOT TESTED | Reserved for the supervised checklist below. No mock, successful build or dependency scan certifies electrical behavior. |

**Reproduction commands** from the repository root, in PowerShell:

```powershell
Push-Location hil-diagnostics
npm.cmd test
npm.cmd run test:browser
npm.cmd audit --omit=dev --json
Pop-Location

python hil-diagnostics/test/discover-codex.py
python hil-diagnostics/test/discover-codex.py --live

Push-Location hil-dashboard
npm.cmd run build
npm.cmd run lint
Pop-Location
```

The final suite totals were **11/11 Node tests** and **3/3 browser tests**, with no skips. The dependency audit reported **zero known production vulnerabilities** in `hil-diagnostics` at the time of the check. `git diff --check` passed, and the current Git status for `hil_firmware/` was clean. The production build and test subprocesses required normal OS process permissions on this host. For the browser suite use installed Edge on Windows, or select an installed Playwright browser channel via `HIL_BROWSER_CHANNEL`. On a host using bundled Chromium, install the matching Playwright browser first. The `--live` app-server probe needs a binary supporting direct tool calls; use `HIL_CODEX_BIN` to select it if needed. [Browser suite](hil-diagnostics/test/dashboard-serial.spec.mjs) · [Direct Codex probe](hil-diagnostics/test/discover-codex.py)

## Start the local system

1. **Open two PowerShell terminals on the USB-connected computer.** The packages are already installed in this checkout. On a fresh checkout, install the two pinned dependency sets once:

   ```powershell
   Set-Location 'C:\Users\qaisj\Desktop\graduation project'
   Push-Location hil-diagnostics
   npm.cmd ci
   Pop-Location
   Push-Location hil-dashboard
   npm.cmd ci
   Pop-Location
   ```

2. **Start the collector in terminal A.** Keep the terminal available to the bench operator.

   ```powershell
   Set-Location 'C:\Users\qaisj\Desktop\graduation project\hil-diagnostics'
   npm.cmd start
   ```

   It binds `127.0.0.1:43171` for ingest and `127.0.0.1:43172` for reads. The terminal prints a one-use pairing code valid for ten minutes. Press Enter there for a fresh code. The paired session expires after four hours. On Windows the collector creates `%LOCALAPPDATA%\AureliaHIL\observer.key` and `%LOCALAPPDATA%\AureliaHIL\runs\`. Keep that directory private to the intended account and back up important runs before the retention limit. Do not paste the operator pairing code or reader credential into chat.

3. **Start the existing dashboard in terminal B.**

   ```powershell
   Set-Location 'C:\Users\qaisj\Desktop\graduation project\hil-dashboard'
   npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
   ```

   Open `http://127.0.0.1:5173` in Edge or Chrome on that same PC. The development proxy forwards the observation path to the producer listener. Ports 5173 and 5174 are allowed for `localhost` and `127.0.0.1`. The compiled static bundle needs an equivalent same-origin proxy if deployed elsewhere.

4. **Pair the dashboard tab.** Open **AI Diagnostics → Live hardware observation**, enter the terminal code, select the correct mode and click **Start observation**. Use *Physical bench* only for an operator-supervised physical session; *Mock hardware* is a provenance label and does not create a simulator. Starting observation does not open a serial port. A paired producer with no physical frames may correctly show stale/unknown. Use only one normal HIL control tab.

5. **Use the normal dashboard serial connection only when the operator has cleared the physical checklist.** If the dashboard is already running a validated session, pair that same tab. A collector restart, a new Codex session or an MCP query does not require reopening USB. Return to AI Diagnostics to see run ID, frame health, evidence cursor, archive status and observation gaps. **Stop observation** ends the copy. It does not disconnect the dashboard, stop a physical brew or remove hazardous power.

### Connect Codex

The server is already registered on this computer under `aurelia_hil`. Open a fresh Codex session or reload the IDE extension so it loads MCP settings. Check `codex.cmd mcp get aurelia_hil --json` in PowerShell; use `/mcp` where the client supports it. The adapter starts on demand. It can advertise tools before the collector is running. Fresh data requires the collector, a paired dashboard and incoming valid telemetry.

For another checkout or user account, install the diagnostics package and register the absolute adapter path once, from the repository root:

```powershell
$adapterPath = (Resolve-Path -LiteralPath 'hil-diagnostics/src/mcp.mjs').Path
codex.cmd mcp add aurelia_hil -- node "$adapterPath"
codex.cmd mcp get aurelia_hil --json
```

The machine-local project config was created first. Codex CLI 0.91.0 reported a Windows canonical-path trust mismatch and ignored it. The verified fallback is the user-level entry in `%USERPROFILE%\.codex\config.toml`; this makes the tools discoverable across that user's projects. Both point to the same local adapter. Default same-user operation reads the local observer key. It does not require an API key in the dashboard or a producer token in Codex. For an isolated observer account, provision only the read credential via `HIL_READ_TOKEN` in the adapter launch environment and restrict operating-system device access separately. [Example configuration](hil-diagnostics/config/codex-mcp.example.toml)

### Example prompts

- “Use `bench_status`. Is the producer online, is USB connected, when did the last valid Mega frame arrive, and is this run being archived?”
- “Use `get_snapshot` on the active run for `pm`, `ev1`, `evl` and `flow1_hz`. Include the run ID, frame age, units and evidence sequence.”
- “Use `read_window` to read the first 30 events after cursor 20. Show the G1 request and its matching host write outcome. Identify any missing sequence ranges.”
- “Use `describe_signal` for `flow1_hz` and `heater`. Which value comes from the generator, and which physical channel is unavailable?”
- “Take two live snapshots during my supervised run. Report both device uptimes and sequence IDs. If the producer or hardware is stale, say what evidence stopped advancing.”
- “Capture has ended. Use `bench_status` to find retained run IDs. Show the last observed run’s declared firmware and read its available evidence window.”

### Restricted observer for physical sessions

From the repository root, before connecting the physical bench, run the inventory check. It uses the installed npm Codex CLI 0.91.0 and a local placeholder model endpoint. It examines the actual tool definitions on a request, never responds with an action, and exits nonzero if it sees an unexpected tool or enabled MCP server.

```powershell
python hil-diagnostics/test/observer-tool-inventory.py
```

After a pass, run each observer query from the same checkout with the same CLI and flags. Keep the dashboard and collector terminals under operator control.

```powershell
codex.cmd -s read-only -a never --disable shell_tool --disable unified_exec --disable connectors --disable collab -c mcp_servers.node_repl.enabled=false exec "Use bench_status and get_snapshot to report frame age, USB state and device uptime."
```

The captured menu included the four Aurelia tools, MCP resource readers, the plan tool and a local image-file viewer. It contained no command runner, code editor, browser driver or screen-control tool. This check applies to that CLI configuration. Rerun it after changing a model, CLI, plugin or setting. A failed preflight means keep that session on mock data. The IDE app-server probe verifies compatibility separately. It does not qualify an ordinary IDE session for the bench. [Inventory probe](hil-diagnostics/test/observer-tool-inventory.py)

For Claude Code, this checkout supplies a single-server config. From the repository root, the installed CLI supports the following restricted invocation. Use the session’s tool listing to confirm only the Aurelia tools and tool discovery are available before pairing. Managed policies can affect the effective inventory. The independent reviewer tested the mock adapter with Claude; the Codex preflight above checks Codex only.

```powershell
claude --restricted --permission-mode dontAsk --strict-mcp-config --mcp-config hil-diagnostics/config/claude-bench.json --tools ToolSearch --allowedTools mcp__aurelia_hil__bench_status mcp__aurelia_hil__get_snapshot mcp__aurelia_hil__describe_signal mcp__aurelia_hil__read_window
```

On Windows, access to the observer key and evidence files depends on the user profile’s ACLs. A same-user process with shell access can read those files. Tool restrictions apply to the chosen observing client. [Claude observer config](hil-diagnostics/config/claude-bench.json)

## Security, limitations and troubleshooting

The separation is enforced at the application boundary: producer and reader have different credentials, listeners and methods; both bind IPv4 loopback. The reader rejects browser-origin requests, writes and unknown signals. The producer requires the allowed dashboard origin, exact target host, an unexpired session, and matching run ID. Only local operator pairing issues producer credentials. Body, query size, duration, request rate, buffer, storage and timeout limits bound diagnostic work. USB ownership follows the original dashboard code. Application restrictions do not remove OS permissions from another process or from a separately enabled Codex shell tool. Anyone with access to the observer key can read evidence; protect the user profile. This release is for a trusted local bench.

| Symptom | Check and recovery |
|---|---|
| Tools missing or adapter fails to start | Check the resolved adapter path, Node availability and `npm.cmd ci` in `hil-diagnostics`. Reload the Codex client. Run the discovery probe. App-server warnings about absent MCP resource-list methods are compatible with this tools-only adapter; inspect the four tool names and successful tool calls. |
| “Observation unavailable” or “no active run” | Check terminal A. An unavailable read can mean missing key, wrong account, stopped collector or invalid run/query. `no_active_run` means the reader answered but no run is active. Pair the local tab. `describe_signal` works without a run. |
| Pairing fails | Use a fresh terminal code, correct local URL and the Vite proxy. An expired or reused code cannot pair a new session. If ports are occupied, identify the existing owner. A second collector refuses the occupied endpoint before touching the archive. |
| Collector stopped or page reloaded | The running dashboard retains its usual controls during a collector outage. Restart the collector, stop the expired observation if necessary, and pair again. This creates a **new run ID**. Reopened archives are historical. An unreported tail after a tab/process crash can have unknown length. |
| “Producer online” with a stale frame | Separate a live HTTP producer from valid USB RX. Inspect serial state, last valid RX age, invalid lines, and the connection ID. Avoid reopening a real Mega merely to refresh the display; port opening can reset it. |
| Disk full, queue overflow or quota reached | Live reads may continue while the archive is incomplete. Inspect `archive`, `pendingWrites`, `missing`, `firstAvailable` and `truncated`. Preserve the run, address storage and start a new paired run for a complete archive. A cursor addresses collector arrival order; producer sequence records original event order. |
| A field shows 0, unknown or unwired | A fresh `ev1`/`pm` bit describes the selected detector logic path. `flow1_hz` is calculated generator activity. D27 heater, pressure and alarm fields lack independent physical evidence. Use `describe_signal`; check the source and freshness before an electrical conclusion. |
| Bench and mock timings differ | Capture timestamps combine browser/collector clocks on the same PC. Browser suspension, scheduling, USB buffering and delayed transfers affect timing. Published p95 excludes model response time. Two nominal telemetry frames per second cannot resolve individual 27 ms pulse edges. |

The final review also addressed duplicate pairing, stale/reordered batches, collector process contention, torn archive tails and failure during a queued disk write. Phase 1 does not independently identify the flashed build, recover physical events missed during telemetry sampling, or verify coil/contact position. The known dashboard flow-field mismatch documented in the feasibility report and pre-existing lint findings remain separate work. No unrelated repair was undertaken.

## Complete file inventory

Paths separated by commas in a row name distinct files under the stated directory. The working tree contained other user changes before implementation. In particular, the existing `2f03029` firmware commit and wiring/document changes are outside this inventory.

| Status and directory | Files | Contribution |
|---|---|---|
| Modified · `hil-dashboard/` | `README.md`, `vite.config.js` | Operator guide link and the local ingest proxy. |
| Modified · `hil-dashboard/src/hooks/` | `useSerial.js` | Capture decoded RX and USB write intent/outcome inside the existing serial owner. |
| Modified · `hil-dashboard/src/context/` | `HilContext.jsx` | Attach the optional mirror and capture run context and command source. |
| Modified · `hil-dashboard/src/components/` | `AIDiagnostics.jsx`, `Dashboard.jsx`, `Simulation.jsx`, `TestRunner.jsx` | Add the status panel and label which dashboard path originated an existing command. |
| Created · `hil-dashboard/src/components/` | `LiveObservation.jsx` | Operator pairing, run mode, live health and stop-observation UI. |
| Created · `hil-dashboard/src/diagnostics/` | `liveMirror.js`, `liveMirror.test.js` | Bounded asynchronous mirror and failure/backpressure tests. |
| Created · `hil-diagnostics/` | `package.json`, `package-lock.json` | Pinned host/test dependencies and reproducible run scripts. |
| Created · `hil-diagnostics/src/` | `collector.mjs`, `runStore.mjs`, `signals.mjs`, `paths.mjs`, `mcp.mjs` | Loopback API/authentication, evidence lifecycle, signal provenance, OS data paths and four read tools. |
| Created · `hil-diagnostics/config/` | `codex-mcp.example.toml`, `claude-bench.json` | Codex registration and single-server Claude configuration. |
| Created · `hil-diagnostics/test/` | `fixture.mjs`, `fixtures/g1-serial.ndjson`, `collector.test.mjs`, `mcp.test.mjs`, `dashboard-serial.spec.mjs`, `discover-codex.py`, `codex-live-fixture.mjs`, `observer-tool-inventory.py` | Mock rig, G1 fixture, service/SDK/browser regression suites, direct Codex tool calls and the restricted CLI inventory preflight. |
| Created · repository root | `AI_HARDWARE_INTEGRATION_PHASE_1_PROGRESS.md`, `AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md` | Resumption checkpoint and final audit/operator handoff. |
| Configured · local, outside version control | `.codex/config.toml` (project-local, ignored); `%USERPROFILE%\.codex\config.toml` (user-level named entry) | Read-only adapter registration. The latter was verified with this host’s CLI. |

Installed `node_modules`, generated Vite `dist` and temporary test files are reproducible outputs. They are not implementation source. The normal collector creates a user-local key and evidence directory at first operator startup. No new production service is left running by the test suites.

## Supervised physical validation — operator checklist

- [ ] **Restrict the observing session before powering or pairing the bench.** Complete the [restricted observer preflight](#restricted-observer-for-physical-sessions). Keep a normal coding session away from the operating dashboard. Stop if the available tools include shell, process control, upload, browser automation, file edits or screen control.
- [ ] Use the established, locally approved HIL fixture, verified isolation and independent disconnect. Confirm the currently flashed sketch and dashboard revision with the operator. Keep the USB host and machine-side references isolated as documented. No rewiring or firmware upload is needed for this check. [Selected map](docs/aurelia-hil/20_current_wiring_map.md) · [Circuit audit](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md)
- [ ] Identify the sole serial-owning dashboard tab and the correct Mega. Close competing serial monitors. If the tab already has the port, retain that connection. A new USB open can reset a Mega; follow the existing bench startup conditions.
- [ ] Start the collector and pair that dashboard in *Physical bench* mode. Record the run ID and starting evidence sequence. Confirm that pairing and a Codex query introduced no additional serial open or hardware command.
- [ ] Keep the dashboard visible. Record firmware identifiers from the upload record if available. If USB shows ERROR, end the scenario under the bench procedure even if frame IDs keep advancing. A fresh detector sample cannot confirm that the flow lease is being renewed.
- [ ] During an already approved operator-controlled scenario, issue two `get_snapshot` calls and a `read_window` query. Record device uptime, frame age, new sequence IDs, detector indications, generator state, timestamps and command source. Verify the scenario and normal keepalives against the operator’s reference trace.
- [ ] If evaluating G1 Stop, first resolve the documented relay-8 contact discrepancy: the corrected BTN20 pair is **1/7** while the audited drawing paths reach **2/5**. Use the existing de-energized procedure for continuity checks. Preserve any panel/display observation separately from the USB trace. [Circuit audit](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md)
- [ ] When the bench is idle or otherwise cleared by the operator, stop **observation only**. Confirm the ordinary dashboard continues receiving frames. Preserve the run file, mark any gap or stale interval, and use the existing local shutdown procedure. Loss of the model, observer or USB is not proof of a safe physical output state.
- [ ] After each scenario, let pending writes finish. Copy the base `<run>.ndjson` and **every** `<run>.partN.ndjson` from `%LOCALAPPDATA%\AureliaHIL\runs` into the evidence backup. Verify filenames, file count and SHA-256 against the originals. At capacity, stop the collector and move one complete verified run set out of the managed directory before restarting. Retain the backup and document any unarchived interval.

**Final verdict.** All Phase 1 **software acceptance criteria passed** on the reviewed working tree. The separate whole-dashboard lint baseline remains open. Physical acceptance is pending the checklist above. Preserve one supervised physical trace and review it against the mock reference before deciding whether to authorize Phase 2.
