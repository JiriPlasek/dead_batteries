"""Pictures of finished props as they will be seen: on worn wood, under one warm lamp, from the distance of somebody at the table.

blender -b -P look.py -- <folder with .glb> <out folder> id [id ...] [--size=480x400] [--cam=az,el,zoom] [--lens=50] [--spp=48] [--wall] [--row] [--turn=180]
Cameras: every prop gets its own; --row puts all given props side by side in one picture.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = "C:/github/personal/dead_batteries"


def gpu(sc):
    """Short jobs go to the graphics card when there is one, as in the other preview scripts here."""
    try:
        pf = bpy.context.preferences.addons["cycles"].preferences
        pf.compute_device_type = "OPTIX"
        pf.get_devices()
        ok = False
        for d in pf.devices:
            d.use = d.type == "OPTIX"
            ok = ok or d.use
        sc.cycles.device = "GPU" if ok else "CPU"
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_use_gpu = ok
    except Exception as e:                              # noqa: BLE001
        print("cpu only:", e)
        sc.cycles.device = "CPU"


a = sys.argv[sys.argv.index("--") + 1:]
opt = dict((q[2:].split("=") + ["1"])[:2] for q in a if q.startswith("--"))
src, out, *ids = [q for q in a if not q.startswith("--")]
W, H = (int(v) for v in opt.get("size", "480x400").split("x"))
az, el, zoom = (float(v) for v in opt.get("cam", "28,30,1.0").split(","))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
gpu(sc)
sc.cycles.samples = int(opt.get("spp", 28))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.render.threads_mode, sc.render.threads = "FIXED", 4
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.10, 0.12, 0.15, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = float(opt.get("fill", 0.35))


def surface(name, set_, scale, dark):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    p = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    tc = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale,) * 3
    L.new(tc.outputs["Position"], mp.inputs[0])
    for kind, sock, data in (("diff", "Base Color", False), ("arm", "Roughness", True)):
        f = "%s/game/assets/textures/%s/%s_%s.jpg" % (ROOT, set_, set_, kind)
        t = N.new("ShaderNodeTexImage")
        t.projection, t.projection_blend = "BOX", 0.2
        t.image = bpy.data.images.load(f)
        L.new(mp.outputs[0], t.inputs[0])
        if data:
            t.image.colorspace_settings.name = "Non-Color"
            s = N.new("ShaderNodeSeparateColor")
            L.new(t.outputs[0], s.inputs[0])
            L.new(s.outputs[1], p.inputs[sock])
        else:
            x = N.new("ShaderNodeMix")
            x.data_type, x.blend_type = "RGBA", "MULTIPLY"
            x.inputs[0].default_value = 1.0
            L.new(t.outputs[0], x.inputs[6])
            x.inputs[7].default_value = (dark, dark, dark, 1)
            L.new(x.outputs[2], p.inputs[sock])
    return m


tex = [d for d in ("weathered_planks", "raw_plank_wall", "plywood") if os.path.exists("%s/game/assets/textures/%s/%s_diff.jpg" % (ROOT, d, d))]
top = surface("table", tex[0], 0.9, 0.55)
wall = surface("wall", "painted_plaster_wall" if os.path.exists(ROOT + "/game/assets/textures/painted_plaster_wall/painted_plaster_wall_diff.jpg") else tex[0], 0.7, 0.55)


def load(i):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath="%s/%s.glb" % (src, i))
    new = [o for o in bpy.data.objects if o not in old]
    bpy.context.view_layer.update()
    pts = np.array([o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box])
    return new, pts.min(0), pts.max(0)


def slab(x, m, s=4.0, up=False):
    me = bpy.data.meshes.new("s")
    v = [(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)] if not up else [(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)]
    me.from_pydata(v, [], [(0, 1, 2, 3)] if not up else [(3, 2, 1, 0)])
    me.materials.append(m)
    o = bpy.data.objects.new("s", me)
    o.location = x
    sc.collection.objects.link(o)
    return o


def lamp(at, to, watt, size, col, spot=None):
    d = bpy.data.lights.new("l", "SPOT" if spot else "AREA")
    d.energy, d.color = watt, col
    if spot:
        d.spot_size, d.spot_blend, d.shadow_soft_size = math.radians(spot), 0.6, size
    else:
        d.size = size
    o = bpy.data.objects.new("l", d)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)


cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = float(opt.get("lens", 50))
cam.data.clip_start = 0.01


def shoot(c, size, name, hang):
    c = Vector(c)
    A, E = math.radians(az), math.radians(el)
    if hang:
        A, E = math.radians(min(az, 22)), math.radians(4)
    d = Vector((math.sin(A) * math.cos(E), math.cos(A) * math.cos(E), math.sin(E)))
    f = 2 * math.atan(18 / cam.data.lens)
    dist = size / 2 / math.tan(f / 2) * 1.12 / zoom
    if W > H:
        dist *= 1.0
    cam.location = c + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = "%s/%s.png" % (out, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, flush=True)


import json                                                         # noqa: E402
info = {}
if os.path.exists(src + "/props.json"):
    info = {q["id"]: q for q in json.load(open(src + "/props.json", encoding="utf-8"))["props"]}
os.makedirs(out, exist_ok=True)
if "row" in opt:
    x, objs = 0.0, []
    for i in ids:
        new, lo, hi = load(i)
        for o in [q for q in new if q.parent is None]:
            o.location.x -= x + hi[0]                               # reads left to right from the front
        x += (hi[0] - lo[0]) + float(opt.get("gap", 0.03))
        objs.append((lo, hi))
    hang = all(info.get(i, {}).get("mount") == "hangs" for i in ids)
    h = max(b[2] for _, b in objs)
    z0 = min(b[2] for b, _ in objs)
    slab((0, 0, 0), top) if not hang else slab((0, -0.001, 0), wall, up=True)
    c = (-x / 2, 0, (h + z0) / 2)
    lamp((c[0] + 0.3, 0.45 + x * 0.25, c[2] + 1.35), c, 150 * (1 + x), 0.05, (1.0, 0.68, 0.38), 95)
    lamp((c[0] - 1.8, 1.8, c[2] + 0.8), c, 12, 1.0, (0.55, 0.72, 1.0))
    shoot(c, max(x, (h - z0) * W / H), opt.get("name", "row"), hang)
else:
    for n, i in enumerate(ids):
        new, lo, hi = load(i)
        if "turn" in opt:                                           # to see the back in the light
            tm = Matrix.Rotation(math.radians(float(opt["turn"])), 4, "Z")
            for o in [q for q in new if q.parent is None]:
                o.matrix_world = tm @ o.matrix_world
            q = np.array([tm @ Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            lo, hi = q.min(0), q.max(0)
        off = Vector((n * 9.0, 0, 0))
        for o in [q for q in new if q.parent is None]:
            o.location += off
        hang = info.get(i, {}).get("mount") == "hangs"
        slab(off, top) if not hang else slab(off + Vector((0, -0.0005, 0)), wall, up=True)
        c = Vector((lo + hi) / 2) + off
        s = float(max(math.hypot(hi[0] - lo[0], (hi[1] - lo[1]) * 0.7), (hi[2] - lo[2]) * 1.1 * W / H, (hi[1] - lo[1]) * 0.8))
        r = max(0.5, s)
        lamp(c + Vector((0.35, 0.55, 1.25)) * r * 1.2, c, 190 * r * r, 0.04 * r, (1.0, 0.68, 0.38), 90)
        lamp(c + Vector((-1.5, 1.2, 0.8)) * r, c, 9.0 * r * r, 0.8 * r, (0.55, 0.72, 1.0))
        shoot(c, s, i, hang)
