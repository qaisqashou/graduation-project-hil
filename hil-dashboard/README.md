# ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

For live read-only Codex observation, start the local collector, pair the bench dashboard under **AI Diagnostics → Live hardware observation**, and use the registered `aurelia_hil` MCP tools. The [Phase 1 operator report](../AI_HARDWARE_INTEGRATION_PHASE_1_REPORT.md) contains the PowerShell startup commands, evidence limits, mock results and supervised physical checklist.

Dashboard for the Nuova Simonelli Aurelia control-board case study.

**Hardware-in-the-Loop (HIL) test and evidence dashboard for the graduation project.**

Current/original wiring authority: [Canonical HIL wiring map](../docs/aurelia-hil/20_current_wiring_map.md). Historical measurement pairs in older notes do not replace this map.

A React + Vite + Tailwind web application that serves as the control room for the HIL test bench connected to a Nuova Simonelli Aurelia espresso machine control board.

---

## Quick Start

```bash
cd hil-dashboard
npm install
npm run dev
```

Open Chrome or Edge at `http://localhost:5174` (Web Serial API requires a Chromium-based browser).

---

## Project Purpose

This dashboard allows the HIL team to:

1. **Monitor board outputs** (EV1, EV2, EVL, PM, Heater) read through isolated AC detectors
2. **Control simulated board inputs** (temperature sensor, water level probe, flowmeters) sent via the Arduino Mega HIL hardware
3. **Run documented test cases** and record pass/fail evidence
4. **Log all test events** and export them for AI diagnosis input
5. **Run rule-based AI diagnosis** to explain failures from evidence

---

## Architecture

```
Browser (Chrome/Edge)
    │
    │  Web Serial API (115200 baud)
    │
Arduino Mega (HIL hardware)
    │
    ├── Temperature relay → NTC pins (pin 18 - pin 15)
    ├── Level relay → LP dry contact (pin 13 - pin 14)
    ├── G1 optocoupler (PC817) → OUT1/G to pin 26 DOS1 / pin 25 GND1
    ├── G2 optocoupler (PC817) → OUT2/G to pin 23 DOS2 / pin 22 GND2
    └── Isolated AC detectors → EV1, EV2, EVL, PM, Heater state
```

The selected temperature contacts are IN1/D3/hot/5 kOhm and IN2/D2/cold/150 kOhm. Dashboard labels and resistor reference constants follow these values. IN3/D4 handles level; IN4-IN14/D30-D40 handle the buttons.

The PC817 input pairs use Arduino D5/D6 and input GND, without a separate VCC feed. Pin 27 is unused by the emulator. Verify output topology, jumpers and board pulse-to-ground acceptance before powered connection. The selected external 5 V / 2 A supply powers the single 16-channel relay board and detector logic; Arduino remains USB-powered with a shared logic ground. Detector N1-N5 connect to AC Neutral, separately from this logic ground.

---

## Pages

| Page | Purpose |
|------|---------|
| **Overview** | Quick live health view. All status indicators come from real state — no fake green lights. |
| **Test Runner** | Run the 7 documented HIL demo tests step-by-step. Record Pass/Fail/Needs Review results. |
| **Live Signals** | Engineer signal map. Every signal with direction, pin, interface method, evidence status. |
| **Interactive** | Visual interface of the coffee machine to trigger physical button presses and controls. |
| **Simulation** | Virtual machine state: temperature, pressure, flow rates, pressure switch. Fault injection. |
| **Logs** | Test evidence log table. Export JSON or CSV for analysis. |
| **AI Diagnostics** | Rule-based diagnosis: mismatch analysis, likely causes, evidence labels, safety warnings. |

On the Interactive page, **Group 1, Button 1 (Single) runs for 3 minutes (180 seconds)**,
counted from detection of the group valve and pump turning on. Stop can end it early.
Group 2 Single remains 4 seconds; Double and Long remain 8 and 12 seconds.
The Arduino's 250 ms button relay pulse only emulates a momentary press. The dashboard
controls the delivery timer. If the real board closes its valve or stops its pump earlier,
the dashboard records **Needs Review**. Check the Aurelia display to distinguish a completed
stored dose from a doser alarm. A **Pass** after a requested Stop covers only the observed
generator and detector response. The HIL has no alarm input.

---

## Serial Protocol

### Incoming from Arduino Mega (telemetry, newline-delimited JSON)

```json
{"t_ms":12345,"pm":1,"ev1":1,"ev2":0,"evl":0,"evhw":0,"heater":0,"pressure_switch":"unknown","lp":"full","flow1_hz":18.5185,"flow2_hz":0,"flow1_mode":"good","flow2_mode":"no_flow","pressure_bar":0,"temp_c":92,"fault":"unknown"}
```

### Outgoing commands to Arduino Mega

```json
{"cmd":"set_temp","value":"hot"}
{"cmd":"set_lp","value":"full"}
{"cmd":"set_flow1","value":"good"}
{"cmd":"set_flow2","value":"no_flow"}
{"cmd":"flow_keepalive"}
{"cmd":"btn_press","group":"g1","btn_index":0}
```

Valid command values

- `set_temp`: `"cold"` | `"hot"` | `"missing"`
- `set_lp`: `"full"` | `"low"`
- `set_flow1` and `set_flow2` accept `good`, `no_flow` and `meter_test`. Normal flow arms the channel. The Mega generates pulses with a 27 ms half-period (about 18.52 Hz) while PM and the matching group valve are active. Once either turns off during delivery, a new command is required to restart.
- The dashboard sends `flow_keepalive` on receipt of telemetry. A normal channel disarms after 3 seconds without a keepalive or a new command for that channel. This stops the emulated pulses. The Aurelia controls the pump and valves.
- `btn_press`: `"group": "g1" | "g2" | "hw"`, `"btn_index": 0-4`

For a slow Group 1 meter check, use Serial Monitor at 115200 baud with newline enabled and the dashboard port closed. Send `{"cmd":"set_flow1","value":"meter_test"}`. D5 alternates every 2 seconds for 12 seconds regardless of the detector inputs. Send `{"cmd":"set_flow1","value":"no_flow"}` to end the check early. Use normal mode for the brew test.

The reported Hz is the nominal rate of the active Mega generator. The PC817 board-side voltage and the pulses counted by the Aurelia still require bench verification.

---

## Connecting to Arduino Mega Safely

> **IMPORTANT**: This dashboard does NOT connect directly to the espresso machine board.  
> It connects only to the Arduino Mega HIL hardware through USB Serial.

1. Connect the Arduino Mega to the Raspberry Pi 5 (or development laptop) via USB.
2. Open Chrome or Edge. Navigate to the dashboard.
3. Click the **link icon** in the top-right to open the Web Serial port selector.
4. Select the Arduino Mega COM port (115200 baud).

The Arduino Mega firmware translates dashboard commands into:
- Relay switching for temperature (resistor selection)
- Relay switching for water level (dry contact)
- Optocoupler pulse generation for flow

---

## HIL Test Cases (First Demo Set)

| ID | Name | Fault Mode |
|----|------|-----------|
| `POWER_ON_001` | Power On Sequence | None |
| `G1_BREW_001` | Group 1 Normal Brew | None |
| `G2_BREW_001` | Group 2 Normal Brew | None |
| `G1_NO_FLOW_001` | Group 1 No Flow Fault | `no_flow_g1` |
| `LEVEL_LOW_001` | Water Level Low | `level_low` |
| `LEVEL_STUCK_LOW_001` | Level Stuck Low Fault | `level_stuck` |
| `HEATER_NO_RISE_001` | Heater No Rise Fault | `heater_no_rise` |

---

## What Is Real vs Placeholder

| Feature | Status |
|---------|--------|
| Web Serial connection | **Real** — connects to Arduino Mega |
| Board output monitoring (EV1/EV2/EVL/PM/Heater) | **Real** — via serial telemetry (requires firmware) |
| Temperature sensor emulation | **Real** — relay command sent |
| Water level emulation | **Real** — relay command sent |
| Flow emulation | **Real** — optocoupler pulse command sent |
| Pressure switch state | **Computed** — from virtual boiler temperature |
| Virtual boiler physics | **Simulation** — temperature/pressure computed client-side |
| Test logs and export | **Real** — stored in React state, export to JSON/CSV |
| AI Diagnostics | **Rule-based** — no AI API yet |
| Button emulation (G1/G2/HW) | **Real** — via `btn_press` command to Arduino relays on Interactive page |
| Low-flow / SLOW_FLOW | **Deferred** — board threshold not yet measured |

---

## Development

```bash
npm run dev      # dev server
npm run build    # production build
npm run lint     # lint check
```

---

## Files

```
src/
├── context/
│   └── HilContext.jsx       # Central HIL state (useReducer + physics tick + serial)
├── domain/
│   ├── serialProtocol.js    # Message format, parser, command builder
│   ├── testCases.js         # 7 documented HIL test cases
│   └── diagnosisRules.js    # Rule-based diagnosis engine
├── hooks/
│   └── useSerial.js         # Web Serial API hook
├── components/
│   ├── Dashboard.jsx        # Page 1: Overview
│   ├── TestRunner.jsx       # Page 2: Test Runner
│   ├── LiveSignals.jsx      # Page 3: Live Signals
│   ├── Interactive.jsx      # Page 4: Interactive
│   ├── Simulation.jsx       # Page 5: Simulation
│   ├── Logs.jsx             # Page 6: Logs
│   ├── AIDiagnostics.jsx    # Page 7: AI Diagnostics
│   └── Sidebar.jsx          # Navigation sidebar
└── App.jsx                  # Router + HilProvider root
```

---

## Safety

All AC mains voltage signals (EV1, EV2, EVL, PM, Heater) are read through isolated optocoupler detectors only. **Never probe these terminals directly under live voltage.** Refer to `15_arduino_connection.md` for the full hardware isolation plan.
