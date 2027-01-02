# Emulator: five Group 1 buttons and hot water

**BC-2 r3, SIG-1 r4, sketch fw9** · buttons 26 December 2026; hot water, button 5 during a dose and the dose times 28 December 2026

The [emulator sketch](../../other-projects/aurelia_emulator/aurelia_emulator.ino) now answers all five Group 1 buttons and the hot-water key ✱. This page lists what changed from the November version, which knew only buttons 1 and 5. The [behavior contract](03_behavior_contract.md) (BC-1 r1.1), [signal table](05_signal_table.md) (SIG-1 r4) and [wiring schedule](06_two_arduino_wiring.md) still apply to everything not mentioned here.

**Status:** compiled for the Uno and tested in software. Not yet uploaded or run on the bench.

## 1. What each button does

| Button | Dashboard label | Emulator behavior |
|---|---|---|
| 1, 2, 3, 4 | Single, Double, Long, Too long | EV1 and PM turn on. They turn off when the button's own programmed dose is reached. |
| 5 | Stop | When idle, EV1 and PM turn on and stay on. The next press turns them off. During a dose, the first press keeps the water on after the dose, and the next press turns it off. If nobody presses again, the emulator cuts the water off 120 s after it started. |
| Hot water | ✱ | EVHW and PM turn on for the set time (section 2), then turn off. A second press turns them off early. |

The dashboard calls button 5 "Stop", but it is the manual button: it also starts the water.

| Rule | Value | Basis |
|---|---|---|
| Buttons 1-4 stop by themselves at the volume set on the screen | See section 2 | User report on the real board, 26 December 2026 |
| Button 5 starts the water, the next press stops it, the next starts it again (P16, P30) | On / off / on | Same user report, for presses before the 120 s cut-off. On 28 December EV1 closed 0.5 s after the second press ([E33](01_evidence.md#3-evidence-table)). |
| Button 5 during a dose (P15) | The first press drops the dose and keeps the water on. The next press stops it. | User report on the real board, 28 December 2026 (E32). One run agrees on the first press: EV1 stayed open long after the dose should have ended (E31). |
| Pressing the same dose button again stops its dose (P17) | Stop | The user chose this for the dashboard on 28 December 2026. Not tested on the real board yet. The manual describes it only while programming a dose. |
| Pressing a different dose button during a dose (P32) | Ignored | Proposed. Not observed. |
| Button 5 left running (P12) | Cut-off at 120 s | User report on the real board, 26 December 2026. If it was pressed during a dose, the 120 s count from the start of that dose (proposed). |
| Button 5 pressed after its own cut-off (P33) | Clears the error and starts the water again | The user believes the real board does this. Not observed yet. To change it, set `P33_KEY5_RESTARTS_AFTER_OWN_CUTOFF` to `false`. |
| Buttons 1-4 pressed after that cut-off | Only clear the error | Proposed. The manual says this for doses. |
| Buttons 1 and 5 at the same instant (P18) | Only button 5 acts | Proposed. Other pairs are read a few milliseconds apart and act in that order, so the result can vary. Press one button at a time. |
| No flow pulses: error at 3 s, cut-off at 120 s, next press only clears the error | As BC-1 | Manual text. The same rules now cover buttons 1-4. |
| Hot water stops by itself after its set time (P34) | 9 s | Chosen by the user, 28 December 2026. The manual says it runs "for as long as the set time indicates". The real board has its own time, see section 2. |
| Pressing ✱ again stops hot water early (P35) | Stop | Chosen by the user, 28 December 2026. The manuals of two related models say so, and one run on the real board agrees: EVHW closed 0.2 s after the second press (E33). |
| Hot water during a coffee | Both run, and the dose does not change | Manual: "Hot water can be delivered at the same time as coffee". |
| Hot water needs the pump | PM is on whenever EV1, EVL or EVHW is on | Measured on the real board: PM and EVHW were both on during hot water. |
| ✱ while a Group 1 error is showing | Hot water runs and the error stays | Proposed. |
| Refill time-out (level error) | Stops hot water too, and ✱ does nothing until a restart | Manual: the level error stops all functions. |

## 2. Doses

The doses are set in the Uno sketch, on this line of [EmulatorConfig.h](../../other-projects/aurelia_emulator/EmulatorConfig.h). To change one, edit the line and upload again:

```cpp
const uint16_t P07_DOSE_CC_G1[4] = {42, 67, 87, 107};   // buttons 1, 2, 3, 4 in cc
```

| Button | Dose in the sketch | Pulses | EV1 open, emulator in the software model | Dashboard reports, emulator in the software model | Dashboard reported, real board on 28 December |
|---|---|---|---|---|---|
| 1 | 42 cc | 78 | 4.2 to 4.8 s | 4.5 s | 4.5 s |
| 2 | 67 cc | 124 | 6.7 to 7.3 s | 7.0 s | 7.0 s |
| 3 | 87 cc | 161 | 8.7 to 9.3 s | 9.0 s | 9.0 s |
| 4 | 107 cc | 198 | 10.7 to 11.3 s | 11.0 s | 11.0 s |

**The emulator now pours as long as the real board did on 28 December 2026,** as the user asked. The times are one run per button from the dashboard's automatic tests ([E33](01_evidence.md#3-evidence-table)). The dashboard reads the valves every 0.5 s, so the real times are known to within half a second. Each dose is set to the middle of that range.

**The cc values are the emulator's own scale:** 10 cc is 1 s of flow, from the user's example of 26 December (30 cc takes 3 s). They are not the volumes programmed on the Aurelia, which the project has not recorded yet. For another time, use `cc = 10 x the seconds on the dashboard - 3`.

**The dose counts pulses, not time.** Pulses are `cc x 1.85`, and the Mega sends 18.5 pulses per second. At half the flow rate the same dose takes about twice as long.

**New runs must show that the two boards match.** The run of 28 December set these doses, so it cannot also prove them. Run the automatic tests again on both boards and compare those results.

**Hot water uses a time, not pulses.** It is one line in the same file, from 1 to 120 seconds:

```cpp
const uint8_t P34_HOT_WATER_S = 9;   // seconds
```

The user chose 9 s on 28 December 2026. The time programmed on the real board is probably longer: in one run EVHW was still on when ✱ was pressed again at 9.8 s (E33). Make the two equal before you compare them, in one of these ways:

- **Set the Aurelia to 9 s.** In its programming menu choose PROGRAM. DOSES, press ENTER, press ✱, set SECONDS to 9 and press ENTER ([manual](../references/transcripts/Aurelia%20User%20Manual.md), section 7.2).
- **Set the emulator to the Aurelia's time.** Connect the real Aurelia and run **Hot water (✱): programmed time** (`HOT_WATER_001`) in the dashboard. Put the time it reports in the line above, in whole seconds, and upload again.

## 3. Wiring to add

Buttons 1-4 all close to the same line (BTN20 pin 5), so the Uno must check their common wires one at a time. That needs three more wires and three 150 ohm resistors. The [breadboard drawing](06b_ea_breadboard_layout.svg) ([PNG](06b_ea_breadboard_layout.png)) shows them on rows 5, 9 and 13. The [full wiring drawing](06_two_arduino_wiring.svg) ([PNG](06_two_arduino_wiring.png)) and the [schedule](06_two_arduino_wiring.md) include them too. The [photo version](06c_photo_wiring.png) shows the same circuit with real part photos ([credits and limits](06c_photo_wiring.md)).

| Signal | Uno pin | Breadboard | Relay screw | Former Aurelia pin | Button |
|---|---|---|---|---|---|
| S11 | A2 | a5, 150 ohm e5-f5, h5 (TB-E10) | COM5 | BTN20 pin 12 | 2 |
| S12 | A3 | a9, 150 ohm e9-f9, h9 (TB-E11) | COM6 | BTN20 pin 3 | 3 |
| S13 | A4 | a13, 150 ohm e13-f13, h13 (TB-E12) | COM7 | BTN20 pin 2 | 4 |
| Line 5 (existing) | D4 | row 7 (TB-E2) | NO4, joined to NO5, NO6 and NO7 | BTN20 pin 5 | 1-4 |

All levels are relative to the Uno GND (GND-E). A common is LOW for about 0.5 ms in turn and high impedance otherwise. It is never driven HIGH. Terminals follow the [wiring map](../aurelia-hil/20_current_wiring_map.md), IN4 to IN8.

Changes to the November documents:
- **D7 is no longer steadily LOW.** It takes its turn with A2-A4. In bring-up steps B2 and B3, judge the press by the emulator log. Skip the steady `D7 <= 0.1 V` and `TB-E1 <= 0.1 V` readings.
- **BTN20 pins 2, 3, 12, 13 and 17 are now used.** Schedule row Z01 still applies to pins 16 and 18.

### Hot water: two new wires, and the flow moves to the LCA710

You press ✱ in the dashboard, so there is no button to fit. The key needs no new Uno pin and no new resistor. The valve needs one isolated channel. To free one, the flow signal goes back to the LCA710 that the real-board setup already uses, and 817 channel 4 carries the valve. No new parts are needed.

Do this with both USB cables, the 5 V supply and the Aurelia unplugged.

| Signal | From | To | Before |
|---|---|---|---|
| Key ✱ | Breadboard i5 (TB-E10, Uno A2 row) | Relay screw COM14 | COM14 went to Aurelia BTN20 pin 13 |
| Key ✱ | Breadboard i11 (TB-E3, Uno D5 row) | Relay screw NO14 | NO14 went to Aurelia BTN20 pin 17 |
| Flow | Breadboard g21 (TB-E6) | LCA710 pin 6 | g21 went to 817 OUT4. In real-board runs pin 6 goes to Aurelia Inputs pin 26 |
| Flow return | Breadboard − rail (TB-E7) | LCA710 pin 4 | The rail went to 817 G out4. In real-board runs pin 4 goes to Aurelia Inputs pin 25 |
| Flow drive | Mega D5, through the 240 ohm resistor | LCA710 pin 1 | D5 went to 817 IN4. In real-board runs it is already here |
| Flow drive return | Mega GND | LCA710 pin 2 | Went to 817 G in4. In real-board runs it is already here |
| Valve EVHW (S14) | Uno D12 | 817 IN4 | New wire |
| Valve return | Uno GND, linked from G in3 | 817 G in4 | New link |
| Valve sense | 817 OUT4 | Mega D25 | D25 read detector SO1, which stays unplugged |
| Valve sense return | Mega GND, linked from G out3 | 817 G out4 | New link |

- **Fit all of it in one go, then upload the sketch.** With the key wires but not the valve wires, the dashboard sees the pump run with no valve open.
- **Never wire Uno D12 straight to Mega D25,** and never add a wire between the two grounds. The 817 channel keeps the two boards apart.
- LCA710 pins 3 and 5 stay empty.
- **All four 817 channels now point the same way:** G in1-4 to the Uno GND, G out1-4 to the Mega GND. All four jumper caps stay off.
- **Relay 14 already gets its signal** from Mega D40 on IN14. On the real board the ✱ key sits between BTN20 pins 13 and 17. Here its contact shares rows 5 and 11 with buttons 2 and 5, and the Uno still tells the three keys apart.
- **The dashboard and the Mega sketch need no change.** Both already have the ✱ command and read EVHW on D25.

**Going back to the real board:** return LCA710 pin 6 to Inputs pin 26 and pin 4 to pin 25, COM14 to BTN20 pin 13, NO14 to BTN20 pin 17 and detector SO1 to D25. Remove every Uno wire first.

## 4. Bench check

The real Aurelia stays unplugged from the emulator wiring, and the detector SO leads stay lifted from the Mega ([schedule](06_two_arduino_wiring.md), section 2.6).

1. **Power off, meter on ohms.** With all relays off, NO4, NO5, NO6 and NO7 read 1 ohm or less to each other. COM4, COM5, COM6 and COM7 read open to each other. If the NO screws are open, link them. If two COM screws are joined, separate them before powering up.
   - **COM14 to NO14 reads open,** measured on the two leads before they go into the breadboard. If they read 1 ohm or less, one is on NC14: move it to NO14. This screw was never confirmed on our relay board.
   - Open to each other: LCA710 pins 1 and 2 to pins 4 and 6, each 817 G in to its G out, and Uno GND to Mega GND.
2. **Upload** `other-projects/aurelia_emulator` to the **Uno** (board "Arduino Uno"). Check the COM port first: the Mega keeps `hil_firmware`.
3. **Open the Uno serial monitor at 115200.** The banner shows `EMU-G1K5-HW fw9`, the four doses and `P34 HOT_WATER_s=9`. After 2 s it prints `RUN`. A line `KEY_HOLD k=HW` about 5 s after power-up, with nothing pressed, means the hot-water lead is on NC14.
4. **In the dashboard,** set the level to full and the temperature to hot, and wait until PM and EVL are off.
5. **Press buttons 1, 2, 3 and 4,** one at a time. Each press prints `KEY k=B<n> act=START`, and each dose ends with `DOSE_DONE k=B<n>` and the pulse count from section 2. EV1 and PM turn off on the dashboard.
   - A different `k` number: two COM leads are swapped.
   - No `KEY` line: check that button's COM lead and resistor.
   - `DOSER_ERR`: the press works but flow pulses do not reach D2. Check the LCA710 path with step B5 of the [schedule](06_two_arduino_wiring.md).
   - **Then check the times.** In the dashboard's **Test Runner**, run `G1_B1_DOSE_001` to `G1_B4_DOSE_001`. They should report 4.5, 7.0, 9.0 and 11.0 s. If one is 0.5 s off, that is one reading step of the dashboard: run it again.
6. **Press button 5.** The log prints `act=START_CONT` and the water stays on. Press it again after about 10 s: the log prints `STOP_B5` and both outputs turn off.
7. **Press button 3, then button 5 about 2 s later.** The log prints `KEY k=B5 act=TO_CONT`. The Interactive page writes "The Aurelia did not stop on the last press", which is correct here. The water stays on after the 9 s dose. At about 13 s press button 5 again: the log prints `STOP_B5` and both outputs turn off.
   - If you press again within 1.5 s, the page answers "Waiting for the Aurelia to answer the last press" and sends nothing.
8. **Press ✱ once.** The log prints `KEY k=HW act=START` and `HW_ON`. The dashboard shows EVHW and PM on. After 9 s the log prints `HW_DONE cause=C5` and both turn off.
9. **Press ✱, then again after about 3 s.** The log prints `STOP_HW cause=X4` and both turn off early.
   - `k=B2` or `k=B5` instead of `k=HW`: a relay 14 lead is in the wrong row.
   - PM turns on but EVHW does not: check Uno D12 to 817 IN4, and 817 OUT4 to Mega D25.
   - No `KEY` line: listen for relay 14 clicking, then check rows 5 and 11.

Success is steps 5 to 9 passing three times in a row for every button.

## 5. Dashboard limit for buttons 2 and 3

> **No longer applies, 28 December 2026.** The board now ends buttons 1-4 on the Interactive page, and the dashboard does not send a Stop by itself there. The rest of this section describes the dashboard of 26 December with sketch fw7 or older, where button 5 ended a dose.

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

Run both from the repository root. Results on 28 December 2026: **150 tests, 0 failed**. The 104 cases of 26 December are kept, 27 cover hot water, and 19 cover button 5 during a dose and today's Interactive page. Of the older cases, 11 describe button 5 ending a dose, so they now set `P15 = STOP`. The Uno build uses 13 314 bytes of flash (41 %) and 725 bytes of RAM (35 %), with no warning from the project's own files. The Mega 2560 build also compiles.

The tests run the same controller and key decoder as the sketch. The pin reading, interrupt and serial code in the `.ino` file is compiled but not run by the tests. The `LOOP` and `PAGE` cases use a model of the dashboard and Mega timing, not those programs. For the coffee buttons, `LOOP` follows the dashboard of 26 December and `PAGE` follows today's Interactive page.

**The whole path was also run on a PC on 28 December 2026.** The dashboard's own automatic tests ran in a browser against the Mega sketch and the Uno sketch, both compiled for the PC and joined by a model of the wires. The page reported 4.5, 7.0, 9.0 and 11.0 s for buttons 1 to 4, and 9.0 s for hot water. With the old doses of buttons 1 and 4 (30 and 90 cc) it reported 3.5 and 9.5 s. This checks the programs, not the wiring.

| Behavior | Evidence | Software test | Compared with the real board |
|---|---|---|---|
| Buttons 1-4 each stop at their own dose, after the same time as the real board | User report; times from E33 | `K1`-`K4`, `K1.half`-`K4.half`, `K.seq`, `PAGE-B1..4`: pass | Pending: new runs on both boards. E33 set the doses, so it does not count as a match. |
| 30 cc runs for about 3 s | User example, approximate | `K2.30cc`: pass (56 pulses, 2.97 s) | Pending: measured flow time |
| Button 5 stops after 120 s | User report | `X-I1.cap`: pass | Pending: recorded run |
| Button 5 restarts after its own 120 s stop | User belief | `K5.cut.*`, `K1.cut.k5`: pass | Pending: let button 5 reach 120 s, press it once |
| Button 5 on, off, on again | User report | `K5.*`, `LOOP-B5`, `PAGE-B5`: pass | On and off seen in the real board's telemetry on 28 December (E33). Pending: on again |
| Button 5 during a dose: the first press keeps the water on, the next press stops it | User report (E32) | `K1+B5`-`K4+B5`, `K3+B5.*`, `PAGE-B+5`: pass | First press seen in telemetry on 28 December (E31). Pending: telemetry of the second press |
| Same button again ends a dose | User's choice for the dashboard | `K1.stop1`-`K4.stop4`, `PAGE-again`: pass | Pending: press button 1 twice, about 2 s apart |
| Another dose button is ignored | Proposed | `K.P32`: pass | Pending: press button 4 during button 1 |
| Buttons 2-4 without flow: 3 s error, 120 s cut-off | Manual text | `K3.noflow`: pass | Pending: one no-flow run |
| Five buttons read correctly on shared wires | Wiring map | `UNIT-SCAN`: pass. With ✱ added, 48 of 64 combinations read exactly, including every one-key and two-key press. In the other 16, three of the keys 1, 2, 5 and ✱ are held together and the fourth reads as pressed too. | Not applicable |
| All five work with the current dashboard timing | Source code of both programs | `PAGE-B1..4`, `PAGE-B5`: pass, at least 100 timings per button | Pending: section 4 |
| Hot water runs for its set time | Manual text; 9 s chosen by the user | `HW.1s`, `HW.9s`, `HW.30s`, `HW.120s`: pass | Pending: `HOT_WATER_001` on the real board |
| A second ✱ press stops it | User's choice; manuals of related models | `HW.stop*`, `LOOP-HW.stop`: pass | One run on 28 December agrees (E33) |
| Hot water during a coffee leaves the dose unchanged | Manual text | `HW+B3.*`, `HW+B5`, `LOOP-HW+B`: pass | Pending: press ✱ during button 3 |
| The dashboard sees EVHW through 817 channel 4 | Source code of both programs | `LOOP-HW.*`: pass | Pending: section 4, step 8 |
