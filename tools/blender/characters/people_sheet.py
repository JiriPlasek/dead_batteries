"""Contact sheets of the players, loaded back from disk, posed with the clips of anim_library.glb.
bash run_blender.sh people_sheet.py ron [kev ...]            -> shots/characters/<id>.png
bash run_blender.sh people_sheet.py --clips [--out p.png]    -> shots/characters/anim_library.png: every clip once, everybody in turn
bash run_blender.sh people_sheet.py --shots "ron|clip@0.5:angle ron_far|clip@0.5:angle:low" --out p.png [--size 330] [--cols 6]"""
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


size, cols = opt("--size", 330, int), opt("--cols", 6, int)
out, shots, mood = opt("--out", None, str), opt("--shots", None, str), opt("--mood", "other", str)
PEOPLE = ("ron", "denise", "father_mike", "kev", "svetlana", "terry", "marcus", "pat", "dale")
# what everybody shows: clip, how far through it, seen from
MOVES = {"ron": (("idle_controller", .3, 25), ("hook_r", .37, 60), ("uppercut", .36, -50), ("block", .4, 20), ("hit_head_l", .3, 40), ("ko_back", .62, 70)),
         "denise": (("arms_folded", .3, 20), ("jab_l", .30, 55), ("kick_low", .33, 60), ("dodge_l", .45, 15), ("hit_body", .3, 60), ("win_pose", .24, 10)),
         "father_mike": (("idle_stand", .3, 20), ("fight_idle", .3, 35), ("cross_r", .32, -55), ("headbutt", .37, 70), ("stagger", .4, 40), ("facepalm", .3, 25)),
         "kev": (("idle_controller", .6, -25), ("fight_walk_f", .3, 40), ("hook_l", .35, 50), ("hit_head_r", .3, -40), ("ko_front", .55, 70), ("cheer", .4, 15)),
         "svetlana": (("arms_folded", .5, -20), ("fight_idle", .5, 35), ("cross_r", .32, 65), ("heavy_charge", .9, -45), ("kick_low", .33, -60), ("win_pose", .3, 15)),
         "terry": (("drink", .5, 40), ("fight_idle", .2, -35), ("uppercut", .36, 55), ("block", .3, -30), ("knockdown", .5, 70), ("point", .5, 30)),
         "marcus": (("idle_controller", .2, 30), ("jab_l", .30, -55), ("heavy_release", .17, 60), ("dodge_r", .45, -15), ("get_up", .5, 60), ("cheer", .8, -15)),
         "pat": (("idle_stand", .6, 20), ("fight_idle", .3, 30), ("hook_l", .35, 55), ("headbutt", .37, -65), ("throw_bottle", .43, 50), ("slam_table", .34, 40)),
         "dale": (("arms_folded", .2, 20), ("idle_stand", .5, -30), ("point", .5, 40), ("facepalm", .35, 20), ("drink", .5, -40), ("walk", .25, 70))}


def look_like(js, folder, o):
    for i, m in enumerate(o.data.materials):
        s = js["materials"].get(m.name.split(".")[0])
        if s:
            f = lambda k: folder / s[k] if s.get(k) else None
            o.data.materials[i] = view.material(m.name + "_v", f("diff"), f("nor"), f("arm"), s.get("alpha", "opaque"), s.get("double_sided", False), kind=s.get("kind", "cloth"))


class Person:
    def __init__(self, cid):
        before = set(bpy.data.objects)
        f = OUT_HUMANS / (cid + ".glb")
        bpy.ops.import_scene.gltf(filepath=str(f))
        self.objects = [o for o in bpy.data.objects if o not in before]
        self.id, self.js = cid, json.load(open(f.with_suffix(".json")))
        self.meshes = [o for o in self.objects if o.type == "MESH" and o.name.split(".")[0] != "Icosphere"]
        self.arm = next(o for o in self.objects if o.type == "ARMATURE")
        for o in self.meshes:
            look_like(self.js, f.parent, o)
        self.J = {b.name: np.array(self.arm.matrix_world @ b.head_local) for b in self.arm.data.bones}
        self.H, self.K = self.js["height_m"], self.js["motion_scale"]
        self.tris = sum(len(p.vertices) - 2 for o in self.meshes for p in o.data.polygons)
        self.show(False)

    def show(self, on):
        for o in self.objects:
            o.hide_render = not on or o.name.split(".")[0] == "Icosphere"

    def morph(self, name, v):
        for o in self.meshes:
            if o.data.shape_keys and name in o.data.shape_keys.key_blocks:
                o.data.shape_keys.key_blocks[name].value = v

    def pose(self, clip=None, u=0.0):
        """Like Skeleton3D.motion_scale does it: turns as they are, the way of the hips times the size."""
        for b in self.arm.pose.bones:
            b.matrix_basis.identity()
        if clip:
            for n, (m, t) in library(clip, u).items():
                b = self.arm.pose.bones[n]
                m = m.copy()
                if n == "Hips":
                    m.translation = t * self.K
                else:
                    m.translation = (0, 0, 0)
                b.matrix_basis = m
        bpy.context.view_layer.update()

    def at(self, bone):
        return np.array(self.arm.matrix_world @ self.arm.pose.bones[bone].head)


_lib = {}


def library(clip, u):
    if not _lib:
        before, acts = set(bpy.data.objects), set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=str(OUT_HUMANS / "anim_library.glb"))
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            o.hide_render = True
        _lib["arm"] = next(o for o in new if o.type == "ARMATURE")
        _lib["acts"] = {x.name.split(".")[0]: x for x in bpy.data.actions if x not in acts}
        for t in _lib["arm"].animation_data.nla_tracks:
            t.mute = True
    arm, act = _lib["arm"], _lib["acts"][clip]
    arm.animation_data.action = act
    if arm.animation_data.action_slot is None and len(act.slots):
        arm.animation_data.action_slot = act.slots[0]
    f0, f1 = act.frame_range
    f = f0 + (f1 - f0) * u
    bpy.context.scene.frame_set(int(f), subframe=f - int(f))
    return {b.name: (b.matrix_basis.copy(), b.location.copy()) for b in arm.pose.bones}


def tile_clip(p, clip, u, ang, low=False, w=None):
    p.pose(clip, u)
    h = p.at("Hips")
    mid = .5 * (h + p.at("Head"))
    if clip and ("ko_" in clip or clip in ("knockdown", "get_up")):
        view.around(ang, 3.1, 1.5, (h[0], h[1], .45), 34)
    elif low:  # from the table's surface, a metre away
        r = np.radians(ang)
        view.look((h[0] - np.sin(r) * 1.35, h[1] + np.cos(r) * 1.35, .62), (h[0], h[1], 1.25), 62)
    else:
        view.around(ang, 2.15 * p.H, p.H * .62, (.6 * h[0], .5 * h[1] + .5 * mid[1], p.H * .49), 31)
    return view.shot(w or size, int((w or size) * 1.25))


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for x in list(bpy.data.actions):
        bpy.data.actions.remove(x)
    bpy.data.orphans_purge(do_recursive=True)


bpy.context.scene.render.fps = 30
clear()
if shots:
    who, ims, lab = {}, [], []
    view.setup(size, mood=mood)
    for s in shots.split():
        cid, c = s.split("|")
        nm, _, r = c.partition("@")
        u, ang, *more = (r or "0:20").split(":")
        if cid not in who:
            who[cid] = Person(cid)
        for q in who.values():
            q.show(q is who[cid])
        ims.append(tile_clip(who[cid], None if nm == "rest" else nm, float(u), float(ang), "low" in more))
        lab.append("%s %s %s" % (cid, nm, u))
    S = view.tile(ims, cols, lab)
    S.save(out)
    print("sheet", out, S.size)
elif "--clips" in a:
    view.setup(size, mood=mood)
    who = {c: Person(c) for c in PEOPLE}
    js = json.load(open(OUT_HUMANS / "anim_library.json"))["clips"]
    ims, lab = [], []
    fight = [c for c in PEOPLE if c != "dale"]
    names = [c for c in js if not any(c.endswith("_" + p) for p in PEOPLE) and not c.startswith(("grip", "flick"))]
    for k, c in enumerate(names):
        d = js[c]
        u = d["impact"] / d["length"] if "impact" in d else {"idle_controller": .3, "cheer": .4, "win_pose": .3, "drink": .5, "heavy_charge": .9, "block": .35, "dodge_l": .4, "dodge_r": .4, "dodge_b": .4, "hit_head_l": .25, "hit_head_r": .25, "hit_body": .25, "stagger": .35, "point": .5}.get(c, .3)
        p = who[(PEOPLE if k < 10 else fight)[k % (9 if k < 10 else 8)]]
        for q in who.values():
            q.show(q is p)
        ims.append(tile_clip(p, c, u, 38 if k % 2 else -38))
        lab.append("%s %.2f s (%s)" % (c, d["impact"] if "impact" in d else u * d["length"], p.id))
    for p_ in ("svetlana", "kev"):
        for q in who.values():
            q.show(q.id == p_)
        for c, u in (("grip_car_" + p_, 0.0), ("flick_switch_" + p_, 21 / 41)):
            ims.append(tile_clip(who[p_], c, u, 38))
            lab.append(c)
    S = view.tile(ims, 7, lab)
    f = pathlib.Path(out) if out else SHOTS / "anim_library.png"
    S.save(f)
    print("sheet", f, S.size)
else:
    for cid in a:
        clear()
        _lib.clear()
        view.setup(size, mood=mood)
        p = Person(cid)
        far = Person(cid + "_far") if (OUT_HUMANS / (cid + "_far.glb")).exists() else None
        print("CHECK %s tris=%d bones=%d meshes=%d shapes=%s" % (cid, p.tris, len(p.arm.data.bones), len(p.meshes), [k.name for o in p.meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks][1:5]))
        ims, lab = [], []
        p.show(True)
        H, J = p.H, p.J
        eye = .5 * (J["LeftEye"] + J["RightEye"])
        hz, hd = eye[2] - .025, J["RightHand"]
        for nm, ang, dd, z, at, f in (("front", 12, 2.3 * H, H * .58, (0, 0, H * .5), 29), ("side", 90, 2.3 * H, H * .58, (0, 0, H * .5), 29), ("back", 200, 2.3 * H, H * .58, (0, 0, H * .5), 29),
                                      ("face", 6, .85, hz + .01, (0, eye[1] - .05, hz), 28), ("profile", 62, .85, hz + .02, (0, eye[1] - .07, hz), 28), ("hand", -55, .72, hd[2] + .22, tuple(hd + [0, .03, -.07]), 27)):
            view.around(ang, dd, z, at, f)
            ims.append(view.shot(size, int(size * 1.25)))
            lab.append("%s %.2f m" % (cid, H) if nm == "front" else nm)
        for c, u, ang in MOVES[cid]:
            ims.append(tile_clip(p, c, u, ang))
            lab.append("%s %d%%" % (c, u * 100))
        p.pose()
        for s in ("angry", "grin", "pain", "blink"):
            p.morph(s, 1.0)
            view.around(8, .85, hz + .01, (0, eye[1] - .05, hz), 28)
            ims.append(view.shot(size, int(size * 1.25)))
            lab.append(s)
            p.morph(s, 0.0)
        if far:
            p.show(False)
            far.show(True)
            view.around(12, 2.3 * H, H * .58, (0, 0, H * .5), 29)
            far.pose()
            ims.append(view.shot(size, int(size * 1.25)))
            lab.append("%s_far, %d triangles" % (cid, far.tris))
            ims.append(tile_clip(far, "idle_controller", .3, 20, True))
            lab.append("%s_far, seen from the table" % cid)
        S = view.tile(ims, 6, lab)
        f = pathlib.Path(out) if out else SHOTS / (cid + ".png")
        S.save(f)
        print("sheet", f, S.size)
