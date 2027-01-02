"""What holds the box sections together: screws, heat-set inserts and alignment pins.

The test prints use these shapes now. The real sections will use the same ones, so a test proves the real joint.
A seam has its own directions: u across the seam, v from the inner wall face into the box, z up.
The inserts sit on the side with u < 0, the screw heads on the side with u > 0.
"""
import sys
from math import sqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd

from shells import box, cylinder, p

J, B = p.JOINT, p.BOX
POST, DEEP = B.seam_post[0] / 2, B.seam_post[1]          # half a wall post: across the seam, into the box
RIB, HIGH = B.seam_rib[0] / 2, B.seam_rib[1]             # half a floor rib: across the seam, height
RIB_SCREW = HIGH / 2 + 0.5                               # height of the screws in the floor ribs
INSERTS, HEADS = -1, 1                                   # the two sides of a seam


def block(side, u0, u1, v0, v1, z0, z1):
    return box(*sorted((side * u0, side * u1)), v0, v1, z0, z1)


# ------------------------------------------------------------------ holes
def insert_hole(place, width=J.insert_hole, depth=J.insert_depth):
    """Hole for a heat-set insert. `place` is a plane on the surface that looks out of the material."""
    r, m = width / 2, J.insert_mouth
    hole = bd.Pos(0, 0, -(depth - 1) / 2) * bd.Cylinder(r, depth + 1)
    return place * (hole + bd.Pos(0, 0, -m / 2) * bd.Cone(r, r + m, m))


def thread_hole(place):
    """Hole for an M3 screw that goes straight into the plastic and cuts its own thread. In a seam it goes right through the post."""
    return insert_hole(place, J.thread_hole, J.thread_depth)


def nut_hole(place):
    """Hole for a screw that ends in an M3 nut. The nut goes into a six-sided pocket from the far side of the post, so the screw pulls it
    against the plastic at the seam. Two of its flats lie level, so the ceiling of the pocket prints as a short bridge."""
    far = POST + 1
    pocket = bd.Pos(0, 0, -far) * bd.extrude(bd.RegularPolygon(J.nut_pocket / 2, 6, major_radius=False), far - J.nut_web)
    return place * (bd.Pos(0, 0, (1 - far) / 2) * bd.Cylinder(J.hole / 2, far + 1) + pocket)


def seam_hole(side, v, z, recess, hole=insert_hole):
    """Hole for one screw across a seam, seen from one side of it. `hole` is insert_hole, thread_hole or nut_hole."""
    if side == INSERTS:
        return hole(bd.Plane((0, v, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))
    hole = cylinder(POST / 2, v, z, J.hole / 2, POST + 4, "x")
    return hole + cylinder((J.flange + POST + 1) / 2, v, z, J.recess / 2, POST + 1 - J.flange, "x") if recess else hole


def pin_socket(side, z):
    """Pocket for half an alignment pin, with a chamfered mouth."""
    w, h, d = J.socket
    m = J.insert_mouth
    mouth = bd.Plane((0, w / 2, z), x_dir=(0, 1, 0), z_dir=(side, 0, 0)) * bd.Rectangle(w + 2 * m, h + 2 * m)
    return block(side, 0, d, 0, w, z - h / 2, z + h / 2) + bd.extrude(mouth, m, taper=45)


def edge_cut(length, direction, point):
    """Chamfer along an outside edge of a seam: a square bar that stands on its corner."""
    s = J.edge * sqrt(2)
    turn = {"z": bd.Rot(0, 0, 45), "v": bd.Rot(0, 45, 0), "u": bd.Rot(45, 0, 0)}[direction]
    size = {"z": (s, s, length), "v": (s, length, s), "u": (length, s, s)}[direction]
    return bd.Pos(*point) * turn * bd.Box(*size)


# ------------------------------------------------------------------ the two halves of a seam
def wall_seam(side, high, screws, pins, hole=insert_hole):
    """Half a wall post. Returns the body to add and the holes to cut."""
    v = DEEP / 2
    return (block(side, 0, POST, 0, DEEP, 0, high),
            [seam_hole(side, v, z, True, hole) for z in screws] + [pin_socket(side, z) for z in pins])


def floor_seam(side, v0, v1, screws, hole=insert_hole):
    """Half a floor rib, thicker around the inserts. Returns the body to add and the holes to cut."""
    body = block(side, 0, RIB, v0, v1, 0, HIGH)
    if side == INSERTS:
        across, along = J.insert_boss
        body += [block(side, 0, across, v - along / 2, v + along / 2, 0, HIGH) for v in screws]
    return body, [seam_hole(side, v, RIB_SCREW, False, hole) for v in screws]


# ------------------------------------------------------------------ loose parts
def pin(gap, dots=0):
    """Alignment pin, lying as it prints. The gap is per side, across its width."""
    (h, l), w, c = J.pin, J.socket[0] - 2 * gap, 1.0
    x, y = l / 2, w / 2
    outline = bd.Polygon((x - c, -y), (x, c - y), (x, y - c), (x - c, y), (c - x, y), (-x, y - c), (-x, c - y), (c - x, -y), align=None)
    body = bd.extrude(outline, h, dir=(0, 0, 1))
    body = bd.chamfer(body.faces().filter_by(bd.Axis.Z).edges(), 0.4)
    marks = [cylinder(2.6 * (i - (dots - 1) / 2), 0, h, 0.8, 1.2, "z") for i in range(dots)]
    return body - marks if marks else body


def screw(length=J.screw):
    """M3 socket-head screw: the head sits on z = 0 and the thread points down."""
    wide, high = J.head
    return (bd.Pos(0, 0, high / 2) * bd.Cylinder(wide / 2, high) + bd.Pos(0, 0, -length / 2) * bd.Cylinder(1.5, length)
            - bd.Pos(0, 0, high) * bd.extrude(bd.RegularPolygon(2.5 / 2, 6, major_radius=False), 1.5, both=True))


def cross_head():
    """Head of an M3 cross-head screw, the kind the team bought. It sits on z = 0."""
    wide, high = J.cross_head
    head = bd.Pos(0, 0, high / 2) * bd.Cylinder(wide / 2, high)
    head = bd.fillet(head.edges().group_by(bd.Axis.Z)[-1], 0.7)
    return head - [bd.Pos(0, 0, high) * bd.Box(*size, 3) for size in ((3, 0.7), (0.7, 3))]


def cross_screw(length=J.screw):
    """The same screw with its thread as a smooth rod, which points down."""
    return cross_head() + bd.Pos(0, 0, -length / 2) * bd.Cylinder(1.5, length)


def nut():
    """M3 nut with its upper face on z = 0."""
    wide, high = J.nut
    return bd.Pos(0, 0, -high) * (bd.extrude(bd.RegularPolygon(wide / 2, 6, major_radius=False), high) - bd.Cylinder(1.505, 3 * high))


def insert(width=J.insert_hole):
    """Heat-set insert after it is melted in: the top is level with z = 0."""
    long = J.insert[1]
    return bd.Pos(0, 0, -long / 2) * (bd.Cylinder(width / 2, long) - bd.Cylinder(1.5, long + 1))
