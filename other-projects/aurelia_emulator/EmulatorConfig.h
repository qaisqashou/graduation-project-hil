// EmulatorConfig.h -- configuration for the Aurelia controller emulator (run EMU-G1K5-HW: Group 1 keys 1-5 and hot water)
//
// Pairs with: BC-2 r3 and SIG-1 r4 (docs/aurelia-emulator/08_group1_five_buttons.md), which extend
//             behavior contract BC-1 r1.1 (docs/aurelia-emulator/03_behavior_contract.md)
//             and signal table SIG-1 r2.1 (docs/aurelia-emulator/05_signal_table.md, section 4)
//             adapter design    Revision A1.1 (docs/aurelia-emulator/04_adapter_design.md)
//
// Part 1 (portable): version strings and every parameter P01..P35 as a named constant.
//   Needs only <stdint.h>. This is the part the portable controller and the host tests use.
// Part 2 (Arduino target only): the SIG-1 r4 pin binding block. It is skipped when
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

#define EMU_BC_VERSION  "BC-2 r3"
#define EMU_SIG_VERSION "SIG-1 r4"

// ---------------------------------------------------------------------------------------------
// PART 1: BC-1 r1.1 parameters, extended by BC-2 r3 (P07, P15, P17, P32-P35)
// ---------------------------------------------------------------------------------------------
namespace emu_cfg {

// Enumerated parameter values (values only; the controller interprets them).
enum { DOSER_ERR_CONTINUE = 0, DOSER_ERR_STOP = 1 };          // P10
enum { LATE_PULSES_IGNORE = 0, LATE_PULSES_COUNT = 1 };       // P11
enum { KEY_IGNORE = 0, KEY_STOP = 1 };                        // P15, P17, P30, P32, P35
enum { KEY5_DOSE_TO_CONTINUOUS = 2 };                         // P15 only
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
// FIXED: PM = EV1 OR EVL OR EVHW, written in the same evaluation (invariant I1). EVHW with PM is measured:
// Outputs pin 7 at 237 VAC and pin 5 at 236.2 VAC during hot water (docs/aurelia-hil/14_machine_operation_scenarios.md).
const int32_t P05_T_ONSET_SKEW_MS = 0;

// P06 T_PULSE_MIN. proposed. Source: adapter A0 section 13.4. No primary source for the board threshold or width (02_research section 4).
// An S03 pulse is accepted after >= this much IDLE and then >= this much PULSE; counted at pulse start + this much.
const uint32_t P06_T_PULSE_MIN_MS = 2UL;

// P07 Programmed dose of Group 1 keys 1, 2, 3, 4, in cc. EDIT THIS LINE to change a dose, then upload again.
// Set on 28 December 2026, at the user's request, to the pour times that the dashboard measured on the real board that day:
// 4.5, 7.0, 9.0 and 11.0 s (01_evidence E33). For another time: cc = 10 x the seconds the dashboard reports - 3.
// The cc are on the emulator's own scale (P07b). The volumes programmed on the real board are not known.
// Key 5 has no dose: it runs until it is pressed again or P12 ends it.
const uint16_t P07_DOSE_CC_G1[4] = {42, 67, 87, 107};

// P07b Flowmeter pulses per 100 cc = 185. user report: "30 cc is 3 s" with the HIL's 18.52 Hz pulses -> 1.85 pulses/cc.
// Approximate (no pulse count was measured). It lies inside the 1.25..2.38 range of the comparable sensor in I-5.
const uint16_t P07_PULSES_PER_100CC = 185;

// Dose in pulses, rounded to the nearest pulse, never 0.
static inline uint16_t dosePulsesFromCc(uint16_t cc) {
  const uint32_t n = ((uint32_t)cc * P07_PULSES_PER_100CC + 50UL) / 100UL;
  return n == 0 ? 1 : (n > 0xFFFFUL ? 0xFFFF : (uint16_t)n);
}

// P34 Hot-water time in seconds. EDIT THIS LINE to change it, then upload again.
// 9 s was chosen by the user on 28 December 2026. It is also the standard value printed for the Aurelia V (user manual section
// 7.3; 02_research R04). The real board has its own time, probably longer (01_evidence E33). The dashboard test HOT_WATER_001
// measures it.
// Allowed 1 to 120: the manual limits every programmed selection to two minutes (section 7.2).
const uint8_t P34_HOT_WATER_S = 9;
static_assert(P34_HOT_WATER_S >= 1 && P34_HOT_WATER_S <= 120, "P34_HOT_WATER_S must be 1 to 120 seconds");

// P35 HOT_WATER_SECOND_PRESS = STOP. chosen by the user on 28 December 2026. The Aurelia II (6.6) and Wave (6.5) manuals say so.
// One run on the real board agrees: pressed again at 9.8 s, EVHW was seen closed 0.2 s later (01_evidence E33).
const uint8_t P35_HOT_WATER_SECOND_PRESS = KEY_STOP;

// P08 T_DOSER_WINDOW = 3000 ms from delivery onset. manufacturer/design intent (E19 Plus; R07 Aurelia V/Appia). Not measured on 04900714.
const uint32_t P08_T_DOSER_WINDOW_MS = 3000UL;

// P09 DOSER_MIN_PULSES = 1 accepted pulse within P08. proposed. R07 supports 1; R06 is ambiguous. U17 measures it.
const uint16_t P09_DOSER_MIN_PULSES = 1;

// P10 DOSER_ERR_ACTION = CONTINUE. manufacturer/design intent (R06 Italian original, Aurelia II; R07). Not measured (U4).
const uint8_t P10_DOSER_ERR_ACTION = DOSER_ERR_CONTINUE;

// P11 LATE_PULSES_AFTER_DOSER_ERR = IGNORE. pending (U5). Not found in any source.
const uint8_t P11_LATE_PULSES = LATE_PULSES_IGNORE;

// P12 T_DELIVERY_MAX = 120000 ms from delivery onset. manufacturer/design intent (E19; R06). For key 5 (G1_CONT, T28):
// user report of 26 December 2026, the real board stops it after 120 s. For the press after that, see P33.
const uint32_t P12_T_DELIVERY_MAX_MS = 120000UL;

// P13 MAX_TIME_ACTION = OFF + LATCH. manufacturer/design intent (R06 "blocco di tempo limite"). FIXED: outputs OFF, G1_ERRLATCH.
const bool P13_MAX_TIME_OFF_AND_LATCH = true;

// P14 T_FLOW_STALL = disabled (0). pending (U6). No stall rule in any source. If enabled it must exceed 100 ms
// (the dashboard's manual Stop sends no_flow 0-20 ms before the key closes, ENV-13).
const uint32_t P14_T_FLOW_STALL_MS = 0UL;  // 0 = disabled

// P15 KEY5_IN_DOSE = TO_CONTINUOUS. user report (28 Dec 2026, E32): the first press keeps the water on, the second press stops it.
// The dose is dropped and the pour goes on as a button 5 pour (P30, P12, P33 then apply). The real board agrees on the first
// press: 1.6 s into a button 3 dose, EV1 stayed open until 92.8 s (01_evidence E31); that dose alone ended after 9.0 s (E33).
// What closed EV1 at 92.8 s was not recorded. Governs S02 in G1_ONSET/DOSE/NOFLOW. KEY_STOP = the press ends the dose (up to fw7).
const uint8_t P15_KEY5_IN_DOSE = KEY5_DOSE_TO_CONTINUOUS;

// P16 KEY5_IN_IDLE = START_CONTINUOUS. user report on the real board (26 Dec 2026): button 5 opens the water without
// stopping. Agrees with R01 and Plus L907, L1093, L1163. Creates the dashboard Stop hazard of BC-1 section 4.6.1.
const uint8_t P16_KEY5_IN_IDLE = KEY5_IDLE_START_CONTINUOUS;

// P17 DOSE_KEY_IN_DELIVERY = STOP. proposed (same-key pattern, R02), pending (U2). Pressing the key that started the dose
// again ends it. During a continuous delivery any dose key ends it (BC-1 T31).
const uint8_t P17_DOSE_KEY_IN_DELIVERY = KEY_STOP;

// P32 OTHER_DOSE_KEY_IN_DOSE = IGNORE. proposed, pending. A dose key other than the one that started the running dose.
const uint8_t P32_OTHER_DOSE_KEY_IN_DOSE = KEY_IGNORE;

// P18 KEY_TIE_RULE = KEY5_ONLY. proposed (U14). FIXED: of several keys accepted in the same evaluation only one is
// processed: key 5 first, then the lowest-numbered dose key. Keys 2-4 are read in a different scan slot from keys 1 and 5,
// so in the sketch this decides only keys 1+5; other simultaneous presses are handled in the order they are read.
// The hot-water key is outside this rule: hot water can run at the same time as coffee (user manual section 6.6).
const bool P18_KEY_TIE_KEY5_ONLY = true;

// P19 ERROR_ACK = CONSUME. manufacturer/design intent (ack by a group key, E19; R06/R07) + proposed (press consumed); pending (U13).
// FIXED: a key press in G1_ERRLATCH only acknowledges (T34), except key 5 under P33.
const bool P19_ERROR_ACK_CONSUME = true;

// P33 KEY5_AFTER_OWN_CUTOFF = true. After P12 ends a key 5 delivery, the next key 5 press clears the error AND starts the
// water again. User's belief about the real board (26 Dec 2026, "I think"), not yet observed. false = the press only clears it.
const bool P33_KEY5_RESTARTS_AFTER_OWN_CUTOFF = true;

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

// P27 Sampling. proposed. LP is read every loop pass (at most 1 ms apart). Each key is read once per scan of the four
// commons, KEY_SETTLE_US per common: about 2 ms, at most 5 ms. A press is therefore accepted up to 5 ms after P02.
// S03 is edge-timestamped in an ISR (micros()), polled-equivalent resolution 4 us on a 16 MHz AVR.
const uint32_t P27_LP_SAMPLE_MAX_MS = 1UL;
const uint32_t P27_KEY_SAMPLE_MAX_MS = 5UL;

// P30 KEY5_IN_CONT = STOP. user report on the real board (26 Dec 2026): pressing button 5 again stops the water. Telemetry of
// 28 Dec 2026 agrees: pressed again at 23.0 s, EV1 was seen closed 0.5 s later (01_evidence E33).
const uint8_t P30_KEY5_IN_CONT = KEY_STOP;

// P31 T_KEY_HOLD = 5000 ms held. proposed (log only; R03). A key held this long after acceptance logs KEY_HOLD once.
// Programming is not emulated and this branch stays outside equivalence.
const uint32_t P31_T_KEY_HOLD_MS = 5000UL;

}  // namespace emu_cfg

// ---------------------------------------------------------------------------------------------
// PART 2: SIG-1 r4 pin binding block (Arduino target only)
// SIG-1 r2.1 (docs/aurelia-emulator/05_signal_table.md section 4) plus the key commons and hot water of
// 08_group1_five_buttons.md.
// TARGET: user-selected Uno-compatible clone, ATmega328P (SMD), 5 V, FQBN arduino:avr:uno (CH340G USB-serial and
// resonator clock inferred from a photo, to confirm). Mega 2560 (V2) uses identical numbers; 3.3 V boards must NOT use this block.
// Still provisional: the pin binding is PROPOSED and not wiring-verified; X2 (relay CH8 may close BTN20 2<->5 = G1 key 4, not 1<->7), the 817 Module topology
// (DP6/C4), relay-input backfeed, harness termination, BTN20 pin-1 junction (C3). See 06_two_arduino_wiring.md.
// ---------------------------------------------------------------------------------------------
#if defined(ARDUINO) && !defined(EMU_CONFIG_PORTABLE_ONLY)
// ---- SIG-1 r4 (pairs with BC-2 r3, adapter A1.1 + keys 2-4 + hot water) -- emulator pin binding, PROPOSED ----
// Target V1, selected by the user: Uno-compatible clone, ATmega328P (SMD), 5 V, FQBN arduino:avr:uno.
//   USB-serial CH340G inferred from the photo (to confirm). V2 Mega 2560 (alternative) uses identical numbers.
// V4 (3.3 V boards) not used: do not use this block on a 3.3 V board.
// r3: A2-A4 drive the commons of keys 2-4 and D7 is now scanned.
// r4: D12 drives EVHW. Relay 14 (hot-water key) joins the rows of A2 and D5. All other pins and levels are unchanged since r1.
#include <Arduino.h>
#define SIG_TABLE_VERSION EMU_SIG_VERSION

// Inputs -- active LOW at the pin
const uint8_t PIN_KEY_LINE5      = 4;   // INPUT_PULLUP; LOW = PRESSED   (BTN20-5 line: relay NO4, NO5, NO6, NO7 = keys 1-4)
const uint8_t PIN_KEY_LINE7      = 5;   // INPUT_PULLUP; LOW = PRESSED   (BTN20-7 line: relay NO8 = key 5, the continuous key;
                                        //  dashboard "Stop"; X2 open. S15: relay NO14 = hot water joins this row)
const uint8_t PIN_S03_IN_FLOW_G1 = 2;   // INPUT (NO internal pull-up; external 47k); LOW = PULSE; INT0 (Uno) / INT4 (Mega)
                                        //  from LCA710 pin 6 (r4; an 817 channel before). Same polarity: Mega D5 HIGH = LOW here
const uint8_t PIN_S04_IN_LP      = 6;   // INPUT_PULLUP; LOW = WET, HIGH = DRY (relay CH3)
const uint8_t PIN_S05_IN_NTC     = A0;  // optional analog; logged only

// Outputs -- active HIGH at the pin; write LOW before pinMode(OUTPUT)
const uint8_t PIN_S06_OUT_PM     = 8;   // HIGH = PM ON  -> U1 -> Mega D26 LOW
const uint8_t PIN_S07_OUT_EV1    = 9;   // HIGH = EV1 ON -> U2 -> Mega D22 LOW
const uint8_t PIN_S08_OUT_EVL    = 10;  // HIGH = EVL ON -> U3 -> Mega D24 LOW
const uint8_t PIN_S14_OUT_EVHW   = 12;  // HIGH = EVHW ON -> 817 module channel 4 -> Mega D25 LOW

// Adapter support
// Key commons in scan-slot order (KeyScan.h). Each is OUTPUT LOW in its own slot and INPUT (high impedance) otherwise.
// Never drive one HIGH: two pressed keys would connect it to another common that is LOW.
const uint8_t PIN_KEY_COM[4] = {
  7,    // S09  BTN20-1  = relay COM4 + COM8 (keys 1 and 5), through RS9  150 ohm
  A2,   // S11  BTN20-12 = relay COM5        (key 2),        through RS11 150 ohm; relay COM14 (hot water) joins this row
  A3,   // S12  BTN20-3  = relay COM6        (key 3),        through RS12 150 ohm
  A4    // S13  BTN20-2  = relay COM7        (key 4),        through RS13 150 ohm
};
const uint16_t KEY_SETTLE_US = 500;       // wait after driving a common before reading (2.2 k x 100 nF needs about 200 us)
const uint8_t PIN_S10_DRV_NTC_EXC  = A1;  // optional OUTPUT; HIGH while sampling, settle >= 5 ms before reading A0

const uint8_t IN_ACTIVE_LEVEL   = LOW;
const uint8_t OUT_ON_LEVEL      = HIGH;
const uint8_t OUT_OFF_LEVEL     = LOW;

// S03 acceptance (BC-1 P06): >= 2 ms IDLE, then >= 2 ms PULSE; count at pulse start + 2 ms.
const uint16_t S03_MIN_IDLE_MS  = 2;
const uint16_t S03_MIN_PULSE_MS = 2;

// S05 classification, fraction of VCC on a 10-bit ADC (ratiometric to AVCC)
const uint16_t S05_HOT_MIN_COUNTS     = 512;  // > 0.50 VCC = HOT  (5 k: ~861)
const uint16_t S05_MISSING_MAX_COUNTS = 51;   // < 0.05 VCC = MISSING; between = COLD (150 k: ~156)

// Reserved, never configure as outputs: D0/D1 (USB serial), D13 (bootloader LED).
// Reserved for later: D3 RSV-01 flow G2; D11 RSV-02 EV2.

// ---- pinModes (SIG-1 r4; 05_signal_table.md section 1 "level" column; written out so they are traceable) ----
// Key lines 5 and 7, S04: INPUT_PULLUP.  S03: INPUT only, never INPUT_PULLUP (the adapter's external 47 kohm RPU3 is the pull-up).
// S06, S07, S08, S14: write LOW first, then OUTPUT.  Key commons: scanned, see PIN_KEY_COM.  S10 (optional): OUTPUT LOW, HIGH only while sampling.
const uint8_t PINMODE_KEY_LINE = INPUT_PULLUP;
const uint8_t PINMODE_S03 = INPUT;
const uint8_t PINMODE_S04 = INPUT_PULLUP;
#endif  // ARDUINO && !EMU_CONFIG_PORTABLE_ONLY
