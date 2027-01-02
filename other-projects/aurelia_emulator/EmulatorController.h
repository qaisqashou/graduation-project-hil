// EmulatorController.h -- portable Aurelia controller model for Group 1 keys 1-5 and hot water (BC-1 r1.1 extended by BC-2 r3).
//
// No Arduino.h, no STL, no heap, no exceptions. C++11 (AVR core 1.8.8 builds with -std=gnu++11).
// The same source is compiled by the Arduino sketch and by the host replay in test/.
//
// Inputs   : sampled key levels as a bit mask (KeyScan.h), level probe S04, raw S03 edges with microsecond timestamps,
//            a uint32_t millisecond clock (and a microsecond clock for the S03 path).
// Outputs  : logical PM / EV1 / EVL / EVHW, and an event/cause log callback (EMU-LOG, BC-1 section 4.7).
// Timing   : every elapsed-time comparison is wrap-safe: (uint32_t)(now - t0) >= T.
#pragma once

#include <stdint.h>
#include "KeyScan.h"

namespace emu {

// ---- runtime parameter set (defaults come from EmulatorConfig.h; tests may override) ----------
struct EmuParams {
  uint32_t bootMs;            // P01
  uint32_t keyDebounceMs;     // P02
  uint32_t pulseMinIdleMs;    // P06 (S03 min IDLE before a pulse start; SIG-1 S03_MIN_IDLE_MS)
  uint32_t pulseMinPulseMs;   // P06 (S03 min PULSE after a pulse start; SIG-1 S03_MIN_PULSE_MS)
  uint16_t dosePulses[4];     // P07 for keys 1..4 (programmed cc x P07b)
  uint32_t doserWindowMs;     // P08
  uint16_t doserMinPulses;    // P09
  uint8_t  doserErrAction;    // P10
  uint8_t  latePulses;        // P11
  uint32_t deliveryMaxMs;     // P12
  uint32_t flowStallMs;       // P14 (0 = disabled)
  uint8_t  key5InDose;        // P15
  uint8_t  key5InIdle;        // P16
  uint8_t  doseKeyInDelivery; // P17
  uint8_t  otherKeyInDose;    // P32
  bool     key5RestartsAfterCutoff;  // P33
  uint32_t lpFilterMs;        // P20
  uint32_t refillMaxMs;       // P21
  uint8_t  refillInDelivery;  // P23
  uint8_t  key5InCont;        // P30
  uint32_t keyHoldMs;         // P31
  uint32_t hotWaterMs;        // P34 (seconds x 1000)
  uint8_t  hotWaterSecondPress;  // P35

  static EmuParams defaults();  // fills every field from EmulatorConfig.h
};

// ---- log record (EMU-LOG, BC-1 section 4.7); a fixed-size POD so it can be queued without heap ----
enum EmuEvent : uint8_t {
  EV_BOOT = 1,       // boot banner follows; cause X3
  EV_RUN,            // lp = WET / DRY (aux)
  EV_REFILL_ON,
  EV_REFILL_OFF,
  EV_LEVEL_ERR,      // n, cause C4
  EV_KEY,            // key (1..5, KEY_HW), act
  EV_KEY_HOLD,       // key
  EV_DLV_ON,         // mode DOSE / CONT, key
  EV_DOSER_OK,       // n
  EV_DOSER_ERR,      // n (cause C3 when P10 = STOP)
  EV_DOSE_DONE,      // n, cause C1
  EV_STOP_B5,        // n, mode (DOSE / CONT), cause X1
  EV_STOP_DOSE_KEY,  // n, key, cause X2
  EV_DLV_ERR,        // n, cause C2
  EV_HW_ON,          // hot water starts
  EV_HW_DONE,        // P34 reached, cause C5
  EV_STOP_HW,        // second press, cause X4
  EV_OUT             // pm, ev1, evl, evhw
};

enum EmuCause : uint8_t {
  CAUSE_NONE = 0,
  CAUSE_C1_DOSE_DONE,     // controller: n reached P07
  CAUSE_C2_DLV_ERR,       // controller: 120 s limit
  CAUSE_C3_DOSER_STOP,    // controller: doser window with P10 = STOP
  CAUSE_C4_LEVEL_ERR,     // controller: refill limit
  CAUSE_C5_HW_DONE,       // controller: hot-water time reached (P34)
  CAUSE_X1_STOP_B5,       // key 5 (dashboard "Stop")
  CAUSE_X2_STOP_DOSE_KEY, // dose key pressed during a delivery
  CAUSE_X3_RESET,         // power / reset
  CAUSE_X4_STOP_HW        // hot-water key pressed again
};

enum EmuKeyAct : uint8_t { ACT_NONE = 0, ACT_START, ACT_STOP, ACT_START_CONT, ACT_IGNORE, ACT_ACK, ACT_TO_CONT };
enum EmuMode : uint8_t { MODE_NONE = 0, MODE_DOSE, MODE_CONT };

struct EmuLogRecord {
  uint32_t tMs;       // controller clock, ms
  uint16_t n;         // accepted pulses since delivery onset (where meaningful)
  uint8_t  event;     // EmuEvent
  uint8_t  cause;     // EmuCause
  uint8_t  key;       // 0, 1..5 or KEY_HW
  uint8_t  act;       // EmuKeyAct
  uint8_t  mode;      // EmuMode
  uint8_t  lpWet;     // 1 = WET (EV_RUN)
  uint8_t  pm, ev1, evl, evhw;  // output snapshot (EV_OUT; also filled on every record)
};

typedef void (*EmuLogFn)(void* ctx, const EmuLogRecord& rec);

// ---- states (BC-1 section 4.1) -------------------------------------------------------------
enum Region : uint8_t { REGION_BOOT = 0, REGION_RUN, REGION_HALT };
enum G1State : uint8_t { G1_IDLE = 0, G1_ONSET, G1_DOSE, G1_NOFLOW, G1_CONT, G1_ERRLATCH };
enum LevelState : uint8_t { LVL_OK = 0, LVL_REFILL };

// ---- helpers: wrap-safe elapsed time ---------------------------------------------------------
static inline bool elapsedAtLeast(uint32_t now, uint32_t t0, uint32_t d) {
  return (uint32_t)(now - t0) >= d;
}

// ---- input conditioning primitives (also exercised directly by the host tests) -----------------
// Debounced boolean: changes after reading the new level continuously for `holdMs` (BC-1 4.3 keys, P02;
// level probe, P20). Bounce restarts the timer.
class DebouncedBit {
 public:
  void reset(bool initial, uint32_t now) { stable_ = initial; cand_ = initial; since_ = now; }
  // returns +1 when it just became true, -1 when it just became false, 0 otherwise
  int8_t sample(bool raw, uint32_t now, uint32_t holdMs) {
    if (raw == stable_) { cand_ = stable_; return 0; }
    if (raw != cand_) { cand_ = raw; since_ = now; }
    if (elapsedAtLeast(now, since_, holdMs)) {
      stable_ = raw;
      return raw ? 1 : -1;
    }
    return 0;
  }
  bool stable() const { return stable_; }
 private:
  bool stable_, cand_;
  uint32_t since_;
};

// S03 glitch filter (BC-1 4.3 flowmeter, P06): a pulse start is accepted when the line enters PULSE after
// at least minIdle of IDLE and then stays PULSE for at least minPulse. The count is made at pulse start + minPulse.
// Timestamps are microseconds from one free-running uint32_t counter; only differences are used.
class PulseFilter {
 public:
  void reset();
  void edge(uint32_t tUs, bool pulseLevel, uint32_t minIdleUs, uint32_t minPulseUs);
  void poll(uint32_t nowUs, uint32_t minIdleUs, uint32_t minPulseUs);
  uint16_t takeAccepted() { uint16_t a = accepted_; accepted_ = 0; return a; }
  bool linePulse() const { return line_; }
  uint32_t glitchCount() const { return glitches_; }
 private:
  bool line_;            // true = PULSE (low at the pin)
  bool idleConfirmed_;   // line has been IDLE for >= minIdle (long-idle flag; avoids a 71-minute micros() wrap error)
  bool pending_;         // a candidate pulse start awaiting its minPulse
  uint32_t idleSince_;
  uint32_t pulseStart_;
  uint16_t accepted_;
  uint32_t glitches_;
};

// ---- the controller ---------------------------------------------------------------------------
class EmulatorController {
 public:
  EmulatorController();

  // T01: enter BOOT at nowMs. Outputs OFF. Logs EV_BOOT (cause X3).
  void begin(uint32_t nowMs, const EmuParams& params, EmuLogFn logFn, void* logCtx);

  // Raw S03 edge from the capture ISR (drained by the caller). tUs = micros() at the edge;
  // pulseLevel = true when the line is LOW (PULSE). Call before update() for the same iteration.
  void onS03Edge(uint32_t tUs, bool pulseLevel);

  // One evaluation (BC-1 4.4). keys: bit (k - 1) set = key k PRESSED (keyBit()). s04Wet: true = WET (pin LOW).
  // nowUs must be sampled AFTER the S03 edges were drained.
  void update(uint32_t nowMs, uint32_t nowUs, uint8_t keys, bool s04Wet);

  // outputs (logical)
  bool pm() const { return ev1() || evl() || evhw(); }   // I1: PM = EV1 OR EVL OR EVHW
  bool ev1() const { return outEv1_; }
  bool evl() const { return outEvl_; }
  bool evhw() const { return outEvhw_; }

  Region region() const { return region_; }
  G1State g1() const { return g1_; }
  LevelState level() const { return lvl_; }
  uint16_t pulseCount() const { return n_; }
  uint8_t activeDoseKey() const { return doseKey_; }   // 1..4 during a dose, else 0
  bool lpWet() const { return lp_.stable(); }
  bool s03LinePulse() const { return pf_.linePulse(); }
  uint32_t s03Glitches() const { return pf_.glitchCount(); }
  const EmuParams& params() const { return p_; }

 private:
  static bool delivering(G1State s) { return s == G1_ONSET || s == G1_DOSE || s == G1_NOFLOW || s == G1_CONT; }
  void emit(EmuEvent ev, EmuCause cause, uint8_t key, uint8_t act, uint8_t mode, uint8_t lpWet);
  void startDelivery(uint32_t now, EmuMode mode, uint8_t key);
  void endDelivery(uint32_t now, G1State next, EmuEvent ev, EmuCause cause, uint8_t mode, uint8_t stopKey = 0);
  void haltLevelError(uint32_t now);
  void enterRun(uint32_t now);
  void onPulse(uint32_t now);
  void onKey5(uint32_t now);
  void onDoseKey(uint32_t now, uint8_t key);
  void onHotWaterKey(uint32_t now);
  void endHotWater(EmuEvent ev, EmuCause cause);
  uint16_t doseTarget() const { return p_.dosePulses[doseKey_ ? doseKey_ - 1 : 0]; }
  void computeOutputs(uint32_t now);

  EmuParams p_;
  EmuLogFn log_;
  void* logCtx_;
  uint32_t nowMs_;          // clock of the evaluation in progress (stamped on log records)

  Region region_;
  G1State g1_;
  LevelState lvl_;

  DebouncedBit key_[KEY_COUNT], lp_;   // key_[k - 1] = key k
  PulseFilter pf_;
  uint32_t latestUs_;       // newest microsecond reading seen (clock or edge timestamp), signed-compared
  bool usValid_;

  uint32_t tBoot_;
  uint32_t tOn_;
  uint32_t tRefill_;
  uint32_t tLastPulse_;     // for the optional stall rule (P14)
  uint16_t n_;
  bool doserChecked_;       // DOSER_OK / DOSER_ERR already logged for this delivery
  uint8_t doseKey_;         // key that started the running dose (1..4), 0 otherwise
  bool cutWasCont_;         // the last delivery was a key 5 one (P33 uses it in G1_ERRLATCH)
  bool hwRun_;              // hot water running. Independent of g1_: both may run at once (manual 6.6)
  uint32_t tHwOn_;
  uint32_t keyPressedAt_[KEY_COUNT];
  uint8_t holdLogged_;      // bit mask, as keys

  bool outEv1_, outEvl_, outEvhw_, outPm_;   // last committed outputs (for change detection)
  EmuCause lastCause_;             // cause of the output change being committed (I3)
};

// ---- S05 NTC classification (SIG-1 r2.1 section 4, A0 section 13.9). Used for logging only. --------
enum NtcClass : uint8_t { NTC_COLD = 0, NTC_HOT, NTC_MISSING };
NtcClass classifyNtc(uint16_t adcCounts, uint16_t hotMinCounts, uint16_t missingMaxCounts);

}  // namespace emu
