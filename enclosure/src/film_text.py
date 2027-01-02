"""The text layer of the assembly film: background, step number, title, names, sizes, arrows and the round detail picture.

Input is a picture of film_stage.py (transparent background) and the facts that it wrote beside it. film_book.py uses this for the storyboard.
The arrows belong only to the storyboard: in the film the parts really move.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import film_plan as F

W, H = F.SIZE
INK, SOFT, BLUE, RED, WAIT = "#1d2430", "#5b6573", "#2f7de1", "#c62828", "#a9b2bd"
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
EDGE = 72                                                             # free border around all text


@lru_cache(None)
def font(size, weight=400):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([weight, 100])
    return f


@lru_cache(None)
def backdrop(w=W, h=H):
    """A light, round studio background."""
    x, y = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h))
    r = np.clip(np.hypot((x - 0.5) * 1.1, y - 0.55) / 0.75, 0, 1)[..., None] ** 1.6
    a, b = np.array([250, 251, 252.0]), np.array([212, 217, 223.0])
    soft = a * (1 - r) + b * r + np.random.default_rng(1).uniform(-0.5, 0.5, (h, w, 1))      # a little noise, so no bands are seen
    return Image.fromarray(np.clip(soft, 0, 255).astype("uint8")).convert("RGBA")


def inside(a, b, box, more=5):
    """Does a line from a to b run through a box?"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    q = a + (b - a) * np.linspace(0, 1, max(int(np.linalg.norm(b - a) / 4), 2))[:, None]
    return bool(((q[:, 0] > box[0] - more) & (q[:, 0] < box[2] + more) & (q[:, 1] > box[1] - more) & (q[:, 1] < box[3] + more)).any())


def far(a, b, p):
    """How far a point is from the line from a to b, in pixels."""
    a, b, p = (np.asarray(v, float) for v in (a, b, p))
    return float(np.linalg.norm(a + (b - a) * np.clip(np.dot(p - a, b - a) / max(np.dot(b - a, b - a), 1e-9), 0, 1) - p))


def crossing(a, b, c, d):
    """Do two lines cross?"""
    side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0


class Layer:
    """Draws on one picture. Every text, line and dot keeps its place, so overlaps are found. Without a picture it only measures."""

    def __init__(self, picture=None):
        self.im = Image.alpha_composite(backdrop(), picture.convert("RGBA")) if picture else None
        self.pen = ImageDraw.Draw(Image.new("RGBA", (8, 8)))                                      # only measures
        self.boxes, self.lines, self.dots, self.ways = [], [], [], []

    def draw(self, work, soft=1):
        """Draw something twice as large and bring it down, so lines are smooth."""
        if self.im is None:
            return
        sheet = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
        work(ImageDraw.Draw(sheet))
        self.im = Image.alpha_composite(self.im, sheet.resize((W, H), Image.LANCZOS))

    def write(self, x, y, text, size, weight=400, color=INK, anchor="la", halo=3, name=None):
        f = font(size, weight)
        box = self.pen.textbbox((x, y), text, font=f, anchor=anchor)
        if self.im is not None:
            ImageDraw.Draw(self.im).text((x, y), text, font=f, fill=color, anchor=anchor, stroke_width=halo, stroke_fill="#f4f6f8")
        self.boxes.append((name or text, box))
        return box

    def title(self, scene):
        number = F.STEPS.index(scene.key) + 1 if scene.key in F.STEPS else None
        y = H - EDGE - (44 if scene.sub else 0)
        if self.im is not None:
            wide = max(font(58, 600).getlength(scene.title), font(31, 350).getlength(scene.sub)) + 60                   # a soft light patch, so the text stays clear on dark parts
            patch = Image.new("L", (W // 4, H // 4), 0)
            ImageDraw.Draw(patch).rounded_rectangle((-60, (y - 110) // 4, (EDGE + wide) // 4, H // 4 + 60), 30, fill=200)
            glow = Image.new("RGBA", (W, H), (226, 230, 234, 0))
            glow.putalpha(patch.filter(ImageFilter.GaussianBlur(24)).resize((W, H), Image.BICUBIC))
            self.im = Image.alpha_composite(self.im, glow)
        if scene.sub:
            self.write(EDGE + 22, H - EDGE, scene.sub, 31, 350, SOFT, "ls", name="title")
        box = self.write(EDGE + 22, y, scene.title, 58, 600, INK, "ls", name="title")
        top = box[1]
        if number:
            top = self.write(EDGE + 22, y - 62, f"STEP {number} OF {len(F.STEPS)}", 25, 600, BLUE, "ls", name="title")[1]
        self.draw(lambda d: d.rectangle((EDGE * 2, (top - 2) * 2, EDGE * 2 + 10, (H - EDGE + 7) * 2), fill=BLUE))
        if number:
            wide, gap = 32, 8
            x0 = W - EDGE - len(F.STEPS) * (wide + gap) + gap

            def bars(d):
                for i in range(len(F.STEPS)):
                    x = x0 + i * (wide + gap)
                    d.rounded_rectangle((x * 2, (H - EDGE - 6) * 2, (x + wide) * 2, (H - EDGE) * 2), 6, fill=BLUE if i == number - 1 else INK if i < number - 1 else WAIT)
            self.draw(bars)
            self.boxes.append(("progress", (x0, H - EDGE - 6, W - EDGE, H - EDGE)))

    def label(self, text, small, at, spot):
        """The name stands on a thin line, the line runs to a dot on the part."""
        u, v, (x, y) = spot[0] * W, spot[1] * H, (at[0] * W, at[1] * H)
        me = f"{text} at {spot[0]:.2f}, {spot[1]:.2f}"
        wide = max(self.pen.textlength(text, font=font(32, 600)), self.pen.textlength(small, font=font(25, 350)) if small else 0)
        a, b = u - wide / 2, u + wide / 2
        start = b + 6 if x > u else a - 6
        color = RED if "220 V" in small or text == "Mains cable" else INK

        def lines(d):
            for color2, wide2 in (("#f4f6f8", 9), (INK, 4)):
                d.line(((a - 6) * 2, v * 2, (b + 6) * 2, v * 2), fill=color2, width=wide2)
                d.line((start * 2, v * 2, x * 2, y * 2), fill=color2, width=wide2)
            d.ellipse((x * 2 - 15, y * 2 - 15, x * 2 + 15, y * 2 + 15), fill="#ffffff")
            d.ellipse((x * 2 - 11, y * 2 - 11, x * 2 + 11, y * 2 + 11), fill=BLUE)
        self.draw(lines)
        self.lines.append((me, (start, v), (x, y)))
        self.dots.append((me, (x, y)))
        self.write(a, v - 9, text, 32, 600, INK, "ls", name=me)
        if small:
            self.write(a, v + 9, small, 25, 350, color if color == RED else SOFT, "la", name=me)

    def size(self, text, a, b, c, e):
        """A dimension line with two arrows."""
        q = [np.array(p) * (W, H) for p in (a, b, c, e)]
        way = (q[3] - q[2]) / max(np.linalg.norm(q[3] - q[2]), 1e-6)
        side = np.array([-way[1], way[0]])

        def lines(d):
            for p, o in ((q[0], q[2]), (q[1], q[3])):
                out = (o - p) / max(np.linalg.norm(o - p), 1e-6)
                d.line((*(p + out * 6) * 2, *(o + out * 10) * 2), fill=(47, 125, 225, 150), width=3)
            d.line((*q[2] * 2, *q[3] * 2), fill=BLUE, width=5)
            for p, s in ((q[2], 1), (q[3], -1)):
                d.polygon([tuple(p * 2), tuple((p + way * s * 17 + side * 6) * 2), tuple((p + way * s * 17 - side * 6) * 2)], fill=BLUE)
        self.draw(lines)
        self.lines += [(text, q[2], q[3]), (text, q[0], q[2]), (text, q[1], q[3])]
        m = (q[2] + q[3]) / 2
        x0, y0, x1, y1 = self.pen.textbbox(tuple(m), text, font=font(32, 600), anchor="mm")
        self.draw(lambda d: d.rounded_rectangle(((x0 - 10) * 2, (y0 - 8) * 2, (x1 + 10) * 2, (y1 + 8) * 2), 14, fill=(247, 249, 250, 245)))
        self.write(*m, text, 32, 600, BLUE, "mm", halo=0)

    def arrow(self, points):
        """The real way of a part, from where it is to where it goes. Only in the storyboard."""
        q = np.array(points) * (W, H)
        far = np.linalg.norm(q[-1] - q, axis=1)
        if far.max() < 34:
            return
        k = max(int(np.nonzero(far > 30)[0][-1]), 0)                                        # the head takes the last 30 pixels
        b = q[-1]
        way = (b - q[k]) / np.linalg.norm(b - q[k])
        side, line = np.array([-way[1], way[0]]), [tuple(p * 2) for p in (*q[:k + 1], b - way * 20)]

        def lines(d):
            for color, wide, more in (("#ffffff", 20, 5), (BLUE, 10, 0)):
                d.line(line, fill=color, width=wide, joint="curve")
                d.polygon([tuple((b + way * more) * 2), tuple((b - way * (30 + more * 0.6) + side * (15 + more)) * 2), tuple((b - way * (30 + more * 0.6) - side * (15 + more)) * 2)], fill=color)
        self.draw(lines)
        self.ways += [("the arrow of a movement", a, c) for a, c in zip(q, q[1:])]

    def inset(self, picture, words, at, middle, r=176):
        """A round close-up with a white ring, and a thin line to the place that it shows."""
        x, y = at[0] * W, at[1] * H
        cx, cy = middle[0] * W, middle[1] * H
        way = np.array([x - cx, y - cy]) / max(np.hypot(x - cx, y - cy), 1e-6)
        self.boxes.append(("detail picture", (cx - r, cy - r, cx + r, cy + r)))
        self.lines.append(("detail picture", np.array([cx, cy]) + way * r, np.array([x, y]) - way * 30))
        self.write(cx, cy + r + 18, words, 27, 600, INK, "ma", name="detail picture")
        if self.im is None:
            return
        near = Image.alpha_composite(backdrop(640, 640), picture.convert("RGBA").resize((640, 640))).resize((2 * r, 2 * r), Image.LANCZOS)
        mask = Image.new("L", (8 * r, 8 * r), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 8 * r - 1, 8 * r - 1), fill=255)
        mask = mask.resize((2 * r, 2 * r), Image.LANCZOS)
        shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(shade).ellipse((cx - r - 4, cy - r + 6, cx + r + 4, cy + r + 18), fill=(29, 36, 48, 95))
        self.im = Image.alpha_composite(self.im, shade.filter(ImageFilter.GaussianBlur(14)))

        def lines(d):
            d.line((*(np.array([cx, cy]) + way * r) * 2, *(np.array([x, y]) - way * 30) * 2), fill=INK, width=4)
            d.ellipse(((x - 30) * 2, (y - 30) * 2, (x + 30) * 2, (y + 30) * 2), outline=INK, width=5)
            d.ellipse(((cx - r - 7) * 2, (cy - r - 7) * 2, (cx + r + 7) * 2, (cy + r + 7) * 2), fill="#ffffff")
        self.draw(lines)
        self.im.paste(near, (int(cx - r), int(cy - r)), mask)

    def clashes(self):
        """What leaves the picture, and what touches: words on words, a line or an arrow through words, a line through the dot of another name, and lines that cross."""
        out = [f"'{n}' leaves the picture" for n, b in self.boxes if b[0] < 20 or b[1] < 20 or b[2] > W - 20 or b[3] > H - 20]
        out += [f"the dot of '{n}' leaves the picture" for n, p in self.dots if not (10 < p[0] < W - 10 and 10 < p[1] < H - 10)]
        out += [f"the line of '{n}' leaves the picture" for n, a, b in self.lines if n.endswith(" mm") and not all(8 < p[0] < W - 8 and 8 < p[1] < H - 8 for p in (a, b))]
        for i, (n, a) in enumerate(self.boxes):
            out += [f"'{n}' on '{m}'" for m, b in self.boxes[i + 1:] if n != m and a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]]
            out += [f"the line of '{m}' runs through '{n}'" for m, p, q in self.lines if n != m and inside(p, q, a)]
            out += [f"{m} runs through '{n}'" for m, p, q in self.ways if inside(p, q, a, 0)]
        for i, (n, a, b) in enumerate(self.lines):
            out += [f"the line of '{n}' runs through the dot of '{m}'" for m, p in self.dots if n != m and far(a, b, p) < 16]
            out += [f"the lines of '{n}' and '{m}' cross" for m, c, d in self.lines[i + 1:] if n != m and crossing(a, b, c, d)]
        return list(dict.fromkeys(out))


def compose(layer, scene, info, near=None, arrows=True):
    """Puts all words, lines and arrows of one moment on a layer."""
    if arrows:
        for _, points in info["arrows"]:
            layer.arrow(points)
    for q, (_, a, b, c, e, on) in zip(scene.sizes, info["sizes"], strict=True):
        if on:
            layer.size(f"{q.text} mm", a, b, c, e)
    if "inset" in info:
        layer.inset(near, scene.inset[3], info["inset"][1], scene.inset[4])
    for q, (_, _, at, _, on) in zip(scene.labels, info["labels"], strict=True):                # words and spots come from the plan, only the point on the part comes from Blender
        if on:
            layer.label(q.text, q.small, at, q.spot)
    if scene.title:
        layer.title(scene)
    return layer


def paint(scene, i, info, folder, arrows=True):
    """One finished picture: PIL image, and the list of clashes."""
    near = Image.open(Path(folder) / f"{scene.key}_{i}_inset.png") if "inset" in info else None
    layer = compose(Layer(Image.open(Path(folder) / f"{scene.key}_{i}.png").resize((W, H), Image.LANCZOS)), scene, info, near, arrows)
    return layer.im.convert("RGB"), layer.clashes()
