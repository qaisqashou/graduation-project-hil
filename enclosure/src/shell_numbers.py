"""Grams, hours, bed fit, seams and screws of every shell concept.

python enclosure/src/shell_numbers.py [concept ...]      needs a running CAD server

Every different part is sliced with our print settings, which takes about 20 seconds per concept. With concept names,
only those are done again. Results: enclosure/out/05_guide/concept_parts.csv (one row per part) and
concept_numbers.json (one entry per concept, read by the scores and the pictures).
"""
import csv
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L
from fit_check import cover

p = L.p
B, C, W = p.BOX, p.CONCEPT, p.BOX.wall
OUT = Path(__file__).resolve().parents[1] / "out/05_guide"
STRENGTH = {"process": "0.20mm Strength @BBL X1C", "wall_loops": "6", "sparse_infill_density": "25%"}
SETTINGS = {"beam": STRENGTH, "post": STRENGTH, "rail": STRENGTH, "plate": {"process": "0.16mm Optimal @BBL X1C"}}
WORKERS = 5


def slice_one(job):
    from slice_part import measure
    path, kind = job
    try:
        return measure(path, **SETTINGS.get(kind, {}))
    except Exception as problem:                       # one refused part must not stop the others
        return str(problem)


def concept(key):
    v = vars(C.shells)[key]
    s = SimpleNamespace(**{"size": B.size[:2], "base_x": (), "base_y": (), "lid_x": (), "lid_y": (), "kind": "tub",
                           "layout": "side by side", **v})
    s.wall = W
    s.X, s.Y, s.Z = s.size[0] - 2 * W, s.size[1] - 2 * W, L.INSIDE[2]
    s.place = SimpleNamespace(**{k: v[:2] if isinstance(v, tuple) else v
                                 for k, v in vars(vars(C.layouts)[s.layout.replace(" ", "_")]).items()})
    return s


def seams(s):
    """Joints of the base as straight lines: (x0, x1, y0, y1, height). Inside positions."""
    out = []
    xs, ys = [c - W for c in s.base_x], [c - W for c in s.base_y]
    out += [(c, c, 0, s.Y, 0) for c in xs] + [(0, s.X, c, c, 0) for c in ys]
    out += [(c, c, y, y, s.Z) for c in xs for y in (0, s.Y)] + [(x, x, c, c, s.Z) for c in ys for x in (0, s.X)]
    sides = [(0, s.X, 0, 0, 0), (0, s.X, s.Y, s.Y, 0), (0, 0, 0, s.Y, 0), (s.X, s.X, 0, s.Y, 0)]
    corners = [(x, x, y, y, s.Z) for x in (0, s.X) for y in (0, s.Y)]
    if s.kind == "panels":
        out += sides + corners
    if s.kind == "frame":                              # panels meet the frame below, above and at every post
        out += sides * 2 + corners * 2
    return out


def length(lines, zone=None):
    """Total length, or only the part inside a zone (x0, x1, y0, y1)."""
    total = 0
    for x0, x1, y0, y1, h in lines:
        if zone:
            a, b, c, d = zone
            x0, x1, y0, y1 = max(x0, a), min(x1, b), max(y0, c), min(y1, d)
            if x0 > x1 or y0 > y1:
                continue
        total += (x1 - x0) + (y1 - y0) + h
    return total


def screws(s):
    """Screws in the base by one rule: three in every wall joint, and one at least every `screw_step` elsewhere."""
    row = lambda a: max(1, round(a / C.screw_step))
    xs, ys = [0, *[c - W for c in s.base_x], s.X], [0, *[c - W for c in s.base_y], s.Y]
    n = 3 * 2 * (len(s.base_x) + len(s.base_y))
    n += len(s.base_x) * sum(row(b - a - 40) for a, b in zip(ys, ys[1:]))
    n += len(s.base_y) * sum(row(b - a - 40) for a, b in zip(xs, xs[1:]))
    around = 2 * sum(row(b - a) for a, b in zip(xs, xs[1:])) + 2 * sum(row(b - a) for a, b in zip(ys, ys[1:]))
    if s.kind == "panels":
        n += around + 3 * 4
    if s.kind == "frame":
        bars = 4 * (len(xs) - 1) + 4 * (len(ys) - 1) + 1
        n = 2 * around + 6 * (len(xs) - 1) * (len(ys) - 1) + 2 * bars
    return n


def old_rows(skip):
    """Rows of earlier runs for the concepts that are not measured now."""
    file = OUT / "concept_parts.csv"
    if not file.exists():
        return []
    number = lambda v: float(v) if "." in v else int(v)
    out = []
    for r in csv.DictReader(open(file, encoding="utf-8-sig")):
        if r["concept"] not in skip:
            out.append({k: number(v) if v.lstrip("-").replace(".", "", 1).isdigit() else v for k, v in r.items()})
    return out


def main(chosen):
    with tempfile.TemporaryDirectory(prefix="hil_shells_") as folder:
        folder = Path(folder)
        run = subprocess.run(["cad", "run", str(Path(__file__).with_name("shells.py")), "stl", str(folder)],
                             capture_output=True, text=True, encoding="utf-8")
        if run.returncode:
            sys.exit(run.stdout + run.stderr)
        rows = [r for r in json.loads((folder / "parts.json").read_text(encoding="utf-8")) if r["concept"] in chosen]
        kinds = {r["stl"]: r["kind"] for r in rows}
        with ProcessPoolExecutor(WORKERS) as pool:
            results = dict(zip(kinds, pool.map(slice_one, [(str(folder / f), k) for f, k in kinds.items()])))

    OUT.mkdir(parents=True, exist_ok=True)
    bed = p.PRINTER.bed
    table, numbers, failed = old_rows(chosen), {}, []
    for r in rows:
        m = results[r["stl"]]
        if isinstance(m, str):
            failed.append(f"{r['concept']} {r['part']}: {m}")
            continue
        if not m.passed:
            failed.append(f"{r['concept']} {r['part']}: " + "; ".join(t for t, ok in m.checks if not ok))
        x0, x1, y0, y1 = m.area
        spare = min(x0, y0, bed[0] - x1, bed[1] - y1)
        table.append({"concept": r["concept"], "part": r["part"], "count": r["count"], "size mm": " x ".join(f"{v:g}" for v in r["size"]),
                      "grams each": round(m.grams), "hours each": round(m.hours, 2), "free to bed edge mm": round(spare, 2),
                      "moved right mm": round(m.move[0], 1), "moved to rear mm": round(m.move[1], 1), "preset": m.process,
                      "checks": "pass" if m.passed else "FAIL"})
    order = list(vars(C.shells))
    table.sort(key=lambda r: order.index(r["concept"]))
    for key in dict.fromkeys(r["concept"] for r in table):
        s = concept(key)
        mine = [r for r in table if r["concept"] == key]
        lines = seams(s)
        right, front = cover(s.place)[2:]
        big = [r for r in mine if not r["part"].startswith(("plate", "beam"))]
        numbers[key] = {
            "title": s.title, "size": s.size, "prints": sum(r["count"] for r in mine), "parts": sum(
                r["count"] * (int(r["part"].split(" × ")[0]) if " × " in r["part"] else 1) for r in mine),
            "grams": sum(r["count"] * r["grams each"] for r in mine), "hours": round(sum(r["count"] * r["hours each"] for r in mine), 1),
            "longest": max(r["hours each"] for r in mine), "heaviest": max(r["grams each"] for r in big),
            "spare": min(r["free to bed edge mm"] for r in mine), "seams": round(length(lines)),
            "seams_mains": round(length(lines, (0, right, front, s.Y))), "screws": screws(s),
            "failed": sum(r["checks"] != "pass" for r in mine)}
    with open(OUT / "concept_parts.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, table[0].keys())
        w.writeheader()
        w.writerows(table)
    (OUT / "concept_numbers.json").write_text(json.dumps(numbers, indent=1, ensure_ascii=False), encoding="utf-8")

    print(f"{'concept':22}{'parts':>6}{'prints':>7}{'grams':>7}{'hours':>7}{'longest':>8}{'spare':>7}{'seams':>7}{'in mains':>9}{'screws':>7}")
    for n in numbers.values():
        print(f"{n['title']:22}{n['parts']:6}{n['prints']:7}{n['grams']:7}{n['hours']:7}{n['longest']:8.1f}{n['spare']:7.2f}"
              f"{n['seams']:7}{n['seams_mains']:9}{n['screws']:7}")
    print("\n".join(["Not passed:", *failed]) if failed else f"All {len(kinds)} parts sliced now pass the bed checks.")


if __name__ == "__main__":
    unknown = set(sys.argv[1:]) - set(vars(C.shells))
    if unknown:
        sys.exit(f"Unknown concept: {', '.join(unknown)}. Known: {', '.join(vars(C.shells))}")
    main(sys.argv[1:] or list(vars(C.shells)))
