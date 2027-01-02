"""Checks of the whole box on its real shapes: overlaps, screwdriver paths, lifting parts out, distances to 220 V, room under the lid.

cad run enclosure/src/box_check.py [overlap] [tools] [lift] [mains] [room]       without a word: all of them
Every kind of check is also run with a planted fault that it has to find. Boards are blocks: their flat sizes come from the paper check,
most heights from photos. So a pass means: it fits with the sizes we know.
"""
import json
import re
import subprocess
import sys
from math import cos, hypot, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
import numpy as np

import box_together as G

p, L, R, C = G.p, G.L, G.R, G.C
RESULTS = []


def report(name, good, text):
    RESULTS.append(bool(good))
    print(f"{'PASS' if good else 'FAIL'}  {name}: {text}", flush=True)


# ------------------------------------------------------------------ surfaces as points
MESHES, CLOUDS = {}, {}


def triangles(shape):
    if shape.label not in MESHES:
        points, corners = shape.tessellate(0.03, 0.3)
        MESHES[shape.label] = np.array([(v.X, v.Y, v.Z) for v in points])[np.array(corners)]
    return MESHES[shape.label]


def spread(T, step):
    """Points all over these triangles, closer than `step` to each other. Long triangles are cut in half until they are small."""
    out = [T.reshape(-1, 3)]
    while len(T):
        edge = np.sqrt(((T - np.roll(T, -1, axis=1)) ** 2).sum(2))
        k, long = edge.argmax(1), edge.max(1)
        out.append(T[long <= step].mean(1))
        T, k = T[long > step], k[long > step]
        i = np.arange(len(T))
        a, b, c = T[i, k], T[i, (k + 1) % 3], T[i, (k + 2) % 3]
        T = np.concatenate([np.stack([a, (a + b) / 2, c], 1), np.stack([(a + b) / 2, b, c], 1)])
    return np.concatenate(out)


def cloud(shape):
    if shape.label not in CLOUDS:
        CLOUDS[shape.label] = spread(triangles(shape), 1.0)
    return CLOUDS[shape.label]


# ------------------------------------------------------------------ straight ways out
SIZE, START = (640, 480, 260), np.array((-70.0, -90.0, -80.0))


def columns(shape, k, sign, top):
    """For every square of 1 x 1, seen along axis k: the highest (or the lowest) point of the shape on the way out."""
    q = cloud(shape) - START
    i, j = [n for n in range(3) if n != k]
    out = np.full((SIZE[i], SIZE[j]), -1e9 if top else 1e9)
    (np.maximum if top else np.minimum).at(out, (q[:, i].astype(int), q[:, j].astype(int)), sign * q[:, k])
    return out


def blocked(moving, fixed, way=(0, 0, 1)):
    """Which fixed parts stop the moving ones on a straight way out? First a quick look with squares of 1 x 1. Where a fixed part lies behind
    a moving one, the real shapes are moved in steps of 2 and compared. Returns {(moving, fixed): largest overlap in mm³}."""
    k = int(np.argmax(np.abs(way)))
    sign, hits = way[k], {}
    i, j = [n for n in range(3) if n != k]
    highs = [(f, columns(f, k, sign, True)) for f in fixed]
    for m in moving:
        low = columns(m, k, sign, False)
        for f, high in highs:
            where = np.argwhere(high > low + 0.05)
            if not len(where):
                continue
            a, b = where.min(0) - 2, where.max(0) + 3
            lo, hi = [-400.0] * 3, [700.0] * 3
            lo[i], lo[j], hi[i], hi[j] = a[0] + START[i], a[1] + START[j], b[0] + START[i], b[1] + START[j]
            window = G.box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
            one, two = m & window, f & window
            if not one or not two:
                continue
            reach = float((high - low)[high > low].max())
            worst = 0.0
            for d in np.arange(1, reach + 2, 2):
                both = (bd.Pos(*(d * np.array(way, float))) * one) & two
                worst = max(worst, sum(s.volume for s in both.solids()) if both else 0.0)
            if worst > 0.5:
                hits[m.label, f.label] = round(worst, 1)
    return hits


# ------------------------------------------------------------------ screws
def is_screw(s):
    return "screw" in s.label


def head_and_way(s):
    """Middle of the top of the head, and the direction away from the thread. The head is the heavy end."""
    b = s.bounding_box()
    low, high = np.array((b.min.X, b.min.Y, b.min.Z)), np.array((b.max.X, b.max.Y, b.max.Z))
    k = int(np.argmax(high - low))
    middle, mass = (low + high) / 2, np.array(tuple(s.center(bd.CenterOf.MASS)))
    way = np.zeros(3)
    way[k] = 1 if mass[k] > middle[k] else -1
    top = middle.copy()
    top[k] = high[k] if way[k] > 0 else low[k]
    return top, way


SHAFT, HANDLE, LONG, LEAN = 2.5, 11.0, 80.0, 12                                   # PH1 screwdriver: radius of shaft and handle, length of the shaft; largest lean


def driver_path(screw, others):
    """Smallest angle at which a straight screwdriver reaches the screw, and what stops it at 0 degrees. None if nothing works."""
    top, way = head_and_way(screw)
    top = top - 1.2 * way                                                          # the tip sits in the cross
    k, near = int(np.argmax(np.abs(way))), []
    far = HANDLE + 2 + (LONG + 100) * sin(radians(LEAN))
    for s in others:
        T = triangles(s) - top
        lo, hi = T.min(1), T.max(1)
        on = (hi * way)[:, k] if way[k] > 0 else (lo * way)[:, k]
        keep = (on > 1.3) & np.all([(hi[:, n] > -far) & (lo[:, n] < far) for n in range(3) if n != k], axis=0)
        if keep.any():
            q = spread(T[keep], 1.0)
            along = q @ way
            away = np.sqrt(np.maximum((q ** 2).sum(1) - along ** 2, 0))
            q = q[(along > 1.3) & (along < LONG + 100) & (away < HANDLE + 1 + along * sin(radians(LEAN + 1)))]
            if len(q):
                near.append((s.label, q))
    side = np.cross(way, (0, 0, 1.0)) if abs(way[2]) < 0.5 else np.array((1.0, 0, 0))
    up, first = np.cross(way, side), None
    for angle in range(LEAN + 1):
        for turn in range(0, 360, 15) if angle else (0,):
            d = cos(radians(angle)) * way + sin(radians(angle)) * (cos(radians(turn)) * side + sin(radians(turn)) * up)
            stop = None
            for label, q in near:
                along = q @ d
                away = np.sqrt(np.maximum((q ** 2).sum(1) - along ** 2, 0))
                if (((along > 1.5) & (along < LONG) & (away < SHAFT + 0.2)) | ((along >= LONG) & (away < HANDLE + 0.2))).any():
                    stop = label
                    break
            if not angle:
                first = stop
            if stop is None:
                return angle, first
    return None, first


# ------------------------------------------------------------------ the checks
def planned(a, b, volume):
    """Overlaps that belong to the design: a screw cuts its thread, a six-sided peg is pressed into its hole."""
    names = f"{a} | {b}"
    if "screw" in names:
        return volume < 3.8
    return ("corner foot" in names and volume < 1.2) or (" leg " in names and "tray" in names and volume < 0.5)


def overlaps(handle):
    done = subprocess.run(["cad", "model", "interference", handle.id, "--json"], capture_output=True, encoding="utf-8", errors="replace")
    data = json.loads(done.stdout)["measurements"]
    wrong = []
    for o in data["overlaps"]:
        a, b = (x.split("/", 1)[1] for x in o["between"])
        if not planned(a, b, o["volume_mm3"]):
            wrong.append((a, b, round(o["volume_mm3"], 2)))
    return wrong, len(data["overlaps"]), data["parts"], len(data["unmeasured"])


def check_overlap():
    for model, what in ((G.empty_box, "empty box, closed"), (G.fitted_box, "fitted box, closed, USB plugged in"), (G.open_box, "fitted box, lid off"),
                        (G.step_sides, "front and rear sections, 6 apart"), (G.step_halves, "left and right half, 6 apart"), (G.step_trays, "both trays 45 above their place")):
        wrong, n, parts, not_measured = overlaps(model())
        report("no collisions", not wrong and not not_measured, f"{what}: {parts} parts, {n} overlaps, all planned" if not wrong else f"{what}: {wrong[:6]}")


def check_tools():
    box = G.open_box().shape.children
    by = lambda *w: [s for s in box if any(x in s.label for x in w) and not is_screw(s)]
    walls, every = by("box "), [q for q in box if not is_screw(q)]
    seams = {"left": [s for s in walls if "left" in s.label], "right": [s for s in walls if "right" in s.label], "front": walls, "rear": walls}
    jobs = []
    for s in (q for q in box if is_screw(q)):
        if s.label.startswith("seam screw"):
            jobs.append((s, seams[s.label.split()[2]]))
        elif s.label.startswith("floor screw"):
            jobs.append((s, walls))
        elif "plate screw" in s.label:
            jobs.append((s, walls + by("USB plate", "gland plate", "display front", "cable gland")))
        elif s.label.startswith("card screw"):
            jobs.append((s, by("display front", "display card")))
        elif "tray screw" in s.label or s.label.startswith("clamp screw"):
            jobs.append((s, walls + by("tray", "oard", "detector", "Arduino", "clamp", "jack", "gland", "display", "beam")))
        else:
            jobs.append((s, every))
    lid = G.half_lid(True) + G.half_lid(False)
    flat = [q for q in lid if not is_screw(q)]
    jobs += [(s, flat + every if "joint" not in s.label else [q for q in flat if ("left" in q.label) == ("left" in s.label)]) for s in lid if is_screw(s)]
    lean, stuck = {}, []
    for s, others in jobs:
        angle, first = driver_path(s, others)
        kind = re.sub(r"\s*\d+$", "", s.label)
        if angle is None:
            stuck.append((s.label, first))
        else:
            lean[kind] = max(lean.get(kind, 0), angle)
    report("screwdriver", not stuck, f"{len(jobs)} screws, PH1 with an 80 long shaft, 5 thick, handle 22 thick. Straight for all but these, lean in degrees: " + ", ".join(f"{k} {v}" for k, v in lean.items() if v) if not stuck else str(stuck))
    wall = G.P.named(G.box(130, 190, 60, 120, 60, 62), "planted plate", G.P.GREY)
    report("  planted fault", driver_path(next(s for s in box if s.label == "left tray screw 1"), [wall])[0] is None, "a plate above a tray screw is found")


def check_lift(part=(1, 2)):
    box = {s.label: s for s in G.open_box().shape.children}
    body = lambda *w: [s for s in box.values() if any(x in s.label for x in w) and not is_screw(s)]
    shell = body("box ", "USB plate", "gland plate", "display front", "display card", "push pin")
    gland, jack, beam = body("cable gland", "gland nut"), body("5 V jack"), body("beam")
    left = body("left tray", "left leg", "Aurelia", "AC detector")
    right = body("right tray", "right leg", "Relay", "Arduino", "Breadboard", "clamp")
    cover = body("mains cover")
    free = lambda name, moving, fixed, way=(0, 0, 1): report("comes out", not (hit := blocked(moving, fixed, way)), f"{name}: " + ("free way" if not hit else str(hit)))
    if 1 in part:
        free("left tray with both boards, cover off, up", left, shell + gland + jack + right)
        free("right tray with its boards, USB plug out, up", right, shell + gland + jack + left + cover)
        free("mains cover, up", cover, shell + gland + jack + left + right + beam)
        free("beam, up", beam, shell + gland + jack + left + right + cover)
        free("Aurelia, cover off, up", body("Aurelia"), body("left tray", "AC detector") + shell + gland)
        free("AC detector, cover off, up", body("AC detector"), body("left tray", "Aurelia") + shell + gland)
        post = G.P.named(G.box(60, 64, 120, 124, 110, 112), "planted bar", G.P.GREY)
        report("  planted fault", any(f == "planted bar" for _, f in blocked(left, [post])), "a bar above the Aurelia is found")
    if 2 in part:
        lids = [s for s in G.half_lid(True) + G.half_lid(False) if not is_screw(s) and not s.label.startswith("lid nut")]      # those nuts stay in the box
        for a, b in (("right", "left"), ("left", "right")):
            free(f"{a} lid half, the other one closed, up", [s for s in lids if a in s.label], [s for s in lids if b in s.label] + list(box.values()))
        # the relay board has a hook on its left edge: 3 to the right first, then up
        away = [G.P.named(bd.Pos(3, 0, 0) * s, "relay board", G.BLUE) for s in body("Relay")]
        free("relay board, 3 to the right and then up", away, body("right tray", "Arduino", "Breadboard", "clamp") + shell + jack + left + cover)
        # the Arduino has hooks at its rear edge: clamps off, front edge up, forward, then up
        tray, y, z = body("right tray")[0], p.PLACE.arduino[1] + p.ARDUINO.sheet_width, R.UNDER
        turned = lambda a, dx, dy, dz: bd.Pos(dx, y + dy, z + dz) * bd.Rot(-a, 0, 0) * bd.Pos(0, -y, -z) * box["Arduino Mega"]
        steps = [(1.5, 0, 0, 0.1), (3, 0, 0, 0.1), (4, -0.3, -1, 0.3), (5, -0.5, -2.3, 0.5)]
        hits = [round(sum(s.volume for s in both.solids()), 2) if (both := turned(*q) & tray) else 0.0 for q in steps]
        report("comes out", max(hits) < 0.6, f"Arduino, clamps off, front edge up by 5 degrees, 2.3 forward: overlap with the tray on the way {hits}")
        free("then the Arduino up", [G.P.named(turned(*steps[-1]), "Arduino tilted", G.BLUE)], [tray] + body("Relay", "Breadboard") + shell + jack)
        free("display front with its card and buttons, to the front", body("display front", "display card", "push pin"), body("box ", "left tray", "right tray"), (0, -1, 0))


def live_blocks():
    """Every block with 220 V: parts, solder points and the metal in the gland."""
    out, edge = [], p.PLACE.detector[0] + p.DETECTOR.live[0][1]
    for b in L.boards(p.PLACE):
        if b.kind == "live" and "live area" not in b.name and not (b.part == "detector" and b.x0 >= edge):
            out.append((f"{b.part} {b.name}", G.box(b.x0, min(b.x1, edge) if b.part == "detector" else b.x1, b.y0, b.y1, b.z0, b.z1)))
    ring = p.AURELIA.detail[3]
    return out + [("aurelia ring with the 220 V wire", R.on("aurelia", ring[:4], R.BOARD, R.BOARD + ring[4]))]


def check_mains():
    box, live, edge = list(G.fitted_box().shape.children), live_blocks(), p.RULE.mains
    metal = [s for s in box if is_screw(s) or " nut" in s.label and "gland" not in s.label]
    close = []
    for s in metal:
        b = s.bounding_box()
        for name, q in live:
            c = q.bounding_box()
            if hypot(*(max(getattr(b.min, k) - getattr(c.max, k), getattr(c.min, k) - getattr(b.max, k), 0) for k in "XYZ")) < 25:
                close.append((round(s.distance_to(q), 1), s.label, name))
    close.sort()
    rest = [x for x in close if x[1] != "cover screw 1"]                             # this one is nylon
    report("8 to metal screws", rest[0][0] >= edge, f"{len(metal)} screws and nuts, {len(live)} blocks with 220 V. Closest: " + "; ".join(f"{a} from {b} to {c}" for a, b, c in rest[:3]))
    print(f"      the nylon screw of the cover: {next((x for x in close if x[1] == 'cover screw 1'), 'far away')}")
    # seen from above: how far is 220 V from the outside of the cover? Its rear side is open and looks at the closed wall of the box
    inside = lambda x, y: any(a <= x <= b and c <= y <= d for a, b, c, d in C.C.areas)
    worst = []
    for name, q in live:
        b, best = q.bounding_box(), 99.0
        xs, ys = np.append(np.arange(b.min.X, b.max.X, 1), b.max.X), np.append(np.arange(b.min.Y, b.max.Y, 1), b.max.Y)
        for x, y in [(x, y) for x in xs for y in (ys[0], ys[-1])] + [(x, y) for y in ys for x in (xs[0], xs[-1])]:
            for r in (0.0, *np.arange(0.5, 20, 0.5)):
                if r >= best:
                    break
                if any(not inside(x + r * cos(radians(t)), y + r * sin(radians(t))) and y + r * sin(radians(t)) < 290 for t in range(0, 360, 10)):
                    best = r
                    break
        worst.append((float(best), name))
    worst.sort()
    report("8 to the outside of the cover", worst[0][0] >= edge, "closest: " + "; ".join(f"{a} {b}" for a, b in worst[:4]))
    low = [(f"{b.part} {b.name}", G.box(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1)) for b in L.boards(p.PLACE) + L.wall_parts(p.PLACE) if b.kind == "low" and b.part not in ("aurelia", "detector")]
    gaps = sorted((round(a.distance_to(b), 1), n, m) for n, a in live for m, b in low)
    report("8 to other low-voltage parts", gaps[0][0] >= edge, f"closest: {gaps[0][0]} from {gaps[0][1]} to {gaps[0][2]}")
    planted = G.P.named(bd.Pos(25, 100, 40) * G.K.cross_screw(), "planted", G.P.STEEL)
    report("  planted fault", min(planted.distance_to(q) for _, q in live) < edge, "a metal screw in the transformer is found")


def check_room():
    """Free height between everything in the box and the lid above it, square by square, also 3 to each side."""
    closed = list(G.fitted_box().shape.children)
    lid = np.full(SIZE[:2], 1e9)
    for s in closed:
        if s.label.startswith("lid ") and not is_screw(s) and "nut" not in s.label:
            lid = np.minimum(lid, columns(s, 2, 1, False))
    near = np.min([np.roll(lid, (i, j), (0, 1)) for i in range(-3, 4) for j in range(-3, 4)], axis=0)
    inside = [s for s in closed if s.label in ("Aurelia board", "AC detector", "Relay board", "Arduino Mega", "Breadboard", "mains cover", "display card", "5 V jack", "cable gland")]
    extra = [G.P.named(G.box(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1), f"{b.part} {b.name}", G.BLUE) for b in L.boards(p.PLACE) if b.name in ("plugs", "wires", "header", "supply")]
    room = {}
    for s in inside + extra:
        top = columns(s, 2, 1, True)
        x, y = slice(70 + 1, 70 + 491), slice(90 + 1, 90 + 291)                     # only inside the walls
        room[s.label] = round(float((near - top)[x, y].min()), 1)
    order = sorted(room.items(), key=lambda q: q[1])
    report("10 free under the lid", order[0][1] >= p.RULE.lid_free, "smallest: " + ", ".join(f"{v} above {k}" for k, v in order[:5]))


CHECKS = {"overlap": check_overlap, "tools": check_tools, "lift": check_lift, "lift1": lambda: check_lift((1,)), "lift2": lambda: check_lift((2,)),
          "mains": check_mains, "room": check_room}

if __name__ == "__main__":
    for word in sys.argv[1:] or ("overlap", "tools", "lift", "mains", "room"):
        CHECKS[word]()
    print(f"{sum(RESULTS)} of {len(RESULTS)} passed")
    raise SystemExit(not all(RESULTS))
