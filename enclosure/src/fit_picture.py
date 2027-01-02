"""Picture of the fit check: from above with free distances, and from the front with heights.

python enclosure/src/fit_picture.py      writes enclosure/out/04_visuals/fit_check.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import layout as L

p = L.p
OUT = Path(__file__).resolve().parents[1] / "out/04_visuals/fit_check.png"
X, Y, Z = L.INSIDE
W, F, LID = p.BOX.wall, p.BOX.floor, p.BOX.lid
DARK, INK, RED, SEAM, FREE, BLUE = "#3b4450", "#1d2430", "#c62828", "#8a5a00", "#0b6e4f", "#2d6cc0"
FILL = {"aurelia": "#dfe9d3", "detector": "#dfe9d3", "relay": "#d6e6f5", "arduino": "#d6e6f5",
        "breadboard": "#f3efe2", "display": "#bcd8f6", "mains cable": "#efb0aa", "5 V jack": "#d6e6f5"}
plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
place = p.PLACE
BOARD = {b.part: b for b in L.boards(place) if b.name == "board"}
CARD = next(b for b in L.wall_parts(place) if b.part == "display")


def box(ax, x0, x1, y0, y1, **style):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **{"fc": "none", "ec": INK, "lw": 1, **style}))


def free(ax, a, b, shift=(0, 0), text="{:.0f}"):
    """Green arrow with the free distance between two points."""
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color=FREE, lw=1.4, shrinkA=0, shrinkB=0))
    ax.text((a[0] + b[0]) / 2 + shift[0], (a[1] + b[1]) / 2 + shift[1], text.format(abs(b[0] - a[0]) + abs(b[1] - a[1])), color=FREE,
            fontsize=10.5, weight="bold", ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.9), zorder=9)


def label(ax, x, y, text, size=11, **style):
    ax.text(x, y, text, fontsize=size, **{"ha": "center", "va": "center", "color": INK, "zorder": 8, **style})


def change(ax, x, y, letter):
    ax.text(x, y, letter, fontsize=11, weight="bold", color="white", ha="center", va="center", zorder=10,
            bbox=dict(boxstyle="circle,pad=0.25", fc="#e07b00", ec="white", lw=1))


def size_of(part):
    return "{:g} \u00d7 {:g}".format(*(getattr(p, part.upper()).card if part == "display" else getattr(p, part.upper()).size))


def plan(ax):
    n, e = p.TRAY.notch, p.PLATE.edge
    cx, cy = L.seams(place)
    shell = L.shell(place)
    box(ax, -W, X + W, -W, Y + W, fc=DARK, ec="none")
    box(ax, 0, X, 0, Y, fc="white", ec="none")
    fixed = [b for b in shell if "post" in b.name] + [b for b in L.wall_parts(place) if b.part != "display"]
    for t in L.trays(place):
        box(ax, t.x0, t.x1, t.y0, t.y1, fc="#f1f2f4", ec="#7c8794", lw=1.2, ls=(0, (5, 3)))
        for b in fixed:
            if b.above(t) or b.overlaps(t):
                box(ax, max(b.x0 - n, 0), min(b.x1 + n, X), max(b.y0 - n, 0), min(b.y1 + n, Y), fc="white", ec="#7c8794",
                    lw=1, ls=(0, (5, 3)))
    for b in shell:
        if "post" in b.name:
            box(ax, b.x0, b.x1, b.y0, b.y1, fc=DARK, ec="none")
        elif b.name == "beam":
            box(ax, b.x0, b.x1, b.y0, b.y1, fc="#eceef1", ec="#b3bac3", lw=0.8, hatch="//")
    parts = L.boards(place) + L.wall_parts(place)
    for b in parts:
        if b.kind == "board" or b.name in ("display card", "gland", "jack", "USB socket") or (b.part, b.name) == ("detector", "header"):
            box(ax, b.x0, b.x1, b.y0, b.y1, fc=FILL[b.part], lw=1.4 if b.kind == "board" else 1, zorder=3)
        elif b.name.startswith("live area"):
            box(ax, b.x0, b.x1, b.y0, b.y1, fc="#f2b8b2", ec="none", alpha=0.75, zorder=3.5)
    for a, b in (((cx, cx), (-W, Y + W)), ((-W, X + W), (cy, cy))):
        ax.plot(a, b, color=SEAM, lw=1.3, ls=(0, (3, 3)), zorder=5)
    # the three wall plates, and what goes through them
    hole, plate, out = L.wall_openings(place), dict(fc="#e6e9ed", ec=INK, lw=0.8, zorder=6), p.PLATE.out
    box(ax, hole["front"][0] - e, hole["front"][1] + e, -W - out, -W, **plate)
    box(ax, hole["rear"][0] - e, hole["rear"][1] + e, Y + W, Y + W + out, **plate)
    box(ax, X + W, X + W + out, hole["right"][0] - e, hole["right"][1] + e, **plate)
    glass = [L.on_front(place, x, 0)[0] for x in p.DISPLAY.glass[:2]]
    box(ax, *glass, -W - out, 0, fc="#6db3f2", lw=0.8, zorder=7)
    u = place.arduino[1] + p.USB.centre
    box(ax, X, X + W + 30, u - p.USB.plug_body[0] / 2, u + p.USB.plug_body[0] / 2, fc=BLUE, ec=INK, lw=1, zorder=7)
    r = p.MAINS.cable / 2
    box(ax, place.gland - r, place.gland + r, Y, Y + 22, fc="#222222", ec="none", zorder=7)

    a, d, r, m, b = (BOARD[k] for k in ("aurelia", "detector", "relay", "arduino", "breadboard"))
    label(ax, a.x0 + 90, a.y0 + 60, f"1  Aurelia board\n{size_of('aurelia')}")
    label(ax, a.x0 + 66, a.y0 + 150, "Outputs, Power Input", 8.5, color=RED)
    label(ax, a.x0 + 26, a.y0 + 64, "transformer\n40 high", 8.5, color=RED)
    label(ax, a.x0 + 90, a.y0 + 8, "Inputs", 8.5)
    label(ax, d.x0 + 21, d.y0 + 70, f"2  AC detector  {size_of('detector')}", 10.5, rotation=90)
    label(ax, r.x0 + 84, r.y0 + 40, f"3  Relay board  {size_of('relay')}")
    label(ax, m.x0 + 46, m.y0 + 30, f"4  Arduino Mega\n{size_of('arduino')}")
    label(ax, b.x0 + 83, b.y0 + 28, f"5  Breadboard  {size_of('breadboard')}")
    label(ax, (CARD.x0 + CARD.x1) / 2, 21, f"6  Display card\n{size_of('display')}")
    label(ax, place.gland, Y - 7.5, "7", 11)
    label(ax, place.jack[0] + 15, place.jack[1] + 10, "8  5 V", 10)
    label(ax, X + W + 34, u, "USB to\nthe laptop", 10, ha="left", color=BLUE)
    label(ax, place.gland + 8, Y + 17, "mains cable", 10, ha="left", color=RED)

    free(ax, (CARD.x0 + 14, CARD.y1), (CARD.x0 + 14, a.y0), (9, 0))
    free(ax, (a.x1, a.y0 + 60), (d.x0, a.y0 + 60), (0, 8))
    free(ax, (a.x0 + 104, a.y1), (a.x0 + 104, Y), (9, 0))
    free(ax, (b.x0 + 40, b.y1), (b.x0 + 40, r.y0), (9, 0))
    free(ax, (m.x0 + 25, r.y1), (m.x0 + 25, m.y0), (9, 0))
    free(ax, (d.x1, d.y0 + 14), (r.x0, d.y0 + 14), (0, 8))
    free(ax, (r.x1, r.y0 + 28), (X, r.y0 + 28), (0, 8))
    free(ax, (m.x0 + 60, m.y1), (m.x0 + 60, Y), (9, 0))
    free(ax, (b.x1, b.y0 + 28), (X, b.y0 + 28), (0, 8))
    change(ax, a.x0 + 8, a.y0 + 108, "B")
    change(ax, d.x0 + 49.5, d.y0 + 10, "C")
    change(ax, m.x0 + 92, m.y0 + 6, "D")
    change(ax, place.gland + 47, Y - 8, "E")
    change(ax, place.jack[0] - 9, place.jack[1] + 11, "E")
    change(ax, r.x0 + 8, r.y0 + 8, "F")
    label(ax, X / 2, Y + W + 10, "REAR", 10, weight="bold")
    label(ax, X / 2, -W - 10, "FRONT", 10, weight="bold")
    ax.set_xlim(-34, X + 78)
    ax.set_ylim(-W - 16, Y + W + 26)


def side(ax):
    tray, _, top = L.heights(place)
    box(ax, -W, X + W, -F, 0, fc=DARK, ec="none")
    box(ax, -W, 0, 0, Z, fc=DARK, ec="none")
    box(ax, X, X + W, 0, Z, fc=DARK, ec="none")
    box(ax, -W, X + W, Z, Z + LID, fc="#6b7684", ec="none")
    box(ax, 0, X, L.LID_RIBS, Z, fc="#d9dde2", ec="none")
    b = next(b for b in L.shell(place) if b.name == "beam")
    box(ax, b.x0, b.x1, b.z0, b.z1, fc="#b3bac3", ec="none")
    for t in L.trays(place):
        box(ax, t.x0, t.x1, t.z0, t.z1, fc="#c9ced6", ec="#7c8794")
    box(ax, *[L.seams(place)[0] + s * p.BOX.seam_rib[0] / 2 for s in (-1, 1)], 0, p.BOX.seam_rib[1], fc="#8a94a0", ec="none")
    for part in ("breadboard", "arduino", "relay", "detector", "aurelia"):
        for b in L.boards(place):
            if b.part != part or b.name == "USB socket":
                continue
            if b.kind == "support" and b.name != "corner stop":
                box(ax, b.x0, b.x1, b.z0, b.z1, fc="#f7c987", ec="#d08a20", lw=0.6)
            elif b.kind in ("board", "live", "low") and not b.name.startswith(("live area", "solder")):
                box(ax, b.x0, b.x1, b.z0, b.z1, fc="#f2b8b2" if b.kind == "live" else FILL[part], ec=INK, lw=0.7)
    tr = p.AURELIA.blocks.transformer
    x, z = place.aurelia[0] + (tr[0] + tr[1]) / 2, top + tr[4]
    free(ax, (x, z), (x, L.LID_RIBS), (18, 0), "{:.0f} free")
    label(ax, x, top + 34, "transformer", 8.5, color=RED)
    label(ax, BOARD["detector"].x0 + 24, 62, "detector", 9)
    label(ax, BOARD["relay"].x0 + 60, 68, "relay board", 9)
    label(ax, BOARD["arduino"].x0 + 45, 76, "Arduino with plugs", 9)
    ax.annotate("", (150, 0), (150, place.tray_gap), arrowprops=dict(arrowstyle="<->", color=FREE, lw=1.4, shrinkA=0, shrinkB=0))
    change(ax, 158, 6, "A")
    label(ax, 186, 6, f"{place.tray_gap:g} under the trays", 9, color=FREE, weight="bold")
    free(ax, (X + 16, 0), (X + 16, Z), (20, 0), "{:.0f} inside")
    label(ax, X / 2, Z + LID + 7, "SEEN FROM THE FRONT (display left out)", 10, weight="bold")
    ax.set_xlim(-34, X + 78)
    ax.set_ylim(-F - 4, Z + LID + 14)


def main():
    w = X + 112
    h1, h2, h3 = Y + 2 * W + 42, Z + F + LID + 22, 75
    k = 15 / w
    H = h1 + h2 + h3
    fig = plt.figure(figsize=(15, H * k), facecolor="white")
    a = fig.add_axes((0, (h2 + h3) / H, 1, h1 / H), aspect="equal")
    b = fig.add_axes((0, h3 / H, 1, h2 / H), aspect="equal")
    for ax in (a, b):
        ax.axis("off")
    plan(a)
    side(b)
    moved = {k: [round(new - old, 1) for new, old in zip(getattr(p.PLACE, k), getattr(p.START, k))] for k in ("aurelia", "detector", "relay", "arduino")}
    lines = [f"A  Trays {place.tray_gap:g} above the floor, not {p.START.tray_gap:g}, so the seam ribs and their screws fit below. "
             f"The boards stand {place.spacer:g} above their rails, so no solder point touches one.",
             f"B  Aurelia {moved['aurelia'][0]:g} to the right: room for the mains cover.      "
             f"C  Detector {-moved['detector'][1]:g} to the front: {Y - BOARD['detector'].y1:g} instead of {Y - p.START.detector[1] - p.DETECTOR.size[1]:g} between its 220 V side and the wall.",
             f"D  Arduino {-moved['arduino'][0]:g} to the left: the USB socket clears the wall.      "
             "E  Tray notches at the posts, the cable gland and the 5 V jack, so the trays lift out.",
             f"F  Relay board {moved['relay'][1]:g} to the rear: room on both sides, and its nuts miss the rib along the floor seam.",
             "Red: 220 V area.   Green arrows: free space in mm.   Orange: rails and supports.   Brown: seams.   Grey hatch: beam under the lid.   Dashed grey: trays."]
    for i, t in enumerate(lines):
        fig.text(0.03, (h3 - 9 - 13.5 * i) / H, t, fontsize=11.5, color=INK if i < len(lines) - 1 else "#59636f", va="center")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=120)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
