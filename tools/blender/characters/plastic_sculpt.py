"""Sculpt of the plastic soldiers (venv): python plastic_sculpt.py rifle|bazooka [--h 3.0] [--look]  -> .cache/work/sculpt_plastic_<id>.pkl
One soft shape cast from plastic_man.pkl (plastic_dress.py), with web gear, folds, a mould seam, tooth marks and what heat did to it."""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import anim, crowd, noise as nz, sdf, soft
from lib.anim import CR, I
from lib.part import Part
from lib.sdf import Shape, blend, box, chain, cone, ellipsoid, minus, smax, smin

V = lambda *a: np.array(a, float)
GRIP = anim.finger_pose(per_finger={"Index": (52, 74, 40), "Middle": (60, 80, 42), "Ring": (64, 80, 42), "Little": (66, 76, 40)}, spread=0.3, thumb=(16, 28, 30))
CUP = anim.finger_pose(per_finger={"Index": (30, 48, 30), "Middle": (34, 52, 30), "Ring": (38, 52, 30), "Little": (40, 50, 30)}, spread=0.5, thumb=(-4, 14, 18))
SIDES = (("Left", -1), ("Right", 1))
BASE_T = 0.030  # thickness of the base
SCALE = 1.045


# ---------------------------------------------------------------- shapes out of meshes
def cap(p):
    """Closes every hole of a mesh with a fan, so that inside and outside can be counted."""
    tri = p.lv[p.tris()]
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    k = np.sort(e, 1)
    _, ix, n = np.unique(k[:, 0] * len(p.co) + k[:, 1], return_index=True, return_counts=True)
    b = e[ix[n == 1]]
    nxt = {}
    for a, c in b:
        nxt.setdefault(int(a), []).append(int(c))
    co, fs = [p.co], [tri]
    m = len(p.co)

    def fan(loop):
        nonlocal m
        L = np.array(loop)
        co.append(p.co[L].mean(0)[None])
        fs.append(np.stack([np.roll(L, -1), L, np.full(len(L), m)], -1))
        m += 1
    while nxt:
        path = [next(iter(nxt))]
        while path and path[-1] in nxt:
            a = path[-1]
            c = nxt[a].pop()
            if not nxt[a]:
                del nxt[a]
            if c in path:  # a round is complete, whatever else runs through this corner
                i = path.index(c)
                if len(path) - i > 2:
                    fan(path[i:])
                path = path[:i + 1]
            else:
                path.append(c)
    f = np.concatenate(fs)
    c = np.concatenate(co)
    return Part(p.name, c, np.full(len(f), 3), f.ravel(), None, np.zeros((len(c), 1)))


def grid(p, h, s, lo=None, hi=None, closed=False):
    g = sdf.from_mesh(p if closed else cap(p), h, 0.03, 0.014, lo=lo, hi=hi, closed=True)
    return g.smooth(s) if s else g


def fold(P, along, freq, seed, stretch=.24, lo=.30, hi=1.0):
    """Irregular moulded creases that run in the direction `along` ((3,) or (n,3)); 0..1."""
    d = norm(np.broadcast_to(np.asarray(along, float), P.shape))
    q = nz.warp(P, 5.5, .012, seed + 1, 1)
    q = q - np.sum(q * d, -1, keepdims=True) * d * (1 - stretch)
    return smoothstep(lo, hi, nz.ridged(q, freq * .78, 1, .42, seed)) * smoothstep(-.55, .05, nz.fbm(P, 7, 2, .5, seed + 3))


def rings(a, u, v, freq, seed, shear=0.0, stretch=.26, lo=.30, hi=1.0):
    """The same for a limb: folds that run round it. a: along the limb, u, v: across, all in metres; shear: how much they slant."""
    q = np.stack([a + shear * u, u * stretch, v * stretch], -1) + V(3.1, 1.7, 5.3)
    return fold(q, (0, 1, 0), freq, seed, 1.0, lo, hi)


def ray(f, o, d, tmax=0.45):
    """Where the ray leaves the solid f for good."""
    o, d = np.asarray(o, float), norm(np.asarray(d, float))
    t = np.linspace(0, tmax, 900)
    v = f(o + t[:, None] * d)
    i = np.nonzero(v < 0)[0]
    return o + d * t[i[-1] if len(i) else 0]


def frame(out, up=(0, 0, 1)):
    """Axes of something that sits on a surface: x along it, y outwards, z up."""
    y = norm(np.asarray(out, float))
    z = norm(np.asarray(up, float) - np.dot(up, y) * y)
    return np.stack([np.cross(y, z), y, z], -1)


def rot(axis, deg):
    x, y, z = norm(np.asarray(axis, float))
    a = np.radians(deg)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


# ---------------------------------------------------------------- the man
class Man:
    def __init__(self, h):
        P, J, T = pickle.load(open(WORK / "plastic_man.pkl", "rb"))
        J = dict(J)
        J.update(crowd.pose_fingers([P["body"]], J, T, GRIP, ("Right",)))
        J.update(crowd.pose_fingers([P["body"]], J, T, CUP, ("Left",)))
        self.P, self.J, self.T = P, J, T
        t = time.time()
        b = P["body"]
        g = 0.004
        self.zb = 1.030  # the belt
        keep = WORK / "plastic_fields.pkl"
        if keep.exists() and keep.stat().st_mtime > (WORK / "plastic_man.pkl").stat().st_mtime:
            for k, v in pickle.load(open(keep, "rb")).items():
                setattr(self, k, [sdf.Grid(*q) for q in v] if isinstance(v, list) else sdf.Grid(*v))
            return
        k = crowd.comp_ids(P["shirt"])
        big = np.bincount(k).argmax()
        self.shirt = grid(crowd.select(P["shirt"], vmask=k == big), g, 0.0)
        trim = sdf.from_mesh(crowd.select(P["shirt"], vmask=k != big), g, 0.03, 0.014, lo=self.shirt.lo - 1.01 * g, hi=self.shirt.hi + 1.01 * g)  # collar, pockets, buttons
        n = [min(a, b) for a, b in zip(self.shirt.v.shape, trim.v.shape)]
        self.shirt.v = np.minimum(self.shirt.v[:n[0], :n[1], :n[2]], np.abs(trim.v[:n[0], :n[1], :n[2]]) - .0035)
        self.shirt.smooth(0.0045)
        self.pants = grid(P["pants"], g, 0.0060)
        self.boots = grid(P["boots"], 0.003, 0.0026)
        self.head = grid(b, 0.0022, 0.0018, V(-.12, -.10, 1.38), V(.12, .22, 1.76), True)
        self.eyes = grid(P["eyes"], 0.0022, 0.0, V(-.12, -.10, 1.38), V(.12, .22, 1.76))
        self.hands = []
        for s, sg in SIDES:
            q = b.co[np.sign(b.co[:, 0]) * sg > 0]
            q = q[np.abs(q[:, 0]) > 0.43]
            self.hands.append(grid(b, 0.0022, 0.0018, q.min(0) - .03, q.max(0) + .03, True))
        pack = lambda g: (g.v, g.org, g.h)
        pickle.dump({**{k: pack(getattr(self, k)) for k in ("shirt", "pants", "boots", "head", "eyes")}, "hands": [pack(g) for g in self.hands]}, open(keep, "wb"), protocol=4)
        print("  fields in %.0fs" % (time.time() - t))

    # ---- where on the body
    def arm(self, P, sg):
        """Arc length from the shoulder (m), direction of the bone and the way out from it."""
        s = "Left" if sg < 0 else "Right"
        U, E, W = (self.J[s + k] for k in ("UpperArm", "LowerArm", "Hand"))
        L1, L2 = np.linalg.norm(E - U), np.linalg.norm(W - E)
        a1, a2 = (E - U) / L1, (W - E) / L2
        t1, t2 = (P - U) @ a1, (P - E) @ a2
        low = t2 > 0
        a = np.where(low, L1 + t2, np.minimum(t1, L1))
        ax = np.where(low[:, None], a2, a1)
        r = P - np.where(low[:, None], E + t2[:, None] * a2, U + t1[:, None] * a1)
        return a, ax, r, L1, L2

    def y_seam(self, P):
        """The two halves of the mould meet here."""
        x, z = np.abs(P[:, 0]), P[:, 2]
        J = self.J
        yb = np.interp(z, [0, .06, .10, .52, .93, 1.13, 1.26, 1.48, 1.58, 1.74], [.050, .050, .025, .026, .012, .030, .024, .020, .045, .055])
        ya = np.interp(x, [J["RightUpperArm"][0], J["RightLowerArm"][0], J["RightHand"][0], J["RightMiddleDistal"][0]], [J["RightUpperArm"][1], J["RightLowerArm"][1] + .005, J["RightHand"][1], J["RightMiddleDistal"][1]])
        w = smoothstep(.17, .215, x) * smoothstep(.95, 1.0, z + .25 * smoothstep(.40, .46, x))
        return yb * (1 - w) + ya * w + 0.004 * nz.fbm(P, 6, 2, .5, 901)

    # ---- cloth
    def jacket(self):
        zb = self.zb

        def f(P):
            d = self.shirt(P)
            near = np.abs(d) < 0.05
            if not near.any():
                return d
            Q = P[near]
            x, y, z = Q.T
            ax = np.abs(x)
            tors = smoothstep(.215, .175, ax + .25 * np.maximum(z - 1.36, 0))
            e = d[near]
            # pulled in by the belt, bloused above it
            e = e + tors * (.013 * np.exp(-((z - zb) / .024) ** 2) - .0075 * np.exp(-((z - zb - .075) / .045) ** 2) - .004 * smoothstep(zb - .03, zb - .12, z))
            up = np.stack([.45 * np.sign(x) * smoothstep(0, .1, ax), 0 * x, 1 + 0 * x], -1)
            w = np.exp(-((z - zb - .045) / .055) ** 2) + 0.9 * smoothstep(zb - .015, zb - .06, z)
            e = e - .0105 * fold(Q, up, 17, 905) * w * tors
            diag = np.stack([np.sign(x), 0 * x, .9 + 0 * x], -1)
            e = e - .0085 * fold(Q, diag, 15, 915) * smoothstep(.07, .16, ax) * smoothstep(1.12, 1.20, z) * smoothstep(1.42, 1.33, z) * tors
            e = e - .0060 * fold(Q, np.stack([np.sign(x), 0 * x, -.7 + 0 * x], -1), 13, 925) * smoothstep(0, -.04, y) * smoothstep(1.10, 1.20, z) * tors
            for s, sg in SIDES:
                m = x * sg > .15
                if not m.any():
                    continue
                a, bone, r, L1, L2 = self.arm(Q[m], sg)
                u, v = r @ V(0, 1, 0), r @ norm(np.cross(self.J["RightLowerArm"] - self.J["RightUpperArm"], V(0, 1, 0))) * sg
                s_ = (1 - tors[m]) * smoothstep(L1 + L2 - .006, L1 + L2 - .04, a)
                k = np.exp(-((a - L1) / .075) ** 2)
                e[m] -= s_ * (.0150 * rings(a, u, v, 21, 935 + sg, .35) * k + .0105 * rings(a, u, v, 14, 945 + sg, .85) * (1 - k) * smoothstep(.02, .10, a)
                              + .0080 * rings(a, u, v, 26, 955 + sg, .15) * np.exp(-((a - L1 - L2 + .055) / .035) ** 2))
            d[near] = e
            return d
        return Shape(f, self.shirt.lo, self.shirt.hi, 0.05)

    def trousers(self):
        def f(P):
            d = self.pants(P)
            near = np.abs(d) < 0.06
            Q = P[near]
            if len(Q):
                x, y, z = Q.T
                sg = np.sign(x)
                e = d[near]
                zk = .52
                cx = np.interp(z, [.10, .52, .93], [.19, .149, .107]) * sg
                cy = np.interp(z, [.10, .52, .93], [.017, .030, .0])
                r = np.stack([x - cx, y - cy, 0 * z], -1)
                u, v = r[:, 0], r[:, 1]
                k = np.exp(-((z - zk) / .075) ** 2)
                e = e + .006 * k * (r[:, 1] < 0)
                e = e - .0150 * rings(z, u, v, 18, 965, .40) * k * (.65 + .5 * (r[:, 1] < 0))
                e = e - .0125 * rings(z, sg * u, v, 15, 975, .95) * smoothstep(.62, .74, z) * smoothstep(.96, .88, z)
                e = e - .0085 * rings(z, sg * u, v, 9, 985, -1.2) * smoothstep(.55, .60, z) * smoothstep(.76, .66, z)
                low = smoothstep(.45, .34, z)
                e = e - .0170 * rings(z, u, v, 23, 995, .22) * low - .010 * np.exp(-((z - .295) / .040) ** 2)
                e = smax(e, .247 + .010 * np.sin(np.arctan2(r[:, 1], r[:, 0]) * 3 + sg) - z, .022)
                d[near] = e
            return np.maximum(d, .225 - P[:, 2])
        return Shape(f, self.pants.lo, self.pants.hi, 0.06)

    # ---- head
    def helmet(self):
        C, R = V(0, .058, 1.622), V(.117, .143, .128)
        rim = lambda y: 1.577 + .070 * smoothstep(.070, .185, y) - .004 * smoothstep(.0, -.08, y)

        def f(P):
            z0 = rim(P[:, 1])
            fl = 1 + (.105 + .05 * smoothstep(.10, .20, P[:, 1])) * smoothstep(.055, 0, P[:, 2] - z0) ** 1.6
            q = (P - C) / np.stack([R[0] * fl, R[1] * fl, np.full(len(P), R[2])], -1)
            k0 = np.linalg.norm(q, axis=1)
            d = (k0 - 1) * .120
            return smax(d, z0 - P[:, 2], .007)
        return Shape(f, C - V(.14, .175, .06), C + V(.14, .18, .14), .03)

    def face(self, melted):
        """Head with a moulded chin strap."""
        base = Shape(lambda P: np.minimum(self.head(P), self.eyes(P) - .0004), self.head.lo, self.head.hi, .02)
        if melted:  # the heat took his left side
            import scipy.ndimage as nd
            g = self.head
            sg = sdf.Grid(nd.gaussian_filter(np.minimum(g.v, 0.05), .0105 / g.h), g.org, g.h)

            def soft_side(P):
                w = smoothstep(-.008, -.045, P[:, 0]) * smoothstep(1.47, 1.52, P[:, 2]) * smoothstep(1.70, 1.64, P[:, 2]) * smoothstep(.02, .09, P[:, 1])
                sag = nz.fbm(P * [1, 1, .35], 42, 2, .5, 71)
                return np.minimum(self.head(P), self.eyes(P) - .0004) * (1 - w) + w * (sg(P + np.stack([0 * w, 0 * w, .012 * w], -1)) - .0020 - .0032 * sag)
            base = Shape(soft_side, self.head.lo, self.head.hi, .02)
        a, c = V(0, .080, 1.606), V(0, .146, 1.486)
        d = norm(c - a)
        n = V(0, -d[2], d[1])

        def f(P):
            h = base(P)
            s = np.maximum(np.abs((P - c) @ n) - .0062, h - .0042)
            s = np.maximum(s, np.maximum(P[:, 2] - 1.615, .02 - P[:, 1]))
            return smin(h, s, .0025)
        g = Shape(f, base.lo, base.hi, .02)
        return g


def pouch(o, F, w, hh, t, flap=.42):
    """Pocket with a flap and a stud: centre o on the surface, frame F (x along, y out, z up)."""
    b = box(o + F[:, 1] * t * .4, (w / 2, t, hh / 2), .007, F)
    fl = box(o + F[:, 1] * (t * .4 + .004) + F[:, 2] * hh * (.5 - flap / 2 + .015), (w / 2 + .0028, t + .0015, hh * flap / 2 + .002), .006, F)
    st = ellipsoid(o + F[:, 1] * (t * 1.4 + .0055) + F[:, 2] * hh * (.5 - flap * .78), .0052)
    return blend((b, 0), (fl, .0015), (st, .002))


def gear(m, jk, who):
    """Belt with cartridge pockets, braces, bottle, pack, bayonet or rocket bag."""
    zb = m.zb
    out = []

    def belt(P):
        z = zb - .006 * smoothstep(-.05, .15, P[:, 1])
        a, b = jk(P) - .0085, np.abs(P[:, 2] - z) - .0235
        r = .004
        return np.maximum(np.minimum(np.maximum(a + r, b + r), 0) + np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0)) - r, np.abs(P[:, 0]) - .21)
    out.append((Shape(belt, V(-.21, -.18, zb - .05), V(.21, .22, zb + .05), .03), .0060))

    def at(az, z, off=0.0, base=None):
        a = np.radians(az)
        d = V(np.sin(a), np.cos(a), 0)
        o = V(.045 * np.sin(a), .035, z)
        p = ray(base or jk, o, d)
        q1, q2 = ray(base or jk, o + V(np.cos(a), -np.sin(a), 0) * .012, d), ray(base or jk, o - V(np.cos(a), -np.sin(a), 0) * .012, d)
        nn = norm(np.cross(q1 - q2, V(0, 0, 1)))
        nn = nn * np.sign(nn @ d)
        return p + nn * off, frame(nn)
    if who == "rifle":
        for az in (-88, -66, -46, -28, 28, 46, 66, 88):
            o, F = at(az, zb - .012, .006)
            out.append((pouch(o, F, .052, .078, .0125), .002))
    else:
        for az in (-30, 30):
            o, F = at(az, zb - .012, .006)
            out.append((pouch(o, F, .070, .088, .016), .002))
    o, F = at(0, zb, .009)  # buckle
    out.append((box(o, (.027, .005, .024), .003, F), .0015))
    out.append((box(o + F[:, 1] * .003, (.017, .005, .014), .002, F), .0008))
    # braces
    def braces(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        fr = y > .035
        xc = np.where(fr, np.interp(z, [zb, 1.40], [.083, .096]), np.interp(z, [zb, 1.40], [.055, .092]))
        a, b = jk(P) - .0105, np.abs(x - xc) - .0170
        r = .0032
        return np.maximum(np.minimum(np.maximum(a + r, b + r), 0) + np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0)) - r, zb - z)
    out.append((Shape(braces, V(-.13, -.16, zb), V(.13, .22, 1.50), .03), .002))
    # bottle on his right hip
    o, F = at(126, zb - .085, .020)
    bt = blend((box(o, (.050, .024, .066), .023, F), 0), (cone(o + F[:, 2] * .060, o + F[:, 2] * .086, .015, .013), .006), (box(o - F[:, 2] * .012, (.0535, .0275, .052), .022, F), .002), (box(o + F[:, 1] * .022 + F[:, 2] * .010, (.010, .008, .045), .003, F), .002))
    out.append((bt, .004))
    # pack
    yk = ray(jk, V(0, .03, 1.28), V(0, -1, 0))[1]
    if who == "rifle":
        c = V(0, yk - .040, 1.265)
        K = blend((box(c, (.118, .056, .135), .030), 0), (box(c + V(0, -.004, .058), (.124, .060, .083), .028), .002), (cone(c + V(-.120, -.004, -.172), c + V(.120, -.004, -.172), .043, .043), .006))
        for x in (-.062, .062):
            K = blend((K, 0), (box(c + V(x, -.048, -.030), (.0095, .020, .165), .004), .0015), (box(c + V(x, -.066, -.030), (.014, .0055, .011), .002), .001))
        K = blend((K, 0), (chain([c + V(.146, -.01, .125), c + V(.146, -.012, -.08)], [.013, .012]), .004), (box(c + V(.146, -.012, -.125), (.013, .050, .066), .010), .004))  # the shovel
        out.append((K, .006))
        o, F = at(-104, zb - .118, .012)  # bayonet scabbard
        F = F @ rot((0, 1, 0), 7)
        out.append((blend((box(o, (.0165, .0100, .112), .006, F), 0), (box(o + F[:, 2] * .148, (.0125, .0090, .042), .006, F), .002), (box(o + F[:, 2] * .106, (.030, .0095, .0065), .003, F), .0015)), .003))
    else:
        c = V(0, yk - .052, 1.215)  # rocket bag: three warheads look out of it
        K = blend((box(c, (.112, .062, .170), .026), 0), (box(c + V(0, -.003, -.120), (.117, .066, .012), .005), .002), (box(c + V(0, -.003, .060), (.117, .066, .012), .005), .002))
        for x, y in ((-.066, .004), (.000, -.018), (.066, .004)):
            q = c + V(x, y, .175)
            K = blend((K, 0), (cone(q - V(0, 0, .06), q + V(0, 0, .055), .0275, .0275), .003), (cone(q + V(0, 0, .055), q + V(0, 0, .118), .0270, .0085), .002), (cone(q + V(0, 0, .118), q + V(0, 0, .140), .0070, .0060), .002))
        out.append((K, .006))
        o, F = at(-104, zb - .085, .014)
        out.append((pouch(o, F, .105, .125, .026, .5), .003))
    return out


def bites(P, marks):
    """Tooth marks: (centre, way in, the way the jaw pulled, radius, depth): pits with a pushed-up rim, dragged out. Returns what to add to the distance."""
    e = np.zeros(len(P))
    for c, n, u, r, dp in marks:
        q = P - c
        t, a, b = q @ n, q @ u, q @ np.cross(n, u)
        a = np.where(a > 0, a / 2.6, a)
        rr = np.sqrt(a * a + b * b) / r
        m = np.abs(t) < .035
        e += m * (dp * np.exp(-(rr / .62) ** 2.4) - .34 * dp * np.exp(-((rr - 1.25) / .34) ** 2))
    return e


def jaws(c, n, up, seed, r=.040, k=5, size=.0062, depth=.0085, gap=.034):
    """Two rows of teeth that closed on something at c and pulled."""
    g = np.random.default_rng(seed)
    n = norm(np.asarray(n, float))
    up = norm(np.asarray(up, float) - np.dot(up, n) * n)
    x = np.cross(up, n)
    out = []
    for s in (-1, 1):
        for i in range(k):
            if g.random() < .18:
                continue
            a = np.radians(-68 + 136 * i / (k - 1) + g.uniform(-9, 9))
            big = (1.55 if i in (0, k - 1) else .8) * g.uniform(.8, 1.2)
            o = np.asarray(c) + x * (np.sin(a) * r + .3 * s * gap) + up * s * (gap * .5 + np.cos(a) * r * .55 - r * .3)
            d = norm(-s * up + g.uniform(-.5, .5) * x)
            out.append((o, n, d, size * big, depth * big))
    return out


def soldier(who, h):
    sdf.EXACT = 0.030
    m = Man(h)
    J = m.J
    jk, tr = m.jacket(), m.trousers()
    k_ = [(jk, 0), (tr, .010), (m.boots, .004), (m.face(who == "rifle"), .003)] + [(g, .003) for g in m.hands]
    body = blend(*k_)
    helm = m.helmet()
    drops = []
    if who == "rifle":  # somebody had a magnifying glass and a long summer
        rng = np.random.default_rng(8)
        fc = m.face(True)
        for az, z0, z1, r in ((-19, 1.598, 1.540, .0105), (-34, 1.600, 1.492, .0125), (-50, 1.590, 1.452, .0150), (-65, 1.585, 1.436, .0120), (-83, 1.575, 1.420, .0135)):
            d = V(np.sin(np.radians(az)), np.cos(np.radians(az)), 0)
            p, n = [], 9
            for i, z in enumerate(np.linspace(z0, z1, n)):
                q = ray(fc, V(0, .055, z), d, .14) - d * r * .30
                if p and np.dot(q - p[-1], d) < -.007:  # past the jaw it hangs free
                    q = p[-1] + V(0, 0, z - p[-1][2]) + d * -.003
                p.append(q + V(.0022, .0022, 0) * rng.normal(size=3))
            t = np.linspace(0, 1, n)
            rr = r * (1.25 - 1.0 * t ** .8 + .55 * smoothstep(.72, 1.0, t))
            drops.append((chain(p, list(rr), .006), .016))
    W = [(body, 0), (helm, .003)] + drops + gear(m, jk, who)
    whole = blend(*W)
    marks = []
    if who == "rifle":
        marks += jaws(V(.110, .055, 1.690), (-.85, 0, -.45), (.3, 1, 0), 3)
        marks += jaws(V(.215, .055, .700), (-1, -.1, 0), (0, .5, 1), 4, .046)
    else:
        marks += jaws(V(-.045, -.055, 1.700), (.3, .75, -.55), (1, .3, 0), 5, .046)
        marks += jaws(J["LeftLowerArm"] + V(-.030, .02, .035), (.5, -.2, -.8), (0, 1, 0), 6)
        marks += jaws(V(-.225, .04, .420), (1, -.15, 0), (0, .4, 1), 7)
    es = m.y_seam

    def f(P):
        d = whole(P)
        near = np.abs(d) < .03
        Q = P[near]
        if len(Q):
            e = d[near]
            y = Q[:, 1] - es(Q)
            e = e - .0011 * smoothstep(-.0016, .0016, y) - .0030 * np.exp(-(y / .0030) ** 2) * (.75 + .5 * nz.fbm(Q, 25, 2, .5, 77))
            e = e + bites(Q, marks)
            d[near] = e
        return d
    full = Shape(f, whole.lo, whole.hi, .03)
    t = time.time()
    p = sdf.mesh(full, h=h, name="skin")
    print("  %d faces in %.0fs" % (len(p.lt), time.time() - t))
    p.extra["yseam"] = p.co[:, 1] - es(p.co)
    p.extra["helmet"] = smoothstep(.004, 0.0, helm(p.co))
    p.extra["gear"] = smoothstep(.003, 0.0, np.min([g(p.co) for g, _ in W[2 + len(drops):]], 0))
    p.extra["melt"] = np.max([smoothstep(.010, 0.0, g(p.co)) for g, _ in drops], 0) if drops else np.zeros(len(p.co))
    p.extra["hand"] = smoothstep(.003, 0, np.minimum(*[g(p.co) for g in m.hands]))
    p.extra["bite"] = np.clip(np.max([np.exp(-(np.linalg.norm(p.co - c, axis=1) / (2.4 * r)) ** 2) for c, _, _, r, _ in marks], 0), 0, 1)
    p.mat = {"color": (.10, .26, .08)}
    return m, p


# ---------------------------------------------------------------- what they carry (own frame: y forward, z up, the right hand at 0)
def plate(poly, half, r, x0=0.0):
    """Side view (y, z) cut out of a plate, edges rounded."""
    A = np.asarray(poly, float)
    B_ = np.roll(A, -1, 0)

    def f(P):
        q = P[:, 1:3]
        d2 = np.full(len(q), 1e9)
        inside = np.zeros(len(q), bool)
        for a, b in zip(A, B_):
            e, w = b - a, q - a
            t = np.clip(w @ e / (e @ e), 0, 1)
            v = w - t[:, None] * e
            d2 = np.minimum(d2, (v * v).sum(1))
            c = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
            inside ^= c & (q[:, 0] < (b[0] - a[0]) * (q[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        d2 = np.where(inside, -1, 1) * np.sqrt(d2) + r
        dx = np.abs(P[:, 0] - x0) - half + r
        return np.minimum(np.maximum(d2, dx), 0) + np.hypot(np.maximum(d2, 0), np.maximum(dx, 0)) - r
    return Shape(f, V(x0 - half, *A.min(0)), V(x0 + half, *A.max(0)), .03)


def strap2(path, half, t):
    """Band that runs in the plane of the weapon."""
    A = np.asarray(path, float)

    def f(P):
        q = P[:, 1:3]
        d2 = np.full(len(q), 1e9)
        for a, b in zip(A[:-1], A[1:]):
            e, w = b - a, q - a
            v = w - np.clip(w @ e / (e @ e), 0, 1)[:, None] * e
            d2 = np.minimum(d2, (v * v).sum(1))
        a, b = np.sqrt(d2) - t, np.abs(P[:, 0]) - half
        return np.maximum(a, b)
    return Shape(f, V(-half, *(A.min(0) - t)), V(half, *(A.max(0) + t)), .03)


def ring(y, w, r, z, inner=0.0, rnd=.003):
    """Disc or ring round an axis along y at height z."""
    def f(P):
        a, b = np.hypot(P[:, 0], P[:, 2] - z), np.abs(P[:, 1] - y)
        u, v = np.maximum(a - r, inner - a) + rnd, b - w + rnd
        return np.minimum(np.maximum(u, v), 0) + np.hypot(np.maximum(u, 0), np.maximum(v, 0)) - rnd
    return Shape(f, V(-r, y - w, z - r), V(r, y + w, z + r), .03)


BEND = {"rifle": (.42, V(.030, 0, -.040), .62), "bazooka": (.20, V(-.010, 0, -.034), .62)}  # soft plastic: from here on it droops, so much at that distance


def bent(who, P, s=1):
    y0, b, L = BEND[who]
    return P + s * b * (np.maximum(P[:, 1:2] - y0, 0) / L) ** 2


def weapon(who, h):
    if who == "rifle":
        w = blend((plate([(-.335, -.122), (-.342, .000), (-.305, .013), (-.10, -.002), (-.03, -.006), (.07, -.002), (.07, -.040), (-.015, -.046), (-.075, -.056)], .0205, .010), 0),
                  (box(V(0, .335, -.010), (.0225, .275, .0235), .011), .010), (cone(V(0, .30, .016), V(0, .60, .014), .0190, .0165), .004), (box(V(0, .185, .026), (.0155, .115, .0230), .006), .003),
                  (box(V(.019, .24, .010), (.006, .14, .0065), .003), .002), (box(V(0, .085, .056), (.0125, .0105, .0130), .004), .003), (cone(V(0, .57, .014), V(0, .775, .014), .0112, .0112), .003),
                  (cone(V(0, .60, -.007), V(0, .745, -.007), .0100, .0100), .004), (box(V(0, .742, .004), (.0095, .0095, .0230), .004), .004), (box(V(0, .742, .040), (.0055, .0080, .0135), .003), .003),
                  (ellipsoid(V(0, .054, -.052), (.0062, .040, .030)), .004), (box(V(0, .130, -.040), (.0150, .032, .0100), .004), .003),
                  (strap2([(.505, -.036), (.42, -.066), (.24, -.092), (.05, -.106), (-.12, -.112), (-.245, -.116)], .0110, .0036), .003), (box(V(0, .505, -.036), (.0125, .008, .010), .003), .002),
                  (plate([(.735, -.032), (.80, -.034), (1.00, -.024), (1.042, -.014), (1.00, -.008), (.735, -.010)], .0050, .0022), .003), (box(V(0, .690, -.021), (.0120, .055, .0125), .005), .003))
        tip = V(0, .787, .014)
        marks = jaws(V(.020, -.265, -.055), (-1, 0, 0), (0, .4, 1), 9, .034, 4)
    else:
        z = .096
        tube = Shape(lambda P: np.maximum(np.hypot(P[:, 0], P[:, 2] - z) - .0370, np.abs(P[:, 1] - .12) - .690), V(-.037, -.57, z - .037), V(.037, .81, z + .037), .04)
        w = blend((tube, 0), (ring(.800, .0085, .0560, z), .010), (ring(-.560, .0100, .0530, z), .006), (ring(-.300, .0075, .0405, z), .002), (ring(-.070, .0075, .0405, z), .002), (ring(.360, .0075, .0405, z), .002), (ring(.560, .0075, .0405, z), .002),
                  (ring(-.505, .0035, .0415, z), .0015), (ring(-.485, .0035, .0415, z), .0015), (ring(-.465, .0035, .0415, z), .0015),
                  (plate([(-.245, .070), (-.262, -.010), (-.225, -.018), (-.150, .012), (-.090, .036), (-.085, .070)], .0190, .008), .005),
                  (box(V(0, -.004, .010), (.0145, .0190, .0600), .007, rot((1, 0, 0), -10)), .006), (ellipsoid(V(0, .040, .030), (.0060, .034, .024)), .004), (box(V(0, .245, .012), (.0145, .0175, .0560), .007), .006),
                  (box(V(-.043, .150, .118), (.0050, .048, .0300), .003), .004), (box(V(0, -.375, .142), (.0130, .0380, .0150), .005), .004), (strap2([(-.375, .150), (-.43, .140), (-.500, .136)], .003, .003), .002))
        bore = Shape(lambda P: np.maximum(np.hypot(P[:, 0], P[:, 2] - z) - .0290, .300 - np.abs(P[:, 1] - .12)), V(-.03, -.60, z - .03), V(.03, .84, z + .03), .03)
        w = minus(w, bore, .003)
        tip = V(0, .815, z)
        marks = jaws(V(.030, .650, z + .020), (-1, 0, -.6), (0, 1, .2), 10, .040, 5)
    e = max(np.abs(BEND[who][1]).max(), .001) + .01

    def f(P):
        Q = bent(who, P, -1)
        d = w(Q)
        near = np.abs(d) < .02
        if near.any():
            d[near] = d[near] - .0026 * np.exp(-(Q[near][:, 0] / .0026) ** 2) + bites(Q[near], marks)
        return d
    p = sdf.mesh(Shape(f, w.lo - e, w.hi + e, .03), h=h, name="gun")
    q = bent(who, np.stack([tip, tip - V(0, .03, 0)]))
    p.extra["bite"] = np.clip(np.max([np.exp(-(np.linalg.norm(p.co - c, axis=1) / (2.4 * r)) ** 2) for c, _, _, r, _ in marks], 0), 0, 1)
    p.mat = {"color": (.10, .26, .08)}
    return p, q[0], norm(q[0] - q[1])


def look(p, path, views=None, col=(.13, .30, .10), size=(440, 640), cols=4):
    H = p.co[:, 2].max()
    ims, lab = [], []
    for nm, a, at, dist, z, fov in views or (("front", 0, (0, .02, H * .5), 2.6 * H, H * .55, 24), ("three-quarter", 35, (0, .02, H * .5), 2.6 * H, H * .6, 24), ("side", 90, (0, .02, H * .5), 2.6 * H, H * .55, 24), ("back", 180, (0, .02, H * .5), 2.6 * H, H * .6, 24),
                                             ("chest", 25, (0, .03, 1.25), 1.5, 1.35, 24), ("face", -25, (0, .06, 1.60), .95, 1.62, 20), ("back 3/4", 215, (0, 0, 1.2), 1.7, 1.4, 26), ("legs", 40, (0, 0, .42), 1.9, .7, 26)):
        r = np.radians(a)
        eye = (at[0] + np.sin(r) * dist, at[1] + np.cos(r) * dist, z)
        ims.append(soft.render(p.co, p.lv[p.tris()], p.vnormals(), np.full((len(p.co), 3), 1.) * np.array(col), eye=eye, at=at, fov=fov, size=size, ss=2))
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
    lk = "--look" in a
    for who in [x for x in a if not x.startswith("--")]:
        t = time.time()
        g, tip, aim = weapon(who, min(h, .0026))
        look(g, WORK / ("sculpt_plastic_%s_gun.png" % who), (("side", 90, (0, .25, 0), 2.2, .1, 36), ("other side", -90, (0, .25, 0), 2.2, .1, 36), ("front", 20, (0, .5, 0), 1.6, .4, 26), ("back", 150, (0, -.2, 0), 1.3, .3, 26)), size=(700, 330), cols=2)
        if "--gun" in a:
            continue
        m, p = soldier(who, h)
        pickle.dump(dict(J=m.J, T=m.T, src=m.P, skin=p, gun=g, tip=tip, aim=aim), open(WORK / ("sculpt_plastic_%s.pkl" % who), "wb"), protocol=4)
        print(who, "sculpted in %.0fs" % (time.time() - t))
        if lk:
            look(p, WORK / ("sculpt_plastic_%s.png" % who))
