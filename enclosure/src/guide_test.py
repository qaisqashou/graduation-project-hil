"""Tests the finished assembly guide in a real browser, with mouse and keyboard, like a person uses it.

uv run --with playwright --with pillow --with numpy python enclosure/src/guide_test.py            all parts, three at the same time: about 100 seconds
   ... guide_test.py buttons save                                                                 only these parts

It opens enclosure/out/07_assembly_guide/assembly_guide.html in Edge without a window, offline, and with a new empty browser profile, so your own progress stays as it is.
Each part also gets a planted mistake where that is possible: a test that can't fail has shown nothing.
"""
import io
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE.parent / "out/07_assembly_guide/assembly_guide.html"
ARGS = ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"]
RESULT = {"pass": 0, "fail": 0}


def ok(good, text):
    RESULT["pass" if good else "fail"] += 1
    print(("PASS  " if good else "FAIL  ") + text, flush=True)
    return bool(good)


class Window:
    """One browser window with the guide. Everything that the page asks for or complains about is kept."""
    def __init__(self, p, size=(1536, 730), profile=None, start=True, query=""):
        self.asked, self.wrong = [], []
        if profile:
            self.context = p.chromium.launch_persistent_context(str(profile), channel="msedge", headless=True, args=ARGS, viewport={"width": size[0], "height": size[1]}, accept_downloads=True)
            self.close = self.context.close
        else:
            b = p.chromium.launch(channel="msedge", headless=True, args=ARGS)
            self.context = b.new_context(viewport={"width": size[0], "height": size[1]}, accept_downloads=True)
            self.close = b.close
        self.context.set_offline(True)
        self.context.add_init_script("Clipboard.prototype.writeText = async t => { window.copied = t }")          # the clipboard of this computer is not touched
        self.page = self.context.new_page()
        self.page.on("request", lambda r: self.asked.append(r.url))
        self.page.on("console", lambda m: self.wrong.append(m.text) if m.type in ("error", "warning") else None)
        self.page.on("pageerror", lambda e: self.wrong.append(str(e)))
        self.open(query)
        if start and self.page.locator("#start").is_visible():
            self.page.click("#start")

    def open(self, query=""):
        self.page.goto(PAGE.as_uri() + query)
        self.page.wait_for_selector("body.ready", state="attached", timeout=60000)
        self.page.wait_for_timeout(700)

    def js(self, code, *args):
        return self.page.evaluate(code, *args)

    def rest(self, ms=450):
        self.page.wait_for_timeout(ms)

    def quiet(self):
        """Waits until the camera stands still and nothing plays."""
        self.page.wait_for_function("() => !guide.stage.flight && !guide.S.playing && !guide.S.blast", timeout=40000)
        self.page.wait_for_timeout(60)

    def eye(self):
        """Direction, distance and aim of the camera."""
        return self.js("() => { const c = guide.stage.camera.position, a = guide.stage.controls.target, d = c.clone().sub(a); return {way: d.clone().normalize().toArray(), far: d.length(), aim: a.toArray()} }")

    def seen(self):
        return self.js("() => [...guide.stage.parts.values()].filter(p => p.root.visible).map(p => p.name)")

    def spot(self, name):
        """Where the head of a part is on the screen, and what the mouse hits there."""
        return self.js("""n => { const g = guide, s = g.stage, q = g.D.parts[n], w = g.D.drivers[n], p = w ? w.top : q.low.map((v, i) => (v + q.high[i]) / 2), r = s.canvas.getBoundingClientRect()
            const v = s.camera.position.clone().set(...p).applyMatrix4(s.parts.get(n).root.matrix.clone().multiply(s.camera.matrix.clone().makeTranslation(...s.parts.get(n).at.map(k => -k)))).project(s.camera)
            const at = {clientX: r.left + (v.x + 1) / 2 * r.width, clientY: r.top + (1 - v.y) / 2 * r.height}; return [at.clientX, at.clientY, s.hit(at)] }""", name)


# ------------------------------------------------------------------ 1. the movements in the app are the ones that were checked
def poses(w):
    import random
    import numpy as np
    sys.path.insert(0, str(HERE))
    import film_plan as F
    import guide_plan as G
    plan = w.js("() => guide.D.plan")
    ok(plan == F.fingerprint(), f"the app was built from the plan of today ({plan})")
    dice, places, moments, rows = random.Random(7), F.Poses(), [], []
    for i, s in enumerate(G.SCENES):
        for t in [0, s.take, *(dice.uniform(0, s.take) for _ in range(5)), *(m.at + dice.uniform(0.1, 0.9) * m.take for m in s.moves)]:
            moments.append([i, round(t, 4)])
    got = w.js("""list => list.map(([i, t]) => { const s = guide.STEPS[i], P = guide.stage.poses; return s.shows.map(n => [P.there(s, n, t), ...P.pose(s, n, t)]) })""", moments)
    worst, most, count, tight, blind = 0.0, 0.0, 0, None, 0
    for (i, t), mine in zip(moments, got):
        s = G.SCENES[i]
        for n, q in zip(s.shows, mine):
            want = np.asarray(places.pose(s, n, t), float).reshape(4, 4)
            have = np.asarray(q[1:], float).reshape(4, 4)
            box = places.parts[n]
            far = max(float(np.abs((want - have) @ np.array([x, y, z, 1.0]))[:3].max()) for x in (box["low"][0], box["high"][0]) for y in (box["low"][1], box["high"][1]) for z in (box["low"][2], box["high"][2]))
            if far > worst:
                worst, tight = far, (s.key, n, t)
            gap = abs(places.there(s, n, t) - q[0])
            most, count = max(most, gap), count + 1
    ok(worst < 0.02, f"{count:,} places of parts at {len(moments)} moments are the same in the app and in the checked plan: at most {worst:.4f} mm apart{'' if worst < 0.02 else f', at {tight}'}")
    ok(most < 0.02, f"a part comes and goes at the same moment: at most {most:.3f} apart")
    far = w.js("() => { const s = guide.STEPS[13], m = s.moves.find(q => q.key === 'main board'), P = guide.stage.poses, t = m.at + m.take / 2, a = P.pose(s, 'Aurelia board', t)[11]; m.at += 0.3; const b = P.pose(s, 'Aurelia board', t)[11]; m.at -= 0.3; return Math.abs(a - b) }")
    ok(far > 1, f"planted mistake, a movement that starts 0.3 s late: {far:.0f} mm apart, so this test would see it")


# ------------------------------------------------------------------ 2. every function that was asked for, with mouse and keys
def buttons(w):
    page, js = w.page, w.js
    near = lambda a, b, by=0.02: all(abs(x - y) < by for x, y in zip(a, b))
    now = lambda: js("() => [guide.S.step + 1, guide.S.t, guide.S.playing]")
    doing = lambda: js("() => [...document.querySelectorAll('#right .do li')].findIndex(e => e.classList.contains('on')) + 1")

    # next, previous
    page.click("[data-step='14']")
    first = js("() => [guide.stage.flight ? guide.stage.flight.d0 / guide.stage.flight.d1 : 0, guide.S.t]")
    w.rest(700)
    still = js("() => [Boolean(guide.stage.flight), guide.S.t]")
    ok(first[0] > 2.5 and first[1] == 0 and still == [True, 0], f"a step that starts with a close-up first shows the whole part, {first[0]:.1f} times as far away, and nothing moves before the camera is there")
    page.click("#next")
    w.rest(200)
    ok(now()[0] == 14 and doing() == 2, "Next goes to the next instruction")
    page.click("#back")
    w.rest(200)
    ok(now()[0] == 14 and doing() == 1, "Back goes to the instruction before")
    page.click("#nextstep")
    ok(now()[0] == 15, "Step after")
    page.click("#prevstep")
    ok(now()[0] == 14, "Step before")
    for _ in range(4):
        page.keyboard.press("ArrowRight")
    ok(doing() == 5, "the arrow key goes through the instructions")
    page.keyboard.press("ArrowRight")
    ok(now()[0] == 15 and doing() == 1, "after the last instruction comes the next step")
    page.keyboard.press("PageUp")
    ok(now()[0] == 14, "Page Up goes one step back")

    # play, pause, replay, speed
    page.click("#right .do li[data-do='3']")
    w.rest(900)
    a = now()
    page.click("#play")
    b = now()
    w.rest(350)
    c = now()
    ok(a[2] and not b[2] and abs(b[1] - c[1]) < 1e-6, "Play moves the part, and Pause stops it")
    page.click("#play")
    w.rest(500)
    d = now()
    ok(d[2] and d[1] > c[1] + 0.2, "Play goes on from there")
    page.click("#replay")
    w.rest(150)
    e = now()
    ok(e[2] and e[1] < d[1], "Again starts the instruction from its beginning")
    w.quiet()
    ok(doing() == 4 and abs(now()[1] - js("() => guide.STEPS[13].do[3].end")) < 0.05, "it stops by itself at the end of the instruction, and waits for you")
    page.select_option("#speed", "2")
    page.click("#replay")
    w.rest(700)
    fast = now()[1] - js("() => guide.STEPS[13].do[3].at")
    page.select_option("#speed", "0.25")
    page.click("#replay")
    w.rest(700)
    slow = now()[1] - js("() => guide.STEPS[13].do[3].at")
    ok(fast > 3 * slow > 0, f"the speed can be changed: {fast:.2f} s against {slow:.2f} s of film in the same time")
    page.select_option("#speed", "1")
    page.keyboard.press("Space")
    w.quiet()

    # camera: turn, move, zoom, views
    box = page.locator("#view").bounding_box()
    x, y = box["x"] + box["width"] * 0.82, box["y"] + box["height"] * 0.5
    a = w.eye()
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x - 160, y - 60, steps=5)
    page.mouse.up()
    b = w.eye()
    ok(not near(a["way"], b["way"]) and near(a["aim"], b["aim"]) and abs(a["far"] - b["far"]) < 0.5, "the left mouse button turns the picture")
    page.mouse.move(x, y)
    page.mouse.down(button="right")
    page.mouse.move(x - 120, y + 40, steps=5)
    page.mouse.up(button="right")
    c = w.eye()
    ok(near(b["way"], c["way"]) and not near(b["aim"], c["aim"], 1), "the right mouse button moves the picture")
    page.mouse.wheel(0, -400)
    w.rest(200)
    d = w.eye()
    ok(d["far"] < c["far"] * 0.95, "the wheel zooms in")
    page.click("button[aria-label='Zoom out']")
    w.quiet()
    ok(w.eye()["far"] > d["far"] * 1.1, "the minus button zooms out")
    ok(page.locator("#own").is_visible(), "the button back to the guide view appears")
    page.click("#own")
    w.quiet()
    ok(near(w.eye()["way"], a["way"]) and not page.locator("#own").is_visible(), "it brings the guide view back")
    for name, want in {"Top": (0, 0, 1), "Bottom": (0, 0, -1), "Front": (0, -1, 0), "Rear": (0, 1, 0), "Left": (-1, 0, 0), "Right": (1, 0, 0)}.items():
        page.click(f"#bar button:text-is('{name}')")
        w.quiet()
        way = w.eye()["way"]
        ok(near(way, want, 0.08), f"view {name}: the camera looks from {[round(v, 2) for v in way]}")
    page.keyboard.press("0")
    w.quiet()

    # exploded view
    page.click("[data-step='30']")
    w.quiet()
    js("() => guide.go(29, 0, {play: false, t: guide.STEPS[29].take})")
    size = lambda: js("() => { const b = guide.stage.bounds; return b.max.clone().sub(b.min).length() }")
    a = size()
    page.click("#explodebutton")
    w.quiet()
    b = size()
    ok(b > 1.5 * a and js("() => guide.S.explode") == 1, f"Explode pulls the box apart: from {a:.0f} to {b:.0f} mm")
    page.keyboard.press("e")
    w.quiet()
    ok(abs(size() - a) < 1, "the key E puts it together again")
    page.click("#partsbutton")
    page.locator("#explode").fill("0.5")
    w.rest(200)
    ok(a < size() < b, "the slider Pull apart stops at every place between")
    page.locator("#explode").fill("0")

    # hide, show, see through, only this part
    page.click("[data-step='25']")
    w.quiet()
    js("() => guide.go(24, 1, {play: false, t: guide.STEPS[24].take})")
    row = page.locator("#inside li", has_text="Red cover").locator("input").first
    row.uncheck()
    ok("mains cover" not in w.seen() and "Aurelia board" in w.seen(), "a tick in the list hides the red cover")
    page.locator("#inside li", has_text="Red cover").locator("input").first.check()
    ok("mains cover" in w.seen(), "the next click shows it again")
    page.locator("#others").fill("0.2")
    thin = js("() => guide.stage.parts.get('box front left').mesh.material[0].opacity")
    ok(abs(thin - 0.2) < 0.03, "the slider Other parts makes the rest see-through")
    page.locator("#others").fill("1")
    page.click("#partsbutton")
    js("() => guide.choose('mains cover')")
    page.locator("#card input[type=range]").fill("0.3")
    thin = js("() => guide.stage.parts.get('mains cover').mesh.material[0].opacity")
    ok(abs(thin - 0.3) < 0.03, "one part alone can be see-through")
    page.click("#card button:text-is('Only this')")
    ok(w.seen() == ["mains cover"], "Only this shows one part alone")
    page.click("#card button:text-is('Show others')")
    ok(len(w.seen()) > 100, "Show others brings all parts back")
    page.keyboard.press("h")
    ok("mains cover" not in w.seen(), "the key H hides the clicked part")
    page.keyboard.press("a")
    ok("mains cover" in w.seen(), "the key A shows everything again")
    page.keyboard.press("Escape")
    ok(not page.locator("#card").is_visible(), "Escape closes the card")

    # both sliders
    page.locator("#slideall").fill("200")
    w.rest(200)
    want = js("() => { const s = guide.START; let i = 0; while (s[i + 1] <= 200) i++; return i + 1 }")
    ok(now()[0] == want and page.locator("#left li.on").get_attribute("data-step") == str(want), f"the long slider goes to any moment of the whole build: step {want}")
    page.locator("#slide").fill("2.5")
    ok(abs(now()[1] - 2.5) < 0.02, "the short slider goes to any moment of this step")
    shown = js("() => { const a = guide.stage.look.items; document.getElementById('slide').value = 0; guide.S.t = 0; guide.tick(); return a !== guide.stage.look.items }")
    ok(shown, "and the picture follows it")

    # numbers, help
    page.locator("#bar input[type=checkbox]").uncheck()
    ok(js("() => [...document.querySelectorAll('.tag')].filter(e => e.style.display !== 'none' && /^[PSNEA]\\d/.test(e.textContent)).length") == 0, "the numbers in the picture can be turned off")
    page.locator("#bar input[type=checkbox]").check()
    page.click("#help")
    ok(page.locator("#helpbox").is_visible(), "Help opens")
    page.keyboard.press("Escape")
    ok(not page.locator("#helpbox").is_visible(), "and closes")


# ------------------------------------------------------------------ 3. every step has everything that was asked for, and the colours can be seen
def steps(w):
    from PIL import Image
    import numpy as np
    page, data = w.page, w.js("() => guide.D")
    need = {"Tools", "Right way round", "Do this", "Careful", "Check before you go on", "Why now?"}
    bad = []
    for s in data["steps"]:
        page.click(f"[data-step='{s['n']}']")
        text = page.locator("#right").inner_text()
        gone = [q for q in need if q not in text]
        gone += [q for q in [s["title"], *s["tools"], s["up"], *s["warn"], *s["check"], *(d["text"] for d in s["do"])] if q not in text]
        gone += [data["ids"][n] for n in s["need"] if n != "USB cable" and data["ids"][n] not in text]
        screws = [n for n in s["need"] if " screw" in n]
        metal, soft = [n for n in screws if n not in data["nylon"]], [n for n in screws if n in data["nylon"]]
        gone += [f"{len(q)} {k}" for q, k in ((metal, "metal"), (soft, "nylon")) if q and not re.search(rf"{len(q)} × M3 × 10, (white )?{k}", text)]
        if gone or not s["warn"] or not s["check"]:
            bad.append((s["n"], gone))
    ok(not bad, f"all {len(data['steps'])} steps show their parts with numbers, screws with quantities, tools, the right way round, instructions, warnings and checks {bad or ''}")
    page.click("[data-step='1']")
    page.click(".tools summary")
    text = page.locator(".tools details").inner_text()
    gone = sorted({q for s in data["steps"] for q in s["tools"] if q != "Your hands" and q not in text})
    ok(not gone, f"step 1 lists every tool of the whole build {gone or ''}")
    used = [n for s in data["steps"] for n in s["need"]]
    ok(len({n for n in used if " screw" in n}) == 76 and len({data["ids"][n] for n in used}) == 50 + 76 + 24 + 6 + 4, "together the steps use all 50 printed parts, 76 screws, 24 nuts, 6 boards and 4 accessories")

    near = lambda im, ink, by: int((np.abs(im - np.array(ink)).sum(axis=2) < by).sum())
    w.js("() => { const c = document.querySelector('#bar input[type=checkbox]'); if (c.checked) c.click(); document.getElementById('names').style.display = 'none'; document.getElementById('legend').style.display = 'none' }")
    page.evaluate("() => document.getElementById('lines').style.display = 'none'")
    weak, looked = [], 0

    def colours(i, k, t):
        w.js("([i, k, t]) => { guide.go(i, k, {play: false, fly: false, t}); guide.stage.flight = null; guide.stage.auto = true; guide.paint(); guide.stage.draw() }", [i, k, t])
        im = np.asarray(Image.open(io.BytesIO(page.locator("#picture").screenshot())).convert("RGB")).astype(int)
        r, g, b = im[..., 0], im[..., 1], im[..., 2]
        return {"green": int(((g > r + 38) & (g > b + 24)).sum()), "blue": int(((b > r + 55) & (b > g + 30)).sum()), "yellow": int(((r > b + 90) & (g > b + 55) & (r > 150)).sum())}
    for i, s in enumerate(data["steps"]):
        for k, d in enumerate(s["do"]):
            if not d["moves"] or all(m["out"] for m in d["moves"]):
                continue
            first = d["moves"][0]
            want = "yellow" if re.search(r" (screw|nut)", first["parts"][0]) and first["parts"][0] != "gland nut" else "green"
            a = colours(i, k, first["at"] + first["take"] * 0.3)
            looked += 1
            if a[want] < 40 or a["blue"] < 12:
                weak.append((s["n"], k + 1, a))
    ok(not weak, f"in {looked} instructions with a movement the part is {'green or yellow'} and its place is blue in the picture {weak or ''}")
    a = colours(13, 3, data["steps"][13]["do"][3]["moves"][0]["at"] + 0.8)
    w.js("() => { guide.S.hidden.add('Aurelia board'); guide.paint(); guide.stage.draw() }")
    im = np.asarray(Image.open(io.BytesIO(page.locator("#picture").screenshot())).convert("RGB")).astype(int)
    left = int(((im[..., 1] > im[..., 0] + 38) & (im[..., 1] > im[..., 2] + 24)).sum())
    ok(left < a["green"] * 0.05, f"planted mistake, a hidden main board: {left} green points instead of {a['green']}")


# ------------------------------------------------------------------ 4. find a part that lies on the desk
def parts(w):
    page, js, data = w.page, w.js, w.js("() => guide.D")
    page.click("[data-tab=parts]")
    w.rest(1500)
    tiles = js("() => [...document.querySelectorAll('.tile')].map(e => [e.textContent, e.querySelector('img').naturalWidth])")
    ok(len(tiles) == len(data["kinds"]) and all(q[1] > 0 for q in tiles), f"{len(tiles)} kinds of parts, each with a picture")
    same = js("() => { const s = [...document.querySelectorAll('.tile img')].map(e => e.src); return s.length - new Set(s).size }")
    ok(same <= 1, "no two different parts have the same picture (only the clip screw looks like every other screw)")
    numbers = {v for k, v in data["ids"].items()} | set(data["more"])
    ok(len(numbers) == 50 + 6 + 6 + 82 + 24 + 5, f"{len(numbers)} numbers: 56 printed parts, 6 electronics, 82 screws, 24 nuts, 5 accessories, none twice")

    # every single number: search, Enter, and the page shows it
    wrong = []
    for v in sorted(numbers):
        js("""v => { const e = document.getElementById('search'); e.value = v; e.oninput({target: e}); document.getElementById('results').querySelector('button').click() }""", v)
        q = js("() => [guide.S.tab, guide.D.ids[guide.S.one] || '', document.getElementById('right').innerText, guide.stage.look.items.has(guide.S.one)]")
        name = data["more"].get(v) or next(k for k, x in data["ids"].items() if x == v)
        text = data["screws"][name][0] if name in data["screws"] else data["kinds"][data["kindOf"][name]]["name"]
        if q[0] != "parts" or (v not in data["more"] and q[1] != v) or text not in q[2] or not q[3]:
            wrong.append((v, q[1]))
    ok(not wrong, f"every number can be found and is shown in 3D {wrong or ''}")

    # from the part to its step
    wrong = []
    for i, k in enumerate(data["kinds"]):
        js("i => { guide.S.kind = i; guide.S.one = null; guide.S.where = 'alone'; guide.S.tab = 'parts'; guide.pages() }", i)
        page.click("#showhow")
        n = k["parts"][0]
        q = js("n => { const g = guide, s = g.STEPS[g.S.step], k = s.do.findIndex((d, j) => g.S.t < d.end && g.S.t >= d.at - 0.35), at = g.HOME[n]; return [g.S.tab, g.S.step === at.step, s.base.includes(n) || Math.max(k, 0) === at.at, s.title] }", n)
        if q[0] != "build" or not q[1] or not q[2]:
            wrong.append((k["name"], q))
    ok(not wrong, f"Show how it goes in opens the right instruction for all {len(data['kinds'])} kinds {wrong or ''}")
    two = js("() => ['Relay board', 'Arduino Mega', 'Breadboard'].map(n => { const g = guide, k = g.D.kindOf[n], at = g.HOME[n]; g.S.kind = k; g.S.one = null; g.S.tab = 'parts'; g.pages(); document.getElementById('showhow').click(); return [at.last - at.at, g.S.until === g.STEPS[at.step].do[at.last].end, g.STEPS[at.step].do[at.last].text] })")
    ok([q[0] for q in two] == [1, 1, 0] and all(q[1] for q in two) and all("hook" in q[2] for q in two[:2]), "for the relay board and the Arduino it plays both movements: down, and then under the hook")

    # by size and by name
    page.click("[data-tab=parts]")
    page.fill("#findsize", "291")
    names = page.locator(".tile").all_inner_texts()
    ok(len(names) == 1 and "Beam" in names[0], "a ruler is enough: the longest side 291 finds only the beam")
    page.fill("#findsize", "")
    page.fill("#findtext", "strap")
    names = " ".join(page.locator(".tile").all_inner_texts())
    ok("P17 to P19" in names and "P20" in names, "the word strap finds both kinds of straps")
    page.fill("#findtext", "S23")
    ok(page.locator(".tile").count() == 1 and "metal" in page.locator(".tile").first.inner_text(), "S23 finds the metal screws")
    page.fill("#findtext", "")
    page.click(".find button:text-is('To buy')")
    ok(page.locator(".tile").count() == 5, "the list To buy has five kinds")

    # click on a real screw in the picture
    page.click("[data-tab=build]")
    for step, do, list_ in ((14, 4, ["S41", "S42", "S43", "S44"]), (29, 3, ["S69", "S70", "S71", "S72", "S73", "S74", "S75", "S76"]), (9, 1, ["S13", "S19", "S24"]), (22, 3, ["S57", "S58"])):
        js("([i, k]) => { guide.go(i, k, {play: false, t: guide.STEPS[i].take}) }", [step - 1, do])
        w.quiet()
        if step == 14:
            page.click("#bar button:text-is('Top')")                        # from the side, a green plug stands in front of S43
            w.quiet()
        found = []
        for v in list_:
            name = next(k for k, x in data["ids"].items() if x == v)
            js("() => guide.choose(null)")
            x, y, hit = w.spot(name)
            js("() => { document.getElementById('names').style.visibility = 'hidden' }")
            page.mouse.click(x, y)
            js("() => { document.getElementById('names').style.visibility = '' }")
            card = page.locator("#card").inner_text() if page.locator("#card").is_visible() else ""
            found.append(v in card and data["screws"][name][0] in card)
        ok(all(found), f"a click on a screw head in step {step} says which one it is: {', '.join(list_)}")
    page.mouse.move(5, 300)
    js("() => guide.choose(null)")
    x, y, hit = w.spot("right tray screw 2")
    page.mouse.move(x, y)
    w.rest(200)
    ok("S57" in page.locator("#hover").inner_text(), "the mouse over a screw shows its number without a click")


# ------------------------------------------------------------------ 5. missing measurements and the report, then the wires
def measure(w):
    page, js, data = w.page, w.js, w.js("() => guide.D")
    page.click("[data-tab=measure]")
    w.rest(700)
    lost, asks = [], data["asks"]
    for which, views in (("ask", [(a["key"], a["view"]) for a in asks]), ("row", [(f"{i}.{j}", r["view"]) for i, g in enumerate(data["report"]) for j, r in enumerate(g["rows"]) if r["view"]])):
        page.click(f"[data-tab={'measure' if which == 'ask' else 'report'}]")
        for key, v in views:
            page.click(f"[data-{which}='{key}']")
            w.quiet()
            ends = [[a + o for a, o in zip(p, q["off"])] for q in v["sizes"] for p in (q["a"], q["b"])] + [n[1] for n in v["notes"]]
            out = js("list => list.filter(p => { const v = guide.stage.camera.position.clone().set(...p).project(guide.stage.camera); return Math.abs(v.x) > 0.99 || Math.abs(v.y) > 0.99 || v.z > 1 }).length", ends)
            tags = js("() => [...document.querySelectorAll('.tag')].filter(e => e.style.display !== 'none' && e.style.visibility !== 'hidden').length")
            if out or tags < len(v["sizes"]) + len(v["notes"]):
                lost.append((key, out, tags))
    ok(not lost, f"{len(asks)} questions and the lines of the report: every arrow and every note lies inside the picture {lost or ''}")
    ok(all(a["how"] and a["why"] and a["when"] and a["boxes"] for a in asks), "every question says why, how, and what waits for it")

    page.click("[data-tab=measure]")
    page.click("[data-ask='tall']")
    field, note = page.locator("[data-box='tall.a']"), lambda: page.locator(".field .note").first
    field.fill("41")
    ok("Fits" in note().inner_text(), "41 mm for the transformer: fits")
    field.fill("45")
    ok("Too big by 2.5 mm" in note().inner_text(), "45 mm: too big, don't print yet")
    field.fill("42,5")
    ok("Fits" in note().inner_text(), "a comma works like a point")
    field.fill("abc")
    ok("number" in note().inner_text(), "a word is not taken as a size")
    field.fill("41")
    page.locator("[data-box='tall.b']").fill("30")
    ok(page.locator("[data-ask='tall']").get_attribute("class").split()[-1] == "ok" and page.locator("#tabs .count").inner_text() == str(len(asks) - 1), "an answered question gets its tick, and the number at the top goes down")
    page.click("[data-ask='mains']")
    page.locator(".answers button:text-is('3')").click()
    page.click("#copy")
    w.rest(100)
    text = js("() => window.copied")
    ok("A, transformer: 41 mm" in text and "How many wires?: 3" in text, "Copy all my answers has the answers as text")


def wires(w):
    page, js, data = w.page, w.js, w.js("() => guide.D")
    bad = []
    lines = [(s["n"], q) for s in data["steps"] for q in s["wires"]]
    for n, q in lines:
        if js("() => guide.S.step + 1") != n:
            page.click(f"[data-step='{n}']")
        js("v => { const e = document.querySelector(`[data-wire='${v}'] td:nth-child(3)`); e.click() }", q["id"])
        page.wait_for_function("() => !guide.stage.flight")
        ends = js("""list => { const g = guide; return list.map(z => { const q = g.D.zones[z] ? g.D.zones[z][1] : [...g.D.parts[z].low, ...g.D.parts[z].high], v = g.stage.camera.position.clone().set((q[0] + q[3]) / 2, (q[1] + q[4]) / 2, q[5]).project(g.stage.camera); return Math.abs(v.x) < 1 && Math.abs(v.y) < 1 }) }""", [q["za"], q["zb"]])
        tag = js("() => [...document.querySelectorAll('.tag.pick')].filter(e => e.style.display !== 'none').map(e => e.textContent).join()")
        if not all(ends) or q["id"] not in tag:
            bad.append((q["id"], ends, tag))
    every, later = [q["id"] for n, q in lines if n == 1], [q["id"] for n, q in lines if n > 1]
    ok(not bad, f"each of the {len(later)} wires can be clicked, in step 1 and in its own step, and both of its ends are in the picture {bad or ''}")
    ok(every == later == [f"W{i + 1}" for i in range(len(later))], "step 1 lists every wire once, with the same numbers as the steps that connect them")
    page.fill("#search", "W7")
    page.press("#search", "Enter")
    ok(js("() => [guide.S.step + 1, guide.S.wire]") == [next(n for n, q in lines if n > 1 and q["id"] == "W7"), "W7"], "the search for a wire opens the step that connects it")


# ------------------------------------------------------------------ 6. progress stays
def save(p, folder):
    w = Window(p, profile=folder / "profile", start=False)
    page, js = w.page, w.js
    ok(page.locator("#helpbox").is_visible(), "the first time, the help opens by itself")
    page.click("#start")
    page.click("[data-step='5']")
    ok("2 of 2 checks are not ticked yet" in page.locator("#remind").inner_text(), "open checks are counted below the green button")
    page.locator("section.check input").nth(0).check()
    page.locator("section.check input").nth(1).check()
    ok(page.locator("#remind").inner_text() == "", "the reminder goes away when all are ticked")
    page.fill("textarea", "pin 49 used")
    page.click("#done")
    w.rest(300)
    ok(js("() => guide.S.step") == 5 and page.locator("#progress").inner_text().startswith("1 of 30"), "Step done marks the step and opens the next one")
    page.click("[data-tab=measure]")
    page.click("[data-ask='tall']")
    page.locator("[data-box='tall.a']").fill("41")
    page.click("[data-tab=build]")
    page.click("[data-step='1']")
    page.locator("[data-wire='W2'] input").check()
    told = page.locator(".wires h4").inner_text()
    page.click("[data-step='16']")
    page.locator("[data-wire='W1'] input").check()
    ok("1 of 49 have a number" in told and js("() => [Object.keys(guide.kept().labels), Object.keys(guide.kept().wires)]") == [["W2"], ["W1"]], "a wire with its number in step 1 is not yet a connected wire")
    page.click("[data-step='12']")
    page.click("#next")
    w.rest(500)
    state = lambda: js("() => { const k = guide.kept(); return JSON.stringify([k.done, k.checks['left side'], k.labels, k.wires, k.notes, k.answers, k.at]) }")
    before = state()
    w.open()
    ok(state() == before and not page.locator("#helpbox").is_visible(), "after a reload everything is still there, and the help stays closed")
    ok(js("() => guide.S.step + 1") == 12, "the guide opens at the step where you stopped")
    with page.expect_download() as got:
        page.click("#export")
    copy = folder / "progress.json"
    got.value.save_as(copy)
    ok(json.loads(copy.read_text(encoding="utf-8"))["notes"] == {"left side": "pin 49 used"}, "Export writes a file with your progress")
    w.close()

    w = Window(p, profile=folder / "profile", start=False)
    page, js = w.page, w.js
    ok(state() == before, "after the browser was closed and opened again, everything is still there")
    page.once("dialog", lambda d: d.dismiss())
    page.click("#reset")
    ok(state() == before, "Reset asks first, and Cancel changes nothing")
    page.once("dialog", lambda d: d.accept())
    page.click("#reset")
    w.rest(300)
    ok(page.locator("#progress").inner_text().startswith("0 of 30") and js("() => Object.keys(guide.kept().answers).length") == 0, "Reset clears everything")
    page.set_input_files("#import", str(copy))
    w.rest(400)
    ok(state() == before, "Import brings it back from the file")
    page.once("dialog", lambda d: d.accept())
    page.set_input_files("#import", {"name": "x.json", "mimeType": "application/json", "buffer": b'{"version": 9}'})
    w.rest(300)
    ok(state() == before, "planted mistake, a wrong file: it is refused and nothing is lost")
    w.close()
    return w


# ------------------------------------------------------------------ every name stands on its own part, from all sides
# The app finds the places with flat colours. These tests send rays through the real models instead.
def names(w):
    page, js = w.page, w.js
    get = '''() => { const s = guide.stage; s.draw(); return s.labels.map((q, i) => [q, s.tags[i]]).filter(([q, e]) => q.on && e.style.visibility !== 'hidden' && s.parts.get(q.name).solid).map(([q]) => [q.text, q.name, s.partAt(q.sx / s.w, q.sy / s.h)]) }'''
    wrong, twice, count, moment = [], [], 0, 0
    page.click("[data-step='1']")
    for i, k in js("() => guide.STEPS.flatMap((s, i) => s.do.map((d, k) => [i, k]))"):
        js("([i, k]) => { const q = guide.STEPS[i].do[k]; guide.go(i, k, {play: false, t: q.at + 0.6 * (q.end - q.at)}); guide.stage.flight = null; guide.stage.follow(guide.STEPS[i], guide.S.t); guide.paint() }", [i, k])
        for way in (None, (0.1, 0.9, 0.35), (0.92, -0.1, 0.3), (0.2, -0.2, -0.95))[:: 1 if (i + k) % 2 else 3]:
            if way:
                js("d => { const s = guide.stage; s.auto = false; s.fit(s.bounds, d, 1); const f = s.flight; s.flight = null; s.set(f.aim1.toArray(), f.dir1.toArray(), f.d1) }", way)
            got, moment = js(get), moment + 1
            count += len(got)
            wrong += [(i + 1, k + 1, text, hit) for text, name, hit in got if name != hit]
            twice += [(i + 1, k + 1, a) for a in {q[0] for q in got} if [q[0] for q in got].count(a) > 1]
    ok(count > 400 and not wrong, f"{count} names at {moment} moments of all instructions, from four sides: each one stands on its own part {wrong[:5] or ''}")
    ok(not twice, f"no number is there twice {twice[:5] or ''}")
    js("() => { const q = guide.STEPS[1].do[1]; guide.go(1, 1, {play: false, t: q.end}); guide.stage.flight = null; guide.stage.follow(guide.STEPS[1], guide.S.t); guide.paint(); guide.stage.labels.forEach(q => { q.keep = q.on; q.on = false }) }")
    bad = js("() => { const s = guide.stage; s.draw(); return s.labels.filter(q => q.name && s.partAt(q.sx / s.w, q.sy / s.h) !== q.name).map(q => q.text) }")
    ok(len(bad) > 0, f"planted mistake, names at the middle of each part: {' and '.join(bad)} stand on a wrong part")


# ------------------------------------------------------------------ the exploded view: all parts, and every name on its own part
def apart(w):
    page, js = w.page, w.js
    names = "() => { const s = guide.stage; s.draw(); return s.labels.map((q, i) => [q, s.tags[i]]).filter(([q, e]) => q.name && e.style.visibility !== 'hidden' && s.parts.get(q.name).solid).map(([q]) => [q.name, s.partAt(q.sx / s.w, q.sy / s.h), q.sx, q.sy]) }"
    rays = "([a, b]) => { const s = guide.stage, n = {}; for (let y = 0; y < b; y++) for (let x = 0; x < a; x++) { const p = s.partAt((x + 0.5) / a, (y + 0.5) / b); if (p) n[p] = (n[p] || 0) + 1 } return n }"
    state = '''() => { const g = guide, s = g.stage, step = g.STEPS[g.S.step], want = step.shows.filter(n => s.poses.there(step, n, step.take) > 0.99), have = [...s.parts.values()].filter(p => p.root.visible)
        const half = have.filter(p => Math.abs(p.root.matrix.determinant() - 1) > 0.01).map(p => p.name), v = s.camera.position.clone(), b = [9, -9, 9, -9]
        for (const p of have) { const q = g.D.parts[p.name]; if (!q || p.name.endsWith('cable')) continue; for (const x of [q.low[0], q.high[0]]) for (const y of [q.low[1], q.high[1]]) for (const z of [q.low[2], q.high[2]]) {
          v.set(x - p.at[0], y - p.at[1], z - p.at[2]).applyMatrix4(p.root.matrix).project(s.camera); b[0] = Math.min(b[0], v.x); b[1] = Math.max(b[1], v.x); b[2] = Math.min(b[2], v.y); b[3] = Math.max(b[3], v.y) } }
        return { missing: want.filter(n => !have.some(p => p.name === n)), half, box: b } }'''
    small = re.compile("leg|pin |foot|strap|clamp|cable|screw|nut")
    def soon():
        js("() => { if (guide.S.blast) guide.S.blast.start = -1e9; if (guide.stage.flight) guide.stage.flight.start = -1e9 }")          # no waiting for the flight
        w.quiet()
    def without(got):
        """Large parts that the rays hit, but that have no name."""
        have, hit = {a for a, *_ in got}, {a: k for a, k in js(rays, [36, 21]).items() if k >= 3 and (a in ("gland nut", "cable gland") or not small.search(a))}
        return len(hit), [(a, k) for a, k in hit.items() if a not in have]
    count, wrong, nameless, missing, frame, seen = 0, [], [], [], [], 0
    for n in range(1, 31):
        page.click(f"[data-step='{n}']")
        page.click("#explodebutton")
        soon()
        q = js(state)
        missing += [(n, a) for a in q["missing"] + q["half"]]
        for way in (None, (0.45, 0.72, 0.53), (0.05, -0.1, 0.99)):
            if way:
                js("d => guide.stage.fitParts(d, 1)", way)
                soon()
            got, b = js(names), js(state)["box"]
            count += len(got)
            wrong += [(n, a, hit) for a, hit, x, y in got if a != hit]
            if min(b[0], b[2]) < -1 or max(b[1], b[3]) > 1 or max(b[1] - b[0], b[3] - b[2]) < 1.5:
                frame.append((n, [round(v, 2) for v in b]))
            if (way is None and n in (4, 7, 11, 14, 18, 23, 27, 29, 30)) or (way and n in (11, 26, 30)):
                k, left = without(got)
                seen += k
                nameless += [(n, *q) for q in left]
    ok(not missing, f"pulled apart, every step shows all its parts in full size {missing[:6] or ''}")
    ok(count > 900 and not wrong, f"{count:,} names in 90 views: each one stands on its own part {wrong[:6] or ''}")
    ok(seen > 100 and not nameless, f"every large part that can be seen has its name: {seen} checked {nameless[:6] or ''}")
    ok(not frame, f"all parts are in the picture, and they fill it {frame[:4] or ''}")
    page.click("[data-step='27']")
    page.click("#explodebutton")
    soon()
    got = [q for q in js(names) if q[0] != "mains cover"]
    ok([a for a, _ in without(got)[1]] == ["mains cover"], "planted mistake, a red cover without its name: the rays find it")
    js("() => guide.stage.labels.forEach(q => { q.on = false })")
    bad = [a for a, hit, *_ in js(names) if a != hit]
    ok(len(bad) > 2, f"planted mistake, names without a look at what is in front of them: {len(bad)} of them stand on a wrong part")
    page.click("#play")
    w.rest(150)
    ok(js("() => guide.S.explode === 0 && guide.S.playing"), "Play puts the parts together first")
    w.quiet()


# ------------------------------------------------------------------ 7. it fits on the screen of a laptop
def screens(p):
    last = None
    for size in ((1366, 657), (1536, 730), (1920, 953)):
        w = last = Window(p, size=size)
        out = []
        for name, k in (("build", 13), ("build", 22), ("parts", 0), ("measure", 0), ("report", 0)):
            if name == "build":
                w.page.click(f"[data-step='{k + 1}']")
            else:
                w.page.click(f"[data-tab={name}]")
            w.rest(250)
            out += w.js("""() => { const bad = [], W = innerWidth, H = innerHeight, r = e => e.getBoundingClientRect()
                if (document.documentElement.scrollWidth > W + 1 || document.documentElement.scrollHeight > H + 1) bad.push('the page itself scrolls')
                for (const e of document.querySelectorAll('header *, #bar button, #deck button, #deck input, #deck select')) { const q = r(e); if (q.width && (q.left < -1 || q.right > W + 1 || q.bottom > H + 1)) bad.push(`outside: ${e.textContent.slice(0, 30)}`) }
                for (const e of document.querySelectorAll('button, #right h2, #right p, #right li, .tile b, .tile span, #left li span')) { const q = r(e); if (q.width && e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).display !== 'inline') bad.push(`cut off: ${e.textContent.slice(0, 40)}`) }
                const row = [...document.querySelector('header').children].map(r).filter(q => q.width)
                for (let i = 1; i < row.length; i++) if (row[i].left < row[i - 1].right - 1) bad.push('the buttons at the top lie on each other')
                const pic = r(document.getElementById('picture')); if (pic.width < W * 0.44 || pic.height < H * 0.6) bad.push(`the picture is small: ${Math.round(pic.width)} × ${Math.round(pic.height)}`)
                return [...new Set(bad)] }""")
        ok(not out, f"{size[0]} × {size[1]}: nothing is cut off, and the picture is large {out or ''}")
        if size != (1920, 953):
            w.close()
    bad = last.js("() => { const e = document.querySelector('#tabs button'); e.style.cssText = 'width:30px;overflow:hidden'; return e.scrollWidth > e.clientWidth + 2 }")
    ok(bad, "planted mistake, a button that is too narrow: the same rule finds it")
    last.close()
    return last


# ------------------------------------------------------------------ you always see what to do now
NOW = """() => {
    const e = document.getElementById('right'), R = e.getBoundingClientRect(), on = e.querySelector('.do li.on'), s = guide.STEPS[guide.S.step], k = +on.dataset.do, p = document.querySelector('#nowdo p'), need = document.querySelector('#nowdo div')
    const inside = q => { const r = q.getBoundingClientRect(); return r.top >= R.top - 1 && r.bottom <= R.bottom + 1 }, rows = [...e.querySelectorAll('tr.mine')], warn = e.querySelector('.warn')
    return {step: guide.S.step + 1, k: k + 1, n: s.do.length, right: p.textContent === s.do[k].text && document.querySelector('#nowdo i').textContent === String(k + 1), cut: p.scrollHeight > p.clientHeight + 1 || need.scrollHeight > 49, size: parseFloat(getComputedStyle(p).fontSize),
        list: inside(on), rows: rows.length, seen: rows.filter(inside).length, end: inside(e.querySelector('section.check')) && inside(e.querySelector('#done')), wires: s.wires.length, top: e.scrollTop === 0, warned: !warn || warn.getBoundingClientRect().top < e.querySelector('.do').getBoundingClientRect().top}
}"""


def follow(p):
    """Goes through the whole guide with the key →, like a person at the table, and measures what can be seen without scrolling."""
    for size in ((1366, 657), (1536, 730)):
        w = Window(p, size=size)
        page, js, way = w.page, w.js, []
        while not way or way[-1]["step"] < 30 or way[-1]["k"] < way[-1]["n"]:
            if way:
                page.keyboard.press("ArrowRight")
            way.append(js(NOW))
        name, bad = f"{size[0]} × {size[1]}", [(q["step"], q["k"]) for q in way if not q["right"] or q["cut"] or q["size"] < 14]
        ok(len(way) == 100 and not bad, f"{name}: the large line below the picture shows each of the {len(way)} instructions with its number, and nothing is cut off {bad or ''}")
        bad = [(q["step"], q["k"]) for q in way if q["k"] > 1 and not q["list"] and not q["seen"]]
        ok(not bad, f"{name}: after every Next, the list on the right shows this instruction or its wires {bad or ''}")
        bad = [q["step"] for q in way if q["k"] == 1 and not q["top"]] + [q["step"] for q in way if not q["warned"]]
        ok(not bad, f"{name}: a new step starts with what you need, and the warnings stand before the instructions {bad or ''}")
        bad, end = [q["step"] for q in way if q["k"] == q["n"] > 1 and not q["end"] and not q["wires"]], sum(q["end"] for q in way if q["k"] == q["n"] > 1)
        ok(not bad and end > 20, f"{name}: with the last instruction, the checks and the green button come into view: {end} steps. Only long wire lists stand between {bad or ''}")
        if size[0] < 1500:
            page.click("[data-step='3']")
            for _ in range(4):
                page.keyboard.press("ArrowRight")
            js("() => { document.getElementById('right').scrollTop = 0 }")
            ok(not js(NOW)["list"], "planted mistake, a list that jumps back to its top: the same measurement finds it")
            w.close()
    place = "() => document.getElementById('right').scrollTop"
    page.click("[data-step='14']")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowLeft")
    page.select_option("#speed", "2")
    w.quiet()
    page.keyboard.press("r")
    page.keyboard.press(" ")
    page.keyboard.press(" ")
    page.wait_for_function("() => document.querySelector('#nowdo i').textContent === '4'", timeout=30000)
    q = js(NOW)
    ok(q["right"] and q["list"], "while the whole step plays, the large line and the list go with it")
    page.click("[data-step='14']")
    w.quiet()
    box = page.locator("#right").bounding_box()
    page.mouse.move(box["x"] + 150, box["y"] + 300)
    page.mouse.wheel(0, 2000)
    w.rest(500)
    before = js(place)
    page.keyboard.press(" ")
    page.wait_for_function("() => document.querySelector('#nowdo i').textContent === '3'", timeout=30000)
    ok(before > 50 and js(place) == before, "when you scrolled the list yourself, it stays there while the step plays")
    page.keyboard.press("ArrowRight")
    ok(js(NOW)["list"], "Next brings it back to the instruction")
    page.click("[data-step='20']")
    page.click("#nowdo button")
    q = js(NOW)
    ok(q["rows"] == 10 and q["seen"] == 10, f"See the list brings the {q['rows']} wires of the instruction into view")
    page.click("[data-step='23']")
    for _ in range(2):
        page.keyboard.press("ArrowRight")
    before = js(place)
    page.click("[data-wire='W26'] td:nth-child(3)")
    one = js(place)
    page.click("[data-wire='W26'] input")
    ok(before > 50 and one == before == js(place) and js(NOW)["k"] == 4, "a click on a wire of another instruction, and its tick, leave the table where it is")
    w.close()
    return w


# ------------------------------------------------------------------ 8. the film mode and the paper pages
def film(p):
    w = Window(p, size=(1920, 1080), start=False, query="?film=1")
    q = w.js("() => ({long: film.long, n: film.shots.length, steps: film.chapters.length, gaps: film.shots.slice(1).filter((s, i) => Math.abs(s.at - film.shots[i].at - film.shots[i].long) > 1e-6).length})")
    ok(q["steps"] == 30 and q["gaps"] == 0, f"the film has all 30 steps in {q['n']} shots without a gap, {q['long'] / 60:.1f} minutes")
    bad = w.js("""() => { const out = []; for (const s of film.shots) { film.frame(s.at + s.long - 0.02); const d = s.k < 0 ? null : guide.STEPS[s.step].do[s.k], e = document.getElementById('caption'), what = e.querySelector('.what')
        if (d && Math.abs(guide.S.t - d.end) > 0.35 && s.run) out.push(['end', s.step + 1, s.k]); if (what.textContent !== (d ? d.text : guide.STEPS[s.step].title)) out.push(['text', s.step + 1]); if (e.scrollHeight > e.clientHeight + 1) out.push(['too much text', s.step + 1, s.k + 1]) } return out }""")
    ok(not bad, f"every shot shows its own text, the text fits, and the movement comes to its end {bad or ''}")
    near = w.js("""() => film.shots.filter(s => s.k < 0).map(s => { film.frame(s.at); const g = guide, c = g.STEPS[s.step].cams; return [s.step + 1, g.stage.camera.position.distanceTo(g.stage.controls.target) / g.stage.far(Math.max(...c.map(q => q.far)))] }).filter(q => q[1] < 0.55)""")
    jump = w.js("""() => { const g = guide, out = []; for (const s of film.shots.filter(s => s.k >= 0)) { film.frame(s.at - 0.02); const a = g.stage.camera.position.clone(); film.frame(s.at); if (a.distanceTo(g.stage.camera.position) > 25 && !(s.k === 0)) out.push([s.step + 1, s.k + 1]) } return out }""")
    ok(not near and not jump, f"the title of every step shows the whole part, and inside a step the camera never jumps {near or ''}{jump or ''}")
    w.close()
    return w


PARTS = {"poses": poses, "buttons": buttons, "names": names, "apart": apart, "steps": steps, "parts": parts, "measure": measure, "wires": wires, "save": save, "follow": follow, "screens": screens, "film": film}


def run(name):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        if name == "save":
            with tempfile.TemporaryDirectory() as folder:
                w = save(p, Path(folder))
        elif name in ("follow", "screens", "film"):
            w = PARTS[name](p)
        else:
            w = Window(p)
            PARTS[name](w)
            w.close()
        out = [u for u in w.asked if not u.startswith(("file:", "data:", "blob:"))]
        ok(not out and not w.wrong, f"{name}: nothing was asked from the internet, and the page has no error {out or ''}{w.wrong or ''}")
    print(f"{name}: {RESULT['pass']} passed, {RESULT['fail']} failed")
    return RESULT["fail"]


if __name__ == "__main__":
    names = [n for n in sys.argv[1:] if n in PARTS] or list(PARTS)
    if len(names) == 1:
        sys.exit(run(names[0]))
    start, waiting, running, bad, good = time.time(), sorted(names, key=lambda n: (["wires", "apart", "buttons", "measure", "names", "follow", "steps", "parts", "screens"] + [n]).index(n)), {}, 0, 0
    with tempfile.TemporaryDirectory() as folder:
        while waiting or running:
            while waiting and len(running) < 3:
                n = waiting.pop(0)
                running[n] = (subprocess.Popen([sys.executable, __file__, n], stdout=open(Path(folder) / n, "w", encoding="utf-8"), stderr=subprocess.STDOUT), time.time())
            for n, (job, since) in list(running.items()):
                if job.poll() is not None:
                    text = (Path(folder) / n).read_text(encoding="utf-8", errors="replace")
                    print(f"---- {n}, {time.time() - since:.0f} s\n{text}", flush=True)
                    good, bad = good + text.count("PASS  "), bad + text.count("FAIL  ") + (job.returncode != 0 and "FAIL  " not in text)
                    del running[n]
            time.sleep(0.1)
    print(f"{good} passed, {bad} failed, {time.time() - start:.0f} s")
    sys.exit(bad > 0)
