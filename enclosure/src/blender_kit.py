"""Blender helpers shared by the picture scripts. Sizes go in as millimetres."""
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image, ImageFont

MM = 0.001                                     # Blender works in metres
INK = "#1d2430"


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def linear(hex_color):
    """Screen colour to Blender's linear colour."""
    c = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1)


def paint(name, color, rough=0.6, alpha=1.0, soft_edge=0.0):
    """A material. soft_edge: rounds the edges in the picture only, in mm."""
    m = bpy.data.materials.new(name)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    s = nodes["Principled BSDF"].inputs
    s["Base Color"].default_value, s["Roughness"].default_value, s["Alpha"].default_value = linear(color), rough, alpha
    if soft_edge:
        b = nodes.new("ShaderNodeBevel")
        b.samples, b.inputs["Radius"].default_value = 4, soft_edge * MM
        links.new(b.outputs["Normal"], s["Normal"])
    return m


def box(x0, x1, y0, y1, z0, z1, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 * MM for a, b in ((x0, x1), (y0, y1), (z0, z1))])
    o = bpy.context.object
    o.scale = [(b - a) * MM for a, b in ((x0, x1), (y0, y1), (z0, z1))]
    o.data.materials.append(material)
    return o


def cylinder(x, y, z, r, length, axis, material):
    turn = {"x": (0, 1.5708, 0), "y": (1.5708, 0, 0), "z": (0, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(radius=r * MM, depth=length * MM, location=[v * MM for v in (x, y, z)], rotation=turn, vertices=48)
    o = bpy.context.object
    bpy.ops.object.shade_smooth_by_angle()
    o.data.materials.append(material)
    return o


def cable(points, r, material, bend=8):
    """A round cable through these points, with rounded bends."""
    q = [Vector(v) for v in points]
    line = [q[0]]
    for a, b, c in zip(q, q[1:], q[2:]):
        n = min(bend, (b - a).length / 2, (c - b).length / 2)
        p0, p1 = b + (a - b).normalized() * n, b + (c - b).normalized() * n
        line += [p0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + p1 * t * t for t in (0, 0.17, 0.33, 0.5, 0.67, 0.83, 1)]
    line.append(q[-1])
    data = bpy.data.curves.new("cable", "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution, data.use_fill_caps = "3D", r * MM, 3, True
    s = data.splines.new("POLY")
    s.points.add(len(line) - 1)
    for point, v in zip(s.points, line):
        point.co = (*(v * MM), 1)
    s.use_smooth = True
    o = bpy.data.objects.new("cable", data)
    data.materials.append(material)
    bpy.context.scene.collection.objects.link(o)
    return o


def light(where, size, power, aim):
    data = bpy.data.lights.new("light", "AREA")
    data.size, data.energy = size, power
    o = bpy.data.objects.new("light", data)
    o.location = where
    o.rotation_euler = (Vector(aim) - Vector(where)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)


def stage(aim, away, lens, floor, world=0.4, plain=False):
    """Camera, two soft lights and a light desk. aim, away and floor in mm. plain: only the shadow, on an empty background."""
    scene = bpy.context.scene
    aim, away = Vector(aim) * MM, Vector(away) * MM
    target = bpy.data.objects.new("aim", None)
    target.location = aim
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.lens = lens
    camera.location = aim + away
    camera.constraints.new("TRACK_TO").target = target
    for o in (target, camera):
        scene.collection.objects.link(o)
    scene.camera = camera
    light((-0.5, -0.6, 1.4), 0.9, 26, aim)
    light((1.3, 0.4, 1.1), 1.0, 15, aim)
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, floor * MM))
    bpy.context.object.data.materials.append(paint("desk", "#e9ebee"))
    bpy.context.object.is_shadow_catcher = scene.render.film_transparent = plain
    scene.world = bpy.data.worlds.new("world")
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = world
    scene.view_settings.view_transform = "Standard"
    return camera


def render(path, size, samples=64):
    """One picture, on the graphics card if there is one."""
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == kind
        if any(d.use for d in prefs.devices):
            break
    scene.cycles.device = "GPU" if any(d.use for d in prefs.devices) else "CPU"
    scene.cycles.samples, scene.cycles.use_denoising = samples, True
    scene.render.use_persistent_data = True
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def on_color(file, color="#fafbfc"):
    """A picture with an empty background, laid on a plain colour."""
    top = Image.open(file).convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", top.size, color), top).convert("RGB")


def on_picture(camera, point, size):
    """Pixel position of a point given in mm."""
    v = world_to_camera_view(bpy.context.scene, camera, Vector(point) * MM)
    return v.x * size[0], (1 - v.y) * size[1]


def font(size, bold=False):
    return ImageFont.truetype(Path("C:/Windows/Fonts") / ("segoeuib.ttf" if bold else "segoeui.ttf"), size)


def tag(draw, x, y, text, face, fill="white", ink=INK, line=INK):
    """Text in a small rounded box, centred on the point."""
    a, b, c, d = draw.textbbox((x, y), text, font=face, anchor="mm")
    draw.rounded_rectangle((a - 12, b - 9, c + 12, d + 9), 12, fill=fill, outline=line, width=2)
    draw.text((x, y), text, font=face, anchor="mm", fill=ink)
