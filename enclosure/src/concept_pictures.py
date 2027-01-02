# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Concept renders of Phase 2.

cad run enclosure/src/concept_pictures.py shells         writes out/04_visuals/concept_shells.png
cad run enclosure/src/concept_pictures.py recommended    writes out/04_visuals/concept_recommended.png

Both need a running CAD server and take about a minute. For a quick look, add the number of samples and a file name.
"""
import json
import sys
import tempfile
from math import radians
from pathlib import Path

import bpy
from cad.blender import load
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_kit as K
import concept_layouts as CL
import layout as L
import shells as S
import volumes as V

p = S.p
OUT = Path(__file__).resolve().parents[1] / "out"
FLOOR = -p.BOX.floor
PLA = {"base": "#69747f", "wall": "#8b98a6", "lid": "#c9d0d8", "beam": "#343c46", "plate": "#f4f5f7", "post": "#343c46", "rail": "#434d58"}


def look(shape, material):
    for o in (shape, *shape.children_recursive):
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(material)


def middle(shape):
    """Centre of a part in mm."""
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in (shape, *shape.children_recursive) if o.type == "MESH" for c in o.bound_box]
    return [(min(v[i] for v in points) + max(v[i] for v in points)) / 2 / K.MM for i in range(3)]


def move(shape, dx, dy, dz):
    """Shift a part by mm. The loader puts all parts under one scaled parent, so this has to happen in world positions."""
    bpy.context.view_layer.update()
    shape.matrix_world = Matrix.Translation(Vector((dx, dy, dz)) * K.MM) @ shape.matrix_world


def bring_in(handle, folder):
    """The CAD model in Blender: label -> object."""
    glb = Path(folder) / f"{handle.name}.glb"
    handle.export(str(glb))
    return {path.split("/")[-1]: o for path, o in load(glb).objects.items() if path.split("/")[-1] != handle.name}


# ------------------------------------------------------------------ the six shells, pulled apart
def away(s, label, kind, c):
    """How far a part moves, so that every joint can be seen."""
    X, Y = s.size[0] - 2 * S.W, s.size[1] - 2 * S.W

    def side(v, cuts):
        """Sections move away from each other: first one back, last one forward."""
        return (sum(v > cut - S.W for cut in cuts) - len(cuts) / 2) * (48 if len(cuts) < 2 else 36)
    x, y = side(c[0], s.base_x), side(c[1], s.base_y)
    if kind == "lid":
        return x, y, 185
    if kind == "beam":
        return 0, 0, 92
    if kind in ("plate", "wall"):
        out = 62 if kind == "plate" else 34
        if c[1] < 0 or c[1] > Y:
            return x, y + (out if c[1] > 0 else -out), 0
        return x + (out if c[0] > 0 else -out), y, 0
    if kind in ("post", "rail"):
        return 0, 0, 0
    return (x, y, 0) if s.kind != "frame" else (x, y, -48)


def one_shell(concept, folder, samples):
    s = S.by_key(concept.__name__)
    K.new_scene()
    paints = {k: K.paint(k, color, 0.55, soft_edge=0.7) for k, color in PLA.items()}
    red = K.paint("220 V", "#d9403a")
    zone = CL.mains_area(CL.load(s.layout.replace(" ", "_"), s.key))
    X, Y = s.size[0] - 2 * S.W, s.size[1] - 2 * S.W
    for label, o in bring_in(concept(), folder).items():
        kind = next(k for k, v in S.KIND.items() if label.startswith(v))
        look(o, paints[kind])
        c = middle(o)
        dx, dy, dz = away(s, label, kind, c)
        move(o, dx, dy, dz)
        if kind == "base":                                  # the 220 V area lies on the floor and is cut where the floor is cut
            a = next(q for q in S.spans(s.base_x, s.size[0]) if q[0] < c[0] < q[1])
            b = next(q for q in S.spans(s.base_y, s.size[1]) if q[0] < c[1] < q[1])
            x0, x1, y0, y1 = max(a[0], zone[0]), min(a[1], zone[1]), max(b[0], zone[2]), min(b[1], zone[3])
            if x0 < x1 and y0 < y1:
                top = 0 if s.kind != "frame" else FLOOR + p.CONCEPT.frame_panel
                K.box(x0 + dx, x1 + dx, y0 + dy, y1 + dy, top + dz + 0.1, top + dz + 0.6, red)
    size = (820, 640)
    K.stage((X / 2 - 4, Y / 2 - 20, 84), (395, -1010, 800), 53, FLOOR - (50 if s.kind == "frame" else 2), 0.75, plain=True)
    file = Path(folder) / f"{s.key}.png"
    K.render(file, size, samples)
    return K.on_color(file)


def shell_sheet(samples, only=()):
    numbers = json.loads((OUT / "05_guide/concept_numbers.json").read_text(encoding="utf-8"))
    scores = json.loads((OUT / "05_guide/concept_scores.json").read_text(encoding="utf-8"))["shells"]
    w, h, text = 820, 640, 132
    sheet = Image.new("RGB", (3 * w, 2 * (h + text) + 190), "white")
    draw = ImageDraw.Draw(sheet)
    draw.text((40, 28), "CONCEPT   Six ways to build the shell, pulled apart", font=K.font(46, True), fill=K.INK)
    draw.text((40, 100), "Red: the 220 V area on the floor. It should not be cut by a seam. All concepts have the same wall, floor and lid thickness.",
              font=K.font(27), fill="#59636f")
    with tempfile.TemporaryDirectory() as folder:
        for i, concept in enumerate(S.ALL):
            key = concept.__name__
            n, score = numbers[key], scores["scores"][key]["total"]
            x, y = (i % 3) * w, 160 + (i // 3) * (h + text)
            if not only or key in only:
                sheet.paste(one_shell(concept, folder, samples), (x, y))
            draw.text((x + 40, y + h + 8), f"{i + 1}   {n['title']}", font=K.font(32, True), fill=K.INK)
            seam = n["seams_mains"]
            draw.text((x + 40, y + h + 52), f"{n['prints']} prints,  {n['grams'] / 1000:.2f} kg,  {n['hours']:.0f} h,  {n['screws']} base screws",
                      font=K.font(25), fill=K.INK)
            draw.text((x + 40, y + h + 84), f"{seam} mm of seams in the 220 V area" if seam else "No seam in the 220 V area", font=K.font(25),
                      fill="#c62828" if seam else "#0b6e4f")
            best, out = key == scores["order"][0], key in scores["out"]
            label = f"RECOMMENDED  {score:.0f} %" if best else "OUT" if out else f"{score:.0f} %"
            fill = "#0b6e4f" if best else "#c62828" if out else "white"
            face = K.font(25, True)
            K.tag(draw, x + w - 60 - draw.textlength(label, font=face) / 2, y + h + 28, label, face, fill, "white" if best or out else K.INK,
                  fill if best or out else K.INK)
    return sheet


# ------------------------------------------------------------------ the recommended pair, closed and open
WIRE = {"mains": ("#b3261e", 1.7), "flat": ("#7a5bc0", 0.75), "signal": ("#2d6cc0", 1.1), "5 V": ("#e07b00", 1.3)}
PART = {"left tray": "#d6dade", "right tray": "#d6dade", "aurelia": "#3c8a5a", "detector": "#3c8a5a", "relay": "#2f66b0",
        "arduino": "#1f7f93", "breadboard": "#efeadb", "display": "#2c5f52", "mains cable": "#26292e", "5 V jack": "#3a3f47",
        "USB plug": "#1c1c1c"}


def wires(place):
    """The compared cable routes in 3D: low between the boards, up at both ends."""
    top = L.heights(place)[2]
    high = {"aurelia": top + 14, "detector": top + 8, "relay": top + 9, "arduino": top + 16, "breadboard": 34, "display": 47,
            "gland": p.MAINS.height, "jack": p.JACK.height}
    paints = {k: K.paint(f"{k} wires", c, 0.5) for k, (c, _) in WIRE.items()}
    a = CL.compare()[0]
    for i, (r, c) in enumerate(zip(a.routes, CL.CABLES)):
        z0, z1 = (high[c[k].split(".")[0]] for k in (1, 2))
        low = 21 + 2.4 * (i % 5)
        first, *inner, last = r.points
        points = [(*first, z0), *[(*q, low) for q in inner], (*last, z1)]
        for k in range(8 if r.kind == "flat" else 1):       # a flat cable is a stack of thin wires
            K.cable([(x, y, z + 1.5 * k) for x, y, z in points], WIRE[r.kind][1], paints[r.kind], 6)


def screen():
    """The display card from the front: black frame, blue glass with its text, and the red caps of the buttons."""
    D, place, front = p.DISPLAY, p.PLACE, p.FRONT.stand - p.BOX.wall
    black, glass = K.paint("frame", "#17191d", 0.35), K.paint("glass", "#2148c8", 0.1)
    caps, text = K.paint("caps", "#c62828", 0.35), K.paint("text", "#e8f0ff", 0.4)

    def flat(area, h, material):
        (x0, z1), (x1, z0) = L.on_front(place, area[0], area[2]), L.on_front(place, area[1], area[3])
        K.box(x0, x1, front - h - 0.1, front - h, z0, z1, material)
        return x0, z1
    flat(D.frame, D.heights.frame, black)
    x0, z1 = flat(D.glass, D.heights.frame + 0.1, glass)
    face = bpy.data.fonts.load("C:/Windows/Fonts/consola.ttf")
    for i, line in enumerate((" THURSDAY 07:20 ", " MACHINE  READY ")):
        bpy.ops.object.text_add(location=[v * K.MM for v in (x0 + 1.9, front - D.heights.frame - 0.35, z1 - 6.5 - 7 * i)], rotation=(radians(90), 0, 0))
        o = bpy.context.object
        o.data.body, o.data.font, o.data.size = line, face, 7.2 * K.MM
        o.data.materials.append(text)
    for x, y in D.buttons:
        u, v = L.on_front(place, x, y)
        K.cylinder(u, front - D.heights.buttons + 2, v, D.button_width[1] / 2 + 0.05, 4.2, "y", caps)


def bench(folder, open_box, samples, size):
    place, s = p.PLACE, S.by_key("four_uneven")
    X, Y, Z = L.INSIDE
    K.new_scene()
    paints = {k: K.paint(k, color, 0.5, soft_edge=0.7) for k, color in PLA.items()}
    red, black = K.paint("220 V", "#d9403a"), K.paint("black", "#1b1d20", 0.4)
    for label, o in bring_in(V.recommended(), folder).items():
        kind = next((k for k, v in S.KIND.items() if label.startswith(v)), None)
        look(o, paints[kind] if kind else K.paint(label, PART[label]))
        o.hide_render = open_box and kind == "lid" or open_box and label in ("aurelia", "detector")
    screen()
    face = -p.BOX.wall - p.PLATE.out - p.FRONT.pin[1]                   # the push pins stand out from the front plate
    for x, y in p.DISPLAY.buttons:
        u, v = L.on_front(place, x, y)
        K.cylinder(u, face + 3, v, p.FRONT.pin[0] / 2, 6, "y", paints["plate"])
    for x in (22, 224, 268, X - 22):                                    # two feet under each section
        for y in (22, Y - 22) if x in (224, 268) else (30, Y - 30):
            K.cylinder(x, y, FLOOR - p.BOX.foot / 2, 9, p.BOX.foot, "z", black)
    usb, z = place.arduino[1] + p.USB.centre, L.heights(place)[2] + p.USB.centre_height
    end = place.arduino[0] + p.ARDUINO.size[0] + p.USB.out + p.USB.plug_gap + p.USB.plug_length
    desk = FLOOR - p.BOX.foot
    K.cable([(end - 2, usb, z), (end + 30, usb, z), (end + 60, usb - 20, desk + 3), (end + 75, usb - 150, desk + 3), (end + 190, usb - 420, desk + 3)], 2.3, black, 30)
    jack = place.jack[1] + p.JACK.block[1] / 2
    K.cylinder(X + 14, jack, p.JACK.height, 5, 22, "x", black)
    K.cable([(X + 24, jack, p.JACK.height), (X + 48, jack, p.JACK.height), (X + 62, jack - 12, desk + 2), (X + 72, jack - 120, desk + 2), (X + 150, jack - 400, desk + 2)], 1.6, black, 24)
    K.cylinder(place.gland, Y + 12, p.MAINS.height, 12, 18, "y", black)
    K.cable([(place.gland, Y + 10, p.MAINS.height), (place.gland, Y + 60, p.MAINS.height), (place.gland - 10, Y + 90, desk + 4), (place.gland - 160, Y + 130, desk + 4), (-500, Y + 160, desk + 4)], 3.5, black, 30)
    if open_box:
        green = K.paint("boards", PART["aurelia"])
        for b in L.boards(place):
            if b.part in ("aurelia", "detector") and b.kind in ("board", "live", "low") and b.name != "solder points":
                if b.name.startswith("live area"):
                    K.box(b.x0, b.x1, b.y0, b.y1, b.z1, b.z1 + 0.4, red)
                else:
                    K.box(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1, red if b.kind == "live" else green)
        cover = load_one(V.mains_cover(), folder)
        look(cover, K.paint("cover", "#e8574f", 0.25, alpha=0.27))
        wires(place)
    aim, away, lens = ((252, 144, 30), (235, -670, 1040), 67) if open_box else ((262, 120, 26), (560, -960, 560), 66)
    camera = K.stage(aim, away, lens, desk, 0.75, plain=True)
    file = Path(folder) / f"bench_{open_box}.png"
    K.render(file, size, samples)
    picture = K.on_color(file)
    draw = ImageDraw.Draw(picture)
    top = L.heights(place)[2]
    spots = {"1": (place.aurelia[0] + 98, place.aurelia[1] + 55, top + 28), "2": (place.detector[0] + 22, place.detector[1] + 74, top + 14),
             "3": (place.relay[0] + 74, place.relay[1] + 45, top + 19), "4": (place.arduino[0] + 45, place.arduino[1] + 27, top + 33),
             "5": (place.breadboard[0] + 85, place.breadboard[1] + 28, 28), "8": (place.jack[0] + 14, jack, 52), "9": (end + 6, usb, z + 16)} if open_box else \
        {"8": (X + 30, jack - 2, p.JACK.height + 16), "9": (end - 8, usb + 4, z + 20)}
    six = L.on_front(place, 4, 18)                                       # beside the window
    spots |= {"6": (six[0], face, six[1]), "7": (-10, Y + 104, desk + 4) if open_box else (-330, Y + 147, desk + 4)}
    face = K.font(24, True)
    for text, point in spots.items():
        x, y = K.on_picture(camera, point, size)
        draw.ellipse((x - 19, y - 19, x + 19, y + 19), fill="white", outline=K.INK, width=2)
        draw.text((x, y), text, font=face, anchor="mm", fill=K.INK)
    return picture


def load_one(handle, folder):
    glb = Path(folder) / f"{handle.name}.glb"
    handle.export(str(glb))
    return load(glb).root


def recommended_sheet(samples):
    w1, w2, h, top, low = 960, 1180, 860, 150, 190
    sheet = Image.new("RGB", (w1 + w2, h + top + low), "white")
    draw = ImageDraw.Draw(sheet)
    draw.text((40, 26), "CONCEPT   Four uneven sections, boards side by side", font=K.font(42, True), fill=K.INK)
    draw.text((40, 92), "With the sizes from your photos. Boards are simple blocks and the cable routes are a first idea. A render doesn't prove that parts fit.",
              font=K.font(25), fill="#59636f")
    with tempfile.TemporaryDirectory() as folder:
        sheet.paste(bench(folder, False, samples, (w1, h)), (0, top))
        sheet.paste(bench(folder, True, samples, (w2, h)), (w1, top))
    bold, plain = K.font(28, True), K.font(24)
    draw.text((40, top + h - 54), "Closed", font=bold, fill=K.INK)
    draw.text((w1 + 40, top + h - 54), "Lid left out", font=bold, fill=K.INK)
    lines = ["1  Aurelia board     2  AC detector     3  Relay board     4  Arduino     5  Breadboard     6  Display     7  Mains cable     "
             "8  5 V     9  USB to the laptop",
             "Red parts: 220 V. They stay under their own cover (clear red here), which needs a tool to remove. Dark bar: the beam that carries the lid.",
             "Wires: blue for signals, orange for 5 V, purple for the two flat cables to the display. The display front shows window A; the choice is yours."]
    for i, line in enumerate(lines):
        draw.text((40, top + h + 24 + 46 * i), line, font=K.font(25, True) if i == 0 else plain, fill=K.INK)
    return sheet


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "shells"
    samples = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    picture = {"shells": shell_sheet, "recommended": recommended_sheet}[what](samples, *sys.argv[4:] and [sys.argv[4:]])
    file = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT / f"04_visuals/concept_{what}.png"
    picture.save(file)
    print("wrote", file)
