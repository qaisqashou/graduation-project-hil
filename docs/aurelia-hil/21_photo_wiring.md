# Main board wiring with real part photos

[21_main_board_photo.png](21_main_board_photo.png) shows the real Aurelia test bench with a photo of each part and every Group 1 wire drawn from pin to pin. It covers the Aurelia board, Mega, 16-relay board, 8-channel AC detector, LCA710, 5 V supply, laptop, resistors and cables.

**Scope:** Group 1, hot water, temperature, water level, pump, fill valve and Heater Enable. Group 2 is left out because the project presents Group 1 only. Its connections stay in the [wiring map](20_current_wiring_map.md): relays 9-13, Mega D6 and D35-D39, Inputs 22 and 23. The Group 2 valve EV2 (Outputs 2) is not monitored.

**Danger:** the Aurelia Outputs, Power Input and the detector's L/N screws carry 220-234 V AC. Switch off and unplug the mains before touching any wire. Use mains-rated wire there.

**Status, 27 December 2026:** a script compared the drawing with the 54 rows of the [connection tables](CIRCUIT_CONNECTIONS.md) that belong to this scope, with two changes from the wiring map (LCA710 for Group 1 flow, and Heater Enable on detector channel 4), and found no difference. The connection tables now include the Heater Enable change too. The other 19 connected rows belong to Group 2. The Mega pins were also compared with the [sketch](../../hil_firmware/hil_firmware.ino). This checks the drawing, not the bench. If the picture and the wiring map ever differ, use the wiring map.

## Check these on the bench

| Item | What the picture shows | What is missing |
|---|---|---|
| LCA710 legs | Pin 1 from D5 through the resistor, pin 2 to Mega GND, pin 6 to Inputs 26, pin 4 to Inputs 25 | Nothing. The operator confirmed pins 1, 2, 4 and 6. They match the AC/DC layout in the [LCA710 datasheet](https://www.rcscomponents.kiev.ua/datasheets/lca710.pdf). |
| LCA710 resistor | 240 Ohm | The operator gave this value from memory. Measure it with the power off and one leg lifted. |
| Relay 14 (hot water) | Screws in the order NC, COM, NO from the top | Taken from the [AZ-Delivery 16-relay datasheet](https://cdn.shopify.com/s/files/1/1509/1638/files/16-Relais_Modul_Datenblatt_AZ-Delivery_Vertriebs_GmbH_012e386d-2f43-4a93-807e-e63137d51cd7.pdf). The labels in the original drawing's picture differ. Follow the names printed on the board. |
| Heater Enable | Outputs 10 to L4, SO4 to D27 | No bench reading is recorded. The dashboard shows the D27 reading because `HEATER_ENABLE_WIRED` is `true` in [serialProtocol.js](../../hil-dashboard/src/domain/serialProtocol.js). |
| Mains feed to the Aurelia | Not drawn | The wiring map does not list it. |

The pump output, Outputs 5, still reads about 220 V all the time. See the [bench status](10_test_scenarios_and_fault_injection.md#current-bench-status).

## Pictures used

Only the Aurelia photo shows the project's own part. The others show the same kind of part and may look different from yours.

| Part | Source | Change |
|---|---|---|
| Aurelia board | Project photo, 26 August 2026 | Straightened, cut out, pin numbers added |
| AC detector, relay board base | Pictures inside the [project drawing](drawings/Circuit_Connections.drawio.xml) | Enlarged, labels added, one extra detector pin removed |
| [6-pin chip](https://commons.wikimedia.org/wiki/File:CWT-300ATX-A_-_4N35-92652.jpg) | Raimond Spekking, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | A 4N35 in the same kind of package, cut out and marked LCA710 |
| Mega, relays, laptop, resistors, jumper wires, USB cable, supply | Listed in the [emulator picture sources](../aurelia-emulator/06c_photo_wiring.md#photo-sources) | Same changes as listed there. The 240 Ohm resistor has red, yellow and brown bands. |

The resulting picture includes CC BY-SA 4.0 and CC BY-SA 2.0 photos. Keep the credits when sharing it.
