"""Makes the assembly guide: one HTML file that opens with a double click, without internet.

python enclosure/src/guide_build.py            puts the plan (guide_plan.py), the facts (guide_facts.py), the 3D models (guide_export.py) and the app (guide_app/) together

It needs the results of guide_export.py and guide_check.py in FILM_CACHE/guide. A result that does not fit the plan of today is left out, and the report says "pending".
ESBUILD can point to another esbuild program. Without it, the one of the dashboard is used. Nothing is changed there.
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
from datetime import date
from math import cos, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guide_plan as G
import guide_facts as X
import film_plan as F
import screw_count as SC

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = HERE / "guide_app"
KEEP = Path(os.environ.get("FILM_CACHE", Path(tempfile.gettempdir()) / "hil_film")) / "guide"
ESBUILD = Path(os.environ.get("ESBUILD", ROOT / "hil-dashboard/node_modules/@esbuild/win32-x64/esbuild.exe"))
OUT = G.OUT / "assembly_guide.html"
parts = F.Poses().parts
r3 = lambda v: round(float(v), 3)
GROUP = {"P": "P", "E": "E", "S": "S", "N": "N", "A": "A"}


def results():
    """The results of guide_check.py that fit the plan of today."""
    out = {}
    for f in sorted(KEEP.glob("*.json")):
        q = json.loads(f.read_text(encoding="utf-8"))
        if "plan" in q and q["plan"] == F.fingerprint():
            out[f.stem] = q
    return out


def place(w, mid):
    q = w if isinstance(w, F.At) else F.At(w)
    return {"by": [r3(v) for v in q.by], "turn": [r3(v) for v in q.turn], "about": [r3(v) for v in q.about] if q.about is not None else None}


def move(m):
    return {"key": m.key, "parts": m.parts, "places": [place(w, None) for w in m.places()], "at": r3(m.at), "take": r3(m.take), "gap": r3(m.gap), "turns": m.turns, "appear": None if m.appear is None else r3(m.appear), "out": m.out, "end": r3(m.end())}


def needed():
    """What a person has to take for each step: parts that come for the first time. The wires and the drilling use the real boards before they are mounted."""
    seen, out = set(), {}
    for s, q in zip(G.STEPS, G.SCENES):
        if s.key in ("photos", "drill"):
            out[s.key] = list(s.shows)
            continue
        new = [n for n in [*G.BASE.get(s.key, []), *(n for m in q.moves if not m.out for n in m.parts)] if n not in seen]
        seen |= set(new)
        out[s.key] = list(dict.fromkeys(new))
    return out


def steps():
    take, out = needed(), []
    for i, (s, q) in enumerate(zip(G.STEPS, G.SCENES)):
        moves = {m.key: move(m) for m in q.moves}
        wires = [{"id": G.WIRE[a, b], "a": a, "b": b, "what": w, "za": G.plug(a), "zb": G.plug(b), "live": (a, b, w) in G.WIRES_LEFT} for a, b, w in s.wires]
        out.append({
            "key": s.key, "n": i + 1, "phase": s.phase, "title": s.title, "up": s.way_up, "tools": s.tools, "warn": s.warn, "check": s.check, "why": s.why, "film": s.film, "ask": s.ask, "shows": s.shows, "floor": s.floor, "label": s.label, "words": s.words, "also": s.also,
            "take": q.take, "need": take[s.key], "base": G.BASE.get(s.key, []), "ready": [list(v) for v in G.READY.get(s.key, [])], "wires": wires, "moves": list(moves.values()),
            "hold": [[names, place(at, None)] for names, at in s.hold], "cams": [{"t": r3(c.t), "aim": list(c.aim), "angle": c.angle, "up": c.up, "far": c.far} for c in q.cams],
            "do": [{"text": d.text, "at": r3(d.at), "end": r3(d.end), "kind": d.kind, "tool": d.tool, "show": list(d.show), "blue": list(d.blue), "moves": [moves[m.key] for m in d.moves]} for d in s.do]})
    return out


def way(angle, up):
    a, u = radians(angle), radians(up)
    return [r3(sin(a) * cos(u)), r3(-cos(a) * cos(u)), r3(sin(u))]


# from where the picture of a part looks best
SIDE = {"box rear left": (150, 30), "box rear right": (140, 28), "display front": (-22, 14), "USB plate": (66, 12), "gland plate": (158, 12), "left tray": (-14, 50), "right tray": (-14, 50), "mains cover": (-20, 42), "push pin 1": (-46, 24),
        "lid front left": (-16, 50), "lid rear left": (-16, -52), "lid front right": (-16, -52), "lid rear right": (-16, -52), "Aurelia board": (-12, 50), "AC detector": (-12, 50), "Relay board": (-12, 50), "Arduino Mega": (-12, 46),
        "Breadboard": (-12, 50), "display card": (-20, 16), "cable gland": (146, 18), "gland nut": (146, 18), "mains cable": (152, 34), "USB plug": (40, 24), "seam screw left 1": (-50, 24), "board screw aurelia 0": (-28, 16), "seam nut front 1": (-52, 24)}


def span(ids):
    """P05, P06, P07 -> P05 to P07"""
    out = []
    for v in sorted(set(ids)):
        if out and out[-1][1][0] == v[0] and int(v[1:]) == int(out[-1][1][1:]) + 1:
            out[-1][1] = v
        else:
            out.append([v, v])
    return ", ".join(a if a == b else f"{a}, {b}" if int(b[1:]) - int(a[1:]) == 1 else f"{a} to {b}" for a, b in out)


METAL, NUTS = sum(q[1] for q in SC.PLACES), sum(q[2] for q in SC.PLACES)
BUY = {"Screw M3 × 10, metal": f"{METAL - SC.S.have} more. You counted {SC.S.have}, and the box needs {METAL} with the six for the cable clips", "Screw M3 × 10, nylon": f"{sum(n for _, n in SC.NYLON)}, white nylon, and some spare ones",
       "Nut M3": f"{NUTS}, and some spare ones", "Cable gland": "1, M20 × 1.5, for a cable of 8, with its nut", "5 V jack": "1, not chosen yet. The page Measure says how large it may be"}


def kinds(size_of):
    """size_of: outside sizes of the loose parts, from their 3D models."""
    out = []
    for k in G.KINDS:
        n = k.parts[0]
        q = parts[n]
        size = None if n in ("mains cable", "USB plug") else sorted((round(b - a, 1) for a, b in zip(q["low"], q["high"])), reverse=True)
        out.append({"name": k.name, "parts": k.parts, "know": k.know, "made": k.made, "file": k.file, "mix": k.mix, "sure": k.sure, "group": G.ID[n][0], "ids": span(G.ID[m] for m in k.parts), "size": size, "dir": way(*SIDE.get(n, (-28, 30))), "count": len(k.parts)})
    words = {"clip jumper": "A ring with an opening of 4 at the top. Inside 12 wide.", "clip flat": "Wide and flat, for a cable with 20 wires.", "clip tie": "A saddle with a tunnel for a cable tie."}
    at = lambda key, text: [key, next(i for i, d in enumerate(G.BY[key].do) if text in d.text)]                # the instruction where a loose part is used
    loose = {"size": None, "loose": at("wires between", "cable clips"), "ask": "clips"}
    for i, (key, (name, _)) in enumerate(G.CLIPS.items()):
        out.append({"name": name, "parts": [key], "know": words[key], "made": G.PLA, "file": "First print and second print", "mix": "", "sure": "The box has no fixed place for it. There are ten places for six clips, and your cables decide.", "group": "P", "ids": f"P{51 + 2 * i}, P{52 + 2 * i}", "dir": way(-34, 30), "count": 2, **loose, "size": size_of(key)})
    out.append({"name": "Screw M3 × 10 for a cable clip", "parts": ["clip screw"], "know": "The same metal screw as all others.", "made": "Steel", "file": "", "mix": "", "sure": "One screw for each clip. The place of the clips is not chosen yet.", "group": "S", "ids": "S77 to S82", "dir": way(-50, 24), "count": 6, **loose, "size": size_of("clip screw")})
    j = G.p.JACK.block
    out.append({"name": "5 V jack", "parts": ["jack"], "know": "Not chosen yet. The box only keeps a place free for it.", "made": "To buy", "file": "", "mix": "", "sure": f"The orange block is no real jack. It is the free place: {j[0]} deep, {j[1]} wide, {j[2]} high.", "group": "A", "ids": "A05", "size": None, "dir": way(-28, 30), "count": 1, "loose": at("usb plate", "5 V jack"), "ask": "jack"})
    assert set(BUY) <= {k["name"] for k in out}
    for k in out:
        k["buy"] = BUY.get(k["name"], "")
    return out


def sizes(q):
    return {"text": q.text, "a": [r3(v) for v in q.a], "b": [r3(v) for v in q.b], "off": list(q.off)}


def view(v):
    if v is None:
        return None
    return {"show": v.show, "fade": v.fade, "cam": [list(v.cam[0]), *v.cam[1:]], "sizes": [sizes(q) for q in v.sizes], "notes": [[t, [r3(x) for x in p]] for t, p in v.notes], "blue": list(v.blue), "shift": {k: list(b) for k, b in v.shift.items()}, "wires": [list(w) for w in v.wires], "floor": v.floor}


def data():
    done = results()
    model = json.loads((KEEP / "model.json").read_text(encoding="utf-8"))
    drivers = {n: w for k, q in done.items() if k.startswith("driver ") for n, w in q["ways"].items()}
    if set(drivers) != set(G.ORDER_S):
        print(f"  ! the direction of the screwdriver is missing for {len(set(G.ORDER_S) - set(drivers))} screws: run guide_check.py moves")
    mid = lambda n: [(a + b) / 2 for a, b in zip(parts[n]["low"], parts[n]["high"])]
    more = {f"P{51 + 2 * i + 1}": n for i, n in enumerate(G.CLIPS)} | {f"S{i}": "clip screw" for i in range(78, 83)}           # the numbers of the second clip of each kind, and of the other clip screws
    extra = {k: v for k, v in model["extra"].items() if "mesh" in v}
    extra["clip screw"] = {"mesh": model["parts"]["clamp screw 1"]["mesh"], "at": [0, 0, 0]}
    ks = kinds(lambda key: sorted((round(v, 1) for v in model["meshes"][extra[key]["mesh"]]["size"]), reverse=True))
    kind_of = {n: i for i, k in enumerate(ks) for n in k["parts"]}
    loose = {k["parts"][0]: k["ids"].split(",")[0].split(" to ")[0] for k in ks if k.get("loose")}
    flat = lambda q: [*q["at"], *(a + b for a, b in zip(q["at"], model["meshes"][q["mesh"]]["size"]))]
    ends = {k: {"low": [r3(v) for v in flat(q)[:3]], "high": [r3(v) for v in flat(q)[3:]]} for k, q in extra.items()} | {"jack": {"low": G.ZONES["jack place"][1][:3], "high": G.ZONES["jack place"][1][3:]}}
    rows = [{"title": head, "rows": [{"title": r.title, "value": r.value, "need": r.need, "how": r.how, "good": r.good, "text": r.text, "view": view(r.view), "ask": r.ask} for r in q]} for head, q in X.report(done)]
    day = date.today()
    return {
        "made": f"{day.day} {day:%B %Y}", "plan": F.fingerprint(), "phases": G.PHASES, "steps": steps(), "ids": {**G.ID, **loose}, "more": more, "kinds": ks, "kindOf": {**kind_of, "USB cable": kind_of["USB plug"]},
        "parts": {n: {"low": q["low"], "high": q["high"]} for n, q in parts.items()} | ends, "exploded": {n: [[r3(v) for v in w] for w in q] for n, q in F.exploded().items()}, "zones": {k: [o, [r3(v) for v in b], w] for k, (o, b, w) in G.ZONES.items()},
        "screws": {n: list(w) for n, w in G.SCREWS.items()}, "nylon": list(F.NYLON), "drivers": drivers, "holes": [[r3(v) for v in (*mid(n)[:2], X.UNDER)] for n in G.DRILLED],
        "posts": {w: model["extra"][f"posts {w}"]["boxes"] for w in ("front", "right", "rear")}, "changes": [list(c) for c in G.CHANGES], "how": X.HOW,
        "asks": [{"key": a.key, "title": a.title, "when": a.when, "why": a.why, "how": a.how, "photo": a.photo, "view": view(a.view), "boxes": [{"key": b.key, "label": b.label, "unit": b.unit, "most": None if b.most is None else round(b.most, 2), "least": b.least, "guess": None if b.guess is None else round(b.guess, 1), "choice": b.choice, "good": b.good} for b in a.boxes]} for a in X.ASK],
        "whole": {"show": [n for n in F.EVERYTHING if not n.startswith("lid ") and n not in F.LID and n not in G.USB], "fade": [], "cam": [[246, 146, 30], -22, 44, 1230], "sizes": [], "notes": [], "blue": [], "shift": {}, "wires": [], "floor": -11},
        "report": rows, "model": {"meshes": model["meshes"], "parts": model["parts"], "extra": extra, "materials": model["materials"] | {"jack": {"color": "#ea6a0a"}}},
        "photos": {m["photo"]: "data:image/jpeg;base64," + base64.b64encode((KEEP / m["photo"]).read_bytes()).decode() for m in model["materials"].values() if "photo" in m},
        "bin": base64.b64encode((KEEP / "model.bin").read_bytes()).decode(),
    }


def main():
    G.check_lists()
    used = {k for s in G.STEPS for k in s.ask}
    assert used <= set(X.ASKS), used - set(X.ASKS)
    for s in G.STEPS:
        for d in s.do:
            for b in d.blue:
                assert b in G.ZONES or b in parts or b in MARKS, (s.key, b)
    with tempfile.TemporaryDirectory() as folder:
        js = Path(folder) / "app.js"
        subprocess.run([str(ESBUILD), str(APP / "app.js"), "--bundle", "--format=iife", "--minify", "--target=es2022", "--charset=utf8", "--legal-comments=none", f"--outfile={js}", "--log-level=warning"], check=True)
        script = js.read_text(encoding="utf-8").replace("</script", "<\\/script")
    page = (APP / "page.html").read_text(encoding="utf-8")
    facts = json.dumps(data(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    for mark, text in (("/*STYLE*/", (APP / "style.css").read_text(encoding="utf-8")), ("/*DATA*/", facts), ("/*SCRIPT*/", script)):
        assert page.count(mark) == 1, mark
        page = page.replace(mark, text)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {OUT.stat().st_size / 1e6:.1f} MB, {len(G.STEPS)} steps, plan {F.fingerprint()}, {len(results())} results")


MARKS = {k[5:] for k in json.loads((KEEP / "model.json").read_text(encoding="utf-8"))["materials"] if k.startswith("mark ")} if (KEEP / "model.json").exists() else set()

if __name__ == "__main__":
    main()
