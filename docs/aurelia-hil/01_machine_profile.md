# Machine Profile

## Project Target

| Field | Value | Status | Source |
|---|---|---|---|
| Brand | Nuova Simonelli | Confirmed | User context and PDFs |
| Machine family | Aurelia | Confirmed | User manual, spec sheet, parts books |
| Project version | Aurelia MCD | Confirmed | MCD spare-parts book |
| MCD parts book version | 09-2019 | Found | [nuova-simonelli-aurelia-mcd-71691.pdf](../references/manuals/nuova-simonelli-aurelia-mcd-71691.pdf) |
| Group count for project | 2 group | User-confirmed | Current project scope |
| Control-board code under test | `04900714` | Physically confirmed from board sticker photos | User-provided photos dated 2026-08-26, previous screenshot, and Aurelia 2008 parts book |
| Project method | Hardware-in-the-loop testing | Confirmed project concept | Existing project document |

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**
| Physical HIL hardware | Only the `04900714` main board is real hardware; all sensors, loads, and machine behavior are simulated/emulated | User-confirmed scope | Current project decision |

## Useful 2 Group Specifications

| Specification | Value | Status | Source |
|---|---|---|---|
| Electrical supply | 220 V, voltage range 208-240 V | Found | [Aurelia 2 group Spec Sheet.pdf](../references/manuals/Aurelia%202%20group%20Spec%20Sheet.pdf) |
| Power | 4500 W | Found | Spec sheet and user manual |
| Current draw | 21 A | Found | Spec sheet |
| Receptacle | NEMA L6-30 twist | Found | Spec sheet |
| Water line | 3/8 inch dedicated cold water line with shut-off valve | Found | Spec sheet |
| Max water hardness | 3 gpg or 50 ppm | Found | Spec sheet |
| Minimum incoming water flow | 35 GPH | Found | Spec sheet |
| Maximum line pressure | 70 PSI / 5 BAR | Found | Spec sheet |
| Counter space | 31 in width, 22 in depth, 21 in height | Found | Spec sheet |
| Machine weight | 195 lb | Found | Spec sheet |
| Shipping size and weight | 34 in width, 25 in depth, 27 in height, 205 lb | Found | Spec sheet |
| User manual net weight | 74 kg / 136 lb for 2 groups | Found, verify formatting | [Aurelia User Manual.pdf](../references/manuals/Aurelia%20User%20Manual.pdf) |
| User manual gross weight | 80 kg / 176 lb for 2 groups | Found, verify formatting | User manual |

## Project Assumptions

| Assumption | Reason | Verification Needed |
|---|---|---|
| The HIL prototype will model only Group 1 and Group 2 first. | The selected board is a Plus 3/4GR board, but the current prototype scope is 2 group behavior. | Confirm whether `EV3` and `EV4` outputs exist and leave them unused unless the board requires them. |
| No real sensors or machine loads are used in the prototype. | The only physical espresso-machine part is the main board. | Design emulator circuits for flowmeter, level, pressure, temperature, and button inputs; design isolated sensing for output commands. |
| `EV1` and `EV2` are the main brew solenoid outputs. | Electrical diagrams identify them as solenoid valve unit 1 and unit 2. | Confirm connector pins and voltage on the real board. |
| Pump and brew valve activation should happen together during coffee delivery. | User manual states that during brewing the unit pump is activated and the unit solenoid valve is opened. | Confirm exact timing with board output measurements. |
| Boiler level behavior must be included. | The manual describes automatic boiler level maintenance and level error handling. | Confirm level probe type and level valve output behavior. |
| Pressure/temperature behavior must be included at least at logic level. | The manual describes pressostat/pump adjustment and pressure/temperature related errors. | Confirm which pressure or temperature inputs the board expects, then emulate them correctly. |

## Prototype Scope

### Include In First Version

| Machine Area | Signals / Parts | Why It Matters |
|---|---|---|
| Group 1 brewing | `EV1` command, pump command, flowmeter 1 emulator | Basic board output and dosing feedback test. |
| Group 2 brewing | `EV2` command, pump command, flowmeter 2 emulator | Confirms both group channels. |
| Boiler filling | `LP` emulator, `EVL` command, pump command | Required for level error and fill logic. |
| Boiler heating | `HE` command, relay/contactor command, pressure feedback emulator | Required for heater and pressure troubleshooting. |
| Error handling | Doser error, level error, pressure/temperature error, overcurrent | Core AI troubleshooting demonstration. |
| Logging | Expected state, actual state, timestamps | Required for AI diagnosis and report generation. |

### Optional After First Version

| Machine Area | Reason To Delay |
|---|---|
| `EV3` and `EV4` | They are for 3/4 group variants and should be unused unless board connector mapping shows they must be handled. |
| Cup warmer output `EVC` | Useful but not necessary for first HIL proof. |
| Hot/cold water mixer `EVHW` | Useful after core brew and boiler loops work. |
| Display/touchpad communication analysis | Valuable, but can become complex if serial or multiplexed. |
| Optional temperature probe behavior | Include only after measuring whether the board expects a `TP` input. |

