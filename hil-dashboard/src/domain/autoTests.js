import { GROUP_BUTTONS } from './brewControl';

/**
 * Automatic Group 1 key tests, run on the real Aurelia by context/useAutoTestRunner.js.
 *
 * Buttons 1-4 are Single, Double, Long and Two long (user, 26 Dec 2026). Their pour times are
 * programmed on the Aurelia and change whenever the doses are reprogrammed, so no test expects
 * a fixed time: each dose test waits for the board to end the dose and reports how long it poured.
 *
 * Board-side facts behind the limits (docs/aurelia-emulator/03_behavior_contract.md):
 *  - A doser error does not end a delivery. The board cuts every delivery at 120 s and latches
 *    DELIVERY ERROR (P10, P12, P13: manufacturer intent, not measured). Telemetry tells that
 *    cut-off from a programmed end only by its duration (cause C2).
 *  - Button 5 is most likely the continuous-coffee key. During a delivery it should stop it
 *    (P15, not yet measured: U1b). At idle it would START a continuous delivery (P16), so the
 *    runner presses it only while a fresh frame shows EV1 open, and never close to a dose's own
 *    end (§4.6.1).
 *  - Under wiring dispute X2, relay 8 closes BTN20 2-5, button 4's own contacts, so the button 5
 *    test starts its delivery with button 4 only when buttons 1-3 pour too briefly.
 */

export const AUTO_LIMITS = {
  startMs: 3000,           // EV1 + PM must appear within this time of a key press
  deliveryLimitMs: 125000, // longest wait for a dose to end: the board's 120 s cut-off plus margin
  cutoffMs: 115000,        // a pour this long was ended by the 120 s cut-off, not by its dose
  stopAfterMs: 1500,       // B5 is pressed this long after EV1 is first seen open
  stopMs: 1500,            // EV1 must close within this time of B5: press, debounce and one 500 ms frame
  minStopPourMs: 5000,     // the B5 test's delivery must pour this long by itself: 2 s past its deadline
  freshFrameMs: 600,       // B5 only if the latest frame, showing EV1 open, is at most this old
  settleMs: 3000,          // Group 1 must stay idle this long before the next key press
  boardLimitMs: 130000,    // longest wait for Group 1 to become idle (covers the board's 120 s cut-off)
};

// Starts the button 5 test's delivery while no pour time has been measured (Two long).
export const STOP_TEST_DEFAULT_BUTTON = 3;

export const keyName = (index) => `B${index + 1} ${GROUP_BUTTONS[index].label}`;

const doseTest = (button) => ({
  id: `G1_B${button + 1}_DOSE_001`,
  name: `Group 1 button ${button + 1} (${GROUP_BUTTONS[button].label}): programmed dose`,
  kind: 'dose',
  button,
  checks: [
    'EV1 + PM on within 3 s of the press',
    'The board ends the dose by itself, before its 120 s delivery limit',
    'Reports the pour time (programmed on the Aurelia, not fixed here)',
  ],
  expectedOutputs: { ev1: 0 },
});

export const AUTO_TESTS = [
  doseTest(0),
  doseTest(1),
  doseTest(2),
  doseTest(3),
  {
    id: 'G1_B5_STOP_001',
    name: `Group 1 button 5 (${GROUP_BUTTONS[4].label}): closes a running delivery`,
    kind: 'stop',
    button: 4,
    checks: [
      'Delivery from the longest-pouring of buttons 1–3 measured above (else button 4)',
      'Button 5 pressed 1.5 s after EV1 opens, only while EV1 is open',
      'EV1 closes within 1.5 s, at least 2 s before that dose would end by itself',
    ],
    expectedOutputs: { ev1: 0 },
  },
];
