# Emulator wiring with real part photos

[06c_photo_wiring.png](06c_photo_wiring.png) shows the emulator setup with a photo of each part and every wire drawn from pin to pin. It carries the same breadboard circuit as [06b](06b_ea_breadboard_layout.png) and adds the relay board, 817 board, Mega, laptop and 5 V supply.

**Status, 26 December 2026:** proposed wiring, not bench-checked. A script compared all 58 drawn wires and 19 resistors and capacitors with the documents and with the pin numbers in both sketches, and found no difference. That checks the drawing, not your bench.

## Read this with the older documents

- **817 board.** The picture uses the one-board layout from the [full wiring drawing](06_two_arduino_wiring.png): Uno outputs on channels 1-3, flow on channel 4. The tables in [06_two_arduino_wiring.md](06_two_arduino_wiring.md) still list flow on channel 1 and separate PC817 chips U1-U3.
- **Grounds.** No wire joins the Uno ground to the Mega ground. They do share ground through USB when both plug into the same computer. The [adapter design](04_adapter_design.md) accepts this for a Raspberry Pi, and a laptop joins them the same way. Unplug both USB cables before testing the two grounds with a meter.
- **Relay header.** The upper row is IN2, IN4, IN6 and so on. The lower row, at the board edge, is IN1, IN3, IN5. This follows the [AZ-Delivery 16-relay datasheet](https://cdn.shopify.com/s/files/1/1509/1638/files/16-Relais_Modul_Datenblatt_AZ-Delivery_Vertriebs_GmbH_012e386d-2f43-4a93-807e-e63137d51cd7.pdf). Check the numbers printed on your own board.
- **Laptop or Raspberry Pi.** The picture shows a laptop. Older documents show a Raspberry Pi. Both do the same job here: power the two Arduinos over USB and run the dashboard in Chrome or Edge.

## What was changed in the photos

These are photos of the same kind of part, not of your own parts, except the Aurelia board. All were straightened, cropped or cut out.

| Part | Picture | Change |
|---|---|---|
| Arduino Uno | Clone with SMD ATmega328P | Header sockets shifted to line up with the printed pin names |
| Arduino Mega | Geekcreit clone | Numbers beside the D22-D53 header printed again |
| Relay board | Board from the project drawing, with relays and screw terminals from another photo | NO, COM, NC and header labels printed again |
| 817 board | From the project drawing | Jumper caps removed. Your outputs may be printed U1-U4. |
| Resistors | One photo | Color bands set to each value. The 5 kΩ bands are assumed. |
| Capacitors | One photo | Numbers set to 152 and 104 |
| 5 V 2 A supply | Photo of a 12 V 5 A adapter | Label replaced. Check that yours says 5 V. |

## Photo sources

| Photo | Author | License |
|---|---|---|
| [Arduino Uno](https://commons.wikimedia.org/wiki/File:Arduino_Uno_board.jpg) | JrawX | CC0 |
| [Arduino Mega](https://commons.wikimedia.org/wiki/File:Arduino_Mega_3.jpg) | L293D | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| [Breadboard](https://commons.wikimedia.org/wiki/File:Breadboard_2.jpg) | Maskaravivek | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| [Relays and screw terminals](https://commons.wikimedia.org/wiki/File:SRD-05VDC-SL-C_5V_one-channel_relay_module.jpg) | Suyash Dwivedi | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| [Ceramic capacitor](https://commons.wikimedia.org/wiki/File:100,000pf_Ceramic_capacitor.jpg) | Suyash Dwivedi | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| [Laptop](https://commons.wikimedia.org/wiki/File:Open_Lenovo_ThinkPad_X220_with_Norwegian_(NO)_Chicony_keyboard_FRU_45N2161.jpg) | Siarhei V | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| [Resistor](https://commons.wikimedia.org/wiki/File:RESE-W04-X-O152-01_(16237026667).jpg) | oomlout | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0) |
| [Jumper wires](https://commons.wikimedia.org/wiki/File:A_few_Jumper_Wires.jpg) | oomlout | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0) |
| [USB cable](https://commons.wikimedia.org/wiki/File:A-B_Usb_Cable.jpg) | oomlout | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0) |
| [Power supply](https://commons.wikimedia.org/wiki/File:ADAP-12V-5A_03_(14338587255).jpg) | oomlout | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0) |
| 817 board, relay board, AC detector | [Circuit_Connections drawing](../aurelia-hil/drawings/Circuit_Connections.drawio.xml) | Original source not recorded |
| Aurelia board | Project photo | Project's own |

Keep this list with the picture. The CC BY-SA photos require credit and the same license, CC BY-SA 4.0, on the combined picture. Before publishing it outside the project, replace the three pictures with no recorded source by your own photos.

## Changing the picture

The build files are in `tmp/photo-wiring/` on the PC where it was made. That folder is not in git. Its `README.txt` gives the steps, including how to swap in a photo of your own board.
