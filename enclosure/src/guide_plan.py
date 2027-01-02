"""The interactive assembly guide as data: every step for two real hands, with its parts, screws, tools, warnings and checks. No Blender and no CAD in here.

It uses the parts, the places and the movements of film_plan.py, but in an order that was reviewed for a person at a table (see CHANGES). It replaces the
assembly scenes of film_plan.py in memory, so the movement checks of film_moves.py run on exactly the steps of the guide (guide_check.py).

guide_export.py brings the 3D models and this plan into the app, guide_build.py makes the one file that opens with a double click.
"""
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L
import film_plan as F
from film_plan import (BEAM, BEAM_NUTS, BEAM_SCREWS, BOARD_SCREWS, CARD_SCREWS, CLAMPS, CLAMP_SCREWS, CORNER_FEET, CORNER_NUTS, COVER_SCREWS, DISPLAY_UNIT, EVERYTHING, FLOOR_SCREWS,
                       FRONT_LEFT, FRONT_RIGHT, GLAND_UNIT, HALF_LID, JOINT_NUTS, JOINT_SCREWS, LEGS, LID_SCREWS, NYLON, PINS, PLATE_SCREWS, PUSH_PINS, REAR_LEFT, REAR_RIGHT, SEAM_NUTS,
                       SEAM_SCREWS, SIDES, STRAPS, TILT, TRAY_SCREWS, WALLS, At, Cam, Move, Scene, some)

p = L.p
OUT = Path(__file__).resolve().parents[1] / "out/07_assembly_guide"


# ------------------------------------------------------------------ what an instruction and a step are
@dataclass
class Do:
    """One instruction. The times of its moves count from its own start."""
    text: str
    moves: list = field(default_factory=list)
    cam: tuple = None                       # (aim, angle, up, far): the best place to look from. None: like before
    blue: tuple = ()                        # where it goes: pieces of holders.py, zones (ZONES) or parts
    show: tuple = ()                        # helper shapes that are seen during this instruction: "posts", "drill"
    tool: str = ""                          # drawn in the picture: "driver" for the screws, "drill"
    stay: float = 3.0                       # seconds when nothing moves
    kind: str = "do"                        # do, wire (a cable: not in the 3D model), look (only the names of plugs), check
    at: float = 0.0                         # both are filled in by scene()
    end: float = 0.0


@dataclass
class Step:
    key: str
    phase: str
    title: str
    shows: list
    do: list
    way_up: str                             # correct orientation
    tools: list
    warn: list = field(default_factory=list)
    check: list = field(default_factory=list)
    hold: list = field(default_factory=list)
    floor: float = -11.0                    # height of the table
    why: str = ""                           # why it stands here in the order
    film: str = ""                          # its scene in the storyboard
    wires: list = field(default_factory=list)          # (from, to, what for), from the wiring map
    ask: list = field(default_factory=list)            # numbers of ASK that matter here
    label: str = "box"                      # the group that carries the word FRONT
    also: list = field(default_factory=list)           # things to take that are not in the 3D model
    words: dict = None                      # its own words in place of FRONT, REAR, LEFT, RIGHT: {word: (axis 0 to 2, side -1 or 1)}
    lit: bool = False


PHASES = {"A": "Prepare", "B": "Walls and floor", "C": "Three wall plates", "D": "Left tray, 220 V side", "E": "Right tray, 5 V side", "F": "Into the box", "G": "Close the box"}
# one name for each tool, so that the app can list all tools of the build with their steps
DRIVER, CUTTER, DRILL = "Cross-head screwdriver PH1, shaft at least 80 long", "Side cutters and a knife", "Drill with a 2.5 bit"
HAND, SPANNERS, TAPE, SMALL = "Your hands", "Two spanners for the cable gland", "Adhesive tape", "Small screwdriver for the screw terminals"
CLOTH, WOOD, GLASSES, TIES, SHRINK, LAPTOP, USB_CABLE = "Soft cloth", "Flat piece of wood", "Safety glasses", "Cable ties", "Heat-shrink tube", "Laptop", "USB cable"
PERSON = "A qualified person for 220 V"

ONE, GAP = 1.3, 0.75                                                      # seconds for one screw, and until the next one starts
PAUSE = 0.7                                                               # seconds between two instructions


def drive(key, screws, way, needs, **more):
    """Screws go in one after the other, slowly enough to see each one."""
    return Move(key, "", screws, [way], 0.0, ONE, GAP, needs, 4, 0.0, **more)


def put(key, parts, way, take=2.4, needs=None, at=0.0, gap=0.0, early=0, **more):
    """early: the part is seen so many instructions before its own one. It waits at the start of its way, like a tray that gets its legs first."""
    way = way if isinstance(way, list) else [way]
    move = Move(key, "", parts, way + [(0, 0, 0)] if more.get("out") else way, at, take, gap, needs or {}, appear=at, **more)
    move.early = early
    return move


# ------------------------------------------------------------------ places of connectors on the boards, in the box. From the paper check and the photos in params.py
def on_board(board, area, high):
    (x, y), (a, b, c, d) = getattr(p.PLACE, board)[:2], area
    return [round(v, 1) for v in (x + a, y + c, L.heights(p.PLACE)[2], x + b, y + d, L.heights(p.PLACE)[2] + high)]


def on_card(area, deep):
    (x0, z1), (x1, z0) = L.on_front(p.PLACE, area[0], area[2]), L.on_front(p.PLACE, area[1], area[3])
    back = p.FRONT.stand - p.BOX.wall + p.MOUNT.board
    return [round(v, 1) for v in (x0, back, z0, x1, back + deep, z1)]


A, D, R, B = p.AURELIA.blocks, p.DETECTOR.blocks, p.RELAY.blocks, p.ARDUINO
ZONES = {                                                                 # name: (part that carries it, box x0 y0 z0 x1 y1 z1, words)
    "power input": ("Aurelia board", on_board("aurelia", A.power_input[:4], A.power_input[4]), "Power Input"),
    "outputs": ("Aurelia board", on_board("aurelia", A.outputs[:4], A.outputs[4]), "Outputs 12 to 1"),
    "inputs": ("Aurelia board", on_board("aurelia", A.inputs[:4], A.inputs[4]), "Inputs 13 to 27"),
    "btn20": ("Aurelia board", on_board("aurelia", A.btn20[:4], 12), "BTN20, 20 pins"),
    "small header": ("Aurelia board", on_board("aurelia", A.small_header[:4], 12), "Small header"),
    "detector screws": ("AC detector", on_board("detector", D.screws[:4], D.screws[4]), "L and N screws, 220 V"),
    "detector pins": ("AC detector", on_board("detector", D.header[:4], 9), "Signal pins"),
    "relay pins": ("Relay board", on_board("relay", R.header[:4], 9), "Pins IN1 to IN16"),
    "relay supply": ("Relay board", on_board("relay", R.supply[:4], R.supply[4]), "5 V screws"),
    "relay screws front": ("Relay board", on_board("relay", p.RELAY.detail[2][:4], 12), "Relays 1 to 8"),
    "relay screws rear": ("Relay board", on_board("relay", p.RELAY.detail[3][:4], 12), "Relays 9 to 16"),
    "arduino front pins": ("Arduino Mega", on_board("arduino", B.solder[0], 8.5), "Pins 0 to 21 and GND"),
    "arduino left pins": ("Arduino Mega", on_board("arduino", B.solder[2], 8.5), "Pins 22 to 53"),
    "card right pins": ("display card", on_card(p.DISPLAY.pins_right, 10), "20 pins"),
    "card left pins": ("display card", on_card(p.DISPLAY.pins_left, 10), "6 pins"),
    "jack place": ("USB plate", [p.PLACE.jack[0], p.PLACE.jack[1], p.JACK.height - p.JACK.block[2] / 2, p.PLACE.jack[0] + p.JACK.block[0], p.PLACE.jack[1] + p.JACK.block[1], p.JACK.height + p.JACK.block[2] / 2],
                   "Place for the 5 V jack"),
}
for _side, _tray in (("left", "left tray"), ("right", "right tray")):    # the blocks on the trays that can take a cable clip
    _h, _z = p.MOUNTS.clip_block / 2, L.heights(p.PLACE)[0]
    for _i, (_x, _y) in enumerate(getattr(p.MOUNTS, f"clips_{_side}")):
        ZONES[f"clip {_side} {_i + 1}"] = (_tray, [_x - _h, _y - _h, _z, _x + _h, _y + _h, _z + p.CLIP.boss + 0.3], f"Clip place {_side[0].upper()}{_i + 1}")
CLIP_PLACES = tuple(k for k in ZONES if k.startswith("clip "))

# ------------------------------------------------------------------ wires, copied from docs/aurelia-hil/20_current_wiring_map.md: Group 1 and hot water. guide_check.py compares them with that file
WIRES_LEFT = [("Outputs 7", "Detector L1", "Hot-water valve"), ("Outputs 6", "Detector L2", "Refill valve"), ("Outputs 5", "Detector L3", "Pump"), ("Outputs 10", "Detector L4", "Heater Enable"),
              ("Outputs 1", "Detector L5", "Group 1 valve"), ("Machine Neutral (N)", "Detector N1 to N5", "Neutral, never to a GND. In the drawing it comes from the middle screw of Power Input: not confirmed")]
WIRES_RIGHT = [("Arduino D3", "Relay IN1", "Temperature hot"), ("Arduino D2", "Relay IN2", "Temperature cold"), ("Arduino D4", "Relay IN3", "Water level"), ("Arduino D30", "Relay IN4", "Button 1"),
               ("Arduino D31", "Relay IN5", "Button 2"), ("Arduino D32", "Relay IN6", "Button 3"), ("Arduino D33", "Relay IN7", "Button 4"), ("Arduino D34", "Relay IN8", "Button 5"), ("Arduino D40", "Relay IN14", "Hot water"),
               ("Arduino GND", "Relay header GND", "Common ground"), ("Arduino D5", "resistor, LCA710 pin 1", "Flow pulses"), ("Arduino GND", "LCA710 pin 2", "Flow pulses")]
WIRES_BETWEEN = [("Detector SO1", "Arduino D25", "Hot-water valve"), ("Detector SO2", "Arduino D24", "Refill valve"), ("Detector SO3", "Arduino D26", "Pump"), ("Detector SO4", "Arduino D27", "Heater Enable"),
                 ("Detector SO5", "Arduino D22", "Group 1 valve"), ("Detector left GND", "Arduino GND", "Common ground"),
                 ("Inputs 18", "Relay COM1 and COM2", "Temperature"), ("Relay NO1, 5 kOhm", "Inputs 15", "Temperature hot"), ("Relay NO2, 150 kOhm", "Inputs 15", "Temperature cold"),
                 ("Inputs 13", "Relay COM3", "Water level"), ("Relay NO3", "Inputs 14", "Water level"), ("LCA710 pin 6", "Inputs 26", "Flow pulses"), ("LCA710 pin 4", "Inputs 25", "Flow pulses"),
                 *[(f"Relay {c}", f"BTN20 pin {q}", w) for c, q, w in (("COM4", 1, "Button 1"), ("NO4", 5, "Button 1"), ("COM5", 12, "Button 2"), ("NO5", 5, "Button 2"), ("COM6", 3, "Button 3"), ("NO6", 5, "Button 3"),
                   ("COM7", 2, "Button 4"), ("NO7", 5, "Button 4"), ("COM8", 1, "Button 5"), ("NO8", 7, "Button 5"), ("COM14", 13, "Hot water"), ("NO14", 17, "Hot water"))],
                 ("Main board BTN20", "Display card, 20 pins", "Flat cable. Pin side still to confirm"), ("Main board small header", "Display card, 6 pins", "Flat cable. Pin side still to confirm"),
                 ("5 V supply +", "Relay VCC screw", "Never to the Arduino 5V pin"), ("5 V supply 0 V", "Relay GND screw", "5 V supply"), ("5 V supply +", "Detector right VCC", "Never to the Arduino 5V pin"), ("5 V supply 0 V", "Detector right GND", "5 V supply")]

def plug(terminal):
    """Name of a terminal -> the place in ZONES, or the part, where its wire ends."""
    a = terminal
    number = int("".join(c for c in a.split(",")[0].split(" and ")[0].split()[-1] if c.isdigit()) or 0)
    if a.startswith("Arduino"):
        return "arduino left pins" if 22 <= number <= 53 else "arduino front pins"
    if a.startswith(("Relay IN", "Relay header")):
        return "relay pins"
    if a.startswith(("Relay VCC", "Relay GND")):
        return "relay supply"
    if a.startswith("Relay"):
        return "relay screws front" if number <= 8 else "relay screws rear"
    first = {"Outputs": "outputs", "Machine Neutral": "power input", "Detector L": "detector screws", "Detector N": "detector screws", "Detector": "detector pins", "Inputs": "inputs", "BTN20": "card right pins",
             "resistor": "Breadboard", "LCA710": "Breadboard", "Main board BTN20": "btn20", "Main board small": "small header", "Display card, 20": "card right pins", "Display card, 6": "card left pins", "5 V supply": "jack place"}
    return next(z for k, z in first.items() if a.startswith(k))


WIRE = {w: f"W{i + 1}" for i, w in enumerate((a, b) for q in (WIRES_LEFT, WIRES_RIGHT, WIRES_BETWEEN) for a, b, _ in q)}              # (from, to) -> its number

# ------------------------------------------------------------------ the steps
S_BOX = [f"box {s}" for s in SIDES]
APART = [(FRONT_RIGHT, At((90, 0, 0))), (REAR_LEFT, At((0, 90, 0))), (REAR_RIGHT, At((90, 90, 0)))]
WALL_BOX = F.WALL_BOX
NO_LID_NUTS = [n for s in ("left", "right") for n in CORNER_NUTS[s]]
bare = lambda names: [n for n in names if n not in NO_LID_NUTS]            # the nuts for the lid come much later than in the film
LEFT_HALF, RIGHT_HALF = bare(F.LEFT_HALF), bare(F.RIGHT_HALF)
BOX4 = bare(WALL_BOX)
SHELL = bare(F.SHELL)
LEFT1 = ["left tray", *LEGS["left"], "Aurelia board", *BOARD_SCREWS["aurelia"]]
LEFT2 = F.LEFT_TRAY
RIGHT1 = ["right tray", *LEGS["right"], "Relay board", *BOARD_SCREWS["relay"]]
RIGHT2 = [*RIGHT1, "Arduino Mega", *CLAMPS, *CLAMP_SCREWS]
RIGHT3 = F.RIGHT_TRAY
IN_LEFT = SHELL + LEFT2 + TRAY_SCREWS["left"]
IN_BOTH = IN_LEFT + RIGHT3 + TRAY_SCREWS["right"]
WITH_MAINS = [*IN_BOTH, "mains cable"]
WITH_COVER = [*WITH_MAINS, "mains cover", *COVER_SCREWS]
WITH_BEAM = [*WITH_COVER, *NO_LID_NUTS, *BEAM, *BEAM_SCREWS]
LID_PARTS = HALF_LID["left"] + HALF_LID["right"]
CLOSED = [*WITH_BEAM, *LID_PARTS, *LID_SCREWS["left"], *LID_SCREWS["right"]]
USB = ["USB plug", "USB cable"]
OVER = [At((0, 0, -12), (180, 0, 0)), At((0, 0, 150), (90, 0, 0))]         # a tray without boards: first upside down on the table, then turned over

WAIT_PLATE = (0, 190, 120)                                                  # the red plate waits behind the box, higher than its walls
SIX = ["Aurelia board", "AC detector", "Relay board", "Arduino Mega", "Breadboard", "display card"]
PLUGS = tuple(z for z in ZONES if z != "jack place" and not z.startswith("clip "))
STEPS = [
    # ---------------------------------------------------------------- A
    Step("photos", "A", "Photos and numbers for your wires", SIX, [
        Do("Pull the wall plug first. Then take away the 5 V supply and the USB cable.", kind="check", stay=2.5, cam=((246, 140, 20), -6, 58, 930)),
        Do("Take one sharp photo of every row of plugs and screws, straight from above. Also of the rear side of the display card.", blue=PLUGS, kind="look", stay=4.0),
        Do("Put tape on both ends of every wire and write its number on it, from the list in this step: W1, W2 and so on. A wire that is not in the list gets X1, X2 and so on.", blue=(*PLUGS, "Breadboard", "jack place"), kind="wire", stay=3.5),
        Do("Now take the wires off and lift the boards out of your old setup.", kind="check", stay=2.5)],
        "Nothing to turn. The picture shows every board where it will be in the box, so you can find its plugs.", ["Phone", TAPE, "Pen", SMALL],
        ["Your bench does not work from here until the box is finished. So start only when all printed parts and screws are on your table.", "Touch no wire while the wall plug is in.", "Hold every board at its edges, and touch metal first, so you carry no static charge."],
        ["Every wire has its number at both ends.", "A photo shows each plug with its wires, also behind the display card."],
        floor=29, why="Your bench works now. With numbers and photos, you can connect every wire again in the same way.", ask=["photo wires", "under", "mains"], label="all", wires=[*WIRES_LEFT, *WIRES_RIGHT, *WIRES_BETWEEN]),

    Step("clean", "A", "Clean the printed parts", S_BOX, [
        Do("Break off the thin border (brim) around every print. Lay all parts out and compare them with the page Parts.", cam=((290, 190, 40), -18, 38, 1560)),
        Do("Cut the thin posts out of the three openings: 4 in P01, 2 in P03, 2 in P04. They only helped the printer.", cam=((290, 190, 40), -26, 24, 1480), show=("posts",), stay=4.0),
        Do("Push one M3 nut into a pocket of P01 and one pin into its hole. Both must go in by hand.", cam=((236, 30, 46), 222, 24, 360), blue=(SEAM_NUTS["front"][1], PINS["front"][0]))],
        "Nothing to turn yet. Put the big parts on the table like in the picture, with the floor down.", [CUTTER, GLASSES],
        ["Cut away from your fingers, and wear safety glasses. The posts can jump."],
        ["No post and no hanging thread is left in the three openings.", "A nut and a pin go in by hand. If not, stop and tell us before you build."],
        hold=APART, why="With clean parts, everything after this fits at the first try.", ask=["nuts"]),

    Step("drill", "A", "Drill the ten holes for the boards", ["left tray", "right tray", "Aurelia board", "AC detector", "Relay board"], [
        Do("Lay both trays flat on a piece of wood. Their legs are not in yet.", cam=((246, 148, 20), -14, 44, 1180)),
        Do("Lay each board into its corner. Mark the middle of ten holes with a pencil: 4 main board, 4 AC detector (only the 4 on the left side), 2 relay board (only the right side).", [
            put("drill board", ["Aurelia board", "AC detector"], (0, 0, 90), 2.0), put("drill relay", ["Relay board"], [(3, 0, 92), (3, 0, 0)], 2.4)],
           blue=("aurelia stop", "detector stop", "relay stop"), cam=((246, 148, 24), -10, 52, 1060)),
        Do("Take the boards away again. Chips and the drill would damage them.", [
            put("drill away", ["Aurelia board", "AC detector"], (0, 0, 120), 1.8, out=True), put("drill away relay", ["Relay board"], [(3, 0, 120), (3, 0, 0)], 2.2, out=True)]),
        Do("Put tape on the drill at 10 mm. Drill every mark slowly: 2.5 wide, 10 deep, never deeper than 15.", cam=((246, 148, 24), -8, 48, 980), show=("holes",), tool="drill", stay=8.0),
        Do("Turn one metal M3 screw into each hole and take it out again. It cuts the thread for the soft nylon screws. Then blow all chips away.", show=("holes",), stay=3.5)],
        "The trays lie as in the box: long rails up, corner stops at the front.", [DRILL, "Pencil", TAPE, WOOD, GLASSES, DRIVER, "One metal M3 × 10 screw"],
        ["Two holes of the AC detector are close to the edge of their block: the two at the rear, D7 and D8. Drill these very slowly.", "Never drill with a board on the tray."],
        ["A metal screw gets tight in each of the ten holes.", "No block has a crack or a white line."],
        floor=12, film="", why="Drilling in the finished box would throw chips onto the boards, and the legs would be in the way.", ask=["drill", "under", "heads"]),

    # ---------------------------------------------------------------- B
    Step("joint", "B", "Nuts and pins for the walls", [*FRONT_LEFT[:-1], *REAR_LEFT[:-1], *FRONT_RIGHT[:-1], "box rear right"], [
        Do("P01: push six nuts in, three beside the front wall and three beside the left wall.", [
            put("nuts", SEAM_NUTS["front"], (-34, 0, 0), 1.0, gap=0.6), put("nuts side", SEAM_NUTS["left"], (0, -34, 0), 1.0, at=2.4, gap=0.6)], cam=((136, 34, 46), 196, 40, 600)),
        Do("P01: push four pins in, of the size that fits best: 48, 49 or 50. Half of each pin stays outside.", [
            put("pins", PINS["front"], (36, 0, 0), 1.0, gap=0.6), put("pins side", PINS["left"], (0, 36, 0), 1.0, at=1.3, gap=0.6)], cam=((136, 46, 46), 142, 34, 620)),
        Do("P02: push three nuts and two pins in, at the end of its right wall.", [
            put("nuts right", SEAM_NUTS["right"], (0, -34, 0), 1.0, gap=0.6), put("pins right", PINS["right"], (0, 36, 0), 1.0, at=2.4, gap=0.6)], cam=((560, 66, 46), 212, 32, 360)),
        Do("P03: push three nuts and two pins in, at the end of its rear wall.", [
            put("nuts rear", SEAM_NUTS["rear"], (-34, 0, 0), 1.0, gap=0.6), put("pins rear", PINS["rear"], (36, 0, 0), 1.0, at=2.4, gap=0.6)], cam=((232, 372, 46), 20, 32, 360))],
        "Floor down. The nut slides in from the side that does not touch the next part. One flat side of the nut looks up.", [HAND, TAPE],
        ["Nuts can fall out while you turn a part. A small piece of tape over the pocket holds them."],
        ["12 nuts and 8 pins are in. P04 gets none.", "You see the thread of the nut when you look through the screw hole."],
        hold=APART, film="joint", why="Later the nuts sit between two walls, and nobody can reach them.", ask=["nuts", "pins"]),

    Step("left side", "B", "Join the left side", LEFT_HALF, [
        Do("Push the rear part P03 onto the two pins of P01 until the gap is closed.", [put("left side", [*bare(REAR_LEFT)], (0, 90, 0), 2.6,
                                                                                         {"nuts side": "~easier on the table", "pins side": "!they stand inside both parts"})], cam=((120, 150, 40), 34, 40, 980)),
        Do("Turn in three screws from the rear part. They end in the three nuts. First turn all three in, then tighten them.", [drive("screws left", SEAM_SCREWS["left"], (0, 48, 0), {"left side": "=they hold both parts"})],
           tool="driver", cam=((16, 92, 46), 118, 26, 400))],
        "Both parts stand on their floor. The open side looks to the right.", [DRIVER],
        ["Stop when the head touches. The plastic behind it is only 5 thick."],
        ["The outside is smooth at the seam: your finger nail does not catch.", "No gap is open at the floor."],
        film="sides", why="Each side becomes one stiff piece first."),

    Step("right side", "B", "Join the right side", RIGHT_HALF, [
        Do("Push the rear part P04 onto the two pins of P02.", [put("right side", [*bare(REAR_RIGHT)], (0, 90, 0), 2.6,
                                                                     {"nuts right": "~easier on the table", "pins right": "!they stand inside both parts"})], cam=((372, 150, 40), -34, 40, 980)),
        Do("Turn in three screws from the rear part.", [drive("screws right", SEAM_SCREWS["right"], (0, 48, 0), {"right side": "=they hold both parts"})], tool="driver", cam=((476, 92, 46), -118, 26, 400))],
        "Both parts stand on their floor. The open side looks to the left.", [DRIVER],
        ["Stop when the head touches."], ["The outside is smooth at the seam.", "No gap is open at the floor."], film="sides", why="The same work as at the left side."),

    Step("halves", "B", "Join left and right", BOX4, [
        Do("Push the right half onto the four pins of the left half.", [put("halves", RIGHT_HALF, (90, 0, 0), 2.6, {"screws left": "~each side is one piece first", "screws right": "~each side is one piece first",
                                                                                                                     "nuts": "~easier on the table", "nuts rear": "~easier on the table", "pins": "!they stand inside both halves",
                                                                                                                     "pins rear": "!they stand inside both halves"})], cam=((290, 146, 40), 14, 44, 1260)),
        Do("Turn in three screws at the front wall, from the right half to the left.", [drive("screws front", SEAM_SCREWS["front"], (48, 0, 0), {"halves": "=they hold both halves"})], tool="driver", cam=((262, 18, 46), 138, 34, 420)),
        Do("Turn in three screws at the rear wall, in the same direction.", [drive("screws rear", SEAM_SCREWS["rear"], (48, 0, 0), {"halves": "=they hold both halves"})], tool="driver", cam=((262, 276, 46), 42, 34, 420))],
        "The whole box stands on its floor.", [DRIVER],
        ["Don't lift the box at one corner yet. The floor is still open in the middle."], ["All seams are closed, outside and at the floor.", "12 screws are in so far."], film="halves", why="Now the walls are one box."),

    Step("feet", "B", "Press in the four corner feet", BOX4 + CORNER_FEET, [
        Do("Turn the box upside down and lay it on a soft cloth.", cam=((246, 146, 60), -24, 34, 1260)),
        Do("Press the first foot into its corner, with the six-sided peg down, until the round part touches the floor of the box.", [put("first foot", ["corner foot rear left"], (0, 0, -40), 2.2)], cam=((7, 8, 108), -30, 26, 240)),
        Do("Press in the other three feet in the same way.", [put("corner feet", [n for n in CORNER_FEET if n != "corner foot rear left"], (0, 0, -60), 1.6, gap=0.9)], cam=((246, 146, 60), -24, 40, 1180))],
        "Box upside down: you look at the outside of the floor.", [HAND, CLOTH, WOOD],
        ["Press straight. A foot that goes in crooked can split the post.", "Is a foot very tight? Press with the piece of wood, never with a hammer."],
        ["The box stands on four feet and does not rock."], hold=[(BOX4 + CORNER_FEET, At((0, 0, 0), (180, 0, 0)))], floor=-3, film="floor",
        why="Now nothing loose is in the box. In the storyboard the four nuts for the lid were already inside, and they could fall out here. So they come later."),

    Step("straps", "B", "Screw the straps under the floor", BOX4 + CORNER_FEET + STRAPS + FLOOR_SCREWS, [
        Do("Stand the box on its front wall, so the open top looks at you. Put the four straps and two middle feet where the blue shapes are, behind the floor.",
           [put("straps", STRAPS, (0, 0, -70), 1.5, {"screws front": "=they lie across all floor seams", "screws rear": "=they lie across all floor seams"}, gap=0.7)], cam=((246, 40, 60), 152, 14, 1180), stay=4),
        Do("One hand holds a strap from behind, the other hand turns its screws in from inside. Then the next strap.",
           [drive("floor screws", FLOOR_SCREWS, (0, 0, 122), {"straps": "=they end in the straps"})], tool="driver", cam=((246, 0, 50), -14, 20, 1000))],
        "Box on its front wall. The open top looks at you, left stays left. The side of the straps with the holes lies against the box.", [DRIVER],
        ["Hold the strap until its first screw is tight. Then it can't turn away."],
        ["12 screws, and no strap can move.", "The box stands on its feet and does not rock."],
        hold=[(BOX4 + CORNER_FEET + STRAPS + FLOOR_SCREWS, At((0, 0, 0), (90, 0, 0)))], floor=-103, film="floor",
        why="The trays cover these screws later. The rear wall is still flat, so the box can stand on any side."),

    # ---------------------------------------------------------------- C
    Step("display unit", "C", "Put the display on its front", DISPLAY_UNIT, [
        Do("Lay the display front P23 face down over two books, with the four round holes over the gap. Drop one push pin into each hole, wide end up.", [put("push pins", PUSH_PINS, (0, 42, 0), 1.0, gap=0.5)], cam=((117, 4, 50), -20, 42, 440)),
        Do("Lay the card on the four posts, glass down.", [put("card", ["display card"], (0, 64, 0), 2.2, {"push pins": "!the card covers them"})], cam=((117, 4, 56), -24, 40, 480)),
        Do("Turn in four screws. Stop when they touch the card.", [drive("card screws", CARD_SCREWS, (0, 36, 0), {"card": "=they hold the card"})], tool="driver", cam=((117, 4, 72), -24, 36, 560)),
        Do("Plug both flat cables into the rear side of the card, where the blue shapes are. Do the button wires of your relays have a plug here too? Plug it in now. In the box there is only a narrow gap.", blue=("card right pins", "card left pins"), kind="wire", stay=4.0, cam=((117, 4, 62), 16, 46, 440))],
        "Face down. The row of round holes is at the lower edge of the card, where the red buttons are.", [DRIVER, "Two books", CLOTH],
        ["Hold the card at its ends. Never press on the glass.", "We don't know which way round the cables go. Use your photos from step 1."],
        ["Turn it over: you see the whole glass in the window.", "Every button clicks, and none is pressed by itself."],
        hold=[(DISPLAY_UNIT, At((0, 0, 0), (90, 0, 0)))], floor=36, film="display", label="display front", also=["both flat cables of the display"], words={"LEFT": (0, -1), "RIGHT": (0, 1), "BUTTONS, LOWER EDGE": (2, -1), "UPPER EDGE": (2, 1)}, ask=["card", "flat", "notch"],
        why="On the table, gravity holds the loose pins. In the box they would fall out."),

    Step("display in", "C", "Display into the front wall", BOX4 + F.FLOOR + DISPLAY_UNIT + PLATE_SCREWS["front"], [
        Do("Push the flat cables through the opening first. Then put the card through it until the plate lies on the wall.", [put("display in", [*DISPLAY_UNIT], [(0, -150, 30), (0, -96, 0)], 2.8,
           {"card screws": "~easier on the table", "screws front": "~the walls stand first"})], cam=((128, -40, 50), -28, 22, 700)),
        Do("Turn in four screws from outside.", [drive("front screws", PLATE_SCREWS["front"], (0, -34, 0), {"display in": "=they hold the display front"})], tool="driver", cam=((120, -10, 48), -24, 18, 480))],
        "The window is above the four buttons. The box stands on its feet.", [DRIVER],
        ["No flat cable may be squeezed between the plate and the wall."],
        ["The plate lies flat on the wall on all four sides.", "Both flat cables hang freely inside the box."], film="display", ask=["flat"],
        why="Before the left tray, because the unit comes through the wall with its cables hanging inside."),

    Step("usb plate", "C", "USB plate on the right wall", BOX4 + F.FLOOR + DISPLAY_UNIT + PLATE_SCREWS["front"] + ["USB plate"] + PLATE_SCREWS["right"], [
        Do("Have you chosen the 5 V jack? Then drill its hole at the small mark, put its wires on (W46 to W49), and put the jack into the plate.", blue=("jack place",), kind="wire", stay=3.0, cam=((530, 186, 44), 52, 22, 440)),
        Do("Put the plate over the opening in the right wall, text outside.", [put("usb plate", ["USB plate"], (74, 0, 0), 2.0, {"screws rear": "~the walls stand first"}, early=1)], cam=((510, 190, 42), 58, 20, 460)),
        Do("Turn in four screws.", [drive("right screws", PLATE_SCREWS["right"], (34, 0, 0), {"usb plate": "=they hold the plate"})], tool="driver")],
        "The words USB and 5 V are upright. Seen from outside, USB is on the right side, near the rear wall.", [DRIVER, "For the jack: a drill as wide as its thread, soldering iron, meter"],
        ["The place behind the 5 V mark must stay free: 30 deep, 20 wide, 24 high.", "Wires on the jack first: in the box there is no room for a soldering iron. Find out with a meter which contact is + and which is 0 V.", "No jack yet? Build on without it. The plate comes off again with its four screws."],
        ["The text is upright and the plate lies flat.", "The wires of the jack hang inside the box."], film="plates", ask=["jack", "usb"], also=["the 5 V jack A05, if you have chosen one"],
        why="Both wall plates are easier while the box is empty, and on the table the jack is free on all sides."),

    Step("gland plate", "C", "Cable gland and red plate", SHELL, [
        Do("Push the cable gland through the red plate, from the side with the text 220 V.", [put("gland", ["cable gland"], (0, 62, 0), 2.2)], cam=((47, 496, 170), 124, 14, 430)),
        Do("Turn the gland nut on from the other side. Tighten it on the table, with two spanners.", [put("gland nut", ["gland nut"], (0, -44, 0), 2.6, {"gland": "=it runs on the thread of the gland"}, turns=4)], cam=((47, 486, 170), 38, 16, 430), stay=3),
        Do("Put the plate over the opening in the rear wall.", [put("gland plate", [*GLAND_UNIT], [WAIT_PLATE, (0, 92, 0)], 2.8, {"gland nut": "~no room for a spanner in the opening of the wall", "screws rear": "~the walls stand first"}, early=2)], cam=((52, 330, 60), 152, 24, 760)),
        Do("Turn in four screws.", [drive("rear screws", PLATE_SCREWS["rear"], (0, 34, 0), {"gland plate": "=they hold the plate"})], tool="driver", cam=((48, 306, 50), 160, 20, 480))],
        "The text 220 V is upright and looks outside. The large cap of the gland is outside.", [SPANNERS, DRIVER],
        ["Tighten the nut now. When the plate is on the wall, the nut sits inside a hole of 60 × 60, and a spanner can't turn there."],
        ["The gland does not turn when you pull at it.", "The plate has no crack and no white line around the hole."], film="plates", ask=["gland"],
        why="The nut can only be tightened on the table. The plate must be there before the left tray, because the tray reaches close to it."),

    # ---------------------------------------------------------------- D
    Step("main board", "D", "Main board on the left tray", LEFT1, [
        Do("Lay the left tray upside down. Press the first leg into its hole, with the six-sided peg down.", [put("first leg", LEGS["left"][:1], (0, 0, -30), 2.0)], cam=((34, 34, 22), -25, 26, 200)),
        Do("Press in the other four legs in the same way.", [put("left legs", LEGS["left"][1:], (0, 0, -46), 1.2, gap=0.5)], cam=((120, 166, 30), -22, 42, 900)),
        Do("Turn the tray over. It stands on its legs now.", [put("left tray over", ["left tray", *LEGS["left"]], OVER, 2.6, {"first leg": "=the tray stands on them", "left legs": "=the tray stands on them"}, early=2)], cam=((120, 166, 50), -22, 36, 980)),
        Do("Lay the main board into the corner stop at the front left. It must lie flat on its blocks.", [put("main board", ["Aurelia board"], (0, 0, 100), 2.6)], blue=("aurelia stop", "aurelia pads"), cam=((110, 160, 44), -22, 36, 860)),
        Do("Turn in four nylon screws. Stop when they touch: nylon breaks easily.", [drive("main screws", BOARD_SCREWS["aurelia"], (0, 0, 66), {"main board": "=they hold the board"})], tool="driver", cam=((84, 144, 36), -18, 44, 700))],
        "Power Input and Outputs, the green plugs beside the relays, look to the rear. The black transformer is on the left.", [HAND, DRIVER],
        ["Only white nylon screws here. Metal must stay away from 220 V.", "Hold the board at its edges, and touch metal first, so you carry no static charge."],
        ["The board does not rock on its blocks.", "Look from the side: no solder point touches the tray, also not under the transformer."], floor=0, film="left tray", label="left tray", ask=["tall", "under", "heads"],
        why="Boards are screwed on the table. In the box you can't see if a board lies flat."),

    Step("detector", "D", "AC detector on the left tray", LEFT2, [
        Do("Lay the AC detector beside the main board, into the corner stop at its front right.", [put("detector", ["AC detector"], (0, 0, 100), 2.6)], blue=("detector stop", "detector pads"), cam=((160, 168, 44), -14, 40, 860)),
        Do("Turn in four nylon screws, all on the left half of the board. The other holes stay empty.", [drive("detector screws", BOARD_SCREWS["detector"], (0, 0, 66), {"detector": "=they hold the board"})], tool="driver", cam=((186, 196, 56), -12, 44, 640))],
        "The green screw terminals L and N look to the main board. The row of yellow pins looks to the right.", [DRIVER],
        ["Only white nylon screws here.", "The two rear screws sit close to the edge of their block. Turn them in gently."],
        ["8 nylon screws are in, and one is left for the red cover.", "The board does not rock."], floor=0, film="left tray", label="left tray", ask=["under"],
        why="Beside the main board, because short 220 V wires join these two boards."),

    Step("wires left", "D", "220 V wires on the left tray", LEFT2, [
        Do("A qualified person makes these wires, now on the table. There is room for two hands, and nothing has power.", blue=("outputs", "detector screws", "power input"), kind="wire", stay=5.0, cam=((120, 210, 46), -24, 46, 640)),
        Do("The red cover closes over these screws later. Cover every bare joint with heat-shrink tube first.", blue=("outputs", "detector screws"), kind="wire", stay=4.0)],
        "Wires leave the main board to the rear, and enter the detector from the left.", [PERSON, SHRINK],
        ["220 V can kill. Nothing here may be connected to the wall while you work.", "This list is copied from your wiring map. The app does not check if it is right or safe."],
        ["Pull gently at every wire: none comes out.", "No bare metal is visible.", "Somebody else has compared the wires with the wiring map."], floor=0, film="", label="left tray", wires=WIRES_LEFT, ask=["mains", "photo wires"],
        why="On the table both sides of the screws are free. In the box the walls are close, and under the red cover nothing can be reached."),

    # ---------------------------------------------------------------- E
    Step("relay", "E", "Relay board on the right tray", RIGHT1, [
        Do("Lay the right tray upside down. Press six legs into the six holes.", [put("right legs", LEGS["right"], (0, 0, -46), 1.2, gap=0.45)], cam=((372, 130, 30), -22, 42, 900)),
        Do("Turn the tray over.", [put("right tray over", ["right tray", *LEGS["right"]], OVER, 2.6, {"right legs": "=the tray stands on them"}, early=1)], cam=((372, 130, 50), -22, 36, 980)),
        Do("Lower the relay board onto its blocks, 3 mm to the right of its place. So its left edge passes the hook.", [put("relay down", ["Relay board"], (0, 0, 92), 3.0)], blue=("relay hook", "relay stop", "relay pads"), cam=((330, 126, 42), -34, 30, 660)),
        Do("Push the board to the left, until its edge is under the hook.", [put("relay board", ["Relay board"], (3, 0, 0), 2.2, {"relay down": "=first down, then to the left"})], blue=("relay hook", "relay stop"), cam=((264, 124, 36), -60, 24, 150)),
        Do("Turn in two metal screws at the right end.", [drive("relay screws", BOARD_SCREWS["relay"], (0, 0, 62), {"relay board": "=they hold the board"})], tool="driver", cam=((420, 126, 36), 12, 42, 480))],
        "The 16 blue relays are on the left, the pins and the 5 V screws on the right.", [HAND, DRIVER],
        ["Straight down does not work: the hook at the left edge is in the way. Don't bend it."],
        ["The left edge is under the hook and can't be lifted.", "The heads of both screws lie flat."], floor=0, film="relays", label="right tray", ask=["thick", "heads", "under"],
        why="The largest board of this tray goes in first. Its rear screws are free while the Arduino is not there."),

    Step("arduino", "E", "Arduino on the right tray", RIGHT2, [
        Do("Hold the Arduino with its front edge a little higher. Lower it until its rear edge is just in front of the two hooks.", [put("arduino down", ["Arduino Mega"], (0, -8.716, 99.619), 3.0)], blue=("arduino hooks", "arduino stop"), cam=((432, 214, 44), 36, 26, 470)),      # with the 5 degrees of the next move: straight down
        Do("Push the rear edge under both hooks. Then lay the front edge down.", [Move("arduino", "", ["Arduino Mega"],
            [At((-0.5, -2.3, 0.5), (-5, 0, 0), TILT), At((-0.3, -1, 0.3), (-4, 0, 0), TILT), At((0, 0, 0.1), (-3, 0, 0), TILT)], 0.0, 3.6, needs={"arduino down": "=first down, then under the hooks"}, appear=0.0)], blue=("arduino hooks", "arduino stop"), cam=((400, 246, 36), -120, 16, 185)),
        Do("Lay the small clamp P43 on the front edge, at the left.", [put("first clamp", CLAMPS[:1], (0, 0, 46), 1.8, {"arduino": "!it can't tilt under the hooks after this"})], blue=("arduino blocks",), cam=((434, 194, 36), 12, 36, 400)),
        Do("Lay the wide clamp P44 at the right, with its peg down. The peg goes into the hole of the board.", [put("clamps", CLAMPS[1:], (0, 0, 30), 2.2, {"arduino": "!it can't tilt under the hooks after this"})],
           blue=("arduino blocks",), cam=((472, 190, 38), 22, 11, 150)),
        Do("Turn in one metal screw in each clamp.", [drive("clamp screws", CLAMP_SCREWS, (0, 0, 50), {"first clamp": "=they hold the clamps", "clamps": "=they hold the clamps"})], tool="driver", cam=((434, 194, 52), 12, 34, 520))],
        "The USB socket looks to the right. The long row with pins 0 to 13 is at the front.", [HAND, DRIVER],
        ["Straight down does not work: two hooks hold the rear edge. Tilt the board by only a few degrees."],
        ["The board can't move to the right or to the left.", "Nothing touches the metal of the USB socket."], floor=0, film="arduino", label="right tray", ask=["thick"],
        why="After the relay board, because its rear screws are easier to reach without the Arduino."),

    Step("breadboard", "E", "Breadboard on the right tray", RIGHT3, [
        Do("Press the breadboard down between its four springs until all four click over its edge.", [put("breadboard", ["Breadboard"], (0, 0, 84), 2.8)], blue=("breadboard springs", "breadboard stops"), cam=((345, 60, 24), -22, 34, 560))],
        "The long side is at the front. Your small parts may stay on it: there is room for 50 above the board.", [HAND],
        ["Press on the two ends, not on the middle and not on the LCA710."], ["All four springs lie over the edge.", "The LCA710 and its resistor still sit firmly."], floor=0, film="arduino", label="right tray", ask=["breadboard"],
        why="It has no screws, so it can go in at any time before the wires."),

    Step("wires right", "E", "Wires on the right tray", RIGHT3, [
        Do("Connect the Arduino with the pins of the relay board.", blue=("arduino front pins", "arduino left pins", "relay pins"), kind="wire", stay=4.5, cam=((420, 160, 44), -12, 46, 620)),
        Do("Connect the Arduino with the LCA710 on the breadboard.", blue=("arduino front pins", "Breadboard"), kind="wire", stay=4.0, cam=((390, 120, 40), -10, 46, 720))],
        "All plugs go in from above.", [HAND],
        ["This list is copied from your wiring map. The app does not check if it is right.", "The pin 5V of the relay header stays empty."],
        ["Every plug sits fully on its pin.", "You have compared every wire with the wiring map.", "Your X wires between these boards are in too, as in your photos."], floor=0, film="", label="right tray", wires=WIRES_RIGHT, ask=["breadboard", "photo wires"],
        why="On the table you can turn the tray and see every pin."),

    # ---------------------------------------------------------------- F
    Step("left in", "F", "Left tray into the box", IN_LEFT, [
        Do("Lay the flat cables of the display over the front wall, out of the way.", blue=("card right pins", "card left pins"), kind="wire", stay=3.0, cam=((150, 100, 60), 24, 46, 900)),
        Do("Lower the left tray straight down. Hold its front edge beside the display, and its right edge: there is room for your fingers.",
           [put("left in", LEFT2, (0, 0, 170), 3.2, {"main screws": "~easier on the table", "detector screws": "~easier on the table", "first leg": "!it comes from below", "left legs": "!they come from below", "floor screws": "!the tray covers them",
                                                      "rear screws": "~more room while the box is empty", "front screws": "~more room while the box is empty"})], cam=((170, 146, 90), 20, 36, 1180)),
        Do("Turn in three screws.", [drive("left tray screws", TRAY_SCREWS["left"], (0, 0, 92), {"left in": "=they hold the tray"})], tool="driver", cam=((130, 180, 30), 14, 52, 860))],
        "The main board is at the left wall, its Power Input near the red plate.", [DRIVER],
        ["No cable may lie under the tray."], ["The tray does not rock.", "The flat cables are free."], film="trays in",
        why="First the left tray: then its right edge is still open for your hand."),

    Step("right in", "F", "Right tray into the box", IN_BOTH, [
        Do("Hold the right tray at its rear edge and at its left edge. Lower it until the USB socket is just above the right wall.", [put("right down", RIGHT3, (0, 0, 104), 2.6, {"right legs": "=the tray stands on them"})], cam=((330, 146, 90), -20, 36, 1180)),
        Do("Now slowly straight down. Between the USB socket and the wall only 1 mm is free.",
           [put("right in", RIGHT3, (0, 0, 66), 3.6, {"right down": "=first above the wall, then down", "relay screws": "~easier on the table", "clamp screws": "~easier on the table", "breadboard": "~easier on the table", "right legs": "!they come from below", "floor screws": "!the tray covers them",
                                                        "right screws": "~more room while the box is empty"})], cam=((486, 216, 74), -10, 30, 190)),
        Do("Look through the USB opening. The socket must stand in the middle.", kind="check", stay=3.0, cam=((500, 214, 40), 90, 0, 200)),
        Do("Turn in three screws.", [drive("right tray screws", TRAY_SCREWS["right"], (0, 0, 92), {"right in": "=they hold the tray"})], tool="driver", cam=((366, 170, 30), -12, 52, 860))],
        "The breadboard is at the front, the USB socket at the right wall.", [DRIVER],
        ["Don't push if the USB socket touches the wall. Lift the tray and try again."], ["The USB socket stands in the middle of its opening.", "The tray does not rock."], film="trays in", ask=["usb"],
        why="After the left tray. Between both trays 23 stay free for your fingers."),

    Step("wires between", "F", "Wires between both halves", IN_BOTH, [
        Do("Plug both flat cables of the display into the main board, at its front left corner.", blue=("btn20", "small header", "card right pins", "card left pins"), kind="wire", stay=4.0, cam=((104, 52, 46), 24, 50, 470)),
        Do("Connect the button wires of relays 4 to 8 and 14 with the pins of BTN20, at the display card. Did you plug them in there in step 10? Then only the relay ends are left.", blue=("relay screws front", "relay screws rear", "card right pins"), kind="wire", stay=4.0, cam=((270, 90, 40), -8, 56, 820)),
        Do("Connect the signal pins of the AC detector with the Arduino.", blue=("detector pins", "arduino left pins", "arduino front pins"), kind="wire", stay=4.0, cam=((330, 200, 40), 6, 56, 760)),
        Do("Connect relays 1 to 3 and the LCA710 with the Inputs of the main board.", blue=("inputs", "relay screws front", "Breadboard"), kind="wire", stay=4.0, cam=((250, 90, 40), -4, 56, 820)),
        Do("Connect the 5 V supply with the relay board and the AC detector.", blue=("jack place", "relay supply", "detector pins"), kind="wire", stay=4.0, cam=((360, 170, 40), 10, 56, 820)),
        Do("Screw the cable clips onto the blocks where your cables need them. The trays have ten places for six clips, and the best ones depend on your cables.", blue=CLIP_PLACES, kind="wire", stay=4.5, cam=((246, 140, 30), 0, 62, 1120))],
        "Lay the wires flat over the floor between the trays. The beam comes above them, 79 above the floor.", [HAND, DRIVER, SMALL, TIES],
        ["Keep these wires away from everything with 220 V.", "This list is copied from your wiring map. The app does not check if it is right.", "Lay no wire over the edge of a wall or over a post."],
        ["Every plug sits fully on its pin.", "No wire stands higher than the walls.", "You have compared every wire with the wiring map.", "Your X wires are in too, as in your photos."], film="", wires=WIRES_BETWEEN, ask=["clips", "flat", "jack", "photo wires"], also=["6 cable clips, P51 to P56", "6 × M3 × 10, metal, for the clips: S77 to S82"],
        why="Both trays must be in the box first, and the beam and the red cover must still be away."),

    Step("mains", "F", "Mains cable through the gland", WITH_MAINS, [
        Do("The wall plug is not in the wall. Loosen the cap of the gland and push the cut end of the cable in from outside.", [put("mains cable", ["mains cable"], (0, 150, 0), 3.0, {"rear screws": "=the gland holds the cable", "left in": "=it ends at the main board"})],
           blue=("power input",), cam=((60, 300, 60), 150, 34, 900)),
        Do("A qualified person connects the wires at Power Input, then tightens the cap of the gland.", blue=("power input",), kind="wire", stay=4.5, cam=((56, 236, 50), 20, 52, 460))],
        "The cable comes from the rear wall. The picture shows only an example of its way.", [PERSON, SPANNERS],
        ["220 V can kill. Keep the plug out of the wall until the box is closed and checked.", "We don't know the order of your wires, or if your cable has an earth wire. So the app does not show it."],
        ["Pull at the cable from outside: it does not move in the gland.", "The wires inside have a little slack."], film="cover", ask=["mains", "gland"],
        why="The gland goes over the cut end, so the wall plug can stay on the cable. After the red cover, nobody can reach Power Input."),

    Step("cover", "F", "Red cover over the 220 V parts", WITH_COVER, [
        Do("Lower the red cover straight down.", [put("cover", ["mains cover"], (0, 0, 150), 3.0, {"mains cable": "!the cover hides its plug", "left tray screws": "!the cover hides one of them"})], blue=("cover blocks",), cam=((140, 190, 90), -24, 36, 1000)),
        Do("Turn in four screws, each at the bottom of a tube. S59 beside the transformer is nylon, the other three are metal.", [drive("cover screws", COVER_SCREWS, (0, 0, 76), {"cover": "=they hold the cover"})], tool="driver", cam=((110, 190, 60), -18, 52, 820))],
        "The text 220 V is on top and reads from the front. The open side of the cover looks to the rear wall.", [DRIVER],
        ["If it touches a part, lift it again. Never press it down.", "The cover is not proof of electrical safety. A qualified person decides if the box may get power."],
        ["The cover touches no board part and squeezes no wire.", "The signal pins of the AC detector stay free beside it."], film="cover", ask=["tall", "wall", "beside"],
        why="Everything below it must be finished first: one tray screw and all 220 V screws are hidden after this."),

    Step("laptop", "F", "Test with the laptop, lid still open", [*WITH_COVER, *USB], [
        Do("The mains cable is still out of the wall. Plug the USB cable into the Arduino, through the right wall.", [put("usb test", USB, (118, 0, 0), 2.4, {"clamp screws": "=it ends in the Arduino"})], cam=((480, 190, 46), 50, 24, 620)),
        Do("Open the serial monitor at 115200. A new line with t_ms must come twice a second.", kind="check", stay=4.0),
        Do("Pull the USB cable out again.", [put("usb away", USB, (118, 0, 0), 1.8, {"usb test": "=it was in"}, out=True)])],
        "The plug goes straight in from the right.", [USB_CABLE, LAPTOP],
        ["Only USB now: no 5 V supply and no mains."], ["The laptop finds the Arduino.", "You can hold the plug with your fingers while it is in."], film="", ask=["usb"],
        why="If a wire sits wrong, you find it now, before the lid is on."),

    # ---------------------------------------------------------------- G
    Step("beam", "G", "Nuts for the lid, and the beam", WITH_BEAM, [
        Do("Slide the first nut into the slot of the front left corner post, from inside the box.", [put("first nut", CORNER_NUTS["left"][:1], (26, 0, 0), 2.0)], cam=((16, 10, 86), 130, 40, 130)),
        Do("Do the same in the other three corner posts.", [put("corner nuts left", CORNER_NUTS["left"][1:], (26, 0, 0), 1.2), put("corner nuts right", CORNER_NUTS["right"], (-26, 0, 0), 1.2, at=1.3, gap=0.8)], cam=((246, 146, 80), -14, 44, 1160)),
        Do("Slide two nuts into the front end of the beam: one from the left, one from the right.", [put("beam nuts left", BEAM_NUTS["left"][:1], (-30, 0, 0), 1.6), put("beam nuts right", BEAM_NUTS["right"][:1], (30, 0, 0), 1.6, at=1.8)], cam=((243, 24, 196), -52, 34, 150)),
        Do("Do the same at its rear end.", [put("beam nuts rear left", BEAM_NUTS["left"][1:], (-30, 0, 0), 1.2), put("beam nuts rear right", BEAM_NUTS["right"][1:], (30, 0, 0), 1.2, at=1.4)], cam=((243, 268, 196), -128, 34, 190)),
        Do("Lay the beam on the two middle posts. All wires stay below it.", [put("beam", BEAM, (0, 0, 106), 2.6, {"beam nuts left": "~easier on the table", "beam nuts right": "~easier on the table", "beam nuts rear left": "~easier on the table", "beam nuts rear right": "~easier on the table", "left tray screws": "~more room without the beam",
                                                                                                                       "right tray screws": "~more room without the beam", "cover screws": "~more room without the beam"}, early=2)], cam=((246, 140, 130), -26, 34, 960)),
        Do("Turn in one screw at each end.", [drive("beam screws", BEAM_SCREWS, (0, 0, 60), {"beam": "=they hold the beam"})], tool="driver", cam=((246, 140, 80), -22, 44, 860))],
        "The side with the round recesses looks up. Both ends are the same.", [HAND, DRIVER],
        ["Don't turn the box over after this: the corner nuts can fall out."], ["8 nuts are in. Look from above: you see their threads in the middle of the holes.", "The beam lies level with the corner posts."], film="beam", ask=["nuts"],
        why="As late as possible: the corner nuts are loose until the lid is on."),

    Step("lid parts", "G", "Join the two lid halves", LID_PARTS, [
        Do("Push the first nut into its six-sided pocket in P47, in the rib at the rear edge.", [put("first lid nut", JOINT_NUTS["left"][:1], (0, -32, 0), 2.0)], cam=((419, 66, 92), -25, 38, 180)),
        Do("Push in the other three: one more in P47, two in P49.", [put("lid nuts", [*JOINT_NUTS["left"][1:], *JOINT_NUTS["right"]], (0, -32, 0), 1.0, gap=0.6)], cam=((246, 70, 90), -12, 44, 820)),
        Do("Left half: push P48 against P47. Both have the word LEFT on this side.", [put("lid left", ["lid rear left"], (0, 62, 0), 2.2, {"first lid nut": "~easier before both parts meet", "lid nuts": "~easier before both parts meet"})], cam=((246, 140, 90), -10, 50, 1180)),
        Do("Right half: push P50 against P49. Both have the word RIGHT.", [put("lid right", ["lid rear right"], (0, 62, 0), 2.2, {"lid nuts": "~easier before both parts meet"})]),
        Do("Turn in two screws in each half.", [drive("joint screws", [*JOINT_SCREWS["left"], *JOINT_SCREWS["right"]], (0, 40, 0), {"lid left": "=they hold both parts", "lid right": "=they hold both parts"})], tool="driver", cam=((246, 110, 90), 16, 44, 720))],
        "Upside down on a soft cloth: ribs up. So the left half lies on the right side of the picture.", [HAND, DRIVER, CLOTH],
        ["Don't mix the parts up. The word LEFT or RIGHT is on the inside of all four."], ["The outside is smooth at both seams.", "No nut can fall out."], hold=[(LID_PARTS, At((0, 0, 0), (0, 180, 0)))], floor=82, film="lid", label="all", ask=["nuts"],
        why="These four screws can't be reached when the box is closed."),

    Step("close", "G", "Close the lid", CLOSED, [
        Do("Is everything done? No tool and no loose screw in the box, no wire higher than the walls, mains cable out of the wall.", kind="check", stay=3.5, cam=((246, 140, 60), -8, 52, 1180)),
        Do("Lay the left half on the box.", [put("left lid on", HALF_LID["left"], [(-20, 0, 130), (0, 0, 44)], 2.8, {"joint screws": "!not reachable in the closed box", "beam screws": "!the lid covers them", "cover screws": "!the lid covers them",
                                                                                                                        "first nut": "!not reachable in the closed box", "corner nuts left": "!not reachable in the closed box"})], cam=((246, 140, 100), -14, 40, 1180)),
        Do("Lay the right half on the box.", [put("right lid on", HALF_LID["right"], [(20, 0, 130), (0, 0, 44)], 2.8, {"joint screws": "!not reachable in the closed box", "beam screws": "!the lid covers them", "right tray screws": "!the lid covers them",
                                                                                                                        "corner nuts right": "!not reachable in the closed box"})]),
        Do("Turn in eight screws: two at the front and two at the rear of each half.", [drive("lid screws", [*LID_SCREWS["left"], *LID_SCREWS["right"]], (0, 0, 56), {"left lid on": "=they hold the lid", "right lid on": "=they hold the lid", "beam screws": "=four of them end in the beam"})],
           tool="driver", cam=((246, 140, 60), -12, 46, 1060))],
        "The text UNPLUG THE MAINS BEFORE OPENING is at the front left.", [DRIVER],
        ["If the lid does not close, a wire is too high. Don't press. Open it and lay the wire lower."], ["The lid lies flat on all four walls.", "You have no M3 screw of this box left over, only spare ones."], film="lid",
        why="Last, because it covers everything."),

    Step("usb", "G", "USB cable and last look", [*CLOSED, *USB], [
        Do("Plug the USB cable in through the closed wall. Hold it with a cable tie at the two small slots of the plate.", [put("usb", USB, (118, 0, 0), 2.4, {"clamp screws": "=it ends in the Arduino", "right screws": "=the opening guides the plug", "lid screws": "~shown last, because it works with the lid closed"})], cam=((480, 190, 46), 50, 22, 620)),
        Do("The box is built. Before it gets 220 V, a qualified person opens it, checks the wiring and decides.", kind="check", stay=4.0, cam=((246, 146, 40), -24, 24, 1260))],
        "The plug goes straight in from the right.", [USB_CABLE, TIES, LAPTOP],
        ["No 220 V before a qualified person has checked the box and agrees."], ["The laptop finds the Arduino with the lid closed.", "A pull at the USB cable does not reach the Arduino."], film="end", ask=["usb", "mains"],
        why="It works with the closed lid, so it can come last.", lit=True),
]

BASE = {"clean": S_BOX, "display unit": ["display front"], "lid parts": ["lid front left", "lid front right"]}          # parts that a step starts with: the others go onto them

READY = {                                                                  # what comes ready from an earlier step: (words, its step)
    "joint": [("P01, P02 and P03, clean", "clean")], "left side": [("P01 and P03 with their nuts and pins", "joint")], "right side": [("P02 with its nuts and pins, and P04", "joint")],
    "halves": [("the left side", "left side"), ("the right side", "right side")], "feet": [("the joined walls", "halves")], "straps": [("the box on its corner feet", "feet")],
    "display in": [("the box", "straps"), ("the display on its front", "display unit")], "usb plate": [("the box", "display in")], "gland plate": [("the box", "usb plate")],
    "main board": [("the left tray, drilled", "drill")], "detector": [("the left tray with the main board", "main board")], "wires left": [("the left tray with both boards", "detector")],
    "relay": [("the right tray, drilled", "drill")], "arduino": [("the right tray with the relay board", "relay")], "breadboard": [("the right tray", "arduino")], "wires right": [("the right tray with three boards", "breadboard")],
    "left in": [("the box with its three plates", "gland plate"), ("the left tray with its wires", "wires left")], "right in": [("the box with the left tray", "left in"), ("the right tray with its wires", "wires right")],
    "wires between": [("the box with both trays", "right in")], "mains": [("the box with all low-voltage wires", "wires between")], "cover": [("the box with its mains cable", "mains")], "laptop": [("the box with the red cover", "cover")],
    "beam": [("the tested box", "laptop")], "close": [("the box with its beam", "beam"), ("both lid halves", "lid parts")], "usb": [("the closed box", "close")],
}

# ------------------------------------------------------------------ what is different from the 13 steps of the storyboard, and why
CHANGES = [
    ("Photos, cleaning and drilling first", "Three new steps. Your bench is wired now, so every wire gets a number before you take it apart. The storyboard also left out the thin posts and the ten holes that you drill. Drilled in the finished box, the chips fall onto the boards."),
    ("Nuts of the lid later", "The four nuts in the corner posts were in step 1. They are loose until the lid is on, and they fall out when you turn the box over for the feet. Now they come just before the beam, where they can still be reached."),
    ("Feet before straps", "First the box lies upside down for the feet, then it stands on its front wall for the straps. So one person can do it alone."),
    ("Flat cables of the display on the table", "On the table both plugs are free from all sides. In the box you reach them only from above, in a gap of about 60 between the card and the main board."),
    ("Wires of each tray on the table", "New steps. The 220 V screws are hidden below the red cover, and at a table both hands have room."),
    ("Wires between the halves before the beam", "New step. The beam and the red cover lie over some of these wires."),
    ("Mains cable and red cover are two steps", "A qualified person must do the first one. The cover hides Power Input after that."),
    ("Test with the laptop before the lid", "New step. A wrong wire is easy to change now."),
    ("Lid halves are a step of their own", "You join them upside down on the table, away from the open box."),
]


# ------------------------------------------------------------------ times: one instruction after the other
def scene(step):
    """The step as a scene of film_plan.py, with real times. So every check of the film also runs on the guide."""
    t, moves, cams, last = 0.3, [], [], None
    for i, d in enumerate(step.do):
        d.at = t
        for m in d.moves:
            if m.appear is not None:
                early = getattr(m, "early", 0)
                m.appear = None if m.out or (early and early >= i) else step.do[i - early].at if early else t + m.at          # None: from the start of the step
            m.at += t + 0.35
            moves.append(m)
        long = max([m.end() for m in d.moves] + [t + (d.stay if not d.moves else 0)])
        d.end = round(long + 0.35, 3)
        cam = d.cam or last
        aim, angle, up, far = cam
        if last and cam is not last:
            cams.append(Cam(t, *last))
            cams.append(Cam(t + 1.1, aim, angle, up, far))
        else:
            cams.append(Cam(t, aim, angle, up, far))
        cams.append(Cam(d.end, aim, angle, up, far))
        last, t = cam, d.end + PAUSE
    clean = [c for i, c in enumerate(cams) if not i or c.t > cams[i - 1].t + 1e-6]
    return Scene(step.key, step.title, "", round(step.do[-1].end + 0.5, 3), step.shows, moves, clean, step.why, "", "", floor=step.floor, hold=step.hold, slide=(0, 0))


class Poses(F.Poses):
    """As in the film. New here: a part that is taken away is gone at the end of its way."""
    def there(self, scene, name, t):
        last = [m for m in scene.moves if name in m.parts][-1:]
        return super().there(scene, name, t) * (1 - min(max((t - last[0].end()) / 0.25, 0.0), 1.0) if last and last[0].out else 1.0)


SCENES = [scene(s) for s in STEPS]
F.SCENES[4:] = SCENES                                                       # everything that reads film_plan.py now works on the steps of the guide
F.Poses = Poses
BY = {s.key: s for s in STEPS}


def no(key):
    """Number of a step, for texts."""
    return [s.key for s in STEPS].index(key) + 1



# ------------------------------------------------------------------ numbers of all parts. Fixed: once you have written them on your bags, they must not change
ORDER_P = [*S_BOX, *PINS["front"], *PINS["left"], *PINS["right"], *PINS["rear"], *CORNER_FEET, *some("strap", 1, 2, 3), "square strap", *some("middle foot", 1, 2), "display front", *PUSH_PINS, "USB plate", "gland plate",
           "left tray", *LEGS["left"], "right tray", *LEGS["right"], *CLAMPS, "mains cover", "beam", "lid front left", "lid rear left", "lid front right", "lid rear right"]
ORDER_E = ["Aurelia board", "AC detector", "Relay board", "Arduino Mega", "Breadboard", "display card"]
ORDER_S = [*SEAM_SCREWS["left"], *SEAM_SCREWS["right"], *SEAM_SCREWS["front"], *SEAM_SCREWS["rear"], *FLOOR_SCREWS, *CARD_SCREWS, *PLATE_SCREWS["front"], *PLATE_SCREWS["right"], *PLATE_SCREWS["rear"],
           *BOARD_SCREWS["aurelia"], *BOARD_SCREWS["detector"], *BOARD_SCREWS["relay"], *CLAMP_SCREWS, *TRAY_SCREWS["left"], *TRAY_SCREWS["right"], *COVER_SCREWS, *BEAM_SCREWS,
           *JOINT_SCREWS["left"], *JOINT_SCREWS["right"], *LID_SCREWS["left"], *LID_SCREWS["right"]]
ORDER_N = [*SEAM_NUTS["front"], *SEAM_NUTS["left"], *SEAM_NUTS["right"], *SEAM_NUTS["rear"], *CORNER_NUTS["left"], *CORNER_NUTS["right"], *BEAM_NUTS["left"], *BEAM_NUTS["right"], *JOINT_NUTS["left"], *JOINT_NUTS["right"]]
ORDER_A = ["cable gland", "gland nut", "mains cable", "USB plug"]
CLIPS = {"clip jumper": ("Ring clip for jumper wires", "clip_jumper_wires"), "clip flat": ("Clip for the flat cable", "clip_flat_cable"), "clip tie": ("Base for a cable tie", "clip_cable_tie")}
ID = {n: f"{k}{i + 1:02d}" for k, names in (("P", ORDER_P), ("E", ORDER_E), ("S", ORDER_S), ("N", ORDER_N), ("A", ORDER_A)) for i, n in enumerate(names)}
ID["USB cable"] = ID["USB plug"]
DRILLED = [*BOARD_SCREWS["aurelia"], *BOARD_SCREWS["detector"], *BOARD_SCREWS["relay"]]                       # D1 to D10: the holes that the team drills

# ------------------------------------------------------------------ one line for every screw: where it is, what it holds, what it ends in
HIGH = ("lowest", "middle", "highest")
STRAP_OF = [("strap 1", "front"), ("strap 1", "rear"), ("strap 2", "front"), ("strap 2", "rear"), ("strap 3", "left"), ("strap 3", "right"), ("square strap", "front left"), ("square strap", "rear left"),
            ("square strap", "front right"), ("square strap", "rear right"), ("middle foot 1", "only"), ("middle foot 2", "only")]


def screw_words():
    """Name of a screw -> (place, holds, ends in, comes from)."""
    out = {}
    wall = {"left": ("Left wall seam", "P01 and P03", "the rear"), "right": ("Right wall seam", "P02 and P04", "the rear"), "front": ("Front wall seam", "left and right half", "the right"), "rear": ("Rear wall seam", "left and right half", "the right")}
    for w, (place, holds, way) in wall.items():
        for i, n in enumerate(SEAM_SCREWS[w]):
            out[n] = (f"{place}, {HIGH[i]} of three", holds, f"nut {ID[SEAM_NUTS[w][i]]}", way)
    for n, (strap, place) in zip(FLOOR_SCREWS, STRAP_OF):
        out[n] = (f"Floor, {place} hole of {ID[strap]}" if place != "only" else f"Floor, above {ID[strap]}", f"{ID[strap]} under the floor", f"{ID[strap]}, hole of 2.9", "above")
    corner = ("top left", "top right", "bottom left", "bottom right")
    for n, c in zip(CARD_SCREWS, corner):
        out[n] = (f"Display card, {c} (seen from the front)", "display card E06", "post of P23, hole of 2.9", "the inside")
    for n, c in zip(PLATE_SCREWS["front"], ("bottom left", "top left", "bottom right", "top right")):
        out[n] = (f"Display front, {c}", "P23 on the front wall", "front wall, hole of 2.9", "the front")
    for n, c in zip(PLATE_SCREWS["right"], ("bottom left", "top left", "bottom right", "top right")):
        out[n] = (f"USB plate, {c} (seen from outside)", "P28 on the right wall", "right wall, hole of 2.9", "the right")
    for n, c in zip(PLATE_SCREWS["rear"], ("bottom left", "top left", "bottom right", "top right")):
        out[n] = (f"Red plate, {c} (seen from outside)", "P29 on the rear wall", "rear wall, hole of 2.9", "the rear")
    four = ("front left", "front right", "rear left", "rear right")
    for n, c in zip(BOARD_SCREWS["aurelia"], four):
        out[n] = (f"Main board, {c}", "main board E01", "block on P30, hole that you drill", "above")
    for n, c in zip(BOARD_SCREWS["detector"], four):
        out[n] = (f"AC detector, {c} of its left half", "AC detector E02", "block on P30, hole that you drill", "above")
    for n, c in zip(BOARD_SCREWS["relay"], ("front right", "rear right")):
        out[n] = (f"Relay board, {c}", "relay board E03", "block on P36, hole that you drill", "above")
    for n, c, q in zip(CLAMP_SCREWS, ("left", "right"), CLAMPS):
        out[n] = (f"{c.capitalize()} clamp of the Arduino", f"{ID[q]}, and with it E04", "block on P36, hole of 2.9", "above")
    for n, c in zip(TRAY_SCREWS["left"], ("in front, right of the main board", "rear right corner", "at the left wall, behind the main board")):
        out[n] = (f"Left tray, {c}", "left tray P30", "block on the floor, hole of 2.9", "above")
    for n, c in zip(TRAY_SCREWS["right"], ("right of the relay board", "rear left corner", "at the rear, left of the Arduino")):
        out[n] = (f"Right tray, {c}", "right tray P36", "block on the floor, hole of 2.9", "above")
    for n, c in zip(COVER_SCREWS, ("front left, beside the transformer", "rear left", "at the rear wall", "in the middle")):
        out[n] = (f"Red cover, {c}", "red cover P45", "block on P30, hole of 2.9", "above")
    for n, c in zip(BEAM_SCREWS, ("front", "rear")):
        out[n] = (f"Beam, {c} end", "beam P46", "wall post, hole of 2.9", "above")
    for s in ("left", "right"):
        for i, c in enumerate(("outer", "inner")):
            out[JOINT_SCREWS[s][i]] = (f"{s.capitalize()} lid half, inside, {c} one", f"{ID[f'lid front {s}']} and {ID[f'lid rear {s}']}", f"nut {ID[JOINT_NUTS[s][i]]}", "the rear")
        nuts = [CORNER_NUTS[s][0], BEAM_NUTS[s][0], CORNER_NUTS[s][1], BEAM_NUTS[s][1]]
        for n, c, nut in zip(LID_SCREWS[s], ("front corner", "front, above the beam", "rear corner", "rear, above the beam"), nuts):
            out[n] = (f"{s.capitalize()} lid half, {c}", f"{s} lid half", f"nut {ID[nut]}", "above")
    return out


SCREWS = screw_words()

# ------------------------------------------------------------------ kinds of parts: name, how to recognise it, what it looks like but is not
PLA, PETG, ABS = "PLA, grey", "PETG", "ABS"


@dataclass
class Kind:
    name: str
    parts: list
    know: str                               # how to recognise it
    made: str = PLA
    file: str = ""                          # which print it comes from
    mix: str = ""                           # don't mix it up with
    sure: str = ""                          # what about it is not verified


KINDS = [
    Kind("Front left wall", ["box front left"], "The only wall part with the long display window in front. It stands 82 deep.", file="Print 3", mix="P02 has air slots in front instead of the window."),
    Kind("Front right wall", ["box front right"], "82 deep, with one row of air slots low in its front wall.", file="Print 3", mix="P01 has the display window."),
    Kind("Rear left wall", ["box rear left"], "218 deep. One square opening in its rear wall, no air slots there.", file="Print 4", mix="P04 has two rows of air slots at the rear."),
    Kind("Rear right wall", ["box rear right"], "218 deep. Two rows of air slots at the rear, and one opening in the right wall.", file="Print 5", mix="P03 has no air slots at the rear."),
    Kind("Joint pin", PINS["front"] + PINS["left"] + PINS["right"] + PINS["rear"], "Small flat bar, 14 long. A number is on it: 48, 49 or 50. Use the tightest one that still goes in by hand.", file="Print 3 or second print"),
    Kind("Corner foot", list(CORNER_FEET), "Round, 20 wide, with a six-sided peg of 7 on top.", file="Print 3", mix="Middle feet P21 and P22 have a hole instead of the peg."),
    Kind("Strap", some("strap", 1, 2, 3), "44 × 24, with two holes.", file="Print 3", mix="P20 is square and has four holes."),
    Kind("Square strap", ["square strap"], "44 × 44, with four holes. It goes where all four wall parts meet.", file="Print 3"),
    Kind("Middle foot", some("middle foot", 1, 2), "Round, 20 wide, with one hole and no peg.", file="Print 3", mix="Corner feet have a peg."),
    Kind("Display front", ["display front"], "Plate with a window, four round holes and four posts behind. It is the one from the second print.", file="Second print"),
    Kind("Push pin", list(PUSH_PINS), "Small round button with a wide end. 1 to 4 notches show how thick the wide end is. Use the set that clicked best in your test.", file="First print"),
    Kind("USB plate", ["USB plate"], "The words USB and 5 V, one square opening, and two small slots for a cable tie.", file="Second print"),
    Kind("Red plate for the cable gland", ["gland plate"], "80 × 80, with the text 220 V and one round hole of 20.5.", ABS, "Print 11b"),
    Kind("Left tray", ["left tray"], "Long corner stop for the main board, four round blocks for the red cover, no hooks.", PETG, "Print 10", "P36 has hooks for the Arduino and springs for the breadboard."),
    Kind("Tray leg", LEGS["left"] + LEGS["right"], "14 wide, 12 high, with a short six-sided peg and a hollow below. All eleven are the same.", file="Print 6"),
    Kind("Right tray", ["right tray"], "Two hooks at the rear for the Arduino, four springs in front for the breadboard.", PLA, "Print 9", "P30 has no hooks and no springs."),
    Kind("Left clamp for the Arduino", ["clamp 1"], "The small one, 9.5 × 14, without a peg.", file="Print 6", mix="P44 is wider and has a small peg below."),
    Kind("Right clamp for the Arduino", ["clamp 2"], "The wide one, 15 × 14, with a small peg below. The peg goes into the hole of the board.", file="Print 6", mix="P43 has no peg."),
    Kind("Red cover", ["mains cover"], "The largest red part, with the text 220 V, PULL THE PLUG FIRST.", ABS, "Print 11a", sure="Its height follows estimates from photos. Try it on your real boards first."),
    Kind("Beam", ["beam"], "Long bar, 291 × 18 × 15. Both ends are the same.", file="Second print"),
    Kind("Lid, front left", ["lid front left"], "82 deep. UNPLUG THE MAINS BEFORE OPENING on top, LEFT below.", file="Print 6", mix="P49 has no text on top and RIGHT below."),
    Kind("Lid, rear left", ["lid rear left"], "218 deep, with the word LEFT below.", file="Print 7", mix="P50 has the word RIGHT below."),
    Kind("Lid, front right", ["lid front right"], "82 deep, with the word RIGHT below.", file="Print 6", mix="P47 has text on top."),
    Kind("Lid, rear right", ["lid rear right"], "218 deep, with the word RIGHT below.", file="Print 8", mix="P48 has the word LEFT below."),
    Kind("Main board", ["Aurelia board"], "Nuova Simonelli Aurelia Plus, 04900714. Green, with a black transformer.", "Your part", sure="Length, width and holes come from your paper check. All heights are estimates from photos."),
    Kind("AC detector", ["AC detector"], "Green, 8 channels, with a row of green screw terminals.", "Your part", sure="Length, width and holes come from your paper check. Heights are estimates from photos."),
    Kind("Relay board", ["Relay board"], "Dark blue board with 16 light blue relays.", "Your part", sure="Length, width and holes come from your paper check. Heights are estimates from photos."),
    Kind("Arduino Mega 2560", ["Arduino Mega"], "Blue board with the large USB socket.", "Your part", sure="Size from the data sheet and your paper check. Your USB plug fits through the plate: tested."),
    Kind("Breadboard", ["Breadboard"], "White, 830 holes.", "Your part", sure="Shown empty. The places of the LCA710 and its resistor are not known."),
    Kind("Display card", ["display card"], "Green card with a blue glass and four red buttons.", "Your part", sure="The rear side is only a simple shape: we have no photo of it."),
    Kind("Screw M3 × 10, metal", [n for n in ORDER_S if n not in NYLON], "Your cross-head screws from the bag M3 10 mm YSB. All 67 are the same.", "Steel"),
    Kind("Screw M3 × 10, nylon", [n for n in ORDER_S if n in NYLON], "The same size, but white plastic. Only for the 220 V side.", "Nylon", mix="Never put a metal screw where a nylon one belongs."),
    Kind("Nut M3", list(ORDER_N), "Six-sided, 5.5 wide and 2.4 thick. All 24 are the same.", "Steel"),
    Kind("Cable gland", ["cable gland"], "M20 × 1.5, nylon, for a cable of 8.", "To buy", sure="Drawn from data sheets. Your own gland can look a little different."),
    Kind("Nut of the cable gland", ["gland nut"], "Large flat nut, 27 wide.", "To buy"),
    Kind("Mains cable", ["mains cable"], "Your black cable, 8 thick.", "Your part", sure="Its way in the box is only an example."),
    Kind("USB cable", ["USB plug"], "Type A to B, with the square plug.", "Your part"),
]
KIND_OF = {n: i for i, k in enumerate(KINDS) for n in k.parts}

NAMES = {"box front left": "Front left wall", "box front right": "Front right wall", "box rear left": "Rear left wall", "box rear right": "Rear right wall", "USB cable": "USB cable"}


def title(n):
    """The name of a part for people."""
    return KINDS[KIND_OF[n]].name if n in KIND_OF else NAMES.get(n, n)


# ------------------------------------------------------------------ every thing has to be somewhere exactly once
def check_lists():
    assert sorted(ID) == sorted(EVERYTHING), set(EVERYTHING) ^ set(ID)
    assert sorted(KIND_OF) == sorted(n for n in EVERYTHING if n != "USB cable"), set(EVERYTHING) ^ set(KIND_OF)
    assert sorted(SCREWS) == sorted(ORDER_S) and len(ORDER_S) == 76 and len(ORDER_P) == 50 and len(ORDER_N) == 24
    moved = [n for s in SCENES for m in s.moves for n in m.parts]
    assert set(EVERYTHING) - set(moved) == {"box front left"}, set(EVERYTHING) - set(moved)
    seen = set()
    for s in STEPS:
        seen |= set(s.shows)
    assert seen == set(EVERYTHING), set(EVERYTHING) - seen
    return True


if __name__ == "__main__":
    check_lists()
    for s, q in zip(STEPS, SCENES):
        print(f"{STEPS.index(s) + 1:2d} {s.phase} {s.title:38s} {q.take:6.1f} s  {len(q.moves)} moves  {len(s.shows)} parts")
    print(f"{len(STEPS)} steps, {sum(q.take for q in SCENES):.0f} s, {sum(len(q.moves) for q in SCENES)} movements")
