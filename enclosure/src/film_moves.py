# /// script
# dependencies = ["numpy", "manifold3d"]
# ///
"""Is every movement of the assembly film possible with the real parts? It follows film_plan.py, so it checks exactly what the film shows.

cad run enclosure/src/film_moves.py meshes           first, and after every change of the box: takes the real parts out of the 3D models (needs the CAD server)
cad run enclosure/src/film_moves.py [SCENE ...]      moves every part along its way in small steps and measures what it cuts into, and tries a
                                                     screwdriver on every screw with the parts that are there at that moment. Without a scene: all
cad run enclosure/src/film_moves.py planted          the same check on movements with a mistake: each one has to be found
cad run enclosure/src/film_moves.py links [1 3]      tries the wrong order for every link of the plan: a "must" has to fail, an "easier" has to work. 1 3: only the first of three parts
cad run enclosure/src/film_moves.py explode          the exploded view: does a part run through another one?
python enclosure/src/film_moves.py order             only the order: every part comes exactly where it is needed, nothing is used before it is there

Boards are blocks: flat sizes from the paper check, most heights from photos. The blocks of the AC detector are so rough that they cover its own
screw holes, so the screwdriver check takes the parts that the photos show on this board. The two cables bend, so they are not in this check.
"""
import copy
import hashlib
import json
import os
import sys
import tempfile
from math import cos, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

import film_plan as F

STEP, CLOSE, HIT = 2.0, 0.5, 0.5                                       # step on the way, step on the last 12 mm, smallest overlap in mm³ that counts
CACHE = Path(os.environ.get("FILM_CACHE", Path(tempfile.gettempdir()) / "hil_film"))
RESULTS = []


def report(name, good, text, key=None, **facts):
    """One line for us. With a key the result also goes into a file, with the fingerprint of the plan: film_book.py takes only results that fit the plan of today."""
    RESULTS.append(bool(good))
    print(f"{'PASS' if good else 'FAIL'}  {name}: {text}", flush=True)
    if key:
        (CACHE / "checks").mkdir(parents=True, exist_ok=True)
        (CACHE / "checks" / f"{key}.json").write_text(json.dumps({"plan": F.fingerprint(), "good": bool(good), "text": text, **facts}), encoding="utf-8")


# ------------------------------------------------------------------ the order, without CAD
def check_order():
    parts = json.loads(F.PARTS_FILE.read_text(encoding="utf-8"))
    moves, starts = {}, F.starts()
    for s in F.SCENES[4:]:
        for m in s.moves:
            moves[m.key] = (starts[s.key] + m.at, starts[s.key] + m.end(), m)
    placed = [n for _, _, m in moves.values() for n in m.parts]
    never = [n for n in F.EVERYTHING if n not in placed]
    report("every part has its step", never == ["box front left"] and set(F.EVERYTHING) == set(parts), f"{len(F.EVERYTHING)} parts and cables, {len(moves)} movements. Only the first part stands still: {never}")
    late = [(k, q) for k, (at, _, m) in moves.items() for q in m.needs if q not in moves or moves[q][1] > at + 1e-6]
    report("nothing comes too early", not late, f"{sum(len(m.needs) for _, _, m in moves.values())} links 'this first, then that'" if not late else str(late))
    poses, off = F.Poses(), []
    for s in F.SCENES[4:]:
        for n in s.shows:
            if not any(n in names for names, _ in s.hold) and np.abs(poses.pose(s, n, s.take) - np.eye(4)).max() > 1e-6:
                off.append((s.key, n))
    report("every part ends in its place", not off, f"{len(F.SCENES) - 4} assembly scenes" if not off else str(off[:5]))
    after = [(s.key, m.key) for s in F.SCENES for m in s.moves if m.end() > s.take + 1e-6]
    report("every movement ends inside its scene", not after, "all" if not after else str(after), "order", moves=len(moves), links=sum(len(m.needs) for _, _, m in moves.values()), all_good=all(RESULTS))


# ------------------------------------------------------------------ the real parts as meshes
def mesh_file():
    """The file with the meshes. Its name changes with every change of params.py or of a script that makes the box, so old meshes are never used."""
    here = Path(__file__).resolve().parent
    files = [here.parent / "params.py", F.PARTS_FILE, *sorted(q for q in here.glob("*.py") if not q.name.startswith(("film_", "guide_")))]
    return CACHE / f"meshes_{hashlib.sha256(b''.join(q.read_bytes() for q in files)).hexdigest()[:12]}.npz"


def write_meshes():
    """Points and corners of every part, closed and with the same volume as the 3D model."""
    out = {}
    for name, shape in solids().items():
        points, faces = closed(shape)
        out[f"{name}|points"], out[f"{name}|faces"] = points, faces
        b, mass = shape.bounding_box(), shape.center(bd_mass())
        out[f"{name}|facts"] = np.array([b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z, mass.X, mass.Y, mass.Z, shape.volume])
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(mesh_file(), **out)
    print(f"wrote {mesh_file()} with {len(out) // 3} parts")


def bd_mass():
    import build123d as bd
    return bd.CenterOf.MASS


def solids():
    """Every part of the fitted box, and the ten screws that go through the team's own holes."""
    import build123d as bd
    import box_together as T
    parts = json.loads(F.PARTS_FILE.read_text(encoding="utf-8"))
    out = {s.label: s for s in T.fitted_box().shape.children}
    for name, q in parts.items():
        if name.startswith("board screw"):
            s = out["clamp screw 1"]
            low = s.bounding_box().min
            out[name] = T.P.named(bd.Pos(*(a - b for a, b in zip(q["low"], (low.X, low.Y, low.Z)))) * s, name, T.P.STEEL)
    return {n: s for n, s in out.items() if n in parts}


def closed(shape):
    """The part as points and triangles, with one point where several faces meet."""
    points, corners = shape.tessellate(0.015, 0.15)
    points = np.array([(v.X, v.Y, v.Z) for v in points])
    _, first, same = np.unique(np.round(points, 4), axis=0, return_index=True, return_inverse=True)
    faces = same.reshape(-1)[np.array(corners)]
    return points[first], faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 2] != faces[:, 0])]


def body(name, points, faces, volume):
    """The part as a body that can be cut with others. Its volume has to be the one of the 3D model."""
    import manifold3d as M
    mesh = M.Mesh(points.astype(np.float32), faces.astype(np.uint32))
    mesh.merge()
    out = M.Manifold(mesh)
    if abs(out.volume() - volume) > max(0.01 * volume, 1.0):
        raise ValueError(f"{name}: the mesh has {out.volume():.1f} mm³, the model {volume:.1f}")
    return out


class Check:
    def __init__(self, wanted):
        data = np.load(mesh_file())
        names = [k[:-6] for k in data.files if k.endswith("|facts") and k[:-6] in wanted]
        self.facts = {n: data[f"{n}|facts"] for n in names}
        self.mesh = {n: (data[f"{n}|points"], data[f"{n}|faces"]) for n in names}
        self.body = {n: body(n, *self.mesh[n], self.facts[n][9]) for n in names}
        if "AC detector" in self.mesh:                                              # for the screwdriver: the parts that the photos show
            T = np.load(CACHE / "real_boards.npz")["AC detector"].astype(float)
            self.mesh["AC detector"] = T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3)
        self.poses = F.Poses()
        self.corners = {n: np.array([[x, y, z, 1] for x in (b[0], b[3]) for y in (b[1], b[4]) for z in (b[2], b[5])]) for n, b in ((n, m.bounding_box()) for n, m in self.body.items())}

    def room(self, name, pose):
        q = self.corners[name] @ pose[:3].T
        return q.min(0), q.max(0)

    def overlap(self, a, pa, b, pb):
        both = self.body[a].transform(pa[:3]) ^ self.body[b].transform(pb[:3])
        return both.volume(), both

    # what belongs to the design, or is done by the team with a drill
    def planned(self, a, b, volume, both, final=False):
        pair, names = {a, b}, f"{a} | {b}"
        screw = next((n for n in (a, b) if "screw" in n), None)
        if screw and screw.startswith("board screw"):
            board = {"aurelia": "Aurelia board", "detector": "AC detector", "relay": "Relay board"}[screw.split()[2]]
            return bool(pair & {board, "left tray", "right tray"}), "holes that the team drills"
        if screw:
            return volume < 3.8, "the screw cuts its thread"
        if pair == {"cable gland", "gland nut"}:
            return volume < 2.0, "the nut runs on its thread"
        if "corner foot" in names or " leg " in names:
            return volume < 1.2, "pressed in"
        if pair == {"Breadboard", "right tray"}:
            box = both.bounding_box()
            y0, y1 = self.corners["Breadboard"][:, 1].min(), self.corners["Breadboard"][:, 1].max()
            return y0 - 0.05 <= box[1] and box[4] <= y1 + 0.05 and all(min(q[4] - y0, y1 - q[1]) < 1.1 for q in (m.bounding_box() for m in both.decompose())), "the springs bend by 1.0"
        return False, ""

    def hits(self, scene, t, moving):
        """What the moving parts cut into at this moment."""
        P, out = self.poses, {}
        there = [n for n in scene.shows if n in self.body and P.there(scene, n, t) >= 1]
        pose = {n: P.pose(scene, n, t) for n in there}
        room = {n: self.room(n, pose[n]) for n in there}
        group = [n for n in moving if n in pose]
        rigid = {n: np.round(pose[n], 5).tobytes() for n in there}
        for a in group:
            for b in there:
                if b == a or (b in group and (rigid[a] == rigid[b] or b < a)):
                    continue
                if (room[a][0] < room[b][1] - 1e-3).all() and (room[b][0] < room[a][1] - 1e-3).all():
                    v, both = self.overlap(a, pose[a], b, pose[b])
                    if v > HIT:
                        good, why = self.planned(a, b, v, both)
                        out[a, b] = (round(v, 1), good, why)
        return out

    def times(self, scene, move, names):
        """Moments of a movement, close enough to each other. names: the parts that move together."""
        P, n = self.poses, names[0]
        i = move.parts.index(n)
        a = move.at + i * move.gap
        t = np.linspace(a, a + move.take, 1500)
        far = np.array([P.room_far(move, n, q) for q in t])
        out, last = [a], None
        for q, d in zip(t, far):
            if last is None or np.abs(d - last).max() >= (CLOSE if np.abs(d).max() < 12 else STEP):
                out.append(q)
                last = d
        return out + [a + move.take]


def far_away(self, move, name, t):
    """How far the corners of a part are from their places in this movement: a number that changes with every shift and turn."""
    m = self.step(copy.replace(move, turns=0) if hasattr(copy, "replace") else move, name, t)
    q = self.parts[name]
    low, high = np.array(q["low"]), np.array(q["high"])
    pts = np.array([[x, y, z, 1] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])])
    return ((pts @ m.T) - pts)[:, :3].reshape(-1)


F.Poses.room_far = far_away


def check_scene(check, scene, quiet=False):
    """All movements of one scene. The parts that wait somewhere are checked once at the start and whenever new ones appear."""
    bad, fine, looks = {}, {}, 0
    for t in sorted({0.0, *(m.appear + 0.3 for m in scene.moves if m.appear is not None)}):
        for pair, (v, good, why) in check.hits(scene, t, scene.shows).items():
            (fine if good else bad)[pair] = (v, why or f"waiting, at {t:.1f} s")
    for move in scene.moves:
        groups = [[n] for n in move.parts] if move.gap else [move.parts]
        for names in groups:
            names = [n for n in names if n in check.body and n in scene.shows]
            if not names:
                continue
            for t in check.times(scene, move, names):
                looks += 1
                for pair, (v, good, why) in check.hits(scene, t, names).items():
                    where = fine if good else bad
                    if v > where.get(pair, (0, ""))[0]:
                        where[pair] = (v, why or f"{move.key}, at {t:.2f} s")
    if not quiet:
        kinds = {}
        for (a, b), (v, why) in fine.items():
            kinds[why] = max(kinds.get(why, 0), v)
        report(f"free way, scene '{scene.key}'", not bad, f"{len(scene.moves)} movements, {looks} moments" + (", planned contact: " + ", ".join(f"{k} (up to {v} mm³)" for k, v in kinds.items()) if kinds else "") if not bad else str(dict(list(bad.items())[:8])), f"way {scene.key}", moves=len(scene.moves), looks=looks)
    return bad


SHAFT, HANDLE, LONG, LEAN = 2.5, 11.0, 80.0, 12                                   # the same PH1 screwdriver as in box_check.py: radius of shaft and handle, length of the shaft, largest lean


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


def driver_path(check, screw, others):
    """The smallest lean at which a straight screwdriver reaches the screw, and what stops it when it is straight. As in box_check.py, on the meshes."""
    return driver_way(check, screw, others)[:2]


def driver_way(check, screw, others):
    """Like driver_path, and where the handle points to."""
    low, high, mass = np.split(check.facts[screw][:9], 3)
    k, way, top = int(np.argmax(high - low)), np.zeros(3), (low + high) / 2
    way[k] = 1 if mass[k] > top[k] else -1
    top[k] = high[k] if way[k] > 0 else low[k]
    top = top - 1.2 * way                                                          # the tip sits in the cross
    near, far = [], HANDLE + 2 + (LONG + 100) * sin(radians(LEAN))
    for name in others:
        points, faces = check.mesh[name]
        T = points[faces] - top
        lo, hi = T.min(1), T.max(1)
        on = (hi * way)[:, k] if way[k] > 0 else (lo * way)[:, k]
        keep = (on > 1.3) & np.all([(hi[:, n] > -far) & (lo[:, n] < far) for n in range(3) if n != k], axis=0)
        if keep.any():
            q = spread(T[keep], 1.0)
            along = q @ way
            away = np.sqrt(np.maximum((q ** 2).sum(1) - along ** 2, 0))
            q = q[(along > 1.3) & (along < LONG + 100) & (away < HANDLE + 1 + along * sin(radians(LEAN + 1)))]
            if len(q):
                near.append((name, q))
    side = np.cross(way, (0, 0, 1.0)) if abs(way[2]) < 0.5 else np.array((1.0, 0, 0))
    up, first = np.cross(way, side), None
    for angle in range(LEAN + 1):
        for turn in range(0, 360, 15) if angle else (0,):
            d = cos(radians(angle)) * way + sin(radians(angle)) * (cos(radians(turn)) * side + sin(radians(turn)) * up)
            stop = None
            for name, q in near:
                along = q @ d
                away = np.sqrt(np.maximum((q ** 2).sum(1) - along ** 2, 0))
                if (((along > 1.5) & (along < LONG) & (away < SHAFT + 0.2)) | ((along >= LONG) & (away < HANDLE + 0.2))).any():
                    stop = name
                    break
            if not angle:
                first = stop
            if stop is None:
                return angle, first, d
    return None, first, None


def check_tools(check, scene):
    """A screwdriver for every screw, at the moment when the screw is turned in. Only parts that already sit in the same unit can be in the way."""
    P, stuck, lean, count = check.poses, [], {}, 0
    for move in scene.moves:
        if "screw" not in move.parts[0]:
            continue
        for n in move.parts:
            if n not in scene.shows:
                continue
            t, mine = move.end(), None
            mine = P.pose(scene, n, t)
            others = [q for q in scene.shows if q in check.body and q != n and "screw" not in q and " nut" not in q and np.abs(P.pose(scene, q, t) - mine).max() < 1e-6]
            angle, first = driver_path(check, n, others)
            count += 1
            if angle is None:
                stuck.append((n, first))
            elif angle:
                lean[move.key] = max(lean.get(move.key, 0), angle)
    if count:
        report(f"screwdriver, scene '{scene.key}'", not stuck, f"{count} screws" + (", it leans a little: " + ", ".join(f"{k} {v}°" for k, v in lean.items()) if lean else ", straight") if not stuck else str(stuck), f"tool {scene.key}", screws=count, lean=max(lean.values(), default=0))


def other_sections():
    """Scene 'joint' shows one of the four wall sections. The same hand movements at the three others."""
    scene = next(s for s in F.SCENES if s.key == "joint")
    for name, parts in {"rear left": F.REAR_LEFT, "front right": F.FRONT_RIGHT, "rear right": F.REAR_RIGHT}.items():
        q = copy.copy(scene)
        q.key, q.shows = f"joint, section {name}", parts
        q.moves = [copy.copy(m) for m in scene.moves if any(n in parts for n in m.parts)]
        for m in q.moves:
            m.parts = [n for n in m.parts if n in parts]
        yield q


def planted():
    """Movements with a mistake. Every one has to be found, and at the two parts that really hit each other."""
    by = {s.key: s for s in F.SCENES}

    def wrong(scene, key, **change):
        s = copy.deepcopy(by[scene])
        for m in s.moves:
            if m.key == key:
                for k, v in change.items():
                    setattr(m, k, v)
        s.moves = [m for m in s.moves if m.key == key]
        return s
    cases = {
        "relay board straight down, without the 3 mm to the right": (wrong("relays", "relay board", way=[(0, 0, 60)]), {"Relay board", "right tray"}),
        "Arduino straight down, not tilted": (wrong("arduino", "arduino", way=[(0, 0, 60)], appear=None), {"Arduino Mega", "right tray"}),
        "nuts from the wrong side of the post": (wrong("joint", "nuts", way=[(34, 0, 0)]), {"seam nut front 1", "box front left"}),
        "left tray from the front, through the wall": (wrong("trays in", "left in", way=[(0, -190, 0)]), {"left tray", "box front left"}),
        "display unit from inside": (wrong("display", "display in", way=[(0, 90, 0)]), {"display front", "box front left"}),
    }
    late = copy.deepcopy(by["trays in"])
    late.shows = [n for n in late.shows if "tray screw" not in n] + ["mains cover"]
    late.moves = [m for m in late.moves if m.key == "left in"]
    cases["left tray while the red cover is already there"] = late, {"Aurelia board", "mains cover"}
    check = Check({n for s, _ in cases.values() for n in s.shows} | {"mains cover", *F.TRAY_SCREWS["left"]})
    for words, (scene, pair) in cases.items():
        bad = {frozenset(k): v for k, v in check_scene(check, scene, quiet=True).items()}
        report("planted mistake found", frozenset(pair) in bad, f"{words}: " + (f"{' and '.join(sorted(pair))}, {bad[frozenset(pair)][0]} mm³, {bad[frozenset(pair)][1]}" if frozenset(pair) in bad else f"NOT FOUND, only {list(bad)[:3]}"))
    stuck = [n for n in F.TRAY_SCREWS["left"] if driver_path(check, n, ["mains cover"])[0] is None]
    free = [n for n in F.TRAY_SCREWS["left"] if driver_path(check, n, [])[0] == 0]
    report("planted mistake found", stuck and len(free) == 3, f"tray screws after the red cover: the screwdriver can't reach {', '.join(stuck)}", "planted", found=sum(RESULTS) + bool(stuck and len(free) == 3), of=len(RESULTS) + 1, what=[*cases, "tray screws after the red cover"])


def check_links(part=1, of=1):
    """A before B: now B is done, and A still has to get in. What can't be there without A is taken away. Parts that belong inside the walls come
    from above, straight down or from the side where there is room. Blocked parts or a blocked screwdriver: a must."""
    check, P = Check(set(F.PIECES)), F.Poses()
    where = {m.key: (s, m) for s in F.SCENES[4:] for m in s.moves}
    found, wrong, skipped, holds = {"!": [], "~": []}, [], [], 0

    def later(key):
        """Everything that can't be there when this step is missing."""
        out, new = set(), {key}
        while new:
            out |= new
            new = {k for k, (_, m) in where.items() if k not in out and any(q in out and F.why(w)[0] != "~" for q, w in m.needs.items())}
        return out

    def blocked(name, a, there, room, from_above):
        """What is in the way, or None if one of the ways is free."""
        first, stop = [w if isinstance(w, F.At) else F.At(w) for w in a.way][0], None
        for x, y in [(0, 0), (50, 0), (-50, 0), (0, 50), (0, -50), (50, 50), (-50, 50), (50, -50), (-50, -50)] if from_above else [(0, 0)]:
            one = copy.copy(a)
            one.parts, one.gap, one.at, one.turns, one.take = [name], 0, 0, 0, 1.0
            aside = F.At(tuple(np.add(first.by, (x, y, 0))), first.turn, first.about)
            one.way = ([F.At(tuple(np.add(aside.by, (0, 0, 150))), first.turn, first.about), aside] if from_above else []) + list(a.way)[0 if x or y or not from_above else 1:]
            hit = None
            for t in np.linspace(0, 1, 220 if from_above else 120):
                m = P.step(one, name, t)
                lo, hi = check.room(name, m)
                for other in there:
                    if (lo < room[other][1] - 1e-3).all() and (room[other][0] < hi - 1e-3).all():
                        v, both = check.overlap(name, m, other, np.eye(4))
                        if v > HIT and not check.planned(name, other, v, both)[0]:
                            hit = f"{name} hits {other}"
                            break
                if hit:
                    break
            if not hit:
                return None
            stop = stop or hit
        return stop
    for late, (scene, b) in list(where.items())[part - 1::of]:
        for early, text in b.needs.items():
            sign, _ = F.why(text)
            a = where[early][1]
            if sign == "=":
                holds += 1
                continue
            if not set(a.parts) & set(check.body):
                skipped.append(f"{early} before {late}")
                continue
            home = P.pose(scene, b.parts[0], b.end())
            away = {n for k in later(early) - {late} for n in where[k][1].parts if n not in b.parts and len(where[k][1].parts) < 40} | set(a.parts)
            there = [n for n in scene.shows if n in check.body and n not in away and np.abs(P.pose(scene, n, b.end()) - home).max() < 1e-6]
            room, stop = {n: check.room(n, np.eye(4)) for n in there}, None
            walls = set(F.SIDES) <= {n[4:] for n in there if n.startswith("box ")}
            for name in (n for n in a.parts if n in check.body):
                first = [w if isinstance(w, F.At) else F.At(w) for w in a.way][0]
                low, high = check.room(name, F.matrix(first, P.middle([name] if a.gap else a.parts)))
                stop = blocked(name, a, there, room, walls and (low > (-4, -4, -3)).all() and (high < (496, 296, 94)).all())
                if not stop and "screw" in name and driver_path(check, name, [n for n in there if "screw" not in n and " nut" not in n])[0] is None:
                    stop = f"no screwdriver reaches {name}"
                if stop:
                    break
            found[sign].append(f"{early} before {late}" + (f" ({stop})" if stop else ""))
            if (stop is None) == (sign == "!"):
                wrong.append(f"{early} before {late} is marked {F.KINDS[sign][0]}, but " + (stop or "the other way round works"))
    report("must is a must", not wrong, f"{len(found['!'])} links fail the other way round, {len(found['~'])} are only easier, {holds} hold something. Not tested: {', '.join(skipped) or 'none'} (a cable bends)" if not wrong else "; ".join(wrong), f"links {part} of {of}", must=found["!"], easier=found["~"], holds=holds, skipped=skipped)
    for q in found["!"]:
        print("      ", q)


def check_explode():
    """The exploded view is not a step of the work, but parts that run through each other would look wrong."""
    scene = next(s for s in F.SCENES if s.key == "explode")
    check, bad = Check(set(scene.shows)), {}
    move = scene.moves[0]
    hooks = ({"Relay board", "right tray"}, {"Arduino Mega", "right tray"})              # in this diagram they go straight up. Scenes 11 and 12 show the real way
    for t in np.linspace(move.at, move.end(), 46):
        for pair, (v, good, _) in check.hits(scene, t, scene.shows).items():
            if not good and set(pair) not in hooks and v > bad.get(pair, (0, 0))[0]:
                bad[pair] = v, round(float(t), 2)
    report("exploded view", not bad, "no part runs through another one, 46 moments. Left out: relay board and Arduino with their hooks" if not bad else f"{len(bad)} pairs: {sorted(((v, *k, t) for k, (v, t) in bad.items()), reverse=True)[:14]}", "explode")


if __name__ == "__main__":
    words = sys.argv[1:]
    if words == ["meshes"]:
        write_meshes()
        raise SystemExit
    if words == ["order"] or not words:
        check_order()
    if words == ["planted"]:
        planted()
    elif words == ["explode"]:
        check_explode()
    elif words[:1] == ["links"]:
        check_links(*(int(w) for w in words[1:]))
    elif words != ["order"]:
        todo = [s for s in F.SCENES[4:] if s.moves and (not words or s.key in words)]
        todo += other_sections() if not words or "joint" in words else []
        check = Check({n for s in todo for n in s.shows})
        for s in todo:
            check_scene(check, s)
            check_tools(check, s)
    print(f"{sum(RESULTS)} of {len(RESULTS)} passed")
    raise SystemExit(not all(RESULTS))
