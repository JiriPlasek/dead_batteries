"""What hangs on the walls round the open floor, and the panes of glass. wall_l: left wall and its corner; wall_r: right wall and the
front wall beside the shutter."""
import math
import random

from common import *  # noqa: F401,F403
import common as K
import kit
import parts
import plan as L
import sides


def framed(g, name, x, z, w=0.27, tilt=0.0, mat="room_black", d=0.018):
    a = K.ATLAS[name]
    h = w * a["h"] / a["w"]
    b = 0.018
    with g.at(x, 0.010, z, ry=tilt):                                 # the plaster stands a centimetre proud of the wall
        for s in (-1, 1):
            g.box(w + 2 * b, d, b, (0, d / 2, s * (h / 2 + b / 2)), mat, c=0.003)
            g.box(b, d, h, (s * (w / 2 + b / 2), d / 2, 0), mat, c=0.003)
        pic(g, name, 0, 0, d * 0.45, w)
        g.rod((0, d * 0.4, h / 2 + b), (0.0, 0.004, h / 2 + b + 0.05), 0.0012, 4, "steel", caps=False)


def swan(g, x, up=0.44, out=0.50, dead=False, r=0.13):
    """Swan-neck lamp over a sign, its shade looking back at the wall."""
    m = "room_metal_green"
    g.cyl(0.045, 0.02, (x, 0, up - 0.16), 14, m, axis=(0, 1, 0), c=0.004)
    g.tube(bend_path([(x, 0.01, up - 0.16), (x, 0.13, up - 0.16), (x, 0.20, up + 0.06), (x, out - 0.04, up + 0.08), (x, out, up - 0.02)], 0.10, 6), 0.0105, 8, m)
    with g.at(x, out, up - 0.03, rx=-27):
        g.lathe([(0.022, 0.06), (0.032, 0.045), (0.046, 0.022), (r, -0.055)][::-1], 22, m)
        g.lathe([(0.0005, 0.012), (0.043, 0.016), (r - 0.003, -0.0545)], 22, "room_enamel")
        g.ball(0.030, (0, 0, -0.018), 12, 8, "room_ivory" if dead else "lamp_warm")


def cloth_sign(g, name, x, z, w, n=(18, 6), f=None):
    """A picture on something that hangs: f(u, v) moves the points (u from the viewer's left, v from below)."""
    a = K.ATLAS[name]
    h = w * a["h"] / a["w"]
    U = a["uv"]
    for i in range(n[0]):
        for j in range(n[1]):
            q, uv = [], []
            for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                u, v = (i + di) / n[0], (j + dj) / n[1]
                dx, dy, dz = f(u, v) if f else (0, 0, 0)
                q.append((x - (u - 0.5) * w + dx, dy, z + (v - 0.5) * h + dz))        # +Y looks at us, so our left is +x
                uv.append((U[0] + (U[2] - U[0]) * u, U[1] + (U[3] - U[1]) * v))
            g.face(q, "sign_" + a["sheet"], uv, out=(0, 1, 0), smooth=True)
            g.face([(p[0], p[1] - 0.003, p[2]) for p in reversed(q)], "room_cloth2", out=(0, -1, 0), smooth=True)
    return h


def standard_lamp(g, x, z):
    """The lamp from his mother's front room, fringe and all."""
    with g.at(x, -z, 0):
        g.lathe([(0.155, 0), (0.160, 0.012), (0.140, 0.026), (0.060, 0.040), (0.026, 0.062), (0.018, 0.12)], 26, "room_brass")
        g.lathe([(0.017, 0.10), (0.024, 0.16), (0.017, 0.22), (0.015, 0.70), (0.024, 0.74), (0.015, 0.78), (0.014, 1.34), (0.026, 1.36), (0.012, 1.40)], 14, "room_mahogany")
        z0, h = 1.40, 0.27
        n = 40
        for i in range(n):                                           # pleated cloth, lit from inside
            a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
            am = (a0 + a1) / 2
            for (p0, p1), k in (((a0, am), 1.0), ((am, a1), 1.0)):
                r = lambda t, a: lerp(0.250, 0.165, t) * (1.0 if a in (a0, a1) else 0.965)       # noqa: E731
                q = [(r(t, a) * math.cos(a), r(t, a) * math.sin(a), z0 + h * t) for t, a in ((0, p0), (0, p1), (1, p1), (1, p0))]
                g.face(q, "room_shade", out=(math.cos(am), math.sin(am), 0.3))
                g.face(list(reversed(q)), "room_shade", out=(-math.cos(am), -math.sin(am), -0.3))
            c, s = math.cos(a0), math.sin(a0)
            if i % 13 != 4:
                g.rod((0.250 * c, 0.250 * s, z0), (0.250 * c, 0.250 * s, z0 - 0.045), 0.0035, 4, "room_leather", caps=False)
        for q, rr in ((z0, 0.250), (z0 + h, 0.165)):
            g.torus(rr, 0.005, (0, 0, q), 40, 5, "room_leather")
        for k in range(3):
            a = math.tau * k / 3
            g.rod((0, 0, z0 + h - 0.05), (0.165 * math.cos(a), 0.165 * math.sin(a), z0 + h), 0.0025, 5, "room_brass")
        g.cyl(0.018, 0.09, (0, 0, z0), 10, "room_ivory")
        g.ball(0.034, (0, 0, z0 + 0.125), 12, 9, "lamp_warm")
        g.tube([(0.07, 0.02, z0 + 0.03), (0.072, 0.02, z0 - 0.10), (0.070, 0.022, z0 - 0.17)], 0.0014, 4, "room_brass")
        g.ball(0.007, (0.070, 0.022, z0 - 0.175), 8, 5, "room_brass")
        wire(g, [(-0.15, 0.0, 0.012), (-0.28, 0.04, 0.006), (-0.30, 0.30, 0.006), (-0.20, 0.55, 0.006)], 0.0035)


def wall_r(g):
    tally(g)
    # over the sofa: the board that hung outside before the neon
    with on_right(g, 7.30, 2.46):
        w = 3.0
        a = K.ATLAS["fascia"]
        h = w * a["h"] / a["w"]
        with g.at(ry=-0.7):
            g.box(w, 0.030, h, (0, 0.030, 0), "room_boards", faces="xXyzZ", step=0.6)
            pic(g, "fascia", 0, 0, 0.0455, w)
            for s in (-1, 1):
                g.box(w + 0.09, 0.050, 0.045, (0, 0.038, s * (h / 2 + 0.018)), "room_wood", c=0.008, step=0.5)
                g.box(0.045, 0.050, h + 0.08, (s * (w / 2 + 0.022), 0.038, 0), "room_wood", c=0.008)
            for x in (-1.2, 0.0, 1.2):
                for s in (-1, 1):
                    screw(g, x, s * (h / 2 - 0.05), 0.047, 0.007, "iron_dark")
        for i, x in enumerate((-1.02, 0.0, 1.02)):
            swan(g, x, dead=i == 0)
        wire(g, [(-1.02, 0.02, 0.28), (-0.5, 0.012, 0.36), (0.0, 0.02, 0.28), (0.55, 0.012, 0.35), (1.02, 0.02, 0.28), (1.62, 0.012, 0.34), (1.70, 0.012, -0.9)], 0.0045)
    with on_right(g, 7.30, 0):                                       # local x = -z of the game
        for n, x, z, w, t, m in (("photo0", -0.92, 1.58, 0.33, -1.5, "room_wood"), ("photo6", -0.50, 1.40, 0.24, 2.5, "room_black"), ("photo1", -0.16, 1.63, 0.26, 1.0, "room_brass"),
                                 ("photo5", 0.19, 1.38, 0.24, -3.0, "room_black"), ("photo2", 0.52, 1.60, 0.30, 0.8, "room_wood"), ("photo7", 0.93, 1.42, 0.25, 7.0, "room_black")):
            framed(g, n, x, z, w, t, m)
        g.rod((-0.13, 0.0, 1.30), (-0.13, 0.028, 1.302), 0.002, 5, "steel")                  # a nail that lost its picture
    standard_lamp(g, 6.02, 8.72)
    # front wall, right of the shutter
    with on_front(g, 4.42, 2.86):                                    # local x = +x of the game
        w = 2.5

        def hang(u, v):                                              # nails: both lower corners held, upper right one came off
            s = math.sin(u * math.pi * 3) ** 2
            q = max(0.0, (u - 0.70) / 0.30)
            fall = q * q * 0.34 * v
            return (0.05 * q * v, 0.034 + 0.018 * s * (0.4 + 0.6 * v) + 0.20 * q * v * (1 - 0.35 * v) + 0.010 * math.sin(v * 9 + u * 20), -0.035 * s * v - fall)
        cloth_sign(g, "banner", 0, 0, w, (30, 8), hang)
        wire(g, [(-1.22, 0.10, -0.12), (-1.23, 0.06, -0.26), (-1.21, 0.05, -0.40)], 0.002, "room_ivory")
        g.rod((-1.20, 0, 0.24), (-1.20, 0.03, 0.245), 0.003, 5, "steel")
    with on_front(g, 4.05, 2.06):
        swan(g, 0.0, 0.40, 0.44)
    with on_front(g, 4.05, 1.78):                                    # cork board
        w, h = 1.16, 0.80
        g.box(w, 0.012, h, (0, 0.008, 0), "room_cork", faces="Y", step=0.4)
        for s in (-1, 1):
            g.box(w + 0.05, 0.026, 0.03, (0, 0.013, s * (h / 2 + 0.010)), "room_pine", c=0.004)
            g.box(0.03, 0.026, h + 0.05, (s * (w / 2 + 0.010), 0.013, 0), "room_pine", c=0.004)
        rng = random.Random(23)
        y = 0.0148
        for i, (n, x, z, ww, t) in enumerate((("paper1", 0.42, 0.13, 0.20, 3), ("paper0", -0.02, -0.16, 0.19, -4), ("card0", 0.13, 0.25, 0.15, -3), ("card1", -0.10, 0.20, 0.15, 5), ("card2", -0.30, 0.27, 0.15, -2), ("card6", -0.44, 0.10, 0.16, 4),
                                              ("card3", 0.24, 0.05, 0.15, 2), ("card4", 0.42, -0.20, 0.15, -7), ("card5", -0.28, -0.02, 0.14, 3), ("card7", 0.22, -0.24, 0.15, 6), ("photo3", -0.38, -0.22, 0.22, -5), ("photo4", 0.02, 0.05, 0.17, 2))):
            with g.at(x, y + i * 0.0008, z, ry=t):
                a = K.ATLAS[n]
                hh = ww * a["h"] / a["w"]
                c = rng.uniform(0.004, 0.014)
                g.sign(a["sheet"], ww, hh, 0.0, -hh / 2, 0.0, 4, 4, lambda u, v: c * (1 - v) ** 2 + 0.3 * c * abs(2 * u - 1) ** 3, uv=a["uv"], smooth=True)
                g.ball(0.0062, (rng.uniform(-0.01, 0.01), 0.006, hh / 2 - 0.018), 8, 5, rng.choice(("room_red", "room_blue", "room_brass", "room_yellow")))
        for i in range(9):                                           # pins that hold nothing any more
            g.ball(0.0062, (rng.uniform(-0.5, 0.5), 0.018, rng.uniform(-0.34, 0.34)), 8, 5, rng.choice(("room_red", "room_blue", "room_brass")))
        with g.at(-0.60, 0.03, -0.10):                               # pencil on a string
            g.tube([(0, 0, 0.46), (0.004, 0.004, 0.2), (0.0, 0.004, 0.0)], 0.001, 3, "room_ivory", caps=False)
            g.rod((0.0, 0.004, 0.0), (0.006, 0.004, -0.12), 0.0038, 6, "room_yellow")
    with on_front(g, 5.30, 1.60):
        card_pic(g, "plate0", 0, 0, 0.012, 0.46, 2.2, 0.0025, "room_metal")
        card_pic(g, "plate1", 0.06, -0.165, 0.012, 0.46, -3.0, 0.0025, "room_metal")
    with on_front(g, 5.42, 2.27):                                    # over the pike, which comes with the props
        trough(g, 0.30, 0.36)


def cigarette_machine(g):
    """CHAPLAIN, six columns, exact money. Facing +Y, its back on the wall, middle at the origin."""
    W, H, D = 0.80, 0.98, 0.21
    m = "room_metal_dark"
    g.box(W, D, H, (0, D / 2, 0), m, c=0.012, step=0.4)
    a = K.ATLAS["cigs"]
    h = 0.70 * a["h"] / a["w"]
    pic(g, "cigs", 0, H / 2 - 0.05 - h / 2, D + 0.0035, 0.70)
    for s in (-1, 1):
        g.box(0.018, 0.022, h + 0.03, (s * 0.362, D + 0.004, H / 2 - 0.05 - h / 2), "chrome", c=0.004)
    for z in (H / 2 - 0.042, H / 2 - 0.058 - h):
        g.box(0.742, 0.022, 0.018, (0, D + 0.004, z), "chrome", c=0.004)
    for i in range(6):                                               # drawers
        x = 0.35 - (22 + i * 111 + 50) / 700 * 0.70
        out = 0.05 if i == 3 else 0.0
        g.box(0.088, 0.03 + out, 0.055, (x, D + (0.03 + out) / 2 - 0.004, -0.165), "chrome", c=0.006)
        g.box(0.050, 0.010, 0.012, (x, D + out + 0.030, -0.165), "room_black", c=0.002)
    for i in range(2):
        g.box(0.075, 0.012, 0.11, (-0.30 + i * 0.09, D + 0.005, -0.31), "chrome", c=0.004)
        g.box(0.004, 0.014, 0.028, (-0.30 + i * 0.09, D + 0.006, -0.29), "room_black", faces="Y")
    pic(g, "coin", 0.27, -0.29, D + 0.0015, 0.11)
    g.box(0.30, 0.014, 0.09, (0.02, D + 0.006, -0.42), "chrome", c=0.004)
    g.box(0.26, 0.010, 0.055, (0.02, D + 0.011, -0.425), "room_black", faces="Y")
    pic(g, "t_kev", 0.26, -0.40, D + 0.002, 0.10, 6)
    pic(g, "t_ask", -0.20, -0.215, D + 0.0015, 0.15, -4)
    for z in (-0.12, 0.30):                                          # dent and hinge
        g.cyl(0.009, 0.10, (W / 2 + 0.003, D - 0.02, z), 8, "iron_dark")


def tally(g):
    """Who won. A white board that is not white any more."""
    a = K.ATLAS["tally"]
    w = a["w"]
    h = a["h"]
    with on_front(g, -3.40, 2.20):
        with g.at(0, 0.012, 0, ry=-0.8):
            g.box(w, 0.012, h, (0, 0.006, 0), "room_ivory", faces="xXzZ")
            pic(g, "tally", 0, 0, 0.0125, w)
            for s in (-1, 1):
                g.box(w + 0.044, 0.020, 0.022, (0, 0.010, s * (h / 2 + 0.010)), "steel_brushed", c=0.004)
                g.box(0.022, 0.020, h + 0.044, (s * (w / 2 + 0.010), 0.010, 0), "steel_brushed", c=0.004)
                for t in (-1, 1):
                    g.box(0.034, 0.024, 0.034, (s * (w / 2 + 0.009), 0.012, t * (h / 2 + 0.009)), "room_black", c=0.006)
            g.box(0.42, 0.055, 0.008, (0.1, 0.034, -h / 2 - 0.018), "steel_brushed", c=0.002)
            g.box(0.42, 0.006, 0.018, (0.1, 0.060, -h / 2 - 0.012), "steel_brushed", c=0.002)
            for i, (x, m) in enumerate(((0.02, "room_red"), (0.17, "room_black"), (-0.05, "room_blue"))):
                g.cyl(0.0075, 0.12, (x - 0.06, 0.030 + 0.006 * i, -h / 2 - 0.006), 10, m, axis=(1, 0.05 * i, 0), c=0.002)
        wire(g, [(0.52, 0.030, -h / 2 - 0.01), (0.53, 0.035, -h / 2 - 0.20), (0.50, 0.03, -h / 2 - 0.30)], 0.0012, "room_ivory")
        g.cyl(0.0075, 0.12, (0.50, 0.03, -h / 2 - 0.42), 10, "room_red", c=0.002)


def trough(g, w, out=0.17):
    """Brass light over a picture, 2 w wide, on arms of a certain length."""
    for s in (-0.65 * w, 0.65 * w):
        g.tube(bend_path([(s, 0.0, 0.02), (s, 0.6 * out, 0.05), (s, out, 0.03)], 0.05, 4), 0.006, 6, "room_brass")
    us, vs = [-1 + i / 3 for i in range(7)], [rad(-10 + 200 * j / 8) for j in range(9)]
    g.grid(lambda u, v: (w * u, out + 0.036 * math.cos(v), 0.02 + 0.036 * math.sin(v)), us, vs, "room_brass")
    g.grid(lambda u, v: (w * u, out + 0.034 * math.cos(v), 0.02 + 0.034 * math.sin(v)), us, vs, "room_enamel", flip=True)
    g.rod((-w + 0.04, out, 0.018), (w - 0.04, out, 0.018), 0.011, 8, "lamp_warm")


def wall_l(g):
    with on_left(g, 8.52, 2.80):                                     # painted there before all this
        pic(g, "ghost", 0, 0, 0.0128, None)
    with on_left(g, 5.70, 1.56):                                     # brewery mirror; local x = +z of the game
        w = 1.25
        a = K.ATLAS["mirror"]
        h = w * a["h"] / a["w"]
        with g.at(0, 0.012, 0, rx=-2.0, ry=0.5):
            g.box(w, 0.008, h, (0, 0.012, 0), "room_mirror", faces="Y")
            pic(g, "mirror", 0, 0, 0.0168, w)
            for s in (-1, 1):
                g.box(w + 0.14, 0.036, 0.072, (0, 0.018, s * (h / 2 + 0.034)), "room_mahogany", c=0.012, grain=(1, 0, 0), step=0.5)
                g.box(0.072, 0.036, h + 0.14, (s * (w / 2 + 0.034), 0.018, 0), "room_mahogany", c=0.012, step=0.5)
        with g.at(0, 0, h / 2 + 0.10):
            trough(g, 0.34)
    with on_left(g, 6.965, 2.985):                                   # over the honours board, which comes with the props
        trough(g, 0.21)
    # shelf with cups over the mirror
    with on_left(g, 5.70, 2.40):
        g.box(1.86, 0.20, 0.026, (0, 0.10, 0), "room_mahogany", c=0.004, grain=(1, 0, 0), step=0.5)
        for s in (-0.80, 0.80):
            g.box(0.024, 0.17, 0.13, (s, 0.09, -0.078), "room_mahogany", c=0.006)
        for x, h, t in ((-0.80, 0.20, 10), (-0.58, 0.30, -14), (-0.32, 0.15, 30), (0.52, 0.24, 6), (0.74, 0.17, -20)):
            with g.at(x, 0.10, 0.013, rz=t):
                sides.cup(g, h)
        with g.at(0.10, 0.10, 0.013 + 0.02, rz=4):
            sides.m_ship(g, 0.52, "room_black", "room_ivory", 3, 5)
        with g.at(-0.14, 0.09, 0.013 + 0.115, ry=90):                # a cup that fell over in 2013
            pass
    with on_left(g, 7.10, 1.46):
        cigarette_machine(g)
    with on_left(g, 7.98, 1.66):
        card_pic(g, "procedure", 0, 0, 0.011, 0.50, -0.8, 0.006, "room_metal")
        for sx in (-1, 1):
            for sz in (-1, 1):
                screw(g, sx * 0.225, sz * 0.33, 0.0175, 0.006, "iron_dark")
    with on_left(g, 8.86, 0):
        framed(g, "photo4", -0.24, 1.74, 0.30, 1.2, "room_wood")
        framed(g, "photo3", 0.16, 1.60, 0.24, -2.4, "room_black")
        card_pic(g, "plate2", -0.04, 1.32, 0.012, 0.44, -2.0, 0.0025, "room_metal")
        pic(g, "card6", 0.62, 1.52, 0.012, 0.16, 5)
    # flags for a party nobody took down
    rng = random.Random(3)
    g.rod((-0.1, -4.56, 3.72), (-0.02, -4.56, 5.10), 0.0014, 3, "room_ivory", caps=False)
    for (p0, p1, sag, n) in (((-6.36, -4.62, 3.40), (-0.1, -4.56, 3.72), 0.40, 19), ((-0.1, -4.56, 3.72), (6.36, -4.50, 3.36), 0.44, 19)):
        p = droop(p0, p1, sag, n * 2)
        g.tube(p, 0.0022, 3, "room_ivory", caps=False)
        for i in range(n):
            if rng.random() < 0.16:
                continue
            a, b = Vector(p[i * 2]), Vector(p[i * 2 + 1])
            m = ("room_red", "room_ivory", "room_blue", "room_cloth3", "room_yellow")[i % 5]
            d = (b - a).normalized()
            s = Vector((d.y, -d.x, 0)) * rng.uniform(-0.05, 0.05)
            tip = (a + b) / 2 + Vector((0, 0, -0.24)) + s
            q = [tuple(a), tuple(b), tuple((b + tip) / 2 + s * 0.3), tuple(tip), tuple((a + tip) / 2 - s * 0.3)]
            nrm = tuple(d.cross(kit.Z))
            g.face(q, m, out=nrm)
            g.face(list(reversed(q)), m, out=tuple(-Vector(nrm)))


def panes(g):
    """Glass: display case, fridge, window. Faces only, looking into the room."""
    m = "room_pane"
    x0, x1, _, H, z0, z1 = L.SOLID["display_case"]
    W, D = z1 - z0, x1 - x0
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "right"):
        a, b = 0.56, H - 0.12
        for u, v in ((-W / 2 + 0.03, -0.016), (0.016, W / 2 - 0.03)):
            g.face([(u, D / 2 - 0.016, a), (v, D / 2 - 0.016, a), (v, D / 2 - 0.016, b), (u, D / 2 - 0.016, b)], m, out=(0, 1, 0))
        for s in (-1, 1):
            g.face([(s * (W / 2 - 0.016), -D / 2 + 0.03, a), (s * (W / 2 - 0.016), D / 2 - 0.03, a), (s * (W / 2 - 0.016), D / 2 - 0.03, b), (s * (W / 2 - 0.016), -D / 2 + 0.03, b)], m, out=(s, 0, 0))
        for z in (0.98, 1.38):                                       # shelves
            g.face([(-W / 2 + 0.03, -D / 2 + 0.03, z + 0.004), (W / 2 - 0.03, -D / 2 + 0.03, z + 0.004), (W / 2 - 0.03, D / 2 - 0.07, z + 0.004), (-W / 2 + 0.03, D / 2 - 0.07, z + 0.004)], m, out=(0, 0, 1))
            g.box(W - 0.06, 0.002, 0.008, (0, D / 2 - 0.069, z), "room_edge", faces="Y")
    x0, x1, _, _, z0, z1 = L.SOLID["drinks_fridge"]
    W, D, H = 0.62, 0.60, 1.84
    import back
    with back.fridge_at(g):
        y = D / 2 + 0.016 + 0.006
        g.face([(-W / 2 + 0.04, y, 0.30), (W / 2 - 0.04, y, 0.30), (W / 2 - 0.04, y, H - 0.285), (-W / 2 + 0.04, y, H - 0.285)], m, out=(0, 1, 0))
    x0, x1, y0, y1 = L.WINDOW
    fy = 6 + 0.124
    g.face([(x0, fy, y0), (x1, fy, y0), (x1, fy, y1), (x0, fy, y1)], m, out=(0, -1, 0))


def build(g, zone):
    {"wall_l": wall_l, "wall_r": wall_r, "panes": panes}[zone](g)
