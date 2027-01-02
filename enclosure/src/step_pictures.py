# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Step pictures for the tests: the team's own photo shows which piece, grey computer pictures show what to do.

cad run enclosure/src/step_pictures.py        writes step_1_screws.png, step_2_joint.png, step_3_clips.png, step_4_usb_plate.png and
                                              usb_wall_explained.png into out/04_visuals

It needs a running CAD server and takes about a minute. For a quick look, add the number of samples, a folder, and the pictures you
want (screws, joint, clips, plate, wall).
"""
import sys
import tempfile
from math import cos, radians, sin
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_kit as K
import build123d as bd
import joints as J
import second_print as S
import test_pieces as T
import wall_plates as W2
from cad import model
from concept_pictures import bring_in, look, move
from second_print_picture import one_screw, real_screw

p = T.p
OUT = Path(__file__).resolve().parents[1] / "out"
PHOTO = OUT / "03_test_pieces/photo_first_print.png"
FOUR_HOLES = OUT / "03_test_pieces/photos/test_4_four_holes.png"      # the team drew the blue circles on it
SCREEN = OUT / "03_test_pieces/photos/second_print_usb_wall_screenshot.png"       # the new piece of wall on the team's screen
THREADS = OUT / "03_test_pieces/photos/test_4_opening.png"            # the first print with its loose threads
W, H = 960, 640                                          # one panel
GREEN, RED, BLUE, SOFT = "#12a150", "#d3302f", "#1f6fd0", "#59636f"
PLA, STEEL, WOOD = "#77777c", "#9aa0a8", "#dcb98a"

# Outlines of the pieces in the photo, in its pixels
TRAY = ((57, 133), (108, 155), (71, 227), (17, 206))
INSERT_BLOCK = ((303, 74), (379, 102), (366, 136), (292, 107))
HALF_B = ((-4, 256), (5, 247), (39, 242), (79, 265), (51, 305), (18, 283))
HALF_A = ((318, 205), (354, 229), (340, 254), (314, 286), (277, 266), (297, 240), (305, 222))
PINS = ((312, 350), (330, 352), (364, 384), (366, 414), (330, 430), (298, 408), (296, 372))
RING_CLIP = ((197, 237), (213, 226), (233, 223), (238, 244), (202, 254))
FLAT_CLIP = ((137, 155), (152, 159), (136, 214), (119, 208))


# ------------------------------------------------------------------ drawing on a picture
def words(draw, x, y, text, size=30, color=K.INK, anchor="mm", bold=True):
    draw.multiline_text((x, y), text, font=K.font(size, bold), fill=color, anchor=anchor, align="center" if anchor[0] == "m" else "left", spacing=6)


def label(draw, x, y, text, color=K.INK, size=30):
    """White text in a coloured box, big enough to read on a phone."""
    face = K.font(size, True)
    a, _, c, _ = draw.multiline_textbbox((0, 0), text, font=face, anchor="mm", align="center", spacing=6)
    w, h = draw.im.size
    x = min(max(x, 24 - a), w - 24 - c)                        # the box never leaves the picture
    a, b, c, d = draw.multiline_textbbox((x, y), text, font=face, anchor="mm", align="center", spacing=6)
    draw.rounded_rectangle((a - 16, b - 11, c + 16, d + 13), 14, fill=color, outline="white", width=3)
    draw.multiline_text((x, y), text, font=face, anchor="mm", fill="white", align="center", spacing=6)


def arrow(draw, a, b, color=GREEN, width=9):
    """An arrow with a white border, from a to b."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    side = Vector((-way.y, way.x))
    for c, more in (("white", 4), (color, 0)):
        head = 3 * width + more
        neck = b - way * head
        draw.line((*a, *neck), fill=c, width=width + 2 * more)
        draw.polygon([tuple(v) for v in (b + way * 1.6 * more, neck - way * more + side * (head * 0.62 + more), neck - way * more - side * (head * 0.62 + more))], fill=c)


def tick(draw, x, y, r=34):
    draw.ellipse((x - r, y - r, x + r, y + r), fill=GREEN, outline="white", width=4)
    draw.line([(x - 0.46 * r, y + 0.04 * r), (x - 0.12 * r, y + 0.4 * r), (x + 0.48 * r, y - 0.36 * r)], fill="white", width=9, joint="curve")


def cross(draw, x, y, r=34):
    draw.ellipse((x - r, y - r, x + r, y + r), fill=RED, outline="white", width=4)
    for s in (-1, 1):
        draw.line((x - 0.38 * r, y - 0.38 * r * s, x + 0.38 * r, y + 0.38 * r * s), fill="white", width=9)


def photo(corner, scale, size, bright=(), lines=GREEN):
    """Part of the team's photo, enlarged. Only the outlined pieces keep their colour. Returns the picture and where a photo pixel lands on it."""
    def at(x, y):
        return (x - corner[0]) * scale, (y - corner[1]) * scale
    whole = Image.open(PHOTO).convert("RGB")
    w, h = size
    out = whole.resize(size, Image.Resampling.LANCZOS, box=(corner[0], corner[1], corner[0] + w / scale, corner[1] + h / scale))
    if bright:
        mask = Image.new("L", size, 0)
        for shape in bright:
            ImageDraw.Draw(mask).polygon([at(*v) for v in shape], fill=255)
        pale = Image.blend(out.convert("L").convert("RGB"), Image.new("RGB", size, "white"), 0.55)
        out = Image.composite(out, pale, mask.filter(ImageFilter.GaussianBlur(3)))
        draw = ImageDraw.Draw(out)
        for shape in bright:
            ring = [at(*v) for v in shape]
            draw.line([*ring, *ring[:2]], fill=lines, width=8, joint="curve")
    return out, at


# ------------------------------------------------------------------ computer pictures
def scene():
    K.new_scene()
    return K.paint("PLA", PLA, 0.5, soft_edge=0.25), K.paint("steel", STEEL, 0.3)


def shot(folder, name, size, aim, away, lens, floor, samples):
    """Render the scene. floor: its height, None for no floor. Returns the picture and where a point in mm lands on it."""
    camera = K.stage(aim, away, lens, floor or 0, 0.7, plain=True)
    bpy.context.object.hide_render = floor is None                  # the floor is the last thing that stage() adds
    file = Path(folder) / f"{name}.png"
    K.render(file, size, samples)
    return K.on_color(file, "#ffffff"), lambda *point: K.on_picture(camera, point, size)


def turned(shape, degrees, middle):
    """Turn a part around an upright line through this point."""
    bpy.context.view_layer.update()
    there = Matrix.Translation(Vector(middle) * K.MM)
    shape.matrix_world = there @ Matrix.Rotation(radians(degrees), 4, "Z") @ there.inverted() @ shape.matrix_world


def block_x(i):
    return T.STEP * (i + 0.5)


NAMES = [f"{width * 10:.0f}" for width in p.TEST.clip_holes]         # 25, 27, 29
BEST = p.TEST.clip_holes.index(p.JOINT.thread_hole)                 # the one the team chose
TOP = p.TRAY.thick + p.CLIP.boss                                    # top of the three blocks
LIES = 62 + 29                                                      # the tray piece in the photo, plus the turn of the camera in same_view


def same_view(folder, samples, size):
    """The tray piece turned the way it lies in the photo."""
    grey, _ = scene()
    for o in bring_in(T.tray_piece(), folder).values():
        look(o, grey)
        turned(o, LIES, (33, 22, 0))
    picture, at = shot(folder, "same_view", size, (33, 22, 4), (60, -110, 340), 140, 0, samples)
    turn = Matrix.Rotation(radians(LIES), 4, "Z")

    def on_piece(x, y, z):
        v = turn @ Vector((x - 33, y - 22, z))
        return at(v.x + 33, v.y + 22, z)
    return picture, on_piece


def on_the_table(folder, samples):
    """The blocks stand over the edge of a table, and a screwdriver turns a screw into the best one."""
    grey, steel = scene()
    wood, blue = K.paint("wood", WOOD, 0.7), K.paint("handle", "#2b6cb8", 0.45)
    for o in bring_in(T.tray_piece(), folder).values():
        look(o, grey)
    edge = 17
    K.box(-400, 460, -700, edge, -24, -0.02, wood)
    x, up = block_x(BEST), 4.5                                         # the screw is half in
    for o in bring_in(one_screw(), folder).values():
        look(o, steel)
        move(o, x, T.CLIP_Y, TOP + up)
    z = TOP + up + 1.4
    K.cylinder(x, T.CLIP_Y, z + 21, 2.2, 42, "z", steel)
    K.cylinder(x, T.CLIP_Y, z + 42 + 24, 7.5, 48, "z", blue)
    K.light((-0.15, 0.9, 0.12), 0.6, 9, (0.03, 0.02, 0))
    picture, at = shot(folder, "on_the_table", (W, H), (30, 27, 14), (-62, 300, 172), 92, None, samples)
    draw = ImageDraw.Draw(picture)
    for i, name in enumerate(NAMES):
        label(draw, *at(block_x(i), T.CLIP_Y + 19, 0), name, GREEN if i == BEST else SOFT, 40 if i == BEST else 28)
    ring = [at(x + 8 * cos(radians(a)), T.CLIP_Y + 8 * sin(radians(a)), z + 20) for a in range(205, -14, -6)]   # clockwise, seen from above
    draw.line(ring, fill="white", width=15, joint="curve")
    draw.line(ring[:-2], fill=GREEN, width=8, joint="curve")
    arrow(draw, ring[-4], ring[-1], GREEN, 8)
    return picture, at


def one_outcome(x, hole, crack):
    """A block on a piece of its plate. A crack runs from the hole to the front and to the side."""
    out = bd.Pos(x, 0, 2) * bd.Box(25, 20, 4) + bd.Pos(x, 0, 6) * bd.Box(p.CLIP.width, p.CLIP.foot[0], 4) - bd.Pos(x, 0, 4) * bd.Cylinder(hole / 2, 20)
    for way in (((0, 0), (0.5, -2.2), (-0.7, -3.6), (0.4, -4.9), (-0.3, -7)), ((0, 0), (2.6, 1.0), (3.6, 0.2), (4.4, 1.3), (6, 0.8))) if crack else ():
        line = bd.Polyline(*[(x + a, b) for a, b in way])
        out -= bd.Pos(0, 0, 4.4) * bd.extrude(bd.trace(line, 0.55), 6)
    return out


@model
def outcomes():
    """What can happen: the screw holds, the block cracks, the screw stays loose."""
    plates = [T.named(one_outcome(x, hole, crack), name, T.GREY) for x, hole, crack, name in
              ((0, 2.8, False, "good plate"), (34, 2.8, True, "cracked plate"), (68, 4.4, False, "loose plate"))]
    screws = [T.named(bd.Pos(x, 0, TOP + up) * bd.Rot(0, lean, 0) * real_screw(10), name, T.STEEL) for x, up, lean, name in
              ((0, 0, 0, "good screw"), (34, 0, 0, "second screw"), (69, 3.2, 13, "loose screw"))]
    return bd.Compound(label="outcomes", children=plates + screws)


def good_or_bad(folder, samples):
    grey, steel = scene()
    for name, o in bring_in(outcomes(), folder).items():
        look(o, steel if name.endswith("screw") else grey)
    picture, at = shot(folder, "outcomes", (W, 330), (34, 0, 7), (-20, -300, 215), 113, 0, samples)
    out = Image.new("RGB", (W, H), "white")
    out.paste(picture, (0, 100))
    draw = ImageDraw.Draw(out)
    for x, mark, head, text, color in ((0, tick, "GOOD", "The head touches.\nIt is tight, also\nthe third time.", GREEN), (34, cross, "NOT GOOD", "The block cracks,\nor you can't turn\nthe screw by hand.", RED),
                                       (68, cross, "NOT GOOD", "The screw is loose.\nIt turns and turns\nand never gets tight.", RED)):
        px = at(x, 0, 0)[0]
        mark(draw, px, 52)
        words(draw, px, 112, head, 30, color)
        words(draw, px, 500, text, 28, K.INK, bold=False)
    return out


def screws(folder, samples):
    first, at = photo((0, 18), W / 398, (W, H), (TRAY,))
    draw = ImageDraw.Draw(first)
    x, y = at(112, 190)
    arrow(draw, (x + 170, y + 70), (x - 8, y), GREEN, 13)
    label(draw, x + 250, y + 104, "THIS PIECE", GREEN, 40)
    x, y = at(336, 105)
    cross(draw, x, y, 46)
    label(draw, x, y - 84, "Not this one", RED, 28)

    second = Image.new("RGB", (W, H), "white")
    close, at = photo((8, 124), 470 / 104, (470, H - 60))
    second.paste(close, (0, 60))
    draw = ImageDraw.Draw(second)
    words(draw, 235, 28, "Your photo, closer", 28, SOFT)
    words(draw, 725, 28, "The same piece, drawn", 28, SOFT)
    for name, (x, y) in zip(NAMES, ((44.0, 197.8), (55.9, 175.5), (67.5, 153.3))):
        u, v = at(x, y)
        label(draw, u - 96, v + 60 - 9, name, GREEN, 32)
        arrow(draw, (u - 64, v + 60 - 6), (u - 24, v + 60 - 2), GREEN, 7)
    drawn, on_piece = same_view(folder, samples, (470, H - 60))
    second.paste(drawn, (490, 60))
    draw = ImageDraw.Draw(second)
    for i, name in enumerate(NAMES):
        u, v = on_piece(block_x(i), T.CLIP_Y, TOP)
        label(draw, 490 + u - 110, v + 60 - 9, name, GREEN, 32)
        arrow(draw, (490 + u - 78, v + 60 - 6), (490 + u - 32, v + 60 - 2), GREEN, 7)

    third, at = on_the_table(folder, samples)
    draw = ImageDraw.Draw(third)
    label(draw, *at(108, -6, 0), "Table", "#8a6a3c", 28)
    label(draw, 512, 166, "Turn until the head\ntouches the block", GREEN, 28)
    label(draw, 790, 74, "Hold the thick bar\ndown with your hand", K.INK, 28)
    arrow(draw, (770, 126), at(3.5, 6, 14), K.INK, 8)
    label(draw, 640, 590, "The blocks stick out over the edge of the table", K.INK, 28)
    return sheet(f"FIRST: SCREW TEST (done)   Hole {NAMES[BEST]} is best for your M3 × 10 screws", f"Always the same screw: yours. Only the holes are different: 25 = 2.5 mm, 27 = 2.7 mm, 29 = 2.9 mm. The new print has {p.JOINT.thread_hole}.",
                 (("1", "Take this piece", first), ("2", "It has three small blocks: 25, 27 and 29", second),
                  ("3", "Turn your screw into each block", third), ("4", "Take it out and in again, 3 times. Then look:", good_or_bad(folder, samples))),
                 f"Your result on 2 January 2027:  {NAMES[BEST]} is the best.")


# ------------------------------------------------------------------ the joint
def pins_row(folder, samples, size):
    """The four kinds of flat pins, dots up."""
    grey, _ = scene()
    for i, pin in enumerate((T.pin_4_dots, T.pin_3_dots, T.pin_2_dots, T.pin_1_dot)):
        for o in bring_in(pin(), folder).values():
            look(o, grey)
            move(o, 0, -14 * i, 0)
    return shot(folder, "pins", size, (11, -21, 1), (0, -190, 270), 172, 0, samples)


def two_halves(folder, samples, name, size, apart, aim, away, lens, pins=True):
    """Both halves of the first print, seen from inside the box, pulled apart by this much on each side."""
    grey, _ = scene()
    for label_, o in bring_in(T.joint_together(), folder).items():
        look(o, grey)
        if label_.startswith(("insert", "screw", "pin")):
            for part in (o, *o.children_recursive):
                part.hide_render = True
        else:
            move(o, apart * (-1 if label_.endswith("A") else 1), 0, 0)
    for z in p.TEST.joint_pins if pins else ():
        for o in bring_in(T.pin_4_dots(), folder).values():
            look(o, grey)
            move(o, 0, p.JOINT.socket[0] / 2, z - p.JOINT.pin[0] / 2)
    return shot(folder, name, size, aim, away, lens, -3, samples)


def joint(folder, samples):
    first, at = photo((0, 185), W / 398, (W, H), (HALF_A, HALF_B, PINS))
    draw = ImageDraw.Draw(first)
    for text, where, start, end in (("Half B", (52, 334), (48, 322), (42, 306)), ("Half A", (255, 214), (276, 224), (293, 236)),
                                    ("Flat pins, not the round ones", (196, 338), (274, 350), (297, 366))):
        arrow(draw, at(*start), at(*end), GREEN, 9)
        label(draw, *at(*where), text, GREEN, 32)

    second = Image.new("RGB", (W, H), "white")
    close, at = photo((274, 200), 470 / 84, (470, H - 60))
    second.paste(close, (0, 60))
    draw = ImageDraw.Draw(second)
    words(draw, 235, 28, "Break the thin border off A and B", 26, SOFT)
    for a, b in (((288, 292), (293, 277)), ((345, 275), (333, 261))):
        arrow(draw, (at(*a)[0], at(*a)[1] + 60), (at(*b)[0], at(*b)[1] + 60), RED, 9)
    label(draw, 130, 606, "Border", RED, 30)
    words(draw, 725, 28, "Look at the dots on the flat pins", 26, SOFT)
    row, at = pins_row(folder, samples, (470, H - 60))
    second.paste(row, (490, 60))
    draw = ImageDraw.Draw(second)
    for i, text in enumerate(("4 dots: start here", "3 dots", "2 dots", "1 dot")):
        x, y = at(9.5, -14 * i, 2)
        words(draw, 490 + x, 60 + y, text, 27, GREEN if i == 0 else K.INK, "lm")

    third, at = two_halves(folder, samples, "apart", (W, H), 24, (0, 10, 21), (60, 300, 235), 84)
    draw = ImageDraw.Draw(third)
    for z in p.TEST.joint_pins:
        arrow(draw, at(-8.5, 2.5, z), at(-22, 2.5, z), GREEN, 8)
    label(draw, *at(-56, -2, 56), "Half A", K.INK, 30)
    label(draw, *at(54, -2, 56), "Half B", K.INK, 30)
    label(draw, W / 2, 46, "First: 2 pins into half A, dots up", GREEN, 30)
    arrow(draw, (150, H - 62), (400, H - 62), BLUE, 12)
    label(draw, W / 2 + 150, H - 62, "Then: push half B on", BLUE, 30)

    fourth = Image.new("RGB", (W, H), "white")
    size = (W // 2, 400)
    for i, (gap, mark, head, text, color) in enumerate(((0.02, tick, "GOOD", "The halves touch, no gap.\nNow try pins with fewer dots.", GREEN),
                                                        (1.3, cross, "NOT GOOD", "You see a gap, or the pins\ndon't go in by hand. Stop.", RED))):
        picture, at = two_halves(folder, samples, f"gap {i}", size, gap, (0, 8, 24), (40, 300, 235), 128, pins=False)
        fourth.paste(picture, (i * W // 2, 120))
        draw = ImageDraw.Draw(fourth)
        mark(draw, (i + 0.5) * W / 2, 42)
        words(draw, (i + 0.5) * W / 2, 102, head, 30, color)
        words(draw, (i + 0.5) * W / 2, 572, text, 28, K.INK, bold=False)
        if i:
            x, y = at(0, 9, 50)
            arrow(draw, (W / 2 + x + 96, 120 + y - 34), (W / 2 + x + 12, 120 + y + 4), RED, 8)
    return sheet("SECOND: JOINT TEST   Which flat pins are best?", "No screws and no tools. It shows how the parts of the big box will fit together.",
                 (("1", "Take these pieces", first), ("2", "Get them ready", second), ("3", "Push them together by hand", third),
                  ("4", "Look at the seam. Then try 3, 2 and 1 dots", fourth)),
                 "Your answer:  the last pins that were GOOD. Did they have 4, 3, 2 or 1 dots?")


# ------------------------------------------------------------------ the clips
def clips_with_cables(folder, samples):
    grey, _ = scene()
    at_x = (-34, 30)
    for x, clip in zip(at_x, (ring_clip, long_clip)):
        for o in bring_in(clip(), folder).values():
            look(o, grey)
            move(o, x, 0, 0)
    for k, (dy, dz, c) in enumerate(((-2.4, 4, "#d23b3b"), (0, 4, "#e4a72f"), (2.4, 4, "#3d6fd6"), (-1.3, 6.2, "#2f9e5b"), (1.3, 6.2, "#8d59c4"), (0, 8.4, "#33373d"))):
        y, z = 21.2 + dy, dz + 0.9
        K.cable([(at_x[0] - 25 - k % 3, y, z), (at_x[0] + 25 + k % 2, y, z)], 0.9, K.paint(f"wire {k}", c, 0.45))
    for k in range(20):
        y = 16.8 + 1.27 * k
        K.cable([(at_x[1] - 25, y, 3.7), (at_x[1] + 25, y, 3.7)], 0.62, K.paint(f"flat {k}", "#c23a3a" if k == 0 else "#aeb4bb", 0.5))
    picture, at = shot(folder, "clips", (W, H), (-2, 24, 5), (-190, 250, 215), 92, 0, samples)
    draw = ImageDraw.Draw(picture)
    arrow(draw, at(at_x[0], 21.2, 40), at(at_x[0], 21.2, 19), GREEN, 11)
    label(draw, at(at_x[0], 21, 40)[0], at(at_x[0], 21, 40)[1] - 34, "Push the wires in from above", GREEN, 28)
    a, b = at(at_x[1], 74, 2), at(at_x[1], 52, 3)
    arrow(draw, a, b, GREEN, 11)
    label(draw, a[0], a[1] + 34, "Slide the flat cable in from this side", GREEN, 28)
    return picture



def upright(shape, name):
    """A clip the way it stands in the box: foot down, the cable runs from left to right."""
    return T.named(bd.Plane((-p.CLIP.width / 2, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * shape, name, T.LIGHT)


@model
def ring_clip():
    return upright(T.clip_jumper_wires().shape, "ring clip")


@model
def long_clip():
    return upright(T.clip_flat_cable().shape, "long clip")


def clips(folder, samples):
    scale = 3.4
    first, at = photo((62, 118), scale, (W, H), (RING_CLIP, FLAT_CLIP))
    draw = ImageDraw.Draw(first)
    for text, where, start, end in (("Ring clip", (272, 270), (252, 262), (236, 249)), ("Long clip", (100, 232), (108, 222), (121, 211))):
        arrow(draw, at(*start), at(*end), GREEN, 11)
        label(draw, *at(*where), text, GREEN, 34)
    return sheet("THIRD: CLIP TEST   Do the clips hold your cables?", "No screws. Use loose cables, or first unplug the mains, the 5 V supply and the USB cable.",
                 (("1", "Take these two clips", first), ("2", "Put your cables in, turn it over and shake it", clips_with_cables(folder, samples))),
                 "Good: the cables go in easily and don't fall out.   Your answer:  yes or no, for each clip.")


# ------------------------------------------------------------------ the USB plate with the team's four screws
EAST, (MID_Y, MID_Z) = S.L.INSIDE[0] + p.BOX.wall, W2.middle("right")          # outer face of the right wall, middle of its opening
WIDE, HIGH = (v / 2 + p.PLATE.edge - p.PLATE.screw_edge for v in W2.opening("right"))       # the screws lie this far from the middle


def usb_parts(folder, plate, screws):
    """The new piece of wall, its plate and the screws, pulled out by this much."""
    grey, steel = scene()
    light = K.paint("plate", "#8d8d93", 0.5, soft_edge=0.25)
    for name, o in bring_in(S.usb_together_2(), folder).items():
        look(o, steel if "screw" in name else light if "plate" in name else grey)
        move(o, screws if "screw" in name else plate if "plate" in name else 0, 0, 0)
    return steel


@model
def cut_wall():
    """One screw in the plate and in the wall, cut open along its middle. The outside of the box is on the right."""
    S_, turn = p.PLATE, bd.Plane((0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    hole = J.insert_hole(bd.Plane((0, 0, 0)), p.JOINT.thread_hole, S_.thread_depth)
    wall = W2.bar(-12, 12, -13, 9, -p.BOX.wall, 0) + W2.bar(-5, 5, -13, 9, -p.BOX.wall - S_.rib_2[1], -p.BOX.wall + 0.01) - hole
    plate = W2.bar(-12, 5, -13, 5, 0, S_.out) - W2.seat(0, 0)
    keep, skin = bd.Pos(0, 50, 0) * bd.Box(200, 100, 200), bd.Pos(0, 0.02, 0) * bd.Box(200, 0.04, 200)
    out = []
    for name, part in (("wall", wall), ("plate", plate)):
        out += [T.named(turn * part & keep, f"{name} piece", T.GREY), T.named(turn * part & skin, f"{name} cut", T.DARK)]
    return bd.Compound(label="cut_wall", children=[*out, T.named(turn * bd.Pos(0, 0, S_.out - S_.seat[1]) * real_screw(10), "screw", T.STEEL)])


def plate_screws(folder, samples):
    w, h = W / 1.542, H / 1.542
    first = Image.open(FOUR_HOLES).convert("RGB").resize((W, H), Image.Resampling.LANCZOS, box=(30, 0, 30 + w, h))
    draw = ImageDraw.Draw(first)
    label(draw, W / 2, 596, "The old wall behind has holes of 4.2: your screws are loose", RED, 28)

    usb_parts(folder, 34, 66)
    second, at = shot(folder, "apart", (W, H), (EAST + 20, MID_Y, MID_Z), (300, -250, 165), 70, MID_Z - 30, samples)
    draw = ImageDraw.Draw(second)
    for z in (MID_Z + HIGH - 3, MID_Z - HIGH + 3):
        arrow(draw, (866, 334), at(EAST + 70, MID_Y + WIDE, z), GREEN, 9)
    label(draw, 866, 334, "4 of your\nscrews", GREEN, 30)
    for text, where, end in (("New piece of wall", (700, 70), (EAST, MID_Y + 41, MID_Z + 24)), ("New USB plate", (190, 590), (EAST + 37, MID_Y - 26, MID_Z - 24))):
        arrow(draw, (where[0], where[1] + (30 if where[1] < 300 else -30)), at(*end), GREEN, 9)
        label(draw, *where, text, GREEN, 30)

    steel = usb_parts(folder, 0, 0)
    blue = K.paint("handle", "#2b6cb8", 0.45)
    head, y, z = EAST + p.PLATE.out - p.PLATE.seat[1] + p.JOINT.cross_head[1] - 1, MID_Y - WIDE, MID_Z + HIGH
    K.cylinder(head + 30, y, z, 2.2, 60, "x", steel)
    K.cylinder(head + 60 + 26, y, z, 7.5, 52, "x", blue)
    third, at = shot(folder, "closed", (W, H), (EAST + 28, MID_Y - 8, MID_Z), (300, -250, 165), 70, MID_Z - 30, samples)
    draw = ImageDraw.Draw(third)
    label(draw, W / 2, 52, "First start all four screws, then tighten them", GREEN, 28)
    label(draw, W / 2, 590, "Stop when the head touches the plate", K.INK, 28)

    grey, steel = scene()
    paint = {"wall cut": K.paint("wall cut", "#8fa9c9", 0.8), "plate cut": K.paint("plate cut", "#e8dcae", 0.8), "screw": steel}
    K.light((0.05, -0.5, 0.2), 0.5, 5, (0, 0, 0))
    for name, o in bring_in(cut_wall(), folder).items():
        look(o, paint.get(name, grey))
        if name.endswith("cut"):
            move(o, 0, -0.05, 0)
    fourth, at = shot(folder, "cut", (W, H), (-2.5, 0, -1.5), (0, -300, 40), 285, None, samples)
    draw = ImageDraw.Draw(fourth)
    for text, where, end, color in (("The head is\nhalf sunk", (850, 110), (4.2, 0, 1.2), K.INK), ("The thread bites\ninto the plastic", (330, 90), (-4.4, 0, 1.5), GREEN),
                                    ("No hole to the\ninside of the box", (140, 540), (-9.3, 0, 0), K.INK), ("Plate", (850, 540), (1.9, 0, -8), "#8a7324")):
        x, y = where
        u, v = at(*end)
        arrow(draw, (x, y + (54 if v > y else -34)), (u, v), color, 7)
        label(draw, x, y, text, color, 28)
    label(draw, *at(-5, 0, -9), "Wall", "#3f638f", 28)
    return sheet("FOURTH: USB PLATE   These four holes get your M3 × 10 screws too", "You need the second print for this test: a new USB plate and a new piece of wall.",
                 (("1", "You marked these four holes", first), ("2", "Take the two new pieces", second), ("3", "Turn in your four screws by hand", third),
                  ("4", "How each screw holds (cut open)", fourth)),
                 "Take them out and in again, 3 times.   Your answer:  do all four still get tight?  Yes or no.")


@model
def wall_posts():
    """The new piece of wall, with its two thin posts as parts of their own."""
    posts = [W2.plane("right") * c for c in W2.print_posts("right", inserts=False)]
    wall = S.usb_wall_2().shape
    for c in posts:
        wall -= c
    return bd.Compound(label="wall_posts", children=[T.named(wall, "wall", T.GREY), *(T.named(c, f"post {i}", "#d3302f") for i, c in enumerate(posts))])


def wall_explained(folder, samples):
    """Why the new piece of wall looks like a window: the team asked this about its picture in Bambu Studio."""
    first = Image.open(SCREEN).convert("RGB").resize((W, H), Image.Resampling.LANCZOS, box=(9, 0, 477, 312))
    at = lambda x, y: ((x - 9) * W / 468, y * H / 312)
    draw = ImageDraw.Draw(first)
    for x, y in ((180, 88), (276, 82)):
        arrow(draw, (480, 60), at(x, y), RED, 9)
    label(draw, 480, 46, "2 thin posts: you cut them out later", RED, 30)
    for x, y in ((70, 258), (386, 213)):
        arrow(draw, (480, 590), at(x, y), GREEN, 9)
    label(draw, 480, 596, "4 holes for your screws", GREEN, 30)
    arrow(draw, (270, 320), at(74, 156), K.INK, 9)
    label(draw, 284, 320, "Room for the\ncable tie", K.INK, 26)

    second = Image.open(THREADS).convert("RGB").resize((W, H), Image.Resampling.LANCZOS, box=(0, 190, 374, 190 + 374 * H / W))
    at = lambda x, y: (x * W / 374, (y - 190) * W / 374)
    draw = ImageDraw.Draw(second)
    for x, y in ((118, 262), (232, 278)):
        arrow(draw, (560, 60), at(x, y), RED, 9)
    label(draw, 560, 50, "The top edge hangs down: loose threads", RED, 30)
    arrow(draw, (560, 590), at(172, 345), K.INK, 9)
    label(draw, 560, 596, "Only 1 post", K.INK, 30)

    grey, _ = scene()
    red = K.paint("post", RED, 0.5)
    for name, o in bring_in(wall_posts(), folder).items():
        look(o, red if "post" in name else grey)
    third, at = shot(folder, "posts", (W, H), (EAST, MID_Y, MID_Z), (300, -250, 165), 88, MID_Z - 30, samples)
    draw = ImageDraw.Draw(third)
    (_, high), n = W2.opening("right"), len(W2.print_posts("right", inserts=False)) + 1
    wide = W2.opening("right")[0]
    for i in range(1, n):
        for end, where in ((high / 2 - 1.5, (480, 56)), (1.5 - high / 2, (480, 590))):
            arrow(draw, where, at(EAST, MID_Y - wide / 2 + wide * i / n, MID_Z + end), GREEN, 9)
    label(draw, 480, 46, "Cut both posts here", GREEN, 30)
    label(draw, 480, 596, "and here, with side cutters", GREEN, 30)

    usb_parts(folder, 0, 0)
    fourth, at = shot(folder, "covered", (W, H), (EAST, MID_Y, MID_Z), (300, -250, 165), 88, MID_Z - 30, samples)
    draw = ImageDraw.Draw(fourth)
    label(draw, 480, 46, "The USB plate covers the big hole", GREEN, 30)
    label(draw, 480, 596, "You can change this plate without a new wall", K.INK, 30)
    return sheet("WHY DOES THIS PIECE LOOK LIKE A WINDOW?", "It is a small part of the right wall of your box. You test your four screws and the new USB plate with it.",
                 (("1", "Your picture", first), ("2", "Your first print had only 1 post", second), ("3", "After the print: cut the posts out", third),
                  ("4", "Then screw the USB plate on", fourth)),
                 "The file is right. Change nothing in Bambu Studio.")


# ------------------------------------------------------------------ one sheet
def sheet(title, text, panels, answer):
    top, head, gap, foot = 150, 84, 20, 110
    rows = (len(panels) + 1) // 2
    out = Image.new("RGB", (2 * W + 3 * gap, top + rows * (H + head + gap) + foot), "white")
    draw = ImageDraw.Draw(out)
    draw.text((40, 22), title, font=K.font(46, True), fill=K.INK)
    draw.text((40, 90), text, font=K.font(29), fill=SOFT)
    for i, (number, name, picture) in enumerate(panels):
        x, y = gap + (i % 2) * (W + gap), top + (i // 2) * (H + head + gap)
        draw.ellipse((x + 8, y + 12, x + 68, y + 72), fill=K.INK)
        draw.text((x + 38, y + 41), number, font=K.font(36, True), fill="white", anchor="mm")
        draw.text((x + 84, y + 42), name, font=K.font(34, True), fill=K.INK, anchor="lm")
        out.paste(picture, (x, y + head))
        draw.rectangle((x - 1, y + head - 1, x + W, y + head + H), outline="#c9ced6", width=2)
    y = out.height - foot + 8
    draw.rounded_rectangle((gap, y, out.width - gap, y + 78), 18, fill=GREEN)
    draw.text((out.width / 2, y + 38), answer, font=K.font(34, True), fill="white", anchor="mm")
    return out


SHEETS = {"screws": ("step_1_screws", screws), "joint": ("step_2_joint", joint), "clips": ("step_3_clips", clips),
          "plate": ("step_4_usb_plate", plate_screws), "wall": ("usb_wall_explained", wall_explained)}

if __name__ == "__main__":
    samples = int(sys.argv[1]) if len(sys.argv) > 1 else 64
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT / "04_visuals"
    for key in sys.argv[3:] or SHEETS:
        file, make = SHEETS[key]
        with tempfile.TemporaryDirectory() as folder:
            make(folder, samples).save(target / f"{file}.png")
        print("wrote", target / f"{file}.png")
