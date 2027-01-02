"""The size check as solid bodies: simple blocks, not the box design.

cad run enclosure/src/volumes.py       then: cad model interference <id>

corrected() must show no collision. starting() is the planted fault: it must show some.
recommended() puts the parts into the shell that Phase 2 recommends. It must show no collision either.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build123d as bd
from cad import model

import layout as L
import shells as S
import test_walls as T
import wall_plates as W

p = L.p
COLOR = {"aurelia": "#2e7d4f", "detector": "#3f9e5f", "relay": "#2b5fa8", "arduino": "#1f7a8c",
         "breadboard": "#d9d6cb", "display": "#3d6fd6", "mains cable": "#222222", "5 V jack": "#555555"}


def solid(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def body(blocks):
    return bd.Part() + [solid(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1) for b in blocks]


def named(shape, label, color):
    shape.label, shape.color = label, color
    return shape


def bench(place):
    X, Y, Z = L.INSIDE
    w, f, lid = p.BOX.wall, p.BOX.floor, p.BOX.lid
    top = L.heights(place)[2]
    usb_y = place.arduino[1] + p.USB.centre
    usb_z = top + p.USB.centre_height
    ow, oh = p.USB.opening

    shell = [b for b in L.shell(place) if b.name != "beam"]
    base = solid(-w, X + w, -w, Y + w, -f, Z) - solid(0, X, 0, Y, 0, Z) + body(shell)
    base -= solid(X - 1, X + w + 1, usb_y - ow / 2, usb_y + ow / 2, usb_z - oh / 2, usb_z + oh / 2)
    x0, x1, z0, z1 = L.front_opening(place)
    base -= solid(x0, x1, -w - 1, 1, z0, z1)
    parts = [named(base, "base", "#8a8f98")]
    parts.append(named(body([b for b in L.shell(place) if b.name == "beam"]), "beam", "#5b616b"))
    parts.append(named(solid(-w, X + w, -w, Y + w, Z, Z + lid), "lid", "#aeb4bd"))

    return bd.Compound(label="bench", children=parts + contents(place, [b for b in L.shell(place) if "post" in b.name]))


def contents(place, posts):
    """Trays with their notches, all boards and the USB plug."""
    n = p.TRAY.notch
    everything = L.boards(place) + L.wall_parts(place)
    fixed = posts + [b for b in everything if b.name in ("gland", "jack")]
    parts = []
    for tray, on_it in zip(L.trays(place), (("aurelia", "detector"), ("relay", "arduino", "breadboard"))):
        plate = body([tray])
        for b in fixed:
            plate -= solid(b.x0 - n, b.x1 + n, b.y0 - n, b.y1 + n, tray.z0 - 1, tray.z1 + 1)
        plate += body([b for b in L.boards(place) if b.part in on_it and b.kind == "support"])
        parts.append(named(plate, tray.name, "#c9ccd2"))
    for part in dict.fromkeys(b.part for b in everything):
        blocks = [b for b in everything if b.part == part and b.kind not in ("support", "wires")]
        parts.append(named(body(blocks), part, COLOR[part]))
    y, z = place.arduino[1] + p.USB.centre, L.heights(place)[2] + p.USB.centre_height
    x = place.arduino[0] + p.ARDUINO.size[0] + p.USB.out + p.USB.plug_gap
    bw, bh = p.USB.plug_body
    parts.append(named(solid(x, x + p.USB.plug_length, y - bw / 2, y + bw / 2, z - bh / 2, z + bh / 2), "USB plug", "#1c1c1c"))
    return parts


@model
def recommended():
    """Uneven four-way shell with the side-by-side layout and the real wall plates. The mains cover is not in it: its shape needs the real board."""
    place = p.PLACE
    shell = []
    for label, shape, kind in S.parts(S.by_key("four_uneven")):
        if kind == "base":                                # the thicker wall behind the plate screws
            room = shape.bounding_box()
            shape += [solid(b.x0, b.x1, b.y0, b.y1, b.z0, b.z1) for b in L.plate_posts(place) if room.min.X < b.x0 < room.max.X and room.min.Y < b.y0 < room.max.Y]
        if kind != "plate":
            shell.append(named(shape, label, p.CONCEPT.colors[kind]))
    shell += [named(W.plane(wall) * shape, f"plate, {wall}", p.CONCEPT.colors["plate"]) for wall, shape in
              (("front", W.front_plate()), ("right", W.right_plate()), ("rear", W.rear_plate()))]
    inside = [c for c in contents(place, [b for b in L.shell(place) if "post" in b.name]) if c.label != "display"]
    plugs = [T.over_card(area, p.FRONT.stand - p.BOX.wall - p.DISPLAY.depth, -1.6) for area in (p.DISPLAY.pins_right, p.DISPLAY.pins_left)]
    inside.append(named(W.plane("front") * (T.display_card() + plugs), "display", COLOR["display"]))
    return bd.Compound(label="recommended", children=shell + inside)


@model
def corrected():
    return bench(p.PLACE)


@model
def starting():
    return bench(p.START)


def cover_areas(place):
    """The mains cover from above: three rectangles that step around the low-voltage half of the Aurelia. A first idea."""
    n = p.MOUNT.cover_air + p.MOUNT.cover_wall
    (ax, ay), (dx, dy) = place.aurelia, place.detector
    rear, half = L.INSIDE[1] - 2, p.AURELIA.live[0][2]
    _, wide, front, _ = p.AURELIA.live[1]
    right = dx + p.DETECTOR.blocks.optocouplers[1]
    return (3, ax + wide + n, ay + front - n, rear), (3, right, ay + half - n, rear), (dx - n, right, dy - n, rear)


@model
def mains_cover():
    """Only for the picture. The real cover must follow the real parts, so it waits for a photo of the board from above."""
    place, t = p.PLACE, p.MOUNT.cover_wall
    z0 = L.heights(place)[0]
    z1 = L.heights(place)[2] + p.AURELIA.blocks.transformer[4] + p.MOUNT.cover_air + t
    areas = cover_areas(place)
    out = bd.Part() + [solid(*a, z0, z1) for a in areas]
    out -= [solid(x0 + t, x1 - t, y0 + t, y1 - t, z0 - 1, z1 - t) for x0, x1, y0, y1 in areas]
    return named(out, "mains cover", "#d9403a")


if __name__ == "__main__":
    corrected()
    starting()
    recommended()
