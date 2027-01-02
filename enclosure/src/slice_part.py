"""Slice a part with our own print settings and check the real print area.

python enclosure/src/slice_part.py part.stl [setting=value ...]

Bambu Studio's command line gives no warning when a brim passes the edge of the bed. So this reads the
finished G-code and checks that the print stays on the bed, stays out of the blocked front-left corner,
and really uses our settings. The slicer places a part itself. If its brim then enters the blocked corner or
leaves the bed, the part is moved beside or behind that corner and sliced again. The sliced file goes next to the part.

Settings have their Bambu Studio names, for example wall_loops=6 or brim_width=2.
Another preset: process="0.20mm Strength @BBL X1C" or filament="Bambu PC FR @BBL X1C".
"""
import re
import sys
import zipfile
from dataclasses import replace
from math import atan2, ceil, cos, hypot, radians, sin, tau
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "enclosure"), str(ROOT / ".agents/skills/bambu-studio-ai/scripts")]
import params as p
from bambu_studio_ai.slicing import (PrintRequest, ProfileLibrary, SliceError, SliceJob, find_cli, find_profiles_dir,
                                     resolve_profiles, run_slice)

OURS = {"wall_loops": "4", "sparse_infill_density": "20%", "sparse_infill_pattern": "gyroid",
        "brim_type": "outer_only", "brim_width": str(p.PRINTER.brim)}
HALF = 0.25                                    # half the width of a printed line


def arc(x, y, nx, ny, i, j, clockwise):
    """Points along an arc move, one every 5 degrees."""
    cx, cy, r, a = x + i, y + j, hypot(i, j), atan2(-j, -i)
    b = atan2(ny - cy, nx - cx)
    turn = ((a - b if clockwise else b - a) % tau) or tau
    n = max(2, ceil(turn / radians(5)))
    way = -1 if clockwise else 1
    return [(cx + r * cos(a + way * turn * k / n), cy + r * sin(a + way * turn * k / n)) for k in range(n + 1)]


def nozzle_offset(gcode):
    """The G-code holds nozzle positions. On the X1 Carbon they are 2 mm further to the front than the place on the bed."""
    found = re.search(r"^; extruder_offset = (-?[\d.]+)x(-?[\d.]+)", gcode, re.M)
    if not found:
        raise SliceError("no nozzle offset in the G-code, so positions on the bed are unknown")
    return float(found[1]), float(found[2])


def printed_lines(gcode):
    """The points of every move that lays plastic, as places on the bed, after the printer's start code."""
    dx, dy = nozzle_offset(gcode)
    x = y = 0.0
    started = False
    for line in gcode.splitlines():
        started = started or line.startswith("; FEATURE:")
        if not started or line[:3] not in ("G1 ", "G2 ", "G3 "):
            continue
        m = {k: float(v) for k, v in re.findall(r"([XYEIJ])(-?\d*\.?\d+)", line.split(";")[0])}
        nx, ny = m.get("X", x), m.get("Y", y)
        if m.get("E", 0) > 0 and ("X" in m or "Y" in m or "I" in m or "J" in m):
            points = [(x, y), (nx, ny)] if line[1] == "1" else arc(x, y, nx, ny, m.get("I", 0), m.get("J", 0), line[1] == "2")
            yield [(a + dx, b + dy) for a, b in points]
        x, y = nx, ny


def in_corner(points):
    """Does a printed line enter the blocked corner of the bed?"""
    bx, by = p.PRINTER.blocked[0] + HALF, p.PRINTER.blocked[1] + HALF
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if min(x0, x1) < bx and min(y0, y1) < by:
            n = max(1, ceil(hypot(x1 - x0, y1 - y0) / 0.5))
            if any(x0 + (x1 - x0) * k / n < bx and y0 + (y1 - y0) * k / n < by for k in range(n + 1)):
                return True
    return False


def printed_area(lines):
    """Outer edges of everything that is printed: x0, x1, y0, y1."""
    xs, ys = [x for l in lines for x, _ in l], [y for l in lines for _, y in l]
    return min(xs) - HALF, max(xs) + HALF, min(ys) - HALF, max(ys) + HALF


def better_place(area):
    """Move that puts the print beside or behind the blocked corner, centred in the other direction. None if it can't fit."""
    x0, x1, y0, y1 = area
    (bx, by, _), (cx, cy), spare = p.PRINTER.bed, p.PRINTER.blocked, 0.1
    w, d = x1 - x0, y1 - y0
    mid_x, mid_y = (bx - w) / 2, (by - d) / 2
    places = [(max(cx + 2 * HALF + spare, mid_x), mid_y), (mid_x, max(cy + 2 * HALF + spare, mid_y))]
    free = lambda a: min(a[0], a[1], bx - a[0] - w, by - a[1] - d)
    best = max(places, key=free)
    return (best[0] - x0, best[1] - y0) if free(best) >= 0 else None


def moved(project, move):
    """Shift the part inside a sliced project, so it can be sliced again in its new place."""
    out = project.with_name(project.name.replace(".gcode.3mf", ".moved.3mf"))
    with zipfile.ZipFile(project) as old, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as new:
        for item in old.namelist():
            data = old.read(item)
            if item == "3D/3dmodel.model":
                def shift(m):
                    v = m.group(2).split()
                    v[9:11] = [repr(float(v[9]) + move[0]), repr(float(v[10]) + move[1])]
                    return m.group(1) + " ".join(v)
                text, n = re.subn(r'(<item [^>]*transform=")([^"]+)', shift, data.decode("utf-8"))
                if not n:
                    raise SliceError("no part position found in the sliced project")
                data = text.encode("utf-8")
            new.writestr(item, data)
    return out


def measure(part, **settings):
    """Slice one part and read the result back from its G-code."""
    part = Path(part).resolve()                # Bambu Studio needs the full path
    cli = find_cli()
    library = ProfileLibrary(find_profiles_dir(cli=cli))
    preset = resolve_profiles(library, PrintRequest(printer="X1C", nozzle_mm=0.4, material="PLA"))
    process_name = settings.pop("process", preset.process)
    filament_name = settings.pop("filament", preset.filament)
    ours = {**OURS, **{k: str(v) for k, v in settings.items()}}
    process = {**library.flatten("process", process_name), **ours}
    out = part.with_suffix(".gcode.3mf")
    job = SliceJob(model=part, output=out, machine=library.flatten("machine", preset.machine), process=process,
                   filament=library.flatten("filament", filament_name), bed_type=preset.bed_type)
    move = (0, 0)
    for attempt in range(2):
        result = run_slice(cli, job)
        gcode = zipfile.ZipFile(out).read("Metadata/plate_1.gcode").decode("utf-8", "replace")
        lines = list(printed_lines(gcode))
        area, corner = printed_area(lines), any(in_corner(l) for l in lines)
        off = area[0] < 0 or area[2] < 0 or area[1] > p.PRINTER.bed[0] or area[3] > p.PRINTER.bed[1]
        step = better_place(area) if (corner or off) and attempt == 0 else None
        if not step:
            break
        move, project = step, moved(out, step)
        job = replace(job, model=project)
    if job.model != part:
        job.model.unlink()
    used = {k: (re.findall(rf"^; {k} = (.*)$", gcode, re.M) or ["not found"])[0].strip() for k in ours}
    wrong = {k: used[k] for k in ours if used[k] != ours[k]}
    bed = p.PRINTER.bed
    x0, x1, y0, y1 = area
    checks = [("the print stays on the bed", x0 >= 0 and y0 >= 0 and x1 <= bed[0] and y1 <= bed[1]),
              ("clear of the blocked corner", not corner),
              ("our settings are in the G-code" + (f", except {wrong}" if wrong else ""), not wrong)]
    return SimpleNamespace(name=part.name, process=process_name, filament=filament_name, bed=preset.bed_type,
                           version=result.bambu_studio_version, settings=ours, grams=result.estimate.filament_g,
                           hours=result.estimate.print_time_s / 3600, area=area, move=move, checks=checks,
                           passed=all(good for _, good in checks))


def slice_part(part, **settings):
    """Slice one part. Returns (report lines, passed)."""
    r = measure(part, **settings)
    x0, x1, y0, y1 = r.area
    report = [f"{r.name}: {r.process}, {r.filament}, {r.bed}, Bambu Studio {r.version}",
              "  " + ", ".join(f"{k}={v}" for k, v in r.settings.items()),
              f"  {r.grams:.0f} g, {r.hours:.1f} h",
              f"  printed area X {x0:.2f} to {x1:.2f}, Y {y0:.2f} to {y1:.2f}"
              + (f", moved {r.move[0]:+.1f} right and {r.move[1]:+.1f} to the rear" if any(r.move) else "")]
    return report + [f"  {'ok  ' if good else 'FAIL'} {text}" for text, good in r.checks], r.passed


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    try:
        text, passed = slice_part(sys.argv[1], **dict(a.split("=", 1) for a in sys.argv[2:]))
    except SliceError as problem:
        sys.exit(f"{sys.argv[1]}: not sliced. {problem}")
    print("\n".join(text))
    sys.exit(not passed)
