# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Pictures of the first test prints: the plate, and how each test goes together.

cad run enclosure/src/test_pictures.py FOLDER        writes out/04_visuals/test_prints_1.png

FOLDER holds the STL files that `test_pieces.py files FOLDER` wrote. It needs a running CAD server and takes about a minute.
For a quick look, add the number of samples, a file name, and the panels you want (plate, joint, block, tray).
"""
import sys
import tempfile
from math import cos, sin
from pathlib import Path

import bpy
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_kit as K
import test_pieces as T
from concept_pictures import bring_in, look, move

p = T.p
OUT = Path(__file__).resolve().parents[1] / "out/04_visuals/test_prints_1.png"
SIZE = (960, 640)
COLOR = {"1": "#5f86b3", "2": "#d08a3c", "3": "#5a9a78"}                      # one colour per test
TEST = {"joint": "1", "pin": "1", "insert": "2", "tray": "3", "clip": "3"}       # which test a file belongs to


def paints():
    return {k: K.paint(f"PLA {k}", c, 0.5, soft_edge=0.25) for k, c in COLOR.items()}


def shot(folder, name, aim, away, lens, floor, samples, labels):
    """Render the scene and write the labels at points given in mm: (text, point, shift in pixels)."""
    camera = K.stage(aim, away, lens, floor, 0.7, plain=True)
    file = Path(folder) / f"{name}.png"
    K.render(file, SIZE, samples)
    picture = K.on_color(file)
    draw = ImageDraw.Draw(picture)
    face = K.font(21, True)
    for text, point, (dx, dy) in labels:
        x, y = K.on_picture(camera, point, SIZE)
        if dx or dy:
            draw.line((x, y, x + dx, y + dy), fill=K.INK, width=2)
            draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill=K.INK)
        K.tag(draw, x + dx, y + dy, text, face)
    return picture


def on_bed(parts, places, paint):
    """The STL files on the printer bed. places: file name -> corners. paint(name): its material."""
    for name, corners in places.items():
        for x, y in corners:
            bpy.ops.wm.stl_import(filepath=str(Path(parts) / f"{name}.stl"), global_scale=K.MM)
            o = bpy.context.object
            o.location = (x * K.MM, y * K.MM, 0)
            o.data.materials.clear()
            o.data.materials.append(paint(name))


def plate(folder, parts, samples):
    K.new_scene()
    color = paints()
    on_bed(parts, p.TEST.plate_1, lambda name: color[TEST[name.split("_")[0]]])
    K.box(38, 232, 46, 184, -2, -0.02, K.paint("bed", "#3b4048", 0.8))
    labels = [("3  Tray piece with rail", (90, 67, 2), (0, 56)), ("2  Insert block", (60, 127, 12), (-104, 0)), ("1  Half A", (150, 67, 2), (0, 56)),
              ("1  Half B", (198, 67, 2), (10, 56)), ("1  Eight pins", (211, 122, 3), (104, -34)), ("3  Three clips", (122, 153, 10), (0, -52))]
    return shot(folder, "plate", (134, 113, 6), (0, -260, 640), 88, -2, samples, labels)


def joint(folder, samples, handle=None, title="Half A"):
    """The joint pulled apart, seen from inside the box. Without inserts, only the screws hold it."""
    K.new_scene()
    color = paints()
    gold, steel = K.paint("brass", "#c79a2b", 0.35), K.paint("steel", "#6c7178", 0.35)
    apart = {"joint half A": -30, "joint half B": 30, "insert": -13, "screw": 52, "pin": 0}
    for name, o in bring_in(handle or T.joint_together(), folder).items():
        kind = next(k for k in apart if name.startswith(k))
        look(o, {"insert": gold, "screw": steel}.get(kind, color["1"]))
        move(o, apart[kind], 0, 0)
    labels = [(title, (-48, -2, 50), (0, 0)), ("Half B", (50, -2, 50), (0, 0)), ("Pin", (0, 2.5, 46), (0, -46)), ("Screw M3 × 10", (59, 5, 26), (-24, -196))]
    if not handle:
        labels.append(("Insert", (-16, 5, 26), (-10, -62)))
    return shot(folder, "joint", (2, 10, 21), (70, 300, 235), 78, -3, samples, labels)


def block(folder, samples):
    """The insert block with inserts on their way in, from above and from the front."""
    K.new_scene()
    color = paints()
    gold = K.paint("brass", "#c79a2b", 0.35)
    for o in bring_in(T.insert_block(), folder).values():
        look(o, color["2"])
    long, wide = p.JOINT.insert[1], p.JOINT.insert[0]
    for i in range(4):
        x = 16 * (i + 0.5)
        for place, axis in (((x, 7, 22 + 9), "z"), ((x, -9, 6), "y")):
            K.cylinder(*place, wide / 2, long, axis, gold)
            bore = [v + (long / 2 - 0.2 if a == axis else 0) * (1 if axis == "z" else -1) for v, a in zip(place, "xyz")]
            K.cylinder(*bore, 1.5, 0.6, axis, K.paint("bore", "#2b2417"))
    labels = [("44 = hole of 4.4 mm", (56, 0, 15), (172, 44)), ("4 holes from above", (56, 7, 33), (36, -50)), ("4 holes from the front", (8, -12, 6), (10, 70))]
    return shot(folder, "block", (32, 3, 12), (-70, -290, 190), 104, 0, samples, labels)


def tray(folder, samples):
    """The tray piece with its clips, three kinds of cable, and a screw in the rail."""
    K.new_scene()
    color = paints()
    steel, white, black = K.paint("steel", "#6c7178", 0.35), K.paint("nylon", "#f4f4f0", 0.5), K.paint("black", "#202226", 0.5)
    for name, o in bring_in(T.tray_together(), folder).items():
        look(o, color["3"] if name == "tray piece" else K.paint(name, "#b9d3c5", 0.5, soft_edge=0.25))
    foot = p.TRAY.thick + p.CLIP.boss + p.CLIP.foot[1]
    for i in range(3):
        x = T.STEP * (i + 0.5)
        K.cylinder(x, T.CLIP_Y, foot + 1.5, 2.75, 3, "z", steel)
    base = T.CLIP_Y - p.CLIP.foot[0] / 2                                       # where the clips begin
    low, (x1, x2, x3) = p.TRAY.thick + p.CLIP.boss, [T.STEP * (i + 0.5) for i in range(3)]
    for k, (dy, dz, c) in enumerate(((-2.4, 4, "#d23b3b"), (0, 4, "#e4a72f"), (2.4, 4, "#3d6fd6"), (-1.3, 6.2, "#2f9e5b"), (1.3, 6.2, "#8d59c4"), (0, 8.4, "#ececec"))):
        y, z = base + 21.2 + dy, low + dz + 0.9                                # short pieces, so every clip stays visible
        K.cable([(x1 - 13 - k % 3, y, z), (x1 + 10, y, z)], 0.9, K.paint(f"wire {k}", c, 0.45))
    for k in range(20):                                                        # a flat cable has 20 wires
        y = base + 16.8 + 1.27 * k
        K.cable([(x2 - 10, y, low + 3.7), (x2 + 10, y, low + 3.7)], 0.62, K.paint(f"flat {k}", "#c23a3a" if k == 0 else "#aeb4bb", 0.5))
    y, z = base + 25, low + 6 + 3.6
    K.cable([(x3 - 10, y, z), (x3 + 16, y, z)], 3.5, black)
    for k in (-1, 0, 1):                                                       # the cable tie, through the tunnel and over the cable
        loop = [(12 * sin(a), 5.4 - 12 * cos(a)) for a in (-0.95, -0.6, -0.3, 0, 0.3, 0.6, 0.95)] + [(5.2, 2.6), (3.2, 4.2), (0, 4.7), (-3.2, 4.2), (-5.2, 2.6)]
        K.cable([(x3 + 1.1 * k, y + u, z + v) for u, v in (*loop, loop[0])], 0.65, white, 1)
    x, edge = 10, p.TEST.drill_edge[0]                                         # screw and spacer at the mark for M3
    top = p.TRAY.thick + p.MOUNT.rail_height
    K.cylinder(x, edge, top + p.MOUNT.spacer / 2, 3, p.MOUNT.spacer, "z", white)
    K.cylinder(x, edge, top + p.MOUNT.spacer + 1.5, 2.75, 3, "z", steel)
    x, edge = 43, p.TEST.drill_edge[1]                                         # a drill above the mark for M4
    K.cylinder(x, edge, top + 19, 2.25, 30, "z", steel)
    labels = [("Drill at the marks", (43, 5.2, 40), (-150, -10)), ("Screw and spacer", (10, 3.5, 22), (96, -56)), ("Jumper wires", (-1, 41, 15), (104, 40)),
              ("Flat cable", (24, 62, 12), (30, 90)), ("Any cable, with a tie", (70, 45, 19), (-50, -92))]
    return shot(folder, "tray", (34, 32, 17), (-70, 325, 265), 104, 0, samples, labels)


def sheet(title, text, panels, samples, only=()):
    """All pictures on one sheet. A panel is (title, function, its inputs)."""
    w, h = SIZE
    top, gap = 150, 74
    out = Image.new("RGB", (2 * w, top + (len(panels) + 1) // 2 * (h + gap)), "white")
    draw = ImageDraw.Draw(out)
    draw.text((40, 26), title, font=K.font(42, True), fill=K.INK)
    draw.text((40, 92), text, font=K.font(25), fill="#59636f")
    with tempfile.TemporaryDirectory() as folder:
        pictures = [(name, draw_it(folder, *more, samples) if not only or draw_it.__name__ in only else Image.new("RGB", SIZE, "#fafbfc"))
                    for name, draw_it, *more in panels]
    for i, (title, picture) in enumerate(pictures):
        x, y = (i % 2) * w, top + (i // 2) * (h + gap)
        draw.text((x + 40, y + 14), title, font=K.font(30, True), fill=K.INK)
        out.paste(picture, (x, y + gap))
    return out


if __name__ == "__main__":
    samples = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    file = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT
    sheet("TEST PRINTS 1   Joint, inserts, drill rail and cable clips",
          "Computer pictures, not photos. The colours only show which test a part belongs to: you print everything in one PLA.",
          (("Plate 1, the way it prints", plate, sys.argv[1]), ("Test 1: the joint, seen from inside the box", joint),
           ("Test 2: which hole fits your inserts?", block), ("Test 3: drill the rail, try the clips", tray)), samples, sys.argv[4:]).save(file)
    print("wrote", file)
