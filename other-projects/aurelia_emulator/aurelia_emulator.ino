// aurelia_emulator.ino -- controller emulator for Group 1, all five buttons, and hot water (run EMU-G1K5-HW).
//   Buttons 1-4: start a programmed dose that stops by itself (volumes: P07_DOSE_CC_G1 in EmulatorConfig.h).
//   Button 5   : water on, press again for water off. During a dose it keeps the water on; press again to stop.
//   Hot water  : runs for a set time (P34_HOT_WATER_S in EmulatorConfig.h), press again to stop it early.
//
// Runs on a SECOND Arduino and stands in for the Nuova Simonelli Aurelia Plus 04900714 / 8NS00714 control board.
// The existing Arduino Mega keeps running hil_firmware/hil_firmware.ino (unchanged).
//
// Button spec       : BC-2 r3, SIG-1 r4 (docs/aurelia-emulator/08_group1_five_buttons.md), which extends
//   behavior contract BC-1 r1.1 (docs/aurelia-emulator/03_behavior_contract.md) and
//   signal table SIG-1 r2.1     (docs/aurelia-emulator/05_signal_table.md section 4; EmulatorConfig.h part 2)
// Terminal schedule : docs/aurelia-emulator/06_two_arduino_wiring.md, adapter design Revision A1.1
// Build/test record : docs/aurelia-emulator/07_firmware_build_and_test.md
//
// Target board (user-selected): Uno-compatible clone, ATmega328P (SMD), 5 V, FQBN arduino:avr:uno. CH340G USB-serial and
// the clock source (possibly a ceramic resonator, about +/-0.5 %) are inferred from a photo, not verified.
// The pin binding is still PROVISIONAL (X2 route, 817 Module topology unconfirmed).
// This sketch has been compiled and replayed on a host. It has NOT been uploaded or run on hardware.
//
// All decision logic is in EmulatorController (portable, same source as the host replay). This file only does I/O:
//   * the six keys are scanned one common at a time (KeyScan.h), and level probe S04 is read every loop pass (P27);
//   * S03 edges are captured by an interrupt into a small ring of micros() timestamps (BC-1 P27) and drained each loop;
//   * outputs PM/EV1/EVL/EVHW are written when the controller changes them;
//   * EMU-LOG (BC-1 section 4.7) goes out on Serial at 115200 from a small queue, only when the TX buffer has room,
//     so the loop never blocks. Open the log port BEFORE a run: opening it resets an Uno (adapter A1 section 13.7, R14).
//
// Compile-time options (defaults in brackets):
//   EMU_ENABLE_NTC_LOG [0]  : sample S05 (A0) with S10 excitation (A1) and log temperature class changes. Logging only.

#include "EmulatorConfig.h"
#include "EmulatorController.h"
#include "EdgeRing.h"

#ifndef EMU_ENABLE_NTC_LOG
#define EMU_ENABLE_NTC_LOG 0
#endif

#define EMU_BUILD_ID "EMU-G1K5-HW fw9 " __DATE__ " " __TIME__

static_assert(S03_MIN_IDLE_MS == emu_cfg::P06_T_PULSE_MIN_MS, "SIG-1 S03_MIN_IDLE_MS must equal BC-1 P06");
static_assert(S03_MIN_PULSE_MS == emu_cfg::P06_T_PULSE_MIN_MS, "SIG-1 S03_MIN_PULSE_MS must equal BC-1 P06");

// ---- state -------------------------------------------------------------------------------------------
static emu::EmulatorController g_ctrl;
static emu::EdgeRing<32> g_ring;           // S03 edges from the ISR (BC-1 P27)

static const uint8_t LOGQ_N = 8;           // EMU-LOG queue (Uno has 2 KB RAM, A0 section 3)
static emu::EmuLogRecord g_logq[LOGQ_N];
static uint8_t g_logHead = 0, g_logTail = 0;
static uint16_t g_logDrops = 0;

static bool g_wPm = false, g_wEv1 = false, g_wEvl = false, g_wEvhw = false;   // last values written to the pins
static uint16_t g_lastLoggedN = 0;
static uint16_t g_lastOvf = 0;
static uint32_t g_lastPulseLogMs = 0;
static uint8_t g_keys = 0, g_keySlot = 0;   // latest key mask (bit k-1 = key k) and the common being driven
static uint32_t g_keySlotUs = 0;
static uint32_t g_lastLoopUs = 0, g_maxGapUs = 0, g_lastWarnMs = 0;

// ---- ISR: timestamp only (BC-1 P27; millis() does not advance inside an ISR, R16) ------------------------
static void isrS03() {
  g_ring.push(micros(), (digitalRead(PIN_S03_IN_FLOW_G1) == LOW) ? 1 : 0);  // LOW = PULSE
}

// ---- EMU-LOG ---------------------------------------------------------------------------------------------
static void logSink(void*, const emu::EmuLogRecord& r) {   // called by the controller (main context)
  uint8_t next = (uint8_t)((g_logHead + 1) % LOGQ_N);
  if (next == g_logTail) { g_logDrops++; return; }
  g_logq[g_logHead] = r;
  g_logHead = next;
}

static void printCause(uint8_t c) {
  switch (c) {
    case emu::CAUSE_C1_DOSE_DONE:  Serial.print(F(" cause=C1")); break;
    case emu::CAUSE_C2_DLV_ERR:    Serial.print(F(" cause=C2")); break;
    case emu::CAUSE_C3_DOSER_STOP: Serial.print(F(" cause=C3")); break;
    case emu::CAUSE_C4_LEVEL_ERR:  Serial.print(F(" cause=C4")); break;
    case emu::CAUSE_C5_HW_DONE:    Serial.print(F(" cause=C5")); break;
    case emu::CAUSE_X1_STOP_B5:    Serial.print(F(" cause=X1")); break;
    case emu::CAUSE_X2_STOP_DOSE_KEY: Serial.print(F(" cause=X2")); break;
    case emu::CAUSE_X3_RESET:      Serial.print(F(" cause=X3")); break;
    case emu::CAUSE_X4_STOP_HW:    Serial.print(F(" cause=X4")); break;
    default: break;
  }
}
static void printKey(uint8_t key) {   // " k=B1".." k=B5", or " k=HW" for hot water
  Serial.print(F(" k="));
  if (key == emu::KEY_HW) Serial.print(F("HW"));
  else { Serial.print('B'); Serial.print(key); }
}
static void printN(const emu::EmuLogRecord& r) { Serial.print(F(" n=")); Serial.print(r.n); }
static void printMode(uint8_t m) {
  if (m == emu::MODE_CONT) Serial.print(F(" mode=CONT"));
  else if (m == emu::MODE_DOSE) Serial.print(F(" mode=DOSE"));
}

// One ASCII line per event: "<emulator ms> <EVENT> [key=value ...]" (BC-1 section 4.7)
static void printRecord(const emu::EmuLogRecord& r) {
  Serial.print(r.tMs);
  Serial.print(' ');
  switch (r.event) {
    case emu::EV_BOOT:       Serial.print(F("BOOT")); printCause(r.cause); break;
    case emu::EV_RUN:        Serial.print(F("RUN lp=")); Serial.print(r.lpWet ? F("WET") : F("DRY")); break;
    case emu::EV_REFILL_ON:  Serial.print(F("REFILL_ON")); break;
    case emu::EV_REFILL_OFF: Serial.print(F("REFILL_OFF")); break;
    case emu::EV_LEVEL_ERR:  Serial.print(F("LEVEL_ERR")); printN(r); printCause(r.cause); break;
    case emu::EV_KEY:
      Serial.print(F("KEY"));
      if (r.act == emu::ACT_ACK) { Serial.print(F(" act=ACK")); printKey(r.key); break; }
      printKey(r.key);
      Serial.print(F(" act="));
      switch (r.act) {
        case emu::ACT_START:      Serial.print(F("START")); break;
        case emu::ACT_STOP:       Serial.print(F("STOP")); break;
        case emu::ACT_START_CONT: Serial.print(F("START_CONT")); break;
        case emu::ACT_TO_CONT:    Serial.print(F("TO_CONT")); break;
        default:                  Serial.print(F("IGNORE")); break;
      }
      break;
    case emu::EV_KEY_HOLD:   Serial.print(F("KEY_HOLD")); printKey(r.key); break;
    case emu::EV_DLV_ON:     Serial.print(F("DLV_ON")); printKey(r.key); printMode(r.mode); break;
    case emu::EV_DOSER_OK:   Serial.print(F("DOSER_OK")); printN(r); break;
    case emu::EV_DOSER_ERR:  Serial.print(F("DOSER_ERR")); printN(r); printCause(r.cause); break;
    case emu::EV_DOSE_DONE:  Serial.print(F("DOSE_DONE")); printKey(r.key); printN(r); printCause(r.cause); break;
    case emu::EV_STOP_B5:    Serial.print(F("STOP_B5")); printN(r); if (r.mode == emu::MODE_CONT) printMode(r.mode); printCause(r.cause); break;
    case emu::EV_STOP_DOSE_KEY: Serial.print(F("STOP_B")); Serial.print(r.key); printN(r); if (r.mode == emu::MODE_CONT) printMode(r.mode); printCause(r.cause); break;
    case emu::EV_DLV_ERR:    Serial.print(F("DLV_ERR")); printN(r); if (r.mode == emu::MODE_CONT) printMode(r.mode); printCause(r.cause); break;
    case emu::EV_HW_ON:      Serial.print(F("HW_ON")); break;
    case emu::EV_HW_DONE:    Serial.print(F("HW_DONE")); printCause(r.cause); break;
    case emu::EV_STOP_HW:    Serial.print(F("STOP_HW")); printCause(r.cause); break;
    case emu::EV_OUT:
      Serial.print(F("OUT pm=")); Serial.print(r.pm);
      Serial.print(F(" ev1=")); Serial.print(r.ev1);
      Serial.print(F(" evl=")); Serial.print(r.evl);
      Serial.print(F(" evhw=")); Serial.print(r.evhw);
      printCause(r.cause);
      break;
    default:                 Serial.print(F("?")); break;
  }
  Serial.print('\n');
}

// Print at most one queued record per pass, and only if the 64-byte TX buffer has room (a line is under 56 bytes).
static void pumpLog() {
  if (g_logTail == g_logHead) return;
  if (Serial.availableForWrite() < 60) return;
  emu::EmuLogRecord r = g_logq[g_logTail];
  g_logTail = (uint8_t)((g_logTail + 1) % LOGQ_N);
  printRecord(r);
}

// ---- boot banner: contract and signal revisions, build ID and every parameter (BC-1 section 4.7) -------------------------
static void printBanner() {
  const emu::EmuParams& p = g_ctrl.params();
  Serial.print(F("# EMU-LOG aurelia_emulator ")); Serial.println(F(EMU_BUILD_ID));
  Serial.print(F("# contract ")); Serial.print(F(EMU_BC_VERSION));
  Serial.print(F("  signals ")); Serial.print(F(EMU_SIG_VERSION));
  Serial.println();
  Serial.println(F("# board: Uno-compatible clone ATmega328P (user-selected); pins PROVISIONAL (X2 route, 817 Module topology)"));
  Serial.println(F("# NOT hardware-tested. Doses set to the pour times of the real board on 28 Dec 2026 (E33)"));
  Serial.print(F("# P01 T_BOOT_ms=")); Serial.print(p.bootMs); Serial.println(F(" proposed"));
  Serial.print(F("# P02 T_KEY_DEBOUNCE_ms=")); Serial.print(p.keyDebounceMs); Serial.println(F(" proposed"));
  Serial.println(F("# P03 KEY_ACT_EDGE=PRESS pending(U7) fixed"));
  Serial.println(F("# P04 T_KEY_ACTION_ms=0 proposed fixed"));
  Serial.println(F("# P05 T_ONSET_SKEW_ms=0 pending(U8) fixed"));
  Serial.print(F("# P06 T_PULSE_MIN_ms=")); Serial.print(p.pulseMinIdleMs); Serial.println(F(" proposed"));
  for (uint8_t i = 0; i < 4; i++) {
    Serial.print(F("# P07 dose B")); Serial.print(i + 1); Serial.print('='); Serial.print(emu_cfg::P07_DOSE_CC_G1[i]);
    Serial.print(F("cc pulses=")); Serial.println(p.dosePulses[i]);
  }
  Serial.print(F("# P34 HOT_WATER_s=")); Serial.print(p.hotWaterMs / 1000UL); Serial.println(F(" user choice, not measured on the board"));
  Serial.print(F("# P35 HOT_WATER_SECOND_PRESS=")); Serial.print(p.hotWaterSecondPress ? F("STOP") : F("IGNORE")); Serial.println(F(" user choice"));
  Serial.print(F("# P08 T_DOSER_WINDOW_ms=")); Serial.print(p.doserWindowMs); Serial.println(F(" manufacturer/design intent"));
  Serial.print(F("# P09 DOSER_MIN_PULSES=")); Serial.print(p.doserMinPulses); Serial.println(F(" proposed"));
  Serial.print(F("# P10 DOSER_ERR_ACTION=")); Serial.print(p.doserErrAction ? F("STOP") : F("CONTINUE")); Serial.println(F(" manufacturer/design intent"));
  Serial.print(F("# P11 LATE_PULSES=")); Serial.print(p.latePulses ? F("COUNT") : F("IGNORE")); Serial.println(F(" pending(U5)"));
  Serial.print(F("# P12 T_DELIVERY_MAX_ms=")); Serial.print(p.deliveryMaxMs); Serial.println(F(" manufacturer/design intent; key 5: user report"));
  Serial.println(F("# P13 MAX_TIME_ACTION=OFF+LATCH manufacturer/design intent fixed"));
  Serial.print(F("# P14 T_FLOW_STALL_ms=")); Serial.print(p.flowStallMs); Serial.println(F(" (0=disabled) pending(U6)"));
  Serial.print(F("# P15 KEY5_IN_DOSE=")); Serial.print(p.key5InDose == emu_cfg::KEY5_DOSE_TO_CONTINUOUS ? F("TO_CONTINUOUS") : (p.key5InDose ? F("STOP") : F("IGNORE"))); Serial.println(F(" user report"));
  Serial.print(F("# P16 KEY5_IN_IDLE=")); Serial.print(p.key5InIdle ? F("START_CONTINUOUS") : F("IGNORE")); Serial.println(F(" user report"));
  Serial.print(F("# P17 DOSE_KEY_IN_DELIVERY=")); Serial.print(p.doseKeyInDelivery ? F("STOP") : F("IGNORE")); Serial.println(F(" proposed pending(U2)"));
  Serial.print(F("# P32 OTHER_DOSE_KEY_IN_DOSE=")); Serial.print(p.otherKeyInDose ? F("STOP") : F("IGNORE")); Serial.println(F(" proposed pending"));
  Serial.println(F("# P18 KEY_TIE_RULE=KEY5_ONLY proposed(U14) fixed"));
  Serial.println(F("# P19 ERROR_ACK=CONSUME manufacturer/design intent + proposed fixed"));
  Serial.print(F("# P33 KEY5_AFTER_OWN_CUTOFF=")); Serial.print(p.key5RestartsAfterCutoff ? F("CLEAR+START") : F("CLEAR")); Serial.println(F(" user belief, not observed"));
  Serial.print(F("# P20 T_LP_FILTER_ms=")); Serial.print(p.lpFilterMs); Serial.println(F(" proposed(U10)"));
  Serial.print(F("# P21 T_REFILL_MAX_ms=")); Serial.print(p.refillMaxMs); Serial.println(F(" manufacturer/design intent"));
  Serial.println(F("# P22 LEVEL_ERR_ACTION=HALT manufacturer/design intent + measured fixed"));
  Serial.print(F("# P23 REFILL_IN_DELIVERY=")); Serial.print(p.refillInDelivery ? F("SUSPEND") : F("ALLOW")); Serial.println(F(" pending(U11)"));
  Serial.println(F("# P24 START_IN_REFILL=ALLOW measured(onset) fixed"));
  Serial.println(F("# P25 START_WHEN_COLD=ALLOW measured(onset) fixed"));
  Serial.println(F("# P26 T_OFF_SKEW=0 PM_RUN_ON=0 pending(U8) fixed"));
  Serial.println(F("# P27 sampling: keys scanned (max 5 ms), LP every loop pass, S03 edge-timestamped (micros) proposed"));
  Serial.print(F("# P30 KEY5_IN_CONT=")); Serial.print(p.key5InCont ? F("STOP") : F("IGNORE")); Serial.println(F(" user report"));
  Serial.print(F("# P31 T_KEY_HOLD_ms=")); Serial.print(p.keyHoldMs); Serial.println(F(" proposed (log only)"));
  Serial.println(F("# open this port BEFORE a run: opening it resets an Uno"));
}

// ---- optional S05 NTC logging (compile-time flag, default OFF) ------------------------------------------------
#if EMU_ENABLE_NTC_LOG
static uint8_t g_ntcPhase = 0;             // 0 idle, 1 excitation on, waiting for settling
static uint32_t g_ntcT = 0;
static int8_t g_ntcClass = -1;
static void pumpNtc(uint32_t nowMs) {
  if (g_ntcPhase == 0) {
    if ((uint32_t)(nowMs - g_ntcT) >= 500UL) {            // one sample per 500 ms (BC-1 S10, proposed)
      digitalWrite(PIN_S10_DRV_NTC_EXC, HIGH);
      g_ntcT = nowMs; g_ntcPhase = 1;
    }
  } else if ((uint32_t)(nowMs - g_ntcT) >= 6UL) {          // settle >= 5 ms before reading A0 (SIG-1 S10)
    uint16_t counts = analogRead(PIN_S05_IN_NTC);
    digitalWrite(PIN_S10_DRV_NTC_EXC, LOW);
    g_ntcPhase = 0;
    g_ntcT = nowMs;
    int8_t cls = (int8_t)emu::classifyNtc(counts, S05_HOT_MIN_COUNTS, S05_MISSING_MAX_COUNTS);
    if (cls != g_ntcClass && Serial.availableForWrite() >= 40) {
      g_ntcClass = cls;
      Serial.print(nowMs);
      Serial.print(F(" NTC class="));
      Serial.print(cls == emu::NTC_HOT ? F("HOT") : (cls == emu::NTC_MISSING ? F("MISSING") : F("COLD")));
      Serial.print(F(" counts=")); Serial.print(counts);
      Serial.print('\n');
    }
  }
}
#endif

// ---- key scan (KeyScan.h): one common LOW at a time, never blocking ----------------------------------------------
static void driveKeyCommon(uint8_t slot) {
  digitalWrite(PIN_KEY_COM[slot], LOW);   // the latch is already LOW: a common is never driven HIGH
  pinMode(PIN_KEY_COM[slot], OUTPUT);
  g_keySlotUs = micros();
}
static void scanKeys() {
  if ((uint32_t)(micros() - g_keySlotUs) < KEY_SETTLE_US) return;
  g_keys = emu::keysAfterSlot(g_keys, g_keySlot, digitalRead(PIN_KEY_LINE5) == IN_ACTIVE_LEVEL,
                              digitalRead(PIN_KEY_LINE7) == IN_ACTIVE_LEVEL);
  pinMode(PIN_KEY_COM[g_keySlot], INPUT);  // release: high impedance
  g_keySlot = (uint8_t)((g_keySlot + 1) % emu::KEY_SLOTS);
  driveKeyCommon(g_keySlot);
}

// ---- setup / loop -----------------------------------------------------------------------------------------------
static void writeOutputs() {
  // Pins change only when the controller's logical output changes (BC-1 I2). PM = EV1 OR EVL OR EVHW comes from the controller.
  const bool pm = g_ctrl.pm(), ev1 = g_ctrl.ev1(), evl = g_ctrl.evl(), evhw = g_ctrl.evhw();
  if (pm != g_wPm)   { digitalWrite(PIN_S06_OUT_PM,  pm  ? OUT_ON_LEVEL : OUT_OFF_LEVEL); g_wPm = pm; }
  if (ev1 != g_wEv1) { digitalWrite(PIN_S07_OUT_EV1, ev1 ? OUT_ON_LEVEL : OUT_OFF_LEVEL); g_wEv1 = ev1; }
  if (evl != g_wEvl) { digitalWrite(PIN_S08_OUT_EVL, evl ? OUT_ON_LEVEL : OUT_OFF_LEVEL); g_wEvl = evl; }
  if (evhw != g_wEvhw) { digitalWrite(PIN_S14_OUT_EVHW, evhw ? OUT_ON_LEVEL : OUT_OFF_LEVEL); g_wEvhw = evhw; }
}

void setup() {
  // T01: outputs OFF from the first instruction: write LOW before the pin becomes an output (SIG-1 r2.1).
  digitalWrite(PIN_S06_OUT_PM, OUT_OFF_LEVEL);  pinMode(PIN_S06_OUT_PM, OUTPUT);
  digitalWrite(PIN_S07_OUT_EV1, OUT_OFF_LEVEL); pinMode(PIN_S07_OUT_EV1, OUTPUT);
  digitalWrite(PIN_S08_OUT_EVL, OUT_OFF_LEVEL); pinMode(PIN_S08_OUT_EVL, OUTPUT);
  digitalWrite(PIN_S14_OUT_EVHW, OUT_OFF_LEVEL); pinMode(PIN_S14_OUT_EVHW, OUTPUT);
  // Inputs per SIG-1: key lines and S04 INPUT_PULLUP; S03 INPUT only (never INPUT_PULLUP: the adapter's external 47 kohm is the pull-up).
  pinMode(PIN_KEY_LINE5, PINMODE_KEY_LINE);
  pinMode(PIN_KEY_LINE7, PINMODE_KEY_LINE);
  pinMode(PIN_S04_IN_LP, PINMODE_S04);
  pinMode(PIN_S03_IN_FLOW_G1, PINMODE_S03);
  driveKeyCommon(0);   // key commons are high impedance in reset, so no key can read PRESSED before this
#if EMU_ENABLE_NTC_LOG
  digitalWrite(PIN_S10_DRV_NTC_EXC, LOW); pinMode(PIN_S10_DRV_NTC_EXC, OUTPUT);
#endif

  // t = 0 is setup() entry for BC-1 P01 (BOOT).
  g_ctrl.begin(millis(), emu::EmuParams::defaults(), &logSink, 0);

  Serial.begin(115200);
  printBanner();

  attachInterrupt(digitalPinToInterrupt(PIN_S03_IN_FLOW_G1), isrS03, CHANGE);
  g_lastLoopUs = micros();
}

void loop() {
  // 1. S03: drain the ring, then take a consistent clock + pin snapshot with interrupts off.
  //    Draining again INSIDE the critical section means no queued edge can exist at the snapshot, so every edge the
  //    filter has not seen occurred after nowUs (or is latched and runs right after interrupts()). A closing edge that
  //    is not yet seen is therefore at most a few microseconds old, so a pulse the filter accepts at nowUs was
  //    already at least 2 ms long. The pop is a few microseconds; ISR latency stays far below the 2 ms minimum phase.
  emu::Edge e;
  while (g_ring.pop(e)) g_ctrl.onS03Edge(e.tUs, e.pulse != 0);   // bulk drain with interrupts on
  uint32_t nowUs;
  bool pinPulse;
  noInterrupts();
  while (g_ring.pop(e)) g_ctrl.onS03Edge(e.tUs, e.pulse != 0);   // edges that arrived since the bulk drain
  pinPulse = (digitalRead(PIN_S03_IN_FLOW_G1) == LOW);
  nowUs = micros();                       // read AFTER the final drain
  interrupts();
  // Resynchronise the line level from the pin only after a ring overflow (an edge was lost). Comparing on every pass
  // would race with an edge that is latched but whose ISR has not run yet.
  const uint16_t ovf = g_ring.overflowCount();
  if (ovf != g_lastOvf) { g_lastOvf = ovf; if (pinPulse != g_ctrl.s03LinePulse()) g_ctrl.onS03Edge(nowUs, pinPulse); }

  // 2. Keys and level probe (active LOW at the pin), one controller evaluation (BC-1 4.4)
  const uint32_t nowMs = millis();
  scanKeys();
  const bool s04 = (digitalRead(PIN_S04_IN_LP) == IN_ACTIVE_LEVEL);   // LOW = WET
  g_ctrl.update(nowMs, nowUs, g_keys, s04);

  // 3. Outputs
  writeOutputs();

  // 4. Logging (never blocks)
  pumpLog();
  if (g_ctrl.pulseCount() != g_lastLoggedN && (uint32_t)(nowMs - g_lastPulseLogMs) >= 1000UL &&
      g_ctrl.ev1() && g_logTail == g_logHead && Serial.availableForWrite() >= 40) {
    // rate-limited pulse count (at most one line per second while delivering)
    g_lastLoggedN = g_ctrl.pulseCount();
    g_lastPulseLogMs = nowMs;
    Serial.print(nowMs); Serial.print(F(" PULSES n=")); Serial.print(g_lastLoggedN); Serial.print('\n');
  }
  if (!g_ctrl.ev1()) g_lastLoggedN = 0;

  // 5. Loop-gap diagnostics for P27 (LP at most 1 ms apart; a key at most 5 ms, i.e. four slots)
  const uint32_t gap = (uint32_t)(nowUs - g_lastLoopUs);
  g_lastLoopUs = nowUs;
  if (gap > g_maxGapUs) g_maxGapUs = gap;
  if ((uint32_t)(nowMs - g_lastWarnMs) >= 10000UL && Serial.availableForWrite() >= 60) {
    g_lastWarnMs = nowMs;
    if (g_maxGapUs >= 1000UL || g_ring.overflowCount() != 0 || g_logDrops != 0) {
      Serial.print(nowMs); Serial.print(F(" WARN loop_max_us=")); Serial.print(g_maxGapUs);
      Serial.print(F(" ring_ovf=")); Serial.print(g_ring.overflowCount());
      Serial.print(F(" log_drop=")); Serial.print(g_logDrops); Serial.print('\n');
    }
    g_maxGapUs = 0;
  }

#if EMU_ENABLE_NTC_LOG
  pumpNtc(nowMs);
#endif
}
