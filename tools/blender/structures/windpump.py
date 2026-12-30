"""Farm windpump, 18 m. The fan is a separate node "fan" with its origin on the axle; it turns about the axis that points to
the front (Blender +Y, Godot -Z)."""
import math

import kit
import parts
from kit import Vector, cuts, lerp, linspace, rad

IDS = ["windpump"]
SHOTS = {"windpump": dict(views=[(34, 1.0, 40, (0.2, 0, 9.4), 37), (-52, 6, 11.5, (0, -0.4, 16.2), 40)], cars=[(-3.6, 1.6, 0, 20)])}
HB, HT, ZT = 1.75, 0.2, 15.5
HUB = (0.0, 0.62, 16.35)


def leg(z, sx, sy):
    k = lerp(HB, HT, z / ZT)
    return Vector((sx * k, sy * k, z))


def BUILD(_):
    s = kit.Structure("windpump", seed=81, reach=1.6, rise=0.4)
    v, c, vc = s.v, s.c, s.vc
    cor = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    lev = [0.3, 2.9, 5.3, 7.5, 9.5, 11.3, 12.9, 14.3]
    for sx, sy in cor:
        parts.footing(vc, sx * HB, sy * HB, 0.55, 0.55, 0.16)
        v.angle(leg(0.05, sx, sy), leg(ZT, sx, sy), 0.09, 0.012, "metal_grey", up=(-sx, -sy, 0), step=3.2)
        c.bar(leg(-0.2, sx, sy), leg(ZT, sx, sy), 0.12, 0.12)
    for f in range(4):
        a, b = cor[f], cor[(f + 1) % 4]
        nrm = Vector((a[0] + b[0], a[1] + b[1], 0)).normalized()
        for k, z in enumerate(lev[1:]):
            if (f, k) == (1, 1):
                v.bar(leg(z, *a), leg(z - 0.9, *b) + nrm * 0.3, 0.05, 0.05, "metal_grey")         # came loose at one end
                continue
            v.angle(leg(z, *a), leg(z, *b), 0.055, 0.009, "metal_grey")
        for k, (z0, z1) in enumerate(zip(lev, lev[1:])):
            for m, (p, q) in enumerate(((a, b), (b, a))):
                if (f, k, m) in ((0, 1, 0), (3, 0, 1)):
                    continue
                v.rod(leg(z0, *p) + nrm * 0.012 * (2 * m - 1), leg(z1, *q) + nrm * 0.012 * (2 * m - 1), 0.011, 4, "metal_dark_rust", caps=False)
    # ladder on the back, platform, mast
    parts.ladder(v, (0, -leg(0.3, 1, 1).y - 0.05, 0.3), (0, -leg(14.2, 1, 1).y - 0.05, 14.2), 0.32, (0, -1, 0), 0.38, 0.011, "metal_grey", 0.035, gone=(6, 7, 20))
    zp = 14.0
    for i in range(6):
        if i == 4:
            continue
        v.board((-0.75, -0.62 + i * 0.25, zp), (0.75 - (0.3 if i == 1 else 0), -0.62 + i * 0.25, zp), 0.22, 0.035, "planks_dark", jag=(0, 0.1))
    for y in (-0.45, 0.45):
        v.bar((y, -0.75, zp - 0.07), (y, 0.75, zp - 0.07), 0.07, 0.09, "planks_dark")
    c.box(1.5, 1.5, 0.08, (0, 0, zp - 0.02))
    v.cyl(0.07, 1.3, (0, 0, ZT - 0.6), 9, "metal_dark_rust")
    for sx, sy in cor:
        v.bar(leg(ZT, sx, sy), (0, 0, ZT + 0.12), 0.05, 0.05, "metal_grey")
    # gearbox
    v.box(0.34, 0.62, 0.46, (0, 0.1, HUB[2]), "metal_green", c=0.05)
    v.box(0.24, 0.3, 0.2, (0, 0.02, HUB[2] + 0.28), "metal_green", c=0.05)
    v.cyl(0.09, 0.26, (0, 0.38, HUB[2]), 10, "metal_dark_rust", axis=(0, 1, 0))
    c.box(0.4, 0.8, 0.7, (0, 0.1, HUB[2]))
    # tail vane with a word of warning on both sides
    tl = -2.75
    v.bar((0, -0.2, HUB[2] + 0.06), (0, tl, HUB[2] + 0.12), 0.05, 0.07, "metal_dark_rust")
    v.rod((0, -0.02, HUB[2] + 0.34), (0, tl + 0.33, HUB[2] + 0.5), 0.014, 5, "metal_dark_rust")
    w, h = 1.7, 0.85
    with v.at(0, tl - 0.25, HUB[2] + 0.12, rx=1.5):
        for sx in (1, -1):
            with v.facing((sx * 0.006, 0, -h / 2), (sx, 0)):
                v.sign("vane", w, h, 0.004, 0, nx=3, nz=2)
        for y in (-0.6, 0.0, 0.6):
            v.box(0.03, 0.035, h + 0.02, (0, y, 0), "metal_dark_rust")
    c.box(0.06, w + 0.9, h, (0, tl + 0.05, HUB[2] + 0.12))
    v.tube([(0.02, tl + 0.55, HUB[2] - 0.05), (0.05, -1.0, HUB[2] - 0.35), (0.04, -0.05, HUB[2] - 0.5)], 0.008, 4, "metal_dark_rust")
    # ---------- fan
    f = s.node("fan", HUB)
    hx, hy, hz = HUB
    n = 18
    Rr, Ri = 2.35, 0.72
    with f.at(hx, hy, hz):
        f.cyl(0.11, 0.3, (0, -0.04, 0), 10, "metal_dark_rust", axis=(0, 1, 0), c=0.02)
        for r in (Ri, 1.72):
            f.torus(r, 0.016, (0, 0.05, 0), 36, 4, "metal_dark_rust", axis=(0, 1, 0))
        for i in range(6):
            a = kit.TAU * i / 6
            for y in (0.18, 0.0):
                f.rod((0.1 * math.cos(a), y, 0.1 * math.sin(a)), (1.72 * math.cos(a), 0.05, 1.72 * math.sin(a)), 0.012, 4, "metal_dark_rust", caps=False)
        for i in range(n):
            if i in (4, 11):
                continue
            a = 360 * i / n + f.rng.uniform(-1, 1)
            bent = 22 if i == 12 else 0
            with f.at(0, 0.05, 0, ry=-a), f.part(uvrand=True):
                # blade: curved sheet, twisted, wider outside
                us, vs = linspace(0, 1, 5), linspace(-1, 1, 4)

                def B(u, q, sg=0.0, bent=bent):
                    r = lerp(Ri - 0.12, Rr if not bent else Rr - 0.25, u)
                    w = lerp(0.105, 0.31, u)
                    tw = rad(lerp(42, 24, u) + bent * u * u)
                    x = q * w
                    cam = 0.05 * (1 - q * q) * (0.6 + u)
                    return (r, x * math.sin(tw) + cam * math.cos(tw) + sg + (0.45 * u * u if bent else 0), x * math.cos(tw) - cam * math.sin(tw))
                m = "metal_white_rust" if i % 5 else "metal_rust"
                f.grid(B, us, vs, m, smooth=True, flip=True, wear=lambda u, q: 0.7 if abs(q) > 0.9 or u > 0.9 else 0)
                f.grid(lambda u, q: B(u, q, -0.008), us, vs, m, smooth=True, wear=lambda u, q: 0.7 if abs(q) > 0.9 or u > 0.9 else 0)
                mid = sum((Vector(B(u, q)) for u in (us[0], us[-1]) for q in (-1, 1)), Vector()) / 4
                for s0, s1 in [((p, e), (q, e)) for p, q in zip(us, us[1:]) for e in (-1, 1)] + [((e, p), (e, q)) for p, q in zip(vs, vs[1:]) for e in (us[0], us[-1])]:
                    p, q = Vector(B(*s0)), Vector(B(*s1))
                    o = (p + q) / 2 - mid
                    o = Vector((o.x, 0, 0)) if s0[0] == s1[0] else Vector((0, o.y, o.z))
                    f.face([p, q, B(*s1, -0.008), B(*s0, -0.008)], m, out=o, wear=0.7)
    # ---------- pump rod, pump, tank that has not seen water
    v.rod((0, 0.02, ZT - 0.6), (0.0, 0.02, 1.7), 0.02, 5, "planks_dark", caps=False)
    v.box(0.9, 0.9, 0.2, (0, 0, -0.05), "concrete_dirty", base=True, c=0.03)
    v.lathe([(0.13, 0.15), (0.13, 0.2), (0.07, 0.22), (0.07, 1.05), (0.11, 1.08), (0.11, 1.5), (0.05, 1.56), (0.05, 1.72)], 10, "metal_green")
    v.tube([(0.05, 0, 1.3), (0.5, 0.0, 1.3), (1.6, 0.35, 1.05), (1.75, 0.4, 0.86)], 0.035, 7, "metal_dark_rust")
    c.box(0.4, 0.4, 1.7, (0, 0, 0), base=True)
    R, H = 1.35, 0.62
    with vc.at(2.75, 0.75, -0.06, ry=1.5):
        v.lathe([(R - 0.02, 0.05), (R, 0.06), (R, H), (R + 0.035, H + 0.02), (R + 0.03, H + 0.05), (R - 0.03, H + 0.05), (R - 0.025, H), (R - 0.025, 0.1)], 32, "corrugated", smooth=True, wear=[0, 0, 0.8, 1, 0.8, 0, 0], uvr=R)
        v.region(kit.circle(R - 0.02, 32), (), "concrete_dirty", 0.7, 0.12, dirt=0.6)
        c.lathe([(0.004, -0.2), (R + 0.03, -0.2), (R + 0.03, H + 0.05), (R - 0.05, H + 0.05), (R - 0.05, 0.12), (0.004, 0.12)], 20, caps=True)
        v.board((-1.2, 0.5, H + 0.06), (1.1, 0.85, H + 0.06), 0.2, 0.03, "planks_dark")
    v.stain((0, 0, 0.6), (0.7, 0.7, 1.2), 0.3)
    v.stain((0, 0.2, HUB[2]), (0.5, 0.8, 0.5), 0.4)
    return s
