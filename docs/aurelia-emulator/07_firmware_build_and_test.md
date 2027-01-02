# Aurelia Emulator Firmware: Build and Test Record

> **November emulator study.** The setup and assumptions below belong to that run. For the working real board, see the [December bench status](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) and [Group 1 flow result](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result).

> **Five buttons and hot water, December 2026.** This page records the November firmware fw3. The current sketch is fw9. Its build and test results are in [Five Group 1 buttons and hot water](08_group1_five_buttons.md#6-tests).

**Run EMU-G1B1** · 27 November 2026 · Firmware candidate **fw3** · **BC-1 r1.1** and **SIG-1 r2.1**

The [emulator sketch](../../other-projects/aurelia_emulator/aurelia_emulator.ino) runs on a second Arduino. The Mega uses the existing [HIL firmware](../../hil_firmware/hil_firmware.ino).

## Build and test summary

The portable controller, the config header and the sketch implement every BC-1 r1.1 transition T01 to T42 with the default parameters. 66 host tests pass against BC-1 §5 (X-A to X-I, plus changed-input, wrap and conditioning tests). The sketch compiles for **`arduino:avr:uno`** and `arduino:avr:mega` with `--warnings all` and no warning from the project sources.

**Three separate claims, kept apart:**

| Claim | State |
|---|---|
| **Compiled** | Yes. Uno 11 362 B flash / 638 B RAM; Mega 12 746 B / 650 B. |
| **Software-tested** | Yes, on a host PC against BC-1 r1.1 with development inputs written from the contract. This shows the emulator matches the contract. It says nothing about the real board. |
| **Hardware-observed** | **Nothing.** No upload, no serial port opened, no bench run, no board capture used. The emulator board is the user-selected Uno-compatible clone (ATmega328P, SMD, photo-based; see §7); it has not been powered or programmed. |

**Stopped before upload.** `arduino-cli upload` was never run, no serial port was opened, no core, library or package was installed. `board list` returned "No boards found."

---

## 1. Generator inputs (frozen revisions)

| Input | Path | SHA-256 (first 16) | Revision |
|---|---|---|---|
| Behavior contract | `docs/aurelia-emulator/03_behavior_contract.md` | `8bbb0e8767e32027` | **BC-1 r1.1** (§2 signals, §3 P01 to P31, §4.1 to §4.7, §5 X-A to X-I) |
| Signal table | `docs/aurelia-emulator/05_signal_table.md` | `92f5bf9c7bbb5ae7` | **SIG-1 r2.1** (§4 binding block, `SIG_TABLE_VERSION "SIG-1 r2.1"`; board confirmed by the user; no pin, level or part change since r1; all 19 constant lines of the block compared and identical in `EmulatorConfig.h`) |
| Adapter design | `docs/aurelia-emulator/04_adapter_design.md` | `e77e06e29d42bb6c` | Revision A1.1 (§13 facts) |
| Terminal schedule | `docs/aurelia-emulator/06_two_arduino_wiring.md` | `66042bfa9b03d68d` | SIG-1 r2.1 schedule |
| Wiring drawing | `docs/aurelia-emulator/06_two_arduino_wiring.svg` | `b2f78a4725336473` | SIG-1 r2.1 labels (consulted, not parsed; hash is the file as read at fw3 time) |
| Evidence | `docs/aurelia-emulator/01_evidence.md` | `2aff0130f5691b0f` | citations only |
| Research | `docs/aurelia-emulator/02_research.md` | `31ee5115b59c62a8` | citations only |
| HIL bridge | `hil_firmware/hil_firmware.ino` | `74f8482f84c732dc` | environment (pins L37 to L57, `btn_press` L210 to L228); not modified |
| Flow generator | `hil_firmware/FlowPulse.h` | `001fbfef49f050f9` | environment (27 ms half-period, 3 s host timeout) |
| Dashboard | `hil-dashboard/src/context/HilContext.jsx`, `hil-dashboard/src/domain/brewControl.js` | `a4f03aed76762c65`, `4a7505263801f955` | environment |

**Held-out data.** `CAP-1123-B` and `CAP-1123-C` were not opened, listed, grepped or summarized. No fixture in the replay derives from a capture. Every input sequence comes from the BC-1 §5 text or is a stated variation of it.

## 2. Sketch source revision and manual edits

| File | SHA-256 (full) |
|---|---|
| `other-projects/aurelia_emulator/EmulatorConfig.h` | `3ae0b67948606e60be8563b0b142bdadf05edabc9fd894d677960b907658c16b` |
| `other-projects/aurelia_emulator/EmulatorController.h` | `3e304a7b1b5bcb25fc80056beb571951bd273f50bdcdf8fab1bb6b7ea04e334d` |
| `other-projects/aurelia_emulator/EmulatorController.cpp` | `38120682c83ca9715673930037315b8388549e33cee2042bb2256e33db26e178` |
| `other-projects/aurelia_emulator/EdgeRing.h` | `7c99f06fae699483ebb8a1e24ecbc7ebce8f27f8ce4037bec3bf4f053f291d19` |
| `other-projects/aurelia_emulator/aurelia_emulator.ino` | `3f72b47030012cfcc61a3ccd7d4349f746239d7ad0f704d5b4ae93a30fc0ef01` |
| `other-projects/aurelia_emulator/test/replay.h` | `fec62867f03c20ca061d4831ca187e6935362e31b2ad136488d906b3321801dd` |
| `other-projects/aurelia_emulator/test/test_replay.cpp` | `fdc9f71f7bf8ddab1722c4bb3f74c02befdaf31dd5e8a8d2a20725fd1f02679c` |
| `other-projects/aurelia_emulator/test/run_host_tests.sh` | `9967f3e744ad8eb9a9b16a1b7835e82e83c131b35f839d178a253908caabcf0f` |

These hashes identify the files used for the original fw3 builds and host replay. The repository now stores the sketch under `other-projects/`. The host script below uses the updated relative path to `tmp/`.

The user made no manual edits to the generated source. During development, `UNIT-S03` exposed a stale poll timestamp in `PulseFilter::poll`. The filter now ignores poll times older than the pending edge. The `X-A.fp2900` test also needed a longer run. See §5.4 for the drain race fix and §10 for the revision history.

## 3. Trace: dashboard G1 B1 press to the emulator and back

All of this path is source-derived. Nothing was observed on the bench.

**Forward (press):**

1. Dashboard G1 B1 is a 180 000 ms timed dose ([brewControl.js](../../hil-dashboard/src/domain/brewControl.js) L22 to L27, ENV-09). [HilContext.jsx](../../hil-dashboard/src/context/HilContext.jsx) sends `btn_press` for group 1, `btn_index 0`.
2. The Mega maps `g1/0` to `PIN_BTN_G1_1 = D30` (IN4) and closes relay **CH4** for 250 ms ([hil_firmware.ino](../../hil_firmware/hil_firmware.ino) L37 and L210 to L228; ENV-01).
3. CH4 contacts COM4/NO4 (former BTN20 pos 1 and pos 5) feed the emulator adapter: harness H01 to TB-E2, wire W01 to **emulator D4 = S01**, through RS1 1 kΩ with RPU1 2.2 kΩ ([06_two_arduino_wiring.md](06_two_arduino_wiring.md) K01, H01, H02, W01; **PROVISIONAL**, termination pending). The S09 key common on **D7** (W02) is driven LOW from `setup()`, so a closed contact pulls D4 LOW = PRESSED.
4. `EmulatorController` debounces S01 for 20 ms (P02), accepts the RELEASED to PRESSED change (P03) and applies T20: G1_ONSET, `EV1` and `PM` logical ON, logged `KEY k=B1 act=START`, `DLV_ON mode=DOSE`, `OUT pm=1 ev1=1 evl=0`.
5. The sketch writes **D9 = EV1** and **D8 = PM** HIGH. Opto U2/U1 (W12 to W15, W08 to W11) pull Mega **D22** (EV1) and **D26** (PM) LOW through TB-M2/TB-M1. The Mega reads them (L52 to L56, `INPUT_PULLUP`, active LOW) and reports `ev1` and `pm` in telemetry every 500 ms (ENV-06).

**Flow path back (pulses):**

6. The dashboard sees `ev1 && pm` on a 100 ms tick and sends `set_flow1 good` (ENV-11). `FlowPulse` runs only while the Mega reads PM AND EV1 (ENV-04), at 27 ms PULSE / 27 ms IDLE on **Mega D5** (K04) through the PC817 CH1, and stops 3000 ms after the last `set_flow1` or `flow_keepalive` (ENV-05). The `Software` dashboard sends no keepalive (ENV-A), so about 56 pulses arrive and then none.
7. The OPT output screw OUT1 (H07, former Inputs pos 26) feeds TB-E6, then W06 to **emulator D2 = S03** (RPU3 47 kΩ pull-up, C3, RS3; `INPUT` only). Each edge triggers `isrS03()` (`attachInterrupt(0, ..., CHANGE)`), which stores `micros()` and the level in an `EdgeRing<32>`. The loop drains the ring, `PulseFilter` accepts a pulse start after at least 2 ms IDLE and 2 ms PULSE, and counts it at start + 2 ms (T23).
8. At `n = P07` the controller applies T26: `EV1` OFF and `PM` OFF (unless EVL), logged `DOSE_DONE n=... cause=C1`. The sketch drives D9 and D8 LOW; D22/D26 return HIGH; the dashboard logs "Board stopped delivery" (PASS) from the telemetry edge.

**Stop (dashboard "Stop" = `btn_index 4`):** D34 (IN8, relay CH8, K02) to NO8 (H04, **PROVISIONAL, X2**) to TB-E3, W03 to **emulator D5 = S02**. During a dose this is T30 (`STOP_B5`, cause X1). At an idle group the same closure is T32 and **starts a continuous delivery** (BC-1 §4.6.1, tests X-I1 and X-I2).

Level probe: Mega D4 (K03, relay CH3) to W04 to **emulator D6 = S04** (LOW = WET). Refill: EVL on **D10** to U3 to Mega D24.

## 4. Implemented rules

"Source" is a function in `other-projects/aurelia_emulator/EmulatorController.cpp` unless stated. "Status" is the BC-1 r1.1 status of the rule; the emulator implements the rule, it does not change the status.

| Rule | T / P IDs | Source | Status (BC-1) |
|---|---|---|---|
| Start-up: outputs OFF, inputs ignored for P01 | T01, T02, T03, T04, P01 | `begin()`, `update()` BOOT branch, `enterRun()`; sketch `setup()` writes LOW before `pinMode(OUTPUT)` | proposed (E07, E08 outcomes measured) |
| Key held across boot gives no event | T39, I4 | key filters start RELEASED; events accepted in BOOT are dropped | proposed |
| Key debounce 20 ms, both edges | P02, §4.3 | `DebouncedBit::sample()` | proposed |
| S03 glitch filter: 2 ms IDLE then 2 ms PULSE, count at start + 2 ms | P06, T23, §4.3 | `PulseFilter::edge()`, `poll()` (portable, host-tested) | proposed |
| S03 edge capture, ring of micros() timestamps, level resync | P27 | `EdgeRing.h`; sketch `isrS03()`, `loop()` | proposed |
| Level probe filter 200 ms; DRY until first stable reading | P20, §4.3 | `DebouncedBit` for S04 | proposed |
| Refill start / stop | T10, T11, T37 | `update()` step 4 | manufacturer/design intent |
| Level error after 90 s: HALT, all OFF, only reset recovers | T12, T13, T36, P21, P22 | `haltLevelError()`, `update()` HALT branch | manufacturer/design intent + measured EVL |
| Dose start on key 1 (also in refill, when cold) | T20, T21, T22, P24, P25 | `onKey1()`, `startDelivery()` | measured (onset only) |
| Pulse counting; dose ends at P07 (C1) | T23, T26, P07 | `onPulse()` | manufacturer/design intent; **P07 = 150 is a pending placeholder** |
| Doser window: OK or error; CONTINUE (default) or STOP (C3) | T24, T25, P08, P09, P10 | `update()` step 2 | manufacturer/design intent (P09 proposed) |
| Stall rule (disabled) | T27, P14 | `update()` step 2 | pending |
| Late pulses after doser error | T29, P11 | `onPulse()` | pending |
| 120 s limit: OFF and latch (C2) | T28, P12, P13 | `update()` step 2 | manufacturer/design intent; proposed for CONT |
| Key 5 stops a dose (X1) | T30, P15 | `onKey5()` | proposed, pending |
| Key 5 stops a continuous delivery (X1) | T30c, P30 | `onKey5()` | proposed, pending |
| Second key 1 stops (X2) | T31, P17 | `onKey1()` | proposed, pending |
| Key 5 at idle starts continuous delivery | T32, T33, P16 | `onKey5()`, `update()` step 2 | manufacturer/design intent, mapping inferred |
| Key in G1_ERRLATCH acknowledges; consumed | T34, P19 | `onKey1()`, `onKey5()` | manufacturer/design intent + proposed |
| Pulses ignored outside delivery | T35 | `onPulse()` | proposed |
| Shared pump: PM stays ON after EV1 OFF while refilling | T38, I1 | `computeOutputs()` | manufacturer/design intent |
| Refill during delivery: ALLOW or SUSPEND | T37, P23 | `computeOutputs()` | pending |
| Simultaneous S01 + S02: S02 only | T40, P18 | `update()` step 5 | proposed |
| Reset restarts BOOT, cause X3 logged | T01, T41 | `begin()` (the X3 record; the AVR reset-cause register is not read) | proposed |
| Key held 5 s logs KEY_HOLD | T42, P31 | `update()` step 1 | proposed (log only) |
| Evaluation order: inputs, timers, pulses, level, keys (S02 first), outputs | §4.4 | `update()` | contract |
| Output equations and invariants I1 to I5 | §4.2 | `computeOutputs()`; `PM = EV1 OR EVL` | contract |
| Cause codes C1 to C4, X1 to X3 | §4.6 | `endDelivery()`, `haltLevelError()`, `begin()` | contract |
| EMU-LOG, banner, rate-limited pulse log | §4.7, P27 | sketch `printRecord()`, `printBanner()`, `loop()` | contract |
| Fixed, alternative not implemented | P03, P04, P05, P13, P18, P19, P22, P24, P25, P26 | constants in `EmulatorConfig.h` marked FIXED | as in BC-1 |

Every parameter P01 to P31 is a named constant in [EmulatorConfig.h](../../other-projects/aurelia_emulator/EmulatorConfig.h) with its P-ID, source and status. The runtime parameter set `EmuParams` is built from them. The boot banner prints all of them, with `PENDING-PLACEHOLDER` on P07.

## 5. Host replay

### 5.1 Rerun

Required tools: Git Bash and the Questa-bundled GCC 7.4.0 (`C:\altera_lite\25.1std\questa_fse\gcc-7.4.0-mingw64vc16\bin\g++.exe`). Nothing else is needed or was installed.

```bash
# Run from the repository root.
bash other-projects/aurelia_emulator/test/run_host_tests.sh     # exit code 0 = all pass, non-zero = at least one failure
```

The script runs, with the compiler directory prefixed to `PATH` (`GXX_DIR`, default `/c/altera_lite/25.1std/questa_fse/gcc-7.4.0-mingw64vc16/bin`):

```bash
g++ -std=c++11 -Wall -Wextra -Werror -Wshadow -O1 other-projects/aurelia_emulator/test/test_replay.cpp other-projects/aurelia_emulator/EmulatorController.cpp -o tmp/aurelia-emulator-host/emu_replay.exe
```

The executable goes in the gitignored `tmp/aurelia-emulator-host/` (override with `EMU_TEST_OUT`). `EmulatorController.cpp` is the **same file** the sketch compiles. It defines `EMU_CONFIG_PORTABLE_ONLY`, so it never sees `Arduino.h`.

### 5.2 Method

A harness (`test/replay.h`) steps a 1 ms test clock. Each tick it sets raw inputs from a timestamped development sequence (key intervals, level-probe intervals, pulse trains `PT(t0, T, ...)` with PULSE for T/2, forced-level glitches), feeds S03 edges with microsecond timestamps, calls `EmulatorController::update()`, and records every output edge and every EMU-LOG record. Expected values are in the tests. Nothing replays a recorded output timeline. Outputs are checked per signal: the **exact list of edges**, each inside `[nominal, nominal + 2 ms]` (BC-1 §4.5 "host tests allow +2 ms"), so "no change" is checked as well. Scenario time 0 is 3000 ms after `begin()` (above P01) except the X-F start-up tests, where 0 is `begin()`. The tolerance is a software expectation only.

### 5.3 Results (all from the run recorded in this file's hashes)

**66 tests, 0 failed → PASS.** "Ended by" names who decided the EV1 end: the dashboard Stop (S02), the controller's own dose-count decision, or a fault limit.

| Result | Test | Input sequence | Expected | Observed (scenario ms) | Ended by |
|---|---|---|---|---|---|
| PASS | `X-A` | S01 0-250; PT(400,54,1..150); extra pulses at 8500, 8554 (injection) | EV1+PM on 20; off 8448 (n=150, C1); no change after; DOSER_OK n=49 at 3020 | EV1 on=20 end=8448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-A.50` | as X-A, P07=50 | off 400+54*49+2 = 3048 (after the doser window), n=50, C1 | EV1 on=20 end=3048 ms cause=C1 n=50 | controller decision (C1 dose count) |
| PASS | `X-A.95` | as X-A, P07=95 | off 400+54*94+2 = 5478, n=95, C1 | EV1 on=20 end=5478 ms cause=C1 n=95 | controller decision (C1 dose count) |
| PASS | `X-A.fp50` | as X-A, first pulse at 50 | off 50+8046+2 = 8098; DOSER_OK n derived independently | EV1 on=20 end=8098 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-A.fp1500` | as X-A, first pulse at 1500 | off 9548 | EV1 on=20 end=9548 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-A.fp2900` | as X-A, first pulse at 2900 | off 10948; DOSER_OK n=3 | EV1 on=20 end=10948 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-B` | S01 0-250, no pulses; S02 125000-125250; S01 130000-130250 | on 20; DOSER_ERR n=0 at 3020, outputs unchanged; off 120020 DLV_ERR C2; S02 at 125020 = ACK, no output change; on 130020 | EV1 on=20 end=120020 ms cause=C2 n=0 | fault (C2 120 s limit) |
| PASS | `X-B.P10` | S01 0-250, P10=STOP | off 3020, cause C3, G1_ERRLATCH | EV1 on=20 end=3020 ms cause=C3 n=0 | controller (C3 doser stop) |
| PASS | `X-B.P11` | S01 0-250; PT(5000,54,1..150); P11=COUNT | DOSER_ERR at 3020; off 13048 (n=150, C1) | EV1 on=20 end=13048 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-C` | S01 0-250; PT(400,54,1..86); S02 5000-5250 (dashboard Stop); pulses forced idle from 5005 (no_flow) | off 5020, STOP_B5 n=86, X1; no further change | EV1 on=20 end=5020 ms cause=X1 n=86 (stop key at 5000) | dashboard Stop (S02, X1) |
| PASS | `X-C.early` | same, S02 at 3500 (changed input); pulse train 150 long; idle from 3505 | off 3520 (Stop + 20), n=58 re-derived from the pulse times, X1 | EV1 on=20 end=3520 ms cause=X1 n=58 (stop key at 3500) | dashboard Stop (S02, X1) |
| PASS | `X-C.early2` | same, S02 at 1200 (inside the doser window); idle from 1205 | off 1220, n=15, X1 | EV1 on=20 end=1220 ms cause=X1 n=15 (stop key at 1200) | dashboard Stop (S02, X1) |
| PASS | `X-C.P15` | as X-C, P15=IGNORE | KEY B5 IGNORE at 5020, no change; DLV_ERR n=86 at 120020 (C2) | EV1 on=20 end=120020 ms cause=C2 n=86 | fault (C2 120 s limit) |
| PASS | `X-C.loop5` | closed loop: pulses gated on PM AND EV1 (Mega model), S02 at 5000 | off 5020, n=86, X1; pulses stop by themselves when EV1 drops | EV1 on=20 end=5020 ms cause=X1 n=86 | dashboard Stop (S02, X1) |
| PASS | `X-C.loop25` | closed loop, S02 at 2500 | off 2520, n=40, X1 | EV1 on=20 end=2520 ms cause=X1 n=40 | dashboard Stop (S02, X1) |
| PASS | `X-D1` | S01 0-250; PT(400,54,1..56), then no pulses (ENV-A, no keepalive) | DOSER_OK n=49 at 3020; outputs on until 120020; DLV_ERR n=56 (C2) | EV1 on=20 end=120020 ms cause=C2 n=56 | fault (C2 120 s limit) |
| PASS | `X-D2` | S01; PT(400,54,1..60) then PT(8640,54,61..150) (5 s gap) | off 13448 = X-A end + 5000, n=150, C1 | EV1 on=20 end=13448 ms cause=C1 n=150 (X-A end 8448 + 5000) | controller decision (C1 dose count) |
| PASS | `X-D3` | S01; PT(400,108,1..150) (9.26 Hz) | DOSER_OK n=25; off 16494, n=150; (16494-20)/(8448-20) = 1.95 | EV1 on=20 end=16494 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-D4` | as X-A plus 1 ms PULSE glitch at 1030 and 1 ms IDLE glitch at 1060 | end 8448 n=150 unchanged; DOSER_OK n=49; glitch counter = 2 | EV1 on=20 end=8448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-D5.50` | PT(400,54,1..56), P07=50 | off 3048, n=50, C1 | EV1 on=20 end=3048 ms cause=C1 n=50 | controller decision (C1 dose count) |
| PASS | `X-D5.56` | PT(400,54,1..56), P07=56 | off 3372, n=56, C1 | EV1 on=20 end=3372 ms cause=C1 n=56 | controller decision (C1 dose count) |
| PASS | `X-D5.95` | PT(400,54,1..56), P07=95 | no completion; off 120020, DLV_ERR n=56 (C2) | EV1 on=20 end=120020 ms cause=C2 n=56 | fault (C2 120 s limit) |
| PASS | `X-D5.150` | PT(400,54,1..56), P07=150 | off 120020, DLV_ERR n=56 (C2) | EV1 on=20 end=120020 ms cause=C2 n=56 | fault (C2 120 s limit) |
| PASS | `X-D6.P09=1` | S01; one pulse at 400; P09=1 | DOSER_OK n=1 at 3020; DLV_ERR n=1 at 120020 | EV1 on=20 end=120020 ms cause=C2 n=1 | fault (C2 120 s limit) |
| PASS | `X-D6.P09=2` | same, P09=2 | DOSER_ERR n=1 at 3020, outputs unchanged; DLV_ERR at 120020 | EV1 on=20 end=120020 ms cause=C2 n=1 | fault (C2 120 s limit) |
| PASS | `X-E1` | S04 DRY 0-12000; S01 2000-2250; PT(2400,54,1..150) | EVL+PM on 200; EV1 on 2020 (PM no edge); EV1 off 10448 (PM stays on); EVL+PM off 12200 | EV1 on=2020 end=10448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-E1.SUS` | same, P23=SUSPEND | EVL off at 2020, on again at 10448, off 12200; PM on 200..12200 continuous | EV1 on=2020 end=10448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-E2` | X-A with S04 DRY 4000-9000 | EVL on 4200; EV1 off 8448, PM stays; EVL+PM off 9200 | EV1 on=20 end=8448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-E3` | S04 DRY throughout; S01 85000; PT(85400,54,..); S01 95000 (after HALT) | EVL+PM on 200; EV1 on 85020; DOSER_OK n=49 at 88020; HALT at 90200: EV1/EVL/PM off, LEVEL_ERR n=89 (C4); later S01 ignored | EV1 on=85020 end=90200 ms cause=C4 n=89 | fault (C4 level error) |
| PASS | `X-E3.wrap` | as X-E3, micros() wraps at s=86000 and the ms counter at s=90000 | identical to X-E3 | EV1 on=85020 end=90200 ms cause=C4 n=89 | fault (C4 level error) |
| PASS | `X-F1` | t=0 is begin(); S04 DRY throughout | all off to 2000; EVL+PM on 2000; HALT at 92000 (LEVEL_ERR C4) | PM/EVL on at 2000, off at 92000 (HALT) | n/a (no EV1 end) |
| PASS | `X-F2` | begin(); S04 WET throughout; 122 s | no output edge at all; RUN lp=WET at 2000; no LEVEL_ERR | no output ever on | n/a (no EV1 end) |
| PASS | `X-F3` | begin(); S01 at 1000-1250, 1900-2150, 2500-2750 | first two ignored (BOOT, T39); EV1+PM on 2520 only | EV1 on=2520, no EV1 end in the run | n/a (no EV1 end) |
| PASS | `X-F3b` | begin(); S02 held 0-3000; S02 3500-3750 | no event for the held key (I4); START_CONT at 3520; exactly one KEY record | EV1 on=3520, no EV1 end in the run | n/a (no EV1 end) |
| PASS | `X-F4` | S04 DRY 0-12000 | EVL+PM on 200, off 12200 | EVL+PM on 200..12200 | n/a (no EV1 end) |
| PASS | `X-F4.err` | S04 DRY for 100 s | EVL+PM on 200; HALT at 90200 (C4) | HALT at 90200 | n/a (no EV1 end) |
| PASS | `X-F5` | X-A, emulator reset (begin()) at 5000 | EV1+PM off at 5000 at once; region BOOT; 2 boot records | EV1 on=20 end=5000 ms cause=none n=0 | emulator reset (T41) |
| PASS | `X-G1` | S01 and S02 both 0-250 | only S02 processed: EV1+PM on 20, G1_CONT (START_CONT), KEY B1 IGNORE logged | EV1 on=20, no EV1 end in the run | n/a (no EV1 end) |
| PASS | `X-G1.P16` | same, P16=IGNORE | no output edge | EV1 never on | n/a (no EV1 end) |
| PASS | `X-G2` | S01 0-250, S02 3-253 | EV1+PM on 20, off 23 (STOP_B5 n=0) | EV1 on=20 end=23 ms cause=X1 n=0 | dashboard Stop (S02, X1) |
| PASS | `X-G3` | X-A plus S02 8428-8678 (accepted 8448 with pulse 150) | DOSE_DONE n=150 (C1), then START_CONT/DLV_ON CONT; EV1 never drops; DLV_ERR n=0 at 128448 | EV1 on=20 end=128448 ms cause=C2 n=0 | fault (C2 120 s limit) |
| PASS | `X-G3.P16` | same, P16=IGNORE | outputs off at 8448 | EV1 on=20 end=8448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-G4` | X-A plus S01 8428-8678 | DOSE_DONE at 8448, new DLV_ON DOSE; DOSER_ERR n=0 at 11448; off 128448 (C2) | EV1 on=20 end=128448 ms cause=C2 n=0 | fault (C2 120 s limit) |
| PASS | `X-G5` | E1 with S04 WET from 10248 (accepted 10448 with pulse 150) | EV1, EVL and PM all off at 10448 | EV1 on=2020 end=10448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-H.P17` | X-A plus S01 5000-5250 (P17=STOP) | off 5020, STOP_B1 n=86, X2 | EV1 on=20 end=5020 ms cause=X2 n=86 | second S01 press (X2) |
| PASS | `X-H.IGN` | same, P17=IGNORE | ends by count at 8448 (C1) | EV1 on=20 end=8448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `X-I1` | S02 0-250 (idle); PT(400,54,..); S02 10000-10250 | START_CONT: on 20; DOSER_OK n=49 mode=CONT; off 10020 STOP_B5 n=179 mode=CONT (X1) | EV1 on=20 end=10020 ms cause=X1 n=179 | dashboard Stop (S02, X1) |
| PASS | `X-I1.cap` | S02 0-250; S02 125000-125250 | on 20; off 120020 DLV_ERR mode=CONT (C2); S02 at 125020 = ACK | EV1 on=20 end=120020 ms cause=C2 n=2216 | fault (C2 120 s limit) |
| PASS | `X-I1.IGN` | S02 0-250, P16=IGNORE | no output edge | EV1 never on | n/a (no EV1 end) |
| PASS | `X-I2.d1` | X-A, then S02 closes 1 ms after the board's end (8449) | on at 8469 (acceptance); DOSER_ERR n=0 +3000; off +120000 (C2) | EV1 on=20 end=128469 ms cause=C2 n=0 | fault (C2 120 s limit) |
| PASS | `X-I2.d100` | delta 100 | on 8568; off 128568 | EV1 on=20 end=128568 ms cause=C2 n=0 | fault (C2 120 s limit) |
| PASS | `X-I2.d252` | delta 252 (BC-1 X-I2 row) | on 8720; DOSER_ERR 11720; off 128720 | EV1 on=20 end=128720 ms cause=C2 n=0 | fault (C2 120 s limit) |
| PASS | `X-I2.d300` | delta 300 | on 8768; off 128768 | EV1 on=20 end=128768 ms cause=C2 n=0 | fault (C2 120 s limit) |
| PASS | `X-I2.d600` | delta 600 | on 9068; off 129068 | EV1 on=20 end=129068 ms cause=C2 n=0 | fault (C2 120 s limit) |
| PASS | `X-I2.IGN` | X-A plus S02 8700-8950, P16=IGNORE | outputs stay off from 8448 | EV1 on=20 end=8448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `WRAP-XA` | X-A; ms counter wraps at s=5000, micros() at s=1020 | identical to X-A | EV1 on=20 end=8448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `WRAP-XB` | X-B first part; ms wraps at s=60000, micros() at s=10 | DOSER_ERR 3020; off 120020 (C2) | EV1 on=20 end=120020 ms cause=C2 n=0 | fault (C2 120 s limit) |
| PASS | `WRAP-D4` | X-D4 glitch test; both counters wrap at s=1030 (inside the glitch) | identical to X-D4 (glitches = 2) | EV1 on=20 end=8448 ms cause=C1 n=150 | controller decision (C1 dose count) |
| PASS | `WRAP-F1` | begin() 1500 ms before the ms wrap; S04 DRY | EVL on 2000, HALT 92000 | EVL on 2000..92000 | n/a (no EV1 end) |
| PASS | `COND-K` | S01 closed 19 ms; S01 0-10, open 2 ms, closed from 112 | 19 ms ignored; bounce restarts the timer; EV1 on 132 | EV1 on=132, no EV1 end in the run | n/a (no EV1 end) |
| PASS | `COND-LP` | S04 DRY 150 ms; S04 DRY 300 ms | 150 ms ignored; refill 1200..1500 only | refill 1200..1500 only | n/a (no EV1 end) |
| PASS | `COND-WIN` | single pulse starting 3017; single pulse starting 3018 | 3017: DOSER_OK n=1 at 3020; 3018 (counted at 3020, same evaluation): DOSER_ERR n=0 | pulse at 3019 -> DOSER_OK n=1; pulse at 3020 -> DOSER_ERR n=0 | n/a (no EV1 end) |
| PASS | `T42` | S01 closed 0-6500 | one KEY_HOLD at 5020; EV1 on at 20 | EV1 on=20, no EV1 end in the run | n/a (no EV1 end) |
| PASS | `UNIT-S03` | PulseFilter calls at us resolution, two bases (one 256 us below the uint32 wrap) | 1999 us PULSE rejected, 2000 us accepted; 1999 us IDLE rejected, 2000 us accepted; poll acceptance exactly at +2000; stale poll cannot accept | 2000 us boundaries ok on both bases | n/a (no EV1 end) |
| PASS | `UNIT-RING` | EdgeRing<8> push/pop, overflow, index wrap; classifyNtc | FIFO order; newest dropped on overflow with counter; thresholds 512/51 exact | ring FIFO/overflow/wrap; NTC thresholds | n/a (no EV1 end) |
| PASS | `INV-I1` | S04 DRY 500-20000; S01 2000; PT(2400,..); S02 12000, 15000; S01 30000 | PM = EV1 OR EVL at every tick | no tick with a lone pump | n/a (no EV1 end) |

**Changed-input tests that a fixed timeline could not pass:**
- **X-C family.** The same Stop sequence with the key moved: Stop at 5000 gives EV1 off at **5020** (n=86), at 3500 gives **3520** (n=58), at 1200 gives **1220** (n=15), and closed-loop at 2500 gives **2520** (n=40). The end follows the Stop each time, within +20 ms (the debounce), and n follows the pulses that arrived.
- **X-D2, X-D3, X-D5.** Same count with a 5 s gap ends 5000 ms later (13 448 against 8448). Half rate ends at 16 494. A truncated train ends at 3048, 3372 or 120 020 depending only on P07.
- **X-A first pulse at 50, 1500, 2900** ends at 8098, 9548, 10 948: end = first pulse + 8046 + 2 ms.
- **X-I2** repeats the racing Stop at four offsets; the on-time and the 120 s cut shift with the offset.

**Mutation check (not part of the suite).** Four deliberate defects in a scratch copy each made the suite fail: a wrap-unsafe time compare (5 failures), no glitch rejection (3), S01 priority on a tie (2), and pulse processing moved before the timers (1, `COND-WIN`).

### 5.4 Findings from testing (systematic debugging record)

1. **`UNIT-S03` failed first** ("poll before the edge accepted a pulse"). Root cause: `PulseFilter::poll()` used only an unsigned difference, so a poll time slightly older than the pending edge looked like a huge elapsed time and accepted the pulse early. This can occur in the sketch, because `nowUs` and the ring can be read in either order. Fix: `poll()` now requires a non-negative signed difference, the controller keeps the newest microsecond value seen (`latestUs_`), and the sketch reads `micros()` after draining the ring inside a short `noInterrupts()` block. Re-run: 66 of 66 pass.
2. **`X-A.fp2900` failed** because the test ended before the end time (a test-length bug, not a controller defect). Fixed the run length.
3. **BC-1 text inconsistency, not a controller defect.** X-G3 states the continuous delivery ends at 128 468. With `t_on = 8448` and P12 = 120 000 the end is **128 448**. X-I2 in the same contract uses `t_on + 120 000` (8720 gives 128 720). The test expects 128 448. Flagged to the behavior owner.

4. **Drain race (fw2).** An S03 edge could arrive between the end of the ring drain and `noInterrupts()`; that pass polled the filter at `nowUs` with the edge still queued, so a sub-2 ms glitch whose closing edge was queued could be accepted. Fix in `loop()`: after `noInterrupts()` the ring is drained again before the pin and `micros()` are read, so no queued edge exists at the snapshot; any edge not yet seen occurred after `nowUs` or is latched and runs right after `interrupts()`, a few microseconds old, so a pulse accepted at `nowUs` was already at least 2 ms long. The per-pass pin comparison was removed (it could race with a latched edge); the line level is resynchronised from the pin only after a ring overflow. This path is in the sketch only and is not exercised by the host replay (the host feeds edges in timestamp order); the portable `PulseFilter` guard is covered by `UNIT-S03`. Compiled, not hardware-tested.

## 6. Build

Arduino CLI 1.4.1 (bundled with the Arduino IDE), core `arduino:avr` 1.8.8 (already installed). `board list`: **No boards found** (nothing is connected). **Target: the user-selected Uno-compatible clone, ATmega328P (SMD), 5 V, FQBN `arduino:avr:uno`** (not provisional; the identification comes from a photo, see §7). Mega 2560 is an optional alternative with the same pins. Build output is under the gitignored `tmp/`; no build artifact is tracked.

Run from the repo root. `<Arduino IDE>` is the Arduino IDE install folder; on this machine it is under the user's `AppData\Local\Programs\Arduino IDE`. Build output goes to the gitignored `tmp/aurelia-emulator-build/`.

```text
CLI="<Arduino IDE>/resources/app/lib/backend/resources/arduino-cli.exe"
"$CLI" compile --clean --fqbn arduino:avr:uno  --warnings all --build-path tmp/aurelia-emulator-build/uno  other-projects/aurelia_emulator
"$CLI" compile --clean --fqbn arduino:avr:mega --warnings all --build-path tmp/aurelia-emulator-build/mega other-projects/aurelia_emulator
"$CLI" compile --clean --fqbn arduino:avr:uno  --warnings all --build-property "compiler.cpp.extra_flags=-DEMU_ENABLE_NTC_LOG=1" --build-path tmp/aurelia-emulator-build/uno_ntc other-projects/aurelia_emulator
```

| Target | FQBN | Result | Flash | RAM (globals) | Warnings |
|---|---|---|---|---|---|
| Uno-compatible clone, ATmega328P (user-selected, V1) | `arduino:avr:uno` | success | 11 362 B of 32 256 (35 %) | 638 B of 2048 (31 %); 1410 B left for the stack | none from project files; 4 `-Wunused-parameter` in the Arduino core `new.cpp` (unchanged by this work) |
| Mega 2560 (V2, same pins) | `arduino:avr:mega` | success | 12 746 B of 253 952 (5 %) | 650 B of 8192 (7 %) | none from project files |
| Uno with `EMU_ENABLE_NTC_LOG=1` | `arduino:avr:uno` | success | 11 682 B | 643 B | none from project files |

The core compiles C++ with `-std=gnu++11` (seen in the build's `compile_commands.json`). The controller uses no heap, no STL, no exceptions. The largest static buffers are the 8-record log queue (about 120 B) and the 32-edge ring (160 B).

**Not measured:** the worst loop period (BC-1 P27 asks for 1 ms or better). The sketch counts it and prints a `WARN loop_max_us=` line every 10 s only if it reaches 1 ms, the ring overflows or the log queue drops. That needs a hardware run.

## 7. What remains provisional or target-specific

| Item | State |
|---|---|
| **Board model** | **Selected by the user:** Uno-compatible clone, ATmega328P (SMD), 5 V, `arduino:avr:uno`. **Inferred from the photo, to confirm:** CH340G USB-serial and the clock source. **Not verified for this board:** the bootloader and upload path (never tried, stop-before-upload), the real clock. A ceramic resonator would be about ±0.5 %, which is about ±0.6 s over a 120 s delivery; to be measured at adapter bring-up B10 and folded into the validation tolerances by the behavior owner. The firmware timing (`millis()`, `micros()`) follows this clock, so every time in this record is in emulator-clock ms. A different board needs a new FQBN and a pin check; 3.3 V boards are not covered. |
| **Pin binding** | **PROVISIONAL** (proposed, not wiring-verified): SIG-1 r2.1. D2 = INT0 on the Uno; the Mega uses INT4 on the same pin. |
| **X2** | Relay CH8 may close BTN20 2↔5 (G1 key 4) instead of 1↔7. Until gate C1b passes, S02 is "key 5" by assumption. |
| **817 Module topology** | Public description only (H07, H08, K04, DP6, C4). |
| **Relay-input backfeed, harness termination, BTN20 pin-1 junction (C3)** | Open in the schedule. |
| **S03 pull-up and acceptance** | The adapter's 5 V pull-up lets the emulator accept pulses the real board rejected (R09, I-2). Acceptance is excluded from equivalence (BC-1 §6.4). |
| **Parameters** | P07 = 150 is a **pending placeholder** (K unknown, U3/Q4). Proposed timing and recovery: P01, P02, P06, P09, P14 to P20, P23, P30, P31. Pending captures: P03, P05, P11, P14, P23, P26. Key 5 = continuous key is inferred (R01). |
| **Reset cause** | X3 is logged on every boot; the MCU reset-cause register is not read. |
| **ISR timing** | The `micros()` timestamp is taken inside the ISR (4 µs resolution at 16 MHz, entry latency a few µs). Not measured on hardware. |
| **Serial** | Opening the log port resets an Uno (A0 §13.7, R14). Open it before a run. A 115 200-baud line takes under 5 ms to send; the sketch writes only when the 64-byte TX buffer has room. |
| **Hazard** | A dashboard Stop at an idle group starts a delivery of up to 120 s (BC-1 §4.6.1). This firmware reproduces it on purpose (X-I1, X-I2, X-G3). |

## 8. Deviations and additions relative to BC-1 r1.1

None of these changes a transition, a default parameter or an expected time.

1. **Boot banner prints `BC-1 r1.1`.** BC-1 §4.7 says the banner prints `BC-1r1` and the revision history keeps that string. The requested banner text (`BC-1 r1.1`) was used.
2. **Extra log lines.** `KEY k=B1 act=IGNORE` when a tied S01 is dropped (T40); `KEY act=ACK k=B5` (a `k=` field appended to `KEY act=ACK`); `PULSES n=` at most once per second while EV1 is ON; `WARN loop_max_us=... ring_ovf=... log_drop=...` every 10 s only on a fault; `# ` comment lines in the banner; optional `NTC class=` lines (flag off by default).
3. **`n` counts every accepted pulse while delivering**, including G1_NOFLOW with P11 = IGNORE (the pulse does not end the dose, but it appears in the `n` of a later `DLV_ERR`). BC-1 I5 says "pulses accepted while delivering".
4. **P27.** The sketch evaluates keys and level at every loop pass rather than on a 1 ms timer. The worst loop period is not measured.
5. **P14 stall rule (disabled):** when enabled it applies only in G1_DOSE and logs `DOSER_ERR`. BC-1 says "per P10".
6. **X-G3 end time** is 128 448, not the contract's 128 468 (§5.4, item 3).

## 9. Open items

1. (Done by user decision: board selected, FQBN `arduino:avr:uno`.) Wiring gates in 05 §5 remain.
2. Confirm CH340G and the clock source (resonator or crystal) on the board; measure the emulator timebase at bring-up B10.
3. Hardware run (only on request, with the logging port open before power-on): measure the loop period, ISR latency and the real press-to-EV1 latency. Close gate C1b (X2) first.
4. P07 stays a placeholder until Q4 or a counted dose exists. Re-run X-A and X-D5 at the real value.
5. Owners to review: the BC-1 X-G3 time (128 468) and the §4.7 banner string `BC-1r1`.
6. Hand the frozen candidate (hashes in §2) to validation. Held-out captures remain unopened.

## 10. Revision history

| Version | Date | Change |
|---|---|---|
| fw1 | 2026-11-27 | First candidate: portable controller, config header, sketch, host replay (66 tests), provisional Uno and Mega builds. No upload. |
| fw2 | 2026-11-27 | Fix round 1: repo-relative gitignored output paths and `GXX_DIR` override in `run_host_tests.sh`; S03 drain race fixed in `loop()` (final drain inside the critical section, resync only after overflow); `PulseFilter::poll` comment corrected. No behavior change in the controller; 66/66 host tests, Uno and Mega rebuilt. |
| fw3 | 2026-11-27 | Board selected by the user (Uno-compatible, ATmega328P, CH340G inferred): `EMU_SIG_VERSION` and `SIG_TABLE_VERSION` = SIG-1 r2.1, config and sketch comments, boot banner line. Pins and levels value-identical to the 05 §4 block. No logic change. 66/66 host tests; Uno, Mega and NTC-flag builds rebuilt. No upload. |
