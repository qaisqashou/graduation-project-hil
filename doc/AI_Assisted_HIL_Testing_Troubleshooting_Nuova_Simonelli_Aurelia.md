# AI-Assisted Hardware-in-the-Loop Testing and Troubleshooting Platform for Commercial Espresso Machine Control Boards

## A Case Study on the Nuova Simonelli Aurelia Plus Electronic Control Unit (04900714)

## Project Description

Our graduation project aims to develop an **AI-Assisted Hardware-in-the-Loop (HIL) Testing and Troubleshooting System** for the **Nuova Simonelli Aurelia Plus commercial espresso machine control board**. The project focuses on testing and diagnosing the controller board without requiring the complete coffee machine to be connected during every test.

Commercial espresso machines rely on electronic control boards to manage the brewing process, boiler heating, water filling, pumps, solenoid valves, temperature regulation, and safety functions. Diagnosing faults in these boards normally requires the complete machine to be assembled and operating correctly. This process is expensive, time-consuming, and sometimes unsafe because the machine contains high-voltage electrical circuits, heating elements, pumps, and pressurized water systems.

To solve this problem, our project replaces the physical coffee machine with a **software simulation** while keeping the **original Nuova Simonelli Aurelia Plus Electronic Control Unit (04900714)** as the only real espresso-machine hardware under test. No real pump, solenoid valves, heater, boiler, water path, flowmeters, level probe, pressure sensor, temperature sensor, touchpad, or buttons are required for the prototype.

This approach is known as **Hardware-in-the-Loop (HIL) testing**, where the real hardware remains in the system while the physical environment is replaced by a software simulation and safe electrical emulators.

## System Architecture

### 1. Real Control Board

The original **Nuova Simonelli Aurelia Plus Electronic Control Unit (04900714)** is the hardware being tested.

The selected board is an Aurelia Plus 3/4 group main electronic unit. The first prototype should model only Group 1 and Group 2 unless the board connector mapping proves that Groups 3 and 4 must be handled safely.

The board outputs commands for:

- Boiler heating path
- Pump command
- Boiler filling valve command
- Brew group solenoid valve commands
- Cup warmer command
- Water mixer valve command
- Display and user interface signals

The HIL system emulates the board inputs for:

- Flowmeter pulses
- Temperature feedback, if the board expects it
- Water level feedback
- Pressure switch or pressure feedback
- Main switch or power-state feedback, if needed
- Brewing buttons or touchpad signals
- Other machine status signals

### 2. Hardware Interface

An **Arduino or ESP32** acts as the communication bridge between the controller board and the software simulation.

It:

- Reads board outputs through isolation and forwards them to the simulation.
- Generates simulated sensor, switch, and user inputs and sends them back to the controller board through protected emulator circuits.

### 3. Coffee Machine Simulation

The simulation represents the complete behavior of the espresso machine.

Examples:

- Pump command ON -> virtual water flow is simulated.
- Heater command ON -> virtual boiler temperature or pressure increases.
- Brew valve command ON -> virtual brewing process starts.
- Temperature or pressure reaches target -> emulated feedback value is returned to the board.

The simulation can also inject faults such as:

- Level-emulator failure
- Temperature-emulator failure
- Flowmeter pulse failure
- Valve-command mismatch
- Heater-command or pressure-feedback failure
- Wiring or emulator faults

### 4. AI Troubleshooting Assistant

The AI analyzes:

- Wiring diagrams
- Board documentation
- Simulation state
- Test logs
- Input/output behavior
- Troubleshooting rules

The AI compares expected behavior with actual behavior and recommends diagnostic steps.

## System Workflow

1. User starts a test.
2. Simulation initializes the virtual machine.
3. Arduino sends emulated inputs to the controller board.
4. Controller board processes the inputs.
5. Controller board generates output commands.
6. Arduino reads the isolated outputs.
7. Simulation updates the virtual machine.
8. New simulated sensor values are returned to the controller board.
9. AI analyzes the complete test and reports any faults.

## Example Test

1. User starts the Group 1 coffee test.
2. Arduino sends the emulated button signal.
3. Controller board activates pump and brew-valve commands.
4. Simulation shows virtual water flow.
5. Simulation generates flowmeter pulses.
6. Controller board counts the pulses.
7. The board stops brewing at the programmed volume.

If any step fails, the AI provides troubleshooting guidance.

## Expected Outcomes

- Hardware-in-the-Loop testing
- Safe controller board testing
- Virtual espresso machine simulation
- Automated testing
- AI-assisted troubleshooting
- Guided fault diagnosis
- Reduced testing time
- Reduced dependence on the physical machine

## Conclusion

This project combines Artificial Intelligence, embedded systems, simulation, and Hardware-in-the-Loop testing to create an intelligent diagnostic platform for the **Nuova Simonelli Aurelia Plus Electronic Control Unit (04900714)**. The same methodology can later be extended to other commercial control boards.


