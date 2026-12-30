"""Chatterteeth: the wind-up joke-shop toy, 1.4 m tall at car scale, a long time after the joke.

Origin on the ground. jaw_upper opens by turning about +X (positive in Godot), feet swing about X at the hip, key turns about X.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import NO, Rig, stud  # noqa: E402

HINGE = np.array((0.0, -0.470, 0.735))
HIP = np.array((0.235, -0.010, 0.285))
KEY = np.array((0.660, -0.215, 0.440))
HALF = [(0.455, -0.440), (0.500, -0.200), (0.485, 0.080), (0.395, 0.310), (0.220, 0.470), (0.0, 0.520)]
ARCH = catmull([(a, b, 0) for a, b in HALF] + [(-a, b, 0) for a, b in HALF[-2::-1]], 14)
SEG = np.linalg.norm(np.diff(ARCH, axis=0), axis=1)
LEN = np.r_[0, np.cumsum(SEG)]
TOTAL = LEN[-1]
WID = np.array([0.255, 0.185, 0.180, 0.185, 0.170, 0.205])  # molar ... central incisor
WID = np.r_[WID, WID[::-1]]
WID = WID * TOTAL / WID.sum()
EDGE = np.r_[0, np.cumsum(WID)]


def arch(s):
    """Point, tangent and outward direction at arc length s (starts at the right-hand back)."""
    p = np.array([np.interp(s, LEN, ARCH[:, i]) for i in range(3)])
    a = np.array([np.interp(min(s + 0.02, TOTAL), LEN, ARCH[:, i]) for i in range(3)])
    b = np.array([np.interp(max(s - 0.02, 0), LEN, ARCH[:, i]) for i in range(3)])
    t = unit(a - b)
    return p, t, np.array((t[1], -t[0], 0.0))


def crown(kind, w, h, chip=None, mat="bone"):
    """One tooth: x along the jaw, y outwards, z from the gum to the bite."""
    if kind == "molar":
        rows = [(-0.07, 0.80, 0.200, 0), (0.45 * h, 1.0, 0.255, 0), (0.84 * h, 0.97, 0.235, 0), (h, 0.78, 0.165, 0)]
    elif kind == "canine":
        rows = [(-0.07, 0.76, 0.180, 0), (0.42 * h, 0.98, 0.160, 0.004), (0.80 * h, 0.80, 0.115, 0.004), (1.10 * h, 0.16, 0.040, 0.0)]
    else:
        rows = [(-0.07, 0.76, 0.180, 0), (0.42 * h, 0.97, 0.135, 0.006), (0.85 * h, 0.98, 0.085, 0.004), (h, 0.90, 0.046, 0.0)]
    ring = np.array([(1, -.42), (1, .42), (.60, 1), (-.60, 1), (-1, .42), (-1, -.42), (-.60, -1), (.60, -1)])
    v = []
    for z, a, d, y in rows:
        v += [(x * a * w / 2, q * d / 2 + y, z) for x, q in ring]
    n, m = 8, len(rows)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    top = (m - 1) * n
    if kind == "molar":
        for j, dz in enumerate((0.012, 0.012, -0.012, -0.012) * 2):
            v[top + j] = (v[top + j][0], v[top + j][1], v[top + j][2] + dz)
        v.append((0, 0, h - 0.040))
        f += [(top + j, top + (j + 1) % n, len(v) - 1) for j in range(n)]
    else:
        f.append(tuple(top + j for j in range(n)))
    g = Geo(v, f, mat, 62.0, 0.7)
    if chip:
        side, x0, z0, slope = chip  # broken off above the line z = z0 + slope * distance from the chipped side
        d = side * (w / 2 * 1.0) - g.v[:, 0] * 1.0
        g.v[:, 2] = np.minimum(g.v[:, 2], h * z0 + slope * np.abs(d) + 0.010 * np.sin(g.v[:, 1] * 60) + x0)
    return g


KIND = ["molar", "pre", "pre", "canine", "incisor", "incisor", "incisor", "incisor", "canine", "pre", "pre", "molar"]


def teeth(up, rnd):
    """All teeth of one jaw."""
    g = []
    missing = {9} if up else {4}
    gold = 3 if up else -1
    chips = {6: (1, 0, 0.40, 0.75), 1: (-1, 0, 0.55, 0.35), 8: (1, 0.05, 0.62, 0.30)} if up else {6: (-1, 0, 0.30, 1.0), 7: (1, 0, 0.62, 0.45), 2: (1, 0, 0.42, 0.55)}
    for i, kind in enumerate(KIND):
        p, t, o = arch((EDGE[i] + EDGE[i + 1]) / 2)
        if i in missing:
            continue
        kd = "molar" if kind in ("molar", "pre") else kind
        h = {"molar": 0.178, "canine": 0.202, "incisor": 0.215}[kd] * (1.50 if up else 1.18) + rnd.uniform(-0.009, 0.009)
        w = WID[i] * (0.985 if kind != "pre" else 1.0)
        c = crown(kd, w, h, chips.get(i), "brass" if i == gold else "bone")
        c = c.xf(R("z", rnd.uniform(-5, 5)), R("x", rnd.uniform(-3, 3)), R("y", rnd.uniform(-3, 3)))
        if up:
            c = c.xf(S(1, 1, -1))
        M = np.eye(4)
        M[:3, 0], M[:3, 1] = -t, o
        M[:3, 3] = p + o * (0.018 if up else 0.0) + (0, 0, 1.060 if up else 0.522)
        g.append(c.xf(M))
    return g


def gum(up):
    """Horseshoe of gum with a scalloped edge and a swelling over every root."""
    per = 4
    s, at = [], []
    for i in range(12):
        for q in range(per):
            s.append(lerp(EDGE[i], EDGE[i + 1], q / per))
            at.append(q / per)
    s.append(TOTAL)
    at.append(0.0)
    if up:
        zg, prof = 1.006, [(-0.300, 0.190), (-0.180, 0.155), (-0.120, 0.080), (-0.092, 0.020), (0.098, 0.014), (0.124, 0.050), (0.132, 0.115), (0.122, 0.190), (0.080, 0.262),
                           (0.004, 0.318), (-0.110, 0.350), (-0.260, 0.360)]
    else:
        zg, prof = 0.575, [(-0.150, 0.330), (-0.140, 0.190), (-0.115, 0.080), (-0.090, 0.018), (0.090, 0.018), (0.122, 0.055), (0.134, 0.130), (0.126, 0.200), (0.090, 0.265),
                           (0.010, 0.302)]
    sg = 1 if up else -1
    v, f = [], []
    k_ = len(prof)
    for si, ai in zip(s, at):
        p, t, o = arch(si)
        rise = math.sin(PI * ai)
        tooth = min(int(np.searchsorted(EDGE, si + 1e-6)) - 1, 11)
        root = {"canine": 1.45, "incisor": 1.0, "pre": 0.85, "molar": 0.8}[KIND[tooth]]
        for j, (d, h) in enumerate(prof):
            near = max(0.0, 1 - h / 0.16)
            bump = (0.044 * rise * root - 0.012) * math.exp(-((h - 0.12) / 0.14) ** 2) * (1 if d > 0 else 0.3)
            dd = d + (bump if d > 0 else -bump)
            hh = h + 0.060 * rise * near
            q = p + o * (dd + (0.018 if up else 0))
            v.append((q[0], q[1], zg + sg * hh))
    n = len(s)
    for i in range(n - 1):
        for j in range(k_ - 1):
            q = (i * k_ + j, (i + 1) * k_ + j, (i + 1) * k_ + j + 1, i * k_ + j + 1)
            f.append(q)
    L = lambda j, i: i * k_ + j
    if up:  # roof of the mouth and top of the head: ladders across
        for j, rev in ((0, True), (k_ - 1, False)):
            for i in range(n // 2):
                a, b, c, d = L(j, i), L(j, i + 1), L(j, n - 2 - i), L(j, n - 1 - i)
                q = (a, b, c, d) if len({a, b, c, d}) == 4 else (a, b, d)
                f.append(q[::-1] if rev else q)
    back = [L(j, 0) for j in range(k_)] + [L(j, n - 1) for j in range(k_ - 1, -1, -1)]
    if up:
        f.append(tuple(back))
    else:
        f.append(tuple(L(j, 0) for j in range(k_)))
        f.append(tuple(L(j, n - 1) for j in range(k_))[::-1])
    g = Geo(v, f, "flesh", 180.0, 0.0)
    fn, _ = g.normals()
    # outside of the front must look forwards
    probe = (n // 2) * (k_ - 1) + (6 if up else 5)
    if fn[probe][1] < 0:
        g.f = [q[::-1] for q in g.f]
    for i in range(len(g.f)):
        if len(g.f[i]) > 6:
            g.a[i] = 30.0
    return g


def cog(r, n, t, mat="brass", hole=0.35):
    """Clock wheel in XY, centred on its thickness."""
    p = []
    for i in range(n):
        a = TAU * i / n
        for da, q in ((-0.30, 0.84), (-0.02, 1.0), (0.26, 1.0)):
            p.append((r * q * math.cos(a + da * TAU / n), r * q * math.sin(a + da * TAU / n)))
    return plate(p, t, 0, mat=mat, wear=0.4).move(z=-t / 2)


def works():
    """Clockwork behind the lower teeth."""
    X = R("y", 90)
    g = [plate(ccw([(a, b) for a, b in [(0.36, -0.42), (0.375, 0.05), (0.27, 0.26), (0.0, 0.36), (-0.27, 0.26), (-0.375, 0.05), (-0.36, -0.42)]]), 0.012, 0, mat="metal", wear=0.3)
         .move(z=0.262)]
    for sx in (1, -1):
        pl = plate(fillet([(-0.38, 0.27), (0.17, 0.27), (0.17, 0.47), (0.02, 0.60), (-0.26, 0.60), (-0.38, 0.50)], 0.03, 1, closed=True), 0.012, 0, mat="brass", wear=0.4)
        g.append(pl.xf(T(sx * 0.185 - 0.006, 0, 0), R("z", 90), R("x", 90)))
    for y, z, r, n, x in ((-0.215, 0.440, 0.165, 14, 0.10), (0.050, 0.440, 0.135, 12, -0.06), (0.050, 0.440, 0.085, 9, 0.085)):
        g.append(cog(r, n, 0.018).xf(T(x, y, z), X, R("z", 7)))
    for y, z, x0, x1 in ((-0.215, 0.440, -0.20, 0.52), (0.050, 0.440, -0.20, 0.20)):
        g.append(rod((x0, y, z), (x1, y, z), 0.014, 6, "metal"))
    # mainspring in its drum
    g.append(lathe([(0.0, -0.06), (0.120, -0.06), (0.120, 0.055), (0.108, 0.055), (0.104, 0.030), (0.0, 0.030)], 14, "metal", caps=NO, wear=0.5).xf(T(0.0, -0.215, 0.440), X))
    return g


def hinge(up):
    g = []
    for sx in (1, -1):
        x = sx * (0.592 if up else 0.606)
        if up:
            out = [(-0.060, -0.060), (0.045, -0.060), (0.110, 0.170), (0.105, 0.355), (-0.010, 0.355), (-0.060, 0.130)]
        else:
            out = [(-0.055, 0.060), (-0.060, -0.080), (-0.020, -0.235), (0.110, -0.235), (0.115, -0.120), (0.050, 0.060)]
        out = [(a + HINGE[1], b + HINGE[2]) for a, b in out]
        pl = plate(fillet(out, 0.025, 1, closed=True), 0.013, 0.003, mat="metal")
        g.append(pl.xf(T(x - 0.0065, 0, 0), R("z", 90), R("x", 90)))
        for dy, dz in (((0.070, 0.318), (0.022, 0.318)) if up else ((0.080, -0.200), (0.005, -0.150))):
            g.append(place(bolt(0.021), (x + sx * 0.0065, HINGE[1] + dy, HINGE[2] + dz), (sx, 0, 0)))
        if not up:
            g.append(place(join(lathe([(0.044, 0), (0.042, 0.012), (0.024, 0.014)], 10, "metal", caps=NO), lathe([(0.026, 0.012), (0.026, 0.030), (0.0, 0.034)], 6, "metal", caps=NO, ang=35)),
                           (x + sx * 0.0065, HINGE[1], HINGE[2]), (sx, 0, 0)))
    if not up:
        g.append(rod((-0.600, HINGE[1], HINGE[2]), (0.600, HINGE[1], HINGE[2]), 0.022, 8, "metal"))
        # return spring for the bite
        g.append(helix((-0.16, HINGE[1], HINGE[2]), (0.16, HINGE[1], HINGE[2]), 0.040, 0.010, 5.5, 7, 3, "metal"))
    return g


def foot(sx):
    """Pressed-steel boot on a crank, hip at HIP."""
    h = HIP * (sx, 1, 1)
    out = [(-0.105, -0.235), (0.105, -0.235), (0.130, -0.060), (0.170, 0.170), (0.150, 0.325), (0.070, 0.390), (-0.070, 0.390), (-0.150, 0.325), (-0.170, 0.170), (-0.130, -0.060)]
    out = np.array(out)
    secs = []
    for z, d in ((0.0, 0.012), (0.012, 0.0), (0.048, 0.0), (0.060, 0.010)):
        q = inset2(out, d)
        secs.append([(x, y, z) for x, y in q])
    sole = k.loft(secs, mat="metal", ang=50, wear=0.8)
    cap = []
    for z, d, y0 in ((0.060, 0.022, 0.0), (0.100, 0.034, 0.0), (0.140, 0.066, -0.010), (0.160, 0.105, -0.020)):
        q = inset2(out, d)
        cap.append([(x, lerp(y, max(y, 0.02), 1.0) + (y0 if y > 0.1 else 0), z * (1 if y > 0.02 else 0.55) + (0 if y > 0.02 else 0.027)) for x, y in q])
    toe = k.loft(cap, mat="metal", ang=70, wear=0.7)
    g = [sole, toe]
    for y in (-0.13, 0.12, 0.27):
        g.append(box(0.250 if y > 0 else 0.200, 0.045, 0.016, 0, mat="rubber", at=(0, y, 0.000)))
    g = [q.xf(T(h[0] + sx * 0.030, 0.045, 0.008), R("z", -7 * sx)) for q in g]
    # leg: folded strip with a pivot
    path = [(h[0] + sx * 0.012, h[1] + 0.030, 0.062), (h[0] + sx * 0.004, h[1] + 0.012, 0.160), (h[0], h[1], h[2] + 0.020)]
    g.append(sweep(path, [(-0.050, -0.011), (0.050, -0.011), (0.050, 0.011), (-0.050, 0.011)], up=(sx, 0, 0), mat="metal", wear=0.6))
    g.append(place(lathe([(0.040, -0.020), (0.040, 0.020)], 9, "metal", wear=0.5), h, (1, 0, 0)))
    g.append(place(bolt(0.022), h + (sx * 0.020, 0, 0), (sx, 0, 0)))
    for q in (-0.028, 0.028):
        g.append(place(stud(0.013), (h[0] + sx * 0.022, h[1] + 0.026 + q, 0.095), (sx, 0, 0.1)))
    return join(g)


def key():
    """Butterfly key on a square shaft, axis along X through KEY."""
    g = [lathe([(0.026, -0.080), (0.026, 0.075), (0.050, 0.080), (0.050, 0.100), (0.032, 0.108), (0.032, 0.150)], 8, "metal", caps=NO, wear=0.4)]
    loop = []
    for a in np.linspace(-150, 150, 11):
        t = math.radians(a)
        loop.append((0.118 + 0.092 * math.cos(t), 0.080 * math.sin(t) * 1.15, 0))
    for s in (1, -1):
        pts = [(s * 0.012, 0.0 - 0.030, 0)] + [(s * x, y, 0) for x, y, _ in loop] + [(s * 0.012, 0.030, 0)]
        w = tube([(x, 0, 0.205 + y) for x, y, _ in pts], 0.0200, 5, mat="metal", wear=0.3)
        g.append(w)
    g.append(box(0.075, 0.040, 0.130, 0, mat="metal", at=(0, 0, 0.200), wear=0.5))
    return join(g).xf(T(*KEY), R("y", 90), R("z", 28), S(1.12))


def sticker():
    """Price sticker on top."""
    g = [plate(circle(0.112, 14), 0.0030, 0, mat="yellow", wear=0.0)]
    t = text("99p", 0.125, 0.0016, "trim", 1, 0.004)
    t.w = [-1] * len(t.f)
    g.append(t.filter(lambda c, n: n[2] > 0.5).move(z=0.0024))
    return join(g)


def grime(p, n):
    """Tartar where the teeth meet the gums, and a tide mark on the lower jaw."""
    z = p[:, 2]
    g = 0.60 * np.maximum(smoothstep(0.075, 0.0, np.abs(z - 0.555)), smoothstep(0.075, 0.0, np.abs(z - 1.024)))
    return np.maximum(g, 0.25 * smoothstep(0.42, 0.28, z))


def main():
    k.reset()
    rnd = random.Random(12)
    rig = Rig("teeth", rays=48, reach=0.30)
    low = join(gum(False), teeth(False, rnd), works(), hinge(False))
    # key boss in the cheek
    low = join(low, place(lathe([(0.085, -0.07), (0.085, 0.006), (0.070, 0.018), (0.034, 0.020)], 12, "metal", caps=NO, wear=0.6), KEY - (0.055, 0, 0), (1, 0, 0)))
    for sx in (1, -1):  # hip brackets
        h = HIP * (sx, 1, 1)
        low = join(low, box(0.012, 0.130, 0.120, 0, mat="metal", at=(h[0] - sx * 0.030, h[1], h[2] - 0.010)), rod(h - (sx * 0.05, 0, 0), h + (sx * 0.02, 0, 0), 0.020, 8, "metal"))
    ug = gum(True)
    ref = Ref(ug)
    upj = [ug] + teeth(True, rnd) + hinge(True)
    p, n = ref.top(-0.13, 0.10)
    upj.append(sticker().xf(aim(n, (0.25, -1, 0), p + n * 0.004)))
    rig.part("body", low, grime=grime)
    rig.part("jaw_upper", join(upj), HINGE, grime=grime)
    rig.part("key", key(), KEY)
    rig.part("foot_l", foot(-1), HIP * (-1, 1, 1), shade=("body",), gain=0.8)
    rig.part("foot_r", foot(1), HIP, shade=("body",), gain=0.8)
    rig.empty("muzzle", (0, 0.62, 0.74))
    rig.write(extra={"motion": {"jaw_upper": "rotation.x from 0 (shut) to about 0.6 (wide open)", "key": "rotation.x", "foot_l": "rotation.x", "foot_r": "rotation.x"}})


main()
