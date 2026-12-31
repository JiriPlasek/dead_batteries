"""The wedding photograph: two of our own models dressed up, nobody real. Writes .cache/room/art/wedding_raw.png and where the groom's head is.

Suit and lace come from the clothes of two people of the game in other colours; her face is turned away behind a veil, his is scratched out later (paint_corners.py wedding)."""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                      # noqa: E402
import roomkit as K             # noqa: E402
from bpy_extras.object_utils import world_to_camera_view             # noqa: E402
from mathutils import Matrix, Vector             # noqa: E402

H = K.ROOT + "/game/assets/characters/humans/"
OUT = K.ROOT + "/.cache/room/art/wedding_raw"
K.reset()
sc = bpy.context.scene
sc.render.engine = "CYCLES"
K.gpu(sc)
sc.cycles.samples, sc.cycles.use_denoising = 128, True
sc.render.threads_mode, sc.render.threads = "FIXED", 4
sc.render.resolution_x, sc.render.resolution_y = 1424, 1016
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.68, 0.80, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.42


def dress(who, new, change):
    """The model's own pictures, some of them in other colours: change = {material: (multiply grey picture by, keep of the old colour, brightness, contrast)}."""
    info = json.load(open(H + who + ".json", encoding="utf8"))["materials"]
    for o in new:
        for m in o.data.materials if o.type == "MESH" else ():
            n = m.name.split(".")[0]
            q = info.get(n)
            if not q:
                continue
            m.use_nodes = True
            t = m.node_tree
            t.nodes.clear()
            out, b = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBsdfPrincipled")
            t.links.new(b.outputs[0], out.inputs[0])
            i = t.nodes.new("ShaderNodeTexImage")
            i.image = bpy.data.images.load(H + q["diff"])
            col = i.outputs[0]
            if n in change:
                tint, keep, bright, con = change[n]
                h = t.nodes.new("ShaderNodeHueSaturation")
                h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = keep, 1.0
                t.links.new(col, h.inputs["Color"])
                bc = t.nodes.new("ShaderNodeBrightContrast")
                bc.inputs["Bright"].default_value, bc.inputs["Contrast"].default_value = bright, con
                t.links.new(h.outputs[0], bc.inputs[0])
                x = t.nodes.new("ShaderNodeMix")
                x.data_type, x.blend_type = "RGBA", "MULTIPLY"
                x.inputs[0].default_value = 1.0
                t.links.new(bc.outputs[0], x.inputs[6])
                x.inputs[7].default_value = (*tint, 1)
                col = x.outputs[2]
            t.links.new(col, b.inputs["Base Color"])
            if q["alpha"] == "cutout":
                g = t.nodes.new("ShaderNodeMath")
                g.operation = "GREATER_THAN"
                g.inputs[1].default_value = 0.4
                t.links.new(i.outputs[1], g.inputs[0])
                t.links.new(g.outputs[0], b.inputs["Alpha"])
            b.inputs["Roughness"].default_value = 0.55
            f = t.nodes.new("ShaderNodeTexImage")
            f.image = bpy.data.images.load(H + q["nor"])
            f.image.colorspace_settings.name = "Non-Color"
            nm = t.nodes.new("ShaderNodeNormalMap")
            t.links.new(f.outputs[0], nm.inputs[1])
            t.links.new(nm.outputs[0], b.inputs["Normal"])


def bring(who, change):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=H + who + ".glb")
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.name.startswith("Icosphere")]:
        new.remove(o)
        bpy.data.objects.remove(o)
    dress(who, new, change)
    return next(o for o in new if o.type == "ARMATURE"), new


def pose(rig, act, frame, turn, nod=0.0):
    rig.animation_data_create()
    rig.animation_data.action = act
    if hasattr(rig.animation_data, "action_slot") and act.slots:
        rig.animation_data.action_slot = act.slots[0]
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    keep = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    rig.animation_data_clear()
    for b in rig.pose.bones:
        b.matrix_basis = keep[b.name]
    bpy.context.view_layer.update()
    for name, part in (("Neck", 0.35), ("Head", 0.65)):
        b = next(b for b in rig.pose.bones if b.name.lower().endswith(name.lower()))
        h = b.matrix.to_translation()
        b.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(turn * part), 4, "Z") @ Matrix.Rotation(math.radians(nod * part), 4, "X") @ Matrix.Translation(-h) @ b.matrix
        bpy.context.view_layer.update()
    return rig.matrix_world @ b.matrix.to_translation()


before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=H + "anim_library.glb")
act = next(a for a in bpy.data.actions if a.name.startswith("idle_stand"))
print("ACTION", act.name, act.frame_range[:])
for o in [o for o in bpy.data.objects if o not in before]:
    bpy.data.objects.remove(o)

groom, _ = bring("svetlana", {"cloth": ((0.52, 0.44, 0.34), 0.25, -0.02, 0.15), "hair": ((0.34, 0.24, 0.17), 0.6, 0.0, 0.0)})
bride, _ = bring("pat", {"cloth": ((1.0, 0.98, 0.93), 0.05, 0.38, 0.05), "hair": ((0.42, 0.22, 0.12), 0.3, 0.0, 0.1)})
for rig, x, y, s, rz in ((groom, 0.235, 0.0, 0.95, -5), (bride, -0.215, -0.03, 1.09, -14)):                     # they look towards +y
    rig.rotation_mode = "XYZ"
    top = rig
    while top.parent:
        top = top.parent
    top.rotation_mode = "XYZ"
    top.location, top.scale = (x, y, 0), (s, s, s)
    top.rotation_euler.z += math.radians(rz)
bpy.context.view_layer.update()
hg = pose(groom, act, 20, 4)
hb = pose(bride, act, 60, 84, 4)
print("HEADS", hg[:], hb[:])

random.seed(4)
# veil
import numpy as np              # noqa: E402
nu, nv = 72, 26
V, F = [], []
c = hb + Vector((0, 0, 0.10))
for j in range(nv + 1):
    v = j / nv
    for i in range(nu):
        a = i / nu * K.TAU
        if v < 0.32:
            q = v / 0.32 * 1.45
            r, z = 0.128 * math.sin(q), 0.135 * math.cos(q)
        else:
            q = (v - 0.32) / 0.68
            r, z = 0.128 + 0.115 * q ** 0.8, 0.016 - 0.62 * q
        r += (0.010 * math.sin(a * 9 + 1.3 * math.sin(a * 2)) + 0.006 * math.sin(a * 17 + 2)) * min(1.0, v * 1.8)
        front = max(0.0, math.sin(a))                                           # shorter in front
        z = z if v < 0.32 else 0.016 - (0.62 - 0.34 * front ** 2) * (v - 0.32) / 0.68
        V.append((c.x + r * math.cos(a), c.y - 0.012 + r * 1.06 * math.sin(a), c.z + z))
for j in range(nv):
    for i in range(nu):
        k = (i + 1) % nu
        F.append((j * nu + i, (j + 1) * nu + i, (j + 1) * nu + k, j * nu + k))
me = bpy.data.meshes.new("veil")
me.from_pydata(V, [], F)
me.shade_smooth()
veil = bpy.data.objects.new("veil", me)
sc.collection.objects.link(veil)
m = bpy.data.materials.new("tulle")
m.use_nodes = True
t = m.node_tree
t.nodes.clear()
o_, mx, tr, df = (t.nodes.new("ShaderNode" + n) for n in ("OutputMaterial", "MixShader", "BsdfTransparent", "BsdfDiffuse"))
df.inputs[0].default_value = (0.92, 0.91, 0.88, 1)
mx.inputs[0].default_value = 0.52
t.links.new(tr.outputs[0], mx.inputs[1])
t.links.new(df.outputs[0], mx.inputs[2])
t.links.new(mx.outputs[0], o_.inputs[0])
me.materials.append(m)


def flat(name, col, rough=0.8):
    q = bpy.data.materials.new(name)
    q.use_nodes = True
    b = q.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    return q


def blob(at, r, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=at)
    q = bpy.context.object
    q.data.materials.append(mat)
    q.data.shade_smooth()


petal, leaf = flat("petal", (0.85, 0.82, 0.76)), flat("leaf", (0.05, 0.14, 0.03))
g0 = Vector((groom.matrix_world.translation.x, 0, 0))
b_ = hg + Vector((-0.115, 0.125, -0.335))                                       # buttonhole, on his left
for i in range(46):
    blob(b_ + Vector((random.gauss(0, 0.5), random.uniform(-0.3, 0.7), random.gauss(0, 0.5))) * 0.022, 0.0062, petal)
for i in range(5):
    blob(b_ + Vector((random.uniform(-1.2, 1.2) * 0.02, -0.006, -0.03 + random.uniform(-1, 1) * 0.012)), 0.007, leaf)
# the wall of the register office
s = K.Sh("brick")
br = s.n("ShaderNodeTexBrick")
s.put(br.inputs["Vector"], s.n("ShaderNodeTexCoord").outputs["Object"])
br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (0.27, 0.12, 0.07, 1), (0.20, 0.09, 0.06, 1), (0.30, 0.27, 0.23, 1)
br.inputs["Scale"].default_value = 1.0
br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value, br.inputs["Mortar Size"].default_value = 0.225, 0.075, 0.006
s.out(s.shade(br.outputs[0], s.add(0.6, s.mul(s.noise(7, 6), 0.8))), 0.9)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, -0.62, 1.4), rotation=(math.radians(90), 0, 0))
bpy.context.object.data.materials.append(bpy.data.materials["brick"])
sign, ivory = flat("sign", (0.012, 0.03, 0.05), 0.3), flat("ivory", (0.75, 0.70, 0.55))
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.02, -0.60, 1.965))
bpy.context.object.scale = (0.46, 0.02, 0.15)
bpy.context.object.data.materials.append(sign)
for txt, z, sz in (("REGISTER OFFICE", 1.992, 0.062), ("NO CONFETTI", 1.924, 0.044)):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = txt, sz, "CENTER", "CENTER"
    cu.font = bpy.data.fonts.load(K.ROOT + "/.cache/dl/fonts/BarlowCondensed-Bold.ttf")
    q = bpy.data.objects.new("t", cu)
    q.location, q.rotation_euler = (0.02, -0.585, z), (math.radians(90), 0, math.radians(180))
    cu.materials.append(ivory)
    sc.collection.objects.link(q)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = 82
cam.location = (0.03, 2.75, 1.60)
cam.rotation_euler = (math.radians(89.0), math.radians(-1.6), math.radians(180))
fl = bpy.data.objects.new("flash", bpy.data.lights.new("flash", "SPOT"))
sc.collection.objects.link(fl)
fl.data.energy, fl.data.spot_size, fl.data.shadow_soft_size = 150, 0.9, 0.012
fl.location = cam.location + Vector((-0.12, 0, 0.10))
fl.rotation_euler = (Vector((0, 0, 1.45)) - fl.location).to_track_quat("-Z", "Y").to_euler()
sc.view_settings.view_transform = "Standard"
sc.view_settings.exposure = -0.15
sc.render.filepath = OUT + ".png"
bpy.context.view_layer.update()
where = {}
for n, p in (("groom", hg + Vector((0, 0.06, 0.075))), ("bride", hb + Vector((0, 0.06, 0.075)))):
    v = world_to_camera_view(sc, cam, p)
    where[n] = (v.x, 1 - v.y)
json.dump(where, open(OUT + ".json", "w"))
print("WHERE", where)
bpy.ops.render.render(write_still=True)
