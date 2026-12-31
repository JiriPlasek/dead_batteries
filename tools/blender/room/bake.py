"""Bakes the light that the lamps of the room throw around, group by group, into .cache/room_env/bake/<group>.npy (linear, 4096 x 4096 x 4,
fourth channel: baked or not). light.py makes the pictures for the game of it.

  blender -b --factory-startup -P bake.py -- [--groups 1,2,3] [--samples 128] [--size 4096] [--cpu]
Groups 1 (table) and 2 (strips): only what comes back from other things, direct light is real in the game. Group 3 (everything
small): all of its light. No colour of the surface itself in any of them."""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "structures")]
import bpy  # noqa: E402
import numpy as np  # noqa: E402

import common as K  # noqa: E402
import kit  # noqa: E402
import mats  # noqa: E402
import look  # noqa: E402
import plan as L  # noqa: E402

OUT = os.path.join(K.WORK, "bake")
SPILL = 2.6                  # what the game makes of the lamp called table_spill
WHITER = {1: 0.45, 2: 0.15, 3: 0.15}        # and how far it takes the colours of the lamps toward white


def names(o):
    return [m.name.split(".")[0] for m in o.data.materials]


def without(o, mats):
    """Takes the faces of some materials out of a mesh: bulbs, whose light comes from lamps."""
    import bmesh
    bad = [i for i, n in enumerate(names(o)) if n in mats]
    if not bad:
        return
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context="FACES")
    bm.to_mesh(o.data)
    bm.free()


def build(info):
    kit.reset()
    kit.MATERIALS.update(json.load(open(os.path.join(look.ROOT, "game", "maps", "env_materials.json"), encoding="utf-8")))
    kit.MATERIALS.update(mats.ROOM)                                  # newer than what the game has
    obs = [o for o in look.load(os.path.join(look.ROOM, "room.glb")) if o.type == "MESH"]
    for o in [o for o in obs if o.name.startswith("panes")]:
        obs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)
    glass = tuple(n for n, q in kit.MATERIALS.items() if isinstance(q, dict) and q.get("glass"))          # a pane would stop the light, and the game bakes none on it
    for o in obs:
        without(o, ("lamp_warm", "lamp_cold", "room_tube_dying") + glass)
    look.dress(obs, False, True)
    for k in ("lamp", "shutter_door"):
        q = info["nodes"][k]
        extra = [o for o in look.load(os.path.join(look.ROOM, q["file"]), look.place(q["at"], q["yaw"])) if o.type == "MESH"]
        for o in extra:
            without(o, ("lamp_warm",))
        look.dress(extra, False, True)
    look.tray(2)
    for o in bpy.context.scene.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    room = bpy.context.view_layer.objects.active
    room.data.uv_layers[1].name = "UV2"                              # the file does not keep names of coordinates
    room.data.uv_layers[0].active_render = True
    for m in {m for o in bpy.context.scene.objects if o.type == "MESH" for m in o.data.materials if m}:       # no bumps in soft light
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.type == "BSDF_PRINCIPLED":
                for l in list(n.inputs["Normal"].links):
                    m.node_tree.links.remove(l)
    return room


def glow(room, on):
    """Turns glowing surfaces up to the energy the plan gives them, or off."""
    me = room.data
    ar, mi = np.zeros(len(me.polygons)), np.zeros(len(me.polygons), np.int64)
    me.polygons.foreach_get("area", ar)
    me.polygons.foreach_get("material_index", mi)
    A = np.bincount(mi, ar, len(me.materials))
    for i, m in enumerate(me.materials):
        n = m.name.split(".")[0]
        spec = kit.MATERIALS.get(n, {})
        if not (spec.get("glow") or spec.get("lit")):
            continue
        e = 0.0
        if on:
            e = L.GLOW[n] * 4 * math.pi / A[i] if n in L.GLOW else spec.get("glow", spec.get("lit", 0)) * (2.5 if spec.get("lit") else 1.0)
            print("GLOW %-18s %.3f m2 at %.1f" % (n, A[i], e))
        for q in m.node_tree.nodes:
            if q.type == "BSDF_PRINCIPLED":
                q.inputs["Emission Strength"].default_value = e


def main(a):
    def opt(k, d):
        return type(d)(a[a.index(k) + 1]) if k in a else d
    N, spp = opt("--size", 4096), opt("--samples", 128)
    want = [int(v) for v in opt("--groups", "1,2,3").split(",")]
    os.makedirs(OUT, exist_ok=True)
    info = json.load(open(os.path.join(look.ROOM, "room.json"), encoding="utf-8"))
    room = build(info)
    img = bpy.data.images.new("light", N, N, alpha=True, float_buffer=True, is_data=True)
    for m in room.data.materials:
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = img
        for q in m.node_tree.nodes:
            q.select = q == n
        m.node_tree.nodes.active = n
    look.engine(spp, "--cpu" not in a)
    s = bpy.context.scene
    s.world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces = 8, 6, 2
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = False
    s.cycles.sample_clamp_indirect = 8.0
    s.cycles.sample_clamp_direct = 0.0
    s.render.bake.margin = 0
    s.render.bake.use_clear = True
    for g in want:
        t = time.time()
        if g == 3:
            q = [dict(x, id="b%d" % i, group=3, range=9, colour=[int(x["colour"][j:j + 2], 16) / 255 for j in (0, 2, 4)]) for i, x in enumerate(L.BAKED)]
        else:
            q = [dict(x) for x in info["lamps"] if x["group"] == g]
            for x in q:
                if x["id"] == "table_spill":
                    x["energy"] *= SPILL
        for x in q:
            x["colour"] = [v + (1 - v) * WHITER[g] for v in x["colour"]]
        lights = look.lamps({"lamps": q})
        glow(room, g == 3)
        for o in bpy.context.scene.objects:
            o.select_set(o == room)
        bpy.context.view_layer.objects.active = room
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"INDIRECT"} if g < 3 else {"DIRECT", "INDIRECT"}, uv_layer="UV2", margin=0, use_clear=True)
        px = np.zeros(N * N * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(N, N, 4)
        np.save(os.path.join(OUT, "%d.npy" % g), px)
        on = px[..., 3] > 0
        print("BAKED group %d in %.0f s, %.0f%% of the picture, light max %.3f mean %s" % (g, time.time() - t, on.mean() * 100, px[..., :3].max(), px[on][:, :3].mean(0) if on.any() else None), flush=True)
        for v in lights.values():
            for o in v:
                bpy.data.objects.remove(o, do_unlink=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
