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


# ================================================================ roach
FLOOR_DUST = np.array([.300, .278, .245])


def tint_mix(a, k, col):
    k = np.clip(k, 0, 1)[:, None]
    return a * (1 - k) + np.asarray(col, float) * k


def chitin(c, m, dark, mid_, light, seed, freq=9.0, rough=.24, pores=1.0):
    """Horn of an insect: a coat of varnish over a colour that lies deeper in some places than in others. m: 0..1."""
    P = c.P
    q = nz.warp(P, freq * .8, .05 * 9 / freq, seed)
    n = nz.fbm01(q, freq, 5, .58, seed + 1)
    a = np.asarray(mid_, float) * np.ones((len(P), 1))
    a = tint_mix(a, smoothstep(.50, .22, n) * .85, dark)
    a = tint_mix(a, smoothstep(.54, .82, n) * .75, light)
    a = a * (.86 + .28 * nz.fbm01(P, 70, 3, .6, seed + 2))[:, None]
    c.alb = c.alb * (1 - m[:, None]) + a * m[:, None]
    c.rough = c.rough * (1 - m) + (rough + .10 * nz.fbm(P, 14, 4, .6, seed + 3) + .05 * nz.fbm01(P, 120, 2, .5, seed + 4)) * m
    if pores:
        c.relief(lambda p: -.00035 * pores * smoothstep(.36, .10, nz.worley(p, 105, seed + 5)[0]) + .00030 * pores * nz.fbm(p, 60, 3, .55, seed + 6), m)


def edges_dark(c, m, col, amount=.8):
    """What every plate has: a dark hem where it ends and dirt behind it, a light line on its crest."""
    k = c.cavity(2.2)
    c.over(np.clip(-k, 0, 1) ** .7 * amount * m, col, rough=.42)
    c.over(np.clip(k, 0, 1) ** .8 * .35 * amount * m, np.clip(np.asarray(col) * 6 + .03, 0, .5))


def hairs(c, on, n, seed, length=(.10, .30), width=.0012, col=(.30, .27, .23)):
    """Hairs and threads that lie on it."""
    from scipy.spatial import cKDTree as KD
    g = np.random.default_rng(seed)
    ix = np.nonzero(on > .5)[0]
    t = KD(c.P[ix])
    a = np.zeros(len(c.P))
    for i in range(n):
        o = ix[g.integers(len(ix))]
        nn, p = c.N0[o], c.P[o]
        d = norm(np.cross(nn, g.normal(size=3)))
        w, L, bend = width * g.uniform(.7, 1.3), g.uniform(*length), g.uniform(-9, 9)
        s = 0
        while s < L:
            k = ix[t.query_ball_point(p, .012)]
            if not len(k):
                break
            j = k[np.argmin(np.linalg.norm(c.P[k] - p, axis=1))]
            nn = c.N0[j]
            d = norm(d - d @ nn * nn)
            r = np.linalg.norm(np.cross(c.P[k] - p, d), axis=1)
            along_ = np.abs((c.P[k] - p) @ d)
            a[k] = np.maximum(a[k], smoothstep(w * 1.7, w * .5, r) * (along_ < .005))
            p = c.P[j] + (p - c.P[j]) @ d * d + d * .004
            bend += g.normal() * 3
            x = np.cross(nn, d)
            d = norm(d + x * bend * .004)
            s += .004
    c.over(a * .85, col, rough=.55)
    return a


def paint_roach():
    from beast_geo_shapes import roach_rings
    c = start("roach", None)
    P, N, R = c.P, c.N0, c.d["extra"]["rig"]
    S, SH, WI, UN, FA, FE, BI, SP = (fm(c, k) for k in ("skin", "shield", "wings", "under", "fans", "feelers", "bits", "spines"))
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    head, limb_, coxa = rw(c, "Head", "HeadMouth") * S, np.clip(c.x["limb"], 0, 1) * S, np.clip(c.x["coxa"], 0, 1) * S
    trunk = np.clip(S - head - limb_ - coxa, 0, 1)
    # ---- the body: dark mahogany, lighter where it is thin
    chitin(c, S, (.050, .014, .006), (.150, .044, .014), (.300, .110, .034), 801, 8, .25)
    chitin(c, limb_, (.075, .021, .008), (.205, .066, .019), (.340, .135, .042), 811, 11, .27)
    ax = axes(c)
    lens_ = np.zeros(len(P))
    for s, m in (("Left", -1), ("Right", 1)):
        for u_, l_, f_ in (("UpperArm", "LowerArm", "Hand"), ("MidUpper", "MidLower", "MidTip"), ("UpperLeg", "LowerLeg", "Foot")):
            for b_, k0, k1 in ((u_, .80, 1.0), (l_, .72, 1.02)):
                a, e = R.j(s + b_), R.t(s + b_) - R.j(s + b_)
                q = np.sum((P - a) * e, -1) / (e @ e)
                w = rw(c, s + b_) * limb_
                c.over(w * smoothstep(k0, k1, q + .05 * nz.fbm(P, 30, 3, .6, 812)) * .72, np.array([.040, .011, .006]))
                c.over(w * smoothstep(.10, .0, q) * .62, np.array([.036, .010, .006]))
            c.over(rw(c, s + f_) * limb_ * .45, np.array([.270, .110, .038]))
            for k in (.0, .46, .62, .74, .83):        # joints of the foot
                a, e = R.j(s + f_), R.t(s + f_) - R.j(s + f_)
                q = np.sum((P - a) * e, -1) / (e @ e)
                c.over(rw(c, s + f_) * limb_ * smoothstep(.040, .012, np.abs(q - k)) * .65, np.array([.036, .012, .007]))
    fib = nz.fbm(P - np.sum(P * ax, -1, keepdims=True) * ax * .93, 80, 3, .6, 813)
    c.over(limb_ * smoothstep(.12, .5, fib) * .30, np.array([.050, .015, .007]))
    c.relief_map(.0007 * fib * limb_, limb_)
    # soft skin at the joints and between the plates
    f, on, k = roach_rings(P)
    belly = trunk * on * smoothstep(.10, .02, y)
    c.over(belly * smoothstep(.62, .97, f) * .70, np.array([.045, .013, .006]))
    c.over(belly * smoothstep(.55, .15, f) * smoothstep(.0, .10, f) * .30 * (N[:, 2] < .2), np.array([.310, .120, .038]))
    c.over(belly * np.maximum(smoothstep(.985, 1.0, f), smoothstep(.055, .015, f)) * .85, np.array([.430, .290, .150]), rough=.45)
    side = np.exp(-((np.abs(x) - .225) / .030) ** 2) * belly * (N[:, 2] < .2)
    c.over(side * smoothstep(-.1, .3, nz.fbm(P, 16, 3, .6, 815)) * .5, np.array([.040, .012, .006]))
    spir = np.zeros(len(P))        # breathing holes along the sides
    c.over(np.clip(S * coxa * smoothstep(.0, .5, nz.fbm(P, 12, 4, .6, 816)) * .35, 0, 1), np.array([.330, .150, .050]))
    edges_dark(c, S * (1 - .3 * limb_), np.array([.020, .008, .005]), .75)
    # ---- face
    c.over(head * smoothstep(.36, .43, z) * .55, np.array([.042, .012, .006]))
    c.over(head * smoothstep(.275, .225, z + .02 * nz.fbm(P, 20, 3, .6, 821)) * .70, np.array([.350, .165, .058]) * (.7 + .6 * nz.fbm01(P, 30, 3, .6, 822))[:, None])
    jaw = head * smoothstep(.030, .020, np.abs(z - .180)) * (y > .835)
    c.over(jaw * .85, np.array([.022, .009, .006]), rough=.22)
    for m in (-1, 1):
        o = np.linalg.norm((P - [.036 * m, .868, .392]) / [.012, .03, .014], axis=1)       # two eyes it had left over
        c.over(smoothstep(1.35, .9, o) * head, np.array([.52, .40, .20]), rough=.2)
    E_ = np.clip(c.x["eye"], 0, 1) * S
    eye = smoothstep(.35, .65, E_)
    c.over(smoothstep(.02, .30, E_) * (1 - eye) * .8, np.array([.30, .15, .05]))
    f1, f2, cell = nz.worley(P, 150, 823)
    c.over(eye, np.array([.0065, .0050, .0048]) * (.7 + .7 * cell)[:, None], rough=.13)
    c.relief(lambda p: .0010 * smoothstep(.55, .10, nz.worley(p, 150, 823)[0]), eye)
    c.ao = np.where(eye > .5, np.maximum(c.ao, .7), c.ao)
    # ---- the shield: a pale hem round a dark stain
    q = nz.warp(P, 9, .035, 831)
    a = np.minimum(np.hypot((np.abs(q[:, 0]) - .105) / .122, (q[:, 1] - .600) / .142), np.hypot(q[:, 0] / .150, (q[:, 1] - .500) / .085))
    rimr = np.hypot(x / .318, (y - .575) / np.where(y > .575, .243, .217))
    chitin(c, SH, (.250, .100, .030), (.390, .190, .060), (.500, .285, .110), 832, 7, .18, .8)
    c.over(SH * smoothstep(1.55, 1.05, a + .10 * nz.fbm(P, 16, 3, .6, 833)) * .55, np.array([.190, .062, .018]))
    c.over(SH * smoothstep(1.16, .98, a + .10 * nz.fbm(P, 26, 4, .6, 833)) * .97, np.array([.046, .012, .006]) * (.7 + .6 * nz.fbm01(P, 18, 4, .6, 834))[:, None])
    c.over(SH * smoothstep(.030, .0, np.abs(x) + .012 * nz.fbm(P, 20, 3, .6, 835)) * smoothstep(1.15, .7, a) * .50, np.array([.260, .095, .028]))
    c.over(SH * smoothstep(.945, .985, rimr) * .75, np.array([.075, .024, .010]))
    scar = np.exp(-((np.hypot((np.abs(x) - .075) / .045, (y - .575) / .085) - 1) / .13) ** 2) * (np.abs(x) > .05)
    c.relief_map(-.0022 * scar * SH, SH)
    c.over(SH * scar * .35, np.array([.020, .007, .005]))
    # ---- fore wings: leather with veins, honey where the light gets through
    u, v = np.clip(c.x["wu"], 0, 1), np.clip(c.x["wv"], 0, 1)
    wd = .33 * smoothstep(1.12, .55, v) + .03          # metres across
    chitin(c, WI, (.062, .015, .006), (.140, .036, .011), (.215, .064, .018), 841, 7, .22, 0)
    c.over(WI * smoothstep(.62, 1.0, u) * .60, np.array([.360, .140, .038]))
    c.over(WI * smoothstep(.55, 1.0, v) * .40, np.array([.265, .088, .025]))
    c.over(WI * smoothstep(.16, .0, v) * .65, np.array([.055, .016, .007]))
    rad = np.interp(v, [0, .2, .4, .7, .9, 1], [.50, .66, .74, .72, .66, .55])      # the strong vein
    cla = np.interp(v, [0, .1, .2, .3, .38, 1], [.38, .37, .32, .21, .02, -.5])     # the seam of the inner field
    line = lambda d, w: smoothstep(w * 1.5, w * .4, np.abs(d))
    vein = line((u - rad) * wd, .0034)
    outer, inner = (u > rad), (u < rad) & (u > cla)
    t1 = (v * 1.35 - (u - rad) * wd * 1.15 / .33 * .62) / .040 + .5
    vein = np.maximum(vein, outer * line((t1 - np.round(t1)) * .040 * .85, .0016) * .85)
    n_ = 8.0
    t2 = (u - cla) / np.maximum(rad - cla, .05) * n_ + .35 * nz.fbm(P * [1, .25, 1], 12, 2, .5, 842)
    t2 = t2 + smoothstep(.45, .55, v) * 0
    vein = np.maximum(vein, inner * line((t2 - np.round(t2)) * wd * np.maximum(rad - cla, .05) / n_, .0016) * .9)
    t3 = (u + v * .55) * 11
    vein = np.maximum(vein, (u < cla) * line((t3 - np.round(t3)) * .028, .0014) * .8)
    f1, f2, _ = nz.worley(P * [1, .55, 1], 58, 843)
    net = smoothstep(.10, .02, f2 - f1) * .55                 # cross veins
    seam = line((u - cla) * wd, .0040) * (v < .40)
    c.over(WI * net * .36, np.array([.270, .090, .027]))
    c.over(WI * vein * .58, np.array([.310, .108, .032]))
    c.over(WI * seam * .85, np.array([.024, .009, .005]))
    c.relief_map((.0013 * vein + .0005 * net - .0022 * seam) * WI, WI)
    c.over(WI * smoothstep(.965, 1.0, np.abs(2 * u - 1)) * .5, np.array([.060, .020, .009]))
    # ---- what is under them
    chitin(c, UN, (.055, .017, .008), (.150, .050, .017), (.240, .090, .030), 851, 8, .40, 0)
    c.over(UN * vein * .4, np.array([.045, .015, .008]))
    c.alb = np.where(FA[:, None] > 0, np.array([.330, .215, .100]) * (.75 + .5 * nz.fbm01(P, 10, 4, .6, 861))[:, None], c.alb)
    c.rough = np.where(FA > 0, .30 + .10 * nz.fbm01(P, 30, 3, .6, 862), c.rough)
    rib, out_ = u * 8, v
    wv_ = np.maximum(line((rib - np.round(rib)) * .055 * (out_ + .25), .0040), line(((rib + .5) - np.round(rib + .5)) * .055 * (out_ + .25), .0022) * .7)
    c.over(FA * wv_ * .85, np.array([.070, .026, .012]))
    c.over(FA * smoothstep(.10, .03, f2 - f1) * .45, np.array([.120, .055, .024]))
    c.over(FA * smoothstep(.16, .0, u) * .55, np.array([.150, .052, .018]))
    c.over(FA * smoothstep(.95, 1.0, out_) * .5, np.array([.09, .04, .02]))
    c.relief_map(.0016 * wv_ * FA, FA)
    c.ao = np.where(FA > 0, 1.0, c.ao)
    c.ao = np.where((UN > 0) | (WI > 0), np.maximum(c.ao, .55), c.ao)
    c.ao = np.where((trunk > .5) & (z > .33), np.maximum(c.ao, .45), c.ao)
    # ---- feelers: two hundred little barrels
    from beast_geo_shapes import smooth_path
    if FE.any():
        path = np.concatenate([smooth_path(c.d["extra"]["sculpt"]["feeler"], 700) * [m, 1, 1] for m in (-1, 1)])
        _, i = cKDTree(path).query(P[FE > 0])
        s = np.zeros(len(P))
        s[FE > 0] = (i % 700) / 699.0
        L_ = np.linalg.norm(np.diff(path[:700], axis=0), axis=1).sum()
        chitin(c, FE, (.075, .022, .009), (.180, .062, .020), (.300, .125, .042), 871, 9, .42, 0)
        c.over(FE * smoothstep(.45, 1.0, s) * .5, np.array([.330, .160, .062]))
        q = s * L_ / .0125
        ring = smoothstep(.30, .05, np.abs(q - np.round(q))) * (s > .03)
        c.over(FE * ring * .65, np.array([.028, .010, .006]))
        c.relief_map(-.0010 * ring * FE, FE)
    # ---- prongs, palps, spines
    chitin(c, BI, (.090, .028, .010), (.230, .085, .025), (.380, .185, .066), 881, 14, .33, .6)
    q = (y + 1.02) / .0245
    ring = smoothstep(.22, .06, np.abs(q - np.round(q))) * (y < -.78)
    c.over(BI * ring * .75, np.array([.026, .010, .006]))
    c.relief_map(-.0024 * ring * BI, BI)
    c.over(BI * (y > .5) * .55, np.array([.420, .230, .095]))
    chitin(c, SP, (.030, .010, .006), (.075, .024, .010), (.190, .070, .022), 891, 40, .30, 0)
    d_, _ = cKDTree(P[S > 0][::2]).query(P[SP > 0])
    q = np.zeros(len(P))
    q[SP > 0] = d_
    c.over(SP * smoothstep(.020, .002, q) * .75, np.array([.330, .135, .042]))
    c.ao = np.where((SP > 0) | (FE > 0), np.maximum(c.ao, .75), c.ao)
    # ---- last swept in 2009
    shell = np.clip(SH + WI, 0, 1)
    smear = smoothstep(.02, .42, nz.fbm(nz.warp(P * [1, .45, 1], 9, .05, 901), 9, 5, .64, 902)) * smoothstep(.35, .9, N[:, 2])
    c.over(shell * smear * .24, np.array([.300, .240, .175]) * .8, rough=.60)
    c.over(np.clip(shell * np.clip(-c.cavity(2.5), 0, 1) * .6 + WI * smoothstep(.10, .02, v) * .45, 0, 1), FLOOR_DUST * .55, rough=.85)
    sc = scratches(c, shell, 46, 903, (.04, .17), .0010)
    c.over(sc * .55, np.array([.340, .210, .120]), rough=.55)
    c.relief_map(-.0006 * sc, shell)
    dirt = np.array([.052, .046, .038])
    grime(c, S * (1 - .9 * eye), .26, seed=905, ground=.24, dust_amount=.46, settle=.35, col=dirt, dust=FLOOR_DUST)
    # plates of the flanks
    fl = trunk * (1 - on * smoothstep(.10, .02, y)) * (N[:, 2] < .75)
    gr = np.zeros(len(P))
    for y0 in (.075, .235, .425, .590):
        gr = np.maximum(gr, smoothstep(.0060, .0018, np.abs(y - y0 - .55 * (z - .30) + .010 * nz.fbm(P, 9, 2, .5, 908))))
    gr = np.maximum(gr, smoothstep(.0050, .0015, np.abs(z - .338 - .010 * np.sin(y * 21))) * (y > .02))
    c.over(gr * fl * .9, np.array([.018, .008, .005]), rough=.5)
    c.relief_map(-.0030 * gr * fl, S)
    grime(c, shell, .14, seed=906, ground=.1, dust_amount=.30, settle=.6, col=dirt, dust=np.array([.300, .245, .185]))
    grime(c, np.clip(FE + BI + SP, 0, 1), .22, seed=907, ground=.12, dust_amount=.45, settle=.4, col=dirt, dust=FLOOR_DUST)
    hairs(c, shell, 5, 911, (.12, .34), .0013, (.42, .39, .34))
    foot = rw(c, "LeftHand", "RightHand", "LeftMidTip", "RightMidTip", "LeftFoot", "RightFoot") * S
    c.over(foot * smoothstep(-.1, .35, nz.fbm(P, 34, 4, .65, 912)) * smoothstep(.09, .02, z) * .55, FLOOR_DUST * .8, rough=.96)
    crowd.write_maps(c, double_sided=True, notes="Cockroach. The bone Fans is the pair of hind wings: modelled wide open, folded to nothing by its scale track in every clip but jump and attack")


# ================================================================ spider
def pelt(c, m, ax, base, light, dark, seed, freq=70, depth=.0010, clump=.5, rough=.70):
    """Short stiff hair that lies along ax: strands in the colour and in the relief. m: 0..1."""
    P = c.P
    q = P - np.sum(P * ax, -1, keepdims=True) * ax * .90
    q = nz.warp(q, 14, .008, seed, 2)
    a, b = nz.fbm(q, freq, 3, .62, seed + 1), nz.fbm(q, freq * .28, 3, .6, seed + 2)
    k = a + clump * b
    col_ = np.asarray(base, float) * (.80 + .42 * nz.fbm01(P, 7, 4, .6, seed + 3))[:, None]
    col_ = tint_mix(col_, smoothstep(.08, .50, k) * .62, light)
    col_ = tint_mix(col_, smoothstep(-.08, -.50, k) * .72, dark)
    c.alb = c.alb * (1 - m[:, None]) + col_ * m[:, None]
    c.rough = c.rough * (1 - m) + np.clip(rough - .16 * smoothstep(.05, .4, k), .3, 1) * m
    c.relief_map((depth * a + depth * 1.6 * b) * m, m)
    return k


def paint_spider():
    c = start("spider", None)
    P, N, R = c.P, c.N0, c.d["extra"]["rig"]
    S, SI, TO, SP = (fm(c, k) for k in ("skin", "silk", "toy", "spines"))
    X = {k: np.clip(c.x[k], 0, 1) * S for k in ("eye", "limb", "fang", "jaw", "palp")}
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ab = rw(c, "Abdomen") * S
    front = np.clip(S - ab - X["limb"] - X["jaw"] - X["palp"], 0, 1)
    ax = axes(c)
    back = norm(np.stack([.35 * x, -1 + 0 * x, -.35 * smoothstep(-.55, -.85, y)], -1))
    lie = np.where((ab > .5)[:, None], back, ax)
    away = norm(np.stack([x, y - .17, 0 * x], -1) + [0, -1e-4, 0])
    lie = np.where((front > .5)[:, None], away, lie)
    base, light, dark = np.array([.092, .056, .032]), np.array([.330, .225, .125]), np.array([.022, .013, .009])
    k = pelt(c, S, lie, base, light, dark, 1001, 75, .0011)
    wob = nz.fbm(nz.warp(P, 12, .03, 1005), 13, 4, .6, 1006)
    hairy = .75 + .5 * smoothstep(-.4, .4, k)
    # ---- front body: a pale stripe, pale edges, dark rays between
    top = front * smoothstep(-.05, .35, N[:, 2])
    w = np.interp(y, [-.03, .05, .17, .30, .45, .58], [.020, .034, .058, .088, .072, .058])
    half = np.interp(y, [-.03, .05, .15, .275, .385, .475, .59], [.08, .185, .236, .243, .210, .162, .09])
    c.over(top * .70, np.array([.040, .023, .014]) * hairy[:, None])
    c.over(top * smoothstep(1.25, .80, np.abs(x) / w + .5 * wob) * .85, np.array([.340, .225, .118]) * hairy[:, None])
    c.over(top * smoothstep(.78, .90, np.abs(x) / half + .10 * wob) * smoothstep(1.02, .95, np.abs(x) / half) * .72, np.array([.300, .200, .110]) * hairy[:, None])
    a, r = np.arctan2(np.abs(x), y - .175), np.hypot(x, y - .175)
    ray = np.zeros(len(P))
    for a0 in (.62, 1.18, 1.75, 2.35):
        ray = np.maximum(ray, np.exp(-((a - a0) * r / .015) ** 2))
    c.over(top * ray * smoothstep(.02, .06, r) * smoothstep(.25, .13, r) * .85, np.array([.014, .009, .007]))
    under = front * smoothstep(.0, -.4, N[:, 2])
    c.over(under * .65, np.array([.050, .028, .018]))
    c.over(under * smoothstep(.040, .018, np.abs(x) + .015 * wob) * .60, np.array([.260, .170, .095]))
    # ---- hind body
    up = ab * smoothstep(.55, .66, z)
    c.over(up * .55, np.array([.046, .029, .019]) * hairy[:, None])
    spots = smoothstep(.02, .30, nz.fbm(nz.warp(P * [1, .8, 1], 10, .05, 1011), 13, 4, .62, 1012))
    c.over(ab * spots * .50 * smoothstep(.40, .60, z), np.array([.290, .200, .112]) * hairy[:, None])
    lance = np.abs(x) + .014 * wob - np.interp(y, [-.43, -.38, -.27, -.17, -.08], [.0, .024, .050, .034, .040])
    c.over(up * smoothstep(.045, .012, lance) * .88, np.array([.017, .011, .008]))
    c.over(up * smoothstep(.006, -.012, lance) * (y > -.45) * .82, np.array([.360, .245, .135]) * hairy[:, None])
    for i, (y0, wd) in enumerate(((-.455, .165), (-.545, .175), (-.625, .150), (-.695, .115), (-.750, .080))):
        d = y - y0 + .62 * np.abs(x) - .018 * wob
        arm = smoothstep(wd, wd * .72, np.abs(x) + .02 * wob)
        c.over(up * smoothstep(.034, .012, np.abs(d - .030)) * arm * .80, np.array([.014, .009, .007]))
        c.over(up * smoothstep(.022, .008, np.abs(d)) * arm * .88, np.array([.400, .280, .155]) * hairy[:, None])
    c.over(ab * smoothstep(.52, .42, z) * .45, np.array([.200, .130, .078]) * hairy[:, None])
    low = ab * smoothstep(-.2, -.6, N[:, 2])
    c.over(low * smoothstep(.115, .070, np.abs(x) + .03 * wob) * (y < -.20) * .70, np.array([.034, .020, .014]))
    for m in (-1, 1):       # book lungs
        q = np.linalg.norm((P - [.115 * m, -.190, .42]) / [.055, .060, .12], axis=1)
        c.over(low * smoothstep(1.1, .8, q) * .75, np.array([.420, .300, .140]), rough=.45)
    q = np.linalg.norm((P - [0, -.205, .41]) / [.040, .032, .10], axis=1)
    c.over(low * smoothstep(1.2, .85, q) * .9, np.array([.030, .012, .008]), rough=.25)
    spin = ab * smoothstep(-.800, -.835, y)
    c.over(spin * .8, np.array([.150, .085, .045]), rough=.5)
    # ---- legs: rings
    lg = X["limb"]
    for s in ("Left", "Right"):
        for u_, l_, f_ in (("UpperArm", "LowerArm", "Hand"), ("MidUpper", "MidLower", "MidTip"), ("RearUpper", "RearLower", "RearTip"), ("UpperLeg", "LowerLeg", "Foot")):
            for b_, rings, wd, dk in ((u_, (.18, .47, .78), .085, .80), (l_, (.13, .47, .80), .080, .88), (f_, (.02, .34, .66), .075, .85)):
                a_, e = R.j(s + b_), R.t(s + b_) - R.j(s + b_)
                t = np.sum((P - a_) * e, -1) / (e @ e)
                w_ = rw(c, s + b_) * lg
                for r0 in rings:
                    c.over(w_ * smoothstep(wd * 1.25, wd * .70, np.abs(t - r0 - .05 * wob)) * dk, np.array([.017, .010, .008]) * hairy[:, None])
                    c.over(w_ * smoothstep(.030, .012, np.abs(np.abs(t - r0 - .05 * wob) - wd * 1.45)) * .45, np.array([.330, .225, .125]))
                if b_ == u_:
                    c.over(w_ * smoothstep(.10, .0, t) * .7, np.array([.10, .055, .032]), rough=.4)
            for b_ in (l_, f_):           # bare skin in the joints
                c.over(smoothstep(.055, .022, np.linalg.norm(P - R.j(s + b_), axis=1)) * lg * smoothstep(.1, -.4, N[:, 2]) * .55, np.array([.260, .150, .085]), rough=.42)
    # ---- jaws and what they are for
    chitin(c, X["jaw"] * .82, (.022, .008, .006), (.062, .020, .012), (.130, .046, .022), 1021, 14, .26, .8)
    c.over(X["jaw"] * smoothstep(.10, .45, k) * .45, np.array([.240, .150, .085]), rough=.6)
    fang = smoothstep(.3, .7, X["fang"])
    c.over(fang, np.array([.010, .0055, .005]), rough=.13)
    c.over(fang * smoothstep(.235, .195, z) * .8, np.array([.150, .022, .010]), rough=.12)
    c.over(X["jaw"] * smoothstep(.030, .004, np.abs(z - .338)) * (1 - fang) * .55, np.array([.230, .085, .040]), rough=.35)      # red bristles over the fangs
    c.over(X["palp"] * smoothstep(.43, .38, z) * .75, np.array([.020, .012, .009]) * hairy[:, None])
    # ---- eyes
    eye = smoothstep(.35, .65, X["eye"])
    c.over(smoothstep(.02, .30, X["eye"]) * (1 - eye) * .9, np.array([.018, .010, .008]))
    c.over(eye, np.array([.0055, .0055, .0060]), rough=.06)
    c.relief_map(0 * x, eye)
    c.dt, c.db = np.where(eye > .5, 0, c.dt), np.where(eye > .5, 0, c.db)
    c.ao = np.where(eye > .5, np.maximum(c.ao, .9), c.ao)
    for o, r_ in c.d["extra"]["sculpt"]["eyes"]:
        if r_ > .025:       # a light far inside
            d = norm(P - o) @ norm(np.array([.35 * np.sign(o[0]), .85, .40]))
            c.over(eye * (np.linalg.norm(P - o, axis=1) < r_ * 1.3) * smoothstep(.80, .97, d) * .55, np.array([.040, .062, .048]), rough=.05)
    # ---- needles
    chitin(c, SP, (.014, .009, .007), (.040, .024, .016), (.120, .075, .042), 1031, 40, .42, 0)
    c.ao = np.where(SP > 0, np.maximum(c.ao, .75), c.ao)
    # ---- the parcel
    a, e = R.j("Bundle"), norm(R.t("Bundle") - R.j("Bundle"))
    d = P - a
    s = d @ e
    q = d - s[:, None] * e
    an = np.arctan2(q[:, 0], q @ np.cross(e, [1.0, 0, 0]))
    c.alb = np.where(SI[:, None] > 0, np.array([.470, .440, .375]) * (.72 + .5 * nz.fbm01(P, 16, 4, .6, 1041))[:, None], c.alb)
    c.rough = np.where(SI > 0, .62, c.rough)
    thread = np.zeros(len(P))
    for i, (m1, m2, w_) in enumerate(((3, 21, .10), (-2, 26, .09), (4, 13, .08), (-5, 17, .08), (1, 34, .10))):
        u = an * m1 / (2 * np.pi) + s * m2 + .25 * nz.fbm(P, 9, 2, .5, 1042 + i)
        thread = np.maximum(thread, smoothstep(w_, w_ * .3, np.abs(u - np.round(u))) * (.6 + .4 * nz.fbm01(P, 25, 2, .5, 1050 + i)))
    gap = SI * smoothstep(.10, .34, nz.fbm(nz.warp(P, 10, .04, 1061), 9, 4, .6, 1062) + .20 * smoothstep(.36, .48, s)) * (1 - .85 * thread)
    c.over(gap * .92, np.array([.060, .115, .038]) * (.55 + .6 * nz.fbm01(P, 30, 3, .6, 1063))[:, None], rough=.55)
    c.over(SI * thread * .75, np.array([.640, .610, .540]), rough=.55)
    c.relief_map(.0022 * thread * SI, SI)
    c.over(SI * smoothstep(.3, .7, 1 - c.ao) * .35, np.array([.10, .085, .065]))
    toy = TO > 0
    c.alb = np.where(toy[:, None], np.array([.050, .118, .036]) * (.85 + .3 * nz.fbm01(P, 20, 3, .6, 1071))[:, None], c.alb)
    c.rough = np.where(toy, .38, c.rough)
    c.over(TO * np.clip(c.cavity(1.4), 0, 1) * .5, np.array([.190, .330, .150]))
    # ---- last swept in 2009
    dirt = np.array([.050, .043, .035])
    grime(c, S * (1 - eye) * (1 - fang), .20, seed=1081, ground=.40, dust_amount=.55, settle=.35, col=dirt, dust=FLOOR_DUST)
    grime(c, np.clip(SP + TO + SI, 0, 1), .20, seed=1082, ground=.25, dust_amount=.40, settle=.5, col=dirt, dust=FLOOR_DUST)
    foot = rw(c, "LeftHand", "RightHand", "LeftMidTip", "RightMidTip", "LeftRearTip", "RightRearTip", "LeftFoot", "RightFoot") * lg
    c.over(foot * smoothstep(-.05, .35, nz.fbm(P, 24, 4, .65, 1083)) * smoothstep(.20, .04, z) * .70, FLOOR_DUST * .85, rough=.96)
    crowd.write_maps(c, double_sided=True, notes="Spider. The bone Bundle (a pendulum) carries what it has caught: a plastic soldier of the next smaller scale, wrapped up to the shins")


# ================================================================ rat
def fur_photo(P, N, rs):
    """Colour (linear) and height of the photographed coat for points of the body (metres, build space), and which of them are paws."""
    from PIL import Image
    from lib import atlas
    from lib.part import Part
    s = rs.street_rat()
    D = rs.CACHE / "dl/ph_rat"
    img = atlas.image(D / "street_rat_diff_2k.jpg", True)
    h = np.asarray(Image.open(D / "street_rat_height_2k.png"), np.float32)[..., None] / 5000.0
    body = s["piece"][s["t"][:, 0]] == 0
    T = s["T"][body]
    uv = (s["uv"] * [1, -1] + [0, 1])[T].reshape(-1, 2)
    made = lambda co: atlas.HighPart(Part("src", co, np.full(len(T), 3), T.ravel(), uv, np.zeros((len(co), 1))))
    Q = P.copy()
    f = P[:, 1] > rs.HINGE[1] - .9
    Q[f] = rs.shut(P[f])
    H = made(rs.warp(s["P"]))
    i, b, d = H.lookup(Q, N, 14, .10)
    q = H.uv0(i, b)
    col, hh = atlas.sample(img, q)[:, :3].astype(float), atlas.sample(h, q)[:, 0].astype(float)
    H = made(s["P"])
    paw = np.zeros(len(P), bool)
    for nm, (a, e, p0, p1, sc) in rs.PAWS.items():
        x = (P * [1, 1, 1]) * [1, 1, 1]
        x[:, 0] = np.abs(x[:, 0])
        x = (x - p1) / sc + p0
        k = np.all((x > np.array(a) - .02) & (x < np.array(e) + .02), 1) & (x[:, 2] < .36)
        n = N * np.stack([np.sign(P[:, 0]), 1 + 0 * P[:, 0], 1 + 0 * P[:, 0]], -1)
        i, b, d = H.lookup(x[k], n[k], 14, .05)
        near = d < .07
        kk = np.nonzero(k)[0][near]
        q = H.uv0(i, b)[near]
        col[kk], hh[kk] = atlas.sample(img, q)[:, :3], atlas.sample(h, q)[:, 0]
        paw[kk] = True
    return col, hh, paw


def paint_rat():
    import rat_shapes as rs
    from lib import atlas, fur
    c = start("rat", None)
    R = c.d["extra"]["rig"]
    K = 3.4                     # from here on a unit is the height of the shoulder: patterns are made for things about as high as a man
    M, N = c.P.copy(), c.N0
    P = c.P = c.L.P = M / K
    S, TA, CL, TE, WH, CO, BO, ST, SP = (fm(c, k) for k in ("skin", "tail", "claws", "teeth", "whiskers", "coat", "board", "steel", "coil"))
    X = {k: np.clip(c.x[k], 0, 1) * S for k in ("eye", "mouth", "tongue", "gum", "paw")}
    x, y, z = M[:, 0], M[:, 1], M[:, 2]
    side = np.abs(x)
    ear = rw(c, "LeftHeadEar", "RightHeadEar") * S
    head = rw(c, "Head", "HeadJaw", "HeadNose") * S
    inside = np.clip(X["mouth"] + X["tongue"] + X["gum"] * .9, 0, 1)
    mix = tint_mix
    # ---- which way the hair lies
    lie = np.stack([.25 * np.sign(x) * smoothstep(.2, 1.0, side), -1 + 0 * x, -.55 * smoothstep(.5, 1.2, side) * (N[:, 2] < .6)], -1)
    leg = np.zeros((len(M), 3))
    wl = np.zeros(len(M))
    for s in ("Left", "Right"):
        for b_ in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot", "Toes"):
            w = rw(c, s + b_)
            leg += w[:, None] * norm(R.t(s + b_) - R.j(s + b_))
            wl += w * (1.0 if b_ not in ("UpperArm", "UpperLeg") else .55)
    lie = norm(lie * (1 - wl)[:, None] + leg + 1e-6)
    lie = norm(lie - np.sum(lie * N, 1, keepdims=True) * N)
    # ---- the photograph says what colour it is where, and what the bare parts look like
    base = c.d["extra"]["tuft"][0]
    tip = np.clip(c.x["tip"], 0, 1)
    nr = np.round(c.x["nr"]).astype(int)
    at = np.where(CO[:, None] > 0, base[np.clip(nr, 0, len(base) - 1)], M)
    nn = np.where(CO[:, None] > 0, c.d["extra"]["tuft"][1][np.clip(nr, 0, len(base) - 1)], N)
    on = (S + CO) > 0
    col, hh = np.zeros((len(M), 3)), np.zeros(len(M))
    paw = np.zeros(len(M), bool)
    col[on], hh[on], paw[on] = fur_photo(at[on], nn[on], rs)
    paw = np.maximum(smoothstep(.45, .8, X["paw"]) * (z < .42), 0) * S
    l0 = pt.lum(col)
    grey = np.array([.052, .043, .034])
    col = np.where((l0 < .004)[:, None], grey, col)
    # ---- strands and locks
    f = c.L.full(tip * CO)
    gy, gx = np.gradient(f)
    flow = fur.Coat(c, lie, (CO > 0, gx[c.L.yx], gy[c.L.yx]))
    hair, hair2, hair3 = flow.streaks(1101, 12), flow.streaks(1102, 22, 1.2), flow.streaks(1103, 34, 2.8)
    skin_col = c.L.blur(np.where(S[:, None] > 0, col, 0), 9) / np.maximum(c.L.blur(S, 9), .05)[:, None]
    detail = np.clip(pt.lum(col) / np.maximum(pt.lum(skin_col), 1e-4), .4, 1.9)
    q = nz.warp(P, 5, .05, 1104)
    b1, b2 = nz.fbm(q, 4.0, 4, .6, 1105), nz.fbm(q, 10, 4, .6, 1106)
    trunk = np.clip(S - head - ear, 0, 1)
    coat_ = np.clip(skin_col * 1.35, 0, 1) * .55 + np.array([.120, .094, .068]) * .45           # what a sewer leaves of brown
    top_ = smoothstep(.05, .85, N[:, 2] + .22 * b2)
    coat_ = mix(coat_, trunk * top_ * .72, (.046, .037, .030))
    coat_ = mix(coat_, trunk * smoothstep(-.10, -.75, N[:, 2] + .2 * b2) * .80, (.250, .212, .165))
    coat_ = mix(coat_, smoothstep(.10, .55, b1) * .45, (.128, .076, .040))                       # rusty
    coat_ = mix(coat_, head * smoothstep(.2, .8, N[:, 2]) * .40, (.050, .040, .032))
    shin = np.clip(wl, 0, 1) * smoothstep(1.35, .55, z) * S                                     # thin hair, and what is under it is pink
    coat_ = mix(coat_, shin * .62, (.150, .092, .074))
    # ---- bald places
    fur_ = S * (1 - inside) * (1 - paw) * (1 - X["eye"])
    bald = np.zeros(len(M))
    for o, r in (((-1.15, -.45, 2.75), (.62, .72, .42)), ((1.28, -2.65, 2.55), (.45, .52, .44)), ((.92, 1.50, 2.35), (.40, .30, .42)), ((-.95, -3.05, 2.05), (.34, .30, .30)), ((-.80, 2.40, 1.75), (.24, .26, .22)), ((.70, .35, 3.00), (.26, .30, .20))):
        e = np.linalg.norm((M - o) / r, axis=1) + .50 * nz.fbm(P, 13, 4, .62, 1111)
        bald = np.maximum(bald, smoothstep(1.20, .86, e))
    bald = np.maximum(bald, smoothstep(.40, .58, nz.fbm(q, 6.5, 4, .6, 1112)) * smoothstep(3.1, 2.4, z) * (side > .5) * .8) * fur_
    # ---- scars: one through the eye, some on the nose, on the shoulder and the haunch
    def cut(pts, w):
        pts = np.array(pts, float)
        d = np.full(len(M), 9.0)
        for a, b in zip(pts[:-1], pts[1:]):
            e = b - a
            t = np.clip((M - a) @ e / (e @ e), 0, 1)
            d = np.minimum(d, np.linalg.norm(M - a - t[:, None] * e, axis=1))
        return d / w + .35 * nz.fbm(P, 28, 3, .6, 1121)
    scar = np.full(len(M), 9.0)
    lines = [([(-.42, 3.62, 2.62), (-.58, 3.36, 2.30), (-.66, 3.16, 1.95), (-.74, 2.96, 1.62), (-.74, 2.80, 1.40)], .050)]
    lines += [([(.10 + .11 * i, 4.08 - .10 * i, 1.98 - .07 * i), (.34 + .08 * i, 3.92 - .10 * i, 1.70 - .05 * i), (.46 + .02 * i, 3.78 - .10 * i, 1.42 - .04 * i)], .026) for i in range(3)]
    lines += [([(-1.02, .95, 2.30), (-1.08, .55, 2.05), (-1.10, .30, 1.70)], .050), ([(1.38, -1.85, 2.45), (1.44, -2.20, 2.15), (1.40, -2.50, 1.75)], .055), ([(1.30, -1.75, 2.05), (1.40, -2.05, 1.80), (1.38, -2.30, 1.50)], .040)]
    for p_, w_ in lines:
        scar = np.minimum(scar, cut(p_, w_))
    sc = smoothstep(1.9, 1.2, scar) * S * (1 - inside)
    # skin without hair: grey pink, folds, scabs, flakes
    pink = np.array([.225, .128, .105]) * (.70 + .55 * nz.fbm01(P, 16, 4, .62, 1131))[:, None]
    pink = mix(pink, smoothstep(.0, .5, nz.fbm(P, 9, 4, .6, 1132)) * .55, (.105, .078, .078))
    sore = smoothstep(.12, .42, nz.fbm(P, 21, 4, .62, 1133))
    pink = mix(pink, sore * .72, (.150, .026, .018))
    pink = mix(pink, smoothstep(.55, .80, nz.fbm01(P, 34, 4, .65, 1134)) * .55, (.330, .280, .215))
    stub = smoothstep(.30, .16, nz.worley(P, 62, 1135)[0])
    pink = mix(pink, stub * .55, (.040, .030, .026))
    c.alb = np.where(S[:, None] > 0, pink, c.alb)
    c.rough = np.where(S > 0, .52 - .18 * sore, c.rough)
    creases(c, bald, lie, 34, .0022, 1136, .55)
    c.relief_map((.0028 * sore + .0012 * nz.fbm(P, 60, 3, .6, 1137)) * bald, bald)
    # ---- hair grows everywhere else: wool, then long locks that stick together with grease
    nose = S * smoothstep(-.13, -.02, (M - R.t("HeadNose")) @ rs.MD)
    ring_ = np.min([np.linalg.norm(M - o, axis=1) / r for o, r in c.d["extra"]["sculpt"]["eyes"]], 0)
    free = np.clip(fur_ * (1 - np.maximum.reduce([bald, sc, nose, .80 * ear, smoothstep(1.27, 1.09, ring_)])), 0, 1)
    fwd = (M - rs.HINGE) @ rs.MD
    long_ = 50 * trunk * (1 - wl) + 27 * np.clip(wl, 0, 1) * trunk + head * np.interp(fwd, [-.9, -.2, .5, 1.1, 1.5], [42, 30, 19, 12, 7])
    long_ = np.clip(np.where(ear > .5, 9, long_), 5, 60)
    wide = np.interp(long_, [5, 12, 27, 50], [1.0, 1.4, 2.2, 3.1])
    c.over(free ** .5 * .88, mix(coat_ * .40, .5 + 0 * x, (.036, .030, .026)) * np.clip(1 + .34 * hair + .2 * hair2, .3, 2)[:, None], rough=.88)
    grease = smoothstep(-.15, .40, nz.fbm(q, 3.2, 4, .6, 1107)) * trunk
    ht, t, cr_, root, n = flow.locks(np.clip(4.4 / (.62 * 2 * wide * long_), 0, .2) * free ** 1.3 * (1 - .45 * shin), long_ * (.55 + .45 * free), wide * (1 + .35 * grease), 1108, sway=.13)
    print("  %d locks, %.0f %% of the skin under them" % (n, 100 * np.mean(ht[S > 0] > -5)))
    has = (root >= 0) * S
    r_ = np.maximum(root, 0)
    rnd = np.random.default_rng(1109).random((len(P), 3))
    lk = coat_[r_] * (.70 + .52 * rnd[r_, 0])[:, None]
    lk = mix(lk, (rnd[r_, 1] < .075) * .42, (.205, .175, .135))                              # single pale ones
    lk = lk * (.38 + .74 * smoothstep(.0, .45, t))[:, None]
    guard = (rnd[r_, 2] < .30 + .45 * top_[r_] * trunk[r_])
    lk = mix(lk, guard * smoothstep(.52, .70, t + .05 * hair2) * .85, (.017, .014, .012))
    lk = lk * np.clip(1 + .28 * hair + .20 * hair2, .35, 1.9)[:, None] * (1 - .42 * cr_ ** 2)[:, None] * (1 + .30 * (detail - 1))[:, None]
    g_ = grease[r_]
    lk = lk * (1 - .30 * g_)[:, None]
    c.over(has * .97, lk, rough=np.clip(.80 - .34 * g_ * (1 - cr_ ** 2) - .06 * hair, .34, .95))
    hm = np.where(root >= 0, np.maximum(ht, 0), 0)
    deep_ = hm - c.L.blur(np.where(S > 0, hm, 0), 5)
    c.alb = c.alb * np.where(S > 0, np.clip(1 + .50 * deep_, .45, 1.35), 1)[:, None]
    c.relief_map((.0036 * hm + .0006 * hair + .0009 * hair2) * has * np.interp(long_, [5, 12, 40], [.35, .75, 1.0]), S)
    # ---- what the scars and the bald places look like at their edges
    c.over(smoothstep(.05, .5, bald) * smoothstep(.98, .60, bald) * (1 - has) * .55, np.array([.090, .030, .022]))
    c.over(smoothstep(1.05, .55, scar) * S * (1 - inside) * .85, np.array([.340, .190, .160]) * (.8 + .4 * nz.fbm01(P, 40, 3, .6, 1138))[:, None], rough=.36)
    c.over(smoothstep(.35, .10, np.abs(scar - 1.35)) * S * (1 - inside) * .60, np.array([.080, .024, .020]))
    c.relief_map(-.0045 * smoothstep(1.5, .3, scar) * S, S * (1 - inside))
    lock = np.clip(.5 * hair3, -1, 1)
    # ---- ears, eyes, nose
    c.over(ear * .50, np.array([.180, .110, .098]) * (.75 + .5 * nz.fbm01(P, 14, 4, .6, 1141))[:, None], rough=.55)
    c.dt, c.db = c.dt * (1 - .7 * ear), c.db * (1 - .7 * ear)
    c.over(ear * veins(P, 15, 1142) * .55, np.array([.075, .022, .026]))
    c.relief_map(.0014 * veins(P, 15, 1142) * ear, ear)
    for m, o, r in ((-1, (.86, 1.85, 3.38), .20), (-1, (1.00, 1.80, 3.02), .13), (1, (.62, 1.90, 3.46), .15), (1, (.98, 1.80, 3.18), .10)):
        e = np.linalg.norm((M - np.array(o) * [m, 1, 1]) / [r, .5, r], axis=1) + .25 * nz.fbm(P, 30, 3, .6, 1143)
        c.over(ear * smoothstep(1.25, .95, e) * .85, np.array([.060, .014, .010]), rough=.5)                # torn, long ago and lately
    nose = S * smoothstep(-.13, -.02, (M - R.t("HeadNose")) @ rs.MD + .02 * lock)
    c.over(nose * .92, np.array([.155, .070, .062]) * (.7 + .5 * nz.fbm01(P, 30, 3, .6, 1144))[:, None], rough=.30)
    c.dt, c.db = c.dt * (1 - .9 * nose), c.db * (1 - .9 * nose)
    c.relief(lambda p: -.0011 * smoothstep(.40, .12, nz.worley(p, 95, 1145)[0]), nose)
    c.over(S * (1 - inside) * smoothstep(.62, .35, c.ao) * nose, np.array([.020, .008, .008]))
    eyes = c.d["extra"]["sculpt"]["eyes"]
    eye = smoothstep(.35, .65, X["eye"])
    for o, r in eyes:
        d = np.linalg.norm(M - o, axis=1)
        rim = S * smoothstep(r * 1.30, r * 1.12, d + r * .10 * hair2) * (1 - eye)
        c.over(rim * .88, np.array([.058, .021, .018]) * (.75 + .5 * nz.fbm01(P, 34, 3, .6, 1146))[:, None], rough=.32)
        c.dt, c.db = c.dt * (1 - .8 * rim), c.db * (1 - .8 * rim)
        if o[0] > 0:
            c.over(eye * (d < r * 1.3), np.array([.0060, .0045, .0045]), rough=.05)
            v = norm(M - o) @ norm(np.array([.75, .62, .25]))
            c.over(eye * (d < r * 1.3) * smoothstep(.55, .98, v) * .55, np.array([.050, .012, .006]), rough=.05)
        else:                   # the one it does not need any more
            c.over(eye * (d < r * 1.3), np.array([.190, .196, .180]) * (.55 + .75 * nz.fbm01(P, 26, 4, .6, 1147))[:, None], rough=.13)
            v = norm(M - o) @ norm(np.array([-.80, .55, .12]))
            c.over(eye * (d < r * 1.3) * smoothstep(.60, .74, v + .05 * nz.fbm(P, 40, 3, .6, 1148)) * .55, np.array([.118, .112, .088]), rough=.13)
            c.over(eye * (d < r * 1.3) * smoothstep(.83, .92, v + .04 * nz.fbm(P, 30, 3, .6, 1149)) * .72, np.array([.040, .046, .052]), rough=.12)
            c.over(eye * (d < r * 1.3) * smoothstep(.35, .0, v) * .55, np.array([.190, .060, .050]), rough=.2)
            c.over(eye * (d < r * 1.3) * smoothstep(1.4, .5, scar) * .75, np.array([.420, .400, .370]), rough=.3)
    c.dt, c.db = np.where(eye > .5, 0, c.dt), np.where(eye > .5, 0, c.db)
    c.ao = np.where(eye > .5, np.maximum(c.ao, .9), c.ao)
    # ---- mouth
    deep = smoothstep(rs.CORNER * 1.35, rs.CORNER * .45, rs.polar(M)[0])
    flesh = mix(np.array([.215, .060, .054]) * (.70 + .55 * nz.fbm01(P, 24, 4, .6, 1151))[:, None], deep * .92, (.020, .005, .005))
    c.alb = c.alb * (1 - inside[:, None]) + flesh * inside[:, None]
    c.rough = c.rough * (1 - inside) + (.26 + .12 * nz.fbm01(P, 30, 3, .6, 1152)) * inside
    c.dt, c.db = c.dt * (1 - .9 * inside), c.db * (1 - .9 * inside)
    c.over(X["gum"] * .55, np.array([.270, .098, .085]), rough=.28)
    tg = X["tongue"]
    c.over(tg * .90, np.array([.260, .092, .084]) * (.72 + .5 * nz.fbm01(P, 40, 3, .6, 1153))[:, None], rough=.34)
    c.over(tg * smoothstep(.05, .015, np.abs(x)) * .5, np.array([.090, .022, .022]))
    c.relief(lambda p: .0010 * smoothstep(.45, .10, nz.worley(p, 120, 1154)[0]), tg)
    ridge = np.sin(2 * np.pi * rs.polar(M)[0] / .13)
    c.relief_map(.0030 * ridge * inside * (1 - tg) * (N[:, 2] < 0), inside * (1 - tg))          # palate
    m_ = TE > 0
    gumline = np.array([rs.HINGE + rs.MD * rs.JAW_L * 1.005, rs.lower(rs.HINGE + rs.MD * rs.JAW_L * .955)[0]])
    d = np.linalg.norm(M[:, None] - gumline[None], axis=2).min(1)
    st = nz.fbm(P * [1, 1, .15], 70, 3, .6, 1155)
    t_ = np.array([.520, .270, .060]) * (.80 + .30 * nz.fbm01(P, 30, 4, .6, 1156))[:, None]
    t_ = mix(t_, smoothstep(.22, .46, d) * .60, (.560, .440, .210))
    t_ = mix(t_, smoothstep(.20, .06, d) * .85, (.085, .034, .016))
    t_ = mix(t_, smoothstep(.12, .50, st) * .55, (.180, .075, .024))
    t_ = mix(t_, smoothstep(.86, .97, nz.ridged(nz.warp(P * [1, 1, .25], 20, .01, 1157), 30, 1, .5, 1158)) * .75, (.050, .022, .012))
    c.alb = np.where(m_[:, None], t_, c.alb)
    c.rough = np.where(m_, .24 + .1 * nz.fbm01(P, 40, 3, .6, 1159), c.rough)
    c.ao = np.where(m_, np.maximum(c.ao, .55), c.ao)
    # ---- paws and claws
    fleshy = np.array([.300, .150, .118]) * np.clip(.45 + .55 * detail, .5, 1.5)[:, None]
    c.alb = c.alb * (1 - paw[:, None]) + ((col * .40 + fleshy * .60) * (.74 + .4 * nz.fbm01(P, 26, 4, .6, 1161))[:, None]) * paw[:, None]
    c.rough = c.rough * (1 - paw) + .60 * paw
    creases(c, paw * smoothstep(-.2, .4, N[:, 2]), leg + 1e-6, 46, .0020, 1162, .45)
    c.over(paw * smoothstep(.15, .55, nz.fbm(P, 19, 4, .62, 1163)) * .55, np.array([.110, .040, .034]))
    ha = norm(np.where((rw(c, "LeftHand", "RightHand") > .5)[:, None], [0, 1.0, -.2], [0, 1.0, -.1]))
    horn(c, CL, ha, 1164)
    c.alb = np.where(CL[:, None] > 0, c.alb * np.array([.62, .56, .50]), c.alb)
    c.over(CL * smoothstep(.12, .02, z) * .5, np.array([.050, .040, .032]))
    # ---- tail
    ts = np.clip(c.x["ts"], 0, 1)
    path = smooth = None
    ln = ts * 7.0                   # metres along it, roughly
    a_ = np.arctan2(N[:, 0], N[:, 2])
    wv = ln + .006 * np.sin(3 * a_) + .05 * nz.fbm(P, 6, 2, .5, 1171)
    ring = wv / .075
    f_ = ring - np.floor(ring)
    scale_ = smoothstep(.0, .22, f_) * smoothstep(1.0, .55, f_)
    seg = np.abs((a_ * 7 / np.pi + np.floor(ring) * .5) % 1.0 - .5) * 2
    tcol = np.array([.170, .116, .102]) * (.72 + .5 * nz.fbm01(P, 12, 4, .6, 1172))[:, None]
    tcol = mix(tcol, smoothstep(-.1, .8, N[:, 2] + .3 * nz.fbm(P, 8, 3, .6, 1173)) * .62, (.066, .050, .045))
    tcol = mix(tcol, (1 - scale_) * .55, (.048, .033, .030))
    tcol = mix(tcol, smoothstep(.80, .95, seg) * .30, (.050, .036, .032))
    tcol = mix(tcol, smoothstep(.10, .45, nz.fbm(P, 15, 4, .62, 1174)) * .45, (.190, .070, .058))
    hv = smoothstep(rs.TRAP[1] + .10, rs.TRAP[1] - .06, y + .05 * nz.fbm(P, 20, 3, .6, 1175))              # behind the wire
    dead = smoothstep(rs.TRAP[1] - .10, rs.TRAP[1] - .75, y + .14 * nz.fbm(P, 12, 3, .6, 1176))
    tcol = mix(tcol, hv * .80, (.075, .030, .042))
    tcol = mix(tcol, dead * .92, (.016, .012, .012))
    sorew = smoothstep(.34, .10, np.abs(y - rs.TRAP[1] - .02) + .08 * nz.fbm(P, 18, 4, .6, 1177))
    tcol = mix(tcol, sorew * .85, (.110, .016, .011))
    tcol = mix(tcol, sorew * smoothstep(.1, .5, nz.fbm(P, 30, 4, .6, 1178)) * .6, (.300, .220, .090))
    c.alb = np.where(TA[:, None] > 0, tcol, c.alb)
    c.rough = np.where(TA > 0, np.clip(.58 - .22 * sorew + .1 * nz.fbm(P, 20, 3, .6, 1179), .2, .9), c.rough)
    c.relief_map((.0030 * scale_ * (1 - .6 * dead) - .0010 * smoothstep(.80, .95, seg) + .0022 * nz.fbm(P, 14, 3, .6, 1180) + .004 * dead * nz.ridged(P * [1, .3, 1], 30, 2, .5, 1181)) * TA, TA)
    # ---- whiskers, tufts
    c.alb = np.where(WH[:, None] > 0, np.array([.060, .050, .042]), c.alb)
    c.rough = np.where(WH > 0, .42, c.rough)
    c.ao = np.where(WH > 0, np.maximum(c.ao, .8), c.ao)
    sk = np.nonzero(S * (1 - inside) * (1 - eye) > .5)[0]
    tk = sk[cKDTree(M[sk]).query(base)[1]]
    ti = np.clip(nr, 0, len(tk) - 1)
    tc = coat_[tk][ti] * (.75 + .5 * np.random.default_rng(1185).random(len(tk))[ti])[:, None] * (.36 + .78 * smoothstep(0, .5, tip))[:, None]
    tc = mix(tc, (.35 + .6 * smoothstep(.1, .9, nn[:, 2])) * smoothstep(.45, .72, tip + .07 * hair2 + .05 * hair3) * .85, (.017, .014, .012))
    tc = tc * np.clip(1 + .30 * hair + .26 * hair2 + .16 * hair3, .30, 2.0)[:, None]
    c.alb = np.where(CO[:, None] > 0, tc, c.alb)
    c.rough = np.where(CO > 0, .70, c.rough)
    c.relief_map((.0012 * hair2 + .0007 * hair) * CO, CO)
    c.ao = np.where(CO > 0, np.maximum(c.ao, .45 + .5 * tip), c.ao)
    # ---- half a trap
    W, V0, V1, T = rs.BOARD
    loc = M - rs.TRAP
    b_ = BO > 0
    img = atlas.image(ROOT / "game/assets/structures/floor/floor_bits_diff.jpg", True)[1148:1660, 1008:2032, :3]
    img = np.dstack([img, np.ones(img.shape[:2])])
    fy, fx = np.clip((loc[:, 0] + W) / (2 * W), .004, .996), np.clip(1 - (V0 - loc[:, 1]) / (4 * W), .004, .996)
    face = smoothstep(.75, .92, N[:, 2]) * (loc[:, 2] > rs.BOARD_TOP - .05)
    pr = atlas.sample(img, np.stack([fx, 1 - fy], -1), .8)[:, :3]
    raw = np.array([.330, .215, .110]) * (.62 + .7 * nz.fbm01(P * [1, .06, 1], 60, 3, .6, 1191))[:, None]
    raw = mix(raw, smoothstep(.1, .5, nz.fbm(P * [1, .05, 1], 95, 2, .6, 1192)) * .5, (.120, .070, .034))
    old = np.array([.105, .080, .055]) * (.7 + .6 * nz.fbm01(P * [1, .1, 1], 40, 3, .6, 1193))[:, None]
    torn = smoothstep(V1 + .42, V1 + .12, loc[:, 1] + .10 * nz.fbm(P * [1, .2, 1], 30, 3, .6, 1194))
    wood_ = np.where((face > .5)[:, None], pr * .80, mix(old, torn, raw))
    wood_ = mix(wood_, torn * face * .75, raw)
    c.alb = np.where(b_[:, None], wood_, c.alb)
    c.rough = np.where(b_, .80, c.rough)
    c.relief(lambda p: .0011 * nz.fbm(p * [1, .06, 1], 70, 3, .6, 1195), BO * (1 + 1.6 * torn))
    c.over(BO * smoothstep(.05, .55, nz.fbm(P, 9, 5, .62, 1196)) * .45, np.array([.055, .042, .032]), rough=.9)
    steel(c, ST > 0, (.20, .19, .18), .42, 1201)
    steel(c, SP > 0, (.20, .19, .18), .40, 1202)
    g_ = loc[:, 0] * 2 * np.pi / .062
    c.relief_map(.0045 * np.abs(np.sin(g_ * .5)) * SP, SP)
    c.over(SP * smoothstep(.45, .05, np.abs(np.sin(g_ * .5))) * .85, np.array([.016, .011, .009]), rough=.8, metal=.2)
    rust(c, np.clip(ST + SP, 0, 1), .55, 1203, 12)
    # ---- blood: on the mouth, old; on the wire, older; and what the last one left on the front paws
    lip = (rs.HINGE + rs.MD * rs.JAW_L) / K
    lower = rs.lower(rs.HINGE + rs.MD * rs.JAW_L * .85)[0] / K
    S1 = np.clip(S * (1 - eye) + TE + CO, 0, 1)
    splash(c, lip - [0, .05, .01], .115, .85, 1211, (1.15, 1.2, .55), S1 * (z < 1.75), .62)
    splash(c, lower - [0, .02, .02], .125, .92, 1212, (1.0, 1.5, .70), S1, .55)
    for m in (-1, 1):
        splash(c, np.array([.45 * m, 3.35, .95]) / K, .085, .70, 1213 + m, (1, 1.6, .8), S1, .75)
        splash(c, np.array([.72 * m, 1.75, .10]) / K, .085, .60, 1216 + m, (1, 1.8, 1.4), np.clip(S + CL, 0, 1), .80)
    c.over(TE * smoothstep(.0, .5, nz.fbm(P, 22, 4, .62, 1219)) * smoothstep(.40, .10, d) * .75, np.array([.070, .010, .007]), rough=.25)
    splash(c, rs.TRAP / K, .110, .90, 1221, (1.8, 1.1, .6), np.clip(BO + ST, 0, 1), .85)
    # ---- last swept in 2009
    dirt = np.array([.040, .034, .028])
    grime(c, S * (1 - eye) * (1 - inside), .16, seed=1231, ground=.16, dust_amount=.55, settle=.40, col=dirt, dust=FLOOR_DUST)
    grime(c, np.clip(TA + CL + BO + ST + SP, 0, 1), .18, seed=1232, ground=.075, dust_amount=.60, settle=.55, col=dirt, dust=FLOOR_DUST)
    fluff = smoothstep(.22, .50, nz.fbm(nz.warp(P, 12, .05, 1233), 10, 5, .66, 1234)) * np.clip(S * (1 - eye) * (1 - inside) + CO, 0, 1)
    c.over(fluff * (.30 * smoothstep(.3, .9, N[:, 2]) + .55 * smoothstep(.55, .15, z)), FLOOR_DUST * .9, rough=.97)
    crowd.write_maps(c, double_sided=True, notes="The Rat, 3.4 m at the shoulder (the 1:64 of a small one). Half a VERDICT rat trap hangs on its tail (bone Trap): that is what the tail hits with. Blind on its left eye")


# ================================================================ coyote
def paint_coyote():
    import coyote_shapes as cs
    from lib import fur
    c = start("coyote", None)
    P, N, R = c.P, c.N0, c.d["extra"]["rig"]
    S, TE, CL, TO, AE, CO = (fm(c, k) for k in ("skin", "teeth", "claws", "tongue", "aerial", "coat"))
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    sd = np.sign(x)
    mix = tint_mix
    fb = lambda f, o, s, q=P: nz.fbm(q, f, o, .6, s)
    h = (P - cs.O) @ cs.HF                                  # head: across, forward, up
    head = rw(c, "Head", "HeadJaw") * S
    jaw = rw(c, "HeadJaw") * S
    ear = np.clip(c.x["ear"], 0, 1) * S * smoothstep(.055, .085, h[:, 2])
    eye = smoothstep(.35, .65, np.clip(c.x["eye"], 0, 1)) * S
    mouth = np.clip(c.x["mouth"], 0, 1) * S * (1 - eye)
    inside = smoothstep(.45, .75, mouth)
    neck = rw(c, "Neck", "Neck1") * S
    tail = rw(c, "Tail1", "Tail2", "Tail3") * S
    low = rw(c, *[s + b for s in ("Left", "Right") for b in ("LowerArm", "Hand", "Fingers", "LowerLeg", "Foot", "Toes")]) * S
    up = rw(c, *[s + b for s in ("Left", "Right") for b in ("UpperArm", "UpperLeg", "Shoulder")]) * S
    trunk = np.clip(S - head - neck - tail - low - up - ear, 0, 1)
    paw = np.clip(c.x["paw"], 0, 1) * S
    pad = paw * smoothstep(-.35, -.75, N[:, 2])
    nose = S * smoothstep(1.16, .98, np.linalg.norm((h - [0, .4210, .0060]) / [.0285, .0215, .0225], axis=1) + .05 * fb(60, 2, 1301))
    # ---- which way the hair lies
    ax = axes(c)
    lie = np.stack([.12 * sd, -1 + 0 * x, -.42 * smoothstep(.02, .10, np.abs(x)) * (N[:, 2] < .75)], -1)
    lie = lie * (trunk + neck)[:, None] + (up[:, None] * (.62 * ax + [0, -.45, -.25])) + low[:, None] * (ax + [0, -.18, 0]) + tail[:, None] * ax
    lie += head[:, None] * (np.where((jaw > .5)[:, None], -cs.JF, -cs.F) + np.stack([.34 * sd * smoothstep(.02, .05, np.abs(x)), 0 * x, .10 * smoothstep(0, .05, h[:, 2])], -1))
    for m in (-1, 1):
        k = ear * (sd == m)
        lie = lie * (1 - k)[:, None] + k[:, None] * (cs.EAR[m][1] + .5 * np.sign((P - cs.EAR[m][0]) @ np.cross(cs.EAR[m][2], cs.EAR[m][1]))[:, None] * np.cross(cs.EAR[m][2], cs.EAR[m][1]))
    lie = norm(lie + 1e-6)
    # tufts: from root to tip, read off the picture
    f = c.L.full(np.clip(c.x["tip"], 0, 1) * CO)
    gy, gx = np.gradient(f)
    coat = fur.Coat(c, lie, (CO > 0, gx[c.L.yx], gy[c.L.yx]))
    hair, hair2, hair3 = coat.streaks(1311, 9), coat.streaks(1312, 14, 1.1), coat.streaks(1313, 24, 2.4)
    # ---- the pattern of the coat, before anything happened to it
    q = nz.warp(P, 4, .06, 1321)
    n1, n2 = fb(4.5, 4, 1322, q), fb(11, 4, 1323, q)
    tawny, grey, pale, rust_, black = (np.array(v) for v in ([.205, .142, .084], [.150, .124, .096], [.385, .325, .250], [.182, .100, .053], [.020, .016, .015]))
    col = mix(np.ones((len(P), 1)) * tawny, smoothstep(-.25, .35, n1) * .75, grey)
    top_ = smoothstep(.05, .80, N[:, 2] + .22 * n2)
    col = mix(col, (trunk + neck + tail * .8) * top_ * .70, (.082, .066, .054))
    col = mix(col, (trunk + neck) * smoothstep(.02, -.62, N[:, 2] + .18 * n2) * .92, pale)
    col = mix(col, neck * smoothstep(.0, .5, N[:, 1] - .5 * N[:, 2] + .2 * n2) * .80, pale)                           # throat
    inner = smoothstep(.10, .60, -sd * N[:, 0] + .15 * n2)
    col = mix(col, (low + up) * (1 - inner) * .72, rust_)
    col = mix(col, (low + up) * inner * .75, pale * .92)
    col = mix(col, rw(c, "RightLowerArm", "LeftLowerArm", "RightHand", "LeftHand") * S * smoothstep(.45, .85, N[:, 1] + .2 * n2) * smoothstep(.62, .45, z) * .70, black * 2)      # dark line down the front of the forelegs
    crown = head * smoothstep(.015, .05, h[:, 2])
    col = mix(col, head * .55, grey)
    col = mix(col, head * smoothstep(.20, .30, h[:, 1]) * smoothstep(.000, .022, h[:, 2]) * .80, rust_)                 # bridge of the nose
    col = mix(col, crown * smoothstep(.15, .05, h[:, 1]) * .60, rust_ * .8)
    col = mix(col, head * smoothstep(.004, -.020, h[:, 2] + .006 * n2) * (1 - jaw) * smoothstep(.02, .10, h[:, 1]) * .90, pale)      # lips, cheeks
    col = mix(col, jaw * .85, pale * .95)
    back_ear = np.zeros(len(P))
    for m in (-1, 1):
        back_ear = np.maximum(back_ear, ear * (sd == m) * smoothstep(.25, -.15, N @ norm(cs.EAR[m][2])))
    col = mix(col, ear * .80, rust_ * .90)
    col = mix(col, ear * (1 - back_ear) * .8, pale * .8)
    ts = np.clip(((P - R.j("Tail1")) @ norm(R.t("Tail3") - R.j("Tail1"))) / np.linalg.norm(R.t("Tail3") - R.j("Tail1")), 0, 1)
    col = mix(col, tail * smoothstep(.70, .88, ts + .08 * n2) * .95, black)
    guard = np.clip((trunk + neck * .9) * smoothstep(-.45, .45, N[:, 2]) * 1.0 + up * .35 + tail * (.35 + .6 * ts) + crown * .25 + rw(c, "RightShoulder", "LeftShoulder") * .3, 0, 1) * S          # black tips
    long_ = 13 * low + 21 * up + 25 * trunk + 33 * neck + 25 * tail + head * np.interp(h[:, 1], [-.02, .08, .20, .40], [24, 17, 9, 5.5]) + ear * 0
    long_ = np.clip(np.where(ear > .5, 9, long_) * (1 - .3 * paw), 5, 40)
    wide = np.interp(long_, [5, 12, 25, 34], [1.0, 1.35, 2.3, 2.9])
    # ---- mange
    bald = np.zeros(len(P))
    for o, r, k in (((.110, -.235, .985), (.080, .155, .115), 1.0), ((-.135, -.520, .900), (.085, .115, .150), 1.0), ((-.125, .500, 1.090), (.080, .085, .080), .9), ((0, -.690, 1.010), (.075, .100, .090), 1.0),
                    ((.130, .335, .690), (.050, .060, .070), .95), ((-.130, .335, .690), (.050, .055, .060), .95), ((.110, -.630, .365), (.050, .045, .065), .95), ((-.110, -.630, .355), (.050, .045, .050), .95),
                    ((-.120, .060, .900), (.060, .140, .080), .85), ((.135, .395, 1.010), (.060, .060, .075), .85), ((.075, -.560, .800), (.055, .085, .090), .8), ((-.020, -.860, .640), (.050, .050, .110), .8), ((.070, .640, 1.170), (.060, .060, .050), .8)):
        e = np.linalg.norm((P - o) / r, axis=1) + .55 * fb(11, 4, 1331) + .18 * hair3 * .3
        bald = np.maximum(bald, smoothstep(1.32, .92, e) * k)
    bald = np.maximum(bald, smoothstep(.30, .52, fb(7, 4, 1332, q)) * (trunk + up + neck) * .75 * smoothstep(.80, .30, N[:, 2]))
    bald = np.maximum(bald, (trunk + up) * smoothstep(-.35, -.85, N[:, 2]) * (y < .35) * .80 * smoothstep(-.35, .15, n2))            # belly, groin
    bald = np.maximum(bald, tail * smoothstep(.62, .30, ts) * .55 * smoothstep(-.25, .2, n2))
    ring = np.min([np.linalg.norm(P - o, axis=1) for o, r in c.d["extra"]["sculpt"]["eyes"]], 0)
    bald = np.maximum(bald, head * smoothstep(.050, .030, ring + .012 * n2))
    bald = np.maximum(bald, ear * (1 - back_ear) * .72)
    rib = np.clip(c.x["bony"] / .0068, -1, 1) * S
    thin = np.clip(1 - .45 * np.abs(rib) * trunk, 0, 1)
    lip = smoothstep(.02, .22, mouth) * (1 - inside)
    free = np.clip(1 - np.maximum.reduce([bald, inside, eye, nose, pad, lip * .9, smoothstep(.0245, .0215, ring) * head]), 0, 1) * S
    # ---- skin where the hair is gone: thick, grey, crusted
    pk = np.array([.200, .122, .104]) * (.72 + .55 * nz.fbm01(P, 13, 4, .62, 1341))[:, None]
    pk = mix(pk, smoothstep(-.15, .40, fb(8, 4, 1342)) * .70, (.078, .064, .062))
    sore = smoothstep(.10, .42, fb(19, 4, 1343))
    pk = mix(pk, sore * .72, (.130, .024, .017))
    crust = smoothstep(.56, .78, nz.fbm01(P, 38, 4, .65, 1344)) * smoothstep(-.2, .3, fb(9, 3, 1345))
    pk = mix(pk, crust * .70, (.330, .275, .200))
    stub = smoothstep(.34, .16, nz.worley(P, 78, 1346)[0])
    pk = mix(pk, stub * .60, (.035, .028, .024))
    pk = mix(pk, np.clip(rib, 0, 1) * trunk * .35, (.360, .265, .215))
    pk = mix(pk, np.clip(-rib, 0, 1) * trunk * .55, (.070, .040, .036))
    c.alb = np.where(S[:, None] > 0, pk, c.alb)
    c.rough = np.where(S > 0, .60 - .20 * sore + .22 * crust, c.rough)
    c.relief_map((.0020 * sore + .0030 * crust + .0010 * fb(70, 3, 1347)) * S * bald * (1 - .8 * ear), S)
    creases(c, bald * (1 - ear) * .9, lie, 40, .0022, 1348, .55)
    under = free * smoothstep(.10, .55, free)               # short wool between the locks
    c.over(under * .82, mix(col * .46, .5 + 0 * x, (.066, .055, .047)) * np.clip(1 + .32 * hair, .3, 2)[:, None], rough=.88)
    # ---- the locks
    dens = np.clip(4.2 / (.62 * 2 * wide * long_), 0, .2) * free ** 1.3 * thin
    ht, t, cr_, root, n = coat.locks(dens, long_ * (.55 + .45 * free) * (.75 + .25 * thin), wide, 1351)
    print("  %d locks, %.0f %% of the skin under them" % (n, 100 * np.mean(ht[S > 0] > -5)))
    on = (root >= 0).astype(float) * S
    r_ = np.maximum(root, 0)
    rnd = np.random.default_rng(1352).random((len(P), 3))
    lk = col[r_] * (.74 + .52 * rnd[r_, 0])[:, None]
    lk = mix(lk, (rnd[r_, 1] < .14) * .55, pale * .8)
    lk = lk * (.40 + .72 * smoothstep(.0, .42, t))[:, None]
    band = guard[r_] * (rnd[r_, 2] < .25 + .70 * guard[r_])
    lk = mix(lk, band * smoothstep(.22, .36, t) * smoothstep(.60, .48, t) * .45, pale * .85)
    lk = mix(lk, band * smoothstep(.50, .64, t + .05 * hair2) * .90, black)
    lk = lk * np.clip(1 + .26 * hair + .16 * hair2, .35, 1.9)[:, None] * (1 - .38 * cr_ ** 2)[:, None]
    c.over(on * .97, lk, rough=np.clip(.80 - .06 * hair, .5, .95))
    hh = np.where(root >= 0, np.maximum(ht, 0), 0)
    deep = hh - c.L.blur(np.where(S > 0, hh, 0), 4)
    c.alb = c.alb * np.where(S > 0, np.clip(1 + .42 * deep, .5, 1.35), 1)[:, None]
    k = on * np.interp(long_, [5, 12, 30], [.35, .75, 1.0])
    c.relief_map((.0034 * hh + .00055 * hair + .0008 * hair2) * k, S)
    c.over(bald * smoothstep(.02, .3, bald) * smoothstep(.85, .4, bald) * (1 - on) * .45, np.array([.120, .036, .028]))      # inflamed rim
    # ---- ribs show through whatever hair there is
    c.over(np.clip(-rib, 0, 1) * trunk * on * .42, np.array([.050, .038, .030]))
    c.over(np.clip(rib, 0, 1) * trunk * on * .20, np.array([.330, .265, .190]))
    # ---- wounds: a bite on the haunch, one on the neck, both older than today
    ok = S * (1 - eye) * (1 - inside)
    pt.wound(c, (.150, -.440, .905), .042, axis=(.1, .5, -.85), depth=.007, seed=1361, squash=(1.4, 1.0, 1.25), only=ok, dry=.6)
    pt.wound(c, (-.118, .610, 1.120), .030, axis=(0, .9, .2), depth=.006, seed=1362, squash=(1.5, 1.4, .8), only=ok, dry=.65)
    for p0, p1 in (((.118, .100, 1.03), (.128, .030, .92)), ((.118, .135, 1.02), (.130, .070, .90)), ((.116, .168, 1.00), (.130, .110, .89))):       # claws of something
        a_, b_ = np.array(p0), np.array(p1)
        e_ = b_ - a_
        s_ = np.clip((P - a_) @ e_ / (e_ @ e_), 0, 1)
        d = np.linalg.norm(P - a_ - s_[:, None] * e_, axis=1) + .0035 * fb(40, 3, 1363)
        w_ = .0065 * np.sqrt(np.clip(4 * s_ * (1 - s_), .05, 1))
        c.over(smoothstep(w_ * 2.6, w_ * 1.1, d) * (x > 0) * S * .75, np.array([.120, .034, .026]), rough=.5)
        c.over(smoothstep(w_ * 1.1, w_ * .6, d) * (x > 0) * S * .95, np.array([.050, .008, .006]), rough=.34)
        c.relief_map(-.0030 * smoothstep(w_ * 1.5, w_ * .3, d) * (x > 0) * S, S)
    # ---- ears
    inn = ear * (1 - back_ear)
    ve = veins(P, 20, 1371)
    c.over(inn * .45, np.array([.230, .125, .105]) * (.7 + .55 * nz.fbm01(P, 17, 4, .6, 1372))[:, None], rough=.55)
    c.over(inn * ve * .55, np.array([.090, .024, .026]))
    c.over(inn * smoothstep(.75, .30, c.ao) * .75, np.array([.035, .018, .016]))
    c.over(inn * smoothstep(.2, .6, fb(26, 4, 1373)) * .45, np.array([.075, .045, .030]))                    # wax and mites
    for m, spots in ((-1, ((.62, .62, .034), (.36, 1.02, .026), (.97, -.10, .036))), (1, ((.50, -1.02, .017),))):
        b, u_, op = cs.EAR[m]
        op = norm(op - op @ u_ * u_)
        w_ax = np.cross(op, u_)
        for a, xx, r in spots:
            o = b + w_ax * xx * cs.EAR_W + u_ * a * cs.EAR_L
            dd = P - o
            d = np.hypot(dd @ w_ax, dd @ u_) / r + .22 * fb(34, 3, 1374)
            c.over(ear * smoothstep(1.55, 1.15, d) * .92, np.array([.036, .009, .007]) * (.6 + .9 * nz.fbm01(P, 50, 3, .6, 1375))[:, None], rough=.55)
            c.over(ear * smoothstep(1.17, 1.05, d) * .55 * smoothstep(-.2, .3, fb(40, 3, 1376)), np.array([.120, .020, .014]), rough=.40)
    # ---- nose, lips
    c.over(nose, np.array([.0150, .0130, .0130]) * (.7 + .7 * nz.fbm01(P, 40, 3, .6, 1381))[:, None], rough=.27)
    c.dt, c.db = c.dt * (1 - .9 * nose), c.db * (1 - .9 * nose)
    c.relief(lambda p: -.0007 * smoothstep(.42, .12, nz.worley(p, 210, 1382)[0]), nose)
    c.over(nose * smoothstep(.35, .7, fb(40, 4, 1383)) * .5, np.array([.140, .040, .032]), rough=.4)          # cracked
    c.over(nose * smoothstep(.6, .25, c.ao), np.array([.006, .004, .004]))
    c.over(lip * .92, np.array([.022, .014, .014]) * (.7 + .8 * nz.fbm01(P, 50, 3, .6, 1384))[:, None], rough=.30)
    c.over(pad * .95, np.array([.030, .025, .023]) * (.7 + .7 * nz.fbm01(P, 40, 3, .6, 1385))[:, None], rough=.75)
    # ---- mouth
    f_ = np.where(jaw > .5, (P - cs.HINGE) @ cs.JF, h[:, 1])
    flesh = mix(np.array([.225, .062, .055]) * (.70 + .55 * nz.fbm01(P, 34, 4, .6, 1391))[:, None], smoothstep(.170, .070, f_) * .93, (.020, .005, .005))
    flesh = mix(flesh, smoothstep(.05, .45, fb(26, 3, 1392)) * .45, (.050, .022, .024))         # black patches, as dogs have them
    c.over(inside, flesh, rough=.25)
    c.dt, c.db = c.dt * (1 - .9 * inside), c.db * (1 - .9 * inside)
    c.relief_map(.0022 * np.sin(2 * np.pi * h[:, 1] / .019) * inside * (jaw < .5) * (N[:, 2] < 0), inside)
    gum = np.concatenate([[cs.H(m * u[0], u[1], u[2] + .003) for u in cs.UP for m in (-1, 1)], [cs.JP(m * u[0], u[1], u[2] - .003) for u in cs.LOW for m in (-1, 1)]])
    gd = cKDTree(gum).query(P)[0]
    c.over(S * np.maximum(mouth, lip) * smoothstep(.022, .010, gd) * .85, np.array([.190, .040, .036]) * (.7 + .6 * nz.fbm01(P, 60, 3, .6, 1393))[:, None], rough=.22)
    c.alb = np.where(TO[:, None] > 0, np.array([.235, .080, .076]) * (.70 + .55 * nz.fbm01(P, 46, 3, .6, 1394))[:, None], c.alb)
    c.rough = np.where(TO > 0, .40, c.rough)
    c.over(TO * smoothstep(.0035, .0012, np.abs(x)) * (N @ cs.JU > .2) * .5, np.array([.080, .020, .020]))
    c.over(TO * smoothstep(.15, .5, fb(36, 4, 1395)) * .5, np.array([.300, .215, .165]), rough=.6)            # furred, dry
    c.relief(lambda p: .0006 * smoothstep(.45, .10, nz.worley(p, 210, 1396)[0]), TO)
    teeth_paint(c, gum, col=(.560, .465, .285), root=(.110, .055, .024), L=.015, seed=1397)
    c.over(TE * smoothstep(.86, .97, nz.ridged(nz.warp(P, 26, .01, 1398), 34, 1, .5, 1399)) * .6, np.array([.060, .028, .014]))
    # ---- eyes: skinned over
    for (o, r), m in zip(c.d["extra"]["sculpt"]["eyes"], (-1, 1)):
        near_ = np.linalg.norm(P - o, axis=1)
        rim = S * smoothstep(r * 1.62, r * 1.22, near_) * (1 - eye)
        c.over(rim * .90, np.array([.060, .018, .016]) * (.7 + .6 * nz.fbm01(P, 60, 3, .6, 1401))[:, None], rough=.30)
        e_ = eye * (near_ < r * 1.4)
        v = norm(P - o) @ norm(cs.HF @ np.array([.74 * m, .64, .14]))
        c.over(e_, np.array([.400, .425, .405]) * (.70 + .45 * nz.fbm01(P, 60, 4, .6, 1402))[:, None], rough=.13)
        c.over(e_ * smoothstep(.86, .93, v) * .42, np.array([.120, .150, .165]), rough=.10)                    # where the pupil was
        c.over(e_ * smoothstep(.72, .45, v) * .75, np.array([.200, .050, .040]), rough=.18)
        c.over(e_ * smoothstep(.55, .25, v) * .6, np.array([.050, .014, .013]))
        c.ao = np.where(e_ > .5, np.maximum(c.ao, .92), c.ao)
        # it runs: a dark track from the inner corner down beside the nose
        a_, b_ = o + cs.HF @ np.array([-.010 * m, .020, -.010]), cs.H(.036 * m, .262, .004)
        s_ = np.clip((P - a_) @ (b_ - a_) / ((b_ - a_) @ (b_ - a_)), 0, 1)
        d = np.linalg.norm(P - a_ - s_[:, None] * (b_ - a_), axis=1) + .004 * fb(50, 3, 1403)
        c.over(head * (1 - eye) * smoothstep(.0095, .004, d + .004 * s_) * .80, np.array([.030, .014, .011]), rough=.32)
        c.over(head * (1 - eye) * smoothstep(.011, .004, np.linalg.norm(P - a_, axis=1) + .003 * fb(70, 3, 1404)) * .85, np.array([.250, .205, .085]), rough=.35)
    c.dt, c.db = np.where(eye > .5, 0, c.dt), np.where(eye > .5, 0, c.db)
    # ---- claws
    horn(c, CL, np.broadcast_to(norm(np.array([0, 1.0, -.3])), P.shape), 1411)
    c.alb = np.where(CL[:, None] > 0, c.alb * np.array([.30, .27, .25]), c.alb)
    # ---- the aerial: yellowed tube, chewed, with its orange cap
    path = cs.AERIAL
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    fine_ = np.array([[np.interp(s, seg, path[:, i]) for i in range(3)] for s in np.linspace(0, seg[-1], 400)])
    al_ = np.linspace(0, 1, 400)[cKDTree(fine_).query(P)[1]]
    c.alb = np.where(AE[:, None] > 0, np.array([.420, .400, .330]) * (.75 + .4 * nz.fbm01(P, 60, 4, .6, 1421))[:, None], c.alb)
    c.rough = np.where(AE > 0, .42, c.rough)
    c.over(AE * smoothstep(.05, .5, fb(70, 3, 1422)) * smoothstep(.62, .40, al_) * .75, np.array([.090, .060, .042]))
    c.over(AE * smoothstep(.925, .945, al_), np.array([.560, .135, .018]) * (.75 + .4 * nz.fbm01(P, 60, 3, .6, 1423))[:, None], rough=.5)
    c.over(AE * smoothstep(.10, .05, al_) * .8, np.array([.230, .100, .050]), rough=.35, metal=.8)           # bare wire
    # ---- tufts
    nr = np.clip(np.round(c.x["nr"]).astype(int), 0, None)
    base, _, kind = c.d["extra"]["tuft"]
    sk = np.nonzero(S * (1 - inside) * (1 - eye) > .5)[0]
    at = sk[cKDTree(P[sk]).query(base)[1]]
    bc, bg = col[at][np.minimum(nr, len(at) - 1)], guard[at][np.minimum(nr, len(at) - 1)]
    kd = np.asarray(kind)[np.minimum(nr, len(at) - 1)]
    tip = np.clip(c.x["tip"], 0, 1)
    tcol = bc * (.85 + .35 * np.random.default_rng(1431).random(len(at))[np.minimum(nr, len(at) - 1)])[:, None]
    tcol = tcol * (.42 + .72 * smoothstep(0, .45, tip))[:, None]
    dark_ = np.where(kd == 0, .95, np.where(kd == 4, .60 + .5 * smoothstep(.75, .5, base[np.minimum(nr, len(at) - 1), 2]), .22 * bg))
    tcol = mix(tcol, dark_ * smoothstep(.20, .36, tip) * smoothstep(.62, .46, tip) * .40, pale * .85)
    tcol = mix(tcol, dark_ * smoothstep(.40, .60, tip + .07 * hair2 + .05 * hair3) * .95, black * .8)
    tcol = tcol * np.clip(1 + .30 * hair + .24 * hair2 + .12 * hair3, .30, 2.0)[:, None]
    c.alb = np.where(CO[:, None] > 0, tcol, c.alb)
    c.rough = np.where(CO > 0, .80, c.rough)
    c.relief_map((.0012 * hair2 + .0007 * hair) * CO, CO)
    c.ao = np.where(CO > 0, np.maximum(c.ao, .45 + .5 * tip), c.ao)
    # ---- blood: whatever it had last, it had it up to the neck
    B = np.clip(S * (1 - eye) + TE + TO + CO + AE * .8, 0, 1)
    gore = np.zeros(len(P))
    for args in (
            (cs.H(0, .335, -.030), .105, 1.0, 1441, (1.05, 1.45, .62), B * (1 - .75 * nose), .62),
            (cs.JP(0, .200, -.012), .125, 1.0, 1442, (1.0, 1.5, .80), B, .55),
            (cs.H(.045, .165, -.050), .075, .90, 1443, (1, 1.3, .75), B, .68),
            (cs.H(-.045, .150, -.055), .070, .85, 1451, (1, 1.3, .75), B, .68),
            ((0, .800, 1.045), .115, .92, 1444, (1.0, 1.4, .9), B, .75),
            ((.020, .590, .900), .135, .85, 1445, (1.0, .9, 1.5), B, .85),):
        gore = np.maximum(gore, splash(c, *args))
    c.over(S * smoothstep(.030, .012, gd) * (1 - eye) * (1 - nose) * .55, np.array([.060, .0050, .0040]), rough=.24)          # still wet along the teeth
    c.over(TE * smoothstep(-.05, .30, fb(40, 4, 1456)) * smoothstep(.014, .005, gd) * .55, np.array([.075, .008, .006]), rough=.22)
    for m, a in ((-1, .92), (1, .70)):
        gore = np.maximum(gore, .6 * splash(c, (.118 * m, .470, .055), .095, a, 1446 + m, (1.1, 1.4, 1.9), np.clip(S + CL, 0, 1), .80))
    c.over(gore * smoothstep(.35, .9, gore) * smoothstep(-.35, .35, fb(16, 5, 1457)) * .60, np.array([.026, .0050, .0036]), rough=.42)          # yesterday's, nearly black
    # ---- the desert
    grime(c, ok * (1 - .6 * nose) * (1 - .85 * gore), .16, seed=1451, ground=.42, dust_amount=.55, settle=.45, folds=.35)
    grime(c, CL, .14, seed=1452, ground=.35, dust_amount=.45, settle=.35, folds=.2)
    foot = rw(c, "LeftFingers", "RightFingers", "LeftToes", "RightToes", "LeftHand", "RightHand", "LeftFoot", "RightFoot") * S
    c.over(foot * smoothstep(-.15, .35, fb(20, 4, 1453)) * smoothstep(.24, .03, z) * .55, pt.DUST * 1.15, rough=.97)
    crowd.write_maps(c, double_sided=True, notes="Coyote, starved and mangy, 1.25 m at the withers (twice life size). Both eyes are gone milky. Chews on somebody's radio aerial")


# ================================================================ fly
def hexes(p, s):
    """Honeycomb over the plane: 1 in the middle of a cell, 0 where three meet. s: from one cell to the next."""
    k = 4 * np.pi / (np.sqrt(3) * s)
    w = sum(np.cos(k * (p[:, 0] * np.cos(a) + p[:, 1] * np.sin(a))) for a in np.radians((0, 60, 120)))
    return np.clip((w + 1.5) / 4.5, 0, 1)


def paint_fly():
    import fly_shapes as fs
    c = start("fly", None)
    P, N, R = c.P, c.N0, c.d["extra"]["rig"]
    S, WI, LO, PA, BR, AR, CL = (fm(c, k) for k in ("skin", "wings", "lobes", "paper", "bristles", "arista", "claws"))
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    side = np.abs(x)
    X = {k: np.clip(c.x[k], 0, 1) * S for k in ("eye", "limb", "feeler", "ocelli", "lips", "prob", "halt", "scut", "root")}
    head, prob, ab, limb_ = rw(c, "Head") * S, X["prob"], rw(c, "Abdomen") * S, X["limb"]
    head = head * (1 - prob)
    tho = np.clip(S - head - prob - ab - limb_, 0, 1)
    mix = tint_mix
    n1, n2, n3 = nz.fbm(P, 7, 4, .6, 1401), nz.fbm(P, 22, 4, .6, 1402), nz.fbm01(P, 90, 2, .5, 1403)
    ax = axes(c)
    # ---- thorax: black under a bloom of grey, with four stripes the bloom leaves out
    top = smoothstep(.05, .60, N[:, 2])
    seam = np.exp(-((y - .030 - .22 * side) / .014) ** 2)
    q = side + .004 * n2
    st = np.maximum(smoothstep(.013, .008, np.abs(q - .038)) * smoothstep(-.09, .02, y), smoothstep(.022, .014, np.abs(q - .098 - .02 * smoothstep(.1, -.1, y))) * (1 - .8 * seam))
    bloom = np.clip(top * (.52 + .42 * smoothstep(-.10, .22, y)) * (1 - .92 * st) + (1 - top) * (.34 + .30 * n1), 0, 1) * (.86 + .30 * n2)
    black = np.array([.014, .016, .022]) * (.8 + .5 * n3)[:, None]
    col = mix(black, bloom * .92, np.array([.165, .178, .205]) * (.82 + .30 * n3)[:, None])
    col = mix(col, X["scut"] * .55, np.array([.030, .044, .085]))
    c.alb = np.where(S[:, None] > 0, col, c.alb)
    c.rough = np.where(S > 0, .44 + .16 * bloom, c.rough)
    c.relief(lambda p: -.00045 * smoothstep(.30, .10, nz.worley(p, 85, 1404)[0]) + .00025 * nz.fbm(p, 70, 2, .55, 1405), tho)
    edges_dark(c, tho, np.array([.008, .008, .010]), .8)
    # ---- hind body: blued steel, darker where one plate slips under the next, frosted where the light rakes it
    f, on, k = fs.ring(P)
    belly = smoothstep(.02, -.03, z - .455 - .10 * (y + .30))
    b1 = nz.fbm01(nz.warp(P, 5, .05, 1411), 5, 4, .6, 1412)
    blue = mix(np.array([.020, .046, .122]) * np.ones((len(P), 1)), smoothstep(.45, .75, b1), (.018, .078, .120))
    blue = mix(blue, smoothstep(.46, .22, b1) * .75, (.038, .032, .108))
    blue = mix(blue, smoothstep(.030, .012, side + .006 * n2) * top * .55, (.006, .010, .034))
    blue = mix(blue, smoothstep(.70, .97, f + .05 * n2) * .92, (.004, .006, .016))
    frost = smoothstep(.02, .20, f) * smoothstep(.62, .30, f) * smoothstep(.06, .14, side) * np.clip(.5 + 1.1 * n1, 0, 1)
    blue = mix(blue, frost * .34, (.215, .250, .300))
    blue = mix(blue, belly * .75, (.022, .026, .042))
    blue = blue * (.82 + .36 * n3)[:, None]
    c.alb = c.alb * (1 - ab[:, None]) + blue * ab[:, None]
    c.rough = c.rough * (1 - ab) + (.25 + .16 * frost + .07 * n2 + .10 * belly) * ab
    c.metal = c.metal * (1 - ab) + ab * np.clip(.74 - .55 * frost - .4 * smoothstep(.8, .97, f) - .4 * belly, 0, 1)
    c.relief(lambda p: -.00055 * smoothstep(.34, .12, nz.worley(p, 72, 1413)[0]) + .00018 * nz.fbm(p, 90, 2, .5, 1414), ab)
    # ---- head: silver face, a dark stripe between the eyes, orange cheeks
    face = mix(np.array([.020, .019, .021]) * np.ones((len(P), 1)), smoothstep(.375, .410, y) * .88, np.array([.250, .245, .240]))
    stripe = smoothstep(.0225, .0165, side + .004 * n2) * smoothstep(.575, .605, z) * (y > .36)
    face = mix(face, stripe * .95, (.050, .017, .011))
    groove = smoothstep(.052, .040, side) * smoothstep(.612, .590, z) * smoothstep(.455, .480, z) * (y > .44)
    face = mix(face, groove * .55, (.125, .105, .090))
    jowl = smoothstep(.482, .456, z + .010 * n2) * smoothstep(.350, .385, y)
    face = mix(face, jowl * .90, np.array([.300, .112, .026]))
    face = face * (.76 + .34 * n3 + .25 * n2)[:, None]
    c.alb = c.alb * (1 - head[:, None]) + face * head[:, None]
    c.rough = c.rough * (1 - head) + (.50 - .12 * jowl) * head
    c.relief(lambda p: .00030 * nz.fbm(p, 80, 3, .6, 1421), head)
    edges_dark(c, head, np.array([.016, .010, .008]), .8)
    # eyes: four thousand each, and none of them blinks
    eye = smoothstep(.35, .65, X["eye"])
    c.over(smoothstep(.02, .30, X["eye"]) * (1 - eye) * .8, np.array([.030, .012, .010]))
    qx = (side - .116) / .094, (y - .392) / .100, (z - .564) / .148
    r_ = np.maximum(np.sqrt(qx[0] ** 2 + qx[1] ** 2 + qx[2] ** 2), 1e-6)
    lat = np.arcsin(np.clip(qx[2] / r_, -1, 1))
    az = np.arctan2(qx[1], qx[0]) - .75
    az = (az + np.pi) % (2 * np.pi) - np.pi
    hx = hexes(np.stack([az * np.cos(lat) * .100, lat * .140], -1), .0066)
    red = np.array([.128, .024, .013]) * np.ones((len(P), 1))
    red = mix(red, smoothstep(.35, .75, nz.fbm01(P, 9, 4, .6, 1422)) * .60, (.066, .012, .009))
    red = mix(red, smoothstep(.75, .20, np.hypot(az * np.cos(lat), lat + .1)) * .55, (.034, .007, .006))
    red = mix(red, smoothstep(.95, 1.35, np.abs(lat)) * .6, (.040, .012, .010))
    dull = smoothstep(.10, .40, nz.fbm(nz.warp(P, 14, .03, 1424), 11, 4, .62, 1425)) * smoothstep(-.4, .9, N[:, 2] + .4)      # nobody wipes them
    red = mix(red, dull * .34, (.120, .098, .080))
    red = red * (.42 + .80 * smoothstep(.12, .60, hx))[:, None]
    c.alb = c.alb * (1 - eye[:, None]) + red * eye[:, None]
    c.rough = c.rough * (1 - eye) + (.19 + .22 * smoothstep(.35, .05, hx) + .22 * dull) * eye
    c.metal = c.metal * (1 - eye)
    c.dt, c.db = c.dt * (1 - eye), c.db * (1 - eye)
    c.relief_map(.0012 * smoothstep(.0, .75, hx) * eye, eye)
    c.ao = np.where(eye > .5, np.maximum(c.ao, .80), c.ao)
    c.over(X["ocelli"] * .95, np.array([.330, .120, .030]), rough=.10)
    fe = X["feeler"] * (z < .640)
    c.over(fe * .96, mix(np.array([.058, .036, .028]) * np.ones((len(P), 1)), smoothstep(.572, .590, z), (.235, .085, .024)) * (.7 + .5 * n3)[:, None], rough=.55)
    c.relief_map(.0008 * nz.fbm(P * [1, 1, .4], 90, 2, .5, 1423) * fe, fe)
    # ---- the sponge
    pc = np.array([.052, .027, .018]) * (.7 + .6 * nz.fbm01(P, 20, 4, .6, 1431))[:, None]
    c.alb = c.alb * (1 - prob[:, None]) + pc * prob[:, None]
    c.rough = c.rough * (1 - prob) + (.26 + .1 * n2) * prob
    lips = X["lips"]
    gut_ = np.sin(2 * np.pi * (y + .35 * side + .004 * n2) / .0078)
    fl = np.array([.250, .145, .108]) * (.72 + .30 * nz.fbm01(P, 30, 4, .6, 1432))[:, None] * (.80 + .22 * gut_)[:, None]
    c.alb = c.alb * (1 - lips[:, None]) + fl * lips[:, None]
    c.rough = c.rough * (1 - lips) + .20 * lips
    c.relief_map(.0014 * gut_ * lips, lips)
    # ---- legs: black lacquer, dust on the thighs, pale soles
    leg = np.array([.017, .014, .014]) * (.7 + .7 * nz.fbm01(P, 16, 4, .6, 1441))[:, None]
    c.alb = c.alb * (1 - limb_[:, None]) + leg * limb_[:, None]
    c.rough = c.rough * (1 - limb_) + (.36 + .1 * n2) * limb_
    fib = nz.fbm(P - np.sum(P * ax, -1, keepdims=True) * ax * .92, 130, 2, .6, 1442)
    c.relief_map(.0006 * fib * limb_, limb_)
    for s in ("Left", "Right"):
        for u_, f_ in (("UpperArm", "Hand"), ("MidUpper", "MidTip"), ("UpperLeg", "Foot")):
            c.over(rw(c, s + u_) * limb_ * smoothstep(-.1, .45, n1 + .2 * N[:, 2]) * .45, np.array([.140, .148, .165]), rough=.6)
            d = np.linalg.norm(P - R.t(s + f_), axis=1)
            c.over(limb_ * smoothstep(.024, .014, d) * .75, np.array([.330, .270, .180]), rough=.5)
            a, e = R.j(s + f_), R.t(s + f_) - R.j(s + f_)
            t = np.sum((P - a) * e, -1) / (e @ e)
            for g in (.0, .44, .60, .73, .84):
                c.over(rw(c, s + f_) * limb_ * smoothstep(.035, .012, np.abs(t - g)) * .28, np.array([.085, .050, .030]))
    c.over(X["halt"] * .95, np.array([.480, .370, .175]) * (.75 + .4 * n3)[:, None], rough=.42)
    c.over(X["root"] * .80, np.array([.190, .088, .032]) * (.6 + .7 * nz.fbm01(P, 26, 4, .6, 1451))[:, None], rough=.38)
    # ---- bristles, feathers, claws
    for m_ in (BR, AR, CL):
        c.alb = np.where(m_[:, None] > 0, np.array([.013, .011, .011]), c.alb)
        c.rough = np.where(m_ > 0, .40, c.rough)
        c.ao = np.where(m_ > 0, np.maximum(c.ao, .75), c.ao)
    whisk = BR * rw(c, "Head") * smoothstep(.462, .452, z) * (y < .492)
    c.over(whisk * .95, np.array([.420, .170, .040]))
    c.over(CL * .6, np.array([.060, .030, .016]))
    # ---- wings: veins the colour of tea, paler towards the end
    u, v = np.clip(c.x["wu"], 0, 1), c.x["wv"]
    w = mix(np.array([.052, .024, .011]) * np.ones((len(P), 1)), smoothstep(.30, 1.0, u) * .60, (.125, .088, .058))
    w = mix(w, smoothstep(.16, .03, u) * .75, (.260, .135, .045))
    w = mix(w, (np.abs(v) > .09) * smoothstep(.1, .5, u) * (c.x["tube"] < .5) * .45, (.180, .170, .165))                  # the hem
    c.alb = np.where(WI[:, None] > 0, w * (.75 + .5 * n3)[:, None], c.alb)
    c.rough = np.where(WI > 0, .34, c.rough)
    c.ao = np.where(WI > 0, 1.0, c.ao)
    lobe = mix(np.array([.560, .505, .390]) * np.ones((len(P), 1)), smoothstep(.70, 1.0, np.clip(c.x["wu"], 0, 1)) * .55, (.300, .215, .115))
    c.alb = np.where(LO[:, None] > 0, lobe * (.72 + .45 * nz.fbm01(P, 24, 4, .6, 1461))[:, None], c.alb)
    c.rough = np.where(LO > 0, .55, c.rough)
    c.ao = np.where(LO > 0, np.maximum(c.ao, .70), c.ao)
    # ---- the strip: glue the colour of cough syrup, brown paper under it, what else it has caught
    pu, pv, back = np.clip(c.x["pu"], 0, 1), np.clip(c.x["pv"], 0, 1), c.x["back"] > .5
    W, H = fs.PAPER_W, 2.27 * fs.PAPER_W * 2 * .985
    H = float(np.linalg.norm(np.diff(np.array([(.020, -.385, .30), (.026, -.440, .32)] + list(fs.PAPER)), axis=0), axis=1).sum())
    g2 = np.stack([pu * W, pv * H, 0 * pu], -1)
    kraft = np.array([.330, .225, .115]) * (.78 + .36 * nz.fbm01(g2 * [1, .35, 1], 90, 3, .6, 1471))[:, None]
    run = nz.fbm(g2 * [1, .16, 1], 38, 4, .6, 1472)
    glue = smoothstep(-.42, -.10, run + .9 * (.5 - np.abs(pu - .5)) - .16)
    gc = mix(np.array([.300, .125, .016]) * np.ones((len(P), 1)), smoothstep(-.1, .5, run), (.420, .215, .035))
    gc = mix(gc, smoothstep(.0, .5, -run) * .6, (.130, .042, .008))
    strip = mix(kraft, glue * .90, gc)
    bub = smoothstep(.20, .08, nz.worley(g2, 60, 1473)[0]) * glue
    strip = mix(strip, bub * .5, (.560, .330, .080))
    edge = smoothstep(.10, .03, np.minimum(pu, 1 - pu) + .02 * run)
    strip = mix(strip, edge * .55, (.300, .210, .115))
    tm = text_mask("BEST BEFORE 06/2009", 150, .03, 8)
    tw = H * .60
    th = tw * tm.shape[0] / tm.shape[1]
    tu, tv = (pv * H - (H * .36)) / tw, .5 + (pu - .74) * W / th * np.where(back, -1, 1)
    from scipy.ndimage import map_coordinates
    ink = map_coordinates(tm, [np.clip(tv, 0, 1) * (tm.shape[0] - 1), np.clip(tu, 0, 1) * (tm.shape[1] - 1)], order=1) * (tu > 0) * (tu < 1) * (tv > 0) * (tv < 1)
    strip = mix(strip, ink * .82, (.050, .012, .010))
    caught = np.zeros(len(P))
    for i, (a0, b0, L_, an, bk) in enumerate(((.30, .60, .030, 35, 0), (.62, .83, .024, -60, 0), (.36, .47, .020, 100, 1), (.40, .88, .028, 10, 1))):
        q_ = np.stack([(pu - a0) * W, (pv - b0) * H], -1)
        ca, sa = np.cos(np.radians(an)), np.sin(np.radians(an))
        a_, b_ = (q_[:, 0] * ca + q_[:, 1] * sa) / L_, (-q_[:, 0] * sa + q_[:, 1] * ca) / L_
        on_ = (back == bool(bk)) * PA
        for sg in (-1, 1):                    # two wings, six legs
            wx, wy = a_ + .28, b_ - sg * .30
            c_ = np.clip(1.25 - np.hypot((wx * .92 + wy * .38 * sg) / .55, (wy * .92 - wx * .38 * sg) / .20), 0, 1)
            strip = mix(strip, smoothstep(.25, .32, c_) * on_ * .55, (.520, .440, .300))
            for g in (-.18, .05, .28):
                e = np.abs(a_ - g - .35 * (np.abs(b_) - .1) * (1 if g > 0 else -1))
                strip = mix(strip, smoothstep(.05, .02, e) * (b_ * sg > 0) * (np.abs(b_) < .52) * on_ * .85, (.022, .014, .010))
        bd = np.minimum(np.hypot(a_ / .50, b_ / .17), np.hypot((a_ - .50) / .16, b_ / .16))
        k_ = smoothstep(1.08, .92, bd) * on_
        strip = mix(strip, k_ * .97, (.016, .013, .013))
        caught = np.maximum(caught, k_ * np.sqrt(np.clip(1 - np.minimum(bd, 1) ** 2, 0, 1)))
    c.alb = np.where(PA[:, None] > 0, strip, c.alb)
    c.rough = np.where(PA > 0, np.clip(.62 - .50 * glue + .10 * edge + .2 * (caught > .1), .1, .9), c.rough)
    c.relief_map((.0016 * smoothstep(-.3, .5, run) * glue + .0010 * bub + .0050 * caught) * PA, PA)
    c.ao = np.where(PA > 0, np.maximum(c.ao, .65), c.ao)
    # ---- where it has been: something red on the sponge and the front feet, grease on its back
    S1 = np.clip(S * (1 - eye) + BR + CL, 0, 1)
    splash(c, np.array([0, .470, .250]), .070, .80, 1481, (1.1, 1.2, .8), S1, .45)
    splash(c, np.array([.0, .480, .440]), .050, .45, 1482, (1.4, .8, .8), S1, .70)
    for m in (-1, 1):
        splash(c, np.array([.305 * m, .500, .075]), .060, .70, 1483 + m, (1, 1, 1.4), S1, .65)
    dirt = np.array([.045, .040, .034])
    grime(c, S * (1 - .92 * eye) * (1 - .35 * ab), .16, seed=1491, ground=.05, dust_amount=.40, settle=.45, col=dirt, dust=FLOOR_DUST)
    grime(c, LO, .20, seed=1492, ground=0, dust_amount=.2, settle=.3, col=dirt, dust=FLOOR_DUST)
    hairs(c, tho * top, 3, 1493, (.08, .20), .0011, (.42, .39, .34))
    crowd.write_maps(c, double_sided=True, notes="Bluebottle. The wings are nets of veins, three blades a side (bones *Wing1-3) spread over the stroke: no transparency needed. Paper1-3: a strip of fly paper that came along")


if __name__ == "__main__":
    for i in sys.argv[1:]:
        t = time.time()
        globals()["paint_" + i]()
        print(i, "painted in %.0fs" % (time.time() - t))
