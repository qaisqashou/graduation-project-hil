/**
 * Rule-based HIL diagnosis engine.
 * Source: 09_troubleshooting_rules.md, 10_test_scenarios_and_fault_injection.md
 *
 * Usage:
 *   const result = diagnose('G1_BREW_001', { ev1: false, pm: true }, 'none');
 *   // result: { rules, summary, highestSafetyLevel }
 */

import { TEMP_COLD_KOHM } from './serialProtocol.js';

export const EVIDENCE_TYPES = {
  CONFIRMED:        'confirmed',        // Directly measured and verified
  FOUND:            'found',            // Present in serial telemetry
  TO_BE_VERIFIED:   'to_be_verified',   // Likely but not confirmed by measurement
  TO_BE_MEASURED:   'to_be_measured',   // Requires additional measurement
  ASSUMPTION:       'assumption',       // Inferred, not directly measured
};

export const SAFETY_LEVELS = {
  SAFE:    'safe',
  CAUTION: 'caution',  // Requires care - low-voltage or mechanical
  WARNING: 'warning',  // High-voltage risk, proceed with isolation
  DANGER:  'danger',   // Do not proceed without qualified personnel
};

/**
 * Diagnosis rules per test ID.
 * Each rule: { condition(mismatch, faultMode), cause, likelyCauses, evidence, safetyLevel, safetyNote, doNotDo }
 *
 * mismatch is an object of { signalName: boolean } where false = did not match expected.
 */
const RULES = {

  POWER_ON_001: [
    {
      condition: (m) => m.heater === false,
      cause: 'Heater demand did not activate after cold power-on with water level full.',
      likelyCauses: [
        `NTC temperature sensor emulation circuit not reporting COLD (${TEMP_COLD_KOHM} kOhm) correctly.`,
        'Water level probe (LP) relay circuit not reporting FULL (pin 13 to pin 14 contact).',
        'Board firmware not executing cold-start heater logic.',
        'Relay selected for COLD resistor value may have failed open.',
      ],
      evidence: EVIDENCE_TYPES.TO_BE_VERIFIED,
      safetyLevel: SAFETY_LEVELS.CAUTION,
      safetyNote: 'Check relay and resistor emulation circuit (low voltage) before assuming firmware fault.',
      doNotDo: [
        'Do not connect voltmeter to boiler heating element terminals under live AC.',
        'Do not assume heater relay failure without first verifying the NTC emulation signal.',
      ],
    },
  ],

  G1_BREW_001: [
    {
      condition: (m) => m.ev1 === false,
      cause: 'EV1 (Group 1 solenoid valve) did not open after G1 brew command.',
      likelyCauses: [
        'Isolated AC detector for EV1 may not be reporting the ON state correctly.',
        'EV1 relay on the espresso machine board may have failed.',
        'Board firmware may not have received or accepted the G1 brew command.',
        'Boiler pressure may not have been satisfied - Pressure Switch state was not OK.',
      ],
      evidence: EVIDENCE_TYPES.TO_BE_VERIFIED,
      safetyLevel: SAFETY_LEVELS.WARNING,
      safetyNote: 'EV1 operates on AC mains voltage. Only read via isolated AC detector. Never probe directly.',
      doNotDo: [
        'Do not manually actuate EV1 while machine is live.',
        'Do not assume firmware fault before verifying isolated telemetry signal path.',
      ],
    },
    {
      condition: (m) => m.pm === false,
      cause: 'Pump (PM) did not activate during G1 brew.',
      likelyCauses: [
        'Pump relay may have failed.',
        'Isolated AC detector for PM may not be reading correctly.',
        'Board may require EV1 confirmed open before activating pump.',
        'Board may require pressure switch OK before enabling pump.',
      ],
      evidence: EVIDENCE_TYPES.TO_BE_VERIFIED,
      safetyLevel: SAFETY_LEVELS.WARNING,
      safetyNote: 'Pump operates on AC mains voltage. Only read via isolated AC detector.',
      doNotDo: [
        'Do not probe pump terminals directly under live AC.',
        'Do not run pump dry for more than a few seconds.',
      ],
    },
  ],

  G2_BREW_001: [
    {
      condition: (m) => m.ev2 === false,
      cause: 'EV2 (Group 2 solenoid valve) did not open after G2 brew command.',
      likelyCauses: [
        'Isolated AC detector for EV2 may not be reporting correctly.',
        'EV2 relay on the espresso machine may have failed.',
        'Board may require pressure switch OK before allowing brew.',
        'G2 optocoupler flow circuit may not be initialized correctly.',
      ],
      evidence: EVIDENCE_TYPES.TO_BE_VERIFIED,
      safetyLevel: SAFETY_LEVELS.WARNING,
      safetyNote: 'EV2 operates on AC mains voltage.',
      doNotDo: ['Do not manually actuate EV2 under live voltage.'],
    },
    {
      condition: (m) => m.pm === false,
      cause: 'Pump (PM) did not activate during G2 brew.',
      likelyCauses: [
        'Same causes as G1_BREW_001 pump fault.',
        'Board may sequence EV2 confirmation before pump activation.',
      ],
      evidence: EVIDENCE_TYPES.TO_BE_VERIFIED,
      safetyLevel: SAFETY_LEVELS.WARNING,
      safetyNote: 'Pump operates on AC mains voltage.',
      doNotDo: ['Do not probe pump terminals under live AC.'],
    },
  ],

  G1_NO_FLOW_001: [
    {
      condition: (m) => m.flowDetected === false || m.ev1 === true,
      cause: 'No flow pulses detected on Group 1 during brew command.',
      likelyCauses: [
        'PC817 optocoupler circuit for G1 flow not generating pulses on pin 26.',
        'HIL set G1 flow to NO_FLOW (fault injection confirmed).',
        'Optocoupler LED side not forward biased - check resistor and 5V supply.',
        'Flow pulse rate may be below the board detection threshold (threshold not yet measured).',
      ],
      evidence: EVIDENCE_TYPES.CONFIRMED,
      safetyLevel: SAFETY_LEVELS.SAFE,
      safetyNote: 'Flow emulation circuit uses PC817 optocoupler at low voltage. Safe to inspect.',
      doNotDo: [],
    },
  ],

  LEVEL_LOW_001: [
    {
      condition: (m) => m.evl === false,
      cause: 'Fill valve (EVL) did not open when water level went low.',
      likelyCauses: [
        'LP relay dry contact circuit not properly reporting level low (pin 13 open).',
        'Board may require multiple consecutive low-level readings before activating EVL.',
        'Isolated AC detector for EVL may not be reading correctly.',
        'Board firmware fill-valve logic may not be triggered by HIL LP signal.',
      ],
      evidence: EVIDENCE_TYPES.TO_BE_VERIFIED,
      safetyLevel: SAFETY_LEVELS.CAUTION,
      safetyNote: 'EVL operates on AC voltage. Detect only via isolated AC input.',
      doNotDo: ['Do not probe EVL terminals directly under live AC.'],
    },
  ],

  LEVEL_STUCK_LOW_001: [
    {
      condition: () => true,
      cause: 'Water level remains LOW after fill valve (EVL) opened - stuck-low fault condition.',
      likelyCauses: [
        'LP relay circuit held in open state by HIL (fault injection mode level_stuck).',
        'Board fill timeout may not be implemented in current firmware version.',
        'Board may not detect stuck-low condition - no fault code generated.',
      ],
      evidence: EVIDENCE_TYPES.ASSUMPTION,
      safetyLevel: SAFETY_LEVELS.CAUTION,
      safetyNote: 'Extended EVL activation without level recovery indicates water supply fault in real machine.',
      doNotDo: [
        'Do not leave EVL open indefinitely without monitoring.',
        'Do not assume stuck-low fault until fill timeout has been confirmed in firmware.',
      ],
    },
  ],

  HEATER_NO_RISE_001: [
    {
      condition: (m, faultMode) => m.heaterNoRise === true || faultMode === 'heater_no_rise',
      cause: 'Heater demand is active but temperature reading stays COLD - heater_no_rise fault.',
      likelyCauses: [
        `Temperature sensor emulation stuck on COLD (${TEMP_COLD_KOHM} kOhm relay, fault mode active).`,
        'NTC resistor relay not switching to HOT value despite heater command from board.',
        'Board firmware may not implement heater-no-rise fault detection.',
        'Isolated heater AC detector may not be confirming heater state correctly.',
      ],
      evidence: EVIDENCE_TYPES.CONFIRMED,
      safetyLevel: SAFETY_LEVELS.DANGER,
      safetyNote:
        'CRITICAL: In a real machine, heater active with no temperature rise is a serious safety condition. Thermal fuse or NTC failure may be present.',
      doNotDo: [
        'Do NOT touch boiler or heating element without full isolation, lockout/tagout, and PPE.',
        'Do NOT assume relay or NTC failure without verifying with machine fully powered off and capacitors discharged.',
        'Do NOT operate real machine with heater stuck on and no temperature rise.',
        'Do NOT bypass thermal fuse to continue operation.',
      ],
    },
  ],
};

/**
 * Run rule-based diagnosis for a test failure.
 *
 * @param {string} testId        - e.g. 'G1_BREW_001'
 * @param {object} mismatch      - signals that did not match expected, e.g. { ev1: false, pm: false }
 * @param {string} [faultMode]   - active fault mode from simulation state, e.g. 'heater_no_rise'
 * @returns {{ rules: Array, summary: string, highestSafetyLevel: string }}
 */
export function diagnose(testId, mismatch = {}, faultMode = 'none') {
  const testRules = RULES[testId] || [];
  const matched = testRules.filter((rule) => {
    try {
      return rule.condition(mismatch, faultMode);
    } catch {
      return false;
    }
  });

  const summary =
    matched.length === 0
      ? 'No specific diagnosis rules matched for this test. Review the signal log manually.'
      : `${matched.length} diagnosis rule(s) matched for ${testId}.`;

  const priority = ['safe', 'caution', 'warning', 'danger'];
  let highestSafetyLevel = 'safe';
  for (const rule of matched) {
    if (priority.indexOf(rule.safetyLevel) > priority.indexOf(highestSafetyLevel)) {
      highestSafetyLevel = rule.safetyLevel;
    }
  }

  return { rules: matched, summary, highestSafetyLevel };
}
