"""Re-import finished .glb files and check them against the asset contract.

blender -b --factory-startup -P verify.py -- file.glb [file.glb ...]
"""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gunkit as gk  # noqa: E402

LIMIT = {"coin": 700, "battery_aa": 900, "battery_d": 900, "medkit": 2500}
# these bring their own maps instead of vertex colours, and these materials
TEXTURED = {"medkit": {"medkit"}, "banknote": {"banknote"}, "blister_pack": {"blister", "bubble", "chrome"}}
NODE_LIMIT = {"wasp": 300, "finger": 6000, "point": 9000, "flat": 9000}


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def bounds(obs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in obs:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            lo, hi = Vector(map(min, lo, p)), Vector(map(max, hi, p))
    return lo, hi


for path in sys.argv[sys.argv.index("--") + 1:]:
    gk.reset()
    bpy.ops.import_scene.gltf(filepath=path)
    name = os.path.splitext(os.path.basename(path))[0]
    gun = os.path.basename(os.path.dirname(path)) == "guns" and name not in ("projectiles", "giant_hands")
    obs = {o.name: o for o in bpy.context.scene.objects}
    ms = [o for o in obs.values() if o.type == "MESH"]
    bad = []
    lo, hi = bounds(ms)
    n = sum(tris(o) for o in ms)
    mats = {m.name.split(".")[0] for m in bpy.data.materials if m.users}
    extra = mats - (gk.GUN_MATS if gun else gk.HAND_MATS if name == "giant_hands" else TEXTURED[name] if name in TEXTURED else gk.PICKUP_MATS)
    if extra:
        bad.append("materials %s" % sorted(extra))
    for o in ms:
        if name in TEXTURED:
            im = [n.image for m in o.data.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
            print("VERIFY       maps", [(i.name, tuple(i.size)) for i in im])
        elif not o.data.color_attributes:
            bad.append("%s has no vertex colour" % o.name)
        if any(abs(q - 1) > 1e-4 for q in o.scale) or any(abs(q) > 1e-4 for q in o.rotation_quaternion[1:]):
            bad.append("%s has a transform %s %s" % (o.name, tuple(o.scale), tuple(o.rotation_quaternion)))
        lim = NODE_LIMIT.get(o.name)
        if lim and tris(o) > lim:
            bad.append("%s has %d triangles, limit %d" % (o.name, tris(o), lim))
    if name in LIMIT and n > LIMIT[name]:
        bad.append("%d triangles, limit %d" % (n, LIMIT[name]))
    line = "%-20s %5d tris  %.2f x %.2f x %.2f  z %.3f..%.3f  y %.2f..%.2f" % (name, n, *(hi - lo), lo.z, hi.z, lo.y, hi.y)
    if gun:
        special = name.startswith("special_")
        b, r, mz = obs.get("base"), obs.get("barrel"), obs.get("muzzle")
        if not b or not mz or (not special and not r):
            bad.append("missing nodes, has %s" % sorted(obs))
        else:
            if b.parent or b.location.length > 1e-5:
                bad.append("base is not at the origin")
            if special:
                if mz.parent is not b and mz.parent is not None:
                    bad.append("muzzle parent")
            elif r.parent is not b or mz.parent is not r:
                bad.append("hierarchy")
            p = mz.matrix_world.translation
            line += "  muzzle (%.2f %.2f %.2f)" % tuple(p)
            if r:
                line += "  pivot z %.2f" % r.matrix_world.translation.z
                if p.y - r.matrix_world.translation.y < 0.3:
                    bad.append("muzzle is not in front")
                if p.y < hi.y - 0.12:
                    bad.append("muzzle is %.2f behind the front end" % (hi.y - p.y))
        if abs(lo.z) > 0.004:
            bad.append("bottom at %.3f" % lo.z)
        if not special and not 1.1 <= hi.y - lo.y <= 1.605:
            bad.append("length %.2f" % (hi.y - lo.y))
        if not 3000 <= n <= 10000:
            bad.append("triangles outside 3k to 10k")
    print("VERIFY", "OK " if not bad else "BAD", line)
    if not gun:
        for o in sorted(ms, key=lambda q: q.name):
            l, h = bounds([o])
            if name == "giant_hands":
                print("VERIFY       %-14s Godot AABB x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (o.name, l.x, h.x, l.z, h.z, -h.y, -l.y))
            print("VERIFY       %-14s %5d tris  %.3f x %.3f x %.3f  origin %s  parent %s  %s" % (
                o.name, tris(o), *(h - l), tuple(round(q, 3) for q in o.matrix_world.translation), o.parent.name if o.parent else "-",
                ",".join(sorted({m.name.split(".")[0] for m in o.data.materials}))))
        for o in obs.values():
            if o.type == "EMPTY":
                print("VERIFY       %-14s empty at %s parent %s" % (o.name, tuple(round(q, 3) for q in o.matrix_world.translation), o.parent.name if o.parent else "-"))
    for q in bad:
        print("VERIFY       ->", q)
