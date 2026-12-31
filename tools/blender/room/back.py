"""Back of the room: Dale's counter, the wall of model kits, radiator, fridge, the corner with the mop."""
import math
import os
import random

from common import *  # noqa: F401,F403
import common as K
import kit
import parts
import plan as L


# what the makers of the small things have finished: ours stays away then
OWN = {k: any(os.path.exists(os.path.join(kit.ROOT, "game", "assets", "room", "props", n + ".glb")) for n in v) for k, v in {"amplifier": ("pa_amplifier",), "microphone": ("pa_microphone", "microphone", "desk_microphone"), "till": ("till", "cash_register")}.items()}


def dymo(g, x, z, y, w=0.07, mat="room_red"):
    g.box(w, 0.001, 0.010, (x, y, z), mat, faces="Y")


def amplifier(g):
    """PA from the closed bingo hall: grey-green front, six knobs, a meter, valves glowing through the grille on top."""
    W, H, D = 0.50, 0.235, 0.34
    g.box(W, D, H, (0, -D / 2 + 0.02, H / 2 + 0.015), "room_metal_green", c=0.008)
    pic(g, "amp", 0, H / 2 + 0.015, 0.0215, 0.475)
    for s in (-1, 1):
        g.box(0.018, 0.03, H, (s * (W / 2 - 0.004), 0.032, H / 2 + 0.015), "room_metal_dark", c=0.003)
        g.tube(bend_path([(s * (W / 2 - 0.004), 0.045, 0.06), (s * (W / 2 - 0.004), 0.075, 0.06), (s * (W / 2 - 0.004), 0.075, H - 0.03), (s * (W / 2 - 0.004), 0.045, H - 0.03)], 0.015, 3), 0.005, 6, "chrome")
        for y in (-0.03, -0.27):
            g.cyl(0.014, 0.015, (s * 0.2, y, 0), 8, "rubber")
    for i in range(6):
        x = -(-0.2375 + (90 + i * 156) / 960 * 0.475)
        z = 0.015 + H / 2 + 0.104 - 292 / 420 * 0.2078
        a = (40, -30, 95, 10, 60, 120)[i]
        with g.at(x, 0.022, z, rx=-90):
            g.lathe([(0.021, 0), (0.0195, 0.004), (0.0165, 0.016), (0.0155, 0.018), (0.0004, 0.018)], 14, "plastic_black")
            with g.at(rz=a):
                g.box(0.003, 0.014, 0.001, (0, 0.007, 0.0187), "room_ivory", faces="Z")
    pic(g, "vu", 0.0, 0.17, 0.0225, 0.085)
    g.box(0.095, 0.004, 0.064, (0.0, 0.0215, 0.17), "room_black", c=0.001)
    for x, m in ((-0.10, "room_glow_red"), (-0.13, "room_glow_amber")):
        g.ball(0.0052, (x, 0.025, 0.165), 8, 5, m)
    with g.at(0, -D + 0.02, 0, rz=180):                              # its back is what the customers see
        pic(g, "amp_back", 0, H / 2 + 0.015, 0.0015, 0.475)
        for i in range(5):
            if i != 2:
                g.cyl(0.0085, 0.022, (0.2375 - (420 + i * 112) / 960 * 0.475, 0.001, 0.015 + H / 2 + 0.104 - 202 / 420 * 0.2078), 10, "plastic_black", axis=(0, 1, 0), c=0.002)
        for i, x in ((0, 0.03), (1, -0.025), (3, -0.136)):
            x0 = 0.2375 - (420 + i * 112) / 960 * 0.475
            z0 = 0.015 + H / 2 + 0.104 - 202 / 420 * 0.2078
            wire(g, [(x0, 0.02, z0), (x0, 0.045, z0 - 0.01), (x0 - 0.015, 0.045, 0.03), (x0 - 0.05, 0.035, 0.006), (-0.272 - 0.008 * i, 0.028, 0.005), (-0.275 - 0.010 * i, -0.10, 0.005), (-0.285, -0.31, 0.005)], 0.0032, ("rubber", "room_red", "rubber", "room_ivory")[i])
    for i in range(11):                                              # slots on top, light under them
        g.box(0.30, 0.007, 0.001, (0.03, -0.06 - i * 0.018, H + 0.0156), "room_glow_amber" if i in (4, 5, 6) else "room_black", faces="Z")


def microphone(g):
    g.lathe([(0.075, 0), (0.078, 0.006), (0.070, 0.018), (0.022, 0.030), (0.012, 0.045)], 20, "iron_dark")
    g.rod((0, 0, 0.03), (0, 0, 0.20), 0.006, 8, "chrome")
    p = bend_path([(0, 0, 0.19), (0, 0, 0.30), (0, 0.10, 0.36)], 0.09, 6)
    g.tube(p, 0.0058, 8, "chrome")
    with g.at(0, 0.10, 0.36, rx=-62):
        g.lathe([(0.012, -0.012), (0.017, 0.0), (0.019, 0.03), (0.030, 0.045), (0.033, 0.075), (0.026, 0.098), (0.0005, 0.106)], 16, "chrome", mats=["iron_dark", "chrome", "chrome", "steel_brushed", "steel_brushed", "steel_brushed"])
        for z in (0.052, 0.062, 0.072, 0.082):
            g.torus(0.0325, 0.0016, (0, 0, z), 16, 4, "iron_dark")
    g.box(0.02, 0.012, 0.008, (0, 0.045, 0.026), "room_red", c=0.002)


def till(g):
    """Mechanical till with a green display somebody has added."""
    g.box(0.42, 0.44, 0.11, (0, 0, 0.055), "room_metal_dark", c=0.008)
    g.box(0.38, 0.008, 0.075, (0, 0.222, 0.052), "room_metal", c=0.003)
    g.tube(bend_path([(-0.05, 0.224, 0.05), (-0.05, 0.245, 0.05), (0.05, 0.245, 0.05), (0.05, 0.224, 0.05)], 0.01, 3), 0.004, 6, "chrome")
    prof = [(-0.20, 0.11), (0.19, 0.11), (0.19, 0.15), (0.02, 0.27), (-0.04, 0.40), (-0.20, 0.40)]
    with g.at(0, 0, 0, rz=90):
        with g.part():
            for x in (-0.19, 0.19):
                g.face([(p[0], x, p[1]) for p in prof], "room_metal_dark", out=(0, x, 0))
            for a, b in zip(prof, prof[1:] + prof[:1]):
                q = [(a[0], -0.19, a[1]), (a[0], 0.19, a[1]), (b[0], 0.19, b[1]), (b[0], -0.19, b[1])]
                g.face(q, "room_metal_dark", out=((a[0] + b[0]) / 2 + 0.02, 0, (a[1] + b[1]) / 2 - 0.24), wear=0.6)
    s = Vector((0, 0.17, -0.12)).normalized()
    n = Vector((0, 0.12, 0.17)).normalized()
    for r in range(5):
        for c in range(9):
            p = Vector((-0.152 + c * 0.038, 0.045, 0.2585)) + s * (0.030 * r) + n * 0.006
            m = "room_ivory" if c < 6 else ("room_red" if c == 6 else "room_green" if c == 7 else "room_black")
            with g.at(m=Matrix.Translation(p) @ kit.frame(n)):
                g.cyl(0.0125, 0.012, (0, 0, 0), 9, m, c=0.003)
    with g.at(0, 0.0, 0.40):
        g.box(0.26, 0.10, 0.10, (0, -0.10, 0.052), "room_metal_dark", c=0.006)
        pic(g, "till", 0, 0.055, -0.0485, 0.22)
        with g.at(0, -0.1, 0, rz=180):
            pic(g, "till", 0, 0.055, 0.0515, 0.22)
    g.cyl(0.012, 0.10, (-0.21, -0.02, 0.22), 10, "chrome", axis=(-1, 0, 0))
    g.ball(0.022, (-0.32, -0.02, 0.22), 10, 7, "room_wood")


def bingo_cage(g):
    """Wire ball with numbered balls in it, on a stand with a crank."""
    r = 0.125
    g.box(0.24, 0.15, 0.018, (0, 0, 0.009), "room_wood", c=0.005)
    for s in (-1, 1):
        g.tube(bend_path([(s * 0.105, 0, 0.015), (s * 0.150, 0, 0.09), (s * 0.150, 0, 0.175)], 0.03, 4), 0.005, 6, "room_brass")
    g.rod((-0.19, 0, 0.175), (0.19, 0, 0.175), 0.004, 6, "room_brass")
    g.tube([(-0.19, 0, 0.175), (-0.19, 0.0, 0.115), (-0.23, 0, 0.115)], 0.0042, 6, "room_brass")
    g.cyl(0.010, 0.04, (-0.23, 0, 0.115), 8, "room_wood", axis=(-1, 0, 0))
    with g.at(0, 0, 0.175, ry=90):
        for k in range(12):
            a = math.tau * k / 12
            g.tube([(r * math.sin(rad(t)) * math.cos(a), r * math.sin(rad(t)) * math.sin(a), r * math.cos(rad(t))) for t in range(8, 173, 14)], 0.0016, 4, "room_brass")
        for t in (30, 60, 90, 120, 150):
            g.torus(r * math.sin(rad(t)), 0.0016, (0, 0, r * math.cos(rad(t))), 22, 4, "room_brass")
    rng = random.Random(8)
    for i in range(24):
        a, q = rng.uniform(0, math.tau), 0.085 * math.sqrt(rng.random())
        z = 0.175 - math.sqrt(max(0.0, (r - 0.012) ** 2 - q * q)) + 0.011 + (i % 3) * 0.013
        g.ball(0.0112, (q * math.cos(a), q * math.sin(a), z), 8, 6, ("room_enamel", "room_red", "room_enamel", "room_yellow", "room_blue")[i % 5])


def bank_lamp(g):
    """Green glass over brass, for reading invoices one does not mean to pay."""
    g.lathe([(0.086, 0), (0.088, 0.005), (0.083, 0.011), (0.066, 0.014), (0.062, 0.021), (0.034, 0.027), (0.018, 0.040), (0.011, 0.058)], 30, "room_brass_old")
    g.lathe([(0.0095, 0.05), (0.0085, 0.13), (0.013, 0.137), (0.015, 0.146), (0.013, 0.155), (0.0085, 0.162), (0.0075, 0.268), (0.012, 0.272), (0.012, 0.282), (0.004, 0.290)], 16, "room_brass_old")
    z0 = 0.300
    for s in (-1, 1):                                                # the fork that holds the shade
        g.tube(bend_path([(0, 0, 0.262), (s * 0.05, -0.004, 0.262), (s * 0.128, -0.006, 0.274), (s * 0.128, -0.004, z0 - 0.004)], 0.025, 5), 0.0036, 7, "room_brass_old")
        g.cyl(0.0075, 0.010, (s * 0.128, -0.004, z0 - 0.004), 10, "room_brass_old", axis=(s, 0, 0), c=0.002)
    nu, nv = 44, 26
    us = [math.sin(math.pi / 2 * (-1 + 2 * i / nu)) * 0.35 + (-1 + 2 * i / nu) * 0.65 for i in range(nu + 1)]
    vs = [rad(-97 + 194 * j / nv) for j in range(nv + 1)]

    def shade(a, b, c):
        def f(u, v):                                                 # long trough whose ends are round
            k = max(0.0, 1 - abs(u) ** 7) ** (1 / 3.2)
            return (a * u, b * math.sin(v) * (0.30 + 0.70 * k), c * math.cos(v) * k + 0.004)
        return f
    with g.at(0, 0, z0, rx=-9):
        f = shade(0.128, 0.064, 0.058)
        for i in range(nu):                                          # lit from inside: bright over the tube and low down, dark at the ends and on top
            for j in range(nv):
                k = (1 - abs((us[i] + us[i + 1]) / 2) ** 2.4) * (0.30 + 0.70 * abs((vs[j] + vs[j + 1]) / 2) / vs[-1])
                g.face([f(us[i], vs[j]), f(us[i + 1], vs[j]), f(us[i + 1], vs[j + 1]), f(us[i], vs[j + 1])], "room_shade_green", smooth=True, dirt=0.25 + 0.75 * k, out=(f(us[i], vs[j])[0] * 0.2, math.sin((vs[j] + vs[j + 1]) / 2), math.cos((vs[j] + vs[j + 1]) / 2)))
        g.grid(shade(0.1255, 0.0615, 0.0555), us, vs, "room_enamel", flip=True)
        for j in (0, -1):                                            # the edge of the glass
            f, h = shade(0.128, 0.064, 0.058), shade(0.1255, 0.0615, 0.0555)
            g.grid(lambda u, v: f(u, vs[j]) if (v > 0) == (j == 0) else h(u, vs[j]), us, [0, 1], "room_green")
        g.rod((-0.092, 0, 0.014), (0.092, 0, 0.014), 0.0125, 10, "lamp_warm")
        for s in (-1, 1):
            g.cyl(0.0135, 0.016, (s * 0.092, 0, 0.014), 10, "room_brass_old", axis=(s, 0, 0))
    for i in range(13):                                              # chain to pull
        g.ball(0.0021, (0.060, 0.020 + 0.0004 * i, z0 - 0.004 - i * 0.0062), 5, 4, "room_brass_old")
    g.ball(0.0055, (0.060, 0.0255, z0 - 0.088), 8, 6, "room_brass_old")


def telephone(g):
    """Desk telephone, dialled by hand. It rings on Tuesdays."""
    m = "room_red"
    rows = [(0.000, 0.098, -0.092, 0.078), (0.004, 0.106, -0.100, 0.086), (0.015, 0.106, -0.100, 0.086), (0.019, 0.1025, -0.0985, 0.083), (0.076, 0.014, -0.087, 0.065),
            (0.083, 0.002, -0.083, 0.0605), (0.0875, -0.008, -0.077, 0.054), (0.0895, -0.024, -0.064, 0.038), (0.0898, -0.0439, -0.0441, 0.0004)]           # height, front, back, half width

    def body(u, k):
        z, yf, yb, hx = rows[k]
        a = u * math.tau
        c, s = math.cos(a), math.sin(a)
        q = lambda v: math.copysign(abs(v) ** 0.42, v)                # noqa: E731
        return (hx * q(c), (yf + yb) / 2 + (yf - yb) / 2 * q(s), z)
    g.grid(body, [i / 44 for i in range(45)], list(range(len(rows))), m)
    with g.at(0, 0.0585, 0.0478, rx=-32.5):                           # the dial on the slope
        g.lathe([(0.0470, -0.004), (0.0470, 0.0035), (0.0445, 0.0058), (0.0405, 0.0060)], 40, "room_black")
        g.cyl(0.0406, 0.0030, (0, 0, 0.0025), 36, "room_ivory")
        hole = [(0.0285 * math.cos(rad(38 + i * 28)), 0.0285 * math.sin(rad(38 + i * 28))) for i in range(10)]
        for x, y in hole:
            g.cyl(0.0021, 0.0003, (x, y, 0.0056), 7, "room_black")
        g.plate(circle(0.0372, 40), 0.0016, "room_cream", holes=[circle(0.0058, 14, x, y) for x, y in hole], z=0.0084)
        g.lathe([(0.0165, 0.0080), (0.0165, 0.0104), (0.0150, 0.0116), (0.0138, 0.0112)], 26, "room_chrome")
        g.cyl(0.0139, 0.0008, (0, 0, 0.0104), 22, "room_paper")
        g.tube([(0.0415, -0.0165, 0.006), (0.0395, -0.0160, 0.0108), (0.0300, -0.0125, 0.0112)], 0.0014, 6, "room_chrome")
    y = -0.043
    for s in (-1, 1):                                                 # horns the receiver lies between
        for q in (-1, 1):
            g.tube([(s * 0.0465, y + q * 0.021, 0.084), (s * 0.0480, y + q * 0.0235, 0.099), (s * 0.0485, y + q * 0.0250, 0.110), (s * 0.0485, y + q * 0.0252, 0.1135)], 0.0056, 10, m, radii=[0.0066, 0.0056, 0.0050, 0.0022])
        g.cyl(0.0060, 0.012, (s * 0.0475, y, 0.086), 10, "room_chrome", c=0.002)

    def grip(u, v):
        e = abs(u) ** 3.4
        a = v * math.tau
        return (0.099 * u, y + (0.0128 + 0.0052 * e) * math.cos(a), 0.1235 - 0.0110 * u * u + (0.0098 + 0.0050 * e) * math.sin(a))
    g.grid(grip, [-1 + i / 14 for i in range(29)], [i / 18 for i in range(19)], m, flip=True)
    for s in (-1, 1):
        with g.at(s * 0.0985, y, 0.1045, ry=-s * 9):
            g.lathe([(0.0004, 0.0245), (0.0100, 0.0232), (0.0190, 0.0178), (0.0248, 0.0090), (0.0268, 0.0010), (0.0268, -0.0030), (0.0252, -0.0036), (0.0252, -0.0052), (0.0272, -0.0060), (0.0268, -0.0120), (0.0230, -0.0150), (0.0004, -0.0135)][::-1], 28, m)
    # curly lead, stretched by somebody walking up and down
    path = [Vector(q) for q in ((-0.104, y, 0.094), (-0.124, y - 0.004, 0.060), (-0.139, y - 0.022, 0.018), (-0.126, y - 0.052, 0.0062), (-0.090, y - 0.078, 0.0060), (-0.052, y - 0.080, 0.0062), (-0.034, y - 0.056, 0.010))]
    fine = []
    for i in range(len(path) - 1):
        a, b, c, d = path[max(0, i - 1)], path[i], path[i + 1], path[min(len(path) - 1, i + 2)]
        for k in range(40):
            t = k / 40
            fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    turns, out = 44, []
    for i in range(turns * 7):
        t = i / (turns * 7) * (len(fine) - 2)
        k = int(t)
        p = fine[k].lerp(fine[k + 1], t - k)
        d = (fine[k + 1] - fine[k]).normalized()
        n = d.cross(Vector((0.3, 0.2, 1.0))).normalized()
        w = d.cross(n)
        a = i / 7 * math.tau
        out.append(p + (n * math.cos(a) + w * math.sin(a)) * 0.0042)
    g.tube(out, 0.00125, 4, m, caps=False)
    wire(g, [(0.03, -0.095, 0.008), (0.03, -0.125, 0.0025), (-0.10, -0.135, 0.0025), (-0.185, -0.060, 0.0025), (-0.260, -0.010, 0.0025)], 0.0022, "rubber", 5, 0.03)


def counter(g):
    x0, x1, _, H, z0, z1 = L.SOLID["counter"]
    cx, cz, Ln, W = (x0 + x1) / 2, (z0 + z1) / 2, z1 - z0, x1 - x0
    rng = random.Random(5)
    with stand(g, cx, cz, "right"):                                  # front to the room; local x = +z of the game
        h = H - 0.045
        g.box(Ln - 0.06, W - 0.10, h, (0, -0.02, h / 2), "room_boards", faces="xXYy", step=0.8)
        # panelled front
        for i in range(5):
            x = -Ln / 2 + 0.05 + i * (Ln - 0.10) / 4
            g.box(0.085, 0.030, h - 0.18, (x, W / 2 - 0.055, 0.12 + (h - 0.18) / 2), "room_mahogany", c=0.004)
        for z, hh in ((0.155, 0.09), (h - 0.06, 0.10)):
            g.box(Ln, 0.032, hh, (0, W / 2 - 0.055, z), "room_mahogany", c=0.004, grain=(1, 0, 0), step=0.7)
        g.box(Ln, 0.034, 0.11, (0, W / 2 - 0.048, 0.055), "room_black", c=0.008, step=0.5)
        for i in range(4):
            x = -Ln / 2 + 0.05 + (i + 0.5) * (Ln - 0.10) / 4
            w = (Ln - 0.10) / 4 - 0.085
            g.box(w, 0.02, 0.62, (x, W / 2 - 0.072, 0.53), "room_mahogany", faces="Y")
            g.box(w - 0.09, 0.022, 0.53, (x, W / 2 - 0.062, 0.53), "room_mahogany", c=0.010)
        g.box(Ln + 0.06, W + 0.06, 0.045, (0, 0.0, H - 0.0225), "room_mahogany", c=0.008, grain=(1, 0, 0), step=0.35, mats={})
        g.box(Ln + 0.064, 0.004, 0.018, (0, W / 2 + 0.031, H - 0.0225), "room_brass", c=0.001)
        g.tube(bend_path([(-Ln / 2 + 0.1, W / 2 - 0.03, 0.17), (-Ln / 2 + 0.1, W / 2 + 0.06, 0.17), (Ln / 2 - 0.1, W / 2 + 0.06, 0.17), (Ln / 2 - 0.1, W / 2 - 0.03, 0.17)], 0.04, 4), 0.014, 10, "room_brass")
        for i in range(3):
            g.box(0.02, 0.09, 0.025, (-0.8 + i * 0.8, W / 2 + 0.015, 0.17), "room_brass", c=0.004)
        for i in range(8):
            g.stain((-1.2 + i * 0.35, W / 2, 0.0), (0.3, 0.3, 0.28), 0.35)
        # on the front: price list, league rules
        card_pic(g, "paint", 0.9375, 0.62, W / 2 - 0.0505, 0.36, 1.2)
        card_pic(g, "calendar", -0.98, 0.60, W / 2 - 0.0485, 0.22, -3, 0.001, curl=0.012)
        # on top. The customer's side is +y
        if not OWN["till"]:
            with g.at(-0.86, -0.02, H, rz=180):                      # till looks to Dale
                till(g)
        if not OWN["amplifier"]:                                     # the good one comes with the props
            with g.at(0.66, -0.03, H, rz=176):
                amplifier(g)
        if not OWN["microphone"]:
            with g.at(0.06, -0.06, H, rz=190):
                microphone(g)
        for i, (m, r) in enumerate((("room_yellow", 4), ("room_ivory", -5))):      # two directories under the monitor of the props
            with g.at(1.115, -0.015, H + 0.021 + i * 0.041, rz=r):
                g.box(0.285, 0.215, 0.040, (0, 0, 0), m, c=0.003)
                g.box(0.291, 0.205, 0.032, (0, -0.007, 0), "room_paper", faces="xX")
                g.box(0.279, 0.219, 0.032, (0, -0.002, 0), "room_paper", faces="y")
                pic(g, "dir%d" % i, 0, 0, 0.1081, 0.280)
        with g.at(0.17, 0.115, H, rz=168):
            telephone(g)
        with g.at(0.60, 0.250, H, rz=-10):                           # bell
            g.lathe([(0.040, 0), (0.042, 0.004), (0.040, 0.010), (0.036, 0.024), (0.024, 0.036), (0.006, 0.041), (0.005, 0.048), (0.0004, 0.048)], 18, "room_brass")
        with g.at(0.30, -0.12, H):                                   # spike with bills
            g.cyl(0.04, 0.012, (0, 0, 0), 12, "iron_dark", c=0.003)
            g.rod((0, 0, 0.01), (0, 0, 0.17), 0.0016, 5, "steel")
            for i in range(14):
                with g.at(0, 0, 0.014 + i * 0.0065, rz=rng.uniform(0, 360), rx=rng.uniform(-3, 3)):
                    g.box(0.085, 0.13, 0.0012, (rng.uniform(-.02, .02), rng.uniform(-.03, .03), 0), "room_paper" if i % 3 else "room_ivory")
        with g.at(-0.46, -0.155, H):
            bank_lamp(g)
    # behind the counter: lino, his stool, shelf on the wall, keys, the flap
    g.region(rect(-6.38, 2.75, -5.46, 5.95), mat="room_lino", step=0.4, z=0.004)
    g.box(0.92, 0.03, 0.005, (-5.92, 2.76, 0.004), "room_brass", c=0.001)
    file_no = 0
    with on_left(g, -4.15, 0):                                       # local x = +z of the game
        for k, (z, keep) in enumerate(((1.34, (0.46, 0.95)), (1.70, (-0.63, 0.08)), (2.10, (0.28, 0.72)))):         # keep: for the hall's drum, the radio with the wedding, and the fan
            def skip(x, w):                                          # where the next thing of this width can begin
                return keep[1] if x + w > keep[0] and x < keep[1] else x
            g.box(1.95, 0.20, 0.022, (0, 0.10, z), "room_pine", c=0.003, step=0.5)
            for s in (-0.8, 0, 0.8):
                g.box(0.02, 0.17, 0.10, (s, 0.09, z - 0.06), "iron_dark", c=0.002)
            x = -0.94
            r = random.Random(40 + k)
            while x < 0.90:
                q = r.random()
                if q < 0.35:
                    n = r.uniform(0.16, 0.36)
                    x = skip(x, n)
                    if x > 0.86:
                        break
                    file_no = files(g, x, min(0.95, x + n + 0.03), z + 0.011, 0.17, r, 0.190, file_no)
                    x += n + 0.02
                elif q < 0.72:
                    w = 0.25
                    x = skip(x, 0.26)
                    if x > 0.80:
                        break
                    b = r.randrange(32)
                    for i in range(r.randrange(2, 5)):
                        kitbox(g, b // 8 * 8 + (b + i) % 8, 0.36, w, 0.05, (x + 0.125, 0.10, z + 0.011 + i * 0.0505), r.uniform(-2, 2), "short")
                    x += 0.27
                else:
                    x = skip(x, 0.22)
                    if x > 0.86:
                        break
                    for i in range(r.randrange(4, 6)):
                        for j in range(2):
                            for k2 in range(1 + (r.random() < 0.35)):
                                tinlet(g, x + 0.02 + i * 0.041 + r.uniform(-.003, .003), 0.165 - j * 0.043 + r.uniform(-.004, .004), z + 0.011 + k2 * 0.0345, r.choice(("room_red", "room_blue", "room_green", "room_yellow", "room_black", "room_ivory", "room_cream")), r)
                    x += 0.24
        with g.at(0.715, 0.115, 1.351, rz=6):
            bingo_cage(g)
        for i in range(12):                                          # keys
            x = -0.86 + (i % 6) * 0.09
            z = 1.18 - (i // 6) * 0.11
            hookx = (x, 0.012, z)
            g.rod((x, 0, z), hookx, 0.0018, 4, "room_brass", caps=False)
            if i % 5 != 2:
                g.torus(0.010, 0.0012, (x, 0.012, z - 0.010), 10, 4, "steel", (0.2, 1, 0))
                g.box(0.008, 0.002, 0.045, (x, 0.012, z - 0.042), "room_brass", c=0.0006)
        g.box(0.62, 0.010, 0.27, (-0.63, 0.005, 1.11), "room_pine", c=0.002)
        card_pic(g, "pegs", 0.32, 1.12, 0.004, 0.55, 0.5, 0.012, "room_pine")
        for i in range(8):
            if i in (1, 4, 6):
                continue
            x = 0.32 + 0.275 - (56 + i * 84) / 700 * 0.55
            g.box(0.010, 0.020, 0.075, (x, 0.026, 1.075), ("room_wood", "room_red", "plastic_orange", "room_yellow", "room_green", "room_blue", "room_metal", "room_black")[i], c=0.002)
        with g.at(0.86, 0, 1.10):
            pic(g, "t_pay", 0, 0.14, 0.013, None, 3)
    # the bits of the hall that came with the amplifier: call display over the office door
    with on_back(g, (L.OFFICE[0] + L.OFFICE[1]) / 2 + 0.02, 2.34):
        g.box(0.52, 0.10, 0.24, (0, 0.05, 0), "room_metal_dark", c=0.010)
        pic(g, "call", 0, -0.01, 0.1015, 0.40)
        g.box(0.46, 0.002, 0.02, (0, 0.1005, 0.092), "room_red", faces="Y")
    with on_back(g, -5.06, 1.62):
        card_pic(g, "office", 0, 0, 0.012, 0.28, 0.5)
        socket(g, 0.0, -0.45, 0.012, 1, (1,))
    # safe in the corner, papers and a dying plant on it
    x0, x1, _, h, z0, z1 = L.SOLID["safe"]
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2 - 0.0, "right"):
        w, d = z1 - z0 - 0.03, x1 - x0
        g.box(w, d - 0.05, 0.74, (0, -0.02, 0.40), "room_metal_green", c=0.018)
        g.box(w - 0.08, 0.03, 0.64, (0, d / 2 - 0.035, 0.40), "room_metal_green", c=0.012)
        g.cyl(0.045, 0.03, (0.08, d / 2 - 0.02, 0.50), 20, "steel_brushed", axis=(0, 1, 0), c=0.006)
        for a in (0, 60, 120):
            c, s = math.cos(rad(a)) * 0.075, math.sin(rad(a)) * 0.075
            g.rod((0.08 - c, d / 2 + 0.005, 0.32 - s), (0.08 + c, d / 2 + 0.005, 0.32 + s), 0.007, 7, "steel_brushed")
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.cyl(0.03, 0.035, (sx * w * 0.38, sy * 0.2 - 0.02, 0), 10, "iron_dark")


def shelves(g):
    """The wall of kits: three bays of steel shelving, six shelves, hardly a gap."""
    x0, x1, _, H, z0, z1 = L.SOLID["kit_shelves"]
    D = 0.42
    bays = 3
    w = (x1 - x0) / bays
    zs = L.BOARDS_BACK
    rng = random.Random(77)
    y0 = 0.02
    with stand(g, x1, L.ZB, "front"):                                # local x runs from the right end to the left (viewer), 0..6
        m = "room_metal_dark"
        for i in range(bays + 1):
            for y in (y0 + 0.02, y0 + D - 0.02):
                g.angle((i * w + (0.0 if i else 0.02), y, 0), (i * w + (0.0 if i else 0.02), y, H), 0.038, 0.004, m, up=(0, 1 if y < 0.2 else -1, 0), flip=i == bays, step=1.0)
        for b in range(bays):
            a = b * w
            for k, z in enumerate(zs):
                sag = 0.012 if 0 < k < 6 else 0.004
                n = 6
                for i in range(n):
                    u0, u1 = i / n, (i + 1) / n
                    s0, s1 = (-sag * math.sin(math.pi * u) for u in (u0, u1))
                    xa, xb = a + 0.01 + (w - 0.02) * u0, a + 0.01 + (w - 0.02) * u1
                    for q, o in (([(xa, y0, z + s0), (xb, y0, z + s1), (xb, y0 + D, z + s1), (xa, y0 + D, z + s0)], (0, 0, 1)), ([(xa, y0, z + s0 - 0.03), (xb, y0, z + s1 - 0.03), (xb, y0 + D, z + s1 - 0.03), (xa, y0 + D, z + s0 - 0.03)], (0, 0, -1)),
                                 ([(xa, y0 + D, z + s0 - 0.03), (xb, y0 + D, z + s1 - 0.03), (xb, y0 + D, z + s1), (xa, y0 + D, z + s0)], (0, 1, 0))):
                        g.face(q, m, out=o, wear=0.35)
                top = (zs[k + 1] if k + 1 < len(zs) else 3.12) - z - 0.055
                if k == len(zs) - 1:
                    top = 0.27
                stack_with(g, a + 0.03, a + w - 0.03, z + 0.001, top, D, rng, y0 + D - 0.012, 0.93, ((b * 2 + k) % 4) * 8, [q for r, q in L.SHOW_BACK if r == k and a < q < a + w])
                # price rail
                for i in range(rng.randrange(3, 6)):
                    g.box(0.055, 0.001, 0.028, (a + rng.uniform(0.15, w - 0.15), y0 + D + 0.0008, z - 0.012), rng.choice(("room_paper", "room_yellow", "room_paper")), faces="Y", dirt=0.9)
        # strip lamp along the top, throwing light down the spines and past the heads in front of them
        for x in (1.5, 4.5):
            for s in (-0.7, 0.7):
                g.tube(bend_path([(x + s, y0 + D - 0.02, H - 0.02), (x + s, y0 + D + 0.05, H + 0.13), (x + s, y0 + D + 0.34, H + 0.13)], 0.06, 4), 0.008, 6, m)
            with g.at(x, y0 + D + 0.36, H + 0.13, rx=28):
                g.box(1.62, 0.10, 0.05, (0, 0, 0.02), "room_metal_dark", c=0.008)
                g.box(1.60, 0.085, 0.002, (0, 0, -0.006), "room_enamel", faces="z")
                g.rod((-0.76, 0, -0.018), (0.76, 0, -0.018), 0.013, 8, "lamp_warm")
                for s in (-1, 1):
                    g.box(0.02, 0.03, 0.04, (s * 0.775, 0, -0.016), "room_ivory", c=0.004)
        wire(g, [(3.75, y0 + D + 0.33, H + 0.15), (3.0, y0 + D + 0.10, H + 0.02), (2.25, y0 + D + 0.33, H + 0.15)], 0.004)
        wire(g, [(2.25, y0 + D + 0.33, H + 0.15), (0.4, y0 + 0.1, H + 0.06), (-0.10, 0.02, H + 0.10), (-0.10, 0.02, 1.10)], 0.004)
    # ladder
    with stand(g, -1.08, -5.20, "front", turn=8):
        for s in (-1, 1):
            g.bar((s * 0.20, 0.20, 0), (s * 0.155, -0.02, 1.42), 0.055, 0.022, "room_pine", up=(0, 1, 0), c=0.003)
            g.bar((s * 0.19, -0.24, 0), (s * 0.150, -0.05, 1.38), 0.035, 0.018, "room_pine", up=(0, 1, 0), c=0.003)
        for i in range(5):
            t = (i + 1) / 6
            z = 1.42 * t
            g.box(0.42 - 0.085 * t, 0.10, 0.020, (0, 0.20 - 0.22 * t - 0.01, z), "room_pine", c=0.003)
        g.box(0.36, 0.17, 0.022, (0, -0.03, 1.43), "room_wood", c=0.004)
        g.rod((-0.17, -0.18, 0.5), (0.17, -0.18, 0.5), 0.008, 6, "room_pine")
        kitbox(g, 13, 0.36, 0.25, 0.055, (0.0, -0.02, 1.4415), 14, "long")
        kitbox(g, 16, 0.34, 0.24, 0.05, (0.01, -0.03, 1.4970), -9, "long")


def radiator(g, w, h=0.62, z0=0.14, mat="room_cream"):
    """Cast radiator, sections 6 cm apart."""
    n = int(w / 0.062)
    for i in range(n):
        x = -w / 2 + (i + 0.5) * w / n
        with g.part():
            for y in (0.055, 0.115):
                g.tube([(x, y, z0 + 0.035), (x, y, z0 + 0.10), (x, y, z0 + h - 0.10), (x, y, z0 + h - 0.035)], 0.018, 7, mat, radii=[0.024, 0.0165, 0.0165, 0.024], caps=False)
            for z in (z0 + 0.03, z0 + h - 0.03):
                g.tube([(x, 0.026, z), (x, 0.055, z), (x, 0.115, z), (x, 0.146, z)], 0.028, 8, mat, radii=[0.012, 0.029, 0.029, 0.012])
    for z in (z0 + 0.03, z0 + h - 0.03):
        g.rod((-w / 2 - 0.02, 0.085, z), (w / 2 + 0.02, 0.085, z), 0.019, 8, mat)
    for x in (-w / 2 + 0.12, w / 2 - 0.12):
        g.box(0.03, 0.10, z0 + 0.01, (x, 0.085, (z0 + 0.01) / 2), mat, c=0.006)
    g.cyl(0.022, 0.05, (w / 2 + 0.02, 0.085, z0 + 0.03), 10, "room_brass", axis=(1, 0, 0), c=0.004)
    with g.at(w / 2 + 0.055, 0.085, z0 + 0.05):
        g.lathe([(0.018, 0), (0.024, 0.01), (0.022, 0.028), (0.0004, 0.032)], 10, "room_black")


def fridge_at(g):
    x0, x1, _, _, z0, z1 = L.SOLID["drinks_fridge"]
    return stand(g, (x0 + x1) / 2, (z0 + z1) / 2 - 0.02, "front")


def fridge(g):
    """Glass-fronted drinks fridge, half of its light, half of its stock."""
    W, D, H = 0.62, 0.60, 1.84
    m = "room_metal"
    yf = D / 2
    g.box(W, 0.02, H - 0.1, (0, -D / 2 + 0.01, 0.1 + (H - 0.1) / 2), m, faces="yY")
    for s in (-1, 1):
        g.box(0.035, D, H - 0.10, (s * (W / 2 - 0.0175), 0, 0.10 + (H - 0.10) / 2), m, c=0.006, step=0.5)
    g.box(W - 0.07, D, 0.16, (0, 0, 0.18), m, c=0.006)
    g.box(W, D - 0.06, 0.10, (0, -0.03, 0.05), "room_black")
    g.box(W, D, 0.24, (0, 0, H - 0.12), m, c=0.012)
    pic(g, "fridge", 0, H - 0.12, yf + 0.001, 0.58)
    for i in range(7):
        g.box(W - 0.16, 0.002, 0.008, (0, yf + 0.0005, 0.125 + i * 0.016), "room_black", faces="Y")
    g.box(W - 0.09, 0.004, H - 0.52, (0, -D / 2 + 0.024, 0.26 + (H - 0.52) / 2), "room_enamel", faces="Y")
    for s in (-1, 1):
        g.rod((s * (W / 2 - 0.05), yf - 0.05, 0.30), (s * (W / 2 - 0.05), yf - 0.05, H - 0.28), 0.010, 6, "room_glow_fridge" if s < 0 else "room_ivory")
    rng = random.Random(12)
    for k in range(5):
        z = 0.285 + k * 0.262
        for i in range(14):
            y = -D / 2 + 0.06 + i * 0.033
            g.rod((-W / 2 + 0.036, y, z), (W / 2 - 0.036, y, z), 0.0022, 4, "steel", caps=False)
        for i in range(7):
            for j in range(2):
                x = -0.225 + i * 0.074
                if rng.random() < (0.12, 0.16, 0.30, 0.20, 0.45)[k]:
                    continue
                y = 0.17 - j * 0.085
                if k in (0, 2):
                    bottle(g, x, y, z + 0.003, 0.215, 0.031, "room_bottle", False, rng.choice(("room_red", "room_brass")), rng.choice(("room_ivory", "room_red", "room_yellow")), 10)
                else:
                    with g.at(x, y, z + 0.003):
                        c = rng.choice(("room_blue", "room_blue", "room_red", "room_green"))
                        g.lathe([(0.025, 0), (0.032, 0.008), (0.032, 0.105), (0.027, 0.114), (0.0004, 0.113)], 12, c, mats=["steel", c, "steel", "steel"])
    # door: frame, glass, handle, its rubber
    with g.at(0, yf + 0.016, 0):
        z0, z1 = 0.27, H - 0.255
        for s in (-1, 1):
            g.box(0.045, 0.032, z1 - z0, (s * (W / 2 - 0.0225), 0, (z0 + z1) / 2), "room_black", c=0.005)
        for z in (z0 + 0.02, z1 - 0.02):
            g.box(W - 0.09, 0.032, 0.04, (0, 0, z), "room_black", c=0.005)
        g.tube(bend_path([(-W / 2 + 0.023, 0.016, 0.80), (-W / 2 + 0.023, 0.052, 0.80), (-W / 2 + 0.023, 0.052, 1.14), (-W / 2 + 0.023, 0.016, 1.14)], 0.018, 4), 0.008, 7, "steel_brushed")
        pic(g, "t_ask", 0.05, 0.95, 0.0075, 0.16, -4)
    # on top
    carton(g, 0.40, 0.30, 0.20, (-0.08, -0.02, H), 6, "m_misc", rng=random.Random(3))
    carton(g, 0.30, 0.28, 0.17, (-0.10, -0.03, H + 0.20), -9, "m_lids", rng=random.Random(4))


def fly_killer(g):
    """Two violet tubes behind a live grid, and a tray that nobody empties."""
    W, H = 0.50, 0.30
    r = random.Random(19)
    g.box(W, 0.006, H - 0.02, (0, 0.012, 0), "room_enamel", faces="Y")
    g.box(W + 0.01, 0.105, 0.040, (0, 0.0525, H / 2 - 0.02), "room_cream", c=0.006)
    g.box(W + 0.01, 0.124, 0.007, (0, 0.062, -H / 2 + 0.0035), "room_cream", c=0.002)       # tray with a lip
    g.box(W + 0.01, 0.006, 0.026, (0, 0.121, -H / 2 + 0.013), "room_cream", c=0.002)
    for s in (-1, 1):
        g.box(0.016, 0.105, H - 0.04, (s * (W / 2 - 0.006), 0.0525, -0.008), "room_cream", c=0.004)
        g.rod((s * 0.19, 0.03, H / 2), (s * 0.17, 0.006, H / 2 + 0.21), 0.0016, 4, "steel", caps=False)          # hung on two wires
    g.ball(0.006, (0.17, 0.006, H / 2 + 0.21), 8, 6, "steel")
    g.ball(0.006, (-0.17, 0.006, H / 2 + 0.21), 8, 6, "steel")
    for z in (-0.045, 0.050):
        g.rod((-0.205, 0.045, z), (0.205, 0.045, z), 0.0078, 12, "room_glow_uv", caps=False)
        for s in (-1, 1):
            g.cyl(0.0095, 0.028, (s * 0.219, 0.045, z), 10, "room_ivory", axis=(s, 0, 0))
    for i in range(29):                                              # what bites
        x = -0.224 + 0.016 * i
        g.rod((x, 0.076, -H / 2 + 0.03), (x, 0.076, H / 2 - 0.04), 0.0011, 4, "steel", caps=False)
    for i in range(6):                                               # what keeps fingers out
        z = -0.105 + 0.040 * i
        g.rod((-W / 2 + 0.01, 0.104, z), (W / 2 - 0.01, 0.104, z), 0.0017, 5, "room_metal", caps=False)

    def fly(x, y, z, a, k=1.0):
        with g.at(x, y, z, rz=a):
            g.tube([(-0.0058 * k, 0, 0.002), (-0.001 * k, 0, 0.0032), (0.0035 * k, 0, 0.0028), (0.0062 * k, 0, 0.0022)], 0.003, 6, "room_black", radii=[0.0012 * k, 0.0030 * k, 0.0021 * k, 0.0017 * k])
            for s in (-1, 1):
                g.face([(0.001, 0.001 * s, 0.004), (-0.008 * k, 0.0055 * s * k, 0.003), (-0.010 * k, 0.002 * s * k, 0.003)], "room_tape", out=(0, 0, 1))
    for i in range(34):
        fly(r.uniform(-0.22, 0.22), r.triangular(0.02, 0.112, 0.05), -H / 2 + 0.007, r.uniform(0, 360), r.uniform(0.8, 1.7))
    for x, z in ((-0.112, 0.02), (0.064, -0.06), (0.144, 0.065)):
        with g.at(x, 0.079, z, rx=-90):
            fly(0, 0, 0, r.uniform(0, 360), 1.5)
    pic(g, "flies", 0.145, H / 2 - 0.021, 0.1065, 0.165, 0)
    pic(g, "t_wasps", -0.105, H / 2 - 0.020, 0.1068, 0.18, -2.5)
    x = W / 2 + 0.055
    with g.at(x, 0, -1.24):
        socket(g, 0, 0, 0.012, 1, (1, 0))
        a, b, c = plug(g, 0, 0.005, 0.024)
    wire(g, [(W / 2, 0.04, H / 2 - 0.02), (W / 2 + 0.05, 0.022, H / 2 - 0.05), (W / 2 + 0.035, 0.0165, -0.55), (x + 0.062, 0.0165, -1.12), (x + 0.066, 0.018, -1.30), (x + 0.03, 0.035, -1.36), (x + a, b, -1.24 + c - 0.03), (x + a, b, -1.24 + c)], 0.0035)


def backwall(g):
    with on_back(g, 3.25, 0):
        radiator(g, 1.72)
        # what gets dried on it
        with g.part():
            def towel(u, s):                                         # s: metres along the cloth, from behind over the top and down in front
                x = 0.40 + 0.46 * u + 0.010 * math.sin(s * 11) + 0.03 * max(0.0, s - 0.3) * (u - 0.5)
                sag = 0.009 * abs(math.sin((u * 0.46 + 0.012) * math.pi / 0.0614))
                if s < 0.05:
                    return (x, 0.020 - 0.002 * u, 0.735 + s)
                if s < 0.20:
                    k = (s - 0.05) / 0.15
                    return (x, 0.020 + 0.145 * k, 0.785 - 0.7 * sag + 0.004 * math.sin(k * 3.1))
                d = s - 0.20
                fold = min(1.0, d / 0.10)
                return (x, 0.166 + fold * (0.007 + 0.010 * math.sin(u * 15 + s * 2.2) + 0.005 * math.sin(u * 31 - s * 4)), 0.784 - 0.7 * sag * (1 - fold) - d + 0.012 * math.sin(u * 5) * fold)
            us, ss = [i / 34 for i in range(35)], [0, 0.03, 0.05, 0.08, 0.11, 0.14, 0.17, 0.20, 0.215, 0.24, 0.28, 0.33, 0.39, 0.46, 0.53, 0.60]
            g.grid(towel, us, ss, "room_cloth2")
            g.grid(lambda u, s: tuple(a - b for a, b in zip(towel(u, s), (0, 0.004 if s > 0.2 else 0, 0.004 if s <= 0.2 else 0))), us, ss, "room_cloth2", flip=True)
            for s in (0.545, 0.572):                                 # two woven stripes near the hem
                g.grid(lambda u, k: tuple(a + b for a, b in zip(towel(u, s + 0.010 * k), (0, 0.0012, 0))), us, [0, 1], "room_red")
        # sill: a cactus, a dead plant, an ashtray's worth of things
        for x, m, r in ((0.92, "room_red", 0.055), (0.70, "brick_old", 0.045), (-0.98, "room_cream", 0.05)):
            with g.at(x, 0.05, 1.12):
                g.lathe([(r * 0.70, 0), (r, r * 1.5), (r * 1.08, r * 1.5), (r * 1.08, r * 1.8), (r * 0.92, r * 1.8), (r * 0.9, r * 1.6), (0.0004, r * 1.6)], 14, m, mats=[m, m, m, m, m, "room_black"])
        with g.at(0.92, 0.05, 1.12 + 0.09):
            for k in range(3):
                g.ball(0.030 - 0.005 * k, ((0, 0.018, -0.014)[k], 0, 0.03 + 0.045 * k), 10, 7, "room_green", sz=1.5)
        r = random.Random(3)
        with g.at(-0.98, 0.05, 1.12 + 0.08):
            for k in range(9):
                a, q = r.uniform(0, 6.28), r.uniform(0.05, 0.12)
                g.tube([(0, 0, 0), (q * 0.4 * math.cos(a), q * 0.4 * math.sin(a), 0.10), (q * math.cos(a), q * math.sin(a) * 0.5, r.uniform(-0.02, 0.10))], 0.0022, 4, "room_cloth2", radii=[0.003, 0.0022, 0.004])
    with fridge_at(g):
        fridge(g)
    # corner: mop, bucket, broom, heater that does not
    with g.at(6.02, 5.66, 0):
        g.lathe([(0.115, 0), (0.15, 0.27), (0.156, 0.27), (0.156, 0.285), (0.146, 0.285), (0.112, 0.06), (0.0004, 0.06)], 20, "room_blue")
        g.tube(bend_path([(-0.15, 0, 0.27), (-0.14, 0.09, 0.40), (0.14, 0.09, 0.40), (0.15, 0, 0.27)], 0.08, 4), 0.003, 5, "steel")
        g.rod((0.02, -0.03, 0.10), (0.10, 0.27, 1.42), 0.0125, 8, "room_pine")
        rr = random.Random(5)
        for k in range(26):
            a, q = rr.uniform(0, 6.28), rr.uniform(0.02, 0.085)
            g.tube([(0.02, -0.03, 0.19), (0.02 + q * math.cos(a), -0.03 + q * math.sin(a), 0.14), (0.02 + q * 1.1 * math.cos(a), -0.03 + q * 1.1 * math.sin(a), 0.07)], 0.006, 4, "room_cloth2")
    with g.at(5.66, 5.80, 0, rx=-7):
        g.rod((0, 0, 0.06), (0, 0, 1.38), 0.012, 8, "room_wood")
        g.box(0.30, 0.055, 0.035, (0, 0, 0.075), "room_wood", c=0.006)
        for i in range(24):
            for j in range(3):
                g.box(0.0045, 0.0045, 0.062, (-0.138 + i * 0.012, -0.016 + j * 0.016, 0.030), "room_card", faces="xXyY")
    with on_back(g, 5.92, 1.92):
        g.box(0.26, 0.09, 0.34, (0, 0.045, 0), "room_metal", c=0.010)
        for i in range(5):
            g.box(0.18, 0.002, 0.007, (0, 0.091, -0.10 + i * 0.018), "room_black", faces="Y")
        pic(g, "t_heat", 0, 0.08, 0.0915, 0.17, 2)
    with on_back(g, 5.88, 2.60):
        fly_killer(g)
    # over the shelves and beside the window: what the wall has collected
    with on_back(g, 1.62, 0):
        card_pic(g, "rules", 0.02, 1.92, 0.013, 0.44, -1.5, 0.001, curl=0.015)
        jbox(g, 0.0, 1.20, 0.09, 0.09, 0.04, "room_ivory", 0.0)
    with on_back(g, 4.86, 2.62):
        with g.at(0, 0.02, 0):
            clock(g, 7, 52)
    # biplane, home-made, on strings from the truss
    with g.at(3.45, 3.0, 2.86, rx=9, ry=-13, rz=38):
        plane(g)
    for a, b in (((3.05, 2.7, 3.02), (2.9, 3.3, 3.72)), ((3.85, 3.25, 2.95), (3.95, 3.3, 3.72))):
        g.rod(a, b, 0.0012, 3, "room_paper", caps=False)


def clock(g, h, m, r=0.18):
    a = K.ATLAS["clock"]
    with g.at(rx=-90):
        g.lathe([(r, 0), (r + 0.012, 0.010), (r + 0.012, 0.045), (r, 0.052), (r - 0.008, 0.045), (r - 0.010, 0.030)], 32, "room_wood")
    u = a["uv"]
    n = 28
    pts = [(math.sin(math.tau * i / n), math.cos(math.tau * i / n)) for i in range(n)]
    g.face([(-p[0] * (r - 0.006), 0.031, p[1] * (r - 0.006)) for p in pts], "sign_room", [((u[0] + u[2]) / 2 + p[0] * (u[2] - u[0]) / 2, (u[1] + u[3]) / 2 + p[1] * (u[3] - u[1]) / 2) for p in pts], out=(0, 1, 0))
    for q, ln, w, y in ((h * 30 + m / 2, 0.085, 0.011, 0.034), (m * 6, 0.135, 0.008, 0.037)):
        with g.at(0, y, 0, ry=-q):
            g.box(w, 0.0015, ln + 0.02, (0, 0, ln / 2 - 0.01), "room_black", c=0.0, faces="xXzZY")
    g.cyl(0.008, 0.012, (0, 0.031, 0), 10, "room_brass", axis=(0, 1, 0))


def plane(g):
    """Balsa and tissue biplane, 1.1 m across, facing +Y."""
    m, f = "room_red", "room_paper"
    P = [(0.30, 0.030), (0.27, 0.055), (0.10, 0.062), (-0.05, 0.055), (-0.42, 0.018)]
    for (y0, r0), (y1, r1) in zip(P, P[1:]):
        with g.part():
            for i in range(8):
                a, b = math.tau * i / 8 + 0.39, math.tau * (i + 1) / 8 + 0.39
                g.face([(r0 * math.cos(a), y0, r0 * math.sin(a) * 1.15), (r0 * math.cos(b), y0, r0 * math.sin(b) * 1.15), (r1 * math.cos(b), y1, r1 * math.sin(b) * 1.15), (r1 * math.cos(a), y1, r1 * math.sin(a) * 1.15)], m, out=(math.cos((a + b) / 2), 0, math.sin((a + b) / 2)), wear=0.4)
    g.cyl(0.034, 0.012, (0, 0.295, 0), 12, "steel", axis=(0, 1, 0), c=0.003)
    g.ball(0.018, (0, 0.315, 0), 10, 6, "steel")
    with g.at(0, 0.325, 0, ry=35):
        g.box(0.34, 0.004, 0.026, (0, 0, 0), "room_wood", c=0.001)
    for z, y, W in ((0.135, 0.12, 1.10), (-0.055, 0.08, 1.02)):
        n = 12
        for i in range(n):
            a, b = -W / 2 + W * i / n, -W / 2 + W * (i + 1) / n
            da, db = abs(a) * 0.05, abs(b) * 0.05
            prof = [(0.075, 0.0), (0.05, 0.012), (-0.01, 0.014), (-0.085, 0.0), (0.0, -0.003)]
            with g.part(b=0.5):
                for (y0, z0), (y1, z1) in zip(prof, prof[1:] + prof[:1]):
                    g.face([(a, y + y0, z + z0 + da), (b, y + y0, z + z0 + db), (b, y + y1, z + z1 + db), (a, y + y1, z + z1 + da)], f, out=(0, y1 - y0 and (z1 - z0) or 0, 1 if (y0 + y1) > -0.09 and z0 + z1 > 0 else -1), wear=0.5)
        g.rod((-W / 2, y + 0.07, z + W * 0.025), (0, y + 0.07, z), 0.004, 5, "room_wood")
        g.rod((W / 2, y + 0.07, z + W * 0.025), (0, y + 0.07, z), 0.004, 5, "room_wood")
    for x in (-0.38, 0.38, -0.09, 0.09):
        for dy in (-0.03, 0.05):
            g.rod((x, 0.10 + dy, 0.135 + abs(x) * 0.05), (x * 0.97 if abs(x) > 0.2 else x * 0.4, 0.08 + dy, (-0.055 + abs(x) * 0.05) if abs(x) > 0.2 else 0.05), 0.0035, 5, "room_wood", caps=False)
    g.box(0.36, 0.10, 0.006, (0, -0.39, 0.02), f, c=0.002)
    g.box(0.006, 0.11, 0.13, (0, -0.40, 0.08), m, c=0.002)
    for s in (-1, 1):
        g.rod((s * 0.03, 0.17, -0.05), (s * 0.11, 0.19, -0.155), 0.0035, 5, "steel")
        g.torus(0.036, 0.009, (s * 0.115, 0.19, -0.16), 14, 6, "rubber", (1, 0, 0))
    g.rod((-0.12, 0.19, -0.16), (0.12, 0.19, -0.16), 0.003, 5, "steel")


def build(g, zone):
    if zone == "counter":
        counter(g)
    elif zone == "shelves":
        shelves(g)
    else:
        backwall(g)
