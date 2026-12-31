"""Paints the trophy card of Earl's last smoke: half a cigarette, still lit.
usage: blender -b --factory-startup -P tools/blender/earls_smoke.py -- out.png
"""
import bpy, math, random, sys
from mathutils import Vector, noise

OUT = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 160
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = 640
sc.view_settings.view_transform = "AgX"
sc.render.threads_mode = "FIXED"
sc.render.threads = 4
R = 0.39          # The whole thing is about 6 units long.
FILTER, PAPER, ASH = 2.0, 3.0, 1.15


def bend(x):
    """The middle of the thing: somebody has sat on it."""
    return Vector((x, 0.10 * math.sin(x * 0.75) + 0.05 * math.sin(x * 2.1), 0.16 * math.sin(x * 0.55 + 0.4)))


def tube(name, x0, x1, radius, rough, n=220, m=96, cap=True):
    vs, fs = [], []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        c = bend(x)
        for k in range(m):
            a = math.tau * k / m
            r = radius(x, a)
            d = Vector((0, math.cos(a), math.sin(a)))
            p = c + d * r
            p += d * rough * (noise.noise(Vector((x * 2.2, d.y * 1.6, d.z * 1.6))) + 0.5 * noise.noise(Vector((x * 6.0, d.y * 4.0, d.z * 4.0 + 7))))
            vs.append(p)
    for i in range(n):
        for k in range(m):
            a, b = i * m + k, i * m + (k + 1) % m
            fs.append((a, b, b + m, a + m))
    if cap:
        vs.append(bend(x0)); vs.append(bend(x1) + Vector((0.05, 0, 0)))
        for k in range(m):
            fs.append((len(vs) - 2, (k + 1) % m, k))
            fs.append((len(vs) - 1, n * m + k, n * m + (k + 1) % m))
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


def mat(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    build(m.node_tree, m.node_tree.nodes["Principled BSDF"] if "Principled BSDF" in m.node_tree.nodes else m.node_tree.nodes.new("ShaderNodeBsdfPrincipled"))
    return m


def ramp(nt, src, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    while len(el) < len(stops):
        el.new(0.5)
    for e, (p, c) in zip(el, stops):
        e.position = p
        e.color = (*c, 1)
    nt.links.new(src, r.inputs[0])
    return r.outputs[0]


def noise_node(nt, scale, detail=6.0, stretch=(1, 1, 1)):
    co = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    nt.links.new(co.outputs["Object"], mp.inputs[0])
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    nt.links.new(mp.outputs[0], n.inputs["Vector"])
    return n.outputs[0]


def bump(nt, bsdf, src, strength, dist=0.02):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = dist
    nt.links.new(src, b.inputs["Height"])
    nt.links.new(b.outputs[0], bsdf.inputs["Normal"])


def cork(nt, b):
    nt.links.new(ramp(nt, noise_node(nt, 9.0, 8.0), [(0.36, (0.20, 0.075, 0.018)), (0.47, (0.56, 0.27, 0.085)), (0.62, (0.68, 0.36, 0.13)), (0.72, (0.80, 0.50, 0.22))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    bump(nt, b, noise_node(nt, 30.0), 0.12)


def paper(nt, b):
    # Rings in the paper, yellowed, brown where it burns.
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"
    nt.links.new(noise_node(nt, 3.5, 5.0), add.inputs[0]); add.inputs[1].default_value = 0.55
    nt.links.new(sep.outputs[0], add.inputs[2])
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = FILTER + PAPER - 0.75
    rng.inputs["From Max"].default_value = FILTER + PAPER + 0.32
    nt.links.new(add.outputs[0], rng.inputs["Value"])
    burnt = ramp(nt, rng.outputs[0], [(0.0, (0.80, 0.76, 0.66)), (0.48, (0.70, 0.60, 0.42)), (0.66, (0.24, 0.12, 0.05)), (0.82, (0.018, 0.013, 0.012))])
    dirt = ramp(nt, noise_node(nt, 2.2, 8.0), [(0.40, (0.70, 0.66, 0.56)), (0.62, (1, 1, 1))])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.75
    nt.links.new(burnt, mix.inputs["A"]); nt.links.new(dirt, mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.72
    b.inputs["Subsurface Weight"].default_value = 0.12
    b.inputs["Subsurface Radius"].default_value = (0.2, 0.15, 0.1)
    bump(nt, b, noise_node(nt, 5.0, 8.0), 0.28, 0.05)


def ash(nt, b):
    n = noise_node(nt, 4.2, 10.0)
    nt.links.new(ramp(nt, n, [(0.33, (0.012, 0.011, 0.011)), (0.48, (0.13, 0.125, 0.12)), (0.64, (0.50, 0.48, 0.46))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    bump(nt, b, noise_node(nt, 7.0, 10.0), 0.9, 0.09)
    # Glows deepest where it meets the paper, and in the cracks.
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = FILTER + PAPER - 0.02
    rng.inputs["From Max"].default_value = FILTER + PAPER + 0.62
    rng.inputs["To Min"].default_value = 1.0
    rng.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs[0], rng.inputs["Value"])
    crack = nt.nodes.new("ShaderNodeMapRange")
    crack.inputs["From Min"].default_value = 0.56
    crack.inputs["From Max"].default_value = 0.40
    nt.links.new(noise_node(nt, 5.5, 8.0), crack.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    nt.links.new(rng.outputs[0], mul.inputs[0]); nt.links.new(crack.outputs[0], mul.inputs[1])
    nt.links.new(ramp(nt, mul.outputs[0], [(0.0, (0, 0, 0)), (0.18, (0.35, 0.02, 0.0)), (0.5, (1.0, 0.16, 0.01)), (0.9, (1.0, 0.55, 0.12))]), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 9.0


def fluff(nt, b):
    b.inputs["Base Color"].default_value = (0.62, 0.42, 0.22, 1)
    b.inputs["Roughness"].default_value = 1.0
    bump(nt, b, noise_node(nt, 26.0, 8.0), 0.8, 0.05)


flat = lambda x, a: R * (1.0 - 0.10 * math.exp(-((x - 3.4) / 0.5) ** 2) * (1 + math.cos(2 * a)) - 0.05 * math.exp(-((x - 0.5) / 0.6) ** 2) * (1 + math.cos(2 * a + 1.0)))
tube("filter", 0.0, FILTER, lambda x, a: flat(x, a) + 0.012, 0.010).data.materials.append(mat("cork", cork))
tube("fluff", -0.03, 0.05, lambda x, a: flat(x, a) - 0.03, 0.02, 8).data.materials.append(mat("fluff", fluff))
tube("paper", FILTER - 0.01, FILTER + PAPER, flat, 0.030).data.materials.append(mat("paper", paper))
tube("ash", FILTER + PAPER - 0.10, FILTER + PAPER + ASH, lambda x, a: flat(x, a) * (0.985 - 0.22 * max(0.0, (x - FILTER - PAPER) / ASH) ** 2.2), 0.095).data.materials.append(mat("ash", ash))

mid = Vector(((FILTER + PAPER + ASH) / 2, 0, 0.05))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
cam.data.lens = 85
d = Vector((0.24, -1.0, 0.55)).normalized()
cam.location = mid + d * 20
q = (-d).to_track_quat("-Z", "Y")
cam.rotation_euler = (q.to_matrix() @ __import__("mathutils").Matrix.Rotation(math.radians(-36), 3, "Z")).to_euler()
cam.data.lens = 104
sc.camera = cam
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.20, 0.19, 0.18, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
for loc, size, power, col in [((-3, -7, 9), 5, 1500, (1, 0.94, 0.84)), ((11, 5, 5), 3, 900, (0.75, 0.86, 1)), ((2, -4, -7), 6, 260, (1, 0.7, 0.5))]:
    l = bpy.data.lights.new("l", "AREA"); l.size = size; l.energy = power; l.color = col
    o = bpy.data.objects.new("l", l); sc.collection.objects.link(o)
    o.location = mid + Vector(loc)
    o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
