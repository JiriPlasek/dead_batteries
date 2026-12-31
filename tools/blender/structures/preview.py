"""Photographs an exported structure the way the game will show it: real textures by material name, vertex colours for
grime and wear, low warm sun, a 2.8 m car for scale. Used by build.py; also runs alone:

  blender -b --factory-startup -P preview.py -- <id> [--col] [--clay] [--view az,el,dist,x,y,z[,lens]] [--out name] [--size WxH]

--col shows the collision mesh instead, --clay leaves the textures out.
"""
import math
import os
import subprocess
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

TEX = os.path.join(kit.ROOT, "game", "assets", "textures")
SKY = os.path.join(kit.ROOT, "game", "assets", "skies", "kloppenheim_06_puresky.hdr")
PY = os.path.join(kit.ROOT, ".cache", "venv", "Scripts", "python.exe")
W, H = 1120, 630


def lin(h):
    return tuple(((int(h[i:i + 2], 16) / 255.0 + 0.055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 255.0 / 12.92
                 for i in (0, 2, 4))


class Nodes:
    def __init__(s, mat):
        mat.use_nodes = True
        s.t = mat.node_tree
        s.t.nodes.clear()

    def new(s, kind, **inp):
        n = s.t.nodes.new(kind)
        for k, v in inp.items():
            s.put(n.inputs[k.replace("_", " ")], v)
        return n

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        elif isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1)
        else:
            sock.default_value = v

    def math(s, op, a, b=0.0, c=None, cl=False):
        n = s.t.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, cl
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.put(n.inputs[i], v)
        return n.outputs[0]

    def mix(s, f, a, b, mode="MIX"):
        n = s.t.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", mode
        s.put(n.inputs[0], f)
        s.put(n.inputs[6], a)
        s.put(n.inputs[7], b)
        return n.outputs[2]

    def image(s, path, vec, data=False):
        im = bpy.data.images.load(path, check_existing=True)
        if data:
            im.colorspace_settings.name = "Non-Color"
        n = s.t.nodes.new("ShaderNodeTexImage")
        n.image = im
        if vec is not None:
            s.t.links.new(vec, n.inputs[0])
        return n.outputs[0]


def shade(mat, clay=False):
    name = mat.name.split(".")[0]
    N = Nodes(mat)
    out = N.new("ShaderNodeOutputMaterial")
    p = N.new("ShaderNodeBsdfPrincipled")
    N.t.links.new(p.outputs[0], out.inputs[0])
    vc = N.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    sp = N.new("ShaderNodeSeparateColor", Color=vc.outputs[0])
    R, G, B = sp.outputs
    geo = N.new("ShaderNodeNewGeometry")
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise", Vector=geo.outputs["Position"], Scale=1.7, Detail=6.0).outputs[0]
    fine = N.new("ShaderNodeTexNoise", Vector=geo.outputs["Position"], Scale=14.0, Detail=4.0).outputs[0]
    spec = kit.MATERIALS.get(name, {})
    sign = name.startswith("sign_")
    mat.use_backface_culling = not sign          # the game draws the backs of signs only
    if clay:
        p.inputs["Base Color"].default_value = (0.4, 0.39, 0.37, 1)
        p.inputs["Roughness"].default_value = 0.8
        N.put(p.inputs["Base Color"], N.mix(1.0, (0.55, 0.53, 0.5), N.new("ShaderNodeCombineColor", Red=R, Green=R, Blue=R).outputs[0], "MULTIPLY"))
        return
    if "glow" in spec:
        c = lin(spec["flat"])
        p.inputs["Base Color"].default_value = (*c, 1)
        p.inputs["Emission Color"].default_value = (*c, 1)
        p.inputs["Emission Strength"].default_value = spec["glow"]
        return
    if spec.get("glass"):
        tr, gl = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfPrincipled")
        gl.inputs["Base Color"].default_value = (*lin(spec["flat"]), 1)
        gl.inputs["Roughness"].default_value = spec["rough"]
        gl.inputs["Metallic"].default_value = 0.2
        fr = N.new("ShaderNodeLayerWeight", Blend=0.35)
        f = N.math("ADD", N.math("MULTIPLY", fr.outputs[1], 0.75), N.math("MULTIPLY", nz, 0.55), cl=True)
        m = N.new("ShaderNodeMixShader")
        N.put(m.inputs[0], f)
        N.t.links.new(tr.outputs[0], m.inputs[1])
        N.t.links.new(gl.outputs[0], m.inputs[2])
        N.t.links.new(m.outputs[0], out.inputs[0])
        mat.surface_render_method = "BLENDED"
        return
    if sign:
        f = os.path.join(kit.SIGNS, name[5:] + ".png")
        if not os.path.exists(f):
            print("MISSING SIGN", f)
            base = (0.6, 0.1, 0.6)
        else:
            base = N.image(f, tc.outputs["UV"])
            N.put(p.inputs["Alpha"], N.math("GREATER_THAN", base.node.outputs[1], 0.35))
            if spec.get("lit"):
                N.put(p.inputs["Emission Color"], base)
                p.inputs["Emission Strength"].default_value = spec["lit"] * 1.6
        p.inputs["Roughness"].default_value = 0.62
    elif "set" in spec:
        mp = N.new("ShaderNodeMapping", Vector=tc.outputs["UV"])
        k = 1.0 / spec["tile"]
        mp.inputs["Scale"].default_value = (k, k, k)
        st = os.path.join(TEX, spec["set"], spec["set"])
        if not os.path.exists(st + "_diff.jpg"):
            st = os.path.join(kit.ROOT, "game", "assets", "room", "textures", spec["set"], spec["set"])
        base = N.image(st + "_diff.jpg", mp.outputs[0])
        if spec.get("desaturate"):
            hs = N.new("ShaderNodeHueSaturation", Color=base)
            hs.inputs["Saturation"].default_value = 1 - spec["desaturate"]
            base = hs.outputs[0]
        if spec.get("tint"):
            base = N.mix(1.0, base, lin(spec["tint"]), "MULTIPLY")
        arm = N.new("ShaderNodeSeparateColor", Color=N.image(st + "_arm.jpg", mp.outputs[0], True))
        N.put(p.inputs["Roughness"], arm.outputs[1])
        N.put(p.inputs["Metallic"], arm.outputs[2])
        nm = N.new("ShaderNodeNormalMap", Color=N.image(st + "_nor.jpg", mp.outputs[0], True))
        N.put(p.inputs["Normal"], nm.outputs[0])
    else:
        base = lin(spec.get("flat", "808080"))
        N.put(p.inputs["Roughness"], N.math("ADD", spec.get("rough", 0.7), N.math("MULTIPLY", N.math("SUBTRACT", nz, 0.5), 0.35), cl=True))
        p.inputs["Metallic"].default_value = spec.get("metal", 0.0)
    v = N.math("ADD", 0.86, N.math("MULTIPLY", B, 0.26))
    base = N.mix(1.0, base, N.new("ShaderNodeCombineColor", Red=v, Green=v, Blue=v).outputs[0], "MULTIPLY")
    e = N.math("MULTIPLY", N.math("SUBTRACT", N.math("ADD", G, fine), 0.95), 2.2, cl=True)
    base = N.mix(N.math("MULTIPLY", e, 0.45), base, N.mix(0.6, base, (0.62, 0.55, 0.46)))
    g = N.math("MULTIPLY", N.math("SUBTRACT", 1.0, R), N.math("ADD", 0.45, nz), cl=True)
    base = N.mix(g, base, (0.070, 0.050, 0.033))
    up = N.math("MULTIPLY", N.math("SUBTRACT", N.new("ShaderNodeSeparateXYZ", Vector=geo.outputs["Normal"]).outputs[2], 0.6), 2.5, cl=True)
    dust = N.math("MULTIPLY", up, N.math("MULTIPLY", N.math("SUBTRACT", nz, 0.38), 1.5, cl=True))
    base = N.mix(N.math("MULTIPLY", dust, 0.55), base, (0.36, 0.25, 0.155))
    N.put(p.inputs["Base Color"], base)


def simple(name, col, rough=0.7, metal=0.0):
    m = bpy.data.materials.new(name)
    N = Nodes(m)
    out = N.new("ShaderNodeOutputMaterial")
    p = N.new("ShaderNodeBsdfPrincipled")
    N.t.links.new(p.outputs[0], out.inputs[0])
    p.inputs["Base Color"].default_value = (*col, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    return m


def sand():
    m = bpy.data.materials.new("sand_")
    N = Nodes(m)
    out = N.new("ShaderNodeOutputMaterial")
    p = N.new("ShaderNodeBsdfPrincipled")
    N.t.links.new(p.outputs[0], out.inputs[0])
    pos = N.new("ShaderNodeNewGeometry").outputs["Position"]

    def tex(s, tile):
        mp = N.new("ShaderNodeMapping", Vector=pos)
        mp.inputs["Scale"].default_value = (1 / tile,) * 3
        f = os.path.join(TEX, s, s)
        return N.image(f + "_diff.jpg", mp.outputs[0]), N.image(f + "_nor.jpg", mp.outputs[0], True)
    a, an = tex("gravelly_sand", 5.0)
    b, bn = tex("dry_ground_rocks", 7.0)
    nz = N.new("ShaderNodeTexNoise", Vector=pos, Scale=0.09, Detail=7.0).outputs[0]
    f = N.math("MULTIPLY", N.math("SUBTRACT", nz, 0.47), 7.0, cl=True)
    N.put(p.inputs["Base Color"], N.mix(f, a, b))
    p.inputs["Roughness"].default_value = 0.95
    bm = N.new("ShaderNodeBump", Height=N.new("ShaderNodeRGBToBW", Color=N.mix(f, a, b)).outputs[0])
    bm.inputs["Strength"].default_value = 0.5
    bm.inputs["Distance"].default_value = 0.05
    N.put(p.inputs["Normal"], bm.outputs[0])
    return m


def ground(z=0.0, hole=None, size=420.0):
    me = bpy.data.meshes.new("ground")
    s = size / 2
    if hole:
        P, T = kit.triangulate([(-s, -s), (s, -s), (s, s), (-s, s)], [hole], None)
        me.from_pydata([(x, y, z) for x, y in P], [], T)
    else:
        me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("ground", me)
    me.materials.append(sand())
    bpy.context.scene.collection.objects.link(ob)
    return ob


def car(x, y, z=0.0, rz=0.0, rx=0.0, ry=0.0, k=0.66, col=(0.30, 0.035, 0.02), lights=False):
    """A stand-in, facing +Y: 2.8 x 1.25 x 0.9 m, the size of the cars now (k = 1 is the 4.2 m car of the first build)."""
    g = kit.Geo("car")
    with g.at(0, 0, 0):
        g.box(1.78, 4.2, 0.42, (0, 0, 0.56), "metal_red", c=0.09)
        g.box(1.7, 4.0, 0.22, (0, -0.05, 0.84), "metal_red", c=0.08, taper=(0.93, 0.95))
        g.box(1.5, 2.3, 0.36, (0, -0.35, 1.08), "glass_dark", taper=(0.86, 0.72))
        g.box(1.3, 1.66, 0.07, (0, -0.35, 1.28), "metal_red", c=0.025)
        for sx in (-1, 1):
            for yy in (-1.32, 1.32):
                g.cyl(0.4, 0.34, (sx * 0.8 - 0.17, yy, 0.4), 18, "rubber", axis=(1, 0, 0), c=0.04)
        g.box(1.4, 0.06, 0.12, (0, 2.1, 0.7), "chrome")
        if lights:
            for sx in (-0.62, 0.62):
                g.box(0.34, 0.05, 0.2, (sx, 2.14, 0.72), "lamp_warm")
                g.box(0.36, 0.05, 0.14, (sx, -2.12, 0.78), "neon_red")
    ob = kit.mesh_object(g, "car_", colours=False)
    for i, m in enumerate(g.mats):
        c = {"metal_red": (col, 0.35, 0.3), "rubber": ((0.012, 0.012, 0.012), 0.8, 0), "glass_dark": ((0.01, 0.012, 0.014), 0.08, 0.3),
             "chrome": ((0.7, 0.7, 0.7), 0.1, 1), "lamp_warm": ((1.0, 0.78, 0.5), 0.3, 0), "neon_red": ((1.0, 0.05, 0.02), 0.3, 0)}[m]
        ob.data.materials[i] = simple("car_" + m, *c)
        if m in ("lamp_warm", "neon_red"):
            q = next(n for n in ob.data.materials[i].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            q.inputs["Emission Color"].default_value, q.inputs["Emission Strength"].default_value = (*c[0], 1), 9.0 if m == "lamp_warm" else 5.0
    ob.matrix_world = Matrix.Translation((x, y, z)) @ kit.mat_rot(rx, ry, rz) @ Matrix.Scale(k, 4)
    if lights:
        l = lamp("spot", ob.matrix_world @ Matrix.Translation((0, 2.3, 0.8)) @ Matrix.Rotation(math.radians(84), 4, "X"), 0.35)
        l.scale = (1, 1, 1)
    return ob


def stage(sun=(-58, 17), power=5.2, sky=0.75, ev=0.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    o, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    e = nt.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(SKY, check_existing=True)
    nt.links.new(e.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], o.inputs[0])
    bg.inputs[1].default_value = sky
    w.sun_threshold = 0.0
    l = bpy.data.lights.new("sun", "SUN")
    l.energy, l.color, l.angle = power, (1.0, 0.76, 0.50), math.radians(0.7)
    s = bpy.data.objects.new("sun", l)
    sc.collection.objects.link(s)
    a, el = math.radians(sun[0]), math.radians(sun[1])
    d = Vector((math.sin(a) * math.cos(el), math.cos(a) * math.cos(el), math.sin(el)))
    s.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    r = sc.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    sc.eevee.taa_render_samples = 40
    sc.eevee.use_raytracing = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = ev


# what the endings of the lamps' names mean in the game: kind, colour, reach in metres, opening in degrees
LAMPS = {"flood": ("SPOT", (0.86, 0.93, 1.0), 45, 54), "warm": ("POINT", (1.0, 0.60, 0.26), 22, 0), "cool": ("POINT", (0.70, 0.90, 1.0), 18, 0), "green": ("POINT", (0.42, 1.0, 0.16), 16, 0),
         "red": ("POINT", (1.0, 0.08, 0.03), 12, 0), "spot": ("SPOT", (1.0, 0.70, 0.40), 25, 44)}
WATTS = {"flood": 26000, "warm": 2600, "cool": 1900, "green": 1500, "red": 700, "spot": 7000}


def lamp(kind, m, k=1.0):
    form, col, reach, cone = LAMPS[kind]
    l = bpy.data.lights.new("lamp", form)
    l.energy, l.color, l.shadow_soft_size = WATTS[kind] * k, col, 0.12
    l.use_custom_distance, l.cutoff_distance = True, reach * 1.6
    if form == "SPOT":
        l.spot_size, l.spot_blend = math.radians(cone), 0.55
    o = bpy.data.objects.new("lamp", l)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = m
    return o


def tarmac():
    """Wet concrete and tarmac at night."""
    m = bpy.data.materials.new("tarmac_")
    N = Nodes(m)
    out = N.new("ShaderNodeOutputMaterial")
    p = N.new("ShaderNodeBsdfPrincipled")
    N.t.links.new(p.outputs[0], out.inputs[0])
    pos = N.new("ShaderNodeNewGeometry").outputs["Position"]
    mp = N.new("ShaderNodeMapping", Vector=pos)
    mp.inputs["Scale"].default_value = (1 / 6.0,) * 3
    f = os.path.join(TEX, "asphalt_02", "asphalt_02")
    nz = N.new("ShaderNodeTexNoise", Vector=pos, Scale=0.16, Detail=5.0).outputs[0]
    wet = N.math("MULTIPLY", N.math("SUBTRACT", nz, 0.42), 6.0, cl=True)
    N.put(p.inputs["Base Color"], N.mix(wet, N.mix(1.0, N.image(f + "_diff.jpg", mp.outputs[0]), (0.52, 0.50, 0.48), "MULTIPLY"), (0.020, 0.020, 0.022)))
    N.put(p.inputs["Roughness"], N.math("SUBTRACT", 0.72, N.math("MULTIPLY", wet, 0.55)))
    nm = N.new("ShaderNodeNormalMap", Color=N.image(f + "_nor.jpg", mp.outputs[0], True))
    N.put(nm.inputs["Strength"], N.math("SUBTRACT", 1.0, N.math("MULTIPLY", wet, 0.9)))
    N.put(p.inputs["Normal"], nm.outputs[0])
    return m


def night(shots):
    """Moon from the north-east, haze, two floodlights somewhere behind the camera's shoulders."""
    stage(sun=(45, 34), power=1.1, sky=0.26, ev=shots.get("ev", 0.0) + 0.75)
    sc = bpy.context.scene
    bpy.data.objects["sun"].data.color = (0.50, 0.66, 1.0)
    nt = sc.world.node_tree
    nt.nodes["Environment Texture"].image = bpy.data.images.load(os.path.join(kit.ROOT, "game", "assets", "skies", "rogland_clear_night.hdr"), check_existing=True)
    if shots.get("haze", True):                 # a box of it, so that the moon and the sky still get through
        me = bpy.data.meshes.new("haze")
        c = [(x * 170, y * 170, z) for z in (-22, 46) for y in (-1, 1) for x in (-1, 1)]
        me.from_pydata(c, [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
        o = bpy.data.objects.new("haze", me)
        sc.collection.objects.link(o)
        m = bpy.data.materials.new("haze_")
        N = Nodes(m)
        v = N.new("ShaderNodeVolumePrincipled")
        v.inputs["Density"].default_value = 0.0013 * float(shots.get("haze", 1.0))
        v.inputs["Color"].default_value = (0.50, 0.72, 0.86, 1)
        v.inputs["Anisotropy"].default_value = 0.35
        N.t.links.new(v.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Volume"])
        me.materials.append(m)
        sc.eevee.volumetric_end, sc.eevee.volumetric_samples, sc.eevee.volumetric_tile_size = 240, 48, "8"
        sc.eevee.use_volumetric_shadows = False
    az, el, dist, at = shots["views"][0][:4]
    for d, kind, k in shots.get("masts", ((62, "flood", 0.55), (-96, "warm", 2.6))):
        a = math.radians(az + d)
        r = max(16.0, dist * 0.62)
        p = Vector((at[0] + math.sin(a) * r, at[1] + math.cos(a) * r, max(9.0, dist * 0.34)))
        m = (Vector(at) - p).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        m.translation = p
        lamp(kind, m, k * (r / 24.0) ** 2)


def camera(az, el, dist, at, lens=35.0):
    sc = bpy.context.scene
    c = sc.camera
    if c is None:
        c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(c)
        sc.camera = c
    a, e = math.radians(az), math.radians(el)
    at = Vector(at)
    c.location = at + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * dist
    c.rotation_euler = (at - c.location).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens
    c.data.clip_start, c.data.clip_end = 0.05, 1500


def run(name, shots, col=False, clay=False, out=None, keep=False, extra=()):
    """shots: dict(views=[(az, el, dist, (x, y, z)[, lens])], cars=[(x, y, z, rz[, rx[, ry]])], ground=0, hole=None, sun=(az, el),
    with=[(id, (x, y, z, rz))], stage=function that builds something round it into a Geo)"""
    kit.reset()
    dark = bool(shots.get("night")) and not clay and not col
    for gid, m in [(name, None)] + list(shots.get("with", ())) + list(shots.get("also", ())) + list(extra):
        before = set(bpy.data.objects)
        if m and not os.path.exists(os.path.join(kit.OUT, gid + ".glb")):
            print("MISSING", gid)
            continue
        bpy.ops.import_scene.gltf(filepath=os.path.join(kit.OUT, gid + ".glb"))
        for o in set(bpy.data.objects) - before:
            if o.parent is None and m:
                o.matrix_world = Matrix.Translation(m[:3]) @ kit.mat_rot(*(m[4:6] if len(m) > 5 else (0, 0)), m[3]) @ o.matrix_world
            if o.type == "MESH":
                o.hide_render = o.name.split(".")[0].endswith("_col") != col
        bpy.context.view_layer.update()
        for o in [q for q in set(bpy.data.objects) - before if dark and q.type == "EMPTY" and q.name.startswith("lamp_")]:
            kind = o.name.split(".")[0].split("_")[-1]
            if kind in LAMPS:                    # an exported lamp shines along the node's -Z of the game, which is +Y here
                q = o.matrix_world.to_quaternion().to_matrix().to_4x4() @ Matrix.Rotation(math.radians(90), 4, "X")
                q.translation = o.matrix_world.translation
                lamp(kind, q)
    if shots.get("stage") and not col:           # what the game builds round the piece, only for the picture
        g = kit.Geo("stage_")
        shots["stage"](g)
        kit.mesh_object(g, ground=shots.get("ground", 0.0), rays=16)
    for m in list(bpy.data.materials):
        if m.name.split(".")[0] in kit.MATERIALS or m.name.startswith("sign_"):
            shade(m, clay)
    if col:
        cm = simple("col_", (0.25, 0.42, 0.2), 0.8)
        for o in bpy.data.objects:
            if o.type == "MESH" and not o.hide_render:
                o.data.materials.clear()
                o.data.materials.append(cm)
                wf = o.modifiers.new("w", "WIREFRAME")
                wf.thickness, wf.use_replace, wf.use_even_offset = 0.03, False, False
    if dark:
        night(shots)
    else:
        stage(sun=shots.get("sun", (-58, 17)), ev=shots.get("ev", 0.0))
    if shots.get("ground", 0.0) is not None:
        o = ground(shots.get("ground", 0.0) - 0.004, shots.get("hole"))
        if dark:
            o.data.materials[0] = tarmac()
    cars = shots.get("cars", ())
    for c in cars() if callable(cars) else cars:
        if shots.get("night"):                   # on the second map the cars are 2.4 m long
            car(*(tuple(c) + (0.0, 0.0, 0.0, 0.0)[len(c) - 2:])[:6], k=0.57, lights=dark)
        else:
            car(*c)
    os.makedirs(kit.SHOTS, exist_ok=True)
    tmp = []
    for i, v in enumerate(shots["views"]):
        az, el, dist, at = v[:4]
        camera(az, el, dist, at, v[4] if len(v) > 4 else 35.0)
        f = os.path.join(kit.SHOTS, "_work", f"{out or name}_{i}.png")
        bpy.context.scene.render.filepath = f
        bpy.ops.render.render(write_still=True)
        tmp.append(f)
    final = os.path.join(kit.SHOTS, (out or name) + ".png")
    subprocess.run([PY, "-I", "-c", "import sys\nfrom PIL import Image\nf=[Image.open(p).convert('RGB') for p in sys.argv[2:]]\n"
                    "w=max(i.width for i in f)\no=Image.new('RGB',(w,sum(i.height for i in f)+6*(len(f)-1)),(12,12,12))\ny=0\n"
                    "for i in f:\n o.paste(i,(0,y)); y+=i.height+6\no.save(sys.argv[1])", final, *tmp], check=True)
    for f in tmp:
        if not keep:
            os.remove(f)
    print("SHOT", final)


if __name__ == "__main__" and "--" in sys.argv:
    import build
    a = sys.argv[sys.argv.index("--") + 1:]
    sid = a[0]
    shots = dict(build.module_for(sid).SHOTS[sid])
    if "--size" in a:
        W, H = (int(q) for q in a[a.index("--size") + 1].split("x"))
    vs = [a[i + 1] for i, q in enumerate(a) if q == "--view"]
    if vs:
        shots["views"] = []
        for v in vs:
            q = [float(k) for k in v.split(",")]
            shots["views"].append((q[0], q[1], q[2], tuple(q[3:6]), q[6] if len(q) > 6 else 35.0))
    if "--sun" in a:
        shots["sun"] = tuple(float(q) for q in a[a.index("--sun") + 1].split(","))
    run(sid, shots, "--col" in a, "--clay" in a, a[a.index("--out") + 1] if "--out" in a else None)
