"""Town water tower: riveted tank on four braced legs, 24 m, dry since the town decided to be called Nowhere."""
import math

import kit
import parts
from kit import Vector, cuts, lerp, linspace, rad

IDS = ["water_tower"]
SHOTS = {"water_tower": dict(views=[(16, 2.5, 50, (0, 0, 12.0), 36), (-158, 16, 24, (0, 0, 18.6), 38)], cars=[(5.6, 4.6, 0, 52)])}
R, ZB, ZT = 4.0, 15.9, 21.3           # tank radius, foot and top of the cylinder
HB, HT, ZL = 4.1, 2.95, 15.5         # half spread of the legs at the ground and at the top, height of the legs
N = 72


def leg(z, sx, sy):
    k = lerp(HB, HT, z / ZL)
    return Vector((sx * k, sy * k, z))


def BUILD(_):
    s = kit.Structure("water_tower", seed=71, reach=2.6, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    cor = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    lev = [0.35, 5.3, 10.3, 15.2]
    for sx, sy in cor:
        parts.footing(vc, sx * HB, sy * HB, 1.25, 1.25, 0.32)
        with v.at(sx * HB, sy * HB, 0.32):
            v.box(0.62, 0.62, 0.035, (0, 0, 0), "metal_rust", base=True, c=0.006)
            for a in (-1, 1):
                for b in (-1, 1):
                    v.cyl(0.03, 0.09, (a * 0.24, b * 0.24, 0.03), 6, "metal_dark_rust")
        d = (sx, sy, 0)
        for a, b in zip([0.33, 5.3, 10.3], [5.3, 10.3, ZL]):
            v.ibeam(leg(a, sx, sy), leg(b, sx, sy), 0.32, 0.34, 0.022, 0.028, "metal_rust", up=d, step=5.2)
        for z in lev[1:3]:              # splice plates
            p = leg(z, sx, sy)
            q = (leg(z + 1, sx, sy) - p).normalized()
            for k in (1, -1):
                off = Vector((sx, sy, 0)).normalized() * 0.185 * k
                v.bar(p - q * 0.45 + off, p + q * 0.45 + off, 0.3, 0.02, "metal_dark_rust", up=d)
                for i in range(4):
                    for w in (-1, 1):
                        side = q.cross(Vector(d)).normalized() * 0.1 * w
                        v.rivet(p + q * (-0.33 + i * 0.22) + off * 1.06 + side, off, 0.024, 0.016)
        c.bar(leg(-0.2, sx, sy), leg(ZL, sx, sy), 0.34, 0.34, up=d)
    for f in range(4):
        a, b = cor[f], cor[(f + 1) % 4]
        nrm = Vector((a[0] + b[0], a[1] + b[1], 0)).normalized()
        for z in lev[1:]:
            p, q = leg(z, *a), leg(z, *b)
            v.channel(p, q, 0.09, 0.24, 0.014, "metal_rust", step=4)
            v.channel(p, q, 0.09, 0.24, 0.014, "metal_rust", flip=True, step=4)
            c.bar(p, q, 0.2, 0.24)
        for k, (z0, z1) in enumerate(zip(lev, lev[1:])):
            for m, (u, w) in enumerate(((a, b), (b, a))):
                p, q = leg(z0 + 0.12, *u) + nrm * 0.03 * (1 if m else -1), leg(z1 - 0.18, *w) + nrm * 0.03 * (1 if m else -1)
                if (f, k, m) == (0, 0, 1):          # snapped: the lower half hangs
                    mid = p.lerp(q, 0.46)
                    v.rod(q, mid + Vector((0, 0, 0.1)), 0.03, 6, "metal_dark_rust")
                    v.tube([p, p.lerp(q, 0.12), p.lerp(q, 0.25) + nrm * 0.35 - Vector((0, 0, 0.45)), p.lerp(q, 0.34) + nrm * 0.8 - Vector((0, 0, 1.3))], 0.03, 6, "metal_dark_rust")
                    continue
                v.rod(p, q, 0.03, 6, "metal_dark_rust", caps=False)
                t = p.lerp(q, 0.3)
                dd = (q - p).normalized()
                v.tube([t - dd * 0.26, t - dd * 0.2, t + dd * 0.2, t + dd * 0.26], 0.05, 6, "metal_rust", radii=[0.03, 0.055, 0.055, 0.03])
            mid = (leg((z0 + z1) / 2, *a) + leg((z0 + z1) / 2, *b)) / 2
            if (f, k) != (0, 0):
                with v.facing(mid, (nrm.x, nrm.y)):
                    v.cyl(0.14, 0.02, (0, -0.01, 0), 10, "metal_rust", axis=(0, 1, 0))
        # gussets where the rods meet the legs
        for z in lev[1:]:
            for u in (a, b):
                with v.facing(leg(z - 0.12, *u) - (leg(z, *a) + leg(z, *b)) * 0.035, (nrm.x, nrm.y)):
                    v.box(0.42, 0.016, 0.46, (0, 0, 0), "metal_dark_rust")

    # ---------- tank
    bottom = [(0.36 + (R - 0.36) * math.sin(rad(a)), ZB - 1.55 * math.cos(rad(a))) for a in linspace(0, 90, 9)]
    zs = linspace(ZB, ZT, 5)
    v.lathe(bottom, 36, "metal_rust", smooth=True)
    v.lathe([(R, z) for z in zs], N, "metal_white_rust", smooth=True)
    rim = [(R, ZT), (R + 0.2, ZT + 0.02), (R + 0.22, ZT + 0.09)]
    v.lathe(rim, N, "metal_dark_rust", smooth=False, wear=0.8)
    cone = [(R + 0.22, ZT + 0.09), (3.2, ZT + 0.58), (2.1, ZT + 1.22), (1.0, ZT + 1.86), (0.42, ZT + 2.14)]
    v.lathe(cone, N, "metal_white_rust", smooth=True)
    v.lathe([(0.42, ZT + 2.14), (0.42, ZT + 2.36), (0.62, ZT + 2.36), (0.05, ZT + 2.62), (0.045, ZT + 2.8)], 14, "metal_dark_rust", smooth=False, wear=0.6)
    v.ball(0.09, (0, 0, ZT + 2.84), 8, 6, "metal_yellow_rust")
    ring = [(0.36, ZB - 1.55)] + bottom[1:] + [(R, ZT)] + rim[1:] + cone[1:] + [(0.05, ZT + 2.6)]
    with c.part():
        c.lathe(ring, N, smooth=True)
        c.face([(0.36 * math.cos(kit.TAU * i / N), 0.36 * math.sin(kit.TAU * i / N), ZB - 1.55) for i in reversed(range(N))])
        c.face([(0.05 * math.cos(kit.TAU * i / N), 0.05 * math.sin(kit.TAU * i / N), ZT + 2.6) for i in range(N)])
    # laps and rivets
    for z in zs[:-1]:
        v.lathe([(R + 0.002, z - 0.07), (R + 0.014, z - 0.06), (R + 0.014, z + 0.06), (R + 0.002, z + 0.07)], N, "metal_white_rust", smooth=True, wear=[0.8, 0.1, 0.8])
        if z > ZB:
            for i in range(N):
                a = kit.TAU * (i + 0.5) / N
                v.rivet((math.cos(a) * (R + 0.013), math.sin(a) * (R + 0.013), z), (math.cos(a), math.sin(a), 0), 0.024, 0.014, "metal_white_rust")
    for k, (z0, z1) in enumerate(zip(zs, zs[1:])):
        for i in range(8):
            a = kit.TAU * (i + 0.5 * (k % 2)) / 8 + 0.19
            ca, sa = math.cos(a), math.sin(a)
            with v.facing((ca * R, sa * R, 0), (ca, sa)):
                v.box(0.13, 0.014, z1 - z0 - 0.14, (0, 0.005, (z0 + z1) / 2), "metal_white_rust", faces="xXY", wear=1.0)
                for j in range(5):
                    v.rivet((0.0, 0.012, lerp(z0 + 0.2, z1 - 0.2, j / 4)), (0, 1, 0), 0.024, 0.014, "metal_white_rust")
    for a, z, w, h, m in ((2.2, 17.6, 0.9, 0.7, "metal_dark_rust"), (4.2, 19.2, 0.8, 1.0, "metal_rust"), (5.6, 16.7, 1.1, 0.6, "metal_grey")):    # patches
        with v.facing((math.cos(a) * R, math.sin(a) * R, z), (math.cos(a), math.sin(a))):
            v.box(w, 0.02, h, (0, 0.012 - w * w / 8 / R * 0.3, 0), m, c=0.006)
            for x in (-1, 1):
                for zz in (-1, 0, 1):
                    v.rivet((x * (w / 2 - 0.06), 0.02, zz * (h / 2 - 0.07)), (0, 1, 0), 0.03, 0.018)
    # name, front and back
    Wd = 8.0
    H = Wd * 330 / 1024
    for a0 in (0.0, math.pi):
        half = Wd / 2 / (R + 0.017)
        n = 24
        with v.part():
            for i in range(n):
                u0, u1 = i / n, (i + 1) / n
                q = []
                for u, w in ((u0, 0), (u1, 0), (u1, 1), (u0, 1)):
                    a = a0 + lerp(half, -half, u)
                    q.append((math.sin(a) * (R + 0.017), math.cos(a) * (R + 0.017), 17.45 + H * w))
                v.face(q, "sign_tower", [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], out=(math.sin(a), math.cos(a), 0), smooth=True)
    # ---------- walkway
    zw = ZB - 0.32
    ri, ro = R + 0.03, R + 1.05
    n = 24
    for i in range(n):
        a, b = kit.TAU * i / n, kit.TAU * (i + 1) / n
        if i in (17,):
            continue
        dz = -0.05 if i == 16 else 0.0
        q = [(ri * math.cos(a), ri * math.sin(a)), (ro * math.cos(a), ro * math.sin(a)), (ro * math.cos(b), ro * math.sin(b)), (ri * math.cos(b), ri * math.sin(b))]
        with v.part():
            v.face([(x, y, zw + dz) for x, y in q], "metal_grate", grain=(math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
            v.face([(x, y, zw - 0.04 + dz) for x, y in reversed(q)], "metal_grate")
            v.face([(*q[1], zw - 0.12), (*q[2], zw - 0.12), (*q[2], zw + 0.03), (*q[1], zw + 0.03)], "metal_rust", out=(math.cos(a), math.sin(a), 0), wear=0.8)
            e = [(x * (1 - 0.012 / ro), y * (1 - 0.012 / ro)) for x, y in q[1:3]]
            v.face([(*e[0], zw - 0.12), (*e[1], zw - 0.12), (*e[1], zw + 0.03), (*e[0], zw + 0.03)], "metal_rust", out=(-math.cos(a), -math.sin(a), 0), wear=0.4)
            v.face([(*q[1], zw + 0.03), (*q[2], zw + 0.03), (*e[1], zw + 0.03), (*e[0], zw + 0.03)], "metal_rust", out=(0, 0, 1), wear=1.0)
            v.face([(*q[0], zw - 0.04 + dz), (*q[3], zw - 0.04 + dz), (*q[3], zw + dz), (*q[0], zw + dz)], "metal_rust", out=(-math.cos(a), -math.sin(a), 0), wear=0.8)
            for on, (p, r) in ((i == 18, (q[0], q[1])), (i == 16, (q[3], q[2]))):
                if on:
                    v.face([(*p, zw - 0.04 + dz), (*r, zw - 0.04 + dz), (*r, zw + dz), (*p, zw + dz)], "metal_rust", wear=0.8, out=(math.sin(a), -math.cos(a), 0) if p == q[0] else (-math.sin(a), math.cos(a), 0))
        with c.part():
            for w, zz in ((q, zw), (list(reversed(q)), zw - 0.12)):
                c.face([(x, y, zz) for x, y in w])
            for k in range(4):
                p, r = q[k], q[(k + 1) % 4]
                c.face([(*p, zw - 0.12), (*r, zw - 0.12), (*r, zw), (*p, zw)])
    for i in range(12):
        a = kit.TAU * i / 12
        ca, sa = math.cos(a), math.sin(a)
        v.bar((ca * (R - 0.3), sa * (R - 0.3), zw - 0.09), (ca * ro, sa * ro, zw - 0.09), 0.07, 0.12, "metal_rust")
        v.bar((ca * 2.95, sa * 2.95, ZB - 1.55 * math.sqrt(1 - ((2.95 - 0.36) / (R - 0.36)) ** 2)), (ca * (ro - 0.12), sa * (ro - 0.12), zw - 0.12), 0.06, 0.06, "metal_rust")
    miss = (16, 17)
    for i in range(n):
        a, b = kit.TAU * i / n, kit.TAU * (i + 1) / n
        p, q = Vector((ro * math.cos(a), ro * math.sin(a), zw)), Vector((ro * math.cos(b), ro * math.sin(b), zw))
        lean = Vector((math.cos(a), math.sin(a), 0)) * (0.25 if i in (15, 18) else 0)
        v.rod(p, p + Vector((0, 0, 1.05)) + lean, 0.022, 5, "metal_dark_rust")
        if i in miss:
            continue
        for h in (0.55, 1.05):
            v.rod(p + Vector((0, 0, h)) + lean * h, q + Vector((0, 0, h)), 0.018, 5, "metal_dark_rust", caps=False)
    v.tube([(ro * math.cos(kit.TAU * 16 / n), ro * math.sin(kit.TAU * 16 / n), zw + 1.05), (ro * 1.02 * math.cos(kit.TAU * 16.4 / n), ro * 1.02 * math.sin(kit.TAU * 16.4 / n), zw + 0.7),
            (ro * 1.05 * math.cos(kit.TAU * 16.6 / n), ro * 1.05 * math.sin(kit.TAU * 16.6 / n), zw - 0.4)], 0.018, 5, "metal_dark_rust")
    # ---------- ladder up a leg, over the walkway and up the tank
    p, q = leg(0.3, 1, -1), leg(ZL, 1, -1)
    o = Vector((1, -1, 0)).normalized() * 0.34
    parts.ladder(v, p + o, q + o + Vector((0.55, -0.55, 0.4)) * 0.4, 0.42, (0.7, -0.7, 0), 0.36, gone=(9, 10, 23), fix=(0.2, 0.52), pole=True)
    a = rad(-38)
    parts.ladder(v, (math.cos(a) * (R + 0.16), math.sin(a) * (R + 0.16), zw), (math.cos(a) * (R + 0.16), math.sin(a) * (R + 0.16), ZT + 0.7), 0.42, (math.cos(a), math.sin(a), 0), 0.36, gone=(4,), fix=(0.17, 0.17), every=2.1)
    # ---------- riser
    v.lathe([(0.3, z) for z in cuts(0, ZB - 1.55, 2.6)], 14, "metal_rust")
    for z in (4.0, 8.0, 12.0):
        v.lathe([(0.3, z), (0.39, z), (0.39, z + 0.1), (0.3, z + 0.1)], 14, "metal_dark_rust", smooth=False, wear=0.7)
    c.cyl(0.32, ZB - 1.5, (0, 0, -0.2), 12)
    vc.box(1.5, 1.5, 0.35, (0, 0, -0.1), "concrete_dirty", base=True, c=0.04, step=0.8)
    with v.at(0.0, 0.3, 1.0):
        v.cyl(0.16, 0.34, (0, 0, 0), 10, "metal_rust", axis=(0, 1, 0), c=0.02)
        v.rod((0, 0.14, 0), (0, 0.44, 0), 0.022, 6, "metal_dark_rust")
        v.torus(0.24, 0.022, (0, 0.42, 0), 14, 5, "metal_red", axis=(0, 1, 0))
        for i in range(3):
            aa = kit.TAU * i / 3
            v.rod((0, 0.42, 0), (0.24 * math.cos(aa), 0.42, 0.24 * math.sin(aa)), 0.014, 4, "metal_red")
    for i in range(14):     # leaks
        a = rng.uniform(0, 6.28)
        v.stain((R * math.cos(a), R * math.sin(a), rng.uniform(16, 18)), (0.35, 0.35, 1.3), rng.uniform(0.2, 0.5))
    v.stain((0, 0, 0.2), (1.3, 1.3, 0.6), 0.4)
    return s
