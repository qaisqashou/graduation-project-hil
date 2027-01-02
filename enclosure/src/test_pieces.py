"""Small test prints of Phase 3 that don't depend on the paper check: joint, inserts, drill rail and cable clips.

cad run enclosure/src/test_pieces.py                 builds every part and the two assemblies
cad run enclosure/src/test_pieces.py files FOLDER    also writes an STL and a STEP file of each part, lying as it prints

Check the assemblies with: cad model interference <id>. They must show no collision.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import joints as K
from shells import box, cylinder, p

J, C, T, B = p.JOINT, p.CLIP, p.TEST, p.BOX
W, F = B.wall, B.floor
SINK, BAR = 0.6, 0.9                                 # engraved numbers: depth, width of a bar
BARS = {"0": "abcdef", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "7": "abc", "8": "abcdefg", "9": "abcdfg",
        "A": "abcefg", "b": "cdefg"}                 # which bars a digit uses, like on a digital clock
GREY, LIGHT, DARK, BRASS, STEEL = "#8b98a6", "#c9d0d8", "#4f5a66", "#c9a227", "#5c6066"


def number(text, high, place, bar=BAR):
    """Engraved digits made of bars, so nothing gets thinner than two printed lines. `place` is a plane on the surface."""
    wide, up, side = 0.6 * high, (high - bar) / 2, (0.6 * high - bar) / 2
    flat = {"a": up, "g": 0, "d": -up}
    tall = {"f": (-side, up / 2), "b": (side, up / 2), "e": (-side, -up / 2), "c": (side, -up / 2)}
    out = bd.Sketch()
    for i, sign in enumerate(text):
        x = (i - (len(text) - 1) / 2) * (wide + 1.5)
        out += [bd.Pos(x, flat[b]) * bd.Rectangle(wide, bar) if b in flat else
                bd.Pos(x + tall[b][0], tall[b][1]) * bd.Rectangle(bar, up + bar) for b in BARS[sign]]
    return bd.extrude(place * out, -SINK)


def finished(part, label, color):
    solids = part.solids()
    if len(solids) != 1:
        raise ValueError(f"{label} is {len(solids)} pieces, not one")
    solids[0].label, solids[0].color = label, color
    return solids[0]


# ------------------------------------------------------------------ 1 joint
def half(side, sign, hole=K.insert_hole):
    """A short piece of the front wall with its floor, cut at the seam in the middle of the box."""
    long, deep, high = T.half
    ground = deep - W
    post, post_cuts = K.wall_seam(side, high, T.joint_screws, T.joint_pins, hole)
    rib, rib_cuts = K.floor_seam(side, K.DEEP, ground, [T.joint_rib_screw], hole)
    part = K.block(side, 0, long, -W, 0, -F, high) + K.block(side, 0, long, -W, ground, -F, 0) + post + rib
    letter = number(sign, 7.2, bd.Plane((side * 19.5, 18, 0), x_dir=(-1, 0, 0)))   # read from inside the box
    outside = [K.edge_cut(high + F + 2, "z", (0, -W, (high - F) / 2)), K.edge_cut(deep + 2, "v", (0, ground - deep / 2, -F)),
               K.edge_cut(long + 2, "u", (side * long / 2, -W, -F))]
    return part - post_cuts - rib_cuts - outside - letter


@model
def joint_half_a():
    return finished(half(K.INSERTS, "A"), "joint half A", GREY)


@model
def joint_half_b():
    return finished(half(K.HEADS, "b"), "joint half B", GREY)


@model
def pin_1_dot():
    return finished(K.pin(T.pin_gaps[0], 1), "pin 1 dot", LIGHT)


@model
def pin_2_dots():
    return finished(K.pin(T.pin_gaps[1], 2), "pin 2 dots", LIGHT)


@model
def pin_3_dots():
    return finished(K.pin(T.pin_gaps[2], 3), "pin 3 dots", LIGHT)


@model
def pin_4_dots():
    return finished(K.pin(T.pin_gaps[3], 4), "pin 4 dots", LIGHT)


def joint_parts(half_a, inserts=True):
    """The closed joint with the tightest pins and both screws, and with the inserts if half A has holes for them."""
    parts = [half_a, joint_half_b().shape]
    for i, z in enumerate(T.joint_pins):
        parts.append(named(bd.Pos(0, J.socket[0] / 2, z - J.pin[0] / 2) * pin_1_dot().shape, f"pin {i + 1}", LIGHT))
    for i, (v, z) in enumerate([(K.DEEP / 2, T.joint_screws[0]), (T.joint_rib_screw, K.RIB_SCREW)]):
        out = bd.Plane((0, v, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        if inserts:
            parts.append(named(out * K.insert(), f"insert {i + 1}", BRASS))
        parts.append(named(out * bd.Pos(0, 0, J.flange) * (K.screw() if inserts else K.cross_screw()), f"screw {i + 1}", STEEL))
    return parts


@model
def joint_together():
    return bd.Compound(label="joint_together", children=joint_parts(joint_half_a().shape))


def named(shape, label, color):
    shape.label, shape.color = label, color
    return shape


# ------------------------------------------------------------------ 2 inserts
@model
def insert_block():
    """Four hole sizes, each from the front and from above, because both directions exist in the box. 42 means 4.2 mm."""
    step, deep, high = 16, 14, 22
    part = box(0, step * len(T.insert_holes), 0, deep, 0, high)
    for i, width in enumerate(T.insert_holes):
        x = step * (i + 0.5)
        front = bd.Plane((x, 0, 6), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
        part -= K.insert_hole(front, width)
        part -= K.insert_hole(bd.Plane((x, deep / 2, high)), width)
        part -= number(f"{width * 10:.0f}", 7.2, bd.Plane((x, 0, 15), x_dir=(1, 0, 0), z_dir=(0, -1, 0)))
    return finished(part, "insert block", GREY)


# ------------------------------------------------------------------ 3 tray piece with a rail, and the clips
STEP = T.rail[0] / len(T.clip_holes)
CLIP_Y = 26                                          # middle of the clip screws on the tray piece


def solid_zone():
    """The slicer fills this zone completely, so a rail can be drilled anywhere."""
    wide = p.MOUNT.rail_width
    return box(-1, T.rail[0] + 1, -1, wide + 1.5, -1, p.TRAY.thick + p.MOUNT.rail_height + 1)


@model
def tray_piece():
    long, deep = T.rail
    t, wide, high = p.TRAY.thick, p.MOUNT.rail_width, p.MOUNT.rail_height
    part = box(0, long, 0, deep, 0, t) + box(0, long, 0, wide, t, t + high)
    for i, width in enumerate(T.clip_holes):
        x, half_foot = STEP * (i + 0.5), C.foot[0] / 2
        part += box(x - C.width / 2, x + C.width / 2, CLIP_Y - half_foot, CLIP_Y + half_foot, t, t + C.boss)
        part -= cylinder(x, CLIP_Y, (t + C.boss) / 2, width / 2, t + C.boss + 2, "z")
        part -= number(f"{width * 10:.0f}", 6, bd.Plane((x, 16, t), x_dir=(-1, 0, 0)))       # read from the clip side
    for x, text, edge in ((10, "3", T.drill_edge[0]), (43, "4", T.drill_edge[1])):
        part -= cylinder(x, edge, t + high, 0.75, 1.6, "z")
        part -= number(text, 7.2, bd.Plane((x + 9, wide / 2, t + high), x_dir=(-1, 0, 0)))
    return finished(part, "tray piece", GREY)


@model
def solid_zone_for_the_slicer():
    return finished(solid_zone(), "solid zone", DARK)


def area(x0, x1, y0, y1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(x1 - x0, y1 - y0)


def corners(sketch, points):
    """The corners of a flat outline at these positions."""
    found = [v for v in sketch.vertices() if any(abs(v.X - x) + abs(v.Y - y) < 0.01 for x, y in points)]
    if len(found) != len(points):
        raise ValueError(f"{len(found)} corners found, not {len(points)}")
    return found


def clip(outline):
    """A clip lies on its side when it prints, so the layers run along the part that bends."""
    long, thick = C.foot
    return bd.extrude(outline, C.width, dir=(0, 0, 1)) - cylinder(long / 2, thick / 2, C.width / 2, J.hole / 2, thick + 2, "y")


@model
def clip_jumper_wires():
    """An open ring. Wires go in through the opening, a few at a time, so nothing has to bend."""
    (long, t), (inside, opening) = C.foot, C.round
    r, o = inside / 2, opening / 2
    out = r + C.wall
    cx, cy = long + 1 + out, t + r
    ring = area(0, cx + 5, 0, t) + bd.Pos(cx, cy) * bd.Circle(out) - bd.Pos(cx, cy) * bd.Circle(r) - area(cx - o, cx + o, cy, cy + out + 1)
    lips = [(cx + s * o, cy + (q * q - o * o) ** 0.5) for s in (-1, 1) for q in (r, out)]
    return finished(clip(bd.fillet(corners(ring, lips), 1)), "clip for jumper wires", LIGHT)


@model
def clip_flat_cable():
    """A low bridge that is open at one end. The flat cable slides in from the side."""
    (long, t), (inside, height, opening, arm) = C.foot, C.flat
    root = 3
    a, b = long + root, long + root + inside
    end, top = b + root, t + height + arm
    shape = area(0, end, 0, t) + area(long, a, 0, top) + area(long, end, top - arm, top) + area(b, end, t + opening, top)
    shape = bd.fillet(corners(shape, [(long, t), (a, t), (a, top - arm), (b, top - arm), (long, top), (end, top)]), 1)
    shape = bd.chamfer(corners(shape, [(end, t + opening)]), 2)
    shape = bd.chamfer(corners(shape, [(end, t)]), 1.5)
    return finished(clip(shape), "clip for the flat cable", LIGHT)


@model
def clip_cable_tie():
    """A saddle with a curved tunnel under it. A cable tie holds any cable from about 3 to 20 thick."""
    (long, t), (r, tunnel, gap) = C.foot, C.tie
    under = 2                                        # plastic above and below the tunnel
    x0, half_wide, top = long + 2, 11, 10
    cx, cy = x0 + half_wide, under + gap + under + r
    shape = area(0, x0 + 2 * half_wide, 0, t) + area(x0, x0 + 2 * half_wide, 0, top) - bd.Pos(cx, cy) * bd.Circle(r)
    way = bd.Pos(cx, cy) * bd.Circle(r + under + gap) - bd.Pos(cx, cy) * bd.Circle(r + under)
    return finished(clip(shape) - bd.Pos(0, 0, (C.width - tunnel) / 2) * bd.extrude(way, tunnel, dir=(0, 0, 1)), "base for a cable tie", LIGHT)


CLIPS = (clip_jumper_wires, clip_flat_cable, clip_cable_tie)


def on_tray(i):
    """Where clip i stands on the tray piece."""
    corner = (STEP * (i + 0.5) - C.width / 2, CLIP_Y - C.foot[0] / 2, p.TRAY.thick + C.boss)
    return bd.Plane(corner, x_dir=(0, 1, 0), z_dir=(1, 0, 0))


@model
def tray_together():
    parts = [tray_piece().shape]
    parts += [named(on_tray(i) * c().shape, c.__name__.replace("_", " "), LIGHT) for i, c in enumerate(CLIPS)]
    return bd.Compound(label="tray_together", children=parts)


# ------------------------------------------------------------------ files
PRINTS = (joint_half_a, joint_half_b, pin_1_dot, pin_2_dots, pin_3_dots, pin_4_dots, insert_block, tray_piece, *CLIPS)


def write_files(folder, prints=PRINTS, zone=(solid_zone_for_the_slicer, tray_piece)):
    """STL and STEP of every part, standing on the bed with its corner at zero. A zone moves together with its part; () means none."""
    folder.mkdir(parents=True, exist_ok=True)
    for part in (*prints, *zone[:1]):
        shape = part().shape
        corner = (shape if part in prints else zone[1]().shape).bounding_box().min
        shape = bd.Pos(-corner.X, -corner.Y, -corner.Z) * shape
        bd.export_stl(shape, str(folder / f"{part.__name__}.stl"), tolerance=0.01, angular_tolerance=0.15)
        if part in prints:
            bd.export_step(shape, str(folder / f"{part.__name__}.step"))
        size = shape.bounding_box().size
        print(f"{part.__name__:28} {size.X:6.1f} × {size.Y:5.1f} × {size.Z:5.1f}   {shape.volume / 1000:6.2f} cm³")


if __name__ == "__main__":
    if sys.argv[1:2] == ["files"]:
        write_files(Path(sys.argv[2]))
    else:
        for m in (*PRINTS, joint_together, tray_together):
            m()
