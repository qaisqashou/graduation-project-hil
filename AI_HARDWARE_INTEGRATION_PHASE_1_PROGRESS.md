# Phase 1 progress checkpoint

**Current status, 25 November 2026.** Phase 1 software checks passed after the independent audit. Physical validation and the decision on the pre-existing USB recovery behavior are pending. The 25 November entry supersedes the original implementation milestones. Use the [final report](AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md) for the file manifest, startup procedure, evidence and operator checklist.

## Recovery and verified milestones

### 25 November · Independent audit follow-up

Physical validation remains pending. The [revised report](AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md#audit-corrections) records changes to retention, segmented archives, operator-declared firmware, run lookup, and fresh-frame reporting during a dashboard USB error. An ordinary development chat still has other tools. The first physical checklist step now checks the restricted client, and the mock-only preflight captured the installed Codex CLI’s tool menu.

Service/MCP tests passed 14/14 and browser tests passed 4/4. The 100-frame run measured 128 ms p95 and a 535 ms worst keepalive gap. One earlier attempt timed out before synthetic load began. A simulated clock exercised the four-hour session boundary. Production build, dependency audit and the IDE Codex tool probe passed. Repairing the pre-existing dashboard keepalive behavior requires separate authorization. No physical test or Phase 2 work took place.

An additional isolated 100-frame repeat passed at 129 ms p95 and a 539 ms maximum keepalive gap. The earlier timeout remains unexplained.

- The requested implementation exists in the working tree. Current repository HEAD is `2f03029`; the earlier session began on `b52e479` with user changes already present. The intervening firmware commit belongs to the existing project history. Phase 1 has no firmware diff. The old 23-file/diff-size estimate is not an inventory of the final work; untracked files and pre-existing edits make a raw Git diff misleading.
- Implemented the browser mirror, loopback collector, bounded NDJSON store, read-only stdio MCP adapter, pairing/status UI, mocked tests, and example configuration. The dashboard remains the only serial owner. No physical device has been accessed.
- Project `.codex/config.toml` is ignored and the installed CLI reported its Windows trust-path mismatch. Registered the adapter with `codex.cmd mcp add aurelia_hil -- node <absolute adapter path>` in the user configuration. `codex.cmd mcp get aurelia_hil --json` reports enabled. `python hil-diagnostics/test/discover-codex.py` returned all four tools through the actual Codex app-server. SDK calls exercised all four and returned two advancing mock snapshots.
- From `hil-diagnostics`, `npm.cmd test` passed eight tests before two additional retention/rollover tests were added. `npm.cmd run test:browser` passed three tests, including five controlled USB traces and live local HTTP observation. Latest completed pre-resume measurements were 127 ms p95 and a 514 ms maximum keepalive gap. `npm.cmd run build` from `hil-dashboard` passed earlier; the whole-dashboard lint reported the existing 12 errors and one warning. Final reruns and any new findings belong below.

## Current file inventory

- Existing dashboard files with Phase 1 changes: `hil-dashboard/src/hooks/useSerial.js`, `hil-dashboard/src/context/HilContext.jsx`, `hil-dashboard/src/components/AIDiagnostics.jsx`, `Dashboard.jsx`, `Simulation.jsx`, `TestRunner.jsx` (the last three in the same components directory), and `hil-dashboard/vite.config.js`.
- New dashboard files: `hil-dashboard/src/components/LiveObservation.jsx`, `hil-dashboard/src/diagnostics/liveMirror.js`, `hil-dashboard/src/diagnostics/liveMirror.test.js`.
- New host package: `hil-diagnostics/package.json`, `package-lock.json`, `config/codex-mcp.example.toml`, `src/collector.mjs`, `src/runStore.mjs`, `src/signals.mjs`, `src/paths.mjs`, `src/mcp.mjs`, `test/fixture.mjs`, `test/fixtures/g1-serial.ndjson`, `test/collector.test.mjs`, `test/mcp.test.mjs`, `test/dashboard-serial.spec.mjs`, `test/discover-codex.py` (all relative to `hil-diagnostics/` after the manifest).
- Machine-local configuration: `.codex/config.toml` and the named `aurelia_hil` entry in the user Codex configuration. No stored producer credential in the checkout.

## Next steps at recovery

1. Finish the release review, verify actual Codex invocation capability against an isolated mock and close any Phase 1-specific reliability issues.
2. Rerun the complete mocked tests, discovery and dashboard build. Record conditions, results and outstanding baseline lint issues.
3. Finish the README startup pointer and `AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md`. Verify file references, firmware status and physical checklist. Stop before Phase 2.

### Codex invocation milestone

Extended `hil-diagnostics/test/discover-codex.py` and added `hil-diagnostics/test/codex-live-fixture.mjs`. The IDE-bundled Codex app-server supports direct MCP calls on an ephemeral thread. Executed `python hil-diagnostics/test/discover-codex.py --live` from the project root. **Passed** discovery, all four actual tool invocations and two fresh snapshots (Mega mock uptime 500 → 1000 ms). The probe used the registered adapter, ephemeral read credentials and mock data only. The sandbox could not open Codex's state database; the normal-permissions run succeeded. Remaining work is the final reliability review, complete tests/build and operator report.

### Reliability and build milestone

Reviewed capture ordering, duplicate pairing, port ownership, persistence failures, freshness across reconnects, bounded retention, credentials and signal provenance. Hardened `collector.mjs` to acquire both listeners before repairing archives, `runStore.mjs` to stop appending after a failed write and bound gap bookkeeping, and `liveMirror.js` to reject overlapping pairing. Extended `collector.test.mjs`. Final `npm.cmd test` passed **11/11**. Final `npm.cmd run build` passed (1,919 modules). `npm.cmd audit --omit=dev --json` reported zero known production vulnerabilities in the diagnostics package. Whole-dashboard lint still reports its recorded baseline of 12 errors and one warning. Remaining actions: record the final browser results, finish the report/README and check the inventory.

### Final acceptance and handoff

- Final `npm.cmd run test:browser` passed **3/3**, including identical USB command sequences under five observer conditions, malformed/fragmented data, skipped/rejected writes and tab-close staleness. Final wall-clock mock run measured **129 ms p95** frame emission to visible read and **516 ms** maximum keepalive spacing over 20 frames.
- Repeated `python hil-diagnostics/test/discover-codex.py --live` against the final collector. Actual IDE app-server discovery and all four direct calls passed; two fresh snapshots advanced from 500 to 1,000 ms of simulated device uptime.
- Added the startup pointer in `hil-dashboard/README.md` and completed `AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md`. The report records every Phase 1 source/configuration file, test commands, limitations and the local physical acceptance procedure. Existing firmware and wiring were outside the work.
- **Remaining:** operator review and supervised physical validation only. No physical port was opened. The outstanding whole-dashboard lint findings are unrelated and require a separately authorized task if the user wants them fixed. Do not start Phase 2 without the user's explicit approval.
