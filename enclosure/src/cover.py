"""The cover over everything with 220 V, and the rear plate with the hole for the cable gland. Both are for ABS, not for PLA.

The cover stands on the left tray. Four M3 x 10 screws hold it, each at the bottom of a tube, so it needs a tool. Its walls end above the
parts of the Aurelia, because some parts of the board sit close together. PROVISIONAL: these heights come from photos. The team can trim a
wall with a knife or a file. It is no proof of electrical safety: a qualified person checks the finished box before the mains is connected.
It prints on its flat top.

cad run enclosure/src/cover.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import test_pieces as P
import trays as T
import wall_plates as W
from shells import box, cylinder

p, L = T.p, T.L
C, WALL, J = p.COVER, p.COVER.wall, p.JOINT
RED = "#c62828"
FOOT = T.TOP + C.above_tray                                         # lower edge of the walls beside the boards
ROOF = T.BOARD + p.AURELIA.blocks.transformer[4] + p.MOUNT.cover_air         # inner side of the top
HIGH = ROOF + WALL
PLAY = 0.4                                                          # the gland plate shrinks when ABS gets cold: its screw holes are wider


def blocks(areas, z0, z1, less=0.0):
    return [box(a + less, b - less, c + less, d - less, z0, z1) for a, b, c, d in areas]


def soft(some, r):
    """The blocks as one body, with its upright corners rounded. The rear ones stay square."""
    body = bd.Part() + some
    rear = body.bounding_box().max.Y
    return bd.fillet([e for e in body.edges().filter_by(bd.Axis.Z) if e.center().Y < rear - 1], r)


def board_area(name, more):
    (x, y), (w, d) = getattr(p.PLACE, name)[:2], getattr(p, name.upper()).size
    return x - more, x + w + more, y - more, y + d + more


def tube(x, y):
    """A tube from the top of the cover down to a block on the tray, with a bottom for the screw head. The bottom prints last, over the
    open tube, so two thin steps turn it into short bridges."""
    outside, inside, bottom = C.tower
    low, t, r, i = T.TOP + C.block + 0.2, 0.2, C.tower_hole / 2, inside / 2
    floor = low + bottom
    body = cylinder(x, y, (low + HIGH) / 2, outside / 2, HIGH - low, "z")
    slot = box(x - i, x + i, y - r, y + r, floor - t, floor + 0.01) & cylinder(x, y, floor, i, 2, "z")
    hole = cylinder(x, y, (floor + HIGH + 1) / 2, i, HIGH + 1 - floor, "z") + cylinder(x, y, low, r, 20, "z")
    return body, hole + slot + box(x - r, x + r, y - r, y + r, floor - 2 * t, floor)


def body():
    areas = C.areas
    outside, inside = C.round
    shell = soft(blocks(areas, FOOT, HIGH), outside) - soft(blocks([(a, b, c, d + 9) for a, b, c, d in areas], 0, ROOF, WALL), inside)      # open at the rear
    rear = areas[0][3]
    shell += box(areas[0][0], areas[1][1], rear - WALL, rear, ROOF - C.rim, HIGH)                   # its stiff edge
    # the walls end above the two boards
    a, b, c, d = board_area("aurelia", 1.5)
    shell -= box(a, b, c, d, 0, T.BOARD + C.above_board)
    shell -= [box(a, b, c, d, 0, T.BOARD + high) for a, b, c, d, high in C.higher]
    a, b, c, d = board_area("detector", 1)
    shell -= box(a, 300, c - 3, d, 0, T.BOARD + C.above_detector)                                    # and above the corner stop beside it
    tubes = [tube(*t) for t in C.towers]
    shell += [t for t, _ in tubes] + blocks(C.webs, T.TOP + C.block + 0.2, HIGH)
    cuts = [h for _, h in tubes] + blocks(C.free, 0, 99)
    half, step, (z0, z1) = p.VENT.slot / 2, p.VENT.step, C.slot_heights
    for wall, lo, hi in C.slots:
        n = int((hi - lo) / step)
        for i in range(n + 1):
            at = (lo + hi) / 2 + (i - n / 2) * step
            x0, x1, y0, y1 = areas[wall]
            cuts.append(box(at - half, at + half, y0 - 1, y0 + WALL + 1, z0, z1) if wall < 2 else box(x1 - WALL - 1, x1 + 1, at - half, at + half, z0, z1))
    shell = shell - cuts
    roof = shell.faces().sort_by(bd.Axis.Z)[-1]
    return bd.chamfer(roof.outer_wire().edges(), 0.6)


def warning():
    """Engraved on top of the cover."""
    step = p.PLATE.text[0] + 7
    lines = [bd.Pos(0, step / 2 - i * step) * bd.Text(t, font_size=p.PLATE.text[0] / 0.716, font="Arial") for i, t in enumerate(("220 V", "PULL THE PLUG FIRST"))]
    return [bd.Pos(112, 200, HIGH - p.PLATE.text[1]) * bd.extrude(t, 1) for t in lines]


@model
def mains_cover():
    return P.finished(body() - warning(), "mains cover", RED)


@model
def gland_plate():
    """The rear plate of version 2 in ABS, with the hole for an M20 cable gland."""
    return P.finished(W.lying(W.rear_plate(inserts=False, play=PLAY)), "gland plate", RED)


def lying(shape):
    """The cover as it prints: on its flat top."""
    return bd.Rot(180, 0, 0) * shape


if __name__ == "__main__":
    mains_cover()
    gland_plate()
