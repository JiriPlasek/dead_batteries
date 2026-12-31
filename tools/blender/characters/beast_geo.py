"""Geometry of everything on more than two legs. Blender: bash run_blender.sh beast_geo.py skitterer [...]   (after beast_sculpt.py)"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crowd2_geo import *  # noqa
from lib import beast  # noqa
from lib.beast import hang_on, like  # noqa

mid = lambda a, b, t: np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def limb_groups(R, parts):
    """fn(part) -> label per triangle: which region (list of bone prefixes) it belongs to; keeps the charts of legs apart from the trunk."""
    idx = [R.pick(*n) for n in parts]

    def f(p):
        w = np.stack([p.W[:, k].sum(1) for k in idx], -1)[p.lv.reshape(-1, 3)].mean(1)
        return w.argmax(1)
    return f


def finish3(cid, R, items, extra=None, ao_dist=0.35, smart=(), limit=5000):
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
    crowd.finish_geometry(cid, low, high, J, T, sc, smart=smart, ao_dist=ao_dist, extra=ex, tight=True)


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


def surface(b, P, d, back=0.03):
    """Where rays through the points P along the directions d meet the part from outside: first hit from outside, else P itself."""
    from mathutils import Vector
    tr = lowpoly.bvh(b)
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


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    for i in a:
        t = time.time()
        globals()["geo_" + i]()
        print(i, "built in %.0fs" % (time.time() - t), flush=True)
