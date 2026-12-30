"""Reads the UAL2 FBX with Blender's importer and stores every clip as world matrices
(build space: X right, Y front, Z up) in .cache/work/ual2.npz."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bpy
import numpy as np
from lib.common import DL, WORK

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
src = DL / "humanoid_clips/com.humanoid.clips/Models/UAL2_Standard.fbx"
try:
    bpy.ops.import_scene.fbx(filepath=str(src), automatic_bone_orientation=False, use_anim=True)
except Exception as e:
    print("legacy importer failed:", e)
    bpy.ops.wm.fbx_import(filepath=str(src))
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
print("objects", [(o.name, o.type) for o in bpy.data.objects], "scale", arm.scale[:], "rot", arm.rotation_euler[:])
sc = bpy.context.scene
print("fps", sc.render.fps, "actions", len(bpy.data.actions))
bones = list(arm.data.bones)
names = [b.name for b in bones]
par = [names.index(b.parent.name) if b.parent else -1 for b in bones]
mw = np.array(arm.matrix_world)
rest = np.stack([mw @ np.array(b.matrix_local) for b in bones])
out = {"names": np.array(names), "parents": np.array(par), "rest": rest}
if arm.animation_data is None:
    arm.animation_data_create()
for a in bpy.data.actions:
    arm.animation_data.action = a
    if hasattr(arm.animation_data, "action_slot") and arm.animation_data.action_slot is None and len(a.slots):
        arm.animation_data.action_slot = a.slots[0]
    f0, f1 = a.frame_range
    dur = (f1 - f0) / sc.render.fps
    n = int(round(dur * 30)) + 1
    M = np.empty((n, len(bones), 4, 4))
    for i in range(n):
        f = min(f0 + i / 30 * sc.render.fps, f1)
        sc.frame_set(int(f), subframe=f - int(f))
        w = np.array(arm.matrix_world)
        for k, b in enumerate(arm.pose.bones):
            M[i, names.index(b.name)] = w @ np.array(b.matrix)
    out["clip:" + a.name] = M
    print(a.name, n, round(dur, 2))
np.savez_compressed(WORK / "ual2_raw.npz", **out)
for b in names[:12]:
    i = names.index(b)
    print(b, rest[i][:3, 3].round(3), "Y", rest[i][:3, 1].round(2))
