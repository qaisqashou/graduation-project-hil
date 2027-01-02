"""Every size of the HIL box, in millimetres, with its source.

lab()        we measured it on the real part
paper()      read from our photos of the real part on the paper check, 29 December 2026
datasheet()  read in a data sheet, a standard or the printer profile named in the note
photo()      estimated from a photo, the bench video or a drawing
assumed()    chosen for the design, or not known yet

`python enclosure/params.py` prints the whole list and fails if a number has no source.

X runs right, Y runs to the rear, Z runs up.
Box positions start at the front-left corner of the usable floor (Z = 0 is the top of the floor).
Board positions start at the board's front-left corner, turned the way it sits in the box.
A flat area is (x0, x1, y0, y1). A block adds its height above the board: (x0, x1, y0, y1, height).
"""
from types import SimpleNamespace as NS


def lab(value, note=""): return value
def paper(value, note=""): return value
def datasheet(value, note=""): return value
def photo(value, note=""): return value
def assumed(value, note=""): return value


# ------------------------------------------------------------------ shell
BOX = NS(
    size=assumed((500, 300, 100), "outside, without feet; starting size"),
    wall=assumed(4),
    floor=assumed(3),
    lid=assumed(3, "flat part of the lid"),
    lid_rib=assumed(5, "ribs under the lid"),
    corner_boss=assumed((14, 14), "corner post with a lid screw"),
    seam_post=assumed((18, 10), "two 5 mm flanges and screw heads x depth into the box"),
    seam_rib=assumed((10, 10), "rib along the floor seams, width x height, with M3 screws through it"),
    beam=assumed((18, 15), "removable beam under the centre line, width x depth"),
    foot=assumed(8, "feet are extra, below the 100"),
)

TRAY = NS(
    gap=assumed(12, "floor to tray. The seam ribs (10) and the screw nuts must fit under it"),
    thick=assumed(4),
    left=assumed((5, 235, 56, 290), "230 wide, so it fits beside the blocked corner of the printer bed"),
    right=assumed((258, 488, 4, 250), "same"),
    notch=assumed(2, "free space around posts, gland and jack"),
)

# ------------------------------------------------------------------ board mounts
MOUNT = NS(
    rail_width=assumed(12, "your minimum"),
    rail_height=assumed(10, "your minimum"),
    spacer=assumed(5, "space between a board and its rails, so solder points never touch a rail. Printed pads of this height, because the M3 x 10 screws are too short for loose spacers"),
    support_gap=assumed(0.2, "supports without a screw end this far below the board, so the board always rests on its spacers"),
    solder=assumed(3, "how far solder points stand out under a board"),
    board=assumed(1.6, "usual circuit board thickness"),
    stop_wall=assumed(3),
    stop_gap=assumed(0.3, "between the stop and the board"),
    stop_above=assumed(2, "stop height above the board"),
    screws=assumed((16, 20, 25, 30, 35), "M3 and M4 lengths sold"),
    nut_height=assumed(4, "nut and a little thread"),
    nut=assumed(8, "corner to corner"),
    cover_wall=assumed(2.5, "mains cover"),
    cover_air=assumed(3, "between the transformer and the mains cover"),
)

# ------------------------------------------------------------------ 1 Aurelia Plus control board 04900714
AURELIA = NS(
    name="Aurelia board",
    size=paper((132, 161), "lab: 132 x 170. The width agrees, and our pen line on page 1 is at 161"),
    holes=paper([(5.1, 5.4), (115.1, 4.9), (4.9, 155.9), (115.3, 156.1)], "to about 0.5"),
    hole_width=photo(4.2),
    blocks=NS(
        transformer=photo((5.3, 48.5, 39.4, 90.2, 40), "tallest part; the same type at Hahn is 39 at most"),
        outputs=photo((49.9, 111.1, 151.1, 159.7, 28), "220 V, height with its plug"),
        power_input=photo((24.7, 40.0, 151.1, 159.7, 28), "220 V, height with its plug"),
        relays=photo((18, 131, 102, 147, 26), "220 V relays and blue varistors"),
        fuse_1=photo((1.5, 26.8, 131.7, 141.4, 16), "220 V"),
        fuse_2=photo((3.2, 12.9, 98.4, 122.9, 16), "220 V"),
        fuse_3=photo((30.6, 55.6, 91.7, 101.4, 16), "220 V"),
        logic=photo((50, 131, 22, 91, 28), "chips, battery, capacitors and heat sinks"),
        inputs=photo((52.1, 128.3, 11.0, 19.8, 28), "height with its plug"),
        btn20=photo((7.2, 40.5, 12.2, 21.3, 25), "height with its flat cable"),
        small_header=photo((13.7, 34.1, 1.5, 10.7, 25), "height with its flat cable"),
    ),
    live=photo([(0, 132, 91, 161), (0, 50, 37, 91)], "220 V half and the transformer"),
    screws=NS(rear=photo((24.7, 111.1, 159.7, 161), "wires leave to the rear"),
              front=photo((52.1, 128.3, 0, 11.0), "wires leave to the front")),
    solder=photo([(51, 108, 154, 158), (26, 39, 154, 158), (13, 22, 142, 161), (1, 27, 131, 142), (3, 13, 98, 123),
                  (30, 56, 91, 102), (18, 131, 102, 147), (11, 15, 45, 85), (38.5, 42.5, 45, 85)], "220 V pins"),
    detail=photo([(49.5, 71.5, 18, 46, 9), (50, 62.5, 46, 54, 5), (51, 69.5, 54.5, 73.5, 28), (51.5, 64.5, 76, 102, 16), (69.5, 75, 32, 45, 8),
                  (71, 131, 19, 83, 3), (79, 92, 84, 88, 2), (110.5, 124, 83, 90.5, 12), (91, 109, 63, 66, 9), (67.5, 106.5, 88.7, 104, 26),
                  (102, 121.5, 97, 111.5, 20), (119.5, 132, 90.5, 102, 16), (125.5, 133, 76, 91, 12), (5, 48, 21, 33, 3)],
                 "what stands between the 220 V half and the plugs at the front: battery, rectifier, big capacitor, ring with the 220 V wire, disc, chips, "
                 "resistors, small capacitors, header, heat sink, power transistors, capacitor, header, chips at the left. Only for the mains cover"),
    rails=assumed([(0, 132, 0, 12), (0, 12, 147, 165), (110.5, 132, 147, 165)],
                  "the two rear ones are short, to stay clear of the 220 V pins"),
    supports=assumed([(23, 31, 45, 85)], "under the transformer, between its two rows of pins, no screw"),
    stop=NS(corner="front-left", arms=assumed((20, 20))),
)

# ------------------------------------------------------------------ 2 AC detector, 8 channels
DETECTOR = NS(
    name="AC detector",
    size=lab((57, 140), "the paper check agrees"),
    holes=paper([(2.4, 2.9), (28.0, 2.9), (15.5, 137.6), (27.8, 137.6)], "the four holes we use, all on the 220 V side; to about 0.5"),
    free_holes=paper([(15.1, 3.0), (41.4, 3.0), (2.7, 137.7), (41.7, 137.6)],
                     "stay empty: (2.7, 137.7) has no room for a screw head, the two at the right touch the isolation band"),
    hole_width=paper(3.3),
    blocks=NS(
        screws=paper((4, 13, 7, 137.5, 14), "220 V; the height is a photo estimate"),
        live_parts=paper((13, 40, 3, 137, 14), "resistors, lamps and capacitors, all tied to 220 V; the height is a photo estimate"),
        optocouplers=paper((38.5, 46.7, 12, 134, 5), "the only separation between 220 V and signals"),
        header=assumed((53, 56.2, 54.3, 85.7, 33), "place from the paper check. The pins point up: socket 8.5, jumper plug 14, bend 10"),
    ),
    live=paper([(0, 42, 0, 140)], "up to the hatched band printed on the board, wider than the red area in the first picture"),
    screws=NS(left=paper((0, 4, 7, 137.5), "wires leave to the left")),
    solder=photo([(7, 9, 7, 137.5), (13, 40, 7, 134), (46, 48, 12, 134), (50, 56, 54, 86)], "220 V parts and the signal pins"),
    rails=assumed([(0, 36, -4, 8), (0, 36, 132, 144)], "under the short edges, but only on the 220 V side"),
    supports=assumed([(0, 5, 55, 85), (50, 57, 0, 10), (50, 57, 130, 140)], "no screw: beside the 220 V screws, and under the two signal corners"),
    stop=NS(corner="front-right", arms=assumed((10, 20), "the front arm stays away from the 220 V side")),
)

# ------------------------------------------------------------------ 3 relay board, 16 channels
RELAY = NS(
    name="Relay board",
    size=lab((180, 80), "the paper check agrees; shops also sell a 180 x 90 type"),
    holes=paper([(3.0, 2.7), (177.1, 2.4), (2.7, 77.7), (176.5, 77.6)], "to about 1"),
    hole_width=photo(3.2),
    blocks=NS(
        relays=paper((0, 138, 2, 79, 19), "relays and their screws; the height is a photo estimate"),
        chips=paper((138, 172, 2, 75, 8), "the height is a photo estimate"),
        header=paper((172, 180, 15.5, 41, 30), "the height is estimated, with jumper plugs and 10 for the bend"),
        supply=paper((170, 181, 45.9, 56.5, 14), "5 V screws; the height is a photo estimate"),
    ),
    screws=NS(front=paper((1, 135, 0, 9), "relays 1-8"), rear=paper((1, 135, 72, 80), "relays 9-16"),
              right=paper((180, 181, 45.9, 56.5), "5 V")),
    solder=photo([(1, 137, 3, 31), (1, 137, 49, 78), (138, 148, 5, 61), (172, 178, 15, 41), (171, 180, 46, 57)],
                 "screw terminals, relays, chips, header and 5 V screws"),
    rails=assumed([(0, 12, 0, 80), (168, 180, 0, 80)], "both short ends"),
    supports=assumed([(20, 134, 36, 44)], "middle line, no screw, against bending under a screwdriver"),
    stop=NS(corner="front-left", arms=assumed((12, 20))),
    # the same parts in more detail: x from, to, y from, to, height
    detail=photo([(0, 137, 10, 30.5, 19), (0, 137, 50.5, 71, 19), (1, 135, 2, 9.5, 12), (1, 135, 72, 79, 12), (6, 135, 30.5, 50.5, 2)],
                 "front and rear relays, front and rear screws, small parts between them. The left edge is free from y 31 to 50"),
)

# ------------------------------------------------------------------ 4 Arduino Mega 2560
ARDUINO = NS(
    name="Arduino Mega",
    size=lab((102, 54), "the paper check agrees"),
    # The data sheet measures from the corner beside the DC jack. In the box that corner is rear right.
    holes_from_jack=datasheet([(13.97, 2.54), (15.24, 50.8), (66.04, 7.62), (66.04, 35.56), (90.17, 50.8),
                               (96.52, 2.54)], "Arduino Mega 2560 data sheet"),
    sheet_width=datasheet(53.34, "board width in that drawing"),
    hole_width=datasheet(3.2),
    blocks=NS(
        plugs=assumed((0, 90, 0, 54, 33), "sockets 8.5, jumper plugs 14, bend 10"),
        usb=datasheet((92, 102, 9.4, 21.4, 11), "socket body on the board"),
        dc_jack=paper((90.3, 104, 41, 50, 11), "not used; the height is from the data sheet"),
    ),
    screws=NS(),
    solder=paper([(15, 84.4, 1, 4), (10, 75, 50, 53), (4, 9, 4, 50), (90, 101, 7, 23.5), (79.7, 86.9, 4.2, 14.5),
                  (87.7, 91, 44, 47.6), (91.3, 95, 50, 53.3)],
                 "pin rows, USB socket, small headers and DC jack, seen from above; data sheet for the pin rows"),
    rails=assumed([(0, 102, 0, 12), (0, 102, 42, 54)], "both long edges"),
    supports=[],
    pads=assumed([(89, 102, 0, 6), (85, 90.6, 48.2, 53.3), (42, 54, 6, 11), (42, 54, 43, 48)],
                 "raised places on the rails, between the solder points. The first two stand beside the USB socket"),
    screw=assumed((2.5, 25), "M2.5 socket head, only in the first test piece. The real box gets printed clamps with M3 x 10 screws, because an M3 head has no room"),
    screw_room=paper(2.3, "from the centre of both holes at the USB end to the part beside it. An M3 head needs 2.75"),
    screw_head=datasheet((4.5, 2.5), "M2.5 socket head, DIN 912: width x height"),
    stop=NS(corner="front-right", arms=assumed((20, 8), "the USB socket starts 9.4 from this corner")),
)

USB = NS(
    out=datasheet(6.4, "socket sticks out past the board edge"),
    centre=datasheet(15.4, "from the edge with pins 0-13"),
    socket=datasheet((12, 11), "width x height of the socket"),
    centre_height=assumed(5.5, "above the board; the USB test print settles it"),
    plug_metal=datasheet((8.00, 7.26), "USB 2.0, figure 6-10"),
    plug_body=datasheet((11.5, 10.5), "largest plastic body, USB 2.0, figure 6-8"),
    plug_gap=datasheet(2.67, "plastic body to socket face when plugged in, USB 2.0, figure 6-8"),
    plug_length=datasheet(41, "plastic body 32 and sleeve 9, typical, USB 2.0, figure 6-2"),
    opening=assumed((14.5, 13.5), "1.5 free on each side of the largest plug"),
    wall_gap=assumed(1, "least space between the socket and the wall, so the tray can drop in"),
)

# ------------------------------------------------------------------ 5 breadboard with the LCA710
BREADBOARD = NS(
    name="Breadboard",
    size=paper((165.6, 56), "lab: 170 x 56. Its holes are 2.54 apart, so its length can be read exactly"),
    holes=[],
    height=assumed(10, "usual height of an 830-hole board"),
    wires=assumed(25, "jumper wires above it"),
    base=assumed(2, "floor of the cradle"),
    rim=assumed(3, "cradle wall"),
    clips=assumed([(35, 55, 56, 59), (115, 135, 56, 59), (35, 55, -3, 0), (115, 135, -3, 0)], "low clips"),
    rails=[], supports=[],
    stop=NS(corner="front-left", arms=assumed((20, 20))),
)

# ------------------------------------------------------------------ 6 display card 04900712
# These positions start at the top-left corner of the card, seen from the front. X runs right, Y runs DOWN.
DISPLAY = NS(
    name="Display card",
    card=paper((100, 46), "lab: a window of 142 x 71, but the whole card is smaller than that"),
    holes=paper([(2.4, 2.6), (97.4, 2.6), (2.4, 42.0), (97.4, 42.0)]),
    hole_width=paper(3.6),
    glass=paper((17.2, 84.0, 10.1, 26.2), "visible area; a data sheet of this display type says 66 x 16"),
    frame=paper((15.0, 86.1, 5.4, 30.6), "black metal frame around the glass; same data sheet: 71.2 x 25.2"),
    screen_board=paper((9.8, 89.8, 0.1, 36.1), "green board of the display itself, 80 x 36"),
    buttons=paper([(24.4, 41.3), (41.4, 41.3), (58.4, 41.3), (75.4, 41.3)]),
    button_width=paper((6, 3.1), "body, top of the red cap"),
    pins_right=paper((92.5, 97.5, 10.7, 33.6), "two rows of 10"),
    pins_left=paper((1.1, 3.6, 21.8, 34.5), "one row of 6"),
    heights=NS(frame=photo(11.7, "front of the black frame above the card, 10.7 to 12.7"),
               glass=photo(10.6), screen_board=photo(4.8),
               buttons=photo(9.3, "tops of the red caps above the card, 8.7 to 9.9")),
    depth=assumed(42, "front wall to the back of the plugs and bent flat cable"),
)

# The front plate that carries the card. Window and pins are the same in both versions of the box.
FRONT = NS(
    window=assumed((68.8, 18), "cut-out, 1 more than the visible glass on each side"),
    bevel=assumed(2, "the cut-out gets wider to the outside, so its edge hides nothing"),
    pocket=assumed((106, 51), "opening in the wall behind the plate. The card goes in through it, 3 free at each end"),
    stand=assumed(13, "card to the back of the plate: 1.3 more than the black frame needs, 0.3 to 2.3 with its tolerance"),
    post=assumed((9, 9.5), "round posts that hold the card: width, depth of the hole for insert and screw. Without inserts, JOINT.thread_depth counts"),
    screw=assumed(10, "M3 screw through the card, from behind: 1.6 in the card, 8.4 in the post"),
    pin=assumed((8, 1.5), "push pins: width, how far they stand out"),
    pin_gap=assumed(0.25, "per side"),
    collar=assumed((11.5, 2), "ring that guides a pin behind the plate: width, height"),
    disc=assumed(10.5, "wide end of a pin, so it can't fall out"),
    disc_steps=assumed((0.8, 1.3, 1.8, 2.3), "thickness of that end; 1, 2, 3 and 4 notches. The test shows which one fits"),
    one_opening=assumed((16.2, 85, 9.1, 46), "the other choice, in card positions: one opening for the glass and the buttons, down to the edge of the card"),
)

# ------------------------------------------------------------------ 7 mains cable and 8 5 V input
MAINS = NS(
    cable=paper(8, "thickness, our mark on page 1"),
    gland_range=datasheet((7, 12), "cables that both glands below can hold: Lapp ST-M 6-12, Lapp ST-HF-M 7-13"),
    gland_nut=datasheet((27, 6), "nut inside the box: wrench size, thickness, Lapp GMP-GL-M 20 x 1.5"),
    gland_width=datasheet(31.2, "widest part: this nut from corner to corner. The gland itself has 26.5 to 27.6"),
    gland_thread=datasheet((20, 9), "M20 x 1.5: width, shortest thread of the two"),
    gland_inside=assumed(15, "how far it reaches into the box"),
    height=assumed(48, "centre above the floor"),
)
JACK = NS(
    block=assumed((30, 20, 24), "5 V jack with its wires: depth x width x height"),
    height=assumed(40, "centre above the floor"),
)

# ------------------------------------------------------------------ positions in the box
# Corner nearest the front left of each part: (x, y).
START = NS(  # the starting layout, kept for comparison
    aurelia=assumed((10, 62)), detector=assumed((172, 148)), relay=assumed((262, 84)),
    arduino=assumed((383.5, 195)), breadboard=assumed((262, 8)), display=assumed((67, 0)),
    gland=assumed(43, "x of the centre"), jack=assumed((462, 162)),
    tray_gap=assumed(5), spacer=assumed(0), nylon_seams=[],
    seam=assumed((246, 146), "four equal sections, as in the first idea"),
)
PLACE = NS(  # the corrected layout
    aurelia=assumed((15, 62), "5 to the right: room for the mains cover beside the board"),
    detector=assumed((172, 140), "8 to the front: room for screws behind the board"),
    relay=assumed((262, 88), "4 to the rear: the board is 80 deep, so there is room on both sides now"),
    arduino=assumed((382.5, 195), "1 to the left: the USB socket no longer touches the wall"),
    breadboard=assumed((262, 8)),
    display=assumed((67, 0), "left edge of the card, seen from the front. Its middle sits where the middle of the window was"),
    gland=assumed(47, "x of the centre, in line with Power Input"),
    jack=assumed((462, 162)),
    tray_gap=TRAY.gap, spacer=MOUNT.spacer,
    nylon_seams=[],  # wall seams that need nylon screws, because mains parts are close: none in the accepted shell
)

# ------------------------------------------------------------------ concepts compared in Phase 2
# Seams are measured from the outside front-left corner. Board positions: (x, y, turn), with the turn
# in degrees anticlockwise from the way the board sits in PLACE.
CONCEPT = NS(
    shells=NS(
        four_equal=assumed({"title": "Four equal sections", "base_x": (250,), "base_y": (150,),
                            "lid_x": (250,), "lid_y": (150,)}, "the starting design"),
        four_uneven=assumed({"title": "Four uneven sections", "base_x": (250,), "base_y": (82,),
                             "lid_x": (250,), "lid_y": (82,)}, "rear 218 deep, front 82 deep: no seam in the mains area"),
        six=assumed({"title": "Six sections", "base_x": (167, 333), "base_y": (150,),
                     "lid_x": (250,), "lid_y": (150,)}),
        three_slices=assumed({"title": "Three slices", "size": (564, 250), "base_x": (230, 460),
                              "lid_x": (230, 460), "beam": False, "layout": "long and narrow"},
                             "each slice is one print from front to rear"),
        flat_panels=assumed({"title": "Flat panels", "base_x": (250,), "base_y": (150,), "lid_x": (250,),
                             "lid_y": (150,), "kind": "panels"}, "floor and walls are separate flat prints"),
        frame=assumed({"title": "Frame with panels", "base_x": (250,), "base_y": (150,), "lid_x": (250,),
                       "lid_y": (150,), "kind": "frame"}, "posts and rails carry the load"),
    ),
    layouts=NS(
        side_by_side=NS(  # the corrected starting layout, same as PLACE
            aurelia=assumed((15, 62, 0)), detector=assumed((172, 140, 0)), relay=assumed((262, 88, 0)),
            arduino=assumed((382.5, 195, 0)), breadboard=assumed((262, 8, 0)), display=assumed((67, 0)),
            gland=assumed(47), jack=assumed((462, 162))),
        detector_behind=NS(
            aurelia=assumed((15, 20, 0)), detector=assumed((75, 211, 90)), relay=assumed((262, 62, 90)),
            arduino=assumed((382.5, 222, 0)), breadboard=assumed((376, 48, 90)), display=assumed((317, 0)),
            gland=assumed(47), jack=assumed((462, 100))),
        long_and_narrow=NS(
            aurelia=assumed((11, 20, 0)), detector=assumed((165, 78, 0)), relay=assumed((256, 62, 0)),
            arduino=assumed((446.5, 170, 0)), breadboard=assumed((256, 176, 0)), display=assumed((287, 0)),
            gland=assumed(43), jack=assumed((526, 137))),
        aurelia_turned=NS(
            aurelia=assumed((45, 56, 90)), detector=assumed((60, 209, 90)), relay=assumed((262, 84, 0)),
            arduino=assumed((382.5, 195, 0)), breadboard=assumed((262, 8, 0)), display=assumed((67, 0)),
            gland=assumed(30), jack=assumed((462, 162))),
    ),
    # where each cable starts: position on the board as it sits in PLACE, and the side it leaves to
    connectors=NS(
        aurelia=NS(outputs=photo((76.8, 159.7, "rear"), "middle of Outputs 1, 5, 6, 7 and 10"),
                   neutral=photo((32.3, 159.7, "rear"), "Power Input"),
                   inputs_relay=photo((64.9, 11, "front"), "Inputs 13 to 18"),
                   inputs_flow=photo((118.2, 11, "front"), "Inputs 25 and 26"),
                   btn20=photo((23.9, 12.2, "front")), small_header=photo((23.9, 1.5, "front"))),
        detector=NS(mains=photo((7, 53, "left"), "L and N screws 1 to 5"), header=paper((54.4, 70, "any"), "its pins point up")),
        relay=NS(sensors=photo((31, 0, "front"), "relays 1 to 3"), buttons=photo((101, 0, "front"), "relays 4 to 8"),
                 hot_water=photo((48.8, 80, "rear"), "relay 14"), header=paper((180, 28, "right")),
                 supply=paper((181, 51, "right"), "5 V screws")),
        arduino=NS(pins_2_5=photo((46, 0, "front")), pins_22_40=photo((6, 15, "left"))),
        breadboard=NS(flow_chip=assumed((85, 28, "any"), "the LCA710 can sit anywhere on it")),
        display=NS(pins_20=paper((95, 42, "rear"), "two rows of 10 at the right end, seen from the front"),
                   pins_6=paper((2.4, 42, "rear"), "6 pins at the left end")),
    ),
    route=NS(grid=assumed(4, "step of the cable routes"), air=assumed(2, "between a cable and a board"),
             bend=assumed(10, "a bend counts like 10 more, so routes stay straight"),
             share=assumed(1.5, "a shared step counts more, so cables spread out")),
    corner_radius=assumed(10, "upright corners, outside"),
    screw_hole=assumed(3.4, "M3 with play"),
    screw_step=assumed(70, "largest distance between screws along a floor seam"),
    post_screws=assumed((20, 47, 74), "heights of the three screws in a wall seam"),
    lid_rib_width=assumed(3),
    lid_rib_step=assumed(60, "distance between lid ribs"),
    lid_seam_rib=assumed(12, "deeper rib on a lid seam that has no beam under it"),
    lid_gap=assumed(0.5, "between the lid ribs and the walls"),
    jack_hole=assumed(12, "for the picture only; the jack is not chosen yet"),
    frame_bar=assumed(14, "posts and rails of the frame"),
    frame_panel=assumed(3, "panels of the frame"),
    colors={"base": "#7f8a96", "wall": "#9aa5b1", "lid": "#c3cad2", "beam": "#4f5a66", "plate": "#e6e9ed",
            "post": "#4f5a66", "rail long": "#5d6975", "rail short": "#5d6975", "rail floor": "#5d6975"},
)

# ------------------------------------------------------------------ how the sections are joined
# One side of every seam holds the inserts, the other side the screw heads.
JOINT = NS(
    screw=assumed(10, "length of an M3 screw: 5 through the flange, 5 into the other half"),
    head=datasheet((5.5, 3), "M3 socket head, DIN 912: width x height, for a 2.5 hex key"),
    hole=CONCEPT.screw_hole,
    flange=assumed(5, "plastic under a screw head"),
    recess=assumed(6.5, "width of the recess that hides a screw head in a wall post"),
    insert=datasheet((4.6, 5.7), "M3 x 5.7 heat-set insert: outside x length, ruthex and CNC Kitchen"),
    insert_hole=assumed(4.2, "the data sheet says 4.0, but printed holes come out smaller; test 2 settles it"),
    insert_depth=assumed(7, "the makers ask for the insert length and 1 more"),
    insert_mouth=assumed(0.5, "chamfer that takes the melted plastic"),
    insert_boss=assumed((9, 14), "thicker place around an insert in a floor rib: across the seam x along it"),
    thread_hole=lab(2.9, "for an M3 screw that cuts its own thread in the plastic. The team tried its M3 x 10 screws in the blocks 25, 27 and 29 on 2 January 2027: 29 is the best"),
    thread_depth=assumed(11, "depth of these holes: the whole M3 x 10 screw fits in, so its tip never presses on the bottom"),
    cross_head=datasheet((6, 2.4), "head of the team's M3 x 10 cross-head screws, DIN 7985: width x height"),
    nut=datasheet((5.5, 2.4), "M3 nut, DIN 934: across its flats x thickness. The smallest one is 5.32 x 2.15"),
    nut_pocket=assumed(5.8, "six-sided pocket for it, across the flats. A nut can't turn in there"),
    nut_web=assumed(2.2, "plastic between the seam and the nut, so a 10 long screw reaches right through the nut"),
    socket=assumed((5, 4.2, 7.5), "for an alignment pin, in both sections: into the box x height x depth"),
    pin=assumed((3.6, 14), "height x length; the width comes from the gap"),
    pin_gap=assumed(0.2, "per side, in the direction that keeps the outside walls level; test 1 settles it"),
    pin_heights=assumed((8, 86), "centres above the floor"),
    edge=assumed(0.6, "chamfer on the outside edges of a seam, so the first layer can't hold it open"),
)

# ------------------------------------------------------------------ the beam under the lid, a part of the real box
BEAM = NS(
    long=assumed(291, "0.5 shorter than the inside of the box at each end"),
    tongue=assumed((10, 6), "both ends lie on the wall posts of the left-right seam: length, thickness. The posts end this much lower"),
    post_screw=assumed((4.5, 4.5), "screws down into the posts: from the end, from the middle line. One screw at each end is enough"),
    sunk=assumed(2.6, "recess for their heads, so the lid lies flat on the beam"),
    lid_screw=assumed(5.2, "inner screws of the lid halves, from the middle line"),
    lid_rows=assumed((23.5, 145.5, 267.5), "the same screws, from either end, so the beam fits both ways round. The middle row is a spare"),
    web=assumed(3, "plastic above the nut of a lid screw"),
    slot=assumed((5.8, 2.8), "an M3 nut slides in from the side: width x height"),
    deep=assumed(9, "holes for the lid screws: 2 of each screw is in the lid, 8 in the beam"),
)

# ------------------------------------------------------------------ the four sections, and what stands under them
SECTION = NS(
    rib=assumed((5, 12, 10), "half a rib beside a floor seam: width, height at the front-rear seam, where both trays lie on it, height at the left-right seam"),
    upper_pin=assumed(60.5, "height of the upper pin in the posts under the beam, between two screws"),
    straps=assumed([(123, 78, "y"), (369, 78, "y"), (246, 185, "x")], "straps under the floor: middle, and the direction across the seam"),
    strap_hole=assumed(12, "screws of a strap, from the seam"),
    cross_hole=assumed(14, "screws of the square strap where all four sections meet, from both seams"),
    middle_feet=assumed([(85, 205), (360, 160)], "feet under the middle of the two large floors, each with a screw from above"),
    corner=assumed(7, "middle of a corner post, from both inner wall faces: lid screw at the top, foot at the bottom"),
    blocks=assumed({"left": [(160, 89), (229.5, 284.5), (26, 240)], "right": [(470, 89), (265.5, 222), (372, 243)]},
                   "screws of the two trays. Each goes into a small block on the floor, as high as the trays"),
    block_hole=assumed(8, "depth of the hole in such a block: 7 of the screw go in"),
)
FOOT = NS(
    wide=assumed(20, "round feet. Their height is BOX.foot"),
    lower=assumed(0.4, "straps and middle feet are this much lower, so the box stands on its four corners"),
    strap=assumed((44, 24), "length across the seam, width"),
    cross=assumed(44, "square strap"),
    hole=assumed(7.2, "depth of the screw holes: 3 of an M3 x 10 screw is in the floor, 7 in the strap. The hole stays closed below"),
    peg=assumed((8.0, 8.25, 7), "a corner foot is pressed into a hole in the corner post: width of the hole, of the six-sided peg from corner to corner, length"),
)
VENT = NS(
    slot=assumed(2.8, "width. Your limit is 3"),
    step=assumed(7),
    low=assumed((6, 34), "heights of the slots where air comes in"),
    high=assumed((56, 86), "and where it goes out"),
    rear=assumed((16, 46), "a second row in the rear wall, below the high one and just as tall. The team asked for it on 2 January 2027. 10 of solid wall stay between the rows"),
    long=assumed((278, 460), "front wall (low) and rear wall (high, and the second row) of the right half, x of the first and the last slot"),
    side=assumed((21, 63), "both side walls in front of the seam (low and high), y of the first and the last slot"),
)
LID = NS(
    joint_rib=assumed((5, 12), "ribs where the two prints of a lid half are joined: thickness of each, depth"),
    joint_screws=assumed((74, 172), "screws through them, x in the left half, beside the cross ribs. The right half is its mirror image"),
    joint_low=assumed(7, "these screws sit this far below the flat part of the lid"),
    nail=assumed((26, 2.2, 1.6), "notch for a finger nail in the outer edge: length, depth, height"),
    text=assumed(("UNPLUG THE MAINS", "BEFORE OPENING"), "engraved on the left half"),
    # logo of the university on the rear right part, project name and names on the rear left one: the team's wish of 2 January 2027
    logo=assumed(215, "width of the logo. Its outlines come from the team's picture, logo.jpg"),
    names=assumed((("ECB-HIL-AI", 29, 0), ("AI-Assisted HIL Testing for", 10, 13), ("Electronic Control Boards", 10, 7.5),
                   ("Qais Qashou", 12, 17), ("Ibrahim Al Said", 12, 8.5), ("Muhammed Şerif Naşit", 12, 8.5), ("Advisor: Assoc. Prof. Yakup Genç", 10, 17)),
                  "text as on the team's title slide, height of its capital letters, free space above this line"),
    art_depth=assumed(1, "logo and names are engraved this deep, like the recesses for the screw heads. 2 of plastic stays behind them"),
    art_line=assumed(1, "thinnest line that stays standing in them: two lines of a 0.4 nozzle. Thinner lines of the logo are drawn this wide"),
    art_dot=assumed(2.2, "round ends of the circuit lines in the logo"),
    art_lines=assumed(144, "direction of the lines in the layer that closes the engraving, in degrees on the bed. No line then runs freely for more than 19. Bambu Studio's own choice has 23, and PLATE.span_2 allows 22"),
)

# ------------------------------------------------------------------ the three small wall plates: front, right, rear
PLATE = NS(
    out=assumed(3.08, "thickness, outside the wall: 19 whole layers with the 0.16 preset"),
    edge=assumed(10, "overlap over the wall on every side"),
    corner=assumed(3, "radius of the corners"),
    right=assumed((-52, 14, 22, 58), "wall opening for USB and 5 V: y from the USB centre, then heights"),
    rear=assumed((60, 18, 78), "wall opening for the mains cable: width, then heights"),
    screw=assumed(8, "M3 countersunk screw of the first print: 3 in the plate, 5 in the insert"),
    head=datasheet((6, 1.7), "largest M3 countersunk head, DIN 7991: width x height, for a 2 hex key"),
    sink=assumed(6.6, "width of the 90 degree countersink at the surface, so the head ends just below it"),
    screw_edge=assumed(5, "screw to the edge of the plate: the middle of the overlap"),
    rib=assumed((10, 4), "thicker wall behind the screws: width, depth into the box. The inserts stay closed inside"),
    text=assumed((8.5, 0.6), "engraved labels: height, depth"),
    soft=assumed(0.5, "chamfer at round holes in the visible face, so the first layers can't make them smaller"),
    gland_hole=assumed(20.5, "for the M20 thread; test 5 settles it"),
    tie=assumed((2, 5.4, 10), "two slots that hold the USB cable with a cable tie: height, length, distance"),
    tie_groove=assumed((3, 6.4, 14), "groove for the tie in the wall behind them: depth, length, height"),
    post=assumed(1.2, "thin post that carries the upper edge of a wall opening while it prints. You cut it out"),
    span=assumed(35, "longest free bridge without such a post; test 4 settles it"),
    # The team wants its M3 x 10 cross-head screws here too (2 January 2027). The values above with inserts and countersinks are the first print.
    seat=assumed((6.6, 1.0), "flat recess for the head of this screw in the visible face: width, depth. 1.4 of the head stands out, and 2.08 of plastic stays under it"),
    layer=assumed(0.16, "layer height of the plates. The recess ends at a whole layer, and two bridge layers follow"),
    thread_depth=assumed(8.5, "hole in the wall for this screw: 7.9 of the screw goes in, and 1.5 of plastic closes it inside"),
    rib_2=assumed((10, 6), "thicker wall behind this screw: width, depth into the box. Together with the wall it is 10"),
    span_2=assumed(22, "shorter free bridge, because 32.4 left loose threads in the first print. Gives two thin posts on the right and at the rear"),
)

# ------------------------------------------------------------------ cable clips, screwed to the trays
CLIP = NS(
    width=assumed(10, "along the cable"),
    foot=assumed((12, 3), "length x thickness, the same for all clips"),
    boss=assumed(4, "height of the block on the tray that takes the screw"),
    screw_hole=JOINT.thread_hole,
    wall=assumed(2.2),
    round=assumed((12, 4), "clip for jumper wires: inside width, opening. Wires go in a few at a time"),
    flat=assumed((28, 3.5, 1.2, 2), "clip for the flat cable: inside width, height, opening, arm. 20 wires are 25.4 wide"),
    tie=assumed((9, 5.4, 2), "base for a cable tie: radius of the saddle, then width and height of the tunnel"),
)

# ------------------------------------------------------------------ what the two trays carry. Board positions as above, tray positions in the box
MOUNTS = NS(
    left=assumed((5, 235, 44, 290), "left tray before its cut-outs. 246 long, so it prints turned by 90 degrees, with its cut corner at the blocked corner of the bed"),
    right=assumed((258, 488, 5, 253), "right tray, the same"),
    cut_left=assumed([(0, 11.5, 67, 89), (0, 91, 273, 292)], "room for the post in the left wall, then for the corner post, the cable gland and the ribs of its plate"),
    cut_right=assumed([(476, 492, 0, 16), (480, 492, 66, 90), (484, 492, 0, 161), (484, 492, 222, 292), (460, 492, 160, 184), (258, 290, 235, 292)],
                      "room for the corner post, the post in the right wall, the ribs of the USB plate and the 5 V jack. The last one is for the blocked corner of the bed: "
                      "Bambu Studio draws a straight line around the whole part, and that line has to stay clear too"),
    round=assumed(1.9, "radius of the corners of the trays. The smallest step in their outline is 4 wide"),
    hole=assumed((4.0, 7.2, 1.0), "tray screws: wide hole, because the materials shrink differently, then the recess for the head: width, depth"),
    legs_left=assumed([(28, 262), (42, 127), (85, 205), (196, 205), (150, 262)], "loose legs under the left tray"),
    legs_right=assumed([(270, 18), (466, 28), (360, 160), (476, 210), (395, 224), (300, 190)], "the same, one of them below the USB socket"),
    leg=assumed((14, 11.9, 7.6, 3.2), "width, height, and a hollow at the bottom for a screw head: width, depth"),
    leg_peg=assumed((6.0, 6.25, 3.4), "hole in the tray, six-sided peg from corner to corner, length"),
    clips_left=assumed([(60, 51), (130, 51), (160, 112), (205, 100), (205, 60)], "blocks for cable clips"),
    clips_right=assumed([(300, 77), (400, 77), (330, 205), (456, 50), (456, 120)], "the same. There are more blocks than clips"),
    clip_block=assumed(12, "square, so a clip can point in four directions"),
    # pads of MOUNT.spacer on the rails. The team drills through the board holes into them
    aurelia=assumed([(0, 10.3, 0, 10.5), (109.8, 121, 0, 9.6), (0, 10.3, 150.5, 161), (110.5, 121, 150.5, 161)], "pads at its four holes"),
    aurelia_edge=assumed([(56, 104, 0, 2.5)], "low edge under the long plug at the front, no screw"),
    detector_rails=assumed([(-4, 36, -4, 8), (-4, 36, 132, 144)], "4 longer than on the paper check, so every hole is at least 6 from the end of its rail"),
    detector=assumed([(-3, 6.3, -3, 6.4), (23, 33, -3, 6.3), (10.6, 20.5, 134.7, 143), (22.8, 33, 134.7, 143)], "pads at the four holes we use"),
    relay_rails=assumed([(-4, 12, -4, 84), (168, 184, -4, 84)], "4 longer on three sides"),
    relay=assumed([(-4, 12, -4, 2.8), (-4, 12, 78.2, 84), (-4, 12, 34, 46), (172, 184, -4, 7.5), (171, 184, 72, 84)],
                  "pads: two corners without a screw, the middle of the left edge below the hook, and the two holes at the right"),
    relay_edge=assumed([(62, 74, -2, 2.8), (62, 74, 78.2, 82)], "supports under both rows of screws, no screw. They hold the edge only, beside the solder points"),
    relay_hook=assumed((34, 46), "hook over the left edge: y from, to. The screw blocks cover half of both left holes, so no screw fits there"),
    hook=assumed((0.3, 3, 1.8), "space between a hook and the board, thickness of its wall, how far it reaches over the board. Its underside slopes by 45 degrees"),
    arduino_rails=assumed([(0, 102, 0, 12), (0, 100, 42, 57.5)], "the rear one also carries the hooks, and ends with the tray"),
    arduino=assumed([(89, 102, 0, 6), (85, 90.6, 48.2, 57), (42, 54, 6, 11), (42, 54, 42.5, 46), (0, 13.5, -0.3, 2.8), (0, 8.5, 51, 57)], "pads between its solder points. The fourth ends 4 before the rear pins, so the board can slide forward out of its hooks"),
    arduino_hooks=assumed([(0.5, 6), (85, 90.3)], "hooks over the rear edge, x from, to"),
    arduino_edge=assumed(0.7, "space between ARDUINO.sheet_width and the wall of the hooks. A board of 54, as on the paper check, still goes in"),
    clamps=assumed(((2.5, 12, 6.8, 11.8), (86, 100, 85, 100)), "two clamps at the front edge: x of the block, x of the finger over the board"),
    clamp=assumed((3.5, 10, 3.6, 0.3), "thickness, depth of the block in front of the board, reach over the board, the block ends this far below the top of the board"),
    clamp_peg=assumed((86.76, 2.54, 2.8, 1.5), "the right clamp has a peg for the board hole: place, width, length. It takes the push of the USB plug"),
    clips=assumed(((35, 55), (115, 135)), "breadboard: springs at both long edges, x from, to. The three lugs at its front edge stay free"),
    spring=assumed((1.4, 10.6, 1.0), "thickness, height of the tooth, how far it reaches over the board. Boards are 8.5 to 10 high"),
    ends=assumed([(-3, -0.4, 8, 20), (-3, -0.4, 36, 48), (166.2, 169, 8, 20), (166.2, 169, 36, 48)], "stops at both short ends of the breadboard"),
)

# ------------------------------------------------------------------ the cover over everything with 220 V. All of it is provisional: the heights are photo estimates
COVER = NS(
    wall=MOUNT.cover_wall,
    areas=assumed([(2.5, 90.5, 88, 290), (2.5, 222.5, 146, 290), (163.5, 222.5, 133, 290)], "three rectangles from above, in the box: transformer, rear half of the Aurelia, detector"),
    free=assumed([(0, 16, 276, 292), (5, 19, 284, 292), (75, 89, 284, 292)], "room for the corner post and for the two ribs of the gland plate"),
    above_tray=assumed(0.6, "gap between its walls and the tray"),
    above_board=assumed(3.4, "gap over the flat parts of the Aurelia"),
    round=assumed((4, 1.5), "radius of its upright corners, outside and inside"),
    higher=assumed([(62, 92, 86, 92, 12.4), (86, 92, 89, 110, 12.4), (121, 148.5, 144, 150, 15)], "wider gaps where the battery, a small disc and two capacitors stand in the way"),
    above_detector=assumed(2.4, "its right wall stands over the signal side of the detector and touches nothing"),
    rim=assumed(9, "stiff edge along the open rear side"),
    towers=assumed([(9.5, 100), (12, 255), (160, 284.5), (159.5, 153.5)], "its four screws, each at the bottom of a tube. The first one sits beside the transformer, so it is a nylon screw"),
    tower=assumed((9, 6.6, 3), "tube: outside, inside, bottom"),
    webs=assumed([(2.5, 9.5, 96.5, 103.5), (157, 162, 146, 153.5)], "join the first and the last tube with the wall beside them"),
    tower_hole=assumed(4.2, "wide, because ABS shrinks more than the tray"),
    block=assumed(6, "height of the blocks on the tray for these screws"),
    block_hole=assumed(8, "7 of the screw go in. 2 of plastic stay below"),
    slots=assumed([(0, 16, 82), (1, 98, 158), (2, 142, 282)], "air slots in its front walls and its right wall: wall, from, to"),
    slot_heights=assumed((48, 68)),
    brim=assumed(6, "wider brim, because ABS lifts at the corners. There is room on the bed"),
)

# ------------------------------------------------------------------ the team's M3 x 10 screws in the whole box
# The team wants this one size for every screw (2 January 2027). src/screw_count.py adds all places up from the sizes above.
SCREWS = NS(
    have=lab(31, "the team counted them on 2 January 2027"),
    bag=lab(50, "pieces in one bag, from its label: M3 10 mm YSB"),
    limit=assumed(75, "the finished box may not need more, so one more bag is enough and some screws are spare"),
    relay=assumed(2, "only at its right edge: the screw terminals cover part of both left holes, so a printed hook holds that edge"),
    clips=assumed(6, "one for each cable clip"),
    cover_nylon=assumed(1, "the screw of the mains cover beside the transformer"),
)

# ------------------------------------------------------------------ test prints of Phase 3
TEST = NS(
    pin_gaps=assumed((0.15, 0.20, 0.25, 0.30), "per side; 1, 2, 3 and 4 dots on the pins"),
    pin_gaps_2=assumed((0.10, 0.05, 0.0), "per side, for the second print: pins 4.8, 4.9 and 5.0 wide, marked 48, 49 and 50. The team finds 1 dot (4.7) not tight enough"),
    half=assumed((30, 34, 50), "one half of the joint: along the wall, into the box, height above the floor"),
    joint_pins=assumed((8, 44), "heights of the two pins in the short test joint"),
    joint_screws=assumed((26,), "height of the screw in its wall post"),
    joint_rib_screw=assumed(23, "screw in the floor rib, from the inside of the wall"),
    insert_holes=assumed((3.8, 4.0, 4.2, 4.4)),
    clip_holes=assumed((2.5, 2.7, 2.9)),
    rail=assumed((66, 44), "tray piece with the rail: length x depth"),
    drill=assumed((3.5, 4.5), "drills for M3 and M4 screws, as first planned. Now the team drills 2.5 for its M3 x 10 screws"),
    drill_edge=assumed((3.5, 5.2), "drill marks from the rail edge, for M3 and M4. The real rails must keep at least these distances"),
    usb_corner=assumed((40, 2, 16), "start of the rail pieces on the Arduino, wall beyond its plate, foot strip behind the wall"),
    plate_1=assumed({"tray_piece": ((58, 66),), "joint_half_a": ((138, 66),), "joint_half_b": ((180, 66),),
                     "pin_1_dot": ((138, 114), (138, 125)), "pin_2_dots": ((158, 114), (158, 125)),
                     "pin_3_dots": ((178, 114), (178, 125)), "pin_4_dots": ((198, 114), (198, 125)), "insert_block": ((58, 120),),
                     "clip_jumper_wires": ((58, 146),), "clip_flat_cable": ((100, 146),), "clip_cable_tie": ((160, 146),)},
                    "front-left corner of every piece on the printer bed"),
    plate_2=assumed({"usb_corner": ((36, 46),), "rear_plate": ((122, 46),), "usb_plate": ((122, 136),), "blank_plate": ((25, 161),)}, "same"),
    plate_3=assumed({"display_front": ((65, 92),), "push_pin_1": ((74, 172), (74, 187), (74, 202), (74, 217)),
                     "push_pin_2": ((104, 172), (104, 187), (104, 202), (104, 217)), "push_pin_3": ((134, 172), (134, 187), (134, 202), (134, 217)),
                     "push_pin_4": ((164, 172), (164, 187), (164, 202), (164, 217))}, "same"),
    plate_second=assumed({"display_front_2": ((126, 181),), "usb_plate_2": ((166, 120),), "blank_rear_2": ((22.5, 18.5),), "beam": ((18, 20.5),),
                          "usb_wall_2": ((7.5, 106),), "joint_half_a_2": ((110.5, 21.5),), "joint_half_a_3": ((38.5, 106),),
                          "pin_48": ((149, 19), (169, 19)), "pin_49": ((149, 30), (169, 30)), "pin_50": ((149, 41), (169, 41)),
                          "clip_flat_cable": ((206, 106),), "clip_jumper_wires": ((89, 219),), "clip_cable_tie": ((84, 242),)},
                         "same, for the second print. The beam lies on the diagonal of the bed"),
    plate_all=assumed({"display_front": ((5, 181),), "blank_plate": ((166, 196),), "usb_plate": ((166, 135),), "usb_corner": ((175.5, 22),),
                       "rear_plate": ((5, 95),), "insert_block": ((93.5, 157),), "tray_piece": ((96, 78),),
                       "clip_cable_tie": ((90, 134),), "clip_jumper_wires": ((131, 131),), "clip_flat_cable": ((92, 61),),
                       "joint_half_a": ((145.5, 20.5),), "joint_half_b": ((187, 20.5),),
                       "pin_1_dot": ((93, 20), (113, 20)), "pin_2_dots": ((93, 30), (113, 30)),
                       "pin_3_dots": ((93, 40), (113, 40)), "pin_4_dots": ((93, 50), (113, 50)),
                       "push_pin_1": ((23, 23), (40, 23), (57, 23), (74, 23)), "push_pin_2": ((23, 40), (40, 40), (57, 40), (74, 40)),
                       "push_pin_3": ((23, 57), (40, 57), (57, 57), (74, 57)), "push_pin_4": ((23, 74), (40, 74), (57, 74), (74, 74))},
                      "the same, with the pieces of all three plates on one"),
    apart=assumed(4, "least space between two pieces on a plate, brims included; our own figure"),
)

# ------------------------------------------------------------------ the prints of the real box, after the two test prints
# Front-left corner of every piece on the printer bed. The numbers go on after the second print.
PRINTS = NS(
    print_3=assumed({"box_front_left": ((3, 170.5),), "box_front_right": ((3, 79),), "strap": ((22.5, 17), (22.5, 45.5), (119.5, 17)), "strap_square": ((71, 17),),
                     "foot_corner": ((175, 17), (199.5, 17), (224, 17), (175, 41.5)), "foot_middle": ((199.5, 41.5), (224, 41.5)),
                     "pin_48": ((4, 33), (4, 42), (4, 51), (4, 60), (71, 65.5), (89.5, 65.5)),
                     "pin_49": ((119.5, 45.5), (119.5, 54.5), (119.5, 63.5), (138, 45.5), (138, 54.5), (138, 63.5)),
                     "pin_50": ((156.5, 45.5), (156.5, 55), (156.5, 64.5), (175, 66), (193.5, 66), (212, 66))}, "both front sections, straps, feet and pins"),
    print_4=assumed({"box_rear_left": ((3, 33),)}),
    print_5=assumed({"box_rear_right": ((3, 33),)}),
    print_6=assumed({"lid_front_left": ((3, 170.5),), "lid_front_right": ((3, 79.5),), "blank_right": ((150, 16.5),),
                     "tray_leg": ((22.5, 17), (41.0, 17), (59.5, 17), (78.0, 17), (22.5, 35.5), (41.0, 35.5), (59.5, 35.5), (78.0, 35.5), (22.5, 54), (41.0, 54), (59.5, 54), (78.0, 54)),
                     "clamp_left": ((97, 17), (111, 17)), "clamp_right": ((97, 35.5), (116.5, 35.5))},
                    "both front parts of the lid and the blank plate for the right wall. The legs (one spare) and the clamps (two spares) belong to version 2"),
    print_7=assumed({"lid_rear_left": ((3, 33),)}),
    print_8=assumed({"lid_rear_right": ((3, 33),)}),
    print_9=assumed({"tray_right": ((4, 20),)}, "its cut corner lies around the blocked corner of the bed"),
    print_10=assumed({"tray_left": ((5, 20),)}, "the same"),
    print_11a=assumed({"mains_cover": ((25, 27),)}, "beside the blocked corner, in the middle of the bed"),
    print_11b=assumed({"gland_plate": ((88, 88),)}, "it doesn't fit beside the cover"),
)

# ------------------------------------------------------------------ how the real parts look. Only for pictures: nothing is printed from these numbers
# Read from the photos of the paper check. Places are where the photo shows the top of a part, heights count from the top of the board.
# box: x from, to, y from, to, height.  open: the same, a plug without its lid.  disc, rod, drum: the same, an upright disc, a long and a short lying round part.
# can: x, y, radius, height.  fin: a thin wall from x, y to x, y, height.  pins: first x, last x, first y, last y, how many in x and y, height.
# wire: its points. The second word is the colour of the sides; everything that looks up carries the photo.
LOOK = NS(
    margin=assumed(8, "a straightened photo shows this much more on every side of the board"),
    camera=NS(aurelia=photo((72, 83, 350), "where the phone was: x, y, height above the board. Tall parts look larger and lean away from this point"),
              detector=photo((28, 75, 350), "the same"), relay=photo((88, 35, 325), "the same"), arduino=photo((55, 27, 350), "the same"),
              breadboard=photo((82, 28, 350), "the same"), display=photo((50, 23, 300), "the same")),
    aurelia=photo({
        "box black": [(-3.2, 45.2, 33.5, 91.7, 40), (5.2, 39.7, 9, 18.5, 9), (10.3, 31.3, -1.2, 8.6, 9), (126, 133.6, 77, 89.8, 12), (92.5, 109.2, 63.5, 66, 8.5),
                      (53.7, 60, 46.5, 54, 3), (90.4, 104.5, 42.3, 56, 1.6), (73.3, 83, 77, 82, 1.8), (84.3, 94, 77, 82, 1.8), (95.4, 105.2, 77, 82, 1.8),
                      (73.3, 83.1, 69.3, 73.5, 1.8), (86.4, 96.2, 69.3, 73.5, 1.8), (116.4, 125, 67, 71.5, 1.8), (21.2, 25.3, 24.5, 33.5, 1.8)],
        "box relay": [(15.5, 25.6, 105, 134.9, 17), (26.6, 36.8, 105, 134.7, 17), (38.2, 48.2, 105, 134.7, 17), (49.9, 59.9, 104.7, 134.5, 17), (60.9, 73.9, 105.9, 135.6, 24),
                      (75.2, 82.1, 111.9, 133.5, 13), (83.2, 90.2, 111.7, 133.4, 13), (91.1, 98, 111.8, 133.4, 13), (106.5, 113.4, 111.2, 132, 13), (126.2, 136.4, 105.2, 135.4, 17)],
        "box slate": [(60.9, 77.4, 137.6, 141.5, 11), (16.3, 20.9, 146.5, 163.5, 11)],
        "box metal": [(103.5, 113, 105.5, 111, 16), (110, 121.5, 99, 105.3, 16), (80.3, 91, 92, 96, 18)],
        "box green": [(-1.6, 24.5, 135.2, 145.3, 14), (0.1, 10, 100, 125, 14), (21.8, 47.5, 92.8, 102.2, 14)],
        "open green": [(22.7, 40.8, 155.2, 164.5, 12), (45.9, 109, 155.2, 164.6, 12), (50.9, 130.3, 6.2, 15, 12)],
        "disc blue": [(26.9, 32.5, 134.8, 148.6, 16), (34.8, 39.8, 135.2, 149.9, 16), (40.9, 46.8, 135, 150.3, 16), (50.1, 55.1, 134.9, 149.3, 16), (80.5, 85, 134.5, 149.7, 16),
                      (87.8, 93.5, 134.4, 149.6, 16), (94.7, 99.8, 134.2, 149.3, 16), (106.4, 111.8, 134.8, 150.4, 16), (120, 126, 135.7, 150.9, 16), (-1.6, 13.4, 93, 99.3, 16)],
        "rod blue": [(11.6, 16, 146.3, 158.8, 6), (62.5, 74.6, 141.7, 144.9, 5)],
        "drum black": [(52, 64.5, 76.5, 101.8, 16)],
        "can yellow": [(59.8, 64, 8.9, 28), (128.5, 97.6, 5.2, 16)],
        "can black": [(59.8, 34, 11.6, 4)],
        "can silver": [(59.8, 33.6, 10, 6), (81.3, 55.3, 2.6, 5.5), (113.4, 55.5, 2.6, 5.5), (125.5, 58.2, 2.6, 5.5), (113.8, 44, 2.6, 5.5)],
        "can purple": [(114.8, 87.6, 2.4, 12), (121.1, 88.2, 2.4, 12)],
        "fin black": [(73.5, 97.8, 98, 97.8, 24), (73.5, 97.8, 68, 104.2, 24), (73.5, 97.8, 72.6, 104.5, 24), (73.5, 97.8, 76.7, 104.5, 24), (73.5, 97.8, 67.8, 101, 24),
                      (73.5, 97.8, 67.8, 94, 24), (73.5, 97.8, 68, 91.2, 24), (73.5, 97.8, 72, 91.2, 24), (73.5, 97.8, 76.8, 91.3, 24), (98, 97.8, 96.7, 104.6, 24),
                      (98, 97.8, 101.8, 104.6, 24), (98, 97.8, 106.5, 104.5, 24), (98, 97.8, 106.8, 101, 24), (98, 97.8, 106.4, 94.1, 24), (98, 97.8, 106.4, 91, 24),
                      (98, 97.8, 101.2, 91, 24), (98, 97.8, 97, 91, 24)],
        "wire black": [[(10, 127, 3), (14, 124, 16), (24.5, 117, 20), (37, 106, 20), (44, 97.5, 18), (48, 88, 12), (50, 76, 2)],
                       [(9, 121, 3), (13, 119, 15), (23, 113.5, 20), (35, 103.5, 19.5), (43, 96, 17)]],
    }, "heights to about 3"),
    detector=photo({
        "box black": [(49.5, 52.4, 58.5, 80, 6)],
        "box yellow": [(52.9, 55.7, 54.6, 86, 2.5)],
        "pins gold": [(54.3, 54.3, 56.3, 84.2, 1, 12, 8.5)],
    }, "heights to about 2"),
    relay=photo({
        "box navy": [(1.1, 33, 2.5, 8.6, 11), (35, 66.8, 2.5, 8.6, 11), (69.6, 101.4, 2.5, 8.6, 11), (104.2, 135.9, 2.5, 8.6, 11), (171.2, 179.3, 47.2, 58.2, 11),
                     (1.1, 33, 72.7, 78.7, 11), (35, 66.8, 72.7, 78.7, 11), (69.6, 101.4, 72.7, 78.7, 11), (104.2, 135.9, 72.7, 78.7, 11)],
        "box black": [(140.7, 147.1, 6.2, 29.3, 3.5), (140.7, 147.1, 36.5, 59.5, 3.5), (171.7, 178, 15.5, 40.8, 2.5),
                      (151.4, 157.6, 6, 10, 3.5), (151.4, 157.6, 12.1, 16.1, 3.5), (151.4, 157.6, 18.5, 22.5, 3.5), (151.4, 157.6, 24.9, 28.9, 3.5),
                      (151.4, 157.6, 36.2, 40.2, 3.5), (151.4, 157.6, 42.4, 46.4, 3.5), (151.4, 157.6, 48.6, 52.6, 3.5), (151.4, 157.6, 55, 59, 3.5),
                      (161.7, 168, 6, 10, 3.5), (161.7, 168, 12.1, 16.1, 3.5), (161.7, 168, 18.5, 22.5, 3.5), (161.7, 168, 24.9, 28.9, 3.5),
                      (161.7, 168, 36.2, 40.2, 3.5), (161.7, 168, 42.4, 46.4, 3.5), (161.7, 168, 48.6, 52.6, 3.5), (161.7, 168, 55, 59, 3.5)],
        "box metal": [(154.8, 165, 60.6, 66.8, 4)],
        "pins gold": [(174.2, 176.7, 16.8, 39.6, 2, 10, 8.5)],
    }, "heights to about 2"),
    arduino=photo({
        "box black": [(1, 6.1, 0.9, 48.5, 8.5), (9.1, 27.9, 50.7, 53.3, 8.5), (30.2, 52.2, 50.7, 53.3, 8.5), (54.5, 75.1, 50.7, 53.3, 8.5), (11.9, 33.2, 0.9, 3.5, 8.5),
                      (35.4, 56.6, 0.9, 3.5, 8.5), (58.6, 84.8, 0.9, 3.5, 8.5), (90.2, 104.3, 41.2, 51.2, 11), (44.1, 58.2, 18, 32.1, 1.6), (33.9, 39.7, 21.5, 29.4, 2.5),
                      (80.2, 87.2, 4.5, 9.3, 2.5), (80, 85.2, 15.7, 20.9, 1)],
        "box metal": [(92.9, 110, 9, 21.5, 11), (78, 89, 25, 29.8, 3.5), (24, 30.4, 22, 28.8, 2.5)],
        "can silver": [(76.4, 44.9, 3.2, 5.8), (83.7, 44.9, 3.2, 5.8)],
        "pins gold": [(35.5, 38, 22.8, 27.9, 2, 3, 8.5), (81.2, 86.3, 5.7, 8.2, 3, 2, 8.5)],
    }, "heights to about 1"),
    repeat=photo({
        "detector": [(8, 0, 16.45), {"box green": [(3.7, 12.5, 8.8, 19.6, 10)], "box black": [(40, 46.2, 13, 17.2, 3.5), (21.6, 25.1, 12.3, 16.7, 2.5)], "can black": [(34.6, 16.1, 3.2, 11)],
                                     "can lamp": [(37.3, 10, 2.5, 8)], "rod resistor": [(16.5, 31.3, 5.8, 10.4, 5.5)]}],
        "relay": [(8, 17, 0), {"box sky": [(-3.8, 12.7, 9.9, 29.9, 16), (-3.8, 12.7, 51, 71.2, 16)]}],
    }, "parts that repeat: how often, the real step in x and in y, and the first one"),
)

# ------------------------------------------------------------------ rules and printer
RULE = NS(
    lid_free=assumed(10, "least space between the tallest part and the lid"),
    beside_screws=assumed(20, "free beside each row of screw terminals"),
    mains=assumed(8, "mains metal to low voltage or to anything we can touch; our own figure"),
)
PRINTER = NS(
    bed=datasheet((256, 256, 250), "Bambu Studio 02.06.01.55 and 02.09.02.65, X1 Carbon profile"),
    blocked=datasheet((18, 28), "front-left corner of the bed, same profile"),
    brim=assumed(3, "largest brim on a 250 long part"),
)


# ------------------------------------------------------------------ list and check
def table(path=__file__):
    """Return (rows, problems). A row is (name, value, source, note)."""
    import ast
    sources = {"lab": "lab", "paper": "paper check", "datasheet": "datasheet", "photo": "photo estimate", "assumed": "assumed"}
    tree = ast.parse(open(path, encoding="utf-8").read())
    rows, problems = [], []

    def visit(name, node):
        call = node.func.id if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) else None
        if call in sources:
            note = ast.literal_eval(node.args[1]) if len(node.args) > 1 else ""
            rows.append((name, ast.literal_eval(node.args[0]), sources[call], note))
        elif call == "NS":
            for k in node.keywords:
                visit(f"{name}.{k.arg}", k.value)
        elif any(isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) for n in ast.walk(node)):
            problems.append(f"{name} (line {node.lineno}) has a number without a source")

    for node in tree.body:
        if isinstance(node, ast.Assign):
            visit(node.targets[0].id, node.value)
    return rows, problems


if __name__ == "__main__":
    rows, problems = table()
    for name, value, source, note in rows:
        print(f"{name:28} {source:15} {value}  {'- ' + note if note else ''}")
    print(f"\n{len(rows)} entries:", ", ".join(f"{sum(r[2] == s for r in rows)} {s}" for s in
          ("lab", "paper check", "datasheet", "photo estimate", "assumed")))
    print("\n".join(problems) or "Every number has a source.")
    raise SystemExit(bool(problems))
