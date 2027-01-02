# /// script
# dependencies = ["numpy", "pillow", "build123d"]
# ///
"""The 3D models of the film for the assembly guide: points, triangles, colours and photos, small enough for one web page.

cad run enclosure/src/guide_export.py          reads film.blend (written by film_stage.py build) and writes model.bin, model.json and the photos into FILM_CACHE/guide

Parts that look the same and point the same way share one mesh. Points are stored relative to the lowest corner of a part, in steps of 1/65535 of its size.
"""
import hashlib
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import build123d as bd
import numpy as np
from PIL import Image

import film_plan as F
import film_stage as S
import guide_plan as G
import wall_plates as W

HERE = Path(__file__).resolve().parent
KEEP = S.CACHE / "guide"
SKIP = {"lit text"}                                                       # the letters on the display: nothing is connected yet
BIGGEST = 1500                                                            # longest side of a photo, in pixels


def srgb(c):
    return "#" + "".join(f"{round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)):02x}" for v in (min(max(float(x), 0), 1) for x in c[:3]))


def material(m):
    """Colour, roughness, metal and photo of a Blender paint."""
    out = {"color": "#888888", "rough": 0.6, "metal": 0.0}
    nodes = m.node_tree.nodes if m and m.node_tree else []
    for n in nodes:
        if n.type == "BSDF_PRINCIPLED":
            out["color"], out["rough"], out["metal"] = srgb(n.inputs["Base Color"].default_value), round(n.inputs["Roughness"].default_value, 2), round(n.inputs["Metallic"].default_value, 2)
        if n.type == "TEX_IMAGE" and n.image:
            out["photo"] = n.image.name
    return out


def triangles(top):
    """All triangles below one empty object: points in mm, place in the photo, material name."""
    dg = bpy.context.evaluated_depsgraph_get()
    rows = {}
    for o in top.children_recursive:
        if o.type not in ("MESH", "CURVE", "FONT"):
            continue
        q = o.evaluated_get(dg)
        me = q.to_mesh()
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        if not n:
            q.to_mesh_clear()
            continue
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        w = np.array(o.matrix_world)
        co = (co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]) * 1000
        vi, li, mi = np.empty(n * 3, int), np.empty(n * 3, int), np.empty(n, int)
        me.loop_triangles.foreach_get("vertices", vi), me.loop_triangles.foreach_get("loops", li), me.loop_triangles.foreach_get("material_index", mi)
        vi, li = vi.reshape(-1, 3), li.reshape(-1, 3)
        if np.linalg.det(w[:3, :3]) < 0:
            vi, li = vi[:, ::-1], li[:, ::-1]
        uv = np.zeros((n, 3, 2))
        layer = me.uv_layers.get("photo")
        if layer:
            a = np.empty(len(me.loops) * 2)
            layer.uv.foreach_get("vector", a)
            uv = a.reshape(-1, 2)[li]
        slots = [s.material for s in o.material_slots] or [None]
        for k in set(mi.tolist()):
            m = slots[min(k, len(slots) - 1)]
            name = m.name if m else "none"
            if name in SKIP:
                continue
            rows.setdefault(name, []).append((co[vi[mi == k]], uv[mi == k]))
        q.to_mesh_clear()
    return {k: (np.concatenate([a for a, _ in v]), np.concatenate([b for _, b in v])) for k, v in rows.items()}


class Store:
    def __init__(self):
        self.blob, self.meshes, self.known = io.BytesIO(), [], {}

    def put(self, a):
        while self.blob.tell() % 4:
            self.blob.write(b"\0")
        at = self.blob.tell()
        self.blob.write(a.tobytes())
        return at

    def add(self, rows, photos):
        """Triangles by material -> (number of the mesh, lowest corner)."""
        every = np.concatenate([t.reshape(-1, 3) for t, _ in rows.values()])
        low, size = every.min(0), np.maximum(np.ptp(every, axis=0), 1e-3)
        sign = hashlib.sha256(repr([(k, np.round((t - low) * 50).astype(int).tobytes()) for k, (t, _) in rows.items()]).encode()).hexdigest()
        if sign in self.known:
            return self.known[sign], low
        points, places, index, groups, start = [], [], [], [], 0
        has = any(k in photos for k in rows)
        for k, (t, uv) in rows.items():
            q = np.round((t.reshape(-1, 3) - low) / size * 65535).astype(np.uint16)
            p = np.round(np.clip(uv.reshape(-1, 2), 0, 1) * 65535).astype(np.uint16) if k in photos else np.zeros((len(q), 2), np.uint16)
            both, back = np.unique(np.concatenate([q, p], 1), axis=0, return_inverse=True)
            tri = back.reshape(-1, 3)
            tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])]
            index.append(tri + sum(len(x) for x in points))
            points.append(both[:, :3]), places.append(both[:, 3:])
            groups.append([start, tri.size, k])
            start += tri.size
        points, index = np.concatenate(points), np.concatenate(index).reshape(-1)
        wide = len(points) > 65535
        q = {"v": [self.put(points.astype(np.uint16)), len(points)], "i": [self.put(index.astype(np.uint32 if wide else np.uint16)), len(index), 32 if wide else 16], "size": [round(float(x), 4) for x in size], "groups": groups}
        if has:
            q["uv"] = self.put(np.concatenate(places).astype(np.uint16))
        self.known[sign] = len(self.meshes)
        self.meshes.append(q)
        return self.known[sign], low


def solid(shape):
    """A build123d shape as triangles."""
    v, f = shape.tessellate(0.05, 0.3)
    v = np.array([(q.X, q.Y, q.Z) for q in v])
    return v[np.array(f)]


def stl(path):
    raw = path.read_bytes()
    n = int.from_bytes(raw[80:84], "little")
    if len(raw) != 84 + 50 * n:
        raise ValueError(f"{path.name} is not a binary STL file")
    q = np.frombuffer(raw[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))
    return q["v"].astype(float)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(S.BLEND))
    KEEP.mkdir(parents=True, exist_ok=True)
    bpy.context.view_layer.update()
    store, parts, mats = Store(), {}, {}
    for m in bpy.data.materials:
        mats[m.name] = material(m)
    photos = {k for k, m in mats.items() if "photo" in m}
    used = set()
    for n in F.EVERYTHING:
        rows = triangles(bpy.data.objects[f"film {n}"])
        used |= set(rows)
        mesh, low = store.add(rows, photos)
        parts[n] = {"mesh": mesh, "at": [round(float(v), 4) for v in low]}
    extra = {}
    flat = lambda t: (t, np.zeros((len(t), 3, 2)))
    for key, (_, file) in G.CLIPS.items():                                 # the clips as they print: the app turns them where they are needed
        mesh, low = store.add({"grey PLA": flat(stl(HERE.parent / f"out/03_test_pieces/parts/{file}.stl"))}, photos)
        extra[key] = {"mesh": mesh, "at": [round(float(v), 4) for v in low]}
    for wall in ("front", "right", "rear"):                                # the thin posts that the team cuts out
        boxes = []
        for q in W.print_posts(wall, inserts=False):
            b = (W.plane(wall) * q).bounding_box()
            boxes.append([round(float(v), 2) for v in (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)])
        extra[f"posts {wall}"] = {"boxes": boxes}
    images = {}
    for k in sorted(used & photos):
        raw = bpy.data.images[mats[k]["photo"]].packed_file.data
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        if max(im.size) > BIGGEST:
            im = im.resize([round(v * BIGGEST / max(im.size)) for v in im.size], Image.LANCZOS)
        name = f"photo_{len(images) + 1}.jpg"
        im.save(KEEP / name, quality=80, optimize=True)
        images[k] = name
        mats[k]["photo"] = name
    (KEEP / "model.bin").write_bytes(store.blob.getvalue())
    (KEEP / "model.json").write_text(json.dumps({"meshes": store.meshes, "parts": parts, "extra": extra, "materials": {k: mats[k] for k in sorted(used)}}), encoding="utf-8")
    print(f"{len(parts)} parts, {len(store.meshes)} meshes, {sum(m['i'][1] for m in store.meshes) // 3:,} triangles, {store.blob.tell() / 1e6:.2f} MB, {len(images)} photos {sum((KEEP / v).stat().st_size for v in images.values()) / 1e6:.2f} MB")
    for k in sorted(used):
        print(f"  {k}: {mats[k]}")
    print(extra)


if __name__ == "__main__":
    main()
