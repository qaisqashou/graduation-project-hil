# Prompt: 3D-printed box for the HIL bench

## How to use this file

1. Open a new Claude Code or Codex chat in this project folder and paste:

   ```text
   Read docs/enclosure/ENCLOSURE_PROMPT.md and follow it. Do Phase 1 only, then stop and report.
   ```

2. Phase 1 gives you `paper_check.pdf`, a set of drawings in real size. Print it on normal paper at 100%, lay the real boards on it and say what doesn't match. Nothing is printed in plastic before that.
3. When you are happy with a phase, paste the same text with the next phase number. [Section 9](#9-phases) lists the phases.

Your answers are already in [section 3](#3-our-answers). Five points there still use a default. Change them if you like.

For an AI tool that can't open this folder, attach this file, [starting_layout.png](starting_layout.png), [display_card.jpg](display_card.jpg) and [21_main_board_photo.png](../aurelia-hil/21_main_board_photo.png).

The prompt starts here.

---

## 1. Your task

You are a mechanical engineer and parametric CAD designer who knows electronics enclosures, FDM printing and Bambu Studio. Design a box for our university Hardware-in-the-Loop (HIL) test bench, which tests a real espresso-machine control board. We will print the box, assemble it, carry it to demonstrations and run it with a laptop. It should look like a finished instrument.

Deliver **two printable versions of the same box** from one parametric model:

| | Version 1: empty box | Version 2: fitted box |
|---|---|---|
| Inside | Clear floor with only structure, lid supports and flush mounting points | A printed mount that locates and holds every part in section 2 |
| Display | 142 × 71 mm window and frame, no display | The same window and frame, with a removable mount for the Aurelia display card |
| Right wall | Opening closed by a blank plate | Connection plate with the Arduino USB opening and the 5 V jack |
| Rear wall | Opening closed by a blank plate | Plate with the exit for the normal mains cable |
| Cables | None | Clips, tie points and short open channels along planned routes |

The shell, lid, joints, display window, fasteners and finish are the same in both versions, down to the same print files. Turning Version 1 into Version 2 only adds trays, mounts, clips and a mains cover, and swaps the small wall plates. Loose parts placed inside Version 1 do not count as Version 2.

Rules for the whole job:

- **Use our lab sizes.** We measured the sizes in section 2 ourselves on the real parts. Don't replace them with a data sheet value or a photo estimate.
- **Never invent** a board outline, connector size, rating, test result, file or approval. Label every number in the parameter file *lab*, *datasheet*, *photo estimate* or *assumed*.
- **Say what you checked and what is still open.** A check you could not run is *pending*, never passed.
- **Stop at the end of each phase** and wait for our answer. Write to us in short, simple English and add a picture where it helps.
- **Write only inside a new `enclosure/` folder** at the project root. Other people and agents use this repository, so leave their files alone. Don't commit or push unless we ask.
- Use millimetres everywhere and keep all sizes in one parameter file.

## 2. What goes in the box

The parts are the ones in [21_main_board_photo.png](../aurelia-hil/21_main_board_photo.png), plus the display. Leave out the emulator (Arduino Uno and PC817 module) and Group 2.

| # | Part | Our lab size | Good to know |
|---|---|---|---|
| 1 | Aurelia Plus control board 04900714, the real board under test. Our list calls it "Power Machine". | 132 × 170 | It is a control board, not a power supply. From photos: four holes about 4.2 wide and 151 × 112 apart, and a transformer about 40 high, the tallest part in the box. |
| 2 | 8-channel AC detector ("AC") | 57 × 140 | 220 V screws on one long edge, signal pins on the other. |
| 3 | 16-channel relay board ("Relay") | 80 × 180 | Shops list this type as 90 wide, so keep 10 more free along one long side. |
| 4 | Arduino Mega 2560 | 54 × 102 | The USB-B socket sticks out about 6.4 past the short edge. Its centre is about 15.4 from the edge with pins 0–13. |
| 5 | White breadboard with the LCA710 flow chip and small resistors | 56 × 170 | This is the size of a full 830-hole board. |
| 6 | Aurelia display card 04900712 | 142 × 71 visible | The glass is 142 wide. Glass and buttons together are 71 high. The green card itself is wider. See [our photo](display_card.jpg) and section 6.2. |
| 7 | Mains cable of the Aurelia | – | The normal black cable stays. It looks about 7 thick in our bench video. |
| 8 | 5 V 2 A supply for the relay board and detector | – | The adapter stays outside. 5 V comes in through a jack. |

The laptop stays outside and connects with a USB A–B cable.

The bench video is `presntations/IMG_8979.MP4`. It is only on this PC.

Arduino hole centres from the datasheet drawing, so you know where its rails must be: (13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56), (90.17, 50.8) and (96.52, 2.54). They are measured from the corner beside the DC jack, along the long edge first.

### Connections that decide the positions

Take the wiring from the [wiring map](../aurelia-hil/20_current_wiring_map.md) and the [connection tables](../aurelia-hil/CIRCUIT_CONNECTIONS.md), with the two changes listed in [21_photo_wiring.md](../aurelia-hil/21_photo_wiring.md). Don't add or change a connection.

- **Mains, 220–234 V AC.** Aurelia Outputs 1, 5, 6, 7 and 10 and the middle Power Input screw (Neutral) go to the detector's L and N screws. The Outputs half of the Aurelia, its fuses and its transformer are live too. In our bench video the mains cable is joined near the Power Input with two white sleeves. Our documents don't record which wire goes to which screw, so ask us.
- **Signals.** The relay board connects to Aurelia Inputs 13, 14, 15 and 18 and, through a 20-wire flat cable, to the BTN20 header. The Arduino connects to the relay header (D2, D3, D4, D30–D34, D40), the detector header (D22, D24–D27) and the LCA710 (D5). The LCA710 connects to Aurelia Inputs 25 and 26.
- **5 V supply.** It feeds the relay board's VCC and GND screws and the detector's right VCC and GND. It never connects to the Arduino's 5 V pin. The laptop powers the Arduino through USB.
- **Relay contacts** switch low-voltage signals only, never mains.
- **Display.** Two flat-cable headers sit in the Aurelia's corner between the transformer and Inputs 13: BTN20 and a smaller one. The display card has two rows of 10 pins at its right end and a row of 6 at its left end. Which cable goes where is not recorded, so ask us before you fix that route.

## 3. Our answers

Given on 29 December 2026:

| Question | Our answer |
|---|---|
| Are the sizes right? | Yes. We measured them ourselves in the lab. |
| Which screen goes in the box? | The Aurelia display card in [our photo](display_card.jpg). |
| What does 142 × 71 mean? | 142 is the width of the glass only. 71 is the height of the glass and the buttons together. The 149 written on the photo is wrong. |
| Which printer? | Bambu Lab X1 Carbon. |
| Is a box 100 mm high enough? | Yes. No part is taller than that. |
| Who makes the screw holes for the boards? | We do, by hand. Leave them out of the model. |
| Can a panel inlet with a switch and a fuse replace the mains cable? | Not for now. The normal cable goes out of the box. |

Still open. Where our answer is empty, use the default, label it *assumed* and carry on:

| # | Question | Default | Our answer |
|---|---|---|---|
| 1 | Is "Power Machine" the Aurelia control board? | Yes. No other part has that size. | |
| 2 | Who will check the mains wiring before it is switched on? | Nobody yet, so mains stays off | |
| 3 | Which nozzle, build plate and filament? Do we have a soldering iron for M3 heat-set inserts? | 0.4 mm, textured PEI plate, Bambu PLA Basic. Yes to the iron. If not, use trapped M3 nuts. | |
| 4 | Which colours, and what does a kilogram of filament cost? | Dark grey box, light grey display frame, red mains cover. Show the cost as a formula. | |
| 5 | Where will the box run, and for how long at a time? | Indoors at about 25 °C, up to 2 hours | |

**Don't ask us for caliper measurements.** Where a size is missing, choose a mount that doesn't depend on it, or settle it with the paper check or a small test print.

## 4. Printer and test-print facts

These were read or tested on this PC on 29 December 2026 with Bambu Studio 02.06.01.55 and its X1 Carbon profile.

- The bed is 256 × 256, but the front-left 18 × 28 corner is blocked, and the height limit is **250, not 256**.
- On a 250 mm long part, **keep the brim at 3 mm or less**. At the default 5 mm width, the sliced file printed past both bed edges (X −1.4 to 257.4) and the command-line slicer gave no warning.
- PLA Basic softens at 54–57 °C. Its data sheet calls it "flammable and self-extinguishing in the air" and gives no UL 94 fire rating. It is weaker between layers: 35 MPa against 39 MPa, with about half the impact strength.

| Rough test part | PLA | Print time |
|---|---|---|
| Corner section: a floor quarter with two walls, 250 × 150 × 97, 3 mm thick, default settings | 197 g | 4 h 04 min |
| The same with 4 wall loops, 20% gyroid infill and a 3 mm brim | 249 g | 4 h 42 min |
| Lid quarter, 250 × 150 with 5 mm ribs | 99 g | 1 h 56 min |
| Board tray, 232 × 246 with ribs and standoffs | 151 g | 2 h 54 min |
| Mains cover, 196 × 190 × 62 | 196 g | 3 h 44 min |
| Eight solid rails for boards 1 to 4, 12 × 10, together 1.18 m long | 175 g | 2 h 30 min |

Expect about 1.2–1.4 kg and 24–27 hours for the empty box. The two trays, their rails and the mains cover add about 0.7 kg and 12 hours. Test pieces, clips and failed prints come on top.

## 5. Starting design

A script checked these positions from above, and rough versions of the large parts were sliced. Treat this as the design to beat: compare it with real alternatives and replace it if one scores better.

1. **Size: 500 × 300 × 100 outside works.** The parts cover about half the floor, which leaves room for wiring. The display window sets the height. The tallest part ends about 63 mm up, and the underside of the lid is at 97 mm.
2. **Four corner sections.** Each is a quarter of the floor with its two walls, printed in one piece with the floor down and no supports.
3. **Joints that slide straight down.** Dovetail or puzzle keys run vertically along each seam, so the fourth section can drop in between its neighbours. Screws through the seam ribs carry the load. The keys only align the sections.
4. **A lid in two halves** that meet on the centre line. The right half opens for debugging. The left half covers the mains side and needs a tool. A removable beam under the centre line supports both halves and ties the front wall to the rear wall. It is about 292 mm long, so it fits the bed in one piece only when printed diagonally.
5. **Three small wall plates:** display at the front, USB and 5 V on the right, mains cable at the rear. A changed connector or display, or a later mains inlet with a switch, then never means a new wall.
6. **Two removable trays**, one print each. The left tray holds the Aurelia and the detector. The right tray holds the relay board, Arduino and breadboard. The trays bridge the seam between the front and rear sections and lift out with the boards still mounted. They stand about 5 mm above the floor, so nuts fit under them, and they need notches around the corner and wall posts.
7. **An inner mains cover and a partition**, so live parts stay covered while the lid is open.

![Starting layout seen from above, with the mains area at the rear left](starting_layout.png)

Positions are inside the box, assuming 4 mm walls. Zero is the front-left corner of the usable floor, X runs right, Y runs to the rear and Z runs up. "Turned" is relative to the main-board photo.

| # | Part | X | Y | Turned | Faces |
|---|---|---|---|---|---|
| 1 | Aurelia board | 10–142 | 62–232 | 180° | Outputs and Power Input to the rear, Inputs to the front, transformer to the left |
| 2 | AC detector | 172–229 | 148–288 | 90° anticlockwise | 220 V screws to the left, signal pins to the right |
| 3 | Relay board | 262–442 | 84–164 | 90° anticlockwise | Signal header and 5 V screws to the right, relays 1–8 to the front |
| 4 | Arduino Mega | 383.5–485.5 | 195–249 | 180° | USB to the right wall, socket centre near Y 210. Pins 22–53 to the left |
| 5 | Breadboard | 262–432 | 8–64 | | |
| 6 | Display card | 16–216 | 0–42 | | Behind the front wall, with its window at X 46–188. The strip stays free up to X 235 |
| 7 | Mains cable exit | 18–68 | 257–292 | | Rear wall, beside the Aurelia's Power Input |
| 8 | 5 V jack | 462–492 | 162–182 | | Right wall, same plate as the USB opening |

What the script found, seen from above: no parts overlap, the smallest gap is 13 mm, and parts 3, 4, 5, 6 and 8 are at least 49 mm from the mains area. Everything still fits if the relay board is 90 wide. No board crosses the centre seam. The Aurelia and the relay board cross the other seam, on their trays. Heights are photo estimates, and plug space is not checked yet.

## 6. Requirements

### 6.1 Shell, joints and lid

- Check every part in its real print position with its brim and joints included. Count base, lid, walls, plates, joint pieces and inserts separately, and aim for the fewest practical pieces.
- Compare puzzle keys, straight and sliding dovetails, tongue and groove, tabs, pins, snap fits, screws, heat-set inserts and mixtures of them. Judge strength, bending, twisting, alignment, PLA wear, sensitivity to tolerance, looks, assembly and servicing. Glue or friction alone may not hold the box together.
- Show the assembly order and prove that the last piece can go in.
- Support every seam edge. In a test calculation, a lid quarter held only at its two outer edges bent 2.7 mm under a 20 N push.
- Compare screwed, hinged, sliding and split lids. The part we open often needs captive screws and metal threads.
- Give a reason for each wall, floor and lid thickness, rib, corner brace, boss, fillet, joint depth and screw. Allow for carrying the box, for weakness between layers and for PLA slowly bending under constant load.
- Finish: one corner radius, lined-up seams, recessed screws, tidy vents, at least six feet, and small labels for USB, 5 V and mains. Put visible faces on the textured plate where possible. Optional: a clear window in the right lid half so visitors can see the relay lights.

### 6.2 Display

- The card has a blue two-line screen with four red push-buttons below it. The window shows the glass and the buttons: 142 wide for the glass, 71 high for the glass and the buttons together.
- The green card is wider than the glass. Its two ends, with the pins and the fixing screws, stay hidden behind the front plate.
- In the drawings, show the visible area, the cut-out and the rear pocket as three separate sizes.
- The buttons must work from outside with the lid closed. Their tops are lower than the glass, so give each one a small printed push pin or an opening wide enough for a finger.
- Hold the card at its two ends, never by pressing on the glass. Keep the window and the mount away from the seams.
- Compare the front wall, the lid and a sloped panel for viewing angle on a table, box height, cable length and seams. If the screen moves with the lid, the cable must allow safe opening and easy unplugging.

![Our display photo, and the same card seen straight from the front with a scale](display_card.jpg)

These positions come from both pictures, scaled to our 142 × 71. Zero is the top-left corner of the window, X runs right and Y runs down:

| Feature | X | Y |
|---|---|---|
| Glass with its black frame | 0 to 142 | 8 to 47 |
| Button centres | 18, 52, 86, 122 | 64 |
| Whole green card, about 200 wide | −30 to 170 | 0 to 71 |
| Corner hole centres | −26 and 166 | 6 and 66 |
| Pins at the right end | 156 to 164 | 19 to 54 |
| Pins at the left end | −26 | 34 to 54 |

The glass stands higher above the card than the button tops do.

**Check it on paper first.** Our sizes and our pictures don't agree. The screen in the pictures has the shape of a standard 80 × 36 module with a black frame 71.2 wide, which would make the whole card about 100 × 46. Keep our 142 × 71, but model the front plate and its wall opening only after we have laid the real card on the paper check. If the card turns out bigger or smaller, ask us which window we want.

### 6.3 USB from the Arduino to the laptop

This is a must: we plug and unplug the USB cable **with the lid closed**, for programming, serial data and demonstrations.

- Go straight through the right wall if possible. Place the opening from the socket position in the Arduino datasheet and the height of its mount. The plug's plastic body must fit through so the plug goes fully in, with room for fingers. We haven't measured our plug, so choose an opening that suits common USB-B plugs and prove it with the test print and our own cable.
- Support the board behind the socket so that plugging in doesn't bend it. The cable must never pull on the socket.
- If direct access can't work, compare a short panel-mount USB data extension with a cable that leaves through a split, smooth-edged insert with strain relief and a connector outside.
- Keep the cable away from mains, hot parts, vents, screws, seams and the moving lid.
- Deliver a dimensioned wall detail, a section with the plug in place, and a small test print of that wall with the Arduino mount.
- Write a short test for us: the plug goes fully in and out with the lid closed, the laptop finds the board, a sketch uploads, and serial data arrives.

### 6.4 Mounts

We drill the screw holes for the boards ourselves, so model no holes for them. Boards 1 to 4 get the same kind of mount:

- **Solid rails.** The board stands on printed rails, solid inside, at least 12 wide and 10 high, under the edges where its screw holes are. We can then drill anywhere along a rail.
- **One corner stop.** A low L-shaped stop at one corner sets the position. The other sides stay open, so a board that is a few millimetres bigger or smaller still fits.
- **A drilling note.** Give the screw, the drill size and the greatest depth for each rail. We drill the tray on a table, never the box itself.

Extra needs:

- **Arduino:** the stop sits at its USB corner, because it sets the USB position. Every pin header stays reachable.
- **Breadboard:** no screws. Use a cradle with low clips that leaves its top and jumper wires free.
- **Relay board:** every screw terminal reachable from above with a screwdriver.
- **Aurelia and AC detector:** nylon screws with nylon nuts under the tray, no metal ones. The rails stay clear of the 220 V solder points. On the detector, nothing bridges the gap between its 220 V side and its signal side.
- **Aurelia:** extra support near the heavy transformer, air around it, and fuses within reach.
- **Every part:** it comes out without removing another part's mount. A board may cross a seam only on a tray.

For each part, list its reference point, X/Y/Z position, rotation, space with plugs fitted, fixing, screws, clearances, connector direction and the reason for its place. Add a numbered placement drawing from above and side sections.

### 6.5 Cables

- Use a small set of reusable clips, tie slots, rounded guides and short open channels, on the trays or as separate prints.
- Plan separate routes for mains, 5 V, signals, flat cables, the display and USB. We haven't measured the cables, so use clips that take a range of sizes and allow generous bends.
- Leave slack for unplugging, the lid and repairs. Run no cable under a board, over a lid edge, across a vent, through a joint or against a sharp edge.
- Deliver a route drawing with a legend, clip positions and entry points, and a table with start, end, clip type, estimated length and slack.

### 6.6 Mains and heat

1. The normal mains cable stays and leaves through the rear plate. Hold it in a cable gland, for example an M20 nylon gland for cables of 6–12 mm. A pull on the cable must never reach the Aurelia, and the wall must not be able to cut the cable. The gland goes on from the cut end, so the wall plug can stay on. Inside, the wires run to the Power Input or to a closed terminal block, with no loose joints.
2. The box then has no mains switch or fuse of its own. The wall plug stays within reach, because pulling it is how we switch off. The person who checks the wiring decides which fuse and residual-current protection (RCD) the cable needs, and where its earth wire goes if it has one. Our documents show no earth connection on the Aurelia.
3. Mains stays in the rear-left area under an inner cover that needs a tool to remove.
4. Keep at least **8 mm**, through air and along surfaces, between mains metal and anything low-voltage or touchable. This is our own cautious figure, not a value from a standard. The person who checks the box sets the final value.
5. No metal that can be touched from outside may reach into the mains area. Use closed screw bosses or nylon screws there.
6. Vent slots are at most 3 mm wide, which is also our own figure, and none sits directly above live parts.
7. Compare three materials for the mains cover, the rear plate and the left tray: a UL 94 V-0 filament such as Bambu PC FR, a bought V-0 insulating sheet, and a bought rated housing. Recommend one. Don't use plain PLA there.
8. The labels suggest no more than about 22 W of heat inside (5 V × 2 A, plus a 12 VA transformer), plus the detector's input resistors. Nothing is measured yet. Design the airflow for this, keep printed PLA below 45 °C, and write us a temperature test.
9. Neutral never touches Arduino GND or the supply's 0 V. Aurelia Inputs 25 stays separate from Arduino GND. No screw, insert or tray may join them.
10. Label the left lid half: unplug the mains before opening. In the guide, give the order: USB, then 5 V, then mains last. To switch off, unplug mains first.
11. A printed wall or cover is not proof of electrical safety. A qualified person checks the finished box before mains is connected. Give them a one-page checklist.

Read the official Bambu Lab pages, data sheets and safety guidance behind each important decision, and link them. Make no claim of compliance.

## 7. Tools on this PC

The skills are already in `.agents/skills/`, and the whole chain was tested here on 29 December 2026: model, collision and printability checks, bending test, STL, 3MF, STEP, PDF drawing, GPU render and Bambu Studio slice. If the skills are missing on another computer, run `npx skills@1.12.2 install` in the project folder.

| Job | Skill | Notes |
|---|---|---|
| Model, export, collision and printability checks | `cad` | build123d Python. The printability check ignores the blocked bed corner, so check that yourself. |
| Dimensioned PDF drawings | `engineering-drawing` | It has no section views. Cut the model first, then draw it. |
| Realistic pictures | `render` | Blender, run by the skill. An NVIDIA GPU is available. |
| Bending and strength | `fea` | Estimates only, because prints are not equally strong in all directions. |
| Slicing with real time and weight | `bambu-studio-ai` | Use only `scripts/slice.py` and its Python functions. Don't use its model search, AI model generator or printer monitor. |

These are Git Bash commands. Set the first line in every new shell.

```bash
export DO_NOT_TRACK=1 CAD_UPDATE_CHECK=0      # no usage statistics, no surprise updates
uv tool install cad==0.11.30                  # only if `cad --version` finds nothing
cad server start                              # stop it when a phase ends: cad server stop
cad run enclosure/src/shell.py                # prints the model id used below
cad model interference "$ID"
cad model dfm "$ID" --process printing --technology fdm --material pla --build-volume 256x256x250 --nozzle 0.4
cad model export "$ID" part.stl part.3mf --tolerance 0.02
cad model export "$ID" part.step
python .agents/skills/bambu-studio-ai/scripts/slice.py part.stl --printer X1C --material PLA --json -o part_sliced.3mf
```

The first runs download about 1 GB in total (CAD kernel, Blender, bending solver). Tell us before you start them.

For `paper_check.pdf`, use matplotlib in the normal Python on this PC. With a figure of exactly 210 × 297 mm and one unit per millimetre, a test page came out in true size.

`slice.py` has no options for our own settings. To slice with them, call the skill's Python functions: flatten the process preset with `ProfileLibrary.flatten`, change the values, and pass it to `run_slice`. This was tested with wall loops, infill and brim.

## 8. Print settings

Start from these presets and confirm them with the test pieces:

| Parts | Preset | Change first |
|---|---|---|
| Corner sections, lid panels, trays | `0.20mm Standard @BBL X1C` | 4 wall loops, 20% gyroid infill, outer brim of 3 mm or less |
| Rails on the trays | Same as the tray | 16 wall loops in the rail area only, which makes a 12 mm rail solid |
| Joint pieces, beam, brackets | `0.20mm Strength @BBL X1C` (6 walls, 25% infill) | Nothing |
| Display frame and wall plates | `0.16mm Optimal @BBL X1C` | Visible face on the textured plate |
| Cable clips | `0.20mm Strength @BBL X1C` | Lay them so the layers run along the part that bends |
| Mains cover, rear plate and left tray | The preset of the chosen V-0 filament, for example `Bambu PC FR @BBL X1C` | Dry the filament as its data sheet says |
| Test pieces | Same as the part they stand for | Nothing |

The final table gives each changed setting its exact name and menu tab in our Bambu Studio version, the value and the reason, and lists the defaults to keep. Cover:

- **Quality:** layer heights, line widths, seam, surface finish, elephant-foot and hole compensation.
- **Strength:** wall loops, top and bottom layers, infill, extra solid areas.
- **Speed:** first layer, walls, infill, top surfaces, bridges, acceleration.
- **Temperature:** nozzle and bed for the first and later layers, fans, minimum layer time, and Bambu's current advice on the door and top cover for PLA.
- **Support and adhesion:** plate preparation, brim type, width and gap, support type, angle and contact distances, lifting corners.
- **Calibration:** dry filament, flow rate, flow dynamics, first layer, hole fit, joint gap.

For each plate, give the orientation, quantity, print order, grams and hours. Say which numbers come from the slicer and which are estimates. Cost is grams ÷ 1000 × price per kilogram.

## 9. Phases

Start each phase by reading `enclosure/STATUS.md`, if it exists. End it by updating that file with decisions, open points, checks and the next step.

**Phase 1: Check and paper test.** Confirm the two versions and the USB connection in one line each. Test the tools. Write the parameter file from section 2. Repeat the fit check with heights and plugs, and work out the usable space left after walls, ribs, bosses, mounts, plugs and the lid. Say whether 500 × 300 × 100 still works, or recommend a change and explain it. Then make `paper_check.pdf` in real size, with one A4 page per part, so we don't have to tape anything:

- **Boards 1 to 5:** the outline, the rails and the corner stop.
- **Display, on a landscape page:** the 142 × 71 window with the glass, the four buttons and the edges of the card, on a millimetre grid, so we can read the real positions.

Put a 100 mm line on every page, which shows if our paper printer changed the scale, and one line of text that says what to look for. Stop. We lay the real parts on the pages and tell you what doesn't match.

**Phase 2: Concepts.** Score at least three shell concepts: the starting design, flat panels with separate walls, and a frame with removable panels. Include four-section and six-section splits. Weight the scores for safety, strength, printability, servicing, looks, reliability, cost and material, and reject anything unsafe or unprintable. Compare at least three layouts, including the starting one, on cable length, distance from mains, cooling, lid clearance, mounting strength, connector access, servicing, assembly and free space. Show simple renders marked *concept*. Recommend one shell and one layout. Stop and wait for our approval.

**Phase 3: Test pieces.** Enter the results of the paper check first. Then design small prints in this order:

1. The USB corner of the wall with the Arduino's rails and corner stop, its opening and its blank plate.
2. The display frame, printed thin, with its window and button openings.
3. A joint pair with gaps of 0.15, 0.20, 0.25 and 0.30 mm per side.
4. A screw, insert and alignment-pin sample, with a short piece of rail for our drill and screws.
5. One of each cable clip, and a piece of the rear plate with its cable gland.

For each, explain what it proves, how to orient it, what to measure, what counts as a pass and which parameter to change. Always say whether a gap is per side or total. Stop. We print them, test them with the real Arduino and USB cable, and send you the results before any large print.

**Phase 4: Version 1.** Enter the test results, then model the full shell, lid, beam and blank plates. Run every check in section 10. Show the box open and closed, the usable inside size, how the sections join, how the lid attaches and how the blank plates come off. Stop.

**Phase 5: Version 2.** Model the trays, mounts, display mount, mains cover, plates, clips and cable routes. Run every check in section 10 again. Deliver the placement table and drawings, and show how each part comes out. Stop.

**Phase 6: Pictures and drawings.** Make everything in section 11 from the approved model. Stop.

**Phase 7: Print package.** Slice every part, then deliver the folders in section 12.

If we tell you to continue without the paper check or a test result, mark every part that depends on it *provisional*.

## 10. Checks before a part is finished

| Check | It passes when |
|---|---|
| Fits the real parts | On the paper check, every board matches its outline, and the window shows the glass and the four buttons. |
| Fits the printer | Part, brim and joints stay inside 256 × 256 × 250 and outside the blocked 18 × 28 corner. Read this from the sliced file as well as the model. |
| Prints cleanly | The printability check passes, the mesh is watertight, Bambu Studio slices it, and no support touches a visible face. |
| No collisions | The collision check finds none with the lid open, with it closed, with all plugs in, and at the start, middle and end of each assembly step. |
| Within reach | Every screw has a straight path for the screwdriver, every plug has room for fingers, and each part comes out on its own. |
| Height | At least 10 mm stays free between the lid and the tallest part with its cables. |
| Wires | About 20 mm stays free beside every row of screw terminals, and no cable bends tighter than its limit. |
| Air | Air has a clear way in and out past the Aurelia and the relay board. |
| Mains | All rules in section 6.6 hold, with the 8 mm measured in the model. |
| Display | Nothing covers the window, and every button can be pressed from outside with the lid closed. |
| Stiffness | Bending is calculated for the lid, the floor under the Aurelia and the USB wall, with the between-layer values of PLA Basic (2160 MPa stiffness, 35 MPa strength). |
| Same shell | Both versions use identical shell and lid files. |

## 11. Pictures and drawings

Render the pictures in Blender from the approved CAD model. Don't use an AI image generator, because it would change the geometry. Keep the camera, lens, light, desk and scale the same in views we will compare. Show honest PLA: fine layer lines, seams and screw heads. Never present a render as a photo or as proof that parts fit.

| File | What it shows |
|---|---|
| `V1-01` Open after printing | The empty box with the lid beside it, the display window, blank plates and joints |
| `V1-02` Closed on the workbench | The finished empty box with its blank plates fitted |
| `V2-01` Open before the electronics | Trays, rails, corner stops, display mount, clips and USB opening, with no boards |
| `V2-02` Open after installation | Every part in place with neat cables, unplugged from mains for inspection |
| `V2-03` Closed and in use | The box on a workbench with its display on, the USB cable running from the correct opening to a laptop, and the mains cable leaving at the rear |

- For the board surfaces, use the pictures in the main-board photo and in `display_card.jpg`, or ask us for a top photo of each board. In the main-board photo only the Aurelia is our own picture. Most of the others need a Creative Commons credit.
- Put a real screenshot of `hil-dashboard` on the laptop, and show `THURSDAY 07:20` and `MACHINE READY` on the display, as on our bench.

Also deliver a side-by-side view of both interiors, an exploded view, front, side and top drawings, a cutaway, joint close-ups, the display mount, the USB plug in place, the numbered placement drawing and the cable routes. Drawings are PDF.

## 12. Files to deliver

```text
enclosure/
  STATUS.md               decisions, open points, test results, next step
  params.py               every size with its source
  src/                    CAD models
  out/
    01_version1_empty/    STEP, STL and 3MF per part, Bambu Studio projects, part list, assembly guide
    02_version2_fitted/   the same, plus mounts, cover, clips, placement table, cable routes, installation order
    03_test_pieces/       paper check, test prints, tolerance table, measuring instructions, USB test
    04_visuals/           pictures, comparison, exploded views, PDF drawings
    05_guide/             design reasons, sources, bill of materials, print settings, plates, cost, time,
                          assembly, care, troubleshooting, check record
```

- Give each version a short "Print this version" checklist.
- Give a separate upgrade list with only the extra prints, screws and plates that turn Version 1 into Version 2.
- Mark the parts both versions share, so we don't print them twice.
- Keep printed parts and reference models of bought parts in separate files.
- If an export isn't possible, say so and give the best source file you have.

## 13. Sources

Read while preparing this prompt:

- [Arduino Mega 2560 datasheet](https://docs.arduino.cc/resources/datasheets/A000067-datasheet.pdf): board size, holes and USB position.
- [Bambu PLA Basic data sheet](https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf): heat, strength and flammability.
- [AZ-Delivery 16-relay data sheet](https://cdn.shopify.com/s/files/1/1509/1638/files/16-Relais_Modul_Datenblatt_AZ-Delivery_Vertriebs_GmbH_012e386d-2f43-4a93-807e-e63137d51cd7.pdf): a relay board of the same type, 180 × 90.
- [Vishay 16 × 2 display data sheet](https://www.vishay.com/docs/37217/016m002b.pdf): a standard 80 × 36 module with a 71.2 wide frame and 16 pins 2.54 apart, used for the paper check note in section 6.2.
- [TI note on isolation distances](https://www.ti.com/document-viewer/lit/html/SLLA563/GUID-A26A8BF1-0AA9-4DB6-9517-AC5574D7E3FF): points to IEC 61010-1, Table 4, for mains up to 300 V. It doesn't give the table's values.
- [text-to-cad](https://github.com/earthtojake/text-to-cad) and [bambu-studio-ai](https://github.com/heyixuan2/bambu-studio-ai): the skills in section 7, both MIT licensed.

Seen only in search results, so open them before relying on them:

- [M20 nylon cable gland for 6–12 mm cables](https://eshop.wuerth.de/Cable-gland-polyamide-Metric-according-to-EN-60423-EN-62444-CBLGLND-POLYAMIDE-M20X15/096770020.sku/en/US/EUR). Take the hole size from the data sheet of the gland you use.
- [Bambu PC FR](https://bambulab.com/fr/filament/pc-fr)
- [Heat creep, including the advice for PLA](https://wiki.bambulab.com/en/filament-acc/filament/heat-creep)
- [Printer mods to avoid](https://wiki.bambulab.com/en/general/bambu-mods-to-avoid)
- [Print volume limits](https://wiki.bambulab.com/en/knowledge-sharing/print-volume-limitations)
