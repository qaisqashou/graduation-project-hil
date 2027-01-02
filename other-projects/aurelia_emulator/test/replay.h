// replay.h -- host replay harness for the Aurelia emulator controller (BC-1 r1.1 worked examples, BC-2 r3 keys 1-5 and hot water).
// Host-only (uses the STL). Compiles the SAME controller source the sketch uses.
//
// The harness steps a 1 ms test clock. At each tick it sets the raw inputs from timestamped development input
// sequences (key intervals, level-probe dry intervals, pulse trains with optional glitches), feeds S03 edges
// with microsecond timestamps, calls EmulatorController::update(), and records every output edge and EMU-LOG
// record. Nothing here contains an expected output timeline: expected values are given in the tests, and the
// controller must produce them from the inputs.
//
// Scenario time `s` is in ms. For in-RUN scenarios s = 0 is `pre` ms (default 3000, above P01) after begin().
#pragma once

#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#include <limits.h>
#include <string>
#include <vector>

#define EMU_CONFIG_PORTABLE_ONLY 1
#include "../EmulatorController.h"
#include "../EmulatorConfig.h"

namespace replay {

struct Iv { int a, b; };                                  // [a, b) in scenario ms
struct Train { int t0; int period; int count; bool gated; bool dead; };  // pulse k (1..count) starts at t0 + period*(k-1), PULSE for period/2
struct Forced { int a, b; bool pulse; };                  // force the S03 level in [a, b)

struct OutEdge { int t; int sig; int level; unsigned cause; unsigned n; };  // sig: 0 pm, 1 ev1, 2 evl, 3 evhw
struct LogRec { int t; emu::EmuLogRecord r; };

static const int PM = 0, EV1 = 1, EVL = 2, EVHW = 3, SIG_COUNT = 4;

class Sim {
 public:
  Sim() : p(emu::EmuParams::defaults()), pre(3000), endT(1000), ms0(123456u), us0(7890123u),
          prevOut{false, false, false, false} {
    p.dosePulses[0] = 150;   // the BC-1 worked examples are written for a 150-pulse key 1; BC-2 tests set their own
  }

  emu::EmuParams p;
  int pre, endT;
  uint32_t ms0, us0;                    // clock origin at tick s = -pre
  std::vector<Iv> key[emu::KEY_COUNT], dry;   // key[k-1] = key k closed; S04 DRY (default WET)
  std::vector<Train> trains;
  std::vector<Forced> forced;
  std::vector<int> resets;              // emulator resets at these scenario times (T41)
  bool dryAlways = false;               // S04 DRY for the whole run (boot scenarios)

  emu::EmulatorController ctrl;
  std::vector<OutEdge> edges;
  std::vector<LogRec> logs;

  // clock helpers: make the ms and/or us counter wrap (reach 0) at scenario time `s`
  void wrapMsAt(int s) { ms0 = (uint32_t)(0u - (uint32_t)(s + pre)); }
  void wrapUsAt(int s) { us0 = (uint32_t)(0u - (uint32_t)(s + pre) * 1000u); }

  uint32_t msOf(int s) const { return ms0 + (uint32_t)(s + pre); }
  uint32_t usOf(int s) const { return us0 + (uint32_t)(s + pre) * 1000u; }

  void pulses(int t0, int period, int count, bool gated = false) {
    Train t; t.t0 = t0; t.period = period; t.count = count; t.gated = gated; t.dead = false;
    trains.push_back(t);
  }
  void press(int k, int a, int b) { Iv v = {a, b}; key[k - 1].push_back(v); }
  void press1(int a, int b) { press(1, a, b); }   // S01 = key 1
  void press2(int a, int b) { press(5, a, b); }   // S02 = key 5
  void pressHw(int a, int b) { press(emu::KEY_HW, a, b); }
  void dryIv(int a, int b) { Iv v = {a, b}; dry.push_back(v); }
  void force(int a, int b, bool pulse) { Forced f = {a, b, pulse}; forced.push_back(f); }

  void run() {
    bool prevRaw = false;
    for (int s = -pre; s <= endT; s++) {
      const uint32_t ms = msOf(s), us = usOf(s);
      if (s == -pre) { ctrl.begin(ms, p, &Sim::logCb, this); for (int i = 0; i < SIG_COUNT; i++) prevOut[i] = false; }
      for (size_t i = 0; i < resets.size(); i++)
        if (resets[i] == s) { ctrl.begin(ms, p, &Sim::logCb, this); }
      // Mega model for gated trains: pulses run only while it reads PM AND EV1 (ENV-04)
      for (size_t i = 0; i < trains.size(); i++) {
        Train& t = trains[i];
        if (t.gated && !t.dead && s >= t.t0 && !(ctrl.pm() && ctrl.ev1())) t.dead = true;
      }
      const bool raw = rawPulse(s);
      if (raw != prevRaw) { ctrl.onS03Edge(us, raw); prevRaw = raw; }
      curS_ = s;
      uint8_t keys = 0;
      for (uint8_t k = 1; k <= emu::KEY_COUNT; k++) if (in(key[k - 1], s)) keys |= emu::keyBit(k);
      ctrl.update(ms, us, keys, !(in(dry, s) || dryAlways));
      noteOut(s);
    }
  }

  // ---- queries -------------------------------------------------------------------------------
  std::vector<OutEdge> sigEdges(int sig) const {
    std::vector<OutEdge> v;
    for (size_t i = 0; i < edges.size(); i++) if (edges[i].sig == sig) v.push_back(edges[i]);
    return v;
  }
  int countLog(emu::EmuEvent e) const {
    int c = 0;
    for (size_t i = 0; i < logs.size(); i++) if (logs[i].r.event == e) c++;
    return c;
  }

 private:
  bool prevOut[SIG_COUNT];
  int curS_ = -100000;

  static bool in(const std::vector<Iv>& v, int s) {
    for (size_t i = 0; i < v.size(); i++) if (s >= v[i].a && s < v[i].b) return true;
    return false;
  }
  bool rawPulse(int s) const {
    bool lvl = false;
    for (size_t i = 0; i < trains.size(); i++) {
      const Train& t = trains[i];
      if (t.dead || s < t.t0) continue;
      int rel = s - t.t0, k = rel / t.period;
      if (k < t.count && (rel % t.period) < t.period / 2) lvl = true;
    }
    for (size_t i = 0; i < forced.size(); i++)
      if (s >= forced[i].a && s < forced[i].b) lvl = forced[i].pulse;
    return lvl;
  }
  void noteOut(int s) {
    const bool now[SIG_COUNT] = {ctrl.pm(), ctrl.ev1(), ctrl.evl(), ctrl.evhw()};
    for (int i = 0; i < SIG_COUNT; i++) {
      if (now[i] != prevOut[i]) {
        OutEdge e; e.t = s; e.sig = i; e.level = now[i] ? 1 : 0;
        e.cause = 0; e.n = 0;
        // the OUT record of this tick carries the cause and the pulse count (I3)
        for (size_t j = logs.size(); j > 0; j--) {
          if (logs[j - 1].t != s) break;
          if (logs[j - 1].r.event == emu::EV_OUT) { e.cause = logs[j - 1].r.cause; e.n = logs[j - 1].r.n; break; }
        }
        edges.push_back(e);
        prevOut[i] = now[i];
      }
    }
  }
  static void logCb(void* ctx, const emu::EmuLogRecord& r) {
    Sim* self = (Sim*)ctx;
    LogRec l; l.r = r;
    l.t = (int)(uint32_t)(r.tMs - self->ms0) - self->pre;
    self->logs.push_back(l);
  }
};

// ---- pulses the controller should have accepted by tAccept (independent re-derivation) ------
// Pulse k starts at first + period*k (k = 0..count-1), is counted at start + 2 ms if the line is still PULSE
// then (cutoff = time the line is forced IDLE), and the evaluation at tAccept includes pulses counted at tAccept.
static inline int acceptedBy(int first, int period, int count, int tAccept, int cutoff = INT_MAX) {
  int n = 0;
  for (int k = 0; k < count; k++) {
    int st = first + period * k;
    if (st + 2 <= tAccept && cutoff - st >= 2) n++;
  }
  return n;
}

// ---- tiny test framework -------------------------------------------------------------------
struct Report {
  int total = 0, failed = 0;
};

static inline const char* causeName(unsigned c) {
  switch (c) {
    case emu::CAUSE_C1_DOSE_DONE: return "C1 DOSE_DONE (controller decision, pulse count)";
    case emu::CAUSE_C2_DLV_ERR: return "C2 DLV_ERR (fault, 120 s limit)";
    case emu::CAUSE_C3_DOSER_STOP: return "C3 DOSER_STOP (controller, doser window)";
    case emu::CAUSE_C4_LEVEL_ERR: return "C4 LEVEL_ERR (fault, refill 90 s)";
    case emu::CAUSE_C5_HW_DONE: return "C5 HW_DONE (controller decision, hot-water time)";
    case emu::CAUSE_X1_STOP_B5: return "X1 STOP_B5 (dashboard Stop = S02)";
    case emu::CAUSE_X2_STOP_DOSE_KEY: return "X2 STOP_DOSE_KEY (dose key pressed again)";
    case emu::CAUSE_X3_RESET: return "X3 RESET";
    case emu::CAUSE_X4_STOP_HW: return "X4 STOP_HW (hot-water key pressed again)";
    default: return "none";
  }
}

struct LogExp { int event; int t; int n; int cause; int key; int act; int mode; };  // -1 = any
static inline LogExp L(int event, int t, int n = -1, int cause = -1, int key = -1, int act = -1, int mode = -1) {
  LogExp e = {event, t, n, cause, key, act, mode};
  return e;
}

class Test {
 public:
  Test(Report& r, const char* id, const char* title) : rep_(r), id_(id), title_(title), ok_(true) {}

  void check(bool cond, const char* fmt, ...) {
    if (cond) return;
    char buf[400];
    va_list ap; va_start(ap, fmt); vsnprintf(buf, sizeof buf, fmt, ap); va_end(ap);
    ok_ = false;
    why_ += std::string("\n      - ") + buf;
  }

  // The exact edge list of one output signal. Each edge must fall in [nominal, nominal + tol] ms
  // (BC-1 4.5: "host tests allow +2 ms") and the count must match, so "no change" is checked too.
  void edges(const Sim& s, int sig, const char* name, const std::vector<std::pair<int, int> >& exp, int tol = 2) {
    std::vector<OutEdge> got = s.sigEdges(sig);
    std::string obs;
    for (size_t i = 0; i < got.size(); i++) {
      char b[48]; snprintf(b, sizeof b, "%s%d@%d", i ? " " : "", got[i].level, got[i].t); obs += b;
    }
    bool good = (got.size() == exp.size());
    for (size_t i = 0; good && i < exp.size(); i++)
      good = (got[i].level == exp[i].second) && got[i].t >= exp[i].first && got[i].t <= exp[i].first + tol;
    if (!good) {
      std::string e;
      for (size_t i = 0; i < exp.size(); i++) {
        char b[48]; snprintf(b, sizeof b, "%s%d@%d..%d", i ? " " : "", exp[i].second, exp[i].first, exp[i].first + tol); e += b;
      }
      check(false, "%s edges: expected [%s] observed [%s]", name, e.c_str(), obs.c_str());
    }
  }

  void log(const Sim& s, const LogExp& e, int tol = 2) {
    for (size_t i = 0; i < s.logs.size(); i++) {
      const LogRec& l = s.logs[i];
      if (l.r.event != e.event) continue;
      if (l.t < e.t || l.t > e.t + tol) continue;
      if (e.n >= 0 && l.r.n != e.n) continue;
      if (e.cause >= 0 && l.r.cause != e.cause) continue;
      if (e.key >= 0 && l.r.key != e.key) continue;
      if (e.act >= 0 && l.r.act != e.act) continue;
      if (e.mode >= 0 && l.r.mode != e.mode) continue;
      return;
    }
    // report the closest same-event records
    std::string near;
    for (size_t i = 0; i < s.logs.size(); i++)
      if (s.logs[i].r.event == e.event) {
        char b[64]; snprintf(b, sizeof b, " [t=%d n=%u cause=%u]", s.logs[i].t, s.logs[i].r.n, s.logs[i].r.cause); near += b;
      }
    check(false, "log event %d expected at %d..%d n=%d cause=%d key=%d act=%d mode=%d; same-event records:%s",
          e.event, e.t, e.t + tol, e.n, e.cause, e.key, e.act, e.mode, near.empty() ? " none" : near.c_str());
  }

  void noLog(const Sim& s, emu::EmuEvent ev) { check(s.countLog(ev) == 0, "unexpected log event %d x%d", (int)ev, s.countLog(ev)); }

  // Print PASS / FAIL with the observed end time, cause and pulse count of one valve.
  void finish(const Sim& s, const char* extra = "", int sig = EV1) {
    const char* v = sig == EVHW ? "EVHW" : "EV1";
    std::vector<OutEdge> e = s.sigEdges(sig);
    int on = -1, end = -1; unsigned cause = 0, n = 0;
    for (size_t i = 0; i < e.size(); i++) {
      if (e[i].level == 1 && on < 0) on = e[i].t;
      if (e[i].level == 0) { end = e[i].t; cause = e[i].cause; n = e[i].n; }
    }
    char tail[300];
    if (end >= 0) snprintf(tail, sizeof tail, "%s on=%d end=%d ms cause=%s n=%u", v, on, end, causeName(cause), n);
    else if (on >= 0) snprintf(tail, sizeof tail, "%s on=%d, no %s end in the run", v, on, v);
    else snprintf(tail, sizeof tail, "%s never on", v);
    rep_.total++;
    if (!ok_) rep_.failed++;
    printf("%s  %-9s %s | %s %s%s\n", ok_ ? "PASS" : "FAIL", id_, title_, tail, extra, ok_ ? "" : why_.c_str());
  }

  // For tests with no EV1 delivery to summarise
  void finishPlain(const char* summary) {
    rep_.total++;
    if (!ok_) rep_.failed++;
    printf("%s  %-9s %s | %s%s\n", ok_ ? "PASS" : "FAIL", id_, title_, summary, ok_ ? "" : why_.c_str());
  }

 private:
  Report& rep_;
  const char* id_;
  const char* title_;
  bool ok_;
  std::string why_;
};

}  // namespace replay
