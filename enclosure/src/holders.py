"""Both trays and the display front once more, cut into pieces: what holds a part is a body of its own, so a picture can colour it.

The pieces come from the same functions as the printed parts, and together they are exactly the printed part. This file is only for pictures.

cad run enclosure/src/holders.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import test_pieces as P
import trays as R
import wall_plates as W

p, on, M = R.p, R.on, R.T
TOP, RAIL, UNDER, SHORT = R.TOP, R.RAIL, R.UNDER, R.SHORT


def left_marks():
    """Name of a mark -> its blocks. Where two of them share plastic, the first one gets it."""
    return {
        "aurelia stop": R.stops("aurelia"),
        "aurelia pads": [on("aurelia", a, RAIL, UNDER) for a in M.aurelia],
        "aurelia supports": [on("aurelia", a, RAIL, SHORT) for a in M.aurelia_edge] + [on("aurelia", a, TOP, SHORT) for a in p.AURELIA.supports],
        "detector stop": R.stops("detector"),
        "detector pads": [on("detector", a, RAIL, UNDER) for a in M.detector],
        "detector supports": [on("detector", a, TOP, SHORT) for a in p.DETECTOR.supports],
        "cover blocks": R.mains_blocks(),
    }


def right_marks():
    y0, y1 = M.relay_hook
    out = M.relay[0][0]                                             # the pads at the left end reach a little beyond the stop and the hook, which stand on them
    edge = p.ARDUINO.sheet_width + M.arduino_edge - M.hook[0]
    deep = p.BREADBOARD.size[1]
    return {
        "relay stop": R.stops("relay") + [on("relay", (out, M.relay[0][1], out, -p.MOUNT.stop_gap), RAIL, UNDER), on("relay", (out, -p.MOUNT.stop_gap, out, 20), RAIL, UNDER)],
        "relay hook": [R.hook("relay", (y0, y1, 0), "left"), on("relay", (out, -M.hook[0], y0, y1), RAIL, UNDER)],
        "relay pads": [on("relay", a, RAIL, UNDER) for a in M.relay],
        "relay supports": [on("relay", a, TOP, SHORT) for a in (*p.RELAY.supports, *M.relay_edge)],
        "arduino hooks": [R.hook("arduino", (a, b, edge), "rear", 0) for a, b in M.arduino_hooks],
        "arduino stop": R.stops("arduino", (1,)),
        "arduino blocks": R.clamp_blocks(),
        "arduino pads": [on("arduino", a, RAIL, UNDER) for a in M.arduino],
        "breadboard springs": [R.spring(a, b, e, way) for a, b in M.clips for e, way in ((deep, 1), (0, -1))],
        "breadboard stops": [on("breadboard", a, TOP, TOP + 7) for a in M.ends],
    }


def cut_up(whole, marks, rest):
    """The body without its marks, and every mark as far as it is part of the body."""
    out, taken = [], None
    for name, blocks in marks.items():
        body = bd.Part() + blocks
        piece = whole & (body if taken is None else body - taken)
        out.append(P.named(piece, name, P.LIGHT))
        taken = body if taken is None else taken + body
    return [P.named(whole - taken, rest, P.GREY)] + out


@model
def left_holders():
    return bd.Compound(label="left_holders", children=cut_up(R.tray_left().shape, left_marks(), "left tray, rest"))


@model
def right_holders():
    return bd.Compound(label="right_holders", children=cut_up(R.tray_right().shape, right_marks(), "right tray, rest"))


def front_marks():
    """On the back of the display front: the posts for the card, and the rings that guide the push pins."""
    D, F = p.DISPLAY, p.FRONT
    out = W.plane("front")
    return {"display posts": [out * W.rod(*W.on_card(x, y), F.post[0] / 2, -F.stand, 0) for x, y in D.holes],
            "display rings": [out * W.rod(*W.on_card(x, y), F.collar[0] / 2, -F.collar[1], 0) for x, y in D.buttons]}


@model
def front_holders():
    whole = W.plane("front") * W.front_plate(inserts=False)
    return bd.Compound(label="front_holders", children=cut_up(whole, front_marks(), "display front, rest"))


ALL = (left_holders, right_holders, front_holders)

if __name__ == "__main__":
    for m in ALL:
        pieces = m().shape.children
        for s in pieces:
            print(f"   {s.label:22} {s.volume:9.0f} mm3, {len(s.solids())} bodies")
    for m, whole in ((left_holders, R.tray_left().shape), (right_holders, R.tray_right().shape), (front_holders, W.plane("front") * W.front_plate(inserts=False))):
        total = sum(s.volume for s in m().shape.children)
        print(f"{m.__name__}: pieces {total:.1f}, printed part {whole.volume:.1f} mm3:", "same" if abs(total - whole.volume) < 1 else "DIFFERENT")
