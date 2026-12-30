"""Ring of fire, 7 m clear inside, flown through along Y.
ring_of_fire stands on the ground. ring_of_fire_tall stands on a mast in the canyon: its origin is the middle of the ring."""
import math

import kit
import parts
from kit import Vector, cuts, lerp, linspace, rad

IDS = ["ring_of_fire", "ring_of_fire_tall"]
SHOTS = {
    "ring_of_fire": dict(views=[(-150, 5, 22, (0, 0, 5.35), 34), (38, 9, 21.5, (0, 0, 5.3), 34)], cars=[(0.3, -1.6, 4.3, 0, 12, -6)]),
    "ring_of_fire_tall": dict(views=[(-146, 4, 50, (0, 0, -7.4), 36), (28, 12, 21, (0, 0, 0.5), 34)], cars=[(0.2, -1.8, -0.9, 0, 10, 5)], ground=-20.2),
}
R = 3.5


def ring(s, cz, supports):
    v, c = s.v, s.c
    rng = v.rng
    n = 40
    with v.at(0, 0, cz):
        a = [kit.TAU * i / n for i in range(n)]
        # inner pipe with burners, two outer pipes, lacing between
        ri, ro, d = R + 0.09, R + 0.52, 0.3
        v.torus(ri, 0.075, (0, 0, 0), 56, 8, "metal_dark_rust", axis=(0, 1, 0))
        for sg in (-1, 1):
            v.torus(ro, 0.055, (0, sg * d, 0), 44, 6, "metal_rust", axis=(0, 1, 0))
        for i in range(n):
            p = Vector((math.cos(a[i]), 0, math.sin(a[i])))
            q = Vector((math.cos(a[i] + math.pi / n), 0, math.sin(a[i] + math.pi / n)))
            for sg in (-1, 1):
                v.rod(p * ri, q * ro + Vector((0, sg * d, 0)), 0.024, 4, "metal_dark_rust", caps=False)
            if i % 2 == 0:
                v.rod(p * ro + Vector((0, -d, 0)), p * ro + Vector((0, d, 0)), 0.024, 4, "metal_dark_rust", caps=False)
                if rng.random() < 0.9:      # burner
                    v.tube([p * (ri + 0.02), p * (ri - 0.13), p * (ri - 0.2)], 0.03, 6, "metal_dark_rust", radii=[0.02, 0.02, 0.042])
                v.stain(p * ri, (0.35, 0.35, 0.35), rng.uniform(0.1, 0.7))
        # cloth and wire wound round it long ago
        for i in range(14):
            k = kit.TAU * rng.random()
            w = 0.1
            pts = [Vector((math.cos(k + t), 0, math.sin(k + t))) * ri for t in linspace(-w, w, 4)]
            v.tube(pts, 0.095, 7, "fabric", caps=True)
    with c.at(0, 0, cz):
        c.torus(R + 0.32, 0.3, (0, 0, 0), 48, 6, axis=(0, 1, 0))
    # board
    for sg in (1, -1):
        with v.facing((0, sg * 0.4, 0), (0, sg)):
            v.box(4.6, 0.05, 1.06, (0, -0.03, cz + R + 1.32), "metal_dark_rust", c=0.015, step=1.4)
            v.sign("fire", 4.5, 0.967, 0.0, cz + R + 0.835, nx=3)
    for x in (-1.5, 1.5):
        zz = math.sqrt((R + 0.52) ** 2 - x * x)
        v.box(0.1, 0.66, 0.1, (x, 0, cz + zz + 0.02), "metal_rust")
        v.bar((x, 0, cz + zz), (x, 0, cz + R + 1.8), 0.09, 0.2, "metal_rust")
        for z in (cz + R + 1.0, cz + R + 1.65):
            v.box(0.07, 0.7, 0.07, (x, 0, z), "metal_rust")
    c.box(4.6, 0.86, 1.1, (0, 0, cz + R + 1.32))


def bottle(v, c, x, y, z, m="metal_red"):
    with v.at(x, y, z):
        v.lathe([(0.004, 0.0), (0.13, 0.0), (0.14, 0.03), (0.14, 1.15), (0.1, 1.28), (0.04, 1.33), (0.04, 1.4), (0.07, 1.4), (0.07, 1.5), (0.004, 1.52)], 11, m, wear=[0, 0.6, 0, 0, 0, 0, 0, 0.8, 0])
    c.box(0.28, 0.28, 1.45, (x, y, z), base=True)


def BUILD(i):
    tall = i.endswith("tall")
    s = kit.Structure(i, seed=141 + tall, reach=1.8, rise=0.4, ground=None if tall else 0.0)
    v, c, vc = s.v, s.c, s.vc
    if not tall:
        cz = 5.3
        ring(s, cz, None)
        x1 = R + 0.62
        for sg in (-1, 1):          # A frames left and right
            top = Vector((sg * x1, 0, cz + 0.2))
            for y in (-2.1, 2.1):
                foot = Vector((sg * (x1 + 0.55), y, 0.12))
                v.tube([foot, top], 0.075, 7, "metal_red")
                c.bar(foot, top, 0.16, 0.16)
                w0 = foot.lerp(top, 0.42)
                v.rod(w0, (sg * 2.75, 0, cz - 2.95), 0.04, 5, "metal_dark_rust")
            for t in (0.36, 0.68):
                v.rod(Vector((sg * (x1 + 0.55), -2.1, 0.12)).lerp(top, t), Vector((sg * (x1 + 0.55), 2.1, 0.12)).lerp(top, t), 0.045, 5, "metal_dark_rust")
            v.ibeam((sg * (x1 + 0.55), -2.5, 0.08), (sg * (x1 + 0.55), 2.5, 0.08), 0.2, 0.18, 0.014, 0.018, "metal_rust")
            v.box(0.34, 0.8, 0.5, (sg * (R + 0.55), 0, cz), "metal_dark_rust", c=0.02)
            for y in (-1.9, 1.9):   # sandbags
                for k in range(3):
                    with v.at(sg * (x1 + 0.6) + (k - 1) * 0.36 * (k < 2), y + (0.05 if k == 2 else 0), 0.24 + (0.17 if k == 2 else 0), rz=80 + k * 14):
                        v.box(0.56, 0.32, 0.17, (0, 0, 0), "fabric", c=0.06, uvrand=True)
        for y in (-2.1, 2.1):
            v.ibeam((-x1 - 0.55, y, 0.05), (x1 + 0.55, y, 0.05), 0.16, 0.14, 0.012, 0.016, "metal_rust", step=3)
            for x in (-x1 - 0.55, -1.6, 1.6, x1 + 0.55):          # packed up with sleepers where the ground is not level
                for k in range(2):
                    v.box(*((0.8, 0.26, 0.25) if k else (0.26, 0.8, 0.25)), (x, y, -0.27 - 0.25 * k), "planks_dark", base=True, uvrand=True)
        for sg in (-1, 1):          # foot of the ring
            zz = cz - math.sqrt((R + 0.52) ** 2 - 1.35 ** 2)
            for q in (-1, 1):
                v.rod((sg * 1.35, q * 0.3, zz + 0.03), (sg * 2.2, q * 2.1, 0.12), 0.05, 6, "metal_red")
                c.bar((sg * 1.35, q * 0.3, zz + 0.03), (sg * 2.2, q * 2.1, 0.12), 0.1, 0.1)
            v.box(0.16, 0.74, 0.1, (sg * 1.35, 0, zz - 0.02), "metal_dark_rust", c=0.01)
        for k in range(5):          # the gas stands on a few boards
            v.board((4.9 + 0.21 * k, -0.98 + 0.05 * (k % 2), 0.035), (4.9 + 0.21 * k, 1.5 - 0.07 * (k % 3), 0.035), 0.19, 0.03, "planks_dark", jag=(0.03, 0.05))
        for y in (-0.75, 0.3, 1.25):
            v.box(1.1, 0.16, 0.45, (5.32, y, -0.43), "planks_dark", base=True, grain=(1, 0, 0))
        bottle(v, c, 5.2, -0.6, 0.05)
        bottle(v, c, 5.55, -0.35, 0.05, "metal_rust")
        with v.at(5.04, 1.4, 0.19, rx=90, rz=-5):
            v.lathe([(0.004, 0.0), (0.13, 0.0), (0.14, 0.03), (0.14, 1.15), (0.1, 1.28), (0.04, 1.33), (0.004, 1.4)], 11, "metal_red")
        v.tube([(5.2, -0.6, 1.45), (5.05, -0.35, 1.7), (4.85, -0.1, 1.2), (4.7, 0.0, 2.6), (R + 0.75, 0.05, 4.6), (R + 0.2, 0, 5.0)], 0.022, 5, "rubber")
        kit.write_json("ring_of_fire", {"about": "Middle of the ring, clear radius and the axis cars fly along, Godot axes.", "centre": kit.godot((0, 0, cz)), "radius": R, "axis": [0, 0, -1]})
    else:
        ring(s, 0.0, None)
        zt, zb = -R - 0.6, -21.4
        w0, w1 = 0.85, 1.75
        lev = linspace(zt, zb + 0.8, 9)

        def leg(z, sx, sy):
            k = lerp(w0, w1, (zt - z) / (zt - zb))
            return Vector((sx * k, sy * k, z))
        cor = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        for sx, sy in cor:
            v.angle(leg(zt, sx, sy), leg(zb, sx, sy), 0.16, 0.02, "metal_rust", up=(-sx, -sy, 0), step=4.5)
            c.bar(leg(zt, sx, sy), leg(zb, sx, sy), 0.17, 0.17)
            v.box(0.9, 0.9, 1.9, (sx * w1, sy * w1, zb), "concrete_dirty", base=True, c=0.05, taper=(0.8, 0.8))
            c.box(0.9, 0.9, 1.9, (sx * w1, sy * w1, zb), base=True)
        for f in range(4):
            a, b = cor[f], cor[(f + 1) % 4]
            for k, z in enumerate(lev):
                v.angle(leg(z, *a), leg(z, *b), 0.09, 0.012, "metal_rust")
            for k, (z0, z1) in enumerate(zip(lev, lev[1:])):
                if (f, k) != (0, 3):
                    v.angle(leg(z0, *a), leg(z1, *b), 0.08, 0.012, "metal_dark_rust")
                if (f, k) not in ((2, 5), (1, 1)):
                    v.angle(leg(z0, *b), leg(z1, *a), 0.08, 0.012, "metal_dark_rust")
        # head carrying the ring
        for y in (-0.85, 0.85):
            v.ibeam((-2.6, y, zt + 0.1), (2.6, y, zt + 0.1), 0.2, 0.24, 0.016, 0.02, "metal_rust")
        for sg in (-1, 1):
            for y in (-0.85, 0.85):
                v.tube([(sg * 2.55, y, zt + 0.2), (sg * (R + 0.35), y * 0.36, -1.0)], 0.07, 7, "metal_red")
                v.tube([(sg * 1.2, y, zt + 0.2), (sg * 1.75, y * 0.36, -R + 0.05)], 0.06, 6, "metal_red")
                c.bar((sg * 2.55, y, zt + 0.2), (sg * (R + 0.35), y * 0.36, -1.0), 0.15, 0.15)
        c.box(5.2, 1.9, 0.26, (0, 0, zt + 0.1))
        for i_ in range(5):
            v.board((-1.0 + i_ * 0.5, -1.0, zt + 0.24), (-1.0 + i_ * 0.5, 1.0, zt + 0.24), 0.4, 0.04, "planks_dark", jag=(0, 0.1))
        bottle(v, c, 1.9, -0.55, zt + 0.22)
        bottle(v, c, 2.2, 0.5, zt + 0.22, "metal_rust")
        v.tube([(1.9, -0.55, zt + 1.7), (2.3, -0.3, zt + 2.0), (2.9, 0, -2.4), (3.1, 0, -1.9)], 0.022, 5, "rubber")
        parts.ladder(v, leg(zb + 1.6, 0, -1) + Vector((0, -0.05, 0)), leg(zt, 0, -1) + Vector((0, -0.05, 0)), 0.4, (0, -1, 0), 0.4, gone=(4, 5, 17, 29))
        for x, y in ((-9, 7), (9, 7), (-9, -7), (9, -7)):
            v.cable((x / 9 * 1.0, y / 7 * 1.0, zt - 2.5), (x, y, zb + 1.3), 0.35, 0.018, 6, 4, "iron_dark")
        kit.write_json("ring_of_fire_tall", {"about": "Middle of the ring, clear radius and the axis cars fly along, Godot axes. The mast reaches down to y = -21.4.", "centre": [0.0, 0.0, 0.0], "radius": R,
                                             "axis": [0, 0, -1]})
    return s
