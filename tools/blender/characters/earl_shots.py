"""Big Earl, step 7 (Blender): loads the finished files back, counts, renders.
bash run_blender.sh earl_shots.py main|car|all            ->  shots/characters/big_earl.png, big_earl_car.png
bash run_blender.sh earl_shots.py clip@sec[:angle[:dist[:height[:x,y,z[:fov]]]]][:hide=a,b][:stumps] ... [--size 480] [--cols 4] [--out p.png] [--wide]"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import view  # noqa
import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]


def opt(name, default, typ=str):
    if name in a:
        i = a.index(name)
        v = typ(a[i + 1])
        del a[i:i + 2]
        return v
    return default


size, cols, out = opt("--size", 480, int), opt("--cols", 4, int), opt("--out", None)
wide = "--wide" in a
a = [x for x in a if not x.startswith("--")]
GLB = OUT_CHARS / "big_earl.glb"
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(GLB))
js = json.load(open(GLB.with_suffix(".json"), encoding="utf-8"))
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = {o.name: o for o in bpy.data.objects if o.type == "MESH" and o.name != "Icosphere"}
acts = {x.name.split("_big_earl")[0]: x for x in bpy.data.actions}
tris = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in mesh.items()}
print("RELOADED: %d meshes, %d tris (guts %d), %d bones, clips: %s" % (len(mesh), sum(tris.values()), tris["guts"], len(arm.data.bones), ", ".join("%s %.2f" % (n, (x.frame_range[1] - x.frame_range[0]) / bpy.context.scene.render.fps) for n, x in acts.items())))
for n, o in mesh.items():  # one bone per plate
    if n.startswith("plate") or n in ("cigarette", "revolver"):
        used = {o.vertex_groups[g.group].name for v in o.data.vertices for g in v.groups if g.weight > 1e-4}
        ok = all(abs(sum(g.weight for g in v.groups) - 1) < 1e-3 for v in o.data.vertices)
        if used != {js["meshes"][n]["bone"]} or not ok:
            print("WEIGHTS WRONG", n, used, ok)
for n, m in js["materials"].items():
    f = lambda k: GLB.parent / m[k]
    M = view.material("v_" + n, f("diff"), f("nor"), f("arm"), m["alpha"], m["double_sided"], kind=m["kind"] if n != "guts" else "cloth")
    for o in mesh.values():
        for i, s in enumerate(o.data.materials):
            if s and s.name.split(".")[0] == n:
                o.data.materials[i] = M
view.setup(size, bg=(.34, .30, .27), sun=4.2, samples=24, mood="day")
fl = bpy.data.materials["floor"].node_tree.nodes["Principled BSDF"].inputs["Base Color"]
fl.default_value = (.20, .15, .105, 1)
arm.animation_data_create()
FPS = bpy.context.scene.render.fps


def act(n, t):
    arm.animation_data.action = acts[n]
    if hasattr(arm.animation_data, "action_slot") and acts[n].slots:
        arm.animation_data.action_slot = acts[n].slots[0]
    f = acts[n].frame_range[0] + t * FPS
    bpy.context.scene.frame_set(int(f), subframe=f - int(f))


def hide(names, shins=False):
    for n, o in mesh.items():
        o.hide_render = any(n == h or n == "plate_" + h for h in names)


def legs_off(on):
    for b in ("shin_l", "shin_r"):
        arm.pose.bones[b].scale = (.001,) * 3 if on else (1, 1, 1)
    bpy.context.view_layer.update()


def shot(spec, w=None, h=None):
    """clip@sec:angle:dist:height:at:fov:hide=.."""
    p = spec.split(":")
    n, _, t = p[0].partition("@")
    hd = next((x[5:].split(",") for x in p if x.startswith("hide=")), [])
    stumps = "stumps" in p
    p = [x for x in p[1:] if not x.startswith("hide=") and x != "stumps"]
    g = lambda i, d: d if len(p) <= i or p[i] == "" else p[i]
    hide(hd)
    act(n, float(t or 0))
    legs_off(stumps)
    at = tuple(float(x) for x in str(g(3, "0,.05,.92")).split(","))
    view.around(float(g(0, 0)), float(g(1, 4.6)), float(g(2, 1.1)), at, float(g(4, 26)))
    im = view.shot(w or size, h or int(size * 1.15))
    legs_off(False)
    return im


def sheet(specs, labels, cols, path, w=None, h=None):
    S = view.tile([shot(s, w, h) for s in specs], cols, labels)
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    S.save(path)
    print("sheet", path, S.size, flush=True)


if a and a[0] in ("main", "car", "all"):
    import earl_sheets
    for k in ("main", "car") if a[0] == "all" else (a[0],):
        earl_sheets.make(k, sheet, shot, js, SHOTS)
elif a:
    sheet(a, a, min(cols, len(a)), WORK / (out or "earl_look.png"), *((size, int(size * 9 / 16)) if wide else (None, None)))
