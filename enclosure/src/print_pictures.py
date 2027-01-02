# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Three pictures for the print plan.

cad run enclosure/src/print_pictures.py parts       writes out/04_visuals/which_print.png: the box pulled apart, with the print of every part
cad run enclosure/src/print_pictures.py plates      writes out/04_visuals/print_plates.png: the ten printer plates with their names
cad run enclosure/src/print_pictures.py lid         writes out/04_visuals/lid_logo_names.png: the closed box with the names and the logo on its lid

All need a running CAD server, and the STL files that box_files.py writes. For a quick look, add the number of samples and a file name.
"""
import json
import sys
import tempfile
from pathlib import Path

import build123d as bd
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_kit as K
import box_together as T
import test_pictures as P1
from concept_pictures import bring_in, look, middle, move

p = T.p
OUT = Path(__file__).resolve().parents[1] / "out"
SEEN, NUMBERS = OUT / "04_visuals", OUT / "05_guide/print_numbers.json"
FOLDERS = (OUT / "01_version1_empty/parts", OUT / "02_version2_fitted/parts")
COLOR = {"3": "#5f86b3", "4": "#5a9a78", "5": "#d08a3c", "6": "#8d79b8", "7": "#c8b14e", "8": "#c56b6b", "9": "#5f86b3", "10": "#d08a3c", "11a": "#c53a33",
         "11b": "#c53a33", "first": "#7d868f", "second": "#eceef1", "shell": "#c3cad2", "green": "#2e7d4f", "blue": "#2b5fa8", "black": "#26292e", "white": "#e9e6da"}
SX, SY = T.SX, T.SY


def paints():
    return {k: K.paint(f"print {k}", c, 0.5, soft_edge=0.5) for k, c in COLOR.items()}


def shot(folder, name, aim, away, lens, floor, size, samples, tags):
    """Render the scene. A tag is (number or '', text, point in mm, shift in pixels)."""
    camera = K.stage(aim, away, lens, floor, 0.75, plain=True)
    file = Path(folder) / f"{name}.png"
    K.render(file, size, samples)
    picture = K.on_color(file)
    draw, bold = ImageDraw.Draw(picture), K.font(26, True)
    for number, text, point, (dx, dy) in tags:
        x, y = K.on_picture(camera, point, size)
        if dx or dy:
            draw.line((x, y, x + dx, y + dy), fill=K.INK, width=3)
            draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=K.INK)
        x, y = x + dx, y + dy
        wide = draw.textlength(text, font=bold)
        left = x - (wide + (54 if number else 0)) / 2
        draw.rounded_rectangle((left - 16, y - 27, left + wide + (54 if number else 0) + 16, y + 27), 26, fill="white", outline=K.INK, width=2)
        if number:
            big = 46 if len(number) < 3 else 60
            draw.rounded_rectangle((left - 9, y - 21, left - 9 + big, y + 21), 21, fill=COLOR[number], outline=K.INK, width=2)
            draw.text((left - 9 + big / 2, y), number, font=K.font(25, True), anchor="mm", fill="white")
            left += big
        draw.text((left, y), text, font=bold, anchor="lm", fill=K.INK)
    return picture


def sides(name):
    """-1 or 1 for left or right, and for front or rear."""
    return (-1 if "left" in name else 1), (-1 if "front" in name else 1)


def version_1(folder, size, samples):
    """The empty box, pulled apart."""
    K.new_scene()
    ink, apart, spot = paints(), 32, {}
    for name, o in bring_in(T.empty_box(), folder).items():
        sx, sy = sides(name)
        if "screw" in name or "nut" in name or name.startswith("pin"):
            o.hide_render = True
            for c in o.children_recursive:
                c.hide_render = True
            continue
        if name.startswith("box"):
            look(o, ink["3" if sy < 0 else "4" if sx < 0 else "5"]); move(o, sx * apart, sy * apart, 0)
        elif name.startswith("lid"):
            look(o, ink["6" if sy < 0 else "7" if sx < 0 else "8"]); move(o, sx * apart, sy * apart, 190)
        elif name == "beam":
            look(o, ink["second"]); move(o, 0, 0, 95)
        elif "foot" in name or "strap" in name:
            look(o, ink["3"]); move(o, *((sx * apart, sy * apart) if "corner" in name else (0, 0)), -62)
        elif name == "display front":
            look(o, ink["second"]); move(o, -apart, -95, 0)
        elif "right" in name:
            look(o, ink["6"]); move(o, 95, apart, 0)
        else:
            look(o, ink["second"]); move(o, -165, 115, 20)
        spot[name] = middle(o)
    at = lambda name, dx=0, dy=0, dz=0: tuple(v + d for v, d in zip(spot[name], (dx, dy, dz)))
    tags = [("7", "Lid, rear left", at("lid rear left", 20, 20, 3), (0, 0)), ("8", "Lid, rear right", at("lid rear right", 20, 10, 3), (0, 0)),
            ("6", "Lid, front left", at("lid front left", -30, -12, 3), (-80, 46)), ("6", "Lid, front right", at("lid front right", 70, 0, 3), (70, 40)),
            ("4", "Rear left", at("box rear left", -118, -40, 30), (-130, 10)), ("5", "Rear right", at("box rear right", 124, 60, 40), (150, -70)),
            ("3", "Front left", at("box front left", -100, -40, -20), (-90, 70)), ("3", "Front right", at("box front right", 60, -42, -22), (90, 76)),
            ("3", "Feet, and straps below the floor seams", at("corner foot front right", 0, 0, -4), (-330, 10)),
            ("", "Second print: beam", at("beam", 0, -135, 0), (-10, 96)), ("", "Second print: display front", at("display front", 0, 0, -10), (-20, 118)),
            ("", "Second print: blank plate", at("blank plate, rear", -20, 0, 0), (-250, -40)), ("6", "Blank plate", at("blank plate, right", 0, 0, 20), (-20, 130))]
    return shot(folder, "version_1", (252, 128, 76), (600, -1180, 960), 63, -70 - p.BOX.foot, size, samples, tags)


def version_2(folder, size, samples):
    """The same box with its trays, boards and cover above it."""
    K.new_scene()
    ink, spot = paints(), {}
    glass = K.paint("cover", COLOR["11a"], 0.3, alpha=0.45)
    for name, o in bring_in(T.open_box(), folder).items():
        left = name.startswith("left") or name in (p.AURELIA.name, p.DETECTOR.name)
        right = name.startswith("right") and "plate" not in name or name.startswith("clamp") or name in (p.RELAY.name, "Arduino Mega", "Breadboard")
        if "screw" in name or "nut" in name or name.startswith("pin"):
            for c in (o, *o.children_recursive):
                c.hide_render = True
            continue
        if "cover" in name:
            look(o, glass); move(o, -60, 0, 285)
        elif left:
            look(o, ink["10" if "tray" in name else "6" if "leg" in name else "green"]); move(o, -60, 0, 150)
        elif right:
            look(o, ink["9" if "tray" in name else "6" if "leg" in name or "clamp" in name else "white" if name == "Breadboard" else "blue"]); move(o, 60, 0, 150)
        elif name == "gland plate":
            look(o, ink["11b"]); move(o, -215, 60, 50)
        elif "gland" in name:
            look(o, ink["black"]); move(o, -215, 100 if "nut" not in name else 20, 50)
        elif name in ("USB plate", "5 V jack"):
            look(o, ink["second" if "plate" in name else "black"]); move(o, 70, 0, 0)
        elif name == "USB plug":
            look(o, ink["black"]); move(o, 130, 0, 0)
        elif name == "display front" or "card" in name or "push" in name:
            look(o, ink["second" if name == "display front" else "first" if "push" in name else "blue"]); move(o, 0, -70, 0)
        else:
            look(o, ink["shell"])
        spot[name] = middle(o)
    at = lambda name, dx=0, dy=0, dz=0: tuple(v + d for v, d in zip(spot[name], (dx, dy, dz)))
    tags = [("11a", "Mains cover", at("mains cover", 0, 0, 30), (0, 0)), ("10", "Left tray", at("left tray", -112, -60, 0), (-100, 90)),
            ("9", "Right tray", at("right tray", -60, 112, 2), (-10, -96)), ("11b", "Plate for the cable gland", at("gland plate", -20, 0, 20), (-130, 60)),
            ("6", "Clamps", at("clamp 2"), (150, -130)), ("6", "Legs", at("right leg 1"), (70, 90)),
            ("", "Second print: USB plate", at("USB plate", 0, 0, 20), (50, 120)), ("", "Version 1: nothing changes here", at("box front left", 30, -40, -20), (-60, 120))]
    return shot(folder, "version_2", (236, 130, 128), (560, -1180, 980), 63, -p.BOX.floor - p.BOX.foot, size, samples, tags)


def parts_sheet(samples):
    size, top, gap = (1600, 1180), 130, 78
    out = Image.new("RGB", (size[0], top + 2 * (size[1] + gap)), "white")
    draw = ImageDraw.Draw(out)
    draw.text((40, 24), "WHICH PRINT MAKES WHICH PART?", font=K.font(44, True), fill=K.INK)
    draw.text((40, 84), "Computer pictures, not photos. The colours only show the print: nearly all parts are grey PLA. Screws, nuts and pins are not shown.", font=K.font(25), fill="#59636f")
    with tempfile.TemporaryDirectory() as folder:
        for i, (title, panel) in enumerate((("Version 1, the empty box: prints 3 to 8", version_1), ("Version 2, what you add: prints 9 to 11", version_2))):
            y = top + i * (size[1] + gap)
            draw.text((40, y + 16), title, font=K.font(34, True), fill=K.INK)
            out.paste(panel(folder, size, samples), (0, y + gap))
    return out


# ------------------------------------------------------------------ the ten plates
NAMES = {"box_front_left": "Front left section", "box_front_right": "Front right section", "box_rear_left": "Rear left section", "box_rear_right": "Rear right section",
         "lid_front_left": "Lid, front left", "lid_front_right": "Lid, front right", "lid_rear_left": "Lid, rear left", "lid_rear_right": "Lid, rear right",
         "blank_right": "Blank plate", "tray_right": "Right tray", "tray_left": "Left tray", "mains_cover": "Mains cover, on its top", "gland_plate": "Plate for the cable gland"}
GROUPS = {"3": [("Straps", (95, 24, 8), (0, 0)), ("Feet", (212, 30, 8), (0, 0)), ("18 pins", (150, 60, 4), (0, 0))],
          "6": [("12 legs", (57, 42, 12), (0, 0)), ("4 clamps", (114, 62, 4), (0, 0))]}


def plate(number):
    def draw_it(folder, samples):
        K.new_scene()
        places, ink = getattr(p.PRINTS, f"print_{number}"), paints()
        for folder_ in FOLDERS:
            P1.on_bed(folder_, {k: v for k, v in places.items() if (folder_ / f"{k}.stl").is_file()}, lambda name: ink[number])
        K.box(0, 256, 0, 256, -2, -0.02, K.paint("bed", "#3b4048", 0.8))
        labels = []
        tall = number in "345"                                                       # the sections are 97 high
        for name, corners in places.items():
            if name in NAMES:
                box = bd.import_stl(str(next(f / f"{name}.stl" for f in FOLDERS if (f / f"{name}.stl").is_file()))).bounding_box().size
                labels.append((NAMES[name], (corners[0][0] + box.X / 2, corners[0][1] + box.Y / 2, 20), (0, -110) if name == "gland_plate" else (0, 0)))
        aim, lens = ((128, 148, 34), 54) if tall else ((128, 122, 12), 62)
        return P1.shot(folder, f"plate_{number}", aim, (0, -330, 560), lens, -2, samples, labels + GROUPS.get(number, []))
    return draw_it


def plates_sheet(samples):
    data = json.loads(NUMBERS.read_text(encoding="utf-8"))
    panels = [(f"{k}   {d['material']}, {int(d['grams'] + 0.5)} g, {int(d['hours'] * 10 + 0.5) / 10} h" + (f", {d['pieces']} pieces" if d["pieces"] > 1 else ""), plate(k)) for k, d in data.items()]
    return P1.sheet("THE TEN PRINTS OF THE BOX   One file for each plate",
                    "Computer pictures, not photos. Prints 3 to 8 make the empty box. Prints 9 to 11b turn it into version 2.", panels, samples)


# ------------------------------------------------------------------ the lid with the names and the logo
def lid_sheet(samples):
    """The closed box from the front, and its lid from above. Low light from the left, so the engraving throws a shadow."""
    sizes, top, gap = ((1600, 960), (1600, 1010)), 130, 24
    out = Image.new("RGB", (1600, top + sum(h for _, h in sizes) + gap), "white")
    draw = ImageDraw.Draw(out)
    draw.text((40, 24), "THE LID WITH YOUR NAMES AND THE LOGO", font=K.font(44, True), fill=K.INK)
    draw.text((40, 84), f"Computer picture, not a photo. Engraved {p.LID.art_depth:g} mm deep in the same grey PLA.", font=K.font(25), fill="#59636f")
    with tempfile.TemporaryDirectory() as folder:
        box, y = T.empty_box(), top
        for i, size in enumerate(sizes):
            K.new_scene()
            grey, steel = K.paint("PLA", "#868d94", 0.6), K.paint("screw", "#2a2d32", 0.35)
            for name, o in bring_in(box, folder).items():
                look(o, steel if "screw" in name else grey)
            aim, away, lens = ((246, 128, 62), (-170, -820, 1010), 72) if i == 0 else ((246, 146, 100), (0, -1, 1400), 88)
            K.stage(aim, away, lens, -p.BOX.floor - p.BOX.foot, 0.28, plain=True)
            for lamp in K.bpy.data.lights:
                lamp.energy *= 0.6
            K.light((-1.1, 0.75, 0.8), 0.3, 62, [v * K.MM for v in aim])
            file = Path(folder) / f"lid_{i}.png"
            K.render(file, size, samples)
            out.paste(K.on_color(file), (0, y))
            y += size[1] + gap
    return out


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what not in ("parts", "plates", "lid"):
        sys.exit(__doc__)
    samples = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    file = Path(sys.argv[3]) if len(sys.argv) > 3 else SEEN / {"parts": "which_print.png", "plates": "print_plates.png", "lid": "lid_logo_names.png"}[what]
    {"parts": parts_sheet, "plates": plates_sheet, "lid": lid_sheet}[what](samples).save(file)
    print("wrote", file)
