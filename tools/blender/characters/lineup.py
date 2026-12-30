"""Side-by-side look at finished GLBs: front three-quarter plus face, one row each.
bash run_blender.sh lineup.py out.png crowd/a crowd/b ... [--size px] [--mood day|other]"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import view  # noqa
import bpy

a = sys.argv[sys.argv.index("--") + 1:]


def opt(name, default, typ):
    if name in a:
        i = a.index(name)
        v = typ(a[i + 1])
        del a[i:i + 2]
        return v
    return default


size, mood, cols = opt("--size", 360, int), opt("--mood", "day", str), opt("--cols", 8, int)
out, ids = a[0], a[1:]
ims, lab = [], []
for rel in ids:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.actions, bpy.data.armatures, bpy.data.worlds, bpy.data.lights, bpy.data.cameras):
        for d in list(coll):
            coll.remove(d)
    glb = OUT_CHARS / (rel + ".glb")
    bpy.ops.import_scene.gltf(filepath=str(glb))
    js = json.load(open(glb.with_suffix(".json")))
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Icosphere"]
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    for o in meshes:
        for i, m in enumerate(o.data.materials):
            s = js["materials"].get(m.name.split(".")[0])
            if s:
                f = lambda k: glb.parent / s[k] if s.get(k) else None
                o.data.materials[i] = view.material(m.name + "_v", f("diff"), f("nor"), f("arm"), s.get("alpha", "opaque"), s.get("double_sided", False), kind=s.get("kind", "cloth"))
    if arm and arm.animation_data:
        arm.animation_data.action = None
        for t in arm.animation_data.nla_tracks:
            t.mute = True
        for b in arm.pose.bones:
            b.matrix_basis.identity()
        bpy.context.view_layer.update()
    view.setup(size, mood=mood)
    H = max((o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices)
    D, k = 2.25 * H, H / 1.8
    for nm, ang, dd, z, f in (("front", 20, D, H * 0.5, 30), ("back", 205, D, H * 0.5, 30), ("face", 22, 1.25 * k, H * 0.885, 26), ("torso", -35, 1.75 * k, H * 0.66, 28)):
        view.around(ang, dd, z + 0.08, (0, 0.03, z), f)
        ims.append(view.shot(size, int(size * 1.25)))
        lab.append("%s %s" % (glb.stem, nm))
S = view.tile(ims, cols, lab)
S.save(out)
print("lineup", out, S.size)
