"""Stages our own models for the art on the kit boxes: one scene per box, plus a cut-out of the finished model for the sides.

blender -b -P boxart.py -- <out folder> [id ...] [--quick] [--no-cut] [--only-z]
Writes <id>.png (3:2), <id>_z.png (distance, for painted haze) and <id>_cut.png (see-through background).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..")).replace("\\", "/")
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT + "/tools/blender/vehicles")
sys.dont_write_bytecode = True

import bpy                                          # noqa: E402
import numpy as np                                  # noqa: E402
from mathutils import Euler, Matrix, Vector, noise          # noqa: E402

import kit                                          # noqa: E402
from roomkit import gpu, lin                        # noqa: E402

A = ROOT + "/game/assets/"
ENV = json.load(open(ROOT + "/game/maps/env_materials.json", encoding="utf-8"))
PAINT = {"repo": ((0.36, 0.09, 0.02), (0.75, 0.68, 0.52)), "widowmaker": ((0.55, 0.24, 0.02), (0.02, 0.02, 0.022)), "fat_tony": ((0.30, 0.02, 0.018), (0.62, 0.54, 0.38)),
         "mr_drippy": ((0.42, 0.16, 0.17), (0.62, 0.56, 0.44)), "last_ride": ((0.012, 0.011, 0.013), (0.60, 0.52, 0.36)), "low_life": ((0.10, 0.015, 0.14), (0.66, 0.60, 0.50))}
GLOW = [1.0]


# ---------------------------------------------------------------- materials

def tree(m):
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    o, p = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(p.outputs[0], o.inputs[0])
    return t, p


def mul(t, a, b, op="MULTIPLY"):
    q = t.nodes.new("ShaderNodeMix")
    q.data_type, q.blend_type = "RGBA", op
    q.inputs[0].default_value = 1.0
    for i, s in ((6, a), (7, b)):
        if isinstance(s, tuple):
            q.inputs[i].default_value = (*s[:3], 1)
        else:
            t.links.new(s, q.inputs[i])
    return q.outputs[2]


def picture(t, path, uv=None, data=False, box=None):
    q = t.nodes.new("ShaderNodeTexImage")
    q.image = bpy.data.images.load(path, check_existing=True)
    if data:
        q.image.colorspace_settings.name = "Non-Color"
    if box:
        q.projection, q.projection_blend = "BOX", 0.25
    if uv is not None:
        t.links.new(uv, q.inputs[0])
    return q


def shade(m, who, vc):
    """The game's named materials, near enough for a painting."""
    name = m.name.split(".")[0]
    t, p = tree(m)
    v = t.nodes.new("ShaderNodeVertexColor")
    v.layer_name = vc
    s = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(v.outputs[0], s.inputs[0])
    ao = t.nodes.new("ShaderNodeMapRange")                                   # openness to a multiplier
    ao.inputs[3].default_value, ao.inputs[4].default_value = 0.30, 1.0
    t.links.new(s.outputs[0], ao.inputs[0])
    g = t.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        t.links.new(ao.outputs[0], g.inputs[i])
    if name in ("shell", "guts"):
        f = A + "characters/big_earl_%s_" % name
        u = t.nodes.new("ShaderNodeUVMap")
        t.links.new(picture(t, f + "diff.jpg", u.outputs[0]).outputs[0], p.inputs["Base Color"])
        sp = t.nodes.new("ShaderNodeSeparateColor")
        t.links.new(picture(t, f + "arm.jpg", u.outputs[0], True).outputs[0], sp.inputs[0])
        t.links.new(sp.outputs[1], p.inputs["Roughness"])
        nm = t.nodes.new("ShaderNodeNormalMap")
        t.links.new(picture(t, f + "nor.png", u.outputs[0], True).outputs[0], nm.inputs["Color"])
        t.links.new(nm.outputs[0], p.inputs["Normal"])
        return
    d = ENV.get(name)
    if who == "struct" and name.startswith("sign_"):
        f = A + "structures/signs/%s.png" % name[5:]
        if os.path.exists(f):
            q = picture(t, f)
            t.links.new(mul(t, q.outputs[0], g.outputs[0]), p.inputs["Base Color"])
            t.links.new(q.outputs[1], p.inputs["Alpha"])
        p.inputs["Roughness"].default_value = 0.6
        return
    if who == "struct" and d and "set" in d:
        u = t.nodes.new("ShaderNodeUVMap")
        mp = t.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0 / d.get("tile", 2.0),) * 3
        t.links.new(u.outputs[0], mp.inputs[0])
        f = A + "textures/%s/%s_" % (d["set"], d["set"])
        c = picture(t, f + "diff.jpg", mp.outputs[0]).outputs[0]
        if d.get("desaturate"):
            h = t.nodes.new("ShaderNodeHueSaturation")
            h.inputs["Saturation"].default_value = 1 - d["desaturate"]
            t.links.new(c, h.inputs["Color"])
            c = h.outputs[0]
        if d.get("tint"):
            c = mul(t, c, lin(d["tint"]))
        t.links.new(mul(t, c, g.outputs[0]), p.inputs["Base Color"])
        sp = t.nodes.new("ShaderNodeSeparateColor")
        t.links.new(picture(t, f + "arm.jpg", mp.outputs[0], True).outputs[0], sp.inputs[0])
        t.links.new(sp.outputs[1], p.inputs["Roughness"])
        t.links.new(sp.outputs[2], p.inputs["Metallic"])
        nm = t.nodes.new("ShaderNodeNormalMap")
        t.links.new(picture(t, f + "nor.jpg", mp.outputs[0], True).outputs[0], nm.inputs["Color"])
        t.links.new(nm.outputs[0], p.inputs["Normal"])
        return
    if who == "struct" and d:
        col, met, rough, em = lin(d["flat"]), d.get("metal", 0.0), d.get("rough", 0.6), d.get("glow", 0.0)
    else:
        (col, met, rough), em = kit.PREVIEW.get(name, ((0.4, 0.4, 0.4), 0.0, 0.5)), kit.LOOK.get(name, (0, 0, 0, 0))[3]
        if who in PAINT and name in ("paint", "accent"):
            col = PAINT[who][0 if name == "paint" else 1]
            p.inputs["Coat Weight"].default_value, p.inputs["Coat Roughness"].default_value = 0.8, 0.06
    p.inputs["Metallic"].default_value, p.inputs["Roughness"].default_value = met, rough
    if em:
        p.inputs["Emission Color"].default_value = (*col, 1)
        p.inputs["Emission Strength"].default_value = em * GLOW[0]
    if name in kit.OWN_LIGHT:
        return
    n = t.nodes.new("ShaderNodeTexNoise")
    tc = t.nodes.new("ShaderNodeTexCoord")
    t.links.new(tc.outputs["Object"], n.inputs["Vector"])
    n.inputs["Scale"].default_value = 9
    r = t.nodes.new("ShaderNodeMapRange")
    r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = 0.35, 0.75, 1.0, 0.72
    t.links.new(n.outputs[0], r.inputs[0])
    gg = t.nodes.new("ShaderNodeCombineColor")
    for i in range(3):
        t.links.new(r.outputs[0], gg.inputs[i])
    t.links.new(mul(t, mul(t, tuple(col), g.outputs[0]), gg.outputs[0]), p.inputs["Base Color"])


# ---------------------------------------------------------------- things on stage

def bring(path, who, at=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
    old, mats = set(bpy.data.objects), set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=A + path)
    new = [o for o in bpy.data.objects if o not in old]
    meshes = [o for o in new if o.type == "MESH"]
    for o in [q for q in meshes if q.name.split(".")[0].endswith("_col")]:
        meshes.remove(o)
        new.remove(o)
        bpy.data.objects.remove(o)
    vc = next((o.data.color_attributes[0].name for o in meshes if o.data.color_attributes), "Color")
    for m in [m for m in bpy.data.materials if m not in mats]:
        shade(m, who, vc)
    top = bpy.data.objects.new(who + "_root", None)
    bpy.context.scene.collection.objects.link(top)
    for o in new:
        if o.parent is None:
            o.parent = top
    top.rotation_mode = "XYZ"
    top.matrix_world = Matrix.Translation(at) @ Euler((0, 0, math.radians(yaw))).to_matrix().to_4x4() @ Euler((math.radians(pitch), math.radians(roll), 0)).to_matrix().to_4x4() \
        @ Matrix.Scale(scale, 4)
    bpy.context.view_layer.update()
    return top, new


def car(id_, at=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, steer=0.0, gun=None, guns=()):
    """pitch > 0 lifts the nose, yaw turns the nose from +Y toward -X."""
    top, new = bring("vehicles/%s.glb" % id_, id_, at, yaw, pitch, roll)
    by = {o.name.split(".")[0]: o for o in new}
    for w in ("wheel_fl", "wheel_fr"):
        by[w].rotation_mode = "XYZ"
        by[w].rotation_euler.z += math.radians(steer)
    for g, mount in ([(gun, "mount_roof")] if gun else []) + list(guns):
        t2, _ = bring("guns/%s.glb" % g, "gun")
        t2.parent = by[mount]
        t2.matrix_parent_inverse = Matrix.Identity(4)
        t2.matrix_basis = Matrix.Identity(4)
    return top, by


def struct(id_, at=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, scale=1.0):
    return bring("structures/%s.glb" % id_, "struct", at, yaw, pitch, roll, scale)


def earl(clip, sec, at=(0, 0, 0), yaw=0.0, scale=9.4):
    top, new = bring("characters/big_earl.glb", "earl", at, yaw, scale=scale)
    arm = next(o for o in new if o.type == "ARMATURE")
    act = next(a for a in bpy.data.actions if a.name.split(".")[0].split("_big")[0] == clip or a.name.startswith(clip))
    ad = arm.animation_data or arm.animation_data_create()
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    ad.action = act
    if hasattr(act, "slots") and len(act.slots):
        ad.action_slot = act.slots[0]
    sc = bpy.context.scene
    sc.frame_set(int(round(sec * sc.render.fps)))
    return top, new


def sheet_mesh(name, fn, nx, ny, x0, x1, y0, y1, m):
    xs, ys = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
    v = [(x, y, fn(x, y)) for y in ys for x in xs]
    w = nx + 1
    f = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def earth(name, sets, tile, tint=(1, 1, 1), rough=None):
    """Ground from two scanned sets mixed by large noise."""
    m = bpy.data.materials.new(name)
    t, p = tree(m)
    ge = t.nodes.new("ShaderNodeNewGeometry")
    out = []
    for k, st in enumerate(sets):
        mp = t.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0 / tile,) * 3
        mp.inputs["Rotation"].default_value = (0, 0, 0.7 * k)
        t.links.new(ge.outputs["Position"], mp.inputs[0])
        f = A + "textures/%s/%s_" % (st, st)
        out.append((picture(t, f + "diff.jpg", mp.outputs[0], box=True).outputs[0], picture(t, f + "nor.jpg", mp.outputs[0], True, True).outputs[0]))
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.16
    n.inputs["Detail"].default_value = 6
    t.links.new(ge.outputs["Position"], n.inputs["Vector"])
    r = t.nodes.new("ShaderNodeMapRange")
    r.inputs[1].default_value, r.inputs[2].default_value = 0.42, 0.60
    t.links.new(n.outputs[0], r.inputs[0])
    res = []
    for i in (0, 1):
        x = t.nodes.new("ShaderNodeMix")
        x.data_type = "RGBA"
        t.links.new(r.outputs[0], x.inputs[0])
        t.links.new(out[0][i], x.inputs[6])
        t.links.new(out[-1][i], x.inputs[7])
        res.append(x.outputs[2])
    t.links.new(mul(t, res[0], tuple(tint)), p.inputs["Base Color"])
    nm = t.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.4
    t.links.new(res[1], nm.inputs["Color"])
    t.links.new(nm.outputs[0], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = rough or 0.92
    return m


def hills(x, y, s=1.0, seed=0.0):
    p = Vector((x * 0.035, y * 0.035, seed))
    return (noise.noise(p) * 0.9 + noise.noise(p * 2.7) * 0.35 + noise.noise(p * 9) * 0.07) * s


def desert(tint=(1.15, 0.92, 0.74), bumps=0.8, flat=9.0, seed=0.0, sets=("dry_ground_rocks", "gravelly_sand"), mesas=True, rocks=140, mesa_tint=(1.25, 0.75, 0.52)):
    def h(x, y):
        d = math.hypot(x, y)
        return hills(x, y, bumps, seed) * min(1.0, max(0.0, (d - flat) / 14.0)) + 0.05 * noise.noise(Vector((x * 0.9, y * 0.9, seed)))
    g = earth("ground", sets, 3.2, tint)
    near = sheet_mesh("near", h, 150, 150, -45, 45, -60, 40, g)
    far = sheet_mesh("far", lambda x, y: h(x, y) - 0.6 if abs(x) < 44 and -59 < y < 39 else h(x, y) * 1.6, 90, 90, -900, 900, -1200, 200, g)
    if rocks:
        rn = np.random.default_rng(int(seed * 10) + 5)
        rm = earth("stone", ("cliff_side", "dark_rock"), 1.4, tint)
        me = []
        for k in range(4):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
            o = bpy.context.object
            o.data.materials.append(rm)
            for v in o.data.vertices:
                q = v.co * 1.3
                v.co *= 1 + 0.45 * noise.noise(q + Vector((k * 7, 0, 0))) + 0.18 * noise.noise(q * 3.1 + Vector((k * 3, 1, 0)))
                v.co.z *= 0.62
            me.append(o.data)
            bpy.data.objects.remove(o)
        for _ in range(rocks):
            x, y = rn.uniform(-26, 26), rn.uniform(-34, 13)
            if abs(x) < 2.4 and -4 < y < 5:
                continue
            o = bpy.data.objects.new("rock", me[rn.integers(4)])
            s = 0.05 + 0.32 * rn.random() ** 4
            o.scale = (s, s * rn.uniform(0.7, 1.3), s)
            o.rotation_euler = (0, 0, rn.uniform(0, 6))
            o.location = (x, y, h(x, y) + s * 0.15)
            bpy.context.scene.collection.objects.link(o)
    if mesas:
        mm_ = earth("mesa", ("cliff_side", "cliff_side"), 60.0, mesa_tint)
        rn = np.random.default_rng(int(seed * 100) + 1)
        for i in range(9):
            a = math.radians(180 + rn.uniform(-62, 62))
            d = rn.uniform(420, 820)
            w, hh = rn.uniform(50, 150), rn.uniform(34, 92)
            cx, cy = d * math.sin(a), d * math.cos(a)
            V, F, n = [], [], 40
            prof = ((1.9, 0), (1.35, 0.42), (1.06, 0.52), (1.0, 0.94), (0.92, 1.0), (0.0, 1.02))
            for r_, z_ in prof:
                for j in range(n):
                    b = j / n * 2 * math.pi
                    q = 1 + 0.35 * noise.noise(Vector((math.cos(b) * 1.6 + i * 5, math.sin(b) * 1.6, z_ * 0.6))) + 0.12 * noise.noise(Vector((math.cos(b) * 7, math.sin(b) * 7, i)))
                    V.append((cx + w * r_ * q * math.cos(b), cy + w * r_ * q * 0.7 * math.sin(b), hh * z_ - 4))
            for k in range(len(prof) - 1):
                for j in range(n):
                    j2 = (j + 1) % n
                    F.append((k * n + j, k * n + j2, (k + 1) * n + j2, (k + 1) * n + j))
            m = bpy.data.meshes.new("mesa")
            m.from_pydata(V, [], F)
            m.materials.append(mm_)
            o = bpy.data.objects.new("mesa", m)
            bpy.context.scene.collection.objects.link(o)
    return h


def puffs(spots, col=(0.62, 0.44, 0.30), dens=0.75, seed=0, cam=None, glow=0.0):
    """Dust as soft cards that face the camera: (x, y, z, size) each."""
    m = bpy.data.materials.new("dust%d" % seed)
    t, p = tree(m)
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    tc = t.nodes.new("ShaderNodeTexCoord")
    oi = t.nodes.new("ShaderNodeObjectInfo")
    ns = t.nodes.new("ShaderNodeTexNoise")
    ns.noise_dimensions = "4D"
    ns.inputs["Scale"].default_value = 1.7
    ns.inputs["Detail"].default_value = 7
    ns.inputs["Roughness"].default_value = 0.62
    t.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    w = t.nodes.new("ShaderNodeMath")
    w.operation = "MULTIPLY"
    w.inputs[1].default_value = 40
    t.links.new(oi.outputs["Random"], w.inputs[0])
    t.links.new(w.outputs[0], ns.inputs["W"])
    ln = t.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    t.links.new(tc.outputs["Object"], ln.inputs[0])
    a = t.nodes.new("ShaderNodeMapRange")
    a.interpolation_type = "SMOOTHSTEP"
    a.inputs[1].default_value, a.inputs[2].default_value, a.inputs[3].default_value, a.inputs[4].default_value = 0.12, 0.96, 1.0, 0.0
    t.links.new(ln.outputs["Value"], a.inputs[0])
    b = t.nodes.new("ShaderNodeMapRange")
    b.inputs[1].default_value, b.inputs[2].default_value = 0.40, 0.66
    t.links.new(ns.outputs[0], b.inputs[0])
    c = t.nodes.new("ShaderNodeMath")
    c.operation = "MULTIPLY"
    t.links.new(a.outputs[0], c.inputs[0])
    t.links.new(b.outputs[0], c.inputs[1])
    d = t.nodes.new("ShaderNodeMath")
    d.operation, d.use_clamp = "MULTIPLY", True
    d.inputs[1].default_value = dens
    t.links.new(c.outputs[0], d.inputs[0])
    p.inputs["Base Color"].default_value = (*col, 1)
    p.inputs["Roughness"].default_value = 1.0
    p.inputs["Specular IOR Level"].default_value = 0.0
    if glow:
        p.inputs["Emission Color"].default_value = (*col, 1)
        p.inputs["Emission Strength"].default_value = glow
    tl, ad = t.nodes.new("ShaderNodeBsdfTranslucent"), t.nodes.new("ShaderNodeMixShader")
    tl.inputs[0].default_value = (*col, 1)
    ad.inputs[0].default_value = 0.5
    t.links.new(p.outputs[0], ad.inputs[1])
    t.links.new(tl.outputs[0], ad.inputs[2])
    tr, mx = t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeMixShader")
    t.links.new(d.outputs[0], mx.inputs[0])
    t.links.new(tr.outputs[0], mx.inputs[1])
    t.links.new(ad.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new("puff")
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    for i, (x, y, z, s) in enumerate(spots):
        o = bpy.data.objects.new("puff", me)
        o.location, o.scale = (x, y, z), (s, s, s)
        bpy.context.scene.collection.objects.link(o)
        q = o.constraints.new("DAMPED_TRACK")
        q.target, q.track_axis = cam or bpy.context.scene.camera, "TRACK_Z"
        o.visible_shadow = False


def trail(a, b, n, s0, s1, spread, seed, z=0.4):
    r = np.random.default_rng(seed)
    o = []
    for i in range(n):
        t = i / max(1, n - 1)
        p = np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t + r.normal(0, spread * (0.3 + t), 3) * (1, 1, 0.35)
        s = s0 + (s1 - s0) * t
        o.append((p[0], p[1], max(p[2], 0) + z * s, s * r.uniform(0.8, 1.2)))
    return o


# ---------------------------------------------------------------- light and camera

def sky(hdr, rot=0.0, strength=1.0, tint=(1, 1, 1), gamma=1.0, sat=1.0):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    bg = next(n for n in t.nodes if n.type == "BACKGROUND")
    tc, mp, im = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeTexEnvironment")
    im.image = bpy.data.images.load(A + "skies/%s.hdr" % hdr)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    t.links.new(tc.outputs["Generated"], mp.inputs[0])
    t.links.new(mp.outputs[0], im.inputs[0])
    ga, hs = t.nodes.new("ShaderNodeGamma"), t.nodes.new("ShaderNodeHueSaturation")
    ga.inputs[1].default_value = gamma
    hs.inputs["Saturation"].default_value = sat
    t.links.new(im.outputs[0], ga.inputs[0])
    t.links.new(ga.outputs[0], hs.inputs["Color"])
    t.links.new(mul(t, hs.outputs[0], tint), bg.inputs[0])
    bg.inputs[1].default_value = strength


def aimed(kind, at, to, power, col, size=0.3, cone=None):
    d = bpy.data.lights.new("l", kind)
    d.energy, d.color = power, col
    if kind == "SUN":
        d.angle = math.radians(size)
    elif kind == "SPOT":
        d.spot_size, d.spot_blend, d.shadow_soft_size = math.radians(cone or 60), 0.5, size
    elif kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new("l", d)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def sun(az, el, power, col, soft=1.0):
    """az: where it stands, 0 behind the camera's subject at +Y ... 180 behind the subject."""
    a, e = math.radians(az), math.radians(el)
    return aimed("SUN", (100 * math.sin(a) * math.cos(e), 100 * math.cos(a) * math.cos(e), 100 * math.sin(e)), (0, 0, 0), power, col, soft)


def camera(at, to, lens=35, roll=0.0, dof=None):
    c = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", c)
    c.lens, c.clip_start, c.clip_end = lens, 0.05, 4000
    o.location = at
    q = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y")
    o.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    if dof:
        c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, dof[0], dof[1]
    bpy.context.view_layer.update()
    return o


# ---------------------------------------------------------------- the twelve scenes; every one returns its exposure

DAY = dict(hdr="wasteland_clouds_puresky")
DUSK = dict(hdr="kloppenheim_06_puresky")
NIGHT = dict(hdr="rogland_clear_night")


def s_repo():
    camera((3.1, 5.7, 0.55), (0.05, 0.0, 1.42), 38, roll=3)
    sky(**DAY, rot=60, strength=0.70, tint=(1.0, 0.72, 0.50), sat=1.2)
    sun(98, 13, 9.0, (1.0, 0.56, 0.26))
    aimed("AREA", (-3, 8, 3.0), (0, 0, 0.6), 420, (0.62, 0.72, 1.0), 4)
    desert(seed=1.0)
    car("repo", (0, 0, 0.0), yaw=20, pitch=2.4, roll=3.4, steer=-24, gun="nail_gun")
    struct("motel", (-34, -46, 0), yaw=8)
    for i in range(5):
        struct("telegraph_pole", (9.5 + i * 1.5, -8 - i * 24, 0), yaw=8)
    puffs(trail((1.6, -2.0, 0), (9.0, -10, 0), 18, 0.8, 3.2, 1.0, 3) + trail((-0.2, -2.4, 0), (3, -12, 0), 12, 0.8, 3.0, 1.0, 4) + [(1.15, -1.35, 0.35, 0.7), (1.8, -1.6, 0.45, 0.9)], seed=1, dens=0.85)
    return 0.35


def s_widowmaker():
    camera((-3.2, 5.6, 0.7), (-0.05, 0.1, 2.35), 34, roll=6)
    sky(**DAY, rot=200, strength=0.95, tint=(1.0, 0.80, 0.58), sat=1.25)
    sun(-72, 26, 8.5, (1.0, 0.72, 0.42))
    aimed("AREA", (4, 7, 1.0), (0, 0, 2.2), 420, (0.75, 0.80, 1.0), 4)
    desert(seed=2.0, bumps=2.4, flat=5)
    car("widowmaker", (0, 0, 1.55), yaw=-24, pitch=13, roll=-9, steer=18, gun="staple_gun")
    struct("stunt_ramp", (4.2, -13.0, 0), yaw=180 + 22)
    puffs(trail((0.9, -2.2, 1.0), (5.5, -10, 0.2), 16, 0.6, 2.6, 0.7, 5) + trail((-3, -4, 0), (6, -8, 0), 12, 1.4, 3.4, 1.8, 6), seed=2, dens=0.8)
    return 0.2


def s_fat_tony():
    camera((4.3, 7.0, 0.8), (0.15, 0.4, 2.0), 35, roll=-3)
    sky(**DUSK, rot=150, strength=0.8, tint=(1.0, 0.62, 0.42), sat=1.35)
    sun(88, 12, 8.0, (1.0, 0.48, 0.22))
    aimed("AREA", (-3, 10, 3), (0, 0, 1.4), 800, (0.70, 0.78, 1.0), 5)
    desert(seed=3.0)
    car("fat_tony", (0, -0.2, 0.52), yaw=16, pitch=13, roll=-4, steer=-14, gun="boomstick")
    struct("wreck_car_b", (-1.35, 1.75, -0.42), yaw=78, roll=5)
    struct("wreck_car_a", (7.5, -8.0, 0), yaw=-30)
    struct("wreck_car_b", (-7.5, -9.0, 0.0), yaw=140, roll=4)
    struct("grandstand", (-9, -34, 0), yaw=-14)
    puffs(trail((1.8, -1.6, 0), (6.5, -9, 0), 13, 0.9, 3.0, 1.0, 8) + trail((-1.8, 1.2, 0), (-5, -4, 0), 9, 0.7, 2.2, 0.8, 9), seed=3, dens=0.8)
    return 0.4


def s_mr_drippy():
    camera((-3.6, 6.4, 0.75), (0.15, 0.0, 1.95), 36, roll=3)
    sky(**DUSK, rot=10, strength=0.10, tint=(0.35, 0.50, 1.0))
    aimed("SPOT", (-6.8, 0.5, 7.5), (0, 0, 1.2), 4200, (1.0, 0.72, 0.40), 0.2, 62)
    aimed("AREA", (6, -4.5, 4.0), (0, 0, 1.4), 620, (1.0, 0.20, 0.42), 2)
    aimed("AREA", (1.5, 8.5, 1.4), (0, 0, 1.2), 170, (0.55, 0.72, 1.0), 3)
    GLOW[0] = 5.0
    desert(seed=4.0, tint=(0.62, 0.62, 0.72), mesas=False, sets=("asphalt_02", "asphalt_02"), rocks=0, flat=60)
    _, by = car("mr_drippy", (0, 0, 0), yaw=-20, roll=2.5, steer=20, gun="glue_gun")
    for n in ("headlight_l", "headlight_r"):
        q = by[n].matrix_world.translation
        aimed("SPOT", q, q + Vector((3.4, 9, -0.9)), 500, (1.0, 0.86, 0.60), 0.05, 50)
    struct("diner", (9.5, -19, 0), yaw=-20)
    struct("street_light_old", (-6.2, -2.5, 0), yaw=-90)
    struct("trailer_home_a", (-13, -24, 0), yaw=24)
    puffs(trail((1.2, -2.4, 0), (6, -10, 0), 12, 0.7, 2.8, 0.9, 12), col=(0.40, 0.42, 0.50), seed=4, dens=0.55)
    puffs([(x, y, 1.0, 5.5) for x, y in ((9, -13), (2, -17), (-7, -15), (-13, -12))], col=(0.35, 0.38, 0.50), seed=5, dens=0.35)
    return 0.8


def s_last_ride():
    camera((-3.3, 6.5, 0.5), (0.55, 0.0, 1.35), 32, roll=1.5)
    sky(**NIGHT, rot=40, strength=0.42, tint=(0.40, 0.58, 1.0))
    sun(-110, 30, 2.6, (0.55, 0.70, 1.0), 0.6)
    aimed("AREA", (-5, 4, 2.0), (0, 0, 0.8), 150, (1.0, 0.70, 0.42), 3)
    GLOW[0] = 4.0
    desert(seed=5.0, tint=(0.75, 0.72, 0.70), mesas=False, rocks=60)
    _, by = car("last_ride", (0, 0, 0), yaw=-20, steer=14, gun="nail_gun")
    for n in ("headlight_l", "headlight_r"):
        q = by[n].matrix_world.translation
        aimed("SPOT", q, q + Vector((3.4, 9, -0.7)), 520, (1.0, 0.84, 0.58), 0.05, 46)
    struct("chapel", (9.0, -20, 0), yaw=-20)
    aimed("POINT", (7.6, -16.6, 2.4), (0, 0, 0), 1100, (1.0, 0.55, 0.20), 0.6)
    for i, (x, y, w) in enumerate(((-3.8, -3.6, -8), (-6.0, -6.5, 12), (4.4, -3.6, -14), (-7.8, -3.6, -4), (-3.6, -9, 0), (5.8, -0.6, -24), (-10.5, -9, 6))):
        struct(("grave_a", "grave_b", "grave_c")[i % 3], (x, y, 0), yaw=w, roll=(-4, 3, 6, -2)[i % 4])
    puffs([(x, y, 0.3, s) for x, y, s in ((7, -9, 4.5), (0, -11, 5), (-7, -10, 4.5), (-3, -5, 2.6), (4, -5, 2.8), (-12, -14, 6), (14, -14, 6))], col=(0.36, 0.44, 0.62), seed=6, dens=0.42)
    return 1.0


def s_low_life():
    camera((3.7, 5.5, 0.42), (0.15, 0.0, 1.5), 37, roll=-3)
    sky(**DUSK, rot=190, strength=0.42, tint=(0.85, 0.42, 0.85), sat=1.4)
    sun(76, 9, 5.5, (1.0, 0.40, 0.30))
    aimed("AREA", (6, -4, 3.0), (0, 0, 1.0), 900, (0.95, 0.12, 0.60), 3)
    aimed("AREA", (-3.5, 7, 3), (0, 0, 0.8), 330, (0.55, 0.75, 1.0), 3)
    GLOW[0] = 3.5
    desert(seed=6.0, tint=(0.70, 0.62, 0.70), sets=("asphalt_02", "asphalt_02"), rocks=0, flat=60)
    car("low_life", (0, 0, 0.28), yaw=22, pitch=13, roll=5, steer=-22, gun="staple_gun")
    struct("motel", (-25, -38, 0), yaw=-2)
    struct("start_gate", (14, -42, 0), yaw=-24)
    puffs(trail((1.3, -2.4, 0), (5, -8, 0), 10, 0.6, 2.0, 0.7, 21), col=(0.55, 0.38, 0.55), seed=7, dens=0.6)
    return 0.7


def s_big_earl():
    camera((2.4, 19.0, 1.7), (-0.2, 0, 7.9), 25, roll=-3)
    sky(**DAY, rot=95, strength=0.85, tint=(1.0, 0.66, 0.46), sat=1.25)
    sun(222, 20, 9.0, (1.0, 0.60, 0.30))
    aimed("AREA", (16, 18, 6), (0, 0, 9), 9000, (0.60, 0.72, 1.0), 10)
    aimed("AREA", (-3, 14, 0.8), (0, 0, 9), 3000, (1.0, 0.55, 0.28), 6)
    desert(seed=7.0, flat=22)
    earl("stomp", 0.8, (0.4, 0, 0), yaw=8)
    struct("gas_station", (-17, -19, 0), yaw=32)
    car("repo", (4.0, 6.6, 0.0), yaw=-34, roll=3, steer=14)
    struct("water_tower", (24, -44, 0))
    puffs(trail((3.2, 4.8, 0), (1, 0, 0), 9, 0.7, 2.2, 0.8, 31) + trail((-4, 0, 0), (6, -3, 0), 10, 2.0, 3.4, 1.6, 32), seed=8, dens=0.75)
    return 0.35


def s_tank_wagon():
    camera((8.6, 11.2, 1.1), (0.4, -1.2, 2.95), 27, roll=0)
    sky(**DUSK, rot=60, strength=0.75, tint=(1.0, 0.70, 0.50), sat=1.25)
    sun(112, 12, 8.0, (1.0, 0.55, 0.28))
    aimed("AREA", (4, 16, 5), (0, 0, 2), 1500, (0.62, 0.74, 1.0), 6)
    desert(seed=8.0, flat=14)
    for i in range(-3, 9):
        struct("rail_track", (0, i * -12.0, 0.45))
    struct("tank_car", (0, 0, 0.45))
    struct("boxcar", (0, -14.2, 0.45))
    for i in range(6):
        struct("telegraph_pole", (-8.5, 6 - i * 26, 0), yaw=0)
    puffs(trail((3, -5, 0), (7, -24, 0), 8, 1.6, 4.0, 1.6, 41), seed=9, dens=0.45)
    return 0.35


def finer(o, size):
    """Cuts long edges until a crumpled roof has something to crumple."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for _ in range(5):
        e = [q for q in bm.edges if q.calc_length() > size]
        if not e:
            break
        bmesh.ops.subdivide_edges(bm, edges=e, cuts=1)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(o.data)
    bm.free()


def fold(objs, mid=-0.75, flat=2.3, low=0.75, slope=0.62):
    """The canopy (y above -1.3, 5 m up) lies on the ground in the middle and still leans on its outer posts; the sign has come down in one piece."""
    tilt = Matrix.Translation((-3.6, 9.6, 1.2)) @ Matrix.Rotation(math.radians(-15), 4, "Y") @ Matrix.Rotation(math.radians(14), 4, "X") @ Matrix.Translation((3.6, -9.6, -5.35))
    for o in objs:
        if o.type != "MESH":
            continue
        finer(o, 0.75)
        for v in o.data.vertices:
            p = v.co
            n = noise.noise(p * 0.8)
            if p.y < -1.25:
                continue
            if p.z > 5.42:
                v.co = tilt @ p
                continue
            d = abs(p.x - mid + 0.5 * noise.noise(Vector((p.y * 0.5, 3.0, 1.0))))
            roof = min(5.0, low + max(0.0, d - flat) * slope + 0.32 * n + 0.10 * noise.noise(p * 2.9))
            if p.z > 0.35 and roof < 4.98:
                top = min(1.0, p.z / 4.75)
                v.co.z = min(p.z, p.z - (4.75 - roof) * top) if p.z > 3.6 else min(p.z, p.z * max(0.12, roof / 4.75))
                v.co.x += (0.35 if p.x > mid else -0.35) * top * (1 - roof / 5.0)


def s_petrol_station():
    camera((4.6, 24.0, 1.15), (-1.0, 4.0, 4.3), 34, roll=2)
    sky(**DAY, rot=170, strength=0.7, tint=(1.0, 0.68, 0.48), sat=1.25)
    sun(62, 17, 8.0, (1.0, 0.58, 0.30))
    aimed("AREA", (-12, 26, 8), (0, 0, 3), 7000, (0.60, 0.72, 1.0), 10)
    desert(seed=9.0, flat=24)
    _, new = struct("gas_station", (0, 0, 0))
    fold(new)
    earl("stomp", 1.03, (-0.95, 2.4, 0.15))
    r = np.random.default_rng(5)
    for i in range(8):
        struct(("drum_barrel", "tyre_stack", "traffic_cone")[i % 3], (r.uniform(-9, 9), r.uniform(11.2, 15), 0.2), yaw=r.uniform(0, 360), roll=90 if i % 3 != 1 else 0)
    aimed("POINT", (-6.4, 3.5, 2.0), (0, 0, 0), 2600, (1.0, 0.38, 0.10), 0.8)
    puffs([(x, y, z, s) for x, y, z, s in ((-9, 8, 0.8, 2.6), (-4, 11, 0.5, 1.8), (4, 11.5, 0.5, 2.0), (9.5, 8, 0.9, 2.8), (0, -3, 3, 6), (-13, 0, 2.0, 4.5), (13, 0, 2.0, 4.5))], seed=10, dens=0.7)
    puffs([(-7.2, 1.5, 4.6, 2.0), (-7.6, 1.0, 7.2, 2.8), (-8.4, 0.4, 10.4, 3.8), (-9.6, 0, 14.5, 5.2)], col=(0.05, 0.045, 0.045), seed=11, dens=0.95)
    return 0.35


def s_saucer():
    camera((3.4, 12.0, 0.75), (0, 0, 4.5), 27, roll=-4)
    sky(**NIGHT, rot=100, strength=0.36, tint=(0.30, 0.58, 0.85), sat=1.2)
    sun(200, 28, 0.9, (0.55, 0.72, 1.0), 0.6)
    GLOW[0] = 7.0
    desert(seed=10.0, tint=(0.80, 0.82, 0.70), rocks=90, mesa_tint=(0.9, 0.6, 0.5))
    bring("characters/machines/abductor.glb", "machine", (0, 0, 7.0), yaw=20, pitch=-12, roll=5, scale=1.45)
    aimed("SPOT", (0, 0, 6.5), (0, 0, 0), 5000, (0.62, 1.0, 0.42), 0.5, 44)
    struct("outhouse", (-0.25, 0.1, 1.75), yaw=-8, pitch=-16, roll=15)
    aimed("POINT", (2.4, 5.0, 3.4), (0, 0, 0), 420, (1.0, 0.92, 0.72), 0.5)
    m = bpy.data.materials.new("beam")
    t, p = tree(m)
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    em, tr, mx, lw, tc, sx = (t.nodes.new(n) for n in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLayerWeight", "ShaderNodeTexCoord",
                                                       "ShaderNodeSeparateXYZ"))
    em.inputs[0].default_value, em.inputs[1].default_value = (0.34, 1.0, 0.16, 1), 1.5
    rr, hh, mu = t.nodes.new("ShaderNodeMapRange"), t.nodes.new("ShaderNodeMapRange"), t.nodes.new("ShaderNodeMath")
    rr.inputs[1].default_value, rr.inputs[2].default_value, rr.inputs[3].default_value, rr.inputs[4].default_value = 0.0, 0.8, 0.20, 0.0
    hh.inputs[1].default_value, hh.inputs[2].default_value, hh.inputs[3].default_value, hh.inputs[4].default_value = -2.6, 3.4, 0.03, 1.0      # thins out towards the ground
    mu.operation = "MULTIPLY"
    t.links.new(lw.outputs[1], rr.inputs[0])
    t.links.new(tc.outputs["Object"], sx.inputs[0])
    t.links.new(sx.outputs[2], hh.inputs[0])
    t.links.new(rr.outputs[0], mu.inputs[0])
    t.links.new(hh.outputs[0], mu.inputs[1])
    t.links.new(mu.outputs[0], mx.inputs[0])
    t.links.new(tr.outputs[0], mx.inputs[1])
    t.links.new(em.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=2.7, radius2=0.75, depth=6.5, location=(0, 0, 3.3), end_fill_type="NOTHING")
    o = bpy.context.object
    o.data.materials.append(m)
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    o.visible_shadow = False
    struct("trailer_home_b", (-13, -18, 0), yaw=22)
    aimed("POINT", (-10.5, -13.5, 2.0), (0, 0, 0), 420, (1.0, 0.62, 0.28), 0.5)
    struct("telegraph_pole", (9, -9, 0), yaw=-20)
    struct("telegraph_pole", (18, -28, 0), yaw=-20)
    puffs([(x, y, 0.4, s) for x, y, s in ((-3.2, 0, 1.6), (3.0, 0.5, 1.6), (1.4, 2.4, 1.3), (-1.6, 2.2, 1.3), (0, -3, 2.2))], col=(0.50, 0.70, 0.36), seed=12, dens=0.55)
    return 0.9


def s_telegraph_pole():
    camera((1.9, 8.6, 0.42), (-0.10, 0, 4.75), 24, roll=0)                           # upright picture: the lens counts for the height
    sky(**DAY, rot=275, strength=1.0, tint=(1.0, 0.78, 0.58), sat=1.3)
    sun(150, 22, 9.0, (1.0, 0.66, 0.36))
    aimed("AREA", (6, 9, 4), (0, 0, 5), 900, (0.65, 0.76, 1.0), 5)
    desert(seed=11.0)
    struct("telegraph_pole", (0, 0, 0), yaw=16, roll=-1.5)
    return 0.3


def s_haul_truck():
    camera((8.9, 13.4, 0.8), (-1.0, 0, 4.0), 31, roll=2)
    sky(**DUSK, rot=230, strength=0.8, tint=(1.0, 0.72, 0.50), sat=1.25)
    sun(96, 15, 7.5, (1.0, 0.56, 0.28))
    aimed("AREA", (-4, 20, 6), (0, 0, 3), 3600, (0.64, 0.75, 1.0), 7)
    desert(seed=12.0, flat=16, tint=(1.05, 0.90, 0.76))
    struct("dump_truck", (0, 0, 0), yaw=12)
    struct("quarry_crusher", (-22, -32, 0), yaw=22)
    puffs(trail((4, -3, 0), (12, -12, 0), 12, 1.6, 4.6, 1.6, 51) + trail((-4, 0, 0), (-9, -8, 0), 9, 1.4, 3.6, 1.4, 52), seed=13, dens=0.8)
    return 0.35


SCENES = {"repo": s_repo, "widowmaker": s_widowmaker, "fat_tony": s_fat_tony, "mr_drippy": s_mr_drippy, "last_ride": s_last_ride, "low_life": s_low_life, "big_earl": s_big_earl,
          "tank_wagon": s_tank_wagon, "petrol_station": s_petrol_station, "saucer": s_saucer, "telegraph_pole": s_telegraph_pole, "haul_truck": s_haul_truck}


# ---------------------------------------------------------------- render

def settings(w, h, spp, ev, clear=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    gpu(sc)
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = spp, True, 5, 40
    sc.render.threads_mode, sc.render.threads = "FIXED", 4
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.film_transparent = clear
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", ev
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if clear else "RGB"
    return sc


def shoot(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def distance(path):
    """How far away everything is: 0 at the camera, 1 at 1500 m and beyond, square root scale."""
    m = bpy.data.materials.new("z")
    t = m.node_tree if m.node_tree else None
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    o, e, c, q, s = (t.nodes.new(n) for n in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeCameraData", "ShaderNodeMath", "ShaderNodeMath"))
    q.operation, s.operation = "DIVIDE", "SQRT"
    q.inputs[1].default_value = 1500.0
    t.links.new(c.outputs["View Z Depth"], q.inputs[0])
    t.links.new(q.outputs[0], s.inputs[0])
    t.links.new(s.outputs[0], e.inputs[0])
    t.links.new(e.outputs[0], o.inputs[0])
    sc = bpy.context.scene
    for ob in sc.objects:
        if ob.name.startswith(("puff", "Cone")):
            ob.hide_render = True
    bpy.context.view_layer.material_override = m
    w = sc.world.node_tree
    bg = next(n for n in w.nodes if n.type == "BACKGROUND")
    for l in list(bg.inputs[0].links):
        w.links.remove(l)
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), 1.0
    sc.cycles.samples, sc.cycles.use_denoising = 8, False
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "Raw", "None", 0.0
    shoot(path)
    bpy.context.view_layer.material_override = None


CUT = {"tank_wagon": lambda: struct("tank_car"), "telegraph_pole": lambda: struct("telegraph_pole"), "haul_truck": lambda: struct("dump_truck"),
       "petrol_station": lambda: struct("gas_station"), "saucer": lambda: bring("characters/machines/abductor.glb", "machine", scale=1.0), "big_earl": lambda: earl("statue", 0.0, scale=1.0)}
SIZE = {"telegraph_pole": (520, 1610), "tank_wagon": (1800, 640), "last_ride": (1536, 760)}
ANGLE = {"telegraph_pole": (20, 4), "big_earl": (14, 3), "saucer": (30, 10), "petrol_station": (24, 14), "tank_wagon": (68, 7), "haul_truck": (40, 9)}


def cutout(id_, path, w, h, spp):
    GLOW[0] = 1.0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _, new = CUT[id_]() if id_ in CUT else car(id_, steer=-18 if id_ != "low_life" else -12)
    if isinstance(new, dict):
        new = [o for o in bpy.data.objects]
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in new:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            pts += [e.matrix_world @ v.co for v in list(e.data.vertices)[::max(1, len(e.data.vertices) // 1500)]]
    P = np.array(pts)
    lo, hi = P.min(0), P.max(0)
    c = Vector((lo + hi) / 2)
    r = float(np.linalg.norm(hi - lo)) / 2
    az, el = (math.radians(q) for q in ANGLE.get(id_, (52, 7)))
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    cam = camera(c + d * r * 6.0, c, 85)
    M = cam.matrix_world.inverted()
    q = np.array([M @ Vector(p) for p in P])
    X, Y = q[:, 0] / -q[:, 2], q[:, 1] / -q[:, 2]
    k = max((X.max() - X.min()) / w, (Y.max() - Y.min()) / h) * w * 1.04
    cam.data.lens = 36.0 / k
    cam.data.shift_x, cam.data.shift_y = (X.max() + X.min()) / 2 / k, (Y.max() + Y.min()) / 2 / k
    sky("kloppenheim_06_puresky", 0, 0.9, (1, 1, 1), sat=0.4)
    s = r / 2.4
    for at, e, col in (((3, 4, 6), 900, (1, 0.96, 0.9)), ((-5, 3, 3), 350, (0.85, 0.92, 1)), ((2, -6, 4), 700, (1, 0.95, 0.9))):
        aimed("AREA", c + Vector(at) * s, c, e * s * s, col, 3 * s)
    settings(w, h, spp, 0.1, True)
    shoot(path)


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    out, *ids = [q for q in a if not q.startswith("--")]
    quick = "--quick" in a
    os.makedirs(out, exist_ok=True)
    for i in ids or SCENES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        GLOW[0] = 1.0
        ev = SCENES[i]()
        w, h = SIZE.get(i, (1536, 1024))
        settings(*((w // 2, h // 2, 40) if quick else (w, h, 220)), ev)
        if "--only-z" not in a:
            shoot("%s/%s.png" % (out, i))
        distance("%s/%s_z.png" % (out, i))
        if "--no-cut" not in a and "--only-z" not in a:
            cutout(i, "%s/%s_cut.png" % (out, i), *((500, 300, 24) if quick else (1100, 660, 140)))
        print("ART", i, flush=True)


if __name__ == "__main__":
    main()
