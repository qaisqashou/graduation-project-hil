# AI Knowledge Base

**Current evidence.** The [operator report](10_test_scenarios_and_fault_injection.md#current-bench-status) identifies one issue. The PM indicator on the dashboard and the AC detector LED both stay ON. Record this as an observation with an unknown cause. Treat previous doser, delivery and refill errors as historical or deliberately injected unless they recur. Read alarms from the Aurelia display.

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

The AI assistant should not answer from vague memory. It should answer from structured project data, measured signals, source PDFs, and test logs.


## Two AI Roles and Generation Evidence

Both roles belong to semester 1: troubleshooting and board-emulation code generation. Semester 2 reuses them with a virtual interface and another board. See the [shared scope](../project/TWO_SEMESTER_SCOPE.md).

For code generation, store board identity/revision, signal direction/type/active state, initial conditions, timestamped input/output traces, scenario/fault definitions and source confidence. Keep model/prompt versions, generated code, manual edits and execution configuration. Label generated outputs as simulated, never measured.

Split complete recordings into generation/tuning and independent validation sets. Do not expose the reserved final set to the generator or use it for repeated tuning. Evaluate state transitions, pulse counts where relevant, timeouts and output sequencing, with capture resolution documented. The AI-generated emulator must react to inputs; replaying a recorded output trace is not sufficient.

Provide a per-board profile for another board. The profile and matching machine/environment model must be adapted and validated. The new generation pipeline is planned functionality, not an existing implemented capability.


## Knowledge Sources

| Source | What It Provides | Trust Level |
|---|---|---|
| PDF facts | Machine specs, part names, electrical codes, manual error messages. | Medium to high, depending on exact model match. |
| Physical board photos | Real connector labels, board revision, component markings. | High after clear photos. |
| Measurements | Actual voltages, signal types, timing, safe test points. | Highest for hardware wiring. |
| Simulation config | Expected behavior of the virtual machine. | High for tests, but only after calibration. |
| Test logs | Actual HIL behavior and injected faults. | High for diagnosis. |
| Team assumptions | Planned behavior not yet confirmed. | Low until validated. |

## Suggested File Structure

```text
knowledge_base/
  machine_profile.md
  source_documents.md
  part_codes.md
  electrical_symbols.md
  board_04900714/
    board_photos_index.md
    connector_map.md
    measured_voltages.md
    component_markings.md
  signals/
    outputs.md
    inputs.md
    flowmeters.md
    level_probe.md
    pressure_temperature.md
  troubleshooting/
    manual_messages.md
    project_rules.md
    fault_injection_rules.md
  tests/
    test_cases.md
    test_logs/
```

This folder does not need to exist immediately. The files in `docs/aurelia-hil/` can be the starting point.

## Evidence Status Labels

| Label | Meaning |
|---|---|
| Confirmed | Verified from exact source or measured on the real board. |
| Found | Present in a PDF or project document but not yet physically checked. |
| To be verified | Needs photo, measurement, or model-specific confirmation. |
| To be measured | Needs multimeter, oscilloscope, or logic analyzer measurement. |
| To be created | Needs design or implementation. |
| Optional | Useful later, not required for first prototype. |
| Missing | Not available yet. |

## AI Rule Format

Use a consistent table for every troubleshooting rule.

| Field | Meaning |
|---|---|
| Symptom | What the user or log sees. |
| Evidence needed | Signals or messages required before diagnosis. |
| Likely causes | Ordered possible causes. |
| Checks | Safe step-by-step checks. |
| Do not do | Unsafe or misleading actions. |
| Source | PDF, measurement, or test log. |
| Confidence | High, medium, low. |

## Test Log Format

Minimum log fields:

| Field | Example |
|---|---|
| `test_id` | `G1_BREW_NORMAL_001` |
| `timestamp` | `2026-07-03T17:30:00+03:00` |
| `machine_state` | `standby`, `group1_brewing`, `filling`, `heating` |
| `expected_outputs` | `PM=1, EV1=1` |
| `actual_outputs` | `PM=1, EV1=0` |
| `simulated_inputs` | `flow1=18 Hz, LP=normal` |
| `fault_injected` | `none`, `no_flow_g1`, `stuck_level_low` |
| `result` | `pass`, `fail`, `needs_review` |
| `ai_diagnosis` | Short explanation and next checks. |

## AI Answer Rules

The AI assistant should follow these rules:

1. Separate PDF facts from measured facts.
2. Warn when a signal has not been measured.
3. Never tell the user to connect high voltage directly to Arduino Mega.
4. For hardware diagnosis, ask for connector, voltage, and test state if missing.
5. When logs disagree with expected behavior, show the exact mismatch first.
6. Prefer simple next checks before component replacement.
7. Include source references such as `MCD parts book`, `Aurelia user manual`, or `Measured on board`.

## Example AI Diagnosis

Symptom: Group 1 brew starts, `EV1` and pump are detected active, but flowmeter 1 pulse count stays zero.

Likely diagnosis:

| Rank | Cause | Check |
|---|---|---|
| 1 | Flowmeter 1 pulse input not connected or wrong polarity | Check flowmeter signal at board input with isolated logic analyzer or oscilloscope. |
| 2 | Simulation pulse generator not running | Confirm `flow1_hz` in log. |
| 3 | Pump or water path not represented correctly | Check virtual pump state and simulated water path. |
| 4 | Board flowmeter input damaged | Test known-good pulse source after wiring is verified. |

Confidence stays medium until the flowmeter signal voltage and pulse format are measured.
