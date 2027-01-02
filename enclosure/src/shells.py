"""The shell concepts of Phase 2 as solid parts, detailed enough to slice, weigh and compare.

cad run enclosure/src/shells.py                builds all of them
cad run enclosure/src/shells.py stl FOLDER     also writes each different part as an STL, lying as it prints

Every concept has the same floor, walls, posts, seam ribs and lid thickness, so the comparison is fair.
These are concepts, not the final parts: holes for inserts, rounded edges and vents come later.
Positions are the ones of params.py: zero is the front-left corner of the usable floor.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import layout as L

p = L.p

B, C = p.BOX, p.CONCEPT
W, F, LID = B.wall, B.floor, B.lid
Z = B.size[2] - F - LID                        # inside height


@dataclass(frozen=True)
class Shell:
    """Outside size and the lines where the parts meet, measured from the outside front-left corner."""
    key: str
    title: str
    size: tuple = B.size[:2]
    base_x: tuple = ()                         # seams of the base that run from front to rear
    base_y: tuple = ()                         # seams of the base that run from left to right
    lid_x: tuple = ()
    lid_y: tuple = ()
    beam: bool = True
    kind: str = "tub"                          # tub, panels or frame
    layout: str = "side by side"               # layout it was drawn for


SHELLS = [Shell(k, **v) for k, v in vars(C.shells).items()]


def by_key(key):
    return next(s for s in SHELLS if s.key == key)


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rounded(x0, x1, y0, y1, z0, z1, r):
    outline = bd.RectangleRounded(x1 - x0, y1 - y0, r) if r > 0 else bd.Rectangle(x1 - x0, y1 - y0)
    return bd.extrude(bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * outline, z1 - z0)


def cylinder(x, y, z, r, length, axis):
    """A hole along x, y or z, centred on the point."""
    turn = {"x": (0, 90, 0), "y": (90, 0, 0), "z": (0, 0, 0)}[axis]
    return bd.Pos(x, y, z) * bd.Rot(*turn) * bd.Cylinder(r, length)


def spans(cuts, total):
    """Outside seam lines -> pieces in inside positions, with the outer ones reaching past the walls."""
    edges = [0, *cuts, total]
    return [(a - W, b - W) for a, b in zip(edges, edges[1:])]


def screw_rows(a, b, step=None):
    """Screw positions along a seam from a to b, at most `step` apart."""
    step = step or C.screw_step
    n = max(1, round((b - a) / step))
    return [a + (b - a) * (i + 0.5) / n for i in range(n)]


def openings(s):
    """The holes in the walls: display, connection plate on the right, mains cable at the rear."""
    X, Y = s.size[0] - 2 * W, s.size[1] - 2 * W
    place = dict(vars(C.layouts))[s.layout.replace(" ", "_")]
    hole = L.wall_openings(place)
    (x0, x1, *front), (y0, y1, *right), (x2, x3, *rear) = hole["front"], hole["right"], hole["rear"]
    return [("display", (x0, x1, -W, 0, *front)), ("connections", (X, X + W, y0, y1, *right)),
            ("mains cable", (x2, x3, Y, Y + W, *rear))]


def display_window(s, heights=False):
    """The cut-out for the glass, in the box: its two sides, or its two heights."""
    place = dict(vars(C.layouts))[s.layout.replace(" ", "_")]
    g, (w, h) = p.DISPLAY.glass, p.FRONT.window
    x, z = L.on_front(place, (g[0] + g[1]) / 2, (g[2] + g[3]) / 2)
    return (z - h / 2, z + h / 2) if heights else (x - w / 2, x + w / 2)


def plates(s):
    """The three small wall plates that close these holes, without screws and labels. wall_plates.py has the real ones."""
    n, t = p.PLATE.edge, p.PLATE.out
    out = []
    for name, (x0, x1, y0, y1, z0, z1) in openings(s):
        if name == "display":
            part = rounded_plate(x0 - n, x1 + n, y0 - t, y0, z0 - n, z1 + n, "y") - box(*display_window(s), y0 - 9, y1, *display_window(s, True))
        elif name == "connections":
            part = rounded_plate(x1, x1 + t, y0 - n, y1 + n, z0 - n, z1 + n, "x")
        else:
            part = rounded_plate(x0 - n, x1 + n, y1, y1 + t, z0 - n, z1 + n, "y")
        out.append((f"plate, {name}", part, "plate"))
    return out


def rounded_plate(x0, x1, y0, y1, z0, z1, normal):
    plate = box(x0, x1, y0, y1, z0, z1)
    axis = bd.Axis.X if normal == "x" else bd.Axis.Y
    return bd.fillet(plate.edges().filter_by(axis), 3)


def at_wall(c, depth, total, out=1.0):
    """From just inside the wall material to `depth` into the box."""
    return (c - out, c + depth) if c == 0 else (total - depth, total + out)


def posts(a, b, X, Y):
    """Wall posts of one base section: corner posts, and half posts where a seam meets a wall."""
    bx, by = B.corner_boss
    w, d = B.seam_post[0] / 2, B.seam_post[1]
    out = [box(*at_wall(cx, bx, X), *at_wall(cy, by, Y), 0, Z) for cx in (0, X) for cy in (0, Y)
           if a[0] < cx < a[1] and b[0] < cy < b[1]]
    for c, sign in ((a[0], 1), (a[1], -1)):                # seams from front to rear
        if 0 < c < X:
            out += [box(*sorted((c, c + sign * w)), *at_wall(y, d, Y), 0, Z) for y in (0, Y) if b[0] < y < b[1]]
    for c, sign in ((b[0], 1), (b[1], -1)):                # seams from left to right
        if 0 < c < Y:
            out += [box(*at_wall(x, d, X), *sorted((c, c + sign * w)), 0, Z) for x in (0, X) if a[0] < x < a[1]]
    return out


def seam_ribs(a, b, X, Y):
    """Upright ribs along the seam edges of the floor, half a rib on each side."""
    (x0, x1), (y0, y1) = a, b
    w, h = B.seam_rib[0] / 2, B.seam_rib[1]
    x_in, y_in = (max(x0, 0), min(x1, X)), (max(y0, 0), min(y1, Y))
    out = [box(*sorted((c, c + s * w)), *y_in, 0, h) for c, s in ((x0, 1), (x1, -1)) if 0 < c < X]
    return out + [box(*x_in, *sorted((c, c + s * w)), 0, h) for c, s in ((y0, 1), (y1, -1)) if 0 < c < Y]


def seam_holes(s, X, Y):
    """Screw holes across every seam of the base: three in each wall post and a row in each floor rib."""
    r, mid, d = C.screw_hole / 2, B.seam_rib[1] / 2 + 0.5, B.seam_post[1] / 2
    out = []
    xs, ys = [c - W for c in s.base_x], [c - W for c in s.base_y]
    for c in xs:
        out += [cylinder(c, y, z, r, 40, "x") for y in (d, Y - d) for z in C.post_screws]
        for a, b in zip([0, *ys], [*ys, Y]):
            out += [cylinder(c, y, mid, r, 40, "x") for y in screw_rows(a + 20, b - 20)]
    for c in ys:
        out += [cylinder(x, c, z, r, 40, "y") for x in (d, X - d) for z in C.post_screws]
        for a, b in zip([0, *xs], [*xs, X]):
            out += [cylinder(x, c, mid, r, 40, "y") for x in screw_rows(a + 20, b - 20)]
    return out


def tub_base(s, holes=True):
    """Base sections that carry their own walls."""
    X, Y = s.size[0] - 2 * W, s.size[1] - 2 * W
    R = C.corner_radius
    full = rounded(-W, X + W, -W, Y + W, -F, Z, R) - rounded(0, X, 0, Y, 0, Z + 1, R - W)
    for _, area in openings(s):
        x0, x1, y0, y1, z0, z1 = area
        full -= box(x0 - (1 if x0 == X else 0), x1 + (1 if x0 == X else 0), y0 - 1, y1 + 1, z0, z1)
    drilled = seam_holes(s, X, Y) if holes else []
    out = []
    for i, a in enumerate(spans(s.base_x, s.size[0])):
        for j, b in enumerate(spans(s.base_y, s.size[1])):
            part = full & box(*a, *b, -F - 1, Z + 1)
            part = part + posts(a, b, X, Y) + seam_ribs(a, b, X, Y)
            near = [h for h in drilled if a[0] - 1 < h.center().X < a[1] + 1 and b[0] - 1 < h.center().Y < b[1] + 1]
            out.append((f"base {name(i, len(s.base_x), j, len(s.base_y))}", part - near if near else part, "base"))
    return out


def name(i, nx, j, ny):
    across = {0: [""], 1: ["left", "right"], 2: ["left", "middle", "right"]}[nx][i]
    deep = {0: [""], 1: ["front", "rear"]}[ny][j]
    return f"{deep} {across}".strip()


def bar_depth(s):
    """How far the posts and rails of the frame reach into the box. Zero for the other concepts."""
    return C.frame_panel - W + C.frame_bar if s.kind == "frame" else 0


def lid(s, seam_rib=None):
    """Lid panels: a plate with a rib around its edge and across it."""
    X, Y = s.size[0] - 2 * W, s.size[1] - 2 * W
    h, t, gap = B.lid_rib, C.lid_rib_width, bar_depth(s) + C.lid_gap
    full = rounded(-W, X + W, -W, Y + W, Z, Z + LID, C.corner_radius)
    out = []
    for i, a in enumerate(spans(s.lid_x, s.size[0])):
        for j, b in enumerate(spans(s.lid_y, s.size[1])):
            part = full & box(*a, *b, Z - 1, Z + LID + 1)
            x0, x1 = max(a[0], gap), min(a[1], X - gap)
            y0, y1 = max(b[0], gap), min(b[1], Y - gap)
            edges = {"left": a[0] > 0, "right": a[1] < X}
            side = lambda k: seam_rib if seam_rib and edges[k] else h
            ribs = [box(x0, x0 + t, y0, y1, Z - side("left"), Z), box(x1 - t, x1, y0, y1, Z - side("right"), Z),
                    box(x0, x1, y0, y0 + t, Z - h, Z), box(x0, x1, y1 - t, y1, Z - h, Z)]
            nx, ny = max(1, round((x1 - x0) / C.lid_rib_step)), max(1, round((y1 - y0) / C.lid_rib_step))
            ribs += [box(x0 + (x1 - x0) * k / nx - t / 2, x0 + (x1 - x0) * k / nx + t / 2, y0, y1, Z - h, Z) for k in range(1, nx)]
            ribs += [box(x0, x1, y0 + (y1 - y0) * k / ny - t / 2, y0 + (y1 - y0) * k / ny + t / 2, Z - h, Z) for k in range(1, ny)]
            clear = [box(cx - bx - 0.5, cx + bx + 0.5, cy - by - 0.5, cy + by + 0.5, Z - 30, Z) for cx in (0, X) for cy in (0, Y)
                     for bx, by in [B.corner_boss]]
            w, d = B.seam_post[0] / 2 + 0.5, B.seam_post[1] + 0.5
            clear += [box(c - W - w, c - W + w, cy - d, cy + d, Z - 30, Z) for c in s.base_x for cy in (0, Y)]
            clear += [box(cx - d, cx + d, c - W - w, c - W + w, Z - 30, Z) for c in s.base_y for cx in (0, X)]
            if s.beam:
                half = B.beam[0] / 2 + 0.5
                clear += [box(c - W - half, c - W + half, 0, Y, Z - 30, Z) for c in s.lid_x]
            out.append((f"lid {name(i, len(s.lid_x), j, len(s.lid_y))}", part + (bd.Part() + ribs - clear), "lid"))
    return out


def beam(s):
    if not s.beam:
        return []
    Y = s.size[1] - 2 * W
    w, h = B.beam
    c, d = s.lid_x[0] - W, max(B.seam_post[1], bar_depth(s))
    return [("beam", box(c - w / 2, c + w / 2, d + 0.5, Y - d - 0.5, Z - h, Z), "beam")]


def panel_base(s, holes=True):
    """Flat floor panels with a rib around them, and separate flat walls screwed to that rib."""
    X, Y = s.size[0] - 2 * W, s.size[1] - 2 * W
    w, h = B.seam_rib[0] / 2, B.seam_rib[1]
    bx, by = B.corner_boss
    half, d = B.seam_post[0] / 2, B.seam_post[1]
    drilled = seam_holes(s, X, Y) if holes else []
    out = []
    xs, ys = spans(s.base_x, s.size[0]), spans(s.base_y, s.size[1])
    for i, a in enumerate(xs):
        for j, b in enumerate(ys):
            part = rounded(-W, X + W, -W, Y + W, -F, 0, C.corner_radius) & box(*a, *b, -F, 0)
            x0, x1, y0, y1 = max(a[0], 0), min(a[1], X), max(b[0], 0), min(b[1], Y)
            part += [box(x0, x0 + w, y0, y1, 0, h), box(x1 - w, x1, y0, y1, 0, h), box(x0, x1, y0, y0 + w, 0, h), box(x0, x1, y1 - w, y1, 0, h)]
            near = [q for q in drilled if q.center().Z < h and x0 - 1 < q.center().X < x1 + 1 and y0 - 1 < q.center().Y < y1 + 1]
            out.append((f"floor {name(i, len(s.base_x), j, len(s.base_y))}", part - near if near else part, "base"))
    shell = rounded(-W, X + W, -W, Y + W, 0, Z, C.corner_radius)
    holes_in_wall = [box(q[0] - 1 * (q[0] == X), q[1] + 1 * (q[0] == X), q[2] - 1, q[3] + 1, q[4], q[5]) for _, q in openings(s)]
    for i, a in enumerate(xs):
        for side, y0, y1, at in (("front", -W, 0, 0), ("rear", Y, Y + W, Y)):
            part = (shell & box(*a, y0, y1, 0, Z))
            post = []
            for c, sign in ((a[0], 1), (a[1], -1)):
                if 0 < c < X:
                    post.append(box(*sorted((c, c + sign * half)), *sorted((at, abs(at - d))), h, Z))
                else:
                    cx = 0 if c <= 0 else X
                    post.append(box(*sorted((cx, abs(cx - bx))), *sorted((at, abs(at - by))), h, Z))
            out.append((f"wall {side} {name(i, len(s.base_x), 0, 0)}", part + post - holes_in_wall, "wall"))
    for j, b in enumerate(ys):
        for side, x0, x1, at in (("left", -W, 0, 0), ("right", X, X + W, X)):
            part = shell & box(x0, x1, max(b[0], 0), min(b[1], Y), 0, Z)
            post = [box(*sorted((at, abs(at - d))), *sorted((c, c + sign * half)), h, Z) for c, sign in ((b[0], 1), (b[1], -1)) if 0 < c < Y]
            out.append((f"wall {side} {['front', 'rear'][j]}", part + post - holes_in_wall, "wall"))
    return out


def frame_base(s):
    """Posts and rails that carry the load, with thin panels screwed on from outside."""
    X, Y = s.size[0] - 2 * W, s.size[1] - 2 * W
    q, t = C.frame_bar, C.frame_panel
    cx, cy = [c - W for c in s.base_x], [c - W for c in s.base_y]
    xs, ys = [0, *cx, X], [0, *cy, Y]
    out = []
    side = -W + t                                         # panels sit in front of the frame
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            if x in (0, X) or y in (0, Y):
                x0 = {0: side, X: X - side - q}.get(x, x - q / 2)
                y0 = {0: side, Y: Y - side - q}.get(y, y - q / 2)
                out.append((f"post {i}{j}", box(x0, x0 + q, y0, y0 + q, -F + t, Z), "post"))
    for low, z0 in (("bottom", -F + t), ("top", Z - q)):
        for a, b in zip(xs, xs[1:]):
            for where, y0 in (("front", side), ("rear", Y - side - q)):
                x0, x1 = a + (side + q if a == 0 else q / 2), b - (side + q if b == X else q / 2)
                out.append((f"rail {low} {where} {xs.index(a)}", box(x0, x1, y0, y0 + q, z0, z0 + q), "rail long"))
        for a, b in zip(ys, ys[1:]):
            for where, x0 in (("left", side), ("right", X - side - q)):
                y0, y1 = a + (side + q if a == 0 else q / 2), b - (side + q if b == Y else q / 2)
                out.append((f"rail {low} {where} {ys.index(a)}", box(x0, x0 + q, y0, y1, z0, z0 + q), "rail short"))
    for c in cx:                                          # the floor needs a cross to stand on
        out.append(("rail floor", box(c - q / 2, c + q / 2, side + q, Y - side - q, -F + t, -F + t + q), "rail floor"))
    holes_in_wall = [box(o[0] - 9 * (o[0] == X), o[1] + 9 * (o[0] == X), o[2] - 9 * (o[0] != X), o[3] + 9 * (o[0] != X), o[4], o[5])
                     for _, o in openings(s)]
    skin = rounded(-W, X + W, -W, Y + W, -F, Z, 3)
    for i, a in enumerate(spans(s.base_x, s.size[0])):
        for j, b in enumerate(spans(s.base_y, s.size[1])):
            out.append((f"floor {i}{j}", skin & box(*a, *b, -F, -F + t), "base"))
        for where, y0, y1 in (("front", -W, -W + t), ("rear", Y + W - t, Y + W)):
            part = (skin & box(*a, y0, y1, -F + t, Z)) - holes_in_wall
            out.append((f"panel {where} {i}", part, "wall"))
    for j, b in enumerate(spans(s.base_y, s.size[1])):
        for where, x0, x1 in (("left", -W, -W + t), ("right", X + W - t, X + W)):
            part = (skin & box(x0, x1, max(b[0], -W + t), min(b[1], Y + W - t), -F + t, Z)) - holes_in_wall
            out.append((f"panel {where} {j}", part, "wall"))
    # the bars get a cut-out where a wall plate or the display sits
    return [(n, part - holes_in_wall if n.startswith(("rail", "post")) else part, k) for n, part, k in out]


def parts(s):
    """All parts of a concept: (name, shape, kind)."""
    base = {"tub": tub_base, "panels": panel_base, "frame": frame_base}[s.kind]
    return base(s) + lid(s, seam_rib=None if s.beam else C.lid_seam_rib) + beam(s) + plates(s)


def assembly(s):
    children = []
    for label, shape, kind in parts(s):
        solids = shape.solids()
        if len(solids) != 1:
            raise ValueError(f"{s.key}: {label} is {len(solids)} pieces, not one")
        solids[0].label, solids[0].color = label, C.colors[kind]
        children.append(solids[0])
    return bd.Compound(label=s.key, children=children)


@model
def four_equal():
    return assembly(by_key("four_equal"))


@model
def four_uneven():
    return assembly(by_key("four_uneven"))


@model
def six():
    return assembly(by_key("six"))


@model
def three_slices():
    return assembly(by_key("three_slices"))


@model
def flat_panels():
    return assembly(by_key("flat_panels"))


@model
def frame():
    return assembly(by_key("frame"))


ALL = (four_equal, four_uneven, six, three_slices, flat_panels, frame)


def print_pose(label, kind, part):
    """Turn a part the way it prints: visible face or longest side down, long bars across the bed."""
    turn = {"lid": (180, 0, 0), "post": (90, 0, 0)}.get(kind, (0, 0, 0))
    for word, angle in (("front", (90, 0, 0)), ("rear", (-90, 0, 0)), ("left", (0, -90, 0)), ("right", (0, 90, 0)),
                        ("display", (90, 0, 0)), ("connections", (0, 90, 0)), ("mains", (-90, 0, 0))):
        if kind in ("wall", "plate") and word in label.split(",")[-1].split()[:2]:
            turn = angle
            break
    part = bd.Rot(*turn) * part
    if max(part.bounding_box().size) > p.PRINTER.bed[0]:
        part = bd.Rot(0, 0, 45) * part
    b = part.bounding_box()
    return bd.Pos(-b.min.X, -b.min.Y, -b.min.Z) * part


def side_by_side(bars, gap=8):
    """Several equal bars on one plate."""
    out, y = [], 0
    for bar in bars:
        size = bar.bounding_box().size
        bar = bar if size.X >= size.Y else bd.Rot(0, 0, 90) * bar
        b = bar.bounding_box()
        out.append(bd.Pos(-b.min.X, y - b.min.Y, 0) * bar)
        y += b.size.Y + gap
    return bd.Compound(children=out)


def write_stl(folder):
    """One STL per different part, and parts.json with how many of it each concept needs."""
    import json
    folder.mkdir(parents=True, exist_ok=True)
    seen, rows = {}, []
    for concept in ALL:
        handle = concept()
        groups = {}
        for child in handle.shape.children:
            kind = next(k for k, v in KIND.items() if child.label.startswith(v))
            groups.setdefault("bars" if kind in ("post", "rail") else child.label, []).append((kind, child))
        bars = {}
        for kind, child in groups.pop("bars", []):
            bars.setdefault((kind, round(child.volume / 10)), []).append((kind, child))
        jobs = [(label, kind, print_pose(label, kind, child)) for label, [(kind, child)] in groups.items()]
        for (kind, _), some in bars.items():
            posed = [print_pose(c.label, kind, c) for _, c in some]
            jobs.append((f"{len(some)} × {kind}", kind, side_by_side(posed) if len(some) > 1 else posed[0]))
        for label, kind, shape in jobs:
            size = [round(v, 1) for v in shape.bounding_box().size]
            key = (kind, round(shape.volume / 20), *sorted(size[:2]), size[2])
            if key not in seen:
                seen[key] = f"part{len(seen) + 1:02}.stl"
                bd.export_stl(shape, str(folder / seen[key]), tolerance=0.05, angular_tolerance=0.3)
            same = next((r for r in rows if r["concept"] == handle.name and r["stl"] == seen[key]), None)
            if same:
                same["count"] += 1
            else:
                rows.append({"concept": handle.name, "part": label, "kind": kind, "count": 1, "stl": seen[key], "size": size,
                             "cm3": round(shape.volume / 1000, 1)})
    (folder / "parts.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(seen), "different parts written to", folder)


KIND = {"base": ("base", "floor"), "wall": ("wall", "panel"), "lid": "lid", "beam": "beam", "plate": "plate",
        "post": "post", "rail": "rail"}

if __name__ == "__main__":
    if sys.argv[1:2] == ["stl"]:
        write_stl(Path(sys.argv[2]))
    else:
        for concept in ALL:
            concept()
