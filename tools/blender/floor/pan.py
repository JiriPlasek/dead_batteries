"""Dustpan, a quarter pipe by nature, and the broom that lies next to it."""
import math

import atlas
import fk
import kit
import lines
from fk import M, UP, Vector, lerp, linspace, rad

IDS = ["dustpan", "broom"]
SHOTS = {}


def surface(ln, y0, z0):
    """u = way along, w = -1..1 across: floor, rounded into the side walls, which grow toward the back."""
    S = ln.S

    def fn(u, w):
        s = S * u
        y, z, a = ln.at(s)
        n, t = Vector((0, -math.sin(a), math.cos(a))), Vector((0, math.cos(a), math.sin(a)))
        k = s / S
        half = lerp(7.0, 6.7, k)
        r = lerp(0.7, 2.6, kit.smooth(0.05, 0.7, k))
        hs = lerp(0.55, 3.7, kit.smooth(0.0, 0.62, k))
        flat = half - r
        arc = r * math.pi / 2
        up = max(0.0, hs - r)
        tot = flat + arc + up
        q = abs(w) * tot
        sg = 1 if w >= 0 else -1
        if q <= flat:
            x, h = q, 0.0
        elif q <= flat + arc:
            b = (q - flat) / r
            x, h = flat + r * math.sin(b), r * (1 - math.cos(b))
        else:
            x, h = half, r + (q - flat - arc)
        assert t
        return Vector((sg * x, y + y0, z + z0)) + n * h
    return fn


def dustpan(p):
    v, c = p.v, p.c
    ln = lines.PAN
    y0 = -9.5
    fn = surface(ln, y0, 0.12)
    S = ln.S
    us = [0.0, 0.03, 0.06] + linspace(0.1, 0.46, 6) + linspace(0.5, 1.0, 18)

    def across(n, m):
        a = linspace(0, 0.5, n) + linspace(0.5, 1.0, m)[1:]
        return [-q for q in reversed(a[1:])] + a
    # du x dv must look to the inside: x cross y is up
    v.shell(lambda a, b: fn(b, a), across(4, 11), us, 0.24, M("pan"), wear=0.8)
    c.shell(lambda a, b: fn(b, a), across(3, 9), us, 0.3, M("pan"))
    f = fk.Fr((0, y0, 0.12), (0, 1, 0), UP)
    fk.wedge(c, f, 6.95, 0.12, 0.9)
    # below it is hollow: ribs, for collision a block
    y1 = ln.end[1] + y0
    for x in (-5.6, -3.4, -1.2, 1.2, 3.4, 5.6):
        with v.part(b=0.5):
            q = [(y, ln.at_y(y - y0)[1] + 0.12 - 0.20) for y in linspace(-7.6, 0.2, 8)]
            q += [(y, z - 0.1) for y, z in ((1.2, ln.at_y(1.2 - y0)[1]), (1.75, ln.at_y(1.75 - y0)[1]))]
            foot = [(1.75, 0.55), (1.35, 0.0), (-7.6, 0.0)]
            P, T = kit.triangulate(kit.ccw(q + foot))
            for sg in (-1, 1):
                for t in T:
                    v.face([(x + sg * 0.12, *P[k]) for k in t], M("pan"), out=(sg, 0, 0))
            e = q[-1:] + foot
            for (a, za), (b, zb) in zip(e, e[1:]):
                v.face([(x - 0.12, a, za), (x + 0.12, a, za), (x + 0.12, b, zb), (x - 0.12, b, zb)], M("pan"), out=(0, zb - za, 0) if abs(a - b) < 1 else (0, 0, -1), wear=0.4)
    for g in (c,):
        with g.part():
            q = [(y, ln.at_y(y - y0)[1] + 0.12 - 0.26) for y in linspace(-7.5, 0.6, 8)]
            for sg in (-1, 1):
                for (a, za), (b, zb) in zip(q, q[1:]):
                    g.face([(sg * 6.3, a, 0), (sg * 6.3, b, 0), (sg * 6.3, b, zb), (sg * 6.3, a, za)], M("pan"), out=(sg, 0, 0))
            for (a, za), (b, zb) in zip(q, q[1:]):
                g.face([(-6.3, a, za), (6.3, a, za), (6.3, b, zb), (-6.3, b, zb)], M("pan"), out=(0, 0, 1))
                g.face([(-6.3, a, 0), (6.3, a, 0), (6.3, b, 0), (-6.3, b, 0)], M("pan"), out=(0, 0, -1))
            for (a, za), sg in ((q[0], -1), (q[-1], 1)):
                g.face([(-6.3, a, 0), (6.3, a, 0), (6.3, a, za), (-6.3, a, za)], M("pan"), out=(0, sg, 0))
    # handle: grows out of the back, runs down to the floor
    i = next(i for i in range(200) if ln.at(S * (0.6 + i / 500))[1] > 1.9)          # comes out of the wall where that is 2 m high
    w, h, a = ln.at(S * (0.6 + i / 500))
    o = (math.sin(a), -math.cos(a))
    path = [(w + y0 + o[0] * d, h + 0.12 + o[1] * d) for d in (0.22, 1.1)] + [(y1 + 2.0, 1.75), (y1 + 4.4, 1.4), (9.0, 0.85)]
    for g in (v, c):
        fr = []
        for i, (y, z) in enumerate(path):
            a = path[max(0, i - 1)]
            b = path[min(len(path) - 1, i + 1)]
            d = Vector((0, b[0] - a[0], b[1] - a[1])).normalized() if i else Vector((0, *o))
            fr.append(fk.Fr((0, y, z), d, (0, -d.z, d.y), i))
        wd = [2.3, 1.7, 1.35, 1.45, 1.5]
        fk.loft(g, fr, lambda i, f: [(math.copysign(abs(math.cos(q)) ** 0.7, math.cos(q)) * wd[i], math.copysign(abs(math.sin(q)) ** 0.7, math.sin(q)) * lerp(0.75, 0.6, i / 4))
                                     for q in [kit.TAU * (k + 0.5) / 12 for k in range(12)]], M("pan"), wear=0.4)
    fk.check_foot("dustpan", ln)
    print("PAN lip at y %.2f, z %.2f" % (y1, ln.end[2] + 0.12))
    fk.hole(v, (0, 8.1, 1.70), (0, 0.25, 1), 0.42)          # to hang it up by


def broom(p):
    v, c = p.v, p.c
    # handle: lies on the floor at its end, on its head at the other
    a, b = Vector((0, -22.0, 0.86)), Vector((0, 12.4, 2.3))
    d = (b - a).normalized()
    c.tube([a, b], 0.86, 12)
    n0 = len(v.F)
    path = [a + d * 0.05, a + d * 0.14, a + d * 0.40, a + d * 0.85] + [a.lerp(b, k) for k in linspace(0.07, 1, 11)]
    v.tube(path, 0.85, 18, M("wood"), radii=[0.35, 0.56, 0.76, 0.85] + [0.85] * 11, wear=0.15)
    fk.turned(v, n0, a, b, 0.85, "raw", 3.0)
    # hole to hang it up by; nobody has
    q = a + d * 2.1 + UP * 0.0
    n = d.cross(Vector((1, 0, 0))).normalized()
    n = n if n.z > 0 else -n
    fk.hole(v, q + n * 0.845, n, 0.30)
    # steel socket with two screws
    v.tube([b - d * 2.4, b - d * 2.3, b + d * 0.8], 0.98, 20, M("steel"), radii=[0.90, 0.98, 1.10], wear=0.3)
    for k in (0.8, 1.7):
        fk.screw(v, b - d * k + n * 1.0, 0.22, 0.10, M("steel"), 40 * k, True, n, M("steel"), 10)
    # head: a block with rounded back, bristles lie forward
    with c.at(0, 13.6, 0):
        c.sweep([(-1.6, 0.4), (-1.3, 0.1), (1.5, 0.0), (1.5, 4.3), (-1.3, 4.2), (-1.6, 3.9)], [(x, 0, 0) for x in linspace(13.0, -13.0, 9)], M("wood"), wear=0.5)
    n0 = len(v.F)
    with v.at(0, 13.6, 0):
        pr = [(-1.62, 0.62), (-1.52, 0.30), (-1.25, 0.10), (1.38, 0.02), (1.5, 0.14), (1.5, 4.18), (1.38, 4.3), (-1.2, 4.2), (-1.50, 4.0), (-1.62, 3.68)]
        xs = [13.0, 12.9, 12.6] + linspace(11.5, -11.5, 9) + [-12.6, -12.9, -13.0]
        k = {13.0: 0.90, -13.0: 0.90, 12.9: 0.96, -12.9: 0.96}
        S = [[(x, 0.0 + u * k.get(x, 1.0), 2.15 + (h - 2.15) * k.get(x, 1.0)) for u, h in pr] for x in xs]
        with v.part(b=0.5):
            for r0, r1 in zip(S, S[1:]):
                for i in range(len(pr)):
                    j = (i + 1) % len(pr)
                    m = (Vector(r0[i]) + Vector(r0[j]) + Vector(r1[i]) + Vector(r1[j])) / 4 - Vector(((r0[0][0] + r1[0][0]) / 2, 0, 2.15))
                    v.face([r0[i], r0[j], r1[j], r1[i]], M("wood"), smooth=True, out=m, wear=0.5 if i in (0, 1, 3, 5, 7, 8) else 0.08)
            for r0, sg in ((S[0], 1), (S[-1], -1)):
                v.face(r0, M("wood"), out=(sg, 0, 0), wear=0.4)
    fk.grained(v, n0, 0, (-13.0, 11.98, 0.0), (13.0, 15.1, 4.3), "raw", "raw", "raw", "raw", 6.0)
    c.box(25.6, 6.4, 4.0, (0, 15.0 + 3.2, 0), base=True)
    with v.at(7.4, 13.55, 4.262, rx=2.2), v.at(rz=-90):
        fk.patch(v, M("bits"), atlas.BITS["broom"], 2.55, 9.1, 0.025, 2, 6, bend=lambda x, y: 0.06 * kit.smooth(3.6, 4.55, y) ** 2)
    n = 26
    x0, y0, x1, y1 = atlas.FOOD["bristle"]
    for i in range(n):
        x = lerp(-12.3, 12.3, i / (n - 1))
        for j in range(3):
            z = 0.75 + j * 1.35
            e = Vector((x * 1.03 + v.rng.uniform(-0.3, 0.3), 22.0 - v.rng.uniform(0, 0.5), max(0.35, z * 0.86 + v.rng.uniform(-0.25, 0.2))))
            s = Vector((x, 15.0, z))
            m = (s + e) / 2 + Vector((0, 0, 0.1))
            L = (e - s).length
            n0 = len(v.F)
            v.tube([s, m, e, e + (e - m).normalized() * 0.10], 0.5, 7, M("food"), radii=[0.42, 0.56, 0.72, 0.58], uvrand=False, caps=False)
            o = v.rng.uniform(0, x1 - x0 - 330)
            for f in range(n0, len(v.F)):
                v.FU[f] = tuple(atlas.uv(x0 + o + 320 * a_ / (kit.TAU * 0.5), lerp(y1 - 3, y0 + 3, min(1.0, b_ / L))) for a_, b_ in v.FU[f])
            u = e + (e - m).normalized() * 0.10
            r = (e - m).normalized()
            X = r.cross(UP).normalized()
            Z = X.cross(r)
            P = [u + (X * math.cos(kit.TAU * k / 7) + Z * math.sin(kit.TAU * k / 7)) * 0.58 for k in range(7)]
            tx, ty = atlas.FOOD["tips"][0] + v.rng.uniform(62, 98), atlas.FOOD["tips"][1] + v.rng.uniform(62, 98)
            v.face(P, M("food"), [atlas.uv(tx + 58 * math.cos(kit.TAU * k / 7), ty + 58 * math.sin(kit.TAU * k / 7)) for k in range(7)], out=r)


def BUILD(sid):
    p = fk.Piece(sid, seed=590 + IDS.index(sid))
    (dustpan if sid == "dustpan" else broom)(p)
    return p
