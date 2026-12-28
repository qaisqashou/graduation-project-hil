# ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

**Real board · 19 December 2026.** The operator reports that all functions in the two-group HIL setup work except pump shutoff. **PM stays ON** on both the dashboard and the AC detector LED. [Bench status and evidence](../docs/aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status)

The React dashboard uses Web Serial to communicate with the Arduino Mega. See the [wiring map](../docs/aurelia-hil/20_current_wiring_map.md) for the selected connections.

**Reading the pump indicator.** PM is feedback from the detector. When connected, the dashboard logs `PUMP_CHECK` after two seconds with PM ON and EV1, EV2, EVL and EVHW all OFF. This event records a condition. It does not switch the pump or identify a failed component.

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

1. **Monitor board outputs** (EV1, EVL, EVHW, PM, Heater Enable) read through isolated AC detectors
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
    ├── G1 flow (D5, LCA710) → Aurelia Inputs 26 DOS1 / 25 GND1
    ├── G2 flow (D6) → Aurelia Inputs 23 DOS2 / 22 GND2
    └── Isolated AC detectors → EV1, EVL, EVHW, PM, Heater Enable state
```

The selected temperature contacts are IN1/D3/hot/5 kOhm and IN2/D2/cold/150 kOhm. Dashboard labels and resistor reference constants follow these values. IN3/D4 handles level; IN4-IN14/D30-D40 handle the buttons.

The [flow interface map](../docs/aurelia-hil/20_current_wiring_map.md#flowmeter-interface) distinguishes the current Group 1 setup from older PC817 drawings. The selected external 5 V / 2 A supply powers the single 16-channel relay board and detector logic; Arduino remains USB-powered with a shared logic ground. Detector N1-N5 connect to AC Neutral, separately from this logic ground.

---

## Pages

| Page | Purpose |
|------|---------|
| **Overview** | Quick live health view. Board outputs come from telemetry. The Simulated Boiler cards (Heater Demand, Pressure Switch, pressure, temperature) are calculated and labelled as simulated. |
| **Test Runner** | Run the automatic tests (Group 1 buttons 1–5 and hot water), or step through the 7 documented HIL demo tests. Record Pass/Fail/Needs Review results. |
| **Live Signals** | Engineer signal map. Every signal with direction, pin, interface method, evidence status. |
| **Interactive** | Visual interface of the coffee machine to trigger physical button presses and controls. |
| **Simulation** | Virtual machine state: temperature, pressure, flow rates, pressure switch, Heater Demand. Fault injection. |
| **Logs** | Test evidence log table. Export JSON or CSV for analysis. |
| **AI Diagnostics** | Rule-based diagnosis: mismatch analysis, likely causes, evidence labels, safety warnings. |

On the Interactive page, buttons 1–4 of each group (Single, Double, Long, Two long) run the dose programmed on the Aurelia.
The pour times are reprogrammed on the board as needed, so the dashboard has no fixed dose times.
The Aurelia controls when the dose ends. Press the same button again to stop it early, and once more for a new coffee.
The second press sends the same button to the Aurelia, and the flow goes on until the board closes the valve. If the valve is still open 1.5 seconds later, the page and the log say that the Aurelia did not stop. A second press of buttons 1–4 has not been tested on the real board yet.
Button 5 pours until it is pressed again.
Check the Aurelia display to distinguish normal completion from its 120-second delivery error.
The dashboard renews flow about once per second while the pump and group valve are on and telemetry is live.
The Mega stops brew pulses after 3 seconds without a renewal or sooner when the water path closes.

If the virtual boiler is below 110 °C or 0.4 bar, or the temperature sensor is not Hot, coffee and hot water show a warning and the log keeps it.
The press is still sent, so the real Aurelia decides what happens. A low water level, a refill, a busy group or missing telemetry still hold back buttons 1–4.

The on-screen steam follows the virtual pressure: none below 0.4 bar, weak up to 0.7 bar, then growing to full steam at 0.9 bar.

On the Test Runner page, the automatic tests for buttons 1–4 and hot water press the button once, wait for the board to stop the water and report how long it ran.
The hot-water time (`HOT_WATER_001`) is programmed on the Aurelia, like the doses.
Button 5 (`G1_B5_STOP_001`) pours until it is pressed again, so its test presses it a second time after a random 3–30 seconds.

---

## Serial Protocol

### Incoming from Arduino Mega (telemetry, newline-delimited JSON)

```json
{"t_ms":12345,"pm":1,"ev1":1,"ev2":0,"evl":0,"heater":0,"pressure_switch":"heating_demand","lp":"normal","flow1_hz":18.5,"flow2_hz":0,"pressure_bar":1.2,"temp_c":92.0,"fault":"none"}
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

Valid command values:
- `set_temp`: `"cold"` | `"hot"` | `"missing"`
- `set_lp`: `"full"` | `"low"`
- `set_flow1` / `set_flow2`: `"good"` | `"no_flow"` (good = 18.5 Hz pulses)
- `flow_keepalive` renews channels already armed for brew flow.
- `btn_press`: `"group": "g1" | "g2" | "hw"`, `"btn_index": 0-4`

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
- Isolated pulse generation for flow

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
| Board output monitoring | EV1, EVL, EVHW and PM come from the detector. Heater Enable uses detector channel 4 (Outputs pin 10, L4, SO4, D27) and shows NOT WIRED until the first telemetry arrives. If that channel is disconnected, set `HEATER_ENABLE_WIRED` to `false` in `serialProtocol.js`. EV2 is not wired to the detector and has no Overview card. |
| Temperature sensor emulation | **Real** — relay command sent. Switches from Cold to Hot by itself when the virtual boiler reaches 110 °C, except during a guided test, and is sent again on reconnect. Choosing Cold on a hot boiler cools the virtual boiler to 20 °C, so it heats up for about a minute and the sensor returns to Hot. Choosing Hot on a cold boiler sets it to 110 °C. |
| Water level emulation | **Real** — relay command sent, and sent again on reconnect |
| Flow emulation | **Real** — isolated pulse command sent |
| Heater Demand and pressure switch | **Simulated** — one calculation drives both: ON / HEATING DEMAND below 1.0 bar, OFF / OK at 1.2 bar. No real heater is switched. |
| Virtual boiler physics | **Simulation** — saturated-steam pressure from the virtual temperature. It runs only while board telemetry arrives. Otherwise it pauses and the pages show NOT CONNECTED. It cools slowly when idle, and faster during hot water (EVHW + PM), a Group 1 delivery (EV1 + PM) or while the on-screen wands give steam. The 1.0/1.2 bar limits, the steam pressures and the cooling rates are chosen values, not machine measurements. |
| Machine screen (Interactive page) | **Simulated** — shows the Aurelia messages for the current signals (`displayModel.js`). The real display is not read. Group 2 messages and `BOIL. PROBE C.C.` are not produced. |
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
│   ├── displayModel.js     # Messages on the machine screen
│   ├── boilerModel.js       # Simulated boiler, pressure switch and Heater Demand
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
