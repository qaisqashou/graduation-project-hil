"""How far do walls and lids of the concepts bend under a 20 N push (about 2 kg)?

cad run enclosure/src/shell_bending.py       needs a running CAD server, takes about 45 seconds

The results also go to out/05_guide/bending_numbers.json.

Linear estimate with the weaker between-layer values of PLA Basic. The parts count as solid plastic, and screwed
joints are modelled as small pads that stick together at each screw. Use it to compare concepts, not as a proof.
"""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import shells as S

p, B, C, W, Z, LID = S.p, S.B, S.C, S.W, S.Z, S.LID
PUSH = 20
PLA = {"name": "PLA Basic, between layers", "E_MPa": 2160, "nu": 0.35, "yield_MPa": 35, "density_t_per_mm3": 1.24e-9}
OUT = Path(__file__).resolve().parents[1] / "out/05_guide/bending_numbers.json"
GAP = 0.3                                      # keeps screwed parts apart, so only the pads join them


def pick(rows, name):
    return next(shape for label, shape, _ in rows if label == name)


def named(shape, label):
    shape = shape.solids()[0]
    shape.label = label
    return shape


def push_pad(x, y0, y1):
    """A 20 x 10 patch at the top of the front wall, where the push goes in."""
    return S.box(x - 10, x + 10, y0, y1, Z - 10, Z)


@model
def wall_one_piece():
    s = S.by_key("four_equal")
    X = s.size[0] - 2 * W
    body = pick(S.tub_base(s, holes=False), "base front right")
    return named(body + push_pad(0.75 * X, -1, 2), "section")


@model
def wall_screwed():
    s = S.by_key("flat_panels")
    X, Y = s.size[0] - 2 * W, s.size[1] - 2 * W
    rows = S.panel_base(s, holes=False)
    floor, front, right = (pick(rows, n) for n in ("floor front right", "wall front right", "wall right front"))
    r, mid = 4, B.seam_rib[1] / 2 + 0.5
    front_pads = [S.box(x - r, x + r, -GAP - 0.5, 0, mid - r, mid + r) for x in S.screw_rows(X / 2, X)]
    right_pads = [S.box(X, X + GAP + 0.5, y - r, y + r, mid - r, mid + r) for y in S.screw_rows(0, Y / 2)]
    corner_pads = [S.box(X, X + GAP + 0.5, B.corner_boss[1] / 2 - r, B.corner_boss[1] / 2 + r, z - r, z + r) for z in C.post_screws]
    front = bd.Pos(0, -GAP, GAP) * (front - S.box(X, X + 20, -20, 20, -1, Z + 1)) + front_pads + push_pad(0.75 * X, -1, 2)
    right = bd.Pos(GAP, 0, GAP) * right + right_pads + corner_pads
    return bd.Compound(label="wall_screwed", children=[named(floor, "floor"), named(front, "front"), named(right, "right")])


def half_lid(at_seam):
    """Left half of the lid of the uneven split: two prints joined at their ribs, resting on the walls and the beam."""
    s = S.by_key("four_uneven")
    X, Y = s.size[0] - 2 * W, s.size[1] - 2 * W
    rows = S.lid(s)
    y = s.lid_y[0] - W + 10 if at_seam else Y / 2
    rear = pick(rows, "lid rear left") + S.box(X / 4 - 10, X / 4 + 10, y - 10, y + 10, Z + LID, Z + LID + 1)
    beam = S.beam(s)[0][1]
    walls = S.box(-W, X / 2, -W, Y + W, Z - 10, Z) - S.box(0, X / 2 + 1, 0, Y, Z - 11, Z + 1)
    return bd.Compound(label="lid_half", children=[named(pick(rows, "lid front left"), "front"), named(rear, "rear"),
                                                   named(beam, "beam"), named(walls, "walls")])


@model
def lid_half_middle():
    return half_lid(False)


@model
def lid_half_seam():
    return half_lid(True)


def slice_lid(at_edge):
    s = S.by_key("three_slices")
    a, b = s.lid_x[0] - W, s.lid_x[1] - W
    Y = s.size[1] - 2 * W
    x0, x1 = (a, a + 20) if at_edge else ((a + b) / 2 - 10, (a + b) / 2 + 10)
    panel = pick(S.lid(s, seam_rib=C.lid_seam_rib), "lid middle")
    panel = named(panel + S.box(x0, x1, Y / 2 - 10, Y / 2 + 10, Z + LID, Z + LID + 1), "panel")
    walls = [named(S.box(a, b, y0, y1, Z - 10, Z), label) for y0, y1, label in ((-W, 0, "walls front"), (Y, Y + W, "walls rear"))]
    return bd.Compound(label="lid_slice", children=[panel, *walls])


@model
def lid_slice_middle():
    return slice_lid(False)


@model
def lid_slice_edge():
    return slice_lid(True)


def faces(handle):
    """Every plane face of a model: part, name for a study, centre, normal and area. The numbers follow the document."""
    out = []
    shape = handle.shape
    for part in shape.children or [shape]:
        for i, f in enumerate(part.faces(), 1):
            if f.geom_type == bd.GeomType.PLANE:
                out.append((part.label, f"{part.label}/face {i}", f.center(), f.normal_at(), f.area))
    return out


def solve(handle, held, rolled, pushed, vector, folder):
    all_faces = faces(handle)

    def names(test):
        return [ref for part, ref, c, n, a in all_faces if test(part, c, n, a)]
    study = {"material": PLA, "margin": 1.5, "mesh": {"size_mm": 7},
             "fixtures": [{"faces": names(held), "type": "fixed"}],
             "loads": [{"faces": names(pushed), "type": "force", "vector_N": vector}]}
    if rolled:
        study["fixtures"].append({"faces": names(rolled), "type": "roller"})
    file = folder / f"{handle.name}.json"
    file.write_text(json.dumps(study))
    out = folder / handle.name
    run = subprocess.run(["cad", "model", "solve", handle.id, "--study", str(file), "--out", str(out), "--json"],
                         capture_output=True, text=True, encoding="utf-8")
    if not (out / "result.json").exists():
        return handle.name, None, run.stdout[-800:] + run.stderr[-800:], study
    return handle.name, json.loads((out / "result.json").read_text(encoding="utf-8")), "", study


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    X = p.BOX.size[0] - 2 * W
    seam = X / 2
    down, out_front = [0, 0, -PUSH], [0, -PUSH, 0]
    floor = lambda part, c, n, a: n.Z < -0.99 and abs(c.Z + B.floor) < 0.01
    at_seam = lambda part, c, n, a: n.X < -0.99 and abs(c.X - seam) < 0.01
    pad_front = lambda part, c, n, a: n.Y > 0.99 and abs(a - 200) < 1 and c.Z > Z - 11
    pad_top = lambda part, c, n, a: n.Z > 0.99 and c.Z > Z + LID + 0.5
    under_walls = lambda part, c, n, a: (part.startswith("walls") and n.Z < -0.99) or (part == "beam" and abs(n.Y) > 0.99)
    jobs = [(wall_one_piece(), floor, at_seam, pad_front, out_front), (wall_screwed(), floor, at_seam, pad_front, out_front),
            *[(h, under_walls, None, pad_top, down) for h in (lid_half_middle(), lid_half_seam(), lid_slice_middle(), lid_slice_edge())]]
    results = {}
    with ThreadPoolExecutor(4) as pool:
        for name, r, problem, study in pool.map(lambda j: solve(*j, folder), jobs):
            if r is None:
                print(f"{name}: not solved\n{problem}\n{json.dumps(study)[:600]}")
                continue
            m = r["measurements"]
            results[name] = {"push N": PUSH, "bends mm": round(m["max_displacement_mm"], 2), "stress MPa": round(m["max_von_mises_MPa"], 1)}
            print(f"{name:18} bends {m['max_displacement_mm']:.2f} mm, stress {m['max_von_mises_MPa']:.1f} MPa of 35, "
                  f"push {m.get('applied_force_N')}, held by {[len(f['faces']) for f in study['fixtures']]} faces, "
                  f"parts {len(m.get('parts', [1]))}, findings {[f.get('code') or f.get('id') for f in r.get('findings', [])]}")
    if len(results) == len(jobs):
        OUT.write_text(json.dumps(results, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory(prefix="hil_bend_") as d:
            main(Path(d))
