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
from beast_geo_shapes import roach_rings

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


# ================================================================ roach
def squeezed(pts, radii, n, s):
    """limb with an oval section: thinner by the factor s along n."""
    n, pts, radii = norm(np.asarray(n, float)), np.asarray(pts, float), np.asarray(radii, float)
    c, S = pts.mean(0), np.eye(3) + (s - 1) * np.outer(n, n)
    L = limb((pts - c) @ S + c, radii)
    r = radii.max()
    return Shape(lambda P: L((P - c) @ S + c) / np.sqrt(s), pts.min(0) - r, pts.max(0) + r, 0.05)


INSECT = (("Arm", "UpperArm", "LowerArm", "Hand"), ("Mid", "MidUpper", "MidLower", "MidTip"), ("Leg", "UpperLeg", "LowerLeg", "Foot"))


def insect_legs(spec):
    """spec: {Arm | Mid | Leg: (parent, hip, knee, ankle, tip, radii of the three)} for the right side -> bones of both."""
    out = []
    for nm, u, l, f in INSECT:
        par, a, k, c, p, r = spec[nm]
        out += beast.both([("Right" + u, par, a, k, r[0]), ("Right" + l, "Right" + u, k, c, r[1]), ("Right" + f, "Right" + l, c, p, r[2])])
    return out


ROACH_LEGS = {"Arm": ("Chest", V(.150, .500, .205), V(.355, .645, .395), V(.500, .790, .125), V(.600, .965, .010), (.05, .03, .02)),
              "Mid": ("Hips", V(.195, .160, .185), V(.465, .225, .435), V(.640, .085, .135), V(.790, -.075, .010), (.05, .03, .02)),
              "Leg": ("Hips", V(.205, -.105, .180), V(.480, -.190, .470), V(.650, -.560, .130), V(.770, -.850, .010), (.055, .03, .02))}
ROACH_COXA = {"Arm": V(.050, .620, .262), "Mid": V(.052, .350, .232), "Leg": V(.052, .135, .218)}
ROACH_FEELER = np.array([(.058, .872, .352), (.092, .955, .440), (.170, 1.110, .580), (.290, 1.310, .690), (.440, 1.530, .735), (.590, 1.740, .715), (.720, 1.930, .640)])


def rig_roach():
    A = V
    f = ROACH_FEELER
    b = [("Hips", None, A(0, .300, .300), A(0, .060, .290), .17), ("Abdomen", "Hips", A(0, .050, .290), A(0, -.800, .250), .17), ("Chest", "Hips", A(0, .400, .315), A(0, .700, .335), .15),
         ("Head", "Chest", A(0, .745, .380), A(0, .840, .200), .085), ("HeadMouth", "Head", A(0, .800, .235), A(0, .880, .110), .03)]
    b += beast.both([("RightHeadFeeler1", "Head", f[0], f[2], .012), ("RightHeadFeeler2", "RightHeadFeeler1", f[2], f[4], .010), ("RightHeadFeeler3", "RightHeadFeeler2", f[4], f[6], .008)])
    b += beast.both([("RightWing", "Hips", A(.150, .395, .452), A(.110, -.900, .300), .03)])
    b += [("Fans", "Hips", A(0, .280, .432), A(0, -.500, .432), .03)]
    return beast.Rig(b + insect_legs(ROACH_LEGS))


def roach(h):
    """Periplaneta americana: what runs away when somebody switches on the light. This one does not."""
    sdf.EXACT = 0.06
    R = rig_roach()
    E = ellipsoid
    z0 = 0.290
    # ---- hind body under the wings, and the chest between the legs
    rows = [(.170, .150, .070, .085, .300), (.050, .212, .100, .108, .293), (-.100, .250, .106, .116, .288), (-.280, .264, .102, .112, .284), (-.460, .250, .090, .100, .278), (-.620, .206, .072, .082, .270), (-.740, .148, .052, .060, .263), (-.820, .084, .032, .038, .257), (-.852, .030, .014, .016, .255)]
    abdomen = Tube(V(0, .170, z0), (0, -1, 0), (1, 0, 0), [(.170 - y, w, u, d, 0, z - z0, 1.72) for y, w, u, d, z in rows], 0.012)

    def plates_(P):
        f, on, _ = roach_rings(P)
        rim = np.exp(-((P[:, 2] - z0 + .02) / .026) ** 2)
        return on * ((0.0125 + 0.010 * rim) * (f - smoothstep(0.90, 1.0, f)) - 0.006) - 0.0045 * np.exp(-(P[:, 0] / .012) ** 2) * (P[:, 2] < z0) * on
    abdomen = cr.displaced(abdomen, plates_, 0.022)
    rows = [(.720, .070, .055, .060, .340), (.630, .125, .080, .095, .330), (.500, .160, .098, .118, .318), (.340, .182, .104, .124, .306), (.180, .192, .100, .118, .298), (.050, .190, .090, .105, .293)]
    chest = Tube(V(0, .720, z0), (0, -1, 0), (1, 0, 0), [(.720 - y, w, u, d, 0, z - z0, 2.0) for y, w, u, d, z in rows], 0.02)
    trunk = blend((chest, 0), (abdomen, 0.020))
    neck = E((0, .735, .345), (.070, .070, .068))
    # ---- head: hangs from under the shield, face first
    skull = blend((E((0, .792, .372), (.108, .074, .078)), 0), (E((0, .806, .300), (.090, .066, .085)), .040), (cone((0, .812, .270), (0, .816, .205), .058, .040), .030))
    clyp = blend((E((0, .866, .254), (.044, .015, .026)), 0), (E((0, .868, .209), (.032, .010, .022)), .002))
    face = blend((skull, 0), (clyp, .006), *[(x, .003) for x in pair(lambda s, m: limb([(.070 * m, .826, .258), (.066 * m, .842, .222), (.045 * m, .850, .190), (.012 * m, .852, .172)], [.022, .023, .018, .007]))],
                 (E((0, .802, .186), (.044, .038, .026)), .006), *[(x, .020) for x in pair(lambda s, m: E((.078 * m, .806, .262), (.020, .036, .046)))])
    eyes, sockets = [], []
    for m in (-1, 1):
        e = E((.081 * m, .814, .388), (.034, .060, .070), frame([.34 * m, 1, -.25], [1, 0, 0]))
        eyes.append(minus(e, E((.052 * m, .885, .350), (.034, .040, .034)), .010))      # kidney: bent round the root of the feeler
        n_ = norm(V(.38 * m, .85, .35))
        o = hit(skull, (.050 * m, .800, .345), n_)
        F = np.stack([norm(np.cross([0, 0, 1.0], n_)), np.cross(n_, norm(np.cross([0, 0, 1.0], n_))), n_], -1)
        sockets.append(sdf.torus(o + n_ * .002, .0225, .0070, F))
        face = minus(face, E(o + n_ * .010, .019), .004)
    eye = blend((eyes[0], 0), (eyes[1], 0))
    # ---- legs
    shapes, owner = [], []      # every piece with the bone it belongs to
    j, t = R.j, R.t
    legs = []
    for s, m in (("Left", -1), ("Right", 1)):
        for nm, u_, l_, f_ in INSECT:
            A, K, C, P_, C0 = j(s + u_), j(s + l_), j(s + f_), t(s + f_), ROACH_COXA[nm] * [m, 1, 1]
            k = {"Arm": .88, "Mid": .96, "Leg": 1.08}[nm]
            e1, e2, e3 = norm(K - A), norm(C - K), norm(P_ - C)
            n_ = norm(np.cross(e1, e2))
            o1, o2 = np.cross(n_, e1), np.cross(n_, e2)
            o1 = o1 if o1[2] > 0 else -o1            # outer side of the bend
            o2 = o2 if o2 @ o1 > 0 else -o2
            ax = norm(A - C0)
            coxa = blend((E(mid(C0, A, .46), (.078 * k, .5 * np.linalg.norm(A - C0) + .050, .046 * k), frame(ax, norm(np.cross([0, 0, 1.0], ax)))), 0), (cone(mid(C0, A, .72), A, .050 * k, .036 * k), .020))
            femur = blend((squeezed([A, mid(A, K, .22) - o1 * .006, mid(A, K, .52) - o1 * .004, mid(A, K, .84), K - e1 * .004], np.array([.032, .058, .055, .038, .030]) * k, n_, 1.40), 0),
                          (E(A + e1 * .008, .036 * k), .010), (E(K + o1 * .003, (.026 * k, .034 * k, .030 * k), frame(e1, n_)), .008))
            L = np.linalg.norm(C - K)
            tibia = blend((limb([K, mid(K, C, .12) + o2 * .003, mid(K, C, .5) + o2 * .004 * k, mid(K, C, .92), C], np.array([.0220, .0265, .0235, .0245, .0215]) * k), 0), (E(C - e2 * .010, .0275 * k), .008))
            q = np.array([0, .46, .62, .74, .83, 1.0])
            joints = [mid(C, P_, x) + V(0, 0, 1) * .006 * np.sin(np.pi * x) for x in q]
            foot = [(cone(a + (b - a) * .10, b, .0120 * k, .0165 * k), .0022) for a, b in zip(joints[:-1], joints[1:])]
            foot += [(E(b - (b - a) * .10 - o2 * .004, (.0135 * k, .0200 * k, .0110 * k), frame(e3, n_)), .003) for a, b in zip(joints[:-2], joints[1:-1])]      # pads
            foot += [(E(C + e3 * .012, .018 * k), .004)]
            foot = blend(*foot)
            for sh, bn in ((coxa, ROACH_LEGS[nm][0]), (femur, s + u_), (tibia, s + l_), (foot, s + f_)):
                shapes.append(sh)
                owner.append(R.i[bn])
            legs.append((blend((coxa, 0), (femur, .006), (tibia, .004), (foot, .003)), .014))
    body = blend((trunk, 0), (neck, .02), *legs, (face, .010), *[(x, .004) for x in sockets])

    def rough(P):
        pits = nz.worley(P, 62, 811)[0]
        return 0.0011 * nz.fbm(P, 16, 3, .55, 812) - 0.0006 * smoothstep(.30, .10, pits)
    shell = Shape(lambda P: body(P) - rough(P), body.lo, body.hi, body.m)
    skin = blend((shell, 0), (eye, .0022))
    p = al.meshed(skin, h)
    co = p.co
    print("skin %d faces, z %.3f..%.3f, y %.3f..%.3f, x %.3f" % (len(p.lt), co[:, 2].min(), co[:, 2].max(), co[:, 1].min(), co[:, 1].max(), np.abs(co[:, 0]).max()))
    de = eye(co)
    D = np.stack([x(co) for x in shapes] + [trunk(co), neck(co), np.minimum(face(co), de)], -1).argmin(1)

    def split(P, lab):
        own = np.array(owner + [R.i["Hips"], R.i["Chest"], R.i["Head"]])[D]
        tr = D == len(shapes)
        own = np.where(tr & (P[:, 1] < .045), R.i["Abdomen"], own)
        return np.where(tr & (P[:, 1] > .430), R.i["Chest"], own)
    beast.grow(p, R, 0.013, only=[n for n in R.names if "Feeler" not in n and "Wing" not in n and n != "Fans"], split=split, small={"Abdomen": 2.2, "Hips": 1.6})
    p.extra["eye"] = smoothstep(.0035, .0008, de) * smoothstep(-.001, .0015, body(co))
    p.extra["limb"] = np.isin(D, [i for i in range(len(shapes)) if i % 4]).astype(float)
    p.extra["coxa"] = np.isin(D, range(0, len(shapes), 4)).astype(float)
    p.mat = {"color": (0.5, 0.5, 0.5)}
    return dict(rig=R, parts={"skin": p}, feeler=ROACH_FEELER, sockets=[(np.asarray(R.j(s + "HeadFeeler1"))) for s in ("Left", "Right")])


# ================================================================ spider
EIGHT = (("Arm", "UpperArm", "LowerArm", "Hand"), ("Mid", "MidUpper", "MidLower", "MidTip"), ("Rear", "RearUpper", "RearLower", "RearTip"), ("Leg", "UpperLeg", "LowerLeg", "Foot"))
SPIDER_LEGS = {"Arm": (V(.150, .440, .500), V(.430, .800, 1.060), V(.800, 1.150, .640), V(.960, 1.330, .012)), "Mid": (V(.195, .315, .500), V(.640, .480, 1.090), V(1.090, .600, .640), V(1.290, .660, .012)),
               "Rear": (V(.195, .185, .500), V(.600, .020, 1.000), V(1.010, -.200, .600), V(1.200, -.310, .012)), "Leg": (V(.155, .070, .500), V(.480, -.330, 1.130), V(.830, -.810, .690), V(.985, -1.060, .012))}


def rig_spider():
    A = V
    b = [("Hips", None, A(0, .200, .550), A(0, .400, .560), .17), ("Abdomen", "Hips", A(0, -.030, .545), A(0, -.780, .620), .22), ("Head", "Hips", A(0, .455, .580), A(0, .600, .620), .10)]
    b += beast.both([("RightHeadJaw", "Head", A(.060, .555, .600), A(.064, .625, .340), .05), ("RightHeadPalp", "Head", A(.115, .505, .500), A(.190, .905, .310), .04)])
    b += [("Bundle", "Abdomen", A(0, -.870, .520), A(0, -1.350, .330), .10)]
    for nm, u, l, f in EIGHT:
        a, k, c, p = SPIDER_LEGS[nm]
        b += beast.both([("Right" + u, "Hips", a, k, .06), ("Right" + l, "Right" + u, k, c, .04), ("Right" + f, "Right" + l, c, p, .03)])
    return beast.Rig(b)


def spider(h):
    """The one that sits in the corner until the light goes out. Half house spider, half wolf spider, all legs."""
    sdf.EXACT = 0.10
    R = rig_spider()
    E, j, t = ellipsoid, R.j, R.t
    # ---- front body: one hard plate with the marks of the muscles in it
    zc = .550
    rows = [(.592, .092, .075, .060), (.550, .130, .150, .088), (.475, .162, .176, .098), (.385, .210, .160, .106), (.275, .244, .148, .112), (.150, .238, .142, .112), (.050, .188, .110, .100), (-.010, .112, .068, .075), (-.045, .050, .034, .040)]
    plate_ = Tube(V(0, .592, zc), (0, -1, 0), (1, 0, 0), [(.592 - y, w, u, d, 0, 0, 2.15) for y, w, u, d in rows], .02)

    def carapace(P):
        q = P - V(0, .175, 0)
        a = np.arctan2(np.abs(q[:, 0]), q[:, 1])
        r = np.hypot(q[:, 0], q[:, 1])
        up = smoothstep(.58, .64, P[:, 2])
        g = 0.0
        for a0 in (.62, 1.18, 1.75, 2.35):
            g = g + np.exp(-((a - a0) * r / .016) ** 2)
        out = -.0085 * g * smoothstep(.02, .06, r) * smoothstep(.235, .13, r) * up
        out = out - .013 * np.exp(-(q[:, 0] / .011) ** 2 - (q[:, 1] / .045) ** 2) * up                   # the pit in the middle
        return out - .0070 * np.exp(-((np.abs(P[:, 0]) - .115 - .10 * (.47 - P[:, 1])) / .014) ** 2) * smoothstep(.38, .44, P[:, 1]) * smoothstep(.56, .52, P[:, 1]) * up
    plate_ = cr.displaced(plate_, carapace, .024)
    # ---- hind body
    ab = blend((E((0, -.340, .612), (.248, .335, .222)), 0), (E((0, -.520, .622), (.288, .330, .246)), .150), (cone((0, .010, .535), (0, -.120, .560), .044, .070), .040))

    def soft_(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        d = 0.0
        for px, py, r in ((.070, -.270, .016), (.085, -.420, .018), (.080, -.560, .015)):
            d = d + np.exp(-((np.abs(x) - px) ** 2 + (y - py) ** 2) / r ** 2)
        out = -.012 * d * (z > .70)
        side = smoothstep(.75, .60, z)
        out = out + .0045 * nz.ridged(nz.warp(P * [1, 1, 2.2], 5, .04, 921), 6, 2, .5, 922) * side
        return out + .0050 * nz.fbm(P, 7, 3, .55, 923)
    ab = cr.displaced(ab, soft_, .026)
    spin = [(x, .010) for x in pair(lambda s, m: [cone((.030 * m, -.800, .560), (.052 * m, -.905, .560), .030, .013), cone((.024 * m, -.790, .520), (.034 * m, -.880, .500), .027, .013)])]
    trunk = blend((plate_, 0), (E((0, .235, .450), (.115, .190, .030)), .020))
    hind = blend((ab, 0), *spin)
    # ---- the front: eight eyes in three rows, two jaws like boots
    eyes = []
    spec = [((.050, .592, .672), .0350, (.18, 1.0, .12)), ((.084, .505, .728), .0290, (.62, .30, .72)), ((.022, .600, .633), .0150, (.10, 1.0, -.1)), ((.071, .592, .630), .0145, (.40, 1.0, -.1))]
    for m in (-1, 1):
        for (x, y, z), r, d in spec:
            n_ = norm(V(d[0] * m, d[1], d[2]))
            o = hit(plate_, V(x * m * .85, .47, z - .02), norm(V(x * m, y, z) - V(x * m * .85, .47, z - .02)))
            eyes.append((o - n_ * r * .28, r))
    eye = blend(*[(E(o, r), 0) for o, r in eyes])
    rims = [(E(o - norm(o - V(0, .45, .60)) * r * .46, r * 1.13), .014) for o, r in eyes]
    front = blend(*[(a, b if i else 0) for i, (a, b) in enumerate(rims)])
    jaws, palps = [], []
    for m in (-1, 1):
        J = lambda x, y, z: V(x * m, y, z)
        base = blend((limb([J(.056, .552, .572), J(.064, .602, .510), J(.069, .628, .420), J(.067, .628, .345)], [.052, .071, .066, .050]), 0), (E(J(.066, .640, .335), (.050, .042, .024)), .012))
        fang = limb([J(.069, .648, .335), J(.064, .668, .280), J(.047, .655, .222), J(.026, .618, .188)], [.0265, .0215, .0140, .0030])
        jaws.append((blend((base, 0), (fang, .003)), fang))
        pp = [J(.105, .500, .500), J(.160, .610, .590), J(.205, .705, .640), J(.216, .800, .560), J(.213, .865, .455), J(.190, .905, .322)]
        palps.append(blend((limb(pp, [.034, .040, .035, .034, .031, .040]), 0), (E(pp[2], .040), .010), (E(pp[4], .036), .010), (E(mid(pp[4], pp[5], .72), (.042, .046, .062), frame([0, .3, 1], [1, 0, 0])), .014)))
    # ---- legs
    shapes, owner, legs = [], [], []
    for s, m in (("Left", -1), ("Right", 1)):
        for nm, u_, l_, f_ in EIGHT:
            A, K, C, P_ = j(s + u_), j(s + l_), j(s + f_), t(s + f_)
            k = {"Arm": 1.05, "Mid": .98, "Rear": .92, "Leg": 1.06}[nm]
            e1, e2, e3 = norm(K - A), norm(C - K), norm(P_ - C)
            n_ = norm(np.cross(e1, e2))
            o1, o2 = np.cross(n_, e1), np.cross(n_, e2)
            o1, o2 = o1 * np.sign(o1[2]), o2 * np.sign(o2[2])
            o3 = np.cross(n_, e3)
            o3 = o3 if o3 @ o2 > 0 else -o3
            hipin = V(A[0] * .50, A[1] * .86 + .03, .478)
            coxa = blend((cone(hipin, A, .052 * k, .053 * k), 0), (E(A, .055 * k), .010))
            femur = blend((limb([A, mid(A, K, .10) + o1 * .010, mid(A, K, .45) + o1 * .030, mid(A, K, .85) + o1 * .012, K], np.array([.053, .068, .074, .058, .047]) * k), 0), (E(A + e1 * .02, .057 * k), .010))
            Pt = mid(K, C, .23)
            tibia = blend((limb([K, mid(K, Pt, .55) + o2 * .008, Pt], np.array([.049, .056, .046]) * k), 0), (limb([Pt, mid(K, C, .42) + o2 * .003, mid(K, C, .75) + o2 * .004, C], np.array([.043, .052, .046, .038]) * k), .006))
            Mt = mid(C, P_, .63) + o3 * .016
            meta = blend((limb([C, mid(C, P_, .30) + o3 * .017, Mt], np.array([.037, .033, .0265]) * k), 0), (limb([Mt, mid(Mt, P_, .5) + o3 * .003, P_ + V(0, 0, .012)], np.array([.0255, .0250, .0225]) * k), .004))
            for sh, bn in ((coxa, "Hips"), (femur, s + u_), (tibia, s + l_), (meta, s + f_)):
                shapes.append(sh)
                owner.append(R.i[bn])
            legs.append((blend((coxa, 0), (femur, .008), (tibia, .006), (meta, .006)), .016))
    body = blend((trunk, 0), (hind, .012), (front, .014), *legs)
    parts_ = blend((body, 0), *[(a, .006) for a, _ in jaws], *[(q, .006) for q in palps])

    def fuzz(P):
        return .0016 * nz.fbm(P, 22, 3, .6, 931) + .0008 * nz.fbm(P, 90, 2, .5, 932)
    shell = Shape(lambda P: parts_(P) - fuzz(P), parts_.lo, parts_.hi, parts_.m)
    skin = blend((shell, 0), (eye, .0015))
    p = al.meshed(skin, h)
    co = p.co
    print("skin %d faces, z %.3f..%.3f, y %.3f..%.3f, x %.3f" % (len(p.lt), co[:, 2].min(), co[:, 2].max(), co[:, 1].min(), co[:, 1].max(), np.abs(co[:, 0]).max()))
    de = eye(co)
    names = owner + [R.i[k] for k in ("Hips", "Abdomen", "Head", "LeftHeadJaw", "RightHeadJaw", "LeftHeadPalp", "RightHeadPalp")]
    D = np.stack([x(co) for x in shapes] + [trunk(co), hind(co), np.minimum(front(co), de)] + [a(co) for a, _ in jaws] + [q(co) for q in palps], -1).argmin(1)

    def split(P, lab):
        own = np.array(names)[D]
        return np.where((own == R.i["Hips"]) & (D == len(shapes)) & (P[:, 1] > .455), R.i["Head"], own)
    beast.grow(p, R, .020, only=[n for n in R.names if n != "Bundle"], split=split, small={"LeftHeadJaw": .5, "RightHeadJaw": .5, "Hips": 1.3})
    p.extra["eye"] = smoothstep(.0035, .0008, de) * smoothstep(-.001, .0015, parts_(co))
    p.extra["limb"] = np.isin(D, [i for i in range(len(shapes)) if i % 4]).astype(float)
    p.extra["fang"] = smoothstep(.004, .0005, np.minimum(jaws[0][1](co), jaws[1][1](co))) * (co[:, 2] < .345)
    p.extra["jaw"] = np.isin(D, (len(shapes) + 3, len(shapes) + 4)).astype(float)
    p.extra["palp"] = (D >= len(shapes) + 5).astype(float)
    p.mat = {"color": (0.5, 0.5, 0.5)}
    return dict(rig=R, parts={"skin": p}, eyes=eyes)


# ================================================================ rat
from scipy.spatial import cKDTree  # noqa


def mesh_field(co, t, lo, hi, h, band):
    """Distance samples of a closed mesh in a box of its own: inside and outside counted over the whole mesh, distances from the near faces only."""
    import hashlib
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    key = hashlib.sha1(np.ascontiguousarray(co).tobytes() + np.ascontiguousarray(t).tobytes() + repr((lo.tolist(), hi.tolist(), h, band)).encode()).hexdigest()[:20]
    kept = WORK / "fields" / (key + ".npy")
    if kept.exists():
        return sdf.Grid(np.load(kept), lo, h)
    from scipy.ndimage import distance_transform_edt
    from lib.atlas import _closest
    c = co[t]
    c = c[np.all((c.min(1) < hi + 3 * band) & (c.max(1) > lo - 3 * band), 1)]
    small = []
    while len(c):                   # the same flat faces in small pieces: the search for the nearest one goes by their centres
        L = np.linalg.norm(c - c[:, [1, 2, 0]], axis=2).max(1)
        small.append(c[L <= 4 * h])
        c = c[L > 4 * h]
        m = 0.5 * (c + c[:, [1, 2, 0]])
        c = np.concatenate([np.stack(q, 1) for q in ((c[:, 0], m[:, 0], m[:, 2]), (m[:, 0], c[:, 1], m[:, 1]), (m[:, 2], m[:, 1], c[:, 2]), (m[:, 0], m[:, 1], m[:, 2]))])
    c = np.ascontiguousarray(np.concatenate(small))
    A, B, C = (np.ascontiguousarray(c[:, k]) for k in range(3))
    TN = norm(np.cross(B - A, C - A) + 1e-30)
    cen = c.mean(1)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    G = np.stack(np.meshgrid(*[lo[k] + h * np.arange(n[k]) for k in range(3)], indexing="ij"), -1)
    seen = np.zeros(n, bool)
    q = np.round((cen - lo) / h).astype(int)
    q = q[np.all((q >= 0) & (q < n), 1)]
    seen[q[:, 0], q[:, 1], q[:, 2]] = True
    ok = distance_transform_edt(~seen) <= 3.5

    def nearest(P, cand):
        m = len(P)
        oi, ob, od = np.empty(m, np.int64), np.empty((m, 3)), np.empty(m)
        _closest(P, np.zeros((m, 3)), A, B, C, TN, cand.astype(np.int64), 0.0, oi, ob, od)
        return oi, np.linalg.norm(P - np.einsum("nkc,nk->nc", np.stack([A[oi], B[oi], C[oi]], 1), ob), axis=1)
    # exactly near the faces; further out only the faces that are nearest to the nearest of those samples are looked at
    v, face = np.full(n, np.nan), np.full(n, -1)
    face[ok], v[ok] = nearest(G[ok], cKDTree(cen).query(G[ok], k=12, workers=-1)[1])
    e, idx = distance_transform_edt(~ok, return_indices=True)
    far = ~ok & (e * h < band)
    j, P = np.stack([x[far] for x in idx], -1), G[far]
    v = np.where(ok, v, v[idx[0], idx[1], idx[2]] + e * h)
    D = np.stack(np.meshgrid(*[(-1, 0, 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
    best = np.empty(len(j))
    for s0 in range(0, len(j), 400000):
        q = np.clip(j[s0:s0 + 400000, None] + D[None] * 2, 0, n - 1)
        cand = face[q[..., 0], q[..., 1], q[..., 2]]
        best[s0:s0 + len(q)] = nearest(P[s0:s0 + len(q)], np.where(cand < 0, cand.max(1, keepdims=True), cand))[1]
    v[far] = np.minimum(best, v[far])
    v = np.where(sdf._winding(co, t, lo, h, n) != 0, -v, v).astype(np.float32)
    kept.parent.mkdir(exist_ok=True)
    np.save(kept, v)
    return sdf.Grid(v, lo, h)


def rat(h):
    """What the traps were bought for. Body, head and paws from a real rat's proportions, everything that makes it hard to like added."""
    import rat_shapes as rs
    sdf.EXACT = 0.24
    R = rs.rig()
    E, j, t = ellipsoid, R.j, R.t
    src = rs.street_rat()
    body = src["piece"][src["t"][:, 0]] == 0
    fine, tri = rs.finer(src["co"], src["t"][body])
    w = rs.warp(fine)
    # ---- trunk and head out of samples; the head finer
    trunk = mesh_field(w, tri, (-1.75, -4.9, .55), (1.75, 2.75, 3.95), .028, .27)
    head = mesh_field(w, tri, (-1.15, 1.55, .55), (1.15, 4.95, 3.75), .0125, .13)

    def whole(P):
        k = smoothstep(1.95, 2.25, P[:, 1])
        out = np.empty(len(P))
        a, b = k < 1, k > 0
        out[a] = trunk(P[a]) * (1 - k[a])
        out[~a] = 0
        out[b] += head(P[b]) * k[b]
        return out - .016 * smoothstep(2.75, 3.0, P[:, 2]) * smoothstep(1.45, 1.6, P[:, 1]) * smoothstep(.40, .50, np.abs(P[:, 0]))      # ears are not made of paper
    shut_ = Shape(whole, (-1.6, -4.85, .3), (1.6, 4.85, 3.9), 0.06)
    # legs of the model go, ours come

    off_ = blend(*[(limb([V(x * m, y, z) for x, y, z in q], r), 0) for m in (-1, 1) for q, r in
                   ((((.64, 2.0, .02), (.66, 1.40, .20), (.74, .98, .55), (.86, .78, .86)), (.42, .44, .48, .30)), (((.86, -1.0, .02), (.86, -1.9, .16), (.90, -2.22, .55), (.96, -2.15, .95)), (.46, .48, .50, .36)))])

    def trunk_(P):
        d = smax(shut_(P), -off_(P), .20)
        d = smax(d, .60 - 1.2 * np.maximum(P[:, 1] - 2.15, 0) - P[:, 2], .10)
        d = np.maximum(d + .075 * smoothstep(-4.10, -4.62, P[:, 1]), -4.75 - P[:, 1])      # the coat thins out, the tail is a part of its own
        k = (np.abs(d) < .12) & (P[:, 1] < 2.6)
        if k.any():
            d[k] -= bony(P[k]) * smoothstep(.12, .05, np.abs(d[k]))
        return d

    def bony(P):
        """What shows through the coat of somebody who has not eaten well: ribs, spine, blades, hips, folds of the neck."""
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        yy = y + .22 * (z - 2.3) + .02 * np.sin(9 * z)
        rib = np.cos(2 * np.pi * (yy + .55) / .235)
        out = .018 * rib * smoothstep(-1.45, -1.05, y) * smoothstep(.45, .05, y) * smoothstep(1.55, 1.85, z) * smoothstep(3.05, 2.65, z)
        knob = np.cos(2 * np.pi * y / .30) * .5 + .5
        out += (.040 * knob - .005) * np.exp(-(x / .085) ** 2) * smoothstep(-3.6, -3.0, y) * smoothstep(1.5, .9, y) * (z > 2.4)
        a, b = V(.40, .15, 3.02), V(.80, 1.02, 2.10)            # shoulder blade: its ridge, and the hollow behind
        q = np.stack([x, y, z], -1)
        s = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        d = np.linalg.norm(q - a - s[:, None] * (b - a), axis=1)
        out += .060 * np.exp(-(d / .12) ** 2) - .055 * np.exp(-(((y - .02 + .35 * (z - 2.5)) / .20) ** 2)) * smoothstep(1.7, 2.1, z) * smoothstep(3.1, 2.8, z)
        out += .055 * np.exp(-(np.linalg.norm(q - V(.52, -2.20, 3.12), axis=1) / .24) ** 2)      # hip
        out -= .050 * np.exp(-(((y + 1.42 - .18 * (z - 2.3)) / .22) ** 2)) * smoothstep(1.6, 1.9, z) * smoothstep(3.1, 2.7, z)     # flank
        for y0, dp in ((1.30, .026), (1.52, .030), (1.74, .016)):
            out -= dp * np.exp(-((y - y0 + .10 * (z - 2.2) + .04 * np.sin(5 * z + 9 * y0)) / .045) ** 2) * smoothstep(3.0, 2.6, z)
        return out
    # ---- the mouth
    def open_(P):
        f = P[:, 1] > rs.HINGE[1] - 1.95
        Q = P.copy()
        Q[f] = rs.shut(P[f])
        d = trunk_(Q)
        # a cleft from the nose to the lip, and on both sides of it the pads the whiskers grow from
        f = (P[:, 1] > 3.55) & (np.abs(d) < .20) & (P[:, 2] > .8)
        if f.any():
            r, a = rs.polar(P[f])
            x, u = np.abs(P[f, 0]), (P[f] - rs.HINGE) @ rs.MD / rs.JAW_L
            up_ = (P[f] - rs.HINGE) @ rs.MN
            top = smoothstep(9, -1, a)
            lip_ = smoothstep(.46, .30, up_) * top
            d[f] += .070 * np.exp(-(x / .034) ** 2) * smoothstep(.90, .98, u) * lip_
            d[f] -= .050 * np.exp(-((x - .215) / .115) ** 2) * np.exp(-((u - .93) / .15) ** 2) * np.exp(-((up_ - .15) / .17) ** 2) * top
        return d
    lo, hi = shut_.lo.copy(), shut_.hi.copy()
    lo[2] = .0
    gaping = Shape(open_, lo, hi, .06)

    def gape(P):
        """The wedge between the lips: negative inside."""
        r, a = rs.polar(P)
        rr = np.maximum(r, .05)
        side = np.abs(P[:, 0])
        up_ = np.radians(a) * rr                                # below the upper lip
        dn = np.radians(rs.GAPE - a) * rr                       # above the lower lip
        c0 = rs.CORNER + .10 * smoothstep(.30, .10, side)       # the corner of the mouth is a round one
        return smax(-np.minimum(up_ + .012, dn + .012), c0 - r, .16)

    def hollow(P):
        """Room for the tongue and the dark behind it."""
        r, a = rs.polar(P)
        rr = np.maximum(r, .05)
        x = np.abs(P[:, 0])
        rc = r * rs.longer(r, smoothstep(.1, .8, a / rs.GAPE))
        half = .270 - .10 * smoothstep(.55, .95, rc / rs.JAW_L) * (1 + .5 * smoothstep(0, rs.GAPE, a)) - .08 * smoothstep(.96, 1.08, rc / rs.JAW_L)
        arch = np.sqrt(np.maximum(1 - (x / np.maximum(half, .02)) ** 2, 0))
        up_ = np.radians(a) * rr + .15 * arch
        dn = np.radians(rs.GAPE - a) * rr + .10 * arch
        d = smax(-np.minimum(up_, dn), x - half, .05)
        d = smax(d, .30 - r, .10)
        return smax(d, rc - 1.03 * rs.JAW_L, .06)
    mouth = Shape(lambda P: smax(smax(gaping(P), -gape(P), .035), -hollow(P), .030), lo, hi, .06)
    # ---- legs
    shapes, owner, legs = [], [], []
    paws = [mesh_field(fine, tri, rs.PAWS[k][0], rs.PAWS[k][1], .0095, .035) for k in ("Hand", "Toes")]
    for s, m in (("Left", -1), ("Right", 1)):
        A, K, C = j(s + "UpperArm"), j(s + "LowerArm"), j(s + "Hand")
        M = lambda x, y, z: V(x * m, y, z)
        arm = blend((limb([M(.66, .92, 2.30), A + M(.02, -.06, -.02), mid(A, K, .55), K], [.40, .47, .36, .235]), 0), (E(M(.84, .50, 1.72), (.26, .40, .50)), .16), (E(K + M(.02, -.13, .05), (.13, .16, .17)), .10))
        fore = limb([K, mid(K, C, .18), mid(K, C, .45), mid(K, C, .78), C, C + M(0, .16, -.11)], [.225, .250, .205, .140, .125, .125])
        fore = blend((fore, 0), (limb([mid(K, C, .1) + M(.02, -.10, -.02), mid(K, C, .5) + M(.01, -.09, -.06), mid(K, C, .85) + M(0, -.06, -.05)], [.15, .11, .06]), .08))
        H_, K_, C_, B_ = j(s + "UpperLeg"), j(s + "LowerLeg"), j(s + "Foot"), j(s + "Toes")
        thigh = blend((E(M(.84, -2.18, 2.02), (.46, .88, .82), frame(M(0, .62, -.55), M(1, 0, 0))), 0), (limb([H_, mid(H_, K_, .5) + M(.06, .04, .02), K_], [.62, .52, .27]), .14), (E(K_ + M(.02, .06, 0), (.20, .19, .24)), .10))
        back = norm(np.cross(norm(C_ - K_), V(1, 0, 0)))
        back = back if back[1] < 0 or back[2] < 0 else -back
        shin = blend((limb([K_, mid(K_, C_, .20), mid(K_, C_, .52), mid(K_, C_, .84), C_], [.245, .275, .190, .112, .112]), 0), (limb([mid(K_, C_, .22) + back * .10, mid(K_, C_, .62) + back * .13, C_ + back * .055], [.17, .075, .055]), .05), (E(C_ + M(0, -.055, .015), (.105, .115, .110)), .04))
        foot = squeezed([C_, mid(C_, B_, .45), B_, B_ + M(.0, .22, -.02)], [.115, .122, .135, .10], V(0, .55, .83), 1.22)
        for sh, bn in ((arm, "UpperArm"), (fore, "LowerArm"), (thigh, "UpperLeg"), (shin, "LowerLeg"), (foot, "Foot")):
            shapes.append(sh)
            owner.append(R.i[s + bn])
        for nm in ("Hand", "Toes"):
            a, b, p0, p1, sc = rs.PAWS[nm]
            g = paws[0 if nm == "Hand" else 1]
            p0, p1 = np.array(p0), np.array(p1)
            inner = (np.array(a) + .03, np.array(b) - .03)

            def f(P, g=g, p0=p0, p1=p1, sc=sc, m=m, nm=nm, a=a):
                Q = (P * [m, 1, 1] - p1) / sc + p0
                d = g(Q) * sc
                return np.maximum(d, (a[1] + (.16 if nm == "Hand" else .14) - Q[:, 1]) * sc)      # cut behind the wrist
            b0, b1 = (inner[0] - p0) * sc + p1, (inner[1] - p0) * sc + p1
            b0, b1 = np.minimum(b0 * [m, 1, 1], b1 * [m, 1, 1]), np.maximum(b0 * [m, 1, 1], b1 * [m, 1, 1])
            shapes.append(Shape(f, b0, b1, .06))
            owner.append(R.i[s + nm])
        k = len(shapes)
        legs += [(shapes[k - 7], .22), (shapes[k - 6], .10), (shapes[k - 2], .07), (shapes[k - 5], .20), (shapes[k - 4], .09), (shapes[k - 3], .05), (shapes[k - 1], .06)]
    # ---- eyes: small, wet, too far out; ears that have been in a few arguments
    eyes = []
    for k in (1, 2):
        o = rs.warp(src["co"][src["piece"] == k]).mean(0)
        m = np.sign(o[0])
        eyes.append((o + V(.012 * m, .0, .0), .188, m))
    eyes.sort(key=lambda e: e[2])
    eye = blend(*[(E(o, r), 0) for o, r, _ in eyes])
    lids = []
    for o, r, m in eyes:
        n_ = norm(V(.92 * m, .34, .16))
        long_ = norm(np.cross(n_, norm(V(.0, .52, 1) - (V(.0, .52, 1) @ n_) * n_)))       # corners of the eye: one low in front, one high behind
        F = np.stack([long_, np.cross(n_, long_), n_], -1)
        slit = E(o + n_ * .15 - V(0, 0, .012), (.196, .136, .19), F)
        lids.append((minus(E(o, r + .026), slit, .012), .045))
        q = onto(shut_, np.array([o + V(.05 * m, .40, .00), o + V(.02 * m, .20, .13), o + V(.02 * m, .0, .23), o + V(.02 * m, -.22, .24)]))      # the brow comes down in front
        rr = np.array([.050, .085, .095, .060])
        g = norm(sdf.gradient(shut_, q, .02))
        lids.append((limb(q - g * (rr * [.75, .45, .40, .60])[:, None], rr), .10))
    e1 = lambda m, x, y, z: V(x * m, y, z)
    bites = [E(e1(-1, .86, 1.85, 3.38), (.17, .34, .13)), E(e1(-1, 1.00, 1.80, 3.02), (.11, .34, .08)), E(e1(1, .62, 1.90, 3.46), (.10, .34, .13)), E(e1(1, .98, 1.80, 3.18), (.10, .34, .05))]
    # gums and the tongue
    H0, MD, MN, JL = rs.HINGE, rs.MD, rs.MN, rs.JAW_L
    low = lambda *q: rs.lower(np.array([H0 + MD * a * JL + MN * b + V(x, 0, 0) for x, a, b in q]))
    gum = blend((E(H0 + MD * JL * .985 + MN * .055, (.155, .10, .085)), 0), (E(low((0, .955, -.055))[0], (.125, .115, .095)), 0))
    tongue = squeezed(low((0, .10, -.12), (0, .34, -.05), (.012, .56, -.02), (.02, .74, -.028), (.026, .845, -.060)), [.17, .165, .150, .120, .060], rs.swing((H0 + MN)[None], rs.GAPE)[0] - H0, 1.9)
    beasty = blend((mouth, 0), *legs, *lids, (gum, .05), (tongue, .015))
    for b in bites:
        beasty = minus(beasty, b, .012)
    skin = blend((beasty, 0), (eye, .016))
    p = al.meshed(skin, h)
    co = p.co
    print("skin %d faces, z %.3f..%.3f, y %.3f..%.3f, x %.3f" % (len(p.lt), co[:, 2].min(), co[:, 2].max(), co[:, 1].min(), co[:, 1].max(), np.abs(co[:, 0]).max()))
    # ---- weights, worked out on a coarse copy
    q = sdf.mesh(skin, h=max(h, .034), name="skin") if h < .033 else p
    c = q.co
    D = np.stack([x(c) for x in shapes] + [mouth(c)], -1).argmin(1)
    own = np.array(owner + [-1])[D]
    ears = {m: (j(s + "HeadEar"), norm(t(s + "HeadEar") - j(s + "HeadEar")), R.i[s + "HeadEar"]) for s, m in (("Left", -1), ("Right", 1))}

    def split(P, lab):
        lab = np.where(own >= 0, own, lab)
        for s, m in (("Left", -1), ("Right", 1)):
            e = np.linalg.norm((P - V(.95 * m, -2.10, 1.85)) / [.62, .95, .95], axis=1)        # the haunch belongs to the leg
            lab = np.where((own < 0) & (e < 1) & (P[:, 0] * m > .55), R.i[s + "UpperLeg"], lab)
            o, ax, k = ears[m]
            lab = np.where((own < 0) & ((P - o) @ ax > .02) & (P[:, 0] * m > .40) & (P[:, 1] < 2.5) & (P[:, 1] > 1.4) & (P[:, 2] > 2.75), k, lab)
        return lab
    trunk_bones = ["Hips", "Spine", "Chest", "Neck", "Head", "RightShoulder", "LeftShoulder", "Tail1"]
    beast.grow(q, R, .17, only=trunk_bones, split=split, small={"RightHand": .35, "LeftHand": .35, "RightToes": .4, "LeftToes": .4, "RightFoot": .5, "LeftFoot": .5, "RightHeadEar": .35, "LeftHeadEar": .35, "RightLowerArm": .7, "LeftLowerArm": .7})
    g = R.i
    share = rs.jaw_share(c) * smoothstep(.02, .22, rs.polar(c)[0])
    nose = smoothstep(-.34, .02, (c - j("HeadNose")) @ rs.MD) * (1 - share)
    total = q.W[:, g["Head"]]
    q.W[:, g["HeadJaw"]] = total * share
    q.W[:, g["HeadNose"]] = total * nose * .85
    q.W[:, g["Head"]] = total - q.W[:, g["HeadJaw"]] - q.W[:, g["HeadNose"]]
    sag = .85 * np.exp(-((c[:, 1] + .75) / .62) ** 2) * smoothstep(2.05, 1.50, c[:, 2]) * smoothstep(1.0, .6, np.abs(c[:, 0]))
    trunk_w = q.W[:, [g["Hips"], g["Spine"], g["Chest"]]].sum(1)
    q.W[:, [g["Hips"], g["Spine"], g["Chest"]]] *= (1 - sag)[:, None]
    q.W[:, g["Belly"]] = sag * trunk_w
    if q is not p:
        beast.like(p, q, R, k=5)
    de = eye(co)
    p.extra["eye"] = smoothstep(.016, .004, de) * smoothstep(-.004, .006, beasty(co))
    p.extra["mouth"] = smoothstep(-.012, -.050, gaping(co))
    p.extra["tongue"] = smoothstep(.030, .010, tongue(co))
    p.extra["gum"] = smoothstep(.035, .010, gum(co))
    pw = [i for i, o in enumerate(owner) if R.names[o].endswith(("Hand", "Toes"))]
    p.extra["paw"] = smoothstep(.06, .0, np.min([shapes[i](co) for i in pw], 0))
    p.extra["bony"] = bony(co) * (np.stack([x(co) for x in shapes], -1).min(1) > .02)
    p.mat = {"color": (0.5, 0.5, 0.5)}
    return dict(rig=R, parts={"skin": p}, eyes=[(o, r) for o, r, _ in eyes])


# ================================================================ coyote
def coyote(h):
    """Adult, starved, and something has got into it. All of it built up from muscles, no model behind it."""
    import coyote_shapes as cs
    sdf.EXACT = 0.075
    cr.STEP = .011
    R = cs.rig()
    E, H, JP, HF, JW = ellipsoid, cs.H, cs.JP, cs.HF, cs.JW
    # ---- trunk: deep chest, nothing behind it
    ys = np.array([-.690, -.625, -.545, -.430, -.300, -.120, .060, .230, .370, .485, .570])
    top = np.array([1.035, 1.100, 1.140, 1.163, 1.163, 1.158, 1.164, 1.186, 1.206, 1.178, 1.110])
    bot = np.array([.965, .915, .895, .905, .898, .838, .765, .712, .702, .742, .830])
    wid = np.array([.034, .066, .088, .087, .069, .096, .126, .131, .122, .102, .066])
    cz = top - .44 * (top - bot)
    y0 = ys[0]
    trunk = Tube(V(0, y0, 1.0), (0, 1, 0), (1, 0, 0), [(y - y0, w, b, a, 0.0, -(c - 1.0), 2.1) for y, w, a, b, c in zip(ys, wid, top - cz, cz - bot, cz)], 0.03)
    # Tube's own Y = axis x X = -Z here: its front half is the belly

    def bony(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        yy = y - .30 * (z - 1.05) + .008 * np.sin(23 * z)
        rib = np.cos(2 * np.pi * (yy + .012) / .0485)
        out = .0068 * rib * smoothstep(-.20, -.12, y) * smoothstep(.36, .24, y) * smoothstep(.735, .80, z) * smoothstep(1.150, 1.085, z)
        knob = np.cos(2 * np.pi * y / .055) * .5 + .5
        out += (.0135 * knob - .003) * np.exp(-(x / .017) ** 2) * smoothstep(-.66, -.58, y) * smoothstep(.42, .30, y) * (z > 1.05)
        out += .024 * np.exp(-(np.linalg.norm(np.stack([x - .056, y + .405, z - 1.140], -1), axis=1) / .036) ** 2)           # hip bones
        out += .018 * np.exp(-(np.linalg.norm(np.stack([x - .040, y + .660, z - 1.030], -1), axis=1) / .030) ** 2)
        out -= .016 * np.exp(-(((y + .245 - .25 * (z - 1.0)) / .070) ** 2)) * smoothstep(.90, .97, z) * smoothstep(1.14, 1.07, z)     # hollow flank
        out -= .010 * np.exp(-(((x - .034) / .013) ** 2)) * smoothstep(-.50, -.36, y) * smoothstep(.28, .1, y) * (z > 1.08)              # beside the spine
        a, b = V(.058, .318, 1.190), V(.108, .500, .960)
        q = np.stack([x, y, z], -1)
        s = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        out += .0150 * np.exp(-(np.linalg.norm(q - a - s[:, None] * (b - a), axis=1) / .017) ** 2)                               # ridge of the shoulder blade
        out -= .0130 * np.exp(-(((y - .262 + .55 * (z - 1.05)) / .024) ** 2)) * smoothstep(.86, .95, z) * smoothstep(1.19, 1.12, z)
        return out

    def body_(P):
        d = trunk(P)
        k = np.abs(d) < .09
        if k.any():
            d[k] -= bony(P[k]) * smoothstep(.09, .045, np.abs(d[k]))
        return d
    body = Shape(body_, trunk.lo - .03, trunk.hi + .03, .06)
    neck = limb([V(0, .400, 1.010), V(0, .520, 1.050), V(0, .650, 1.095), V(0, .770, 1.130), V(0, .870, 1.165)], [.140, .127, .104, .090, .080])
    croup = limb([V(0, -.52, 1.075), V(0, -.62, 1.055), V(0, -.70, .985)], [.062, .050, .030])
    # ---- legs
    legs, shapes, owner = [], [], []

    def own(sh, bone, k):
        shapes.append(sh)
        owner.append(R.i[bone])
        legs.append((sh, k))

    def paw(B, s, m, nm):
        t = []
        for dx, dy, r in cs.TOES:
            b_ = B + V(dx * m, 0, 0)
            t.append((limb([B + V(dx * .55 * m, -.018, -.010), b_ + V(0, dy * .45, -.013), b_ + V(0, dy * .80, -.0265), b_ + V(.0, dy, -.040)], [r * 1.02, r * 1.12, r * 1.06, r * .72]), .0085))
        t = blend(t[0], *t[1:])
        pad = E(B + V(0, -.012, -.040), (.037, .030, .021))
        own(blend((t, 0), (pad, .012)), nm, .022)
    for s, m in (("Left", -1), ("Right", 1)):
        A = lambda x, y, z: V(x * m, y, z)
        own(blend((limb([A(.066, .350, 1.165), A(.094, .440, 1.040), A(.106, .518, .915)], [.040, .058, .052]), 0), (E(A(.092, .380, 1.050), (.036, .066, .115), frame(A(.12, .30, -.42), A(1, 0, 0))), .030)), s + "Shoulder", .038)
        own(blend((limb([A(.108, .518, .905), A(.122, .445, .790), A(.127, .368, .670)], [.054, .057, .041]), 0), (limb([A(.098, .345, .990), A(.116, .318, .840), A(.127, .318, .690)], [.050, .046, .024]), .030), (E(A(.127, .318, .672), (.017, .020, .026)), .012)), s + "UpperArm", .048)
        own(blend((limb([A(.127, .362, .665), A(.126, .372, .590), A(.119, .388, .430), A(.115, .400, .290)], [.040, .0420, .0290, .0265]), 0), (E(A(.115, .402, .295), (.0275, .0275, .040)), .022), (limb([A(.121, .338, .600), A(.116, .352, .430), A(.113, .366, .300)], [.021, .013, .012]), .012)), s + "LowerArm", .018)
        own(blend((squeezed([A(.115, .400, .290), A(.116, .418, .175), A(.118, .436, .080)], [.0265, .0250, .0290], V(0, 1, .1), 1.20), 0), (E(A(.112, .366, .272), (.013, .015, .016)), .008)), s + "Hand", .010)
        paw(A(.118, .440, .062), s, m, s + "Fingers")
        own(blend((limb([A(.082, -.500, 1.010), A(.106, -.440, .870), A(.130, -.345, .705)], [.086, .090, .047]), 0), (limb([A(.056, -.600, 1.005), A(.084, -.572, .900), A(.106, -.500, .765), A(.120, -.430, .655)], [.044, .054, .046, .030]), .050), (E(A(.132, -.312, .690), (.024, .022, .030)), .016)), s + "UpperLeg", .044)
        own(blend((limb([A(.131, -.340, .675), A(.127, -.420, .575), A(.116, -.535, .440), A(.110, -.600, .362)], [.045, .043, .0265, .0235]), 0), (limb([A(.124, -.435, .650), A(.116, -.540, .520), A(.110, -.640, .362)], [.034, .025, .0110]), .012)), s + "LowerLeg", .022)
        own(blend((squeezed([A(.110, -.606, .348), A(.110, -.592, .200), A(.110, -.574, .080)], [.0245, .0230, .0275], V(0, 1, .15), 1.16), 0), (E(A(.110, -.634, .350), (.0190, .0210, .0340)), .018)), s + "Foot", .008)
        paw(A(.110, -.572, .062), s, m, s + "Toes")
    # ---- head
    cr_ = [(E(H(0, .078, .026), (.069, .102, .062), HF), 0), (E(H(0, .030, .058), (.018, .055, .030), HF), .020)]       # skull with its crest
    two = lambda x, *a: [(-x,) + a, (x,) + a]
    head = list(cr_)
    for m in (-1, 1):
        head += [(limb([H(.060 * m, .020, -.004), H(.079 * m, .095, -.012), H(.067 * m, .172, -.006), H(.042 * m, .228, -.002)], [.024, .0220, .0185, .014]), .022),         # cheekbone
                 (E(H(.055 * m, .068, -.038), (.030, .056, .046), HF), .024), (E(H(.034 * m, .150, .050), (.026, .042, .016), HF), .018)]                                   # masseter, brow
    head.append((squeezed([H(0, .150, .012), H(0, .225, .002), H(0, .310, -.005), H(0, .396, -.009)], [.058, .0455, .0385, .0320], cs.X, 1.05), .022))
    for m in (-1, 1):
        head.append((limb([H(.0400 * m, .195, -.027), H(.0370 * m, .290, -.0280), H(.0300 * m, .365, -.0215), H(.0120 * m, .4060, -.0190)], [.0165, .0160, .0145, .0125]), .012))      # upper lips
    head.append((E(H(0, .4170, .0060), (.0262, .0195, .0205), HF), .005))
    head.append((limb([H(0, .20, .034), H(0, .29, .0245), H(0, .385, .0130)], [.012, .010, .010]), .012))                 # bridge of the nose
    skull = blend(*head)
    cuts = [(E(H(.0490 * m, .228, .024), (.010, .030, .011), HF), .014) for m in (-1, 1)]                                   # below the eyes: hollow
    cuts += [(E(H(.060 * m, .150, .036), (.010, .022, .012), HF), .010) for m in (-1, 1)]                                   # temples
    cuts += [(E(H(.0112 * m, .4370, .0040), (.0050, .0095, .0045), HF), .003) for m in (-1, 1)]                             # nostrils
    cuts += [(limb([H(.0135 * m, .4340, .0035), H(.0240 * m, .4210, .0065)], [.0030, .0020]), .002) for m in (-1, 1)]
    cuts += [(limb([H(0, .441, -.004), H(0, .432, -.022), H(0, .420, -.040)], [.0024, .0028, .0032]), .003)]                # cleft
    # snarl: the skin over the nose lies in folds
    for i, f0 in enumerate((.268, .296, .322)):
        for m in (-1, 1):
            cuts.append((limb([H(.010 * m, f0 + .012, .041 - .10 * (f0 - .25)), H(.030 * m, f0, .034 - .10 * (f0 - .25)), H(.044 * m, f0 - .018, .012)], [.0050, .0072, .0045]), .008))
    for c_, k in cuts:
        skull = minus(skull, c_, k)
    palate = limb([H(0, .130, -.046), H(0, .200, -.046), H(0, .290, -.044), H(0, .378, -.040)], [.030, .0300, .0255, .0195])
    skull = minus(skull, palate, .005)
    # lower jaw, in its own axes
    J = [(limb([JP(.045 * m, .000, .002), JP(.042 * m, .070, -.020), JP(.0325 * m, .150, -.0215), JP(.0230 * m, .240, -.0165), JP(.0110 * m, .306, -.0105)], [.026, .0290, .0235, .0180, .0155]), .014) for m in (-1, 1)]
    J.append((limb([JP(0, .110, -.034), JP(0, .200, -.0290), JP(0, .285, -.0180)], [.030, .0235, .0175]), .016))
    jaw = blend((J[0][0], 0), *J[1:])
    jaw = minus(jaw, limb([JP(0, .070, .014), JP(0, .160, .010), JP(0, .230, .0075), JP(0, .292, .0060)], [.030, .0245, .0190, .0115]), .005)
    throat = limb([JP(0, .120, -.036), JP(0, .030, -.046), V(0, .840, 1.085), V(0, .720, 1.060)], [.028, .044, .058, .072])
    gapm = lambda x, fu, fl: mid(H(x, fu, -.040), JP(x * .93, fl, .004), .5)
    corner = [(squeezed([gapm(.046 * m, .085, .012), gapm(.0445 * m, .125, .052), gapm(.0425 * m, .165, .092), gapm(.0405 * m, .186, .113)], [.024, .032, .041, .044], cs.X, 3.4), .010) for m in (-1, 1)]
    # ---- ears
    ears = []
    for m in (-1, 1):
        b, up_, op = cs.EAR[m]
        op = norm(op - op @ up_ * up_)
        ax = np.cross(op, up_)
        EF = np.stack([ax, op, up_], -1)

        def ear(P, b=b, EF=EF):
            q = (P - b) @ EF
            a = q[:, 2] / cs.EAR_L
            w = cs.ear_width(a)
            c_ = np.clip(np.abs(q[:, 0]) / np.maximum(w, .004), 0, 1.3)
            n_ = q[:, 1] - .040 * (1 - .55 * np.clip(a, 0, 1)) * c_ ** 2.0 + .020 * np.clip(a, 0, 1) ** 2 + .016
            d = smax(np.abs(n_) * .82 - .0068 * (1.25 - .45 * np.clip(a, 0, 1)), (np.abs(q[:, 0]) - w) * .85, .004)
            return smax(d, smax(-q[:, 2] - .03, (q[:, 2] - cs.EAR_L), .004), .004)
        e = Shape(ear, b - .115, b + V(.115, .115, .245), .03)
        if m < 0:       # somebody else wanted it too
            for a, x, r in ((.62, .62, (.026, .06, .034)), (.36, 1.02, (.022, .06, .020)), (.97, -.10, (.030, .06, .030))):
                e = minus(e, E(b + EF @ V(x * cs.EAR_W, .01, a * cs.EAR_L), r, EF), .003)
        else:
            e = minus(e, E(b + EF @ V(-1.02 * cs.EAR_W, .01, .50 * cs.EAR_L), (.014, .06, .012), EF), .003)
        ears.append((e, .010))
        shapes.append(e)
        owner.append(R.i[("Left" if m < 0 else "Right") + "HeadEar"])
    # ---- eyes
    eyes, lids = [], []
    for m in (-1, 1):
        o = H(cs.EYE[0] * m, cs.EYE[1], cs.EYE[2])
        eyes.append((o, cs.EYE_R))
        n_ = norm(HF @ V(.74 * m, .62, .16))
        l_ = HF @ norm(V(-.60 * m, .80, -.36))                          # to the inner, lower corner
        l_ = norm(l_ - l_ @ n_ * n_)
        Fr = np.stack([l_, np.cross(n_, l_), n_], -1)
        slit = E(o + n_ * .017, (.0225, .0130, .019), Fr)
        lids.append((minus(E(o, cs.EYE_R + .0042), slit, .0022), .009))
        lids.append((limb([o + HF @ V(-.0120 * m, .0260, .0060), o + HF @ V(-.0010 * m, .0100, .0185), o + HF @ V(.0050 * m, -.0120, .0205), o + HF @ V(.0060 * m, -.0320, .0120)], [.0060, .0082, .0078, .0060]), .014))
    eye = blend(*[(E(o, r), 0) for o, r in eyes])
    tail = limb([V(0, -.640, 1.045), V(0, -.700, .990), V(0, -.785, .870), V(0, -.865, .655), V(0, -.915, .420)], [.034, .029, .0235, .021, .012])
    face = blend((skull, 0), (jaw, .004), *corner, (throat, .026), *ears, *lids)
    solid = blend((body, 0), (neck, .050), (croup, .035), *legs, (tail, .020), (face, .026))
    skin = blend((solid, 0), (eye, .0025))
    p = al.meshed(skin, h)
    co = p.co
    print("skin %d faces, z %.3f..%.3f, y %.3f..%.3f, x %.3f" % (len(p.lt), co[:, 2].min(), co[:, 2].max(), co[:, 1].min(), co[:, 1].max(), np.abs(co[:, 0]).max()))
    # ---- weights
    D = np.stack([x(co) for x in shapes] + [np.minimum(body(co), neck(co)), face(co) + .004], -1).argmin(1)
    own_ = np.array(owner + [-1, -2])[D]
    f, u = (co - cs.O) @ cs.F, (co - cs.O) @ cs.U
    dj, ds = jaw(co), skull(co)

    def split(P, lab):
        lab = np.where(own_ >= 0, own_, lab)
        return np.where((own_ == -2) & (f > .0), np.where((dj < ds) & (f > .02), R.i["HeadJaw"], R.i["Head"]), lab)
    free = [n for n in R.names if n not in ("HeadTongue",) and not n.startswith(("LeftHeadEar", "RightHeadEar"))]
    small = {"HeadJaw": .45, "RightHand": .5, "LeftHand": .5, "RightFoot": .5, "LeftFoot": .5, "RightFingers": .4, "LeftFingers": .4, "RightToes": .4, "LeftToes": .4, "RightHeadEar": .45, "LeftHeadEar": .45, "RightLowerArm": .7, "LeftLowerArm": .7, "RightLowerLeg": .7, "LeftLowerLeg": .7}
    beast.grow(p, R, .040, only=free, split=split, small=small)
    # between the jaws the skin stretches evenly; the teeth's edge follows one of them only
    p.extra["eye"] = smoothstep(.004, .0008, eye(co)) * smoothstep(-.0008, .0015, solid(co))
    inside = np.minimum(np.abs(palate(co)), 9)
    p.extra["mouth"] = smoothstep(.007, .002, np.minimum(palate(co), limb([JP(0, .070, .014), JP(0, .160, .010), JP(0, .230, .0075), JP(0, .292, .0060)], [.030, .0245, .0190, .0115])(co)))
    p.extra["ear"] = smoothstep(.012, .002, np.min([e(co) for e, _ in ears], 0))
    pw = [i for i, o in enumerate(owner) if R.names[o].endswith(("Fingers", "Toes"))]
    p.extra["paw"] = smoothstep(.016, .0, np.min([shapes[i](co) for i in pw], 0))
    p.extra["bony"] = bony(co) * (np.stack([x(co) for x in shapes], -1).min(1) > .008)
    p.mat = {"color": (0.5, 0.5, 0.5)}
    return dict(rig=R, parts={"skin": p}, eyes=eyes)


# ================================================================ fly
FLY_LEGS = {"Arm": ("Hips", V(.095, .205, .405), V(.250, .345, .400), V(.292, .432, .190), V(.310, .520, .040), (.035, .025, .02)),
            "Mid": ("Hips", V(.115, .080, .385), V(.335, .070, .405), V(.445, .035, .185), V(.510, -.005, .030), (.035, .025, .02)),
            "Leg": ("Hips", V(.105, -.040, .385), V(.300, -.225, .410), V(.372, -.400, .195), V(.412, -.560, .040), (.035, .025, .02))}
FLY_COXA = {"Arm": V(.046, .165, .462), "Mid": V(.052, .068, .440), "Leg": V(.050, -.030, .440)}


def rig_fly():
    import fly_shapes as fs
    A = V
    b = [("Hips", None, A(0, .160, .550), A(0, -.100, .550), .17), ("Abdomen", "Hips", A(0, -.130, .545), A(0, -.520, .460), .17), ("Head", "Hips", A(0, .315, .545), A(0, .490, .520), .12), ("HeadProboscis", "Head", A(0, .415, .425), A(0, .455, .245), .04)]
    for k in (1, 2, 3):
        b += beast.both([("RightWing%d" % k, "Hips", fs.HINGE, fs.wing_point(k, 1.0, 0.0), .03)])
    pa = fs.PAPER
    b += [("Paper1", "Abdomen", pa[0], pa[1], .05), ("Paper2", "Paper1", pa[1], pa[2], .05), ("Paper3", "Paper2", pa[2], pa[3], .05)]
    return beast.Rig(b + insect_legs(FLY_LEGS))


def fly(h):
    """Calliphora: it has been in this kitchen all summer, and it has been everywhere before that."""
    import fly_shapes as fs
    sdf.EXACT = 0.07
    R = rig_fly()
    E, j, t = ellipsoid, R.j, R.t
    # ---- thorax: a barrel full of muscle, with a seam across it and a shield behind
    th = blend((E((0, .045, .552), (.186, .212, .180)), 0), (E((0, .118, .578), (.170, .135, .155)), .060), *[(x, .045) for x in pair(lambda s, m: E((.120 * m, .035, .470), (.078, .150, .100)))], (E((0, .062, .432), (.100, .160, .082)), .050))

    def notum(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        up = smoothstep(.575, .635, z)
        d = -.0085 * np.exp(-((y - .030 - .22 * x) / .0085) ** 2) * smoothstep(.030, .070, x) * up                   # the seam: open in the middle
        d = d - .0060 * np.exp(-((x - .128 - .05 * (y - .05)) / .010) ** 2) * smoothstep(.24, .18, y) * up             # and along the edge
        d = d + .0040 * np.exp(-((x - .062) / .020) ** 2) * up * smoothstep(.27, .20, y)                               # two low ridges
        low = smoothstep(.600, .560, z)
        d = d - .0080 * np.exp(-((y - .105 + .12 * (z - .5)) / .008) ** 2) * low * (x > .07) - .0070 * np.exp(-((y + .012 - .10 * (z - .5)) / .008) ** 2) * low * (x > .07)
        d = d - .0060 * np.exp(-((z - .520 - .15 * (y - .05)) / .008) ** 2) * low * (x > .09)
        return d + .0009 * nz.fbm(P, 24, 3, .55, 1301)
    th = cr.displaced(th, notum, .016)
    scut = E((0, -.168, .640), (.104, .084, .055), frame([0, 1, .10], [1, 0, 0]))
    waist = blend((E((0, -.120, .545), (.105, .066, .100)), 0), (cone((0, -.120, .540), (0, -.185, .535), .070, .072), .030))
    chest = blend((th, 0), (waist, .035), (scut, .009))
    # ---- wing roots and what holds the balance
    root = blend(*[(E((.166 * m, .092, .662), (.040, .062, .032), frame([.1 * m, 1, 0], [1, 0, .4 * m])), 0) for m in (-1, 1)], *[(E((.180 * m, .030, .652), (.026, .034, .022)), .012) for m in (-1, 1)])
    halt = [(limb([(.138 * m, -.098, .528), (.170 * m, -.128, .520), (.198 * m, -.150, .505)], [.0085, .0060, .0065]), E((.207 * m, -.158, .499), (.0200, .0170, .0150))) for m in (-1, 1)]
    # ---- hind body: four rings of blued steel
    z0 = .535
    rows = [(-.120, .062, .055, .066, .537), (-.165, .132, .108, .118, .536), (-.230, .192, .150, .150, .532), (-.315, .213, .166, .162, .523), (-.400, .194, .148, .144, .507), (-.468, .140, .104, .106, .488), (-.512, .078, .058, .062, .472), (-.538, .030, .024, .026, .462)]
    ab = Tube(V(0, -.120, z0), (0, -1, 0), (1, 0, 0), [(-.120 - y, w, u, d, 0, z - z0, 2.0) for y, w, u, d, z in rows], .012)

    def tergites(P):
        f, on, k = fs.ring(P)
        back = smoothstep(.47, .52, P[:, 2] - .16 * (P[:, 1] + .3))
        d = on * (.0085 * f ** 1.5 * smoothstep(1.0, .93, f) - .0030) * back
        d = d - .0060 * np.exp(-((P[:, 2] - .455 - .10 * (P[:, 1] + .30)) / .010) ** 2) * on                             # where the plates end below
        return d + .0010 * nz.fbm(P, 30, 3, .55, 1302)
    ab = cr.displaced(ab, tergites, .018)
    # ---- head: two eyes with a face between them
    cap = E((0, .372, .548), (.182, .078, .158))
    front = blend((E((0, .418, .528), (.090, .072, .128)), 0), *[(E((.066 * m, .420, .436), (.046, .062, .052)), .022) for m in (-1, 1)], (E((0, .452, .455), (.052, .036, .030)), .016))
    front = minus(front, blend(*[(E((.024 * m, .506, .545), (.026, .030, .070)), 0 if m < 0 else .004) for m in (-1, 1)]), .010)            # the grooves where the feelers lie
    skull = blend((cap, 0), (front, .024), (E((0, .400, .660), (.050, .060, .034)), .020))
    eyes = [E((.116 * m, .392, .564), (.094, .100, .148), frame([.42 * m, 1, .02], [1, -.42 * m, 0])) for m in (-1, 1)]
    eye = blend((eyes[0], 0), (eyes[1], 0))
    ocelli = blend(*[(E(p, .0085), 0) for p in ((0, .418, .696), (.013, .398, .698), (-.013, .398, .698))])
    feel = pair(lambda s, m: [(limb([(.016 * m, .478, .622), (.020 * m, .500, .606), (.023 * m, .510, .588)], [.0095, .0125, .0125]), 0), (limb([(.0235 * m, .512, .580), (.0270 * m, .516, .545), (.0285 * m, .509, .498)], [.0135, .0170, .0125]), .0018)])
    feelers = blend((feel[0][0], 0), *[(a, k if i % 2 else 0) for i, (a, k) in enumerate(feel[1:], 1)])
    neck = cone((0, .235, .555), (0, .335, .550), .066, .062)
    # ---- the thing it eats with
    rost = blend((cone((0, .408, .440), (0, .432, .352), .054, .036), 0), (limb([(0, .432, .352), (0, .449, .305), (0, .452, .262)], [.0355, .0310, .0285]), .008))
    lips = blend(*[(E((.027 * m, .460, .243), (.034, .052, .024), frame([.10 * m, 1, .16], [1, 0, .35 * m])), 0 if m < 0 else .003) for m in (-1, 1)])
    palps = [limb([(.030 * m, .446, .385), (.037 * m, .480, .364), (.041 * m, .506, .334)], [.0075, .0085, .0115]) for m in (-1, 1)]
    prob = blend((rost, 0), (lips, .006), *[(p, .004) for p in palps])
    # ---- legs
    shapes, owner, legs = [], [], []
    for s, m in (("Left", -1), ("Right", 1)):
        for nm, u_, l_, f_ in INSECT:
            A, K, C, P_, C0 = j(s + u_), j(s + l_), j(s + f_), t(s + f_), FLY_COXA[nm] * [m, 1, 1]
            k = {"Arm": .96, "Mid": .98, "Leg": 1.06}[nm]
            e1, e2, e3 = norm(K - A), norm(C - K), norm(P_ - C)
            n_ = norm(np.cross(e1, e2))
            o1, o2 = np.cross(n_, e1), np.cross(n_, e2)
            o1 = o1 if o1[2] > 0 else -o1
            o2 = o2 if o2 @ o1 > 0 else -o2
            ax = norm(A - C0)
            coxa = blend((E(mid(C0, A, .42), (.036 * k, .5 * np.linalg.norm(A - C0) + .026, .034 * k), frame(ax, norm(np.cross([0, 0, 1.0], ax)))), 0), (E(A, .0255 * k), .010))
            femur = blend((limb([A, mid(A, K, .25) + o1 * .003, mid(A, K, .60) + o1 * .005, mid(A, K, .90), K], np.array([.0235, .0350, .0355, .0230, .0185]) * k), 0), (E(A + e1 * .006, .0245 * k), .006))
            tibia = blend((limb([K, mid(K, C, .15) + o2 * .003, mid(K, C, .60) + o2 * .002, C], np.array([.0165, .0185, .0190, .0175]) * k), 0), (E(C - e2 * .006, .0195 * k), .005))
            q = np.array([0, .44, .60, .73, .84, .97])
            joints = [mid(C, P_, x) + o2 * .010 * np.sin(np.pi * x) for x in q]
            foot = [(cone(a + (b - a) * .10, b, .0098 * k, .0136 * k), .0018) for a, b in zip(joints[:-1], joints[1:])]
            foot += [(E(C + e3 * .008, .0140 * k), .003), (E(P_ - e3 * .004, (.0165, .0150, .0120), frame(e3, n_)), .003)]
            foot = blend(*foot)
            for sh, bn in ((coxa, "Hips"), (femur, s + u_), (tibia, s + l_), (foot, s + f_)):
                shapes.append(sh)
                owner.append(R.i[bn])
            legs.append((blend((coxa, 0), (femur, .005), (tibia, .003), (foot, .003)), .010))
    trunk = blend((chest, 0), (root, .010), *[(blend((a, 0), (b, .003)), .006) for a, b in halt], *legs)
    hind = ab
    face = blend((skull, 0), (feelers, .0025), (ocelli, .002))
    body = blend((trunk, 0), (hind, .012), (neck, .020), (face, .006), (prob, .008))

    def rough(P):
        return .0007 * nz.fbm(P, 60, 2, .5, 1303)
    shell = Shape(lambda P: body(P) - rough(P), body.lo, body.hi, body.m)
    skin = blend((shell, 0), (eye, .0018))
    p = al.meshed(skin, h)
    co = p.co
    print("skin %d faces, z %.3f..%.3f, y %.3f..%.3f, x %.3f" % (len(p.lt), co[:, 2].min(), co[:, 2].max(), co[:, 1].min(), co[:, 1].max(), np.abs(co[:, 0]).max()))
    de = eye(co)
    dh = np.minimum.reduce([np.minimum(a(co), b(co)) for a, b in halt])
    D = np.stack([x(co) for x in shapes] + [np.minimum(chest(co), np.minimum(root(co), dh)), hind(co), np.minimum(np.minimum(face(co), de), neck(co) + .004), prob(co)], -1).argmin(1)

    def split(P, lab):
        return np.array(owner + [R.i[k] for k in ("Hips", "Abdomen", "Head", "HeadProboscis")])[D]
    beast.grow(p, R, .013, only=[n for n in R.names if "Wing" not in n and "Paper" not in n], split=split, small={"Hips": 1.4, "Abdomen": 1.2, "HeadProboscis": .8})
    at = lambda sh, a, b: smoothstep(b, a, sh(co))
    p.extra["eye"] = at(eye, .0008, .0030) * smoothstep(-.001, .0015, body(co))
    p.extra["limb"] = np.isin(D, [i for i in range(len(shapes)) if i % 4]).astype(float)
    p.extra["feeler"] = at(feelers, .0005, .0030)
    p.extra["ocelli"] = at(ocelli, .0005, .0025)
    p.extra["lips"] = at(lips, .0010, .0060)
    p.extra["prob"] = (D == len(shapes) + 3).astype(float)
    p.extra["halt"] = smoothstep(.0035, .0005, dh)
    p.extra["scut"] = at(scut, .0010, .0040) * smoothstep(-.002, .003, th(co))
    p.extra["root"] = at(root, .0010, .0060)
    p.mat = {"color": (0.5, 0.5, 0.5)}
    return dict(rig=R, parts={"skin": p})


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


GRID = {"skitterer": 2.8, "spitter": 5.0, "spider": 4.5, "coyote": 4.6, "rat": 18.0}      # mm, what the finished ones were cut out of; all others 3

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
        al.CROP = (b[:3], b[3:], [(float(v[0]), [float(x) for x in v[1].split(",")], float(v[2]), float(v[3]), float(v[4])) for v in vs])
        del a[i:]
    lk = "--look" in a
    a = [x for x in a if not x.startswith("--")]
    for i in a:
        tt = time.time()
        d = globals()[i](h or GRID.get(i, 3.0) / 1000)
        pickle.dump(d, open(WORK / ("sculpt_%s.pkl" % i), "wb"), protocol=4)
        print(i, "sculpted in %.0fs" % (time.time() - tt))
        if lk:
            look(d, WORK / ("sculpt_%s.png" % i))
