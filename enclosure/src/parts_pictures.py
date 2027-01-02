# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Where each of the team's parts goes in the printed box, what holds it, and how the box will look.

python enclosure/src/read_photo.py flat                       first: writes the photos of the parts
cad run enclosure/src/parts_pictures.py SHEET [SHEET ...]     writes the sheets into out/04_visuals/parts_in_box
cad run enclosure/src/parts_pictures.py SHEET ... 12 FOLDER   the same with only 12 samples into another folder, for a quick look

Sheets: above, open, closed, apart, and the parts aurelia, detector, relay, arduino, breadboard, display, cables. It needs a running CAD server.
The boxes, trays and plates are the models that the lab prints. The boards are simple shapes with the team's photos on them: a picture, no proof.
"""
import sys
import tempfile
from pathlib import Path

import bpy
import build123d as bd
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_kit as K
import parts_scene as S
from concept_pictures import move

p, L, M = S.p, S.L, S.p.MOUNTS
OUT = S.R.PHOTOS.parent
GREY, PAPER, LINE = "#59636f", "#fafbfc", "#c9ced6"
HOLD, PAD, SUPPORT, NO = S.HOLD, S.PAD, S.SUPPORT, "#d32f2f"
PLACE, TOP = p.PLACE, S.BOARD
WIDE, GAP = 1640, 40                                                 # a sheet, and the space around its panels
HALF = (WIDE - 3 * GAP) // 2
FILE = {"above": "1_from_above", "open": "2_open_box", "closed": "3_closed_box", "apart": "4_how_it_goes_together", "aurelia": "part_1_main_board", "detector": "part_2_ac_detector", "relay": "part_3_relay_board",
        "arduino": "part_4_arduino", "breadboard": "part_5_breadboard", "display": "part_6_display", "cables": "part_7_8_9_cables"}


# ------------------------------------------------------------------ drawing on a picture
def label(draw, x, y, text, number="", fill="white", ink=K.INK, size=25):
    """A rounded label, centred on the point."""
    face = K.font(size, True)
    wide = draw.textlength(text, font=face)
    ball = 44 if number else 0
    left, h = x - (wide + ball) / 2, size * 0.98
    draw.rounded_rectangle((left - 15, y - h, left + wide + ball + 15, y + h), h, fill=fill, outline=K.INK if fill == "white" else fill, width=2)
    if number:
        draw.ellipse((left - 9, y - 19, left + 29, y + 19), fill=K.INK)
        draw.text((left + 10, y - 1), number, font=K.font(24, True), anchor="mm", fill="white")
    draw.text((left + ball, y - 1), text, font=face, anchor="lm", fill=ink)


def notes(picture, scene, items):
    """Labels for a rendered picture: text or (number, text), one point or several in mm, middle of the label in pixels."""
    draw = ImageDraw.Draw(picture)
    for text, point, spot in items:
        ends = [scene.at(q, picture.size) for q in (point if isinstance(point, list) else [point])] if point else []
        pointer(draw, ends, spot, *(text if isinstance(text, tuple) else ("", text))[::-1])
    return picture


def pointer(draw, ends, spot, text, number=""):
    """A label with lines to these pixels."""
    for width, color in ((7, "white"), (3, K.INK)):
        for end in ends:
            draw.line((*end, *spot), fill=color, width=width)
    for x, y in ends:
        draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=K.INK, outline="white", width=2)
    label(draw, *spot, text, number)


def sheet(title, lines, rows, file, foot=()):
    """Title, rows of (heading, picture) and a few lines below. A row is one or two pictures wide."""
    top, low = 92 + 36 * len(lines), 44 * len(foot) + (24 if foot else 0)
    high = top + sum(max(q.size[1] for _, q in row) + (54 if any(h for h, _ in row) else 12) + GAP - 10 for row in rows) + low + 16
    out = Image.new("RGB", (WIDE, high), "white")
    draw = ImageDraw.Draw(out)
    draw.text((GAP, 20), title, font=K.font(44, True), fill=K.INK)
    for i, line in enumerate(lines):
        draw.text((GAP, 80 + 36 * i), line, font=K.font(25), fill=GREY)
    y = top
    for row in rows:
        head = 54 if any(h for h, _ in row) else 12
        for i, (heading, q) in enumerate(row):
            x = GAP + i * (HALF + GAP)
            draw.text((x, y + 6), heading, font=K.font(29, True), fill=K.INK)
            out.paste(q, (x, y + head))
            draw.rectangle((x, y + head, x + q.size[0] - 1, y + head + q.size[1] - 1), outline=LINE, width=2)
        y += max(q.size[1] for _, q in row) + head + GAP - 10
    for i, line in enumerate(foot):
        color, text = line if isinstance(line, tuple) else (None, line)
        if color:
            draw.rounded_rectangle((GAP, y + 8 + 44 * i, GAP + 30, y + 38 + 44 * i), 7, fill=color, outline=K.INK, width=2)
        draw.text((GAP + (46 if color else 0), y + 4 + 44 * i), text, font=K.font(27), fill=K.INK)
    out.save(file)
    print("wrote", file)


# ------------------------------------------------------------------ the team's own photo with marks
def photo_panel(name, size, marks, room=(9, 9, 9, 9)):
    """The straightened photo without the paper around it. marks get a function that turns mm on the board into pixels. room: free mm left, right, front, rear."""
    shot, q, m = Image.open(S.R.PHOTOS / f"{name}.jpg"), 12, p.LOOK.margin
    w, d = p.DISPLAY.card if name == "display" else getattr(p, name.upper()).size
    cut = Image.new("L", shot.size, 0)
    draw, inset = ImageDraw.Draw(cut), 0.35
    spot = lambda x, y: ((x + m) * q, (d + m - y) * q)
    areas = [(inset, w - inset, inset, d - inset)]
    for key, items in getattr(p.LOOK, name, {}).items():
        if key.split()[0] in ("box", "open"):
            areas += [a[:4] for a in items]
    if name == "relay":
        areas += [(-3.8, 12.7, 9.9, 29.9), (-3.8, 12.7, 51, 71.2)]
    for a, b, c, e in areas:
        draw.rectangle((*spot(a, e), *spot(b, c)), fill=255)
    shot = Image.composite(shot, Image.new("RGB", shot.size, PAPER), cut)
    left, right, front, rear = room
    k = min(size[0] / (w + left + right), size[1] / (d + front + rear))
    x0, y0 = (size[0] - k * (w + left + right)) / 2 + k * left, (size[1] - k * (d + front + rear)) / 2 + k * rear
    out = Image.new("RGB", size, PAPER)
    small = shot.resize((round(shot.size[0] * k / q), round(shot.size[1] * k / q)), Image.LANCZOS)
    crop = (round((m - min(left, m)) * k), round((m - min(rear, m)) * k), round((m + w + min(right, m)) * k), round((m + d + min(front, m)) * k))
    out.paste(small.crop(crop), (round(x0 - min(left, m) * k), round(y0 - min(rear, m) * k)))
    draw = ImageDraw.Draw(out)
    at = lambda x, y: (x0 + x * k, y0 + (d - y) * k)
    for mark in marks:
        mark(draw, at, k)
    return out


def ring(x, y, color=PAD, wide=7.5):
    def go(draw, at, k):
        u, v = at(x, y)
        r = wide / 2 * k
        draw.ellipse((u - r - 3, v - r - 3, u + r + 3, v + r + 3), outline="white", width=9)
        draw.ellipse((u - r, v - r, u + r, v + r), outline=color, width=6)
    return go


def cross(x, y, wide=5):
    def go(draw, at, k):
        (u, v), r = at(x, y), wide / 2 * k
        for w, c in ((12, "white"), (6, NO)):
            draw.line((u - r, v - r, u + r, v + r), fill=c, width=w)
            draw.line((u - r, v + r, u + r, v - r), fill=c, width=w)
    return go


def bar(a, b, c, d, color=HOLD):
    return lambda draw, at, k: draw.rectangle((*at(a, d), *at(b, c)), fill=color, outline="white", width=2)


def say(text, points, spot):
    """A label on the photo with lines to these points of the board. spot: middle of the label in pixels."""
    return lambda draw, at, k: pointer(draw, [at(*q) for q in points], spot, text)


# ------------------------------------------------------------------ the whole box
def from_above(scene, size, samples, wide=610, middle=255):
    scene.show(*scene.box("lid", "beam", "mains cover", "cover screw", "left tray", "right tray"), "left tray", "right tray", extra=True)
    scene.view((middle, 150, 0), (0, -0.5, 1200), wide=wide)
    return scene.shoot(size, samples)


def above_sheet(scene, samples, file):
    size = (WIDE - 2 * GAP, 1000)
    picture = from_above(scene, size, samples, 660, 300)
    at = lambda name, x, y: (getattr(PLACE, name)[0] + x, getattr(PLACE, name)[1] + y, TOP)
    X, Y, _ = L.INSIDE
    usb, jack = PLACE.arduino[1] + p.USB.centre, PLACE.jack[1] + p.JACK.block[1] / 2
    notes(picture, scene, [(("1", "Main board"), at("aurelia", 80, 156), (345, 255)), (("2", "AC detector"), at("detector", 26, 4), (542, 590)), (("3", "Relay board"), at("relay", 60, 76), (806, 420)),
                           (("4", "Arduino Mega"), at("arduino", 4, 24), (812, 320)), (("5", "Breadboard"), at("breadboard", 90, 52), (900, 676)), (("6", "Display card"), (165, 9, 40), (560, 790)),
                           (("7", "Mains cable"), (PLACE.gland, Y + 42, TOP), (370, 52)), (("8", "5 V plug"), (X + 34, jack, TOP), (1380, 560)), (("9", "USB cable"), (X + 44, usb, TOP), (1400, 250))])
    sheet("WHERE EVERY PART GOES", ["The open box from above, with true proportions. The front with the display is at the bottom.",
                                    "A computer picture with your own photos on the parts. The red cover, the beam in the middle and the wires between the boards are left out."],
          [[("", picture)]], file)


def open_sheet(scene, samples, file):
    size = (WIDE - 2 * GAP, 1040)
    jy, X, Y = PLACE.jack[1], *L.INSIDE[:2]
    usb = PLACE.arduino[1] + p.USB.centre
    on = lambda name, x, y, z: (getattr(PLACE, name)[0] + x, getattr(PLACE, name)[1] + y, TOP + z)
    first = [(("1", "Main board"), on("aurelia", 22, 26, 2), (125, 265)), (("2", "AC detector"), on("detector", 12, 98, 10), (760, 90)), (("3", "Relay board"), on("relay", 85, 60, 16), (900, 330)),
             (("4", "Arduino Mega"), on("arduino", 50, 27, 2), (1130, 250)), (("5", "Breadboard"), on("breadboard", 90, 51, -7.5), (700, 940)), (("6", "Display card"), (159, -5, 56), (300, 850)),
             (("7", "Mains cable"), (PLACE.gland, 262, p.MAINS.height + 4), (190, 70)), (("8", "5 V plug"), (X + 32, jy + 10, p.JACK.height), (1430, 830)), (("9", "USB cable"), (X + 45, usb, 44), (1420, 420))]
    second = [("The red cover lies over everything with 220 V", (196, 244, 78), (620, 70)), ("Low voltage stays outside the cover", on("aurelia", 95, 40, 3), (330, 830))]
    rows = []
    for heading, items, without in (("Without the red cover", first, ("lid", "mains cover", "cover screw")), ("With the red cover. This is how it stays.", second, ("lid",))):
        scene.show(*scene.box(*without), extra=True)
        scene.view((262, 143, 10), (330, -800, 980), lens=70)
        rows.append([(heading, notes(scene.shoot(size, samples), scene, items))])
    sheet("THE OPEN BOX", ["The same box without its lid, seen from the front right.",
                           "Computer pictures with your own photos on the parts. The wires between the boards are not drawn. The colours of the prints can differ."], rows, file)


def closed_sheet(scene, samples, file):
    size = (WIDE - 2 * GAP, 860)
    X, Y, _ = L.INSIDE
    usb, jack = PLACE.arduino[1] + p.USB.centre, PLACE.jack[1] + p.JACK.block[1] / 2
    views = [("Front and right side", (280, 110, 30), (560, -960, 560), 71,
              [(("6", "Display with its four buttons"), (150, -8, 62), (420, 740)), (("9", "USB to the laptop"), (X + 40, usb, 42), (1300, 120)), (("8", "5 V plug"), (X + 30, jack, 44), (1300, 725)),
               ("Air goes in here", (370, -4, 12), (820, 800))]),
             ("Rear and left side", (215, 180, 30), (-640, 960, 560), 74,
              [(("7", "Mains cable, held by a cable gland"), (PLACE.gland, Y + 26, p.MAINS.height + 8), (640, 740)), ("Air goes out here", (420, Y + 4, 70), (300, 620))])]
    rows = []
    scene.show(*scene.box(), extra=True)
    for heading, aim, away, lens, items in views:
        scene.view(aim, away, lens)
        rows.append([(heading, notes(scene.shoot(size, samples), scene, items))])
    w, d, h = p.BOX.size
    sheet("THE CLOSED BOX", [f"{w} × {d} × {h} mm, plus {p.BOX.foot} mm for the feet. You see only the display, two small plates and the cables.",
                             "Computer pictures, not photos. The colours of the prints can differ."], rows, file)


def dashes(draw, a, b, color="#5b6675", step=9):
    """A thin dashed line between two pixels."""
    far = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
    at = lambda s: (a[0] + (b[0] - a[0]) * s / far, a[1] + (b[1] - a[1]) * s / far)
    for i in range(0, int(far / step), 2):
        draw.line((*at(i * step), *at(min((i + 1) * step, far))), fill=color, width=3)


def apart_sheet(scene, samples, file):
    """Every part above its place: boards above their trays, trays above the box."""
    size = (WIDE - 2 * GAP, 1830)
    groups = {175: [n for side in ("left", "right") for n in scene.tray(side)] + scene.names("left tray screw", "right tray screw"),
              350: [f"real {n}" for n in S.PARTS] + scene.names("board screw", "clamp"), 455: scene.names("mains cover", "cover screw")}
    tray, board, cover = groups
    for side in ("left", "right"):
        for name in S.MARKS[side]:
            scene.paint("tray" if name.startswith("cover") else {"pads": "pad", "supports": "support"}.get(name.split()[1], "hold"), name)
    flying = [n for names in groups.values() for n in names]
    for up, names in groups.items():
        for n in names:
            move(scene.parts[n], 0, 0, up)
    scene.show(*[n for n in scene.box("lid", "beam", "USB plug", "left tray", "right tray") if n not in flying], *flying)
    scene.view((246, 146, 254), (520, -1600, 800), lens=92)
    picture = scene.shoot(size, samples)
    draw = ImageDraw.Draw(picture)
    for name in S.PARTS:
        a, b, y, _ = on_tray(name)
        for x in (a, b):
            dashes(draw, scene.at((x, y, TOP + board), size), scene.at((x, y, TOP + tray), size))
    on = lambda name, x, y, z: (getattr(PLACE, name)[0] + x, getattr(PLACE, name)[1] + y, TOP + z + board)
    X, Y, _ = L.INSIDE
    notes(picture, scene, [(("1", "Main board"), on("aurelia", 22, 26, 2), (140, 735)), (("2", "AC detector"), on("detector", 30, 100, 4), (980, 400)), (("3", "Relay board"), on("relay", 85, 60, 16), (1075, 485)),
                           (("4", "Arduino Mega"), on("arduino", 50, 27, 2), (1345, 440)), (("5", "Breadboard"), on("breadboard", 110, 30, -7.5), (1400, 790)), (("6", "Display card"), (159, -5, 56), (400, 1765)),
                           ("Red cover (print 11a)", (212, 235, 78 + cover), (1110, 130)), ("Left tray (print 10)", (45, 240, 16 + tray), (165, 860)), ("Right tray (print 9)", (462, 250, 26 + tray), (1405, 905)),
                           ("The box (version 1)", (380, -4, 50), (930, 1785))])
    for up, names in groups.items():
        for n in names:
            move(scene.parts[n], 0, 0, -up)
    for side in ("left", "right"):
        scene.paint("tray", *S.MARKS[side])
    sheet("HOW IT GOES TOGETHER", ["First the boards go onto their trays, on a table. Then each tray goes into the box from above, with 3 screws.",
                                   "Then the wires, the red cover, the beam and the lid. A computer picture: beam, lid and wires are left out."],
          [[("", picture)]], file, [(HOLD, "Keeps a part in its place."), (PAD, "The part stands on it."), (SUPPORT, "Support without a screw.")])


# ------------------------------------------------------------------ one part
def where(scene, areas, samples, size):
    """The box from above, everything pale except one part. areas: x from, to, y from, to in the box."""
    picture = from_above(scene, size, samples, 610)
    pale = Image.blend(picture, Image.new("RGB", size, "white"), 0.66)
    draw = ImageDraw.Draw(pale)
    for a, b, c, d in areas:
        (x0, y0), (x1, y1) = scene.at((a, d, TOP), size), scene.at((b, c, TOP), size)
        box = tuple(round(v) for v in (x0 - 5, y0 - 5, x1 + 5, y1 + 5))
        pale.paste(picture.crop(box), box[:2])
        draw.rectangle(box, outline=K.INK, width=4)
    label(draw, scene.at((375, 0, TOP), size)[0], size[1] - 30, "front of the box", size=21)
    return pale


def on_tray(name):
    """Area of a part in the box."""
    (x, y), (w, d) = getattr(PLACE, name)[:2], getattr(p, name.upper()).size
    return x, x + w, y, y + d


def prepare(scene, part, side):
    """Colour what holds this part, and nothing else."""
    scene.paint("tray", *S.MARKS[side])
    for name in S.MARKS[side]:
        if name.startswith(part):
            word = name.split()[1]
            scene.paint({"pads": "pad", "supports": "support"}.get(word, "hold"), name)


def part_sheet(scene, samples, file, part, side, title, lines, photo, cam, empty, full, foot, more=(), extra=lambda scene, size: []):
    size, low = (HALF, 620), (HALF, 480)
    prepare(scene, part, side)
    if part == "arduino":
        scene.paint("hold", "clamp 1", "clamp 2")
    place = where(scene, [on_tray(part)], samples, low)
    scene.show(*scene.tray(side))
    scene.view(**cam, floor=0.1)
    before = notes(scene.shoot(size, samples), scene, empty)
    scene.show(*scene.tray(side), f"real {part}", *scene.names(f"board screw {part}"), *more)
    after = notes(scene.shoot(size, samples), scene, full)
    rows = [[("Your part", photo_panel(part, low, *photo)), ("Its place in the box", place)], [("Its place in the print", before), ("Your part in its place", after)]]
    rows += extra(scene, size)
    sheet(title, lines, rows, file, foot)


def spot(name):
    """A point on a board, in the box."""
    x, y = getattr(PLACE, name)[:2]
    return lambda a, b, h=0.0: (x + a, y + b, TOP + h)


def aurelia(scene, samples, file):
    at, b = spot("aurelia"), p.AURELIA

    def extra(scene, size):
        scene.paint("tray", *S.MARKS["left"])
        scene.show(*scene.tray("left"), "real aurelia", "real detector", *scene.names("board screw aurelia", "board screw detector", "mains cover", "cover screw"))
        scene.view((92, 168, 30), (190, -430, 400), 62, floor=0.1)
        one = notes(scene.shoot(size, samples), scene, [("Red cover over everything with 220 V", (196, 244, 78), (400, 40)), ("The low voltage half stays open", at(95, 40, 2), (300, 575))])
        scene.show(*scene.box("lid", "mains cover", "cover screw"), extra=True)
        scene.view((118, 132, 22), (230, -600, 690), 74)
        two = notes(scene.shoot(size, samples), scene, [("Mains cable comes in here", (PLACE.gland, 288, 52), (560, 50)), ("Display", (140, -8, 47), (130, 560))])
        return [[("Then the cover goes on", one), ("In the box, before the cover goes on", two)]]
    part_sheet(scene, samples, file, "aurelia", "left", "1   MAIN BOARD (Aurelia)",
               ["It sits on the left tray (print 10), at the left side of the box. Outputs and Power Input point to the rear, Inputs to the front.",
                "Computer pictures with your own photo on the board. Heights come from photos, so try it with the real tray."],
               ([bar(*a) for a in L.corner_stop(b)] + [ring(*h) for h in b.holes] + [say("4 screw holes", [b.holes[3], b.holes[1]], (655, 240)), say("Corner", [(-2, 12)], (95, 400))], (12, 12, 7, 7)),
               dict(aim=(80, 146, 26), away=(190, -430, 400), lens=82),
               [("4 pads", [at(5, 156), at(115, 156)], (450, 70)), ("Corner stop", at(-2, -3, 1), (150, 530)), ("Supports", [at(27, 65), at(70, 1)], (480, 335))],
               [("4 nylon screws", [at(*b.holes[0], 2), at(*b.holes[1], 2)], (240, 565))],
               [(PAD, "4 pads: the board stands on them. You drill 2.5 mm holes, 10 deep, through its own holes, for 4 nylon screws M3 × 10."),
                (HOLD, "Corner stop: push the board into this corner first. Then it always sits in the same place."),
                (SUPPORT, "Supports without a screw: under the heavy transformer and under the long plug at the front.")], extra=extra)


def detector(scene, samples, file):
    at, b = spot("detector"), p.DETECTOR
    part_sheet(scene, samples, file, "detector", "left", "2   AC DETECTOR",
               ["It sits on the same left tray (print 10), to the right of the main board. Its 220 V screws point to the main board.",
                "Computer pictures with your own photo on the board. Heights come from photos, so try it with the real tray."],
               ([bar(*a) for a in L.corner_stop(b)] + [ring(*h) for h in b.holes] + [cross(*h) for h in b.free_holes]
                + [say("220 V screws", [(8, 72)], (150, 235)), say("Signal pins", [(54.3, 70)], (600, 240)), say("Corner", [(58.5, 8)], (600, 430))], (40, 40, 11, 11)),
               dict(aim=(198, 212, 24), away=(230, -330, 330), lens=84),
               [("4 pads", [at(2, 3), at(28, 3)], (100, 285)), ("Corner stop", at(58.5, -2, 1), (430, 555)), ("Supports", [at(3, 70), at(53, 135)], (560, 340))],
               [("4 nylon screws", [at(*b.holes[0], 2), at(*b.holes[1], 2)], (130, 285)), ("Signal pins stay outside the red cover", at(54, 60, 6), (470, 555))],
               [(PAD, "4 pads for 4 nylon screws M3 × 10. Drill through the 4 holes with an orange ring, 2.5 mm, 10 deep."),
                (HOLD, "Corner stop: push the board into this corner first."), (SUPPORT, "Supports without a screw."),
                (NO, "The 4 holes with a red cross stay empty: they are too near to the signal side, or a screw head has no room.")])


def relay(scene, samples, file):
    at, b = spot("relay"), p.RELAY
    y0, y1 = M.relay_hook
    part_sheet(scene, samples, file, "relay", "right", "3   RELAY BOARD",
               ["It sits in the middle of the right tray (print 9). The signal pins and the 5 V screws point to the right wall.",
                "Computer pictures with your own photo on the board. Heights come from photos, so try it with the real tray."],
               ([bar(*a) for a in L.corner_stop(b)] + [bar(-4.5, 0, y0, y1), ring(*b.holes[1]), ring(*b.holes[3]), cross(*b.holes[0]), cross(*b.holes[2])]
                + [say("2 screw holes", [b.holes[1]], (610, 437)), say("Hook", [(-2.5, 40)], (54, 240)), say("Corner", [(-2, 8)], (72, 437))], (36, 10, 22, 22)),
               dict(aim=(352, 132, 24), away=(150, -400, 330), lens=78),
               [("Hook", at(-1, 40, 3), (115, 110)), ("Corner stop", at(-2, 8, 2), (110, 425)), ("Supports", [at(78, 40), at(68, 0)], (440, 410)), ("Pads for 2 screws", [at(177, 2), at(177, 78)], (638, 565))],
               [("2 metal screws", [at(*b.holes[1], 2), at(*b.holes[3], 2)], (648, 565))],
               [(HOLD, "Hook and corner stop hold the left edge. Put it under the hook first, then lay the right side down."),
                (PAD, "Pads: the board stands on them. At the right, 2 metal screws M3 × 10 go through its own holes. You drill 2.5 mm, 10 deep."),
                (SUPPORT, "Supports without a screw. They carry the board when you press on it with a screwdriver."),
                (NO, "The 2 left holes stay empty: the blue screw blocks cover them.")])


def arduino(scene, samples, file):
    at, b = spot("arduino"), p.ARDUINO
    low = ("lid", "beam", "box front", "seam", "floor", "strap", "corner")

    def extra(scene, size):
        scene.paint("tray", *S.MARKS["right"], "clamp 1", "clamp 2")
        scene.show(*scene.box("lid", "beam"), extra=True)
        scene.view((478, 214, 36), (330, -190, 200), 86)
        one = notes(scene.shoot(size, samples), scene, [("USB plate (second print)", (497, 188, 50), (200, 540)), ("The plug goes straight into the Arduino", (512, 210.4, 42), (330, 150))])
        scene.show(*scene.box(*low), extra=True)
        scene.view((455, 214, 34), (-90, -210, 250), 70)
        two = notes(scene.shoot(size, samples), scene, [("USB socket", at(104, 15.4, 8), (600, 110)), ("Place for the 5 V jack", (470, 168, 50), (590, 560))])
        return [[("In the box, from outside", one), ("In the box, from inside", two)]]
    part_sheet(scene, samples, file, "arduino", "right", "4   ARDUINO MEGA",
               ["It sits on the right tray (print 9), in the rear right corner. Its USB socket looks at the opening in the right wall.",
                "Computer pictures with your own photo on the board. Your first test print already showed that the plug goes in."],
               ([bar(a, c, b.sheet_width, b.sheet_width + 4) for a, c in M.arduino_hooks] + [bar(a, c, -4, 1.5) for _, _, a, c in M.clamps] + [bar(102.4, 105.4, -3, 8)]
                + [say("2 hooks", [(3, 56), (87.5, 56)], (330, 50)), say("2 clamps", [(9, -2), (92.5, -2)], (330, 437)), say("USB", [(109, 15)], (700, 380))], (12, 26, 22, 22)),
               dict(aim=(434, 224, 26), away=(130, -270, 260), lens=84),
               [("2 hooks", at(3, 55, 3), (150, 60)), ("2 blocks for the clamps", [at(7, -5), at(93, -5)], (200, 500)), ("6 pads", [at(48, 45), at(87.5, 50)], (520, 90))],
               [("2 clamps, one screw each", [at(7, -5, 5), at(93, -5, 5)], (220, 500)), ("Hooks hold the rear edge", at(3, 55, 3), (330, 50))],
               [(HOLD, "2 hooks at the rear edge, 2 printed clamps at the front edge and a small stop at the right edge."),
                (PAD, "6 pads between the solder points. No screw goes through the Arduino, because the screw heads have no room there."),
                "Put the rear edge under the hooks first, then screw the clamps on.",
                "The right clamp has a small peg. It sits in a hole of the board and takes the push when you plug the USB cable in."],
               more=("clamp 1", "clamp 2", "clamp screw 1", "clamp screw 2"), extra=extra)


def breadboard(scene, samples, file):
    at, b = spot("breadboard"), p.BREADBOARD
    w, d = b.size
    part_sheet(scene, samples, file, "breadboard", "right", "5   BREADBOARD",
               ["It sits at the front of the right tray (print 9).", "Computer pictures with your own photo on the breadboard."],
               ([bar(a, c, d, d + 3.5) for a, c in M.clips] + [bar(a, c, -3.5, 0) for a, c in M.clips] + [bar(-3.5, 0, *M.ends[i][2:]) for i in (0, 1)] + [bar(w, w + 3.5, *M.ends[i][2:]) for i in (2, 3)]
                + [say("4 springs", [(45, d + 2), (125, d + 2)], (380, 55)), say("2 stops at each end", [(w + 2, 14)], (600, 437))], (9, 9, 30, 30)),
               dict(aim=(345, 40, 20), away=(110, -300, 250), lens=68),
               [("4 springs", [at(45, 57, -8), at(125, 57, -8)], (480, 80)), ("2 stops at each end", [at(168, 14, -11), at(168, 42, -11)], (590, 575))],
               [("It clicks in, no screws", at(125, -1, -6), (440, 545))],
               [(HOLD, "4 springs hold its long edges and 4 stops hold its ends. Press it down until it clicks. No screws and no glue."),
                "To take it out, bend the two springs of one long side away and lift the breadboard."])


def display(scene, samples, file):
    D = p.DISPLAY
    w, h = D.card
    size, low = (HALF, 620), (HALF, 480)
    up = lambda x, y: (x, h - y)
    photo = photo_panel("display", low, [ring(*up(*q), wide=6) for q in D.holes] + [say("4 screw holes", [up(*D.holes[0]), up(*D.holes[1])], (380, 50)), say("4 buttons", [up(*D.buttons[1]), up(*D.buttons[2])], (380, 430))],
                        (9, 9, 22, 22))
    place = where(scene, [(PLACE.display[0] - 13, PLACE.display[0] + w + 13, -12, 22)], samples, low)
    at = lambda x, y, back=0.0: (L.on_front(PLACE, x, y)[0], p.FRONT.stand - p.BOX.wall + back, L.on_front(PLACE, x, y)[1])
    scene.paint("pad", "display posts")
    scene.paint("hold", "display rings")
    front = ["display front, rest", *S.MARKS["front"]]
    scene.show(*front)
    scene.view((117, 0, 47), (-170, 330, 190), 88, floor=6)
    before = notes(scene.shoot(size, samples), scene, [("4 posts", [at(*D.holes[0]), at(*D.holes[1])], (400, 60)), ("Holes for the 4 push pins", [at(x, y, -11) for x, y in D.buttons[1:3]], (330, 560))])
    scene.show(*front, "real display", *scene.names("push pin", "card screw"))
    after = notes(scene.shoot(size, samples), scene, [("4 metal screws from behind", [at(x, y, 4) for x, y in D.holes[:2]], (400, 60)), ("Its cables go in here", [at(95, 22, 10), at(2.4, 28, 10)], (330, 560))])
    scene.paint("print", *front)
    scene.show(*scene.box("lid"), extra=True)
    scene.view((120, 0, 46), (120, -520, 170), 74)
    wide = (WIDE - 2 * GAP, 700)
    outside = [("Window for the screen", (152, -8, 57), (1310, 320)), ("Push pins: you press them, they press the buttons", (*L.on_front(PLACE, *D.buttons[3])[:1], -9, L.on_front(PLACE, *D.buttons[3])[1]), (1130, 610))]
    out = notes(scene.shoot(wide, samples), scene, outside)
    sheet("6   DISPLAY CARD", ["It sits behind the front wall, at the left. The display front of the second print carries it.",
                               "Computer pictures with your own photo on the card. You already tested the window and the buttons, and both were good."],
          [[("Your part", photo), ("Its place in the box", place)], [("Its place in the print, seen from behind", before), ("Your part in its place, seen from behind", after)], [("In the box, from outside", out)]], file,
          [(PAD, "4 posts: the card lies on them, and 4 metal screws M3 × 10 go in from behind."),
           (HOLD, "4 rings guide the push pins. Put the pins in before the card."),
           "Then 4 screws hold the plate at the front wall. Window and buttons are the same as in your first test print."])


def cables(scene, samples, file):
    size = (HALF, 620)
    X, Y, _ = L.INSIDE
    usb, (jx, jy), g, z = PLACE.arduino[1] + p.USB.centre, PLACE.jack, PLACE.gland, p.MAINS.height
    everything = scene.box()
    scene.show(*everything, extra=True)
    scene.view((X, 188, 40), (430, -210, 150), 92)
    one = notes(scene.shoot(size, samples), scene, [(("9", "USB cable"), (X + 42, usb, 42), (610, 200)), (("8", "5 V plug"), (X + 24, jy + 10, 41), (290, 500)), ("USB plate (second print)", (X + 8, 166, 62), (190, 130))])
    scene.show(*scene.box("lid", "beam", "box front", "seam", "floor", "strap", "corner"), extra=True)
    scene.view((455, 196, 34), (-210, -230, 250), 74)
    two = notes(scene.shoot(size, samples), scene, [("USB goes straight into the Arduino", at_usb(8), (310, 70)), ("Place for the 5 V jack", (jx + 15, jy + 10, 52), (450, 440))])
    scene.show(*everything, extra=True)
    scene.view((g + 20, Y, 44), (-230, 420, 170), 92)
    three = notes(scene.shoot(size, samples), scene, [("Cable gland", (g, Y + 24, z + 8), (150, 190)), (("7", "Mains cable"), (g - 6, Y + 80, 14), (130, 500)), ("Plate (print 11b)", (g - 10, Y + 8, 17), (560, 585))])
    scene.show(*scene.box("lid", "beam", "mains cover", "cover screw"), extra=True)
    scene.view((62, 246, 36), (230, -330, 330), 84)
    four = notes(scene.shoot(size, samples), scene, [("Nut of the gland", (g + 12, Y - 4, z + 8), (620, 60)), ("Into Power Input", (g, 232, z + 4), (170, 180))])
    sheet("7, 8, 9   THE THREE CABLES", ["USB and 5 V come in at the right wall. The mains cable comes in at the rear wall, just behind the main board.",
                                         "Computer pictures, not photos. All wires inside except the mains cable are left out."],
          [[("USB and 5 V, from outside", one), ("The same place from inside", two)], [("Mains cable, from outside", three), ("The same place from inside, without the red cover", four)]], file,
          ["USB: the plug goes through the wall into the Arduino. A cable tie through the two slots takes the pull.",
           "5 V: the adapter stays outside. The jack is not chosen yet, so the plate has only a mark. You drill the hole when you have the jack.",
           "Mains: an M20 cable gland holds the cable, so a pull doesn't reach the board.",
           "The mains plug stays out of the socket until a qualified person has checked the finished box."])


def at_usb(h):
    """The top of the Arduino's USB socket."""
    return PLACE.arduino[0] + 104, PLACE.arduino[1] + p.USB.centre, TOP + h


SHEETS = {"above": above_sheet, "open": open_sheet, "closed": closed_sheet, "apart": apart_sheet, "aurelia": aurelia, "detector": detector, "relay": relay, "arduino": arduino, "breadboard": breadboard,
          "display": display, "cables": cables}

if __name__ == "__main__":
    words = [w for w in sys.argv[1:] if w in SHEETS]
    rest = [w for w in sys.argv[1:] if w not in SHEETS]
    if not words or len(rest) not in (0, 2):
        sys.exit(__doc__)
    samples, out = (int(rest[0]), Path(rest[1])) if rest else (64, OUT)
    with tempfile.TemporaryDirectory() as folder:
        scene = S.Scene(folder, lit=True)
        scene.cables()
        for word in words:
            SHEETS[word](scene, samples, out / f"{FILE[word]}.png")
