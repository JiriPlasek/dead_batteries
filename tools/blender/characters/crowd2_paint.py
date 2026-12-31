"""Paints the crowd of acts 2 and 3. venv: python crowd2_paint.py grey [...]"""
import contextlib
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crowd_paint import *  # noqa

ICHOR = np.array([0.013, 0.060, 0.007])   # fresh, thin
ICHOR_DRY = np.array([0.0075, 0.0165, 0.0065])
GLOW = np.array([0.20, 0.92, 0.07])       # the only green in the hordes that is this strong
BONES = ("Head", "Jaw", "Neck")


@contextlib.contextmanager
def ichor():
    """Splashes and runs come out green for as long as this lasts."""
    a = pt.WET, pt.DRY
    pt.WET, pt.DRY = ICHOR, ICHOR_DRY
    try:
        yield
    finally:
        pt.WET, pt.DRY = a


def along(P, a, b):
    """Distance to the segment a-b and the metres walked along it."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    e = b - a
    L = np.linalg.norm(e)
    s = np.clip((P - a) @ e / (L * L), 0, 1)
    return np.linalg.norm(P - a - s[:, None] * e, axis=1), s * L


def alien_skin(c, m, base=(0.205, 0.216, 0.208), violet=(0.128, 0.108, 0.150), green=(0.140, 0.165, 0.118), pale=(0.340, 0.345, 0.320), dark=(0.050, 0.055, 0.062), seed=3, wet=0.36,
               back=0.75, veins=0.7, pebble=1.0, zoom=1.0, top=None):
    """Cold, damp hide: marbled underneath, darker and freckled on crown and back, thin where bone pushes from below.
    zoom < 1: the same pattern on a larger body. top: how much each texel belongs to the back (-1..1), if it does not stand upright."""
    P, N, z_ = c.P * zoom, c.N0, 1 / zoom
    S = m.astype(float)
    q = nz.warp(P, 8, 0.03, seed)
    a = np.asarray(base) * (0.80 + 0.40 * nz.fbm01(q, 15, 4, 0.6, seed + 1))[:, None]
    mix = lambda a, k, col: a * (1 - k[:, None]) + np.asarray(col) * k[:, None]
    a = mix(a, 0.72 * smoothstep(-0.05, 0.45, nz.fbm(q, 6, 4, 0.55, seed + 2)), violet)
    a = mix(a, 0.50 * smoothstep(0.05, 0.55, nz.fbm(q, 9, 4, 0.55, seed + 3)), green)
    net = nz.ridged(nz.warp(P, 20, 0.012, seed + 4), 16, 3, 0.55, seed + 5)  # marbling, like cold legs
    a = mix(a, 0.50 * smoothstep(0.50, 0.90, net), violet)
    # darker towards the back, broken up into freckles
    up = np.clip(0.75 * -N[:, 1] + 0.55 * np.maximum(N[:, 2], 0) if top is None else top, -1, 1)
    f = up + 0.55 * nz.fbm(P, 11, 4, 0.6, seed + 6)
    a = mix(a, back * 0.95 * smoothstep(-0.10, 0.70, f), dark)
    f1, _, cell = nz.worley(nz.warp(P, 60, 0.003, seed + 7), 92, seed + 8)
    a = mix(a, back * smoothstep(0.34, 0.20, f1) * (cell < 0.62) * smoothstep(-0.30, 0.45, f), np.asarray(dark) * 0.62)
    f1, _, cell = nz.worley(P, 41, seed + 9)
    a = mix(a, back * 0.8 * smoothstep(0.32, 0.18, f1 + 0.10 * nz.fbm(P, 120, 2, 0.5, seed)) * (cell < 0.40) * smoothstep(-0.10, 0.6, f), np.asarray(dark) * 0.5)
    c.alb[m] = a[m]
    # bone and folds
    cav = c.cavity(3.0)
    c.over(np.clip(cav, 0, 1) ** 0.8 * 0.55 * S, pale)
    c.over(np.clip(-cav, 0, 1) ** 0.8 * 0.62 * S, np.asarray(dark) * 0.75)
    # vessels, two sizes
    w = nz.warp(P, 13, 0.020, seed + 10, 3)
    where = smoothstep(-0.25, 0.30, nz.fbm(P, 4.5, 2, 0.5, seed + 11))
    v = smoothstep(0.88, 0.975, nz.ridged(w, 8.5, 1, 0.5, seed + 12)) + 0.65 * smoothstep(0.90, 0.98, nz.ridged(nz.warp(P, 30, 0.009, seed + 13, 3), 19, 1, 0.5, seed + 14))
    v = np.clip(v, 0, 1) * where
    c.over(v * veins * 0.80 * S, np.array([0.040, 0.040, 0.080]))
    c.relief(lambda p: 0.0016 * z_ * smoothstep(0.86, 0.98, nz.ridged(nz.warp(p * zoom, 13, 0.020, seed + 10, 3), 8.5, 1, 0.5, seed + 12)), where * veins * S)
    c.rough[m] = np.clip(wet + 0.20 * nz.fbm(P, 24, 4, 0.6, seed + 15) + 0.10 * nz.fbm(P, 140, 2, 0.5, seed + 16), 0.22, 0.85)[m]
    # hide
    c.relief(lambda p: z_ * (0.00032 * nz.fbm(p * zoom, 130, 3, 0.6, seed + 17) + 0.0010 * nz.fbm(p * zoom, 24, 2, 0.5, seed + 18)), pebble * S)
    f1, _, _ = nz.worley(P, 330, seed + 19)
    c.relief_map(0.00022 * z_ * smoothstep(0.05, 0.6, f1) * S, pebble * S)


def creases(c, w, axis=(0, 0, 1), freq=95, depth=0.0014, seed=5, colour=0.35):
    """Fine folds across `axis` (one direction or one per texel) where the mask w is set."""
    ax = norm(np.asarray(axis, float))
    f = lambda p: nz.ridged((p - np.sum(p * ax, -1, keepdims=True) * ax) * 0.16 + np.sum(p * ax, -1, keepdims=True) * ax, freq, 2, 0.5, seed)
    k = f(c.P)
    c.over(smoothstep(0.45, 0.95, k) * w * colour, np.array([0.040, 0.040, 0.045]))
    c.relief(lambda p: -depth * smoothstep(0.35, 1.0, f(p)), w)


def tips(c, w=0.75, col=(0.040, 0.040, 0.046)):
    """Fingers and toes die off first."""
    k = np.zeros(len(c.P))
    for s in ("Left", "Right"):
        for f in ("Thumb", "Index", "Middle", "Ring", "Little"):
            j = c.J[s + f + "Distal"]
            t = c.T.get(s + f + "Distal", c.T.get(s + f, j))
            d = (c.P - j) @ norm(np.asarray(t) - j)
            k = np.maximum(k, cw(c, s + f + "Distal", s + f + "Intermediate") * smoothstep(-0.025, 0.022, d))
        k = np.maximum(k, cw(c, s + "Toes") * smoothstep(0.015, 0.055, (c.P - c.J[s + "Toes"])[:, 1]) * 0.8)
    c.over(k * w * fm(c, "skin"), np.asarray(col), rough=0.38)


def staples(c, path, S, gap=0.0145, wide=0.0115, seed=91, bad=0.25):
    """A long cut that was closed in a hurry: dark slit, puckered lips, metal staples across."""
    P = c.P
    best, run = np.full(len(P), 9.0), np.zeros(len(P))
    ax = np.zeros_like(P)
    s0 = 0.0
    for a, b in zip(path[:-1], path[1:]):
        d, s = along(P * [1, 0, 1], np.asarray(a) * [1, 0, 1], np.asarray(b) * [1, 0, 1])
        k = d < best
        best = np.where(k, d, best)
        run = np.where(k, s + s0, run)
        ax[k] = norm(np.asarray(b) * [1, 0, 1] - np.asarray(a) * [1, 0, 1])
        s0 += np.linalg.norm((np.asarray(b) - np.asarray(a)) * [1, 0, 1])
    d = best + 0.0011 * nz.fbm(P, 90, 3, 0.6, seed)
    c.over(smoothstep(0.013, 0.003, d) * 0.65 * S, np.array([0.105, 0.075, 0.095]))      # bruised
    c.over(smoothstep(0.0062, 0.0040, d) * smoothstep(0.0018, 0.0032, d) * 0.55 * S, np.array([0.330, 0.310, 0.270]))
    open_ = 0.0016 + 0.0016 * smoothstep(0.1, 0.6, nz.fbm(P, 22, 2, 0.5, seed + 1))
    c.over(smoothstep(open_ + 0.0008, open_ - 0.0004, d) * S, np.array([0.006, 0.010, 0.006]), rough=0.30)
    c.relief_map((0.0016 * smoothstep(0.0095, 0.0035, d) - 0.0038 * smoothstep(0.0030, 0.0008, d)) * S, S)
    n = np.round(run / gap)
    rng = np.random.default_rng(seed)
    lost = rng.random(400) < bad
    t = np.abs(run - n * gap + 0.12 * d * np.sign(rng.random(400) - 0.5)[n.astype(int) % 400])
    bar = smoothstep(0.0016, 0.0008, t) * smoothstep(wide / 2 + 0.0008, wide / 2, best) * ~lost[n.astype(int) % 400] * S
    c.over(bar, np.array([0.46, 0.45, 0.43]), rough=0.30, metal=0.9)
    c.relief_map(0.0010 * bar, S)
    for e in (-1, 1):  # the holes they go into
        c.over(smoothstep(0.0024, 0.0010, np.hypot(run - n * gap, best - wide / 2)) * S * 0.7, np.array([0.030, 0.018, 0.024]))
    return best, run


def glowing(c, m, a, b, seed=7):
    """Tube of something that should be behind lead glass."""
    d, s = along(c.P, a, b)
    L = np.linalg.norm(np.asarray(b) - np.asarray(a))
    k = np.minimum(s, L - s) / L
    bub = nz.fbm01(c.P, 150, 3, 0.6, seed)
    c.alb[m] = (GLOW * (0.62 + 0.38 * smoothstep(0.0, 0.25, k))[:, None] * (0.80 + 0.35 * bub[:, None]))[m]
    c.alb[m] = np.clip(c.alb[m] + 0.10 * smoothstep(0.66, 0.8, bub)[m][:, None], 0, 0.95)
    c.rough[m] = 0.12
    c.ao[m] = 1.0
    return k


def cast(c, m, col, rough=0.45, seed=11, wear=0.6, paint=None):
    """Cast metal; with `paint` the metal only shows where hands and doorframes have been."""
    steel(c, m, col, rough, seed)
    M = m.astype(float)
    e = np.clip(c.cavity(1.6), 0, 1)
    c.relief(lambda p: 0.00022 * nz.fbm(p, 210, 2, 0.6, seed + 2), M)
    if paint is not None:
        chip = np.clip(1.5 * e + 0.55 * smoothstep(0.15, 0.55, nz.fbm(c.P, 42, 5, 0.65, seed + 3)) * wear, 0, 1)
        k = smoothstep(0.55, 0.30, chip) * M
        c.over(k, np.asarray(paint) * (0.80 + 0.40 * nz.fbm01(c.P, 24, 4, 0.6, seed + 4))[:, None], rough=0.52, metal=0.0)
        c.over(smoothstep(0.30, 0.42, chip) * smoothstep(0.62, 0.50, chip) * M * 0.7, np.asarray(paint) * 0.35)
    else:
        c.over(e * wear * M, np.clip(np.asarray(col) * 2.0, 0, 0.7), rough=rough * 0.75)
    c.over(np.clip(1 - c.ao, 0, 1) * 0.6 * M, np.array([0.012, 0.011, 0.010]), rough=0.8, metal=0.1)


def local(c, k=0):
    """Texels in the frame of an extra bone: x right, y muzzle, z up."""
    _, _, p, F = c.d["extra"]["bones"][k][:4]
    return (c.P - np.asarray(p)) @ np.asarray(F)


# ================================================================ grey
def paint_grey():
    c = start("grey", None)
    J, P, N = c.J, c.P, c.N0
    S = fm(c, "skin")
    sc = c.d["extra"]["sculpt"]
    alien_skin(c, c.mask("skin"))
    front = smoothstep(0.05, 0.45, N[:, 1])
    trunk = cw(c, *TORSO) * S
    # thin, tight skin over the skull
    head = cw(c, "Head", "Jaw") * S
    crown = head * smoothstep(1.40, 1.50, P[:, 2])
    c.over(crown * 0.30 * smoothstep(-0.2, 0.5, nz.fbm(P, 13, 4, 0.6, 205)), np.array([0.190, 0.165, 0.180]), rough=0.30)
    c.rough = np.where(head > 0.5, c.rough - 0.07, c.rough)
    # round the eyes
    d = np.min([np.linalg.norm(((P - e) @ F) / (np.array(sc["dims"]) * [1.0, 1.0, 1.6]), axis=1) for e, F in sc["eyes"].values()], 0)
    c.over(smoothstep(1.85, 1.02, d + 0.22 * nz.fbm(P, 32, 3, 0.6, 206)) * 0.78 * S, np.array([0.050, 0.043, 0.056]), rough=0.30)
    c.over(smoothstep(1.16, 1.03, d) * 0.85 * S, np.array([0.016, 0.014, 0.017]), rough=0.20)
    creases(c, smoothstep(2.3, 1.2, d) * S * 0.8, (0, 0.2, 1), 130, 0.0009, 207, 0.25)
    # mouth
    y0, mz, mw = sc["mouth"]
    r = np.linalg.norm((P - [0, y0, mz]) / [mw * 1.25, 0.03, 0.011], axis=1)
    c.over(smoothstep(1.35, 0.6, r) * 0.70 * S, np.array([0.075, 0.055, 0.066]), rough=0.30)
    c.over(np.maximum(smoothstep(0.0022, 0.0006, np.abs(P[:, 2] - mz + 0.0035 * (P[:, 0] / mw) ** 2)) * smoothstep(1.0, 0.85, np.abs(P[:, 0]) / mw) * (r < 1.3), smoothstep(0.35, 0.10, c.ao) * (r < 1.4)) * S, np.array([0.006, 0.006, 0.006]), rough=0.25)
    for m_ in (-1, 1):  # two slits for a nose
        q = (P - [0.0078 * m_, 0, mz + 0.036]) @ np.array([[np.cos(0.4), 0, 0.4 * m_], [0, 1, 0], [-0.4 * m_, 0, np.cos(0.4)]]).T
        r = np.hypot(q[:, 0] / 0.0024, q[:, 2] / 0.0068)
        c.over(smoothstep(2.2, 1.0, r) * 0.5 * head * front, np.array([0.050, 0.040, 0.050]))
        c.over(smoothstep(1.15, 0.75, r) * head * front, np.array([0.006, 0.006, 0.007]), rough=0.3)
    # creases where it bends
    neck = cw(c, "Neck") * S
    creases(c, neck * 0.9, (0, -0.2, 1), 85, 0.0016, 208)
    for s in ("Left", "Right"):
        for j, r0 in (("LowerArm", 0.050), ("Hand", 0.034), ("LowerLeg", 0.060), ("Foot", 0.050)):
            a = norm(J[s + {"LowerArm": "Hand", "Hand": "MiddleProximal", "LowerLeg": "Foot", "Foot": "Toes"}[j]] - J[s + j])
            creases(c, smoothstep(r0, r0 * 0.35, np.linalg.norm(P - J[s + j], axis=1)) * S * 0.85, a, 110, 0.0014, 209)
        for f in ("Index", "Middle", "Ring"):
            for k in ("Proximal", "Intermediate", "Distal"):
                creases(c, smoothstep(0.016, 0.007, np.linalg.norm(P - J[s + f + k], axis=1)) * S, CR[HI[s + f + k]][:, 1], 230, 0.0010, 210, 0.45)
    tips(c)
    # the cut from shoulder to shoulder and down, closed with what was in the drawer
    lim = S * front * smoothstep(0.5, 0.8, trunk)
    y = (0, 0.985)
    for path, sd in (([(0.066, 0, 1.074), (0.030, 0, 1.022), (0.0, 0, 0.985)], 91), ([(-0.066, 0, 1.074), (-0.030, 0, 1.022), (0.0, 0, 0.985)], 92), ([(0.0, 0, 0.985), (0.002, 0, 0.90), (0.0, 0, 0.782)], 93)):
        staples(c, np.array(path, float), lim, seed=sd)
    with ichor():
        low = S * front * smoothstep(0.5, 0.8, cw(c, *TORSO, "LeftUpperLeg", "RightUpperLeg"))
        pt.runs(c, [(0.066, 1.072), (0.030, 1.020), (0.0, 0.985)], 9, (0.0020, 0.0042), (0.02, 0.13), 211, low, dry=0.30, pool=0.7)
        pt.runs(c, [(-0.066, 1.072), (-0.030, 1.020), (0.0, 0.985)], 8, (0.0020, 0.0042), (0.02, 0.11), 212, low, dry=0.20, pool=0.8)
        pt.runs(c, [(0.0, 0.985), (0.002, 0.90), (0.0, 0.79)], 12, (0.0025, 0.0055), (0.03, 0.20), 213, low, dry=0.10, wobble=0.013, pool=1.0)
        for s, k in (("Left", 0.55), ("Right", 0.30)):
            splash(c, J[s + "Hand"], 0.055, k, 217, only=cw(c, s + "Hand", s + "LowerArm", *[s + f + "*" for f in ("Index", "Middle", "Ring", "Thumb")]) * S, dry=0.8)
        for m_, sd in ((1, 218), (-1, 219)):  # something runs from the nose as well
            pt.runs(c, [(0.0068 * m_, mz + 0.032), (0.0084 * m_, mz + 0.030)], 2, (0.0016, 0.0024), (0.020, 0.052 + 0.016 * m_), sd, head * front, dry=0.0, pool=0.0, wobble=0.003)
        pt.runs(c, [(-mw * 0.9, mz - 0.004), (-mw * 0.7, mz - 0.003)], 2, (0.0016, 0.0024), (0.02, 0.05), 220, head * front, dry=0.1, pool=0.0)
    # stamped, banded and tagged
    t = decal(c, c.mask("skin"), text_mask("07", 150, 0.04, 8), (-0.052, 0.08, 1.030), (-1, 0, 0), (0, 0, 1), 0.044, (0, 1, 0))
    chip = smoothstep(-0.40, 0.05, nz.fbm(P, 70, 4, 0.65, 221))
    c.over(t * (0.35 + 0.45 * chip) * trunk, np.array([0.016, 0.018, 0.028]), rough=0.55)
    W, E = J["LeftHand"], J["LeftLowerArm"]
    u = (P - W) @ norm(E - W)
    band = smoothstep(0.0072, 0.0060, np.abs(u - 0.030)) * cw(c, "LeftLowerArm", "LeftHand") * S
    c.over(band, np.array([0.55, 0.54, 0.50]), rough=0.45)
    an = np.arctan2((P - W) @ frame_x(E - W), (P - W) @ np.cross(norm(E - W), frame_x(E - W)))
    c.over(band * (np.abs(u - 0.030) < 0.0030) * (((an * 9) % 1) < 0.6) * (np.abs(an) < 1.4), np.array([0.05, 0.05, 0.07]))
    c.relief_map(0.0014 * band, S)
    # ---- eyes: two wet black holes
    m = c.mask("eyes")
    c.alb[m] = np.array([0.0045, 0.0045, 0.0052]) * (0.8 + 0.5 * nz.fbm01(P[m], 60, 3, 0.5, 231))[:, None]
    c.rough[m] = 0.075 + 0.05 * nz.fbm01(P[m], 50, 3, 0.5, 232)
    c.ao[m] = np.maximum(c.ao[m], 0.85)
    # ---- gear
    m = c.mask("belt")
    c.alb[m] = np.array([0.026, 0.027, 0.028]) * (0.75 + 0.5 * nz.fbm01(P[m], 40, 4, 0.6, 241))[:, None]
    c.rough[m] = 0.82
    c.relief(lambda p: 0.0006 * nz.fbm(p, 420, 2, 0.5, 242, scale=(1, 1, 0.3)), fm(c, "belt"))
    worn(c, fm(c, "belt"), 0.6, 243, 2.6)
    cast(c, c.mask("buckle"), (0.32, 0.31, 0.29), 0.35, 245)
    cast(c, c.mask("pack"), (0.26, 0.255, 0.25), 0.42, 246, 0.8, paint=(0.052, 0.058, 0.050))
    back = np.asarray(J["UpperChest"], float)
    k = fm(c, "pack") * smoothstep(0.4, 0.7, -N[:, 1]) * (np.abs(P[:, 0]) < 0.030) * (np.abs(P[:, 2] - 1.014) < 0.034) * smoothstep(-0.45, -0.10, nz.fbm(P, 80, 4, 0.65, 247))
    c.over(k, np.where((((P[:, 0] + P[:, 2]) / 0.0180) % 1 < 0.5)[:, None], np.array([0.40, 0.27, 0.03]), np.array([0.012, 0.012, 0.012])), rough=0.55, metal=0.0)
    Q = local(c)
    g = c.mask("gun")
    cast(c, g, (0.150, 0.150, 0.158), 0.36, 248, 0.55)
    G = g.astype(float)
    brass = G * ((Q[:, 1] > 0.112) & (Q[:, 1] < 0.170) & (np.hypot(Q[:, 0], Q[:, 2] - 0.038) > 0.0085))
    c.over(brass, np.array([0.40, 0.235, 0.085]) * (0.6 + 0.7 * nz.fbm01(P, 90, 4, 0.6, 249))[:, None], rough=0.33, metal=1.0)
    c.over(G * smoothstep(0.200, 0.206, Q[:, 1]) * 0.9, np.array([0.30, 0.17, 0.07]), rough=0.4, metal=1.0)
    c.over(G * smoothstep(0.214, 0.230, Q[:, 1]) * 0.75, np.array([0.010, 0.009, 0.010]), rough=0.75, metal=0.2)  # burnt muzzle
    grip = G * (Q[:, 2] < 0.012) * (np.abs(Q[:, 1] + 0.02) < 0.035) * (Q[:, 1] < 0.012 + 0.2 * Q[:, 2])
    c.over(grip, np.array([0.030, 0.012, 0.010]) * (0.7 + 0.8 * nz.fbm01(P, 60, 4, 0.6, 250))[:, None], rough=0.42, metal=0.0)
    ring = G * smoothstep(0.0022, 0.0010, np.abs(Q[:, 1] - 0.010)) * (Q[:, 2] > 0.012)
    c.over(ring, np.array([0.012, 0.012, 0.012]), rough=0.8, metal=0.2)
    f = np.asarray(c.d["extra"]["bones"][0][3])
    o = np.asarray(c.d["extra"]["bones"][0][2])
    glowing(c, c.mask("cell_g"), o + f @ [0, -0.018, 0.077], o + f @ [0, 0.058, 0.077], 251)
    m = c.mask("cells")
    for sx in (-1, 1):
        k = m & (np.sign(P[:, 0]) == sx)
        q = P[k]
        glowing(c, k, [q[:, 0].mean(), q[:, 1].mean(), q[:, 2].min()], [q[:, 0].mean(), q[:, 1].mean(), q[:, 2].max()], 252)
    # light of the cells on what is next to them
    near = np.exp(-(np.linalg.norm(P - (o + f @ [0, 0.02, 0.077]), axis=1) / 0.030) ** 2)
    c.over(near * 0.22 * np.clip(G + S, 0, 1), GLOW * 0.35)
    # ---- toe tag: two opinions in different handwriting
    m = c.mask("tag")
    c.alb[m] = np.array([0.42, 0.33, 0.20]) * (0.75 + 0.4 * nz.fbm01(P[m], 50, 4, 0.6, 253))[:, None]
    c.rough[m] = 0.85
    q = P[m & (np.abs(N[:, 2]) > 0.7)]
    if len(q):
        o_, u_, v_ = q.mean(0), *np.linalg.svd((q - q.mean(0))[::7], full_matrices=False)[2][:2]
        v_ = v_ if np.cross(u_, v_)[2] > 0 else -v_
        t = decal(c, m, text_mask("DEAD", 150, 0.05, 4), o_ - v_ * 0.004, u_, v_, 0.044)
        c.over(t * 0.9, np.array([0.02, 0.02, 0.04]))
        c.over((np.abs((P - o_) @ v_ + 0.004 - 0.12 * ((P - o_) @ u_)) < 0.0016) * (np.abs((P - o_) @ u_) < 0.025) * m, np.array([0.25, 0.01, 0.01]))
        c.over(decal(c, m, text_mask("?", 150, 0.08), o_ + v_ * 0.010 + u_ * 0.012, u_, v_, 0.008) * 0.95, np.array([0.25, 0.01, 0.01]))
    # ---- desert
    grime(c, S, 0.24, seed=261, ground=0.34, dust_amount=0.95, settle=0.15)
    for n, am in (("belt", 0.35), ("pack", 0.30), ("gun", 0.18), ("tag", 0.35), ("buckle", 0.2)):
        grime(c, fm(c, n), am, seed=262, ground=0.1, dust_amount=0.35)
    crowd.write_maps(c, double_sided=True, notes="Grey: classic small visitor that woke up during the autopsy. Plasma pistol on the Weapon bone, power pack on the back. The saturated green (g - max(r, b) > 0.35 in the picture) marks what should glow")


# ================================================================ tall one
def bullet(c, at, S, r=0.0085, seed=1, run=(0.05, 0.22), n=2):
    """A hole somebody shot into it, which has not helped. at: point on the skin."""
    P = c.P
    at = np.asarray(at, float)
    d = np.linalg.norm(P - at, axis=1)
    e = d + r * 0.45 * nz.fbm(P, 0.9 / r, 3, 0.6, seed)
    c.over(smoothstep(r * 4.6, r * 1.3, e) * 0.72 * S, np.array([0.050, 0.034, 0.052]))
    c.over(smoothstep(r * 1.75, r * 1.35, e) * 0.70 * S, np.array([0.200, 0.185, 0.130]), rough=0.4)
    c.over(smoothstep(r * 1.15, r * 0.85, e) * S, np.array([0.004, 0.007, 0.004]), rough=0.25)
    c.relief_map((0.0050 * smoothstep(r * 2.6, r * 1.5, d) - 0.0100 * smoothstep(r * 1.4, r * 0.7, d)) * S, S)
    with ichor():
        pt.runs(c, [(at[0] - r * 0.5, at[2] - r * 0.4), (at[0] + r * 0.5, at[2] - r * 0.4)], n, (0.0032, 0.0062), run, seed + 5, S * smoothstep(0.55, 0.15, np.abs(P[:, 1] - at[1]) / 0.25), dry=0.15, wobble=0.010, pool=0.0)
        splash(c, at - [0, 0, r], r * 2.6, 0.55, seed + 6, only=S, dry=0.5, drops=False)


def horn(c, m, ax, seed=5):
    """Old plates and claws: pale and split at the edges, stained where they grow out of the skin."""
    P = c.P
    q = P - np.sum(P * ax, -1, keepdims=True) * ax * 0.90
    st = nz.fbm(q, 52, 4, 0.6, seed)
    a = np.array([0.330, 0.270, 0.178]) * (0.72 + 0.50 * nz.fbm01(P, 9, 4, 0.6, seed + 1))[:, None]
    mix = lambda a, k, col: a * (1 - k[:, None]) + np.asarray(col) * k[:, None]
    a = mix(a, 0.70 * smoothstep(-0.05, 0.50, st), (0.120, 0.082, 0.048))
    s_ = np.sum(P * ax, -1)
    ring = nz.ridged(np.stack([s_ * 1.0, q[:, 0] * 0.12, q[:, 2] * 0.12], -1), 34, 2, 0.5, seed + 2)
    a = mix(a, 0.45 * smoothstep(0.55, 0.95, ring), (0.095, 0.065, 0.040))
    cr = smoothstep(0.90, 0.975, nz.ridged(nz.warp(q, 14, 0.02, seed + 3), 17, 1, 0.5, seed + 4)) * smoothstep(-0.1, 0.3, nz.fbm(P, 7, 2, 0.5, seed + 5))
    a = mix(a, 0.85 * cr, (0.022, 0.016, 0.012))
    k = np.clip(c.cavity(1.8), -1, 1)
    a = mix(a, 0.75 * np.clip(k, 0, 1) ** 0.7, (0.480, 0.425, 0.310))
    a = mix(a, 0.80 * np.clip(-k, 0, 1) ** 0.7, (0.040, 0.032, 0.026))
    a = mix(a, 0.75 * smoothstep(0.60, 0.20, c.ao), (0.050, 0.040, 0.030))
    c.alb = c.alb * (1 - m[:, None]) + a * m[:, None]
    c.rough = c.rough * (1 - m) + np.clip(0.44 + 0.20 * st + 0.2 * cr, 0.25, 0.8) * m
    c.relief_map((0.0015 * st - 0.0030 * cr) * m, m)


def paint_tall_one():
    c = start("tall_one", None)
    J, P, N = c.J, c.P, c.N0
    S = fm(c, "skin")
    sc = c.d["extra"]["sculpt"]
    alien_skin(c, c.mask("skin"), base=(0.158, 0.160, 0.150), violet=(0.094, 0.076, 0.104), green=(0.108, 0.122, 0.084), pale=(0.330, 0.315, 0.265), dark=(0.034, 0.036, 0.041), seed=303, wet=0.42, back=0.80, veins=0.85, pebble=0.8, zoom=0.55)
    front = smoothstep(0.05, 0.45, N[:, 1])
    trunk = cw(c, *TORSO) * S
    ax = bone_axis(c)
    # drawn tight over the ribs and hip bones, sunk in between
    k = c.cavity(5.0)
    c.over(np.clip(k, 0, 1) ** 0.8 * 0.45 * S * cw(c, *TORSO, "LeftShoulder", "RightShoulder"), np.array([0.300, 0.280, 0.225]), rough=0.36)
    c.over(np.clip(-k, 0, 1) ** 0.8 * 0.45 * S, np.array([0.050, 0.040, 0.050]))
    # sinews run along the limbs
    q = P - np.sum(P * ax, -1, keepdims=True) * ax * 0.94
    fib = nz.fbm(q, 40, 3, 0.6, 311)
    limbs = cw(c, *["%s%s" % (s, k_) for s in ("Left", "Right") for k_ in ("UpperArm", "LowerArm", "UpperLeg", "LowerLeg")], "Neck") * S
    c.over(limbs * smoothstep(0.10, 0.55, fib) * 0.45, np.array([0.215, 0.180, 0.160]))
    c.over(limbs * smoothstep(-0.10, -0.55, fib) * 0.45, np.array([0.050, 0.042, 0.054]))
    c.relief_map(0.0026 * fib * limbs, limbs)
    # ---- horn
    B = c.x["bone"] * S
    horn(c, smoothstep(0.35, 0.75, B), ax, 321)
    c.over(smoothstep(0.02, 0.35, B) * smoothstep(0.75, 0.40, B) * 0.65, np.array([0.045, 0.030, 0.036]), rough=0.5)  # sore where it breaks through
    tip = np.zeros(len(P))
    for s in ("Left", "Right"):
        for f in ("Thumb", "Index", "Middle", "Ring"):
            a, b = J[s + f + "Distal"], np.asarray(c.T[s + f + "Distal"], float)
            d, t = along(P, a, b)
            tip = np.maximum(tip, smoothstep(0.060, 0.045, d) * smoothstep(0.30, 0.62, t / np.linalg.norm(b - a)) * cw(c, s + f + "Distal", s + f + "Intermediate"))
        tip = np.maximum(tip, cw(c, s + "Toes") * smoothstep(0.075, 0.115, (P - J[s + "Toes"])[:, 1]))
    c.over(tip * S * 0.94, np.array([0.030, 0.024, 0.021]) * (0.6 + 0.9 * nz.fbm01(q, 70, 3, 0.6, 331))[:, None], rough=0.27)
    c.over(tip * S * np.clip(c.cavity(1.5), 0, 1) * 0.5, np.array([0.20, 0.165, 0.12]))
    # knuckles, knees, elbows: thick grey skin
    for s in ("Left", "Right"):
        for j, r0 in (("LowerArm", 0.085), ("LowerLeg", 0.095)):
            a = norm(J[s + {"LowerArm": "Hand", "LowerLeg": "Foot"}[j]] - J[s + j])
            creases(c, smoothstep(r0, r0 * 0.35, np.linalg.norm(P - J[s + j], axis=1)) * S * (1 - B) * 0.9, a, 58, 0.0030, 309)
        for f in ("Index", "Middle", "Ring", "Thumb"):
            for k_ in (("Proximal", "Intermediate", "Distal") if f != "Thumb" else ("Proximal", "Distal")):
                creases(c, smoothstep(0.034, 0.014, np.linalg.norm(P - J[s + f + k_], axis=1)) * S * (1 - B), CR[HI[s + f + k_]][:, 1], 105, 0.0022, 310, 0.5)
    creases(c, cw(c, "Neck") * S * 0.55, (0, -0.5, 1), 40, 0.0032, 308)
    creases(c, S * smoothstep(1.62, 1.68, P[:, 2]) * smoothstep(1.97, 1.86, P[:, 2]) * front * 0.7 * trunk, (0, 0, 1), 36, 0.0030, 307)
    # ---- face
    head = cw(c, "Head", "Jaw") * S
    c.over(head * smoothstep(3.02, 3.12, P[:, 2]) * 0.35 * smoothstep(-0.2, 0.5, nz.fbm(P, 8, 4, 0.6, 341)), np.array([0.250, 0.225, 0.185]), rough=0.32)
    c.rough = np.where(head > 0.5, c.rough - 0.06, c.rough)
    d = np.min([np.linalg.norm(((P - e) @ F) / (np.array(sc["dims"]) * [1.0, 1.0, 1.7]), axis=1) for e, F in sc["eyes"].values()], 0)
    c.over(smoothstep(1.95, 1.05, d + 0.25 * nz.fbm(P, 20, 3, 0.6, 342)) * 0.80 * S, np.array([0.030, 0.022, 0.029]), rough=0.30)
    c.over(smoothstep(1.18, 1.03, d) * 0.85 * S, np.array([0.050, 0.014, 0.012]), rough=0.18)
    y0, mz, mw = sc["mouth"]
    for m_ in (-1, 1):
        q_ = (P - [0.013 * m_, 0, 2.921]) @ np.array([[np.cos(0.4), 0, 0.4 * m_], [0, 1, 0], [-0.4 * m_, 0, np.cos(0.4)]]).T
        r = np.hypot(q_[:, 0] / 0.0058, q_[:, 2] / 0.0150)
        c.over(smoothstep(2.0, 1.0, r) * 0.6 * head * front, np.array([0.036, 0.026, 0.032]))
        c.over(smoothstep(1.2, 0.8, r) * head * front, np.array([0.005, 0.005, 0.005]), rough=0.3)
    arc = np.asarray(sc["arc"], float)
    an = np.arctan2(P[:, 0], P[:, 1] - 0.33)
    aa = np.arctan2(arc[:, 0], arc[:, 1] - 0.33)
    o = np.argsort(aa)
    dz = P[:, 2] - np.interp(an, aa[o], arc[o, 2])
    rr = np.hypot(P[:, 0], P[:, 1] - 0.33) - np.interp(an, aa[o], np.hypot(arc[:, 0], arc[:, 1] - 0.33)[o])
    lim = head * smoothstep(1.12, 1.0, np.abs(an)) * (P[:, 1] > 0.30) * (np.abs(rr) < 0.035)
    lips = smoothstep(0.034, 0.012, np.abs(dz)) * lim
    c.over(lips * 0.80, np.array([0.060, 0.036, 0.042]), rough=0.34)
    creases(c, lips * 0.9, np.stack([np.cos(an), -np.sin(an), 0 * an], -1), 90, 0.0014, 343, 0.5)
    c.over(smoothstep(0.0112, 0.0090, np.abs(dz)) * lim, np.array([0.050, 0.014, 0.014]), rough=0.25)  # gums
    tooth = np.cos(an * 34)
    t_ = smoothstep(0.0098, 0.0078, np.abs(dz)) * smoothstep(-0.93, -0.62, tooth) * smoothstep(0.0004, 0.0016, np.abs(dz)) * lim
    ivory = np.array([0.420, 0.345, 0.205]) * (0.62 + 0.5 * nz.fbm01(P, 70, 3, 0.6, 344))[:, None] * (0.72 + 0.55 * np.random.default_rng(3).random(64)[np.round(an * 34 / (2 * np.pi)).astype(int) % 32 + 32 * (dz > 0)])[:, None]
    c.over(t_, ivory * (1 - 0.65 * smoothstep(0.0040, 0.0095, np.abs(dz)))[:, None], rough=0.24)
    c.over(np.clip(smoothstep(0.0102, 0.0088, np.abs(dz)) * lim - t_, 0, 1) * 0.92, np.array([0.012, 0.006, 0.006]), rough=0.3)
    # ---- what the night shift tried
    ray = lambda o_, d_: surf(c, o_, d_)
    hits = [((0.105, 0, 2.300), 3), ((-0.135, 0, 2.205), 2), ((0.055, 0, 2.020), 3), ((-0.050, 0, 1.900), 2), ((-0.030, 0, 2.420), 2), ((0.110, 0, 1.360), 2), ((-0.185, 0, 1.180), 1)]
    body_ = S * (1 - B) * smoothstep(0.0, 0.3, N[:, 1])
    for i, (at, n) in enumerate(hits):
        q_ = ray(at, (0, 1, 0))
        if q_ is not None:
            bullet(c, q_, body_, 0.0085 + 0.002 * (i % 3 == 0), 351 + 7 * i, (0.05, 0.16 + 0.05 * (i % 3)), n)
    # raw under the irons
    with ichor():
        for s in ("Left", "Right"):
            E, W = J[s + "LowerArm"], J[s + "Hand"]
            o_, a = E * 0.07 + W * 0.93, norm(W - E)
            u = np.abs((P - o_) @ a) + 0.012 * nz.fbm(P, 22, 3, 0.6, 361)
            ring = smoothstep(0.075, 0.036, u) * cw(c, s + "LowerArm", s + "Hand") * S * (1 - 0.6 * B)
            c.over(ring * 0.85, np.array([0.105, 0.050, 0.048]), rough=0.30)
            pt.soak(c, ring * smoothstep(-0.05, 0.35, nz.fbm(P, 26, 4, 0.6, 362)) * 0.9, 0.35, 363)
        K, Q = J["RightLowerLeg"], J["RightFoot"]
        u = np.abs((P - (K * 0.16 + Q * 0.84)) @ norm(Q - K)) + 0.012 * nz.fbm(P, 22, 3, 0.6, 364)
        ring = smoothstep(0.070, 0.034, u) * cw(c, "RightLowerLeg", "RightFoot") * S
        c.over(ring * 0.85, np.array([0.105, 0.050, 0.048]), rough=0.30)
        pt.soak(c, ring * smoothstep(-0.05, 0.35, nz.fbm(P, 26, 4, 0.6, 365)) * 0.9, 0.35, 366)
    # other people's blood, on the claws
    for s, k_ in (("Right", 0.95), ("Left", 0.75)):
        hand = cw(c, s + "Hand", *[s + f + "*" for f in ("Index", "Middle", "Ring", "Thumb")]) * S
        d = np.linalg.norm(P - J[s + "MiddleIntermediate"], axis=1)
        a = smoothstep(0.34, 0.10, d + 0.16 * nz.fbm(P, 9, 4, 0.6, 371)) * smoothstep(-0.25, 0.25, nz.fbm(P, 24, 4, 0.62, 372) + 0.25 * k_)
        pt.soak(c, a * k_ * 0.88 * np.maximum(hand, cw(c, s + "LowerArm") * S), 0.70, 373)
    # inventory number
    t = decal(c, c.mask("skin"), text_mask("02", 150, 0.05, 10), surf(c, (-0.115, 0, 2.330), (0, 1, 0)), (-1, 0, 0), (0, 0, 1), 0.115, (0, 1, 0))
    c.over(t * (0.30 + 0.55 * smoothstep(-0.35, 0.05, nz.fbm(P, 34, 4, 0.65, 381))) * S, np.array([0.014, 0.016, 0.026]), rough=0.55)
    # ---- eyes
    m = c.mask("eyes")
    c.alb[m] = np.array([0.0050, 0.0042, 0.0045]) * (0.8 + 0.5 * nz.fbm01(P[m], 40, 3, 0.5, 391))[:, None]
    c.rough[m] = 0.075 + 0.05 * nz.fbm01(P[m], 40, 3, 0.5, 392)
    c.ao[m] = np.maximum(c.ao[m], 0.85)
    # ---- what it was tied down with
    m = c.mask("strap")
    c.alb[m] = np.array([0.150, 0.122, 0.074]) * (0.70 + 0.55 * nz.fbm01(P[m], 26, 4, 0.6, 401))[:, None]
    c.rough[m] = 0.88
    c.relief(lambda p: 0.0010 * nz.fbm(p, 200, 2, 0.5, 402, scale=(1, 1, 0.3)), fm(c, "strap"))
    worn(c, fm(c, "strap"), 0.7, 403, 2.2)
    t = decal(c, m, text_mask("HANGAR 18½", 130, 0.05, 6), (0, -0.1, 1.773), (1, 0, 0), (0, 0, 1), 0.185, (0, -1, 0))
    c.over(t * 0.75 * smoothstep(-0.45, 0.0, nz.fbm(P, 60, 4, 0.65, 404)), np.array([0.018, 0.017, 0.016]))
    irons = c.mask("steel", "chain_l", "chain_r", "chain_f")
    cast(c, irons, (0.120, 0.115, 0.112), 0.55, 411, 0.8)
    rust(c, irons.astype(float), 0.72, 412, 13)
    c.over(np.clip(c.cavity(1.4), 0, 1) * 0.45 * irons, np.array([0.34, 0.32, 0.30]), rough=0.36, metal=1.0)
    # ---- visitor
    m = c.mask("lanyard")
    c.alb[m] = np.array([0.010, 0.022, 0.100]) * (0.7 + 0.6 * nz.fbm01(P[m], 60, 3, 0.6, 421))[:, None]
    c.rough[m] = 0.72
    visitor(c, c.mask("pass"))
    grime(c, S * (1 - 0.75 * tip), 0.30, seed=431, ground=0.42, dust_amount=0.80, settle=0.22)
    for n, am in (("strap", 0.45), ("steel", 0.25), ("lanyard", 0.30), ("pass", 0.10), ("chain_l", 0.2), ("chain_r", 0.2), ("chain_f", 0.4)):
        grime(c, fm(c, n), am, seed=432, ground=0.4, dust_amount=0.5)
    crowd.write_maps(c, double_sided=True, notes="Tall one: gaunt armoured giant that broke its restraints. Loose chains and the visitor pass hang on bones of their own (see extra_bones)")


def surf(c, o, d):
    """Where a ray from inside leaves the low mesh."""
    A = c.d["atlas"]
    t = A.co[A.lv[A.tris()]][A.pid == c.names.index("skin")]
    o, d = np.asarray(o, float), norm(np.asarray(d, float))
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    h = np.cross(d, e2)
    a = np.sum(e1 * h, 1)
    a = np.where(np.abs(a) < 1e-14, 1e-14, a)
    s = o - t[:, 0]
    u = np.sum(s * h, 1) / a
    q = np.cross(s, e1)
    v = (q @ d) / a
    r = np.sum(e2 * q, 1) / a
    ok = (u >= 0) & (v >= 0) & (u + v <= 1) & (r > 1e-6)
    return o + d * r[ok].max() if ok.any() else None


def visitor(c, m):
    """The pass: white card in plastic, photo taken at the gate."""
    P, N = c.P, c.N0
    q = P[m & (np.abs(N[:, 1]) > 0.7)]
    lo, hi = q.min(0), q.max(0)
    hi[2] = lo[2] + 0.205
    u = 1 - (P[:, 0] - lo[0]) / (hi[0] - lo[0])   # as read from the front
    v = (hi[2] - P[:, 2]) / (hi[2] - lo[2])
    M = m.astype(float)
    F = M * (N[:, 1] > 0.6)
    c.alb[m] = np.array([0.56, 0.55, 0.50])
    c.rough[m] = 0.22
    box_ = lambda a, b, e, f, s_=0.008: smoothstep(a - s_, a + s_, u) * smoothstep(b + s_, b - s_, u) * smoothstep(e - s_, e + s_, v) * smoothstep(f + s_, f - s_, v)
    top = lo[2] + (hi[2] - lo[2])
    W, H = hi[0] - lo[0], hi[2] - lo[2]
    at = lambda uu, vv: np.array([hi[0] - uu * W, hi[1], top - vv * H])
    c.over(box_(-1, 2, -1, 0.285) * F, np.array([0.34, 0.014, 0.011]), rough=0.24)
    c.over(decal(c, m, text_mask("VISITOR", 150, 0.05, 8), at(0.5, 0.185), (-1, 0, 0), (0, 0, 1), W * 0.86, (0, 1, 0)), np.array([0.72, 0.71, 0.66]))
    c.over(box_(0.08, 0.50, 0.36, 0.76) * F, np.array([0.150, 0.170, 0.180]))
    e = np.hypot((u - 0.29) / 0.115, (v - 0.535) / 0.120 * (1 + 0.45 * np.clip((v - 0.535) / 0.12, 0, 1)))
    c.over(smoothstep(1.08, 0.95, e) * F, np.array([0.045, 0.047, 0.044]))
    for s_ in (-1, 1):
        x, y = u - 0.29 - 0.050 * s_, v - 0.545
        c.over(smoothstep(1.2, 0.8, np.hypot((x * 0.9 + 0.44 * s_ * y) / 0.040, (y * 0.9 - 0.44 * s_ * x) / 0.022)) * F, np.array([0.45, 0.45, 0.43]))  # the flash caught both eyes
    c.over(box_(0.21, 0.37, 0.655, 0.76) * F, np.array([0.045, 0.047, 0.044]))
    for i, w_ in enumerate((0.93, 0.80, 0.90, 0.72)):
        c.over(box_(0.565, w_, 0.40 + 0.095 * i, 0.425 + 0.095 * i, 0.006) * F * 0.85, np.array([0.03, 0.03, 0.035]))
    c.over(decal(c, m, text_mask("ESCORT REQUIRED", 120, 0.05, 4), at(0.5, 0.88), (-1, 0, 0), (0, 0, 1), W * 0.86, (0, 1, 0)) * 0.95, np.array([0.40, 0.012, 0.010]))
    bk = M * (N[:, 1] < -0.6)
    c.over(box_(-1, 2, 0.12, 0.27) * bk, np.array([0.014, 0.013, 0.013]), rough=0.35)
    with ichor():
        splash(c, at(0.93, 0.97), 0.055, 0.95, 441, only=M, dry=0.25)
    scratches(c, F, 0.35, 442, (0.35, 0.34, 0.32), freq=140)
    clip = M * (v < 0.0)
    c.over(clip, np.array([0.40, 0.39, 0.37]), rough=0.3, metal=1.0)


# ================================================================ soldiers
def camo(c, m, cols, freq=5.0, seed=1, stretch=(1.0, 1.0, 1.25)):
    """Leaves and twigs in four colours; cols: base, two kinds of leaf, twig."""
    P = c.P * np.asarray(stretch)
    q = nz.warp(P, freq * 2.2, 0.10 / freq, seed, 3)
    a = np.tile(np.asarray(cols[0], float), (len(P), 1))
    e = 0.025
    for k, (col, f, t) in enumerate(((cols[1], 1.0, 0.06), (cols[2], 1.15, 0.20))):
        n = nz.fbm(q + 7.3 * k, freq * f, 3, 0.45, seed + 3 + k)
        w = smoothstep(t - e, t + e, n)[:, None]
        a = a * (1 - w) + np.asarray(col) * w
    n = nz.ridged(q, freq * 0.9, 2, 0.5, seed + 9)
    w = (smoothstep(0.80, 0.84, n) * smoothstep(-0.12, 0.05, nz.fbm(P, freq * 0.7, 2, 0.5, seed + 10)))[:, None]
    a = a * (1 - w) + np.asarray(cols[3]) * w
    l = pt.lum(c.alb[m])
    c.alb[m] = a[m] * ((l / (np.median(l) + 1e-6)) ** 0.8)[:, None]


OLIVE = np.array([0.072, 0.076, 0.041])
WEB = np.array([0.155, 0.142, 0.084])


def netting(q, cell, thick, seed=1):
    """Scrim net pulled over a dome (q from its centre): 1 on the cord."""
    d = norm(q)
    e = np.arccos(np.clip(d[:, 2], -1, 1))                    # from the crown down
    R = np.linalg.norm(q, axis=1)
    x, y = e * d[:, 0] / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6) * R, e * d[:, 1] / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6) * R
    w = np.stack([x, y, 0 * x], -1)
    x, y = x + 0.0035 * nz.fbm(w, 22, 2, 0.5, seed), y + 0.0035 * nz.fbm(w, 22, 2, 0.5, seed + 1)
    a, b = (x + y) / (cell * 1.414), (x - y) / (cell * 1.414)
    line = np.minimum(np.abs((a + 0.5) % 1 - 0.5), np.abs((b + 0.5) % 1 - 0.5)) * cell
    knot = np.hypot((a + 0.5) % 1 - 0.5, (b + 0.5) % 1 - 0.5) * cell
    return np.maximum(smoothstep(thick, thick * 0.45, line), smoothstep(thick * 1.9, thick * 1.2, knot))


def infection(c, S, at, seed=31):
    """What the pods do to the skin round them: swollen, violet, then black vessels running away from them."""
    P = c.P
    near, d1 = np.zeros(len(P)), np.full(len(P), 9.0)
    for p0, n, r in at:
        d = np.linalg.norm(P - p0, axis=1)
        near = np.maximum(near, smoothstep(3.4 * r, 1.15 * r, d + 0.012 * nz.fbm(P, 34, 3, 0.6, seed)))
        d1 = np.minimum(d1, d / r)
    sick = np.clip(c.x.get("sick", np.zeros(len(P))), 0, 1) * S
    a = np.clip(np.maximum(sick * (0.62 + 0.6 * nz.fbm(P, 9, 3, 0.55, seed + 1)), near) * S, 0, 1)
    c.over(a * 0.62, np.array([0.118, 0.080, 0.112]) * (0.75 + 0.5 * nz.fbm01(P, 22, 4, 0.6, seed + 2))[:, None], rough=0.36)
    c.over(near * S * 0.55 * smoothstep(-0.2, 0.3, nz.fbm(P, 26, 3, 0.6, seed + 3)), np.array([0.150, 0.045, 0.052]), rough=0.30)
    reach = np.clip(np.maximum(a, 0.85 * smoothstep(9.0, 2.0, d1) * S), 0, 1)
    for f, w, k in ((9.0, 0.022, 1.0), (19.0, 0.010, 0.8)):
        v = smoothstep(0.86, 0.96, nz.ridged(nz.warp(P, f * 1.4, w, seed + 4, 3), f, 1, 0.5, seed + 5))
        c.over(v * reach * k * 0.92, np.array([0.012, 0.012, 0.020]), rough=0.30)
    c.relief(lambda p: 0.0018 * smoothstep(0.84, 0.97, nz.ridged(nz.warp(p, 9.0 * 1.4, 0.022, seed + 4, 3), 9.0, 1, 0.5, seed + 5)), reach)
    c.over(smoothstep(1.55, 1.0, d1) * S * 0.8, np.array([0.060, 0.062, 0.030]), rough=0.22)
    return near


def spawn(c, at, seed=61):
    """The pods: skin pulled thin at the foot, light behind it further up, something dark in the middle that has an eye for you."""
    m = c.mask("pods")
    P = c.P[m]
    best, who, dirn = np.full(len(P), 9.0), np.zeros(len(P), int), np.zeros((len(P), 3))
    for i, (p0, n, r) in enumerate(at):
        o = p0 + n * r * 0.18
        d = np.linalg.norm(P - o - n * r * 0.4, axis=1) / r
        k = d < best
        best[k], who[k], dirn[k] = d[k], i, (P - o)[k] / r
    N = np.array([a[1] for a in at])[who]
    r = np.array([a[2] for a in at])[who]
    h = np.sum(dirn * N, 1) / 1.25
    side = dirn - np.sum(dirn * N, 1)[:, None] * N
    rng = np.random.default_rng(seed)
    aim = norm(rng.standard_normal((len(at), 3)))[who]
    aim = norm(aim - np.sum(aim * N, 1)[:, None] * N)
    k = h + 0.16 * nz.fbm(P / r[:, None], 2.2, 3, 0.55, seed)
    skin = np.array([0.105, 0.075, 0.082]) * (0.7 + 0.6 * nz.fbm01(P, 60, 3, 0.6, seed + 1))[:, None]
    amber = np.array([0.120, 0.100, 0.036]) * (0.6 + 0.8 * nz.fbm01(P, 45, 3, 0.6, seed + 2))[:, None]
    olive = np.array([0.070, 0.098, 0.026]) * (0.6 + 0.8 * nz.fbm01(P, 70, 3, 0.6, seed + 3))[:, None]
    a = skin + (amber - skin) * smoothstep(0.02, 0.26, k)[:, None]
    a = a + (olive - a) * smoothstep(0.22, 0.52, k)[:, None]
    seed_ = np.linalg.norm(side - 0.20 * aim, axis=1) + 0.10 * nz.fbm(P / r[:, None], 2.6, 3, 0.55, seed + 6)
    lit = smoothstep(0.62, 0.30, seed_) * smoothstep(0.42, 0.70, h)  # light comes through where the thing inside lies close to the shell
    a = a + (GLOW * (0.50 + 0.34 * lit)[:, None] - a) * (0.94 * lit)[:, None]
    q = nz.warp(P / r[:, None], 1.6, 0.16, seed + 4, 2)
    v = smoothstep(0.78, 0.94, nz.ridged(q, 1.7, 2, 0.5, seed + 5)) * (1 - 0.55 * lit)
    a = a * (1 - 0.85 * v[:, None]) + np.array([0.030, 0.022, 0.014]) * 0.85 * v[:, None]
    core = smoothstep(0.30, 0.19, seed_) * smoothstep(0.35, 0.60, h)
    a = a * (1 - 0.96 * core[:, None]) + np.array([0.006, 0.016, 0.005]) * 0.96 * core[:, None]
    c.alb[m] = a
    c.rough[m] = 0.16 + 0.25 * smoothstep(0.25, 0.0, k) + 0.10 * nz.fbm01(P, 90, 3, 0.6, seed + 8)
    c.ao[m] = np.maximum(c.ao[m], 0.25 + 0.75 * smoothstep(0.1, 0.6, k))
    hv = np.zeros(len(c.P))
    hv[m] = v
    c.relief_map(0.0012 * hv, m.astype(float))


def fit_for_duty(c, m):
    """Triage tag, filled in by somebody who wanted to go home."""
    P, N = c.P, c.N0
    q = P[m & (np.abs(N[:, 1]) > 0.6)]
    lo, hi = np.quantile(q, 0.004, axis=0), np.quantile(q, 0.996, axis=0)
    W, H = hi[0] - lo[0], 0.140
    top = lo[2] + H
    M = m * (P[:, 2] < top + 0.004)
    F, B = M * (N[:, 1] > 0.5), M * (N[:, 1] < -0.5)
    u, v = 1 - (P[:, 0] - lo[0]) / W, (top - P[:, 2]) / H
    c.alb[m] = np.array([0.50, 0.415, 0.270]) * (0.80 + 0.32 * nz.fbm01(P[m], 38, 4, 0.6, 71))[:, None]
    c.rough[m] = 0.85
    c.metal[m] = 0
    ink = np.array([0.020, 0.018, 0.022])
    at = lambda uu, vv: np.array([hi[0] - uu * W, hi[1], top - vv * H])
    img = lambda text, uu, vv, w, st=0.05: decal(c, F > 0, text_mask(text, 150, st, 4), at(uu, vv), (-1, 0, 0), (0, 0, 1), W * w, (0, 1, 0))
    c.over(smoothstep(0.072, 0.060, np.hypot((u - 0.5), (v - 0.075) * H / W)) * M, np.array([0.02, 0.018, 0.016]))
    c.over(smoothstep(0.105, 0.095, np.hypot((u - 0.5), (v - 0.075) * H / W)) * smoothstep(0.072, 0.080, np.hypot((u - 0.5), (v - 0.075) * H / W)) * M, np.array([0.30, 0.11, 0.05]))
    c.over(img("MEDICAL", 0.5, 0.215, 0.62) * 0.9, ink)
    for i in range(4):
        y = 0.315 + 0.082 * i
        c.over(smoothstep(0.006, 0.003, np.abs(v - y)) * (np.abs(u - 0.5) < 0.42) * F * 0.7, ink)
        w = 0.010 * np.sin(u * (34 + 9 * i)) * np.sin(u * (13 - 2 * i) + i) - 0.018
        c.over(smoothstep(0.008, 0.004, np.abs(v - y - w)) * ((u > 0.12) & (u < (0.72, 0.55, 0.80, 0.42)[i])) * F * 0.85, np.array([0.030, 0.035, 0.110]))
    c.over((np.abs(v - 0.745) < 0.135) * (np.abs(u - 0.5) < 0.455) * F * smoothstep(0.112, 0.120, np.maximum(np.abs(v - 0.745), (np.abs(u - 0.5) - 0.335))) * 0.0, ink)
    red = np.array([0.42, 0.016, 0.012])
    worn_ = 0.55 + 0.45 * smoothstep(-0.35, 0.05, nz.fbm(P, 90, 4, 0.65, 72))
    fr = np.maximum(np.abs(v - 0.755) / 0.150, np.abs(u - 0.5) / 0.455)
    c.over(smoothstep(0.86, 0.90, fr) * smoothstep(1.0, 0.97, fr) * F * worn_, red)
    c.over(img("FIT FOR", 0.5, 0.700, 0.62, 0.09) * worn_, red)
    c.over(img("DUTY", 0.5, 0.808, 0.52, 0.10) * worn_, red)
    c.over(smoothstep(0.93, 0.985, v) * F, np.array([0.42, 0.016, 0.012]))
    pt.splash(c, at(0.86, 0.50), 0.020, 0.8, 73, only=M, dry=0.8)
    pt.splash(c, at(0.10, 0.93), 0.026, 0.9, 74, only=M, dry=0.7)
    grime(c, M.astype(float), 0.35, seed=75, ground=0.0, dust_amount=0.1)


def paint_infected_soldier():
    c = start("infected_soldier", "middleage_caucasian_male")
    J, P, N = c.J, c.P, c.N0
    S, ja, pa, bo, he, we, ki = (fm(c, n) for n in ("skin", "jacket", "pants", "boots", "helmet", "web", "kit"))
    at = c.d["extra"]["pods"]
    rotten_skin(c, c.mask("skin"), base=(0.270, 0.275, 0.225), blotch=(0.120, 0.090, 0.125), green=(0.140, 0.165, 0.105), seed=703, veins=0.7, sores=0.18)
    skin_relief(c, S)
    hair_paint(c, col=(0.040, 0.031, 0.022), patchy=0.3, stubble=0.55, seed=741)
    mouth_and_sockets(c, eye_dark=0.92)
    infection(c, S, at)
    hand = cw(c, "RightHand", *["Right" + f + "*" for f in ("Thumb", "Index", "Middle", "Ring", "Little")]) * S
    k = np.zeros(len(P))
    for f in ("Thumb", "Index", "Middle", "Ring", "Little"):
        j = J["Right" + f + "Distal"]
        t = np.asarray(c.T.get("Right" + f + "Distal", c.T.get("Right" + f, j)))
        k = np.maximum(k, cw(c, "Right" + f + "Distal", "Right" + f + "Intermediate") * smoothstep(-0.010, 0.020, (P - j) @ norm(t - j)))
    c.over(k * S * 0.95, np.array([0.020, 0.019, 0.020]), rough=0.24)
    # ---- fatigues
    for n, sd in (("jacket", 751), ("pants", 752)):
        camo(c, c.mask(n), (OLIVE * 1.18, OLIVE * [0.50, 0.66, 0.52], np.array([0.056, 0.043, 0.024]), np.array([0.012, 0.012, 0.010])), 6.0, sd)
        c.rough[c.mask(n)] = 0.88
    cloth = ja + pa
    weave(c, cloth)
    worn(c, cloth, 0.55, 753, 1.7)
    leather(c, c.mask("boots"), (0.016, 0.013, 0.011), rough=0.46, seed=754, wear=0.55)
    sole = bo * smoothstep(0.030, 0.022, P[:, 2])
    c.over(sole, np.array([0.012, 0.011, 0.010]), rough=0.9)
    for n, col in (("web", WEB), ("strap", WEB * 0.7)):
        m = c.mask(n)
        c.alb[m] = col * (0.72 + 0.55 * nz.fbm01(P[m], 34, 4, 0.6, 755))[:, None]
        c.rough[m] = 0.88
    c.relief(lambda p: 0.0005 * nz.fbm(p, 460, 2, 0.5, 756, scale=(1, 1, 0.35)), we)
    # belt: eyelets in pairs
    zb = J["Hips"][2] + 0.055
    an = np.arctan2(P[:, 0], P[:, 1])
    d = np.minimum(np.hypot((((an * 9) % 1) - 0.5) * 0.017, P[:, 2] - zb - 0.012), np.hypot((((an * 9) % 1) - 0.5) * 0.017, P[:, 2] - zb + 0.012))
    belt = we * (np.abs(P[:, 2] - zb) < 0.030)
    c.over(smoothstep(0.0042, 0.0030, d) * belt, np.array([0.105, 0.085, 0.045]), rough=0.4, metal=0.8)
    c.over(smoothstep(0.0024, 0.0016, d) * belt, np.array([0.006, 0.006, 0.006]), rough=0.9, metal=0.0)
    m = c.mask("kit")
    c.alb[m] = WEB * 0.86 * (0.72 + 0.55 * nz.fbm01(P[m], 30, 4, 0.6, 757))[:, None]
    c.rough[m] = 0.86
    c.relief(lambda p: 0.0005 * nz.fbm(p, 430, 2, 0.5, 758), ki)
    flap = ki * (P[:, 2] > zb + 0.008) * (P[:, 1] > 0.02) * (np.abs(P[:, 0]) > 0.035)
    c.over(ki * smoothstep(0.0035, 0.0012, np.abs(P[:, 2] - zb - 0.007)) * (np.abs(P[:, 0]) > 0.035) * (P[:, 1] > -0.02), np.array([0.018, 0.016, 0.010]))
    c.relief_map(0.0016 * flap, ki)
    buckle = ki * (np.abs(P[:, 0]) < 0.033) * (P[:, 1] > 0.03)
    c.over(buckle, np.array([0.150, 0.110, 0.055]), rough=0.38, metal=0.9)
    neck = ki * (P[:, 0] > 0.06) * (P[:, 1] < 0) * smoothstep(zb + 0.012, zb + 0.018, P[:, 2])
    c.over(neck, np.array([0.030, 0.030, 0.028]), rough=0.5)
    # ---- helmet: net over steel, a joke by somebody who is not laughing now
    m = c.mask("helmet")
    c.alb[m] = OLIVE * [0.46, 0.52, 0.48] * (0.70 + 0.6 * nz.fbm01(P[m], 16, 4, 0.6, 761))[:, None]
    c.rough[m] = 0.62
    H = c.d["atlas"].co[c.d["atlas"].lv[c.d["atlas"].tris()]][c.d["atlas"].pid == c.names.index("helmet")].reshape(-1, 3)
    hc, htop = 0.5 * (H.min(0) + H.max(0)), H[:, 2].max()
    ho = np.array([hc[0], hc[1], H[:, 2].min() + 0.012])
    net = lambda p: netting(p - ho, 0.0145, 0.0017, 767)
    k_ = net(P) * he
    c.over(k_ * 0.95, OLIVE * [0.98, 1.02, 0.85], rough=0.92)
    c.over(smoothstep(0.0, 0.35, netting(P - ho - [0, 0, 0.0012], 0.0145, 0.0026, 767)) * (1 - k_) * he * 0.55, np.array([0.010, 0.011, 0.007]))
    c.relief(lambda p: 0.0016 * net(p), he)
    ch = smoothstep(-0.45, 0.0, nz.fbm(P, 70, 4, 0.65, 762)) * (1 - 0.55 * k_)
    chalk = np.array([0.52, 0.50, 0.43])
    up = norm(np.array([0, -0.45, 1.0]))
    o = np.array([0, hc[1] + 0.10, htop - 0.058])
    for text, dz, w in (("THIS WAY", 0.0135, 0.098), ("UP", -0.0135, 0.034)):
        c.over(decal(c, m, text_mask(text, 150, 0.05, 6), o + up * dz + [0.012 * (text == "UP"), 0, 0], (-1, 0, 0), up, w, (0, 1, 0.3)) * (0.25 + 0.62 * ch), chalk, rough=0.8)
    x, y = -(P - o - up * -0.0135)[:, 0] + 0.012 - 0.036, (P - o) @ up + 0.0135  # an arrow, so that there are no questions
    arrow = np.maximum((np.abs(x) < 0.0028) * (np.abs(y) < 0.011), (np.abs(np.abs(x) - (0.012 - y) * 0.75) < 0.0034) * (y > 0.0005) * (y < 0.013))
    c.over(arrow * m * (N[:, 1] > 0.2) * (0.25 + 0.62 * ch), chalk, rough=0.8)
    c.over(he * smoothstep(0.86, 0.97, nz.fbm01(P, 30, 4, 0.65, 763)) * 0.7, np.array([0.080, 0.045, 0.026]))
    # ---- shoulder patch
    U = J["LeftUpperArm"] * 0.72 + J["LeftLowerArm"] * 0.28
    ax = norm(J["LeftLowerArm"] - J["LeftUpperArm"])
    out = norm(np.array([-1.0, 0.25, 0.45]) - ax * (np.array([-1.0, 0.25, 0.45]) @ ax))
    ri = norm(np.cross(-ax, out))
    q = P - U
    rr = np.hypot(q @ ri, q @ ax)
    left = cw(c, "LeftUpperArm") * ja * (N @ out > 0.15)
    c.over(smoothstep(0.036, 0.034, rr) * left, np.array([0.030, 0.034, 0.030]))
    c.over(smoothstep(0.033, 0.0315, rr) * left, np.array([0.34, 0.30, 0.16]))
    c.over(decal(c, c.mask("jacket"), text_mask("51\u00bd", 150, 0.07, 4), U, ri, -ax, 0.050, out) * left, np.array([0.030, 0.034, 0.030]))
    # ---- dirt, blood of others, and something that is not blood
    open_ = S * cw(c, "Hips", "Spine", "Chest", "LeftUpperArm", "LeftLowerArm", "LeftHand", *["Left" + f + "*" for f in ("Thumb", "Index", "Middle", "Ring", "Little")], "RightUpperLeg", "LeftUpperLeg", "RightLowerLeg", "LeftLowerLeg")
    for n, am, g, du in ((ja, 0.50, 0.3, 0.5), (pa, 0.55, 0.60, 0.5), (bo, 0.45, 0.35, 0.30), (we + ki, 0.45, 0.2, 0.5), (he, 0.20, 0.0, 0.18), (S, 0.20, 0.1, 0.4), (open_, 0.85, 0.0, 0.12)):
        grime(c, n, am, seed=771 + int(am * 100), ground=g, dust_amount=du)
    # what the holes show has seen better days too
    raw = open_ * (1 - cw(c, "LeftHand", *["Left" + f + "*" for f in ("Thumb", "Index", "Middle", "Ring", "Little")]))
    c.over(raw * smoothstep(-0.25, 0.25, nz.fbm(P, 24, 4, 0.6, 776)) * 0.85, np.array([0.105, 0.022, 0.016]) * (0.6 + 0.8 * nz.fbm01(P, 60, 3, 0.6, 777))[:, None], rough=0.34)
    c.over(raw * smoothstep(0.10, 0.40, nz.fbm(P, 30, 4, 0.6, 778)) * 0.9, np.array([0.020, 0.008, 0.008]), rough=0.28)
    ragged_edges(c, cloth)
    bloody_mouth(c, S, seed=781)
    chest = np.array([-0.01, 0.12, J["UpperChest"][2] + 0.06])
    splash(c, chest, 0.080, 0.9, 782, (1.0, 1.4, 1.3), only=ahead(c, np.clip(ja + we, 0, 1)), dry=0.55)
    drip(c, chest + [0.0, 0, -0.03], 0.055, 0.22, 783, only=ahead(c, np.clip(ja + we, 0, 1)), dry=0.6)
    splash(c, J["LeftHand"], 0.105, 0.95, 784, only=cw(c, "LeftHand", "LeftLowerArm", *["Left" + f + "*" for f in ("Thumb", "Index", "Middle", "Ring", "Little")]) * np.clip(S + ja, 0, 1), dry=0.8)
    splash(c, J["RightLowerLeg"] + [0.0, 0.08, 0.0], 0.060, 0.8, 785, only=np.clip(pa + S, 0, 1), dry=0.8)
    with ichor():
        U_ = J["RightUpperArm"]
        splash(c, U_ + [-0.02, 0.05, 0.0], 0.085, 0.9, 791, (1, 1.4, 1.2), only=np.clip(ja + we + S, 0, 1), dry=0.35)
        drip(c, U_ + [-0.035, 0.08, -0.02], 0.055, 0.30, 792, only=np.clip(ja + S, 0, 1) * smoothstep(-0.02, 0.05, P[:, 1]), dry=0.35)
        splash(c, J["RightEye"] + [0.006, 0.02, -0.03], 0.022, 0.85, 793, (1, 1.5, 1.5), only=S, dry=0.3)
        pt.runs(c, [(J["RightEye"][0] - 0.012, J["RightEye"][2] - 0.018), (J["RightEye"][0] + 0.016, J["RightEye"][2] - 0.020)], 4, (0.0022, 0.0040), (0.03, 0.10), 794, S * smoothstep(0.02, 0.07, P[:, 1] - J["Head"][1]), dry=0.15, pool=0.6)
        for i, (p0, n, r) in enumerate(at):
            if r > 0.025 and p0[0] > 0.2:
                splash(c, p0 - [0, 0, r * 1.3], r * 1.2, 0.75, 795 + i, (1, 1, 1.5), only=S, dry=0.25)
    # ---- the pods themselves, over everything
    spawn(c, at)
    glow = np.zeros(len(P))
    for p0, n, r in at:
        glow = np.maximum(glow, np.exp(-(np.linalg.norm(P - p0 - n * r * 0.6, axis=1) / (r * 1.7)) ** 2))
    c.over(glow * 0.20 * np.clip(S + ja + he, 0, 1), GLOW * 0.35)
    fit_for_duty(c, c.mask("tag"))
    rotten_teeth(c)
    dead_eyes(c, iris=(0.42, 0.50, 0.36))
    crowd.write_maps(c, double_sided=True, notes="Infected: soldier with an arm full of spawn. The saturated green (g - max(r, b) > 0.25 in the picture) marks what should glow")


def fingers_of(side):
    return ["%s%s*" % (side, f) for f in ("Thumb", "Index", "Middle", "Ring", "Little")]


def black_nails(c, S, side):
    k = np.zeros(len(c.P))
    for f in ("Thumb", "Index", "Middle", "Ring", "Little"):
        j = c.J[side + f + "Distal"]
        t = np.asarray(c.T.get(side + f + "Distal", c.T.get(side + f, j)))
        k = np.maximum(k, cw(c, side + f + "Distal", side + f + "Intermediate") * smoothstep(-0.010, 0.020, (c.P - j) @ norm(t - j)))
    c.over(k * S * 0.95, np.array([0.020, 0.019, 0.020]), rough=0.24)


def canvas_(c, name, col, seed, freq=34):
    m = c.mask(name)
    c.alb[m] = col * (0.72 + 0.55 * nz.fbm01(c.P[m], freq, 4, 0.6, seed))[:, None]
    c.rough[m] = 0.88
    c.relief(lambda p: 0.0005 * nz.fbm(p, 440, 2, 0.5, seed + 1), m.astype(float))


def pod_light(c, at, on, k=0.20):
    """What the pods throw onto everything next to them."""
    glow = np.zeros(len(c.P))
    for p0, n, r in at:
        glow = np.maximum(glow, np.exp(-(np.linalg.norm(c.P - p0 - n * r * 0.6, axis=1) / (r * 1.7)) ** 2))
    c.over(glow * k * on, GLOW * 0.35)


def paint_infected_soldier_b():
    c = start("infected_soldier_b", "middleage_african_male")
    J, P, N = c.J, c.P, c.N0
    S, te, ve, po, pa, bo, we, ki = (fm(c, n) for n in ("skin", "tee", "vest", "pouch", "pants", "boots", "web", "kit"))
    at = c.d["extra"]["pods"]
    rotten_skin(c, c.mask("skin"), base=(0.150, 0.118, 0.090), blotch=(0.090, 0.062, 0.085), green=(0.105, 0.112, 0.070), seed=1703, veins=0.6, sores=0.22)
    c.alb *= (1 - 0.40 * cw(c, *["%s%s" % (s_, k) for s_ in ("Left", "Right") for k in ("UpperArm", "LowerArm", "Hand")], *fingers_of("Left"), *fingers_of("Right")) * S)[:, None]  # the photo has them lighter than the face
    skin_relief(c, S)
    hair_paint(c, col=(0.012, 0.010, 0.009), patchy=0.45, stubble=0.40, seed=1741)
    mouth_and_sockets(c, eye_dark=0.92)
    infection(c, S, at, 1031)
    black_nails(c, S, "Left")
    # ---- brown undershirt, camouflage, canvas
    m = c.mask("tee")
    c.alb[m] = np.array([0.098, 0.074, 0.046]) * (0.75 + 0.5 * nz.fbm01(P[m], 12, 4, 0.6, 1750))[:, None]
    c.rough[m] = 0.90
    camo(c, c.mask("pants"), (OLIVE * 1.18, OLIVE * [0.50, 0.66, 0.52], np.array([0.056, 0.043, 0.024]), np.array([0.012, 0.012, 0.010])), 6.0, 1752)
    c.rough[c.mask("pants")] = 0.88
    cloth = te + pa
    weave(c, cloth)
    worn(c, cloth, 0.55, 1753, 1.7)
    canvas_(c, "vest", OLIVE * [0.92, 0.94, 0.86], 1757)
    canvas_(c, "pouch", OLIVE * [1.10, 1.12, 1.02], 1759)
    canvas_(c, "web", WEB, 1755)
    worn(c, ve + po, 0.35, 1761, 1.8)
    leather(c, c.mask("boots"), (0.016, 0.013, 0.011), rough=0.46, seed=1754, wear=0.6)
    c.over(bo * smoothstep(0.030, 0.022, P[:, 2]), np.array([0.012, 0.011, 0.010]), rough=0.9)
    # hard plastic on the knee, nylon at the thigh: nothing in it
    low = P[:, 2] < J["RightLowerLeg"][2] + 0.12
    m = c.mask("kit")
    c.alb[m] = np.array([0.026, 0.028, 0.022]) * (0.8 + 0.4 * nz.fbm01(P[m], 40, 3, 0.6, 1763))[:, None]
    c.rough[m] = np.where(low[m], 0.52, 0.80)
    edge = ki * low * smoothstep(0.60, 0.95, nz.fbm01(P, 55, 4, 0.65, 1764))
    c.over(edge * 0.6, np.array([0.12, 0.115, 0.095]), rough=0.75)
    hol = ki * (1 - low) * (P[:, 2] > np.quantile(P[(ki * (1 - low)) > 0][:, 2], 0.93)) if (ki * (1 - low)).any() else 0 * ki
    c.over(hol, np.array([0.004, 0.004, 0.004]), rough=0.95)
    # ---- the back of the vest: property of
    z0 = J["UpperChest"][2] + 0.075
    wear_ = smoothstep(-0.50, -0.05, nz.fbm(P, 60, 4, 0.65, 1766)) * (0.70 + 0.30 * smoothstep(-0.3, 0.3, nz.fbm(P, 9, 3, 0.6, 1767)))
    white = np.array([0.40, 0.385, 0.33])
    for text, dz, w in (("IF FOUND", 0.0, 0.200), ("RETURN TO", -0.052, 0.235), ("AREA 51\u00bd", -0.114, 0.280)):
        c.over(decal(c, c.mask("vest"), text_mask(text, 150, 0.035 if "A" == text[0] else 0.07, 9), (0, -0.2, z0 + dz), (1, 0, 0), (0, 0, 1), w, (0, -1, 0)) * wear_ * 0.9, white, rough=0.85)
    # ---- dog tags and their chain
    for n, k in (("cord", 1.0), ("tag", 0.80)):
        m = c.mask(n)
        c.alb[m] = np.array([0.42, 0.42, 0.40]) * k * (0.75 + 0.4 * nz.fbm01(P[m], 120, 3, 0.6, 1768))[:, None]
        c.rough[m], c.metal[m] = 0.36, 0.95
    ta = fm(c, "tag")
    lines = smoothstep(0.35, 0.75, np.sin(P[:, 2] * 2 * np.pi / 0.0085)) * smoothstep(-0.1, 0.1, nz.fbm(P * [1, 1, 0.05], 260, 2, 0.5, 1769))
    c.over(ta * lines * 0.7, np.array([0.05, 0.05, 0.05]), rough=0.5)
    # ---- dirt, blood, and the other thing
    raw = S * cw(c, "Hips", "Spine", "Chest", "RightUpperLeg", "LeftUpperLeg", "RightLowerLeg", "LeftLowerLeg")
    for n, am, g, du in ((te, 0.60, 0.3, 0.35), (ve + po, 0.55, 0.3, 0.5), (pa, 0.55, 0.60, 0.5), (bo, 0.45, 0.35, 0.30), (we + ki, 0.40, 0.2, 0.5), (S, 0.22, 0.1, 0.35), (raw, 0.85, 0.0, 0.12)):
        grime(c, n, am, seed=1771 + int(am * 100), ground=g, dust_amount=du)
    c.over(raw * smoothstep(-0.25, 0.25, nz.fbm(P, 24, 4, 0.6, 1776)) * 0.85, np.array([0.105, 0.022, 0.016]) * (0.6 + 0.8 * nz.fbm01(P, 60, 3, 0.6, 1777))[:, None], rough=0.34)
    c.over(raw * smoothstep(0.10, 0.40, nz.fbm(P, 30, 4, 0.6, 1778)) * 0.9, np.array([0.020, 0.008, 0.008]), rough=0.28)
    ragged_edges(c, cloth)
    bloody_mouth(c, S, seed=1782, amount=1.0)
    front = ahead(c, np.clip(te + ve + po, 0, 1))
    chest = np.array([0.02, 0.12, J["UpperChest"][2] + 0.05])
    splash(c, chest, 0.095, 0.95, 1783, (1.0, 1.4, 1.4), only=front, dry=0.55)
    drip(c, chest + [0.0, 0, -0.03], 0.060, 0.30, 1784, only=front, dry=0.6)
    splash(c, J["RightHand"], 0.110, 0.95, 1785, only=cw(c, "RightHand", "RightLowerArm", *fingers_of("Right")) * S, dry=0.8)
    splash(c, J["RightLowerArm"] + [0.02, 0, -0.08], 0.050, 0.8, 1786, (1, 1, 1.6), only=cw(c, "RightLowerArm") * S, dry=0.8)
    splash(c, J["LeftLowerLeg"] + [0.0, 0.08, 0.0], 0.060, 0.8, 1787, only=np.clip(pa + S, 0, 1), dry=0.8)
    with ichor():
        hc = np.array([0.0, J["LeftEye"][1] - 0.085, J["LeftEye"][2] + 0.015])
        he_ = S * cw(c, "Head", "Jaw", "Neck")
        splash(c, hc + [-0.05, 0.06, 0.03], 0.055, 0.8, 1791, (1, 1.2, 1.2), only=he_, dry=0.3)
        pt.runs(c, [(J["LeftEye"][0] - 0.034, J["LeftEye"][2] + 0.050), (J["LeftEye"][0] + 0.022, J["LeftEye"][2] + 0.055)], 6, (0.0022, 0.0044), (0.05, 0.15), 1794, he_ * smoothstep(0.0, 0.05, P[:, 1] - J["Head"][1]), dry=0.15, pool=0.6)
        splash(c, J["LeftUpperArm"] + [0.03, 0.05, 0.0], 0.085, 0.9, 1792, (1, 1.4, 1.2), only=np.clip(te + ve + S, 0, 1), dry=0.35)
        drip(c, J["LeftUpperArm"] + [0.050, 0.08, -0.02], 0.055, 0.30, 1793, only=np.clip(ve + te + po, 0, 1) * smoothstep(-0.02, 0.05, P[:, 1]), dry=0.35)
        drip(c, np.array([-0.115, -0.12, J["Neck"][2] - 0.02]), 0.050, 0.30, 1796, only=ve * smoothstep(0.02, -0.05, P[:, 1]), dry=0.35)
        for i, (p0, n, r) in enumerate(at):
            if r > 0.025 and p0[0] < -0.2:
                splash(c, p0 - [0, 0, r * 1.3], r * 1.2, 0.75, 1795 + i, (1, 1, 1.5), only=S, dry=0.25)
    spawn(c, at, 1061)
    pod_light(c, at, np.clip(S + ve + te, 0, 1))
    rotten_teeth(c)
    dead_eyes(c, iris=(0.42, 0.50, 0.36))
    crowd.write_maps(c, double_sided=True, notes="Infected: soldier, bareheaded, spawn all over the skull. The saturated green (g - max(r, b) > 0.25 in the picture) marks what should glow")


def rect(x, z, cx, cz, w, h):
    """Signed distance to a rectangle (inside < 0)."""
    dx, dz = np.abs(x - cx) - w / 2, np.abs(z - cz) - h / 2
    return np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) + np.minimum(np.maximum(dx, dz), 0)


def stitched(c, d, on, dark=0.5, groove=0.0008):
    """A seam where d = 0."""
    a = smoothstep(0.0034, 0.0010, np.abs(d)) * on
    c.over(a * dark, c.alb * 0.42)
    c.relief_map(-groove * a, on)


def paint_infected_scientist():
    c = start("infected_scientist", "old_caucasian_male")
    J, P, N = c.J, c.P, c.N0
    S, co, sh, pa, bo, fr = (fm(c, n) for n in ("skin", "coat", "shirt", "pants", "shoes", "frame"))
    at = c.d["extra"]["pods"]
    trunk = [a for a in at if a[0][2] < J["Neck"][2] - 0.005]
    hd, ne, ub, eye = J["Head"], J["Neck"], J["UpperChest"], J["RightEye"]
    rotten_skin(c, c.mask("skin"), base=(0.330, 0.310, 0.255), blotch=(0.150, 0.100, 0.120), green=(0.165, 0.185, 0.115), seed=2703, veins=0.8, sores=0.25)
    skin_relief(c, S)
    f1, _, cell = nz.worley(P, 48, 2705)
    c.over(smoothstep(0.30, 0.18, f1) * (cell < 0.22) * S * cw(c, "Head", "Jaw") * smoothstep(hd[2] + 0.06, hd[2] + 0.10, P[:, 2]) * 0.6, np.array([0.150, 0.100, 0.062]))  # age
    ring = S * smoothstep(eye[2] + 0.075, eye[2] + 0.045, P[:, 2]) * smoothstep(hd[1] + 0.075, hd[1] + 0.045, P[:, 1]) * c.x.get("g_scalp", np.zeros(len(P)))
    grey_ = np.array([0.225, 0.220, 0.205])
    c.over(ring * 0.75, grey_ * (0.7 + 0.6 * nz.fbm01(P, 130, 3, 0.6, 2706, scale=(1.0, 0.35, 0.25)))[:, None], rough=0.8)
    hair_paint(c, col=(0.150, 0.146, 0.135), cover=0.0, stubble=0.5, seed=2741)
    mouth_and_sockets(c, eye_dark=0.90)
    infection(c, S, at, 2031)
    strands(c, c.mask("hair"), (0.250, 0.243, 0.222), seed=2752, greasy=0.12, rough=0.72, grey=0.35, relief=0.7)
    # ---- one nitrile glove, he has read the instructions
    gl = S * cw(c, "RightHand", *fingers_of("Right")) * smoothstep(-0.008, 0.004, (P - J["RightHand"]) @ norm(J["RightHand"] - J["RightLowerArm"]) + 0.02)
    ix = np.asarray(J["RightIndexDistal"])
    torn = smoothstep(0.024, 0.016, np.linalg.norm(P - ix, axis=1) + 0.006 * nz.fbm(P, 90, 3, 0.6, 2708))
    gl = gl * (1 - torn)
    c.over(gl, np.array([0.030, 0.115, 0.205]) * (0.75 + 0.45 * nz.fbm01(P, 40, 4, 0.6, 2709))[:, None], rough=0.36)
    c.relief(lambda p: 0.0009 * nz.ridged(nz.warp(p, 40, 0.008, 2710, 2), 34, 2, 0.5, 2711), gl)
    # ---- the coat, white once
    white = np.array([0.560, 0.555, 0.520])
    m = c.mask("coat")
    c.alb[m] = white * (0.86 + 0.20 * nz.fbm01(P[m], 10, 4, 0.6, 2750))[:, None]
    c.rough[m] = 0.86
    front, z0 = co * (N[:, 1] > 0.1) * (P[:, 1] > 0.02), J["Hips"][2] - 0.060
    for x in (-0.150, 0.150):
        d = rect(P[:, 0], P[:, 2], x, z0 - 0.095, 0.150, 0.180)
        stitched(c, d, front, 0.7)
        c.relief_map(0.0014 * (d < 0) * front, front)
        stitched(c, P[:, 2] - (z0 - 0.026), front * (np.abs(P[:, 0] - x) < 0.074), 0.35)
    d = rect(P[:, 0], P[:, 2], -0.085, ub[2] - 0.100, 0.105, 0.125)
    stitched(c, d, front, 0.7)
    for z in (z0 + 0.225, z0 + 0.105, z0 - 0.015):
        r_ = np.hypot(P[:, 0] - 0.012, P[:, 2] - z)
        c.over(smoothstep(0.0100, 0.0085, r_) * front, np.array([0.30, 0.29, 0.255]), rough=0.35)
        c.over(smoothstep(0.0100, 0.0112, r_) * smoothstep(0.0150, 0.0112, r_) * front * 0.7, white * 0.25)
        c.over(smoothstep(0.0022, 0.0014, np.minimum(np.hypot(P[:, 0] - 0.0095, P[:, 2] - z), np.hypot(P[:, 0] - 0.0145, P[:, 2] - z))) * front, np.array([0.03, 0.03, 0.03]))
    behind = co * (P[:, 1] < 0.0) * (np.abs(P[:, 0]) < 0.115)
    for dz in (-0.022, 0.022):
        stitched(c, P[:, 2] - (J["Spine"][2] + 0.045 + dz), behind, 0.6)
    hemz = c.x.get("tz", np.zeros(len(P)))
    stitched(c, (hemz - 0.93) * 0.42, co * (hemz > 0.5), 0.45)
    c.relief(lambda p: 0.0011 * nz.ridged(nz.warp(p, 9, 0.03, 2752, 2) * [1, 1, 0.45], 9, 2, 0.5, 2753), co)
    # ---- shirt, tie, trousers, shoes
    m = c.mask("shirt")
    ti = smoothstep(0.35, 0.65, c.x.get("tie", np.zeros(len(P)))) * sh
    c.alb[m] = np.array([0.330, 0.375, 0.400]) * (0.80 + 0.3 * nz.fbm01(P[m], 14, 4, 0.6, 2760))[:, None]
    c.rough[m] = 0.85
    stripe = smoothstep(-0.25, 0.25, np.sin((P[:, 0] + P[:, 2]) * 2 * np.pi / 0.026))
    c.over(ti, np.array([0.130, 0.028, 0.022]) + (np.array([0.115, 0.088, 0.030]) - np.array([0.130, 0.028, 0.022])) * stripe[:, None], rough=0.62)
    m = c.mask("pants")
    c.alb[m] = np.array([0.078, 0.066, 0.050]) * (0.75 + 0.5 * nz.fbm01(P[m], 16, 4, 0.6, 2762))[:, None]
    c.rough[m] = 0.9
    weave(c, sh + pa)
    leather(c, c.mask("shoes"), (0.050, 0.026, 0.013), rough=0.42, seed=2764, wear=0.55)
    c.over(bo * smoothstep(0.026, 0.020, P[:, 2]), np.array([0.014, 0.012, 0.011]), rough=0.9)
    # ---- glasses: the lens that is left is steamed up and cracked
    c.over(fr, np.array([0.020, 0.013, 0.009]), rough=0.30)
    g_ = fm(c, "glass")
    if g_.any():
        fog = nz.fbm01(P, 60, 3, 0.6, 2766)
        c.over(g_, (np.array([0.300, 0.330, 0.255]) * (0.55 + 0.7 * fog)[:, None]), rough=0.30)
        q = P - (eye + [0.012, 0, -0.008])
        a, r_ = np.arctan2(q[:, 2], q[:, 0]) + 0.10 * nz.fbm(P, 120, 2, 0.5, 2767), np.hypot(q[:, 0], q[:, 2])
        crack = np.zeros(len(P))
        for k in (-2.7, -1.6, -0.5, 0.35, 1.2, 2.2):
            crack = np.maximum(crack, smoothstep(0.0011, 0.0004, np.abs(np.angle(np.exp(1j * (a - k)))) * r_) * (r_ < 0.045))
        c.over(crack * g_, np.array([0.62, 0.65, 0.60]), rough=0.5)
        c.over(smoothstep(0.0055, 0.0035, r_) * g_, np.array([0.02, 0.02, 0.02]))
    # ---- pens, badge
    pe = fm(c, "pens")
    if pe.any():
        x = P[:, 0] + 0.085
        for k, col in ((-0.016, (0.012, 0.030, 0.150)), (0.0, (0.170, 0.014, 0.012)), (0.015, (0.012, 0.012, 0.014))):
            c.over(pe * (np.abs(x - k) < 0.0076), np.array(col), rough=0.30)
        c.over(pe * smoothstep(ub[2] - 0.004, ub[2] - 0.001, P[:, 2]), np.array([0.40, 0.40, 0.38]), rough=0.3, metal=0.9)
    ba = c.mask("badge")
    if ba.any():
        nb = norm(N[ba][N[ba][:, 1] > 0.3].mean(0))
        up = norm(np.array([0, 0, 1.0]) - nb[2] * nb)
        rt = np.cross(up, nb)  # to the right for who reads it
        q = np.stack([P @ rt, P @ up], -1)
        lo, hi = q[ba].min(0), q[ba].max(0)
        (w, h_), m0 = hi - lo, P[ba].mean(0)
        m0 = m0 + rt * (0.5 * (lo + hi)[0] - m0 @ rt) + up * (0.5 * (lo + hi)[1] - m0 @ up)
        u, v = (q[:, 0] - lo[0]) / w, (hi[1] - q[:, 1]) / h_
        F_ = ba * (N @ nb > 0.3)
        c.over(ba.astype(float), np.array([0.52, 0.51, 0.47]), rough=0.28, metal=0)
        c.over(F_ * (v < 0.20), np.array([0.300, 0.150, 0.010]), rough=0.28)
        c.over(F_ * (np.abs(u - 0.5) < 0.24) * (np.abs(v - 0.42) < 0.18), np.array([0.170, 0.200, 0.220]), rough=0.28)
        c.over(F_ * np.maximum(np.hypot((u - 0.5) / 0.10, (v - 0.37) / 0.085) < 1, (np.hypot((u - 0.5) / 0.19, (v - 0.60) / 0.13) < 1) & (v < 0.60)), np.array([0.235, 0.165, 0.125]), rough=0.28)
        for text, vv, ww in (("AREA 51\u00bd", 0.105, 0.74), ("SAFETY", 0.720, 0.70), ("OFFICER", 0.865, 0.76)):
            c.over(F_ * decal(c, ba, text_mask(text, 150, 0.05, 4), m0 + up * (0.5 - vv) * h_, rt, up, w * ww), np.array([0.018, 0.018, 0.022]))
    # ---- the clipboard
    F = CR[HI["LeftHand"]]
    fi, pl, up = F[:, 1], F[:, 2], -F[:, 0]
    o = J["LeftHand"] + fi * 0.135 + pl * 0.031 + up * 0.030
    q = P - o
    U, V, D = q @ np.cross(up, pl), q @ up, q @ pl  # as read from its front
    bd, pp = fm(c, "board"), fm(c, "paper")
    fibre = nz.fbm01(P, 260, 3, 0.6, 2771)
    c.over(bd, np.array([0.120, 0.066, 0.030]) * (0.65 + 0.7 * fibre)[:, None], rough=0.62)
    clip_ = bd * (V > 0.133) * (np.abs(U) < 0.046) * (D > 0.0022)
    c.over(clip_, np.array([0.50, 0.50, 0.48]), rough=0.28, metal=0.95)
    B_ = c.mask("board")
    rear = bd * (N @ pl < -0.5)
    st = rear * (rect(U, V, 0, -0.012, 0.196, 0.226) < 0)
    c.over(st, np.array([0.500, 0.490, 0.440]) * (0.85 + 0.25 * nz.fbm01(P, 24, 4, 0.6, 2772))[:, None], rough=0.55)
    c.over(st * (V > 0.056), np.array([0.018, 0.115, 0.040]), rough=0.5)
    img = lambda text, v, w, k=0.05: decal(c, B_, text_mask(text, 150, k, 5), o + up * v, np.cross(up, -pl), up, w, -pl)
    black, red = np.array([0.020, 0.019, 0.022]), np.array([0.330, 0.012, 0.010])
    c.over(st * img("SAFETY FIRST", 0.079, 0.160), np.array([0.52, 0.51, 0.46]))
    c.over(st * img("DAYS WITHOUT", 0.036, 0.165), black)
    c.over(st * img("INCIDENT", 0.012, 0.120), black)
    c.over(st * img("0", -0.066, 0.062, 0.06), red)
    F_ = pp * (N @ pl > 0.3)
    c.over(pp, np.array([0.530, 0.515, 0.450]) * (0.85 + 0.2 * nz.fbm01(P, 22, 4, 0.6, 2773))[:, None], rough=0.85)
    imgf = lambda text, v, w, k=0.04: decal(c, c.mask("paper"), text_mask(text, 150, k, 5), o + up * v, np.cross(up, pl), up, w, pl)
    c.over(F_ * imgf("SELF-ASSESSMENT", 0.108, 0.170), black)
    for i in range(8):
        v = 0.078 - 0.021 * i
        c.over(F_ * smoothstep(0.0012, 0.0005, np.abs(V - v + 0.006)) * (np.abs(U) < 0.092) * 0.6, black)
        k = 0.0028 * np.sin(U * (420 + 60 * i)) * np.sin(U * (170 - 20 * i) + i)
        c.over(F_ * smoothstep(0.0013, 0.0006, np.abs(V - v - k)) * ((U > -0.070) & (U < (0.052, 0.020, 0.064, 0.030, 0.058, 0.010, 0.040, 0.050)[i])) * 0.9, np.array([0.020, 0.030, 0.140]))
        bx = np.abs(rect(U, V, -0.083, v, 0.010, 0.010))
        c.over(F_ * smoothstep(0.0012, 0.0006, bx) * 0.8, black)
        tick = np.minimum(np.where((U > -0.088) & (U < -0.083), np.abs(V - v + 0.003 + (U + 0.083)), 1), np.where((U >= -0.083) & (U < -0.072), np.abs(V - v + 0.003 - 1.3 * (U + 0.083)), 1))
        c.over(F_ * smoothstep(0.0016, 0.0008, tick), red)
    c.over(F_ * imgf("FINE", -0.113, 0.075, 0.03), np.array([0.020, 0.030, 0.140]))
    # ---- dirt, what leaks, what was eaten
    for n, am, g, du in ((co, 0.36, 0.75, 0.40), (sh, 0.45, 0.2, 0.2), (pa, 0.50, 0.55, 0.5), (bo, 0.45, 0.25, 0.35), (S, 0.18, 0.1, 0.25), (bd + pp, 0.30, 0.2, 0.2), (fm(c, "hair"), 0.25, 0.0, 0.2)):
        grime(c, n, am, seed=2781 + int(am * 100), ground=g, dust_amount=du)
    stains(c, co, (0.170, 0.130, 0.055), 0.30, seed=2785)
    ragged_edges(c, co + sh, 0.55, (0.060, 0.070, 0.030))
    inside = S * cw(c, "Hips", "Spine", "Chest", "UpperChest", "LeftShoulder", "RightShoulder") * (1 - cw(c, "Neck", "Head", "Jaw"))
    c.over(inside * smoothstep(-0.10, 0.35, nz.fbm(P, 22, 4, 0.6, 2786)) * 0.7, np.array([0.085, 0.030, 0.030]) * (0.6 + 0.8 * nz.fbm01(P, 60, 3, 0.6, 2787))[:, None], rough=0.28)
    bloody_mouth(c, S, seed=2782, amount=0.85)
    chest = np.array([0.01, 0.13, ub[2] - 0.02])
    splash(c, chest, 0.070, 0.90, 2783, (0.9, 1.4, 1.6), only=ahead(c, np.clip(co + sh, 0, 1)), dry=0.6)
    splash(c, J["RightHand"], 0.095, 0.62, 2784, only=np.clip(cw(c, "RightHand", "RightLowerArm", *fingers_of("Right")) * (S + co), 0, 1), dry=0.75)
    splash(c, np.array([0.16, 0.13, z0 - 0.16]), 0.055, 0.8, 2788, (1, 1.5, 1.6), only=ahead(c, co), dry=0.8)
    with ichor():
        for i, (p0, n, r) in enumerate(trunk):
            cl = co * (N @ n > -0.1)
            splash(c, p0 + n * 0.03, r * 1.75, 0.85, 2791 + i, (1, 1.2, 1.15), only=np.clip(cl + sh, 0, 1), dry=0.35, drops=r > 0.04)
            drip(c, p0 + n * 0.03 - [0, 0, r * 0.9], r * 0.75, 0.12 + 3.2 * r, 2811 + i, only=np.clip(cl + sh, 0, 1), dry=0.35)
        pt.runs(c, [(J["LeftEye"][0] - 0.020, J["LeftEye"][2] - 0.018), (J["LeftEye"][0] + 0.014, J["LeftEye"][2] - 0.020)], 4, (0.0020, 0.0036), (0.03, 0.09), 2794, S * smoothstep(0.02, 0.07, P[:, 1] - hd[1]), dry=0.15, pool=0.6)
        drip(c, np.array([-0.075, 0.0, ne[2] + 0.005]), 0.045, 0.16, 2795, only=np.clip(co + sh + S, 0, 1) * (P[:, 0] < -0.03), dry=0.3)
    spawn(c, at, 2061)
    pod_light(c, at, np.clip(S + co + sh, 0, 1), 0.16)
    rotten_teeth(c)
    dead_eyes(c, iris=(0.42, 0.50, 0.36))
    crowd.write_maps(c, double_sided=True, notes="Infected: scientist in a lab coat, spawn has gone through its back and front. The saturated green (g - max(r, b) > 0.25 in the picture) marks what should glow")


# ================================================================ plastic soldiers
def bending(c):
    """Where he bends although plastic does not like that: 1 in the middle between two bones that move against each other."""
    out = np.zeros(len(c.P))
    for s in ("Left", "Right"):
        for a, b in (("UpperArm", "LowerArm"), ("LowerArm", "Hand"), ("Hips", "UpperLeg"), ("UpperLeg", "LowerLeg"), ("LowerLeg", "Foot"), ("Shoulder", "UpperArm"), ("UpperChest", "UpperArm")):
            q = lambda n: cw(c, n if n in ("Hips", "UpperChest") else s + n)
            out = np.maximum(out, np.sqrt(np.clip(4 * q(a) * q(b), 0, 1)))
    out = np.maximum(out, np.sqrt(np.clip(4 * cw(c, "Neck") * np.maximum(cw(c, "Head"), cw(c, "UpperChest")), 0, 1)))
    return out


def scratches(c, on, n, seed, length=(0.03, 0.16), width=0.0011):
    """Straight scores in the surface, most of them in bundles that run the same way. Returns their mask."""
    from scipy.spatial import cKDTree
    g = np.random.default_rng(seed)
    ix = np.nonzero(on > 0.5)[0]
    t = cKDTree(c.P[ix])
    out = np.zeros(len(c.P))
    d = None
    for i in range(n):
        if d is None or g.random() < 0.35:
            o, d = ix[g.integers(len(ix))], g.normal(size=3)
        nn = c.N0[o]
        a = norm(d - d @ nn * nn + 0.12 * g.normal(size=3))
        m = c.P[o] + g.normal(size=3) * 0.012
        L = g.uniform(*length)
        k = ix[t.query_ball_point(m, L / 2)]
        if not len(k):
            continue
        q = c.P[k] - m
        s = q @ a
        r = np.linalg.norm(q - s[:, None] * a, axis=1)
        w = width * g.uniform(0.6, 1.5)
        out[k] = np.maximum(out[k], smoothstep(w * 1.6, w * 0.5, r) * smoothstep(0.5, 0.30, np.abs(s) / L) * g.uniform(0.45, 1.0) * (c.N0[k] @ nn > 0.3))
    return out


def sticker(c, on, o, n, up, w, h, text, col, ink, seed, peel=0.12):
    """Paper label that somebody has tried to scratch off. on: where it may stick."""
    n = norm(np.asarray(n, float))
    up = norm(np.asarray(up, float) - np.dot(up, n) * n)
    rt = np.cross(up, n)
    q = c.P - o
    u, v, d = q @ rt, q @ up, q @ n
    r = np.maximum(np.abs(u) - w / 2, np.abs(v) - h / 2)
    k = nz.fbm(c.P, 60, 4, 0.6, seed)
    torn = smoothstep(peel - 0.5, peel - 0.62, k + 0.9 * (u / w) * 1.0)
    a = on * (r < 0) * (np.abs(d) < 0.05) * (c.N0 @ n > 0.2)
    c.over(a * 0.55, np.array([0.30, 0.29, 0.25]) * (0.6 + 0.5 * nz.fbm01(c.P, 150, 3, 0.6, seed + 1))[:, None], rough=0.95)  # the layer that never comes off
    b = a * (1 - torn)
    c.over(b, np.asarray(col) * (0.85 + 0.2 * nz.fbm01(c.P, 40, 3, 0.6, seed + 2))[:, None], rough=0.7)
    m = on > 0
    c.over(b * decal(c, m, text_mask(text, 150, 0.05, 5), o, rt, up, w * 0.86, n), np.asarray(ink))
    c.relief_map(0.0006 * b + 0.0003 * a, 1.0)
    return b


def paint_plastic(cid, green, back, seed, label):
    c = start(cid, None)
    J, P, N = c.J, c.P, c.N0
    S, G, B_ = (fm(c, n) for n in ("skin", "gun", "stand"))
    X = lambda k: c.x.get(k, np.zeros(len(P)))
    on = np.ones(len(P))
    green = np.asarray(green, float)
    # ---- the plastic itself: streaks from the mould, a little uneven, scuffed
    q = nz.warp(P, 5, 0.05, seed, 2)
    flow = nz.fbm(q * [1, 1, 0.35], 11, 4, 0.6, seed + 1)
    streak = smoothstep(0.62, 0.95, nz.ridged(q * [1, 1, 0.5], 7, 2, 0.5, seed + 2))
    c.alb[:] = green * (1 + 0.16 * flow + 0.14 * streak)[:, None]
    c.rough[:] = np.clip(0.40 + 0.07 * nz.fbm(P, 22, 3, 0.5, seed + 3), 0.25, 0.6)
    pale = lambda k: np.clip(green * 2.1 + np.array([0.085, 0.105, 0.075]), 0, 0.6) * (0.8 + 0.4 * nz.fbm01(P, 70, 3, 0.6, seed + 4))[:, None] * k
    c.relief(lambda p: 0.00035 * nz.fbm(p, 150, 2, 0.5, seed + 5) + 0.0010 * nz.fbm(p, 24, 2, 0.5, seed + 6), on)
    # the seam where the two halves of the mould met, and what squeezed out of it
    y = np.abs(X("yseam"))
    seam = S * smoothstep(0.0055, 0.0020, y)
    c.over(seam * 0.42, pale(0.85), rough=0.5)
    # ---- whitened where it was forced to bend, in lines across the limb
    bend = bending(c) * (S > 0)
    lines = smoothstep(0.42, 0.80, nz.ridged(nz.warp(P, 26, 0.010, seed + 7, 2) * [0.35, 0.35, 1.0], 34, 2, 0.5, seed + 8))
    wh = smoothstep(0.50, 0.98, bend) * (0.30 + 0.70 * lines) * smoothstep(-0.45, 0.25, nz.fbm(P, 9, 3, 0.6, seed + 9))
    c.over(wh * 0.62, pale(1.0), rough=0.55)
    c.relief(lambda p: -0.0009 * smoothstep(0.55, 0.85, nz.ridged(nz.warp(p, 26, 0.010, seed + 7, 2) * [0.35, 0.35, 1.0], 34, 2, 0.5, seed + 8)), wh)
    # ---- teeth
    bi = np.clip(X("bite"), 0, 1)
    c.over(smoothstep(0.05, 0.75, bi) * (0.35 + 0.65 * nz.fbm01(P, 90, 3, 0.6, seed + 10)) * 0.80, pale(1.05), rough=0.62)
    # ---- corners rubbed pale, scratches
    e = np.clip(c.cavity(1.4), 0, 1)
    c.over(np.clip(e * 1.9 - 0.25, 0, 1) * smoothstep(0.30, 0.62, nz.fbm01(P, 30, 4, 0.6, seed + 11)) * 0.55, pale(0.95), rough=0.5)
    sc = scratches(c, S + G, 150, seed + 20)
    c.over(sc * 0.75, pale(1.0), rough=0.6)
    c.relief_map(-0.0007 * sc, 1.0)
    # marks of the pins that pushed him out of the mould
    for a, n in (((0.062, J["Chest"][2] - 0.42), -1), ((-0.10, J["LeftUpperLeg"][2] - 0.20), -1), ((0.11, J["LeftUpperLeg"][2] - 0.20), -1), ((-0.11, J["LeftUpperLeg"][2] - 0.17), 1)):
        r = np.hypot(P[:, 0] - a[0], P[:, 2] - a[1])
        f = S * (N[:, 1] * n > 0.35)
        c.relief_map(-0.0011 * smoothstep(0.0115, 0.0100, r) * f, f)
        c.over(f * smoothstep(0.0022, 0.0008, np.abs(r - 0.0110)) * 0.45, pale(0.8))
    # ---- heat
    m = np.clip(X("melt"), 0, 1) * S
    if m.max() > 0.1:
        hd = J["Head"]
        side = S * smoothstep(0.0, -0.045, P[:, 0]) * smoothstep(hd[2] - 0.13, hd[2] - 0.07, P[:, 2]) * smoothstep(hd[2] + 0.12, hd[2] + 0.04, P[:, 2]) * smoothstep(0.02, 0.08, P[:, 1] - J["Head"][1] + 0.02) * (1 - np.clip(X("helmet"), 0, 1))
        h = np.maximum(m, 0.9 * side)
        burnt = smoothstep(0.05, 0.75, h + 0.35 * nz.fbm(P, 20, 4, 0.6, seed + 50) * (h > 0.02))
        c.over(burnt * 0.62, np.array([0.030, 0.038, 0.012]) * (0.7 + 0.7 * nz.fbm01(P, 40, 3, 0.6, seed + 51))[:, None], rough=0.20)
        c.rough = np.where(h > 0.25, np.minimum(c.rough, 0.24), c.rough)
        f1, _, cell = nz.worley(P, 105, seed + 52)
        c.relief(lambda p: 0.0016 * smoothstep(0.42, 0.15, nz.worley(p, 105, seed + 52)[0]) * (nz.worley(p, 105, seed + 52)[2] < 0.4), burnt)
        c.over(burnt * smoothstep(0.24, 0.10, f1) * (cell < 0.25) * 0.8, np.array([0.010, 0.010, 0.006]), rough=0.5)
    # ---- raised letters on his back, a price
    f, _, bn = None, None, (0, -1, 0)
    m = S > 0
    le = np.zeros(len(P))
    for word, o, w in back:
        le = np.maximum(le, S * (N[:, 1] < -0.5) * decal(c, m, text_mask(word, 150, 0.05, 8), np.asarray(o, float), (1, 0, 0), (0, 0, 1), w, bn))
    c.relief_map(0.0022 * c.L.blur(le, 0.6), 1.0)
    c.over(le * 0.55, pale(0.95), rough=0.48)
    text, part, o, n, up, sw, sh, col, ink = label
    if part == "gun":
        F, og = np.asarray(c.d["extra"]["bones"][0][3], float), np.asarray(c.d["extra"]["bones"][0][2], float)
        o, n, up = og + F @ np.asarray(o, float), F @ np.asarray(n, float), F @ np.asarray(up, float)
    sticker(c, fm(c, part), np.asarray(o, float), n, up, sw, sh, text, col, ink, seed + 60)
    # ---- a decade under the furniture: dust on top, fluff in the corners, something sticky below
    grime(c, on, 0.34, seed=seed + 70, ground=0.35, col=(0.040, 0.036, 0.026), dust=(0.215, 0.200, 0.170), dust_amount=0.50, folds=0.85)
    up_ = smoothstep(0.35, 0.90, c.N[:, 2])
    du = up_ * smoothstep(-0.25, 0.45, nz.fbm(P, 13, 4, 0.65, seed + 71)) * smoothstep(0.15, 0.6, c.ao)
    c.over(du * 0.62, np.array([0.225, 0.210, 0.180]) * (0.75 + 0.5 * nz.fbm01(P, 120, 3, 0.6, seed + 72))[:, None], rough=0.97)
    fl = smoothstep(0.945, 0.985, nz.ridged(nz.warp(P, 9, 0.05, seed + 73, 2), 19, 1, 0.5, seed + 74)) * smoothstep(0.10, 0.40, nz.fbm(P, 7, 2, 0.5, seed + 75)) * (up_ + 0.5 * B_)
    c.over(np.clip(fl, 0, 1) * 0.6, np.array([0.33, 0.32, 0.30]), rough=0.98)
    # ---- the stand: grain on top, snapped edge, mud and hairs
    if B_.any():
        c.relief(lambda p: 0.0008 * smoothstep(0.5, 0.2, nz.worley(p, 95, seed + 80)[0]), B_ * (N[:, 2] > 0.6))
        x = np.abs(P[:, 0])
        br = B_ * smoothstep(0.076, 0.062, x) * (np.abs(N[:, 0]) > 0.45)
        c.over(br * 0.80, pale(1.10), rough=0.75)
        c.relief(lambda p: 0.0018 * nz.fbm(p * [1, 1, 0.3], 70, 3, 0.6, seed + 81), br)
    crowd.write_maps(c, kind="plastic", double_sided=True, notes="Moulded plastic, semi-gloss, no metal")


def paint_plastic_soldier_rifle():
    d = crowd.load("plastic_soldier_rifle")
    A, J = d["atlas"], d["J"]
    paint_plastic("plastic_soldier_rifle", (0.044, 0.112, 0.034), (("NOT A", (0, 0, 1.352), 0.096), ("TOY", (0, 0, 1.300), 0.080)), 4101,
                  ("10p", "skin", (-0.105, 0.045, J["Head"][2] + 0.115), (-1, 0.15, 0.45), (0, 0.22, 1), 0.070, 0.044, (0.60, 0.19, 0.022), (0.03, 0.03, 0.03)))


def paint_plastic_soldier_bazooka():
    paint_plastic("plastic_soldier_bazooka", (0.064, 0.100, 0.030), (("AGES 3+", (0, 0, 1.268), 0.200),), 4207,
                  ("REDUCED", "gun", (0.030, 0.480, 0.096), (1, 0, 0.25), (0, 0, 1), 0.130, 0.036, (0.56, 0.030, 0.022), (0.62, 0.60, 0.55)))


def frame_x(a):
    """Some direction across a."""
    a = norm(np.asarray(a, float))
    return norm(np.cross(a, [0.3, 0.9, 0.1]))


TORSO = ("Hips", "Spine", "Chest", "UpperChest")
CR = __import__("lib.anim", fromlist=["CR"]).CR
HI = skel.HERO_IDX

if __name__ == "__main__":
    for i in sys.argv[1:]:
        t = time.time()
        globals()["paint_" + i]()
        print(i, "painted in %.1fs" % (time.time() - t), flush=True)
