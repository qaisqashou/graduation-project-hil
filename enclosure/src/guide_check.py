# /// script
# dependencies = ["numpy", "manifold3d"]
# ///
"""Is the order of the assembly guide possible for two real hands? It uses the checks of the film (film_moves.py) on the steps of guide_plan.py, and adds what a person needs.

cad run enclosure/src/guide_check.py moves [STEP ...]   every part along its way, and a screwdriver on every screw. Writes the direction of the screwdriver for the app
cad run enclosure/src/guide_check.py links [1 3]        the wrong order for every link: a "must" has to fail, an "easier" has to work. 1 3: only the first of three parts
cad run enclosure/src/guide_check.py planted            steps with a mistake: each one has to be found
cad run enclosure/src/guide_check.py reach              room for plugs, fingers and spanner at the moment when they are needed
python enclosure/src/guide_check.py order               every part comes once, and nothing is used before it is there
python enclosure/src/guide_check.py wires               the wire lists against docs/aurelia-hil/20_current_wiring_map.md

The results go to FILM_CACHE/guide, with the fingerprint of the plan. guide_build.py shows only results that fit the plan of today.
"""
import copy
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

import guide_plan as G                                                    # first: it puts the steps of the guide into film_plan.py
import film_moves as M
import film_plan as F

p = G.p
ROOT = Path(__file__).resolve().parents[2]
RESULTS = M.RESULTS
KEEP = M.CACHE / "guide"


def report(name, good, text, key=None, **facts):
    RESULTS.append(bool(good))
    print(f"{'PASS' if good else 'FAIL'}  {name}: {text}", flush=True)
    if key:
        KEEP.mkdir(parents=True, exist_ok=True)
        (KEEP / f"{key}.json").write_text(json.dumps({"plan": F.fingerprint(), "name": name, "good": bool(good), "text": text, **facts}), encoding="utf-8")


M.report = report


# ------------------------------------------------------------------ the order, without CAD
def check_order():
    G.check_lists()
    starts, moves, doubled = F.starts(), {}, []
    for s in G.SCENES:
        for m in s.moves:
            doubled += [m.key] if m.key in moves else []
            moves[m.key] = (starts[s.key] + m.at, starts[s.key] + m.end(), m)
    late = [(k, q) for k, (at, _, m) in moves.items() for q in m.needs if q not in moves or moves[q][1] > at + 1e-6]
    links = sum(len(m.needs) for _, _, m in moves.values())
    report("nothing comes too early", not late and not doubled, f"{links} links 'this first, then that'" if not late else str(late))
    poses, off = F.Poses(), []
    for s in G.SCENES:
        gone = {n for m in s.moves if m.out for n in m.parts}
        for n in s.shows:
            if n not in gone and not any(n in names for names, _ in s.hold) and np.abs(poses.pose(s, n, s.take) - np.eye(4)).max() > 1e-6:
                off.append((s.key, n))
    report("every part ends in its place", not off, f"{len(G.SCENES)} steps" if not off else str(off[:5]))
    missing, have = [], set(G.S_BOX)                                      # a part that a step shows is there already, comes in this step, or is the one that the others go onto
    for s, q in zip(G.STEPS, G.SCENES):
        new = {n for m in q.moves if not m.out for n in m.parts}
        if s.key not in ("photos", "drill"):                              # there the boards are not in the box yet
            missing += [(s.key, n) for n in q.shows if n not in have | new and n not in G.BASE.get(s.key, [])]
            have |= new | set(q.shows)
    report("every step shows only what is there", not missing, f"{len(have)} parts and cables at the end" if not missing else str(missing[:6]))
    used = [n for q, s in zip(G.SCENES, G.STEPS) for m in q.moves if not m.out and s.key not in ("drill", "laptop") for n in m.parts if "screw" in n]
    first = {}
    for q in G.SCENES:
        for m in q.moves:
            for n in m.parts:
                if m.turns and "screw" in n:
                    first.setdefault(n, []).append(q.key)
    twice = [n for n, k in first.items() if len(k) != 1]
    report("every screw is turned in once", not twice and set(first) == set(G.ORDER_S), f"{len(first)} screws: {sum(n in F.NYLON for n in first)} of them nylon", "order", moves=len(moves), links=links, screws=len(first), steps=len(G.STEPS))
    order = [n for q in G.SCENES for m in q.moves if m.turns for n in m.parts if "screw" in n]
    report("screw numbers follow the order of use", order == G.ORDER_S, "S01 to S76" if order == G.ORDER_S else str([(a, b) for a, b in zip(order, G.ORDER_S) if a != b][:4]))


# ------------------------------------------------------------------ ways and screwdriver
def check_moves(only):
    todo = [s for s in G.SCENES if s.moves and (not only or s.key in only)]
    check = M.Check({n for s in todo for n in s.shows})
    ways = {}
    for s in todo:
        M.check_scene(check, s)
        M.check_tools(check, s)
        for m in s.moves:
            if "screw" in m.parts[0] and m.turns:
                for n in m.parts:
                    t = m.end()
                    mine = check.poses.pose(s, n, t)
                    others = [q for q in s.shows if q in check.body and q != n and "screw" not in q and " nut" not in q and np.abs(check.poses.pose(s, q, t) - mine).max() < 1e-6]
                    angle, _, d = M.driver_way(check, n, others)
                    low, high, mass = np.split(check.facts[n][:9], 3)
                    k, top = int(np.argmax(high - low)), (low + high) / 2
                    top[k] = high[k] if mass[k] > top[k] else low[k]
                    ways[n] = {"lean": angle, "way": [round(float(v), 4) for v in d] if d is not None else None, "top": [round(float(v), 3) for v in top]}
    KEEP.mkdir(parents=True, exist_ok=True)
    for s in todo:
        mine = {n: ways[n] for m in s.moves for n in m.parts if n in ways}
        if mine:
            (KEEP / f"driver {s.key}.json").write_text(json.dumps({"plan": F.fingerprint(), "ways": mine}), encoding="utf-8")


# ------------------------------------------------------------------ mistakes that have to be found
def planted():
    by = {s.key: s for s in G.SCENES}

    def wrong(scene, key, **change):
        s = copy.deepcopy(by[scene])
        s.moves = [m for m in s.moves if m.key == key]
        for k, v in change.items():
            setattr(s.moves[0], k, v)
        return s
    late = copy.deepcopy(by["left in"])
    late.shows = [n for n in late.shows if "tray screw" not in n] + ["mains cover"]
    late.moves = [m for m in late.moves if m.key == "left in"]
    cases = {
        "relay board straight down, without the 3 mm to the right": (wrong("relay", "relay board", way=[(0, 0, 60)]), {"Relay board", "right tray"}),
        "Arduino straight down, not tilted": (wrong("arduino", "arduino", way=[(0, 0, 60)]), {"Arduino Mega", "right tray"}),
        "nuts from the wrong side of the post": (wrong("joint", "nuts", way=[(34, 0, 0)]), {"seam nut front 1", "box front left"}),
        "left tray from the front, through the wall": (wrong("left in", "left in", way=[(0, -190, 0)]), {"left tray", "box front left"}),
        "display unit from inside": (wrong("display in", "display in", way=[(0, 90, 0)]), {"display front", "box front left"}),
        "left tray while the red cover is already there": (late, {"Aurelia board", "mains cover"}),
    }
    check = M.Check({n for s, _ in cases.values() for n in s.shows} | {"mains cover", *F.TRAY_SCREWS["left"]})
    for words, (scene, pair) in cases.items():
        bad = {frozenset(k): v for k, v in M.check_scene(check, scene, quiet=True).items()}
        report("planted mistake found", frozenset(pair) in bad, f"{words}: " + (f"{bad[frozenset(pair)][0]} mm³" if frozenset(pair) in bad else f"NOT FOUND, only {list(bad)[:3]}"))
    stuck = [n for n in F.TRAY_SCREWS["left"] if M.driver_path(check, n, ["mains cover"])[0] is None]
    free = [n for n in F.TRAY_SCREWS["left"] if M.driver_path(check, n, [])[0] == 0]
    good = bool(stuck) and len(free) == 3
    report("planted mistake found", good, f"tray screws after the red cover: the screwdriver can't reach {', '.join(stuck)}", "planted", found=sum(RESULTS) + good, of=len(RESULTS) + 1)


# ------------------------------------------------------------------ room for plugs, fingers and the spanner
def box_body(low, high):
    import manifold3d as Q
    return Q.Manifold.cube([float(b - a) for a, b in zip(low, high)]).translate([float(v) for v in low])


def reach():
    """For every plug of a step: how high is the free room above it, and how wide is the free room around it? Board blocks are the ones of the paper check; their heights are estimates from photos."""
    check, out = M.Check(set(F.PIECES)), {}
    where = {s.key: s for s in G.SCENES}

    def room(zone, names, own):
        """Free height straight above the plug, and the free width on each side for a finger: the part of the side that is higher than the plug and keeps a finger away."""
        x0, y0, z0, x1, y1, z1 = G.ZONES[zone][1]
        others = [n for n in names if n in check.body and n != own and "screw" not in n]
        def free(low, high):
            b = box_body(low, high)
            lo, hi = np.array(low), np.array(high)
            return [n for n in others if (check.corners[n][:, :3].min(0) < hi - 1e-3).all() and (lo + 1e-3 < check.corners[n][:, :3].max(0)).all() and (b ^ check.body[n]).volume() > 0.5]
        height, stop = 400.0, ""
        for h in np.arange(1, 130, 1.0):
            hit = free((x0, y0, z1 + 0.5), (x1, y1, z1 + 0.5 + h))
            if hit:
                height, stop = h - 1, hit[0]
                break
        side = {}
        for word, (i, sign) in {"left": (0, -1), "right": (0, 1), "front": (1, -1), "rear": (1, 1)}.items():
            side[word] = (99.0, "")
            for w in np.arange(0.5, 40, 0.5):
                low, high = [x0, y0, z1 - 2.0], [x1, y1, z1 + 14.0]
                if sign < 0:
                    high[i], low[i] = low[i], low[i] - w
                else:
                    low[i], high[i] = high[i], high[i] + w
                hit = free(low, high)
                if hit:
                    side[word] = (float(w - 0.5), hit[0])
                    break
        return height, stop, side
    for s in G.STEPS:
        for d in s.do:
            if d.kind != "wire":
                continue
            for z in d.blue:
                if z in G.ZONES and not z.startswith("clip ") and z != "jack place" and not z.startswith("card "):
                    names = [n for n in where[s.key].shows if F.Poses().there(where[s.key], n, d.end) >= 1]
                    h, stop, side = room(z, names, G.ZONES[z][0])
                    out[f"{s.key} | {z}"] = {"step": s.key, "zone": z, "up": None if h >= 400 else h, "stop": stop, "side": {k: v for k, v in side.items() if v[0] < 40}}
                    near = {k: v for k, v in side.items() if v[0] < 18}
                    print(f"  {s.key:13s} {z:20s} above: {'free' if h >= 400 else f'{h:.0f} mm, then {stop}'}   beside: " + (", ".join(f"{k} {v[0]:.1f} ({v[1]})" for k, v in near.items()) or "free"))
    # the same plugs when the red cover, the beam and the lid are there
    later = {}
    for z in ("power input", "outputs", "detector screws", "detector pins", "inputs", "btn20", "small header", "relay pins", "relay supply", "arduino front pins", "arduino left pins"):
        for k in ("cover", "beam", "close"):
            h, stop, _ = room(z, where[k].shows, G.ZONES[z][0])
            if h < 60:
                later[z] = (k, h, stop)
                break
    print("  blocked later:", {k: v for k, v in later.items()})
    never = [k for k, v in out.items() if v["up"] is not None and v["up"] < 40]
    report("every plug is free from above in its step", not never, f"{len(out)} plugs, at least 40 mm free above each of them" if not never else str({k: (out[k]['up'], out[k]['stop']) for k in never}), "plugs", plugs=out, later=later)

    # the nut of the gland: is there room for a spanner when the plate is on the wall?
    nut, wall = check.corners["gland nut"][:, :3], check.corners["box rear left"][:, :3]
    inside = float(p.BOX.depth - p.BOX.wall - nut[:, 1].min()) if hasattr(p.BOX, "depth") else 292 - float(nut[:, 1].min())
    report("gland nut first", inside < 4, f"on the wall only {inside:.0f} of the {nut[:, 1].max() - nut[:, 1].min():.0f} mm of the nut stand out into the box: a spanner can't hold it. On the table it is free on all sides", "gland", inside=inside)

    # fingers beside the trays when they go down
    def gap(names, tray, axis, sign, at, part=None):
        """Free width beside a tray at a height where fingers hold it. part: from where to where along the edge; without it the middle half."""
        low, high = check.corners[tray][:, :3].min(0), check.corners[tray][:, :3].max(0)
        other = 1 - axis
        for w in np.arange(1, 80, 1.0):
            a, b = low.copy(), high.copy()
            mid, half = (low[other] + high[other]) / 2, (high[other] - low[other]) / 4
            a[other], b[other], a[2], b[2] = *(part or (mid - half, mid + half)), *at
            if sign < 0:
                a[axis], b[axis] = low[axis] - w, low[axis]
            else:
                a[axis], b[axis] = high[axis], high[axis] + w
            q = box_body(a, b)
            hit = [n for n in names if n in check.body and (q ^ check.body[n]).volume() > 0.5]
            if hit:
                return float(w - 1), hit[0]
        return 80.0, ""
    left = [n for n in where["left in"].shows if n not in G.LEFT2 + F.TRAY_SCREWS["left"]]
    right = [n for n in where["right in"].shows if n not in G.RIGHT3 + F.TRAY_SCREWS["right"]]
    card = check.corners["display front"][:, :3]
    hands = {"left tray, front edge left of the display": gap(left, "left tray", 1, -1, (14, 60), (check.corners["left tray"][:, 0].min() + 2, card[:, 0].min() - 2)),
             "left tray, front edge right of the display": gap(left, "left tray", 1, -1, (14, 60), (card[:, 0].max() + 2, check.corners["left tray"][:, 0].max() - 2)), "left tray, front edge behind the display": gap(left, "left tray", 1, -1, (14, 60)), "left tray, right edge": gap(left, "left tray", 0, 1, (14, 60)),
             "right tray, rear edge": gap(right, "right tray", 1, 1, (14, 60)), "right tray, left edge": gap(right, "right tray", 0, -1, (14, 60))}
    report("room for fingers at the trays", all(v[0] >= 18 for v in hands.values()), ", ".join(f"{k} {v[0]:.0f} mm" + (f" (then {v[1]})" if v[1] else "") for k, v in hands.items()), "hands", hands=hands)

    # the lid: nothing below it is higher
    lid = [n for n in G.LID_PARTS if n.startswith("lid ") and "nut" not in n and "screw" not in n]
    under = [n for n in G.WITH_BEAM if n in check.body and "screw" not in n and "nut" not in n and not n.startswith(("box ", "pin ")) and n != "beam"]
    gaps = {}
    for n in under:
        for v in np.arange(0.5, 60, 0.5):
            up = check.body[n].translate([0, 0, float(v)])
            if any((up ^ check.body[q]).volume() > 0.5 for q in lid + ["beam"] if (check.corners[q][:, 0].min() < check.corners[n][:, 0].max() and check.corners[q][:, 0].max() > check.corners[n][:, 0].min() and check.corners[q][:, 1].min() < check.corners[n][:, 1].max() and check.corners[q][:, 1].max() > check.corners[n][:, 1].min())):
                gaps[n] = float(v - 0.5)
                break
    low = sorted(gaps.items(), key=lambda q: q[1])[:6]
    report("the lid closes", low[0][1] >= 3, "free height below lid and beam: " + ", ".join(f"{k} {v:.1f} mm" for k, v in low), "lid", gaps=gaps)

    # the two flat cables behind the display card, when the left tray is in the box
    deep = {}
    for z in ("card right pins", "card left pins"):
        x0, y0, z0, x1, y1, z1 = G.ZONES[z][1]
        others = [n for n in where["left in"].shows if n in check.body and n != "display card" and "screw" not in n]
        for v in np.arange(1, 120, 1.0):
            b = box_body((x0, y0 + 0.5, z0), (x1, y0 + 0.5 + v, z1))
            hit = [n for n in others if (b ^ check.body[n]).volume() > 0.5]
            if hit:
                deep[z] = (float(v - 1), hit[0])
                break
        else:
            deep[z] = (119.0, "")
    report("room for the flat cables behind the display", all(v[0] >= 25 for v in deep.values()), ", ".join(f"{k}: {v[0]:.0f} mm behind the card (then {v[1]})" for k, v in deep.items()), "flat", deep=deep)

    # the USB plug in the closed wall
    plug, plate = check.corners["USB plug"][:, :3], "USB plate"
    grow = []
    for v in np.arange(0.25, 4, 0.25):
        b = box_body(plug.min(0) - (0, v, v), plug.max(0) + (0, v, v))
        if (b ^ check.body[plate]).volume() > 0.5:
            grow.append(v - 0.25)
            break
    sticks = float(plug[:, 0].max() - check.corners[plate][:, 0].max())
    report("the USB plug goes in from outside", bool(grow) and grow[0] >= 0.5 and sticks > 15, f"{grow[0]:.2f} mm free around the plug in the plate, and {sticks:.0f} mm of it stay outside to hold it", "usb", around=grow[0], outside=sticks)


# ------------------------------------------------------------------ wire lists
def wires():
    """Every line of the three lists has to stand in the wiring map."""
    text = (ROOT / "docs/aurelia-hil/20_current_wiring_map.md").read_text(encoding="utf-8")
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in text.splitlines() if line.startswith("|")]
    want = set()
    for r in rows:
        if re.fullmatch(r"IN\d+", r[0]) and r[1].startswith("D"):
            want.add((f"Arduino {r[1]}", f"Relay {r[0]}"))
            for side, pin in re.findall(r"BTN20 pin (\d+) -> (COM\d+)", r[3]):
                want.add((f"Relay {pin}", f"BTN20 pin {side}"))
            for no, pin in re.findall(r"(NO\d+) -> BTN20 pin (\d+)", r[3]):
                want.add((f"Relay {no}", f"BTN20 pin {pin}"))
        if re.fullmatch(r"SO\d", r[0]):
            want.add((f"Detector {r[0]}", r[1]))
        if re.fullmatch(r"Pin \d+", r[0]) and re.fullmatch(r"L\d", r[2]):
            want.add((f"Outputs {r[0][4:]}", f"Detector {r[2]}"))
    lines = {(a, b): w for q in (G.WIRES_LEFT, G.WIRES_RIGHT, G.WIRES_BETWEEN) for a, b, w in q}
    group2 = {(f"Arduino D{d}", f"Relay IN{i}") for d, i in zip(range(35, 40), range(9, 14))} | {q for q in want if re.fullmatch(r"Relay (COM|NO)(9|1[0-3])", q[0])}
    missing = sorted(q for q in want - group2 if q not in lines)
    report("every signal wire of Group 1 and hot water is in the lists", not missing and len(want) > 30, f"{len(want - group2)} wires found in the map, all in the lists" if not missing else str(missing))
    table = {q for q in lines if q in want}
    words = {                                                              # the others are sentences in the map: here with the words that have to be there
        ("Machine Neutral (N)", "Detector N1 to N5"): "Join detector **N1-N5 to machine Neutral (N)**", ("Arduino GND", "Relay header GND"): "| Relay header GND | Arduino GND |", ("Detector left GND", "Arduino GND"): "| Detector left GND | Arduino GND |",
        ("Arduino D5", "resistor, LCA710 pin 1"): "D5 through a series resistor to pin 1", ("Arduino GND", "LCA710 pin 2"): "Mega GND to pin 2", ("LCA710 pin 6", "Inputs 26"): "pin 6 to Inputs 26", ("LCA710 pin 4", "Inputs 25"): "pin 4 to Inputs 25",
        ("Inputs 18", "Relay COM1 and COM2"): "Aurelia sensor pin 18 -> COM2", ("Relay NO1, 5 kOhm", "Inputs 15"): "NO1 -> 5 kOhm -> sensor pin 15", ("Relay NO2, 150 kOhm", "Inputs 15"): "NO2 -> 150 kOhm -> sensor pin 15",
        ("Inputs 13", "Relay COM3"): "Aurelia sensor pin 13 LP -> COM3", ("Relay NO3", "Inputs 14"): "NO3 -> sensor pin 14 GND", ("5 V supply +", "Relay VCC screw"): "| External +5 V | Relay board's separate VCC screw terminal |",
        ("5 V supply 0 V", "Relay GND screw"): "| External negative / 0 V | Relay board's separate GND screw terminal |", ("5 V supply +", "Detector right VCC"): "| External +5 V | Detector right VCC |",
        ("5 V supply 0 V", "Detector right GND"): "| External negative / 0 V | Detector right GND |"}
    told = {("Main board BTN20", "Display card, 20 pins"), ("Main board small header", "Display card, 6 pins")}          # told by the team in this chat on the display cables, not in the map
    wrong = [q for q in lines if q not in table and q not in told and words.get(q, "?") not in text]
    report("no wire is invented", not wrong, f"{len(lines)} wires: {len(table)} from tables, {len(words)} from sentences of the map, {len(told)} flat cables told by the team" if not wrong else str(wrong), "wires", wires=len(lines))


if __name__ == "__main__":
    words = sys.argv[1:] or ["order"]
    if words[0] == "order":
        check_order()
    elif words[0] == "wires":
        wires()
    elif words[0] == "planted":
        planted()
    elif words[0] == "links":
        M.check_links(*(int(w) for w in words[1:]))
    elif words[0] == "reach":
        reach()
    elif words[0] == "moves":
        check_moves(words[1:])
    else:
        raise SystemExit(__doc__)
    print(f"{sum(RESULTS)} of {len(RESULTS)} passed")
    raise SystemExit(not all(RESULTS))
