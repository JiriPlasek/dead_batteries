"""Sculpts of the visitors (venv): python alien_sculpt.py grey [--h 3.0] [--look] -> .cache/work/sculpt_<id>.pkl"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import creature as cr, noise as nz, sdf, soft
from lib.anim import CR, I
from lib.creature import SIDES, V, hit, limb, onto, pair
from lib.part import Part
from lib.sdf import Shape, Tube, blend, box, chain, cone, ellipsoid, minus, offset, smax, smin


def almond(centre, F, a, b, c, rings=6, n=16, pinch=0.35, name="eyes"):
    """Bulging almond: outline a x b with pointed ends in the plane F[:,0], F[:,1], height c along F[:,2]."""
    th = np.arange(n) / n * 2 * np.pi
    r = np.sin(np.linspace(0, 1, rings + 1) * np.pi / 2)[1:]
    co = [centre + F[:, 2] * c]
    out = lambda t: (a * np.cos(t), b * np.sin(t) * np.abs(np.sin(t)) ** pinch)
    for q in r:
        x, y = out(th)
        co += list(centre + (q * x)[:, None] * F[:, 0] + (q * y)[:, None] * F[:, 1] + c * np.sqrt(max(0.0, 1 - q * q)) * F[:, 2])
    f = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    for i in range(rings - 1):
        for k in range(n):
            p, q = 1 + i * n + k, 1 + i * n + (k + 1) % n
            f.append((p, p + n, q + n, q))
    lt = np.array([len(x) for x in f])
    return Part(name, np.array(co), lt, np.array([i for x in f for i in x]), None, np.zeros((len(co), cr.NB)))


def almond_field(centre, F, a, b, c, pinch=0.35):
    """Distance (roughly) to the solid lens behind such an eye."""
    e = 2 / (1 + pinch)

    def f(P):
        q = (P - centre) @ F
        g = (np.abs(q[:, 0] / a) ** 2 + np.abs(q[:, 1] / b) ** e + (q[:, 2] / c) ** 2 + 1e-9) ** 0.5
        return (g - 1) * min(a, b, c) * 0.9
    r = np.abs(F) @ V(a, b, c)
    return Shape(f, centre - r, centre + r, 0.03)


def fingers(J, T, s, spec, tip=1.0):
    """Finger shapes of one hand. spec: {finger: (radius at the knuckle, middle, end)}."""
    out = []
    for f, r in spec.items():
        th = f == "Thumb"
        ks = ("Metacarpal", "Proximal", "Distal") if th else ("Proximal", "Intermediate", "Distal")
        p = [J[s + f + k] for k in ks] + [T[s + f + "Distal"]]
        L = [cone(p[0], p[1], r[0], r[1] * 0.92), cone(p[1], p[2], r[1] * 0.98, r[2] * 0.94), cone(p[2], p[3], r[2] * 0.98, r[2] * 0.80 * tip)]
        L += [ellipsoid(p[1], r[1] * 1.17), ellipsoid(p[2], r[2] * 1.17)]
        L.append(ellipsoid(p[3] - norm(p[3] - p[2]) * r[2] * 0.55, r[2] * 1.02 * tip))
        out.append(blend(*[(x, 0.004) for x in L]))
    return out


# ---------------------------------------------------------------- grey
def grey(h):
    J, T = cr.rig({"Spine": 0.62, "Chest": 0.78, "UpperChest": 0.72, "Neck": (1, 0.8, 0.66), "Head": (1, 0.55, 0.92),
                   "Shoulder": (0.7, 0.8, 0.72), "UpperArm": 0.76, "LowerArm": 1.04, "Hand": 1.09,
                   "ThumbMetacarpal": 0.85, "ThumbProximal": 1.05, "ThumbDistal": 1.15,
                   "IndexProximal": 0.80, "MiddleProximal": 0.82, "RingProximal": 0.80, "LittleProximal": 0.78,
                   **{f + k: 1.52 for f in ("Index", "Middle", "Ring", "Little") for k in ("Intermediate", "Distal")},
                   "UpperLeg": (0.62, 1, 1), "LowerLeg": 0.805, "Foot": 0.80, "Toes": (1, 0.92, 0.92)},
                  at={"Jaw": (0, 0.055, 1.318), "Eye": (0.066, 0.12, 1.385)}, hips=(0, 0.008, 0.738),
                  tips={"ThumbDistal": 1.25, **{f + "Distal": 1.55 for f in ("Index", "Middle", "Ring", "Little")}, "Toes": 1.1})
    T["Jaw"], T["Head"] = V(0, 0.135, 1.262), V(0, 0.03, 1.58)
    up = V(0, 0, 1)
    # ---- head
    skull = blend((ellipsoid((0, 0.026, 1.468), (0.130, 0.156, 0.133)), 0), (ellipsoid((0, 0.080, 1.448), (0.112, 0.108, 0.112)), 0.05), (ellipsoid((0, -0.052, 1.432), (0.098, 0.088, 0.092)), 0.04),
                  (cone((0, 0.076, 1.366), (0, 0.120, 1.262), 0.078, 0.020), 0.045))
    cheek = pair(lambda s, m: (ellipsoid((0.054 * m, 0.104, 1.330), (0.026, 0.026, 0.020)), 0.028))
    skull = blend((skull, 0), *cheek)
    # temples and cheeks fall in
    for s, m in SIDES:
        skull = minus(skull, ellipsoid((0.148 * m, 0.060, 1.445), (0.030, 0.045, 0.035)), 0.030)
        skull = minus(skull, ellipsoid((0.072 * m, 0.086, 1.288), (0.024, 0.040, 0.026)), 0.022)
    eyes, eye_f = [], {}
    dims = (0.063, 0.036, 0.026)
    for s, m in SIDES:
        w = norm(V(0.60 * m, 0.79, 0.02))
        t = norm(np.cross(up, w)) * -m  # sideways, away from the nose
        t = norm(t * m) * m
        if t[0] * m < 0:
            t = -t
        a = np.radians(27)
        u = norm(np.cos(a) * t + np.sin(a) * up)
        u = norm(u - u @ w * w)
        F = np.stack([u, np.cross(w, u), w], -1)
        c = hit(skull, (0, 0.03, 1.386), w) - w * 0.0105
        J[s + "Eye"] = c.copy()
        T[s + "Eye"] = c + w * 0.03
        eye_f[s] = (c, F)
        e = almond(c, F, *dims)
        if m < 0:  # keep the winding outward
            pass
        eyes.append(e)
    lids = []
    for s, m in SIDES:
        c, F = eye_f[s]
        th = np.linspace(0, 2 * np.pi, 41)
        o = c + (dims[0] * 1.05 * np.cos(th))[:, None] * F[:, 0] + (dims[1] * 1.10 * np.sin(th) * np.abs(np.sin(th)) ** 0.35)[:, None] * F[:, 1]
        o = onto(skull, o)
        r = 0.0052 + 0.0022 * np.clip(np.sin(th) * (1 if F[2, 1] > 0 else -1), 0, 1)
        lids.append((chain(o, r), 0.010))
    head = blend((skull, 0), *lids)
    for s, m in SIDES:
        c, F = eye_f[s]
        head = minus(head, almond_field(c, F, dims[0] * 0.985, dims[1] * 0.985, dims[2] * 1.02), 0.003)
    mz = 1.2925
    lipy = hit(skull, (0, 0.05, mz), (0, 1, 0))[1]
    mw = 0.026
    lip = []
    for k, (dz, r) in enumerate(((0.0052, 0.0042), (-0.0052, 0.0048))):
        x = np.linspace(-mw * 1.12, mw * 1.12, 11)
        p = np.stack([x, np.full(11, 0.05), mz + dz * np.cos(x / mw * 1.35) - 0.0016 * (x / mw) ** 2 * 2.2], -1)
        p = np.array([hit(skull, q, (0, 1, 0)) for q in p]) - [0, 0.0012, 0]
        lip.append((chain(p, np.full(11, r)), 0.006))
    head = blend((head, 0), *lip)
    slit = Shape(lambda P: ellipsoid((0, lipy - 0.008, mz), (mw, 0.030, 0.0034))(P - np.stack([0 * P[:, 0], 0 * P[:, 0], -0.0035 * (P[:, 0] / mw) ** 2], -1)), V(-mw, lipy - 0.038, mz - 0.010), V(mw, lipy + 0.022, mz + 0.008), 0.02)
    head = minus(head, slit, 0.0016)
    for m in (-1, 1):
        n_ = hit(skull, (0.0075 * m, 0.05, 1.3275), (0, 1, 0))
        head = minus(head, ellipsoid(n_, (0.0028, 0.007, 0.0062), frame([0, 1, 0], [np.cos(0.35), 0, np.sin(0.35) * m])), 0.003)
    # ---- neck and trunk
    neck = Tube(V(0, -0.006, 1.085), V(0, 0.19, 1), (1, 0, 0), [(0, 0.044, 0.038, 0.044), (0.05, 0.034, 0.034, 0.036), (0.11, 0.0315, 0.033, 0.033), (0.17, 0.036, 0.036, 0.036), (0.22, 0.045, 0.040, 0.046)], 0.01)
    cords = pair(lambda s, m: (limb([(0.036 * m, 0.020, 1.300), (0.029 * m, 0.036, 1.215), (0.012 * m, 0.047, 1.112)], [0.0070, 0.0066, 0.0060]), 0.012))
    wind = limb([(0, 0.052, 1.262), (0, 0.050, 1.195), (0, 0.040, 1.120)], [0.012, 0.0125, 0.012])
    z0 = 0.665
    st = [(0.680, 0.044, 0.040, 0.046), (0.712, 0.078, 0.052, 0.064), (0.748, 0.093, 0.054, 0.066), (0.790, 0.086, 0.049, 0.058), (0.835, 0.067, 0.041, 0.051), (0.875, 0.062, 0.040, 0.051), (0.920, 0.077, 0.054, 0.060),
          (0.975, 0.096, 0.071, 0.073), (1.025, 0.105, 0.074, 0.080), (1.065, 0.101, 0.064, 0.078), (1.098, 0.080, 0.046, 0.062), (1.128, 0.050, 0.033, 0.044)]
    trunk = Tube(V(0, -0.004, z0), up, (1, 0, 0), [(z - z0, a, b, c) for z, a, b, c in st], 0.02)

    def ribs(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        ph = (z + 0.40 * y - 0.945) / 0.0295
        r = (0.5 + 0.5 * np.cos(2 * np.pi * ph)) ** 1.6
        arch = 0.992 - 0.95 * x  # lower edge of the rib cage in front
        front = smoothstep(-0.02, 0.03, y)
        lo = arch * front + 0.915 * (1 - front)
        win = smoothstep(lo - 0.010, lo + 0.012, z) * smoothstep(1.108, 1.075, z) * smoothstep(0.010, 0.030, x)
        out = 0.0062 * win * (r - 0.35)
        out += 0.0060 * smoothstep(lo - 0.014, lo + 0.006, z) * smoothstep(1.10, 1.03, z) * front  # the cage stands out over the belly
        out -= 0.0050 * np.exp(-(x / 0.011) ** 2) * front * smoothstep(0.98, 1.01, z) * smoothstep(1.11, 1.08, z)  # breastbone
        out -= 0.0035 * np.exp(-(x / 0.010) ** 2) * front * smoothstep(0.78, 0.82, z) * smoothstep(0.99, 0.96, z)
        return out
    trunk = cr.displaced(trunk, ribs)
    bits = []
    ua = {s: J[s + "UpperArm"] for s, _ in SIDES}
    yoke = blend((trunk, 0), *pair(lambda s, m: [(ellipsoid(ua[s] + V(-0.006 * m, 0, 0.002), (0.037, 0.034, 0.037)), 0.034),
                                                 (limb([(0.024 * m, -0.012, 1.190), (0.060 * m, -0.006, 1.128), ua[s] + V(-0.012 * m, -0.002, 0.020)], [0.018, 0.024, 0.020]), 0.026),
                                                 (ellipsoid((0.050 * m, 0.048, 1.052), (0.044, 0.022, 0.030)), 0.022)]))
    bits.append((yoke, 0))
    for s, m in SIDES:  # collar bones lie on what is there
        q = [hit(yoke, (x * m, -0.004, z), (0, 1, 0.55)) + V(0, -0.0015, -0.001) for x, z in ((0.010, 1.092), (0.034, 1.094), (0.064, 1.094), (0.092, 1.090), (0.114, 1.084))]
        bits.append((limb(q, [0.0088, 0.0072, 0.0066, 0.0072, 0.0086]), 0.009))
        q = [hit(trunk, (0, 0, z), (np.sin(a) * m, np.cos(a), 0)) for z, a in ((0.752, 0.75), (0.776, 1.05), (0.790, 1.45), (0.792, 1.95), (0.780, 2.45))]
        bits.append((limb(q, [0.0070, 0.0095, 0.0098, 0.0085, 0.0060]), 0.014))
    bits += pair(lambda s, m: [(ellipsoid((0.056 * m, -0.070, 1.032), (0.030, 0.014, 0.050), frame([0, 1, 0], [np.cos(0.25), 0, 0.25 * m])), 0.014),
                               (ellipsoid((0.046 * m, -0.046, 0.716), (0.042, 0.034, 0.046)), 0.026)])
    zz = np.arange(0.752, 1.235, 0.0305)
    core = blend((trunk, 0), (neck, 0.034))
    spine = []
    for z in zz:
        b = hit(core, (0, 0.0 if z < 1.12 else 0.01, z), (0, -1, 0))
        spine.append((ellipsoid(b + V(0, 0.0025, 0), (0.0075, 0.0085, 0.0095)), 0.009))
    # ---- limbs
    arms, legs = {}, {}
    for s, m in SIDES:
        A, E, W = J[s + "UpperArm"], J[s + "LowerArm"], J[s + "Hand"]
        X = CR[I[s + "LowerArm"]]
        up_ = limb([A, A * 0.55 + E * 0.45, A * 0.12 + E * 0.88, E], [0.0285, 0.0255, 0.0205, 0.0215])
        fo = limb([E, E * 0.72 + W * 0.28, E * 0.32 + W * 0.68, W], [0.0205, 0.0245, 0.0175, 0.0140])
        elbow = ellipsoid(E - norm(W - E) * 0.004 - norm(V(0, 1, 0) - 0) * 0.008, 0.0195)
        fx, fz = X[:, 0], X[:, 2]
        cord = [(limb([E - V(0, 0.016, 0), E * 0.5 + W * 0.5 - fx * 0.0125 * m * -1 * 0 - fz * 0.0145, W - fz * 0.0085], [0.0070, 0.0052, 0.0050]), 0.006),
                (limb([E * 1.10 - W * 0.10 + fz * 0.012, E * 0.74 + W * 0.26 + fz * 0.0135, E * 0.40 + W * 0.60 + fz * 0.0085], [0.0070, 0.0125, 0.0050]), 0.007),
                (limb([A * 0.80 + E * 0.20 + V(0, 0.010, 0), A * 0.48 + E * 0.52 + V(0, 0.0125, 0), A * 0.12 + E * 0.88 + V(0, 0.006, 0)], [0.0110, 0.0165, 0.0070]), 0.010),
                (limb([A * 0.75 + E * 0.25 - V(0, 0.012, 0), A * 0.42 + E * 0.58 - V(0, 0.0125, 0), A * 0.08 + E * 0.92 - V(0, 0.010, 0)], [0.0105, 0.0130, 0.0070]), 0.010)]
        H = CR[I[s + "Hand"]]
        k = np.mean([J[s + f + "Proximal"] for f in ("Index", "Middle", "Ring")], 0)
        pc = 0.46 * W + 0.54 * k
        L = np.linalg.norm(k - W)
        palm = blend((ellipsoid(pc, (0.0255, L * 0.60, 0.0115), H), 0), (cone(W, J[s + "ThumbMetacarpal"], 0.0125, 0.0125), 0.012), *[(cone(W * 0.55 + J[s + f + "Proximal"] * 0.45, J[s + f + "Proximal"], 0.0080, 0.0098), 0.009) for f in ("Index", "Middle", "Ring")])
        knob = pair(lambda q, n_: (ellipsoid(W + H[:, 0] * 0.0125 * n_ - H[:, 1] * 0.004, 0.0078), 0.007))
        hand = blend((palm, 0), *knob, *[(f, 0.007) for f in fingers(J, T, s, {"Thumb": (0.0105, 0.0085, 0.0078), "Index": (0.0092, 0.0078, 0.0070), "Middle": (0.0094, 0.0080, 0.0071), "Ring": (0.0090, 0.0076, 0.0068)}, 1.05)])
        arms[s] = blend((up_, 0), (elbow, 0.010), (fo, 0.012), *cord, (hand, 0.012))
        U, K, Q, B = J[s + "UpperLeg"], J[s + "LowerLeg"], J[s + "Foot"], J[s + "Toes"]
        th = limb([U, U * 0.66 + K * 0.34, U * 0.22 + K * 0.78, K], [0.0480, 0.0430, 0.0315, 0.0300])
        cal = K * 0.72 + Q * 0.28 + V(0, -0.010, 0)
        sh = limb([K, cal, K * 0.34 + Q * 0.66 + V(0, -0.002, 0), Q], [0.0280, 0.0325, 0.0210, 0.0172])
        knee = ellipsoid(K + V(0, 0.018, 0.004), (0.0225, 0.0175, 0.028))
        tib = limb([K + V(0, 0.022, -0.030), K * 0.5 + Q * 0.5 + V(0, 0.017, 0)], [0.0085, 0.0060])
        quad = [(limb([U * 0.92 + K * 0.08 + V(o * m, 0.026, 0), U * 0.45 + K * 0.55 + V(o * 0.9 * m, 0.0235, 0), K + V(o * 0.45 * m, 0.014, 0.030)], [0.013, 0.0185, 0.0065]), 0.011) for o in (0.017, -0.015)]
        ham = [(limb([U * 0.80 + K * 0.20 + V(o * m, -0.024, 0), U * 0.40 + K * 0.60 + V(o * m, -0.0165, 0), K + V(o * 1.25 * m, -0.011, -0.012)], [0.014, 0.0150, 0.0062]), 0.010) for o in (0.013, -0.012)]
        ank = pair(lambda q, n_: (ellipsoid(Q + V(0.0135 * n_, -0.002, 0.004), 0.0095), 0.008))
        fr = CR[I[s + "Toes"]]
        zs = 0.0
        foot = [(limb([K * 0.36 + Q * 0.64 + V(0, -0.012, 0), Q + V(0, -0.0165, 0.004), Q + V(0, -0.026, -0.026)], [0.0080, 0.0088, 0.0135]), 0.010), (ellipsoid(Q + V(0, -0.0165, -0.0345), (0.0165, 0.0270, 0.0195)), 0.018), (limb([Q + V(0, 0.004, -0.012), Q * 0.5 + B * 0.5 + V(0, 0, 0.000), B + V(0, 0, 0.001)], [0.0215, 0.0185, 0.0150]), 0.012),
                (ellipsoid(B + V(0, 0, -0.001), (0.029, 0.030, 0.0125), fr), 0.012)]
        for k, (o, r, L) in enumerate(((0.0195, 0.0098, 0.056), (0.0, 0.0092, 0.064), (-0.0190, 0.0086, 0.052))):
            a = fr @ V(o, 0.004, 0) * [1, 1, 1] if m > 0 else fr @ V(-o, 0.004, 0)
            a = B + a * [1, 1, 0] + V(0, 0, -0.003)
            d = norm(fr[:, 1] + (0.16 * (1 if o > 0 else -1 if o < 0 else 0)) * fr[:, 0] * (1 if m > 0 else -1))
            foot.append((blend((cone(a, a + d * L * 0.55 + V(0, 0, 0.004), r, r * 0.92), 0), (cone(a + d * L * 0.55 + V(0, 0, 0.004), a + d * L, r * 1.02, r * 0.80), 0.004)), 0.006))
        leg = blend((th, 0), *quad, *ham, (knee, 0.012), (sh, 0.012), (tib, 0.008), *ank, *foot)
        zs = B[2] - 0.0165
        legs[s] = Shape(lambda P, leg=leg, zs=zs: np.where(P[:, 2] < zs + 0.03, smax(leg(P), zs - P[:, 2], 0.005), leg(P)), leg.lo, leg.hi, 0.05)
    body = blend(bits[0], (neck, 0.034), (wind, 0.012), *cords, *bits[1:], *[(legs[s], 0.028) for s, _ in SIDES], *[(arms[s], 0.026) for s, _ in SIDES], *spine)
    full = blend((body, 0), (head, 0.022))
    rough = lambda P: 0.0011 * nz.fbm(P, 24, 3, 0.55, 5) + 0.0016 * nz.fbm(P, 9, 2, 0.5, 6)
    skin = Shape(lambda P: full(P) - rough(P) * smoothstep(0.02, 0.06, np.min([np.linalg.norm(P - eye_f[s][0], axis=1) for s, _ in SIDES], 0)), full.lo, full.hi, full.m)
    t = time.time()
    p = meshed(skin, h)
    print("skin %d faces in %.0fs, z %.3f..%.3f" % (len(p.lt), time.time() - t, p.co[:, 2].min(), p.co[:, 2].max()))
    # ---- what belongs to which bone
    co = p.co
    jaw = (co[:, 2] < mz - 0.35 * (lipy - co[:, 1])) & (co[:, 1] > 0.045) & (co[:, 2] > 1.235) & (co[:, 2] > 1.262 - 0.45 * (co[:, 1] - 0.03))
    top = co[:, 2] > 1.300
    R = {"Hips": 0.075, "Spine": 0.070, "Chest": 0.075, "UpperChest": 0.080, "Neck": 0.036, "Head": 0.10, "Jaw": 0.03, "Shoulder": 0.030, "UpperArm": 0.029, "LowerArm": 0.024, "Hand": 0.022,
         "UpperLeg": 0.047, "LowerLeg": 0.032, "Foot": 0.024, "Toes": 0.022, **{f + k: 0.009 for f in ("Thumb", "Index", "Middle", "Ring") for k in ("Metacarpal", "Proximal", "Intermediate", "Distal")},
         **{"Little" + k: 0.0001 for k in ("Proximal", "Intermediate", "Distal")}}

    def split(P, lab):
        lab = np.where(lab == I["Jaw"], I["Head"], lab)
        return np.where(jaw, I["Jaw"], lab)
    cr.grow(p, J, T, 0.022, R, fixed={"Head": top & ~jaw}, split=split, small=0.35)
    eye = Part("eyes", np.concatenate([e.co for e in eyes]), np.concatenate([e.lt for e in eyes]), np.concatenate([eyes[0].lv, eyes[1].lv + len(eyes[0].co)]), None, np.zeros((2 * len(eyes[0].co), cr.NB)))
    cr.rigid(eye, "Head")
    d = np.min([almond_field(eye_f[s][0], eye_f[s][1], *dims)(co) for s, _ in SIDES], 0)
    p.extra["lid"] = smoothstep(0.020, 0.0, d)
    p.extra["mouth"] = smoothstep(0.012, 0.0, slit(co))
    p.mat = {"color": (0.5, 0.5, 0.5)}
    eye.mat = {"color": (0.02, 0.02, 0.02)}
    return dict(J=J, T=T, parts={"skin": p, "eyes": eye}, eyes=eye_f, dims=dims, mouth=(lipy, mz, mw))


# ---------------------------------------------------------------- tall one
def plate(c, along, out, w, l, t, tilt=8.0, sink=0.35):
    """Limpet of bone: lies on a surface point c, long axis `along`, its far end lifted by `tilt` degrees."""
    along, out = norm(np.asarray(along, float)), np.asarray(out, float)
    out = norm(out - out @ along * along)
    a = np.radians(tilt)
    y, z = along * np.cos(a) + out * np.sin(a), out * np.cos(a) - along * np.sin(a)
    return ellipsoid(np.asarray(c, float) - z * t * sink, (w, l, t), np.stack([np.cross(y, z), y, z], -1))


def slab(c, along, out, w, l, th, bow, tilt=9.0, seed=0, lift=0.0):
    """Scale of horn lying round a limb: w, l half width and half length, th half thickness, bow the radius it is bent around
    (across). Its far end stands off by `tilt` degrees and is broken unevenly."""
    along, out = norm(np.asarray(along, float)), np.asarray(out, float)
    out = norm(out - out @ along * along)
    a = np.radians(tilt)
    y, z = along * np.cos(a) + out * np.sin(a), out * np.cos(a) - along * np.sin(a)
    F = np.stack([np.cross(y, z), y, z], -1)
    c = np.asarray(c, float) + z * lift

    def f(P):
        q = (P - c) @ F
        an = np.arctan2(q[:, 0], q[:, 2] + bow)
        u, v = an * bow, np.hypot(q[:, 0], q[:, 2] + bow) - bow  # rolled flat
        e = 0.10 * l * nz.fbm(np.stack([u, q[:, 1], np.full(len(u), 3.7 * seed)], -1), 0.9 / l, 3, 0.6, 77 + seed)
        point = 0.35 * l * (np.abs(u) / w) ** 2.0 * (q[:, 1] > 0)  # the free end comes to a blunt point
        r = 0.30 * w
        d2 = np.stack([np.abs(u) - w + r + 0.25 * w * smoothstep(0.2 * l, l, q[:, 1]) + e, np.abs(q[:, 1]) - l + r + point + e], -1)
        rim = np.linalg.norm(np.maximum(d2, 0), axis=1) + np.minimum(d2.max(1), 0) - r
        thick = np.abs(v) - th * (0.75 + 0.55 * smoothstep(-l, l, q[:, 1]))
        return smax(rim, thick, 0.35 * th) * 0.8
    m = np.sqrt((w + 0.02) ** 2 + l ** 2 + (bow + 0.02) ** 2)
    return Shape(f, c - m, c + m, 0.04)


def tall_one(h):
    sdf.EXACT = 0.075
    H = CR[I["RightHand"]]
    ua = V(0.43, 0.005, 2.47)
    st = lambda n, k: (cr.CJ[I[n]] - cr.CJ[cr.PAR[I[n]]]) * k
    el = ua + st("RightLowerArm", 3.15)
    wr = el + st("RightHand", 3.22)
    at = {"Spine": (0, -0.045, 1.66), "Chest": (0, -0.060, 1.88), "UpperChest": (0, -0.050, 2.14), "Neck": (0, 0.075, 2.575), "Head": (0, 0.215, 2.775), "Jaw": (0, 0.265, 2.850), "Eye": (0.075, 0.44, 2.965),
          "Shoulder": (0.05, 0.06, 2.45), "UpperArm": ua, "LowerArm": el, "Hand": wr}
    # hands sculpted as half-closed claws: the horde has one bone for all fingers
    tipsR = {}
    fd = lambda a: H[:, 1] * np.cos(np.radians(a)) + H[:, 2] * np.sin(np.radians(a))
    for f, x, y, L in (("Index", 0.066, 0.218, (0.150, 0.115, 0.120)), ("Middle", 0.0, 0.232, (0.160, 0.120, 0.125)), ("Ring", -0.064, 0.212, (0.145, 0.110, 0.115)), ("Little", -0.064, 0.212, (0.145, 0.110, 0.115))):
        k = wr + H[:, 0] * x + H[:, 1] * y + H[:, 2] * 0.004
        side = H[:, 0] * (0.16 * np.sign(x))
        b = k + norm(fd(24) + side) * L[0]
        c = b + norm(fd(72) + side * 0.5) * L[1]
        at.update({f + "Proximal": k, f + "Intermediate": b, f + "Distal": c})
        tipsR[f + "Distal"] = c + norm(fd(104)) * L[2]
    t0 = wr + H @ V(0.050, 0.055, 0.012)
    t1 = t0 + H @ V(0.075, 0.060, 0.040)
    t2 = t1 + H @ V(0.012, 0.085, 0.060)
    at.update({"ThumbMetacarpal": t0, "ThumbProximal": t1, "ThumbDistal": t2})
    tipsR["ThumbDistal"] = t2 + H @ V(-0.035, 0.075, 0.070)
    J, T = cr.rig({"UpperLeg": (1.26, 1, 1.5), "LowerLeg": (1.70, 1.6, 1.78), "Foot": (1.55, 1.6, 1.63), "Toes": (1, 1.75, 1.0)}, at=at, hips=(0, 0.015, 1.50), tips={"Toes": (1.0, 2.6, 1.0)})
    for k, v in tipsR.items():
        for s, m in SIDES:
            T[s + k] = v * [m, 1, 1]
    T["Jaw"], T["Head"] = V(0, 0.46, 2.795), V(0, 0.18, 3.19)
    up = V(0, 0, 1)
    # ---- head: long, swept back, everything drawn tight over bone
    skull = blend((ellipsoid((0, 0.255, 3.030), (0.128, 0.185, 0.150)), 0), (ellipsoid((0, 0.090, 3.045), (0.108, 0.170, 0.112)), 0.07), (ellipsoid((0, 0.350, 2.975), (0.108, 0.105, 0.105)), 0.05),
                  (cone((0, 0.335, 2.945), (0, 0.438, 2.806), 0.086, 0.036), 0.045))
    skull = blend((skull, 0), *pair(lambda s, m: (ellipsoid((0.086 * m, 0.366, 2.912), (0.034, 0.050, 0.022)), 0.026)), *pair(lambda s, m: (limb([(0.090 * m, 0.300, 2.880), (0.060 * m, 0.375, 2.815), (0.012 * m, 0.445, 2.800)], [0.018, 0.017, 0.015]), 0.022)), (limb([(0.118, 0.330, 3.045), (0.060, 0.430, 3.030), (0.0, 0.452, 3.012), (-0.060, 0.430, 3.030), (-0.118, 0.330, 3.045)], [0.016, 0.019, 0.017, 0.019, 0.016]), 0.022),
                  (limb([(0, 0.390, 3.070), (0, 0.270, 3.150), (0, 0.090, 3.130), (0, -0.030, 3.050)], [0.016, 0.022, 0.022, 0.018]), 0.050))
    for s, m in SIDES:
        skull = minus(skull, ellipsoid((0.150 * m, 0.265, 3.020), (0.036, 0.075, 0.050)), 0.035)
        skull = minus(skull, ellipsoid((0.094 * m, 0.375, 2.858), (0.030, 0.060, 0.034)), 0.028)
    eyes, eye_f = [], {}
    dims = (0.066, 0.034, 0.028)
    for s, m in SIDES:
        w = norm(V(0.68 * m, 0.73, 0.00))
        t = norm(np.cross(up, w))
        t = t if t[0] * m > 0 else -t
        a = np.radians(28)
        u = norm(np.cos(a) * t + np.sin(a) * up)
        u = norm(u - u @ w * w)
        F = np.stack([u, np.cross(w, u), w], -1)
        c = hit(skull, (0, 0.290, 2.978), w) - w * 0.0150
        J[s + "Eye"], T[s + "Eye"] = c.copy(), c + w * 0.04
        eye_f[s] = (c, F)
        eyes.append(almond(c, F, *dims))
    lids = []
    for s, m in SIDES:
        c, F = eye_f[s]
        th = np.linspace(0, 2 * np.pi, 41)
        o = c + (dims[0] * 1.07 * np.cos(th))[:, None] * F[:, 0] + (dims[1] * 1.14 * np.sin(th) * np.abs(np.sin(th)) ** 0.35)[:, None] * F[:, 1]
        o = onto(skull, o)
        lids.append((chain(o, 0.0070 + 0.0060 * np.clip(np.sin(th) * (1 if F[2, 1] > 0 else -1), 0, 1)), 0.012))
    head = blend((skull, 0), *lids)
    for s, m in SIDES:
        c, F = eye_f[s]
        head = minus(head, almond_field(c, F, dims[0] * 0.985, dims[1] * 0.985, dims[2] * 1.02), 0.004)
    # a mouth that goes too far back, lips worn away from the teeth
    mz, mw = 2.862, 0.068
    lipy = hit(skull, (0, 0.30, mz), (0, 1, 0))[1]
    ang = np.linspace(-1.00, 1.00, 21)
    arc = np.array([hit(skull, (0, 0.340, mz + 0.017 * abs(a_) ** 2), (np.sin(a_), np.cos(a_), 0)) for a_ in ang])
    cut_ = chain(arc, np.full(21, 0.0098))
    lip = [(chain(arc + [0, 0, dz] - [0, 0.002, 0], np.full(21, r_)), 0.008) for dz, r_ in ((0.0150, 0.0050), (-0.0150, 0.0052))]
    head = blend((head, 0), *lip)
    head = minus(head, cut_, 0.003)
    gums = chain(arc - norm(arc - [0, 0.33, mz]) * [1, 1, 0] * 0.0125, np.full(21, 0.0095))
    teeth = Shape(lambda P: gums(P) - 0.0016 * np.cos(np.arctan2(P[:, 0], P[:, 1] - 0.33) * 34) * smoothstep(0.02, 0.0, np.abs(gums(P))), gums.lo, gums.hi, 0.02)
    head = blend((head, 0), (teeth, 0.0005), *pair(lambda s, m: (ellipsoid(arc[-1 if m > 0 else 0] - norm(arc[-1 if m > 0 else 0] - [0, 0.33, mz]) * 0.016, (0.030, 0.036, 0.025)), 0.012)),
                 *pair(lambda s, m: (ellipsoid((0.066 * m, 0.318, 2.852), (0.026, 0.050, 0.034)), 0.010)))
    for m in (-1, 1):
        n_ = hit(skull, (0.013 * m, 0.33, 2.921), (0, 1, 0))
        head = minus(head, ellipsoid(n_, (0.0055, 0.014, 0.0155), frame([0, 1, 0], [np.cos(0.4), 0, np.sin(0.4) * m])), 0.004)
    # ---- neck and trunk
    neck = limb([(0, -0.010, 2.500), (0, 0.075, 2.640), (0, 0.170, 2.770), (0, 0.215, 2.900)], [0.125, 0.092, 0.078, 0.082])
    z0 = 1.34
    rows = [(1.36, 0.085, 0.080, 0.090), (1.42, 0.118, 0.082, 0.100), (1.50, 0.158, 0.090, 0.108), (1.58, 0.158, 0.082, 0.100), (1.68, 0.122, 0.072, 0.094), (1.80, 0.108, 0.070, 0.096), (1.92, 0.132, 0.096, 0.108), (2.05, 0.196, 0.150, 0.140),
            (2.20, 0.248, 0.186, 0.175), (2.35, 0.268, 0.186, 0.205), (2.47, 0.240, 0.150, 0.215), (2.57, 0.170, 0.105, 0.190), (2.66, 0.095, 0.070, 0.130)]
    trunk = Tube(V(0, -0.030, z0), up, (1, 0, 0), [(z - z0, a, b, c) for z, a, b, c in rows], 0.04)

    def ribs(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1] + 0.03, P[:, 2]
        ph = (z + 0.42 * y - 1.985) / 0.066
        r = (0.5 + 0.5 * np.cos(2 * np.pi * ph)) ** 1.7
        arch = 2.105 - 1.00 * x
        front = smoothstep(-0.05, 0.07, y)
        lo = arch * front + 1.930 * (1 - front)
        win = smoothstep(lo - 0.022, lo + 0.026, z) * smoothstep(2.42, 2.34, z) * smoothstep(0.022, 0.065, x)
        out = 0.0165 * win * (r - 0.35)
        out += 0.0170 * smoothstep(lo - 0.030, lo + 0.014, z) * smoothstep(2.46, 2.30, z) * front
        out -= 0.0130 * np.exp(-(x / 0.024) ** 2) * front * smoothstep(2.07, 2.13, z) * smoothstep(2.44, 2.36, z)
        out -= 0.0090 * np.exp(-(x / 0.020) ** 2) * front * smoothstep(1.60, 1.68, z) * smoothstep(2.09, 2.02, z)
        out -= 0.0060 * np.exp(-((z - 1.83) / 0.010) ** 2) * front * smoothstep(0.12, 0.05, x)
        out -= 0.0060 * np.exp(-((z - 1.955) / 0.010) ** 2) * front * smoothstep(0.12, 0.05, x)
        return out
    trunk = cr.displaced(trunk, ribs, 0.030)
    bits, plates = [], []
    UA = {s: J[s + "UpperArm"] for s, _ in SIDES}
    yoke = blend((trunk, 0), *pair(lambda s, m: [(ellipsoid(UA[s] + V(-0.015 * m, 0, -0.004), (0.108, 0.100, 0.120)), 0.070),
                                                 (limb([(0.070 * m, -0.075, 2.640), (0.200 * m, -0.070, 2.590), UA[s] + V(-0.050 * m, -0.020, 0.060)], [0.080, 0.092, 0.070]), 0.060),
                                                 (limb([(0.030 * m, 0.125, 2.285), (0.150 * m, 0.125, 2.345), UA[s] + V(-0.050 * m, 0.048, -0.030)], [0.026, 0.056, 0.048]), 0.055),
                                                 (limb([(0.170 * m, -0.150, 2.080), (0.280 * m, -0.120, 2.270), UA[s] + V(-0.035 * m, -0.050, -0.070)], [0.035, 0.062, 0.050]), 0.050),
                                                 (ellipsoid((0.285 * m, -0.070, 2.415), (0.080, 0.050, 0.090)), 0.040),
                                                 (ellipsoid((0.150 * m, -0.205, 2.380), (0.085, 0.040, 0.130), frame([0, 1, 0], [np.cos(0.3), 0, 0.3 * m])), 0.040)]))
    bits.append((yoke, 0))
    core = blend((yoke, 0), (neck, 0.060))
    for s, m in SIDES:
        q = onto(core, [(0.026 * m, 0.150, 2.470), (0.105 * m, 0.150, 2.500), (0.200 * m, 0.120, 2.520), (0.290 * m, 0.080, 2.530), (0.360 * m, 0.045, 2.535)]) - V(0, 0.005, 0.004)
        bits.append((limb(q, [0.025, 0.0195, 0.018, 0.0195, 0.024]), 0.020))
        q = onto(core, [(0.085 * m, 0.235, 2.880), (0.090 * m, 0.200, 2.740), (0.060 * m, 0.190, 2.620), (0.024 * m, 0.190, 2.505)]) + V(0.003 * m, 0.002, 0)
        bits.append((limb(q, [0.018, 0.020, 0.018, 0.015]), 0.011))
        q = onto(core, [(0.075 * m, 0.090, 2.900), (0.110 * m, 0.010, 2.760), (0.170 * m, -0.050, 2.660), (0.270 * m, -0.050, 2.640)]) - np.array([[0.004 * m, 0, 0.004], [0.004 * m, 0, 0.004], [0, 0, 0.022], [0, 0, 0.050]])
        bits.append((limb(q, [0.026, 0.034, 0.034, 0.024]), 0.030))
        q = [hit(trunk, (0, -0.03, z), (np.sin(a) * m, np.cos(a), 0)) for z, a in ((1.500, 0.75), (1.555, 1.05), (1.590, 1.45), (1.592, 1.95), (1.565, 2.45))]
        bits.append((limb(q, [0.017, 0.023, 0.024, 0.021, 0.015]), 0.030))
        bits.append((ellipsoid((0.080 * m, -0.088, 1.440), (0.070, 0.054, 0.090)), 0.045))
    bits.append((limb(onto(core, [(0, 0.300, 2.830), (0, 0.250, 2.710), (0, 0.200, 2.560)]) - V(0, 0.002, 0), [0.024, 0.026, 0.025]), 0.013))
    for i, z in enumerate(np.linspace(1.60, 2.86, 17)):  # the backbone breaks through higher up
        k = smoothstep(1.7, 2.35, z) * smoothstep(3.0, 2.75, z)
        o = V(0, np.interp(z, [1.6, 2.5, 2.86], [0.0, 0.0, 0.17]), z)
        b = hit(core, o, (0, -1, 0.10 + 0.35 * smoothstep(2.4, 2.8, z)))
        n_ = norm(V(0, -1, 0.15 + 0.5 * smoothstep(2.4, 2.8, z)))
        L = 0.026 + 0.062 * k
        plates.append((ellipsoid(b + n_ * L * 0.28 - V(0, 0, 0.25 * L), (0.013 + 0.005 * k, 0.024 + 0.014 * k, L), np.stack([V(1, 0, 0), np.cross(norm(n_ - V(0, 0, 0.55)), V(1, 0, 0)), norm(n_ - V(0, 0, 0.55))], -1)), 0.004))
    # ---- limbs
    arms, legs = {}, {}
    for s, m in SIDES:
        A, E, W = UA[s], J[s + "LowerArm"], J[s + "Hand"]
        X = CR[I[s + "LowerArm"]]
        fx, fz = X[:, 0], X[:, 2]
        e1, e2 = norm(E - A), norm(W - E)
        mid = lambda a, b, t: a * (1 - t) + b * t
        up_ = limb([A, mid(A, E, 0.35), mid(A, E, 0.75), E], [0.082, 0.064, 0.050, 0.052])
        fo = limb([E, mid(E, W, 0.25), mid(E, W, 0.65), mid(E, W, 0.92), W], [0.052, 0.064, 0.058, 0.046, 0.044])
        mus = [(limb([mid(A, E, 0.08) + V(0, 0.030, 0), mid(A, E, 0.45) + V(0, 0.036, 0), mid(A, E, 0.92) + V(0, 0.016, 0)], [0.034, 0.047, 0.018]), 0.020),
               (limb([mid(A, E, 0.06) - V(0, 0.040, 0), mid(A, E, 0.42) - V(0, 0.038, 0), mid(A, E, 0.95) - V(0, 0.026, 0)], [0.036, 0.042, 0.018]), 0.020),
               (limb([mid(A, E, -0.05) + V(0.045 * m, 0, 0.02), mid(A, E, 0.22) + V(0.040 * m, 0, 0.02), mid(A, E, 0.42) + V(0.010 * m, 0, 0)], [0.052, 0.050, 0.016]), 0.022),
               (limb([mid(A, E, 0.86) + fz * 0.030, mid(E, W, 0.22) + fz * 0.036, mid(E, W, 0.62) + fz * 0.018], [0.020, 0.038, 0.012]), 0.018),
               (limb([mid(A, E, 0.84) + fx * 0.036, mid(E, W, 0.20) + fx * 0.036, mid(E, W, 0.60) + fx * 0.024], [0.018, 0.032, 0.012]), 0.018),
               (limb([mid(A, E, 0.95) - fx * 0.030, mid(E, W, 0.22) - fx * 0.036, mid(E, W, 0.60) - fx * 0.022], [0.018, 0.030, 0.012]), 0.018)]
        elbow = [(ellipsoid(E - norm(e2 - e1) * 0.026, (0.042, 0.042, 0.050)), 0.020)]
        plates.append((limb([E - norm(e2 - e1) * 0.030, E - norm(e2 - e1) * 0.085 - e2 * 0.030], [0.030, 0.007]), 0.006))
        for i, (t, w_, l_, bow, up2) in enumerate(((0.20, 0.090, 0.115, 0.072, 0.062), (0.38, 0.118, 0.120, 0.080, 0.071), (0.56, 0.118, 0.120, 0.078, 0.069), (0.74, 0.100, 0.105, 0.070, 0.061))):  # down the outside of the forearm, each over the next
            plates.append((slab(mid(E, W, t) - fz * up2, e2, -fz + fx * 0.10 * (-1) ** i, w_, l_, 0.0105, bow, 11, i + (10 if m > 0 else 0)), 0.003))
        # hand
        Hs = CR[I[s + "Hand"]]
        ks = {f: J[s + f + "Proximal"] for f in ("Index", "Middle", "Ring")}
        k = np.mean(list(ks.values()), 0)
        L = np.linalg.norm(k - W)
        palm = blend((ellipsoid(0.46 * W + 0.54 * k, (0.082, L * 0.62, 0.036), Hs), 0), (cone(W, J[s + "ThumbMetacarpal"], 0.040, 0.038), 0.030), *[(cone(W * 0.6 + p * 0.4, p, 0.026, 0.031), 0.022) for p in ks.values()])
        fg = []
        for f, r_ in (("Index", (0.031, 0.027, 0.022)), ("Middle", (0.033, 0.028, 0.023)), ("Ring", (0.030, 0.026, 0.021)), ("Thumb", (0.036, 0.029, 0.024))):
            q = ("Metacarpal", "Proximal", "Distal") if f == "Thumb" else ("Proximal", "Intermediate", "Distal")
            p = [J[s + f + x] for x in q] + [T[s + f + "Distal"]]
            tip = p[2] + (p[3] - p[2]) * 0.55
            fg.append((blend((cone(p[0], p[1], r_[0], r_[1] * 0.92), 0), (cone(p[1], p[2], r_[1], r_[2] * 0.95), 0.006), (cone(p[2], tip, r_[2], r_[2] * 0.80), 0.006), (ellipsoid(p[1], r_[1] * 1.08), 0.008), (ellipsoid(p[2], r_[2] * 1.08), 0.008)), 0.014))
            bend = norm(p[3] - p[2])
            plates.append((limb([p[2] + (p[3] - p[2]) * 0.38, p[2] + (p[3] - p[2]) * 0.80, p[3] + Hs[:, 2] * 0.012], [r_[2] * 0.78, r_[2] * 0.52, 0.0022]), 0.002))  # claw
            if f != "Thumb":
                dn = norm(p[1] - p[0])
                back_ = norm(-Hs[:, 2] + dn * 0.2)
                k_ = {"Index": 0, "Middle": 1, "Ring": 2}[f] + (3 if m > 0 else 0)
                plates.append((slab(p[0] + back_ * 0.033 + dn * 0.014, dn, back_, 0.038, 0.048, 0.0085, 0.036, 5, 51 + k_), 0.003))
                up3 = norm(np.cross(np.cross(dn, -Hs[:, 2]), dn))
                plates.append((slab(mid(p[0], p[1], 0.76) + up3 * 0.030, dn, up3, 0.031, 0.044, 0.0075, 0.031, 7, 61 + k_), 0.003))
        plates.append((slab(0.46 * W + 0.54 * k - Hs[:, 2] * 0.040, Hs[:, 1], -Hs[:, 2], 0.080, 0.112, 0.0110, 0.110, 7, 21 + (m > 0)), 0.003))
        arms[s] = blend((up_, 0), *elbow, (fo, 0.024), *mus, (blend((palm, 0), *fg), 0.024))
        for i, (a, w_, l_, rad) in enumerate(((-4, 0.090, 0.092, 0.120), (28, 0.108, 0.092, 0.126))):  # over the shoulder and down the arm
            n_ = V(np.sin(np.radians(a)) * m, -0.06, np.cos(np.radians(a)))
            plates.append((slab(A + V(-0.020 * m, -0.004, -0.008) + norm(n_) * rad, V(np.cos(np.radians(a)) * m, 0, -np.sin(np.radians(a))), n_, w_, l_, 0.0110, 0.105, 7, 31 + i + (10 if m > 0 else 0)), 0.003))
        n_ = V(0.75 * m, -0.05, 0.66)
        for i, (t_, w_, l_, bow, up2) in enumerate(((0.13, 0.104, 0.092, 0.098, 0.090), (0.265, 0.090, 0.088, 0.084, 0.078), (0.395, 0.070, 0.080, 0.072, 0.066))):
            plates.append((slab(mid(A, E, t_) + n_ * up2, e1, n_, w_, l_, 0.0100, bow, 8, 35 + i + (10 if m > 0 else 0)), 0.003))
        # legs
        U, K, Q, B = J[s + "UpperLeg"], J[s + "LowerLeg"], J[s + "Foot"], J[s + "Toes"]
        th = limb([U, mid(U, K, 0.32), mid(U, K, 0.76), K], [0.096, 0.082, 0.060, 0.056])
        sh = limb([K, mid(K, Q, 0.26) + V(0, -0.012, 0), mid(K, Q, 0.66) + V(0, -0.002, 0), Q], [0.054, 0.052, 0.040, 0.034])
        calf = [(limb([K + V(o * 0.7 * m, -0.026, 0.020), mid(K, Q, t_) + V(o * m, -0.044, 0), mid(K, Q, 0.62) + V(o * 0.4 * m, -0.028, 0)], [0.016, 0.036, 0.012]), 0.014) for o, t_ in ((0.025, 0.24), (-0.023, 0.28))]
        knee = ellipsoid(K + V(0, 0.038, 0.008), (0.047, 0.036, 0.058))
        plates.append((plate(K + V(0, 0.062, 0.010), (0, 0.10, -1), (0, 1, 0), 0.042, 0.062, 0.022, 6, 0.2), 0.006))
        tib = limb([K + V(0, 0.046, -0.060), mid(K, Q, 0.5) + V(0, 0.034, 0), mid(K, Q, 0.85) + V(0, 0.024, 0)], [0.018, 0.0125, 0.010])
        quad = [(limb([mid(U, K, 0.08) + V(o * m, 0.052, 0), mid(U, K, 0.52) + V(o * 0.95 * m, 0.056, 0), K + V(o * 0.45 * m, 0.036, 0.062)], [0.030, 0.0385, 0.012]), 0.013) for o in (0.040, -0.034)]
        quad.append((limb([mid(U, K, 0.10) + V(0.075 * m, 0.004, 0), mid(U, K, 0.50) + V(0.062 * m, 0.010, 0), K + V(0.044 * m, 0.012, 0.040)], [0.026, 0.0340, 0.011]), 0.013))
        ham = [(limb([mid(U, K, 0.20) + V(o * m, -0.052, 0), mid(U, K, 0.60) + V(o * m, -0.044, 0), K + V(o * 1.25 * m, -0.030, -0.024)], [0.032, 0.0325, 0.012]), 0.013) for o in (0.028, -0.026)]
        ank = pair(lambda q, n_: (ellipsoid(Q + V(0.029 * n_, -0.004, 0.008), 0.020), 0.016))
        fr = CR[I[s + "Toes"]]
        foot = [(limb([mid(K, Q, 0.66) + V(0, -0.028, 0), Q + V(0, -0.036, 0.010), Q + V(0, -0.052, -0.026)], [0.016, 0.0185, 0.028]), 0.020), (ellipsoid(Q + V(0, -0.036, -0.036), (0.036, 0.058, 0.038)), 0.036),
                (limb([Q + V(0, 0.008, -0.012), mid(Q, B, 0.5) + V(0, 0, 0.008), B + V(0, 0, 0.004)], [0.044, 0.040, 0.032]), 0.026), (ellipsoid(B + V(0, 0, 0.0), (0.064, 0.066, 0.028), fr), 0.026)]
        for o, r_, L in ((0.043, 0.0225, 0.120), (0.0, 0.0215, 0.140), (-0.042, 0.0200, 0.112)):
            a = B + (fr @ V(o * m, 0.010, 0)) * [1, 1, 0] + V(0, 0, -0.004)
            d = norm(fr[:, 1] * [1, 1, 0] + 0.16 * np.sign(o) * m * V(1, 0, 0) * (1 if o else 0))
            foot.append((blend((cone(a, a + d * L * 0.55 + V(0, 0, 0.010), r_, r_ * 0.92), 0), (cone(a + d * L * 0.55 + V(0, 0, 0.010), a + d * L * 0.92, r_ * 1.02, r_ * 0.72), 0.008)), 0.014))
            plates.append((limb([a + d * L * 0.78 + V(0, 0, 0.004), a + d * L * 1.12, a + d * L * 1.34 - V(0, 0, 0.012)], [r_ * 0.62, r_ * 0.44, 0.003]), 0.002))
        leg = blend((th, 0), *quad, *ham, (knee, 0.024), (sh, 0.024), *calf, (tib, 0.014), *ank, *foot)
        zs = B[2] - 0.027
        legs[s] = Shape(lambda P, leg=leg, zs=zs: np.where(P[:, 2] < zs + 0.06, smax(leg(P), zs - P[:, 2], 0.008), leg(P)), leg.lo, leg.hi, 0.05)
    body = blend(bits[0], (neck, 0.060), *bits[1:], *[(legs[s], 0.040) for s, _ in SIDES], *[(arms[s], 0.050) for s, _ in SIDES])
    full = blend((body, 0), (head, 0.040))
    horn = blend(*[(a, 0.0012) for a, _ in plates])
    gn = lambda P: 0.0045 * nz.fbm(P, 11, 3, 0.55, 15) + 0.0030 * nz.ridged(P * [1, 1, 1], 26, 2, 0.5, 16)
    bone = Shape(lambda P: horn(P) - gn(P), horn.lo, horn.hi, 0.05)
    rough = lambda P: 0.0022 * nz.fbm(P, 12, 3, 0.55, 5) + 0.0034 * nz.fbm(P, 4.5, 2, 0.5, 6)
    flesh = Shape(lambda P: full(P) - rough(P) * smoothstep(0.03, 0.10, np.min([np.linalg.norm(P - eye_f[s][0], axis=1) for s, _ in SIDES], 0)), full.lo, full.hi, full.m)
    skin = blend((flesh, 0), (bone, 0.0045))
    t = time.time()
    p = meshed(skin, h)
    print("skin %d faces in %.0fs, z %.3f..%.3f" % (len(p.lt), time.time() - t, p.co[:, 2].min(), p.co[:, 2].max()))
    co = p.co
    jaw = (co[:, 2] < mz - 0.28 * (lipy - co[:, 1])) & (co[:, 1] > 0.255) & (co[:, 2] > 2.74) & (co[:, 2] > 2.795 - 0.55 * (co[:, 1] - 0.30))
    top = co[:, 2] > 2.885
    R = {"Hips": 0.16, "Spine": 0.13, "Chest": 0.15, "UpperChest": 0.20, "Neck": 0.080, "Head": 0.13, "Jaw": 0.05, "Shoulder": 0.075, "UpperArm": 0.074, "LowerArm": 0.066, "Hand": 0.060,
         "UpperLeg": 0.105, "LowerLeg": 0.068, "Foot": 0.052, "Toes": 0.046, **{f + k: 0.029 for f in ("Thumb", "Index", "Middle", "Ring") for k in ("Metacarpal", "Proximal", "Intermediate", "Distal")},
         **{"Little" + k: 0.0001 for k in ("Proximal", "Intermediate", "Distal")}}

    def split(P, lab):
        lab = np.where(lab == I["Jaw"], I["Head"], lab)
        return np.where(jaw, I["Jaw"], lab)
    cr.grow(p, J, T, 0.045, R, fixed={"Head": top & ~jaw}, split=split, small=0.4)
    eye = Part("eyes", np.concatenate([e.co for e in eyes]), np.concatenate([e.lt for e in eyes]), np.concatenate([eyes[0].lv, eyes[1].lv + len(eyes[0].co)]), None, np.zeros((2 * len(eyes[0].co), cr.NB)))
    cr.rigid(eye, "Head")
    d = np.min([almond_field(eye_f[s][0], eye_f[s][1], *dims)(co) for s, _ in SIDES], 0)
    p.extra["lid"] = smoothstep(0.034, 0.0, d)
    p.extra["mouth"] = smoothstep(0.022, 0.004, cut_(co))
    p.extra["bone"] = smoothstep(0.0065, 0.0005, bone(co))
    p.mat = {"color": (0.5, 0.5, 0.5)}
    eye.mat = {"color": (0.02, 0.02, 0.02)}
    return dict(J=J, T=T, parts={"skin": p, "eyes": eye}, eyes=eye_f, dims=dims, mouth=(lipy, mz, mw), arc=arc)


CROP = None  # (lo, hi, views): only this box is built and looked at


def meshed(skin, h):
    if CROP is None:
        return sdf.mesh(skin, h=h, name="skin")
    lo, hi, views = CROP
    p = sdf.mesh(skin, np.array(lo), np.array(hi), h=h, name="skin")
    ims = []
    for a, at, dist, z, fov in views:
        r = np.radians(a)
        eye = (at[0] + np.sin(r) * dist, at[1] + np.cos(r) * dist, z)
        ims.append(soft.render(p.co, p.lv[p.tris()], p.vnormals(), np.full((len(p.co), 3), 0.33), eye=eye, at=at, fov=fov, size=(640, 560), ss=2))
    soft.sheet(ims, 3).save(WORK / "crop.png")
    print("crop", len(p.lt), "faces")
    raise SystemExit


def look(d, path, views=None, cols=5, size=(420, 620)):
    ps = list(d["parts"].values())
    co = np.concatenate([p.co for p in ps])
    o = np.cumsum([0] + [len(p.co) for p in ps])
    tri = np.concatenate([p.lv[p.tris()] + o[i] for i, p in enumerate(ps)])
    no = np.concatenate([p.vnormals() for p in ps])
    col = np.concatenate([np.broadcast_to(np.array(p.mat.get("color", (0.4, 0.4, 0.4))) * (0.62 if p.name == "skin" else 1), p.co.shape) for p in ps])
    H = co[:, 2].max()
    hd = d["J"]["Head"]
    ims, lab = [], []
    hz = 0.5 * (hd[2] + H)
    for nm, a, at, dist, z, fov in views or (("front", 0, (0, 0, H * 0.5), 2.6 * H, H * 0.55, 24), ("three-quarter", 35, (0, 0, H * 0.5), 2.6 * H, H * 0.6, 24), ("side", 90, (0, 0, H * 0.5), 2.6 * H, H * 0.55, 24), ("back", 180, (0, 0, H * 0.5), 2.6 * H, H * 0.6, 24),
                                             ("chest", 25, (0, 0.03, hd[2] * 0.83), 1.4 * H, hd[2] * 0.85, 20), ("face", 0, (0, 0.05, hz), 0.95 * H, hz, 17), ("face3", 40, (0, 0.05, hz), 0.95 * H, hz + 0.05, 17), ("profile", 90, (0, 0.03, hz), 0.95 * H, hz, 17),
                                             ("hand", 20, tuple(d["J"]["RightMiddleProximal"]), 0.75 * H, d["J"]["RightHand"][2] + 0.25, 17), ("foot", 30, tuple(d["J"]["RightToes"]), 0.75 * H, 0.35, 17)):
        r = np.radians(a)
        eye = (at[0] + np.sin(r) * dist, at[1] + np.cos(r) * dist, z)
        ims.append(soft.render(co, tri, no, col, eye=eye, at=at, fov=fov, size=size, ss=2))
        lab.append(nm)
    s = soft.sheet(ims, cols, lab)
    s.save(path)
    print("look", path, s.size)


GRID = {"tall_one": 4.0}      # mm, what the finished ones were cut out of; all others 3

if __name__ == "__main__":
    a = sys.argv[1:]
    h = None
    if "--h" in a:
        i = a.index("--h")
        h = float(a[i + 1]) / 1000
        del a[i:i + 2]
    if "--crop" in a:  # --crop x0,y0,z0,x1,y1,z1 angle:x,y,z:dist:height:fov ...
        i = a.index("--crop")
        b = [float(x) for x in a[i + 1].split(",")]
        vs = [x.split(":") for x in a[i + 2:]]
        CROP = (b[:3], b[3:], [(float(v[0]), [float(x) for x in v[1].split(",")], float(v[2]), float(v[3]), float(v[4])) for v in vs])
        del a[i:]
    lk = "--look" in a
    a = [x for x in a if not x.startswith("--")]
    for i in a:
        t = time.time()
        d = globals()[i](h or GRID.get(i, 3.0) / 1000)
        pickle.dump(d, open(WORK / ("sculpt_%s.pkl" % i), "wb"), protocol=4)
        print(i, "sculpted in %.0fs" % (time.time() - t))
        if lk:
            look(d, WORK / ("sculpt_%s.png" % i))
