# Electrical Symbols And Important Parts

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

## Electrical Diagram Codes

The Aurelia electrical diagrams define these codes for the machine family. Use them as shared names in the simulation, wiring tables, AI rules, and test logs.

| Code | Meaning | Appears In | Project Use | Status |
|---|---|---|---|---|
| `MS` | Main switch | S / Plus / V | Power path and safety state. | Found |
| `R` | Relay | S / Plus / V | Heater or power control path. | Found |
| `P` | Pressostat | S / Plus / V | Boiler pressure feedback or pressure control reference. | Found, verify type |
| `PM` | Pump motor | S / Plus / V | Pump output state and water-flow model. | Found |
| `HE` | Boiler heater element | S / Plus / V | Boiler heating model and heater fault tests. | Found |
| `TE` | Thermostat | S / Plus / V | Heating safety and overtemperature behavior. | Found |
| `LP` | Level probe | S / Plus / V | Boiler low/full feedback simulation. | Found |
| `TP` | Temperature probe | Plus / V | Temperature feedback if the target machine uses it. | To verify |
| `EV1` | Solenoid valve group 1 | S / Plus / V | Group 1 brew valve output. | Found |
| `EV2` | Solenoid valve group 2 | S / Plus / V | Group 2 brew valve output. | Found |
| `EV3` | Solenoid valve group 3 | S / Plus / V | Not in first 2GR prototype unless connected. | Optional |
| `EV4` | Solenoid valve group 4 | S / Plus / V | Not in first 2GR prototype unless connected. | Optional |
| `EVHW` | Solenoid valve mixer | S / Plus / V | Hot water or mixer model. | Optional first version |
| `EVC` | Cup-warmer output | S / Plus / V | Optional output test. | Optional |
| `EVL` | Solenoid valve level | S / Plus / V | Boiler filling output. | Found |

## Important MCD 09-2019 Parts

| Part Code | Description In Source | Model Note | HIL Relevance |
|---|---|---|---|
| `01300005` | Volumetric pump 100 Lt/h | Aurelia 2 | Pump flow model and pump output testing. |
| `01300006` | Volumetric pump 200 Lt/h | Aurelia 3 | Useful comparison only; likely not for 2GR target. |
| `04000244` | 3 pole connecting cable RAST 2.5/Molex, L = 800 mm, for pressure | Both | Possible pressure-sensor or pressostat harness clue. |
| `04000352` | 20 W cable connector pushbutton Aurelia Plus 2GR | Aurelia 2 | Touchpad/button wiring clue. |
| `04000382` | Base wiring system Aurelia 09 Plus 2GR | Aurelia 2 | Best wiring-harness clue for 2GR MCD/Plus. |
| `04000383` | Base wiring system Aurelia 09 Plus 3-4GR | Aurelia 3 | Helps compare unused 3/4 group wiring. |
| `04100012` | 2 way EV 1/4 1/4 220-230 V 50/60 Hz | Both | Possible level or mixer valve type. |
| `04100017` | 3 way EV down 1/8 220-230 V 50/60 Hz | Both | Likely group valve family clue. |
| `04100022` | 2 ways solenoid 1/4 F.3 220/230 V 50/60 Hz | Both | Solenoid supply and load-voltage clue. |
| `04200019` | Electronic relay 25 A 230 V UL | Both | Heater or high-current control path. |
| `04200057` | On/off switch 10 A UL 22x19 | Both | Main/user switch part. |
| `04200095` | Static contactors assembly 25 A - 250 V | Both | Heater power-control path. |
| `04500034` | Electric motor 230 V 50/60 Hz | Both | Pump motor/load side clue. |
| `04900027` | Flowmeter | Both | Required for dosing pulse simulation. |
| `04900702` | Touchpad G/S 4 buttons programmable color 432c | Both | User input hardware clue. |
| `04900704` | Service circuit 2 LED without steam button | Both | Service buttons/interface. |
| `04900706` | Pouring circuit 5 buttons G/S | Both | Brew button board. |
| `04900712` | Blue card display Aurelia | Both | Display module. |
| `04900814` | Electronic control unit Digit Plus 3-4 GR | Both in MCD list | Previous MCD/price-list candidate; not the selected board under test. |
| `09000005` | Water level sensor | Both | Boiler level feedback. |
| `09100009` | Pressure gauge Aurelia WBC | Both | Visual pressure reference, not necessarily electronic input. |
| `09200018` | Pressure transducer R1 without lead | Both | Possible pressure feedback part; verify if installed. |
| `09500004` | Automatic thermostat 135 C | Both | Safety thermostat clue. |
| `14100031` | Heating element 4500 W | Aurelia 2 | Heater load for 2GR model. |
| `14100012` | Heating element 5000 W | Aurelia 3 | Not first target; useful comparison. |
| `98010030` | Combined level Aurelia-Appia | Both | Boiler level assembly clue. |
| `98030052` | Boiler 2GR D.180 LT11 Aurelia | Aurelia 2 | Boiler volume/model clue. |
| `98030061` | Crosspiece tap + EV level Aurelia | Both | Boiler fill/level hydraulic assembly clue. |
| `98030096` | 3/8-1/8 tube boiler-pressure sensor | Both | Pressure-sensing plumbing clue. |

## Selected Board Evidence

| Source | Part Code | Description | HIL Relevance |
|---|---|---|---|
| User screenshot | `04900714` / `8NS00714` | Nuova Simonelli Aurelia Plus electronic device 3/4GRP, 230VAC 50/60Hz | Selected board under test. |
| Aurelia 2008 spare-parts book | `04900714` | Main electronic unit Aurelia Plus 3/4GR | Confirms board-family identity. |
| 2023 Simonelli price list | `04900714.T` | Main electronic unit Aurelia Plus 2/3/4 group with timer | Related timer variant only; do not treat as selected unless the physical label includes `.T`. |
| MCD 09-2019 spare-parts book | `04900814` | Electronic control unit Digit Plus 3-4 GR | Comparison only; no longer the selected board. |

## Component Roles For HIL

| Machine Part | Board Direction | Simulation Role | Measurement Needed |
|---|---|---|---|
| Pump motor `PM` | Board output | Brew flow requires PM and an open group valve. | Track [PM shutoff](10_test_scenarios_and_fault_injection.md#pump-evidence) separately from valve closure. |
| Group valves `EV1`, `EV2` | Board outputs | Opens virtual path for Group 1 or Group 2 brewing. | Output voltage, connector/pin, active state. |
| Flowmeters | Board inputs | Send pulses while virtual water flows. | Pulse voltage, pulse polarity, frequency per volume. |
| Level probe `LP` | Board input | Report boiler low/full state. | Conductivity/resistance/logic behavior. |
| Level valve `EVL` | Board output | Fill virtual boiler when level is low. | Output voltage, connector/pin, timing. |
| Heater `HE` | Board output through relay/contactor | Increase virtual boiler pressure/temperature. | Safe control-side test point. |
| Pressostat or pressure transducer | Board input/control path | Stop/allow heating according to pressure. | Identify switch versus analog transducer. |
| Thermostat `TE` | Safety/control path | Overtemperature safety and pressure error rules. | Wiring role and reset behavior. |
| Touchpads/buttons | Board input | Start tests and group selections. | Signal levels and active polarity. |
| Display | Board output/interface | Optional status or error observation. | Connector and communication type. |



