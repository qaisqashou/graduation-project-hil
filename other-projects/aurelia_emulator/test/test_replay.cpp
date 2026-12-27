// test_replay.cpp -- development replay for the Aurelia emulator controller.
//
// Contract:  BC-2 r1 (docs/aurelia-emulator/08_group1_five_buttons.md) for keys 1-5, on top of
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
// X-C Stop (S02) mid-dose, as the dashboard sends it; and the same with Stop EARLIER.
// A recorded output timeline would end both runs at the same time. The controller must follow the Stop.
// ---------------------------------------------------------------------------------------------
static void test_XC(int stopAt, int count, const char* id, const char* title) {
  Test t(R, id, title);
  Sim s;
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
  char title[100]; snprintf(title, sizeof title, "closed loop: pulses gated on PM AND EV1, Stop at %d", stopAt);
  static char keep[4][100]; static int k = 0; snprintf(keep[k % 4], 100, "%s", title);
  Test t(R, id, keep[k % 4]); k++;
  Sim s;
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
  Test t(R, "X-G2", "S01 closes at 0, S02 at 3: time-ordered, 3 ms EV1 pulse (STOP_B5 n=0)");
  Sim s;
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
  Test t(R, "INV-I1", "PM = EV1 OR EVL at every tick across a mixed run");
  Sim s;
  s.dryIv(500, 20000);
  s.press1(2000, 2250);
  s.pulses(2400, 54, 150);
  s.press2(12000, 12250);
  s.press2(15000, 15250);
  s.press1(30000, 30250);
  s.endT = 40000;
  // run manually so every tick can be inspected
  bool bad = false;
  Sim& r = s;
  r.run();
  // re-derive per-tick states from the edge lists
  bool pm = false, e1 = false, el = false; size_t i = 0;
  std::vector<OutEdge> all = r.edges;
  for (int tick = -r.pre; tick <= r.endT; tick++) {
    while (i < all.size() && all[i].t == tick) {
      if (all[i].sig == PM) pm = all[i].level; else if (all[i].sig == EV1) e1 = all[i].level; else el = all[i].level;
      i++;
    }
    if (pm != (e1 || el)) { bad = true; t.check(false, "I1 violated at %d (pm=%d ev1=%d evl=%d)", tick, pm, e1, el); break; }
  }
  t.check(!bad, "I1");
  t.finishPlain("no tick with a lone pump");
}

// =============================================================================================
// BC-2 r1: Group 1 keys 1-5 (docs/aurelia-emulator/08_group1_five_buttons.md)
// =============================================================================================
static const int DOSE_N[4] = {56, 93, 130, 167};   // 30 / 50 / 70 / 90 cc at 1.85 pulses per cc, worked out by hand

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
  s.endT = 20000;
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

// Early stop of every dose: the same key again, or key 5.
static void test_K_early_stop(int key, int stopKey) {
  Test t(R, keep("K%d.stop%d", key, stopKey), keep("button %d dose stopped early by button %d", key, stopKey));
  Sim s; useDefaultDoses(s);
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

// ---- the BTN20 contact matrix ----------------------------------------------------------------
// Electrical model: a line reads LOW when closed contacts connect it (directly or through another key) to the one
// common that is driven LOW. Nets 0..3 = commons in slot order, 4 = line 5, 5 = line 7.
static uint8_t scanSlot(uint8_t mask, uint8_t slot, uint8_t closed) {
  static const uint8_t COM[5] = {0, 1, 2, 3, 0}, LINE[5] = {4, 4, 4, 4, 5};   // keys 1..5, 20_current_wiring_map.md IN4-IN8
  uint8_t low = (uint8_t)(1u << slot);
  for (int pass = 0; pass < 6; pass++)
    for (int k = 0; k < 5; k++)
      if (closed & (1u << k)) {
        const uint8_t pair = (uint8_t)((1u << COM[k]) | (1u << LINE[k]));
        if (low & pair) low |= pair;
      }
  return keysAfterSlot(mask, slot, (low & (1u << 4)) != 0, (low & (1u << 5)) != 0);
}

static void test_key_scan() {
  Test t(R, "UNIT-SCAN", "key scan reads all 32 contact combinations correctly on the shared lines");
  uint8_t mask = 0;
  for (int closed = 0; closed < 32; closed++) {
    for (uint8_t slot = 0; slot < KEY_SLOTS; slot++) mask = scanSlot(mask, slot, (uint8_t)closed);
    t.check(mask == closed, "contacts 0x%02x read as 0x%02x", closed, mask);
  }
  t.finishPlain("32 of 32 combinations, no ghost key");
}

// ---- closed loop with the CURRENT dashboard and Mega (model written from brewControl.js, HilContext.jsx,
//      hil_firmware.ino and FlowPulse.h; it is a model, not those programs) -------------------------
struct LoopResult { int onAt, offAt, edges; bool dashStop; unsigned stopEvent; G1State state; };
static void loopLog(void* ctx, const EmuLogRecord& r) {
  unsigned* ev = (unsigned*)ctx;
  if (r.event == EV_DOSE_DONE || r.event == EV_STOP_B5 || r.event == EV_STOP_DOSE_KEY || r.event == EV_DLV_ERR || r.event == EV_LEVEL_ERR) *ev = r.event;
}
// Telemetry timing varies: the Mega sends every 500 ms or a little later (one loop pass late each time), and the
// dashboard sees it after a serial/browser delay. An exact 500 ms would stay locked to the 8 s timer and hide races.
struct Timing { int period, latency; };
static const Timing TIMINGS[] = {{500, 0}, {500, 30}, {507, 0}, {507, 30}, {503, 80}};
static LoopResult dashboardLoop(int key, uint16_t cc, int telemetryPhase, int secondPressAt, int endT, Timing tm = TIMINGS[0]) {
  LoopResult r = {-1, -1, 0, false, 0, G1_IDLE};
  EmuParams p = EmuParams::defaults();
  if (cc) p.dosePulses[key - 1] = emu_cfg::dosePulsesFromCc(cc);
  EmulatorController c;
  c.begin(0, p, &loopLog, &r.stopEvent);
  const int T0 = 3000;                             // the button is pressed 3 s after start-up
  int closeUntil[5] = {0, 0, 0, 0, 0};             // Mega: each press closes its relay for 250 ms
  bool flowOn = false, running = false, high = false; int flowReq = 0, lastEdge = 0;   // FlowPulse, Brew mode
  bool tEv1 = false, tPm = false, sEv1 = false, sPm = false;   // telemetry seen by the dashboard / sent by the Mega
  int seenAt = -1;
  enum { NONE, WAITING, FLOWING, STOPPING } phase = NONE;
  int flowStart = 0, lastKeep = -100000;
  uint8_t mask = 0; bool ev1 = false;
  const int timedMs = key == 2 ? 8000 : (key == 3 ? 12000 : 0);   // GROUP_BUTTONS: buttons 2 and 3 are 'timed'
  for (int ms = 0; ms <= T0 + endT; ms++) {
    if (ms == T0) { closeUntil[key - 1] = ms + 250; if (key != 5) phase = WAITING; }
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
    for (int k = 0; k < 5; k++) if (ms < closeUntil[k]) closed |= (uint8_t)(1u << k);
    mask = scanSlot(mask, (uint8_t)(ms % KEY_SLOTS), closed);
    c.update((uint32_t)ms, (uint32_t)ms * 1000u, mask, true);
    if (c.ev1() != ev1) { ev1 = c.ev1(); r.edges++; if (ev1) { if (r.onAt < 0) r.onAt = ms - T0; } else r.offAt = ms - T0; }
  }
  r.state = c.g1();
  return r;
}

static void test_loop_button(int key) {
  Test t(R, keep("LOOP-B%d", key), keep("button %d through the current dashboard and Mega timing", key));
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
  Test t(R, "LOOP-LIM", "button 2 up to 70 cc and button 3 up to 110 cc finish before the dashboard's timed Stop");
  for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) {
    const LoopResult a = dashboardLoop(2, 70, ph, 0, 20000, tm), b = dashboardLoop(3, 110, ph, 0, 20000, tm);
    t.check(!a.dashStop && a.edges == 2 && a.stopEvent == EV_DOSE_DONE, "button 2, phase %d", ph);
    t.check(!b.dashStop && b.edges == 2 && b.stopEvent == EV_DOSE_DONE, "button 3, phase %d", ph);
  }
  t.finishPlain("no dashboard Stop in 200 runs");
}

// Above the limit the dashboard interferes: it cuts a long dose, or its Stop lands on an idle group and starts water.
static void test_loop_hazard() {
  Test t(R, "LOOP-HAZ", "above the limits: the dashboard cuts 100 cc short, or its Stop lands after the dose and restarts the water");
  const LoopResult cut = dashboardLoop(2, 100, 0, 0, 20000);
  t.check(cut.dashStop && cut.stopEvent == EV_STOP_B5, "100 cc: event %u", cut.stopEvent);
  int restarted = 0;
  for (int key = 2; key <= 3; key++) for (uint16_t cc = (key == 2 ? 71 : 111); cc <= (key == 2 ? 85 : 125); cc++) {
    int c = 0;
    for (const Timing& tm : TIMINGS) for (int ph = 0; ph < 500; ph += 25) if (dashboardLoop(key, cc, ph, 0, 20000, tm).state == G1_CONT) c++;
    if (c) printf("      LOOP-HAZ detail: button %d at %u cc restarted the water in %d of 100 runs\n", key, (unsigned)cc, c);
    restarted += c;
  }
  t.check(restarted > 0, "no restart seen");
  t.finishPlain("100 cc cut at 8 s; restarts listed above");
}

int main() {
  printf("Aurelia emulator host replay -- BC-2 r1 (BC-1 r1.1 + keys 1-5), SIG-1 r3 (tolerance: edge in [nominal, nominal+2] ms)\n");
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
  test_XC(5000, 86, "X-C", "S02 Stop at 5000 as the dashboard sends it");
  test_XC(3500, 150, "X-C.early", "CHANGED INPUT: Stop pressed earlier (3500)");
  test_XC(1200, 150, "X-C.early2", "CHANGED INPUT: Stop pressed during the doser window (1200)");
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

  printf("\n%d tests, %d failed -> %s\n", R.total, R.failed, R.failed ? "FAIL" : "PASS");
  return R.failed ? 1 : 0;
}
