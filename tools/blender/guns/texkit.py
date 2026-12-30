"""For the few models that bring their own pictures: material from a set of four maps, export with the pictures inside."""
import math
import os
import subprocess

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import gunkit as gk
import kit as k

ROOT = "C:/github/personal/dead_batteries"
PY = ROOT + "/.cache/venv/Scripts/python.exe"
TMP = ROOT + "/.cache/guns/t"


def paint(script, folder):
    subprocess.run([PY, os.path.join(gk.HERE, script), folder], check=True)


def pbr(name, folder, prefix=None, emit=True):
    """Principled material with <prefix>_diff, _nor, _arm (occlusion, roughness, metal) and _emit."""
    prefix = prefix or name
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    p = next(n for n in N if n.type == "BSDF_PRINCIPLED")

    def tex(what, data):
        f = os.path.join(folder, "%s_%s." % (prefix, what))
        im = bpy.data.images.load(f + ("jpg" if os.path.exists(f + "jpg") else "png"))
        im.name = "%s_%s" % (prefix, what)
        if data:
            im.colorspace_settings.name = "Non-Color"
        t = N.new("ShaderNodeTexImage")
        t.image = im
        return t.outputs[0]

    L.new(tex("diff", False), p.inputs["Base Color"])
    nm = N.new("ShaderNodeNormalMap")
    L.new(tex("nor", True), nm.inputs["Color"])
    L.new(nm.outputs[0], p.inputs["Normal"])
    sp = N.new("ShaderNodeSeparateColor")
    L.new(tex("arm", True), sp.inputs[0])
    L.new(sp.outputs[1], p.inputs["Roughness"])
    L.new(sp.outputs[2], p.inputs["Metallic"])
    g = bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    if not len(g.interface.items_tree):
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gn = N.new("ShaderNodeGroup")
    gn.node_tree = g
    L.new(sp.outputs[0], gn.inputs[0])
    if emit:
        L.new(tex("emit", False), p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = 1.0
    m.use_backface_culling = True
    return m


def openness(verts, faces, points, normals, rays=96, reach=0.4, lift=0.006):
    """Share of the sky each point sees within reach (cosine weighted)."""
    tree = BVHTree.FromPolygons([tuple(v) for v in verts], [tuple(int(i) for i in f) for f in faces])
    ga = math.pi * (3 - math.sqrt(5))
    out = np.ones(len(points))
    for i, (p, n) in enumerate(zip(points, normals)):
        n = np.asarray(n, float)
        t = np.cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0))
        t /= np.linalg.norm(t)
        b = np.cross(n, t)
        o = Vector(np.asarray(p) + n * lift)
        s = 0.0
        for j in range(rays):
            r = math.sqrt((j + 0.5) / rays)
            a = j * ga
            d = t * r * math.cos(a) + b * r * math.sin(a) + n * math.sqrt(1 - r * r)
            hit = tree.ray_cast(o, Vector(d), reach)
            if hit[0] is not None:
                s += 1 - (hit[3] / reach) ** 1.0 * 0.85
        out[i] = 1 - s / rays
    return out


def export(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_image_format="AUTO", export_materials="EXPORT",
                              export_vertex_color="NONE", export_normals=True, export_tangents=False, export_animations=False, export_extras=False)
