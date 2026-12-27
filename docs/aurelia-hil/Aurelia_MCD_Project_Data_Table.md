# Nuova Simonelli Aurelia MCD 2 Group - Organized Project Data

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

**19 December 2026.** The operator reports all functions working on the two-group bench except pump shutoff. [Current bench status](10_test_scenarios_and_fault_injection.md#current-bench-status)

## Update Note

This version was updated after checking the converted PDFs in `docs/references/transcripts` and extracted text in `tmp/pdfs`. The PDF check confirms several machine specifications, MCD part codes, wiring-harness part codes, component names, and manual alarm messages that were previously only general or unclear.

Latest board decision: the selected main board is now `04900714` (`8NS00714` in the user-provided screenshot), described as a Nuova Simonelli Aurelia Plus electronic device / main electronic unit for 3/4 groups at 230VAC 50/60Hz. The older `04900814` Digit Plus board remains comparison evidence only.

Latest HIL scope decision: the `04900714` main board is the only original espresso-machine component required in the loop; Arduino, protected circuits and the host are physical test equipment. The pump, solenoid valves, heater, boiler, water path, flowmeters, level probe, pressure feedback, temperature feedback, touchpad/buttons, and machine behavior are simulated or emulated through protected interface circuits.

Use the [wiring map](20_current_wiring_map.md) for selected terminals and the [measurement records](11_data_collection_checklists.md) for voltages. PDF specifications alone cannot establish safe test points.

---

## Status Legend

**Reported working** describes the experience of the operator. Formal test results apply to the individual runs listed in the [bench record](10_test_scenarios_and_fault_injection.md).

| Standard Status | Meaning |
|---|---|
| Confirmed | We are sure this information is correct and can be used directly. |
| Found | The document or source exists and is available. |
| To be verified | The information exists, but it must be confirmed from the real board, photo, document, or inspection. |
| To be implemented | This is part of the project plan, but it has not been built or programmed yet. |
| To be measured | This value or behavior must be measured using tools such as a multimeter, oscilloscope, or logic analyzer. |
| To be created | This data, file, rule, diagram, software module, or table must be created by the team. |
| To validate | This rule or assumption must be tested before saying it is correct. |
| Missing | The information is not available yet. |
| Optional | Useful, but not required for the first version of the project. |

---

## 1. Complete / Confirmed Data

These are the details that are already known and can be used directly in the project documentation.

| Category | Data Item | Value / Description | Status Details | Standard Status | Use in Project |
|---|---|---|---|---|---|
| Machine Identification | Machine brand | Nuova Simonelli | Confirmed | Confirmed | Main machine identity |
| Machine Identification | Machine model | Aurelia MCD | Confirmed | Confirmed | Defines the exact target machine family |
| Machine Identification | Machine version | MCD Version 09-2019 | Confirmed from document | Confirmed | Used for correct parts and wiring references |
| Machine Identification | Number of groups | 2 Group | Confirmed by user and supported by the 2 group spec sheet | Confirmed | Simulation will model Group 1 and Group 2 only |
| Machine Identification | Machine type | Commercial espresso machine | Confirmed | Confirmed | Defines the simulated physical system |
| Machine Specifications | Electrical supply | 220 V, voltage range 208-240 V | Found in Aurelia 2 Group Spec Sheet | Found | Defines power requirement and reinforces isolation/safety requirements |
| Machine Specifications | Power | 4500 W | Found in spec sheet and user manual | Found | Helps size heater/load simulation and safety notes |
| Machine Specifications | Current draw | 21 A | Found in Aurelia 2 Group Spec Sheet | Found | Reinforces that load wiring is not MCU-safe |
| Machine Specifications | Water requirements | 3/8 inch cold water line, minimum 35 GPH, maximum 70 PSI / 5 BAR, hardness max 3 gpg / 50 ppm | Found in Aurelia 2 Group Spec Sheet | Found | Useful for simulation assumptions and project report |
| Machine Specifications | 2GR boiler | 98030052 Boiler 2GR D.180 LT11 Aurelia / 980300520000000000 combined boiler 2GR D.180 LT.11 | Found in MCD 09-2019 parts book | Found | Useful for boiler model and parts knowledge base |
| Control Board | Selected board code | 04900714 / 8NS00714, Aurelia Plus 3/4GR | Sticker photos confirm 04900714, AVR4VIP-220V, Rel. 6.3 | Confirmed | Main controller board for the HIL system |
| Control Board | Board role | Main electronic control unit | Confirmed by board type | Confirmed | Generates output commands and reads emulated board inputs |
| Public Documents | MCD spare parts book | Aurelia MCD Version 09-2019 | Found | Found | Parts list and component codes |
| Public Documents | Aurelia electrical diagram | Uploaded PDF includes Aurelia S, Aurelia Plus, and Aurelia V electric system diagrams | Found | Found | Main source for machine electrical components and wiring reference |
| Public Documents | Digit-V manual | Operation, programming, messages, alarms | Found / available | Found | Source for error messages and machine behavior |
| Public Documents | Semi-Vol manual | Semi-automatic operation reference | Found / optional | Optional | Useful only if semi-vol version applies |
| Public Documents | Parts book | Aurelia parts and electrical components | Found | Found | Component database |
| Public Documents | 2 group spec sheet | Aurelia 2 Group Spec Sheet | Found | Found | Confirms 208-240 V range, 4500 W, 21 A, water flow, pressure, size, and weight |
| Public Documents | Brochure | General machine information | Found / low priority | Optional | Not important for troubleshooting |
| Project Architecture | Main concept | Real control board connected to simulated machine/emulator interface | Confirmed project idea | Confirmed | Hardware-in-the-loop testing |
| Project Architecture | Physical HIL hardware | Board `04900714` is the original machine component under test; surrounding sensors/loads are emulated and the test interface remains physical | User-confirmed project decision | Confirmed | Keeps the prototype focused on board behavior without requiring the full machine |
| Project Architecture | Interface device | Arduino Mega | Mega running the HIL sketch | In use | Bridge between control board and simulation |
| Project Architecture | Computer | Laptop first, Raspberry Pi optional | Dashboard host | In use | Runs simulation and AI assistant |
| Project Architecture | Communication | USB Serial | Web Serial at 115200 baud | In use | Sends data between Arduino Mega and computer |
| Project Architecture | AI assistant | Evidence-based troubleshooting plus board-emulation code generation from documents, signal definitions and measured traces | Local rules and generated emulator candidate | Evaluation separate | Explain faults and produce code for independent validation |
| Project Architecture | Board emulator and adapter | Semester 1: runnable generated code on separate hardware connected to the physical interface through a suitable I/O adapter | Firmware built and replayed on host | Physical validation separate | Compare selected behavior with real-board tests |
| Project Architecture | Virtual interface | Semester 2: software signal mapping, communication and relevant timing | Expanded scope | To be implemented | Fully virtual tests with the generated controller |
| Project Architecture | Another-board workflow | Semester 2: new board data, profile and matching machine model | Expanded scope | To be implemented | Demonstrate reuse with independent validation |
| Project Architecture | Simulation type | Coffee machine digital twin / virtual machine | React dashboard and machine model | Implemented | Replaces the complete physical machine during testing |
| Safety Rule | High voltage handling | Do not connect 208-240 V, 220 V, 230 V, pump, heater, relay, or solenoid load wiring directly to Arduino Mega, Raspberry Pi, USB, or laptop. In the HIL rig, read board commands through isolation and emulate loads instead. | Required; supported by spec sheet and part voltage ratings | Confirmed | Prevents damage and danger |

---

## 2. Electrical Diagram Signal Codes From Uploaded PDF

This table extracts the useful component codes from the uploaded Aurelia electrical diagram. These codes can be used in the simulation, wiring table, AI knowledge base, and troubleshooting rules.

| Code | Meaning in Electrical Diagram | Appears In | Standard Status | Use in Project |
|---|---|---|---|---|
| MS | Main Switch | Aurelia S / Plus / V | Found | Power-on reference and safety path |
| R | Relay | Aurelia S / Plus / V | Found | Power or heater control troubleshooting |
| P | Pressostat | Aurelia S / Plus / V | Found | Boiler pressure control feedback |
| PM | Pump Motor | Aurelia S / Plus / V | Found | Pump output simulation and troubleshooting |
| HE | Heater Element | Aurelia S / Plus / V | Found | Boiler heating simulation and troubleshooting |
| TE | Thermostat | Aurelia S / Plus / V | Found | Heating safety / temperature protection reference |
| LP | Level Probe | Aurelia S / Plus / V | Found | Boiler water level feedback |
| TP | Temperature Probe | Aurelia Plus / V; older Aurelia parts list includes NTC probe 04900154, but target board/machine use is not proven | To be verified | Temperature feedback only if the board expects it |
| EV1 | Solenoid Valve Unit 1 | Aurelia S / Plus / V | Found | Group 1 brewing simulation |
| EV2 | Solenoid Valve Unit 2 | Aurelia S / Plus / V | Found | Group 2 brewing simulation |
| EV3 | Solenoid Valve Unit 3 | Aurelia S / Plus / V | Optional | Optional / probably unused for 2-group machine |
| EV4 | Solenoid Valve Unit 4 | Aurelia S / Plus / V | Optional | Optional / probably unused for 2-group machine |
| EVHW | Solenoid Valve Mixer | Aurelia S / Plus / V | Found | Hot water / mixer valve simulation if included |
| EVC | Cup-warmer Output | Aurelia S / Plus / V | Optional | Optional output for later testing |
| EVL | Solenoid Valve Level | Aurelia S / Plus / V | Found | Boiler filling simulation and troubleshooting |

### Important note

For the 2-group Aurelia MCD machine, **EV1** and **EV2** are the main group solenoid valves to simulate. **EV3** and **EV4** exist in the diagram for 3/4 group versions, but they should be treated as optional or unused until board connector mapping confirms otherwise.

---

## 2A. PDF Cross-Check Findings

These rows show data that was found in the PDFs after checking `docs/references/transcripts` and `tmp/pdfs`. A row marked "Found" means the part name/code or manual message exists in the PDFs. It does **not** mean the board connector, pin, live voltage, or safe test point is already known.

| Area | PDF-Confirmed Data | Source | Status After PDF Check | Remaining Work |
|---|---|---|---|---|
| Machine specifications | 220 V supply with 208-240 V range, 4500 W, 21 A, 35 GPH minimum water flow, 70 PSI / 5 BAR maximum line pressure | Aurelia 2 Group Spec Sheet | Found | Use for report and safety notes; do not connect load wiring to MCU hardware |
| Selected control board | 04900714 = Aurelia Plus 3/4GR main electronic unit; screenshot shows 8NS00714, original code 04900714, 230VAC 50/60Hz | User screenshot + Aurelia 2008 parts book | Found | Confirm physical board sticker, revision, connector labels, and whether `.T` timer variant applies |
| Previous control board candidate | 04900814 = Electronic Unit Digit Plus 3-4 GR | MCD 09-2019 parts book and 2023 price list | Found | Keep as comparison only; no longer the selected board under test |
| 2GR wiring harness | 04000382 = Base Wiring System Aurelia 09 Plus 2GR | MCD 09-2019 parts book | Found | Trace real harness to connector/pin map |
| 3-4GR wiring harness | 04000383 = Base Wiring System Aurelia 09 Plus 3-4GR | MCD 09-2019 parts book | Found | Use only for comparison; do not assume it applies to the 2GR harness |
| Pump | 01300005 = Volumetric Pump 100 Lt/h for Aurelia 2; 04500034 = motor 230 V 50/60 Hz | MCD parts book | Found | Measure board output and safe sensing point |
| Flowmeter | 04900027 = Flowmeter; price list also calls it Flow Meter FH12 | MCD parts book and 2023 price list | Found | Find pulse voltage, polarity, and pulses per volume |
| Group solenoid valve family | 04100017 = EV 3W 220-230 V 50/60 Hz | MCD parts book | Found | Confirm exact EV1/EV2 connector pins and output behavior |
| Level system | 09000005 = Water Level Sensor; 98010030 = Combined Level Aurelia-Appia; 98030061 = Crosspiece Tap + EV Level | MCD parts book | Found | Measure wet/dry or conductivity/logic behavior |
| Boiler fill valve family | 04100012 = EV 2W 220-230 V 50/60 Hz | MCD parts book | Found | Confirm exact EVL connector pins and output behavior |
| Heating system | 14100031 = Heating Element 4500 W for Aurelia 2; 04200019 = Electronic Relay 25A 230V; 04200095 = Static Contactors Assembly 25A - 250V | MCD parts book | Found | Identify safe control-side test point; do not sense heater load directly |
| Pressure feedback | 09200018 = Pressure Transducer R1 Without Lead; 98030096 = Boiler-pressure sensor tube | MCD parts book | Found | Confirm switch vs analog feedback and signal range on actual board |
| Thermostat | 09500004 = Automatic Thermostat 135C | MCD parts book | Found | Confirm wiring role and reset/safety behavior |
| Display and buttons | 04900712 display, 04900702 touchpad, 04900706 pouring circuit 5 buttons, 04000352 20-wire pushbutton cable for Plus 2GR | MCD parts book | Found | Confirm communication/pin mapping if included in prototype |
| Manual fault messages | DOSER ERROR, LEVEL ERROR, PRESSURE ERROR, OVERCURRENT ERR., fine/coarse grinding messages | Aurelia User Manual | Found | Convert into AI rules and validate with HIL logs |

---

## 3. Board and signal status

| Item | Current evidence |
|---|---|
| Board | Sticker confirms 04900714, AVR4VIP-220V, Rel. 6.3. |
| Pump | **Open.** The dashboard and AC detector LED stay ON. See [pump evidence](10_test_scenarios_and_fault_injection.md#pump-evidence). |
| Brew, refill and hot water | Both groups, refill and hot water operate according to the user. EV1, EVL, EVHW and PM have separate detector channels. EV2 is not connected to the detector. |
| Sensor inputs | The rig emulates level, temperature and flow. Pressure is modeled. The heater input on D27 is assigned to detector channel 4. No bench reading is recorded. |

<details>
<summary>Original parts research and verification questions</summary>

These rows preserve the questions raised during the initial parts review. See the wiring map for the selected connections.

| Category | Data Item | Current Value / Description | What Must Be Checked | Status Details | Standard Status | Source / How to Check | Use in Project |
|---|---|---|---|---|---|---|---|
| Control Board | 04900714 board confirmation | Board code 04900714 is selected from the user screenshot and appears in older Aurelia parts data as Aurelia Plus 3/4GR main electronic unit | Confirm with physical board sticker, PCB label, revision, and installed harness | Catalog identity found; physical board details still need confirmation | To be verified | User screenshot + Aurelia 2008 parts book + board photo | Confirms exact board database |
| Control Board | 2GR prototype with 04900714 board | Selected board is Aurelia Plus 3/4GR; existing project scope models 2 group behavior first | Confirm which connectors are actually used and whether Groups 3/4 are unused | Board group-count mismatch/risk now documented | To be verified | Board sticker + machine wiring + Aurelia electrical diagrams | Important project note |
| Control Board | Project interpretation | Use 04900714 as the only real board under test, and emulate the surrounding 2-group machine for the first prototype | Confirm unused 3/4 group outputs are ignored safely and emulator circuits match board inputs | Board selection and HIL scope are now explicit; exact connector map still physical/measurement work | To be verified | Board inspection + wiring diagram + emulator design | Solves 2GR / 3-4GR mismatch |
| Control Board | PCB connector names | CN1, CN2, JP1, J1, etc. | Read exact names printed beside connectors | Needs board photo verification | To be verified | Board close-up photos | Needed for signal mapping |
| Control Board | PCB test points | 5V, 12V, GND, sensor inputs, relay/driver control points | Identify safe low-voltage measurement points | Needs measurement | To be measured | PCB labels + multimeter | Needed for troubleshooting guide |
| Control Board | Board photos | Front, back, connectors, sticker, IC markings | Need clear photos of all important areas | Needs photo collection | To be created | Camera photos | Needed for AI database and pin mapping |
| Main Components | Main switch | MS = Main Switch | Confirm wiring path and safety behavior | Found in electrical diagram, physical wiring still needs check | To be verified | Electrical diagram + inspection | Power-on reference |
| Main Components | Relay | R = Relay; MCD parts list includes 04200019 Electronic Relay 25A 230V UL and 04200095 Static Contactors Assembly 25A - 250V | Confirm relay/contactor function and control/load side on actual board | Part codes found; exact board relation needs check | To be measured | MCD parts list + board measurement | Relay/output troubleshooting |
| Main Components | Pump | PM = Pump Motor; MCD parts list includes 01300005 Volumetric Pump 100 Lt/h for Aurelia 2 and 04500034 motor 230 V 50/60 Hz | Confirm connector, pin, live output voltage, and timing | Part codes and nominal motor voltage found; board output still needs measurement | To be measured | MCD parts list + electrical diagram + measurement | Simulate water movement |
| Main Components | Group 1 solenoid valve | EV1 = Solenoid Valve Unit 1; MCD parts list includes 04100017 EV 3W 220-230V 50/60Hz | Confirm connector, pin, voltage, and output behavior for Group 1 | Solenoid family/code found; exact EV1 mapping still needed | To be measured | MCD parts list + electrical diagram + measurement | Simulate brewing group 1 |
| Main Components | Group 2 solenoid valve | EV2 = Solenoid Valve Unit 2; MCD parts list includes 04100017 EV 3W 220-230V 50/60Hz | Confirm connector, pin, voltage, and output behavior for Group 2 | Solenoid family/code found; exact EV2 mapping still needed | To be measured | MCD parts list + electrical diagram + measurement | Simulate brewing group 2 |
| Main Components | Group 3 solenoid valve | EV3 = Solenoid Valve Unit 3 | Confirm if unused by the 2-group emulator scope | Optional output from diagram | Optional | Electrical diagram + board connector mapping | Ignore in first 2GR prototype unless the board requires sensing |
| Main Components | Group 4 solenoid valve | EV4 = Solenoid Valve Unit 4 | Confirm if unused by the 2-group emulator scope | Optional output from diagram | Optional | Electrical diagram + board connector mapping | Ignore in first 2GR prototype unless the board requires sensing |
| Main Components | Boiler level probe | LP = Level Probe; MCD parts list includes 09000005 Water Level Sensor and 98010030 Combined Level Aurelia-Appia | Confirm conductivity/resistance/logic behavior and board input | Part/assembly found; signal behavior still needed | To be measured | MCD parts list + manual + test | Simulate boiler low/full level |
| Main Components | Boiler fill valve | EVL = Solenoid Valve Level; MCD parts list includes 98030061 Crosspiece Tap + EV Level and 04100012 EV 2W 220-230V 50/60Hz | Confirm output connector, voltage, and timing | Part/assembly found; live output still needs measurement | To be measured | MCD parts list + measurement | Simulate boiler filling |
| Main Components | Heater / heating element | HE = Heater Element; MCD parts list includes 14100031 Heating Element 4500W for Aurelia 2 | Confirm control method through relay/contactor and safe test point | Heater part found; control-side signal still needed | To be measured | MCD parts list + electrical diagram + measurement | Simulate pressure/temperature increase |
| Main Components | Thermostat | TE = Thermostat; MCD parts list includes 09500004 Automatic Thermostat 135C | Confirm whether it is the safety thermostat and how it is wired to the board/heater path | Part code found; actual wiring role needs verification | To be verified | MCD parts list + inspection | Heating safety troubleshooting |
| Main Components | Pressostat / pressure sensor | Electrical diagram uses P = Pressostat; MCD parts list includes 09200018 Pressure Transducer R1 Without Lead and 98030096 boiler-pressure sensor tube | Confirm if actual feedback is switch-type pressostat, pressure transducer, or both | PDF identifies pressure feedback parts but not exact signal type | To be verified | MCD parts list + electrical diagram + inspection | Simulate pressure control |
| Main Components | Temperature probe | TP appears in Aurelia Plus/V diagrams; older Aurelia parts list includes NTC temperature probe 04900154, but target board/machine use is not confirmed | Confirm if the board expects TP input | PDF evidence is family/older-model level only | To be verified | Electrical diagram + physical inspection | Simulate temperature feedback only if used |
| Main Components | Mixer valve | EVHW = Solenoid Valve Mixer | Confirm if included in prototype scope | Found in electrical diagram, optional for first version | Optional | Electrical diagram + inspection | Hot water/mixer simulation if included |
| Main Components | Cup-warmer output | EVC = Cup-warmer Output | Confirm if included in prototype scope | Found in electrical diagram, optional for first version | Optional | Electrical diagram + inspection | Optional output test |
| Main Components | Display board | Shows status and errors; MCD parts list includes 04900712 Blue Card Display Aurelia | Confirm connection and whether it will be included in prototype | Display part found; communication/pin mapping still needs scope decision | To be verified | MCD parts list + board/display connector | AI can use machine messages |
| Main Components | Touchpad/buttons | User input for brewing and settings; MCD parts list includes 04900702 touchpad, 04900706 pouring circuit 5 buttons, and 04000352 20-wire pushbutton cable for Plus 2GR | Confirm wiring, active state, and button signals | Button/touchpad parts found; signal behavior still needs verification | To be verified | MCD parts list + wiring + measurement | User input to board |
| Hardware Interface | Protection circuit | Optocouplers, resistors, level shifting, isolation | Choose exact circuit after measuring voltages | Needs circuit design | To be created | Circuit design + measurements | Protects Arduino/computer |
| Hardware Interface | Board output reading | Read board output commands through isolation | Confirm if reading from low-voltage control side or output side | Needs measurement decision | To be measured | Board measurement | Board-to-simulation data |
| Hardware Interface | Input emulation | Send digital, analog, contact, or pulse signals back to board | Confirm expected board input type first | Needs board-input verification | To be verified | Measurements + emulator circuit | Simulation-to-board data |
| Hardware Interface | Analog emulation | DAC/PWM/filter, resistor network, or digital potentiometer | Decide after identifying expected pressure/temp/level input type | Decision required | To be verified | Board-input measurement | Used if analog feedback is needed |
| Signal Mapping | Pump output | Board output to PM pump motor/relay; pump 01300005 and motor 04500034 are found in MCD parts list | Confirm connector, pin, voltage, direction, and timing | Part and nominal motor voltage found; signal mapping still needed | To be measured | MCD parts list + electrical diagram + measurement | Detect pump ON/OFF |
| Signal Mapping | Group 1 valve output | Board output to EV1 group 1 solenoid; 04100017 EV 3W 220-230V 50/60Hz is found as valve family | Confirm connector, pin, voltage, direction, and active state | Part family found; EV1 board mapping still needed | To be measured | MCD parts list + electrical diagram + measurement | Detect group 1 brewing |
| Signal Mapping | Group 2 valve output | Board output to EV2 group 2 solenoid; 04100017 EV 3W 220-230V 50/60Hz is found as valve family | Confirm connector, pin, voltage, direction, and active state | Part family found; EV2 board mapping still needed | To be measured | MCD parts list + electrical diagram + measurement | Detect group 2 brewing |
| Signal Mapping | Boiler fill valve output | Board output to EVL level solenoid valve; 98030061 level crosspiece and 04100012 EV 2W are found | Confirm connector, pin, voltage, direction, and timing | Fill-valve parts found; board output mapping still needed | To be measured | MCD parts list + electrical diagram + measurement | Detect boiler fill action |
| Signal Mapping | Heater output | Board output/control path to HE 14100031 through relay/contactor parts 04200019 / 04200095 | Confirm safe control-side test point, not heater load terminals | Heater/relay parts found; safe control-side measurement point still needed | To be measured | MCD parts list + electrical diagram + measurement | Detect heating command |
| Signal Mapping | Pressostat / pressure input | P pressostat/pressure feedback to board/control circuit; 09200018 pressure transducer and 98030096 pressure-sensor tube are found | Confirm switch vs analog behavior, voltage, and range | Pressure feedback parts found; exact signal type still needs verification | To be verified | MCD parts list + electrical diagram + inspection | Simulate boiler pressure feedback |
| Signal Mapping | Temperature probe input | TP temperature probe feedback | Confirm if used and identify signal type | Needs sensor type verification | To be verified | Electrical diagram + inspection | Simulate temperature feedback if needed |
| Signal Mapping | Level probe input | LP water level signal to board; 09000005 water level sensor and 98010030 combined level are found | Confirm conductivity/resistance/logic behavior | Level parts found; electrical behavior still needs measurement | To be measured | MCD parts list + measurement / manual | Simulate boiler full/low |
| Signal Mapping | Flowmeter 1 input | Pulse input to board; MCD parts list includes 04900027 Flowmeter and 2023 price list calls it Flow Meter FH12 | Confirm pulse voltage, polarity, and frequency per flow/volume | Flowmeter part found; pulse format not provided by PDFs | To be measured | MCD parts list + measurement / datasheet | Simulate water flow pulses |
| Signal Mapping | Flowmeter 2 input | Pulse input to board; MCD parts list includes 04900027 Flowmeter and 2023 price list calls it Flow Meter FH12 | Confirm pulse voltage, polarity, and frequency per flow/volume | Flowmeter part found; pulse format not provided by PDFs | To be measured | MCD parts list + measurement / datasheet | Simulate water flow pulses |
| Signal Mapping | Display/touchpad communication | Board to display/touchpad; display 04900712, touchpad 04900702/04900706, and cable 04000352 are found | Decide if included in prototype and identify communication/pin behavior | Parts found; communication still optional for first prototype | Optional | MCD parts list + board photo + manual | Optional for first prototype |

---

</details>

## 4. Project records

The [measurement checklist](11_data_collection_checklists.md), [wiring map](20_current_wiring_map.md), [test scenarios](10_test_scenarios_and_fault_injection.md) and [dashboard](../../hil-dashboard/README.md) cover the working rig.

<details>
<summary>Original collection plan and priorities</summary>

The status labels in this archive reflect the initial planning stage.

| Category | Missing Item | What Is Needed | How to Get It | Priority | Status Details | Standard Status | Use in Project |
|---|---|---|---|---|---|---|---|
| Missing Data | Exact connector pinout | Connector name, pin number, signal name, direction, voltage | Board photo + 2GR harness 04000382 + electrical diagram + multimeter continuity test | Very High | PDFs identify harness/parts, but no exact PCB connector pinout | Missing | Highest priority for wiring and interface design |
| Missing Data | Signal voltage levels | AC/DC, 5V, 12V, 24V, 230V, polarity | Multimeter / oscilloscope | Very High | Must be measured on the real board or machine wiring | To be measured | Needed before connecting Arduino Mega |
| Missing Data | Safe test points | 5V, 12V, GND, output driver points, sensor input points | PCB inspection + measurement | Very High | Must be measured and marked by the team | To be measured | Needed for troubleshooting and safe testing |
| Missing Data | Flowmeter pulse format | Voltage, polarity, frequency, pulse behavior, pulses per volume | Measurement / datasheet / logic analyzer | High | Flowmeter part 04900027 is found, but PDF does not give pulse format | To be measured | Needed to simulate water flow |
| Missing Data | Level probe behavior | Conductivity, resistance, or logic signal behavior | Measurement / manual / test | High | Level sensor 09000005 and combined level 98010030 are found, but electrical behavior must be measured | To be measured | Needed for boiler level simulation |
| Missing Data | Pressostat / pressure-transducer behavior | Switch type or analog range, normal state, pressure threshold behavior, voltage | Electrical diagram + continuity/voltage measurement | High | Pressure transducer 09200018 and pressure-sensor tube 98030096 are found; exact signal type still must be verified | To be verified | Needed for pressure simulation |
| Missing Data | Temperature probe behavior | Sensor type, resistance/voltage curve, connector | Electrical diagram + physical inspection + measurement | High | TP appears in Plus/V diagrams; target board/machine use is not proven by the PDFs | To be verified | Needed only if temperature simulation is included |
| Missing Data | Board component markings | Relay, IC, regulator, optocoupler, triac, transistor part numbers | Clear board photos | High | Not collected yet | To be verified | Needed for datasheets and component-level repair rules |
| Missing Data | Component datasheets | Datasheets for identified relays, contactors, valves, flowmeter, sensors, and board ICs | Search by part codes and physical component markings | Medium | PDF now gives many part codes, but datasheets are still not collected | Missing | AI explains components and repair steps |
| Missing Data | Wiring table | Signal-to-component mapping table using PM, EV1, EV2, LP, EVL, HE, P, TP plus connector/pin data | Electrical diagram + 2GR harness 04000382 + wire tracing | Very High | PDF identifies 2GR harness 04000382, but final connector-to-signal table must be created by the team | To be created | Main database for simulation and AI |
| Missing Data | AI troubleshooting rules | Symptom -> possible causes -> checks, including manual messages DOSER ERROR, LEVEL ERROR, PRESSURE ERROR, OVERCURRENT ERR. | Manual + measurements + fault injection | High | Manual fault messages are found; HIL-specific rules must be validated | To validate | Main AI assistant function |
| Missing Data | Test logs | Timestamp, signal name, expected value, actual value | Simulation + Arduino Mega logging | High | Must be generated by the system | To be created | AI compares expected vs actual behavior |
| Missing Data | Fault injection cases | No flow, disconnected level probe, stuck valve, heater fault, pressure feedback fault, output mismatch | Simulation design + manual fault messages | High | Manual messages support the cases, but project fault injection still must be designed | To be created | Demonstrates troubleshooting ability |
| Missing Data | Final wiring diagrams | Board-to-interface and interface-to-computer wiring | After signal mapping is complete | High | Must be created after measurements | To be created | Needed for project report and implementation |
| Missing Data | Interface circuit schematic | Optocoupler circuits, resistors, level shifting, DAC/PWM circuits if needed | Circuit design after measurements | High | Must be designed by the team | To be created | Protects hardware and makes system work |
| Missing Data | Simulation software | Visual/logic simulation of the Aurelia 2GR prototype | Python, C#, web app, or other platform | High | Not implemented yet | To be implemented | Main software output |
| Missing Data | AI knowledge base | Machine data, board data, wiring, parts, errors, test logs, rules | Markdown / JSON / database | High | Converted Markdown PDFs and this table are a starting source; final structured KB still must be created | To be created | AI assistant data source |
| Missing Data | Test report generator | Expected vs actual behavior and fault suggestions | Logs + AI processing | Medium | Not implemented yet | To be implemented | Final project evaluation output |
| Missing Data | Board emulator and physical adapter | Generated source, generation record, separate execution hardware and adapter | Semester 1 plan | To be implemented |
| Independent validation report | Separate real-board recordings, event/timing comparison and mismatches | Semester 1 plan | To be created |
| Virtual interface | Software interface and fully virtual Aurelia loop | Semester 2 plan | To be implemented |
| Another-board demonstration | Board-specific dataset, signal profile, environment and validation | Semester 2 plan | To be implemented |
| Final documentation | Report, system architecture, test cases, wiring diagrams | Project writing | Medium | Helper docs exist, but final submission report and verified wiring diagrams still must be written | To be created | Graduation submission |

---

</details>

## 5. AI Knowledge Base Structure

This is the data that the AI assistant should use.

| Knowledge Base Section | Content | Status Details | Standard Status | Source |
|---|---|---|---|---|
| Machine Data | Brand, model, version, group number | Ready | Confirmed | Confirmed data |
| Board Data | Board identity and connector list | Board sticker and connector map available | Confirmed | [Board record](04_control_board_04900714.md) |
| Electrical Component Codes | MS, R, P, PM, HE, TE, LP, TP, EV1, EV2, EV3, EV4, EVHW, EVC, EVL | Extracted from uploaded electrical diagram | Found | Aurelia electrical PDF |
| Wiring Data | Connector-to-component mapping | Selected connections recorded | Documented | [Wiring map](20_current_wiring_map.md) |
| Parts Data | Part names, part numbers, component function | Stronger after PDF check: pump, flowmeter, harness, heater, pressure, level, display, touchpad, relay/contactor parts found | Found | MCD parts book + 2023 price list |
| Error Messages | Doser error, level error, pressure error, overcurrent error, fine/coarse grinding messages | Found in manual and needs rule extraction | Found | Aurelia User Manual machine function messages |
| Signal Behavior | Expected voltage, pulse, ON/OFF behavior | Voltages and pulse observations recorded by setup | Documented | Measurements |
| Test Logs | Actual board input/output states during tests | Manual JSON/CSV export | Implemented | Arduino Mega + simulation |
| Troubleshooting Rules | Symptom, possible causes, recommended checks | Manual messages found; HIL-specific diagnosis rules must be validated | To validate | Manual + testing + fault injection |
| Datasheets | Relays, optocouplers, regulators, ICs, valves, flowmeter | Part codes found for several machine components; public datasheets still missing | Missing | Component markings + public datasheets |

---

## 6. Simulation Scope

The operator report describes normal operation. Each formal pass requires a run record.

| Simulation Part | Description | Status Details | Standard Status | Why It Matters |
|---|---|---|---|---|
| Group 1 brewing | Read EV1 and PM commands, then emulate flowmeter feedback | D5, LCA710, automatic dose completion | Reported working | Tests group 1 control |
| Group 2 brewing | Read EV2 and PM commands, then emulate flowmeter feedback | D6 with EV2 and PM | Reported working | Tests group 2 control |
| Boiler water level | Emulate LP level-probe low/full state | LP relay selects low or full | Reported working | Tests level and fill logic |
| Boiler filling | Read PM and EVL commands and update virtual boiler level | EVL and PM drive the virtual fill model | Reported working | Tests boiler filling operation |
| Boiler heating | Model boiler temperature | D27 is assigned to detector channel 4 | Simulated | Separates the model from a heater reading |
| Pressure feedback | Derive pressure from virtual temperature | Dashboard calculation | Simulated | Models pressure behavior |
| Temperature feedback | Switch hot and cold resistances | Relay contacts on Inputs 18 and 15 | Reported working | Represents the temperature probe |
| Hot water / mixer valve | Hot water button and EVHW feedback | Detector channel 1 | Reported working | Tests hot water |
| Cup-warmer output | Read EVC command if included | Optional for first prototype | Optional | Optional output testing |
| Flowmeter pulses | Generate pulses when virtual water is flowing | Gated by PM and the group valve | Reported working | Tests dosing logic |
| Alarm/error behavior | Show machine fault state | Operator reads the Aurelia display | Manual observation | Supports troubleshooting |
| Fault injection | Simulate missing pulses, stuck level feedback, command mismatch, heater/pressure fault | Selected fault modes in the dashboard | Scenario dependent | Demonstrates AI diagnosis |
| Dashboard | Show board commands, emulated feedback, virtual boiler level, virtual flow, and alarms | React and Web Serial | Implemented | User interface |
| Logs | Store expected and actual signal behavior | In-memory event history with export | Implemented | Used by AI and report generator |

---

## 7. Troubleshooting rules

The PM row records the active issue. Other rows are diagnostic examples and validation targets.

These are not fully verified yet. They are initial rules that must be validated using the manual, wiring diagram, and testing.

| Fault / Symptom | Possible Causes to Check | Status Details | Standard Status | Use in AI |
|---|---|---|---|---|
| Board has no power | Main switch MS, on/off switch 04200057, fuse, AC input, power supply, rectifier, regulator, capacitors | PDF parts found; board-level checks still to validate | To validate | AI repair guidance |
| PM stays ON | No cause established | Dashboard and AC detector LED both stay ON | Open | [Evidence and follow-up](10_test_scenarios_and_fault_injection.md#current-bench-status) |
| Pump does not run | PM pump motor path, 01300005 pump, 04500034 motor, pump output, relay/triac, wiring, control signal | PDF parts found; output behavior still to validate | To validate | AI repair guidance |
| Group 1 valve does not open | EV1 solenoid output, likely 04100017 valve family, connector, valve coil, driver circuit | EV1 mapped. Validate the fault response separately. | To validate | AI repair guidance |
| Group 2 valve does not open | EV2 solenoid output, likely 04100017 valve family, connector, valve coil, driver circuit | EV2 mapped. Validate the fault response separately. | To validate | AI repair guidance |
| Flow/doser error | Manual DOSER ERROR plus 04900027 flowmeter, wiring, pulse signal, board input, water flow, EV1/EV2 output state | Manual message and flowmeter part found; pulse behavior still to validate | To validate | AI repair guidance |
| Level error | Manual LEVEL ERROR plus LP level probe 09000005, EVL level valve/crosspiece 98030061, PM pump, wiring, board input | Manual message and level parts found; signal behavior still to validate | To validate | AI repair guidance |
| Heating/pressure error | Manual PRESSURE ERROR plus HE 14100031, relay 04200019, static contactor 04200095, pressure transducer 09200018, thermostat 09500004 | Manual message and parts found; board behavior still to validate | To validate | AI repair guidance |
| Temperature feedback issue | TP temperature probe, connector, sensor circuit, wiring | To validate only if TP is used | To validate | AI repair guidance |
| Overcurrent error | Manual OVERCURRENT ERR. plus shorted load, pump motor PM, EV valves, HE heater circuit, relay/contact output | Manual message found; fault response still to validate | To validate | AI repair guidance |
| Display/touchpad issue | Display board 04900712, touchpad 04900702/04900706, cable 04000352, low-voltage supply, communication | PDF parts found; communication still to validate | To validate | AI repair guidance |

---

## 8. Test scenarios

| Test Scenario | Expected Behavior | Status Details | Standard Status | Purpose |
|---|---|---|---|---|
| Power-on test | Board powers up and display/status becomes active | POWER_ON_001 | Defined | Basic board health test |
| Group 1 brew test | Single with simulated water flow | LCA710 and dashboard keepalive | Operator reports automatic closure in about 5 s with no display error | [Group 1 bench result](10_test_scenarios_and_fault_injection.md#group-1-bench-result) |
| Group 2 brew test | Press group 2 -> EV2 and PM become active -> flowmeter 04900027 pulses sent | G2_BREW_001 | Reported working | Tests group 2 output and feedback |
| Boiler low level test | Simulate LP low level -> board activates PM pump and EVL level valve | LEVEL_LOW_001 | Defined | Tests level control |
| Boiler full level test | Simulate LP full level -> board stops fill behavior | LP full state in the refill sequence | Defined | Tests level stop condition |
| Heating control test | Simulate low pressure/temperature -> board commands HE heating path | HEAT_001. Direct heater sensing is outside the current map. | Defined | Tests heater/pressure logic |
| Pressostat test | Simulate P pressostat state change -> board reacts according to heating logic | Planned | To be created | Tests pressure feedback |
| Flowmeter fault test | Brew active but no pulses from simulated 04900027 flowmeter -> AI detects DOSER ERROR style fault | G1_NO_FLOW_001 | Defined | Demonstrates AI troubleshooting |
| Level probe fault test | Fill command continues too long -> AI suggests LP/EVL/PM issue | LEVEL_STUCK_LOW_001 | Defined | Demonstrates AI troubleshooting |
| Heater fault test | Heating command active but pressure/temp does not rise | HEATER_NO_RISE_001 | Defined | Demonstrates AI troubleshooting |
| Output mismatch test | Expected board output not detected | OUTPUT_MISMATCH_001 | Defined | Demonstrates board testing |

---

## 9. Final Deliverables

| Deliverable | Description | Status Details | Standard Status |
|---|---|---|---|
| Simulation software | Visual/logic simulation of the Aurelia 2GR prototype | React dashboard and virtual boiler | Implemented |
| Interface hardware | Arduino Mega with protection circuit | Mega, relays, isolated flow and AC sensing | In use. PM shutoff open. |
| Board emulator | Separate Arduino candidate and replay tests | [Build and test record](../aurelia-emulator/07_firmware_build_and_test.md) | Host-tested |
| AI assistant | Chatbot using machine/board knowledge base and test logs | Local rules available | Chatbot planned |
| Knowledge base | Converted PDF Markdown, project tables, rules, measurements and datasheets | [Reference material and rules](08_ai_knowledge_base.md) available | Evaluation separate |
| Electrical code table | Table of MS, R, P, PM, HE, TE, LP, TP, EV1, EV2, EVHW, EVC, EVL | Added from electrical diagram | Found |
| Wiring diagrams | Board-to-interface and interface-to-computer diagrams | Wiring map, Quartus and SVG drawings | Documented |
| Test report generator | Expected vs actual behavior and fault suggestions | Planned | To be implemented |
| Final documentation | Project report, wiring diagrams, architecture, test cases | Helper Markdown exists; final verified report and diagrams still to create | To be created |
