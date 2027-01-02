"""The two trays of version 2 with a mount for every board, and the two clamps for the Arduino.

Screw holes for the Aurelia, the detector and the relay board are not in the model: the team drills them (2.5) through the real boards into
the pads. Their exact places depend on photos, so the trays are provisional until the team has tried a drilled hole.
A tray prints on its underside, turned by 90 degrees. The zones of solid_left and solid_right are filled completely.

cad run enclosure/src/trays.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import box_shell as B
import joints as K
import test_pieces as P
from shells import box, cylinder

p, L = B.p, B.L
T, PLACE, J, H = p.MOUNTS, p.PLACE, p.JOINT, p.COVER
LOW = PLACE.tray_gap                                                # underside of a tray
TOP, UNDER, BOARD = L.heights(PLACE)                                # top of a tray, underside and top of a board
RAIL = TOP + p.MOUNT.rail_height
SHORT = UNDER - p.MOUNT.support_gap                                 # supports without a screw end a little lower
STOP = BOARD + p.MOUNT.stop_above


def on(board, area, z0, z1):
    """A block over a flat area given in positions of a board."""
    a, b, c, d = area
    x, y = getattr(PLACE, board)[:2]
    return box(x + a, x + b, y + c, y + d, z0, z1)


def plate(area, cuts):
    """The tray itself, with round corners where nothing was cut."""
    body = box(*area, LOW, TOP) - [box(*c, LOW - 1, TOP + 1) for c in cuts]
    return bd.fillet(body.edges().filter_by(bd.Axis.Z), T.round)


def hook(board, area, way, low=None):
    """A wall beside the edge of a board with a lip over it. Its underside slopes by 45 degrees, so it prints without support.
    area: the two ends along the edge, and the edge itself. way: 'left' or 'rear' edge. low: where the slope begins, above the board."""
    (gap, wall, over), (a, b, edge) = T.hook, area
    z0, z1 = BOARD + (gap if low is None else low), STOP + 1.2
    outline = bd.Polygon((gap, TOP), (gap + wall, TOP), (gap + wall, z1), (-over, z1), (-over, z0 + over + gap), (gap, z0), align=None)
    x, y = getattr(PLACE, board)[:2]
    side = {"left": bd.Plane((x + edge, y + a, 0), x_dir=(-1, 0, 0), z_dir=(0, 1, 0)),
            "rear": bd.Plane((x + a, y + edge, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))}[way]
    return bd.extrude(side * outline, b - a)


def stops(board, arms=(0, 1)):
    """The corner stop of a board: its front arm (0), its side arm (1). Below the board it is joined to the rail, so no thin gap is left there."""
    b, g, out = getattr(p, board.upper()), p.MOUNT.stop_gap, []
    left = b.stop.corner == "front-left"
    for i in arms:
        x0, x1, y0, y1 = L.corner_stop(b)[i]
        joined = (x0, x1, y0, y1 + g) if i == 0 else (x0, x1 + g, y0, y1) if left else (x0 - g, x1, y0, y1)
        out += [on(board, (x0, x1, y0, y1), TOP, STOP), on(board, joined, TOP, UNDER)]
    return out


def spring(x0, x1, edge, way):
    """An upright spring with a tooth over the edge of the breadboard. way: +1 at the rear edge, -1 at the front edge."""
    thick, high, over = T.spring
    x, y = PLACE.breadboard
    outline = bd.Polygon((0.1, 0), (0.1 + thick, 0), (0.1 + thick, high + 2.2), (0.6, high + 2.2), (-over, high + 1), (-over, high + 0.5), (0.1, high - 0.6 * over), align=None)
    side = bd.Plane((x + (x0 if way > 0 else x1), y + edge, TOP), x_dir=(0, way, 0), z_dir=(way, 0, 0))
    return bd.extrude(side * outline, x1 - x0)


def foot_hole(x, y):
    """Hole for a screw that holds the tray down."""
    wide, head, deep = T.hole
    return cylinder(x, y, TOP, wide / 2, 20, "z") + cylinder(x, y, TOP + 2 - deep, head / 2, 4, "z")


def finish(body, area_blocks, clips, legs, label):
    """Blocks for the cable clips, holes for the tray screws and for the pegs of the legs."""
    half, high = T.clip_block / 2, TOP + p.CLIP.boss
    body += [box(x - half, x + half, y - half, y + half, TOP, high) for x, y in clips]
    cuts = [cylinder(x, y, (LOW + high) / 2, J.thread_hole / 2, 20, "z") for x, y in clips] + [foot_hole(*c) for c in area_blocks]
    cuts += [cylinder(x, y, LOW, T.leg_peg[0] / 2, 20, "z") + bd.Pos(x, y, LOW + 0.25) * bd.Cone(T.leg_peg[0] / 2 + 0.6, T.leg_peg[0] / 2, 0.6) for x, y in legs]
    return P.finished(body - cuts, label, P.GREY)


# ------------------------------------------------------------------ left: Aurelia and detector
def mains_blocks():
    """Blocks for the four screws of the mains cover. 2 of plastic stay closed below each screw."""
    r = H.tower[0] / 2
    return [cylinder(x, y, TOP + H.block / 2, r, H.block, "z") for x, y in H.towers]


def left_solids():
    """Everything that has to be solid plastic: rails and pads."""
    a = [on("aurelia", r, TOP, RAIL) for r in p.AURELIA.rails] + [on("aurelia", r, RAIL, UNDER) for r in T.aurelia]
    return a + [on("detector", r, TOP, RAIL) for r in T.detector_rails] + [on("detector", r, RAIL, UNDER) for r in T.detector]


@model
def tray_left():
    body = plate(T.left, T.cut_left) + left_solids() + mains_blocks()
    body += [on("aurelia", r, RAIL, SHORT) for r in T.aurelia_edge]
    for board in ("aurelia", "detector"):
        b = getattr(p, board.upper())
        body += [on(board, r, TOP, SHORT) for r in b.supports] + stops(board)
    body -= [cylinder(x, y, TOP + H.block + (1 - H.block_hole) / 2, J.thread_hole / 2, H.block_hole + 1, "z") for x, y in H.towers]
    return finish(body, p.SECTION.blocks["left"], T.clips_left, T.legs_left, "left tray")


# ------------------------------------------------------------------ right: relay board, Arduino, breadboard
def clamp_blocks():
    """The blocks in front of the Arduino that take the screws of its two clamps. They are its front stop too, and joined to the rail below it."""
    _, deep, _, lower = T.clamp
    return [on("arduino", (a, b, -p.MOUNT.stop_gap - deep, y), TOP, z) for a, b, *_ in T.clamps for y, z in ((-p.MOUNT.stop_gap, BOARD - lower), (0, UNDER))]


def clamp_screw(i):
    """Place of a clamp screw on the board: the middle of its block."""
    a, b, *_ = T.clamps[i]
    return (a + b) / 2, -p.MOUNT.stop_gap - T.clamp[1] / 2


def right_solids():
    r = [on("relay", q, TOP, RAIL) for q in T.relay_rails] + [on("relay", q, RAIL, UNDER) for q in T.relay]
    return r + [on("arduino", q, TOP, RAIL) for q in T.arduino_rails] + [on("arduino", q, RAIL, UNDER) for q in T.arduino]


@model
def tray_right():
    relay, ard = p.RELAY, p.ARDUINO
    body = plate(T.right, T.cut_right) + right_solids() + clamp_blocks()
    body += [on("relay", q, TOP, SHORT) for q in (*relay.supports, *T.relay_edge)] + stops("relay")
    y0, y1 = T.relay_hook
    body += hook("relay", (y0, y1, 0), "left")
    body += [hook("arduino", (a, b, ard.sheet_width + T.arduino_edge - T.hook[0]), "rear", 0) for a, b in T.arduino_hooks]
    body += stops("arduino", (1,))                                                  # only its right arm: the clamp block is the front one
    deep = p.BREADBOARD.size[1]
    body += [spring(a, b, deep, 1) for a, b in T.clips] + [spring(a, b, 0, -1) for a, b in T.clips]
    body += [on("breadboard", q, TOP, TOP + 7) for q in T.ends]
    ax, ay = PLACE.arduino
    top = BOARD - T.clamp[3]
    body -= [K.insert_hole(bd.Plane((ax + x, ay + y, top)), J.thread_hole, 9) for x, y in map(clamp_screw, range(len(T.clamps)))]
    return finish(body, p.SECTION.blocks["right"], T.clips_right, T.legs_right, "right tray")


def clamp(i):
    """A clamp for the front edge of the Arduino, in its place. The right one has a peg for the board hole."""
    thick, deep, over, _ = T.clamp
    a, b, c, d = T.clamps[i]
    z0, z1, back = BOARD, BOARD + thick, -p.MOUNT.stop_gap
    body = on("arduino", (a, b, back - deep, back - 0.5), z0, z1) + on("arduino", (c, d, back - 4, over), z0, z1)
    ax, ay = PLACE.arduino
    x, y = clamp_screw(i)
    if i:
        px, py, wide, long = T.clamp_peg
        body += cylinder(ax + px, ay + py, z0 - long / 2, wide / 2, long, "z")
    return P.finished(body - cylinder(ax + x, ay + y, z0, J.hole / 2, 20, "z"), f"clamp {'right' if i else 'left'}", P.LIGHT)


@model
def clamp_left():
    return clamp(0)


@model
def clamp_right():
    return clamp(1)


def zone(solids, label):
    """The same blocks, a little larger, as a zone for the slicer."""
    out = []
    for s in solids:
        b = s.bounding_box()
        out.append(box(b.min.X - 0.5, b.max.X + 0.5, b.min.Y - 0.5, b.max.Y + 0.5, (LOW if b.min.Z < TOP + 0.1 else b.min.Z) - 1, b.max.Z + 0.5))
    return P.named(bd.Compound(children=(bd.Part() + out).solids()), label, P.DARK)


@model
def solid_left():
    return zone(left_solids(), "solid rails, left tray")


@model
def solid_right():
    return zone(right_solids() + clamp_blocks(), "solid rails, right tray")


TRAYS = (tray_left, tray_right)
CLAMPS = (clamp_left, clamp_right)

if __name__ == "__main__":
    for m in (*TRAYS, *CLAMPS, solid_left, solid_right):
        m()
