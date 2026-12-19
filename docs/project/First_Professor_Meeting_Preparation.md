# First Professor Meeting Preparation

> **First meeting archive.** The questions below describe the starting point. See the [current bench status](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) for progress since then.

## Project

**ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

**Case study:** Nuova Simonelli Aurelia commercial espresso machine control board  
**Target board:** `04900714 / 8NS00714`  
**Prepared by:** Qais Qashou and Muhammad Pasa  
**Supervisor:** Doc. Dr. Yakup Genc  
**Meeting purpose:** First technical follow-up meeting after project approval

---

> [Two-semester scope](TWO_SEMESTER_SCOPE.md) · [Current wiring map](../aurelia-hil/20_current_wiring_map.md)

## 1. Purpose of This Meeting Package

This document is prepared for the first meeting with the professor after the project idea was accepted. The goal is to show that the project has moved from idea stage into real investigation, documentation, and measurement planning.

The meeting package should prove five things:

1. The project idea is now clearly defined.
2. The selected hardware target is known.
3. The team started collecting real machine and board information.
4. The safety risks are understood.
5. The next technical steps need professor confirmation before wiring or implementation.

This document should be exported as a clean PDF and used as the main meeting handout.

---

## 2. Recommended PDF Structure

The PDF should be short, professional, and easy to review during a meeting. A good length is **6 to 10 pages**.

Recommended order:

| Page | Section | Purpose |
|---|---|---|
| 1 | Cover Page | Gives project title, team names, supervisor, and date |
| 2 | One-Page Project Brief | Summarizes the project clearly |
| 3 | System Architecture Diagram | Shows how the real board, interface, simulation, and AI connect |
| 4 | Current Progress | Shows what has already been collected or measured |
| 5 | Signal Mapping and Measurement Plan | Shows the technical work needed before hardware connection |
| 6 | First Prototype Scope | Defines what will and will not be included first |
| 7 | Safety Plan | Shows awareness of high-voltage and isolation requirements |
| 8 | Timeline / Gantt Chart | Shows the planned work stages |
| 9 | Questions for Professor | Lists decisions needed from the professor |
| 10 | Appendix / Backup Evidence | Board photos, machine photos, manual references |

The first 8 pages should be enough for the professor. The appendix can be longer if needed.

---

## 3. Cover Page

The cover page should look clean and simple.

Suggested content:

```text
ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

Case Study:
Nuova Simonelli Aurelia Plus Control Board 04900714

Prepared by:
Qais Qashou
Muhammad Pasa

Supervisor:
Doc. Dr. Yakup Genc

Department of Computer Engineering
Gebze Technical University

Date: [Meeting Date]
```

Design notes:

- Use one main title.
- Do not fill the page with too much text.
- Add one clear board photo or system block diagram if available.
- Keep colors simple: black, dark gray, and one accent color.

---

## 4. One-Page Project Brief

This page is the most important page in the PDF. It should explain the full project without requiring the professor to read the long proposal.

### Project Objective

The goal of this project is to build an **AI-assisted Hardware-in-the-Loop testing and troubleshooting platform** for an electronic control board used in a commercial espresso machine.

Instead of connecting the control board to the full physical coffee machine, the system keeps the **real control board** and replaces the machine components with a **software simulation** and **safe electrical emulator circuits**.

The platform will test board behavior, simulate machine components, inject faults, collect logs and use AI for troubleshooting. Semester 1 also includes AI-generated board-emulation code connected to the physical interface through an adapter. Semester 2 virtualizes the interface and extends the method to another board with suitable data.

### Target Hardware

| Item | Current Selection |
|---|---|
| Machine family | Nuova Simonelli Aurelia MCD / Aurelia Plus |
| Prototype machine scope | 2-group espresso machine behavior |
| Real hardware under test | Main electronic control board only |
| Board code | `04900714 / 8NS00714` |
| Interface device | Arduino Mega |
| Simulation host | Laptop first, Raspberry Pi optional |
| AI role | Evidence-based troubleshooting and generated board-emulation code, with independent validation |

### Main Idea

```text
Semester 1: real board OR generated emulator + physical adapter
                          <-> Physical safe interface
                          <-> Virtual espresso machine / dashboard

Semester 2: board emulator <-> Virtual interface <-> Matching virtual machine

Board data -> AI code generation -> Emulator -> Independent comparison
Test logs -> AI troubleshooting -> Evidence-based explanation
```

The generated emulator reproduces selected measured behavior, not original firmware. The physical adapter and virtual interface are different deliverables.

### Status at the first meeting

| Area | Status |
|---|---|
| Project concept | Approved in principle |
| Target board | Selected: `04900714 / 8NS00714` |
| Machine documents | Manuals, electrical diagrams, parts references collected |
| Signal list | Main inputs and outputs identified |
| Measurements | Started / planned |
| Interface circuit | Connection was awaiting signal checks at the time of the meeting. The [working interface](../aurelia-hil/20_current_wiring_map.md) is now in use. |
| Simulation | Planned |
| AI assistant | Planned using board data, manuals, measurements, and logs |

---

## 5. System Architecture Diagram

This page should contain one large diagram. It should be visual and easy to understand.

### Recommended Diagram

Use the [two-semester architecture](TWO_SEMESTER_SCOPE.md#semester-split), showing:

- Real board or generated emulator as alternative test subjects in semester 1.
- A suitable physical I/O adapter for the emulator and the protected Arduino interface.
- A separate virtual machine, dashboard, logger and evidence-based AI troubleshooting.
- The virtual interface and another-board adaptation in semester 2.

Label the emulator separately from the machine simulation. Do not imply that low-voltage emulator outputs can directly replace AC detector inputs.

### Signals to Show Around the Diagram

Board outputs to detect:

| Signal | Meaning |
|---|---|
| `PM` | Pump motor command |
| `EV1` | Group 1 brew solenoid command |
| `EV2` | Group 2 brew solenoid command |
| `EVL` | Boiler fill valve command |
| `HE` | Heater control path |
| `EVHW` | Hot water / mixer valve, optional |
| `EVC` | Cup warmer output, optional |

Board inputs to emulate:

| Signal | Meaning |
|---|---|
| Flowmeter 1 pulses | Water flow feedback for Group 1 |
| Flowmeter 2 pulses | Water flow feedback for Group 2 |
| `LP` | Boiler water level probe |
| `P` | Pressure switch or pressure feedback |
| `TP` | Temperature feedback, if used |
| Brew buttons | User command inputs |
| Main switch state | Power/start condition, if required |

Design notes:

- Use boxes and arrows.
- Use different colors for hardware, software, and AI.
- Clearly mark the isolation boundary between the real board and Arduino Mega.
- Add a warning label near the board side: **No direct MCU connection to 230 V signals.**

---

## 6. Progress at the first meeting

This page should show that work has already started.

### Collected Documents

| Document / Source | Use in Project |
|---|---|
| Aurelia user manual | Operation behavior, alarms, troubleshooting messages |
| Aurelia electrical diagram | Signal names and machine electrical components |
| Aurelia 2-group specification sheet | Power, voltage, machine specifications |
| Spare parts / price list | Component names and part numbers |
| Board photos | Connector, sticker, and component identification |
| Machine photos | Physical reference and wiring evidence |

### Confirmed or Strongly Supported Information

| Item | Information |
|---|---|
| Machine brand | Nuova Simonelli |
| Machine type | Commercial espresso machine |
| Prototype scope | 2-group behavior |
| Selected board | `04900714 / 8NS00714` |
| Important outputs | Pump, brew valves, fill valve, heater path |
| Important inputs | Flowmeters, level probe, pressure/temperature feedback |
| Main safety issue | 208-240 V / 230 V machine wiring |

### Information sought for the first meeting

| Missing Data | Why It Matters |
|---|---|
| Exact connector pinout | Required before wiring the interface |
| Signal voltage levels | Required to protect Arduino Mega and laptop |
| Flowmeter pulse behavior | Required to emulate water flow |
| Level probe behavior | Required to emulate boiler level |
| Pressure feedback type | Required to model heater/pressure logic |
| Final interface schematic | Required before prototype wiring |

---

## 7. Signal Mapping and Measurement Plan

This page should show the professor that the next work is careful and measurable.

### Measurement Table

| Signal | Function | Direction | Expected Type | Status | Next Step |
|---|---|---|---|---|---|
| `EV1` | Group 1 valve command | Board output | Likely high-voltage AC load command | To measure | Identify connector and isolated sensing method |
| `EV2` | Group 2 valve command | Board output | Likely high-voltage AC load command | To measure | Identify connector and isolated sensing method |
| `PM` | Pump command | Board output | Pump / relay / motor control | To measure | Confirm output point and voltage |
| `EVL` | Boiler fill valve | Board output | Solenoid valve command | To measure | Confirm connector and active state |
| `HE` | Heater control path | Board output | Relay / contactor control | Safety critical | Measure only safe control side |
| Flowmeter 1 | Group 1 flow feedback | Board input | Pulse signal | To measure | Find voltage, polarity, pulse frequency |
| Flowmeter 2 | Group 2 flow feedback | Board input | Pulse signal | To measure | Find voltage, polarity, pulse frequency |
| `LP` | Boiler level probe | Board input | Conductive / logic behavior | To verify | Measure wet/dry behavior |
| `P` | Pressure feedback | Board input | Switch or analog signal | To verify | Identify sensor type and voltage |
| `TP` | Temperature feedback | Board input | Analog sensor, if used | Optional | Confirm whether board expects it |

### Measurement Tools

| Tool | Use |
|---|---|
| Multimeter | Check AC/DC voltage, continuity, ground, safe rails |
| Oscilloscope | Observe pulses, timing, waveform shape |
| Logic analyzer | Capture low-voltage digital signals |
| Isolation tester / careful inspection | Confirm safe separation before MCU connection |
| Camera | Record connector labels and wire colors |

### Rule Before Connection

No Arduino Mega, Raspberry Pi, USB cable, or laptop should be connected to the board until the signal type and voltage are confirmed.

---

## 8. First Prototype Scope

This page is important because the full project can become too large. The professor should see a realistic first version.

### Included in First Prototype

| Feature | Description |
|---|---|
| Real board under test | Use the real `04900714 / 8NS00714` control board |
| Group 1 brew test | Simulate button input, detect `EV1` and pump command, generate flowmeter pulses |
| Group 2 brew test | Same behavior for `EV2` |
| Pump command detection | Detect when the board requests water movement |
| Flowmeter emulation | Generate pulse feedback to the board |
| Boiler level logic | Emulate low/full level probe state |
| Fill valve detection | Detect `EVL` command |
| Basic heater/pressure logic | Include only if safe signal mapping is confirmed |
| Test logging | Record expected and actual signal behavior |
| AI troubleshooting | Explain likely fault causes from logs and known rules |
| AI-generated board emulator | Runnable code for selected measured controller behavior |
| Physical emulator adapter | Separate execution hardware communicates through the physical safe interface |
| Independent comparison | Compare real-board and emulator sequences/timing using recordings not used for generation |

### Not Included in First Prototype

| Excluded Item | Reason |
|---|---|
| Full display emulation | Too much communication complexity for first version |
| Full 3-group / 4-group behavior | Prototype focuses on 2-group behavior |
| Direct high-voltage load driving | Unsafe and unnecessary |
| Real pump, heater, boiler, or valves | These are replaced by simulation |
| Commercial enclosure | Not needed for proof of concept |
| Complete automatic repair diagnosis | AI will assist, but final diagnosis still requires validation |

### Suggested First Demo

The first strong demo should be:

1. Press simulated Group 1 button.
2. Real board activates Group 1 valve and pump outputs.
3. Interface detects these outputs safely.
4. Simulation starts virtual water flow.
5. Arduino Mega sends flowmeter pulses back to the board.
6. Board completes or stops the dosing cycle.
7. System logs the test.
8. AI explains whether behavior was normal or abnormal.
9. Show generated emulator code and select it as the alternative controller through its adapter.
10. Repeat matched normal/fault scenarios and show independent event/timing comparisons.

---

## 9. Safety Plan

This page should be very clear. It shows professional engineering thinking.

### Main Safety Concern

The espresso machine uses high-voltage electrical parts such as:

| Component | Risk |
|---|---|
| Heater | High power, around 4500 W |
| Pump motor | AC motor wiring |
| Solenoid valves | 220-230 V AC loads |
| Relay / contactor path | High-voltage switching |
| Machine power input | 208-240 V range |

### Safety Rules

1. Do not connect Arduino Mega, Raspberry Pi, USB, or laptop directly to any high-voltage signal.
2. Measure every signal before designing the interface circuit.
3. Use optocouplers, relays, voltage dividers, isolation modules, or other protection circuits where needed.
4. Prefer detecting low-voltage control-side signals instead of high-voltage load-side signals.
5. Keep the first prototype focused on signal emulation, not driving real loads.
6. Document connector names, wire colors, signal direction, and measured voltage before wiring.

### Isolation Boundary

The PDF diagram should clearly mark this:

```text
High-voltage / real board side
          |
          |  Isolation circuits
          v
Low-voltage / MCU / laptop side
```

---

## 10. Timeline / Gantt Chart

Use the [semester 1 schedule](TWO_SEMESTER_SCOPE.md#semester-1-schedule), retaining the presentation's 13 January 2027 demo target. It includes real-board HIL, data capture, AI troubleshooting, generated emulator code, execution hardware/adapter and independent validation.

Semester 2 milestones are virtual-interface modeling, fully virtual Aurelia integration, physical/virtual comparison, another-board adaptation and final validation. Calendar dates are not fixed here.

---

## 11. Questions for the Professor

Prepare these questions and ask them near the end of the meeting.

1. Is the current project scope acceptable: real control board plus simulated machine environment?
2. Should the first prototype focus only on Group 1 first, then expand to Group 2?
3. Is Arduino Mega acceptable as the interface device, or should we use Raspberry Pi directly?
4. How much AI functionality is expected for the final evaluation?
5. Which measured behaviors must AI-generated code reproduce, and how should independent timing/sequence comparisons be assessed?
6. Is it acceptable to exclude display emulation from the first prototype?
7. What minimum demo would you like to see in the next meeting?
8. Which additional board or measured dataset is suitable for semester 2?
9. Which execution hardware and I/O adapter should connect the generated emulator to the physical interface?

---

## 12. Backup Appendix

The appendix is not the main presentation, but it is useful if the professor asks for evidence.

Include:

| Appendix Item | What to Show |
|---|---|
| Board sticker photo | Proof of board code `04900714 / 8NS00714` |
| Front board photo | Component and connector overview |
| Back board photo | Trace and solder-side reference |
| Connector close-ups | Needed for future pin mapping |
| Machine photos | Proof of real machine investigation |
| Manual screenshots | Relevant pages for alarms, wiring, or specifications |
| Parts table | Pump, valves, heater, flowmeter, level probe, pressure sensor |

The appendix can be shown only if needed. The main PDF should stay clean.

---

## 13. Suggested Meeting Script

Use this short explanation when starting the meeting:

```text
After the project idea was accepted, we started converting it into a practical prototype plan.
We selected the Nuova Simonelli Aurelia control board as the target board and collected the
manuals, electrical diagrams, parts references, and board photos.

In semester 1, the real control board is tested through a physical protected interface and a
virtual machine. AI uses recorded data to generate board-emulation code, which we connect
through an adapter and compare with separate real-board tests. In semester 2, we virtualize
the interface and apply the method to another board using its own data and machine model.

Before wiring anything, we want to confirm the project scope, the first prototype features, and
the expected level of AI functionality.
```

At the end of the meeting, say:

```text
For the next step, we want to finalize the connector map and measure the signal voltage levels.
After that, we can design the safe interface circuit and start the first Group 1 brew simulation.
```

---

## 14. Professional Design Guidelines for the PDF

### Page Style

- Use A4 portrait.
- Use clear page numbers.
- Use one main font style.
- Use headings consistently.
- Leave enough white space.
- Avoid long paragraphs.
- Use tables for technical information.

### Colors

Recommended color use:

| Element | Suggested Color |
|---|---|
| Main headings | Dark blue or black |
| Hardware blocks | Light gray |
| Software blocks | Light blue |
| AI block | Light green |
| Safety warning | Red or orange |

Do not use too many colors. Keep it professional.

### Graphs / Diagrams to Include

Prepare these three visuals:

1. **System Architecture Diagram**
   - Shows board, interface, simulation, and AI.

2. **Signal Flow Diagram**
   - Shows outputs from the board and inputs back to the board.

3. **Timeline / Gantt Chart**
   - Shows the project plan by week.

Optional fourth visual:

4. **First Prototype Test Flow**
   - Shows the Group 1 brew test from button press to AI report.

### What the PDF Should Not Look Like

Avoid:

- Too many screenshots without explanation.
- Huge paragraphs copied from manuals.
- Unverified claims such as "this signal is 5V" before measurement.
- Complex circuit diagrams before the signal measurements are confirmed.
- A very long document that the professor cannot review quickly.

---

## 15. Main Message to Communicate

The strongest message for the first meeting is:

```text
We selected the real control board, collected the machine documentation, started mapping the
inputs and outputs, and now we want to confirm the safe first prototype scope before building
the interface circuit.
```

This message shows that the project is organized, realistic, and ready for the next stage.
