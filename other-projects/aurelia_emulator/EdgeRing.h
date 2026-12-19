// EdgeRing.h -- single-producer (ISR) / single-consumer (loop) ring of S03 edge timestamps.
// Portable (no Arduino.h) so the host replay exercises it. BC-1 P27: the ISR only stores a timestamp and the
// level; millis() does not advance inside an ISR (R16), so the timestamp is a micros() value read by the caller.
//
// Safety rules:
//  * N is a power of two <= 128 so the indices are uint8_t (one-byte loads/stores are atomic on AVR).
//  * Only push() writes head_; only pop()/drainCount() write tail_.
//  * On overflow the NEWEST edge is dropped and an overflow counter increments, so the consumer sees a
//    consistent older prefix; the sketch resynchronises the line level from the pin (see aurelia_emulator.ino).
#pragma once
#include <stdint.h>

namespace emu {

struct Edge {
  uint32_t tUs;
  uint8_t pulse;  // 1 = line LOW (PULSE), 0 = line HIGH (IDLE)
};

template <uint8_t N>
class EdgeRing {
  static_assert(N != 0 && (N & (N - 1)) == 0 && N <= 128, "N must be a power of two <= 128");
 public:
  EdgeRing() : head_(0), tail_(0), overflow_(0) {}
  // producer (ISR)
  void push(uint32_t tUs, uint8_t pulse) {
    uint8_t h = head_;
    uint8_t next = (uint8_t)((h + 1) & (N - 1));
    if (next == tail_) { overflow_++; return; }
    tUs_[h] = tUs;
    pulse_[h] = pulse;
    head_ = next;
  }
  // consumer (loop; call with the ISR disabled or accept that a concurrent push is seen next time)
  bool pop(Edge& out) {
    uint8_t t = tail_;
    if (t == head_) return false;
    out.tUs = tUs_[t];
    out.pulse = pulse_[t];
    tail_ = (uint8_t)((t + 1) & (N - 1));
    return true;
  }
  uint8_t size() const { return (uint8_t)((head_ - tail_) & (N - 1)); }
  uint16_t overflowCount() const { return overflow_; }
 private:
  volatile uint8_t head_;
  volatile uint8_t tail_;
  volatile uint16_t overflow_;
  volatile uint32_t tUs_[N];
  volatile uint8_t pulse_[N];
};

}  // namespace emu
