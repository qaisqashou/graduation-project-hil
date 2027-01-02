# All test prints in one go

**You can print this now: [all_tests.3mf](all_tests.3mf).** It holds all 36 pieces of plates 1, 2 and 3 on one printer plate: 221 g of PLA, about 6.1 hours.

![Every piece with its name and the number of its test](../04_visuals/all_tests.png)

**The pieces are printed. Four small tests come first, each with one picture that shows the pieces in your own photo:**

1. [Screw test](../04_visuals/step_1_screws.png): **done.** Block 29 is the best for your M3 × 10 screws, so the second print has holes of 2.9.
2. [Joint test](../04_visuals/step_2_joint.png): which flat pins are best? You found that even 1 dot is not tight enough, so wider pins come with [the second print](second_print.md).
3. [Clip test](../04_visuals/step_3_clips.png): do the clips hold your cables? **Do this one now,** because three more clips come with the second print.
4. [USB plate test](../04_visuals/step_4_usb_plate.png): do your screws hold the USB plate? The new plate and its piece of wall come with [the second print](second_print.md#5-test-the-usb-plate).

**You want your own M3 × 10 screws everywhere, without metal inserts.** So skip test 2. [The second print](second_print.md) has new pieces for these screws: a display front, a USB plate with a piece of wall, and two joint halves. It also has wider pins and the first real parts of the box.

## Before you print

- **The display front has window A:** only the glass shows, and four push pins work the buttons. If you want [window B](test_prints_2.md#first-choose-the-display-window), tell us first.
- **Everything comes out in one colour.** Take the colour you want for the box, because [some pieces can stay](#what-you-can-keep). At least 250 g should be left on the spool.

## Print it

1. Double-click [all_tests.3mf](all_tests.3mf) to open it in Bambu Studio. If it asks, choose *Open as project*. **If somebody else prints it,** send [all_tests_for_lab.zip](all_tests_for_lab.zip). They unzip it and open the file inside. Don't send the 3MF itself by WhatsApp: it arrives with a zip icon, because WhatsApp adds `.zip` to the name and Windows hides it.
2. Check the printer (X1 Carbon, 0.4 nozzle), the plate (Textured PEI) and the filament (Bambu PLA Basic).
3. Press *Slice plate*. It should show about 221 g and a little over 6 hours. Don't use *Arrange* and change nothing else: every piece already has its settings and its checked place.
4. Wash the printer plate with warm water and dish soap, and dry it. Leave the front door of the printer open. If it gets too warm inside, PLA turns soft before the nozzle and can block it.
5. Start the print and watch the first layer. All 36 pieces should stick.
6. When it is done, let the plate cool down. Take the pieces off and sort them by test with the picture. Break off the brim, the thin border around the USB corner, the tray piece, the insert block and both joint halves.

The flat plates are done after about 3 hours. After about 5.4 hours only the USB corner and the two joint halves are still printing.

**If one piece comes loose,** leave out only this piece on the printer's screen, and the rest goes on. Bambu says that this works on the X1 printers with up to 64 pieces on a plate. We have not tried it on your printer. To print the piece again later, open [plate 1](plate_1.3mf), [plate 2](plate_2.3mf) or [plate 3](plate_3.3mf) and delete the other pieces there.

## Start here: four checks without screws or inserts

These checks only show whether things fit. The six tests below also show whether they are strong enough.

First unplug the mains, the 5 V supply and the USB cable, and take photos of the wires before you pull them off. Then break off the brim, the thin border at the bottom of both joint halves, the tray piece, the insert block and the USB corner. The joint can't close while its border is on.

1. **USB, part of [test 4](test_prints_2.md#test-4-the-usb-corner).** Cut the thin post out of the wall opening. Lay the Arduino on the four small pads and push it into the corner stop, with its USB socket to the wall. Look through its two screw holes beside the socket: a small dimple should be in the middle of each. Tape the USB plate to the outside, with its four holes over the four holes of the wall. Hold the Arduino with one hand and push the plug in from outside.
   - *Good:* the plug goes in fully and touches the plate on no side.
2. **Display, part of [test 6](test_prints_2.md#test-6-the-display-front).** Lay the display front face down across two books, with the four round holes over the gap. Drop in four push pins with 2 notches, wide end up. Lay the display card on the four posts, glass down. Hold the card at its ends, never on the glass. Turn everything over and press the four pins.
   - *Good:* you see the whole glass, every button clicks, and none is pressed by itself.
   - A button doesn't click: take pins with more notches. A button is pressed all the time: take fewer notches.
3. **Joint, part of [test 1](test_prints.md#test-1-the-joint), [with a picture](../04_visuals/step_2_joint.png).** Push two flat pins with 4 dots into half A, dots up. Push half B on. Then try 3 dots, 2 dots and 1 dot.
   - *Good:* the seam closes completely. The best pins are the ones with the fewest dots that still go in by hand.
   - Even 1 dot is loose: [the second print](second_print.md#4-test-the-joint) has wider pins.
4. **Clips, part of [test 3](test_prints.md#test-3-the-rail-and-the-clips), [with a picture](../04_visuals/step_3_clips.png).** Hold the clips in your hand. Push a few jumper wires into the ring, and slide the flat cable into the long clip.
   - *Good:* the cables go in without force and stay in when you shake the clip.

**Send us** a close photo of each check, the best number of notches and the best number of dots.

## Test it

| Test | Pieces | Guide |
|---|---|---|
| 1 | Half A, half B, eight pins | [The joint](test_prints.md#test-1-the-joint) |
| 2 | Insert block | [The inserts](test_prints.md#test-2-the-inserts). **Skip it,** because your screws need no inserts |
| 3 | Tray piece with rail, tie base, jumper clip, flat cable clip | [The rail and the clips](test_prints.md#test-3-the-rail-and-the-clips) |
| 4 | USB corner and USB plate. The blank plate needs no test | [The USB corner](test_prints_2.md#test-4-the-usb-corner). For your screws: [the new plate and its piece of wall](second_print.md#5-test-the-usb-plate) |
| 5 | Rear plate | [The cable gland](test_prints_2.md#test-5-the-rear-plate-and-its-cable-gland) |
| 6 | Display front, sixteen push pins | [The display front](test_prints_2.md#test-6-the-display-front) |

Do them in this order: 3, 4, 5, and then 1 and 6 with the second print. Both guides have a table for your results.

## What you need

| Have, buy or borrow | How many | Tests |
|---|---|---|
| Your M3 × 10 screws | 14 at most | 1, 3, 4, 6 |
| Cable ties, at most 4.8 wide | 2 | 3, 4 |
| Nylon cable gland M20 × 1.5 for 8 mm cable, with its nut | 1 | 5 |
| Spare cable like your mains cable, about 50 cm long | 1 | 5 |

- **Tools:** a cross-head screwdriver, a 2.5 drill, a clamp, side cutters, tape, a metal ruler, two spanners, safety glasses.
- **From the bench:** Arduino Mega, USB cable, laptop, display card, jumper wires and the flat cable. Unplug everything first.
- **At home:** printer paper, some books, a bag and five full 1-litre bottles.
- **Don't buy** inserts, other screws or spacers. You don't need a soldering iron.

## What you can keep

| Can stay in the real box if its test passes | Only for the tests |
|---|---|
| Three clips and the four best push pins. From [the second print](second_print.md): the new display front, the new USB plate, the beam, the blank plate for the rear and three more clips | Display front, USB plate and blank plate of the first print, because their corners are not made for your screws. Half A and half B, eight pins, insert block, tray piece, USB corner, rear plate, the other twelve push pins |

**Never use this rear plate with 220 V.** It is plain PLA and only for the test. The real box gets a new one in ABS.

## What is checked, and what is not

- **Checked on the computer:** Bambu Studio's command line slices the finished file. Everything stays on the bed, at least 4.9 mm is free between two pieces, and nothing needs supports. Every piece gets the same layers and the same amount of plastic as on its own plate.
- **Pending:** the real print, and everything that the six tests have to show.

## Sources

- Leaving out one piece: [Bambu Lab, skipping objects](https://wiki.bambulab.com/en/general/skipping-objects).
- Open door for PLA: [Bambu Lab, how to avoid nozzle clogs](https://wiki.bambulab.com/en/knowledge-sharing/how_to_avoid_nozzle_clogs).
