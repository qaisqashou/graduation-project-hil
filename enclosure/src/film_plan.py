"""The assembly film as data: every part, every movement, every scene. No Blender and no CAD in here.

The movement check (film_moves.py), the storyboard pictures (film_stage.py) and the storyboard itself (film_book.py) all read this file.
Names of parts are the ones of box_together.py and parts_scene.py. Places are millimetres, measured from the final place of a part.
Times are seconds. The camera stands at an angle around its aim: 0 is the front of the box, 90 its right side, 180 the rear.
"""
import hashlib
import json
from dataclasses import dataclass, field, replace
from math import cos, radians, sin
from pathlib import Path

import numpy as np

FPS, SIZE = 30, (1920, 1080)
OUT = Path(__file__).resolve().parents[1] / "out/06_film"
PARTS_FILE = OUT / "parts.json"                                        # written by film_stage.py build: size and place of every part, from the 3D models


def some(name, *numbers):
    return [f"{name} {i}" for i in numbers]


WALLS = ("front", "rear", "left", "right")
SIDES = ("front left", "front right", "rear left", "rear right")


# ------------------------------------------------------------------ groups of parts
PINS = {w: some(f"pin {w}", 1, 2) for w in WALLS}
SEAM_NUTS = {w: some(f"seam nut {w}", 1, 2, 3) for w in WALLS}
SEAM_SCREWS = {w: some(f"seam screw {w}", 1, 2, 3) for w in WALLS}
CORNER_NUTS = {s: [f"lid nut {s} 1", f"lid nut {s} 3"] for s in ("left", "right")}
BEAM_NUTS = {s: [f"lid nut {s} 2", f"lid nut {s} 4"] for s in ("left", "right")}
PLATE_SCREWS = {w: some(f"{w} plate screw", 1, 2, 3, 4) for w in ("front", "right", "rear")}
BOARD_SCREWS = {"aurelia": some("board screw aurelia", 0, 1, 2, 3), "detector": some("board screw detector", 4, 5, 6, 7), "relay": some("board screw relay", 8, 9)}
LEGS = {"left": some("left leg", *range(1, 6)), "right": some("right leg", *range(1, 7))}
TRAY_SCREWS = {s: some(f"{s} tray screw", 1, 2, 3) for s in ("left", "right")}
LID_SCREWS = {s: some(f"lid screw {s}", 1, 2, 3, 4) for s in ("left", "right")}
JOINT_SCREWS = {s: some(f"lid joint screw {s}", 1, 2) for s in ("left", "right")}
JOINT_NUTS = {s: some(f"lid joint nut {s}", 1, 2) for s in ("left", "right")}
CORNER_FEET = [f"corner foot {s}" for s in SIDES]
STRAPS = [*some("strap", 1, 2, 3), "square strap", *some("middle foot", 1, 2)]
FLOOR_SCREWS = some("floor screw", *range(1, 13))
PUSH_PINS, CARD_SCREWS = some("push pin", 1, 2, 3, 4), some("card screw", 1, 2, 3, 4)
CLAMPS, CLAMP_SCREWS, COVER_SCREWS, BEAM_SCREWS = some("clamp", 1, 2), some("clamp screw", 1, 2), some("cover screw", 1, 2, 3, 4), some("beam screw", 1, 2)
BOARDS = ["Aurelia board", "AC detector", "Relay board", "Arduino Mega", "Breadboard", "display card"]
CABLES = ["mains cable", "USB cable"]                                   # only in Blender: round cables outside the box, and the plug on Power Input

FRONT_LEFT = ["box front left", *SEAM_NUTS["front"], *SEAM_NUTS["left"], *PINS["front"], *PINS["left"], "lid nut left 1"]
REAR_LEFT = ["box rear left", *SEAM_NUTS["rear"], *PINS["rear"], "lid nut left 3"]
FRONT_RIGHT = ["box front right", *SEAM_NUTS["right"], *PINS["right"], "lid nut right 1"]
REAR_RIGHT = ["box rear right", "lid nut right 3"]
LEFT_HALF = FRONT_LEFT + REAR_LEFT + SEAM_SCREWS["left"]
RIGHT_HALF = FRONT_RIGHT + REAR_RIGHT + SEAM_SCREWS["right"]
WALL_BOX = LEFT_HALF + RIGHT_HALF + SEAM_SCREWS["front"] + SEAM_SCREWS["rear"]
FLOOR = STRAPS + CORNER_FEET + FLOOR_SCREWS
DISPLAY_UNIT = ["display front", *PUSH_PINS, "display card", *CARD_SCREWS]
GLAND_UNIT = ["gland plate", "cable gland", "gland nut"]
SHELL = WALL_BOX + FLOOR + DISPLAY_UNIT + PLATE_SCREWS["front"] + ["USB plate"] + PLATE_SCREWS["right"] + GLAND_UNIT + PLATE_SCREWS["rear"]
LEFT_TRAY = ["left tray", *LEGS["left"], "Aurelia board", *BOARD_SCREWS["aurelia"], "AC detector", *BOARD_SCREWS["detector"]]
RIGHT_TRAY = ["right tray", *LEGS["right"], "Relay board", *BOARD_SCREWS["relay"], "Arduino Mega", *CLAMPS, *CLAMP_SCREWS, "Breadboard"]
TRAYS = LEFT_TRAY + TRAY_SCREWS["left"] + RIGHT_TRAY + TRAY_SCREWS["right"]
COVER = ["mains cover", *COVER_SCREWS]
BEAM = ["beam", *BEAM_NUTS["left"], *BEAM_NUTS["right"]]
HALF_LID = {s: [f"lid front {s}", f"lid rear {s}", *JOINT_NUTS[s], *JOINT_SCREWS[s]] for s in ("left", "right")}
LID = HALF_LID["left"] + HALF_LID["right"] + LID_SCREWS["left"] + LID_SCREWS["right"]
OPEN_BOX = SHELL + TRAYS + ["mains cable"] + COVER
CLOSED = OPEN_BOX + BEAM + BEAM_SCREWS + LID
EVERYTHING = CLOSED + ["USB plug", "USB cable"]
PIECES = [n for n in EVERYTHING if n not in CABLES]                     # every part without the two cables
NOT_IN_FILM = {"5 V jack": "not chosen yet. The model has only a block that keeps its place free"}


# ------------------------------------------------------------------ why something comes before something else
KINDS = {"!": ("must", "the other way round the part doesn't get in any more"), "=": ("holds", "one part is fastened to the other one"), "~": ("easier", "the other way round is possible too")}


def why(text):
    """'!the tray covers them' -> ('!', 'the tray covers them')"""
    return text[0], text[1:]


# ------------------------------------------------------------------ places on a way
@dataclass(frozen=True)
class At:
    """A place on the way of a group: moved by mm, and turned by degrees around x, y, z through a point (without one: the middle of the group)."""
    by: tuple = (0, 0, 0)
    turn: tuple = (0, 0, 0)
    about: tuple = None


@dataclass
class Move:
    key: str                # short name, used by `needs`
    what: str               # what happens, in words
    parts: list
    way: list               # from the start to the final place, which is added by itself. Places as At or (x, y, z)
    at: float               # seconds after the start of the scene
    take: float             # seconds on the way
    gap: float = 0.0        # seconds between one part and the next one
    needs: dict = field(default_factory=dict)          # key of an earlier move -> why: a sign of KINDS and a few words. film_moves.py tests every "!"
    turns: float = 0.0      # screws and nuts: turns on the last part of the way, clockwise seen from the head
    appear: float = None    # seconds after the start of the scene; without it the parts are there from the start
    with_it: list = field(default_factory=list)        # parts that only ride along, for example screws that wait behind their holes
    out: bool = False       # goes the other way: from the final place to the first one

    def places(self):
        q = [w if isinstance(w, At) else At(w) for w in self.way]
        return q[::-1] if self.out else q + [At()]

    def end(self):
        return self.at + self.take + self.gap * (len(self.parts) - 1 if self.gap else 0)


@dataclass
class Cam:
    t: float
    aim: tuple
    angle: float
    up: float
    far: float
    lens: float = 50


@dataclass
class Label:
    """A name with a thin line to a part. spot: middle of the text, as parts of the picture from the left and from the top."""
    text: str
    to: object              # name of a part, (name, (x, y, z) from its middle), (name, (x, y, z), "box"): a point of the finished box that moves with the part, or only the point
    spot: tuple
    t: tuple = (0.0, 99.0)
    small: str = ""


@dataclass
class Size:
    """A dimension line between two points. off: how far it is moved away from them, in mm."""
    text: str
    a: tuple
    b: tuple
    off: tuple = (0, 0, 0)
    t: tuple = (0.0, 99.0)


@dataclass
class Scene:
    key: str
    title: str
    sub: str
    take: float
    shows: list
    moves: list
    cams: list
    purpose: str
    light: str
    enter: str                                         # transition into this scene
    floor: float = -11.0                               # height of the stage. None: the camera looks from below, so there is none
    hold: list = field(default_factory=list)           # (parts, place): where a group waits during the whole scene
    labels: list = field(default_factory=list)
    sizes: list = field(default_factory=list)
    marks: list = field(default_factory=list)          # (pieces of holders.py, colour, from, to)
    frames: tuple = (0.0, 0.5, 1.0)                    # which moments the storyboard shows, as parts of the scene
    camera: str = ""                                   # the camera in words
    inset: tuple = None                                # (Cam, from, to, caption, middle of the circle in the picture): a round detail picture
    table: dict = field(default_factory=dict)          # part -> place on a table, for the two scenes that show single parts
    slide: tuple = (0.05, 0.05)                        # everything moves this much to the right and up in the picture: room for the title
    screen: tuple = None                               # (from, to): when the display is lit. None: dark, because nothing is connected yet
    flows: bool = False                                # no cut: the camera goes on from the last place of the scene before


# ------------------------------------------------------------------ the big exploded view: how far every part moves away
def exploded():
    """Part -> two ways in mm. First everything leaves the box up, down or to the outside. Then the four sections move apart, and what hangs above them moves along."""
    out = {}

    def put(names, *by):
        out.update({n: by for n in names})
    front, right, feet, tray, board, cover, beam, lid = -45, 50, -62, 150, 222, 300, 362, 424
    put(FRONT_LEFT + FRONT_RIGHT, 0, front, 0)
    put(REAR_LEFT + REAR_RIGHT, 0, 0, 0)
    for n in RIGHT_HALF:
        out[n] = (right, out.get(n, (0, 0, 0))[1], 0)
    for w, (x, y) in {"front": (right / 2, front), "rear": (right / 2, 0), "left": (0, front / 2), "right": (right, front / 2)}.items():
        put(PINS[w], x, y, 0)
    for w, by in {"front": (right, front, 0), "rear": (right, 0, 0), "left": (0, 0, 0), "right": (right, 0, 0)}.items():
        put(SEAM_SCREWS[w], *by)                                                     # they stay in the section where their heads are. In the gap one sees their tips
    put(STRAPS, right / 2, front / 2, feet)
    for s in SIDES:
        put([f"corner foot {s}"], right * ("right" in s), front * ("front" in s), feet)
    put(FLOOR_SCREWS, right / 2, front / 2, 104)                                    # below the legs of the trays
    put(["display front"], 0, -165, 0), put(PUSH_PINS, 0, -142, 0), put(["display card"], 0, -112, 0), put(CARD_SCREWS, 0, -84, 0), put(PLATE_SCREWS["front"], 0, -192, 0)
    put(["USB plate"], right + 62, 0, 0), put(PLATE_SCREWS["right"], right + 88, 0, 0), put(["USB plug"], right + 128, 0, 0)
    put(["gland plate"], 0, 60, 0), put(["cable gland"], 0, 100, 0), put(["gland nut"], 0, 28, 0), put(PLATE_SCREWS["rear"], 0, 84, 0)
    put(["left tray"], 0, 0, tray), put(["right tray"], right, 0, tray)
    put(LEGS["left"], 0, 0, tray - 26), put(LEGS["right"], right, 0, tray - 26)
    put(TRAY_SCREWS["left"], 0, 0, tray + 46), put(TRAY_SCREWS["right"], right, 0, tray + 46)
    put(["Aurelia board", "AC detector"], 0, 0, board), put(["Relay board", "Arduino Mega"], right, 0, board), put(["Breadboard"], right, 0, tray + 36)
    put(BOARD_SCREWS["aurelia"] + BOARD_SCREWS["detector"], 0, 0, board + 34), put(BOARD_SCREWS["relay"], right, 0, board + 34)
    put(CLAMPS, right, 0, board + 20), put(CLAMP_SCREWS, right, 0, board + 40)
    put(["mains cover"], 0, 0, cover), put(COVER_SCREWS, 0, 0, cover + 62)
    put(["beam"], right / 2, 0, beam), put(BEAM_SCREWS, right / 2, 0, beam + 24)
    put(BEAM_NUTS["left"], right / 2 - 26, 0, beam), put(BEAM_NUTS["right"], right / 2 + 26, 0, beam)
    for s, x in (("left", 0), ("right", right)):
        put([f"lid front {s}", *JOINT_NUTS[s]], x, front, lid), put([f"lid rear {s}", *JOINT_SCREWS[s]], x, 0, lid)
        for i, n in enumerate(LID_SCREWS[s]):
            put([n], x, front * (i < 2), lid + 34)
    then = {n: np.zeros(3) for n in out}
    for n in out:
        x = right if n in RIGHT_HALF + RIGHT_TRAY + TRAY_SCREWS["right"] + LID_SCREWS["right"] + HALF_LID["right"] + ["USB plate", "USB plug", *PLATE_SCREWS["right"]] or "right" in n and "foot" in n else 0
        between = [*PINS["front"], *PINS["rear"], *SEAM_SCREWS["front"], *SEAM_SCREWS["rear"], *STRAPS, *FLOOR_SCREWS, "beam", *BEAM_SCREWS, *BEAM_NUTS["left"], *BEAM_NUTS["right"]]
        then[n] = np.array([right / 2 if n in between else x, out[n][1] if n in WALL_BOX + STRAPS + FLOOR_SCREWS + LID + CORNER_FEET else 0, 0], float)
        if n in BEAM_NUTS["left"] + BEAM_NUTS["right"] + [q for w in WALLS for q in SEAM_SCREWS[w]]:      # sideways only when the screws above are out
            then[n] = np.array([*out[n][:2], 0], float)
    return {n: (np.array(v, float) - then[n], then[n]) for n, v in out.items()}


def table(rows):
    """Places on a table for single parts. rows: (names, x, y, step in x, step in y): the middle of the first part, then the step to the next one."""
    return {n: (x + i * dx, y + i * dy) for names, x, y, dx, dy in rows for i, n in enumerate(names)}


ALL_SCREWS = [*(n for w in WALLS for n in SEAM_SCREWS[w]), *FLOOR_SCREWS, *(n for s in ("left", "right") for n in LID_SCREWS[s] + JOINT_SCREWS[s] + TRAY_SCREWS[s]), *BEAM_SCREWS,
              *(n for w in PLATE_SCREWS.values() for n in w), *CARD_SCREWS, *CLAMP_SCREWS, *BOARD_SCREWS["relay"], *COVER_SCREWS[1:]]
NYLON = BOARD_SCREWS["aurelia"] + BOARD_SCREWS["detector"] + COVER_SCREWS[:1]
ALL_NUTS = [*(n for w in WALLS for n in SEAM_NUTS[w]), *(n for s in ("left", "right") for n in CORNER_NUTS[s] + BEAM_NUTS[s] + JOINT_NUTS[s])]
ALL_PINS = [n for w in WALLS for n in PINS[w]]
PRINTS = [*(f"box {s}" for s in SIDES), *(f"lid {s}" for s in SIDES), "beam", "left tray", "right tray", "mains cover", "display front", "USB plate", "gland plate",
          *STRAPS, *CORNER_FEET, *LEGS["left"], *LEGS["right"], *CLAMPS, *ALL_PINS, *PUSH_PINS]
PRINT_TABLE = table([
    (["lid rear left", "lid rear right", "box rear left", "box rear right"], -408, 196, 272, 0),
    (["lid front left", "lid front right", "box front left", "box front right"], -408, 28, 272, 0),
    (["left tray"], -418, -154, 0, 0), (["right tray"], -170, -154, 0, 0), (["mains cover"], 74, -133, 0, 0),
    (["beam"], 74, -258, 0, 0),
    (["display front"], 266, -66, 0, 0), (["gland plate"], 384, -70, 0, 0), (["USB plate"], 486, -58, 0, 0),
    (some("strap", 1, 2, 3), 218, -136, 30, 0), (["square strap"], 326, -136, 0, 0), (some("middle foot", 1, 2), 372, -136, 27, 0), (CORNER_FEET, 432, -136, 27, 0),
    (LEGS["left"] + LEGS["right"], 212, -180, 20, 0), (CLAMPS, 440, -180, 18, 0), (PUSH_PINS, 476, -180, 14, 0),
    (ALL_PINS, 212, -200, 20, 0),
    (ALL_NUTS, 212, -218, 11.5, 0), (ALL_SCREWS[:34], 212, -234, 9.2, 0), (ALL_SCREWS[34:], 212, -250, 9.2, 0), (NYLON, 380, -202, 9.2, 0)])
BOARD_TABLE = table([(["Aurelia board"], -800, 0, 0, 0), (["AC detector"], -520, 0, 0, 0), (["Relay board"], -210, 0, 0, 0), (["Arduino Mega"], 110, 0, 0, 0), (["Breadboard"], 430, 0, 0, 0), (["display card"], 740, 0, 0, 0)])

# ------------------------------------------------------------------ the scenes
TILT = (0, 248.34, 31.0)                                               # lower rear edge of the Arduino: it turns around this line
RIGHT_OPEN, LID_UP = (72, 0, 0), 172
STUDIO = "Three soft lamps: main light from the left of the camera, weak light from its right, edge light from behind"      # film_stage.py, lights()

SCENES = [
    Scene("box", "HIL bench box", "How it goes together", 5, [n for n in CLOSED if n not in CABLES], [], [Cam(0, (246, 146, 42), -34, 20, 1230, 58), Cam(5, (246, 146, 42), -20, 23, 1120, 58)],
          "Shows the finished product first, so the viewer knows the goal", STUDIO + ". Light grey studio. The screen is on", "Fade in from white, 0.6 s",
          camera="Front left, a little above. Turns 14° to the right and comes closer", frames=(0.5,), screen=(-9, 99)),

    Scene("explode", "Every part", f"{len(PIECES)} parts, one box", 9, PIECES, [Move("explode", "All parts leave the box at the same time and stop above, below and beside it", PIECES, [], 0.4, 3.0, out=True)],
          [Cam(0, (246, 146, 42), -20, 23, 1120, 58), Cam(2.9, (290, 110, 226), -25, 19, 2640, 62), Cam(9, (290, 110, 226), -15, 20, 2560, 62)],
          "Complete exploded view: the viewer sees all parts and how they are stacked", STUDIO + ". The screen goes off when the box opens", "Same camera position as scene 1, no cut",
          floor=-140, camera="Goes back while the box opens, then turns 10° slowly", frames=(0.18, 0.8), slide=(0.0, 0.03), screen=(-9, 0.4), flows=True,
          labels=[Label("Lid", "lid rear left", (0.19, 0.11), (3.4, 9), "4 parts"), Label("Mains cover", "mains cover", (0.15, 0.27), (3.6, 9)), Label("Main board", "Aurelia board", (0.13, 0.41), (3.8, 9)),
                  Label("Left tray", "left tray", (0.13, 0.55), (4.0, 9)), Label("Display", "display front", (0.15, 0.70), (4.2, 9), "card, front, 4 buttons"),
                  Label("Beam", "beam", (0.80, 0.16), (3.4, 9)), Label("AC detector", "AC detector", (0.86, 0.28), (3.6, 9)), Label("Arduino Mega", ("Arduino Mega", (34, -16, 0)), (0.87, 0.39), (3.8, 9)), Label("Relay board", "Relay board", (0.88, 0.49), (4.0, 9), "16 relays"),
                  Label("Breadboard", ("Breadboard", (60, 0, 0)), (0.88, 0.60), (4.2, 9)), Label("Right tray", ("right tray", (412, 10, 18), "box"), (0.87, 0.69), (4.2, 9)), Label("Box", "box front right", (0.84, 0.82), (4.4, 9), "4 sections"), Label("Straps and feet", "corner foot front right", (0.775, 0.93), (4.4, 9))]),

    Scene("prints", "Printed parts", "50 prints · 76 screws of one size · 24 nuts", 6, PRINTS + ALL_SCREWS + NYLON + ALL_NUTS, [], [Cam(0, (0, -30, 0), 0, 82, 2230, 50), Cam(6, (0, -30, 0), 0, 82, 2130, 50)],
          "Shows each printed part alone, and that one screw size is enough for the whole box", STUDIO + ". The flat parts have only short shadows", "Dissolve 0.4 s to a white table, seen from above",
          floor=0, table=PRINT_TABLE, camera="From above, very slow push in", frames=(0.5,),
          slide=(0.0, 0.05),
          labels=[Label("Lid", "lid rear left", (0.07, 0.17), (0.6, 6), "4 parts"), Label("Box", "box rear right", (0.93, 0.17), (0.6, 6), "4 sections"), Label("2 trays", "left tray", (0.07, 0.52), (1.0, 6), "PETG, PLA"), Label("Mains cover", ("mains cover", (190, 165, 78.1), "box"), (0.67, 0.89), (1.0, 6), "ABS"),
                  Label("Nuts", ALL_NUTS[-1], (0.93, 0.60), (1.4, 6), "M3"), Label("Screws", ALL_SCREWS[33], (0.93, 0.74), (1.4, 6), "all M3 × 10")]),

    Scene("boards", "The electronics", "Six real parts of the test bench", 15, BOARDS, [],
          [Cam(0, (-806, 4, 14), -18, 36, 490, 50), Cam(2.0, (-794, 4, 14), -10, 37, 470, 50), Cam(2.8, (-524, 2, 10), -12, 38, 440, 50), Cam(4.5, (-516, 2, 10), -6, 38, 430, 50), Cam(5.3, (-216, 2, 10), -8, 36, 470, 50), Cam(7.3, (-204, 2, 10), 2, 37, 455, 50),
           Cam(8.1, (105, 2, 8), 0, 38, 380, 50), Cam(9.9, (115, 2, 8), 6, 38, 372, 50), Cam(10.7, (425, 2, 4), 2, 38, 420, 50), Cam(12.3, (435, 2, 4), 6, 38, 414, 50), Cam(13.1, (736, 0, 22), -6, 20, 350, 50), Cam(15, (744, 0, 22), 4, 20, 338, 50)],
          "Introduces the components that the box is made for, with their real photos", STUDIO + ". The screen of the display card lights up when the camera arrives", "Dissolve 0.4 s to the same table with the six parts",
          floor=0, table=BOARD_TABLE, camera="Slides along the row from left to right and stops almost 2 s at each part", frames=(0.08, 0.245, 0.425, 0.6, 0.77, 0.96), screen=(13.1, 99),
          labels=[Label("Main board", (-776, 52, 26), (0.80, 0.17), (0.3, 2.1), "Nuova Simonelli Aurelia Plus"), Label("AC detector", (-504, 40, 10), (0.74, 0.17), (2.7, 4.6), "8 channels, 220 V"), Label("Relay board", (-196, 24, 20), (0.76, 0.15), (5.2, 7.4), "16 relays"),
                  Label("Arduino Mega 2560", (128, 14, 6), (0.78, 0.15), (8.0, 10.0), "runs the test"), Label("Breadboard", (470, 14, 10), (0.78, 0.15), (10.6, 12.4), "830 holes"), Label("Display card", (778, -12, 34), (0.82, 0.14), (13.0, 15), "screen and 4 buttons")],
          sizes=[Size("132", (-866, -80.5, 0), (-734, -80.5, 0), (0, -12, 0), (0.4, 2.1)), Size("161", (-866, -80.5, 0), (-866, 80.5, 0), (-12, 0, 0), (0.4, 2.1)), Size("57", (-548.5, -70, 0), (-491.5, -70, 0), (0, -11, 0), (2.9, 4.6)), Size("140", (-548.5, -70, 0), (-548.5, 70, 0), (-11, 0, 0), (2.9, 4.6)),
                 Size("180", (-300, -40, 0), (-120, -40, 0), (0, -12, 0), (5.4, 7.4)), Size("80", (-300, -40, 0), (-300, 40, 0), (-12, 0, 0), (5.4, 7.4)), Size("102", (59, -27, 0), (161, -27, 0), (0, -11, 0), (8.2, 10.0)), Size("54", (59, -27, 0), (59, 27, 0), (-11, 0, 0), (8.2, 10.0)),
                 Size("166", (347, -28, 0), (513, -28, 0), (0, -11, 0), (10.8, 12.4)), Size("56", (347, -28, 0), (347, 28, 0), (-11, 0, 0), (10.8, 12.4)), Size("100", (690, -12, 0), (790, -12, 0), (0, -9, 0), (13.2, 15)), Size("46", (690, -12, 0), (690, -12, 46), (-9, 0, 0), (13.2, 15))]),

    Scene("joint", "Nuts and pins", "16 nuts · 8 pins", 11, FRONT_LEFT,
          [Move("nuts", "Nuts slide into six-sided pockets, by hand", [*SEAM_NUTS["front"], *SEAM_NUTS["rear"]], [(-34, 0, 0)], 1.0, 0.8, 0.28),
           Move("nuts side", "The same in the left and the right wall", [*SEAM_NUTS["left"], *SEAM_NUTS["right"]], [(0, -34, 0)], 1.0, 0.8, 0.28),
           Move("pins", "Printed pins go into the sockets beside them", [*PINS["front"], *PINS["rear"]], [(36, 0, 0)], 4.9, 0.9, 0.35),
           Move("pins side", "The same in the left and the right wall", [*PINS["left"], *PINS["right"]], [(0, 36, 0)], 4.9, 0.9, 0.35),
           Move("nuts left corners", "One nut slides into each corner post, for the lid", CORNER_NUTS["left"], [(26, 0, 0)], 8.7, 0.9, 0.28), Move("nuts right corners", "The same at the right side", CORNER_NUTS["right"], [(-26, 0, 0)], 8.7, 0.9, 0.28)],
          [Cam(0, (236, 6, 46), 222, 24, 330, 50), Cam(3.0, (238, 6, 46), 214, 24, 315, 50), Cam(4.8, (244, 6, 46), 146, 22, 315, 50), Cam(7.1, (246, 6, 44), 140, 22, 305, 50), Cam(8.4, (14, 12, 78), 132, 32, 210, 50), Cam(11, (12, 10, 80), 124, 34, 190, 50)],
          "Connection detail: how a seam is held (nuts) and lined up (pins), and where the nuts for the lid go", STUDIO + ". They stand close, so the pockets are not black", "Cut",
          floor=-3, camera="Close-up at the front seam, from inside. Turns 74° around the post, from the nut side to the pin side, then slides to the corner post", frames=(0.045, 0.325, 0.64, 0.795), slide=(-0.02, 0.04),
          labels=[Label("M3 nut", ("seam nut front 3", (-2.2, 0, 0)), (0.22, 0.22), (0.3, 3.6), "in a pocket of 5.8"), Label("Pin", "pin front 2", (0.20, 0.26), (4.6, 7.2), "lines up both halves"), Label("M3 nut", ("lid nut left 1", (3, 0, 0)), (0.20, 0.26), (8.3, 11), "one in each corner post")]),

    Scene("sides", "Front and rear sections", "6 × M3 × 10", 7, LEFT_HALF + RIGHT_HALF,
          [Move("left side", "The rear left section slides to the front one", [*REAR_LEFT, *SEAM_SCREWS["left"]], [(0, 80, 0)], 0.8, 1.5, needs={"nuts side": "~easier on the table", "pins side": "!they stand inside both sections"}),
           Move("right side", "The rear right section slides to the front one", [*REAR_RIGHT, *SEAM_SCREWS["right"]], [(0, 80, 0)], 1.1, 1.5, needs={"nuts side": "~easier on the table", "pins side": "!they stand inside both sections"}),
           Move("screws left", "Three screws from the rear section into the nuts", SEAM_SCREWS["left"], [(0, 48, 0)], 3.0, 1.1, 0.3, {"left side": "=they hold both sections"}, 4),
           Move("screws right", "The same on the right", SEAM_SCREWS["right"], [(0, 48, 0)], 3.3, 1.1, 0.3, {"right side": "=they hold both sections"}, 4)],
          [Cam(0, (282, 160, 36), 24, 40, 1290, 52), Cam(7, (282, 140, 36), 12, 44, 1180, 52)], "Shows how the four sections become a left and a right half", STUDIO, "Cut, same turning direction of the camera",
          camera="From the front right and above, slow push in", frames=(0.06, 0.5, 1.0), hold=[(RIGHT_HALF, At(RIGHT_OPEN))],
          labels=[Label("Rear left", "box rear left", (0.13, 0.17), (0.3, 3.2), "218 deep"), Label("Front left", "box front left", (0.08, 0.60), (0.3, 3.2), "82 deep"), Label("3 screws", "seam screw left 3", (0.10, 0.36), (2.8, 4.4), "M3 × 10"), Label("3 screws", "seam screw right 3", (0.945, 0.12), (2.8, 4.4), "M3 × 10")]),

    Scene("halves", "Left and right half", "6 × M3 × 10", 7, WALL_BOX,
          [Move("halves", "The right half slides to the left one", RIGHT_HALF, [RIGHT_OPEN], 0.4, 1.5,
                needs={"screws left": "~each side is one piece first", "screws right": "~each side is one piece first", "nuts": "~easier on the table", "pins": "!they stand inside both halves"}),
           Move("screws middle", "Three screws at the front and three at the rear, from the right half", [*SEAM_SCREWS["front"], *SEAM_SCREWS["rear"]], [(48, 0, 0)], 2.1, 1.1, 0.22, {"halves": "=they hold both halves"}, 4, appear=1.75)],
          [Cam(0, (282, 140, 36), 12, 44, 1180, 52), Cam(7, (250, 136, 40), -8, 42, 1240, 52)], "Closes the last open seam. Now the walls are one box", STUDIO, "No cut, the camera keeps moving",
          camera="Goes on turning, 20° to the left, and goes back a little", frames=(0.0, 0.43, 1.0), slide=(0.07, 0.10), flows=True,
          labels=[Label("6 screws", "seam screw rear 3", (0.76, 0.055), (1.9, 3.9), "from the right half")],
          sizes=[Size("500", (-4, -4, -3), (496, -4, -3), (0, -34, 0), (4.4, 7)), Size("300", (496, -4, 94), (496, 296, 94), (30, 0, 0), (4.6, 7)), Size("97", (-4, -4, -3), (-4, -4, 94), (-24, 0, 0), (4.8, 7))]),

    Scene("floor", "Straps and feet", "12 × M3 × 10", 9, WALL_BOX + FLOOR,
          [Move("straps", "Four straps and two middle feet rise to the floor", STRAPS, [(0, 0, -84)], 0.9, 1.4, 0.1, {"screws middle": "=they lie across all floor seams"}),
           Move("corner feet", "Four corner feet are pressed into the corner posts", CORNER_FEET, [(0, 0, -84)], 2.5, 1.1, 0.12),
           Move("floor screws", "Twelve screws go down through the floor", FLOOR_SCREWS, [(0, 0, 122)], 5.2, 1.2, 0.14, {"straps": "=they end in the straps"}, 4, appear=4.4)],
          [Cam(0, (246, 140, 10), 22, -30, 1120, 50), Cam(3.6, (246, 140, 10), 30, -24, 1120, 50), Cam(5.4, (246, 146, 20), 24, 42, 1120, 50), Cam(9, (246, 146, 10), 14, 50, 1030, 50)],
          "Shows the side that nobody sees later: the straps tie all four floors together", STUDIO + ". One more lamp from below the front, so the floor is not dark", "Cut to a view from below. The box floats",
          floor=None, camera="Starts below the box, then rises over the front wall and looks inside", frames=(0.04, 0.40, 0.70), slide=(0.06, -0.04),
          labels=[Label("Strap", "strap 1", (0.10, 0.62), (0.3, 3.8), "3 and a square one"), Label("Corner foot", "corner foot front right", (0.87, 0.74), (1.0, 3.9), "pressed in"), Label("12 screws", ("floor screw 8", (0, 0, 6)), (0.20, 0.16), (5.2, 9), "from inside")]),

    Scene("display", "Display", "8 × M3 × 10", 11, WALL_BOX + FLOOR + DISPLAY_UNIT + PLATE_SCREWS["front"],
          [Move("push pins", "Four push pins go into the guides of the display front, from behind", PUSH_PINS, [(0, 42, 0)], 0.6, 0.8, 0.14),
           Move("card", "The display card goes onto its four posts", ["display card", *CARD_SCREWS], [(0, 64, 0)], 2.2, 1.0, appear=1.8, needs={"push pins": "!the card covers them after this"}),
           Move("card screws", "Four screws hold the card, from behind", CARD_SCREWS, [(0, 36, 0)], 3.3, 0.9, 0.14, {"card": "=they hold the card"}, 4),
           Move("display in", "The display front turns around and goes into the front wall", [*DISPLAY_UNIT, *PLATE_SCREWS["front"]], [At((58, -260, 64), (0, 0, 180)), At((20, -170, 30), (0, 0, 60)), At((0, -96, 0), (0, 0, 0))], 5.0, 2.8,
                needs={"card screws": "~easier on the table", "screws middle": "~the walls stand first"}),
           Move("front screws", "Four screws hold the front", PLATE_SCREWS["front"], [(0, -34, 0)], 7.9, 1.0, 0.16, {"display in": "=they hold the display front"}, 4)],
          [Cam(0, (176, -262, 118), -6, 24, 470, 50), Cam(4.4, (176, -262, 116), 8, 22, 450, 50), Cam(7.6, (130, -30, 52), -16, 20, 640, 50), Cam(11, (128, -20, 50), -24, 18, 560, 50)],
          "Builds the only part that the user touches every day, and shows how the display card sits behind it", STUDIO + ". The screen stays dark: no power yet", "Cut",
          camera="Close to the back of the display front, then goes back with it to the front wall", frames=(0.03, 0.2, 0.44, 0.99), slide=(0.07, 0.05),
          labels=[Label("Push pin", "push pin 1", (0.89, 0.56), (0.2, 1.8), "4 printed buttons"), Label("Display card", "display card", (0.89, 0.72), (2.1, 4.9), "100 × 46"), Label("Window", "display front", (0.86, 0.80), (8.2, 11), "screen and 4 buttons")]),

    Scene("plates", "USB plate and cable gland", "8 × M3 × 10", 9, SHELL,
          [Move("usb plate", "The USB plate goes onto the right wall", ["USB plate", *PLATE_SCREWS["right"]], [(74, 0, 0)], 0.5, 1.1, needs={"screws middle": "~the walls stand first"}),
           Move("right screws", "Four screws hold it", PLATE_SCREWS["right"], [(34, 0, 0)], 1.7, 0.9, 0.14, {"usb plate": "=they hold the plate"}, 4),
           Move("gland", "The cable gland goes through its plate, from outside", ["cable gland"], [(0, 62, 0)], 3.4, 0.9, appear=2.5),
           Move("gland nut", "Its nut holds it from inside", ["gland nut"], [(0, -40, 0)], 4.3, 0.9, needs={"gland": "=it runs on the thread of the gland"}, turns=3, appear=2.5),
           Move("gland plate", "The red plate goes onto the rear wall", [*GLAND_UNIT, *PLATE_SCREWS["rear"]], [(0, 92, 0)], 5.5, 1.1, appear=2.5, needs={"gland nut": "~easier on the table", "screws middle": "~the walls stand first"}),
           Move("rear screws", "Four screws hold it", PLATE_SCREWS["rear"], [(0, 34, 0)], 6.8, 0.9, 0.14, {"gland plate": "=they hold the plate"}, 4)],
          [Cam(0, (500, 176, 40), 52, 22, 640, 50), Cam(2.5, (496, 176, 40), 64, 22, 600, 50), Cam(3.5, (42, 330, 54), 152, 22, 620, 50), Cam(9, (48, 306, 50), 164, 20, 560, 50)],
          "Shows both cable entries: low voltage at the right, 220 V alone at the rear", STUDIO + ". They stand still while the camera goes around the corner", "Cut",
          camera="Turns around the rear right corner, from the right wall to the rear wall. A round detail picture shows the nut from inside", frames=(0.04, 0.38, 0.51, 1.0), slide=(0.06, 0.06),
          inset=(Cam(0, (47, 381, 48), 38, 36, 190, 50), 3.9, 5.6, "The nut, from inside", (0.245, 0.50)),
          labels=[Label("USB plate", "USB plate", (0.86, 0.17), (0.3, 2.9), "opening 14.5 × 13.5"), Label("Cable gland", "cable gland", (0.89, 0.62), (3.6, 9), "M20 × 1.5"), Label("Gland plate", ("gland plate", (-24, 0, 22)), (0.89, 0.15), (3.6, 9), "ABS, only for 220 V")]),

    Scene("left tray", "Left tray", "Main board and AC detector · 8 nylon screws", 12, LEFT_TRAY,
          [Move("left legs", "Five legs are pressed into the tray from below", LEGS["left"], [(0, 0, -46)], 0.5, 0.8, 0.1),
           Move("main board", "The main board comes down into its corner stop", ["Aurelia board"], [(0, 0, 100)], 2.2, 1.6),
           Move("main screws", "Four nylon screws hold it", BOARD_SCREWS["aurelia"], [(0, 0, 66)], 4.0, 1.1, 0.2, {"main board": "=they hold the board"}, 4, appear=3.7),
           Move("detector", "The AC detector comes down beside it", ["AC detector"], [(0, 0, 100)], 6.3, 1.4),
           Move("detector screws", "Four nylon screws hold it, all on its 220 V side", BOARD_SCREWS["detector"], [(0, 0, 66)], 7.9, 1.1, 0.2, {"detector": "=they hold the board"}, 4, appear=7.6)],
          [Cam(0, (124, 166, 62), -30, 32, 900, 50), Cam(6.0, (124, 166, 60), -12, 34, 860, 50), Cam(12, (124, 166, 30), 10, 38, 740, 50)],
          "Places the two boards with 220 V. Their screws are white nylon, because metal must stay away from 220 V", STUDIO, "Dissolve 0.4 s to an empty table",
          floor=-60, camera="Slow turn from the front left to the front right", frames=(0.07, 0.5, 1.0), slide=(0.06, 0.06),
          marks=[("aurelia stop", "hold", 1.2, 4.2), ("aurelia pads", "pad", 1.2, 4.2), ("detector stop", "hold", 5.6, 8.0), ("detector pads", "pad", 5.6, 8.0)],
          labels=[Label("Main board", "Aurelia board", (0.15, 0.16), (0.8, 5.8), "132 × 161"), Label("Corner stop", "aurelia stop", (0.13, 0.72), (1.2, 3.5), "sets the place"), Label("AC detector", "AC detector", (0.85, 0.16), (0.8, 12), "57 × 140"), Label("Nylon screw", ("board screw aurelia 0", (0, 0, 6)), (0.13, 0.74), (4.4, 12), "M3 × 10, no metal at 220 V")]),

    Scene("relays", "Right tray: relay board", "16 relays · 2 × M3 × 10", 8, ["right tray", *LEGS["right"], "Relay board", *BOARD_SCREWS["relay"]],
          [Move("right legs", "Six legs are pressed into the tray from below", LEGS["right"], [(0, 0, -46)], 0.4, 0.8, 0.08),
           Move("relay board", "The relay board comes down 3 mm beside its place, then slides to the left under the hook", ["Relay board"], [(3, 0, 92), (3, 0, 0)], 1.9, 2.6),
           Move("relay screws", "Two screws hold its right side", BOARD_SCREWS["relay"], [(0, 0, 62)], 5.3, 1.1, 0.3, {"relay board": "=they hold the board"}, 4, appear=4.9)],
          [Cam(0, (372, 128, 42), -26, 34, 800, 50), Cam(8, (372, 128, 30), -8, 38, 700, 50)], "Shows the board with the 16 relays, and why it needs only two screws: a hook holds its left edge", STUDIO, "Cut, same table",
          floor=-60, camera="Slow turn to the right. A round detail picture shows the hook", frames=(0.02, 0.55, 1.0), slide=(0.09, 0.07),
          marks=[("relay hook", "pad", 1.4, 6.6), ("relay stop", "pad", 1.4, 6.6)], inset=(Cam(0, (262, 127, 33), -158, 15, 66, 50), 2.9, 6.4, "Under the hook", (0.115, 0.36)),
          labels=[Label("Relay board", "Relay board", (0.80, 0.15), (0.8, 8), "16 relays · 180 × 80")]),

    Scene("arduino", "Right tray: Arduino and breadboard", "2 × M3 × 10", 11, RIGHT_TRAY,
          [Move("arduino", "The Arduino goes in tilted by 5°, slides under two hooks at the rear and lies down", ["Arduino Mega"],
                [At((-0.5, -2.3, 100.5), (-5, 0, 0), TILT), At((-0.5, -2.3, 0.5), (-5, 0, 0), TILT), At((-0.3, -1, 0.3), (-4, 0, 0), TILT), At((0, 0, 0.1), (-3, 0, 0), TILT)], 0.7, 2.6),
           Move("clamps", "Two clamps lie over its front edge", CLAMPS, [(0, 0, 58)], 3.7, 0.9, 0.2, {"arduino": "!it can't tilt under the hooks after this"}, appear=3.3),
           Move("clamp screws", "One screw in each clamp", CLAMP_SCREWS, [(0, 0, 54)], 4.9, 1.0, 0.25, {"clamps": "=they hold the clamps"}, 4, appear=4.6),
           Move("breadboard", "The breadboard clicks in between four springs", ["Breadboard"], [(0, 0, 84)], 7.2, 1.6, appear=6.5)],
          [Cam(0, (426, 190, 74), 28, 30, 640, 50), Cam(3.2, (426, 190, 42), 22, 32, 560, 50), Cam(5.9, (426, 184, 36), 14, 35, 520, 50), Cam(7.3, (360, 100, 46), 2, 37, 720, 50), Cam(11, (362, 112, 26), -8, 41, 700, 50)],
          "Shows three ways to hold a part: hooks, clamps and springs", STUDIO, "Cut, closer to the rear of the same tray",
          floor=-60, camera="First close to the Arduino, then forward to the breadboard", frames=(0.02, 0.27, 0.52, 1.0), slide=(0.07, 0.07),
          marks=[("arduino hooks", "hold", 0.3, 6.0), ("arduino stop", "hold", 0.3, 6.0), ("breadboard springs", "hold", 6.4, 10.4), ("breadboard stops", "hold", 6.4, 10.4)], inset=(Cam(0, (389, 248, 33), -106, 14, 66, 50), 1.6, 4.6, "Under two hooks", (0.105, 0.19)),
          labels=[Label("Arduino Mega 2560", "Arduino Mega", (0.80, 0.14), (0.4, 6.0), "102 × 54"), Label("2 clamps", "clamp 2", (0.86, 0.72), (3.8, 6.4), "one screw each"), Label("Breadboard", "Breadboard", (0.89, 0.80), (7.2, 11), "4 springs, no screws")]),

    Scene("trays in", "Trays into the box", "6 × M3 × 10", 8, SHELL + TRAYS,
          [Move("left in", "The loaded left tray comes down into the box", LEFT_TRAY, [(0, 0, 190)], 0.5, 1.8, needs={"main screws": "~easier on the table", "detector screws": "~easier on the table", "left legs": "!they come from below", "floor screws": "!the tray covers them", "rear screws": "~more room while the box is empty"}),
           Move("left tray screws", "Three screws hold it", TRAY_SCREWS["left"], [(0, 0, 92)], 2.6, 1.0, 0.18, {"left in": "=they hold the tray"}, 4, appear=2.3),
           Move("right in", "The loaded right tray comes down", RIGHT_TRAY, [(0, 0, 190)], 3.5, 1.8, needs={"relay screws": "~easier on the table", "clamp screws": "~easier on the table", "breadboard": "~easier on the table", "right legs": "!they come from below", "floor screws": "!the tray covers them", "right screws": "~more room while the box is empty"}),
           Move("right tray screws", "Three screws hold it", TRAY_SCREWS["right"], [(0, 0, 92)], 5.6, 1.0, 0.18, {"right in": "=they hold the tray"}, 4, appear=5.3)],
          [Cam(0, (246, 146, 96), 22, 30, 1330, 52), Cam(8, (246, 146, 50), 4, 42, 1120, 52)], "Brings box and electronics together: the main moment of the film", STUDIO + ". The main light comes from high up, so it also reaches the floor of the box", "Dissolve 0.4 s from the table to the box",
          camera="Starts far and low, so both trays are in the picture. Then rises and looks into the box", frames=(0.05, 0.45, 1.0),
          labels=[Label("Left tray", ("left tray", (30, 52, 18), "box"), (0.12, 0.16), (0.1, 1.6), "220 V side"), Label("Right tray", ("right tray", (95, 10, 0)), (0.935, 0.44), (0.3, 6.0), "5 V side")]),

    Scene("cover", "Mains cable and red cover", "3 × M3 × 10 · 1 nylon screw", 9, OPEN_BOX,
          [Move("mains cable", "The mains cable comes in through the gland, to Power Input", ["mains cable"], [(0, 150, 0)], 0.5, 1.5, needs={"rear screws": "=the gland holds the cable", "left in": "=it ends at the main board"}),
           Move("cover", "The red cover comes down over everything with 220 V", ["mains cover"], [(0, 0, 168)], 2.5, 1.7, needs={"mains cable": "!the cover hides its plug", "left tray screws": "!the cover hides one of them"}),
           Move("cover screws", "Four screws hold it. The one beside the transformer is nylon", COVER_SCREWS, [(0, 0, 76)], 4.7, 1.2, 0.3, {"cover": "=they hold the cover"}, 4, appear=4.4)],
          [Cam(0, (158, 190, 104), -30, 31, 1080, 50), Cam(4.4, (150, 186, 74), -20, 35, 960, 50), Cam(9, (150, 180, 56), -6, 40, 880, 50)], "Safety step: the cover lies over the parts with 220 V. It is no proof of safety: a qualified person checks the box before it gets power", STUDIO, "Cut, closer to the left half",
          camera="Comes closer to the left half, slow turn to the right", frames=(0.05, 0.36, 0.56, 1.0),
          labels=[Label("Mains cable", ("mains cable", (47, 372, 62), "box"), (0.08, 0.42), (0.4, 2.6), "8 thick, 220 V"), Label("Nylon screw", ("mains cover", (20, 103, 78.1), "box"), (0.10, 0.64), (4.7, 9), "beside the transformer"), Label("Mains cover", ("mains cover", (204, 250, 78.1), "box"), (0.84, 0.06), (3.1, 9), "ABS · 4 screws")]),

    Scene("beam", "Beam", "4 nuts · 2 × M3 × 10", 6, OPEN_BOX + BEAM + BEAM_SCREWS,
          [Move("beam nuts left", "Nuts slide into the beam from the side", BEAM_NUTS["left"], [(-30, 0, 0)], 0.5, 0.8, 0.2), Move("beam nuts right", "The same from the other side", BEAM_NUTS["right"], [(30, 0, 0)], 0.7, 0.8, 0.2),
           Move("beam", "The beam goes down onto the two middle posts", BEAM, [(0, 0, 106)], 2.2, 1.4, needs={"beam nuts left": "~easier on the table", "beam nuts right": "~easier on the table", "left tray screws": "~more room without the beam", "right tray screws": "~more room without the beam", "cover screws": "~more room without the beam"}),
           Move("beam screws", "One screw holds each end", BEAM_SCREWS, [(0, 0, 60)], 4.0, 1.0, 0.3, {"beam": "=they hold the beam"}, 4, appear=3.7)],
          [Cam(0, (246, 92, 184), -30, 25, 560, 50), Cam(2.0, (246, 96, 178), -27, 26, 570, 50), Cam(6, (246, 130, 74), -14, 36, 930, 50)], "Shows the part that carries the middle of the lid", STUDIO, "Cut",
          camera="Close to the beam, goes back with it", frames=(0.07, 0.5, 1.0),
          labels=[Label("Beam", "beam", (0.84, 0.06), (0.3, 6), "291 long"), Label("M3 nut", ("lid nut right 2", (4, 0, 4)), (0.86, 0.36), (0.3, 2.2), "4, from the side")]),

    Scene("lid", "Lid", "12 × M3 × 10 · 4 nuts", 11, CLOSED,
          [Move("lid nuts", "Two nuts go into the front part of each half", [*JOINT_NUTS["left"], *JOINT_NUTS["right"]], [(0, -32, 0)], 0.5, 0.7, 0.1),
           Move("lid left", "Front and rear part of the left half meet, upside down", ["lid rear left", *JOINT_SCREWS["left"]], [(0, 62, 0)], 1.5, 1.1, needs={"lid nuts": "~easier before both parts meet"}),
           Move("lid right", "The same with the right half", ["lid rear right", *JOINT_SCREWS["right"]], [(0, 62, 0)], 1.5, 1.1, needs={"lid nuts": "~easier before both parts meet"}),
           Move("joint screws", "Two screws join each half", [*JOINT_SCREWS["left"], *JOINT_SCREWS["right"]], [(0, 40, 0)], 2.8, 0.9, 0.12, {"lid left": "=they hold both parts", "lid right": "=they hold both parts"}, 4),
           Move("left lid on", "The left half turns over and closes the box", HALF_LID["left"], [At((-34, -20, LID_UP), (0, 180, 0)), At((-34, -10, LID_UP), (0, 0, 0)), At((0, 0, 44))], 4.6, 2.6,
                needs={"joint screws": "!not reachable in the closed box", "beam screws": "!the lid covers them", "cover screws": "!the lid covers them", "nuts left corners": "!not reachable in the closed box"}),
           Move("right lid on", "The right half turns over and closes the box", HALF_LID["right"], [At((34, -20, LID_UP), (0, -180, 0)), At((34, -10, LID_UP), (0, 0, 0)), At((0, 0, 44))], 5.0, 2.6,
                needs={"joint screws": "!not reachable in the closed box", "beam screws": "!the lid covers them", "right tray screws": "!the lid covers them", "nuts right corners": "!not reachable in the closed box"}),
           Move("lid screws", "Eight screws close the lid", [*LID_SCREWS["left"], *LID_SCREWS["right"]], [(0, 0, 56)], 8.0, 1.0, 0.13, {"left lid on": "=they hold the lid", "right lid on": "=they hold the lid", "beam screws": "=four of them end in the beam"}, 4, appear=7.7)],
          [Cam(0, (246, 140, 190), 4, 44, 1230, 52), Cam(4.6, (246, 140, 184), -4, 44, 1180, 52), Cam(7.6, (246, 140, 60), -12, 36, 1160, 52), Cam(11, (246, 140, 50), -18, 34, 1080, 52)],
          "Closes the box. The upside-down view shows nuts and screws that are hidden later", STUDIO, "Cut",
          camera="Above the box, then sinks with the lid", frames=(0.05, 0.5, 1.0),
          labels=[Label("Lid, from below", ("lid front left", (-60, 0, 0)), (0.10, 0.36), (0.3, 4.6), "two parts for each half"), Label("8 screws", ("lid screw right 3", (0, 0, 6)), (0.90, 0.10), (8.0, 11), "only with a tool")]),

    Scene("end", "HIL bench box", "500 × 300 × 108 mm", 13, EVERYTHING,
          [Move("usb", "The USB cable goes through the closed wall, straight into the Arduino", ["USB plug", "USB cable"], [(118, 0, 0)], 0.6, 1.5, needs={"clamp screws": "=it ends in the Arduino", "right screws": "=the opening guides the plug", "lid screws": "~shown last, because it works with the lid closed"})],
          [Cam(0, (470, 180, 44), 58, 20, 620, 50), Cam(2.8, (440, 176, 44), 50, 20, 680, 50), Cam(5.0, (246, 146, 40), 28, 24, 1230, 56), Cam(13, (246, 146, 40), -38, 24, 1180, 56)],
          "Product showcase: USB with the lid closed, then the finished box with its size", STUDIO + ". The screen lights up when the box is complete", "Cut to the right wall. At the end fade to white, 0.8 s",
          camera="Close-up at the USB plate, then goes back and turns 66° around the front", frames=(0.05, 0.52, 0.94), screen=(4.6, 99),
          labels=[Label("USB", "USB plug", (0.925, 0.36), (0.3, 3.2), "with the lid closed")],
          sizes=[Size("500", (-4, -4, -11), (496, -4, -11), (0, -36, 0), (5.2, 8.4)), Size("300", (496, -4, -11), (496, 296, -11), (36, 0, 0), (5.4, 8.4)), Size("108", (-4, -4, -11), (-4, -4, 97), (-26, 0, 0), (5.6, 8.4))]),
]


# ------------------------------------------------------------------ where a part is at a moment
def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def shift(by):
    m = np.eye(4)
    m[:3, 3] = by
    return m


def turned(turn):
    m = np.eye(4)
    for k, a in enumerate(turn):
        c, s, (i, j) = cos(radians(a)), sin(radians(a)), [(1, 2), (2, 0), (0, 1)][k]
        r = np.eye(4)
        r[i, i], r[j, j], r[i, j], r[j, i] = c, c, -s, s
        m = r @ m
    return m


def matrix(place, middle):
    about = np.array(place.about if place.about is not None else middle, float)
    return shift(place.by) @ shift(about) @ turned(place.turn) @ shift(-about)


class Poses:
    """Where every part is, at every moment. parts: the content of parts.json."""

    def __init__(self, parts=None):
        self.parts = parts or json.loads(PARTS_FILE.read_text(encoding="utf-8"))
        self.exploded = exploded()
        self.scenes = {s.key: s for s in SCENES}

    def middle(self, names):
        q = [self.parts[n] for n in names if n in self.parts]
        return np.mean([np.min([a["low"] for a in q], 0), np.max([a["high"] for a in q], 0)], 0)

    def seat(self, name, x, y):
        """A single part on a table: turned so that it lies well, its middle at x, y, its lowest point on the table."""
        q = self.parts[name]
        m = turned(q["lie"])
        low, high = np.array(q["low"]), np.array(q["high"])
        corners = np.array([[a, b, c, 1] for a in (low[0], high[0]) for b in (low[1], high[1]) for c in (low[2], high[2])]) @ m.T
        a, b = corners.min(0), corners.max(0)
        return shift((x - (a[0] + b[0]) / 2, y - (a[1] + b[1]) / 2, -a[2])) @ m

    def step(self, move, name, t):
        """The matrix of one move for one of its parts."""
        i = move.parts.index(name)
        done = (t - move.at - (i * move.gap)) / move.take
        if move.key == "explode":
            first, then = self.exploded[name]
            return shift(first * smooth((t - move.at) / (move.take * 0.72)) + then * smooth((t - move.at - move.take * 0.5) / (move.take * 0.5)))
        group = self.middle([name] if move.gap else move.parts)
        places = move.places()
        if len(places) == 2:
            u, legs = smooth(done), [1.0]
        else:                                          # the last short pieces of a way get at least a little time
            long = [max(float(np.linalg.norm(np.subtract(a.by, b.by))), 26.0 if any(np.subtract(a.turn, b.turn)) else 14.0) for a, b in zip(places, places[1:])]
            u, legs = smooth(done), [v / sum(long) for v in long]
        k = 0
        while k < len(legs) - 1 and u > legs[k] + 1e-12:
            u -= legs[k]
            k += 1
        f = min(max(u / legs[k], 0.0), 1.0)
        a, b = places[k], places[k + 1]
        now = At(tuple(np.array(a.by) * (1 - f) + np.array(b.by) * f), tuple(np.array(a.turn) * (1 - f) + np.array(b.turn) * f), a.about if a.about is not None else b.about)
        m = matrix(now, group)
        if move.turns:
            way, left = np.array(places[0].by, float), 1 - smooth(done)
            axis, far = int(np.argmax(np.abs(way))), float(np.abs(way).max())
            near = min(left * far / 12.0, 1.0)                                  # it turns on the last 12 mm
            turn = [0.0, 0.0, 0.0]
            turn[axis] = np.sign(way[axis]) * 360 * move.turns * near            # clockwise, seen from the head
            m = m @ matrix(At(turn=tuple(turn)), self.middle([name]))
        return m

    def pose(self, scene, name, t):
        """4 x 4 matrix in mm, from the final place of a part to where it is now."""
        if name in scene.table:
            return self.seat(name, *scene.table[name])
        m = np.eye(4)
        for move in sorted((q for q in scene.moves if name in q.parts), key=lambda q: len(q.parts)):      # a screw moves inside its unit, and the unit moves in the box
            m = self.step(move, name, t) @ m
        for names, place in scene.hold:
            if name in names:
                m = matrix(place, self.middle(names)) @ m
        return m

    def there(self, scene, name, t):
        """How much of a part is there: 0 hidden, 1 full size. Parts that appear grow for a quarter of a second."""
        if name not in scene.shows:
            return 0.0
        late = [m.appear for m in scene.moves if name in m.parts and m.appear is not None]
        return min(max((t - min(late)) / 0.25, 0.0), 1.0) if late else 1.0

    @staticmethod
    def camera(scene, t):
        """The camera at a moment: smooth between its stops."""
        q = scene.cams
        if t <= q[0].t:
            return q[0]
        for a, b in zip(q, q[1:]):
            if t <= b.t:
                f = (t - a.t) / (b.t - a.t)
                f = smooth(f) if len(q) > 2 else f * f * (3 - 2 * f)
                mix = lambda u, v: u + (v - u) * f
                return Cam(t, tuple(mix(u, v) for u, v in zip(a.aim, b.aim)), mix(a.angle, b.angle), mix(a.up, b.up), mix(a.far, b.far), mix(a.lens, b.lens))
        return q[-1]

    @staticmethod
    def slide(scene, t):
        """How far the picture is moved to the right and up. Without a cut it starts like the scene before."""
        if not scene.flows:
            return scene.slide
        last = next(a for a, b in zip(SCENES, SCENES[1:]) if b.key == scene.key)
        return tuple(a + (b - a) * smooth(t / scene.cams[1].t) for a, b in zip(last.slide, scene.slide))


def jumps():
    """Scenes that say 'no cut' but start with another camera than the one before ended with."""
    return [b.key for a, b in zip(SCENES, SCENES[1:]) if b.flows != ("no cut" in b.enter.lower()) or b.flows and replace(a.cams[-1], t=b.cams[0].t) != b.cams[0]]


def eye(cam):
    """Where the camera stands, seen from its aim, in mm."""
    a, u = radians(cam.angle), radians(cam.up)
    return cam.far * sin(a) * cos(u), -cam.far * cos(a) * cos(u), cam.far * sin(u)


def starts():
    """Scene key -> its start in the film."""
    out, t = {}, 0.0
    for s in SCENES:
        out[s.key] = t
        t += s.take
    return out


def fingerprint():
    """Changes with every change of a part list or a movement, not with a change of a text or a camera. The results of film_moves.py carry it."""
    return hashlib.sha256(repr([(s.key, s.take, s.shows, s.hold, s.moves) for s in SCENES]).encode()).hexdigest()[:12]


def lookprint():
    """Changes with everything that one sees in the film. The results of film_stage.py sight carry it."""
    return hashlib.sha256(repr([replace(s, purpose="", light="", enter="", camera="", frames=()) for s in SCENES]).encode()).hexdigest()[:12]


LENGTH = sum(s.take for s in SCENES)
STEPS = [s.key for s in SCENES[4:-1]]                                   # the scenes with a step number on the screen

# A picture from above for the storyboard. It is not a scene of the film.
PLAN = Scene("plan", "", "", 1, [n for n in SHELL + TRAYS if n not in TRAY_SCREWS["left"] + TRAY_SCREWS["right"]], [], [Cam(0, (246, 146, 40), 0, 89.9, 2050, 92)], "", STUDIO, "", frames=(0.0,), slide=(0, 0),
             labels=[Label("Main board", ("Aurelia board", (20, 0, 0)), (0.075, 0.50)), Label("AC detector", ("AC detector", (0, 30, 0)), (0.075, 0.16)), Label("Left tray", ("left tray", (80, -95, 0)), (0.075, 0.66)), Label("Display card", ("display card", (0, 5, 0)), (0.075, 0.84)),
                     Label("Arduino Mega", "Arduino Mega", (0.92, 0.16)), Label("Relay board", "Relay board", (0.92, 0.42)), Label("Right tray", ("right tray", (95, -60, 0)), (0.92, 0.60)), Label("Breadboard", ("Breadboard", (50, 0, 0)), (0.92, 0.76))],
             sizes=[Size("500", (-4, -4, 94), (496, -4, 94), (0, -22, 0)), Size("300", (496, -4, 94), (496, 296, 94), (20, 0, 0))])
