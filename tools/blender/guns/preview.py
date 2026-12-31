"""Studio renders of exported guns and pickups, shaded like game/vfx/car_part.gdshader does it.

blender -b --factory-startup -P preview.py -- out_dir file.glb [file.glb ...] [options]
  --views front34,rear34,side      --size 1000x660      --samples 40
  --cam name:azimuth,elevation,zoom[,x,y,z]   extra view, optionally looking at a point (Blender axes)
  --eye name:x,y,z,tx,ty,tz[,lens] a camera standing at a point and looking at another one
  --each                           every mesh node on its own
  --only node[,node]               hide everything else
  --clay | --wire                  one grey material, with triangle edges
  --pose pitch,yaw                 turn the node `barrel`, to see whether it hits its mount
  --turn node:degrees              turn a node about its X axis (lids)
  --bulb x,y,z,watts               a small warm light, to look into hollow things
  --ev 0.35      --glow 0.35       strength of an emission map
  --alpha                          no floor and nothing behind it, for pictures that are cut out
Pictures are written to out_dir/<file>[.<node>]_<view>.png.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gunkit as gk  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]


def opt(name, default=None, many=False):
    vals = [argv[i + 1] for i, a in enumerate(argv) if a == name]
    return vals if many else (vals[-1] if vals else default)


out_dir = os.path.abspath(argv[0])      # Blender itself would put a relative path on the drive root
files = [a for a in argv[1:] if a.endswith(".glb")]
views = opt("--views", "front34,rear34,side").split(",")
W, H = (int(q) for q in opt("--size", "1000x660").split("x"))
samples = int(opt("--samples", "40"))
wire, clay = "--wire" in argv, "--clay" in argv or "--wire" in argv
only = opt("--only")

# azimuth 0 looks at the muzzle, 90 at the right-hand side
CAMS = {"front34": (38, 16, 0.92), "rear34": (142, 20, 0.92), "side": (90, 4, 1.0), "left": (-90, 4, 1.0), "top": (90, 89.5, 1.0),
        "front": (0, 6, 0.92), "rear": (180, 10, 0.92), "left34": (-40, 20, 0.95), "rearleft": (-142, 24, 0.95), "chase": (180, 24, 1.0),
        "high34": (35, 42, 1.0), "under": (140, -35, 1.0), "far": (150, 18, 7.0)}
for c in opt("--cam", many=True):
    n, q = c.split(":")
    CAMS[n] = tuple(float(v) for v in q.split(","))
    if n not in views:
        views.append(n)


EYES = {}
for c in opt("--eye", many=True):
    n, q = c.split(":")
    EYES[n] = [float(v) for v in q.split(",")]
    if n not in views:
        views.append(n)


def shade(mat, name, layer, own=False):
    if not clay and mat.use_nodes and any(n.type == "TEX_IMAGE" for n in mat.node_tree.nodes):
        for n in mat.node_tree.nodes:       # comes with its own textures
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Emission Strength"].default_value = float(opt("--glow", "0.0"))
        return
    hexcol, met, rough = gk.GAME.get(name, ("808080", 0.0, 0.5))
    col = gk.hexlin(hexcol)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputMaterial")
    p = N.new("ShaderNodeBsdfPrincipled")
    L.new(p.outputs[0], out.inputs[0])
    if clay:
        p.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
        p.inputs["Roughness"].default_value = 0.42
        if wire:
            wi, mx = N.new("ShaderNodeWireframe"), N.new("ShaderNodeMix")
            wi.use_pixel_size = True
            wi.inputs[0].default_value = 0.7
            mx.data_type = "RGBA"
            mx.inputs[6].default_value, mx.inputs[7].default_value = (0.42, 0.42, 0.42, 1), (0.01, 0.01, 0.02, 1)
            L.new(wi.outputs[0], mx.inputs[0])
            L.new(mx.outputs[2], p.inputs["Base Color"])
        return

    def m(op, a, b=None, c=None, clamp=False):
        q = N.new("ShaderNodeMath")
        q.operation, q.use_clamp = op, clamp
        for i, s in enumerate((a, b, c)):
            if s is None:
                continue
            if isinstance(s, (int, float)):
                q.inputs[i].default_value = s
            else:
                L.new(s, q.inputs[i])
        return q.outputs[0]

    def ss(a, b, x):
        q = N.new("ShaderNodeMapRange")
        q.interpolation_type = "SMOOTHSTEP"
        q.inputs[1].default_value, q.inputs[2].default_value = a, b
        L.new(x, q.inputs[0])
        return q.outputs[0]

    def mix(f, a, b):
        q = N.new("ShaderNodeMix")
        q.data_type = "RGBA"
        L.new(f, q.inputs[0])
        for i, s in ((6, a), (7, b)):
            if isinstance(s, tuple):
                q.inputs[i].default_value = (*s, 1)
            else:
                L.new(s, q.inputs[i])
        return q.outputs[2]

    vc, sp, tc = N.new("ShaderNodeVertexColor"), N.new("ShaderNodeSeparateColor"), N.new("ShaderNodeTexCoord")
    vc.layer_name = layer
    L.new(vc.outputs[0], sp.inputs[0])

    def noise(scale):
        q = N.new("ShaderNodeTexNoise")
        q.inputs["Scale"].default_value, q.inputs["Detail"].default_value = scale, 4
        L.new(tc.outputs["Object"], q.inputs["Vector"])
        return q.outputs[0]

    if own:         # what Godot does with the file's own material, and the bit of light game/run/loot.gd adds
        q = N.new("ShaderNodeMix")
        q.data_type, q.blend_type = "RGBA", "MULTIPLY"
        q.inputs[0].default_value = 1.0
        q.inputs[6].default_value = (*col, 1)
        L.new(vc.outputs[0], q.inputs[7])
        L.new(q.outputs[2], p.inputs["Base Color"])
        p.inputs["Metallic"].default_value, p.inputs["Roughness"].default_value = met, rough
        p.inputs["Emission Color"].default_value = (*col, 1)
        p.inputs["Emission Strength"].default_value = 0.0 if "--dull" in argv else 0.25
        return

    n1, n2 = noise(5.0), noise(30.0)
    tint = N.new("ShaderNodeHueSaturation")
    tint.inputs["Color"].default_value = (*col, 1)
    L.new(m("MULTIPLY_ADD", sp.outputs[2], 0.16, 0.92), tint.inputs["Value"])
    grime = ss(0.2, 0.95, m("ADD", m("MULTIPLY", m("SUBTRACT", 1.0, sp.outputs[0]), 1.2), m("MULTIPLY", m("SUBTRACT", n1, 0.5), 0.8)))
    base = mix(m("MULTIPLY", grime, 0.75), tint.outputs[0], (0.05, 0.038, 0.028))
    wear = ss(0.6, 0.75, m("MULTIPLY", sp.outputs[1], m("ADD", n2, 0.5)))
    lite = tuple(min(1, v * 1.5 + 0.05) for v in col)
    base = mix(m("MULTIPLY", wear, 0.5), base, lite)
    L.new(base, p.inputs["Base Color"])
    L.new(m("MULTIPLY", m("MULTIPLY_ADD", grime, -0.8, 1.0), met), p.inputs["Metallic"])
    L.new(m("ADD", m("MULTIPLY_ADD", grime, 0.85 - rough, rough), m("MULTIPLY", m("SUBTRACT", n2, 0.5), 0.12)), p.inputs["Roughness"])
    if name == "glow":
        p.inputs["Emission Color"].default_value = (*col, 1)
        p.inputs["Emission Strength"].default_value = 3.0


def area(cen, s, at, sx_, sy_, power, col=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", sx_ * s, sy_ * s, power * s * s, col
    o = bpy.data.objects.new("a", l)
    bpy.context.scene.collection.objects.link(o)
    o.location = cen + Vector(at) * s
    o.rotation_euler = (cen - o.location).to_track_quat("-Z", "Y").to_euler()


def studio(meshes):
    sc = bpy.context.scene
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in meshes:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            lo, hi = Vector(map(min, lo, p)), Vector(map(max, hi, p))
    cen, size = (lo + hi) / 2, (hi - lo).length
    s = size / 5.0
    bpy.ops.mesh.primitive_plane_add(size=60 * s, location=(cen.x, cen.y, lo.z - 0.002 * s))
    fl = bpy.context.object
    fm = bpy.data.materials.new("floor")
    fm.use_nodes = True
    b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.15, 0.147, 0.142, 1)
    b.inputs["Roughness"].default_value = 0.6
    fl.data.materials.append(fm)
    wd = bpy.data.worlds.new("w")
    sc.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc, sx, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    # Without a floor nothing comes back from below, and metal would be black on that side.
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[0].color = 0.0, (0.62, 0.58, 0.52, 1) if "--alpha" in argv else (0.07, 0.07, 0.074, 1)
    rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = 0.75, (0.36, 0.37, 0.39, 1)
    nt.links.new(tc.outputs["Generated"], sx.inputs[0])
    nt.links.new(sx.outputs[2], rp.inputs[0])
    nt.links.new(rp.outputs[0], bg.inputs[0])
    area(cen, s, (0.4, 0.3, 4.6), 2.6, 6.0, 330, (1, 0.97, 0.93))
    area(cen, s, (6.0, 2.0, 2.4), 4.0, 2.0, 230, (1, 0.95, 0.88))
    area(cen, s, (-6.0, -1.0, 2.2), 5.0, 1.6, 190, (0.86, 0.93, 1))
    area(cen, s, (0.5, -6.5, 2.6), 4.0, 1.6, 210, (0.95, 0.97, 1))
    area(cen, s, (-1.0, 6.5, 2.0), 4.0, 1.2, 140)
    cd = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(co)
    sc.camera = co
    cd.lens = 70
    cd.clip_start, cd.clip_end = 0.005, 900
    return lo, hi, cen, size, fl, co, cd


def settings():
    sc = bpy.context.scene
    r = sc.render
    r.threads_mode, r.threads = "FIXED", 4
    r.resolution_x, r.resolution_y = W, H
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = float(opt("--ev", "0.35"))
    r.engine = "CYCLES"
    r.film_transparent = "--alpha" in argv
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    try:
        pf = bpy.context.preferences.addons["cycles"].preferences
        pf.compute_device_type = "OPTIX"
        pf.get_devices()
        gpu = [d for d in pf.devices if d.type == "OPTIX"]
        for d in pf.devices:
            d.use = d.type == "OPTIX"
        sc.cycles.device = "GPU" if gpu else "CPU"
        if gpu:
            sc.cycles.denoiser = "OPTIX"
    except Exception as e:
        print("cpu render:", e)


def shoot(tag, meshes):
    lo, hi, cen, size, fl, co, cd = studio(meshes)
    for v in views:
        if v in EYES:
            q = EYES[v]
            co.location = q[:3]
            co.rotation_euler = (Vector(q[3:6]) - co.location).to_track_quat("-Z", "Y").to_euler()
            cd.lens = q[6] if len(q) > 6 else 24
            fl.hide_render = False
            bpy.context.scene.render.filepath = os.path.join(out_dir, "%s_%s.png" % (tag, v))
            bpy.ops.render.render(write_still=True)
            cd.lens = 70
            continue
        q = CAMS[v]
        az, el, zoom = q[:3]
        target = Vector(q[3:6]) if len(q) > 5 else cen
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        rt = Vector((0, 0, 1)).cross(d).normalized()
        upv = d.cross(rt)
        tw = th = 0
        for x in (lo.x, hi.x):
            for y in (lo.y, hi.y):
                for z in (lo.z, hi.z):
                    c = Vector((x, y, z)) - cen
                    tw, th = max(tw, abs(c.dot(rt))), max(th, abs(c.dot(upv)))
        t = 18 / cd.lens
        dist = (max(tw / t, th / t * W / H) * 1.13 + abs((hi - cen).dot(d)) * 0.4) * zoom
        co.location = target + d * dist
        co.rotation_euler = (target - co.location).to_track_quat("-Z", "Y").to_euler()
        fl.hide_render = el < 0 or "--alpha" in argv
        bpy.context.scene.render.filepath = os.path.join(out_dir, "%s_%s.png" % (tag, v))
        bpy.ops.render.render(write_still=True)


def load(path, node=None):
    gk.reset()
    bpy.ops.import_scene.gltf(filepath=path)
    sc = bpy.context.scene
    for q in opt("--turn", many=True):
        n, a = q.split(":")
        if n in bpy.data.objects:
            bpy.data.objects[n].rotation_mode = "XYZ"
            bpy.data.objects[n].rotation_euler = (math.radians(float(a)), 0, 0)
            bpy.context.view_layer.update()
    if opt("--bulb"):
        x, y, z, w = (float(q) for q in opt("--bulb").split(","))
        l = bpy.data.lights.new("bulb", "POINT")
        l.energy, l.color, l.shadow_soft_size = w, (1.0, 0.72, 0.30), 0.08
        o = bpy.data.objects.new("bulb", l)
        sc.collection.objects.link(o)
        o.location = (x, y, z)
    if opt("--pose") and "barrel" in bpy.data.objects:
        p, y = (float(q) for q in opt("--pose").split(","))
        ob = bpy.data.objects["barrel"]
        ob.rotation_mode = "ZXY"
        # Blender axes: pitch about X, yaw about Z
        ob.rotation_euler = (math.radians(p), 0, math.radians(y))
        bpy.context.view_layer.update()
    meshes = [o for o in sc.objects if o.type == "MESH"]
    keep = [node] if node else (only.split(",") if only else None)
    if keep:
        for o in meshes:
            o.hide_render = o.name not in keep
        meshes = [o for o in meshes if not o.hide_render]
    layer = "Color"
    for o in meshes:
        if o.data.color_attributes:
            layer = o.data.color_attributes[0].name
    every = os.path.splitext(os.path.basename(path))[0] in gk.OWN_FILES
    for m in bpy.data.materials:
        shade(m, m.name.split(".")[0], layer, every or m.name.split(".")[0] in gk.OWN_MATS)
    settings()
    return meshes


os.makedirs(out_dir, exist_ok=True)
for f in files:
    tag = os.path.splitext(os.path.basename(f))[0]
    if "--each" in argv:
        gk.reset()
        bpy.ops.import_scene.gltf(filepath=f)
        names = [o.name for o in bpy.context.scene.objects if o.type == "MESH"]
        for n in names:
            if only and n not in only.split(","):
                continue
            shoot(tag + "." + n, load(f, n))
    else:
        shoot(tag, load(f))
    print("SHOT", tag, flush=True)
