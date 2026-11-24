#pragma once

#include <Arduino.h>

// Each PC817 has its own clock. A keepalive can extend an armed channel,
// but only an explicit command can start or re-arm it.
class FlowPulse {
public:
  enum Mode { Off, Brew, Meter };
  explicit FlowPulse(uint8_t pin) : pin(pin) {}

  void select(Mode next, unsigned long now) {
    if (next != mode || next == Off) {
      digitalWrite(pin, LOW);
      running = high = false;
      mode = next;
    }
    requestedAt = now;
  }

  void keepAlive(unsigned long now) {
    if (mode == Brew && now - requestedAt < HOST_TIMEOUT_MS) requestedAt = now;
  }

  void update(unsigned long now, bool waterPathOn) {
    if (mode == Off) return;
    if ((mode == Meter && now - requestedAt >= 12000UL) ||
        (mode == Brew && (now - requestedAt >= HOST_TIMEOUT_MS || (running && !waterPathOn)))) {
      select(Off, now);
      return;
    }
    if (mode == Brew && !waterPathOn) return;

    if (!running) {
      running = high = true;
      lastEdge = now;
      digitalWrite(pin, HIGH);
      return;
    }
    const unsigned long elapsed = now - lastEdge;
    if (elapsed >= halfPeriod()) {
      const unsigned long steps = elapsed / halfPeriod();
      lastEdge += steps * halfPeriod();
      if (steps & 1) {
        high = !high;
        digitalWrite(pin, high ? HIGH : LOW);
      }
    }
  }

  float frequency() const { return running ? 500.0f / halfPeriod() : 0.0f; }
  const char* modeName() const {
    if (mode == Brew) return "good";
    if (mode == Meter) return "meter_test";
    return "no_flow";
  }

private:
  static const unsigned long HOST_TIMEOUT_MS = 3000;
  unsigned int halfPeriod() const { return mode == Meter ? 2000 : 27; }
  const uint8_t pin;
  Mode mode = Off;
  bool running = false;
  bool high = false;
  unsigned long lastEdge = 0;
  unsigned long requestedAt = 0;
};
