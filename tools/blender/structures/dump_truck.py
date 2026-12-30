"""LITTLE BROTHER, a mining truck that was left while it was emptying its bed. Drive up the bed from behind (-Y), leave over the cab."""
import math

import kit
import parts
import ride
from kit import Vector, clamp, cuts, lerp, linspace, rad

IDS = ["dump_truck"]
DY = 0.62                                    # everything is built around the rear axle and then moved so that the middle is at 0
Y0, TOP, ANG, BEND, LEAD = -7.6, 5.0, 34.0, 4.6, 0.5
HW = 2.35                                    # half width of the bed floor


def bed_line():
    k = rad(ANG) / (BEND - 1.1)
    kap = lambda s: k * ride.window(s - LEAD, BEND, 1.1, 1.1) if LEAD < s < LEAD + BEND else 0.0
    S = LEAD + BEND
    while ride.curve(kap, S, 0.05)[-1][2] < TOP:
        S += 0.05
    return ride.curve(kap, S, 0.01)


def pose(d, x=0.0):
    _, y, z, a = ride.pick(bed_line(), d)
    return (x, y + Y0 + DY, z + 0.04, 0, math.degrees(a), 0)


SHOTS = {"dump_truck": dict(views=[(-32, 10, 21.5, (0.2, 0.0, 2.6), 34), (142, 15, 21, (0.2, -0.4, 2.3), 34)], cars=[pose(6.3, 0.1), (-6.0, 3.2, 0, -20)])}


def big_tyre(g, at, side, r=1.35, w=0.74, lugs=True, rim="metal_yellow_rust", m=None, seed=1):
    """Tyre with chevron treads; its axis is X, side = +1 / -1: where the outside of the wheel looks."""
    with g.at(*at) if m is None else g.at(m=m):
        with g.at(ry=90 * side):
            if g.iscol:
                g.cyl(r, w, (0, 0, -w / 2), 16, axis=(0, 0, 1), caps=True)
                return
            g.lathe([(0.7, -w * 0.34), (0.94, -w * 0.5), (1.2, -w * 0.5), (r - 0.05, -w * 0.4), (r - 0.05, w * 0.4), (1.2, w * 0.5), (0.94, w * 0.5), (0.7, w * 0.34)], 26,
                    "rubber", wear=[0, 0.15, 0.3, 0.25, 0.3, 0.15, 0])
            if lugs:
                n = 21
                for i in range(n):
                    for sg in (-1, 1):
                        with g.at(rz=360 * (i + (0.5 if sg > 0 else 0)) / n), g.at(r - 0.03, 0, sg * w * 0.235, rx=sg * 24):
                            g.box(0.09, 0.13, w * 0.47, (0, 0, 0), "rubber", faces="XyYzZ", wear=0.5)
            if rim:
                g.lathe([(0.71, -w * 0.3), (0.71, w * 0.36), (0.66, w * 0.33), (0.62, w * 0.1), (0.36, w * 0.06), (0.33, w * 0.34), (0.27, w * 0.38), (0.004, w * 0.38)], 20, rim, wear=0.12)
                g.lathe([(0.004, w * 0.3), (0.26, w * 0.3), (0.34, -w * 0.02), (0.62, w * 0.02), (0.705, -w * 0.34)], 20, "metal_dark_rust", dirt=0.7)
                for i in range(10):
                    with g.at(rz=36 * i):
                        g.box(0.05, 0.05, 0.05, (0.5, 0, w * 0.1), "metal_dark_rust")


def BUILD(_):
    s = kit.Structure("dump_truck", seed=277, reach=2.2, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    parts.CH = 0
    line = bed_line()
    with vc.at(0, DY, 0):
        # ------------------------------------------------------------------ the bed
        fr = ride.straight_frames(line, 0, 0.36, Y0, 0.0)
        ride.dive(fr, 0.02, 0.07, 3)
        m = len(fr)
        S = fr[-1].s
        rub = lambda w, q: clamp(1.1 * math.exp(-(w / 1.5) ** 2) * kit.smooth(0.3, 0.62, kit.fbm((w * 0.8, q * 0.35, 5.0), 1.0, 3, 8)), 0, 0.9)
        P = ride.deck(v, c, fr, linspace(-HW, HW, 9), 0.04, "metal_rust", "sheet", under="metal_dark_rust", side="metal_rust", panel=(6, 4), cth=0.14, wear=rub)
        print("RIDE dump_truck", ride.facets(P, m, 9), "tail", round(fr[0].p.y + DY, 2), "lip", tuple(round(q, 2) for q in fr[-1].p), "deg", ANG)
        for i in range(5, m - 2, 6):                            # wear plates welded across
            f = fr[i]
            for w0, w1 in ((-2.3, -0.8), (-0.76, 0.76), (0.8, 2.3)):
                a, b = f.at(w0, 0.004), f.at(w1, 0.004)
                v.face([a - f.t * 0.03, b - f.t * 0.03, b + f.t * 0.03, a + f.t * 0.03], "metal_dark_rust", out=f.n, wear=0.7)
        # sides: 1.4 m high, leaning out; the right one has been hit by its own load
        lean = 0.13

        def H(i, sg):
            q = fr[i].s
            h = 0.22 + 1.2 * kit.smooth(1.6, 5.0, q)
            if sg > 0:
                h *= 1 - 0.62 * kit.smooth(S - 2.5, S - 1.0, q)
                h += 0.1 * math.sin(q * 5.1) * kit.smooth(S - 2.6, S - 2.0, q)
            return h
        for sg in (-1, 1):
            dent = lambda i, f: (0.16 * math.exp(-((fr[i].s - 5.6) / 0.7) ** 2) * math.sin(math.pi * min(1, f * 1.15))) if sg < 0 else 0.0
            W = lambda i, f, o=0.0: fr[i].at(sg * (HW + lean * f * H(i, sg) / 1.4 * 1.4 + o + dent(i, f)), -0.04 * (f == 0) + f * H(i, sg))
            for g, t, hs in ((v, 0.05, (0, 0.33, 0.67, 1)), (c, 0.14, (0, 1))):
                with g.part(b=0.45):
                    for i in range(m - 1):
                        for f0, f1 in zip(hs, hs[1:]):
                            q = [W(i, f0), W(i + 1, f0), W(i + 1, f1), W(i, f1)]
                            g.face(q, "metal_rust", out=fr[i].b * -sg, wear=0.25 if f0 < 0.3 else 0.1)
                            q = [W(i, f0, t), W(i + 1, f0, t), W(i + 1, f1, t), W(i, f1, t)]
                            g.face(q, "metal_yellow_rust", out=fr[i].b * sg, wear=0.1)
                        g.face([W(i, 1), W(i + 1, 1), W(i + 1, 1, t), W(i, 1, t)], "metal_rust", out=fr[i].n, wear=0.9)
                        g.face([W(i, 0), W(i + 1, 0), W(i + 1, 0, t), W(i, 0, t)], "metal_rust", out=fr[i].n * -1)
                    for i, d in ((0, -1), (m - 1, 1)):
                        for f0, f1 in zip(hs, hs[1:]):
                            g.face([W(i, f0), W(i, f1), W(i, f1, t), W(i, f0, t)], "metal_rust", out=fr[i].t * d, wear=0.8)
            last = m - 1 if sg < 0 else m - 7
            for a, b in zip(range(2, last, 2), range(4, last + 1, 2)):      # top rail
                v.bar(W(a, 1, 0.05), W(b, 1, 0.05), 0.15, 0.17, "metal_yellow_rust", up=fr[a].n, ext=0.01, caps=b + 2 > last)
            for n_, i in enumerate(range(6, m - 1, 3)):                     # ribs
                if (sg, n_) in ((1, 5),):
                    continue
                v.bar(fr[i].at(sg * (HW + 0.1), -0.34), W(i, 1.0 if sg < 0 or i < m - 8 else 0.9, 0.11), 0.17, 0.15, "metal_yellow_rust", up=fr[i].t, wear=0.6)
        for i in range(8, m - 1, 3):                                       # cross ribs and long beams under the floor
            v.bar(fr[i].at(-HW - 0.15, -0.15), fr[i].at(HW + 0.15, -0.15), 0.14, 0.2, "metal_dark_rust", up=fr[i].n, caps=False)
        i0 = next(i for i in range(m) if fr[i].p.z > 0.75)
        for w in (-0.78, 0.78):
            pts = [fr[i].at(w, -0.4) for i in range(i0, m, 4)]
            for a, b in zip(pts, pts[1:]):
                v.bar(a, b, 0.2, 0.34, "metal_yellow_rust", up=fr[-1].n, caps=False, ext=0.03)
        # what is left of the head board
        for sg, w1, hh in ((-1, 0.85, 1.25), (1, 0.4, 0.55)):
            f = fr[-1]
            out = [(0, -0.05), (w1, -0.05), (w1 * 0.82, hh * 0.25), (w1 * 0.95, hh * 0.38), (w1 * 0.55, hh * 0.62), (w1 * 0.5, hh * 0.85), (w1 * 0.12, hh)]
            for g, t in ((v, 0.05), (c, 0.05)):
                with g.part():
                    a = [f.at(sg * (HW + lean * q[1] - q[0]), q[1]) for q in out]
                    b = [p - f.t * t for p in a]
                    cen = sum(a, Vector()) / len(a)
                    for k in range(1, len(a) - 1):
                        g.face([a[0], a[k], a[k + 1]], "metal_yellow_rust", out=f.t)
                        g.face([b[0], b[k], b[k + 1]], "metal_rust", out=f.t * -1)
                    for k in range(len(a)):
                        k2 = (k + 1) % len(a)
                        g.face([a[k], a[k2], b[k2], b[k]], "metal_rust", out=(a[k] + a[k2]) / 2 - cen, wear=0.9)
        # name boards
        ang = fr[-1].t
        for sg in (-1, 1):
            q = fr[min(range(m), key=lambda k: abs(fr[k].s - 6.35))]
            o = q.at(sg * (HW + 0.34), 0.62)
            # local x = to the left of the picture, y = outward, z = up
            up = (q.n + q.b * sg * 0.12).normalized()
            y = (q.b * sg - up * (q.b * sg).dot(up)).normalized()
            x = y.cross(up)
            with v.at(m=kit.Matrix.Translation(o) @ kit.Matrix((x, y, up)).transposed().to_4x4()):
                v.box(3.4, 0.04, 0.82, (0, -0.02, 0), "plaster_white", step=0.5, c=0.01, wear=0.9)
                v.sign("truck_name", 3.2, 0.6875, 0.006, -0.34, nx=5)
        # ------------------------------------------------------------------ chassis
        for x in (-0.78, 0.78):
            vc.box(0.28, 6.75, 0.52, (x, 2.175, 1.12), "metal_yellow_rust", base=True, step=1.1, c=0.03)
        for y in (-0.95, 0.6, 2.4, 5.2):
            v.box(1.4, 0.3, 0.34, (0, y, 1.2), "metal_dark_rust", base=True)
        for x in (-0.78, 0.78):                                            # hinge and rams
            v.box(0.16, 0.42, 0.32, (x, -0.95, 1.6), "metal_yellow_rust", base=True)
            v.cyl(0.09, 0.44, (x - 0.22, -0.95, 1.84), 10, "steel", axis=(1, 0, 0))
            q = fr[min(range(m), key=lambda k: abs(fr[k].s - (S - 1.3)))].at(x * 0.6, -0.45)
            b = Vector((x * 0.6, 2.35, 1.5))
            for r, k0, k1, mt in ((0.17, 0, 0.42, "metal_dark_rust"), (0.135, 0.4, 0.72, "steel"), (0.1, 0.7, 1.0, "steel")):
                v.rod(b.lerp(q, k0), b.lerp(q, k1), r, 10, mt)
            c.bar(b, q, 0.3, 0.3)
        v.rod((-2.7, 0, 1.3), (2.7, 0, 1.3), 0.2, 10, "metal_dark_rust")      # rear axle
        v.ball(0.52, (0, 0, 1.3), 14, 8, "metal_dark_rust")
        for sg in (-1, 1):
            big_tyre(v, (sg * 1.62, 0, 1.28), sg, lugs=False, rim=None)
            big_tyre(v, (sg * 2.44, 0, 1.28), sg, seed=3)
            with c.at(sg * 2.03, 0, 1.28):
                c.cyl(1.35, 1.56, (-0.78, 0, 0), 16, axis=(1, 0, 0), caps=True)
        FA = 4.45                                                             # front axle
        v.rod((-2.1, FA, 1.25), (2.3, FA, 1.25), 0.15, 10, "metal_dark_rust")
        big_tyre(v, (-2.3, FA, 1.28), -1)
        big_tyre(c, (-2.3, FA, 1.28), -1)
        with v.at(2.12, FA, 1.25, ry=90):                                     # the naked hub on the other side
            v.lathe([(0.3, -0.25), (0.36, -0.2), (0.36, 0.1), (0.55, 0.12), (0.55, 0.17), (0.22, 0.2), (0.2, 0.36), (0.004, 0.36)], 18, "metal_rust")
            for k in range(10):
                with v.at(rz=36 * k):
                    v.cyl(0.018, 0.12, (0.46, 0, 0.16), 5, "steel")
        for k, (x, y, z, rz, L) in enumerate(((1.75, FA - 0.3, 0.0, 3, 1.5), (1.72, FA + 0.27, 0.0, -4, 1.45), (1.5, FA, 0.26, 91, 1.3), (2.0, FA, 0.26, 88, 1.35), (1.75, FA - 0.02, 0.52, 2, 1.25))):
            with v.at(x, y, z, rz=rz):
                v.box(L, 0.28, 0.26, (0, 0, 0), "planks_dark", base=True, c=0.02, grain=(1, 0, 0), step=0.7)
        c.box(1.5, 0.95, 1.1, (1.75, FA, -0.1), base=True)
        # the missing wheel leans against the truck
        M = kit.Matrix.Translation((3.62, 1.55, 1.27)) @ kit.Matrix.Rotation(rad(14), 4, "Z") @ kit.Matrix.Rotation(rad(-17), 4, "Y")
        big_tyre(v, None, 1, m=M, rim="metal_dark_rust", seed=5)
        big_tyre(c, None, 1, m=M)
        # ------------------------------------------------------------------ front: deck, bonnet, cab
        DZ = 2.86
        for x0, x1 in ((-2.85, -1.0), (1.2, 2.85)):
            vc.box(x1 - x0, 3.3, 0.07, ((x0 + x1) / 2, 4.35, DZ - 0.07), "metal_plate", base=True, step=0.8)
            with v.part():
                for sg, y, y2, z2 in ((1, 6.0, 6.35, 1.75), (-1, 2.72, 2.45, 2.2)):   # mud guards
                    f = [(x0, y, DZ - 0.07), (x1, y, DZ - 0.07), (x1, y2, z2), (x0, y2, z2)]
                    v.face(f, "metal_yellow_rust", out=(0, sg, 0.2), wear=0.3)
                    v.face([(a, b - 0.012 * sg, z) for a, b, z in f], "metal_dark_rust", out=(0, -sg, -0.2), dirt=0.6)
        for x in (-2.6, 2.6):
            v.bar((x * 0.3, 5.6, 1.5), (x, 5.6, DZ - 0.08), 0.12, 0.16, "metal_dark_rust")
            v.bar((x * 0.3, 3.0, 1.5), (x, 3.0, DZ - 0.08), 0.12, 0.16, "metal_dark_rust")
        # bonnet with the engine showing on the right
        hood = [(-0.98, 1.72), (-0.98, 3.2), (-0.72, 3.46), (0.92, 3.46), (1.18, 3.2), (1.18, 1.72)]
        yy = [2.95, 3.9, 4.9, 5.95]
        with v.part(b=0.6):
            for a, b in zip(hood, hood[1:]):
                for y0, y1 in zip(yy, yy[1:]):
                    if a[0] > 1.0 and y0 < 5.0 or (a[0] > 0.9 and y0 < 4.0):
                        continue
                    q = [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])]
                    n_ = Vector((a[0] + b[0] - 0.2, 0, (a[1] + b[1]) - 4.6))
                    v.face(q, "metal_yellow_rust", out=n_, wear=0.3)
                    v.face([(x * 0.985, y, z - 0.012) for x, y, z in q], "metal_dark_rust", out=n_ * -1, dirt=0.6)
        c.box(2.16, 3.0, 1.74, (0.1, 4.45, 1.72), base=True)
        with v.at(0.2, 0, 0):
            v.box(0.9, 2.3, 0.75, (0, 4.2, 1.7), "metal_dark_rust", base=True, step=0.7, c=0.03)
            for y in (3.35, 5.05):
                v.box(1.7, 0.16, 0.1, (-0.2, y, 1.62), "metal_dark_rust", base=True)
            for sg in (-1, 1):
                for k in range(4):
                    v.box(0.3, 0.4, 0.34, (sg * 0.5, 3.45 + k * 0.52, 2.45), "metal_green" if k != 2 else "metal_rust", base=True, c=0.03)
            v.tube([(0.62, 3.3, 2.62), (0.62, 5.0, 2.62)], 0.09, 8, "metal_rust")
        with v.at(1.18, 3.92, 3.2, rz=0, ry=24):                               # bonnet side folded up
            v.plate([(0, -0.95), (1.0, -0.95), (1.05, 0.9), (0.02, 0.9)], 0.012, "metal_yellow_rust")
        # radiator
        v.box(2.1, 0.1, 1.72, (0.1, 5.98, 1.72), "metal_dark_rust", base=True, step=0.8)
        for x in (-1.0, 1.2):
            v.box(0.12, 0.2, 1.78, (x, 6.05, 1.7), "metal_yellow_rust", base=True, c=0.015)
        for z in (1.72, 3.4):
            v.box(2.3, 0.2, 0.12, (0.1, 6.05, z), "metal_yellow_rust", c=0.015)
        for k in range(13):
            if k in (8, 9):
                continue
            x = lerp(-0.88, 1.08, k / 12)
            v.bar((x, 6.08, 1.8), (x + (0.1 if k == 7 else 0), 6.08, 3.36), 0.03, 0.07, "metal_yellow_rust", up=(0, 1, 0), caps=False)
        # bumper
        vc.box(5.5, 0.36, 0.72, (0, 6.42, 0.95), "metal_yellow_rust", base=True, step=0.8, c=0.03)
        with v.at(0.0, 6.6, 0):
            v.sign("truck_rear", 3.25, 0.635, 0.008, 0.99, nx=4)
        for x in (-0.78, 0.78):
            v.box(0.3, 1.2, 0.4, (x, 5.7, 1.05), "metal_dark_rust", base=True)
        for x, ok in ((-2.3, True), (-1.75, True), (1.8, False), (2.35, True)):     # lights on the bumper
            with v.at(x, 6.42, 1.67):
                v.box(0.42, 0.24, 0.42, (0, 0, 0), "metal_dark_rust", base=True, c=0.02)
                with v.at(0, 0.12, 0.21, rx=-90):
                    v.lathe([(0.17, 0.0), (0.17, 0.05), (0.14, 0.06)] + ([(0.004, 0.09)] if ok else [(0.12, -0.02), (0.004, -0.06)]), 14, "metal_grey" if not ok else "glass_dirty")
        # cab
        x0, x1, y0, y1, z0, z1 = -2.72, -1.12, 2.85, 4.85, DZ, 4.72
        sill = 3.82
        cabm = dict(t=0.06, out="metal_yellow_rust", inn="metal_green", step=0.6, cham=(0.03, 0.03), jamb="metal_yellow_rust", dirt=0.6)
        v.wall((x1, y1), (x0, y1), z0, z1, holes=[(x0 + 0.13, x1 - 0.13, sill, 4.55)], **cabm)
        v.wall((x0, y1), (x0, y0), z0, z1, holes=[(3.02, 3.85, z0 + 0.03, 4.55), (4.0, 4.7, sill, 4.55)], **cabm)
        v.wall((x0, y0), (x1, y0), z0, z1, holes=[(x0 + 0.3, x1 - 0.3, sill, 4.5)], **cabm)
        v.wall((x1, y0), (x1, y1), z0, z1, holes=[(3.05, 3.9, sill, 4.55), (4.05, 4.7, sill, 4.55)], **cabm)
        v.box(0.05, 0.06, 0.75, ((x0 + x1) / 2, y1 - 0.03, sill), "metal_yellow_rust", base=True)
        with v.facing(((x0 + x1) / 2 + 0.34, y1 - 0.03, sill), (0, 1)):
            parts.pane(v, -0.33, 0.0, 0.33, 0.73, 0.0, "shards", 4)
        with v.facing((x1 - 0.03, 4.375, sill), (1, 0)):
            parts.pane(v, -0.32, 0.0, 0.32, 0.73, 0.0, "broken", 7)
        v.slab([(x0 - 0.14, y0 - 0.1), (x1 + 0.12, y0 - 0.1), (x1 + 0.12, y1 + 0.34), (x0 - 0.14, y1 + 0.34)], 0.09, "metal_yellow_rust", step=0.6, c=0.02, z=z1 + 0.09)
        c.box(x1 - x0 + 0.1, y1 - y0 + 0.1, z1 + 0.09 - z0, ((x0 + x1) / 2, (y0 + y1) / 2, z0), base=True)
        with v.at(x0 - 0.03, 3.03, z0 + 0.05, rz=205):                              # door, open
            with v.at(ry=-90):
                v.plate([(0, 0), (1.62, 0), (1.62, 0.8), (0, 0.8)], 0.045, "metal_yellow_rust", holes=[[(0.95, 0.1), (1.52, 0.1), (1.52, 0.7), (0.95, 0.7)]])
        v.box(0.55, 0.5, 0.12, (-1.95, 3.45, 3.32), "fabric", c=0.04)
        v.box(0.55, 0.12, 0.6, (-1.95, 3.18, 3.36), "fabric", base=True, c=0.04)
        v.box(0.35, 0.35, 0.42, (-1.95, 3.45, z0), "metal_dark_rust", base=True)
        v.box(1.45, 0.35, 0.3, (-1.92, 4.6, 3.45), "metal_dark_rust", c=0.03)
        with v.at(-1.95, 4.2, 3.72, rx=-38):
            v.torus(0.24, 0.02, (0, 0, 0), 16, 5, "plastic_black")
            v.rod((0, 0, 0), (0, 0.02, -0.4), 0.025, 6, "metal_dark_rust")
            v.bar((-0.23, 0, 0), (0.23, 0, 0), 0.03, 0.02, "plastic_black", caps=False)
        for x, a in ((x0 - 0.1, -1), (2.7, 1)):                                     # mirrors
            b = Vector((x, 5.0, 3.0 if a > 0 else 3.6))
            v.tube([(x, 5.0, DZ - 0.02) if a > 0 else (x0 + 0.06, y1 - 0.02, 3.5), b, b + Vector((a * 0.25, 0.25, 0.4)), b + Vector((a * 0.3, 0.3, 1.0))], 0.02, 5, "metal_dark_rust")
            v.box(0.26, 0.05, 0.44, tuple(b + Vector((a * 0.3, 0.3, 0.8))), "metal_dark_rust", c=0.01)
            v.face([tuple(b + Vector((a * 0.3 + px, 0.27, 0.8 + pz))) for px, pz in ((-0.11, -0.2), (0.11, -0.2), (0.11, 0.2), (-0.11, 0.2))], "chrome", out=(0, -1, 0))
        # exhaust, air filter, tank, boxes
        v.tube([(0.95, 3.2, 3.0), (1.32, 3.1, 3.05), (1.42, 3.08, 3.3), (1.42, 3.08, 4.7), (1.42, 2.9, 4.98)], 0.1, 10, "metal_rust", caps=True)
        v.cyl(0.17, 0.95, (1.42, 3.08, 3.45), 12, "metal_dark_rust")
        vc.cyl(0.36, 0.95, (2.2, 3.75, DZ), 16, "metal_yellow_rust", c=0.04)
        v.cyl(0.42, 0.14, (2.2, 3.75, DZ + 0.95), 16, "metal_dark_rust", c=0.03)
        with vc.at(-1.75, 1.75, 1.02):
            vc.cyl(0.42, 1.5, (0, -0.55, 0.42), 16, "metal_yellow_rust", axis=(0, 1, 0), c=0.05)
            for y in (-0.2, 0.6):
                v.torus(0.425, 0.02, (0, y, 0.42), 16, 4, "metal_dark_rust", axis=(0, 1, 0))
        # ladder and railings
        parts.ladder(v, (-2.55, 6.72, 0.5), (-2.55, 6.05, DZ + 0.02), 0.5, (0, 0.95, 0.3), 0.33, gone=(2,))
        rail = lambda pts, hh=(0.5, 0.98): [v.tube([(x, y, DZ + h) for x, y in pts], 0.022, 5, "metal_yellow_rust") for h in hh] + \
            [v.rod((x, y, DZ), (x, y, DZ + hh[-1]), 0.022, 5, "metal_yellow_rust") for x, y in pts]
        rail([(-2.2, 5.95), (-1.15, 5.95)])
        rail([(1.35, 5.95), (2.8, 5.95), (2.8, 4.9), (2.8, 3.9)])
        v.tube([(2.8, 3.9, DZ + 0.98), (2.86, 3.3, DZ + 0.7), (3.1, 2.9, DZ + 0.15)], 0.022, 5, "metal_yellow_rust")
        for sg in (-1, 1):
            v.cable((sg * 0.5, 2.6, 1.6), (sg * 0.7, 0.4, 1.7), 0.35, 0.03, 7, 5, "rubber")
        # -------------------------------------------------------------- the last load, beside the tail
        for px, py, r, hh, sd in ((-3.2, -5.6, 1.35, 0.62, 3), (3.15, -5.0, 1.5, 0.75, 8)):
            for g in (v, c):
                parts.mound(g, px, py, r * 0.8, r * 1.2, hh, sd, n=20, m=5)
        parts.rubble(v, [(-4.2, -7.4, -2.7, -3.6), (2.7, -7.2, 4.4, -3.2)], (0.08, 0.26), 20, ("concrete_dirty",), 6)
    v.stain((0, DY + 4.4, 1.0), (1.2, 1.6, 0.8), 0.45)
    v.stain((0, DY + 0.0, 1.2), (1.2, 1.2, 0.8), 0.45)
    parts.CH = 1.0
    return s
