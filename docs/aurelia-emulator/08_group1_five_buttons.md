# Emulator: all five Group 1 buttons

**BC-2 r1, SIG-1 r3, sketch fw6** · 26 December 2026

The [emulator sketch](../../other-projects/aurelia_emulator/aurelia_emulator.ino) now answers all five Group 1 buttons. This page lists what changed from the November version, which knew only buttons 1 and 5. The [behavior contract](03_behavior_contract.md) (BC-1 r1.1), [signal table](05_signal_table.md) (SIG-1 r2.1) and [wiring schedule](06_two_arduino_wiring.md) still apply to everything not mentioned here.

**Status:** compiled for the Uno and tested in software. Not yet uploaded or run on the bench.

## 1. What each button does

| Button | Dashboard label | Emulator behavior |
|---|---|---|
| 1, 2, 3, 4 | Single, Double, Long, Manual | EV1 and PM turn on. They turn off when the button's own programmed dose is reached. |
| 5 | Stop | When idle, EV1 and PM turn on and stay on. The next press turns them off. If nobody presses it, the emulator cuts the water off after 120 s. During a dose, it stops the dose. |

The dashboard labels for buttons 4 and 5 do not match the machine: button 4 is a programmed dose and button 5 is the manual button.

| Rule | Value | Basis |
|---|---|---|
| Buttons 1-4 stop by themselves at the volume set on the screen | See section 2 | User report on the real board, 26 December 2026 |
| Button 5 starts the water, the next press stops it, the next starts it again (P16, P30) | On / off / on | Same user report, for presses before the 120 s cut-off |
| Pressing the same dose button again stops its dose (P17) | Stop | Proposed. The manual describes this only while programming a dose. The dashboard's Interactive page can test it on the real board since 28 December 2026. |
| Pressing a different dose button during a dose (P32) | Ignored | Proposed. Not observed. |
| Button 5 left running (P12) | Cut-off at 120 s | User report on the real board, 26 December 2026 |
| Button 5 pressed after its own cut-off (P33) | Clears the error and starts the water again | The user believes the real board does this. Not observed yet. To change it, set `P33_KEY5_RESTARTS_AFTER_OWN_CUTOFF` to `false`. |
| Buttons 1-4 pressed after that cut-off | Only clear the error | Proposed. The manual says this for doses. |
| Buttons 1 and 5 at the same instant (P18) | Only button 5 acts | Proposed. Other pairs are read a few milliseconds apart and act in that order, so the result can vary. Press one button at a time. |
| No flow pulses: error at 3 s, cut-off at 120 s, next press only clears the error | As BC-1 | Manual text. The same rules now cover buttons 1-4. |

## 2. Doses

The doses are set in the Uno sketch, on this line of [EmulatorConfig.h](../../other-projects/aurelia_emulator/EmulatorConfig.h). To change one, edit the line and upload again:

```cpp
const uint16_t P07_DOSE_CC_G1[4] = {30, 50, 70, 90};   // buttons 1, 2, 3, 4 in cc
```

| Button | Dose | Pulses | Flow time at 18.5 Hz |
|---|---|---|---|
| 1 | 30 cc | 56 | 3.0 s |
| 2 | 50 cc | 93 | 5.0 s |
| 3 | 70 cc | 130 | 7.0 s |
| 4 | 90 cc | 167 | 9.0 s |

The user set these volumes and times on 26 December 2026. Pulses are `cc x 1.85`. The 1.85 comes from 30 cc taking 3 s, with the Mega sending 18.5 pulses per second. To improve it, run one dose on the real board, multiply the measured flow time in seconds by 18.52, divide by the programmed cc, and set `P07_PULSES_PER_100CC` to 100 times the result.

The dose counts pulses, not time. At half the flow rate the same dose takes about twice as long.

## 3. Wiring to add

Buttons 1-4 all close to the same line (BTN20 pin 5), so the Uno must check their common wires one at a time. That needs three more wires and three 150 ohm resistors. The [breadboard drawing](06b_ea_breadboard_layout.svg) ([PNG](06b_ea_breadboard_layout.png)) shows them on rows 5, 9 and 13. The [full wiring drawing](06_two_arduino_wiring.svg) ([PNG](06_two_arduino_wiring.png)) and the [schedule](06_two_arduino_wiring.md) include them too. The [photo version](06c_photo_wiring.png) shows the same circuit with real part photos ([credits and limits](06c_photo_wiring.md)). Nothing already wired has to move.

| Signal | Uno pin | Breadboard | Relay screw | Former Aurelia pin | Button |
|---|---|---|---|---|---|
| S11 | A2 | a5, 150 ohm e5-f5, h5 (TB-E10) | COM5 | BTN20 pin 12 | 2 |
| S12 | A3 | a9, 150 ohm e9-f9, h9 (TB-E11) | COM6 | BTN20 pin 3 | 3 |
| S13 | A4 | a13, 150 ohm e13-f13, h13 (TB-E12) | COM7 | BTN20 pin 2 | 4 |
| Line 5 (existing) | D4 | row 7 (TB-E2) | NO4, joined to NO5, NO6 and NO7 | BTN20 pin 5 | 1-4 |

All levels are relative to the Uno GND (GND-E). A common is LOW for about 0.5 ms in turn and high impedance otherwise. It is never driven HIGH. Terminals follow the [wiring map](../aurelia-hil/20_current_wiring_map.md), IN4 to IN8.

Changes to the November documents:
- **D7 is no longer steadily LOW.** It takes its turn with A2-A4. In bring-up steps B2 and B3, judge the press by the emulator log. Skip the steady `D7 <= 0.1 V` and `TB-E1 <= 0.1 V` readings.
- **BTN20 pins 2, 3 and 12 are now used.** Schedule row Z01 still applies to pins 13, 16, 17 and 18.

## 4. Bench check

The real Aurelia stays unplugged from the emulator wiring, and the detector SO leads stay lifted from the Mega ([schedule](06_two_arduino_wiring.md), section 2.6).

1. **Power off, meter on ohms.** With all relays off, NO4, NO5, NO6 and NO7 read 1 ohm or less to each other. COM4, COM5, COM6 and COM7 read open to each other. If the NO screws are open, link them. If two COM screws are joined, separate them before powering up.
2. **Upload** `other-projects/aurelia_emulator` to the **Uno** (board "Arduino Uno"). Check the COM port first: the Mega keeps `hil_firmware`.
3. **Open the Uno serial monitor at 115200.** The banner shows `EMU-G1K5 fw6` and the four doses. After 2 s it prints `RUN`.
4. **In the dashboard,** set the level to full and the temperature to hot, and wait until PM and EVL are off.
5. **Press buttons 1, 2, 3 and 4,** one at a time. Each press prints `KEY k=B<n> act=START`, and each dose ends with `DOSE_DONE k=B<n>` and the pulse count from section 2. EV1 and PM turn off on the dashboard.
   - A different `k` number: two COM leads are swapped.
   - No `KEY` line: check that button's COM lead and resistor.
   - `DOSER_ERR`: the press works but flow pulses do not reach D2.
6. **Press button 5.** The log prints `act=START_CONT` and the water stays on. Press it again after about 10 s: the log prints `STOP_B5` and both outputs turn off.

Success is steps 5 and 6 passing three times in a row for every button.

## 5. Dashboard limit for buttons 2 and 3

> **No longer applies, 28 December 2026.** The board now ends buttons 1-4 on the Interactive page, and the dashboard does not send a Stop by itself there.

The dashboard sends its own Stop (button 5) 8 s into button 2 and 12 s into button 3. This matters on the real board too, because button 5 starts the water when the group is idle.

**The current doses are inside the limits** (button 2 at 50 cc, button 3 at 70 cc), so the dashboard needs no change at normal flow. At half the flow rate they take 10 s and 14 s, and the dashboard would stop them early.

| Programmed volume | Result in the software model |
|---|---|
| Button 2 up to 70 cc, button 3 up to 110 cc | The dose finishes first and the dashboard sends nothing |
| Button 2 at 100 cc | The dashboard cuts the dose at 8 s |
| Button 2 at 76-80 cc, button 3 at 115-120 cc | The Stop can land just after the dose ends and start the water again. This happened in 5 to 80 of 100 runs, depending on the dose. |

The lasting fix is to let the board end buttons 2, 3 and 4, as button 1 already does in [brewControl.js](../../hil-dashboard/src/domain/brewControl.js). The dashboard has not been changed.

## 6. Tests

```bash
bash other-projects/aurelia_emulator/test/run_host_tests.sh
CLI="<Arduino IDE>/resources/app/lib/backend/resources/arduino-cli.exe"
"$CLI" compile --clean --fqbn arduino:avr:uno --warnings all --build-path tmp/aurelia-emulator-build/uno other-projects/aurelia_emulator
```

Run both from the repository root. Results on 26 December 2026: **104 tests, 0 failed**. The 66 November cases are kept, and 38 are new. The Uno build uses 12 450 bytes of flash (38 %) and 695 bytes of RAM (33 %), with no warning from the project's own files. The Mega 2560 build also compiles.

The tests run the same controller and key decoder as the sketch. The pin reading, interrupt and serial code in the `.ino` file is compiled but not run by the tests. The `LOOP` cases use a model of the dashboard and Mega timing, not those programs.

| Behavior | Evidence | Software test | Compared with the real board |
|---|---|---|---|
| Buttons 1-4 each stop at their own dose | User report | `K1`-`K4`, `K1.half`-`K4.half`, `K.seq`: pass | Pending: record each button with its programmed cc |
| 30 cc runs for about 3 s | User example, approximate | `K2.30cc`: pass (56 pulses, 2.97 s) | Pending: measured flow time |
| Button 5 stops after 120 s | User report | `X-I1.cap`: pass | Pending: recorded run |
| Button 5 restarts after its own 120 s stop | User belief | `K5.cut.*`, `K1.cut.k5`: pass | Pending: let button 5 reach 120 s, press it once |
| Button 5 on, off, on again | User report | `K5.*`, `LOOP-B5`: pass | Pending: telemetry of one on/off run |
| Same button or button 5 ends a dose | Proposed | `K*.stop*`: pass | Pending: press at about 2.5 s |
| Another dose button is ignored | Proposed | `K.P32`: pass | Pending: press button 4 during button 1 |
| Buttons 2-4 without flow: 3 s error, 120 s cut-off | Manual text | `K3.noflow`: pass | Pending: one no-flow run |
| Five buttons read correctly on shared wires | Wiring map | `UNIT-SCAN`: pass, 32 of 32 combinations | Not applicable |
| All five work with the current dashboard timing | Source code of both programs | `LOOP-B1`-`LOOP-B5`: pass, 100 timings each | Pending: section 4 |
