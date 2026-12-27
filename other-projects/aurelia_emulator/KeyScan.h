// KeyScan.h -- decodes the Group 1 key contacts, which share lines on BTN20 (BC-2 r1, SIG-1 r3).
//
//   scan slot   common driven LOW        line 5 (pin D4)   line 7 (pin D5)
//   0           BTN20-1  (COM4, COM8)    key 1             key 5
//   1           BTN20-12 (COM5)          key 2             -
//   2           BTN20-3  (COM6)          key 3             -
//   3           BTN20-2  (COM7)          key 4             -
//
// Keys 1-4 all close to line 5, so only one common may be LOW at a time. The others stay high impedance.
// No Arduino.h: the host tests use the same function.
#pragma once

#include <stdint.h>

namespace emu {

static const uint8_t KEY_SLOTS = 4;

static inline uint8_t keyBit(uint8_t key) { return (uint8_t)(1u << (key - 1)); }  // key 1..5 -> bit 0..4

// Returns `keys` with the key(s) of this slot updated. lineXLow = true when the line reads LOW (contact closed).
static inline uint8_t keysAfterSlot(uint8_t keys, uint8_t slot, bool line5Low, bool line7Low) {
  const uint8_t k = keyBit((uint8_t)(slot + 1));
  keys = line5Low ? (uint8_t)(keys | k) : (uint8_t)(keys & ~k);
  if (slot == 0) keys = line7Low ? (uint8_t)(keys | keyBit(5)) : (uint8_t)(keys & ~keyBit(5));
  return keys;
}

}  // namespace emu
