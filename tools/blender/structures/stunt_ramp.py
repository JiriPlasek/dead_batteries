"""Kickers left behind by Reckless Randy. Drive up toward +Y."""
import math

import kit
import parts
import ride
from kit import Vector, cuts, lerp, linspace, rad

IDS = ["stunt_ramp", "stunt_ramp_big"]
SHOTS = {
    "stunt_ramp": dict(views=[(-128, 13, 15.5, (0, 0.2, 1.3), 34), (34, 7, 14.5, (0, 0.2, 1.4), 34)], cars=[(-0.2, 0.2, 0.86, 0, 18.5, 0), (4.9, 2.8, 0, 30)]),
    "stunt_ramp_big": dict(views=[(-128, 12, 25, (0, 0.2, 2.5), 34), (34, 7, 23, (0, 0.6, 2.7), 34)], cars=[(0.6, 1.0, 2.0, 0, 26.0, 0), (6.6, 4.8, 0, 30)]),
}
SPEC = {"stunt_ramp": (3.0, 2.6, 32.0, 2.4, 0.8), "stunt_ramp_big": (4.0, 5.5, 40.0, 4.0, 1.6)}      # half width, height, angle, curve-in, curve-out


def BUILD(i):
    big = i.endswith("big")
    W, H, ANG, LIN, LOUT = SPEC[i]
    s = kit.Structure(i, seed=131 + big, reach=2.2 + big, rise=0.4)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    line = ride.ramp(H + 0.03, ANG, LIN, LOUT)
    L = line[-1][1]
    y0 = -L / 2
    n = max(16, int(round(line[-1][0] / 0.4)))
    fr = ride.straight_frames(line, 0, line[-1][0] / n + 1e-6, y0, 0.0)
    ride.dive(fr)
    ws = linspace(-W, W, int(2 * W / 0.99) + 1) if not big else linspace(-W, W, 9)
    per = 3
    odd = {(rng.randrange(len(fr) // per + 1), rng.randrange(3)) for _ in range(5 + 4 * big)}
    ncol = 2

    def mats(a, b):
        return "planks_raw" if (a // per, b // ncol) in odd else "plywood"
    P = ride.deck(v, c, fr, ws, 0.05, "plywood", "sheet", mats, under="plywood", side="plywood", panel=(per, ncol), cth=0.12, grid_under=4, wear=0.2)
    print("RIDE", i, ride.facets(P, len(fr), len(ws)), "top", round(fr[-1].p.z, 2), "length", round(L, 2))
    ride.seams(v, fr, ws, range(per, len(fr) - 1, per), ws[ncol:-1:ncol], 0.016)
    sk = 1.0 if not big else 1.05
    ride.picture(v, fr, "skid", 0.25 - sk, 0.25 + sk, fr[len(fr) // 3].s, fr[-1].s, 0.005, 2)
    ride.picture(v, fr, "skid", -W * 0.55 - sk, -W * 0.55 + sk, fr[len(fr) // 2].s, fr[-1].s, 0.006, 2)
    for w in (-W + 0.16, W - 0.16):             # painted edge
        ride.ribbon(v, fr, w - 0.07, w + 0.07, 0.003, "plaster_white", 0.6, every=lambda k: k % 7 != 3)
    for f in fr[per::per]:                       # nail rows
        for w in linspace(-W + 0.4, W - 0.4, 9):
            if rng.random() < 0.7:
                v.bolt(f.at(w, 0.002) + f.t * 0.06, f.n, 0.014, 0.004, "metal_dark_rust")

    def zd(y):
        """Height of the deck above a place on the ground."""
        for a, b in zip(fr, fr[1:]):
            if a.p.y <= y <= b.p.y:
                return lerp(a.p.z, b.p.z, (y - a.p.y) / (b.p.y - a.p.y))
        return fr[-1].p.z if y > 0 else 0.0
    # ---------- frame: posts, joists, braces
    ys = [y for y in linspace(y0 + 0.4, -y0 - 0.12, 7 if not big else 10) if zd(y) > 0.3]
    xs = linspace(-W + 0.08, W - 0.08, 4 if not big else 5)
    for x in xs:
        for a, b in zip(fr[3::3], fr[6::3]):
            v.bar(a.at(x, -0.12), b.at(x, -0.12), 0.07, 0.14, "planks_dark", up=a.n, ext=0.02)
        for k, y in enumerate(ys):
            h = zd(y) - 0.18
            if h < 0.12:
                continue
            edge = abs(x) > W - 0.2
            v.box(0.1, 0.1, h + 0.1, (x + (0 if edge else rng.uniform(-0.04, 0.04)), y, -0.1), "planks_dark" if k % 3 else "planks_raw", base=True, uvrand=True, grain=(0, 0, 1))
            if edge or k == len(ys) - 1:
                c.box(0.12, 0.12, h + 0.2, (x, y, -0.2), base=True)
        for k in range(len(ys) - 1):
            za, zb = zd(ys[k]) - 0.2, zd(ys[k + 1]) - 0.2
            if zb > 0.9 and rng.random() < 0.85:
                v.board((x + 0.06, ys[k], 0.1), (x + 0.06, ys[k + 1], zb - 0.05), 0.12, 0.025, "planks_raw", up=(1, 0, 0))
    yb = ys[-1]
    zt = zd(yb) - 0.2
    for z in ([0.35, zt * 0.55, zt - 0.12] if not big else [0.35, zt * 0.36, zt * 0.68, zt - 0.12]):
        v.board((-W, yb + 0.065, z), (W, yb + 0.065, z + rng.uniform(-0.05, 0.05)), 0.16, 0.03, "planks_dark", up=(0, 1, 0), seg=3)
    for a, b in zip(xs, xs[1:]):
        v.board((a, yb + 0.09, 0.15), (b, yb + 0.09, zt - 0.1), 0.13, 0.025, "planks_raw", up=(0, 1, 0))
        if big:
            v.board((b, yb - 0.07, 0.15), (a, yb - 0.07, zt - 0.1), 0.13, 0.025, "planks_raw", up=(0, 1, 0))
    # ---------- sides: upright boards, his name across them
    for sg in (-1, 1):
        y = y0 + 0.75
        k = 0
        while y < -y0 - 0.06:
            w = 0.215
            z0, z1 = zd(y), zd(y + w)
            top = min(z0, z1) - 0.015
            k += 1
            if top > 0.1 and not (k > 6 and rng.random() < 0.05):
                v.board((sg * (W + 0.02), y + w / 2, -0.06 + rng.uniform(-0.03, 0.03)), (sg * (W + 0.02), y + w / 2, top), w - 0.008, 0.026, "planks_blue" if rng.random() < 0.06 else "planks_dark", up=(sg, 0, 0),
                        jag=(0.05 if rng.random() < 0.3 else 0, 0))
            y += w
        a, b = y0 + L * (0.4 if big else 0.36), -y0 - 0.12
        nn = 14
        with v.part():
            for q in range(nn):
                ya, yb_ = lerp(a, b, q / nn), lerp(a, b, (q + 1) / nn)
                pts = []
                for yy, top in ((ya, 0), (yb_, 0), (yb_, 1), (ya, 1)):
                    h = zd(yy)
                    pts.append((sg * (W + 0.045), yy, h * (0.13 if not top else 0.86)))
                u0, u1 = (q / nn, (q + 1) / nn) if sg > 0 else (1 - q / nn, 1 - (q + 1) / nn)
                v.face(pts, "sign_randy", [(u0, 0), (u1, 0), (u1, 1), (u0, 1)], out=(sg, 0, 0))
        with c.part():      # closed side, one plate
            lo = lambda y_: (y_, -0.2)
            hi = lambda y_: (y_, zd(y_) - 0.1)
            q0, q1 = sg * W, sg * (W - 0.05)
            for y1, y2 in zip(ys, ys[1:]):
                for f0, f1 in ((lo, lo), (hi, hi)):
                    c.face([(q0, *f0(y1)), (q0, *f0(y2)), (q1, *f1(y2)), (q1, *f1(y1))])
                c.face([(q0, *lo(y1)), (q0, *lo(y2)), (q0, *hi(y2)), (q0, *hi(y1))], out=(sg, 0, 0))
                c.face([(q1, *lo(y1)), (q1, *lo(y2)), (q1, *hi(y2)), (q1, *hi(y1))], out=(-sg, 0, 0))
            for y_ in (ys[0], ys[-1]):
                c.face([(q0, *lo(y_)), (q0, *hi(y_)), (q1, *hi(y_)), (q1, *lo(y_))])
    # ---------- show business: poles with what is left of the flags, drums, bales
    for sg in (-1, 1):
        x, y = sg * (W + 0.12), -y0 - 0.25
        hh = H + (1.7 if not big else 2.3)
        v.tube([(x, y, 0), (x + sg * 0.02, y, hh * 0.6), (x + sg * 0.12, y + 0.05, hh)], 0.03, 6, "metal_white_rust")
        with v.at(x + sg * 0.12, y + 0.05, hh - 0.08, rz=0 if sg > 0 else 180), v.part():
            us = linspace(0, 1, 7)
            for back in (False, True):
                v.grid(lambda u, w: ((0.02 + u * 1.2) * 1.0, 0.09 * math.sin(u * 6 + sg) * u - (0.004 if back else 0), -w * 0.62 * (1 - 0.62 * u) - 0.2 * u * u - 0.05 * math.sin(u * 9)), us, linspace(0, 1, 4),
                       "plastic_red" if sg > 0 else "fabric", smooth=True, flip=back, skip=lambda u, w: u > 0.6 and w > 0.6)
    parts.drum(v, -W - 0.75, y0 + 1.3, 0, "metal_red")
    parts.drum(c, -W - 0.75, y0 + 1.3, 0)
    parts.drum(v, W + 0.8, y0 + 1.1, 0, "metal_yellow_rust")
    parts.drum(c, W + 0.8, y0 + 1.1, 0)
    for k in range(3):
        parts.tyre(v, 0.38, 0.22, (W + 0.75 + 0.03 * k, y0 + 2.1, 0.11 + 0.215 * k), (0.02 * k, 0.01, 1), 14)
    c.cyl(0.38, 0.65, (W + 0.78, y0 + 2.1, 0), 10)
    if big:
        for k, (x, y, r) in enumerate(((-W - 0.9, 3.0, 12), (-W - 0.85, 4.4, -6), (-W - 0.9, 3.7, 40))):
            with vc.at(x, y, 0.5 if k == 2 else 0, rz=r):
                vc.box(0.62, 1.15, 0.5, (0, 0, 0), "fabric", base=True, c=0.05, step=0.4)
                for yy in (-0.25, 0.25):
                    v.box(0.64, 0.03, 0.52, (0, yy, -0.01), "metal_dark_rust", base=True)
    for k in range(6 + 4 * big):
        x, y, a, q = rng.uniform(-W + 0.4, W - 1.6), -y0 - rng.uniform(-0.25, 1.9), rng.uniform(-0.45, 0.45), rng.uniform(0.6, 1.5)
        v.board((x, y, 0.03), (x + math.cos(a) * q, y + math.sin(a) * q, 0.04), 0.16, 0.025, "planks_raw", jag=(0.05, 0.2))
    v.stain((0, y0 + 0.4, 0), (W, 1.2, 0.5), 0.4)
    return s
