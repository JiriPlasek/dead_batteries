"""Round concrete plinth for the seventeen metre cowboy, with the plaque nobody obeys."""
import math

import kit
import parts
from kit import TAU, fbm, lerp, linspace, rad

IDS = ["earl_plinth"]
SHOTS = {"earl_plinth": dict(views=[(24, 11, 13.5, (0.4, 0.2, 0.5), 36), (-150, 34, 15, (0, 0, 0.3), 36)], cars=[(5.6, 3.6, 0, 205)])}
R, H = 4.2, 1.2


def BUILD(_):
    s = kit.Structure("earl_plinth", seed=21, reach=2.2, rise=0.35)
    v, c, vc = s.v, s.c, s.vc
    N = 60
    bite = {-128: (0.55, 14), 71: (0.3, 8), 152: (0.35, 9)}         # where lumps are missing: depth, half angle

    def dam(a):
        d = 0.0
        for b, (k, w) in bite.items():
            q = abs((math.degrees(a) - b + 180) % 360 - 180) / w
            if q < 1:
                d = max(d, k * (1 - q ** 3) * (0.8 + 0.5 * fbm((math.cos(a) * 9, math.sin(a) * 9, b), 1.6, 3)))
        return d
    prof = [(4.2, -0.35), (4.2, 0.0), (4.2, 0.24), (4.14, 0.30), (3.98, 0.32), (3.95, 0.36), (3.90, 0.68), (3.86, 1.02), (3.83, 1.13), (3.76, H)]
    wear = [0, 0, 0, 1, 0.2, 0.3, 0, 0, 0.6, 1]

    def ring(a, k):
        r, z = prof[k]
        d = dam(a)
        if d and k >= 6:
            f = (k - 5) / 4
            r -= d * f * 0.9
            z -= d * 0.75 * (f ** 1.5)
        n = fbm((r * math.cos(a), r * math.sin(a), z), 1.3, 2) * 0.012
        if d and k >= 6:
            n += fbm((r * math.cos(a), r * math.sin(a), z), 5.0, 2) * 0.13
        return ((r + n) * math.cos(a), (r + n) * math.sin(a), z)
    A = linspace(0, TAU, N + 1)
    with v.part():
        for i in range(N):
            for k in range(len(prof) - 1):
                a, b = A[i], A[i + 1] if i < N - 1 else A[0]
                br = (dam(a) + dam(b)) > 0.05 and k >= 6
                u0, u1 = A[i] * R, A[i + 1] * R
                v.face([ring(a, k), ring(b, k), ring(b, k + 1), ring(a, k + 1)], "concrete",
                       [(u0, prof[k][1]), (u1, prof[k][1]), (u1, prof[k + 1][1]), (u0, prof[k + 1][1])],
                       wear=[wear[k], wear[k], wear[k + 1], wear[k + 1]] if not br else 0.85, smooth=not br, dirt=0.8 if br else 1.0)
        rim = [ring(a, len(prof) - 1) for a in A[:-1]]
        flat = [(p[0], p[1]) for p in rim]
        zz = {(round(p[0], 4), round(p[1], 4)): p[2] for p in rim}
        near = [((3.76 - dam(a) * 1.05 - 0.13) * math.cos(a), (3.76 - dam(a) * 1.05 - 0.13) * math.sin(a)) for a in A[:-1] if dam(a) > 0.02]
        v.region(flat, (), "concrete", 0.8, height=lambda x, y: zz.get((round(x, 4), round(y, 4)), H), extra=near)
    # collision: a closed frustum with the same outline as the undamaged concrete
    with c.part():
        n = 40
        pr = [(4.2, -0.35), (4.2, 0.27), (3.95, 0.34), (3.76, H)]
        c.lathe(pr, n)          # sides
        for k, o in ((0, -1), (-1, 1)):
            c.face([(pr[k][0] * math.cos(rad(360 * i / n)), pr[k][0] * math.sin(rad(360 * i / n)), pr[k][1]) for i in range(n)], out=(0, 0, o))
    # form marks: construction joint and two lifting eyes
    for a in (20, 200):
        v.torus(0.09, 0.016, (3.3 * math.cos(rad(a)), 3.3 * math.sin(rad(a)), H + 0.02), 9, 5, "metal_rust", axis=(math.sin(rad(a)), -math.cos(rad(a)), 0.3), a0=0, a1=200)
    # what is left of the boots: base plates, bolts, one of them torn
    for x, r, gone in ((-1.15, 5, ()), (1.15, -7, (2, 3))):
        with v.at(x, 0.15, H, rz=r):
            v.plate(kit.rrect(-0.62, -1.25, 0.62, 1.25, 0.2, 3), 0.03, "metal_rust", c=0.008)
            v.plate(kit.rrect(-0.46, -1.0, 0.46, 1.05, 0.3, 4), 0.035, "metal_dark_rust", c=0.01, z=0.028)
            for i, (a, b) in enumerate(((-0.5, -1.1), (0.5, -1.1), (-0.5, 1.1), (0.5, 1.1), (-0.52, 0), (0.52, 0))):
                if i in gone:
                    continue
                v.rod((a, b, 0.0), (a, b, 0.13), 0.022, 6, "metal_rust")
                v.bolt((a, b, 0.03), r=0.05, h=0.045)
    for a0, a1, sd in ((-128, 30, 3), (71, 260, 5), (152, 310, 8), (71, 5, 11)):
        p = (3.45 * math.cos(rad(a0)), 3.45 * math.sin(rad(a0)), H)
        q = (lerp(p[0], 2.6 * math.cos(rad(a1)), 0.75), lerp(p[1], 2.6 * math.sin(rad(a1)), 0.75), H)
        parts.crack(v, parts.crack_line(p, q, 0.13, 12, sd), w=0.035)
    # plaque on a sloped block
    with v.at(0, 3.72, 0.2):
        v.box(1.75, 0.62, 0.86, (0, 0.05, 0), "concrete", base=True, c=0.03, step=0.6)
        with v.at(0, 0.365, 0.12, rx=0):
            v.box(1.5, 0.03, 0.75, (0, 0.012, 0.345), "metal_dark_rust", c=0.006)
            v.sign("earl_plaque", 1.46, 0.73, 0.0285, -0.02, nx=2)
    c.box(1.75, 0.62, 0.86, (0, 3.77, 0.2), base=True)
    # offerings, in spite of the plaque
    with v.at(1.35, 4.12, 0.3):
        v.lathe([(0.10, 0), (0.17, 0.0), (0.145, 0.07), (0.135, 0.07), (0.11, 0.02), (0.004, 0.02)], 12, "steel")
        v.chunk(0.06, (0.01, 0, 0.05), "fabric", seed=3)
    for i, (x, y) in enumerate(((1.75, 4.0), (1.9, 3.86), (-1.5, 4.05), (-1.68, 3.92))):
        parts.can(v, x, y, 0.315, 0.035, 0.12, ("metal_red", "metal_blue", "steel", "metal_yellow_rust")[i], 7, tip=i == 1)
    bx = [(4.35 * math.cos(rad(b)) - 0.5, 4.35 * math.sin(rad(b)) - 0.5, 4.35 * math.cos(rad(b)) + 0.5, 4.35 * math.sin(rad(b)) + 0.5) for b in bite]
    parts.rubble(v, bx, (0.07, 0.24), 20, ("concrete",), 4)
    return s
