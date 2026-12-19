# Control Board 04900714

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

## Known Information

| Item | Current Value | Status | Source |
|---|---|---|---|
| Board code under test | `04900714` | Physically confirmed | User-provided board sticker photos dated 2026-08-26 |
| Supplier/catalog code shown in screenshot | `8NS00714` | Found | User-provided screenshot |
| Screenshot description | `NUOVA SIMONELLI AURELIA PLUS ELECTRONIC DEVICE 3/4GRP 230VAC 50/60HZ` | Found | User-provided screenshot |
| Original code shown in screenshot | `04900714` | Found | User-provided screenshot |
| Physical board sticker text | `CUBIC RICERCA AVR4VIP-220V 04900714 ... Rel 6.3` | Found; confirms actual board code is `04900714` and not `04900714.T` | User-provided board sticker photos dated 2026-08-26 |
| Older Aurelia parts-book description | `CENTR. AURELIA PLUS 3/4 GR` / `MAIN ELECTRONIC UNIT AURELIA PLUS` | Found | Aurelia 2008 spare-parts book |
| Related timer variant | `04900714.T` = Main electronic unit Aurelia Plus 2/3/4 group with timer | Found, not selected; physical label shows `04900714` without `.T` | 2023 Simonelli price list and board sticker photos |
| Board role | Main electronic control unit | Confirmed by part type | Screenshot and parts sources |
| First prototype scope | 2 group HIL behavior only | Project scope | Existing project plan |

## Current Decision

The board under test is physically confirmed as `04900714`, not the previous `04900814` candidate and not the `.T` timer variant.

`04900714` is an Aurelia Plus 3/4 group main electronic unit. In the HIL rig, this board is the only real espresso-machine hardware. The surrounding machine is simulated: no real pump, valves, heater, flowmeters, level probe, pressure sensor, temperature probe, touchpad, buttons, boiler, or water path should be required for the prototype.

Groups 3 and 4 should remain optional in the simulator unless the board connector mapping proves those channels must be handled safely.

## Main Risks

| Risk | What It Means | How To Handle It |
|---|---|---|
| The selected board is a 3/4 group Plus board while the prototype scope is 2 group. | Extra outputs such as `EV3` and `EV4` may exist but may not be used. | Emulate only `EV1` and `EV2` first; document any unused board outputs after inspection. |
| The MCD 09-2019 parts book lists `04900814`, not `04900714`. | MCD-derived part and harness data is useful, but it is not exact proof of the selected board pinout. | Use MCD parts as supporting context only; rely on the `04900714` board photos and measurements for wiring. |
| The board sticker confirms part identity, not safe wiring points. | The [wiring map](20_current_wiring_map.md) covers the selected connectors. Unused test points require separate identification. | Measure the real board before connecting Arduino Mega, USB, or a laptop. |
| The board may be sold as a replacement part. | The board may not match every machine harness without adapters or unused connectors. | Compare the physical board connectors to the actual harness before building the interface. |
| A `.T` timer variant exists in the price list. | `04900714.T` may not be the same as `04900714`. | Treat `.T` as a related variant only; the physical board label confirms plain `04900714`. |

## Board Family Comparison

The older Aurelia spare-parts book lists several board variants. This helps avoid mixing the selected board with nearby part numbers.

| Code | Description | Project Note |
|---|---|---|
| `04900713` | Electronic control unit Aurelia VIP 2GR | Not selected. |
| `04900714` | Main electronic unit Aurelia Plus 3/4GR | Selected board under test. |
| `04900714.T` | Main electronic unit Aurelia Plus 2/3/4 group with timer | Related timer variant from the 2023 price list; not selected unless physically confirmed. |
| `04900715` | Control box Aurelia V 2GR | Not selected. |
| `04900716` | Control board Aurelia V 3/4GR | Not selected. |
| `04900717` | Electronic control unit Aurelia S 2GR | Not selected. |
| `04900718` | Electronic control unit Aurelia S 3/4GR | Not selected. |
| `04900814` | Electronic control unit Digit Plus 3/4GR | Previous candidate from MCD/price-list sources; no longer the selected board. |

## Board photo inventory

These entries track the photo set. See the [selected wiring map](20_current_wiring_map.md) for the connections in use and the [bench record](10_test_scenarios_and_fault_injection.md#current-bench-status) for functional status.

| Data | Why It Matters | Status |
|---|---|---|
| Clear photo of board sticker | Confirms actual part code, variant, revision, and whether it is `04900714` or `04900714.T`. | Collected; confirms `04900714`, AVR4VIP-220V, Rel. 6.3 |
| Clear photo of full PCB front | Shows connector names, relay/triac areas, transformer/regulator areas. | Collected. The selected pin map is documented separately. |
| Clear photo of full PCB back | Helps trace connector pins and high-voltage separation. | Missing |
| Close-up of every connector label | Required for wiring and signal map. | Missing |
| Close-up of power supply section | Needed to identify 5 V, 12 V, ground, and isolation. | Missing |
| Close-up of output drivers | Helps identify relays, triacs, optocouplers, transistors, and safe sense points. | Missing |
| Close-up of microcontroller and IC markings | Needed for datasheets and troubleshooting. | Missing |
| Harness or connector-reference photos | Helps map board connectors, even if the HIL rig will not use real machine sensors or loads. | Missing |
| Wire colors and connector positions | Required for repeatable HIL wiring. | Partial. The map lists detector wire colors from the drawing. |

## Control Board Documentation Template

Fill this table after physical inspection.

| Connector | Pin | Wire Color | Label On Board | Connected Machine Part | Direction | Signal Type | Voltage Measured | Notes |
|---|---|---|---|---|---|---|---|---|
| TBD | TBD | TBD | TBD | `PM` pump command | Output | TBD | TBD | Read through isolation; no real pump required. |
| TBD | TBD | TBD | TBD | `EV1` group 1 valve command | Output | TBD | TBD | Read through isolation; no real valve required. |
| TBD | TBD | TBD | TBD | `EV2` group 2 valve command | Output | TBD | TBD | Read through isolation; no real valve required. |
| TBD | TBD | TBD | TBD | `EV3` group 3 valve | Optional output | TBD | TBD | Ignore unless the real harness uses it. |
| TBD | TBD | TBD | TBD | `EV4` group 4 valve | Optional output | TBD | TBD | Ignore unless the real harness uses it. |
| TBD | TBD | TBD | TBD | Flowmeter 1 emulator | Input | Pulse | TBD | Arduino Mega generates compatible pulses after measurement. |
| TBD | TBD | TBD | TBD | Flowmeter 2 emulator | Input | Pulse | TBD | Arduino Mega generates compatible pulses after measurement. |
| TBD | TBD | TBD | TBD | `LP` level-probe emulator | Input | TBD | TBD | Emulate low/full behavior; do not assume logic level. |
| TBD | TBD | TBD | TBD | `EVL` level-valve command | Output | TBD | TBD | Read through isolation; no real fill valve required. |
| TBD | TBD | TBD | TBD | `HE` heater command | Output/control | TBD | TBD | Sense safe command/control point only; no real heater required. |
| TBD | TBD | TBD | TBD | Pressure-feedback emulator | Input/control | TBD | TBD | Identify pressostat vs transducer before emulation. |
| TBD | TBD | TBD | TBD | Display/touchpad | Interface | TBD | TBD | Optional first version. |

## Do Not Assume

Do not assume that a connector is low voltage because it is on the PCB. The board may route mains voltage or relay-switched loads. Every connector must be measured and classified before connecting any Arduino Mega, USB logic analyzer, or laptop.



