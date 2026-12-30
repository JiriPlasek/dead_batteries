"""Clay view of cached geometry, one tint per part (no textures needed).
bash run_blender.sh geo_preview.py out.png <id> [id ...] [--size px] [--uv]"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import crowd, mh, view  # noqa
import bpy
import colorsys

a = sys.argv[sys.argv.index("--") + 1:]
size = 300
uv = "--uv" in a
if uv:
    a.remove("--uv")
if "--size" in a:
    i = a.index("--size")
    size = int(a[i + 1])
    del a[i:i + 2]
face = "--face" in a
if face:
    a.remove("--face")
out, ids = a[0], a[1:]
ims, lab = [], []
for cid in ids:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    d = crowd.load(cid)
    A = d["atlas"]
    o = mh.to_object(A, None, "a")
    if uv:
        img = bpy.data.images.new("chk", 1024, 1024, alpha=False)
        img.generated_type = "COLOR_GRID"
        m = bpy.data.materials.new("uv")
        m.use_nodes = True
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = img
        m.node_tree.links.new(t.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        o.data.materials.append(m)
    else:
        for k, n in enumerate(d["names"]):
            c = (0.42, 0.30, 0.24) if n == "skin" else colorsys.hsv_to_rgb((k * 0.381) % 1, 0.45, 0.35)
            o.data.materials.append(view.material(n, color=c, rough=0.75, double_sided=False))
        o.data.polygons.foreach_set("material_index", A.pid.astype(np.int32))
    view.setup(size)
    H = A.co[:, 2].max()
    D = 2.35 * H
    k = H / 1.8
    if face:
        V = [("f", 15), ("s", 90), ("b", 195), ("l", 300)]
        V = [(n, g, 1.3 * k, H * 0.88, 28) for n, g in V]
    else:
        V = [(n, g, D, H * 0.5, 30) for n, g in (("front", 18), ("side", 90), ("back", 200), ("left side", 285))] + [("face", 24, 1.12 * k, H * 0.90, 25)]
    for nm, ang, dd, z, f in V:
        view.around(ang, dd, z + 0.1, (0, 0.03, z), f)
        ims.append(view.shot(size, int(size * 1.25)))
        lab.append("%s %s" % (cid, nm))
S = view.tile(ims, 8 if face else 5 if len(ids) == 1 else 10, lab)
S.save(out)
print("saved", out, S.size)
