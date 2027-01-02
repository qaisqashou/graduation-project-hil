"""The four sections of the real box, and the straps and feet under it. Both versions of the box use them.

Every section stands on its floor when it prints. The wall posts carry M3 x 10 screws that end in M3 nuts, as in test half A3, and two
alignment pins. Under the floor seams lie straps. Their screws come from above, straight through the floor, into holes of 2.9 that stand
upright like the team's best test hole. The straps are feet at the same time.

cad run enclosure/src/box_shell.py        builds every part
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import beam as M
import joints as K
import test_pieces as P
import wall_plates as W
from shells import at_wall, box, cylinder, rounded

L, p = W.L, W.p
C, F, V, J, B, WALL, FLOOR = p.SECTION, p.FOOT, p.VENT, p.JOINT, p.BOX, p.BOX.wall, p.BOX.floor
X, Y, Z = L.INSIDE
SX, SY = L.SEAM                                                     # the two seams, from the inner wall faces
POST_TOP = Z - p.BEAM.tongue[1]                                     # the beam lies on the posts at the left-right seam
LAYER = 0.2
SIDES = [(left, front) for front in (True, False) for left in (True, False)]


def name(left, front):
    return f"{'front' if front else 'rear'} {'left' if left else 'right'}"


def in_section(left, front, x, y):
    return (x < SX) == left and (y < SY) == front


def outer(left, front, z0, z1, far=0.0):
    """One quarter of the outline of the box. far: how much smaller it is at the two seams."""
    whole = rounded(-WALL, X + WALL, -WALL, Y + WALL, z0, z1, p.CONCEPT.corner_radius)
    xs = (-WALL - 1, SX - far) if left else (SX + far, X + WALL + 1)
    ys = (-WALL - 1, SY - far) if front else (SY + far, Y + WALL + 1)
    return whole & box(*xs, *ys, z0, z1)


def soft(part, low, high, seams):
    """Chamfers on the outside edges. low, high: 'all' edges of that face, only the 'outside' ones, or None. seams: the two upright seam edges too."""
    at_seam = lambda e: abs(e.center().X - SX) < 0.01 or abs(e.center().Y - SY) < 0.01
    faces = part.faces().sort_by(bd.Axis.Z)
    edges = [e for face, which in ((faces[0], low), (faces[-1], high)) if which for e in face.edges() if which == "all" or not at_seam(e)]
    if seams:
        edges += [e for e in part.edges().filter_by(bd.Axis.Z) if at_seam(e) and not (abs(e.center().X - SX) < 0.01 and abs(e.center().Y - SY) < 0.01)]
    return bd.chamfer(edges, J.edge)


# ------------------------------------------------------------------ places of the seams
def at_seam(where):
    """Moves a shape from the directions of a seam (across it, into the box, up) to one of the four wall seams. Nuts sit in the left and
    the front sections, screw heads in the right and the rear ones: there a long screwdriver has room along the wall."""
    turn = bd.Pos(X, SY, 0) * bd.Rot(0, 0, 90)
    return {"front": lambda s: bd.Pos(SX, 0, 0) * s,
            "rear": lambda s: bd.Pos(SX, Y, 0) * bd.mirror(s, bd.Plane.XZ),
            "right": lambda s: turn * s,
            "left": lambda s: bd.mirror(turn * s, bd.Plane((SX, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))}[where]


def wall_seams(left, front):
    """The two half posts of a section: (place, side of the seam, height, heights of the pins)."""
    return ((at_seam("front" if front else "rear"), K.INSERTS if left else K.HEADS, POST_TOP, (J.pin_heights[0], C.upper_pin)),
            (at_seam("left" if left else "right"), K.INSERTS if front else K.HEADS, Z, J.pin_heights))


# ------------------------------------------------------------------ holes
def from_above(x, y, z, depth, recess=0.0, hole=J.hole, head=p.PLATE.seat[0]):
    """Hole from z down, with a flat recess for a screw head."""
    cut = cylinder(x, y, z + (1 - depth) / 2, hole / 2, depth + 1, "z")
    return cut + cylinder(x, y, z + (1 - recess) / 2, head / 2, recess + 1, "z") if recess else cut


def nut_from_side(x, y, way):
    """Outer screw of the lid in a corner post: it ends in an M3 nut that slides in from the side. Two thin steps above the slot turn its
    ceiling into short bridges."""
    e, r, (wide, high), low, t = p.BEAM, J.hole / 2, p.BEAM.slot, Z - p.BEAM.web, LAYER
    six = bd.Pos(x, y, low - high) * bd.extrude(bd.RegularPolygon(wide / 2, 6, major_radius=False), high)
    slot = box(*sorted((x, x + way * (B.corner_boss[0] - C.corner + 1))), y - wide / 2, y + wide / 2, low - high, low)
    steps = [box(x - r, x + r, y - wide / 2, y + wide / 2, low - 0.01, low + t), box(x - r, x + r, y - r, y + r, low, low + 2 * t)]
    return from_above(x, y, Z, e.deep) + six + slot + steps


def corners(left, front):
    """Middle of the corner post of this section."""
    c = C.corner
    return c if left else X - c, c if front else Y - c


def floor_screws():
    """All screws that go down through the floor: (x, y)."""
    a, b = C.strap_hole, C.cross_hole
    out = [(x + s * a * (way == "x"), y + s * a * (way == "y")) for x, y, way in C.straps for s in (-1, 1)]
    return out + [(SX + s * b, SY + t * b) for s in (-1, 1) for t in (-1, 1)] + list(C.middle_feet)


def vents(left, front):
    """Upright slots: in the right half low in the front wall and in two rows in the rear wall, and both low and high in the side walls in front of the seam."""
    def row(a, b):
        n = round((b - a) / V.step)
        return [a + (b - a) * i / n for i in range(n + 1)]
    h, out = V.slot / 2, []
    if not left:
        y = (-WALL - 1, 1) if front else (Y - 1, Y + WALL + 1)
        out += [box(x - h, x + h, *y, *z) for x in row(*V.long) for z in ((V.low,) if front else (V.rear, V.high))]
    if front:
        x = (-WALL - 1, 1) if left else (X - 1, X + WALL + 1)
        out += [box(*x, y - h, y + h, *z) for y in row(*V.side) for z in (V.low, V.high)]
    return out


# ------------------------------------------------------------------ the sections
def block(x, y):
    """A small block on the floor for a tray screw. It grows onto the rib, post or wall beside it."""
    half, high = 7, p.PLACE.tray_gap
    x0, x1, y0, y1 = x - half, x + half, y - half, y + half
    if x0 < 20:
        x0 = 0
    if y1 > Y - 12:
        y1, x1 = Y, max(x1, SX - K.POST)
    if 0 < x0 - SX < 20:
        x0 = SX
    if 0 < y0 - SY < 12:
        y0 = SY
    return box(x0, x1, y0, y1, 0, high)


def section(left, front):
    wide, high, low = C.rib
    (bx, by), (cx, cy) = B.corner_boss, corners(left, front)
    body = soft(outer(left, front, -FLOOR, Z), "all", "outside", True) - rounded(0, X, 0, Y, 0, Z + 1, p.CONCEPT.corner_radius - WALL)
    sx, sy = (-1 if left else 1), (-1 if front else 1)
    xs, ys = ((5, SX) if left else (SX, X - 5)), ((5, SY) if front else (SY, Y - 5))
    body += box(*at_wall(0 if left else X, bx, X, 0.3), *at_wall(0 if front else Y, by, Y, 0.3), 0, Z)
    body += box(*xs, *sorted((SY, SY + sy * wide)), 0, high) + box(*sorted((SX, SX + sx * wide)), *ys, 0, low)
    cuts = [nut_from_side(cx, cy, -sx)]
    for place, side, top, pins in wall_seams(left, front):
        post, holes = K.wall_seam(side, top, p.CONCEPT.post_screws, pins, K.nut_hole)
        body += place(post)
        cuts += [place(h) for h in holes]
    mine = [c for c in C.blocks["left" if left else "right"] if in_section(left, front, *c)]
    body += [block(*c) for c in mine]
    cuts += [cylinder(x, y, p.PLACE.tray_gap + (1 - C.block_hole) / 2, J.thread_hole / 2, C.block_hole + 1, "z") for x, y in mine]
    cuts += [cylinder(x, y, 0, J.hole / 2, 3 * FLOOR, "z") for x, y in floor_screws() if in_section(left, front, x, y)]
    cuts.append(K.insert_hole(bd.Plane((cx, cy, -FLOOR), x_dir=(1, 0, 0), z_dir=(0, 0, -1)), F.peg[0], F.peg[2] + 1))
    u, v = p.BEAM.post_screw
    cuts.append(K.insert_hole(bd.Plane((SX + sx * v, u + 0.5 if front else Y - u - 0.5, POST_TOP)), J.thread_hole, 8))
    cuts += vents(left, front)
    thin = []
    for wall in {(True, True): ["front"], (True, False): ["rear"], (False, False): ["right"]}.get((left, front), []):
        put = W.plane(wall)
        body += [put * r for r in W.wall_ribs(wall, 0, W.middle(wall)[1] + W.opening(wall)[1] / 2 + p.PLATE.edge, False)]
        cuts += [put * c for c in W.wall_cut(wall, False)]
        thin += [put * c for c in W.print_posts(wall, False)]
    body -= cuts
    return body + thin if thin else body


def part(left, front):
    return P.finished(section(left, front), f"box {name(left, front)}", P.GREY)


@model
def box_front_left():
    return part(True, True)


@model
def box_front_right():
    return part(False, True)


@model
def box_rear_left():
    return part(True, False)


@model
def box_rear_right():
    return part(False, False)


SECTIONS = {(True, True): box_front_left, (False, True): box_front_right, (True, False): box_rear_left, (False, False): box_rear_right}


# ------------------------------------------------------------------ straps, feet and legs: top face at z = 0, they print on their bottom face
STRAP_HIGH = B.foot - F.lower


def plate_foot(outline, screws):
    """A flat foot with upright holes for screws from above. The holes are closed below."""
    body = bd.extrude(outline, -STRAP_HIGH)
    body = bd.chamfer(body.faces().sort_by(bd.Axis.Z)[0].edges(), 1)
    return body - [K.insert_hole(bd.Plane((*c, 0)), J.thread_hole, F.hole) for c in screws]


@model
def strap():
    (long, wide), a = F.strap, C.strap_hole
    return P.finished(plate_foot(bd.RectangleRounded(long, wide, 4), [(-a, 0), (a, 0)]), "strap", P.DARK)


@model
def strap_square():
    w, a = F.cross, C.cross_hole
    return P.finished(plate_foot(bd.RectangleRounded(w, w, 4), [(s * a, t * a) for s in (-1, 1) for t in (-1, 1)]), "square strap", P.DARK)


@model
def foot_middle():
    return P.finished(plate_foot(bd.Circle(F.wide / 2), [(0, 0)]), "middle foot", P.DARK)


def peg(across, long):
    """Six-sided peg that is pressed into a round hole: only its corners touch. It points up from z = 0."""
    r = across / 2
    body = bd.extrude(bd.RegularPolygon(r, 6), long)
    return body & bd.Pos(0, 0, long / 2) * bd.Cylinder(r, long) & bd.Pos(0, 0, long - 20) * bd.Cone(r + 19.4, r - 0.6, 40)


@model
def foot_corner():
    """A corner foot with its peg, as it prints."""
    disc = bd.Pos(0, 0, -B.foot / 2) * bd.Cylinder(F.wide / 2, B.foot)
    disc = bd.chamfer(disc.faces().sort_by(bd.Axis.Z)[0].edges(), 1)
    return P.finished(disc + peg(*F.peg[1:]), "corner foot", P.DARK)


@model
def tray_leg():
    """A loose leg under a tray, upside down as it prints: its peg for the tray points up. The hollow below has room for a screw head."""
    (wide, high, inside, deep), (_, across, long) = p.MOUNTS.leg, p.MOUNTS.leg_peg
    body = bd.Pos(0, 0, -high / 2) * bd.Cylinder(wide / 2, high) + peg(across, long)
    cone = bd.Pos(0, 0, deep - high + 1.5) * bd.Cone(inside / 2, inside / 2 - 3, 3)                 # a sloping ceiling needs no bridge
    return P.finished(body - bd.Pos(0, 0, deep / 2 - high - 0.5) * bd.Cylinder(inside / 2, deep + 1) - cone, "tray leg", P.DARK)


@model
def blank_right():
    """Closes the opening for USB and 5 V while the box is empty. The one for the rear came with the second print."""
    return P.finished(W.lying(W.plate("right", inserts=False)), "blank plate, right", P.LIGHT)


SMALL = (strap, strap_square, foot_middle, foot_corner, tray_leg, blank_right)


def under_floor():
    """Straps and feet in their places in the box."""
    low = bd.Pos(0, 0, -FLOOR)
    out = [P.named(bd.Pos(x, y, 0) * low * (bd.Rot(0, 0, 90) if way == "y" else bd.Rot()) * strap().shape, f"strap {i + 1}", P.DARK)
           for i, (x, y, way) in enumerate(C.straps)]
    out.append(P.named(bd.Pos(SX, SY, 0) * low * strap_square().shape, "square strap", P.DARK))
    out += [P.named(bd.Pos(x, y, 0) * low * foot_middle().shape, f"middle foot {i + 1}", P.DARK) for i, (x, y) in enumerate(C.middle_feet)]
    return out + [P.named(bd.Pos(*corners(*s), 0) * low * foot_corner().shape, f"corner foot {name(*s)}", P.DARK) for s in SIDES]


if __name__ == "__main__":
    for m in (*SECTIONS.values(), *SMALL):
        m()
