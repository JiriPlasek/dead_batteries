"""Finds and tests places for the props in the room that tools/blender/room/ has built (which this script only reads).

  spots.py scan                 free pieces of wall and free space on tops and floor, measured with rays
  spots.py test <list.json> [--views a,b] [--size=960x600] [--spp=64]
                                 puts things where the list says, checks them against the room and photographs them

The list: {"place": [[id, x, y, z, yaw], ...], "stick": [[id, [x, y, z], [dx, dy, dz], turn], ...],
           "erase": [[x0, x1, y0, y1, z0, z1], ...], "views": {name: [x, y, z, x, y, z, fov]}}, all in the game's axes, as in
tools/blender/room/props.py, so that a line can go over as it is.
"""
import importlib.util
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
ROOT = "C:/github/personal/dead_batteries"
STAGE = os.environ.get("ROOM_STAGE") or ROOT + "/.cache/room_env/stage"
PROPS = ROOT + "/game/assets/room/props"
SHOTS = ROOT + "/.cache/room/spots"
a = sys.argv[sys.argv.index("--") + 1:]
opt = dict((q[2:].split("=") + ["1"])[:2] for q in a if q.startswith("--"))
word = [q for q in a if not q.startswith("--")]
B = lambda p: Vector((p[0], -p[2], p[1]))                            # noqa: E731  the game's axes to Blender's


def triangles(obs):
    V, F, n = [], [], 0
    for o in obs:
        if o.type != "MESH":
            continue
        me = o.data
        me.calc_loop_triangles()
        v = np.zeros(len(me.vertices) * 3, np.float32)
        t = np.zeros(len(me.loop_triangles) * 3, np.int32)
        me.vertices.foreach_get("co", v)
        me.loop_triangles.foreach_get("vertices", t)
        m = np.array(o.matrix_world, np.float32)
        V.append(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        F.append(t.reshape(-1, 3) + n)
        n += len(me.vertices)
    return np.concatenate(V), np.concatenate(F)


def tree(obs, eps=0.0):
    v, f = triangles(obs)
    return BVHTree.FromPolygons(v.tolist(), f.tolist(), epsilon=eps)


def glb(path):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in old]


def windows(ok, w, h):
    """Left lower cells of all w x h windows that are free throughout."""
    s = np.pad(np.cumsum(np.cumsum((~ok).astype(np.int32), 0), 1), ((1, 0), (1, 0)))
    n = s[w:, h:] - s[:-w, h:] - s[w:, :-h] + s[:-w, :-h]
    return np.argwhere(n == 0)


def scan():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = glb(STAGE + "/room.glb")
    print("ROOM", len(obs), "objects", [o.name for o in obs][:12])
    bv = tree(obs)
    st = 0.02
    walls = {"left": ((-6.4, 0, 1), (1, 0, 0), -6.0, 10.6), "right": ((6.4, 0, 1), (-1, 0, 0), -6.0, 10.6),
             "back": ((0, -6.0, 0), (0, 0, 1), -6.4, 6.4), "front": ((0, 10.6, 0), (0, 0, -1), -6.4, 6.4)}
    W, H = float(opt.get("w", 0.99)), float(opt.get("h", 0.39))
    for n, (_, d, u0, u1) in walls.items():
        us, ys = np.arange(u0 + 0.01, u1, st), np.arange(1.30, 3.30, st)
        dist = np.full((len(us), len(ys)), 9.0)
        for i, u in enumerate(us):
            for j, y in enumerate(ys):
                p = {"left": (-5.4, y, u), "right": (5.4, y, u), "back": (u, y, -5.0), "front": (u, y, 9.6)}[n]
                q = bv.ray_cast(B(p), -B(d), 3.0)
                if q[0] is not None:
                    dist[i, j] = q[3]
        flat = np.abs(dist - 1.0) < 0.022
        f = windows(flat, int(W / st), int(H / st))
        print("WALL", n, "free share %.2f" % flat.mean(), "places for %.2f x %.2f: %d" % (W, H, len(f)))
        # grouped: middle of every connected heap of places
        left = {tuple(q) for q in f}
        while left:
            heap, todo = [], [left.pop()]
            while todo:
                c = todo.pop()
                heap.append(c)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        k = (c[0] + dx, c[1] + dy)
                        if k in left:
                            left.remove(k)
                            todo.append(k)
            h = np.array(heap)
            lo, hi = h.min(0), h.max(0)
            print("   middle between %s %.2f..%.2f  y %.2f..%.2f  (%d)" % ("z" if n in ("left", "right") else "x", us[lo[0]] + W / 2, us[hi[0]] + W / 2, ys[lo[1]] + H / 2, ys[hi[1]] + H / 2, len(h)))
    tops = {"bench": (5.65, 6.38, -4.35, -1.15, 1.35), "sideboard": (-6.38, -5.95, 4.85, 6.55, 1.45), "bar": (-4.82, -4.47, 5.10, 8.30, 1.5), "counter": (-5.45, -4.90, -5.40, -2.80, 1.7),
            "coin": (5.72, 6.38, 4.90, 5.60, 2.3), "safe": (-5.45, -4.90, -6.0, -5.46, 1.3), "cartons_front": (2.35, 3.60, 10.06, 10.60, 1.5), "case_top": (-6.40, -5.95, -2.15, -0.55, 2.9),
            "floor_bench": (4.4, 6.4, -5.2, -0.8, 0.40), "floor_door": (-0.5, 2.4, 9.0, 10.6, 0.5), "floor_dale": (-6.38, -4.4, -6.0, -2.2, 0.30), "floor_left": (-6.4, -4.4, -2.4, 4.6, 0.5)}
    for n, (x0, x1, z0, z1, y) in tops.items():
        s2 = 0.02
        xs, zs = np.arange(x0 + 0.01, x1, s2), np.arange(z0 + 0.01, z1, s2)
        hh = np.full((len(xs), len(zs)), -1.0)
        for i, x in enumerate(xs):
            for j, z in enumerate(zs):
                q = bv.ray_cast(B((x, y, z)), Vector((0, 0, -1)), 3.0)
                if q[0] is not None:
                    hh[i, j] = q[0].z
        np.save(SHOTS + "/top_%s.npy" % n, hh)
        v, c = np.unique(np.round(hh, 2), return_counts=True)
        o = np.argsort(-c)[:4]
        print("TOP", n, "heights", [(float(v[k]), int(c[k])) for k in o])


def room_camera():
    """tools/blender/room/look.py as a module: this folder has a look.py of its own."""
    os.environ["ROOM_OUT"] = STAGE
    q = importlib.util.spec_from_file_location("room_look", ROOT + "/tools/blender/room/look.py")
    m = importlib.util.module_from_spec(q)
    q.loader.exec_module(m)
    return m


def erase(obs, box):
    """Takes away what stands in a box: only faces that lie in it altogether."""
    x0, x1, y0, y1, z0, z1 = box
    n = 0
    for o in obs:
        if o.type != "MESH":
            continue
        me = o.data
        v = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        m = np.array(o.matrix_world, np.float32)
        v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        ok = (v[:, 0] > x0) & (v[:, 0] < x1) & (v[:, 2] > y0) & (v[:, 2] < y1) & (-v[:, 1] > z0) & (-v[:, 1] < z1)
        if not ok.any():
            continue
        import bmesh
        b = bmesh.new()
        b.from_mesh(me)
        b.verts.ensure_lookup_table()
        gone = [f for f in b.faces if all(ok[q.index] for q in f.verts)]
        n += len(gone)
        bmesh.ops.delete(b, geom=gone, context="FACES")
        b.to_mesh(me)
        b.free()
    print("ERASED %d faces in" % n, box)


def test(path):
    job = json.load(open(path, encoding="utf-8"))
    L = room_camera()
    info = json.load(open(STAGE + "/room.json", encoding="utf-8"))
    L.scene(info, int(opt.get("people", 1)), 1)
    L.kit.MATERIALS.setdefault("room_corners", {"set": "corners", "tile": 1.0, "dust": 0.2})
    bpy.context.view_layer.update()
    solid = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("a_")]
    for b in job.get("erase", []):
        erase(solid, b)
    bpy.context.view_layer.update()
    bv = tree(solid)
    lib = {p["id"]: p for p in json.load(open(PROPS + "/props.json", encoding="utf-8"))["props"]}
    for q in job.get("place", []) + job.get("stick", []):
        pid = q[0]
        obs = glb(PROPS + "/%s.glb" % pid)
        if isinstance(q[1], list):                                   # flat onto what the ray meets
            d = B(q[2]).normalized()
            hit, n, _, far = bv.ray_cast(B(q[1]), d, 3.0)
            if hit is None:
                print("SPOT %-15s NOTHING THERE" % pid)
                continue
            n = -n if n.dot(d) > 0 else n
            up = Vector((0, 0, 1))
            up = (up - n * up.dot(n)).normalized()
            m = Matrix.Translation(hit + n * 0.0004) @ Matrix.Rotation(-math.radians(q[3]), 4, n) @ Matrix((n.cross(up), n, up)).transposed().to_4x4()
            at = "on x %.3f y %.3f z %.3f" % (hit.x, hit.z, -hit.y)
            lift = n * 0.003
        else:
            x, y, z, yaw = q[1:5]
            m = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
            w, h, dp = lib[pid]["size"]
            cx, _, cz = lib[pid]["middle"]
            gap = []                                                 # is there something under it, everywhere?
            for i in range(5):
                for j in range(5):
                    r = m @ Vector((cx + (i / 4 - 0.5) * w * 0.86, -cz + (j / 4 - 0.5) * dp * 0.86, 0.02))
                    g = bv.ray_cast(r, Vector((0, 0, -1)), 2.0)
                    gap.append(9.9 if g[0] is None else (g[3] - 0.02) * 1000)
            at = "stands %.1f .. %.1f mm over what is under it" % (min(gap), max(gap))
            lift = Vector((0, 0, 0.002))
        for o in obs:
            if o.parent is None:
                o.matrix_world = Matrix.Translation(lift) @ m @ o.matrix_world
        bpy.context.view_layer.update()
        mine = tree(obs)
        hits = bv.overlap(mine)
        if hits:
            v, f = triangles(obs)
            c = v[f[sorted({k for _, k in hits})]].reshape(-1, 3)
            where = "x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (c[:, 0].min(), c[:, 0].max(), c[:, 2].min(), c[:, 2].max(), -c[:, 1].max(), -c[:, 1].min())
        print("SPOT %-15s %s; %s" % (pid, at, "touches nothing" if not hits else "CUTS %d triangles at %s" % (len(hits), where)))
        for o in obs:
            o.matrix_world = Matrix.Translation(-lift) @ o.matrix_world
            if o.type == "MESH":
                c = o.data.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER")
                c.data.foreach_set("color", np.tile(np.array([0.86, 0.0, 0.5, 1.0], np.float32), len(o.data.loops)))
        L.dress(obs)
    want = [v for v in opt.get("views", "").split(",") if v]
    if want == ["none"]:
        return
    L.lamps(info, float(opt.get("bright", 1)))
    L.engine(int(opt.get("spp", 64)), True, float(opt.get("exposure", 0)))
    bpy.context.scene.render.threads = 4
    size = [int(v) for v in opt.get("size", "960x600").split("x")]
    views = dict(job.get("views", {}))
    for c in info["cameras"]:
        views.setdefault("cam_" + c["id"], [*c["at"], *c["look"], c["fov"]])
    for n in want or job["views"]:
        v = views[n]
        cam = L.camera(v[:3], v[3:6], v[6], size)
        bpy.context.scene.render.filepath = "%s/%s.jpg" % (SHOTS, n)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
        print("SHOT", n, flush=True)


if __name__ == "__main__":
    os.makedirs(SHOTS, exist_ok=True)
    if word[0] == "scan":
        scan()
    else:
        test(word[1])
