"""Grey block-out of the room: right sizes, no beauty. blender -b -P block.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "structures")]
import kit  # noqa: E402
import plan as L  # noqa: E402

OUT = os.environ.get("ROOM_OUT") or os.path.join(kit.ROOT, ".cache", "room_env", "stage")
kit.OUT = OUT


def gbox(g, x0, x1, y0, y1, z0, z1, mat, **k):
    g.box(x1 - x0, z1 - z0, y1 - y0, ((x0 + x1) / 2, -(z0 + z1) / 2, (y0 + y1) / 2), mat, **k)


def wall(g, along, at, a0, a1, holes, mat, t=0.2, top=None):
    """Wall with square holes, along x (at = z) or along z (at = x). Outside of the room is on the far side."""
    ys = L.EAVES
    cuts = sorted({a0, a1, *[h[0] for h in holes], *[h[1] for h in holes]})
    s = 1 if at > 0 else -1
    for a, b in zip(cuts, cuts[1:]):
        h = next((q for q in holes if q[0] <= a and b <= q[1]), None)
        for y0, y1 in ([(0.0, h[2]), (h[3], ys)] if h else [(0.0, ys)]):
            if y1 - y0 < 1e-3:
                continue
            if along == "x":
                gbox(g, a, b, y0, y1, min(at, at + s * t), max(at, at + s * t), mat)
            else:
                gbox(g, min(at, at + s * t), max(at, at + s * t), y0, y1, a, b, mat)


def main():
    kit.reset()
    g = kit.Geo("a_block", 5)
    P = L.P
    gbox(g, -L.X - 0.2, L.X + 0.2, -0.2, 0.0, L.ZB - 0.2, L.ZF + 0.2, "concrete_floor")
    wall(g, "x", L.ZB, -L.X, L.X, [L.OFFICE, L.WINDOW], "brick_painted")
    wall(g, "x", L.ZF, -L.X, L.X, [L.SHUTTER], "brick_painted")
    wall(g, "z", -L.X, L.ZB, L.ZF, [], "brick_painted")
    wall(g, "z", L.X, L.ZB, L.ZF, [], "brick_painted")
    for z, d in ((L.ZB, 1), (L.ZF, -1)):                    # gables
        g.face([P(-L.X, L.EAVES, z), P(L.X, L.EAVES, z), P(0, L.RIDGE, z)], "corrugated", out=P(0, 0, d))
        g.face([P(-L.X, L.EAVES, z - 0.05 * d), P(L.X, L.EAVES, z - 0.05 * d), P(0, L.RIDGE, z - 0.05 * d)], "corrugated", out=P(0, 0, -d))
    for s in (-1, 1):
        for o, dy in ((-1, 0.0), (1, 0.06)):
            g.face([P(s * L.X, L.EAVES + dy, L.ZB), P(s * L.X, L.EAVES + dy, L.ZF), P(0, L.RIDGE + dy, L.ZF), P(0, L.RIDGE + dy, L.ZB)], "corrugated", out=(0, 0, o))
    for z in L.TRUSS:
        g.bar(P(-L.X, L.EAVES, z), P(L.X, L.EAVES, z), 0.1, 0.12, "metal_green")
        for s in (-1, 1):
            g.bar(P(s * L.X, L.EAVES, z), P(0, L.RIDGE - 0.06, z), 0.1, 0.12, "metal_green")
            for a, b in ((0.0, 0.0), (0.33, 0.33), (0.66, 0.66)):
                x = s * L.X * a
                g.bar(P(x, L.EAVES, z), P(x, L.EAVES + (L.RIDGE - L.EAVES) * (1 - a) - 0.05, z), 0.06, 0.06, "metal_green", up=(0, 1, 0))
    # table: a ring, so that the map can be seen in it
    t = L.TABLE
    for a in ((-t, t, 0.22, 0.90, -t, -L.RIM), (-t, t, 0.22, 0.90, L.RIM, t), (-t, -L.RIM, 0.22, 0.90, -L.RIM, L.RIM), (L.RIM, t, 0.22, 0.90, -L.RIM, L.RIM), (-t, t, 0.19, 0.22, -t, t)):
        gbox(g, *a, "plywood")
    for x in (-3.3, 0, 3.3):
        for z in (-3.3, 0, 3.3):
            gbox(g, x - 0.08, x + 0.08, 0, 0.2, z - 0.08, z + 0.08, "planks_dark")
    look = {"counter": "planks_dark", "kit_shelves": "metal_grey", "drinks_fridge": "metal_red", "coin_machine": "metal_blue", "sofa": "fabric", "bar": "planks_dark", "display_case": "glass_dirty",
            "workbench": "planks_raw", "cartons_rack": "metal_grey", "right_shelves": "metal_grey", "pallets": "planks_raw", "crate_table": "planks_raw", "safe": "iron_dark"}
    for k, b in L.SOLID.items():
        if k != "table":
            gbox(g, *b, look.get(k, "plaster_beige"))
    for q in L.LAMPS:
        if q["kind"] == "tube":
            x, y, z = q["at"]
            gbox(g, x - 0.07, x + 0.07, y, y + 0.08, z - 0.75, z + 0.75, "lamp_cold")
    for x, y, z, d in ((-6.2, 3.0, -4.6, (1, -0.3, 0.35)), (6.1, 3.05, 9.9, (-1, -0.35, -0.6))):      # horns of the bingo hall
        a = kit.Vector(P(x, y, z))
        b = a + kit.Vector(P(*d)).normalized() * 0.5
        g.cyl(0.05, 0.5, tuple(a), 14, "metal_grey", axis=tuple(b - a), r2=0.24)
    ob = [kit.mesh_object(g, rays=16, ground=None, reach=2.0)]
    path = kit.export("room", ob)
    print("BLOCK", path, kit.tris(ob[0]), "tris", len(g.mats), "surfaces")

    def single(name, fn):
        kit.reset()
        q = kit.Geo(name, 3)
        fn(q)
        kit.export(name, [kit.mesh_object(q, rays=12, ground=None)])

    def lamp(q):
        q.cyl(0.012, 0.75, (0, 0, -0.75), 6, "metal_dark_rust")
        q.lathe([(0.65, -1.21), (0.60, -1.05), (0.30, -0.86), (0.10, -0.74), (0.0, -0.72)], 32, "metal_green")
        q.lathe([(0.0, -0.73), (0.10, -0.75), (0.29, -0.87), (0.59, -1.06), (0.65, -1.21)], 32, "plastic_white")
        q.ball(0.06, (0, 0, -1.02), 12, 8, "lamp_warm")
    single("lamp", lamp)
    single("stool_a", lambda q: q.cyl(0.17, 0.74, (0, 0, 0), 14, "planks_raw"))
    single("stool_b", lambda q: q.cyl(0.17, 0.74, (0, 0, 0), 14, "metal_red"))

    def chair(q):
        q.box(0.42, 0.42, 0.44, (0, 0, 0), "planks_raw", base=True)
        q.box(0.42, 0.04, 0.42, (0, -0.19, 0.44), "planks_raw", base=True)
    single("chair", chair)
    w = L.WICKET
    single("shutter_door", lambda q: q.box(w[1] - w[0], 0.05, w[3] - w[2], ((w[1] - w[0]) / 2, 0, 0), "metal_grey", base=True))


def room_json(state, **more):
    d = {"about": "The Room. Metres, x right, y up, z toward the front, origin on the floor under the middle of the table. boxes: what nobody walks through (centre, half size, yaw in degrees). "
         "lamps: energy as in Godot with attenuation 2 (white wall at 1 m from energy 1 = 1), cone = half angle; tube = strip lamp of the given length along `along`. nodes: files that stand on their own.",
         "state": state,
         "size": {"x": [-L.X, L.X], "z": [L.ZB, L.ZF], "eaves": L.EAVES, "ridge": L.RIDGE},
         "boxes": [], "lamps": [], "cameras": [], "nodes": {}, "stand": {"table": [list(q) for q in L.STAND["table"]], "dale": list(L.STAND["dale"])}}
    t = 0.2
    zm, zh = (L.ZB + L.ZF) / 2, (L.ZF - L.ZB) / 2
    walls = {"wall_left": ((-L.X - t / 2, 2.6, zm), (t / 2, 2.6, zh + t)), "wall_right": ((L.X + t / 2, 2.6, zm), (t / 2, 2.6, zh + t)),
             "wall_back": ((0, 2.6, L.ZB - t / 2), (L.X, 2.6, t / 2)), "wall_front": ((0, 2.6, L.ZF + t / 2), (L.X, 2.6, t / 2))}
    for k, (c, h) in walls.items():
        d["boxes"].append({"id": k, "at": list(c), "half": list(h), "yaw": 0.0})
    for k, (x0, x1, y0, y1, z0, z1) in L.SOLID.items():
        d["boxes"].append({"id": k, "at": [round((x0 + x1) / 2, 3), round((y0 + y1) / 2, 3), round((z0 + z1) / 2, 3)], "half": [round((x1 - x0) / 2, 3), round((y1 - y0) / 2, 3), round((z1 - z0) / 2, 3)], "yaw": 0.0})
    for q in L.LAMPS:
        q = dict(q)
        c = q["colour"]
        q["at"], q["dir"] = list(q["at"]), [round(v, 4) for v in kit.Vector(q["dir"]).normalized()]
        if "along" in q:
            q["along"] = list(q["along"])
        q["colour"] = [round(int(c[i:i + 2], 16) / 255, 4) for i in (0, 2, 4)]
        d["lamps"].append(q)
    for k, (a, b, f) in L.CAMERAS.items():
        d["cameras"].append({"id": k, "at": list(a), "look": list(b), "fov": f})
    for k, (f, x, y, z, w) in L.NODES.items():
        d["nodes"][k] = {"file": f, "at": [x, y, z], "yaw": w}
    d.update(more)
    p = os.path.join(OUT, "room.json")
    with open(p + ".part", "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=1)
        f.write("\n")
    kit.put(p + ".part", p)
    print("JSON", p, len(d["boxes"]), "boxes", len(d["lamps"]), "lamps")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    main()
    room_json("blockout")
