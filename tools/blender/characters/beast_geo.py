"""Geometry of everything on more than two legs. Blender: bash run_blender.sh beast_geo.py skitterer [...]   (after beast_sculpt.py)"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crowd2_geo import *  # noqa
from lib import beast  # noqa
from lib.beast import hang_on, like  # noqa
from beast_geo_shapes import FOLD, smooth_path  # noqa

mid = lambda a, b, t: np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def limb_groups(R, parts):
    """fn(part) -> label per triangle: which region (list of bone prefixes) it belongs to; keeps the charts of legs apart from the trunk."""
    idx = [R.pick(*n) for n in parts]

    def f(p):
        w = np.stack([p.W[:, k].sum(1) for k in idx], -1)[p.lv.reshape(-1, 3)].mean(1)
        return w.argmax(1)
    return f


def finish3(cid, R, items, extra=None, ao_dist=0.35, smart=(), limit=5000, folded=None):
    """Like finish2, for a skeleton of its own. Item options also: groups=fn(part) -> label per triangle for the charts."""
    low, high, sc = [], {}, {}
    for name, shape, budget, hi, s, o in items:
        q = shape
        if o.get("neat"):
            q = lowpoly.unpinch(crowd.drop_small(lowpoly.neat(q), 2000))
        if callable(o.get("weight")):
            o["weight"] = o["weight"](q)
        if o.get("weight") is not None:
            p = lowpoly.reduce(q, budget, o["weight"], **o.get("qem", {}))
        else:
            p = lowpoly.decimate(q, budget, R.names, o.get("imp"))
        p.name = name
        if o.get("settle"):
            lowpoly.settle(p, next(x for x in low if x.name == o.get("on", low[0].name)), o["settle"], deep=o.get("deep", 0.022))
        if o.get("charts"):
            g = o["groups"](p) if o.get("groups") else None
            p.chart = charts.charts(p, *o["charts"], groups=g)
            if g is not None:
                print("  %s: triangles per region %s" % (name, np.bincount(g).tolist()))
        fc = p.fcenters()
        p.face_scale = o["scale"](p, fc) if o.get("scale") else np.ones(len(p.lt))
        low.append(p)
        if hi:
            high[name] = hi
        sc[name] = s
    total = sum(p.ntris() for p in low)
    print("  budget:", " ".join("%s %d" % (p.name, p.ntris()) for p in low), "=", total)
    print("  charts:", " ".join("%s %d" % (p.name, p.chart.max() + 1) for p in low if getattr(p, "chart", None) is not None))
    assert total <= limit, "%s is over the triangle budget" % cid
    assert all(p.W.shape[1] == len(R) for p in low), [(p.name, p.W.shape) for p in low]
    ex = {"rig": R, **(extra or {})}
    J, T = {n: R.J[i] for i, n in enumerate(R.names)}, {n: R.T[i] for i, n in enumerate(R.names)}
    crowd.finish_geometry(cid, low, high, J, T, sc, smart=smart, ao_dist=ao_dist, extra=ex, tight=True, folded=folded)


def sculpted(cid):
    d = pickle.load(open(WORK / ("sculpt_%s.pkl" % cid), "rb"))
    return d, dict(d["parts"]), d["rig"]


def eye_lenses(d, R, bone="Head", rings=3, n=12, name="eyes"):
    from alien_sculpt import almond
    q = [almond(c, F, *d["dims"], rings=rings, n=n, name=name) for c, F in d["eyes"].values()]
    for p in q:
        p.uv = (p.co @ np.eye(3)[:, [0, 2]])[p.lv]
        p.mat = {"color": (0.02, 0.02, 0.02)}
    return hang_on(props.merge(name, *q), R, bone)


def tooth(at, d, r, L, back, sides=3, bow=0.0):
    """Needle: base ring sunk into the gum, one point; bow > 0: bent, with a ring in between. back: where it leans."""
    d = norm(np.asarray(d, float))
    x = norm(np.cross(d, [0.31, 0.2, 0.93]))
    y = np.cross(d, x)
    a = np.arange(sides) / sides * 2 * np.pi
    ring = lambda c, q: [c + q * (np.cos(t) * x + np.sin(t) * y) for t in a]
    at, back = np.asarray(at, float), np.asarray(back, float)
    co, f = ring(at - d * 0.25 * L, r), []
    if bow:
        co += ring(at + d * 0.45 * L + back * bow * 0.35, r * 0.62)
        f += [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in range(sides)]
    o = len(co) - sides
    co.append(at + d * L + back * bow)
    f += [(o + i, o + (i + 1) % sides, len(co) - 1) for i in range(sides)]
    p = props.part("teeth", np.array(co), f, color=(0.6, 0.55, 0.4))
    # unrolled into a fan, cut along one edge
    k = np.arange(len(p.lt)) % sides
    k = np.repeat(k, p.lt)
    lv = p.lv
    r_ = np.where(lv == len(co) - 1, 0.0, np.where(lv >= sides, 0.55 if bow else 0.0, 1.25)) * L
    a_ = ((lv % sides) + sides * ((lv % sides == 0) & (k == sides - 1))) * 1.8 * r / L
    p.uv = np.stack([r_ * np.cos(a_), r_ * np.sin(a_)], -1)
    if np.mean(np.sum((p.fcenters() - np.mean(co, 0)) * p.vnormals()[p.lv[p.ls]], -1)) < 0:
        p = props.flip(p)
    return p


def in_rows(ps, step=0.2):
    """Lays the UVs of loose pieces next to each other, so that each stays an island of its own."""
    for i, p in enumerate(ps):
        p.uv = p.uv + [step * (i % 16), step * (i // 16)]
    return ps


TREE = [None, None]          # of the part that was asked last: building it takes seconds


def surface(b, P, d, back=0.03):
    """Where rays through the points P along the directions d meet the part from outside: first hit from outside, else P itself."""
    from mathutils import Vector
    if TREE[0] is not b:
        TREE[:] = b, lowpoly.bvh(b)
    tr = TREE[1]
    out = []
    for p, e in zip(np.atleast_2d(P), np.broadcast_to(d, np.atleast_2d(P).shape)):
        h = tr.ray_cast(Vector(p + e * back), Vector(-e), 2 * back)
        out.append(np.array(h[0]) if h[0] is not None else p)
    return np.array(out)


# ================================================================ skitterer
def saddle(name, trunk, ys, angles, c, off, rim=0.008):
    """Sheet over the back: rows at the heights ys along the body, columns at `angles` (degrees from straight up), pulled over
    hollows, edges folded in."""
    from scipy.spatial import ConvexHull
    a = np.radians(np.asarray(angles, float))
    full = np.linspace(-np.pi, np.pi, 48, endpoint=False)
    G = []
    for y in ys:
        o = np.array([0, y, c])
        d = np.stack([np.sin(full), 0 * full, np.cos(full)], -1)
        r = props._ray([trunk], o, d)
        r = np.where(r <= 0, np.median(r[r > 0]), r)
        hv = ConvexHull(np.stack([np.sin(full) * r, np.cos(full) * r], -1))
        row = []
        for t in a:
            u = np.array([np.sin(t), np.cos(t)])
            den = hv.equations[:, :2] @ u
            q = np.min(-hv.equations[den > 1e-9, 2] / den[den > 1e-9]) + off
            row.append(o + q * np.array([u[0], 0, u[1]]))
        G.append(row)
    G = np.array(G)
    n = norm(G - np.array([0, 0, c]) - G * [0, 1, 0])
    B = np.empty((len(ys) + 2, len(a) + 2, 3))
    B[1:-1, 1:-1] = G
    B[0, 1:-1], B[-1, 1:-1] = G[0] - n[0] * rim, G[-1] - n[-1] * rim
    B[:, 0] = np.concatenate([[G[0, 0] - n[0, 0] * rim], G[:, 0] - n[:, 0] * rim, [G[-1, 0] - n[-1, 0] * rim]])
    B[:, -1] = np.concatenate([[G[0, -1] - n[0, -1] * rim], G[:, -1] - n[:, -1] * rim, [G[-1, -1] - n[-1, -1] * rim]])
    p = props.grid(name, B, False, "Chest", (0.03, 0.03, 0.03))
    if np.mean(np.sum((p.fcenters() - [0, 0, c]) * [1, 0, 1] * p.vnormals()[p.lv[p.ls]], -1)) < 0:
        p = props.flip(p)
    return p, G


def geo_skitterer(cid="skitterer"):
    d, P, R = sculpted(cid)
    b = P["skin"]
    limbs = R.pick("RightUpperArm", "RightLowerArm", "RightHand", "RightMid*", "RightUpperLeg", "RightLowerLeg", "RightFoot", "LeftUpperArm", "LeftLowerArm", "LeftHand", "LeftMid*", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot")
    head = R.pick("Head", "LeftJaw", "RightJaw")
    trunk = select(b, vmask=(b.W[:, limbs].sum(1) < 0.30) & (b.W[:, head].sum(1) < 0.4))
    # ---- teeth
    up, tt = np.array([0, 0, 1.0]), {k: [] for k in ("Head", "LeftJaw", "RightJaw")}
    rng = np.random.default_rng(5)
    for s, m in (("Left", -1), ("Right", 1)):
        lo = np.asarray(d["jaws"][s])
        path = lambda pts, q: mid(pts[1], pts[2], min(q * 2, 1)) if q < 0.5 else mid(pts[2], pts[3], q * 2 - 1)
        hi = np.array([(0.095 * m, 0.560, 0.555), (0.090 * m, 0.620, 0.545), (0.056 * m, 0.735, 0.520), (0.009 * m, 0.826, 0.508)])
        for i, q in enumerate(np.linspace(0.10, 0.98, 9)):
            o = path(hi, q)
            big = i in (5, 8)
            out = norm(np.array([m, 0.25, 0]))
            g = surface(b, o[None] - [0, 0, 0.004], -up, 0.030)[0]
            tt["Head"].append(tooth(g + up * 0.002, -up + out * 0.16 + rng.normal(0, 0.10, 3), 0.0058 if big else 0.0045, (0.034 if big else 0.019 + 0.008 * rng.random()), np.array([0, -1.0, 0]), 3, 0.006 if big else 0))
        for i, q in enumerate(np.linspace(0.04, 0.96, 9)):
            o = path(lo, q)
            big = i in (4, 7)
            out = norm(np.array([m, 0.25, 0]))
            g = surface(b, o[None] + [0.003 * m, 0, 0], up, 0.024)[0]
            tt[s + "Jaw"].append(tooth(g - up * 0.002, up + out * 0.10 + rng.normal(0, 0.10, 3), 0.0055 if big else 0.0043, (0.031 if big else 0.017 + 0.008 * rng.random()), np.array([0, -1.0, 0]), 3, 0.005 if big else 0))
    in_rows([t for v in tt.values() for t in v])
    teeth = props.merge("teeth", *[hang_on(props.merge("teeth", *v), R, k) for k, v in tt.items()])
    # ---- harness: somebody meant well
    sad, G = saddle("harness", trunk, (0.082, 0.112, 0.150, 0.190), np.linspace(-108, 108, 15), 0.520, 0.0065)
    g = [(0.140, 0.136, 0.490), (0.122, 0.136, 0.410), (0.075, 0.136, 0.362), (0, 0.136, 0.348)]
    girth = ribbon("girth", taut(trunk, g + [(-x, y, z) for x, y, z in g[-2::-1]], 0.007, 30, 10, 0.010), 0.030, trunk, 12)
    chest = []
    for m in (-1, 1):
        g = [(0.108 * m, 0.170, 0.585), (0.098 * m, 0.262, 0.592), (0.075 * m, 0.335, 0.550), (0.040 * m, 0.372, 0.500), (0.0, 0.378, 0.476)]
        chest.append(ribbon("harness", taut(trunk, g, 0.005, 26, 10, 0.012), 0.030, trunk, 8, True))
    top = G[:, 7]
    hx = np.array([[0, 0.092, top[0, 2] - 0.002], [0, 0.100, top[0, 2] + 0.022], [0, 0.135, top[1, 2] + 0.030], [0, 0.172, top[2, 2] + 0.022], [0, 0.182, top[3, 2] - 0.002]])
    handle = props.tube("harness", hx, 0.0065, 4, "Chest", (0.03, 0.03, 0.03), False, (1, 0, 0), 1.6)
    for q in (girth, handle, *chest):
        q.extra["strap"] = np.ones(len(q.co))
    girth = like(girth, trunk, R, ("Spine", "Chest"))
    har = like(props.merge("harness", sad, *chest), trunk, R, ("Spine", "Chest", "Neck"))
    har = props.merge("harness", har, hang_on(handle, R, "Chest"))
    # ---- the end of the lead
    fr = out_of(trunk, (0, 0.20, 0.476), (0, 1, 0.0)) + [0, 0.008, 0]
    lead0 = R.j("Lead")
    ring = props.tube("ring", np.array([[0.013 * np.cos(t), 0.0, 0.013 * np.sin(t) - 0.008] for t in np.arange(9) / 8 * 2 * np.pi]), 0.0026, 3, "Chest", (0.3, 0.3, 0.3), False, (0, 1, 0))
    n = 7
    z = np.linspace(0, -0.26, n)
    w = np.array([1, 1, 1, 0.98, 0.95, 0.90, 0.55]) * 0.012
    Pn = np.stack([np.stack([-w + 0.002 * np.sin(5 * z / 0.26), 0.004 * np.sin(4 + 9 * z / 0.26), z + np.r_[np.zeros(n - 1), 0.012]], -1), np.stack([w + 0.002 * np.sin(5 * z / 0.26), 0.004 * np.sin(4.8 + 9 * z / 0.26), z - np.r_[np.zeros(n - 1), 0.010]], -1)], 1)
    rib = props.grid("lead", Pn, False, "Chest", (0.03, 0.03, 0.03))
    clip = props.move(props.box("ring", (0.014, 0.009, 0.034), 0.0, "Chest"), None, (0, 0, -0.012))
    lead = hang_on(props.move(props.merge("lead", rib), None, lead0 - [0, 0, 0.024]), R, "Lead")
    ring = hang_on(props.move(props.merge("ring", ring, clip), None, lead0), R, "Lead")
    print("  lead hangs at", lead0, "surface", fr)
    lb = lambda q, *k: q.W[:, R.pick(*k)].sum(1)

    def weight(q):
        hd = lb(q, "Head", "LeftJaw", "RightJaw")
        ft = lb(q, "LeftHand", "RightHand", "LeftMidTip", "RightMidTip", "LeftFoot", "RightFoot")
        lw = lb(q, "LeftLowerArm", "RightLowerArm", "LeftMidLower", "RightMidLower", "LeftLowerLeg", "RightLowerLeg")
        return 1.0 + 1.3 * hd + 3.0 * np.maximum(q.extra["lid"], 0.55 * q.extra["jaw"]) + 0.35 * ft + 0.10 * lw
    grp = limb_groups(R, [("Hips", "Spine", "Chest", "Tail*"), ("Neck", "Head", "LeftJaw", "RightJaw")] + [("%s%s" % (s, a), "%s%s" % (s, e), "%s%s" % (s, f)) for s in ("Left", "Right") for a, e, f in (("UpperArm", "LowerArm", "Hand"), ("MidUpper", "MidLower", "MidTip"), ("UpperLeg", "LowerLeg", "Foot"))])
    scale = lambda p, fc: 1.0 + 0.75 * smoothstep(0.44, 0.56, fc[:, 1]) * (np.abs(fc[:, 0]) < 0.14) - 0.18 * smoothstep(0.30, 0.10, fc[:, 2])
    finish3(cid, R, [("skin", b, 4410, [b], 1.0, dict(neat=True, weight=weight, qem=dict(reg=0.002, shape=0.12), charts=(64, 0.0016), groups=grp, scale=scale)), ("eyes", eye_lenses(d, R, rings=2, n=12), 100, None, 1.4, {}),
                     ("teeth", teeth, 200, None, 1.6, {}), ("harness", har, 400, None, 1.75, dict(settle=0.003, deep=0.030)), ("girth", girth, 40, None, 1.0, {}), ("lead", lead, 40, None, 1.0, {}), ("ring", ring, 80, None, 0.8, {})],
            smart=("harness", "girth", "lead", "ring", "eyes"), extra={"sculpt": {k: d[k] for k in ("eyes", "dims", "jaws")}, "saddle": G}, ao_dist=0.30)


# ================================================================ spitter
def rays_out(b, o, d):
    """Outermost points of a part along directions d from o."""
    d = norm(np.atleast_2d(np.asarray(d, float)))
    return np.asarray(o, float) + d * props._ray([b], np.asarray(o, float), d)[:, None]


def ratchet(name="metal"):
    """Tensioner of a cargo strap: x along the strap, y across, z away from the body."""
    base = props.box(name, (0.105, 0.066, 0.016), 0.0, "Hips")
    drum = props.cylinder(name, [0.012, -0.036, 0.022], [0.012, 0.036, 0.022], 0.016, None, 6, "Hips")
    lever = props.move(props.box(name, (0.118, 0.048, 0.010), 0.0, "Hips"), frame([0, 1, 0], [1, 0, 0.16]), (0.018, 0, 0.040))
    return props.merge(name, base, drum, lever)


def geo_spitter(cid="spitter"):
    d, P, R = sculpted(cid)
    b = P["skin"]
    C, Fl = d["mouth"]
    ex, ey, ax = Fl[:, 0], Fl[:, 1], Fl[:, 2]
    lb = lambda q, *k: q.W[:, R.pick(*k)].sum(1)
    limbs = ["%s%s" % (s, k) for s in ("Left", "Right") for k in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")]
    trunk = select(b, vmask=lb(b, *limbs) < 0.30)
    rng = np.random.default_rng(11)
    # ---- two rings of teeth that lean inwards
    rows = []
    for row, (n, off, r0, L0, r_) in enumerate(((15, 0.006, 0.070, 0.064, 0.0105), (11, -0.072, 0.092, 0.046, 0.0090))):
        q = []
        for i in range(n):
            a = 2 * np.pi * (i + 0.5 * row + 0.16 * rng.normal()) / n
            u = np.cos(a) * ex + np.sin(a) * ey
            g = surface(b, (C + ax * off + u * r0)[None], -u, 0.055)[0]
            q.append(tooth(g + u * 0.003, -u * 0.80 + ax * 0.50 + rng.normal(0, 0.07, 3), r_, L0 * (0.75 + 0.45 * rng.random()), -ax, 3, 0.010 if row == 0 and i % 3 == 0 else 0))
        rows.append(q)
    in_rows([t for q in rows for t in q], 0.4)
    teeth = props.merge("teeth", hang_on(props.merge("teeth", *rows[0]), R, "HeadLips"), hang_on(props.merge("teeth", *rows[1]), R, "Head"))
    # ---- cargo straps with their ratchets
    st, rt = [], []
    for (o, n_), k in zip(d["straps"], (5, 25)):
        q, (md, out, al, N) = props.strap("strap", [trunk], o, n_, 0.052, 0.007, 30, start=(0, 0, 1))
        st.append(q)
        u = al[k] if np.cross(al[k], N) @ out[k] > 0 else -al[k]
        F = np.stack([u, N, np.cross(u, N)], -1)
        rt.append(props.move(ratchet(), F, md[k] + F[:, 2] * 0.016))
    body = ("Hips", "Belly", "Chest", "Sac*")
    strap = like(props.merge("strap", *st), trunk, R, body, k=12)
    metal = props.merge("metal", *[like(q, trunk, R, body, rigid=True) for q in rt])
    # ---- hazard diamond, stapled to the belly
    bc = np.array([0, 0.17, 0.465])
    v = norm(np.array([-0.40, 0.86, 0.10]))
    p0 = rays_out(trunk, bc, v)[0]
    e1 = norm(np.cross(v, [0, 0, 1.0]))          # to the right of somebody who reads it
    e1 = e1 if e1[0] < 0 else -e1
    e2 = norm(np.cross(e1, v))
    e2 = e2 if e2[2] > 0 else -e2
    H = 0.135
    G = np.array([[p0 + H * (0.5 * (i + j) * e2 + 0.5 * (i - j) * e1) for j in (-1, 0, 1)] for i in (-1, 0, 1)])
    G = rays_out(trunk, bc - v * 0.10, G.reshape(-1, 3) - bc + v * 0.10).reshape(3, 3, 3) + v * 0.012
    G[0, 0] += e2 * 0.050 + v * 0.004      # the acid has had the lowest corner
    sign = props.grid("sign", G, False, "Hips", (0.8, 0.8, 0.8))
    if np.mean(sign.vnormals() @ v) < 0:
        sign = props.flip(sign)
    sign = like(sign, trunk, R, body, k=30)
    # ---- somebody fitted a tap
    w = norm(np.array([0.30, 0.84, -0.40]))
    q0 = rays_out(trunk, bc, w)[0]
    h = norm(np.array([w[0], w[1], 0]))
    pipe = props.tube("tap", np.array([q0 - w * 0.02, q0 + h * 0.050, q0 + h * 0.092 - [0, 0, 0.006], q0 + h * 0.104 - [0, 0, 0.062]]), np.array([0.0175, 0.0165, 0.0165, 0.0150]), 6, "Hips")
    ring = props.move(props.turned("tap", [(-0.004, 0.036), (0.010, 0.034)], 0, 8, "Hips"), frame(w, [1, 0, 0]), q0 + w * 0.004)
    stem = props.cylinder("tap", q0 + h * 0.056 + [0, 0, 0.010], q0 + h * 0.056 + [0, 0, 0.046], 0.0075, 0.0075, 4, "Hips", caps=False)
    bar = props.move(props.box("tap", (0.078, 0.013, 0.010), 0.0, "Hips"), frame(norm(h + 0.5 * np.cross(h, [0, 0, 1])), [0, 0, 1])[:, [2, 1, 0]], q0 + h * 0.056 + [0, 0, 0.050])
    tap = like(props.merge("tap", pipe, ring, stem, bar), trunk, R, body, k=30, rigid=True)

    def weight(q):
        return 1.0 + 0.9 * lb(q, "Head", "HeadLips") + 1.6 * np.maximum(q.extra["lid"], 0.8 * q.extra["lip"]) + 0.35 * lb(q, "LeftHand", "RightHand", "LeftFoot", "RightFoot") + 0.8 * q.extra["horn"]
    grp = limb_groups(R, [("Hips", "Belly", "Chest", "Throat"), ("Sac*",), ("Head", "HeadLips")] + [("%s%s" % (s, a), "%s%s" % (s, e), "%s%s" % (s, f)) for s in ("Left", "Right") for a, e, f in (("UpperArm", "LowerArm", "Hand"), ("UpperLeg", "LowerLeg", "Foot"))])

    def scale(p, fc):
        face = smoothstep(0.42, 0.62, fc[:, 1]) * smoothstep(0.86, 0.98, fc[:, 2])
        front = smoothstep(0.25, 0.45, fc[:, 1]) * smoothstep(0.86, 0.76, fc[:, 2]) * smoothstep(0.20, 0.32, fc[:, 2]) * (np.abs(fc[:, 0]) < 0.45)
        return 1.0 + 0.65 * face + 0.30 * front - 0.30 * smoothstep(0.24, 0.12, fc[:, 2]) - 0.20 * smoothstep(-0.35, -0.60, fc[:, 1])
    finish3(cid, R, [("skin", b, 4470, [b], 1.0, dict(neat=True, weight=weight, qem=dict(reg=0.002, shape=0.12), charts=(64, 0.006), groups=grp, scale=scale)), ("eyes", eye_lenses(d, R, rings=2, n=12), 100, None, 1.6, {}),
                     ("teeth", teeth, 200, None, 1.8, {}), ("strap", strap, 200, None, 1.0, dict(settle=0.004, deep=0.040)), ("metal", metal, 120, None, 1.2, {}), ("sign", sign, 20, None, 2.2, dict(settle=0.004, deep=0.040)), ("tap", tap, 120, None, 1.7, {})],
            smart=("strap", "metal", "tap", "eyes"), extra={"sculpt": {k: d[k] for k in ("eyes", "dims", "mouth", "sacs", "straps")}, "sign": (p0, e1, e2, v, H), "tap": (q0, w, h)}, ao_dist=0.40)


# ================================================================ roach
def disc(name, rings, centre=None, up=(0, 0, 1)):
    """Sheet from rings of points, the inner one first; a ring has as many points as the one before it, twice or half as many."""
    co, f, o = [], [], 0
    if centre is not None:
        co.append(np.asarray(centre, float)[None])
        n = len(rings[0])
        f += [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
        o = 1
    for i, r in enumerate(rings):
        r = np.asarray(r, float)
        co.append(r)
        n = len(r)
        if i:
            m = len(rings[i - 1])
            a, b = o - m, o
            if n == m:
                f += [(a + k, b + k, b + (k + 1) % n, a + (k + 1) % n) for k in range(n)]
            elif n == 2 * m:
                for k in range(m):
                    f += [(a + k, b + 2 * k, b + 2 * k + 1), (a + k, b + 2 * k + 1, a + (k + 1) % m), (a + (k + 1) % m, b + 2 * k + 1, b + (2 * k + 2) % n)]
            else:
                for k in range(n):
                    f += [(a + 2 * k, b + k, a + 2 * k + 1), (a + 2 * k + 1, b + k, b + (k + 1) % n), (a + 2 * k + 1, b + (k + 1) % n, a + (2 * k + 2) % m)]
        o += n
    p = props.part(name, np.concatenate(co), f)
    if np.mean(p.vnormals() @ np.asarray(up, float)) < 0:
        p = props.flip(p)
    return p


def facing(p, up):
    return props.flip(p) if np.mean(p.vnormals() @ np.asarray(up, float)) < 0 else p


def along(p, R, bones, path, soft=0.35):
    """Weights of a thin tube over a chain of bones: by the length along `path` (rings are in p.extra['ring'])."""
    J = np.array([R.j(b) for b in bones] + [R.t(bones[-1])])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(J, axis=0), axis=1))]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    s = s / s[-1] * L[-1]
    x = s[p.extra["ring"].astype(int)]
    p.W = np.zeros((len(p.co), len(R)))
    left = np.ones(len(x))
    for i, b in enumerate(bones):
        if i + 1 < len(bones):
            w = soft * min(L[i + 1] - L[i], L[i + 2] - L[i + 1])
            out = smoothstep(L[i + 1] - w, L[i + 1] + w, x)
        else:
            out = np.zeros(len(x))
        p.W[:, R.i[b]] = left * (1 - out)
        left = left * out
    del p.extra["ring"]
    return p


def ringed(name, path, radius, sides, up=(0, 0, 1), squash=1.0):
    """props.tube that remembers which ring a vertex belongs to."""
    p = props.tube(name, path, radius, sides, "Hips", caps=False, up=up, squash=squash)
    p.extra["ring"] = np.arange(len(p.co)) // sides
    return p


def mirrored(p):
    q = p.copy()
    q.co = q.co * [-1, 1, 1]
    return props.flip(q)


def shield_roach():
    """The plate over head and shoulders: (r, angle) -> point; angle 0 = front."""
    def rim(a):
        c, s = np.cos(a), np.sin(a)
        x = .318 * np.sign(s) * np.abs(s) ** .90
        y = .580 + np.where(c > 0, .238 * np.abs(c) ** .92, -.212 * np.abs(c) ** .66)
        z = .424 + .010 * np.clip(c, 0, 1) ** 2 + .066 * np.clip(-c, 0, 1) ** 1.6
        return np.stack([x, y, z], -1)

    def at(r, a):
        e = rim(a)
        q = np.array([0, .575, .552]) * (1 - r) + e * r
        q[:, 2] = .552 - (.552 - e[:, 2]) * r ** 2.1 + .010 * smoothstep(.84, 1, r)
        return q
    return at


def tegmen(low=0.0):
    """Right fore wing: (inner..outer 0..1, base..tip 0..1) -> point."""
    s_ = [0, .05, .10, .30, .50, .70, .85, .95, 1.0]
    from scipy.interpolate import PchipInterpolator as Pc
    out, inn = Pc(s_, [.225, .262, .288, .322, .318, .276, .196, .108, .046]), Pc(s_, [.040, .018, -.004, -.052, -.074, -.070, -.052, -.026, .004])
    top = Pc([0, .15, .35, .60, .80, 1.0], [.468, .474, .458, .408, .358, .304])

    def at(u, v):
        x = inn(v) * (1 - u) + out(v) * u
        z = top(v) - .60 * x * x - .020 * smoothstep(.75, 1.0, u) - low * smoothstep(.09, .02, x)
        return np.stack([x, .425 - 1.350 * v, z], -1)
    return at


def fan(nr=3, ribs=9):
    """Right hind wing, spread: grid (ribs, along the rib)."""
    a = np.radians(np.linspace(84, 4, ribs))
    r = np.interp(np.degrees(a), [4, 20, 40, 60, 75, 84], [.62, .68, .80, .92, .98, .96])
    q = np.linspace(.07, 1.0, nr)
    out = np.empty((ribs, nr, 3))
    for i in range(ribs):
        for k in range(nr):
            d = r[i] * q[k]
            out[i, k] = [.085 + d * np.sin(a[i]), .285 - d * np.cos(a[i]), .432 + .30 * d * np.sin(a[i]) + (.030 if i % 2 else -.012) * q[k]]
    return out


def geo_roach(cid="roach"):
    d, P, R = sculpted(cid)
    b = P["skin"]
    up = np.array([0, 0, 1.0])
    rng = np.random.default_rng(8)
    lb = lambda q, *k: q.W[:, R.pick(*k)].sum(1)
    # ---- the shield
    at = shield_roach()
    ang = lambda n: np.arange(n) / n * 2 * np.pi
    top = disc("shield", [at(.30, ang(12)), at(.62, ang(24)), at(.86, ang(24)), at(1.0, ang(24))], at(0.0, np.zeros(1))[0])
    lo = lambda r, n, dz: at(r, ang(n)) - [0, 0, dz]
    bot = disc("under", [lo(1.0, 24, .0), lo(.985, 24, .013), lo(.80, 12, .034), lo(.42, 12, .125)], None, -up)
    shield = hang_on(props.merge("shield", top), R, "Chest")
    under = [hang_on(bot, R, "Chest")]
    # ---- fore wings, the left one on top
    wings = []
    for s, m in (("Right", 1), ("Left", -1)):
        w = tegmen(.010 if m > 0 else -.004)
        us, vs = np.array([0, .17, .40, .64, .86, 1.0]), np.array([0, .06, .15, .27, .40, .53, .66, .77, .87, .95, 1.0])
        U, V_ = np.meshgrid(us, vs)
        G = w(U, V_)
        G0 = np.empty((len(vs) + 1, len(us) + 2, 3))
        drop = [0, 0, .013]
        G0[:-1, 1:-1] = G
        G0[-1, 1:-1] = G[-1] - drop + [0, .004, 0]
        G0[:-1, 0], G0[:-1, -1] = G[:, 0] - drop, G[:, -1] - drop - [.006, 0, 0]
        G0[-1, 0], G0[-1, -1] = G0[-1, 1], G0[-1, -2]
        p = facing(props.grid("wings", G0), up)
        p.extra["wu"], p.extra["wv"] = np.pad(U, ((0, 1), (1, 1)), mode="edge").ravel(), np.pad(V_, ((0, 1), (1, 1)), mode="edge").ravel()
        U, V_ = np.meshgrid(np.linspace(0, 1, 4), np.linspace(0, 1, 7))
        G = w(U, V_) - drop
        G[:, -1] -= [.006, 0, 0]
        q = facing(props.grid("under", G), -up)
        q.extra["wu"], q.extra["wv"] = U.ravel(), V_.ravel()
        if m < 0:
            p, q = mirrored(p), mirrored(q)
        wings.append(hang_on(p, R, s + "Wing"))
        under.append(hang_on(q, R, s + "Wing"))
    wings = props.merge("wings", *wings)
    under = props.merge("under", *under)
    # ---- hind wings: modelled wide open, the clips fold them to nothing
    F = fan()
    ribs, nr = F.shape[:2]
    f0 = facing(props.grid("fans", F), up)
    f0.extra["wu"], f0.extra["wv"] = np.repeat(np.linspace(0, 1, ribs), nr), np.tile(np.linspace(0, 1, nr), ribs)
    f1 = props.flip(props.move(f0, None, (0, 0, -.007)))
    fans = hang_on(props.merge("fans", *[x for q in (f0, f1) for x in (q, mirrored(q))]), R, "Fans")
    # ---- feelers, tail prongs, palps
    thin = []
    feel = np.asarray(d["feeler"])
    for s, m in (("Right", 1), ("Left", -1)):
        pa = smooth_path(feel, 15, 1.25) * [m, 1, 1]
        thin.append(along(ringed("feelers", pa, np.interp(np.arange(15), [0, 1, 2, 14], [.0165, .0155, .0115, .0045]), 3), R, ["%sHeadFeeler%d" % (s, k) for k in (1, 2, 3)], pa))
    feelers = props.merge("feelers", *thin)
    bits = []
    for m in (1, -1):
        M = np.array([m, 1, 1])
        bits.append(hang_on(props.tube("bits", np.array([(.050, -.795, .262), (.086, -.868, .272), (.118, -.945, .291), (.142, -1.020, .316)]) * M, np.array([.0170, .0240, .0170, .0025]), 5, caps=False, squash=.62), R, "Abdomen"))
        bits.append(hang_on(props.tube("bits", np.array([(.064, .806, .226), (.104, .856, .180), (.098, .930, .140), (.090, .985, .098), (.086, 1.004, .062)]) * M, np.array([.0130, .0115, .0125, .0165, .0085]), 4, caps=False), R, "HeadMouth"))
        bits.append(hang_on(props.tube("bits", np.array([(.028, .818, .178), (.050, .862, .132), (.044, .900, .090)]) * M, np.array([.0100, .0095, .0105]), 3, caps=False), R, "HeadMouth"))
    bits = props.merge("bits", *bits)
    # ---- spines and claws
    need = {}
    for s, m in (("Left", -1), ("Right", 1)):
        for nm, u_, l_, f_, k, n in (("Arm", "UpperArm", "LowerArm", "Hand", .85, 4), ("Mid", "MidUpper", "MidLower", "MidTip", 1.0, 5), ("Leg", "UpperLeg", "LowerLeg", "Foot", 1.2, 6)):
            A, K, C, T_ = R.j(s + u_), R.j(s + l_), R.j(s + f_), R.t(s + f_)
            e1, e2, e3 = norm(K - A), norm(C - K), norm(T_ - C)
            n_ = norm(np.cross(e1, e2))
            o2 = np.cross(n_, e2)
            o2 = o2 if o2[2] > 0 else -o2
            for row, (dr, t0, t1, cnt) in enumerate(((o2, .16, .90, n), (norm(n_ - .45 * o2), .24, .985, n - 1), (norm(-n_ - .45 * o2), .20, .985, n - 1))):
                for q in np.linspace(t0, t1, cnt):
                    at_ = mid(K, C, q)
                    g = surface(b, at_[None], dr, .06)[0]
                    L_ = (.052 + .016 * rng.random() + .014 * (q > .9)) * k
                    need.setdefault(s + l_, []).append(tooth(g - dr * .003, norm(e2 * .80 + dr * .75 + rng.normal(0, .06, 3)), .0068 * k ** .5, L_, dr, 3))
            for q in np.linspace(.42, .86, 3 if nm != "Leg" else 2):
                dr = -np.cross(n_, e1) * np.sign(np.cross(n_, e1)[2])
                g = surface(b, mid(A, K, q)[None], dr, .09)[0]
                need.setdefault(s + u_, []).append(tooth(g - dr * .003, norm(e1 * .7 + dr), .0062, .036 * k, dr, 3))
            sd = norm(np.cross(e3, up))
            for o_ in (-1, 1):
                need.setdefault(s + f_, []).append(tooth(T_ - e3 * .006 + sd * o_ * .006 + [0, 0, .004], norm(e3 * .75 + sd * o_ * .62 + up * .10), .0075, .046 * k, -up * .010, 3))
    in_rows([t for v in need.values() for t in v], .16)
    spines = props.merge("spines", *[hang_on(props.merge("spines", *v), R, k) for k, v in need.items()])
    rest = sum(x.lt.sum() - 2 * len(x.lt) for x in (shield, wings, under, fans, feelers, bits, spines))

    def weight(q):
        return 1.0 + 1.0 * lb(q, "Head") + 0.8 * q.extra["eye"] + 0.7 * q.extra["limb"] - 0.45 * smoothstep(.30, .36, q.co[:, 2]) * (q.extra["limb"] < .5) * (lb(q, "Head") < .3)      # the back lies under wings
    legs = [("%s%s" % (s, a), "%s%s" % (s, e), "%s%s" % (s, f)) for s in ("Left", "Right") for a, e, f in (("UpperArm", "LowerArm", "Hand"), ("MidUpper", "MidLower", "MidTip"), ("UpperLeg", "LowerLeg", "Foot"))]
    grp = limb_groups(R, [("Hips", "Abdomen", "Chest"), ("Head",)] + legs)

    def scale(p, fc):
        hidden = smoothstep(.33, .37, fc[:, 2]) * (fc[:, 1] < .60) * (np.abs(fc[:, 0]) < .24)
        return 1.0 + .55 * smoothstep(.70, .76, fc[:, 1]) * (np.abs(fc[:, 0]) < .15) - .50 * hidden

    def folded(A, names):
        co = A.co.copy()
        v = np.unique(A.lv[np.repeat(A.pid == names.index("fans"), A.lt)])
        p0 = R.j("Fans")
        co[v] = p0 + (co[v] - p0) * FOLD
        return co
    finish3(cid, R, [("skin", b, 4985 - rest, [b], 1.0, dict(neat=True, weight=weight, qem=dict(reg=.002, shape=.10), charts=(64, .0016), groups=grp, scale=scale)), ("shield", shield, 999, None, 1.25, {}), ("wings", wings, 999, None, 1.15, {}),
                     ("under", under, 999, None, .45, {}), ("fans", fans, 999, None, .45, {}), ("feelers", feelers, 999, None, .9, {}), ("bits", bits, 999, None, 1.0, {}), ("spines", spines, 999, None, .9, {})],
            smart=(), extra={"sculpt": {k: d[k] for k in ("sockets", "feeler")}}, ao_dist=.30, folded=folded)


# ================================================================ spider
def parcel(R):
    """What it keeps for later: something small and green, wrapped up to the shins. Hangs from the spinnerets."""
    a, e = R.j("Bundle"), R.t("Bundle")
    ax = norm(e - a)
    x = np.array([1.0, 0, 0])
    y = np.cross(ax, x)
    F = np.stack([x, y, ax], -1)
    n = 8
    t = np.arange(n) / n * 2 * np.pi
    prof = [(.050, .020), (.085, .062), (.170, .112), (.275, .128), (.375, .104), (.455, .066), (.490, .046)]      # along, radius
    G = np.array([[a + F @ np.array([r * np.cos(q + .2 * i) * 1.06, r * np.sin(q + .2 * i) * .94, s]) for q in t] for i, (s, r) in enumerate(prof)])
    silk = props.grid("silk", G, True, cap0=True)
    if np.mean(np.sum((silk.co - G.mean((0, 1))) * silk.vnormals(), 1)) < 0:
        silk = props.flip(silk)
    threads = props.merge("silk", *[props.tube("silk", np.array([a + d, a + ax * .05 + d * .25, a + ax * .10 + d * 1.2]), .0050, 3, caps=False) for d in (np.array([.042, .010, .020]), np.array([-.042, .010, .010]))])
    # a leg and the stand it is moulded to
    o = a + ax * .47
    leg = props.tube("toy", np.array([o - ax * .05, o + ax * .045, o + ax * .115]), np.array([.030, .028, .026]), 5, caps=False)
    boot = props.move(props.box("toy", (.052, .118, .044), 0.0), F, o + ax * .128 + F[:, 1] * .022)
    stand = props.move(props.turned("toy", [(0, .088), (.014, .080)], 0, 10), np.stack([F[:, 0], F[:, 1] * 1.5, F[:, 2]], -1), o + ax * .150 + F[:, 1] * .010)
    toy = props.merge("toy", leg, boot, stand)
    return hang_on(props.merge("silk", silk, threads), R, "Bundle"), hang_on(toy, R, "Bundle")


def geo_spider(cid="spider"):
    d, P, R = sculpted(cid)
    b = P["skin"]
    lb = lambda q, *k: q.W[:, R.pick(*k)].sum(1)
    rng = np.random.default_rng(17)
    need = {}
    put = lambda bone, at, dr, L, r, back=(0, 0, 0): need.setdefault(bone, []).append(tooth(at - norm(dr) * .004, dr, r, L, np.asarray(back, float), 3))
    for s in ("Left", "Right"):
        for u_, l_, f_ in (("UpperArm", "LowerArm", "Hand"), ("MidUpper", "MidLower", "MidTip"), ("RearUpper", "RearLower", "RearTip"), ("UpperLeg", "LowerLeg", "Foot")):
            for bn, n, t0, t1, L in ((s + u_, 5, .25, .93, .085), (s + l_, 8, .20, .97, .105), (s + f_, 6, .06, .66, .085)):
                A, B = R.j(bn), R.t(bn)
                e = norm(B - A)
                x = norm(np.cross(e, [.31, .2, .93]))
                y = np.cross(e, x)
                for i, q in enumerate(np.linspace(t0, t1, n)):
                    a = 2.4 * i + rng.normal(0, .35) + (0 if s == "Left" else 1.1)
                    dr = np.cos(a) * x + np.sin(a) * y
                    g = surface(b, mid(A, B, q)[None], dr, .11)[0]
                    put(bn, g, norm(dr * .80 + e * .70), L * rng.uniform(.75, 1.2), .0062)
            T_, e3 = R.t(s + f_), norm(R.t(s + f_) - R.j(s + f_))         # claws
            fw = norm(np.array([e3[0], e3[1], 0]))
            sd = np.array([-fw[1], fw[0], 0])
            for o in (-1, 1):
                put(s + f_, T_ + [0, 0, .010] + sd * .010 * o, norm(fw + sd * .45 * o - np.array([0, 0, .22])), .040, .0085)
    # stubble on the hind body, along its outline most of all
    c0 = np.array([0, -.44, .618])
    for i in range(64):
        a, h = rng.uniform(0, 2 * np.pi), rng.uniform(-.45, .95)
        dr = norm(np.array([np.cos(a) * .8, np.sin(a) * 1.1, h]))
        if dr[1] > .72 or (abs(dr[0]) < .20 and dr[1] < -.8):
            continue
        g = rays_out(b, c0, dr)[0]
        if np.linalg.norm(g - c0) > .46:       # that was a leg
            continue
        put("Abdomen", g, norm(dr * .85 + np.array([0, -.75, .05])), rng.uniform(.055, .085), .0060)
    in_rows([t for v in need.values() for t in v], .20)
    spines = props.merge("spines", *[hang_on(props.merge("spines", *v), R, k) for k, v in need.items()])
    silk, toy = parcel(R)
    rest = sum(x.lt.sum() - 2 * len(x.lt) for x in (spines, silk, toy))

    def weight(q):
        return 1.0 + 1.1 * lb(q, "Head") + 1.6 * q.extra["eye"] + .9 * q.extra["jaw"] + .4 * q.extra["palp"] + .35 * q.extra["limb"]
    legs = [("%s%s" % (s, a), "%s%s" % (s, e), "%s%s" % (s, f)) for s in ("Left", "Right") for a, e, f in (("UpperArm", "LowerArm", "Hand"), ("MidUpper", "MidLower", "MidTip"), ("RearUpper", "RearLower", "RearTip"), ("UpperLeg", "LowerLeg", "Foot"))]
    grp = limb_groups(R, [("Hips",), ("Head",), ("Abdomen",), ("LeftHeadJaw",), ("RightHeadJaw",), ("LeftHeadPalp",), ("RightHeadPalp",)] + legs)

    def scale(p, fc):
        w = p.W[p.lv.reshape(-1, 3)].mean(1)
        face = w[:, R.pick("Head", "LeftHeadJaw", "RightHeadJaw")].sum(1)
        return 1.0 + .75 * face + .25 * w[:, R.pick("Hips", "Abdomen")].sum(1) * (fc[:, 2] > .55) - .10 * p.extra["limb"][p.lv.reshape(-1, 3)].mean(1)
    finish3(cid, R, [("skin", b, 4990 - rest, [b], 1.0, dict(neat=True, weight=weight, qem=dict(reg=.002, shape=.10), charts=(64, .0020), groups=grp, scale=scale)), ("silk", silk, 999, None, 1.1, {}), ("toy", toy, 999, None, 1.1, {}), ("spines", spines, 999, None, .75, {})],
            smart=("silk", "toy"), extra={"sculpt": {"eyes": d["eyes"]}}, ao_dist=.30)


# ================================================================ rat
def rolled(p, nv, nu):
    """UVs of a grid that is closed around (nv rings of nu points, made by props.grid, ends open or capped at the end): cut along one line and laid flat."""
    G = p.co[:nv * nu].reshape(nv, nu, 3)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G.mean(1), axis=0), axis=1))]
    w = np.linalg.norm(np.roll(G, -1, 1) - G, axis=2).sum(1).mean() / nu
    v, u = [a.ravel() for a in np.meshgrid(np.arange(nv - 1), np.arange(nu), indexing="ij")]
    uv = np.stack([np.stack([u * w, s[v]], -1), np.stack([(u + 1) * w, s[v]], -1), np.stack([(u + 1) * w, s[v + 1]], -1), np.stack([u * w, s[v + 1]], -1)], 1).reshape(-1, 2)
    left = len(p.lv) - len(uv)
    if left:
        u = np.arange(nu)
        end = np.linalg.norm(p.co[-1] - G[-1].mean(0)) + .6 * w
        uv = np.concatenate([uv, np.stack([np.stack([u * w, 0 * u + s[-1]], -1), np.stack([(u + 1) * w, 0 * u + s[-1]], -1), np.stack([(u + .5) * w, 0 * u + s[-1] + end], -1)], 1).reshape(-1, 2)])
    assert len(uv) == len(p.lv), (len(uv), len(p.lv))
    p.uv = uv
    return p


def bent(path, radius, sides=3, up=(0, 0, 1), squash=1.0, name="claws", point=True):
    """Thin horn, wire or hair along a path: rings, and a point at the end."""
    path, radius = np.asarray(path, float), np.broadcast_to(np.asarray(radius, float), (len(path),))
    k = len(path) - (1 if point else 0)
    p = props.tube(name, path[:k] if k > 1 else np.stack([path[0], path[0] + (path[1] - path[0]) * .01]), radius[:k] if k > 1 else radius[[0, 0]], sides, "Hips", caps=False, up=up, squash=squash)
    k = max(k, 2)
    if point:
        n = len(p.co)
        p = props.part(name, np.concatenate([p.co, path[-1:]]), [tuple(q) for q in p.lv.reshape(-1, 4)] + [(n - sides + i, n - sides + (i + 1) % sides, n) for i in range(sides)])
    p = rolled(p, k, sides)
    ax = np.repeat(path[:k] if len(path) > 2 or not point else path[[0, 0]], sides, 0)
    if np.mean(np.sum((p.co[:k * sides] - ax) * p.vnormals()[:k * sides], -1)) < 0:
        p = props.flip(p)
    return p


def fur_tufts(b, R, places, flat=.55, sink=.05, gap=1.1):
    """Three-sided wisps of hair on the body b. places: (point near the skin, direction, length, half width). Returns the part and where each one grows
    (point, way out). Extras: tip 0..1, nr."""
    from mathutils import Vector
    from scipy.spatial import cKDTree
    tr = lowpoly.bvh(b)
    out, base, no = [], [], []
    for p, dr, L, r in places:
        h = tr.find_nearest(Vector(p))
        q, n = np.array(h[0]), np.array(h[1])
        dr = norm(np.asarray(dr, float) - n * min(np.asarray(dr, float) @ n - .12, 0))
        e = norm(np.cross(n, dr))
        a = q - n * sink * r / .08 - dr * L * .10
        co = np.array([a + e * r, a - e * r, a + n * r * flat * 1.6, q + dr * L - n * .25 * r])
        t = props.part("coat", co, [(0, 2, 3), (2, 1, 3), (1, 0, 3)])
        t.uv = np.array([(0, 0), (r * 2.2, 0), (r * 1.1, L)] * 3, float) + np.repeat(np.arange(3), 3)[:, None] * [r * 2.4, 0]
        if np.mean(np.sum((t.fcenters() - co.mean(0)) * t.vnormals()[t.lv[t.ls]], -1)) < 0:
            t = props.flip(t)
        out.append(t)
        base.append(q)
        no.append(n)
    in_rows(out, gap)
    base, no = np.array(base), np.array(no)
    p = props.merge("coat", *out)
    _, ix = cKDTree(b.co).query(base, k=5)
    p.W = np.repeat(b.W[ix].mean(1), 4, 0)
    p.extra["tip"] = np.tile([0, 0, 0, 1.0], len(out))
    p.extra["nr"] = np.repeat(np.arange(len(out)), 4).astype(float)
    return p, base, no


def soft_coat(cid, out):
    """Hair is lit like the skin it grows from, not like a spike."""
    f = crowd.load(cid)
    A = f["atlas"]
    k = np.nonzero(np.repeat(A.pid == f["names"].index("coat"), A.lt))[0]
    nr = np.round(A.extra["nr"][A.lv[k]]).astype(int)
    tip = A.extra["tip"][A.lv[k]]
    f["no"][k] = norm(out[nr] * (1.0 + .4 * tip[:, None]) + f["no"][k] * .35)
    ta = f["ta"][k, :3]
    f["ta"][k, :3] = norm(ta - np.sum(ta * f["no"][k], 1, keepdims=True) * f["no"][k])
    crowd.save(cid, **f)


def chisel(at, d, bow, L, w, t, rings=4):
    """Incisor of a rodent: at = middle of its root, d = where it grows, bow = which way it curves (towards the mouth), w wide, t thick, cut off slanting."""
    d, bow = norm(np.asarray(d, float)), np.asarray(bow, float)
    bow = norm(bow - bow @ d * d)
    x = np.cross(d, bow)
    G = []
    for i, s in enumerate(np.linspace(0, 1, rings)):
        c = np.asarray(at, float) + d * L * (s - .18 * s * s) + bow * L * .30 * s * s
        e = norm(d * (1 - .36 * s) + bow * .60 * s)
        n = np.cross(x, e)
        n = n if n @ bow > 0 else -n
        k = 1 - .10 * s
        ty = t * (1 - .30 * s)
        front = c - n * ty * .5
        rear = c + n * ty * .5 - e * (L * .13 if i == rings - 1 else 0)          # the edge is in front
        G.append([front - x * w * .5 * k * .82, front + x * w * .5 * k * .82, mid(front, rear, .45) + x * w * .5 * k, rear + x * w * .5 * k * .7, rear - x * w * .5 * k * .7, mid(front, rear, .45) - x * w * .5 * k])
    p = props.grid("teeth", np.array(G), True, cap1=True)
    if np.mean(np.sum((p.fcenters() - np.mean(G, (0, 1))) * p.vnormals()[p.lv[p.ls]], -1)) < 0:
        p = props.flip(p)
    return p


def snapped_trap(R):
    """Half a trap: board, hammer, spring. Its front looks at the rat, the other end is splinters."""
    import rat_shapes as rs
    o, W, V0, V1, T = rs.TRAP, rs.BOARD[0], rs.BOARD[1], rs.BOARD[2], rs.BOARD[3]
    top = rs.BOARD_TOP
    P = lambda u, v, w: o + np.array([u, v, w])
    rng = np.random.default_rng(5)
    e = .035
    tear = [(-1.0, .10), (-.80, -.16), (-.66, .16), (-.40, -.34), (-.21, .02), (.05, -.22), (.27, .20), (.46, -.12), (.70, .10), (.86, -.26), (1.0, .02)]
    rim = [(W, V0 - .16), (W - .17, V0)] + [(-W, V0)] + [(a * W, V1 + b) for a, b in tear]       # one corner is gone
    n = len(rim)
    c = np.mean(rim, 0)
    inn = [tuple(np.array(q) + (c - q) / np.linalg.norm(c - q) * e) for q in rim]
    dz = rng.uniform(-.07, .05, n) * np.array([0] * 3 + [1] * (n - 3))
    co = [P(u, v, top) for u, v in inn] + [P(u, v, top - e + d) for (u, v), d in zip(rim, dz)] + [P(u, v, top - T) for u, v in rim]
    f = [tuple(range(n))]
    for k in range(2):
        f += [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for i in range(n)]
    f.append(tuple(2 * n + i for i in range(n))[::-1])
    board = props.part("board", np.array(co), f)
    t = board.tris()
    if board.vnormals()[:n, 2].mean() < 0:
        board = props.flip(board)
    wood = [board]
    for u, v, L, a in ((-.52, V1 - .02, .52, -.10), (.36, V1 + .02, .42, .16), (.98, V1 - .10, .34, .05)):
        wood.append(tooth(P(u * W, v, top - T * .5), (a, -1, .10 * a), .055, L, (0, 0, 0), 3))
    for q in wood[1:]:
        q.name = "board"
    # wire frame that fell on the tail
    x1, y1, z1 = .66, rs.AXLE, top + .10
    ham = [(-x1, y1 - .05, z1), (-x1, y1 + .25, z1 + .03), (-x1, -.10, .02), (-x1 + .12, .0, .015), (x1 - .12, .0, .015), (x1, -.10, .02), (x1, y1 + .25, z1 + .03), (x1, y1 - .05, z1)]
    steel = [props.tube("steel", np.array([P(*q) for q in ham]), .048, 4, caps=False)]
    steel.append(props.cylinder("steel", P(-.80, y1, z1), P(.80, y1, z1), .040, .040, 4))
    coil = [props.cylinder("coil", P(m * .18, y1, z1), P(m * .56, y1, z1), .125, .125, 8) for m in (-1, 1)]
    legs = [bent([P(m * .22, y1 + .02, z1 + .11), P(m * .24, y1 + .55, z1 + .05), P(m * .30, y1 + .85, top + .06)], [.034, .034, .034], 3, name="steel", point=False) for m in (-1, 1)]
    plate = props.move(props.box("steel", (.46, .52, .022), 0), None, P(.42, -.62, top + .085))
    a = np.radians(9)
    q = plate.co - P(.42, -.62, top + .085)
    plate.co = P(.42, -.62, top + .085) + np.stack([q[:, 0] * np.cos(a) + q[:, 2] * np.sin(a), q[:, 1], q[:, 2] * np.cos(a) - q[:, 0] * np.sin(a)], -1)
    out = {"board": props.merge("board", *wood), "steel": props.merge("steel", *steel, *legs, plate), "coil": props.merge("coil", *coil)}
    return {k: hang_on(v, R, "Trap") for k, v in out.items()}


def geo_rat(cid="rat"):
    import rat_shapes as rs
    d, P, R = sculpted(cid)
    b = P["skin"]
    b.name = "skin"
    lb = lambda q, *k: q.W[:, R.pick(*k)].sum(1)
    rng = np.random.default_rng(29)
    tr = lowpoly.bvh(b)
    from mathutils import Vector

    def ground_at(p):
        """Nearest point of the body and the way out."""
        h = tr.find_nearest(Vector(p))
        return np.array(h[0]), np.array(h[1])
    # ---- tail: naked, in rings; under the wire it is flat, behind it dead
    path = smooth_path(rs.TAIL_PATH, 22)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    live = rs.along_tail(path)
    sides = 8
    G = []
    for i, c in enumerate(path):
        e = norm(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
        x = norm(np.cross(e, [0, 0, 1.0]))
        z = np.cross(x, e)
        r, sq = live[i]
        a = np.arange(sides) / sides * 2 * np.pi + .2
        G.append(c + np.cos(a)[:, None] * x * r * sq + np.sin(a)[:, None] * z * r / sq)
    tail = rolled(props.grid("tail", np.array(G), True, cap1=True), len(G), sides)
    if np.mean(np.sum((tail.co[:-1] - np.repeat(path, sides, 0)) * tail.vnormals()[:-1], 1)) < 0:
        tail = props.flip(tail)
    tail.extra["ring"] = np.minimum(np.arange(len(tail.co)) // sides, len(path) - 1)
    k_ = int(np.argmin(np.abs(path[:, 1] - (rs.TRAP[1] + rs.BOARD[1]))))
    ts = np.append(np.repeat(s / s[-1], sides), 1.0)
    tail = rs_along(tail, R, path, rs)
    tail.extra["ts"] = ts
    # ---- claws
    claws = []
    for sd, m in (("Left", -1), ("Right", 1)):
        for nm, tips in rs.TIPS.items():
            _, _, p0, p1, sc = rs.PAWS[nm]
            for (x, y, z), dr, L in tips:
                q = (np.array([x, y, z]) - p0) * sc + p1
                e = norm(np.array(dr, float))
                z_ = np.array([0, 0, 1.0])
                pa = [q - e * .07 + z_ * .010, q + e * L * .38 + z_ * .030, q + e * L * .78 + z_ * .010, q + e * L - z_ * (q[2] - .012)]
                pa = np.array(pa) if nm == "Hand" else np.array([pa[0], pa[2] + z_ * .012, pa[3]])
                claws.append(hang_on(bent(pa * [m, 1, 1], ([.046, .042, .024, 0] if nm == "Hand" else [.050, .034, 0]), 4 if nm == "Hand" else 3), R, sd + nm))
    in_rows([c for c in claws], .5)
    claws = props.merge("claws", *claws)
    # ---- teeth
    H0, MD, MN, JL = rs.HINGE, rs.MD, rs.MN, rs.JAW_L
    teeth = []
    for m in (-1, 1):
        at = H0 + MD * JL * 1.005 + MN * .02 + np.array([.066 * m, 0, 0])
        teeth.append(hang_on(chisel(at, -MN + MD * .30 + np.array([-.05 * m, 0, 0]), -MD, .46 if m > 0 else .40, .122, .10), R, "Head"))
        lo = np.concatenate([rs.lower(H0 + MD * JL * .955 - MN * .03 + np.array([.052 * m, 0, 0])), rs.swing(np.array([H0 + MN + MD * .42 + np.array([.03 * m, 0, 0]), H0 - MD]), rs.GAPE)])
        teeth.append(hang_on(chisel(lo[0], lo[1] - H0, lo[2] - H0, .54, .094, .088), R, "HeadJaw"))
    teeth = props.merge("teeth", *teeth)
    # ---- whiskers
    hairs_ = []
    for m in (-1, 1):
        for i in range(9):
            a, c = i % 3, i // 3
            q, n = ground_at(np.array([.40 * m, 3.92 + .13 * a, 1.22 + .10 * c - .05 * a]))
            dr = norm(np.array([m * (1.0 - .15 * a), -.35 + .30 * a, .42 * (c - .8)]) + rng.normal(0, .07, 3))
            L = rng.uniform(.95, 1.35) * (1 - .12 * a)
            hairs_.append(hang_on(bent([q - dr * .03, q + dr * L * .45 + [0, -.03, .03], q + dr * L + [0, -.16, -.12]], [.0105, .0075, 0], 3, name="whiskers"), R, "HeadNose"))
    in_rows(hairs_, 1.6)
    whiskers = props.merge("whiskers", *hairs_)
    # ---- coat: where it stands up
    coat, base, out = fur_tufts(b, R, [q[:4] for q in rs.coat_places(rng)])
    trap = snapped_trap(R)
    more = [tail, claws, teeth, whiskers, coat, *trap.values()]
    rest = sum(x.lt.sum() - 2 * len(x.lt) for x in more)
    print("  extras:", {x.name: int(x.lt.sum() - 2 * len(x.lt)) for x in more})

    def weight(q):
        return 1.0 + 1.1 * lb(q, "Head", "HeadJaw", "HeadNose") + 1.4 * q.extra["eye"] + .8 * lb(q, "LeftHeadEar", "RightHeadEar") + 1.0 * q.extra["paw"] + .25 * lb(q, "RightLowerArm", "LeftLowerArm", "RightLowerLeg", "LeftLowerLeg", "RightFoot", "LeftFoot")
    limbs = [("%s%s" % (s_, a), "%s%s" % (s_, e), "%s%s" % (s_, f)) for s_ in ("Left", "Right") for a, e, f in (("UpperArm", "LowerArm", "Hand"), ("UpperLeg", "LowerLeg", "Foot"))]
    limbs = [q + ((q[0].replace("UpperLeg", "Toes"),) if "Leg" in q[0] else ()) for q in limbs]
    grp = limb_groups(R, [("Hips", "Spine", "Chest", "Neck", "Belly", "RightShoulder", "LeftShoulder", "Tail1"), ("Head", "HeadNose"), ("HeadJaw",), ("LeftHeadEar",), ("RightHeadEar",)] + limbs)

    def scale(p, fc):
        w = p.W[p.lv.reshape(-1, 3)].mean(1)
        face = w[:, R.pick("Head", "HeadJaw", "HeadNose", "LeftHeadEar", "RightHeadEar")].sum(1)
        paw = p.extra["paw"][p.lv.reshape(-1, 3)].mean(1)
        n = p.vnormals()[p.lv.reshape(-1, 3)].mean(1)
        return 1.0 + .60 * face + .40 * paw - .35 * smoothstep(-.3, -.9, n[:, 2]) * (1 - face) * (1 - paw)
    q = b.copy()
    finish3(cid, R, [("skin", q, 4995 - rest, [b], 1.0, dict(neat=True, weight=weight, qem=dict(reg=.0008, shape=.10), charts=(64, .035), groups=grp, scale=scale)), ("tail", tail, 999, None, .95, {}), ("claws", claws, 999, None, 1.0, {}), ("teeth", teeth, 999, None, 1.7, {}),
                     ("whiskers", whiskers, 999, None, .5, {}), ("coat", coat, 999, None, .62, {}), ("board", trap["board"], 999, None, 1.35, {}), ("steel", trap["steel"], 999, None, 1.1, {}), ("coil", trap["coil"], 999, None, 1.2, {})],
            smart=("board", "steel", "coil", "teeth"), extra={"sculpt": {"eyes": d["eyes"]}, "tuft": (base, out)}, ao_dist=1.1)
    soft_coat(cid, out)


def rs_along(p, R, path, rs):
    """Weights of the tail: bone after bone, the last piece rigid with the trap."""
    names = ["Hips", "Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Trap"]
    y = path[p.extra.pop("ring").astype(int)][:, 1]
    p.W = np.zeros((len(p.co), len(R)))
    left = np.ones(len(y))
    for a, b in zip(names[:-1], names[1:]):
        j = R.j(b)[1] + (rs.BOARD[1] + .05 if b == "Trap" else 0)
        out = smoothstep(j + .30, j - .30, y) if b != "Trap" else smoothstep(j + .22, j - .05, y)
        p.W[:, R.i[a]] = left * (1 - out)
        left = left * out
    p.W[:, R.i["Trap"]] = left
    return p


# ================================================================ coyote
def geo_coyote(cid="coyote"):
    import coyote_shapes as cs
    d, P, R = sculpted(cid)
    b = P["skin"]
    b.name = "skin"
    lb = lambda q, *k: q.W[:, R.pick(*k)].sum(1)
    rng = np.random.default_rng(41)
    # the tail hangs next to the hocks, but it does not hang on them
    legs_ = R.pick(*[s_ + x for s_ in ("Left", "Right") for x in ("UpperLeg", "LowerLeg", "Foot", "Toes")])
    k = np.nonzero(lb(b, "Tail1", "Tail2", "Tail3") > .10)[0]
    b.W[np.ix_(k, legs_)] = 0
    b.W[k] /= b.W[k].sum(1, keepdims=True)
    # ---- teeth
    teeth = []
    for m in (-1, 1):
        for i, (x, f, u, L, r, lean, bow) in enumerate(cs.UP):
            sides = 5 if bow else 3 if i < 2 else 4
            teeth.append(hang_on(tooth(cs.H(x * m, f, u), -cs.U + cs.F * lean + cs.X * m * (.10 if bow else 0), r, L * rng.uniform(.9, 1.08), -cs.F, sides, bow), R, "Head"))
        for i, (x, f, u, L, r, lean, bow) in enumerate(cs.LOW):
            sides = 5 if bow else 3 if i < 2 else 4
            teeth.append(hang_on(tooth(cs.JP(x * m, f, u), cs.JU + cs.JF * lean + cs.X * m * (.14 if bow else 0), r, L * rng.uniform(.9, 1.08), -cs.JF, sides, bow), R, "HeadJaw"))
    in_rows(teeth, .08)
    teeth = props.merge("teeth", *teeth)
    # ---- claws
    claws = []
    for sd, m in (("Left", -1), ("Right", 1)):
        for nm, B in (("Fingers", R.j(sd + "Fingers")), ("Toes", R.j(sd + "Toes"))):
            for dx, dy, r in cs.TOES:
                q = B + np.array([dx * m, dy + r * .55, -.040])
                e = np.array([dx * .12 * m, 1.0, 0])
                L = cs.CLAW * (1 if nm == "Fingers" else .9)
                claws.append(hang_on(bent([q - e * .010 + [0, 0, .004], q + e * L * .45 + [0, 0, .005], q + e * L - [0, 0, q[2] - .004]], [.0078, .0062, 0], 3), R, sd + nm))
    in_rows(claws, .10)
    claws = props.merge("claws", *claws)
    # ---- tongue
    G, ts = [], []
    for f, w, h, u in ((.060, .0190, .0100, .000), (.120, .0205, .0100, .002), (.175, .0195, .0088, .0045), (.225, .0170, .0074, .0055), (.268, .0135, .0058, .0050), (.294, .0075, .0038, .0035)):
        a = np.arange(6) / 6 * 2 * np.pi
        G.append(np.array([cs.JP(np.cos(t) * w, f, u + np.sin(t) * h * (1.0 if np.sin(t) < 0 else .55) - (.0022 if abs(np.cos(t)) < .2 and np.sin(t) > 0 else 0)) for t in a + np.pi / 6]))
        ts.append(f)
    tongue = rolled(props.grid("tongue", np.array(G), True, cap1=True), len(G), 6)
    if np.mean(np.sum((tongue.co[:36] - np.repeat(np.array(G).mean(1), 6, 0)) * tongue.vnormals()[:36], 1)) < 0:
        tongue = props.flip(tongue)
    k = smoothstep(.135, .215, np.append(np.repeat(ts, 6), .30))
    tongue.W = np.zeros((len(tongue.co), len(R)))
    tongue.W[:, R.i["HeadTongue"]], tongue.W[:, R.i["HeadJaw"]] = k, 1 - k
    # ---- the aerial of somebody's car, in its back teeth
    path = smooth_path(cs.AERIAL, 11)
    aerial = bent(path, np.linspace(.0052, .0034, len(path)), 4, name="aerial", point=False)
    knob = props.cylinder("aerial", path[-1] - norm(path[-1] - path[-2]) * .004, path[-1] + norm(path[-1] - path[-2]) * .016, .0085, .0070, 5)
    knob = rolled(props.grid("aerial", knob.co[:10].reshape(2, 5, 3), True, cap1=True), 2, 5)
    if np.mean(np.sum((knob.co - knob.co.mean(0)) * knob.vnormals(), 1)) < 0:
        knob = props.flip(knob)
    knob.uv = knob.uv + [.12, 0]
    aerial = hang_on(props.merge("aerial", aerial, knob), R, "HeadJaw")
    # ---- what is left of the coat
    places = cs.coat_places(rng)
    coat, base, out = fur_tufts(b, R, [q[:4] for q in places], gap=.3)
    kind = np.array([("back", "neck", "cheek", "leg", "tail").index(q[4]) for q in places])
    more = [teeth, claws, tongue, aerial, coat]
    cnt = {x.name: int(x.lt.sum() - 2 * len(x.lt)) for x in more}
    print("  extras:", cnt)

    def weight(q):
        return 1.0 + 1.9 * lb(q, "Head", "HeadJaw") + 2.6 * q.extra["eye"] + 1.0 * q.extra["ear"] + .7 * q.extra["paw"] + .9 * q.extra["mouth"] + .30 * lb(q, "RightLowerArm", "LeftLowerArm", "RightLowerLeg", "LeftLowerLeg", "RightFoot", "LeftFoot", "LeftHand", "RightHand")
    limbs = [tuple(s_ + x for x in q) for s_ in ("Left", "Right") for q in (("UpperArm", "LowerArm", "Hand", "Fingers"), ("UpperLeg", "LowerLeg", "Foot", "Toes"))]
    grp = limb_groups(R, [("Hips", "Spine", "Chest", "Neck", "RightShoulder", "LeftShoulder"), ("Neck1", "Head"), ("HeadJaw",), ("LeftHeadEar",), ("RightHeadEar",), ("Tail1", "Tail2", "Tail3")] + limbs)

    def scale(p, fc):
        w = p.W[p.lv.reshape(-1, 3)].mean(1)
        face = w[:, R.pick("Head", "HeadJaw")].sum(1)
        n = p.vnormals()[p.lv.reshape(-1, 3)].mean(1)
        return 1.0 + .85 * face + .30 * w[:, R.pick("LeftHeadEar", "RightHeadEar")].sum(1) - .30 * smoothstep(-.4, -.95, n[:, 2]) * (1 - face)
    finish3(cid, R, [("skin", b, 4994 - sum(cnt.values()), [b], 1.0, dict(neat=True, weight=weight, qem=dict(reg=.002, shape=.10), charts=(64, .0020), groups=grp, scale=scale)), ("teeth", teeth, 999, None, 1.9, {}), ("claws", claws, 999, None, 1.0, {}),
                     ("tongue", tongue, 999, None, 1.4, {}), ("aerial", aerial, 999, None, 1.1, {}), ("coat", coat, 999, None, .85, {})],
            extra={"sculpt": {"eyes": d["eyes"]}, "tuft": (base, out, kind)}, ao_dist=.30)
    soft_coat(cid, out)


# ================================================================ fly
def wing_net():
    """The top of one right wing (blade 1) as a net of veins. Extras: wu, wv, ww = its own coordinates (along, across, up; in lengths of the wing), tube = 1
    for the front edge, which has a body; the rest are ribbons."""
    import fly_shapes as fs
    from scipy.interpolate import PchipInterpolator
    F, out = fs.wing_frame(1), []
    at = lambda q: fs.HINGE + q @ F.T * fs.LENGTH
    count = {"costa": 7, "sc": 2, "r1": 3, "r2": 3, "r4": 3, "m": 6, "rm": 1, "dm": 1, "cu": 3, "a": 2, "rear": 8}
    for nm, (pts, w) in fs.VEINS.items():
        pts, n = np.array(pts), count[nm]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        s /= s[-1]
        q = np.unique(np.r_[s, np.linspace(0, 1, n + 1)]) if len(pts) == n + 1 else np.linspace(0, 1, n + 1)
        q = s if len(pts) == n + 1 else q
        uv = PchipInterpolator(s, pts)(q)
        r = np.interp(q, [0, 1], w) * .5 / fs.LENGTH
        L = np.c_[uv, fs.camber(uv[:, 0], uv[:, 1])]
        if nm == "costa":
            p = bent(L, np.r_[r[:-1], 0], 3, name="wings", point=True)
            loc = p.co
            p.uv = p.uv * fs.LENGTH
        else:
            t = np.gradient(uv, axis=0)
            e = np.c_[norm(np.c_[-t[:, 1], t[:, 0]]), 0 * r]
            G = np.stack([L - e * r[:, None], L + e * r[:, None]], 1)
            p = facing(props.grid("wings", G), (0, 0, 1))
            loc = p.co
            k = p.lv
            ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))] * fs.LENGTH
            p.uv = np.stack([ln[k // 2], (k % 2) * 2 * r[k // 2] * fs.LENGTH], -1)
        p.co = at(loc)
        p.extra["wu"], p.extra["wv"], p.extra["ww"] = loc.T
        p.extra["tube"] = np.full(len(loc), float(nm == "costa"))
        out.append(p)
    loc = np.array([(.040, -.020, .004), (.070, -.075, .0), (.125, -.100, -.004), (.150, -.060, .0), (.110, -.020, .006)])       # the lobe at its root is thick enough to be seen
    p = facing(props.part("wings", loc, [(0, 1, 2), (0, 2, 3), (0, 3, 4)]), (0, 0, 1))
    p.uv = loc[p.lv, :2] * fs.LENGTH
    p.co = at(loc)
    p.extra["wu"], p.extra["wv"], p.extra["ww"] = loc.T
    p.extra["tube"] = np.zeros(5)
    out.append(p)
    in_rows(out, 1.0)
    return props.merge("wings", *out)


def clone_wings(cid, R):
    """Six blades and their undersides out of the one in the atlas: they share its place in the picture."""
    import fly_shapes as fs
    f = crowd.load(cid)
    A = f["atlas"]
    w = np.nonzero(A.pid == f["names"].index("wings"))[0]
    assert (A.lt == 3).all()
    lp = (w[:, None] * 3 + np.arange(3)).ravel()
    vs, inv = np.unique(A.lv[lp], return_inverse=True)
    loc = np.stack([A.extra[k][vs] for k in ("wu", "wv", "ww")], -1)
    tube = A.extra["tube"][A.lv[lp]].reshape(-1, 3).mean(1) > .5
    F1 = fs.wing_frame(1)
    no, ta, uv = f["no"][lp].copy(), f["ta"][lp].copy(), A.uv[lp].copy()
    flat = np.repeat(~tube, 3)
    no[flat] = F1[:, 2]                                                                       # ribbons are lit like the sheet they lie in
    ta[:, :3] = norm(ta[:, :3] - np.sum(ta[:, :3] * no, 1, keepdims=True) * no)
    f["no"][lp], f["ta"][lp] = no, ta
    swap = np.arange(len(lp)).reshape(-1, 3)[:, ::-1].ravel()
    n0 = len(A.co)
    add = dict(co=[A.co], lv=[A.lv], uv=[A.uv], no=[f["no"]], ta=[f["ta"]], W=[A.W], pid=[A.pid], lt=[A.lt])
    ex = {k: [v] for k, v in A.extra.items()}
    for k in (1, 2, 3):
        T = fs.wing_frame(k) @ F1.T
        for s, m in (("Right", 1), ("Left", -1)):
            M = np.diag([m, 1.0, 1.0])
            co = (fs.HINGE + loc @ fs.wing_frame(k).T * fs.LENGTH) @ M
            N, X = no @ T.T @ M, ta[:, :3] @ T.T @ M
            for low in (False, True):
                if k == 1 and m == 1 and not low:
                    continue                                                                 # that is the one it was made from
                keep = np.nonzero(~tube)[0] if low else np.arange(len(w))
                l_ = (keep[:, None] * 3 + np.arange(3)).ravel()
                turn_ = (m < 0) != low
                if turn_:
                    l_ = l_.reshape(-1, 3)[:, ::-1].ravel()
                sg = -1.0 if low else 1.0
                add["co"].append(co - (fs.wing_frame(k)[:, 2] @ M) * (.0022 if low else 0))
                add["lv"].append(inv[l_] + n0)
                add["uv"].append(uv[l_])
                add["no"].append(N[l_] * sg)
                add["ta"].append(np.c_[X[l_], ta[l_, 3] * (-1 if turn_ else 1)])
                W = np.zeros((len(vs), len(R)))
                W[:, R.i["%sWing%d" % (s, k)]] = 1
                add["W"].append(W)
                add["pid"].append(np.full(len(keep), A.pid[w[0]]))
                add["lt"].append(np.full(len(keep), 3))
                for e in ex:
                    ex[e].append(A.extra[e][vs])
                n0 += len(vs)
    B = type(A)("atlas", np.concatenate(add["co"]), np.concatenate(add["lt"]), np.concatenate(add["lv"]), np.concatenate(add["uv"]), np.concatenate(add["W"]), extra={k: np.concatenate(v) for k, v in ex.items()})
    B.pid, B.nisl = np.concatenate(add["pid"]), A.nisl
    f["atlas"], f["no"], f["ta"] = B, np.concatenate(add["no"]), np.concatenate(add["ta"])
    crowd.save(cid, **f)
    print("%s with all wings: %d tris, %d verts" % (cid, B.ntris(), len(B.co)))
    assert B.ntris() <= 5000


def fly_paper(b, R):
    """A strip of the thing it was meant to stay on. Glued to its belly at the top, torn off at the bottom."""
    import fly_shapes as fs
    from scipy.interpolate import PchipInterpolator
    P0 = fs.PAPER
    path = np.array([(.020, -.385, .30), (.026, -.440, .32)] + list(P0))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    q = np.r_[0, s[1], s[2], np.linspace(s[2], s[-1], 7)[1:]]
    C = PchipInterpolator(s, path)(q)
    rag = np.array([.86, 1.0, 1.02, .97, 1.03, .94, 1.0, .96, .80]), np.array([1.0, .94, 1.0, 1.04, .92, 1.0, 1.02, .90, .97])
    G = np.empty((len(q), 4, 3))
    for i, c in enumerate(C):
        a = np.radians(np.interp(q[i], [0, s[2], s[-1]], [4, 0, 38]))
        e = np.array([np.cos(a), -np.sin(a), 0])
        for k, u in enumerate((-1, -.36, .36, 1)):
            G[i, k] = c + e * u * fs.PAPER_W * .5 * (rag[0] if u < 0 else rag[1])[i] + np.array([-np.sin(a), -np.cos(a), 0]) * (.020 * (u * u - .4)) * smoothstep(s[2], s[-1], q[i])
    G[:3] = surface(b, G[:3].reshape(-1, 3), (0, 0, -1), .22).reshape(3, 4, 3) - np.array([.006, .011, .013])[:, None, None] * [0, 0, 1]
    G[-1] += np.array([(0, 0, .030), (0, 0, -.022), (0, 0, .012), (0, 0, .052)])
    out = []
    for sg in (1, -1):
        p = props.grid("paper", G)
        if (np.mean(p.vnormals()[:, 1]) < 0) == (sg > 0):
            p = props.flip(p)
        p.co = p.co + p.vnormals() * .0012
        k = p.lv
        w = np.array([-1, -.36, .36, 1]) * .5 * fs.PAPER_W
        p.uv = np.stack([w[k % 4] * sg, q[k // 4]], -1)
        p.extra["pu"], p.extra["pv"], p.extra["back"] = np.tile((np.array([-1, -.36, .36, 1]) + 1) / 2, len(q)), np.repeat(q / s[-1], 4), np.full(len(p.co), float(sg < 0))
        L = (s[-1] - s[2]) / 3
        x = np.repeat((q - s[2]) / L, 4)
        p.W = np.zeros((len(p.co), len(R)))
        j1, j2, j3 = smoothstep(-.12, .12, x), smoothstep(.75, 1.25, x), smoothstep(1.75, 2.25, x)
        for n_, v in (("Abdomen", 1 - j1), ("Paper1", j1 * (1 - j2)), ("Paper2", j1 * j2 * (1 - j3)), ("Paper3", j1 * j2 * j3)):
            p.W[:, R.i[n_]] = v
        out.append(p)
    in_rows(out, 1.0)
    return props.merge("paper", *out)


def geo_fly(cid="fly"):
    import fly_shapes as fs
    d, P, R = sculpted(cid)
    b = P["skin"]
    lb = lambda q, *k: q.W[:, R.pick(*k)].sum(1)
    rng = np.random.default_rng(23)
    up = np.array([0, 0, 1.0])
    need = {}
    put = lambda bone, at, dr, L, r, back=(0, 0, 0), bow=0.0: need.setdefault(bone, []).append(tooth(at - norm(dr) * .002, dr, r, L, np.asarray(back, float), 3, bow))
    j = lambda a=.12: rng.uniform(1 - a, 1 + a)
    # ---- bristles: on the back in rows, all of them lean backwards
    for m in (-1, 1):
        for i, y in enumerate(np.linspace(.200, -.095, 6)):
            put("Hips", surface(b, (.062 * m, y, .66), up, .2)[0], (m * .10, -.72, .66), (.062 + .010 * i) * j(), .0038)
        for y in (.170, .100, -.020, -.080):
            put("Hips", surface(b, (.020 * m, y, .66), up, .2)[0], (0, -.85, .52), .046 * j(), .0030)
        for y, z, L in ((.200, .600, .062), (.150, .572, .070), (.110, .585, .088), (.020, .610, .080), (-.030, .625, .096), (-.080, .610, .090)):
            put("Hips", surface(b, (.05 * m, y, z), (m, 0, .35), .3)[0], (m * .62, -.60, .52), L * j(), .0038)
        for a, L in ((16, .118), (42, .125), (68, .105), (96, .070)):
            q = np.radians(a)
            dr = np.array([np.sin(q) * m, -np.cos(q), .12])
            put("Hips", surface(b, np.array([0, -.168, .645]), dr, .25)[0], (np.sin(q) * .55 * m, -np.cos(q) * .9 - .25, .42), L * j(.06), .0042)
    # ---- the hind body: a row before every edge, a brush at the end
    for y, n, a0, L in ((-.385, 8, 78, .055), (-.452, 10, 96, .072)):
        for a in np.radians(np.linspace(-a0, a0, n)):
            dr = np.array([np.sin(a), 0, np.cos(a)])
            put("Abdomen", surface(b, np.array([0, y, .500]), dr, .30)[0], dr * .55 + [0, -.80, .06], L * j(), .0036)
    for a in np.radians(np.arange(9) * 40 + 12):
        dr = norm(np.array([np.sin(a) * .8, -.8, np.cos(a) * .7]))
        put("Abdomen", surface(b, np.array([0, -.465, .485]), dr, .20)[0], dr + [0, -.35, 0], .060 * j(), .0034)
    # ---- the face: crossed between the eyes, a pair at the mouth, orange stubble on the cheeks
    for m in (-1, 1):
        for i, z in enumerate((.612, .640, .666, .690)):
            put("Head", surface(b, (.030 * m, .42, z), (0, 1, .25), .2)[0], (-m * .42, .80, .42 - .12 * i), .040 * j(), .0028)
        put("Head", surface(b, (.040 * m, .375, .66), (m * .1, -.1, 1), .2)[0], (m * .35, -.45, .85), .078 * j(), .0034)
        put("Head", surface(b, (.052 * m, .400, .66), (m * .1, 0, 1), .2)[0], (m * .55, .25, .80), .060 * j(), .0032)
        put("Head", surface(b, (.042 * m, .40, .462), (0, 1, 0), .2)[0], (-m * .35, .85, -.32), .066 * j(), .0034)
        put("Head", surface(b, (.046 * m, .40, .440), (0, 1, 0), .2)[0], (-m * .20, .80, -.50), .044 * j(), .0030)
        for i in range(8):
            q = np.array([(.070 + .016 * (i % 2)) * m, .378 + .014 * i, .450])
            put("Head", surface(b, q, norm(np.array([m * .35, .1, -1])), .2)[0], (m * .28, .10, -.95), .040 * j(.25), .0028)
    # ---- legs
    for s in ("Left", "Right"):
        for u_, l_, f_ in (("UpperArm", "LowerArm", "Hand"), ("MidUpper", "MidLower", "MidTip"), ("UpperLeg", "LowerLeg", "Foot")):
            for bn, n, t0, t1, L in ((s + u_, 3, .35, .88, .042), (s + l_, 5, .22, .97, .052)):
                A, B = R.j(bn), R.t(bn)
                e = norm(B - A)
                x = norm(np.cross(e, [.31, .2, .93]))
                y = np.cross(e, x)
                for i, q in enumerate(np.linspace(t0, t1, n)):
                    a = 2.4 * i + rng.normal(0, .35) + (0 if s == "Left" else 1.1)
                    dr = np.cos(a) * x + np.sin(a) * y
                    put(bn, surface(b, mid(A, B, q)[None], dr, .07)[0], norm(dr * .85 + e * .65), L * j(.25), .0032)
    in_rows([t for v in need.values() for t in v], .20)
    bristles = props.merge("bristles", *[hang_on(props.merge("bristles", *v), R, k) for k, v in need.items()])
    # ---- the feathers on its feelers
    ar = []
    for m in (-1, 1):
        pa = np.array([(.0285, .522, .566), (.034, .552, .574), (.041, .580, .568), (.048, .604, .552)]) * [m, 1, 1]
        ar.append(bent(pa, [.0032, .0024, .0017, 0], 3, name="arista"))
        for t in (1, 1.6, 2.2):
            o = pa[int(t)] + (pa[int(t) + 1] - pa[int(t)]) * (t % 1)
            for sg in (-1, 1):
                ar.append(tooth(o, np.array([.25 * m, .55, sg * .95]), .0014, .024, (0, 0, 0), 3))
    in_rows(ar, .15)
    arista = hang_on(props.merge("arista", *ar), R, "Head")
    # ---- claws
    cl = []
    for s in ("Left", "Right"):
        for f_ in ("Hand", "MidTip", "Foot"):
            T_, e3 = R.t(s + f_), norm(R.t(s + f_) - R.j(s + f_))
            sd = norm(np.cross(e3, up))
            fw = norm(np.array([e3[0], e3[1], .02]))
            cl += [hang_on(tooth(T_ + sd * o * .008 + [0, 0, .004], norm(fw * .8 + sd * .55 * o + e3 * .35), .0048, .032, (0, 0, 0), 3), R, s + f_) for o in (-1, 1)]
    in_rows(cl, .15)
    claws = props.merge("claws", *cl)
    # ---- the two pale scales under each wing root
    lobes = []
    for m in (-1, 1):
        for c, a, e, cup in (((.150, -.062, .606), (.88, -.46, -.12), (.40, .88, .06), (.064, .046, .012)), ((.166, -.006, .636), (.90, -.38, .05), (.36, .92, .02), (.044, .032, .009))):
            a, e = norm(np.array(a)), norm(np.array(e))
            n_ = norm(np.cross(a, e))
            n_ = n_ if n_[2] > 0 else -n_
            t = np.arange(10) / 10 * 2 * np.pi
            c = np.array(c) + a * cup[0] * .55
            rim = np.array([c + a * cup[0] * np.cos(q) * (1 + .10 * np.cos(q)) + e * cup[1] * np.sin(q) - n_ * cup[2] * (.35 + .65 * np.cos(q)) for q in t])
            for low in (0, 1):
                p = disc("lobes", [rim - n_ * .0022 * low], c - n_ * .0022 * low, -n_ if low else n_)
                loc = (p.co - c) @ np.stack([a, e], -1)
                p.uv = loc[p.lv]
                p.extra["wu"] = np.r_[0, np.ones(10)]
                p.co = p.co * [m, 1, 1]
                lobes.append(props.flip(p) if m < 0 else p)
    in_rows(lobes, .3)
    lobes = hang_on(props.merge("lobes", *lobes), R, "Hips")
    paper = fly_paper(b, R)
    wings = wing_net()
    wings = hang_on(wings, R, "RightWing1")
    more = [bristles, arista, claws, lobes, paper, wings]
    cnt = {x.name: int(x.lt.sum() - 2 * len(x.lt)) for x in more}
    tube = int((wings.lt[wings.extra["tube"][wings.lv[wings.ls]] > .5] - 2).sum())
    all_ = 6 * (2 * (cnt["wings"] - tube) + tube)
    print("  extras:", cnt, "all wings", all_)
    left = 4994 - sum(cnt.values()) - (all_ - cnt["wings"])

    def weight(q):
        return 1.0 + .9 * lb(q, "Head") + .8 * q.extra["feeler"] + .7 * q.extra["limb"] + 1.0 * lb(q, "HeadProboscis") + .5 * q.extra["halt"]
    legs = [("%s%s" % (s, a), "%s%s" % (s, e), "%s%s" % (s, f)) for s in ("Left", "Right") for a, e, f in (("UpperArm", "LowerArm", "Hand"), ("MidUpper", "MidLower", "MidTip"), ("UpperLeg", "LowerLeg", "Foot"))]
    grp = limb_groups(R, [("Hips",), ("Head",), ("Abdomen",), ("HeadProboscis",)] + legs)

    def scale(p, fc):
        w = p.W[p.lv.reshape(-1, 3)].mean(1)
        return 1.0 + .45 * w[:, R.pick("Head")].sum(1) - .10 * p.extra["limb"][p.lv.reshape(-1, 3)].mean(1) - .25 * smoothstep(.40, .37, fc[:, 2]) * w[:, R.pick("Hips", "Abdomen")].sum(1)
    finish3(cid, R, [("skin", b, left, [b], 1.0, dict(neat=True, weight=weight, qem=dict(reg=.002, shape=.10), charts=(64, .0016), groups=grp, scale=scale)), ("wings", wings, 999, None, .42, {}), ("lobes", lobes, 999, None, .8, {}),
                     ("paper", paper, 999, None, 1.15, {}), ("bristles", bristles, 999, None, .7, {}), ("arista", arista, 999, None, .7, {}), ("claws", claws, 999, None, .8, {})], ao_dist=.20)
    clone_wings(cid, R)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    for i in a:
        t = time.time()
        globals()["geo_" + i]()
        print(i, "built in %.0fs" % (time.time() - t), flush=True)
