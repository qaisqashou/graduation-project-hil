// EmulatorController.cpp -- portable controller for run EMU-G1B1. Implements BC-1 r1.1.
// See EmulatorController.h. No Arduino.h, no STL, no heap, no exceptions.
//
// Citation key: Txx / Pxx / Ixx / Xx / Cx = BC-1 r1.1 (docs/aurelia-emulator/03_behavior_contract.md);
//               Exx = 01_evidence.md; Rxx / I-x = 02_research.md; A0/A1 = 04_adapter_design.md.
#define EMU_CONFIG_PORTABLE_ONLY 1
#include "EmulatorController.h"
#include "EmulatorConfig.h"

namespace emu {

// ---------------------------------------------------------------------------------------------
// Parameter defaults (every value is a named constant in EmulatorConfig.h with its P-ID and status)
// ---------------------------------------------------------------------------------------------
EmuParams EmuParams::defaults() {
  EmuParams p;
  p.bootMs           = emu_cfg::P01_T_BOOT_MS;
  p.keyDebounceMs    = emu_cfg::P02_T_KEY_DEBOUNCE_MS;
  p.pulseMinIdleMs   = emu_cfg::P06_T_PULSE_MIN_MS;
  p.pulseMinPulseMs  = emu_cfg::P06_T_PULSE_MIN_MS;
  p.dosePulses       = emu_cfg::P07_DOSE_PULSES_G1B1;
  p.doserWindowMs    = emu_cfg::P08_T_DOSER_WINDOW_MS;
  p.doserMinPulses   = emu_cfg::P09_DOSER_MIN_PULSES;
  p.doserErrAction   = emu_cfg::P10_DOSER_ERR_ACTION;
  p.latePulses       = emu_cfg::P11_LATE_PULSES;
  p.deliveryMaxMs    = emu_cfg::P12_T_DELIVERY_MAX_MS;
  p.flowStallMs      = emu_cfg::P14_T_FLOW_STALL_MS;
  p.key5InDose       = emu_cfg::P15_KEY5_IN_DOSE;
  p.key5InIdle       = emu_cfg::P16_KEY5_IN_IDLE;
  p.key1InDelivery   = emu_cfg::P17_KEY1_IN_DELIVERY;
  p.lpFilterMs       = emu_cfg::P20_T_LP_FILTER_MS;
  p.refillMaxMs      = emu_cfg::P21_T_REFILL_MAX_MS;
  p.refillInDelivery = emu_cfg::P23_REFILL_IN_DELIVERY;
  p.key5InCont       = emu_cfg::P30_KEY5_IN_CONT;
  p.keyHoldMs        = emu_cfg::P31_T_KEY_HOLD_MS;
  return p;
}

// ---------------------------------------------------------------------------------------------
// S03 glitch filter. BC-1 section 4.3 "Flowmeter", P06, SIG-1 r2.1 S03_MIN_IDLE_MS / S03_MIN_PULSE_MS.
// A pulse is accepted when the line enters PULSE after >= minIdle of IDLE and then stays PULSE >= minPulse.
// The count is made at pulse start + minPulse. A shorter excursion in either direction changes nothing (X-D4).
// Evidence: A0 section 13.4 (proposed), E12/E18 (the real board rejected some PC817 pulses), R09/I-2.
// ---------------------------------------------------------------------------------------------
void PulseFilter::reset() {
  line_ = false;
  idleConfirmed_ = true;  // assume the line has been idle for a long time at start-up
  pending_ = false;
  idleSince_ = 0;
  pulseStart_ = 0;
  accepted_ = 0;
  glitches_ = 0;
}

void PulseFilter::edge(uint32_t tUs, bool pulseLevel, uint32_t minIdleUs, uint32_t minPulseUs) {
  if (pulseLevel == line_) return;  // duplicate edge (a missed edge was resynchronised): nothing to do
  if (pulseLevel) {
    // Falling edge at the pin: line enters PULSE. Candidate only if the IDLE before it was long enough.
    pending_ = idleConfirmed_ || elapsedAtLeast(tUs, idleSince_, minIdleUs);
    if (!pending_) glitches_++;  // IDLE too short: not a pulse start (X-D4 IDLE glitch)
    pulseStart_ = tUs;
    idleConfirmed_ = false;
    line_ = true;
  } else {
    // Rising edge: line returns to IDLE.
    if (pending_) {
      if (elapsedAtLeast(tUs, pulseStart_, minPulseUs)) accepted_++;  // late drain: still a valid pulse
      else glitches_++;                                               // PULSE shorter than minPulse (X-D4 PULSE glitch)
      pending_ = false;
    }
    line_ = false;
    idleSince_ = tUs;
    idleConfirmed_ = false;
  }
}

void PulseFilter::poll(uint32_t nowUs, uint32_t minIdleUs, uint32_t minPulseUs) {
  if (line_) {
    // A poll time older than the pending edge (signed difference < 0) must never accept it. The sketch reads micros()
    // after its final ring drain, so this is a second line of defence (the controller also keeps the newest time seen).
    if (pending_ && (int32_t)(nowUs - pulseStart_) >= 0 && elapsedAtLeast(nowUs, pulseStart_, minPulseUs)) {
      accepted_++;  // T23/T26 count at pulse start + 2 ms
      pending_ = false;
    }
  } else if (!idleConfirmed_ && (int32_t)(nowUs - idleSince_) >= 0 && elapsedAtLeast(nowUs, idleSince_, minIdleUs)) {
    idleConfirmed_ = true;
  }
}

// ---------------------------------------------------------------------------------------------
// Controller
// ---------------------------------------------------------------------------------------------
EmulatorController::EmulatorController()
    : p_(EmuParams::defaults()), log_(0), logCtx_(0), nowMs_(0),
      region_(REGION_BOOT), g1_(G1_IDLE), lvl_(LVL_OK),
      latestUs_(0), usValid_(false),
      tBoot_(0), tOn_(0), tRefill_(0), tLastPulse_(0), n_(0), doserChecked_(false),
      k1PressedAt_(0), k2PressedAt_(0), k1HoldLogged_(false), k2HoldLogged_(false),
      outEv1_(false), outEvl_(false), outPm_(false), lastCause_(CAUSE_NONE) {
  k1_.reset(false, 0);
  k2_.reset(false, 0);
  lp_.reset(false, 0);
  pf_.reset();
}

void EmulatorController::emit(EmuEvent ev, EmuCause cause, uint8_t key, uint8_t act, uint8_t mode, uint8_t lpWet) {
  if (!log_) return;
  EmuLogRecord r;
  r.tMs = nowMs_;
  r.n = n_;
  r.event = ev;
  r.cause = cause;
  r.key = key;
  r.act = act;
  r.mode = mode;
  r.lpWet = lpWet;
  r.pm = outPm_;
  r.ev1 = outEv1_;
  r.evl = outEvl_;
  log_(logCtx_, r);
}

// T01: reset / power-on -> BOOT. EV1, EVL, PM OFF; inputs ignored until P01 (T02). I4/T39: key filters start RELEASED.
void EmulatorController::begin(uint32_t nowMs, const EmuParams& params, EmuLogFn logFn, void* logCtx) {
  p_ = params;
  log_ = logFn;
  logCtx_ = logCtx;
  nowMs_ = nowMs;
  region_ = REGION_BOOT;
  g1_ = G1_IDLE;
  lvl_ = LVL_OK;
  k1_.reset(false, nowMs);
  k2_.reset(false, nowMs);
  lp_.reset(false, nowMs);  // "The level reads DRY until the first stable reading" (BC-1 4.3)
  pf_.reset();
  usValid_ = false;
  tBoot_ = nowMs;
  tOn_ = tRefill_ = tLastPulse_ = nowMs;
  n_ = 0;
  doserChecked_ = false;
  k1PressedAt_ = k2PressedAt_ = nowMs;
  k1HoldLogged_ = k2HoldLogged_ = false;
  outEv1_ = outEvl_ = outPm_ = false;
  lastCause_ = CAUSE_NONE;
  emit(EV_BOOT, CAUSE_X3_RESET, 0, ACT_NONE, MODE_NONE, 0);  // T41: cause X3 is logged on the boot banner
}

void EmulatorController::onS03Edge(uint32_t tUs, bool pulseLevel) {
  if (!usValid_) { latestUs_ = tUs; usValid_ = true; }
  else if ((int32_t)(tUs - latestUs_) > 0) latestUs_ = tUs;
  pf_.edge(tUs, pulseLevel, p_.pulseMinIdleMs * 1000UL, p_.pulseMinPulseMs * 1000UL);
}

void EmulatorController::startDelivery(uint32_t now, EmuMode mode) {
  g1_ = (mode == MODE_DOSE) ? G1_ONSET : G1_CONT;  // T20/T21/T22 (dose), T32 (continuous)
  tOn_ = now;
  n_ = 0;  // I5: n restarts at 0 at every onset
  doserChecked_ = false;
  tLastPulse_ = now;
  emit(EV_DLV_ON, CAUSE_NONE, 0, ACT_NONE, mode, 0);
}

// Common end of a delivery: T26, T28, T30, T30c, T31, T25 (P10 = STOP). EV1 OFF; PM follows via the output equation (T38).
void EmulatorController::endDelivery(uint32_t now, G1State next, EmuEvent ev, EmuCause cause, uint8_t mode) {
  (void)now;
  g1_ = next;
  lastCause_ = cause;
  emit(ev, cause, 0, ACT_NONE, mode, 0);  // carries n_ (the pulse count at the end)
}

// T12 / T36: refill limit -> HALT. EV1, EVL, PM OFF. Only a reset recovers (T13, P22, E20, E07).
void EmulatorController::haltLevelError(uint32_t now) {
  (void)now;
  if (!delivering(g1_)) n_ = 0;
  region_ = REGION_HALT;
  g1_ = G1_IDLE;
  lastCause_ = CAUSE_C4_LEVEL_ERR;
  emit(EV_LEVEL_ERR, CAUSE_C4_LEVEL_ERR, 0, ACT_NONE, MODE_NONE, 0);
}

// T03 (probe WET) / T04 (probe DRY): BOOT -> RUN at t = P01. Refill clock starts at P01 (P21, E07 ~92 s = P01 + 90 s).
void EmulatorController::enterRun(uint32_t now) {
  region_ = REGION_RUN;
  g1_ = G1_IDLE;
  n_ = 0;
  if (lp_.stable()) {
    lvl_ = LVL_OK;
    emit(EV_RUN, CAUSE_NONE, 0, ACT_NONE, MODE_NONE, 1);
  } else {
    lvl_ = LVL_REFILL;
    tRefill_ = now;
    emit(EV_RUN, CAUSE_NONE, 0, ACT_NONE, MODE_NONE, 0);
    emit(EV_REFILL_ON, CAUSE_NONE, 0, ACT_NONE, MODE_NONE, 0);
  }
}

// T23, T26, T29. Called once per accepted S03 pulse (counted at pulse start + P06). T35: ignored when not delivering.
void EmulatorController::onPulse(uint32_t now) {
  if (!delivering(g1_)) return;
  if (n_ < 0xFFFFu) n_++;
  tLastPulse_ = now;
  switch (g1_) {
    case G1_ONSET:
    case G1_DOSE:
      if (n_ >= p_.dosePulses) endDelivery(now, G1_IDLE, EV_DOSE_DONE, CAUSE_C1_DOSE_DONE, MODE_DOSE);  // T26, C1
      break;
    case G1_NOFLOW:
      // T29: P11 = IGNORE keeps the delivery running; P11 = COUNT lets late flow finish the dose (pending U5).
      if (p_.latePulses == emu_cfg::LATE_PULSES_COUNT && n_ >= p_.dosePulses)
        endDelivery(now, G1_IDLE, EV_DOSE_DONE, CAUSE_C1_DOSE_DONE, MODE_DOSE);
      break;
    default:  // G1_CONT: counts for the log only (T23, T33)
      break;
  }
}

// S02 (G1 key 5 = continuous key by family convention R01; dashboard "Stop"). T30, T30c, T32, T34.
void EmulatorController::onKey5(uint32_t now) {
  switch (g1_) {
    case G1_ERRLATCH:  // T34 / P19: consumed as an acknowledgement
      g1_ = G1_IDLE;
      emit(EV_KEY, CAUSE_NONE, 5, ACT_ACK, MODE_NONE, 0);
      break;
    case G1_IDLE:      // T32 / P16
      if (p_.key5InIdle == emu_cfg::KEY5_IDLE_START_CONTINUOUS) {
        emit(EV_KEY, CAUSE_NONE, 5, ACT_START_CONT, MODE_NONE, 0);
        startDelivery(now, MODE_CONT);
      } else {
        emit(EV_KEY, CAUSE_NONE, 5, ACT_IGNORE, MODE_NONE, 0);
      }
      break;
    case G1_CONT:      // T30c / P30
      if (p_.key5InCont == emu_cfg::KEY_STOP) {
        emit(EV_KEY, CAUSE_NONE, 5, ACT_STOP, MODE_CONT, 0);
        endDelivery(now, G1_IDLE, EV_STOP_B5, CAUSE_X1_STOP_B5, MODE_CONT);
      } else {
        emit(EV_KEY, CAUSE_NONE, 5, ACT_IGNORE, MODE_CONT, 0);
      }
      break;
    default:           // G1_ONSET, G1_DOSE, G1_NOFLOW: T30 / P15
      if (p_.key5InDose == emu_cfg::KEY_STOP) {
        emit(EV_KEY, CAUSE_NONE, 5, ACT_STOP, MODE_DOSE, 0);
        endDelivery(now, G1_IDLE, EV_STOP_B5, CAUSE_X1_STOP_B5, MODE_DOSE);
      } else {
        emit(EV_KEY, CAUSE_NONE, 5, ACT_IGNORE, MODE_DOSE, 0);
      }
      break;
  }
}

// S01 (G1 key 1, a dose key). T20-T22, T31, T34.
void EmulatorController::onKey1(uint32_t now) {
  switch (g1_) {
    case G1_ERRLATCH:  // T34 / P19
      g1_ = G1_IDLE;
      emit(EV_KEY, CAUSE_NONE, 1, ACT_ACK, MODE_NONE, 0);
      break;
    case G1_IDLE:      // T20 (T21 during refill, T22 cold/probe missing: P24, P25 allow the start)
      emit(EV_KEY, CAUSE_NONE, 1, ACT_START, MODE_NONE, 0);
      startDelivery(now, MODE_DOSE);
      break;
    default:           // T31 / P17: a second press in any delivering state
      if (p_.key1InDelivery == emu_cfg::KEY_STOP) {
        emit(EV_KEY, CAUSE_NONE, 1, ACT_STOP, g1_ == G1_CONT ? MODE_CONT : MODE_DOSE, 0);
        endDelivery(now, G1_IDLE, EV_STOP_B1, CAUSE_X2_STOP_B1, g1_ == G1_CONT ? MODE_CONT : MODE_DOSE);
      } else {
        emit(EV_KEY, CAUSE_NONE, 1, ACT_IGNORE, g1_ == G1_CONT ? MODE_CONT : MODE_DOSE, 0);
      }
      break;
  }
}

// BC-1 4.2 output equations, I1, I2. Written (and logged) only when a value changes.
void EmulatorController::computeOutputs(uint32_t now) {
  (void)now;
  const bool run = (region_ == REGION_RUN);
  const bool ev1 = run && delivering(g1_);
  const bool suspend = (p_.refillInDelivery == emu_cfg::REFILL_IN_DELIVERY_SUSPEND) && ev1;  // P23
  const bool evl = run && (lvl_ == LVL_REFILL) && !suspend;
  const bool pm = ev1 || evl;  // I1: PM = EV1 OR EVL, P05 = P26 = 0
  if (ev1 != outEv1_ || evl != outEvl_ || pm != outPm_) {
    outEv1_ = ev1;
    outEvl_ = evl;
    outPm_ = pm;
    emit(EV_OUT, lastCause_, 0, ACT_NONE, MODE_NONE, 0);  // I3: every output change is logged with its cause
  }
}

// One evaluation, BC-1 section 4.4:
//   1 sample and condition; 2 timers (refill, delivery, doser window); 3 accepted pulses; 4 level; 5 keys (S02 before S01); 6 outputs.
void EmulatorController::update(uint32_t nowMs, uint32_t nowUs, bool s01Pressed, bool s02Pressed, bool s04Wet) {
  nowMs_ = nowMs;
  lastCause_ = CAUSE_NONE;

  // ---- 1. sample and condition every input -------------------------------------------------
  if (!usValid_) { latestUs_ = nowUs; usValid_ = true; }
  else if ((int32_t)(nowUs - latestUs_) > 0) latestUs_ = nowUs;  // never poll earlier than an already-seen edge
  const int8_t e1 = k1_.sample(s01Pressed, nowMs, p_.keyDebounceMs);  // P02
  const int8_t e2 = k2_.sample(s02Pressed, nowMs, p_.keyDebounceMs);
  lp_.sample(s04Wet, nowMs, p_.lpFilterMs);                            // P20; the filtered state is read in step 4
  pf_.poll(latestUs_, p_.pulseMinIdleMs * 1000UL, p_.pulseMinPulseMs * 1000UL);
  bool press1 = (e1 > 0);
  bool press2 = (e2 > 0);
  uint16_t pulses = pf_.takeAccepted();
  if (press1) { k1PressedAt_ = nowMs; k1HoldLogged_ = false; }
  if (press2) { k2PressedAt_ = nowMs; k2HoldLogged_ = false; }

  // T42 / P31: a key held PRESSED for P31 logs KEY_HOLD once (log only; programming is not emulated).
  if (k1_.stable() && !k1HoldLogged_ && elapsedAtLeast(nowMs, k1PressedAt_, p_.keyHoldMs)) {
    k1HoldLogged_ = true;
    emit(EV_KEY_HOLD, CAUSE_NONE, 1, ACT_NONE, MODE_NONE, 0);
  }
  if (k2_.stable() && !k2HoldLogged_ && elapsedAtLeast(nowMs, k2PressedAt_, p_.keyHoldMs)) {
    k2HoldLogged_ = true;
    emit(EV_KEY_HOLD, CAUSE_NONE, 5, ACT_NONE, MODE_NONE, 0);
  }

  // ---- BOOT: T02 ignore everything until P01; T03/T04 at t = P01 ----------------------------
  if (region_ == REGION_BOOT) {
    if (!elapsedAtLeast(nowMs, tBoot_, p_.bootMs)) {
      computeOutputs(nowMs);  // all OFF; nothing else (events accepted during BOOT are dropped, T02/T39)
      return;
    }
    enterRun(nowMs);
  }

  // ---- HALT: T13 any input is ignored until reset ----------------------------------------
  if (region_ == REGION_HALT) {
    computeOutputs(nowMs);
    return;
  }

  // ---- 2. timers: refill limit (T12/T36), delivery limit (T28), doser window (T24/T25/T27) --
  if (lvl_ == LVL_REFILL && elapsedAtLeast(nowMs, tRefill_, p_.refillMaxMs)) {
    haltLevelError(nowMs);  // HALT pre-empts everything (BC-1 4.4)
    computeOutputs(nowMs);
    return;
  }
  if (delivering(g1_) && elapsedAtLeast(nowMs, tOn_, p_.deliveryMaxMs)) {
    // T28 / P12 / P13: cut off at the time limit and latch the error (controller decision, cause C2)
    endDelivery(nowMs, G1_ERRLATCH, EV_DLV_ERR, CAUSE_C2_DLV_ERR, g1_ == G1_CONT ? MODE_CONT : MODE_DOSE);
  }
  if (delivering(g1_) && !doserChecked_ && elapsedAtLeast(nowMs, tOn_, p_.doserWindowMs)) {
    // A pulse accepted in this same evaluation does not count for the check (BC-1 4.4 step 2 before step 3).
    doserChecked_ = true;
    tLastPulse_ = nowMs;
    if (n_ >= p_.doserMinPulses) {
      emit(EV_DOSER_OK, CAUSE_NONE, 0, ACT_NONE, g1_ == G1_CONT ? MODE_CONT : MODE_DOSE, 0);  // T24 (T33 for CONT)
      if (g1_ == G1_ONSET) g1_ = G1_DOSE;
    } else if (g1_ == G1_CONT) {
      emit(EV_DOSER_ERR, CAUSE_NONE, 0, ACT_NONE, MODE_CONT, 0);  // T33: log only, outputs unchanged
    } else if (p_.doserErrAction == emu_cfg::DOSER_ERR_STOP) {
      endDelivery(nowMs, G1_ERRLATCH, EV_DOSER_ERR, CAUSE_C3_DOSER_STOP, MODE_DOSE);  // T25 with P10 = STOP (C3)
    } else {
      emit(EV_DOSER_ERR, CAUSE_NONE, 0, ACT_NONE, MODE_DOSE, 0);  // T25 with P10 = CONTINUE
      g1_ = G1_NOFLOW;
    }
  }
  if (p_.flowStallMs != 0 && g1_ == G1_DOSE && elapsedAtLeast(nowMs, tLastPulse_, p_.flowStallMs)) {
    // T27 / P14 (disabled by default, pending U6): the outcome follows P10
    if (p_.doserErrAction == emu_cfg::DOSER_ERR_STOP) {
      endDelivery(nowMs, G1_ERRLATCH, EV_DOSER_ERR, CAUSE_C3_DOSER_STOP, MODE_DOSE);
    } else {
      emit(EV_DOSER_ERR, CAUSE_NONE, 0, ACT_NONE, MODE_DOSE, 0);
      g1_ = G1_NOFLOW;
    }
  }

  // ---- 3. accepted pulses (T23, T26, T29; T35 outside delivering states) ---------------------
  while (pulses > 0) {
    onPulse(nowMs);
    pulses--;
  }

  // ---- 4. accepted level changes (T10/T37 probe DRY -> refill; T11 probe WET -> refill off) -----
  if (!lp_.stable() && lvl_ == LVL_OK) {
    lvl_ = LVL_REFILL;
    tRefill_ = nowMs;
    emit(EV_REFILL_ON, CAUSE_NONE, 0, ACT_NONE, MODE_NONE, 0);
  } else if (lp_.stable() && lvl_ == LVL_REFILL) {
    lvl_ = LVL_OK;
    emit(EV_REFILL_OFF, CAUSE_NONE, 0, ACT_NONE, MODE_NONE, 0);
  }

  // ---- 5. keys: S02 before S01; both newly accepted -> only S02 (P18, T40) ---------------------
  if (press2) {
    onKey5(nowMs);
    if (press1) emit(EV_KEY, CAUSE_NONE, 1, ACT_IGNORE, MODE_NONE, 0);  // tie rule, key 1 dropped
  } else if (press1) {
    onKey1(nowMs);
  }

  // ---- 6. compute the outputs (I2: once per evaluation), write the ones that changed, log --------
  computeOutputs(nowMs);
}

NtcClass classifyNtc(uint16_t adcCounts, uint16_t hotMinCounts, uint16_t missingMaxCounts) {
  if (adcCounts > hotMinCounts) return NTC_HOT;
  if (adcCounts < missingMaxCounts) return NTC_MISSING;
  return NTC_COLD;
}

}  // namespace emu
