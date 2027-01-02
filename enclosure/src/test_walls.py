"""Test prints 2 and 3 of Phase 3: the USB corner with its plates, the rear plate for the cable gland, and the display front.

cad run enclosure/src/test_walls.py                 builds every part and the three assemblies
cad run enclosure/src/test_walls.py files FOLDER    also writes an STL and a STEP file of each part, lying as it prints

Check the assemblies with: cad model interference <id>. They must show no collision. The bought parts in them are simple
shapes with sizes from params.py. They only show what is known: heights on the display card are photo estimates.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import joints as K
import wall_plates as W
from shells import box, cylinder
from test_pieces import BRASS, DARK, GREY, LIGHT, STEEL, finished, named, write_files

L, p, bar, rod = W.L, W.p, W.bar, W.rod
A, D, F, U, PLACE, WALL = p.ARDUINO, p.DISPLAY, p.FRONT, p.USB, p.PLACE, p.BOX.wall
X, Y, _ = L.INSIDE
AX, AY = PLACE.arduino
LOW = PLACE.tray_gap                                     # underside of the tray: the bed when this piece prints
TRAY, UNDER, TOP = L.heights(PLACE)                      # top of the tray, underside and top of the board
RAIL = TRAY + p.MOUNT.rail_height
START = AX + p.TEST.usb_corner[0]                        # the rail pieces begin here
BLUE, GREEN, BLACK, RED = "#1f7f93", "#2c5f52", "#22252a", "#c62828"


# ------------------------------------------------------------------ 4 USB corner
def on_board(area, z0, z1):
    """A block over a flat area given in positions of the Arduino board."""
    a, b, c, d = area
    return box(AX + a, AX + b, AY + c, AY + d, z0, z1)


def corner_stop():
    """The L-shaped stop. Below the board it is joined to the rail, so no thin gap is left there."""
    g = p.MOUNT.stop_gap
    front, right = L.corner_stop(A)
    top, joined = TOP + p.MOUNT.stop_above, UNDER
    return [on_board(front, TRAY, top), on_board(right, TRAY, top),
            on_board((*front[:3], front[3] + g), TRAY, joined), on_board((right[0] - g, *right[1:]), TRAY, joined)]


@model
def usb_corner():
    """A piece of the right wall with its opening, and the end of the Arduino's rails, exactly as they sit in the box."""
    _, beyond, foot = p.TEST.usb_corner
    (w, h), (y, z) = W.opening("right"), W.middle("right")
    more = p.PLATE.edge + beyond
    y0, y1, z1 = y - w / 2 - more, y + w / 2 + more, z + h / 2 + more
    front = AY - p.MOUNT.stop_gap - p.MOUNT.stop_wall - 1.7
    body = box(START, X, front, AY + A.size[1] + 2, LOW, TRAY) + box(X - foot, X, y0, front, LOW, TRAY)
    body += [on_board((max(a, START - AX), *rest), TRAY, RAIL) for a, *rest in A.rails]
    body += [on_board(area, RAIL, UNDER) for area in A.pads] + corner_stop()
    out = W.plane("right")
    body += [box(X, X + WALL, y0, y1, LOW, z1)] + [out * r for r in W.wall_ribs("right", LOW, z1)]
    body -= [out * c for c in W.wall_cut("right")]
    body += [out * c for c in W.print_posts("right")]
    for x, y in board_holes():
        body -= bd.Pos(x, y, UNDER - 0.35) * bd.Cone(0.1, 0.85, 0.8)
    return finished(body, "USB corner", GREY)


def board_holes():
    """The two screw holes at the USB end, in the box. The data sheet measures them from the corner beside the DC jack."""
    holes = [(AX + A.size[0] - x, AY + A.sheet_width - y) for x, y in A.holes_from_jack]
    return sorted(holes)[-2:]


@model
def solid_rails_for_the_slicer():
    """The slicer fills this zone completely, so the rails can be drilled anywhere."""
    zones = [on_board((START - AX - 1, b + 1, c - 1, d + 1.5), LOW - 1, UNDER + 1) for _, b, c, d in A.rails]
    return named(bd.Compound(children=zones), "solid rails", DARK)


@model
def usb_plate():
    return finished(W.lying(W.right_plate()), "USB plate", LIGHT)


@model
def blank_plate():
    return finished(W.lying(W.plate("right")), "blank plate", LIGHT)


def arduino():
    """Board, sockets and the solder points under it."""
    b = A.blocks
    board = box(AX, AX + A.size[0], AY, AY + A.size[1], UNDER, TOP)
    board -= [cylinder(x, y, TOP, A.hole_width / 2, 9, "z") for x, y in board_holes()]
    usb = (b.usb[0], A.size[0] + U.out, U.centre - U.socket[0] / 2, U.centre + U.socket[0] / 2)
    parts = [on_board(usb, TOP, TOP + U.socket[1]), on_board(b.dc_jack[:4], TOP, TOP + b.dc_jack[4])]
    parts += [on_board(area, TOP, TOP + 8.5) for area in A.solder[:3]]                # pin sockets
    parts += [on_board(area, UNDER - p.MOUNT.solder, UNDER) for area in A.solder]     # solder points, as deep as we assume
    return named(board + parts, "Arduino Mega", BLUE)


def usb_plug():
    """The largest plug body that the USB standard allows, plugged in."""
    x = AX + A.size[0] + U.out + U.plug_gap
    y, z = AY + U.centre, TOP + U.centre_height
    (w, h), long, sleeve = U.plug_body, U.plug_length, 9
    body = box(x, x + long - sleeve, y - w / 2, y + w / 2, z - h / 2, z + h / 2)
    return named(body + cylinder(x + long - sleeve / 2, y, z, 3.6, sleeve, "x"), "USB plug", BLACK)


def board_screw(x, y):
    """M2.5 socket-head screw with its nut below the tray."""
    (wide, long), (head, high) = A.screw, A.screw_head
    nut = bd.Pos(x, y, LOW - 1) * bd.extrude(bd.RegularPolygon(2.5, 6, major_radius=False), 1, both=True)
    return cylinder(x, y, TOP + high / 2, head / 2, high, "z") + cylinder(x, y, TOP - long / 2, wide / 2, long, "z") + nut


def fixings(wall, inserts=True):
    """The screws of one plate, in the box: countersunk ones with their inserts, or the team's cross-head screws without."""
    out = W.plane(wall)
    parts = []
    for i, (u, v) in enumerate(W.screws(wall)):
        if not inserts:
            parts.append(named(out * bd.Pos(u, v, p.PLATE.out - p.PLATE.seat[1]) * K.cross_screw(), f"plate screw {i + 1}", STEEL))
            continue
        parts.append(named(out * bd.Pos(u, v, 0) * K.insert(), f"insert {i + 1}", BRASS))
        parts.append(named(out * bd.Pos(u, v, p.PLATE.out) * W.plate_screw(), f"plate screw {i + 1}", STEEL))
    return parts


@model
def usb_together():
    """Everything of test 4: the board on its rails, the plate on the wall and the plug in the socket."""
    drill = [cylinder(x, y, (LOW + UNDER) / 2, 1.5, 40, "z") for x, y in board_holes()]
    parts = [named(usb_corner().shape - drill, "USB corner", GREY), named(W.plane("right") * W.right_plate(), "USB plate", LIGHT),
             arduino(), usb_plug()]
    parts += [named(board_screw(x, y), f"board screw {i + 1}", STEEL) for i, (x, y) in enumerate(board_holes())]
    return bd.Compound(label="usb_together", children=parts + fixings("right"))


# ------------------------------------------------------------------ 5 rear plate and cable gland
@model
def rear_plate():
    return finished(W.lying(W.rear_plate()), "rear plate", LIGHT)


def gland():
    """M20 gland: its body outside with the thread through the plate, and its nut inside."""
    (wide, thread), t, (wrench, thick) = p.MAINS.gland_thread, p.PLATE.out, p.MAINS.gland_nut
    through = rod(0, 0, wide / 2, t - thread, t)
    nut = bd.extrude(bd.RegularPolygon(wrench / 2, 6, major_radius=False), -thick) - rod(0, 0, wide / 2, -20, 20)
    body = through + bd.Pos(0, 0, t) * bd.extrude(bd.RegularPolygon(12.5, 6, major_radius=False), 8) + rod(0, 0, 11.5, t + 8, t + 24)
    return named(body - rod(0, 0, p.MAINS.cable / 2, -20, 60), "cable gland", BLACK), named(nut, "gland nut", BLACK)


def wall_piece(wall, a, b, z0, z1, inserts=True):
    """A piece of a wall as it is after the thin posts are cut out. Only for the checks, and for the wall piece of the second print."""
    c, z = W.middle(wall)
    body = bar(a - c, b - c, z0 - z, z1 - z, -WALL, 0) + W.wall_ribs(wall, z0, z1, inserts)
    return W.plane(wall) * (body - W.wall_cut(wall, inserts))


@model
def rear_together():
    out, g = W.plane("rear"), PLACE.gland
    parts = [named(wall_piece("rear", 2 * g - 94, 94, 2, 92), "rear wall", GREY), named(out * W.rear_plate(), "rear plate", LIGHT),
             *(named(out * part, part.label, BLACK) for part in gland()),
             named(out * rod(0, 0, p.MAINS.cable / 2 - 0.05, -30, 60), "mains cable", "#40444b")]
    return bd.Compound(label="rear_together", children=parts + fixings("rear"))


# ------------------------------------------------------------------ 6 display front
@model
def display_front():
    return finished(W.lying(W.front_plate()), "display front", LIGHT)


@model
def display_front_open():
    """The other choice for the window. Only for the picture, not for printing."""
    return finished(W.plane("front") * W.front_plate(one_opening=True), "display front", LIGHT)


def pin_model(step):
    return finished(W.push_pin(step), f"push pin {step + 1}", RED)


@model
def push_pin_1():
    return pin_model(0)


@model
def push_pin_2():
    return pin_model(1)


@model
def push_pin_3():
    return pin_model(2)


@model
def push_pin_4():
    return pin_model(3)


def over_card(area, h0, h1):
    """A block over a flat area of the display card, between two heights above its front."""
    a, b, c, d = area
    (u0, v0), (u1, v1) = W.on_card(a, d), W.on_card(b, c)
    return bar(u0, u1, v0, v1, h0 - F.stand, h1 - F.stand)


def display_card():
    """The card with its screen, buttons and connectors, on its four posts."""
    h, (w, d), (body, cap) = D.heights, D.card, D.button_width
    parts = over_card((0, w, 0, d), -1.6, 0) - [rod(*W.on_card(x, y), D.hole_width / 2, -30, 0) for x, y in D.holes]
    parts += [over_card(D.screen_board, h.screen_board - 1.6, h.screen_board), over_card(D.frame, h.screen_board, h.frame)]
    parts += [over_card((x - body / 2, x + body / 2, y - body / 2, y + body / 2), 0, 3.5) for x, y in D.buttons]
    parts += [rod(*W.on_card(x, y), cap / 2, 3 - F.stand, h.buttons - F.stand) for x, y in D.buttons]
    parts += [over_card(area, -10, 1.5) for area in (D.pins_right, D.pins_left)]
    parts += [over_card((x - 1, x + 1, 15, 17), 0, h.screen_board) for x in (12, 88)]     # the pins between card and screen
    return named(parts, "display card", GREEN)


def fitting_step():
    """The thickest push pin that leaves the button free, with the heights we expect."""
    room = F.stand - F.collar[1] - D.heights.buttons
    return max(i for i, t in enumerate(F.disc_steps) if t < room)


def front_parts(front, inserts=True):
    """Everything of test 6, and the wall opening that the card must pass. The card has inserts in its posts, or only screws."""
    out, step = W.plane("front"), fitting_step()
    parts = [named(wall_piece("front", 40, 194, 2, 92, inserts), "front wall", GREY), named(out * front, "display front", LIGHT),
             named(out * display_card(), "display card", GREEN)]
    pin = bd.Pos(0, 0, -F.collar[1] - F.disc_steps[step]) * W.push_pin(step)
    parts += [named(out * bd.Pos(*W.on_card(x, y), 0) * pin, f"push pin {i + 1}", RED) for i, (x, y) in enumerate(D.buttons)]
    for i, (x, y) in enumerate(D.holes):
        back = out * bd.Pos(*W.on_card(x, y), -F.stand) * bd.Rot(180, 0, 0)
        if inserts:
            parts.append(named(back * K.insert(), f"card insert {i + 1}", BRASS))
        screw = K.screw(F.screw) if inserts else K.cross_screw(F.screw)
        parts.append(named(back * bd.Pos(0, 0, 1.6) * screw, f"card screw {i + 1}", STEEL))
    return parts + fixings("front", inserts)


@model
def front_together():
    return bd.Compound(label="front_together", children=front_parts(W.front_plate()))


# ------------------------------------------------------------------ files
PLATE_2 = (usb_corner, usb_plate, blank_plate, rear_plate)
PLATE_3 = (display_front, push_pin_1, push_pin_2, push_pin_3, push_pin_4)

if __name__ == "__main__":
    if sys.argv[1:2] == ["files"]:
        write_files(Path(sys.argv[2]), PLATE_2 + PLATE_3, (solid_rails_for_the_slicer, usb_corner))
    else:
        for m in (*PLATE_2, *PLATE_3, solid_rails_for_the_slicer, usb_together, rear_together, front_together):
            m()
