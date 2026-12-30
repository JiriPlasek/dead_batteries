"""The two ends of the highway bridge that stopped being one. Origin on the road at the intact end, deck running to +Y.
Everything is modelled flat and then bent, so deck, girders and rails agree: the last 14 m curve up to 12 degrees."""
import math

import kit
import parts
import ride
from kit import Vector, cuts, fbm, lerp, linspace, rad, rect

IDS = ["bridge_a", "bridge_b"]
SHOTS = {
    "bridge_a": dict(views=[(58, 6, 40, (0, 14, -5.0), 33), (-157, 17, 33, (0.4, 13, -0.6), 33)], cars=[(-2.0, 20.4, 0.42, 0, 8.2, 0)], ground=-14.0),
    "bridge_b": dict(views=[(-52, 5, 40, (0, 14, -5.0), 33), (152, 17, 33, (-0.4, 13, -0.6), 33)], cars=[(2.2, 21.0, 0.51, 0, 8.8, 0)], ground=-14.0),
}
W, L, L0 = 5.5, 26.0, 11.5
T = 0.32                # road slab
GD = 1.0                # girder depth
_k = rad(12) / (L - L0 - 4.0)
LINE = ride.curve(lambda s: _k * ride.window(s - L0, L - L0, 4.0, 4.0) if L0 < s < L else 0.0, L + 4.0, 0.02)


def bend(p):
    if p.y <= L0:
        return p
    s, y, z, a = ride.pick(LINE, min(p.y, L + 4.0))
    return Vector((p.x, y - math.sin(a) * p.z, z + math.cos(a) * p.z))


def level(y):
    return bend(Vector((0, y, 0))).z


def BUILD(i):
    b_ = i.endswith("b")
    sd = 7 if b_ else 3
    s = kit.Structure(i, seed=111 + sd, reach=3.0, rise=0.5, ground=None)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    m = -1 if b_ else 1

    # ---------- broken edge: nearly even in the middle where cars take off, bitten at the sides
    def end(x):
        q = abs(x) / W
        return L - 0.25 - (1.9 if x * m > 0 else 1.0) * kit.smooth(0.55, 1.0, q) + 0.28 * fbm((x, sd, 0), 0.9, 2, sd)
    xs = linspace(W, -W, 25)
    edge = [(x, end(x) + (rng.uniform(-0.12, 0.12) if 0 < k < 24 else 0)) for k, x in enumerate(xs)]
    out = [(-W, -3.6), (W, -3.6)] + edge       # the first metres dive under the road that arrives
    for g in (v, c):
        with g.warp(bend), g.part():
            parts.closed_plate(g, out, T, 0.95, lambda x, y: -0.16 * (y / 3.6) ** 2 if y < 0 else 0.0, "asphalt", "concrete", "concrete_dirty", 3, lambda x, y: 0.22 if y > L - 3.6 and abs(x) < W - 0.02 else 0.0, sd, edge=0.55,
                               grain=(0, 1, 0), cap=(0.07, "asphalt"))
    with v.warp(bend):
        # what is painted on it
        # the lines of the road that arrives: double yellow in the middle, white at 4.65 m; they dive under it with the slab
        dz = lambda y: 0.005 - (0.16 * (y / 3.6) ** 2 if y < 0 else 0.0)
        for x, hw, u0, u1, stop, sh in ((0.0, 0.31, 0.0, 0.62, L - 0.45, 0.0), (-4.65, 0.15, 0.66, 0.96, L - 1.9, 0.4), (4.65, 0.15, 0.66, 0.96, L - 1.9, 0.7)):
            ys = [-2.4 + 0.8 * k for k in range(40) if -2.4 + 0.8 * k <= stop]
            for a, b in zip(ys, ys[1:]):
                t = [(q + 2.4) / 8.0 + sh for q in (a, b)]
                n = math.floor(t[0] + 1e-6)
                t = [q - n for q in t]
                t = [1 - q for q in t] if n % 2 else t                 # there and back, so no two metres repeat side by side
                v.face([(x - hw, a, dz(a)), (x + hw, a, dz(a)), (x + hw, b, dz(b)), (x - hw, b, dz(b))], "sign_road",
                       [(u0, t[0]), (u1, t[0]), (u1, t[1]), (u0, t[1])])
        n = 22      # skid marks of an optimist
        x0, wd = 1.9 * m, 2.1
        for k in range(n):
            a, b = lerp(L - 13.5, L - 0.6, k / n), lerp(L - 13.5, L - 0.6, (k + 1) / n)
            v.face([(x0 - wd / 2, a, 0.006), (x0 + wd / 2, a, 0.006), (x0 + wd / 2, b, 0.006), (x0 - wd / 2, b, 0.006)], "sign_skid_dark",
                   [(0, k / n), (1, k / n), (1, (k + 1) / n), (0, (k + 1) / n)])
        for (ax, ay), (bx, by), am in (((-W, 13.2), (W, 14.4), 0.22), ((-W, 18.6), (-0.4, 20.4), 0.2), ((W, 21.0), (0.5, 22.4), 0.2), ((-3.2, 14.0), (-2.4, 20.0), 0.16), ((0.4, 22.0), (-1.2, L - 0.4), 0.16)):
            q = parts.crack_line((ax * m, ay, 0), (bx * m, by, 0), am, 16, sd + int(ay * 7))
            parts.crack(v, q, (0, 0, 1), 0.07, 0.004)
        for x, y, r, q in ((-2.8 * m, 7.0, 0.8, 0), (3.1 * m, 16.5, 1.0, 1), (0.9 * m, 11.0, 0.5, 2)):
            co, si = math.cos(sd + q * 2.0) * 0.12 + 1.0, math.sin(sd + q * 2.0) * 0.12
            f = lambda i, j: (x + (i / 4 - 1) * r * 1.15 * co - (j / 4 - 1) * r * si, y + (i / 4 - 1) * r * si + (j / 4 - 1) * r * 0.95 * co, 0.0055)
            with v.part():
                for i in range(8):
                    for j in range(8):
                        k = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                        v.face([f(*n) for n in k], "sign_tar", [(a / 8, b / 8) for a, b in k])
        # ---------- girders and cross frames
        for k, x in enumerate((-4.5, -2.25, 0.0, 2.25, 4.5)):
            e = end(x) + (rng.uniform(0.1, 0.9) if k != 1 else -1.6)
            with v.part(uvrand=True):
                v.ibeam((x, -0.6, -T - GD / 2), (x, e, -T - GD / 2), 0.4, GD, 0.03, 0.045, "metal_rust", step=1.3)
            if e > L - 2:
                v.bar((x, e - 0.02, -T - GD + 0.04), (x + rng.uniform(-0.2, 0.2), e + rng.uniform(0.3, 0.7), -T - GD - rng.uniform(0.1, 0.4)), 0.38, 0.045, "metal_rust")
        for y in (2.2, 7.0, 11.8, 16.6, 21.4):
            for xa, xb in ((-4.5, -2.25), (-2.25, 0.0), (0.0, 2.25), (2.25, 4.5)):
                v.angle((xa, y, -T - 0.12), (xb, y, -T - GD + 0.12), 0.09, 0.012, "metal_dark_rust")
                v.angle((xb, y, -T - 0.12), (xa, y, -T - GD + 0.12), 0.09, 0.012, "metal_dark_rust")
        for sg in (-1, 1):                              # fascia with stains
            for y0, y1 in zip(cuts(0, L - 3.0, 2.0), cuts(0, L - 3.0, 2.0)[1:]):
                v.box(0.1, y1 - y0 - 0.02, 0.34, (sg * (W + 0.05), (y0 + y1) / 2, -T / 2 - 0.02), "concrete_dirty", c=0.015, uvrand=True)
        # ---------- reinforcing bars out of the break
        for k in range(34):
            x = lerp(-W + 0.3, W - 0.3, (k + rng.uniform(0.2, 0.8)) / 34)
            if rng.random() < 0.12:
                continue
            lift = abs(x) > 3.6
            v.rebar((x, end(x) - 0.12, -T * (0.35 if k % 2 else 0.72)), (rng.uniform(-0.3, 0.3), 1, rng.uniform(-0.55, -0.1) if not lift else rng.uniform(-0.3, 0.5)), rng.uniform(0.35, 1.25),
                    rng.uniform(0.3, 1.0), 0.017, "metal_rust", seg=4)
    # ---------- rails, bolted to the outside of the slab
    for sg in (-1, 1):
        stop = L - (6.2 if sg == m else 3.4)
        x = sg * (W - 0.12)
        for g in (v, c):
            with g.warp(bend):
                pts = [(x, y, 0.56) for y in cuts(-0.1, stop - 1.6, 1.0)]
                pts += [(x + sg * q * q * 0.6, stop - 1.6 + 1.5 * q, 0.56 - 0.35 * q * q) for q in (0.35, 0.7, 1.0)]
                parts.wbeam(g, pts, flip=sg > 0)
                for k, y in enumerate(cuts(0.4, stop - 0.8, 2.0)):
                    if (sg, k) == (-m, 5):
                        continue
                    parts.rail_post(g, x + sg * 0.02, y, 0.0, -sg, 0.72, "metal_rust", (rng.uniform(-2, 2) if g is v else 0, 0), 0.32)
        with v.warp(bend):
            for k in range(2):      # last posts, bent
                parts.rail_post(v, x, min(stop + 0.8 + k * 1.6, end(x) - 0.2), -0.02, -sg, 0.7, "metal_rust", (-20 - 25 * k, sg * (18 + 20 * k)), 0.1)
    # ---------- piers
    def pier(y, q):
        zt = level(y) - T - GD - 0.12
        with vc.at(0, y, 0):
            zc = zt - 1.25
            for g in (v, c):        # hammer head
                pr = [(-5.1, zt), (-5.1, zt - 0.55), (-2.95, zc), (2.95, zc), (5.1, zt - 0.55), (5.1, zt)]
                with g.at(0, 0.85, 0, rx=90):
                    if g is c:
                        g.plate(pr, 1.7, "concrete")
                    else:
                        with g.part():
                            g.slab(pr, 1.7, "concrete", step=1.0, z=1.7, c=0.05)
            for x in (-4.5, -2.25, 0, 2.25, 4.5):
                v.box(0.5, 0.6, 0.13, (x, 0, zt), "rubber" if x else "metal_dark_rust", base=True)
            H = zc + 17.6
            v.box(6.6, 1.95, H, (0, 0, -17.6), "concrete", base=True, c=0.09, step=1.25, taper=(0.86, 0.76))
            c.box(6.6, 1.95, H, (0, 0, -17.6), base=True, taper=(0.86, 0.76))
            vc.box(8.6, 3.6, 1.5, (0, 0, -17.6), "concrete_dirty", base=True, c=0.08, step=1.4)
            for z in cuts(-15.6, zc - 0.4, 2.45)[1:-1]:     # shuttering joints
                k = lerp(1, 0.86, (z + 17.6) / H)
                kk = lerp(1, 0.76, (z + 17.6) / H)
                for sg in (-1, 1):
                    v.box(6.5 * k, 0.02, 0.05, (0, sg * 1.95 / 2 * kk, z), "concrete_dirty", faces="yYzZ", dirt=0.5)
            # spalled places with the steel showing
            for k_ in range(4):
                x, z = rng.uniform(-2.3, 2.3), [zc - 1.2, zc - 4.6, zc - 8.5, -13.6][k_] + rng.uniform(-0.7, 0.7)
                rx_, rz_, sg = rng.uniform(0.45, 1.25), rng.uniform(0.4, 1.0), rng.choice((-1, 1))
                kk = 1.95 / 2 * lerp(1, 0.76, (z + 17.6) / H)
                tl = math.degrees(math.atan2(1.95 / 2 * 0.24, H))
                with v.facing((x, sg * kk, z), (0, sg), tilt=tl):
                    o = kit.blob(0, 0, rx_, rz_, sd * 5 + q * 7 + k_, 19, 0.75)
                    with v.part():
                        v.face([(a, 0.01, b) for a, b in o], "concrete_dirty", out=(0, 1, 0), dirt=0.6, wear=0.5)
                    inn = [w for w in linspace(-rx_, rx_, 7) if kit.inside((w, 0), o)]
                    for w in inn:
                        zz = [t for t in linspace(-rz_ * 1.5, rz_ * 1.5, 25) if kit.inside((w, t), o)]
                        if len(zz) > 5 and rng.random() < 0.7:
                            bow = rng.uniform(0.02, 0.14) if rng.random() < 0.3 else 0.0
                            v.tube([(w, 0.0, zz[0]), (w + rng.uniform(-0.03, 0.03), 0.015 + bow, (zz[0] + zz[-1]) / 2), (w, 0.0, zz[-1])], 0.016, 4, "metal_rust")
                    for t in (-rz_ * 0.35, rz_ * 0.4):
                        ww = [w for w in linspace(-rx_ * 1.5, rx_ * 1.5, 25) if kit.inside((w, t), o)]
                        if len(ww) > 5:
                            v.rod((ww[0], 0.012, t), (ww[-1], 0.012, t + rng.uniform(-0.05, 0.05)), 0.011, 4, "metal_rust")
                v.stain((x, sg * kk, z - rz_), (0.5 * rx_, 0.4, 1.6), 0.5)
            for k in range(7):
                v.stain((rng.uniform(-2.6, 2.6), rng.choice((-1, 1)) * 0.8, zc - rng.uniform(0, 1.5)), (0.35, 0.7, 2.6), rng.uniform(0.35, 0.65))
            v.stain((0, 0, -16.4), (5, 3, 1.6), 0.5)
    pier(6.4, 1)
    pier(17.6, 2)
    # ---------- abutment, mostly in the bank
    zt = -T - GD - 0.05
    vc.box(2 * W + 0.7, 1.7, 5.4, (0, 0.0, zt - 5.4), "concrete", base=True, c=0.06, step=1.3)
    vc.box(2 * W + 0.7, 0.35, GD + 0.2, (0, -0.68, zt), "concrete", base=True, c=0.03, step=1.3)
    for sg in (-1, 1):
        vc.box(0.45, 3.4, 4.6, (sg * (W + 0.42), -1.3, -4.9), "concrete", base=True, c=0.05, step=1.2)
    v.stain((0, 0.9, zt - 0.4), (6, 0.8, 1.2), 0.45)
    if not b_:      # the only warning anybody bothered to put up
        with vc.at(W + 0.95, 1.2, -0.1, rz=182, ry=2.5):
            for x in (-0.85, 0.85):
                vc.box(0.12, 0.12, 3.9, (x, -0.1, -1.4), "planks_dark", base=True, grain=(0, 0, 1))
            v.box(2.36, 0.05, 1.38, (0, 0, 1.72), "metal_dark_rust", c=0.012)
            v.sign("bridge_out", 2.3, 1.318, 0.028, 1.06, nx=2)
        c.box(2.3, 0.1, 1.4, (W + 0.95, 1.2, 1.6))
    else:           # a piece of road hangs on its last bars
        o = kit.ccw([(1.2, 0.0), (3.9, 0.2), (4.6, 1.5), (3.6, 2.9), (2.0, 2.6), (0.9, 1.4)])
        q = bend(Vector((0, end(3.0) - 0.05, -T)))
        with vc.at(0.4, q.y + 0.25, q.z - 0.55, rx=-66, ry=6, rz=-6):
            parts.closed_plate(v, o, T, 0.9, None, "asphalt", "concrete", "concrete_dirty", 3, 0.16, 5, edge=0.5, cap=(0.07, "asphalt"))
            parts.closed_plate(c, o, T, 0.9)
            for k in range(8):
                x = 1.6 + k * 0.3
                v.rebar((x, 0.1, -0.16), (0, -1, 0.35), 0.75, 0.5, 0.017, "metal_rust")
    with v.warp(bend):
        parts.rubble(v, [(-4.6, L - 5, 4.6, L - 2)], (0.03, 0.09), 9, ("concrete_dirty",), sd)
    return s
