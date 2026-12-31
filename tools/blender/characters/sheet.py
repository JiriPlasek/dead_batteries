"""Contact sheet of a finished GLB, loaded back from disk with its textures.
bash run_blender.sh sheet.py <folder>/<id> [clip@0.5 ...] [--closeup z] [--dist m] [--size px]
For what does not stand upright: --aspect height/width, --centre y,z of the body, --head y,z,distance of the close-up"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import view  # noqa
import bpy

a = sys.argv[sys.argv.index("--") + 1:]


def opt(name, default, typ=float):
    if name in a:
        i = a.index(name)
        v = typ(a[i + 1])
        del a[i:i + 2]
        return v
    return default


size = opt("--size", 330, int)
closeup = opt("--closeup", None)
out = opt("--out", None, str)
mood = opt("--mood", "day", str)
lib = opt("--lib", None, str)
dist = opt("--dist", None)
aspect = opt("--aspect", 1.25)
nums = lambda t: [float(x) for x in t.split(",")]
centre, head = opt("--centre", None, nums), opt("--head", None, nums)
still = opt("--still", None, str)  # clip@0.5: pose of the first four pictures instead of the model's rest pose
rel, clips = a[0], a[1:]
glb = OUT_CHARS / (rel + ".glb")
cid = glb.stem
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=str(glb))
js = json.load(open(glb.with_suffix(".json"))) if glb.with_suffix(".json").exists() else {"materials": {}}
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Icosphere"]
arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
acts = {x.name: x for x in bpy.data.actions}
tris = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
print("CHECK %s tris=%d bones=%d meshes=%d materials=%s clips=%s" % (cid, tris, len(arm.data.bones) if arm else 0, len(meshes),
      sorted({m.name for o in meshes for m in o.data.materials if m}), {k: round((v.frame_range[1] - v.frame_range[0]) / 30, 2) for k, v in acts.items()}))
for o in meshes:
    for i, m in enumerate(o.data.materials):
        s = js["materials"].get(m.name.split(".")[0])
        if s:
            f = lambda k: glb.parent / s[k] if s.get(k) else None
            o.data.materials[i] = view.material(m.name + "_v", f("diff"), f("nor"), f("arm"), s.get("alpha", "opaque"), s.get("double_sided", False), kind=s.get("kind", "cloth"))
view.setup(size, mood=mood)


def pose(name, u):
    if arm is None:
        return
    if arm.animation_data is None:
        arm.animation_data_create()
    if name is None:
        arm.animation_data.action = None
        for t in arm.animation_data.nla_tracks:
            t.mute = True
        for b in arm.pose.bones:
            b.matrix_basis.identity()
        bpy.context.view_layer.update()
        return
    for t in arm.animation_data.nla_tracks:
        t.mute = True
    act = acts[name]
    arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and arm.animation_data.action_slot is None and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]
    f0, f1 = act.frame_range
    f = f0 + (f1 - f0) * u
    bpy.context.scene.frame_set(int(f), subframe=f - int(f))


pose(None, 0)
dg = bpy.context.evaluated_depsgraph_get()
zz = [(o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices]
H = max(zz)
D = dist or 2.35 * H
ims, lab = [], []
cz = closeup if closeup is not None else H * 0.915
cy, mz = centre or (0, H * 0.52)
hy, cz, hd = head or (0.03, cz, 1.12 * H / 1.8)
if still:
    pose(still.split("@")[0], float(still.split("@")[1]))
for nm, ang, dd, z, f in (("front", 18, D, mz, 30), ("side", 90, D, mz, 30), ("back", 200, D, mz, 30), ("close-up", 24, hd, cz, 24)):
    view.around(ang, dd, z + (0.12 if nm != "close-up" else 0.02), (0, hy if nm == "close-up" else cy, z), f)
    ims.append(view.shot(size, int(size * aspect)))
    lab.append("%s %.2f m" % (cid, H) if nm == "front" else nm)
for c in clips:
    nm, u = c.split("@") if "@" in c else (c, "0.5")
    ang = 62.0
    if ":" in u:
        u, ang = u.split(":")
    pose(nm, float(u))
    view.around(float(ang), D * 1.12, mz + 0.10 * H if centre else H * 0.62, (0, cy, mz if centre else H * 0.46), 32)
    ims.append(view.shot(size, int(size * aspect)))
    lab.append("%s %d%%" % (nm, float(u) * 100))
S = view.tile(ims, 4 if len(ims) <= 8 else 5 if len(ims) <= 10 else 6, lab)
p = pathlib.Path(out) if out else SHOTS / (cid + ".png")
p.parent.mkdir(parents=True, exist_ok=True)
S.save(p)
print("sheet", p, S.size)
