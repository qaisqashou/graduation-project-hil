"""Compare the board layouts of Phase 2: do the parts fit, how far is mains away, how long are the cables?

python enclosure/src/concept_layouts.py      prints the table, writes out/05_guide/layout_numbers.json
                                             and out/04_visuals/concept_layouts.png

Cables run on a grid around the boards. Mains cables stay 8 mm away from low-voltage parts, all other cables stay
8 mm away from live parts and from the mains cables. Lengths are seen from above, without slack.
"""
import heapq
import json
from itertools import combinations
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import layout as L
from shell_numbers import concept, length, seams

p = L.p
C, W = p.CONCEPT, p.BOX.wall
OUT = Path(__file__).resolve().parents[1] / "out"
SIDES = ("right", "rear", "left", "front")
STEP = {"right": (1, 0), "rear": (0, 1), "left": (-1, 0), "front": (0, -1)}

# layout, letter, title, the shell it goes with
LAYOUTS = (("side_by_side", "A", "Side by side", "four_uneven"),
           ("detector_behind", "B", "Detector behind the Aurelia", "four_equal"),
           ("long_and_narrow", "C", "Long and narrow", "three_slices"),
           ("aurelia_turned", "D", "Aurelia turned", "four_equal"))

# Wires from docs/aurelia-hil/20_current_wiring_map.md, Group 1 only. The team said on 29 December 2026 that both
# flat cables of the Aurelia go to the display card and that the relay board's button wires end at the display card too.
CABLES = (("mains cable to Power Input", "gland", "aurelia.neutral", 1, "mains"),
          ("Outputs to detector", "aurelia.outputs", "detector.mains", 5, "mains"),
          ("Neutral to detector", "aurelia.neutral", "detector.mains", 1, "mains"),
          ("BTN20 to display", "aurelia.btn20", "display.pins_20", 20, "flat"),
          ("small header to display", "aurelia.small_header", "display.pins_6", 6, "flat"),
          ("relays 4 to 8 to display", "relay.buttons", "display.pins_20", 6, "signal"),
          ("relay 14 to display", "relay.hot_water", "display.pins_20", 2, "signal"),
          ("relays 1 to 3 to Inputs", "relay.sensors", "aurelia.inputs_relay", 4, "signal"),
          ("LCA710 to Inputs", "breadboard.flow_chip", "aurelia.inputs_flow", 2, "signal"),
          ("Arduino to LCA710", "arduino.pins_2_5", "breadboard.flow_chip", 2, "signal"),
          ("Arduino D2 to D4 to relay board", "arduino.pins_2_5", "relay.header", 3, "signal"),
          ("Arduino D30 to D40 to relay board", "arduino.pins_22_40", "relay.header", 7, "signal"),
          ("detector to Arduino", "detector.header", "arduino.pins_22_40", 6, "signal"),
          ("5 V to relay board", "jack", "relay.supply", 2, "5 V"),
          ("5 V to detector", "jack", "detector.header", 2, "5 V"))


def load(name, shell):
    """Everything about one layout, in inside positions."""
    s = concept(shell)
    place = SimpleNamespace(**vars(vars(C.layouts)[name]), tray_gap=p.TRAY.gap, spacer=p.MOUNT.spacer, nylon_seams=[])
    X, Y, Z = s.X, s.Y, s.Z
    parts = [b for b in L.boards(place)]
    walls = L.wall_parts(place, Y)
    bx, by = p.BOX.corner_boss
    w, d = p.BOX.seam_post[0] / 2, p.BOX.seam_post[1]
    xs, ys = [c - W for c in s.base_x], [c - W for c in s.base_y]
    posts = [(0, bx, 0, by), (X - bx, X, 0, by), (0, bx, Y - by, Y), (X - bx, X, Y - by, Y)]
    posts += [a for c in xs for a in ((c - w, c + w, 0, d), (c - w, c + w, Y - d, Y))]
    posts += [a for c in ys for a in ((0, d, c - w, c + w), (X - d, X, c - w, c + w))]
    shell = [L.Block("shell", "post", "shell", *a, 0, Z) for a in posts]
    return SimpleNamespace(name=name, place=place, X=X, Y=Y, Z=Z, xs=xs, ys=ys, parts=parts, walls=walls, shell=shell, size=s.size)


def mains_area(a):
    """The part of the floor that belongs to 220 V: x0, x1, y0, y1. It ends just past the optocouplers."""
    b = [b for b in a.parts if b.name.startswith("live area")]
    return 0, max(q.x1 for q in b) + 6, min(q.y0 for q in b) - p.MOUNT.cover_air, a.Y


# ------------------------------------------------------------------ checks
def side_of(place, part, side):
    """A side of a board after the board is turned."""
    turn = getattr(place, part)[2]
    return SIDES[(SIDES.index(side) + turn // 90) % 4]


def screw_space(a):
    """Free distance in front of every row of screw terminals."""
    solid = [b for b in a.parts + a.walls + a.shell if b.name != "corner stop"]
    _, under, top = L.heights(a.place)
    rows = []
    for part in ("aurelia", "detector", "relay"):
        board = next(b for b in a.parts if b.part == part and b.kind == "board")
        for side, area in vars(getattr(p, part.upper()).screws).items():
            row = L.Block(part, side, "low", *L.put(a.place, part, area), under, top + 14)
            now = side_of(a.place, part, side)
            free = {"left": min(board.x0, row.x0), "right": a.X - max(board.x1, row.x1), "front": board.y0, "rear": a.Y - board.y1}[now]
            for b in solid:
                if b.part == part or b.z0 >= row.z1 or b.z1 <= row.z0:
                    continue
                if now in ("front", "rear") and b.x0 < row.x1 and b.x1 > row.x0:
                    gap = board.y0 - b.y1 if now == "front" else b.y0 - board.y1
                elif now in ("left", "right") and b.y0 < row.y1 and b.y1 > row.y0:
                    gap = min(board.x0, row.x0) - b.x1 if now == "left" else b.x0 - max(board.x1, row.x1)
                else:
                    continue
                if gap > -1:
                    free = min(free, gap)
            rows.append((free, f"{part} {now}"))
    return rows


def check(a):
    """Things that must hold. Returns a list of (text, passed)."""
    blocks = a.parts + a.walls + a.shell
    hits = sorted({f"{x.part} / {y.part}" for x, y in combinations(blocks, 2) if x.part != y.part and
                   {x.kind, y.kind} != {"wires"} and x.overlaps(y)})
    out = sorted({b.part for b in blocks if b.x0 < -1e-6 or b.y0 < -1e-6 or b.x1 > a.X + 1e-6 or b.y1 > a.Y + 1e-6})
    live = [b for b in a.parts if b.kind == "live"]
    low = [b for b in a.parts + a.walls if b.kind in ("low", "wires")]
    near, pair = min((x.gap(y), f"{x.part} / {y.part}") for x in live for y in low if x.part != y.part)
    wall, which = min((min(b.x0, a.X - b.x1, b.y0, a.Y - b.y1), b.part) for b in live)
    a.rows = screw_space(a)
    free, row = min(a.rows)
    usb = a.X - a.place.arduino[0] - p.ARDUINO.size[0] - p.USB.out
    top = max(b.z1 for b in a.parts + a.walls if b.part != "display")
    a.near, a.wall, a.free_row = near, wall, free
    return [("no parts overlap" + (": " + ", ".join(hits) if hits else ""), not hits),
            ("all inside" + (": not " + ", ".join(out) if out else ""), not out),
            (f"{near:.0f} from live parts to low voltage ({pair})", near >= p.RULE.mains),
            (f"{wall:.0f} from live parts to a wall ({which})", wall >= p.RULE.mains),
            (f"{free:.0f} free at the tightest screw row ({row})", free >= p.RULE.beside_screws),
            (f"USB socket {usb:.1f} from the wall", abs(usb - p.USB.wall_gap) < 0.2),
            (f"{a.Z - p.BOX.lid_rib - top:.0f} free under the lid", a.Z - p.BOX.lid_rib - top >= p.RULE.lid_free)]


# ------------------------------------------------------------------ cable routes
class Router:
    def __init__(self, a):
        self.a, self.g = a, C.route.grid
        self.nx, self.ny = round(a.X / self.g), round(a.Y / self.g)
        solid = [b for b in a.parts + a.walls + a.shell if b.kind in ("board", "low", "live", "shell") or b.name == "cradle"]
        self.solid = self.mask(solid, C.route.air)
        self.used = np.zeros((self.nx, self.ny))
        self.live = [b for b in a.parts if b.name.startswith("live area")]
        self.near_live = self.mask(self.live, p.RULE.mains)
        self.near_low = self.mask([b for b in a.parts + a.walls if b.kind == "low" and b.part != "aurelia"], p.RULE.mains)
        self.mains_path = np.zeros((self.nx, self.ny), bool)

    def mask(self, blocks, air):
        m = np.zeros((self.nx, self.ny), bool)
        c = (np.arange(max(self.nx, self.ny)) + 0.5) * self.g
        for b in blocks:
            m |= ((c[:self.nx, None] > b.x0 - air) & (c[:self.nx, None] < b.x1 + air) &
                  (c[None, :self.ny] > b.y0 - air) & (c[None, :self.ny] < b.y1 + air))
        return m

    def ends(self, where):
        """Start points of a cable: (point, cell outside the board, length of the straight piece between them)."""
        a = self.a
        if where == "gland":
            spots = [((a.place.gland, a.Y - p.MAINS.gland_inside), "front")]
        elif where == "jack":
            spots = [((a.place.jack[0], a.place.jack[1] + p.JACK.block[1] / 2), "left")]
        else:
            part, name = where.split(".")
            x, y, side = getattr(vars(C.connectors)[part], name)
            if part == "display":
                spots = [((a.place.display[0] + x, a.place.display[1] + y), side)]
            else:
                x0, _, y0, _ = L.put(a.place, part, (x, x, y, y))
                spots = [((x0, y0), s if side == "any" else side_of(a.place, part, side)) for s in (SIDES if side == "any" else (side,))]
        out = []
        for (x, y), side in spots:
            sx, sy = STEP[side]
            i, j, n = int(x // self.g), int(y // self.g), 0
            while 0 <= i < self.nx and 0 <= j < self.ny and self.solid[i, j]:
                i, j, n = i + sx, j + sy, n + 1
            if 0 <= i < self.nx and 0 <= j < self.ny:
                cx, cy = (i + 0.5) * self.g, (j + 0.5) * self.g
                out.append(((x, y), (i, j), abs(cx - x) * abs(sx) + abs(cy - y) * abs(sy), SIDES.index(side)))
        return out

    def route(self, start, end, kind):
        """Shortest way with few bends, or None."""
        blocked = self.solid | (self.near_low if kind == "mains" else self.near_live | self.mains_path)
        starts, ends = self.ends(start), self.ends(end)
        goal = {e[1]: e for e in ends}
        cost, back, heap = {}, {}, []
        for s in starts:
            if not blocked[s[1]] or kind == "mains":
                state = (*s[1], s[3])
                cost[state] = s[2]
                back[state] = (None, s)
                heapq.heappush(heap, (s[2], state))
        while heap:
            c, state = heapq.heappop(heap)
            if c > cost[state]:
                continue
            i, j, d = state
            if (i, j) in goal:
                return self.path(state, back, goal[i, j], kind)
            for k, side in enumerate(SIDES):
                if (k - d) % 4 == 2:
                    continue
                q = (i + STEP[side][0], j + STEP[side][1])
                if not (0 <= q[0] < self.nx and 0 <= q[1] < self.ny) or blocked[q] and q not in goal:
                    continue
                new = c + self.g + (C.route.bend if k != d else 0) + self.used[q] * C.route.share
                if new < cost.get((*q, k), 1e9):
                    cost[(*q, k)] = new
                    back[(*q, k)] = (state, None)
                    heapq.heappush(heap, (new, (*q, k)))
        return None

    def path(self, state, back, end, kind):
        cells = []
        while state is not None:
            cells.append(state[:2])
            state, start = back[state]
        cells.reverse()
        for c in cells:
            self.used[c] += 1
        if kind == "mains":
            for i, j in cells:
                n = -(-p.RULE.mains // self.g)
                self.mains_path[max(i - n, 0):i + n + 1, max(j - n, 0):j + n + 1] = True
        middle = [((i + 0.5) * self.g, (j + 0.5) * self.g) for i, j in cells]
        points = [start[0], *middle, end[0]]
        length = start[2] + end[2] + self.g * (len(cells) - 1)
        return length, points


def groups(items):
    """Every way to split a list into groups."""
    if not items:
        yield []
        return
    first, *rest = items
    for split in groups(rest):
        yield [[first], *split]
        for i, g in enumerate(split):
            yield split[:i] + [[first, *g]] + split[i + 1:]


def trays(a):
    """Fewest trays that carry the five boards, fit the printer bed and don't overlap."""
    bed, (cx, cy), brim = p.PRINTER.bed, p.PRINTER.blocked, 2 * p.PRINTER.brim
    sizes = ((bed[0] - brim, bed[1] - cy - brim), (bed[0] - cx - brim, bed[1] - brim))

    def around(parts):
        b = [b for b in a.parts if b.part in parts and b.kind in ("board", "support")]
        return min(q.x0 for q in b), max(q.x1 for q in b), min(q.y0 for q in b), max(q.y1 for q in b)

    def prints(x0, x1, y0, y1):
        w, d = x1 - x0, y1 - y0
        return any((w <= m and d <= n) or (d <= m and w <= n) for m, n in sizes)

    best = None
    for split in groups(["aurelia", "detector", "relay", "arduino", "breadboard"]):
        areas = [around(g) for g in split]
        apart = all(q[1] <= r[0] or r[1] <= q[0] or q[3] <= r[2] or r[3] <= q[2] for q, r in combinations(areas, 2))
        if apart and all(prints(*q) for q in areas):
            size = sum((q[1] - q[0]) * (q[3] - q[2]) for q in areas)
            if best is None or (len(split), size) < best[:2]:
                best = (len(split), size, split)
    return best[2]


def largest_gap(plan):
    """Largest free rectangle on the floor: (area, width, depth), in cells."""
    best, high = (0, 0, 0), np.zeros(plan.shape[1], int)
    for row in ~plan:
        high = np.where(row, high + 1, 0)
        stack = []
        for i, h in enumerate([*high, 0]):
            start = i
            while stack and stack[-1][1] >= h:
                start, tall = stack.pop()
                best = max(best, (int(tall) * (i - start), int(tall), i - start))
            stack.append((start, h))
    return best


def corners(points):
    """Only the points where a route changes direction."""
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-6:
            out.append(b)
    return [*out, points[-1]]


def compare():
    result = []
    for name, letter, title, shell in LAYOUTS:
        a = load(name, shell)
        a.letter, a.title, a.shell_name = letter, title, shell
        a.checks = check(a)
        router = Router(a)
        a.routes = []
        for label, start, end, wires, kind in CABLES:
            found = router.route(start, end, kind)
            a.routes.append(SimpleNamespace(label=label, wires=wires, kind=kind, length=found and found[0],
                                            points=found and corners(found[1])))
        ok = [r for r in a.routes if r.length]
        a.missing = [r.label for r in a.routes if not r.length]
        total = lambda *kinds: sum(r.length for r in ok if r.kind in kinds) / 1000
        boards = [b for b in a.parts if b.kind == "board"]
        crossing = [part for part in ("aurelia", "detector", "relay", "arduino", "breadboard")
                 for b in boards if b.part == part and (any(b.x0 < c < b.x1 for c in a.xs) or any(b.y0 < c < b.y1 for c in a.ys))]
        plan = np.zeros((round(a.X), round(a.Y)), bool)
        for b in a.parts + a.walls + a.shell:
            if b.kind in ("board", "low", "live", "shell"):
                plan[max(round(b.x0), 0):round(b.x1), max(round(b.y0), 0):round(b.y1)] = True
        gap = largest_gap(plan[::2, ::2])
        a.trays = trays(a)
        home = {part: i for i, g in enumerate(a.trays) for part in g}
        between = [c for c in CABLES if home.get(c[1].split(".")[0], "wall") != home.get(c[2].split(".")[0], "wall 2")]
        hot = next(b for b in a.parts if b.name == "transformer")
        card = next(b for b in a.walls if b.part == "display")
        live = [b for b in a.parts if b.kind == "live"]
        a.zone = mains_area(a)
        board = next(b for b in boards if b.part == "arduino")
        others = [b for b in a.parts + a.walls + a.shell if b.part != "arduino" and b.kind not in ("support", "wires")]
        front = [board.y0 - b.y1 for b in others if b.x0 < board.x1 - 20 and b.x1 > board.x0 + 20 and b.y1 <= board.y0]
        left = [board.x0 - b.x1 for b in others if b.y0 < board.y1 and b.y1 > board.y0 and b.x1 <= board.x0]
        pins = min(front + left + [board.x0, board.y0])                # D0 to D13 face the front, D22 to D53 the left
        flat = {r.label: r.length for r in ok if r.kind == "flat"}
        a.numbers = {"title": title, "size": a.size, "mains cables m": round(total("mains"), 2), "other cables m": round(total("flat", "signal", "5 V"), 2),
                     "BTN20 cable mm": round(flat.get("BTN20 to display", 0)), "small header cable mm": round(flat.get("small header to display", 0)),
                     "live to low voltage mm": round(a.near), "live to wall mm": round(a.wall),
                     "live to display mm": round(min(b.gap(card) for b in live)),
                     "tightest screw row mm": round(a.free_row), "mean screw row mm": round(sum(min(f, 60) for f, _ in a.rows) / len(a.rows)),
                     "free beside the Arduino pins mm": round(pins),
                     "transformer to side or rear wall mm": round(min(hot.x0, a.X - hot.x1, a.Y - hot.y1)),
                     "trays": [" + ".join(g) for g in a.trays], "cables between trays or walls": len(between),
                     "mains wires between trays": [c[0] for c in between if c[4] == "mains" and c[1] != "gland"],
                     "boards on a base seam": crossing, "base seams in the mains area mm": round(length(seams(concept(shell)), a.zone)), "free floor cm2": round((plan.size - plan.sum()) / 100), "floor cm2": round(plan.size / 100),
                     "largest free area mm": (2 * gap[1], 2 * gap[2]),
                     "checks failed": [t for t, good in a.checks if not good], "cables without a way": a.missing}
        result.append(a)
    return result


# ------------------------------------------------------------------ picture
INK, DARK, RED, SEAM, GREEN = "#1d2430", "#3b4450", "#c62828", "#8a5a00", "#0b6e4f"
FILL = {"aurelia": "#dfe9d3", "detector": "#dfe9d3", "relay": "#d6e6f5", "arduino": "#d6e6f5", "breadboard": "#f3efe2",
        "display": "#bcd8f6", "mains cable": "#efb0aa", "5 V jack": "#d6e6f5"}
CABLE = {"mains": (RED, 2.6, "-"), "flat": ("#6a3fb5", 3.6, "-"), "signal": ("#2d6cc0", 1.3, "-"), "5 V": ("#e07b00", 1.8, (0, (4, 1.5)))}
NAMES = {"aurelia": "1  Aurelia", "detector": "2  Detector", "relay": "3  Relay board", "arduino": "4  Arduino", "breadboard": "5  Breadboard"}


def smooth(points, r=5):
    """A cable route with rounded bends."""
    from matplotlib.path import Path as Line
    q = [np.array(v, float) for v in points]
    at, how = [q[0]], [Line.MOVETO]
    for a, b, c in zip(q, q[1:], q[2:]):
        before, after = np.linalg.norm(b - a), np.linalg.norm(c - b)
        n = min(r, before / 2, after / 2)
        at += [b + (a - b) / before * n, b, b + (c - b) / after * n]
        how += [Line.LINETO, Line.CURVE3, Line.CURVE3]
    return Line([*at, q[-1]], [*how, Line.LINETO])


def plan(ax, a, best, percent):
    from matplotlib.patches import FancyBboxPatch, PathPatch, Rectangle

    def box(b, **style):
        x0, x1, y0, y1 = (b.x0, b.x1, b.y0, b.y1) if isinstance(b, L.Block) else b
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **{"fc": "none", "ec": INK, "lw": 1, **style}))

    for n, r, color in ((W, 10, DARK), (0, 6, "white")):
        ax.add_patch(FancyBboxPatch((-n + r, -n + r), a.X + 2 * (n - r), a.Y + 2 * (n - r), boxstyle=f"round,pad={r}", fc=color, ec="none"))
    for g in a.trays:
        b = [b for b in a.parts if b.part in g and b.kind in ("board", "support")]
        box((min(q.x0 for q in b), max(q.x1 for q in b), min(q.y0 for q in b), max(q.y1 for q in b)), fc="#f1f2f4", ec="#9aa3ae", ls=(0, (4, 3)), lw=0.9)
    for b in a.shell:
        box(b, fc=DARK, ec="none", zorder=2)
    for b in a.parts + a.walls:
        if b.kind == "board" or b.part in ("display", "mains cable", "5 V jack") or b.name == "USB socket":
            box(b, fc=FILL[b.part], lw=1.1 if b.kind == "board" else 0.8, zorder=3)
        elif b.name.startswith("live area"):
            box(b, fc="#f0aaa3", ec="none", alpha=0.8, zorder=3.2)
        elif b.kind in ("low", "live") and b.name in ("outputs", "power_input", "inputs", "btn20", "small_header", "header", "supply", "screws", "transformer"):
            box(b, ec="#59636f", lw=0.6, zorder=3.4)
    x0, x1, y0, y1 = a.zone
    box((max(x0, 1), x1, y0, y1 - 1), ec=RED, lw=1.5, ls=(0, (6, 3)), zorder=6)
    for c in a.xs:
        ax.plot((c, c), (-W - 5, a.Y + W + 5), color=SEAM, lw=1.3, ls=(0, (3, 2.5)), zorder=5)
    for c in a.ys:
        ax.plot((-W - 5, a.X + W + 5), (c, c), color=SEAM, lw=1.3, ls=(0, (3, 2.5)), zorder=5)
    x0, x1, _, _ = L.front_opening(a.place)
    box((x0, x1, -W, 0), fc="#6db3f2", lw=0.7, zorder=6)
    u = a.place.arduino[1] + p.USB.centre
    box((a.X, a.X + 24, u - 6, u + 6), fc="#2d6cc0", lw=0.7, zorder=6)
    box((a.place.gland - 4, a.place.gland + 4, a.Y, a.Y + 15), fc="#222222", ec="none", zorder=6)
    for r in a.routes:
        color, width, dash = CABLE[r.kind]
        ax.add_patch(PathPatch(smooth(r.points), fc="none", ec=color, lw=width, ls=dash, alpha=0.9, capstyle="round", zorder=5.5))
    tag = dict(ha="center", va="center", color=INK, zorder=8, fontsize=10, bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85))
    for b in a.parts:
        if b.kind == "board":
            tall = b.x1 - b.x0 < 75
            ax.text((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, NAMES[b.part], rotation=90 if tall else 0, **tag)
    card = a.walls[0]
    ax.text((card.x0 + card.x1) / 2, 18, "6  Display", **tag)
    n = a.numbers
    ax.text(0, a.Y + W + 28, f"{a.letter}   {a.title}", fontsize=15, weight="bold", color=INK, va="center")
    ax.text(a.X, a.Y + W + 28, "RECOMMENDED" if best else "", fontsize=11, weight="bold", color="white", va="center", ha="right",
            bbox=dict(boxstyle="round,pad=0.35", fc=GREEN, ec="none") if best else None)
    seam = n["base seams in the mains area mm"]
    ax.text(0, -W - 20, f"{a.size[0]} × {a.size[1]}     cables {n['mains cables m'] + n['other cables m']:.1f} m     {len(a.trays)} trays     "
            f"score {percent:.0f} %", fontsize=11.5, color=INK, va="center")
    ax.text(0, -W - 37, f"220 V to other boards {n['live to low voltage mm']}, to the display {n['live to display mm']}",
            fontsize=11.5, color=INK, va="center")
    ax.text(290, -W - 37, f"{seam} of seams in the 220 V area" if seam else "no wall or floor seam in the 220 V area",
            fontsize=11.5, color=RED if seam else INK, va="center")
    ax.set_xlim(-14, 602)
    ax.set_ylim(a.Y - 344, a.Y + 46)
    ax.set_aspect("equal")
    ax.axis("off")


def picture(results):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from concept_scores import LAYOUT_WEIGHTS, layouts, total
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    percent = {k: total(v, LAYOUT_WEIGHTS) for k, v in layouts().items()}
    fig, axes = plt.subplots(2, 2, figsize=(16, 11.4), facecolor="white")
    fig.subplots_adjust(0.015, 0.075, 0.995, 0.935, 0.01, 0.02)
    for ax, a in zip(axes.flat, results):
        plan(ax, a, percent[a.name] == max(percent.values()), percent[a.name])
    fig.text(0.02, 0.965, "CONCEPT   Four board layouts, seen from above", fontsize=19, weight="bold", color=INK, va="center")
    lines = [Line2D([], [], color=c, lw=w, ls=s, label=t) for (c, w, s), t in
             zip(CABLE.values(), ("220 V wires", "flat cables to the display", "signal wires", "5 V"))]
    lines += [Line2D([], [], color=RED, lw=1.5, ls=(0, (6, 3)), label="220 V area, under its own cover"),
              Line2D([], [], color=SEAM, lw=1.3, ls=(0, (3, 2.5)), label="seams between the printed sections"),
              Line2D([], [], color="#9aa3ae", lw=0.9, ls=(0, (4, 3)), label="trays")]
    fig.legend(handles=lines, loc="lower center", ncol=7, frameon=False, fontsize=11, bbox_to_anchor=(0.5, 0.03), handlelength=2.6, columnspacing=1.6)
    fig.text(0.5, 0.018, "Sizes in mm. The computer drew the cable routes to compare lengths. They are not the final routes. All other cables stay 8 away from 220 V.",
             fontsize=11, color="#59636f", ha="center", va="center")
    file = OUT / "04_visuals/concept_layouts.png"
    fig.savefig(file, dpi=115)
    print("wrote", file)


if __name__ == "__main__":
    results = compare()
    for a in results:
        print(f"\n{a.letter}  {a.title}, {a.size[0]} x {a.size[1]}, with the shell {a.shell_name}")
        print("\n".join(f"  {'ok  ' if good else 'FAIL'} {text}" for text, good in a.checks))
        for k, v in a.numbers.items():
            if k not in ("title", "size", "checks failed"):
                print(f"  {k}: {v}")
        print("  " + ", ".join(f"{r.label} {r.length:.0f}" if r.length else f"{r.label} NONE" for r in a.routes))
    (OUT / "05_guide/layout_numbers.json").write_text(json.dumps({a.name: a.numbers for a in results}, indent=1), encoding="utf-8")
    picture(results)
