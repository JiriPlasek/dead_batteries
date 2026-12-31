"""X-ray skeleton, step 1 (venv): python xray_sdf.py [skull jaw humerus forearm femur shin ribs]
Clean dense meshes in the pose of the original bones (lib/bp3d.py): the skull united into one shell, and the broken bones.
A bone breaks in a distance field: it is divided into jagged cells that fit together without a gap, every cell becomes a mesh of
its own and is then moved. Each vertex remembers where it was before (extra cx, cy, cz), that is the blend shape "closed".
Extra: cut = 1 on fresh fracture faces, mar = 1 in the marrow canal, pc = number of the piece.  -> .cache/work/xray/<name>.pkl"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import bp3d as bp, noise as nz, sdf  # noqa
from lib.part import Part

OUT = WORK / "xray"
OUT.mkdir(exist_ok=True)
M = bp.marks()
JOBS = {}


def job(fn):
    JOBS[fn.__name__] = fn
    return fn


# ---------------------------------------------------------------- tools
def rot(axis, deg):
    a = norm(np.asarray(axis, float))
    t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


class Move:
    """Turn about a point, then a shift."""

    def __init__(self, pivot=(0, 0, 0), axis=(0, 0, 1), deg=0.0, shift=(0, 0, 0)):
        self.p, self.R, self.s = np.asarray(pivot, float), rot(axis, deg), np.asarray(shift, float)

    def __call__(self, P):
        return (P - self.p) @ self.R.T + self.p + self.s

    def then(self, other):
        m = Move()
        a, b = self, other
        m.__class__ = _Chain
        m.f = (a, b)
        return m


class _Chain(Move):
    def __call__(self, P):
        return self.f[1](self.f[0](P))


tri = lambda x: 2 * np.abs(2 * (x - np.floor(x + 0.5))) - 1  # triangle wave, period 1


def hollow(B, a, c, half, t):
    """Marrow canal: the inside of the shaft, t metres below the surface, half metres to both sides of c."""
    def f(P):
        s = np.abs((P - c) @ a)
        return np.maximum(B(P), -(B(P) + t * (1 + 0.22 * nz.fbm(P, 160, 2, 0.5, 5)) + 0.22 * np.maximum(s - 0.5 * half, 0)))
    return sdf.Shape(f, B.lo, B.hi, 0.02)


def jagged(c, a, u, slope=(0.6, 0.0), amp=0.0045, teeth=(3, 7), seed=1, fine=0.0016, r=0.008):
    """Signed distance along the axis a to a splintered fracture surface through c. u: a direction across the bone."""
    a, u = norm(a), norm(u - np.dot(u, norm(a)) * norm(a))
    v = np.cross(a, u)
    rng = np.random.default_rng(seed)
    ph = rng.random(4)
    k = 1 / np.sqrt(1 + slope[0] ** 2 + slope[1] ** 2 + (amp / r) ** 2 * 0.5)

    def f(P):
        q = P - c
        x, y = q @ u, q @ v
        g = np.arctan2(y, x) / (2 * np.pi)
        e = smoothstep(0, r, np.hypot(x, y))
        j = slope[0] * x + slope[1] * y + amp * e * (tri(g * teeth[0] + ph[0]) + 0.55 * tri(g * teeth[1] + ph[1]) + 0.3 * tri(g * (teeth[1] * 2 + 3) + ph[2]))
        j = j + fine * nz.fbm(P, 320, 3, 0.6, seed + 7) + fine * 0.8 * tri(nz.fbm(P, 90, 2, 0.5, seed + 9) * 2)
        return (q @ a - j) * k
    return f


def shard(c, a, size, seed=1, bias=0.0008):
    """Cell of a splinter: a rough lens around c, longest along a. size: half lengths (across, across, along)."""
    a = norm(a)
    rng = np.random.default_rng(seed + 100)
    u = norm(np.cross(a, rng.normal(size=3)))
    R = np.stack([u, np.cross(a, u), a], -1)
    s = np.asarray(size, float)

    def f(P):
        q = P + 0.0012 * np.stack([nz.fbm(P, 260, 2, 0.6, seed + i) for i in range(3)], -1)
        q = (q - c) @ R / s
        return (np.max([np.abs(q[:, 0] + 0.35 * q[:, 2]), np.abs(q[:, 1] - 0.3 * q[:, 2]), np.abs(q[:, 2]) + 0.55 * np.abs(q[:, 0])], 0) - 1) * s.min() - bias
    return f


def cells(H, G, gap=0.00025, soft=0.3):
    """Cuts the solid H into one shape per cell function (the lowest one wins). The first two may be the two sides of one surface."""
    out = []
    for i in range(len(G)):
        def f(P, i=i):
            h = H(P)
            v = np.stack([g(P) for g in G])
            o = np.delete(v, i, 0).min(0)
            return np.maximum(h, (v[i] - o) * 0.5 + gap)
        out.append(sdf.Shape(f, H.lo, H.hi, H.m))
    return out


def two(f, k=0.16):
    """The two sides of a fracture surface; k < 1 lets splinters win far away from it."""
    return [lambda P: k * f(P), lambda P: -k * f(P)]


def build(name, solid, outer, shapes, moves, h, cort=0.004, out_extra=None):
    """Meshes every shape, marks the fresh faces and moves the pieces."""
    P0, P1, F, X, n = [], [], [], [], 0
    for k, (s, mv) in enumerate(zip(shapes, moves)):
        try:
            m = sdf.mesh(s, h=h, project=2, name=name)
        except IndexError:  # lost against its neighbours
            print("   piece", k, "is empty")
            continue
        t = m.lv[m.tris()]
        lab = bp.shells(m.co, t)
        cnt = np.bincount(lab)
        keep = cnt[lab] >= (0.25 * cnt.max() if k > 1 else 0.04 * cnt.max())
        t = t[keep[t].all(1)]
        u, j = np.unique(t, return_inverse=True)
        co = m.co[u]
        t = j.reshape(-1, 3)
        d = -outer(co)
        cut = smoothstep(0.0003, 0.0010, d)
        mar = smoothstep(cort * 0.75, cort * 0.95, d) * 1.0
        P0.append(co)
        P1.append(mv(co) if mv is not None else co)
        F.append(t + n)
        X.append(np.stack([cut, mar, np.full(len(co), float(k))], -1))
        n += len(co)
        print("   piece", k, len(t), "triangles", np.round((co.max(0) - co.min(0)) * 1000).astype(int).tolist(), "mm", flush=True)
    P0, P1, F, X = np.concatenate(P0), np.concatenate(P1), np.concatenate(F), np.concatenate(X)
    p = Part(name, P1, np.full(len(F), 3), F.ravel(), None, np.zeros((len(P1), 1)),
             extra=dict(cx=P0[:, 0], cy=P0[:, 1], cz=P0[:, 2], cut=X[:, 0], mar=X[:, 1], pc=X[:, 2]))
    return p


def save(name, p):
    pickle.dump(p, open(OUT / (name + ".pkl"), "wb"), protocol=4)
    print(name, "saved:", p.ntris(), "triangles", flush=True)


def long_bone(name, part_, top, end, c, side, cort, canal, slope, amp, teeth, seed, open_, shards, h=0.0009, pull=0.004, kink=None):
    """Breaks a shaft between the joints top and end at c (fraction). side: direction in which the broken ends give way.
    open_: how far the two ends move apart sideways (m, upper and lower one)."""
    B = sdf.from_mesh(part_, h, 0.008, 0.004, closed=True)
    a = norm(end - top)
    C = top + (end - top) * c
    near = part_.co[np.abs((part_.co - C) @ a) < 0.03]
    C = C + ((near.mean(0) - C) - a * ((near.mean(0) - C) @ a))  # the shaft bends: middle of the bone, not of the line
    H = hollow(B, a, C, canal, cort)
    side = norm(side - a * (side @ a))
    f = jagged(C, a, side, slope, amp, teeth, seed)
    G = two(f)
    r = np.linalg.norm(near - near.mean(0) - np.outer((near - near.mean(0)) @ a, a), axis=1).mean()
    v = np.cross(a, side)
    rng = np.random.default_rng(seed)
    mv = []
    La, Lb = np.linalg.norm(C - top), np.linalg.norm(end - C)
    hinge = np.cross(a, side)
    mv.append(Move(top, hinge, np.degrees(open_[0] / La), a * pull))
    mv.append(Move(end, hinge, np.degrees(open_[1] / Lb), -a * pull))
    if kink:
        mv[1] = Move(end, a, kink).then(mv[1])
    for i, (ang, along, size, fly, turn) in enumerate(shards):
        t = np.radians(ang)
        d = side * np.cos(t) + v * np.sin(t)
        p = C + d * r * 0.85 + a * along
        G.append(shard(p, norm(a + 0.22 * rng.normal(size=3)), np.asarray(size) * 1.35, seed + 11 * i))
        mv.append(Move(p, rng.normal(size=3), turn, d * fly * 1.25 + a * along * 0.8 + side * 0.25 * (open_[0] + open_[1])))
    return build(name, H, B, cells(H, G), mv, h, cort)


X, Y, Z = np.eye(3)


# ---------------------------------------------------------------- limbs (left side; the right one is the mirror image)
@job
def humerus():
    b = bp.bone("humerus")
    a = norm(M["elbow"] - M["shoulder"])
    p = long_bone("humerus_broken", b, M["shoulder"], M["elbow"], 0.56, -X + 0.35 * Y, 0.0040, 0.085, (0.90, 0.40), 0.0100, (3, 7), 3, (0.0200, -0.0225),
                  [(20, 0.004, (0.0058, 0.0040, 0.0165), 0.016, 38), (150, -0.006, (0.0050, 0.0035, 0.0120), 0.012, -30), (265, 0.008, (0.0042, 0.0032, 0.0105), 0.014, 55),
                   (75, -0.011, (0.0036, 0.0030, 0.0080), 0.020, 80), (320, 0.013, (0.0034, 0.0028, 0.0075), 0.018, -65)], h=0.0009, pull=0.0085)
    save("humerus_broken", p)


@job
def forearm():
    out = []
    for nm, top, end, c, seed, off, op in (("radius", M["radial_head"], M["radius_end"], 0.60, 11, -X * 0.4 + Y, (0.0125, -0.0150)), ("ulna", M["elbow"], M["ulna_head"], 0.53, 17, X * 0.15 + Y, (0.0095, -0.0140))):
        b = bp.bone(nm)
        out.append(long_bone(nm, b, top, end, c, off, 0.0026, 0.060, (0.80, -0.35), 0.0062, (3, 5), seed, op,
                             [(10, 0.002, (0.0036, 0.0028, 0.0100), 0.010, 42), (170, -0.004, (0.0030, 0.0025, 0.0085), 0.009, -50), (280, 0.006, (0.0028, 0.0024, 0.0065), 0.013, 70)], h=0.0007, pull=0.0060))
    save("forearm_broken", merge("forearm_broken", *out))


@job
def femur():
    b = bp.bone("femur")
    p = long_bone("femur_broken", b, M["hip"], M["knee"], 0.52, -X + 0.5 * Y, 0.0058, 0.13, (1.05, 0.5), 0.0145, (3, 7), 23, (0.0250, -0.0280),
                  [(15, 0.006, (0.0085, 0.0056, 0.0260), 0.020, 32), (140, -0.010, (0.0070, 0.0050, 0.0190), 0.015, -28), (250, 0.012, (0.0056, 0.0044, 0.0150), 0.019, 60),
                   (70, -0.018, (0.0048, 0.0038, 0.0110), 0.026, 85), (310, 0.021, (0.0046, 0.0036, 0.0105), 0.024, -70)], h=0.0011, pull=0.0110)
    save("femur_broken", p)


@job
def shin():
    t = long_bone("tibia", bp.bone("tibia"), M["knee"] - [0, 0, 0.02], M["ankle"], 0.60, -X * 0.4 + Y, 0.0050, 0.11, (0.95, -0.45), 0.0110, (3, 7), 31, (0.0180, -0.0215),
                  [(12, 0.005, (0.0074, 0.0050, 0.0220), 0.017, 34), (150, -0.008, (0.0060, 0.0044, 0.0160), 0.013, -33), (260, 0.010, (0.0048, 0.0038, 0.0125), 0.017, 60),
                   (65, -0.015, (0.0042, 0.0034, 0.0095), 0.023, 90)], h=0.0010, pull=0.0090)
    fb = bp.bone("fibula")
    top, end = fb.co[np.argsort(-fb.co[:, 2])[:20]].mean(0), fb.co[np.argsort(fb.co[:, 2])[:20]].mean(0)
    f = long_bone("fibula", fb, top, end, 0.44, -X * 0.8 + Y * 0.5, 0.0024, 0.09, (0.7, 0.3), 0.0055, (3, 5), 37, (0.0120, -0.0140),
                  [(30, 0.003, (0.0034, 0.0026, 0.0095), 0.011, 48), (200, -0.005, (0.0028, 0.0024, 0.0070), 0.010, -60)], h=0.0008, pull=0.0065)
    save("shin_broken", merge("shin_broken", t, f))


def merge(name, *ps):
    n, co, lv, ex = 0, [], [], {k: [] for k in ps[0].extra}
    pc = 0
    ex["el"] = []  # which of them
    for i, p in enumerate(ps):
        p.extra["el"] = np.full(len(p.co), float(i))
        co.append(p.co)
        lv.append(p.lv + n)
        n += len(p.co)
        for k in ex:
            ex[k].append(p.extra[k] + (pc if k == "pc" else 0))
        pc = max(ex["pc"][-1].max() + 1, pc) if "pc" in ex else 0
    lv = np.concatenate(lv)
    return Part(name, np.concatenate(co), np.full(len(lv) // 3, 3), lv, None, np.zeros((n, 1)), extra={k: np.concatenate(v) for k, v in ex.items()})


# ---------------------------------------------------------------- ribs 5 to 8 of the left side, broken where a hook lands
@job
def ribs():
    out = []
    for i, (deg, seed, back, front) in {4: (100, 41, 0.005, -0.017), 5: (108, 43, 0.007, -0.024), 6: (103, 47, 0.006, -0.021), 7: (112, 53, 0.004, -0.014)}.items():
        b = bp.bone("ribs_l", k=i)
        # middle line of the rib by azimuth about the middle of the chest
        c0 = np.array([0.0, 0.085, 0.0])
        az = np.degrees(np.arctan2(-(b.co[:, 0] - c0[0]), b.co[:, 1] - c0[1]))  # 0 = front, 90 = left, 180 = back
        mid = lambda g: b.co[np.argsort(np.abs(az - g))[:60]].mean(0)
        C, a = mid(deg), norm(mid(deg - 7) - mid(deg + 7))  # towards the front
        B = sdf.from_mesh(b, 0.0008, 0.006, 0.004, closed=True)
        H = hollow(B, a, C, 0.035, 0.0020)
        outw = norm((C - c0) * [1, 1, 0])
        outw = norm(outw - a * (outw @ a))
        f = jagged(C, a, outw, (0.70, 0.35), 0.0055, (3, 5), seed, 0.0012, 0.005)
        G = two(f)
        head, tip = b.co[np.argmax(az)], b.co[np.argmin(az)]
        up = np.cross(a, outw)
        L0, L1 = np.linalg.norm(C - head), np.linalg.norm(tip - C)
        s0 = np.sign((np.cross(up, C - head)) @ outw)
        s1 = np.sign((np.cross(up, C - tip)) @ outw)
        mv = [Move(head, up, s0 * np.degrees(back / L0)), Move(tip, up, s1 * np.degrees(front / L1))]
        rng = np.random.default_rng(seed)
        for j, (ang, along, size, fly, turn) in enumerate([(200, 0.001, (0.0040, 0.0026, 0.0100), 0.012, 40), (20, -0.003, (0.0032, 0.0024, 0.0075), 0.008, -55)]):
            t = np.radians(ang)
            d = outw * np.cos(t) + up * np.sin(t)
            p = C + d * 0.0035 + a * along
            G.append(shard(p, norm(a + 0.25 * rng.normal(size=3)), size, seed + 11 * j))
            mv.append(Move(p, rng.normal(size=3), turn, d * fly - outw * 0.004))
        out.append(build("rib%d" % i, H, B, cells(H, G), mv, 0.0008, 0.0020))
    save("ribs_broken", merge("ribs_broken", *out))


# ---------------------------------------------------------------- skull
def united(ids, h=0.0009, pad=0.006, grow=0.0003):
    """Union of closed meshes in one grid."""
    ps = [bp.part([i]) for i in ids]
    lo = np.min([p.co.min(0) for p in ps], 0) - pad - h
    hi = np.max([p.co.max(0) for p in ps], 0) + pad + h
    n = np.ceil((hi - lo) / h).astype(int) + 1
    V = np.full(n, pad, np.float32)
    F = []
    for p in ps:
        i0 = np.floor((p.co.min(0) - pad - lo) / h).astype(int)
        g = sdf.from_mesh(p, h, pad, 0.0035, lo=lo + i0 * h, hi=p.co.max(0) + pad, closed=True)
        s = tuple(slice(a, a + k) for a, k in zip(i0, g.v.shape))
        w = V[s]
        V[s] = np.minimum(w, g.v[tuple(slice(0, k) for k in w.shape)])
        F.append(g)
    return sdf.Grid(V - grow, lo, h), F


def skull_field():
    f = OUT / "skull_field.pkl"
    if not f.exists():
        U, F = united(bp.L["skull"])
        names = bp.L["skull"]
        pickle.dump((U.v, U.org, U.h, {n: (g.v, g.org, g.h) for n, g in zip(names, F) if n in ("FJ3287", "FJ3272", "FJ3378")}), open(f, "wb"), protocol=4)
    v, o, h, sub = pickle.load(open(f, "rb"))
    return sdf.Grid(v, o, h), {k: sdf.Grid(*x) for k, x in sub.items()}


@job
def skull():
    U, sub = skull_field()
    m = sdf.mesh(U, h=0.0010, project=2, name="skull")
    t = m.lv[m.tris()]
    lab = bp.shells(m.co, t)
    cnt = np.bincount(lab)
    keep = cnt[lab] > 400
    t = t[keep[t].all(1)]
    u, j = np.unique(t, return_inverse=True)
    p = Part("skull", m.co[u], np.full(len(t), 3), j.ravel(), None, np.zeros((len(u), 1)))
    save("skull", p)


@job
def skull_broken():
    U, sub = skull_field()
    o = np.array([0.0, 0.080, 1.632])  # inside the braincase
    d = norm(np.array([-0.80, 0.56, 0.16]))
    s = np.linspace(0.03, 0.13, 800)
    v = U(o + s[:, None] * d)
    k = np.nonzero(v < 0)[0]
    c = o + d * s[k[-1]]  # outer table where a right hook lands: temple and side of the forehead
    n = norm(sdf.gradient(U, c[None], 0.004)[0])
    a = norm(np.cross(n, Z))
    b = np.cross(n, a)
    print("   impact at", np.round(c, 3), "normal", np.round(n, 2))

    def flat(P):
        q = P - c
        return q @ a, q @ b, q @ n
    rng = np.random.default_rng(5)

    def rim(P):  # > 0 outside of the shattered patch
        x, y, z = flat(P)
        g = np.arctan2(y, x) / (2 * np.pi)
        R = 0.0275 * (1 + 0.16 * tri(3 * g + 0.2) + 0.10 * tri(7 * g + 0.6)) + 0.0022 * nz.fbm(P, 130, 3, 0.6, 71)
        return np.hypot(x, y) - R
    # cells of the patch
    pts = np.array([[0, 0]] + [[0.0135 * np.cos(t), 0.0135 * np.sin(t)] for t in np.arange(5) / 5 * 2 * np.pi + 0.4] + [[0.0245 * np.cos(t), 0.0245 * np.sin(t)] for t in np.arange(7) / 7 * 2 * np.pi + 0.1])
    pts = pts + rng.normal(size=pts.shape) * 0.0020

    def cell(i):
        def f(P):
            x, y, z = flat(P + 0.0016 * np.stack([nz.fbm(P, 210, 2, 0.6, 81 + q) for q in range(3)], -1))
            e = np.hypot(x - pts[i][0], y - pts[i][1])
            deep = np.maximum(-0.017 - z, 0)  # only the vault, not what lies behind it
            return e + 3 * deep + np.maximum(rim(P), 0) * 2 - 0.0
        return f
    zy, na = sub["FJ3287"], [sub["FJ3272"], sub["FJ3378"]]
    pat = [cell(i) for i in range(len(pts))]

    def all_pat(P):
        x, y, z = flat(P)
        return np.maximum(rim(P), -0.017 - z)
    rough = lambda P, s: 0.0014 * nz.fbm(P, 260, 3, 0.6, s) + 0.0012 * tri(nz.fbm(P, 95, 2, 0.5, s + 3) * 2)
    cheek = lambda P: np.maximum(zy(P) - 0.0034 + rough(P, 91), -all_pat(P))  # the break runs beside the seams of the cheekbone
    nose = lambda P: np.maximum(np.minimum(na[0](P), na[1](P)) - 0.0032 + rough(P, 95), 1.5675 - P[:, 2])
    # cracks that run on through the vault, and one across the forehead

    def cracks(P):
        x, y, z = flat(P)
        r = np.hypot(x, y)
        g = np.arctan2(y, x)
        out = np.full(len(P), 1.0)
        for i, (t, L) in enumerate(((0.35, 0.060), (1.75, 0.052), (2.75, 0.045), (4.25, 0.040), (5.3, 0.068))):
            t = t + 0.30 * nz.fbm(np.stack([r, 0 * r + i, 0 * r], -1), 60, 3, 0.6, 7 + i) + 0.10 * tri(r * 55 + i * 0.3)
            e = np.abs((g - t + np.pi) % (2 * np.pi) - np.pi) * np.maximum(r, 0.004)
            w = 0.00105 * smoothstep(0.024 + L, 0.030, r) + 0.0001
            e = np.where((r > 0.024 + L) | (r < 0.018), 1.0, e - w)
            out = np.minimum(out, e)
        return np.maximum(out, -0.014 - z)

    def shape(own, others, tool=None):
        def f(P):
            v = np.maximum(U(P), own(P))
            for q in others:
                v = np.maximum(v, -q(P))
            if tool is not None:
                v = np.maximum(v, -tool(P))
            return v
        return sdf.Shape(f, U.lo, U.hi, 0.02)
    G = 0.0002
    main = sdf.Shape(lambda P: np.max([U(P), -(all_pat(P)) + G, -cheek(P) + G, -nose(P) + G, -cracks(P)], 0), U.lo, U.hi, 0.02)
    shapes, moves = [main], [None]
    shapes.append(sdf.Shape(lambda P: np.max([U(P), cheek(P) + G], 0), zy.lo, zy.hi, 0.01))
    zc = np.array([-0.050, 0.140, 1.578])
    moves.append(Move(zc, norm(np.array([0.2, 0.3, 1.0])), 11, (0.0055, -0.0065, -0.0035)))
    shapes.append(sdf.Shape(lambda P: np.max([U(P), nose(P) + G], 0), np.minimum(na[0].lo, na[1].lo), np.maximum(na[0].hi, na[1].hi), 0.01))
    moves.append(Move((0, 0.170, 1.600), (0.1, 1, 0.25), -15, (0.0050, -0.0025, -0.0010)))
    lo, hi = c - 0.045, c + 0.045
    for i in range(len(pts)):
        def f(P, i=i):
            v = np.stack([g(P) for g in pat])
            o_ = np.delete(v, i, 0).min(0)
            return np.max([U(P), all_pat(P) + G, (v[i] - o_) * 0.5 + G], 0)
        shapes.append(sdf.Shape(f, lo, hi, 0.01))
        r = np.hypot(*pts[i])
        p = c + a * pts[i][0] + b * pts[i][1] - n * 0.003
        depth = 0.0125 * (1 - (r / 0.034) ** 2) + 0.002
        tilt = np.cross(n, a * pts[i][0] + b * pts[i][1]) if r > 0.004 else a
        m = Move(p, tilt, 14 + 16 * rng.random() if r > 0.004 else 9, -n * depth + (a * rng.normal() + b * rng.normal()) * 0.0010)
        if i in (8, 11):  # two chips have come right off
            m = Move(p, rng.normal(size=3), 65, n * 0.011 + (a * pts[i][0] + b * pts[i][1]) * 0.35)
        moves.append(m)
    p = build("skull_broken", U, U, shapes, moves, 0.0010, 1.0)
    p.extra["mar"][:] = 0
    # inner table of the vault and the caves of the face are no fresh faces: only what the cuts made
    P0 = np.stack([p.extra[k] for k in ("cx", "cy", "cz")], -1)
    fresh = np.min([np.abs(all_pat(P0)), np.abs(cheek(P0)), np.abs(nose(P0)), np.abs(cracks(P0))], 0)
    v = np.stack([np.sort(np.stack([g(P0) for g in pat]), 0)[k] for k in (0, 1)])
    fresh = np.minimum(fresh, np.where(all_pat(P0) < 0.001, (v[1] - v[0]) * 0.5, 1))
    p.extra["cut"] = smoothstep(0.0011, 0.0005, fresh) * smoothstep(0.0002, 0.0006, -U(P0))
    save("skull_broken", p)


@job
def jaw():
    b = bp.bone("mandible")
    B = sdf.from_mesh(b, 0.0008, 0.006, 0.004, closed=True)
    H = B
    # left of the chin, between the canine and the first premolar
    c1, a1 = np.array([-0.0190, 0.1590, 1.5060]), norm(np.array([-0.55, -0.80, 0.0]))
    f1 = jagged(c1, a1, Z, (0.45, 0.25), 0.0030, (3, 5), 61, 0.0013, 0.007)
    # and the angle on the other side
    c2, a2 = np.array([0.0455, 0.1020, 1.5180]), norm(np.array([0.10, -0.80, 0.60]))
    f2 = jagged(c2, a2, X, (0.3, 0.3), 0.0030, (3, 5), 67, 0.0013, 0.008)
    left = lambda P: np.maximum(-f1(P), P[:, 0] + 0.004)   # beyond the first fracture on the left side
    ramus = lambda P: np.maximum(-f2(P), 0.020 - P[:, 0])
    G = 0.0002
    s_left = sdf.Shape(lambda P: np.maximum(B(P), left(P) + G), B.lo, B.hi, 0.02)
    s_ram = sdf.Shape(lambda P: np.maximum(B(P), ramus(P) + G), B.lo, B.hi, 0.02)
    s_mid = sdf.Shape(lambda P: np.max([B(P), -left(P) + G, -ramus(P) + G], 0), B.lo, B.hi, 0.02)
    cl = b.co[b.co[:, 0] < -0.035]
    cl = cl[np.argsort(-cl[:, 2])[:40]].mean(0)
    cr = b.co[b.co[:, 0] > 0.035]
    cr = cr[np.argsort(-cr[:, 2])[:40]].mean(0)
    mL = Move(cl, norm(np.array([1.0, 0.0, 0.35])), -5.0, (-0.0025, 0.0, -0.0010))
    mR = Move(cr, norm(np.array([1.0, 0.1, 0.0])), 1.2, (0.0006, 0, 0))
    mM = Move(cr, norm(np.array([0.35, -0.15, 1.0])), 4.6, (0.0010, -0.0015, 0.0008))
    p = build("jaw_broken", H, B, [s_mid, s_left, s_ram], [mM, mL, mR], 0.0008, 0.0028)
    P0 = np.stack([p.extra[k] for k in ("cx", "cy", "cz")], -1)
    fresh = np.minimum(np.abs(left(P0)), np.abs(ramus(P0)))
    p.extra["cut"] = smoothstep(0.0011, 0.0005, fresh) * smoothstep(0.0002, 0.0006, -B(P0))
    p.extra["mar"] = p.extra["cut"] * smoothstep(0.0024, 0.0034, -B(P0))
    save("jaw_broken", p)
    pickle.dump(dict(left=(cl, -5.0), moves="see xray_sdf.jaw", mM=mM, mL=mL, mR=mR), open(OUT / "jaw_moves.pkl", "wb"))


if __name__ == "__main__":
    for j in sys.argv[1:] or list(JOBS):
        t0 = time.time()
        print("==", j, flush=True)
        JOBS[j]()
        print("  %.0fs" % (time.time() - t0), flush=True)
