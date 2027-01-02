"""The print plates of Phase 3 as Bambu Studio projects. Every piece brings its own settings.

cad run enclosure/src/test_pieces.py files FOLDER         first: the pieces of plate 1 as STL files
cad run enclosure/src/test_walls.py files FOLDER          the same for plates 2 and 3
cad run enclosure/src/second_print.py files FOLDER        the same for the second print
python enclosure/src/test_plate.py FOLDER NAME [NAME ...]      writes out/03_test_pieces/NAME.3mf and checks it

NAME is all_tests (every piece on one plate), plate_1, plate_2, plate_3 (the same pieces on three plates) or second_print.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from math import cos, radians
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import layout as L
import plate as P

p = P.p
OUT = Path(__file__).resolve().parents[1] / "out/03_test_pieces"

BRIM = {"brim_type": "outer_only", "brim_width": p.PRINTER.brim}
BOX = {"wall_loops": 3, "sparse_infill_density": "20%", "sparse_infill_pattern": "gyroid", **BRIM}      # the lighter setting we want to prove
TRAY = {**BOX, "wall_loops": 4}
SMALL = {"wall_loops": 6, "sparse_infill_density": "25%", "outer_wall_speed": "60,60", "brim_type": "no_brim"}   # what "0.20mm Strength" changes
SOLID = {"sparse_infill_density": "100%", "sparse_infill_pattern": "zig-zag"}
THIN = {"wall_loops": 4, **SOLID, "brim_type": "no_brim"}                                      # 3 thick plates are solid
FINE = {"layer_height": 0.16, "top_shell_layers": 6, "bottom_shell_layers": 4}                 # what "0.16mm Optimal" changes
EDGES = {"overhang_1_4_speed": "60,60", "overhang_2_4_speed": "30,30", "overhang_3_4_speed": "10,10"}    # and its speeds on slanted edges
OPTIMAL = "0.16mm Optimal @BBL X1C"
PINS = ("pin_1_dot", "pin_2_dots", "pin_3_dots", "pin_4_dots")
WIDER = ("pin_48", "pin_49", "pin_50")                                                        # the same pins, for the second print
CLIPS = ("clip_jumper_wires", "clip_flat_cable", "clip_cable_tie")
ZONE = "Solid zone, so the rail can be drilled"


def item(at, name, title, settings, *zone):
    return P.Item(f"{name}.stl", title, at[name], settings, zone)


def of(r, word):
    """All printed moves of the pieces whose name holds this word."""
    return [m for name, some in r.parts if word in name for m in some]


def common(r, items):
    """What every plate has to show."""
    names = {name for name, _ in r.parts}
    space, a, b = P.nearest(r.parts)
    brims = {name for name, some in r.parts if any(m.kind == "Brim" for m in some)}
    return [
        (f"all {len(items)} different parts are on the plate, {len(r.parts)} pieces in total",
         names == {i.name for i in items} and len(r.parts) == sum(len(i.at) for i in items)),
        ("the print stays on the bed", r.on_bed),
        ("clear of the blocked corner", not r.corner),
        (f"the printer's own lines end at Y {r.own[3]:.1f}, the pieces begin at Y {r.area[2]:.1f}", r.area[2] > r.own[3] + 2),
        (f"at least {space:.1f} between two pieces, brims included ({a[2:].split(',')[0]}, {b[2:].split(',')[0]})", space >= p.TEST.apart),
        ("no supports", not any("Support" in k for k in r.kinds)),
        ("brim only on the box pieces", brims == {i.name for i in items if i.settings["brim_type"] == "outer_only"}),
        (f"presets unchanged: {r.settings['print_settings_id']}, {r.settings['curr_bed_type']}", r.settings["wall_loops"] == "2")]


def share(moves, x0, x1, y0, y1, z0, z1):
    """How much of a block is plastic."""
    return P.plastic(moves, x0, x1, y0, y1, z0, z1) / ((x1 - x0) * (y1 - y0) * (z1 - z0))


# ------------------------------------------------------------------ tests 1 to 3: joint, inserts, rail and clips
def pieces_1(at):
    return [
        item(at, "joint_half_a", "1 Joint half A (inserts)", BOX),
        item(at, "joint_half_b", "1 Joint half B (screw heads)", BOX),
        *(item(at, name, f"1 Pin, {name[4:].replace('_', ' ')} = {gap:.2f} gap per side", SMALL) for name, gap in zip(PINS, p.TEST.pin_gaps)),
        item(at, "insert_block", "2 Insert block", BOX),
        item(at, "tray_piece", "3 Tray piece with rail", TRAY, "solid_zone_for_the_slicer.stl", ZONE, SOLID),
        item(at, "clip_jumper_wires", "3 Clip for jumper wires", SMALL),
        item(at, "clip_flat_cable", "3 Clip for the flat cable", SMALL),
        item(at, "clip_cable_tie", "3 Base for a cable tie", SMALL),
    ]


def pin_widths(r, gaps):
    """The flat pins: how far their printed width is off at most, and whether there are two of each. They lie along X on the bed."""
    wide = {}
    for name, some in r.parts:
        if "Pin" in name:
            ys = [y for m in some if m.kind == "Outer wall" and abs(m.z - 2) < 0.01 for _, y in m.points]
            wide.setdefault(name, []).append(max(ys) - min(ys) + 0.42)
    found = [widths for _, widths in sorted(wide.items())]
    worst = max(abs(w - (p.JOINT.socket[0] - 2 * g)) for g, widths in zip(gaps, found) for w in widths)
    return worst, len(found) == len(gaps) and all(len(widths) == 2 for widths in found)


def checks_1(r, at):
    a, tray = of(r, "half A"), of(r, "Tray piece")
    (hx, hy), (tx, ty) = at["joint_half_a"][0], at["tray_piece"][0]
    layer = lambda z: round(round(z / 0.2) * 0.2, 2)
    wall = P.crossings(a, layer(33), (hx + 10, hy - 2), (hx + 10, hy + 6))
    plate = P.crossings(tray, layer(2), (tx + 30, ty + 37), (tx + 30, ty + 50))
    high = p.TRAY.thick + p.MOUNT.rail_height
    rail = share(tray, tx + 25, tx + 30, ty + 3, ty + 9, 0.2, high - 0.6)
    beside = share(tray, tx + 20, tx + 24, ty + 36, ty + 41, 0.2, p.TRAY.thick)
    worst, two = pin_widths(r, p.TEST.pin_gaps)
    return [
        (f"joint halves: 3 wall lines on each side ({wall} lines across the wall)", wall == 6),
        (f"tray piece: 4 wall lines ({plate} at its edge)", plate == 4),
        (f"the rail is solid ({rail:.0%} plastic, the tray beside it {beside:.0%})", rail > 0.93 and beside < 0.8),
        (f"pins: printed width within {worst:.3f} of the plan, two of each", worst < 0.02 and two),
    ]


# ------------------------------------------------------------------ tests 4 and 5: USB corner and wall plates
def pieces_2(at):
    return [
        item(at, "usb_corner", "4 USB corner", TRAY, "solid_rails_for_the_slicer.stl", ZONE, SOLID),
        item(at, "usb_plate", "4 USB plate", {**THIN, **FINE}),
        item(at, "blank_plate", "4 Blank plate", {**THIN, **FINE}),
        item(at, "rear_plate", "5 Rear plate, PLA only for this test", {**THIN, **FINE}),
    ]


def step(moves):
    """Layer height after the first layer, and the highest printed layer."""
    z = sorted({round(m.z, 3) for m in moves})
    return round((z[-1] - z[0]) / (len(z) - 1), 3), z[-1]


def off(found, wanted):
    return max(abs(a - b) for a, b in zip(found, wanted))


def on_bed(corner, half, u, v):
    """A point of a wall plate, seen from outside, as a place on the bed. The plate lies on its visible face."""
    return corner[0] + half[0] + u, corner[1] + half[1] - v


def usb_hole(plate, corner):
    """The USB opening of the right plate: its middle on the bed, and its printed width and height."""
    y0, y1, z0, z1 = L.wall_openings(p.PLACE)["right"]
    half = ((y1 - y0) / 2 + p.PLATE.edge, (z1 - z0) / 2 + p.PLATE.edge)
    usb_z = L.heights(p.PLACE)[2] + p.USB.centre_height
    centre = on_bed(corner, half, p.PLACE.arduino[1] + p.USB.centre - (y0 + y1) / 2, usb_z - (z0 + z1) / 2)
    return centre, (P.width(plate, 1.8, centre, 0), P.width(plate, 1.8, centre, 90))


def over_opening(wall, low, box, thin):
    """The first layer above the opening in the right wall, which stands on the bed at height `low` of the box. Its lines must run along
    the wall and rest on `thin` posts. box(x, y): a place in the box on the bed. Returns one result."""
    X, (y0, y1, z0, z1) = L.INSIDE[0], L.wall_openings(p.PLACE)["right"]
    top = min(m.z for m in wall if m.z > z1 - low + 0.05)
    (xa, ya), (xb, yb) = box(X, y0 + 1), box(X + p.BOX.wall, y1 - 1)
    over = [m for m in wall if m.z == top and all(xa - 0.1 < x < xb + 0.1 for x, _ in m.points)]
    across = [abs(q[0] - o[0]) for m in over for o, q in zip(m.points, m.points[1:]) if ya < o[1] < yb and ya < q[1] < yb]
    post = P.walls_from(wall, (z0 + z1) / 2 - low, box(X + 2, y0 + 1), box(X + 2, y1 - 1))
    return (f"above the opening: {len(over)} lines, none runs across the wall, and {thin} thin post{'s are' if thin > 1 else ' is'} there ({len(post)} lines)",
            len(over) >= 4 and max(across, default=9) < 1 and len(post) == 2 * thin)


def checks_2(r, at):
    corner, usb, rear = of(r, "USB corner"), of(r, "USB plate"), of(r, "Rear plate")
    # the corner stands on the bed the way it stands in the box; these are its lowest box positions
    X, _, _ = L.INSIDE
    ax, ay = p.PLACE.arduino
    (y0, y1, z0, z1), extra = L.wall_openings(p.PLACE)["right"], p.PLATE.edge + p.TEST.usb_corner[1]
    bx, by = at["usb_corner"][0]
    box = lambda x, y: (bx + x - ax - p.TEST.usb_corner[0], by + y - (y0 - extra))
    low, (tray, under, _) = p.PLACE.tray_gap, L.heights(p.PLACE)
    middle = (y0 + y1) / 2
    layer = lambda h: round(round(h / 0.2) * 0.2, 2)
    wall = P.crossings(corner, layer(tray - low + 2), box(X - 1.5, middle + 5), box(X + 6, middle + 5))
    (a, b), (c, d) = box(ax + 60, ay + 3), box(ax + 80, ay + 9)
    rail = share(corner, a, c, b, d, tray - low, tray - low + 9.6)
    (a, b), (c, d) = box(ax + 60, ay + 20), box(ax + 80, ay + 34)
    beside = share(corner, a, c, b, d, 0.2, tray - low)
    # openings, read from the printed lines
    centre, hole = usb_hole(usb, at["usb_plate"][0])
    rx, ry = at["rear_plate"][0]
    gland = P.round_width(rear, 1.8, (rx + 40, ry + 40))
    text = share([m for m in usb if m.z < 0.21], centre[0] - 9, centre[0] + 9, centre[1] - 17.5, centre[1] - 11, 0, 0.2)
    plain = share([m for m in usb if m.z < 0.21], centre[0] - 9, centre[0] + 9, centre[1] + 11, centre[1] + 17.5, 0, 0.2)
    steps = {name: step(some) for name, some in r.parts if name[0] in "45"}
    return [
        (f"USB corner: 4 wall lines on each side ({wall} lines across the wall)", wall == 8),
        (f"the rails are solid ({rail:.0%} plastic, the tray between them {beside:.0%})", rail > 0.93 and beside < 0.8),
        over_opening(corner, low, box, 1),
        (f"USB opening {hole[0]:.2f} × {hole[1]:.2f}", off(hole, p.USB.opening) < 0.05),
        (f"hole for the gland {min(gland):.2f} to {max(gland):.2f} wide", off(gland, [p.PLATE.gland_hole] * 2) < 0.05),
        (f"the label is open in the first layer ({text:.0%} plastic, beside it {plain:.0%})", text < plain - 0.1),
        ("layers: " + ", ".join(f"{n[2:].split(',')[0]} {s:g} to {z:g}" for n, (s, z) in sorted(steps.items())),
         all(s == (0.2 if "corner" in n else 0.16) for n, (s, _) in steps.items())),
    ]


# ------------------------------------------------------------------ test 6: display front and push pins
def pieces_3(at, thin=THIN):
    return [
        item(at, "display_front", "6 Display front", thin),
        *(item(at, f"push_pin_{i}", f"6 Push pin, {i} notch{'es' * (i > 1)} = {t} thick", {**thin, "outer_wall_speed": "60,60"})
          for i, t in enumerate(p.FRONT.disc_steps, 1)),
    ]


def front_checks(front, corner, hole):
    """What every display front has to show. corner: its place on the bed, hole: the planned width of the holes in its posts.
    Returns the places of the four posts, the widths of the button holes, and the results for the window and the posts."""
    D, F, e = p.DISPLAY, p.FRONT, p.PLATE.edge
    half = (F.pocket[0] / 2 + e, F.pocket[1] / 2 + e)
    card = lambda x, y: on_bed(corner, half, x - L.CARD_MIDDLE[0], L.CARD_MIDDLE[1] - y)
    g = D.glass
    glass = card((g[0] + g[1]) / 2, (g[2] + g[3]) / 2)
    window = P.width(front, 2.8, glass, 0), P.width(front, 2.8, glass, 90)
    outside = P.width(front, 0.2, glass, 0), P.width(front, 0.2, glass, 90)
    buttons = [w for x, y in D.buttons for w in P.round_width(front, 2, card(x, y))]
    posts = [card(x, y) for x, y in D.holes]
    holes = [w for post in posts for w in P.round_width(front, 12, post)]
    wide = [w + 2 * F.bevel for w in F.window]
    return posts, buttons, (
        f"window {window[0]:.2f} × {window[1]:.2f}, wider at the visible face: {outside[0]:.1f} × {outside[1]:.1f}",
        off(window, F.window) < 0.05 and off(outside, wide) < 0.45), (
        f"the posts have holes of {min(holes):.2f} to {max(holes):.2f}", off(holes, [hole] * 8) < 0.05)


def checks_3(r, at):
    F, front = p.FRONT, of(r, "Display front")
    _, holes, window, posts = front_checks(front, at["display_front"][0], p.JOINT.insert_hole)
    stems = [w for name, some in r.parts if "pin" in name for w in P.round_width(some, 5, centre(some), hole=False)]
    thick = {name: top_of_disc(some) for name, some in r.parts if "pin" in name}
    plan = {i.name: t for i, t in zip(pieces_3(at)[1:], F.disc_steps)}
    return [
        window,
        (f"push pins {min(stems):.2f} to {max(stems):.2f} in holes of {min(holes):.2f} to {max(holes):.2f}: "
         f"{(min(holes) - max(stems)) / 2:.2f} gap per side", off(stems, [F.pin[0]] * len(stems)) < 0.05 and off(holes, [F.pin[0] + 2 * F.pin_gap] * 8) < 0.05),
        posts,
        ("wide ends of the pins: " + ", ".join(f"{v:.2f} for {plan[n]}" for n, v in sorted(thick.items())),
         all(abs(v - plan[n]) <= 0.081 for n, v in thick.items())),
        (f"layers of 0.16, the plate ends at {step(front)[1]:g}", {step(some)[0] for name, some in r.parts if name[0] == "6"} == {0.16}),
    ]


def centre(moves):
    """Middle of a push pin, from the round lines of its stem."""
    points = [q for m in moves if m.kind == "Outer wall" and m.z > 5 for q in m.points]
    return tuple((min(v) + max(v)) / 2 for v in zip(*points))


def top_of_disc(moves):
    """Height of the last layer that is wider than the stem."""
    x, _ = centre(moves)
    limit = p.FRONT.pin[0] / 2 + 0.5
    return max(m.z for m in moves if any(abs(q[0] - x) > limit for q in m.points))


# ------------------------------------------------------------------ second print: everything for the team's own screws, wider pins, and parts of the real box
def pieces_4(at):
    return [
        item(at, "display_front_2", f"6 Display front 2, holes {p.JOINT.thread_hole} for M3 x 10 screws", {**THIN, **FINE, **EDGES}),
        item(at, "joint_half_a_2", f"1 Joint half A2, holes {p.JOINT.thread_hole} for M3 x 10 screws", BOX),
        *(item(at, name, f"1 Pin {name[4:]} = {p.JOINT.socket[0] - 2 * gap:.1f} wide", SMALL) for name, gap in zip(WIDER, p.TEST.pin_gaps_2)),
        item(at, "usb_plate_2", "4 USB plate 2, for M3 x 10 screws", {**THIN, **FINE}),
        item(at, "usb_wall_2", f"4 USB wall 2, holes {p.JOINT.thread_hole} for M3 x 10 screws", BOX),
        item(at, "joint_half_a_3", "1 Joint half A3, for M3 nuts", BOX),
        item(at, "blank_rear_2", "7 Real box: blank plate for the rear", {**THIN, **FINE}),
        item(at, "beam", "7 Real box: beam under the lid", {**SMALL, **BRIM}),
        *(item(at, name, f"7 Real box: {title}", SMALL) for name, title in zip(CLIPS, ("clip for jumper wires", "clip for the flat cable", "base for a cable tie"))),
    ]


def seats(plate, corner, wall):
    """The four places for the team's screws in a plate that lies on its visible face: the recess, its two bridge layers and the hole."""
    S, (a, b, z0, z1) = p.PLATE, L.wall_openings(p.PLACE)[wall]
    w, h, out = b - a, z1 - z0, S.edge - S.screw_edge
    spots = [on_bed(corner, (w / 2 + S.edge, h / 2 + S.edge), s * (w / 2 + out), t * (h / 2 + out)) for s in (-1, 1) for t in (-1, 1)]
    (wide, deep), t, hole = S.seat, S.layer, p.JOINT.hole
    recess = [v for c in spots for z in (0.52, deep) for v in P.round_width(plate, z, c)]
    slot = [P.width(plate, deep + t, c, angle) for c in spots for angle in (0, 90)]
    square = [P.width(plate, deep + 2 * t, c, angle) for c in spots for angle in (0, 90)]
    through = [v for c in spots for v in P.round_width(plate, 2.6, c)]
    return (f"{wall} plate: recesses for the screw heads {min(recess):.2f} to {max(recess):.2f} wide and {deep} deep, then bridges of {min(slot):.2f} and "
            f"{min(square):.2f}, then holes of {min(through):.2f} to {max(through):.2f}",
            off(recess, [wide] * 16) < 0.05 and off(slot, [wide, hole] * 4) < 0.05 and off(square, [hole] * 8) < 0.05 and off(through, [hole] * 8) < 0.05)


def wall_2(wall, corner):
    """The wall piece. It stands on the bed the way the wall prints, with its outer face to the right."""
    S, J, X = p.PLATE, p.JOINT, L.INSIDE[0]
    (y0, y1, z0, z1), (_, beyond, foot) = L.wall_openings(p.PLACE)["right"], p.TEST.usb_corner
    more, out = S.edge + beyond, S.edge - S.screw_edge
    low = z0 - more
    box = lambda x, y: (corner[0] + x - (X - foot), corner[1] + y - (y0 - more))
    face = X + p.BOX.wall
    places = [(y, z - low) for y in (y0 - out, y1 + out) for z in (z0 - out, z1 + out)]
    holes = [P.width(wall, z, box(face - deep, y), 90) for y, z in places for deep in (1, 3, 5, 8)]
    ends = [P.walls_from(wall, z, box(face - 4, y), box(face - 14, y)) for y, z in places]
    deep = [4 + e[0] - 0.21 if e else 99 for e in ends]
    shut = [e[1] - e[0] + 0.42 if len(e) > 1 else 0 for e in ends]                 # no second line: the hole goes through, or almost
    lines = P.crossings(wall, round(z1 + 6 - low, 2), box(X - 2, (y0 + y1) / 2), box(face + 2, (y0 + y1) / 2))
    return [
        (f"USB wall: holes of {min(holes):.2f} to {max(holes):.2f}, {min(deep):.1f} to {max(deep):.1f} deep, closed inside by {min(shut):.1f} of plastic",
         off(holes, [J.thread_hole] * 16) < 0.05 and off(deep, [S.thread_depth] * 4) < 0.1 and min(shut) > 1.4),
        (f"USB wall: 3 wall lines on each side ({lines} lines across the wall)", lines == 6),
        over_opening(wall, low, box, 2),
    ]


def bottom(moves, spot):
    """Height of the last layer with a line through this spot: the bottom of a hole that is open at the top."""
    def near(a, b):
        (x, y), (ax, ay), (bx, by) = spot, a, b
        long = (bx - ax) ** 2 + (by - ay) ** 2
        t = min(1, max(0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / long)) if long else 0
        return (ax + t * (bx - ax) - x) ** 2 + (ay + t * (by - ay) - y) ** 2 < 0.5 ** 2
    return max(m.z for m in moves if any(near(a, b) for a, b in zip(m.points, m.points[1:])))


def digits(r, at):
    """The last digit of every wider pin, in its top layers: the most plastic in a bar that must be open, the least in a bar that must be closed.
    An 8 has all seven bars, a 9 misses the lower left one and a 0 the middle one."""
    long, top = p.JOINT.pin[1], p.JOINT.pin[0]
    opened, closed = [], []
    for name, gap in zip(WIDER, p.TEST.pin_gaps_2):
        moves = of(r, f"1 Pin {name[4:]}")
        for x, y in at[name]:
            mx, my = x + long / 2 - 3, y + p.JOINT.socket[0] / 2 - gap                        # middle of the lower digit, whose left side points to +Y
            for bar, (u, v) in {"middle": (0, 0), "lower left": (1.26, -1.15)}.items():
                has = {"48": True, "49": bar == "middle", "50": bar != "middle"}[name[4:]]
                (opened if has else closed).append(share(moves, mx + v - 0.45, mx + v + 0.45, my + u - 0.45, my + u + 0.45, top - 0.45, top))
    return max(opened), min(1, *closed)


JOINT_SCREWS = (p.BOX.seam_post[1] / 2, p.TEST.joint_screws[0]), (p.TEST.joint_rib_screw, p.BOX.seam_rib[1] / 2 + 0.5)   # into the box, above the floor


def nut_half(a, corner):
    """Joint half A3. It stands on its floor, and the seam is its right side. The nuts go in from the left, so their pockets lie on their side."""
    J, high = p.JOINT, 0.2
    spot = lambda v, behind: (corner[0] + p.TEST.half[0] - behind, corner[1] + p.BOX.wall + v)
    web = [P.width(a, p.BOX.floor + z, spot(v, x), 90) for v, z in JOINT_SCREWS for x in (0.8, J.nut_web - 0.5)]
    wide, tall = [], []
    for v, z in JOINT_SCREWS:
        near = [m for m in a if abs(m.z - p.BOX.floor - z) < 3.6]
        for x in (J.nut_web + 0.5, 5, 8):
            found = [w for h in sorted({m.z for m in near}) if 3.3 < (w := P.width([m for m in near if m.z == h], h, spot(v, x), 90)) < 7]
            wide.append(max(found, default=0))
            tall.append(len(found) * high)
    corners = J.nut_pocket / cos(radians(30))
    return (f"joint half A3: holes of {min(web):.2f} to {max(web):.2f}, then pockets for the nuts, {min(wide):.2f} to {max(wide):.2f} wide and {min(tall):.1f} to {max(tall):.1f} high",
            off(web, [J.hole] * 4) < 0.05 and off(wide, [corners] * 6) < 0.13 and off(tall, [J.nut_pocket] * 6) < 0.21)


def beam_checks(beam, corner):
    """The beam lies on its top face, on the diagonal from the rear left to the front right corner of the bed."""
    B, s, t, hole = p.BEAM, 0.5 ** 0.5, 0.2, p.JOINT.hole
    (wide, high), half = p.BOX.beam, (B.long + p.BOX.beam[0]) * s / 2
    place = lambda u, v: (corner[0] + half + s * (u + v - B.long / 2), corner[1] + half + s * (u - v + B.long / 2))       # u across the beam, v along it
    AT = {round(h / t): [] for h in np.arange(t, high + t, t)}
    for m in beam:
        AT[round(m.z / t)].append(m)
    layer = lambda h: AT[round(h / t)]                                                                                    # only the lines of one layer, so this stays fast
    size = [P.width(layer(h), h, place(0, v), angle, hole=False, reach=160) for h, v, angle in ((4, B.long / 2, -45), (10, B.long / 2, -45), (10, 80, 45))]
    ends = [place(u, v) for u in (-B.post_screw[1], B.post_screw[1]) for v in (B.post_screw[0], B.long - B.post_screw[0])]
    recess = [w for c in ends for h in (0.6, B.sunk) for w in P.round_width(layer(h), h, c)]
    bridge = [P.width(layer(B.sunk + t), B.sunk + t, c, angle) for c in ends for angle in (45, -45)]
    square = [P.width(layer(B.sunk + 2 * t), B.sunk + 2 * t, c, angle) for c in ends for angle in (45, -45)]
    through = [w for c in ends for w in P.round_width(layer(5), 5, c)]
    lid = [(u, v) for u in (-B.lid_screw, B.lid_screw) for v in B.lid_rows]
    holes = [w for c in lid for h in (1, 2.8) for w in P.round_width(layer(h), h, place(*c))]
    (slot, tall), low = B.slot, B.web
    slots = [P.width(layer(h), h, place(*c), -45) for c in lid for h in (low + t, low + tall)]
    shut = [P.width(layer(h), h, place(*c), -45) for c in lid for h in (low, low + tall + 2 * t)]
    way = [P.walls_from(layer(4.4), 4.4, place(u, v), place(u * 4, v)) for u, v in lid]
    end = [P.walls_from(layer(4.4), 4.4, place(u, v), place(0, v)) for u, v in lid]
    lines = P.crossings(beam, 10, place(-12, 80), place(12, 80))
    return [
        (f"beam: {size[0]:.1f} long, {size[1]:.1f} between the wall posts, {size[2]:.2f} wide, {step(beam)[1]:g} high, {lines // 2} wall lines on each side",
         off(size, (B.long, B.long - 2 * B.tongue[0], wide)) < 0.06 and abs(step(beam)[1] - high) < 0.01 and lines == 12),
        (f"beam ends: recesses {min(recess):.2f} to {max(recess):.2f} wide, bridges of {min(bridge):.2f} and {min(square):.2f}, holes of {min(through):.2f} to {max(through):.2f}",
         off(recess, [p.PLATE.seat[0]] * 16) < 0.05 and off(bridge, [p.PLATE.seat[0], hole] * 4) < 0.05 and off(square, [hole] * 8) < 0.05 and off(through, [hole] * 8) < 0.05),
        (f"beam: {len(lid)} holes for the lid screws of {min(holes):.2f} to {max(holes):.2f}, slots for their nuts of {min(slots):.2f} to {max(slots):.2f}, "
         f"{'open to the side' if not any(way) else 'NOT open to the side'}",
         off(holes, [hole] * 24) < 0.05 and off(slots, [slot] * 12) < 0.05 and max(shut) < hole + 0.05 and not any(way) and all(e for e in end)),
    ]


def checks_4(r, at):
    front, a, J, F = of(r, "Display front"), of(r, "half A2"), p.JOINT, p.FRONT
    posts, buttons, window, holes = front_checks(front, at["display_front_2"][0], J.thread_hole)
    deep = [step(front)[1] - bottom(front, post) for post in posts]
    # the half stands on its floor, and the seam is its right side. Both holes lie on their side and go through: 2 and 8 behind the seam
    hx, hy = at["joint_half_a_2"][0]
    side = [P.width(a, p.BOX.floor + z, (hx + p.TEST.half[0] - x, hy + p.BOX.wall + v), 90) for v, z in JOINT_SCREWS for x in (2, 8)]
    a3, rear, beam = of(r, "half A3"), of(r, "plate for the rear"), of(r, "beam")
    nx, ny = at["joint_half_a_3"][0]
    wall = [P.crossings(half, 33, (x + 10, y - 2), (x + 10, y + 6)) for half, x, y in ((a, hx, hy), (a3, nx, ny))]
    worst, two = pin_widths(r, p.TEST.pin_gaps_2)
    open_, closed = digits(r, at)
    plate, piece = of(r, "USB plate 2"), of(r, "USB wall 2")
    usb = usb_hole(plate, at["usb_plate_2"][0])[1]
    return [
        window,
        (f"holes for the push pins {min(buttons):.2f} to {max(buttons):.2f}", off(buttons, [F.pin[0] + 2 * F.pin_gap] * 8) < 0.05),
        holes,
        (f"they are {min(deep):.1f} to {max(deep):.1f} deep, and the screw is {F.screw} long", min(deep) > F.screw + 0.5 and max(deep) < J.thread_depth + 0.2),
        (f"joint half A2: holes of {min(side):.2f} to {max(side):.2f} that go right through", off(side, [J.thread_hole] * 4) < 0.05),
        nut_half(a3, (nx, ny)),
        (f"joint halves A2 and A3: 3 wall lines on each side ({wall[0]} and {wall[1]} lines across the wall)", wall == [6, 6]),
        seats(front, at["display_front_2"][0], "front"),
        seats(plate, at["usb_plate_2"][0], "right"),
        seats(rear, at["blank_rear_2"][0], "rear"),
        *beam_checks(beam, at["beam"][0]),
        (f"USB opening {usb[0]:.2f} × {usb[1]:.2f}", off(usb, p.USB.opening) < 0.05),
        *wall_2(piece, at["usb_wall_2"][0]),
        (f"layers: {step(front)[0]:g}, {step(plate)[0]:g} and {step(rear)[0]:g} for the three plates, 0.2 for all other pieces",
         step(front)[0] == 0.16 and step(plate) == step(rear) == (0.16, p.PLATE.out)
         and {step(some)[0] for name, some in r.parts if "late" not in name and "front" not in name} == {0.2}),
        (f"wider pins: printed width within {worst:.3f} of 4.8, 4.9 and 5.0, two of each", worst < 0.02 and two),
        (f"the last digit on each pin can be read: at most {open_:.0%} plastic in its bars, at least {closed:.0%} where a bar is missing", open_ < 0.35 and closed > 0.6),
    ]


# ------------------------------------------------------------------ the files
def file(title, at, *groups, process=None):
    """One print file. A group is (its pieces, the function that checks them)."""
    return SimpleNamespace(title=title, at=at, items=[i for items, _ in groups for i in items], checks=[c for _, c in groups], process=process)


ONE, ALL = p.TEST, p.TEST.plate_all
PLATES = {
    "all_tests": file("All test prints", ALL, (pieces_1(ALL), checks_1), (pieces_2(ALL), checks_2), (pieces_3(ALL, {**THIN, **FINE, **EDGES}), checks_3)),
    "plate_1": file("Test prints 1", ONE.plate_1, (pieces_1(ONE.plate_1), checks_1)),
    "plate_2": file("Test prints 2", ONE.plate_2, (pieces_2(ONE.plate_2), checks_2)),
    "plate_3": file("Test prints 3, display", ONE.plate_3, (pieces_3(ONE.plate_3), checks_3), process=OPTIMAL),
    "second_print": file(f"Second print, holes {p.JOINT.thread_hole} for M3 x 10 screws", ONE.plate_second, (pieces_4(ONE.plate_second), checks_4)),
}


def report(name, project):
    """Slice a finished file again and check it. Returns (text, passed)."""
    q, r = PLATES[name], P.check(project)
    x0, x1, y0, y1 = r.area
    results = common(r, q.items) + [line for checks in q.checks for line in checks(r, q.at)]
    lines = [f"{project.name}: {r.grams:.0f} g, {r.hours:.1f} h, Bambu Studio {r.version}, printed area X {x0:.0f} to {x1:.0f}, Y {y0:.0f} to {y1:.0f}"]
    return "\n".join(lines + [f"  {'ok  ' if good else 'FAIL'} {text}" for text, good in results]), all(good for _, good in results)


def run(name, parts):
    """Write one file, then check it."""
    q = PLATES[name]
    return report(name, P.make(q.items, parts, OUT / f"{name}.3mf", q.title, q.process))


if __name__ == "__main__":
    names = sys.argv[2:]
    if not names or not set(names) <= set(PLATES):
        sys.exit(__doc__)
    with ThreadPoolExecutor(3) as pool:
        done = list(pool.map(lambda n: run(n, sys.argv[1]), names))
    print("\n".join(text for text, _ in done))
    sys.exit(not all(good for _, good in done))
