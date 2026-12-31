"""Left wall: lit glass case, coats over a radiator, the rack of cartons. Right wall: workbench, paint, more kits, a beer sign."""
import math
import random

from common import *  # noqa: F401,F403
import common as K
import kit
import parts
import plan as L
import back


# ---------------------------------------------------------------- finished models for the case, all facing +X, standing on z = 0

def m_ship(g, Ln, hull="room_metal_dark", up="room_ivory", funnels=2, seed=1):
    B, H = Ln * 0.13, Ln * 0.07
    n = 9
    st = [(-Ln / 2 + Ln * i / n) for i in range(n + 1)]

    def w(x):
        t = (x + Ln / 2) / Ln
        return B / 2 * min(1, (1 - t) * 3.2 + 0.02) ** 0.6 * min(1, t * 5 + 0.55)

    def z(x):
        t = (x + Ln / 2) / Ln
        return H * (0.85 + 0.45 * max(0, t - 0.7) / 0.3 * 0.9 + 0.1 * max(0, 0.15 - t) / 0.15)
    with g.part():
        for a, b in zip(st, st[1:]):
            for s in (-1, 1):
                g.face([(a, s * w(a) * 0.72, 0), (b, s * w(b) * 0.55, 0), (b, s * w(b), z(b)), (a, s * w(a), z(a))], hull, out=(0, s, -0.2), smooth=True, wear=0.3)
            g.face([(a, -w(a), z(a) - 0.001), (b, -w(b), z(b) - 0.001), (b, w(b), z(b) - 0.001), (a, w(a), z(a) - 0.001)], "room_wood", out=(0, 0, 1))
        a = st[0]
        g.face([(a, -w(a) * 0.72, 0), (a, w(a) * 0.72, 0), (a, w(a), z(a)), (a, -w(a), z(a))], hull, out=(-1, 0, 0))
    zz = H * 0.85
    for k, (l_, w_, h_) in enumerate(((0.42, 0.62, 0.034), (0.34, 0.52, 0.030), (0.20, 0.42, 0.028))):
        g.box(Ln * l_, B * w_, Ln * h_, (-Ln * 0.04 + Ln * 0.03 * k, 0, zz + Ln * h_ / 2), up, c=0.001)
        zz += Ln * h_
    for i in range(funnels):
        with g.at(-Ln * 0.10 + i * Ln * 0.11, 0, zz - Ln * 0.02, ry=-8):
            g.cyl(Ln * 0.018, Ln * 0.075, (0, 0, 0), 10, "room_red")
            g.cyl(Ln * 0.0185, Ln * 0.014, (0, 0, Ln * 0.062), 10, "room_black")
    for x in (-0.30, 0.24):
        g.rod((Ln * x, 0, zz * 0.6), (Ln * x, 0, zz + Ln * 0.13), 0.0012, 4, "room_wood")
        g.rod((Ln * x, 0, zz + Ln * 0.13), (Ln * (x + 0.2 if x < 0 else 0.48), 0, H * 1.2), 0.0004, 3, "room_black", caps=False)
    g.box(Ln * 0.86, B * 1.7, 0.012, (0, 0, -0.012), "room_mahogany", c=0.003)
    for s in (-1, 1):
        g.box(0.006, B * 0.8, 0.014, (s * Ln * 0.25, 0, -0.002), "room_brass")


def m_tank(g, Ln, mat="room_green"):
    k = Ln
    g.box(k * 0.78, k * 0.40, k * 0.13, (0, 0, k * 0.17), mat, c=k * 0.012)
    for s in (-1, 1):
        o = [(k * (-0.44), k * 0.12), (-k * 0.34, k * 0.02), (k * 0.32, k * 0.02), (k * 0.46, k * 0.13), (k * 0.42, k * 0.19), (-k * 0.42, k * 0.19)]
        with g.at(0, s * k * 0.21, 0, rx=90):
            g.plate(o, k * 0.10, "rubber", z=-k * 0.05)
        for i in range(6):
            g.cyl(k * 0.045, k * 0.11, (k * (-0.29 + 0.115 * i), s * (k * 0.21 - (0.055 if s > 0 else -0.055) * k), k * 0.07), 10, mat, axis=(0, s, 0))
    g.box(k * 0.36, k * 0.30, k * 0.12, (-k * 0.02, 0, k * 0.29), mat, c=k * 0.03, taper=(0.8, 0.8))
    g.rod((k * 0.14, 0, k * 0.29), (k * 0.66, 0, k * 0.31), k * 0.014, 7, mat)
    g.cyl(k * 0.05, k * 0.03, (-k * 0.08, k * 0.05, k * 0.35), 10, mat)
    g.box(k * 1.2, k * 0.62, 0.010, (0, 0, -0.005), "room_wood", c=0.003)


def m_loco(g, Ln, mat="room_green"):
    k = Ln
    g.box(k * 0.96, k * 0.17, k * 0.03, (0, 0, k * 0.115), "room_black")
    g.cyl(k * 0.075, k * 0.56, (-k * 0.10, 0, k * 0.215), 14, mat, axis=(1, 0, 0), c=k * 0.006)
    g.box(k * 0.22, k * 0.19, k * 0.20, (-k * 0.24, 0, k * 0.23), mat, c=k * 0.006)
    g.box(k * 0.25, k * 0.21, k * 0.015, (-k * 0.24, 0, k * 0.337), "room_black", c=k * 0.004)
    g.cyl(k * 0.022, k * 0.075, (k * 0.36, 0, k * 0.28), 10, "room_black")
    g.ball(k * 0.03, (k * 0.12, 0, k * 0.29), 10, 6, "room_brass")
    g.box(k * 0.02, k * 0.18, k * 0.035, (k * 0.48, 0, k * 0.115), "room_red")
    for s in (-1, 1):
        for i in range(4):
            g.cyl(k * (0.062 if i < 3 else 0.036), k * 0.015, (k * (-0.22 + i * 0.16), s * k * 0.075, k * (0.062 if i < 3 else 0.036)), 14, "room_red", axis=(0, s, 0))
        g.bar((-k * 0.22, s * k * 0.095, k * 0.045), (k * 0.10, s * k * 0.095, k * 0.045), k * 0.012, k * 0.006, "steel")
    g.box(k * 1.12, 0.05, 0.008, (0, 0, -0.004), "room_wood", c=0.002)
    for s in (-1, 1):
        g.box(k * 1.12, 0.003, 0.004, (0, s * k * 0.07, 0.0015), "steel")


def m_car(g, Ln, mat="room_red", roof=True):
    k = Ln
    prof = [(-0.5, 0.10), (0.5, 0.09), (0.5, 0.20), (0.30, 0.25), (0.16, 0.27), (0.04, 0.39), (-0.24, 0.40), (-0.36, 0.29), (-0.5, 0.27)]
    W = k * 0.40
    with g.part():
        for (a, b) in zip(prof, prof[1:] + prof[:1]):
            win = (a, b) in (((0.16, 0.27), (0.04, 0.39)), ((-0.24, 0.40), (-0.36, 0.29)))
            g.face([(a[0] * k, -W / 2, a[1] * k), (b[0] * k, -W / 2, b[1] * k), (b[0] * k, W / 2, b[1] * k), (a[0] * k, W / 2, a[1] * k)], "room_black" if win else mat, out=((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2 - 0.22), wear=0.4)
        for s in (-1, 1):
            g.face([(p[0] * k, s * W / 2, p[1] * k) for p in prof], mat, out=(0, s, 0))
            g.face([(0.12 * k, s * (W / 2 + 0.0004), 0.275 * k), (0.03 * k, s * (W / 2 + 0.0004), 0.375 * k), (-0.23 * k, s * (W / 2 + 0.0004), 0.385 * k), (-0.32 * k, s * (W / 2 + 0.0004), 0.285 * k)], "room_black", out=(0, s, 0))
    for x in (-0.30, 0.30):
        for s in (-1, 1):
            g.cyl(k * 0.095, k * 0.07, (x * k, s * (W / 2 - k * 0.05), k * 0.095), 12, "rubber", axis=(0, s, 0), c=k * 0.01)
            g.cyl(k * 0.05, k * 0.004, (x * k, s * (W / 2 + k * 0.02), k * 0.095), 10, "steel", axis=(0, s, 0))


def m_house(g, k, mat="brick_old"):
    g.box(k, k * 0.7, k * 0.5, (0, 0, k * 0.25), mat)
    with g.part():
        for s in (-1, 1):
            g.face([(-k * 0.56, s * k * 0.42, k * 0.46), (k * 0.56, s * k * 0.42, k * 0.46), (k * 0.56, 0, k * 0.86), (-k * 0.56, 0, k * 0.86)], "room_black", out=(0, s, 1), wear=0.5)
            g.face([(s * k * 0.5, -k * 0.35, k * 0.5), (s * k * 0.5, k * 0.35, k * 0.5), (s * k * 0.5, 0, k * 0.83)], mat, out=(s, 0, 0))
        for s in (-1, 1):
            for x in (-0.28, 0.28):
                g.box(k * 0.18, k * 0.01, k * 0.16, (x * k, s * k * 0.352, k * 0.28), "room_ivory")
    g.box(k * 0.12, k * 0.12, k * 0.3, (k * 0.3, k * 0.1, k * 0.82), mat)
    g.box(k * 1.6, k * 1.3, 0.008, (0, 0, -0.004), "room_green", c=0.002)


def cup(g, h):
    r = h * 0.28
    g.box(h * 0.42, h * 0.42, h * 0.16, (0, 0, h * 0.08), "room_mahogany", c=h * 0.02)
    g.lathe([(h * 0.10, h * 0.16), (h * 0.035, h * 0.24), (h * 0.035, h * 0.38), (r * 0.6, h * 0.46), (r, h * 0.70), (r * 1.04, h), (r * 0.92, h), (r * 0.8, h * 0.72), (0.0005, h * 0.5)], 16, "room_brass")
    for s in (-1, 1):
        g.tube(bend_path([(s * r * 0.95, 0, h * 0.90), (s * r * 1.55, 0, h * 0.88), (s * r * 1.35, 0, h * 0.56), (s * r * 0.75, 0, h * 0.56)], h * 0.09, 4), h * 0.018, 6, "room_brass")


def glass_case(g):
    x0, x1, _, H, z0, z1 = L.SOLID["display_case"]
    W, D = z1 - z0, x1 - x0
    w = "room_mahogany"
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "right"):
        g.box(W, D, 0.52, (0, 0, 0.30), w, c=0.006, step=0.6)
        g.box(W + 0.03, D + 0.02, 0.06, (0, 0.005, 0.03), "room_black", c=0.006)
        for i in range(3):
            x = -W / 3 + i * W / 3
            g.box(W / 3 - 0.03, 0.016, 0.20, (x, D / 2 + 0.004, 0.44), w, c=0.006)
            g.box(W / 3 - 0.03, 0.016, 0.20, (x, D / 2 + 0.004, 0.205), w, c=0.006)
            for z in (0.44, 0.205):
                g.tube(bend_path([(x - 0.045, D / 2 + 0.01, z), (x - 0.045, D / 2 + 0.034, z), (x + 0.045, D / 2 + 0.034, z), (x + 0.045, D / 2 + 0.01, z)], 0.012, 3), 0.0045, 6, "room_brass")
        g.box(W, D, 0.12, (0, 0, H - 0.06), w, c=0.008, step=0.6)
        g.box(W + 0.05, D + 0.03, 0.03, (0, 0.01, H - 0.005), w, c=0.008)
        for sx in (-1, 0, 1):
            g.box(0.032, 0.032, H - 0.64, (sx * (W / 2 - 0.016), D / 2 - 0.016, 0.52 + (H - 0.64) / 2), w, c=0.004)
            if sx:
                g.box(0.032, 0.032, H - 0.64, (sx * (W / 2 - 0.016), -D / 2 + 0.016, 0.52 + (H - 0.64) / 2), w, c=0.004)
        g.box(W - 0.04, 0.006, H - 0.64, (0, -D / 2 + 0.004, 0.52 + (H - 0.64) / 2), "room_cloth2", faces="Y")
        g.box(W - 0.06, D - 0.05, 0.004, (0, 0, 0.564), "room_green", faces="Z")
        g.rod((-W / 2 + 0.08, D / 2 - 0.06, H - 0.135), (W / 2 - 0.08, D / 2 - 0.06, H - 0.135), 0.012, 8, "lamp_warm")
        for z in (0.98, 1.38):
            g.box(W - 0.05, D - 0.09, 0.008, (0, -0.02, z), "room_glass", c=0.0)
        # glass front and sides
        z0_, z1_ = 0.56, H - 0.12
        for a, b in ((-W / 2 + 0.03, -0.016), (0.016, W / 2 - 0.03)):
            pass
        for s in (-1, 1):
            pass
        g.cyl(0.010, 0.012, (0.03, D / 2, 1.2), 10, "room_brass", axis=(0, 1, 0))
        items = [(lambda: m_ship(g, 0.62, "room_metal_dark", "room_ivory", 2), -0.42, 0.578), (lambda: m_ship(g, 0.46, "room_blue", "room_ivory", 1, 2), 0.40, 0.578), (lambda: cup(g, 0.17), 0.02, 0.566),
                 (lambda: m_loco(g, 0.34), -0.50, 0.995), (lambda: m_tank(g, 0.19), -0.14, 0.997), (lambda: m_car(g, 0.20, "room_blue"), 0.14, 0.985), (lambda: m_house(g, 0.12), 0.56, 0.993), (lambda: m_car(g, 0.17, "room_red"), 0.36, 0.985),
                 (lambda: cup(g, 0.22), -0.62, 1.385), (lambda: m_tank(g, 0.16, "room_cream"), -0.36, 1.395), (lambda: m_ship(g, 0.40, "room_black", "room_cream", 1, 3), 0.42, 1.398), (lambda: cup(g, 0.13), 0.0, 1.385)]
        for i, (fn, x, z) in enumerate(items):
            with g.at(x, -0.02 + 0.03 * ((i * 7) % 3 - 1), z, rz=(i * 53 % 30) - 15 + (180 if i % 3 == 1 else 0)):
                fn()
        with g.at(-0.02, -0.03, 1.60, rx=-6, ry=8, rz=200):
            with g.at(m=Matrix.Scale(0.42, 4)):
                back.plane(g)
        for s in (-0.12, 0.1):
            g.rod((s, -0.03, 1.64), (s, -0.03, H - 0.12), 0.0006, 3, "room_paper", caps=False)
        # on top: what does not fit in
        carton(g, 0.52, 0.34, 0.26, (-0.44, -0.01, H + 0.01), 3, "m_men", rng=random.Random(1))
        carton(g, 0.44, 0.30, 0.20, (0.10, -0.02, H + 0.01), -5, "m_legs", rng=random.Random(2))
        carton(g, 0.36, 0.30, 0.17, (0.12, -0.02, H + 0.21), 4, "m_sheep", rng=random.Random(5))
        for i in range(5):
            kitbox(g, 24 + i, 0.40, 0.27, 0.06, (0.57, -0.02, H + 0.01 + i * 0.061), (-3, 2, -1, 4, -2)[i], "long")


def coat(g, mat, seed=1, Ln=1.02, w=0.40, hat=None):
    """Coat hanging from a hook at z = 0 (its loop), back to the wall."""
    rng = random.Random(seed)
    ph = rng.uniform(0, 6)
    n, m = 30, 13

    def f(u, v):                                                     # u round the coat, v from the collar down
        a = u * math.tau
        z = -0.03 - Ln * v ** 1.12
        k = min(1.0, v / 0.13)
        sh = 0.075 + (w / 2 - 0.075) * (k ** 0.6)
        sh *= 1 + 0.10 * max(0, v - 0.2)
        d = 0.050 + 0.050 * min(1, v * 4)
        fold = 1 + (0.20 * math.sin(a * 5 + ph + 1.5 * v) + 0.13 * math.sin(a * 9 + ph * 2 - 2 * v)) * min(1, v * 2.2)
        x = sh * math.cos(a) * (0.92 + 0.08 * fold)
        y = 0.085 + d * math.sin(a) * fold
        y = max(0.006, y)
        drop = 0.11 * (abs(math.cos(a)) ** 1.6) * max(0, 1 - v * 6) if v > 0 else 0
        return (x, y, z - drop * k)
    us = [i / n for i in range(n + 1)]
    vs = [j / m for j in range(m + 1)]
    g.grid(f, us, vs, mat, flip=True)
    g.grid(lambda u, v: tuple(Vector(f(u, 0.0 + v * 0.02)) + Vector((0, 0, 0.022 - 0.03 * v))), us, [0, 1], mat)
    g.torus(0.070, 0.020, (0, 0.078, -0.035), 16, 7, mat, (0, 0.35, 1))
    for s in (-1, 1):
        x = s * (w / 2 - 0.005)
        pts = [(x * 0.90, 0.085, -0.17), (x * 1.10, 0.10, -0.32), (x * 1.14, 0.115, -0.52), (x * 1.08, 0.125, -0.74)]
        g.tube(pts, 0.05, 10, mat, radii=[0.062, 0.060, 0.052, 0.050], squash=0.8)
        g.box(0.13, 0.012, 0.012, (s * 0.10, 0.165, -0.62), mat, c=0.003)
    for i in range(5):
        g.cyl(0.010, 0.006, (0.012, 0.148 + 0.02 * math.sin(i), -0.22 - i * 0.12), 8, "room_black", axis=(0, 1, 0))
    if hat:
        with g.at(0, 0.10, 0.05, rx=-50):
            g.lathe([(0.12, 0.0), (0.135, 0.012), (0.115, 0.045), (0.05, 0.062), (0.0005, 0.064)], 18, hat)
            g.box(0.15, 0.07, 0.008, (0, 0.135, 0.008), hat, c=0.003)


def left(g):
    glass_case(g)
    with on_left(g, 0.65, 0):                                        # local x = +z
        back.radiator(g, 1.50)
        # hooks with coats
        g.box(1.62, 0.022, 0.11, (0, 0.011, 1.86), "room_mahogany", c=0.004, step=0.5)
        for i, (m, sd, Ln, w, hat) in enumerate(((None,) * 5, ("room_cloth", 3, 1.05, 0.42, None), ("room_cloth2", 5, 0.92, 0.40, "room_cloth"), (None,) * 5, ("room_cloth3", 8, 0.98, 0.43, None))):
            x = -0.64 + i * 0.32
            g.tube(bend_path([(x, 0.02, 1.85), (x, 0.075, 1.84), (x, 0.085, 1.885)], 0.02, 4), 0.006, 6, "room_brass")
            g.ball(0.011, (x, 0.085, 1.89), 8, 5, "room_brass")
            if m:
                with g.at(x, 0.0, 1.86):
                    coat(g, m, sd, Ln, w, hat)
        g.tube([(-0.32, 0.09, 1.86), (-0.315, 0.10, 1.70), (-0.33, 0.11, 1.35), (-0.325, 0.12, 1.02)], 0.03, 8, "room_red", radii=[0.028, 0.040, 0.044, 0.048], squash=0.45)
    # what is on the wall: league and plan
    with on_left(g, 3.05, 0):
        pass
    with on_left(g, -2.42, 0):
        g.box(0.30, 0.012, 0.42, (0.0, 0.006, 1.95), "room_osb", c=0.002)
        for i in range(4):
            pic(g, "paper%d" % i, (-0.05, 0.06, -0.06, 0.05)[i], (2.04, 2.02, 1.86, 1.84)[i], 0.013 + i * 0.0008, 0.12, (4, -6, 2, 9)[i])
    with on_left(g, 0.62, 2.66):
        w, h = 1.10, 1.10 * K.ATLAS["league"]["h"] / K.ATLAS["league"]["w"]
        g.box(w, 0.022, h, (0, 0.013, 0), "room_mahogany", c=0.004)
        pic(g, "league", 0, 0, 0.0250)
        g.box(0.5, 0.05, 0.012, (0, 0.045, -h / 2 + 0.01), "room_mahogany", c=0.002)
        for i in range(3):
            g.rod((0.1 + i * 0.05, 0.055, -h / 2 + 0.021), (0.135 + i * 0.05, 0.05, -h / 2 + 0.021), 0.004, 6, "room_paper")
    # rack with cartons
    x0, x1, _, H, z0, z1 = L.SOLID["cartons_rack"]
    W, D = z1 - z0, x1 - x0
    m = "room_metal_green"
    rng = random.Random(15)
    with stand(g, (x0 + x1) / 2 + 0.01, (z0 + z1) / 2, "right"):
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.angle((sx * W / 2, sy * D / 2, 0), (sx * W / 2, sy * D / 2, H - 0.05), 0.045, 0.004, m, up=(0, -sy, 0), flip=(sx * sy) > 0, step=0.8)
        rows = [(0.12, (("m_tax", 0.52, 0.34), ("m_divorce", 0.56, 0.40), ("m_divorce2", 0.50, 0.33), ("m_do_not", 0.48, 0.40))),
                (0.70, (("m_clear", 0.60, 0.42), ("m_batteries", 0.46, 0.30), ("m_trees", 0.44, 0.36), ("m_trees2", 0.42, 0.28), ("m_vhs", 0.34, 0.30))),
                (1.26, (("m_bingo", 0.55, 0.36), ("m_rocks", 0.40, 0.30), ("m_mums", 0.50, 0.38), ("m_opened", 0.52, 0.30))),
                (1.80, (("m_xmas", 0.62, 0.42), ("m_fences", 0.44, 0.30), ("m_misc2", 0.55, 0.36), ("m_keep", 0.40, 0.32)))]
        for z, items in rows:
            g.box(W, D, 0.03, (0, 0, z - 0.015), m, c=0.004, step=0.5)
            x = W / 2 - 0.04
            for lab, w, h in items:
                if x - w < -W / 2:
                    break
                carton(g, w, 0.42, h, (x - w / 2, 0.01, z), rng.uniform(-3, 3), lab, open_=lab in ("m_clear", "m_xmas"), rng=rng, side="m_misc")
                x -= w + rng.uniform(0.01, 0.05)
        for s in (-1, 1):
            g.bar((s * W / 2, -D / 2, 0.15), (s * W / 2, D / 2, 1.7), 0.03, 0.004, m, up=(1, 0, 0))
    # wall lamp above and beside it
    with on_left(g, 3.35 + 0.0, 2.62):
        g.cyl(0.055, 0.02, (0, 0, 0), 14, "room_metal_green", axis=(0, 1, 0), c=0.004)
        g.tube(bend_path([(0, 0.01, 0), (0, 0.16, 0.05), (0, 0.29, 0.03)], 0.10, 5), 0.010, 8, "room_metal_green")
        with g.at(0, 0.30, 0.02, rx=22):
            g.lathe([(0.025, 0.05), (0.035, 0.03), (0.05, 0.015), (0.135, -0.05)][::-1], 20, "room_metal_green")
            g.lathe([(0.0005, 0.0), (0.045, 0.010), (0.132, -0.0495)], 20, "room_enamel")
            g.ball(0.032, (0, 0, -0.022), 12, 8, "lamp_warm")
    # corner by the counter: bucket under the leak, umbrella
    with g.at(-5.86, 2.46, 0):
        g.lathe([(0.11, 0), (0.145, 0.26), (0.152, 0.26), (0.152, 0.272), (0.140, 0.272), (0.128, 0.17), (0.0005, 0.17)], 20, "room_metal", mats=["room_metal", "room_metal", "room_metal", "room_metal", "room_metal", "room_puddle"])
        g.tube(bend_path([(-0.146, 0, 0.26), (-0.10, 0.12, 0.17), (0.10, 0.12, 0.17), (0.146, 0, 0.26)], 0.09, 4), 0.003, 5, "steel")
        g.region(kit.blob(0.05, 0.02, 0.30, 0.22, 7, 20, 0.5), mat="room_puddle", step=0.2, z=0.0018)


def tool(g, kind, k=1.0):
    """Tools hanging on the board, handle down, 25 cm or so."""
    if kind == "hammer":
        g.box(0.022, 0.018, 0.25, (0, 0.012, -0.12), "room_pine", c=0.004)
        g.box(0.10, 0.024, 0.026, (0.004, 0.012, 0.008), "steel", c=0.004)
    elif kind == "saw":
        with g.at(0, 0.006, 0, rx=90, rz=180):
            g.plate([(-0.055, -0.02), (0.045, -0.02), (0.018, -0.40), (-0.03, -0.40)], 0.0015, "steel_brushed")
            g.plate(rrect(-0.06, -0.03, 0.05, 0.10, 0.02), 0.018, "room_wood", holes=[rrect(-0.032, 0.0, 0.022, 0.075, 0.014)], c=0.003, z=-0.008)
    elif kind == "pliers":
        for s in (-1, 1):
            g.tube([(s * 0.006, 0.01, 0.0), (s * 0.018, 0.01, -0.05), (s * 0.022, 0.01, -0.13)], 0.007, 6, "room_red", squash=0.7)
        g.box(0.024, 0.012, 0.045, (0, 0.01, 0.022), "steel", c=0.004, taper=(0.4, 0.8))
    elif kind == "driver":
        g.lathe([(0.006, -0.10), (0.015, -0.095), (0.012, -0.05), (0.015, -0.01), (0.006, 0.0)], 9, k)
        g.rod((0, 0, -0.10), (0, 0, -0.23), 0.0035, 6, "steel")
    elif kind == "spanner":
        g.box(0.014, 0.006, 0.15, (0, 0.005, -0.08), "steel", c=0.002)
        g.torus(0.013, 0.005, (0, 0.005, 0.004), 12, 5, "steel", (0, 1, 0))
        g.torus(0.015, 0.005, (0, 0.005, -0.168), 12, 5, "steel", (0, 1, 0), 120, 420)
    elif kind == "scissors":
        for s in (-1, 1):
            g.torus(0.022, 0.005, (s * 0.022, 0.006, 0), 14, 5, "plastic_orange", (0, 1, 0))
            g.box(0.014, 0.003, 0.13, (s * 0.006, 0.006, -0.085), "steel", c=0.001)
    elif kind == "tape":
        g.torus(0.045, 0.014, (0, 0.02, -0.035), 20, 6, k, (0, 1, 0))
    elif kind == "square":
        g.box(0.030, 0.016, 0.13, (0, 0.009, -0.065), "room_wood", c=0.003)
        g.box(0.20, 0.0025, 0.035, (-0.10, 0.009, -0.014), "steel_brushed")


def workbench(g):
    x0, x1, _, H, z0, z1 = L.SOLID["workbench"]
    W, D = z1 - z0, x1 - x0
    rng = random.Random(31)
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "left"):             # local x = -z of the game; wall behind at y = -D/2
        for i in range(4):
            g.box(W, D / 4 - 0.002, 0.055, (0, -D / 2 + (i + 0.5) * D / 4, H - 0.0275), "room_wood", c=0.005, step=0.35)
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.box(0.09, 0.09, H - 0.055, (sx * (W / 2 - 0.09), sy * (D / 2 - 0.08), (H - 0.055) / 2), "room_wood", c=0.006)
        g.box(W - 0.2, 0.03, 0.14, (0, D / 2 - 0.05, H - 0.13), "room_wood", c=0.004, step=0.6)
        g.box(W - 0.2, D - 0.12, 0.025, (0, 0, 0.22), "room_osb", c=0.003)
        for x in (-0.85, -0.45):                                     # drawers
            g.box(0.36, 0.02, 0.11, (x, D / 2 - 0.03, H - 0.13), "room_pine", c=0.004)
            g.ball(0.012, (x, D / 2 - 0.012, H - 0.13), 8, 6, "room_black")
        # vice
        with g.at(0.95, D / 2 - 0.13, H):
            v = "room_blue"
            g.box(0.13, 0.15, 0.035, (0, 0, 0.0175), v, c=0.006)
            g.box(0.075, 0.13, 0.07, (0, 0, 0.065), v, c=0.012)
            g.box(0.15, 0.045, 0.075, (0, 0.035, 0.125), v, c=0.008)
            g.box(0.15, 0.045, 0.075, (0, 0.125, 0.125), v, c=0.008)
            for y in (0.0625, 0.0975):
                g.box(0.14, 0.009, 0.035, (0, y, 0.145), "steel", c=0.002)
            g.cyl(0.014, 0.20, (0, 0.06, 0.09), 10, "steel", axis=(0, 1, 0))
            g.rod((-0.085, 0.245, 0.055), (0.085, 0.245, 0.125), 0.006, 7, "steel")
            for s in (-1, 1):
                g.ball(0.011, (s * 0.085, 0.245, 0.09 + s * 0.035), 8, 5, "steel")
        # car in pieces on a stand, its body beside it
        with g.at(0.10, 0.10, H):
            g.box(0.12, 0.09, 0.09, (0, 0, 0.045), "room_wood", c=0.004)
            g.box(0.30, 0.13, 0.012, (0, 0, 0.098), "room_black", c=0.003)
            for x in (-0.10, 0.10):
                for s in (-1, 1):
                    g.cyl(0.034, 0.03, (x, s * 0.075, 0.105), 14, "rubber", axis=(0, s, 0), c=0.004)
                    g.cyl(0.018, 0.004, (x, s * 0.105, 0.105), 10, "plastic_white", axis=(0, s, 0))
                g.rod((x, -0.075, 0.105), (x, 0.075, 0.105), 0.004, 6, "steel")
            g.box(0.05, 0.035, 0.03, (-0.03, 0.0, 0.118), "room_blue", c=0.003)
            g.cyl(0.016, 0.05, (0.06, -0.02, 0.120), 12, "steel", axis=(0, 1, 0))
            wire(g, [(-0.03, 0.0, 0.135), (0.0, 0.02, 0.16), (0.06, 0.0, 0.135)], 0.002, "room_red")
        with g.at(0.45, 0.02, H, rz=24):
            m_car(g, 0.24, "room_yellow")
        # anglepoise
        with g.at(-0.20 + 0.56, -D / 2 + 0.16, H):
            g.lathe([(0.085, 0), (0.088, 0.010), (0.075, 0.026), (0.014, 0.034), (0.0004, 0.034)], 20, "room_red")
            a, b, c = Vector((0, 0, 0.03)), Vector((0.10, -0.03, 0.36)), Vector((-0.02, 0.12, 0.60))
            for o in (-0.011, 0.011):
                g.rod(a + Vector((0, o, 0)), b + Vector((0, o, 0)), 0.0045, 6, "room_red")
                g.rod(b + Vector((0, o, 0)), c + Vector((0, o, 0)), 0.0045, 6, "room_red")
            g.ball(0.013, tuple(b), 8, 6, "steel")
            for k in range(2):
                g.tube([a.lerp(b, 0.08) + Vector((0.014, 0, 0)), a.lerp(b, 0.45) + Vector((0.016, 0, 0))], 0.005, 6, "steel")
            with g.at(m=Matrix.Translation(c) @ kit.frame((-0.10, 0.30, -0.95))):
                g.lathe([(0.018, -0.06), (0.030, -0.05), (0.036, 0.0), (0.082, 0.085)], 20, "room_red")
                g.lathe([(0.080, 0.084), (0.034, 0.002), (0.0005, -0.004)], 20, "room_enamel")
                g.ball(0.026, (0, 0, 0.045), 12, 8, "lamp_warm")
        # pegboard with tools
        bz = 1.66
        g.box(1.72, 0.014, 0.88, (-0.40, -D / 2 + 0.03, bz), "room_peg", c=0.0, faces="xXYzZ")
        for x, w, h in ((-0.40, 1.76, None),):
            for z in (-1, 1):
                g.box(w, 0.026, 0.03, (x, -D / 2 + 0.028, bz + z * 0.45), "room_pine", c=0.003)
        with g.at(0, -D / 2 + 0.038, bz):
            kinds = [("saw", -1.10, 0.34, 1), ("hammer", -0.86, 0.32, 1), ("hammer", -0.74, 0.30, 1), ("pliers", -0.60, 0.33, 1), ("pliers", -0.52, 0.33, 1), ("pliers", -0.44, 0.32, 1), ("scissors", -0.32, 0.33, 1), ("square", -0.02, 0.36, 1),
                     ("tape", 0.10, 0.36, "room_black"), ("tape", 0.10, 0.24, "room_yellow"), ("tape", 0.22, 0.34, "room_ivory")]
            for i in range(8):
                kinds.append(("driver", -0.72 + i * 0.048, 0.06, ("room_red", "room_yellow", "room_blue", "room_black")[i % 4]))
            for i in range(9):
                kinds.append(("spanner", -0.26 + i * 0.052, 0.07 - i * 0.004, 1))
            for kd, x, z, k in kinds:
                with g.at(x, 0, z, ry=rng.uniform(-4, 4)):
                    tool(g, kd, k)
                g.rod((x, -0.01, z + 0.012), (x, 0.03, z + 0.012), 0.0022, 5, "steel")
        # shelf over it all with tins, spray cans, jars
        g.box(W, 0.20, 0.024, (0, -D / 2 + 0.11, 2.20), "room_pine", c=0.003, step=0.5)
        for s in (-1.3, -0.4, 0.5, 1.4):
            g.box(0.02, 0.16, 0.10, (s, -D / 2 + 0.09, 2.14), "iron_dark", c=0.002)
        x = -W / 2 + 0.06
        while x < W / 2 - 0.08:
            q = rng.random()
            y = -D / 2 + rng.uniform(0.09, 0.15)
            if q < 0.40:
                c = rng.choice(("room_red", "room_blue", "room_yellow", "room_green", "room_ivory", "room_black"))
                with g.at(x, y, 2.212):
                    g.lathe([(0.032, 0), (0.033, 0.004), (0.033, 0.155), (0.028, 0.170), (0.014, 0.176)], 14, c, mats=["steel", c, "steel", "steel"])
                    g.lathe([(0.026, 0.172), (0.026, 0.205), (0.0005, 0.207)], 12, c)
                x += 0.074
            elif q < 0.75:
                r, h = rng.uniform(0.045, 0.085), rng.uniform(0.09, 0.19)
                with g.at(x + r, y, 2.212):
                    c = rng.choice(("steel", "room_metal", "room_cream"))
                    g.lathe([(r, 0), (r, h), (r * 1.03, h), (r * 1.03, h + 0.008), (r * 0.9, h + 0.008), (r * 0.88, h), (0.0005, h)], 16, c)
                    g.lathe([(r * 1.006, h * 0.2), (r * 1.006, h * 0.82)], 16, rng.choice(("room_paper", "room_red", "room_green", "room_blue")))
                x += 2 * r + 0.02
            else:
                kitbox(g, rng.randrange(32), 0.36, 0.20, 0.055, (x + 0.18, y, 2.212), 2, "long")
                x += 0.39
        # under the bench
        carton(g, 0.50, 0.40, 0.34, (-0.95, 0.02, 0.235), 5, "m_misc2", True, rng)
        carton(g, 0.44, 0.40, 0.30, (-0.40, 0.0, 0.235), -3, "m_do_not", rng=rng)
        with g.at(0.25, 0.02, 0.235):                                # compressor
            g.cyl(0.14, 0.42, (-0.21, 0, 0.17), 18, "room_red", axis=(1, 0, 0), c=0.03)
            g.box(0.20, 0.16, 0.14, (0, 0, 0.38), "room_black", c=0.02)
            g.cyl(0.03, 0.015, (0.16, 0.0, 0.315), 12, "room_enamel", axis=(0, 0.6, 1))
        # what lies about on top
        for i in range(16):
            paint_pot(g, -1.30 + (i % 8) * 0.036 + rng.uniform(-.004, .004), -0.10 + (i // 8) * 0.042, H, rng.choice(("room_red", "room_blue", "room_green", "room_yellow", "room_black", "room_ivory")), r=0.014, h=0.042)
        with g.at(-0.75, 0.10, H, rz=6):
            g.box(0.45, 0.32, 0.004, (0, 0, 0.002), "room_green", c=0.001)
            for i in range(9):
                g.box(0.004, 0.30, 0.0004, (-0.2 + i * 0.05, 0, 0.0043), "room_cream", faces="Z")
        pic_flat(g, "paper2", -0.55, 0.16, H + 0.005, 0.20, 24)
        for x, y, h in ((-0.98, -0.18, 0.13), (-0.88, -0.20, 0.11)):
            with g.at(x, y, H):
                g.lathe([(0.036, 0), (0.038, h), (0.034, h), (0.033, 0.01), (0.0005, 0.01)], 14, "room_ivory" if h > 0.12 else "room_metal")
                for k in range(7):
                    a = rng.uniform(0, 6.28)
                    g.rod((0.01 * math.cos(a), 0.01 * math.sin(a), 0.012), (0.034 * math.cos(a), 0.034 * math.sin(a), h + rng.uniform(0.04, 0.09)), 0.0028, 5, rng.choice(("room_pine", "room_red", "room_wood")))
        for i in range(24):                                          # sprue
            with g.at(-0.30 + rng.uniform(-0.1, 0.1), 0.18 + rng.uniform(-0.05, 0.05), H + rng.uniform(0.002, 0.008), rz=rng.uniform(0, 180)):
                g.rod((-0.03, 0, 0), (0.03, 0, 0), 0.0013, 4, "room_ivory", caps=False)


def pic_flat(g, name, x, y, z, w, r=0.0):
    """Picture lying on a table."""
    with g.at(x, y, z, rz=r, rx=-90):
        pic(g, name, 0, 0, 0.0005, w)


def paint_rack(g):
    """Carousel of tinlets, seventy-seven colours, four of them beige."""
    x0, x1, _, H, z0, z1 = L.SOLID["paint_rack"]
    rng = random.Random(9)
    with g.at((x0 + x1) / 2, -(z0 + z1) / 2, 0, rz=24):
        g.lathe([(0.23, 0), (0.235, 0.015), (0.20, 0.03), (0.025, 0.045), (0.0004, 0.045)], 24, "iron_dark")
        g.cyl(0.014, H - 0.05, (0, 0, 0.03), 10, "steel")
        for s in range(4):
            with g.at(rz=s * 90):
                g.box(0.34, 0.006, H - 0.45, (0, 0.172, 0.25 + (H - 0.45) / 2), "room_metal_dark", c=0.001, faces="xXYyzZ")
                for k in range(11):
                    z = 0.28 + k * 0.113
                    g.box(0.335, 0.034, 0.003, (0, 0.192, z), "steel")
                    g.box(0.335, 0.002, 0.014, (0, 0.209, z + 0.006), "steel")
                    base = rng.randrange(8)
                    for i in range(10):
                        if rng.random() < 0.2:
                            continue
                        c = ("room_red", "room_leather", "room_yellow", "room_green", "room_blue", "room_black", "room_ivory", "room_cream", "room_wood")[(base + i // 3) % 9]
                        paint_pot(g, -0.150 + i * 0.0333, 0.192, z + 0.002, c, "steel" if k % 2 else c, r=0.0135, h=0.036)
        g.box(0.36, 0.36, 0.012, (0, 0, H - 0.18), "room_red", c=0.002)
        for s in (0, 1):
            with g.at(rz=s * 180 + 0):
                g.box(0.34, 0.01, 0.13, (0, 0.03, H - 0.09), "room_red", c=0.003)
                pic(g, "t_glue", 0, H - 0.09, 0.0355, 0.24)


def beer_neon(g):
    """Doldrum Pale Ale, in amber glass; the second L gave up."""
    with on_right(g, -0.52, 2.14):
        w, h = 1.12, 0.46
        g.box(w, 0.045, h, (0, 0.03, 0), "room_black", c=0.008)
        g.box(w + 0.03, 0.02, h + 0.03, (0, 0.015, 0), "room_brass", c=0.004)
        with g.at(0, 0.052, 0):
            parts.neon_text(g, "DOLDRUM", 0.15, "room_neon_amber", 0.0, 0.0, 0.030, 0.0065, 0.20, n=6, off="room_ivory")
            parts.neon_text(g, "ALE", 0.085, "neon_red", 0.0, -0.155, 0.026, 0.005, 0.30, n=6, off="room_ivory")
            for s in (-1, 1):
                g.tube([(s * 0.18, 0.026, -0.115), (s * 0.46, 0.026, -0.115)], 0.005, 6, "neon_red")
        for s in (-1, 1):
            g.rod((s * 0.46, 0.04, h / 2), (s * 0.46, 0.03, h / 2 + 0.20), 0.002, 4, "steel", caps=False)
        wire(g, [(-0.50, 0.03, -h / 2), (-0.52, 0.02, -h / 2 - 0.3), (-0.05, 0.02, -0.95), (0.0, 0.03, -1.0)], 0.004)


def right(g):
    workbench(g)
    paint_rack(g)
    beer_neon(g)
    # shelves with kits
    x0, x1, _, H, z0, z1 = L.SOLID["right_shelves"]
    W, D = z1 - z0, x1 - x0
    rng = random.Random(52)
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "left"):
        for sx in (-1, 0, 1):
            g.box(0.028, D, H - 0.3 if sx else H - 0.3, (sx * (W / 2 - 0.014), 0, (H - 0.3) / 2), "room_pine", c=0.003, step=0.8)
        g.box(W, 0.008, H - 0.32, (0, -D / 2 + 0.01, (H - 0.3) / 2), "room_osb", faces="Y")
        for k, z in enumerate((0.10, 0.52, 0.94, 1.36, 1.76, H - 0.30)):
            for s in (-1, 1):
                g.box(W / 2 - 0.03, D - 0.01, 0.024, (s * W / 4, 0, z - 0.012), "room_pine", c=0.003, step=0.5)
                if k < 5 or True:
                    stack(g, s * W / 4 - W / 4 + 0.03, s * W / 4 + W / 4 - 0.03, z + 0.001, 0.36 if k < 5 else 0.30, D, rng, D / 2 - 0.02, 0.95, first=((k + (s > 0) * 2) % 4) * 8)
    # posters, sockets, water for fires
    with on_right(g, 3.62, 0):
        card_pic(g, "plan", 0.0, 1.98, 0.013, 0.98, 1.0, 0.001, curl=0.02)
    with on_right(g, 4.30, 0):
        for k, (x, m) in enumerate(((0.13, "room_red"), (-0.10, "room_red"))):
            with g.at(x, 0.10, 0.10 + 0.0, rz=k * 40):
                g.lathe([(0.075, 0), (0.082, 0.015), (0.082, 0.44), (0.060, 0.50), (0.022, 0.53), (0.022, 0.555)], 20, m)
                g.box(0.03, 0.05, 0.03, (0, 0.005, 0.57), "room_black", c=0.005)
                g.box(0.018, 0.11, 0.012, (0, 0.045, 0.605), "room_black", c=0.003)
                g.tube(bend_path([(0, -0.02, 0.57), (0.10, 0.0, 0.52), (0.105, 0.03, 0.15)], 0.05, 5), 0.009, 7, "rubber")
                a = K.ATLAS["ext"]
                u = a["uv"]
                n = 5
                for i in range(n):
                    t0, t1 = rad(55 + 70 * i / n), rad(55 + 70 * (i + 1) / n)
                    q = [(0.0828 * math.cos(t), 0.0828 * math.sin(t), z) for t, z in ((t0, 0.20), (t1, 0.20), (t1, 0.36), (t0, 0.36))]
                    f0, f1 = 1 - i / n, 1 - (i + 1) / n
                    g.face(q, "sign_room", [(u[0] + (u[2] - u[0]) * f, v) for f, v in ((1 - f0, u[1]), (1 - f1, u[1]), (1 - f1, u[3]), (1 - f0, u[3]))], out=(0, 1, 0))
        g.box(0.52, 0.03, 0.02, (0.02, 0.02, 0.09), "iron_dark", c=0.003)
        card_pic(g, "days", 0.0, 1.10, 0.012, 0.34, 1.5, 0.005, "room_metal_dark")


def build(g, zone):
    (left if zone == "left" else right)(g)
