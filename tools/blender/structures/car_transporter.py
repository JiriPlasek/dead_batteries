"""TWO BROTHERS CAR TRANSPORT, left with its tail down. Drive up from behind (-Y) over the upper deck and leave over the cab.
Origin on the ground in the middle: tail at y -7, lip at y 7, 4.4 m up, 21 degrees."""
import math

import kit
import parts
import ride
import saloon
from kit import Matrix, Vector, clamp, cuts, lerp, linspace, rad, smooth

IDS = ["car_transporter"]
TOE, LIP, TOP, ANG = -7.0, 7.0, 4.4, 21.0
HW = 1.68                       # half width of the sheet that is driven on
IN = 1.4                        # metres over which the bend fades in and out


def ride_line():
    """Bend over the first metres, then dead straight to the lip."""
    def make(L):
        k = rad(ANG) / (L - IN)
        kap = lambda s: k * ride.window(s, L, IN, IN) if s < L else 0.0
        a = ride.curve(kap, L, 0.02)[-1]
        rest = (LIP - TOE - a[1]) / math.cos(rad(ANG))
        return kap, L + rest, a[2] + rest * math.sin(rad(ANG))
    lo, hi = 3.0, 12.0
    for _ in range(40):
        m = (lo + hi) / 2
        if make(m)[2] > TOP:
            lo = m
        else:
            hi = m
    kap, S, _ = make(lo)
    return ride.curve(kap, S, 0.01), lo


LINE, BEND = ride_line()


def h_at(y):
    """Height of the ride above the ground."""
    lo, hi = 0.0, LINE[-1][0]
    for _ in range(40):
        m = (lo + hi) / 2
        if ride.pick(LINE, m)[1] + TOE < y:
            lo = m
        else:
            hi = m
    return ride.pick(LINE, lo)[2]


def pose(d, x=0.0):
    _, y, z, a = ride.pick(LINE, d)
    return (x, y + TOE, z + 0.03, 0, math.degrees(a), 0)


SHOTS = {"car_transporter": dict(views=[(-128, 12, 15.5, (0, 0.2, 1.7), 34), (42, 9, 15.5, (0, 0.6, 1.9), 34)], cars=[pose(7.6, 0.2)])}


def cab(v, c):
    """Forward control cab of the sixties: cream over red, one windscreen left, and so is the driver."""
    half = [(0.0, 5.0), (0.55, 5.0), (0.96, 5.0), (1.11, 5.04), (1.18, 5.17), (1.18, 5.45), (1.18, 5.95), (1.17, 6.42), (1.135, 6.62), (1.06, 6.80), (0.94, 6.88), (0.5, 6.94), (0.05, 6.95)]
    plan = half + [(-x, y) for x, y in reversed(half[1:])]
    n = len(plan)
    zs = [0.95, 1.12, 1.6, 1.68, 2.36, 2.44, 2.60, 2.71]
    MID = Vector((0, 5.95, 0))

    def P(k, z, off=0.0):
        x, y = plan[k % n]
        q = clamp((z - 1.6) / 0.85)
        roof = {2.60: 0.035, 2.71: 0.17}.get(z, 0.0) + (0.015 if z == 1.68 else 0.0)
        d = Vector((x, y - 5.95, 0))
        sx, sy = 1 - (0.055 * q + roof * 0.9 + off) / 1.18, 1 - (0.05 * q + roof + off) / 0.97
        yy = d.y * sy - (0.13 * q if d.y > 0.4 else 0.0)
        return Vector((d.x * sx, 5.95 + yy, z - (0.03 if roof and off else 0.0)))
    # which pieces of the window band are open: (first plan point, what fills it)
    win = {5: "ok", 6: "ok", 10: "gone", 11: "gone", 0: "ok", n - 1: "ok"}
    win[n - 7] = win[n - 6] = "gone"            # left door
    win[n - 12] = win[n - 11] = "ok"            # left half of the windscreen
    band_ = 3
    for off, sg in ((0.0, 1), (0.05, -1)):
        with v.part(b=0.5):
            for j in range(len(zs) - 1):
                for k in range(n):
                    if j == band_ and k in win:
                        continue
                    q = [P(k, zs[j], off), P(k + 1, zs[j], off), P(k + 1, zs[j + 1], off), P(k, zs[j + 1], off)]
                    m = (sum(q, Vector()) / 4 - MID)
                    m.z = 0.3 if j > 4 else 0.0
                    v.face(q, ("metal_red" if j < 2 else "metal_white_rust") if sg > 0 else "metal_dark_rust", out=m * sg, smooth=True, wear=[0, 0, 0.8, 0.8] if j == 1 and sg > 0 else 0.1, dirt=1.0 if sg > 0 else 0.75)
            top = [P(k, zs[-1], off) for k in range(n)]
            cen = Vector((0, 5.88, zs[-1] + 0.04 - off))
            for k in range(n):
                v.face([top[k], top[(k + 1) % n], cen], "metal_white_rust" if sg > 0 else "metal_dark_rust", out=(0, 0, sg), smooth=True)
    with v.part(b=0.3):
        a, b = zs[band_], zs[band_ + 1]
        for k in win:                            # edges of the openings, and the glass
            for z, o in ((a, 1), (b, -1)):
                v.face([P(k, z), P(k + 1, z), P(k + 1, z, 0.05), P(k, z, 0.05)], "rubber", out=(0, 0, o), wear=0.3)
            for q, nb in ((k, k - 1), (k + 1, k + 1)):
                if nb % n not in win:
                    e = (P(k, a) + P(k + 1, a)) / 2 - P(q, a)
                    v.face([P(q, a), P(q, b), P(q, b, 0.05), P(q, a, 0.05)], "rubber", out=e, wear=0.3)
            if win[k] == "ok":
                g = [P(k, a, 0.03), P(k + 1, a, 0.03), P(k + 1, b, 0.03), P(k, b, 0.03)]
                m = sum(g, Vector()) / 4 - MID
                m.z = 0
                v.face(g, "glass_dirty", out=m)
                v.face([p - m.normalized() * 0.006 for p in g], "glass_dirty", out=m * -1)
        v.face([Vector((x * 0.95, 5.95 + (y - 5.95) * 0.95, 1.0)) for x, y in plan], "iron_dark", out=(0, 0, 1), dirt=0.6)
        v.face([Vector((x * 0.95, 5.95 + (y - 5.95) * 0.95, 0.97)) for x, y in plan], "metal_dark_rust", out=(0, 0, -1), dirt=0.6)
    # broken glass still in the right half of the windscreen
    for k, (t, h) in enumerate(((0.05, 0.2), (0.3, 0.1), (0.62, 0.13), (0.9, 0.27))):
        q0, q1 = P(12, a, 0.03).lerp(P(10, a, 0.03), t - 0.05), P(12, a, 0.03).lerp(P(10, a, 0.03), min(1.0, t + 0.12))
        q2 = P(12, a, 0.03).lerp(P(10, a, 0.03), t + 0.02) + Vector((0, -0.02, h))
        v.face([q0, q1, q2], "glass_dirty", out=(0, 1, 0))
        v.face([q0, q1, q2], "glass_dirty", out=(0, -1, 0))
    # doors
    for s in (-1, 1):
        for y0, y1, z0, z1 in ((5.36, 5.375, 1.02, 2.42), (6.47, 6.485, 1.02, 1.62), (5.36, 6.48, 1.02, 1.035)):
            v.box(0.012, y1 - y0, z1 - z0, (s * (1.178 - 0.03 * (z1 > 2)), (y0 + y1) / 2, z0), "iron_dark", base=True, faces="xX", dirt=0.5)
        v.box(0.04, 0.15, 0.03, (s * 1.2, 5.5, 1.5), "chrome")
        v.box(0.34, 0.5, 0.04, (s * 1.02, 5.32, 0.62), "metal_plate", base=True)
        for y in (5.12, 5.52):
            v.bar((s * 1.0, y, 0.96), (s * 1.0, y, 0.62), 0.03, 0.03, "metal_dark_rust")
        with v.facing((s * 1.184, 5.92, 0), (s, 0)):
            v.sign("no_riders", 0.78, 0.457, 0, 1.08, nx=2)
        v.tube([(s * 1.12, 6.62, 2.3), (s * 1.34, 6.72, 2.32), (s * 1.36, 6.72, 1.95 if s > 0 else 2.12)], 0.011, 5, "metal_dark_rust")
        if s > 0:                                # the other mirror brought its seven years elsewhere
            v.box(0.17, 0.03, 0.3, (1.36, 6.7, 1.98), "iron_dark", c=0.008)
    # front
    v.box(1.16, 0.05, 0.42, (0, 6.935, 1.08), "iron_dark", base=True, faces="xXYzZ")
    for k in range(6):
        v.box(1.12, 0.025, 0.028, (0, 6.965, 1.115 + 0.066 * k), "chrome" if k != 3 else "metal_dark_rust", faces="xXYzZ")
    v.box(0.05, 0.03, 0.42, (0.0, 6.972, 1.08), "chrome", base=True, faces="xXY")
    for s in (-1, 1):
        with v.at(s * 0.84, 6.885, 1.26, rx=-90, m=None):
            if s > 0:
                v.lathe([(0.005, 0.02), (0.06, 0.028), (0.085, 0.02)][::-1], 12, "glass_dirty")
                v.lathe([(0.11, -0.03), (0.115, 0.03), (0.085, 0.035)], 12, "chrome", wear=0.4)
                v.lathe([(0.085, 0.019), (0.05, 0.004), (0.004, 0.002)], 12, "steel_brushed")
            else:
                v.lathe([(0.115, -0.03), (0.115, 0.02), (0.09, 0.02), (0.08, -0.05), (0.004, -0.06)], 12, "iron_dark")
    v.tube([(-0.84, 6.9, 1.24), (-0.86, 7.0, 1.12), (-0.83, 7.02, 0.98)], 0.008, 4, "rubber")
    with v.at(-0.83, 7.03, 0.93, rx=-120, rz=20):
        v.lathe([(0.005, 0.02), (0.06, 0.028), (0.085, 0.02)][::-1], 10, "glass_dirty")
        v.lathe([(0.03, -0.09), (0.085, 0.02)], 10, "chrome")
    v.sweep([(-0.03, -0.13), (0.03, -0.13), (0.045, 0.0), (0.03, 0.13), (-0.03, 0.13)], [(1.2, 6.45, 0.68), (1.17, 6.93, 0.68), (0.9, 7.05, 0.69), (-0.9, 7.06, 0.65), (-1.17, 6.94, 0.63), (-1.2, 6.46, 0.63)], "metal_white_rust", wear=0.7)
    with v.at(0.0, 7.085, 0.0, ry=1.2):
        v.box(1.3, 0.02, 0.39, (0, 0, 0.5), "metal_dark_rust", base=True)
        v.sign("oversize", 1.28, 0.3667, 0.012, 0.512, nx=2)
    with v.at(-0.86, 6.70, 2.47, rx=-24):          # sun visor
        v.sheet(1.72, 0.26, "metal_red", 0.01, 4, 1, lambda x, y: (x, y + 0.1 * (1 - ((x - 0.86) / 0.86) ** 2), -0.05 * ((x - 0.86) / 0.86) ** 2), wear=0.9)
    for x in (-0.6, 0.0, 0.6):
        if x < 0.5:
            v.box(0.09, 0.05, 0.05, (x, 6.6, 2.72), "plastic_orange", base=True, c=0.01)
    for x, r in ((-0.55, 24), (0.35, -8)):      # wipers
        with v.at(x, 6.87, 1.7, rx=9, ry=r):
            v.box(0.012, 0.012, 0.5, (0, 0.012, 0), "iron_dark", base=True)
    c.box(2.36, 1.95, 1.72, (0, 5.97, 0.95), base=True, taper=(0.92, 0.86))
    c.box(2.36, 0.62, 0.3, (0, 6.77, 0.52), base=True)
    # what the driver sits on, and the driver
    v.box(2.0, 0.5, 0.3, (0, 5.42, 1.02), "fabric", base=True)
    v.box(2.0, 0.12, 0.62, (0, 5.14, 1.3), "fabric", base=True)
    v.box(0.56, 1.0, 0.42, (0, 6.2, 1.0), "metal_dark_rust", base=True)
    v.box(2.0, 0.16, 0.16, (0, 6.62, 1.48), "iron_dark", base=True)
    x = 0.55
    v.rod((x, 6.6, 1.35), (x, 6.3, 1.62), 0.02, 5, "iron_dark")
    v.torus(0.21, 0.014, (x, 6.28, 1.64), 12, 4, "iron_dark", axis=(0, -0.75, 0.66))
    bone = "plastic_white"
    v.box(0.4, 0.2, 0.5, (x, 5.42, 1.3), "fabric", base=True, taper=(1.05, 0.8), dirt=0.8)
    for s in (-1, 1):
        v.tube([(x + s * 0.2, 5.44, 1.72), (x + s * 0.3, 5.68, 1.48), (x + s * 0.17, 6.12, 1.7)], 0.055, 5, "fabric")
        v.rod((x + s * 0.18, 6.08, 1.69), (x + s * 0.15, 6.26, 1.79), 0.02, 4, bone)
    v.rod((x, 5.44, 1.76), (x + 0.01, 5.48, 1.9), 0.03, 5, bone)
    with v.at(x + 0.02, 5.56, 1.97, rx=-14, rz=-12, ry=9):
        v.ball(0.105, (0, -0.02, 0), 9, 6, bone, 1.02)
        v.box(0.105, 0.09, 0.07, (0, 0.06, -0.1), bone, c=0.015)
        for s in (-1, 1):
            v.box(0.05, 0.03, 0.045, (s * 0.042, 0.082, 0.0), "iron_dark", c=0.01, faces="xXYzZ")
        v.lathe([(0.118, 0.045), (0.115, 0.09), (0.004, 0.13)], 9, "metal_red")
        v.box(0.17, 0.12, 0.012, (0, 0.14, 0.045), "metal_red")


def BUILD(_):
    s = kit.Structure("car_transporter", seed=401, reach=2.2, rise=0.45)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    parts.CH = 0
    fr = ride.straight_frames(LINE, 0, 0.45, TOE, 0.0)
    ride.dive(fr, 0.02, 0.07, 3)
    m = len(fr)
    S = fr[-1].s
    N = fr[-1].n
    at = lambda q: min(range(m), key=lambda i: abs(fr[i].s - q))
    # ------------------------------------------------------------------ what is driven on
    ws = [-HW, -1.5, -0.96, -0.42, 0.0, 0.42, 0.96, 1.5, HW]
    mats = lambda i, j: "metal_dark_rust" if j in (0, 7) else "metal_grate" if j in (3, 4) else "metal_plate"
    rub = lambda w, q: clamp(0.75 * math.exp(-((abs(w) - 0.96) / 0.4) ** 2) + 0.2 * kit.fbm((w, q * 0.4, 2.0), 1.0, 3, 8), 0, 0.85)
    P = ride.deck(v, c, fr, ws, 0.05, "metal_plate", "sheet", mats=mats, under="metal_dark_rust", side="metal_dark_rust", panel=(5, 8), cth=0.16, wear=rub)
    print("RIDE car_transporter", ride.facets(P, m, 9), "bend", round(BEND, 2), "tail", round(fr[0].p.y, 2), "lip", tuple(round(q, 2) for q in fr[-1].p), "deg", ANG)
    for i in range(5, m - 2, 5):                                # weld seams between the sheets
        f = fr[i]
        for w0, w1 in ((-HW, -0.42), (0.42, HW)):
            a, b = f.at(w0, 0.003), f.at(w1, 0.003)
            v.face([a - f.t * 0.012, b - f.t * 0.012, b + f.t * 0.012, a + f.t * 0.012], "iron_dark", out=f.n, dirt=0.6)
    for k, (q0, q1, w) in enumerate(((3.2, 9.8, 0.9), (4.0, 11.6, -0.98))):       # rubber of those who tried
        ride.picture(v, [f for f in fr if q0 <= f.s <= q1], "skid_dark", w - 0.42, w + 0.42, q0, q1, 0.004, 1)
    # ------------------------------------------------------------------ frame of the deck
    idx = sorted(set(list(range(0, at(BEND) + 1, 2)) + list(range(at(BEND), m, 3)) + [m - 1]))
    for sg in (-1, 1):
        v.sweep([(-0.06, -0.24), (0.06, -0.24), (0.06, 0.03), (-0.06, 0.03)], [fr[i].at(sg * 1.75, -0.07 * (1 - smooth(0.4, 2.2, fr[i].s))) for i in idx], "metal_yellow_rust", ups=[fr[i].n for i in idx], wear=0.6, uvrand=True)
        # rail: a wall for the wheels, a handrail for the eyes
        q0, q1 = 2.4, S - 0.45
        run = [i for i in range(m) if q0 - 0.3 <= fr[i].s <= q1 + 0.3]
        H = lambda i: 0.05 + 0.42 * smooth(q0, q0 + 1.5, fr[i].s)
        with c.part():
            R = [[fr[i].at(sg * 1.70, -0.1), fr[i].at(sg * 1.82, -0.1), fr[i].at(sg * 1.82, H(i)), fr[i].at(sg * 1.70, H(i))] for i in run]
            cen = lambda r: sum(r, Vector()) / 4
            for a, b in zip(R, R[1:]):
                for k in range(4):
                    j = (k + 1) % 4
                    q = [a[k], b[k], b[j], a[j]]
                    c.face(q, out=sum(q, Vector()) / 4 - (cen(a) + cen(b)) / 2)
            c.face(R[0], out=(0, -1, 0))
            c.face(R[-1], out=(0, 1, 0))
        bent = lambda q: (0.34 * math.exp(-((q - 10.4) / 0.8) ** 2) if sg > 0 else 0.1 * math.exp(-((q - 7.2) / 0.6) ** 2))
        ax = [i for i in range(m) if q0 + 0.6 <= fr[i].s <= q1][::2]
        for h, r in ((0.45, 0.028), (0.24, 0.02)):
            pts = [fr[i].at(sg * (1.76 + bent(fr[i].s) * h / 0.45), h - 0.35 * bent(fr[i].s)) for i in ax]
            if h > 0.4:
                pts = [fr[ax[0]].at(sg * 1.76, 0.0) - fr[ax[0]].t * 0.55, fr[ax[0]].at(sg * 1.76, 0.3) - fr[ax[0]].t * 0.24] + pts + [fr[ax[-1]].at(sg * 1.76, 0.0) + fr[ax[-1]].t * 0.12]
            v.tube(pts, r, 6, "metal_yellow_rust", wear=0.5)
        for k, i in enumerate(ax[1::2]):
            f = fr[i]
            v.bar(f.at(sg * 1.76, 0.0), f.at(sg * (1.76 + bent(f.s)), 0.44 - 0.35 * bent(f.s)), 0.05, 0.05, "metal_yellow_rust", up=f.t)
    for i in range(at(5.4), m - 2, 3):                          # cross members, seen from below
        v.bar(fr[i].at(-1.7, -0.11), fr[i].at(1.7, -0.11), 0.07, 0.12, "metal_dark_rust", up=fr[i].n, caps=False)
    a, b = fr[at(4.8)], fr[-1]
    for w in (-0.72, 0.72):
        v.bar(a.at(w, -0.2), b.at(w, -0.2), 0.1, 0.2, "metal_yellow_rust", up=N, step=1.6)
    v.bar(b.at(-1.81, -0.12) - b.t * 0.05, b.at(1.81, -0.12) - b.t * 0.05, 0.1, 0.26, "metal_yellow_rust", up=N, step=0.7, wear=1.0)
    for w in (-1.6, 1.6):                                       # marker lamps
        v.box(0.12, 0.05, 0.07, tuple(b.at(w, -0.13) + b.t * 0.02), "plastic_orange", c=0.012)
    # ------------------------------------------------------------------ the tail: two wedges that fold up, when they still fold
    i1 = at(4.95)
    ys = [fr[i].p.y for i in range(2, i1 + 1)]
    SIDE = lambda x: Matrix(((0, 0, 1, x), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # local x along the lorry, y up, z to the right
    edge = [(f.p.y, f.p.z - 0.045) for f in fr[2:i1 + 1]]
    ye = edge[-1][0]
    out = [(ye, 0.05)] + edge[::-1][:-1] + [(edge[0][0], 0.03)] if edge[0][1] > 0.03 else [(ye, 0.05)] + edge[::-1]
    out = [p for p in out if p[1] >= 0.03]
    for x in (-1.63, -0.5, 0.48, 1.61):
        holes = [kit.circle(r, 10, y, (h_at(y) + 0.02) / 2) for y, r in ((ye - 0.42, 0.21), (ye - 1.0, 0.16), (ye - 1.5, 0.115), (ye - 1.94, 0.08))]
        with v.at(m=SIDE(x)):
            v.plate(out, 0.02, "metal_yellow_rust", holes=holes, wear=0.8)
    with c.at(m=SIDE(-1.66)):
        c.plate([(ye, -0.2)] + [(y, z - 0.03) for y, z in edge[::-1]] + [(edge[0][0], -0.2)], 3.32)
    f = fr[i1]
    v.rod(f.at(-1.72, -0.2), f.at(1.72, -0.2), 0.045, 8, "metal_dark_rust")               # hinge
    for w in (-1.3, -0.7, 0.7, 1.3):
        v.box(0.2, 0.18, 0.24, tuple(f.at(w, -0.22)), "metal_yellow_rust")
    # ------------------------------------------------------------------ chassis and lower deck
    for x in (-0.44, 0.44):
        v.channel((x, -2.3, 0.66), (x, 6.75, 0.66), 0.09, 0.26, 0.02, "metal_dark_rust", flip=x > 0, step=1.5)
    for y in (-2.25, -0.37, 1.2, 3.2, 4.85, 6.5):
        v.box(0.86, 0.1, 0.18, (0, y, 0.57), "metal_dark_rust", base=True)
    D = 0.86
    for k in range(9):
        x = -1.24 + 0.31 * k
        if k == 6:
            continue
        y1 = 4.82 if k != 2 else 3.4
        v.board((x, 0.42 + rng.uniform(-0.04, 0.04), D - 0.022), (x, y1, D - 0.022 + (0.0 if k != 2 else -0.05)), 0.29, 0.044, "planks_dark", seg=4, jag=(0.0, 0.18 if k == 2 else 0.0))
    for y in (0.5, 1.7, 2.9, 4.1, 4.78):
        v.bar((-1.4, y, D - 0.09), (1.4, y, D - 0.09), 0.07, 0.09, "metal_dark_rust", caps=False)
    for x in (-1.44, 1.44):
        v.box(0.08, 4.5, 0.2, (x, 2.62, D - 0.17), "metal_yellow_rust", base=True, step=1.1)
    c.box(2.96, 4.5, 0.42, (0, 2.62, D - 0.42), base=True)
    c.box(1.1, 9.1, 0.36, (0, 2.2, 0.46), base=True)
    # ------------------------------------------------------------------ uprights and rams
    for n_, y in enumerate((1.05, 2.95, 4.72)):
        zt = h_at(y) - 0.24
        q = fr[min(range(m), key=lambda i: abs(fr[i].p.y - y))]
        for sg in (-1, 1):
            vc.box(0.13, 0.18, zt - 0.5, (sg * 1.56, y, 0.5), "metal_yellow_rust", base=True, step=0.8)
            v.box(0.24, 0.3, 0.12, (sg * 1.52, y, 0.52), "metal_dark_rust", base=True)
            if n_ != 1:
                z0, z1 = 0.62, zt - 0.02
                k = z0 + (z1 - z0) * 0.55
                v.rod((sg * 1.56, y + 0.22, z0), (sg * 1.56, y + 0.22, k), 0.06, 8, "metal_red")
                v.rod((sg * 1.56, y + 0.22, k), (sg * 1.56, y + 0.22, z1), 0.032, 8, "steel")
        v.bar(Vector((-1.7, y, zt)), Vector((1.7, y, zt)), 0.13, 0.17, "metal_yellow_rust", up=N, step=1.2)
    v.bar((1.56, 1.1, 0.72), (1.56, 2.9, h_at(2.95) - 0.4), 0.05, 0.05, "metal_dark_rust")
    v.bar((-1.56, 3.0, 0.72), (-1.56, 4.65, h_at(4.72) - 0.4), 0.05, 0.05, "metal_dark_rust")
    # ------------------------------------------------------------------ wheels
    for sg in (-1, 1):
        for y, w in ((-0.98, 0.42), (0.12, 0.42), (5.95, 0.28)):
            x = sg * (1.14 if w > 0.3 else 1.0)
            z = 0.43
            with v.at(x, y, z, ry=90 * sg):
                r = 0.5
                pr = [(0.27, -w / 2 + 0.05), (0.36, -w / 2), (0.46, -w / 2), (r, -w / 2 + 0.05), (r, -0.02), (r - 0.05, 0.0), (r, 0.02), (r, w / 2 - 0.05), (0.46, w / 2), (0.36, w / 2), (0.27, w / 2 - 0.05)]
                if w < 0.3:
                    pr = pr[:4] + pr[7:]
                v.lathe(pr, 16, "rubber", wear=0.12)
                if (sg, y) != (1, -0.98):
                    v.lathe([(0.28, w / 2 - 0.06), (0.25, w / 2 - 0.1), (0.13, w / 2 - 0.12), (0.11, w / 2 - 0.02), (0.004, w / 2 - 0.01)], 12, "metal_red", wear=0.3)
                else:
                    v.lathe([(0.28, w / 2 - 0.06), (0.25, w / 2 - 0.1), (0.16, -0.05), (0.09, 0.0), (0.004, 0.02)], 12, "metal_dark_rust")
            c.cyl(0.5, w, (x - w / 2, y, z), 12, axis=(1, 0, 0))
        path = [(-1.62, 0.72), (-1.55, 0.95), (-1.32, 1.05), (-0.43, 1.07), (0.46, 1.05), (0.68, 0.95), (0.75, 0.74)]       # mud guards
        w = [0.0]
        for (y0, z0), (y1, z1) in zip(path, path[1:]):
            w.append(w[-1] + math.hypot(y1 - y0, z1 - z0))
        with v.part(uvrand=True):
            for k in range(len(path) - 1):
                (y0, z0), (y1, z1) = path[k], path[k + 1]
                nn = Vector((0, -(z1 - z0), y1 - y0)).normalized()
                x0, x1 = sg * 0.9, sg * 1.4
                for d, o in ((0.0, 1), (0.012, -1)):
                    q = [(x0, y0 - nn.y * d, z0 - nn.z * d), (x1, y0 - nn.y * d, z0 - nn.z * d), (x1, y1 - nn.y * d, z1 - nn.z * d), (x0, y1 - nn.y * d, z1 - nn.z * d)]
                    v.face(q, "metal_white_rust" if o > 0 else "metal_dark_rust", out=nn * o, wear=0.4, smooth=True)
        v.box(0.02, 0.05, 0.42, (sg * 1.12, -1.66, 0.36), "rubber", base=True) if sg < 0 else None
        for y in (6.52, 5.38):
            v.box(0.34, 0.02, 0.42, (sg * 1.0, y, 0.54), "metal_dark_rust", base=True)
    v.rod((-1.1, -0.98, 0.43), (1.1, -0.98, 0.43), 0.07, 8, "metal_dark_rust")
    v.rod((-1.1, 0.12, 0.43), (1.1, 0.12, 0.43), 0.07, 8, "metal_dark_rust")
    v.rod((-1.0, 5.95, 0.43), (1.0, 5.95, 0.43), 0.06, 8, "metal_dark_rust")
    # ------------------------------------------------------------------ hung on the chassis
    v.cyl(0.25, 0.95, (1.08, 3.6, 0.42), 12, "metal_grey", axis=(0, 1, 0), c=0.03)
    for y in (3.8, 4.35):
        v.box(0.03, 0.05, 0.54, (0.82, y, 0.16), "metal_dark_rust", base=True)
    v.box(0.42, 1.0, 0.4, (-1.12, 2.0, 0.24), "metal_red", base=True, c=0.012)
    v.box(0.012, 0.07, 0.09, (-1.335, 2.0, 0.42), "chrome")
    parts.tyre(v, 0.46, 0.24, (-1.05, 3.55, 0.42), (0.15, 0, 1), 14, rim="metal_dark_rust")
    v.tube([(1.0, 4.88, 0.6), (1.0, 4.88, 2.86), (1.03, 4.84, 3.0), (1.12, 4.74, 3.08)], 0.055, 8, "metal_dark_rust")
    for x, y, L in ((1.76, 3.7, 0.9), (1.76, 3.95, 0.7), (-1.76, 5.2, 1.1), (-1.76, 2.1, 0.6)):       # chains
        parts.chain(v, (x, y, h_at(y) - 0.2), (x + 0.03, y + 0.02, h_at(y) - 0.2 - L))
        v.tube([(x + 0.03, y + 0.02, h_at(y) - 0.18 - L), (x + 0.03, y + 0.07, h_at(y) - 0.27 - L), (x + 0.03, y - 0.03, h_at(y) - 0.29 - L)], 0.014, 4, "metal_dark_rust")
    # ------------------------------------------------------------------ name boards on the rails
    for sg in (-1, 1):
        q = fr[at(7.6 if sg > 0 else 9.6)]
        o = q.at(sg * 1.80, 0.26)
        up = q.n
        y = q.b * sg
        x = y.cross(up)
        with v.at(m=Matrix.Translation(o) @ Matrix((x, y, up)).transposed().to_4x4()):
            v.box(4.44, 0.02, 0.56, (0, 0, 0), "metal_dark_rust", step=0.9)
            v.sign("two_brothers", 4.4, 0.55, 0.012, -0.275, nx=6)
    cab(v, c)
    # ------------------------------------------------------------------ the last customer
    with v.at(-0.03, 2.44, D - 0.23, rz=181.5):
        saloon.saloon(v, 21, "metal_blue", "metal_blue", "metal_blue", inside="iron_dark", trim="metal_dark_rust", hood="shut", boot="shut", gone=("RL",), wheels="none", sag=0.05, glass=False, lamps="glass_dirty")
    with c.at(0, 2.44, D - 0.23):
        c.box(1.74, 4.56, 0.66, (0, 0, 0.26), base=True)
        c.box(1.56, 2.2, 0.46, (0, 0.2, 0.92), base=True, taper=(0.8, 0.52))
    parts.tyre(v, 0.31, 0.18, (1.12, 0.78, D + 0.09), (0, 0, 1), 12)
    # ------------------------------------------------------------------ dirt
    for k in range(16):
        q = fr[rng.randrange(4, m - 1)]
        v.stain(tuple(q.at(rng.uniform(-1.6, 1.6))), (rng.uniform(0.3, 0.8), rng.uniform(0.4, 1.4), 0.3), rng.uniform(0.15, 0.4))
    for sg in (-1, 1):
        for y in (-0.98, 0.12, 5.95):
            v.stain((sg * 1.1, y, 0.1), (0.5, 0.7, 0.5), 0.35)
    v.stain((0.2, 6.2, 0.6), (0.8, 0.8, 0.5), 0.4)
    return s
