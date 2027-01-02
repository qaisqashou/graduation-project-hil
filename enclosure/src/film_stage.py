# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""The stage of the assembly film in Blender: the models of the real prints and the team's real parts, moved by film_plan.py.

cad run enclosure/src/film_stage.py build                          first: brings all models into one Blender file (needs the CAD server)
cad run enclosure/src/film_stage.py frames FOLDER [SCENE ...]      pictures of the storyboard. Without a scene: all of them
cad run enclosure/src/film_stage.py draft FOLDER [SCENE ...]       the same, small and fast
cad run enclosure/src/film_stage.py facts FOLDER [SCENE ...]       only the places of names, sizes and arrows, for pictures that are still right
cad run enclosure/src/film_stage.py sight [SCENE ...]              walks through the film without making pictures: what touches, and what is hidden

The engineering files are only read. The Blender file is a copy and can be made again at any time. It lies in FILM_CACHE, or in the temp folder.
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

import blender_kit as K
import film_plan as F

CACHE = Path(os.environ.get("FILM_CACHE", Path(tempfile.gettempdir()) / "hil_film"))
BLEND = CACHE / "film.blend"
REAL = {"Aurelia board": "real aurelia", "AC detector": "real detector", "Relay board": "real relay", "Arduino Mega": "real arduino", "Breadboard": "real breadboard", "display card": "real display"}
LIE = {"beam": (0, 0, 90), "display front": (-90, 0, 0), "USB plate": (0, -90, -90), "gland plate": (90, 0, 180), "push pin": (-90, 0, 0)}


# ------------------------------------------------------------------ one Blender file with every part
def lying(name, size, mass):
    """How a part lies on the table of scene 3: screws with the head to the front, nuts flat, plates with their visible face up."""
    long = int(np.argmax(size))
    if "screw" in name:
        head = np.sign(mass[long])
        return [[0, 0, -90 * head], [0, 0, 180 if head > 0 else 0], [90 * head, 0, 0]][long]
    if " nut" in name and "gland" not in name:
        flat = int(np.argmin(size))
        return [[0, 90, 0], [90, 0, 0], [0, 0, 0]][flat]
    if name.startswith("pin "):
        return [0, 0, 90 if long == 1 else 0]
    return next((list(v) for k, v in LIE.items() if name.startswith(k)), [0, 0, 0])


def build():
    """Everything that the film shows, each part below an empty object with its name, and parts.json with the size and place of every part."""
    import build123d as bd
    import parts_scene as S
    import box_together as T
    CACHE.mkdir(parents=True, exist_ok=True)
    F.OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        s = S.Scene(folder, lit=True)
        ink, p, L = s.ink, S.p, S.L
        owner = {}
        for name in F.EVERYTHING:
            if name in REAL:
                owner[name] = [s.parts[REAL[name]]]
            elif name in ("left tray", "right tray"):
                side = name.split()[0]
                owner[name] = [s.parts[n] for n in (f"{side} tray, rest", *S.MARKS[side])]
            elif name not in F.CABLES:
                owner[name] = [s.parts[name]]
        (X, Y, _), g, z = L.INSIDE, p.PLACE.gland, p.MAINS.height
        (ax, ay), (a, b, c, d, h) = p.PLACE.aurelia, p.AURELIA.blocks.power_input
        plug = K.box(ax + a - 1, ax + b + 1, ay + c + 2, ay + d + 2, S.BOARD + 7, S.BOARD + h - 2, K.paint("mains plug", S.R.COLOR["green"], 0.45, soft_edge=0.3))
        line = K.cable([(g, ay + d + 1, z + 3), (g, Y - 40, z), (g, Y + 62, z), (g + 8, Y + 112, S.DESK + 4), (g + 90, Y + 420, S.DESK + 4), (g + 260, Y + 2600, S.DESK + 4)], p.MAINS.cable / 2, ink["black"], 34)
        owner["mains cable"] = [plug, line]
        y, z = p.PLACE.arduino[1] + p.USB.centre, S.BOARD + p.USB.centre_height
        end = p.PLACE.arduino[0] + p.ARDUINO.size[0] + p.USB.out + p.USB.plug_gap + p.USB.plug_length
        owner["USB cable"] = [K.cable([(end - 2, y, z), (end + 26, y, z), (end + 58, y + 4, S.DESK + 3), (end + 200, y + 40, S.DESK + 3), (end + 2400, y + 300, S.DESK + 3)], 2.3, ink["usb"], 28)]
        for side in ("left", "right"):                                               # every mark gets its own paint, so it can change its colour alone
            for n in S.MARKS[side]:
                own = ink["tray"].copy()
                own.name = f"mark {n}"
                S.look(s.parts[n], own)
        keep = set()
        bpy.context.view_layer.update()
        for name, objects in owner.items():
            top = bpy.data.objects.new(f"film {name}", None)
            bpy.context.scene.collection.objects.link(top)
            for o in objects:
                world = o.matrix_world.copy()
                o.parent = top
                o.matrix_world = world
                keep |= {o, *o.children_recursive}
            keep.add(top)
        for o in list(bpy.data.objects):
            if o not in keep:
                bpy.data.objects.remove(o, do_unlink=True)
        bpy.context.view_layer.update()
        solid = {q.label: q for q in T.fitted_box().shape.children}
        facts = {}
        for name in F.EVERYTHING:
            q = np.array([o.matrix_world @ Vector(v) for o in bpy.data.objects[f"film {name}"].children_recursive if o.type in ("MESH", "FONT", "CURVE") for v in o.bound_box]) / K.MM
            low, high = q.min(0), q.max(0)
            like = solid.get(name) or (solid["clamp screw 1"] if name.startswith("board screw") else None)
            mass, volume = np.zeros(3), None
            if like:
                box = like.bounding_box()
                centre = like.center(bd.CenterOf.MASS)
                mass, volume = np.array([getattr(centre, k) - (getattr(box.min, k) + getattr(box.max, k)) / 2 for k in "XYZ"]), round(like.volume, 1)
            facts[name] = {"low": [round(float(v), 2) for v in low], "high": [round(float(v), 2) for v in high], "volume": volume, "lie": [float(v) for v in lying(name, high - low, mass)]}
    bpy.data.images.update()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=False)
    write_boards()
    F.PARTS_FILE.write_text("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in facts.items()) + "\n}\n", encoding="utf-8", newline="\n")
    print(f"wrote {BLEND} ({BLEND.stat().st_size / 1e6:.0f} MB) and {F.PARTS_FILE.name} with {len(facts)} parts")


def write_boards():
    """The five boards with every part that the photos show, as triangles in mm, for the screwdriver check."""
    out = {}
    for name in REAL:
        rows = []
        for o in bpy.data.objects[f"film {name}"].children_recursive:
            if o.type == "MESH":
                o.data.calc_loop_triangles()
                points = np.array([o.matrix_world @ v.co for v in o.data.vertices]) / K.MM
                rows.append(points[np.array([t.vertices for t in o.data.loop_triangles])])
        out[name] = np.concatenate(rows).astype(np.float32)
    np.savez(CACHE / "real_boards.npz", **out)


# ------------------------------------------------------------------ the stage
class Stage:
    def __init__(self):
        bpy.ops.wm.open_mainfile(filepath=str(BLEND))
        import parts_scene as S
        self.scene, self.poses, self.marks = bpy.context.scene, F.Poses(), S.MARKS
        self.tops = {n: bpy.data.objects[f"film {n}"] for n in F.EVERYTHING}
        self.family = {n: [o for o in top.children_recursive if o.type in ("MESH", "FONT", "CURVE")] for n, top in self.tops.items()}
        self.camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        self.scene.collection.objects.link(self.camera)
        self.scene.camera = self.camera
        self.camera.data.clip_start, self.camera.data.clip_end = 0.01, 30
        bpy.ops.mesh.primitive_plane_add(size=12)
        self.floor = bpy.context.object
        self.floor.data.materials.append(K.paint("stage", "#eceef1", 0.7))
        self.floor.is_shadow_catcher = True
        self.lamps = {k: self.lamp(k) for k in ("key", "fill", "rim", "low")}
        world = self.scene.world = bpy.data.worlds.new("world")
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.92, 0.95, 1.0, 1)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.42
        self.scene.render.resolution_x, self.scene.render.resolution_y = F.SIZE
        self.scene.view_settings.view_transform = "Standard"
        self.scene.render.film_transparent = True
        self.engine()

    def lamp(self, name):
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
        self.scene.collection.objects.link(o)
        return o

    def engine(self):
        """Cycles on the graphics card, which also removes the noise. That makes a picture three times faster."""
        r, c = self.scene.render, self.scene.cycles
        r.engine = "CYCLES"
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
        c.device = "GPU" if any(d.use for d in prefs.devices) else "CPU"
        c.use_denoising, c.denoiser, c.denoising_use_gpu = True, "OPENIMAGEDENOISE", c.device == "GPU"
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 5, 3, 3, 6
        c.use_adaptive_sampling, c.adaptive_threshold = True, 0.02
        r.use_persistent_data = True
        r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.compression = "PNG", "RGBA", 15

    def lights(self, scene):
        """Three soft lights around the middle direction of the camera in this scene. They don't move during a scene."""
        angles = [c.angle for c in scene.cams]
        turn = (min(angles) + max(angles)) / 2
        aim = np.mean([c.aim for c in scene.cams], 0)
        far = float(np.mean([c.far for c in scene.cams]))
        size = max(far * 0.95, 420)
        rig = {"key": (turn - 48, 46, 12.5, 1.05), "fill": (turn + 62, 26, 3.2, 1.2), "rim": (turn + 164, 38, 11, 0.9), "low": (turn - 10, -32, 9 if scene.floor is None else 0, 1.2)}
        for name, (angle, up, power, wide) in rig.items():
            o = self.lamps[name]
            way = np.array(F.eye(F.Cam(0, (0, 0, 0), angle, up, size)))
            o.location = Vector(aim + way) * K.MM
            o.rotation_euler = (-Vector(way)).to_track_quat("-Z", "Y").to_euler()
            o.data.energy, o.data.size = power * (size * K.MM) ** 2, wide * size * K.MM
            o.hide_render = power == 0

    def look(self, cam, slide=(0, 0)):
        c = self.camera
        c.location = (Vector(cam.aim) + Vector(F.eye(cam))) * K.MM
        c.rotation_euler = (-Vector(F.eye(cam))).to_track_quat("-Z", "Y").to_euler()
        c.data.lens = cam.lens
        c.data.shift_x, c.data.shift_y = -slide[0], -slide[1] * F.SIZE[1] / F.SIZE[0]
        bpy.context.view_layer.update()

    def set(self, scene, t):
        """Everything where it is at this moment of a scene."""
        P = self.poses
        for name, top in self.tops.items():
            k = P.there(scene, name, t)
            for o in self.family[name]:
                o.hide_render = k <= 0
            if k > 0:
                m = P.pose(scene, name, t)
                if k < 1:
                    q = P.middle([name])
                    m = m @ F.shift(q) @ np.diag([k, k, k, 1]) @ F.shift(-q)
                m = m.copy()
                m[:3, 3] *= K.MM
                top.matrix_world = Matrix(m.tolist())
        import parts_scene as S
        for side in ("left", "right"):
            for n in self.marks[side]:
                on = max((min(max((t - a) / 0.4, 0), 1) * min(max((b - t) / 0.4, 0), 1) for piece, _, a, b in scene.marks if piece == n), default=0)
                color = next(({"hold": S.HOLD, "pad": S.PAD, "support": S.SUPPORT}[c] for piece, c, *_ in scene.marks if piece == n), S.TRAY)
                base, high = np.array(K.linear(S.TRAY)), np.array(K.linear(color))
                bpy.data.materials[f"mark {n}"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = base + (high - base) * on
        on = 0.0
        if scene.screen:
            on = min(max((t - scene.screen[0]) / 0.35, 0), 1) * min(max((scene.screen[1] - t) / 0.35, 0), 1)
        for name, dark, lit, strength in (("lit glass", "#131a2c", "#1f3fe0", 0.55), ("lit text", "#131a2c", "#eef4ff", 1.0)):
            s = bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs
            color = np.array(K.linear(dark)) + (np.array(K.linear(lit)) - np.array(K.linear(dark))) * on
            s["Base Color"].default_value, s["Emission Color"].default_value, s["Emission Strength"].default_value = color, color, strength * on
        self.floor.hide_render = scene.floor is None
        self.floor.location.z = (scene.floor or 0) * K.MM
        self.look(P.camera(scene, t), P.slide(scene, t))

    def shoot(self, file, size, samples):
        r = self.scene.render
        r.resolution_x, r.resolution_y = size
        self.scene.cycles.samples = samples
        r.filepath = str(file)
        bpy.ops.render.render(write_still=True)

    def at(self, point):
        """A point in mm, as parts of the picture from the left and from the top."""
        v = world_to_camera_view(self.scene, self.camera, Vector([float(x) for x in point]) * K.MM)
        return v.x, 1 - v.y

    def where(self, scene, t, to):
        """A label points at a part (its middle, where it is now), beside its middle, or at a point."""
        if isinstance(to, tuple) and isinstance(to[0], str):
            return (self.poses.pose(scene, to[0], t) @ np.append(np.array(to[1], float) + (self.poses.middle([to[0]]) if len(to) == 2 else 0), 1))[:3]
        if isinstance(to, str):
            if to not in self.tops:                                     # a piece of a tray
                o = next(o for o in bpy.data.objects if o.name == to or o.name.startswith(to))
                q = np.array([o.matrix_world @ Vector(v) for v in o.bound_box]) / K.MM
                return q.mean(0)
            return (self.poses.pose(scene, to, t) @ np.append(self.poses.middle([to]), 1))[:3]
        return to

    def before(self, point, own=(), slack=4.0):
        """The part that stands between the camera and a point in mm. None: one sees the point."""
        start, deps = self.camera.location.copy(), bpy.context.evaluated_depsgraph_get()
        goal = Vector([float(x) for x in point]) * K.MM
        way = (goal - start).normalized()
        while (goal - start).length > slack * K.MM:
            hit, spot, _, _, o, _ = self.scene.ray_cast(deps, start, way, distance=(goal - start).length - slack * K.MM)
            if not hit:
                return None
            o = top = o.original
            while top.parent:
                top = top.parent
            if not (o.hide_render or o == self.floor or top.name[5:] in own):
                return top.name[5:]
            start = spot + way * 1e-5
        return None


def facts(stage, scene, t):
    """What the text layer needs to know at one moment: where the named parts, the sizes and the ways are in the picture."""
    info = {"t": t, "labels": [], "sizes": [], "arrows": []}
    for q in scene.labels:
        info["labels"].append([q.text, q.small, stage.at(stage.where(scene, t, q.to)), q.spot, q.t[0] - 0.01 <= t <= q.t[1] + 0.01])
    for q in scene.sizes:
        a, b = np.array(q.a, float), np.array(q.b, float)
        info["sizes"].append([q.text, *(stage.at(v) for v in (a, b, a + q.off, b + q.off)), q.t[0] - 0.01 <= t <= q.t[1] + 0.01])
    for m in scene.moves:
        if m.key == "explode" or t > m.at + 0.05 or m.at - t > 3.6 or (m.appear is not None and t < m.appear) or not any(n in scene.shows for n in m.parts):
            continue
        lead = next(n for n in m.parts if n in scene.shows)
        if any(q is not m and set(q.parts) & set(m.parts) and t < q.end() and q.at < m.at for q in scene.moves):       # something else moves one of these parts first
            continue
        middle = np.append(stage.poses.middle([lead] if m.gap else m.parts), 1)
        if "screw" not in (stage.before((stage.poses.pose(scene, lead, t) @ middle)[:3], m.parts) or "screw"):       # one doesn't see the part, so an arrow would only confuse
            continue
        info["arrows"].append([m.key, [stage.at((stage.poses.pose(scene, lead, u) @ middle)[:3]) for u in np.linspace(m.at, m.at + m.take, 40)]])      # the real way
    return info


def sight(keys):
    """Four looks a second through the whole film. Names and sizes: what touches, what leaves the picture, what points at something hidden. Moving parts: does the camera see them at all?
    The results go into files with the fingerprint of everything that one sees: film_book.py takes only results that fit."""
    import film_text as T
    stage, rest = Stage(), np.random.default_rng(1)
    spots = {}
    for name, family in stage.family.items():                                              # 24 points on every part
        q = [(o, v.co.copy()) for o in family if o.type == "MESH" for v in o.data.vertices] if name not in F.CABLES else []
        spots[name] = [q[i] for i in rest.choice(len(q), min(24, len(q)), replace=False)] if q else []
    print(f"scenes without a cut that jump: {F.jumps() or 'none'}")
    for scene in F.SCENES:
        if keys and scene.key not in keys:
            continue
        found, seen, looks, hidden = {}, {}, 0, {}
        for t in (k / 4 for k in range(int(scene.take * 4) + 1)):
            stage.set(scene, t)
            info = facts(stage, scene, t)
            if scene.inset and scene.inset[1] <= t <= scene.inset[2]:
                info["inset"] = [scene.inset[3], stage.at(scene.inset[0].aim), scene.inset[4]]
            bad = T.compose(T.Layer(), scene, info, arrows=False).clashes()
            for q, (*_, on) in zip(scene.labels, info["labels"], strict=True):
                if on:
                    name = q.to[0] if isinstance(q.to, tuple) and isinstance(q.to[0], str) else q.to if isinstance(q.to, str) else ""
                    own = {name, next((f"{s} tray" for s in ("left", "right") if name.startswith(tuple(stage.marks[s]))), name)}
                    looks += 1
                    by = stage.before(stage.where(scene, t, q.to), own, 14 if any(w in name for w in (" nut", "screw", "pin ")) else 4)      # these sit in their hole at the end: then the dot shows the place
                    bad += [f"'{q.text}' points at something behind: {by}"] if by and "screw" not in by else []
            for q, (*_, on) in zip(scene.sizes, info["sizes"], strict=True):
                if on:
                    a, b, off = (np.array(v, float) for v in (q.a, q.b, q.off))
                    looks += 1
                    by = [n for n in (stage.before(a + off + (b - a) * u, (), 1.0) for u in np.linspace(0.01, 0.99, 25)) if n]
                    bad += [f"{len(by) * 4} % of the line '{q.text} mm' lies behind: {', '.join(sorted(set(by)))}"] if len(by) > 1 else []
            for c in bad:
                found.setdefault(c, []).append(t)
            for near in (False, True)[:1 + ("inset" in info)]:                             # the picture, then the round detail picture
                if near:
                    stage.look(scene.inset[0])
                    stage.scene.render.resolution_x = F.SIZE[1]
                for m in scene.moves:
                    for i, name in enumerate(m.parts):
                        a = m.at + i * m.gap
                        if m.key != "explode" and name in scene.shows and spots[name] and a - 0.01 <= t <= a + m.take + 0.25:
                            n = 0
                            for o, v in spots[name]:
                                p = (o.matrix_world @ v) / K.MM
                                x, y = stage.at(p)
                                n += 0 < x < 1 and 0 < y < 1 and stage.before(p, (), 0.5) is None
                            seen[m.key, name] = max(seen.get((m.key, name), 0), n / len(spots[name]))
                stage.scene.render.resolution_x = F.SIZE[0]
        for c, ts in found.items():
            print(f"{scene.key}, {ts[0]:g} to {ts[-1]:g} s ({len(ts)} ×): {c}", flush=True)
        for m in scene.moves:
            q = [seen[m.key, n] for n in m.parts if (m.key, n) in seen]
            if q and (m.gap and min(q) < 0.1 or max(q) < 0.15):
                hidden[m.key] = [sum(v >= 0.1 for v in q), len(q)]
                print(f"{scene.key}, movement '{m.key}': the camera sees {hidden[m.key][0]} of {len(q)} moving parts. Hidden: {', '.join(n for n in m.parts if seen.get((m.key, n), 1) < 0.1)}", flush=True)
        print(f"{'FAIL' if found else 'PASS'}  {scene.key}: {looks} names and sizes, {len(seen)} moving parts", flush=True)
        (CACHE / "checks").mkdir(exist_ok=True)
        (CACHE / "checks" / f"sight {scene.key}.json").write_text(json.dumps({"plan": F.lookprint(), "good": not found, "looks": looks, "parts": len(seen), "hidden": hidden}), encoding="utf-8")


def shots(scene, folder, word):
    """The storyboard pictures of one scene, and a file with what the text layer needs to know."""
    stage, draft, file = shots.stage, word == "draft", folder / f"{scene.key}.json"
    stage.lights(scene)
    out, old = [], json.loads(file.read_text(encoding="utf-8")) if word == "facts" else None
    for i, f in enumerate(scene.frames):
        t = f * scene.take
        stage.set(scene, t)
        clock = time.time()
        if not old:
            stage.shoot(folder / f"{scene.key}_{i}.png", (640, 360) if draft else F.SIZE, 10 if draft else 48)
        info = {**facts(stage, scene, t), "seconds": old[i]["seconds"] if old else round(time.time() - clock, 1)}
        if scene.inset and scene.inset[1] <= t <= scene.inset[2]:
            cam, _, _, words, place = scene.inset
            info["inset"] = [words, stage.at(cam.aim), place]
            keep, stage.floor.hide_render = stage.floor.hide_render, True
            stage.look(cam)
            if not old:
                stage.shoot(folder / f"{scene.key}_{i}_inset.png", (240, 240) if draft else (640, 640), 10 if draft else 48)
            stage.floor.hide_render = keep
        out.append(info)
    assert not old or [q["t"] for q in old] == [q["t"] for q in out], f"{scene.key}: the pictures show other moments, they have to be made again"
    file.write_text(json.dumps(out), encoding="utf-8")
    print(f"{scene.key}: {len(out)} pictures, {[q['seconds'] for q in out]} s", flush=True)


if __name__ == "__main__":
    word, *rest = sys.argv[1:] or ["?"]
    if word == "build":
        build()
    elif word in ("frames", "draft", "facts"):
        folder = Path(rest[0])
        folder.mkdir(parents=True, exist_ok=True)
        shots.stage = Stage()
        for s in (*F.SCENES, F.PLAN):
            if not rest[1:] or s.key in rest[1:]:
                shots(s, folder, word)
    elif word == "sight":
        sight(rest)
    else:
        print(__doc__)
