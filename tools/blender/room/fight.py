"""What stands round the open floor: sofa, fruit machine, pallets; bar ledge, darts, stacked chairs, the horns of the bingo hall."""
import math
import random

from common import *  # noqa: F401,F403
import common as K
import kit
import parts
import plan as L


def sofa(g):
    """Three seats of leather that has seen three owners off."""
    x0, x1, _, H, z0, z1 = L.SOLID["sofa"]
    W, D = z1 - z0, x1 - x0
    m = "room_leather"
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "left"):
        g.box(W - 0.10, D - 0.10, 0.17, (0, -0.01, 0.185), m, c=0.02, step=0.35)
        arm = 0.22
        for s in (-1, 1):
            cushion(g, arm, D - 0.06, 0.40, (s * (W / 2 - arm / 2), 0.0, 0.40), m, 0.012, 6, 0.07, 3 + s, piping=None)
            g.cyl(0.088, 0.012, (s * (W / 2 - arm / 2), D / 2 - 0.034, 0.545), 20, m, axis=(0, 1, 0), c=0.004)
            for k in range(9):                                       # studs
                a = rad(-20 + k * 27)
                g.ball(0.006, (s * (W / 2 - arm / 2) + 0.074 * math.cos(a), D / 2 - 0.020, 0.545 + 0.074 * math.sin(a)), 7, 4, "room_brass")
        with g.at(0, -D / 2 + 0.17, 0.52, rx=9):
            cushion(g, W - 0.08, 0.20, 0.62, (0, 0, 0), m, 0.02, 8, 0.07, 8)
        w = (W - 2 * arm) / 3
        for i in range(3):
            x = -W / 2 + arm + (i + 0.5) * w
            with g.at(0, 0, 0, ry=(1.2, -0.6, -2.0)[i]):
                cushion(g, w - 0.006, 0.60, 0.17, (x, 0.09, 0.355), m, 0.018, 8, 0.045, 11 + i, sink=(0.022, 0.034, 0.050)[i], piping="room_leather")
            with g.at(x, -D / 2 + 0.275, 0.635, rx=13):
                cushion(g, w - 0.01, 0.15, 0.42, (0, 0, 0), m, 0.028, 7, 0.055, 21 + i)
                g.ball(0.014, (0, 0.098, 0.03), 8, 5, m)
        for s in (-1, 1):
            for y in (-0.34, 0.34):
                g.cyl(0.028, 0.10, (s * (W / 2 - 0.13), y * D / 0.94, 0), 12, "room_wood", r2=0.036)
        # repairs: tape over a tear, a spring that has had enough
        for x, y, r, n in ((0.52, 0.17, 25, 0.24), (0.55, 0.15, -38, 0.19), (0.47, 0.22, 6, 0.21)):
            with g.at(x, y, 0.4185, rz=r, ry=-1.0):
                g.box(n, 0.05, 0.0015, (0, 0, 0), "room_metal", faces="ZxXyY")
        with g.at(-0.62, 0.30, 0.412):
            g.tube([(0.018 * math.cos(q * 0.9), 0.018 * math.sin(q * 0.9), 0.006 * q) for q in range(12)], 0.0018, 5, "steel")
        blanket(g, W, D)


def blanket(g, W, D):
    """Wool throw over the back of the sofa: it follows back and seat, and in front it hangs straight down from the edge."""
    bv = kit._bvh([g])
    M = g.M
    Mi, R3 = M.inverted(), M.to_3x3()
    nu, nv = 34, 76
    x0, x1 = -0.60, 0.06
    cy, cz = -D / 2 + 0.20, 0.60

    def ray(p, d, far):
        hit = bv.ray_cast(M @ Vector(p), (R3 @ Vector(d)).normalized(), far)[0]
        return None if hit is None else Mi @ hit

    def surf(x, y, z, d, far):
        q = ray((x, y + d[0] * far, z + d[1] * far), (0, -d[0], -d[1]), far + 0.2)
        return None if q is None else (q.y, q.z)
    C = []
    for i in range(nu + 1):
        x = lerp(x0, x1, i / nu)
        f = [ray((x, D / 2 + 0.4, 0.14 + 0.03 * k), (0, -1, 0), 0.9) for k in range(10)]
        yf = max(q.y for q in f if q) + 0.004
        up = []
        for k in range(90):                                          # what lies under it, from the edge of the seat backwards
            y = yf - 0.040 - k * 0.012
            q = ray((x, y, 1.30), (0, 0, -1), 1.25)
            if q is None or (up and up[-1][1] > 0.6 and q.z < 0.6):
                break
            up.append((y, q.z + 0.003))
        zt = up[2][1]
        edge = [(yf - 0.036 * (1 - math.cos(rad(t))), zt - 0.036 + 0.036 * math.sin(rad(t))) for t in range(0, 91, 15)]
        yb = up[-1][0] - 0.010
        line = [(yf, 0.165 + 0.010 * math.sin(i * 0.4)), (yf, zt - 0.10)] + edge + up + [(yb, up[-1][1] - 0.04), (yb, 0.52)]
        acc = [0.0]
        for a, b in zip(line, line[1:]):
            acc.append(acc[-1] + math.dist(a, b))
        row, k = [], 0
        for j in range(nv + 1):
            s = acc[-1] * j / nv
            while k < len(acc) - 2 and acc[k + 1] < s:
                k += 1
            t = (s - acc[k]) / max(1e-9, acc[k + 1] - acc[k])
            row.append((lerp(line[k][0], line[k + 1][0], t), lerp(line[k][1], line[k + 1][1], t)))
        C.append(row)
    for _ in range(4):
        C = [[tuple(sum(C[a][b][q] for a in range(max(0, i - 1), min(nu, i + 1) + 1) for b in (max(0, j - 1), j, min(nv, j + 1))) / (3 * (min(nu, i + 1) - max(0, i - 1) + 1)) for q in (0, 1)) for j in range(nv + 1)] for i in range(nu + 1)]
    P = []
    for i in range(nu + 1):
        row = []
        for j in range(nv + 1):
            e = j / nv
            a, b = C[i][max(0, j - 1)], C[i][min(nv, j + 1)]
            n = (b[1] - a[1], -(b[0] - a[0]))                         # to the outside: in front forward, on top up
            L_ = math.hypot(*n) or 1.0
            n = (n[0] / L_, n[1] / L_)
            x = lerp(x0, x1, i / nu) + 0.016 * math.sin(e * 7 + 0.6) + 0.10 * max(0.0, 0.30 - e) * (i / nu - 0.35)
            y, z = C[i][j]
            h = surf(x, y, z, n, 0.09)
            up = 0.0 if h is None else max(0.0, (h[0] - y) * n[0] + (h[1] - z) * n[1])
            q = i / nu * 30
            fold = 0.0055 * (1 + math.sin(q * 1.05 + e * 6)) + 0.003 * (1 + math.sin(q * 2.3 - e * 11))
            up += 0.005 + fold * (0.5 + 1.1 * max(0.0, 1 - e * 5))
            row.append((x, y + n[0] * up, z + n[1] * up))
        P.append(row)
    ii, jj = list(range(nu + 1)), list(range(nv + 1))
    long = sum(math.dist(a, b) for a, b in zip(C[nu // 2], C[nu // 2][1:]))
    uv = lambda i, j: (0.03 + (x1 - x0) * i / nu, long * j / nv)      # noqa: E731

    def inner(i, j):
        a = Vector(P[i][j])
        b, c = Vector(P[i][min(nv, j + 1)]) - Vector(P[i][max(0, j - 1)]), Vector(P[min(nu, i + 1)][j]) - Vector(P[max(0, i - 1)][j])
        n = c.cross(b).normalized()
        return tuple(a - n * 0.0035 * (1 if n.dot(Vector((0, a.y - cy, a.z - cz))) > 0 else -1))
    g.grid(lambda i, j: P[i][j], ii, jj, "room_throw", uv=uv)
    g.grid(inner, ii, jj, "room_throw", uv=uv, flip=True)
    rng = random.Random(4)
    for i in range(nu * 3):                                          # fringe
        q = i / (nu * 3) * nu
        k = min(nu - 1, int(q))
        p = Vector(P[k][0]).lerp(Vector(P[k + 1][0]), q - k)
        g.rod(tuple(p), (p.x + rng.uniform(-0.006, 0.006), p.y + rng.uniform(-0.004, 0.008), p.z - rng.uniform(0.030, 0.044)), 0.0013, 3, "room_cream", caps=False)


def crate_table(g):
    """Two beer crates and a board."""
    x0, x1, _, H, z0, z1 = L.SOLID["crate_table"]
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "left"):
        for x, r in ((-0.21, 3), (0.21, -2)):
            with g.at(x, 0, 0, rz=r):
                crate(g)
        for i in range(4):
            plank(g, (-0.43, -0.165 + i * 0.110, 0.405), (0.43, -0.163 + i * 0.110, 0.405), 0.107, 0.022, "room_boards", (0, 0, 1), 0.003, k=i + 2)


def crate(g, col="room_red", fill=0, h=0.39 / 1.0, seed=1):
    """Plastic beer crate 0.40 x 0.30 x 0.39 with a grid for bottles."""
    W, D = 0.40, 0.32
    t = 0.012
    for s in (-1, 1):
        for (sx, sy, a) in ((0, s, W), (s, 0, D)):
            for z, hh in ((0.03, 0.06), (h * 0.5, h * 0.42), (h - 0.03, 0.06)):
                g.box(a if sx == 0 else t, t if sx == 0 else a, hh, (sx * (W / 2 - t / 2), sy * (D / 2 - t / 2), z), col, c=0.003)
            for q in (-0.46, 0.46) if sx == 0 else (-0.46, -0.16, 0.16, 0.46):         # the lettering needs the long side free
                p = (q * a * 0.98, sy * (D / 2 - t / 2 + 0.003), h / 2) if sx == 0 else (sx * (W / 2 - t / 2 + 0.003), q * a * 0.98, h / 2)
                g.box(0.022 if sx == 0 else t + 0.004, t + 0.004 if sx == 0 else 0.022, h, p, col, c=0.003)
    g.box(W - 0.02, D - 0.02, 0.01, (0, 0, 0.012), col)
    pic(g, "crate", 0, h * 0.5, D / 2 + 0.0005, 0.29)
    with g.at(rz=180):
        pic(g, "crate", 0, h * 0.5, D / 2 + 0.0005, 0.29)
    if fill:
        rng = random.Random(seed)
        for i in range(4):
            for j in range(3):
                if rng.random() < fill:
                    bottle(g, -0.142 + i * 0.095, -0.095 + j * 0.095, 0.02, 0.255, 0.032, "room_bottle", False, "room_brass" if rng.random() < 0.4 else None, "room_ivory", 9)


def fruit_machine(g):
    """NUDGE & REGRET. Takes ten pence pieces that are no longer money."""
    x0, x1, _, H, z0, z1 = L.SOLID["coin_machine"]
    W, D = z1 - z0 - 0.02, x1 - x0
    m = "room_mahogany"
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "left"):
        yf = D / 2
        g.box(W, D - 0.04, 0.10, (0, -0.02, 0.05), "room_black", c=0.004)
        for s in (-1, 1):                                            # cheeks with the profile of the machine
            pr = [(-D / 2, 0.10), (yf - 0.04, 0.10), (yf - 0.04, 0.78), (yf, 0.80), (yf, 0.92), (yf - 0.10, 1.02), (yf - 0.17, 1.36), (yf - 0.06, 1.44), (yf - 0.06, H - 0.03), (-D / 2, H - 0.03)]
            with g.at(s * (W / 2 - 0.013), 0, 0, rz=90), g.at(rx=90):
                g.plate(pr, 0.026, m, c=0.004, z=-0.013)
        g.box(W - 0.05, 0.02, H - 0.14, (0, -D / 2 + 0.012, 0.10 + (H - 0.14) / 2), "room_osb", faces="yY")
        g.box(W, D - 0.10, 0.03, (0, -0.02, H - 0.018), m, c=0.006)
        w = W - 0.056
        # belly: door, lit glass, payout tray
        g.box(w, 0.02, 0.68, (0, yf - 0.055, 0.44), "room_metal_dark", c=0.004)
        pic(g, "fruit_belly", 0, 0.56, yf - 0.0435, w - 0.10)
        for z in (0.408, 0.715):
            g.box(w - 0.06, 0.012, 0.014, (0, yf - 0.042, z), "chrome", c=0.003)
        g.box(0.30, 0.09, 0.10, (0, yf - 0.03, 0.25), "chrome", c=0.012)
        g.box(0.26, 0.075, 0.004, (0, yf - 0.025, 0.300), "room_black", faces="Z")
        g.box(0.20, 0.004, 0.05, (0, yf + 0.0155, 0.255), "room_black", faces="Y")
        # button deck
        with g.at(0, yf - 0.05, 0.97, rx=-46):
            g.box(w, 0.018, 0.155, (0, 0, 0), "room_metal_dark", c=0.003)
            for i in range(6):
                x = 0.205 - i * 0.082
                c = ("room_glow_red", "room_glow_amber", "room_glow_amber", "room_glow_amber", "room_red", "room_glow_green")[i]
                g.box(0.060, 0.012, 0.040, (x, 0.012, 0.018), "chrome", c=0.003)
                g.box(0.050, 0.014, 0.030, (x, 0.018, 0.018), c, c=0.004)
        g.box(w, 0.10, 0.02, (0, yf - 0.05, 0.905), m, c=0.004)
        # reels
        with g.at(0, yf - 0.150, 1.19, rx=-16.5):
            g.box(w, 0.02, 0.36, (0, -0.012, 0), "room_black")
            pic(g, "fruit_reels", 0, 0.03, 0.0005, w - 0.06)
            for z in (-0.092, 0.152):
                g.box(w - 0.03, 0.022, 0.016, (0, 0.006, z), "chrome", c=0.004)
            for x in (-(w / 2 - 0.018), w / 2 - 0.018):
                g.box(0.016, 0.022, 0.25, (x, 0.006, 0.03), "chrome", c=0.004)
            for i in range(3):
                g.box(0.10, 0.006, 0.030, (0.155 - i * 0.155, 0.002, -0.130), "room_red", c=0.002)
        # head
        g.box(w, 0.02, H - 1.47, (0, yf - 0.082, 1.44 + (H - 1.47) / 2), "room_black", faces="Y")
        a = K.ATLAS["fruit_top"]
        hh = H - 1.52
        with g.at(0, yf - 0.071, 0):
            u = a["uv"]
            g.sign("room_lit", w - 0.04, hh, 0.0, 1.455, 0.0, 1, 1, uv=(u[0], u[1] + (u[3] - u[1]) * 0.0, u[2], u[3]))
        for i in range(9):
            for z in (1.448, H - 0.055):
                g.ball(0.0095, (-(w / 2 - 0.02) + i * (w - 0.04) / 8, yf - 0.062, z), 8, 5, "room_glow_amber" if (i * 7 + int(z * 10)) % 4 else "room_ivory")
        # coins, side lever, notice
        g.box(0.07, 0.02, 0.13, (-(w / 2 - 0.05), yf - 0.044, 0.80 - 0.02), "chrome", c=0.004)
        g.box(0.004, 0.022, 0.032, (-(w / 2 - 0.05), yf - 0.043, 0.80), "room_black", faces="Y")
        pic(g, "coin", w / 2 - 0.07, 0.775, yf - 0.0435, 0.085)
        with g.at(W / 2 + 0.006, 0.02, 1.06):
            g.cyl(0.045, 0.028, (-0.005, 0, 0), 16, "chrome", axis=(1, 0, 0), c=0.006)
            g.rod((0.025, 0, 0), (0.045, 0.05, 0.30), 0.011, 9, "chrome")
            g.ball(0.027, (0.047, 0.053, 0.32), 14, 9, "room_red")
        pic(g, "t_kev", 0.10, 1.385, yf - 0.125, 0.10, -8)


def pallets(g):
    """Two pallets, crates on them, a tarpaulin, and boxes that never got unpacked."""
    x0, x1, _, H, z0, z1 = L.SOLID["pallets"]
    rng = random.Random(41)
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2 + 0.05, "back"):      # front to the room; local x = game x
        for k in range(3):
            z = k * 0.148
            for y in (-0.42, 0.0, 0.42):
                plank(g, (-0.60, y, z + 0.011), (0.60, y, z + 0.011), 0.10, 0.020, "room_boards", (0, 0, 1), 0.002)
                for x in (-0.54, 0, 0.54):
                    g.box(0.10, 0.10, 0.078, (x + rng.uniform(-.005, .005), y, z + 0.060), "room_boards", c=0.003)
            for i in range(7):
                if k == 2 and i == 5:
                    continue
                x = -0.55 + i * 0.183
                plank(g, (x, -0.48, z + 0.130), (x, 0.48, z + 0.130), rng.uniform(0.088, 0.10), 0.020, "room_boards", (0, 0, 1), 0.002)
        z = 3 * 0.148
        with g.at(-0.30, 0.02, z, rz=4):
            wood_crate(g, 0.62, 0.52, 0.46, "m_batteries")
        with g.at(0.36, -0.06, z, rz=-7):
            wood_crate(g, 0.52, 0.46, 0.34, "m_do_not")
            carton(g, 0.42, 0.34, 0.24, (0.02, 0.0, 0.345), 9, "m_opened", rng=rng)
        with g.at(-0.32, 0.0, z + 0.465, rz=-3):
            with g.at(rz=8):
                crate(g, "room_red", 0.75, 0.30, 4)


def wood_crate(g, w, d, h, label=None):
    """Crate of slats with corner posts and a stencil on it."""
    t = 0.016
    n = max(3, int(round(h / 0.11)))
    s_ = h / n
    for sx, sy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        W = (w if sx == 0 else d)
        for i in range(n):
            z = (i + 0.5) * s_
            if sx == 0:
                plank(g, (-W / 2, sy * (d / 2), z), (W / 2, sy * (d / 2), z), s_ - 0.010, t, "room_boards", (0, sy, 0), 0.002)
            else:
                plank(g, (sx * (w / 2), -W / 2, z), (sx * (w / 2), W / 2, z), s_ - 0.010, t, "room_boards", (sx, 0, 0), 0.002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box(0.055, 0.020, h, (sx * (w / 2 - 0.027), sy * (d / 2 + 0.017), h / 2), "room_boards", c=0.002)
            for i in range(n):
                g.bolt((sx * (w / 2 - 0.027), sy * (d / 2 + 0.027), (i + 0.5) * s_), (0, sy, 0), 0.005, 0.002, "iron_dark")
    for i in range(int(w / 0.12)):
        k = int(w / 0.12)
        plank(g, (-w / 2 + (i + 0.5) * w / k, -d / 2, h + 0.008), (-w / 2 + (i + 0.5) * w / k, d / 2, h + 0.008), w / k - 0.006, t, "room_boards", (0, 0, 1), 0.002)
    if label:
        pic(g, label, 0, h * 0.5, d / 2 + 0.0088, min(K.ATLAS[label]["w"], w * 0.62), 2)


def horn(g, y=0.0):
    """Exponential horn of the bingo hall, facing +Y, 0.55 long."""
    m = "room_metal"
    n = 10
    pr = []
    for i in range(n + 1):
        t = i / n
        pr.append((0.032 * math.exp(2.12 * t), 0.12 + 0.43 * t))
    with g.at(rx=-90):
        g.lathe(pr + [(pr[-1][0] + 0.012, pr[-1][1] + 0.004), (pr[-1][0] + 0.012, pr[-1][1] - 0.010)], 28, m, wear=0.3)
        g.lathe([(r - 0.004, z) for r, z in reversed(pr)], 28, m)
        g.lathe([(0.0005, -0.07), (0.075, -0.065), (0.085, -0.03), (0.085, 0.08), (0.045, 0.125), (0.034, 0.13)], 20, "room_metal_dark")
        g.cyl(0.028, 0.02, (0, 0, 0.13), 12, "room_black")
    g.tube(bend_path([(0, 0.02, 0.10), (0, 0.02, 0.17), (0, -0.05, 0.22)], 0.04, 4), 0.008, 6, "iron_dark")


def horns(g):
    for (x, y, z), d in ((L.HORNS[0][0], L.HORNS[0][1]), (L.HORNS[1][0], L.HORNS[1][1])):
        with g.at(m=Matrix.Translation(L.P(x, y, z)) @ look_y(L.P(*d))):
            horn(g)
        s = 1 if x > 0 else -1
        a = Vector(L.P(x, y, z))
        g.box(0.02, 0.14, 0.20, (s * (L.X - 0.01), a.y, a.z + 0.16), "iron_dark", c=0.003)
        g.bar((s * (L.X - 0.015), a.y, a.z + 0.20), (a.x, a.y, a.z + 0.20), 0.035, 0.008, "iron_dark")
        g.bar((s * (L.X - 0.015), a.y, a.z + 0.10), (a.x - s * -0.02, a.y, a.z + 0.18), 0.025, 0.006, "iron_dark")
        wire(g, droop((a.x, a.y, a.z + 0.02), (s * (L.X - 0.02), a.y + 0.10, 3.28), 0.12), 0.0045)


def look_y(d):
    """Rotation that turns +Y to d and keeps Z up."""
    d = Vector(d).normalized()
    x = d.cross(kit.Z).normalized()
    z = x.cross(d)
    return Matrix(((x.x, d.x, z.x, 0), (x.y, d.y, z.y, 0), (x.z, d.z, z.z, 0), (0, 0, 0, 1)))


# ---------------------------------------------------------------- the drinking side

def bar(g):
    """Ledge for glasses at the edge of the floor: scaffold tube, mahogany, a brass foot rail."""
    x0, x1, _, H, z0, z1 = L.SOLID["bar"]
    Ln = z1 - z0
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "right"):            # local x = +z of the game, front to the floor
        g.box(Ln, 0.33, 0.045, (0, 0, H - 0.0225), "room_mahogany", c=0.012, grain=(1, 0, 0), step=0.35)
        for s in (-1, 1):
            g.box(Ln - 0.02, 0.012, 0.03, (0, s * 0.166, H - 0.022), "room_brass", c=0.003)
        for x in (-1.45, 0.0, 1.45):
            g.cyl(0.026, H - 0.05, (x, 0, 0), 14, "room_metal_dark")
            with g.at(x, 0, 0):
                g.lathe([(0.13, 0), (0.135, 0.008), (0.12, 0.016), (0.034, 0.024), (0.032, 0.05)], 20, "iron_dark")
                g.lathe([(0.030, H - 0.11), (0.07, H - 0.052), (0.13, H - 0.046)], 16, "iron_dark")
            g.box(0.03, 0.20, 0.03, (x, 0.08, 0.22), "room_brass", c=0.006)
        g.rod((-Ln / 2 + 0.05, 0.17, 0.22), (Ln / 2 - 0.05, 0.17, 0.22), 0.019, 12, "room_brass")
        for s in (-1, 1):
            g.ball(0.026, (s * (Ln / 2 - 0.045), 0.17, 0.22), 12, 8, "room_brass")
        # rings that glasses left
        rng = random.Random(7)
        for i in range(22):
            x, y, r = rng.uniform(-1.5, 1.5), rng.uniform(-0.12, 0.12), rng.uniform(0.028, 0.040)
            a0 = rng.uniform(0, 360)
            n = 18
            a1 = a0 + rng.uniform(150, 360)
            pts = [(x + r * math.cos(rad(lerp(a0, a1, k / n))), y + r * math.sin(rad(lerp(a0, a1, k / n)))) for k in range(n + 1)]
            for p, q in zip(pts, pts[1:]):
                u, v = Vector((*p, 0)) - Vector((x, y, 0)), Vector((*q, 0)) - Vector((x, y, 0))
                f, h = 1 - 0.0022 / r, 1 + 0.0022 / r
                g.face([(x + u.x * f, y + u.y * f, H + 0.0004), (x + u.x * h, y + u.y * h, H + 0.0004), (x + v.x * h, y + v.y * h, H + 0.0004), (x + v.x * f, y + v.y * f, H + 0.0004)], "room_black", out=(0, 0, 1))
        with g.at(0.35, 0.03, H + 0.0008, rz=3):                                         # the brewery's towel, to be read from the floor
            a = K.ATLAS["towel"]
            U, w, d = a["uv"], 0.50, 0.50 * a["h"] / a["w"]
            n, m = 16, 7
            f = lambda u, v: (-(u - 0.5) * w, (0.5 - v) * d, 0.0035 + 0.0022 * math.sin(u * 23 + v * 5) * math.sin(v * 9 + u * 3) + 0.006 * max(0.0, u - 0.86) / 0.14 * v)      # noqa: E731
            for i in range(n):
                for j in range(m):
                    q = [(i / n, j / m), ((i + 1) / n, j / m), ((i + 1) / n, (j + 1) / m), (i / n, (j + 1) / m)]
                    g.face([f(*p) for p in q], "sign_room_c", [(U[0] + (U[2] - U[0]) * u, U[1] + (U[3] - U[1]) * v) for u, v in q], out=(0, 0, 1), smooth=True)


def darts(g):
    """Board in the corner with a tyre round it, lamp over it, chalk beside it."""
    cx = -5.35
    with on_front(g, cx, 0):                                         # local x = game x
        g.box(1.10, 0.016, 1.30, (0.0, 0.008, 1.73), "room_osb", c=0.003, step=0.4)
        with g.at(0, 0.016, 1.73):
            parts.tyre(g, 0.335, 0.10, (0, 0.05, 0), (0, 1, 0), 32, "rubber")
            a = K.ATLAS["darts"]
            u = a["uv"]
            r = 0.2275
            with g.at(rx=-90):
                g.lathe([(r, 0), (r, 0.038), (r - 0.004, 0.040)], 36, "room_black")
            n = 36
            p = [(math.sin(math.tau * i / n), math.cos(math.tau * i / n)) for i in range(n)]
            g.face([(-q[0] * (r - 0.003), 0.0402, q[1] * (r - 0.003)) for q in p], "sign_room", [((u[0] + u[2]) / 2 + q[0] * (u[2] - u[0]) / 2 * 0.99, (u[1] + u[3]) / 2 + q[1] * (u[3] - u[1]) / 2 * 0.99) for q in p], out=(0, 1, 0))
            for t in (0.107, 0.170):
                g.torus(t, 0.0010, (0, 0.0412, 0), 40, 3, "steel", (0, 1, 0))
            rng = random.Random(2)
            for x, z, c in ((0.045, 0.092, "room_red"), (-0.02, 0.107, "room_red"), (-0.16, -0.05, "room_blue"), (0.36, 0.30, "room_blue"), (-0.44, -0.31, "room_yellow")):
                with g.at(x, 0.040 if abs(x) < 0.2 else 0.0, z, rx=-90 + rng.uniform(-12, 4), ry=rng.uniform(-8, 8)):
                    g.lathe([(0.0004, -0.01), (0.0012, 0.02), (0.0036, 0.026), (0.0040, 0.072), (0.0020, 0.078), (0.0018, 0.115)], 8, "room_brass", mats=["steel", "steel", "room_brass", "room_brass", c])
                    for k in range(4):
                        with g.at(rz=k * 90):
                            g.face([(0, 0, 0.105), (0.018, 0, 0.122), (0.018, 0, 0.148), (0, 0, 0.150)], c)
                            g.face([(0, 0, 0.150), (0.018, 0, 0.148), (0.018, 0, 0.122), (0, 0, 0.105)], c)
        with g.at(0.80, 0, 1.62):
            card_pic(g, "chalk", 0, 0, 0.0, 0.32, -1, 0.012, "room_wood")
        card_pic(g, "ale", 0.95, 2.36, 0.013, 0.60, 1.2, 0.008, "room_brass")
        # lamp
        g.tube(bend_path([(0, 0.02, 2.62), (0, 0.60, 2.62), (0, 0.78, 2.52)], 0.10, 5), 0.009, 8, "room_metal_dark")
        with g.at(0, 0.82, 2.50, rx=-47):
            g.lathe([(0.022, 0.06), (0.030, 0.045), (0.045, 0.02), (0.085, -0.06)][::-1], 18, "room_metal_dark")
            g.lathe([(0.0005, 0.02), (0.040, 0.015), (0.082, -0.0595)], 18, "room_enamel")
            g.ball(0.026, (0, 0, -0.02), 10, 7, "lamp_warm")
        for i in range(26):                                          # misses
            a, r = rng.uniform(0, 6.28), rng.uniform(0.30, 0.62)
            x, z = r * math.cos(a), 1.73 + r * math.sin(a)
            if abs(x) < 0.54 and 1.1 < z < 2.36:
                g.box(0.004, 0.001, 0.004, (x, 0.0166, z), "room_black", faces="Y")
    # line to throw from
    g.box(0.60, 0.045, 0.0015, (cx, -(L.ZF - 2.37), 0.0012), "room_tape", faces="Z")
    g.region(rect(cx - 0.36, -L.ZF + 0.10, cx + 0.36, -L.ZF + 2.36), mat="rubber", step=0.5, z=0.004)


def sideboard(g):
    """Fifties sideboard that serves as a bar: space on top for whatever people drink."""
    x0, x1, _, H, z0, z1 = L.SOLID["sideboard"]
    W, D = z1 - z0, x1 - x0
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "right"):
        g.box(W, D, 0.62, (0, 0, 0.53), "room_pine", c=0.006, step=0.5)
        g.box(W + 0.05, D + 0.03, 0.035, (0, 0.005, H - 0.0175 - 0.04), "room_mahogany", c=0.010, grain=(1, 0, 0), step=0.4)
        for s in (-1, 1):
            for y in (-0.16, 0.16):
                with g.at(s * (W / 2 - 0.12), y, 0.0):
                    g.cyl(0.013, 0.23, (0, 0, 0), 9, "room_black", r2=0.022)
        for i in range(4):
            x = -W / 2 + (i + 0.5) * W / 4
            if i in (0, 3):
                g.box(W / 4 - 0.02, 0.016, 0.54, (x, D / 2 + 0.004, 0.53), "room_mahogany", c=0.005)
                g.ball(0.013, (x + (0.12 if i == 3 else -0.12), D / 2 + 0.022, 0.55), 9, 6, "room_brass")
            else:
                for k in range(3):
                    z = 0.35 + k * 0.183
                    g.box(W / 4 - 0.02, 0.016, 0.170, (x, D / 2 + 0.004, z), "room_mahogany", c=0.005)
                    g.box(0.10, 0.018, 0.012, (x, D / 2 + 0.018, z + 0.03), "room_brass", c=0.003)
        # radio on top, set to a station that closed
        with g.at(-0.50, -0.04, H - 0.04, rz=-6):
            g.box(0.42, 0.20, 0.25, (0, 0, 0.13), "room_wood", c=0.022)
            g.box(0.23, 0.004, 0.18, (0.07, 0.101, 0.135), "room_cloth2", c=0.001)
            for i in range(9):
                g.box(0.22, 0.004, 0.004, (0.07, 0.104, 0.065 + i * 0.0175), "room_brass", faces="xXzZY")
            g.box(0.12, 0.004, 0.055, (-0.125, 0.102, 0.19), "room_shade", c=0.001)
            g.box(0.002, 0.002, 0.05, (-0.10, 0.105, 0.19), "room_red")
            for x in (-0.16, -0.09):
                g.cyl(0.021, 0.018, (x, 0.10, 0.095), 14, "room_ivory", axis=(0, 1, 0), c=0.004)


def school_chair(g, seat="room_pine", tube="room_metal_dark"):
    """Stacking chair: bent steel tube, two pieces of plywood. Front +Y, feet on z = 0."""
    r = 0.0105
    for s in (-1, 1):
        x = s * 0.185
        g.tube(bend_path([(x * 1.10, 0.22, 0), (x, 0.17, 0.43), (x, -0.17, 0.43), (x * 1.12, -0.24, 0)], 0.045, 5), r, 8, tube)
        g.tube(bend_path([(x * 0.98, 0.02, 0.425), (x * 0.98, -0.175, 0.435), (x * 0.96, -0.245, 0.80)], 0.05, 5), r * 0.95, 8, tube)
        for y in (0.222, -0.242):
            g.cyl(0.014, 0.022, (x * (1.10 if y > 0 else 1.12), y, 0), 9, "rubber")
    g.rod((-0.185, 0.165, 0.425), (0.185, 0.165, 0.425), r * 0.85, 7, tube)
    g.rod((-0.185, -0.15, 0.425), (0.185, -0.15, 0.425), r * 0.85, 7, tube)

    def f(u, v):
        x, y = (u - 0.5) * 0.40, (v - 0.5) * 0.39
        k = abs(u - 0.5) * 2
        return (x, y, 0.445 + 0.010 * k * k - 0.022 * max(0, v - 0.75) ** 2 * 16 * 0.6 + 0.004 * math.sin(v * 3))
    us, vs = [i / 8 for i in range(9)], [i / 8 for i in range(9)]
    g.shell(f, us, vs, 0.010, seat, uv=lambda u, v: (u * 0.4, v * 0.39))

    def b(u, v):
        x, z = (u - 0.5) * 0.40, 0.655 + v * 0.16
        k = abs(u - 0.5) * 2
        return (x, -0.205 - (z - 0.655) * 0.20 + 0.030 * (k * k) - 0.012, z)
    g.shell(b, us, [i / 4 for i in range(5)], 0.010, seat, uv=lambda u, v: (u * 0.4, v * 0.16))
    for s in (-1, 1):
        for z in (0.70, 0.77):
            with g.at(s * 0.178, -0.198 - (z - 0.655) * 0.2, z, rx=-90 + 11):
                g.cyl(0.006, 0.004, (0, 0, 0), 7, "steel")
        for y in (-0.10, 0.10):
            g.cyl(0.006, 0.003, (s * 0.16, y, 0.4525), 7, "steel")


def pub_stool(g, H=0.74, seat="room_wood"):
    """Turned beech stool with a ring to put the heels on."""
    for k in range(4):
        a = rad(45 + 90 * k)
        c, s = math.cos(a), math.sin(a)
        p0, p1 = Vector((0.200 * c, 0.200 * s, 0)), Vector((0.105 * c, 0.105 * s, H - 0.03))
        n = 12
        pts, rr = [], []
        for i in range(n + 1):
            t = i / n
            pts.append(p0.lerp(p1, t))
            rr.append(0.0145 + 0.0035 * math.sin(t * math.pi) + (0.0035 if i in (3, 8) else 0) - (0.002 if i in (2, 4, 7, 9) else 0))
        g.tube(pts, 0.017, 9, "room_pine", radii=rr)
    for z, k in ((0.24, 0), (0.33, 1)):
        for q in range(2):
            a = rad(45 + 90 * (q * 2 + k)), rad(45 + 90 * (q * 2 + 1 + k))
            t = z / (H - 0.03)
            r = lerp(0.200, 0.105, t)
            g.rod((r * math.cos(a[0]), r * math.sin(a[0]), z), (r * math.cos(a[1]), r * math.sin(a[1]), z), 0.0105, 8, "room_pine")
    g.lathe([(0.0005, H - 0.034), (0.150, H - 0.034), (0.165, H - 0.024), (0.168, H - 0.012), (0.160, H - 0.002), (0.10, H - 0.006), (0.0005, H - 0.012)], 28, seat, wear=[0, 0.6, 0.8, 0.8, 0.3, 0])


def bar_stool(g, H=0.76):
    """Chrome stool, red vinyl, split and taped."""
    g.lathe([(0.200, 0), (0.203, 0.006), (0.190, 0.016), (0.10, 0.030), (0.034, 0.046), (0.028, 0.06), (0.027, H - 0.17)], 28, "room_chrome")
    g.lathe([(0.018, H - 0.18), (0.018, H - 0.07), (0.10, H - 0.065)], 14, "room_chrome")
    g.torus(0.155, 0.0095, (0, 0, 0.27), 28, 8, "room_chrome")
    for k in range(3):
        a = rad(90 + 120 * k)
        g.rod((0.026 * math.cos(a), 0.026 * math.sin(a), 0.25), (0.150 * math.cos(a), 0.150 * math.sin(a), 0.27), 0.007, 7, "room_chrome")
    g.lathe([(0.10, H - 0.068), (0.178, H - 0.062), (0.180, H - 0.035)], 28, "room_chrome")
    g.lathe([(0.178, H - 0.050), (0.188, H - 0.030), (0.180, H - 0.006), (0.150, H + 0.004), (0.07, H - 0.002), (0.0005, H - 0.004)], 28, "room_leather_red", wear=[0, 0.7, 0.4, 0.1, 0])
    with g.at(0.045, 0.02, H + 0.0045, rz=33, rx=-1.5):
        g.box(0.17, 0.047, 0.0012, (0, 0, -0.0015), "room_metal", faces="xXyYZ")
    with g.at(0.055, 0.005, H + 0.0055, rz=-24, rx=1):
        g.box(0.13, 0.047, 0.0012, (0, 0, -0.0015), "room_metal", faces="xXyYZ")


def corner(g):
    bar(g)
    darts(g)
    sideboard(g)
    horns(g)
    x0, x1, _, _, z0, z1 = L.SOLID["stacked_chairs"]
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2 + 0.02, "back"):
        for i in range(7):
            with g.at(((i * 5) % 3 - 1) * 0.006, 0.008 * i - 0.02, 0.078 * i, rz=((i * 7) % 5 - 2) * 0.5):
                school_chair(g, ("room_pine", "room_pine", "room_wood")[i % 3])
    x0, x1, _, _, z0, z1 = L.SOLID["stacked_stools"]
    with g.at((x0 + x1) / 2, -(z0 + z1) / 2, 0, rz=12):
        pub_stool(g, 0.62, "room_wood")
    with g.at((x0 + x1) / 2 + 0.01, -(z0 + z1) / 2, 0.62 + 0.61, rx=180, rz=25):
        pub_stool(g, 0.62, "room_wood")
    # cartons under the fuse board, a gas heater
    x0, x1, _, _, z0, z1 = L.SOLID["cartons_front"]
    rng = random.Random(61)
    with stand(g, (x0 + x1) / 2, (z0 + z1) / 2, "back"):
        carton(g, 0.58, 0.46, 0.42, (-0.30, -0.02, 0), 2, "m_rocks", rng=rng)
        carton(g, 0.46, 0.40, 0.34, (-0.32, -0.03, 0.42), -6, "m_tax", rng=rng)
        carton(g, 0.40, 0.44, 0.30, (0.28, -0.02, 0), 7, "m_vhs", True, rng)
        for i in range(9):
            with g.at(0.28 + rng.uniform(-0.12, 0.12), -0.02 + rng.uniform(-0.14, 0.14), 0.20 + rng.uniform(0, 0.10), rz=rng.uniform(0, 180), rx=rng.uniform(-50, 50)):
                g.box(0.187, 0.103, 0.025, (0, 0, 0), "room_black", c=0.002)
                g.box(0.12, 0.05, 0.0005, (0, 0, 0.0128), "room_paper", faces="Z")


def fight(g):
    sofa(g)
    crate_table(g)
    fruit_machine(g)
    pallets(g)


def build(g, zone):
    (fight if zone == "fight" else corner)(g)
