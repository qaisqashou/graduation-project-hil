# Missing Measurements Before Travel

> **Pre-travel archive.** The checklist records what the team wanted to capture on the complete machine. For the operational board and the one remaining pump issue see [current bench status](10_test_scenarios_and_fault_injection.md#current-bench-status).

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

The team prepared this checklist to capture measurements that require the complete machine and original sensors.

## Safety Rule

Do not connect Arduino Mega, Raspberry Pi, USB logic analyzer, or laptop directly to the board during these tests. Use the multimeter in voltage mode for powered tests. Use resistance mode only when the machine is powered off and unplugged.

## Already Measured

| Area | Confirmed Data |
|---|---|
| Board supply | `PWR1` to `PWR2` = 234.4 VAC |
| Refill output | During refill attempt, `EVL` pin 6 = 234.4 VAC |
| Pump output | During refill attempt, `PM` pin 5 = 234.4 VAC |
| Refill timeout | About 01:32.17 from startup to `REFILL ERROR` when `LP` is not satisfied |
| Group 1 output | During heating, Group 1 pressed: `EV1` pin 1 = 233.7 VAC, `PM` pin 5 = 233.6 VAC |
| Group 2 output | During heating, Group 2 pressed: `EV2` pin 2 = 233.3 VAC, `PM` pin 5 = 233.5 VAC |
| Flowmeter supply | Pin 27 `+12` to `GND1`/`GND2` = 12.11 VDC |
| Flowmeter idle | `DOS1` and `DOS2` idle around 11.43 VDC |
| Level input open/invalid | `LP` pin 13 to `GND` pin 14 = 1.949 VAC, 0.002 VDC |
| Level input forced valid | `LP` pin 13 grounded; `LP` to `GND` = 0.007 VAC, 0.001 VDC; no refill error |
| Temperature sensor wiring | Blue wire = pin 18, brown wire = pin 15 |
| Temperature sensor powered | Pin 18 to pin 15 = 4.416 VDC while heating |
| Temperature sensor resistance | Disconnected sensor = 195.8 kOhms; warmed by hand dropped from about 181 kOhms to 163.5 kOhms |

## Bench state before travel

2026-08-27 bench setup with board connected, heat sensor connected, and `LP` grounded:

```text
Power ON display message: Heating
After 2 minutes: REFILL ERROR = no
After 2 minutes: Heating = yes
```

Interpretation:

```text
The current bench setup is stable enough to continue documentation and connector mapping.
The refill timeout remains cleared when `LP` is grounded.
```

## Priorities before travel

### 1. Heater Output / Heater Command

This is the biggest missing output for the HIL project.

Only measure this if the heater output, relay, contactor, or safe control point is clearly identified. Do not probe unknown high-current heater terminals.

```text
Display state: heating
HE / heater command point to Neutral = ___ VAC
HE / heater command point after heating stops = ___ VAC
Where measured:
Wire color / connector:
Notes:
```

Installed heater wiring explanation collected on 2026-08-27:

```text
Reported wire roles:
Yellow = phase
White = phase
Red = phase
Blue = neutral

Expected while heating, not yet measured:
Yellow phase to Blue neutral = ~240 VAC
White phase to Blue neutral = ~240 VAC
Red phase to Blue neutral = ~240 VAC

Interpretation:
The heater appears to be wired as three phase feeds plus neutral.
These expected voltage values came from wiring explanation, not multimeter measurement.
Actual heater voltage while heating is still missing.
Final HIL sensing should still use an isolated AC detector or a safe relay/contactor command point.
```

Live heater voltage checklist to complete later before travel, only when the machine is fully assembled/on and the heater terminals are safe to access:

```text
Display state: heating
Machine state: completely on / normal working setup

Phase to neutral:
Yellow phase to Blue neutral = ___ VAC
White phase to Blue neutral = ___ VAC
Red phase to Blue neutral = ___ VAC

Phase to phase:
Yellow to White = ___ VAC
White to Red = ___ VAC
Red to Yellow = ___ VAC

Heater energized? yes / no
Notes:
```

If there is a relay/contactor coil for the heater, prefer measuring the coil/control side rather than the heater load terminals.

Disconnected heater element resistance map collected on 2026-08-27:

```text
Terminal labels used:
Top row:    T1   T2   T3
Bottom row: B1   B2   B3

Measured resistance:
T1 to B1 = 0.8 ohms
T2 to B2 = 37.4 ohms
T3 to B3 = 73.7 ohms

T1 to T2 = 0.8 ohms
T2 to T3 = 36.9 ohms
T1 to T3 = 36.8 ohms

B1 to B2 = 37.2 ohms
B2 to B3 = 74.1 ohms
B1 to B3 = 37.7 ohms

Observed bridges:
T1, T2, and B1 are bridged/common.
```

Interpretation:

```text
T1/T2/B1 readings around 0.8 ohms are bridge/common-path readings.
The actual heater paths appear to be around 37 ohms and 74 ohms depending on terminal pair.
This is heater element resistance only; it does not yet identify the board heater-command output.
```

### 2. Real Flowmeter Pulse Behavior

This is only possible on a working machine with flowmeters connected and water flowing.

Use DC voltage mode first. A multimeter may not show pulses clearly, but fluctuation is useful evidence.

```text
Machine state: Group 1 brewing with real water flow
DOS1 to GND1 = ___ VDC
Does reading fluctuate? yes / no / unclear
Display message:
Notes:
```

```text
Machine state: Group 2 brewing with real water flow
DOS2 to GND2 = ___ VDC
Does reading fluctuate? yes / no / unclear
Display message:
Notes:
```

If an oscilloscope is available later, capture pulse voltage, frequency, polarity, and duty cycle. Do this only after confirming safe ground/reference.

### 3. Real Level Probe Wiring

The project currently proves that grounding `LP` clears the refill error, but the real water-level sensor/probe wiring still needs to be documented if accessible.

```text
Real level probe wire count:
Wire colors:
Board pin(s):
Does probe contact boiler water? yes / no / unknown
Does probe use machine body/boiler as reference? yes / no / unknown
Photo taken? yes / no
```

If safe and easy with the machine powered off and unplugged:

```text
Real level probe disconnected resistance:
Probe wire to boiler/body ground = ___ ohms / kOhms / MOhms
Probe wire to board GND pin 14 = ___ ohms / kOhms / MOhms
```

Do not permanently short `LP` to ground until the final emulator circuit is chosen. Use relay/contact isolation later.

### 4. Connector And Wire-Color Map

Take photos and write wire colors for these pins. This is critical because the loose board alone will not tell the whole harness story.

| Pin | Signal | Wire Color / Notes |
|---|---|---|
| 1 | `EV1` | TBD |
| 2 | `EV2` | TBD |
| 5 | `PM` | TBD |
| 6 | `EVL` | TBD |
| 10 | `ON/OFF` | TBD |
| 12 | `EVV` | TBD |
| 13 | `LP` | TBD |
| 14 | `GND` | TBD |
| 15 | `TP` / brown temperature wire | Brown |
| 18 | 5 V line / blue temperature wire | Blue |
| 22 | `GND2` | TBD |
| 23 | `DOS2` | TBD |
| 25 | `GND1` | TBD |
| 26 | `DOS1` / `POS1` candidate | TBD |
| 27 | `+12` | TBD |

### 5. Photos To Capture

| Photo | Why |
|---|---|
| Full machine label | Confirms exact model, voltage, group count |
| Board connected in working machine | Shows harness orientation |
| Right 13-27 connector close-up with wires | Needed for `LP`, `TP`, `DOS`, grounds, `+12` |
| Left 1-12 connector close-up with wires | Needed for output mapping |
| Heater relay/contactor/heater wiring | Needed for `HE` command measurement |
| Flowmeter connectors and wire colors | Needed for pulse emulator design |
| Level probe physical mounting | Needed for LP emulator design |
| Temperature probe physical mounting | Needed for TP emulator design |

### 6. Button Panel / 20-Pin Flat Cable Mapping

The group and function buttons are also simulated inputs in the final HIL system. The physical machine uses button boards connected by a 20-pin flat cable chain.

Known from photos:

```text
Group 1 button board DIP:
1 ON, 2 OFF, 3 OFF, 4 OFF, 5 ON, 6 OFF, 7 OFF, 8 OFF

Group 2 button board DIP:
1 OFF, 2 ON, 3 OFF, 4 OFF, 5 OFF, 6 ON, 7 OFF, 8 OFF
```

Verified 20-pin button mapping:

```text
Pin 1  = red-stripe side / common for asterisk (*) buttons
Pin 2  = common for hash (#) buttons
Pin 3  = common for square buttons
Pin 12 = common for triangle buttons
Pin 13 = common for empty-set / hot-water type buttons

G1.1 (*)        = pin 1  to pin 5
G1.2 triangle   = pin 12 to pin 5
G1.3 square     = pin 3  to pin 5
G1.4 (#)        = pin 2  to pin 5
G1.5 (*)        = pin 1  to pin 7

G2.1 (*)        = pin 1  to pin 16
G2.2 triangle   = pin 12 to pin 16
G2.3 square     = pin 3  to pin 16
G2.4 (#)        = pin 2  to pin 16
G2.5 (*)        = pin 1  to pin 18

Hot Water       = pin 13 to pin 17
```

This was verified by shorting the common pin to the related button line and confirming that the real machine reacted as the selected button.

Still useful before travel:

```text
20-pin cable orientation photo = yes / no
Group 1 board connector photo = yes / no
Group 2 board connector photo = yes / no
Service/function board connector photo = yes / no
Steam/service button active pins = optional
Other service/function buttons = optional
```

Do not connect Arduino GPIO directly to the 20-pin cable. Use relay dry contacts across the verified button pairs.

## Minimum Data Needed Before Travel

If time is short, collect only these:

1. Photos of the full board front/back and every connector close-up.
2. Photos of flowmeter, level probe, temperature probe, pressure switch, contactor, and heater wiring.
3. Real harness wire colors for pins 1, 2, 5, 6, 13, 14, 15, 18, 22, 23, 25, 26, and 27.
4. Button panel 20-pin cable photos and DIP switch settings.
5. Optional: refill behavior while fully connected and steam/pressure behavior during steam use.

## HIL Design Impact

| Measured Area | HIL Circuit Direction |
|---|---|
| `EV1`, `EV2`, `PM`, `EVL` | Isolated 230 VAC input sensing |
| `DOS1`, `DOS2` | Isolated/open-collector pulse generator, idle-high around 12 V |
| `LP` | Relay/contact-style emulator to ground, current still to confirm |
| Temperature sensor | High-resistance NTC-style emulator or resistor network |
| Heater command | Use isolated AC sensing on the pressure-switch behavior: about 228-237 VAC while heating, 0 VAC when ready |
| Button panels / 20-pin flat cable | Verified matrix-style pairs; emulate with relay dry contacts across the selected pair |
