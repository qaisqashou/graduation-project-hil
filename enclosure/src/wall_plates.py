"""The three small wall plates, the wall behind them, and the push pins for the display buttons.

The test prints use these shapes now. The real box will use the same ones, so a test proves the real part.
A plate is drawn the way you see it from outside: u to the right, v up, w away from the box. Zero is the middle of its
wall opening, on the outer face of the wall. plane() puts it into the box and lying() turns it the way it prints.
"""
import sys
from math import ceil, cos, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd

import joints as K
import layout as L

p = L.p
P, D, F, J, WALL, PLACE = p.PLATE, p.DISPLAY, p.FRONT, p.JOINT, p.BOX.wall, p.PLACE
MARK = (0.75, 0.8)                                       # drill mark: radius, depth


# ------------------------------------------------------------------ places
def opening(wall):
    """Width and height of the wall opening."""
    a, b, z0, z1 = L.wall_openings(PLACE)[wall]
    return b - a, z1 - z0


def middle(wall):
    a, b, z0, z1 = L.wall_openings(PLACE)[wall]
    return (a + b) / 2, (z0 + z1) / 2


def plane(wall):
    """The outer face of a wall, looking at it from outside."""
    X, Y, _ = L.INSIDE
    c, z = middle(wall)
    return {"front": bd.Plane((c, -WALL, z), x_dir=(1, 0, 0), z_dir=(0, -1, 0)),
            "right": bd.Plane((X + WALL, c, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)),
            "rear": bd.Plane((c, Y + WALL, z), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))}[wall]


def on_plate(wall, along, z):
    """A point of the box, given along the wall and in height, as (u, v) on the plate."""
    c, middle_z = middle(wall)
    return (c - along if wall == "rear" else along - c), z - middle_z


def on_card(x, y):
    """A point of the display card as (u, v) on the front plate."""
    return on_plate("front", *L.on_front(PLACE, x, y))


def screws(wall):
    """The four plate screws, in the middle of the overlap."""
    w, h = opening(wall)
    out = P.edge - P.screw_edge
    return [(s * (w / 2 + out), t * (h / 2 + out)) for s in (-1, 1) for t in (-1, 1)]


def usb_centre():
    y, z = PLACE.arduino[1] + p.USB.centre, L.heights(PLACE)[2] + p.USB.centre_height
    return on_plate("right", y, z)


def lying(part):
    """Turned the way it prints: the visible face on the bed."""
    return bd.Pos(0, 0, P.out) * bd.Rot(180, 0, 0) * part


# ------------------------------------------------------------------ building blocks
def rod(u, v, r, w0, w1):
    return bd.Pos(u, v, (w0 + w1) / 2) * bd.Cylinder(r, w1 - w0)


def bar(u0, u1, v0, v1, w0, w1):
    return bd.Pos((u0 + u1) / 2, (v0 + v1) / 2, (w0 + w1) / 2) * bd.Box(u1 - u0, v1 - v0, w1 - w0)


def sink(u, v):
    """Hole for a countersunk screw from the visible face."""
    r, wide, more = J.hole / 2, P.sink / 2, 0.2
    deep = wide - r                                       # 90 degrees
    cone = bd.Pos(u, v, P.out + (more - deep) / 2) * bd.Cone(r, wide + more, deep + more)
    return rod(u, v, r, -1, P.out + 1) + cone


def seat(u, v, play=0.0):
    """Hole for one of the team's M3 x 10 cross-head screws. Its head sits half sunk in a flat recess in the visible face. play: how much
    wider everything is, for a material that shrinks.
    That face prints on the bed, so the recess has a ceiling. A slot and then a square in the next two layers turn it into short bridges."""
    r, (wide, deep), t, s, more = (J.hole + play) / 2, P.seat, P.layer, 0.3, 0.2
    wide, floor = (wide + play) / 2, P.out - deep
    slot = bar(u - wide, u + wide, v - r, v + r, floor - t, floor + 0.01) & rod(u, v, wide, floor - 1, P.out)
    edge = bd.Pos(u, v, P.out + (more - s) / 2) * bd.Cone(wide, wide + s + more, s + more)
    return rod(u, v, r, -1, P.out) + rod(u, v, wide, floor, P.out + 1) + slot + bar(u - r, u + r, v - r, v + r, floor - 2 * t, floor) + edge


def round_hole(u, v, r, w0=-1):
    """A round hole from w0 to the visible face, with a small chamfer there."""
    s, more = P.soft, 0.2
    return rod(u, v, r, w0, P.out + 1) + bd.Pos(u, v, P.out + (more - s) / 2) * bd.Cone(r, r + s + more, s + more)


def label(text, u, v):
    """Engraved text on the visible face."""
    high, deep = P.text
    letters = bd.Text(text, font_size=high / 0.716, font="Arial")      # capitals are 0.716 of the size
    return bd.Pos(u, v, P.out - deep) * bd.extrude(letters, deep + 1)


def drill_mark(u, v):
    r, deep = MARK
    return bd.Pos(u, v, P.out - deep / 2 + 0.05) * bd.Cone(0.1, r + 0.1, deep + 0.1)


# ------------------------------------------------------------------ the plates
def plate(wall, inserts=True, play=0.0):
    """A closed plate with its four screw holes: the blank plate of version 1.
    inserts: the first print has countersunk screws that go into inserts. Without them, the holes are for the team's M3 x 10 screws."""
    w, h = opening(wall)
    body = bd.extrude(bd.RectangleRounded(w + 2 * P.edge, h + 2 * P.edge, P.corner), P.out)
    body = bd.chamfer(body.faces().sort_by(bd.Axis.Z)[-1].edges(), J.edge)
    return body - [sink(u, v) if inserts else seat(u, v, play) for u, v in screws(wall)]


def tie_slots():
    """Middle of the two slots for the cable tie: between the two front screws of the right plate."""
    (high, long, apart), u = P.tie, screws("right")[0][0]
    return [(u, s * apart / 2, long, high) for s in (-1, 1)]


def right_plate(inserts=True):
    """USB opening, two slots for a cable tie, and a mark for the 5 V jack."""
    (u, v), (w, h), soft = usb_centre(), p.USB.opening, 0.8
    body = plate("right", inserts) - bd.Pos(u, v, -1) * bd.extrude(bd.RectangleRounded(w, h, 1), P.out + 2)
    lead = bd.Plane((u, v, P.out), x_dir=(1, 0, 0), z_dir=(0, 0, -1)) * bd.RectangleRounded(w + 2 * soft, h + 2 * soft, 1 + soft)
    body -= bd.extrude(lead, soft, taper=45)              # a soft edge that guides the plug
    body -= [bar(a - long / 2, a + long / 2, b - high / 2, b + high / 2, -1, P.out + 1) for a, b, long, high in tie_slots()]
    jack = on_plate("right", PLACE.jack[1] + p.JACK.block[1] / 2, p.JACK.height)
    line = v + h / 2 + soft + 3 + P.text[0] / 2           # both labels at the same height
    return body - drill_mark(*jack) - label("USB", u, line) - label("5 V", jack[0], line)


def rear_plate(inserts=True, play=0.0):
    """Hole for the cable gland."""
    return plate("rear", inserts, play) - round_hole(0, 0, P.gland_hole / 2) - label("220 V", 0, p.MAINS.gland_width / 2 + 8 + P.text[0] / 2)


def glass_centre():
    g = D.glass
    return on_card((g[0] + g[1]) / 2, (g[2] + g[3]) / 2)


def front_plate(one_opening=False, inserts=True):
    """Window, four guided holes for the push pins, and four posts that carry the display card.
    one_opening: the other choice, one large opening for the glass and the buttons, without push pins.
    inserts: the posts of the first print take heat-set inserts, and its corners countersunk screws. Without them, every hole is for
    the team's M3 x 10 screws, and the card screws cut their own thread in the posts."""
    (w, h), b, (u, v) = F.window, F.bevel, glass_centre()
    if one_opening:
        (u0, v1), (u1, v0) = on_card(F.one_opening[0], F.one_opening[2]), on_card(F.one_opening[1], F.one_opening[3])
        (w, h), (u, v) = (u1 - u0, v1 - v0), ((u0 + u1) / 2, (v0 + v1) / 2)
    body = plate("front", inserts) - bar(u - w / 2, u + w / 2, v - h / 2, v + h / 2, -1, P.out + 1)
    wide = bd.Plane((u, v, P.out), x_dir=(1, 0, 0), z_dir=(0, 0, -1)) * bd.Rectangle(w + 2 * b, h + 2 * b)
    body -= bd.extrude(wide, b, taper=45)
    r, (outside, high) = F.pin[0] / 2 + F.pin_gap, F.collar
    for x, y in D.buttons if not one_opening else ():
        body = body + rod(*on_card(x, y), outside / 2, -high, 0) - round_hole(*on_card(x, y), r, -high - 1)
    thick, deep = F.post
    for x, y in D.holes:
        a, c = on_card(x, y)
        end = bd.Plane((a, c, -F.stand), x_dir=(1, 0, 0), z_dir=(0, 0, -1))
        hole = [K.insert_hole(end), rod(a, c, J.hole / 2, -F.stand - 1, deep - F.stand)] if inserts else K.thread_hole(end)
        body = body + rod(a, c, thick / 2, -F.stand, 0) - hole
    return body


def push_pin(step):
    """One push pin as it prints: its wide end on the bed. The notches show how thick that end is."""
    thick, (wide, out), r = F.disc_steps[step], F.pin, F.disc / 2
    long = thick + F.collar[1] + P.out + out
    stem = bd.Pos(0, 0, long / 2) * bd.Cylinder(wide / 2, long)
    stem = bd.chamfer(stem.faces().sort_by(bd.Axis.Z)[-1].edges(), 0.6)
    body = stem + bd.Pos(0, 0, thick / 2) * bd.Cylinder(r, thick)
    return body - [rod(r * cos(radians(40 * i)), r * sin(radians(40 * i)), 0.8, -1, thick) for i in range(step + 1)]


# ------------------------------------------------------------------ the wall behind a plate
def print_posts(wall, inserts=True):
    """Thin posts in the opening. They carry its upper edge while the wall prints, and you cut them out afterwards."""
    w, h = opening(wall)
    n = ceil(w / (P.span if inserts else P.span_2))
    return [bar(-w / 2 + w * i / n - P.post / 2, -w / 2 + w * i / n + P.post / 2, -h / 2 - 0.01, h / 2 + 0.01, -WALL, 0) for i in range(1, n)]


def wall_cut(wall, inserts=True):
    """What to cut from a wall: the opening, the holes for four inserts or for four of the team's screws and, on the right, the groove for
    the cable tie."""
    w, h = opening(wall)
    cut = [bar(-w / 2, w / 2, -h / 2, h / 2, -WALL - 1, 1)]
    size = () if inserts else (J.thread_hole, P.thread_depth)
    cut += [K.insert_hole(bd.Plane((u, v, 0)), *size) for u, v in screws(wall)]
    if wall == "right":
        (deep, long, high), u = P.tie_groove, tie_slots()[0][0]
        cut.append(bar(u - long / 2, u + long / 2, -high / 2, high / 2, -deep, 1))
    return cut


def wall_ribs(wall, z0, z1, inserts=True):
    """Thicker wall behind the screws, between two heights of the box."""
    wide, deep = P.rib if inserts else P.rib_2
    _, z = middle(wall)
    return [bar(u - wide / 2, u + wide / 2, z0 - z, z1 - z, -WALL - deep, -WALL) for u in sorted({u for u, _ in screws(wall)})]


# ------------------------------------------------------------------ bought parts, only for checks and pictures
def plate_screw():
    """M3 countersunk screw in its hole: the top of the head just below z = 0."""
    (wide, high), long, r = P.head, P.screw, 1.5
    rim = high - (wide / 2 - r)                           # the head is a cone with a thin rim on top
    low = (P.sink - wide) / 2                             # here the rim meets the countersink
    head = rod(0, 0, wide / 2, -low, rim - low) + bd.Pos(0, 0, -low - (high - rim) / 2) * bd.Cone(r, wide / 2, high - rim)
    body = head + rod(0, 0, r, rim - low - long, -low)
    return body - bd.Pos(0, 0, rim - low) * bd.extrude(bd.RegularPolygon(1, 6, major_radius=False), 1.2, both=True)
