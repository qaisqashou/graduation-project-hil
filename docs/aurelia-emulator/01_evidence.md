# Aurelia Emulator Evidence — Slice 1: Group 1 Button 1

> **November emulator study.** The setup and assumptions below belong to that run. For the working real board, see the [December bench status](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) and [Group 1 flow result](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result).

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**
> Board under test: Nuova Simonelli Aurelia Plus `04900714 / 8NS00714`
> Compiled 2026-11-27 from the `Software` branch at `2f03029` (clean). Development evidence only: reserved validation captures are listed by ID and not described.

## Evidence at the November cutoff

The operator subsequently reported that the PM indication stays ON at both the AC detector LED and the dashboard. This 19 December observation is outside the original study. It supplies no new timing data for the emulator.

**What the real board did after a Group 1 start.** In three separate observations, the board energised the Group 1 valve output and the pump output when Group 1 was started. AC output pin 1 (EV1) read about 234–236 VAC and pin 5 (PM) about 233–236 VAC, each relative to machine Neutral, on a multimeter (E02, E04, E05). Whenever no flowmeter pulses were accepted, the display showed `DOSER ERR. G.1` / `DOSER ERR. GR.1` (E04, E05, E18). One of those observations was a user report of a press through the HIL relay path on 2026-11-23 (E18).

**What happened at the end.** E26 reports valve closure and water flow stopping near 120 s. E27 supplies the display sequence: `DOSER ERR. GR.1` followed around 120 s by `ERR.DELIV. GR.1`, with `MACHINE READY` alongside both. This agrees with the sequence in E19. The operator later clarified that the valve indication switched off while the pump indication (PM) stayed ON on the bench with no physical pump (E27). The source of the pump indication, exact timing and any Stop command remain open.

**The November evidence set contained no complete G1 B1 runs.** The run manifest below is empty, and a capture plan is attached.

## 1. Scope and source inventory

**Scenario slice:** Group 1 button 1 (G1 B1), traced from dashboard press → HIL Mega → Aurelia BTN20 ribbon → board outputs EV1/PM → emulated flowmeter DOS1 → dose completion or doser error. It also covers the dashboard Stop (G1 button 5, `btn_index 4`), a second press, LP/refill interaction, the temperature precondition and power-on, as each affects this slice.

**Classification labels used throughout:** *board measurement* (taken on the Aurelia side, instrument stated), *HIL command/telemetry* (what the Mega or dashboard commanded or reported), *dashboard simulation* (rules or model in the host app), *user report* (typed by the user in a session), *manufacturer/design intent* (manuals, design docs, source comments), *inference* (derived here; must be tested).

| Source | Location used | What it contributes |
|---|---|---|
| [Doc 10 — test scenarios and results](../aurelia-hil/10_test_scenarios_and_fault_injection.md) | L65–310, dated 2026-08-26/27 | Partial-setup bench measurements (multimeter, original harness, no HIL) |
| [Doc 14 — machine operation scenarios](../aurelia-hil/14_machine_operation_scenarios.md) | L135–277, L279–373 | Complete-machine baseline, G1 running readings (undated) |
| [Doc 15 — Arduino connection](../aurelia-hil/15_arduino_connection.md) | L224–250, L408–434, L678–712, L837–867 | LP behaviour, flowmeter pins, verified BTN20 pairs |
| [Doc 11 — checklists](../aurelia-hil/11_data_collection_checklists.md) | L24–40 | Same readings summarised as “done” rows |
| [Doc 20 — current wiring map](../aurelia-hil/20_current_wiring_map.md) | whole file | Selected design (authority for connections) |
| [CIRCUIT_CONNECTIONS.md](../aurelia-hil/CIRCUIT_CONNECTIONS.md) | §3 L37–113, §9 L571–592, §11 L613–638 | Drawn routes vs user corrections |
| [hil_firmware.ino](../../hil_firmware/hil_firmware.ino), [FlowPulse.h](../../hil_firmware/FlowPulse.h) | cited per line | HIL Mega behaviour (source, not proof of flashed image) |
| [HilContext.jsx](../../hil-dashboard/src/context/HilContext.jsx), [brewControl.js](../../hil-dashboard/src/domain/brewControl.js), [serialProtocol.js](../../hil-dashboard/src/domain/serialProtocol.js), [useSerial.js](../../hil-dashboard/src/hooks/useSerial.js), [InteractiveMachine.jsx](../../hil-dashboard/src/components/InteractiveMachine.jsx) | cited per line | Dashboard command path and dose rules |
| [Aurelia User Manual transcript](../references/transcripts/Aurelia%20User%20Manual.md) | L643, L746–772, L907, L1314–1321 | Manufacturer intent: doser/delivery/level errors, dose programming |
| Git history | commits `1199a28` … `2f03029` on `Software`; `9f49905` on `ai-hardware-integration` | Dates of records; keepalive split between branches |
| Operator reports | 20, 23, 24 and 26 November 2026 | PC817 checks and the Group 1 Button 1 bench attempt on 23 November |
| Serial Monitor captures | Local files identified by capture ID in §2.2 | Four HIL telemetry captures from 23 November 2026 |
| Built dashboard `hil-dashboard/dist/assets/index-CNZskW3D.js` (gitignored, built 2026-11-25 00:21 local) | grep only | A deployed build that differs from the `Software` source |

**Searched without finding run data:** `%LOCALAPPDATA%\AureliaHIL` (the `hil-observe` run store on `ai-hardware-integration`) does not exist on this machine. No `.ndjson`, `.csv` or serial log exists in the repo except the synthetic fixture `hil-diagnostics/test/fixtures/g1-serial.ndjson`, which is a 2-line test fixture, not a run. The Phase 1 report states that no physical COM port was opened by that work (`ai-hardware-integration:AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md` L7).

## 2. Run manifest

### 2.1 G1 B1 scenario — complete runs: **none (empty manifest)**

No recording supplied here combines the initial state, timestamped G1 B1 press, display and EV1/PM signals through the end of delivery. E18, E26, E27 and the separate refill observation E28 are user accounts. Their relationship to individual runs is unknown. The complete-run manifest stays empty.

### 2.2 Non-scenario HIL captures (interface checks, not G1 B1 runs)

Inventory by metadata. These are Arduino Serial Monitor captures supplied by the operator on 2026-11-23. They exercise the PC817 `meter_test` with no button stimulus, and the board state is not recorded in the files. Two are reserved because they are the only captures that may show idle board outputs with the Aurelia powered.

| Capture ID | Pasted (UTC) | Size / lines | Status |
|---|---|---|---|
| `CAP-1123-A` | 2026-11-23 13:17 | 14.8 kB / 64 telemetry rows | **Development** (used in E17) |
| `CAP-1123-B` | 2026-11-23 13:18 | 45.1 kB / 198 lines | **Reserved for validation — do not read** |
| `CAP-1123-C` | 2026-11-23 13:19 | 81.7 kB / 359 lines | **Reserved for validation — do not read** |
| `CAP-1123-D` | 2026-11-23 15:13 | 30.3 kB / 133 telemetry rows | **Development** (used in E16; Aurelia off per user) |

Generation agents must not open `CAP-1123-B` or `CAP-1123-C`. Each file begins with non-UTF-8 bytes from the Serial Monitor; readable JSON follows.

### 2.3 Capture plan (required before any emulator behaviour can be validated)

**Record per run:** run ID (`<SCENARIO>-<YYYYMMDD>-<NN>`), mode `real_hil`, board ID and sticker revision, Mega sketch commit plus SHA-256 of `hil_firmware.ino` and `FlowPulse.h`, dashboard commit/build, PC817 channel-1 jumper state (or replacement part), initial display message, time since Aurelia power-on, LP relay state, temperature relay state, and stimulus time.

**Capture channels and resolution.** The current 500 ms telemetry cannot resolve 27 ms pulses or sub-second latencies, so capture with instruments:

| Channel | Probe points (reference) | Instrument / rate | Units |
|---|---|---|---|
| G1 B1 relay drive | Mega D30 (IN4), ref Arduino GND | Logic analyser ≥10 kS/s | logic, active LOW |
| G1 B5 relay drive | Mega D34 (IN8), ref Arduino GND | same | logic, active LOW |
| Button contact on board side | BTN20 pin 1 vs pin 5 (and pin 1 vs pin 7), isolated channel | Isolated scope/meter | V DC |
| EV1 / PM / EVL detector outputs | Mega D22 (SO5), D26 (SO3), D24 (SO2), ref Arduino GND | Logic analyser | logic, active LOW |
| EV1 / PM ground truth | Aurelia AC output pin 1 vs N, pin 5 vs N, with a rated dummy load per output | Rated isolated AC probe or second detector + lamp | VAC RMS / on-off edge |
| Flow drive | Mega D5 (PC817 IN1), ref Arduino GND | Logic analyser | logic |
| Flow at the board | Aurelia sensor pin 26 DOS1 vs pin 25 GND1, isolated channel (never Arduino GND) | Battery/isolated scope ≥10 kS/s | V DC |
| Display | Aurelia display, video with a sync marker driven from a spare Mega pin at stimulus | phone video 30 fps | message text, time |

**Scenarios to capture (≥13 runs each).** Before viewing any traces, reserve runs 04–13 of each scenario for validation, keeping 01–03 for development. The runs are G1B1-NORM (accepted pulses, no Stop sent), G1B1-NOFLOW, G1B1-STOP (button 5 at ~5 s), G1B5-IDLE, G1B1-REPRESS, G1B1-REFILL (press while EVL+PM refill), G1B1-COLD (150 kΩ selected), POWERON-LPFULL and POWERON-LPLOW. §9-B gives the discriminating observation for each.

## 3. Evidence table

Board revision for every row: `04900714 / 8NS00714` from a user screenshot. The board code was physically confirmed in photos on 2026-08-26 ([overview L331](../project/PROJECT_OVERVIEW.md)). The sticker/PCB revision is **not recorded** ([data table L132–137](../aurelia-hil/Aurelia_MCD_Project_Data_Table.md)). “Run” is `—` where no run exists. AC output pins are on the board's output connector (pins 1–12, PCB designator unrecorded). Sensor pins 13–27 are on the right-side sensor connector. BTN20 is the separate 20-pin button ribbon.

| ID | Source + location | Run | Initial state | Stimulus | Observed transition(s) | Timestamps + units | Capture resolution | Measurement point (connector/pin, reference) | Classification |
|---|---|---|---|---|---|---|---|---|---|
| E01 | Doc 14 L179–199; doc 11 L28–32 | — | Complete working machine, display `MACHINE READY`, nothing pressed | none | EV1 0.065, EV2 0.066, EVL 0.060, EVHW 0.040, PM 0.290 VAC → all outputs OFF at ready | Undated (in repo since `1199a28`, 2026-09-25); VAC | Single multimeter reading each | AC output pins 1, 2, 6, 7, 5 vs machine Neutral | board measurement |
| E02 | Doc 14 L222–230; doc 11 L28–29, L35 | — | Complete working machine, real flowmeter | Group 1 started (which key not recorded) | Display “counting 1, 2, 3”; EV1 236 VAC; PM 236.1 VAC; pin 27→26 “5–10 VDC changing/pulsing” | Undated; VAC, VDC | DC meter on pulse line = average only; no frequency or edge data | AC pin 1 and 5 vs N; sensor pin 27 vs pin 26 | board measurement |
| E03 | Doc 10 L99–131, L257–271 | — | Partial setup: original harness/display, **no loads**, no HIL; refill / REFILL ERROR / heating states | none | Inactive outputs read 155–166 VAC (EV1 166.0, 165.8, 164.3). PM reads 232.5–234.9 VAC in **every** state, incl. idle heating and after RESET | 2026-08-26/27; VAC | Single readings | AC pins 1–12 vs N | board measurement |
| E04 | Doc 10 L152–176 | — | Same partial setup, before REFILL ERROR (LP open, refill in progress: EVL 234.4 VAC in first 30 s, E07) | Group 1 pressed briefly on original keypad | EV1 234 VAC; PM 233.5 VAC; display `DOSER ERR. G.1` and `BOIL. PROBE V.C.` | 2026-08-26; no times | Single readings; display read by eye | AC pin 1, pin 5 vs N | board measurement |
| E05 | Doc 10 L184–189; doc 14 L344–366 | — | Partial setup, heat sensor connected, LP 13 grounded to 14, display `Heating`, no flowmeter | Group 1 pressed (keypad) | EV1 233.7 VAC; PM 233.6 VAC; display `DOSER ERR. GR.1 HEATING` | 2026-08-26; no times | Single readings | AC pin 1, pin 5 vs N | board measurement |
| E06 | Doc 10 L231–238 | — | Same partial setup | idle, then G1 command | DOS1–GND1 11.43 VDC / 0.010 VAC idle and **unchanged** during G1 command; pin 27–25 = 12.11 VDC | 2026-08-26; VDC | Multimeter (cannot show pulses) | Sensor pin 26 vs 25; pin 27 vs 25 | board measurement |
| E07 | Doc 10 L99–102, L129–135; doc 15 L230–237 | — | Partial setup, LP open | power-on; RESET | EVL and PM 234.4 VAC during first 30 s of refill; `REFILL ERROR` at “01.32.17” (≈92 s) after startup; repeats after RESET | 2026-08-26; s | Timing as reported; method not recorded | AC pins 6, 5 vs N; display | board measurement |
| E08 | Doc 10 L241–309 | — | Heat sensor connected, LP 13 grounded to 14 | power-on | Display `Heating`; no REFILL ERROR after 2 min (repeated 2026-08-27); LP 13–14 0.007 VAC | 2026-08-26/27; min | By eye | Sensor pin 13 vs 14 | board measurement |
| E09 | Doc 15 L678–712; doc 14 L149–173 | — | Real machine | Hand short of BTN20 pin 1↔5, and pin 1↔7 | “Machine reacted as the selected button” for G1 B1 (1↔5) and G1 B5 (1↔7). The reaction itself is not described | Undated (since `1199a28`); qualitative | Qualitative | BTN20 pins 1, 5, 7 | board measurement (qualitative) |
| E10 | CIRCUIT_CONNECTIONS §11 L622–623 vs §9 L576–577 | — | Drawing review | — | User corrected COM8→BTN20 pin 1, NO8→pin 7. Drawn routes end at pin 2 (A42/A41) and pin 5 (A43/A32) | 2026-11-23 corrections | n/a | Relay 8 COM8/NO8 screws ↔ BTN20 | user report (conflict with drawing) |
| E11 | User report, 2026-11-23 03:31Z | — | Earlier bench (date not given) | PC817 pulsing DOS1 | Signal went “12 then 8 then 12” instead of reaching 0. Board then gave an error. User unsure whether the shared logic grounds were connected | No times; V | Meter, by eye | DOS1 (pin 26), reference not stated | user report |
| E12 | User report, 23 November 2026 13:24:24Z | — | Aurelia powered (implied by 11.4 V). PC817 CH1 jumper **installed** (removed only at 14:28Z, E14) | `{"cmd":"set_flow1","value":"meter_test"}` (2 s half-period, 12 s) | DOS1 high 11.4 V, low **8.9 V** | 2026-11-23; V DC | Meter, 2 s levels | Red sensor pin 26 DOS1, black pin 25 GND1 (as instructed 13:20Z) | user report |
| E13 | User report, 23 November 2026 13:28:06Z | — | Aurelia off, Mega on USB | meter_test | 4.9 V / 0.0 V | 2026-11-23; V DC | Meter | PC817 IN1 vs input G beside IN1 (Arduino side) | user report |
| E14 | User reports, 23 November 2026 13:52:51Z, 13:58:36Z, 14:01:25Z, 14:28:00Z, 14:30:55Z | — | All power off, sensor plug unplugged | continuity / Ω checks | OUT1→pin 26 wire 0 Ω; output G→pin 25 0 Ω; chip legs→screws `OL` (first try); resistor “302” across ends = 2.99 (kΩ range); **G IN↔G OUT 0 Ω with CH1 jumper, OL without**; chip emitter (pin 3)→G OUT 0 Ω with jumper removed. Collector→3 kΩ→OUT1 path was reported only in photos | 2026-11-23; Ω | Meter | PC817 module CH1 terminals and chip legs | user report (3 kΩ-to-collector path: inference from image-only replies) |
| E15 | User report, 23 November 2026 15:01:34Z | — | Aurelia unplugged, CH1 jumper off, isolated 5 V via 10.93 kΩ to OUT1, supply 0 V to G OUT | meter_test | OUT1 5.1 V → 1.2 V | 2026-11-23; V DC | Meter | PC817 OUT1 vs G OUT | user report |
| E16 | `CAP-1123-D` (parsed here) + user 15:13:42Z, 15:14:45Z | `CAP-1123-D` | Aurelia **off**, CH1 OUT1→26, G OUT→25 | three meter_test commands | All board bits 0. `flow1_mode` `meter_test` @ 0.25 Hz for t_ms 6500–18500, 29000–41000, 46500–58500 (12.0 s each). Meter at 26–25 stayed 0 V | MCU uptime ms, 500 ms frames, 133 frames 500–66500 | 500 ms sampling | Mega telemetry; meter pin 26 vs 25 | HIL command/telemetry + user report |
| E17 | `CAP-1123-A` (parsed here) | `CAP-1123-A` | Mega just reset (t_ms 9.5 s at start); LP commanded `low`, temp `cold`; Aurelia power not stated in file (powered by 13:24Z per E12 — inference) | none (idle) | **pm = 1 throughout** with ev1 = ev2 = evl = evhw = 0; flow1 `no_flow` | t_ms 9500–41000, 64 frames | 500 ms sampling | D26 (SO3←L3←AC pin 5) etc., ref Arduino GND | HIL command/telemetry |
| E18 | User report, 23 November 2026 15:21:54Z, 15:23:33Z, 15:24:57Z | — (no saved telemetry) | Aurelia, Mega, 16-relay and PC817 all powered; dashboard connected; CH1 jumper presumed off (inference) | “Tried the first group button 1” | “Water flow worked”, then `DOSER ERR. GR.1` on display; DOS1–GND1 “stayed 10.1 V” | 2026-11-23 ≈15:21Z; no event times; V DC | DC meter (averages); display by eye | Sensor pin 26 vs 25; display | user report |
| E19 | Manual §9, transcript L1319–1320 | — | — | — | DOSER ERROR if the doser sends no commands within the first 3 s of delivery onset. “If the delivery isn't manually halted, the maximum time limit (120 sec) will be blocked.” DELIVERY ERROR at the 120 s limit; the unit's display indicator and “continuous” key flash; reset with a key | s | — | — | manufacturer/design intent |
| E20 | Manual §9, transcript L1321 | — | — | — | LEVEL ERROR if level not re-established after 90 s; pump de-activated, heater and functions halted | s | — | — | manufacturer/design intent |
| E21 | Manual L643, L746–772, L907, L1086–1093 | — | — | — | Starting a brew activates the pump and opens the unit's solenoid valve. Doses are programmed per coffee key as `VOLUME C.C.`. The “continuous” key ends programming deliveries. “The continuous coffee equals one delivery” | — | — | — | manufacturer/design intent |
| E22 | `hil_firmware.ino` L210–259, L264–300; `FlowPulse.h` L12–60 | — | Source | — | `btn_press` g1/0 → D30 LOW 250 ms; g1/4 → D34 LOW 250 ms. Outputs sampled every loop; telemetry every 500 ms. Brew pulses 27 ms half-period start only when `pm && ev1`, stop if either drops, or 3 s after the last `set_flow1`/`flow_keepalive` | ms | Source | — | HIL command (source, not proof of flashed image) |
| E23 | `brewControl.js` L13–41, L47–84; `HilContext.jsx` L326–468 | — | Source | — | G1 B1 dose = 180000 ms; Stop = index 4; preconditions; 3 s valve-open and close windows; automatic Stop at flowMs | ms | Source | — | dashboard simulation |
| E24 | Session tool-call records 2026-11-23 12:59:39Z (`FlowPulse.h` created), 13:00:55Z and 13:04:56Z (dashboard keepalive sender); commit `9f49905` `HilContext.jsx` | — | — | — | Keepalive sender written the same day as FlowPulse, but committed only on `ai-hardware-integration`; `Software` source never sends `flow_keepalive` | UTC | — | — | HIL command (source history) |
| E25 | User report, 2026-11-26 16:20:05Z | — | — | — | Emulator to run on a second Arduino connected to the existing HIL Mega; **no model named** | — | — | — | user report (design intent) |
| E26 | User account of prior bench testing, reported 2026-11-28 | Unassigned (no synchronized recording supplied) | Prior Aurelia test; dashboard and flashed sketch versions unknown | G1 B1 pressed; doser fault still present | Valve reported as `EVL1` opened. `DOSER ERROR` appeared after a few seconds. The valve stayed open and closed around 120 s, water flow stopped, and an error remained on the display. | Approximate seconds; timing reference unconfirmed | Recollection; observation method unreported | Valve identity (EV1 vs EVL), whether flow was physical or displayed, and Stop command status unconfirmed | User report (development evidence) |
| E27 | User follow-up, 2026-11-28 | Unassigned (relationship to E26 unknown) | Water flow off, water hot, water level full, per operator | G1 B1 pressed | Valve called `EVL1` opened, PM indicated ON and simulated water flow started. Display showed `DOSER ERR. GR.1` with `MACHINE READY`, then `ERR.DELIV. GR.1` with `MACHINE READY` around 120 s. The operator later clarified that the valve indication switched off while PM still indicated ON (no physical pump connected). | Approximate seconds, timing origin unspecified | Operator observation, no synchronized log or video supplied with account | Valve channel and method of observing flow and pump unspecified. Duration of the remaining pump indication and any Stop command unknown. | User report (development evidence) |
| E28 | Operator account of cold startup, 2026-11-28 | Unassigned | Water cold, tank empty | Startup and refill | EVL and PM indicated ON during virtual refill. At full level EVL indicated OFF while PM still indicated ON. No physical pump was connected. | See E29 for the follow-up observation window | Operator observation | Pump channel LED identified in follow-up E29. Other valve states and corresponding telemetry unknown | User report (development evidence) |
| E29 | Operator follow-up, 2026-11-28 | Unassigned | HIL bench, no physical pump | Virtual refill reached full level | Operator identified the channel 3 (SO3) LED on the isolated AC detector and reported that the pump indication stayed ON after EVL went OFF at full level. At the end of an estimated 3–5 min of observation SO3 was still ON, and the Aurelia display showed `MACHINE READY` with no error visible. | Elapsed time estimated by operator. Start of timing and eventual SO3 off time unknown | Visual observation | PM detector channel 3. No simultaneous dashboard reading or board-output measurement supplied. | User report (development evidence) |
| E30 | Operator follow-up, 2026-11-28 | Unassigned | Bench without physical pump. Display showed `MACHINE READY` and refill valve EVL was OFF at the time of measurement. | Pump-channel voltage check | Operator reported 205 V AC between Aurelia AC output pin 5 (PM) and a point called “GND”. | AC volts mode, elapsed time unspecified | Operator-reported meter reading | Physical identity of “GND” unresolved. E01 used machine neutral as its reference. | User report (development evidence) |
| E31 | [Dashboard screenshot](01_evidence_E31.png) sent by the user, 2026-12-28 15:55 local. Test `G1_B5_STOP_001`, that afternoon's version | Unassigned (no saved telemetry) | Real board on the HIL bench. G1 button 3 dose running. | Button 5 pressed by the test, 1.6 s into the delivery | EV1 did not close after the press. It was next reported closed 92.8 s into the delivery. | s after EV1 opened | Telemetry every 500 ms | EV1 detector channel → Mega D22 → dashboard. **What closed EV1 at 92.8 s was not recorded.** The test text says the board ended it, which is the dashboard's inference. A second press is not excluded. | HIL command/telemetry |
| E32 | User statement, 2026-12-28 evening, about E31 | — | Real board, coffee dose running | Button 5 pressed, then pressed again | “if u press it first time it work second time it stop”: the first press keeps the water on, the second press stops it | None given | Recollection | Not stated | user report |
| E33 | [Dashboard screenshot](01_evidence_E33.png) sent by the user, 2026-12-28 16:36 local. Automatic tests for G1 buttons 1 to 5 and hot water | Unassigned (no saved telemetry) | Real board on the HIL bench. Each test starts from an idle group. | Buttons 1 to 4 pressed once each. Button 5 and ✱ each pressed, then pressed again. | Buttons 1 to 4: EV1 and PM on 0.3 to 0.5 s after the press. The doses ended by themselves after 4.5, 7.0, 9.0 and 11.0 s. Button 5: pressed again at 23.0 s, EV1 closed 0.5 s later. ✱: EVHW on 0.4 s after the press, pressed again at 9.8 s, EVHW closed 0.2 s later. | s, from the dashboard's result text | Telemetry every 500 ms | EV1, EVHW and PM detector channels → Mega D22, D25 and D26 → dashboard. The volumes and the hot-water time programmed on the board were not recorded. | HIL command/telemetry |

**December rows (E31 to E33).** Added on 28 December 2026 for the [current emulator sketch](08_group1_five_buttons.md). They are newer than the November cutoff above. The emulator uses these readings of them (inference):

- **Button 5 during a dose turns it into a pour that runs until the next press.** E31 shows the first press. E32 reports both.
- **The second press of ✱ very probably closed EVHW.** The board's own timer could also have ended in the same half second.
- **The hot-water time programmed on the board is probably longer than 9 s,** because EVHW was still on just before the second press.
- **Relay 8 does not press button 4.** That dose ends after 11.0 s, and the button 5 pour ran for 23 s. This speaks against the second route in dispute X2. Continuity check C1b is still open.
- **The four dose times of E33 set the emulator's doses** since sketch fw9 (user request, 28 December 2026). E33 is therefore development data for these times. It cannot also count as a comparison of the emulator with the board.

## 4. End-to-end HIL trace

### 4.1 G1 B1 (Interactive Machine → Aurelia)

1. **UI.** `InteractiveMachine.jsx` L143–145 `handleButtonPress(group, index)` → `pressGroupButton('g1', 0)` ([HilContext L326](../../hil-dashboard/src/context/HilContext.jsx)).
2. **Button lookup.** `getGroupButton('g1', 0)` returns `{label:'Single', mode:'timed', flowMs:180000}` ([brewControl L22–27](../../hil-dashboard/src/domain/brewControl.js)). No bench rationale for 180 s was found. The value was already in the working tree by 2026-11-20 10:38Z (session tool output) and was committed in `b52e479`.
3. **Preconditions.** `failedBrewChecks` ([HilContext L344–347](../../hil-dashboard/src/context/HilContext.jsx)) runs `getBrewChecks` ([brewControl L47–84](../../hil-dashboard/src/domain/brewControl.js)). The checks are: serial connected; telemetry ≤2000 ms old; `simulatedInputs.lp === 'full'`; `evl !== 1`; `simulatedInputs.temperature === 'hot'`; no G1 session and `ev1 !== 1`. If any check fails, **no command is sent**.
4. **Command.** `sendButtonPress` ([L301–305](../../hil-dashboard/src/context/HilContext.jsx)) writes `{"cmd":"btn_press","group":"g1","btn_index":0}\n` through the queued writer ([useSerial L56–80](../../hil-dashboard/src/hooks/useSerial.js)). The session is created as `waiting_valve` ([L349–360](../../hil-dashboard/src/context/HilContext.jsx)).
5. **Mega.** `readCommandLine` ([ino L98–118](../../hil_firmware/hil_firmware.ino)) → `btn_press` branch ([L210–246](../../hil_firmware/hil_firmware.ino)). `g1`/0 → `PIN_BTN_G1_1 = 30` ([L37](../../hil_firmware/hil_firmware.ino), [L217](../../hil_firmware/hil_firmware.ino)). `G1_BUTTON1_ONLY = false` ([L36](../../hil_firmware/hil_firmware.ino)). D30 is driven LOW (`RELAY_ON`, [L24](../../hil_firmware/hil_firmware.ino)) for `BUTTON_PRESS_MS = 250` ([L84](../../hil_firmware/hil_firmware.ino), release [L253–259](../../hil_firmware/hil_firmware.ino)). A repeat during those 250 ms is ignored ([L238–245](../../hil_firmware/hil_firmware.ino)).
6. **Interface.** D30 → relay IN4 → COM4 (BTN20 pin 1) closes to NO4 (BTN20 pin 5) ([map L18](../aurelia-hil/20_current_wiring_map.md)). That is the verified G1 B1 pair ([doc 15 L702](../aurelia-hil/15_arduino_connection.md)).
7. **Board outputs read back.** Each loop reads D22 (EV1 ← SO5 ← L5 ← AC pin 1) and D26 (PM ← SO3 ← L3 ← AC pin 5), active LOW ([ino L52, L56, L264–266](../../hil_firmware/hil_firmware.ino)). They are reported every 500 ms ([L121–122, L277–300](../../hil_firmware/hil_firmware.ino)).
8. **Dose controller (100 ms tick, [L370–468](../../hil-dashboard/src/context/HilContext.jsx)).**
   - `waiting_valve`: if `ev1 && pm` → `set_flow1 good` and phase `flowing`. If 3000 ms pass after the press without both, it logs FAIL ([L428–438](../../hil-dashboard/src/context/HilContext.jsx)).
   - `flowing`: if EV1 or PM drops, it sends `set_flow1 no_flow` and logs “Board stopped delivery after … s” as PASS, or as Needs Review if pulses were suppressed ([L439–445](../../hil-dashboard/src/context/HilContext.jsx)). If 180000 ms of flow elapse first, `endDelivery` sends `set_flow1 no_flow` **first**, then `btn_press g1/4` ([L446–450](../../hil-dashboard/src/context/HilContext.jsx), [L308–320](../../hil-dashboard/src/context/HilContext.jsx)).
   - `stopping`: it waits up to 3000 ms for EV1 = 0 ([L451–463](../../hil-dashboard/src/context/HilContext.jsx)).
9. **Flow pulses.** `set_flow1 good` → `FlowPulse::Brew` ([ino L198–204](../../hil_firmware/hil_firmware.ino)).
   - The channel arms but does not pulse until `pm && ev1` ([FlowPulse L32](../../hil_firmware/FlowPulse.h), [ino L271](../../hil_firmware/hil_firmware.ino)).
   - Once running, D5 toggles every 27 ms, about 18.52 Hz ([L40–48, L60](../../hil_firmware/FlowPulse.h)). D5 → PC817 IN1; OUT1/G → sensor pins 26/25.
   - It stops if `pm && ev1` drops, or **3000 ms after the last `set_flow1`/`flow_keepalive`** ([L27–31, L59](../../hil_firmware/FlowPulse.h)).
   - **On `Software`, the dashboard never sends `flow_keepalive`.** No occurrence exists in `hil-dashboard/src`, so brew pulses stop about 3 s after flow starts in a 180 s dose. The keepalive sender exists on `ai-hardware-integration` (`9f49905`) and in the built `dist` bundle of 2026-11-25 (E24).

**What the Aurelia received via this path.** The only board-side evidence is E18, a user report. A G1 delivery started (`DOSER ERR. GR.1` requires a delivery onset), and DOS1 read a steady 10.1 V on a DC meter. The report does not say whether the press came from relay IN4 or the original keypad. Nothing records relay contact closure on BTN20 pins 1–5, and no EV1/PM edge times were captured. **Arrival of the relay-path press is therefore plausible but not established.**

### 4.2 Dashboard Stop (G1 button 5, `btn_index 4`)

- **Manual Stop:** `pressGroupButton('g1', 4)` → `mode === 'stop'` → always accepted. `btn_press g1/4` is sent **first**, then `endDelivery` sends `set_flow1 no_flow` if a session exists ([L331–335](../../hil-dashboard/src/context/HilContext.jsx), [L308–320](../../hil-dashboard/src/context/HilContext.jsx)).
- **Automatic Stop at 180 s:** the order is reversed, with flow off first and then Stop ([L446–450](../../hil-dashboard/src/context/HilContext.jsx)).
- **Mega:** `g1`/4 → `PIN_BTN_G1_5 = 34` ([ino L41, L221](../../hil_firmware/hil_firmware.ino)) → D34 LOW 250 ms → IN8 → COM8 (BTN20 pin 1) to NO8 (BTN20 pin 7) per user correction ([map L22](../aurelia-hil/20_current_wiring_map.md)). The drawing routes this relay to BTN20 pins 2 and 5 instead (E10, §7).
- **Board-side evidence for Stop: none.** The “Stop” label is a dashboard label ([brewControl L18](../../hil-dashboard/src/domain/brewControl.js)). E09 only records that shorting BTN20 1↔7 made the machine react “as G1 button 5”. The manual's “continuous” key (E19, E21) may be that button, but this is inference (§9-A1). If button 5 is a continuous start/stop key, a “Stop” sent while the group is idle could **start** a continuous delivery (inference; G1B5-IDLE capture).

## 5. Stop press vs board-initiated stop

> **Newer evidence, 28 December 2026.** The table below is the November status. For rows (a) and (b1), see E31 to E33 in section 3.

| Question | Evidence | Status |
|---|---|---|
| (a) Dashboard Stop ends delivery? | Source path only (§4.2). No board-side observation of EV1/PM dropping after BTN20 1↔7 | **No evidence** |
| (b1) Board ends delivery at dose count | Manual: volumetric doses per key (E21). Complete machine showed “counting 1, 2, 3” during G1 (E02), but the end was not recorded | **No observation** |
| (b2) Delivery continues after doser error and ends near the time limit | E26 reports valve closure and flow stopping near 120 s. E27 reports the display changing from doser to delivery error around 120 s. E19 documents a 120 s limit unless halted manually. | Align display video with `ev1`, `evl`, PM and any Stop command in U4 to establish the shutdown sequence. |
| How the dashboard tells them apart | Board stop = EV1 or PM drops while `flowing` ([L439–445](../../hil-dashboard/src/context/HilContext.jsx)). Requested stop = `stopping` phase after Stop ([L451–463](../../hil-dashboard/src/context/HilContext.jsx)). Neither path has run on the bench per available records | dashboard simulation |
| Caveat | With PM possibly reading 1 at idle (E17), “board stopped” detection would rely on EV1 alone | inference |

## 6. Flowmeter (DOS1)

- **Board input, measured.** Pin 27 (+12) vs GND1 pin 25 = 12.11 VDC. DOS1 pin 26 vs pin 25 idles at 11.43 VDC, unchanged during a G1 command with no flowmeter (E06). The real flowmeter on the complete machine showed 5–10 VDC “changing” on pin 27→26. That is a DC-meter average, with no frequency, duty or low-level data (E02).
- **HIL generator, source.** 18.52 Hz square wave (27 ms half-period), PC817 CH1 LED HIGH = transistor on ([FlowPulse L60](../../hil_firmware/FlowPulse.h)). `flow1_hz` in telemetry is `500 / halfPeriod` whenever the generator runs ([L51](../../hil_firmware/FlowPulse.h)). It reports generator activity, not the DOS1 level.
- **What reached the board.**
  - The PC817 low reached only **8.9 V** (11.4 V high) at DOS1–GND1 (E12; earlier “≈8 V”, E11).
  - The module has a ~3 kΩ resistor in its output path (E14). It switches correctly into a 10.93 kΩ load, 5.1 → 1.2 V (E15).
  - *Inference:* an 11.4 V open-circuit level pulled to 8.9 V through ~3 kΩ implies a board-side source impedance of roughly 1 kΩ. The PC817 module therefore cannot pull DOS1 near 0 V. The 10.1 V steady reading in E18 matches the mean of 11.4/8.9 V (10.15 V) at 50 % duty. Pulses were probably generated but not accepted. A DC meter cannot confirm this.
- **Pulses needed / pulses per dose: unknown.** No pulses-per-cc figure, no factory dose volume for key 1, no input threshold and no minimum pulse width is recorded (§9-A2, A4).
- **No-flow timeout.** The manual gives 3 s from delivery onset (E19). It has not been measured on this board. Output behaviour after the error has not been measured either; the manual implies EV1/PM continue to 120 s.
- A commanded count (Mega side) does **not** establish pulses accepted by the board. The only board-side outcome on the HIL path is DOSER ERR (E18), i.e. not accepted.

## 7. Channel coverage (map vs corrections vs sketch)

| Channel | Doc 20 map | CIRCUIT_CONNECTIONS (drawing / correction) | Sketch | Disagreement |
|---|---|---|---|---|
| G1 B1 press | IN4 ← D30; COM4 BTN20 pin 1, NO4 BTN20 pin 5 (L18) | Rows L40, L74–75; no §9 flag | `PIN_BTN_G1_1 = 30` (L37) | None. Contact closure never measured |
| G1 B5 “Stop” | IN8 ← D34; COM8 BTN20 pin 1, NO8 BTN20 pin 7 (L22) | Corrected COM8→1, NO8→7 (§11 L622–623). **Drawn routes end at BTN20 pin 2 and pin 5** (§9 L576–577) | `PIN_BTN_G1_5 = 34` (L41) | **Drawing vs user correction.** As drawn, IN8 would close BTN20 2↔5, which is G1 button 4 (`#`). Needs de-energised continuity check |
| EV1 | AC pin 1 → L5; SO5 → D22; N5 → Neutral (L44, L58, L60) | Rows L65, L100, L105; **N5 route gap** (§9 L586) | `PIN_SENSE_EV1 = 22`, LOW = active (L52, L265) | N5 continuity open; detector active-LOW not verified on module (map L48) |
| PM | AC pin 5 → L3; SO3 → D26; N3 (L42, L56) | Rows L63, L98, L103; **N3 route gap** (§9 L584) | `PIN_SENSE_PM = 26` (L56, L264) | N3 continuity open. Idle PM reads 1 in E17. Unloaded pin 5 floats near mains (E03) vs 0.29 VAC on the complete machine (E01) |
| EVL | AC pin 6 → L2; SO2 → D24 (L41, L55) | Rows L62, L97, L102; **N2 route gap** (§9 L583) | `PIN_SENSE_EVL = 24` (L54) | N2 continuity open |
| DOS1 flow | D5 → PC817 IN1; input G → Arduino GND; OUT1 → sensor pin 26; output G → pin 25; pin 27 unused; output G must not join Arduino GND (L66–85) | Rows L51, L54, L57–58 | `PIN_OPTO_FLOW_G1 = 5`, HIGH = on (L28) | **Bench (E14):** the CH1 jumper joined G IN↔G OUT (0 Ω) until removed 2026-11-23 14:28Z, which breaks the stated isolation. A ~3 kΩ series output resistor is not in the map. Pulse acceptance has failed so far (E12, E18) |
| LP | IN3 ← D4; COM3 sensor pin 13, NO3 pin 14 (L17) | Rows L39, L72–73 | `PIN_RELAY_LP_FULL = 4` (L22) | None. LP grounded is accepted as full (E08) |
| Temperature | IN1 ← D3 5 kΩ, IN2 ← D2 150 kΩ, pin 18 ↔ pin 15 (L15–16) | Rows L37–38, L66–71; **D2 route gap** (§9 L573) | D3 hot, D2 cold (L20–21) | D2 lead alignment flagged. Whether 5 kΩ reaches the board's “ready” state is unrecorded |
| Restriction text | Map L105: “`G1_BUTTON1_ONLY = true` bench restriction remains” | — | `G1_BUTTON1_ONLY = false` (L36) | **Stale doc.** Also in [scope L122](../project/TWO_SEMESTER_SCOPE.md) and [overview L126](../project/PROJECT_OVERVIEW.md). Fixed only on `ai-hardware-integration` |
| Board alarm / display | not wired | — | `fault` always `"unknown"` (L296) | Missing channel; DOSER ERR visible only on the display |

## 8. Flashed and deployed versions (recorded separately)

- **The sketch has no version banner,** and dashboard `firmwareVersion` stays `null` ([HilContext L22](../../hil-dashboard/src/context/HilContext.jsx)). No upload was run by an agent in the session logs. The user was told on 2026-11-23 13:10Z to upload `hil_firmware.ino` with `FlowPulse.h` from the Arduino IDE.
- **Evidence of what was flashed on 2026-11-23:** telemetry from 13:17Z on carries `flow1_mode` and shows `meter_test` at 0.25 Hz for exactly 12.0 s (E16, E17). Only the FlowPulse-based sketch emits that. It was written in the working tree at 12:59Z and committed as `2f03029` on 2026-11-24 08:54Z. **The exact build hash is not recorded.**
- **Dashboard used at the bench on 2026-11-23: not recorded.** The working tree then included a keepalive sender (E24). The current `Software` source does not, while `ai-hardware-integration` and `dist/index-CNZskW3D.js` (built 2026-11-25 00:21, gitignored) do. The `dist` build also contains the `/hil-observe/v1` capture client, which is not in `Software`.

## 9. Conflicts, repeated observations, missing channels

**Conflicts.**
1. **PM idle state.** The complete machine showed PM 0.29 VAC at ready (E01). The partial unloaded setup read PM ≈233 VAC in every state (E03). The HIL reported `pm = 1` with all valves 0 (E17). The PM detector may report an unloaded floating output as ON. This would also trip the dashboard pump-alone check ([L376–388](../../hil-dashboard/src/context/HilContext.jsx)). E27 and E28 report the PM indication remaining ON after valve closure in brew and refill respectively. After refill, SO3 was still lit when the operator checked around 3–5 min later, with `MACHINE READY` and no visible error (E29). The bench has no physical pump. The cause of the persistent indication remains unresolved.
2. **Dashboard preconditions vs board behaviour.** The board opened EV1 while `Heating` (E05) and during a refill attempt (E04). The dashboard refuses unless NTC is “hot” and EVL is off (E23). Those preconditions are dashboard rules, not board behaviour.
3. **Stop channel route:** drawing vs correction (E10, §7).
4. **PC817 isolation and topology vs map** (E14, §7).
5. **Keepalive mismatch** between `Software` firmware and dashboard (§4.1 step 9).
6. **Doc wording.** Docs 14 L143–144 and 15 L419–423 call the pin 27→26 readings “pulses measured”. They are DC-meter averages only.
7. **Stale restriction text** (§7). **Display wording** varies: `DOSER ERR. G.1` vs `DOSER ERR. GR.1`. “REFILL ERROR” (observed, ≈92 s) and manual “LEVEL ERROR” (90 s) are consistent in timing but named differently.

**Repeated observations.** EV1 near mains on a G1 start: 3 (E02, E04, E05). DOSER ERR GR.1 without accepted pulses: 3 (E04, E05, E18). DOS1 idle ≈11.4 V: 2 (E06, E12). PC817 low stuck at ≈8–8.9 V: 2 (E11, E12). REFILL ERROR ≈92 s: repeated after RESET (E07).

**Missing channels.** Board-side DOS1 waveform, BTN20 contact closure, EV1/PM ground truth with loads, synchronized warning and output timestamps, heater D27 (unwired and out of scope), and a logged EV1/PM off edge. To follow up E26 and E27, capture `ev1` and `evl` together with the start, any Stop command and the display. The wiring map identifies EV1 as AC output connector pin 1 via SO5 to Mega D22, and EVL as AC output connector pin 6 via SO2 to Mega D24.

### 9-A. Questions for the research agent (public manuals, module schematics, Arduino docs)

1. **Aurelia Plus group keypad:** what each of the 5 keys does. Is key 5 (BTN20 pin 1↔7) the “continuous” start/stop key? During a dose, does key 5, the running dose key or another dose key stop delivery? Does key 5 start continuous delivery when idle?
2. **Doses and flowmeter scale:** factory default volume (cc) for G1 key 1, and pulses per cc for flowmeter 04900027 “FH12” (or the Gicar equivalent).
3. **DOSER ERROR outcome:** after the 3 s no-pulse condition, does the board keep EV1+PM until 120 s or de-energise? Find the original Italian text of “the maximum time limit (120 sec) will be blocked”.
4. **Flowmeter electrical interface:** sensor type (Hall open-collector?), board pull-up value, logic threshold, minimum pulse width and typical frequency at espresso flow.
5. **Shared pump:** does the board refill (EVL) during a group delivery, or block a group start during refill? Confirm the LEVEL ERROR 90 s rule for Aurelia Plus.
6. **“817 Module” PC817 board schematic:** output series resistor (≈3 kΩ, “302”) and jumper function (ties input and output G).
7. **8-channel 220 V AC detector module:** input threshold, output polarity and response delay. Would ~160 VAC leakage or ~233 VAC unloaded read active?
8. **Arduino Mega 2560:** auto-reset on serial open (DTR) and pin state during reset/bootloader. Effect on the relay states for LP, temperature and buttons at power-on.
9. **Meaning** of `BOIL. PROBE V.C.` / `N.C.`, the display “counting” message, and `DEAD BATTERY`.
10. **Board identity:** is 04900714 a Gicar-made controller, and is a public pinout for output pins 1–12, sensor pins 13–27 and BTN20 available?

### 9-B. Bench captures needed (stimulus · probe points · units · discriminating observation)

1. **PM idle.** Board at `Heating`/`MACHINE READY`, nothing pressed. Measure AC pin 5 vs N (VAC, rated meter) with and without a rated dummy load across pin 5–N, and D26 vs Arduino GND (V DC). *Floating artifact:* pin 5 collapses to ~0 V under load and SO3 goes HIGH. *Real pump command:* pin 5 stays ≈230 V under load.
2. **DOS1 acceptance.** During brew pulses, capture an isolated scope on sensor pin 26 vs pin 25 (V, ≥10 kS/s): PC817 (jumper off) vs a low-resistance isolated switch. With the board powered and the PC817 disconnected, measure short-circuit current pin 26→25 (mA DC, isolated meter) to get the board pull-up (~11 mA would confirm ~1 kΩ). *Accepted:* DOSER ERR absent, display counts. *Rejected:* DOSER ERR within ~3 s. A sweep of the low level gives the threshold.
3. **Press arrival.** Send `btn_press g1/0`. Measure BTN20 pin 1 vs pin 5 on an isolated channel (V DC) and D30. Measure the delay from D30 LOW to the D22 and D26 edges (ms). *Relay fault:* no drop across 1–5. *Board ignoring:* the drop occurs but there is no EV1 edge.
4. **Board-initiated end.** With accepted pulses, measure EV1-on → EV1-off and PM-off (s) and count DOS1 edges delivered. Repeat at 18.5 Hz and 9.25 Hz. *Volumetric:* constant pulse count. *Timed:* constant duration. This gives the pulses per dose for key 1.
5. **No-flow.** Pulses suppressed. Measure EV1-on → DOSER ERR (s, video sync), then EV1/PM-off time. *Manual:* outputs stay to ≈120 s. *Alternative:* outputs drop at the error.
6. **Stop and idle button 5.** (a) Press button 5 at ~5 s into delivery and measure EV1/PM-off latency (ms). (b) Press button 5 while idle. *Stop key:* nothing happens. *Continuous key:* EV1+PM turn on.
7. **Second press of button 1.** Press at ~5 s into delivery: does EV1 drop (toggle stop) or not (ignored)? This needs the dashboard group-idle check bypassed for the test.
8. **Refill and cold.** (a) LP low → EVL+PM on, then press G1 B1: does EV1 open, and does EVL stay on? (b) Temperature relay cold (150 kΩ): does EV1 open?
9. **Power-on.** Power the Aurelia with the Mega already running, LP full vs low. Record the times to the first EVL/PM edge, to `Heating`/`READY`, and to REFILL ERROR. Also record the relay states when the dashboard opens the port (Mega reset).
10. **The 2026-11-23 attempt — the user can answer.** Was the press made from the dashboard (relay IN4) or from the physical keypad, and was the keypad still connected? Did the dashboard show EV1 OPEN / PM ON and G1 at ~18.5 Hz, and when did they turn off? Was the CH1 jumper off? Was the dashboard served from the working tree with keepalive? Did the delivery run to 180 s and send Stop?
11. **Stop route.** De-energised continuity: COM8 screw → BTN20 pin 1 and NO8 → pin 7. Confirm neither lands on pin 2 or pin 5.

## 10. Emulator execution hardware

**No record names the second Arduino's model or FQBN.** The user's plan, typed on 2026-11-26 (E25), is generated code on “the other Arduino” connected to the existing HIL Mega. The scope says the emulator hardware/runtime arrangement “still needs to be selected and verified” ([scope L54](../project/TWO_SEMESTER_SCOPE.md)). The HIL Mega is an Arduino Mega 2560, compiled as `arduino:avr:mega:cpu=atmega2560` in the 2026-11-23 session. It is the HIL bridge, not the emulator.
