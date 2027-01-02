"""How far do the lid, the floor, the USB wall and the rear wall with its air slots bend?

cad run enclosure/src/box_bending.py       needs a running CAD server, takes about a minute

The results also go to out/05_guide/box_bending_numbers.json. Linear estimate with the weaker between-layer values of PLA Basic: 2160 MPa
stiffness, 35 MPa strength. The parts count as solid plastic. The two prints of a lid half only hold together at their two screws, which is
harder on them than in reality, where their edges also press against each other.
"""
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import beam as M
import box_lid as D
import box_shell as B
import shell_bending as F
from shells import box, cylinder

p, X, Y, Z, SX, SY, WALL, FLOOR = B.p, B.X, B.Y, B.Z, B.SX, B.SY, B.WALL, B.FLOOR
OUT = Path(__file__).resolve().parents[1] / "out/05_guide/box_bending_numbers.json"
GAP, TOP = 0.3, Z + p.BOX.lid
KINDS = F.PLA


def named(shape, label):
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"{label}: {len(solids)} pieces")
    solids[0].label = label
    return solids[0]


def lid_half(at_seam):
    """The left lid half on the walls and the beam, with a push of 20 x 20 in the middle of its free part or beside its seam."""
    y = SY + 12 if at_seam else (SY + Y) / 2
    front, rear = D.left_print(True), D.left_print(False)
    front -= box(-50, SX + 50, SY - GAP, SY + 1, 0, 200)                            # the two prints don't touch
    front += [box(x - 4, x + 4, SY - GAP - 1, SY, Z - p.LID.joint_low - 4, Z - p.LID.joint_low + 4) for x in p.LID.joint_screws]      # except at the screws
    rear += box(SX / 2 - 10, SX / 2 + 10, y - 10, y + 10, TOP, TOP + 1)
    beam = bd.Pos(SX, (Y - p.BEAM.long) / 2, Z) * M.body()
    walls = box(-WALL, SX - 20, -WALL, Y + WALL, Z - 10, Z) - box(0, SX + 1, 0, Y, Z - 11, Z + 1)
    return bd.Compound(label="lid", children=[named(front, "front"), named(rear, "rear"), named(beam, "beam"), named(walls, "walls")])


@model
def lid_middle():
    return lid_half(False)


@model
def lid_seam():
    return lid_half(True)


def feet(left):
    """Where the rear sections stand: corner foot, middle foot and straps."""
    a, b = p.SECTION.strap_hole, p.SECTION.cross_hole
    c = (p.SECTION.corner if left else X - p.SECTION.corner, Y - p.SECTION.corner)
    side = -1 if left else 1
    middle = next(q for q in p.SECTION.middle_feet if (q[0] < SX) == left)
    return [(*c, 10), (*middle, 10), (123 if left else 369, SY + a, 10), (SX + side * a, 185, 10), (SX + side * b, SY + b, 8)]


def on_feet(left, more):
    """A rear section on small discs in the places of its feet."""
    body = B.section(left, False) + [cylinder(x, y, -FLOOR - 0.5, r, 1, "z") for x, y, r in feet(left)] + more
    return named(body, "section")


@model
def floor_under_aurelia():
    """50 N on the floor below the tray leg that is farthest from a foot, as if somebody pushes a plug into the board."""
    x, y = p.MOUNTS.legs_left[-1]
    return on_feet(True, [cylinder(x, y, 0.5, 7, 1, "z")])


@model
def usb_wall():
    """20 N from outside on the upper edge of the USB opening, without its plate."""
    c0, c1, z0, z1 = B.L.wall_openings(p.PLACE)["right"]
    y = (c0 + c1) / 2
    return on_feet(False, [box(X + WALL - 0.5, X + WALL + 1, y - 10, y + 10, z1, z1 + 10)])


@model
def rear_wall():
    """20 N from outside on the rear wall, in the middle of the strip between its two rows of air slots, without the lid."""
    v = p.VENT
    x, z = sum(v.long) / 2, (v.rear[1] + v.high[0]) / 2
    return on_feet(False, [box(x - 10, x + 10, Y + WALL - 0.5, Y + WALL + 1, z - 5, z + 5)])


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    flat = lambda a, size: abs(a - size) < 1.5
    tongue = lambda c: abs(c.Z - Z + p.BEAM.tongue[1]) < 0.01 and min(c.Y, Y - c.Y) < p.BEAM.tongue[0] + 1       # the beam only lies on two posts
    under = lambda part, c, n, a: n.Z < -0.99 and (part == "walls" or (part == "beam" and tongue(c)))
    stand = lambda part, c, n, a: n.Z < -0.99 and abs(c.Z + FLOOR + 1) < 0.01
    jobs = [(lid_middle(), under, None, lambda part, c, n, a: n.Z > 0.99 and c.Z > TOP + 0.5, [0, 0, -20]),
            (lid_seam(), under, None, lambda part, c, n, a: n.Z > 0.99 and c.Z > TOP + 0.5, [0, 0, -20]),
            (floor_under_aurelia(), stand, None, lambda part, c, n, a: n.Z > 0.99 and abs(c.Z - 1) < 0.01 and flat(a, 153.9), [0, 0, -50]),
            (usb_wall(), stand, None, lambda part, c, n, a: n.X > 0.99 and abs(c.X - X - WALL - 1) < 0.01, [-20, 0, 0]),
            (rear_wall(), stand, None, lambda part, c, n, a: n.Y > 0.99 and abs(c.Y - Y - WALL - 1) < 0.01, [0, -20, 0])]
    results = {}
    with ThreadPoolExecutor(4) as pool:
        for (name, r, problem, study), job in zip(pool.map(lambda j: F.solve(*j, folder), jobs), jobs):
            if r is None:
                print(f"{name}: not solved\n{problem[:900]}\n{json.dumps(study)[:500]}")
                continue
            m, push = r["measurements"], max(map(abs, job[4]))
            results[name] = {"push N": push, "bends mm": round(m["max_displacement_mm"], 2), "stress MPa": round(m["max_von_mises_MPa"], 1)}
            print(f"{name:20} {push} N: bends {m['max_displacement_mm']:.2f} mm, stress {m['max_von_mises_MPa']:.1f} MPa of 35, "
                  f"held by {[len(f['faces']) for f in study['fixtures']]} faces, pushed on {len(study['loads'][0]['faces'])}, findings {[f.get('code') or f.get('id') for f in r.get('findings', [])]}", flush=True)
    if len(results) == len(jobs):
        OUT.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory(prefix="hil_bend_") as d:
            main(Path(d))
