// test_replay.cpp -- development replay for the Aurelia emulator controller.
//
// Contract:  BC-2 r3 (docs/aurelia-emulator/08_group1_five_buttons.md) for keys 1-5 and hot water, on top of
//            BC-1 r1.1 (docs/aurelia-emulator/03_behavior_contract.md) section 5 worked examples X-A .. X-I,
//            tolerance section 4.5 "host tests allow +2 ms": each output edge must fall in [nominal, nominal + 2] ms.
// Controller: the same EmulatorController.cpp the sketch compiles (EMU_CONFIG_PORTABLE_ONLY, no Arduino.h).
// Data:      development inputs only, written from the BC-1 examples. No board capture is read (CAP-1123-B and
//            CAP-1123-C are held out for validation and are not used here).
// Status:    these tests check the emulator against BC-1 (software-tested). They say nothing about the real board.
#include "replay.h"
#include "../EdgeRing.h"

using namespace replay;
using namespace emu;

typedef std::vector<std::pair<int, int> > E;  // (nominal ms, level)

static Report R;

// ---------------------------------------------------------------------------------------------
// Common scenarios
// ---------------------------------------------------------------------------------------------
// X-A input: S01 pressed 0..250 ms, 18.52 Hz pulses starting at `first`.
static Sim xa(int first = 400, int count = 150, uint16_t dosePulses = 150) {
  Sim s;
  s.p.dosePulses[0] = dosePulses;
  s.press1(0, 250);
  s.pulses(first, 54, count);
  return s;
}

static int accUntil(int first, int period, int count, int tEnd) {  // pulses counted before tEnd (window check precedes pulses)
  return acceptedBy(first, period, count, tEnd - 1);
}

// ---------------------------------------------------------------------------------------------
// X-A nominal dose, ends by pulse count (C1, controller decision)
// ---------------------------------------------------------------------------------------------
static void test_XA(uint16_t dosePulses, const char* id, const char* title, bool extraPulses) {
  Test t(R, id, title);
  Sim s = xa(400, 150, dosePulses);
  if (extraPulses) s.pulses(8500, 54, 2);  // two extra pulses after the end (T35, test injection)
  s.endT = 9500;
  s.run();
  const int end = 400 + 54 * (dosePulses - 1) + 2;
  t.edges(s, EV1, "EV1", E{{20, 1}, {end, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {end, 0}});
  t.edges(s, EVL, "EVL", E{});
  t.log(s, L(EV_KEY, 20, -1, -1, 1, ACT_START));
  t.log(s, L(EV_DLV_ON, 20, -1, -1, -1, -1, MODE_DOSE));
  t.log(s, L(EV_DOSER_OK, 3020, accUntil(400, 54, 150, 3020)));
  t.log(s, L(EV_DOSE_DONE, end, dosePulses, CAUSE_C1_DOSE_DONE));
  t.check(s.ctrl.g1() == G1_IDLE, "end state is not G1_IDLE");
  t.finish(s);
}

static void test_XA_first_pulse(int first) {
  char id[24], title[80];
  snprintf(id, sizeof id, "X-A.fp%d", first);
  snprintf(title, sizeof title, "first pulse at %d ms (any of 50..2900)", first);
  Test t(R, id, title);
  static char keep[8][80]; static int k = 0; snprintf(keep[k % 8], 80, "%s", title);
  Sim s = xa(first);
  s.endT = first + 54 * 149 + 1000;
  s.run();
  const int end = first + 54 * 149 + 2;
  t.edges(s, EV1, "EV1", E{{20, 1}, {end, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {end, 0}});
  t.log(s, L(EV_DOSER_OK, 3020, accUntil(first, 54, 150, 3020)));
  t.log(s, L(EV_DOSE_DONE, end, 150, CAUSE_C1_DOSE_DONE));
  t.finish(s);
  k++;
}

// ---------------------------------------------------------------------------------------------
// X-B no pulses: DOSER_ERR at 3 s, continue, C2 at 120 s, then acknowledge
// ---------------------------------------------------------------------------------------------
static void test_XB() {
  Test t(R, "X-B", "no pulses: DOSER_ERR 3 s, continue, DLV_ERR 120 s, ACK by S02, restart");
  Sim s;
  s.press1(0, 250);
  s.press2(125000, 125250);   // dashboard Stop after the latch: consumed (T34)
  s.press1(130000, 130250);
  s.endT = 131000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}, {130020, 1}});
  t.edges(s, PM, "PM", E{{20, 1}, {120020, 0}, {130020, 1}});
  t.log(s, L(EV_DOSER_ERR, 3020, 0));
  t.log(s, L(EV_DLV_ERR, 120020, 0, CAUSE_C2_DLV_ERR));
  t.log(s, L(EV_KEY, 125020, -1, -1, 5, ACT_ACK));
  t.log(s, L(EV_DLV_ON, 130020, -1, -1, -1, -1, MODE_DOSE));
  t.finish(s);
}

static void test_XB_stop() {
  Test t(R, "X-B.P10", "alternative P10 = STOP: EV1 off at 3 s, cause C3");
  Sim s;
  s.p.doserErrAction = emu_cfg::DOSER_ERR_STOP;
  s.press1(0, 250);
  s.endT = 4000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {3020, 0}});
  t.log(s, L(EV_DOSER_ERR, 3020, 0, CAUSE_C3_DOSER_STOP));
  t.check(s.ctrl.g1() == G1_ERRLATCH, "state is not G1_ERRLATCH");
  t.finish(s);
}

static void test_XB_count() {
  Test t(R, "X-B.P11", "alternative P11 = COUNT: late pulses PT(5000) end the dose at 13048");
  Sim s;
  s.p.latePulses = emu_cfg::LATE_PULSES_COUNT;
  s.press1(0, 250);
  s.pulses(5000, 54, 150);
  s.endT = 14000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {13048, 0}});
  t.log(s, L(EV_DOSER_ERR, 3020, 0));
  t.log(s, L(EV_DOSE_DONE, 13048, 150, CAUSE_C1_DOSE_DONE));
  t.finish(s);
}

// ---------------------------------------------------------------------------------------------
// X-C Stop (S02) mid-dose, as the dashboard of November sent it; and the same with Stop EARLIER. BC-1 rule P15 = STOP.
// A recorded output timeline would end both runs at the same time. The controller must follow the Stop.
// ---------------------------------------------------------------------------------------------
static void test_XC(int stopAt, int count, const char* id, const char* title) {
  Test t(R, id, title);
  Sim s;
  s.p.key5InDose = emu_cfg::KEY_STOP;
  s.press1(0, 250);
  s.pulses(400, 54, count);
  s.press2(stopAt, stopAt + 250);
  s.force(stopAt + 5, 400000, false);  // dashboard sends Stop, then no_flow: pulses end 5 ms after the key closes (ENV-13)
  s.endT = stopAt + 1000;
  s.run();
  const int end = stopAt + 20;
  const int n = acceptedBy(400, 54, count, end, stopAt + 5);
  t.edges(s, EV1, "EV1", E{{20, 1}, {end, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {end, 0}});
  t.log(s, L(EV_KEY, end, -1, -1, 5, ACT_STOP));
  t.log(s, L(EV_STOP_B5, end, n, CAUSE_X1_STOP_B5));
  t.check(s.ctrl.g1() == G1_IDLE, "state is not G1_IDLE after Stop");
  char x[40]; snprintf(x, sizeof x, "(stop key at %d)", stopAt);
  t.finish(s, x);
}

static void test_XC_ignore() {
  Test t(R, "X-C.P15", "P15 = IGNORE: Stop does nothing, delivery runs to the 120 s limit");
  Sim s;
  s.p.key5InDose = emu_cfg::KEY_IGNORE;
  s.press1(0, 250);
  s.pulses(400, 54, 86);
  s.press2(5000, 5250);
  s.force(5005, 400000, false);
  s.endT = 121000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}});
  t.log(s, L(EV_KEY, 5020, -1, -1, 5, ACT_IGNORE));
  t.log(s, L(EV_DLV_ERR, 120020, 86, CAUSE_C2_DLV_ERR));
  t.finish(s);
}

static void test_XC_gated(int stopAt, const char* id) {
  // Closed-loop variant: the Mega model disarms the pulses when EV1/PM drop (ENV-04), so no forced idle is needed.
  char title[100]; snprintf(title, sizeof title, "P15 = STOP, closed loop: pulses gated on PM AND EV1, Stop at %d", stopAt);
  static char keep[4][100]; static int k = 0; snprintf(keep[k % 4], 100, "%s", title);
  Test t(R, id, keep[k % 4]); k++;
  Sim s;
  s.p.key5InDose = emu_cfg::KEY_STOP;
  s.press1(0, 250);
  s.pulses(400, 54, 150, true);
  s.press2(stopAt, stopAt + 250);
  s.endT = stopAt + 1000;
  s.run();
  const int end = stopAt + 20;
  t.edges(s, EV1, "EV1", E{{20, 1}, {end, 0}});
  t.log(s, L(EV_STOP_B5, end, acceptedBy(400, 54, 150, end), CAUSE_X1_STOP_B5));
  t.finish(s);
}

// ---------------------------------------------------------------------------------------------
// X-D changed pulse sequences: the end follows the pulse count, not elapsed time
// ---------------------------------------------------------------------------------------------
static void test_XD1() {
  Test t(R, "X-D1", "pulses stop mid-dose (ENV-A, no keepalive): 56 pulses then nothing -> C2 at 120 s");
  Sim s = xa(400, 56);
  s.endT = 121000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}});
  t.log(s, L(EV_DOSER_OK, 3020, 49));
  t.log(s, L(EV_DLV_ERR, 120020, 56, CAUSE_C2_DLV_ERR));
  t.finish(s);
}

static void test_XD2() {
  Test t(R, "X-D2", "5 s gap in the flow: same count ends 5000 ms later than X-A (volumetric)");
  Sim s;
  s.press1(0, 250);
  s.pulses(400, 54, 60);
  s.pulses(8640, 54, 90);
  s.endT = 14000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {13448, 0}});
  t.log(s, L(EV_DOSER_OK, 3020, 49));
  t.log(s, L(EV_DOSE_DONE, 13448, 150, CAUSE_C1_DOSE_DONE));
  t.check(13448 - 8448 == 5000, "arithmetic");
  t.finish(s, "(X-A end 8448 + 5000)");
}

static void test_XD3() {
  Test t(R, "X-D3", "half rate 9.26 Hz: same count, later end (16494, ratio 1.95)");
  Sim s;
  s.press1(0, 250);
  s.pulses(400, 108, 150);
  s.endT = 17500;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {16494, 0}});
  t.log(s, L(EV_DOSER_OK, 3020, 25));
  t.log(s, L(EV_DOSE_DONE, 16494, 150, CAUSE_C1_DOSE_DONE));
  const double ratio = (16494.0 - 20) / (8448.0 - 20);
  t.check(ratio > 1.94 && ratio < 1.96, "ratio %.3f", ratio);
  t.finish(s);
}

static void test_XD4() {
  Test t(R, "X-D4", "glitches < 2 ms (1 ms PULSE in IDLE, 1 ms IDLE in PULSE) are not counted");
  Sim s = xa();
  s.force(1030, 1031, true);   // PULSE glitch inside the IDLE phase after pulse 12 (1021..1048)
  s.force(1060, 1061, false);  // IDLE glitch inside pulse 13's PULSE phase (1048..1075)
  s.endT = 9500;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {8448, 0}});
  t.log(s, L(EV_DOSER_OK, 3020, 49));
  t.log(s, L(EV_DOSE_DONE, 8448, 150, CAUSE_C1_DOSE_DONE));
  t.check(s.ctrl.s03Glitches() == 2, "glitch counter %u, expected 2", (unsigned)s.ctrl.s03Glitches());
  t.finish(s);
}

static void test_XD5(uint16_t dose, int expectEnd, const char* id) {
  char title[100]; snprintf(title, sizeof title, "truncated input PT(400,54,1..56), P07 = %u", (unsigned)dose);
  static char keep[4][100]; static int k = 0; snprintf(keep[k % 4], 100, "%s", title);
  Test t(R, id, keep[k % 4]); k++;
  Sim s = xa(400, 56, dose);
  s.endT = 121000;
  s.run();
  if (expectEnd > 0) {
    t.edges(s, EV1, "EV1", E{{20, 1}, {expectEnd, 0}});
    t.log(s, L(EV_DOSE_DONE, expectEnd, dose, CAUSE_C1_DOSE_DONE));
  } else {
    t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}});
    t.log(s, L(EV_DLV_ERR, 120020, 56, CAUSE_C2_DLV_ERR));
  }
  t.finish(s);
}

static void test_XD6(uint16_t minPulses, bool expectOk, const char* id) {
  char title[100]; snprintf(title, sizeof title, "single pulse, P09 = %u", (unsigned)minPulses);
  static char keep[4][100]; static int k = 0; snprintf(keep[k % 4], 100, "%s", title);
  Test t(R, id, keep[k % 4]); k++;
  Sim s = xa(400, 1);
  s.p.doserMinPulses = minPulses;
  s.endT = 121000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}});
  if (expectOk) t.log(s, L(EV_DOSER_OK, 3020, 1)); else t.log(s, L(EV_DOSER_ERR, 3020, 1));
  t.log(s, L(EV_DLV_ERR, 120020, 1, CAUSE_C2_DLV_ERR));
  t.finish(s);
}

// ---------------------------------------------------------------------------------------------
// X-E level probe dry / refill
// ---------------------------------------------------------------------------------------------
static void test_XE1(bool suspend) {
  Test t(R, suspend ? "X-E1.SUS" : "X-E1", suspend ? "press during refill, P23 = SUSPEND" : "press during refill (P23 = ALLOW), shared pump");
  Sim s;
  s.p.refillInDelivery = suspend ? emu_cfg::REFILL_IN_DELIVERY_SUSPEND : emu_cfg::REFILL_IN_DELIVERY_ALLOW;
  s.dryIv(0, 12000);
  s.press1(2000, 2250);
  s.pulses(2400, 54, 150);
  s.endT = 13000;
  s.run();
  t.edges(s, EV1, "EV1", E{{2020, 1}, {10448, 0}});
  if (suspend) t.edges(s, EVL, "EVL", E{{200, 1}, {2020, 0}, {10448, 1}, {12200, 0}});
  else t.edges(s, EVL, "EVL", E{{200, 1}, {12200, 0}});
  t.edges(s, PM, "PM", E{{200, 1}, {12200, 0}});  // PM stays ON after EV1 off: shared pump (T38, I1)
  t.log(s, L(EV_REFILL_ON, 200));
  t.log(s, L(EV_DOSER_OK, 5020, 49));
  t.log(s, L(EV_DOSE_DONE, 10448, 150, CAUSE_C1_DOSE_DONE));
  t.log(s, L(EV_REFILL_OFF, 12200));
  t.finish(s);
}

static void test_XE2() {
  Test t(R, "X-E2", "probe dries during a dose: EVL on at +200, PM stays on after EV1 off");
  Sim s = xa();
  s.dryIv(4000, 9000);
  s.endT = 10000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {8448, 0}});
  t.edges(s, EVL, "EVL", E{{4200, 1}, {9200, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {9200, 0}});
  t.finish(s);
}

static void test_XE3(bool wrapUs) {
  Test t(R, wrapUs ? "X-E3.wrap" : "X-E3", wrapUs ? "level error during a delivery, micros() counter wraps mid-run" : "level error during a delivery: HALT, all outputs off at 90200 (C4)");
  Sim s;
  if (wrapUs) { s.wrapUsAt(86000); s.wrapMsAt(90000); }
  s.dryIv(0, 96000 + 5000);
  s.press1(85000, 85250);
  s.pulses(85400, 54, 150);
  s.press1(95000, 95250);
  s.endT = 97000;
  s.run();
  t.edges(s, EV1, "EV1", E{{85020, 1}, {90200, 0}});
  t.edges(s, EVL, "EVL", E{{200, 1}, {90200, 0}});
  t.edges(s, PM, "PM", E{{200, 1}, {90200, 0}});
  t.log(s, L(EV_DOSER_OK, 88020, 49));
  t.log(s, L(EV_LEVEL_ERR, 90200, acceptedBy(85400, 54, 150, 90200), CAUSE_C4_LEVEL_ERR));
  t.check(s.ctrl.region() == REGION_HALT, "region is not HALT");
  t.finish(s);
}

// ---------------------------------------------------------------------------------------------
// X-F start-up (t = 0 is begin())
// ---------------------------------------------------------------------------------------------
static void test_XF1() {
  Test t(R, "X-F1", "start-up, probe dry throughout: EVL+PM at 2000, LEVEL_ERR at 92000");
  Sim s;
  s.pre = 0; s.dryAlways = true; s.endT = 93000;
  s.run();
  t.edges(s, EVL, "EVL", E{{2000, 1}, {92000, 0}});
  t.edges(s, PM, "PM", E{{2000, 1}, {92000, 0}});
  t.edges(s, EV1, "EV1", E{});
  t.log(s, L(EV_BOOT, 0, -1, CAUSE_X3_RESET));
  t.log(s, L(EV_RUN, 2000, -1, -1, -1, -1, -1));
  t.log(s, L(EV_LEVEL_ERR, 92000, 0, CAUSE_C4_LEVEL_ERR));
  t.finishPlain("PM/EVL on at 2000, off at 92000 (HALT)");
}

static void test_XF2() {
  Test t(R, "X-F2", "start-up, probe wet throughout: all outputs OFF through 122000");
  Sim s;
  s.pre = 0; s.endT = 122000;
  s.run();
  t.edges(s, PM, "PM", E{});
  t.edges(s, EV1, "EV1", E{});
  t.edges(s, EVL, "EVL", E{});
  t.log(s, L(EV_RUN, 2000, -1, -1, -1, -1, -1));
  t.noLog(s, EV_LEVEL_ERR);
  t.finishPlain("no output ever on");
}

static void test_XF3() {
  Test t(R, "X-F3", "keys during boot: first two ignored (T02, T39), third accepted at 2520");
  Sim s;
  s.pre = 0;
  s.press1(1000, 1250);
  s.press1(1900, 2150);
  s.press1(2500, 2750);
  s.endT = 3500;
  s.run();
  t.edges(s, EV1, "EV1", E{{2520, 1}});
  t.edges(s, PM, "PM", E{{2520, 1}});
  t.check(s.countLog(EV_DLV_ON) == 1, "DLV_ON count %d", s.countLog(EV_DLV_ON));
  t.finish(s);
}

static void test_XF3b() {
  Test t(R, "X-F3b", "S02 held across boot produces no event (I4); a later press after release does");
  Sim s;
  s.pre = 0;
  s.press2(0, 3000);       // held from power-on past P01
  s.press2(3500, 3750);
  s.endT = 4500;
  s.run();
  t.edges(s, EV1, "EV1", E{{3520, 1}});
  t.log(s, L(EV_KEY, 3520, -1, -1, 5, ACT_START_CONT));
  t.check(s.countLog(EV_KEY) == 1, "KEY events %d, expected 1", s.countLog(EV_KEY));
  t.finish(s);
}

static void test_XF4() {
  Test t(R, "X-F4", "Mega reset while in RUN: probe reads DRY, refill, WET at 12000 -> EVL off 12200");
  Sim s;
  s.dryIv(0, 12000);
  s.endT = 13000;
  s.run();
  t.edges(s, EVL, "EVL", E{{200, 1}, {12200, 0}});
  t.edges(s, PM, "PM", E{{200, 1}, {12200, 0}});
  t.finishPlain("EVL+PM on 200..12200");
  Test u(R, "X-F4.err", "probe stays DRY (dashboard still believes full): LEVEL_ERR at 90200");
  Sim s2;
  s2.dryIv(0, 100000);
  s2.endT = 91000;
  s2.run();
  u.edges(s2, EVL, "EVL", E{{200, 1}, {90200, 0}});
  u.log(s2, L(EV_LEVEL_ERR, 90200, 0, CAUSE_C4_LEVEL_ERR));
  u.finishPlain("HALT at 90200");
}

static void test_reset_mid_dose() {
  Test t(R, "X-F5", "emulator reset (T41) mid-dose: outputs off at once, BOOT, key held afterwards ignored");
  Sim s = xa();
  s.resets.push_back(5000);
  s.endT = 5100;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {5000, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {5000, 0}});
  t.check(s.ctrl.region() == REGION_BOOT, "region after reset is not BOOT");
  t.check(s.countLog(EV_BOOT) == 2, "boot banners %d", s.countLog(EV_BOOT));
  t.finish(s);
}

// ---------------------------------------------------------------------------------------------
// X-G simultaneous inputs, X-H, X-I
// ---------------------------------------------------------------------------------------------
static void test_XG1(bool ignoreP16) {
  Test t(R, ignoreP16 ? "X-G1.P16" : "X-G1", ignoreP16 ? "S01+S02 together, P16 = IGNORE: no change" : "S01+S02 together: only S02 processed -> continuous delivery");
  Sim s;
  if (ignoreP16) s.p.key5InIdle = emu_cfg::KEY5_IDLE_IGNORE;
  s.press1(0, 250); s.press2(0, 250);
  s.endT = 1000;
  s.run();
  if (ignoreP16) { t.edges(s, EV1, "EV1", E{}); t.edges(s, PM, "PM", E{}); }
  else {
    t.edges(s, EV1, "EV1", E{{20, 1}});
    t.edges(s, PM, "PM", E{{20, 1}});
    t.log(s, L(EV_KEY, 20, -1, -1, 5, ACT_START_CONT));
    t.log(s, L(EV_DLV_ON, 20, -1, -1, -1, -1, MODE_CONT));
    t.check(s.ctrl.g1() == G1_CONT, "state is not G1_CONT");
  }
  t.finish(s);
}

static void test_XG2() {
  Test t(R, "X-G2", "P15 = STOP, S01 closes at 0, S02 at 3: time-ordered, 3 ms EV1 pulse (STOP_B5 n=0)");
  Sim s;
  s.p.key5InDose = emu_cfg::KEY_STOP;
  s.press1(0, 250); s.press2(3, 253);
  s.endT = 1000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {23, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {23, 0}});
  t.log(s, L(EV_STOP_B5, 23, 0, CAUSE_X1_STOP_B5));
  t.finish(s);
}

static void test_XG3(bool ignoreP16) {
  Test t(R, ignoreP16 ? "X-G3.P16" : "X-G3", ignoreP16 ? "Stop together with pulse 150, P16 = IGNORE: outputs off at 8448" : "H3: Stop accepted with pulse 150 -> DOSE_DONE then continuous; EV1 never drops");
  Sim s = xa();
  if (ignoreP16) s.p.key5InIdle = emu_cfg::KEY5_IDLE_IGNORE;
  s.press2(8428, 8678);   // accepted at 8448, same evaluation as pulse 150
  s.endT = ignoreP16 ? 9000 : 129500;
  s.run();
  t.log(s, L(EV_DOSE_DONE, 8448, 150, CAUSE_C1_DOSE_DONE));
  if (ignoreP16) {
    t.edges(s, EV1, "EV1", E{{20, 1}, {8448, 0}});
  } else {
    t.log(s, L(EV_KEY, 8448, -1, -1, 5, ACT_START_CONT));
    t.log(s, L(EV_DLV_ON, 8448, -1, -1, -1, -1, MODE_CONT));
    // BC-1 X-G3 text says the continuous delivery ends at 128 468; with t_on = 8448 and P12 = 120000 it is 128 448 (see 07 doc).
    t.edges(s, EV1, "EV1", E{{20, 1}, {128448, 0}});
    t.log(s, L(EV_DLV_ERR, 128448, 0, CAUSE_C2_DLV_ERR, -1, -1, MODE_CONT));
  }
  t.finish(s);
}

static void test_XG4() {
  Test t(R, "X-G4", "S01 accepted with pulse 150: DOSE_DONE then a new dose; EV1 stays on");
  Sim s = xa();
  s.press1(8428, 8678);
  s.endT = 129000;
  s.run();
  t.log(s, L(EV_DOSE_DONE, 8448, 150, CAUSE_C1_DOSE_DONE));
  t.log(s, L(EV_DLV_ON, 8448, -1, -1, -1, -1, MODE_DOSE));
  t.log(s, L(EV_DOSER_ERR, 11448, 0));
  t.edges(s, EV1, "EV1", E{{20, 1}, {128448, 0}});
  t.log(s, L(EV_DLV_ERR, 128448, 0, CAUSE_C2_DLV_ERR));
  t.finish(s);
}

static void test_XG5() {
  Test t(R, "X-G5", "probe WET accepted together with pulse 150: EV1, EVL and PM drop in one write");
  Sim s;
  s.dryIv(0, 10248);
  s.press1(2000, 2250);
  s.pulses(2400, 54, 150);
  s.endT = 11000;
  s.run();
  t.edges(s, EV1, "EV1", E{{2020, 1}, {10448, 0}});
  t.edges(s, EVL, "EVL", E{{200, 1}, {10448, 0}});
  t.edges(s, PM, "PM", E{{200, 1}, {10448, 0}});
  t.finish(s);
}

static void test_XH(bool stop) {
  Test t(R, stop ? "X-H.P17" : "X-H.IGN", stop ? "second S01 press at 5000 (P17 = STOP): STOP_B1, EV1 off at 5020" : "second S01 press ignored (P17 = IGNORE): ends by count at 8448");
  Sim s = xa();
  s.p.doseKeyInDelivery = stop ? emu_cfg::KEY_STOP : emu_cfg::KEY_IGNORE;
  s.press1(5000, 5250);
  s.endT = 9500;
  s.run();
  if (stop) {
    t.edges(s, EV1, "EV1", E{{20, 1}, {5020, 0}});
    t.log(s, L(EV_STOP_DOSE_KEY, 5020, acceptedBy(400, 54, 150, 5020), CAUSE_X2_STOP_DOSE_KEY));
  } else {
    t.edges(s, EV1, "EV1", E{{20, 1}, {8448, 0}});
    t.log(s, L(EV_DOSE_DONE, 8448, 150, CAUSE_C1_DOSE_DONE));
  }
  t.finish(s);
}

static void test_XI1(int variant) {
  // 0: Stop while idle, second Stop at 10000. 1: no second Stop, then a Stop after the latch. 2: P16 = IGNORE.
  const char* ids[] = {"X-I1", "X-I1.cap", "X-I1.IGN"};
  const char* titles[] = {"H1: dashboard Stop at an idle group starts a continuous delivery; second Stop ends it",
                          "H1: no second Stop: DLV_ERR at 120020 (user report for continuous), P33 off: later Stop only clears it (ACK)",
                          "H1 with P16 = IGNORE: no output change at any time"};
  Test t(R, ids[variant], titles[variant]);
  Sim s;
  s.press2(0, 250);
  s.pulses(400, 54, 3000);   // dashboard opens an External session and arms pulses (ENV-17)
  if (variant == 0) s.press2(10000, 10250);
  if (variant == 1) { s.press2(125000, 125250); s.p.key5RestartsAfterCutoff = false; }
  if (variant == 2) s.p.key5InIdle = emu_cfg::KEY5_IDLE_IGNORE;
  s.endT = variant == 0 ? 11000 : 126000;
  s.run();
  if (variant == 0) {
    t.edges(s, EV1, "EV1", E{{20, 1}, {10020, 0}});
    t.edges(s, PM, "PM", E{{20, 1}, {10020, 0}});
    t.log(s, L(EV_KEY, 20, -1, -1, 5, ACT_START_CONT));
    t.log(s, L(EV_DLV_ON, 20, -1, -1, -1, -1, MODE_CONT));
    t.log(s, L(EV_DOSER_OK, 3020, 49, -1, -1, -1, MODE_CONT));
    t.log(s, L(EV_STOP_B5, 10020, 179, CAUSE_X1_STOP_B5, -1, -1, MODE_CONT));
  } else if (variant == 1) {
    t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}});
    t.log(s, L(EV_DLV_ERR, 120020, -1, CAUSE_C2_DLV_ERR, -1, -1, MODE_CONT));
    t.log(s, L(EV_KEY, 125020, -1, -1, 5, ACT_ACK));
  } else {
    t.edges(s, EV1, "EV1", E{});
    t.edges(s, PM, "PM", E{});
  }
  t.finish(s);
}

static void test_XI2(int delta) {
  char id[24], title[100];
  snprintf(id, sizeof id, "X-I2.d%d", delta);
  snprintf(title, sizeof title, "H2: Stop %d ms after a board-initiated end starts a continuous delivery (DOSER_ERR, 120 s cut)", delta);
  static char ks[8][100]; static char ki[8][24]; static int k = 0;
  snprintf(ks[k % 8], 100, "%s", title); snprintf(ki[k % 8], 24, "%s", id);
  Test t(R, ki[k % 8], ks[k % 8]); k++;
  Sim s = xa();
  s.press2(8448 + delta, 8448 + delta + 250);
  s.endT = 8448 + delta + 125000;
  s.run();
  const int on = 8468 + delta;
  t.edges(s, EV1, "EV1", E{{20, 1}, {8448, 0}, {on, 1}, {on + 120000, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {8448, 0}, {on, 1}, {on + 120000, 0}});
  t.log(s, L(EV_DOSE_DONE, 8448, 150, CAUSE_C1_DOSE_DONE));
  t.log(s, L(EV_KEY, on, -1, -1, 5, ACT_START_CONT));
  t.log(s, L(EV_DOSER_ERR, on + 3000, 0, -1, -1, -1, MODE_CONT));
  t.log(s, L(EV_DLV_ERR, on + 120000, 0, CAUSE_C2_DLV_ERR));
  t.finish(s);
}

static void test_XI2_ignore() {
  Test t(R, "X-I2.IGN", "H2 with P16 = IGNORE: outputs stay off from 8448");
  Sim s = xa();
  s.p.key5InIdle = emu_cfg::KEY5_IDLE_IGNORE;
  s.press2(8700, 8950);
  s.endT = 12000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {8448, 0}});
  t.finish(s);
}

// ---------------------------------------------------------------------------------------------
// Wrap safety: clock counters reach 0 inside the run
// ---------------------------------------------------------------------------------------------
static void test_wrap_XA() {
  Test t(R, "WRAP-XA", "X-A with the ms counter wrapping at s=5000 and micros() at s=1020 (mid pulse train)");
  Sim s = xa();
  s.wrapMsAt(5000);
  s.wrapUsAt(1020);
  s.endT = 9500;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {8448, 0}});
  t.log(s, L(EV_DOSER_OK, 3020, 49));
  t.log(s, L(EV_DOSE_DONE, 8448, 150, CAUSE_C1_DOSE_DONE));
  t.finish(s);
}

static void test_wrap_XB() {
  Test t(R, "WRAP-XB", "X-B (120 s limit) with the ms counter wrapping at s=60000, micros() wrapping at s=10");
  Sim s;
  s.wrapMsAt(60000);
  s.wrapUsAt(10);
  s.press1(0, 250);
  s.endT = 121000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}});
  t.log(s, L(EV_DOSER_ERR, 3020, 0));
  t.log(s, L(EV_DLV_ERR, 120020, 0, CAUSE_C2_DLV_ERR));
  t.finish(s);
}

static void test_wrap_D4() {
  Test t(R, "WRAP-D4", "glitch test with both counters wrapping at s=1030 (inside the glitch)");
  Sim s = xa();
  s.force(1030, 1031, true);
  s.force(1060, 1061, false);
  s.wrapMsAt(1030);
  s.wrapUsAt(1030);
  s.endT = 9500;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {8448, 0}});
  t.log(s, L(EV_DOSE_DONE, 8448, 150, CAUSE_C1_DOSE_DONE));
  t.check(s.ctrl.s03Glitches() == 2, "glitch counter %u", (unsigned)s.ctrl.s03Glitches());
  t.finish(s);
}

static void test_wrap_boot() {
  Test t(R, "WRAP-F1", "start-up inhibit and 90 s refill limit with the ms counter starting 1500 ms before the wrap");
  Sim s;
  s.pre = 0; s.dryAlways = true; s.endT = 93000;
  s.wrapMsAt(1500);
  s.run();
  t.edges(s, EVL, "EVL", E{{2000, 1}, {92000, 0}});
  t.log(s, L(EV_LEVEL_ERR, 92000, 0, CAUSE_C4_LEVEL_ERR));
  t.finishPlain("EVL on 2000..92000");
}

// ---------------------------------------------------------------------------------------------
// Input conditioning
// ---------------------------------------------------------------------------------------------
static void test_debounce() {
  Test t(R, "COND-K", "key debounce: 19 ms closure ignored; bounce restarts the 20 ms timer");
  Sim s;
  s.press1(0, 19);          // shorter than P02: ignored
  s.press1(100, 110);       // bounce: closed 10 ms, open 2 ms, closed from 112
  s.press1(112, 400);
  s.endT = 600;
  s.run();
  t.edges(s, EV1, "EV1", E{{132, 1}});   // accepted 20 ms after 112
  t.finish(s);
}

static void test_lp_filter() {
  Test t(R, "COND-LP", "level probe: 150 ms DRY ignored; 200 ms DRY starts refill");
  Sim s;
  s.dryIv(0, 150);
  s.dryIv(1000, 1300);
  s.endT = 2000;
  s.run();
  t.edges(s, EVL, "EVL", E{{1200, 1}, {1500, 0}});
  t.log(s, L(EV_REFILL_ON, 1200));
  t.finishPlain("refill 1200..1500 only");
}

static void test_window_order() {
  Test t(R, "COND-WIN", "a pulse accepted in the same evaluation as the doser window closes does not count (4.4 step 2 before 3)");
  Sim a = xa(3017, 1);   // accepted at 3019: counts
  a.endT = 3100; a.run();
  t.log(a, L(EV_DOSER_OK, 3020, 1));
  Sim b = xa(3018, 1);   // accepted at 3020: same evaluation as the window, does not count
  b.endT = 3100; b.run();
  t.log(b, L(EV_DOSER_ERR, 3020, 0));
  t.check(b.ctrl.pulseCount() == 1, "late pulse still counted afterwards (n=%u)", (unsigned)b.ctrl.pulseCount());
  t.finishPlain("pulse at 3019 -> DOSER_OK n=1; pulse at 3020 -> DOSER_ERR n=0");
}

static void test_key_hold() {
  Test t(R, "T42", "S01 held 6.5 s: one KEY_HOLD at press + 5000 ms (log only)");
  Sim s;
  s.press1(0, 6500);
  s.endT = 7000;
  s.run();
  t.log(s, L(EV_KEY_HOLD, 5020, -1, -1, 1));
  t.check(s.countLog(EV_KEY_HOLD) == 1, "KEY_HOLD count %d", s.countLog(EV_KEY_HOLD));
  t.edges(s, EV1, "EV1", E{{20, 1}});
  t.finish(s);
}

static void test_filter_units() {
  Test t(R, "UNIT-S03", "PulseFilter at microsecond resolution (2000 us boundaries, uint32 wrap)");
  const uint32_t MI = 2000, MP = 2000;
  const uint32_t bases[] = {1000000u, 0xFFFFFF00u};
  for (int b = 0; b < 2; b++) {
    const uint32_t B = bases[b];
    { PulseFilter f; f.reset(); f.edge(B, true, MI, MP); f.edge(B + 1999, false, MI, MP);
      t.check(f.takeAccepted() == 0, "PULSE 1999 us was accepted (base %u)", (unsigned)b); }
    { PulseFilter f; f.reset(); f.edge(B, true, MI, MP); f.edge(B + 2000, false, MI, MP);
      t.check(f.takeAccepted() == 1, "PULSE 2000 us was rejected (base %u)", (unsigned)b); }
    { PulseFilter f; f.reset(); f.edge(B, true, MI, MP); f.edge(B + 3000, false, MI, MP); f.takeAccepted();
      f.edge(B + 3000 + 1999, true, MI, MP); f.poll(B + 3000 + 1999 + 5000, MI, MP);
      t.check(f.takeAccepted() == 0, "pulse after 1999 us IDLE was accepted (base %u)", (unsigned)b); }
    { PulseFilter f; f.reset(); f.edge(B, true, MI, MP); f.edge(B + 3000, false, MI, MP); f.takeAccepted();
      f.edge(B + 3000 + 2000, true, MI, MP); f.poll(B + 3000 + 2000 + 2000, MI, MP);
      t.check(f.takeAccepted() == 1, "pulse after 2000 us IDLE was rejected (base %u)", (unsigned)b); }
    { PulseFilter f; f.reset(); f.edge(B, true, MI, MP);
      f.poll(B + 1999, MI, MP); t.check(f.takeAccepted() == 0, "poll accepted at 1999 us");
      f.poll(B + 2000, MI, MP); t.check(f.takeAccepted() == 1, "poll did not accept at 2000 us");
      f.poll(B + 2500, MI, MP); f.edge(B + 3000, false, MI, MP);
      t.check(f.takeAccepted() == 0, "pulse counted twice"); }
    { // a future-stamped edge is never accepted early by an older poll time
      PulseFilter f; f.reset(); f.edge(B + 100, true, MI, MP); f.poll(B + 50, MI, MP);
      t.check(f.takeAccepted() == 0, "poll before the edge accepted a pulse"); }
  }
  t.finishPlain("2000 us boundaries ok on both bases");
}

static void test_ring_and_ntc() {
  Test t(R, "UNIT-RING", "EdgeRing order/overflow and S05 classification");
  emu::EdgeRing<8> r;
  emu::Edge e;
  for (uint8_t i = 0; i < 7; i++) r.push(1000u * i, i & 1);
  r.push(9999u, 1);   // full: dropped
  t.check(r.overflowCount() == 1, "overflow count %u", (unsigned)r.overflowCount());
  t.check(r.size() == 7, "size %u", (unsigned)r.size());
  bool ok = true;
  for (uint8_t i = 0; i < 7; i++) { ok = ok && r.pop(e) && e.tUs == 1000u * i && e.pulse == (i & 1); }
  t.check(ok, "FIFO order broken");
  t.check(!r.pop(e), "pop on empty");
  for (int round = 0; round < 40; round++) {   // wrap the indices several times
    r.push(5u + round, 1); r.push(6u + round, 0);
    ok = ok && r.pop(e) && e.tUs == (uint32_t)(5 + round) && r.pop(e) && e.tUs == (uint32_t)(6 + round);
  }
  t.check(ok, "index wrap broken");
  t.check(classifyNtc(861, 512, 51) == NTC_HOT, "5k -> HOT");
  t.check(classifyNtc(156, 512, 51) == NTC_COLD, "150k -> COLD");
  t.check(classifyNtc(20, 512, 51) == NTC_MISSING, "open -> MISSING");
  t.check(classifyNtc(512, 512, 51) == NTC_COLD, "512 is not > 0.50 VCC");
  t.check(classifyNtc(513, 512, 51) == NTC_HOT, "513 -> HOT");
  t.check(classifyNtc(51, 512, 51) == NTC_COLD, "51 is not < 51");
  t.finishPlain("ring FIFO/overflow/wrap; NTC thresholds");
}

// ---------------------------------------------------------------------------------------------
// Invariant I1 over a long mixed run (PM = EV1 OR EVL at every tick)
// ---------------------------------------------------------------------------------------------
static void test_invariant() {
  Test t(R, "INV-I1", "PM = EV1 OR EVL OR EVHW at every tick across a mixed run");
  Sim s;
  s.dryIv(500, 20000);
  s.press1(2000, 2250);
  s.pulses(2400, 54, 150);
  s.press2(12000, 12250);
  s.press2(15000, 15250);
  s.press1(30000, 30250);
  s.p.hotWaterMs = 9000;
  s.pressHw(1000, 1250); s.pressHw(16000, 16250); s.pressHw(28000, 28250);   // over a dose, past the refill, into the next dose
  s.endT = 40000;
  // run manually so every tick can be inspected
  bool bad = false;
  Sim& r = s;
  r.run();
  // re-derive per-tick states from the edge lists
  bool pm = false, e1 = false, el = false, hw = false; size_t i = 0;
  std::vector<OutEdge> all = r.edges;
  for (int tick = -r.pre; tick <= r.endT; tick++) {
    while (i < all.size() && all[i].t == tick) {
      if (all[i].sig == PM) pm = all[i].level; else if (all[i].sig == EV1) e1 = all[i].level;
      else if (all[i].sig == EVL) el = all[i].level; else hw = all[i].level;
      i++;
    }
    if (pm != (e1 || el || hw)) { bad = true; t.check(false, "I1 violated at %d (pm=%d ev1=%d evl=%d evhw=%d)", tick, pm, e1, el, hw); break; }
  }
  t.check(!bad, "I1");
  for (size_t j = 0; j < r.logs.size(); j++) {   // the OUT log line must show the same relation as the outputs
    const EmuLogRecord& o = r.logs[j].r;
    if (o.event == EV_OUT) t.check(o.pm == (o.ev1 || o.evl || o.evhw), "OUT line at %d: pm=%d ev1=%d evl=%d evhw=%d", r.logs[j].t, o.pm, o.ev1, o.evl, o.evhw);
  }
  t.check(r.sigEdges(EVHW).size() == 6, "%u EVHW edges, expected 6", (unsigned)r.sigEdges(EVHW).size());
  t.finishPlain("no tick with a lone pump");
}

// =============================================================================================
// BC-2 r1: Group 1 keys 1-5 (docs/aurelia-emulator/08_group1_five_buttons.md)
// =============================================================================================
// P07 since fw9: 42 / 67 / 87 / 107 cc at 1.85 pulses per cc, worked out by hand. Up to fw8: 30 / 50 / 70 / 90 cc = 56, 93, 130, 167.
static const int DOSE_N[4] = {78, 124, 161, 198};

static void useDefaultDoses(Sim& s) { s.p = EmuParams::defaults(); }

// Storage for test names built at run time (Test keeps the pointers).
static const char* keep(const char* fmt, int a, int b = 0) {
  static char buf[64][110]; static int i = 0;
  char* p = buf[i++ % 64]; snprintf(p, 110, fmt, a, b); return p;
}

// Keys 1-4 each stop by themselves at their own dose.
static void test_K_dose(int key) {
  const int n = DOSE_N[key - 1];
  Test t(R, keep("K%d", key), keep("button %d: programmed dose stops by itself at %d pulses", key, n));
  Sim s; useDefaultDoses(s);
  s.press(key, 0, 250);
  s.pulses(400, 54, 400);
  s.endT = 12000;
  s.run();
  const int end = 400 + 54 * (n - 1) + 2;
  t.edges(s, EV1, "EV1", E{{20, 1}, {end, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {end, 0}});
  t.log(s, L(EV_KEY, 20, -1, -1, key, ACT_START));
  t.log(s, L(EV_DLV_ON, 20, 0, -1, key, -1, MODE_DOSE));
  t.log(s, L(EV_DOSE_DONE, end, n, CAUSE_C1_DOSE_DONE, key));
  t.finish(s);
}

// CHANGED INPUT: the same key at half the flow rate must take the same number of pulses, not the same time.
static void test_K_half_rate(int key) {
  const int n = DOSE_N[key - 1];
  Test t(R, keep("K%d.half", key), keep("button %d at half flow: still %d pulses, about twice as long", key, n));
  Sim s; useDefaultDoses(s);
  s.press(key, 0, 250);
  s.pulses(400, 108, 400);
  s.endT = 24000;
  s.run();
  const int end = 400 + 108 * (n - 1) + 2;
  t.edges(s, EV1, "EV1", E{{20, 1}, {end, 0}});
  t.log(s, L(EV_DOSE_DONE, end, n, CAUSE_C1_DOSE_DONE, key));
  t.finish(s);
}

// Reprogramming: 30 cc must run for about 3 s of flow (the user's example).
static void test_K_30cc() {
  Test t(R, "K2.30cc", "button 2 programmed to 30 cc: 56 pulses = 2.97 s of flow (user example: 3 s)");
  Sim s; useDefaultDoses(s);
  s.p.dosePulses[1] = emu_cfg::dosePulsesFromCc(30);
  s.press(2, 0, 250);
  s.pulses(400, 54, 400);
  s.endT = 5000;
  s.run();
  t.check(s.p.dosePulses[1] == 56, "30 cc -> %u pulses", (unsigned)s.p.dosePulses[1]);
  t.edges(s, EV1, "EV1", E{{20, 1}, {400 + 55 * 54 + 2, 0}});
  t.check(emu_cfg::dosePulsesFromCc(0) == 1, "0 cc must not give a zero-pulse dose");
  t.finish(s);
}

// Key 5: on at the first press, off at the second, whenever that comes.
static void test_K5(int second) {
  Test t(R, keep("K5.%d", second), keep("button 5: water on, stays on, off at the second press (%d ms)", second));
  Sim s; useDefaultDoses(s);
  s.press(5, 0, 250);
  s.pulses(400, 54, 3000);
  s.press(5, second, second + 250);
  s.endT = second + 2000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {second + 20, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {second + 20, 0}});
  t.log(s, L(EV_KEY, 20, -1, -1, 5, ACT_START_CONT));
  t.log(s, L(EV_STOP_B5, second + 20, -1, CAUSE_X1_STOP_B5, -1, -1, MODE_CONT));
  t.noLog(s, EV_DOSE_DONE);
  t.finish(s);
}

// Key 5 pressed three times: on, off, on again (user report on the real board, all presses inside 120 s).
static void test_K5_toggle() {
  Test t(R, "K5.toggle", "button 5 pressed three times: water on, off, on again");
  Sim s; useDefaultDoses(s);
  s.pulses(400, 54, 3000);
  s.press(5, 0, 250);
  s.press(5, 5000, 5250);
  s.press(5, 8000, 8250);
  s.endT = 12000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {5020, 0}, {8020, 1}});
  t.edges(s, PM, "PM", E{{20, 1}, {5020, 0}, {8020, 1}});
  t.finish(s);
}

// P33: after key 5's own 120 s cut-off. 0: key 5 clears the error and restarts, then stops. 1: a dose key only clears it.
// 2: a cut-off that ended a dose (no flow) is still only cleared by key 5.
static void test_K5_after_cutoff(int variant) {
  const char* ids[] = {"K5.cut.k5", "K5.cut.k1", "K1.cut.k5"};
  const char* titles[] = {"button 5 after its own 120 s stop: clears the error and starts the water; next press stops it",
                          "button 1 after button 5's 120 s stop: only clears the error",
                          "button 5 after a button 1 dose hit 120 s: only clears the error"};
  Test t(R, ids[variant], titles[variant]);
  Sim s; useDefaultDoses(s);
  s.press(variant == 2 ? 1 : 5, 0, 250);
  if (variant != 2) s.pulses(400, 54, 3000);
  s.press(variant == 1 ? 1 : 5, 125000, 125250);
  if (variant == 0) s.press(5, 130000, 130250);
  s.endT = 132000;
  s.run();
  if (variant == 0) {
    t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}, {125020, 1}, {130020, 0}});
    t.edges(s, PM, "PM", E{{20, 1}, {120020, 0}, {125020, 1}, {130020, 0}});
    t.log(s, L(EV_KEY, 125020, -1, -1, 5, ACT_START_CONT));
    t.log(s, L(EV_STOP_B5, 130020, -1, CAUSE_X1_STOP_B5, -1, -1, MODE_CONT));
  } else {
    t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}});
    t.edges(s, PM, "PM", E{{20, 1}, {120020, 0}});
  }
  t.log(s, L(EV_KEY, 125020, -1, -1, variant == 1 ? 1 : 5, ACT_ACK));
  t.finish(s);
}

// Early stop of every dose: the same key again (P17), or key 5 with P15 = STOP.
static void test_K_early_stop(int key, int stopKey) {
  Test t(R, keep("K%d.stop%d", key, stopKey), keep(stopKey == 5 ? "P15 = STOP: button %d dose stopped early by button %d" : "button %d dose stopped early by button %d", key, stopKey));
  Sim s; useDefaultDoses(s);
  if (stopKey == 5) s.p.key5InDose = emu_cfg::KEY_STOP;
  s.press(key, 0, 250);
  s.pulses(400, 54, 400, true);
  s.press(stopKey, 2500, 2750);
  s.endT = 4000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {2520, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {2520, 0}});
  if (stopKey == 5) t.log(s, L(EV_STOP_B5, 2520, -1, CAUSE_X1_STOP_B5));
  else t.log(s, L(EV_STOP_DOSE_KEY, 2520, -1, CAUSE_X2_STOP_DOSE_KEY, stopKey));
  t.check(s.ctrl.g1() == G1_IDLE && s.ctrl.activeDoseKey() == 0, "not idle after the stop");
  t.finish(s);
}

static void test_K_other_key(bool stop) {
  Test t(R, stop ? "K.P32=STOP" : "K.P32", stop ? "another dose key during a dose, P32 = STOP: ends the dose" : "another dose key during a dose is ignored and does not change the target");
  Sim s; useDefaultDoses(s);
  if (stop) s.p.otherKeyInDose = emu_cfg::KEY_STOP;
  s.press(1, 0, 250);
  s.pulses(400, 54, 400);
  s.press(4, 2000, 2250);
  s.endT = 8000;
  s.run();
  if (stop) {
    t.edges(s, EV1, "EV1", E{{20, 1}, {2020, 0}});
    t.log(s, L(EV_STOP_DOSE_KEY, 2020, -1, CAUSE_X2_STOP_DOSE_KEY, 4));
  } else {
    t.edges(s, EV1, "EV1", E{{20, 1}, {400 + 54 * (DOSE_N[0] - 1) + 2, 0}});
    t.log(s, L(EV_KEY, 2020, -1, -1, 4, ACT_IGNORE));
  }
  t.finish(s);
}

static void test_K_dose_key_in_cont() {
  Test t(R, "K5.B3", "a dose key during button 5 delivery stops it (T31)");
  Sim s; useDefaultDoses(s);
  s.press(5, 0, 250);
  s.pulses(400, 54, 400);
  s.press(3, 4000, 4250);
  s.endT = 5000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {4020, 0}});
  t.log(s, L(EV_STOP_DOSE_KEY, 4020, -1, CAUSE_X2_STOP_DOSE_KEY, 3, -1, MODE_CONT));
  t.finish(s);
}

static void test_K_ties() {
  Test t(R, "K.tie", "keys 2+3 together: only key 2; keys 4+5 together: only key 5");
  Sim a; useDefaultDoses(a);
  a.press(2, 0, 250); a.press(3, 0, 250);
  a.endT = 1000; a.run();
  t.log(a, L(EV_KEY, 20, -1, -1, 2, ACT_START));
  t.log(a, L(EV_KEY, 20, -1, -1, 3, ACT_IGNORE));
  t.check(a.ctrl.activeDoseKey() == 2, "active key %u", (unsigned)a.ctrl.activeDoseKey());
  Sim b; useDefaultDoses(b);
  b.press(4, 0, 250); b.press(5, 0, 250);
  b.endT = 1000; b.run();
  t.check(b.ctrl.g1() == G1_CONT, "4+5: state %d", (int)b.ctrl.g1());
  t.finish(b);
}

static void test_K_no_flow() {
  Test t(R, "K3.noflow", "button 3 without pulses: DOSER_ERR at 3 s, cut-off at 120 s, any key acknowledges, next press starts");
  Sim s; useDefaultDoses(s);
  s.press(3, 0, 250);
  s.press(4, 121000, 121250);
  s.press(4, 122000, 122250);
  s.endT = 123000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}, {122020, 1}});
  t.log(s, L(EV_DOSER_ERR, 3020, 0));
  t.log(s, L(EV_DLV_ERR, 120020, 0, CAUSE_C2_DLV_ERR, 3));
  t.log(s, L(EV_KEY, 121020, -1, -1, 4, ACT_ACK));
  t.finish(s);
}

// All five in one power cycle. Each dose must use its own target and start counting from 0.
static void test_K_sequence() {
  Test t(R, "K.seq", "buttons 4, 1, 3, 2 then 5 on/off in one session");
  Sim s; useDefaultDoses(s);
  const int order[4] = {4, 1, 3, 2};
  E exp;
  int at = 0;
  for (int i = 0; i < 4; i++) {
    const int n = DOSE_N[order[i] - 1];
    s.press(order[i], at, at + 250);
    s.pulses(at + 400, 54, n + 5);           // a few extra pulses after the end must not count towards the next dose
    exp.push_back(std::make_pair(at + 20, 1));
    exp.push_back(std::make_pair(at + 400 + 54 * (n - 1) + 2, 0));
    at += 12000;
  }
  s.press(5, at, at + 250); s.press(5, at + 6000, at + 6250);
  exp.push_back(std::make_pair(at + 20, 1)); exp.push_back(std::make_pair(at + 6020, 0));
  s.endT = at + 7000;
  s.run();
  t.edges(s, EV1, "EV1", exp);
  t.edges(s, PM, "PM", exp);
  t.finish(s);
}

// =============================================================================================
// BC-2 r3: button 5 during a dose, P15 = TO_CONTINUOUS (the default). User report of 28 December 2026: the first press keeps the
// water on, the second press stops it. The dose alone would end at doseEnd(key).
// =============================================================================================
static int doseEnd(int key) { return 400 + 54 * (DOSE_N[key - 1] - 1) + 2; }

static void test_B5_in_dose(int key, int first, int second, const char* id, const char* title) {
  Test t(R, id, title);
  Sim s; useDefaultDoses(s);
  s.press(key, 0, 250);
  s.pulses(400, 54, 3000);
  s.press(5, first, first + 250);
  s.press(5, second, second + 250);
  s.endT = second + 2000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {second + 20, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {second + 20, 0}});
  t.log(s, L(EV_KEY, first + 20, -1, -1, 5, ACT_TO_CONT, MODE_DOSE));
  t.log(s, L(EV_STOP_B5, second + 20, -1, CAUSE_X1_STOP_B5, 0, -1, MODE_CONT));   // key 0: no dose is running any more
  t.noLog(s, EV_DOSE_DONE);
  t.check(s.ctrl.g1() == G1_IDLE && s.ctrl.activeDoseKey() == 0, "not idle after the second press");
  t.finish(s, keep("(the dose alone ends at %d ms)", doseEnd(key)));
}

// The first press can land on the last pulse of the dose. Before, with or after it, the water ends up on and the next press stops it.
static void test_B5_dose_end() {
  Test t(R, "K3+B5.end", "button 5 accepted 30 ms before to 30 ms after the end of a dose: water on either way, next press stops it");
  const int end = doseEnd(3);
  for (int d = -30; d <= 30; d++) {
    Sim s; useDefaultDoses(s);
    s.press(3, 0, 250);
    s.pulses(400, 54, 3000);
    s.press(5, end + d - 20, end + d + 230);
    s.press(5, 12000, 12250);
    s.endT = 13000;
    s.run();
    const E exp = d > 0 ? E{{20, 1}, {end, 0}, {end + d, 1}, {12020, 0}} : E{{20, 1}, {12020, 0}};
    t.edges(s, EV1, keep("EV1 (%d ms)", d), exp, 0);
    t.edges(s, PM, keep("PM (%d ms)", d), exp, 0);
    t.check(s.countLog(EV_DOSE_DONE) == (d >= 0 ? 1 : 0), "%d ms: DOSE_DONE x%d", d, s.countLog(EV_DOSE_DONE));
  }
  t.finishPlain("61 press times; no gap up to the last pulse, afterwards the gap is the lateness of the press");
}

static void test_B5_dose_cutoff() {
  Test t(R, "K3+B5.cut", "nobody presses again: off 120 s after the start of the pour, then button 5 clears the error and starts the water");
  Sim s; useDefaultDoses(s);
  s.press(3, 0, 250);
  s.pulses(400, 54, 3000);
  s.press(5, 5000, 5250);
  s.press(5, 123000, 123250);
  s.press(5, 126000, 126250);
  s.endT = 127000;
  s.run();
  const E exp = {{20, 1}, {120020, 0}, {123020, 1}, {126020, 0}};
  t.edges(s, EV1, "EV1", exp);
  t.edges(s, PM, "PM", exp);
  t.log(s, L(EV_DLV_ERR, 120020, -1, CAUSE_C2_DLV_ERR, -1, -1, MODE_CONT));
  t.log(s, L(EV_KEY, 123020, -1, -1, 5, ACT_ACK));
  t.finish(s);
}

// Without flow pulses the 3 s error is logged, but it neither ends the water nor blocks button 5.
static void test_B5_dose_no_flow() {
  Test t(R, "K3+B5.nofl", "no flow pulses, button 5 before and after the 3 s error: water stays on, next press stops it");
  for (int first = 1000; first <= 5000; first += 4000) {
    Sim s; useDefaultDoses(s);
    s.press(3, 0, 250);
    s.press(5, first, first + 250);
    s.press(5, 9000, 9250);
    s.endT = 11000;
    s.run();
    t.edges(s, EV1, keep("EV1 (%d)", first), E{{20, 1}, {9020, 0}});
    t.edges(s, PM, keep("PM (%d)", first), E{{20, 1}, {9020, 0}});
    t.log(s, L(EV_DOSER_ERR, 3020, 0, CAUSE_NONE, -1, -1, first < 3000 ? MODE_CONT : MODE_DOSE));
  }
  t.finishPlain("EV1 20..9020 ms in both");
}

static void test_B5_dose_then_dose_key() {
  Test t(R, "K1+B5+K", "after button 5 took the pour over, button 1 or 3 stops it (T31, P17)");
  for (int key = 1; key <= 3; key += 2) {
    Sim s; useDefaultDoses(s);
    s.press(1, 0, 250);
    s.pulses(400, 54, 3000);
    s.press(5, 1500, 1750);
    s.press(key, 9000, 9250);
    s.endT = 11000;
    s.run();
    t.edges(s, EV1, keep("EV1 (button %d)", key), E{{20, 1}, {9020, 0}});
    t.log(s, L(EV_STOP_DOSE_KEY, 9020, -1, CAUSE_X2_STOP_DOSE_KEY, key, -1, MODE_CONT));
  }
  t.finishPlain("EV1 20..9020 ms with either button");
}

static void test_B5_dose_3ms() {
  Test t(R, "K1+B5.3ms", "button 5 closes 3 ms after button 1 (the inputs of X-G2): no short valve pulse, water stays on until the next press");
  Sim s; useDefaultDoses(s);
  s.press(1, 0, 250);
  s.press(5, 3, 253);
  s.pulses(400, 54, 3000);
  s.press(5, 6000, 6250);
  s.endT = 7000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {6020, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {6020, 0}});
  t.log(s, L(EV_KEY, 23, -1, -1, 5, ACT_TO_CONT));
  t.finish(s);
}

static void test_B5_dose_level() {
  Test t(R, "K3+B5.level", "refill during the pour keeps the pump on after EV1 closes; a level error still closes everything");
  Sim a; useDefaultDoses(a);
  a.press(3, 0, 250);
  a.pulses(400, 54, 3000);
  a.dryIv(1000, 9000);
  a.press(5, 2000, 2250);
  a.press(5, 6000, 6250);
  a.endT = 10000;
  a.run();
  t.edges(a, EV1, "EV1", E{{20, 1}, {6020, 0}});
  t.edges(a, EVL, "EVL", E{{1200, 1}, {9200, 0}});
  t.edges(a, PM, "PM", E{{20, 1}, {9200, 0}});
  Sim b; useDefaultDoses(b);
  b.dryIv(0, 200000);
  b.press(3, 85000, 85250);
  b.pulses(85400, 54, 3000);
  b.press(5, 87000, 87250);
  b.press(5, 95000, 95250);
  b.endT = 97000;
  b.run();
  t.edges(b, EV1, "EV1 (level error)", E{{85020, 1}, {90200, 0}});
  t.edges(b, PM, "PM (level error)", E{{200, 1}, {90200, 0}});
  t.check(b.ctrl.region() == REGION_HALT, "region is not HALT");
  t.finish(a);
}

static void test_B5_dose_hot_water() {
  Test t(R, "K3+B5+HW", "hot water during that pour: button 5 stops only EV1, and the hot water keeps its full 9 s");
  Sim s; useDefaultDoses(s);
  s.p.hotWaterMs = 9000;
  s.press(3, 0, 250);
  s.pulses(400, 54, 3000);
  s.press(5, 2000, 2250);
  s.pressHw(3000, 3250);
  s.press(5, 8500, 8750);
  s.endT = 14000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {8520, 0}});
  t.edges(s, EVHW, "EVHW", E{{3020, 1}, {12020, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {12020, 0}});
  t.finish(s);
}

static void test_B5_dose_wrap() {
  Test t(R, "WRAP-B5", "ms counter wrapping between the two presses, and inside the 120 s when nobody presses again");
  Sim a; useDefaultDoses(a);
  a.wrapMsAt(4000); a.wrapUsAt(5000);
  a.press(3, 0, 250);
  a.pulses(400, 54, 3000);
  a.press(5, 2000, 2250);
  a.press(5, 15000, 15250);
  a.endT = 16000;
  a.run();
  t.edges(a, EV1, "EV1", E{{20, 1}, {15020, 0}});
  Sim b; useDefaultDoses(b);
  b.wrapMsAt(60000);
  b.press(3, 0, 250);
  b.pulses(400, 54, 3000);
  b.press(5, 2000, 2250);
  b.endT = 122000;
  b.run();
  t.edges(b, EV1, "EV1 (no second press)", E{{20, 1}, {120020, 0}});
  t.finish(b);
}

// =============================================================================================
// BC-2 r2: hot water (key 6 = relay 14). Times are set in each test, so editing P34 does not change them.
// =============================================================================================
static Sim hwSim(uint32_t seconds) {
  Sim s; useDefaultDoses(s);
  s.p.hotWaterMs = seconds * 1000u;
  return s;
}

// One press: EVHW and PM for the set time. Flow pulses during hot water are not a coffee delivery and are not counted.
static void test_HW_time(int seconds) {
  Test t(R, keep("HW.%ds", seconds), keep("hot water set to %d s: EVHW and PM on for that time, EV1 stays off", seconds));
  Sim s = hwSim((uint32_t)seconds);
  s.pressHw(0, 250);
  s.pulses(300, 54, 10);
  s.endT = seconds * 1000 + 2000;
  s.run();
  const int end = 20 + seconds * 1000;
  t.edges(s, EVHW, "EVHW", E{{20, 1}, {end, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {end, 0}});
  t.edges(s, EV1, "EV1", E{});
  t.edges(s, EVL, "EVL", E{});
  t.log(s, L(EV_KEY, 20, -1, -1, KEY_HW, ACT_START));
  t.log(s, L(EV_HW_ON, 20, -1, -1, KEY_HW));
  t.log(s, L(EV_HW_DONE, end, -1, CAUSE_C5_HW_DONE, KEY_HW));
  t.check(s.ctrl.pulseCount() == 0, "%u pulses counted during hot water", (unsigned)s.ctrl.pulseCount());
  t.finish(s, "", EVHW);
}

static void test_HW_default() {
  Test t(R, "HW.P34", "the default time is P34_HOT_WATER_S and lies in 1..120 s");
  const EmuParams p = EmuParams::defaults();
  t.check(p.hotWaterMs == emu_cfg::P34_HOT_WATER_S * 1000u, "default %u ms", (unsigned)p.hotWaterMs);
  t.check(p.hotWaterMs >= 1000u && p.hotWaterMs <= 120000u, "default %u ms is out of range", (unsigned)p.hotWaterMs);
  t.finishPlain(keep("%d s", (int)(p.hotWaterMs / 1000u)));
}

// CHANGED INPUT: the end follows the second press, not a fixed time. P35 = IGNORE runs to the set time.
static void test_HW_second_press(int at, bool ignore) {
  Test t(R, ignore ? "HW.P35=IGN" : keep("HW.stop%d", at),
         ignore ? "second press ignored with P35 = IGNORE: runs for the set time" : keep("second press at %d ms stops the hot water early", at));
  Sim s = hwSim(9);
  if (ignore) s.p.hotWaterSecondPress = emu_cfg::KEY_IGNORE;
  s.pressHw(0, 250);
  s.pressHw(at, at + 250);
  s.endT = 11000;
  s.run();
  const int end = ignore ? 9020 : at + 20;
  t.edges(s, EVHW, "EVHW", E{{20, 1}, {end, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {end, 0}});
  t.log(s, L(EV_KEY, at + 20, -1, -1, KEY_HW, ignore ? ACT_IGNORE : ACT_STOP));
  if (!ignore) { t.log(s, L(EV_STOP_HW, end, -1, CAUSE_X4_STOP_HW, KEY_HW)); t.noLog(s, EV_HW_DONE); }
  t.finish(s, "", EVHW);
}

// Every start gets the full time again: after an early stop, and after a run that ended by itself.
static void test_HW_again() {
  Test t(R, "HW.again", "press, stop at 3 s, press at 5 s, press again after it ended: each run lasts the full 9 s");
  Sim s = hwSim(9);
  s.pressHw(0, 250); s.pressHw(3000, 3250); s.pressHw(5000, 5250); s.pressHw(20000, 20250);
  s.endT = 31000;
  s.run();
  const E exp = {{20, 1}, {3020, 0}, {5020, 1}, {14020, 0}, {20020, 1}, {29020, 0}};
  t.edges(s, EVHW, "EVHW", exp);
  t.edges(s, PM, "PM", exp);
  t.finish(s, "", EVHW);
}

// Hot water and coffee at the same time (user manual 6.6). Neither may change the other; PM runs while either is open.
static void test_HW_with_dose(int hwAt) {
  Test t(R, keep("HW+B3.%d", hwAt), keep("hot water pressed at %d ms, button 3 at 2000 ms: both run in full, one shared pump", hwAt));
  Sim s = hwSim(9);
  s.press(3, 2000, 2250);
  s.pulses(2400, 54, 400);
  s.pressHw(hwAt, hwAt + 250);
  s.endT = 20000;
  s.run();
  const int doseEnd = 2400 + 54 * (DOSE_N[2] - 1) + 2, hwEnd = hwAt + 9020;
  t.edges(s, EV1, "EV1", E{{2020, 1}, {doseEnd, 0}});
  t.edges(s, EVHW, "EVHW", E{{hwAt + 20, 1}, {hwEnd, 0}});
  t.edges(s, PM, "PM", E{{hwAt < 2000 ? hwAt + 20 : 2020, 1}, {hwEnd > doseEnd ? hwEnd : doseEnd, 0}});
  t.log(s, L(EV_DOSE_DONE, doseEnd, DOSE_N[2], CAUSE_C1_DOSE_DONE, 3));
  t.log(s, L(EV_HW_DONE, hwEnd, -1, CAUSE_C5_HW_DONE));
  t.finish(s, "", EVHW);
}

// Button 5 and hot water: each key stops only its own valve.
static void test_HW_with_key5() {
  Test t(R, "HW+B5", "button 5 stops only EV1 and the hot-water key stops only EVHW");
  Sim s = hwSim(60);
  s.pulses(400, 54, 3000);
  s.press(5, 0, 250); s.pressHw(1000, 1250);
  s.pressHw(4000, 4250);                          // EVHW off, EV1 stays open
  s.pressHw(6000, 6250); s.press(5, 8000, 8250);  // EV1 off, EVHW stays open
  s.endT = 9000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {8020, 0}});
  t.edges(s, EVHW, "EVHW", E{{1020, 1}, {4020, 0}, {6020, 1}});
  t.edges(s, PM, "PM", E{{20, 1}});
  t.log(s, L(EV_STOP_B5, 8020, -1, CAUSE_X1_STOP_B5));
  t.finish(s, "", EVHW);
}

// Accepted in the same evaluation as a Group 1 key: outside the tie rule (P18), so both act. Keys 2 and hot water share a scan slot.
static void test_HW_same_tick(int key) {
  Test t(R, keep("HW=B%d", key), keep("hot water and button %d accepted together: both start", key));
  Sim s = hwSim(9);
  s.press(key, 0, 250); s.pressHw(0, 250);
  s.endT = 1000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}});
  t.edges(s, EVHW, "EVHW", E{{20, 1}});
  t.edges(s, PM, "PM", E{{20, 1}});
  t.finish(s, "", EVHW);
}

static void test_HW_refill() {
  Test t(R, "HW+refill", "hot water during a boiler refill: both valves open, pump on until the later one closes");
  Sim s = hwSim(9);
  s.dryIv(0, 6000);
  s.pressHw(1000, 1250);
  s.endT = 12000;
  s.run();
  t.edges(s, EVL, "EVL", E{{200, 1}, {6200, 0}});
  t.edges(s, EVHW, "EVHW", E{{1020, 1}, {10020, 0}});
  t.edges(s, PM, "PM", E{{200, 1}, {10020, 0}});
  t.finish(s, "", EVHW);
}

static void test_HW_halt() {
  Test t(R, "HW.halt", "level error during hot water: EVHW, EVL and PM off together, later presses ignored");
  Sim s = hwSim(60);
  s.dryIv(0, 200000);
  s.pressHw(85000, 85250);
  s.pressHw(95000, 95250);
  s.endT = 97000;
  s.run();
  t.edges(s, EVHW, "EVHW", E{{85020, 1}, {90200, 0}});
  t.edges(s, EVL, "EVL", E{{200, 1}, {90200, 0}});
  t.edges(s, PM, "PM", E{{200, 1}, {90200, 0}});
  t.log(s, L(EV_LEVEL_ERR, 90200, -1, CAUSE_C4_LEVEL_ERR));
  t.check(s.ctrl.region() == REGION_HALT, "region is not HALT");
  t.finish(s, "", EVHW);
}

static void test_HW_boot() {
  Test t(R, "HW.boot", "hot-water press during start-up ignored; emulator reset during hot water turns it off");
  Sim s = hwSim(9);
  s.pre = 0;
  s.pressHw(1000, 1250);
  s.pressHw(3000, 3250);
  s.resets.push_back(6000);
  s.endT = 9000;
  s.run();
  t.edges(s, EVHW, "EVHW", E{{3020, 1}, {6000, 0}});
  t.edges(s, PM, "PM", E{{3020, 1}, {6000, 0}});
  t.finish(s, "", EVHW);
}

// Held contact. wrongScrew: the lead is on NC14, so the contact is closed at rest and opens for the 250 ms press.
static void test_HW_held(bool wrongScrew) {
  Test t(R, wrongScrew ? "HW.NC14" : "HW.held",
         wrongScrew ? "lead on NC14 instead of NO14: no start at power-up, KEY_HOLD at 5 s names the fault, a press starts when it ends"
                    : "key held 12 s: one start, one KEY_HOLD, still ends at the set time");
  Sim s = hwSim(9);
  if (wrongScrew) { s.pre = 0; s.pressHw(0, 8000); s.pressHw(8250, 40000); s.endT = 12000; }
  else { s.pressHw(0, 12000); s.endT = 14000; }
  s.run();
  t.edges(s, EVHW, "EVHW", wrongScrew ? E{{8270, 1}} : E{{20, 1}, {9020, 0}});
  t.log(s, L(EV_KEY_HOLD, 5020, -1, -1, KEY_HW));
  t.check(s.countLog(EV_KEY_HOLD) == 1, "KEY_HOLD count %d", s.countLog(EV_KEY_HOLD));
  t.finish(s, "", EVHW);
}

static void test_HW_group1_error() {
  Test t(R, "HW.G1err", "hot water during a latched Group 1 error: runs normally and leaves the error for a Group 1 key");
  Sim s = hwSim(9);
  s.press(1, 0, 250);                 // no pulses: cut-off at 120 s, error latched
  s.pressHw(122000, 122250);
  s.press(1, 140000, 140250);
  s.endT = 141000;
  s.run();
  t.edges(s, EV1, "EV1", E{{20, 1}, {120020, 0}});
  t.edges(s, EVHW, "EVHW", E{{122020, 1}, {131020, 0}});
  t.log(s, L(EV_KEY, 140020, -1, -1, 1, ACT_ACK));
  t.finish(s, "", EVHW);
}

static void test_HW_wrap() {
  Test t(R, "WRAP-HW", "hot water with the ms counter wrapping at s=4000 and micros() at s=6000");
  Sim s = hwSim(9);
  s.wrapMsAt(4000); s.wrapUsAt(6000);
  s.pressHw(0, 250);
  s.endT = 11000;
  s.run();
  t.edges(s, EVHW, "EVHW", E{{20, 1}, {9020, 0}});
  t.edges(s, PM, "PM", E{{20, 1}, {9020, 0}});
  t.finish(s, "", EVHW);
}

// ---- the key contact matrix (keys 1-5 from BTN20, hot water joined to it) ----------------------
// Electrical model: a line reads LOW when closed contacts connect it (directly or through another key) to the one
// common that is driven LOW. Nets 0..3 = commons in slot order, 4 = line 5, 5 = line 7.
static uint8_t scanSlot(uint8_t mask, uint8_t slot, uint8_t closed) {
  static const uint8_t COM[KEY_COUNT] = {0, 1, 2, 3, 0, 1}, LINE[KEY_COUNT] = {4, 4, 4, 4, 5, 5};   // keys 1..5: 20_current_wiring_map.md
                                                                       // IN4-IN8; key 6: COM14 on row 5 (A2), NO14 on row 11 (D5)
  uint8_t low = (uint8_t)(1u << slot);
  for (int pass = 0; pass < 6; pass++)
    for (int k = 0; k < KEY_COUNT; k++)
      if (closed & (1u << k)) {
        const uint8_t pair = (uint8_t)((1u << COM[k]) | (1u << LINE[k]));
        if (low & pair) low |= pair;
      }
  return keysAfterSlot(mask, slot, (low & (1u << 4)) != 0, (low & (1u << 5)) != 0);
}

static void test_key_scan() {
  Test t(R, "UNIT-SCAN", "key scan over all 64 contact combinations: exact, except that three of keys 1, 2, 5, HW also show the fourth");
  const uint8_t RECT = (uint8_t)(keyBit(1) | keyBit(2) | keyBit(5) | keyBit(KEY_HW));
  uint8_t mask = 0; int exact = 0, ghost = 0;
  for (int closed = 0; closed < 64; closed++) {
    for (uint8_t slot = 0; slot < KEY_SLOTS; slot++) mask = scanSlot(mask, slot, (uint8_t)closed);
    int inRect = 0, total = 0;
    for (uint8_t k = 1; k <= KEY_COUNT; k++) if (closed & keyBit(k)) { total++; if (RECT & keyBit(k)) inRect++; }
    const int expect = inRect == 3 ? (closed | RECT) : closed;
    t.check(mask == expect, "contacts 0x%02x read as 0x%02x, expected 0x%02x", closed, mask, expect);
    t.check(total > 2 || mask == closed, "two keys or fewer read wrongly: 0x%02x as 0x%02x", closed, mask);
    if (mask == closed) exact++; else ghost++;
  }
  t.check(exact == 48 && ghost == 16, "%d exact, %d with a ghost key", exact, ghost);
  t.finishPlain("48 exact, 16 with the known fourth key; every one- and two-key press exact");
}

// ---- closed loop with the dashboard of 26 December 2026 and the Mega (model written from brewControl.js, HilContext.jsx,
//      hil_firmware.ino and FlowPulse.h; it is a model, not those programs). That dashboard sent its own Stop 8 s into button 2
//      and 12 s into button 3. pageLoop() below models the dashboard of 28 December. --------------------
struct LoopResult { int onAt, offAt, edges; bool dashStop; unsigned stopEvent; G1State state; int hwEdges; };
static void loopLog(void* ctx, const EmuLogRecord& r) {
  unsigned* ev = (unsigned*)ctx;
  if (r.event == EV_DOSE_DONE || r.event == EV_STOP_B5 || r.event == EV_STOP_DOSE_KEY || r.event == EV_DLV_ERR || r.event == EV_LEVEL_ERR) *ev = r.event;
}
// Telemetry timing varies: the Mega sends every 500 ms or a little later (one loop pass late each time), and the
// dashboard sees it after a serial/browser delay. An exact 500 ms would stay locked to the 8 s timer and hide races.
struct Timing { int period, latency; };
static const Timing TIMINGS[] = {{500, 0}, {500, 30}, {507, 0}, {507, 30}, {503, 80}};
static LoopResult dashboardLoop(int key, uint16_t cc, int telemetryPhase, int secondPressAt, int endT, Timing tm = TIMINGS[0], int hwPressAt = 0, uint8_t key5InDose = emu_cfg::P15_KEY5_IN_DOSE) {
  LoopResult r = {-1, -1, 0, false, 0, G1_IDLE, 0};
  EmuParams p = EmuParams::defaults();
  p.key5InDose = key5InDose;
  if (cc) p.dosePulses[key - 1] = emu_cfg::dosePulsesFromCc(cc);
  p.hotWaterMs = 9000;
  EmulatorController c;
  c.begin(0, p, &loopLog, &r.stopEvent);
  const int T0 = 3000;                             // the button is pressed 3 s after start-up
  int closeUntil[KEY_COUNT] = {0, 0, 0, 0, 0, 0};  // Mega: each press closes its relay for 250 ms
  bool flowOn = false, running = false, high = false; int flowReq = 0, lastEdge = 0;   // FlowPulse, Brew mode
  bool tEv1 = false, tPm = false, sEv1 = false, sPm = false;   // telemetry seen by the dashboard / sent by the Mega
  int seenAt = -1;
  enum { NONE, WAITING, FLOWING, STOPPING } phase = NONE;
  int flowStart = 0, lastKeep = -100000;
  uint8_t mask = 0; bool ev1 = false, evhw = false;
  const int timedMs = key == 2 ? 8000 : (key == 3 ? 12000 : 0);   // GROUP_BUTTONS: buttons 2 and 3 are 'timed'
  for (int ms = 0; ms <= T0 + endT; ms++) {
    if (ms == T0) { closeUntil[key - 1] = ms + 250; if (key != 5) phase = WAITING; }
    if (hwPressAt && ms == T0 + hwPressAt) closeUntil[KEY_HW - 1] = ms + 250;
    if (secondPressAt && ms == T0 + secondPressAt) {   // button 5 again: press sent, then no_flow
      closeUntil[key - 1] = ms + 250; flowOn = false;
      if (phase != NONE) phase = STOPPING;
    }
    if (ms % tm.period == telemetryPhase % tm.period) { sEv1 = c.ev1(); sPm = c.pm(); seenAt = ms + tm.latency; }
    if (ms == seenAt) { tEv1 = sEv1; tPm = sPm; }
    if (ms % 100 == 0) {                             // dashboard tick
      const bool open = tEv1 && tPm;
      if (phase == NONE && open) { phase = FLOWING; flowStart = ms; flowOn = true; flowReq = ms; }        // 'external'
      else if (phase == WAITING && open) { phase = FLOWING; flowStart = ms; flowOn = true; flowReq = ms; }
      else if (phase == FLOWING && !open) { phase = NONE; flowOn = false; }
      else if (phase == FLOWING && timedMs && ms - flowStart >= timedMs) {
        phase = STOPPING; flowOn = false; closeUntil[4] = ms + 250; r.dashStop = true;
      } else if (phase == FLOWING && ms - lastKeep >= 1000) { lastKeep = ms; if (flowOn) flowReq = ms; }
      else if (phase == STOPPING && !tEv1) phase = NONE;
    }
    // Mega flow output, gated on pm && ev1, 27 ms half period, 3 s host timeout
    if (flowOn && (ms - flowReq >= 3000 || (running && !(c.pm() && c.ev1())))) flowOn = false;
    bool level = high;
    if (!flowOn) { running = false; level = false; }
    else if (!running) { if (c.pm() && c.ev1()) { running = true; level = true; lastEdge = ms; } }
    else if (ms - lastEdge >= 27) { lastEdge += 27; level = !high; }
    if (level != high) { high = level; c.onS03Edge((uint32_t)ms * 1000u, high); }
    // emulator: one scan slot per ms (slower than the sketch), LP full
    uint8_t closed = 0;
    for (int k = 0; k < KEY_COUNT; k++) if (ms < closeUntil[k]) closed |= (uint8_t)(1u << k);
    mask = scanSlot(mask, (uint8_t)(ms % KEY_SLOTS), closed);
    c.update((uint32_t)ms, (uint32_t)ms * 1000u, mask, true);
    if (c.evhw() != evhw) { evhw = c.evhw(); r.hwEdges++; }
    if (c.ev1() != ev1) { ev1 = c.ev1(); r.edges++; if (ev1) { if (r.onAt < 0) r.onAt = ms - T0; } else r.offAt = ms - T0; }
  }
  r.state = c.g1();
  return r;
}

static void test_loop_button(int key) {
  Test t(R, keep("LOOP-B%d", key), keep("button %d through the 26 December dashboard and Mega timing", key));
  int lo = 1 << 30, hi = 0;
  for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
    const int second = key == 5 ? 10000 : 0;
    const LoopResult r = dashboardLoop(key, 0, ph, second, 20000, tm);
    t.check(r.edges == 2 && r.state == G1_IDLE, "phase %d: %d EV1 edges, state %d", ph, r.edges, (int)r.state);
    t.check(r.onAt >= 0 && r.onAt <= 25, "phase %d: EV1 on at %d", ph, r.onAt);
    if (key == 5) {
      t.check(r.stopEvent == EV_STOP_B5 && r.offAt >= second && r.offAt <= second + 25, "phase %d: off at %d", ph, r.offAt);
    } else {
      t.check(r.stopEvent == EV_DOSE_DONE, "phase %d: ended by event %u, not DOSE_DONE", ph, r.stopEvent);
      t.check(!r.dashStop, "phase %d: the dashboard sent its own Stop", ph);
    }
    if (r.offAt < lo) lo = r.offAt;
    if (r.offAt > hi) hi = r.offAt;
  }
  t.finishPlain(keep("EV1 off %d..%d ms after the click, 100 telemetry timings", lo, hi));
}

// The limits quoted at P07: the dashboard's own Stop (8 s / 12 s) must never fire.
static void test_loop_limits() {
  Test t(R, "LOOP-LIM", "button 2 up to 70 cc and button 3 up to 110 cc finish before the timed Stop of the 26 December dashboard");
  for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
    const LoopResult a = dashboardLoop(2, 70, ph, 0, 20000, tm), b = dashboardLoop(3, 110, ph, 0, 20000, tm);
    t.check(!a.dashStop && a.edges == 2 && a.stopEvent == EV_DOSE_DONE, "button 2, phase %d", ph);
    t.check(!b.dashStop && b.edges == 2 && b.stopEvent == EV_DOSE_DONE, "button 3, phase %d", ph);
  }
  t.finishPlain("no dashboard Stop in 200 runs");
}

// Above the limit the dashboard interferes: it cuts a long dose, or its Stop lands on an idle group and starts water.
static void test_loop_hazard() {
  Test t(R, "LOOP-HAZ", "above the limits, P15 = STOP: the 26 December dashboard cuts 100 cc short, or its Stop lands after the dose and restarts the water");
  const LoopResult cut = dashboardLoop(2, 100, 0, 0, 20000, TIMINGS[0], 0, emu_cfg::KEY_STOP);
  t.check(cut.dashStop && cut.stopEvent == EV_STOP_B5, "100 cc: event %u", cut.stopEvent);
  int restarted = 0;
  for (int key = 2; key <= 3; key++) for (uint16_t cc = (key == 2 ? 71 : 111); cc <= (key == 2 ? 85 : 125); cc++) {
    int c = 0;
    for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) if (dashboardLoop(key, cc, ph, 0, 20000, tm, 0, emu_cfg::KEY_STOP).state == G1_CONT) c++;
    if (c) printf("      LOOP-HAZ detail: button %d at %u cc restarted the water in %d of 100 runs\n", key, (unsigned)cc, c);
    restarted += c;
  }
  t.check(restarted > 0, "no restart seen");
  t.finishPlain("100 cc cut at 8 s; restarts listed above");
}

// The dashboard's hot-water check (HOT_WATER_001 in autoTests.js, run by useAutoTestRunner.js; pump watchdog in HilContext.jsx)
// against the emulator: relay 14 closes for 250 ms and EVHW comes back in telemetry frames.
// sensed = false: the path Uno D12 -> 817 channel 4 -> Mega D25 is missing. Times are ms after the first press.
struct HwLoopResult { int onSeen, offSeen, pumpAlone; bool ev1; };
static HwLoopResult hotWaterLoop(int seconds, int secondPressAt, int telemetryPhase, Timing tm, bool sensed = true) {
  HwLoopResult r = {-1, -1, 0, false};
  EmuParams p = EmuParams::defaults();
  p.hotWaterMs = (uint32_t)seconds * 1000u;
  EmulatorController c;
  c.begin(0, p, 0, 0);
  const int T0 = 3000, end = T0 + seconds * 1000 + 3000;
  bool sHw = false, sPm = false, sEv1 = false; int seenAt = -1, aloneSince = -1;
  uint8_t mask = 0;
  for (int ms = 0; ms <= end; ms++) {
    const bool closed = (ms >= T0 && ms < T0 + 250) || (secondPressAt && ms >= T0 + secondPressAt && ms < T0 + secondPressAt + 250);
    if (ms % tm.period == telemetryPhase % tm.period) { sHw = c.evhw() && sensed; sPm = c.pm(); sEv1 = c.ev1(); seenAt = ms + tm.latency; }
    if (ms == seenAt) {
      if (sHw && r.onSeen < 0) r.onSeen = ms - T0;
      if (!sHw && r.onSeen >= 0 && r.offSeen < 0) r.offSeen = ms - T0;
      if (!(sPm && !sHw && !sEv1)) aloneSince = -1; else if (aloneSince < 0) aloneSince = ms;
    }
    if (aloneSince >= 0 && ms - aloneSince > r.pumpAlone) r.pumpAlone = ms - aloneSince;
    mask = scanSlot(mask, (uint8_t)(ms % KEY_SLOTS), closed ? keyBit(KEY_HW) : 0);
    c.update((uint32_t)ms, (uint32_t)ms * 1000u, mask, true);
    r.ev1 = r.ev1 || c.ev1();
  }
  return r;
}

static void test_loop_hot_water(int seconds) {
  Test t(R, keep("LOOP-HW.%d", seconds), keep("hot water set to %d s passes the dashboard's HOT_WATER_001 limits", seconds));
  int lo = 1 << 30, hi = 0;
  for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
    const HwLoopResult r = hotWaterLoop(seconds, 0, ph, tm);
    t.check(r.onSeen >= 0 && r.onSeen <= 3000, "phase %d: EVHW seen on at %d", ph, r.onSeen);        // startMs
    const int ran = r.offSeen - r.onSeen;
    t.check(r.offSeen > 0 && ran <= 125000, "phase %d: EVHW seen off at %d", ph, r.offSeen);          // deliveryLimitMs
    t.check(ran >= seconds * 1000 - 600 && ran <= seconds * 1000 + 600, "phase %d: dashboard measures %d ms", ph, ran);
    t.check(r.pumpAlone == 0 && !r.ev1, "phase %d: pump alone %d ms, EV1 %d", ph, r.pumpAlone, (int)r.ev1);
    if (ran < lo) lo = ran;
    if (ran > hi) hi = ran;
  }
  t.finishPlain(keep("dashboard measures %d..%d ms, 100 telemetry timings", lo, hi));
}

static void test_loop_hot_water_stop() {
  Test t(R, "LOOP-HW.stop", "a second press is seen as EVHW off within the dashboard's 1.5 s");
  int worst = 0;
  for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) for (int at = 2000; at <= 7000; at += 1250) {
    const HwLoopResult r = hotWaterLoop(9, at, ph, tm);
    t.check(r.onSeen >= 0 && r.onSeen < at, "phase %d: EVHW not seen before the second press", ph);
    t.check(r.offSeen > at && r.offSeen - at <= 1500, "phase %d: second press at %d, off seen at %d", ph, at, r.offSeen);
    if (r.offSeen - at > worst) worst = r.offSeen - at;
  }
  t.finishPlain(keep("seen off at most %d ms after the press, 500 runs", worst));
}

static void test_loop_hot_water_unsensed() {
  Test t(R, "LOOP-HW.D25", "without the D12 -> 817 -> D25 path the dashboard sees no EVHW and reports a pump running alone");
  const HwLoopResult r = hotWaterLoop(9, 0, 0, TIMINGS[0], false);
  t.check(r.onSeen < 0, "EVHW seen at %d", r.onSeen);
  t.check(r.pumpAlone >= 2000, "pump alone for %d ms, the dashboard's check needs 2000", r.pumpAlone);
  t.finishPlain(keep("pump seen alone for %d ms: wire channel 4 and upload the hot-water sketch together", r.pumpAlone));
}

// Hot water pressed 1.5 s into a coffee must not change the coffee, through the dashboard and Mega timing above.
static void test_loop_hot_water_with_dose() {
  Test t(R, "LOOP-HW+B", "hot water during buttons 1-4 leaves the time and the end of every dose unchanged");
  for (int key = 1; key <= 4; key++) for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
    const LoopResult a = dashboardLoop(key, 0, ph, 0, 14000, tm), b = dashboardLoop(key, 0, ph, 0, 14000, tm, 1500);
    t.check(b.hwEdges == 2 && a.hwEdges == 0, "button %d, phase %d: %d EVHW edges", key, ph, b.hwEdges);
    t.check(a.onAt == b.onAt && a.offAt == b.offAt && b.edges == 2 && b.stopEvent == EV_DOSE_DONE,
            "button %d, phase %d: EV1 %d..%d without and %d..%d with hot water", key, ph, a.onAt, a.offAt, b.onAt, b.offAt);
  }
  t.finishPlain("400 pairs of runs, identical EV1 times");
}

// ---- the Interactive page of 28 December 2026 (HilContext.jsx and brewControl.js at a352dc4) ----------------------------------
// Unlike the model above, the page has no timed Stop. A press of button 5 or of the pouring button is sent on while the valve is
// open, and the flow goes on until the valve closes. The page refuses a press while the last one is unanswered (up to 1.5 s).
struct PagePress { int at, key; };
// on / off: when EV1 changes. seenOn / seenOff: arrival of the first telemetry frame that shows it, which is what the automatic
// tests of the dashboard (useAutoTestRunner.js) measure.
struct PageResult { std::vector<int> on, off, seenOn, seenOff; int refused, pulses; unsigned lastEvent; G1State state; };
static PageResult pageLoop(const std::vector<PagePress>& presses, int telemetryPhase, Timing tm, int endT) {
  PageResult r; r.refused = r.pulses = 0; r.lastEvent = 0; r.state = G1_IDLE;
  EmulatorController c;
  c.begin(0, EmuParams::defaults(), &loopLog, &r.lastEvent);
  const int T0 = 3000;
  int closeUntil[KEY_COUNT] = {0, 0, 0, 0, 0, 0};
  bool flowOn = false, running = false, high = false; int flowReq = 0, lastEdge = 0;    // Mega, FlowPulse in Brew mode
  bool tEv1 = false, tPm = false, sEv1 = false, sPm = false; int seenAt = -1;           // telemetry
  enum { NONE, WAITING, FLOWING } phase = NONE;                                         // dashboard session
  int button = 0, pressedAt = 0, stopAt = -1, lastKeep = -100000;                       // stopAt >= 0: a press is unanswered
  uint8_t mask = 0; bool ev1 = false;
  for (int ms = 0; ms <= T0 + endT; ms++) {
    for (size_t i = 0; i < presses.size(); i++) {                                       // pressGroupButton()
      if (ms != T0 + presses[i].at) continue;
      const int key = presses[i].key;
      if (phase == WAITING || stopAt >= 0) { r.refused++; continue; }
      if (tEv1 && (key == 5 || (phase != NONE && key == button))) { if (phase != NONE) stopAt = ms; }
      else if (phase != NONE || tEv1) { r.refused++; continue; }                        // the group is busy
      else { phase = WAITING; button = key; pressedAt = ms; }
      closeUntil[key - 1] = ms + 250;
    }
    if (ms % tm.period == telemetryPhase % tm.period) { sEv1 = c.ev1(); sPm = c.pm(); seenAt = ms + tm.latency; }
    if (ms == seenAt) {
      if (sEv1 != tEv1) (sEv1 ? r.seenOn : r.seenOff).push_back(ms - T0);
      tEv1 = sEv1; tPm = sPm;
    }
    if (ms % 100 == 0) {                                                                // the 100 ms tick
      const bool open = tEv1 && tPm;
      if (phase != FLOWING && open) { if (phase == NONE) button = 0; phase = FLOWING; flowOn = true; flowReq = ms; }
      else if (phase == WAITING && ms - pressedAt > 3000) phase = NONE;
      else if (phase == FLOWING && !open) { phase = NONE; stopAt = -1; flowOn = false; }
      else if (phase == FLOWING && stopAt >= 0 && ms - stopAt > 1500) { stopAt = -1; flowOn = true; flowReq = ms; }
      else if (phase == FLOWING && ms - lastKeep >= 1000) { lastKeep = ms; if (flowOn) flowReq = ms; }
    }
    if (flowOn && (ms - flowReq >= 3000 || (running && !(c.pm() && c.ev1())))) flowOn = false;
    bool level = high;
    if (!flowOn) { running = false; level = false; }
    else if (!running) { if (c.pm() && c.ev1()) { running = true; level = true; lastEdge = ms; } }
    else if (ms - lastEdge >= 27) { lastEdge += 27; level = !high; }
    if (level != high) { high = level; if (high) r.pulses++; c.onS03Edge((uint32_t)ms * 1000u, high); }
    uint8_t closed = 0;
    for (int k = 0; k < KEY_COUNT; k++) if (ms < closeUntil[k]) closed |= (uint8_t)(1u << k);
    mask = scanSlot(mask, (uint8_t)(ms % KEY_SLOTS), closed);
    c.update((uint32_t)ms, (uint32_t)ms * 1000u, mask, true);
    if (c.ev1() != ev1) { ev1 = c.ev1(); (ev1 ? r.on : r.off).push_back(ms - T0); }
  }
  r.state = c.g1();
  return r;
}
// One valve opening right after `onAt` and one closing right after `offAt` (relay 0 ms, scan and debounce up to 25 ms).
static bool within(const std::vector<int>& v, size_t i, int at) { return i < v.size() && v[i] >= at && v[i] <= at + 25; }

// The doses are set to the pour times of the real board on 28 December 2026 (E33). Its 22 frames in 11.0 s mean 500 to 502 ms
// per frame, so the reported times are checked with those periods.
static const Timing E33_TIMINGS[] = {{500, 0}, {500, 40}, {501, 20}, {502, 0}, {502, 40}};
static const int E33_TENTHS[4] = {45, 70, 90, 110};
static void test_page_dose() {
  Test t(R, "PAGE-B1..4", "buttons 1-4 from today's Interactive page: each dose ends by itself, and the dashboard reports 4.5, 7.0, 9.0 and 11.0 s as on the real board (E33)");
  std::string sum;
  for (int key = 1; key <= 4; key++) {
    int lo = 1 << 30, hi = 0;
    for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
      const PageResult r = pageLoop({{0, key}}, ph, tm, 14000);
      t.check(r.on.size() == 1 && r.off.size() == 1 && within(r.on, 0, 0) && r.refused == 0 && r.lastEvent == EV_DOSE_DONE && r.state == G1_IDLE,
              "button %d, phase %d: %u openings, last event %u", key, ph, (unsigned)r.on.size(), r.lastEvent);
      if (r.off.empty()) continue;
      if (r.off[0] - r.on[0] < lo) lo = r.off[0] - r.on[0];
      if (r.off[0] - r.on[0] > hi) hi = r.off[0] - r.on[0];
    }
    sum += keep("%d..%d ms", lo, hi); if (key < 4) sum += ", ";
    for (const Timing& tm : E33_TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
      const PageResult r = pageLoop({{0, key}}, ph, tm, 14000);
      const int tenths = r.seenOn.size() == 1 && r.seenOff.size() == 1 ? (r.seenOff[0] - r.seenOn[0] + 50) / 100 : -1;
      t.check(tenths == E33_TENTHS[key - 1], "button %d, frames every %d ms, phase %d: the dashboard reports %d.%d s, expected %d.%d",
              key, tm.period, ph, tenths / 10, tenths % 10, E33_TENTHS[key - 1] / 10, E33_TENTHS[key - 1] % 10);
    }
  }
  t.finishPlain(("EV1 open " + sum + " (400 runs); reported as on the real board in 400 more").c_str());
}

static void test_page_button5() {
  Test t(R, "PAGE-B5", "button 5 twice from today's Interactive page: on, then off, with flow pulses all the way");
  for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
    const PageResult r = pageLoop({{0, 5}, {10000, 5}}, ph, tm, 14000);
    t.check(r.on.size() == 1 && r.off.size() == 1 && within(r.on, 0, 0) && within(r.off, 0, 10000) && r.lastEvent == EV_STOP_B5 && r.refused == 0,
            "phase %d: %u openings, last event %u", ph, (unsigned)r.on.size(), r.lastEvent);
    t.check(r.pulses >= (10000 - 700) / 54, "phase %d: only %d pulses", ph, r.pulses);
  }
  t.finishPlain("closed within 25 ms of the second press, 100 runs");
}

// Button 5 during a dose, from the page: the flow must not stop at the first press. A second press within 1.5 s is held back.
static void test_page_button5_in_dose() {
  Test t(R, "PAGE-B+5", "button 5 during buttons 1-4 from today's Interactive page: first press keeps the water on, second press stops it");
  for (int key = 1; key <= 4; key++) for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
    const PageResult r = pageLoop({{0, key}, {1600, 5}, {15000, 5}}, ph, tm, 18000);
    t.check(r.on.size() == 1 && r.off.size() == 1 && within(r.off, 0, 15000) && r.lastEvent == EV_STOP_B5 && r.refused == 0,
            "button %d, phase %d: %u openings, last event %u, %d refused", key, ph, (unsigned)r.on.size(), r.lastEvent, r.refused);
    t.check(r.pulses >= (15000 - 700) / 54, "button %d, phase %d: only %d pulses", key, ph, r.pulses);
    const PageResult q = pageLoop({{0, key}, {1600, 5}, {2600, 5}, {4000, 5}}, ph, tm, 8000);
    t.check(q.refused == 1 && q.on.size() == 1 && within(q.off, 0, 4000), "button %d, phase %d, quick press: %d refused, %u closings", key, ph, q.refused, (unsigned)q.off.size());
  }
  t.finishPlain("800 runs; a press 1.0 s after the first is held back by the page, the next one stops the water");
}

static void test_page_same_button() {
  Test t(R, "PAGE-again", "the same button again from today's Interactive page stops the coffee (P17), and a third press starts a new one");
  for (int key = 1; key <= 4; key++) for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
    const PageResult r = pageLoop({{0, key}, {2500, key}, {6000, key}}, ph, tm, 20000);
    t.check(r.on.size() == 2 && r.off.size() == 2 && within(r.off, 0, 2500) && within(r.on, 1, 6000) && r.refused == 0 && r.lastEvent == EV_DOSE_DONE,
            "button %d, phase %d: %u openings, last event %u", key, ph, (unsigned)r.on.size(), r.lastEvent);
    t.check(r.off.size() == 2 && r.off[1] - r.on[1] >= 54 * (DOSE_N[key - 1] - 1), "button %d, phase %d: the new dose is short", key, ph);
  }
  t.finishPlain("400 runs");
}

int main() {
  printf("Aurelia emulator host replay -- BC-2 r3 (BC-1 r1.1 + keys 1-5 + hot water), SIG-1 r4 (tolerance: edge in [nominal, nominal+2] ms)\n");
  printf("Controller: EmulatorController.cpp (same source as the sketch). Inputs: development sequences only.\n\n");

  // X-A
  test_XA(150, "X-A", "nominal G1 B1 dose, 150 pulses (placeholder P07)", true);
  test_XA(50, "X-A.50", "same, P07 = 50 (ends after the doser window, 3048)", false);
  test_XA(95, "X-A.95", "same, P07 = 95 (5478)", false);
  test_XA_first_pulse(50);
  test_XA_first_pulse(1500);
  test_XA_first_pulse(2900);
  // X-B
  test_XB(); test_XB_stop(); test_XB_count();
  // X-C: dashboard Stop mid-dose, and EARLIER (changed input)
  test_XC(5000, 86, "X-C", "P15 = STOP: S02 Stop at 5000");
  test_XC(3500, 150, "X-C.early", "P15 = STOP, CHANGED INPUT: Stop pressed earlier (3500)");
  test_XC(1200, 150, "X-C.early2", "P15 = STOP, CHANGED INPUT: Stop pressed during the doser window (1200)");
  test_XC_ignore();
  test_XC_gated(5000, "X-C.loop5");
  test_XC_gated(2500, "X-C.loop25");
  // X-D
  test_XD1(); test_XD2(); test_XD3(); test_XD4();
  test_XD5(50, 3048, "X-D5.50"); test_XD5(56, 3372, "X-D5.56"); test_XD5(95, 0, "X-D5.95"); test_XD5(150, 0, "X-D5.150");
  test_XD6(1, true, "X-D6.P09=1"); test_XD6(2, false, "X-D6.P09=2");
  // X-E
  test_XE1(false); test_XE1(true); test_XE2(); test_XE3(false); test_XE3(true);
  // X-F
  test_XF1(); test_XF2(); test_XF3(); test_XF3b(); test_XF4(); test_reset_mid_dose();
  // X-G, X-H, X-I
  test_XG1(false); test_XG1(true); test_XG2(); test_XG3(false); test_XG3(true); test_XG4(); test_XG5();
  test_XH(true); test_XH(false);
  test_XI1(0); test_XI1(1); test_XI1(2);
  test_XI2(1); test_XI2(100); test_XI2(252); test_XI2(300); test_XI2(600); test_XI2_ignore();
  // wrap safety
  test_wrap_XA(); test_wrap_XB(); test_wrap_D4(); test_wrap_boot();
  // conditioning and units
  test_debounce(); test_lp_filter(); test_window_order(); test_key_hold(); test_filter_units(); test_ring_and_ntc(); test_invariant();

  // BC-2 r1: keys 1-5
  for (int k = 1; k <= 4; k++) test_K_dose(k);
  for (int k = 1; k <= 4; k++) test_K_half_rate(k);
  test_K_30cc();
  test_K5(2000); test_K5(10000); test_K5(40000); test_K5_toggle();
  test_K5_after_cutoff(0); test_K5_after_cutoff(1); test_K5_after_cutoff(2);
  for (int k = 1; k <= 4; k++) { test_K_early_stop(k, k); test_K_early_stop(k, 5); }
  test_K_other_key(false); test_K_other_key(true); test_K_dose_key_in_cont(); test_K_ties(); test_K_no_flow(); test_K_sequence();
  test_key_scan();
  for (int k = 1; k <= 5; k++) test_loop_button(k);
  test_loop_limits(); test_loop_hazard();

  // BC-2 r2: hot water
  test_HW_default();
  test_HW_time(9); test_HW_time(1); test_HW_time(30); test_HW_time(120);
  test_HW_second_press(2000, false); test_HW_second_press(6000, false); test_HW_second_press(2000, true);
  test_HW_again();
  test_HW_with_dose(500); test_HW_with_dose(4000); test_HW_with_key5(); test_HW_same_tick(2); test_HW_same_tick(5);
  test_HW_refill(); test_HW_halt(); test_HW_boot(); test_HW_held(false); test_HW_held(true); test_HW_group1_error(); test_HW_wrap();
  test_loop_hot_water(1); test_loop_hot_water(9); test_loop_hot_water(120);
  test_loop_hot_water_stop(); test_loop_hot_water_unsensed(); test_loop_hot_water_with_dose();

  // BC-2 r3: button 5 during a dose, and the dashboard of 28 December
  for (int k = 1; k <= 4; k++)
    test_B5_in_dose(k, 2500, 15000, keep("K%d+B5", k), keep("button 5 during a button %d dose keeps the water on, the next press stops it", k));
  test_B5_in_dose(3, 1600, 4000, "K3+B5.4s", "CHANGED INPUT: second press at 4 s, before the dose would have ended");
  test_B5_in_dose(3, 5000, 30000, "K3+B5.30s", "CHANGED INPUT: first press at 5 s, second press at 30 s");
  test_B5_in_dose(3, 1600, 92800, "K3+B5.28D", "as on the real board on 28 December: button 5 at 1.6 s, water on until 92.8 s (second press assumed)");
  test_B5_dose_end(); test_B5_dose_cutoff(); test_B5_dose_no_flow(); test_B5_dose_then_dose_key(); test_B5_dose_3ms();
  test_B5_dose_level(); test_B5_dose_hot_water(); test_B5_dose_wrap();
  test_page_dose(); test_page_button5(); test_page_button5_in_dose(); test_page_same_button();

  printf("\n%d tests, %d failed -> %s\n", R.total, R.failed, R.failed ? "FAIL" : "PASS");
  return R.failed ? 1 : 0;
}
