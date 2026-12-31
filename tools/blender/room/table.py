"""What carries The Table: an old bar front, and everything that nineteen years have screwed to it."""
import math
import random

from common import *  # noqa: F401,F403
import common as K
import kit
import plan as L

T = L.TABLE
TOP, BOT = 0.90, 0.22


def carcass(g):
    rng = random.Random(3)
    for k, face in enumerate(("front", "right", "back", "left")):
        x, z = {"front": (0, T), "right": (T, 0), "back": (0, -T), "left": (-T, 0)}[face]
        with stand(g, x, z, face):
            # boards, a dark sheet behind them, rails, stiles
            g.box(2 * T - 0.1, 0.006, TOP - BOT - 0.02, (0, -0.026, (TOP + BOT) / 2), "room_black", faces="Y")
            stiles = [-T + 0.045, -1.86, 0.0, 1.86, T - 0.045]
            gap = {"front": (1, 2.62, 3.12)}.get(face)
            for a, b in zip(stiles, stiles[1:]):
                a, b = a + 0.045, b - 0.045
                n = int(round((b - a) / 0.112))
                w = (b - a) / n
                for i in range(n):
                    cx = a + (i + 0.5) * w
                    if gap and gap[1] < -cx < gap[2]:
                        continue
                    y = -0.013 + rng.uniform(-0.0015, 0.0015)
                    z0, z1 = BOT + 0.05, TOP - 0.05
                    if rng.random() < 0.05:
                        y -= 0.004
                    plank(g, (cx, y, z0), (cx, y, z1), w - 0.0015, 0.016, "room_boards", (0, 1, 0), 0.0025, k=i + k * 3)
            for zc, h in ((BOT + 0.04, 0.08), (TOP - 0.035, 0.07)):
                m = 4
                for i in range(m):
                    a, b = -T + 2 * T * i / m, -T + 2 * T * (i + 1) / m
                    g.box(b - a - 0.002, 0.030, h, ((a + b) / 2, -0.015, zc), "room_mahogany", c=0.004, grain=(1, 0, 0), step=0.6)
                    for q in (0.12, b - a - 0.12):
                        screw(g, a + q, zc, 0.0, 0.0055, "room_brass")
            for a in stiles[1:-1]:
                g.box(0.09, 0.026, TOP - BOT - 0.15, (a, -0.013, (TOP + BOT) / 2 + 0.005), "room_mahogany", c=0.004)
            if gap:                                                  # the bit that broke in 2011
                w = gap[2] - gap[1] + 0.10
                cx = -(gap[1] + gap[2]) / 2
                g.box(w, 0.012, 0.56, (cx, -0.004, 0.565), "room_osb", c=0.0015)
                for sx in (-1, 0, 1):
                    for sz in (-1, 1):
                        screw(g, cx + sx * (w / 2 - 0.03), 0.565 + sz * 0.25, 0.002, 0.006)
            # legs
            for a in (-3.0, -1.86, -0.62, 0.62, 1.86, 3.0):
                g.box(0.09, 0.09, BOT, (a, -0.14, BOT / 2), "room_boards", c=0.005)
                g.box(0.14, 0.14, 0.008, (a, -0.14, 0.004), "iron_dark", c=0.002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box(0.10, 0.10, TOP, (sx * (T - 0.048), sy * (T - 0.048), TOP / 2), "room_mahogany", c=0.012, step=0.45)
            for z in (0.30, 0.82):                                   # brass corners
                with g.at(sx * (T + 0.002), sy * (T + 0.002), z):
                    g.box(0.003, 0.075, 0.075, (0.0005 * sx, -sy * 0.040, 0), "room_brass", c=0.001)
                    g.box(0.075, 0.003, 0.075, (-sx * 0.040, 0.0005 * sy, 0), "room_brass", c=0.001)
    g.box(2 * T - 0.1, 2 * T - 0.1, 0.02, (0, 0, BOT + 0.01), "room_boards", faces="z", step=1.0)
    with g.at(-0.62, -(T - 0.14) + 0.0, 0):                          # one leg stands on reading matter
        pass


def transmitter(g, x, z, mat="room_metal", seed=1, y=0.0):
    """Two-stick radio from the seventies hanging by its handle."""
    rng = random.Random(seed)
    W, H, D = 0.175, 0.155, 0.045
    with g.at(x, y + 0.012, z - H - 0.075, ry=rng.uniform(-4, 4)):
        g.box(W, D, H, (0, D / 2, H / 2), mat, c=0.007)
        g.box(W - 0.018, 0.002, H - 0.018, (0, D + 0.0008, H / 2), "room_black", c=0.0, faces="xXzZY")
        g.box(W - 0.03, 0.002, 0.030, (0, D + 0.002, H - 0.034), "steel_brushed", faces="xXzZY")
        for s in (-1, 1):
            with g.at(s * 0.043, D + 0.002, 0.062, rx=-90):
                g.lathe([(0.027, 0.0), (0.027, 0.004), (0.021, 0.006), (0.006, 0.010)], 14, "plastic_black")
                g.rod((0, 0, 0.006), (rng.uniform(-0.007, 0.007), rng.uniform(-0.007, 0.007), 0.034), 0.0028, 6, "chrome")
                g.ball(0.0058, (0, 0, 0.035), 8, 5, "plastic_black")
        g.box(0.012, 0.004, 0.018, (0, D + 0.003, 0.062), "room_red", c=0.001)
        with g.at(0.055, D + 0.0032, H - 0.034, rx=-90):
            g.cyl(0.011, 0.0025, (0, 0, 0), 14, "room_enamel")
        g.tube(bend_path([(-0.058, D / 2, H), (-0.052, D / 2, H + 0.055), (0.052, D / 2, H + 0.055), (0.058, D / 2, H)], 0.02, 4), 0.0042, 6, "chrome")
        a = rng.uniform(-14, 14)
        with g.at(-0.066, D / 2, H, ry=a):
            n = rng.choice((3, 5, 5))
            for i in range(n):
                g.rod((0, 0, i * 0.085), (0, 0, i * 0.085 + 0.086), 0.0040 - i * 0.0005, 6, "chrome", caps=False)
            g.ball(0.0042, (0, 0, n * 0.085 + 0.002), 6, 4, "chrome")


def hook(g, x, z):
    g.box(0.032, 0.003, 0.05, (x, 0.0015, z), "room_brass", c=0.001)
    screw(g, x, z + 0.017, 0.003, 0.004)
    g.tube(bend_path([(x, 0.003, z - 0.004), (x, 0.032, z - 0.012), (x, 0.036, z + 0.020)], 0.012, 4), 0.0036, 6, "room_brass")


def ring_holder(g, x, z, can_=True, seed=1):
    """Steel ring that holds a drink."""
    r = 0.041
    g.box(0.05, 0.003, 0.05, (x, 0.0015, z), "steel", c=0.001)
    g.torus(r, 0.003, (x, 0.006 + r, z), 20, 6, "steel", (0, 0, 1))
    g.torus(r * 0.8, 0.0025, (x, 0.006 + r, z - 0.07), 16, 5, "steel", (0, 0, 1))
    for a in (30, 150, 270):
        c, s = math.cos(rad(a)), math.sin(rad(a))
        g.rod((x + r * c, 0.006 + r + r * s, z), (x + r * 0.8 * c, 0.006 + r + r * 0.8 * s, z - 0.07), 0.0025, 5, "steel", caps=False)
    if can_:
        with g.at(x, 0.006 + r, z - 0.066, rz=seed * 70):
            m = ("room_red", "room_blue", "room_green")[seed % 3]
            g.lathe([(0.024, 0), (0.031, 0.006), (0.032, 0.010), (0.032, 0.102), (0.027, 0.112), (0.027, 0.115), (0.024, 0.1135), (0.0005, 0.1125)], 16, m, mats=["steel_brushed", m, m, m, "steel_brushed", "steel_brushed", "steel_brushed"])
            g.box(0.012, 0.018, 0.001, (0.0, 0.004, 0.1145), "room_black", faces="Z")


def cell(g, x, y, z, r, h, rng, mat, up=(0, 0, 1)):
    """One old battery with its crust."""
    with g.at(m=Matrix.Translation((x, y, z)) @ frame(up, kit.Y if abs(up[2]) > 0.9 else kit.Z)):
        g.lathe([(r * 0.96, 0), (r, 0.002), (r, h * 0.80), (r * 0.985, h * 0.80), (r * 0.985, h - 0.003), (r * 0.93, h)], 14, mat, mats=[mat, mat, "room_metal_dark", "room_brass", "room_brass"])
        g.lathe([(r * 0.93, h), (r * 0.34, h + 0.0005), (r * 0.30, h + 0.005), (0.0004, h + 0.005)], 14, "steel")
        k = rng.randrange(3, 7)
        for _ in range(k):                                           # salts
            a, q = rng.uniform(0, math.tau), rng.uniform(0.2, 0.95) * r
            K.crust(g, (q * math.cos(a), q * math.sin(a), h), (0.5 * math.cos(a), 0.5 * math.sin(a), 1), rng.uniform(0.005, 0.012) * (1 if r > 0.02 else 0.6), rng)
        for _ in range(2):
            a = rng.uniform(0, math.tau)
            g.tube([(r * math.cos(a), r * math.sin(a), h), (r * 1.03 * math.cos(a), r * 1.03 * math.sin(a), h * 0.7), (r * 1.02 * math.cos(a + .1), r * 1.02 * math.sin(a + .1), h * rng.uniform(0.2, 0.5))], 0.004, 5, "room_crust", radii=[0.006, 0.0045, 0.002])


def battery_box(g):
    """The batteries. Steel cabinet let into the bar front, its lid hanging open."""
    rng = random.Random(13)
    W, H, D, z0 = 0.66, 0.33, 0.15, 0.40
    m = "room_metal_green"
    t = 0.010
    with g.at(0, 0, z0):
        g.box(W, t, H, (0, 0.006, H / 2), "room_metal_dark", faces="Y")
        g.box(W, D, t, (0, D / 2, t / 2), m, c=0.002)
        g.box(W, D, t, (0, D / 2, H - t / 2), m, c=0.002)
        for s in (-1, 1):
            g.box(t, D, H - 2 * t, (s * (W / 2 - t / 2), D / 2, H / 2), m, c=0.002)
            g.box(0.05, 0.004, H + 0.04, (s * (W / 2 + 0.018), 0.003, H / 2), m, c=0.001)
            for q in (0.03, H - 0.03):
                g.bolt((s * (W / 2 + 0.028), 0.005, q), (0, 1, 0), 0.009, 0.006, "steel")
        g.box(W - 0.02, D - 0.02, 0.006, (0, D / 2, 0.15), "room_osb", c=0.001)                     # shelf
        for s in (-1, 1):                                            # felt edge, hinge line
            g.cyl(0.006, 0.07, (s * 0.2 - 0.035, D + 0.004, 0.004), 8, "room_brass", axis=(1, 0, 0))
        with g.at(0, D + 0.006, 0.0, rx=7):                          # lid, hanging down
            g.box(W - 0.004, 0.006, 0.30, (0, 0.004, -0.152), m, c=0.002)
            for a, b, c, d in ((W - 0.004, 0.02, 0, -0.292), (W - 0.004, 0.02, 0, -0.012)):
                g.box(a, b, 0.006, (c, 0.012, d), m, c=0.001)
            for s in (-1, 1):
                g.box(0.006, 0.02, 0.28, (s * (W / 2 - 0.006), 0.012, -0.152), m, c=0.001)
            pic(g, "warn", 0.215, -0.15, 0.0078, 0.12, 3)
            pic(g, "notdead", -0.07, -0.115, 0.0078, 0.30, -2)
            pic(g, "t_live", -0.09, -0.225, 0.0078, 0.24, 1.5)
            # what ran out of them: thin tongues over the lid
            r2 = random.Random(31)
            for x, n, w in ((-0.283, 0.21, 0.010), (-0.262, 0.09, 0.006), (0.105, 0.25, 0.012), (0.122, 0.12, 0.007), (0.302, 0.17, 0.009), (-0.245, 0.05, 0.005), (0.29, 0.07, 0.006)):
                k = 9
                pts, rr = [(x, 0.0075, 0.010)], [w * 0.8]
                for i in range(1, k + 1):
                    x += r2.uniform(-0.0022, 0.0022)
                    pts.append((x, 0.0076, 0.010 - (n + 0.01) * i / k))
                    rr.append(w * (0.55 - 0.25 * i / k) * r2.uniform(0.85, 1.15) if i < k - 1 else w * (0.5 if i == k - 1 else 0.28))
                n0 = len(g.F)
                g.tube(pts, w / 2, 7, "room_glow_green", radii=rr)
                g.FD[n0:] = [0.12] * (len(g.F) - n0)                 # half as bright as the box itself
        # the cells: big ones below, lantern batteries and small ones above
        x = -W / 2 + 0.055
        i = 0
        cols = ("room_red", "room_blue", "room_black", "room_green", "room_brass", "room_ivory")
        while x < W / 2 - 0.05:
            r = rng.choice((0.033, 0.033, 0.030, 0.027))
            for row, y in ((0, 0.042), (1, 0.105)):
                if row and rng.random() < 0.18:
                    continue
                cell(g, x + rng.uniform(-0.003, 0.003), y, 0.0105, r * (0.96 if row else 1.0), rng.uniform(0.095, 0.118), rng, cols[(i * 5 + row * 2) % 6])
            x += r * 2 + rng.uniform(0.002, 0.012)
            i += 1
        for x, w, h, c in ((-0.245, 0.095, 0.105, "room_red"), (-0.135, 0.075, 0.11, "room_blue"), (0.255, 0.10, 0.10, "room_black")):
            g.box(w, 0.075, h, (x, 0.062, 0.154 + h / 2), c, c=0.004)
            g.box(w + 0.002, 0.077, 0.020, (x, 0.062, 0.154 + h * 0.55), "room_ivory", faces="xXyY")
            for s in (-1, 1):
                with g.at(x + s * w * 0.26, 0.062, 0.154 + h):
                    g.lathe([(0.011, 0), (0.008, 0.007), (0.009, 0.010), (0.004, 0.017), (0.0004, 0.017)], 8, "steel")
            for _ in range(5):
                if rng.random() < 0.5:                               # round the poles, or where the seam has given up
                    K.crust(g, (x + rng.choice((-1, 1)) * w * 0.26 + rng.uniform(-0.012, 0.012), 0.062 + rng.uniform(-0.012, 0.03), 0.154 + h), (0, 0, 1), rng.uniform(0.008, 0.016), rng)
                else:
                    K.crust(g, (x + rng.uniform(-w * 0.42, w * 0.42), 0.0995, 0.154 + rng.choice((rng.uniform(0.02, 0.12), rng.uniform(0.86, 0.98))) * h), (0, 1, 0), rng.uniform(0.006, 0.015), rng)
        x = -0.065
        while x < 0.19:
            cell(g, x, rng.uniform(0.035, 0.09), 0.1535, 0.0165, 0.058, rng, cols[rng.randrange(6)])
            x += rng.uniform(0.034, 0.046)
        for x in (-0.03, 0.05, 0.10):
            cell(g, x, 0.118, 0.1535 + 0.017, 0.0165, 0.058, rng, cols[rng.randrange(6)], up=(1, 0.2, 0))
        # slime on both floors, and a light bulb's worth of it at the back
        for cx, cy, rx, ry, z, sd in ((-0.05, 0.075, 0.27, 0.058, 0.0112, 3), (0.09, 0.075, 0.18, 0.055, 0.1545, 4)):
            o = [(min(W / 2 - 0.012, max(-W / 2 + 0.012, a)), min(D - 0.002, max(0.012, b))) for a, b in kit.blob(cx, cy, rx, ry, sd, 26, 0.5)]
            g.region(o, mat="room_glow_green", step=0.08, z=z)
        for x in (-0.20, 0.02, 0.17):
            g.tube([(x, 0.0125, 0.20), (x + 0.012, 0.0125, 0.17), (x + 0.004, 0.0125, 0.158)], 0.006, 5, "room_glow_green", radii=[0.002, 0.006, 0.009])
        # wires with crocodile clips to the switch
        for a, b, c in (((-0.245 + 0.025, 0.062, 0.275), (0.33, 0.05, 0.30), "room_red"), ((0.255, 0.062, 0.268), (0.33, 0.045, 0.27), "rubber"), ((0.06, 0.05, 0.215), (0.33, 0.06, 0.285), "room_red")):
            g.tube(droop(a, b, 0.045, 10, (0, 0.03, 0)), 0.0034, 6, c)
            g.box(0.010, 0.012, 0.034, (a[0], a[1], a[2] - 0.004), "steel", c=0.002)
        for _ in range(30):
            K.crust(g, (rng.uniform(-W / 2 + 0.02, W / 2 - 0.02), rng.uniform(0.1, D - 0.012), rng.choice((0.0112, 0.1535))), (0, 0, 1), rng.uniform(0.003, 0.009), rng)


def knife_switch(g, x, z):
    """Double pole knife switch on slate, the kind that ends films."""
    with g.at(x, 0, z):
        g.box(0.20, 0.03, 0.34, (0, 0.015, 0), "room_black", c=0.006)
        g.box(0.16, 0.012, 0.30, (0, 0.034, 0), "iron_dark", c=0.004)
        for s in (-1, 1):
            for q in (-0.10, 0.075):
                g.box(0.026, 0.020, 0.040, (s * 0.045, 0.048, q), "room_copper", c=0.003)
                for d in (-1, 1):
                    g.box(0.004, 0.030, 0.034, (s * 0.045 + d * 0.0085, 0.070, q), "room_copper", c=0.001)
            with g.at(s * 0.045, 0.072, -0.10, rx=-16):
                g.box(0.007, 0.020, 0.235, (0, 0, 0.115), "room_copper", c=0.0015)
            g.bolt((s * 0.045, 0.058, 0.105), (0, 1, 0), 0.007, 0.005, "room_brass")
            g.bolt((s * 0.045, 0.058, -0.135), (0, 1, 0), 0.007, 0.005, "room_brass")
        with g.at(0, 0.072, -0.10, rx=-16):
            g.box(0.125, 0.016, 0.022, (0, 0, 0.225), "room_wood", c=0.003)
            g.rod((0, 0, 0.225), (0, 0.055, 0.245), 0.008, 8, "iron_dark")
            with g.at(0, 0.055, 0.245, rx=-70):
                g.lathe([(0.012, 0.0), (0.017, 0.010), (0.014, 0.030), (0.019, 0.075), (0.012, 0.092), (0.0004, 0.094)], 14, "room_red")
        for s in (-1, 1):
            for q in (-0.155, 0.155):
                screw(g, s * 0.088, q, 0.030, 0.006, "room_brass")


def trunking(g, a, b, z, open_=()):
    """Cable trunking along the top rail from a to b, lid missing here and there."""
    rng = random.Random(7)
    x = a
    while x < b - 0.02:
        n = min(b - x, rng.uniform(0.7, 1.3))
        off = any(p < -(x + n / 2) < q for p, q in open_)
        cx = x + n / 2
        g.box(n - 0.002, 0.003, 0.042, (cx, 0.0015, z), "room_cream", faces="Y", dirt=0.6)
        for s in (-1, 1):
            g.box(n - 0.002, 0.026, 0.0035, (cx, 0.013, z + s * 0.021), "room_cream", c=0.0008, dirt=0.7, step=0.25)
        if off:
            for k, m in enumerate(("rubber", "room_red", "room_blue", "room_ivory", "rubber")):
                pts = [(x + n * i / 8, 0.009 + 0.004 * math.sin(i * 1.7 + k) + (0.03 if i == 4 and k in (1, 3) else 0), z - 0.013 + 0.0065 * k + 0.003 * math.sin(i * 2.3 + k * 2)) for i in range(9)]
                g.tube(pts, 0.0032, 5, m)
        else:
            g.box(n - 0.004, 0.004, 0.047, (cx, 0.0275, z), "room_cream", c=0.0015, faces="xXYzZ", dirt=rng.uniform(0.45, 0.8), step=0.12)
            for q in (0.07, n - 0.07):
                screw(g, x + q, z, 0.0297, 0.0045)
            for _ in range(rng.randrange(2, 5)):                     # hands, for nineteen years
                g.stain((x + rng.uniform(0, n), 0.03, z), (rng.uniform(0.06, 0.16), 0.05, 0.06), rng.uniform(0.35, 0.65))
        if x > a + 0.1:
            g.box(0.030, 0.006, 0.051, (x, 0.0285, z), "room_ivory", c=0.0015, faces="xXYzZ", dirt=rng.uniform(0.5, 0.8))
        x += n


def front(g):
    """vx in the comments and calls = x as the viewer sees it (to the right); the local x runs the other way."""
    V = lambda x: -x                                                 # noqa: E731
    with stand(g, 0, T, "front"):
        battery_box(g)
        knife_switch(g, V(0.52), 0.60)
        pic(g, "t_onoff", V(0.52), 0.795, 0.0015, 0.18, 1.5)
        pic(g, "switch", V(0.52), 0.405, 0.0015, 0.13)
        for d in (-0.02, 0.02):
            pipe(g, [(V(0.52 + d), 0.02, 0.77), (V(0.52 + d), 0.02, 0.855)], 0.0065, "room_metal")
        trunking(g, V(3.50), V(0.42), 0.845, ((1.4, 2.3),))
        trunking(g, V(-0.42), V(-3.50), 0.845, ((-2.6, -1.9),))
        switchbox(g, 0.24, 0.34, 0.12, "room_metal_dark", -1, "danger", V(1.12), 0.38)
        pipe(g, [(V(1.12), 0.022, 0.72), (V(1.12), 0.022, 0.822)], 0.011, "room_metal")
        jbox(g, V(1.42), 0.60, 0.085, 0.085, 0.045)
        pic(g, "t_mains", V(1.12), 0.335, 0.0015)
        pic(g, "t_notmains", V(1.43), 0.52, 0.0015, None, -3)
        wire(g, [(V(1.24), 0.05, 0.52), (V(1.33), 0.045, 0.45), (V(1.42), 0.03, 0.48), (V(1.42), 0.03, 0.56)], 0.0055)
        names = (("t_ron", -3.22), ("t_svet", -2.72), ("t_pat", -2.22), ("t_terry", -1.72), ("t_denise", 1.78), ("t_kev", 2.26), ("t_marcus", 2.76), ("t_father", 3.26))
        for i, (n, x) in enumerate(names):
            hook(g, V(x), 0.745)
            pic(g, n, V(x) + 0.0, 0.787, 0.0015, None, (i * 37 % 7) - 3)
            if n not in ("t_kev", "t_svet"):
                transmitter(g, V(x), 0.745, ("room_metal", "room_cream", "room_blue", "room_metal_dark", "room_green", "room_metal", "room_cream")[i % 7], i + 2)
        wire(g, [(V(2.26), 0.034, 0.75), (V(2.235), 0.03, 0.62), (V(2.27), 0.03, 0.56), (V(2.29), 0.03, 0.63), (V(2.27), 0.034, 0.75)], 0.0022, "room_red")       # Kev's strap, without the radio
        # bottle opener with its tin
        with g.at(V(-0.84), 0, 0.66):
            g.box(0.045, 0.006, 0.075, (0, 0.003, 0), "room_red", c=0.002)
            g.torus(0.015, 0.0042, (0, 0.020, 0.012), 12, 6, "steel", (0, 0.5, 1))
            g.box(0.012, 0.018, 0.006, (0, 0.012, 0.024), "steel", c=0.001)
            for s in (-1, 1):
                screw(g, 0, s * 0.029, 0.006, 0.0035)
        with g.at(V(-0.84), 0, 0.33):
            g.box(0.13, 0.075, 0.12, (0, 0.040, 0.06), "room_metal", c=0.004, faces="xXyYz")
            g.box(0.12, 0.066, 0.002, (0, 0.040, 0.098), "room_black", faces="Z")
            r = random.Random(2)
            for _ in range(26):
                with g.at(r.uniform(-0.05, 0.05), 0.04 + r.uniform(-0.024, 0.024), 0.100 + r.uniform(0, 0.014), rx=r.uniform(-50, 50), ry=r.uniform(-50, 50)):
                    g.lathe([(0.0150, 0.0), (0.0135, 0.005), (0.0004, 0.006)], 10, r.choice(("room_red", "steel", "room_brass", "room_green")))
        pic(g, "t_caps", V(-0.84), 0.385, 0.0785, 0.11, 2)
        for x, s in ((-1.36, 1), (2.52, 2)):
            ring_holder(g, V(x), 0.70, True, s)
        for n, x, z, r in (("t_lean", -0.86, 0.250, 1), ("t_since", 2.86, 0.70, -6), ("t_ask", 0.86, 0.255, 2), ("t_borrowed", -2.72, 0.52, -4), ("t_dont", -3.36, 0.36, 7), ("t_volts2", 1.72, 0.257, -1)):
            pic(g, n, V(x), z, 0.0032 if n == "t_since" else 0.0015, None, r)
        # tally of somebody's bad evening, scratched and chalked
        r = random.Random(5)
        for i in range(17):
            x = V(-1.62 + i * 0.022 + (i // 5) * 0.012)
            if i % 5 == 4:
                g.rod((x + 0.085, 0.0006, 0.415), (x - 0.004, 0.0006, 0.485), 0.0016, 3, "room_paper", caps=False)
            else:
                g.rod((x, 0.0006, 0.41 + r.uniform(0, 0.01)), (x + r.uniform(-0.004, 0.004), 0.0006, 0.49), 0.0016, 3, "room_paper", caps=False)


def right(g):
    with stand(g, T, 0, "right"):                                    # local x = +z of the game
        # mains transformer
        with g.at(1.05, 0, 0.36):
            g.box(0.46, 0.11, 0.34, (0, 0.055, 0.17), "room_metal_green", c=0.01)
            for i in range(9):
                g.box(0.010, 0.022, 0.26, (-0.17 + i * 0.0425, 0.120, 0.17), "room_metal_green", c=0.003)
            pic(g, "serial", 0.0, 0.365, 0.004, 0.16)
        pipe(g, [(1.05, 0.03, 0.70), (1.05, 0.03, 0.845), (3.4, 0.03, 0.845)], 0.011, "room_metal", clips=0.7)
        pipe(g, [(0.80, 0.03, 0.52), (-0.55, 0.03, 0.52), (-0.55, 0.03, 0.845), (-3.4, 0.03, 0.845)], 0.011, "room_metal", clips=0.7)
        # hatch
        with g.at(-1.45, 0, 0.29):
            g.box(0.74, 0.016, 0.50, (0, 0.008, 0.27), "room_osb", c=0.003)
            for s in (-1, 1):
                g.box(0.14, 0.004, 0.03, (s * 0.25, 0.018, 0.49), "iron_dark", c=0.001)
                g.box(0.03, 0.004, 0.10, (s * 0.25, 0.018, 0.535), "iron_dark", c=0.001)
            g.box(0.05, 0.03, 0.045, (0, 0.03, 0.035), "room_brass", c=0.005)
            g.tube(bend_path([(-0.016, 0.03, 0.055), (-0.016, 0.03, 0.095), (0.016, 0.03, 0.095), (0.016, 0.03, 0.055)], 0.015, 4), 0.0035, 6, "steel")
            pic(g, "t_moles", 0, 0.30, 0.0175, 0.34, -2)
            pic(g, "t_dead", -0.2, 0.18, 0.0175, None, 4)
        ring_holder(g, 0.45, 0.72, True, 3)
        ring_holder(g, -2.55, 0.72, False, 3)
        for n, x, z, r in (("t_north", 2.6, 0.70, 2), ("t_volts", 1.05, 0.31, -2), ("t_what", 0.2, 0.60, 6), ("t_dead2", -3.0, 0.55, -3)):
            pic(g, n, x, z, 0.0015, None, r)
        socket(g, 2.2, 0.55, 0.0, 2, (1, 1))
        a = plug(g, 2.2 + 0.036, 0.55, 0.0, "room_ivory")
        wire(g, [a, (a[0], 0.055, 0.40), (a[0] + 0.05, 0.05, 0.08), (a[0] + 0.12, 0.10, 0.012), (a[0] + 0.5, 0.42, 0.007)], 0.005)
        for i in range(3):                                           # hooks with coils of cable
            hook(g, 1.75 + i * 0.0, 0.74) if i == 0 else None
        for k in range(5):
            g.torus(0.105 - k * 0.003, 0.0045, (1.75, 0.030 + 0.005 * (k % 3), 0.64 - k * 0.004), 24, 5, "room_red" if k % 2 else "rubber", (0.05 * k, 1, 0.06))


def left(g):
    with stand(g, -T, 0, "left"):                                    # local x = -z of the game
        pipe(g, [(3.4, 0.03, 0.845), (-3.4, 0.03, 0.845)], 0.011, "room_metal", clips=0.7)
        jbox(g, 0.0, 0.845, 0.10, 0.09, 0.05)
        ring_holder(g, 0.75, 0.72, True, 2)
        ring_holder(g, -2.2, 0.72, True, 1)
        for n, x, z, r in (("t_wife", 0.0, 0.62, -2), ("t_desert", -1.1, 0.70, 3), ("t_glue", 2.3, 0.64, -5), ("t_fuse", 1.45, 0.56, 1)):
            pic(g, n, x, z, 0.0015, None, r)
        with g.at(-0.9, 0, 0.32):
            g.box(0.30, 0.09, 0.22, (0, 0.045, 0.11), "room_metal", c=0.006)
            for i in range(6):
                g.box(0.20, 0.002, 0.008, (0, 0.091, 0.05 + i * 0.022), "room_black", faces="Y")


def back(g):
    """Drawers, labelled by somebody who still had hope."""
    with stand(g, 0, -T, "back"):
        for i, (n, x) in enumerate((("t_desert", -1.55), ("t_spare", -1.05), ("t_ok", -0.55), ("t_lamp", 0.55), ("t_heat", 1.05), ("t_borrowed", 1.55))):
            for j in range(2):
                z = 0.42 + j * 0.23
                g.box(0.44, 0.014, 0.19, (x, 0.006, z), "room_pine", c=0.004)
                g.box(0.36, 0.004, 0.11, (x, 0.014, z), "room_pine", c=0.003)
                g.tube(bend_path([(x - 0.045, 0.014, z - 0.03), (x - 0.045, 0.036, z - 0.035), (x + 0.045, 0.036, z - 0.035), (x + 0.045, 0.014, z - 0.03)], 0.012, 3), 0.004, 6, "room_brass")
                if j == 1 or i % 2:
                    pic(g, n if j else "t_what", x, z + 0.03, 0.0165, None, (i * 5 + j) % 5 - 2)
        ring_holder(g, -2.6, 0.72, True, 1)
        ring_holder(g, 0.1, 0.72, True, 2)


def leads(g):
    """The lead that feeds it all: across the floor to the bench, taped down."""
    z = -2.35
    pts = [(T - 0.05, 2.2 * 0 + 2.35, 0.12), (T + 0.08, 2.35, 0.010), (4.3, 2.40, 0.008), (5.0, 2.28, 0.008), (5.62, 2.34, 0.008)]
    g.tube(bend_path(pts, 0.2, 5), 0.0075, 7, "rubber")
    for x, a in ((4.15, 8), (4.75, -7), (5.35, 4)):
        with g.at(x, 2.36 + (0.03 if x < 4.5 else -0.03), 0, rz=a):
            g.face([(-0.05, -0.12, 0.0025), (0.05, -0.12, 0.0025), (0.05, -0.012, 0.017), (-0.05, -0.012, 0.017)], "room_yellow", out=(0, 0, 1))
            g.face([(-0.05, -0.012, 0.017), (0.05, -0.012, 0.017), (0.05, 0.012, 0.017), (-0.05, 0.012, 0.017)], "room_yellow", out=(0, 0, 1))
            g.face([(-0.05, 0.012, 0.017), (0.05, 0.012, 0.017), (0.05, 0.12, 0.0025), (-0.05, 0.12, 0.0025)], "room_yellow", out=(0, 0, 1))
    r = random.Random(4)                                             # what rolls under a table
    for _ in range(22):
        s = r.choice(("front", "right", "left"))
        with stand(g, *{"front": (0, T - 0.4), "right": (T - 0.4, 0), "left": (-T + 0.4, 0)}[s], s):
            x, y = r.uniform(-3.2, 3.2), r.uniform(-0.3, 0.22)
            q = r.random()
            if s == "front" and -1.82 < x < -0.66:                    # there lie the leads, which come with the props
                continue
            if q < 0.5:
                g.chunk(r.uniform(0.012, 0.035), (x, y, 0.0), "room_paper", rest=0.2)
            elif q < 0.8:
                bottle(g, x, y, 0.034, 0.23, 0.031, "room_bottle", True, None, None, 9)
            else:
                g.box(0.16, 0.10, 0.03, (x, y, 0.015), "room_card", c=0.002)


def build(g, zone):
    carcass(g)
    front(g)
    right(g)
    left(g)
    back(g)
    leads(g)
