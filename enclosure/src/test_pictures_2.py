# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Pictures of the second and third test print: both plates, and how tests 4, 5 and 6 go together.

cad run enclosure/src/test_pictures_2.py FOLDER        writes out/04_visuals/test_prints_2.png
cad run enclosure/src/test_pictures_2.py choice        writes out/04_visuals/display_choice.png: the two windows to choose from

FOLDER holds the STL files that `test_walls.py files FOLDER` wrote. It needs a running CAD server and takes about a minute.
For a quick look, add the number of samples, a file name, and the panels you want (usb_plates, display_plate, usb, usb_ready, gland, display).
"""
import sys
import tempfile
from math import radians
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_kit as K
import test_walls as T
import wall_plates as W
from concept_pictures import bring_in, load_one, look, move, screen
from test_pictures import SIZE, on_bed, sheet, shot

p, L = T.p, T.L
OUT = Path(__file__).resolve().parents[1] / "out/04_visuals/test_prints_2.png"
COLOR = {"4": "#5f86b3", "5": "#d08a3c", "6": "#8d79b8"}                       # one colour per test
TEST = {"usb_corner": "4", "usb_plate": "4", "blank_plate": "4", "rear_plate": "5"}
BRASS, STEEL, BLACK = ("#c79a2b", 0.35), ("#6c7178", 0.35), ("#26292e", 0.45)
BOUGHT = {"insert": BRASS, "card insert": BRASS, "plate screw": STEEL, "card screw": STEEL, "board screw": STEEL, "Arduino": ("#1f7f93", 0.5),
          "USB plug": BLACK, "cable gland": BLACK, "gland nut": BLACK, "mains cable": ("#4a4f57", 0.5), "display card": ("#2f6b57", 0.5)}


def paint(test):
    return K.paint(f"PLA {test}", COLOR[test], 0.5, soft_edge=0.25)


def parts_of(handle, folder, test, away):
    """Bring an assembly in, colour it and pull it apart. away: start of a label -> shift in mm, or None to leave the part out."""
    plain = paint(test)
    out = {}
    for name, o in bring_in(handle, folder).items():
        color = next((K.paint(name, *c) for k, c in BOUGHT.items() if name.startswith(k)), plain)
        look(o, color)
        shift = next((v for k, v in away.items() if name.startswith(k)), (0, 0, 0))
        if shift is None:
            for c in (o, *o.children_recursive):
                c.hide_render = True
        else:
            move(o, *shift)
        out[name] = o
    return out


def usb_plates(folder, parts, samples):
    K.new_scene()
    colors = {t: paint(t) for t in "45"}
    on_bed(parts, p.TEST.plate_2, lambda name: colors[TEST[name]])
    K.box(12, 222, 34, 230, -2, -0.02, K.paint("bed", "#3b4048", 0.8))
    labels = [("4  USB corner", (72, 96, 14), (-64, 128)), ("5  Rear plate", (175, 70, 3), (84, 50)), ("4  USB plate", (150, 150, 3), (150, 0)),
              ("4  Blank plate", (68, 189, 3), (-60, -70))]
    return shot(folder, "usb_plates", (118, 128, 10), (0, -300, 640), 74, -2, samples, labels)


def display_plate(folder, parts, samples):
    K.new_scene()
    color = paint("6")
    on_bed(parts, p.TEST.plate_3, lambda name: color)
    K.box(50, 206, 78, 242, -2, -0.02, K.paint("bed", "#3b4048", 0.8))
    labels = [("6  Display front, face down", (128, 101, 3), (0, 62)), ("6  Sixteen push pins, four sizes", (139, 222, 8), (-40, -52))]
    return shot(folder, "display_plate", (128, 158, 6), (0, -260, 640), 88, -2, samples, labels)


def usb(folder, samples):
    """The USB corner pulled apart, seen from outside the box."""
    K.new_scene()
    parts_of(T.usb_together(), folder, "4", {"USB plate": (56, 0, 0), "plate screw": (88, 0, 0), "USB plug": (92, 0, 0), "Arduino": (0, 0, 40),
                                             "board screw": (0, 0, 72), "insert": (12, 0, 0)})
    x, (y, z), (w, h), t = T.X + p.BOX.wall, W.middle("right"), W.opening("right"), p.PLATE.post
    K.box(T.X - 0.1, x + 0.1, y - t / 2 - 0.1, y + t / 2 + 0.1, z - h / 2, z + h / 2, K.paint("cut", "#d9403a"))       # the thin post, in red
    labels = [("USB corner", (T.START + 6, T.AY + 4, T.RAIL), (-90, 80)), ("Arduino", (T.AX + 30, T.AY + 27, T.TOP + 40), (-90, -90)),
              ("USB plate", (x + 59, y - 20, z - 20), (-30, 100)), ("Your USB plug", (x + 125, y + 19, z), (0, 84)),
              ("Thin post: cut it out", (x, y, z - 2), (-100, 190))]
    return shot(folder, "usb", (T.X + 14, y + 6, 46), (250, -330, 230), 62, T.LOW - 6, samples, labels)


def usb_ready(folder, samples):
    """The corner with the plug in place. The cable tie holds the cable at the plate."""
    K.new_scene()
    parts_of(T.usb_together(), folder, "4", {})
    x, r = T.X + p.BOX.wall + p.PLATE.out, 2.3
    y, z = T.AY + p.USB.centre, T.TOP + p.USB.centre_height
    end = T.AX + T.A.size[0] + p.USB.out + p.USB.plug_gap + p.USB.plug_length
    tie, middle = W.middle("right")[0] + W.tie_slots()[0][0], W.middle("right")[1]
    black, white = K.paint("cable", "#26292e", 0.45), K.paint("nylon", "#f4f4f0", 0.5)
    K.cable([(end - 2, y, z), (end + 16, y, z), (end + 20, y - 26, z - 6), (x + 16, y - 40, middle), (x + r + 0.3, y - 48, middle), (x + r + 0.3, tie - 14, middle),
             (x + 14, tie - 34, T.LOW), (x + 60, tie - 120, T.LOW - 3)], r, black, 14)
    high = p.PLATE.tie[2] / 2
    for k in (-1.2, -0.4, 0.4, 1.2):                                           # the tie: behind the plate, out of both slots, over the cable
        loop = [(-4.4, -high), (0.6, -high), (4.6, -2.6), (5.2, 0), (4.6, 2.6), (0.6, high), (-4.4, high)]
        K.cable([(x + u, tie + k, middle + v) for u, v in (*loop, loop[0])], 0.6, white, 1)
    K.box(x + 1.4, x + 5.4, tie - 2.4, tie + 2.4, middle + 2.6, middle + 6, white)
    labels = [("The tie holds the cable at the plate", (x + 5, tie, middle), (30, 190)), ("About 10 cm of loose cable", (end + 18, y - 20, z - 4), (110, 120)),
              ("Plug all the way in", (x + 14, y, z + 5), (60, -190))]
    return shot(folder, "usb_ready", (T.X + 14, y - 20, 36), (330, -270, 230), 74, T.LOW - 6, samples, labels)


def gland(folder, samples):
    """The rear plate with its gland pulled apart, seen from behind the box."""
    K.new_scene()
    parts_of(T.rear_together(), folder, "5", {"rear wall": None, "insert": None, "plate screw": None, "cable gland": (0, 44, 0), "gland nut": (0, -30, 0),
                                              "mains cable": None})
    g, y, z = p.PLACE.gland, T.Y + p.BOX.wall, p.MAINS.height
    K.cable([(g, y - 70, z), (g, y + 150, z)], p.MAINS.cable / 2, K.paint("spare cable", "#4a4f57", 0.5))
    labels = [("Nut, from inside", (g + 14, y - 34, z + 2), (-10, -150)), ("Rear plate", (g + 30, y, z - 30), (-60, 90)), ("Cable gland", (g, y + 66, z + 12), (20, -110)),
              ("Spare piece of cable, 8 thick", (g, y + 120, z), (-40, 110))]
    return shot(folder, "gland", (g, y + 16, z - 4), (330, 280, 190), 70, z - 56, samples, labels)


def display(folder, samples, handle=None, title="Display front, face down"):
    """The display front lies face down, and everything goes in from behind."""
    K.new_scene()
    up = {"push pin": 26, "display card": 64, "card screw": 96}
    parts = parts_of(handle or T.front_together(), folder, "6", {"front wall": None, "insert": None, "plate screw": None})
    c, z = W.middle("front")
    turn = Matrix.Translation(Vector((-c, z, p.PLATE.out + p.BOX.wall)) * K.MM) @ Matrix.Rotation(radians(90), 4, "X")    # the front looks down now
    for name, o in parts.items():
        o.matrix_world = turn @ o.matrix_world
        move(o, 0, 0, next((v for k, v in up.items() if name.startswith(k)), 0))
    top = p.PLATE.out + T.F.stand
    pin = W.on_card(*T.D.buttons[3])
    labels = [(title, (-40, -27, 3), (-190, 62)), ("Push pins: drop them in", (pin[0], -pin[1], 34), (230, 30)),
              ("Your card, glass down", (-30, 0, top + up["display card"]), (-230, 50)), ("4 screws M3 × 10", (47.5, -17, top + 100), (150, -20))]
    return shot(folder, "display", (4, 0, 54), (-120, -330, 230), 54, -4, samples, labels)


# ------------------------------------------------------------------ the choice of the window
def front_view(folder, samples, one_opening):
    """The finished display front on the wall of the box."""
    K.new_scene()
    parts_of(T.front_together(), folder, "6", {"front wall": (0, 0, 0)} | ({"display front": None, "push pin": None} if one_opening else {}))
    if one_opening:
        look(load_one(T.display_front_open(), folder), K.paint("front", "#dfe3e8", 0.5, soft_edge=0.25))
    for o in bpy.data.objects:                             # the real colours: dark box, light front
        for name, color in (("front wall", "#59626d"), ("display front", "#dfe3e8"), ("push pin", "#dfe3e8")):
            if o.name.startswith(name) and o.type == "MESH":
                look(o, K.paint(name, color, 0.5, soft_edge=0.25))
    screen()
    x, z = W.middle("front")
    K.box(x - 60, x + 60, 40, 41, z - 40, z + 40, K.paint("inside of the box", "#2b2f35", 0.9))
    labels = [("Glass", (x + 24, -4, z + 10), (20, -140)), ("Buttons: push your finger in", (x + 10, 0, z - 16), (-150, 150)) if one_opening else
              ("Push pins", (x + 10, -8, z - 16), (-60, 120))]
    return shot(folder, f"front_{one_opening}", (x, 0, z), (-70, -330, 90), 62, -8, samples, labels)


def choice(samples):
    """Both windows side by side."""
    w, h = SIZE
    out = Image.new("RGB", (2 * w, h + 250), "white")
    draw = ImageDraw.Draw(out)
    draw.text((40, 26), "DISPLAY FRONT   Which window do you want?", font=K.font(42, True), fill=K.INK)
    draw.text((40, 92), "Computer pictures, not photos. The card sits at the same place in both.", font=K.font(25), fill="#59636f")
    texts = (("A   Window for the glass, push pins for the buttons   (recommended)", "Closed front. You see only the glass and four pins. This is the one on plate 3."),
             ("B   One opening for the glass and the buttons", "No loose pins. But you see the green card, and dust gets in."))
    with tempfile.TemporaryDirectory() as folder:
        for i, (title, text) in enumerate(texts):
            out.paste(front_view(folder, samples, bool(i)), (i * w, 206))
            draw.text((i * w + 40, 150), title, font=K.font(27, True), fill=K.INK)
            draw.text((i * w + 40, h + 206), text, font=K.font(23), fill=K.INK)
    return out


PANELS = (("Plate 2, the way it prints", usb_plates, "parts"), ("Plate 3, the way it prints", display_plate, "parts"),
          ("Test 4: the USB corner, pulled apart", usb), ("Test 4: ready to try", usb_ready),
          ("Test 5: the rear plate and its cable gland", gland), ("Test 6: put the display front together from behind", display))


if __name__ == "__main__":
    samples = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    if sys.argv[1] == "choice":
        file = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT.with_name("display_choice.png")
        choice(samples).save(file)
    else:
        file = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT
        sheet("TEST PRINTS 2   USB corner, cable gland and display front",
              "Computer pictures, not photos. The colours only show which test a part belongs to.",
              [(title, draw_it, *(sys.argv[1] for _ in more)) for title, draw_it, *more in PANELS], samples, sys.argv[4:]).save(file)
    print("wrote", file)
