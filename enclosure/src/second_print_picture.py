# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""One picture for the second print: everything on the printer plate, the new parts of the real box, and the new test pieces.

cad run enclosure/src/second_print_picture.py        writes out/04_visuals/second_print.png

It needs a running CAD server and takes about a minute. For a quick look, add the number of samples, a file name, and the panels
you want (bed, beam, front, usb, posts, pins, joint, nuts).
"""
import sys
from math import radians
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import beam as B
import blender_kit as K
import build123d as bd
import joints as J
import second_print as S
import test_pictures as P1
import test_pictures_2 as P2
import test_pieces as T
from cad import model
from mathutils import Matrix, Vector
from concept_pictures import bring_in, look, move
from test_walls import F, D

p = T.p
OUT = Path(__file__).resolve().parents[1] / "out/04_visuals/second_print.png"
REAL, TRIAL, SHELL = "#5a9a78", "#5f86b3", "#b9c0c9"       # goes into the real box, only for a test, comes with a later print
APART = 13                                               # the two cut posts stand this far left and right of the middle
TOP = p.PLATE.out + F.stand                              # end of a post when the display front lies on its face


def real_screw(length, pitch=0.5):
    """The team's screw with rings that look like its thread. Only for pictures: the model has a smooth 3.0 rod."""
    edge = [(r, -pitch * (i + s)) for i in range(round(length / pitch)) for r, s in ((1.25, 0), (1.5, 0.5))]
    outline = bd.Plane.XZ * bd.Polygon((0, 0), *edge, (1.25, -length), (0, -length), align=None)
    return J.cross_head() + bd.revolve(outline, bd.Axis.Z)


@model
def cut_posts():
    """An old post and a new one, cut open through the middle, each with the card and a screw."""
    out, keep = [], bd.Pos(0, 50, 0) * bd.Box(200, 100, 200)
    skin = bd.Pos(0, 0.02, 0) * bd.Box(200, 0.04, 200)
    for x, name in ((-APART, "old"), (APART, "new")):
        end, deep = bd.Plane((x, 0, TOP)), F.post[1]
        hole = [J.insert_hole(end), bd.Pos(x, 0, TOP + 0.5 - deep / 2) * bd.Cylinder(p.JOINT.hole / 2, deep + 1)] if name == "old" else J.thread_hole(end)
        post = bd.Pos(x, 0, p.PLATE.out / 2) * bd.Box(22, 16, p.PLATE.out) + bd.Pos(x, 0, TOP / 2) * bd.Cylinder(F.post[0] / 2, TOP) - hole
        card = bd.Pos(x, 0, TOP + 0.8) * (bd.Box(17, 12, 1.6) - bd.Cylinder(D.hole_width / 2, 3))
        out += [T.named(post & keep, f"{name} post", T.LIGHT), T.named(post & skin, f"{name} cut", T.DARK), T.named(card & keep, f"{name} card", T.GREY),
                T.named(bd.Pos(x, 0, TOP + 1.6) * real_screw(F.screw), f"{name} screw", T.STEEL)]
    return bd.Compound(label="cut_posts", children=out)


def posts(folder, samples):
    K.new_scene()
    color = {"post": K.paint("PLA 6", REAL, 0.5, soft_edge=0.1), "cut": K.paint("cut", "#c4dfd0", 0.8), "card": K.paint("card", "#2f6b57", 0.5),
             "screw": K.paint("steel", "#8b9098", 0.3)}
    for name, o in bring_in(cut_posts(), folder).items():
        look(o, color[name.split()[1]])
        if name.endswith("cut"):
            move(o, 0, -0.05, 0)
    labels = [("OLD: hole 4.2, made for a metal insert", (-APART, 0, -4), (0, 0)), (f"NEW: hole {p.JOINT.thread_hole}", (APART, 0, -4), (0, 0)),
              ("Free space: the screw is loose", (-APART - 1.8, -0.2, TOP - 5), (-40, -250)), ("The thread bites into the plastic", (APART + 1.4, -0.2, TOP - 5), (40, -250)),
              ("Your card", (5.2, 0, TOP + 0.8), (-34, 64))]
    return P1.shot(folder, "posts", (0, 0, 9.6), (0, -300, 60), 205, 0, samples, labels)


@model
def one_screw():
    return T.named(real_screw(F.screw), "one screw", T.STEEL)


def front(folder, samples):
    P2.COLOR["6"] = REAL
    return P2.display(folder, samples, S.front_together_2(), "New display front, face down")


def usb(folder, samples):
    """The new USB plate and four of the team's screws in front of the new piece of wall, seen from outside the box."""
    K.new_scene()
    parts = P2.parts_of(S.usb_together_2(), folder, "4", {"USB plate": (34, 0, 0), "plate screw": (66, 0, 0)})
    look(parts["USB plate 2"], K.paint("PLA real", REAL, 0.5, soft_edge=0.25))
    x, (y, z), (w, h) = S.L.INSIDE[0] + p.BOX.wall, S.W.middle("right"), S.W.opening("right")
    labels = [("New piece of wall", (x, y + 42, z + 27), (70, -60)), ("New USB plate", (x + 37, y - 20, z - 27), (-150, 62)),
              ("4 screws M3 × 10", (x + 69, y + w / 2 + 5, z + h / 2 + 5), (54, 92))]
    return P1.shot(folder, "usb", (x + 22, y, z - 4), (300, -260, 170), 70, z - h / 2 - 22, samples, labels)


def joint(folder, samples):
    return P1.joint(folder, samples, S.joint_together_2(), "New half A2")


def nuts(folder, samples):
    """Half A3 pulled away from half B, seen from the side where the two nuts go in."""
    K.new_scene()
    blue, gold, steel = K.paint("PLA 1", TRIAL, 0.5, soft_edge=0.25), K.paint("brass", "#c79a2b", 0.35), K.paint("steel", "#6c7178", 0.35)
    apart = {"joint half A": -14, "joint half B": 44, "nut": -44, "screw": 74, "pin": 15}
    for name, o in bring_in(S.joint_together_3(), folder).items():
        kind = next(k for k in apart if name.startswith(k))
        look(o, {"nut": gold, "screw": steel}.get(kind, blue))
        move(o, apart[kind], 0, 0)
    labels = [("New half A3", (-36, -2, 50), (-20, -40)), ("Half B", (66, -2, 50), (0, -30)), ("2 nuts M3", (-50, 5, 28), (-60, -70)), ("Your screws", (84, 5, 29), (-100, -20))]
    return P1.shot(folder, "nuts", (8, 10, 20), (-250, 300, 190), 74, -3, samples, labels)


def beam(folder, samples):
    """The beam on its four half posts. The lid halves above it are only strips, and come with a later print."""
    K.new_scene()
    green, gold, steel = K.paint("PLA real", REAL, 0.5, soft_edge=0.25), K.paint("brass", "#c79a2b", 0.35), K.paint("steel", "#6c7178", 0.35)
    grey, lid = K.paint("later", SHELL, 0.5, soft_edge=0.25), K.paint("lid", "#dfe3e8", 0.5, soft_edge=0.25)
    for name, o in bring_in(B.beam_together(), folder).items():
        side = -1 if "left" in name else 1
        if name.startswith("lid screw"):
            look(o, steel); move(o, side * 16, 0, 78)
        elif name.startswith("lid"):
            look(o, lid); move(o, side * 16, 0, 46)
        elif name.startswith("nut"):
            look(o, gold); move(o, side * 17, 0, 0)
        elif name.startswith("beam screw"):
            look(o, steel); move(o, 0, 0, 20)
        else:
            look(o, green if name == "beam" else grey)
    long = p.BEAM.long
    labels = [("The beam: one piece, 29 cm long", (-9, 92, -8), (-150, 130)), ("Nut, goes in from the side", (-22, 24, -4), (-60, 140)),
              ("Lid, comes later", (34, 200, 49), (90, -60)), ("Wall post, comes later", (-9, long - 6, -45), (20, 100))]
    return P1.shot(folder, "beam", (0, 140, 4), (-420, -300, 250), 64, -62, samples, labels)


def pins(folder, samples):
    """The three wider pins, standing the way their numbers are read."""
    K.new_scene()
    blue = K.paint("PLA 1", P1.COLOR["1"], 0.5, soft_edge=0.15)
    step = 13
    for i, pin in enumerate(S.WIDER):
        for o in bring_in(pin(), folder).values():
            look(o, blue)
            o.matrix_world = Matrix.Translation(Vector((step * i, 0, 0)) * K.MM) @ Matrix.Rotation(radians(90), 4, "Z") @ o.matrix_world
    labels = [(text, (step * i, -7.6, 1), (0, 52)) for i, text in enumerate(("48 = 4.8 wide", "49 = 4.9 wide", "50 = 5.0 wide"))]
    return P1.shot(folder, "pins", (step, -1.5, 1), (0, -95, 250), 176, 0, samples, labels)


def bed(folder, samples):
    """Everything the lab prints, the way it lies on the printer plate."""
    K.new_scene()
    blue, green = K.paint("PLA 1", TRIAL, 0.5, soft_edge=0.25), K.paint("PLA real", REAL, 0.5, soft_edge=0.25)
    P1.on_bed(OUT.parents[1] / "03_test_pieces/parts", p.TEST.plate_second, lambda name: blue if name.startswith(("joint", "pin", "usb_wall")) else green)
    K.box(0, 256, 0, 256, -2, -0.02, K.paint("bed", "#3b4048", 0.8))
    labels = [("Beam", (136, 121, 15), (0, 0)), ("Display front", (189, 190, 3), (0, 0)), ("USB plate", (196, 147, 3), (0, 0)), ("Blank plate for the rear", (62, 58, 3), (0, 0)),
              ("3 clips", (104, 226, 10), (-96, -6)), ("", (102, 247, 10), (-98, 28)), ("", (229, 111, 10), (0, 0)),
              ("Piece of wall", (18, 190, 60), (-70, -50)), ("Half A3", (54, 126, 40), (0, 0)), ("Half A2", (126, 40, 40), (0, 0)), ("6 pins", (183, 32, 3.6), (70, 34))]
    return P1.shot(folder, "bed", (128, 126, 4), (0, -190, 600), 62, -2, samples, [l for l in labels if l[0]])


PANELS = (("1  Everything the lab prints: 16 pieces", bed), ("2  The beam under the lid, a real part", beam),
          ("3  New display front: four screws hold your card", front), ("4  New USB plate: the same four screws", usb),
          ("5  Why your screws are loose in the first print", posts), ("6  Wider pins, two of each. Start with 48", pins),
          ("7  Half A2: your screws straight in the plastic", joint), ("8  Half A3: the same screws in nuts", nuts))

if __name__ == "__main__":
    samples = int(sys.argv[1]) if len(sys.argv) > 1 else 64
    file = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    P1.sheet("SECOND PRINT   Real parts of the box, and the last test pieces",
             "Computer pictures, not photos. Green parts go into the real box. Blue parts are only for tests. Grey parts come later.",
             PANELS, samples, sys.argv[3:]).save(file)
    print("wrote", file)
