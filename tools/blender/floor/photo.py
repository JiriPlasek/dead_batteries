"""Photographs for the covers of the magazines: a telegraph pole, finished; and a robot cleaner before it met Dale.

  bash .cache/floor/b.sh photo.py [pole] [robot] [--quick]          writes .cache/floor/photo/<name>.png
Our own models, staged with the kit boxes' studio (room_props/boxart.py).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "room_props"))
import boxart as B          # noqa: E402
import bmesh          # noqa: E402
import bpy          # noqa: E402

OUT = os.path.join(B.ROOT, ".cache", "floor", "photo")
GONE = ("speaker", "cone_", "knife", "leds", "strobe", "battery", "mouth")          # what the shop added to it
DIRT = ("fabric", "paper", "wood", "bone", "white", "copper", "brass", "red", "yellow")          # tape, label, crumbs, glue


def pole():
    ev = B.SCENES["telegraph_pole"]()
    return ev, (1060, 1500)


def robot():
    """Studio: a paper background that comes down to the floor in a curve."""
    m = bpy.data.materials.new("paper_")
    t, p = B.tree(m)
    p.inputs["Base Color"].default_value = (0.34, 0.45, 0.42, 1)
    p.inputs["Roughness"].default_value = 0.9

    def h(x, y):
        k = -y - 2.6
        return 0.0 if k < 0 else 2.2 * (1 - math.cos(min(math.pi / 2, k / 2.2))) + max(0.0, k - 2.2 * math.pi / 2)
    B.sheet_mesh("cyc", h, 8, 60, -14, 14, -9, 8, m)
    top, new = B.bring("characters/machines/dustin.glb", "machine", (0, 0, 0), yaw=34, scale=0.1)
    for o in new:
        if o.name.startswith(GONE):
            o.hide_render = True
        if o.type == "MESH" and o.name.split(".")[0] in ("body", "lid", "bumper"):
            me = o.data
            part = o.name.split(".")[0]
            bad = [i for i, q in enumerate(me.materials) if q and (q.name.split(".")[0] in DIRT or (part, q.name.split(".")[0]) in (("body", "metal"), ("body", "rim"), ("body", "light_rear"), ("body", "chrome"), ("body", "rubber"), ("bumper", "trim"), ("lid", "metal")))]
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context="FACES")
            bm.to_mesh(me)
            bm.free()
    B.camera((0.15, 4.9, 1.75), (0.0, 0.0, 0.30), 50)
    w = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.9, 0.95, 1.0, 1), 0.35
    B.aimed("AREA", (-3.2, 3.0, 4.2), (0, 0, 0.2), 420, (1.0, 0.95, 0.88), 2.6)
    B.aimed("AREA", (4.0, 1.5, 2.4), (0, 0, 0.2), 120, (0.85, 0.93, 1.0), 2.2)
    B.aimed("AREA", (0.5, -3.2, 3.4), (0, 0, 0.3), 180, (1.0, 1.0, 1.0), 1.6)
    return 0.2, (1300, 950)


def main(a):
    quick = "--quick" in a
    os.makedirs(OUT, exist_ok=True)
    for n in [q for q in a if not q.startswith("--")] or ["pole", "robot"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        B.GLOW[0] = 1.0
        ev, (w, h) = {"pole": pole, "robot": robot}[n]()
        B.settings(*((w // 2, h // 2, 40) if quick else (w, h, 200)), ev)
        B.shoot(os.path.join(OUT, n + ".png").replace("\\", "/"))
        print("PHOTO", n, flush=True)


if __name__ == "__main__" and "--" in sys.argv:
    main(sys.argv[sys.argv.index("--") + 1:])
