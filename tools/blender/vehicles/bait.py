"""BAIT: an ordinary earthworm, ten metres long as the toy cars see it, on a rusty fish hook. One skinned mesh and one set of
pictures; the stump and the piece that are left of it when it is shot in two use the same pictures.

  .cache/venv/Scripts/python.exe tools/blender/vehicles/bait.py [--out=FOLDER] [--mesh-only]

No Blender in here: shape and paint come out of the same numbers, so every groove in the picture lies in a groove of the mesh.
Axes of the engine: x right, y up, -z in front. Angles round the body: 0 in front, growing towards +x.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fleshkit import (TAU, Skin, blur, bump, cells, face_normals, fbm, mix, noise, over, ridges, smooth, srgb, strip, write_glb)

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = next((os.path.abspath(a[6:]) for a in sys.argv if a.startswith("--out=")), os.path.join(ROOT, "game", "assets", "characters", "machines"))

# --- Measures -----------------------------------------------------------------------------------------------------------------

BONES = 12
LONG = 10.0
STEP = LONG / BONES
RIM = 9.10                             # Here the skin parts into the five lobes.
SADDLE = (4.40, 6.02)
AROUND = 25                            # Corners round the body, five for each lobe.
HINGE = (0.70, 9.20)                   # Radius and height the lobes turn round.
SECTOR = TAU / 5

BETA = math.radians(45)                # The hook goes through from behind on the left to the front on the right.
H = np.array([math.sin(BETA), 0.0, -math.cos(BETA)])
UP = np.array([0.0, 1.0, 0.0])
SIDE = np.array([math.cos(BETA), 0.0, math.sin(BETA)])
HOOK_BONE = 8
BEND = (7.72, 1.13)                    # Middle and radius of its bend.
WOUND = 7.04
WIRE = 0.085

rnd = np.random.default_rng(51)


def curve(keys):
    from scipy.interpolate import PchipInterpolator
    k = np.array(keys, float)
    f = PchipInterpolator(k[:, 0], k[:, 1])
    return lambda x: f(np.clip(x, k[0, 0], k[-1, 0]))


def grooves():
    """Where one ring ends and the next begins."""
    d = curve([(0, .31), (3, .30), (4.3, .29), (5.2, .27), (6.2, .275), (7.5, .255), (8.5, .215), (9.1, .18)])
    y = [0.0]
    r = np.random.default_rng(8)
    while y[-1] < RIM:
        y.append(y[-1] + float(d(y[-1])) * (1 + r.uniform(-0.34, 0.26)))
    y = np.array(y) * RIM / y[-1]
    for e in SADDLE:
        y[np.abs(y - e).argmin()] = e
    return y


GROOVES = grooves()
HOW_DEEP = np.random.default_rng(15).uniform(.50, 1.25, len(GROOVES))
_base = curve([(0, .945), (2, .935), (4.4, .955), (6.02, .93), (7, .90), (8.2, .835), (8.8, .81), (RIM, .795)])
# Outside of a shut lobe, from the rim to its tip: radius and height.
_dome = np.array([(.795, RIM), (.775, 9.30), (.715, 9.53), (.605, 9.74), (.445, 9.92), (.25, 10.05), (.08, 10.09)])


def _arc(p, n=400):
    from scipy.interpolate import CubicSpline
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    s = CubicSpline(d, p)(np.linspace(0, d[-1], n))
    return s, np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]


DOME, DOME_AT = _arc(_dome)
TIP = RIM + DOME_AT[-1]


def dome(q):
    """Radius, height and the direction outwards (radius, height) at a share q of the way up a lobe."""
    x = np.clip(np.asarray(q, float), 0, 1) * DOME_AT[-1]
    r, y = np.interp(x, DOME_AT, DOME[:, 0]), np.interp(x, DOME_AT, DOME[:, 1])
    t = np.gradient(DOME, DOME_AT, axis=0)
    tr, ty = np.interp(x, DOME_AT, t[:, 0]), np.interp(x, DOME_AT, t[:, 1])
    m = np.hypot(tr, ty)
    return r, y, ty / m, -tr / m


def saddle(s):
    return smooth(SADDLE[0] - .02, SADDLE[0] + .26, s) * (1 - smooth(SADDLE[1] - .22, SADDLE[1] + .02, s))


def body_radius(s):
    return _base(s) + 0.105 * saddle(s) + 0.022 * np.sin(np.asarray(s) * 1.9 + 0.6) * smooth(.4, 1.2, s) * (1 - smooth(8.0, 8.8, s))


def depth(s):
    """How deep the grooves are."""
    return curve([(0, .07), (4.0, .078), (6.2, .080), (8.0, .070), (RIM, .045)])(s) * (1 - 0.80 * saddle(s))


def phase(s):
    """Number of the ring, how far through it (0 to 1), and how long it is."""
    k = np.clip(np.searchsorted(GROOVES, s, side="right") - 1, 0, len(GROOVES) - 2)
    d = GROOVES[k + 1] - GROOVES[k]
    return k, np.clip((s - GROOVES[k]) / d, 0, 1), d


def swell(t):
    """Fattest near its lower end, where the next ring slides under it."""
    return 1 - np.abs(2 * np.clip(t, 0, 1) ** 0.74 - 1) ** 3.0


def radius(s):
    k, t, d = phase(s)
    return body_radius(s) - depth(s) * (1 - swell(t)) * mix(HOW_DEEP[k], HOW_DEEP[k + 1], t)


def axis_dir(a):
    a = np.asarray(a, float)
    return np.stack([np.sin(a), np.zeros_like(a), -np.cos(a)], -1)


def lumps(a, s):
    """What makes it uneven: some flesh here, less there, and rings that do not lie quite level. Added to radius and height."""
    p = axis_dir(a) * 0.9 + np.stack([np.zeros_like(a), s, np.zeros_like(a)], -1) * [0, 1, 0]
    end = smooth(0, .3, s) * (1 - smooth(RIM - .5, RIM, s))
    dr = 0.13 * (fbm(p, 0.9, 2, 21) - 0.5) - 0.018 * np.cos(2 * a)
    dy = 0.075 * np.sin(a + 5 * noise(np.stack([s * 0, s, s * 0], -1), 0.6, 4)) + 0.040 * np.sin(2 * a + 7 * noise(np.stack([s * 0, s, s * 0], -1), 0.9, 5))
    return dr * end, dy * end


def skin_point(a, s, lumpy=True):
    """A place on the outside of the body below the rim."""
    a, s = np.broadcast_arrays(np.asarray(a, float), np.asarray(s, float))
    dr, dy = lumps(a, s) if lumpy else (0.0, 0.0)
    return axis_dir(a) * (radius(s) + dr)[..., None] + UP * (s + dy)[..., None]


# --- Bones --------------------------------------------------------------------------------------------------------------------

def outward(a):
    """Axes of a lobe's bone: y up, z away from the mouth, so that turning it about x opens it."""
    z = axis_dir(a)
    return np.stack([np.cross(UP, z), UP, z], 1)


def hook_at(s, t):
    return H * s + UP * t


EYE = hook_at(-1.285, 8.715)
KNOT = EYE - SIDE * 0.15 - H * 0.02
WEIGHT = KNOT + np.array([-0.05, -1.42, 0.03])


def bones():
    out = [("b%d" % i, "b%d" % (i - 1) if i else None, np.array([0, i * STEP, 0]), np.eye(3)) for i in range(BONES)]
    for i in range(5):
        a = i * SECTOR
        out.append(("lobe_%d" % (i + 1), "b%d" % (BONES - 1), axis_dir(a) * HINGE[0] + UP * HINGE[1], outward(a)))
    out.append(("hook_line_1", "b%d" % HOOK_BONE, KNOT, np.eye(3)))
    out.append(("hook_line_2", "hook_line_1", mix(KNOT, WEIGHT, 0.5), np.eye(3)))
    out.append(("hook_line_3", "hook_line_2", WEIGHT, np.eye(3)))
    return out


LOBE = BONES                           # Number of the first lobe's bone.
LINE = BONES + 5


def spine(y):
    """Bones and weights of a place at that height: half and half at every joint, all of one in the middle between two."""
    y = np.asarray(y, float)
    x = np.clip(y / STEP - 0.5, 0, BONES - 1.0001)
    i = np.floor(x).astype(int)
    f = x - i
    f = mix(f, f * f * (3 - 2 * f), 0.5)
    return np.stack([i, np.minimum(i + 1, BONES - 1)], -1), np.stack([1 - f, f], -1)


def spine_and_lobe(y, lobe, k):
    j, w = spine(y)
    return np.concatenate([j, np.broadcast_to(LOBE + np.asarray(lobe), j.shape[:-1])[..., None]], -1), \
        np.concatenate([w * (1 - k)[..., None], k[..., None]], -1)


# --- Where things are in the picture ------------------------------------------------------------------------------------------

W, HI = 2048, 1024
PX = 160.0                             # Pixels to the metre along the body; round it 1024 all in all.
X0 = 6
BOX = {"inner": (1700, 4, 344, 480), "section": (1700, 494, 260, 260), "lead": (1970, 494, 74, 130), "grit": (1970, 634, 74, 120),
       "rust": (1700, 764, 344, 100), "tooth": (1700, 874, 160, 60), "gut": (1870, 874, 174, 60), "nylon": (1700, 944, 344, 76)}
INNER_LONG = 2.45                      # Metres from the tip of a lobe to the bottom of the gullet.


def uv_skin(a, s):
    return np.stack([(X0 + np.asarray(s, float) * PX) / W, 0.5 - np.asarray(a, float) / TAU], -1)


def uv_box(name, x, y):
    bx, by, bw, bh = BOX[name]
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    return np.stack([(bx + 2 + x * (bw - 4)) / W, (by + 2 + y * (bh - 4)) / HI], -1)


# --- Mesh ---------------------------------------------------------------------------------------------------------------------

def rows():
    """Stations of the rows of corners along the body."""
    out = []
    for k in range(len(GROOVES) - 1):
        a, d = GROOVES[k], GROOVES[k + 1] - GROOVES[k]
        mid = a + d / 2
        ts = (0, .5) if SADDLE[0] < mid < SADDLE[1] or k < 3 else (0, .13, .42, .80) if WOUND - .45 < mid < WOUND + .45 and d > .2 else (0, .5) if d < .215 else (0, .14, .72)
        out += [a + d * t for t in ts]
    return np.array(out + [RIM])


ROWS = rows()
ANGLES = -math.pi + np.arange(AROUND + 1) * TAU / AROUND


def tube(path, r, n=6, sides=None, twist=0.0):
    """Corners, normals, share of the way along and round, and triangles of a tube along a path."""
    P = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    x = np.cross(T[0], (0, 1, 0) if abs(T[0][1]) < 0.9 else (1, 0, 0))
    x /= np.linalg.norm(x)
    v, nn, uv = [], [], []
    at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    ang = np.arange(n + 1) * TAU / n
    for i in range(len(P)):
        x = x - T[i] * np.dot(x, T[i])
        x /= np.linalg.norm(x)
        y = np.cross(T[i], x)
        d = np.cos(ang + twist * at[i])[:, None] * x + np.sin(ang + twist * at[i])[:, None] * y
        e = d if sides is None else d * np.interp(np.abs(np.sin(ang)), (0, 1), sides)[:, None]
        v.append(P[i] + e * r[i])
        slope = np.gradient(r, at)[i] if len(P) > 1 else 0.0
        nn.append(d - T[i] * slope)
        uv.append(np.stack([np.full(n + 1, at[i] / at[-1]), np.arange(n + 1) / n], 1))
    f = [strip(np.arange(n + 1) + i * (n + 1), np.arange(n + 1) + (i + 1) * (n + 1), False)[:, ::-1] for i in range(len(P) - 1)]
    return np.concatenate(v), np.concatenate(nn), np.concatenate(uv), _outside(np.concatenate(v), np.concatenate(nn), np.concatenate(f))


def _outside(v, n, f):
    """Turns triangles round that look the other way than their corners do."""
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    bad = (fn * n[f].sum(1)).sum(1) < 0
    f = f.copy()
    f[bad] = f[bad][:, ::-1]
    return f


def lobe_out(p, q):
    """Outside of a lobe: p from side to side (-1 to 1), q from rim to tip. As radius, height, turn from the lobe's middle."""
    r, y, nr, ny = dome(q)
    p = np.abs(p)
    cleft = 0.17 * smooth(0.45, 1.0, p) ** 1.4 * smooth(0.0, 0.32, q)
    fat = 0.035 * (1 - p ** 2) * smooth(0.05, 0.4, q) * (1 - smooth(0.75, 1.0, q))
    r = r * (1 - cleft) + fat * nr
    return np.maximum(r, 0.02), y + fat * ny - 0.05 * smooth(0.5, 1, p) * smooth(0.7, 1.0, q)


def lobe_in(p, q):
    r, y, nr, ny = dome(q)
    p = np.abs(p)
    ro, yo = lobe_out(p, q)
    t = mix(0.185, 0.075, smooth(0.35, 1.0, q)) * (1 - 0.42 * p ** 3)
    return np.maximum(ro - t * nr, 0.012 + 0.10 * (1 - q)), yo - t * ny


def lobe_point(i, p, q, inside):
    r, y = (lobe_in if inside else lobe_out)(p, q)
    return axis_dir(i * SECTOR + np.asarray(p) * SECTOR / 2) * np.asarray(r)[..., None] + UP * np.asarray(y)[..., None]


def lobe_weight(q):
    return smooth(0.02, 0.36, q)


THROAT = np.array([(.585, 8.90), (.50, 8.62), (.42, 8.32), (.35, 8.02)])


def add_body(S):
    s, a = np.meshgrid(ROWS, ANGLES, indexing="ij")
    v = skin_point(a, s)
    n = AROUND + 1
    idx = np.arange(v[..., 0].size).reshape(s.shape)
    f = [strip(idx[i], idx[i + 1], False)[:, ::-1] for i in range(len(ROWS) - 1)]
    V = v.reshape(-1, 3)
    uv = uv_skin(a, s).reshape(-1, 2)
    j, w = spine(s.reshape(-1))
    # Lobes: outside, rounded edge, inside. The rows stand closer together where they bend.
    Q = np.array([0, .10, .24, .40, .56, .72, .87, 1.0])
    X = np.linspace(-1, 1, 6)
    parts = [(V, uv, j, w, np.concatenate(f))]
    for i in range(5):
        q, p = np.meshgrid(Q, X, indexing="ij")
        out, ins = lobe_point(i, p, q, False), lobe_point(i, p, q, True)
        # At the rim the outside is the last ring of the body.
        a_ = i * SECTOR + X * SECTOR / 2
        out[0] = skin_point(a_, np.full(6, RIM))
        ang = i * SECTOR + p * SECTOR / 2
        ang = np.where(i == 2, ang, np.where(i > 2, ang - TAU, ang))
        k = lobe_weight(q)
        jo, wo = spine_and_lobe(out[..., 1], i, k)
        ji, wi = spine_and_lobe(ins[..., 1], i, k)
        uo = uv_skin(ang, RIM + q * (TIP - RIM))
        ui = uv_box("inner", (p + 1) / 2, (1 - q) * (TIP - RIM) / INNER_LONG)
        m = q.size
        g = np.arange(m).reshape(q.shape)
        fo = np.concatenate([strip(g[r], g[r + 1], False)[:, ::-1] for r in range(len(Q) - 1)])
        fi = np.concatenate([strip(g[r], g[r + 1], False) for r in range(len(Q) - 1)]) + m
        # Edges: from the outside over a swollen lip to the inside.
        vv, uu, jj, ww, ff = [out.reshape(-1, 3), ins.reshape(-1, 3)], [uo.reshape(-1, 2), ui.reshape(-1, 2)], \
            [jo.reshape(-1, 3), ji.reshape(-1, 3)], [wo.reshape(-1, 3), wi.reshape(-1, 3)], [fo, fi]
        base = 2 * m
        border = [(r, 0) for r in range(len(Q))] + [(len(Q) - 1, c) for c in range(1, 6)] + [(r, 5) for r in range(len(Q) - 2, -1, -1)]
        r_, c_ = np.array(border).T
        o, e = out[r_, c_], ins[r_, c_]
        mid = (o + e) / 2 + (o - e) * 0.0
        push = axis_dir(np.full(len(r_), i * SECTOR)) * 0.0
        push = push + np.where((r_ == len(Q) - 1)[:, None], (UP * 0.035 - axis_dir(i * SECTOR) * 0.02), 0.0)
        mid = mid + push
        L = np.linspace(0, 1, len(border))
        for row, y0 in ((o, .0), (mid, .06), (e, .12)):
            vv.append(row)
            # The lip is painted with the wettest part of the inside.
            uu.append(uv_box("inner", mix(.03, .97, L), np.full(len(L), 0.03 + y0)))
            jj.append(jo[r_, c_])
            ww.append(wo[r_, c_])
        k1 = len(border)
        b = np.arange(k1)
        fe = np.concatenate([strip(b, b + k1, False), strip(b + k1, b + 2 * k1, False)]) + base
        ff.append(fe)
        V_ = np.concatenate(vv)
        F_ = np.concatenate(ff)
        # The lip looks away from the middle of the lobe.
        c = V_[:m].mean(0) * 0.5 + V_[m:2 * m].mean(0) * 0.5
        fc = V_[fe].mean(1)
        fn = np.cross(V_[fe[:, 1]] - V_[fe[:, 0]], V_[fe[:, 2]] - V_[fe[:, 0]])
        flip = (fn * (fc - c)).sum(1) < 0
        fe[flip] = fe[flip][:, ::-1]
        F_ = np.concatenate([fo, fi, fe])
        parts.append((V_, np.concatenate(uu), np.concatenate(jj), np.concatenate(ww), F_))
    # Gullet.
    th = [np.concatenate([lobe_point(i, X[:-1], np.zeros(5), True) for i in range(5)])]
    th[0] = np.concatenate([th[0], th[0][:1]])
    a_ = np.arange(26) * SECTOR / 5 - SECTOR / 2
    for r, y in THROAT:
        th.append(axis_dir(a_) * r * (1 + 0.05 * np.sin(5 * a_ + 9 * y))[:, None] + UP * y)
    th.append(np.repeat(np.array([[0, THROAT[-1][1] - .12, 0]]), 26, 0))
    V_ = np.concatenate(th)
    g = np.arange(len(V_)).reshape(-1, 26)
    F_ = np.concatenate([strip(g[r], g[r + 1], False)[:, ::-1] for r in range(len(th) - 1)])
    at = np.r_[TIP - RIM, TIP - RIM + np.cumsum([.23, .30, .32, .32, .30])]
    across = np.abs(((np.arange(26) / 5 + 0.0) % 2) - 1)
    across = np.where(np.arange(26) % 10 < 5, (np.arange(26) % 5) / 5.0, 1 - (np.arange(26) % 5) / 5.0)
    U_ = np.stack([uv_box("inner", across, np.full(26, min(x / INNER_LONG, 0.995))) for x in at]).reshape(-1, 2)
    j_, w_ = spine(V_[:, 1])
    parts.append((V_, U_, j_, w_, F_))
    # One set of normals over all of it, so that nothing shows where the parts meet.
    big = np.concatenate([p[0] for p in parts])
    off = np.cumsum([0] + [len(p[0]) for p in parts[:-1]])
    N = face_normals(big, np.concatenate([p[4] + o for p, o in zip(parts, off)]))
    for (v_, u_, jn, wn, fn), o, name in zip(parts, off, ["body"] + ["lobes"] * 5 + ["gullet"]):
        S.add(name, v_, N[o:o + len(v_)], u_, jn, wn, fn)


def add_teeth(S):
    """Small hooks that have grown into the flesh, all of them pointing down the throat."""
    r = np.random.default_rng(3)
    spots = []
    for i in range(5):
        for q, ps, size in ((.80, (-.38, .38), .27), (.62, (-.66, 0, .66), .33), (.43, (-.74, -.26, .26, .74), .30), (.22, (-.5, 0, .5), .25)):
            for p in ps:
                spots.append((i, p + r.uniform(-.07, .07), q + r.uniform(-.03, .03), size * r.uniform(.8, 1.2)))
    for i, p, q, size in spots:
        P = lobe_point(i, np.array(p), np.array(q), True)
        e = 0.02
        tq = lobe_point(i, np.array(p), np.array(q - e), True) - lobe_point(i, np.array(p), np.array(q + e), True)
        tp = lobe_point(i, np.array(p + e), np.array(q), True) - lobe_point(i, np.array(p - e), np.array(q), True)
        tq /= np.linalg.norm(tq)
        n = np.cross(tq, tp)
        n /= np.linalg.norm(n)
        if np.dot(n, -axis_dir(i * SECTOR)) + 0.4 * -n[1] < 0:
            n = -n
        side = np.cross(n, tq) * r.uniform(-.25, .25)
        path = [P - n * .035]
        for t in (.36, .70, 1.0):
            b = t * 1.50
            path.append(P + (n * math.sin(b) + (tq + side) * (1 - math.cos(b))) * size * .82)
        v, nn, uv, f = tube(np.array(path), np.array([.052, .041, .026, .002]) * (size / .30), 3)
        j, w = spine_and_lobe(np.array([P[1]]), i, lobe_weight(np.array([q])))
        S.add("teeth", v, nn, uv_box("tooth", uv[:, 0], uv[:, 1]), j, w, f)
    # Over every cleft: from the edge of one lobe across to the next.
    for i in range(5):
        for sg, q in ((1, .34), (-1, .50), (1, .66), (-1, .80)):
            q += r.uniform(-.03, .03)
            P = lobe_point(i, np.array(sg * .90), np.array(q), False)
            _, _, nr, ny = dome(q)
            a = i * SECTOR + sg * .9 * SECTOR / 2
            n = axis_dir(a) * nr + UP * ny
            e = np.array([math.cos(a), 0, math.sin(a)]) * sg
            size = r.uniform(.24, .32) * (1.1 - .55 * q)
            path = np.array([P - n * .03 - e * .02, P + (n * .34 + e * .22) * size, P + (n * .42 + e * .72) * size, P + (n * .02 + e * 1.12) * size])
            v, nn, uv, f = tube(path, np.array([.044, .038, .025, .002]) * (size / .26), 3)
            j, w = spine_and_lobe(np.array([P[1]]), i, lobe_weight(np.array([q])))
            S.add("teeth", v, nn, uv_box("tooth", uv[:, 0], uv[:, 1]), j, w, f)
    for k in range(7):
        a = k * TAU / 7 + r.uniform(-.2, .2)
        y = r.choice([8.78, 8.52])
        rad = np.interp(-y, -THROAT[:, 1], THROAT[:, 0])
        P = axis_dir(a) * rad + UP * y
        n = -axis_dir(a)
        size = r.uniform(.16, .22)
        path = [P - n * .03] + [P + (n * math.sin(2 * t) - UP * (1 - math.cos(2 * t))) * size * .62 for t in (.30, .62, .9)]
        v, nn, uv, f = tube(np.array(path), np.array([.042, .034, .022, .002]), 3)
        j, w = spine(np.array([y]))
        S.add("teeth", v, nn, uv_box("tooth", uv[:, 0], uv[:, 1]), j, w, f)


def arc_at(deg):
    p = math.radians(deg)
    return hook_at(BEND[1] * math.sin(p), BEND[0] - BEND[1] * math.cos(p))


def hook_paths():
    """The two parts of the hook one can see: up to the eye, and out to the point."""
    shank = [arc_at(d) for d in (-40, -48, -56, -64, -73, -82)]
    p = math.radians(-82)
    way = hook_at(-math.cos(p), 0) - UP * math.sin(p)
    shank += [shank[-1] + way * t for t in (.35, .72, 1.02)]
    front = [arc_at(d) for d in (40, 48, 56)]
    p = math.radians(56)
    d0 = H * math.cos(p) + UP * math.sin(p)
    d1 = np.array([0.03, 0.70, -0.72])
    at = front[-1]
    lens, turn = (.16, .19, .20, .22, .17, .17), (.25, .5, .75, .95, 1, 1)
    for step, t in zip(lens, turn):
        d = mix(d0, d1, t)
        at = at + d / np.linalg.norm(d) * step
        front.append(at)
    return np.array(shank), np.array(front)


SHANK, FRONT = hook_paths()
POINT = FRONT[-1]


def add_hook(S):
    one = np.array([[HOOK_BONE]])
    v, n, uv, f = tube(SHANK, WIRE, 7)
    S.add("hook", v, n, uv_box("rust", mix(.0, .58, uv[:, 0]), uv[:, 1]), one, [[1.0]], f)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(FRONT[::-1], axis=0), axis=1))][::-1]
    r = np.interp(d, (0, .16, .34, .56, .80), (.0025, .034, .058, .074, WIRE))
    v, n, uv, f = tube(FRONT, r, 7)
    S.add("hook", v, n, uv_box("rust", mix(1.0, .60, uv[:, 0]), uv[:, 1]), one, [[1.0]], f)
    # The barb: a sliver lifted off the wire, pointing back the way the hook came.
    way = FRONT[-1] - FRONT[-3]
    way /= np.linalg.norm(way)
    away = -H * .75 - SIDE + UP * .1
    away -= way * np.dot(away, way)
    away /= np.linalg.norm(away)
    foot = FRONT[-1] - way * .25 + away * .015
    tip = FRONT[-1] - way * .66 + away * .25
    v, n, uv, f = tube(np.array([foot, mix(foot, tip, .45) + away * .02, tip]), (.046, .042, .002), 5, sides=(1.0, .7))
    S.add("hook", v, n, uv_box("rust", mix(.98, .86, uv[:, 0]), uv[:, 1]), one, [[1.0]], f)
    # The eye. It is seen from the front, where the worm is seen from.
    a = np.linspace(-math.pi / 2 - .1, 1.5 * math.pi - .35, 13)
    ring = EYE + np.cos(a)[:, None] * SIDE * .150 + np.sin(a)[:, None] * UP * .150
    v, n, uv, f = tube(ring, np.r_[np.full(11, .062), .056, .045], 6)
    S.add("hook", v, n, uv_box("rust", mix(.0, .22, uv[:, 0]), uv[:, 1]), one, [[1.0]], f)


def add_wounds(S):
    """Swollen lips where the wire goes in and comes out again."""
    for i, a0 in enumerate((BETA, BETA - math.pi)):
        n = axis_dir(a0)
        c = skin_point(np.array(a0), np.array(WOUND))
        R = float(np.linalg.norm(c[[0, 2]]))
        k = 13
        ang = np.arange(k) * TAU / k
        # Flaps: some of it swollen thick, some torn away.
        w = noise(np.stack([np.cos(ang) * 1.1, np.sin(ang) * 1.1, ang * 0 + 3.7 * i], -1), 1.6, 12)
        w = (w - w.min()) / (w.max() - w.min())
        v2 = noise(np.stack([np.cos(ang) * 1.7, np.sin(ang) * 1.7, ang * 0 + 9.1 * i], -1), 1.9, 13)
        rr = np.stack([.47 + .10 * w, .33 + .08 * w, .205 + .07 * v2, .125 + .04 * v2, np.full(k, .080)])
        lift = np.stack([np.full(k, -.045), .030 + .035 * w, .050 + .085 * w, .015 + .06 * w, np.full(k, -.12)])
        x, y = np.cos(ang) * rr, np.sin(ang) * rr * 1.2 + np.array([-.05, -.02, .02, .03, .02])[:, None]
        a = a0 + x / R
        flat = axis_dir(a) * R + UP * (WOUND + y)[..., None]
        base = mix(flat, skin_point(a, WOUND + y), np.array([1, .8, .4, .1, 0])[:, None, None])
        v = (base + n * lift[..., None]).reshape(-1, 3)
        g = np.arange(5 * k).reshape(5, k)
        f = np.concatenate([strip(g[i_], g[i_ + 1]) for i_ in range(4)])
        nn = face_normals(v, f)
        if (nn * (v - (c - n * .3))).sum() < 0:
            f, nn = f[:, ::-1], -nn
        S.add("wounds", v, nn, uv_skin(a, WOUND + y).reshape(-1, 2), [[HOOK_BONE]], [[1.0]], f)


def add_line(S):
    r = np.random.default_rng(5)
    j = np.array([[LINE, LINE + 1, LINE + 2]])

    def line_w(p):
        t = np.clip((KNOT[1] - p[:, 1]) / (KNOT[1] - WEIGHT[1]), 0, 1.0)
        a = 1 - smooth(.25, .75, t)
        c = smooth(.86, .97, t)
        return np.stack([a, (1 - a) * (1 - c), c], 1)

    t = np.linspace(0, 1, 9)
    path = mix(KNOT[None], WEIGHT[None], t[:, None])
    path = path + np.stack([np.sin(t * 7.0) * .035, 0 * t, np.sin(t * 5 + 1) * .035], 1) * np.sin(t * math.pi)[:, None]
    v, n, uv, f = tube(path, .026, 5)
    S.add("line", v, n, uv_box("nylon", uv[:, 0], uv[:, 1]), j, line_w(v), f)
    # The knot: a few turns round the wire of the eye, pulled tight.
    turns = np.linspace(0, 1, 15)
    a = turns * TAU * 2.6
    c = EYE - SIDE * .150
    knot = c + np.cos(a)[:, None] * SIDE * .088 + np.sin(a)[:, None] * H * .088 + UP * ((turns - .5) * .17)[:, None]
    v, n, uv, f = tube(knot, .030, 4)
    S.add("line", v, n, uv_box("nylon", uv[:, 0], uv[:, 1]), [[HOOK_BONE]], [[1.0]], f)

    def fray(at, way, bone, k, size):
        for i in range(k):
            d = np.asarray(way, float) + r.normal(size=3) * .42
            d /= np.linalg.norm(d)
            c2 = d + r.normal(size=3) * .5
            p = np.array([at, at + d * size * .5, at + d * size * .5 + c2 / np.linalg.norm(c2) * size * r.uniform(.35, .6)])
            v, n, uv, f = tube(p, (.012, .009, .002), 3)
            S.add("line", v, n, uv_box("nylon", mix(.2, .8, uv[:, 0]), uv[:, 1] * .4), [[bone]], [[1.0]], f)

    stub = np.array([knot[-1], knot[-1] + UP * .10 - SIDE * .10, knot[-1] + UP * .17 - SIDE * .24])
    v, n, uv, f = tube(stub, .024, 4)
    S.add("line", v, n, uv_box("nylon", uv[:, 0] * .3, uv[:, 1]), [[HOOK_BONE]], [[1.0]], f)
    fray(stub[-1], (-SIDE + UP * .3), HOOK_BONE, 4, .26)
    # The weight: a drop of lead, squeezed flat on the line with pliers at its upper end.
    y = np.array([.300, .285, .190, .110, .000, -.110, -.200, -.265, -.285])
    rr = np.array([.030, .062, .070, .092, .158, .188, .160, .085, .020])
    flat = np.array([1.0, 1.45, 1.55, 1.30, 1.06, 1.0, 1.0, 1.0, 1.0])
    k = 9
    ang = np.arange(k + 1) * TAU / k
    v = np.stack([WEIGHT + np.stack([np.cos(ang) * q * m, np.full(k + 1, h), np.sin(ang) * q * (2 - m)], 1) for h, q, m in zip(y, rr, flat)])
    g = np.arange(v[..., 0].size).reshape(v.shape[:2])
    f = np.concatenate([strip(g[i], g[i + 1], False) for i in range(len(y) - 1)])
    V = v.reshape(-1, 3)
    n = face_normals(V, f)
    if (n * (V - WEIGHT)).sum() < 0:
        n, f = -n, f[:, ::-1]
    u = np.stack([np.tile(np.arange(k + 1) / k, len(y)), np.repeat(np.linspace(0, 1, len(y)), k + 1)], 1)
    S.add("weight", V, n, uv_box("lead", u[:, 0], u[:, 1]), [[LINE + 2]], [[1.0]], f)
    tail = np.array([WEIGHT - UP * .26, WEIGHT - UP * .38 + SIDE * .02, WEIGHT - UP * .50 - SIDE * .015])
    v, n, uv, f = tube(tail, .024, 4)
    S.add("line", v, n, uv_box("nylon", uv[:, 0] * .3, uv[:, 1]), [[LINE + 2]], [[1.0]], f)
    fray(tail[-1], -UP, LINE + 2, 5, .30)


def stone(r, size):
    """A pebble: eight sides, no two alike."""
    p = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
    p *= r.uniform(.6, 1.15, (6, 1)) * np.array([1.0, .8, .65]) * size
    f = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)])
    q, _ = np.linalg.qr(r.normal(size=(3, 3)))
    p = p @ (q * np.sign(np.linalg.det(q)))
    v = p[f].reshape(-1, 3)
    n = np.repeat(np.cross(v[1::3] - v[0::3], v[2::3] - v[0::3]), 3, 0)
    soft = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12) * .55 + soft * .45
    return v, n, np.arange(24).reshape(-1, 3)


def add_grit(S):
    r = np.random.default_rng(31)
    for k in range(14):
        s = float(r.choice([r.uniform(.3, 3.2), r.uniform(.3, 3.2), r.uniform(3.2, 8.6)]))
        if SADDLE[0] - .1 < s < SADDLE[1] + .1 or abs(s - WOUND) < .4:
            s = r.uniform(.4, 4.0)
        g = GROOVES[np.abs(GROOVES - s).argmin()]
        s = g + r.uniform(-.03, .03)
        a = r.uniform(-math.pi, math.pi)
        size = r.uniform(.035, .085)
        v, n, f = stone(r, size)
        c = skin_point(np.array(a), np.array(max(s, .1)))
        u = r.uniform(0, .5, 2)
        uv = uv_box("grit", u[0] + (v[:, 0] / size * .5 + .5) * .45, u[1] + (v[:, 1] / size * .5 + .5) * .45)
        j, w = spine(np.array([c[1]]))
        S.add("grit", v + c + axis_dir(a) * size * .25, n, uv, j, w, f)


# --- Paint --------------------------------------------------------------------------------------------------------------------

def wrap(a):
    return (a + math.pi) % TAU - math.pi


class Paint:
    """Colour, height in metres, roughness, metal and openness of a patch."""

    def __init__(self, c, rough=.3):
        self.c = c.astype(np.float32)
        n = c.shape[:2]
        self.h = np.zeros(n, np.float32)
        self.r = np.full(n, rough, np.float32)
        self.m = np.zeros(n, np.float32)
        self.o = np.ones(n, np.float32)

    def put(self, a, colour=None, rough=None, h=None, metal=None, open_=None):
        a = np.clip(a, 0, 1).astype(np.float32)
        if colour is not None:
            over(self.c, colour if not isinstance(colour, str) else srgb(colour), a)
        for k, x in (("r", rough), ("m", metal), ("o", open_)):
            if x is not None:
                setattr(self, k, mix(getattr(self, k), x, a).astype(np.float32))
        if h is not None:
            self.h += (a * h).astype(np.float32)


def paint_skin():
    cols = int(math.ceil(TIP * PX)) + 2 * X0
    s = (np.arange(cols) + .5 - X0) / PX
    a = (0.5 - (np.arange(HI) + .5) / HI) * TAU
    A, S = np.meshgrid(a, s, indexing="ij")
    A, S = A.astype(np.float32), S.astype(np.float32)
    on = S < RIM                                                    # The rest is the outside of the lobes.
    q = np.clip((S - RIM) / (TIP - RIM), 0, 1)
    rd, yd, _, _ = dome(q)
    R = np.where(on, body_radius(np.clip(S, 0, RIM)), rd).astype(np.float32)
    Y = np.where(on, S, yd).astype(np.float32)
    P = np.stack([np.sin(A) * R, Y, -np.cos(A) * R], -1).astype(np.float32)
    k, t, d = phase(np.clip(S, 0, RIM - 1e-4))
    edge = np.where(on, np.minimum(t, 1 - t) * d, .12).astype(np.float32)          # Metres to the nearest groove.
    sad = np.where(on, saddle(S), 0).astype(np.float32)
    back = smooth(-.45, .85, -np.cos(A)).astype(np.float32)
    head = smooth(6.1, 9.2, S).astype(np.float32)
    big, mid_, fine = fbm(P, 1.1, 3, 1), fbm(P, 3.4, 3, 2), fbm(P, 15, 2, 3)
    per = np.random.default_rng(9).random(len(GROOVES) + 2).astype(np.float32)[np.minimum(k, len(GROOVES))]

    # Flesh: pink and pale at the belly, brown and purple along the back, darker towards the head.
    c = mix(srgb("8a6353"), srgb("6a4238"), smooth(0, .55, back)[..., None])
    c = mix(c, srgb("3d2622"), smooth(.35, 1, back)[..., None])
    c = mix(c, srgb("271816"), (head * mix(.45, .80, back))[..., None])
    L = Paint(c, .30)
    L.c *= ((.80 + .40 * big) * (.93 + .14 * per) * (.88 + .24 * fine))[..., None]
    L.put(smooth(.52, .74, mid_) * .34, "553038")
    L.put(smooth(.55, .78, fbm(P, 2.3, 3, 14)) * .26 * (1 - head), "a37b5a")
    L.put(smooth(.58, .75, fbm(P, 5.5, 2, 17)) * .26, "6b2c26")

    # The pale swollen saddle, full of glands.
    one, two, who = cells(P, 17, 3)
    tone = mix(srgb("aa7c64"), srgb("8a5645"), smooth(.3, .75, fbm(P, 1.7, 3, 23))[..., None])
    tone = mix(tone, srgb("6e4036"), (smooth(.5, 1, back) * .75)[..., None])
    tone = mix(tone, srgb("bd9a70"), (smooth(.55, .8, fbm(P, 4.0, 2, 24)) * .5)[..., None])
    L.put(sad * .92, tone * (.88 + .24 * fine[..., None]))
    ends = np.maximum(np.exp(-((S - SADDLE[0] - .10) / .13) ** 2), np.exp(-((S - SADDLE[1] + .10) / .13) ** 2))
    L.put(on * ends * smooth(.25, .65, mid_) * .75, "7c3a32", h=.004)
    L.put(sad * smooth(.30, .10, one) * .45, "64302a", h=-.0035)
    L.put(sad * smooth(.0, .16, two - one) * .35, h=.0025)

    # Rings: stretched pale skin on both sides of a dark wet line.
    ring = on * (1 - .78 * sad)
    L.put(ring * smooth(.085, .035, edge) * mix(.40, .16, back) * (1 - .6 * head), "a87966")
    L.put(ring * smooth(.034, .008, edge) * .92, "1c0a09", rough=.62)
    L.o *= mix(1.0, .12 + .88 * smooth(.0, .080, edge), ring)
    # Pigment gathers on the crest of every ring.
    L.put(on * (1 - sad) * smooth(.30, .70, swell(t)) * mix(.10, .30, back) * (.5 + fine), "3c1d1c")

    # Fine creases round the body, coarser ones at the neck.
    creases = fbm(P * [1, 1, 1], (5, 46, 5), 2, 31) - .5
    L.h += (creases * .012 * (1 - .5 * sad)).astype(np.float32)
    L.c *= (1 + creases * .35)[..., None]
    L.h += ((fbm(P, 9, 3, 33) - .5) * .040).astype(np.float32)
    second = np.sin((t * 3 + .35 * (noise(P, 1.7, 34) - .5)) * TAU) * smooth(.12, .25, t) * smooth(.95, .8, t)
    second *= smooth(.35, .60, noise(P, (1.6, 5, 1.6), 35)) * on * (1 - .4 * sad)
    L.h += (second * .010).astype(np.float32)
    L.c *= (1 + .10 * second)[..., None]

    # Vessels shine through: one along the back, a thinner one along the belly, arches between them, and threads everywhere.
    way = (noise(np.stack([S * 0, S, S * 0], -1), 1.3, 41) - .5) * .22
    vessel = np.abs(wrap(A - math.pi) * R + way)
    pulse = .036 + .026 * swell(t)
    L.put(np.exp(-(vessel / (pulse * 2.6)) ** 2) * .40 * (1 - .4 * sad), "6d1a1f")
    L.put(np.exp(-(vessel / pulse) ** 2) * .78 * (1 - .5 * sad), "2b0a10", h=.007)
    way = (noise(np.stack([S * 0, S, S * 0], -1), 1.1, 43) - .5) * .30
    L.put(np.exp(-((wrap(A) * R + way) / .036) ** 2) * .50, "6a2230", h=.004)
    arch = np.abs((t - .36) * d + (noise(P, 2.1, 45) - .5) * .16)
    L.put(on * np.exp(-(arch / .014) ** 2) * smooth(.40, .62, noise(P, 1.4, 46)) * .52 * (1 - .35 * sad), "5f1822", h=.003)
    net = ridges(P, 2.3, 3, 47)
    L.put(smooth(.885, .955, net) * mix(.50, .22, back) * (1 - .5 * head), "5d3350", h=.003)
    net = ridges(P, 5.2, 2, 49)
    L.put(smooth(.90, .965, net) * (.18 + .42 * sad), "7c2a36", h=.002)

    # Bristles, four pairs to a ring, each in a little cushion.
    row = (t - .5) * d
    for a0 in (.42, .57, 1.78, 1.94):
        for sg in (-1, 1):
            x = wrap(A - sg * a0 - .05 * (per - .5)) * R
            there = np.random.default_rng(int(a0 * 100) + sg).random(len(GROOVES) + 2).astype(np.float32)[np.minimum(k, len(GROOVES))]
            w = on * (1 - .8 * sad) * smooth(.8, 1.4, S) * (1 - smooth(8.5, 9.0, S)) * (there > .22)
            L.put(w * np.exp(-((x / .032) ** 2 + (row / .036) ** 2)) * .50, "9c6f5e", h=.012)
            L.put(w * smooth(1.15, .6, np.hypot(x / .0085, (row + .012) / (.018 + .018 * there))) * .85, "1d100c", rough=.45, h=.006)

    # Sores that will not heal.
    r = np.random.default_rng(77)
    sores = [(2.5, 7.75, .15), (.0, 6.42, .13), (-1.30, 6.58, .24), (-1.02, 6.30, .11), (1.72, 6.70, .10), (-.62, 8.12, .17), (-2.4, 3.6, .25),
             (-2.12, 3.42, .10), (.9, 3.1, .20), (-.4, 2.25, .12), (2.2, 1.7, .17), (-.72, 5.22, .13), (2.9, 5.3, .16)]
    warp = fbm(P, 7, 3, 61) - .5
    for a0, s0, size in sores:
        x, y = wrap(A - a0) * R, S - s0
        e = np.sqrt((x * (1 + .5 * math.sin(s0 * 9))) ** 2 + y * y) / size * (1 + 1.9 * warp)
        near = e < 3
        if not near.any():
            continue
        L.put(smooth(2.3, .9, e) * .42, "9a2f2b")
        L.put(smooth(1.45, 1.05, e) * smooth(.72, .98, e) * (.35 + .5 * mid_), "a85f4f", h=.022)
        inside = smooth(.98, .80, e)
        L.put(inside * .95, mix(srgb("5e0f0e"), srgb("8f1d18"), noise(P, 26, 63)[..., None]), rough=.14, h=-.028)
        L.put(inside * smooth(.50, .70, fbm(P, 13, 3, 64)) * .60, "9c8250", rough=.24, h=.010)
        L.put(inside * smooth(.75, .15, e + .5 * warp) * .75, "240506")

    # Where the hook goes through.
    for i, a0 in enumerate((BETA, BETA - math.pi)):
        x, y = wrap(A - a0) * R, S - WOUND
        e = np.sqrt(x * x + (y / 1.25) ** 2) * (1 + .75 * warp)
        L.put(smooth(1.05, .35, e) * (.35 + .5 * smooth(.35, .65, mid_)) * .85, "4a2039")
        L.put(smooth(.95, .60, e) * smooth(.45, .60, e) * smooth(.45, .65, fbm(P, 3, 2, 71)) * .45, "7d7340")
        L.put(smooth(.44, .27, e) * .80, "8c2b2c", rough=.18, h=.016)
        L.put(smooth(.26, .19, e) * .95, mix(srgb("a83a30"), srgb("6b1212"), smooth(.35, .65, noise(P, 22, 72))[..., None]), rough=.12, h=-.02)
        L.put(smooth(.17, .11, e) * .97, "170304", rough=.12, open_=.25)
        # Blood: old and black round the hole and below it, running down in threads that dried on the way.
        pool = np.sqrt((x * 1.15) ** 2 + (np.where(y < 0, y * .52, y * 1.3)) ** 2) + .50 * (fbm(P, 5, 3, 73 + i) - .5)
        L.put(smooth(.40, .30, pool) * smooth(.10, .20, e) * .90, mix(srgb("2a0506"), srgb("4d0a0a"), noise(P, 13, 74)[..., None]), rough=.17, h=.010)
        L.put(smooth(.62, .34, pool) * smooth(.40, .62, fbm(P, 8, 3, 79)) * .80, "3a0808", rough=.2, h=.005)
        for m in range(8):
            x0, long, wide = r.normal() * .19, r.uniform(.35, 1.2) * (1.7 if m < 2 else .8), r.uniform(.018, .045)
            y0 = -r.uniform(.12, .45)
            path = x0 + (noise(np.stack([S * 0 + m, S, S * 0 + i], -1), 1.6, 75) - .5) * .15 * np.clip(-y, 0, 1)
            down = (y0 - y) / long
            u = np.abs(x - path) / (wide * (1.15 - .75 * np.clip(down, 0, 1)) * (.7 + .6 * noise(P, 7, 76)))
            drop = np.sqrt((x - path) ** 2 + ((y - y0 + long) * .45) ** 2) / (wide * .62)
            L.put(smooth(-.12, .02, down) * (down < 1) * smooth(1.25, .75, u) * .94, mix(srgb("560b0b"), srgb("2b0405"), smooth(.9, .1, u)[..., None]), rough=.16, h=.006)
            L.put(smooth(1.1, .8, drop) * .95, "2b0405", rough=.10, h=.012)
        L.put(smooth(1.6, .2, -y) * (y < .05) * smooth(.45, .10, np.abs(x + .05)) * smooth(.50, .66, fbm(P, (7, 2.4, 7), 3, 78 + i)) * .50, "551512", rough=.2)

    # Outside of the lobes: folds that run up to the tip, and a raw red edge where they meet.
    lobe = (~on).astype(np.float32) * smooth(0, .12, q)
    p = np.abs(wrap(A * 5) / math.pi)
    folds = fbm(np.stack([A * 5.0, S * 1.1, A * 0], -1), 1.0, 3, 81)
    L.h += (lobe * (folds - .5) * .075 * (1 - smooth(.85, 1, q))).astype(np.float32)
    L.put(lobe * smooth(.52, .36, folds) * .50, "1f0b0c", rough=.2)
    L.put(lobe * smooth(.74, .98, p + .35 * (mid_ - .5)) * smooth(.08, .4, q) * .85, "7d2624", rough=.14)
    L.put(lobe * smooth(.84, 1.0, q + .22 * (mid_ - .5)) * .80, "86302b", rough=.14)
    L.put(lobe * np.exp(-(((q * 8.5 + .6 * (folds - .5)) % 1 - .5) / .16) ** 2) * smooth(.75, .35, q) * .55, "150808", h=-.012)
    neck = smooth(8.9, 9.1, S) * (1 - smooth(.10, .30, q))
    L.put(neck * smooth(.45, .60, fbm(np.stack([A * 2, S * 9, A * 0], -1), 1.0, 2, 83)) * .45, "1c0a0b")

    # Slime, then the desert that sticks to it: thick at the foot, in the grooves, and wherever it has lain down.
    slime = fbm(P, (3, 1.2, 3), 3, 91)
    L.r = mix(L.r + .10 * (L.r > .25), .25, smooth(.50, .66, slime) * .75 * (L.r < .4)).astype(np.float32)
    L.put(smooth(.60, .72, slime) * .10, "d9c9b4")
    L.r += ((fbm(P, 18, 3, 92) - .5) * .34).astype(np.float32)
    L.r += (.22 * ring * smooth(.075, .02, edge)).astype(np.float32)
    dots = np.random.default_rng(93).random(S.shape).astype(np.float32)
    grain = .45 * noise(P, 34, 93) + .25 * noise(P, 13, 94) + .30 * np.clip((blur(dots, .75) - .5) * 3.2 + .5, 0, 1)
    th = .80 - .34 * smooth(3.6, .2, S) - .09 * smooth(.07, .015, edge) * on * smooth(6.4, 4.0, S) + .10 * head + .12 * sad + .12 * smooth(5.6, 6.6, S)
    dirt = smooth(th - .015, th + .05, fbm(P, 1.9, 4, 95) + .10 * (grain - .5))
    dirt *= 1 - smooth(.55, .30, np.minimum(np.hypot(wrap(A - BETA) * R, S - WOUND), np.hypot(wrap(A - BETA + math.pi) * R, S - WOUND)))
    film = smooth(th - .16, th + .02, fbm(P, 1.9, 4, 95))
    L.put(film * .50, "6b4a34", rough=.6)
    sand = mix(srgb("664730"), srgb("a27a55"), smooth(.25, .75, grain)[..., None])
    sand = mix(sand, srgb("c2a27c"), (smooth(.80, .90, dots) * smooth(.5, .7, noise(P, 21, 96)) * .8)[..., None])
    sand = mix(sand, srgb("3a2a20"), (smooth(.86, .93, blur(dots, .6) * 1.55) * .7)[..., None])
    L.put(dirt * .95, sand, rough=.93)
    L.h += (dirt * (.006 + .014 * grain)).astype(np.float32)
    # Single grains all over it.
    one, two, who = cells(P, 11, 8)
    speck = (who > mix(.80, .55, smooth(3.4, .3, S))) * smooth(.16, .11, one)
    L.put(speck * .95, mix(srgb("523a28"), srgb("b8946a"), ((who * 57) % 1)[..., None]), rough=.9, h=.012)

    # Wet, but no mirror: less of the sky comes back from it.
    L.o *= .80 - .12 * smooth(.50, .66, slime).astype(np.float32)

    # What the mesh does not show of the rings goes into the normals.
    rr = np.linspace(0, RIM, 40001)
    hi = radius(rr)
    hi = np.convolve(np.pad(hi, 90, "edge"), np.hanning(181) / np.hanning(181).sum(), "valid")
    steep = np.arctan(np.interp(np.clip(s, 0, RIM), rr, np.gradient(hi, rr)))
    lo = radius(ROWS)
    seg = np.arctan2(np.diff(lo), np.diff(ROWS))
    at_row = np.r_[seg[0], (seg[1:] + seg[:-1]) / 2, seg[-1]]
    i = np.clip(np.searchsorted(ROWS, s, side="right") - 1, 0, len(ROWS) - 2)
    f = np.clip((s - ROWS[i]) / (ROWS[i + 1] - ROWS[i]), 0, 1)
    x = -np.sin(at_row[i]) * (1 - f) - np.sin(at_row[i + 1]) * f
    y = np.cos(at_row[i]) * (1 - f) + np.cos(at_row[i + 1]) * f
    turn = np.where(s < RIM - .02, steep - np.arctan2(-x, y), 0)
    nx, ny = bump(L.h, 1 / PX, (TAU * np.maximum(R, .22) / HI))
    nx = nx - np.tan(np.clip(turn * .85, -.80, .80))[None]
    return L, np.clip(nx, -2.2, 2.2), np.clip(ny, -2.2, 2.2)


def patch(name):
    _, _, w, h = BOX[name]
    x, y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
    return x.astype(np.float32), y.astype(np.float32)


def paint_inner():
    """Inside of a lobe, from its tip down into the gullet. Both sides fit together, so that it goes all the way round."""
    x, y = patch("inner")
    m = y * INNER_LONG
    th = x * TAU
    P = np.stack([np.cos(th) * .30, m, np.sin(th) * .30], -1)
    L = Paint(np.broadcast_to(srgb("8f2623"), x.shape + (3,)).copy(), .24)
    deep = smooth(1.0, 2.35, m)
    n1, n2 = fbm(P, 3.2, 3, 101), fbm(P, 9, 3, 102)
    L.put(smooth(.42, .62, n1) * .55, "6e1417")
    L.put(smooth(.52, .72, n2) * .45, "c4574a")
    folds = fbm(P * [1, .22, 1], 13, 3, 103)
    L.h += (folds - .5) * .055 * (1 - .75 * smooth(.95, 1.25, m))
    L.put(smooth(.50, .34, folds) * .60, "3d070a")
    one, two, who = cells(P, 19, 11)
    L.put(smooth(.34, .12, one) * .35, "d47a66", h=.007)
    L.put(smooth(.90, .97, ridges(P, 6, 3, 104)) * .55, "4a0c1c", h=.002)
    # Gums round the teeth, and what gathers there.
    for q, ps in ((.80, (-.38, .38)), (.62, (-.66, 0, .66)), (.43, (-.74, -.26, .26, .74)), (.22, (-.5, 0, .5))):
        m0 = (1 - q) * (TIP - RIM)
        for p in ps:
            e = np.hypot((x - (p + 1) / 2) * .85, m - m0) / .085 * (1 + .5 * (n2 - .5))
            L.put(smooth(1.5, .9, e) * .60, "c98a7c", h=.012)
            L.put(smooth(.8, .45, e) * .80, "4d0b0c", h=-.012)
            L.put(smooth(1.1, .8, e) * smooth(.5, .8, e) * smooth(.5, .65, n2) * .6, "c7b06a")
    L.put(smooth(.12, .0, m) * .5, "8f322b", rough=.34)
    L.r += ((fbm(P, 16, 2, 106) - .5) * .22).astype(np.float32)
    L.c *= (1 - .90 * deep)[..., None]
    L.o *= 1 - .93 * smooth(.85, 1.30, m)
    L.r = mix(L.r, .75, smooth(.95, 1.45, m))
    L.put(smooth(.62, .70, fbm(P, 2.4, 3, 105)) * .25, "b89a80", rough=.10)
    nx, ny = bump(L.h, .85 / x.shape[1], INNER_LONG / x.shape[0], wrap=False)
    return L, nx, ny


def paint_section():
    """What one sees when it is cut through: skin, two coats of muscle, the hollow, and a gut full of soil."""
    x, y = patch("section")
    u, v = (x - .5) * 2.04, (.5 - y) * 2.04
    e, th = np.hypot(u, v), np.arctan2(v, u)
    P = np.stack([u, v, u * 0], -1)
    n = fbm(P, 6, 3, 111)
    e2 = e * (1 + .06 * (n - .5))
    L = Paint(np.broadcast_to(srgb("4a231f"), x.shape + (3,)).copy(), .16)
    L.put(smooth(.965, .94, e2), "b0594d")
    L.put(smooth(.965, .94, e2) * smooth(.45, .6, noise(np.stack([e * 30, th * 1.5, u * 0], -1), 1.0, 112)) * .5, "7f2f2c")
    feather = noise(np.stack([np.cos(th) * 21, np.sin(th) * 21, e * 3], -1), 1.0, 113)
    L.put(smooth(.87, .84, e2), mix(srgb("8f2f2a"), srgb("c67564"), smooth(.3, .7, feather)[..., None]))
    L.h += (smooth(.87, .84, e2) * (feather - .5) * .05).astype(np.float32)
    L.put(smooth(.87, .84, e2) * (np.abs(((th / TAU * 4 + .5) % 1) - .5) * TAU / 4 * e < .035) * .9, "5b1a1b", h=-.03)
    L.put(smooth(.53, .49, e2), "210608", h=-.05, open_=.45)
    gut = np.hypot(u, v + .02) * (1 + .12 * (n - .5))
    L.put(smooth(.43, .40, gut), "a8794f", h=.05, open_=1.0)
    L.put(smooth(.33, .30, gut), "2d2018", rough=.8, h=-.03)
    grain = noise(P, 45, 114)
    L.put(smooth(.31, .29, gut) * smooth(.55, .75, grain) * .9, "7a5c3e", rough=.95, h=.01)
    fold = (np.abs(u + .03 * np.sin(v * 20)) < .075) & (v > -.10) & (gut < .34)
    L.put(blur(fold.astype(np.float32), 1.5), "b88a5e", h=.04)
    for cu, cv, rr, col in ((0, .465, .042, "3a060a"), (0, -.47, .034, "4d0a10"), (.0, -.515, .026, "c9b8a0"), (.30, -.36, .06, "a56a5a"), (-.31, -.35, .055, "a56a5a")):
        L.put(smooth(rr * 1.15, rr * .85, np.hypot(u - cu, v - cv)), col, h=.03)
    L.put(smooth(.52, .68, fbm(P, 3, 3, 115)) * .55, "4a0607", rough=.08)
    nx, ny = bump(L.h, 2.0 / x.shape[1], 2.0 / x.shape[0], wrap=False)
    return L, nx, ny


def paint_small():
    out = {}
    # Rust: from the eye of the hook along the shank into the flesh, and from the flesh out to the point at the right end.
    x, y = patch("rust")
    P = np.stack([x * 3.3, np.cos(y * TAU) * .085, np.sin(y * TAU) * .085], -1)
    L = Paint(np.broadcast_to(srgb("4a2616"), x.shape + (3,)).copy(), .78)
    n1, n2 = fbm(P, 6, 4, 121), fbm(P, 22, 3, 122)
    L.put(smooth(.42, .62, n1) * .85, "7c3e1a", h=.004)
    L.put(smooth(.55, .70, n2) * .70, "a8602a", h=.003)
    L.put(smooth(.60, .74, fbm(P, 3.4, 3, 123)) * .9, "2a211e", rough=.45, metal=.75, h=-.006)
    L.put(smooth(.50, .38, n2) * .55, "24120c", h=-.005)
    clean = smooth(.86, .97, x + .10 * (n1 - .5))
    L.put(clean * .8, "8a8078", rough=.32, metal=.9)
    blood = np.maximum(smooth(.42, .57, x + .16 * (n1 - .5)) * (x < .59), smooth(.76, .64, x + .20 * (n1 - .5)) * (x >= .59))
    blood = np.maximum(blood, smooth(.60, .72, fbm(P, (2.5, 30, 30), 2, 124)) * smooth(.95, .75, x) * (x >= .59) * .8)
    L.put(blood * .93, mix(srgb("3a0606"), srgb("6d0e0c"), n2[..., None]), rough=.16, metal=0, h=.002)
    out["rust"] = (L, *bump(L.h, 3.3 / x.shape[1], .53 / x.shape[0]))

    x, y = patch("tooth")
    P = np.stack([x * .3, np.cos(y * TAU) * .03, np.sin(y * TAU) * .03], -1)
    L = Paint(np.broadcast_to(srgb("6a4a33"), x.shape + (3,)).copy(), .45)
    n = fbm(P, 40, 3, 131)
    L.put(smooth(.45, .65, n) * .7, "3c2417", metal=.2)
    L.put(smooth(.30, .75, x + .3 * (n - .5)) * .92, "b8ad98", rough=.28, metal=.35)
    L.put(smooth(.34, .08, x + .25 * (n - .5)) * .9, "4a0c0c", rough=.14)
    L.h += (n - .5) * .004
    out["tooth"] = (L, *bump(L.h, .3 / x.shape[1], .19 / x.shape[0]))

    x, y = patch("nylon")
    twist = np.sin((x * 46 + y * 2) * TAU) * .5 + .5
    n = noise(np.stack([x * 9, y * 2, x * 0], -1), 1.5, 141)
    L = Paint(mix(srgb("1d3450"), srgb("4a7291"), (twist * (.6 + .4 * n))[..., None]), .38)
    L.put(smooth(.50, .72, fbm(np.stack([x * 8, y, x * 0], -1), 1.0, 3, 142)) * .65, "5a4a38", rough=.8)
    L.h += (twist * .010).astype(np.float32)
    out["nylon"] = (L, *bump(L.h, 1.5 / x.shape[1], .16 / x.shape[0]))

    x, y = patch("lead")
    P = np.stack([np.cos(x * TAU) * .13, y * .36, np.sin(x * TAU) * .13], -1)
    L = Paint(np.broadcast_to(srgb("55565a"), x.shape + (3,)).copy(), .48)
    L.m += .55
    n, scratch = fbm(P, 14, 3, 151), noise(P * [1, .3, 1], 60, 152)
    L.put(smooth(.45, .65, n) * .6, "3a3b3f", rough=.6)
    L.put(smooth(.70, .80, scratch) * .7, "9a9ca0", rough=.3, h=-.002)
    L.put(smooth(.55, .70, fbm(P, 8, 2, 153)) * .8, "7d6248", rough=.9, metal=0)
    L.h += (n - .5) * .012
    out["lead"] = (L, *bump(L.h, .8 / x.shape[1], .36 / x.shape[0]))

    x, y = patch("grit")
    P = np.stack([x, y * 1.6, x * 0], -1)
    n1, n2 = noise(P, 22, 161), noise(P, 9, 162)
    L = Paint(mix(srgb("6b5138"), srgb("b7986e"), (n1 * .6 + n2 * .4)[..., None]), .92)
    L.h += n1 * .01
    out["grit"] = (L, *bump(L.h, .15 / x.shape[1], .24 / x.shape[0]))

    x, y = patch("gut")
    P = np.stack([x * 2.2, np.cos(y * TAU) * .2, np.sin(y * TAU) * .2], -1)
    L = Paint(np.broadcast_to(srgb("9a6a4c"), x.shape + (3,)).copy(), .12)
    n = fbm(P, 5, 3, 171)
    L.put(smooth(.42, .62, n) * .6, "6a3f30")
    L.put(smooth(.90, .96, ridges(P, 4, 3, 172)) * .8, "4a0c12")
    L.put(smooth(.55, .7, fbm(P, 3, 2, 173)) * .6, "5a0808")
    L.h += (np.sin(x * TAU * 9 + n * 6) * .5 + .5) * .02
    out["gut"] = (L, *bump(L.h, 2.2 / x.shape[1], 1.2 / x.shape[0]))
    return out


def paint(folder):
    C = np.zeros((HI, W, 3), np.float32)
    N = np.zeros((HI, W, 3), np.float32)
    A = np.zeros((HI, W, 3), np.float32)
    done = np.zeros((HI, W), bool)

    def lay(x, y, L, nx, ny):
        h, w = L.r.shape
        at = (slice(y, y + h), slice(x, x + w))
        n = np.stack([nx, ny, np.ones_like(nx)], -1)
        C[at], N[at] = np.clip(L.c, 0, 1), n / np.linalg.norm(n, axis=-1, keepdims=True)
        A[at] = np.stack([np.clip(L.o, 0, 1), np.clip(L.r, .06, 1), np.clip(L.m, 0, 1)], -1)
        done[at] = True

    lay(0, 0, *paint_skin())
    for name, got in {"inner": paint_inner(), "section": paint_section(), **paint_small()}.items():
        lay(BOX[name][0], BOX[name][1], *got)
    i = distance_transform_edt(~done, return_distances=False, return_indices=True)
    C, N, A = C[i[0], i[1]], N[i[0], i[1]], A[i[0], i[1]]
    q = lambda a: Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8))
    q(C).save(os.path.join(folder, "bait_body_diff.jpg"), quality=92, subsampling=0)
    q(N * .5 + .5).save(os.path.join(folder, "bait_body_nor.png"), optimize=True)
    q(A).save(os.path.join(folder, "bait_body_arm.jpg"), quality=92, subsampling=0)


MATERIAL = {"body": {"doubleSided": True, "pbrMetallicRoughness": {
    "baseColorTexture": {"file": "bait_body_diff.jpg"}, "metallicRoughnessTexture": {"file": "bait_body_arm.jpg"}},
    "normalTexture": {"file": "bait_body_nor.png"}, "occlusionTexture": {"file": "bait_body_arm.jpg"}}}
LOOK = {"body": {"diff": "bait_body_diff.jpg", "nor": "bait_body_nor.png", "arm": "bait_body_arm.jpg", "alpha": "opaque",
                 "double_sided": False, "kind": "skin"}}


def r3(p):
    return [round(float(x), 4) for x in p]


def worm():
    S = Skin()
    add_body(S)
    add_teeth(S)
    add_hook(S)
    add_wounds(S)
    add_line(S)
    add_grit(S)
    return S


def save_worm(folder):
    S = worm()
    v, n, uv, j, w, f = S.joined()
    B = bones()
    mat = json.loads(json.dumps(MATERIAL))
    mat["body"].pop("doubleSided")
    write_glb(os.path.join(folder, "bait.glb"), [{"name": "bait_body", "material": "body", "v": v, "n": n, "uv": uv, "j": j, "w": w, "f": f}], B, mat, "bait")
    k = np.arange(0, 10.01, .5)
    out = {
        "id": "bait", "materials": LOOK, "triangles": int(len(f)), "parts": S.parts, "length": round(float(DOME[-1, 1]), 3),
        "aabb": {"min": r3(v.min(0)), "max": r3(v.max(0))},
        "notes": "Rest pose straight up, foot open at y 0, front -z. Godot axes, metres of the map. Every bone rests without a turn of its own "
                 "except the lobes, so its x axis is the model's: a negative angle about x bends it forwards, to -z, a positive one back. "
                 "lobe_n: own x axis, 0 shut, 1.1 wide open; multiply onto the rest rotation, as each is turned about y. "
                 "hook_line_1 to 3 rest without a turn and hang along -y: Quaternion(Vector3.DOWN, wanted direction in the parent's space).",
        "bones": [{"name": b[0], "parent": b[1], "at": r3(b[2])} for b in B],
        "bone_length": round(STEP, 4),
        "lobes": {"hinge_radius": HINGE[0], "hinge_y": HINGE[1], "open": 1.1,
                  "pivots": [{"name": "lobe_%d" % (i + 1), "at": r3(B[LOBE + i][2]), "opens_towards": r3(axis_dir(i * SECTOR))} for i in range(5)]},
        "radius": [[round(float(y), 2), round(float(body_radius(y)) if y <= RIM else float(np.interp(y, DOME[:, 1], DOME[:, 0])), 3)] for y in k],
        "saddle": list(SADDLE),
        "points": {
            "mouth": {"bone": "b11", "at_rest": [0, 9.35, 0]}, "gullet": {"bone": "b10", "at_rest": [0, 8.6, 0]},
            "hook_point": {"bone": "b%d" % HOOK_BONE, "at_rest": r3(POINT), "points_along": r3((FRONT[-1] - FRONT[-2]) / np.linalg.norm(FRONT[-1] - FRONT[-2]))},
            "hook_eye": {"bone": "b%d" % HOOK_BONE, "at_rest": r3(EYE)},
            "wound_front": {"bone": "b%d" % HOOK_BONE, "at_rest": r3(skin_point(np.array(BETA), np.array(WOUND)))},
            "wound_back": {"bone": "b%d" % HOOK_BONE, "at_rest": r3(skin_point(np.array(BETA - math.pi), np.array(WOUND)))},
            "weight": {"bone": "hook_line_3", "at_rest": r3(WEIGHT)}},
    }
    json.dump(out, open(os.path.join(folder, "bait.json"), "w", encoding="utf-8", newline="\n"), indent=1)
    print("MACHINE bait: %d triangles, %d corners, %s, %.2f high" % (len(f), len(v), S.parts, v[:, 1].max()))


# --- What is left of it -------------------------------------------------------------------------------------------------------

def flesh(S, part, v, f, uv, away=None):
    """Adds a piece without bones, shaded by itself. away: a place the outside looks away from."""
    n = face_normals(v, f)
    if away is not None and (n * (v - away)).sum() < 0:
        f, n = f[:, ::-1], -n
    S.add(part, v, n, uv, [[0]], [[1.0]], f)


def torn(S, edge, a, s0, sign, ax, seed):
    """The open end of a cut. edge: last ring of the skin; a: angles; s0: station it was cut at, sign: which way that end looks
    along the body; ax: the way it looks. Rags of skin round it, then the coats of muscle, the hollow and the gut."""
    c = edge[:-1].mean(0)
    d = edge - c
    where = np.stack([np.cos(a), np.sin(a), a * 0 + seed], -1)
    one, two = noise(where, 2.6, seed), noise(where, 5.5, seed + 1)
    rag = .015 + .20 * smooth(.45, .85, one) + .07 * two
    out = d / np.linalg.norm(d, axis=1, keepdims=True)
    tip = edge + ax * rag[:, None] + out * (.10 * (two - .35))[:, None]
    k = len(edge)
    f = strip(np.arange(k), np.arange(k) + k, False)
    flesh(S, "skin", np.concatenate([edge, tip]), f, np.concatenate([uv_skin(a, np.full(k, s0)), uv_skin(a, s0 + sign * rag)]), c - ax)
    # Seen from outside, the picture of the cut has the back on top.
    look = lambda e: uv_box("section", .5 + np.sin(a) * e / 2.04, .5 - (-np.cos(a)) * e / 2.04)
    rows, uv = [tip], [look(np.full(k, .985))]
    for e, h, wild in ((.90, -.02, .06), (.72, .05, .09), (.54, .02, .05), (.475, -.15, .02), (.40, -.02, .03), (.27, .07, .04)):
        rows.append(c + d * e + ax * (h + wild * (noise(where * 1.4, 2.2, seed + int(e * 40)) - .5) * 2)[:, None])
        uv.append(look(np.full(k, e)))
    rows.append(np.repeat((c + ax * .05)[None], k, 0))
    uv.append(look(np.zeros(k)))
    v = np.concatenate(rows)
    f = np.concatenate([strip(np.arange(k) + i * k, np.arange(k) + (i + 1) * k, False) for i in range(len(rows) - 1)])
    n = face_normals(v, f)
    if (n[k:] @ ax).sum() < 0:
        f, n = f[:, ::-1], -n
    S.add("cut", v, n, np.concatenate(uv), [[0]], [[1.0]], f)
    return c


def entrails(S, path, r, n=8, end=.0, u0=0.0):
    """A soft tube with a torn end."""
    from scipy.interpolate import CubicSpline
    P = np.asarray(path, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    m = max(6, int(d[-1] / (r * 1.25)))
    t = np.linspace(0, d[-1], m)
    p = CubicSpline(d, P)(t)
    rr = r * (1 + .16 * np.sin(t / r * 1.1) + .10 * np.sin(t / r * 2.3 + 1))
    rr[-1], rr[-2] = r * .10, r * .55
    v, nn, uv, f = tube(p, rr, n)
    S.add("gut", v, nn, uv_box("gut", (u0 + uv[:, 0] * d[-1] / 2.2) % 1 if d[-1] < 2.2 else uv[:, 0], uv[:, 1]), [[0]], [[1.0]], f)


def crumbs(S, at, k, spread, seed):
    r = np.random.default_rng(seed)
    for i in range(k):
        size = r.uniform(.03, .075)
        v, n, f = stone(r, size)
        u = r.uniform(0, .5, 2)
        S.add("soil", v + at + np.array([r.normal() * spread, size * .4, r.normal() * spread]), n,
              uv_box("grit", u[0] + (v[:, 0] / size * .5 + .5) * .45, u[1] + (v[:, 1] / size * .5 + .5) * .45), [[0]], [[1.0]], f)


def stump():
    """What stays in the hole."""
    S = Skin()
    s = np.array([0, .10, .20, .31, .40, .50])
    A, T = np.meshgrid(ANGLES, s)
    top = .055 * np.cos(ANGLES - 2.2)                                 # Torn off, not sawn.
    v = skin_point(A, T)
    v += UP * (top[None] * (T / .5))[..., None]
    v[0, :, 1] = -.12
    g = np.arange(A.size).reshape(A.shape)
    f = np.concatenate([strip(g[i], g[i + 1], False) for i in range(len(s) - 1)])
    flesh(S, "skin", v.reshape(-1, 3), f, uv_skin(A, T).reshape(-1, 2), np.array([0, .2, 0]))
    c = torn(S, v[-1], ANGLES, .50, 1, unit(np.array([.03, 1, .02])), 4)
    w = np.array([math.sin(.75), 0, -math.cos(.75)])                  # It hangs out in front, to the right.
    x = np.array([math.cos(.75), 0, math.sin(.75)])
    entrails(S, [c - UP * .10, c + UP * .16 + w * .10, c + UP * .24 + w * .42 + x * .05, c + UP * .15 + w * .82, c - UP * .12 + w * 1.05 - x * .05, c - UP * .36 + w * 1.10 - x * .10], .155)
    entrails(S, [c + w * -.30 - UP * .05, c - w * .46 + UP * .16 + x * .10, c - w * .74 + UP * .17 + x * .22, c - w * .95 - UP * .02 + x * .26, c - w * 1.02 - UP * .22 + x * .24], .055, 5, u0=.5)
    entrails(S, [c + x * -.55 - UP * .02, c - x * .72 + UP * .20, c - x * .84 + UP * .33 + w * .10, c - x * .98 + UP * .30 + w * .16], .042, 5, u0=.3)
    crumbs(S, c + UP * .09, 7, .16, 6)
    return S


def unit(v):
    return v / np.linalg.norm(v)


PIECE = (2.55, 5.45)                                                  # From below the saddle to the middle of it.


def piece():
    """Three metres of it, lying on the ground, a little curved."""
    S = Skin()
    s = np.r_[PIECE[0], ROWS[(ROWS > PIECE[0] + .06) & (ROWS < PIECE[1] - .06)], PIECE[1]]
    L = PIECE[1] - PIECE[0]
    bend = math.radians(38)
    rho = L / bend
    down = 1.75                                                       # This side of it lies on the sand.
    t = (s - PIECE[0]) / L - .5
    A, T = np.meshgrid(ANGLES, s)
    p = skin_point(A, T)
    q = np.arctan2(p[..., 0], -p[..., 2])
    slack = 1 - .10 * np.exp(-((T - PIECE[0]) / .22) ** 2) - .13 * np.exp(-((T - PIECE[1]) / .25) ** 2)      # Nothing holds it at the ends.
    R = np.hypot(p[..., 0], p[..., 2]) * slack
    u, v_ = -np.cos(q - down) * R * .93, np.sin(q - down) * R * 1.05          # Up, and to the side.
    u = np.where(u < -.55, -.55 - .27 * np.tanh((-.55 - u) / .30), u)         # Flat where it lies.
    along = (p[..., 1] - PIECE[0]) / L - .5
    th = along * bend
    x = rho * (1 - np.cos(th)) - rho * (1 - math.cos(bend / 2)) / 2 + v_ * np.cos(th)
    z = -rho * np.sin(th) + v_ * np.sin(th)
    v = np.stack([x, u + .80, z], -1)
    g = np.arange(A.size).reshape(A.shape)
    f = np.concatenate([strip(g[i], g[i + 1], False) for i in range(len(s) - 1)])
    V = v.reshape(-1, 3)
    n = face_normals(V, f)
    mid = np.stack([(v[:, :-1, i].mean(1)) for i in range(3)], -1)
    if (n * (V - np.repeat(mid, len(ANGLES), 0))).sum() < 0:
        f, n = f[:, ::-1], -n
    S.add("skin", V, n, uv_skin(A, T).reshape(-1, 2), [[0]], [[1.0]], f)
    ends = []
    for i, sg in ((0, -1), (-1, 1)):
        ax = np.array([math.sin(t[i] * bend), 0, -math.cos(t[i] * bend)]) * sg
        ends.append((torn(S, v[i], ANGLES, s[i], sg, ax, 5 + i % 7), ax))
    # The gut has slid out at the front end and lies on the sand; at the other end there is only a rag of it.
    c, ax = ends[1]
    sd = np.array([-ax[2], 0, ax[0]])
    fl = lambda h, a_, b_: np.array([c[0], h, c[2]]) + ax * a_ + sd * b_
    entrails(S, [c - ax * .10, c + ax * .20 - UP * .05, fl(.42, .46, .06), fl(.15, .72, .02), fl(.13, 1.02, -.20), fl(.13, 1.16, -.55), fl(.13, .98, -.86), fl(.12, .72, -1.0)], .150)
    entrails(S, [c + sd * .40 + UP * .10, fl(.72, .16, .52), fl(.36, .30, .62), fl(.06, .44, .60), fl(.05, .74, .72)], .050, 5, u0=.4)
    crumbs(S, fl(.02, .66, -1.12), 9, .10, 8)
    c, ax = ends[0]
    sd = np.array([-ax[2], 0, ax[0]])
    entrails(S, [c - ax * .08, c + ax * .16 + UP * .02, c + ax * .33 - UP * .14 + sd * .05, c + ax * .38 - UP * .42 + sd * .07], .135, 7, u0=.2)
    entrails(S, [c - sd * .52 - UP * .1, c - sd * .56 + ax * .16 - UP * .12, c - sd * .58 + ax * .24 - UP * .34, c - sd * .54 + ax * .24 - UP * .56], .040, 5, u0=.6)
    return S


def save_rest(S, name, folder, notes):
    v, n, uv, _, _, f = S.joined()
    write_glb(os.path.join(folder, name + ".glb"), [{"name": name, "material": "body", "v": v, "n": n, "uv": uv, "f": f}], None, MATERIAL, name + "_root")
    out = {"id": name, "node": name, "materials": LOOK, "triangles": int(len(f)), "parts": S.parts,
           "aabb": {"min": r3(v.min(0)), "max": r3(v.max(0))}, "notes": notes + " Uses the pictures of bait.glb. No bones."}
    json.dump(out, open(os.path.join(folder, name + ".json"), "w", encoding="utf-8", newline="\n"), indent=1)
    print("MACHINE %s: %d triangles, %d corners, %s, %s to %s" % (name, len(f), len(v), S.parts, v.min(0).round(2), v.max(0).round(2)))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save_worm(OUT)
    save_rest(stump(), "bait_cut", OUT, "The stump that stays in the hole, foot 0.12 below y 0.")
    save_rest(piece(), "bait_piece", OUT, "Three metres of it, lying on y 0 along z; the gut has slid out at the end towards -z.")
    if "--mesh-only" not in sys.argv:
        paint(OUT)
        print("MACHINE bait: painted")
