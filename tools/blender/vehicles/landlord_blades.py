"""One of the six mower blades the Landlord folds out from under himself: grounds maintenance, included in the service charge.

Origin at the hinge, +Y outwards to the tip 19 m away, z = 0 is 1.35 m above the ground when he mows. He turns to the left as seen from
above, so the edge that cuts is at -X. Nodes, all at the origin except the blade:
  post   the kingpin it swings round, 5 m up into his belly
  arm    box girder with the cylinder that pushes the blade out
  slide  what comes out of the girder: the game draws it in by up to REACH along Y
  blade  bolted to the end of the slide, turns about Z there; this is what comes off and runs along the ground
  sign   something the council put up; only one of the six still has it
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import NO, Rig, flat, hoop, noise3, quad, ram, stud, studs  # noqa: E402

FONTS = os.path.join(k.ROOT, "game", "assets", "fonts")
ANTON = os.path.join(FONTS, "Anton-Regular.ttf")
BARLOW = os.path.join(FONTS, "BarlowCondensed-Bold.ttf")

ELBOW, TIP = 9.0, 19.0
SLEEVE = 5.0        # the girder ends here...
REACH = 4.1         # ...and so much of the slide goes back into it
LONG = TIP - ELBOW
Z_ARM = 0.46        # middle of the girder
GW, GH = 1.00, 0.86
SW, SH_ = 0.66, 0.54


# --------------------------------------------------------------------------
# the blade: origin in its bolt
# --------------------------------------------------------------------------
def bent(y):
    """How high the flat of it lies: cranked down behind the bolt, and bent up again towards the tip by something that did not give way."""
    return float(np.interp(y, [-0.9, 1.1, 2.3, 5.5, 7.2, 8.6, LONG], [-0.16, -0.16, -0.56, -0.66, -0.56, -0.42, -0.30]))


def twist(y):
    """Its edge hangs lower than its back, by so much over the whole width."""
    return float(np.interp(y, [0.0, 2.3, 4.0, 7.0, LONG], [0.0, 0.05, 0.20, 0.30, 0.42]))


def chord(y):
    """From the edge to the back."""
    a = float(np.interp(y, [-0.9, -0.75, -0.45, 0.0, 1.2, 2.6, 5.0, 9.4, LONG], [-0.30, -0.56, -0.80, -0.88, -0.86, -1.08, -1.20, -1.16, -1.02]))
    b = float(np.interp(y, [-0.9, -0.75, -0.45, 0.0, 1.2, 2.6, 5.0, 9.4, LONG], [0.30, 0.56, 0.80, 0.88, 0.86, 1.02, 1.12, 1.10, 0.80]))
    return a, b


def lift(y, u):
    """The wing at the end that is there to blow the grass out."""
    return 1.18 * float(smoothstep(5.6, 8.3, y)) * max(0.0, (u - 0.60) / 0.40) ** 1.55


def surface(y, u):
    a, b = chord(y)
    return np.array((lerp(a, b, u) - 0.16 * lift(y, u), y, bent(y) + twist(y) * (u - 0.42) + lift(y, u)))


THICK = 0.17
ACROSS = (0.0, 0.055, 0.11, 0.24, 0.40, 0.60, 0.72, 0.82, 0.91, 1.0)  # the first two are the bevel


def steel(y, u):
    """Rust, and along the edge a strip that the grass keeps bright: wider towards the tip, where it does most of the work."""
    far = lerp(0.12, 0.44, float(smoothstep(3.0, 9.0, y))) + 0.10 * math.sin(y * 1.7)
    return "metal" if y > 2.9 and u < far else "rust"


def body():
    rnd = random.Random(13)
    ys = [-0.9, -0.75, -0.45, 0.0, 0.5, 1.1, 1.5, 1.9, 2.3, 2.65, 3.0]
    y = 3.0
    nick = {}
    while y < LONG - 0.12:
        y = min(y + rnd.uniform(0.20, 0.34), LONG)
        ys.append(y)
        if rnd.random() < 0.34:
            nick[len(ys) - 1] = rnd.choice((0.06, 0.09, 0.12, 0.20, 0.30))
    for i, q in enumerate(ys):  # one real bite out of it, where a kerb was
        if 6.15 < q < 6.75:
            nick[i] = 0.46 + 0.12 * math.sin(q * 20)
    ys[-1] = LONG
    m = len(ACROSS)
    v = []
    for i, q in enumerate(ys):
        sharp = float(smoothstep(2.6, 3.4, q))
        cut = nick.get(i, 0.0)
        top, low = [], []
        for j, u in enumerate(ACROSS):
            p = surface(q, u)
            if j < 3 and cut:
                p[0] += cut * (1.0 - j * 0.28)
            e = 1.0 if j >= 2 else lerp(1.0, (0.06, 0.52)[j], sharp)
            back = 1.0 if u < 0.95 else 0.7
            top.append(p + (0, 0, THICK * 0.5 * e * back + (0.0 if j >= 2 else -0.035 * sharp * (2 - j))))
            low.append(p - (0, 0, THICK * 0.5 * e * back + (0.0 if j >= 2 else 0.02 * sharp * (2 - j))))
        v += top + low[::-1]
    w = 2 * m
    f, mats, wear, ang = [], [], [], []
    for i in range(len(ys) - 1):
        mid = (ys[i] + ys[i + 1]) / 2
        for j in range(w):
            j2 = (j + 1) % w
            f.append((i * w + j, (i + 1) * w + j, (i + 1) * w + j2, i * w + j2))
            a = j if j < m else w - 1 - j
            edge = (j < 2 or j >= w - 3) and mid > 2.9
            mats.append("chrome" if edge and rnd.random() < 0.80 else "metal" if edge else steel(mid, (ACROSS[min(a, m - 1)] + ACROSS[max(min(a, m - 1) - (1 if j >= m else -1), 0) if min(a, m - 1) < m - 1 else m - 1]) / 2))
            wear.append(1.0)
            ang.append(30)
    f += [tuple(range(w)), tuple((len(ys) - 1) * w + j for j in range(w))[::-1]]
    g = Geo(v, f, "rust", 30, 1.0)
    g.m[:len(mats)] = mats
    n, _ = g.normals()
    if n[m // 2][2] < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def on_top(g, under=False):
    """Lays something flat (x along the blade, y across it) onto it. Seen from above, or from below."""
    def fn(p):
        out = np.empty_like(p)
        for i, (x, y, z) in enumerate(p):
            a, b = chord(x)
            s = surface(x, (y - a) / (b - a))
            out[i] = s + np.array((0, 0, (THICK * 0.5 + 0.012 + z) * (-1 if under else 1)))
        return out
    q = g.warp(fn)
    return q


def words(s, size, x, y, mat, font=ANTON, under=False, worn=0.0, seed=3):
    """Stencilled along the blade. From above one reads it with the edge coming towards oneself, from below on the way out to the tip."""
    g = flat(text(s, size, 0.01, mat, 1, font=font, align="LEFT"))
    g.v[:, 2] = 0
    lo, hi = g.bounds()
    g.v[:, :2] -= ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    if worn > 0:
        rnd = random.Random(seed)
        gone = [rnd.random() < worn for _ in g.f]
        g.f, g.m, g.a, g.w, g.n = ([q for q, x_ in zip(l, gone) if not x_] for l in (g.f, g.m, g.a, g.w, g.n))
    g = g if under else g.mirror("x")
    g.v[:, :2] += (x, y)
    g = on_top(g, under)
    n, _ = g.normals()
    if len(n) and (n[:, 2].mean() < 0) != under:
        g.f = [q[::-1] for q in g.f]
    return g.wear(-1.0)


def patch(x, y, w, h, t=0.05, mat="metal", turn=0.0, under=False, rivets=0.055):
    """A plate somebody put over a crack."""
    nx, ny = max(1, round(w / 0.5)), max(1, round(h / 0.5))
    v = [(lerp(-w / 2, w / 2, i / nx), lerp(-h / 2, h / 2, j / ny), 0) for i in range(nx + 1) for j in range(ny + 1)]
    f = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]
    g = Geo(v, f, mat, 30, 1.0).xf(T(x, y, 0), R("z", turn))
    top = on_top(g.move(0, 0, t), under)
    n, _ = top.normals()
    if (n[:, 2].mean() < 0) != under:
        top.f = [q[::-1] for q in top.f]
    edge = {}
    for q in top.f:
        for a, b in zip(q, q[1:] + q[:1]):
            edge[(a, b)] = edge.get((a, b), 0) + 1
    rim = Geo(np.vstack([top.v, top.v - (0, 0, (t + 0.06) * (-1 if under else 1))]), [(b, a, a + len(top.v), b + len(top.v)) for a, b in edge if (b, a) not in edge], mat, 30, 1.0)
    out = [top, rim]
    if rivets:
        ps = []
        for i in range(nx * 2 + 1):
            for s in (-1, 1):
                ps.append((lerp(-w / 2 + 0.12, w / 2 - 0.12, i / (nx * 2)), s * (h / 2 - 0.11)))
        for px, py in ps:
            q = np.array((px, py, t, 1.0)) @ (T(x, y, 0) @ R("z", turn)).T
            p = on_top(Geo([q[:3]], [], mat), under).v[0]
            out.append(place(stud(rivets, rivets * 0.8), p, (0, 0, -1 if under else 1)))
    return join(out)


def nut(at, r=0.46, up=1):
    """Hexagon with its washer and the end of the thread; nobody has got it undone since 1974."""
    g = [lathe([(r * 1.62, 0.0), (r * 1.58, 0.09), (r * 1.1, 0.10)], 18, "metal", caps=NO, ang=35, wear=0.9), lathe([(r, 0.10), (r, 0.44), (r * 0.84, 0.52), (r * 0.5, 0.52)], 6, "metal", caps=NO, ang=30, wear=1.0),
         lathe([(r * 0.5, 0.48), (r * 0.5, 0.66), (r * 0.42, 0.72), (0, 0.72)], 10, "rust", caps=NO, ang=40, wear=0.6)]
    return join(g).xf(aim((0, 0, up), (0, 1, 0), at))


def lamp(y, u):
    """A rear light in a cage, so that one can see how far he reaches. It was somebody's."""
    p, q = surface(y, u), surface(y, u + 0.02)
    n = unit(np.cross((0, 1, 0), q - p))
    n = n if n[2] > 0 else -n
    g = [lathe([(0.24, 0.0), (0.24, 0.07), (0.17, 0.09)], 12, "metal", caps=NO, ang=35, wear=0.8), lathe([(0.15, 0.06), (0.15, 0.20), (0.09, 0.28), (0, 0.30)], 10, "light_rear", caps=NO, ang=70, wear=0)]
    for i in range(3):
        a = PI * i / 3
        g.append(tube([(0.19 * math.cos(a), 0.19 * math.sin(a), 0.06), (0.18 * math.cos(a), 0.18 * math.sin(a), 0.24), (0, 0, 0.35), (-0.18 * math.cos(a), -0.18 * math.sin(a), 0.24), (-0.19 * math.cos(a), -0.19 * math.sin(a), 0.06)], 0.016, 3, mat="metal", caps=False))
    return place(join(g), p + n * THICK * 0.5, n)


def blade():
    g = [body(), lamp(9.62, 0.30), lamp(9.05, 0.97)]
    # the bolt it hangs from, two smaller ones that were meant to shear, and the plate under them
    g += [nut((0, 0, -0.27), 0.40, -1)]
    for x, y in ((-0.45, 0.62), (0.45, 0.62)):
        g.append(place(hexbolt(0.15, 0.16), (x, y, -0.25), (0, 0, -1)))
        g.append(place(hexbolt(0.15, 0.16), (x, y, -0.07), (0, 0, 1)))
    # repairs, above and below
    g += [patch(2.05, 0.0, 0.9, 1.30, 0.06, "metal", -3), patch(6.02, 0.30, 0.62, 1.05, 0.05, "metal", 9), patch(5.95, 0.0, 0.8, 1.2, 0.05, "metal", -7, True), patch(9.42, -0.05, 0.62, 0.8, 0.05, "rust", 12)]
    # weld that runs along the crack
    for a, b, s in (((3.35, -0.5), (4.15, 0.75), 1), ((7.3, -0.75), (7.75, 0.35), 2)):
        pts = []
        for t in np.linspace(0, 1, 9):
            x, y = lerp(a[0], b[0], t) + 0.07 * math.sin(t * 9 + s), lerp(a[1], b[1], t)
            pts.append(on_top(Geo([(x, y, 0.0)], [], "metal")).v[0])
        g.append(weld_bead(pts, 0.055, s, "metal", 4, 2.2))
    g += [words("KEEP OFF", 0.94, 7.72, -0.08, "bone", worn=0.04), words("THE GRASS", 0.94, 4.18, 0.10, "bone", worn=0.04, seed=5)]
    g += [words("KEEP OFF", 1.0, 3.95, 0.0, "yellow", under=True, worn=0.03), words("THE GRASS", 0.96, 7.98, -0.10, "yellow", under=True, worn=0.04, seed=8)]
    # what it has picked up on the way: wire fence and a length of somebody's washing line, wound round behind the bolt
    rnd = random.Random(5)
    for i in range(5):
        y = 1.15 + i * 0.11 + rnd.uniform(-0.04, 0.04)
        a, b = chord(y)
        z = bent(y)
        q = [(a - 0.05, y, z), (a + 0.05, y + 0.06, z + 0.16), (0.1, y + 0.10, z + 0.15 + rnd.uniform(0, 0.06)), (b - 0.05, y + 0.05, z + 0.16), (b + 0.05, y, z), (b - 0.05, y - 0.03, z - 0.14), (0, y - 0.05, z - 0.16), (a + 0.05, y - 0.02, z - 0.14)]
        g.append(tube(q, 0.030, 3, closed=True, mat="metal" if i % 2 else "rust", wear=0.3))
    for s, l in ((0.62, 1.4), (0.2, 0.9), (-0.3, 1.1)):
        p0 = np.array((s, 1.45, bent(1.45) + 0.13))
        g.append(tube([p0, p0 + (0.25, l * 0.4, 0.34), p0 + (0.15, l * 0.8, 0.22), p0 + (0.42, l, 0.52)], 0.028, 3, mat="rust", caps=False))
    return join(g)


def notice():
    """A sign that used to stand in front of it. Post and all; bolt-shaped hole in the middle."""
    M = T(0.55, 2.75, -0.30) @ R("z", 24) @ R("x", 30)
    g = [tube([(0, -1.5, -0.02), (0.02, 0.2, 0.0), (0.10, 1.2, 0.10)], 0.055, 6, mat="metal", wear=0.5),
         plate(rrect(1.9, 1.15, 0.10, 2), 0.035, 0.0, mat="white", wear=0.9).xf(T(0.06, 1.05, 0.10), R("x", 8), R("y", -9))]
    F = T(0.06, 1.05, 0.10) @ R("x", 8) @ R("y", -9)
    g.append(quad(-0.90, 0.90, 0.20, 0.52, 0.039, "red").wear(-1.0).xf(F))
    g += [flat(text("NO BALL GAMES", 0.25, 0.01, "white", 1, font=BARLOW)).wear(-1.0).xf(F @ T(0, 0.36, 0.034)),
          flat(text("OR GRASS", 0.34, 0.01, "trim", 1, font=BARLOW)).wear(-1.0).xf(F @ T(0, -0.02, 0.032)),
          flat(text("BY ORDER", 0.20, 0.01, "trim", 1, font=BARLOW)).wear(-1.0).xf(F @ T(0, -0.36, 0.032))]
    return join(g).xf(M)


# --------------------------------------------------------------------------
# the arm: origin in the hinge
# --------------------------------------------------------------------------
def web(x0, y0, y1, h, mat, holes, t=0.07):
    """Side of the girder with holes to make it lighter, standing at x0."""
    o = [(y0, -h / 2), (y1, -h / 2), (y1, h / 2), (y0, h / 2)]
    hs = [[(y + r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, TAU, 14, endpoint=False)] for y, r in holes]
    g = plate(o, t, 0.0, holes=hs, mat=mat, wear=0.7)
    return g.xf(T(x0 - t / 2, 0, Z_ARM), aim((1, 0, 0), (0, 0, 1)))


def girder():
    w, h = GW, GH
    holes = [(1.55, 0.26), (2.35, 0.26), (3.15, 0.26), (3.90, 0.22)]
    g = []
    for s in (-1, 1):
        g.append(web(s * (w / 2 - 0.06), 0.55, SLEEVE - 0.15, h - 0.08, "yellow", holes))
    for z, m in ((Z_ARM + h / 2, "yellow"), (Z_ARM - h / 2, "rust")):
        p = plate([(-w / 2 - 0.10, 0.45), (w / 2 + 0.10, 0.45), (w / 2 + 0.10, SLEEVE - 0.1), (-w / 2 - 0.10, SLEEVE - 0.1)], 0.07, 0.0, mat=m, wear=1.0)
        g.append(p.move(0, 0, z - 0.035))
    for y in (1.15, 1.95, 2.75, 3.52, 4.30):  # stiffeners
        for s in (-1, 1):
            g.append(box(0.10, 0.06, h - 0.08, 0, mat="metal", at=(s * (w / 2 + 0.01), y, Z_ARM), wear=0.8))
    # the collar the slide comes out of: black and yellow, because of health and safety
    y0, y1, W, H, t = SLEEVE - 0.42, SLEEVE + 0.04, w + 0.34, h + 0.30, 0.20
    o, i = rrect(W, H, 0.08, 1), rrect(W - 2 * t, H - 2 * t, 0.03, 1)
    n = len(o)
    v = [(x, y, Z_ARM + z) for y, q in ((y0, o), (y1, o), (y1, i), (y0, i)) for x, z in q]
    f = [(a * n + j, a * n + (j + 1) % n, ((a + 1) % 4) * n + (j + 1) % n, ((a + 1) % 4) * n + j) for a in range(4) for j in range(n)]
    col = Geo(v, f, "metal", 35, 1.0)
    nn, _ = col.normals()
    if nn[n][1] < 0:
        col.f = [q[::-1] for q in col.f]
    g.append(col)
    for s in (-1, 1):  # stripes on top, underneath and on the front
        for j in range(6):
            x = lerp(-W / 2 + 0.05, W / 2 - 0.25, j / 5)
            z = Z_ARM + s * (H / 2 + 0.006)
            q = [(x, y0 + 0.02, z), (x + 0.11, y0 + 0.02, z), (x + 0.20, y1 - 0.02, z), (x + 0.09, y1 - 0.02, z)]
            g.append(Geo(q, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], "yellow" if j % 2 else "trim", 40, -1.0))
        for z in (-0.3, 0.0, 0.3):
            g.append(place(hexbolt(0.075, 0.07), (s * W / 2, (y0 + y1) / 2, Z_ARM + z), (s, 0, 0)))
    # the cylinder that pushes it out, along the back
    x = w / 2 + 0.34
    g.append(lathe([(0.0, 0.0), (0.17, 0.02), (0.19, 0.10), (0.19, 3.55), (0.215, 3.58), (0.215, 3.80), (0.11, 3.86)], 12, "metal", caps=NO, ang=40, wear=0.6).xf(T(x, 1.0, Z_ARM + 0.08), R("x", -90)))
    for y in (1.35, 3.1, 4.45):
        g.append(box(0.34, 0.16, 0.50, 0.03, 1, "metal", at=(x - 0.14, y, Z_ARM + 0.06), wear=0.8))
    g.append(cable([(x, 1.25, Z_ARM + 0.26), (x - 0.05, 0.9, Z_ARM + 0.75), (0.25, 0.3, Z_ARM + 0.95), (0.1, 0.05, Z_ARM + 1.5)], 0.055, 5, 4))
    g.append(cable([(x, 4.55, Z_ARM + 0.28), (x - 0.25, 4.1, Z_ARM + 0.62), (x - 0.35, 2.6, Z_ARM + 0.53), (x - 0.3, 1.1, Z_ARM + 0.62), (0.32, 0.25, Z_ARM + 1.0), (0.18, 0.02, Z_ARM + 1.5)], 0.055, 5, 4))
    # what it says on it
    up = Z_ARM + h / 2 + 0.030
    for s, size, y in (("GROUNDS", 0.46, 3.80), ("MAINTENANCE", 0.46, 2.18)):
        q = flat(text(s, size, 0.01, "bone", 1, font=BARLOW)).wear(-1.0)
        g.append(q.xf(T(0.0, y, up), R("z", -90)))
    g.append(join(plate(rrect(1.15, 0.42, 0.05, 1), 0.02, 0, mat="bone", wear=0.6), flat(text("INCLUDED IN YOUR SERVICE CHARGE", 0.105, 0.01, "trim", 1, font=BARLOW)).wear(-1.0).move(0, 0.07, 0.022),
                  flat(text("No. 13 - KEEP HANDS CLEAR", 0.105, 0.01, "red", 1, font=BARLOW)).wear(-1.0).move(0, -0.09, 0.022)).xf(aim((-1, 0, 0), (0, 0, 1), (-w / 2 - 0.05, 2.75, Z_ARM + 0.04))))
    return g


def knuckle():
    """The bearing it swings on."""
    z0, z1 = Z_ARM - 0.66, Z_ARM + 0.66
    g = [lathe([(0.0, z0 - 0.20), (0.34, z0 - 0.18), (0.44, z0 - 0.10), (0.46, z0), (0.80, z0), (0.86, z0 + 0.06), (0.86, z0 + 0.22), (0.72, z0 + 0.26), (0.72, z1 - 0.26), (0.86, z1 - 0.22), (0.86, z1 - 0.06), (0.80, z1), (0.44, z1)],
               20, "metal", caps=NO, ang=35, wear=0.9)]
    for i in range(8):
        a = TAU * (i + 0.5) / 8
        for z, d in ((z0, -1), (z1, 1)):
            g.append(place(bolt(0.085, 0.07), (0.63 * math.cos(a), 0.63 * math.sin(a), z), (0, 0, d)))
    for s in (-1, 1):  # gussets to the girder
        g.append(plate([(0.30, -0.56), (1.45, -GH / 2), (1.45, GH / 2), (0.30, 0.56)], 0.10, 0.02, mat="metal", wear=1.0).xf(T(s * (GW / 2 + 0.04) - 0.05, 0, Z_ARM), aim((1, 0, 0), (0, 0, 1))))
    # grease that has been put in for fifty years and has never stopped coming out
    rnd = random.Random(2)
    for i in range(7):
        a = TAU * (i + rnd.random() * 0.6) / 7
        g.append(ball(rnd.uniform(0.07, 0.13), 7, 4, "trim").scale(1.3, 1.3, 0.7).move(0.80 * math.cos(a), 0.80 * math.sin(a), z0 + 0.25 + rnd.uniform(-0.02, 0.05)))
    return g


def arm():
    return join(girder(), knuckle())


def post():
    """Polished where it slides, with a boot round its foot."""
    z = Z_ARM + 0.62
    bel = []
    for i in range(6):
        bel += [(0.50, z + i * 0.13), (0.62, z + i * 0.13 + 0.065)]
    return join(lathe([(0.40, z), (0.40, 5.0)], 16, "chrome", caps=NO, ang=180, wear=0.0), lathe(bel + [(0.44, z + 0.80)], 16, "rubber", caps=NO, ang=60, wear=0.2),
                lathe([(0.40, 3.3), (0.58, 3.34), (0.58, 5.0)], 16, "metal", caps=NO, ang=35, wear=0.7), hoop(0.58, 0.16, 0.06, 16, "rust", 0.8).move(0, 0, 3.55))


def slide():
    w, h = SW, SH_
    y0, y1 = SLEEVE - 0.9, ELBOW - 0.72
    b = 0.06
    pr = [(-w / 2 + b, -h / 2), (w / 2 - b, -h / 2), (w / 2, -h / 2 + b), (w / 2, h / 2 - b), (w / 2 - b, h / 2), (-w / 2 + b, h / 2), (-w / 2, h / 2 - b), (-w / 2, -h / 2 + b)]
    ys = np.linspace(y0, y1, 8)
    g = [sweep([(0, y, Z_ARM) for y in ys], pr, mat="metal", ang=40, wear=0.9)]
    # holes for the locking pin, painted numbers that count how far it is out
    for i, y in enumerate(np.arange(SLEEVE + 0.35, y1 - 0.2, 0.62)):
        for s in (-1, 1):
            g.append(lathe([(0.10, 0.006), (0, 0.006)], 9, "trim", caps=NO, wear=0).xf(aim((s, 0, 0), (0, 0, 1), (s * w / 2, y, Z_ARM))))
        g.append(quad(-w / 2 + 0.08, w / 2 - 0.08, y - 0.035, y + 0.035, Z_ARM + h / 2 + 0.006, "red" if i % 2 else "bone").wear(-1.0))
    # its rod, from the cylinder to the ear on the head
    x = GW / 2 + 0.34
    g.append(tube([(x, 1.6, Z_ARM + 0.08), (x, ELBOW - 1.05, Z_ARM + 0.08)], 0.10, 8, mat="chrome", caps=False, wear=0.0))
    g.append(box(0.50, 0.26, 0.34, 0.04, 1, "metal", at=(x - 0.16, ELBOW - 1.0, Z_ARM + 0.06), wear=0.9))
    # the head: two cheeks, and the blade is bolted under them
    p = [(0.80 * math.cos(a), ELBOW + 0.80 * math.sin(a)) for a in np.linspace(-0.25, PI + 0.25, 15)]
    o = p + [(-0.56, ELBOW - 1.25), (-0.40, ELBOW - 1.55), (0.40, ELBOW - 1.55), (0.56, ELBOW - 1.25)]
    g.append(plate(o, 0.20, 0.03, mat="metal", wear=1.0).move(0, 0, -0.06))
    g.append(plate([(x_ * 0.86, ELBOW + (y - ELBOW) * 0.90) for x_, y in o], 0.14, 0.03, mat="yellow", wear=1.0).move(0, 0, 0.14))
    for s in (-1, 1):  # ribs that hold it to the beam
        g.append(plate([(ELBOW - 1.9, 0.20), (ELBOW - 0.62, 0.27), (ELBOW - 1.0, Z_ARM + h / 2), (ELBOW - 1.9, Z_ARM + h / 2)], 0.09, 0.0, mat="metal", wear=1.0).xf(T(s * 0.30 - 0.045, 0, 0), aim((1, 0, 0), (0, 0, 1))))
    g.append(nut((0, ELBOW, 0.27), 0.40, 1))
    for i in range(6):
        a = TAU * i / 6 + 0.3
        g.append(place(hexbolt(0.085, 0.08), (0.62 * math.cos(a), ELBOW + 0.60 * math.sin(a), 0.27), (0, 0, 1)))
    return join(g)


# --------------------------------------------------------------------------
# dirt
# --------------------------------------------------------------------------
def mown(v, n):
    """Grass and mud packed on top of it and behind the wing, most of it near the bolt; scoured clean at the edge."""
    y = v[:, 1] - ELBOW
    big = noise3(v * (1.1, 0.5, 1.0), 31) * 0.6 + noise3(v * (3.0, 1.6, 3.0), 32) * 0.4
    a = np.array([chord(q)[0] for q in y])
    edge = smoothstep(0.55, 0.05, v[:, 0] - a)
    g = 0.16 + 0.55 * smoothstep(0.44, 0.72, big) + 0.20 * smoothstep(3.0, 0.0, y)
    return np.clip(g * (1.0 - 0.85 * edge), 0, 0.85)


def oily(v, n):
    big = noise3(v * (0.9, 0.7, 1.2), 41) * 0.6 + noise3(v * (2.6, 2.6, 2.6), 42) * 0.4
    near = smoothstep(2.0, 0.6, np.hypot(v[:, 0], v[:, 1]))
    return np.clip(0.04 + 0.36 * smoothstep(0.50, 0.80, big) + 0.22 * near, 0, 0.85)


def build(name="landlord_blades"):
    k.reset()
    rig = Rig(name, 36, 1.3)
    e = (0, ELBOW, 0)
    rig.part("post", post(), grime=lambda v, n: 0.35 * smoothstep(0.5, 0.8, noise3(v * (1.5, 1.5, 0.5), 7)))
    rig.part("arm", arm(), shade=("slide",), grime=oily)
    rig.part("slide", slide(), grime=oily)
    rig.part("blade", blade().move(*e), e, shade=("slide",), grime=mown)
    rig.part("sign", notice().move(*e), e)
    return rig.write(extra={
        "motion": {"slide": "position.z from 0 (out) to %.1f (drawn in)" % REACH, "blade": "turns about y round the bolt at the end of the slide: a child of it in the game",
                   "post": "the kingpin everything else swings round; stays as it is"},
        "hinge_to_elbow": ELBOW, "hinge_to_tip": TIP, "noise_detail": 0.30,
    })


if __name__ == "__main__":
    build()
