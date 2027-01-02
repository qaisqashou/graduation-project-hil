"""The removable beam under the lid, a part of the real box.

It lies on the wall posts at the seam between left and right, and the inner edges of both lid halves lie on it. One of the team's screws
holds it at each end. The inner lid screws end in M3 nuts that slide into the beam from the side.
u runs across the beam, v from its front end to the rear, w up from its top face. It prints on its top face, on the diagonal of the bed.

cad run enclosure/src/beam.py        builds the beam, and the beam with the parts around it: cad model interference <id>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import joints as K
import test_pieces as P

p = P.p
B, J = p.BEAM, p.JOINT
(WIDE, HIGH), LONG, R, LAYER = p.BOX.beam, B.long, J.hole / 2, 0.2
HEAD = p.PLATE.seat[0] / 2                                                   # half the recess for a screw head
ENDS = [(s * B.post_screw[1], v) for s in (-1, 1) for v in (B.post_screw[0], LONG - B.post_screw[0])]
LID = [(s * B.lid_screw, v) for s in (-1, 1) for v in B.lid_rows]
if {round(LONG - v, 3) for v in B.lid_rows} != set(B.lid_rows):
    raise ValueError("the beam must fit both ways round")


def rod(u, v, r, w0, w1):
    return bd.Pos(u, v, (w0 + w1) / 2) * bd.Cylinder(r, abs(w1 - w0))


def end_hole(u, v):
    """Screw down into a wall post, with its head sunk. The recess prints on the bed, so two thin steps turn its ceiling into short bridges."""
    w, t = -B.sunk, LAYER
    step = P.box(u - HEAD, u + HEAD, v - R, v + R, w - t, w + 0.01) & rod(u, v, HEAD, w - 1, w + 1)
    return rod(u, v, HEAD, w, 1) + rod(u, v, R, -HIGH, 0) + step + P.box(u - R, u + R, v - R, v + R, w - 2 * t, w)


def lid_hole(u, v):
    """Inner screw of a lid half, and the slot where its nut slides in from the side. The same two steps are behind the slot."""
    (wide, high), side = B.slot, (1 if u > 0 else -1)
    low, t = -B.web - high, LAYER
    six = bd.Pos(u, v, low) * bd.extrude(bd.RegularPolygon(wide / 2, 6, major_radius=False), high)
    way = P.box(*sorted((u, side * (WIDE / 2 + 1))), v - wide / 2, v + wide / 2, low, -B.web)
    steps = [P.box(u - R, u + R, v - wide / 2, v + wide / 2, low - t, low + 0.01), P.box(u - R, u + R, v - R, v + R, low - 2 * t, low)]
    return rod(u, v, R, -B.deep, 1) + six + way + steps


def body():
    long, thick = B.tongue
    bar = P.box(-WIDE / 2, WIDE / 2, 0, LONG, -HIGH, 0)
    bar -= [P.box(-WIDE, WIDE, a, b, -HIGH - 1, -thick) for a, b in ((-1, long), (LONG - long, LONG + 1))]
    faces = bar.faces().sort_by(bd.Axis.Z)
    bar = bd.chamfer(faces[-1].edges(), J.edge)
    bar = bd.chamfer([e for e in bar.edges().filter_by(bd.Axis.Y) if e.center().Z < 0.1 - HIGH], 1)
    return bar - [end_hole(*c) for c in ENDS] - [lid_hole(*c) for c in LID]


@model
def beam():
    return P.finished(bd.Rot(0, 0, 45) * bd.Rot(180, 0, 0) * body(), "beam", P.LIGHT)


@model
def beam_together():
    """The beam on the tops of the four half posts, with a strip of both lid halves, the two screws of the beam, and six lid screws with nuts."""
    gap, deep, (_, thick) = (p.BOX.size[1] - 2 * p.BOX.wall - LONG) / 2, p.BOX.seam_post[1], B.tongue
    parts = [P.named(body(), "beam", P.LIGHT)]
    for end, v0 in (("front", -gap), ("rear", LONG + gap - deep)):
        for side, s in (("left", -1), ("right", 1)):
            post = P.box(*sorted((0.02 * s, s * K.POST)), v0, v0 + deep, -60, -thick)
            holes = [K.thread_hole(bd.Plane((u, v, -thick))) for u, v in ENDS if u * s > 0 and v0 < v < v0 + deep]
            parts.append(P.named(post - holes, f"post {end} {side}", P.GREY))
    sunk = p.PLATE.seat[1]
    for side, s in (("left", -1), ("right", 1)):
        strip = P.box(*sorted((0.1 * s, 30 * s)), -gap, LONG + gap, 0, p.BOX.lid)
        mine = [c for c in LID if c[0] * s > 0]
        strip -= [rod(*c, R, -1, 9) + rod(*c, HEAD, p.BOX.lid - sunk, 9) for c in mine]
        parts.append(P.named(strip, f"lid {side}", P.DARK))
        for i, c in enumerate(mine):
            parts.append(P.named(bd.Pos(*c, p.BOX.lid - sunk) * K.cross_screw(), f"lid screw {side} {i + 1}", P.STEEL))
            parts.append(P.named(bd.Pos(*c, -B.web) * K.nut(), f"nut {side} {i + 1}", P.BRASS))
    for i, c in enumerate((ENDS[0], ENDS[3])):
        parts.append(P.named(bd.Pos(*c, -B.sunk) * K.cross_screw(), f"beam screw {i + 1}", P.STEEL))
    return bd.Compound(label="beam_together", children=parts)


if __name__ == "__main__":
    beam()
    beam_together()
