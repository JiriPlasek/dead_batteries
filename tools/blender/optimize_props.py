"""Turn raw Poly Haven downloads into light game props.

blender -b --factory-startup -P tools/blender/optimize_props.py -- [id ...]
Reads .cache/dl/ph_models/<id>/<id>.gltf (or ph_items, the scans behind the shop's pictures), writes game/assets/props/<id>/<id>.glb (geometry only), its textures, and
game/assets/props/<id>/<id>.json which tells the game how to build the materials.
Mesh objects are named v0, v1 ... (variants), v0_l1 (far version, foliage and heavy rocks) and v0_col (collision).
"""
import bpy, bmesh, json, math, os, random, re, shutil, sys
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAW = os.path.join(ROOT, ".cache", "dl", "ph_models")
OUT = os.path.join(ROOT, "game", "assets", "props")
LIST = json.load(open(os.path.join(ROOT, "tools", "assets.json"), encoding="utf-8"))["models"]

# How to turn the objects of a file into variants: a list of regexes, one per variant (all matches are joined).
# Anything not listed: every mesh object is its own variant.
GROUPS = {
    "covered_car": [".*"],
    "fire_hydrant": [r"^(?!.*aged).*$", r".*aged.*"],
    "metal_trash_can": [r"^(?!.*rust).*$", r".*rust.*"],
    "portable_generator": [".*"],
    "modular_chainlink_fence": [r"^modular_chainlink_fence$", r"^modular_chainlink_fence_double$", r"^modular_chainlink_fence_end_01$"],
    "searsia_burchellii": [r".*small.*"],
    "fish_knife": [".*"],
    "modular_electricity_poles": [r"^preset_01_.*", r"^preset_02_.*", r"^preset_03_.*"],
}
FOLIAGE = {"wild_rooibos_bush", "shrub_02", "shrub_04", "searsia_burchellii", "quiver_tree_01", "quiver_tree_02"}
SOLID = {"namaqualand_cliff_01": 1400, "namaqualand_cliff_02": 1800, "namaqualand_boulder_02": 500, "namaqualand_boulder_03": 400,
         "namaqualand_boulder_04": 400, "namaqualand_boulder_05": 400, "namaqualand_boulder_06": 400, "namaqualand_boulders_01": 250,
         "concrete_road_barrier": 60, "concrete_road_barrier_02": 60, "covered_car": 300, "dead_tree_trunk_02": 200}


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def only(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def decimate(o, target):
    n = tris(o)
    if target <= 0 or n <= target:
        return
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio = target / n
    only(o)
    bpy.ops.object.modifier_apply(modifier="d")


def thin_foliage(o, target, seed=1):
    """Drop loose leaf cards at random and grow the rest, which keeps the shape far better than collapsing them."""
    n = tris(o)
    if target <= 0 or n <= target:
        return
    keep = target / n
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    seen, parts = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, part = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop()
            part.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        parts.append(part)
    rnd = random.Random(seed)
    small = [p for p in parts if len(p) < 120]
    big = [p for p in parts if len(p) >= 120]
    big_t = sum(len(p) for p in big)
    small_t = sum(len(p) for p in small)
    # verts are a good enough stand-in for triangles here
    want = max(0.03, min(1.0, (keep * (big_t + small_t) - big_t * min(1.0, keep * 2.0)) / max(1, small_t)))
    grow = min(1.9, 1.0 / math.sqrt(want))
    kill = []
    for p in small:
        if rnd.random() > want:
            kill += p
        else:
            c = sum((v.co for v in p), Vector()) / len(p)
            for v in p:
                v.co = c + (v.co - c) * grow
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    if tris(o) > target * 1.4:
        decimate(o, int(target * 1.2))


def recentre(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(v[i] for v in bb) for i in range(3)))
    hi = Vector((max(v[i] for v in bb) for i in range(3)))
    off = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for v in o.data.vertices:
        v.co = v.co - off
    return hi - lo


def do(i):
    src = os.path.join(RAW, i)
    if not os.path.isdir(src):
        src = os.path.join(ROOT, ".cache", "dl", "ph_items", i)
    g = json.load(open(os.path.join(src, i + ".gltf"), encoding="utf-8"))
    out = os.path.join(OUT, i)
    os.makedirs(out, exist_ok=True)
    info = {"materials": {}, "variants": []}

    def tex(t):
        if t is None:
            return None
        uri = g["images"][g["textures"][t["index"]]["source"]]["uri"]
        name = os.path.basename(uri).replace("_1k", "")
        shutil.copyfile(os.path.join(src, uri.replace("/", os.sep)), os.path.join(out, name))
        return name

    for n, m in enumerate(g["materials"]):
        p = m.get("pbrMetallicRoughness", {})
        m["name"] = f"m{n}"
        info["materials"][f"m{n}"] = {
            "diff": tex(p.get("baseColorTexture")), "nor": tex(m.get("normalTexture")), "arm": tex(p.get("metallicRoughnessTexture")),
            "alpha": "cutout" if m.get("alphaMode", "OPAQUE") != "OPAQUE" else "opaque"}
    patched = os.path.join(src, "_patched.gltf")
    json.dump(g, open(patched, "w", encoding="utf-8"))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=patched)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(mw)
        o.matrix_world.identity()
    if i in GROUPS:
        groups = [[o for o in meshes if re.match(r, o.name)] for r in GROUPS[i]]
    else:
        groups = [[o] for o in sorted(meshes, key=lambda o: o.name)]
    used = set()
    final = []
    target = LIST.get(i, 0)
    per = 0 if target <= 0 else max(300, target // max(1, len([x for x in groups if x])))
    for k, grp in enumerate([x for x in groups if x]):
        bpy.ops.object.select_all(action="DESELECT")
        for o in grp:
            o.select_set(True)
        bpy.context.view_layer.objects.active = grp[0]
        if len(grp) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        used.add(o)
        size = recentre(o)
        o.name = f"v{k}"
        far = None
        if i in FOLIAGE or tris(o) > 3000:
            far = o.copy()
            far.data = o.data.copy()
            bpy.context.collection.objects.link(far)
            far.name = f"v{k}_l1"
        if i in FOLIAGE:
            thin_foliage(o, per)
            thin_foliage(far, max(250, min(per, tris(o)) // 5), 2)
        else:
            decimate(o, per)
            if far:
                decimate(far, max(200, tris(o) // 6))
        col = None
        if i in SOLID:
            col = o.copy()
            col.data = o.data.copy()
            bpy.context.collection.objects.link(col)
            col.name = f"v{k}_col"
            decimate(col, SOLID[i])
            col.data.materials.clear()
        for x in (o, far, col):
            if x:
                x.data.name = x.name
                final.append(x)
        info["variants"].append({"name": f"v{k}", "tris": tris(o), "far_tris": tris(far) if far else 0,
                                 "size": [round(size.x, 3), round(size.z, 3), round(size.y, 3)]})
    for o in list(bpy.data.objects):
        if o not in final:
            bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, i + ".glb"), export_format="GLB", export_image_format="NONE", use_selection=True,
                              export_yup=True, export_apply=True, export_animations=False, export_tangents=False, export_cameras=False,
                              export_lights=False)
    json.dump(info, open(os.path.join(out, i + ".json"), "w"), indent=1)
    print("PROP", i, [(v["name"], v["tris"], v["far_tris"], v["size"]) for v in info["variants"]])


ids = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for i in ids or LIST:
    try:
        do(i)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print("PROPFAIL", i, e)
