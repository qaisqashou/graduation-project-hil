# /// script
# dependencies = ["pillow", "numpy", "scipy", "scikit-image", "shapely", "fonttools", "uharfbuzz"]
# ///
"""Turns the university logo and the names into outlines that the printer can engrave into the lid.

uv run enclosure/src/lid_art.py        reads logo.jpg and the texts in params.py (LID), writes src/lid_art.json for box_lid.py

An outline is a list of points in mm from the middle of the logo or of the block of names. X runs right and y to the rear, as you read it from
the front. Everything inside an outline is engraved, its inner rings stay standing.

The logo has the shapes of the picture. Three things are different, because a 0.4 nozzle can't print hair-thin lines:
- standing lines and narrow gaps are at least LID.art_line wide: the molecule, the atom, some gaps between letters;
- the second blue wing shows only the main lines of its circuit, close to their real paths;
- the two antennae are a little thicker, and a few splinters are left out.
"""
import io
import json
import sys
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image
from scipy import ndimage
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import nearest_points, unary_union
from skimage.measure import find_contours

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import params as p

PICTURE, OUT, FONT, D = HERE.parent / "logo.jpg", HERE / "lid_art.json", "C:/Windows/Fonts/bahnschrift.ttf", p.LID
FINE, SLIT, SPOT = 0.02, 0.3, 0.8               # outlines may be this far off; engraved slits narrower than this are left out, and spots that are nowhere this wide
WEB, DEEP = 0.1, 5                              # see tied(): width of a web, and how far from the edge of an engraving the slicer still lays a brim
ANTENNAE, THICKER = (660, 318, 721, 398), 0.12  # where they are in the picture, and how much is added on each side

# The circuit wing in pixels of the picture: a line that divides it from the wing above it, its three corners, a point inside, and its main
# lines. "o": a round end. Some lines are moved a little, so they stay apart when they are as wide as the nozzle needs.
ABOVE = [(700, 397), (719, 396), (745, 365), (775, 330), (800, 305), (830, 288), (870, 265), (900, 245), (950, 218), (1000, 196), (1060, 172), (1100, 160), (1160, 150), (1160, 345), (700, 420)]
CORNERS, INSIDE = ((719.3, 404.2), (1147.5, 166), (945, 335.3)), (930, 280)
CIRCUIT = [("", [(768, 348), (782, 367)], ""), ("", [(781, 337), (787, 345), (791, 348)], "o"), ("", [(801, 322), (810, 328), (814, 333), (812, 341), (816, 352)], ""),
           ("", [(818, 308), (826, 315), (830, 319), (837, 320), (842, 328)], "o"), ("", [(845, 291), (850, 299), (853, 307)], "o"),
           ("", [(860, 281), (872, 302), (872, 308), (880, 319), (888, 321)], "o"), ("", [(872, 274), (878, 286), (887, 288), (891, 292), (897, 299)], "o"),
           ("", [(884, 268), (892, 279), (907, 283), (913, 282), (919, 284), (921, 288), (919, 298), (925, 307)], "o"), ("o", [(907, 314), (913, 325), (916, 337)], ""),
           ("", [(899, 258), (905, 271), (929, 276), (936, 287), (941, 293)], "o"), ("o", [(929, 321), (936, 319), (941, 315)], "o"),
           ("", [(911, 251), (922, 256), (927, 263), (935, 267), (950, 265), (970, 268), (984, 268), (993, 277)], ""), ("o", [(956, 279), (960, 283), (961, 289)], "o"),
           ("", [(929, 241), (938, 248), (942, 252), (950, 250), (962, 251), (968, 254)], "o"), ("", [(957, 225), (964, 236), (971, 238), (978, 246), (987, 248)], "o"),
           ("", [(974, 219), (981, 230), (985, 231), (993, 227)], "o"), ("", [(1003, 205), (1008, 216), (1007, 227), (1011, 236), (1009, 242), (1004, 245)], "o"),
           ("", [(1013, 202), (1022, 221), (1021, 229), (1030, 242)], ""), ("", [(1027, 196), (1034, 204), (1045, 207)], "o"), ("", [(1060, 182), (1071, 195), (1079, 207)], ""),
           ("", [(1075, 179), (1083, 192), (1090, 201)], ""), ("", [(1105, 169), (1115, 187)], "")]


def pieces(shape):
    return [g for g in getattr(shape, "geoms", [shape]) if isinstance(g, Polygon) and not g.is_empty]


def rings_to_shape(rings):
    """Rings inside rings: every second one is a hole."""
    shape = Polygon()
    for r in sorted((Polygon(r).buffer(0) for r in rings), key=lambda q: -q.area):
        shape = shape.symmetric_difference(r)
    return shape


def side(ring, a, b):
    """The shorter way along a closed ring of points between its points nearest to a and b."""
    i, j = (int(np.argmin(((ring - c) ** 2).sum(1))) for c in (a, b))
    there = ring[i:j + 1] if i <= j else np.vstack([ring[i:], ring[:j + 1]])
    back = ring[j:i + 1] if j <= i else np.vstack([ring[j:], ring[:i + 1]])
    return min(there, back[::-1], key=len)


def smooth(way, inside):
    """One side of the wing as a smooth curve. White lines that reach the edge make notches there. They don't count."""
    a = way[0]
    u = (way[-1] - a) / np.hypot(*(way[-1] - a))
    n = np.array((-u[1], u[0]))
    n *= np.sign((np.array(inside) - a) @ n)                                            # looks into the wing
    s, h = (way - a) @ u, (way - a) @ n
    keep = np.ones(len(s), bool)
    for _ in range(12):
        curve = np.polynomial.Polynomial.fit(s[keep], h[keep], 6)
        keep = h - curve(s) < 0.35
    t = np.linspace(0, s[-1], 60)
    return a + np.outer(t, u) + np.outer(curve(t), n)


def widen(shape, line):
    """Make standing lines and gaps narrower than `line` as wide as that. Inner corners stay as they are."""
    more = []
    for w in np.arange(0.1, line + 0.001, 0.1):
        narrow = shape.buffer(w / 2).buffer(-w / 2) - shape
        more += [q.buffer((line - w + 0.1) / 2) for q in pieces(narrow) if q.area > max(0.25, 1.5 * w * w)]
    return shape - unary_union(more)


def apart(shape, line):
    """Two engraved places keep at least `line` between them. Each of them gives half of what is missing."""
    some = pieces(shape)
    out = list(some)
    for i, a in enumerate(some):
        for j, b in enumerate(some[:i]):
            gap = a.distance(b)
            if gap < line - 0.02:
                out[i], out[j] = out[i] - b.buffer((line + gap) / 2), out[j] - a.buffer((line + gap) / 2)
    return unary_union(out)


def logo():
    picture = np.asarray(Image.open(PICTURE).convert("RGB")).astype(float)
    ink = ndimage.gaussian_filter(np.pad(1 - picture.min(2) / 255, 3), 0.7)             # each of the three colours has one channel near 0
    drawn = rings_to_shape([(x - 3, y - 3) for y, x in c] for c in find_contours(ink, 0.5) if len(c) > 5)
    x0, y0, x1, y1 = drawn.bounds
    mm = D.logo / (x1 - x0)

    def in_wing(q):
        c = q.representative_point()
        r, _, b = picture[round(c.y), round(c.x)]
        return b > 120 > r and Polygon(ABOVE).contains(q.centroid)
    cells = [q for q in pieces(drawn) if in_wing(q)]
    ring = np.array(max(pieces(unary_union(cells).buffer(6).buffer(-6)), key=lambda q: q.area).exterior.coords)
    a, b, c = CORNERS
    wing = Polygon(np.vstack([smooth(side(ring, *ends), INSIDE) for ends in ((a, b), (b, c), (c, a))])).buffer(0)
    half, dot = D.art_line / 2 / mm, D.art_dot / 2 / mm
    circuit = unary_union([g for first, way, last in CIRCUIT for g in
                           (LineString(way).buffer(half), *(Point(q).buffer(dot) for end, q in ((first, way[0]), (last, way[-1])) if end))])
    place = lambda s: affinity.scale(affinity.translate(s, -(x0 + x1) / 2, -(y0 + y1) / 2), mm, -mm, origin=(0, 0))
    thin = [q for q in pieces(drawn) if box(*ANTENNAE).contains(q)]
    others = [place(unary_union([q for q in pieces(drawn) if q not in cells + thin])), *(place(q).buffer(THICKER) for q in thin)]
    return unary_union([widen(unary_union(others), D.art_line), place(wing - circuit)])


# ------------------------------------------------------------------ names
def font(weight):
    data = io.BytesIO()
    instancer.instantiateVariableFont(TTFont(FONT), {"wght": weight, "wdth": 100}).save(data)
    return TTFont(io.BytesIO(data.getvalue())), hb.Font(hb.Face(data.getvalue()))


def curve(a, off, b):
    """Points along a quadratic curve."""
    return [tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * off[i] + t * t * b[i] for i in (0, 1)) for t in np.linspace(0, 1, 9)[1:]]


def glyph(face, name):
    pen, rings = DecomposingRecordingPen(face.getGlyphSet()), []
    face.getGlyphSet()[name].draw(pen)
    for what, points in pen.value:
        if what == "moveTo":
            rings.append([points[0]])
        elif what == "lineTo":
            rings[-1].append(points[0])
        elif what == "qCurveTo":
            *offs, end = points
            for i, off in enumerate(offs):
                stop = end if i == len(offs) - 1 else tuple((off[k] + offs[i + 1][k]) / 2 for k in (0, 1))
                rings[-1] += curve(rings[-1][-1], off, stop)
    turn = lambda r: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1]))
    solid = lambda way: unary_union([Polygon(r).buffer(0) for r in rings if len(r) > 2 and turn(r) * way > 0])
    return solid(-1) - solid(1)                                                         # TrueType: outer rings run clockwise


def line(text, high, fonts):
    """One line of text, `high` is the height of its capital letters. It starts at 0 and stands on 0."""
    (face, shaper), ways = fonts, []
    for kern in (True, False):
        words = hb.Buffer()
        words.add_str(text)
        words.guess_segment_properties()
        hb.shape(shaper, words, {"kern": kern, "liga": False})
        ways.append([(info.codepoint, step) for info, step in zip(words.glyph_infos, words.glyph_positions)])
    x, out = 0, []
    for (letter, closer), (_, plain), after in zip(*ways, text[1:] + " "):
        if not letter:
            raise ValueError(f"{FONT} misses a letter of {text!r}")
        out.append(affinity.translate(glyph(face, face.getGlyphName(letter)), x + closer.x_offset, closer.y_offset))
        x += (plain if after in ".:" else closer).x_advance                             # moved closer, a dot would touch the letter before it
    return affinity.scale(unary_union(out), *[high / face["OS/2"].sCapHeight] * 2, origin=(0, 0))


def names():
    bold, normal, y, out = font(700), font(600), 0, []
    for i, (text, high, above) in enumerate(D.names):
        row = line(text, high, normal if i else bold)
        y -= above + high
        out.append(affinity.translate(row, -(row.bounds[0] + row.bounds[2]) / 2, y))
    return affinity.translate(unary_union(out), 0, -y / 2)                              # from the top of the first line to the foot of the last one


def tied(shape):
    """Islands such as the inner parts of a B stand alone in the first layer, and Bambu Studio lays a brim around them where the edge of the
    letter is more than 5 away. That plastic would stay in the letter. A web ties these islands to the plate. It is much too thin to be
    printed, but the slicer then sees no island."""
    webs = []
    for q in pieces(shape):
        middle = Polygon(q.exterior).buffer(-DEEP)
        for island in map(Polygon, q.interiors):
            if island.distance(middle) < p.PRINTER.brim + 0.5:
                a, b = (np.array(c.coords[0]) for c in nearest_points(island, q.exterior))
                more = (b - a) / np.hypot(*(b - a)) * 0.2
                webs.append(LineString([a - more, b + more]).buffer(WEB / 2, cap_style="flat"))
    return shape - unary_union(webs), len(webs)


def printable(shape):
    clean = apart(apart(shape, D.art_line), D.art_line).buffer(-SLIT / 2).buffer(SLIT / 2, join_style="mitre")
    return MultiPolygon([q for q in pieces(clean.simplify(FINE)) if not q.buffer(-SPOT / 2).is_empty])


if __name__ == "__main__":
    data = {}
    for what, shape in (("logo", printable(logo())), ("names", printable(names()))):
        shape, webs = tied(shape)
        data[what] = [[[(round(x, 3), round(y, 3)) for x, y in r.coords[:-1]] for r in (q.exterior, *q.interiors)] for q in pieces(shape)]
        narrow = [q for q in pieces(shape.buffer(D.art_line * 0.45).buffer(-D.art_line * 0.45) - shape) if q.area > 0.3]
        x0, y0, x1, y1 = shape.bounds
        print(f"{what}: {x1 - x0:.1f} x {y1 - y0:.1f}, {len(data[what])} pieces, {sum(len(r) for q in data[what] for r in q)} points, {shape.area:.0f} mm² engraved, {webs} thin webs, "
              f"{len(narrow)} standing places narrower than {D.art_line * 0.9:g}: {[(round(q.centroid.x, 1), round(q.centroid.y, 1), round(q.area, 2)) for q in narrow][:12]}")
    OUT.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
