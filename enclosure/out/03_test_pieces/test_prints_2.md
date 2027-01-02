# Test prints 2: USB corner, cable gland and display front

| Plate | What is on it | State |
|---|---|---|
| [all_tests.3mf](all_tests.3mf) | Plates 1, 2 and 3 in one print | **The easiest way,** with [its own page](all_tests.md). 221 g, about 6.1 hours. First choose the window below |
| [plate_2.3mf](plate_2.3mf) | USB corner, USB plate, blank plate, rear plate | **You can print it now.** 114 g of PLA, about 2.8 hours |
| [plate_3.3mf](plate_3.3mf) | Display front and 16 push pins | **First choose the window below.** 41 g, about 1.4 hours |

All plates use the sizes from your [paper check](../04_visuals/paper_check_result.png). Please print no large part before all six tests are done.

All sizes are in millimetres. A gap "per side" is the space on each side of a part. The total gap is twice that.

![The two plates and the three tests](../04_visuals/test_prints_2.png)

**You want your own M3 × 10 screws everywhere, without metal inserts.** So skip test 2. [The second print](second_print.md) has new pieces for these screws: a display front, a USB plate with a piece of wall, and two joint halves. It also has wider pins and the first real parts of the box.

## First choose the display window

Your photo of page 6 shows that the whole green card is 100 × 46. The glass is 66.8 × 16.1. So a window of 142 × 71 would be larger than the whole card, and you would see its pins, its screws and the inside of the box. You can check this in a second: a bank card is 85.6 wide, and the display card is only about 14 wider.

![Window A and window B](../04_visuals/display_choice.png)

| | A: fitted window (recommended) | B: one opening |
|---|---|---|
| Opening | 68.8 × 18, only the glass | 68.8 × 37, the glass and the buttons |
| Buttons | Four printed push pins, 8 wide | You reach in with a finger |
| You see | The glass and four pins | Also the green card |
| Dust | Mostly stays out | Gets in |
| Extra parts | Four loose pins that must fit | None |

Plate 3 and the file with all pieces are made for A. **If you want B, tell us before you print them.** Plate 2 is the same for both.

## Print only plate 2 or 3

1. Double-click the plate to open it in Bambu Studio. If it asks, choose *Open as project*.
2. Check the printer (X1 Carbon, 0.4 nozzle), the plate (Textured PEI) and the filament (Bambu PLA Basic). We planned dark grey for plate 2 and light grey for plate 3, but any colour works for a test.
3. Press *Slice plate*. It should show about the grams and hours from the table above. Each piece brings its own settings and already lies the right way, so change nothing else.
4. Print. Then break off the brim, the thin border around the USB corner.

## What you need

| For | Parts and tools |
|---|---|
| Test 4 | Your Arduino Mega, USB cable and laptop. Tape and side cutters. Then [the new USB plate and its piece of wall](second_print.md#5-test-the-usb-plate), four of your M3 × 10 screws and a cable tie, at most 4.8 wide |
| Test 5 | An M20 × 1.5 nylon cable gland for 8 mm cable, with its nut. If the shop has none, PG13.5 is almost the same size. PG9, PG11 and M16 are too small for the hole of 20.5. About 50 cm of spare cable like your mains cable. Two spanners |
| Test 6 | Your display card, [the new display front](second_print.md#3-test-the-display-front) and four of your M3 × 10 screws |

**Before every test: unplug the mains, the 5 V supply and the USB cable.** Take photos of the wires before you pull them off.

## Test 4: the USB corner

**It proves** that your plug goes through the wall and fully into the Arduino, and that the board doesn't bend.

**On the bed:** the corner stands the way it does in the box. Both plates lie with their visible face down.

![Section through the USB socket](../04_visuals/usb_section.png)

**Your screws don't hold in this wall.** Its four holes are 4.2, for metal inserts. So use it only for the plug and the laptop. Your screws and the pull on the cable come with [the new USB plate and its piece of wall](second_print.md#5-test-the-usb-plate).

Put it together:

1. Cut the thin post out of the wall opening. It only held up the edge during the print.
2. Lay the Arduino on the four small pads and push it into the corner stop. Look through its two screw holes at the USB end. You should see a small dimple in the middle of each.
3. Hold the board there with tape over its far end. In the real box, small printed clamps with your M3 × 10 screws do this. A screw in these two holes has no room: its head needs 3.0 from the centre, and only about 2.3 is free.
4. Tape the USB plate to the outside, with its four holes over the four holes of the wall.

Then test:

5. Push the plug in from outside until it stops, and pull it out again. Do this ten times and watch the board from the side.
6. Connect the laptop. Check that it finds the Arduino, upload [hil_firmware](../../../hil_firmware/hil_firmware.ino) as you always do, and open the serial monitor at 115200. A new line with `t_ms` must arrive twice a second.
7. Only if you like: hold the blank plate there instead, to see how the wall looks in version 1. The blank plate needs no test.

| Look at | Pass | If not, we change |
|---|---|---|
| Upper edge of the wall opening | Straight, no hanging threads | In your first print, threads hang down. So the new piece of wall has two thin posts instead of one (`PLATE.span_2`) |
| Dimples | Both in the middle of the holes, less than 0.5 off | `PLACE.arduino`. Tell us the direction |
| Plug in the opening | Free on all four sides. Measure each gap with a ruler: 1.5 with the largest standard plug, more with a smaller one | Left or right: `PLACE.arduino`. Up or down: `USB.centre_height`, now 5.5. Too tight: `USB.opening`, now 14.5 × 13.5 |
| Plug in the socket | It goes in as far as without the wall, and you can hold it with your fingers | `USB.opening` |
| Arduino while you push | It doesn't bend | `ARDUINO.pads` |
| Laptop | Finds the board, uploads, receives data | Try the same cable without the box first |

If the opening is wrong, only the small USB plate is printed again, never the wall.

**This test can't show the closed lid**, because the test piece has none. We repeat steps 5 and 6 on the real box with the lid closed, and pull on the cable there.

## Test 5: the rear plate and its cable gland

**It proves** that the hole fits an M20 gland, that the plate survives a tight nut, and that a pull on the cable stops at the gland.

**On the bed:** the visible face with "220 V" lies down.

**Use a spare piece of cable that is connected to nothing.** This plate is plain PLA and only for this test. The real box gets a new one in ABS.

1. Push the gland through the hole from the side with "220 V". Put on the nut from behind and tighten it with two spanners, firmly but not with full force.
2. Push the cable through and tighten the cap of the gland. Draw a pen line on the cable where it leaves the cap.
3. Lay the plate over a 60 wide gap between two equal piles of books, "220 V" down, so the cable hangs down.
4. Tie a bag with 5 kg (five full 1-litre bottles) to the cable for one minute. Keep the bag just above the floor and your feet away. The 5 kg is our own figure, not a standard.
5. Take the bag off. Bend and twist the cable at the gland by hand.

| Look at | Pass | If not, we change |
|---|---|---|
| Thread in the hole | Goes in by hand, without a knife | `PLATE.gland_hole`, now 20.5 |
| Plate after the nut and the 5 kg | No crack, no white line | `PLATE.out`, now 3.08 thick |
| Pen line | Moved less than 1 | A gland with a better range for 8 mm cable |
| Bending the cable | It touches only the gland, never the edge of the plate | The gland |

## Test 6: the display front

**It proves** that the window shows the whole glass, that the four posts hold your card, and that the push pins work the buttons.

**On the bed:** the visible face lies down on the textured plate. The pins stand on their wide end.

![The three sizes of the display front and a section](../04_visuals/display_sizes.png)

There are four sizes of push pins, because we could only estimate the height of the buttons from your photos:

| Notches | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Thickness of the wide end | 0.8 | 1.3 | 1.8 | 2.3 |

1. Take [the new front](second_print.md#3-test-the-display-front). Turn a screw into each post until its head touches, and take it out again. Your screws don't hold in the posts of the first front.
2. Lay the front face down across two books, with the four round holes over the gap. Drop a pin with 2 notches into each hole, with the wide end up. The pins stick out 1.5 below, so on a flat table they would press the buttons.
3. Lay the card on the four posts, glass down. Hold it at its ends and never press on the glass.
4. Look between the posts from the side. The black frame of the screen must not touch the front. We expect 1.3 between them, but 0.3 to 2.3 is possible. If it touches, put a 0.5 washer on each post.
5. Fix the card with the four M3 × 10 screws. Stop when they touch.
6. Turn it over and press every button. You should feel the click. You need no power for this.
7. Try the other pins. The best one is the thickest that doesn't press the button by itself.

| Look at | Pass | If not, we change |
|---|---|---|
| Window | You see the whole glass, with the same border left and right | `FRONT.window`, `DISPLAY.glass` |
| Posts | All four screws go in by hand | `DISPLAY.holes`. Tell us the direction |
| Black frame | It doesn't touch the front | `FRONT.stand`, now 13 |
| Pins | They slide without sticking and don't fall out | `FRONT.pin_gap`, now 0.25 per side |
| Buttons | Every button clicks, and none is pressed by itself | `FRONT.disc_steps`: we use the best pin |

## Try your screws on two boards

This needs no print, and it decides the next trays. Keep everything unplugged.

- **Relay board:** in your photo, the blue screw terminals seem to cover part of the two left holes. Put one of your screws through each of the four holes from above. Does the head lie flat everywhere?
- **Aurelia:** the green terminal is close to the front right hole. Try the same with its four holes. This is only to check the room for the head, so take the screws out again. In the box, this board gets nylon screws of the same size.

## Write your results here

| Test | Question | Your answer |
|---|---|---|
| 6 | Window A or window B? | |
| 4 | Are the dimples in the middle of the two holes? | |
| 4 | Gap beside the plug: left, right, above, below? | |
| 4 | Did the board bend when you pushed the plug in? | |
| 4 | Did the laptop find the board, upload and receive data? | |
| 4 | Do your four screws still hold the new USB plate the third time, also when you pull the cable? | |
| 5 | Does the gland fit, and did the cable slip with 5 kg? | |
| 5 | Did the plate crack? | |
| 6 | Do you see the whole glass? Is it in the middle? | |
| 6 | Which pin is best: 1, 2, 3 or 4 notches? | |
| 6 | How much space is between the black frame and the front? | |
| – | Which screw heads lie flat on the relay board and on the Aurelia? | |

A photo of each finished test helps, above all of the plug in its opening.

## All gaps in one table

| Place | Size of the hole | Size of the part | Gap per side | Total gap |
|---|---|---|---|---|
| USB plug, width | 14.5 | 11.5, the largest standard plug | 1.5 | 3.0 |
| USB plug, height | 13.5 | 10.5 | 1.5 | 3.0 |
| USB socket to the wall | – | – | 1.1, one side only | – |
| Arduino in its corner stop | – | – | 0.3 at two sides, the other two are open | – |
| M3 screw through a wall plate | 3.4 | 3.0 | 0.20 | 0.40 |
| Head of your screw in a corner of the new plates | 6.6 | 6.0 | 0.30 | 0.60 |
| Cable tie in its slot | 5.4 | 4.8 | 0.30 | 0.60 |
| Gland in the rear plate | 20.5 | 20.0 | 0.25 | 0.50 |
| Window around the glass, width | 68.8 | 66.8 | 1.0 | 2.0 |
| Window around the glass, height | 18.0 | 16.1 | 0.95 | 1.9 |
| Card in the wall opening, width | 106 | 100 | 3.0 | 6.0 |
| Card in the wall opening, height | 51 | 46 | 1.8 below, 3.2 above | 5.0 |
| Push pin in its hole | 8.5 | 8.0 | 0.25 | 0.50 |
| M3 screw in a hole of the card | 3.6 | 3.0 | 0.30 | 0.60 |
| Your screw in a post of the new front or in the new piece of wall | 2.9 | 3.0 | −0.05 | −0.10 |

A minus means that the hole is smaller than the part on purpose. All sizes are in [params.py](../../params.py). The drawings with dimensions are in [test_prints_2.pdf](../04_visuals/test_prints_2.pdf): the USB wall, the section with the plug, and the display front.

## What is checked, and what is not

- **Checked on the computer:** Bambu Studio's command line slices the finished files, every piece stays on the bed, and nothing needs supports. The openings, holes, pins and insert holes have the right widths in the G-code. In the model, the Arduino, the plug, the gland, the card and all screws fit together without overlaps.
- **Pending:** everything that needs plastic, your plug, your gland and your card. We have not measured your USB plug, and the heights on the display card are estimates from photos.
- **Only for the test:** the plain PLA of the rear plate. In the real box, this plate is ABS. Your metal screws can hold it, because their holes are closed inside and end 25 away from the cable gland, the nearest 220 V part.

## Sources

- USB plug and socket: [USB 2.0 specification](https://www.usb.org/sites/default/files/usb_20_20240927.zip). Arduino holes and USB position: [Arduino Mega 2560 data sheet](https://docs.arduino.cc/resources/datasheets/A000067-datasheet.pdf).
- Heads of the screws: [DIN 7985 table](https://fasten.it/norms/norm/din_7985) for yours. The pieces of the first print were made for [DIN 912](https://boltsparts.github.io/en/parts/standards/DIN912.html) and countersunk [DIN 7991](https://fasten.it/en/Norms/Norm/DIN%207991) screws.
- Cable gland: Lapp [SKINTOP ST-M](https://contentmedia.lappcdn.com/e/lapp/ReSPkZ5ZTF5HEmZgygzLWg~~/DB53017010DE.pdf) holds 6 to 12, [SKINTOP ST-HF-M](https://media.lappcdn.com/6/657/65790/2d2801c47c52482694e5669f21f73237.pdf) holds 7 to 13. We found no source for the size of the hole, so 20.5 is our assumption. The threads are 15.2 wide for PG9, 16 for M16, 18.6 for PG11, 20 for M20 and 20.4 for PG13.5: [Altech data sheet](https://www.e-sonic.com/productfiles/mf-ALT/5306130-Altech-datasheet-12526652.pdf), seen only in a search result.
- Display: a [data sheet of the same display type](https://www.vishay.com/docs/37217/016m002b.pdf) gives a visible area of 66 × 16, a black frame of 71.2 × 25.2 and a green board of 80 × 36. Your photo shows the same sizes, within 1.
