"""Sculpts of everything on more than two legs (venv): python beast_sculpt.py skitterer [--h 3.0] [--look] [--crop ...] -> .cache/work/sculpt_<id>.pkl"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import beast, creature as cr, noise as nz, sdf, soft
from lib.creature import V, hit, limb, onto
from lib.part import Part
from lib.sdf import Shape, Tube, blend, box, chain, cone, ellipsoid, minus, offset, smax, smin
import alien_sculpt as al
from alien_sculpt import almond, almond_field, plate, slab

mid = lambda a, b, t: np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
UP = V(0, 0, 1)


def pair(make):
    out = []
    for s, m in (("Left", -1), ("Right", 1)):
        r = make(s, m)
        out += r if isinstance(r, list) else [r]
    return out


def lens(name, eyes, dims, rig, bone, rings=5, n=14):
    """Eyeballs as one part. eyes: {side: (centre, frame)}."""
    es = [almond(c, F, *dims, rings=rings, n=n) for c, F in eyes.values()]
    k = np.cumsum([0] + [len(e.co) for e in es])
    p = Part(name, np.concatenate([e.co for e in es]), np.concatenate([e.lt for e in es]), np.concatenate([e.lv + k[i] for i, e in enumerate(es)]), None, np.zeros((k[-1], len(rig))))
    p.mat = {"color": (0.02, 0.02, 0.02)}
    return beast.hang_on(p, rig, bone)


# ================================================================ skitterer
def rig_skitterer():
    A = lambda *a: V(*a)
    b = [("Hips", None, A(0, -0.200, 0.500), A(0, -0.310, 0.500), 0.085), ("Spine", "Hips", A(0, -0.120, 0.505), A(0, 0.060, 0.515), 0.075), ("Chest", "Spine", A(0, 0.060, 0.515), A(0, 0.330, 0.520), 0.125),
         ("Neck", "Chest", A(0, 0.340, 0.530), A(0, 0.450, 0.565), 0.066), ("Head", "Neck", A(0, 0.460, 0.575), A(0, 0.820, 0.545), 0.100)]
    b += beast.both([("RightJaw", "Head", A(0.078, 0.520, 0.526), A(0.016, 0.812, 0.480), 0.030)])
    b += [("Tail1", "Hips", A(0, -0.320, 0.505), A(0, -0.520, 0.525), 0.040), ("Tail2", "Tail1", A(0, -0.520, 0.525), A(0, -0.710, 0.580), 0.026), ("Tail3", "Tail2", A(0, -0.710, 0.580), A(0, -0.900, 0.690), 0.018)]
    b += beast.both([("RightUpperArm", "Chest", A(0.105, 0.245, 0.500), A(0.345, 0.390, 0.765), 0.052), ("RightLowerArm", "RightUpperArm", A(0.345, 0.390, 0.765), A(0.455, 0.560, 0.255), 0.040), ("RightHand", "RightLowerArm", A(0.455, 0.560, 0.255), A(0.485, 0.655, 0.012), 0.036)])
    b += beast.both([("RightMidUpper", "Spine", A(0.090, 0.035, 0.485), A(0.375, 0.030, 0.760), 0.044), ("RightMidLower", "RightMidUpper", A(0.375, 0.030, 0.760), A(0.545, 0.040, 0.250), 0.034), ("RightMidTip", "RightMidLower", A(0.545, 0.040, 0.250), A(0.600, 0.075, 0.010), 0.030)])
    b += beast.both([("RightUpperLeg", "Hips", A(0.080, -0.215, 0.500), A(0.310, -0.215, 0.825), 0.066), ("RightLowerLeg", "RightUpperLeg", A(0.310, -0.215, 0.825), A(0.400, -0.560, 0.330), 0.042), ("RightFoot", "RightLowerLeg", A(0.400, -0.560, 0.330), A(0.435, -0.445, 0.010), 0.034)])
    b.append(("Lead", "Chest", A(0, 0.392, 0.468), A(0, 0.392, 0.200), 0.001))
    return beast.Rig(b)


def skitterer(h):
    sdf.EXACT = 0.06
    R = rig_skitterer()
    j, t = R.j, R.t
    # ---- trunk: a greyhound that was never told about skin
    y0 = -0.350
    rows = [(-0.350, 0.032, 0.030, 0.034, 0.000), (-0.290, 0.070, 0.055, 0.062, 0.000), (-0.205, 0.082, 0.064, 0.074, 0.004), (-0.110, 0.060, 0.050, 0.064, 0.012), (-0.030, 0.068, 0.062, 0.066, 0.014), (0.060, 0.098, 0.112, 0.078, 0.012),
            (0.160, 0.122, 0.158, 0.090, 0.010), (0.245, 0.122, 0.152, 0.094, 0.010), (0.320, 0.094, 0.106, 0.086, 0.016), (0.390, 0.058, 0.062, 0.062, 0.030)]
    trunk = Tube(V(0, y0, 0.500), (0, 1, 0), (1, 0, 0), [(y - y0, a, b, c, 0.0, -o, 2.15) for y, a, b, c, o in rows], 0.02)

    def ribs(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2] - 0.51
        ph = (y + 0.42 * z - 0.02) / 0.0445
        r = (0.5 + 0.5 * np.cos(2 * np.pi * ph)) ** 1.6
        win = smoothstep(-0.045, 0.030, y + 0.30 * z) * smoothstep(0.335, 0.285, y + 0.2 * z) * smoothstep(0.075, 0.035, z) * smoothstep(0.012, 0.040, x)
        out = 0.0125 * win * (r - 0.40)
        out += 0.0080 * np.exp(-(x / 0.012) ** 2) * smoothstep(-0.02, -0.09, z) * smoothstep(0.05, 0.12, y)  # breastbone
        out -= 0.0110 * smoothstep(-0.040, -0.005, y + 0.10 * z) * smoothstep(0.045, 0.010, y + 0.30 * z) * smoothstep(0.05, 0.0, z)  # hollow behind the ribs
        return out
    trunk = cr.displaced(trunk, ribs, 0.024)
    neck = limb([(0, 0.320, 0.520), (0, 0.400, 0.545), (0, 0.480, 0.580)], [0.070, 0.058, 0.056])
    body = [(trunk, 0), (neck, 0.030)]
    plates = []
    # tendons of the neck
    body += [(x, 0.014) for x in pair(lambda s, m: limb([(0.062 * m, 0.505, 0.590), (0.060 * m, 0.420, 0.572), (0.064 * m, 0.330, 0.592), (0.072 * m, 0.250, 0.602)], [0.015, 0.018, 0.020, 0.018]))]
    body += [(x, 0.010) for x in pair(lambda s, m: limb([(0.044 * m, 0.520, 0.535), (0.044 * m, 0.420, 0.497), (0.032 * m, 0.320, 0.420)], [0.014, 0.0155, 0.014]))]
    # ---- head: the skull of the grey, stretched over something with a bite
    ridge = limb([(0, 0.700, 0.604), (0, 0.610, 0.668), (0, 0.490, 0.703), (0, 0.350, 0.688)], [0.007, 0.010, 0.012, 0.009])
    skull = blend((ellipsoid((0, 0.500, 0.620), (0.090, 0.170, 0.080)), 0), (ellipsoid((0, 0.395, 0.632), (0.064, 0.110, 0.054)), 0.050), (ellipsoid((0, 0.622, 0.582), (0.076, 0.085, 0.056)), 0.045),
                  (cone((0, 0.660, 0.562), (0, 0.812, 0.528), 0.047, 0.023), 0.034),
                  *[(x, 0.020) for x in pair(lambda s, m: ellipsoid((0.040 * m, 0.690, 0.546), (0.034, 0.105, 0.030), frame([-0.30 * m, 1, -0.22], [1, 0, 0])))],
                  *[(x, 0.013) for x in pair(lambda s, m: limb([(0.080 * m, 0.505, 0.566), (0.094 * m, 0.580, 0.554), (0.076 * m, 0.670, 0.533), (0.038 * m, 0.770, 0.514), (0.012 * m, 0.824, 0.509)], [0.012, 0.0155, 0.0130, 0.0115, 0.0100]))],
                  *[(x, 0.018) for x in pair(lambda s, m: limb([(0.074 * m, 0.545, 0.640), (0.080 * m, 0.625, 0.633), (0.050 * m, 0.708, 0.600), (0.022 * m, 0.765, 0.567)], [0.006, 0.0150, 0.0130, 0.0085]))],
                  *[(x, 0.009) for x in pair(lambda s, m: limb([(0.013 * m, 0.690, 0.602), (0.015 * m, 0.760, 0.571), (0.012 * m, 0.818, 0.545)], [0.0060, 0.0065, 0.0060]))], (ridge, 0.032))
    for s, m in (("L", -1), ("R", 1)):
        skull = minus(skull, ellipsoid((0.116 * m, 0.505, 0.592), (0.030, 0.058, 0.032)), 0.026)     # temples
        skull = minus(skull, ellipsoid((0.058 * m, 0.742, 0.552), (0.013, 0.046, 0.0125)), 0.012)     # beside the snout
    eyes, dims = {}, (0.053, 0.0235, 0.0185)
    for s, m in (("Left", -1), ("Right", 1)):
        w = norm(V(0.80 * m, 0.60, 0.16))
        a = norm(V(-0.46 * m, 0.76, -0.50))
        u = norm(a - a @ w * w)
        F = np.stack([u, np.cross(w, u), w], -1)
        c = hit(skull, (0, 0.606, 0.590), w) - w * 0.0085
        eyes[s] = (c, F)
        skull = minus(skull, ellipsoid(c + w * 0.017, (dims[0] * 1.10, dims[1] * 1.30, 0.018), F), 0.010)
    lids = []
    for c, F in eyes.values():
        th = np.linspace(0, 2 * np.pi, 33)
        o = c + (dims[0] * 1.06 * np.cos(th))[:, None] * F[:, 0] + (dims[1] * 1.12 * np.sin(th) * np.abs(np.sin(th)) ** 0.35)[:, None] * F[:, 1]
        lids.append((chain(onto(skull, o), 0.0036 + 0.0030 * np.clip(np.sin(th) * np.sign(F[2, 1]), 0, 1)), 0.007))
    head = blend((skull, 0), *lids)
    for c, F in eyes.values():
        head = minus(head, almond_field(c, F, dims[0] * 0.985, dims[1] * 0.985, dims[2] * 1.02), 0.003)
    for m in (-1, 1):
        head = minus(head, ellipsoid((0.0115 * m, 0.829, 0.530), (0.0036, 0.013, 0.0100), frame([0, 1, 0], [0.9, 0, 0.5 * m])), 0.003)
    # the roof of the mouth is hollow, the lower jaw is two halves that open like a door
    roof = limb([(0, 0.500, 0.521), (0, 0.600, 0.512), (0, 0.710, 0.503), (0, 0.822, 0.496)], [0.040, 0.050, 0.033, 0.012])
    head = minus(head, roof, 0.005)
    jaws, jl = [], {}
    for s, m in (("Left", -1), ("Right", 1)):
        jl[s] = np.array([(0.084 * m, 0.508, 0.534), (0.086 * m, 0.580, 0.497), (0.058 * m, 0.692, 0.473), (0.016 * m, 0.812, 0.480)])
        jw = blend((limb(jl[s], [0.0130, 0.0150, 0.0110, 0.0078]), 0), (ellipsoid((0.085 * m, 0.535, 0.515), (0.012, 0.036, 0.030)), 0.012),
                   (limb([(0.083 * m, 0.548, 0.492), (0.080 * m, 0.600, 0.472), (0.055 * m, 0.692, 0.456), (0.014 * m, 0.802, 0.467)], [0.0120, 0.0110, 0.0085, 0.0056]), 0.007),
                   (limb([(0.092 * m, 0.566, 0.548), (0.093 * m, 0.556, 0.522), (0.088 * m, 0.548, 0.492)], [0.0130, 0.0150, 0.0100]), 0.012))   # what closes it
        soc = jl[s]
        bumps = blend(*[(ellipsoid(mid(mid(soc[1], soc[2], min(q * 2, 1)), soc[3], max(q * 2 - 1, 0)) + V(0.003 * m, 0, 0.006), (0.0058, 0.0062, 0.0085)), 0.002) for q in np.linspace(0.04, 0.96, 9)])
        jaws.append(blend((jw, 0), (bumps, 0.004)))
    gullet = blend((ellipsoid((0, 0.535, 0.502), (0.060, 0.072, 0.026)), 0), (ellipsoid((0, 0.630, 0.490), (0.036, 0.080, 0.0125)), 0.024), (ellipsoid((0, 0.455, 0.506), (0.046, 0.055, 0.032)), 0.030))   # floor of the mouth: skin between the jaws
    # ---- limbs
    legs = []
    spec = [("Arm", "UpperArm", "LowerArm", "Hand", (0.050, 0.041, 0.027, 0.027), (0.029, 0.033, 0.019, 0.017), 1.0), ("Mid", "MidUpper", "MidLower", "MidTip", (0.042, 0.034, 0.022, 0.022), (0.024, 0.027, 0.016, 0.014), 0.86), ("Leg", "UpperLeg", "LowerLeg", "Foot", (0.060, 0.056, 0.034, 0.030), (0.032, 0.037, 0.020, 0.018), 1.05)]
    for s, m in (("Left", -1), ("Right", 1)):
        for nm, u_, l_, f_, ru, rl, k in spec:
            A, E, W, P_ = j(s + u_), j(s + l_), j(s + f_), t(s + f_)
            e1, e2, e3 = norm(E - A), norm(W - E), norm(P_ - W)
            n_ = norm(np.cross(e1, e2))      # across the leg
            o1 = norm(np.cross(n_, e1)) * np.sign(np.cross(n_, e1) @ (A - W + V(0, 0, 0)) + 1e-9)   # outer side of the bend
            o1 = o1 if o1[2] > 0 else -o1
            o2 = norm(np.cross(n_, e2))
            o2 = o2 if o2 @ o1 > 0 else -o2
            up_ = limb([A - e1 * 0.030, mid(A, E, 0.28) + o1 * 0.004, mid(A, E, 0.74), E], ru)
            fo = limb([E, mid(E, W, 0.24) - o2 * 0.003, mid(E, W, 0.55) + o2 * 0.007 * k, mid(E, W, 0.82) + o2 * 0.004 * k, W], [rl[0], rl[1], rl[2] * 1.12, rl[2] * 0.92, rl[3]])
            ms = [(limb([mid(A, E, -0.05) + o1 * 0.020 * k, mid(A, E, 0.34) + o1 * 0.026 * k, mid(A, E, 0.88) + o1 * 0.010 * k], [0.022 * k, 0.030 * k, 0.011 * k]), 0.012),
                  (limb([mid(A, E, 0.0) - o1 * 0.024 * k + n_ * 0.010 * k, mid(A, E, 0.36) - o1 * 0.024 * k + n_ * 0.012 * k, mid(A, E, 0.90) - o1 * 0.010 * k], [0.022 * k, 0.027 * k, 0.010 * k]), 0.012),
                  (limb([mid(A, E, 0.0) - o1 * 0.018 * k - n_ * 0.016 * k, mid(A, E, 0.40) - o1 * 0.020 * k - n_ * 0.014 * k, mid(A, E, 0.90) - o1 * 0.010 * k], [0.020 * k, 0.025 * k, 0.010 * k]), 0.012),
                  (limb([mid(E, W, 0.02) - o2 * 0.012 * k, mid(E, W, 0.24) - o2 * 0.020 * k, mid(E, W, 0.60) - o2 * 0.011 * k, mid(E, W, 0.96) - o2 * 0.010 * k], [0.014 * k, 0.022 * k, 0.009 * k, 0.007 * k]), 0.010),
                  (limb([mid(E, W, 0.05) + n_ * 0.013 * k, mid(E, W, 0.26) + n_ * 0.013 * k, mid(E, W, 0.66) + n_ * 0.007 * k], [0.013 * k, 0.016 * k, 0.007 * k]), 0.009),
                  *[(limb([mid(E, W, 0.42) - o2 * 0.013 * k + n_ * q * k, mid(E, W, 0.70) - o2 * 0.0165 * k + n_ * q * 0.8 * k, mid(E, W, 0.97) - o2 * 0.015 * k + n_ * q * 0.9 * k], [0.0060 * k, 0.0046 * k, 0.0052 * k]), 0.0035) for q in (0.009, -0.009)],
                  (limb([mid(E, W, 0.10) + o2 * 0.022 * k, mid(E, W, 0.50) + o2 * 0.020 * k, mid(E, W, 0.92) + o2 * 0.015 * k], [0.0055 * k, 0.0050 * k, 0.0050 * k]), 0.005)]
            knee = [(ellipsoid(E + o1 * 0.006, (0.028 * k, 0.031 * k, 0.028 * k)), 0.010), *[(ellipsoid(E + n_ * 0.019 * k * q - o1 * 0.004, 0.0175 * k), 0.008) for q in (-1, 1)], (ellipsoid(W, 0.0215 * k), 0.008), *[(ellipsoid(W + n_ * 0.013 * k * q, 0.0135 * k), 0.006) for q in (-1, 1)]]
            plates.append((limb([E - e1 * 0.010 + o1 * 0.012, E + norm(o1 + o2 * 0.5) * 0.040 * k, E + norm(o1 * 0.7 - e2 * 0.9 + o2 * 0.4) * 0.085 * k], [0.021 * k, 0.015 * k, 0.003]), 0.006))   # spur on the knee
            for i, (a_, w_, l__) in enumerate(((0.30, 0.046, 0.058), (0.55, 0.043, 0.056), (0.78, 0.036, 0.048))):
                r_ = np.interp(a_, [0, 0.28, 0.74, 1], ru) + 0.013 * k
                plates.append((slab(mid(A, E, a_) + o1 * r_, e1, o1 + n_ * 0.10 * (-1) ** i, w_ * k, l__ * k, 0.0062, 0.050 * k, 8, 5 * i + (17 if m > 0 else 0) + len(nm)), 0.0025))
            # foot: long bones, two toes that end in hooks and a spur behind
            fw = norm(np.array([e3[0], e3[1], 0]) + (V(0, 0.9, 0) if nm != "Mid" else V(0.55 * m, 0.55, 0)))
            sd = np.cross(fw, UP)
            B = W + (P_ - W) * 0.70
            ft = [(limb([W, mid(W, B, 0.5), B], [0.0185 * k, 0.0160 * k, 0.0185 * k]), 0.010), (limb([W - e3 * 0.01 - fw * 0.012, mid(W, B, 0.6) - fw * 0.013 * k, B - fw * 0.008], [0.009 * k, 0.007 * k, 0.008 * k]), 0.008)]
            for o_, L in ((-1, 1.0), (1, 0.88)):
                d_ = norm(fw + sd * 0.42 * o_)
                a0, a1 = B + sd * 0.009 * o_ * k, B + d_ * 0.050 * L * k + V(0, 0, -0.028)
                g0 = a1 + d_ * 0.012
                ft.append((blend((cone(a0, a1, 0.0145 * k, 0.0115 * k), 0), (ellipsoid(a1, 0.0125 * k), 0.004)), 0.008))
                plates.append((limb([a1 + d_ * 0.002, g0 + d_ * 0.022 * k + V(0, 0, 0.002), [*(g0 + d_ * 0.052 * L * k)[:2], 0.003]], [0.0108 * k, 0.0085 * k, 0.0014]), 0.0015))
            plates.append((limb([B - fw * 0.008 + V(0, 0, 0.004), B - fw * 0.036 * k - V(0, 0, 0.020), [*(B - fw * 0.050 * k)[:2], 0.012]], [0.0105 * k, 0.0075 * k, 0.0014]), 0.003))
            legs.append((blend((up_, 0), (fo, 0.012), *ms, *knee, *ft), 0.026))
        # shoulder blade and hip bone stand up beside the spine
        body.append((ellipsoid((0.062 * m, 0.205, 0.588), (0.026, 0.080, 0.040), frame([0.25 * m, 1, 0.12], [1, 0, 0])), 0.024))
        body.append((ellipsoid((0.050 * m, -0.215, 0.566), (0.026, 0.060, 0.030), frame([0.3 * m, 1, -0.1], [1, 0, 0])), 0.024))
    # ---- tail
    tp = [(0, -0.300, 0.505), (0, -0.420, 0.512), (0, -0.520, 0.525), (0, -0.620, 0.549), (0, -0.710, 0.580), (0, -0.810, 0.630), (0, -0.880, 0.676)]
    body.append((limb(tp, [0.048, 0.036, 0.029, 0.023, 0.018, 0.014, 0.011]), 0.030))
    sp = np.array([(0, 0.360, 0.605), (0, 0.250, 0.612), (0, 0.100, 0.606), (0, -0.050, 0.592), (0, -0.200, 0.582), (0, -0.300, 0.560), (0, -0.420, 0.545), (0, -0.520, 0.552), (0, -0.620, 0.570), (0, -0.710, 0.597), (0, -0.810, 0.643), (0, -0.880, 0.686)])
    from scipy.interpolate import CubicSpline
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))]
    cs = CubicSpline(L, sp)
    core = blend(*body)
    for q in np.linspace(0.02, L[-1] - 0.02, 27):   # the backbone comes through the skin
        c, d = cs(q), norm(cs(q, 1))
        if 0.066 < c[1] < 0.215:      # sanded down for the harness
            continue
        n_ = norm(np.cross(d, V(1, 0, 0)))
        n_ = n_ if n_[2] > 0 else -n_
        k = np.interp(q, [0, 0.25, 0.40, 0.62, 0.90, L[-1]], [0.7, 0.62, 0.80, 1.05, 0.72, 0.40])
        b = hit(core, c - n_ * 0.05, n_, 0.12)
        g = norm(n_ + d * 0.75)      # leans back
        plates.append((ellipsoid(b + g * 0.010 * k - n_ * 0.004, (0.0075 * k + 0.002, 0.016 * k, 0.036 * k), np.stack([V(1, 0, 0), np.cross(g, V(1, 0, 0)), g], -1)), 0.004))
    e = norm(V(0, -0.80, 0.55))
    plates.append((blend((limb([(0, -0.872, 0.670), (0, -0.905, 0.692), (0, -0.955, 0.742)], [0.013, 0.012, 0.0016]), 0), (limb([(0, -0.880, 0.676), (0.030, -0.905, 0.700), (0.052, -0.925, 0.735)], [0.010, 0.008, 0.0014]), 0.004), (limb([(0, -0.880, 0.676), (-0.030, -0.905, 0.700), (-0.052, -0.925, 0.735)], [0.010, 0.008, 0.0014]), 0.004)), 0.003))
    # ---- all together
    full = blend(*body, (head, 0.022), *legs)
    rough = lambda P: 0.0015 * nz.fbm(P, 14, 3, 0.55, 5) + 0.0016 * nz.fbm(P, 6, 2, 0.5, 6)
    ec = [c for c, _ in eyes.values()]
    flesh = Shape(lambda P: full(P) - rough(P) * smoothstep(0.02, 0.06, np.min([np.linalg.norm(P - c, axis=1) for c in ec], 0)), full.lo, full.hi, full.m)
    horn = blend(*[(a, 0.0012) for a, _ in plates])
    bone = Shape(lambda P: horn(P) - 0.0020 * nz.fbm(P, 24, 3, 0.55, 15) - 0.0010 * nz.ridged(P, 60, 2, 0.5, 16), horn.lo, horn.hi, 0.05)
    joined = blend(*[(q, 0) for q in jaws])
    lips = blend(*[(q, 0) for q in pair(lambda s, m: ellipsoid((0.085 * m, 0.562, 0.522), (0.0065, 0.034, 0.024)))])
    both_ = Shape(lambda P: smin(smin(flesh(P), joined(P), 0.0030 + 0.013 * smoothstep(0.600, 0.545, P[:, 1])), lips(P), 0.018), np.minimum(flesh.lo, joined.lo), np.maximum(flesh.hi, joined.hi), 0.05)
    skin = blend((both_, 0), (gullet, 0.012), (bone, 0.0035))
    p = al.meshed(skin, h)
    co = p.co
    print("skin %d faces, z %.3f..%.3f, y %.3f..%.3f, x %.3f" % (len(p.lt), co[:, 2].min(), co[:, 2].max(), co[:, 1].min(), co[:, 1].max(), np.abs(co[:, 0]).max()))
    jd = [jaws[k](co) for k in (0, 1)]

    def split(P, lab):
        jl, jr = R.i["LeftJaw"], R.i["RightJaw"]
        lab = np.where(np.isin(lab, (jl, jr)), R.i["Head"], lab)
        for k, i in ((0, jl), (1, jr)):
            lab = np.where((jd[k] < 0.0025) & (P[:, 1] > 0.515) & (P[:, 2] < 0.545 - 0.26 * (P[:, 1] - 0.515)), i, lab)
        return lab
    beast.grow(p, R, 0.030, only=[n for n in R.names if n != "Lead"], split=split, small={"*": 1.0, "LeftJaw": 0.3, "RightJaw": 0.3})
    p.extra["bone"] = smoothstep(0.0045, 0.0003, bone(co))
    p.extra["lid"] = smoothstep(0.022, 0.0, np.min([almond_field(c, F, *dims)(co) for c, F in eyes.values()], 0))
    p.extra["jaw"] = smoothstep(0.006, 0.001, np.minimum(*jd))
    p.extra["maw"] = np.clip(smoothstep(0.010, 0.001, gullet(co)) + smoothstep(0.005, 0.0005, np.abs(roof(co))), 0, 1)
    p.mat = {"color": (0.5, 0.5, 0.5)}
    return dict(rig=R, parts={"skin": p, "eyes": lens("eyes", eyes, dims, R, "Head")}, eyes=eyes, dims=dims, jaws=jl)


# ================================================================ spitter
SACS = [(0.02, -0.13, 1.215, 0.275), (-0.27, 0.04, 1.095, 0.190), (0.28, -0.02, 1.075, 0.205), (-0.20, -0.42, 1.035, 0.195), (0.19, -0.44, 1.005, 0.205), (0.05, 0.19, 1.190, 0.125), (-0.43, -0.20, 0.925, 0.112), (0.44, -0.25, 0.895, 0.120),
        (0.01, -0.66, 0.850, 0.140), (-0.36, 0.23, 0.985, 0.082), (0.38, 0.22, 0.965, 0.088), (-0.24, -0.66, 0.755, 0.080), (0.27, -0.67, 0.735, 0.086), (-0.14, 0.17, 1.150, 0.070), (0.50, -0.06, 0.80, 0.070), (-0.50, -0.02, 0.81, 0.062)]
STRAPS = [((0, -0.165, 0.60), (0, 1, 0.03)), ((0, -0.475, 0.55), (0, 1, -0.16))]   # planes: a point, the normal


def rig_spitter():
    A = V
    b = [("Hips", None, A(0, -0.160, 0.560), A(0, -0.520, 0.500), 0.40), ("Belly", "Hips", A(0, 0.060, 0.660), A(0, 0.300, 0.330), 0.40), ("Chest", "Hips", A(0, 0.040, 0.800), A(0, 0.340, 0.920), 0.34),
         ("Head", "Chest", A(0, 0.420, 0.980), A(0, 0.760, 1.085), 0.21), ("HeadLips", "Head", A(0, 0.735, 1.076), A(0, 0.850, 1.120), 0.14), ("Throat", "Chest", A(0, 0.470, 0.850), A(0, 0.600, 0.770), 0.16),
         ("SacTop", "Hips", A(0.02, -0.130, 1.080), A(0.02, -0.130, 1.400), 0.2), ("SacLeft", "Hips", A(-0.24, 0.040, 0.990), A(-0.30, 0.050, 1.180), 0.15), ("SacRight", "Hips", A(0.25, -0.020, 0.970), A(0.31, -0.020, 1.160), 0.15),
         ("SacBack", "Hips", A(0, -0.420, 0.900), A(0, -0.460, 1.100), 0.2), ("Placard", "Chest", A(0, 0.640, 0.800), A(0, 0.655, 0.580), 0.001)]
    b += beast.both([("RightUpperArm", "Chest", A(0.360, 0.230, 0.745), A(0.775, 0.135, 0.580), 0.145), ("RightLowerArm", "RightUpperArm", A(0.775, 0.135, 0.580), A(0.690, 0.420, 0.170), 0.105), ("RightHand", "RightLowerArm", A(0.690, 0.420, 0.170), A(0.665, 0.600, 0.015), 0.095)])
    b += beast.both([("RightUpperLeg", "Hips", A(0.330, -0.460, 0.520), A(0.735, -0.310, 0.575), 0.180), ("RightLowerLeg", "RightUpperLeg", A(0.735, -0.310, 0.575), A(0.670, -0.650, 0.150), 0.110), ("RightFoot", "RightLowerLeg", A(0.670, -0.650, 0.150), A(0.795, -0.340, 0.015), 0.095)])
    return beast.Rig(b)


def spitter(h):
    """A bag of acid with legs. Somebody filled it above the mark."""
    sdf.EXACT = 0.16
    R = rig_spitter()
    j, t, E = R.j, R.t, ellipsoid
    fat = [(E((0, -0.12, 0.62), (0.47, 0.58, 0.44)), 0), (E((0, 0.17, 0.465), (0.47, 0.46, 0.355)), 0.12), (E((0, -0.47, 0.50), (0.43, 0.34, 0.33)), 0.06), (E((0, -0.60, 0.66), (0.20, 0.23, 0.17)), 0.05), (E((0, 0.18, 0.86), (0.44, 0.35, 0.25)), 0.08)]
    # rolls that hang over each other: hardly blended, so that creases stay
    fat += [(x, 0.030) for x in pair(lambda s, m: [E((0.31 * m, -0.02, 0.795), (0.27, 0.32, 0.135), frame([0.10 * m, 1, 0.25], [1, 0, 0])), E((0.36 * m, -0.09, 0.560), (0.255, 0.36, 0.150), frame([0.05 * m, 1, 0.16], [1, 0, 0])), E((0.29 * m, -0.03, 0.330), (0.265, 0.42, 0.160))])]
    fat += [(E((0, 0.33, 0.735), (0.375, 0.225, 0.130), frame([0, 1, -0.30], [1, 0, 0])), 0.034), (E((0, 0.375, 0.965), (0.325, 0.195, 0.215)), 0.040), (E((0, 0.255, 1.030), (0.300, 0.150, 0.150)), 0.030)]
    trunk = blend(*fat)
    # ---- head: no neck to speak of, a muzzle that is all lips
    ax = norm(V(0, 0.93, 0.36))
    C = V(0, 0.775, 1.090)
    F = frame(ax, V(1, 0, 0))           # x across, y out of the mouth, z up along the lips
    Fl = np.stack([F[:, 0], -F[:, 2], F[:, 1]], -1)     # the ring lies in the first two
    skull = blend((E((0, 0.555, 1.020), (0.245, 0.215, 0.190)), 0), (cone((0, 0.560, 1.010), (0, 0.730, 1.070), 0.200, 0.140), 0.070), *[(x, 0.045) for x in pair(lambda s, m: E((0.165 * m, 0.560, 0.880), (0.115, 0.170, 0.125), frame([0, 1, 0.25], [1, 0, 0])))],
                  )
    brow = [onto(skull, np.array([(0.060 * m, 0.690, 1.180), (0.145 * m, 0.690, 1.165), (0.215 * m, 0.610, 1.135), (0.245 * m, 0.490, 1.080)])) for m in (-1, 1)]
    bags = [onto(skull, np.array([(0.250 * m, 0.500, 0.990), (0.225 * m, 0.620, 0.965), (0.150 * m, 0.715, 0.965)])) for m in (-1, 1)]
    skull = blend((skull, 0), *[(limb(q, [0.016, 0.034, 0.040, 0.024]), 0.040) for q in brow], *[(limb(q, [0.016, 0.026, 0.016]), 0.020) for q in bags])
    eyes, dims = {}, (0.082, 0.0400, 0.0300)
    for s, m in (("Left", -1), ("Right", 1)):
        w = norm(V(0.80 * m, 0.56, 0.24))
        a = norm(V(-0.52 * m, 0.80, -0.34))
        u = norm(a - a @ w * w)
        Fe = np.stack([u, np.cross(w, u), w], -1)
        c = hit(skull, (0, 0.575, 1.030), w) - w * 0.015
        eyes[s] = (c, Fe)
        skull = minus(skull, E(c + w * 0.024, (dims[0] * 1.08, dims[1] * 1.28, 0.025), Fe), 0.014)
    lids = []
    for c, Fe in eyes.values():
        th = np.linspace(0, 2 * np.pi, 33)
        o = c + (dims[0] * 1.06 * np.cos(th))[:, None] * Fe[:, 0] + (dims[1] * 1.12 * np.sin(th) * np.abs(np.sin(th)) ** 0.35)[:, None] * Fe[:, 1]
        up = np.clip(np.sin(th) * np.sign(Fe[2, 1]), 0, 1)
        lids.append((chain(onto(skull, o), 0.0060 + 0.0085 * up), 0.009))
    head = blend((skull, 0), *lids)
    for c, Fe in eyes.values():
        head = minus(head, almond_field(c, Fe, dims[0] * 0.985, dims[1] * 0.985, dims[2] * 1.02), 0.004)

    def pucker(P):
        q = (P - C) @ Fl
        an, r = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1])
        k = np.cos(an * 11 + 0.8 * np.sin(3 * an) + 2.2 * nz.fbm(P, 6, 2, 0.5, 701))
        return -0.0105 * (0.5 + 0.5 * k) ** 2.5 * smoothstep(0.045, 0.085, r) + 0.0030 * nz.fbm(P, 30, 2, 0.5, 702)
    lips = cr.displaced(blend((sdf.torus(C, 0.114, 0.058, Fl), 0), (sdf.torus(C - ax * 0.070, 0.124, 0.044, Fl), 0.016), (sdf.torus(C - ax * 0.135, 0.128, 0.052, Fl), 0.014)), pucker, 0.022)
    throat = E((0, 0.545, 0.800), (0.185, 0.150, 0.150), frame([0, 1, -0.45], [1, 0, 0]))
    cavity = limb([C + ax * 0.10, C + ax * 0.01, C - ax * 0.10, C - ax * 0.22 - [0, 0, 0.025], (0, 0.400, 0.930)], [0.110, 0.068, 0.094, 0.092, 0.050])
    # ---- limbs
    limbs, horn, toes = [], [], []
    for s, m in (("Left", -1), ("Right", 1)):
        A, K, W, P_ = j(s + "UpperArm"), j(s + "LowerArm"), j(s + "Hand"), t(s + "Hand")
        limbs.append((blend((limb([A + [-0.08 * m, 0, 0.03], mid(A, K, 0.45), K], [0.185, 0.165, 0.120]), 0), (limb([K, mid(K, W, 0.36) + [0.02 * m, -0.020, 0], W], [0.120, 0.140, 0.078]), 0.022), (E(mid(K, W, 0.04) + [0.012 * m, -0.04, 0.01], (0.110, 0.100, 0.085)), 0.018),
                            (E(mid(K, W, 0.86), (0.088, 0.092, 0.040), frame([0, 1, -0.30], [1, 0, 0])), 0.014)), 0.040))
        B = V(W[0] - 0.012 * m, W[1] + 0.055, 0.060)
        hand = [(cone(W, B, 0.076, 0.062), 0)]
        for k, (a_, L) in enumerate(((-52, 0.120), (-14, 0.165), (18, 0.170), (52, 0.135))):
            d = V(np.sin(np.radians(a_ - 12 * m)), np.cos(np.radians(a_ - 12 * m)), 0)
            p0, p1, p2 = B + d * 0.030, B + d * (0.045 + 0.5 * L) + [0, 0, 0.004], V(*(B + d * (0.035 + L))[:2], 0.026)
            hand.append((limb([p0, p1, p2], [0.042, 0.033, 0.026]), 0.016))
            hand.append((E(p2, (0.031, 0.036, 0.025), frame(d, [0, 0, 1])[:, [2, 1, 0]] * [1, 1, -1]), 0.008))
            horn.append((limb([p2 + d * 0.018 + [0, 0, 0.006], p2 + d * 0.052 + [0, 0, 0.002], V(*(p2 + d * 0.078)[:2], 0.003)], [0.0175, 0.0120, 0.0026]), 0.002))
        limbs.append((blend(*hand), 0.024))
        A, K, W, P_ = j(s + "UpperLeg"), j(s + "LowerLeg"), j(s + "Foot"), t(s + "Foot")
        limbs.append((blend((limb([A + [-0.06 * m, 0, 0], mid(A, K, 0.42) + [0, -0.02, 0.0], K], [0.225, 0.210, 0.128]), 0), (limb([K, mid(K, W, 0.34) + [0.02 * m, -0.01, 0], W], [0.128, 0.132, 0.072]), 0.022), (E(mid(A, K, 0.86) + [0, -0.02, -0.02], (0.120, 0.150, 0.150), frame(K - A, [0, 0, 1])), 0.022),
                            (E(mid(K, W, 0.84), (0.090, 0.092, 0.042), frame([0, 1, 0.5], [1, 0, 0])), 0.014)), 0.045))
        f0 = norm(np.array([P_[0] - W[0], P_[1] - W[1], 0]))
        B = V(W[0], W[1], 0) + f0 * 0.16 + [0, 0, 0.050]
        foot = [(limb([W, mid(W, B, 0.55) + [0, 0, 0.005], B], [0.074, 0.062, 0.056]), 0)]
        sd = V(-f0[1], f0[0], 0)
        ends = []
        for k, (a_, L) in enumerate(((-46, 0.150), (-15, 0.205), (15, 0.210), (46, 0.160))):
            d = f0 * np.cos(np.radians(a_)) + sd * np.sin(np.radians(a_))
            p0, p1, p2 = B + d * 0.02, B + d * 0.55 * L - [0, 0, 0.004], V(*(B + d * L)[:2], 0.022)
            foot.append((limb([p0, p1, p2], [0.040, 0.029, 0.023]), 0.014))
            foot.append((E(p2, 0.026), 0.008))
            horn.append((limb([p2 + d * 0.014 + [0, 0, 0.005], p2 + d * 0.044 + [0, 0, 0.002], V(*(p2 + d * 0.066)[:2], 0.003)], [0.0150, 0.0105, 0.0024]), 0.002))
            ends.append(p2)
        for a_, b_ in zip(ends[:-1], ends[1:]):      # web
            q = (B + a_ * 1.0 + b_ * 1.0) / 3
            foot.append((E([*q[:2], 0.021], (0.050, 0.060, 0.0085), frame(norm(0.5 * (a_ + b_) - B) * [1, 1, 0.0], [sd[0], sd[1], 0])), 0.012))
        limbs.append((blend(*foot), 0.024))
    sacs = blend(*[(E((x, y, z), (r, r, r * 0.94)), 0.012) for x, y, z, r in SACS])
    body = blend((trunk, 0), *limbs, (head, 0.050), (throat, 0.026), (lips, 0.022))
    body = minus(body, cavity, 0.016)
    # what moves on it: warts, wrinkles, the marks of the straps
    f_lo, f_hi = np.minimum(body.lo, sacs.lo) - 0.02, np.maximum(body.hi, sacs.hi) + 0.02
    ec = [c for c, _ in eyes.values()]

    def field(P):
        a, b = body(P), sacs(P)
        d = smin(a, b, 0.020)
        near = np.abs(d) < 0.09
        if not near.any():
            return d
        Q, a, b, e = P[near], a[near], b[near], d[near].copy()
        e -= 0.013 * np.exp(-(a * a + b * b) / 0.020 ** 2)                 # skin stands up round the blisters
        free = smoothstep(0.03, 0.10, np.min([np.linalg.norm(Q - c, axis=1) for c in ec], 0)) * smoothstep(0.02, 0.05, np.abs(cavity(Q)))
        w = smoothstep(-0.01, 0.02, b - a)     # not on the blisters
        up = smoothstep(0.42, 0.80, Q[:, 2] + 0.10 * nz.fbm(Q, 5, 2, 0.5, 711) - 0.35 * smoothstep(0.25, 0.55, Q[:, 1]) * smoothstep(0.9, 0.6, Q[:, 2]))
        f1, _, cell = nz.worley(nz.warp(Q, 6, 0.02, 712), 11.5, 713)
        big = smoothstep(0.42, 0.10, f1 / (0.45 + 0.75 * cell)) * (cell < 0.62)
        f1, _, cell = nz.worley(Q, 27, 714)
        small = smoothstep(0.42, 0.12, f1) * (cell < 0.5)
        e -= (0.0165 * big + 0.0060 * small) * up * w * free
        e -= (0.0060 * nz.fbm(Q, 9, 4, 0.55, 715) + 0.0038 * nz.ridged(nz.warp(Q, 8, 0.03, 716), 13, 2, 0.5, 717) - 0.0019) * free * (0.35 + 0.65 * w)
        for o, n_ in STRAPS:
            n_ = norm(V(*n_))
            g = np.abs((Q - np.asarray(o)) @ n_)
            lim = smoothstep(0.62, 0.50, np.abs(Q[:, 0]))
            e += (0.030 * np.exp(-(g / 0.034) ** 2) - 0.013 * np.exp(-((g - 0.075) / 0.030) ** 2)) * lim
        d = d.copy()
        d[near] = e
        return d
    flesh = Shape(field, f_lo, f_hi, 0.05)
    claw = blend(*horn)
    skin = blend((flesh, 0), (claw, 0.004))
    p = al.meshed(skin, h)
    co = p.co
    print("skin %d faces, z %.3f..%.3f, y %.3f..%.3f, x %.3f" % (len(p.lt), co[:, 2].min(), co[:, 2].max(), co[:, 1].min(), co[:, 1].max(), np.abs(co[:, 0]).max()))
    ds = np.stack([np.linalg.norm(co - V(x, y, z), axis=1) - r for x, y, z, r in SACS], -1)
    db = body(co)
    own = ds.argmin(1)
    blister = smoothstep(-0.004, 0.012, db - ds.min(1))
    dl, dt, dc = lips(co), throat(co), cavity(co)
    group = {0: "SacTop", 5: "SacTop", 13: "SacTop", 1: "SacLeft", 9: "SacLeft", 2: "SacRight", 10: "SacRight", 3: "SacBack", 4: "SacBack", 8: "SacBack"}

    whose = np.stack([blend((trunk, 0), (head, 0), (throat, 0))(co)] + [x(co) for x, _ in limbs], -1).argmin(1)     # the shape each point was made from
    mine = [("Hips", "Belly", "Chest", "Head")] + [["%s%s" % (s, k) for k in ks] for s in ("Left", "Right") for ks in (("UpperArm", "LowerArm"), ("Hand",), ("UpperLeg", "LowerLeg"), ("Foot",))]

    def split(P, lab):
        d_ = np.full((len(P), len(R)), 99.0)
        for i, names in enumerate(mine):
            for k in R.pick(*names):
                m = whose == i
                a, e = R.J[k], R.T[k] - R.J[k]
                q = np.clip((P[m] - a) @ e / (e @ e), 0, 1)
                d_[m, k] = np.linalg.norm(P[m] - a - q[:, None] * e, axis=1) / R.rad[k]
        lab = d_.argmin(1)
        for i, nme in group.items():
            lab = np.where((own == i) & (blister > 0.5), R.i[nme], lab)
        lab = np.where((dt < 0.010) & (P[:, 2] < 0.90) & (np.abs(db) < 0.02), R.i["Throat"], lab)
        lab = np.where((dl < 0.012) & ((P - C) @ ax > -0.050), R.i["HeadLips"], lab)
        return lab
    beast.grow(p, R, 0.075, only=[n for n in R.names if n != "Placard"], split=split, small={"HeadLips": 0.25, "Sac*": 0.10, "Throat": 0.30, "*Hand": 0.5, "Head": 0.7})
    p.extra["horn"] = smoothstep(0.006, 0.0005, claw(co))
    p.extra["sac"] = blister
    p.extra["lid"] = smoothstep(0.030, 0.0, np.min([almond_field(c, Fe, *dims)(co) for c, Fe in eyes.values()], 0))
    p.extra["lip"] = smoothstep(0.012, 0.001, dl)
    p.extra["maw"] = smoothstep(0.010, 0.001, np.abs(dc)) * ((co - C) @ ax < 0.055)
    p.extra["throat"] = smoothstep(0.012, 0.002, np.abs(dt))
    p.mat = {"color": (0.5, 0.5, 0.5)}
    return dict(rig=R, parts={"skin": p, "eyes": lens("eyes", eyes, dims, R, "Head")}, eyes=eyes, dims=dims, mouth=(C, Fl), sacs=SACS, straps=STRAPS)


def look(d, path, views=None, cols=4, size=(560, 440)):
    ps = list(d["parts"].values())
    co = np.concatenate([p.co for p in ps])
    o = np.cumsum([0] + [len(p.co) for p in ps])
    tri = np.concatenate([p.lv[p.tris()] + o[i] for i, p in enumerate(ps)])
    no = np.concatenate([p.vnormals() for p in ps])
    col = np.concatenate([np.broadcast_to(np.array(p.mat.get("color", (0.4, 0.4, 0.4))) * (0.62 if p.name == "skin" else 1), p.co.shape) for p in ps])
    lo, hi = co.min(0), co.max(0)
    c, r = 0.5 * (lo + hi), 0.5 * np.linalg.norm(hi - lo)
    hd = d["rig"].j("Head")
    ht = 0.5 * (hd + d["rig"].t("Head"))
    hr = np.linalg.norm(d["rig"].t("Head") - hd)
    vs = views or [("three-quarter", 35, c, 3.6 * r, c[2] + 1.0 * r, 32), ("front", 0, c, 3.6 * r, c[2] + 0.3 * r, 32), ("side", 90, c, 3.6 * r, c[2] + 0.2 * r, 32), ("back 3/4", 215, c, 3.6 * r, c[2] + 1.4 * r, 32),
                   ("from a car", 20, c, 3.2 * r, 0.35, 32), ("above", 180, c, 1.2 * r, c[2] + 3.3 * r, 32), ("head 3/4", 40, ht, 4.6 * hr, ht[2] + 0.9 * hr, 22), ("head side", 90, ht, 4.6 * hr, ht[2] + 0.1 * hr, 22),
                   ("head front", 0, ht, 4.6 * hr, ht[2] + 0.2 * hr, 22), ("head below", 30, ht, 4.6 * hr, ht[2] - 1.8 * hr, 22), ("belly", 60, c, 2.6 * r, max(c[2] - 1.3 * r, 0.03), 32), ("chest", 60, c + [0, 0.1, 0], 2.0 * r, c[2] + 0.5 * r, 24)]
    ims, lab = [], []
    for nm, a, at, dist, z, fov in vs:
        a = np.radians(a)
        ims.append(soft.render(co, tri, no, col, eye=(at[0] + np.sin(a) * dist, at[1] + np.cos(a) * dist, z), at=at, fov=fov, size=size, ss=2))
        lab.append(nm)
    s = soft.sheet(ims, cols, lab)
    s.save(path)
    print("look", path, s.size)


if __name__ == "__main__":
    a = sys.argv[1:]
    h = 0.003
    if "--h" in a:
        i = a.index("--h")
        h = float(a[i + 1]) / 1000
        del a[i:i + 2]
    if "--crop" in a:  # --crop x0,y0,z0,x1,y1,z1 angle:x,y,z:dist:height:fov ...
        i = a.index("--crop")
        b = [float(x) for x in a[i + 1].split(",")]
        vs = [x.split(":") for x in a[i + 2:]]
        al.CROP = (b[:3], b[3:], [(float(v[0]), [float(x) for x in v[1].split(",")], float(v[2]), float(v[3]), float(v[4])) for v in vs])
        del a[i:]
    lk = "--look" in a
    a = [x for x in a if not x.startswith("--")]
    for i in a:
        tt = time.time()
        d = globals()[i](h)
        pickle.dump(d, open(WORK / ("sculpt_%s.pkl" % i), "wb"), protocol=4)
        print(i, "sculpted in %.0fs" % (time.time() - tt))
        if lk:
            look(d, WORK / ("sculpt_%s.png" % i))
