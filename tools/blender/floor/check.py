"""Look over the finished GLBs of Act 3: names, materials, one kind of attributes, closed collision, how far the visible surface and
the collision are apart where one drives, and steps in the way of the wheels.

  run_blender.sh check.py -- [ids …]        (all when none are given)       FLOOR_OUT: another folder"""
import glob
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fk          # noqa: E402
import kit          # noqa: E402

import numpy as np          # noqa: E402
from mathutils import Vector          # noqa: E402
from mathutils.bvhtree import BVHTree          # noqa: E402


import importlib.util          # noqa: E402

sp = importlib.util.spec_from_file_location("structures_check", os.path.join(kit.HERE, "check.py"))
SC = importlib.util.module_from_spec(sp)
sp.loader.exec_module(SC)

# id: lanes a car takes: name, x from, x to, y from, y to, height to look down from[, True when it runs along X]
LANES = {
    "record_player": [("deck", -5.0, 13.5, -10.5, 10.5, 5.2), ("strip", -13.0, -10.6, -1, 5.5, 6.0)],
    "sleeve_ramp": [("up", -9.6, 9.6, -11.2, 9.8, 9)],
    "fan_floor": [("across", -9.5, 9.5, -22.0, 22.0, 9), ("beside", 9.6, 10.2, -9.8, 9.8, 9)],
    "track_straight": [("run", -3.8, 3.8, -8, 8, 2)], "track_ramp": [("run", -3.8, 3.8, -16, 16, 12)], "track_ramp_low": [("run", -3.8, 3.8, -12, 12, 9)],
    "track_kicker": [("run", -3.8, 3.8, -7.5, 6.4, 9)], "track_end": [("run", -3.8, 3.8, -3.2, 2, 2)], "track_loop": [("in", -8.9, -1.5, -18, 0, 3.0), ("out", 1.5, 8.9, 0, 18, 3.0)],
    "book_a": [("top", -5, 5, -7, 7, 9)], "book_b": [("top", -4, 4, -6.5, 6.5, 9)], "book_c": [("top", -6, 6, -8, 8, 9)], "book_d": [("top", -3.8, 3.8, -6.2, 6.2, 9)], "book_e": [("top", -5.6, 5.6, -7.5, 7.5, 9)],
    "book_open": [("over", -10.5, 10.5, -15.0, 15.0, 9)], "book_stairs": [("up", -6.5, 6.5, -20.8, 19.0, 9)], "binder": [("up", -9.5, 9.5, -10.6, 8.7, 9)],
    "tube": [("floor", -3.0, 3.0, -27.5, 27.5, 3.0)], "tube_crushed": [("floor", -3.0, 3.0, -27.5, 27.5, 2.6)],
    "pizza_box": [("up", -9.5, 0.5, -25.6, 22.0, 14)], "board": [("up", -6.0, 6.0, -21.2, 13.0, 14), ("tail", -2.0, 2.0, 13.0, 19.4, 14)], "board_nose": [("up", -6.0, 6.0, -6.2, 0.0, 6)],
    "plank_a": [("top", -3.0, 3.0, -48.5, 47.8, 5)], "plank_b": [("top", -3.0, 3.0, -30.5, 30.5, 5)], "table_leg": [("top", -2.4, 2.4, -18.5, 17.8, 9)], "rat_trap": [("over", -1.2, 1.2, -5.0, 5.0, 3)],
    "dustpan": [("in", -4.0, 4.0, -10.5, 0.8, 5)],
    "ashtray": [("in", -1.5, 1.5, -13.5, 2.0, 5)], "bottle_broken": [("through", -1.1, 1.1, -7.5, 7.0, 2.0)], "can_crushed": [("over", -1.0, 1.0, -6.0, 6.0, 5)],
    "mug_lying": [("in", -1.0, 1.0, -6.5, 1.5, 2.2)], "paint_tin": [("in", -1.7, 1.7, -13.5, 3.5, 2.6)], "tape_roll": [("through", -1.2, 1.2, -10.5, 10.5, 3.0)],
    "brush_paint": [("up", -1.5, 1.5, -11.0, -1.0, 4)], "cassette": [("up", -1.2, 1.2, -7.0, 3.5, 3)], "vhs": [("up", -2.2, 2.4, -9.5, 5.8, 4)],
    "pencil": [("over", -4.0, 4.0, -2.0, 2.0, 2)], "knife_hobby": [("over", -3.5, 4.0, -2.0, 2.0, 2)], "screwdriver": [("over", 1.0, 5.0, -2.5, 2.5, 2)], "pliers": [("over", -1.0, 1.0, 0.0, 7.0, 2)],
    "dock": [("plate", -6.0, 6.0, -3.0, 7.5, 5)], "cable_straight": [("over", -4.0, 4.0, -0.04, 0.04, 3)], "cable_bend": [("over", 0.0, 3.0, -4.0, 4.5, 3)],
    "record_warped": [("in", -3.0, 3.0, -11.0, 9.2, 9)], "poster_curl": [("lane", -2.5, 3.4, -20.0, 19.5, 9.5)], "magazines": [("up", -5.0, 5.0, -21.0, 19.0, 9)],
    "steel_rule": [("over", -0.7, 0.7, -11.0, 11.0, 3)], "steel_rule_ramp": [("up", -0.7, 0.7, -11.2, 9.9, 9)], "glasses": [("gate", 1.4, 3.5, -3.0, 3.0, 1.8)],
    "sprue_gate": [("along", -2.6, 2.6, -12.0, 12.0, 1.5), ("across", -7.0, 7.0, -2.8, 2.8, 1.5, True)], "card_house": [("tunnel", -0.9, 0.9, -4.0, 4.0, 1.8)],
    "shoe": [("heel", -1.4, 1.4, -20.5, -3.4, 5.0), ("toe", -1.4, 1.8, -3.4, 10.9, 2.4)], "sock": [("leg", -6.6, 0.0, -11.5, 6.8, 4), ("over", -7.5, 13.5, 3.0, 4.6, 4)],
}

# id: ways through something: name, x from, x to, height from, to, y from, y to[, True when it runs along X]: nothing solid may be in there
GATES = {"glasses": [("gate", 1.45, 3.45, 0.35, 2.4, -3.0, 3.0), ("behind", -4.0, 4.0, 0.35, 2.0, 1.2, 9.5)], "card_house": [("tunnel %d" % i, i * 3.82 - 0.75, i * 3.82 + 0.75, 0.2, 1.7, -4.0, 4.0) for i in (-1, 0, 1)],
         "sprue_gate": [("along", -2.6, 2.6, 0.35, 1.9, -12.0, 12.0), ("across", -7.0, 7.0, 0.35, 5.0, -3.2, 3.2, True)], "poster_curl": [("lane", -2.6, 3.5, 0.45, 2.5, -20.0, 20.0)],
         "torch": [("beam", -1.5, 1.5, 0.4, 3.4, 5.0, 14.0)]}


def tree(P, T):
    return BVHTree.FromPolygons([Vector(q) for q in P], [tuple(int(i) for i in t) for t in T])


def merge(js, b, nodes):
    P, T, M, off = [], [], [], 0
    for n in nodes:
        p, t, m = SC.mesh(js, b, n)
        P.append(p)
        T.append(t + off)
        M += m
        off += len(p)
    return np.concatenate(P), np.concatenate(T), M


def closed(P, T):
    q = np.unique(np.round(P * 2000), axis=0, return_inverse=True)[1].reshape(-1)[T]
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]])
    e = e[e[:, 0] != e[:, 1]]
    n = np.unique(np.sort(e, 1), axis=0, return_counts=True)[1]
    return int(np.sum(n % 2))


def one(sid):
    js, b = SC.load(os.path.join(kit.OUT, sid + ".glb"))
    SC.place(js)
    nodes = [n for n in js["nodes"] if "mesh" in n]
    vis = [n for n in nodes if not n["name"].endswith("_col")]
    col = [n for n in nodes if n["name"].endswith("_col")]
    bad = []
    for n in nodes:
        for pr in js["meshes"][n["mesh"]]["primitives"]:
            at = sorted(pr["attributes"])
            want = ["NORMAL", "POSITION"] if n in col else ["COLOR_0", "NORMAL", "POSITION", "TEXCOORD_0"]
            if at != want:
                bad.append("%s has %s" % (n["name"], at))
    for m in js.get("materials", []):
        if m["name"] not in kit.MATERIALS:
            bad.append("unknown material " + m["name"])
        if not m.get("doubleSided"):
            bad.append("single sided " + m["name"])
        if m.get("alphaMode", "OPAQUE") != "OPAQUE":
            bad.append("not opaque " + m["name"])
    for n in nodes:
        if n["name"].endswith("_col") and n["name"][:-4] not in [q["name"] for q in vis]:
            bad.append("no visible twin for " + n["name"])
        if set(n) & {"rotation", "scale", "matrix"}:
            bad.append("turned or scaled node " + n["name"])
    P, T, M = merge(js, b, vis)
    p2, t2, _ = merge(js, b, col) if col else (P[:0], T[:0], [])          # what has none can be driven through
    for n in col:
        q = SC.mesh(js, b, n)
        k = closed(q[0], q[1])
        if k:
            bad.append("%s open at %d edges" % (n["name"], k))
    prims = sum(len(js["meshes"][n["mesh"]]["primitives"]) for n in vis)
    print("%-18s %6d triangles, %2d surfaces, %d materials, collision %5d, %5.1f x %5.1f x %5.1f  %s" % (
        sid, len(T), prims, len(js.get("materials", [])), len(t2), *(P.max(0) - P.min(0)), "; ".join(bad) or "ok"))
    if not col:
        return
    A, B = tree(P, T), tree(p2, t2)
    down = Vector((0, 0, -1))
    for name, x0, x1, y0, y1, z, *ax in LANES.get(sid, []):
        d, alone, step, worst = [], 0, 0.0, None
        if ax:
            x0, x1, y0, y1 = y0, y1, x0, x1
        for x in np.linspace(x0, x1, 17):
            last = None
            for y in np.arange(y0, y1, 0.08):
                o = Vector((float(y), float(x), z) if ax else (float(x), float(y), z))
                h, q = A.ray_cast(o, down), B.ray_cast(o, down)
                za, zb = (h[0].z if h[0] else 0.0), (q[0].z if q[0] else 0.0)
                za, zb = max(za, 0.0), max(zb, 0.0)
                d.append(za - zb)
                if last is not None and q[1] is not None:
                    s = abs(zb - last)
                    if s > step:
                        step, worst = s, (round(float(x), 2), round(float(y), 2), round(zb, 2))
                last = zb
        d = np.array(d)
        steep = math.degrees(math.atan(step / 0.08))
        print("    %-8s visible over collision: median %+.3f, worst 1%% %+.3f %+.3f; steepest 8 cm of the way %.1f deg (%.2f m) at %s" % (
            name, np.median(d), np.percentile(d, 0.5), np.percentile(d, 99.5), steep, step, worst))
    for name, x0, x1, z0, z1, y0, y1, *ax in GATES.get(sid, []):
        hit = []
        if ax:
            x0, x1, y0, y1 = y0, y1, x0, x1
        for x in np.linspace(x0, x1, 25):
            for z in np.linspace(z0, z1, 13):
                a, b = Vector((float(x), y0, float(z))), Vector((0, 1, 0))
                if ax:
                    a, b = Vector((a.y, a.x, a.z)), Vector((1, 0, 0))
                q = B.ray_cast(a, b, y1 - y0)
                if q[0]:
                    hit.append(tuple(round(k, 2) for k in q[0]))
        print("    %-8s %.1f m wide, %.2f to %.2f m above the floor: %s" % (name, x1 - x0, z0, z1, "free" if not hit else "%d of 325 blocked, first at %s, last at %s" % (len(hit), hit[0], hit[-1])))


if __name__ == "__main__" and "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]
    for i in a or sorted(os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(kit.OUT, "*.glb"))):
        one(i)
