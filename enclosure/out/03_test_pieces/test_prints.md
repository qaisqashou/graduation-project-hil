# Test prints 1: joint, inserts, drill rail and cable clips

**The easiest way is to print all six tests at once: [all_tests.md](all_tests.md) shows how.** Or print only the pieces of this guide: [plate_1.3mf](plate_1.3mf), 67 g of PLA, about 2.1 hours. The USB corner, the display front and the piece for the mains cable have [a guide of their own](test_prints_2.md). Most large parts of the box wait for a test. [The print plan](../05_guide/print_plan.md#test-first) says which.

All sizes are in millimetres. A gap "per side" is the space on each side of a part. The total gap is twice that.

![The plate and the three tests](../04_visuals/test_prints_1.png)

**You want your own M3 × 10 screws everywhere, without metal inserts.** So skip test 2. [The second print](second_print.md) has new pieces for these screws: a display front, a USB plate with a piece of wall, and two joint halves. It also has wider pins and the first real parts of the box.

## Print only plate 1

1. Double-click [plate_1.3mf](plate_1.3mf) to open it in Bambu Studio. If it asks, choose *Open as project*.
2. Check the printer (X1 Carbon, 0.4 nozzle), the plate (Textured PEI) and the filament (Bambu PLA Basic).
3. Press *Slice plate*. It should show about 67 g and 2.1 h. Each piece brings its own settings and already lies the right way, so change nothing else.
4. Print. Then break off the brim, the thin border around the larger pieces, and clean the edges with a knife.

You only need the folder [parts](parts/) to print one piece again. The file `solid_zone_for_the_slicer` in it is a helper, not a piece.

## What you need

| For | Parts and tools |
|---|---|
| Tests 1 and 3 | 6 of your M3 × 10 screws, a clamp |
| Test 1 | Half A3 and the wider pins from [the second print](second_print.md), and two M3 nuts. A metal ruler, a bag and five full 1-litre bottles |
| Test 3 | A 2.5 drill, a piece of wood, safety glasses. A cable tie, at most 4.8 wide |
| Measuring | Two sheets of printer paper. One sheet is about 0.1 thick |

You need no inserts and no soldering iron. Start with the rail and the clips, because you have everything for them.

## Test 1: the joint

**It proves** that two box sections line up and stay together. These pieces have walls of 3 printed lines. The real box has 4, so it is a little stronger.

**On the bed:** the halves stand upright like the real walls. The pins lie flat.

| Dots on the pin | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Gap per side | 0.15 | 0.20 | 0.25 | 0.30 |
| Total gap | 0.30 | 0.40 | 0.50 | 0.60 |
| Width of the pin | 4.7 | 4.6 | 4.5 | 4.4 |

First the pins:

1. Start with the loosest pins, 4 dots. Push two of them into half A by hand, dots up. Push half B on until the seam closes.
2. Then try 3 dots, 2 dots and 1 dot. Stop when the pins no longer go in by hand or the seam stays open. Pull a stuck pin out with pliers. Write down the tightest pins that still fit: these are the best pins.

Then the screws, with [half A3 and two M3 nuts from the second print](second_print.md#4-test-the-joint). Your screws don't hold in half A, because its two round holes are 4.2, for inserts:

3. Push the two nuts into half A3. Put in the best pins and push half B on.
4. Close the joint with two M3 × 10 screws from half B. Tighten them by hand.
5. Clamp half A to a table so that half B sticks out. Hang 5 kg (five full 1-litre bottles in a bag) from the far end of half B for one minute. Keep the bag just above the floor and your feet away. This is about the load on one wall seam when you lift the full box at both ends, if it weighs 4 kg (our estimate).
6. Open and close both screws five times.
7. Press the top of the wall outwards with your thumb, as hard as you can.

| Look at | Pass | If not |
|---|---|---|
| Outside of the seam, with the ruler laid across it | Two sheets of paper don't fit under the ruler, so the step is less than 0.2 | Use tighter pins, with fewer dots |
| Seam | One sheet of paper doesn't go in. The small groove on the outside is planned | Clean the seam, or use looser pins, with more dots |
| After the 5 kg and the screws | No crack, seam still closed, both screws still get tight | Tell us what broke, with a photo. Please don't print the big sections then |
| Wall | It springs back, without a crack or a white line | Tell us, with a photo |

**Parameter:** `JOINT.pin_gap`, now 0.20 per side. The pins with 1 dot are not tight enough for you, so [the second print](second_print.md#4-test-the-joint) has wider ones: 4.8, 4.9 and 5.0. A wrong gap costs a new pin, never a new section.

## Test 2: the inserts

**Skip this test.** You use your own screws without inserts. It stays here only in case the plan changes.

**It proves** which hole holds an insert straight and tight.

**On the bed:** the block stands. It has holes from the front and from above, because the box has both kinds: seam screws go in from the side, lid screws from above. "42" means a hole of 4.2. These are full widths, not gaps per side.

1. Set the iron to about 230 °C. The makers say 10 to 20 °C above the printing temperature, which is 220 °C here. Clamp the block, because it gets hot.
2. Start with the holes marked 42, front and top. Put the narrow end of an insert into the hole and press lightly with the iron. Let the heat do the work.
3. Stop just before the insert is level. Press it level with the metal ruler and wait one minute.
4. Do the same with 40, then with 44 and 38 if you have enough inserts.
5. Put a 5 mm spacer on an M3 × 10 screw, turn it into each insert and tighten it firmly.

**Pass:** the insert is straight and level, no plastic is in its thread, and it doesn't turn or move when you tighten the screw. If several holes pass, take the smallest, because it has the most plastic around the insert.

**Parameter:** `JOINT.insert_hole`, now 4.2. Plastic that swells up means the hole is too small. An insert that turns means it is too large.

## Test 3: the rail and the clips

**It proves** that your screws hold in a hole that you drill into the printed rail, close to its edge, and that the clips hold your real cables. You will fix the boards this way.

**On the bed:** the tray piece lies flat. Its rail is solid inside, so you can drill it anywhere. The clips lie on their side, so the layers run along the part that bends.

**Drill first, before the clips are on:**

1. Clamp the tray piece onto a piece of wood. Wear safety glasses.
2. Drill 2.5 at the mark beside the "3", at least 12 deep. Go slowly and stop often, so the PLA doesn't melt. The mark is 3.5 from the edge. In the real trays, two holes of the AC detector are only 2.9 from the edge of their pad, because solder points are close. All others have 3.4 or more.
3. Turn one of your M3 × 10 screws in until its head touches. Take it out and put it in again, three times.

**Pass:** the screw turns in by hand and still gets tight the third time, and the edge of the rail has no crack or white line. If it is too hard to turn or the edge cracks, try the mark beside the "4" with a 2.8 drill. It is 5.2 from the edge. Tell us what worked.

**Then the clips.** Unplug the mains before you touch the bench cables.

1. Screw one clip onto each block with an M3 × 10 screw. The screw cuts its own thread. The holes are 2.5, 2.7 and 2.9, marked 25, 27 and 29.
2. Loosen and tighten each screw three times.
3. Put in your real cables. Jumper wires go into the ring a few at a time. The flat cable slides in from the side. Any round cable from about 3 to 20 lies on the base and gets a cable tie.
4. Turn the piece upside down and shake it. Then put the jumper wires and the flat cable in and out ten times.

| Look at | Pass | Parameter |
|---|---|---|
| Screw holes | The screw turns in by hand, still grips the third time, and the block doesn't split. If several pass, take the smallest | `JOINT.thread_hole`, now 2.9. Your test on 2 January 2027: 29 is the best |
| Clip for jumper wires | Wires go in without unplugging anything and stay in | `CLIP.round`, inside 12, opening 4 |
| Clip for the flat cable | Same | `CLIP.flat`, inside 28 × 3.5, opening 1.2 |
| Base for a cable tie | The tie goes through the tunnel, and the cable doesn't slide | `CLIP.tie`, tunnel 5.4 × 2 |

These clips are for the low-voltage cables. The mains cable gets a cable gland. That is [test 5](test_prints_2.md#test-5-the-rear-plate-and-its-cable-gland).

## Write your results here

| Test | Question | Your answer |
|---|---|---|
| 1 | Which are the tightest pins that still fit by hand? Is the outside level with them? | |
| 1 | Did anything crack, open or turn with 5 kg? | |
| 1 | Do the two nuts fit into half A3, and do they stay still when you turn the screws? | |
| 3 | Does your screw hold in the drilled hole? Did the rail crack? | |
| 3 | Best hole for the clip screws? | 29 (2 January 2027) |
| 3 | Which clips hold your cables, and which don't? | |

A photo helps when something breaks or doesn't fit.

## All gaps in one table

| Place | Size of the hole | Size of the part | Gap per side | Total gap |
|---|---|---|---|---|
| Pin, across its width | 5.0 | 4.7 to 4.4 | 0.15 to 0.30 | 0.30 to 0.60 |
| Pin, height | 4.2 | 3.6 | 0.30 | 0.60 |
| Pin, length | 15 (both pockets) | 14 | 0.50 | 1.00 |
| M3 screw through a seam or a clip | 3.4 | 3.0 | 0.20 | 0.40 |
| Screw head in a wall post | 6.5 | 5.5 | 0.50 | 1.00 |
| Flat cable in its clip | 28 | 25.4 | 1.3 | 2.6 |
| Insert, melted in | 3.8 to 4.4 | 4.6 | −0.40 to −0.10 | −0.80 to −0.20 |
| Clip screw, cuts its thread | 2.5 to 2.9 | 3.0 | −0.25 to −0.05 | −0.50 to −0.10 |
| Your screw in a hole that you drill | 2.5 | 3.0 | −0.25 | −0.50 |

A minus means that the hole is smaller than the part on purpose. All sizes are in [params.py](../../params.py).

## What is checked, and what is not

- **Checked on the computer:** Bambu Studio's command line slices the finished file, every piece stays on the bed, and nothing needs supports. The pins have the right widths in the G-code. The closed joint and the tray with its clips have no overlaps.
- **Pending:** everything that needs plastic. The fits, the strength and the clips are only proven after your tests.
- **These prints can't show** whether a 250 long wall warps, what the heat of the transformer does to PLA, or how strong the whole box is.

## Sources

- Insert size and hole: [ruthex M3 insert at 3DJake](https://www.3djake.com/ruthex/threaded-insert-m3-100-pieces?sai=15206) and the [heat-set insert guide from QIDI](https://qidi3d.com/blogs/guides/heat-set-inserts-3d-prints), which quotes CNC Kitchen.
- Temperature of the iron: the QIDI guide and [Prusa's M3 inserts](https://www.prusa3d.com/en/product/heat-set-inserts-m3-standard-100-pcs/).
