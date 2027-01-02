# Two-Arduino Wiring Schedule

> **November emulator study.** The setup and assumptions below belong to that run. For the working real board, see the [December bench status](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) and [Group 1 flow result](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result).

> **Five buttons and hot water, December 2026.** [Five Group 1 buttons and hot water](08_group1_five_buttons.md) extends this document. The tables below include SIG-1 r3 (26 December) and SIG-1 r4 (28 December). Where the text differs, use the newer page.

**Terminal schedule for SIG-1 r4 (BC-2 r3 + adapter A1.1)** · first issued 2026-11-27, updated 2026-12-28 · adapter specialist · PROPOSED, not wiring-verified

Drawing: [06_two_arduino_wiring.svg](06_two_arduino_wiring.svg) ([PNG](06_two_arduino_wiring.png)). Breadboard: [06b_ea_breadboard_layout.svg](06b_ea_breadboard_layout.svg) ([PNG](06b_ea_breadboard_layout.png)). With real part photos: [06c_photo_wiring.png](06c_photo_wiring.png) ([credits and limits](06c_photo_wiring.md)). Every conductor in the drawing has a `class="w-<ID>"` attribute that matches a wire ID below. Signal definitions: [05_signal_table.md](05_signal_table.md) (SIG-1 r4). Design basis: [04_adapter_design.md](04_adapter_design.md) (Revision A1.1). HIL wiring authority: [20_current_wiring_map.md](../aurelia-hil/20_current_wiring_map.md) and [CIRCUIT_CONNECTIONS.md](../aurelia-hil/CIRCUIT_CONNECTIONS.md).

**Run type.** This schedule applies only to an **emulator run**. The real Aurelia is unpowered and disconnected, and the HIL Mega sketch is unchanged. One controller per run. Nothing here has been built or measured. The gates in §4 (C1b, C4, C6, C8, C10) and B0 in §5 must pass before the first emulator run.

**PROVISIONAL endpoints** (still provisional in SIG-1 r4): **X2**, the relay CH8 route (H04); the **relay 14 contact screw**, NO14 or NC14 (H18, C1a); the **817 Module topology** (MW08–MW23, DP6); **relay-input backfeed** with P-X on and the Mega unpowered (K01–K03, B8c); the **harness termination** (Option A plug swap or Option B lead transfer, H01–H10); and the **BTN20 pin-1 junction location** (H02/H03, C3).

---

## 1. Devices, designators and parts

| Designator | Device | Terminals used |
|---|---|---|
| EMU | Emulator Arduino. **V1 Uno-compatible ATmega328P + CH340, `arduino:avr:uno`, user-selected** (CH340G and resonator clock inferred from the photo; to confirm). V2 Mega 2560 is the documented alternative with identical pins. V4 3.3 V is not used. | Digital header D2, D4–D10, and D12 for the hot-water valve; analog header A0, A1, and A2–A4 for buttons 2–4; power header 5V, GND. Never D0, D1 or D13. |
| EA | Emulator adapter (perfboard, proposed) | J-EMU (leads to EMU); TB-E1…TB-E12 (contact-side block, GND-E domain; TB-E10…E12 are for buttons 2–4; TB-E10 and TB-E3 also carry the hot-water key); TB-M1…TB-M4 (Mega-side block, GND-M domain); U1–U3 PC817 DIP-4 (pin 1 anode, 2 cathode, 3 emitter, 4 collector) |
| RLY | HIL 16-channel relay module, low-level trigger | Logic header IN1–IN8, IN14, GND; contact screws COM1–COM8, NO1–NO8, COM14, NO14; power screws VCC/GND |
| OPT | HIL "817 Module" PC817 board, four channels | Since SIG-1 r4 all four channels carry emulator outputs. Uno side: IN1–IN4, G in1–G in4. Mega side: OUT1–OUT4, G out1–G out4. Four jumpers, all OFF. |
| LCA | HIL LCA710 solid-state relay (6-pin DIP), the flow interface of the real-board setup | Pins 1 and 2 (LED, Mega side); pins 6 and 4 (contact, Uno side). Pins 3 and 5 stay empty. |
| MEGA | HIL Arduino Mega 2560 (sketch ≥ `2f03029`, unchanged) | Digital header D2–D5, D22–D27, D30–D34, D40; power header GND |
| DET | HIL 8-channel AC detector | Logic header SO1–SO5 leads (lifted), VCC/GND |
| BTN20 harness / Inputs harness | Existing HIL conductors that ran from the relay/OPT screws to the Aurelia BTN20 header and Inputs (13→27) connector | Re-terminated on EA TB-E (Option A or B, **pending**) |

**Adapter parts (values PROPOSED; basis from A1 §5).** VCC-E = emulator 5 V. Device limits: ATmega V_IL ≤ 0.3 VCC, V_IH ≥ 0.6 VCC, pull-up 20–50 kΩ (R15). PC817 CTR 50–400 % at 5 mA (R11).

| Part | Value | Place | Basis |
|---|---|---|---|
| RS1, RS2, RS4 | 1 kΩ | EMU D4/D5/D6 ↔ TB-E2/E3/E4 | Limits a pin mis-set as OUTPUT HIGH into a closed contact to ≤ 5 mA |
| RPU1, RPU2, RPU4 | 2.2 kΩ | TB-E2/E3/E4 node ↔ VCC-E | 2.3 mA contact wetting for silver relay contacts |
| C1, C2, C4 (optional) | 100 nF | Same node ↔ GND-E | τ = 0.22 ms; noise only |
| RS9 | 150 Ω | EMU D7 ↔ TB-E1 | Line LOW ≤ 0.32 V with one key and ≤ 0.6 V with both; limits D7 to ≤ 33 mA if the net is ever driven to 5 V |
| RS11, RS12, RS13 | 150 Ω each | EMU A2/A3/A4 ↔ TB-E10/E11/E12 | Same role as RS9, for buttons 2, 3 and 4 |
| RS3 | 1 kΩ | EMU D2 ↔ TB-E6 | Protection only; no current flows with `INPUT` |
| RPU3 | 47 kΩ | TB-E6 node ↔ VCC-E | Unchanged in SIG-1 r4: the LCA710 contact (≤ 0.5 Ω) pulls the node to about 0 V. The value was chosen for the 817 Module, used up to r3: OPT has 3 kΩ in series with the collector (R09, E14). V_LOW 0.42 V nominal, 0.53 V worst (5.25 V, −5 % RPU3, +5 % 3 kΩ, VCE(sat) 0.2 V). V_HIGH ≥ 4.70 V. A valid LOW needs ≥ 0.08 mA of sink; worst case about 0.2 mA is available (IF ≈ 0.7–1 mA, CTR ≈ 30 %); E15 showed 0.36 mA. |
| C3 | 1 nF (≤ 10 nF) | TB-E6 node ↔ GND-E | Rise to V_IH in about 0.05 ms (τ ≈ 61 µs), plus turn-off of the PC817 (up to r3) or the LCA710 (≤ 0.25 ms, r4). Total ≤ about 0.4 ms with 1 nF and ≤ about 0.7 ms with 10 nF, well under the 2 ms acceptance. |
| R240 | 240 Ω, the operator's recollection, not measured | MEGA D5 ↔ LCA pin 1 | Already fitted in the HIL. LED about 16 mA. The LCA710 closes at ≤ 10 mA; its absolute maximum is 50 mA. |
| RL1–RL3 | 680 Ω (5 V V1/V2) | EMU D8/D9/D10 ↔ U1–U3 pin 1 | IF ≈ 5.6 mA. CTR ≥ 50 % gives ≥ 2.5 mA of sink against a ≤ 0.25 mA Mega pull-up. |
| RPD1–RPD3 | 47 kΩ | RL–anode node ↔ GND-E | Holds the LEDs off while EMU pins float in reset |
| RC1–RC3 | 1 kΩ | U1–U3 pin 4 ↔ TB-M1/M2/M3 | Mega pin LOW ≤ 0.45 V; limits a Mega pin mis-set as OUTPUT HIGH to ≤ 5 mA |
| U1–U3 | PC817 (DIP-4) | Straddles the barrier | 5000 Vrms device; functional SELV-to-SELV isolation |
| RX (optional) | 100 Ω | EMU A1 ↔ TB-E8 | Excitation current limit; 2 % error at 5 kΩ |
| RB (optional) | 27 kΩ 1 % | TB-E9 node ↔ GND-E | Copies the inferred board bias of 27–29 kΩ |
| RS5, C5 (optional) | 1 kΩ, 100 nF | TB-E9 ↔ EMU A0; A0 ↔ GND-E | ADC source charge reservoir |

---

## 2. Schedule A: forward, by wire

Levels are DC volts at the named terminal, measured against the reference given. "Reset / unpowered" covers EMU or Mega in reset or unpowered.

### 2.1 Emulator power and reference

| Wire | Sig | From | To | Ref from / to | Domain | Active / idle / reset-unpowered | Parts and basis | DP | Status |
|---|---|---|---|---|---|---|---|---|---|
| W00a | — | EMU 5V (power header) | EA VCC-E rail (top of RPU1–RPU4; RPU3) | GND-E / GND-E | P-E 5 V | 5 V while EMU powered / 0 V unpowered | Emulator USB. **Not** from P-X. | — | Proposed |
| W00b | — | EMU GND (power header) | EA GND-E rail (TB-E5, TB-E7, U1–U3 pin 2, RPD1–3, RB, C1–C5) | GND-E | P-E | 0 V reference | **No link to GND-M, P-X 0 V, detector N or PE** | — | Proposed |

### 2.2 Inputs to the emulator

| Wire | Sig | From | To | Ref from / to | Domain | Active / idle / reset-unpowered | Parts and basis | DP | Status |
|---|---|---|---|---|---|---|---|---|---|
| W01 | S01 | EMU D4 (digital header) | EA TB-E2 | GND-E / GND-E | P-E 5 V | PRESSED LOW ≤ 0.54 V (≤ 0.81 V with S02 also pressed) / RELEASED HIGH ≈ 5 V / relay open or Mega off: HIGH | RS1 1 kΩ in series; RPU1 2.2 kΩ and C1 (optional) at the TB-E2 node | DP2 | Proposed |
| H01 | S01 | EA TB-E2 | RLY contact screw NO4 (formerly Aurelia BTN20 pos 5) | GND-E / dry contact | P-E | TB-E2: pressed ≈ 0.32 V / idle ≈ 5 V | Harness conductor | DP2 | Selected design [D]; termination A/B **pending** |
| W02 | S09 | EMU D7 (digital header) | EA TB-E1 | GND-E | P-E | LOW for about 0.5 ms in turn with W22–W24, otherwise Hi-Z (SIG-1 r3). While LOW: D7 ≤ 0.1 V; TB-E1 ≤ 0.32 V, ≤ 0.6 V with both keys / reset: Hi-Z, so no key readable | RS9 150 Ω | DP2 | Proposed |
| H02 | S09 | EA TB-E1 | RLY COM4 (formerly BTN20 pos 1) | GND-E / dry contact | P-E | As W02 | Harness | DP2 | Junction location **pending** (C3) |
| H03 | S09 | EA TB-E1 | RLY COM8 (formerly BTN20 pos 1) | GND-E / dry contact | P-E | As W02 | Harness | DP2 | Junction location **pending** (C3) |
| W03 | S02, S15 | EMU D5 (digital header) | EA TB-E3 | GND-E | P-E 5 V | As W01. LOW in the D7 turn is button 5; LOW in the A2 turn is hot water. | RS2 1 kΩ; RPU2 2.2 kΩ; C2 optional | DP2 | Proposed |
| H04 | S02 | EA TB-E3 | RLY NO8 (formerly BTN20 pos 7) | GND-E / dry contact | P-E | As H01 | Harness | DP2 | **PROVISIONAL, X2.** The drawio route ends at BTN20 2/5. Gate C1b. |
| W22 | S11 | EMU A2 (analog header) | EA TB-E10 | GND-E | P-E | As W02, in turn; never driven HIGH. Common of button 2 and hot water. | RS11 150 Ω | DP2 | Proposed, SIG-1 r3 |
| H11 | S11 | EA TB-E10 | RLY COM5 (formerly BTN20 pos 12) | GND-E / dry contact | P-E | As W22 | Harness | DP2 | Proposed; C3b |
| W23 | S12 | EMU A3 (analog header) | EA TB-E11 | GND-E | P-E | As W22 | RS12 150 Ω | DP2 | Proposed, SIG-1 r3 |
| H12 | S12 | EA TB-E11 | RLY COM6 (formerly BTN20 pos 3) | GND-E / dry contact | P-E | As W22 | Harness | DP2 | Proposed; C3b |
| W24 | S13 | EMU A4 (analog header) | EA TB-E12 | GND-E | P-E | As W22 | RS13 150 Ω | DP2 | Proposed, SIG-1 r3 |
| H13 | S13 | EA TB-E12 | RLY COM7 (formerly BTN20 pos 2) | GND-E / dry contact | P-E | As W22 | Harness | DP2 | Proposed; C3b |
| H14 | S01 | EA TB-E2 net (H01) | RLY NO5 (formerly BTN20 pos 5) | GND-E / dry contact | P-E | As H01 | Joined to NO4 by the harness, or by a link NO4 → NO5 at the relay screws | DP2 | Proposed; C3b |
| H15 | S01 | EA TB-E2 net (H01) | RLY NO6 (formerly BTN20 pos 5) | GND-E / dry contact | P-E | As H01 | Joined to NO4 by the harness, or by a link NO5 → NO6 at the relay screws | DP2 | Proposed; C3b |
| H16 | S01 | EA TB-E2 net (H01) | RLY NO7 (formerly BTN20 pos 5) | GND-E / dry contact | P-E | As H01 | Joined to NO4 by the harness, or by a link NO6 → NO7 at the relay screws | DP2 | Proposed; C3b |
| H17 | S15 | EA TB-E10 (breadboard i5) | RLY COM14 (formerly BTN20 pos 13) | GND-E / dry contact | P-E | As W22 | Harness | DP2 | Proposed, SIG-1 r4; C3c |
| H18 | S15 | EA TB-E3 (breadboard i11) | RLY NO14 (formerly BTN20 pos 17) | GND-E / dry contact | P-E | As H04 | Harness | DP2 | **PROVISIONAL**: NO14 or NC14 was never confirmed on our relay board. C1a. |
| W04 | S04 | EMU D6 (digital header) | EA TB-E4 | GND-E | P-E 5 V | WET LOW ≤ 0.24 V / DRY HIGH ≈ 5 V / Mega reset or off: DRY | RS4 1 kΩ; RPU4 2.2 kΩ; C4 optional | DP3 | Proposed |
| H05 | S04 | EA TB-E4 | RLY COM3 (formerly Aurelia Inputs pos 13 LP) | GND-E / dry contact | P-E | TB-E4: wet ≈ 0 V / dry ≈ 5 V | Harness | DP3 | Selected design; termination **pending** |
| W05 | S04 ref | EA TB-E5 | EA GND-E rail | GND-E | P-E | 0 V | — | — | Proposed |
| H06 | S04 ref | EA TB-E5 | RLY NO3 (formerly Inputs pos 14 GND) | GND-E / dry contact | P-E | 0 V | Harness | DP3 | Selected design; termination **pending** |
| W06 | S03 | EMU D2 (digital header; INT0 Uno / INT4 Mega) | EA TB-E6 | GND-E | P-E 5 V | PULSE LOW about 0 V, accept ≤ 0.1 V (SIG-1 r4) / IDLE HIGH ≥ 4.70 V / Mega D5 LOW or Mega off: HIGH (no pulses). **`INPUT` only.** | RS3 1 kΩ; RPU3 47 kΩ; C3 1 nF | DP3 | Proposed; LOW to be measured (B5) |
| H07 | S03 | EA TB-E6 | **LCA pin 6** (formerly Inputs pos 26 DOS1). Up to r3: OPT output screw. | GND-E / LCA contact | P-E | As W06 at the pin | The lead that ran from LCA pin 6 to Inputs pos 26. Contact ≤ 0.5 Ω. | DP3 | Proposed, SIG-1 r4; C4, B5 |
| W07 | S03 ref | EA TB-E7 | EA GND-E rail | GND-E | P-E | 0 V | — | — | Proposed |
| H08 | S03 ref | EA TB-E7 | **LCA pin 4** (formerly Inputs pos 25 GND1). Up to r3: OPT output G. | GND-E / LCA contact | P-E | 0 V | The lead that ran from LCA pin 4 to Inputs pos 25. | DP3 | Proposed, SIG-1 r4; C4 |

### 2.3 Outputs from the emulator (AC-detector bypass)

The drawings and the photo build these outputs on the 817 Module, one channel per signal:

| 817 channel | Signal | Uno side (GND-E) | Mega side (GND-M) | Mega flag | Lifted detector lead |
|---|---|---|---|---|---|
| CH1 | S06 PM | D8 → IN1 (MW08); GND → G in1 (MW09) | OUT1 → D26 (MW10); GND → G out1 (MW11) | `pm` | SO3 |
| CH2 | S07 EV1 | D9 → IN2 (MW12); GND → G in2 (MW13) | OUT2 → D22 (MW14); GND → G out2 (MW15) | `ev1` | SO5 |
| CH3 | S08 EVL | D10 → IN3 (MW16); GND → G in3 (MW17) | OUT3 → D24 (MW18); GND → G out3 (MW19) | `evl` | SO2 |
| CH4 | S14 EVHW (SIG-1 r4) | D12 → IN4 (MW20); GND → G in4 (MW21) | OUT4 → D25 (MW22); GND → G out4 (MW23) | `evhw` | SO1 |

- **Levels.** A Uno pin HIGH is ON. LOW, reset or unpowered is OFF. OUTx to G outx reads ≤ 1.0 V DC when ON (flag 1) and ≥ 4.5 V when OFF (flag 0), held up by the Mega pull-up.
- **Grounds.** The four G in screws go to Uno GND. The four G out screws go to Mega GND through MM04, the only GND-M connection. All four jumpers are OFF (DP6).
- **Parts.** The module's own resistors are used (assumed 3 kΩ, R09). Status: proposed.

The next table is the earlier bare-chip version, U1–U3 on the perfboard. Use it only for a signal whose 817 channel reads above 1.0 V when ON. It has no hot-water channel.

| Wire | Sig | From | To | Ref from / to | Domain | Active / idle / reset-unpowered | Parts and basis | DP | Status |
|---|---|---|---|---|---|---|---|---|---|
| W08 | S06 | EMU D8 (digital header) | EA U1 pin 1 (anode) | GND-E | P-E 5 V | ON HIGH / OFF LOW / reset Hi-Z or off: LED dark = OFF | RL1 680 Ω in series; RPD1 47 kΩ from the RL1–anode node to GND-E | — | Proposed |
| W09 | S06 | EA U1 pin 2 (cathode) | EA GND-E rail | GND-E | P-E | 0 V | — | — | Proposed |
| W10 | S06 | EA U1 pin 4 (collector) | EA TB-M1 | GND-M | Mega 5 V via D26 pull-up | Collector-side level as M01 | RC1 1 kΩ | — | Proposed |
| M01 | S06 | EA TB-M1 | MEGA D26 (digital header), replacing the detector SO3 lead | GND-M | Mega 5 V | D26: PM ON ≤ 0.45 V (`pm` 1) / OFF ≈ 5 V (`pm` 0) / EMU reset or off: ≈ 5 V = OFF | Lead | DP4 | Proposed |
| W11 | S06 | EA U1 pin 3 (emitter) | EA TB-M4 (GND-M) | GND-M | — | 0 V | — | — | Proposed |
| W12 | S07 | EMU D9 (digital header) | EA U2 pin 1 | GND-E | P-E 5 V | As W08 | RL2 680 Ω; RPD2 47 kΩ | — | Proposed |
| W13 | S07 | EA U2 pin 2 | EA GND-E rail | GND-E | P-E | 0 V | — | — | Proposed |
| W14 | S07 | EA U2 pin 4 | EA TB-M2 | GND-M | Mega 5 V | As M02 | RC2 1 kΩ | — | Proposed |
| M02 | S07 | EA TB-M2 | MEGA D22 (digital header), replacing the SO5 lead | GND-M | Mega 5 V | D22: EV1 ON ≤ 0.45 V (`ev1` 1) / OFF ≈ 5 V | Lead | DP4 | Proposed |
| W15 | S07 | EA U2 pin 3 | EA TB-M4 | GND-M | — | 0 V | — | — | Proposed |
| W16 | S08 | EMU D10 (digital header) | EA U3 pin 1 | GND-E | P-E 5 V | As W08 | RL3 680 Ω; RPD3 47 kΩ | — | Proposed (S08 in scope) |
| W17 | S08 | EA U3 pin 2 | EA GND-E rail | GND-E | P-E | 0 V | — | — | Proposed |
| W18 | S08 | EA U3 pin 4 | EA TB-M3 | GND-M | Mega 5 V | As M03 | RC3 1 kΩ | — | Proposed |
| M03 | S08 | EA TB-M3 | MEGA D24 (digital header), replacing the SO2 lead | GND-M | Mega 5 V | D24: EVL ON ≤ 0.45 V (`evl` 1) / OFF ≈ 5 V | Lead | DP4 | Proposed |
| W19 | S08 | EA U3 pin 3 | EA TB-M4 | GND-M | — | 0 V | — | — | Proposed |
| M04 | ref | EA TB-M4 | MEGA GND (power header) | GND-M | — | 0 V | The adapter's only GND-M connection (bare-chip version) | — | Proposed |

### 2.4 Optional temperature path (S05 / S10, logged only)

| Wire | Sig | From | To | Ref from / to | Domain | Active / idle / reset-unpowered | Parts and basis | DP | Status |
|---|---|---|---|---|---|---|---|---|---|
| W20 | S10 | EMU A1 (analog header) | EA TB-E8 | GND-E | P-E 5 V | ON HIGH while sampling (≥ 5 ms) / OFF LOW / reset Hi-Z: no excitation | RX 100 Ω | DP3 | Optional |
| H09 | S10 | EA TB-E8 | RLY COM1 and COM2 (formerly Inputs pos 18) | GND-E / dry contact | P-E | As W20 | Harness | DP3 | Optional; termination **pending** |
| W21 | S05 | EMU A0 (analog header) | EA TB-E9 | GND-E | P-E 5 V | Hot 4.21 V, cold 0.76 V, missing ≈ 0 V (with S10 ON) | RS5 1 kΩ; RB 27 kΩ 1 % from the TB-E9 node to GND-E; C5 100 nF at A0 | DP3 | Optional |
| H10 | S05 | EA TB-E9 | Far ends of the 5 kΩ (from NO1) and 150 kΩ (from NO2) resistors (formerly Inputs pos 15) | GND-E / dry contact | P-E | As W21 | Harness | DP3 | Optional; X7 (D2/IN2 route) open |

### 2.5 Unchanged HIL wiring that the run exercises

| Wire | Sig | From | To | Ref from / to | Domain | Active / idle / reset-unpowered | Parts and basis | DP | Status |
|---|---|---|---|---|---|---|---|---|---|
| K01 | S01 | MEGA D30 | RLY logic header IN4 | GND-M | Mega 5 V / P-X | LOW = ON for 250 ms per press / HIGH = OFF / Mega reset: tri-state = OFF (R15). **Mega unpowered with P-X on: backfeed possible.** | Existing | — | Selected design; backfeed **PROVISIONAL** (B8c) |
| K02 | S02 | MEGA D34 | RLY IN8 | GND-M | Mega 5 V / P-X | As K01 | Existing | — | As K01 |
| K03 | S04 | MEGA D4 | RLY IN3 | GND-M | Mega 5 V / P-X | LOW = full (closed) / HIGH = low (open), the setup default | Existing | — | As K01 |
| K04 | S03 | MEGA D5 | R240 → **LCA pin 1**. Up to r3: OPT input screw. | GND-M | Mega 5 V | HIGH = LED ON (27 ms brew half-period) / LOW = off / Mega reset or off: off | Existing, as in the wiring map. IF ≈ 16 mA with 240 Ω | — | Selected design; resistor value not measured |
| K05 | S05 | MEGA D3 | RLY IN1 (5 kΩ, hot) | GND-M | Mega 5 V / P-X | LOW = ON | Existing | — | Optional |
| K06 | S05 | MEGA D2 | RLY IN2 (150 kΩ, cold) | GND-M | Mega 5 V / P-X | LOW = ON (setup default) | Existing | — | Optional; X7 |
| K07 | — | P-X + / 0 V | RLY power screws VCC / GND | P-X 0 V | P-X 5 V | — | Existing. JD-VCC jumper state **pending** (R13). | — | Selected design |
| K08 | — | MEGA GND | RLY logic header GND | GND-M | — | 0 V | Existing | — | Selected design |
| K09 | — | MEGA GND | **LCA pin 2**. Up to r3: OPT G beside IN1 and IN2. | GND-M | — | 0 V | Existing, as in the wiring map | — | Selected design |
| K10 | — | P-X + / 0 V | DET right VCC / GND | P-X 0 V | P-X | — | Existing | — | Selected design |
| K11 | — | MEGA GND | DET left GND | GND-M | — | 0 V | Existing | — | Selected design |
| K12 | S01 with S11 | MEGA D31 | RLY IN5 (button 2) | GND-M | Mega 5 V / P-X | As K01 | Existing | — | As K01 |
| K13 | S01 with S12 | MEGA D32 | RLY IN6 (button 3) | GND-M | Mega 5 V / P-X | As K01 | Existing | — | As K01 |
| K14 | S01 with S13 | MEGA D33 | RLY IN7 (button 4) | GND-M | Mega 5 V / P-X | As K01 | Existing | — | As K01 |
| K15 | S15 | MEGA D40 | RLY IN14 (hot water ✱) | GND-M | Mega 5 V / P-X | As K01 | Existing | — | As K01 |

### 2.6 Lifted, parked and insulated conductors

| Wire | Sig | From | To | Ref from / to | Domain | Active / idle / reset-unpowered | Parts and basis | DP | Status |
|---|---|---|---|---|---|---|---|---|---|
| L-SO3 | (S06 bypass) | DET SO3 lead | Was MEGA D26 → **park header PH3** (insulated, labelled) | — | — | Not connected | Detector stage bypassed | DP4 | Required for emulator runs |
| L-SO5 | (S07 bypass) | DET SO5 lead | Was MEGA D22 → PH5 | — | — | Not connected | Bypassed | DP4 | Required |
| L-SO2 | (S08 bypass) | DET SO2 lead | Was MEGA D24 → PH2 | — | — | Not connected | Bypassed | DP4 | Required |
| L-SO1 | (S14 bypass) | DET SO1 lead | Was MEGA D25 → PH1 | — | — | Not connected. D25 now has one source, OPT OUT4 (MW22). | Bypassed | DP4 | Required |
| L-SO4 | (RSV-06) | DET SO4 lead | Was MEGA D27 → PH4 | — | — | D27: `heater` 0 = unbound | — | DP4 | Required |
| L-D6 | (RSV-01) | MEGA D6 lead | Was OPT IN2 → insulated | — | — | Not connected. IN2 now has one source, EMU D9 (MW12). | 817 Module version only | DP6 | Required |
| Z01 | RSV-05 | Harness conductors for BTN20 pos 16 and 18 (relay CH9–CH13). Pos 2, 3 and 12 moved to TB-E12, E11 and E10 in SIG-1 r3; pos 13 and 17 moved to TB-E10 and TB-E3 in SIG-1 r4 | Insulated, not connected to EA | — | — | Floating | Prevents stray contacts reaching emulator nets | DP2 | Required |
| Z02 | RSV-01 | Harness for Inputs pos 22 / 23 (OPT G beside OUT2 / OUT2) | Insulated | — | — | Floating | CH2 jumper also OFF (DP6) | DP3, DP6 | Required |
| Z03 | — | Aurelia Outputs (12→1) connector and detector L1–L5/N1–N5 wiring | Unplugged from the unpowered Aurelia, or left on it with mains removed | Machine neutral | Mains (de-energized) | B0 < 1 VAC | Machine domain; never joined to GND-E or GND-M | DP1, DP5 | Required |

---

## 3. Schedule B: reverse, by HIL terminal

The same conductors read from the HIL side toward the emulator. A voltage named here is measured from that terminal to the stated reference, in V DC, during an emulator run.

| HIL terminal (device · connector · terminal) | Former Aurelia endpoint | Sig | Path to the emulator | Emulator terminal | Level at the HIL terminal | Ref |
|---|---|---|---|---|---|---|
| RLY · contact screw · NO4 | BTN20 pos 5 | S01 | H01 → TB-E2 → W01 (RS1) | EMU D4 | Idle ≈ 5 V; pressed ≈ 0.32 V | GND-E |
| RLY · contact screw · COM4 | BTN20 pos 1 | S09 | H02 → TB-E1 → W02 (RS9) | EMU D7 | LOW about 0.5 ms in turn, else Hi-Z | GND-E |
| RLY · contact screw · COM8 | BTN20 pos 1 | S09 | H03 → TB-E1 → W02 | EMU D7 | As COM4 | GND-E |
| RLY · contact screw · NO8 | BTN20 pos 7 (**X2**) | S02 | H04 → TB-E3 → W03 (RS2) | EMU D5 | As NO4 | GND-E |
| RLY · contact screw · COM5 | BTN20 pos 12 | S11 | H11 → TB-E10 → W22 (RS11) | EMU A2 | LOW about 0.5 ms in turn, else Hi-Z | GND-E |
| RLY · contact screw · COM6 | BTN20 pos 3 | S12 | H12 → TB-E11 → W23 (RS12) | EMU A3 | LOW about 0.5 ms in turn, else Hi-Z | GND-E |
| RLY · contact screw · COM7 | BTN20 pos 2 | S13 | H13 → TB-E12 → W24 (RS13) | EMU A4 | LOW about 0.5 ms in turn, else Hi-Z | GND-E |
| RLY · contact screws · NO5, NO6, NO7 | BTN20 pos 5 | S01 | H14, H15, H16 → TB-E2 → W01 (RS1) | EMU D4 | As NO4 | GND-E |
| RLY · contact screw · COM14 | BTN20 pos 13 | S15 (common S11) | H17 → TB-E10 → W22 (RS11) | EMU A2 | As COM5 | GND-E |
| RLY · contact screw · NO14 | BTN20 pos 17 | S15 | H18 → TB-E3 → W03 (RS2) | EMU D5 | As NO8 | GND-E |
| RLY · contact screw · COM3 | Inputs pos 13 | S04 | H05 → TB-E4 → W04 (RS4) | EMU D6 | Dry ≈ 5 V; wet ≈ 0 V | GND-E |
| RLY · contact screw · NO3 | Inputs pos 14 | S04 ref | H06 → TB-E5 → W05 | EMU GND | 0 V | GND-E |
| LCA · pin 6 | Inputs pos 26 | S03 | H07 → TB-E6 → W06 (RS3) | EMU D2 | Idle ≥ 4.70 V; pulse about 0 V (accept ≤ 0.1 V) | LCA pin 4 (= GND-E) |
| LCA · pin 4 | Inputs pos 25 | S03 ref | H08 → TB-E7 → W07 | EMU GND | 0 V | GND-E |
| RLY · contact screws · COM1 + COM2 (optional) | Inputs pos 18 | S10 | H09 → TB-E8 → W20 (RX) | EMU A1 | ≈ 5 V while sampling | GND-E |
| 5 kΩ / 150 kΩ far ends (optional) | Inputs pos 15 | S05 | H10 → TB-E9 → W21 (RS5) | EMU A0 | 4.21 / 0.76 / ≈ 0 V | GND-E |
| MEGA · digital header · D26 | (was DET SO3) | S06 | MW10 → OPT CH1 → MW08. Bare chip: M01 → TB-M1 → W10 (RC1) → U1 → W08 (RL1) | EMU D8 | ON ≤ 1.0 V (bare chip ≤ 0.45 V); OFF ≈ 5 V | GND-M |
| MEGA · digital header · D22 | (was DET SO5) | S07 | MW14 → OPT CH2 → MW12. Bare chip: M02 → TB-M2 → W14 → U2 → W12 | EMU D9 | As D26 | GND-M |
| MEGA · digital header · D24 | (was DET SO2) | S08 | MW18 → OPT CH3 → MW16. Bare chip: M03 → TB-M3 → W18 → U3 → W16 | EMU D10 | As D26 | GND-M |
| MEGA · digital header · D25 | (was DET SO1) | S14 | MW22 → OPT CH4 → MW20 | EMU D12 | ON ≤ 1.0 V; OFF ≈ 5 V | GND-M |
| MEGA · power header · GND | — | ref | MM04 → OPT G out1–G out4 (MW11 / MW15 / MW19 / MW23). Bare chip: M04 → TB-M4 → W11 / W15 / W19 (U1–U3 emitters) | none (isolated by the PC817s) | 0 V | GND-M |
| MEGA · D30 / D34 / D4 / D5 (/ D3, D2) | — | S01 / S02 / S04 / S03 (/ S05) | K01 / K02 / K03 / K04 (/ K05, K06) → relay coil or LCA LED, then across the barrier as above | EMU D4 / D5 / D6 / D2 (/ A0) | LOW = ON (relays); HIGH = ON (D5) | GND-M |
| MEGA · D31 / D32 / D33 | — | S11 / S12 / S13 | K12 / K13 / K14 → relay coils IN5 / IN6 / IN7, then contacts CH5–CH7 | EMU D4, with A2 / A3 / A4 as commons | LOW = ON | GND-M |
| MEGA · D40 | — | S15 | K15 → relay coil IN14, then contact CH14 | EMU D5, with A2 as common | LOW = ON | GND-M |
| MEGA · D27 | (was DET SO4) | RSV-06 | None (L-SO4 parked) | — | ≈ 5 V (pull-up) = unbound | GND-M |

### 3.1 Drawing cross-reference

`drawn` means the ID appears as a `class="w-<ID>"` conductor in the SVG. `text` means the drawing shows it as a note only.

| ID | In SVG | SVG anchor |
|---|---|---|
| `W00a` | drawn | "5V · VCC-E" pin → "VCC-E" |
| `W00b` | drawn | "GND · GND-E" pin → "GND-E" |
| `W01` | drawn | D4 row, RS1, RPU1, TB-E2 |
| `W02` | drawn | D7 row, RS9, TB-E1 |
| `W03` | drawn | D5 row, RS2, RPU2, TB-E3 |
| `W04` | drawn | D6 row, RS4, RPU4, TB-E4 |
| `W05` | drawn | TB-E5 → GND-E symbol |
| `W06` | drawn | D2 row, RS3, RPU3, TB-E6 |
| `W07` | drawn | TB-E7 → GND-E symbol |
| `MW08`, `MW12`, `MW16`, `MW20` | drawn | D8 / D9 / D10 / D12 rows → OPT IN1 / IN2 / IN3 / IN4 |
| `MW09`, `MW13`, `MW17`, `MW21` | drawn | G in1–G in4 → GND-E bus |
| `MW10`, `MW14`, `MW18`, `MW22` | drawn | OUT1 / OUT2 / OUT3 / OUT4 → D26 / D22 / D24 / D25 |
| `MW11`, `MW15`, `MW19`, `MW23` | drawn | G out1–G out4 → GND-M bus |
| `MM04` | drawn | GND-M bus → Mega pin "GND (POWER header)" |
| `W08`–`W19`, `M01`–`M04` | not drawn | Bare-chip version, section 2.3 |
| `W20` | drawn | A1 → RX → TB-E8 (dashed, optional) |
| `W21` | drawn | A0 ← RS5 ← TB-E9, RB (dashed) |
| `W22` | drawn | A2 row, RS11, TB-E10 |
| `W23` | drawn | A3 row, RS12, TB-E11 |
| `W24` | drawn | A4 row, RS13, TB-E12 |
| `H01` | drawn | TB-E2 → NO4 |
| `H02` | drawn | TB-E1 bus → COM4 |
| `H03` | drawn | TB-E1 bus → COM8 |
| `H04` | drawn | TB-E3 → NO8 (orange dashed, X2) |
| `H05` | drawn | TB-E4 → COM3 |
| `H06` | drawn | TB-E5 → NO3 |
| `H07` | drawn | TB-E6 → LCA710 pin 6 |
| `H08` | drawn | TB-E7 → LCA710 pin 4 |
| `H09` | drawn | TB-E8 → COM1+COM2 (dashed) |
| `H10` | drawn | TB-E9 → NO1/NO2 far ends (dashed) |
| `H11` | drawn | TB-E10 → COM5 |
| `H12` | drawn | TB-E11 → COM6 |
| `H13` | drawn | TB-E12 → COM7 |
| `H14` | drawn | TB-E2 bus → NO5 |
| `H15` | drawn | TB-E2 bus → NO6 |
| `H16` | drawn | TB-E2 bus → NO7 |
| `H17` | drawn | TB-E10 → COM14 |
| `H18` | drawn | TB-E3 → NO14 |
| `K01` | drawn | D30 → coil IN4 |
| `K02` | drawn | D34 → coil IN8 |
| `K03` | drawn | D4 → coil IN3 |
| `K04` | drawn | D5 → 240 Ω → LCA710 pin 1 |
| `K05` | drawn | D3 → IN1 (dashed) |
| `K06` | drawn | D2 → IN2 (dashed) |
| `K12` | drawn | D31 → coil IN5 |
| `K13` | drawn | D32 → coil IN6 |
| `K14` | drawn | D33 → coil IN7 |
| `K15` | drawn | D40 → coil IN14 |
| `L-SO3` | drawn | Detector box, "SO3 to D26: DISCONNECTED", red × |
| `L-SO5` | drawn | "SO5 to D22: DISCONNECTED" |
| `L-SO2` | drawn | "SO2 to D24: DISCONNECTED" |
| `L-SO1` | drawn | "SO1 to D25: DISCONNECTED" |
| `L-D6` | drawn | "D6 → IN2: lead REMOVED" |
| `L-SO4` | text | "SO4 also lifted (D27 unbound)" |
| `K07` | text | P-X box |
| `K08` | text | Mega box "sketch unchanged"; Grounds box |
| `K09` | drawn | LCA710 pin 2 → GND-M |
| `K10` | text | P-X box (detector logic power not drawn) |
| `K11` | text | Grounds box |
| `Z01` | text | Aurelia box: "pins 16, 18 insulated" |
| `Z02` | text | Aurelia box: "pins 22 / 23: leads off OUT2 / G, insulated" |
| `Z03` | text | Aurelia box: DP1, DP5 |

---

## 4. De-energized continuity checks

Every source must be off: mains plug out, Mega USB out, emulator USB out and P-X off. Use DMM continuity or ohms. **OL** means open on the 20 MΩ range or the meter maximum. Measure EA parts with the emulator unplugged from J-EMU. **Gates** (must pass before any emulator run): C1b, C4, C6, C8, C10.

| Check | Probe points | Accept | If different |
|---|---|---|---|
| C1a | RLY COM4 ↔ NO4; COM8 ↔ NO8; COM3 ↔ NO3; COM14 ↔ NO14 (relays off). Measure relay 14 on the two leads before they go into the breadboard. | OL | Something still bridges the contacts (Aurelia, button panel, mis-wire). Stop. If only relay 14 reads ≤ 1 Ω, its lead is on NC14: move it to NO14. |
| **C1b (gate, X2)** | RLY COM8 screw ↔ BTN20-harness conductor pos 1; NO8 screw ↔ pos 7. Also COM4 ↔ pos 1, NO4 ↔ pos 5, COM6 ↔ pos 3, NO6 ↔ pos 5. | Each ≤ 1 Ω; COM8 ↔ pos 2 and NO8 ↔ pos 5 OL | If NO8 reads to pos 5, the drawio route is the real wiring and S02 would be G1 key 4. Do not run; report it. |
| C2 | Each of COM3, NO3, COM4, NO4, COM8, NO8, COM14, NO14 ↔ RLY logic header GND, RLY power screw VCC, MEGA GND | OL | Contact side not isolated |
| C3 | COM4 screw ↔ COM8 screw (also ↔ COM9, COM13) | ≤ 1 Ω: junction is in the harness. OL: it was at the Aurelia pin. | If OL, add the COM4–COM8 join on TB-E1 (H02 and H03 already land there) |
| **C3b (buttons 2–4)** | Relays off. NO4 ↔ NO5 ↔ NO6 ↔ NO7. Then COM4 ↔ COM5 ↔ COM6 ↔ COM7, every pair. | NO screws: ≤ 1 Ω. COM screws: OL. | NO open: link NO4 → NO5 → NO6 → NO7. COM joined: separate them, or the Uno cannot tell the buttons apart. |
| C3c (hot water) | With H17 and H18 fitted, relays off: COM14 ↔ COM5; NO14 ↔ NO8. | ≤ 1 Ω each | A relay 14 lead is in the wrong breadboard row (it belongs in row 5 and row 11). |
| **C4 (gate, DP6)** | OPT G in1–G in4 ↔ G out1–G out4. LCA pins 1 and 2 ↔ LCA pins 4 and 6. | OL (all four jumpers OFF) | Remove the jumper. With one fitted, GND-E joins GND-M inside OPT. LCA not open: check its leads, then replace the part. |
| C4b | LCA pin 6 ↔ pin 4, leads off the breadboard, both meter polarities, LED unpowered | OL or ≥ 1 MΩ | Leads on the wrong pins, or a contact stuck closed. Fix it before S03 can work. |
| C4c | OPT OUTx screw ↔ PC817 chip pin 4 (collector) of the same channel | 2.85–3.15 kΩ (the "302" resistor, R09/E14) | Topology differs from the public description; recompute the ON level of step B6 |
| C4d | OPT IN1–IN4 and G in1–G in4 ↔ MEGA GND; LCA pins 4 and 6 ↔ MEGA GND | OL | The two sides are not isolated |
| C4e | MEGA D5 ↔ LCA pin 1 | 228–252 Ω (240 Ω ± 5 %) | Not the resistor we expect. Below 190 Ω the LED takes more than 20 mA, the most an Arduino pin should supply. Above 330 Ω it can get less than the 10 mA the LCA710 may need. |
| **C6 (gate, DP4)** | MEGA D22, D24, D25, D26, D27 ↔ the parked SO5, SO2, SO1, SO3, SO4 lead ends | OL | Bypass incomplete |
| C7 | 817 Module version: EMU D8 / D9 / D10 / D12 ↔ IN1 / IN2 / IN3 / IN4; OUT1 / OUT2 / OUT3 / OUT4 ↔ MEGA D26 / D22 / D24 / D25; G in1–G in4 ↔ EMU GND; G out1–G out4 ↔ MEGA GND | ≤ 1 Ω each | Wrong screw or pin |
| C7b (bare chips only) | U1/U2/U3 pin 3 ↔ TB-M4; U pin 4 ↔ TB-M1/M2/M3; TB-M1/M2/M3 ↔ MEGA D26/D22/D24; TB-M4 ↔ MEGA GND | ≤ 1 Ω; 1.00 kΩ ± 5 %; ≤ 1 Ω; ≤ 1 Ω | Wrong part or route |
| **C8 (gate)** | EMU GND ↔ MEGA GND (both USB out, adapter connected); EA GND-E rail and VCC-E rail ↔ every OPT output screw. Bare chips: the rails ↔ TB-M1…TB-M4; U pins 1/2 ↔ U pins 3/4 | OL | The adapter links GND-E and GND-M; find it |
| C9 | J-EMU D4 ↔ TB-E2, D5 ↔ TB-E3, D6 ↔ TB-E4, D2 ↔ TB-E6: 1.00 kΩ. TB-E2/E3/E4 ↔ J-EMU 5V: 2.2 kΩ. TB-E6 ↔ J-EMU 5V: 47 kΩ. J-EMU D7 ↔ TB-E1, A2 ↔ TB-E10, A3 ↔ TB-E11, A4 ↔ TB-E12: 150 Ω. TB-E5, TB-E7 ↔ J-EMU GND: ≤ 1 Ω. | ± 5 % (≤ 1 Ω for links) | Wrong part or route |
| C10 (gate) | EMU GND and EA GND-E ↔ DET N1–N5 screws and ↔ Aurelia Power Input "−" | OL | Machine neutral reached the logic side. Stop. |
| C11 (bare chips only) | J-EMU D8 ↔ U1 pin 1 (also D9/U2, D10/U3) | 680 Ω ± 5 % | Wrong RL |
| C12 (bare chips only) | U1 pin 1 ↔ J-EMU GND, black lead on pin 1 (LED reverse-biased); also U2, U3 | 47 kΩ ± 5 % | Wrong RPD, or LED fitted backwards |

---

## 5. Low-voltage bring-up observations

There is no mains anywhere and the Aurelia is disconnected. Each step reads DC volts unless stated. Every voltage names both probe points.

| Step | Action | Probe points and units | Accept | If different |
|---|---|---|---|---|
| B0 (gate) | Before connecting the emulator, with mains unplugged | AC V: DET L3 ↔ N3, L5 ↔ N5, L2 ↔ N2 screw terminals | < 1 VAC each | Stop. Mains is still present. |
| B0b | Identify the boards. Plug in the emulator USB alone and run `arduino-cli board list`; then the HIL Mega alone. | COM port and VID:PID of each, from `board list` or Windows Device Manager | Emulator shows as "USB-SERIAL CH340" (typically VID:PID `1A86:7523`, inferred) with no board name. The HIL Mega is on a different, recorded COM port. Label both cables and USB ports. | Same VID:PID on both: rely on the fixed, labelled USB port. Before any future upload, confirm the target COM port. A wrong-board upload still fails on protocol (STK500v1 vs v2) and signature (328P vs 2560). |
| B1 | Mega USB on, then P-X on (that order). Emulator still unplugged. | Listen and watch: only relay CH2 (cold) energizes at `setup()` | No other relay on | Check the Mega sketch (B9) or backfeed |
| B2 | Emulator USB on with the current sketch (`EMU-G1K5-HW fw9`, SIG-1 r4). Then dashboard `btn_press g1 0`. | V: EMU D7 ↔ EMU GND; TB-E1 ↔ EMU GND; EMU D4 ↔ EMU GND at idle; emulator log during the press | D4 4.7–5.1 V idle; one press logged (`KEY k=B1`), LOW for 230–270 ms. D7 and TB-E1 are scanned in SIG-1 r3, so a meter shows no steady LOW | No press: S09 not driven, or C1b. Press on the wrong input: X2. |
| B3 | `btn_press g1 4` (S02; dashboard "Stop", board-side continuous key) | V: EMU D5 ↔ EMU GND; log | As B2, on D5 only | D4 also changes: relay 8 lands on line 5 (X2). Stop. |
| B3b | `btn_press g1 1`, then `g1 2`, then `g1 3` (buttons 2, 3, 4), letting each dose finish | Emulator log | `KEY k=B2`, `k=B3`, `k=B4`, each ending with its own `DOSE_DONE` ([doses](08_group1_five_buttons.md#2-doses)) | Wrong `k`: two COM leads swapped. No `KEY` line: that COM lead or resistor. |
| B3c | `btn_press hw 0` (the ✱ key), with the level full and PM and EVL off | Emulator log; telemetry `evhw`, `pm`, `ev1`, `evl` | `KEY k=HW act=START` and `HW_ON`, then `HW_DONE cause=C5` after 9 s (P34). `evhw` and `pm` are 1 for about 9 s; `ev1` and `evl` stay 0. | `k=B2` or `k=B5`: a relay 14 lead is in the wrong row (C3c). PM without EVHW: MW20 or MW22. `KEY_HOLD k=HW` after power-up: the lead is on NC14 (C1a). |
| B4 | `set_lp full`, then `set_lp low` | V: EMU D6 ↔ EMU GND | Full ≤ 0.4 V steady; low ≥ 4.5 V | Check H05/H06 and C1a |
| B5 | `set_flow1 meter_test` (2 s phases, 12 s) | V: EMU D2 ↔ EMU GND; V: MEGA D5 ↔ MEGA GND | D2 idle ≥ 4.7 V; LOW ≤ 0.1 V (predicted about 0 V) whenever D5 ≈ 5 V; returns HIGH after 12 s | D2 never goes LOW: measure V DC, LCA pin 1 ↔ pin 2, while D5 is HIGH. 0.9–1.4 V: the LED works, so check pins 6 and 4. About 0 V: check D5, R240 and Mega GND. About 5 V: the LED is open or reversed. |
| B6 | Emulator S06 HIGH, then LOW. Same for S07 → D22, S08 → D24 and S14 → D25. | V: MEGA D26 ↔ MEGA GND; telemetry `pm` / `ev1` / `evl` / `evhw` | ON ≤ 1.0 V through the 817 Module (≤ 0.5 V with bare chips) and value 1; OFF ≥ 4.5 V and value 0 | LOW not reached: wrong screw (C7), RL/LED orientation on bare chips (C11, C12), or the SO lead still connected (C6) |
| B7 | Emulator asserts PM + EV1 (EVL off); dashboard arms `set_flow1 good` | Emulator accepted-pulse count over 2 s windows; telemetry `flow1_mode` | 17–19 Hz while pulses run. Without keepalive (ENV-A) the Mega stops pulses about 3 s after arming (≈ 56 pulses; an environment fact, not a fault). Dropping EV1 stops pulses within about 30 ms and `flow1_mode` → `no_flow`. | No pulses: Mega not reading `pm && ev1` (B6), or an old sketch (B9) |
| B8 | (a) Unplug emulator USB while running. (b) P-X off, then Mega USB out, with the emulator running. (c) Mega USB out and P-X on, Aurelia still disconnected. | (a) Telemetry. (b) Emulator log. (c) V: MEGA 5V pin ↔ MEGA GND; relay LEDs. | (a) `pm = ev1 = evl = evhw = 0` within 500 ms. (b) Inputs RELEASED / DRY / no pulses. (c) < 0.5 V and no relay on. | (c) failing confirms relay-input backfeed (**PROVISIONAL** item). Record it and keep the sequencing rule. |
| B9 | Read one Mega telemetry line | Field list | Contains `flow1_mode` (sketch ≥ `2f03029`) | Older sketch: no water gating. Flash decision goes to the orchestrator. |
| B10 | **Measure the emulator clock error.** The clone's 328P clock may be a ceramic resonator, about ±0.5 % (inferred). Open EMU-LOG before the run (DTR reset). Log both serial streams on the Pi with host receive timestamps for at least 120 s. | Serial timestamps, ms: EMU-LOG `millis()` stamps and Mega telemetry `t_ms`, each against the Pi host clock. Report each board's error in ppm and in ms per 120 s. | Error recorded for both boards. Expected within ±0.5 % (≤ ±600 ms per 120 s). The emulator-to-Mega difference is the figure used for timing comparisons. | Above ±0.5 %: report it to the behavior/validation owners, because it bears on the P08 3 s window and P12 120 s cut-off tolerances (BC-1 §6.2). It is not an adapter fault. |

---

## 6. Disconnect points and restore

| DP | Emulator-run action | Restore for a real-board run | Restore check |
|---|---|---|---|
| DP1 | Machine/board mains plug out; B0 | After DP2–DP6 are restored | — |
| DP2 | BTN20 harness off the Aurelia; H01–H04 onto TB-E1…E3; H11–H13 onto TB-E10…E12; H17 onto TB-E10 and H18 onto TB-E3; Z01 insulated | Back onto the Aurelia BTN20 (COM14 → pos 13, NO14 → pos 17) | R1: TB-E1…E3 and TB-E10…E12 empty; GND-E ↔ any relay contact OL |
| DP3 | Inputs harness off the Aurelia; H05–H08 onto TB-E4…E7 (H09/H10 optional). H07 and H08 are the leads of LCA pins 6 and 4. Z02 insulated | Back onto the Aurelia Inputs connector (LCA pin 6 → pos 26, pin 4 → pos 25) | R1 |
| DP4 | SO1–SO5 leads lifted to park header PH1–PH5; MW10, MW14, MW18 and MW22 fitted to D26/D22/D24/D25; MM04 to Mega GND (bare chips: M01–M04) | All of them removed; SO1–SO5 back on D25/D24/D26/D27/D22 | R2: MEGA D26 ↔ SO3 ≤ 1 Ω (same for each pair); MEGA D26 ↔ OPT OUT1 OL (same for D22, D24, D25) |
| DP5 | Aurelia Outputs (12→1) unplugged (preferred) | Re-fit | — |
| DP6 | All four 817 Module jumpers **OFF** (CH1 and CH2 removed 2026-11-23 per E14; confirm all with C4). Mega D6 off IN2 (L-D6). | **Stay OFF.** The real run needs them off too (map: output G must not join Arduino GND). Take every Uno lead off the module, then put the Group 2 leads (D6, OUT2 and its G) back where they were. | R3: C4 again before the real run |

For a real-board run, the detector SO active level is a seller claim (LOW = 220 V present; PNP variants exist, R12). It is unverified and stays outside this emulator schedule.

---

## 7. Provisional items carried by SIG-1 r4

| Item | Affected wires | Closes by |
|---|---|---|
| X2: relay CH8 route (user correction 1/7 vs drawio 2/5) | H04, W03, K02 | C1b (gate), then B3 |
| 817 Module topology: 3 kΩ series collector resistor, 3 kΩ + LED input, G-to-G jumper. Public description (R09), bench-unverified. | MW08–MW23, DP6 | C4, C4c, B6 |
| Relay 14 contact screw: NO14 or NC14 | H18 | C1a, then B3c |
| LCA710 series resistor: 240 Ω is the operator's recollection | K04 | C4e, then B5 |
| Hot-water time: 9 s is the user's choice. The time programmed on the real board is probably longer. | none (P34 in the sketch) | `HOT_WATER_001` on the real board, before the two are compared |
| Relay-input backfeed with P-X on and the Mega unpowered (JD-VCC, R13) | K01–K03, K05–K07, K12–K15 | B8c; sequencing rule until then |
| Harness termination: Option A plug swap or Option B lead transfer | H01–H18, Z01, Z02 | User input; C1b, C3 |
| BTN20 pin-1 junction location | H02, H03 | C3 |
| Emulator board details: CH340G bridge, VID:PID, DTR auto-reset and resonator clock (inferred from the photo; V1 itself is user-selected) | EMU (all W rows), B0b, B10 | Enumeration (B0b) and clock measurement (B10) |

## Revision history

| Version | Date | Change |
|---|---|---|
| Schedule for SIG-1 r4 | 2026-12-28 | Hot water. Added H17, H18, K15, MW20–MW23, checks C3c and C4e and step B3c. The flow path (H07, H08, K04, K09) moved from the 817 Module to the LCA710, which freed 817 CH4 for EVHW on Mega D25. Section 2.3 now lists the 817 Module wires the drawings use (MW08–MW23, MM04); the bare-chip table is kept as the fallback. Z01 keeps only pos 16 and 18. |
| SIG-1 r3 correction | 2026-12-27 | L-SO4, C6 and DP4: the SO4 lead comes off Mega D27 and goes back to D27 (Heater Enable). The drawing note changed to match. |
| Schedule for SIG-1 r3 | 2026-12-26 | Added buttons 2–4: W22–W24, H11–H16, K12–K14, RS11–RS13, TB-E10…E12, checks C3b and B3b. D7 is scanned instead of steadily LOW. Z01 keeps only pos 13, 16, 17, 18. No existing wire moved. |
| Schedule for SIG-1 r2.1 | 2026-11-27 | Board selected by the user (V1 Uno-compatible ATmega328P + CH340, `arduino:avr:uno`); V4 dropped. Added B0b (board identification by COM port and VID:PID) and B10 (emulator clock error versus the Mega and host). Revision labels moved to SIG-1 r2.1 / A1.1. **No wire, terminal, part or level changed.** |
| Schedule for SIG-1 r2 | 2026-11-27 | First terminal schedule (forward and reverse) for SIG-1 r2 / BC-1 r1 / adapter A1. Continuity checks C1–C12 and bring-up B0–B9 carried over from A0 and updated: S03 47 kΩ with `INPUT`, DP6 jumpers, S08 in scope, S02 continuous-key wording, reset tri-state (R15). Drawing conductors tagged with wire IDs. |
