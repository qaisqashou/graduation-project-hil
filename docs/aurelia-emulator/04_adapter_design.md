# Emulator Adapter Design

> **November emulator study.** The setup and assumptions below belong to that run. For the working real board, see the [December bench status](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) and [Group 1 flow result](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result).

> **Five buttons and hot water, December 2026.** [Five Group 1 buttons and hot water](08_group1_five_buttons.md) adds three key commons (A2–A4, 150 Ω each), the hot-water key on the D5 line and the hot-water valve output on D12. The flow signal moved from the 817 Module to the LCA710. Where the two differ, use the newer page. The linked drawing and schedule already include all of this.

**Revision A1.1 (board selected by the user; pairs with SIG-1 r2.1 and BC-1 r1)** · 2026-11-27 · adapter specialist

Revision A1 kept the A0 electrical feasibility study and added the reconciliation decisions, the bench reports E14/E15 and the research rows R09–R16 on the "817 Module", relay board and Arduino reset. A1.1 records the user's board selection (V1, an Uno-compatible ATmega328P clone) and adds clone-specific notes. No pin, level or part changed. Pin bindings are fixed by [05_signal_table.md](05_signal_table.md) (SIG-1 r2.1). The connection drawing is [06_two_arduino_wiring.svg](06_two_arduino_wiring.svg). The terminal-to-terminal schedule, continuity checks and bring-up steps are in [06_two_arduino_wiring.md](06_two_arduino_wiring.md). Everything remains PROPOSED. No wiring, firmware, upload or commit was made.

Wiring authority: [canonical wiring map](../aurelia-hil/20_current_wiring_map.md). Connection tables and user corrections: [CIRCUIT_CONNECTIONS](../aurelia-hil/CIRCUIT_CONNECTIONS.md). HIL sketch: [hil_firmware.ino](../../hil_firmware/hil_firmware.ino) and [FlowPulse.h](../../hil_firmware/FlowPulse.h) at commit `2f03029` (2026-11-24). Safety rules: [HIL interface and safety](../aurelia-hil/06_hil_interface_and_safety.md). Evidence: [01_evidence.md](01_evidence.md). Research: [02_research.md](02_research.md). Behavior: [03_behavior_contract.md](03_behavior_contract.md) (BC-1 r1).

**Evidence labels** used in this file:

| Label | Meaning |
|---|---|
| [M] | Measured on the real Aurelia/machine (dated record in docs 10, 11 or 14) |
| [U] | User-confirmed or user-reported (doc 15 button test, CIRCUIT_CONNECTIONS §11, bench reports E11–E18) |
| [D] | Selected design in the canonical map; not bench-verified |
| [S] | Implemented in the current sketch source; the flashed version is unknown |
| [T] | Typical or datasheet value for the named part family; the purchased part is unidentified |
| [R] | Public source from 02_research (row R##); authority as rated there |
| [I] | Inferred by this review |
| [P] | Pending: must be verified before a wiring-ready revision |

---

## 1. Summary of verdicts

Pins are bound by SIG-1 r2.1 and are the same on V1 (the user-selected Uno-compatible board) and V2 Mega 2560. Polarity is given **at the emulator pin**.

| ID | Signal | Verdict (A1) | Emulator pin | Active level at emulator pin | HIL-side terminal it lands on |
|---|---|---|---|---|---|
| S01 | IN_G1_B1 | Feasible | D4 (input) | LOW = pressed | Relay module CH4 contacts COM4 / NO4 (formerly Aurelia BTN20 pin 1 / pin 5) |
| S02 | IN_G1_B5: G1 key 5, continuous-coffee key by family convention (R01, mapping inferred); dashboard "Stop" | Feasible. **Bound to CH8 = BTN20 1/7; X2 open, gate C1b.** | D5 (input) | LOW = pressed | Relay CH8 COM8 / NO8 (formerly BTN20 pin 1 / pin 7) |
| S03 | IN_FLOW_G1 | Feasible. Module topology is a public description, bench-unverified (R09, E14/E15). | D2 (input, INT0 / INT4) | LOW = PC817 CH1 conducting (pulse); count pulse starts | 817 Module OUT1 / output G beside OUT1 (formerly Aurelia Inputs pin 26 DOS1 / pin 25 GND1) |
| S04 | IN_LP | Feasible | D6 (input) | LOW = probe wet (level full) | Relay CH3 COM3 / NO3 (formerly Aurelia Inputs pin 13 LP / pin 14 GND) |
| S05 | IN_NTC (optional, logged only) | Feasible (analog) | A0 (ADC) + A1 excitation (S10) | Analog: 0.84 VCC hot, 0.15 VCC cold, 0 missing | Relay CH1/CH2: COM1+COM2 net, NO1 → 5 kΩ / NO2 → 150 kΩ far-end net (formerly Inputs pin 18 / pin 15) |
| S06 | OUT_PM (= S07 OR S08 in BC-1 r1) | Feasible **with detector bypass** | D8 (output) | HIGH = pump ON | Mega D26 (via adapter opto U1); detector SO3 lead lifted |
| S07 | OUT_EV1 | Feasible **with detector bypass** | D9 (output) | HIGH = valve ON | Mega D22 (via U2); SO5 lead lifted |
| S08 | OUT_EVL | Feasible **with detector bypass**. **In scope (SIG-1 r1/r2).** | D10 (output) | HIGH = fill valve ON | Mega D24 (via U3); SO2 lead lifted |
| S09 | DRV_BTN_COM1 | Feasible | D7 (output, LOW from `setup()`; tri-state in reset, R15) | LOW enables S01/S02 sensing | Relay COM4 + COM8 net (formerly BTN20 pin 1) |
| S10 | DRV_NTC_EXC (optional) | Feasible | A1 (output, HIGH while sampling) | HIGH = excitation on | Relay COM1 + COM2 net (formerly Inputs pin 18) |

Emulator model: **selected by the user on 2026-11-27**. It is an Arduino Uno-compatible clone: ATmega328P (SMD/TQFP), 5 V, FQBN `arduino:avr:uno`. The USB-serial chip is a CH340G inferred from the photo layout (markings not legible; to confirm). V2 Mega 2560 stays the documented alternative with identical pins. V4 (3.3 V) is not used.

---

## 2. Run configuration: one controller per run

In an emulator run the real Aurelia is **unpowered and disconnected** from every HIL net, and the emulator takes its place at the same HIL terminals. The HIL Mega keeps its sketch and dashboard role unchanged. It still drives the relays and the 817 Module, and still reads D22/D24/D26 as LOW = ON.

```text
Dashboard (Pi) --USB-- HIL Mega --D30/D34/D4--> 16-ch relay CH4/CH8/CH3 ==dry contacts==> EMULATOR D4/D5/D6 (D7 common)
                          |       --D5------> 817 Module CH1 LED ==isolated transistor (3 kΩ series) OUT1/G==> EMULATOR D2
                          |
                          +<--D26/D22/D24-- adapter opto U1/U2/U3 transistors <==isolated== EMULATOR D8/D9/D10 (LED side)

AC detector: SO1-SO5 leads lifted from Mega D25/D24/D26/D27/D22 (stage BYPASSED); AC side de-energized.
Aurelia: mains removed; BTN20 and Inputs (13-27) harness moved to the emulator adapter.
817 Module: CH1 and CH2 input-G/output-G jumpers OFF (DP6).
```

### Physical form of the swap [P]

No document records how the relay-contact and 817-output leads terminate at the Aurelia, whether by mating plugs, individual crimps or soldered leads.

- **Option A, connector swap (preferred).** If the harness ends in plugs that mate with the Aurelia BTN20 header and the Inputs (13→27) connector, the adapter carries matching headers. A plug can sit in only one place, which enforces one controller per run physically.
- **Option B, lead transfer.** Move each lead to the labelled adapter terminal block TB-E. Mark each lead with its Aurelia connector and pin, and insulate every unbound end.

Check C3 ([06 §4](06_two_arduino_wiring.md)) decides whether the BTN20 pin-1 junction (COM4, COM8, COM9, COM13) is in the harness or only at the Aurelia header pin.

---

## 3. Emulator board model

**Record search.** The docs require "separate execution hardware" ([scope](../project/TWO_SEMESTER_SCOPE.md), [doc 06](../aurelia-hil/06_hil_interface_and_safety.md)), and no document names the emulator board. `arduino-cli board list` reported no connected board, and the installed core is `arduino:avr` 1.8.8.

| Variant | Examples | Status | Notes |
|---|---|---|---|
| V1: 5 V AVR, ATmega328P | **Uno-compatible clone, ATmega328P SMD + CH340G (inferred): selected by the user** | Buildable now (`arduino:avr:uno`) | 17 usable GPIO excluding D0/D1 (USB serial) and D13 (bootloader LED). External interrupts only on D2/D3 (R16). |
| V2: 5 V AVR, ATmega2560 | Second Mega 2560 | Buildable now | Same pin numbers. Needed for the full matrix (about 20 signals). It enumerates with the same board name as the HIL Mega, which raises the wrong-board upload risk. |
| V3: 5 V megaAVR | Nano Every | Needs the `arduino:megaavr` core [P] | Same pin names |
| V4: 3.3 V | ESP32, RP2040, Nano 33 | **Not used** | **Not 5 V tolerant.** |

**Why V1 fits (now the user's selection).**
1. It builds with the installed core.
2. Its 5 V I/O matches the HIL logic with margin: V_IH ≥ 0.6 VCC, V_IL ≤ 0.3 VCC, 40 mA absolute maximum per pin (R15).
3. Its device signature differs from the HIL Mega, so a wrong-board upload fails.
4. Its pins carry over unchanged to V2.

**Reset behavior (R14, R15).** Opening the USB serial port asserts DTR, which resets the board through 100 nF. All pins tri-state, the bootloader runs for about 0.5 s, and then `setup()` runs. The emulator's outputs therefore read OFF at the Mega and S09 releases the keys during that time.

**Clone-specific notes (A1.1; inferred from the photo or typical of the board family; to confirm).**
- **Enumeration.** A CH340G bridge enumerates as "USB-SERIAL CH340", typically VID:PID `1A86:7523`, and the Windows driver usually installs automatically. `arduino-cli board list` then shows a port with no board name.
- **Identify before any future upload.** Tell the emulator apart from the HIL Mega by COM port and VID:PID. If the HIL Mega is also a CH340 clone, the VID:PID is identical, so use fixed, labelled USB ports.
- **Wrong-board protection still holds.** The Uno FQBN uploads over STK500v1 (Optiboot) and the Mega over STK500v2, and the 328P and 2560 device signatures differ. Either mismatch makes avrdude fail before writing.
- **DTR auto-reset.** Present, as on the R3: CH340 DTR → 100 nF → RESET is the usual clone circuit. Keep the rule: open the EMU-LOG port before the run.
- **Clock.** The ATmega328P may run from a 16 MHz ceramic resonator, accurate to about ±0.5 %. That is about ±0.6 s over the 120 s delivery cut-off (BC-1 P12) and about ±15 ms over the 3 s doser window (P08). Bring-up step B10 ([06 §5](06_two_arduino_wiring.md)) measures it, so timing tolerances can account for it.

---

## 4. Power domains and grounds

| Domain | Source | What it powers | Reference |
|---|---|---|---|
| P-M (HIL logic) | HIL Mega USB from the Raspberry Pi [D] | Mega, 817 Module input LEDs (D5/D6), relay logic header GND, detector left GND, Mega pull-ups on D22/D24/D26 | GND-M |
| P-X (interface supply) | External 5 V / 2 A [D,U] | Relay module VCC screw (coils and input circuit; JD-VCC jumper state [P], R13), detector right VCC | 0 V tied to GND-M through the relay header GND and detector left GND [D]. Internal ties [P]. |
| P-E (emulator) | Emulator USB, recommended from the same Pi | Emulator MCU, pull-ups for S01–S05, U1–U3 LEDs, S05 excitation | GND-E |
| Isolated contact nets | None of their own | Relay COM/NO (CH1–CH4, CH8), 817 Module CH1 output | In emulator runs, referenced to GND-E by the adapter |
| Machine domain | Mains via the Aurelia | Detector L1–L5/N1–N5, Aurelia | **De-energized and disconnected** in emulator runs |

**Ground decision (A1).**
- **No adapter wire and no module jumper joins GND-E and GND-M.** Every crossing uses a relay contact, the 817 Module CH1 or an adapter PC817 (U1–U3). This keeps the emulator in the floating position the Aurelia occupied. It prevents backfeed and phantom powering, and it lets a 3.3 V variant work without level shifting.
- **817 Module jumpers.** Each channel's jumper joins input G (GND-M) to output G (R09; E14 measured 0 Ω with the jumper fitted and OL without it). With the CH1 jumper fitted, TB-E7 would tie GND-E to GND-M inside the module. That breaks the decision above, adds a ground return in parallel with any USB ground, and makes check C8 fail. In a real-board run the same jumper ties Aurelia GND1 to Mega GND, which the wiring map forbids. **CH1 and CH2 jumpers stay OFF in both run types (DP6, check C4).** The user reports CH1 was removed on 2026-11-23 at 14:28Z (E14); CH2 state is not recorded.
- If both boards are powered from the same Pi, GND-E and GND-M become common through USB ground. This is accepted: both are SELV and no adapter current flows between them. Function must not depend on it.
- Do **not** power the emulator from P-X. Never join GND-E to external supply 0 V, detector N1–N5, the Aurelia Power Input "−" terminal or protective earth.
- Emulator current budget (V1): MCU about 50 mA + 3 × 5.6 mA LEDs + up to 3 × 2.3 mA contact pull-ups + 0.1 mA flow pull-up, under 80 mA [I].

---

## 5. Per-signal feasibility

"HIL source" means the side driven by the unchanged HIL Mega. PC817 values [R11]: CTR 50–400 % at IF = 5 mA, VCE(sat) ≤ 0.2 V at 20 mA / 1 mA, tr/tf ≤ 18 µs at the datasheet load, VCEO 35 V. AVR values [R15]: internal pull-up 20–50 kΩ, V_IL ≤ 0.3 VCC, V_IH ≥ 0.6 VCC. All pins tri-state in reset.

### S01 IN_G1_B1: Group 1 key 1

| Item | Value |
|---|---|
| HIL source | Mega D30 → relay logic header IN4 (low-level trigger, LOW = ON; about 15–20 mA input drive, R13) [D,S]. Contacts CH4: COM4 → BTN20 pin 1, NO4 → BTN20 pin 5 [D,U]. No route discrepancy (CIRCUIT_CONNECTIONS §9 rows 38/39). |
| Real Aurelia presented | BTN20 is a 5-common × 5-line matrix: commons 1, 2, 3, 12, 13; lines 5, 7, 16, 17, 18. Shorting pin 1 to pin 5 acted as G1 key 1 [U] ([doc 15](../aurelia-hil/15_arduino_connection.md#verified-20-pin-button-mapping)). Scan drive and voltage were never measured. |
| Emulator must | Sense a dry closure between the BTN20-1 net and the BTN20-5 net. No scanning is needed for this slice, because S01 and S02 share common pin 1. Scanning becomes necessary only when keys on different commons share a line, for example G1 B2–B4 on line 5. |
| Conditioning | BTN20-5 net → RPU1 2.2 kΩ to emulator VCC (2.3 mA wetting) → RS1 1 kΩ series → D4. C1 100 nF optional. Pin LOW ≤ 0.54 V with one key, ≤ 0.81 V with both (RS9 150 Ω in the common, S09). 3.3 V variant: RPU 1.5 kΩ [P]. |
| Reference | Mega side: GND-M (coil). Contact side: GND-E. |
| Domain | Emulator VCC |
| Levels | Active LOW. Idle HIGH. Mega reset (tri-state, about 0.5 s bootloader, R14): relay off, so HIGH. Emulator reset: S09 tri-state, so no false press. Mega unpowered with P-X **on**: backfeed possible [P] (section 9). |
| Isolation | Relay coil-to-contact (module unidentified [P]) |
| Disconnect point | DP2 |
| Contention / backfeed | None. Sneak paths are in section 9. |

### S02 IN_G1_B5: Group 1 key 5

| Item | Value |
|---|---|
| Meaning (BC-1 r1) | G1 key 5 = **continuous-coffee key by family convention** (R01; BTN20 1↔7 mapping inferred). The dashboard label "Stop" (`btn_index` 4) is a separate, dashboard-side meaning. At an idle group the same press would start a continuous delivery (BC-1 §4.6.1). |
| HIL source | Mega D34 → relay IN8. Contacts COM8 → BTN20 pin 1, NO8 → BTN20 pin 7, per the [wiring map](../aurelia-hil/20_current_wiring_map.md) L22 and the user correction (CIRCUIT_CONNECTIONS L622–623). **Binding decision (SIG-1 r1):** bound to CH8 = BTN20 1/7. **X2 stays open**: the drawio route ends at BTN20 2/5 (A42/A41, A43/A32). Check C1b must pass before any emulator run; B3 then confirms it functionally. |
| Real Aurelia presented | Pin 1 to pin 7 verified as G1 key 5 [U]. Matrix drive unmeasured. |
| Emulator must | Sense closure between the BTN20-1 net and the BTN20-7 net |
| Conditioning | As S01: RPU2 2.2 kΩ, RS2 1 kΩ to D5 |
| Reference / domain / levels / isolation | As S01 |
| Disconnect point | DP2 |
| Note | Research R03: on related models, holding key 5 for 5 s or more enters dose programming. A stuck IN8 relay is therefore a hazard on the real board. The Mega releases each press after 250 ms. |

### S03 IN_FLOW_G1: Group 1 flowmeter pulses

| Item | Value |
|---|---|
| HIL source | Mega D5 → 817 Module IN1, with G beside IN1 on GND-M. HIGH = LED ON [D,S]. Output: OUT1 → Aurelia Inputs pin 26 DOS1; output G beside OUT1 → Inputs pin 25 GND1 [D]. Brew: 27 ms half-period (18.52 Hz), gated by Mega `pm && ev1`, with a 3 s keepalive timeout. Meter test: 2000 ms half-period, 12 s, not water-gated [S]. |
| Module topology (A1) | **Public description, bench-unverified (R09, Codrey 2023), consistent with user reports E11–E15.** Input: IN → 3 kΩ + red LED → PC817 LED, about 1 mA at 5 V. Output: OUT1 → **3 kΩ in series** → collector; emitter → output G. A per-channel **jumper joins input G to output G**. E14: "302" resistor 2.99 kΩ, and G IN↔G OUT 0 Ω with the jumper, OL without. E15: with 10.93 kΩ from an isolated 5 V supply, OUT1 went 5.1 V → 1.2 V. The A0 assumption of a bare collector is withdrawn. |
| Real Aurelia presented | DOS1 to GND1 = 11.43 VDC, 0.010 VAC idle [M]. Through the module's 3 kΩ the low only reached 8.9 V (E12), and the board did not accept the pulses (E18, DOSER ERR). The board pull-up is estimated at about 1 kΩ (I-1/I-2). |
| Emulator must | Supply its own pull-up and detect the transistor pulling OUT1 toward output G through the 3 kΩ series resistor |
| Conditioning (A1) | OUT1 net → **RPU3 47 kΩ** to emulator VCC. Net → RS3 1 kΩ → D2. **pinMode `INPUT` only; never `INPUT_PULLUP`** (it would raise LOW to about 1.31 V worst). C3 1 nF (≤ 10 nF) net → GND-E. Output G → GND-E. |
| Why A0's 10 kΩ was replaced | With 10 kΩ, the divider through 3 kΩ gives about 5 V × 3k / 13k + VCE ≈ 1.2–1.4 V (E15 measured 1.2 V). The internal pull-up then pushes the pin toward V_IL max of 1.43 V at 4.75 V. 10 kΩ also needs about 0.47 mA of sink, above the worst-case transistor current at the module's ~1 mA LED drive. |
| Computed levels (A1) | **V_LOW** = VCE + (VCC − VCE) × 3k / (RPU3 + 3k). Nominal (5.0 V, 2.99 kΩ, VCE 0.13 V from E15): **0.42 V**. Worst (5.25 V, 44.65 kΩ = 47 kΩ −5 %, 3.15 kΩ, VCE(sat) 0.2 V): **0.53 V**, against V_IL 1.43 V, a margin ≥ 0.89 V. **V_HIGH** ≥ VCC − (ICEO 0.1 µA + I_IL 1 µA) × 47 kΩ ≈ VCC − 0.05 V, **≥ 4.70 V** at 4.75 V. **Sink needed** for a valid LOW: (VCC − V_IL) / RPU3 ≈ **0.08 mA**. **Available**: IF ≈ 0.7–1 mA × CTR derated to about 30 % at low IF ≈ 0.2 mA worst (2.5× margin); E15 showed 0.36 mA. **Rise time**: τ = 47 kΩ × (1 nF + about 0.3 nF wiring and pin) ≈ 61 µs; reaching V_IH from 0.53 V takes ≈ 0.8 τ ≈ 0.05 ms. Add PC817 turn-off at about 50 kΩ load, estimated ≤ 0.3 ms [I]. Total ≤ about 0.4 ms (≤ about 0.7 ms with C3 = 10 nF). **Fall**: through 3 kΩ, τ ≈ 4 µs. Both edges settle well inside the 2 ms acceptance threshold and the 27 ms Mega half-period. |
| Acceptance (SIG-1 decision 2) | One threshold: a pulse counts after ≥ 2 ms IDLE then ≥ 2 ms PULSE (BC-1 P06). Mega brew phases are nominally 27 ms and may shrink to about 10 ms when the telemetry write blocks (about 15 ms every 500 ms) [I]. That is margin, not a second threshold. |
| Reference | LED side: GND-M. Output side: GND-E, **only with the CH1 jumper OFF** (DP6). |
| Domain | Emulator VCC on the output side |
| Levels | Pulse LOW (D5 HIGH). Idle HIGH. The first edge after a start is falling. Mega reset or unpowered: LED off, so HIGH. |
| Equivalence | Not electrically equivalent to the real path. The emulator sees clean pulses that the real board rejected (E12/E18). Pulse acceptance is excluded from equivalence claims (BC-1 §6.4). |
| Disconnect point | DP3; DP6 (jumpers) |
| Contention / backfeed | None while the Aurelia is disconnected. If that rule were violated, DOS1 11.43 V would reach the emulator rail through RPU3 and the pin through RS3. This is prohibited and prevented by the Option A swap. |

### S04 IN_LP: boiler level probe

| Item | Value |
|---|---|
| HIL source | Mega D4 → relay IN3. Contacts COM3 → Aurelia Inputs pin 13 LP, NO3 → Inputs pin 14 GND [D]. `set_lp full` closes the contact; the default is open (DRY) [S]. |
| Real Aurelia presented | LP open: pin 13 to pin 14 = 1.949 VAC, 0.002 VDC [M] (AC excitation). LP shorted: 0.007 VAC, accepted as full [M]. |
| Emulator must | Sense the closure. The AC excitation need not be replicated, because a dry contact does not care. |
| Conditioning | COM3 net → RPU4 2.2 kΩ → RS4 1 kΩ → D6. NO3 net → GND-E. C4 optional. |
| Levels | LOW = WET (full). HIGH = DRY, which is also the state through a Mega reset and until the dashboard sends `set_lp full` (R14/I-3). |
| Isolation / disconnect | Relay coil-to-contact / DP3 |

### S05 IN_NTC: temperature resistor selection (optional; logged only in BC-1)

| Item | Value |
|---|---|
| HIL source | Mega D3 → IN1 (5 kΩ, hot), D2 → IN2 (150 kΩ, cold) [D, updated 2026-11-23]. The sketch starts with cold ON [S]. |
| Real Aurelia presented | Pin 18 to pins 14, 22 and 25 = 5.090 VDC. Pin 18 to 15 = 4.416 VDC. Pin 15 to 14 = 0.660 VDC with the real probe at about 181–196 kΩ [M]. Inferred board bias: about 27–29 kΩ from pin 15 to board GND [I]. |
| Conditioning | S10 (A1) HIGH → RX 100 Ω → COM1+COM2 net. Pin-15 net → RB 27 kΩ 1 % to GND-E → RS5 1 kΩ → A0, with 100 nF at A0. At 5 V: hot 4.21 V, cold 0.76 V, missing ≈ 0 V. Thresholds 0.5 VCC and 0.05 VCC. |
| Disconnect | DP3. Insulate the leads if S05 is not bound. |

### S06 OUT_PM, S07 OUT_EV1, S08 OUT_EVL: controller outputs (detector bypass)

| Item | S06 PM | S07 EV1 | S08 EVL (in scope) |
|---|---|---|---|
| Real-run path | Aurelia Outputs pin 5 → detector L3/N3 → SO3 → Mega D26 [D] | Outputs pin 1 → L5/N5 → SO5 → Mega D22 [D] | Outputs pin 6 → L2/N2 → SO2 → Mega D24 [D] |
| Real Aurelia presented | ON 230–237 VAC to neutral [M] | ON 230–237 VAC [M]; OFF read 166.0 VAC unloaded [M] | ON 234.4 VAC; OFF 156.1 VAC unloaded [M] |
| Mega expects | `INPUT_PULLUP`, LOW = ON [S]. Seller pages say the detector SO is LOW with 220 V present; PNP variants exist (R12, unverified). | same | same |
| Emulator must | Pull Mega D26 LOW for PM ON. BC-1 r1: PM = EV1 OR EVL. | Pull D22 LOW for EV1 ON | Pull D24 LOW for EVL ON |
| Adapter part | U1 PC817 | U2 PC817 | U3 PC817 |

**A GPIO cannot drive a mains detector's AC input.** The substitute replaces the detector **output** at the Mega input, and the whole detector stage is BYPASSED for these channels (section 7).

```text
Emulator Dx --RL 680R--+--> U pin1 (anode)    U pin4 (collector) --RC 1k--> TB-M1/2/3 --> Mega D26/D22/D24
                       RPD 47k to GND-E       U pin3 (emitter) -----------> TB-M4 -----> Mega GND (GND-M)
GND-E ------------------- U pin2 (cathode)    Mega internal pull-up 20-50 k to Mega 5 V
```

- **LED current.** (5.0 − 1.2 V) / 680 Ω = 5.6 mA typical, 5.0 mA worst. The Mega pull-up needs at most 0.25 mA. Minimum CTR of 50 % gives at least 2.5 mA of sink, a 10× margin. Mega pin LOW ≤ 0.45 V.
- **RC 1 kΩ** limits a Mega pin mis-set as OUTPUT HIGH to 5 mA.
- **RPD 47 kΩ** holds the LED off while the emulator pin is tri-stated in reset.
- **V4:** RL 470 Ω [P].
- **Do not use** the spare CH3/CH4 of the HIL 817 Module. Their jumpers join input G and output G (R09), and the module sits in the real-run path. *Replaced:* the drawings now use all four channels for outputs, with every jumper OFF ([schedule](06_two_arduino_wiring.md), section 2.3).

| Item | Value |
|---|---|
| Reference | LED side: GND-E. Transistor side: GND-M. |
| Levels | Emulator pin HIGH = ON (Mega pin LOW, telemetry 1). Emulator reset, tri-state or unpowered: OFF. |
| Disconnect point | DP4: detector SO leads lifted |

---

## 6. Emulator pin binding (bound by SIG-1 r2.1)

| ID | Function | V1 Uno-compatible 328P (selected) | V2 Mega 2560 (alternative) | V3 Nano Every | V4 3.3 V board (not used) |
|---|---|---|---|---|---|
| S03 | IN_FLOW_G1 | D2 (INT0) | D2 (INT4) | D2 | PENDING |
| S01 | IN_G1_B1 (line pin 5) | D4 | D4 | D4 | PENDING |
| S02 | IN_G1_B5 (line pin 7) | D5 | D5 | D5 | PENDING |
| S04 | IN_LP | D6 | D6 | D6 | PENDING |
| S09 | DRV_BTN_COM1 (common pin 1) | D7 | D7 | D7 | PENDING |
| S06 | OUT_PM | D8 | D8 | D8 | PENDING |
| S07 | OUT_EV1 | D9 | D9 | D9 | PENDING |
| S08 | OUT_EVL | D10 | D10 | D10 | PENDING |
| S05 | IN_NTC (optional) | A0 | A0 (D54) | A0 | PENDING |
| S10 | DRV_NTC_EXC (optional) | A1 (D15) | A1 (D55) | A1 | PENDING |
| — | Reserved, never used | D0/D1, D13 | D0/D1, D13 | D0/D1, D13 | Strapping/boot pins |

Reserve / no-bind: RSV-01 flow G2 (D3), RSV-02 EV2 (D11), RSV-03 EVHW (D12), RSV-04 G1 B2–B4 (A2–A4), RSV-05 G2 and the HW key (V2 only), RSV-06 heater. RSV-03, RSV-04 and the HW key have been bound since then. See [05 §3](05_signal_table.md).

---

## 7. Bypassed and unexercised stages

| Stage | In emulator runs | Consequence for comparison |
|---|---|---|
| AC detector CH3, CH5, CH2 (L3/L5/L2 inputs, optos, filtering, SO stage) | **BYPASSED**, not tested | Detector latency and 50 Hz ripple, its response to the 156–166 VAC unloaded OFF leakage [M], and its active level are not exercised. The leakage may explain idle `pm = 1` (E17, I-4). The substitute switches within microseconds. |
| AC detector CH1, CH4 | SO leads lifted | `heater = 0` means unbound. `evhw` meant the same until SIG-1 r4; now Uno D12 drives it through 817 channel 4. `ev2` has no detector channel and also reads 0. |
| Relay CH3, CH4, CH8 coil drive and contacts | Exercised | Contacts carry 2.3 mA DC instead of the Aurelia's matrix current or AC LP excitation |
| 817 Module CH1 (flow, up to SIG-1 r3) | Exercised | Output at 5 V and about 0.1 mA through its 3 kΩ, instead of about 11.4 V into a ~1 kΩ board pull-up. The emulator receives pulses the real board rejected (E12/E18). |
| LCA710 (flow, since SIG-1 r4) | Exercised | The same part as in the real-board runs. Its contact switches 5 V at about 0.1 mA instead of the board's 11.4 V pull-up. |
| Mega flow generation, D22/D24/D25/D26 inputs, dashboard | Exercised, unchanged sketch | Mega must run `2f03029` or later (check B9) |

---

## 8. Disconnect points

DP1–DP6, with actions and restore checks, are in [06 §6](06_two_arduino_wiring.md).

| DP | Summary |
|---|---|
| DP1 | Mains plug out; B0 < 1 VAC at the detector L–N screws |
| DP2 | BTN20 harness off the Aurelia, onto TB-E1…E3; unbound pins insulated |
| DP3 | Inputs harness off the Aurelia, onto TB-E4…E9; pins 22/23 insulated |
| DP4 | Detector SO1–SO5 leads lifted to a park header; adapter leads on D26/D22/D24, D25 (since SIG-1 r4) and Mega GND |
| DP5 | Aurelia Outputs (12→1) unplugged (preferred) |
| **DP6 (A1)** | 817 Module CH1 and CH2 input-G/output-G jumpers **OFF** in both run types. All four are OFF in the one-board layout. |

---

## 9. Contention and backfeed

| Condition | Emulator inputs S01–S05 | Mega D22/D24/D26 | Finding |
|---|---|---|---|
| Both running | Normal | Normal | No driver contention: every crossing is a contact or an opto transistor into a pull-up |
| Emulator unpowered, Mega on | Nets float at the dead rail | LEDs dark → HIGH → 0 | Safe; no backfeed |
| Emulator in reset (tri-state, about 0.5 s bootloader) | Not read; S09 tri-state | LEDs dark → OFF | Safe. D13 (bootloader blink) is unused. |
| Mega unpowered, P-X off | Relays off → HIGH; LED off → no pulses | Opto transistors only sink | Safe |
| **Mega unpowered, P-X on** | **[P]** Relay input LEDs are on P-X through the JD-VCC jumper (R13). Current can flow through an IN pin into the unpowered Mega's clamp diode and energize relays: false presses, LP full, or both temperature relays on. | — | Pre-existing in real-board runs too. **Sequence: Mega USB on before P-X; P-X off before Mega USB.** Check B8c. |
| Mega reset (DTR on dashboard connect; Web Serial behavior unknown, R14) | Relays off (tri-state = OFF), no pulses | D2x tri-state | Same as a real-board run |
| Wrong sketch on either board | RS 1 kΩ limits to ≤ 5 mA | RC 1 kΩ limits to ≤ 5 mA | Safe |
| CH1 jumper fitted | — | — | GND-E joins GND-M inside the 817 Module; C4 fails. Remove it (DP6). |
| **Aurelia still connected (rule violated)** | DOS1 11.43 V into the emulator; matrix drive meets S09; Aurelia low-voltage ground joins GND-E | — | Prohibited; Option A prevents it physically |

**Matrix sneak paths** (identical in real-board runs). With BTN20-1 driven LOW, pin 5 is falsely grounded if relays CH5+CH10+CH9, CH6+CH11+CH9 or CH7+CH12+CH9 close together. The sketch has `G1_BUTTON1_ONLY = false` (X1), so these combinations can be commanded.

---

## 10. Verification

**Moved in A1.** The continuity checks (C1–C12, gates C1b, C4, C6, C8 and C10), the bring-up steps (B0–B10, with B0b board identification and B10 clock error added in A1.1) and the restore checks (R1–R3) live in [06_two_arduino_wiring.md](06_two_arduino_wiring.md) §4–§6. Changes from A0:
- C4 now checks that the CH1/CH2 jumpers are OFF.
- New C4c (OUT1 ↔ collector = 3 kΩ), C11 (RL) and C12 (RPD).
- C9 uses RPU3 = 47 kΩ and RS9 = 150 Ω.
- B2 checks the D7/TB-E1 level.
- B5 accepts LOW ≤ 0.6 V (predicted 0.42 V).
- B7 notes the ENV-A keepalive stop at about 3 s.

---

## 11. Disputes and discrepancies found

| # | Terminal or item | Sources in disagreement | Consequence | Status in A1.1 / SIG-1 r2.1 |
|---|---|---|---|---|
| X1 | `G1_BUTTON1_ONLY` | Sketch line 36 has `false`; docs 18, 20 and the Quartus README say `true` | Sneak paths reachable | Open; no edit made |
| X2 | Relay CH8 **COM8 / NO8** (S02) | User correction → BTN20 1/7 against the drawio route → BTN20 2/5 (CIRCUIT_CONNECTIONS §9 rows 44/45) | If the drawio route is right, S02 is G1 key 4 | **Bound to 1/7 (SIG-1 decision 4); PROVISIONAL; gate C1b** |
| X3 | Relay CH6 COM6 / NO6 | COM6 → 3, NO6 → 5 [U] against A47 → 1, A44 → 7 | Would alias G1 B3 onto S02 | C1b covers it |
| X4 | Temperature resistors | tmp extracts (2026-11-20) show 200k/150k; doc 20 and current drawio show 5k/150k | Stale extract | Use doc 20 |
| X5 | Flow timing | Older reference cites a 2000 ms toggle; current source uses 27 ms brew | Flashed version unknown | B9 |
| X6 | Detector SO active level | Sketch LOW = present [S]; seller says LOW = present, with PNP variants (R12) | Real-run baseline only | Open |
| X7 | Relay IN2 / D2 route (S05) | §9 row 2 gap | Optional S05 only | Open |
| **X8 (A1)** | 817 Module OUT1/G and G-G jumper | The map treats OUT1/G as an isolated collector/emitter pair. Bench (E14/E15) and R09 show 3 kΩ in series with the collector and a jumper that joins input G to output G. | S03 pull-up re-selected (47 kΩ, `INPUT`); DP6 added; the real path cannot pull DOS1 low (E12) | Folded into A1; bench confirmation C4/C4c/B5 pending |

---

## 12. Items that depend on an unverified module, harness or board model

1. **Emulator board**: V1 selected by the user (Uno-compatible ATmega328P). The CH340G bridge, the VID:PID and the resonator clock are inferred from the photo and must be confirmed at enumeration (B0b) and by the clock measurement (B10).
2. **817 Module topology**: public description (R09) plus user reports. CH2 jumper state is unknown, and the input resistor is assumed 3 kΩ. Checks C4, C4b, C4c, B5.
3. **Relay module**: model, input circuit and JD-VCC jumper (backfeed, B8c), contact material, coil-contact isolation, and the header-GND / screw-GND tie.
4. **AC detector**: model, SO topology, active level and unpowered-VCC behavior (bypassed here; relevant to the real-run baseline).
5. **Harness termination** (Option A or B) and the BTN20 pin-1 junction (C3).
6. **Relay contact routes** CH6 and CH8 (X2, X3).
7. **Mega flashed version** (B9).
8. **S05 board bias** (inferred 27–29 kΩ).

---

## 13. Facts the behavior and firmware agents must respect

1. **Inputs S01, S02 and S04 are `INPUT_PULLUP` and active LOW.** **S03 is `INPUT` only**; the external 47 kΩ sets the level. S01/S02 pressed = LOW, S04 LOW = WET, S03 LOW = PULSE.
2. **S09 must be driven OUTPUT LOW from `setup()`.** Tri-state in reset means no key is readable (fail-safe).
3. **Keys:** the Mega holds each press for 250 ms. Allow about 5–10 ms of relay operate/release and ≤ 5 ms of bounce [T]; a 20 ms debounce suits. The dashboard expects PM+EV1 within 3 s of a start press. `btn_index` 4 is "Stop" on the dashboard but the continuous key on the board side (BC-1 r1).
4. **Flow (S03):** one acceptance threshold, ≥ 2 ms IDLE then ≥ 2 ms PULSE (BC-1 P06). Mega brew phases are nominally 27 ms and may shrink to about 10 ms; that is margin. The first edge after a start is falling, and the line rests HIGH. Edges settle within about 0.4 ms.
5. **Pulses require PM and EV1 together**, plus dashboard arming and a keepalive within 3 s. Dropping either output disarms Brew until it is re-armed [S].
6. **Outputs S06–S08 are active HIGH at the emulator pin.** Write LOW before `pinMode(OUTPUT)`. Reset or power loss reads OFF at the Mega. Never use D0, D1 or D13.
7. **Opening the emulator's USB serial port resets the board** through DTR → 100 nF (R14; present on the CH340 clone, inferred). Pins tri-state for the reset plus about 0.5 s of bootloader. Open EMU-LOG before a run.
8. In emulator runs, telemetry `ev2` and `heater` = 0 means **unbound**. `evhw` comes from the emulator since SIG-1 r4.
9. **S05 (optional):** drive S10 HIGH, settle ≥ 5 ms, read A0 ratiometrically, classify at 0.5 VCC and 0.05 VCC, and log only.
10. **Clock tolerance:** the clone's 328P clock may be a ceramic resonator, about ±0.5 % (≈ ±0.6 s over 120 s; inferred, to confirm by B10). Timing comparisons against the real board must allow for the measured value.

---

## Revision history

| Revision | Date | Change |
|---|---|---|
| A1.1 note | 2026-12-28 | Pointers to SIG-1 r4 added: hot-water valve on D12 through 817 channel 4, hot-water key on the D5 line, flow through the LCA710. The A1 calculations are unchanged. |
| A1.1 correction | 2026-12-27 | Detector SO4 goes to Mega D27 (Heater Enable, Outputs pin 10), so its lead is lifted from D27 and returned there. No emulator pin changed. |
| A0 | 2026-11-27 | Draft, pre-reconciliation: electrical feasibility, proposed binding, bypass, contention/backfeed, checks C1–C10 and B0–B9. |
| A1.1 | 2026-11-27 | **Board selected by the user**: V1 = Uno-compatible clone, ATmega328P SMD, `arduino:avr:uno`. V2 kept as the alternative; V4 not used. Added clone notes in §3: CH340 enumeration (VID:PID 1A86:7523 typical), identifying the board versus the HIL Mega before any upload, wrong-board protection, DTR auto-reset, and resonator clock ±0.5 % measured by B10. CH340 and resonator are inferred from the photo, to confirm. Pairs SIG-1 r2.1. **No pin, level or part changed.** |
| A1 | 2026-11-27 | Reconciled with SIG-1 r1/r2 and BC-1 r1. S08 in scope. S02 bound to CH8 = BTN20 1/7 with X2 open (gate C1b), and S02 described as the continuous key (R01). One S03 threshold (2 ms/2 ms). S03 re-selected from 10 kΩ to **47 kΩ with `INPUT`** after E14/E15 and R09 showed a 3 kΩ series collector resistor; computed V_LOW 0.42 V / 0.53 V worst, V_HIGH ≥ 4.70 V, rise ≤ 0.4 ms. **CH1/CH2 jumpers OFF = DP6.** Ground decision extended to module jumpers. Research facts added: JD-VCC backfeed (R13), reset tri-state and 0.5 s bootloader (R14/R15), detector polarity variants (R12). Checks moved to 06 §4–§6. X8 added. Uno R3 kept as the provisional target. |
