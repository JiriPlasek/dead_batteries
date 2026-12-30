"""EEVEE renders for checking work: studio light, any camera, tiles pasted into a sheet with Pillow."""
from .common import np  # noqa

import math
import pathlib
import tempfile

import bpy
from mathutils import Vector
from PIL import Image, ImageDraw


def setup(size=384, bg=(0.16, 0.17, 0.18), sun=3.2, samples=16, floor=True, mood="day"):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = samples
    for k, v in (("use_shadows", True), ("use_raytracing", False)):
        if hasattr(sc.eevee, k):
            setattr(sc.eevee, k, v)
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    w = bpy.data.worlds.new("studio")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    mix = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")
    a, b = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground")
    a.inputs[0].default_value = (0.62, 0.70, 0.80, 1) if mood == "day" else (0.30, 0.33, 0.40, 1)
    a.inputs[1].default_value = 0.55 if mood == "day" else 0.25
    b.inputs[0].default_value = (*bg, 1)
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(a.outputs[0], mix.inputs[1])
    nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])

    def light(kind, loc, energy, col, size_=1.0, rot=None):
        d = bpy.data.lights.new("l", kind)
        d.energy = energy
        d.color = col
        if kind == "AREA":
            d.size = size_
        if kind == "SUN":
            d.angle = math.radians(2)
        o = bpy.data.objects.new("l", d)
        o.location = loc
        t = Vector(rot if rot is not None else (0, 0, 1.0)) - Vector(loc)
        o.rotation_euler = t.to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
        return o
    if mood == "day":
        light("SUN", (-3, 4.5, 5), sun, (1.0, 0.90, 0.78))
        light("AREA", (4, -3, 3), 60, (0.65, 0.78, 1.0), 3)
    else:
        light("AREA", (-0.7, 1.6, 2.7), 55, (1.0, 0.80, 0.55), 0.5, (0, 0, 1.4))
        light("AREA", (2.4, -2.0, 2.0), 30, (0.55, 0.70, 1.0), 1.5, (0, 0, 1.3))
        light("AREA", (-2.6, 0.5, 1.2), 9, (1.0, 0.45, 0.30), 1.5, (0, 0, 1.2))
    if floor:
        me = bpy.data.meshes.new("floor")
        me.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
        o = bpy.data.objects.new("floor", me)
        m = bpy.data.materials.new("floor")
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (0.12, 0.11, 0.10, 1)
        p.inputs["Roughness"].default_value = 0.95
        me.materials.append(m)
        sc.collection.objects.link(o)
    c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(c)
    sc.camera = c


def look(eye, at, fov=30):
    c = bpy.context.scene.camera
    c.location = eye
    c.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    c.data.angle = math.radians(fov)
    c.data.clip_start = 0.02


def shot(w=None, h=None):
    sc = bpy.context.scene
    if w:
        sc.render.resolution_x, sc.render.resolution_y = w, h or w
    f = pathlib.Path(tempfile.gettempdir()) / ("db_shot_%d.png" % id(sc))
    sc.render.filepath = str(f)
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    im = Image.open(f).convert("RGB")
    im.load()
    f.unlink()
    return im


def around(angle, dist, height, at, fov=30):
    """angle 0 looks at the front (+Y side), 90 = character's left side ... degrees, counter-clockwise from above."""
    a = math.radians(angle)
    eye = (at[0] - math.sin(a) * dist, at[1] + math.cos(a) * dist, height)
    look(eye, at, fov)


def material(name, diff=None, nor=None, arm=None, alpha="opaque", double_sided=False, color=None, rough=0.8, metal=0.0, kind="cloth"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    m.use_backface_culling = not double_sided
    if hasattr(m, "use_backface_culling_shadow"):
        m.use_backface_culling_shadow = False

    def tex(path, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(path), check_existing=True)
        n.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        return n
    if diff:
        t = tex(diff, False)
        nt.links.new(t.outputs[0], p.inputs["Base Color"])
        if alpha == "cutout":
            g = nt.nodes.new("ShaderNodeMath")
            g.operation = "GREATER_THAN"
            g.inputs[1].default_value = 0.4  # as in the game (body_model.gd)
            nt.links.new(t.outputs[1], g.inputs[0])
            nt.links.new(g.outputs[0], p.inputs["Alpha"])
        elif alpha == "blend":
            nt.links.new(t.outputs[1], p.inputs["Alpha"])
    elif color is not None:
        p.inputs["Base Color"].default_value = (*color, 1)
    if arm:
        t = tex(arm, True)
        s = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t.outputs[0], s.inputs[0])
        nt.links.new(s.outputs[1], p.inputs["Roughness"])
        nt.links.new(s.outputs[2], p.inputs["Metallic"])
        if diff:
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type = "RGBA"
            mx.blend_type = "MULTIPLY"
            mx.inputs[0].default_value = 0.6
            src = p.inputs["Base Color"].links[0].from_socket
            nt.links.new(src, mx.inputs[6])
            nt.links.new(s.outputs[0], mx.inputs[7])
            nt.links.new(mx.outputs[2], p.inputs["Base Color"])
    else:
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metal
    if nor:
        t = tex(nor, True)
        n = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs[0], n.inputs["Color"])
        nt.links.new(n.outputs[0], p.inputs["Normal"])
    if kind == "skin":
        p.inputs["Subsurface Weight"].default_value = 0.12
        p.inputs["Subsurface Radius"].default_value = (0.012, 0.004, 0.002)
    return m


def tile(images, cols, labels=None, pad=2):
    w = max(i.width for i in images)
    h = max(i.height for i in images)
    rows = (len(images) + cols - 1) // cols
    s = Image.new("RGB", (cols * (w + pad), rows * (h + pad)), (10, 10, 10))
    d = ImageDraw.Draw(s)
    for k, i in enumerate(images):
        x, y = (k % cols) * (w + pad), (k // cols) * (h + pad)
        s.paste(i, (x, y))
        if labels and k < len(labels):
            d.text((x + 5, y + 4), labels[k], fill=(255, 235, 150))
    return s
