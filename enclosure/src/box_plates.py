"""The prints of the real box as Bambu Studio projects, one plate each, and a zip of each one for the lab.

cad run enclosure/src/box_files.py                 first: every part as an STL file
python enclosure/src/box_plates.py [NUMBER ...]    writes the projects, slices each one again, checks its printer code and packs the zip
                                                   NUMBER is 3 to 10, 11a or 11b; without a number: all, two at a time
python enclosure/src/box_plates.py lab 7 8         puts finished prints into one zip in out/for_lab, the only file to send

The settings sit on the parts, so nobody has to set anything by hand. Only the material changes from print to print.
"""
import json
import sys
import zipfile
from math import dist, pi
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import layout as L
import plate as P
import test_plate as T

p = P.p
OUT = Path(__file__).resolve().parents[1] / "out"
EMPTY, FITTED, NUMBERS = OUT / "01_version1_empty", OUT / "02_version2_fitted", OUT / "05_guide/print_numbers.json"
(X, Y, Z), (SX, SY), WALL, FLOOR, M, S, C = L.INSIDE, L.SEAM, p.BOX.wall, p.BOX.floor, p.MOUNTS, p.SECTION, p.COVER
TOP, UNDER, BOARD = L.heights(p.PLACE)
LOW, HIGH = p.PLACE.tray_gap, L.heights(p.PLACE)[2] + p.AURELIA.blocks.transformer[4] + p.MOUNT.cover_air + C.wall

BIG = T.TRAY                                                                       # sections and lids: 4 wall lines, 20 % gyroid, brim 3
SMALL, BLANK = T.SMALL, {**T.THIN, **T.FINE}
PLATE = {**BLANK, "brim_type": "outer_only", "brim_width": C.brim}
COVER = {**T.TRAY, "brim_width": C.brim}
PINS = {f"pin_{n}": f"Pin {n}" for n in (48, 49, 50)}


# ------------------------------------------------------------------ places: from the box to the bed
def corner_of(name):
    """How a part is turned on the bed, and its front-left corner after that, in millimetres of the box."""
    left, front = "left" in name, "front" in name
    if name.startswith("box"):
        return (lambda x, y: (x, y)), (-WALL if left else SX, -WALL if front else SY)
    if name.startswith("lid"):
        return (lambda x, y: (x, -y)), (-WALL if left else SX, -SY if front else -Y - WALL)
    if name.startswith("tray"):
        area = M.left if left else M.right
        return (lambda x, y: (-y, x)), (-area[3], area[0])
    return (lambda x, y: (x, -y)), (C.areas[0][0], -C.areas[0][3])                   # the cover


def bed(name, at):
    """Turns a point of the box into a place on the bed."""
    turn, (cx, cy) = corner_of(name)
    ax, ay = at[name][0]
    return lambda x, y: (turn(x, y)[0] - cx + ax, turn(x, y)[1] - cy + ay)


def area(place, a, b, c, d):
    (x0, y0), (x1, y1) = place(a, c), place(b, d)
    return min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)


def full(moves, place, a, b, c, d, z0, z1):
    """How much of a block in the box is plastic. Heights are on the bed."""
    return T.share(moves, *area(place, a, b, c, d), z0, z1)


def holes(moves, place, spots, z, wanted, what):
    """Printed widths of upright round holes at the height z on the bed."""
    found = [w for c in spots for w in P.round_width(moves, z, place(*c))]
    return f"{what}: {len(spots)} holes, {min(found):.2f} to {max(found):.2f} wide", T.off(found, [wanted] * len(found)) < 0.06


def engraved(moves, place, left, fine=15):
    """Logo or names: the printed lines of the lowest layers against the planned outlines, `fine` points for each mm. What lies closer than 0.3
    to an outline doesn't count. The lid lies on its visible face, so people see the first layer, and in the letters the layer that closes them."""
    middle = ((SX - WALL) / 2 if left else (SX + X + WALL) / 2, (SY + Y + WALL) / 2)
    outlines = json.loads((Path(__file__).with_name("lid_art.json")).read_text(encoding="utf-8"))["names" if left else "logo"]
    spots = [[[place(middle[0] + x, middle[1] + y) for x, y in ring] for ring in rings] for rings in outlines]
    every = np.array([q for rings in spots for ring in rings for q in ring])
    (x0, y0), (x1, y1) = every.min(0) - 2, every.max(0) + 2
    size, pixel = (int((x1 - x0) * fine), int((y1 - y0) * fine)), lambda ring: [((x - x0) * fine, (y - y0) * fine) for x, y in ring]
    plan = Image.new("I", size)                                                      # 0: stays standing, n: piece n of the engraving
    draw = ImageDraw.Draw(plan)
    for n, (outer, *inner) in enumerate(spots, 1):
        draw.polygon(pixel(outer), fill=n)
        for ring in inner:
            draw.polygon(pixel(ring), fill=0)
    plan = np.array(plan)
    inside, away = (ndimage.distance_transform_edt(q) / fine for q in (plan > 0, plan == 0))
    hollow, beside = inside > 0.3, (away > 0.3) & (away < 1.5)                       # beside: what stands between and around the letters

    def layer(z, more=0):
        picture = Image.new("1", size)
        pen = ImageDraw.Draw(picture)
        for m in moves:
            if abs(m.z - z) < 0.01 and (long := sum(map(dist, m.points, m.points[1:]))):
                wide = m.volume / long / 0.2 + 0.2 * (1 - pi / 4) + more             # a line with round sides, 0.2 high
                pen.line(pixel(m.points), fill=1, width=round(wide * fine), joint="curve")
        return np.array(picture)

    def free(a, b):
        """The longest way of a line over the engraving, where nothing is below it."""
        at = ((np.linspace(a, b, int(dist(a, b) * fine) + 2) - (x0, y0)) * fine).astype(int).clip(0, np.array(size) - 1)
        edges = np.flatnonzero(np.diff(np.r_[0, plan[at[:, 1], at[:, 0]] > 0, 0]))
        return max(edges[1::2] - edges[::2], default=0) / fine
    deep, title = p.LID.art_depth, "names" if left else "logo"
    first, last, ground = layer(0.2), layer(deep), layer(round(deep + 0.2, 2), 0.1)  # in the ground, gaps up to 0.1 don't count
    shut = [n for n in range(1, len(spots) + 1) if (first | last)[hollow & (plan == n)].mean() > 0.1]
    parts, many = ndimage.label(plan == 0)
    size_of = np.bincount(parts.ravel())
    islands = ndimage.mean(first, np.where(away > 0.3, parts, 0), [n for n in range(1, many + 1) if n != parts[0, 0] and size_of[n] > fine ** 2])    # smaller: bits of thin webs
    brim = sum(m.kind == "Brim" and any(x0 < x < x1 and y0 < y < y1 for x, y in m.points) for m in moves)
    bridge = max((free(a, b) for m in moves if m.kind == "Bridge" and abs(m.z - deep - 0.2) < 0.01 for a, b in zip(m.points, m.points[1:])), default=0)
    return [(f"{title}: {len(spots) - len(shut)} of {len(spots)} pieces are open and at the right place ({first[hollow].mean():.1%} plastic in the first layer, "
             f"{last[hollow].mean():.1%} at {deep:g} mm, {brim or 'no'} brim lines in between)", not shut and not brim and max(first[hollow].mean(), last[hollow].mean()) < 0.02),
            (f"{title}: what stands around them is printed ({first[beside].mean():.1%}), also the {len(islands)} islands (at least {islands.min():.0%})", first[beside].mean() > 0.95 and islands.min() > 0.6),
            (f"{title}: closed at the back ({ground[hollow].mean():.1%}), no line runs freely for more than {bridge:.1f}", ground[hollow].mean() > 0.98 and 0 < bridge < p.PLATE.span_2)]


def tall(moves, high):
    top = max(m.z for m in moves)
    return f"height {top:g}", abs(top - high) < 0.11


# ------------------------------------------------------------------ the checks of one part
def check_section(r, at, name):
    left, front = "left" in name, "front" in name
    moves, s = T.of(r, TITLES[name]), bed(name, at)
    mine = lambda c: (c[0] < SX) == left and (c[1] < SY) == front
    a, b = S.strap_hole, S.cross_hole
    floor = [(x + t * a * (w == "x"), y + t * a * (w == "y")) for x, y, w in S.straps for t in (-1, 1)]
    floor += [(SX + t * b, SY + q * b) for t in (-1, 1) for q in (-1, 1)] + list(S.middle_feet)
    post = (S.corner if left else X - S.corner, S.corner if front else Y - S.corner)
    x = 30 if left and front else 150 if left else 300
    y = (-WALL, 0) if front else (Y, Y + WALL)
    lines = P.crossings(moves, 53, s(x, y[0] - 2), s(x, y[1] + 2))
    out = [(f"4 wall lines on each side ({lines} lines across the wall)", lines == 8),
           holes(moves, s, [c for c in floor if mine(c)], 1.4, p.JOINT.hole, "floor screws"),
           holes(moves, s, [c for c in S.blocks["left" if left else "right"] if mine(c)], 11, p.JOINT.thread_hole, "tray screws") if any(map(mine, S.blocks["left" if left else "right"])) else None,
           holes(moves, s, [post], 3, p.FOOT.peg[0], "corner foot")]
    slot = P.width(moves, 92.6, s(*post), 90)
    out.append((f"slot for the lid nut {slot:.2f} wide", abs(slot - p.BEAM.slot[0]) < 0.06))
    # pockets for the nuts, or recesses for the screw heads, in the two wall posts
    sx, sy, v = (-1 if left else 1), (-1 if front else 1), p.JOINT.cross_head[0] / 2 + 2
    empty, k = [], p.CONCEPT.post_screws
    for z in k:
        u0, u1 = (4, 7) if left else (6, 8)
        empty.append(full(moves, s, *sorted((SX + sx * u0, SX + sx * u1)), *((3.6, 6.4) if front else (Y - 6.4, Y - 3.6)), z + FLOOR - 1.4, z + FLOOR + 1.4))
        u0, u1 = (4, 7) if front else (6, 8)
        empty.append(full(moves, s, *((3.6, 6.4) if left else (X - 6.4, X - 3.6)), *sorted((SY + sy * u0, SY + sy * u1)), z + FLOOR - 1.4, z + FLOOR + 1.4))
    out.append((f"{len(empty)} pockets for {'nuts' if left and front else 'screw heads' if not left and not front else 'nuts and screw heads'} are open ({max(empty):.0%} plastic)", max(empty) < 0.02))
    wall = {(True, True): "front", (True, False): "rear", (False, False): "right"}.get((left, front))
    if wall:
        c0, c1, z0, z1 = L.wall_openings(p.PLACE)[wall]
        at_wall = {"front": lambda c: s(c, -WALL / 2), "rear": lambda c: s(c, Y + WALL / 2), "right": lambda c: s(X + WALL / 2, c)}[wall]
        thin = P.walls_from(moves, (z0 + z1) / 2 + FLOOR, at_wall(c0 + 1), at_wall(c1 - 1))
        n = {"front": 4, "rear": 2, "right": 2}[wall]
        out.append((f"opening for the {wall} plate with {n} thin posts ({len(thin)} lines)", len(thin) == 2 * n))
    if not left:
        v, y = p.VENT, (-3, -1) if front else (Y + 1, Y + 3)
        edge = [m for m in moves if any(s(0, y[0] - 3)[1] < q < s(0, y[1] + 3)[1] for _, q in m.points)]                     # only this wall, to be quick
        xs = [v.long[0] + (v.long[1] - v.long[0]) * i / 26 for i in range(27)]
        for what, (z0, z1) in (("air slots", v.low),) if front else (("upper air slots", v.high), ("lower air slots", v.rear)):
            slot, beside = ([full(edge, s, x + d - 0.6, x + d + 0.6, *y, z0 + FLOOR + 1, z1 + FLOOR - 1) for x in some] for some, d in ((xs, 0), (xs[:-1], v.step / 2)))
            out.append((f"{len(xs)} {what} are open ({max(slot):.0%} plastic, {min(beside):.0%} between them)", max(slot) < 0.02 and min(beside) > 0.7))
        if not front:
            strip = full(edge, s, *v.long, *y, v.rear[1] + FLOOR + 1, v.high[0] + FLOOR - 1)
            out.append((f"solid strip between the two rows ({strip:.0%} plastic)", strip > 0.9))
    return [*filter(None, out), tall(moves, Z + FLOOR)]


def check_lid(r, at, name):
    left, front = "left" in name, "front" in name
    moves, s = T.of(r, TITLES[name]), bed(name, at)
    flip = lambda x: x if left else 2 * SX - x
    ends = [(Y - p.BEAM.long) / 2 + v for v in p.BEAM.lid_rows]
    spots = [(flip(S.corner), S.corner if front else Y - S.corner), (flip(SX - p.BEAM.lid_screw), ends[0] if front else ends[-1])]
    flat = full(moves, s, *sorted((flip(190), flip(230))), *((60, 70) if front else (82, 96)), 0, 0.2)
    ribs = full(moves, s, *sorted((flip(20), flip(40))), *((0.9, 3.1) if front else (Y - 3.1, Y - 0.9)), 3.4, 7.6)
    out = [holes(moves, s, spots, 2.4, p.JOINT.hole, "lid screws"), holes(moves, s, spots, 0.6, p.PLATE.seat[0], "recess for their heads"),
           (f"outside face closed ({flat:.0%} in the first layer), ribs printed ({ribs:.0%})", flat > 0.9 and ribs > 0.9)]
    y = (SY - 4.2, SY - 3) if front else (SY + 1, SY + 4)
    nuts = [full(moves, s, *sorted((flip(x - 1.2), flip(x + 1.2))), *y, 3 + p.LID.joint_low - 1, 3 + p.LID.joint_low + 1) for x in p.LID.joint_screws]
    out.append((f"holes of the joining screws are open ({max(nuts):.0%} plastic)", max(nuts) < 0.03))
    if front:
        text = [full(moves, s, *sorted((flip(121 - 30), flip(121 + 30))), 37 + d - 4, 37 + d + 4, 0, 0.2) for d in (-7.75, 7.75)]
        out.append((f"warning is {'engraved' if left else 'only on the left part'} ({text[0]:.0%} and {text[1]:.0%} in the first layer)", max(text) < 0.85 if left else min(text) > 0.9))
    else:
        out += engraved(moves, s, left)
    return [*out, tall(moves, p.BOX.lid + p.LID.joint_rib[1])]


def check_tray(r, at, name):
    left = "left" in name
    moves, s = T.of(r, TITLES[name]), bed(name, at)
    on = lambda board, a: (getattr(p.PLACE, board)[0] + a[0], getattr(p.PLACE, board)[0] + a[1], getattr(p.PLACE, board)[1] + a[2], getattr(p.PLACE, board)[1] + a[3])
    rails = [on("aurelia", q) for q in p.AURELIA.rails] + [on("detector", q) for q in M.detector_rails] if left else \
        [on("relay", q) for q in M.relay_rails] + [on("arduino", q) for q in M.arduino_rails]
    pads = [on("aurelia", q) for q in M.aurelia] + [on("detector", q) for q in M.detector] if left else [on("relay", q) for q in M.relay] + [on("arduino", q) for q in M.arduino]
    inner = lambda q, e: (q[0] + e, q[1] - e, q[2] + e, q[3] - e)
    holes_near = [(*c, 5) for c in (M.legs_left if left else M.legs_right)] + [(*c, 6) for c in S.blocks["left" if left else "right"]]
    clear = lambda q: not any(q[0] - e < x < q[1] + e and q[2] - e < y < q[3] + e for x, y, e in holes_near)
    solid = [full(moves, s, *inner(q, 1.5), 0.4, TOP - LOW + p.MOUNT.rail_height - 0.6) for q in rails if clear(q)]
    pad = [full(moves, s, *inner(q, 0.9), TOP - LOW + p.MOUNT.rail_height + 0.4, UNDER - LOW - 0.4) for q in pads]
    beside = full(moves, s, *((150, 165, 150, 200) if left else (300, 360, 205, 235)), 0.2, 4)
    blocks, legs, clips = S.blocks["left" if left else "right"], M.legs_left if left else M.legs_right, M.clips_left if left else M.clips_right
    flow = float(r.settings["filament_flow_ratio"].split(",")[0])                    # the preset lays a little less: PLA 0.98, PETG 0.95
    out = [(f"{len(solid)} rails are solid ({min(solid):.0%} to {max(solid):.0%} plastic at a flow of {flow:g}, the tray beside them {beside:.0%})", min(solid) / flow > 0.94 and beside < 0.85),
           (f"{len(pad)} pads are solid ({min(pad):.0%} to {max(pad):.0%})", min(pad) > 0.9),
           holes(moves, s, blocks, 1.4, M.hole[0], "tray screws"), holes(moves, s, blocks, 3.6, M.hole[1], "recess for their heads"),
           holes(moves, s, legs, 2, M.leg_peg[0], "legs"), holes(moves, s, clips, 6, p.JOINT.thread_hole, "cable clips")]
    if left:
        out.append(holes(moves, s, C.towers, 8, p.JOINT.thread_hole, "mains cover"))
    else:
        ax, ay = p.PLACE.arduino
        front = -p.MOUNT.stop_gap - M.clamp[1] / 2
        out.append(holes(moves, s, [(ax + (q[0] + q[1]) / 2, ay + front) for q in M.clamps], 16, p.JOINT.thread_hole, "clamps of the Arduino"))
        y = p.ARDUINO.sheet_width + M.arduino_edge - M.hook[0]
        lips = [full(moves, s, *on("relay", (-1.4, 0.2, 36, 44)), BOARD - LOW + 2.4, BOARD - LOW + 3)] + \
               [full(moves, s, *on("arduino", (a + 1, b - 1, y - 0.2, y + 1.4)), BOARD - LOW + 2.4, BOARD - LOW + 3) for a, b in M.arduino_hooks]
        out.append((f"three hooks with their lips ({min(lips):.0%} plastic)", min(lips) > 0.85))
    high = {True: BOARD + p.MOUNT.stop_above, False: BOARD + p.MOUNT.stop_above + 1.2}[left] - LOW
    return [*out, tall(moves, high)]


def check_cover(r, at, name):
    moves, s = T.of(r, TITLES[name]), bed(name, at)
    up = lambda z: HIGH - z                                                          # it lies on its top
    roof = full(moves, s, 20, 80, 240, 270, 0, 0.6)
    wall = P.crossings(moves, 30, s(0, 200), s(8, 200))
    low = TOP + C.block + 0.2
    half, step = p.VENT.slot / 2, p.VENT.step
    lo, hi = C.slots[1][1:]
    n = int((hi - lo) / step)
    x = (lo + hi) / 2 + (n // 2 - n / 2) * step
    slot, beside = (full(moves, s, c - 0.6, c + 0.6, 146.6, 147.9, up(65), up(52)) for c in (x, x + step / 2))
    text = full(moves, s, 82, 142, 188, 196, 0, 0.2)
    return [(f"closed top ({roof:.0%} plastic in its first three layers)", roof > 0.93), (f"walls of {wall} lines", wall >= 5),
            holes(moves, s, C.towers, 30, C.tower[1], "tubes for the screws"), holes(moves, s, C.towers, round(round((up(low) - 1) / 0.2) * 0.2, 2), C.tower_hole, "holes at their ends"),
            (f"air slots are open ({slot:.0%} plastic, {beside:.0%} between them)", slot < 0.02 and beside > 0.7),
            (f"the warning is engraved ({text:.0%} in the first layer)", text < 0.85), tall(moves, up(TOP + C.above_tray))]


def check_blank(r, at, name):
    """The blank plate for the right wall lies on its visible face."""
    moves, (x, y), (u0, u1, z0, z1) = T.of(r, TITLES[name]), at[name][0], p.PLATE.right
    w, h, e, low = u1 - u0, z1 - z0, p.PLATE.edge, p.PLATE.screw_edge
    spots = [(x + w / 2 + e + i * (w / 2 + e - low), y + h / 2 + e + j * (h / 2 + e - low)) for i in (-1, 1) for j in (-1, 1)]
    same = lambda a, b: (a, b)
    solid = T.share(moves, x + 20, x + 60, y + 15, y + 40, 0, p.PLATE.out - 0.1)
    return [holes(moves, same, spots, 2.6, p.JOINT.hole, "screws"), holes(moves, same, spots, 0.64, p.PLATE.seat[0], "recess for their heads"),
            (f"closed and solid ({solid:.0%} plastic)", solid > 0.94), (f"layers of {T.step(moves)[0]:g}", T.step(moves)[0] == 0.16), tall(moves, p.PLATE.out)]


def check_gland(r, at, name):
    moves, (x, y) = T.of(r, TITLES[name]), at[name][0]
    w, e, more = p.PLATE.rear[0], p.PLATE.edge, 0.4
    half, out = w / 2 + e, w / 2 + e - p.PLATE.screw_edge
    spots = [(x + half + i * out, y + half + j * out) for i in (-1, 1) for j in (-1, 1)]
    same = lambda a, b: (a, b)
    return [holes(moves, same, [(x + half, y + half)], 1.8, p.PLATE.gland_hole, "cable gland"), holes(moves, same, spots, 2.6, p.JOINT.hole + more, "screws"),
            holes(moves, same, spots, 0.64, p.PLATE.seat[0] + more, "recess for their heads"), (f"layers of {T.step(moves)[0]:g}", T.step(moves)[0] == 0.16), tall(moves, p.PLATE.out)]


def check_small(r, at):
    """Straps, feet, pins, legs and clamps: only their holes and heights."""
    out = []
    for name, copies in at.items():
        moves = T.of(r, TITLES[name])
        if name.startswith("strap"):
            a = S.strap_hole if name == "strap" else S.cross_hole
            w, d = p.FOOT.strap if name == "strap" else (p.FOOT.cross,) * 2
            spots = [(x + w / 2 + i * a, y + d / 2 + j * a) for x, y in copies for i in (-1, 1) for j in ((0,) if name == "strap" else (-1, 1))]
            out.append(holes(moves, lambda u, v: (u, v), spots, 4, p.JOINT.thread_hole, TITLES[name].lower()))
        elif name == "foot_middle":
            out.append(holes(moves, lambda u, v: (u, v), [(x + 10, y + 10) for x, y in copies], 4, p.JOINT.thread_hole, "middle feet"))
        elif name.startswith("pin"):
            wide = [max(q) - min(q) + 0.42 for n, some in r.parts if n == TITLES[name] for q in [[y for m in some if m.kind == "Outer wall" and abs(m.z - 2) < 0.01 for _, y in m.points]]]
            out.append((f"{len(wide)} pins {name[4:]}: {min(wide):.2f} to {max(wide):.2f} wide", len(wide) == len(copies) and T.off(wide, [int(name[4:]) / 10] * len(wide)) < 0.03))
    return out


TITLES = {"box_front_left": "Box front left", "box_front_right": "Box front right", "box_rear_left": "Box rear left", "box_rear_right": "Box rear right",
          "strap": "Strap", "strap_square": "Square strap", "foot_corner": "Corner foot", "foot_middle": "Middle foot", **PINS,
          "lid_front_left": "Lid front left", "lid_front_right": "Lid front right", "lid_rear_left": "Lid rear left", "lid_rear_right": "Lid rear right", "blank_right": "Blank plate",
          "tray_leg": "Tray leg", "clamp_left": "Clamp left", "clamp_right": "Clamp right", "tray_right": "Right tray", "tray_left": "Left tray",
          "mains_cover": "Mains cover", "gland_plate": "Gland plate"}
# number: (file name, folder, material)
PRINTS = {"3": ("print_03_front_sections_PLA", EMPTY, "PLA"), "4": ("print_04_rear_left_PLA", EMPTY, "PLA"), "5": ("print_05_rear_right_PLA", EMPTY, "PLA"),
          "6": ("print_06_lid_fronts_PLA", EMPTY, "PLA"), "7": ("print_07_lid_rear_left_PLA", EMPTY, "PLA"), "8": ("print_08_lid_rear_right_PLA", EMPTY, "PLA"),
          "9": ("print_09_right_tray_PLA", FITTED, "PLA"), "10": ("print_10_left_tray_PETG", FITTED, "PETG"),
          "11a": ("print_11a_mains_cover_ABS", FITTED, "ABS"), "11b": ("print_11b_gland_plate_ABS", FITTED, "ABS")}


def items_of(at):
    out = []
    for name in at:
        settings, zone = SMALL, ()
        if name.startswith("lid_rear"):
            settings, zone = BIG, (f"lines_{name[4:]}.stl", "Direction of the lines behind the engraving", {"bridge_angle": str(p.LID.art_lines)})
        elif name.startswith(("box", "lid")):
            settings = BIG
        elif name.startswith("tray_") and name != "tray_leg":
            settings, zone = T.TRAY, (f"solid_{name[5:]}.stl", T.ZONE, T.SOLID)
        elif name == "mains_cover":
            settings = COVER
        elif name in ("gland_plate", "blank_right"):
            settings = PLATE if name == "gland_plate" else BLANK
        out.append(T.item(at, name, TITLES[name], settings, *zone))
    return out


def results(number, r):
    """Every check of one print: (text, passed)."""
    at, (_, _, material) = getattr(p.PRINTS, f"print_{number}"), PRINTS[number]
    items = items_of(at)
    out = T.common(r, items)
    out = [(f"brim only on {', '.join(i.name for i in items if i.settings['brim_type'] == 'outer_only')}", ok) if text.startswith("brim only") else (text, ok) for text, ok in out]
    out = [(text, ok) if len(r.parts) > 1 or not text.startswith("at least") else ("one piece", True) for text, ok in out]
    out.append((f"material {r.settings['filament_type']}, {r.settings['filament_settings_id'].strip(chr(34))}", r.settings["filament_type"] == material))
    for name in at:
        if name.startswith("box"):
            out += [(f"{TITLES[name]}: {t}", ok) for t, ok in check_section(r, at, name)]
        elif name.startswith("lid"):
            out += [(f"{TITLES[name]}: {t}", ok) for t, ok in check_lid(r, at, name)]
        elif name in ("tray_left", "tray_right"):
            out += check_tray(r, at, name)
        elif name == "mains_cover":
            out += check_cover(r, at, name)
        elif name == "gland_plate":
            out += check_gland(r, at, name)
        elif name == "blank_right":
            out += [(f"{TITLES[name]}: {t}", ok) for t, ok in check_blank(r, at, name)]
    return out + check_small(r, at)


def pack(out, *projects):
    """A zip for the lab: a real zip with the projects in it, because WhatsApp puts '.zip' behind the name of a 3mf file."""
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for q in projects:
            z.write(q, q.name)
    with zipfile.ZipFile(out) as z:
        return z.testzip() is None and z.namelist() == [q.name for q in projects] and all(z.read(q.name) == q.read_bytes() for q in projects)


def for_lab(numbers):
    """One zip with several finished prints, for one message to the lab. It lies alone in its folder: twice, the 3mf beside a zip was sent by mistake."""
    done = json.loads(NUMBERS.read_text(encoding="utf-8"))
    if open_ones := [n for n in numbers if not done.get(n, {}).get("passed")]:
        sys.exit(f"not finished: print {', '.join(open_ones)}")
    out = OUT / "for_lab" / f"prints_{'_'.join(n.zfill(2) for n in numbers)}_for_lab.zip"
    good = pack(out, *(PRINTS[n][1] / f"{PRINTS[n][0]}.3mf" for n in numbers))
    print(f"{'ok  ' if good else 'FAIL'} {out.name}, {out.stat().st_size / 1024:.0f} kB, holds {len(numbers)} prints")
    sys.exit(0 if good else 1)


def run(number, folder=None):
    """Write one print, check it and pack it. Returns (lines to print, passed, numbers)."""
    name, home, material = PRINTS[number]
    at = getattr(p.PRINTS, f"print_{number}")
    parts = {i.file for i in items_of(at)} | {i.zone[0] for i in items_of(at) if i.zone}
    both = Path(folder or home) / "_stl"
    both.mkdir(parents=True, exist_ok=True)
    try:
        for f in parts:                                                              # print 6 holds parts of both versions
            source = next(q for q in (EMPTY / "parts" / f, FITTED / "parts" / f) if q.is_file())
            (both / f"{number}_{f}").write_bytes(source.read_bytes())
        items = [P.Item(f"{number}_{i.file}", i.name, i.at, i.settings, (f"{number}_{i.zone[0]}", *i.zone[1:]) if i.zone else ()) for i in items_of(at)]
        out = Path(folder or home) / f"{name}.3mf"
        P.make(items, both, out, name, material=material)
    finally:
        for f in parts:
            (both / f"{number}_{f}").unlink(missing_ok=True)
        if not any(both.iterdir()):
            both.rmdir()
    r = P.check(out)
    found = results(number, r)
    passed = all(ok for _, ok in found)
    lines = [f"{out.name}: {len(r.parts)} pieces, {r.grams:.0f} g of {material}, {r.hours:.1f} h, Bambu Studio {r.version}, X {r.area[0]:.1f} to {r.area[1]:.1f}, Y {r.area[2]:.1f} to {r.area[3]:.1f}"]
    lines += [f"  {'ok  ' if ok else 'FAIL'} {text}" for text, ok in found]
    if passed and not folder:
        packed = out.with_suffix(".zip")
        good = pack(packed, out)
        lines.append(f"  {'ok  ' if good else 'FAIL'} {packed.name}, {packed.stat().st_size / 1024:.0f} kB, unpacks to the same file")
        passed = passed and good
    return lines, passed, {"file": out.name, "pieces": len(r.parts), "grams": round(r.grams, 1), "hours": round(r.hours, 2), "material": material, "checks": len(found)}


def job(number):
    try:
        return (number, *run(number))
    except (P.SP.SliceError, FileNotFoundError, StopIteration, ValueError) as problem:
        return number, [f"print {number}: not made. {type(problem).__name__} {problem}"], False, None


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    if sys.argv[1:2] == ["lab"]:
        for_lab(sys.argv[2:])
    wanted, good = sys.argv[1:] or list(PRINTS), True
    with ProcessPoolExecutor(2) as pool:
        for number, lines, passed, numbers in pool.map(job, wanted):
            print("\n".join(lines), flush=True)
            good = good and passed
            if numbers:
                known = json.loads(NUMBERS.read_text(encoding="utf-8")) if NUMBERS.is_file() else {}
                known[number] = {**numbers, "passed": passed}
                NUMBERS.write_text(json.dumps({k: known[k] for k in PRINTS if k in known}, indent=1) + "\n", encoding="utf-8")
    raise SystemExit(not good)
