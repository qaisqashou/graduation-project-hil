# Emulator Signal Table

> **November emulator study.** The setup and assumptions below belong to that run. For the working real board, see the [December bench status](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) and [Group 1 flow result](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result).

> **Five buttons and hot water, December 2026.** [Five Group 1 buttons and hot water](08_group1_five_buttons.md) extends this document. The rows below include SIG-1 r3 (26 December) and SIG-1 r4 (28 December). Where the text differs, use the newer page.

**SIG-1 r4 (pairs with BC-2 r3 and adapter A1.1)** · base table r2.1 of 2026-11-27, updated 2026-12-28 · agreed reconciliation table, PROPOSED (not wiring-verified)

This is the single versioned table that binds the logical contract ([03_behavior_contract.md](03_behavior_contract.md), BC-1 r1 §2) to the physical adapter ([04_adapter_design.md](04_adapter_design.md), Revision A1.1). SIG-1 r2 changed only meaning cells and labels relative to r1. SIG-1 r2.1 records the user's board selection. **No pin, level or part changed in either.** Wiring: [06_two_arduino_wiring.md](06_two_arduino_wiring.md) and [06_two_arduino_wiring.svg](06_two_arduino_wiring.svg). Evidence rows E## are in [01_evidence.md](01_evidence.md); research rows R## are in [02_research.md](02_research.md).

**Fixed reconciliation decisions (orchestrator, SIG-1 r1; carried into r2 and r2.1; decision 6 updated in r2.1):**
1. S08 OUT_EVL is in scope, on D10. Start-up refill uses EVL + PM, and without S08 the dashboard's pump-alone check (ENV-16) trips.
2. S03 has one acceptance threshold. A pulse counts after ≥ 2 ms IDLE followed by ≥ 2 ms PULSE (BC-1 P06). Mega brew phases are nominally 27 ms and may shrink to about 10 ms. That is margin, not a second threshold.
3. S05 and S10 are optional and logged only. Pins A0 and A1 are reserved for them.
4. S02 is bound to relay CH8 = BTN20 pins 1/7, per the [wiring map](../aurelia-hil/20_current_wiring_map.md) L22 and the user correction ([CIRCUIT_CONNECTIONS](../aurelia-hil/CIRCUIT_CONNECTIONS.md) L622–623). The drawio route to BTN20 2/5 (X2) stays open. **Check C1b must close it before any emulator run.**
5. S09 is D7, OUTPUT LOW from `setup()`. It is Hi-Z during reset, which means no key press can be read.
6. **V1 selected by the user (2026-11-27):** an Arduino Uno-compatible clone, ATmega328P (SMD/TQFP), 5 V, FQBN `arduino:avr:uno`. The USB-serial chip is a CH340G **inferred from the photo layout** (markings not legible; to confirm). V2 Mega 2560 remains the documented alternative with the same pin numbers. V4 (3.3 V) is not used.

Electrical limits used [T, R15]: ATmega328P/2560 V_IL ≤ 0.3 VCC (1.43 V at 4.75 V), V_IH ≥ 0.6 VCC (3.0 V at 5 V), internal pull-up 20–50 kΩ, 40 mA absolute maximum per pin. All pins tri-state during reset, followed by about 0.5 s of bootloader (R14).

---

## 1. Logical meaning and emulator pin

Direction is from the controller (emulator) perspective. The "Meaning" and "Logical active / idle" columns are copied from BC-1 r1 §2.

| ID | Name | Dir | Meaning (BC-1 §2) | Logical active / idle (BC-1 §2) | V1 Uno-compatible 328P (selected) | V2 Mega 2560 (alternative) | Level at emulator pin: active / idle / reset or unpowered | pinMode and pull-up |
|---|---|---|---|---|---|---|---|---|
| S01 | IN_G1_B1 | IN | Group 1 key 1, a dose key (real board: BTN20 pin 1 ↔ pin 5) | PRESSED / RELEASED | D4 | D4 | LOW ≤ 0.54 V (≤ 0.81 V with S02 also pressed) / HIGH ≈ 5 V / relay open, so HIGH. During emulator reset S09 is Hi-Z, so no press can be read. | `INPUT_PULLUP` plus external RPU1 2.2 kΩ (net side) |
| S02 | IN_G1_B5 | IN | Group 1 key 5 = **continuous-coffee key** by family convention (R01). Dashboard label "Stop", `btn_index 4` (E23), is a separate dashboard-side meaning. Real board: BTN20 pin 1 ↔ pin 7 (**mapping to the continuous key inferred**, R01 §1.2). | PRESSED / RELEASED | D5 | D5 | As S01 | `INPUT_PULLUP` plus RPU2 2.2 kΩ |
| S03 | IN_FLOW_G1 | IN | Group 1 flowmeter (DOS1), open-collector class (R08, I-1) | PULSE (line pulled to its reference) / IDLE (line pulled up) | D2 (INT0) | D2 (INT4) | SIG-1 r4, through the LCA710: LOW about 0 V (accept ≤ 0.1 V) / HIGH ≥ 4.70 V / Mega D5 LOW or Mega unpowered, so HIGH (no pulses). Up to r3, through the 817 Module: LOW 0.42 V nominal, 0.53 V worst. | **`INPUT` only, never `INPUT_PULLUP`.** The LCA710 would allow a pull-up, but the 817 Module would not (LOW up to about 1.31 V worst). External RPU3 47 kΩ. |
| S04 | IN_LP | IN | Boiler level probe | WET (level OK) / DRY (level low, demands refill; also the HIL default and Mega-reset state, ENV-08) | D6 | D6 | WET = LOW ≤ 0.24 V / DRY = HIGH ≈ 5 V / Mega reset or unpowered: relay open, so HIGH = DRY | `INPUT_PULLUP` plus RPU4 2.2 kΩ |
| S05 | IN_NTC (optional) | IN | Boiler temperature class | — / — (analog HOT, COLD or MISSING; logged only) | A0 | A0 (D54) | With S10 HIGH: hot 4.21 V (≈ 861 counts), cold 0.76 V (≈ 156), missing ≈ 0 V | Analog input, no pull-up. Classify > 0.5 VCC = HOT, 0.05–0.5 VCC = COLD, < 0.05 VCC = MISSING. |
| S06 | OUT_PM | OUT | Pump motor. Representation: S06 = S07 OR S08 OR S14 (BC-1 r1 §4.2, with hot water added in BC-2 r2). | ON / OFF | D8 | D8 | ON = HIGH / OFF = LOW / reset Hi-Z or unpowered: LED dark, so OFF | `OUTPUT`. Write LOW before `pinMode`. RPD1 47 kΩ holds OFF while the pin floats. |
| S07 | OUT_EV1 | OUT | Group 1 solenoid valve | ON / OFF | D9 | D9 | As S06 | As S06 (RPD2) |
| S08 | OUT_EVL | OUT | Boiler fill valve | ON / OFF | D10 | D10 | As S06 | As S06 (RPD3) |
| S14 | OUT_EVHW | OUT | Hot-water valve (SIG-1 r4) | ON / OFF | D12 | D12 | As S06 | As S06. No pull-down fitted: the 817 Module LED stays dark while the pin floats. |
| S15 | IN_HW | IN | Hot-water key ✱ (SIG-1 r4). Real board: BTN20 pin 13 ↔ pin 17. | PRESSED / RELEASED | D5, read while S11 (A2) is LOW | Same | As S02, but only in the A2 turn. In the D7 turn, LOW on D5 is key 5. | As S02 |
| S09 | DRV_BTN_COM1 | OUT (aux) | Common for S01/S02 sensing | ASSERTED (from `setup()`) / RELEASED during reset (tri-state, R15): no key can read PRESSED | D7 | D7 | ASSERTED = LOW (≤ 0.1 V at the pin; BTN20-1 net ≤ 0.32 V for one key, ≤ 0.6 V for both) / reset: tri-state | `OUTPUT` LOW from `setup()` |
| S11 | DRV_BTN_COM12 | OUT (aux) | Common for Group 1 key 2 (SIG-1 r3; the key is read on S01) | In turn / Hi-Z | A2 | A2 | LOW for about 0.5 ms in turn / Hi-Z / reset: Hi-Z. Never HIGH. | Switched between `OUTPUT` LOW and `INPUT`. S09 is scanned the same way in SIG-1 r3. |
| S12 | DRV_BTN_COM3 | OUT (aux) | Common for Group 1 key 3 (SIG-1 r3; the key is read on S01) | In turn / Hi-Z | A3 | A3 | LOW for about 0.5 ms in turn / Hi-Z / reset: Hi-Z. Never HIGH. | Switched between `OUTPUT` LOW and `INPUT`. S09 is scanned the same way in SIG-1 r3. |
| S13 | DRV_BTN_COM2 | OUT (aux) | Common for Group 1 key 4 (SIG-1 r3; the key is read on S01) | In turn / Hi-Z | A4 | A4 | LOW for about 0.5 ms in turn / Hi-Z / reset: Hi-Z. Never HIGH. | Switched between `OUTPUT` LOW and `INPUT`. S09 is scanned the same way in SIG-1 r3. |
| S10 | DRV_NTC_EXC (optional) | OUT (aux) | Excitation for reading S05 | ON while sampling (≥ 5 ms per sample; proposed one sample per 500 ms) / OFF | A1 | A1 (D55) | ON = HIGH / OFF = LOW / reset: Hi-Z (no excitation) | `OUTPUT` |

## 2. HIL-side endpoint, conditioning and status

Rows S06–S08 describe the bare-chip version (U1–U3). The drawings and the photo use 817 Module channels 1–3 for them instead ([schedule](06_two_arduino_wiring.md), section 2.3).

| ID | HIL-side endpoint (Mega pin → module · channel · terminal; former Aurelia connector · pin) | HIL-side reference | Conditioning (adapter A1) | Bypassed stage | Verification status | Refs |
|---|---|---|---|---|---|---|
| S01 | Mega D30 → 16-ch relay IN4 (LOW = ON) → contacts **COM4 / NO4** (formerly Aurelia BTN20 pin 1 / pin 5) | Coil side GND-M. The contacts are dry and float until the adapter references them to GND-E. | NO4 → TB-E2 → RS1 1 kΩ → D4. RPU1 2.2 kΩ to VCC-E (2.3 mA wetting). C1 100 nF optional. COM4 → TB-E1 (S09). | None | Selected design [D], user-confirmed pins [U]. No route discrepancy. Contacts not bench-checked (C1a, C2). | Map L18; doc 15 button table; A1 §5 |
| S02 | Mega D34 → relay IN8 → **COM8 / NO8** (formerly BTN20 pin 1 / pin 7) | As S01 | NO8 → TB-E3 → RS2 1 kΩ → D5. RPU2 2.2 kΩ. COM8 → TB-E1. | None | **X2 OPEN:** the drawio route (A42/A41 → pin 2, A43/A32 → pin 5) disagrees. C1b must pass before any run; B3 confirms it functionally. | Map L22; CIRCUIT_CONNECTIONS L622–623, §9 rows 44/45 |
| S03 (SIG-1 r4) | Mega D5 → 240 Ω → **LCA710 pin 1** (HIGH = LED on); pin 2 → Mega GND. Contact **pin 6 / pin 4** (formerly Aurelia Inputs pin 26 DOS1 / pin 25 GND1) | LED side GND-M. Contact side GND-E. | Pin 6 → TB-E6 → RS3 1 kΩ → D2. RPU3 47 kΩ to VCC-E. C3 1 nF (≤ 10 nF). Pin 4 → TB-E7 → GND-E. Contact ≤ 0.5 Ω, closes in ≤ 2.5 ms and opens in ≤ 0.25 ms, so a 27 ms phase keeps ≥ 24 ms of PULSE. LED about 16 mA (absolute maximum 50 mA). | None. The board's about 11.4 V pull-up is replaced by RPU3 at 5 V. | LCA710 datasheet (DS-LCA710-R09). The 240 Ω is the operator's recollection, not measured. LOW level not yet measured (B5). | [Wiring map](../aurelia-hil/20_current_wiring_map.md); [08](08_group1_five_buttons.md#3-wiring-to-add) |
| S03 (up to SIG-1 r3) | Mega D5 → "817 Module" IN1 (HIGH = LED on) → **OUT1 / output G beside OUT1** (formerly Aurelia Inputs pin 26 DOS1 / pin 25 GND1) | LED side GND-M. Output side GND-E, only with the **CH1 jumper OFF** (DP6). | OUT1 → TB-E6 → RS3 1 kΩ → D2. RPU3 47 kΩ to VCC-E. C3 1 nF (≤ 10 nF). Output G → TB-E7 → GND-E. The module has 3 kΩ in series with the collector, so a valid LOW needs ≥ 0.08 mA of sink. Worst case about 0.2 mA is available (IF ≈ 0.7–1 mA, CTR ≈ 30 %); E15 showed 0.36 mA. Rise to V_IH ≤ about 0.4 ms (1 nF) or ≤ about 0.7 ms (10 nF), well under 2 ms. | None. The board's about 11.4 V pull-up is replaced by RPU3 at 5 V, so pulse acceptance is not electrically equivalent (BC-1 §6.4). | Module topology: **public description (R09, Codrey 2023), bench-unverified.** It matches user reports E14/E15. Jumper OFF reported on 2026-11-23 (E14); recheck with C4. LOW level not yet measured with RPU3 (B5). | Map L68–85; E11–E15; R09, R11 |
| S04 | Mega D4 → relay IN3 → **COM3 / NO3** (formerly Aurelia Inputs pin 13 LP / pin 14 GND) | As S01 | COM3 → TB-E4 → RS4 1 kΩ → D6. RPU4 2.2 kΩ. NO3 → TB-E5 → GND-E. | None. The board's AC excitation (1.949 VAC open, E06/doc 10) is not reproduced; the dry contact makes this irrelevant. | Selected design [D]. C1a, C2, B4 pending. | Map L17 |
| S05 | Mega D3 → IN1 (5 kΩ, hot) and D2 → IN2 (150 kΩ, cold) → COM1 + COM2 net / NO1 → 5 kΩ, NO2 → 150 kΩ far-end net (formerly Inputs pin 18 / pin 15) | As S01 | T18 net ← TB-E8 ← RX 100 Ω ← A1 (S10). T15 net → TB-E9 → RB 27 kΩ 1 % to GND-E (copies the inferred board bias) → RS5 1 kΩ → A0. C5 100 nF at A0. | None | Optional. X7 (D2/IN2 route gap) is open. | Map L15–16; A1 §5 S05 |
| S06 | Adapter U1 PC817: pin 4 collector → RC1 1 kΩ → TB-M1 → **Mega D26** (`INPUT_PULLUP`, LOW = `pm` 1); pin 3 emitter → TB-M4 → Mega GND | Transistor side GND-M. LED side GND-E. | D8 → RL1 680 Ω (IF ≈ 5.6 mA) → U1 pin 1; pin 2 → GND-E. Mega pin ON ≤ 0.45 V, OFF ≈ 5 V. | **AC detector CH3 (L3/N3 → SO3) bypassed. The SO3 lead is lifted from D26 (DP4).** | Designed parts, not built. Detector stage untested in emulator runs. | Map L42, L56; A1 §5, §7 |
| S07 | U2 → RC2 → TB-M2 → **Mega D22** (LOW = `ev1` 1) | As S06 | D9 → RL2 680 Ω → U2 | **AC detector CH5 (L5/N5 → SO5) bypassed; SO5 lead lifted from D22** | As S06 | Map L44, L58 |
| S08 | U3 → RC3 → TB-M3 → **Mega D24** (LOW = `evl` 1) | As S06 | D10 → RL3 680 Ω → U3 | **AC detector CH2 (L2/N2 → SO2) bypassed; SO2 lead lifted from D24** | As S06. **In scope (SIG-1 r1).** | Map L41, L55 |
| S14 | Uno D12 → "817 Module" IN4 (HIGH = LED on) → **OUT4** → **Mega D25** (LOW = `evhw` 1); G out4 → Mega GND | Transistor side GND-M. LED side GND-E (G in4). | The module's own resistors. No part of the bare-chip design. | **AC detector CH1 (L1/N1 → SO1) bypassed; SO1 lead lifted from D25** | Proposed; C6, B6 | [08](08_group1_five_buttons.md#3-wiring-to-add) |
| S15 | Mega D40 → relay IN14 → **COM14 / NO14** (formerly BTN20 pin 13 / pin 17) | Contacts reference GND-E through S11 | NO14 → TB-E3, joins the S02 line (RS2, RPU2). COM14 → TB-E10, joins the S11 net (RS11 150 Ω). | None. The real matrix position (13 × 17) is not reproduced. | Proposed; C1a. Which relay 14 screw is NO14 was never confirmed on the bench. | [08](08_group1_five_buttons.md#3-wiring-to-add); [CIRCUIT_CONNECTIONS](../aurelia-hil/CIRCUIT_CONNECTIONS.md) row 59 |
| S09 | Relay **COM4 + COM8** net (formerly BTN20 pin 1) | GND-E | D7 → RS9 150 Ω → TB-E1. This limits D7 to ≤ 33 mA if the net is ever driven, and keeps lines ≤ 0.6 V with both keys pressed. | None | Junction location (harness or Aurelia header) is pending (C3) | A1 §5 |
| S11 | Mega D31 → relay IN5 → **COM5** (formerly BTN20 pin 12); NO5 joins the S01 line | GND-E | A2 → RS11 150 Ω → TB-E10 | None | Proposed; C3b | [08](08_group1_five_buttons.md#3-wiring-to-add) |
| S12 | Mega D32 → relay IN6 → **COM6** (formerly BTN20 pin 3); NO6 joins the S01 line | GND-E | A3 → RS12 150 Ω → TB-E11 | None | Proposed; C3b | [08](08_group1_five_buttons.md#3-wiring-to-add) |
| S13 | Mega D33 → relay IN7 → **COM7** (formerly BTN20 pin 2); NO7 joins the S01 line | GND-E | A4 → RS13 150 Ω → TB-E12 | None | Proposed; C3b | [08](08_group1_five_buttons.md#3-wiring-to-add) |
| S10 | Relay COM1 + COM2 net (formerly Inputs pin 18) | GND-E | A1 → RX 100 Ω → TB-E8 | None | Optional | A1 §5 S05 |

## 3. Reserved and no-bind

| ID | Signal | HIL-side terminal | Status | Pin (V1/V2) |
|---|---|---|---|---|
| RSV-01 | IN_FLOW_G2 | 817 Module OUT2 / output G beside OUT2 (formerly Inputs 23 / 22) | Leads insulated. The CH2 jumper must also be OFF (DP6). | D3 (INT1 / INT5) |
| RSV-02 | OUT_EV2 | Mega D23 (no detector lead) | Unbound. Telemetry `ev2 = 0` means unbound. | D11 |
| RSV-03 | OUT_EVHW | Mega D25 (detector SO1 lead lifted) | Unbound in SIG-1 r2.1. **Bound as S14 on D12 in SIG-1 r4**, see [08](08_group1_five_buttons.md#3-wiring-to-add). | D12 |
| RSV-04 | G1 B2–B4 | Relay CH5–CH7 → BTN20 commons 12 / 3 / 2 to line 5 | Unbound in SIG-1 r2.1. **Bound to A2-A4 in SIG-1 r3**, see [08](08_group1_five_buttons.md#3-wiring-to-add). | A2–A4 as scanned commons |
| RSV-05 | G2 B1–B5, HW key | CH9–CH14 → BTN20 16 / 18 / 17 / 13 | G2 keys unbound. **The HW key (CH14) is bound as S15 in SIG-1 r4**, read on D5 with A2. | V2 only for the G2 keys |
| RSV-06 | Heater Enable (`ON/OFF`) | Mega D27 (detector SO4 lead lifted) | Unbound. Telemetry `heater = 0` means unbound. | — |
| — | Never used on the emulator | D0 / D1 (USB serial, EMU-LOG), D13 (bootloader LED blink) | Reserved | — |

## 4. Firmware binding block (SIG-1 r2.1)

Copy this into the emulator config header. The pin numbers are identical for V1 (the user-selected Uno-compatible ATmega328P board) and V2 (Mega 2560, alternative). `A0`/`A1` resolve per board (14/15 on the Uno, 54/55 on the Mega).

```cpp
// ---- SIG-1 r2.1 (pairs with BC-1 r1, adapter A1.1) -- emulator pin binding, PROPOSED ----
// Target V1, selected by the user: Uno-compatible clone, ATmega328P (SMD), 5 V, FQBN arduino:avr:uno.
//   USB-serial CH340G inferred from the photo (to confirm). V2 Mega 2560 (alternative) uses identical numbers.
// V4 (3.3 V boards) not used: do not use this block on a 3.3 V board.
// Pins and levels unchanged since SIG-1 r1 (r2: meanings; r2.1: board selected).
#pragma once
#include <Arduino.h>
#define SIG_TABLE_VERSION "SIG-1 r2.1"

// Inputs -- active LOW at the pin
const uint8_t PIN_S01_IN_G1_B1   = 4;   // INPUT_PULLUP; LOW = PRESSED   (relay CH4 NO4, BTN20-5 line)
const uint8_t PIN_S02_IN_G1_B5   = 5;   // INPUT_PULLUP; LOW = PRESSED   (G1 key 5 = continuous key, BC-1 r1; dashboard "Stop";
                                        //  relay CH8 NO8, BTN20-7 line; X2 open)
const uint8_t PIN_S03_IN_FLOW_G1 = 2;   // INPUT (NO internal pull-up; external 47k); LOW = PULSE; INT0 (Uno) / INT4 (Mega)
const uint8_t PIN_S04_IN_LP      = 6;   // INPUT_PULLUP; LOW = WET, HIGH = DRY (relay CH3)
const uint8_t PIN_S05_IN_NTC     = A0;  // optional analog; logged only

// Outputs -- active HIGH at the pin; write LOW before pinMode(OUTPUT)
const uint8_t PIN_S06_OUT_PM     = 8;   // HIGH = PM ON  -> U1 -> Mega D26 LOW
const uint8_t PIN_S07_OUT_EV1    = 9;   // HIGH = EV1 ON -> U2 -> Mega D22 LOW
const uint8_t PIN_S08_OUT_EVL    = 10;  // HIGH = EVL ON -> U3 -> Mega D24 LOW

// Adapter support
const uint8_t PIN_S09_DRV_BTN_COM1 = 7;   // OUTPUT, drive LOW from setup() (ASSERTED); tri-state in reset = no key readable
const uint8_t PIN_S10_DRV_NTC_EXC  = A1;  // optional OUTPUT; HIGH while sampling, settle >= 5 ms before reading A0

const uint8_t IN_ACTIVE_LEVEL   = LOW;
const uint8_t OUT_ON_LEVEL      = HIGH;
const uint8_t OUT_OFF_LEVEL     = LOW;
const uint8_t S09_ASSERT_LEVEL  = LOW;

// S03 acceptance (BC-1 P06): >= 2 ms IDLE, then >= 2 ms PULSE; count at pulse start + 2 ms.
const uint16_t S03_MIN_IDLE_MS  = 2;
const uint16_t S03_MIN_PULSE_MS = 2;

// S05 classification, fraction of VCC on a 10-bit ADC (ratiometric to AVCC)
const uint16_t S05_HOT_MIN_COUNTS     = 512;  // > 0.50 VCC = HOT  (5 k: ~861)
const uint16_t S05_MISSING_MAX_COUNTS = 51;   // < 0.05 VCC = MISSING; between = COLD (150 k: ~156)

// Reserved, never configure as outputs: D0/D1 (USB serial), D13 (bootloader LED).
// Reserved for later: D3 RSV-01 flow G2; D11 RSV-02 EV2; D12 RSV-03 EVHW; A2-A4 RSV-04 commons.
```

## 5. Gates before any emulator run

None of these has been performed yet. The checks are defined in [06_two_arduino_wiring.md](06_two_arduino_wiring.md) §4–§5.

| Gate | Check | Why |
|---|---|---|
| G1 | C1b passes (COM8 → BTN20 pos 1, NO8 → pos 7) | Closes X2. Otherwise S02 would be G1 key 4. |
| G2 | C4: 817 Module input G ↔ output G reads OL on every channel (jumpers OFF, DP6), and LCA710 pins 1, 2 ↔ pins 4, 6 read OL | Keeps GND-E and GND-M separate. In real runs it also keeps Aurelia GND1/GND2 off Mega GND. |
| G3 | C6: detector SO1–SO5 leads lifted from D25/D24/D26/D27/D22 | Gives each Mega input a single defined source |
| G4 | C8 and C10: no GND-E ↔ GND-M or GND-E ↔ machine-neutral path through the adapter | Ground decision (A1 §4) |
| G5 | B0: < 1 VAC across detector L–N screws with mains unplugged | No mains in an emulator run |

## Revision history

| Version | Date | Change |
|---|---|---|
| SIG-1 r4 | 2026-12-28 | Hot water. Added S14 (EVHW, D12 → 817 CH4 → Mega D25, former RSV-03) and S15 (hot-water key on D5 while A2 is LOW, former part of RSV-05). S03 moved from the 817 Module to the LCA710, with the same Uno pin and breadboard parts. S06 now also follows S14. No existing Uno pin moved. The binding block in section 4 is still the r2.1 text; the current one is in `EmulatorConfig.h` part 2. BC-2 r3 (button 5 during a dose, same day) changed no pin or level. |
| SIG-1 r3 correction | 2026-12-27 | RSV-02, RSV-06 and G3: detector SO4 goes to Mega D27 (Heater Enable). No emulator pin changed. |
| SIG-1 r3 | 2026-12-26 | Five Group 1 buttons. Added S11–S13 on A2–A4 (former RSV-04). S01 is the shared line for keys 1–4. S09 is scanned instead of steadily LOW. No existing pin moved. The binding block in section 4 is still the r2.1 text; the current one is in `EmulatorConfig.h` part 2. |
| SIG-1 r2.1 | 2026-11-27 | **Board model confirmed by the user**: V1 = Uno-compatible clone, ATmega328P (SMD), `arduino:avr:uno`; CH340G and resonator clock inferred from the photo, to confirm. Decision 6, column headers, the §4 heading and the binding-block comments updated, with `SIG_TABLE_VERSION "SIG-1 r2.1"`. Pairs BC-1 r1 + adapter A1.1. **No pin, level, part or gate changed.** |
| SIG-1 r2 | 2026-11-27 | Pairs **BC-1 r1 + adapter A1**. Meaning cells updated from BC-1 r1 §2: S01 is a dose key; S02 is G1 key 5 = continuous-coffee key by family convention (R01, BTN20 1↔7 mapping inferred), with the dashboard label "Stop" / `btn_index 4` kept separate; S03 is open-collector class (R08, I-1); S06 = S07 OR S08; S09 tri-state in reset (R15). Binding block version string `SIG-1 r2`. **No pin, level, part or gate changed.** Terminal schedule now in 06_two_arduino_wiring.md. |
| SIG-1 r1 | 2026-11-27 | First agreed table. Pairs BC-1 r0 with adapter A1. S08 in scope. One S03 threshold. S05/S10 optional on A0/A1. S02 bound to CH8 1/7 with X2 open. S09 D7. Uno R3 provisional. S03 conditioning changed from A0 (10 kΩ) to 47 kΩ with `INPUT` after the module's 3 kΩ series resistor was confirmed (E14/E15, R09). |
