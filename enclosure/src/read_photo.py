"""What our photos of the paper check say: board sizes, screw holes, and a picture that shows both.

python enclosure/src/read_photo.py      prints the reading beside params.py and fails if they differ
                                        writes enclosure/out/04_visuals/paper_check_result.png
python enclosure/src/read_photo.py flat writes every part straight from above into enclosure/out/04_visuals/parts_in_box/photos

1. PAGE: each photo was matched once to the printed page that it shows (photo pixels -> page, 10 per mm).
2. SEEN: corners and holes, picked by eye on close-ups of the straightened photos, in mm from the
   printed corner.
3. A board stands above the paper, so it can look up to 3 % too large. Its four corners are therefore
   put on the size in params.py, and the holes move with them.
The Arduino shows how good this is, because a data sheet gives its holes.
"""
import re
import sys
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle
from matplotlib.patheffects import withStroke

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import params as p

OUT = ROOT / "out/04_visuals/paper_check_result.png"
FLAT, FINE = ROOT / "out/04_visuals/parts_in_box/photos", 12          # straightened photos for the 3D pictures, and their pixels per mm
ALLOWED = 0.6                  # largest difference between a hole in params.py and the reading, in mm

# name: photo number, page height, printed corner from the lower left of the page, matrix
PAGE = {
    "aurelia": (1, 297, (39, 58), [0.88477867, 0.00068810924, -0.59168348, 0.0008800445, 0.87958381, 208.34843, 5.3312549e-07, -1.5024865e-06, 1]),
    "detector": (3, 297, (76.5, 68), [0.81846906, -0.010012697, 203.94342, 0.0086208068, 0.80915767, 30.650671, 4.295424e-06, -6.0390751e-06, 1]),
    "relay": (5, 210, (58.5, 53), [0.0025405963, 0.85762262, 112.1971, -0.86611454, -0.0050734177, 2144.4472, 9.1698014e-06, -4.0699674e-06, 1]),
    "breadboard": (7, 210, (63.5, 72), [0.0096335141, 0.83169679, -2.3081981, -0.82226379, 0.0036632379, 2147.9034, 3.2017191e-06, 4.5569397e-06, 1]),
    "arduino": (9, 210, (72, 72), [-0.80052866, 0.0011387067, 3104.6242, -0.00702913, -0.80464631, 2068.0666, 6.0494361e-07, 4.6538089e-06, 1]),
}
# The display card was matched to its own pins, which stand exactly 2.54 apart (photo pixels -> mm on the card).
CARD = (11, [-0.00042322099, 0.033984042, -1.1681691, -0.033989411, -1.827402e-05, 46.414969, 1.3288331e-06, -3.8235641e-06, 1])

SEEN = {  # corners: rear left, rear right, front left, front right; then the holes in the order of params.py
    "aurelia": ([(-0.51, 161.79), (133.02, 162.26), (-0.40, -0.42), (133.48, -0.51)],
                [(4.80, 4.91), (116.22, 4.45), (4.48, 156.81), (116.13, 157.24)]),
    "detector": ([(0.38, 139.37), (56.91, 139.05), (0.36, -0.04), (56.84, 0.01)],
                 [(2.69, 2.85), (28.10, 2.93), (15.75, 136.82), (28.00, 136.78), (15.34, 2.95), (41.45, 2.95), (3.03, 136.98), (41.80, 136.78)]),
    "relay": ([(-1.15, 80.47), (177.90, 80.94), (-0.87, -0.20), (179.15, -0.10)],
              [(1.99, 2.64), (176.05, 2.63), (1.50, 77.97), (174.74, 78.27)]),
    "breadboard": ([(-3.6, 57.4), (167.2, 57.4), (-3.6, 0.7), (167.2, 0.7)], []),
}
ARDUINO_HOLES = [(87.85, 51.69), (86.65, 2.43), (35.23, 47.10), (35.00, 18.85), (10.26, 3.40), (4.51, 52.78)]


def photos():
    """The twelve pictures inside photos.pdf, in page order."""
    streams = re.findall(rb"/DCTDecode.*?stream\r?\n(.*?)\r?\n?endstream", (ROOT / "photos.pdf").read_bytes(), re.S)
    images = [cv2.imdecode(np.frombuffer(s, np.uint8), cv2.IMREAD_COLOR) for s in streams]
    return [i for i in images if i.shape[0] > 1000]          # the small ones are the mark of the scanner app


def move(matrix, points):
    return cv2.perspectiveTransform(np.array(points, float)[None], np.array(matrix, float))[0]


def one_scale(seen, true):
    """Best shift, turn and one scale: (matrix, scale, distance left at every point)."""
    rows, right = [], []
    for (u, v), (x, y) in zip(seen, true):
        rows += [[u, -v, 1, 0], [v, u, 0, 1]]
        right += [x, y]
    a, b, dx, dy = np.linalg.lstsq(np.array(rows, float), np.array(right, float), rcond=None)[0]
    m = np.array([[a, -b, dx], [b, a, dy], [0, 0, 1]])
    return m, np.hypot(a, b), np.hypot(*(move(m, seen) - np.array(true)).T)


def corners(size):
    w, d = size
    return [(0, d), (w, d), (0, 0), (w, 0)]


def arduino_holes():
    return [(p.ARDUINO.size[0] - x, p.ARDUINO.sheet_width - y) for x, y in p.ARDUINO.holes_from_jack]


def to_board(name):
    """Matrix: mm as seen -> mm on the board."""
    if name == "arduino":
        return one_scale(ARDUINO_HOLES, arduino_holes())[0]
    return cv2.getPerspectiveTransform(np.float32(SEEN[name][0]), np.float32(corners(getattr(p, name.upper()).size)))


def from_photo(name):
    """Photo number and matrix: photo pixels -> mm on the board, or on the display card with y down from its top edge."""
    if name == "display":
        return CARD[0], np.array(CARD[1], float).reshape(3, 3)
    number, page, (cx, cy), matrix = PAGE[name]
    seen = np.array([[0.1, 0, -cx], [0, -0.1, page - cy], [0, 0, 1]])
    return number, to_board(name) @ seen @ np.array(matrix, float).reshape(3, 3)


def flat():
    """Save every part as it looks from straight above, with LOOK.margin around it. Nothing is changed in the picture."""
    shots, m, q = photos(), p.LOOK.margin, 2 * FINE
    FLAT.mkdir(parents=True, exist_ok=True)
    for name in (*PAGE, "display"):
        number, matrix = from_photo(name)
        w, d = p.DISPLAY.card if name == "display" else getattr(p, name.upper()).size
        up, low = (1, m) if name == "display" else (-1, d + m)
        size = round((w + 2 * m) * q), round((d + 2 * m) * q)
        place = np.array([[q, 0, m * q], [0, up * q, low * q], [0, 0, 1]], float)
        picture = cv2.warpPerspective(shots[number - 1], place @ matrix, size, flags=cv2.INTER_LINEAR, borderValue=(255, 255, 255))
        cv2.imwrite(str(FLAT / f"{name}.jpg"), cv2.resize(picture, (size[0] // 2, size[1] // 2), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])
        print("wrote", FLAT / f"{name}.jpg")


def read():
    """Print every board beside params.py. Returns the largest hole difference."""
    worst = 0
    for name, (seen, holes) in SEEN.items():
        board = getattr(p, name.upper())
        _, scale, left = one_scale(seen, corners(board.size))
        c = np.array(seen)
        width = [np.hypot(*(c[i] - c[j])) for i, j in ((0, 1), (2, 3))]
        depth = [np.hypot(*(c[i] - c[j])) for i, j in ((0, 2), (1, 3))]
        print(f"{board.name}: seen {width[0]:.1f}/{width[1]:.1f} x {depth[0]:.1f}/{depth[1]:.1f}, used {board.size[0]} x {board.size[1]}, "
              f"looks {abs(100 / scale - 100):.1f} % {'larger' if scale < 1 else 'smaller'}, corners miss by {left.max():.1f} at most")
        used = list(board.holes) + list(getattr(board, "free_holes", []))
        for one, hole in zip(used, move(to_board(name), holes) if holes else []):
            off = np.hypot(*(np.array(one) - hole))
            worst = max(worst, off)
            print(f"   hole read at ({hole[0]:6.1f}, {hole[1]:6.1f}), used {one}, {off:.2f} apart")
    left = one_scale(ARDUINO_HOLES, arduino_holes())[2]
    print(f"{p.ARDUINO.name}: its six holes miss the data sheet by {left.max():.1f} at most, so this is how good the method is")
    return worst


# ------------------------------------------------------------------ the picture
PINK, RED, BLUE, ORANGE, INK, GREY = "#e6007e", "#d32f2f", "#0077d9", "#e07b00", "#1d2430", "#5b6675"
SCALE = 8                      # pixels per mm of a straightened photo


def panel(ax, image, matrix, at, view, down=False):
    """Draw a straightened photo with its zero corner at `at`. `view` = x0, x1, y0, y1 on the board."""
    x0, x1, y0, y1 = view
    q = 3 * SCALE
    place = np.array([[q, 0, -x0 * q], [0, q, -y0 * q], [0, 0, 1]] if down else [[q, 0, -x0 * q], [0, -q, y1 * q], [0, 0, 1]], float)
    size = round((x1 - x0) * q), round((y1 - y0) * q)
    flat = cv2.warpPerspective(image, place @ matrix, size, flags=cv2.INTER_LINEAR, borderValue=(255, 255, 255))
    flat = cv2.resize(flat, (size[0] // 3, size[1] // 3), interpolation=cv2.INTER_AREA)
    rows = (at[1] - y1, at[1] - y0) if down else (at[1] + y0, at[1] + y1)
    ax.imshow(cv2.cvtColor(flat, cv2.COLOR_BGR2RGB), extent=(at[0] + x0, at[0] + x1, *rows), interpolation="lanczos", zorder=1)


def draw():
    plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
    wide, high = 452, 345
    fig = plt.figure(figsize=(wide / 18, high / 18), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(-12, wide - 12), ylim=(-118, high - 118), aspect="equal")
    ax.axis("off")
    shots = photos()
    halo = [withStroke(linewidth=4, foreground="white")]

    def text(x, y, words, size=17, color=INK, **k):
        ax.text(x, y, words, fontsize=size, color=color, zorder=9, **{"va": "baseline", **k})

    def box(x0, x1, y0, y1, color, width=2.6, **k):
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **{"fc": "none", "ec": color, "lw": width, "zorder": 6, "path_effects": halo, **k}))

    def ring(x, y, width, color, line=2.6):
        ax.add_patch(Circle((x, y), width / 2, fc="none", ec=color, lw=line, zorder=7, path_effects=halo))

    text(-5, 211, "What your paper check photos say", 34, weight="bold")
    text(-5, 199.5, "Your photos, straightened. Pink: the sizes and screw holes that the box model uses now. All parts at the same scale, in mm.", 18, GREY)

    at = {"aurelia": (0, 0), "detector": (168, 0), "relay": (253, 85), "breadboard": (253, 0), "arduino": (0, -103)}
    notes = {"aurelia": "161 deep, not 170", "detector": "57 × 140, as you measured", "relay": "180 × 80, as you measured",
             "breadboard": "165.6 long, not 170", "arduino": "102 × 54, as you measured"}
    for name, (x, y) in at.items():
        board = getattr(p, name.upper())
        number, matrix = from_photo(name)
        w, d = board.size
        rear = 12 if name == "aurelia" else 5
        panel(ax, shots[number - 1], matrix, (x, y), (-5, w + 5, -5, d + rear))
        box(x, x + w, y, y + d, PINK)
        top = y + d + rear + 3
        text(x - 5, top + 7.5, board.name, 21, weight="bold")
        text(x - 5, top, notes[name], 17, PINK if "not" in notes[name] else GREY)
        for hx, hy in arduino_holes() if name == "arduino" else board.holes:
            ring(x + hx, y + hy, board.hole_width, PINK)
        for hx, hy in getattr(board, "free_holes", []):
            ax.plot([x + hx - 1.6, x + hx + 1.6], [y + hy - 1.6, y + hy + 1.6], color=RED, lw=2.6, zorder=7, path_effects=halo)
            ax.plot([x + hx - 1.6, x + hx + 1.6], [y + hy + 1.6, y + hy - 1.6], color=RED, lw=2.6, zorder=7, path_effects=halo)

    x, y = at["aurelia"]
    ax.plot([x - 5, x + 137], [y + 170, y + 170], color=ORANGE, lw=2.6, ls=(0, (5, 3)), zorder=7, path_effects=halo)
    text(x + 134, y + 171.2, "170, your first number", 14, ORANGE, ha="right", weight="bold", path_effects=halo)
    x, y = at["detector"]
    limit = p.DETECTOR.live[0][1]
    ax.add_patch(Rectangle((x, y), limit, p.DETECTOR.size[1], fc=RED, ec="none", alpha=.16, zorder=5))
    ax.plot([x + limit] * 2, [y, y + p.DETECTOR.size[1]], color=RED, lw=2.6, zorder=6, path_effects=halo)

    # the display card, whose positions run down from its top-left corner
    D, F = p.DISPLAY, p.FRONT
    number, matrix = from_photo("display")
    x, y = 184, -43
    w, h = D.card
    mx, my = x + w / 2, y - h / 2
    box(mx - 71, mx + 71, my - 35.5, my + 35.5, ORANGE, ls=(0, (5, 3)))
    panel(ax, shots[number - 1], matrix, (x, y), (-1.2, w + 1.2, -1.2, h + 0.3), down=True)
    box(x, x + w, y - h, y, PINK)
    for hx, hy in D.holes:
        ring(x + hx, y - hy, D.hole_width, PINK)
    x0, x1, y0, y1 = F.one_opening
    box(x + x0, x + x1, y - y1, y - y0, ORANGE, 3)
    gx, gy = (D.glass[0] + D.glass[1]) / 2, (D.glass[2] + D.glass[3]) / 2
    box(x + gx - F.window[0] / 2, x + gx + F.window[0] / 2, y - gy - F.window[1] / 2, y - gy + F.window[1] / 2, BLUE, 3)
    for bx, by in D.buttons:
        ring(x + bx, y - by, F.pin[0], BLUE, 3)
    text(mx - 71, my + 45.5, D.name, 21, weight="bold")
    text(mx - 71, my + 38, f"the whole card is {w} × {h}, so a window of 142 × 71 is too large", 17, PINK)
    text(mx - 68.5, my - 32.5, "142 × 71, your first number", 14, ORANGE, weight="bold")

    x, y = 336, -35
    for i, (color, words) in enumerate((
            (PINK, "outline and screw holes in the model"),
            (RED, "cross: a hole that stays empty"),
            (RED, f"area: the 220 V side of the detector, {limit} wide"),
            (BLUE, "choice A: fitted window, four push pins"),
            (ORANGE, "choice B: one opening for glass and buttons"),
            (ORANGE, "dashed: a first number that was too large"))):
        line = y - 12.5 * i
        if "area" in words:
            ax.add_patch(Rectangle((x - 13, line - 1.3), 9, 6, fc=RED, ec="none", alpha=.25, zorder=8))
        elif "cross" in words:
            ax.plot([x - 8.5], [line + 1.7], marker="x", ms=15, mew=4, color=color, zorder=8)
        else:
            ax.plot([x - 13, x - 4], [line + 1.7] * 2, color=color, lw=4.5, ls=(0, (2, 1)) if "dashed" in words else "-", zorder=8)
        text(x, line, words, 16)
    fig.savefig(OUT, facecolor="white")
    plt.close(fig)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    if sys.argv[1:] == ["flat"]:
        raise SystemExit(flat())
    worst = read()
    draw()
    print(f"Largest difference between a hole in params.py and the photos: {worst:.2f}.",
          "ok" if worst <= ALLOWED else f"FAIL, more than {ALLOWED}")
    raise SystemExit(bool(worst > ALLOWED))
