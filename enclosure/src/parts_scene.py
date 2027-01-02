"""The fitted box in Blender for pictures: the models of the real prints, with the team's real parts in them.

What can be shown or hidden has a name. On top of the names in box_together.py there are: 'real aurelia', 'real detector', 'real relay', 'real arduino',
'real breadboard', 'real display', the screws that the team puts through its own holes ('board screw aurelia 1' ...), and the pieces of holders.py.
"""
import sys
from math import radians
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Matrix, Vector

import blender_kit as K
import box_together as T
import holders as H
import real_parts as R
from concept_pictures import bring_in, look

p, L = T.p, T.L
PARTS = ("aurelia", "detector", "relay", "arduino", "breadboard")
BLOCKS = (p.AURELIA.name, p.DETECTOR.name, p.RELAY.name, "Arduino Mega", "Breadboard", "display card")             # plain blocks of the CAD model, never shown
PRINT, TRAY, RED = "#85888b", "#a6aaae", "#c62828"                                          # the lab's grey PLA on the team's photos; the trays lighter, so the boards stand out; the cover
HOLD, PAD, SUPPORT = "#2f7de1", "#f08c1e", "#35a05a"                                        # marks: keeps a part in place, pad it stands on, support without a screw
BOARD = L.heights(p.PLACE)[2]
MARKS = {"left": list(H.left_marks()), "right": list(H.right_marks()), "front": list(H.front_marks())}          # the pieces of holders.py
DESK = -p.BOX.floor - p.BOX.foot


def family(o):
    return (o, *o.children_recursive)


def copy_to(o, by, name):
    """A second one of a part, moved by mm."""
    bpy.context.view_layer.update()
    top = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(top)
    for c in family(o):
        if c.type == "MESH":
            new = c.copy()
            new.data = c.data.copy()
            bpy.context.scene.collection.objects.link(new)
            new.parent = None
            new.matrix_world = Matrix.Translation(Vector(by) * K.MM) @ c.matrix_world
            keep = new.matrix_world.copy()
            new.parent = top
            new.matrix_world = keep
    return top


def paints():
    metal, nylon = K.paint("zinc", "#b9bec5", 0.32, soft_edge=0.2), K.paint("nylon", "#f6f3ea", 0.5, soft_edge=0.2)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.55
    return {"print": K.paint("grey PLA", PRINT, 0.62, soft_edge=0.5), "tray": K.paint("trays", TRAY, 0.62, soft_edge=0.4), "red": K.paint("cover", RED, 0.5, soft_edge=0.5),
            "metal": metal, "nylon": nylon,
            "black": K.paint("black", "#1d1f22", 0.45, soft_edge=0.4), "hold": K.paint("hold", HOLD, 0.5, soft_edge=0.3), "pad": K.paint("pad", PAD, 0.5, soft_edge=0.3),
            "support": K.paint("support", SUPPORT, 0.5, soft_edge=0.3), "usb": K.paint("usb plug", "#2a4f9c", 0.35, soft_edge=0.6), "brass": K.paint("brass", "#b98a3a", 0.4)}


def board_screws():
    """Board, place on the board, nylon or metal: the screws that go through the team's own holes."""
    a, d, r = p.AURELIA.holes, p.DETECTOR.holes, [q for q in p.RELAY.holes if q[0] > 90]
    return [("aurelia", q, "nylon") for q in a] + [("detector", q, "nylon") for q in d] + [("relay", q, "metal") for q in r]


class Scene:
    def __init__(self, folder, lit=False):
        K.new_scene()
        self.folder, self.ink = Path(folder), paints()
        ink, self.parts = self.ink, {}
        parts = self.parts
        for m in (T.fitted_box, *H.ALL):
            parts |= bring_in(m(), folder)
        for name, o in parts.items():
            look(o, ink[self.color(name)])
        for name in PARTS:
            parts[f"real {name}"] = R.board(name)
        parts["real display"] = R.display(lit)
        sx, sy = H.R.clamp_screw(0)
        ax, ay = p.PLACE.arduino
        for i, (name, (x, y), kind) in enumerate(board_screws()):
            px, py = getattr(p.PLACE, name)[:2]
            s = copy_to(parts["clamp screw 1"], (px + x - ax - sx, py + y - ay - sy, -p.MOUNTS.clamp[0]), f"board screw {name} {i}")
            look(s, ink[kind])
            parts[s.name] = s
        self.camera = K.stage((0, 0, 0), (0, -900, 900), 60, DESK, 0.75, plain=True)
        self.target, self.desk = bpy.data.objects["aim"], bpy.data.objects["Plane"]
        self.extra = []

    @staticmethod
    def color(name):
        if "screw" in name:
            return "nylon" if name == f"cover screw 1" else "metal"
        if "nut" in name and name != "gland nut":
            return "brass"
        if name in ("cable gland", "gland nut", "5 V jack"):
            return "black"
        if name == "USB plug":
            return "usb"
        if name in ("mains cover", "gland plate"):
            return "red"
        return "tray" if "tray" in name or "clamp" in name or name.split()[0] in PARTS or name == "cover blocks" else "print"

    def show(self, *names, extra=False):
        """Show only these parts. extra: the cables too."""
        for name, o in self.parts.items():
            for c in family(o):
                c.hide_render = name not in names
        for o in self.extra:
            o.hide_render = not extra

    def box(self, *without):
        """Everything of the fitted box whose name starts with none of these words."""
        pieces = [n for m in MARKS.values() for n in m] + ["left tray, rest", "right tray, rest", "display front, rest"]
        return [n for n in self.parts if n not in pieces and n not in BLOCKS and not n.startswith(tuple(without) or ("-",))]

    def tray(self, side):
        """One tray in its pieces, with its legs."""
        return [f"{side} tray, rest", *MARKS[side], *self.names(f"{side} leg")]

    def paint(self, color, *names):
        for name in names:
            look(self.parts[name], self.ink[color])

    def names(self, *starts):
        return [n for n in self.parts if n.startswith(starts)]

    def view(self, aim, away, lens=60, wide=None, floor=DESK):
        """Camera. wide: no perspective, this many mm from left to right. floor: height of the desk."""
        c = self.camera
        self.target.location, c.location = Vector(aim) * K.MM, (Vector(aim) + Vector(away)) * K.MM
        c.data.type = "ORTHO" if wide else "PERSP"
        c.data.lens, self.desk.location.z = lens, floor * K.MM
        c.data.clip_start, c.data.clip_end = 0.01, 20
        if wide:
            c.data.ortho_scale = wide * K.MM
        bpy.context.view_layer.update()

    def shoot(self, size, samples):
        file = self.folder / "shot.png"
        K.render(file, size, samples)
        return K.on_color(file)

    def at(self, point, size):
        return K.on_picture(self.camera, point, size)

    # ---------------------------------------------------------------- cables outside the box, only to show where they go
    def cables(self, mains=True, usb=True, five=True):
        X, Y, _ = L.INSIDE
        place, black, blue = p.PLACE, self.ink["black"], self.ink["usb"]
        before = set(bpy.data.objects)
        if mains:
            g, z, (ax, ay), (a, b, c, d, h) = place.gland, p.MAINS.height, place.aurelia, p.AURELIA.blocks.power_input
            green = K.paint("plug", R.COLOR["green"], 0.45, soft_edge=0.3)
            K.box(ax + a - 1, ax + b + 1, ay + c + 2, ay + d + 2, BOARD + 7, BOARD + h - 2, green)                  # a plug on Power Input
            K.cable([(g, ay + d + 1, z + 3), (g, Y - 40, z), (g, Y + 62, z), (g - 12, Y + 96, DESK + 4), (g - 150, Y + 128, DESK + 4), (-420, Y + 150, DESK + 4)], p.MAINS.cable / 2, black, 30)
        if usb:
            y, z = place.arduino[1] + p.USB.centre, BOARD + p.USB.centre_height
            end = place.arduino[0] + p.ARDUINO.size[0] + p.USB.out + p.USB.plug_gap + p.USB.plug_length
            K.cable([(end - 2, y, z), (end + 26, y, z), (end + 52, y - 14, DESK + 3), (end + 66, y - 110, DESK + 3), (end + 130, y - 420, DESK + 3)], 2.3, blue, 26)
        if five:
            y, z = place.jack[1] + p.JACK.block[1] / 2, p.JACK.height
            K.cylinder(X + p.BOX.wall + p.PLATE.out + 1, y, z, 6.5, 2, "x", black)
            K.cylinder(X + p.BOX.wall + p.PLATE.out + 13, y, z, 5, 22, "x", black)
            s = X + p.BOX.wall + p.PLATE.out + 23
            K.cable([(s, y, z), (s + 14, y, z), (s + 30, y - 10, DESK + 2), (s + 38, y - 120, DESK + 2), (s + 88, y - 400, DESK + 2)], 1.7, black, 18)
        new = [o for o in bpy.data.objects if o not in before]
        self.extra += new
        return new
