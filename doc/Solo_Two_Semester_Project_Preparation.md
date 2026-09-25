# Solo Two-Semester Project Preparation

## Project

**AI-Assisted Hardware-in-the-Loop Testing and Troubleshooting System for Electronic Control Boards**

**Case study:** Nuova Simonelli Aurelia commercial espresso machine control board  
**Target board:** `04900714 / 8NS00714`  
**Prepared by:** Qais Qashou  
**Supervisor:** Doc. Dr. Yakup Genc  
**Project mode:** Individual graduation project across two semesters

---

## 1. Purpose of This Document

This document explains how the project can be completed by one student across two semesters.

The project will be divided into two clear stages:

| Semester | Main Focus |
|---|---|
| First semester | Simulation model, website/dashboard, documentation, and system design |
| Second semester | Troubleshooting system, AI helper, hardware interface, fault injection, testing, and final integration |

This version is useful if the project is completed individually instead of with a teammate. The scope is adjusted to be realistic for one student while still preserving the original project idea.

---

## 2. Main Project Idea

The project aims to build a system that can test and troubleshoot an espresso machine control board without connecting the full physical machine.

The real control board will eventually be connected to a safe interface circuit, while the rest of the machine is represented by a software simulation.

The simulated machine will include:

- Brew groups
- Pump behavior
- Flowmeter pulses
- Boiler level
- Boiler filling
- Heater / pressure behavior
- Basic fault cases

Later, an AI assistant will use project documentation, wiring data, simulation logs, and test results to help explain faults and recommend troubleshooting steps.

---

## 3. Why Split the Project Across Two Semesters?

The complete project includes simulation, web development, embedded hardware, signal measurement, safe electrical interface design, AI, troubleshooting rules, fault injection, and final testing.

For one student, doing all of this in one semester may be too large and risky. Splitting it into two semesters makes the project more professional and more manageable.

The first semester will produce a strong visible software prototype. The second semester will extend it into the full AI-assisted troubleshooting and testing system.

---

## 4. Semester 1 Scope

### Semester 1 Title

**Simulation and Web-Based HIL Dashboard for an Espresso Machine Control Board**

### Main Goal

The goal of the first semester is to build the software foundation of the project:

1. A virtual espresso machine simulation.
2. A web dashboard to control and observe the simulation.
3. A structured knowledge base for the selected board and machine.
4. A first version of test scenarios and logs.

In this semester, the project does not need to fully connect to the real board yet. The board behavior can be represented by a software mock or simulated controller.

### Semester 1 Deliverables

| Deliverable | Description |
|---|---|
| Project documentation | Machine profile, board profile, signal list, assumptions, and scope |
| Web dashboard | Browser-based interface showing machine state and test controls |
| Simulation engine | Software model of the espresso machine behavior |
| Mock control board layer | Software replacement for the real board during early testing |
| Signal map draft | List of expected inputs and outputs |
| Test scenarios | Group 1 brew, Group 2 brew, boiler fill, heating, and basic faults |
| Test log format | Structured logs for expected vs actual behavior |
| First report | Semester 1 report explaining design and implementation |

### Semester 1 Features

| Feature | Included in Semester 1? | Notes |
|---|---|---|
| Group 1 brew simulation | Yes | Start with the simplest complete cycle |
| Group 2 brew simulation | Yes | Similar to Group 1 |
| Pump simulation | Yes | Pump state affects virtual water flow |
| Flowmeter pulse simulation | Yes | Software pulses first, hardware later |
| Boiler level simulation | Yes | Low/full state |
| Fill valve simulation | Yes | Virtual boiler filling |
| Heater / pressure simulation | Basic version | Enough for visible behavior |
| Web dashboard | Yes | Main visible output of semester 1 |
| Fault injection | Basic version | No flow, level stuck, heater not increasing pressure |
| Real hardware connection | No / optional | Only if measurements are safe and ready |
| AI assistant | No / preparation only | Knowledge base can be prepared for semester 2 |

### Semester 1 Website / Dashboard

The website should be the main demonstration for the first semester.

Recommended pages:

| Page | Purpose |
|---|---|
| Dashboard | Live state of the virtual machine |
| Manual Test Panel | Start Group 1, Group 2, fill, heat, reset |
| Signal Monitor | Shows simulated board inputs and outputs |
| Fault Injection | Enables faults such as no flow or stuck level probe |
| Test Logs | Shows test history and expected vs actual behavior |
| Documentation | Explains machine signals and project scope |

### Dashboard Elements

The dashboard should show:

- Pump ON/OFF
- Group 1 valve ON/OFF
- Group 2 valve ON/OFF
- Boiler level percentage
- Boiler pressure or temperature
- Flowmeter pulse count
- Current machine state
- Active fault, if any
- Test status: running, passed, failed, stopped

### Example Semester 1 Demo

The first semester demo can be:

1. Open the web dashboard.
2. Start Group 1 brew test.
3. The mock board activates pump and Group 1 valve.
4. The simulation generates virtual water flow.
5. Flowmeter pulse count increases.
6. The test stops when target volume is reached.
7. The log shows expected behavior and final result.
8. Enable "no flow" fault.
9. Run the test again.
10. System reports that flow pulses are missing.

This is a complete and professional first-semester result even without the real hardware connected.

---

## 5. Semester 2 Scope

### Semester 2 Title

**AI-Assisted Troubleshooting and Hardware-in-the-Loop Testing for an Espresso Machine Control Board**

### Main Goal

The goal of the second semester is to extend the simulation system into a complete AI-assisted troubleshooting and HIL testing platform.

This semester focuses on:

1. Real board signal measurement.
2. Safe interface circuit design.
3. Arduino/ESP32 firmware.
4. Connection between the real board and the simulation.
5. Troubleshooting rules.
6. AI helper.
7. Fault injection and final validation.

### Semester 2 Deliverables

| Deliverable | Description |
|---|---|
| Final connector map | Connector names, pins, signal names, direction, and voltage |
| Measurement report | Measured voltage levels, signal behavior, and safety notes |
| Interface circuit design | Isolation and protection circuits between board and MCU |
| Arduino/ESP32 firmware | Reads board outputs and sends emulated inputs |
| Hardware-in-the-loop integration | Real board connected safely to simulation |
| AI troubleshooting helper | Assistant that explains faults using documentation and logs |
| Fault injection system | Test missing flow, stuck level, pressure fault, output mismatch |
| Final report | Complete report for both semesters |
| Final demo | Simulation + real board interface + AI troubleshooting |

### Semester 2 Features

| Feature | Included in Semester 2? | Notes |
|---|---|---|
| Real board connection | Yes | Only after measurement and protection design |
| Arduino/ESP32 interface | Yes | Bridge between board and dashboard |
| Isolated output sensing | Yes | For pump, valves, heater path, fill valve |
| Emulated board inputs | Yes | Flowmeter, level, pressure, buttons |
| AI assistant | Yes | Uses logs, documentation, rules, and measurements |
| Advanced fault injection | Yes | Faults validated through logs |
| Report generator | Optional / recommended | Converts test logs into readable reports |
| Display emulation | Optional | Only if time allows |
| Full 3/4 group behavior | Not required | Keep focus on 2-group prototype |

### Example Semester 2 Demo

The final demo can be:

1. Connect the real control board through the protected interface.
2. Start Group 1 brew test from the dashboard.
3. Arduino/ESP32 sends button signal to the board.
4. Board activates pump and Group 1 valve outputs.
5. Interface detects outputs and sends them to the simulation.
6. Simulation generates flowmeter pulses.
7. Board receives the pulses and completes the cycle.
8. System logs expected and actual behavior.
9. Activate a no-flow fault.
10. Board behavior changes or error condition appears.
11. AI assistant explains likely causes and suggests troubleshooting steps.

---

## 6. Overall Two-Semester Architecture

```text
                           +-----------------------------+
                           | AI Troubleshooting Helper   |
                           | Semester 2                  |
                           | - Reads logs                |
                           | - Uses knowledge base       |
                           | - Suggests checks           |
                           +--------------^--------------+
                                          |
                                          |
                           +--------------+--------------+
                           | Web Dashboard               |
                           | Semester 1 + Semester 2     |
                           | - Live machine state        |
                           | - Manual tests              |
                           | - Fault injection           |
                           | - Test logs                 |
                           +--------------^--------------+
                                          |
                                          |
                           +--------------+--------------+
                           | Simulation Engine           |
                           | Semester 1                  |
                           | - Boiler model              |
                           | - Flow model                |
                           | - Brew cycles               |
                           | - Fault states              |
                           +--------------^--------------+
                                          |
                             Mock Board in Semester 1
                             Real Board in Semester 2
                                          |
                           +--------------+--------------+
                           | Arduino / ESP32 Interface   |
                           | Semester 2                  |
                           | - Reads outputs             |
                           | - Emulates inputs           |
                           | - Sends logs                |
                           +--------------^--------------+
                                          |
                           Protected isolated circuits
                                          |
                           +--------------+--------------+
                           | Real Control Board          |
                           | 04900714 / 8NS00714         |
                           | Semester 2                  |
                           +-----------------------------+
```

---

## 7. Difference Between Original Team Scope and Solo Scope

| Area | Original Two-Person Scope | Solo Two-Semester Scope |
|---|---|---|
| Development speed | Faster parallel work | Slower but more controlled |
| Semester 1 | Could start hardware and AI earlier | Focus on simulation and website |
| Semester 2 | Full integration and improvements | Hardware, AI helper, troubleshooting, final integration |
| AI complexity | Can be larger | Keep focused on useful troubleshooting |
| Hardware scope | More signals possible | Start with limited safe signals |
| Display emulation | Possible optional work | Leave optional only |
| Final prototype | Broader system | Focused proof of concept |

The solo version is still strong because it creates a clear progression:

```text
Semester 1: Build the virtual machine and dashboard.
Semester 2: Connect the real board and add AI troubleshooting.
```

---

## 8. Realistic Final Scope for One Student

To keep the project achievable, the final system should focus on these core functions:

1. Web dashboard for simulation and testing.
2. Group 1 and Group 2 brew simulation.
3. Pump, valve, flowmeter, level, and basic pressure/heater behavior.
4. Arduino/ESP32 interface to the real board.
5. Safe isolated sensing and emulation circuits.
6. Test logs.
7. AI helper that explains faults based on logs and documentation.

The project does not need to fully emulate every feature of the commercial machine.

---

## 9. What to Tell the Professor

Suggested explanation:

```text
Since I may continue the project alone, I want to split the project into two realistic stages.

In the first semester, I will build the simulation model and the web dashboard. This will give
me a complete software prototype that can demonstrate the machine behavior, signals, test
scenarios, and basic faults without risking hardware damage.

In the second semester, I will connect the real control board through a protected Arduino or
ESP32 interface, then add the troubleshooting system and AI helper using the logs and knowledge
base created in the first semester.

This keeps the project achievable for one student while still preserving the original idea of an
AI-assisted Hardware-in-the-Loop testing platform.
```

---

## 10. Questions to Ask the Professor

Ask these questions during the meeting:

1. Is this two-semester split acceptable if I continue the project alone?
2. Is it acceptable that Semester 1 focuses mainly on simulation and the website?
3. Should the first semester include a mock control board instead of the real board?
4. What minimum result do you expect by the end of Semester 1?
5. What level of hardware integration is expected by the end of Semester 2?
6. Should the AI helper be rule-based, LLM-based, or a combination of both?
7. Is Group 1 and Group 2 behavior enough for the final prototype?
8. Can display emulation remain outside the required scope?
9. Should I prepare the final report as one combined two-semester project or two separate reports?

---

## 11. Proposed Timeline

### Semester 1 Timeline

| Week | Work |
|---|---|
| 1 | Confirm solo scope with professor |
| 2 | Finalize machine behavior requirements |
| 3 | Design dashboard pages and data model |
| 4 | Build basic simulation engine |
| 5 | Implement Group 1 brew cycle |
| 6 | Implement Group 2 brew cycle |
| 7 | Add boiler level and filling logic |
| 8 | Add heater / pressure basic model |
| 9 | Add fault injection |
| 10 | Add test logs |
| 11 | Polish dashboard |
| 12 | Prepare semester report and demo |

### Semester 2 Timeline

| Week | Work |
|---|---|
| 1 | Review Semester 1 system and confirm final scope |
| 2 | Collect final board photos and connector data |
| 3 | Measure signals safely |
| 4 | Design interface circuit |
| 5 | Build Arduino/ESP32 firmware |
| 6 | Connect first safe signal loop |
| 7 | Integrate board outputs with simulation |
| 8 | Emulate board inputs |
| 9 | Add AI troubleshooting helper |
| 10 | Add advanced fault injection |
| 11 | Run validation tests |
| 12 | Final report, presentation, and demo |

---

## 12. PDF Design Recommendation

For the professor meeting, make this document into a short PDF.

Recommended PDF length: **7 to 9 pages**.

Suggested pages:

| Page | Content |
|---|---|
| 1 | Cover page |
| 2 | Why the project needs two semesters |
| 3 | Semester 1 scope |
| 4 | Semester 2 scope |
| 5 | Architecture diagram |
| 6 | Deliverables table |
| 7 | Timeline |
| 8 | Questions for professor |
| 9 | Appendix with board photos, if needed |

Design notes:

- Keep each page focused on one idea.
- Use tables instead of long paragraphs.
- Use one architecture diagram.
- Use one timeline chart.
- Add board photos only in the appendix.
- Make the solo scope look intentional, not like a reduction.

---

## 13. Main Message

The main message to communicate is:

```text
If I continue the project alone, I can still complete it professionally by splitting it into two
stages. The first semester will produce the simulation and web dashboard. The second semester
will add the real board interface, troubleshooting system, AI helper, fault injection, and final
validation.
```

This shows the professor that the project is still realistic, organized, and valuable as an individual two-semester graduation project.

