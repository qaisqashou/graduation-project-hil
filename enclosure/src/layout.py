"""Turn params.py into boxes placed in the enclosure. Used by the fit check and the pictures."""
import sys
from dataclasses import dataclass, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import params as p

INSIDE = (p.BOX.size[0] - 2 * p.BOX.wall, p.BOX.size[1] - 2 * p.BOX.wall,
          p.BOX.size[2] - p.BOX.floor - p.BOX.lid)
SEAM = tuple(p.CONCEPT.shells.four_uneven[k][0] - p.BOX.wall for k in ("base_x", "base_y"))     # the accepted shell
LID_RIBS = INSIDE[2] - p.BOX.lid_rib          # underside of the lid ribs
BEAM_BOTTOM = INSIDE[2] - p.BOX.beam[1]


@dataclass(frozen=True)
class Block:
    """A box in the enclosure. part: which part it belongs to. kind: what it is."""
    part: str
    name: str
    kind: str            # board, live, low, wires, support, tray, shell, metal
    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float

    def gap(self, o):
        """Shortest distance to another block, 0 if they touch or overlap."""
        d = [max(a0 - b1, b0 - a1, 0) for a0, a1, b0, b1 in
             ((self.x0, self.x1, o.x0, o.x1), (self.y0, self.y1, o.y0, o.y1), (self.z0, self.z1, o.z0, o.z1))]
        return sum(v * v for v in d) ** 0.5

    def overlaps(self, o, tol=1e-6):
        return (self.x0 < o.x1 - tol and o.x0 < self.x1 - tol and self.y0 < o.y1 - tol and
                o.y0 < self.y1 - tol and self.z0 < o.z1 - tol and o.z0 < self.z1 - tol)

    def above(self, o):
        """Does this block stop the other one from being lifted straight up?"""
        return replace(o, z1=float("inf")).overlaps(self) and not self.overlaps(o)


def heights(place):
    """Z levels of the board mounts: tray top, board underside, board top."""
    tray = place.tray_gap + p.TRAY.thick
    under = tray + p.MOUNT.rail_height + place.spacer
    return tray, under, under + p.MOUNT.board


def corner_stop(board):
    """The two arms of the L-shaped stop, as flat areas in board positions."""
    w, d = board.size
    ax, ay = board.stop.arms
    g, t = p.MOUNT.stop_gap, p.MOUNT.stop_wall
    if board.stop.corner == "front-left":
        return [(-g - t, ax, -g - t, -g), (-g - t, -g, -g - t, ay)]
    return [(w - ax, w + g + t, -g - t, -g), (w + g, w + g + t, -g - t, ay)]


def turned(area, size, turn):
    """A flat area of a board after the board is turned anticlockwise by 0, 90, 180 or 270 degrees."""
    x0, x1, y0, y1 = area
    w, d = size
    for _ in range(turn // 90 % 4):
        x0, x1, y0, y1 = d - y1, d - y0, x0, x1
        w, d = d, w
    return x0, x1, y0, y1


def put(place, part, area):
    """A flat area of a board, moved to its place in the box."""
    x, y, *turn = getattr(place, part)
    x0, x1, y0, y1 = turned(area, getattr(p, part.upper()).size, turn[0] if turn else 0)
    return x + x0, x + x1, y + y0, y + y1


def boards(place):
    """Boards 1 to 5 with their plugs, wire space, rails, supports and corner stops."""
    tray, under, top = heights(place)
    out = []

    def add(name, kind, area, z0, z1):
        out.append(Block(part, name, kind, *put(place, part, area), z0, z1))

    for part in ("aurelia", "detector", "relay", "arduino"):
        board = getattr(p, part.upper())
        w, d = board.size
        add("board", "board", (0, w, 0, d), under, top)
        live = getattr(board, "live", [])
        for name, (x0, x1, y0, y1, h) in vars(board.blocks).items():
            is_live = any(x0 < b and a < x1 and y0 < e and c < y1 for a, b, c, e in live)
            add(name, "live" if is_live else "low", (x0, x1, y0, y1), top, top + h)
        for i, area in enumerate(live):
            add(f"live area {i + 1}", "live", area, under, top)
        for area in board.solder:
            add("solder points", "live" if live else "low", area, under - p.MOUNT.solder, under)
        for area in board.rails:
            add("rail", "support", area, tray, tray + p.MOUNT.rail_height)
        for area in board.supports:
            add("support", "support", area, tray, under - p.MOUNT.support_gap)
        for area in getattr(board, "pads", []) if place.spacer else ():
            add("pad", "support", area, tray + p.MOUNT.rail_height, under)
        for area in corner_stop(board):
            add("corner stop", "support", area, tray, top + p.MOUNT.stop_above)

    part = "arduino"
    w, half = p.ARDUINO.size[0], p.USB.socket[0] / 2
    add("USB socket", "low", (w, w + p.USB.out, p.USB.centre - half, p.USB.centre + half), top, top + p.USB.socket[1])

    part = "breadboard"
    area = (0, p.BREADBOARD.size[0], 0, p.BREADBOARD.size[1])
    z = tray + p.BREADBOARD.base
    add("board", "board", area, z, z + p.BREADBOARD.height)
    add("wires", "wires", area, z + p.BREADBOARD.height, z + p.BREADBOARD.height + p.BREADBOARD.wires)
    add("cradle", "support", area, tray, z)
    return out


CARD_MIDDLE = tuple((min(v) + max(v)) / 2 for v in zip(*p.DISPLAY.holes))     # middle of its four holes


def on_front(place, x, y):
    """A point of the display card, seen from the front, as X and Z in the box."""
    return place.display[0] + x, INSIDE[2] / 2 + CARD_MIDDLE[1] - y


def front_opening(place):
    """The opening in the front wall for the display card: x0, x1, z0, z1. It lies around the four holes of the card."""
    (w, h), (x, z) = p.FRONT.pocket, on_front(place, *CARD_MIDDLE)
    return x - w / 2, x + w / 2, z - h / 2, z + h / 2


def wall_openings(place):
    """The openings behind the three wall plates: two ends along the wall, two heights. Front and rear run in x, right in y."""
    usb = place.arduino[1] + p.USB.centre
    y0, y1, *right = p.PLATE.right
    w, *rear = p.PLATE.rear
    return {"front": front_opening(place), "right": (usb + y0, usb + y1, *right),
            "rear": (place.gland - w / 2, place.gland + w / 2, *rear)}


def plate_posts(place):
    """Thicker wall behind the screws of the wall plates, from the floor to the top of the plate."""
    X, Y, _ = INSIDE
    (wide, deep), out = p.PLATE.rib_2, p.PLATE.edge - p.PLATE.screw_edge
    blocks = []
    for wall, (a, b, _, z1) in wall_openings(place).items():
        for c in (a - out, b + out):
            u = (c - wide / 2, c + wide / 2)
            area = {"front": (*u, 0, deep), "right": (X - deep, X, *u), "rear": (*u, Y - deep, Y)}[wall]
            blocks.append(Block("shell", "plate post", "shell", *area, 0, z1 + p.PLATE.edge))
    return blocks


def plate_screws(place):
    """The team's metal screws in the three wall plates, from the outer face of the wall to their tips. Their holes are closed inside."""
    (X, Y, _), S, w, r = INSIDE, p.PLATE, p.BOX.wall, 1.5
    out, tip = S.edge - S.screw_edge, p.JOINT.screw - (S.out - S.seat[1]) - w          # tip: how far it reaches past the inner face
    blocks = []
    for wall, (a, b, z0, z1) in wall_openings(place).items():
        for c in (a - out, b + out):
            area = {"front": (c - r, c + r, -w, tip), "right": (X - tip, X + w, c - r, c + r), "rear": (c - r, c + r, Y - tip, Y + w)}[wall]
            blocks += [Block("shell", f"{wall} plate screw", "metal", *area, z - r, z + r) for z in (z0 - out, z1 + out)]
    return blocks


def wall_parts(place, Y=INSIDE[1]):
    """Display card, cable gland and 5 V jack."""
    (x0, z1), (x1, z0) = on_front(place, 0, 0), on_front(place, *p.DISPLAY.card)
    y = place.display[1]
    gx, r = place.gland, p.MAINS.gland_width / 2
    jx, jy = place.jack
    jd, jw, jh = p.JACK.block
    return [
        Block("display", "display card", "low", x0, x1, y, y + p.DISPLAY.depth, z0, z1),
        Block("mains cable", "gland", "live", gx - r, gx + r, Y - p.MAINS.gland_inside, Y,
              p.MAINS.height - r, p.MAINS.height + r),
        Block("5 V jack", "jack", "low", jx, jx + jd, jy, jy + jw, p.JACK.height - jh / 2, p.JACK.height + jh / 2),
    ]


def seams(place):
    """Where the sections meet: x of the seam from front to rear, y of the seam from left to right."""
    return getattr(place, "seam", SEAM)


def shell(place):
    """Posts, floor ribs and beam. The metal screws of the seams are separate blocks."""
    X, Y, Z = INSIDE
    cx, cy = seams(place)
    bx, by = p.BOX.corner_boss
    w, d = p.BOX.seam_post
    rw, rh = p.BOX.seam_rib
    bw, _ = p.BOX.beam
    out = [Block("shell", "corner post", "shell", *a, 0, Z) for a in
           ((0, bx, 0, by), (X - bx, X, 0, by), (0, bx, Y - by, Y), (X - bx, X, Y - by, Y))]
    out += [Block("shell", "seam post", "shell", *a, 0, Z) for a in
            ((cx - w / 2, cx + w / 2, 0, d), (cx - w / 2, cx + w / 2, Y - d, Y),
             (0, d, cy - w / 2, cy + w / 2), (X - d, X, cy - w / 2, cy + w / 2))]
    out += [Block("shell", "floor rib", "shell", 0, X, cy - rw / 2, cy + rw / 2, 0, rh),
            Block("shell", "floor rib", "shell", cx - rw / 2, cx + rw / 2, 0, Y, 0, rh),
            Block("shell", "beam", "shell", cx - bw / 2, cx + bw / 2, d, Y - d, BEAM_BOTTOM, Z)]
    return out + plate_posts(place)


def trays(place):
    """The two trays without their notches."""
    z0, z1 = place.tray_gap, place.tray_gap + p.TRAY.thick
    return [Block("tray", "left tray", "tray", *p.TRAY.left, z0, z1),
            Block("tray", "right tray", "tray", *p.TRAY.right, z0, z1)]


def everything(place):
    return boards(place) + wall_parts(place) + shell(place) + trays(place)
