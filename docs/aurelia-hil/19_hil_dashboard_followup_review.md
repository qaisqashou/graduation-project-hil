# HIL Dashboard Follow-Up Review

> **Archived software review.** Findings apply to the version reviewed. See the [dashboard guide](../../hil-dashboard/README.md) for current behavior and the [bench record](10_test_scenarios_and_fault_injection.md#current-bench-status) for the pump issue.

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

Last reviewed: 2026-10-03, Asia/Amman

Review history: initial implementation review and documentation amendment on 2026-10-02; new-commit review on 2026-10-03. Finding IDs are retained so resolved items can be tracked.

Documentation amendment: 2026-10-02. Compared the supplied [HIL Dashboard Software Documentation](<C:/Users/qaisj/Downloads/HIL_Dashboard_Documentation.html>), labeled `2.0 (Rebuilt)`, with the implementation. This external file is in the user's Downloads folder and is not part of the repository. Its descriptions clarify intended scope; they do not establish that a feature was implemented or physically verified.

Reviewed implementation: [`hil-dashboard/`](../../hil-dashboard/), commit `1d809ef` (`Stabilize dashboard layout and simulation state`), compared with the previously reviewed `da5f52d` (`Add HIL dashboard and diagnostics`). The earlier implementation review started from a clean worktree; this review preserved the existing local report, documentation edits, package-lock changes, and unrelated untracked files.

Baseline: [16_hil_dashboard_review.md](16_hil_dashboard_review.md).

## Findings

The implementation has made substantial progress: all six main pages exist, state is shared, all seven demo test definitions are present, and logs can be exported. At the time of the review, the dashboard was not ready to provide trustworthy hardware test results. Several features exist visually but do not enforce the behavior described in the project documents.

Priority meanings: P1 = fix before relying on hardware commands, test results, or diagnosis evidence; P2 = incomplete behavior or quality issue to finish before presenting the dashboard as complete. No P0 emergency finding was identified in the inspected frontend.

## Findings at commit `1d809ef`

Commit `1d809ef` changes seven files, with nine insertions and 24 deletions:

- All six page roots replace `h-full` with `flex-1 min-h-0`, allowing their flex containers to size the scrollable area correctly.
- The three Live Signals sections add `shrink-0`, preventing them from being compressed vertically inside the scrolling flex layout.
- `applyPhysicsTick` stops deriving or replacing `simulatedInputs.temperature`. This fixes the manual-selection overwrite described in F03.

The layout changes are sensible source-level improvements. Browser initialization still failed, so actual scrolling, clipping, and laptop/mobile layout were not visually verified. Fixed column counts and the sidebar remain; the change does not establish complete responsive behavior.

**October review result.** F03 was resolved. Six P1 and six P2 findings were open at that revision. The transport hook, protocol, test cases, diagnosis rules, README, and package manifest are unchanged. The changed page components have layout-only differences; they do not alter test, command, logging, or diagnosis behavior.

| Finding | Status At `1d809ef` | Evidence |
|---|---|---|
| F01 - PASS evidence/completion checks | Open, P1 | Disconnected step-0 PASS reproduced again. |
| F02 - Unknown/stale telemetry | Open, P1 | Invalid messages and ignored null readings reproduced again; stream completion still leaves CONNECTED. |
| F03 - Manual temperature overwritten by physics | Resolved | COLD/HOT/MISSING preserved across 120 ticks in 12 starting-condition combinations. |
| F04 - Concurrent reset commands lost | Open, P1 | Current serial-hook probe still writes one of four commands. |
| F05 - Fault modes do not apply sensor overrides | Open, P1 | No-flow can retain 18.5 Hz; stuck-low can retain FULL; heater fault can retain HOT/OK. |
| F06 - Feedback ignored/applied state unverified | Open, P1 | Incoming flow/temperature discarded; command status path unchanged. |
| F07 - Unsupported diagnosis evidence | Open, P1 | Unsupported CONFIRMED rule and uncovered EV2 mismatch reproduced again. |
| F08 - Active run silently replaced | Open, P2 | Starting another run still replaces the first without a log. |
| F09 - Log history, persistence, and access | Open, P2 | Oldest-first order and latest-nine diagnosis selection remain; only layout changed. |
| F10 - Partial automatic simulation | Open, P2 | Fill/flow feedback absent; temperature feedback is now fully manual; cooling rounding remains. |
| F11 - EVHW overview/pin map | Open, P2 | Signal definitions and output cards unchanged. |
| F12 - Shortcuts/Settings | Open, P2 | Navigation handlers/routes unchanged. |
| F13 - Lint failure | Open, P2; one added lint error | 16 errors and 1 warning, compared with 15 errors and 1 warning previously. |

### F01 - P1: Operator-Entered PASS Has No Evidence Or Completion Checks

Code: [`TestRunner.jsx`](../../hil-dashboard/src/components/TestRunner.jsx), lines 57, 92, and 294; [`testCases.js`](../../hil-dashboard/src/domain/testCases.js), lines 39, 126, 170, and 195.

`handleStart` does not check serial connection, telemetry availability, signal validation, or preconditions. `recordResult` saves whichever result the operator clicks. PASS is available at the first step, even if expected outputs disagree with actual outputs.

Documentation clarification: section 6 explicitly describes manual result recording, including operator observation steps. The absence of an automatic verdict is therefore an intentional limitation of this version, rather than a failure to implement the friend's described manual workflow. The P1 finding remains because the dashboard stores an unqualified PASS with no completion/evidence checks; it does not distinguish operator judgment from a verified test result. A manual workflow can be valid if that distinction and its supporting observations are recorded.

Reproduced with the actual handler bodies and reducer in an isolated Node harness: start `POWER_ON_001` while disconnected, then record PASS at step 0. The log contains `expected_outputs.heater = 1`, `actual_outputs.heater = 0`, and `result = pass`.

The expected/actual display only colors values; it does not evaluate a result. `passCriteria` is only defined in the test data and is never consumed by the runner. No observation window or timeout is enforced. The fault tests record a single activation snapshot, rather than proving the later no-flow, refill-timeout, or heater response. Normal brew tests also do not prove accepted flow feedback and normal stopping.

Required correction: evaluate each test's ordered observations using fresh telemetry and confirmed input application. Require completed steps and defined timing windows. Use `needs_review` for missing evidence and `unsafe_to_test` when required signal validation/isolation is absent. Keep manual observations or overrides separately identified and justified; they must not become an unexplained system PASS.

### F02 - P1: Unknown Or Stale Outputs Are Presented As Known Readings

Code: [`HilContext.jsx`](../../hil-dashboard/src/context/HilContext.jsx), lines 12, 175, 186, and 190; [`serialProtocol.js`](../../hil-dashboard/src/domain/serialProtocol.js), line 39; [`Dashboard.jsx`](../../hil-dashboard/src/components/Dashboard.jsx), line 206; [`LiveSignals.jsx`](../../hil-dashboard/src/components/LiveSignals.jsx), lines 65-66; [`useSerial.js`](../../hil-dashboard/src/hooks/useSerial.js), lines 83 and 103.

Board outputs start at `0`, although the blueprint defines unavailable readings as `null`. Explicit `null` telemetry is skipped, so a previous ON value survives a message saying the channel is unknown. Disconnect changes the board connection label but leaves output values intact, and the views map unavailable values to OFF/CLOSED.

The parser accepts any parseable JSON shape without checking telemetry fields or value types. `{}`, `[]`, `1`, a command echo, and `{"ev1":"banana"}` were all accepted in isolated checks. Any accepted message then marks the board connected. There is no last-received timestamp or telemetry expiry. Opening Arduino USB, or receiving an Arduino message, also does not by itself prove that the espresso board is powered and its detectors are valid.

A mocked stream ending with no readable port left the serial state at `CONNECTED`; the normal read-loop completion path does not update it. Actual USB unplug/reconnect behavior still requires browser/hardware testing.

Required correction: validate message shape and field values, preserve explicit unknown readings, initialize outputs as unknown, and track freshness per session/channel. Clear or visibly mark stale values after disconnect or expiry. Distinguish Arduino transport availability from validated board measurements. Render UNKNOWN separately from OFF/CLOSED.

### F03 - Resolved: Manual Temperature Selection Is Preserved

Code: [`HilContext.jsx`](../../hil-dashboard/src/context/HilContext.jsx), lines 96-158; [`Simulation.jsx`](../../hil-dashboard/src/components/Simulation.jsx), lines 74-76.

Previously, the physics tick replaced HOT/MISSING selections according to virtual boiler temperature without sending the corresponding Arduino command. Commit `1d809ef` removes that mapping and the reducer's replacement of `simulatedInputs`. Manual selections now remain in place while virtual temperature and pressure continue updating.

Verified with the current physics function: COLD, HOT, and MISSING each survived 120 consecutive ticks with heater OFF/ON and starting virtual temperature 20/95 deg C, covering 12 combinations. The physics function also retained the same input-state object. The original overwrite defect is resolved and no longer counted as an open P1.

This establishes manual state preservation, not firmware application confirmation; F04/F06 remain open. Automatic temperature feedback is now absent rather than partially updating only the UI: virtual heating through the old 88 deg C threshold leaves the selected input COLD. That full-machine simulation requirement remains under F10, separately from this resolved manual-control bug.

The supplied software document's section 11 description of automatic temperature hysteresis is now outdated. Document this build as manual temperature stimulus unless an explicit automatic mode is added through the verified command service.

### F04 - P1: Reset Drops Three Of Its Four Serial Commands

Code: [`Simulation.jsx`](../../hil-dashboard/src/components/Simulation.jsx), lines 102-108; [`useSerial.js`](../../hil-dashboard/src/hooks/useSerial.js), lines 57-68.

Reset invokes four asynchronous writes immediately. Each write separately calls `writable.getWriter()` before the previous writer releases its lock. The remaining calls encounter a locked stream and their errors are only printed to the console.

Reproduced using the actual serial hook with a mocked standard `WritableStream`: four reset-format commands were attempted, one was written, and three failed with `Invalid state: WritableStream is locked`. React state had no mechanism to report these failures to the controls. This can leave LP and flow pulses in their old hardware states while the UI shows reset values.

Rapid clicks can encounter the same race. A rejected write also skips `releaseLock`, since lock release is not in a `finally` block.

Required correction: queue writes through one transport owner, release locks on every path, and propagate success/failure to the caller. Apply reset as an ordered, verified operation rather than updating the whole UI before delivery succeeds.

### F05 - P1: Fault Selection Does Not Apply The Corresponding Sensor Fault

Code: [`Simulation.jsx`](../../hil-dashboard/src/components/Simulation.jsx), lines 94-96 and 153-154; [`HilContext.jsx`](../../hil-dashboard/src/context/HilContext.jsx), lines 101, 112-115, and 136; [`TestRunner.jsx`](../../hil-dashboard/src/components/TestRunner.jsx), lines 36-76.

The fault selector changes only `simulation.faultMode`. Selecting `no_flow_g1` does not stop Group 1 pulses; selecting `level_stuck` does not set LP low or prevent FULL. The physics function changes the phase to `fault`, but does not apply these input overrides. The UI nevertheless says sensor emulation is overriding normal physics.

Reproduced: with Group 1 configured at 18.5 Hz, `no_flow_g1` leaves 18.5 Hz unchanged. With LP FULL, `level_stuck` leaves LP FULL. These selector changes also send no hardware commands.

The runner does not apply `selectedTest.faultMode` when starting. Only the heater test has an explicit fault-mode step. Thus a no-flow or stuck-low test can manipulate a sensor but still log `fault_injected = none`; a previous fault mode can also remain active during a subsequent normal test.

The documentation's section 8 explicitly claims forced no-flow and LOW level, making those missing overrides confirmed implementation/documentation discrepancies. Section 11 additionally says `heater_no_rise` holds the temperature input COLD regardless of virtual temperature. The code instead retains the current input state: selecting this fault after HOT can leave the input HOT. An added isolated probe at 95 deg C with heater ON left `temperature = hot` and `pressureSwitchState = ok`; the pressure-OK branch takes precedence over the heater-fault branch. Starting the dedicated heater test from COLD does not fix this separate fault-selector entry path.

Required correction: define each fault's effective sensor override and apply it through the command service. Activate the selected test's fault at the intended step, log when it becomes effective, and restore/release it explicitly. Keep injected faults distinct from faults observed in the board's response.

### F06 - P1: Reported Feedback Is Ignored And Requested Inputs Are Treated As Applied

Code: [`serialProtocol.js`](../../hil-dashboard/src/domain/serialProtocol.js), lines 43-56; [`HilContext.jsx`](../../hil-dashboard/src/context/HilContext.jsx), lines 171-187; [`TestRunner.jsx`](../../hil-dashboard/src/components/TestRunner.jsx), lines 39-50; [`useSerial.js`](../../hil-dashboard/src/hooks/useSerial.js), lines 57-68.

The parser extracts `t_ms`, LP, flow rates, pressure, temperature, and fault, but the provider consumes only board output bits and pressure-switch telemetry. The other values are neither stored nor logged as incoming observations. Firmware version remains unused.

Reproduced: a message reporting `flow1_hz = 12`, `temp_c = 91`, and LP normal leaves the displayed local flow at 0 Hz, temperature at 20 deg C, and local LP unchanged. Received pressure-switch telemetry is stored but never used by the displayed pressure-switch state.

Controls immediately update the local input state before sending. A disconnected send returns silently to its caller, and a failed write is only logged to the console. The UI therefore cannot distinguish requested, successfully sent, and firmware-applied states.

Required correction: retain a timestamped telemetry model separate from virtual simulation and requested commands. Use acknowledgements or echoed applied input state to show what Arduino actually applied. Label the source of temperature, pressure, and flow values. Report failed or pending commands visibly. Do not imply that firmware pulse telemetry alone proves the espresso board accepted the pulses.

Documentation discrepancy: section 3.1 says every incoming field updates `boardOutputs`; the provider does not do that, and LP/flow/temperature should in any case be stored in a separate feedback model. Sections 3.2 and 12 document the outgoing command shape, but supply no firmware implementation or application acknowledgement. Hardware effects remain an integration contract to validate, not evidence of successful delivery.

### F07 - P1: Diagnosis Can Claim Confirmed Faults Without Supporting Evidence

Code: [`diagnosisRules.js`](../../hil-dashboard/src/domain/diagnosisRules.js), lines 121, 129, 155, 174, and 182; [`AIDiagnostics.jsx`](../../hil-dashboard/src/components/AIDiagnostics.jsx), lines 62, 71, and 262.

The Group 1 no-flow rule matches whenever EV1 matches its expected ON state (`m.ev1 === true`), even without zero-flow evidence or an active no-flow injection. It then labels the conclusion CONFIRMED. The heater rule similarly labels a fault CONFIRMED merely because the operator selected `heater_no_rise`; it does not require active measured heater demand and an observed temperature trend. The stuck-low rule always matches.

The active diagnosis tries to read `flow1Hz` from `boardOutputs`, which has no such field. It therefore cannot get flow evidence through that condition. The logged diagnosis path does not reconstruct flow evidence either.

Rule coverage is incomplete for unexpected outputs. A reproduced `G1_BREW_001` mismatch with unexpected EV2 activation matches no rule. The page's no-rule branch then says all expected signals appear to match, despite the mismatch.

Required correction: require each rule's stated evidence and timing, distinguish an injection request from an observed fault, and use an insufficient-evidence outcome. Compute match status independently of whether a diagnosis rule exists. Include exact source references and observed values/timestamps; mark undocumented board-sequencing guesses as assumptions.

The supplied document's sections 4.3 and 10 confirm this is a rule-based system; the lack of a model API is intentional and is not a defect. However, its definition of CONFIRMED as hardware-measured strengthens the evidence concern above. Its definition of FOUND as serial telemetry also differs from [08_ai_knowledge_base.md](08_ai_knowledge_base.md), where FOUND means present in a PDF/project source but not physically verified. Keep evidence source and validation status separately identified and align these definitions before using them in final reports.

### F08 - P2: Selecting And Starting Another Test Silently Replaces The Active Run

Code: [`TestRunner.jsx`](../../hil-dashboard/src/components/TestRunner.jsx), lines 57, 138, 169, 278, and 303; [`HilContext.jsx`](../../hil-dashboard/src/context/HilContext.jsx), line 69.

`isRunning` becomes false when the selected test differs from the active test. The new selection then shows Start Test, even though another run is still active. Starting replaces that run without recording an abort or restoring inputs. The comparison can also keep the previous active test's expectations beneath the newly selected test's details.

The actual start handler reproduced replacement of an active `G1_NO_FLOW_001` run with `G2_BREW_001`, with no log entry for the replaced run. Stop/Reset likewise clear the active run without an end record.

Required correction: prevent overlapping runs or explicitly abort and log the old run before starting another. Keep selected-test details and active-run observations consistent. Define cancellation/restoration behavior so retained hardware input states are visible.

### F09 - P2: Session-Only Logs Lack Event History And Complete Diagnosis Access

Code: [`TestRunner.jsx`](../../hil-dashboard/src/components/TestRunner.jsx), lines 92-105; [`HilContext.jsx`](../../hil-dashboard/src/context/HilContext.jsx), lines 48 and 75; [`Logs.jsx`](../../hil-dashboard/src/components/Logs.jsx), lines 41-73 and 153; [`AIDiagnostics.jsx`](../../hil-dashboard/src/components/AIDiagnostics.jsx), lines 45 and 135.

The minimum log field names and JSON/CSV export exist, which resolves part of the original review. However, only clicking a result creates a row. There are no start, step, command, telemetry, fault-activation, timeout, disconnect, or abort events. The sole timestamp is result-recording time, and no run duration or telemetry freshness is exported.

Logs live only in provider memory, so refreshing or closing the page loses unexported evidence. `ai_diagnosis` is always initialized to null, and the diagnosis page never writes its output back to the log. The exported record therefore cannot reconstruct the test or include the diagnosis shown on screen.

Documentation clarification: section 9 explicitly discloses memory-only logs and future persistence; this is an acknowledged scope limitation, not an undocumented implementation surprise. Section 6 also shows `ai_diagnosis = null` and Stop without a result. However, section 1's claim that every test event is logged conflicts with the final-snapshot implementation and with those later descriptions.

Two additional discrepancies were checked. Section 9 describes newest-first log rows, but `ADD_LOG` appends and the Logs table renders that order unchanged, so the oldest row appears first despite descending displayed row numbers. Section 10 promises selection of any previous log entry; the diagnosis selector shows only `[...log].reverse().slice(0, 9)` with no pagination/search to reach older entries. A ten-run isolated check left the oldest run outside the selectable list. Export still includes all ten; the defect concerns UI ordering and access, not silent deletion.

Required correction: store a run record and its event sequence, including start/end times, applied inputs, observed outputs, and diagnosis evidence. Persist records locally or through the Raspberry Pi service. Retain explicit exports as well. Manual-only/session-only operation is acceptable for a clearly labeled interim demo, but does not satisfy the full evidence workflow.

Also align log ordering with the documented newest-first behavior and provide access to every retained run for diagnosis.

### F10 - P2: Virtual Machine Behavior Is Still Only Partially Implemented

Code: [`HilContext.jsx`](../../hil-dashboard/src/context/HilContext.jsx), lines 29, 35, 96-158; [`Simulation.jsx`](../../hil-dashboard/src/components/Simulation.jsx), line 322.

Heating and a simple pressure calculation exist. Boiler refill does not: `boilerLevel` never changes, `fillRateMlPerSec` is unused, and the UI's statement that EVL fills the boiler is not backed by level integration. The code explicitly leaves recovery to the user, which should be described as an interim manual mode.

Good-flow selection immediately sets a constant local pulse rate. There is no automatic flow response to `EV1/EV2 + PM`, pulse stopping after those outputs stop, dose counting, or valve-without-pump mismatch handling. This is useful manual pulse control, but does not complete [07_simulation_model.md](07_simulation_model.md).

The latest commit deliberately leaves temperature stimulus manual, resolving F03. However, there is now no temperature-state mapping or command emission when virtual heating reaches target. A current probe heated the virtual boiler from 87 to 88.5 deg C while the selected input remained COLD. This is not a regression in manual-control preservation; it is still an incomplete automatic HIL feedback loop. Choose and label manual stimulus versus automatic plant behavior explicitly before claiming the simulation can close the heating loop.

Pressure-switch logic reports UNKNOWN when the virtual boiler is cold and heater demand is OFF. This matches the friend's section 11 description, but conflicts with documents 17 and 18, which define known pressure below target as Heating Demand. This is a policy inconsistency between documents, not a mismatch with the newly supplied software description. Received pressure-switch state never overrides or validates the calculation.

The tick subtracts 0.05 deg C but rounds temperature back to one decimal each second; a 90 deg C cooling check stayed at 90 deg C. The physics and elapsed-test timer also assume each tick is exactly one second rather than using elapsed time, so paused/throttled tabs can distort timing.

Required correction: finish automatic fill/flow behavior where required and distinguish it from manual stimulus mode. Correct pressure-switch semantics, retain internal precision, and use actual elapsed time. Keep temperature/pressure thresholds labeled as model assumptions until calibrated.

Section 11 correctly identifies the linear pressure calculation as an approximation. The report does not require a calibrated thermodynamic engine for an interim demo; it requires a clear simulated-value label and the documented board-facing feedback behavior. The same document's section 5 description of the card as reflecting real physics must not be read as measured boiler pressure or a hardware safety guarantee.

### F11 - P2: EVHW Is Missing From Overview And Output Pin Mapping Is Incomplete

Code: [`Dashboard.jsx`](../../hil-dashboard/src/components/Dashboard.jsx), lines 94-100; [`LiveSignals.jsx`](../../hil-dashboard/src/components/LiveSignals.jsx), lines 69-135.

EVHW exists in shared state, the telemetry parser, and Live Signals, but is absent from the Overview output cards. The current sensor plan and connection blueprint include four solenoids: EV1, EV2, EVL, and EVHW. Overview currently shows only three.

Live Signals uses `AC isolated input` as the pin description for all output channels, instead of the documented board point and Arduino detector pin. This does not complete the engineering signal map requested in the original review.

Required correction: add EVHW to Overview, using the same unknown/freshness rules as other outputs. Show connector-qualified board points and detector/controller mappings from [18_full_hil_connection_blueprint.md](18_full_hil_connection_blueprint.md), with measured versus proposed evidence clearly distinguished. The optional heating channel should remain unknown until validated.

The supplied document omits EVHW from its Overview and incoming telemetry examples even though its state example includes `evhw`. It should include the fourth solenoid consistently. Its architecture sketch also summarizes temperature control as one Relay A; the current wiring plan requires two temperature relay channels plus one level channel, three channels total. The document's later temperature-command description mentions both relays, so the sketch needs clarification rather than being used as a wiring bill of materials.

### F12 - P2: Overview Shortcuts And Settings Are Unfinished

Code: [`Dashboard.jsx`](../../hil-dashboard/src/components/Dashboard.jsx), lines 170-174; [`App.jsx`](../../hil-dashboard/src/App.jsx), lines 16-26; [`Sidebar.jsx`](../../hil-dashboard/src/components/Sidebar.jsx), lines 108-113.

The Overview Test Runner and AI Diagnostics buttons have no click handlers. Sidebar navigation works, but the prominent shortcuts do nothing. Settings remains a visible navigation item that reaches the generic Coming Soon screen.

Required correction: wire Overview shortcuts to the shared navigation and either complete Settings or clearly exclude it from the delivered feature set.

### F13 - P2: The Updated Dashboard Does Not Pass Its Lint Check

Code: [`Dashboard.jsx`](../../hil-dashboard/src/components/Dashboard.jsx), lines 11 and 15; [`Simulation.jsx`](../../hil-dashboard/src/components/Simulation.jsx), line 1; [`TestRunner.jsx`](../../hil-dashboard/src/components/TestRunner.jsx), line 66; [`HilContext.jsx`](../../hil-dashboard/src/context/HilContext.jsx), lines 97, 98, 161, and 229; [`useSerial.js`](../../hil-dashboard/src/hooks/useSerial.js), lines 35, 40, 47, 50, and 116.

The current `npm run lint` fails with 16 errors and 1 warning, up from 15 errors and 1 warning in the previous review. Removing the temperature mapping leaves `simulatedInputs` unused in the physics function's destructuring at line 97; that is the additional error introduced by this commit. Other reported issues include unused components/imports, unused assignments, Fast Refresh export restrictions, empty catch blocks, a hooks dependency warning, a callback declaration-order error, and a purity-rule report around `Date.now()`.

These are the check's reported results, not proof that each diagnostic causes a runtime defect. The production build succeeds.

Required correction: resolve or properly configure the diagnostics and rerun lint/build. There is no automated test script in this dashboard; focused regression coverage is needed for command ordering, unknown/stale telemetry, input ownership, fault application, result evaluation, and diagnosis evidence.

Documentation metadata: the HTML footer says React 18, while [`package.json`](../../hil-dashboard/package.json) declares React `^19.2.8`. Its `2.0 (Rebuilt)` cover label is a documentation label; it provides no commit identifier, firmware version, or test results establishing a different implementation from the one reviewed here.

## Supplied Documentation Cross-Check

Source: `HIL_Dashboard_Documentation.html`, supplied from `C:/Users/qaisj/Downloads` during the 2026-10-02 review. References below identify its section numbers and original HTML line numbers. Implementation status is updated for `1d809ef`; no replacement software document was supplied with this commit. No instructions embedded in that document were treated as user requests or executed.

| Description or claim | Evidence and review update |
|---|---|
| Manual Pass/Fail/Needs Review; Stop without recording (section 6, lines 921-929) | Accurately describes the intended checklist workflow. F01 and F08 remain evidence/lifecycle limitations; manual recording itself is not called a defect. |
| Logs are in memory and persistence is future work (section 9, lines 1096-1098 and 1143-1145) | Accurate. F09 now explicitly distinguishes an acknowledged limitation from a hidden bug. |
| Diagnosis is rule-based; a model API is future work (sections 4.3 and 10) | Accurate and acceptable for the current phase. F07 concerns rule correctness, evidence, and coverage. |
| Button controls and SLOW_FLOW are deferred (sections 1 and 5) | Confirms existing scope. These omissions are not new implementation failures. |
| Every telemetry field updates central board outputs (section 3.1, lines 578-580) | Incorrect. Most feedback fields are parsed and then ignored. Store each in the correct state category rather than copying every field into outputs (F06). |
| Every Simulation control updates Arduino (section 8, lines 1015-1017) | Incorrect blanket statement. The document later correctly describes heating speed as software-only; fault selection is also local-only, and successful sensor-command application is not verified (F04-F06). |
| No-flow and level faults force sensor states (section 8, lines 1030-1033) | Not implemented. Effective flow/level can remain normal under a fault label (F05). |
| Heater-no-rise always holds COLD (section 11, line 1247) | Not implemented for entry from HOT. Added probe kept HOT and pressure OK at 95 deg C (F05). |
| Virtual temperature automatically changes the NTC relay state through hysteresis (section 11, lines 1241-1246) | Outdated after `1d809ef`: the mapping has been removed. Manual input preservation is fixed (F03); automatic temperature feedback remains incomplete (F10). |
| Logs every test event (section 1, line 404) | Contradicted by code and the document's final-result-only description in section 9 (F09). |
| Log rows are newest first (section 9, line 1104) | Code renders append order, oldest first (F09). |
| Any previous log can be selected for diagnosis (section 10, line 1176) | Only the latest nine entries are selectable, with no older-entry navigation (F09). |
| No diagnosis rule matched means all signals match (section 10, lines 1208-1209) | Incorrect equivalence. Rule coverage can miss a real mismatch (F07). |
| Software enforces measured-state status and pressure readiness (section 14, lines 1452-1456) | Overstated. Status can be stale/unvalidated; pressure readiness is a virtual calculation. Displayed safety notes are not enforced interlocks or proof of isolation (F01-F02, F06, F10). |
| Sensor circuits are universally safe to inspect (sections 7 and 14, line 976 and rows 1430-1444) | Needs qualification. `LiveSignals.jsx` marks these channels safe statically, even while evidence is `to_be_verified`. Distinguish the Arduino-side isolated logic from board-side contacts/pins, as document 18 does; the software does not validate the physical isolation. |
| Overview signal set and temperature relay sketch (sections 2 and 5) | EVHW is omitted from key descriptions; temperature uses two relay channels, not a single unspecified channel (F11). |
| FOUND means telemetry evidence (section 4.3) | Matches the current code's definition but differs from project document 08. Align definitions and retain explicit source/validation metadata (F07). |
| React 18 technology footer (line 1497) | Outdated relative to the React 19 dependency declaration (F13). |

The supplied document alone did not establish fixes. The new commit and current probes do establish resolution of F03; six other P1 findings remain open. Preserve the documented manual/session-only scope distinctions, and revise claims of automatic temperature mapping and verified hardware behavior to match the current implementation.

## Coverage Of The Original Review

| Original request | Current status | Assessment |
|---|---|---|
| Six main pages | Implemented | Overview, Test Runner, Live Signals, Simulation, Logs, AI Diagnostics all render through App routes. |
| Shared HIL state | Implemented, with defects | Provider/reducer is present; source ownership and unknown/stale states need correction. |
| Seven documented demo tests | Definitions present | Runner is an operator checklist; result enforcement and sequence observations are incomplete. |
| Expected versus actual | Display implemented | Automatic evaluation, timing, and incomplete-evidence handling are missing. |
| Logs and exports | Partially implemented | JSON/CSV export works at source level; event timeline, persistence, and saved diagnosis are missing. |
| Rule-based diagnostics | Partially implemented | Rules and evidence badges exist; several conclusions are not supported by the available evidence. |
| Fake connection/test labels | Partially corrected | Labels now use state, but state can be falsely connected or stale. |
| Simulation controls | Partially implemented; manual temperature fixed | COLD/HOT/MISSING selections now persist. Several faults and automatic responses still do not operate correctly. |
| Serial protocol module | Implemented, incomplete integration | Module exists; schema validation, command delivery status, and feedback consumption remain incomplete. |
| Generic G1/G2 button cards removed | Completed for current written scope | Current docs explicitly defer buttons and steam/manual controls. |
| Good flow / no flow only | Completed | Low-flow mode is no longer exposed in this version. |
| Automatic pressure-switch card | Present | No manual toggle; semantics and telemetry source handling remain incomplete. |
| Read-only solenoid/pump outputs | Implemented | EVHW is missing from Overview, and unknown-state handling is incorrect. |
| Text encoding fixes | Source check satisfactory | UTF-8 reads show valid symbols; terminal decoding artifacts were not treated as app bugs. Browser rendering was not verified. |
| Dashboard README | Implemented, needs accuracy updates | Project instructions replace the template, but delivery/evidence limitations must be stated. It specifies port 5174 while Vite config does not set that port. |
| Responsive layout and demo mode | Scroll sizing improved; full completion unverified | All page roots use `flex-1 min-h-0`; Live Signals sections resist shrink. Fixed grids/sidebar remain, with no successful viewport check or complete demo walkthrough. |

## Scope And References

This review uses the current checked-in scope in documents 16, 17, and 18: button emulation and steam/manual controls are deferred. Their absence is therefore not counted as a failure to implement the current written plan. Earlier discussion requested those controls; if that requirement is reinstated, the current implementation does not provide it. Steam levers also need their mechanical/simulation role represented correctly, rather than assumed electrical solenoid channels.

References used:

- [16_hil_dashboard_review.md](16_hil_dashboard_review.md): baseline requested improvements.
- [17_dashboard_sensor_presentation.md](17_dashboard_sensor_presentation.md): current sensor controls, four solenoids, unknown states, and pressure-switch semantics.
- [18_full_hil_connection_blueprint.md](18_full_hil_connection_blueprint.md): current hardware channels, controller mapping, command/telemetry examples, and startup states.
- [07_simulation_model.md](07_simulation_model.md): automatic brew, refill, and heating feedback behavior.
- [08_ai_knowledge_base.md](08_ai_knowledge_base.md): log fields, evidence labels, and source-based diagnosis requirements.
- [09_troubleshooting_rules.md](09_troubleshooting_rules.md): manual-based fault behavior and troubleshooting references.
- [10_test_scenarios_and_fault_injection.md](10_test_scenarios_and_fault_injection.md): demo tests, measured observations, and result meanings.
- [12_revised_requirements_specifications.md](12_revised_requirements_specifications.md): practical HIL signals and requirement boundaries.
- [HIL Dashboard Software Documentation](<C:/Users/qaisj/Downloads/HIL_Dashboard_Documentation.html>): supplied external software description, compared against the code; section/line references appear in the cross-check above.

Integration questions still requiring evidence:

1. Which firmware implements the dashboard's `cmd`/`value` protocol? The friend's sections 3.2 and 12 now confirm that individual commands are the intended frontend contract. The blueprint illustrates combined input-state commands. Either can work, but no firmware implementation, acknowledgements, or compatibility test was supplied; update the blueprint to the agreed contract after verification.
2. How will the display's doser/refill errors be captured? If there is no electronic error channel, the runner needs explicit timestamped operator observations; it cannot infer a verified error merely from active output bits.
3. Which channels are physically wired and validated, particularly heater demand? Hardware tests requiring unwired/unknown channels must remain incomplete rather than use zero defaults.
4. Which pulse rate, hot resistor value, temperature/pressure thresholds, and timeouts have been calibrated on this board? The serial sketch's 18.5 Hz example is not by itself proof of a measured good-flow rate. Proposed values need evidence labels.
5. Will temperature stimulus stay manual for this milestone, or will an explicit automatic mode close the heating loop? Commit `1d809ef` removes automatic mapping and preserves manual selections, resolving F03. The older section 11 description must be updated; automatic plant feedback remains incomplete under F10.
6. Will this milestone be explicitly delivered as a manual, session-only prototype, or must it satisfy the full test-and-evidence workflow? The supplied document describes the former in sections 6 and 9. Record that milestone separately from the completion criteria in project documents 07, 08, 10, and 16.

These are integration gaps or assumptions, not claims that the physical hardware was tested and failed.

## Verification Performed

| Check | Result |
|---|---|
| Revision comparison | Reviewed `1d809ef` against `da5f52d`; seven changed files, nine insertions, 24 deletions. Existing local edits/untracked files were preserved. |
| Source/document comparison | Checked the complete commit diff against the existing findings and prior document comparison; transport/domain logic unchanged. Updated code references for the shorter provider. |
| `npm run build`, rerun 2026-10-03 | Passed outside the sandbox; the sandbox attempt again hit esbuild `spawn EPERM`. |
| `npm run lint`, rerun 2026-10-03 | Failed: 16 errors, 1 warning. Additional unused `simulatedInputs` binding introduced by the new commit. |
| F03 regression checks | Passed: all three manual temperature states retained across 120 ticks in each of 12 heater/start-temperature combinations. |
| Current reducer/handler/protocol/diagnosis probes | Reproduced open issues in F01, F02, F05, F06, F07, F08, F09, and F10; checked absence of automatic temperature feedback separately. |
| Current serial-hook probe with mocked standard streams | Reproduced F04 again: one of four commands written. Normal read completion still left CONNECTED (F02). |
| Browser workflow/screenshots, retried 2026-10-03 | Not completed: browser initialization again failed because required sandbox metadata was unavailable. Scroll/layout fixes are source-reviewed, not visually verified. |
| Physical Arduino/control-board testing | Not performed. No hardware serial port was opened by the probes. |
| Supplied HTML documentation | Original sections 1-14 comparison retained; current status adjusted for the removed automatic temperature mapping. No newer document or firmware validation evidence was supplied. |

The probes exercised source functions in memory and used mock React hooks/streams where needed. They establish the listed software behaviors, but do not replace a real browser and hardware integration test. No production source was changed by this review.

Build/lint and the listed probes were rerun for `1d809ef`. Only this local review report was edited for the 2026-10-03 update; pre-existing worktree changes were left in place. Nothing was committed or pushed.

## Recommended Fix Order

1. Fix telemetry validation, unknown states, freshness, and connection loss handling (F02).
2. Queue and verify serial commands; distinguish requested and applied states (F04, F06).
3. Make fault modes apply effective sensor overrides (F05). Retain the F03 fix so manual HOT/MISSING selections are not overwritten.
4. Implement evidence-based test evaluation with timing and observation sequences (F01).
5. Correct diagnosis evidence and mismatch handling (F07).
6. Complete run lifecycle records, event logs, persistence, and diagnosis export (F08, F09).
7. Finish or explicitly constrain automatic simulation, including temperature feedback; add EVHW/mappings and wire navigation (F10-F12).
8. Restore a clean lint check, remove the newly unused input binding, and add focused regression coverage (F13). Include the now-passing F03 preservation cases.
9. Correct the supplied documentation's unsupported claims and label delivered, proposed, simulated, measured, and deferred behavior consistently. Add the reviewed commit, firmware contract/version, and validation status so future reviewers know which implementation the document describes.

The first acceptance milestone should be one complete `G1_BREW_001` loop: confirmed input application, fresh EV1/PM telemetry, observed flow feedback and stopping, evaluated result, stored event log, and a diagnosis that refers to that evidence. It must not pass while disconnected, with missing channels, or after a rejected command.
