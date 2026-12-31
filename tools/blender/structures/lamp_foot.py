"""Foot of the floor lamp. Its rim throws a car into the air from every side; the pole goes up into the dark, and that is where the light comes
from. The switch one treads on lies beside it: node "switch", pushed in by 0.26 it is flush."""
import math

import a51
import kit
import under as u
from kit import Vector, clamp, lerp, rad
from wall_socket import ridge, soft

IDS = ["lamp_foot"]
R0, SKIRT, ANG, SLOPE = 10.0, 9.0, 34.0, 1.45           # outer radius, radius of the skirt, slope at its lip, length of the straight piece
POLE, TOP = 0.95, 78.0
SW = Vector((16.2, -5.4, 0.0))                          # the switch
SR, SH, BR, PRESS = 4.0, 0.44, 1.35, 0.26               # its radius and height, radius of the button, how far that goes in
PAINT, BRASS = "floor_mint", "under_brass"
N = 48


def skirt(dip=True):
    """(radius, height) from the floor up to the lip."""
    L = a51.curve([("a", SKIRT, ANG), ("l", SLOPE)], deg=3.4, step=1.45)
    if dip:
        L = a51.dipped(L)
    return [(R0 - p[0], p[1]) for p in L]


def spun(g, prof, n, mat, wear=0.0, dirt=1.0, off=(0.0, 0.0), shade=None):
    """Turned thing, its paint laid on from above: no seams between the rings."""
    A = [math.tau * (i + 0.5) / n for i in range(n)]
    w = wear if isinstance(wear, (list, tuple)) else [wear] * len(prof)
    with g.part():
        for (r0, z0, w0), (r1, z1, w1) in zip([(*p, x) for p, x in zip(prof, w)], [(*p, x) for p, x in zip(prof, w)][1:]):
            for i in range(n):
                a, b = A[i], A[(i + 1) % n]
                P = [(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(b), r0 * math.sin(b), z0), (r1 * math.cos(b), r1 * math.sin(b), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)]
                h = (a + b) / 2 if b > a else a + math.pi / n
                m = Vector((math.cos(h), math.sin(h), 0)) * (z1 - z0) + Vector((0, 0, r0 - r1))
                k = 4 if r1 > 1e-6 else 3
                P = P[:k]
                g.face(P, mat, [(p[0] + off[0], p[1] + p[2] * 0.6 + off[1]) for p in P], out=m, smooth=True, wear=[w0, w0, w1, w1][:k], dirt=dirt)


def foot(s):
    g, c = s.v, s.c
    S = skirt()
    rl, zl = S[-1]
    plate = [(rl - 0.16, zl + 0.02), (rl - 0.62, zl - 0.02), (rl - 0.70, zl - 0.09), (rl - 0.80, zl - 0.02), (2.12, zl + 0.05)]
    prof = S + plate
    spun(g, prof, N, PAINT, wear=[0.9 if p[1] < 0.05 else 0.05 for p in S[:-1]] + [1.0, 0.8, 0.1, 0.3, 0.1, 0.0])
    # collar and pole
    z = zl
    g.lathe([(2.12, z + 0.02), (2.12, z + 0.30), (1.95, z + 0.45), (1.62, z + 0.52), (1.50, z + 0.70), (1.55, z + 0.95), (1.30, z + 1.45), (1.12, z + 2.3), (1.16, z + 2.42), (POLE, z + 2.5)], 16, BRASS, wear=0.4)
    zs = [z + 2.5, 14.0, 26.0, 26.05, 27.4, 27.45, 40.0, 58.0, TOP]
    rs = [POLE, POLE, POLE, 1.2, 1.2, POLE, POLE, POLE, POLE]
    g.lathe(list(zip(rs, zs))[:3], 14, "floor_steel", dirt=1.0)
    g.lathe(list(zip(rs, zs))[2:6], 14, BRASS, wear=0.5)
    g.lathe(list(zip(rs, zs))[5:], 14, "floor_steel")
    s.v.stain((0, 0, 92.0), (30.0, 30.0, 34.0), 1.0)                    # it gets dark up there
    for a in (40, 160, 280):
        x, y = 2.9 * math.cos(rad(a)), 2.9 * math.sin(rad(a))
        u.screw(g, (x, y, zl + 0.03), (0, 0, 1), 0.30, seg=6)
    with c.at(rz=180.0 / N):
        c.lathe([(R0 + 0.3, -0.35)] + S + [(2.2, zl + 0.03)], N, caps=True)
    c.lathe([(2.0, zl - 0.4), (1.9, zl + 0.3), (1.2, zl + 1.6), (1.05, zl + 2.6), (1.05, TOP)], 10, caps=True)


def tag(s):
    """What it may be fed with hangs on it."""
    g = s.v
    z = 13.4
    g.torus(POLE + 0.10, 0.10, (0, 0, z), 14, 5, "under_cord")
    with g.at(0.35, -1.62, 9.6, rx=-4.0, rz=-9.0):
        g.box(5.4, 0.07, 3.375, (0, 0, 0), "room_paper", c=0.0)
        for sg in (-1, 1):
            u.label(g, "watts", 5.4, (0, sg * 0.035, 0), (0, sg, 0), lift=0.015)
            u.flex(g, [(sg * 0.10, 0, 1.45), (sg * 0.22, 0.1, 2.3), (sg * 0.55 - 0.3, 0.72, z - 9.7)], 0.05, "under_cord", 4, 2)


def switch(s):
    g, c = s.v, s.c
    prof = [(SR + 0.12, -0.03)] + [(SR - 2.45 * t, SH * (1 - math.cos(math.pi * t)) / 2) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)] + [(BR + 0.10, SH + 0.01)]
    with g.at(SW.x, SW.y, 0.0):
        spun(g, prof, 24, "floor_black", wear=[0.4, 0.4, 0, 0, 0, 0.3, 0.8, 0.8])
        g.lathe([(BR + 0.10, SH + 0.01), (BR + 0.10, SH - 0.34)], 24, "floor_black", dirt=0.4)
        g.lathe([(BR + 0.12, SH - 0.32), (0.02, SH - 0.32)], 12, "room_black", dirt=0.3)
        for a in (100, 280):
            u.screw(g, (2.2 * math.cos(rad(a)), 2.2 * math.sin(rad(a)), 0.36), (0.2 * math.cos(rad(a)), 0.2 * math.sin(rad(a)), 1), 0.2, seg=6)
    with c.at(SW.x, SW.y, 0.0):
        c.lathe([(SR + 0.3, -0.3)] + prof[:-1] + [(BR + 0.05, SH - 0.02)], 24, caps=True)
    b = s.node("switch", SW)
    bc = kit.Geo("switch_col", col=True)
    s.extra.append((bc, SW))
    for t, n in ((b, 18), (bc, 12)):
        with t.at(SW.x, SW.y, 0.0):
            q = [(BR, SH - 0.30), (BR, SH + 0.02), (BR - 0.12, SH + 0.11), (BR - 0.42, SH + 0.19), (BR - 0.85, SH + PRESS), (0.0, SH + PRESS + 0.03)]
            if t is bc:
                t.lathe([(BR, SH - 0.30), (BR, SH + 0.0), (BR - 0.45, SH + 0.17), (BR - 0.95, SH + PRESS), (0.05, SH + PRESS)], n, caps=True)
            else:
                spun(t, q, n, "floor_red", wear=[0, 0.3, 0.9, 0.5, 0.1, 0.1], off=(SW.x, SW.y))
    u.label(g, "sunrise", 7.4, (SW.x - 0.4, SW.y - 6.3, 0.0), (0, 0, 1), up=(0, 1, 0), roll=4.0, lift=0.03)


def lie(x, y, z=0.2):
    return Vector((x, y, z))


def flex(s):
    g = s.v
    d = SW.normalized()
    a = math.atan2(SW.y, SW.x)
    out = lambda r: Vector((r * math.cos(a), r * math.sin(a), 0.0))
    # a brass nose where it comes out of the foot
    r = R0 - 1.35
    z = a51.height_at([(R0 - p[0], p[1]) for p in skirt(False)], R0 - r)
    n = Vector((d.y, -d.x, 0))
    ring = lambda q, w, h, lift: [out(q) + n * (w * math.cos(rad(t))) + Vector((0, 0, lift + h * math.sin(rad(t)))) for t in (-10, 30, 60, 90, 120, 150, 190)]
    K = [ring(r - 1.7, 0.10, 0.02, z + 0.42), ring(r - 0.9, 0.42, 0.42, z + 0.10), ring(r, 0.50, 0.55, z - 0.02), ring(r + 0.55, 0.44, 0.48, z - 0.08)]
    with g.part():
        for p, q in zip(K, K[1:]):
            for i in range(6):
                f = [p[i], p[i + 1], q[i + 1], q[i]]
                m = sum(f, Vector()) / 4 - out(r)
                g.face(f, BRASS, out=(m.dot(n) * n.x, m.dot(n) * n.y, 0.5), smooth=True, wear=0.4)
        g.face(K[-1], "room_black", out=d)
    P = [out(r + 0.2) + Vector((0, 0, z + 0.14)), out(R0 + 0.6) + Vector((0, 0, 0.21)), lie(12.0, -5.3), lie(13.4, -5.8), lie(SW.x - SR + 0.5, SW.y - 0.05, 0.18)]
    g.tube(soft(P, 3), 0.2, 6, "under_cream", wear=0.0)
    end = Vector((24.6, -1.2, 0.0))                                     # through the floor: he has a drill as well
    Q = [lie(SW.x + SR - 0.5, SW.y + 0.1, 0.18), lie(20.6, -5.0), lie(22.6, -3.7), lie(23.9, -2.2, 0.32), end + Vector((-0.06, -0.10, 0.22)), end + Vector((0, 0, -0.35))]
    g.tube(soft(Q, 3), 0.2, 6, "under_cream", wear=0.0)
    with g.at(end.x, end.y, 0.0):
        g.lathe([(0.78, 0.0), (0.66, 0.10), (0.44, 0.10), (0.36, 0.02)], 12, BRASS, wear=0.5)
        g.face([(0.40 * math.cos(math.tau * i / 10), 0.40 * math.sin(math.tau * i / 10), 0.012) for i in range(10)], "room_black", out=(0, 0, 1))
    ridge(s.c, soft([P[1] + d * 0.4] + P[2:4] + [lie(SW.x - SR + 0.9, SW.y)], 2))
    ridge(s.c, soft([lie(SW.x + SR - 0.9, SW.y)] + Q[1:4], 2))


def moth(s, x, y, rz):
    """It got there in the end."""
    g = s.v
    with g.at(x, y, 0.0, rz=rz):
        with g.at(0, 0, 0.30, rx=-90):
            g.lathe([(0.02, -1.15), (0.20, -0.95), (0.27, -0.45), (0.25, 0.05), (0.31, 0.35), (0.27, 0.66), (0.17, 0.78), (0.20, 0.95), (0.12, 1.12), (0.02, 1.16)], 7, "under_fleece", dirt=0.8)
        for sg in (-1, 1):
            fore = [(0.14, 0.62), (1.05, 1.28), (1.86, 1.36), (1.80, 0.86), (1.36, 0.18), (0.18, 0.02)]
            hind = [(0.16, 0.10), (1.10, 0.10), (1.34, -0.42), (0.98, -0.92), (0.46, -0.86), (0.16, -0.35)]
            for k, (w, m, z) in enumerate(((fore, "floor_canvas", 0.10), (hind, "under_fleece", 0.05))):
                h = lambda p: z + 0.10 * abs(p[0]) + (0.10 if sg > 0 else 0.0) * p[0] ** 2 * 0.3
                g.face([(sg * p[0], p[1], h(p)) for p in w], m, [(p[0], p[1]) for p in w], out=(0, 0, 1), dirt=0.85 - 0.2 * k)
            for p in ((0.98, 0.86), (1.5, 1.08)):
                g.face([(sg * (p[0] + 0.13 * math.cos(math.tau * i / 6)), p[1] + 0.13 * math.sin(math.tau * i / 6), 0.10 + 0.10 * p[0] + (0.03 * p[0] ** 2 if sg > 0 else 0) + 0.03) for i in range(6)], "room_black", out=(0, 0, 1))
            u.flex(g, [(sg * 0.07, 1.08, 0.36), (sg * 0.32, 1.42, 0.52), (sg * 0.62, 1.60, 0.42)], 0.025, "room_black", 3, 2)


def BUILD(i):
    s = u.Thing(i, 79)
    foot(s)
    tag(s)
    switch(s)
    flex(s)
    moth(s, -9.4, -7.6, 34.0)
    s.lamp((1.7, -2.2, 21.0), (-0.05, 0.08, -1.0), "spot")
    s.lamp((-1.8, -4.2, 11.5), None, "warm")
    r, z = skirt()[-1]
    for v in (15, 20, 32, 55):
        up, on = v * math.sin(rad(ANG)), v * math.cos(rad(ANG))
        t = (up + math.sqrt(up * up + 44 * z)) / 22
        print("RIDE lip %.2f high, radius %.2f; %d m/s: up to %.1f, lands %.0f m beyond the pole" % (z, r, v, z + up * up / 44, on * t - r))
    return s


def cars():
    L = [(R0 - r, z) for r, z in skirt(False)]
    return [(-3.6, -6.6, a51.height_at(L, 10 - math.hypot(3.6, 6.6)), -14, 22.0), (3.5, 5.5, 8.0, 10, 4.0), (SW.x + 1.0, SW.y - 9.0, 0.0, 6)]


SHOTS = {"lamp_foot": dict(shop=True, sun=(-150, 42), views=[(200, 14, 47, (5, -1, 5.5), 32), (152, 24, 30, (10, -4, 1.5), 32)], cars=cars)}
