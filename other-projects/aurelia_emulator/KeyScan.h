// KeyScan.h -- decodes the key contacts of Group 1 and of hot water, which share two lines (BC-2 r2, SIG-1 r4).
//
//   scan slot   common driven LOW               line 5 (pin D4)   line 7 (pin D5)
//   0           D7: COM4 (key 1), COM8 (key 5)  key 1             key 5
//   1           A2: COM5 (key 2), COM14 (HW)    key 2             key 6 = hot water
//   2           A3: COM6                        key 3             -
//   3           A4: COM7                        key 4             -
//
// Keys 1-4 all close to line 5, so only one common may be LOW at a time. The others stay high impedance.
// Relay 14 (hot water) goes to BTN20-13 and BTN20-17 on the real board. On the emulator its two wires join rows that
// are already read, so it needs no Uno pin of its own.
// Limit: keys 1, 2, 5 and hot water sit on two commons and two lines. With three of them closed at once, the fourth
// also reads PRESSED. Any one or two keys always read correctly. The Mega closes a relay for 250 ms per press.
// No Arduino.h: the host tests use the same function.
#pragma once

#include <stdint.h>

namespace emu {

static const uint8_t KEY_SLOTS = 4;
static const uint8_t KEY_HW = 6;      // hot water; keys 1-5 are the Group 1 buttons
static const uint8_t KEY_COUNT = 6;

static inline uint8_t keyBit(uint8_t key) { return (uint8_t)(1u << (key - 1)); }  // key 1..6 -> bit 0..5

static inline uint8_t withKey(uint8_t keys, uint8_t key, bool closed) {
  return closed ? (uint8_t)(keys | keyBit(key)) : (uint8_t)(keys & ~keyBit(key));
}

// Returns `keys` with the key(s) of this slot updated. lineXLow = true when the line reads LOW (contact closed).
static inline uint8_t keysAfterSlot(uint8_t keys, uint8_t slot, bool line5Low, bool line7Low) {
  keys = withKey(keys, (uint8_t)(slot + 1), line5Low);
  if (slot == 0) keys = withKey(keys, 5, line7Low);
  if (slot == 1) keys = withKey(keys, KEY_HW, line7Low);
  return keys;
}

}  // namespace emu
