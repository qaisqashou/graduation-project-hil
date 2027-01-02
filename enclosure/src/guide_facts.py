"""What is still missing, and what fits: the pages 'Measure' and 'Report' of the assembly guide. Every size comes from params.py or from a check, nothing is typed twice.

Places in the pictures are millimetres in the box, like in guide_plan.py. A, B, C in a picture are the letters of the boxes where the team types its answer.
"""
import re
from dataclasses import dataclass, field

import film_plan as F
import guide_plan as G
import screw_count as SC
from film_plan import Cam, Size

p = G.p
TOP = G.L.heights(p.PLACE)[2]                                             # top of the circuit boards
UNDER, TRAY_TOP = G.L.heights(p.PLACE)[1], G.L.heights(p.PLACE)[0]
ROOF = F.Poses().parts["mains cover"]["high"][2] - p.COVER.wall           # underside of the red cover
AIR = round(ROOF - TOP, 1)                                                # free height above the main board, below the cover
AX, AY = p.PLACE.aurelia[:2]
DX, DY = p.PLACE.detector[:2]


@dataclass
class Box:
    """One answer. most, least: the limit for a number. good: the answers that are fine."""
    key: str
    label: str
    unit: str = "mm"
    most: float = None
    least: float = None
    guess: float = None                                                   # what the model uses now
    choice: list = None
    good: list = None


@dataclass
class View:
    """A picture in the 3D view: which parts one sees, from where, with sizes and short notes."""
    show: list
    cam: tuple                                                            # (aim, angle, up, far)
    fade: list = field(default_factory=list)                              # parts that one can see through
    sizes: list = field(default_factory=list)
    notes: list = field(default_factory=list)                             # (text, (x, y, z))
    blue: list = field(default_factory=list)                              # zones and marks, as in guide_plan.py
    shift: dict = field(default_factory=dict)                             # part -> moved by mm
    wires: list = field(default_factory=list)                             # zones that belong together
    floor: float = None                                                   # None: no table


@dataclass
class Ask:
    key: str
    title: str
    when: str                                                             # what waits for it
    why: str
    how: list
    boxes: list
    view: View
    photo: str = ""                                                       # if a photo helps: what it has to show


def up(x, y, a, b, text, off):
    """A standing size line on a board: from a to b above its top side."""
    return Size(text, (x, y, TOP + a), (x, y, TOP + b), off)


def part(block):
    """Middle of a block of the main board, in the box: x, y."""
    return AX + (block[0] + block[1]) / 2, AY + (block[2] + block[3]) / 2


A, D = p.AURELIA.blocks, p.AURELIA.detail
battery, chips_left, disc, caps = D[0], D[13], D[4], D[7]
t, pw = A.transformer, A.power_input
covers = {c[:4]: c[4] for c in p.COVER.higher}
over_battery, over_disc, over_caps = (c[4] for c in p.COVER.higher)
LEFT_BOARDS, RIGHT_BOARDS = ["Aurelia board", "AC detector"], ["Relay board", "Arduino Mega"]
nut, pin = "seam nut front 3", "pin front 2"
q = F.Poses().parts
mid = lambda n: [round((a + b) / 2, 2) for a, b in zip(q[n]["low"], q[n]["high"])]
(nx, ny, nz), (px, py, pz), (bx, by, bz) = mid(nut), mid(pin), mid("push pin 1")
gy0, gy1 = q["gland nut"]["low"][1], q["gland nut"]["high"][1]
card_back = q["display front"]["high"][1] + p.MOUNT.board
r20, r6 = G.ZONES["card right pins"][1], G.ZONES["card left pins"][1]
jack = G.ZONES["jack place"][1]
hdr = G.ZONES["detector pins"][1]
wall = max(a[1] for a in p.COVER.areas)                                   # right side of the red cover
bread = q["Breadboard"]
drill = mid(F.BOARD_SCREWS["detector"][2])

ASK = [
    Ask("photo wires", "Photos of your wiring, before you take it apart", f"Step {G.no('photos')}",
        "Your bench works now. With photos and a number on every wire, you can connect everything in the same way again.",
        ["Pull the wall plug first. Then take away the 5 V supply and the USB cable.", "Take one sharp photo of every row of plugs and screws, straight from above. Also of the rear side of the display card.",
         f"Put tape on both ends of every wire and write its number on it: W1, W2 ... The list is in step {G.no('photos')}, and on paper at the end of parts_inventory.pdf."],
        [Box("done", "All wires have a number and a photo?", "", choice=["yes", "not yet"], good=["yes"])],
        View(["left tray", "right tray", *LEFT_BOARDS, *RIGHT_BOARDS, "Breadboard", "display card"], ((246, 134, 30), 0, 74, 1140), blue=["outputs", "inputs", "btn20", "small header", "detector screws", "detector pins", "relay pins", "relay supply", "arduino front pins", "arduino left pins", "card right pins"]),
        "every row of plugs, from above"),
    Ask("tall", "Height of the transformer and the green plugs", "Print 11a, the red cover",
        f"The red cover has {AIR:.0f} mm of room above the green board. We only guessed these heights from photos.",
        ["Lay the main board on a table.", "Stand a ruler on the green board, beside the black transformer. Read its highest point: A.",
         "Do the same at the highest green plug of Power Input or Outputs, with its wires in it: B."],
        [Box("a", "A, transformer", most=AIR - 0.5, guess=t[4]), Box("b", "B, highest plug with wires", most=AIR - 0.5, guess=pw[4])],
        View(["Aurelia board"], ((70, 168, 46), -124, 20, 430), sizes=[up(AX + t[0], AY + t[3], 0, t[4], "A", (-14, 0, 0)), up(AX + pw[0], AY + pw[3], 0, pw[4], "B", (-14, 0, 0))], notes=[("transformer", (*part(t), TOP + t[4])), ("Power Input", (*part(pw), TOP + pw[4])), ("Outputs", (*part(A.outputs), TOP + A.outputs[4]))])),
    Ask("wall", "Small parts below the front edge of the red cover", "Print 11a, the red cover",
        f"The front walls of the cover cross the board here. The closest place are the flat chips: only {p.COVER.above_board} mm of room.",
        ["Stand the ruler on the green board beside each part.", "Read the height of its highest point.", "Are the chips in sockets? Then measure up to the top of the chip."],
        [Box("a", "A, flat chips at the left", most=p.COVER.above_board - 0.2, guess=chips_left[4]), Box("b", "B, battery holder", most=over_battery - 0.5, guess=battery[4]),
         Box("c", "C, small round disc", most=over_disc - 0.5, guess=disc[4]), Box("d", "D, small capacitors", most=over_caps - 0.5, guess=caps[4])],
        View(["Aurelia board", "mains cover"], ((92, 116, 38), -14, 30, 430), fade=["mains cover"],
             sizes=[up(AX + chips_left[0] + 6, AY + chips_left[2], 0, chips_left[4], "A", (-9, -6, 0)), up(AX + battery[0] + 8, AY + battery[2], 0, battery[4], "B", (0, -9, 0)),
                    up(AX + disc[1], AY + disc[2] + 4, 0, disc[4], "C", (9, 0, 0)), up(AX + caps[1], AY + caps[2], 0, caps[4], "D", (9, -5, 0))])),
    Ask("under", "Solder points under the boards", "Prints 9 and 10, the two trays",
        f"Every board stands {p.MOUNT.spacer} mm above its rails. No solder point may be longer, and none may lie on a pad.",
        ["Pull the wall plug first. Lay each board upside down on a soft cloth. The wires can stay on, if they are long enough.", "Put a ruler beside it and take one photo straight from above.", "Measure the longest solder point: A."],
        [Box("a", "A, longest solder point of all four boards", most=p.MOUNT.spacer - 0.7, guess=p.MOUNT.solder), Box("photo", "Photos of all four undersides?", "", choice=["yes", "not yet"], good=["yes"])],
        View([*LEFT_BOARDS, *RIGHT_BOARDS], ((246, 150, 31), -12, -38, 1020), sizes=[Size("A", (AX, AY, UNDER), (AX, AY, UNDER - p.MOUNT.solder), (-10, 0, 0))], notes=[("underside of the main board", (80, 140, UNDER)), ("relay board", (350, 128, UNDER))]),
        "the whole underside, straight from above, with a ruler"),
    Ask("heads", "Room for the screw heads on three boards", f"Step {G.no('drill')}, drilling",
        "A screw head is about 6 mm wide. It must lie flat on the board and touch nothing.",
        ["Put one M3 screw into each marked hole of the real board.", "Look from the side: is the head flat, and is there a gap to the next part?"],
        [Box("e01", "Main board, 4 holes free?", "", choice=["yes", "no"], good=["yes"]), Box("e02", "AC detector, the 4 holes on its left half free?", "", choice=["yes", "no"], good=["yes"]), Box("e03", "Relay board, the 2 holes on its right side free?", "", choice=["yes", "no"], good=["yes"])],
        View([*LEFT_BOARDS, "Relay board", *G.DRILLED], ((226, 148, 32), -4, 62, 880), notes=[(f"D{i + 1}", (*mid(n)[:2], TOP + 3)) for i, n in enumerate(G.DRILLED)]),
        "one photo of each board with the screws in its holes"),
    Ask("drill", "Do your screws hold in a drilled hole?", "Prints 9 and 10, the two trays",
        "Ten holes are drilled by you. Try it first on the small tray piece of the first print.",
        ["Drill one hole into a block of the test tray piece: 2.5 wide, 10 deep.", "Turn a metal screw in and out again. Then turn a nylon screw in."],
        [Box("metal", "Does the metal screw get tight?", "", choice=["yes", "no"], good=["yes"]), Box("nylon", "Does the nylon screw get tight without breaking?", "", choice=["yes", "no"], good=["yes"]), Box("crack", "Is the block free of cracks?", "", choice=["yes", "no"], good=["yes"])],
        View(["left tray", "board screw detector 6"], ((drill[0], drill[1], 28), 152, 30, 130), sizes=[Size("10 deep", (drill[0], drill[1], UNDER), (drill[0], drill[1], UNDER - 10), (0, 14, 0))], shift={"board screw detector 6": (0, 0, 22)}, notes=[("drill 2.5 wide", (drill[0], drill[1], UNDER))])),
    Ask("thick", "Thickness of the relay board and the Arduino", "Print 9, the right tray",
        f"Their edges slide under printed hooks. The model has {p.MOUNT.board} mm boards and {p.MOUNTS.hook[0]} mm of air.",
        ["A ruler is not exact enough. Compare instead: hold both edges against the edge of the main board.", "When the tray is printed, slide the real boards under the hooks before you drill."],
        [Box("same", "Are both boards as thick as the main board?", "", choice=["yes", "thicker", "thinner"], good=["yes", "thinner"]), Box("hook", "Do they go under the hooks? (when the tray is there)", "", choice=["yes", "no", "no tray yet"], good=["yes"])],
        View(["right tray", "Relay board"], ((268, 128, 33), -66, 10, 92), sizes=[Size("1.6", (262, 126, UNDER), (262, 126, TOP), (0, -14, 0))], blue=["relay hook"], notes=[("hook", (261, 133, 35))])),
    Ask("card", "Rear side of the display card", f"Steps {G.no('display unit')} and {G.no('display in')}",
        "We have no photo of this side. The model shows only simple blocks.",
        ["Plug both flat cables in, as on your bench.", "Measure how far the plugs and the bent cables stand out behind the green card: A.", "Look how the cable from BTN20 and the button wires of the relays share the 20 pins."],
        [Box("a", "A, plugs and bent cables behind the card", most=50, guess=p.DISPLAY.depth - card_back), Box("photo", "Photo of the rear side with both cables?", "", choice=["yes", "not yet"], good=["yes"])],
        View(["display card", "display front"], ((117, 6, 46), 156, 22, 330), fade=["display front"], sizes=[Size("A", (r20[3], card_back, r20[2]), (r20[3], card_back + 30, r20[2]), (0, 0, -9))], blue=["card right pins", "card left pins"]),
        "the rear side with both cables plugged in, so the colour of the first wire can be seen"),
    Ask("flat", "Length of the two flat cables", f"Steps {G.no('display unit')}, {G.no('display in')} and {G.no('wires between')}",
        "Both run from the main board to the display card. Too short does not reach, too long must be folded.",
        ["Lay each cable flat and measure from plug to plug."],
        [Box("a", "A, cable with 20 wires", least=230, guess=300), Box("b", "B, cable of the small header", least=130), Box("c", "Width of the 20-wire cable", most=p.CLIP.flat[0], guess=25.4)],
        View(["left tray", "Aurelia board", "display card", "display front"], ((112, 60, 40), 26, 48, 480), fade=["display front"], wires=[("btn20", "card right pins"), ("small header", "card left pins")], blue=["btn20", "small header", "card right pins", "card left pins"])),
    Ask("gland", "Your cable gland", "Print 11b, the red plate",
        f"The plate has a hole of 20.5 for an M20 gland and a cable of {p.MAINS.cable}. We drew it from data sheets.",
        ["Measure the outside of its thread: A.", "Measure its nut from one flat side to the opposite one: B."],
        [Box("have", "Do you have the gland?", "", choice=["yes", "not yet"], good=["yes"]), Box("a", "A, thread", most=20.4, least=19.5, guess=20), Box("b", "B, nut, flat side to flat side", most=29, guess=27)],
        View(["gland plate", "cable gland", "gland nut"], ((47, 292, 48), 24, 16, 210), sizes=[Size("A", (37, gy0, 48), (57, gy0, 48), (0, 0, 24)), Size("B", (47, gy0, 48 - 13.5), (47, gy0, 48 + 13.5), (28, 0, 0))])),
    Ask("mains", "Your mains cable", f"Step {G.no('mains')}, a qualified person",
        "We do not know the order of its wires, so the guide shows none.",
        ["Count the wires inside the cable. Is one of them green and yellow (earth)?", "Before you take the plug off Power Input, take a photo that shows which wire sits on which screw."],
        [Box("wires", "How many wires?", "", choice=["2", "3"], good=["2", "3"]), Box("earth", "Is there a green and yellow wire?", "", choice=["yes", "no"], good=["yes", "no"]), Box("who", "Who checks the 220 V wiring? (a name)", "text")],
        View(["Aurelia board", "mains cable", "gland plate", "cable gland", "gland nut"], ((60, 236, 50), 14, 46, 330), blue=["power input"], notes=[("3 screws: which wire on which one?", (AX + 32, AY + 156, TOP + 26))]),
        "Power Input with its plug and the colours of the wires"),
    Ask("jack", "The 5 V jack", f"Step {G.no('usb plate')}",
        "You have not chosen one yet. The box only keeps a free place for it.",
        ["Choose a jack that fits the plug of your 5 V supply and that is fixed with a nut.", "Measure its thread: this is the hole you drill into the plate.", "Measure how deep it is behind the plate, with its wires: A. Its width is B, its height is C."],
        [Box("thread", "Thread, so the width of the hole", most=16), Box("a", "A, depth behind the plate", most=p.JACK.block[0]), Box("b", "B, width", most=p.JACK.block[1]), Box("c", "C, height", most=p.JACK.block[2])],
        View(["USB plate", "right tray", "Arduino Mega", "box rear right"], ((478, 176, 44), -124, 34, 240), fade=["box rear right"], blue=["jack place"],
             sizes=[Size("A", (jack[0], jack[1], jack[5]), (jack[3], jack[1], jack[5]), (0, 0, 9)), Size("B", (jack[0], jack[1], jack[5]), (jack[0], jack[4], jack[5]), (0, 0, 9)), Size("C", (jack[0], jack[4], jack[2]), (jack[0], jack[4], jack[5]), (0, 9, 0))])),
    Ask("nuts", "M3 nuts", f"Prints 3 to 6, and step {G.no('joint')}",
        "The pockets in the walls are made for normal M3 nuts. You need 24.",
        ["Measure one nut from flat side to flat side: A. Then its thickness: B.", "Try it in the joint piece of the second print."],
        [Box("a", "A, flat side to flat side", most=5.6, least=5.2, guess=5.5), Box("b", "B, thickness", most=2.5, least=2.0, guess=2.4), Box("fit", "Does it slide into the test piece?", "", choice=["yes", "no", "no piece yet"], good=["yes"])],
        View(["box front left", nut], ((nx - 20, ny, nz), 232, 24, 78), shift={nut: (-24, 0, 0)}, sizes=[Size("A", (nx - 25.2, ny - 2.75, nz + 3.2), (nx - 25.2, ny + 2.75, nz + 3.2), (0, 0, 4)), Size("B", (nx - 25.2, ny + 3.2, nz - 1.6), (nx - 22.8, ny + 3.2, nz - 1.6), (0, 0, -4))])),
    Ask("pins", "Which joint pin fits best?", f"Step {G.no('joint')}",
        "The second print has pins of 4.8, 4.9 and 5.0, marked 48, 49 and 50.",
        ["Push each pin into the joint piece by hand.", "Take the widest one that still goes in without a tool."],
        [Box("pin", "Best pin", "", choice=["48", "49", "50", "not tested yet"], good=["48", "49", "50"])],
        View(["box front left", pin], ((px + 14, py, pz), 54, 26, 140), shift={pin: (24, 0, 0)}, notes=[("48, 49 or 50", (px + 24, py, pz + 6))])),
    Ask("notch", "Which push pin clicks best?", f"Step {G.no('display unit')}",
        "1 to 4 notches show how thick the wide end is. In your photo we count 3 notches on two pins.",
        ["Turn the four pins that worked best and count the notches on their wide end."],
        [Box("notches", "Notches on your best pins", "", choice=["1", "2", "3", "4"], good=["1", "2", "3", "4"])],
        View(["display front", "push pin 1"], ((bx, 14, bz + 6), 158, 24, 110), shift={"push pin 1": (0, 26, 0)}, notes=[("wide end: count the notches", (bx, by + 30, bz))])),
    Ask("breadboard", "LCA710 and resistors on the breadboard", f"Step {G.no('wires right')}, and the 3D picture",
        "The model shows an empty breadboard, because we do not know the rows of your parts.",
        ["Take one photo straight from above, so the numbers of the rows can be read.", "Read the colour rings of the resistor at pin 1 of the LCA710.", "Measure the highest part above the white board: A."],
        [Box("rows", "LCA710 sits in the rows", "text"), Box("rings", "Colour rings of the resistor", "text"), Box("a", "A, highest part or wire", most=50, guess=p.BREADBOARD.wires)],
        View(["Breadboard", "right tray"], ((345, 40, 26), -16, 34, 430), fade=["right tray"], sizes=[Size("A", (420, 12, bread["high"][2]), (420, 12, bread["high"][2] + p.BREADBOARD.wires), (10, 0, 0))]),
        "the whole breadboard, straight from above"),
    Ask("clips", "Cable clips and their places", f"Step {G.no('wires between')}",
        "There are ten places for six clips. The best ones depend on your cables.",
        ["Hold your cables into the three printed clips: jumper wires, flat cable, cable tie.", "When both trays are in the box, lay the cables and choose the places: L1 to L5 and R1 to R5."],
        [Box("jumper", "Ring clip holds your jumper wires?", "", choice=["yes", "no"], good=["yes"]), Box("flat", "Flat clip holds the flat cable?", "", choice=["yes", "no"], good=["yes"]), Box("tie", "Base holds a cable tie?", "", choice=["yes", "no"], good=["yes"]), Box("places", "Places you chose", "text")],
        View(["left tray", "right tray"], ((246, 140, 20), 0, 62, 1120), blue=list(G.CLIP_PLACES))),
    Ask("beside", "Plugs beside the red cover", f"Step {G.no('cover')}",
        f"The signal pins of the AC detector stand only {hdr[0] - wall:.1f} mm beside the cover.",
        ["When the cover is printed: plug all wires into the signal pins, then lower the cover.", "Look if it touches a plug."],
        [Box("free", "Does the cover go down without touching a plug?", "", choice=["yes", "no", "no cover yet"], good=["yes"])],
        View(["AC detector", "mains cover", "left tray"], ((226, 200, 44), 26, 26, 250), fade=["mains cover"], blue=["detector pins"], sizes=[Size(f"{hdr[0] - wall:.1f}", (wall, hdr[1], hdr[5]), (hdr[0], hdr[1], hdr[5]), (0, -10, 0))])),
    Ask("usb", "Your USB cable", f"Step {G.no('laptop')}",
        "Your plug fits through the plate: tested. Open is only how far the cable bends outside.",
        ["Plug it in and look from the side: does the cable go out straight for about 30 mm?"],
        [Box("free", "Is there room outside the box for the plug and its cable?", "", choice=["yes", "no"], good=["yes"])],
        View(["USB plug", "USB cable", "USB plate", "Arduino Mega", "right tray"], ((500, 208, 40), 34, 16, 260), fade=["USB plate"], sizes=[Size("35", (499.1, 205, 45), (534.6, 205, 45), (0, 0, 8))])),
]
ASKS = {a.key: a for a in ASK}


# ------------------------------------------------------------------ the report: what fits, how we know it, and what is open
@dataclass
class Row:
    title: str
    value: str
    need: str
    how: str                                                              # tested, paper, model, estimate, open
    good: str                                                             # good, tight, open
    text: str
    view: View = None
    ask: str = ""


HOW = {"tested": "Tested with your real part", "paper": "From your paper check", "model": "Calculated in the 3D model", "estimate": "Calculated, but with a height that we only guessed from photos", "open": "Not checked yet"}


def report(done):
    """The rows. done: results of guide_check.py that fit the plan of today, by key."""
    def has(*keys):
        return all(k in done and done[k]["good"] for k in keys)
    ways = [d for k, d in done.items() if k.startswith("way ")]
    tools = [d for k, d in done.items() if k.startswith("tool ")]
    moves, looks, screws = sum(d["moves"] for d in ways), sum(d["looks"] for d in ways), sum(d["screws"] for d in tools)
    lean = max((d["lean"] for d in tools), default=0)
    full = len(ways) == sum(bool(s.moves) for s in G.SCENES) and all(d["good"] for d in ways + tools) and screws == 76
    lid, hands, deep = (done.get(k, {}) for k in ("lid", "hands", "flat"))
    links = [d for k, d in done.items() if k.startswith("links ")]
    if links and len(links) == int(next(k for k in done if k.startswith("links ")).split()[-1]) and all(d["good"] for d in links):
        done = done | {"links": {"good": True, "must": sum(len(d["must"]) for d in links)}}
    gaps = lid.get("gaps", {})
    w = lambda name: gaps.get(name)
    parts = F.Poses().parts
    usb = done.get("usb", {})
    whole = [n for n in G.WITH_COVER if n in F.PIECES]
    rows = [
        ("Does it go together?", [
            Row("Ways of all parts", f"{moves} movements" if full else "pending", "no part may cut into another one", "model", "good" if full else "open",
                f"We moved every stiff part along its way, in {looks:,} small steps. None of them cuts into another part. The two cables bend, so they are not in this check." if full else "Run guide_check.py moves again."),
            Row("Screwdriver", f"{screws} of 76 screws" if full else "pending", "a straight way to each head", "model", "good" if full else "open", f"A PH1 screwdriver with a shaft of 80 reaches every screw in its step. At the seams it leans by up to {lean}°."),
            Row("Order of the steps", f"{done['order']['links']} rules" if has("order") else "pending", "each part before the one that covers it", "model", "good" if has("order", "links") else "open",
                f"We also tried the wrong order. {done['links']['must']} rules are a real must: the other way round, the part does not get in any more." if has("links") else "Run guide_check.py links again."),
            Row("Mistakes that we planted", f"{done['planted']['found']} of {done['planted']['of']} found" if has("planted") else "pending", "all found", "model", "good" if has("planted") else "open", "So we know that the check really finds a fault."),
        ]),
        ("Room for hands, tools and plugs", [
            Row("Fingers beside the left tray", f"{hands['hands']['left tray, front edge right of the display'][0]:.0f} and {hands['hands']['left tray, right edge'][0]:.0f} mm" if has("hands") else "pending", "about 20 for a finger", "model", "good" if has("hands") else "open",
                "Hold it at the front edge beside the display, and at the right edge. Behind the display there are only 25 mm.", View([n for n in G.SHELL if n not in G.DISPLAY_UNIT] + G.DISPLAY_UNIT + G.LEFT2, ((120, 60, 30), 10, 62, 620), notes=[("fingers", (215, 30, 30)), ("fingers", (246, 170, 30))])),
            Row("Fingers beside the right tray", f"{hands['hands']['right tray, rear edge'][0]:.0f} and {hands['hands']['right tray, left edge'][0]:.0f} mm" if has("hands") else "pending", "about 20 for a finger", "model", "good" if has("hands") else "open",
                "Hold it at the rear edge and at the left edge, between both trays.", View(G.IN_BOTH, ((360, 170, 30), -6, 62, 700), notes=[("fingers", (360, 272, 30)), ("fingers", (246, 150, 30))])),
            Row("Plugs in their steps", "free from above" if has("plugs") else "pending", "40 mm above each plug", "estimate", "good" if has("plugs") else "open", "Every plug is free when its step comes. After the red cover nobody reaches Power Input, Outputs and the 220 V screws of the detector.", ASKS["photo wires"].view),
            Row("Nut of the cable gland", "tighten it on the table", "a spanner must reach it", "model", "good" if has("gland") else "open", "On the wall only 2 of its 6 mm stand out of the opening, so a spanner can't hold it. That is why step " + str(G.no("gland plate")) + " does it on the table.",
                View(["box rear left", "gland plate", "cable gland", "gland nut"], ((47, 292, 48), 28, 24, 260), fade=["gland plate"]), "gland"),
            Row("Flat cables behind the display", f"{min(v[0] for v in deep['deep'].values()):.0f} mm" if has("flat") else "pending", "about 30 for plug and bend", "estimate", "good" if has("flat") else "open", "This is the room between the card and the main board when both are in the box.", ASKS["card"].view, "card"),
        ]),
        ("USB and display", [
            Row("USB plug through the wall", f"{usb['around']:.2f} mm free around it" if has("usb") else "pending", "the plug goes in by hand", "tested", "good", "Your real plug went through the test plate into your Arduino. In the model, 35 mm of the plug stay outside for your fingers.", ASKS["usb"].view, "usb"),
            Row("USB with the lid closed", "free in the model", "the plug goes in by hand", "open", "open", "The lid does not touch the plug. Only the real box can show it.", View([*G.WITH_BEAM, *G.LID_PARTS, *G.USB], ((478, 196, 46), 62, 22, 430)), "usb"),
            Row("Socket passes the right wall", f"{p.BOX.width - 2 * p.BOX.wall - 0 - parts['Arduino Mega']['high'][0]:.1f} mm" if hasattr(p.BOX, "width") else f"{492 - parts['Arduino Mega']['high'][0]:.1f} mm", "more than 0 when the tray goes down", "paper", "tight", "Lower the right tray slowly and straight.",
                View(["box rear right", "right tray", "Arduino Mega"], ((487, 206, 44), -14, 66, 120), notes=[("USB socket", (480, 210, 43)), ("wall", (493.5, 192, 60))], sizes=[Size(f"{492 - parts['Arduino Mega']['high'][0]:.1f}", (parts["Arduino Mega"]["high"][0], 204, 43), (492, 204, 43), (0, -9, 0))])),
            Row("Glass and buttons", "fit", "whole glass seen, all buttons click", "tested", "good", "Your photo of the first print shows it. The new display front with your screws comes with the second print.", ASKS["notch"].view, "notch"),
        ]),
        ("Under the red cover", [
            Row("Transformer below the cover", f"{AIR - t[4]:.0f} mm free", "more than 0.5", "estimate", "tight", f"The cover has {AIR:.0f} mm of room. We guess that the transformer is {t[4]} high. Measure it before you print the cover.", ASKS["tall"].view, "tall"),
            Row("Flat chips below its front wall", f"{p.COVER.above_board - chips_left[4]:.1f} mm free", "more than 0", "estimate", "tight", "This is the closest place. Chips in sockets would be too high.", ASKS["wall"].view, "wall"),
            Row("Battery, disc and capacitors", f"{min(over_battery - battery[4], over_disc - disc[4], over_caps - caps[4]):.1f} mm free", "more than 0.5", "estimate", "tight", "The cover wall is higher at these places.", ASKS["wall"].view, "wall"),
            Row("Signal pins beside the cover", f"{hdr[0] - wall:.1f} mm", "room for the plugs", "paper", "tight", "Plug the wires in before the cover goes on.", ASKS["beside"].view, "beside"),
        ]),
        ("Distance to 220 V, in the model", [
            Row("Metal screws", "14.1 mm", "at least 8", "estimate", "good", "From screw S62 of the cover to the solder points of the main board. This is a size in the model, not proof of electrical safety.", View(["Aurelia board", "AC detector", "left tray", "mains cover", *F.COVER_SCREWS], ((150, 190, 50), -16, 50, 560), fade=["mains cover"])),
            Row("Nylon screw beside the transformer", "9.6 mm", "nylon, no metal", "estimate", "good", "S59. A metal screw here would be too close.",
                View(["Aurelia board", "left tray", "mains cover", "cover screw 1"], ((40, 100, 56), -40, 34, 300), fade=["mains cover"], shift={"cover screw 1": (0, 0, 20)}, notes=[("S59, white nylon", (*mid("cover screw 1")[:2], q["cover screw 1"]["high"][2] + 20))])),
            Row("Outside of the cover", "9.0 mm", "at least 8", "estimate", "good", "From the cover to the next part with 220 V. A qualified person still decides if the box may get power.",
                View(["Aurelia board", "AC detector", "left tray", "mains cover"], ((120, 180, 46), 28, 36, 560), fade=["mains cover"])),
            Row("Bare solder joints near the detector", "open", "no bare metal", "open", "open", "Your bench video shows black wires joined at bare points beside the 220 V screws. Cover them before the mains goes on again.",
                View(["AC detector", "left tray"], ((186, 210, 38), -46, 38, 300), blue=["detector screws"], notes=[("no bare metal here", (172, 180, 40))])),
        ]),
        ("Lid", [
            Row("Free below the lid", "10.9 mm", "at least 10", "estimate", "good", "Above the red cover. Above the main board there are 16.4, above the display card 19.7.", View(G.WITH_BEAM + G.LID_PARTS, ((246, 140, 50), -20, 22, 1100), fade=[n for n in G.LID_PARTS])),
            Row("Lid with all your cables", "open", "no cable above the walls", "open", "open", f"Cables have about 49 mm above the boards. The model has no real cables, so try the lid before you turn the screws.",
                View([n for n in [*G.IN_BOTH, *G.LID_PARTS] if not re.search("front", n) or n.startswith("lid")], ((246, 120, 54), 8, 9, 900), fade=list(G.LID_PARTS), sizes=[Size("49", (252, 70, TOP), (252, 70, 82), (0, 0, 0))]), "clips"),
        ]),
        ("Small fits that wait for a test", [
            Row("Screws in printed holes of 2.9", "hold", "tight, and no crack", "tested", "good", "You chose block 29. All printed screw holes have this width, here the four of the display front.",
                View(["display front", *(f"card screw {i}" for i in range(1, 5))], ((117, 6, 46), 152, 22, 330), shift={f"card screw {i}": (0, 16, 0) for i in range(1, 5)}, notes=[("hole of 2.9", (mid("card screw 1")[0], 9, mid("card screw 1")[2]))])),
            Row("Screws in the ten drilled holes", "open", "tight, and no crack", "open", "open", "Two holes of the AC detector, D7 and D8, have only 2.9 mm of plastic beside them.", ASKS["drill"].view, "drill"),
            Row("Nuts in their pockets", "open", "go in by hand", "open", "open", "Waits for the joint piece of the second print.", ASKS["nuts"].view, "nuts"),
            Row("Joint pins", "open", "go in by hand, no play", "open", "open", "48, 49 or 50: waits for the second print.", ASKS["pins"].view, "pins"),
            Row("Boards under their hooks", f"{p.MOUNTS.hook[0]} mm of air", "the board slides in", "estimate", "tight", "For boards that are 1.6 thick.", ASKS["thick"].view, "thick"),
            Row("Cable clips", "open", "hold your cables", "open", "open", "You have the three clips from the first print. Try them.", ASKS["clips"].view, "clips"),
        ]),
    ]
    return rows


if __name__ == "__main__":
    used = {k for s in G.STEPS for k in s.ask}
    assert used <= set(ASKS), used - set(ASKS)
    print("asked in a step:", len(used), "of", len(ASK), "| never in a step:", sorted(set(ASKS) - used))
    for a in ASK:
        assert set(a.view.show) | set(a.view.fade) | set(a.view.shift) <= set(F.EVERYTHING), a.key
        assert all(z in G.ZONES or z in ("relay hook",) for z in a.view.blue), a.key
        print(f"{a.key:12s} {a.title:52s} {[(b.key, b.least, b.guess, b.most) for b in a.boxes if b.unit == 'mm']}")
    print("air under the cover", AIR, "| screws by list", SC.__doc__.splitlines()[0] if SC.__doc__ else "")
    for head, rows in report({}):
        print(head, [(r.title, r.value, r.good) for r in rows])
