# Phase 2: shell and layout concepts

> **After your paper check (29 December 2026):** the numbers and the two comparison pictures below still show the sizes from before it. We sliced and scored everything again with the real sizes, and the choice stays the same. Shells: concept 2 gets 82 %, concept 4 gets 80 % and concept 1 gets 76 %. Layouts: A gets 83 %, C 73 %, B 63 % and D 58 %. The recommended box now weighs 1.68 kg and prints in 35 h. Only the recommended picture shows the new sizes. The current state is in [STATUS.md](../../STATUS.md).

**These are concepts. Nothing here is final or ready to print.** Sizes are in millimetres. "220 V area" means the Outputs half of the Aurelia with its transformer, the 220 V side of the detector, and the wires between them.

## Our recommendation

![The recommended box, closed and with the lid left out](../04_visuals/concept_recommended.png)

- **Shell: four uneven sections.** The rear ones are 218 deep, the front ones 82. The lid seams sit right above the wall seams.
- **Layout: boards side by side**, at the positions from Phase 1.
- **Size:** 500 × 300 × 100, as before.

Why this pair:

1. **No seam touches the 220 V area.** This is true for the floor, the walls and the lid. With four equal sections, 316 of floor and wall seams run through it.
2. **It has the shortest cables:** 2.6 m in total. The other layouts need 3.2 to 4.6 m.
3. **It costs nothing extra.** Weight, hours and number of prints are almost the same as with four equal sections.
4. **The display opening is in the smallest section** (172 g, 3.7 h). If your paper check changes the window, only this section and the display plate change.

The price is two long prints. Each rear section takes 6.8 h and about 350 g, so a failed print costs more.

## Shell concepts

![Six shell concepts, pulled apart](../04_visuals/concept_shells.png)

| | 1 Four equal | **2 Four uneven** | 3 Six sections | 4 Three slices | 5 Flat panels | 6 Frame |
|---|---|---|---|---|---|---|
| Outside | 500 × 300 | 500 × 300 | 500 × 300 | 564 × 250 | 500 × 300 | 500 × 300 |
| Prints | 12 | 12 | 14 | 9 | 20 | 25 (45 parts) |
| Weight, kg | 1.64 | 1.65 | 1.69 | 1.55 | 1.52 | 1.81 |
| Print time, h | 33.8 | 34.1 | 35.6 | 31.2 | 34.5 | 43.5 |
| Longest print, h | 5.5 | 6.8 | 4.3 | 8.3 | 2.7 | 5.0 |
| Screws in the base | 22 | 21 | 32 | 18 | 58 | 106 |
| Seams in the 220 V area | 316 | **0** | 606 | **0** | 828 | 1340 |

Bambu Studio sliced every part with our settings, and every part fits the bed with its brim. The weights are for the empty box without test prints.

| Score, 1 to 5 | Weight | 1 | **2** | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| Safety | 25 | 3.4 | 5.0 | 2.0 | 5.0 | 1.0 | 1.0 |
| Strength | 20 | 4.0 | 4.0 | 3.0 | 3.5 | 2.0 | 2.5 |
| Reliability | 15 | 4.7 | 4.7 | 4.2 | 4.9 | 3.0 | 1.0 |
| Printability | 12 | 3.7 | 3.4 | 3.8 | 3.3 | 3.6 | 2.5 |
| Servicing | 10 | 3.1 | 2.5 | 3.8 | 1.6 | 4.7 | 4.0 |
| Looks | 8 | 4.5 | 4.5 | 4.3 | 4.7 | 2.7 | 1.0 |
| Cost | 5 | 3.8 | 3.8 | 3.5 | 4.4 | 3.7 | 1.9 |
| Material | 5 | 3.4 | 3.4 | 3.1 | 4.0 | 4.2 | 2.3 |
| **Total** | 100 | 77 % | **83 %** | out | 81 % | 52 % | 38 % |

**Where the scores come from.** Strength is our own judgement after a bending estimate. The others are calculated: safety from the seams in the 220 V area, reliability from the number of screws, printability from the longest print and the number of prints, servicing from the weight of the heaviest part you may have to reprint, looks from the length of the visible seams, cost from the print hours and material from the weight. The weights and limits are our choice. You can change them in [concept_scores.py](../../src/concept_scores.py).

**How sure is it?** Concept 2 stays first when any one weight is halved or doubled. But concept 4 is close: if one of the main scores of concept 2 were a full point lower, concept 4 would win on the shell alone. It only works with layout C, though. Shell and layout together, concept 2 gets 82 %, concept 1 gets 80 % and concept 4 gets 77 %.

**Why the others lose:**

- **1 Four equal sections** (the starting design): a seam crosses the 220 V area, and the left wall post is only 5 from live parts. In concept 2 it is 13.
- **3 Six sections:** out, because a seam runs through the display. A six-way split without a seam in the display or the 220 V area is just concept 2 with extra seams.
- **4 Three slices:** fewest prints and seams. But the box gets 64 longer, the longest print takes 8.3 h, and the cable from BTN20 to the display grows from about 200 to 440.
- **5 Flat panels:** the easiest prints. But the walls hang on screws, and seams run through the 220 V area.
- **6 Frame with panels:** the most parts, screws and seams. Metal bars would be stronger than printed ones, but metal that people can touch normally needs a protective earth. Our documents show no earth connection.

**Dropped before scoring:** a base in one or two prints. It is either too large for the bed or too small for all the boards.

**Bending estimate.** We pushed with 20 N (about 2 kg) in the computer. The top of a wall bends 1.5 when wall and floor are one print, and 2.0 when the wall is screwed on, with the highest stress at the screws. The lid of concept 2 bends 0.6. The study treats the parts as solid plastic, so use it only to compare.

## Layouts

![Four layouts seen from above with their cable routes](../04_visuals/concept_layouts.png)

| | **A Side by side** | B Detector behind | C Long and narrow | D Aurelia turned |
|---|---|---|---|---|
| Outside | 500 × 300 | 500 × 300 | 564 × 250 | 500 × 300 |
| All cables, m | **2.6** | 4.6 | 3.3 | 3.2 |
| BTN20 to the display | 200 | 470 | 440 | 60 |
| 220 V to the next board | 26 | 49 | 23 | 14 |
| 220 V to the display | 57 | 138 | 45 | 14 |
| Seams in the 220 V area | 0 | 315 | 0 | 300 |
| Transformer to a side or rear wall | 20 | 20 | 16 | 125 |
| Trays | 2 | 3 | 3 | 2 |
| Boards that cross a base seam | 1 | 3 | 1 | 2 |
| Largest free area | 138 × 108 | 114 × 202 | 118 × 124 | 166 × 108 |

Layout A is the starting layout with the five corrections from Phase 1. All four layouts keep at least 20 free beside the screw terminals, 16 above the tallest part, and 11 between 220 V parts and the walls or the low-voltage boards. Each part lifts out alone. The cable lengths are seen from above and without slack.

| Score, 1 to 5 | Weight | **A** | B | C | D |
|---|---|---|---|---|---|
| Distance from mains | 25 | 4.1 | 3.0 | 3.9 | 1.4 |
| Cable length | 15 | 4.8 | 1.6 | 3.8 | 3.8 |
| Connector access | 12 | 3.6 | 2.8 | 3.6 | 3.6 |
| Cooling | 12 | 4.7 | 4.7 | 4.8 | 1.2 |
| Servicing | 10 | 3.9 | 2.7 | 2.1 | 3.9 |
| Mounting strength | 8 | 4.0 | 2.0 | 4.0 | 3.0 |
| Assembly | 8 | 4.0 | 1.5 | 2.5 | 4.0 |
| Lid clearance | 5 | 4.0 | 4.0 | 4.0 | 4.0 |
| Free space | 5 | 3.0 | 4.6 | 2.9 | 3.6 |
| **Total** | 100 | **82 %** | 57 % | 73 % | 56 % |

Layout A stays first when any weight is halved or doubled, and also when any one of its scores drops by a full point.

- **B** keeps 220 V far from the display. But its cables are the longest, and 220 V wires run between two trays.
- **C** is good, but it needs the longer box and three trays.
- **D** puts 220 V right behind the display, and the transformer far from any wall that can have vents.
- In **B and D** the 220 V area starts too close to the front wall. No four-way split of a 500 × 300 box can keep seams out of it.

**Your display cables.** You told us that both flat cables from the Aurelia go to the display card, and that the relay board's button cable is plugged in there too. The model follows that. From the number of pins, we assume that BTN20 goes to the 20-pin end and the small header to the 6-pin end. With some slack, the BTN20 cable should be about 300 long.

## Other choices for this shell

**Joints: M3 screws in heat-set inserts carry the load, and separate printed pins line up the sections.** Since 31 December 2026 the plan is your own M3 × 10 screws without inserts. [The second print](../03_test_pieces/second_print.md) has to show that they hold.

| Joint | Holds the pull? | Lines up? | In this box |
|---|---|---|---|
| M3 screws in heat-set inserts | Yes | Roughly | First choice until 31 December 2026. They can be opened many times, but you need inserts and a soldering iron. |
| M3 screws straight in the plastic | Yes | Roughly | **Yes, if the second print passes.** No extra parts. The thread wears when you open it often, so not for the lid. |
| Separate pins | No | Yes | **Yes.** If the gap is wrong, you reprint a small pin, not a 350 g section. |
| Puzzle keys, straight dovetails | Partly | Yes | No. They stick out, but a 250 long section already fills the bed. The last section would have to slide straight down between two others. |
| Sliding dovetails | Yes | Yes | No. They need exact gaps and can split the wall. |
| Tongue and groove | No | Yes | Only on the seam from left to right, as an option to close the light gap. |
| Tabs with screws | Yes | Partly | No. The ribs already do this job, and tabs would show. |
| Snap fits | A little | Partly | No. PLA hooks lose their force over time and break when they are opened often. |

**Lid: split, with screws.** Each half is two prints that stay joined and move as one piece.

| Lid | Good | Bad |
|---|---|---|
| **Split, screwed** | The 220 V side stays closed while you debug on the right side | Needs the beam in the middle |
| One piece, screwed | No beam seam | Opens the 220 V side every time |
| Hinged | Quick | The hinge pulls on a thin PLA wall and needs space behind the box, where the mains cable leaves |
| Sliding | No loose part | Needs 250 free beside the box, and long grooves that can jam at the seams |

The right half gets screws that stay in the lid. The left half needs a tool and carries the label "Unplug the mains before opening".

**Display position: front wall.**

| Position | View when you sit | Box | Cable |
|---|---|---|---|
| **Front wall** | About 35° from above | Stays 100 high, no seam near the window | About 200, never moves |
| Lid | About 55° | About 9 higher: the card (42) and the Aurelia's plugs (61) don't fit into 94 | Must be longer, and unplugged to open the lid |
| Sloped panel | Best | One more large part and two more seams | About the same |

The angles assume that your eyes are 400 above and 600 in front of the display. If the text is hard to read, front feet that are 26 higher tilt the box by 5°.

**Material for the mains cover, rear plate and left tray.** A V-0 filament such as Bambu PC FR is the best choice. You can't buy one, so since 29 December 2026 the plan is ABS from the lab. Since 2 January 2027 the large, flat left tray is PETG instead. Normal ABS has no V-0 rating, so read [what that means for 220 V](../../STATUS.md#decisions).

| Material | Good | Bad |
|---|---|---|
| **V-0 filament, such as Bambu PC FR** | One material and one printer for all three parts, with rails, vents and the cable hole | Needs drying and a hot bed. A large flat tray can warp. A print can have small gaps between its layers. |
| ABS from the lab | The lab has it. Bambu's own ABS gets soft only at 94 °C | Normal ABS is not V-0, so it can keep burning. A large flat tray can warp. |
| Bought V-0 sheet, such as Formex GK | No layers, easy to cut and fold | Good for the cover only. It can't carry the rails. |
| Bought rated housing | The strongest proof of safety | One half of the Aurelia is 220 V and the other half is signals. So the housing must hold both 220 V boards, at least 214 × 230 inside. That is almost the whole left half of the box. |

If a large print warps, use the sheet for the cover. A printed cover is no proof of electrical safety. The person who checks the box decides.

## How it goes together

This was the plan of Phase 2. The real box is joined in another order: [print plan](print_plan.md#put-version-1-together).

1. Screw the two front sections together, then the two rear sections.
2. Push the rear pair against the front pair and screw them together. The screw heads are on the rear side, where a screwdriver has room. No section has to drop in between two others.
3. Put in the beam.
4. For Version 2, lift in the trays with the boards on them, plug in the cables and close the mains cover.
5. Close the left lid half, then the right one.

## A lighter print

With 4 wall lines, the base weighs 1.09 kg and prints in 21.4 h. With 3 wall lines it weighs 0.96 kg, and a hand estimate says the walls keep about 95 % of their stiffness. We suggest 3 lines if the test pieces of Phase 3 are strong enough.

## What is still provisional

| Part | Waits for |
|---|---|
| Display plate and window opening | Paper check, page 6 |
| Board positions, rails, corner stops and trays | Paper check, pages 1 to 5 |
| Mains cover | Paper check, pages 1 and 2, and a photo of the underside of the boards |
| Rear plate | Thickness of the mains cable, page 1 |
| USB opening | USB test print in Phase 3 |
| Gaps in the joints | Joint test prints in Phase 3 |

The four-way split, the lid and the beam don't depend on these results.

## Checks

| Check | Result |
|---|---|
| Overlaps between the solid parts of each shell | None in all six |
| Recommended shell with trays, boards and USB plug, without the mains cover | No overlap |
| Layouts: overlaps, walls, 220 V distance, screw terminals, USB, lid height | All four pass |
| Printer bed, read from the sliced files | Every part passes. The closest is 0.14 from the bed edge. |
| Heat, real strength, viewing angle, cable lengths on the bench | *Pending* |

More numbers: [every part with grams and hours](concept_parts.csv), [shells](concept_numbers.json), [layouts](layout_numbers.json), [bending](bending_numbers.json), [scores](concept_scores.json).

## Sources

- [ITW Formex GK](https://www.itwformex.com/products/formex-gk): flame-retardant polypropylene sheet, UL 94 V-0, can be scored and folded. The page doesn't say for which thickness the rating counts.

We saw these only in search results, so open them before you rely on them:

- [Bambu PC FR](https://eu.store.bambulab.com/it-it/products/pc-fr): UL 94 V-0, nozzle 260–280 °C, bed 90–110 °C, must be dried. Check for which thickness the rating counts.
- [Swedish Electrical Safety Authority, protection classes](https://elsakerhetsverket.se/en/professionals/manufacturers-importers-and-distributors/the-different-product-requirements/other-markings/protection-classes-for-electrical-equipment): touchable metal parts of a Class I device are connected to protective earth.
