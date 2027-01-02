"""Fit check with heights, plugs and wire space, for the starting layout and the corrected one.

python enclosure/src/fit_check.py      prints every check and the space that is left
"""
import sys
from itertools import combinations

import numpy as np

import layout as L

p = L.p
X, Y, Z = L.INSIDE


def far(a, b):
    return f"{a.part} {a.name} / {b.part} {b.name}: {a.gap(b):.1f}"


def collisions(place):
    """Two things in the same space. Trays may be notched around posts, gland and jack."""
    bad = []
    for a, b in combinations(L.everything(place), 2):
        same = a.part == b.part or {a.kind, b.kind} == {"wires"}
        notch = "tray" in (a.kind, b.kind) and any("post" in o.name or o.name in ("gland", "jack") for o in (a, b))
        if not same and not notch and a.overlaps(b):
            bad.append(f"{a.part} {a.name} and {b.part} {b.name}")
    return not bad, "none" if not bad else "; ".join(bad)


def inside(place):
    out = [f"{b.part} {b.name}" for b in L.everything(place)
           if b.x0 < 0 or b.y0 < 0 or b.x1 > X or b.y1 > Y or b.z0 < 0 or b.z1 > Z]
    return not out, "all parts" if not out else "outside: " + "; ".join(out)


def solder_points(place):
    """Rails, pads and supports must not touch the solder points under their own board."""
    b = L.boards(place)
    bad = sorted({f"{r.part} {r.name}" for r in b for q in b if r.kind == "support" and q.name == "solder points"
                  and r.part == q.part and r.overlaps(q)})
    return not bad, "nothing touches them" if not bad else "touched by " + ", ".join(bad)


def lid_height(place):
    """Free height above every part: to the lid ribs, or to the beam where a part sits under it."""
    beam = next(b for b in L.shell(place) if b.name == "beam")
    free = [((beam.z0 if b.x0 < beam.x1 and beam.x0 < b.x1 else L.LID_RIBS) - b.z1, b)
            for b in L.boards(place) + L.wall_parts(place) if b.part != "display"]
    v, b = min(free, key=lambda t: t[0])
    return v >= p.RULE.lid_free, f"{v:.1f} above {b.part} {b.name}"


def beside_screws(place):
    """Free space from each row of screw terminals to the next solid thing."""
    _, under, top = L.heights(place)
    solid = [b for b in L.everything(place) if b.kind != "tray" and b.name != "corner stop"]
    rows = []
    for part, board, at in (("aurelia", p.AURELIA, place.aurelia), ("detector", p.DETECTOR, place.detector),
                            ("relay", p.RELAY, place.relay)):
        w, d = board.size
        for side, (x0, x1, y0, y1) in vars(board.screws).items():
            row = L.Block(part, side, "low", at[0] + x0, at[0] + x1, at[1] + y0, at[1] + y1, under, top + 14)
            near = [b for b in solid if b.part != part and b.z0 < row.z1 and b.z1 > row.z0]
            if side in ("front", "rear"):
                near = [b for b in near if b.x0 < row.x1 and b.x1 > row.x0]
                free = min([at[1] - b.y1 for b in near if b.y1 <= at[1]] + [at[1]]) if side == "front" else \
                    min([b.y0 - at[1] - d for b in near if b.y0 >= at[1] + d] + [Y - at[1] - d])
            else:
                near = [b for b in near if b.y0 < row.y1 and b.y1 > row.y0]
                edge = max(at[0] + w, row.x1)
                free = min([at[0] - b.x1 for b in near if b.x1 <= at[0]] + [at[0]]) if side == "left" else \
                    min([b.x0 - edge for b in near if b.x0 >= edge] + [X - edge])
            rows.append((free, f"{part} {side} {free:.0f}"))
    return min(r[0] for r in rows) >= p.RULE.beside_screws, ", ".join(r[1] for r in rows)


def mains_distance(place):
    """Mains parts to low-voltage parts on other boards, and to the walls."""
    blocks = L.boards(place) + L.wall_parts(place)
    live = [b for b in blocks if b.kind == "live"]
    low = [b for b in blocks if b.kind in ("low", "wires")]
    pairs = [(a.gap(b), far(a, b)) for a in live for b in low if a.part != b.part]
    walls = [(min(b.x0, X - b.x1, b.y0, Y - b.y1), f"{b.part} {b.name} to a wall: "
              f"{min(b.x0, X - b.x1, b.y0, Y - b.y1):.1f}") for b in live if b.name != "gland"]
    (v1, t1), (v2, t2) = min(pairs), min(walls)
    return min(v1, v2) >= p.RULE.mains, f"{t1}; {t2}"


def metal_screws(place):
    """Metal screws in the wall seams and in the three wall plates must stay away from mains parts. If not, use nylon there."""
    d = p.BOX.seam_post[1]
    near = []
    for post in (b for b in L.shell(place) if b.name == "seam post"):
        side = "left" if post.x0 == 0 else "right" if post.x1 == X else "front" if post.y0 == 0 else "rear"
        gap = min(post.gap(b) for b in L.boards(place) if b.kind == "live")
        if gap < p.RULE.mains:
            near.append(f"{side} wall seam {gap:.1f}")
    live = [b for b in L.boards(place) + L.wall_parts(place) if b.kind == "live"]
    plates, which = min((s.gap(b), f"{s.name} to {b.part} {b.name}") for s in L.plate_screws(place) for b in live)
    if plates < p.RULE.mains:
        near.append(f"{which} {plates:.1f}")
    ok = all(n.split()[0] in place.nylon_seams for n in near)
    return ok, ("nylon screws there: " if ok else "metal screws too close: ") + ", ".join(near) if near else f"no mains part near a wall seam; {which} {plates:.1f}"


def tray_notches(place):
    """Fixed things above a tray stop it from coming out: cut a notch, or it is a fault if a board is in the way."""
    fixed = L.wall_parts(place) + [b for b in L.shell(place) if b.name != "floor rib"]
    halves = {"left tray": ("aurelia", "detector"), "right tray": ("relay", "arduino", "breadboard")}
    notches, bad = [], []
    for tray in L.trays(place):
        for f in fixed:
            if f.above(tray) or f.overlaps(tray) or f.gap(tray) < p.TRAY.notch:
                notches.append(f"{tray.name}: {f.part if f.part != 'shell' else ''} {f.name}".replace(":  ", ": "))
        for b in L.boards(place):
            if b.part in halves[tray.name] and b.kind != "wires":
                bad += [f"{b.part} {b.name} under {f.name}" for f in fixed if f.above(b)]
    text = "boards lift straight out; " if not bad else "; ".join(bad) + "; "
    return not bad, text + f"{len(notches)} notches in the trays ({', '.join(sorted(set(notches)))})"


def one_board_out(place):
    """No part sits above another part, so each one comes out alone."""
    b = [b for b in L.boards(place) + L.wall_parts(place) if b.kind != "wires"]
    bad = {f"{f.part} over {q.part}" for q in b for f in b if f.part != q.part and f.above(q)}
    return not bad, "each part lifts out alone" if not bad else "; ".join(sorted(bad))


def screw_ends(place):
    """Nuts under the tray must miss the floor and the seam ribs."""
    stack = p.MOUNT.board + place.spacer + p.MOUNT.rail_height + p.TRAY.thick
    length = min(s for s in p.MOUNT.screws if s >= stack + p.MOUNT.nut_height)
    tip = place.tray_gap - (length - stack)
    w = p.ARDUINO.size[0]
    spots = [("aurelia", place.aurelia, p.AURELIA.holes), ("detector", place.detector, p.DETECTOR.holes),
             ("relay", place.relay, p.RELAY.holes),
             ("arduino", place.arduino, [(w - x, p.ARDUINO.sheet_width - y) for x, y in p.ARDUINO.holes_from_jack])]
    ribs = [b for b in L.shell(place) if b.name == "floor rib"]
    r = p.MOUNT.nut / 2
    hits = [f"{part} ({at[0] + x:.0f}, {at[1] + y:.0f})" for part, at, points in spots for x, y in points for b in ribs
            if b.x0 - r < at[0] + x < b.x1 + r and b.y0 - r < at[1] + y < b.y1 + r and tip < b.z1]
    ok = tip >= 0 and not hits
    return ok, f"{length} mm screws end {tip:.1f} above the floor" + (f", over a seam rib at {', '.join(hits)}" if hits else ", no nut over a seam rib")


def usb(place):
    x = place.arduino[0] + p.ARDUINO.size[0] + p.USB.out
    gap = X - x
    into = p.BOX.wall - (p.USB.plug_gap - gap)
    y = place.arduino[1] + p.USB.centre
    z = L.heights(place)[2] + p.USB.centre_height
    return gap >= p.USB.wall_gap - 1e-6, (f"socket {gap:.1f} from the wall, centre at Y {y:.1f}, Z {z:.1f}; the plug body goes "
                                          f"{into:.1f} into the wall, so the opening must fit the body")


def printer(place):
    """Trays, the largest base and lid sections with their brim on the bed, beside the blocked corner."""
    bx, by, bz = p.PRINTER.bed
    cx, cy = p.PRINTER.blocked
    b = 2 * p.PRINTER.brim
    w, d = (max(c + p.BOX.wall, total - c - p.BOX.wall) for c, total in zip(L.seams(place), p.BOX.size))
    parts = {"base section": (w, d, p.BOX.size[2] - p.BOX.lid), "lid section": (w, d, p.BOX.lid + p.BOX.lid_rib)}
    for t in L.trays(place):
        parts[t.name] = (t.x1 - t.x0, t.y1 - t.y0, t.z1 - t.z0 + p.MOUNT.rail_height + 10)
    top = L.heights(place)[2] + p.AURELIA.blocks.transformer[4] + p.MOUNT.cover_air + p.MOUNT.cover_wall
    parts["mains cover"] = (*cover(place)[:2], top - (place.tray_gap + p.TRAY.thick))
    bad = []
    for name, (w, d, h) in parts.items():
        w, d = max(w, d), min(w, d)
        ok = w + b <= bx and h <= bz and (d + b <= by - cy or w + b <= bx - cx or d + b <= by - cx)
        bad += [] if ok else [f"{name} {w:.0f} x {d:.0f}"]
    return not bad, "all large parts fit with a 3 mm brim" if not bad else "too big: " + ", ".join(bad)


def cover(place):
    """Footprint of the mains cover: from the left wall to just past the optocouplers."""
    right = place.detector[0] + p.DETECTOR.blocks.optocouplers[1]
    front = place.aurelia[1] + p.AURELIA.live[1][2] - p.MOUNT.cover_air
    return right - 3, Y - 2 - front, right, front


def mains_cover(place):
    top = L.heights(place)[2] + p.AURELIA.blocks.transformer[4] + p.MOUNT.cover_air + p.MOUNT.cover_wall
    side = place.aurelia[0] - p.BOX.seam_post[1]
    w, d, *_ = cover(place)
    ok = L.LID_RIBS - top >= 5 and side >= p.MOUNT.cover_wall + 1
    return ok, f"{w:.0f} x {d:.0f}, {L.LID_RIBS - top:.1f} below the lid ribs, {side:.1f} between board and wall post"


def display(place):
    """The front plate must lie on plain wall: below the lid, and beside the posts. Its screws need a rib behind the wall."""
    x0, x1, z0, z1 = L.front_opening(place)
    n = p.PLATE.edge
    posts = [b for b in L.shell(place) if b.name in ("corner post", "seam post") and b.y0 == 0]
    side = min(max(b.x0 - x1, x0 - b.x1) for b in posts) - n
    card = next(b for b in L.wall_parts(place) if b.part == "display")
    free = min(card.x0 - x0, x1 - card.x1, card.z0 - z0, z1 - card.z1)
    ok = z0 - n > 0 and z1 + n < Z and side > 0 and free >= 1
    return ok, (f"plate {x1 - x0 + 2 * n:.0f} x {z1 - z0 + 2 * n:.0f} from Z {z0 - n:.1f} to {z1 + n:.1f}, {side:.0f} beside the next post, "
                f"card {free:.1f} smaller than the wall opening on its tightest side")


CHECKS = (("Two things in one place", collisions), ("Inside the walls", inside),
          ("Solder points under the boards", solder_points), ("Free height under the lid", lid_height),
          ("Display plate", display),
          ("Beside the screw terminals", beside_screws), ("Mains distance", mains_distance),
          ("Metal screws near mains", metal_screws), ("Trays come out", tray_notches), ("Single parts come out", one_board_out),
          ("Nuts under the trays", screw_ends), ("USB", usb), ("Mains cover", mains_cover), ("Printer bed", printer))


def space(place, step=2):
    """Volume and floor area taken by each group, counted on a 2 mm grid. Nothing is counted twice."""
    grid = np.zeros((round(X / step), round(Y / step), round(Z / step)), np.uint8)

    def fill(blocks):
        before = np.count_nonzero(grid), np.count_nonzero(grid.any(2))
        for b in blocks:
            s = [slice(max(round(a / step), 0), max(round(c / step), round(a / step) + 1)) for a, c in
                 ((b.x0, b.x1), (b.y0, b.y1), (b.z0, b.z1))]
            grid[tuple(s)] = 1
        return (np.count_nonzero(grid) - before[0]) * step ** 3 / 1e6, (np.count_nonzero(grid.any(2)) - before[1]) * step ** 2 / 100

    parts = L.boards(place) + L.wall_parts(place)
    screws = []
    top = L.heights(place)[2]
    for part, board, at in (("aurelia", p.AURELIA, place.aurelia), ("detector", p.DETECTOR, place.detector),
                            ("relay", p.RELAY, place.relay)):
        n = p.RULE.beside_screws
        w, d = board.size
        for side, (x0, x1, y0, y1) in vars(board.screws).items():
            area = {"front": (x0, x1, -n, 0), "rear": (x0, x1, d, d + n), "left": (-n, 0, y0, y1),
                    "right": (w, w + n, y0, y1)}[side]
            screws.append(L.Block(part, side, "wires", at[0] + area[0], at[0] + area[1], at[1] + area[2],
                                  at[1] + area[3], top, top + 28))
    shell = L.shell(place)
    ribs = L.Block("shell", "lid ribs", "shell", 0, X, 0, Y, L.LID_RIBS, Z)
    rows = [("Posts, floor ribs, beam", fill(shell))]
    grid_area = np.count_nonzero(grid.any(2))
    rows += [("Trays, rails and supports", fill(L.trays(place) + [b for b in parts if b.kind == "support"])),
             ("Boards and parts", fill([b for b in parts if b.kind not in ("support", "wires")])),
             ("Plugs and wires at the screws", fill([b for b in parts if b.kind == "wires"] + screws)),
             ("Lid ribs", fill([ribs]))]
    # floor area seen from above: only what blocks a cable at board height or higher
    plan = np.zeros((round(X), round(Y)), np.uint8)
    taken = []
    for name, blocks in (("posts", [b for b in shell if "post" in b.name]),
                         ("parts", [b for b in parts if b.kind not in ("support", "wires")]),
                         ("plugs and wires", [b for b in parts if b.kind == "wires"] + screws)):
        n = np.count_nonzero(plan)
        for b in blocks:
            plan[round(max(b.x0, 0)):round(b.x1), round(max(b.y0, 0)):round(b.y1)] = 1
        taken.append((name, (np.count_nonzero(plan) - n) / 100))
    return rows, X * Y * Z / 1e6, taken, X * Y / 100


def main():
    ok_all = True
    for title, place in (("STARTING LAYOUT", p.START), ("CORRECTED LAYOUT", p.PLACE)):
        print(f"\n{title}")
        for name, check in CHECKS:
            ok, text = check(place)
            print(f"  {'ok  ' if ok else 'FAIL'} {name}: {text}")
            ok_all &= ok or place is p.START
    rows, total, taken, area = space(p.PLACE)
    print(f"\nSPACE, corrected layout: inside {X:g} x {Y:g} x {Z:g} = {total:.2f} litres")
    left = total
    for name, (v, _) in rows:
        left -= v
        print(f"  {name:32} {v:5.2f} l   left {left:5.2f} l")
    print("  seen from above: " + ", ".join(f"{n} {a:.0f}" for n, a in taken) +
          f", free {area - sum(a for _, a in taken):.0f} of {area:.0f} cm2")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
