"""Close looks at a finished person, loaded back from disk. bash run_blender.sh portrait.py humans/ron [--size 480] [--out p.png] [--mood other] shot ...
shot: face | face3 | side | back | hands | full | full3 | legs | <blend shape name>, optionally shot:angle"""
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


size = opt("--size", 480, int)
mood = opt("--mood", "other", str)
out = opt("--out", None, str)
cols = opt("--cols", 4, int)
rel = a[0]
shots = a[1:] or ["face", "face3", "side", "back", "hands", "full", "full3", "legs"]
glb = OUT_CHARS / (rel + ".glb")
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(glb))
js = json.load(open(glb.with_suffix(".json")))
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Icosphere"]
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in meshes:
    for i, m in enumerate(o.data.materials):
        s = js["materials"].get(m.name.split(".")[0])
        if s:
            f = lambda k: glb.parent / s[k] if s.get(k) else None
            o.data.materials[i] = view.material(m.name + "_v", f("diff"), f("nor"), f("arm"), s.get("alpha", "opaque"), s.get("double_sided", False), kind=s.get("kind", "cloth"))
view.setup(size, mood=mood, samples=32)
bpy.context.view_layer.update()
J = {b.name: np.array(arm.matrix_world @ b.head_local) for b in arm.data.bones}
H = max((o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices)
head = 0.5 * (J["LeftEye"] + J["RightEye"])
hz = head[2] - 0.025
hand = J["RightHand"]


def morph(name, v):
    for o in meshes:
        if o.data.shape_keys and name in o.data.shape_keys.key_blocks:
            o.data.shape_keys.key_blocks[name].value = v


ims, lab = [], []
for s in shots:
    nm, _, ang = s.partition(":")
    an = float(ang) if ang else None
    keys = {k.name for o in meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks}
    if nm in keys:
        morph(nm, 1.0)
        view.around(an if an is not None else 12, 0.80, hz + 0.02, (0, head[1] - 0.05, hz), 26)
        ims.append(view.shot(size, int(size * 1.2)))
        morph(nm, 0.0)
        lab.append(nm)
        continue
    d = {"face": (4, 0.80, hz + 0.01, (0, head[1] - 0.05, hz), 26), "face3": (38, 0.80, hz + 0.03, (0, head[1] - 0.06, hz), 26), "face3r": (-38, 0.80, hz + 0.03, (0, head[1] - 0.06, hz), 26),
         "side": (90, 0.85, hz, (0, head[1] - 0.09, hz), 26),
         "back": (205, 0.95, hz + 0.10, (0, head[1] - 0.10, hz), 26), "top": (15, 0.8, hz + 0.45, (0, head[1] - 0.09, hz + 0.05), 26), "hands": (-55, 0.75, hand[2] + 0.22, tuple(hand + [0, 0.02, -0.07]), 26),
         "palm": (-200, 0.7, hand[2] + 0.02, tuple(hand + [0, 0.0, -0.07]), 26), "arm": (-70, 0.9, hand[2] + 0.35, tuple(0.5 * (hand + J["RightLowerArm"])), 26),
         "full": (0, 2.15 * H, H * 0.55, (0, 0, H * 0.5), 30), "full3": (-35, 2.15 * H, H * 0.6, (0, 0, H * 0.5), 30), "fullb": (190, 2.15 * H, H * 0.6, (0, 0, H * 0.5), 30),
         "bust": (15, 1.25, hz, (0, 0, hz - 0.22), 32), "bust3": (-32, 1.25, hz, (0, 0, hz - 0.22), 32), "chest": (8, 1.05, hz - 0.30, (0, 0, hz - 0.42), 32), "throat": (0, 0.62, hz - 0.16, (0, 0.02, hz - 0.20), 30), "hips": (-20, 1.2, 1.1, (0, 0, 0.92), 32),
         "legs": (-30, 1.6, 0.7, (0, 0, 0.42), 32), "feet": (-30, 0.8, 0.45, (0, 0.05, 0.10), 32)}[nm]
    view.around(an if an is not None else d[0], d[1], d[2], d[3], d[4])
    ims.append(view.shot(size, int(size * 1.2)))
    lab.append("%s %s" % (glb.stem, nm))
S = view.tile(ims, min(cols, len(ims)), lab)
p = pathlib.Path(out) if out else WORK / (glb.stem + "_look.png")
S.save(p)
print("portrait", p, S.size)
