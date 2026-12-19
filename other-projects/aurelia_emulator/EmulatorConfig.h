// EmulatorConfig.h -- configuration for the Aurelia controller emulator (run EMU-G1B1)
//
// Pairs with: behavior contract BC-1 r1.1 (docs/aurelia-emulator/03_behavior_contract.md)
//             signal table      SIG-1 r2.1 (docs/aurelia-emulator/05_signal_table.md, section 4)
//             adapter design    Revision A1.1 (docs/aurelia-emulator/04_adapter_design.md)
//
// Part 1 (portable): version strings and every BC-1 parameter P01..P31 as a named constant.
//   Needs only <stdint.h>. This is the part the portable controller and the host tests use.
// Part 2 (Arduino target only): the SIG-1 r2.1 pin binding block. It is skipped when
//   EMU_CONFIG_PORTABLE_ONLY is defined (EmulatorController.cpp and the host tests define it)
//   or when ARDUINO is not defined.
//
// Status words used in the comments below (BC-1 r1.1 section 0):
//   measured                     observed on the real board (states only, never timing)
//   manufacturer/design intent   manual text; related-model text where noted; not observed on 04900714
//   proposed                     chosen in BC-1 so the emulator is fully defined; no board evidence
//   pending                      awaits a capture (BC-1 section 7 U-number); a placeholder keeps the build working
// A placeholder or proposed value never supports an equivalence claim (BC-1 section 6.4).
#pragma once

#include <stdint.h>

#define EMU_BC_VERSION  "BC-1 r1.1"
#define EMU_SIG_VERSION "SIG-1 r2.1"

// ---------------------------------------------------------------------------------------------
// PART 1: BC-1 r1.1 parameters
// ---------------------------------------------------------------------------------------------
namespace emu_cfg {

// Enumerated parameter values (values only; the controller interprets them).
enum { DOSER_ERR_CONTINUE = 0, DOSER_ERR_STOP = 1 };          // P10
enum { LATE_PULSES_IGNORE = 0, LATE_PULSES_COUNT = 1 };       // P11
enum { KEY_IGNORE = 0, KEY_STOP = 1 };                        // P15, P17, P30
enum { KEY5_IDLE_IGNORE = 0, KEY5_IDLE_START_CONTINUOUS = 1 };// P16
enum { REFILL_IN_DELIVERY_ALLOW = 0, REFILL_IN_DELIVERY_SUSPEND = 1 }; // P23

// P01 T_BOOT. proposed. Source: inference from E07 (REFILL ERROR about 92 s after power-on) and
// Plus L1321 (90 s); manual L607 "once the auto diagnosis has been completed all the keys are activated".
// Outputs OFF and inputs ignored for this long after setup() starts. T01-T04, T39.
const uint32_t P01_T_BOOT_MS = 2000UL;

// P02 T_KEY_DEBOUNCE. proposed. Source: adapter A0 section 13.3 (relay operate 5-10 ms, bounce <= 5 ms).
// A key changes accepted state after reading the new level continuously for this long (press and release).
const uint32_t P02_T_KEY_DEBOUNCE_MS = 20UL;

// P03 KEY_ACT_EDGE = PRESS. pending (U7). Source: E04 "pressed briefly" (weak).
// FIXED in this firmware: the action is taken on the accepted RELEASED->PRESSED transition. RELEASE is not implemented.
const bool P03_KEY_ACT_ON_PRESS = true;

// P04 T_KEY_ACTION = 0 (<= 2 ms). proposed. Real press-to-EV1 latency never measured.
// FIXED: outputs are written in the same evaluation as the accepted key event.
const uint32_t P04_T_KEY_ACTION_MS = 0UL;

// P05 T_ONSET_SKEW (PM after EV1) = 0. pending (U8). E02/E04/E05 show both ON, no timing.
// FIXED: PM = EV1 OR EVL, written in the same evaluation (invariant I1).
const int32_t P05_T_ONSET_SKEW_MS = 0;

// P06 T_PULSE_MIN. proposed. Source: adapter A0 section 13.4. No primary source for the board threshold or width (02_research section 4).
// An S03 pulse is accepted after >= this much IDLE and then >= this much PULSE; counted at pulse start + this much.
const uint32_t P06_T_PULSE_MIN_MS = 2UL;

// P07 DOSE_PULSES_G1B1 = 150. ***PENDING PLACEHOLDER*** (U3, Q4). Dose = DOSE_CC x K, and K (pulses per cc) is unknown (R05).
// 150 is NOT a calibrated value: it only keeps the BC-1 worked examples stable. A comparable sensor's K gives 50..95 (I-5).
// Host tests also run X-A and X-D5 at 50 and 95.
const uint16_t P07_DOSE_PULSES_G1B1 = 150;

// P08 T_DOSER_WINDOW = 3000 ms from delivery onset. manufacturer/design intent (E19 Plus; R07 Aurelia V/Appia). Not measured on 04900714.
const uint32_t P08_T_DOSER_WINDOW_MS = 3000UL;

// P09 DOSER_MIN_PULSES = 1 accepted pulse within P08. proposed. R07 supports 1; R06 is ambiguous. U17 measures it.
const uint16_t P09_DOSER_MIN_PULSES = 1;

// P10 DOSER_ERR_ACTION = CONTINUE. manufacturer/design intent (R06 Italian original, Aurelia II; R07). Not measured (U4).
const uint8_t P10_DOSER_ERR_ACTION = DOSER_ERR_CONTINUE;

// P11 LATE_PULSES_AFTER_DOSER_ERR = IGNORE. pending (U5). Not found in any source.
const uint8_t P11_LATE_PULSES = LATE_PULSES_IGNORE;

// P12 T_DELIVERY_MAX = 120000 ms from delivery onset. manufacturer/design intent (E19; R06). For G1_CONT (T28) it is proposed.
const uint32_t P12_T_DELIVERY_MAX_MS = 120000UL;

// P13 MAX_TIME_ACTION = OFF + LATCH. manufacturer/design intent (R06 "blocco di tempo limite"). FIXED: outputs OFF, G1_ERRLATCH.
const bool P13_MAX_TIME_OFF_AND_LATCH = true;

// P14 T_FLOW_STALL = disabled (0). pending (U6). No stall rule in any source. If enabled it must exceed 100 ms
// (the dashboard's manual Stop sends no_flow 0-20 ms before the key closes, ENV-13).
const uint32_t P14_T_FLOW_STALL_MS = 0UL;  // 0 = disabled

// P15 KEY5_IN_DOSE = STOP. proposed, pending (U1b). R01/R02; normal-use stop is not documented. Governs S02 in G1_ONSET/DOSE/NOFLOW.
const uint8_t P15_KEY5_IN_DOSE = KEY_STOP;

// P16 KEY5_IN_IDLE = START_CONTINUOUS. manufacturer/design intent (R01 related models; Plus L907, L1093, L1163).
// The BTN20 1<->7 mapping is INFERRED, pending U1a. Creates the dashboard Stop hazard of BC-1 section 4.6.1.
const uint8_t P16_KEY5_IN_IDLE = KEY5_IDLE_START_CONTINUOUS;

// P17 KEY1_IN_DELIVERY = STOP. proposed (same-key pattern, R02), pending (U2). Applies in every delivering state.
const uint8_t P17_KEY1_IN_DELIVERY = KEY_STOP;

// P18 KEY_TIE_RULE = KEY5_ONLY. proposed (U14). FIXED: S02 and S01 accepted in the same evaluation -> only S02 is processed.
const bool P18_KEY_TIE_KEY5_ONLY = true;

// P19 ERROR_ACK = CONSUME. manufacturer/design intent (ack by a group key, E19; R06/R07) + proposed (press consumed); pending (U13).
// FIXED: a key press in G1_ERRLATCH only acknowledges (T34).
const bool P19_ERROR_ACK_CONSUME = true;

// P20 T_LP_FILTER = 200 ms stable before a level change is accepted. proposed (U10).
const uint32_t P20_T_LP_FILTER_MS = 200UL;

// P21 T_REFILL_MAX = 90000 ms from refill onset. manufacturer/design intent (E20 Plus 90 s; 02_research section 7);
// the total of P01 + P21 matches the measured E07 (about 92 s after power-on, method not recorded).
const uint32_t P21_T_REFILL_MAX_MS = 90000UL;

// P22 LEVEL_ERR_ACTION = HALT. manufacturer/design intent (E20) + measured (E07: EVL OFF-class, error recurs after restart).
// FIXED: HALT, all outputs OFF, only a reset recovers. EV1 OFF during a delivery is inference (T36).
const bool P22_LEVEL_ERR_HALT = true;

// P23 REFILL_IN_DELIVERY = ALLOW. pending (U11). Not found in any source.
const uint8_t P23_REFILL_IN_DELIVERY = REFILL_IN_DELIVERY_ALLOW;

// P24 START_IN_REFILL = ALLOW. measured (E04, EV1 onset only). FIXED.
const bool P24_START_IN_REFILL = true;

// P25 START_WHEN_COLD_OR_PROBE_MISSING = ALLOW (S05 is not a guard). measured (E05, E04; onset only). FIXED.
const bool P25_START_WHEN_COLD = true;

// P26 T_OFF_SKEW / PM_RUN_ON = 0 / 0. pending (U8). FIXED (a run-on would break invariant I1 and needs a contract revision).
const int32_t P26_T_OFF_SKEW_MS = 0;
const int32_t P26_PM_RUN_ON_MS  = 0;

// P27 Sampling. proposed. Keys and LP are sampled at most this many ms apart (every loop pass, far below 1 ms);
// S03 is edge-timestamped in an ISR (micros()), polled-equivalent resolution 4 us on a 16 MHz AVR.
const uint32_t P27_KEY_LP_SAMPLE_MAX_MS = 1UL;

// P30 KEY5_IN_CONT = STOP. proposed, pending (U1c). Governs S02 in G1_CONT.
const uint8_t P30_KEY5_IN_CONT = KEY_STOP;

// P31 T_KEY_HOLD = 5000 ms held. proposed (log only; R03). A key held this long after acceptance logs KEY_HOLD once.
// Programming is not emulated and this branch stays outside equivalence.
const uint32_t P31_T_KEY_HOLD_MS = 5000UL;

}  // namespace emu_cfg

// ---------------------------------------------------------------------------------------------
// PART 2: SIG-1 r2.1 pin binding block (Arduino target only)
// Copied from docs/aurelia-emulator/05_signal_table.md section 4 (SIG-1 r2.1).
// TARGET: user-selected Uno-compatible clone, ATmega328P (SMD), 5 V, FQBN arduino:avr:uno (CH340G USB-serial and
// resonator clock inferred from a photo, to confirm). Mega 2560 (V2) uses identical numbers; 3.3 V boards must NOT use this block.
// Still provisional: the pin binding is PROPOSED and not wiring-verified; X2 (relay CH8 may close BTN20 2<->5 = G1 key 4, not 1<->7), the 817 Module topology
// (DP6/C4), relay-input backfeed, harness termination, BTN20 pin-1 junction (C3). See 06_two_arduino_wiring.md.
// ---------------------------------------------------------------------------------------------
#if defined(ARDUINO) && !defined(EMU_CONFIG_PORTABLE_ONLY)
// ---- SIG-1 r2.1 (pairs with BC-1 r1, adapter A1.1) -- emulator pin binding, PROPOSED ----
// Target V1, selected by the user: Uno-compatible clone, ATmega328P (SMD), 5 V, FQBN arduino:avr:uno.
//   USB-serial CH340G inferred from the photo (to confirm). V2 Mega 2560 (alternative) uses identical numbers.
// V4 (3.3 V boards) not used: do not use this block on a 3.3 V board.
// Pins and levels unchanged since SIG-1 r1 (r2: meanings; r2.1: board selected).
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

// ---- pinModes (SIG-1 r2.1 section 1 "level" column; written out so they are traceable) ----
// S01, S02, S04: INPUT_PULLUP.  S03: INPUT only, never INPUT_PULLUP (the adapter's external 47 kohm RPU3 is the pull-up).
// S06, S07, S08: write LOW first, then OUTPUT.  S09: OUTPUT, LOW from setup().  S10 (optional): OUTPUT LOW, HIGH only while sampling.
const uint8_t PINMODE_S01 = INPUT_PULLUP;
const uint8_t PINMODE_S02 = INPUT_PULLUP;
const uint8_t PINMODE_S03 = INPUT;
const uint8_t PINMODE_S04 = INPUT_PULLUP;
#endif  // ARDUINO && !EMU_CONFIG_PORTABLE_ONLY
