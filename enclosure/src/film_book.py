"""The storyboard of the assembly film as a PDF, with the analysis in front of it. It reads film_plan.py and the results of film_moves.py, so text, pictures and checks always fit together.

cad run enclosure/src/film_stage.py frames FOLDER      first: the pictures
cad run enclosure/src/film_moves.py ...                then: all movement checks (see there)
cad run enclosure/src/film_stage.py sight              and: what one sees in the film
python enclosure/src/film_book.py FOLDER               writes storyboard, overview, exploded view and top view into enclosure/out/06_film

Results of an older plan are refused. It needs Microsoft Edge to make the PDF.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from PIL import Image

import film_plan as F
import film_text as X
import params as p

CACHE = Path(os.environ.get("FILM_CACHE", Path(tempfile.gettempdir()) / "hil_film"))
EDGE = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
PARTS = json.loads(F.PARTS_FILE.read_text(encoding="utf-8"))
DAY = "2 January 2027"
START = F.starts()
NUMBER = {s.key: i + 1 for i, s in enumerate(F.SCENES)}
KEY = {"explode": 1, "joint": 0, "sides": 0, "halves": 1, "floor": 1, "display": 1, "plates": 2, "left tray": 1, "relays": 1, "arduino": 1, "trays in": 0, "cover": 1, "beam": 0, "lid": 1, "end": 1, "boards": 0}       # the picture that stands for a scene
TIMING = {"second": 4.1, "gigabyte": 26, "mp4": "60 pictures, H.264, 30 per second"}                      # measured on this computer on 2 January 2027, scene 14: the parts 3.4 s, the shadow alone at 480 x 270 0.7 s. The GB follow from the size of the storyboard pictures
ACTS = [("Goal, parts, electronics", 1, 4), ("Walls and floor", 5, 8), ("Wall plates", 9, 10), ("Trays and boards", 11, 13), ("Trays in, cover, beam, lid", 14, 17), ("Finished", 18, 18)]
FILE = "assembly_film_storyboard.pdf"
esc = html.escape


# ------------------------------------------------------------------ words for places, parts and cameras
def minutes(t):
    return f"{int(t // 60)}:{int(round(t % 60)):02d}"


def clock(t):
    return f"{int(t // 60)}:{t % 60:04.1f}" if abs(t - round(t)) > 0.04 else minutes(round(t))


def num(v):
    return f"{v:.0f}".replace("-0", "0").replace("-", "−") if abs(v) < 0.5 else f"{v:.0f}".replace("-", "−")


def span(a, b):
    """(2, 77) -> '2–77', and (-11, -3) -> '−11 to −3'"""
    return f"{num(a)} to {num(b)}" if "−" in num(a) + num(b) else f"{num(a)}–{num(b)}"


def way(by):
    """(3, 0, 92) -> '92 above, 3 to the right'"""
    out = []
    for v, more, less in ((by[2], "above", "below"), (by[1], "behind", "in front"), (by[0], "to the right", "to the left")):
        if abs(v) >= 1:
            out.append(f"{abs(v):.0f} {more if v > 0 else less}")
    return ", ".join(out)


def begin(move):
    first = move.places()[0]
    turn = max(abs(a) for a in first.turn)
    words = way(first.by)
    return words + (f", {'upside down' if turn == 180 and first.turn[1] else 'turned by 180°' if turn == 180 else f'tilted by {turn:.0f}°'}" if turn else "")


def room(names):
    """The place of a group in the finished box: lowest and highest corner."""
    q = [PARTS[n] for n in names if n in PARTS]
    return np.min([a["low"] for a in q], 0), np.max([a["high"] for a in q], 0)


def end(move):
    stiff = [n for n in move.parts if n not in F.CABLES]
    if not stiff:
        return "plug at Power Input,<br>cable out at the rear"
    return " · ".join(f"{k} {span(a, b)}" for k, a, b in zip("xyz", *room(stiff)))


KIND = [(r"^box ", "wall section", "wall sections"), (r"^lid (front|rear)", "lid part", "lid parts"), (r"^pin ", "joint pin", "joint pins"), (r"^board screw (aurelia|detector)|^cover screw 1$", "nylon screw", "nylon screws"),
        (r"screw", "M3 screw", "M3 screws"), (r"(seam|lid|joint).* nut|^lid nut", "M3 nut", "M3 nuts"), (r" leg ", "tray leg", "tray legs"), (r"strap", "strap", "straps"), (r"middle foot", "middle foot", "middle feet"),
        (r"corner foot", "corner foot", "corner feet"), (r"^clamp", "clamp", "clamps"), (r"push pin", "push pin", "push pins"), (r"Aurelia board", "main board", ""), (r"mains cover", "red cover", ""), (r"Arduino Mega", "Arduino", ""),
        (r"Breadboard", "breadboard", ""), (r"Relay board", "relay board", "")]


def people(names):
    """['clamp 1', 'clamp 2', 'beam'] -> '2 clamps, beam'"""
    count = {}
    for n in names:
        one, many = next(((a, b) for pattern, a, b in KIND if re.search(pattern, n)), (n, ""))
        count.setdefault((one, many), []).append(n)
    return ", ".join(f"{len(v)} {many}" if len(v) > 1 and many else one for (one, many), v in count.items())


def stand(cam):
    turn = (cam.angle + 180) % 360 - 180
    side = "front" if abs(turn) < 1 else f"{abs(turn):.0f}° {'left' if turn < 0 else 'right'}"
    return f"{side}, {abs(cam.up):.0f}° {'from below' if cam.up < 0 else 'up'}, {cam.far:.0f} away"


# ------------------------------------------------------------------ results of the checks
def checks():
    out, old = {}, []
    for f in sorted((CACHE / "checks").glob("*.json")):
        q = json.loads(f.read_text(encoding="utf-8"))
        (out.__setitem__(f.stem, q) if q["plan"] == (F.lookprint() if f.stem.startswith("sight ") else F.fingerprint()) else old.append(f.stem))
    want = ["order", "planted", "explode", *(f"sight {s.key}" for s in F.SCENES), *(f"way {s.key}" for s in F.SCENES[4:]), *(f"way joint, section {n}" for n in ("rear left", "front right", "rear right")),
            *(f"tool {s.key}" for s in F.SCENES[4:] if any("screw" in n for m in s.moves for n in m.parts if "screw" in m.parts[0]))]
    gone = [k for k in want if k not in out] + ([] if sum(k.startswith("links") for k in out) in {int(k.split()[-1]) for k in out if k.startswith("links")} else ["links"])
    if gone:
        raise SystemExit(f"run film_moves.py and film_stage.py sight first, no result for this plan: {gone}. Old ones: {old}")
    bad = [k for k, q in out.items() if not q["good"]]
    if bad:
        raise SystemExit(f"these checks fail: {bad}")
    return out


# ------------------------------------------------------------------ pieces of a page
def table(head, rows, cls=""):
    return f"<table class='{cls}'><tr>{''.join(f'<th>{h}</th>' for h in head)}</tr>" + "".join(f"<tr>{''.join(f'<td>{c}</td>' for c in r)}</tr>" for r in rows) + "</table>"


def page(title, body, tag="", cls="", no=None):
    page.count += 1
    head = f"<header>{f'<b class=no>{no}</b>' if no else ''}<h1>{title}</h1><span class=tag>{tag}</span></header>" if title else ""
    return f"<section class='page {cls}'>{head}{body}<footer><span>Assembly film · storyboard</span><span>{page.count}</span></footer></section>"


page.count = 0


def figure(file, words="", cls=""):
    return f"<figure class='{cls}'><img src='{file}'>{f'<figcaption>{words}</figcaption>' if words else ''}</figure>"


def many(n, one):
    return f"{n:,} {one}{'' if n == 1 else 's'}"


# ------------------------------------------------------------------ one page for each scene
def scene_page(s, files, done):
    pictures = f"<div class='strip n{len(files)}'>{''.join(figure(f, clock(START[s.key] + q * s.take)) for f, q in zip(files, s.frames))}</div>"
    moved = list(dict.fromkeys(n for m in s.moves for n in m.parts if n in s.shows))
    still = [n for n in s.shows if n not in moved]
    if s.key == "explode":
        out, rows = F.exploded(), []
        for words, n in (("Lid, 4 parts", "lid rear left"), ("Beam", "beam"), ("Red cover", "mains cover"), ("4 boards", "Aurelia board"), ("Breadboard", "Breadboard"), ("Both trays", "left tray"), ("Display front", "display front"), ("USB plate", "USB plate"), ("Gland plate", "gland plate"), ("Straps and feet", "strap 1")):
            rows.append((words, way(out[n][0])))
        rows.append(("Last: the wall sections part", "front 45 in front, right half 50 to the right"))
        moves = "<p class=quiet>Every part starts in its place in the closed box.</p>" + table(("What moves", "Ends, mm from its place"), rows, "moves tight")
    elif s.moves:
        rows = []
        for m in s.moves:
            hidden = not [n for n in m.parts if n in s.shows]
            rows.append((f"<b>{esc(m.what)}</b><br><i>{people(m.parts)}{' · not in the picture' if hidden else ''}</i>", begin(m), end(m), f"{m.at:.1f}–{m.end():.1f} s"))
        moves = table(("Movement", "Starts, mm from its place", "Ends: place in the box, mm", "Time"), rows, "moves" + (" tight" if len(rows) > 5 else ""))
    else:
        moves = "<p>Nothing moves here, only the camera. The parts " + {"box": "stand in their final places.", "prints": "lie side by side on a white table.", "boards": "stand in a row on a white table."}[s.key] + "</p>"
    number = F.STEPS.index(s.key) + 1 if s.key in F.STEPS else None
    texts = [f"“{esc(s.title)}”" + (f", “{esc(s.sub)}”" if s.sub else "")]
    if number:
        texts.append(f"“STEP {number} OF {len(F.STEPS)}” with {len(F.STEPS)} small bars")
    names = "; ".join(dict.fromkeys(f"{esc(q.text)}{f' ({esc(q.small)})' if q.small else ''}" for q in s.labels))
    if names:
        texts.append("Names with a line: " + names)
    sizes = {}
    for q in s.sizes:
        sizes.setdefault(q.t, []).append(q.text)
    if s.key in ("halves", "end"):
        sizes = {0: [q.text for q in s.sizes]}                                                                      # the three sides of the box belong together
    beside = re.search(r"(?<!M)\b\d+ × \d|deep|long|thick", names)
    facts = [("Purpose", esc(s.purpose) + "."), ("Camera", esc(s.camera) + ". <i>" + " → ".join(f"{c.t:g} s: {stand(c)}" for c in (s.cams if len(s.cams) < 8 else s.cams[::2])) + f". Lens {' to '.join(f'{v:g}' for v in dict.fromkeys(c.lens for c in s.cams))} mm.</i>"),
             ("Light", esc(s.light) + "."), ("Transition in", esc(s.enter) + "."), ("Text on the screen", ". ".join(texts) + "."),
             ("Sizes on the screen", "; ".join(" × ".join(v) + " mm" for v in sizes.values()) + ", with arrows." if sizes else "They stand beside the names." if beside else "None.")]
    if s.inset:
        facts.insert(2, ("Round close-up", f"“{s.inset[3]}”, from {s.inset[1]:g} to {s.inset[2]:g} s."))
    if s.key == "explode":
        facts.append(("Checked", f"No part runs through another one. Only the relay board and the Arduino go straight through their hooks here. Scenes {NUMBER['relays']} and {NUMBER['arduino']} show their real way."))
    elif s.moves:
        q, tool = done[f"way {s.key}"], done.get(f"tool {s.key}")
        looks = q["looks"] + (sum(done[f"way joint, section {n}"]["looks"] for n in ("rear left", "front right", "rear right")) if s.key == "joint" else 0)
        free = len([m for m in s.moves if set(m.parts) - set(F.CABLES)])
        facts.append(("Checked", f"Free way: {many(free, 'movement')}, {looks:,} moments, nothing hits." + (f" Screwdriver: reaches {'both' if tool['screws'] == 2 else 'all ' + str(tool['screws'])} screws" + (f", leaning {tool['lean']}° at some." if tool["lean"] else ", straight.") if tool else "")))
    parts = (f"<p class=parts><b>Moves:</b> {people(moved)}.</p>" if moved else "") + (f"<p class=parts><b>{'Already there' if moved else 'In the picture'}:</b> {people(still)}.</p>" if still else "")
    text = f"<h3>Assembly movement</h3>{moves}<h3>Parts in this scene</h3>{parts}"
    right = "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in facts)
    if s.key == "boards":
        body = f"<div class=cols><div class=wide>{pictures}</div><div class=side><dl>{right}</dl>{text}</div></div>"
    elif len(files) == 1:
        body = f"<div class=cols><div class=wide>{pictures}{text}</div><dl>{right}</dl></div>"
    elif s.key == "explode":
        body = f"{pictures}<div class='cols three'><div class=wide>{moves}</div><dl>{right}</dl></div>"
    else:
        body = f"{pictures}<div class=cols><div class=wide>{text}</div><dl>{right}</dl></div>"
    tag = (f"Step {number} of {len(F.STEPS)} · " if number else "") + f"{clock(START[s.key])} – {clock(START[s.key] + s.take)} · <b>{s.take:g} s</b>"
    return page(esc({"end": "Finished box"}.get(s.key, s.title)), body, tag, "scene", NUMBER[s.key])


# ------------------------------------------------------------------ what depends on what
MUST = [("Pins in the side walls", "Rear sections go on", "They stand inside both sections", "pins side>left side, pins side>right side"), ("Pins at front and rear", "Both halves meet", "They stand inside both halves", "pins>halves"),
        ("Nuts in the corner posts", "Lid", "Nobody can reach them in the closed box", "nuts left corners>left lid on, nuts right corners>right lid on"), ("Floor screws", "Trays into the box", "The trays cover them", "floor screws>left in, floor screws>right in"),
        ("Push pins", "Display card", "The card covers them", "push pins>card"), ("Legs of the trays", "Trays into the box", "They go in from below", "left legs>left in, right legs>right in"),
        ("Arduino", "Its two clamps", "Later it can't tilt under the hooks", "arduino>clamps"), ("Mains cable", "Red cover", "The cover hides its plug", "mains cable>cover"),
        ("Screws of the left tray", "Red cover", "The cover hides one of them", "left tray screws>cover"), ("Screws of the right tray", "Lid", "The lid covers them", "right tray screws>right lid on"),
        ("Screws of the red cover", "Lid", "The lid covers them", "cover screws>left lid on"), ("Beam with its screws", "Lid", "The lid covers them", "beam screws>left lid on, beam screws>right lid on"),
        ("Screws inside the lid halves", "Lid", "Nobody can reach them in the closed box", "joint screws>left lid on, joint screws>right lid on")]
EASIER = [("Nuts in the wall seams", "Walls meet", "Easier on the table", "nuts side>left side, nuts side>right side, nuts>halves"), ("Front and rear sections", "Both halves meet", "Each half is one piece then", "screws left>halves, screws right>halves"),
          ("All four walls", "Display, USB plate, gland plate", "The walls stand still", "screws middle>display in, screws middle>usb plate, screws middle>gland plate"), ("Display card on its front", "Display into the wall", "Easier on the table", "card screws>display in"),
          ("Gland in its plate", "Gland plate into the wall", "Easier on the table", "gland nut>gland plate"), ("Boards on their trays", "Trays into the box", "Easier on the table", "main screws>left in, detector screws>left in, relay screws>right in, clamp screws>right in, breadboard>right in"),
          ("USB plate and gland plate", "Trays into the box", "More room while the box is empty", "rear screws>left in, right screws>right in"), ("Trays and red cover", "Beam", "More room without the beam", "left tray screws>beam, right tray screws>beam, cover screws>beam"),
          ("Nuts for the lid", "Beam down, lid parts meet", "Easier on the table", "beam nuts left>beam, beam nuts right>beam, lid nuts>lid left, lid nuts>lid right"), ("Closed lid", "USB cable", "To show that it works with the lid closed", "lid screws>usb")]


def pairs(rows):
    return sorted(tuple(q.split(">")) for r in rows for q in r[3].split(", "))


def order_picture():
    """Steps as boxes, links as lines. Dark: this order is a must, or one part holds the other. Light and dashed: only easier."""
    name = {"joint": "Nuts and pins", "sides": "Front and rear|sections", "halves": "Left and right|half", "floor": "Straps and feet", "display": "Display", "plates": "USB plate and|cable gland", "left tray": "Left tray", "relays": "Relay board",
            "arduino": "Arduino and|breadboard", "trays in": "Trays into|the box", "cover": "Mains cable|and red cover", "beam": "Beam", "lid": "Lid"}
    w, h = 118, 46
    at = {"joint": (0, 0), "sides": (150, 0), "halves": (300, 0), "floor": (450, 0), "display": (450, 74), "plates": (450, 148), "left tray": (0, 246), "relays": (150, 246), "arduino": (300, 246), "trays in": (640, 148), "cover": (790, 148), "beam": (940, 148), "lid": (1090, 148)}
    line = {("joint", "sides"): "M118,23 L143,23", ("sides", "halves"): "M268,23 L293,23", ("joint", "halves"): "M75,0 L75,-14 Q75,-22 83,-22 L351,-22 Q359,-22 359,-14 L359,-7", ("joint", "lid"): "M43,0 L43,-38 Q43,-46 51,-46 L1167,-46 Q1175,-46 1175,-38 L1175,141",
            ("halves", "floor"): "M418,23 L443,23", ("halves", "display"): "M378,46 L378,89 Q378,97 386,97 L443,97", ("halves", "plates"): "M352,46 L352,163 Q352,171 360,171 L443,171", ("floor", "trays in"): "M568,23 L677,23 Q685,23 685,31 L685,141",
            ("plates", "trays in"): "M568,171 L633,171", ("plates", "cover"): "M509,194 L509,210 Q509,218 517,218 L841,218 Q849,218 849,210 L849,201", ("left tray", "trays in"): "M59,292 L59,316 Q59,324 67,324 L722,324 Q730,324 730,316 L730,201",
            ("relays", "trays in"): "M209,292 L209,302 Q209,310 217,310 L691,310 Q699,310 699,302 L699,201", ("arduino", "trays in"): "M418,269 L660,269 Q668,269 668,261 L668,201", ("trays in", "cover"): "M758,171 L783,171", ("cover", "beam"): "M908,171 L933,171", ("beam", "lid"): "M1058,171 L1083,171",
            ("trays in", "beam"): "M741,148 L741,130 Q741,122 749,122 L972,122 Q980,122 980,130 L980,141", ("trays in", "lid"): "M717,148 L717,86 Q717,78 725,78 L1139,78 Q1147,78 1147,86 L1147,141", ("cover", "lid"): "M868,148 L868,108 Q868,100 876,100 L1111,100 Q1119,100 1119,108 L1119,141"}
    step, kind = {m.key: s.key for s in F.SCENES[4:] for m in s.moves}, {}
    for s in F.SCENES[4:-1]:
        for m in s.moves:
            for q, text in m.needs.items():
                if step[q] != s.key:
                    kind[step[q], s.key] = "must" if F.why(text)[0] in "!=" else kind.get((step[q], s.key), "easier")
    assert set(kind) == set(line), set(kind) ^ set(line)
    boxes = []
    for key, (x, y) in at.items():
        rows = name[key].split("|")
        words = "".join(f"<text x='{x + 32}' y='{y + h / 2 + 4.5 + (i - (len(rows) - 1) / 2) * 15}'>{r}</text>" for i, r in enumerate(rows))
        boxes.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='6'/><text class=n x='{x + 15}' y='{y + h / 2 + 6}'>{F.STEPS.index(key) + 1}</text>{words}")
    marks = "".join(f"<marker id='{k}' viewBox='0 0 10 10' refX='5' refY='5' markerWidth='6.5' markerHeight='6.5' orient='auto-start-reverse'><path d='M0,0 L10,5 L0,10 z' fill='{c}'/></marker>" for k, c in (("must", X.INK), ("easier", "#9aa4b0")))
    return f"<svg viewBox='-12 -54 1232 386'><defs>{marks}</defs><rect class=lane x='-10' y='-10' width='588' height='216' rx='10'/><rect class=lane x='-10' y='222' width='438' height='78' rx='10'/><text class=who x='0' y='194'>The box</text><text class=who x='0' y='238'>The trays</text>" + \
        "".join(f"<path d='{line[q]}' class='{k}' marker-end='url(#{k})'/>" for q, k in sorted(kind.items(), key=lambda v: v[1])) + "".join(boxes) + "</svg>"


# ------------------------------------------------------------------ the analysis in front of the scenes
def size(name, order="xyz"):
    low, high = room([name])
    d = dict(zip("xyz", high - low))
    return " × ".join(f"{d[k]:.0f}" for k in order)


def film_pages(files):
    """The whole film on one page, with its time line."""
    S = F.SCENES
    tiles = "".join(f"<figure><img src='{files[s.key][min(KEY.get(s.key, 0), len(files[s.key]) - 1)]}'><figcaption><b>{NUMBER[s.key]}</b> {esc({'box': 'The finished box', 'end': 'Finished box', 'arduino': 'Arduino, breadboard', 'relays': 'Relay board'}.get(s.key, s.title))}<span>{clock(START[s.key])} · {s.take:g} s</span></figcaption></figure>" for s in S)
    acts = ""
    for words, a, b in ACTS:
        q = S[a - 1:b]
        acts += f"<div style='flex:{sum(s.take for s in q)}'><div class=bar>{''.join(f'''<i style='flex:{s.take}' class='{'step' if s.key in F.STEPS else ''}'>{NUMBER[s.key]}</i>''' for s in q)}</div><p>{words}<br>{sum(s.take for s in q):g} s</p></div>"
    read = [("Places", "All sizes are in mm. x: from the left wall. y: from the front wall. z: above the floor. The zero point is the inner corner at the front left, so the outside of the box starts at −4."),
            ("Camera", "“34° left, 20° up, 1230 away” means: seen from the front, go 34° to the left and 20° up. The camera is 1230 mm away from the middle of the picture."),
            ("Arrows and times", "The blue arrows are only for you. In the film the parts really move. Below each picture you see its time in the film. The times in the tables count from the start of the scene.")]
    return page("The film on one page", f"<div class=tiles>{tiles}</div><div class=acts>{acts}</div><div class=read>{''.join(f'<div><h3>{a}</h3><p>{b}</p></div>' for a, b in read)}</div>", f"{minutes(F.LENGTH)} min")


def part_pages(files):
    """Inventory: prints, electronics, hardware and openings."""
    out = []
    rows = [("Wall sections, front", 2, size("box front left"), "PLA", "3"), ("Wall sections, rear", 2, size("box rear left"), "PLA", "4, 5"), ("Lid parts, front", 2, size("lid front left"), "PLA", "6"), ("Lid parts, rear", 2, size("lid rear left"), "PLA", "7, 8"),
            ("Beam", 1, size("beam", "yxz"), "PLA", "second print"), ("Left tray", 1, size("left tray"), "PETG", "10"), ("Right tray", 1, size("right tray"), "PLA", "9"), ("Red cover", 1, size("mains cover"), "ABS", "11a"),
            ("Display front", 1, size("display front", "xzy"), "PLA", "second print"), ("USB plate", 1, size("USB plate", "yzx"), "PLA", "second print"), ("Gland plate", 1, size("gland plate", "xzy"), "ABS", "11b"),
            ("Straps", 3, size("strap 1", "yxz"), "PLA", "3"), ("Square strap", 1, size("square strap"), "PLA", "3"), ("Middle feet", 2, size("middle foot 1"), "PLA", "3"), ("Corner feet", 4, size("corner foot front left"), "PLA", "3"),
            ("Tray legs", 11, size("left leg 1"), "PLA", "6"), ("Clamps for the Arduino", 2, size("clamp 1") + " and " + size("clamp 2"), "PLA", "6"), ("Joint pins", 8, size("pin front 1"), "PLA", "3 or second print"), ("Push pins", 4, size("push pin 1", "xzy"), "PLA", "first test print")]
    count = sum(r[1] for r in rows)
    assert count == len(F.PRINTS), (count, len(F.PRINTS))
    rows.append(("<b>Together</b>", f"<b>{count}</b>", "", "", ""))
    out.append(page("Parts 1: everything that is printed", f"<div class=cols><div class=wide>{table(('Part', 'Pieces', 'Size in mm', 'Plastic', 'From print'), rows, 'list')}</div><div class=side>{figure(files['prints'][0], 'Scene 3: all prints, screws and nuts on one table')}"
                    "<h3>Good to know</h3><ul><li>The sizes come from the 3D files: length × width × height, rounded.</li><li>The numbers of the prints are the ones in your print plan. Print 1 and 2 were only tests.</li>"
                    "<li><b>Of the real box, only the push pins are printed so far</b>, as far as we know. So the film shows the design, not your finished prints.</li><li>The film shows version 2, the box with everything inside. The blank plates of version 1 are not in it.</li><li>We don't know the colours of the lab's PETG and ABS. The film uses light grey and red.</li></ul></div></div>", f"{count} pieces"))
    who = [("Main board", "Nuova Simonelli Aurelia Plus", "132 × 161", "The machine board that the bench tests.", "Left tray: corner stop and 4 nylon screws"), ("AC detector", "8 channels", "57 × 140", "Tells the Arduino which 220 V outputs are on.", "Left tray: corner stop and 4 nylon screws"),
           ("Relay board", "16 relays", "180 × 80", "Plays the buttons and the sensors of the machine.", "Right tray: hook, corner stop and 2 screws"), ("Arduino Mega 2560", "", "102 × 54", "Runs the test. The USB cable goes to the laptop.", "Right tray: 2 hooks and 2 clamps"),
           ("Breadboard", "830 holes", "166 × 56", "Carries the LCA710 chip for the flow meter signal.", "Right tray: 4 springs and 4 stops"), ("Display card", "screen and 4 buttons", "100 × 46", "Screen and buttons of the main board.", "Display front: 4 posts and 4 screws")]
    cards = "".join(f"<figure><img src='{f}'><figcaption><b>{n}</b>{f' · {more}' if more else ''}<br>{job}<br><i>{s} mm. {hold}.</i></figcaption></figure>" for f, (n, more, s, job, hold) in zip(files["boards"], who))
    out.append(page("Parts 2: the electronics", f"<div class=cards>{cards}</div>", "6 parts, with your own photos"))
    metal, nylon, V = len(F.ALL_SCREWS), len(F.NYLON), p.VENT
    slots = (round((V.long[1] - V.long[0]) / V.step) + 1) * 3 + (round((V.side[1] - V.side[0]) / V.step) + 1) * 4
    hard = [("Screws M3 × 10, metal, cross head", metal, "Walls 12, floor 12, lid 12, beam 2, three wall plates 12, display card 4, trays 6, relay board 2, clamps 2, red cover 3"), ("Screws M3 × 10, nylon", nylon, "Main board 4, AC detector 4, red cover 1"),
            ("Nuts M3", len(F.ALL_NUTS), "Wall seams 12, corner posts 4, beam 4, lid 4"), ("Cable gland M20 × 1.5 with its nut", 1, "In the gland plate"), ("Mains cable, 8 thick", 1, "Through the gland to Power Input"), ("USB cable", 1, "Through the right wall into the Arduino")]
    holes = [("Window for the screen", f"{p.FRONT.window[0]:g} × {p.FRONT.window[1]:g}", "Display front"), ("4 holes for the push pins", f"Ø {p.FRONT.pin[0] + 2 * p.FRONT.pin_gap:g}", "Display front"), ("USB opening", "14.5 × 13.5", "USB plate, right wall"), ("Hole for the gland", f"Ø {p.PLATE.gland_hole:g}", "Gland plate, rear wall"),
             (f"{slots} air slots", f"{V.slot:g} wide, 28–30 high", "Front, rear (two rows) and both sides"), ("5 V jack", "you drill it later", "USB plate")]
    row = "".join(figure(f, t) for f, t in ((files["display"][3], "Front: window and push pins"), (files["end"][0], "Right wall: USB opening and air slots"), (files["plates"][3], "Rear wall: cable gland, only for 220 V")))
    out.append(page("Parts 3: screws, nuts, cables, openings", f"<div class='strip n3'>{row}</div><div class=cols><div class=wide>{table(('Hardware', 'Pieces', 'Where'), hard, 'list')}</div><div class=side>{table(('Opening', 'Size in mm', 'Where'), holes, 'list')}</div></div>", f"{metal + nylon} screws · {len(F.ALL_NUTS)} nuts"))
    return out


def place_pages(files):
    """Exploded view, final positions and connections."""
    out = [page("Exploded view", f"<img class=big src='{files['explode'][1]}'><p class=quiet>{len(F.PIECES)} parts: {len(F.PRINTS)} prints, {len(F.ALL_SCREWS) + len(F.NYLON)} screws, {len(F.ALL_NUTS)} nuts, 6 electronic parts, the cable gland with its nut, and the USB plug.</p>", f"scene {NUMBER['explode']}")]
    assert len(F.PIECES) == len(F.PRINTS) + len(F.ALL_SCREWS) + len(F.NYLON) + len(F.ALL_NUTS) + 6 + 2 + 1
    seat = [("Left tray", "left tray", "Flat, on 5 legs"), ("Main board", "Aurelia board", "Power Input and Outputs to the rear"), ("AC detector", "AC detector", "220 V side to the left"), ("Red cover", "mains cover", "Open side down"), ("Right tray", "right tray", "Flat, on 6 legs"),
            ("Relay board", "Relay board", "Signal pins to the right"), ("Arduino Mega", "Arduino Mega", "USB socket to the right wall"), ("Breadboard", "Breadboard", "Long side along the front"), ("Display card", "display card", "Upright, screen to the front"), ("Cable gland", "cable gland", "Through the rear wall"),
            ("USB plug", "USB plug", "Through the right wall"), ("Beam", "beam", "From front to rear, in the middle")]
    rows = [(f"<b>{n}</b><br><i>{turn}</i>", *(span(a, b) for a, b in zip(*room([key])))) for n, key, turn in seat]
    low, high = room([n for s in F.SIDES for n in [f"lid {s}"]])
    rows.append(("<b>Lid</b><br><i>Ribs down</i>", *(span(a, b) for a, b in zip(low, high))))
    out.append(page("Where everything sits", f"<div class=cols><div class=plan>{figure(files['plan'][0])}<p class=quiet>From above, without lid, beam and red cover.</p><ul><li>All numbers are in mm, from the inner corner at the front left. The outside of the box starts at −4.</li><li>Length and width of the boards come from your paper check. Their heights are estimates from photos.</li>"
                    f"<li>The place of every single part, also of each screw, is in the file parts.json beside this storyboard ({len(PARTS)} lines).</li></ul></div><div class=side2>{table(('Part, and how it is turned', 'x, from the left', 'y, from the front', 'z, above the floor'), rows, 'list seat')}</div></div>", "final positions"))
    hold = [("Front and rear wall sections", "2 pins and 3 screws on each side. The screws end in nuts"), ("Left and right half", "4 pins and 6 screws, from the right half into nuts"), ("Floor", "4 straps and 2 middle feet under the seams, 12 screws from inside"), ("Corner feet", "Pressed into the corner posts"),
            ("Display card on the display front", "4 posts and 4 screws from behind. The push pins sit between card and front"), ("Display front, USB plate, gland plate", "4 screws each, from outside"), ("Cable gland", "Its own nut, from inside"), ("Legs under the trays", "Six-sided pegs, pressed in from below"),
            ("Main board and AC detector", "A corner stop sets the place, 4 nylon screws hold"), ("Relay board", "A hook at the left, a corner stop, 2 screws at the right"), ("Arduino", "2 hooks at the rear edge, 2 clamps with a screw each at the front edge"), ("Breadboard", "Clicks in between 4 springs and 4 stops"),
            ("Trays in the box", "3 screws each, into small blocks on the floor"), ("Red cover", "4 screws, at the bottom of four tubes. One is nylon"), ("Beam", "Lies on two wall posts, 1 screw at each end"), ("Front and rear part of a lid half", "2 screws into nuts, from below"),
            ("Lid on the box", "8 screws from above: 4 into nuts in the corners, 4 into nuts in the beam"), ("USB cable", "Goes through the closed wall, straight into the Arduino")]
    close = "".join(figure(f, t) for f, t in files["close"])
    out.append(page("How the parts hold together", f"<div class=cols><div class=wide>{table(('Connection', 'What holds it'), hold, 'list')}</div><div class=close>{close}</div></div>", f"{len(hold)} connections"))
    return out


def order_pages(done):
    """The order as a drawing, and the list of everything that depends on something else."""
    found = {sign: sorted((q, m.key) for s in F.SCENES[4:] for m in s.moves for q, text in m.needs.items() if text[0] == sign) for sign in F.KINDS}
    assert pairs(MUST) == found["!"] and pairs(EASIER) == found["~"], "the lists here and film_plan.py are different"
    links = [v for k, v in done.items() if k.startswith("links")]
    tested, easier, holds, skipped = (sum(len(v["must"]) for v in links), sum(len(v["easier"]) for v in links), sum(v["holds"] for v in links), sum(len(v["skipped"]) for v in links))
    assert (tested + skipped, easier, holds) == tuple(len(found[k]) for k in "!~=")
    notes = [("Two people can work at the same time", "One builds the box, steps 1 to 6. The other one fills the trays, steps 7 to 9. From step 10 on, everything comes together."), ("The display can wait", "No other step needs step 5. The film shows it early, because it is easier while the walls are open."),
             ("USB comes last", "Only in the film, to show that it works with the lid closed. You can plug it in and out at any time.")]
    first = page("The order", f"<div class=order>{order_picture()}</div><p class=key><span class=dark></span>this order is a must, or one part holds the other<span class=dash></span>only easier in this order</p><div class=read>{''.join(f'<div><h3>{a}</h3><p>{b}</p></div>' for a, b in notes)}</div>", f"{len(F.STEPS)} steps")
    second = page("What depends on what", f"<div class=cols><div class=half><h3>This order is a must</h3>{table(('First', 'Then', 'Because'), [r[:3] for r in MUST], 'list')}</div><div class=half><h3>Only easier in this order</h3>{table(('First', 'Then', 'Because'), [r[:3] for r in EASIER], 'list')}"
                  f"<h3>One part holds the other</h3><p>{holds} more links are clear without a test: a screw comes after the part that it holds, and the cable gland comes before the mains cable.</p><h3>How we know</h3><p>The computer tried every link the wrong way round. {tested} musts fail then: the part hits something, or the screwdriver can't get in. All {easier} others also work the other way round. "
                  f"{many(skipped, 'link')} can't be tested, because a cable bends: the mains cable before the red cover.</p></div></div>", f"{tested + skipped + easier + holds} links")
    return [first, second]


def check_pages(files, done):
    """The movement check, and what is missing."""
    moves, metal, nylon = done["order"]["moves"], len(F.ALL_SCREWS), len(F.NYLON)
    looks = sum(v["looks"] for k, v in done.items() if k.startswith("way "))
    screws, lean = sum(v["screws"] for k, v in done.items() if k.startswith("tool ")), max(v["lean"] for k, v in done.items() if k.startswith("tool "))
    links = [v for k, v in done.items() if k.startswith("links")]
    tested, easier, plant = sum(len(v["must"]) for v in links), sum(len(v["easier"]) for v in links), done["planted"]
    assert screws == metal + nylon, (screws, metal + nylon)
    sight = [v for k, v in done.items() if k.startswith("sight ")]
    assert {m for v in sight for m in v["hidden"]} == {"nuts side", "pins side", "screws right", "screws middle", "left legs", "right legs", "left tray screws"}, "other parts are hidden now: change the sentence below"
    result = [("Free way", f"All {moves - 1} movements of stiff parts, in steps of 2 mm or less, the last 12 mm in steps of 0.5 mm: {looks:,} moments", "No part cuts into another one"), ("Screwdriver", f"All {screws} screws, with the parts that are there at that moment. Shaft 80 long, 5 thick", f"Reaches every screw. At the wall seams and inside the lid it leans up to {lean}°"),
              ("Order", f"{done['order']['links']} links “this first, then that”", "No part comes too early, every part ends in its place"), ("Wrong order", f"{tested + easier} links, the other way round", f"{tested} fail, as they should. {easier} are only easier"),
              ("Test of the test", f"{plant['of']} mistakes on purpose, for example the Arduino straight down, or a tray through the front wall", f"{plant['found']} of {plant['of']} found"), ("Exploded view", "46 moments, all parts at the same time", "No part runs through another one, except two boards at their hooks"),
              ("What one sees", f"The whole film, 4 looks a second: {sum(v['looks'] for v in sight):,} names and size lines, and every movement", "Nothing lies on top of a text, and no name points at a hidden part. Some nuts, pins, screws and legs go in behind a wall or a tray. The same scene shows others of the same kind")]
    first = page("Is every movement possible?", f"<div class=cols><div class=wide>{table(('Check', 'What the computer did', 'Result'), result, 'list big')}<h3>What these checks can't see</h3><ul><li><b>Your real boards.</b> In the check they are simple blocks. Length and width come from your paper check, heights from photos.</li><li><b>Real prints.</b> Plastic is never exact. Your tests with nuts, pins, the drill and the gland decide that.</li>"
                 "<li><b>Cables and hands.</b> Cables bend, and a hand needs room. Nothing was calculated for them.</li><li><b>Holes that you drill.</b> The screws of three boards go into pads without a hole. You drill them with 2.5.</li></ul></div>"
                 f"<div class='side close'>{figure(files['relays'][1], 'The relay board can’t go straight down: a hook is in the way. So it comes down 3 mm beside its place and then slides under the hook.')}{figure(files['arduino'][1], 'The Arduino goes in tilted by 5°, slides under two hooks and lies down.')}</div></div>", "checked on the computer")
    have, clips = p.SCREWS.have, p.SCREWS.clips
    gaps = [("The reference video", "The link opens only a page of the Trendyol app, and the shop page refuses automatic readers.", "It follows your written direction. If you send the video as a file, we compare both"),
            ("The real box", "Your message says “designed and printed”. As far as we know, the lab has printed only test pieces.", "It shows the 3D files, version 2"), ("Open tests", "Nuts and pins in half A3, the 2.5 drill, the cable gland, and the underside of four boards.", "If a test changes a part, we make its scenes again"),
            ("5 V jack", "You haven't chosen it. The USB plate says “5 V”, but has no hole.", "Left out"), ("Cable clips", f"{clips} clips with {clips} screws. Their places depend on your cables.", "Left out"),
            ("Wires between the boards", "No cable routes are designed. The real box will have many more cables.", "Shows only the mains and the USB cable"), ("Small parts on the breadboard", "The LCA710 chip and its resistors. We have no 3D files of them.", "Shows the breadboard empty"),
            ("The boards", "Simple shapes with your photos on top. Heights are estimates, the rear side of the display card is plain green.", "Close-ups stay above the boards"), ("Drilled holes", "You drill the holes for ten board screws. The thin posts in the wall openings only help the printer, and you cut them out.", "Shows neither the drill nor the posts"),
            ("Screws", f"The box needs {metal + clips} metal and {nylon} nylon screws. You have {have} metal ones.", "Shows all of them"), ("220 V", "The order of the mains wires and the earth are open. A qualified person must check the box before it gets power.", "The screen is dark while the box is built")]
    facts = [("Shape and place of the parts", "box_together.py and its part files, state of 2 January 2027. Your print files come from the same parts"), ("Sizes", "params.py. Every number there says: lab, data sheet, photo estimate or assumed"), ("Boards", "Your paper check and photos.pdf"),
             ("Prints, plastic, screws", "print_plan.md and STATUS.md"), ("What the boards do", "PROJECT_OVERVIEW.md, the wiring map of the bench, and the enclosure prompt")]
    second = page("Missing or not clear", table(("What", "What we know", "What the film does"), gaps, "list gaps") + f"<h3 class=later>Where the facts come from</h3>{table(('What', 'File'), facts, 'list gaps')}<p class=quiet>We only read these files. No engineering file was changed for the film. Pictures from before 2 January show one row of air slots in the rear wall. The 3D file and the film have two.</p>", f"{len(gaps)} points")
    return [first, second]


def plan_page(done):
    """Length, production and computer."""
    S, t = F.SCENES, TIMING
    pictures, steps = int(F.LENGTH * F.FPS), sum(s.take for s in S if s.key in F.STEPS)
    hours = pictures * t["second"] / 3600
    short = (1, 2, 4, 14, 15, 17, 18)
    have = [("Blender 5.2", "Runs as a part of Python. Nothing to install"), ("Graphics card", "RTX 3050 Laptop, 4 GB. It makes the pictures and removes the noise"), ("Processor, memory", "Ryzen 5 5600H with 6 cores, 24 GB"), ("Free disk", f"56 GB. The film needs about {t['gigabyte']} GB while it is made"),
            ("MP4 file", f"Blender writes it. Tested with {t['mp4']}"), ("Not there", "A video editor and the ffmpeg program. We don't need them")]
    plan = [("1", "Draft film", "Small and fast, with all texts. You check speed, order and words"), ("2", "Your changes", "Cheap now, expensive later"), ("3", "Final pictures", f"{pictures:,} pictures, 1920 × 1080. Measured: {t['second']:.1f} s for one, so about {hours:.1f} hours. That is one night. It can stop and go on later"),
            ("4", "Texts and film file", "Names, sizes, step bar, soft cuts. One MP4 file, H.264, 30 pictures per second"), ("5", "Last check", "Every scene against the 3D files and this storyboard")]
    return page("How long, and how we make it", f"<div class=cols><div class=wide><h3>Recommended length: {minutes(F.LENGTH)} min</h3><p>The {len(F.STEPS)} steps with their {done['order']['moves']} movements take {minutes(steps)}, about {steps / len(F.STEPS):.0f} s for a step. That is enough time to see every movement and to read its names. Shorter, and nobody can follow the screws. Longer, and it gets slow.</p>"
                f"<p>For a screen at an exhibition, scenes {', '.join(map(str, short[:-1]))} and {short[-1]} alone make a short version of {sum(S[i - 1].take for i in short):g} s from the same pictures.</p>"
                f"<h3 class=later>The steps of the production</h3>{table(('', 'Step', 'What happens'), plan, 'list big')}</div><div class=side><h3>This computer can do it</h3>{table(('What', 'Result'), have, 'list')}<h3 class=later>Light: three lamps in every scene</h3>{light_picture()}"
                "<p class=small>The lamps are large and soft. They don't move during a scene. Scene 8 has one more lamp from below. Background: light grey. No logo, no voice, and no music planned.</p></div></div>", f"{pictures:,} pictures")


def light_picture():
    lamp = lambda x, y, n, c: f"<line x1='{x}' y1='{y}' x2='200' y2='72' stroke='#f0b429' stroke-width='1.4' stroke-dasharray='4 4'/><circle cx='{x}' cy='{y}' r='15' fill='{c}' stroke='#1d2430' stroke-width='1.2'/><text x='{x}' y='{y + 30}' text-anchor='middle'>{n}</text>"
    return "<svg class=lamps viewBox='0 0 400 172'>" + lamp(88, 120, "main light: 48° left, 46° high", "#ffe9a8") + lamp(330, 112, "weak light: 62° right", "#fff6da") + lamp(246, 18, "", "#ffe9a8") + \
        "<text x='268' y='22'>edge light: behind</text><rect x='160' y='50' width='80' height='46' rx='4'/><text x='200' y='77' text-anchor='middle'>box</text><path d='M190,150 h20 v14 h-20 z M195,150 l5,-7 l5,7 z' fill='#1d2430'/><text x='218' y='163'>camera</text></svg>"


def analysis(files, done):
    first = page("", "", cls="cover")                                                                                 # it gets its words at the end, when the page numbers are known
    where, out = [], [first]
    for name, pages in (("The film on one page", [film_pages(files)]), ("Parts", part_pages(files)), ("Exploded view, places, connections", place_pages(files)), ("Order", order_pages(done)), ("Check, missing facts", check_pages(files, done)), ("Length and production", [plan_page(done)])):
        where.append((name, f"{len(out) + 1}–{len(out) + len(pages)}" if len(pages) > 1 else len(out) + 1))
        out += pages
    where.append((f"The {len(F.SCENES)} scenes", f"{len(out) + 1}–{len(out) + len(F.SCENES)}"))
    facts = [(minutes(F.LENGTH), "minutes, recommended"), (len(F.SCENES), "scenes"), (len(F.STEPS), "assembly steps"), (len(F.PIECES), "parts, and 2 cables"), (done["order"]["moves"], "movements")]
    words = f"<div class=clean><img src='{files['clean']}'></div><div class=front><h1>Assembly film</h1><h2>HIL bench box<br>Analysis and storyboard</h2><div class=facts>{''.join(f'<div><b>{a}</b>{b}</div>' for a, b in facts)}</div><div class=where>{''.join(f'<div><span>{a}</span><span>{b}</span></div>' for a, b in where)}</div>" \
            f"<p>{DAY}. The film itself is not made yet.</p><p>Every picture is made on the computer from the 3D files, with your photos on the boards. It is no photo, and no proof that the real parts fit.</p></div>"
    out[0] = first.replace("<footer>", words + "<footer>", 1)
    return out


STYLE = """
@page{size:297mm 210mm;margin:0}*{box-sizing:border-box}body{margin:0;font:400 9.1pt/1.38 'Segoe UI',sans-serif;color:#1d2430}p{margin:0 0 1.6mm}
.page{position:relative;width:297mm;height:210mm;padding:11mm 12mm 12mm;overflow:hidden;page-break-after:always;background:#fff}
h1,h2,h3,th,.tag,.no,figcaption b,.facts b{font-family:Bahnschrift,'Segoe UI',sans-serif}header{display:flex;align-items:baseline;gap:4mm;border-bottom:.5mm solid #1d2430;padding-bottom:1.8mm;margin-bottom:4mm}
header h1{font-size:19pt;font-weight:600;margin:0;flex:1}.no{font-size:19pt;font-weight:600;color:#2f7de1}.tag{font-size:10.5pt;color:#5b6573}.tag b{color:#1d2430}
h3{font-size:10.5pt;font-weight:600;margin:3.2mm 0 1.2mm}h3:first-child{margin-top:0}h3.later{margin-top:6mm}footer{position:absolute;left:12mm;right:12mm;bottom:5mm;display:flex;justify-content:space-between;color:#8b95a1;font-size:7.5pt}
table{border-collapse:collapse;width:100%;font-size:8.5pt;line-height:1.3}th{text-align:left;font-weight:600;color:#2f7de1;border-bottom:.35mm solid #2f7de1;padding:0 2mm .8mm 0;font-size:8.6pt;vertical-align:bottom}td{border-bottom:.2mm solid #dfe3e8;padding:1mm 2mm 1mm 0;vertical-align:top}
td i,dd i,figcaption i{font-style:normal;color:#5b6573}.moves td:nth-child(3),.moves td:nth-child(4),.seat td:nth-child(n+2){white-space:nowrap}.moves td:nth-child(1){width:42%}.tight td{padding:.55mm 2mm .55mm 0;font-size:8pt;line-height:1.24}.big td{font-size:9.1pt;padding:1.5mm 3mm 1.5mm 0}.big td:first-child,.gaps td:first-child{font-weight:600;white-space:nowrap}
.gaps td{padding:1.15mm 4mm 1.15mm 0;font-size:8.8pt}.seat td{padding:.85mm 2mm .85mm 0}img{display:block;width:100%}figure{margin:0}figcaption{font-size:7.8pt;color:#5b6573;padding-top:.6mm}.strip{display:grid;gap:3mm;margin-bottom:3.5mm}.strip img,.cards img,.tiles img,.close img,.side figure img,.plan img{border:.2mm solid #d3d9df;border-radius:1mm}
.n2{grid-template-columns:1fr 1fr}.n3{grid-template-columns:repeat(3,1fr)}.n4{grid-template-columns:repeat(4,1fr)}.n6{grid-template-columns:1fr 1fr;gap:2mm 3mm}
.cols{display:flex;gap:7mm}.wide{flex:1.42;min-width:0}.side{flex:1;min-width:0}.side2{flex:1;min-width:0}.half{flex:1;min-width:0}.plan{flex:1.5;min-width:0}dl{flex:1;margin:0;font-size:8.7pt;min-width:0}dt{font:600 9.2pt Bahnschrift,'Segoe UI',sans-serif;color:#2f7de1;break-after:avoid}dd{margin:0 0 1.7mm;break-inside:avoid}.parts{margin:0 0 .8mm;font-size:8.6pt}
.three .wide{flex:1}.three dl{flex:2;columns:2;column-gap:7mm}.quiet{color:#5b6573;font-size:8.6pt;margin:1.5mm 0}.small{font-size:8.4pt}ul{margin:0;padding-left:4.2mm}li{margin-bottom:.9mm}.tiles{display:grid;grid-template-columns:repeat(6,1fr);gap:3.5mm 3mm}.tiles figcaption{font-size:8pt;line-height:1.25;padding-top:.8mm;color:#1d2430}.tiles b{color:#2f7de1;font-size:9.5pt}.tiles span{display:block;color:#5b6573}
.acts{display:flex;gap:1.2mm;margin-top:5mm}.acts p{font-size:8pt;line-height:1.3;margin:1mm 0 0;color:#5b6573}.bar{display:flex;gap:.5mm}.bar i{font:600 8.5pt Bahnschrift,sans-serif;text-align:center;background:#c9d1da;padding:1.3mm 0;border-radius:.6mm;min-width:0}.bar .step{background:#2f7de1;color:#fff}
.read{display:grid;grid-template-columns:repeat(3,1fr);gap:7mm;margin-top:5mm;border-top:.2mm solid #dfe3e8;padding-top:3.5mm}.read p{font-size:8.7pt;margin:0}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:5mm}.cards figcaption{font-size:8.8pt;line-height:1.36;padding-top:1.2mm;color:#1d2430}.cards b{font-size:11pt}
.close{flex:none;width:86mm}.close figure{margin-bottom:2.6mm}.close figcaption{font-size:8.3pt}.cover{padding:0}.clean{position:absolute;left:86mm;top:0;width:211mm;height:210mm}.clean img{width:100%;height:100%;object-fit:cover}.front{position:absolute;left:0;top:0;bottom:0;width:86mm;background:#1d2430;color:#fff;padding:17mm 10mm 10mm}
.front h1{font-size:30pt;line-height:1.05;margin:0 0 3mm;font-weight:600}.front h2{font-size:13.5pt;line-height:1.35;font-weight:400;margin:0 0 7mm;color:#a9c8f5}.facts div{display:flex;align-items:baseline;gap:3mm;border-top:.2mm solid #46505f;padding:1.3mm 0;font-size:10pt;color:#cfd6df}.facts b{font-size:16pt;font-weight:600;color:#fff;min-width:17mm}
.where{margin:7mm 0 0;font-size:9pt;color:#cfd6df}.where div{display:flex;justify-content:space-between;padding:.45mm 0}.front p{font-size:8.6pt;color:#cfd6df;margin:5mm 0 0}.cover footer{display:none}img.big{border-radius:1mm}
svg text{font:400 11.5px 'Segoe UI',sans-serif;fill:#1d2430}svg rect{fill:#fff;stroke:#1d2430;stroke-width:1.3}svg .lane{fill:#eef2f6;stroke:none}svg .n{font:600 16px Bahnschrift,sans-serif;fill:#2f7de1;text-anchor:middle}svg .who{fill:#5b6573;font:600 12px Bahnschrift,sans-serif}path.must{fill:none;stroke:#1d2430;stroke-width:1.7}path.easier{fill:none;stroke:#9aa4b0;stroke-width:1.5;stroke-dasharray:5 4}
.order svg{display:block;width:100%;height:auto}.lamps{width:100%}.key{font-size:8.8pt;color:#5b6573;margin:2mm 0 0}.key span{display:inline-block;width:10mm;border-top:.6mm solid #1d2430;vertical-align:middle;margin:0 2mm 0 0}.key .dash{border-top:.5mm dashed #9aa4b0;margin-left:9mm}
"""
MEASURE = "<script>onload=()=>{let o=[];document.querySelectorAll('.page').forEach((p,i)=>{let b=p.getBoundingClientRect(),low=0,wide=0;p.querySelectorAll('table,dl,p,ul,img,svg,figcaption,dd').forEach(e=>{if(!e.closest('.cover')){let r=e.getBoundingClientRect();low=Math.max(low,r.bottom-b.top);wide=Math.max(wide,r.right-b.left)}});o.push((i+1)+':'+(low/96*25.4).toFixed(0)+':'+(wide/96*25.4).toFixed(0))});let c=document.querySelector('.front');o.push('cover:'+Math.round((c.scrollHeight-c.clientHeight)/96*25.4)+':0');let d=document.createElement('pre');d.id='measure';d.style.display='none';d.textContent=o.join(' ');document.body.append(d)}</script>"


# ------------------------------------------------------------------ everything together
def paint(job):
    """One picture with its texts. Several processes do this at the same time."""
    key, i, info, folder = job
    return key, i, *X.paint(next(s for s in (*F.SCENES, F.PLAN) if s.key == key), i, info, folder)


def main(folder):
    done = checks()
    work = folder / "book"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    files, full, clash, jobs = {}, {}, [], []
    for s in (*F.SCENES, F.PLAN):
        info = json.loads((folder / f"{s.key}.json").read_text(encoding="utf-8"))
        assert [round(q["t"], 3) for q in info] == [round(f * s.take, 3) for f in s.frames], f"{s.key}: pictures of an older plan"
        jobs += [(s.key, i, q, folder) for i, q in enumerate(info)]
    with ProcessPoolExecutor(5) as pool:
        for key, i, picture, bad in pool.map(paint, jobs):
            bad = [b for b in bad if key != "plan" or not b.endswith("cross")]                   # from above, the 300 mm arrow has to cross the lines of the names
            clash += [(key, i, *bad)] if bad else []
            name = f"{key.replace(' ', '_')}_{i}.jpg"
            full[key, i] = picture
            wide = 1920 if key in ("explode", "plan") else 1400 if len([j for j in jobs if j[0] == key]) < 3 else 1100
            picture.resize((wide, wide * 9 // 16), Image.LANCZOS).save(work / name, quality=88)
            files.setdefault(key, []).append(name)
    if clash:
        print("texts that touch:", clash)
    Image.alpha_composite(X.backdrop(), Image.open(folder / "explode_1.png").convert("RGBA")).convert("RGB").crop((448, 0, 1528, 1075)).save(work / "clean.jpg", quality=92)
    files["clean"] = "clean.jpg"
    for name, source in (("close_hook", "relays_1_inset"), ("close_clip", "arduino_1_inset")):
        near = Image.alpha_composite(X.backdrop(640, 640), Image.open(folder / f"{source}.png").convert("RGBA")).convert("RGB")
        near.crop((0, 130, 640, 490)).save(work / f"{name}.jpg", quality=90)
    files["close"] = [(files["joint"][0], "A wall seam: three nuts and two pins, seen from inside"), ("close_hook.jpg", "The hook of the relay board (orange) lies over its edge"), ("close_clip.jpg", "One of the two hooks (blue) that hold the Arduino")]
    pages = analysis(files, done) + [scene_page(s, files[s.key], done) for s in F.SCENES]
    (work / "book.html").write_text(f"<!doctype html><html lang=en><meta charset=utf-8><title>Assembly film: analysis and storyboard</title><style>{STYLE}</style>{''.join(pages)}{MEASURE}</html>", encoding="utf-8")
    run = lambda *w: subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={work / 'edge'}", *w, (work / "book.html").as_uri()], capture_output=True, encoding="utf-8", errors="replace", timeout=150).stdout
    low = re.search(r'id="measure"[^>]*>([^<]*)', run("--dump-dom", "--virtual-time-budget=4000"))
    deep = [q for q in low.group(1).split() if not q.startswith("cover") and (int(q.split(":")[1]) > 202 or int(q.split(":")[2]) > 286) or q.startswith("cover") and q != "cover:0:0"] if low else ["not measured"]
    print("pages that are too full (page:lowest mm:widest mm):", deep or "none")
    pdf = F.OUT / FILE
    run("--no-pdf-header-footer", f"--print-to-pdf={pdf}")
    full["explode", 1].save(F.OUT / "exploded_view.png", optimize=True)
    full["plan", 0].save(F.OUT / "top_view.png", optimize=True)
    overview(full)
    print(f"wrote {pdf.name} ({pdf.stat().st_size / 1e6:.1f} MB, {len(pages)} pages), exploded_view.png, top_view.png and storyboard_overview.png")


def overview(full):
    """All scenes on one picture."""
    from PIL import ImageDraw
    w, h, gap, top = 620, 349, 26, 120
    sheet = Image.new("RGB", (6 * w + 7 * gap, top + 3 * (h + 78) + gap), "white")
    d = ImageDraw.Draw(sheet)
    d.text((gap, 34), "The assembly film on one page", font=X.font(50, 600), fill=X.INK)
    d.text((sheet.width - gap, 46), f"{len(F.SCENES)} scenes · {minutes(F.LENGTH)} min", font=X.font(36, 400), fill=X.SOFT, anchor="ra")
    for i, s in enumerate(F.SCENES):
        x, y = gap + i % 6 * (w + gap), top + i // 6 * (h + 78)
        sheet.paste(full[s.key, min(KEY.get(s.key, 0), len(s.frames) - 1)].resize((w, h), Image.LANCZOS), (x, y))
        d.rectangle((x, y, x + w - 1, y + h - 1), outline="#d3d9df")
        d.text((x, y + h + 12), str(i + 1), font=X.font(32, 600), fill=X.BLUE)
        d.text((x + 46, y + h + 12), {"box": "The finished box", "end": "Finished box", "arduino": "Arduino and breadboard", "relays": "Relay board"}.get(s.key, s.title), font=X.font(28, 600), fill=X.INK)
        d.text((x + w, y + h + 16), f"{clock(START[s.key])} · {s.take:g} s", font=X.font(24, 350), fill=X.SOFT, anchor="ra")
    sheet.save(F.OUT / "storyboard_overview.png", optimize=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
