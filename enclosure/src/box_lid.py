"""The lid of the real box: two halves, each made of a front and a rear print that stay joined. Both versions of the box use it.

Each half has four M3 x 10 screws. Two end in M3 nuts in the corner posts, two in the nuts of the beam. The right half is the mirror image
of the left one, without the warning. A lid part prints with its outside on the bed.

The rear left part carries the name of the project and the team, the rear right one the logo of the university. lid_art.py makes their outlines.

cad run enclosure/src/box_lid.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import box_shell as B
import joints as K
import test_pieces as P
import wall_plates as W
from shells import box, cylinder

p, L = B.p, B.L
D, X, Y, Z, SX, SY, WALL, J = p.LID, B.X, B.Y, B.Z, B.SX, B.SY, B.WALL, p.JOINT
THICK, RIB, SINK, LAYER = p.BOX.lid, p.BOX.lid_rib, p.PLATE.seat[1], B.LAYER
GAP, WIDE = p.CONCEPT.lid_gap, p.CONCEPT.lid_rib_width


def head_hole(x, y):
    """Hole for a lid screw, seen from above: a flat recess for its head, then the hole. The recess prints on the bed, so two thin steps
    turn its ceiling into short bridges."""
    top, r, head, t = Z + THICK, J.hole / 2, p.PLATE.seat[0] / 2, LAYER
    low = top - SINK
    slot = box(x - head, x + head, y - r, y + r, low - t, low + 0.01) & cylinder(x, y, low, head, 2, "z")
    return cylinder(x, y, top, r, 4 * THICK, "z") + cylinder(x, y, low + 2, head, 4, "z") + slot + box(x - r, x + r, y - r, y + r, low - 2 * t, low)


def lid_screws(front):
    """Places of the two screws in one print of the left half: corner post and beam."""
    ends = [(p.BOX.size[1] - 2 * WALL - p.BEAM.long) / 2 + v for v in p.BEAM.lid_rows]
    return [(p.SECTION.corner, p.SECTION.corner if front else Y - p.SECTION.corner), (SX - p.BEAM.lid_screw, ends[0] if front else ends[-1])]


def ribs(front):
    """Ribs under one print of the left half, and the room they leave for posts and beam."""
    thick, deep = D.joint_rib
    x0, x1, y0, y1 = GAP, SX, (GAP if front else SY), (SY if front else Y - GAP)
    low, joint = Z - RIB, (SY - thick, SY) if front else (SY, SY + thick)
    outside = (y0, y0 + WIDE) if front else (y1 - WIDE, y1)
    out = [box(x0, x0 + WIDE, y0, y1, low, Z), box(x0, x1, *outside, low, Z), box(x0, x1, *joint, Z - deep, Z)]
    nx, ny = max(1, round((x1 - x0) / p.CONCEPT.lid_rib_step)), max(1, round((y1 - y0) / p.CONCEPT.lid_rib_step))
    out += [box(x0 + (x1 - x0) * k / nx - WIDE / 2, x0 + (x1 - x0) * k / nx + WIDE / 2, y0, y1, low, Z) for k in range(1, nx)]
    out += [box(x0, x1, y0 + (y1 - y0) * k / ny - WIDE / 2, y0 + (y1 - y0) * k / ny + WIDE / 2, low, Z) for k in range(1, ny)]
    (bx, by), (half, post), s = p.BOX.corner_boss, (K.POST, K.DEEP), GAP
    free = [box(-1, bx + s, *((-1, by + s) if front else (Y - by - s, Y + 1)), 0, Z), box(-1, post + s, SY - half - s, SY + half + s, 0, Z),
            box(SX - p.BOX.beam[0] / 2 - s, SX + 1, -1, Y + 1, 0, Z)]
    return bd.Part() + out - free


def left_print(front):
    """One print of the left half, in its place in the box."""
    thick, _ = D.joint_rib
    body = B.soft(B.outer(True, front, Z, Z + THICK), "outside", "all", False) + ribs(front)
    body -= [head_hole(*c) for c in lid_screws(front)]
    for x in D.joint_screws:
        seam = bd.Pos(x, SY, 0) * bd.Rot(0, 0, 90)                                  # across the seam is now along y: nuts in front, heads behind
        hole = K.nut_hole if front else K.thread_hole
        cut = K.seam_hole(K.INSERTS if front else K.HEADS, 0, Z - D.joint_low, False, hole)
        body -= (seam * cut) & box(x - 9, x + 9, SY - thick - 4, SY + thick + 4, Z - D.joint_rib[1], Z)
    long, deep, high = D.nail
    if not front:
        body -= box(-WALL - 1, -WALL + deep, Y / 2 - long / 2, Y / 2 + long / 2, Z - 1, Z + high)
    return body


def label():
    """Warning on the outside of the left half, in two lines."""
    step, top = p.PLATE.text[0] + 7, Z + THICK
    letters = [bd.Pos(0, step / 2 - i * step) * bd.Text(t, font_size=p.PLATE.text[0] / 0.716, font="Arial") for i, t in enumerate(D.text)]
    return [bd.Pos((SX - WALL) / 2, (SY - WALL) / 2, top - p.PLATE.text[1]) * bd.extrude(t, 1) for t in letters]


def art(left):
    """Names or logo, engraved into the outside of a rear part. They read from the front, like the warning."""
    outlines = json.loads(Path(__file__).with_name("lid_art.json").read_text(encoding="utf-8"))["names" if left else "logo"]
    place = bd.Pos((SX - WALL) / 2 if left else (SX + X + WALL) / 2, (SY + Y + WALL) / 2, Z + THICK - D.art_depth)
    wire = lambda points: bd.Wire.make_polygon([(*q, 0) for q in points])
    return [place * bd.extrude(bd.Face(wire(outer), [wire(q) for q in inner]), 2 * D.art_depth, dir=(0, 0, 1)) for outer, *inner in outlines]


def closing_layer(left):
    """The one printed layer that closes the engraving, 3 wider than that on each side. The slicer gets the direction of its lines there."""
    b = bd.Compound(art(left)).bounding_box()
    return box(b.min.X - 3, b.max.X + 3, b.min.Y - 3, b.max.Y + 3, b.min.Z - 1.25 * LAYER, b.min.Z + 0.25 * LAYER)


def sign(text, x, y):
    """Letter on the underside, so the two rear prints can't be mixed up. It reads from below."""
    return bd.Plane((x, y, Z), x_dir=(-1, 0, 0), z_dir=(0, 0, -1)) * bd.extrude(bd.Text(text, font_size=12, font="Arial"), -0.6)


def lid(left, front):
    body = left_print(front)
    if left and front:
        body -= label()
    if not left:
        body = bd.mirror(body, bd.Plane((SX, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))
    if not front:
        body -= art(left)
    x = SX / 2 + 31 if left else 2 * SX - SX / 2 - 31
    return body - sign("LEFT" if left else "RIGHT", x, SY / 2 if front else Y - 64)


def part(left, front):
    return P.finished(lid(left, front), f"lid {B.name(left, front)}", P.LIGHT)


@model
def lid_front_left():
    return part(True, True)


@model
def lid_front_right():
    return part(False, True)


@model
def lid_rear_left():
    return part(True, False)


@model
def lid_rear_right():
    return part(False, False)


@model
def lines_rear_left():
    return closing_layer(True)


@model
def lines_rear_right():
    return closing_layer(False)


LIDS = {(True, True): lid_front_left, (False, True): lid_front_right, (True, False): lid_rear_left, (False, False): lid_rear_right}


def lying(shape):
    """Turned the way a lid part prints: its outside on the bed."""
    return bd.Rot(180, 0, 0) * shape


if __name__ == "__main__":
    for m in LIDS.values():
        m()
