"""A Bambu Studio project with several parts on one plate, each with its own settings, and the checks for it.

The presets stay as Bambu Studio has them. Everything we change sits on the parts, so nothing has to be set by hand.
check() opens the finished project again, slices it and reads the G-code: what comes out of the printer is what counts.
"""
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from math import ceil, hypot, pi
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.spatial import cKDTree

import slice_part as SP
from bambu_studio_ai.slicing import PrintRequest, ProfileLibrary, find_cli, find_profiles_dir, resolve_profiles
from bambu_studio_ai.slicing.estimate import parse_result_json

p = SP.p
CONFIG = "Metadata/model_settings.config"
WIRE = pi * (1.75 / 2) ** 2                    # cross-section of the filament


@dataclass(frozen=True)
class Item:
    """One part on the plate. `at` holds the front-left corner of each copy."""
    file: str
    name: str
    at: tuple
    settings: dict = field(default_factory=dict)
    zone: tuple = ()                           # (file, name, settings) of a zone inside the part


def slicer(folder, *arguments):
    """Run Bambu Studio's command line in a folder of its own and return its result."""
    done = subprocess.run([*find_cli(), *map(str, arguments)], cwd=folder, capture_output=True, encoding="utf-8", errors="replace", timeout=280)
    note = Path(folder) / "result.json"
    result = json.loads(note.read_text(encoding="utf-8")) if note.is_file() else {}
    if done.returncode or result.get("return_code"):
        raise SP.SliceError(f"{result.get('error_string', 'no result')}\n{(done.stdout + done.stderr)[-600:]}")
    return result


def make(items, parts, out, title, process=None, material="PLA"):
    """Write the project. `parts` is the folder with the STL files, `process` the name of another preset than 0.20 Standard."""
    parts, out = Path(parts).resolve(), Path(out).resolve()
    library = ProfileLibrary(find_profiles_dir(cli=find_cli()))
    preset = resolve_profiles(library, PrintRequest(printer="X1C", nozzle_mm=0.4, material=material))
    objects, number = [], 0
    for item in items:
        for x, y in item.at:
            number += 1
            for file, kind, settings in ((item.file, "normal_part", {}), *([(item.zone[0], "modifier_part", item.zone[2])] if item.zone else [])):
                objects.append({"path": str(parts / file), "count": 1, "subtype": kind, "filaments": [1], "assemble_index": [number],
                                "pos_x": [x], "pos_y": [y], "pos_z": [0], "print_params": settings})
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        process = {**library.flatten("process", process or preset.process), "curr_bed_type": preset.bed_type}
        for name, data in (("machine", library.flatten("machine", preset.machine)), ("process", process),
                           ("filament", library.flatten("filament", preset.filament)),
                           ("list", {"plates": [{"plate_name": title, "need_arrange": False, "plate_params": {}, "objects": objects}]})):
            (work / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
        slicer(work, "--load-settings", "machine.json;process.json", "--load-filaments", "filament.json", "--load-assemble-list", "list.json",
               "--outputdir", work, "--export-3mf", "raw.3mf")
        label(work / "raw.3mf", out, {i.file: i for i in items})
    return out


def label(project, out, items):
    """Give every part its name, and put our settings on the whole part: a brim setting counts only there."""
    with zipfile.ZipFile(project) as old, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as new:
        for entry in old.namelist():
            data = old.read(entry)
            if entry == CONFIG:
                tree = ET.fromstring(data)
                for thing in tree.iter("object"):
                    first, *zones = thing.findall("part")
                    item = items[value(first, "source_file")]
                    put(thing, "name", item.name)
                    put(first, "name", item.name)
                    for key, v in item.settings.items():
                        put(thing, key, v)
                    for zone in zones:
                        put(zone, "name", item.zone[1])
                data = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(tree)
            new.writestr(entry, data)


def value(node, key):
    return next((m.get("value") for m in node.findall("metadata") if m.get("key") == key), None)


def put(node, key, v):
    for m in node.findall("metadata"):
        if m.get("key") == key:
            m.set("value", str(v))
            return
    node.insert(0, ET.Element("metadata", key=key, value=str(v)))


# ------------------------------------------------------------------ read the result
def strokes(gcode):
    """Every printed move: object number, kind of line, height, places on the bed and plastic in mm³."""
    dx, dy = SP.nozzle_offset(gcode)
    x = y = z = 0.0
    thing, kind = None, ""
    for line in gcode.splitlines():
        if line.startswith(";"):
            if line.startswith("; FEATURE:"):
                kind = line[11:].strip()
            elif line.startswith("; start printing object"):
                thing = int(line.rsplit(":", 1)[1])
            elif line.startswith("; stop printing object"):
                thing = None
            elif line.startswith("; Z_HEIGHT:"):
                z = float(line[11:])
            continue
        if not kind or line[:3] not in ("G1 ", "G2 ", "G3 "):
            continue
        m = {k: float(v) for k, v in re.findall(r"([XYEIJ])(-?\d*\.?\d+)", line.split(";")[0])}
        nx, ny = m.get("X", x), m.get("Y", y)
        if m.get("E", 0) > 0 and ("X" in m or "Y" in m or "I" in m or "J" in m):
            points = [(x, y), (nx, ny)] if line[1] == "1" else SP.arc(x, y, nx, ny, m.get("I", 0), m.get("J", 0), line[1] == "2")
            yield SimpleNamespace(thing=thing, kind=kind, z=z, points=[(a + dx, b + dy) for a, b in points], volume=m["E"] * WIRE)
        x, y = nx, ny


def own_lines(gcode):
    """Before the first part the printer draws lines of its own at the front edge. Returns the area they take: x0, x1, y0, y1."""
    dx, dy = SP.nozzle_offset(gcode)
    x = y = 0.0
    ends = []
    first = gcode.find("; start printing object")          # a plate with only one part has no such mark
    for line in gcode[:first if first >= 0 else gcode.index("; CHANGE_LAYER")].splitlines():
        if line[:3] in ("G0 ", "G1 "):
            m = {k: float(v) for k, v in re.findall(r"([XYE])(-?\d*\.?\d+)", line.split(";")[0])}
            nx, ny = m.get("X", x), m.get("Y", y)
            if m.get("E", 0) > 0 and (nx, ny) != (x, y):
                ends += [(x + dx, y + dy), (nx + dx, ny + dy)]
            x, y = nx, ny
    return SP.printed_area([ends])


def nearest(parts):
    """The two parts that print closest to each other: (free space, name, name). Every layer counts, and so does the brim."""
    clouds = []
    for name, moves in parts:
        spots = set()
        for m in moves:
            if m.kind in ("Outer wall", "Overhang wall", "Brim"):
                for (ax, ay), (bx, by) in zip(m.points, m.points[1:]):
                    n = max(1, ceil(hypot(bx - ax, by - ay) / 0.5))
                    spots.update((round(20 * (ax + (bx - ax) * k / n)), round(20 * (ay + (by - ay) * k / n))) for k in range(n + 1))
        cloud = np.array(sorted(spots)) / 20
        clouds.append((name, cloud, cKDTree(cloud), cloud.min(0), cloud.max(0)))
    best = (999.0, "", "")
    for i, (a, _, tree, a0, a1) in enumerate(clouds):
        for b, cloud, _, b0, b1 in clouds[i + 1:]:
            if np.hypot(*np.maximum(0, np.maximum(b0 - a1, a0 - b1))) < best[0]:
                best = min(best, (float(tree.query(cloud)[0].min()), a, b))
    return best[0] - 2 * SP.HALF, best[1], best[2]


def check(project):
    """Slice the finished project with nothing but its own settings. Returns the printed moves by part name, and the numbers."""
    project = Path(project).resolve()
    with tempfile.TemporaryDirectory() as work:
        result = slicer(work, "--slice", "0", "--outputdir", work, "--export-3mf", "sliced.3mf", project)
        with zipfile.ZipFile(Path(work) / "sliced.3mf") as z:
            gcode = z.read("Metadata/plate_1.gcode").decode("utf-8", "replace")
            tree = ET.fromstring(z.read(CONFIG))
    names = {o.get("id"): value(o, "name") for o in tree.iter("object")}
    number = {int(value(m, "identify_id")): names[value(m, "object_id")] for m in tree.iter("model_instance")}
    moves = list(strokes(gcode))
    lines = [m.points for m in moves]
    x0, x1, y0, y1 = SP.printed_area(lines)
    estimate = parse_result_json(result)
    parts = {}
    for m in moves:
        parts.setdefault(m.thing if len(number) > 1 else next(iter(number)), []).append(m)
    settings = {k: v.strip() for k, v in re.findall(r"^; (\w+) = (.*)$", gcode, re.M)}
    return SimpleNamespace(area=(x0, x1, y0, y1), own=own_lines(gcode), corner=any(SP.in_corner(l) for l in lines),
                           on_bed=x0 >= 0 and y0 >= 0 and x1 <= p.PRINTER.bed[0] and y1 <= p.PRINTER.bed[1],
                           grams=estimate.filament_g, hours=estimate.print_time_s / 3600, kinds=sorted({m.kind for m in moves}),
                           parts=[(number[i], some) for i, some in parts.items() if i in number], loose=len(parts.get(None, [])), settings=settings,
                           version=(re.findall(r"^; BambuStudio (\S+)", gcode, re.M) or ["unknown"])[0])


def crossings(moves, z, a, b, kinds=("Outer wall", "Inner wall")):
    """How many printed lines of these kinds a straight probe from a to b meets in the layer at height z."""
    (ax, ay), (bx, by) = a, b
    side = lambda px, py, qx, qy, rx, ry: (qx - px) * (ry - py) - (qy - py) * (rx - px)
    n = 0
    for m in moves:
        if abs(m.z - z) < 0.01 and m.kind in kinds:
            for (x0, y0), (x1, y1) in zip(m.points, m.points[1:]):
                n += (side(ax, ay, bx, by, x0, y0) > 0) != (side(ax, ay, bx, by, x1, y1) > 0) and \
                     (side(x0, y0, x1, y1, ax, ay) > 0) != (side(x0, y0, x1, y1, bx, by) > 0)
    return n


def walls_from(moves, z, a, b):
    """Distances from a at which the straight way from a to b meets an outer wall line, in the layer nearest to height z."""
    z = min({m.z for m in moves}, key=lambda q: abs(q - z), default=None)
    (ax, ay), (bx, by) = a, b
    long = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
    found = []
    for m in moves:
        if m.z == z and m.kind in ("Outer wall", "Overhang wall"):
            for (x0, y0), (x1, y1) in zip(m.points, m.points[1:]):
                d = (bx - ax) * (y1 - y0) - (by - ay) * (x1 - x0)
                if abs(d) > 1e-9:
                    t = ((x0 - ax) * (y1 - y0) - (y0 - ay) * (x1 - x0)) / d
                    s = ((x0 - ax) * (by - ay) - (y0 - ay) * (bx - ax)) / d
                    if 0 <= t <= 1 and 0 <= s <= 1:
                        found.append(t * long)
    return sorted(found)


def width(moves, z, centre, angle, hole=True, line=0.42, reach=90):
    """Width of a hole (or of a small body) through its centre, read from the printed lines. 0 if no line is found."""
    from math import cos, radians, sin
    (x, y), ways = centre, []
    for turn in (0, 180):
        a = radians(angle + turn)
        found = walls_from(moves, z, centre, (x + reach * cos(a), y + reach * sin(a)))
        if not found:
            return 0.0
        ways.append(found[0] if hole else found[-1])
    return sum(ways) - line if hole else sum(ways) + line


def round_width(moves, z, centre, hole=True):
    """Smallest and largest width of something round, in 12 directions. Every wall line has a small gap where it starts. A direction
    through that gap finds nothing or the next wall, so up to three directions far from the middle value are left out."""
    found = [width(moves, z, centre, 15 * i, hole) for i in range(12)]
    good = [w for w in found if abs(w - sorted(found)[6]) < 0.5]
    return (min(good), max(good)) if len(good) >= 9 else (0.0, 0.0)


def plastic(moves, x0, x1, y0, y1, z0, z1):
    """Plastic laid inside a block, in mm³. Long lines are cut where they leave the block."""
    total = 0.0
    for m in moves:
        if z0 < m.z <= z1 + 1e-6 and not m.kind.startswith("Brim"):
            whole = inside = 0.0
            for (ax, ay), (bx, by) in zip(m.points, m.points[1:]):
                long = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
                t0, t1 = 0.0, 1.0
                for s, d, lo, hi in ((ax, bx - ax, x0, x1), (ay, by - ay, y0, y1)):
                    if abs(d) < 1e-9:
                        if not lo <= s <= hi:
                            t1 = t0
                    else:
                        q0, q1 = sorted(((lo - s) / d, (hi - s) / d))
                        t0, t1 = max(t0, q0), min(t1, q1)
                whole += long
                inside += long * max(0.0, t1 - t0)
            total += m.volume * inside / whole if whole else 0
    return total
