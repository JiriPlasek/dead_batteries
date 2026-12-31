"""Studio renders of an exported .glb, so what we look at is what the game loads.

blender -b --factory-startup -P preview.py -- file.glb out_prefix [options]
  --views front34,rear34,side,top,close   --size 1000x660   --samples 48
  --paint r,g,b  --accent r,g,b           colours for the placeholder materials
  --rust r,g,b                            second paint colour in patches, like the game's rusty finish
  --mat name:r,g,b[,metal,rough]          colour of any other material
  --close x,y,z,dist,azimuth,elevation    close-up camera (Blender axes)
  --at name:x,y,z,dist,azimuth,elevation  more close-ups, as many as wanted
  --cam name:azimuth,elevation,zoom       extra or changed view
  --only node[,node]                      hide everything else
  --turn node:ax,ay,az,degrees            pose a node: turn it about its own axes (Blender's), as often as wanted
  --shift node:x,y,z  --stretch node:x,y,z   the same for moving and scaling
  --put file.glb@node                     another model standing on a node, e.g. a gun on its mount
  --glow k                                brightness of lamps, 1 = as in the game
  --low k                                 light from below, for things that fly
  --night                                 no studio lights, only a dim sky and the thing's own lamps
  --solid                                 window glass is opaque black, as it is in the game
  --clay                                  one grey material, for judging form
  --back                                  clay with inside-out faces in magenta
  --wire                                  clay with the triangle edges drawn
"""
import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]


def opt(name, default=None, many=False):
    vals = [argv[i + 1] for i, a in enumerate(argv) if a == name]
    return vals if many else (vals[-1] if vals else default)


glb, prefix = argv[0], argv[1]
views = [v for v in opt("--views", "front34,rear34,side,top,close").split(",") if v != "none"]
w, h = (int(q) for q in opt("--size", "1000x660").split("x"))
samples = int(opt("--samples", "48"))
back, wire = "--back" in argv, "--wire" in argv
clay = "--clay" in argv or back or wire
only = opt("--only")

kit.reset()
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
for q in opt("--put", many=True):
    f, n = q.rsplit("@", 1)
    was = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    for o in set(bpy.data.objects) - was:
        if o.parent is None:
            o.parent = bpy.data.objects[n]
meshes = [o for o in sc.objects if o.type == "MESH"]
for kind in ("--turn", "--shift", "--stretch"):
    for q in opt(kind, many=True):
        n, v = q.split(":")
        v = [float(c) for c in v.split(",")]
        ob = bpy.data.objects[n]
        if kind == "--turn":
            ob.rotation_mode = "QUATERNION"
            ob.rotation_quaternion = ob.rotation_quaternion @ Quaternion(Vector(v[:3]).normalized(), math.radians(v[3]))
        elif kind == "--shift":
            ob.location += Vector(v)
        else:
            ob.scale = v
bpy.context.view_layer.update()
if only:
    keep = only.split(",")
    for o in meshes:
        o.hide_render = o.name not in keep
    meshes = [o for o in meshes if not o.hide_render]


def shade(mat, name):
    if not clay and mat.use_nodes and any(n.type == "TEX_IMAGE" for n in mat.node_tree.nodes):
        return  # it has brought its own picture
    col, met, rough = kit.PREVIEW.get(name, ((0.5, 0.5, 0.5), 0, 0.5))
    if name == "paint" and opt("--paint"):
        col = tuple(float(q) for q in opt("--paint").split(","))
    if name == "accent" and opt("--accent"):
        col = tuple(float(q) for q in opt("--accent").split(","))
    for q in opt("--mat", many=True):
        if q.split(":")[0] == name:
            t = [float(x) for x in q.split(":")[1].split(",")]
            col, met, rough = tuple(t[:3]), *(t[3:5] if len(t) > 4 else (met, rough))
    if clay:
        col, met, rough = (0.42, 0.42, 0.42), 0, 0.42
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputMaterial")
    if name in ("glass", "glass_clear") and not clay and not (name == "glass" and "--solid" in argv):
        fr = N.new("ShaderNodeFresnel")
        fr.inputs[0].default_value = 1.5
        a, b = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfGlossy")
        a.inputs[0].default_value = (0.38, 0.40, 0.40, 1) if name == "glass" else (0.80, 0.86, 0.83, 1)
        b.inputs["Roughness"].default_value = 0.03
        m = N.new("ShaderNodeMixShader")
        L.new(fr.outputs[0], m.inputs[0])
        L.new(a.outputs[0], m.inputs[1])
        L.new(b.outputs[0], m.inputs[2])
        L.new(m.outputs[0], out.inputs[0])
        return
    p = N.new("ShaderNodeBsdfPrincipled")
    L.new(p.outputs[0], out.inputs[0])
    p.inputs["Metallic"].default_value = met
    p.inputs["Roughness"].default_value = rough
    if clay:
        p.inputs["Base Color"].default_value = (*col, 1)
        if back:
            ge, em, mx = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeEmission"), N.new("ShaderNodeMixShader")
            em.inputs[0].default_value, em.inputs[1].default_value = (1, 0, 0.8, 1), 2.0
            lp, both = N.new("ShaderNodeLightPath"), N.new("ShaderNodeMath")
            both.operation = "MULTIPLY"
            L.new(ge.outputs["Backfacing"], both.inputs[0])
            L.new(lp.outputs["Is Camera Ray"], both.inputs[1])
            L.new(both.outputs[0], mx.inputs[0])
            L.new(p.outputs[0], mx.inputs[1])
            L.new(em.outputs[0], mx.inputs[2])
            L.new(mx.outputs[0], out.inputs[0])
        if wire:
            wi, mx = N.new("ShaderNodeWireframe"), N.new("ShaderNodeMix")
            wi.use_pixel_size = True
            wi.inputs[0].default_value = 0.8
            mx.data_type = "RGBA"
            mx.inputs[6].default_value, mx.inputs[7].default_value = (*col, 1), (0.01, 0.01, 0.02, 1)
            L.new(wi.outputs[0], mx.inputs[0])
            L.new(mx.outputs[2], p.inputs["Base Color"])
        return
    if name in kit.OWN_LOOK:
        p.inputs["Base Color"].default_value = (*col, 1)
        return
    if name == "collision":  # no vertex colours
        p.inputs["Base Color"].default_value = (*col, 1)
        return
    if name in ("paint", "accent"):
        p.inputs["Coat Weight"].default_value = 0.8
        p.inputs["Coat Roughness"].default_value = 0.08
    if kit.LOOK.get(name, (0, 0, 0, 0))[3] > 0:
        p.inputs["Emission Color"].default_value = (*col, 1)
        p.inputs["Emission Strength"].default_value = kit.LOOK[name][3] * float(opt("--glow", "1.0"))
    vc = N.new("ShaderNodeVertexColor")
    vc.layer_name = layer
    sp = N.new("ShaderNodeSeparateColor")
    L.new(vc.outputs[0], sp.inputs[0])
    if name in kit.OWN_LIGHT:  # brightness times vertex colour, which is what the shader in the game should do
        q = N.new("ShaderNodeMath")
        q.operation = "MULTIPLY"
        q.inputs[1].default_value = p.inputs["Emission Strength"].default_value
        L.new(sp.outputs[0], q.inputs[0])
        L.new(q.outputs[0], p.inputs["Emission Strength"])
        return
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 26
    nz.inputs["Detail"].default_value = 5
    L.new(tc.outputs["Object"], nz.inputs["Vector"])

    def math_(op, a, b=None, clampit=True):
        q = N.new("ShaderNodeMath")
        q.operation, q.use_clamp = op, clampit
        for i, s in enumerate((a, b)):
            if s is None:
                continue
            if isinstance(s, (int, float)):
                q.inputs[i].default_value = s
            else:
                L.new(s, q.inputs[i])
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

    # per-part value shift, dirt in the crevices, chips on the edges
    var = math_("ADD", math_("MULTIPLY", sp.outputs[2], 0.18), 0.88, False)
    hsv = N.new("ShaderNodeHueSaturation")
    hsv.inputs["Color"].default_value = (*col, 1)
    L.new(var, hsv.inputs["Value"])
    dirt = math_("MULTIPLY", math_("SUBTRACT", 1.0, sp.outputs[0]), math_("ADD", nz.outputs[0], 0.55, False))
    top = hsv.outputs[0]
    if name == "paint" and opt("--rust"):
        big = N.new("ShaderNodeTexNoise")
        big.inputs["Scale"].default_value = 2.6
        big.inputs["Detail"].default_value = 6
        big.inputs["Roughness"].default_value = 0.62
        L.new(tc.outputs["Object"], big.inputs["Vector"])
        f = math_("ADD", big.outputs[0], math_("MULTIPLY", math_("SUBTRACT", 1.0, sp.outputs[0]), 0.25), False)
        ru = N.new("ShaderNodeMapRange")
        ru.inputs[1].default_value, ru.inputs[2].default_value = 0.46, 0.56
        L.new(f, ru.inputs[0])
        rc = tuple(float(x) for x in opt("--rust").split(","))
        gr = N.new("ShaderNodeHueSaturation")
        gr.inputs["Color"].default_value = (*rc, 1)
        L.new(math_("ADD", nz.outputs[0], 0.45, False), gr.inputs["Value"])
        top = mix(ru.outputs[0], top, gr.outputs[0])
        rough = 0.75
        p.inputs["Roughness"].default_value = rough
        p.inputs["Coat Weight"].default_value = 0.0
    base = mix(dirt, top, (0.030, 0.024, 0.018))
    if name in ("paint", "accent", "gun_painted"):
        chip = math_("GREATER_THAN", math_("ADD", math_("MULTIPLY", sp.outputs[1], 0.55), math_("MULTIPLY", nz.outputs[0], 0.5)), 0.72)
        base = mix(chip, base, (0.22, 0.21, 0.2))
        L.new(math_("ADD", rough, math_("MULTIPLY", chip, 0.25)), p.inputs["Roughness"])
    elif met > 0.5:
        edge = math_("MULTIPLY", sp.outputs[1], 0.5)
        base = mix(edge, base, (0.62, 0.61, 0.6))
    else:
        edge = math_("MULTIPLY", sp.outputs[1], math_("MULTIPLY", nz.outputs[0], 0.35))
        base = mix(edge, base, (0.3, 0.29, 0.28))
    L.new(base, p.inputs["Base Color"])


layer = "Color"
for o in meshes:
    if o.data.color_attributes:
        layer = o.data.color_attributes[0].name
for m in bpy.data.materials:
    shade(m, m.name.split(".")[0])

lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        p = o.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, p))
        hi = Vector(map(max, hi, p))
cen, size = (lo + hi) / 2, (hi - lo).length
s = size / 5.0

# floor with a soft horizon
bpy.ops.mesh.primitive_plane_add(size=60 * s, location=(cen.x, cen.y, lo.z - 0.002 * s))
fl = bpy.context.object
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (0.115, 0.112, 0.108, 1)
b.inputs["Roughness"].default_value = 0.55
fl.data.materials.append(fm)

wd = bpy.data.worlds.new("w")
sc.world = wd
wd.use_nodes = True
nt = wd.node_tree
bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
tc = nt.nodes.new("ShaderNodeTexCoord")
sx = nt.nodes.new("ShaderNodeSeparateXYZ")
rp = nt.nodes.new("ShaderNodeValToRGB")
rp.color_ramp.elements[0].position, rp.color_ramp.elements[0].color = 0.0, (0.055, 0.056, 0.06, 1)
rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = 0.75, (0.30, 0.31, 0.33, 1)
nt.links.new(tc.outputs["Generated"], sx.inputs[0])
nt.links.new(sx.outputs[2], rp.inputs[0])
nt.links.new(rp.outputs[0], bg.inputs[0])


def area(at, aimat, sx_, sy_, power, col=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", sx_ * s, sy_ * s, power * s * s, col
    o = bpy.data.objects.new("a", l)
    sc.collection.objects.link(o)
    o.location = cen + Vector(at) * s
    o.rotation_euler = (cen + Vector(aimat) * s - o.location).to_track_quat("-Z", "Y").to_euler()


dim = 0.05 if "--night" in argv else 1.0
for q in rp.color_ramp.elements:
    q.color = (*(c * (0.12 if dim < 1 else 1.0) for c in q.color[:3]), 1)
area((0.4, 0.3, 4.6), (0, 0, 0), 2.6, 6.0, 330 * dim, (1, 0.97, 0.93))
if opt("--low"):
    area((2.6, 1.6, -4.2), (0, 0, 0), 4.0, 4.0, 260 * float(opt("--low")), (1, 0.97, 0.93))
    area((-3.8, -2.2, -2.4), (0, 0, 0), 3.0, 3.0, 90 * float(opt("--low")), (0.84, 0.92, 1))
area((6.0, 2.0, 2.4), (0, 0, 0), 4.0, 2.0, 210 * dim, (1, 0.95, 0.88))
area((-6.0, -1.0, 2.2), (0, 0, 0), 5.0, 1.6, 170 * dim, (0.86, 0.93, 1))
area((0.5, -6.5, 2.6), (0, 0, 0), 4.0, 1.6, 190 * dim, (0.95, 0.97, 1))
area((-1.0, 6.5, 2.0), (0, 0, 0), 4.0, 1.2, 120 * dim)

cd = bpy.data.cameras.new("c")
co = bpy.data.objects.new("c", cd)
sc.collection.objects.link(co)
sc.camera = co
cd.lens = 70
cd.clip_start, cd.clip_end = 0.01, 500
r = sc.render
r.resolution_x, r.resolution_y = w, h
r.film_transparent = False
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = float(opt("--ev", "0.35"))
r.engine = "CYCLES"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.cycles.transparent_max_bounces = 12
try:
    pf = bpy.context.preferences.addons["cycles"].preferences
    pf.compute_device_type = "OPTIX"
    pf.get_devices()
    gpu = [d for d in pf.devices if d.type == "OPTIX"]
    for d in pf.devices:
        d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU" if gpu else "CPU"
    sc.cycles.denoiser = "OPENIMAGEDENOISE"  # the one from OptiX leaves dots in the reflections on glass
    sc.cycles.denoising_use_gpu = bool(gpu)
except Exception as e:
    print("cpu render:", e)
    sc.cycles.device = "CPU"

# azimuth 0 looks at the nose, 90 at the car's right-hand side
CAMS = {
    "front34": (38, 14, 0.86), "rear34": (142, 18, 0.86), "side": (90, 3, 1.0), "top": (90, 89.5, 1.0),
    "front": (0, 5, 0.85), "rear": (180, 8, 0.85), "left34": (-40, 20, 1.0), "chase": (180, 22, 0.95),
    "under": (140, -35, 1.0), "high34": (35, 38, 1.0), "rear_left": (-140, 18, 1.0),
}
for c in opt("--cam", many=True):
    n, q = c.split(":")
    CAMS[n] = tuple(float(k) for k in q.split(","))
    if n not in views:
        views.append(n)


def shoot(name, target, dist, az, el):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    co.location = target + d * dist
    fl.hide_render = el < 0
    up = "Y"
    co.rotation_euler = (target - co.location).to_track_quat("-Z", up).to_euler()
    r.filepath = f"{prefix}_{name}.png"
    bpy.ops.render.render(write_still=True)
    print("SHOT", r.filepath)


for c in opt("--at", many=True):
    n, q = c.split(":")
    x, y, z, dist, az, el = (float(k) for k in q.split(","))
    shoot(n, Vector((x, y, z)), dist, az, el)
cl = opt("--close")
for v in views:
    if v == "close":
        if cl:
            x, y, z, dist, az, el = (float(q) for q in cl.split(","))
            shoot("close", Vector((x, y, z)), dist, az, el)
        else:
            shoot("close", cen + Vector((0.12, 0.28, 0.02)) * size * 0.5, size * 0.85, 40, 16)
        continue
    az, el, zoom = CAMS[v]
    # fit the bounding box in the frame
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    rt = Vector((0, 0, 1)).cross(d).normalized()
    upv = d.cross(rt)
    tw = th = 0
    for x in (lo.x, hi.x):
        for y in (lo.y, hi.y):
            for z in (lo.z, hi.z):
                q = Vector((x, y, z)) - cen
                tw, th = max(tw, abs(q.dot(rt))), max(th, abs(q.dot(upv)))
    fov = 2 * math.atan(18 / cd.lens)
    dist = max(tw / math.tan(fov / 2), th / math.tan(fov / 2) * w / h) * 1.13 * zoom
    dist += abs((hi - cen).dot(d)) * 0.4
    shoot(v, cen, dist, az, el)
