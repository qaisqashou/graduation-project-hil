"""The team's real parts for the 3D pictures: simple solid shapes, with the team's own photos on everything that looks up.

Shapes and heights are LOOK in params.py, read from photos. So they only show how a part looks, and prove nothing about the fit.
Each photo was taken by a phone above the board. A tall part leans away from the phone in it, so every point is looked up where the phone
saw it. First write the photos with: python enclosure/src/read_photo.py flat
"""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_kit as K
import layout as L

p, M = L.p, L.p.LOOK.margin
PHOTOS = Path(__file__).resolve().parents[1] / "out/04_visuals/parts_in_box/photos"
THICK = p.MOUNT.board                                                # thickness of a board
COLOR = {"black": "#1b1b1e", "relay": "#3d3a38", "slate": "#343a48", "metal": "#9fa4ab", "green": "#5f9f57", "blue": "#1f55c4", "yellow": "#d9b414", "silver": "#c4c8ce",
         "purple": "#4a3247", "sky": "#1b93dc", "navy": "#1d5c94", "lamp": "#2f9e4f", "resistor": "#2a86c0", "gold": "#caa23c", "red": "#d2422a", "white": "#eceae4"}
EDGE = {"aurelia": "#1f6b4a", "detector": "#1f6b4a", "relay": "#173a7a", "arduino": "#1c5f8f", "breadboard": "#eceae4", "display": "#4c7d4e"}


def with_photo(name, rough=0.5):
    """A material with the straightened photo of a part."""
    m = bpy.data.materials.new(f"photo of {name}")
    nodes, links = m.node_tree.nodes, m.node_tree.links
    picture, s = nodes.new("ShaderNodeTexImage"), nodes["Principled BSDF"].inputs
    picture.image, picture.extension = bpy.data.images.load(str(PHOTOS / f"{name}.jpg"), check_existing=True), "EXTEND"
    links.new(picture.outputs["Color"], s["Base Color"])
    s["Roughness"].default_value = rough
    return m


class Relief:
    """One board as a single object. x runs right, y to the rear, h up from the top of the board, in mm."""

    def __init__(self, name, size):
        self.name, self.size = name, size
        self.cx, self.cy, self.high = getattr(p.LOOK.camera, name)
        self.points, self.faces, self.paint, self.smooth, self.wires = [], [], [], [], []

    def true(self, x, y, h):
        """Where a point stands, from the place where the photo shows it."""
        k = (self.high - h) / self.high
        return self.cx + (x - self.cx) * k, self.cy + (y - self.cy) * k

    def seen(self, x, y, h):
        k = self.high / (self.high - h)
        return self.cx + (x - self.cx) * k, self.cy + (y - self.cy) * k

    def solid(self, points, faces, color, smooth=False):
        n = len(self.points)
        self.points += points
        self.faces += [[n + i for i in f] for f in faces]
        self.paint += [color] * len(faces)
        self.smooth += [smooth] * len(faces)

    def block(self, x0, x1, y0, y1, h0, h1, color):
        """A box in true positions."""
        q = [(x, y, h) for h in (h0, h1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        self.solid(q, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], color)

    def area(self, x0, x1, y0, y1, h):
        (a, c), (b, d) = self.true(x0, y0, h), self.true(x1, y1, h)
        return a, b, c, d

    # ---------------------------------------------------------------- the shapes of LOOK, with the place where the photo shows their top
    def box(self, color, x0, x1, y0, y1, h):
        self.block(*self.area(x0, x1, y0, y1, h), 0, h, color)

    def open(self, color, x0, x1, y0, y1, h, wall=1.3, floor=2.5):
        a, b, c, d = self.area(x0, x1, y0, y1, h)
        self.block(a, b, c, d, 0, floor, color)
        for area in ((a, b, c, c + wall), (a, b, d - wall, d), (a, a + wall, c + wall, d - wall), (b - wall, b, c + wall, d - wall)):
            self.block(*area, floor, h, color)

    def can(self, color, x, y, r, h, n=36):
        cx, cy = self.true(x, y, h)
        r *= (self.high - h) / self.high
        ring = [(cx + r * cos(2 * pi * i / n), cy + r * sin(2 * pi * i / n)) for i in range(n)]
        q = [(a, b, 0) for a, b in ring] + [(a, b, h) for a, b in ring]
        self.solid(q, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], color, True)
        self.solid([(a, b, 0) for a, b in ring] + [(a, b, h) for a, b in ring], [tuple(range(n))[::-1], tuple(range(n, 2 * n))], color)

    def lying(self, color, x0, x1, y0, y1, h, along_x, n=32):
        """A round part on its side. Its top is at h."""
        a, b, c, d = self.area(x0, x1, y0, y1, h * 0.7)
        side = (d - c if along_x else b - a) / 2
        up = min(side, h / 2)
        q = []
        for end in ((a, b) if along_x else (c, d)):
            for i in range(n):
                s, t = side * cos(2 * pi * i / n), h - up + up * sin(2 * pi * i / n)
                q.append((end, (c + d) / 2 + s, t) if along_x else ((a + b) / 2 + s, end, t))
        self.solid(q, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], color, True)
        self.solid(q, [tuple(range(n))[::-1], tuple(range(n, 2 * n))], color)

    def rod(self, color, x0, x1, y0, y1, h):
        self.lying(color, x0, x1, y0, y1, h, x1 - x0 > y1 - y0)

    def drum(self, color, x0, x1, y0, y1, h):
        self.lying(color, x0, x1, y0, y1, h, x1 - x0 < y1 - y0)

    def disc(self, color, x0, x1, y0, y1, h, n=24, rings=14):
        """An upright round disc with soft edges."""
        a, b, c, d = self.area(x0, x1, y0, y1, h / 2)
        q = [((a + b) / 2 + (b - a) / 2 * sin(pi * j / rings) * cos(2 * pi * i / n), (c + d) / 2 + (d - c) / 2 * sin(pi * j / rings) * sin(2 * pi * i / n),
              h / 2 + h / 2 * cos(pi * j / rings)) for j in range(1, rings) for i in range(n)]
        top, low, last = len(q), len(q) + 1, (rings - 2) * n
        q += [((a + b) / 2, (c + d) / 2, h), ((a + b) / 2, (c + d) / 2, 0)]
        f = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(rings - 2) for i in range(n)]
        f += [(top, i, (i + 1) % n) for i in range(n)] + [(low, last + (i + 1) % n, last + i) for i in range(n)]
        self.solid(q, f, color, True)

    def fin(self, color, x0, y0, x1, y1, h, wall=1.1):
        (a, c), (b, d) = self.true(x0, y0, h), self.true(x1, y1, h)
        long = ((b - a) ** 2 + (d - c) ** 2) ** 0.5
        s, t = -(d - c) / long * wall / 2, (b - a) / long * wall / 2
        q = [(x, y, z) for z in (0, h) for x, y in ((a + s, c + t), (a - s, c - t), (b - s, d - t), (b + s, d + t))]
        self.solid(q, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], color)

    def pins(self, color, x0, x1, y0, y1, nx, ny, h, half=0.32):
        for i in range(nx):
            for j in range(ny):
                x, y = self.true(x0 + (x1 - x0) * i / max(nx - 1, 1), y0 + (y1 - y0) * j / max(ny - 1, 1), h)
                self.block(x - half, x + half, y - half, y + half, 0, h, color)

    def wire(self, color, *points):
        self.wires.append((color, [(*self.true(x, y, h), h) for x, y, h in points]))

    def add(self, shapes):
        """Shapes as LOOK lists them: 'box black': [...]."""
        for key, items in shapes.items():
            shape, color = key.split()
            for item in items:
                getattr(self, shape)(color, *item)

    def repeat(self, times, dx, dy, shapes):
        """A group that stands several times on the board, at a real distance."""
        first = len(self.points), len(self.faces)
        self.add(shapes)
        points, faces, paint, smooth = self.points[first[0]:], self.faces[first[1]:], self.paint[first[1]:], self.smooth[first[1]:]
        for i in range(1, times):
            more = len(self.points) - first[0]
            self.points += [(x + dx * i, y + dy * i, h) for x, y, h in points]
            self.faces += [[k + more for k in f] for f in faces]
            self.paint += paint
            self.smooth += smooth

    def build(self, where):
        """The finished object. where: matrix in mm, from the board to the box."""
        (w, d), data = self.size, bpy.data.meshes.new(self.name)
        data.from_pydata([[v * K.MM for v in q] for q in self.points], [], self.faces)
        work = bmesh.new()
        work.from_mesh(data)
        bmesh.ops.recalc_face_normals(work, faces=work.faces)
        work.to_mesh(data)
        work.free()
        colors = sorted(set(self.paint))
        data.materials.append(with_photo(self.name))
        for c in colors:
            data.materials.append(K.paint(f"{self.name} {c}", EDGE[self.name] if c == "edge" else COLOR[c], 0.45, soft_edge=0.25))
        uv = data.uv_layers.new(name="photo")
        for face, color, smooth in zip(data.polygons, self.paint, self.smooth):
            face.material_index = 0 if face.normal.z > 0.35 and color not in ("gold", "red") else 1 + colors.index(color)
            face.use_smooth = smooth
            for i in face.loop_indices:
                x, y = self.seen(*self.points[data.loops[i].vertex_index])
                uv.data[i].uv = (x + M) / (w + 2 * M), (y + M) / (d + 2 * M)
        o = bpy.data.objects.new(self.name, data)
        bpy.context.scene.collection.objects.link(o)
        for color, points in self.wires:
            K.cable(points, 2.1, K.paint(f"{self.name} wire", COLOR[color], 0.5), 6).parent = o
        o.matrix_world = Matrix.Translation(where.translation * K.MM) @ where.to_3x3().to_4x4()
        bpy.context.view_layer.update()
        return o


def board(name):
    """One of the five boards, in its place on the tray."""
    size = getattr(p, name.upper()).size
    r, (x, y) = Relief(name, size), getattr(p.PLACE, name)[:2]
    if name == "breadboard":
        high = p.BREADBOARD.height
        r.cx, r.cy, r.high = r.cx, r.cy, r.high + high                               # its photo was straightened at its top
        r.seen = lambda x, y, h: (x, y)
        r.block(0, size[0], 0, size[1], 0, high, "edge")
        return r.build(Matrix.Translation((x, y, L.heights(p.PLACE)[0])))
    r.block(0, size[0], 0, size[1], -THICK, 0, "edge")
    r.add(getattr(p.LOOK, name))
    for (times, dx, dy), shapes in ([p.LOOK.repeat[name]] if name in p.LOOK.repeat else ()):
        r.repeat(times, dx, dy, shapes)
    return r.build(Matrix.Translation((x, y, L.heights(p.PLACE)[2])))


def display(lit=False):
    """The display card on its four posts, seen from the front. lit: with the text that it shows in the bench video."""
    D, h, (w, d) = p.DISPLAY, p.DISPLAY.heights, p.DISPLAY.card
    up = lambda a, b, c, e: (a, b, d - e, d - c)                                     # its positions run down
    r = Relief("display", (w, d))
    r.block(0, w, 0, d, -THICK, 0, "edge")
    r.block(*up(*D.screen_board), 0, h.screen_board, "edge")
    (a, b, c, e), (f, g, i, j) = up(*D.frame), up(*D.glass)
    for area in ((a, b, c, i), (a, b, j, e), (a, f, i, j), (g, b, i, j)):
        r.block(*area, h.screen_board, h.frame, "black")
    r.block(f, g, i, j, h.screen_board, h.glass, "black")
    body, cap = D.button_width
    for x, y in D.buttons:
        r.block(x - body / 2, x + body / 2, d - y - body / 2, d - y + body / 2, 0, 3.5, "metal")
        r.can("red", *r.seen(x, d - y, h.buttons), cap / 2, h.buttons)
    for area in (D.pins_right, D.pins_left):
        r.block(*up(*area), -10, -THICK, "black")
    (x, z), y = L.on_front(p.PLACE, 0, d), p.FRONT.stand - p.BOX.wall
    o = r.build(Matrix.Translation((x, y, z)) @ Matrix.Rotation(radians(90), 4, "X"))
    if lit:
        blue, text = K.paint("lit glass", "#1f3fe0", 0.3), K.paint("lit text", "#eef4ff", 0.4)
        for m, strength in ((blue, 0.55), (text, 1.0)):
            s = m.node_tree.nodes["Principled BSDF"].inputs
            s["Emission Color"].default_value, s["Emission Strength"].default_value = s["Base Color"].default_value, strength
        face = bpy.data.fonts.load("C:/Windows/Fonts/consola.ttf", check_existing=True)
        glass = K.box(x + f, x + g, y - h.glass - 0.1, y - h.glass, z + i, z + j, blue)
        letters = []
        for k, line in enumerate((" THURSDAY 07:20 ", " MACHINE  READY ")):
            bpy.ops.object.text_add(location=[v * K.MM for v in (x + f + 1.9, y - h.glass - 0.25, z + j - 6.5 - 7 * k)], rotation=(radians(90), 0, 0))
            t = bpy.context.object
            t.data.body, t.data.font, t.data.size = line, face, 7.2 * K.MM
            t.data.materials.append(text)
            letters.append(t)
        bpy.context.view_layer.update()
        for child in (glass, *letters):
            child.parent, child.matrix_parent_inverse = o, o.matrix_world.inverted()
    return o
