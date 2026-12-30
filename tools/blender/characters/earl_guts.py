"""Big Earl, what lives inside (venv): flesh grown round a rusted armature, stuffed with rotten glass wool.
python earl_guts.py [h in mm]   ->  .cache/work/earl_guts.pkl"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import earl_rig as rig
import earl_sculpt as S
from earl_rig import NAMES, SIDES, SP, SR
from lib.common import *  # noqa
from lib import noise as nz
from lib import sdf
from lib.part import Part
from lib.sdf import Shape, Tube, blend, box, chain, cone, ellipsoid, minus, offset, smax, smin, torus

V = S.V
G = {}


def strands(P, axis, o, n, amp, seed, twist=6.0):
    """Muscle bundles running along an axis, wound a little."""
    ax = norm(np.asarray(axis, float))
    q = P - o
    t = q @ ax
    q = q - t[:, None] * ax
    x = norm(np.cross(ax, [.3, .9, .1]))
    y = np.cross(ax, x)
    a = np.arctan2(q @ y, q @ x) + t * twist * .35 + .55 * nz.fbm(P, 7, 2, .5, seed)
    b = np.abs(np.sin(a * n / 2)) ** .55
    f = nz.fbm(np.stack([a * .35, t * .6, 0 * t], -1), 9, 3, .55, seed + 1)
    return amp * (b - .55) + amp * .8 * f


def fields():
    H, SPN, CH = SP["Hips"], SP["Spine"], SP["Chest"]
    up = V(0, 0, 1)
    # ---------------- trunk
    core = S.C["core"]

    def torso(P):
        d = core(P) + .0205 + .014 * smoothstep(1.340, 1.372, P[:, 2])
        x, y, z = P.T
        front = smoothstep(.0, .06, y)
        # breast muscle fans out from the armpit, belly in blocks, back in long ropes
        fan = strands(P, (1, 0, .25), V(0, .08, 1.2), 11, .0075, 301) * smoothstep(1.10, 1.17, z) * front
        abd = .0065 * (np.abs(np.sin(z * 52 + 1.2)) ** .5 - .5 + (np.abs(np.sin(x * 38)) ** .5 - .5)) * smoothstep(1.13, 1.05, z) * smoothstep(.89, .93, z) * front
        rope = strands(P, up, V(0, -.02, 1), 16, .0075, 311) * (1 - front)
        return d - fan - abd - rope - .0035 * nz.fbm(P, 30, 2, .5, 321)
    t_s = Shape(torso, V(-.31, -.18, .73), V(.31, .17, 1.40), .04)
    # hole in the belly: pipe and wool in there
    hole = Shape(lambda P: ellipsoid((.012, .125, 1.005), (.078, .075, .058))(P) + .012 * nz.fbm(P, 26, 3, .55, 331), V(-.09, .03, .93), V(.11, .22, 1.08), .03)
    items = [(minus(t_s, hole, .010), 0)]
    neck = Tube(V(0, -.014, 1.31), up, (1, 0, 0), [(0, .066, .062, .066), (.06, .055, .054, .058), (.13, .055, .056, .060), (.17, .052, .054, .056)], .01,
                lambda P, a, t: strands(P, (0, .1, 1), V(0, -.01, 1.3), 11, .0075, 341))
    items.append((neck, .02))
    knees = []
    for s, sg, x in SIDES:
        A, K, F = SP[s + "UpperLeg"], SP[s + "LowerLeg"], SP[s + "Foot"]
        ax = norm(K - A)
        L = np.linalg.norm(K - A)
        th = Tube(A, ax, (1, 0, 0), [(-.05, .070, .070, .076), (.03, .080, .080, .084), (.12, .077, .078, .080), (.22, .067, .069, .069), (.30, .057, .059, .058), (L, .053, .056, .052), (L + .05, .046, .047, .050)], .02,
                  lambda P, a, t, A=A, ax=ax, sg=sg: strands(P, ax, A, 11, .0085, 351 + (sg > 0), 9 * sg) * smoothstep(L + .02, L - .06, t) - .0)
        ax2 = norm(F - K)
        L2 = np.linalg.norm(F - K)
        sh = Tube(K, ax2, (1, 0, 0), [(-.03, .046, .050, .046), (.03, .049, .049, .054), (.09, .053, .049, .064), (.16, .050, .046, .060), (.24, .040, .041, .043), (L2 - .02, .034, .037, .036), (L2 + .05, .036, .040, .036)], .015,
                  lambda P, a, t, K=K, ax2=ax2, sg=sg: strands(P, ax2, K, 9, .0080, 361 + (sg > 0), -8 * sg))
        items += [(th, .025), (sh, .018)]
        # a torn joint fills the end of the trouser leg and stays with it: one looks in there whenever he lifts a boot, and at the stumps
        leg = S.C["legs"][x]

        def plug(P, leg=leg, K=K, ax=ax, sg=sg):
            q = P - K
            t = q @ ax
            r = q - t[:, None] * ax
            r2 = np.sum(r * r, 1)
            knob = np.exp(-((r[:, 0] - .026) ** 2 + (r[:, 1] - .006) ** 2) / .019 ** 2) + np.exp(-((r[:, 0] + .024) ** 2 + (r[:, 1] + .004) ** 2) / .017 ** 2)
            end = .046 + .012 * np.exp(-r2 / .040 ** 2) + .017 * knob + .008 * nz.fbm(P, 42, 3, .6, 357 + (sg > 0))
            d = smax(smax(leg(P) + .0150, t - end, .008), -.035 - t, .004)
            return d - strands(P, ax, K, 13, .0060, 355 + (sg > 0), 6 * sg)
        knees.append((Shape(plug, K - .11, K + .11, .02), 0))
    fores = []
    for s, sg, x in SIDES:
        A, E, W = SP[s + "UpperArm"], SP[s + "LowerArm"], SP[s + "Hand"]
        ax = norm(E - A)
        L = np.linalg.norm(E - A)
        ua = Tube(A, ax, SR[s + "UpperArm"][:, 0], [(-.05, .050, .050, .050), (.03, .056, .056, .056), (.11, .056, .058, .056), (.19, .048, .048, .048), (L + .01, .043, .043, .043)], .02,
                  lambda P, a, t, A=A, ax=ax, sg=sg: strands(P, ax, A, 9, .0085, 371 + (sg > 0), 9 * sg))
        fa = S.C["skin_" + x]
        axf = SR[s + "LowerArm"][:, 1]
        fo = Shape(lambda P, fa=fa, E=E, axf=axf, sg=sg: fa(P) + .0150 - strands(P, axf, E, 9, .0070, 381 + (sg > 0), 9 * sg), fa.lo, fa.hi, .03)
        wr = cone(W - axf * .05, W + SR[s + "Hand"][:, 1] * .010, .029, .021)
        items.append((ua, .03))
        fores.append((blend((fo, 0), (wr, .012)), E, axf))
    trunk = blend(*items)
    G["knees"] = blend(*knees)

    def apart(P):
        """Everything but the forearms, the forearms, softness of the joint: his left wrist lies on the belt and must come away from it."""
        a, b, k = trunk(P), np.full(len(P), 9.0), np.full(len(P), 1e-4)
        for f, E, ax in fores:
            d, u = f(P), (P - E) @ ax
            a = np.maximum(a, -(d - .007) - .2 * smoothstep(.11, .06, u))
            k = np.where(d < b, .020 * smoothstep(.10, .045, u) + 1e-4, k)
            b = np.minimum(b, d)
        return a, b, k
    G["apart"] = apart
    G["flesh"] = Shape(lambda P: smin(*apart(P)), np.minimum(trunk.lo, np.min([f.lo for f, _, _ in fores], 0)), np.maximum(trunk.hi, np.max([f.hi for f, _, _ in fores], 0)), .06)
    # finger joints
    balls = []
    for s, sg, x in SIDES:
        for n, r in (("ThumbMetacarpal", .0150), ("ThumbDistal", .0112), ("IndexProximal", .0122), ("IndexIntermediate", .0106), ("MiddleProximal", .0120), ("RingProximal", .0118), ("LittleProximal", .0105),
                     ("MiddleIntermediate", .0106), ("RingIntermediate", .0104), ("LittleIntermediate", .0092)):
            c = SP[s + n] + (SR[s + n][:, 1] * .022 if n == "ThumbMetacarpal" else 0)
            d = SR[s + n][:, 1]
            # the middle of the finger, and as much room as there is
            g = np.linspace(-.008, .008, 13)
            q = c + (SR[s + n][:, 0] * g[:, None, None] + SR[s + n][:, 2] * g[None, :, None]).reshape(-1, 3)
            v = np.max([S.B["hand_" + x](q + d * k) for k in (-.007, 0.0, .007)], 0)
            c, r = q[v.argmin()], min(r, max(-v.min() - .0016, .003))
            balls.append((chain([c - d * .006, c + d * .006], [r, r]), 0))
    G["joints"] = blend(*balls)
    # ---------------- head: skinned, lidless, still grinning
    base = rig.base()
    b = base["body"].copy()
    b.co = S.head_map(b.co)
    g = sdf.from_mesh(b, .0036, lo=V(-.17, -.17, 1.33), hi=V(.17, .22, 1.70)).smooth(.0045)
    M = S.C["mouth"]
    eyes = {}

    def headf(P):
        x, y, z = P.T
        d = g(P) + .0105
        fib = strands(P, (0, .35, 1), V(0, .0, 1.5), 22, .0052, 391) * (1 - .6 * smoothstep(.12, .15, y))
        ring = 0
        for k, (c, r) in eyes.items():
            q = np.hypot(x - c[0], z - c[2])
            ring = ring + .0045 * (np.abs(np.sin(q * 420)) ** .6 - .4) * smoothstep(.045, .030, q) * (y > .06)
        return smax(d - fib - ring, 1.40 - z, .01)
    for s, sg, x in SIDES:
        c, r = S.C["eye_" + x]
        eyes[x] = (c + V(0, -.0055, 0), r * 1.06)
    hs = Shape(headf, V(-.16, -.15, 1.39), V(.16, .19, 1.665), .03)
    for x, (c, r) in eyes.items():
        hs = minus(hs, ellipsoid(c + V(0, .010, 0), (r * 1.42, r * 1.6, r * 1.34)), .006)
    # the mouth: lips gone, gums back
    mo = Shape(lambda P: np.maximum(np.maximum(np.abs(P[:, 2] - S.mouth_z(P[:, 0])) - .024 + 5.5 * P[:, 0] ** 2, np.abs(P[:, 0]) - M["hw"] - .004), M["front"] - .060 - P[:, 1]), V(-.06, .05, 1.38), V(.06, .20, 1.48), .03)
    hs = minus(hs, mo, .005)
    split = lambda P: S.mouth_z(P[:, 0])
    jaw_d = lambda P: np.maximum(P[:, 2] - split(P) - .002 - .55 * np.maximum(.085 - P[:, 1], 0), .035 - P[:, 1])
    G["head"] = Shape(lambda P: smax(hs(P), -jaw_d(P) - .003, .004), hs.lo, hs.hi, .03)
    G["jaw"] = Shape(lambda P: smax(hs(P) + .0006, jaw_d(P), .004), V(-.12, .02, 1.36), V(.12, .19, 1.50), .03)
    G["eyes"] = eyes

    # teeth: single, long, one missing
    def teeth(up_):
        it = []
        n = 11
        for i in range(n):
            u = (i - (n - 1) / 2) / ((n - 1) / 2)
            if (up_ and i == 3) or (not up_ and i == 8):
                continue
            x = u * (M["hw"] - .004)
            y = M["front"] - (.0190 if up_ else .0240) - (6.8 if up_ else 8.6) * x * x
            zc = S.mouth_z(x)
            w = .0043 * (1 - .18 * abs(u))
            L = (.0215 if up_ else .0185) * (1 + .12 * np.sin(i * 7.1 + up_))
            if abs(abs(u) - .4) < .11:
                L *= 1.16
            z0, z1 = (zc + .0008, zc + L) if up_ else (zc - L, zc - .0008)
            it.append((box((x, y, .5 * (z0 + z1)), (w, .0052, .5 * (z1 - z0)), .0028), 0))
        return blend(*it)
    G["teeth_up"], G["teeth_low"] = teeth(True), teeth(False)
    # ---------------- glass wool, pushing out where there was room
    def wool(c, r, seed, a=.010):
        e = ellipsoid(c, r)
        return Shape(lambda P: e(P) - a * nz.fbm(P, 34, 3, .6, seed) - a * .8 * (nz.ridged(P, 24, 2, .6, seed + 1) - .4), e.lo - a, e.hi + a, .03)
    lumps = [((-.055, .085, .985), (.042, .038, .032)), ((.082, .080, 1.030), (.034, .036, .028)), ((.03, .060, 1.045), (.030, .030, .020)),
             ((-.168, .035, 1.13), (.034, .045, .055)), ((.170, -.045, 1.10), (.034, .045, .060)), ((.05, -.122, 1.02), (.075, .026, .042)), ((-.09, -.128, 1.17), (.055, .022, .040)),
             ((.235, .008, 1.352), (.045, .040, .024)), ((-.235, -.012, 1.350), (.045, .040, .024)), ((0, -.022, 1.626), (.084, .086, .030)),
             ((-.10, -.045, .60), (.042, .030, .050)), ((.115, .078, .655), (.040, .028, .045)), ((-.112, .062, .50), (.036, .026, .030)), ((.118, -.052, .265), (.030, .024, .045)), ((-.12, .036, .30), (.030, .022, .050))]
    for s, sg, x in SIDES:
        E, W = SP[s + "LowerArm"], SP[s + "Hand"]
        lumps.append((tuple(E + (W - E) * .42 + SR[s + "LowerArm"][:, 2] * .024), (.026, .026, .026)))
    tufts = blend(*[(wool(c, r, 401 + 3 * i), .006) for i, (c, r) in enumerate(lumps)])
    walls = [S.C["core"], S.C["legs"]["l"], S.C["legs"]["r"]] + [S.C[k + x] for k in ("sleeve_", "skin_") for x in "lr"]

    def stuffed(P):  # nothing comes through a closed plate
        d = np.min([f(P) for f in walls], 0) + .0135
        return np.where(P[:, 2] < 1.45, smax(tufts(P), d, .004), tufts(P))
    G["wool"] = Shape(stuffed, tufts.lo, tufts.hi, .03)


# ---------------------------------------------------------------- steel
def tube_mesh(pts, r, sides=5, closed=False, ends=True, phase=0.0):
    """Swept rod. Returns co, tris (outward)."""
    pts = np.asarray(pts, float)
    n = len(pts)
    T = np.gradient(pts, axis=0) if not closed else np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    T = norm(T)
    x = norm(np.cross(T[0], [.31, .22, .92]))
    X = []
    for k in range(n):
        x = norm(x - x @ T[k] * T[k])
        X.append(x)
    X = np.array(X)
    Y = np.cross(T, X)
    if closed:  # spread the twist that is left
        e = np.arctan2(X[0] @ Y[-1], X[0] @ X[-1])
        a = np.linspace(0, e, n)[:, None]
        X, Y = X * np.cos(a) + Y * np.sin(a), Y * np.cos(a) - X * np.sin(a)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    an = phase + np.arange(sides) / sides * 2 * np.pi
    co = (pts[:, None] + r[:, None, None] * (np.cos(an)[None, :, None] * X[:, None] + np.sin(an)[None, :, None] * Y[:, None])).reshape(-1, 3)
    f = []
    for k in range(n if closed else n - 1):
        for i in range(sides):
            a, b = k * sides + i, k * sides + (i + 1) % sides
            c, d = ((k + 1) % n) * sides + i, ((k + 1) % n) * sides + (i + 1) % sides
            f += [(a, b, d), (a, d, c)]
    if ends and not closed:
        for i in range(1, sides - 1):
            f += [(0, i + 1, i), ((n - 1) * sides, (n - 1) * sides + i, (n - 1) * sides + i + 1)]
    return co, np.array(f)


def on_shell(f, o, dirs, inset, tmax=.45):
    """Points on the field's surface seen from o, moved inwards."""
    out = []
    for d in dirs:
        t = np.linspace(0, tmax, 500)
        v = f(o + t[:, None] * d)
        i = np.nonzero(v < 0)[0]
        i = i[-1] if len(i) else 0
        out.append(o + d * (t[i] - inset))
    return np.array(out)


def steel():
    """[(co, tris, bone or None, radius)]"""
    R = []
    add = lambda pts, r, bone, sides=4, **k: R.append((*tube_mesh(pts, r, sides, **k), bone))
    core = S.C["core"]
    rng = np.random.default_rng(5)
    # hoops round the chest and belly, like a ship's ribs
    for z, bone, n in ((1.255, "chest", 16), (1.205, "chest", 16), (1.155, "chest", 16), (1.105, "chest", 16), (1.045, "spine", 15), (.975, "spine", 15)):
        a = np.arange(n) / n * 2 * np.pi
        c = V(0, 0, z)
        p = on_shell(core, c, np.stack([np.sin(a), np.cos(a), 0 * a], -1), .0150, .26)
        p[:, 2] += .012 * np.sin(a * 1.0 + z * 40) + .004 * np.sin(a * 3 + z * 90)
        ok = np.abs(p[:, 0]) < .235
        p[:, 0] = np.clip(p[:, 0], -.200, .200)
        add(p, .0056, bone, 4, closed=True)
    # uprights
    for a0 in (28, 62, 118, 152, -28, -62, -118, -152):
        a = np.radians(a0)
        z = np.array([.965, 1.03, 1.09, 1.15, 1.21, 1.27, 1.315])
        p = np.concatenate([on_shell(core, V(0, 0, k), V(np.sin(a), np.cos(a), 0)[None], .0125 + .0025 * np.sin(k * 60 + a0) + .006 * (k > 1.24), .26) for k in z])
        p[:, 0] = np.clip(p[:, 0], -.205, .205)
        add(p[:3], .0052, "spine")
        add(p[2:], .0052, "chest")
    # the pipe he was hung on
    add([V(.004, .012, .80), V(.004, .012, .90), V(.006, .018, .99), V(.004, .012, 1.06)], .0190, "spine", 8, ends=False)
    add([V(.004, .012, 1.05), V(.004, .006, 1.20), V(0, -.006, 1.36)], .0185, "chest", 8, ends=False)
    add([V(.006, .018, .985), V(.010, .060, .992), V(.030, .092, 1.000), V(.052, .100, .990)], [.007, .007, .0065, .006], "spine")
    # a flange with bolts in the belly
    fl = V(.005, .0165, 1.002)
    add([fl - V(0, 0, .006), fl + V(0, 0, .006)], .034, "spine", 10)
    for k in range(5):
        a = k * np.pi / 2.5
        q = fl + V(np.cos(a) * .026, np.sin(a) * .026, 0)
        add([q - V(0, 0, .012), q + V(0, 0, .013)], .0048, "spine", 5)
    # limbs: two rods each, tied round with wire
    def limb(f, A, B_, bone, inset, r=.0052, k0=.0, k1=1.0, angs=(35, 160, 280), ties=2, reach=.14, seed=0):
        ax = norm(B_ - A)
        x = norm(np.cross(ax, V(.2, 1, .1)))
        y = np.cross(ax, x)
        L = np.linalg.norm(B_ - A)
        for j, a0 in enumerate(angs):
            p = []
            for u in np.linspace(k0, k1, 5):
                a = np.radians(a0 + 26 * np.sin(u * 5 + j + seed))
                d = x * np.cos(a) + y * np.sin(a)
                p.append(on_shell(f, A + ax * L * u, d[None], inset + .002 * np.sin(u * 17 + j), reach)[0])
            add(p, r, bone)
        for j in range(ties):
            u = k0 + (k1 - k0) * (j + .8) / (ties + .55)
            a = np.arange(8) / 8 * 2 * np.pi
            c = A + ax * L * u
            p = on_shell(f, c, np.cos(a)[:, None] * x + np.sin(a)[:, None] * y, inset - .001, reach)
            p += ax * (.010 * np.sin(a + j + seed))[:, None]
            add(p, .0038, bone, 3, closed=True)
    for s, sg, x in SIDES:
        leg = S.C["legs"][x]
        A, K, F = SP[s + "UpperLeg"], SP[s + "LowerLeg"], SP[s + "Foot"]
        limb(leg, A, K, "thigh_" + x, .0145, .0056, .14, .96, (20, 140, 260), 2, .14, 1 + sg)
        shf = G["flesh"]
        limb(shf, K, F, "shin_" + x, .0020, .0052, .10, .97, (60, 180, 300), 2, .10, 2 + sg)
        A, E, W = SP[s + "UpperArm"], SP[s + "LowerArm"], SP[s + "Hand"]
        limb(S.C["sleeve_" + x], A, E, "upper_arm_" + x, .0145, .0050, .10, .84, (40, 170, 290), 1, .12, 3 + sg)
        limb(S.C["skin_" + x], E, W, "forearm_" + x, .0120, .0046, .08, .98, (30, 150, 270), 2, .10, 4 + sg)
        # stumps: what is left when a leg comes off at the knee
        ax = norm(K - A)
        for k, (dx, dy, L) in enumerate(((.018, .010, .062), (-.020, .004, .048), (.002, -.022, .070), (-.004, .024, .040))):
            q = K + V(dx * sg, dy, 0)
            add([q - ax * .05, q + ax * L * .5, q + ax * L + V(.012 * sg * (-1) ** k, .008 * (-1) ** (k // 2), 0)], .0058, "thigh_" + x)
    # skull cap: hoops under the hat, bolts through the jaw
    H = SP["Head"]
    for z, rx, ry in ((1.612, .094, .112),):
        a = np.arange(16) / 16 * 2 * np.pi
        add(np.stack([rx * np.sin(a), H[1] - .012 + ry * np.cos(a), z + .003 * np.sin(3 * a)], -1), .0048, "head", 4, closed=True)
    def cheek(sg, y, z, x, gap=.0150):
        """A point beside the face, inside the shell."""
        return V(sg * min(x, abs(on_shell(S.B["head"], V(0, y, z), V(sg, 0, 0)[None], gap, .16)[0][0])), y, z)
    for sg in (-1, 1):
        add([cheek(sg, .012, 1.462, .060), cheek(sg, .012, 1.462, .100, .0110)], .0085, "head", 6)
        add([cheek(sg, .012, 1.462, .098), cheek(sg, .036, 1.445, .098), cheek(sg, .060, 1.430, .092), cheek(sg, .088, 1.412, .070), cheek(sg, .106, 1.402, .048)], .0050, "jaw")
        add([cheek(sg, .010, 1.462, .098), cheek(sg, -.002, 1.505, .098), cheek(sg, -.010, 1.550, .098), cheek(sg, -.012, 1.590, .088)], .0050, "head")
    add([V(0, -.03, 1.33), V(0, -.034, 1.42), V(0, -.02, 1.50)], .0125, "neck", 7)
    return R


# ---------------------------------------------------------------- weights
def segments():
    P = SP
    s = {"hips": [(P["Hips"] + V(-.07, 0, -.02), P["Hips"] + V(.07, 0, -.02)), (P["Hips"], P["Spine"] - V(0, 0, .018))],
         "spine": [(P["Spine"] + V(0, 0, .018), P["Chest"] - V(0, 0, .018)), (P["Spine"] + V(-.08, 0, .06), P["Spine"] + V(.08, 0, .06))],
         "chest": [(P["Chest"] + V(0, 0, .02), P["Neck"] - V(0, 0, .015)), (P["Chest"] + V(-.12, 0, .10), P["Chest"] + V(.12, 0, .10)), (P["Chest"] + V(-.09, 0, .03), P["Chest"] + V(.09, 0, .03))],
         "neck": [(P["Neck"] + V(0, 0, .015), P["Head"] - V(0, .02, .030))], "head": [(P["Head"] + V(0, 0, .0), P["Head"] + V(0, 0, .12))]}
    for S_, sg, x in SIDES:
        u = lambda n: SR[S_ + n][:, 1]
        s["clavicle_" + x] = [(P[S_ + "Shoulder"] + V(sg * .10, 0, 0), P[S_ + "UpperArm"] - V(sg * .012, 0, -.02))]
        s["upper_arm_" + x] = [(P[S_ + "UpperArm"] + u("UpperArm") * .030, P[S_ + "LowerArm"] - u("UpperArm") * .012)]
        s["forearm_" + x] = [(P[S_ + "LowerArm"] + u("LowerArm") * .012, P[S_ + "Hand"] - u("LowerArm") * .008)]
        s["hand_" + x] = [(P[S_ + "Hand"] + u("Hand") * .008, P[S_ + "MiddleProximal"])]
        s["thigh_" + x] = [(P[S_ + "UpperLeg"] + u("UpperLeg") * .050, P[S_ + "LowerLeg"] - u("UpperLeg") * .012)]
        s["shin_" + x] = [(P[S_ + "LowerLeg"] + u("LowerLeg") * .012, P[S_ + "Foot"] - u("LowerLeg") * .008)]
        s["foot_" + x] = [(P[S_ + "Foot"] + u("LowerLeg") * .012, P[S_ + "Toes"])]
    return s


def soft_weights(co, sigma=.014, only=None, arm=None):
    """arm: 1 for vertices of the forearms, 0 for the rest of the flesh."""
    seg = segments()
    names = list(NAMES) + ["gun", "cig"]
    W = np.zeros((len(co), len(names)))
    D = np.full((len(co), len(names)), 9.0)
    for b, ss in seg.items():
        if only and b not in only:
            continue
        for a, e in ss:
            u = e - a
            t = np.clip((co - a) @ u / (u @ u), 0, 1)
            D[:, names.index(b)] = np.minimum(D[:, names.index(b)], np.linalg.norm(co - a - t[:, None] * u, axis=1))
    # legs never pull at each other
    for x, o in (("l", 1), ("r", -1)):
        for b in ("thigh_", "shin_", "foot_"):
            D[co[:, 0] * o > .004, names.index(b + x)] = 9
    if arm is not None:
        for S_, _, x in SIDES:
            u = (co - SP[S_ + "LowerArm"]) @ SR[S_ + "LowerArm"][:, 1]
            own = [names.index(b + x) for b in ("upper_arm_", "forearm_", "hand_")]
            off = (np.asarray(arm) < .5) & (u > .07)
            for i in own[1:]:
                D[off, i] = 9
            on = (np.asarray(arm) > .5) & (np.sign(co[:, 0]) == np.sign(SP[S_ + "LowerArm"][0]))
            for i in range(len(names)):
                if i not in own:
                    D[on, i] = 9
    m = D.min(1, keepdims=True)
    W = np.exp(-(D - m) / sigma)
    W[W < .06] = 0
    return W / W.sum(1, keepdims=True)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    h = float(a[0]) / 1000 if a else .0032
    t0 = time.time()
    S.build_fields()
    fields()
    if "--steel" in sys.argv:  # only the rods anew
        d = pickle.load(open(WORK / "earl_guts.pkl", "rb"))
        d["steel"] = steel()
        print("steel: %d rods, %d tris" % (len(d["steel"]), sum(len(t) for _, t, _ in d["steel"])))
        pickle.dump(d, open(WORK / "earl_guts.pkl", "wb"), protocol=4)
        return
    out, only = {}, [x[7:].split(",") for x in sys.argv if x.startswith("--only=")]
    if only:
        out = pickle.load(open(WORK / "earl_guts.pkl", "rb"))["parts"]
    for n, k in (("flesh", 1.0), ("knees", .9), ("head", .72), ("jaw", .72), ("joints", .8), ("teeth_up", .42), ("teeth_low", .42), ("wool", .85)):
        if only and n not in only[0]:
            continue
        out[n] = sdf.mesh(G[n], h=h * k, name="g_" + n)
        if n == "flesh":
            a, b, _ = G["apart"](out[n].co)
            out[n].extra["arm"] = (b < a).astype(float)
        print("%-10s %7d verts %.1fs" % (n, len(out[n].co), time.time() - t0), flush=True)
    st = steel()
    print("steel: %d rods, %d tris" % (len(st), sum(len(t) for _, t, _ in st)))
    pickle.dump(dict(parts=out, steel=st, eyes=G["eyes"]), open(WORK / "earl_guts.pkl", "wb"), protocol=4)
    print("guts in %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
