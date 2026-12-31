"""Dustpan, a quarter pipe by nature, and the broom that lies next to it."""
import math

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
    v.shell(lambda a, b: fn(b, a), across(4, 11), us, 0.24, M("cover"), wear=0.8)
    c.shell(lambda a, b: fn(b, a), across(3, 9), us, 0.3, M("cover"))
    f = fk.Fr((0, y0, 0.12), (0, 1, 0), UP)
    fk.wedge(c, f, 6.95, 0.12, 0.9)
    # foot that fills the space below
    y1 = ln.end[1] + y0
    for g in (v, c):
        with g.part():
            q = [(y, ln.at_y(y - y0)[1] + 0.12 - 0.26) for y in linspace(-7.5, 0.6, 8)]
            for sg in (-1, 1):
                for (a, za), (b, zb) in zip(q, q[1:]):
                    g.face([(sg * 6.3, a, 0), (sg * 6.3, b, 0), (sg * 6.3, b, zb), (sg * 6.3, a, za)], M("cover"), out=(sg, 0, 0))
            for (a, za), (b, zb) in zip(q, q[1:]):
                g.face([(-6.3, a, za), (6.3, a, za), (6.3, b, zb), (-6.3, b, zb)], M("cover"), out=(0, 0, 1))
                g.face([(-6.3, a, 0), (6.3, a, 0), (6.3, b, 0), (-6.3, b, 0)], M("cover"), out=(0, 0, -1))
            for (a, za), sg in ((q[0], -1), (q[-1], 1)):
                g.face([(-6.3, a, 0), (6.3, a, 0), (6.3, a, za), (-6.3, a, za)], M("cover"), out=(0, sg, 0))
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
                                     for q in [kit.TAU * (k + 0.5) / 12 for k in range(12)]], M("cover"), wear=0.4)
    fk.check_foot("dustpan", ln)
    print("PAN lip at y %.2f, z %.2f" % (y1, ln.end[2] + 0.12))


def broom(p):
    v, c = p.v, p.c
    # handle: lies on the floor at its end, on its head at the other
    a, b = Vector((0, -22.0, 0.86)), Vector((0, 12.4, 2.3))
    v.tube([a.lerp(b, k) for k in linspace(0, 1, 13)], 0.85, 16, M("wood"))
    c.tube([a, b], 0.86, 12)
    # head: a block with rounded back, bristles lie forward
    for g in (v, c):
        with g.at(0, 13.6, 0):
            pr = [(-1.6, 0.4), (-1.3, 0.1), (1.5, 0.0), (1.5, 4.3), (-1.3, 4.2), (-1.6, 3.9)]
            g.sweep([(q, r) for q, r in pr], [(x, 0, 0) for x in linspace(13.0, -13.0, 9)], M("wood"), wear=0.5)
    c.box(25.6, 6.4, 4.0, (0, 15.0 + 3.2, 0), base=True)
    n = 26
    for i in range(n):
        x = lerp(-12.3, 12.3, i / (n - 1))
        for j in range(3):
            z = 0.75 + j * 1.35
            e = Vector((x * 1.03 + v.rng.uniform(-0.3, 0.3), 22.0 - v.rng.uniform(0, 0.5), max(0.35, z * 0.86 + v.rng.uniform(-0.25, 0.2))))
            v.tube([(x, 15.0, z), (Vector((x, 15.0, z)) + e) / 2 + Vector((0, 0, 0.1)), e], 0.5, 6, M("black"), radii=[0.42, 0.5, 0.56])


def BUILD(sid):
    p = fk.Piece(sid, seed=590 + IDS.index(sid))
    (dustpan if sid == "dustpan" else broom)(p)
    return p
