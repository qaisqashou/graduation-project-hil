"""The whole box put together: empty (version 1) and fitted (version 2), with every screw, nut and pin. For checks and pictures.

Check them with: cad model interference <id>. Only these overlaps are planned: screws that cut their thread into the plastic (0.05 on each
side), and the six corners of the pegs that are pressed into a hole. Boards are simple blocks with sizes from params.py, most heights are
photo estimates.

cad run enclosure/src/box_together.py [empty] [fitted] [steps]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import beam as M
import box_lid as D
import box_shell as B
import cover as C
import joints as K
import second_print as N
import test_pieces as P
import test_walls as T
import trays as R
import wall_plates as W
from shells import box

p, L, J = B.p, B.L, B.J
SX, SY, X, Y, Z = B.SX, B.SY, B.X, B.Y, B.Z
GREEN, BLUE, WHITE = "#2e7d4f", "#2b5fa8", "#e9e6da"


def sections():
    """The four sections, after the thin print posts in the wall openings are cut out."""
    posts = {(True, True): "front", (False, False): "right", (True, False): "rear"}
    out = []
    for s in B.SIDES:
        body = B.SECTIONS[s]().shape
        if s in posts:
            w, h = W.opening(posts[s])
            body = body - W.plane(posts[s]) * W.bar(-w / 2, w / 2, -h / 2, h / 2, -p.BOX.wall - 1, 1)
        out.append(P.named(body, f"box {B.name(*s)}", P.GREY))
    return out


def seam_fixings():
    """Screws, nuts and pins of the four wall seams."""
    out, v = [], K.DEEP / 2
    across = lambda u, z: bd.Plane((u, v, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    pin = K.pin(p.TEST.pin_gaps_2[0])
    for where, pins in (("front", (J.pin_heights[0], p.SECTION.upper_pin)), ("rear", (J.pin_heights[0], p.SECTION.upper_pin)), ("left", J.pin_heights), ("right", J.pin_heights)):
        put = B.at_seam(where)
        for i, z in enumerate(p.CONCEPT.post_screws):
            out.append(P.named(put(across(J.flange, z) * K.cross_screw()), f"seam screw {where} {i + 1}", P.STEEL))
            out.append(P.named(put(across(-J.nut_web, z) * K.nut()), f"seam nut {where} {i + 1}", P.BRASS))
        out += [P.named(put(bd.Pos(0, J.socket[0] / 2, z - J.pin[0] / 2) * pin), f"pin {where} {i + 1}", P.LIGHT) for i, z in enumerate(pins)]
    return out


def floor_fixings():
    return B.under_floor() + [P.named(bd.Pos(x, y, 0) * K.cross_screw(), f"floor screw {i + 1}", P.STEEL) for i, (x, y) in enumerate(B.floor_screws())]


def beam_parts():
    """The beam with its two screws."""
    low = (Y - p.BEAM.long) / 2
    put = bd.Pos(SX, low, Z)
    return [P.named(put * M.body(), "beam", P.DARK)] + [P.named(put * bd.Pos(*c, -p.BEAM.sunk) * K.cross_screw(), f"beam screw {i + 1}", P.STEEL)
                                                       for i, c in enumerate((M.ENDS[0], M.ENDS[3]))]


def half_lid(left):
    """One half of the lid with its six screws and nuts."""
    side, out = "left" if left else "right", []
    mirror = lambda x: x if left else 2 * SX - x
    for front in (True, False):
        out.append(P.named(D.LIDS[left, front]().shape, f"lid {B.name(left, front)}", P.LIGHT))
        for i, (x, y) in enumerate(D.lid_screws(front)):
            out.append(P.named(bd.Pos(mirror(x), y, Z + D.THICK - D.SINK) * K.cross_screw(), f"lid screw {side} {2 * (not front) + i + 1}", P.STEEL))
            out.append(P.named(bd.Pos(mirror(x), y, Z - p.BEAM.web) * K.nut(), f"lid nut {side} {2 * (not front) + i + 1}", P.BRASS))
    for i, x in enumerate(p.LID.joint_screws):
        along = lambda y: bd.Plane((mirror(x), y, Z - p.LID.joint_low), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
        out.append(P.named(along(SY + p.LID.joint_rib[0]) * K.cross_screw(), f"lid joint screw {side} {i + 1}", P.STEEL))
        out.append(P.named(along(SY - J.nut_web) * K.nut(), f"lid joint nut {side} {i + 1}", P.BRASS))
    return out


def plate(wall, shape, label):
    return [P.named(W.plane(wall) * shape, label, P.LIGHT)] + [P.named(s, f"{wall} {s.label}", P.STEEL) for s in T.fixings(wall, inserts=False)]


def shell(blank=True):
    """Everything that both versions share. blank: with the blank plates of version 1."""
    out = sections() + seam_fixings() + floor_fixings() + beam_parts() + plate("front", W.front_plate(inserts=False), "display front")
    if blank:
        return out + plate("right", W.plate("right", False), "blank plate, right") + plate("rear", W.plate("rear", False), "blank plate, rear")
    return out + plate("right", W.right_plate(False), "USB plate") + plate("rear", W.rear_plate(False, C.PLAY), "gland plate")


# ------------------------------------------------------------------ what goes in
def block_board(name, color, skip=()):
    """Board, its parts and its solder points as one body of blocks."""
    some = [b for b in L.boards(p.PLACE) if b.part == name and b.kind not in ("support", "wires") and "live area" not in b.name and b.name not in skip]
    body = bd.Part() + [box(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1) for b in some]
    data = getattr(p, name.upper())
    body += [R.on(name, d[:4], R.BOARD, R.BOARD + d[4]) for d in getattr(data, "detail", ())]
    return P.named(body, data.name, color)


def breadboard():
    w, d = p.BREADBOARD.size
    return P.named(R.on("breadboard", (0, w, 0, d), R.TOP, R.TOP + p.BREADBOARD.height), "Breadboard", WHITE)


def display():
    """The card on its posts with its screws and the push pins. The wall screws of the front plate are in shell()."""
    return [s for s in T.front_parts(W.front_plate(inserts=False), inserts=False) if s.label.startswith(("display card", "push pin", "card screw"))]


def tray_parts(side):
    """One tray with its legs, screws, and everything it carries."""
    left = side == "left"
    tray = (R.tray_left if left else R.tray_right)().shape
    leg = bd.Rot(180, 0, 0) * B.tray_leg().shape                                     # upright, its peg now points down
    up = bd.Pos(0, 0, 0) * bd.Rot(180, 0, 0) * leg
    legs = p.MOUNTS.legs_left if left else p.MOUNTS.legs_right
    out = [P.named(tray, f"{side} tray", P.GREY)]
    out += [P.named(bd.Pos(x, y, R.LOW) * up, f"{side} leg {i + 1}", P.DARK) for i, (x, y) in enumerate(legs)]
    out += [P.named(bd.Pos(x, y, R.TOP - p.MOUNTS.hole[2]) * K.cross_screw(), f"{side} tray screw {i + 1}", P.STEEL) for i, (x, y) in enumerate(p.SECTION.blocks[side])]
    if left:
        return out + [block_board("aurelia", GREEN, ("logic",)), block_board("detector", GREEN)]
    out += [block_board("relay", BLUE, ("relays",)), T.arduino(), breadboard()]
    ax, ay = p.PLACE.arduino
    for i, c in enumerate(R.CLAMPS):
        x, y = R.clamp_screw(i)
        out += [P.named(c().shape, f"clamp {i + 1}", P.LIGHT), P.named(bd.Pos(ax + x, ay + y, R.BOARD + p.MOUNTS.clamp[0]) * K.cross_screw(), f"clamp screw {i + 1}", P.STEEL)]
    return out


def cover_parts():
    z = R.TOP + p.COVER.block + 0.2 + p.COVER.tower[2]
    return [P.named(C.mains_cover().shape, "mains cover", C.RED)] + [P.named(bd.Pos(x, y, z) * K.cross_screw(), f"cover screw {i + 1}", P.STEEL) for i, (x, y) in enumerate(p.COVER.towers)]


def wall_parts():
    """Cable gland with its nut, 5 V jack and USB plug."""
    (jx, jy), (d, w, h) = p.PLACE.jack, p.JACK.block
    jack = P.named(box(jx, jx + d, jy, jy + w, p.JACK.height - h / 2, p.JACK.height + h / 2), "5 V jack", P.DARK)
    return [P.named(W.plane("rear") * g, g.label, T.BLACK) for g in T.gland()] + [jack, T.usb_plug()]


def contents():
    return tray_parts("left") + tray_parts("right") + cover_parts() + wall_parts() + display()


def together(label, parts):
    return bd.Compound(label=label, children=parts)


@model
def empty_box():
    return together("empty_box", shell() + half_lid(True) + half_lid(False))


@model
def fitted_box():
    return together("fitted_box", shell(blank=False) + half_lid(True) + half_lid(False) + contents())


@model
def open_box():
    """The fitted box without its lid."""
    return together("open_box", shell(blank=False) + contents())


# ------------------------------------------------------------------ the steps of the assembly, apart by a few millimetres
def moved(parts, *way):
    return [P.named(bd.Pos(*way) * s, s.label, s.color) for s in parts]


def pick(parts, *words):
    return [s for s in parts if any(w in s.label for w in words)]


@model
def step_sides():
    """Front and rear sections of both sides, 6 before they touch. The pins already sit in the front ones."""
    s, f = sections(), seam_fixings()
    return together("step_sides", moved(pick(s, "front") + pick(f, "pin left", "pin right"), 0, -6, 0) + pick(s, "rear"))


@model
def step_halves():
    """The right half comes from the right, 6 before it touches the left one."""
    s, f = sections(), seam_fixings()
    left = pick(s, "left") + pick(f, "pin front", "pin rear", "left")
    return together("step_halves", left + moved(pick(s, "right") + pick(f, "right"), 6, 0, 0))


@model
def step_trays():
    """Both loaded trays 45 above their places: they come in from above, past the gland, the plates and the jack."""
    fixed = shell(blank=False) + wall_parts()[:-1] + display()
    return together("step_trays", fixed[:4] + pick(fixed, "plate", "gland", "jack", "display", "card") + moved(pick(tray_parts("left") + tray_parts("right"), "tray", "oard", "detector", "Arduino", "clamp", "leg"), 0, 0, 45))


GROUPS = {"empty": (empty_box,), "fitted": (fitted_box, open_box), "steps": (step_sides, step_halves, step_trays)}

if __name__ == "__main__":
    for word in sys.argv[1:] or GROUPS:
        for m in GROUPS[word]:
            m()
