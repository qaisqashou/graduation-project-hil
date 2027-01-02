# Aurelia Emulator Behavior Contract — BC-1 r1.1

> **November emulator study.** The setup and assumptions below belong to that run. For the working real board, see the [December bench status](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) and [Group 1 flow result](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result).

> **Five buttons and hot water, December 2026.** [Five Group 1 buttons and hot water](08_group1_five_buttons.md) (BC-2 r3) extends this document. Where they differ, use the newer page. PM is now ON whenever EV1, EVL or EVHW is ON.

> **Dashboard, 28 December 2026.** The environment facts in §1.1 describe the November dashboard. Since then:
> - The Interactive Machine sends a second press of the same dose key as that key, so it can test P17 (ENV-12).
> - A cold boiler gives a warning and no longer holds back a press (ENV-12).
> - After a second press or a Stop, the pulses continue until EV1 closes. The `stopping` phase is gone (ENV-13, ENV-19).
> - EV1 has 1500 ms to close (ENV-10). If it is still open then, the dashboard arms the pulses again, which covers hazard H2.

> **Button 5 during a dose, 28 December 2026.** P15 is now TO_CONTINUOUS instead of STOP, after a user report and one run on the real board ([E31 to E33](01_evidence.md#3-evidence-table)). The new transition T30d takes the place of T30:
> - The first press of S02 drops the dose and moves the group to G1_CONT. EV1 and PM do not change. The log shows `KEY k=B5 act=TO_CONT`.
> - The next press of S02 ends the delivery (T30c). A dose key ends it too (T31, proposed).
> - The 120 s limit still counts from the start of the pour (proposed). After that cut-off, P33 applies as for any button 5 delivery.
> - T30, examples X-C and X-G2 and the G1B1-STOP row in §6.3 describe P15 = STOP, which can still be selected.

**Contract version `BC-1 r1.1`** · 2026-11-27 · behavior specialist · r1 behavior, now reconciled with signal table SIG-1 r2 (§8.2)

Slice: Group 1 button 1 (G1 B1) on the Nuova Simonelli Aurelia Plus `04900714 / 8NS00714`, as defined in [01_evidence.md](01_evidence.md) §1. Inputs:
- evidence rows E01–E25, compiled from `Software` at `2f03029`;
- research rows R01–R18 and inferences I-1 to I-5 from [02_research.md](02_research.md);
- [adapter design Revision A0](04_adapter_design.md);
- the HIL sources [hil_firmware.ino](../../hil_firmware/hil_firmware.ino), [FlowPulse.h](../../hil_firmware/FlowPulse.h), [HilContext.jsx](../../hil-dashboard/src/context/HilContext.jsx) and [brewControl.js](../../hil-dashboard/src/domain/brewControl.js);
- the [Aurelia user manual transcript](../references/transcripts/Aurelia%20User%20Manual.md).

**Board applicability.** The parts lists name `04900714` the "Aurelia Plus 3/4 GR" unit (2008) and "Aurelia Plus 2/3/4 Group w/Timer" (`04900714.T`, 2023) (R18). This machine has 2 groups, and the board's sticker revision is not recorded (01_evidence §3). The Aurelia (I) Plus manual is the matching document. Aurelia II, Aurelia V, Wave and Appia sources are **related models**. They support design intent and test choices, not 04900714 behavior.

This contract uses logical states only. Pin numbers and physical polarity belong to the adapter (A0 §1, §6, §13) and to the signal table that the orchestrator reconciles.

**Data separation.** No capture file was opened for r0 or r1. `CAP-1123-B` and `CAP-1123-C` stay reserved and unread. `CAP-1123-A` and `CAP-1123-D` were used only through the E16/E17 summaries in 01_evidence. No development or validation run exists yet. The tolerances in §6 were therefore still written before any trace was opened.

---

## Direct answer

**What the emulator does.**
1. **Start-up.** For 2 s every output is OFF. After that, the emulator refills (EVL + PM) whenever the level probe reads dry and stops when it reads wet.
2. **Dose.** A G1 B1 press opens EV1 and runs PM. The emulator counts flowmeter pulses and ends the delivery itself at a configurable count. If no pulse arrives within 3 s of onset, it flags a doser error and keeps delivering. Any delivery still running at 120 s ends with a latched delivery error.
3. **Key 5.** G1 B5 is modeled as the **continuous-coffee key**. At idle it **starts** a continuous delivery. A second press ends it. During a dose it ends the dose.
4. **Level error.** If the level is not restored within 90 s of refill onset, everything turns off until reset.
5. **Pump.** PM is ON whenever EV1 or EVL is ON, and at no other time.

**What changed in r1.**
- **Key 5 is the continuous key.** On every Nuova Simonelli 4-dose keypad found, key 5 is the "continuous coffee" key (R01, manufacturer, related models). The Plus manual names a per-unit "continuous delivery key" and counts "the continuous coffee" as one delivery (L907, L1093, L1163). P16 therefore now defaults to START_CONTINUOUS. That BTN20 pin 1 ↔ 7 is this key is inferred from the 4 + 1 matrix layout, not measured.
- **Doser-error outcome confirmed as manufacturer intent.** The Italian original (Aurelia II, R06) says the delivery runs on to the 120 s cut-off unless stopped by hand.
- **Flowmeter scale still unknown.** Pulses per cc (K) remain unknown (R05). The dose stays a placeholder.

**What was measured on the board.** Only output states, never their timing:
- At `MACHINE READY` every output was OFF (E01).
- A Group 1 start turned EV1 and PM ON. The complete machine showed both (E02). The partial setup showed EV1 ON (E04, E05), but its PM reading tells us nothing, because PM read near mains in every state there (E03). Which key made those starts was not recorded. Key 1 rests on a qualitative hand-short test (E09) and a user report (E18).
- The board accepted a Group 1 start during a refill attempt (E04) and while `Heating` (E05). In E04 the display also showed the probe message `BOIL. PROBE V.C.`, probably "N.C." (not connected) (R17).
- `DOSER ERR` appeared every time no pulses were accepted (E04, E05, E18).
- Power-on with the probe dry gave EVL ON and then `REFILL ERROR` about 92 s after power-on (E07). With the probe wet, no refill error appeared in 2 min (E08).

**Nothing records who ended any delivery.** No EV1 or PM OFF edge has ever been recorded, after a dose count, a doser error, the time limit or any key press. Every way a delivery ends in this contract comes from the manual (now with Italian wording) or is proposed here. All of them stay outside equivalence claims until the §7 captures exist.

**Environment hazards.**
- **No keepalive on `Software`.** The dashboard built from the current source never sends `flow_keepalive` (E24). The Mega therefore stops brew pulses about 3 s after they start, about 56 pulses. A B1 dose above 56 pulses then ends at the 120 s limit, and the dashboard logs it as **PASS** "Board stopped delivery" ([HilContext L439–445](../../hil-dashboard/src/context/HilContext.jsx)). The research range for a key-1 dose, 50–95 pulses (I-5), straddles 56, so on that build the outcome depends on the unknown K.
- **A dashboard "Stop" that reaches an idle group would start a delivery** if key 5 is the continuous key (§4.6.1). This happens in two cases: the Stop button pressed while idle, or any Stop sent within about 0.6 s after the board ended a delivery on its own. On a real machine that means up to 120 s of unintended flow from Group 1.

**Cheapest capture that settles the most.** This needs only today's bench and 500 ms telemetry:
- **U4.** Run one no-flow G1 B1 delivery (DOS1 pulses are not accepted, E18). Watch `ev1`, not `pm` (E17, I-4). EV1 OFF at about 3 s, about 120 s, or only at the dashboard's 180 s Stop tells P10 and P12 apart.
- **U1(a).** One idle key-5 press tests START_CONTINUOUS. Check the relay CH8 route first (C1b). Do not hold key 5 closed for 5 s or more (R03).

---

## 0. Conventions

| Status label | Meaning |
|---|---|
| **measured** | Observed on the real board; 01_evidence names the instrument. In this slice it covers states only, with no timestamps. |
| **manufacturer/design intent** | Manual text. "Plus" means the Aurelia (I) Plus manual: E19–E21 and the cited transcript lines. "Related" means another Nuova Simonelli model (R01–R07, R17). Project design docs (doc 07, doc 14 "expected" rows) also count. Not observed on 04900714. |
| **proposed** | Chosen here so the emulator is fully defined and testable. No board evidence. |
| **pending** | Awaits a capture (U#, §7) or a source not yet found. A placeholder default is given so the firmware compiles. A placeholder never supports an equivalence claim. |

- **Time.** All times are in ms. Section 5 states t = 0 for each example. Output windows in the examples are [nominal, nominal + 2 ms] for host tests.
- **Accepted.** An input event counts only after the conditioning in §4.3.
- **Logical states.** PRESSED/RELEASED (keys), PULSE/IDLE (flowmeter line), WET/DRY (level probe), ON/OFF (outputs), ASSERTED/RELEASED (adapter-support drives). A0 maps them to pin levels: PRESSED = LOW, PULSE = LOW (a pulse start is a falling edge), WET = LOW, output ON = emulator pin HIGH (A0 §13.1, §13.4, §13.6). If the adapter changes a polarity, this contract stays the same.
- **Key names.** The *dashboard* calls `btn_index 4` "Stop" (E23). The *board-side model* here calls the same input S02 = key 5 = continuous key. The two meanings are kept apart throughout. §4.6.1 shows where they collide.

---

## 1. Endpoints (controller's perspective)

```text
 HIL side (unchanged Mega sketch + dashboard)                  | Emulator (stands in for the Aurelia)
 Dashboard -> Mega -> relay CH4 contacts ------------------------> S01 IN_G1_B1    key 1 (dose key)
                   -> relay CH8 contacts ------------------------> S02 IN_G1_B5    key 5 (continuous; dashboard "Stop")
                   -> PC817 CH1 output transistor ---------------> S03 IN_FLOW_G1  flowmeter pulses
                   -> relay CH3 contacts ------------------------> S04 IN_LP       boiler level probe
                   -> relay CH1/CH2 + 5k/150k (optional) --------> S05 IN_NTC      temperature class
                   <- D26 <- adapter opto <------------------------ S06 OUT_PM      pump
                   <- D22 <- adapter opto <------------------------ S07 OUT_EV1     G1 valve
                   <- D24 <- adapter opto <------------------------ S08 OUT_EVL     fill valve
                      relay CH4/CH8 common net <------------------- S09 DRV_BTN_COM1 (adapter support)
                      relay CH1/CH2 common net (optional) <-------- S10 DRV_NTC_EXC  (adapter support)
                                                                   EMU-LOG on the emulator's own USB serial
```

| Endpoint | Signals | Role |
|---|---|---|
| EP-IN (emulator receives) | S01, S02, S03, S04, S05 (optional) | Key presses, flowmeter pulses, level and temperature class |
| EP-OUT (emulator drives) | S06, S07, S08 | Pump, G1 valve and fill valve commands. The Mega reads them as `pm`, `ev1`, `evl`. |
| EP-AUX (adapter support) | S09, S10 | Drives the key common and the NTC excitation so the dry contacts can be read. Not a board behavior. |
| EP-LOG (diagnostic, outside the HIL path) | EMU-LOG | State, termination cause, pulse count and active parameter set. It stands in for the display and key LEDs, which have no HIL channel (01_evidence §7, last row). |

**Absent from both endpoints:**
- display, key LEDs and alarm (Mega `fault` is always `"unknown"`);
- EV2, EVHW and heater (unbound, so telemetry 0 means unbound, A0 §13.8). The emulator drives EVHW since BC-2 r2;
- G1 keys 2–4;
- RESET/ENTER/programming keys;
- mains.

### 1.1 Environment facts the emulator faces (source, not proof of the flashed image)

| ID | Fact | Source |
|---|---|---|
| ENV-01 | Each `btn_press` closes one relay for 250 ms (A0 B2: 230–270 ms at the contacts) | [ino L84, L253–259](../../hil_firmware/hil_firmware.ino) |
| ENV-02 | A repeat of the same button within its 250 ms is ignored. Different buttons overlap independently. One command line is handled per loop. | ino L98–118, L238–245 |
| ENV-03 | Brew pulses: 27 ms PULSE / 27 ms IDLE (18.52 Hz, period 54 ms). The first edge after arming is a pulse start. The telemetry write can shorten one phase to about 10 ms (A0 §13.4). | [FlowPulse L34–48, L60](../../hil_firmware/FlowPulse.h) |
| ENV-04 | Brew pulses run only while the Mega reads `pm && ev1`. Dropping either output disarms the channel until the next `set_flow1 good`. | FlowPulse L25–32; ino L271 |
| ENV-05 | Brew pulses also stop 3000 ms after the last `set_flow1` or `flow_keepalive` | FlowPulse L21–31, L59 |
| ENV-06 | Telemetry every 500 ms, sampled at frame time. `flow1_hz` and `flow1_mode` report the **generator**, not pulses accepted by the board. | ino L121–122, L277–300; FlowPulse L51–56 |
| ENV-07 | `meter_test`: 2000 ms phases for 12 s, not water-gated (pulses run even when EV1 is OFF) | FlowPulse L27, L60 |
| ENV-08 | A Mega reset tri-states every pin, so every relay releases: keys open, LP DRY, NTC open. The bootloader then runs for about 0.5 s, and `setup()` sets temperature cold, LP **DRY**, no flow (R14, R15, I-3). The Mega resets whenever the host asserts DTR (100 nF to RESET). Whether Chrome Web Serial's `open()` does so is implementation-defined (02_research §6). | ino L130–146; R14; R15 |
| ENV-09 | Dashboard G1 B1 is a 180 000 ms timed dose | [brewControl L22–27](../../hil-dashboard/src/domain/brewControl.js) |
| ENV-10 | Dashboard expects EV1+PM within 3000 ms of a start press, and EV1 OFF within 3000 ms of a Stop | brewControl L39–41; HilContext L428–463 |
| ENV-11 | Dashboard dose tick 100 ms. It sends `set_flow1 good` on the first tick after telemetry shows `ev1 && pm`, so pulses start about 0.05–0.75 s after onset. | HilContext L12, L428–433 |
| ENV-12 | Interactive Machine sends G1 B1 only if LP full, EVL off, temperature hot and the group idle. A second B1 press, or a press during refill, needs a stimulus that bypasses these checks. | brewControl L47–84; HilContext L344–347 |
| ENV-13 | **Stop is always accepted, even with no session.** Manual Stop: `btn_press g1/4` is sent **before** `set_flow1 no_flow`. Automatic Stop at `flowMs`: `no_flow` **before** Stop. | HilContext L330–335, L308–320, L446–450 |
| ENV-14 | Keepalive: **ENV-A** = `Software` source, none sent. **ENV-B** = `9f49905` / `dist` build, one per telemetry frame (≈ 500 ms). | E24; `9f49905` HilContext L270–277 |
| ENV-15 | Virtual boiler: level starts at 20 %, rises 6.6 %/s per 1 s physics tick while telemetry shows `evl = 1` and `pm = 1`, and the dashboard sends `set_lp full` at ≥ 86 %. That is about 10 s of refill. Fault `level_stuck` blocks the rise. | HilContext L10–11, L42, L48, L127–130, L273–284 |
| ENV-16 | Pump-alone check: `pm = 1` with every valve 0 for 2000 ms is logged FAIL | HilContext L14, L376–388 |
| ENV-17 | If EV1+PM appear with no dashboard session, the dashboard opens an "External" session and arms pulses. This is how raw-serial presses and a key-5 start get flow. | HilContext L398–417 |
| ENV-18 | Dashboard decisions use the last telemetry frame (up to 500 ms old) on a 100 ms tick. A command can therefore reach the board up to about 0.6 s after the board changed state. | HilContext L370–375, L466; ino L277 |
| ENV-19 | In `stopping`, if EV1 is still ON 3000 ms after the Stop, the dashboard logs FAIL and sets `valveMustClose`. No External session or pulses follow until EV1 has closed once. | HilContext L396, L402, L451–462 |

---

## 2. Logical signal table

| ID | Name | Dir. | Meaning | Logical active | Logical idle | Representation | Time units | Evidence | Unresolved |
|---|---|---|---|---|---|---|---|---|---|
| S01 | IN_G1_B1 | IN | Group 1 key 1, a dose key (real board: BTN20 pin 1 ↔ pin 5) | PRESSED | RELEASED | Level, debounced. Acts on the accepted RELEASED→PRESSED transition (P03). | ms | E09 (qualitative), E18 (user report), E02/E04/E05 (Group 1 start, key unrecorded), E22 | Press or release action; press-to-output latency; second-press effect (P17); which dose key 1 is (1 short? R04); real matrix scan drive (A0 §5) |
| S02 | IN_G1_B5 | IN | Group 1 key 5 = **continuous-coffee key** by family convention (R01). Dashboard label "Stop", `btn_index 4` (E23). Real board: BTN20 pin 1 ↔ pin 7. | PRESSED | RELEASED | As S01. Also hold time (P31). | ms | E09, E10, E22, E23, R01, R02, R03 | **BTN20 1↔7 = continuous key is inferred** (R01 §1.2); effect during a dose (P15) and in continuous (P30); hold-time functions on 04900714 (R03); **route dispute X2** (relay CH8 may close BTN20 2↔5 = G1 button 4) |
| S03 | IN_FLOW_G1 | IN | Group 1 flowmeter (DOS1), open-collector class (R08, I-1) | PULSE (line pulled to its reference) | IDLE (line pulled up) | Count of accepted pulse starts since delivery onset, plus pulse timing for the doser window | count; ms; Hz | E02, E06, E11, E12, E18, E19, E22, R07, R08 | Pulses per dose for B1 (P07: cc × K, K unknown, R05); board threshold and minimum width (P06); board pull-up ≥ ~0.85 kΩ (I-1); stall rule (P14) |
| S04 | IN_LP | IN | Boiler level probe | WET (level OK) | DRY (level low, demands refill). Also the HIL default and Mega-reset state (ENV-08). | Level, filtered (P20) | ms | E07, E08, E20 | Board filter delay; refill behavior during a delivery (P23) |
| S05 | IN_NTC (optional) | IN | Boiler temperature class | — | — | Analog classified HOT, COLD or MISSING (A0 §13.9). **Logged only in BC-1.** | ADC count; fraction of VCC | E04, E05, E08, R17 | Heater control out of scope. A MISSING probe shows `BOIL. PROBE N.C.` (R17, related) but did not block a Group 1 start (E04). |
| S06 | OUT_PM | OUT | Pump motor | ON | OFF | Level; S06 = S07 OR S08 (§4.2) | ms | E01 (OFF at ready, complete machine); E02 (ON in G1, complete machine); E20 (Plus: "pump is de-activated" at LEVEL ERROR); conflict E03/E17 | Idle reading on the HIL path (E17 `pm = 1`, possibly detector leakage, I-4, U16); onset/offset skew to EV1; run-on |
| S07 | OUT_EV1 | OUT | Group 1 solenoid valve | ON | OFF | Level | ms | E01, E02, E04, E05, E21 | **OFF edge never recorded**; latency and order versus PM |
| S08 | OUT_EVL | OUT | Boiler fill valve | ON | OFF | Level | ms | E07 (ON in the first 30 s of refill; OFF-class 155 VAC by REFILL ERROR); E08 | Refill start delay after a mid-run DRY; behavior during a delivery (P23) |
| S09 | DRV_BTN_COM1 | OUT (aux) | Common for S01/S02 sensing | ASSERTED (from `setup()`) | RELEASED during reset (tri-state, R15): no key can read PRESSED | Level | — | A0 §5 S01, §13.2 | Not a board behavior. The real board scans a 5 × 5 matrix whose drive was never measured. |
| S10 | DRV_NTC_EXC | OUT (aux, optional) | Excitation for reading S05 | ON while sampling (≥ 5 ms per sample; proposed one sample per 500 ms) | OFF | Level | ms | A0 §13.9 | Only if S05 is bound |

---

## 3. Parameter table

Defaults apply to every example unless an example states otherwise. Every value is a named constant, and EMU-LOG prints them at boot (§4.7). Rows changed in r1 are marked **(r1)**.

| ID | Name | Default | Unit | Source / evidence | Status | Notes |
|---|---|---|---|---|---|---|
| P01 | T_BOOT (start-up inhibit) | 2000 | ms from `setup()` | Inference: E07 gives REFILL ERROR ≈ 92 s after power-on; Plus L1321 gives 90 s. Manual L607: "once the auto diagnosis has been completed all the keys are activated". | proposed | Outputs OFF, inputs ignored. **(r1)** A DTR reset adds about 0.5 s of bootloader before `setup()` (R14). |
| P02 | T_KEY_DEBOUNCE | 20 | ms, press and release | A0 §13.3 (relay operate 5–10 ms, bounce ≤ 5 ms) | proposed | |
| P03 | KEY_ACT_EDGE | PRESS | — | E04 "pressed briefly" (weak) | pending (U7) | Alternative RELEASE adds ≈ 250 ms with ENV-01 |
| P04 | T_KEY_ACTION | 0 (≤ 2) | ms after acceptance | — | proposed | Real press-to-EV1 latency never measured |
| P05 | T_ONSET_SKEW (PM after EV1) | 0 | ms | E02/E04/E05 show both ON, with no timing. Related: "open EV and start PM" (02_research §3 rule 1). | pending (U8) | A negative value would mean PM first |
| P06 | T_PULSE_MIN | 2 | ms, minimum IDLE before and minimum PULSE after a pulse start | A0 §13.4. **(r1)** No primary source for the board threshold or width (02_research §4). | proposed | Highest accepted rate 250 Hz |
| P07 | DOSE_PULSES_G1B1 | **150 (placeholder)** | accepted pulses | **(r1)** Dose = DOSE_CC × K. DOSE_CC = 40 cc only if key 1 is "1 short" *and* the Plus uses the published family defaults (R04: Aurelia V, Appia II; the Plus value is unpublished, L760–762). **K unknown** (R05). With a comparable sensor's K, I-5 gives 50–95 pulses. | **pending** (U3, Q4) | Kept at 150 so every worked example stays stable, and so nobody mistakes it for a calibrated value. Host tests must also run X-A and X-D5 at **50 and 95**. The end time is first pulse + 54·(P07 − 1) + 2 ms. |
| P08 | T_DOSER_WINDOW | 3000 | ms from delivery onset | E19 (Plus); **(r1)** R07: "no pulses within the first three seconds from delivery start" (Aurelia V, Appia) | manufacturer/design intent | Not measured on 04900714 |
| P09 | DOSER_MIN_PULSES | 1 | accepted pulses within P08 | **(r1)** R07 (V wording "non invia impulsi", sends no pulses) supports 1. R06 (Digit wording "gli impulsi programmati") is ambiguous. | proposed | U17 measures it |
| P10 | DOSER_ERR_ACTION | CONTINUE | CONTINUE or STOP | E19 (Plus English). **(r1)** R06, Italian original (Aurelia II §10): "Se l'erogazione non è interrotta manualmente si arriva al blocco di tempo limite (120 sec.)". R07: on the Appia the dispensing key stays lit. | **manufacturer/design intent** (related-model Italian text; no longer awaiting translation) | Not measured (U4). STOP = outputs OFF at the window, error latched. |
| P11 | LATE_PULSES_AFTER_DOSER_ERR | IGNORE | IGNORE or COUNT | Not found (02_research §3) | pending (U5) | COUNT would let a late flow finish the dose |
| P12 | T_DELIVERY_MAX | 120 000 | ms from delivery onset | E19; **(r1)** R06: DELIVERY ERROR when 120 s is reached "without the programmed pulses", which also covers a slow delivery that never reaches its dose | manufacturer/design intent | Applies to every delivering state. For G1_CONT this is proposed (T33). |
| P13 | MAX_TIME_ACTION | OFF + LATCH | — | **(r1)** R06: "blocco di tempo limite" = cut off at the time limit; display and continuous key flash; clear with RESET or a group key | manufacturer/design intent (related) | Outputs OFF is now supported by the Italian text |
| P14 | T_FLOW_STALL | disabled | ms without an accepted pulse after P08 | **(r1)** No stall rule in any source found. R06's 120 s cap covers slow and stalled deliveries. | pending (U6) | If enabled it must exceed 100 ms, so the ENV-13 manual-Stop order cannot trigger it |
| P15 | KEY5_IN_DOSE | STOP | STOP or IGNORE | **(r1)** R01: key 5 = continuous. R02: in programming the V and Aurelia II stop the sample with the continuous key. Normal-use stop is not documented anywhere (02_research §1.3). Doser-error solution "Interrupt the delivery" (R07), key not named. | proposed, **pending** (U1b) | Governs S02 in G1_ONSET, G1_DOSE and G1_NOFLOW |
| P16 | KEY5_IN_IDLE | **START_CONTINUOUS (r1, was IGNORE)** | START_CONTINUOUS or IGNORE | **(r1)** R01: continuous-coffee key on every Nuova Simonelli 4-dose keypad found. Plus manual: per-unit "continuous delivery key" (L1093, L1163); "The continuous coffee equals one delivery" (L907). | **manufacturer/design intent** (related models plus Plus wording). BTN20 1↔7 mapping **inferred** (medium). Pending U1a. | Enables G1_CONT. Creates the environment hazard in §4.6.1. |
| P17 | KEY1_IN_DELIVERY | STOP | STOP or IGNORE | **(r1)** R02: in Plus programming, "press the coffee key you want to program again" ends the sample delivery (L766–768). Hot water and timed steam stop on a second press (02_research §1.3). L1285 is ambiguous. | proposed (same-key pattern from manufacturer text), **pending** (U2) | Applies in every delivering state. Not reachable from the Interactive Machine (ENV-12). |
| P18 | KEY_TIE_RULE | KEY5_ONLY | — | — | proposed (U14) | When S01 and S02 are accepted in the same evaluation, only S02 is processed |
| P19 | ERROR_ACK | CONSUME | CONSUME or ACK_AND_ACT | E19; **(r1)** R06/R07: clear with RESET or a group key | manufacturer/design intent (ack by a group key) + proposed (press consumed); pending (U13) | |
| P20 | T_LP_FILTER | 200 | ms stable before a level change is accepted | — | proposed (U10) | |
| P21 | T_REFILL_MAX | 90 000 | ms from refill onset | E20 (Plus 90 s); E07 ≈ 92 s from power-on (method not recorded), consistent with P01 + P21. **(r1)** The Aurelia V uses 90 s with the pump running during levelling and 180 s without (02_research §7). E07 fits the 90 s branch. | manufacturer/design intent; total matches **measured** E07 | |
| P22 | LEVEL_ERR_ACTION | HALT | — | E20: "pump is de-activated … all the functions are halted", recovered by power cycle. E07: EVL OFF-class (155 VAC) by REFILL ERROR; error recurs after restart. | manufacturer/design intent + measured (EVL, recurrence) | EV1 OFF during a delivery is inference (T36) |
| P23 | REFILL_IN_DELIVERY | ALLOW | ALLOW or SUSPEND | Not found (02_research §7) | pending (U11) | SUSPEND = EVL held OFF while EV1 is ON |
| P24 | START_IN_REFILL | ALLOW | — | E04 | measured (EV1 onset only) | |
| P25 | START_WHEN_COLD_OR_PROBE_MISSING | ALLOW (S05 is not a guard) | — | E05 (`Heating`); **(r1)** E04 with `BOIL. PROBE V.C.`, likely "N.C." (R17) | measured (EV1 onset only) | The dashboard's "hot" check is a dashboard rule (01_evidence §9 conflict 2) |
| P26 | T_OFF_SKEW / PM_RUN_ON | 0 / 0 | ms | No OFF edge recorded | pending (U8) | A run-on would break invariant I1 and needs a contract revision |
| P27 | Sampling | keys and LP ≤ 1 ms; S03 edge-timestamped or polled ≤ 0.25 ms | ms | Derived from P02, P06, ENV-03. **(r1)** On the Uno, interrupts are on D2/D3 only. Inside an ISR, `millis()` does not advance; keep the ISR to a timestamp and a flag (R16). | proposed | No accepted pulse may be lost |
| P30 | KEY5_IN_CONT **(r1, new)** | STOP | STOP or IGNORE | Same-key-again stop for continuous-type selections: R02 (programming), hot water and steam (02_research §1.3) | proposed, pending (U1c) | Governs S02 in G1_CONT |
| P31 | T_KEY_HOLD **(r1, new)** | 5000 | ms held | R03: on V-type firmware, holding the first unit's continuous key 5 s enters dose programming and ≥ 8 s restores the standard doses. The Plus enters programming through the programming and "U" keys (L731, L748). | proposed (log only) | A key held ≥ P31 logs `KEY_HOLD`. Programming is not emulated, and this branch stays outside equivalence. The Mega's 250 ms presses cannot reach it unless a relay sticks. |

---

## 4. State model

### 4.1 States

| State | Region | Meaning | EV1 | EVL | PM |
|---|---|---|---|---|---|
| BOOT | global | From reset until P01 | OFF | OFF | OFF |
| RUN | global | Normal operation; holds the two regions below | eq. | eq. | eq. |
| HALT | global | LEVEL ERROR; everything stopped until reset | OFF | OFF | OFF |
| G1_IDLE | G1 | No delivery | OFF | — | — |
| G1_ONSET | G1 | Dose delivering, inside the doser window (t − t_on < P08) | ON | — | — |
| G1_DOSE | G1 | Dose delivering, doser check passed, counting to P07 | ON | — | — |
| G1_NOFLOW | G1 | Dose delivering after DOSER ERR (P10 = CONTINUE). The count no longer ends the dose (P11). | ON | — | — |
| G1_CONT | G1 | Continuous delivery started by key 5 (P16 = START_CONTINUOUS, the default). No pulse count ends it. | ON | — | — |
| G1_ERRLATCH | G1 | Delivery error latched (or a doser error with P10 = STOP). Outputs OFF. The next G1 key press is an acknowledgement. | OFF | — | — |
| LVL_OK | level | Probe WET, no refill | — | OFF | — |
| LVL_REFILL | level | Probe DRY, refilling; refill timer running | — | ON (P23) | — |

"Delivering" means G1_ONSET, G1_DOSE, G1_NOFLOW or G1_CONT. t_on is the onset time, n the number of accepted pulses since t_on, and t_refill the refill onset.

### 4.2 Output equations and invariants

```text
EV1 = RUN and G1 in {G1_ONSET, G1_DOSE, G1_NOFLOW, G1_CONT}
EVL = RUN and LVL_REFILL and not (P23 = SUSPEND and EV1)
PM  = EV1 or EVL                      (P05 = P26 = 0)
BOOT, HALT: EV1 = EVL = PM = OFF
```

- **I1, no lone pump.** PM ON implies EV1 ON or EVL ON. This rests on E01 (all OFF at ready, complete machine) and matches ENV-16. It conflicts with E17, where the HIL path reported `pm = 1` with every valve 0. That reading is attributed to an unloaded floating pin 5, or to leakage or ripple through the detector (01_evidence §9 conflict 1; I-4, inference). BC-1 follows the loaded-machine reading and excludes PM idle from comparisons until U16.
- **I2.** Outputs are computed once per evaluation (§4.4) and written only when they change, so there are no output glitches inside an evaluation.
- **I3.** Every output change is logged with its cause (§4.6).
- **I4.** A held key produces one press event, plus one `KEY_HOLD` log at P31. A key must read RELEASED before it can produce another press, including after BOOT.
- **I5.** n counts only pulses accepted while delivering and restarts at 0 at every onset.

### 4.3 Input conditioning

- **Keys (S01, S02).**
  - Sample at least every 1 ms.
  - A key changes state after it reads the new level continuously for P02 (20 ms). Bounce restarts the timer. A closure shorter than 20 ms is ignored.
  - With ENV-01, closure at t gives PRESS at t + 20 ms, and opening at t + 250 ms gives RELEASE at t + 270 ms.
- **Flowmeter (S03).**
  - A pulse is accepted when the line enters PULSE after at least P06 (2 ms) of IDLE and then stays in PULSE for at least 2 ms. The count increments at pulse start + 2 ms.
  - A shorter excursion in either direction is a glitch and changes nothing.
  - Pulses outside delivering states are ignored (T35).
- **Level (S04).** A level change is accepted after the new level is stable for P20 (200 ms). The level reads DRY until the first stable reading.
- **Temperature (S05, optional).** Classify per A0 §13.9 and log changes. No transition uses it.

### 4.4 Evaluation order (settles simultaneous inputs)

Each loop iteration performs these steps in order:
1. Sample and condition every input.
2. Timers, in this order: refill limit (T12), delivery limit (T28), doser window (T24/T25). A pulse accepted in the same evaluation as the window closes does not count for the check.
3. Accepted pulses (T23, T26, T29).
4. Accepted level changes (T10, T11).
5. Keys: S02 before S01. If both are newly accepted in this evaluation, only S02 is processed (P18, T40).
6. Compute the outputs (§4.2), write the ones that changed, and log.

Consequences:
- HALT pre-empts everything.
- **Dose completion and an S02 press in the same evaluation:** the dose ends (C1), then S02 is an idle press and **starts a continuous delivery** (P16). EV1 and PM stay ON with no OFF write (X-G3, §4.6.1).
- Dose completion and an S01 press together: C1 is logged and a new dose starts. EV1 stays ON.
- A delivery-limit end and a key press in the same evaluation latch the error and then acknowledge it, so the press starts nothing.

### 4.5 Transition table

"Window" is the nominal time of the output change; host tests allow +2 ms. Rows changed in r1 are marked (r1).

| ID | From | Event / guard | To | Output changes | Window | Evidence | Status |
|---|---|---|---|---|---|---|---|
| T01 | any | reset, power-on or brown-out | BOOT | EV1, EVL, PM OFF from the first instruction (written before the pins become outputs). S09 ASSERTED, S10 OFF. | OFF through reset and bootloader (pins tri-state, R15; LED side dark, A0 §9) | E01; A0 §13.6; R15 | proposed (board power-on timing unmeasured) |
| T02 | BOOT | any key or pulse | BOOT | none (ignored) | 0 ≤ t < P01 | manual L607 | manufacturer/design intent (duration proposed) |
| T03 | BOOT | t ≥ P01 and S04 WET | RUN: G1_IDLE, LVL_OK | none | t = P01 | E08 (probe grounded at power-on: `Heating`, no refill error in 2 min) | measured outcome; timing proposed |
| T04 | BOOT | t ≥ P01 and S04 DRY | RUN: G1_IDLE, LVL_REFILL; t_refill := P01 | EVL ON, PM ON | t = P01 | E07 (EVL 234.4 VAC in the first 30 s); E20 (Plus: pump de-activated at LEVEL ERROR, so running before it) | EVL measured (untimed); PM manufacturer/design intent; timing proposed |
| T10 | LVL_OK | S04 DRY accepted | LVL_REFILL; t_refill := now | EVL ON (unless SUSPEND applies); PM ON | at acceptance | Doc 14 L251–262 "expected"; doc 15 L233–237 | manufacturer/design intent (mid-run drop not observed); timing proposed |
| T11 | LVL_REFILL | S04 WET accepted | LVL_OK | EVL OFF; PM OFF unless EV1 ON | at acceptance | Doc 14 L251–262; doc 15 L239–243 | manufacturer/design intent |
| T12 | LVL_REFILL | now − t_refill ≥ P21 | HALT | EV1, EVL, PM OFF. Log LEVEL_ERR. | t_refill + 90 000 | E07 (≈ 92 s after power-on, recurs after restart; EVL OFF-class by then); E20; 02_research §7 | Total time measured (method not recorded); rule manufacturer/design intent; EV1 part proposed (T36) |
| T13 | HALT | any input | HALT | none | until reset | E20 (turn the machine off and on); E07 | manufacturer/design intent + measured recurrence |
| T20 | G1_IDLE (in RUN) | S01 PRESS accepted | G1_ONSET; t_on := now; n := 0 | EV1 ON, PM ON (P05 = 0). EVL unchanged except SUSPEND. | at acceptance (+P04) | E02 (complete machine: EV1 236 VAC, PM 236.1 VAC); E04/E05 (EV1 ON); E09; E18; E21 (L643) | **measured** outcome (key 1 per E09/E18; untimed); latency and order proposed |
| T21 | G1_IDLE, LVL_REFILL | as T20 | G1_ONSET | EV1 ON; PM already ON; EVL per P23 | as T20 | E04 | measured (EV1 onset during refill); EVL during delivery pending |
| T22 (r1) | G1_IDLE, S05 COLD or MISSING | as T20 | G1_ONSET | as T20 | as T20 | E05 (`Heating`); E04 (probe message shown, R17) | measured (onset) |
| T23 | G1_ONSET, G1_DOSE, G1_CONT | pulse accepted | same; n := n + 1 | none | — | E02 ("counting 1, 2, 3") | manufacturer/design intent |
| T24 | G1_ONSET | now − t_on ≥ P08 and n ≥ P09 | G1_DOSE | none. Log DOSER_OK n. | t_on + 3000 | E19; R07 | manufacturer/design intent |
| T25 (r1) | G1_ONSET | now − t_on ≥ P08 and n < P09 | P10 = CONTINUE: G1_NOFLOW. P10 = STOP: G1_ERRLATCH. | CONTINUE: none (log DOSER_ERR). STOP: EV1 OFF, PM OFF unless EVL. | t_on + 3000 | E04, E05, E18 (DOSER ERR seen, output timing unrecorded); E19; R06; R07 | Error occurrence **measured** (untimed). 3 s and CONTINUE: manufacturer/design intent (related Italian text), not measured; U4. |
| T26 | G1_ONSET, G1_DOSE | n reaches P07 | G1_IDLE | EV1 OFF; PM OFF unless EVL ON. Log DOSE_DONE n. | start of pulse P07 + P06 | E21; E02; R06 ("programmed pulses") | manufacturer/design intent; count **pending**. **Controller-initiated.** |
| T27 | G1_DOSE | no accepted pulse for P14 (disabled by default) | per P10 | per P10 | last pulse + P14 | none found | pending (U6) |
| T28 (r1) | any delivering state | now − t_on ≥ P12 | G1_ERRLATCH | EV1 OFF; PM OFF unless EVL. Log DLV_ERR n. | t_on + 120 000 | E19; R06 (cut-off at 120 s without the programmed pulses, including slow deliveries) | manufacturer/design intent for doses; **proposed for G1_CONT**. **Controller-initiated.** |
| T29 | G1_NOFLOW | pulse accepted | G1_NOFLOW (P11 = IGNORE) | none | — | — | pending (U5) |
| T30 (r1) | G1_ONSET, G1_DOSE, G1_NOFLOW | S02 PRESS accepted, P15 = STOP | G1_IDLE | EV1 OFF; PM OFF unless EVL. Clears the doser-error flag. Log STOP_B5 n. | at acceptance | No board-side record (01_evidence §5 row a); R01; R02 (programming only) | proposed, **pending** (U1b). **Board-side: key 5 halts a dose. Dashboard-side: "Stop".** |
| T30c (r1, new) | G1_CONT | S02 PRESS accepted, P30 = STOP | G1_IDLE | EV1 OFF; PM OFF unless EVL. Log STOP_B5 mode=CONT n. | at acceptance | Same-key-again pattern (R02; hot water and steam, 02_research §1.3) | proposed, pending (U1c) |
| T31 | any delivering state | S01 PRESS accepted | P17 = STOP: G1_IDLE. IGNORE: no change. | STOP: as T30, log STOP_B1 n | at acceptance | R02 (Plus programming: the same coffee key ends the sample); L1285 (ambiguous) | proposed, **pending** (U2). Not reachable from the Interactive Machine. |
| T32 (r1) | G1_IDLE | S02 PRESS accepted | **P16 = START_CONTINUOUS (default): G1_CONT**, t_on := now, n := 0. IGNORE: no change. | EV1 ON, PM ON. Log `KEY k=B5 act=START_CONT`. | at acceptance | R01; Plus L907, L1093, L1163 | **manufacturer/design intent** (related models; BTN20 mapping inferred); pending (U1a) |
| T33 (r1) | G1_CONT | — | The doser window applies (T24/T25), but only to log DOSER_OK or DOSER_ERR; outputs are unchanged under either P10 value. Pulses count for the log only. Ends by T30c, T31, T28 or T36. | — | — | R07 (doser error on related models) | proposed |
| T34 (r1) | G1_ERRLATCH | S01 or S02 PRESS accepted | G1_IDLE | none: the press is consumed (P19). Log ACK. **A dashboard Stop here starts nothing.** | at acceptance | E19; R06/R07 (clear with RESET or a group key) | manufacturer/design intent (ack) + proposed (consume) |
| T35 | BOOT, HALT, G1_IDLE, G1_ERRLATCH | pulse | same | none (ignored, including ENV-07 `meter_test` at idle) | — | — | proposed |
| T36 | RUN with a delivering state | T12 fires | HALT | EV1 OFF together with EVL and PM | t_refill + 90 000 | E20 ("all the functions are halted") | proposed (inference) |
| T37 | delivering, LVL_OK | S04 DRY accepted | LVL_REFILL (G1 unchanged) | P23 = ALLOW: EVL ON (PM already ON). SUSPEND: EVL deferred until EV1 OFF. | at acceptance | not found | pending (U11) |
| T38 | delivering, LVL_REFILL | delivery ends (T26, T28, T30, T30c, T31) | G1_IDLE or G1_ERRLATCH | EV1 OFF; **PM stays ON**; EVL stays ON (with SUSPEND, EVL turns ON now) | as the ending transition | Doc 14 L262: PM OFF "unless another function needs the pump" | manufacturer/design intent (shared pump) |
| T39 | BOOT → RUN | S01 or S02 already PRESSED (debounced) at t = P01 | no key event until that key has been RELEASED | none | — | — | proposed (I4) |
| T40 | RUN | S01 and S02 both newly accepted in one evaluation | S02 only (P18) | per T30, T30c or T32 | at acceptance | — | proposed (U14) |
| T41 | RUN or HALT | emulator reset (USB serial opened, A0 §13.7, R14; power loss) | BOOT via T01 | all OFF. Level re-evaluated at P01. Log cause X3 on the next boot banner. | — | A0 §9, §13.7; R14 | proposed |
| T42 (r1, new) | any | S01 or S02 held PRESSED ≥ P31 | same | none. Log `KEY_HOLD k=`. | press + 5000 | R03 (V-type firmware: 5 s enters programming) | proposed (programming not emulated; outside equivalence) |

### 4.6 Who ends a delivery: dashboard Stop versus the controller

| Cause code | Who decides | Trigger | Transition | Board evidence | What the dashboard shows |
|---|---|---|---|---|---|
| **C1** DOSE_DONE | controller | n = P07 | T26 | Manual only (E21, R06); never observed | EV1/PM drop while `flowing`, logged as "Board stopped delivery" PASS |
| **C2** DLV_ERR | controller | 120 s limit | T28 | Manual only (E19, R06); never observed | Same as C1 at ≈ 120 s, also PASS. Telemetry cannot tell C1 from C2 except by duration. |
| **C3** DOSER_STOP | controller | doser window with P10 = STOP (alternative) | T25 | Never observed; contradicts R06 | Board stop at ≈ 3 s (needs_review if pulses were suppressed) |
| **C4** LEVEL_ERR | controller | refill 90 s | T12 / T36 | E07 (EVL) and E20 | EV1, EVL and PM drop in the same frame |
| **X1** STOP_B5 | dashboard "Stop" = board key 5 | S02 press during a dose or a continuous delivery | T30 / T30c | None | `stopping` phase; PASS if EV1 is OFF within 3 s |
| **X2** STOP_B1 | external (second S01 press) | repress | T31 | None | Not reachable from the Interactive Machine |
| **X3** RESET | power or reset | emulator reset | T41 | — | Dashboard sees every output drop |

Rules:
- EMU-LOG records the cause code at every delivery end. The Mega telemetry and the dashboard cannot record a cause; they only see that EV1 turned OFF.
- The dashboard's automatic Stop for G1 B1 at 180 s (ENV-09, ENV-13) is reached only if the delivery is still running at 180 s. T28 makes that impossible under the defaults.
- On a manual Stop the dashboard sends Stop and then `no_flow` (ENV-13). Pulses therefore end 0–20 ms **before** S02 is accepted. This is not a flow stall, and P14 must not treat it as one.
- No row in this table may support an equivalence claim. 01_evidence §5 records no board-side end of delivery at all.

#### 4.6.1 Environment hazard: a dashboard "Stop" that reaches an idle group starts a delivery

The dashboard treats `btn_index 4` as a stop that is "always accepted" (brewControl L18; ENV-13). Under P16 = START_CONTINUOUS, which is the manufacturer convention for key 5 (R01), the board side treats the same closure in G1_IDLE as **start continuous delivery** (T32). The two meanings agree only while a delivery is running. Three paths deliver a Stop to an idle group:

| Path | How it happens | Emulator result | Dashboard reaction |
|---|---|---|---|
| H1 | Operator presses Stop while G1 is idle (no session) | G1_CONT: EV1 ON, PM ON at press + 20 ms | No session, so ENV-17 opens an External session and arms pulses. Delivery with flow until a second Stop (T30c) or 120 s (T28). |
| H2 | A Stop, manual or automatic, sent within about **0.6 s after a board-initiated end** (C1, C2, C4 → idle). The dashboard still acts on the last frame (ENV-18). | G1_CONT, as H1 | Dashboard is in `stopping`. EV1 stays ON, so after 3 s it logs FAIL "EV1 still open" and sets `valveMustClose`. No pulses are armed (ENV-19), DOSER_ERR at 3 s, and the delivery runs to the 120 s cut-off, latching an error. |
| H3 | The Stop is accepted in the **same evaluation** as dose completion (§4.4) | DOSE_DONE, then G1_CONT. EV1 never turns OFF. | As H2, except no frame ever shows EV1 OFF |

- **Reachability for G1 B1.** The 180 s automatic Stop can race a board end only if the board's 120 s cut-off does not exist on 04900714, which U4 tests. A manual Stop pressed just after a board end races at any time. Timed dashboard buttons outside this slice (g1 index 1/2: 8 s, 12 s) can race a board dose end directly.
- **Not a hazard in G1_ERRLATCH.** A Stop there is consumed as an acknowledgement (T34).
- **On the real machine,** if U1a confirms the continuous key, H1–H3 give up to 120 s of unintended water flow from Group 1.
- **Not addressed here.** Dashboard mitigations belong to the dashboard owner. Options for the orchestrator: send key 5 only while the latest frame (< 0.6 s old) shows EV1 ON, or relabel `btn_index 4`. This contract only models the board side.
- **Host tests:** X-I1 (H1), X-I2 (H2) and X-G3 (H3).

### 4.7 EMU-LOG content (the firmware agent owns the format)

One ASCII line per event: `<emulator ms> <EVENT> [key=value …]`. The boot banner prints `BC-1r1`, the build ID and every parameter P01–P31.

Events:
- **Start-up and level:** `BOOT`, `RUN lp=WET` or `lp=DRY`, `REFILL_ON`, `REFILL_OFF`, `LEVEL_ERR`
- **Keys:** `KEY k=B1 act=START`, `KEY k=B1 act=STOP`, `KEY k=B5 act=START_CONT`, `KEY k=B5 act=STOP`, `KEY k=B5 act=IGNORE`, `KEY act=ACK`, `KEY_HOLD k=`
- **Delivery:** `DLV_ON mode=DOSE` or `mode=CONT`, `DOSER_OK n=`, `DOSER_ERR n=`, `DOSE_DONE n=`, `STOP_B5 n=`, `STOP_B1 n=`, `DLV_ERR n=`
- **Outputs:** `OUT pm= ev1= evl=`

Pulse logging, if any, is rate-limited, because the Uno has 2 KB of RAM (A0 §3). Open the log port **before** a run starts. Opening it mid-run resets the Uno and invalidates the run (A0 §13.7, R14).

---

## 5. Worked input/output examples (host tests)

**Notation.** `PT(t0, T, k1..k2)` means pulse k starts at t0 + T·(k − 1) for k = k1 … k2. Each PULSE phase lasts T/2 and IDLE the rest. 18.52 Hz gives T = 54 ms; 9.26 Hz gives T = 108 ms. The kth pulse is accepted at its start + 2 ms. Unless stated, t = 0 is an instant in RUN, G1_IDLE, LVL_OK with S04 WET, uptime above P01, and default parameters (P07 = 150, P16 = START_CONTINUOUS).

The 400 ms pulse start stands in for ENV-11, where the dashboard arms pulses after the next telemetry frame. Host tests must also pass with the first pulse anywhere in 50–2900 ms; only the doser window depends on it.

### X-A Normal G1 B1 dose ending by pulse count (ENV-B, keepalive running)

| t (ms) | Stimulus | Expected outputs and state | EMU-LOG |
|---|---|---|---|
| 0 | S01 PRESSED | — | |
| 20 | (debounce done) | **EV1 ON, PM ON**; G1_ONSET; t_on = 20 | `KEY k=B1 act=START`, `DLV_ON mode=DOSE` |
| 250 / 270 | S01 RELEASED / release accepted | no change | |
| 400 … | `PT(400, 54, 1..150)` | n counts; pulse 1 accepted at 402 | |
| 3020 | (doser window) | G1_DOSE; outputs unchanged | `DOSER_OK n=49` (pulse starts up to 3017) |
| 8446 | pulse 150 starts | — | |
| **8448** | (pulse 150 accepted) | **EV1 OFF, PM OFF**; G1_IDLE | `DOSE_DONE n=150` (cause C1) |
| ≈ 8448–8470 | Mega disarms (ENV-04); S03 returns IDLE | no change | |
| 8500, 8554 | two extra pulses (test injection) | no change (T35) | |

The dashboard sees EV1 OFF in the next frame and logs "Board stopped delivery after ≈ 8 s" PASS.

**Required variants:**
- **P07 = 50:** DOSE_DONE at 400 + 54·49 + 2 = **3048**. This falls after the doser window; `DOSER_OK n=49` at 3020.
- **P07 = 95:** DOSE_DONE at 400 + 54·94 + 2 = **5478**.

### X-B No pulses: doser error, 120 s cut-off, acknowledgement

| t (ms) | Stimulus | Expected | EMU-LOG |
|---|---|---|---|
| 0 | S01 PRESSED (released 250) | — | |
| 20 | — | EV1 ON, PM ON | `DLV_ON mode=DOSE` |
| 3020 | no pulse so far | G1_NOFLOW; **outputs unchanged** (P10 = CONTINUE, R06) | `DOSER_ERR n=0` |
| 120 020 | — | **EV1 OFF, PM OFF**; G1_ERRLATCH | `DLV_ERR n=0` (cause C2) |
| 125 000 | S02 PRESSED (dashboard Stop) | 125 020: **no output change**, press consumed (T34). G1_IDLE. | `KEY act=ACK` |
| 130 000 | S01 PRESSED | 130 020: EV1 ON, PM ON | `DLV_ON mode=DOSE` |

- **Alternative P10 = STOP:** EV1 OFF and PM OFF at 3020, G1_ERRLATCH, cause C3.
- **Dashboard** with fault `no_flow_g1`: logs "Board stopped delivery after ≈ 120 s", needs_review.
- **Alternative P11 = COUNT,** late pulses `PT(5000, 54, 1..150)`: DOSE_DONE at 5000 + 8046 + 2 = 13 048.

### X-C Stop (S02) mid-dose, as the dashboard sends it

| t (ms) | Stimulus | Expected | EMU-LOG |
|---|---|---|---|
| 0 | S01 PRESSED | 20: EV1 ON, PM ON | `DLV_ON mode=DOSE` |
| 400 | `PT(400, 54, 1..86)` (pulse 86 starts at 4990) | counting | 3020 `DOSER_OK n=49` |
| 5000 | S02 PRESSED (dashboard Stop, ENV-13) | — | |
| 5005 | pulses end (`no_flow` processed); S03 IDLE | no change (P14 disabled) | |
| **5020** | — | **EV1 OFF, PM OFF**; G1_IDLE | `KEY k=B5 act=STOP`, `STOP_B5 n=86` (cause X1) |
| 5250 / 5270 | S02 released / accepted | no change | |

With P15 = IGNORE there is no change at 5020, and DOSE_DONE never comes, because pulses ended at 5005. The delivery then runs to 120 020 (DLV_ERR, n = 86).

### X-D Changed input sequences: the end follows the pulse count, not elapsed time

**D1. Pulses start, then stop mid-dose.** This reproduces ENV-A, where Software never sends a keepalive.

| t (ms) | Stimulus | Expected | EMU-LOG |
|---|---|---|---|
| 0 | S01 PRESSED | 20: EV1 ON, PM ON | `DLV_ON mode=DOSE` |
| 400 | `PT(400, 54, 1..56)` (last start 3370; Mega disarms at ≈ 3400, ENV-05) | counting | 3020 `DOSER_OK n=49` |
| 3400 – 120 019 | no pulses | **outputs stay ON** (no stall rule, P14; R06) | |
| **120 020** | — | EV1 OFF, PM OFF; G1_ERRLATCH | `DLV_ERR n=56` (cause C2) |

If P14 is enabled with value X (pending), the outputs follow P10 at the last pulse + 2 + X ms.

**D2. Gap in the flow, testing volumetric behavior.** On the bench this needs `set_flow1 no_flow`, then `good`, during a delivery (Dashboard page or serial script).

| t (ms) | Stimulus | Expected |
|---|---|---|
| 0 / 20 | S01 PRESSED / accepted | EV1 ON, PM ON |
| 400 | `PT(400, 54, 1..60)` (last start 3586) | counting; 3020 `DOSER_OK n=49` |
| 3640 – 8639 | 5000 ms with no pulses | outputs stay ON |
| 8640 | `PT(8640, 54, 61..150)` (pulse 150 starts at 13 446) | counting resumes |
| **13 448** | — | EV1 OFF, PM OFF, `DOSE_DONE n=150` |

The end is exactly X-A + 5000 ms (8448 → 13 448), with the same n. That is the volumetric signature. A timed controller would end at the same time in X-A and D2.

**D3. Half rate, 9.26 Hz.** Host test only; the Mega has no 9.26 Hz mode.

`PT(400, 108, 1..150)`: 3020 `DOSER_OK n=25`. Pulse 150 starts at 16 492, so **EV1 OFF and PM OFF at 16 494**. Onset-to-end is 16 474 ms against 8428 ms in X-A, a ratio of 1.95. (It is not exactly 2 because of the fixed 380 ms before the first pulse.)

**D4. Glitch rejection.** Run X-A with two injected glitches:
- a 1 ms PULSE glitch at 1030–1031, inside the IDLE phase after pulse 12 (1021–1048). It lasts under 2 ms, so it is rejected. The line is then IDLE for 17 ms, so pulse 13 at 1048 still counts.
- a 1 ms IDLE glitch at 1060–1061, inside pulse 13's PULSE phase (1048–1075). The return to PULSE at 1061 follows only 1 ms of IDLE, so it is not a new pulse start.

Expected: neither glitch counts. `DOSER_OK n=49` and `DOSE_DONE n=150` at 8448, both unchanged.

**D5 (r1). Same truncated input, different dose size.** Feed D1's ENV-A input, `PT(400, 54, 1..56)`, with three dose sizes:

| P07 | Expected |
|---|---|
| 50 | `DOSE_DONE n=50` at 3048 (C1). The truncation does not matter. |
| 56 | `DOSE_DONE n=56` at 3372 (pulse 56 starts at 3370) |
| 95 or 150 | No completion; `DLV_ERR n=56` at 120 020 (C2) |

On the ENV-A dashboard, the delivery ends after about 3 s or after 120 s depending only on whether P07 ≤ 56. The research range of 50–95 pulses (I-5) straddles that boundary.

**D6 (r1). Minimum-pulse doser check** (bench version: 02_research §3 test 2). Input `PT(400, 54, 1..1)`, a single pulse.
- P09 = 1: `DOSER_OK n=1` at 3020, no completion, `DLV_ERR n=1` at 120 020.
- P09 = 2: `DOSER_ERR n=1` at 3020, outputs unchanged (CONTINUE), `DLV_ERR` at 120 020.

The two settings differ only in the log and display. On the real board that means the DOSER ERR message on video (U17).

### X-E G1 B1 while the level probe is dry or a refill is running

**E1. Press during refill (P23 = ALLOW).** The Interactive Machine refuses this press (ENV-12), so a bench run needs a raw `btn_press`.

| t (ms) | Stimulus | Expected | EMU-LOG |
|---|---|---|---|
| 0 | S04 DRY | — | |
| 200 | — | **EVL ON, PM ON**; LVL_REFILL, t_refill = 200 | `REFILL_ON` |
| 2000 | S01 PRESSED | — | |
| 2020 | — | **EV1 ON**; PM stays ON (no edge); EVL stays ON | `DLV_ON mode=DOSE` |
| 2400 | `PT(2400, 54, 1..150)` | 5020 `DOSER_OK n=49` | |
| **10 448** | — | **EV1 OFF; PM stays ON**; EVL ON | `DOSE_DONE n=150` |
| 12 000 | S04 WET | — | |
| **12 200** | — | **EVL OFF, PM OFF**; LVL_OK | `REFILL_OFF` |

- **With P23 = SUSPEND:** EVL OFF at 2020 and ON again at 10 448. PM stays ON from 200 to 12 200.
- **E2, the probe dries during a dose:** run X-A with S04 DRY at 4000. EVL turns ON at 4200, with PM already ON. At 8448 EV1 turns OFF and **PM stays ON**. S04 WET at t_w gives EVL OFF and PM OFF at t_w + 200.
- **E3, level error during a delivery** (dashboard fault `level_stuck` keeps the probe dry):
  1. S04 DRY at 0 → `REFILL_ON` at 200.
  2. S01 at 85 000 → EV1 ON at 85 020.
  3. Pulses `PT(85400, 54, …)` → `DOSER_OK n=49` at 88 020.
  4. **90 200: HALT. EV1, EVL and PM all OFF**, `LEVEL_ERR`, n = 89.
  5. S01 at 95 000 and S04 WET at 96 000 change nothing (T13). Only a reset recovers.

### X-F Start-up (t = 0 is `setup()` entry)

| Case | Stimulus | Expected |
|---|---|---|
| F1 probe dry | S04 DRY throughout | 0–2000: all OFF. **2000: EVL ON, PM ON** (`RUN lp=DRY`, `REFILL_ON`). **92 000: EVL OFF, PM OFF, HALT** (`LEVEL_ERR`). Compare E07: ≈ 92 s after power-on. |
| F2 probe wet | S04 WET throughout | 2000: `RUN lp=WET`; all outputs stay OFF through 122 000 (compare E08: no refill error after 2 min) |
| F3 keys during boot (S04 WET) | S01 pressed 1000–1250; S01 pressed 1900–2150; S01 pressed at 2500 | First press ignored (BOOT, T02). Second press: accepted at 1920 inside BOOT and still held at 2000, so no event (T39). Third: EV1 ON and PM ON at 2520. |
| F4 Mega reset while the emulator is in RUN, LVL_OK | At 0: S04 DRY, keys released (ENV-08). Telemetry resumes after the Mega boots. The dashboard (lp `low`) sees `evl = pm = 1`, and its virtual boiler sends `set_lp full` about 10 s later (ENV-15), so S04 is WET at ≈ 12 000. | 200: EVL ON, PM ON. ≈ 12 200: EVL OFF, PM OFF. If the dashboard still believes lp is `full` (a reconnect without reload), it never re-sends `full`, and the emulator reaches LEVEL_ERR at 90 200. That is correct behavior and an environment hazard. |

### X-G Simultaneous inputs

| Case | Stimulus | Expected |
|---|---|---|
| G1 (r1) | G1_IDLE: S01 and S02 close together at 0 | Both accepted at 20 in one evaluation; only S02 is processed (T40). **EV1 ON, PM ON at 20, G1_CONT** (`KEY k=B5 act=START_CONT`). With P16 = IGNORE: no change. |
| G2 | S01 closes at 0, S02 at 3 | 20: EV1 ON and PM ON (dose); 23: EV1 OFF and PM OFF (`STOP_B5 n=0`). The 3 ms ON pulse is the proposed time-ordered behavior (U14). |
| G3 (r1) | X-A, with S02 closing at 8428 so it is accepted at 8448 together with pulse 150 (path H3) | `DOSE_DONE n=150` (C1), then `KEY k=B5 act=START_CONT`, `DLV_ON mode=CONT`. **EV1 and PM stay ON with no OFF write.** Continuous delivery ends only by T30c, T31 or T28 (128 468). With P16 = IGNORE: outputs OFF at 8448. |
| G4 | X-A, with S01 accepted at 8448 together with pulse 150 | `DOSE_DONE n=150`, then `DLV_ON mode=DOSE` with a new t_on = 8448. EV1 and PM stay ON. |
| G5 | E1, with S04 WET accepted at 10 448 together with pulse 150 | EV1 OFF, EVL OFF and PM OFF in one write |

### X-H Second press of S01 during a delivery

X-A with S01 pressed again at 5000. With P17 = STOP: **EV1 OFF and PM OFF at 5020**, `STOP_B1 n=86` (cause X2). With P17 = IGNORE: no change, and DOSE_DONE at 8448 as in X-A. The Mega accepts this press because it comes after the first 250 ms press ended (ENV-02). The Interactive Machine never sends it (ENV-12).

### X-I (r1) Dashboard "Stop" reaching an idle group (§4.6.1)

**I1. Stop pressed while idle (path H1), ENV-B.**

| t (ms) | Stimulus | Expected | EMU-LOG |
|---|---|---|---|
| 0 | S02 PRESSED (dashboard Stop, no session), released at 250 | — | |
| **20** | — | **EV1 ON, PM ON**; G1_CONT, t_on = 20 | `KEY k=B5 act=START_CONT`, `DLV_ON mode=CONT` |
| 400 … | `PT(400, 54, 1..)`: the dashboard opens an External session and arms pulses (ENV-17) | no completion (continuous) | 3020 `DOSER_OK n=49` |
| 10 000 | S02 PRESSED (second Stop) | — | |
| **10 020** | — | **EV1 OFF, PM OFF**; G1_IDLE | `STOP_B5 mode=CONT n=179` (pulse 179 starts at 10 012) |

- **No second Stop:** EV1 OFF and PM OFF at **120 020**, `DLV_ERR`, G1_ERRLATCH (T28, proposed for continuous). A Stop after that is consumed (T34).
- **P16 = IGNORE:** no output change at any time.

**I2. Stop racing a board-initiated end (path H2).** Run X-A to `DOSE_DONE n=150` at 8448 (EV1 OFF). The dashboard still holds a frame with `ev1 = 1` and sends Stop: `no_flow` first if automatic, Stop first if manual. S02 closes at 8448 + δ.

| t (ms) | Stimulus | Expected | EMU-LOG |
|---|---|---|---|
| 8448 | — | EV1 OFF, PM OFF | `DOSE_DONE n=150` |
| 8700 (δ = 252) | S02 PRESSED; no pulses follow (the Mega disarmed at 8448; the dashboard is in `stopping`, ENV-19) | — | |
| **8720** | — | **EV1 ON, PM ON**; G1_CONT, t_on = 8720 | `KEY k=B5 act=START_CONT` |
| 11 720 | no pulses | outputs unchanged | `DOSER_ERR n=0` |
| **128 720** | — | **EV1 OFF, PM OFF**; G1_ERRLATCH | `DLV_ERR n=0` |

- **Repeat with δ ∈ {1, 100, 300, 600} ms.** The expected result is the same, shifted by δ. When δ is small enough for acceptance to fall in the same evaluation as pulse 150 (closure at 8428), the result is X-G3.
- **P16 = IGNORE:** outputs stay OFF from 8448.
- **Dashboard expectation:** FAIL "EV1 still open 3 s later" at about 11.7 s, then telemetry `ev1 = 1` until about 128.7 s.

---

## 6. Validation: expected sequences and tolerances, declared before validation

### 6.1 What each channel can resolve

| Channel | Resolution | Can validate | Cannot validate |
|---|---|---|---|
| HIL telemetry (`t_ms` Mega uptime, 500 ms frames) | An edge shows in the first frame after it, 0–500 ms late, plus ≤ 20 ms loop/write jitter | Output states that last at least one frame; order of changes at least one frame apart; durations of about 1 s or more | Press-to-output latency; EV1/PM skew; press versus release action (250 ms); pulse count; doser window under CONTINUE (no output change); anything shorter than one frame, which can be missed entirely. `flow1_hz` and `flow1_mode` show the generator, not acceptance (ENV-06). |
| Logic analyser ≥ 10 kS/s on Mega D30, D34, D4, D5, D22, D24, D26, referenced to Mega GND | ≤ 0.1 ms | Order, latency, skew, pulse count (D5 pulse starts between D22 ON and OFF) | Display messages. In real-board runs D22/D24/D26 include the AC-detector delay and possible ripple (I-4), which emulator runs bypass (A0 §7). |
| AC ground truth: Aurelia outputs pin 1, 5, 6 vs machine Neutral, rated isolated probe with dummy load | one 50 Hz half-cycle (10 ms) | Real-board edges free of detector artefacts | — |
| Phone video, 30 fps, with a sync marker | 33 ms plus unknown display refresh | DOSER ERR, DELIVERY ERROR, REFILL ERROR times; key-LED states (running, flashing continuous key, R06/R07) | Output states |
| EMU-LOG (emulator runs only, 1 ms) | 1 ms | Self-consistency: cause codes, n, parameter set | Comparison with the real board, which has no log |

Use the **same HIL-side probe points** (Mega pins, referenced to Mega GND) in real and emulator runs. Do not join emulator GND to Mega GND through an analyser ground (A0 §4). Record the dashboard build, ENV-A or ENV-B, in both modes; comparisons need the same build.

### 6.2 Declared tolerances (emulator compared with the real-board reference)

The 1 % clock allowance covers an unknown board timebase and the Uno resonator (typically ≤ 0.5 % [T]).

| # | Quantity | Channel | Tolerance | Basis |
|---|---|---|---|---|
| V1 | Order of EV1/PM/EVL edges | analyser | Identical order; edges ≤ 1 ms apart count as one step | 0.1 ms resolution |
| V2 | Key closure → EV1 ON | analyser (D30 or D34 → D22) | Within 10 ms, plus 20 ms when the real-run edge comes from the detector rather than AC ground truth | Relay timing 5–10 ms; one mains cycle |
| V3 | EV1–PM onset/offset skew | AC ground truth | Within 10 ms | 50 Hz half-cycle |
| V4 | Pulses at dose end | analyser (D5 pulse starts between D22 ON and OFF) | N_emu = N_ref ± 1 | One edge may fall inside the ≤ 4 ms decision window or the opto delay |
| V5 | Onset → DOSER ERR | video | 3.0 s ± 0.2 s | 30 fps plus display refresh |
| V6 | Onset → end at the limit | analyser / telemetry | 120 s ± (1 % + 20 ms) / ± (1 % + 0.55 s), i.e. ± 1.2 s / ± 1.75 s | Clock plus quantization |
| V7 | Refill onset → LEVEL ERROR | telemetry `evl` + video | 90 s ± (1 % + 0.55 s); power-on → error 92 s ± 3 s until a timed capture replaces E07's unrecorded method | E07 |
| V8 | S02 closure → EV1 OFF (or ON when idle) | analyser | Within 10 ms, plus 20 ms when the edge comes from the detector | As V2 |
| V9 | Any duration between two telemetry-observed edges | telemetry | ± 0.55 s | Two independent 0–500 ms quantizations plus ≤ 20 ms jitter |
| V10 | Response to a dashboard command | telemetry | New state in the first frame whose `t_ms` is ≥ command + 25 ms; allow ± 50 ms after fitting the clock offset between dashboard and Mega | The command time is a dashboard `Date.now()`, telemetry is Mega `t_ms` |
| V11 | Pulse-running duration (first frame with `flow1_hz > 0` → first frame with `ev1 = 0`) | telemetry | (N − 1)·54 ms ± 0.55 s. With N = 150 this is 8.05 s ± 0.55 s, so telemetry cannot resolve N better than ± 11 pulses. | V9 |
| V12 | "No change" outcomes (key 5 ignored, repress ignored) | telemetry | No change for at least 6 consecutive frames (3 s) | Frame period |

**Repeatability.** No reference runs exist yet, so the board's spread is unknown, and the values above are resolution-based minimums. After development runs 01–03 of each scenario (01_evidence §2.3), the first revision that uses them (**BC-1 r2 or later**) may widen a tolerance to *resolution tolerance + half the development-run range*. That revision must be frozen **before** runs 04–13, `CAP-1123-B` or `CAP-1123-C` are opened, and it must list the development runs it used. r1 changed no tolerance.

### 6.3 Expected event sequences per capture scenario

Each row gives the expected emulator sequence under the defaults, then whether the reference behavior is **eligible** for an equivalence claim.

| Scenario (01_evidence §2.3) | Expected emulator sequence | Telemetry expectation | Eligible elements |
|---|---|---|---|
| G1B1-NORM (needs DOS1 acceptance, 9-B.2) | DLV_ON → DOSER_OK at 3 s → DOSE_DONE at n = P07 (C1) | Frame k: `ev1 = pm = 1`, `flow1_mode = no_flow`. Frame k + 1 (ENV-11): `good`, `flow1_hz = 18.52`. … Frame m: `ev1 = pm = 0`, `no_flow`, 0 Hz (V11). ENV-A: pulses stop after ≈ 3 s, and frame m comes at ≈ 120 s (V6) unless P07 ≤ 56 (X-D5). | Onset only (E02). End time, cause and count are **not eligible**. |
| G1B1-NOFLOW | DLV_ON → DOSER_ERR 3 s (log only) → DLV_ERR 120 s (C2) | `ev1 = 1` from frame k to frame m, t_m − t_k = 120 s (V6) | Onset; DOSER ERR occurrence on video (E04, E05, E18). 3 s timing and 120 s end not eligible (manufacturer intent only). |
| G1B1-STOP (key 5 at ≈ 5 s) | STOP_B5 20–22 ms after closure (X1) | `ev1 = pm = 0` per V10 | Not eligible |
| G1B5-IDLE (r1) | **START_CONT** 20–22 ms after closure; continuous until a second key 5 press (T30c) or 120 s | `ev1 = pm = 1` per V10, held ≥ 6 frames. A second Stop gives `ev1 = 0` per V10. | Not eligible (mapping inferred, R01) |
| G1B1-REPRESS | STOP_B1 (P17 = STOP) | `ev1 = 0` per V10 | Not eligible |
| G1B1-REFILL | REFILL_ON → DLV_ON (EVL stays ON) → DOSE_DONE (PM stays ON) → REFILL_OFF | `evl = 1` throughout the delivery; `pm = 1` until REFILL_OFF | EV1 onset during refill (E04). EVL during delivery not eligible. |
| G1B1-COLD (150 kΩ selected) | Same as NORM (S05 is not a guard) | As NORM | Onset (E05) |
| POWERON-LPFULL | No output ON for ≥ 120 s after P01 | All 0 except PM-idle artefacts on real runs (excluded, U16) | Outcome eligible (E08) |
| POWERON-LPLOW | REFILL_ON at P01 → LEVEL_ERR at P01 + 90 s | `evl = 1` then 0 at ≈ 92 s (V7) | EVL ON (E07) and ≈ 92 s total (E07). The 2 s onset is not eligible. |

### 6.4 Rules for equivalence claims

1. Equivalence may be claimed only for a transition whose status is **measured**, and only when validation runs 04–13 fall inside §6.2. Manufacturer text from a related model never counts as measured.
2. A pending or proposed branch is reported as "emulator-defined, not validated", even if a run happens to match it. This covers every row in §4.6 and the key-5 start (T32) until U1a.
3. PM idle is excluded from real-versus-emulator telemetry comparisons until U16 resolves E17.
4. Pulse **acceptance** is excluded. The adapter's 5 V pull-up lets the emulator accept PC817 pulses that the real board rejected (E12, E18). The cause is the module's 3 kΩ series output resistor (R09, I-2; A0 §7).

---

## 7. Unknown behavior and minimal capture experiments

Reference sides follow AGENT.md. HIL-side logic is measured against **Mega GND**. Aurelia DOS1 is measured **pin 26 vs pin 25 (GND1) on an isolated or battery scope, never against Arduino GND**. AC outputs are measured **against machine Neutral with a rated isolated probe and a dummy load**. Do continuity checks de-energized.

| U | Unknown (parameters) | Minimal stimulus | Signals, probe points, units | Distinguishing observation | Runnable now? |
|---|---|---|---|---|---|
| U1 (r1) | Key 5 at idle, during a dose, and during continuous delivery (P16, P15, P30) | Prerequisite: continuity check C1b, COM8 → BTN20 pin 1 and NO8 → pin 7, mains off (dispute X2). **Never hold IN8 closed for 5 s or more (R03).** (a) Idle, LP full: `btn_press g1/4`. (b) At ≈ 5 s into a G1 B1 delivery (no-flow is fine): `btn_press g1/4`. (c) After (a) started a delivery: `btn_press g1/4` again at ≈ 5 s. | BTN20 pin 1 vs pin 7 on an isolated channel (V DC) proves arrival. `ev1` telemetry (D22 vs Mega GND, logic) or Aurelia pin 1 vs N (VAC). Video of the key LEDs. | (a) EV1 ON → START_CONTINUOUS (confirms R01 on 04900714); no change for 3 s → IGNORE. (b) EV1 OFF within one frame → STOP. (c) EV1 OFF → P30 = STOP; otherwise note the end time (≈ 120 s?). | **Yes** (telemetry), after C1b |
| U2 | Second press of key 1 (P17) | `btn_press g1/0` at ≈ 5 s into a delivery, from a serial script with the Interactive Machine bypassed (ENV-12) | BTN20 pin 1 vs pin 5 isolated (V DC); `ev1` | EV1 OFF within one frame → STOP; EV1 continues → IGNORE | **Yes** with a no-flow delivery; repeat with accepted pulses, because G1_DOSE may differ from G1_NOFLOW |
| U3 (r1) | B1 dose count; volumetric or timed (P07) | **Step 0, no delivery needed:** in Plus programming (`PROGRAM. DOSES`) press G1 key 1 and read `VOLUME C.C:` (02_research §2 test 3). That gives DOSE_CC. Prerequisite for the rest: DOS1 accepted (9-B.2). (i) G1B1-NORM with the ENV-B dashboard. (ii) The same with `no_flow` at ≈ 3 s and `good` 5 s later (X-D2). | Mega D5 and D22 vs Mega GND, logic analyser ≥ 10 kS/s (count D5 pulse starts); or DOS1 pin 26 vs 25, isolated scope (V). Video for COARSE GRINDING, which can appear because 18.52 Hz delivers faster than real flow (L1018–1048). | Step 0: cc. (i) The pulse count is P07, and K = P07 / cc. (ii) End shifts by 5 s with the same count → volumetric; same end time → timed. | Step 0 yes; the rest no |
| U4 | Doser-error outcome (P10, P12, P13) | G1B1-NOFLOW on the current bench (pulses not accepted, E18) or with fault `no_flow_g1`. Record 200 s. | `ev1` telemetry (not `pm`, E17); display video | EV1 OFF ≈ 3 s → STOP. ≈ 120 s → CONTINUE with cut-off, which is what R06 predicts. Only at the dashboard's 180 s Stop → no cut-off, so P12 is wrong and the H2 race becomes reachable. Display text at the end confirms DELIVERY ERROR. | **Yes, best first run** |
| U5 | Late pulses after DOSER ERR (P11) | Prerequisite: DOS1 accepted. Start with `no_flow` and send `good` at 5 s. | D5, D22 (analyser) | EV1 OFF after ≈ P07 late pulses → COUNT; EV1 ON until 120 s → IGNORE | No |
| U6 | Flow stall after the window (P14) | Prerequisite: DOS1 accepted. The ENV-A dashboard itself stops pulses about 3 s after start (needs P07 > 56). | `ev1` telemetry, D5 (analyser), video | EV1 OFF at ≈ 120 s → no stall rule; at the last pulse + X → P14 = X | No |
| U7 | Press or release action; latency (P03, P04) | `btn_press g1/0` (250 ms) | Mega D30 vs Mega GND (logic); BTN20 pin 1 vs pin 5 isolated (V DC); Aurelia pin 1 vs N (AC edge) | EV1 edge tens of ms after closure → PRESS; edge after contact opening (≈ 250 ms) → RELEASE | Needs analyser and AC probe |
| U8 | EV1/PM skew and run-on (P05, P26) | Same press, through to the delivery end | Aurelia pin 1 vs N and pin 5 vs N, each with a rated dummy load (VAC, edge ms) | Skew beyond 10 ms is meaningful. PM still ON after EV1 OFF (no refill) → run-on, and I1 needs revision. | Needs AC probes |
| U9 | Start-up inhibit and refill origin (P01, P21) | POWERON-LPLOW and POWERON-LPFULL: apply mains with the Mega already running | `evl` telemetry or D24 (analyser); Aurelia pin 6 vs N (VAC); video with sync | Mains-on → EVL ON gives P01. EVL ON → REFILL ERROR checks 90 s from refill onset against 92 s from power-on. | **Yes** (telemetry + video) |
| U10 | LP filter and refill stop (P20) | In RUN with LP full: `set_lp low`, then `set_lp full` 10 s later | Mega D4 and D24 vs Mega GND (analyser); `evl` | D4 change → EVL change delay gives P20, and any refill start delay | Yes with analyser |
| U11 | Refill during a delivery (P23) | Fault `level_stuck`, `set_lp low`; once `evl = 1`, raw `btn_press g1/0` | `ev1`, `evl`, `pm` telemetry | EVL stays 1 → ALLOW. EVL 0 while EV1 is 1, then back → SUSPEND. EV1 never 1 → start blocked, which contradicts E04 and needs review. | **Yes** |
| U12 | Level error during a delivery (T12, T36) | U11, with the press at ≈ 85 s of refill | `ev1`, `evl` telemetry; video | EV1 OFF at the error → T36. EV1 stays ON → T36 is wrong. | **Yes** |
| U13 | Error acknowledgement (P19) | After U4 ends at 120 s, one `btn_press g1/0`, then another 5 s later | `ev1` telemetry; video | First press starts a delivery → ACK_AND_ACT. Only the second press starts one → CONSUME. | **Yes**, chained to U4 |
| U14 | Simultaneous keys (P18) | One serial write with the `g1/0` and `g1/4` lines (handled about one loop apart, ENV-02) | D30, D34, D22 (analyser) | No EV1 → key-5 priority with IGNORE, or both ignored. EV1 stays ON from key 5 → key-5 priority with START_CONTINUOUS. Brief EV1 → time-ordered. Dose-type EV1 ending at P07 → key 1 wins. | Needs analyser |
| U15 | DOS1 threshold and minimum width (P06 relevance) | 01_evidence 9-B.2 and 02_research §4 sweep of the low level and width | DOS1 pin 26 vs 25, isolated scope (V); short-circuit current pin 26 → 25 with an isolated meter (mA; ≤ ~13 mA expected, I-1) | DOSER ERR absent and display counting → accepted; gives the threshold and the pull-up | Needs isolated scope |
| U16 | PM idle conflict (I1) | 01_evidence 9-B.1 and 02_research §5.2 | Aurelia pin 5 vs N with and without a dummy load (VAC); D26 vs Mega GND (V DC, analyser ≥ 10 kS/s for 10/20 ms ripple) | Collapse under load, or a rippling D26 → artefact (I-4), I1 stands. PM steady ≈ 230 V under load → I1 revised. | Needs dummy load |
| U17 (r1, new) | Minimum pulses for the doser check (P09) | Prerequisite: DOS1 accepted. Send exactly 1, 2, 3 and 5 pulses in the first 1.5 s, then stop (02_research §3 test 2; X-D6). | D5 (analyser); display video | The smallest count without DOSER ERR is P09 | No |

---

## 8. Reconciliation

### 8.1 Adapter A0

| # | A0 item | BC-1 position | Kind |
|---|---|---|---|
| A1 | S08 OUT_EVL is "conditional" (A0 §1, §5) | **BC-1 requires S08 to be bound.** Refill and the shared pump are in scope (T04, T10–T12, T37, T38). The dashboard fills its virtual boiler only on `evl = 1` and `pm = 1`, and refuses a start while `evl = 1` (ENV-12, ENV-15). Without S08, every start-up refill would show PM alone (ENV-16 FAIL after 2 s), LP would never be set full, and the emulator would reach LEVEL_ERR 92 s after each start with LP dry. | **Disagreement**: request S08 as required |
| A2 | §13.4: accept phases ≥ 5 ms, reject < 2 ms | One threshold at 2 ms (P06); 2–5 ms is accepted | Clarification |
| A3 | §13.3: the dashboard sends `btn_index 4` "Stop" when a timed dose ends | True for the dashboard. On the board side the same input is the continuous key (R01). At an idle group it starts a delivery (§4.6.1). Under the 120 s cut-off the G1 B1 180 s automatic Stop is unreachable. | Note for the orchestrator (hazard) |
| A4 | S04: Mega reset gives DRY, "so the emulator would start a refill, as the real board would" | Agreed (T10, X-F4). R14/R15/I-3 confirm that a reset tri-states every relay input and that `setup()` restores cold and LP DRY. | Agreed |
| A5 | §13.7: opening the emulator USB port resets the Uno | Treated as T41 (restart at BOOT). EMU-LOG must be open before a run. Bootloader about 0.5 s (R14). | Agreed |
| A6 | §13.2: S09 constant LOW | S09 ASSERTED from `setup()`. Keys also need a RELEASED reading after BOOT (T39). | Compatible |
| A7 | §13.1 and §13.6 polarities; §13.5 pulses need PM and EV1 | Consistent with the logical states and with ENV-04 | Agreed |
| A8 | S05 thresholds (§13.9) | Used for logging only (P25, E04, E05) | Agreed |
| A9 | §7: detector stage bypassed | Adds equivalence exclusions for PM idle (U16, I-4) and pulse acceptance (§6.4, R09/I-2) | Agreed, extended |
| A10 (r1) | Proposed S03 binding on D2 (INT0/INT4) | Matches R16 (Uno interrupts on D2/D3 only). P27 adds the ISR rules. | Agreed |

### 8.2 Signal table SIG-1 r2 (`05_signal_table.md`)

**Verdict: Agreed.** SIG-1 r2 matches BC-1 r1 §2 on every meaning, logical state and pin level. There is no behavioral disagreement. One cosmetic version label in 05 is inconsistent; it is listed below and was not edited.

Compared: SIG-1 r2 (file hash prefix `6acc220e286ae154`), §1–§4, against BC-1 r1 §0, §2, §4.2 and §4.3, on 2026-11-27. No pin, level or part was judged; those belong to the adapter.

**Checklist from r1.**

| Field | BC-1 r1 value | SIG-1 r2 cell | Verdict |
|---|---|---|---|
| S02 meaning | Key 5 = continuous key (R01, mapping inferred); dashboard "Stop" kept separate | §1 S02 "Meaning": continuous-coffee key (R01); "Dashboard label "Stop", `btn_index 4` (E23), is a separate dashboard-side meaning"; mapping "inferred, R01 §1.2" | Agreed |
| S04 idle state | DRY on HIL default and Mega reset | §1 S04 active/idle: "DRY … also the HIL default and Mega-reset state, ENV-08". Pin level: "Mega reset or unpowered: relay open, so HIGH = DRY". | Agreed |
| S06 representation | S07 OR S08 | §1 S06 "Meaning": "S06 = S07 OR S08 (BC-1 r1 §4.2)" | Agreed |
| S08 binding | Required (§8.1 A1) | Fixed decision 1: "S08 OUT_EVL is in scope, on D10"; §2 S08 "In scope" | Agreed. This resolves §8.1 A1. |
| S03 counting | Pulse starts; ≥ 2 ms IDLE then ≥ 2 ms PULSE; count at pulse start + 2 ms (P06, §4.3) | Fixed decision 2; §4 `S03_MIN_IDLE_MS = 2`, `S03_MIN_PULSE_MS = 2`, "count at pulse start + 2 ms" | Agreed |
| Logical state names | §0: PRESSED/RELEASED, PULSE/IDLE, WET/DRY, ON/OFF, ASSERTED/RELEASED | §1 "Logical active / idle" column uses the same names for S01–S10 | Agreed |

**Signal rows S01–S10 (§1 meaning and active/idle against BC-1 §2).**

| ID | Verdict |
|---|---|
| S01, S03, S04, S05, S07, S08, S09, S10 | Agreed. The meanings and active/idle cells are copied from BC-1 r1 §2. |
| S02, S06 | Agreed (see the checklist) |

**Binding block levels (§1 level column and §4) against the logical states.**

| Item | SIG-1 r2 | BC-1 logical requirement | Verdict |
|---|---|---|---|
| Inputs S01, S02, S04 | `INPUT_PULLUP`; LOW = PRESSED or WET; `IN_ACTIVE_LEVEL = LOW` | §0: PRESSED = LOW, WET = LOW; unread or released = HIGH | Agreed |
| Input S03 | `INPUT` (no internal pull-up), external RPU3 47 kΩ; LOW = PULSE; idle HIGH; Mega D5 LOW or unpowered gives HIGH | §0: PULSE = LOW, pulse start = falling edge; IDLE when not driven | Agreed. The 47 kΩ value is the adapter's choice; BC-1 sets no pull-up value. |
| Outputs S06, S07, S08 | `OUT_ON_LEVEL = HIGH`, `OUT_OFF_LEVEL = LOW`; write LOW before `pinMode`; reset Hi-Z or unpowered gives OFF (RPD 47 kΩ) | §0: ON = HIGH; T01: OFF from the first instruction and through reset | Agreed |
| S09 | `OUTPUT` LOW from `setup()`; `S09_ASSERT_LEVEL = LOW`; tri-state in reset means no key can be read | §2 S09: ASSERTED from `setup()`; RELEASED in reset; T01 | Agreed |
| S10 | HIGH while sampling, settle ≥ 5 ms | §2 S10 | Agreed |

**Discrepancy found (editorial only, not edited; reported to the orchestrator).** The 05 §4 heading reads "Firmware binding block (SIG-1 r1)", but the block inside defines `SIG_TABLE_VERSION "SIG-1 r2"`, and the file title is SIG-1 r2. The label affects no pin, level or behavior.

**Scope note.** §8.1 was written against adapter A0. A1 was checked here only as far as SIG-1 r2 quotes it. BC-1 behavior, parameters and tolerances did not change in r1.1.

---

## 9. Questions

**Research status (r1).**
- **Answered by manufacturer text (related models, not measured):**
  - key 5 = continuous key (R01);
  - the doser-error outcome is to continue to the 120 s cut-off (R06, R07);
  - the doser window is "no pulses in the first 3 s" (R07);
  - LEVEL ERROR uses the 90 s branch when the pump runs during levelling (02_research §7);
  - errors are cleared by RESET or a group key (R06/R07).
- **Not found:**
  - what stops a running dose in normal use (P15, P17);
  - continuous-delivery end and cap (P30, T28 for G1_CONT);
  - K and the Plus factory dose (P07);
  - late-pulse handling (P11);
  - stall rule (P14);
  - refill during a delivery (P23);
  - LP filter (P20);
  - flowmeter threshold and width (P06).

No further desk research is likely to settle these. All need §7 captures.

**For the user:**
- **Q1.** In the 2026-11-23 attempt (E18), did the press come from the dashboard or the keypad? When did EV1 and PM turn off: about 3 s, about 120 s, or at the 180 s Stop? That would be the first recorded end of a delivery (U4).
- **Q2.** Was "01.32.17" a stopwatch reading (min.s.hundredths) from mains on? (P01, P21)
- **Q3.** Which dashboard build will drive emulator runs: `Software` source (no keepalive, ENV-A) or the keepalive build (ENV-B)?
- **Q4 (r1).** In Plus programming, what does `VOLUME C.C:` show for G1 key 1? Which symbol is printed on the G1 key that BTN20 pin 1 ↔ 7 closes, and is it the continuous key (R01 §1.2)? Both can be read without a delivery.

---

## Revision history

| Version | Date | Change |
|---|---|---|
| BC-1 r0 | 2026-11-27 | First contract for the G1 B1 slice. No capture files opened. Research findings not yet incorporated. |
| BC-1 r1 | 2026-11-27 | Folded in 02_research R01–R18 and I-1 to I-5. Key 5 modeled as the continuous key: P16 default changed from IGNORE to START_CONTINUOUS (manufacturer/design intent, related models; mapping inferred). New P30, P31 and transitions T30c, T42; T32, T33 and T34 revised. P08, P10, P12 and P13 re-sourced to the Italian text and kept as manufacturer/design intent. P07 restated as cc × K and kept at a 150 placeholder, with required 50 and 95 variants. New §4.6.1 environment hazard (dashboard Stop at an idle group) with host tests X-I1, X-I2 and X-G3. New examples X-D5 and X-D6. New capture U17; U1 and U3 extended. ENV-08 updated and ENV-18/ENV-19 added. SIG-1 r1 not yet available for comparison (§8.2). No tolerance changed; no capture file opened. |
| BC-1 r1.1 | 2026-11-27 | §8.2 reconciliation only: SIG-1 r2 compared row by row, verdict **Agreed**. One editorial label in 05 §4 noted, not edited. No behavior, parameter, transition, example or tolerance change. The EMU-LOG banner string `BC-1r1` (§4.7) stays as it is, because behavior is identical. "BC-1 r2 or later" remains reserved for widening tolerances from development runs (§6.2). No capture file opened. |
