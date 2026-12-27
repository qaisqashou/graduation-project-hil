/**
 * HIL Demo Test Cases
 * Source: docs/project/PROJECT_OVERVIEW.md, 10_test_scenarios_and_fault_injection.md
 *
 * Each test case has:
 *   id            - unique test identifier
 *   name          - human-readable name
 *   description   - what this test proves
 *   preconditions - required setup before the test can run
 *   steps         - ordered list of actions / observations
 *   expectedOutputs - board signal values that constitute a PASS
 *   passCriteria  - plain-English pass condition
 *   faultMode     - fault to inject ('none' for normal tests)
 *   safetyNotes   - warnings the operator must read
 */

import { TEMP_COLD_KOHM, TEMP_HOT_KOHM } from './serialProtocol.js';

export const TEST_CASES = [
  {
    id: 'POWER_ON_001',
    name: 'Power On Sequence',
    description:
      `Verify the espresso machine control board allows heating (Heater Enable, Outputs pin 10) on a cold power-on when water level is present. Confirms NTC emulation (${TEMP_COLD_KOHM} kOhm relay-selected resistor) and LP relay are working.`,
    preconditions: [
      `Boiler temperature: COLD (${TEMP_COLD_KOHM} kOhm resistor emulated by HIL)`,
      'Water level probe (LP): FULL (dry-contact relay closed, pin 13 to pin 14)',
      'G1 flowmeter: NO FLOW (optocoupler pulses off)',
      'G2 flowmeter: NO FLOW',
      'Machine power: OFF - will be switched on manually during the test',
    ],
    steps: [
      { index: 0, instruction: 'Set simulated temperature to COLD',           signal: 'temperature', value: 'cold',    isFault: false },
      { index: 1, instruction: 'Set simulated water level to FULL',           signal: 'lp',          value: 'full',    isFault: false },
      { index: 2, instruction: 'Set G1 flow to NO FLOW',                     signal: 'flow1',       value: 'no_flow', isFault: false },
      { index: 3, instruction: 'Set G2 flow to NO FLOW',                     signal: 'flow2',       value: 'no_flow', isFault: false },
      { index: 4, instruction: 'Power on the machine (manual action outside dashboard)', signal: null, value: null, isFault: false },
      { index: 5, instruction: 'Check the Aurelia display reads HEATING; Heater Enable should be ON if pin 10 is wired',  signal: null, value: null, isFault: false },
    ],
    expectedOutputs: { heater: 1, pm: 0, ev1: 0, ev2: 0, evl: 0 },
    passCriteria: 'Aurelia display reads HEATING within 15 seconds of power-on, and heater = 1 (Heater Enable) if pin 10 is wired',
    faultMode: 'none',
    safetyNotes: [
      'Ensure machine is powered through proper isolation before connecting HIL.',
      'Do not touch live AC terminals.',
    ],
  },

  {
    id: 'G1_BREW_001',
    name: 'Group 1 Normal Brew',
    description:
      'Verify Group 1 valve (EV1) and pump (PM) activate during a G1 brew command with good flow pulses present. Confirms optocoupler G1 flow emulation (OUT1/G to pin 26 DOS1 / pin 25 GND1) and isolated EV1 + PM AC detection.',
    preconditions: [
      `Boiler temperature: HOT (${TEMP_HOT_KOHM} kOhm resistor emulated by HIL)`,
      'Water level: FULL',
      'G1 flowmeter: GOOD FLOW (18.5 Hz optocoupler pulses)',
      'G2 flowmeter: NO FLOW',
      'Machine power: ON, boiler pressure satisfied (Pressure Switch = OK)',
      'G1 brew initiated manually (button outside this dashboard)',
    ],
    steps: [
      { index: 0, instruction: 'Set simulated temperature to HOT',      signal: 'temperature', value: 'hot',     isFault: false },
      { index: 1, instruction: 'Set simulated water level to FULL',     signal: 'lp',          value: 'full',    isFault: false },
      { index: 2, instruction: 'Set G1 flow to GOOD FLOW',              signal: 'flow1',       value: 'good',    isFault: false },
      { index: 3, instruction: 'Set G2 flow to NO FLOW',                signal: 'flow2',       value: 'no_flow', isFault: false },
      { index: 4, instruction: 'Activate G1 brew (manual button press, outside dashboard)', signal: null, value: null, isFault: false },
      { index: 5, instruction: 'Observe: EV1 = OPEN, PM = ON from board outputs', signal: null, value: null, isFault: false },
      { index: 6, instruction: 'Verify: G1 flow pulses visible in telemetry', signal: null, value: null, isFault: false },
    ],
    expectedOutputs: { ev1: 1, pm: 1, ev2: 0, evl: 0 },
    passCriteria: 'ev1 = 1 AND pm = 1 within 5 seconds of G1 brew activation',
    faultMode: 'none',
    safetyNotes: [
      'EV1 and PM operate on AC voltage. Only read them through isolated detection.',
    ],
  },

  {
    id: 'G2_BREW_001',
    name: 'Group 2 Normal Brew',
    description:
      'Verify Group 2 valve (EV2) and pump (PM) activate during a G2 brew command with good flow pulses present. Confirms optocoupler G2 flow emulation (OUT2/G to pin 23 DOS2 / pin 22 GND2).',
    preconditions: [
      'Boiler temperature: HOT',
      'Water level: FULL',
      'G2 flowmeter: GOOD FLOW (18.5 Hz optocoupler pulses)',
      'G1 flowmeter: NO FLOW',
      'Machine power: ON, boiler pressure satisfied',
      'G2 brew initiated manually',
    ],
    steps: [
      { index: 0, instruction: 'Set simulated temperature to HOT',      signal: 'temperature', value: 'hot',     isFault: false },
      { index: 1, instruction: 'Set simulated water level to FULL',     signal: 'lp',          value: 'full',    isFault: false },
      { index: 2, instruction: 'Set G1 flow to NO FLOW',                signal: 'flow1',       value: 'no_flow', isFault: false },
      { index: 3, instruction: 'Set G2 flow to GOOD FLOW',              signal: 'flow2',       value: 'good',    isFault: false },
      { index: 4, instruction: 'Activate G2 brew (manual button press)', signal: null, value: null, isFault: false },
      { index: 5, instruction: 'Observe: EV2 = OPEN, PM = ON',          signal: null, value: null, isFault: false },
    ],
    expectedOutputs: { ev2: 1, pm: 1, ev1: 0, evl: 0 },
    passCriteria: 'ev2 = 1 AND pm = 1 within 5 seconds of G2 brew activation',
    faultMode: 'none',
    safetyNotes: [
      'EV2 and PM operate on AC voltage.',
    ],
  },

  {
    id: 'G1_NO_FLOW_001',
    name: 'Group 1 No Flow Fault',
    description:
      'Inject a no-flow fault on Group 1 during an active brew. Verifies the board detects the no-flow condition. G1 optocoupler pulses are set to zero while the board thinks brewing is active.',
    preconditions: [
      'Boiler temperature: HOT',
      'Water level: FULL',
      'Machine power: ON, pressure satisfied',
      'G1 brew started manually',
    ],
    steps: [
      { index: 0, instruction: 'Set simulated temperature to HOT',            signal: 'temperature', value: 'hot',     isFault: false },
      { index: 1, instruction: 'Set simulated water level to FULL',           signal: 'lp',          value: 'full',    isFault: false },
      { index: 2, instruction: 'INJECT FAULT: Set G1 flow to NO FLOW',        signal: 'flow1',       value: 'no_flow', isFault: true  },
      { index: 3, instruction: 'Activate G1 brew (manual button press)',       signal: null,          value: null,      isFault: false },
      { index: 4, instruction: 'Observe EV1 and PM states after brew command', signal: null,          value: null,      isFault: false },
      { index: 5, instruction: 'Observe board fault response (EV1/PM state change or error signal)', signal: null, value: null, isFault: false },
    ],
    expectedOutputs: { ev1: 1, pm: 1 },
    passCriteria: 'ev1=1 AND pm=1 initially; board then responds to no-flow condition within expected timeout',
    faultMode: 'no_flow_g1',
    safetyNotes: [
      'No-flow with pump running may indicate mechanical obstruction in a real machine.',
      'Verify pump run time limits before extended testing.',
    ],
  },

  {
    id: 'LEVEL_LOW_001',
    name: 'Water Level Low',
    description:
      'Set simulated water level to LOW (LP relay open, pin 13 open). Verify the board activates the fill valve (EVL) to replenish the boiler.',
    preconditions: [
      'Machine power: ON',
      'Boiler temperature: any',
    ],
    steps: [
      { index: 0, instruction: 'INJECT FAULT: Set simulated water level to LOW (LP relay open)', signal: 'lp', value: 'low', isFault: true },
      { index: 1, instruction: 'Observe: EVL = OPEN within timeout',                            signal: null, value: null,   isFault: false },
    ],
    expectedOutputs: { evl: 1 },
    passCriteria: 'evl = 1 within 10 seconds of LP going low',
    faultMode: 'level_low',
    safetyNotes: [
      'EVL operates on AC voltage. Only detect via isolated input.',
    ],
  },

  {
    id: 'LEVEL_STUCK_LOW_001',
    name: 'Level Stuck Low Fault',
    description:
      'Inject a stuck-low fault: EVL opens to fill, but LP never reports full. Verifies the board detects the stuck condition and ceases fill attempts or raises a fault.',
    preconditions: [
      'Machine power: ON',
    ],
    steps: [
      { index: 0, instruction: 'INJECT FAULT: Set simulated water level to LOW',               signal: 'lp', value: 'low', isFault: true  },
      { index: 1, instruction: 'Observe: EVL = OPEN (board attempts to fill)',                  signal: null, value: null,   isFault: false },
      { index: 2, instruction: 'Keep level LOW - do not set full (simulate stuck condition)',   signal: null, value: null,   isFault: true  },
      { index: 3, instruction: 'Wait for board stuck-low detection or fill-timeout response',  signal: null, value: null,   isFault: false },
    ],
    expectedOutputs: { evl: 1 },
    passCriteria: 'evl = 1 AND board generates fault signal or halts operation after fill timeout',
    faultMode: 'level_stuck',
    safetyNotes: [
      'Extended EVL activation without level recovery may indicate a water supply fault.',
      'Do not leave EVL continuously open in a real machine without monitoring.',
    ],
  },

  {
    id: 'HEATER_NO_RISE_001',
    name: 'Heater No Rise Fault',
    description:
      `Simulate a heater fault: the simulated Heater Demand stays ON but the virtual temperature does not rise, while the NTC emulation holds COLD (${TEMP_COLD_KOHM} kOhm). Shows how the board responds to a persistent cold reading.`,
    preconditions: [
      'Virtual boiler: COLD (use Reset Simulation on the Simulation page first)',
      'Machine power: ON',
    ],
    steps: [
      { index: 0, instruction: 'Set simulated temperature to COLD',                          signal: 'temperature', value: 'cold',          isFault: false },
      { index: 1, instruction: 'INJECT FAULT: Set fault mode to heater_no_rise',             signal: 'faultMode',   value: 'heater_no_rise', isFault: true  },
      { index: 2, instruction: 'Observe: simulated Heater Demand is ON, Pressure Switch shows FAULT: NO RISE', signal: null,          value: null,             isFault: false },
      { index: 3, instruction: 'Verify: virtual boiler temperature does not rise', signal: null,          value: null,             isFault: false },
      { index: 4, instruction: 'Observe the Aurelia display: board response to a persistent cold reading', signal: null,          value: null,             isFault: false },
    ],
    expectedOutputs: { heater: 1 },
    passCriteria: 'Board response read from the Aurelia display. Heater Demand is simulated, so it is not evidence about the board',
    faultMode: 'heater_no_rise',
    safetyNotes: [
      'DANGER: In a real machine, heater on with no temperature rise is a critical safety condition.',
      'Do NOT touch boiler or heating element without full isolation and PPE.',
      'Heater fault may indicate NTC sensor failure, relay failure, or wiring issue.',
      'Do NOT assume firmware fault before verifying relay switching with a multimeter (machine powered off, capacitors discharged).',
    ],
  },
];
