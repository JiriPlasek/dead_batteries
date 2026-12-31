"""Makes game/assets/room/room.glb of the zones, checks it against the size contract and writes room.json.

  blender -b --factory-startup -P join.py [-- --state unbaked] [--dry]
Nodes are called <atlas>_<group>; the letter says which picture of baked light the second set of texture coordinates belongs to."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "structures")]
import bpy  # noqa: E402
import numpy as np  # noqa: E402

import block  # noqa: E402
import common as K  # noqa: E402
import kit  # noqa: E402
import mats  # noqa: E402
import plan as L  # noqa: E402

OUT = os.environ.get("ROOM_OUT") or os.path.join(kit.ROOT, ".cache", "room_env", "stage")
GROUPS = {"house": ("shell", "roof", "fit"), "table": ("table",), "back": ("counter", "shelves", "backwall"), "left": ("left", "corner", "wall_l"), "right": ("right", "fight", "wall_r"), "props": ("props",), "panes": ("panes",)}


DENSER = {"table": 1.35, "back": 1.1, "props": 0.8}          # texels for baked light, compared with the rest


def read(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for s in o.material_slots:
            n = s.material.name.split(".")[0]
            m = bpy.data.materials.get(n)
            if m is None:
                s.material.name = n
                m = s.material
            s.material = m
    return [o for o in new if o.type == "MESH"]


def join(obs, name):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
        o.data.transform(o.matrix_world)
        o.matrix_world.identity()
        o.parent = None
        for i, a in enumerate(o.data.color_attributes):
            a.name = "Color" if i == 0 else "other"
        o.data.uv_layers[0].name = "UVMap"
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    o = obs[0]
    o.name = o.data.name = name
    # one slot for each material
    idx = np.zeros(len(o.data.polygons), np.int32)
    o.data.polygons.foreach_get("material_index", idx)
    names = [s.material.name for s in o.material_slots]
    uniq = sorted(set(names[i] for i in set(idx.tolist())))
    lut = np.array([uniq.index(n) if n in uniq else 0 for n in names], np.int32)
    o.data.materials.clear()
    for n in uniq:
        o.data.materials.append(bpy.data.materials[n])
    o.data.polygons.foreach_set("material_index", lut[idx])
    return o


def points(o):
    """Corners and middles of all triangles in the game's axes, with the material each belongs to."""
    me = o.data
    me.calc_loop_triangles()
    v = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    t = np.zeros(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", t)
    m = np.zeros(len(me.loop_triangles), np.int64)
    me.loop_triangles.foreach_get("material_index", m)
    q = v[t.reshape(-1, 3)]
    w = [(i / 4, j / 4, 1 - i / 4 - j / 4) for i in range(5) for j in range(5 - i)]
    p = np.concatenate([q[:, 0] * a + q[:, 1] * b + q[:, 2] * c for a, b, c in w])
    return np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1), np.tile(m, len(w))


def check(obs):
    """What stands where nothing may stand, and what stands where no box says so."""
    bad = 0
    say = {}

    def note(kind, o, m, p):
        nonlocal bad
        k = (kind, o.name, o.data.materials[m].name)
        lo, hi = say.get(k, (p.min(0), p.max(0)))
        say[k] = (np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0)))
        bad += 1
    solid = np.array([(a - 0.06, b + 0.06, c - 0.1, d + 0.06, e - 0.06, f + 0.06) for a, b, c, d, e, f in L.SOLID.values()])
    for o in obs:
        p, m = points(o)
        F = L.FIGHT
        fight = (p[:, 0] > F[0]) & (p[:, 0] < F[1]) & (p[:, 2] > F[2]) & (p[:, 2] < F[3])
        for x, z in L.WATCH:
            fight |= np.hypot(p[:, 0] - x, p[:, 2] - z) < 0.30
        fight &= (p[:, 1] > 0.04) & (p[:, 1] < 2.6)
        walk = (np.abs(p[:, 0]) < L.TABLE + 1.2) & (np.abs(p[:, 2]) < L.TABLE + 1.2) & ~((np.abs(p[:, 0]) < L.TABLE + 0.32) & (np.abs(p[:, 2]) < L.TABLE + 0.32)) & (p[:, 1] > 0.04) & (p[:, 1] < 2.0)
        inside = (np.abs(p[:, 0]) < L.X - 0.16) & (p[:, 2] > L.ZB + 0.16) & (p[:, 2] < L.ZF - 0.16) & (p[:, 1] > 0.25) & (p[:, 1] < 1.8)
        near = np.zeros(len(p), bool)
        for b in solid:
            near |= (p[:, 0] > b[0]) & (p[:, 0] < b[1]) & (p[:, 1] > b[2]) & (p[:, 1] < b[3]) & (p[:, 2] > b[4]) & (p[:, 2] < b[5])
        near |= (np.abs(p[:, 0]) < L.TABLE + 0.22) & (np.abs(p[:, 2]) < L.TABLE + 0.40)
        for kind, mask in (("on the fight floor", fight), ("in the way round the table", walk), ("without a box", inside & ~near)):
            for k in np.unique(m[mask]):
                note(kind, o, k, p[mask & (m == k)])
    for (kind, o, mat), (lo, hi) in sorted(say.items()):
        print("CHECK %-28s %-10s %-18s x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (kind, o, mat, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    return bad


def main(state, dry=False, atlas=None, uv=True):
    kit.reset()
    kit.MATERIALS.update(json.load(open(os.path.join(kit.ROOT, "game", "maps", "env_materials.json"), encoding="utf-8")))
    kit.MATERIALS.update(mats.ROOM)                                  # newer than what the game has
    out = []
    surf = tri = 0
    for g, zones in GROUPS.items():
        obs = []
        for z in zones:
            f = os.path.join(K.WORK, z + ".glb")
            if os.path.exists(f):
                obs += read(f)
        if not obs:
            continue
        o = join(obs, "panes" if g == "panes" else (atlas or {}).get(g, "a") + "_" + g)
        n = kit.tris(o)
        print("NODE %-10s %7d tris %3d surfaces" % (o.name, n, len(o.data.materials)))
        surf += len(o.data.materials)
        tri += n
        out.append(o)
    print("ROOM", tri, "tris", surf, "surfaces")
    bad = check(out)
    if uv:
        import uv2
        q = uv2.unwrap([o for o in out if o.name[:2] in ("a_", "b_")], scale=DENSER)
        np.savez(os.path.join(K.WORK, "charts.npz"), **q)
    print("CHECK", "nothing in the way" if not bad else "%d findings" % bad)
    if not dry:
        kit.OUT = OUT
        K.one_kind()
        print("WROTE", kit.export("room", out))
        f = os.path.join(K.WORK, "props_placed.json")
        block.room_json(state, props=json.load(open(f, encoding="utf-8")) if os.path.exists(f) else [])
    return out


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(a[a.index("--state") + 1] if "--state" in a else "unbaked", "--dry" in a)
