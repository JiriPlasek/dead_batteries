"""The gas bill: a household gas bottle with fins cut out of somebody's roof. It falls on its foot, where a doorbell is the fuse.

+Z is the nose, which is the foot it used to stand on; the valve, or what is left of it, points back and burns. So everything that is
written on it is the right way up while it comes down. 2.6 m from the bell to the end of the fins, 0.9 m thick, one node.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import NO, Rig, band, flat, noise3, stud  # noqa: E402

FONTS = os.path.join(k.ROOT, "game", "assets", "fonts")
ANTON = os.path.join(FONTS, "Anton-Regular.ttf")
BARLOW = os.path.join(FONTS, "BarlowCondensed-Bold.ttf")
WIDE = 0.45
# Dropped, kicked down the stairs, and used to hold a door: [angle, height, how wide, how deep]
DENTS = [(0.55, 0.52, 0.30, 0.075), (2.3, -0.20, 0.20, 0.050), (3.9, 0.40, 0.20, 0.050), (5.2, -0.59, 0.20, 0.045), (4.7, 0.74, 0.18, 0.050), (1.5, 0.05, 0.13, 0.026)]
SHELL = [(0.0, -1.00), (0.16, -0.99), (0.30, -0.935), (0.395, -0.845), (0.437, -0.74), (WIDE, -0.64), (WIDE, -0.53), (WIDE, -0.42), (WIDE, -0.31), (WIDE, -0.20), (WIDE, -0.10), (WIDE, 0.0), (WIDE, 0.10),
         (WIDE, 0.21), (WIDE, 0.32), (WIDE, 0.43), (WIDE, 0.55), (WIDE, 0.66), (WIDE, 0.75), (0.437, 0.86), (0.395, 0.965), (0.30, 1.055), (0.16, 1.105), (0.0, 1.11)]


def dent(v):
    """Pushes points of the shell in where something has hit it."""
    v = np.asarray(v, float).copy()
    r, a = np.hypot(v[:, 0], v[:, 1]), np.arctan2(v[:, 1], v[:, 0])
    for a0, z0, w, d in DENTS:
        da = (a - a0 + PI) % TAU - PI
        q = np.hypot(da * WIDE, (v[:, 2] - z0) * 0.9) / w
        r = r - d * np.clip(1.0 - q ** 2, 0, 1) ** 1.5 * np.clip(r / 0.3, 0, 1)
    return np.stack([r * np.cos(a), r * np.sin(a), v[:, 2]], 1)


def round_it(g, a0, z0, off=0.006, turn=180.0):
    """Lays something flat onto the shell, its middle at the angle a0 and the height z0. Upright is towards the tail."""
    g = g.xf(R("z", turn))

    def fn(v):
        r, a = WIDE + off + v[:, 2], a0 + v[:, 0] / WIDE
        s = dent(np.stack([WIDE * np.cos(a), WIDE * np.sin(a), z0 + v[:, 1]], 1))
        return s + np.stack([np.cos(a), np.sin(a), 0 * a], 1) * (r - WIDE)[:, None]

    out = g.warp(fn)
    out.n = [None] * len(out.f)
    return out


def sheet(x0, x1, y0, y1, mat, nx=6, ny=2):
    """Something flat that is going to be bent."""
    v = [(lerp(x0, x1, i / nx), lerp(y0, y1, j / ny), 0) for i in range(nx + 1) for j in range(ny + 1)]
    f = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]
    return Geo(v, f, mat, 40, 0.0)


def words(s, size, mat, font=BARLOW, res=1):
    g = flat(text(s, size, 0.01, mat, res, font=font))
    g.v[:, 2] = 0
    lo, hi = g.bounds()
    g.v[:, :2] -= ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    return g.wear(-1.0)


def shell():
    g = [lathe(SHELL, 36, "red", caps=NO, ang=70, wear=1.0).warp(dent)]
    # the seam where its two halves are welded together
    g.append(weld_bead([dent([[WIDE * math.cos(a), WIDE * math.sin(a), 0.015]])[0] for a in np.linspace(0, TAU, 48)], 0.013, 4, "red", 4, 2.6))
    for z, w in ((0.315, 0.035), (-0.315, 0.035)):
        g.append(lathe([(WIDE + 0.004, z - w / 2), (WIDE + 0.004, z + w / 2)], 36, "bone", caps=NO, ang=70, wear=-1.0).warp(dent))
    for i in range(3):
        a = TAU * i / 3 + 0.25
        w = words("GAS", 0.60, "bone", ANTON, 2)
        lo, hi = w.bounds()
        g.append(round_it(w, a, -0.005))
        for x in (0.155, 0.845):       # sprayed through a piece of cardboard: the letters have bridges
            x = lerp(lo[0], hi[0], x)
            g.append(round_it(sheet(x - 0.009, x + 0.009, lo[1] - 0.002, hi[1] + 0.002, "red", 1, 4), a, -0.005, 0.0072))
    # small print
    g.append(round_it(words("PAYABLE ON IMPACT", 0.098, "bone"), 0.25, 0.40))
    g.append(round_it(words("DO NOT DROP", 0.105, "bone"), 0.25 + TAU / 3, 0.40))
    g.append(round_it(words("THANK YOU FOR YOUR CUSTOM", 0.082, "bone"), 0.25 + TAU * 2 / 3, 0.40))
    # the bill itself, stuck on with tape
    a, z = 1.60, -0.59
    g.append(round_it(sheet(-0.155, 0.155, -0.112, 0.112, "paper", 5, 2), a, z, 0.008, 176))
    g.append(round_it(words("FINAL DEMAND", 0.066, "red").move(0, 0.055, 0), a, z, 0.012, 176))
    g.append(round_it(words("FLAT 13 - 1 BOTTLE", 0.040, "trim").move(0, -0.005, 0), a, z, 0.012, 176))
    g.append(round_it(words("DELIVERY INCLUDED", 0.040, "trim").move(0, -0.055, 0), a, z, 0.012, 176))
    for x in (-0.15, 0.15):
        g.append(round_it(sheet(x - 0.045, x + 0.045, 0.080, 0.118, "bone", 2, 1), a, z, 0.013, 176 + x * 60))
    return g


def nose():
    """The ring it used to stand on, and the bell."""
    z = 0.99
    g = [lathe([(0.325, z), (0.345, z), (0.345, 1.235), (0.365, 1.25), (0.362, 1.275), (0.322, 1.275), (0.322, 1.25), (0.325, 1.235), (0.325, z)], 30, "rust", caps=NO, ang=40, wear=1.0)]
    for i in range(3):  # holes for the rain to run out of
        a = TAU * i / 3 + 0.4
        g.append(place(lathe([(0.0, 0.002), (0.045, 0.002)][::-1], 10, "trim", caps=NO, wear=-1), (0.346 * math.cos(a), 0.346 * math.sin(a), 1.16), (math.cos(a), math.sin(a), 0)))
    # a bracket across it, screwed on by somebody who is paid by the piece
    g.append(box(0.66, 0.10, 0.022, 0.006, 1, "metal", at=(0, 0, 1.215), wear=1.0))
    for s in (-1, 1):
        g.append(place(hexbolt(0.026, 0.022), (s * 0.25, 0, 1.226), (0, 0, 1)))
    # DOORBELL
    g += [lathe([(0.145, 1.222), (0.145, 1.240), (0.125, 1.262), (0.070, 1.272), (0.062, 1.262)], 22, "brass", caps=NO, ang=40, wear=0.6),
          lathe([(0.060, 1.255), (0.058, 1.288), (0.038, 1.300), (0.0, 1.303)], 16, "white", caps=NO, ang=60, wear=0.2)]
    # its wire, all the way back to where the gas comes out
    a = 0.94
    pts = [(0.10, 0.02, 1.20), (0.20, 0.25, 1.23), (0.215, 0.295, 1.285), (0.232, 0.318, 1.20)]
    for z in (0.94, 0.70, 0.42, 0.14, -0.18, -0.44, -0.70, -0.86):
        q = a + 0.06 * math.sin(z * 7)
        r = float(np.interp(z, [p[1] for p in SHELL], [p[0] for p in SHELL]))
        p = dent([[r * math.cos(q), r * math.sin(q), z]])[0]
        pts.append(tuple(p + np.array((math.cos(q), math.sin(q), 0)) * 0.016))
    pts.append((0.16, 0.20, -1.03))
    g.append(cable(pts, 0.013, 5, 3))
    for z in (0.56, -0.06, -0.60):  # and tape over it
        g.append(round_it(sheet(-0.07, 0.07, -0.028, 0.028, "trim", 3, 1), a + 0.06 * math.sin(z * 7), z, 0.031))
    return g


def tail():
    """The collar round the valve, and a burner that was never meant for this."""
    g = []
    o, i_ = 0.245, 0.225
    for j in range(3):  # three sheets with gaps to put a hand through
        a0, w = TAU * j / 3 + 0.2, TAU / 3 * 0.70
        g.append(lathe([(o, -1.20), (o, -0.93), (i_, -0.93), (i_, -1.20)], 7, "red", closed=True, caps=NO, ang=40, arc=w, start=a0, wear=1.0))
    g.append(torus(0.235, 0.022, 26, 6, "red").move(0, 0, -1.205))
    g += [lathe([(0.0, -1.06), (0.062, -1.06), (0.062, -0.97), (0.0, -0.97)], 8, "brass", caps=NO, ang=35, wear=0.8),
          lathe([(0.066, -1.35), (0.150, -1.345), (0.158, -1.325), (0.118, -1.20), (0.072, -1.13), (0.058, -1.05)], 18, "copper", caps=NO, ang=40, wear=1.0),
          lathe([(0.0, -1.18), (0.085, -1.20), (0.143, -1.345)], 18, "light_front", caps=NO, ang=60, wear=-1.0)]
    g.append(rod((0.05, 0, -1.02), (0.16, 0.03, -1.02), 0.016, 6, "brass"))
    g.append(torus(0.045, 0.010, 10, 5, "red").xf(T(0.165, 0.03, -1.02), R("y", 90)))
    return g


def fin(j):
    """Corrugated tin, cut with something blunt. The waves run along, as they do on a roof; one of the four used to be a sign."""
    rnd = random.Random(40 + j)
    sign = j == 1
    step = 0.034
    rs = [0.40 + step * i for i in range(17)] + [0.965]
    cols, v = [], []
    for i, r in enumerate(rs):
        u = (r - rs[0]) / (rs[-1] - rs[0])
        top = lerp(-0.26, -0.92, u ** 0.85) + rnd.uniform(-0.012, 0.012)
        low = lerp(-1.20, -1.33, smoothstep(0.0, 0.5, u)) + 0.10 * smoothstep(0.75, 1.0, u) + rnd.uniform(-0.022, 0.022)
        w = 0.0 if sign else 0.021 * (1 if i % 2 else -1) * min(1.0, i / 2.0)
        for t in (0.0, 0.34, 0.67, 1.0):
            z = lerp(top, low, t)
            # bent over at the corner it has landed on once
            bend_ = (0.20, -0.05, 0.03, 0.12)[j] * smoothstep(0.66, 1.0, u) * smoothstep(-0.90, -1.33, z)
            v.append((max(r, 0.0), w + bend_, z))
    n = 4
    f = [(i * n + m, i * n + m + 1, (i + 1) * n + m + 1, (i + 1) * n + m) for i in range(len(rs) - 1) for m in range(n - 1)]
    mat = ("metal", "white", "metal", "plastic_green")[j]
    a = Geo(v, f, mat, 50 if sign else 75, 1.0)
    for q in range(len(a.f)):  # the sheet that was lying underneath, where the rain got in
        i, m = divmod(q, n - 1)
        if not sign and (i // 2 + j) % 5 == 3 and m == 2 - (j % 2):
            a.m[q] = "rust"
    back = a.copy()
    back.f = [q[::-1] for q in back.f]
    back.v = back.v - (0, 0.006, 0)
    g = [a, back]
    if sign:
        for s_ in (1, -1):
            w = words("LET", 0.36, "trim", ANTON).xf(R("z", 180)).xf(aim((0, s_, 0), (0, 0, 1), (0.715, 0.004 if s_ > 0 else -0.010, -0.99)))
            w.v[:, 1] += -0.05 * smoothstep(0.66, 1.0, (w.v[:, 0] - rs[0]) / (rs[-1] - rs[0])) * smoothstep(-0.90, -1.33, w.v[:, 2])
            g.append(w)
    for z in (-0.44, -0.74):  # angle it is riveted to
        r = float(np.interp(z, [p[1] for p in SHELL], [p[0] for p in SHELL]))
        g.append(box(0.15, 0.04, 0.05, 0, mat="metal", at=(r + 0.07, 0.036, z), wear=1.0))
        g.append(place(stud(0.018, 0.014), (r + 0.10, 0.056, z), (0, 1, 0)))
    return join(g).xf(R("z", 45 + 90 * j + (2.5, -3.0, 1.0, 4.0)[j]))


def straps():
    g = []
    for z, lean in ((-0.44, 1.2), (-0.74, -1.5)):
        r = float(np.interp(z, [p[1] for p in SHELL], [p[0] for p in SHELL])) + 0.004
        g.append(band(r, 0.055, 0.012, 36, "metal").move(0, 0, z).xf(R("x", lean * 0.4)))
        a = 2.92
        for s in (-0.035, 0.035):
            g.append(box(0.055, 0.012, 0.06, 0, mat="metal", at=(r + 0.030, s, z), wear=1.0).xf(R("z", math.degrees(a))))
        g.append(rod((r + 0.036, -0.06, z), (r + 0.036, 0.085, z), 0.012, 6, "metal").xf(R("z", math.degrees(a))))
    return g


def dirt(v, n):
    """Soot from the flame on the last third, mud on the foot, and what runs down a bottle that stands outside for years."""
    big = noise3(v * (4.0, 4.0, 2.2), 17) * 0.6 + noise3(v * (11.0, 11.0, 3.0), 18) * 0.4
    soot = smoothstep(-0.30, -1.15, v[:, 2])
    mud = smoothstep(0.80, 1.15, v[:, 2])
    fins = smoothstep(0.46, 0.60, np.hypot(v[:, 0], v[:, 1]))
    return np.clip(0.05 + 0.34 * smoothstep(0.50, 0.78, big) + (0.55 - 0.35 * fins) * soot * (0.45 + big) + 0.30 * mud, 0, 0.88)


def build(name="gas_bottle"):
    k.reset()
    rig = Rig(name, 40, 0.5)
    rig.part("bottle", join(shell(), nose(), tail(), straps(), [fin(j) for j in range(4)]), grime=dirt)
    return rig.write(extra={"motion": {"bottle": "flies along +y (up) and turns about it; burns at y = -1.35"}, "noise_detail": 1.0})


if __name__ == "__main__":
    build()
