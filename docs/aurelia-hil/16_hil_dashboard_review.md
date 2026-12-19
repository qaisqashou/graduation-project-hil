# HIL Dashboard Review Report

> **Archived software review.** Findings apply to the version reviewed. See the [dashboard guide](../../hil-dashboard/README.md) for current behavior and the [bench record](10_test_scenarios_and_fault_injection.md#current-bench-status) for the pump issue.

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

> Current wiring authority: [20_current_wiring_map.md](20_current_wiring_map.md), adopted 2026-10-11. Its single 16-channel relay numbering, external supply and isolated flow connections supersede earlier proposals. Historical machine measurements remain evidence, not emulator connection instructions.

Date: 2026-09-28

Follow-up: The dashboard has since been expanded. See [19_hil_dashboard_followup_review.md](19_hil_dashboard_followup_review.md) for the 2026-10-02 implementation review, reproduced bugs, and remaining work. The findings below describe the earlier version and should not be treated as the current implementation status.

Reviewed app: [`hil-dashboard/`](../../hil-dashboard/)

Reference docs used:

- [`docs/project/PROJECT_OVERVIEW.md`](../project/PROJECT_OVERVIEW.md)
- [`README.md`](README.md)
- [`05_signal_mapping_and_measurement.md`](05_signal_mapping_and_measurement.md)
- [`06_hil_interface_and_safety.md`](06_hil_interface_and_safety.md)
- [`07_simulation_model.md`](07_simulation_model.md)
- [`08_ai_knowledge_base.md`](08_ai_knowledge_base.md)
- [`10_test_scenarios_and_fault_injection.md`](10_test_scenarios_and_fault_injection.md)
- [`12_revised_requirements_specifications.md`](12_revised_requirements_specifications.md)
- [`14_machine_operation_scenarios.md`](14_machine_operation_scenarios.md)
- [`15_arduino_connection.md`](15_arduino_connection.md)

## Executive Verdict

The `hil-dashboard` is a useful visual starting point, but it is not yet the correct final way to represent the project.

It uses the right HIL vocabulary in several places: `EV1`, `EV2`, `EVL`, `PM`, heater demand, temperature, flowmeters, level, and Group 1/Group 2 buttons. It also includes an initial Web Serial hook, which is the right general direction for communicating with Arduino Mega hardware.

However, the current implementation mostly represents components as static cards and manual toggles. The project documents require the dashboard to represent repeatable HIL tests, expected versus actual board behavior, simulated inputs, fault injection, logs, safety status, and AI diagnosis based on evidence. Those core project workflows are missing or only shown as placeholders.

Recommended decision:

Use this dashboard as a UI mockup/reference, not as the final dashboard architecture. Keep the visual shell if the team likes it, but rebuild the core around the documented HIL test workflow and signal model.

## What Was Checked

Files reviewed in `hil-dashboard`:

- [`src/App.jsx`](../../hil-dashboard/src/App.jsx)
- [`src/components/Dashboard.jsx`](../../hil-dashboard/src/components/Dashboard.jsx)
- [`src/components/Simulation.jsx`](../../hil-dashboard/src/components/Simulation.jsx)
- [`src/components/Sidebar.jsx`](../../hil-dashboard/src/components/Sidebar.jsx)
- [`src/hooks/useSerial.js`](../../hil-dashboard/src/hooks/useSerial.js)
- [`src/index.css`](../../hil-dashboard/src/index.css)
- [`tailwind.config.js`](../../hil-dashboard/tailwind.config.js)
- [`package.json`](../../hil-dashboard/package.json)
- [`README.md`](../../hil-dashboard/README.md)

Checks run:

| Check | Result |
|---|---|
| `npm install` | Passed after normal networked install. |
| `npm run lint` | Passed. |
| `npm run build` | Passed. |
| `npm audit --audit-level=moderate` | Passed, 0 vulnerabilities after install. |
| Local dev server | Responded with HTTP 200 at `http://127.0.0.1:5174/`. |

Note: the first build/dev attempts hit a local sandbox permission issue when Vite tried to spawn esbuild. Running the same commands normally worked.

## Hardware Interface Assumptions Considered

This review assumes the dashboard will not connect directly to the espresso-machine board pins. It assumes the protected interface approach described in [`15_arduino_connection.md`](15_arduino_connection.md):

- Temperature sensor emulation uses relay-selected resistors between board pin 18 and board pin 15:
  - Cold = about `150 kOhm`.
  - Hot = about `5 kOhm`.
  - Missing = both relays open.
- Water level emulation uses a relay dry contact for `LP`:
  - Level low/missing = pin 13 open.
  - Level full/OK = pin 13 connected to pin 14 through relay contact.
- Flowmeter emulation uses PC817 optocoupler pulse outputs:
  - Current Group 1 emulator = OUT1 to pin 26 DOS1, output G to pin 25 GND1.
  - Current Group 2 emulator = OUT2 to pin 23 DOS2, output G to pin 22 GND2.
  - Pin 27 is unused by the emulator; verify module topology and pulse acceptance before powering.
  - First dashboard controls should expose only `good flow` and `no flow` for each group.
  - `low flow` should be treated as a later option after the team measures which pulse rate the board considers too slow.
- Button simulation remains documented in the hardware plan, but it is out of scope for this dashboard version. Group 1, Group 2, and Hot Water button emulation should be added later in a separate manual-controls view or workflow.
- Board outputs such as `EV1`, `EV2`, `EVL`, `PM`, `EVHW`, and heating demand are read through isolated AC detector inputs, not Arduino pins.
- The Pressure Switch card should be an automatic status, not a manual dashboard toggle:
  - `OK` / pressure satisfied = virtual pressure or temperature has reached target, or isolated pressure-switch telemetry reports the ready state.
  - `Heating demand` / pressure low = virtual pressure or temperature is below target, or isolated pressure-switch telemetry reports heating demand.
  - `Unknown` = pressure-switch telemetry is unavailable or the emulator behavior has not been validated.

So this dashboard version should expose safe states and commands such as `temperature = cold`, `temperature = hot`, `temperature = missing`, `level = full`, `flow_g1 = good`, `flow_g1 = no_flow`, `flow_g2 = good`, and `flow_g2 = no_flow`. The Arduino Mega firmware should translate those commands into the real relay, resistor, optocoupler, and AC-detection hardware behavior.

Pressure switch behavior is different from a manual input. The user should not normally click the Pressure Switch card to change it. The simulator should calculate it from virtual boiler pressure/temperature and heater behavior. For example: heater demand active makes virtual pressure rise; when pressure reaches the target, the Pressure Switch card becomes `OK`. If heater demand is active but virtual pressure does not rise, that becomes `heater_no_rise` fault evidence.

## Alignment With Project Requirements

### Strong Matches

The dashboard correctly separates board outputs from simulated board inputs in the UI. This matches the project requirement to treat pump, valves, fill, and heater as board output commands, and to treat flowmeters, level, and temperature as generated board inputs. Button inputs are intentionally deferred from this dashboard version.

Relevant dashboard code:

- Board outputs and simulated inputs are modeled separately in [`Dashboard.jsx`](../../hil-dashboard/src/components/Dashboard.jsx).
- Incoming serial messages can update actuator states through `ACTUATOR_UPDATE`.
- Outgoing user changes send `SENSOR_UPDATE` messages.

Relevant docs:

- The revised requirements define board inputs generated by HIL and board outputs read by HIL in [`12_revised_requirements_specifications.md`](12_revised_requirements_specifications.md).
- The simulation model lists the core state variables and serial fields in [`07_simulation_model.md`](07_simulation_model.md).

This is the strongest part of the app. It shows that the author understood the main HIL direction.

### Partial Matches

The app includes the right first-prototype signal names:

| Requirement Area | Present In Dashboard? | Notes |
|---|---:|---|
| `EV1` Group 1 valve | Yes | Displayed as read-only output. |
| `EV2` Group 2 valve | Yes | Displayed as read-only output. |
| `PM` pump command | Yes | Displayed as read-only output. |
| `EVL` fill valve | Yes | Displayed as read-only output. |
| Heater demand | Yes | Displayed as read-only output. |
| Pressure switch | Partial | Should be displayed as automatic `OK`, `heating demand / pressure low`, or `unknown`; it should not be a normal manual toggle. |
| Temperature states | Yes | `COLD`, `HOT`, `MISSING`. |
| Flowmeter states | Yes | The current UI includes `NO_FLOW`, `FLOW`, and `SLOW_FLOW`, but the first real HIL dashboard should show only good flow and no flow. Low flow/custom pulse rate can be added after measurement. |
| Water level state | Yes | `PRESENT`, `LOW`. |
| Group 1 and Group 2 buttons | Deferred | Remove from this dashboard version; add later in a separate manual-controls workflow if needed. |
| Hot Water button | Deferred | Remove from this dashboard version; add later with the other button controls. |
| Test logs | No | Sidebar item only. |
| AI diagnostics | No | Sidebar item and button only. |

The chosen states are close to the documented first-prototype controls in [`15_arduino_connection.md`](15_arduino_connection.md), especially the temperature, level, and flowmeter commands. The missing piece is that they are not connected to a test runner or scenario state machine.

## Major Gaps

### 1. The Dashboard Represents Components, Not Tests

The project docs make tests the center of the system. The first demo set should include:

- `POWER_ON_001`
- `G1_BREW_001`
- `G2_BREW_001`
- `G1_NO_FLOW_001`
- `LEVEL_LOW_001`
- `LEVEL_STUCK_LOW_001`
- `HEATER_NO_RISE_001`

These are listed in [`docs/project/PROJECT_OVERVIEW.md`](../project/PROJECT_OVERVIEW.md) and [`10_test_scenarios_and_fault_injection.md`](10_test_scenarios_and_fault_injection.md).

Current issue:

The dashboard has "Run Test" buttons, but no test case selection, no test steps, no expected outputs, no pass/fail calculation, and no stored result. This means it cannot yet prove the project success criteria.

What should change:

The main dashboard should have a "Test Runner" area with:

- Selected test ID.
- Preconditions.
- Current step.
- Expected board outputs.
- Actual isolated board outputs.
- Simulated inputs sent to the board.
- Fault mode.
- Result: `pass`, `fail`, `needs_review`, or `unsafe_to_test`.
- Exportable log.

### 2. Logs Are Missing

The AI knowledge base doc defines minimum test log fields:

- `test_id`
- `timestamp`
- `machine_state`
- `expected_outputs`
- `actual_outputs`
- `simulated_inputs`
- `fault_injected`
- `result`
- `ai_diagnosis`

Current issue:

There is no log data model, no log table, no event timeline, and no export function. The "Test Logs" sidebar route displays an empty placeholder from [`App.jsx`](../../hil-dashboard/src/App.jsx).

Why this matters:

Without logs, the dashboard becomes a live monitor only. The project needs evidence that a test happened and what the board actually did.

### 3. AI Diagnostics Are Only a Button

The docs say the AI assistant must use project evidence, measured signals, source PDFs, and test logs. It must separate confirmed measured facts from assumptions and warn when a signal is not measured.

Current issue:

The app has "Ask AI" and "Analyze with AI" buttons, but no AI page, no diagnosis data, no source labels, and no rule-based explanation.

What should change:

The AI page should start as a deterministic diagnosis panel before adding any real AI API:

- Show the exact mismatch first.
- Show likely causes from [`09_troubleshooting_rules.md`](09_troubleshooting_rules.md) and [`10_test_scenarios_and_fault_injection.md`](10_test_scenarios_and_fault_injection.md).
- Show evidence status: `confirmed`, `found`, `to_be_verified`, `to_be_measured`, `assumption`.
- Show safety warning when a suggested check involves high voltage or unknown pins.

### 4. Serial Protocol Does Not Match The Documented HIL Message Shape

The simulation model suggests newline-delimited JSON like:

```json
{"t_ms":12345,"pm":1,"ev1":1,"ev2":0,"evl":0,"heater":0,"pressure_switch":"heating_demand","lp":"normal","flow1_hz":18.5,"flow2_hz":0,"fault":"none"}
```

Current issue:

The app sends messages like:

```json
{"type":"SENSOR_UPDATE","sensor":"temperature","value":"HOT"}
```

and expects:

```json
{"type":"ACTUATOR_UPDATE","actuator":"ev1","value":"OPEN"}
```

This is not wrong for a first hook, but it is incomplete. It does not include timing, raw board states, pulse rate, pressure-switch state, pressure, temperature, fault mode, or test ID.

What should change:

Define a shared protocol file such as:

```text
src/domain/serialProtocol.js
```

and map between:

- dashboard-friendly states,
- firmware commands,
- raw Arduino Mega telemetry,
- test log rows.

### 5. Simulation Tab Is Mostly Decorative

The simulation docs require machine states such as:

- `machine_power`
- `group1_command`
- `group2_command`
- `pump_command`
- `ev1_command`
- `ev2_command`
- `boiler_level`
- `heater_command`
- `boiler_pressure`
- `boiler_temperature`
- `flowmeter1_rate`
- `flowmeter2_rate`
- `fault_mode`

Current issue:

[`Simulation.jsx`](../../hil-dashboard/src/components/Simulation.jsx) displays sliders for boiler heating speed, pump flow rate, and fill rate, but these controls are not connected to React state, the serial hook, the dashboard, or a virtual machine model. "Apply Changes" has no handler.

What should change:

The Simulation page should own or display the virtual machine state:

- Level, temperature, pressure, flow rates.
- Active fault mode.
- Current machine phase: `standby`, `filling`, `heating`, `g1_brewing`, `g2_brewing`, `fault`.
- Which board outputs are driving which simulated response.
- Which board inputs the simulator is currently sending.

### 6. Some Status Values Are Fake Or Misleading

Examples:

- Header shows "HIL Connected", "Control Board Connected", and "Simulation Running" as green even when the serial connection is disconnected.
- "Operational" is always displayed.
- "9 / 10 responding" is hard-coded.
- Bottom bar always shows "TEST RUNNING Warm-up Cycle".

Why this matters:

In a hardware safety project, fake healthy status is dangerous. The UI must clearly separate:

- connected,
- disconnected,
- simulated only,
- hardware unavailable,
- unsafe to test,
- needs review.

### 7. Manual Button Controls Should Be Deferred

The hardware doc verifies the 20-pin button mapping for:

- 5 Group 1 buttons.
- 5 Group 2 buttons.
- 1 Hot Water button.
- Left steam lever.
- Right steam lever.

Current issue:

The dashboard has generic `G1 BUTTON` and `G2 BUTTON` cards, but the current dashboard scope should not include button emulation. Those generic cards should be removed or hidden for now so the dashboard stays focused on board outputs and simulated sensor states.

What should change:

This dashboard version should not show manual controls for:

- Group 1 buttons 1-5.
- Group 2 buttons 1-5.
- Hot Water button.
- Left steam lever.
- Right steam lever.

When button emulation is added later in a separate manual-controls view or workflow, each control should show:

- Current state: `released`, `pressed`, or lever position.
- Mapped board/relay pair when known, for example `20-pin pin 1 to pin 5`.
- Command sent to firmware.
- Last board response, such as `EV1`, `EV2`, `EVHW`, pump, or heater/pressure demand.

The Dashboard overview can still show summarized board response such as `EV1`, `EV2`, `EVHW`, pump, or heater/pressure demand. It should not include manual button controls in the current version.

### 8. Encoding Problems Need Fixing

The dashboard source includes visible mojibake characters. Examples include broken separators, a broken play symbol, a broken magic-wand symbol, a broken degree symbol, and broken bullet separators.

These appear in [`Dashboard.jsx`](../../hil-dashboard/src/components/Dashboard.jsx), [`Simulation.jsx`](../../hil-dashboard/src/components/Simulation.jsx), and [`Sidebar.jsx`](../../hil-dashboard/src/components/Sidebar.jsx).

What should change:

Replace them with normal ASCII text or lucide icons. For example:

- Use a lucide `Play` icon instead of the broken play character.
- Use `C` or `deg C` instead of the broken degree symbol.
- Use `-` or `|` instead of broken separators.

### 9. README Is Still The Default Vite README

[`hil-dashboard/README.md`](../../hil-dashboard/README.md) still describes the Vite React template. It does not explain:

- The project purpose.
- The expected serial protocol.
- How to run the dashboard.
- How to connect to Arduino Mega safely.
- Which features are real versus placeholders.

This should be fixed before teammates use the dashboard.

## Comparison With The Older Simulator

The older [`other-projects/prototypes/simulator-original/`](../../other-projects/prototypes/simulator-original/) is explicitly documented as a temporary prototype. It has richer interactive machine behavior: power, heating, water level, group brewing, flow amounts, pump state, and brew timing.

The new `hil-dashboard` is better as a HIL control-room concept because it names real board signals. But it currently has less actual simulation logic than the older prototype.

Best path:

- Use `hil-dashboard` for the final control-room layout.
- Reuse ideas from the older simulator for live machine state behavior.
- Do not copy the older simulator's approximate machine controls directly into the HIL dashboard unless they map to measured board inputs and documented test cases.

## Recommended Final Representation

The final dashboard should be organized around HIL evidence, not only around component cards.

### Page 1: Overview

Purpose: quick live health view.

Show:

- HIL connection state.
- Board connection state.
- Active test.
- Latest result.
- Safety state.
- Live board outputs: `PM`, `EV1`, `EV2`, `EVL`, heater demand.
- Live automatic heating state: Pressure Switch `OK`, `heating demand / pressure low`, or `unknown`.
- Live simulated inputs: `LP`, temperature state, and flow pulse states.

Rule:

No green "connected" or "operational" labels unless they come from real connection and telemetry state.

### Page 2: Test Runner

Purpose: run the documented demo tests.

Minimum tests:

- `POWER_ON_001`
- `G1_BREW_001`
- `G2_BREW_001`
- `G1_NO_FLOW_001`
- `LEVEL_LOW_001`
- `LEVEL_STUCK_LOW_001`
- `HEATER_NO_RISE_001`

Each test should display:

- Preconditions.
- Steps.
- Expected outputs.
- Actual outputs.
- Simulated feedback.
- Timer.
- Result.
- AI diagnosis summary.

### Page 3: Live Signals

Purpose: engineer-level signal map.

Show two sections:

- Board outputs read by HIL: `PM`, `EV1`, `EV2`, `EVL`, `HE`, optional `EVHW`.
- Board inputs generated by HIL in this dashboard version: flowmeters, `LP`, temperature, and pressure/heat feedback.
- Derived/automatic states: Pressure Switch state computed from virtual pressure/temperature and confirmed by isolated telemetry when available.

Each signal should include:

- Direction.
- Connector/pin if known.
- Interface method.
- Evidence status.
- Last value.
- Safety status.

### Page 4: Simulation

Purpose: virtual machine behavior.

Show:

- Machine phase.
- Boiler level.
- Temperature or pressure.
- Pressure Switch automatic status.
- Flowmeter pulse rate.
- Active fault mode.
- Which board command caused the current response.
- No manual button controls in this dashboard version.

Controls:

- Fault mode selector.
- Group 1 flow: good flow / no flow.
- Group 2 flow: good flow / no flow.
- Optional later: custom pulse rate or low-flow mode after the board's threshold is measured.
- Water level: full / low.
- Heat sensor: cold / hot / missing.
- Fill delay.
- Heat rise behavior.
- Reset simulation.

These controls must update actual state, not only visual labels.

The Pressure Switch card should be displayed on this page, but it should not be listed with the manual controls. It should update automatically from the simulation:

- Pressure/temperature below target = pressure low / heating demand.
- Pressure/temperature at target = `OK`.
- Heater command active but pressure/temperature does not rise = `heater_no_rise` fault evidence.

### Page 5: Logs

Purpose: evidence and AI input.

Show:

- Test log table.
- Timeline/event view.
- Expected versus actual comparison.
- Export JSON/CSV.

Minimum log row fields should match [`08_ai_knowledge_base.md`](08_ai_knowledge_base.md).

### Page 6: AI Diagnostics

Purpose: explain failures from evidence.

Start simple:

- Rule-based diagnosis from test ID, signal mismatch, and fault mode.
- Evidence labels.
- Safe next checks.
- "Do not do" safety warnings.

Only after this works should the team connect a real AI model.

## Priorities at the time of review

### P0 - Required Before Calling It The Project Dashboard

1. Replace placeholder `Test Logs` and `AI Diagnostics` screens with real pages.
2. Add a shared HIL state model based on [`07_simulation_model.md`](07_simulation_model.md).
3. Add a test runner using the first demo test set from [`10_test_scenarios_and_fault_injection.md`](10_test_scenarios_and_fault_injection.md).
4. Add expected versus actual evaluation and result labels.
5. Add event logging and export.
6. Remove fake connected/operational/test-running labels.
7. Remove or hide the generic `G1 BUTTON` / `G2 BUTTON` cards from this dashboard version. Manual button emulation can be added later in a separate view or workflow.
8. Fix text encoding issues.
9. Write a real dashboard README.

### P1 - Needed For Hardware Integration

1. Align Web Serial messages with the documented serial JSON sketch.
2. Add telemetry parsing for `t_ms`, `pm`, `ev1`, `ev2`, `evl`, `heater`, `pressure_switch`, `lp`, `flow1_hz`, `flow2_hz`, `pressure_bar`, `temp_c`, and `fault`.
3. Add command validation so unsafe or unknown signals cannot be toggled casually.
4. Add connection error states and serial disconnect recovery.
5. Add source/evidence labels for every signal.

### P2 - Presentation Quality

1. Make the dashboard responsive for laptop and projector views.
2. Add a timeline view for demo storytelling.
3. Add clear visual distinction between board outputs and simulated board inputs.
4. Add a compact "demo mode" that walks through Group 1 normal flow, Group 1 no-flow fault, refill fault, and heater no-rise fault.

## Suggested Data Model

The app should use one central state object similar to:

```js
const hilState = {
  connection: {
    serial: 'disconnected',
    board: 'unknown',
    firmwareVersion: null
  },
  boardOutputs: {
    pm: 0,
    ev1: 0,
    ev2: 0,
    evl: 0,
    heater: 0,
    evhw: 0,
    pressureSwitchTelemetry: 'unknown'
  },
  simulatedInputs: {
    lp: 'low',
    temperature: 'cold',
    flow1Hz: 0,
    flow2Hz: 0
  },
  simulation: {
    machineState: 'standby',
    boilerLevel: 'normal',
    boilerTempC: null,
    boilerPressureBar: null,
    pressureSwitchState: 'unknown',
    faultMode: 'none'
  },
  activeTest: {
    id: null,
    stepIndex: 0,
    startedAt: null,
    result: 'not_started'
  },
  log: []
};
```

This would make the UI match the docs and prevent every component from inventing its own truth.

## Suggested First Milestone

Build only one complete loop first:

`G1_BREW_001`

Required behavior:

1. User selects `G1_BREW_001`.
2. Group 1 is started by the separate/manual button method available outside this dashboard version.
3. Board output sensing reports `EV1=ON` and `PM=ON`.
4. Dashboard simulation marks Group 1 flow active.
5. Firmware generates `DOS1` pulses when Group 1 flow is set to good flow.
6. Dashboard logs expected and actual behavior.
7. Result becomes `pass`, `fail`, or `needs_review`.
8. Diagnosis panel explains the result from evidence.

After this works, repeat the same pattern for `G2_BREW_001`, `G1_NO_FLOW_001`, `LEVEL_STUCK_LOW_001`, and `HEATER_NO_RISE_001`.

## Final Recommendation

The dashboard is not a bad direction. It is a good-looking first mockup with some correct signal names and a reasonable start on serial communication.

But the final project should not be represented mainly as a grid of components. It should be represented as a HIL test-and-evidence system:

- real board outputs,
- simulated board inputs,
- virtual machine state,
- documented test cases,
- expected versus actual comparison,
- logs,
- evidence-based AI diagnosis,
- safety status.

The team should keep the dashboard shell only if it is refactored around those concepts.
