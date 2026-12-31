"""Photographs the room: the exported files, the lamps of room.json, the map in its tray, some regulars.

  blender -b --factory-startup -P look.py -- [--cam menu,lobby|all] [--view x,y,z,x,y,z,fov] [--name out] [--size 1280x720]
      [--samples 64] [--gpu] [--people 0|1|2] [--map 0|1|2] [--bright 1.0] [--clay] [--flat]
Axes of --view are the game's. Pictures go to shots/room/."""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "structures")]
import kit  # noqa: E402
import mats  # noqa: E402
import preview  # noqa: E402

ROOT = kit.ROOT
HOME = os.path.join(ROOT, "game", "assets", "room")
ROOM = os.environ.get("ROOM_OUT") or HOME
SHOTS = os.path.join(ROOT, "shots", "room")
TEX = [os.path.join(HOME, "textures"), os.path.join(ROOT, "game", "assets", "textures")]
SIGNS = [os.path.join(ROOM, "signs"), os.path.join(HOME, "signs"), os.path.join(ROOT, "game", "assets", "structures", "signs")]
Nodes, lin = preview.Nodes, preview.lin
B = lambda p: Vector((p[0], -p[2], p[1]))     # noqa: E731  the game's axes to Blender's


def find(dirs, *parts):
    for d in dirs:
        p = os.path.join(d, *parts)
        if os.path.exists(p):
            return p
    return None


def tile_images(N, name, uv):
    """diff, nor, arm of a texture set, as colour sockets."""
    out = []
    for k in ("diff", "nor", "arm"):
        p = find(TEX, name, "%s_%s.jpg" % (name, k)) or find([os.path.join(HOME, "props")], "%s_%s.jpg" % (name, k))
        if p is None:
            print("MISSING TEXTURE", name, k)
            out.append((0.5, 0.5, 1.0) if k == "nor" else (0.8, 0.8, 0.8))
        else:
            out.append(N.image(p, uv, k != "diff"))
    return out


def shade(mat, clay=False, bake=False):
    """The game's surface.gdshader in Blender's nodes. bake: no metal, so that everything has a diffuse colour."""
    name = mat.name.split(".")[0]
    spec = kit.MATERIALS.get(name, {})
    N = Nodes(mat)
    out = N.new("ShaderNodeOutputMaterial")
    p = N.new("ShaderNodeBsdfPrincipled")
    N.t.links.new(p.outputs[0], out.inputs[0])
    vc = N.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    R, G, Bc = N.new("ShaderNodeSeparateColor", Color=vc.outputs[0]).outputs
    tc = N.new("ShaderNodeTexCoord")
    if clay:
        N.put(p.inputs["Base Color"], N.mix(1.0, (0.5, 0.49, 0.47), N.new("ShaderNodeCombineColor", Red=R, Green=R, Blue=R).outputs[0], "MULTIPLY"))
        p.inputs["Roughness"].default_value = 0.8
        return
    if "glow" in spec:
        c = lin(spec["flat"])
        p.inputs["Base Color"].default_value = (*c, 1)
        p.inputs["Emission Color"].default_value = (*c, 1)
        p.inputs["Emission Strength"].default_value = 0.0 if bake else spec["glow"]
        return
    if spec.get("glass"):
        tr, gl = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfPrincipled")
        gl.inputs["Base Color"].default_value = (*lin(spec["flat"]), 1)
        gl.inputs["Roughness"].default_value = spec["rough"]
        m = N.new("ShaderNodeMixShader")
        fr = N.new("ShaderNodeFresnel", IOR=1.5)
        N.put(m.inputs[0], N.math("ADD", N.math("MULTIPLY", fr.outputs[0], 0.9), spec.get("milk", 0.10), cl=True))
        N.t.links.new(tr.outputs[0], m.inputs[1])
        N.t.links.new(gl.outputs[0], m.inputs[2])
        N.t.links.new(m.outputs[0], out.inputs[0])
        mat.surface_render_method = "BLENDED"
        return
    rough = metal = None
    lum = 0.4
    if name.startswith("sign_"):
        f = find(SIGNS, name[5:] + ".png")
        if f is None:
            print("MISSING SIGN", name)
            base = (0.6, 0.1, 0.6)
        else:
            base = N.image(f, tc.outputs["UV"])
            if bake and not spec.get("lit"):                         # letters 2 mm over a wall would leave a halo on it: only what is baked sees them
                mx = N.new("ShaderNodeMixShader")
                N.t.links.new(N.new("ShaderNodeLightPath").outputs["Is Camera Ray"], mx.inputs[0])
                N.t.links.new(N.new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1])
                N.t.links.new(p.outputs[0], mx.inputs[2])
                N.t.links.new(mx.outputs[0], out.inputs[0])
            else:
                N.put(p.inputs["Alpha"], N.math("GREATER_THAN", base.node.outputs[1], 0.35))
        rough = 0.62
        if spec.get("lit"):
            N.put(p.inputs["Emission Color"], base)
            p.inputs["Emission Strength"].default_value = 0.0 if bake else spec["lit"]
    elif "set" in spec:
        mp = N.new("ShaderNodeMapping", Vector=tc.outputs["UV"])
        mp.inputs["Scale"].default_value = (1.0 / spec["tile"],) * 3
        base, nor, arm = tile_images(N, spec["set"], mp.outputs[0])
        lum = N.new("ShaderNodeRGBToBW", Color=base).outputs[0]
        if spec.get("desaturate"):
            hs = N.new("ShaderNodeHueSaturation", Color=base)
            hs.inputs["Saturation"].default_value = 1 - spec["desaturate"]
            base = hs.outputs[0]
        if spec.get("tint"):
            base = N.mix(1.0, base, lin(spec["tint"]), "MULTIPLY")
        a = N.new("ShaderNodeSeparateColor", Color=arm)
        rough, metal = a.outputs[1], a.outputs[2]
        nm = N.new("ShaderNodeNormalMap", Color=nor)
        N.put(p.inputs["Normal"], nm.outputs[0])
    else:
        base = lin(spec.get("flat", "808080"))
        geo = N.new("ShaderNodeNewGeometry")
        nz = N.new("ShaderNodeTexNoise", Vector=geo.outputs["Position"], Scale=2.7, Detail=5.0).outputs[0]
        rough = N.math("ADD", spec.get("rough", 0.7), N.math("MULTIPLY", N.math("SUBTRACT", nz, 0.5), 0.35), cl=True)
        metal = spec.get("metal", 0.0)
        lum = 0.4
    v = N.math("ADD", 0.9, N.math("MULTIPLY", Bc, 0.2))
    base = N.mix(1.0, base, N.new("ShaderNodeCombineColor", Red=v, Green=v, Blue=v).outputs[0], "MULTIPLY")
    grime = N.math("SUBTRACT", 1.0, R)
    b = N.math("ADD", N.math("MULTIPLY", grime, 1.25), N.math("MULTIPLY", N.math("SUBTRACT", 0.5, lum), 0.5))
    b = N.math("MULTIPLY", N.math("SUBTRACT", b, 0.15), 1.43, cl=True)
    base = N.mix(N.math("MULTIPLY", b, 0.75), base, N.mix(1.0, base, (0.36, 0.29, 0.22), "MULTIPLY"))
    w = N.math("MULTIPLY", N.math("SUBTRACT", N.math("MULTIPLY", G, N.math("ADD", 0.6, lum)), 0.55), 2.9, cl=True)
    base = N.mix(N.math("MULTIPLY", w, 0.5), base, N.mix(1.0, base, (1.35, 1.35, 1.35), "MULTIPLY"))
    N.put(p.inputs["Base Color"], base)
    N.put(p.inputs["Roughness"], N.math("ADD", rough, N.math("MULTIPLY", b, 0.2), cl=True))
    if metal is not None and not bake:
        N.put(p.inputs["Metallic"], N.math("MULTIPLY", metal, N.math("SUBTRACT", 1.0, N.math("MULTIPLY", b, 0.6))))


def load(path, mat=None, tag=""):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    if mat is not None:
        for o in new:
            if o.parent is None:
                o.matrix_world = mat @ o.matrix_world
    return new


def place(at, yaw):
    """Matrix for a file (front +Y in Blender = -z in the game) at a place of the game, turned about y."""
    return Matrix.Translation(B(at)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")


def dress(obs, clay=False, bake=False, done={}):
    for o in obs:
        if o.type != "MESH":
            continue
        for s in o.material_slots:
            if s.material is None:
                continue
            n = s.material.name.split(".")[0]
            if n not in done:
                shade(s.material, clay, bake)
                done[n] = s.material
            s.material = done[n]


def person(name, x, z, yaw):
    d = os.path.join(ROOT, "game", "assets", "characters", "humans")
    p = os.path.join(d, name + ".glb")
    if not os.path.exists(p):
        return []
    obs = load(p, place((x, 0, z), yaw))
    for o in obs:
        if o.type == "ARMATURE":
            o.animation_data_clear()
        for s in o.material_slots:
            m = s.material
            if m is None or m.get("done"):
                continue
            part = m.name.split(".")[0]
            f = {k: next((os.path.join(d, "%s_%s_%s.%s" % (name, part, k, e)) for e in ("png", "jpg") if os.path.exists(os.path.join(d, "%s_%s_%s.%s" % (name, part, k, e)))), None) for k in ("diff", "arm", "nor")}
            if not f["diff"]:
                continue
            m["done"] = 1
            N = Nodes(m)
            out = N.new("ShaderNodeOutputMaterial")
            b = N.new("ShaderNodeBsdfPrincipled")
            N.t.links.new(b.outputs[0], out.inputs[0])
            uv = N.new("ShaderNodeTexCoord").outputs["UV"]
            col = N.image(f["diff"], uv)
            N.put(b.inputs["Base Color"], col)
            if part == "hair":
                N.put(b.inputs["Alpha"], col.node.outputs[1])
            if f["arm"]:
                a = N.new("ShaderNodeSeparateColor", Color=N.image(f["arm"], uv, True))
                N.put(b.inputs["Roughness"], a.outputs[1])
            if f["nor"]:
                N.put(b.inputs["Normal"], N.new("ShaderNodeNormalMap", Color=N.image(f["nor"], uv, True)).outputs[0])
    return obs


def pose(obs, arms=62.0):
    """Arms down, out of the T of the skeleton."""
    for o in obs:
        if o.type != "ARMATURE":
            continue
        for b in o.pose.bones:
            n = b.name.lower()
            if "upperarm" in n.replace("_", "") or n in ("arm.l", "arm.r", "upper_arm.l", "upper_arm.r", "leftarm", "rightarm", "mixamorig:leftarm", "mixamorig:rightarm"):
                side = 1 if (b.head.x > 0) else -1
                m = b.matrix.copy()
                r = Matrix.Translation(m.translation) @ Matrix.Rotation(math.radians(arms) * side, 4, "Y") @ Matrix.Translation(-m.translation)
                b.matrix = r @ m
                bpy.context.view_layer.update()


def tray(level=1, clay=False):
    """The map on the table, 64 times smaller. level 1: ground only, 2: with its buildings."""
    d = os.path.join(ROOT, "game", "maps", "desert")
    h = np.fromfile(os.path.join(d, "height.f32"), np.float32).reshape(449, 449)
    st = 2
    h = h[::st, ::st]
    n = h.shape[0]
    a = np.linspace(-224, 224, n)
    X, Z = np.meshgrid(a, a)
    k = 1 / 64
    co = np.stack([X * k, -Z * k, h * k + 0.57], -1).reshape(-1, 3)
    i = np.arange(n * n).reshape(n, n)
    f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("tray")
    me.from_pydata([], [], [])
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32))
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.stack([(co[f.ravel(), 0] * 64 + 224) / 448, (co[f.ravel(), 1] * 64 + 224) / 448], -1).astype(np.float32).ravel())
    ob = bpy.data.objects.new("tray", me)
    bpy.context.collection.objects.link(ob)
    m = bpy.data.materials.new("tray_")
    N = Nodes(m)
    out = N.new("ShaderNodeOutputMaterial")
    p = N.new("ShaderNodeBsdfPrincipled", Roughness=0.95)
    N.t.links.new(p.outputs[0], out.inputs[0])
    uvn = N.new("ShaderNodeTexCoord").outputs["UV"]
    pos = N.new("ShaderNodeNewGeometry").outputs["Position"]

    def t(name, tile):
        mp = N.new("ShaderNodeMapping", Vector=pos)
        mp.inputs["Scale"].default_value = (64 / tile,) * 3
        return N.image(find(TEX, name, name + "_diff.jpg"), mp.outputs[0])
    sp = N.image(os.path.join(d, "splat.png"), uvn, True)
    c = N.new("ShaderNodeSeparateColor", Color=sp).outputs
    base = t("gravelly_sand", 7.0)
    for q, (nm, tl) in zip(c, (("dry_ground_rocks", 9.0), ("aerial_rocks_02", 24.0), ("asphalt_02", 6.0))):
        if find(TEX, nm, nm + "_diff.jpg"):
            base = N.mix(q, base, t(nm, tl))
    N.put(p.inputs["Base Color"], (0.5, 0.45, 0.38) if clay else base)
    me.materials.append(m)
    obs = [ob]
    rim = preview.simple("rim_", (0.36, 0.23, 0.12), 0.6)
    for s in (-1, 1):
        for ax in (0, 1):
            me = bpy.data.meshes.new("rim")
            w = [3.664 * 2 if ax else 0.154, 0.154 if ax else 3.51 * 2]
            cx, cy = (0, s * 3.587) if ax else (s * 3.587, 0)
            v = [(cx + sx * w[0] / 2, cy + sy * w[1] / 2, z) for z in (0.30, 0.92) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            me.materials.append(rim)
            o = bpy.data.objects.new("rim", me)
            bpy.context.collection.objects.link(o)
            obs.append(o)
    if level > 1:
        lay = json.load(open(os.path.join(d, "layout.json"), encoding="utf-8"))
        items = lay["structures"] if isinstance(lay, dict) else lay
        lib = {}
        for it in items:
            sid = it["id"]
            if sid not in lib:
                f = os.path.join(ROOT, "game", "assets", "structures", sid + ".glb")
                if not os.path.exists(f):
                    lib[sid] = None
                    continue
                q = [o for o in load(f) if o.type == "MESH"]
                dress(q, clay)
                keep = [(o.data, o.matrix_world.copy()) for o in q if "col" not in o.name.lower().split("_")[-1] and not o.name.lower().endswith(("-colonly", "-col")) and "collision" not in o.name.lower()]
                for o in q:
                    bpy.data.objects.remove(o, do_unlink=True)
                lib[sid] = keep
            for me, mw in lib[sid] or []:
                o = bpy.data.objects.new(sid, me)
                bpy.context.collection.objects.link(o)
                y = it.get("y")
                if y is None:                                       # it stands on the ground
                    i, j = (int(min(n - 1, max(0, round((it[c] + 224) / 448 * (n - 1))))) for c in ("z", "x"))
                    y = float(h[i, j])
                o.matrix_world = Matrix.Translation((it["x"] * k, -it["z"] * k, 0.57 + y * k)) @ Matrix.Rotation(math.radians(it.get("yaw", 0.0)), 4, "Z") @ Matrix.Scale(k, 4) @ mw
                obs.append(o)
    return obs


def lamps(info, bright=1.0, only=None, power=1.0):
    """The lamps of room.json as Blender's. Returns {group: [objects]}."""
    out = {}
    for q in info["lamps"]:
        if only and q["group"] not in only:
            continue
        w = q["energy"] * 4 * math.pi ** 2 * bright * power
        k = q["kind"]
        c = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in q["colour"]]
        if k == "tube":
            li = bpy.data.lights.new(q["id"], "AREA")
            li.shape = "RECTANGLE"
            li.size, li.size_y = q["length"], q.get("size", 0.1)
            li.energy = w / math.pi * 1.0      # an area light sends P/(pi) into its axis, a point P/(4 pi^2)
            li.energy = w / 4.0
        else:
            li = bpy.data.lights.new(q["id"], "SPOT" if k == "spot" else "POINT")
            li.energy = w
            li.shadow_soft_size = min(q.get("size", 0.05), 0.12)
            if k == "spot":
                li.spot_size = math.radians(min(q["cone"], 89) * 2)
                li.spot_blend = 0.6
        li.color = c
        li.use_shadow = True
        o = bpy.data.objects.new(q["id"], li)
        bpy.context.collection.objects.link(o)
        d = B(q["dir"])
        if k == "tube":
            x = B(q["along"]).normalized()
            z = -d.normalized()
            o.matrix_world = Matrix.Translation(B(q["at"])) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
        else:
            o.matrix_world = Matrix.Translation(B(q["at"])) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
        out.setdefault(q["group"], []).append(o)
    return out


def camera(at, look, fov, size):
    c = bpy.data.cameras.new("cam")
    c.sensor_fit = "VERTICAL"
    c.angle = math.radians(fov)
    c.clip_start, c.clip_end = 0.02, 80
    o = bpy.data.objects.new("cam", c)
    bpy.context.collection.objects.link(o)
    a, b = B(at), B(look)
    o.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    s = bpy.context.scene
    s.camera = o
    s.render.resolution_x, s.render.resolution_y = size
    return o


def engine(cycles=0, gpu=False, exposure=0.0):
    s = bpy.context.scene
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 92
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.025, 0.035, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.15
    s.world = w
    if cycles:
        s.render.engine = "CYCLES"
        s.cycles.samples = cycles
        s.cycles.use_adaptive_sampling = True
        s.cycles.adaptive_threshold = 0.03
        s.cycles.use_denoising = True
        s.cycles.denoiser = "OPENIMAGEDENOISE"
        s.cycles.max_bounces = 7
        s.cycles.diffuse_bounces = 4
        s.cycles.glossy_bounces = 3
        s.cycles.transparent_max_bounces = 16
        s.cycles.sample_clamp_indirect = 3.0
        s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
        s.cycles.device = "CPU"
        s.render.threads_mode = "FIXED"
        s.render.threads = 10
        if gpu:
            pr = bpy.context.preferences.addons["cycles"].preferences
            pr.compute_device_type = "OPTIX"
            pr.get_devices()
            for d in pr.devices:
                d.use = d.type == "OPTIX"
            s.cycles.device = "GPU"
            s.cycles.texture_limit_render = "1024"
    else:
        s.render.engine = "BLENDER_EEVEE"
        s.eevee.taa_render_samples = 32
        s.eevee.use_raytracing = True
        s.eevee.use_shadows = True


REGULARS = [("svetlana", 0), ("ron", 1), ("pat", 5), ("father_mike", 6), ("denise", 4), ("terry", 2), ("kev", 3), ("marcus", 7)]


def scene(info, people=1, level=1, clay=False, bake=False, zones=None):
    kit.reset()
    kit.MATERIALS.update(json.load(open(os.path.join(ROOT, "game", "maps", "env_materials.json"), encoding="utf-8")))
    kit.MATERIALS.update(mats.ROOM)                                  # newer than what the game has
    work = os.path.join(ROOT, ".cache", "room_env")
    if zones is None:
        obs = load(os.path.join(ROOM, "room.glb"))
    else:
        obs = []
        for f in sorted(os.listdir(work)):
            if f.endswith(".glb") and (not zones or f[:-4] in zones):
                obs += load(os.path.join(work, f))
    dress(obs, clay, bake)
    for k, q in info["nodes"].items():
        p = os.path.join(ROOM, q["file"])
        if os.path.exists(p):
            dress(load(p, place(q["at"], q["yaw"])), clay, bake)
    if level:
        tray(level, clay)
    if people:
        x, z = info["stand"]["dale"]
        crew = [("dale", x, z, -90.0)]
        if people > 1:
            for name, i in REGULARS[:people]:
                x, z = info["stand"]["table"][i]
                crew.append((name, x, z, math.degrees(math.atan2(x, z)) if abs(abs(x) - abs(z)) < 0.1 else (90.0 if x > 3.9 else -90.0 if x < -3.9 else 0.0 if z > 0 else 180.0)))
        for name, x, z, yaw in crew:
            pose(person(name, x, z, yaw))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def opt(k, d=None):
        return a[a.index(k) + 1] if k in a else d
    info = json.load(open(os.path.join(ROOM, "room.json"), encoding="utf-8"))
    size = [int(v) for v in opt("--size", "1120x630").split("x")]
    scene(info, int(opt("--people", "1")), int(opt("--map", "1")), "--clay" in a, zones=[z for z in opt("--zones", "").split(",") if z and z != "all"] if "--zones" in a else None)
    if "--fill" in a:                                   # plain light from everywhere, to judge shapes
        w = float(opt("--fill"))
        for x, z in ((-3, -3), (3, -3), (-3, 7), (3, 7)):
            li = bpy.data.lights.new("fill", "POINT")
            li.energy, li.shadow_soft_size = w, 0.6
            o = bpy.data.objects.new("fill", li)
            o.location = B((x, 3.0, z))
            bpy.context.collection.objects.link(o)
    lamps(info, float(opt("--bright", "1")), [int(v) for v in opt("--only", "").split(",") if v] or None)
    engine(int(opt("--samples", "0")), "--gpu" in a, float(opt("--exposure", "0")))
    views = []
    if "--view" in a:
        v = [float(q) for q in opt("--view").split(",")]
        views.append((opt("--name", "view"), v[:3], v[3:6], v[6] if len(v) > 6 else 50))
    else:
        want = opt("--cam", "menu")
        for c in info["cameras"]:
            if want == "all" or c["id"] in want.split(","):
                views.append((opt("--name", "") + c["id"], c["at"], c["look"], c["fov"]))
    os.makedirs(SHOTS, exist_ok=True)
    for name, at, look, fov in views:
        c = camera(at, look, fov, size)
        bpy.context.scene.render.filepath = os.path.join(SHOTS, name + ".jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(c, do_unlink=True)
        print("SHOT", bpy.context.scene.render.filepath)
