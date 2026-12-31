"""Contact sheet of the x-ray skeleton, loaded back from its GLB with its texture and tints:
bash run_blender.sh xray_shots.py        plates of the bones inside the players come from xray_plates.py (venv), run that first"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import view  # noqa
import bpy
from PIL import Image

D = OUT_CHARS / "humans"
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(D / "xray_skeleton.glb"))
js = json.load(open(D / "xray_skeleton.json", encoding="utf-8"))
M = {o.name.split(".")[0]: o for o in bpy.data.objects if o.type == "MESH" and o.name in js["meshes"]}
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
assert set(M) == set(js["meshes"]), set(M) ^ set(js["meshes"])
tris = {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in M.items()}
assert all(tris[k] == js["meshes"][k]["triangles"] for k in M), tris
print("CHECK meshes %d, triangles %d, bones %d, blend shapes %s" % (len(M), sum(tris.values()), len(arm.data.bones), sorted({k.name for o in M.values() for k in o.data.shape_keys.key_blocks})))
s = js["materials"]["bone"]
mat = view.material("bone_v", D / s["diff"], D / s["nor"], D / s["arm"], kind="bone")
nt = mat.node_tree
p = nt.nodes["Principled BSDF"]
a = nt.nodes.new("ShaderNodeVertexColor")
a.layer_name = M["skull"].data.color_attributes[0].name
x = nt.nodes.new("ShaderNodeMix")
x.data_type, x.blend_type = "RGBA", "MULTIPLY"
x.inputs[0].default_value = 1.0
nt.links.new(p.inputs["Base Color"].links[0].from_socket, x.inputs[6])
nt.links.new(a.outputs[0], x.inputs[7])
nt.links.new(x.outputs[2], p.inputs["Base Color"])
for o in M.values():
    o.data.materials[0] = mat
view.setup(400, floor=False)
c = lambda o: np.array([o.matrix_world @ v.co for v in o.data.vertices])
ims, lab = [], []


def shot(names, ang, at, dist, up=0.1, fov=26, w=400, h=400, label=None):
    for k, o in M.items():
        o.hide_render = k not in names
    if at is None:
        q = np.concatenate([c(M[k]) for k in names])
        at = 0.5 * (q.min(0) + q.max(0))
    view.around(ang, dist, at[2] + up, tuple(at), fov)
    ims.append(view.shot(w, h))
    lab.append(label or names[0])


whole = [k for k in M if not k.endswith("_broken")]
for ang, nm in ((0, "whole: %d triangles, front" % sum(tris[k] for k in whole)), (90, "left"), (180, "back"), (35, "")):
    shot(whole, ang, (0, 0.02, 0.88), 4.4, 0.0, label=nm)
hd = ["skull", "jaw"]
shot(hd + ["spine"], 0, (0, 0.06, 1.60), 0.66)
shot(hd + ["spine"], 40, (0, 0.06, 1.60), 0.66)
shot(hd + ["spine"], 90, (0, 0.04, 1.60), 0.66)
shot(["hand_l", "forearm_l"], 20, None, 0.85, 0.35)


def spot(k):
    d = js["meshes"][k]
    b = arm.data.bones[d["bone"]]
    v = d["break_point"]
    return arm.matrix_world @ (b.matrix_local @ Vector((v[0], v[1], v[2])))


for k, ang, dist in (("humerus_l_broken", 10, 0.42), ("forearm_l_broken", 10, 0.40), ("femur_l_broken", 10, 0.50), ("shin_l_broken", 15, 0.46), ("ribcage_broken", 50, 0.62), ("skull_broken", 48, 0.60), ("jaw_broken", 30, 0.42)):
    o = M[k]
    q = c(o)
    col = np.array([x.color[:3] for x in o.data.color_attributes[0].data]) if o.data.color_attributes[0].domain == "POINT" else None
    if col is not None and len(col) == len(q):
        red = (col[:, 0] - col[:, 1]) > 0.25
        at = 0.5 * (q[red].min(0) + q[red].max(0)) if k != "jaw_broken" else 0.5 * (q.min(0) + q.max(0))
    else:
        at = 0.5 * (q.min(0) + q.max(0))
    shot([k], ang, tuple(at), dist, 0.03, label="%s: %d" % (k, tris[k]))
o = M["humerus_l_broken"]
o.data.shape_keys.key_blocks["closed"].value = 1
shot(["humerus_l_broken"], 10, tuple(0.5 * (c(o).min(0) + c(o).max(0))), 0.42, 0.03, label="humerus_l_broken, closed = 1")
S = view.tile(ims, 4, lab)
f = WORK / "xray" / "plates.png"
if f.exists():
    P = Image.open(f).convert("RGB")
    P = P.resize((S.width, round(P.height * S.width / P.width)))
    T = Image.new("RGB", (S.width, S.height + P.height))
    T.paste(S, (0, 0))
    T.paste(P, (0, S.height))
    S = T
S.save(SHOTS / "xray_skeleton.png")
print("sheet", SHOTS / "xray_skeleton.png", S.size)
