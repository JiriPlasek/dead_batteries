"""Big Earl, step 2 (venv): the sculpt. Every body is a distance field in the statue pose; painting asks the same fields
which texel belongs to what.   python earl_sculpt.py [h in mm] [body ...]   ->  .cache/work/earl_high.pkl"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import earl_rig as rig
from earl_rig import SIDES, SP, SR
from lib.common import *  # noqa
from lib import noise as nz
from lib import sdf
from lib.sdf import Shape, Tube, blend, box, chain, cone, ellipsoid, minus, smax, smin, torus

V = lambda *a: np.array(a, float)
B = {}      # finished bodies: name -> Shape
C = {}      # components that painting asks for: name -> Shape or function
_grid = {}


def placed(shape, R, o):
    """A shape modelled in its own frame (columns of R = its axes) put at o."""
    c, e = 0.5 * (shape.lo + shape.hi), 0.5 * (shape.hi - shape.lo)
    m = np.asarray(o) + R @ c
    e = np.abs(R) @ e
    return Shape(lambda P: shape((P - o) @ R), m - e, m + e, shape.m)


def band(base, zc, half, out, rnd=0.004, lo=None, hi=None):
    """A strap lying on a surface: zc(P) gives its height, half its half width, out how far it stands off."""
    def f(P):
        a = base(P) - out + rnd
        b = np.abs(P[:, 2] - zc(P)) - half + rnd
        return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - rnd
    return Shape(f, lo, hi, 0.03)


def ridge(x):
    """Rounded folds with sharp valleys, 0..1."""
    return np.abs(np.sin(x))


def fold(P, along, freq, seed, stretch=.24, lo=.30, hi=1.0):
    """Irregular moulded creases that run in the direction `along` ((3,) or (n,3)); 0..1."""
    d = norm(np.broadcast_to(np.asarray(along, float), P.shape))
    q = nz.warp(P, 5.5, .012, seed + 1, 1)
    q = q - np.sum(q * d, -1, keepdims=True) * d * (1 - stretch)
    return smoothstep(lo, hi, nz.ridged(q, freq * .78, 1, .42, seed)) * smoothstep(-.55, .05, nz.fbm(P, 7, 2, .5, seed + 3))


# ================================================================ shirt and jeans
def trunk():
    def shirt_folds(P, a, z):
        # bloused over the belt, pulled across the chest
        x = np.abs(P[:, 0])
        w = smoothstep(1.060, 0.960, z)
        up = np.stack([.55 * np.sign(P[:, 0]) * smoothstep(0, .1, x), 0 * x, 1 + 0 * x], -1)
        d = .0085 * fold(P, up, 15, 5) * w
        side = smoothstep(.085, .17, x) * smoothstep(1.00, 1.09, z) * smoothstep(1.27, 1.19, z)
        dg = np.stack([-np.sign(P[:, 0]), 0 * x, .75 + 0 * x], -1)
        d += .0070 * fold(P, dg, 15, 15) * side
        bk = smoothstep(.02, -.06, P[:, 1]) * smoothstep(1.00, 1.10, z) * smoothstep(1.26, 1.16, z) * (1 - .6 * side)
        dg = np.stack([np.sign(P[:, 0]), 0 * x, .55 + 0 * x], -1)
        return d + .0060 * fold(P, dg, 13, 25) * bk
    Z = V(0, 0, 0)
    torso = Tube(Z, (0, 0, 1), (1, 0, 0), [
        (0.890, .158, .112, .104, 0, 0, 2.3), (0.925, .164, .128, .107, 0, 0, 2.3), (0.955, .173, .143, .110, 0, 0, 2.3), (1.00, .176, .147, .110, 0, 0, 2.3),
        (1.06, .187, .147, .115, 0, 0, 2.35), (1.12, .204, .147, .124, 0, 0, 2.4), (1.18, .219, .145, .133, 0, 0, 2.45), (1.235, .222, .136, .137, 0, 0, 2.45),
        (1.285, .198, .116, .130, 0, 0, 2.3), (1.325, .142, .092, .110, 0, -0.004, 2.1), (1.36, .092, .076, .088, 0, -0.008, 2.0), (1.395, .070, .064, .070, 0, -0.010, 2.0)],
        0.012, shirt_folds)
    it = [(torso, 0)]
    for _, sg, _x in SIDES:
        it += [(ellipsoid((sg * .083, .082, 1.205), (.095, .068, .078)), .045), (ellipsoid((sg * .222, -.004, 1.291), (.082, .084, .089)), .050),
               (cone((sg * .045, -.022, 1.372), (sg * .170, -.012, 1.325), .044, .052), .05)]
    shirt = blend(*it)
    C["shirt"] = shirt

    def seat(P, a, z):
        x = np.abs(P[:, 0])
        fr = smoothstep(.02, .07, P[:, 1]) * smoothstep(.875, .80, z) * smoothstep(.004, .03, x)
        dg = np.stack([np.sign(P[:, 0]), 0 * x, .62 + 0 * x], -1)
        d = .0060 * fold(P, dg, 17, 35) * fr
        bk = smoothstep(-.03, -.08, P[:, 1]) * smoothstep(.805, .765, z)
        return d + .0065 * fold(P, np.stack([np.sign(P[:, 0]), 0 * x, -.25 + 0 * x], -1), 19, 45) * bk
    hips = Tube(Z, (0, 0, 1), (1, 0, 0), [(0.742, .160, .088, .100, 0, -0.004, 2.4), (0.775, .179, .104, .118, 0, -0.004, 2.4), (0.81, .186, .111, .126, 0, -0.003, 2.4),
                                          (0.85, .181, .114, .122, 0, -0.002, 2.35), (0.895, .168, .115, .110, 0, 0, 2.3), (0.945, .162, .116, .104, 0, 0, 2.3)], 0.030, seat)
    it = [(hips, 0)]
    legs = {}
    for s, sg, x in SIDES:
        H, K, A = SP[s + "UpperLeg"], SP[s + "LowerLeg"], SP[s + "Foot"]
        ax = norm(K - H)
        L = np.linalg.norm(K - H)

        def folds(P, a, t, sg=sg, L=L):
            o = 0 * t
            bk = smoothstep(.03, -.03, P[:, 1])
            kn = np.exp(-((t - L) / .060) ** 2)
            d = .0085 * fold(P, np.stack([1 + o, o, .30 * sg + o], -1), 17, 55 + 7 * (sg > 0)) * kn * (.50 + .60 * bk)
            up = smoothstep(.19, .05, t) * smoothstep(.02, .07, P[:, 1])
            d += .0065 * fold(P, np.stack([sg + o, o, -.80 + o], -1), 16, 75 + 7 * (sg > 0)) * up
            mid = np.exp(-((t - .205) / .055) ** 2)
            return d + .0050 * fold(P, np.stack([sg + o, o, .9 + o], -1), 13, 85 + 7 * (sg > 0)) * mid
        leg = Tube(H, ax, (1, 0, 0), [(-0.045, .094, .092, .098, 0, 0, 2.15), (0.03, .101, .100, .105, 0, 0, 2.15), (0.12, .096, .097, .100, 0, 0, 2.1), (0.22, .086, .088, .089, 0, 0, 2.1),
                                      (0.30, .079, .081, .080, 0, 0, 2.1), (L, .078, .082, .077, 0, 0, 2.1), (L + 0.045, .072, .074, .072, 0, 0, 2.05), (L + 0.095, .067, .068, .068, 0, -0.004, 2)], 0.02, folds)
        legs[x] = leg
        it += [(leg, .022), (ellipsoid((sg * .078, -.082, .812), (.088, .062, .080)), .035)]
    jeans = blend(*it)
    C["jeans"], C["legs"] = jeans, legs
    core = blend((shirt, 0), (jeans, 0))
    lo, hi = V(-.26, -.20, .77), V(.26, .20, .97)
    hipcore = blend((Tube(Z, (0, 0, 1), (1, 0, 0), [(0.70, .165, .095, .108, 0, -0.004, 2.4), (0.775, .181, .108, .121, 0, -0.004, 2.4), (0.81, .187, .114, .129, 0, -0.003, 2.4), (0.85, .182, .117, .125, 0, -0.002, 2.35),
                                                    (0.895, .170, .122, .113, 0, 0, 2.3), (0.93, .166, .129, .110, 0, 0, 2.3), (0.99, .170, .138, .110, 0, 0, 2.3)], 0.01), 0),
                    (ellipsoid((.078, -.082, .812), (.088, .062, .080)), .035), (ellipsoid((-.078, -.082, .812), (.088, .062, .080)), .035))
    belt = band(hipcore, lambda P: 0.918 + 0 * P[:, 0], 0.0205, 0.0100, 0.0045, lo, hi)
    gun = band(hipcore, gunbelt_z, 0.0215, 0.0190, 0.0050, lo, hi)
    C["belt"], C["gunbelt"], C["hipcore"] = belt, gun, hipcore
    # buckle: a slab the size of a dinner plate
    by = -float(_ray(hipcore, V(0, .3, .918), V(0, -1, 0))) + .3
    bk = blend((ellipsoid((0, by - .012, .918), (.0500, .0265, .0365)), 0))
    plate = Shape(lambda P: smax(((np.abs(P[:, 0]) / .052) ** 3.2 + (np.abs(P[:, 2] - .918) / .0365) ** 3.2 + 1e-9) ** (1 / 3.2) * .040 - .040, np.abs(P[:, 1] - by - .009 + 1.6 * P[:, 0] ** 2) - .0085, .006),
                  V(-.06, by - .03, .875), V(.06, by + .03, .962), .03)
    C["buckle"] = plate
    # cartridges on the gun belt, everywhere but under holster and buckle
    bl = []
    for a in np.arange(-150, 232, 6.6):
        an = np.radians(a)
        dr = V(np.sin(an), np.cos(an), 0)
        if abs(((a + 180) % 360) - 180) < 24 or 58 < a < 122:
            continue
        z0 = 0.86
        for _ in range(3):
            r = 0.4 - _ray(hipcore, V(dr[0] * .4, dr[1] * .4, z0), -dr)
            z0 = float(gunbelt_z(V(dr[0] * r, dr[1] * r, 0)[None])[0])
        o = dr * (r + .0185) + V(0, 0, z0)
        bl.append((cone(o - V(0, 0, .016), o + V(0, 0, .013), .0063, .0063), 0))
        bl.append((cone(o + V(0, 0, .013), o + V(0, 0, .0265), .0052, .0022), 0))
    bullets = blend(*bl)
    C["bullets"] = bullets
    o = V(0, 0, 0)
    gb = V(0, 0, 0)
    y1 = .4 - _ray(hipcore, V(0.0, .4, float(gunbelt_z(o[None])[0])), V(0, -1, 0))
    g2 = box((0.0, y1 + .020, float(gunbelt_z(o[None])[0])), (.026, .0065, .0275), .005)
    C["gunbuckle"] = g2
    hol = holster()
    B["trunk"] = blend((core, 0), (belt, 0), (gun, 0), (plate, 0), (bullets, 0), (g2, 0))
    B["holster"] = hol
    C["core"] = core


def gunbelt_z(P):
    return 0.853 - 0.20 * P[:, 0] - 0.012 * smoothstep(0.02, 0.12, P[:, 1])


def _ray(f, o, d, tmax=0.5):
    """Distance to the first crossing."""
    t = np.linspace(0, tmax, 1500)
    v = f(o + t[:, None] * d)
    i = np.argmax(v < 0)
    return t[i - 1] + (t[i] - t[i - 1]) * v[i - 1] / (v[i - 1] - v[i] + 1e-12)


# where the revolver sits: R columns = right, muzzle, up of the gun
GUN_AXIS = norm(V(0.03, 0.10, -1.0))
GUN_AT = V(0.2235, 0.004, 0.836)


def gun_frame():
    y = GUN_AXIS
    z = norm(V(0.06, 1.0, 0.0) - (V(0.06, 1.0, 0.0) @ y) * y)  # sights to the front: grip sticks out backwards
    return np.stack([np.cross(y, z), y, z], -1), GUN_AT


def holster():
    R, o = gun_frame()
    ax = GUN_AXIS
    body = Tube(o - ax * 0.006, ax, (1, 0, 0), [(0.0, .0300, .052, .056, 0, 0, 2.4), (0.05, .0295, .049, .050, 0, 0, 2.4), (0.12, .0270, .040, .041, 0, .002, 2.4), (0.19, .0240, .032, .032, 0, .003, 2.3),
                                                (0.225, .0220, .028, .028, 0, .004, 2.2)], 0.012)
    skirt = Shape(lambda P: smax(box((.1945, -.004, .748), (.0065, .072, .096), .006)(P), ((np.abs(P[:, 1] + .004) / .072) ** 4 + (np.abs(P[:, 2] - .748) / .096) ** 4 + 1e-9) ** .25 * .07 - .07, .004), V(.17, -.09, .64), V(.21, .08, .86), .03)
    ring = lambda t, w, out: Shape(lambda P: smax(body(P) - out, np.abs((P - o) @ ax - t) - w, .003), body.lo - out, body.hi + out, .03)
    top = ring(0.010, .011, .0045)
    l1, l2 = ring(.062, .010, .0055), ring(.128, .010, .0055)
    C["holster"] = blend((body, 0), (skirt, .008))
    C["holster_loops"] = blend((l1, 0), (l2, 0), (top, 0))
    C["holster_body"] = body
    hang = box((.200, -.004, .826), (.010, .040, .034), .008)
    C["holster_hang"] = hang
    solid = blend((C["holster"], 0), (C["holster_loops"], 0), (hang, .004))
    # the mouth is open: there is a gun in it
    cav = Tube(o - ax * 0.03, ax, (1, 0, 0), [(0.0, .0225, .044, .048, 0, 0, 2.4), (0.075, .0215, .040, .042, 0, 0, 2.4), (0.085, .018, .034, .034, 0, 0, 2.4)], 0.004)
    C["holster_mouth"] = cav
    return minus(solid, cav, .002)


# ================================================================ boots
def foot_frame(s):
    """Right, forward, up and the point on the ground below the ankle."""
    t = rig.SR[s + "Toes"][:, 1] * [1, 1, 0]
    t = norm(t)
    r = np.cross(t, [0, 0, 1.0])
    return np.stack([r, t, V(0, 0, 1)], -1), SP[s + "Foot"] * [1, 1, 0]


def sole2d(x, y):
    """Outline of the sole, metres from the edge. sg-free: x towards the little toe."""
    a = _cone2(x, y, (0.0, -0.046), (0.001, 0.012), .0405, .0335)
    b = _cone2(x, y, (0.001, 0.012), (0.004, 0.092), .0335, .0565)
    c = _cone2(x, y, (0.004, 0.092), (-0.004, 0.166), .0565, .0290)
    return smin(smin(a, b, .02), c, .02)


def _cone2(x, y, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.hypot(*d)
    d = d / L
    t = np.clip((x - a[0]) * d[0] + (y - a[1]) * d[1], 0, L)
    return np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]) - (ra + (rb - ra) * t / L)


def sole_z(y):
    """Middle height of the sole: flat under the ball, over the arch up to the heel, toe a little up."""
    return 0.0075 + 0.0310 * smoothstep(0.058, -0.012, y) + 0.012 * np.maximum(y - 0.105, 0) ** 2 / 0.0081


def boots():
    for s, sg, x in SIDES:
        R, o = foot_frame(s)
        flip = np.diag([sg, 1, 1.0])
        K = SP[s + "LowerLeg"]
        up = R.T @ norm(K - SP[s + "Foot"])  # shin direction in the boot's frame
        A = V(0, 0.002, 0.095)

        def creases(P, a, t):
            w = np.exp(-((t - .050) / .042) ** 2)
            d = .0085 * fold(P, (1, .35, .22), 24, 95 + 5 * (sg > 0)) * w
            w2 = smoothstep(.10, .16, t) * smoothstep(.34, .27, t)
            return d + .0030 * fold(P, (.5, 1, -.45), 9, 105 + 5 * (sg > 0)) * w2
        base = A - up * 0.02
        shaft = Tube(base, up, (1, 0, 0), [(0.0, .052, .057, .054, 0, 0, 2.05), (0.05, .0535, .060, .056, 0, 0, 2.05), (0.10, .058, .063, .063, 0, -.002, 2.05), (0.17, .068, .071, .078, 0, -.004, 2.05),
                                           (0.24, .0775, .080, .086, 0, -.003, 2.05), (0.31, .0835, .087, .088, 0, 0, 2.05), (0.375, .0880, .092, .091, 0, .002, 2.05)], 0.004, creases)
        foot = blend((ellipsoid((0, -.040, .084), (.0425, .0455, .056)), 0), (cone((0, .004, .100), (0, .078, .058), .049, .043), .03), (ellipsoid((.003, .098, .045), (.0530, .064, .0365)), .03),
                     (ellipsoid((-.003, .150, .036), (.0350, .046, .0255)), .028), (cone((0, -.02, .14), (0, -.01, .10), .050, .050), .03))

        def upper(P):
            d = np.minimum(1, 1) * smin(foot(P), shaft(P), .028)
            # vamp wrinkles where the boot bends
            d = d - .0052 * fold(P, (1, .1, .1), 26, 115, .20) * np.exp(-((P[:, 1] - .068) / .026) ** 2) * smoothstep(.040, .062, P[:, 2])
            return smax(d, sole_z(P[:, 1]) + .004 - P[:, 2], .004)
        lo, hi = V(-.12, -.10, 0), V(.12, .205, .50)
        up_s = Shape(upper, lo, hi, .04)

        def sole(P):
            a = sole2d(P[:, 0], P[:, 1]) + .003
            b = np.abs(P[:, 2] - sole_z(P[:, 1])) - .0068 + .003
            return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - .003
        sole_s = Shape(sole, V(-.07, -.095, -.002), V(.07, .20, .06), .03)
        heel = Tube((0, 0, 0), (0, 0, 1), (1, 0, 0), [(0.0, .0325, .0300, .0320, 0, -.0400, 2.6), (0.018, .0345, .0325, .0355, 0, -.0425, 2.6), (0.037, .0390, .0370, .0400, 0, -.0465, 2.5)], .003)
        welt = Shape(lambda P: smax(sole2d(P[:, 0], P[:, 1]) + .0015, np.abs(P[:, 2] - sole_z(P[:, 1]) - .0085) - .0028, .002), sole_s.lo, sole_s.hi + .01, .03)
        # spur: strap round the heel, shank, rowel
        sc = V(0, -.028, .083)
        strap = Shape(lambda P: smax(up_s(P) - .0055, np.abs((P[:, 2] - .083) + 0.10 * (P[:, 1] - 0.0)) - .0085, .003), V(-.07, -.10, .05), V(.07, .09, .115), .03)
        shank = chain([V(0, -.080, .089), V(0, -.108, .090), V(0, -.128, .083)], [.0075, .0058, .0052], .004)
        rc = V(0, -.1370, .0800)

        def rowel(P):
            q = P - rc
            r = np.hypot(q[:, 1], q[:, 2])
            a = np.arctan2(q[:, 2], q[:, 1])
            k = np.pi / 8
            m = np.abs((a + k) % (2 * k) - k)
            star = r * np.cos(m) - .0135 + 0.62 * (r * np.sin(m)) - .0030
            return smax(star * .85, np.abs(q[:, 0]) - .0032, .0015)
        row = Shape(rowel, rc - V(.005, .026, .026), rc + V(.005, .026, .026), .02)
        concho = blend(*[(ellipsoid((g * .0565, -.012, .0855), (.0065, .0125, .0125)), 0) for g in (-1, 1)])
        spur = blend((strap, 0), (shank, 0), (row, .002), (concho, 0))
        F = R @ flip
        body = blend((up_s, 0), (sole_s, 0), (welt, 0), (heel, 0), (spur, 0))
        B["boot_" + x] = placed(body, F, o)
        for n, q in (("upper", up_s), ("sole", blend((sole_s, 0), (heel, 0), (welt, 0))), ("spur", spur), ("strap", strap), ("shaft", shaft)):
            C["%s_%s" % (n, x)] = placed(q, F, o)
        C["bootframe_" + x] = (F, o, up)


# ================================================================ arms
def arms():
    base = rig.base()
    M = base["J"]
    body = base["body"]
    for s, sg, x in SIDES:
        S, E, W = SP[s + "UpperArm"], SP[s + "LowerArm"], SP[s + "Hand"]
        ax = norm(E - S)
        L = np.linalg.norm(E - S)
        R = SR[s + "UpperArm"]

        def folds(P, a, t, sg=sg):
            w = smoothstep(.01, .06, t) * smoothstep(.165, .13, t)
            return .0070 * fold(P, R[:, 0] + .5 * R[:, 1] + .3 * R[:, 2], 18, 125 + (sg > 0)) * w
        sl = Tube(S, ax, R[:, 0], [(-.060, .052, .052, .052, 0, 0, 2.1), (-.02, .070, .070, .070, 0, 0, 2.1), (.04, .0755, .0755, .0755, 0, 0, 2.1), (.10, .0750, .0750, .0750, 0, 0, 2.1), (.165, .0715, .0715, .0715, 0, 0, 2.1),
                                   (.215, .0700, .0700, .0700, 0, 0, 2.1)], .012, folds)
        cuff = Tube(S, ax, R[:, 0], [(.140, .0785, .0785, .0785, 0, 0, 2.1), (.165, .0815, .0815, .0815, 0, 0, 2.1), (.195, .0815, .0815, .0815, 0, 0, 2.1), (.222, .0790, .0790, .0790, 0, 0, 2.1)], .0065,
                    lambda P, a, t: 0.0018 * nz.fbm(P, 22, 2, 0.5, 57))
        cuff2 = Tube(S, ax, R[:, 0], [(.178, .0840, .0840, .0840, 0, 0, 2.1), (.200, .0850, .0850, .0850, 0, 0, 2.1), (.221, .0830, .0830, .0830, 0, 0, 2.1)], .005)
        C["sleeve_" + x], C["rolled_" + x] = sl, blend((cuff, 0), (cuff2, .002))
        B["arm_" + x] = blend((sl, 0), (cuff, .003), (cuff2, .002))
        # forearm: the MakeHuman one, shorter and much thicker
        a0, a1 = M[s + "LowerArm"], M[s + "Hand"]
        l0, l1 = np.linalg.norm(a1 - a0), np.linalg.norm(W - E)
        Rr, Rs = rig.CR[rig.I[s + "LowerArm"]], SR[s + "LowerArm"]
        k = V(1.30, l1 / l0, 1.30)
        q = body.copy()
        q.co = E + ((body.co - a0) @ Rr * k) @ Rs.T
        t = (q.co - E) @ Rs[:, 1]
        near = np.linalg.norm(q.co - E - np.clip(t, 0, l1)[:, None] * Rs[:, 1], axis=1)
        lo, hi = np.minimum(E, W) - .085, np.maximum(E, W) + .085
        g = sdf.from_mesh(q, .004, lo=lo, hi=hi).smooth(.0035)
        axf = Rs[:, 1]
        fore = Shape(lambda P, g=g, E=E, axf=axf, l1=l1: smax(g(P), np.maximum(-(P - E) @ axf - .012, (P - E) @ axf - l1 - .02), .01), lo, hi, .04)
        elbow = ellipsoid(E + axf * .004, (.0545, .0545, .0545))
        arm = blend((fore, 0), (elbow, .035))
        wr = Shape(lambda P, arm=arm, E=E, axf=axf, l1=l1: smax(arm(P) - .0085 - .010 * smoothstep(l1 - .07, l1 + .0, (P - E) @ axf), np.abs((P - E) @ axf - l1 + .030) - .036, .004), lo, hi, .03)
        # two straps with buckles on the leather cuff
        st = Shape(lambda P, wr=wr, E=E, axf=axf, l1=l1: smax(wr(P) - .0035, np.minimum(np.abs((P - E) @ axf - l1 + .049), np.abs((P - E) @ axf - l1 + .018)) - .0052, .002), lo, hi, .03)
        C["skin_" + x], C["gauntlet_" + x], C["gauntstrap_" + x] = arm, wr, st
        B["fore_" + x] = blend((arm, 0), (wr, 0), (st, 0))


# ================================================================ hands
def posed_hand(s, scale=None):
    """MakeHuman hand bent into the statue's grip, Earl's size."""
    base = rig.base()
    M, b = base["J"], base["body"]
    k = scale or rig.HAND_SCALE
    names = [s + "LowerArm", s + "Hand"] + [n for n in rig.N if n.startswith(s) and any(q in n for q in ("Thumb", "Index", "Middle", "Ring", "Little"))]
    ix = [rig.I[n] for n in names]
    w = b.W[:, ix]
    keep = w.sum(1) > 0.6
    f = np.logical_and.reduceat(keep[b.lv], b.ls)
    q = b.keep_faces(f)
    w = q.W[:, ix]
    w = w / w.sum(1, keepdims=True)
    out = np.zeros_like(q.co)
    for j, n in enumerate(names):
        src = s + "Hand" if n.endswith("LowerArm") else n
        Rr, Rs = rig.CR[rig.I[src]], SR[src]
        out += w[:, j:j + 1] * (SP[src] + ((q.co - M[src]) * k) @ Rr @ Rs.T)
    q.co = out
    return q


def hands():
    for s, sg, x in SIDES:
        q = posed_hand(s)
        W = SP[s + "Hand"]
        pts = q.co[(q.co - W) @ SR[s + "Hand"][:, 1] > -.03]
        lo, hi = pts.min(0) - .022, pts.max(0) + .022
        g = sdf.from_mesh(q, .0028, lo=lo, hi=hi).smooth(.0030)
        # cheap mould: middle, ring and little finger come out as one lump
        web = []
        for a, b in (("Middle", "Ring"), ("Ring", "Little")):
            for k0, k1 in (("Proximal", "Intermediate"), ("Intermediate", "Distal")):
                p0, p1 = 0.5 * (SP[s + a + k0] + SP[s + b + k0]), 0.5 * (SP[s + a + k1] + SP[s + b + k1])
                web.append((cone(p0, p1, .0085, .0080), .006))
            d0, d1 = SR[s + a + "Distal"][:, 1], SR[s + b + "Distal"][:, 1]
            p1 = 0.5 * (SP[s + a + "Distal"] + SP[s + b + "Distal"])
            web.append((cone(p1, p1 + norm(d0 + d1) * .012, .0080, .0070), .006))
        ha = Shape(lambda P, g=g: g(P) - .0016, lo, hi, .03)
        cut = SR[s + "Hand"][:, 1]
        full = blend((ha, 0), *[(w_[0], .008) for w_ in web])
        B["hand_" + x] = Shape(lambda P, f=full, W=W, c=cut: smax(f(P), -((P - W) @ c) - .012, .006), lo, hi, .03)


# ================================================================ head
def head_map(v):
    return SP["Head"] + (np.asarray(v, float) - rig.base()["J"]["Head"]) * rig.HEAD_SCALE


def head():
    base = rig.base()
    b = base["body"].copy()
    b.co = head_map(b.co)
    lips = b.co[b.extra["g_lips"] > .5]
    fr = lips[lips[:, 1] > np.percentile(lips[:, 1], 25)]
    H = SP["Head"]
    lo, hi = V(-.17, -.17, 1.33), V(.17, .22, 1.70)
    g = sdf.from_mesh(b, .0032, lo=lo, hi=hi).smooth(.0024)
    nk = lambda P: np.hypot(P[:, 0], P[:, 1] + .010) - .080 - 2.2 * np.maximum(P[:, 2] - 1.405, 0) - .55 * np.maximum(P[:, 1], 0)
    skin = Shape(lambda P: smax(smax(g(P), 1.345 - P[:, 2], .004), nk(P), .006), lo, hi, .03)
    hw = np.abs(lips[:, 0]).max()
    corner = lips[np.abs(lips[:, 0]) > hw - .006].mean(0) * [0, 1, 1]
    mid = lips[np.abs(lips[:, 0]) < .012]
    front = mid[:, 1].max()
    # the gap between the lips, along the smile
    T = head_map(base["teeth"].co)
    zs = np.sort(mid[mid[:, 1] > front - .016][:, 2])
    k = np.argmax(np.diff(zs))
    o0, o1 = zs[k], zs[k + 1]
    curve = (corner[2] - .5 * (o0 + o1)) / hw ** 2
    M = dict(hw=hw, corner=corner, front=front, z=.5 * (o0 + o1), zt=mid[:, 2].max(), zb=mid[:, 2].min(), o0=o0, o1=o1, curve=curve)
    print("  mouth: opening %.4f..%.4f, lips %.4f..%.4f, half width %.4f, corner %s" % (o0, o1, M["zb"], M["zt"], hw, np.round(corner, 3)))
    C["mouth"] = M
    lipf = lambda P: front - .0075 - 6.4 * P[:, 0] ** 2

    def tooth(P):
        zc = M["z"] + curve * P[:, 0] ** 2
        a = P[:, 1] - lipf(P) - .0020 * np.cos((P[:, 2] - zc) * 90)
        slit = np.exp(-((P[:, 2] - zc) / .0016) ** 2) * .0030
        x = P[:, 0]
        gap = np.minimum(np.abs(((x / .0125) % 1) - .5) * .0125 * 0 + np.abs(((x / .0125 + .5) % 1) - .5) * .0125, 1)
        a = a + slit + .0016 * np.exp(-(gap / .0011) ** 2)
        b = np.maximum(np.abs(P[:, 2] - zc) - (.5 * (o1 - o0) + .010), np.abs(x) - hw - .004)
        return smax(smax(a, lipf(P) - .040 - P[:, 1], .002), b, .003)
    teeth = Shape(tooth, V(-hw - .008, front - .075, M["z"] - .045), V(hw + .008, front + .006, M["z"] + .055), .03)
    C["teeth"] = teeth
    eyes = []
    for s, sg, x in SIDES:
        c, r = base["eyes"][s]
        e = ellipsoid(head_map(c) + V(0, .0015, 0), np.full(3, r * rig.HEAD_SCALE))
        C["eye_" + x] = (head_map(c), r * rig.HEAD_SCALE)
        eyes.append((e, 0))
    C["eyes"] = blend(*eyes)
    C["face"] = skin
    # handlebar moustache, one moulded lump per side
    zm = M["zt"] + .0125
    tk = []
    for sg in (-1, 1):
        y = lambda xx: float(.30 - _ray(skin, V(sg * xx, .30, zm), V(0, -1, 0)))
        pts, rad = [], []
        for xx, dz, r, off in ((.004, .004, .0105, .001), (.018, .001, .0135, .001), (.036, -.006, .0125, .001), (.052, -.012, .0100, .003), (.066, -.011, .0076, .007), (.0775, -.002, .0056, .010), (.0835, .010, .0040, .012), (.0810, .020, .0028, .013)):
            yy = _surf_y(skin, sg * xx, zm + dz)
            pts.append(V(sg * xx, yy + off, zm + dz))
            rad.append(r)
        tk.append((chain(pts, rad, .010), 0))
        C["tache_%s" % ("l" if sg < 0 else "r")] = pts
    tache0 = blend(*tk)

    def strands(P):
        q = nz.warp(P, 30, .003, 61)
        return .0014 * ridge(q[:, 2] * 420 + np.abs(q[:, 0]) * 130)
    tache = Shape(lambda P: tache0(P) - strands(P) * .7, tache0.lo - .003, tache0.hi + .003, .03)
    C["tache"] = tache
    # brows
    br = []
    for s, sg, x in SIDES:
        c, r = C["eye_" + x]
        pts, rad = [], []
        for dx, dz, rr in ((-.031, .0385, .0056), (-.016, .0435, .0076), (.004, .0465, .0076), (.022, .0420, .0060), (.037, .0300, .0036)):
            xx, zz = c[0] + sg * dx, c[2] + dz
            pts.append(V(xx, _surf_y(skin, xx, zz) - .0012, zz))
            rad.append(rr)
        br.append((chain(pts, rad, .008), 0))
    brows = blend(*br)
    C["brows"] = brows
    # hair at the back and the sideburns: a raised step with combed grooves
    ear = b.co[(b.extra["g_ears"] > .5) & (b.co[:, 0] > 0)]
    EF, EB, ET, EL = ear[:, 1].max(), ear[:, 1].min(), ear[:, 2].max(), ear[:, 2].min()
    C["ears"] = (EF, EB, ET, EL)
    C["earmask"] = (b.co[b.extra["g_ears"] > .5])

    def hairline(P):
        """>0 inside the hair."""
        y, z, ax = P[:, 1], P[:, 2], np.abs(P[:, 0])
        behind = (EB + .010 + .30 * (z - EL)) - y
        burn = np.minimum(np.minimum((EF + .016) - y, y - (EF - .012)), z - (EL + .006))
        above_ = np.minimum((EF + .020) - y, z - (ET - .004))
        top = z - (C["eye_l"][0][2] + .062)
        nape = z - (1.420 + .02 * smoothstep(.0, .05, ax))
        return np.minimum(np.maximum(np.maximum(np.minimum(behind, nape), burn), np.maximum(above_, top)), nape)
    C["hairline"] = hairline

    def hair(P):
        w = smoothstep(-.0015, .0035, hairline(P))
        q = nz.warp(P, 16, .006, 63)
        gr = ridge(q[:, 2] * 150 + q[:, 1] * 210 + 1.2 * nz.fbm(P, 30, 2, .5, 64))
        return skin(P) - w * (.0042 + .0030 * gr)
    hs = Shape(hair, lo, hi, .03)
    C["hair"] = hs
    B["head"] = blend((hs, 0), (C["eyes"], 0), (teeth, 0), (tache, 0), (brows, .003))
    # cigarette in his left corner
    c0 = V(-(hw - .006), 0, M["z"] + .004)
    c0[1] = _surf_y(B["head"], c0[0], c0[2]) - .012
    d = norm(V(-.42, .86, -.30))
    C["cig"] = (c0, d, .082, .0068)


def mouth_z(x):
    """Height of the line between upper and lower teeth."""
    return C["mouth"]["z"] + C["mouth"]["curve"] * x ** 2


def _surf_y(f, x, z, y0=.30):
    return y0 - _ray(f, V(x, y0, z), V(0, -1, 0), .45)


# ================================================================ hat, kerchief
HAT_TILT = 5.0


def hat_frame():
    a = np.radians(HAT_TILT)  # brim a little up in front: people look up at him
    R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    return R, V(0, SP["Head"][1] + .012, SP["Head"][2] + .1085)


BA, BB = .318, .322  # half width and half length of the brim before it curls


def brim_z(x, y):
    r = np.sqrt((x / BA) ** 2 + (y / BB) ** 2)
    side = smoothstep(.46, 1.04, np.abs(x) / BA)
    c = .150 * side ** 1.55 * (1 - .22 * smoothstep(.45, 1.0, np.abs(y) / BB))
    return c - .040 * (y / BB) ** 2 * smoothstep(.75, .2, np.abs(x) / BA) * np.where(y > 0, 1.15, .75) - .004 * (1 - smoothstep(.36, .5, r))


def hat():
    R, o = hat_frame()

    def brim(P):
        x, y, z = P.T
        e = 1e-3
        z0 = brim_z(x, y)
        gx, gy = (brim_z(x + e, y) - z0) / e, (brim_z(x, y + e) - z0) / e
        b = np.abs(z - z0) / np.sqrt(1 + gx * gx + gy * gy)
        n = 2.25
        r = ((np.abs(x) / BA) ** n + (np.abs(y) / BB) ** n + 1e-9) ** (1 / n)
        a = (r - 1) * .29 * np.sqrt(1 + (gx * x + gy * y) ** 2 / np.maximum(x * x + y * y, 1e-6))
        slab = np.hypot(np.maximum(a + .004, 0), np.maximum(b - .0055 + .004, 0)) + np.minimum(np.maximum(a + .004, b - .0015), 0) - .004
        bead = np.hypot(a + .002, b) - .0088  # wired edge
        return smin(slab, bead, .006)
    lo, hi = V(-BA - .02, -BB - .02, -.07), V(BA + .02, BB + .02, .18)
    br = Shape(brim, lo, hi, .03)
    crown = Tube((0, 0, 0), (0, 0, 1), (1, 0, 0), [(-.012, .1165, .1390, .1400, 0, 0, 2.15), (.03, .1150, .1370, .1380, 0, 0, 2.15), (.09, .1095, .1300, .1320, 0, 0, 2.2), (.16, .1035, .1190, .1260, 0, 0, 2.25),
                                                   (.216, .0985, .1090, .1190, 0, 0, 2.3)], .036, lambda P, a, t: .0016 * nz.fbm(P, 9, 2, .5, 71))
    dent = ellipsoid((0, -.004, .241), (.036, .126, .052))
    pin = [ellipsoid((g * .104, .108, .172), (.038, .062, .076)) for g in (-1, 1)]

    def cr(P):
        d = smax(crown(P), -dent(P), .030)
        for q in pin:
            d = smax(d, -q(P), .040)
        return d
    cr_s = Shape(cr, crown.lo, crown.hi, .03)
    ribbon = Shape(lambda P: smax(cr_s(P) - .0055, np.abs(P[:, 2] - .026 - .010 * (P[:, 1] / .13)) - .0170, .003), crown.lo - .01, V(.14, .16, .07), .03)
    bow = box((-.1205, -.020, .028), (.0075, .020, .021), .005)
    solid = blend((br, 0), (cr_s, .022), (ribbon, 0), (bow, 0))
    low = Tube((0, 0, -.08), (0, 0, 1), (1, 0, 0), [(0, .1040, .1265, .1275, 0, 0, 2.15), (.08, .1040, .1265, .1275, 0, 0, 2.15), (.12, .1015, .1235, .1250, 0, 0, 2.15)], .003)
    cav = Shape(lambda P: np.minimum(low(P), np.maximum(cr_s(P) + .0115, .02 - P[:, 2])), V(-.13, -.15, -.09), V(.13, .15, .24), .03)
    body = minus(solid, cav, .005)
    for n, q in (("brim", br), ("crown", cr_s), ("ribbon", blend((ribbon, 0), (bow, 0))), ("hatcavity", cav)):
        C[n] = placed(q, R, o)
    B["hat"] = placed(body, R, o)


def kerchief():
    c = V(0, -.004, 1.372)
    a = np.radians(-14)
    R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])

    def ring(P):
        q = (P - c) @ R
        x, y, z = q[:, 0] / .0890, (q[:, 1] - .004) / .0930, q[:, 2]
        rr = np.hypot(x, y)
        an = np.arctan2(x, y)
        d = (rr - 1) * .091
        z = z + .008 * np.cos(an)
        w = np.hypot(d / .0195, z / .0300)
        base = (w - 1) * .0195
        f = .0052 * (ridge(z * 150 + an * 1.0 + 1.6 * nz.fbm(P, 12, 2, .5, 81)) ** .7 - .4)
        return base * .9 - f
    rg = Shape(ring, c - V(.125, .13, .055), c + V(.125, .13, .055), .03)
    kc = V(.004, .118, 1.338)
    knot = ellipsoid(kc, (.0215, .0190, .0185))
    tails = []
    for sg, L in ((-1, .078), (1, .088)):
        d = norm(V(sg * .42, .16, -1))
        z = d
        x = norm(np.cross(z, V(0, 1, 0)))
        t = Tube(kc + d * .008, d, (sg * .9, .1, .4), [(0, .010, .0085, .0085), (.03, .021, .0085, .0085), (.06, .028, .0068, .0068), (L, .031, .0050, .0050)], .004,
                 lambda P, a_, t_, sg=sg: .0035 * (ridge(P[:, 0] * 160 * 1.0 + P[:, 2] * 60 * sg) ** .7 - .4) * smoothstep(0, .02, t_))
        tails.append((t, .008))
    B["kerchief"] = blend((rg, 0), (knot, .010), *tails)
    C["kerchief_ring"] = rg


# ================================================================ revolver and cigarette
def revolver():
    """In its own frame: x right, y muzzle, z up; origin in the middle of the cylinder. A fat, simplified single-action."""
    barrel = cone((0, .02, .0135), (0, .172, .0135), .0105, .0098)
    rib = box((0, .094, .0250), (.0036, .076, .0030), .0015)
    sight = Shape(lambda P: smax(box((0, .160, .0305), (.0024, .011, .0075), .001)(P), (P[:, 1] - .160) * .5 + (P[:, 2] - .0345), .002), V(-.003, .148, .022), V(.003, .172, .039), .02)
    eject = cone((.0085, .035, .0010), (.0085, .135, .0010), .0048, .0044)
    frame = box((0, -.012, .0100), (.0105, .046, .0245), .006)
    topstrap = box((0, -.004, .0310), (.0085, .040, .0050), .003)
    cyl = Tube((0, -.032, .0065), (0, 1, 0), (1, 0, 0), [(0, .0225, .0225, .0225), (.052, .0225, .0225, .0225)], .0035)

    def flutes(P):
        a = np.arctan2(P[:, 0], P[:, 2] - .0065)
        k = np.pi / 3
        m = (a + k / 2) % k - k / 2
        r = np.hypot(P[:, 0], P[:, 2] - .0065)
        return np.maximum(np.hypot(r * np.sin(m), r * np.cos(m) - .0262) - .0068, -P[:, 1] - .010)
    cyl2 = Shape(lambda P: smax(cyl(P), -flutes(P), .002), cyl.lo, cyl.hi, .02)
    grip = chain([V(0, -.050, .012), V(0, -.072, -.010), V(0, -.088, -.040), V(0, -.093, -.066)], [.0165, .0155, .0165, .0190], .012)
    grip = Shape(lambda P, g=grip: smax(g(P), np.abs(P[:, 0]) - .0125, .006), grip.lo, grip.hi, .02)
    butt = Shape(lambda P, g=grip: smax(g(P), -.0745 - P[:, 2] - .15 * (P[:, 1] + .09), .004), grip.lo, grip.hi, .02)
    guard = torus((0, -.024, -.0265), .0185, .0032, np.stack([V(0, 1, 0), V(0, 0, 1), V(1, 0, 0)], -1), (1, .82))
    trig = chain([V(0, -.020, -.014), V(0, -.016, -.026), V(0, -.019, -.036)], [.0036, .0032, .0024], .002)
    ham = chain([V(0, -.052, .022), V(0, -.064, .038), V(0, -.078, .043)], [.0070, .0052, .0036], .004)
    gun = blend((barrel, 0), (rib, .002), (sight, 0), (eject, .001), (frame, .004), (topstrap, .003), (cyl2, 0), (butt, .010), (guard, .002), (trig, 0), (ham, .003))
    bore = cone((0, .160, .0135), (0, .20, .0135), .0060, .0060)
    gun = minus(gun, bore, .001)
    C["gunparts"] = dict(grip=butt, metal=blend((barrel, 0), (frame, 0), (cyl, 0), (eject, 0)), cyl=cyl2)
    R, o = gun_frame()
    C["gun_local"] = gun
    B["revolver"] = placed(gun, R, o)


def cigarette():
    c0, d, L, r = C["cig"]
    p = [c0, c0 + d * L * .55 + V(0, 0, -.001), c0 + d * L + V(0, .001, -.006)]
    tube = chain(p, [r, r, r * 1.05], .004)
    ash = ellipsoid(p[2] + d * .004, (r * 1.12, r * 1.12, r * 1.12))
    B["cigarette"] = blend((tube, 0), (ash, .003))


def build_fields():
    trunk(); boots(); arms(); hands(); head(); hat(); kerchief(); revolver(); cigarette()


FINE = {"holster": .8, "hand_l": .75, "hand_r": .75, "head": .8, "revolver": .5, "cigarette": .5, "kerchief": .85}

if __name__ == "__main__":
    h = float(sys.argv[1]) / 1000 if len(sys.argv) > 1 else .0028
    only = sys.argv[2:]
    t0 = time.time()
    build_fields()
    print("fields ready in %.1fs" % (time.time() - t0))
    out = {}
    f = WORK / ("earl_high%s.pkl" % ("" if h < .0036 else "_draft"))
    if only and f.exists():
        out = pickle.load(open(f, "rb"))
    for n, s in B.items():
        if only and n not in only:
            continue
        t = time.time()
        out[n] = sdf.mesh(s, h=h * FINE.get(n, 1.0), name=n)
        print("%-10s %7d verts %.1fs  z %.3f..%.3f x %.3f..%.3f y %.3f..%.3f" % ((n, len(out[n].co), time.time() - t) + tuple(np.ravel(np.stack([out[n].co.min(0), out[n].co.max(0)], -1)[[2, 0, 1]]))))
    pickle.dump(out, open(f, "wb"), protocol=4)
    print("done in %.1fs" % (time.time() - t0))
