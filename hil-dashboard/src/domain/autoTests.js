import { GROUP_BUTTONS, STOP_BUTTON_INDEX } from './brewControl';

/**
 * Automatic key tests, run on the real Aurelia by context/useAutoTestRunner.js.
 *
 * Buttons 1-4 are Single, Double, Long and Two long (user, 26 Dec 2026), and ✱ is hot water. How long
 * they run is programmed on the Aurelia and can change at any time, so their tests expect no fixed time:
 * they press the key once, wait for the board to end the water and report how long it ran.
 * The Aurelia takes the hot-water time in seconds, up to two minutes (manual, sections 6.6 and 7.2).
 *
 * Button 5 pours until it is pressed again (user report on the real board, 26 Dec 2026, in
 * docs/aurelia-emulator/08_group1_five_buttons.md), so its test presses it twice. It is not a stop key
 * for buttons 1-4: pressed 1.6 s into a button 3 dose, EV1 stayed open until 92.8 s, while the same dose
 * left alone ended after 9.0 s (automatic tests, 28 Dec 2026).
 *
 * Board-side facts behind the limits (docs/aurelia-emulator/03_behavior_contract.md):
 *  - A doser error does not end a delivery. The board cuts every delivery at 120 s and latches
 *    DELIVERY ERROR (P10, P12, P13: manufacturer intent, not measured). Telemetry tells that
 *    cut-off from a programmed end only by its duration (cause C2).
 */

export const AUTO_LIMITS = {
  startMs: 3000,           // the valve must open within this time of a key press (Group 1: with PM)
  deliveryLimitMs: 125000, // longest wait for the board to end the water: its 120 s limit plus margin
  cutoffMs: 115000,        // a pour this long was ended by the 120 s cut-off, not by its dose
  stopMs: 1500,            // the valve must close within this time of a stop press: press, debounce and one 500 ms frame
  freshFrameMs: 600,       // press to stop only if the latest frame, showing the valve open, is at most this old
  settleMs: 3000,          // every valve must stay closed this long before the next test
  boardLimitMs: 130000,    // longest wait for the valves to close (covers the board's 120 s cut-off)
};

// Button 5 is pressed again after a random time in this range. Keep the longest well under 120 s:
// the board would otherwise cut the delivery off before the second press.
const BUTTON_5_HOLD_MS = { min: 3000, max: 30000 };

const randomBetween = ({ min, max }) => min + Math.random() * (max - min);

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
    name: `Group 1 button 5 (${GROUP_BUTTONS[STOP_BUTTON_INDEX].label}): starts a delivery, then stops it`,
    kind: 'button_5',
    holdMs: () => randomBetween(BUTTON_5_HOLD_MS),
    checks: [
      'EV1 + PM on within 3 s of the first press',
      `Pressed again after a random ${BUTTON_5_HOLD_MS.min / 1000}–${BUTTON_5_HOLD_MS.max / 1000} s (the board cuts off at 120 s)`,
      'EV1 stays open until then and closes within 1.5 s of the second press',
    ],
    expectedOutputs: { ev1: 0 },
  },
  {
    id: 'HOT_WATER_001',
    name: 'Hot water (✱): programmed time',
    kind: 'hot_water',
    checks: [
      'EVHW on within 3 s of the press',
      'The board stops the water by itself',
      'Reports how long it ran (programmed on the Aurelia, not fixed here)',
    ],
    expectedOutputs: { evhw: 0 },
  },
];
