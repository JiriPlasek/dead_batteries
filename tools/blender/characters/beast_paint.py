"""Paints everything on more than two legs. venv: python beast_paint.py skitterer [...]   (after beast_geo.py)"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crowd2_paint import *  # noqa
from scipy.spatial import cKDTree


def rw(c, *names):
    """Weight of bones of the beast's own rig."""
    return c.W[:, c.d["extra"]["rig"].pick(*names)].sum(1)


def axes(c):
    """Direction of the bones each texel hangs on."""
    R = c.d["extra"]["rig"]
    return norm(c.W @ norm(R.T - R.J) + 1e-6)


def knees(c, pairs, r0, S, freq=95, depth=0.0016, seed=9, colour=0.35):
    """Folds round joints. pairs: (joint, bone whose axis the folds cross)."""
    R = c.d["extra"]["rig"]
    for j, b in pairs:
        a = norm(R.t(b) - R.j(b))
        creases(c, smoothstep(r0, r0 * 0.35, np.linalg.norm(c.P - R.j(j), axis=1)) * S, a, freq, depth, seed, colour)


def teeth_paint(c, gum, name="teeth", col=(0.440, 0.365, 0.215), root=(0.060, 0.030, 0.018), L=0.018, seed=5):
    """Ivory that nobody brushes: brown at the root, one shade per tooth. gum: points they grow from."""
    m = c.mask(name)
    P = c.P[m]
    d, _ = cKDTree(gum).query(P)
    t = np.random.default_rng(seed).random(512)[np.abs((P @ [73, 51, 37]).round().astype(int)) % 512]
    k = smoothstep(0.0, L, d)[:, None]
    c.alb[m] = (np.asarray(root) * (1 - k) + np.asarray(col) * k) * (0.75 + 0.35 * nz.fbm01(P, 90, 3, 0.6, seed))[:, None] * (0.85 + 0.3 * t)[:, None]
    c.rough[m] = 0.26
    c.ao[m] = np.maximum(c.ao[m], 0.55)


def nylon(c, m, col, seed=1, weave_=(1, 1, 0.3), fade=0.5, back=None):
    """Webbing: dyed, sun-bleached, fluffy at the edges."""
    M = m.astype(float)
    c.alb[m] = np.asarray(col) * (0.70 + 0.55 * nz.fbm01(c.P[m], 24, 4, 0.6, seed))[:, None]
    c.rough[m] = 0.86
    c.relief(lambda p: 0.0008 * nz.fbm(p, 300, 2, 0.5, seed + 1, scale=weave_), M)
    c.over(M * fade * smoothstep(-0.1, 0.7, c.N0[:, 2] + 0.5 * nz.fbm(c.P, 14, 4, 0.6, seed + 2)), np.clip(np.asarray(col) * 1.7 + 0.03, 0, 0.7))
    worn(c, M, 0.6, seed + 3, 2.0)


def rays(c, o, d):
    """surf() for many rays."""
    return np.array([surf(c, a, b) for a, b in zip(np.atleast_2d(o), np.broadcast_to(d, np.atleast_2d(o).shape))])


# ================================================================ skitterer
def paint_skitterer():
    c = start("skitterer", None)
    P, N, R = c.P, c.N0, c.d["extra"]["rig"]
    S = fm(c, "skin")
    m = c.mask("skin")
    sc = c.d["extra"]["sculpt"]
    legs = ("LeftUpper*", "RightUpper*", "LeftLower*", "RightLower*", "LeftMid*", "RightMid*", "LeftHand", "RightHand", "LeftFoot", "RightFoot")
    L = rw(c, *legs) * S
    trunk = np.clip(1 - rw(c, *legs), 0, 1) * S
    head = rw(c, "Head", "LeftJaw", "RightJaw") * S
    # dark along the spine and on the outside of the legs, pale and thin underneath
    out = np.sign(P[:, 0]) * N[:, 0]
    top = np.where(trunk > 0.5, 1.05 * N[:, 2] + 0.10, 0.75 * N[:, 2] + 0.45 * out + 0.10)
    alien_skin(c, m, base=(0.190, 0.178, 0.170), violet=(0.128, 0.084, 0.108), green=(0.120, 0.128, 0.090), pale=(0.355, 0.310, 0.262), dark=(0.026, 0.025, 0.031), seed=503, wet=0.36, back=0.98, veins=0.85, pebble=1.0, zoom=0.9, top=top)
    # blotches over the back, like something that lives under leaves
    n = nz.fbm(nz.warp(P, 9, 0.05, 505), 7.5, 4, 0.55, 506)
    c.over(S * smoothstep(0.05, 0.55, top) * smoothstep(0.02, 0.14, n) * 0.55, np.array([0.175, 0.138, 0.098]) * (0.7 + 0.6 * nz.fbm01(P, 30, 4, 0.6, 507))[:, None])
    c.over(S * smoothstep(0.05, 0.55, top) * smoothstep(0.10, 0.02, np.abs(n - 0.06)) * 0.40, np.array([0.012, 0.011, 0.014]))
    # skin drawn over ribs
    k = c.cavity(5.0)
    ribs = rw(c, "Chest", "Spine", "Hips") * S
    c.over(np.clip(k, 0, 1) ** 0.8 * 0.50 * ribs, np.array([0.330, 0.270, 0.225]), rough=0.34)
    c.over(np.clip(-k, 0, 1) ** 0.8 * 0.55 * ribs, np.array([0.055, 0.032, 0.040]))
    belly = smoothstep(0.1, -0.7, N[:, 2]) * trunk * (1 - head)
    c.over(belly * 0.40 * smoothstep(-0.4, 0.3, nz.fbm(P, 12, 4, 0.6, 508)), np.array([0.270, 0.175, 0.160]), rough=0.32)
    ax = axes(c)
    q = P - np.sum(P * ax, -1, keepdims=True) * ax * 0.94
    fib = nz.fbm(q, 60, 3, 0.6, 511)
    lw = rw(c, "LeftLower*", "RightLower*", "LeftMidLower", "RightMidLower", "LeftHand", "RightHand", "LeftFoot", "RightFoot", "LeftMidTip", "RightMidTip") * S
    c.over((L * 0.6 + lw * 0.4) * smoothstep(0.10, 0.55, fib) * 0.40, np.array([0.225, 0.175, 0.150]))
    c.over((L * 0.6 + lw * 0.4) * smoothstep(-0.10, -0.55, fib) * 0.45, np.array([0.030, 0.024, 0.030]))
    c.relief_map(0.0018 * fib * L, L)
    c.over(smoothstep(0.42, 0.12, P[:, 2] + 0.05 * nz.fbm(P, 12, 4, 0.6, 512)) * lw * 0.55, np.array([0.030, 0.026, 0.028]))    # dark stockings
    B = c.x["bone"] * S
    knees(c, [(s + a, s + b) for s in ("Left", "Right") for a, b in (("LowerArm", "LowerArm"), ("Hand", "Hand"), ("MidLower", "MidLower"), ("MidTip", "MidTip"), ("LowerLeg", "LowerLeg"), ("Foot", "Foot"))], 0.050, S * (1 - B), 85, 0.0020, 513, 0.45)
    creases(c, rw(c, "Neck") * S * 0.8, (0, 1, 0.25), 70, 0.0022, 514, 0.35)
    # ---- horn: plates, spines, hooks
    horn(c, smoothstep(0.35, 0.75, B), ax, 521)
    c.over(smoothstep(0.35, 0.75, B) * 0.42 * (1 - smoothstep(0.0, 0.6, c.cavity(2.0))), np.array([0.070, 0.048, 0.038]))
    c.over(smoothstep(0.02, 0.35, B) * smoothstep(0.75, 0.40, B) * 0.70, np.array([0.060, 0.026, 0.030]), rough=0.45)  # sore where it breaks through
    ft = rw(c, "LeftHand", "RightHand", "LeftMidTip", "RightMidTip", "LeftFoot", "RightFoot")
    hook = smoothstep(0.35, 0.7, B) * ft * smoothstep(0.075, 0.045, P[:, 2])
    c.over(hook * 0.95, np.array([0.024, 0.019, 0.017]) * (0.6 + 0.9 * nz.fbm01(q, 90, 3, 0.6, 522))[:, None], rough=0.24)
    c.over(hook * np.clip(c.cavity(1.5), 0, 1) * 0.5, np.array([0.21, 0.17, 0.12]))
    # ---- head
    c.over(head * smoothstep(0.60, 0.66, P[:, 2]) * 0.30 * smoothstep(-0.2, 0.5, nz.fbm(P, 13, 4, 0.6, 531)), np.array([0.205, 0.170, 0.165]), rough=0.27)
    c.rough = np.where(head > 0.5, c.rough - 0.07, c.rough)
    d = np.min([np.linalg.norm(((P - e) @ F) / (np.array(sc["dims"]) * [1.0, 1.0, 1.7]), axis=1) for e, F in sc["eyes"].values()], 0)
    c.over(smoothstep(1.95, 1.05, d + 0.25 * nz.fbm(P, 32, 3, 0.6, 532)) * 0.80 * S, np.array([0.026, 0.017, 0.024]), rough=0.28)
    c.over(smoothstep(1.17, 1.03, d) * 0.85 * S, np.array([0.055, 0.013, 0.012]), rough=0.18)
    for e in (-1, 1):
        r = np.linalg.norm((P - [0.0115 * e, 0.829, 0.530]) / [0.0055, 0.010, 0.0105], axis=1)
        c.over(smoothstep(2.2, 1.0, r) * head * 0.75, np.array([0.030, 0.018, 0.022]))
        c.over(smoothstep(1.1, 0.7, r) * head, np.array([0.004, 0.004, 0.004]), rough=0.3)
    # gums and what is behind them
    jaw = c.x["jaw"] * S
    gum = np.zeros(len(P))
    T_ = c.P[c.mask("teeth")]
    dt, _ = cKDTree(T_[::3]).query(P[m])
    gum[m] = smoothstep(0.0105, 0.0030, dt + 0.003 * nz.fbm(P[m], 90, 3, 0.6, 533))
    c.over(gum * 0.88, np.array([0.105, 0.030, 0.034]) * (0.7 + 0.6 * nz.fbm01(P, 60, 3, 0.6, 534))[:, None], rough=0.20)
    inner = np.zeros(len(P))
    for s, e in (("Left", -1), ("Right", 1)):  # inside of the jaw halves
        inner = np.maximum(inner, jaw * smoothstep(0.1, 0.6, -e * N[:, 0]) * (np.sign(P[:, 0]) == e))
    c.over(inner * 0.8, np.array([0.120, 0.036, 0.046]) * (0.7 + 0.6 * nz.fbm01(P, 50, 3, 0.6, 535))[:, None], rough=0.18)
    M = c.x["maw"] * S
    under = np.clip(smoothstep(0.05, -0.25, N[:, 2]) * smoothstep(0.505, 0.495, P[:, 2]) + smoothstep(0.500, 0.485, P[:, 1]), 0, 1)     # its other side: the skin below the chin
    inside = smoothstep(0.15, 0.6, M) * (1 - under)
    c.over(inside, np.array([0.030, 0.012, 0.016]), rough=0.16)
    deep = np.linalg.norm((P - [0, 0.540, 0.508]) / [0.080, 0.125, 0.060], axis=1) + 0.22 * nz.fbm(P, 42, 3, 0.6, 536)
    g = smoothstep(1.02, 0.40, deep) * smoothstep(0.10, 0.5, np.maximum(M, inner)) * (1 - under)
    c.over(g, GLOW * (0.55 + 0.5 * nz.fbm01(P, 70, 3, 0.6, 537))[:, None], rough=0.12)
    c.ao = np.maximum(c.ao, g)
    # and shines through it
    r = np.linalg.norm((P - [0, 0.560, 0.480]) / [0.056, 0.095, 0.040], axis=1)
    vein = np.clip(smoothstep(0.80, 0.95, nz.ridged(nz.warp(P, 30, 0.010, 538, 3), 24, 1, 0.5, 539)) + 0.6 * smoothstep(0.85, 0.96, nz.ridged(nz.warp(P, 60, 0.005, 538, 3), 55, 1, 0.5, 540)), 0, 1)
    thin = smoothstep(1.10, 0.30, r + 0.25 * nz.fbm(P, 30, 3, 0.6, 541)) * under * head * smoothstep(0.500, 0.520, P[:, 1])
    c.over(thin * 0.92, np.stack([0.10 + 0.05 * thin, 0.14 + 0.46 * thin ** 1.5, 0.05 + 0 * thin], -1) * (0.75 + 0.5 * nz.fbm01(P, 45, 3, 0.6, 542))[:, None], rough=0.24)
    c.over(thin * vein * 0.85, np.array([0.050, 0.020, 0.016]))
    # ---- eyes, teeth
    e_ = c.mask("eyes")
    c.alb[e_] = np.array([0.0050, 0.0042, 0.0045]) * (0.8 + 0.5 * nz.fbm01(P[e_], 60, 3, 0.5, 541))[:, None]
    c.rough[e_] = 0.075 + 0.05 * nz.fbm01(P[e_], 50, 3, 0.5, 542)
    c.ao[e_] = np.maximum(c.ao[e_], 0.85)
    teeth_paint(c, P[m][::2], L=0.014, seed=543)
    # ---- it has already had somebody
    mouth = head * smoothstep(0.62, 0.74, P[:, 1]) * (1 - smoothstep(0.3, 0.8, M))
    a = smoothstep(-0.10, 0.25, nz.fbm(nz.warp(P, 30, 0.012, 551), 34, 4, 0.62, 552) + 0.30 * smoothstep(0.70, 0.82, P[:, 1]) - 0.35 * smoothstep(0.52, 0.58, P[:, 2]))
    pt.soak(c, mouth * a * 0.88, 0.70, 553)
    pt.soak(c, fm(c, "teeth") * smoothstep(-0.05, 0.3, nz.fbm(P, 40, 3, 0.6, 554)) * 0.7, 0.55, 555)
    for s, kk in (("Right", 0.95), ("Left", 0.6)):
        a = smoothstep(0.22, 0.05, P[:, 2] + 0.10 * nz.fbm(P, 14, 4, 0.6, 556)) * smoothstep(-0.25, 0.2, nz.fbm(P, 38, 4, 0.62, 557) + 0.25 * kk)
        pt.soak(c, a * kk * 0.85 * rw(c, s + "Hand") * S, 0.75, 558)
    with ichor():      # drools what it glows with
        for e, sd in ((-1, 561), (1, 562)):
            pt.runs(c, [(0.086 * e, 0.512), (0.070 * e, 0.505)], 3, (0.0018, 0.0034), (0.02, 0.07), sd, head * (P[:, 1] < 0.66) * (P[:, 1] > 0.52) * (np.sign(P[:, 0]) == e), dry=0.05, pool=0.0, wobble=0.004)
    # ---- the harness
    h = c.mask("harness", "girth")
    H = h.astype(float)
    nylon(c, h, (0.205, 0.018, 0.014), 571, fade=0.40)
    dark = np.zeros(len(P))
    G = c.d["extra"]["saddle"]
    y0, y1 = G[:, :, 1].min(), G[:, :, 1].max()
    ys, xs = P[:, 1], P[:, 0]
    for yy in (y0 + 0.007, y1 - 0.007):     # bound edges
        dark = np.maximum(dark, smoothstep(0.0072, 0.0060, np.abs(ys - yy)))
    c.over(np.maximum(dark, c.x["strap"] > 0.5) * H, np.array([0.020, 0.019, 0.019]) * (0.7 + 0.6 * nz.fbm01(P, 40, 4, 0.6, 572))[:, None])
    stitch = smoothstep(0.0014, 0.0006, np.minimum(np.abs(ys - y0 - 0.0165), np.abs(ys - y1 + 0.0165))) * ((np.arctan2(xs, P[:, 2] - 0.52) * 26 % 1) < 0.62)
    c.over(stitch * H * (c.x["strap"] < 0.5) * 0.7, np.array([0.45, 0.43, 0.38]))
    for sg, txt, wid in ((-1, "DO NOT PET", 0.092), (1, "IN TRAINING", 0.092)):
        u = norm(np.array([0.62 * sg, 0, 0.78]))          # outward
        r_ = np.array([0, -1.0 * sg, 0]) * -1
        r_ = np.array([0, 1.0, 0]) if sg > 0 else np.array([0, -1.0, 0])     # reads left to right from outside
        up = norm(np.cross(u, r_)) if np.cross(u, r_)[2] > 0 else -norm(np.cross(u, r_))
        o = np.array([0, 0.5 * (y0 + y1), 0.520]) + u * 0.10
        d_ = P - o
        a_, b_ = d_ @ r_, d_ @ up
        side = (np.sum(N * u, -1) > 0.35) * h * (c.x["strap"] < 0.5)
        words = txt.rsplit(" ", 1)
        pw, ph = 0.0455, 0.0300
        pch = smoothstep(pw + 0.0012, pw, np.abs(a_)) * smoothstep(ph + 0.0012, ph, np.abs(b_)) * side
        c.over(pch, np.array([0.010, 0.010, 0.011]), rough=0.80)
        c.over(pch * np.maximum(smoothstep(pw - 0.0042, pw - 0.0030, np.abs(a_)), smoothstep(ph - 0.0042, ph - 0.0030, np.abs(b_))) * 0.9, np.array([0.50, 0.48, 0.42]))
        ab = 0.45 + 0.55 * smoothstep(-0.45, 0.0, nz.fbm(P, 80, 4, 0.65, 575 + sg))
        for w_, dz_, ww in ((words[0], 0.0120, 0.070 if sg < 0 else 0.022), (words[1], -0.0120, 0.042 if sg < 0 else 0.078)):
            t = decal(c, side > 0, text_mask(w_, 150, 0.05, 6), o + up * dz_, r_, up, ww)
            c.over(t * pch * ab, np.array([0.62, 0.60, 0.54]))
        c.relief_map(0.0012 * pch, H)
    # ---- the lead: 26 cm of it
    ld = c.mask("lead")
    nylon(c, ld, (0.022, 0.021, 0.021), 581, fade=0.25)
    zt = P[:, 2] - R.j("Lead")[2]
    end = smoothstep(-0.205, -0.262, zt + 0.02 * nz.fbm(P, 60, 3, 0.6, 582)) * ld
    c.over(end * 0.85, np.array([0.26, 0.23, 0.18]) * (0.6 + 0.8 * nz.fbm01(P * [1, 1, 0.1], 420, 2, 0.6, 583))[:, None])
    cast(c, c.mask("ring"), (0.34, 0.33, 0.31), 0.36, 584)
    grime(c, S * (1 - 0.7 * hook) * (1 - np.clip(1.4 * M, 0, 1)), 0.30, seed=591, ground=0.26, dust_amount=0.80, settle=0.16)
    for nm, am in (("harness", 0.42), ("girth", 0.42), ("lead", 0.35), ("ring", 0.20)):
        grime(c, fm(c, nm), am, seed=592, ground=0.1, dust_amount=0.45, settle=0.5)
    crowd.write_maps(c, double_sided=True, notes="Skitterer: six-legged hound from the kennels, still in its training harness; a snapped lead hangs on a bone of its own. The saturated green (g - max(r, b) > 0.35 in the picture) in the throat marks what should glow")


# ================================================================ spitter
@contextlib.contextmanager
def fluid(wet, dry):
    """Splashes and runs come out in these colours for as long as this lasts."""
    a = pt.WET, pt.DRY
    pt.WET, pt.DRY = np.asarray(wet, float), np.asarray(dry, float)
    try:
        yield
    finally:
        pt.WET, pt.DRY = a


def veins(P, freq, seed, warp_=0.010, thin=0.80):
    """Branching dark lines, two sizes."""
    a = smoothstep(thin, 0.96, nz.ridged(nz.warp(P, freq * 1.3, warp_, seed, 3), freq, 1, 0.5, seed + 1))
    b = smoothstep(thin + 0.05, 0.97, nz.ridged(nz.warp(P, freq * 2.8, warp_ * 0.5, seed + 2, 3), freq * 2.4, 1, 0.5, seed + 3))
    return np.clip(a + 0.6 * b, 0, 1)


def diamond(c, m, p0, e1, e2, v, H):
    """Hazard label, class 8. e1: to the right of the reader, e2: up."""
    P = c.P
    M = m.astype(float)
    a, b = (P - p0) @ e1 / H, (P - p0) @ e2 / H
    r = np.abs(a) + np.abs(b)
    c.alb[m] = np.array([0.62, 0.60, 0.54])
    c.rough[m] = 0.42
    low = smoothstep(-0.03, -0.05, b)
    c.over(low * M, np.array([0.014, 0.014, 0.015]))
    c.over(smoothstep(0.012, 0.004, np.abs(r - 0.90)) * M * (b > -0.04), np.array([0.014, 0.014, 0.015]))
    c.over(smoothstep(0.012, 0.004, np.abs(r - 0.90)) * M * low, np.array([0.60, 0.58, 0.52]))
    rot = lambda x, y, t: (np.cos(t) * x + np.sin(t) * y, -np.sin(t) * x + np.cos(t) * y)
    bar = lambda x, y, hx, hy, s=0.012: smoothstep(hx + s, hx - s, np.abs(x)) * smoothstep(hy + s, hy - s, np.abs(y))
    ink = np.zeros(len(P))
    for sg in (-1, 1):      # two glasses that are being emptied
        x, y = rot(a - 0.20 * sg, b - 0.53, 0.42 * sg)
        ink = np.maximum(ink, bar(x, y, 0.155, 0.045) - bar(x + 0.02 * sg, y - 0.004, 0.115, 0.017))
        for k, (dx, dy) in enumerate(((0.045, 0.38), (0.06, 0.30))):
            ink = np.maximum(ink, smoothstep(0.030, 0.014, np.hypot((a - (0.045 + 0.24 * (sg > 0) - 0.0) * 1.0 + (0.33 if sg < 0 else 0) - 0.02 * k), (b - dy) * 0.6)))
    ink = np.maximum(ink, bar(a + 0.24, b - 0.155, 0.19, 0.035) * (1 - smoothstep(0.055, 0.035, np.hypot(a + 0.27, b - 0.195))))     # what it does to iron
    ink = np.maximum(ink, bar(a - 0.26, b - 0.150, 0.15, 0.040) * (1 - smoothstep(0.050, 0.032, np.hypot(a - 0.24, b - 0.195))))  # and to a hand
    for k in range(3):
        ink = np.maximum(ink, bar(a - 0.44, b - 0.175 + 0.034 * k, 0.09, 0.011, 0.006))
    c.over(np.clip(ink, 0, 1) * M * (r < 0.86), np.array([0.014, 0.014, 0.015]))
    at = lambda y: p0 + e2 * y * H
    c.over(decal(c, m, text_mask("CORROSIVE", 150, 0.05, 6), at(-0.185), e1, e2, 1.26 * H) * 0.95, np.array([0.60, 0.58, 0.52]))
    c.over(decal(c, m, text_mask("8", 150, 0.06), at(-0.58), e1, e2, 0.20 * H) * 0.95, np.array([0.60, 0.58, 0.52]))
    scratches(c, M, 0.5, 741, (0.30, 0.29, 0.26), freq=70)
    for q in ((0, 0.90), (-0.90, 0), (0.90, 0)):       # staples
        d = np.hypot(a - q[0] * 0.93, b - q[1] * 0.93)
        c.over(bar(a - q[0] * 0.90, b - q[1] * 0.90, 0.070, 0.013, 0.006) * M, np.array([0.50, 0.49, 0.46]), rough=0.3, metal=1.0)
        c.over(smoothstep(0.16, 0.06, d) * 0.45 * M, np.array([0.10, 0.045, 0.020]), rough=0.8)
    return a, b


def paint_spitter():
    c = start("spitter", None)
    P, N, R = c.P, c.N0, c.d["extra"]["rig"]
    ex = c.d["extra"]
    sc = ex["sculpt"]
    S, m = fm(c, "skin"), c.mask("skin")
    X = {k: np.clip(c.x[k], 0, 1) * S for k in ("sac", "horn", "lid", "lip", "maw", "throat")}
    C, Fl = sc["mouth"]
    ax = Fl[:, 2]
    head = rw(c, "Head", "HeadLips") * S
    legs = rw(c, "*Arm", "Left*", "Right*") * S
    belly = smoothstep(0.62, 0.36, P[:, 2] - 0.22 * smoothstep(0.30, 0.62, P[:, 1])) * (1 - legs) * S * (1 - head)
    top = np.clip(0.95 * N[:, 2] + 0.55 * smoothstep(0.45, 0.95, P[:, 2]) - 0.25 - 0.9 * belly, -1, 1)
    alien_skin(c, m, base=(0.245, 0.212, 0.150), violet=(0.150, 0.092, 0.092), green=(0.128, 0.140, 0.072), pale=(0.420, 0.360, 0.250), dark=(0.042, 0.036, 0.024), seed=603, wet=0.40, back=0.92, veins=0.55, pebble=1.2, zoom=0.62, top=top)
    # warts: pale heads, dark feet
    f1, _, cell = nz.worley(nz.warp(P, 6, 0.02, 712), 11.5, 713)
    big = smoothstep(0.42, 0.10, f1 / (0.45 + 0.75 * cell)) * (cell < 0.62) * smoothstep(-0.1, 0.35, top) * (1 - X["sac"]) * S
    c.over(smoothstep(0.05, 0.4, big) * smoothstep(0.75, 0.4, big) * 0.55, np.array([0.050, 0.036, 0.024]))
    c.over(smoothstep(0.55, 0.95, big) * 0.75, np.array([0.340, 0.250, 0.130]), rough=0.30)
    k = c.cavity(5.0)
    c.over(np.clip(-k, 0, 1) ** 0.8 * 0.55 * S, np.array([0.070, 0.036, 0.030]), rough=0.30)
    c.over(np.clip(k, 0, 1) ** 0.8 * 0.30 * S * (1 - X["sac"]), np.array([0.380, 0.310, 0.205]))
    c.over(smoothstep(0.55, 0.15, c.ao) * S * 0.55, np.array([0.100, 0.040, 0.034]), rough=0.30)      # sore where fat lies on fat
    # stretched: silver marks that run up and down the belly
    an = np.arctan2(P[:, 0], P[:, 1] - 0.05)
    st = nz.fbm(np.stack([an * 1.1, P[:, 2] * 0.18, 0 * an], -1), 13, 3, 0.55, 611)
    c.over(belly * smoothstep(0.16, 0.42, st) * 0.45, np.array([0.450, 0.360, 0.290]), rough=0.28)
    c.relief_map(-0.0030 * smoothstep(0.16, 0.42, st) * belly, S)
    # ---- the filling shows through the belly
    where = belly * smoothstep(0.02, 0.42, P[:, 1] + 0.12 * nz.fbm(P, 5, 3, 0.55, 621))
    hot = np.linalg.norm((P - [0.02, 0.62, 0.40]) / [0.42, 0.46, 0.33], axis=1)
    thin = smoothstep(1.10, 0.15, hot + 0.42 * nz.fbm(nz.warp(P, 5, 0.06, 622), 4.6, 5, 0.58, 623))      # where the wall is thin
    lev = 0.640 + 0.010 * np.sin(P[:, 0] * 14 + 0.7)
    full = smoothstep(lev + 0.014, lev - 0.004, P[:, 2])
    lit = np.clip(where * thin * (0.12 + 0.88 * full), 0, 1)
    fat = nz.worley(nz.warp(P, 14, 0.012, 624), 21, 625)[0]                       # fat in lumps lets less through
    lit = lit * (0.62 + 0.38 * smoothstep(0.60, 0.20, fat)) * (0.70 + 0.50 * nz.fbm01(P, 12, 4, 0.6, 626))
    warm = c.alb * np.array([0.55, 0.80, 0.26])
    k = np.clip(where * full * 0.62 * smoothstep(1.5, 0.7, hot), 0, 1)[:, None]
    c.alb = c.alb * (1 - k) + warm * k
    c.over(lit * 0.90, np.stack([0.10 + 0.05 * lit, 0.20 + 0.40 * lit, 0.035 + 0.015 * lit], -1), rough=0.24)
    c.over(where * smoothstep(0.009, 0.003, np.abs(P[:, 2] - lev)) * (0.25 + 0.75 * thin) * 0.55, np.array([0.34, 0.52, 0.15]))
    v_ = np.clip(veins(P, 7.5, 627, 0.034, 0.88) + 0.7 * veins(P, 17, 631, 0.016, 0.88), 0, 1)
    c.over(where * v_ * 0.72, np.array([0.050, 0.032, 0.016]))
    c.over(where * full * smoothstep(0.34, 0.55, nz.fbm(P, 15, 3, 0.55, 628)) * 0.60, np.array([0.032, 0.046, 0.012]))      # things that float in it
    # ---- blisters: a skin, and in it what is left
    sx = np.array([x[:3] for x in sc["sacs"]], float)
    sr = np.array([x[3] for x in sc["sacs"]], float)
    dd = np.linalg.norm(P[:, None] - sx[None], axis=2) / sr
    own = dd.argmin(1)
    bright = np.array([0.95, 0.62, 0.85, 0.48, 0.90, 0.70, 0.12, 0.85, 0.55, 0.90, 0.35, 0.75, 0.15, 0.80, 0.50, 0.45])[own]
    fill = np.array([0.30, 0.05, 0.42, -0.05, 0.25, 0.30, -0.45, 0.35, 0.10, 0.35, -0.20, 0.30, -0.40, 0.4, 0.1, 0.0])[own]
    u = (P - sx[own]) / sr[own][:, None]
    B = smoothstep(0.35, 0.85, X["sac"])
    hide = np.array([0.150, 0.136, 0.052]) * (0.50 + 0.85 * nz.fbm01(nz.warp(P, 8, 0.03, 632), 9, 4, 0.6, 633))[:, None]
    c.over(B * 0.95, hide, rough=0.20)
    wet = smoothstep(fill + 0.62, fill - 0.42, u[:, 2] + 0.30 * nz.fbm(P, 5, 3, 0.55, 634))      # light spreads in the skin above what is in it
    core = smoothstep(-0.75, 0.05, u[:, 2]) * (0.35 + 0.65 * smoothstep(-0.30, 0.40, nz.fbm(nz.warp(P, 6, 0.04, 635), 6.5, 4, 0.58, 636)))
    g = B * wet * core * bright
    c.over(B * smoothstep(0.0, 0.7, wet) * 0.70, np.stack([0.062 + 0.04 * bright, 0.110 + 0.10 * bright, 0.020 + 0 * bright], -1) * (0.7 + 0.6 * nz.fbm01(P, 13, 4, 0.6, 637))[:, None])
    c.over(np.clip(g ** 1.3 * 1.15, 0, 0.95), GLOW * (0.36 + 0.44 * g + 0.20 * nz.fbm(P, 22, 3, 0.6, 638))[:, None], rough=0.14)
    c.over(B * smoothstep(0.050, 0.012, np.abs(u[:, 2] + 0.04 * nz.fbm(P, 6, 2, 0.5, 634) - fill)) * bright * 0.30, np.array([0.30, 0.44, 0.12]))
    c.over(B * np.clip(veins(P, 13, 639, 0.018, 0.88) + 0.8 * veins(P, 31, 643, 0.008, 0.90), 0, 1) * 0.70, np.array([0.070, 0.024, 0.014]))
    f1, _, cell = nz.worley(P, 55, 644)
    c.over(B * smoothstep(0.30, 0.16, f1) * (cell < 0.30) * 0.55, np.array([0.340, 0.270, 0.120]))
    c.over(smoothstep(0.05, 0.40, X["sac"]) * smoothstep(0.90, 0.50, X["sac"]) * 0.80, np.array([0.145, 0.045, 0.034]) * (0.7 + 0.6 * nz.fbm01(P, 30, 3, 0.6, 645))[:, None], rough=0.28)   # raw collar
    c.over(B * np.clip(-c.cavity(6.0), 0, 1) * 0.5, np.array([0.040, 0.026, 0.014]))
    c.rough = np.where(B > 0.5, c.rough + 0.07 * nz.fbm(P, 24, 3, 0.6, 646), c.rough)
    # ---- mouth
    rel = (P - C) @ Fl
    rr = np.hypot(rel[:, 0], rel[:, 1])
    lips = X["lip"] * smoothstep(-0.05, -0.01, rel[:, 2])
    c.over(lips * 0.80, np.array([0.105, 0.040, 0.044]) * (0.65 + 0.7 * nz.fbm01(P, 22, 4, 0.6, 641))[:, None], rough=0.26)
    creases(c, lips * 0.8, np.cross(ax, norm(rel @ Fl.T + 1e-9)), 60, 0.0030, 642, 0.45)
    inside = X["maw"]
    c.over(inside * 0.95, np.array([0.150, 0.034, 0.040]) * (0.6 + 0.7 * nz.fbm01(P, 26, 3, 0.6, 643))[:, None], rough=0.16)
    deep = smoothstep(0.005, -0.125, rel[:, 2] + 0.05 * nz.fbm(P, 16, 3, 0.6, 644))
    c.over(inside * deep, GLOW * (0.60 + 0.45 * nz.fbm01(P, 26, 3, 0.6, 645))[:, None], rough=0.11)
    c.ao = np.maximum(c.ao, inside * deep)
    T = X["throat"] * (1 - lips)
    r = np.linalg.norm((P - [0, 0.60, 0.79]) / [0.17, 0.14, 0.14], axis=1)
    t_ = T * smoothstep(1.15, 0.45, r + 0.3 * nz.fbm(P, 9, 3, 0.6, 646))
    c.over(t_ * 0.62, np.array([0.17, 0.33, 0.06]) * (0.7 + 0.5 * nz.fbm01(P, 14, 3, 0.6, 647))[:, None], rough=0.22)
    c.over(t_ * veins(P, 13, 648, 0.016) * 0.75, np.array([0.050, 0.028, 0.014]))
    # ---- eyes
    d = np.min([np.linalg.norm(((P - e) @ F) / (np.array(sc["dims"]) * [1.0, 1.0, 1.7]), axis=1) for e, F in sc["eyes"].values()], 0)
    c.over(smoothstep(1.9, 1.05, d + 0.25 * nz.fbm(P, 18, 3, 0.6, 651)) * 0.75 * S, np.array([0.045, 0.024, 0.022]), rough=0.28)
    c.over(smoothstep(1.17, 1.03, d) * 0.85 * S, np.array([0.085, 0.018, 0.014]), rough=0.18)
    e_ = c.mask("eyes")
    c.alb[e_] = np.array([0.0055, 0.0050, 0.0040]) * (0.8 + 0.5 * nz.fbm01(P[e_], 40, 3, 0.5, 652))[:, None]
    c.rough[e_] = 0.075 + 0.05 * nz.fbm01(P[e_], 40, 3, 0.5, 653)
    c.ao[e_] = np.maximum(c.ao[e_], 0.85)
    teeth_paint(c, P[m][::2], L=0.036, seed=655)
    # ---- it does not hold it well: burnt runs down from the mouth and under the tap
    front = S * smoothstep(0.05, 0.35, N[:, 1]) * (1 - inside) * (1 - B)
    low = C - Fl[:, 1] * np.sign(Fl[2, 1]) * 0.165
    lip = [(low[0] - 0.085, low[2] + 0.030), (low[0], low[2] - 0.004), (low[0] + 0.085, low[2] + 0.030)]
    tapq, tw, th = ex["tap"]
    drop = [(tapq[0] - 0.012, tapq[2] - 0.045), (tapq[0] + 0.012, tapq[2] - 0.045)]
    with fluid((0.060, 0.028, 0.016), (0.022, 0.012, 0.008)):       # skin it has already been through
        pt.runs(c, lip, 9, (0.0070, 0.0130), (0.06, 0.42), 661, front, dry=0.6, wobble=0.016, pool=0.5)
        pt.runs(c, drop, 3, (0.0080, 0.0130), (0.05, 0.20), 662, front, dry=0.6, wobble=0.012, pool=0.0)
    with fluid(GLOW * 0.62, (0.070, 0.200, 0.030)):
        pt.runs(c, lip, 9, (0.0022, 0.0046), (0.05, 0.36), 661, front, dry=0.25, wobble=0.016, pool=0.15)
        pt.runs(c, drop, 3, (0.0026, 0.0046), (0.04, 0.17), 662, front, dry=0.25, wobble=0.012, pool=0.0)
    # ---- claws
    horn(c, smoothstep(0.35, 0.75, X["horn"]), axes(c), 671)
    c.over(smoothstep(0.35, 0.75, X["horn"]) * 0.85, np.array([0.030, 0.023, 0.018]) * (0.6 + 0.9 * nz.fbm01(P, 60, 3, 0.6, 672))[:, None], rough=0.28)
    # ---- a measuring jug: somebody drew the scale by hand
    ink = np.zeros(len(P))
    F_ = S * smoothstep(0.15, 0.4, N[:, 1]) * (1 - legs)
    zs = {0.270: "50", 0.370: "100", 0.470: "150", 0.570: "200", 0.670: "250"}
    x0 = -0.020
    wob = 0.004 * nz.fbm(P, 9, 2, 0.5, 681)
    for z_ in np.arange(0.245, 0.70, 0.025):
        z0 = z_ + 0.0
        long = any(abs(z0 - q) < 0.002 for q in zs)
        ink = np.maximum(ink, smoothstep(0.0042, 0.0024, np.abs(P[:, 2] - z0 + wob)) * (P[:, 0] < x0 + 0.004) * (P[:, 0] > x0 - (0.060 if long else 0.030) + 2 * wob))
    ink = np.maximum(ink, smoothstep(0.0040, 0.0022, np.abs(P[:, 0] - x0 + wob)) * (P[:, 2] > 0.240) * (P[:, 2] < 0.700))
    for z_, tx in zs.items():
        ink = np.maximum(ink, decal(c, m, text_mask(tx, 150, 0.04, 6), (x0 + 0.050, 0.6, z_), (-1, 0, 0.03), (0, 0, 1), 0.027 * len(tx), (0, 1, 0)))
    rub = 0.55 + 0.45 * smoothstep(-0.35, 0.10, nz.fbm(P, 26, 4, 0.65, 682))
    c.over(ink * F_ * rub * 0.92, np.array([0.010, 0.010, 0.014]), rough=0.45)
    z_ = 0.500
    red = smoothstep(0.0062, 0.0042, np.abs(P[:, 2] - z_ + 1.5 * wob)) * (np.abs(P[:, 0] + 0.02) < 0.150)
    red = np.maximum(red, decal(c, m, text_mask("MAX", 150, 0.09, 10), (0.118, 0.6, z_ + 0.034), (-1, 0, 0.05), (0, 0, 1), 0.112, (0, 1, 0)))
    c.over(red * F_ * (0.65 + 0.35 * rub), np.array([0.300, 0.008, 0.006]), rough=0.40)
    # ---- fittings
    w_ = c.mask("strap")
    nylon(c, w_, (0.330, 0.105, 0.016), 691, fade=0.35)
    s_ = np.minimum.reduce([np.abs(np.abs((P - np.asarray(o)) @ norm(np.asarray(n_, float))) - 0.021) for o, n_ in sc["straps"]])
    c.over(smoothstep(0.0040, 0.0022, s_) * w_ * 0.65, np.array([0.030, 0.026, 0.024]))
    with fluid(GLOW * 0.6, (0.020, 0.012, 0.008)):
        for k_, (o, n_) in enumerate(sc["straps"]):
            splash(c, np.asarray(o) + [0.30 - 0.5 * k_, 0, 0.42], 0.10, 0.9, 695 + k_, only=fm(c, "strap", "metal"), dry=0.75)
    mt = c.mask("metal")
    cast(c, mt, (0.300, 0.290, 0.265), 0.42, 701, 0.8)
    rust(c, mt.astype(float), 0.50, 702, 22)
    diamond(c, c.mask("sign"), *ex["sign"])
    with fluid(GLOW * 0.75, (0.10, 0.36, 0.045)):
        splash(c, ex["sign"][0] - ex["sign"][2] * 0.115, 0.045, 0.95, 711, only=fm(c, "sign"), dry=0.25)
    tp = c.mask("tap")
    cast(c, tp, (0.420, 0.250, 0.090), 0.34, 721, 0.7)
    c.over(tp * smoothstep(0.0, 0.45, nz.fbm(P, 30, 4, 0.6, 722) - 0.2 + 0.6 * np.clip(1 - c.ao, 0, 1)) * 0.75, np.array([0.060, 0.170, 0.115]), rough=0.8, metal=0.1)
    c.over(tp * smoothstep(0.35, 0.9, np.abs((P - tapq) @ np.cross(th, [0, 0, 1.0])) / 0.036) * (P[:, 2] > tapq[2] + 0.030), np.array([0.250, 0.012, 0.010]), rough=0.45, metal=0.0)
    # ---- the desert it is dragged through
    keep = np.clip(np.maximum.reduce([B, inside, where * 0.8]), 0, 1)
    grime(c, S * (1 - 0.85 * keep), 0.34, seed=731, ground=0.30, dust_amount=0.95, settle=0.10)
    c.over(S * smoothstep(0.20, 0.10, P[:, 2] + 0.05 * nz.fbm(P, 9, 4, 0.6, 733)) * (1 - legs) * 0.55, DUST * 0.7, rough=0.95)
    for nm, am in (("strap", 0.42), ("metal", 0.30), ("tap", 0.15), ("sign", 0.18)):
        grime(c, fm(c, nm), am, seed=732, ground=0.1, dust_amount=0.35, settle=0.4)
    crowd.write_maps(c, double_sided=True, notes="Spitter: walking acid tank, strapped down, labelled and filled above the mark. The saturated green (g - max(r, b) > 0.35 in the picture) in blisters, belly and throat marks what should glow; the bone Throat swells before it lets go")


if __name__ == "__main__":
    for i in sys.argv[1:]:
        t = time.time()
        globals()["paint_" + i]()
        print(i, "painted in %.0fs" % (time.time() - t))
