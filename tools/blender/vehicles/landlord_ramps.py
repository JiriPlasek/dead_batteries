"""What can be seen of the places on the Landlord's inner row where landlord_col.glb has a roof and landlord.glb has none: gangways of
scaffold boards over the gaps between the houses and over the roofs that lie lower than the others. landlord_ramps.glb

One node, `ramps`: a child of hull, same origin, axes and scale. Only to look at; the boards lie on the surface that landlord_col.py makes.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
import landlord_col as lc  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import OUT as FOLDER, Rig, noise3  # noqa: E402
from wheel_clamp import words  # noqa: E402

#: from, to (degrees): laid with boards, or with sheets that bend over the ridge of the gable house
BOARDS = ((119.1, 170.6), (221.2, 240.9), (269.1, 300.9), (329.1, 360.9))
SHEETS = ((170.4, 179.6), (210.4, 221.4))
PARAPET = ((112, 158.5), (239.5, 330.5), (359.5, 372))  # there is a wall 16.2 out on these roofs, higher than the boards
THICK = 0.07


def surface(a):
    """The four corners of the roof's section at that angle, as the collision has them."""
    a %= 360
    n = len(lc.ROW)
    i = max(j for j in range(n) if lc.ROW[j][0] <= a)
    d = np.array((math.cos(rad(a)), math.sin(rad(a))))
    cross = lambda p, q: p[0] * q[1] - p[1] * q[0]
    ends = []
    for a_, h in (lc.ROW[i], lc.ROW[(i + 1) % n]):
        r = (lc.CLOSE.get(a_, lc.ROW_IN),) + lc.RADII[1:]
        ends.append(np.array([(q * math.cos(rad(a_)), q * math.sin(rad(a_)), z) for q, z in zip(r, h)]))
    A, B = ends
    t = np.array([-cross(d, p[:2]) / cross(d, (q - p)[:2]) for p, q in zip(A, B)])
    return A + (B - A) * t[:, None]


def frame(a):
    """At that angle: outwards, along the track, and the straight line that fits the section best (height at 15 m, slope), climb along the track."""
    P = surface(a)
    r = np.hypot(P[:, 0], P[:, 1])
    b, h = np.polyfit(r - 15, P[:, 2], 1)
    e = 0.6
    up = (np.interp(15, *section(a + e)) - np.interp(15, *section(a - e))) / (2 * rad(e) * 15)
    c, s = math.cos(rad(a)), math.sin(rad(a))
    return np.array((c, s, 0.0)), np.array((-s, c, 0.0)), h, b, up, r[0]


def section(a):
    P = surface(a)
    return np.hypot(P[:, 0], P[:, 1]), P[:, 2]


def within(a, spans):
    return any(p <= a <= q or p <= a + 360 <= q for p, q in spans)


def slab(a, r0, r1, w, t=THICK, mat="wood", lift=0.0, yaw=0.0):
    """A board across the track, without its underside: see seen_from_below."""
    er, et, h, b, up, _ = frame(a)
    q = rad(yaw)
    v = []
    for z in (0.0, -t):
        for r, s in ((r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)):
            m = (r0 + r1) / 2
            x, y = m + (r - m) * math.cos(q) - s * math.sin(q), (r - m) * math.sin(q) + s * math.cos(q)
            v.append(er * x + et * y + np.array((0, 0, h + b * (x - 15) + up * y + z + lift)))
    return Geo(v, [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], mat, 30, 0.9)


def door(a, r0, w, lift):
    """Somebody's front door has been used as well."""
    ln = 2.35
    g = [slab(a, r0, r0 + ln, w, 0.08, "red", lift)]
    for i in range(2):
        for j, l0, l1 in ((-1, 0.16, 1.00), (1, 0.16, 1.00), (-1, 1.16, 2.10), (1, 1.16, 2.10))[i::2]:
            er, et, h, b, up, _ = frame(a)
            s = j * w * 0.225
            v = []
            for d, z in ((0.0, 0.002), (0.05, 0.022)):
                for r, y in ((l0 + d, s - w * 0.165 + d), (l1 - d, s - w * 0.165 + d), (l1 - d, s + w * 0.165 - d), (l0 + d, s + w * 0.165 - d)):
                    x = r0 + r
                    v.append(er * x + et * y + np.array((0, 0, h + b * (x - 15) + up * y + z + lift)))
            g.append(Geo(v, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "red", 30, 0.7))
    return join(g)


def boards(ship, rnd):
    g = []
    for p, q in BOARDS:
        a = p
        first = True
        doors = {119.1: (131.0,), 269.1: (288.5,)}.get(p, ())
        while a < q:
            w = rnd.choice((0.30, 0.36, 0.36, 0.42))
            for d in doors:
                if a <= d < a + 1.5:
                    w = 0.95
            half = math.degrees(w / 2 / 15.0)
            c = a + half
            if c + half > q + 0.4:
                break
            _, _, _, _, _, r0 = frame(c)
            wall = within(c, PARAPET)
            r1 = (16.12 if wall and not 121 < c < 149 and not 271 < c < 299 else 16.62 + max(0.0, rnd.gauss(0.05, 0.10)))
            lift = rnd.uniform(-0.016, 0.012) + (0.05 if first or c + 3 * half > q else 0.0)
            r1 = min(r1, *(ship.wall(d, lift) - 0.03 for d in (c - half * 0.8, c, c + half * 0.8)))
            if w > 0.9:
                g.append(door(c, 13.62, w, lift + 0.01))
                g += [slab(c, r0 - 0.02, 13.58, w * 0.98, mat="wood", lift=lift - 0.01), slab(c, 16.02, r1, w * 0.98, mat="wood", lift=lift - 0.01)]
            elif rnd.random() < 0.13 and not wall:  # two short ones instead of a long one
                m = rnd.uniform(14.4, 15.6)
                g += [slab(c, r0 - 0.04, m, w, lift=lift, yaw=rnd.gauss(0, 0.6)), slab(c, m + 0.03, r1, w, lift=lift - 0.012, yaw=rnd.gauss(0, 0.6))]
            else:
                g.append(slab(c, r0 - 0.04, r1, w, mat=rnd.choices(("wood", "rust", "metal"), (0.90, 0.06, 0.04))[0], lift=lift, yaw=rnd.gauss(0, 0.45)))
            first = False
            a = c + half + math.degrees(rnd.choice((0.015, 0.02, 0.03, 0.05)) / 15.0)
    return g


def sheets(rnd):
    """Corrugated iron, bent over the ridge."""
    g = []
    for p, q in SHEETS:
        n = round(rad(q - p) * 15 / 0.92)
        for i in range(n):
            a0, a1 = p + (q - p) * (i - 0.05) / n, p + (q - p) * (i + 1.05) / n
            m = 10
            out, v = rnd.uniform(-0.02, 0.10), []
            for j in range(m + 1):
                P = surface(lerp(a0, a1, j / m))
                er = np.array((*unit(P[0][:2]), 0.0))
                z = (0.022 if j % 2 else -0.022) + 0.012 * (i % 2) + 0.012
                v += [P[0] - er * 0.05, P[1], P[2], P[3] + er * (out + 0.02)]
                for c in range(-4, 0):
                    v[c] = v[c] + np.array((0, 0, z))
            f = [(4 * j + c, 4 * j + c + 1, 4 * j + c + 5, 4 * j + c + 4) for j in range(m) for c in range(3)]
            s = Geo(v, f, "rust" if rnd.random() < 0.55 else "metal", 70, 0.5)
            if s.normals()[0][0][2] < 0:
                s.f = [c[::-1] for c in s.f]
            g.append(s)
    return g


class Ship:
    """The hull as it is, to stand poles on."""

    def __init__(self):
        from verify import Glb
        g = Glb(os.path.join(FOLDER, "landlord.glb"))
        n = next(n for n in g.j["nodes"] if n["name"] == "hull")
        v, f, at = [], [], 0
        for p in g.j["meshes"][n["mesh"]]["primitives"]:
            q = g.read(p["attributes"]["POSITION"]).astype(float)
            t = g.read(p["indices"]).reshape(-1, 3).astype(int)
            v.append(np.column_stack([q[:, 0], -q[:, 2], q[:, 1]]))
            f += [tuple(i + at for i in c) for c in t.tolist()]
            at += len(q)
        from mathutils.bvhtree import BVHTree
        self.bvh = BVHTree.FromPolygons([tuple(p) for p in np.vstack(v)], f, all_triangles=True)

    def below(self, p):
        from mathutils import Vector
        h = self.bvh.ray_cast(Vector(p), Vector((0, 0, -1)))
        return None if h[0] is None else h[0][2]

    def wall(self, a, lift):
        """How far out a board at that angle can go before it runs into something."""
        from mathutils import Vector
        er, et, h, b, up, _ = frame(a)
        low = min(self.bvh.ray_cast(Vector(er * 15.6 + np.array((0, 0, h + b * 0.6 + lift - q))), Vector(er + np.array((0, 0, b))).normalized(), 2.0)[3] or 9.0 for q in (0.0, THICK))
        return 15.6 + low


def seen_from_below(ship, boards_, sheets_):
    """Undersides for the boards and sheets that have room under them. The others lie on a roof."""
    out = []
    for g, board in [(q, True) for q in boards_] + [(q, False) for q in sheets_]:
        if board:
            v, f = g.v[:8], [(7, 6, 5, 4)]
            line = lerp(v[[0, 3]].mean(0), v[[1, 2]].mean(0), np.linspace(0.1, 0.9, 5)[:, None])
        else:
            v, f = g.v, [q[::-1] for q in g.f]
            line = np.concatenate([v.reshape(-1, 4, 3)[i] for i in (1, 5, 9)])
        low = [(p[2], ship.below(p - np.array((0, 0, THICK + 0.03)))) for p in line]
        if any(y is None or z - y > 0.45 for z, y in low):
            out.append(Geo(v, f, g.m[0], 70, 0.4))
    return out


def under(ship, rnd):
    """Bearers along the track, poles under them and braces between the poles."""
    g = []
    pole = lambda a, b, r=0.045: tube([a, b], r, 4, mat="metal", caps=False, wear=0.3)
    for p, q in ((119.4, 179.0), (210.8, 240.6), (269.4, 300.6), (329.4, 360.6)):
        n = max(2, round((q - p) / 7.0))
        ang = np.linspace(p, q, n + 1)
        for r in (13.80, 15.05, 16.05):  # the houses have their outer wall at 16.2
            pts, feet = [], []
            for a in ang:
                er, et, h, b, up, r0 = frame(a)
                x = max(r, r0 + 0.25)
                if within(a, SHEETS):  # follow the bent sheet instead of the straight board
                    z = float(np.interp(x, *section(a))) - 0.05
                else:
                    z = h + b * (x - 15) - THICK - 0.02
                c = er * x + np.array((0, 0, z))
                y = ship.below(c - np.array((0, 0, 0.17)))
                pts.append(c)
                feet.append(None if y is None or c[2] - y < 0.42 or c[2] - y > 4.5 else y)
            for i in range(n):  # the bearer itself: two sides and an underside
                a, b = pts[i], pts[i + 1]
                lo = ship.below((a + b) / 2 - np.array((0, 0, 0.02)))
                if lo is None or (a + b)[2] / 2 - lo < 0.20:
                    continue
                d = unit(b - a)
                s = unit(np.cross(d, (0, 0, 1.0))) * 0.05
                z = np.array((0, 0, 0.17))
                a, b = a - d * 0.05, b + d * 0.05
                g.append(Geo([a - s, a - s - z, a + s - z, a + s, b - s, b - s - z, b + s - z, b + s], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (0, 3, 2, 1), (4, 5, 6, 7)], "wood", 30, 0.6))
                if g[-1].normals()[0][1][2] > 0:
                    g[-1].f = [q_[::-1] for q_ in g[-1].f]
            if r == 15.05:
                continue
            down = np.array((0, 0, -0.15))
            for i in range(n + 1):
                if feet[i] is not None:
                    c = pts[i]
                    g.append(pole((c[0], c[1], feet[i] - 0.02), c + down))
            for i in range(n):
                if feet[i] is None or feet[i + 1] is None or min(pts[i][2] - feet[i], pts[i + 1][2] - feet[i + 1]) < 1.1:
                    continue
                a, b = np.array((*pts[i][:2], feet[i] + 0.25)), pts[i + 1] + 2 * down
                if i % 2:
                    a, b = pts[i] + 2 * down, np.array((*pts[i + 1][:2], feet[i + 1] + 0.25))
                g.append(pole(a, b, 0.035))
    return g


def sign():
    """FIRE ESCAPE, with an arrow that points at the ground, some thirty metres down."""
    p = rrect(2.90, 0.62, 0.07, 1)
    n = len(p)
    g = [Geo([(x, y, z) for z in (0.0, 0.04) for x, y in p], [tuple(range(n, 2 * n)), tuple(range(n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "white", 30, 0.9),
         words("FIRE ESCAPE", 0.275, "red", gap=0.13, space=0.42).move(-0.20, -0.137, 0.043),
         Geo([(-0.05, 0.0, 0), (0.05, 0.0, 0), (0.05, 0.20, 0), (-0.05, 0.20, 0), (-0.15, 0.0, 0), (0.0, -0.20, 0), (0.15, 0.0, 0)], [(0, 1, 2, 3), (4, 5, 6)], "red", 40, -1.0).move(1.19, 0.0, 0.043)]
    a = 137.0
    er, et, h, b, up, _ = frame(a)
    at = er * 16.46 + np.array((0, 0, h - 0.62))
    return join(g).rot("z", -2.5).xf(aim(er, (0, 0, 1), at))


def grime(v, n):
    """Weather, tyre marks along the middle, and what has collected on the bearers."""
    r = np.hypot(v[:, 0], v[:, 1])
    big = noise3(v * (0.9, 0.9, 0.9), 4) * 0.6 + noise3(v * 2.7, 9) * 0.4
    track = np.exp(-((r - 14.35) / 0.28) ** 2) + np.exp(-((r - 15.55) / 0.28) ** 2)
    each = noise3(np.column_stack([np.arctan2(v[:, 1], v[:, 0]) * 15 * 2.6, 0 * r, 0 * r]), 12)  # some boards have been out longer than others
    return np.clip(0.18 + 0.40 * smoothstep(0.42, 0.75, big) + 0.50 * smoothstep(0.35, 0.75, each) + 0.12 * track * (n[:, 2] > 0.7), 0, 0.82)


def build(name="landlord_ramps"):
    k.reset()
    rnd = random.Random(1951)
    ship = Ship()
    parts = {"boards": boards(ship, rnd), "sheets": sheets(rnd), "under": under(ship, rnd), "sign": [sign()]}
    parts["undersides"] = seen_from_below(ship, parts["boards"], parts["sheets"])
    print("  ", {n: join(g).tris() for n, g in parts.items()})
    rig = Rig(name, 32, 1.4)
    rig.part("ramps", join([join(g) for g in parts.values()]), grime=grime)
    return rig.write(extra={
        "note": "child of hull, same origin and axes; to look at only. Lies on the inner roof of landlord_col.glb at the angles (0 = +x, 90 = front) in `spans`, where landlord.glb has no roof at that height",
        "spans": [[119, 180], [210, 241], [269, 301], [329, 361]],
    })


if __name__ == "__main__":
    build()
