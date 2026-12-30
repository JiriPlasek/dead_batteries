"""Big Earl, step 4 (Blender): low-poly plates with real walls, the thing inside, atlas, normals, occlusion.
bash run_blender.sh earl_geo.py [shell] [guts] [keep]   reads earl_pieces.pkl, earl_guts.pkl, writes .cache/work/earl_low_{shell,guts}.pkl"""
import heapq
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
import bpy  # noqa
import earl_guts as EG  # noqa
import earl_rig as rig  # noqa
from earl_cut import FING, PIECES  # noqa
from earl_rig import NAMES, SIDES, SP, SR  # noqa
from lib import charts, lowpoly, mh, sdf  # noqa
from lib import noise as nz  # noqa
from lib.crowd import comp_ids  # noqa
from lib.hero import eyeball  # noqa
from lib.part import Part  # noqa
from scipy.sparse import coo_matrix  # noqa
from scipy.spatial import cKDTree  # noqa

SIZE = 2048
ALL = list(NAMES) + ["gun", "cig"]
TRIS = {"hat": 2150, "face": 1600, "chin": 360, "headback": 560, "neck": 110, "chest": 900, "belly": 800, "back": 760, "kerchief": 900, "pelvis": 1650, "holster": 560, "revolver": 1050, "cigarette": 80,
        "shoulder": 270, "upper_arm": 430, "forearm": 560, "thigh": 620, "shin": 680, "foot": 1150,
        "hand": 330, "thumb": 130, "thumb_2": 80, "index": 70, "index_2": 90, "fingers": 170, "fingers_2": 210}
SCALE = {"hat": .84, "back": .86, "belly": 1.2, "foot": 1.25, "shin": 1.05, "hand": 1.15, "thumb": 1.1, "thumb_2": 1.1, "index": 1.1, "index_2": 1.1, "fingers": 1.1, "fingers_2": 1.1, "face": 1.30, "chin": 1.30, "pelvis": 1.05,
         "neck": .7, "headback": .9, "cigarette": 1.2, "raw": .72, "edge": 1.0, "revolver": 1.15, "chest": 1.05}
LIMIT = {"hat": 60, "holster": 60}
RAW, EDGE, ROD = (.42, .42), (1.40, .032), (1.00, .042)
OUTER, RIM, INNER, PATCH = 0, 1, 2, 3


def kind(n):
    return n[:-2] if n.endswith(("_l", "_r")) else n


def pn(p):
    """Vertex normals from the sculpt, carried through decimation."""
    n = sdf.normals(p)
    v = p.vnormals()
    bad = (np.linalg.norm(n, axis=1) < .3) | (np.sum(n * v, 1) < 0)
    n[bad] = v[bad]
    return norm(n)


def edges(t):
    return np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])


def border(t, n):
    """Half-edges without a partner."""
    E = edges(t)
    return E[~np.isin(E[:, 0] * n + E[:, 1], E[:, 1] * n + E[:, 0])]


def smoother(t, n, free):
    E = edges(t)
    A = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr()
    A.data[:] = 1
    d = np.maximum(np.asarray(A.sum(1)).ravel(), 1)

    def f(v, k=1, lam=.5):
        for _ in range(k):
            m = (A @ v) / d[:, None]
            v = np.where(free[:, None], v + lam * (m - v), v)
        return v
    return f


def collapse(co, tri, lock, target):
    """Half-edge collapse of free vertices onto a neighbour, cheapest first; locked ones never move or vanish."""
    F = [list(map(int, f)) for f in tri]
    vf = [set() for _ in co]
    for i, f in enumerate(F):
        for v in f:
            vf[v].add(i)
    Q = np.zeros((len(co), 4, 4))
    for f in F:
        a, b, c = co[f]
        n = np.cross(b - a, c - a)
        l = np.linalg.norm(n)
        if l < 1e-12:
            continue
        n = n / l
        q = np.append(n, -n @ a)
        for v in f:
            Q[v] += np.outer(q, q) * l
    stamp = np.zeros(len(co), int)
    alive = len(F)

    def best(v):
        nb = set(x for i in vf[v] for x in F[i]) - {v}
        r = (1e9, -1)
        for u in nb:
            h = np.append(co[u], 1)
            e = h @ (Q[v] + Q[u]) @ h + 2e-7 * np.sum((co[u] - co[v]) ** 2)
            if e < r[0] and ok(v, u, nb):
                r = (e, u)
        return r

    def ok(v, u, nb):
        if len(nb & (set(x for i in vf[u] for x in F[i]) - {u})) != 2:
            return False
        for i in vf[v]:
            f = F[i]
            if u in f:
                continue
            a, b, c = co[f]
            n0 = np.cross(b - a, c - a)
            a, b, c = co[[u if x == v else x for x in f]]
            n1 = np.cross(b - a, c - a)
            if n0 @ n1 < .25 * np.linalg.norm(n0) * np.linalg.norm(n1) or n1 @ n1 < 1e-14:
                return False
        return True
    heap = []
    for v in np.nonzero(~lock)[0]:
        if vf[v]:
            e, u = best(v)
            if u >= 0:
                heapq.heappush(heap, (e, int(v), u, 0))
    while heap and alive > target:
        e, v, u, s = heapq.heappop(heap)
        if s != stamp[v] or not vf[v]:
            continue
        nb = set(x for i in vf[v] for x in F[i]) - {v}
        if u not in nb or not ok(v, u, nb):
            stamp[v] += 1
            e, u = best(v)
            if u >= 0:
                heapq.heappush(heap, (e, v, u, int(stamp[v])))
            continue
        for i in list(vf[v]):
            f = F[i]
            if u in f:
                for x in f:
                    vf[x].discard(i)
                F[i] = None
                alive -= 1
            else:
                F[i] = [u if x == v else x for x in f]
                vf[v].discard(i)
                vf[u].add(i)
        Q[u] += Q[v]
        for w in nb:
            if not lock[w] and vf[w]:
                stamp[w] += 1
                e, k = best(w)
                if k >= 0:
                    heapq.heappush(heap, (e, int(w), k, int(stamp[w])))
    return np.array([f for f in F if f is not None])


class Quad:
    """A patch of the atlas shared by many faces: metres in the patch -> uv."""

    def __init__(self, part, w, h):
        uv = np.zeros((4, 2))
        for l, v in enumerate(part.lv):
            uv[v] = part.uv[l]
        k = np.argsort(part.extra["qid"])  # corner order 0..3 = (0,0) (w,0) (w,h) (0,h)
        a, b, _, d = uv[k]
        self.o, self.u, self.v, self.w, self.h = a, (b - a) / w, (d - a) / h, w, h

    def __call__(self, x, y):
        return self.o + np.asarray(x)[..., None] * self.u + np.asarray(y)[..., None] * self.v


def quad(name, size, at):
    w, h = size
    co = np.array([[0, 0, 0], [w, 0, 0], [w, 0, h], [0, 0, h]], float) + at
    return Part(name, co, [3, 3], [0, 1, 2, 0, 2, 3], None, np.zeros((4, 1)), extra={"qid": np.arange(4.0)})


def worth(p):
    """Texture density per face: less where nobody looks."""
    t = p.lv.reshape(-1, 3)
    c = p.co[t].mean(1)
    n = norm(np.cross(p.co[t[:, 1]] - p.co[t[:, 0]], p.co[t[:, 2]] - p.co[t[:, 0]]))
    w = np.ones(len(t))
    if p.name == "hat":
        from earl_sculpt import hat_frame
        R, o = hat_frame()
        q, m = (c - o) @ R, n @ R
        r = np.hypot(q[:, 0] / .104, q[:, 1] / .1265)
        w = np.where(m[:, 2] > .25, .78, 1.0)
        w[(r < 1.03) & ((np.sum(q[:, :2] * m[:, :2], 1) < 0) | (m[:, 2] < -.5)) & (q[:, 2] > -.02)] = .42
    if p.name.startswith("foot"):
        w[n[:, 2] < -.8] = .7
    return w * np.where(p.extra["cap"][t].mean(1) > .5, .6, 1.0)


def fit(L, total, k, h0):
    """Start of a piece of length L in a strip that repeats after `total`."""
    a = k % total
    return a if a + L <= total else h0 * (total - min(L, total))


def solid(p, th, whole, seed, raw, edge, tree, inner_share=.27):
    """Broken rim and inside face for an open piece. Returns (rim Part, inner Part)."""
    rng = np.random.default_rng(seed)
    t = p.lv.reshape(-1, 3)
    n = len(p.co)
    N = pn(p)
    B = border(t, n)
    on = np.zeros(n, bool)
    on[B] = True
    sm = smoother(t, n, ~on)
    Ns = norm(sm(N, 6))
    clean = p.extra["clean"] > .6
    # outward along the surface
    out = np.zeros((n, 3))
    e = norm(p.co[B[:, 1]] - p.co[B[:, 0]])
    o = np.cross(e, N[B[:, 0]] + N[B[:, 1]])
    np.add.at(out, B[:, 0], norm(o))
    np.add.at(out, B[:, 1], norm(o))
    out = norm(out)
    q = nz.fbm(p.co, 60, 2, .6, seed)
    wall = th * (1 + .22 * nz.fbm(p.co, 24, 2, .5, seed + 3))
    shift = np.where(clean, 0, .0017 * q - .0006)
    inn = p.co - Ns * wall[:, None]
    inn[on] = (p.co - N * wall[:, None] + out * shift[:, None])[on]
    # inside face: smooth, never through the outside
    pos, hi = tree
    for k in (14, 6, 4):
        inn = sm(inn, k)
        d, i = pos.query(inn, k=1)
        s = np.sum((inn - hi[0][i]) * hi[1][i], 1)
        push = np.maximum(s + .62 * th, 0) * ~on
        inn = inn - hi[1][i] * push[:, None]
    # rim, loop by loop
    nxt = {}
    for a, b in B:
        nxt.setdefault(int(a), []).append(int(b))
    third = {}
    for f in t:
        for a, b, c in ((f[0], f[1], f[2]), (f[1], f[2], f[0]), (f[2], f[0], f[1])):
            third[(int(a), int(b))] = int(c)
    luv = {}
    for f, u in zip(t, p.uv.reshape(-1, 3, 2)):
        for j in range(3):
            luv[(int(f[j]), int(f[(j + 1) % 3]))] = (u[j], u[(j + 1) % 3], u[(j + 2) % 3])
    co, tri, uv = [], [], []
    off = 0
    while nxt:
        a0 = next(iter(nxt))
        s, a = rng.uniform(0, 1.2), a0
        while a in nxt:
            b = nxt[a].pop()
            if not nxt[a]:
                del nxt[a]
            L = float(np.linalg.norm(p.co[b] - p.co[a]))
            cl = clean[a] and clean[b]
            if cl:
                lip = lambda v, x, y: p.co[v] + out[v] * (x * th) - N[v] * (y * th)
                P = [p.co[b], p.co[a], lip(a, .30, .42), lip(b, .30, .42), inn[a], inn[b]]
                f = [(0, 1, 2), (0, 2, 3), (3, 2, 4), (3, 4, 5)]
                ua, ub, uc = luv[(a, b)]
                c = third[(a, b)]
                e_ = (p.co[b] - p.co[a]) / max(L, 1e-9)
                w = p.co[c] - p.co[a]
                h = np.linalg.norm(w - w @ e_ * e_)
                foot = ua + (ub - ua) * (w @ e_ / max(L, 1e-9))
                du = (uc - foot) / max(h, 1e-6)
                g = min(1.0, .8 * h / (1.6 * th))
                U = [ub, ua, ua + du * .55 * th * g, ub + du * .55 * th * g, ua + du * 1.3 * th * g, ub + du * 1.3 * th * g]
            else:
                P = [p.co[b], p.co[a], inn[a], inn[b]]
                f = [(0, 1, 2), (0, 2, 3)]
                u0 = fit(L, EDGE[0], s, rng.random())
                U = [edge(u0 + L, .0), edge(u0, .0), edge(u0, EDGE[1]), edge(u0 + L, EDGE[1])]
            co += P
            for x in f:
                tri.append([off + k for k in x])
                uv += [U[k] for k in x]
            off += len(P)
            s += L
            a = b
    rim = Part("rim", np.array(co), np.full(len(tri), 3), np.array(tri).ravel(), np.array(uv), np.zeros((len(co), 1)))
    rim = weld(rim)
    # the inside
    r = t[:, ::-1]
    if whole:
        r = collapse(inn, r, on, int(inner_share * len(r)))
    else:
        d = cKDTree(p.co[on]).query(p.co)[0]
        r = r[(d[r] < .034).all(1) | on[r].any(1)]
    fn = norm(np.cross(inn[r[:, 1]] - inn[r[:, 0]], inn[r[:, 2]] - inn[r[:, 0]]))
    ax = np.argmax(np.abs(fn) * [1, 1, .55], 1)
    ch = ax * 2 + (np.take_along_axis(fn, ax[:, None], 1)[:, 0] > 0)
    U = np.zeros((len(r), 3, 2))
    for c in np.unique(ch):
        m = ch == c
        k = [x for x in range(3) if x != c // 2]
        X = inn[r[m]][..., k]
        lo, hi_ = X.reshape(-1, 2).min(0), X.reshape(-1, 2).max(0)
        g = min(1.0, .405 / (hi_ - lo).max())
        fr = np.array(RAW) - .008 - (hi_ - lo) * g
        o_ = .004 + rng.random(2) * np.maximum(fr, 0)
        X = (X - lo) * g + o_
        U[m] = raw(X[..., 0], X[..., 1])
    used, inv = np.unique(r, return_inverse=True)
    inner = Part("inner", inn[used], np.full(len(r), 3), inv.ravel(), U.reshape(-1, 2), np.zeros((len(used), 1)))
    return rim, weld(inner)


def weld(p, eps=1e-6):
    _, first, inv = np.unique(np.round(p.co / eps).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    q = Part(p.name, p.co[first], p.lt, inv[p.lv], p.uv, p.W[first], p.mat, None, {k: v[first] for k, v in p.extra.items()})
    f = q.lv.reshape(-1, 3)
    a = np.linalg.norm(np.cross(q.co[f[:, 1]] - q.co[f[:, 0]], q.co[f[:, 2]] - q.co[f[:, 0]]), axis=1)
    one_ = np.zeros(len(f), bool)
    one_[np.unique(np.sort(f, 1), axis=0, return_index=True)[1]] = True
    return q.keep_faces((f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]) & (a > 1e-11) & one_)


def assemble(parts):
    """[(Part, piece index, kind)] -> joined Part with face arrays pid, kind."""
    j = lowpoly.join([p for p, _, _ in parts])
    pid = np.concatenate([np.full(len(p.lt), i) for p, i, _ in parts])
    kd = np.concatenate([np.full(len(p.lt), k) for p, _, k in parts])
    j.pid, j.kind = pid, kd
    return j


def reduce_piece(p, n):
    p.extra.setdefault("clean", np.zeros(len(p.co)))
    p.extra.setdefault("cap", np.zeros(len(p.co)))
    p = lowpoly.neat(p)
    c = comp_ids(p)[p.lv[p.ls]]
    k = np.bincount(c)
    p = p.keep_faces(k[c] > .04 * k.max())
    imp = np.full(len(p.co), .25)
    t = p.lv[p.tris()]
    B = border(t, len(p.co))
    if len(B):
        d = cKDTree(p.co[np.unique(B)]).query(p.co)[0]
        imp += .30 * (d < .004)
    if n in ("face", "chin"):
        imp += .25 * ((p.co[:, 1] > .075) & (np.abs(p.co[:, 0]) < .075) & (p.co[:, 2] < 1.58))
    q = lowpoly.decimate(p, TRIS[kind(n)], None, np.clip(imp, 0, 1))
    q.name = n
    q.W = np.zeros((len(q.co), 1))
    q.chart = charts.charts(q, LIMIT.get(kind(n), 66), .0009)
    print("%-12s %5d tris, border %3d, charts %d" % (n, q.ntris(), len(border(q.lv.reshape(-1, 3), len(q.co))), q.chart.max() + 1), flush=True)
    return q


# ---------------------------------------------------------------- shell
def shell():
    t0 = time.time()
    D = pickle.load(open(WORK / "earl_pieces.pkl", "rb"))["pieces"]
    names = list(PIECES)
    f = WORK / "earl_low_parts.pkl"
    if "keep" in sys.argv and f.exists():
        low = pickle.load(open(f, "rb"))
    else:
        low = [reduce_piece(D[n], n) for n in names]
        pickle.dump(low, open(f, "wb"), protocol=4)
    for i, (n, s) in enumerate((("raw", RAW), ("edge", EDGE))):
        low.append(quad(n, s, np.array([5.0 + 2 * i, 0, 0])))
    keys = set().union(*[p.extra.keys() for p in low])
    for p in low[:-2]:
        p.face_scale = worth(p)
    for p in low:
        for k in keys:
            p.extra.setdefault(k, np.zeros(len(p.co)))
    A = lowpoly.unwrap(low, {p.name: SCALE.get(kind(p.name), 1.0) for p in low}, SIZE, 6, ("raw", "edge"), tight=True)
    print("atlas: %d islands, %.1fs" % (A.nisl, time.time() - t0), flush=True)
    sub = [A.keep_faces(A.pid == i) for i in range(len(low))]
    raw, edge = Quad(sub[-2], *RAW), Quad(sub[-1], *EDGE)
    parts = [(p, i, OUTER if i < len(names) else PATCH) for i, p in enumerate(sub)]
    px = lambda q: np.linalg.norm(q.u) * SIZE
    print("patch density: raw %.0f, edge %.0f px/m" % (px(raw), px(edge)))
    nr = ni = 0
    for i, n in enumerate(names):
        _, _, th, whole = PIECES[n]
        if not th:
            continue
        h = D[n]
        rim, inner = solid(sub[i], th, whole, 11 + i, raw, edge, (cKDTree(h.co), (h.co, sdf.normals(h))))
        nr, ni = nr + len(rim.lt), ni + len(inner.lt)
        parts += [(rim, i, RIM), (inner, i, INNER)]
    F = assemble(parts)
    m = F.kind != PATCH
    print("shell: %d tris (outer %d, rims %d, inside %d)" % (m.sum(), (F.kind == OUTER).sum(), nr, ni))
    no, ta = lowpoly.shading(F, 56)
    out = F.keep_faces(F.kind == OUTER)
    rest = F.keep_faces((F.kind == RIM) | (F.kind == INNER))
    ao = lowpoly.bake_ao(out, 1024, 32, .30, 8, [rest])
    a3 = lambda p: .5 * np.linalg.norm(np.cross(p.co[p.lv[1::3]] - p.co[p.lv[0::3]], p.co[p.lv[2::3]] - p.co[p.lv[0::3]]), axis=1).sum()
    print("outer area %.2f m2" % a3(out))
    pickle.dump(dict(F=F, no=no, ta=ta, ao=ao, names=names + ["raw", "edge"], size=SIZE), open(WORK / "earl_low_shell.pkl", "wb"), protocol=4)
    print("shell done in %.1fs" % (time.time() - t0), flush=True)


# ---------------------------------------------------------------- guts
GTRIS = {"flesh": 5230, "knees": 460, "head": 1800, "jaw": 380, "joints": 340, "teeth_up": 170, "teeth_low": 160, "wool": 1150}
GSCALE = {"flesh": 1.0, "knees": 1.1, "head": 1.45, "jaw": 1.35, "joints": .8, "teeth_up": 1.5, "teeth_low": 1.5, "wool": .75, "eyes": 1.7, "rod": .9}


def one(names, b, n):
    W = np.zeros((n, len(names)))
    W[:, names.index(b)] = 1
    return W


def rods(steel, quad_):
    """All rods, unrolled into one shared strip of rust."""
    rng = np.random.default_rng(3)
    co, tri, uv, W, off = [], [], [], [], 0
    for c, f, b in steel:
        sides = int(f[0][2]) - 1
        k = len(c) // sides
        R = c.reshape(k, sides, 3)
        cen = R.mean(1)
        closed = len(f) == 2 * sides * k and k > 2
        seg = np.linalg.norm(np.roll(cen, -1, 0) - cen, axis=1)
        s = rng.uniform(0, ROD[0])
        U = []
        for i in range(k if closed else k - 1):
            u0 = fit(seg[i], ROD[0], s, rng.random())
            s = u0 + seg[i]
            for j in range(sides):
                v0, v1 = ROD[1] * j / sides, ROD[1] * (j + 1) / sides
                a, b_, c_, d = (u0, v0), (u0, v1), (u0 + seg[i], v0), (u0 + seg[i], v1)
                U += [a, b_, d, a, d, c_]
        r = np.linalg.norm(R[0] - cen[0], axis=1).mean()
        for _ in range((len(f) * 3 - len(U)) // 3):
            x = rng.uniform(.02, ROD[0] - .06)
            U += [(x, .01), (x + r, .01), (x, .01 + r)]
        U = np.array(U)
        co.append(c); tri.append(f + off); uv.append(quad_(U[:, 0], U[:, 1])); W.append(one(ALL, b, len(c)))
        off += len(c)
    tri = np.concatenate(tri)
    return Part("rods", np.concatenate(co), np.full(len(tri), 3), tri.ravel(), np.concatenate(uv), np.concatenate(W))


def guts():
    t0 = time.time()
    G = pickle.load(open(WORK / "earl_guts.pkl", "rb"))
    D = pickle.load(open(WORK / "earl_pieces.pkl", "rb"))["pieces"]
    P, N, plate, own = [], [], [], []
    for n, p in D.items():
        k = p.extra.get("cap", np.zeros(len(p.co))) < .5
        P.append(p.co[k][::2]); N.append(sdf.normals(p)[k][::2])
        plate.append(np.full(len(P[-1]), PIECES[n][0].startswith("plate")))
        own.append(np.full(len(P[-1]), 0 if PIECES[n][2] else 1 if kind(n) in FING else 2))  # hollow, finger, something solid beside him
    P, N, plate, own = map(np.concatenate, (P, N, plate, own))
    all_, pl = cKDTree(P), cKDTree(P[plate])
    wall = {k: (cKDTree(P[own == k]), P[own == k], N[own == k]) for k in (0, 1)}

    def inside(p, margin, which=0):
        """Keeps clear of the walls."""
        T, Q, M = wall[which]
        for _ in range(3):
            d, i = T.query(p.co, k=6, workers=-1)
            v = p.co[:, None] - Q[i]
            s = np.sum(v * M[i], -1)
            fits = (s < .0) | (np.abs(s) > .55 * d)  # beyond a rim nothing holds it back
            s = np.where(fits & (d < .035), s, -9).max(1)
            g = norm(M[i].mean(1))
            p.co = p.co - g * np.minimum(np.maximum(s + margin, 0), .03)[:, None]
        return p
    parts = []
    for n, p in G["parts"].items():
        p = p.copy()
        if n == "flesh":  # never seen deep inside what stays on
            d1, d2 = all_.query(p.co, workers=-1)[0], pl.query(p.co, workers=-1)[0]
            seen = d2 < np.maximum(d1 + .045, .06)
            p = p.keep_faces(np.logical_or.reduceat(seen[p.lv], p.ls))
            c = comp_ids(p)[p.lv[p.ls]]
            cnt = np.bincount(c)
            p = p.keep_faces(cnt[c] > 400)
        if n in ("flesh", "wool", "joints", "head", "knees"):
            p = inside(p, {"flesh": .0112, "knees": .0105, "wool": .0092, "joints": .0020, "head": .0088}[n], int(n == "joints"))
        q = lowpoly.decimate(lowpoly.neat(p), GTRIS[n], None)
        if n in ("flesh", "wool"):
            q = inside(q, .0092)
        q.name = n
        parts.append(q)
        print("%-10s %5d tris  %.1fs" % (n, q.ntris(), time.time() - t0), flush=True)
    for x, (c, r) in G["eyes"].items():
        e = eyeball(c, r, "Head", 16)
        e = lowpoly.decimate(e, 9999, None)
        e.name = "eye_" + x
        parts.append(e)
    names = [p.name for p in parts] + ["rod"]
    for p in parts:
        p.extra = {k: v for k, v in p.extra.items() if k in ("eth", "arm")}
        for k in ("eth", "arm"):
            p.extra.setdefault(k, np.zeros(len(p.co)))
        p.extra["qid"] = np.zeros(len(p.co))
        p.W = np.zeros((len(p.co), 1))
        p.chart = charts.charts(p, 72, .0006)
        print("%-10s charts %d" % (p.name, p.chart.max() + 1), flush=True)
    s = quad("rod", ROD, np.array([5.0, 0, 0]))
    s.extra["eth"], s.extra["arm"] = np.zeros(4), np.zeros(4)
    parts.append(s)
    A = lowpoly.unwrap(parts, {n: GSCALE["eyes" if n.startswith("eye") else n] for n in names}, SIZE, 6, ("rod",), tight=True)
    print("atlas: %d islands, %.1fs" % (A.nisl, time.time() - t0), flush=True)
    sub = [A.keep_faces(A.pid == i) for i in range(len(parts))]
    for p in sub:
        n = p.name = names[p_index(sub, p)]
        m = len(p.co)
        if n == "flesh":
            p.W = EG.soft_weights(p.co, arm=p.extra["arm"])
        elif n == "wool":
            p.W = lumps(p)
        elif n == "joints":
            p.W = knuckles(p.co)
        elif n == "knees":
            p.W = np.where(p.co[:, :1] < 0, one(ALL, "thigh_l", m), one(ALL, "thigh_r", m))
        elif n in ("jaw", "teeth_low"):
            p.W = one(ALL, "jaw", m)
        elif n == "rod":
            p.W = one(ALL, "hips", m)
        else:
            p.W = one(ALL, "head", m)
    r = rods(G["steel"], Quad(sub[-1], *ROD))
    F = assemble([(p, i, OUTER if i < len(sub) - 1 else PATCH) for i, p in enumerate(sub)] + [(r, len(sub) - 1, RIM)])
    print("guts: %d tris, rods %d" % ((F.kind != PATCH).sum(), len(r.lt)))
    no, ta = lowpoly.shading(F, 70)
    out = F.keep_faces(F.kind == OUTER)
    ao = lowpoly.bake_ao(out, 1024, 32, .22, 8, [F.keep_faces(F.kind == RIM)])
    pickle.dump(dict(F=F, no=no, ta=ta, ao=ao, names=names, size=SIZE, eyes=G["eyes"]), open(WORK / "earl_low_guts.pkl", "wb"), protocol=4)
    print("guts done in %.1fs" % (time.time() - t0), flush=True)


def p_index(l, p):
    return next(i for i, q in enumerate(l) if q is p)


def lumps(p):
    """Every tuft of wool hangs on one bone."""
    c = comp_ids(p)
    arm = np.zeros(len(p.co))
    for k in np.unique(c):  # the two tufts on the forearms
        m = c == k
        for s, _, _x in SIDES:
            a, b = SP[s + "LowerArm"], SP[s + "Hand"]
            u = np.clip((p.co[m].mean(0) - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            if np.linalg.norm(p.co[m].mean(0) - a - u * (b - a)) < .05:
                arm[m] = 1
    W = EG.soft_weights(p.co, arm=arm)
    out = np.zeros_like(W)
    for k in np.unique(c):
        m = c == k
        out[m, np.argmax(W[m].sum(0))] = 1
    return out


def knuckles(co):
    B, C = [], []
    for s, _, x in SIDES:
        for n, b in (("ThumbMetacarpal", "thumb"), ("ThumbDistal", "thumb_2"), ("IndexProximal", "index"), ("IndexIntermediate", "index_2"), ("MiddleProximal", "fingers"), ("RingProximal", "fingers"),
                     ("LittleProximal", "fingers"), ("MiddleIntermediate", "fingers_2"), ("RingIntermediate", "fingers_2"), ("LittleIntermediate", "fingers_2")):
            C.append(SP[s + n] + (SR[s + n][:, 1] * .022 if n == "ThumbMetacarpal" else 0))
            B.append(b + "_" + x)
    i = cKDTree(np.array(C)).query(co)[1]
    W = np.zeros((len(co), len(ALL)))
    for k in range(len(co)):
        W[k, ALL.index(B[i[k]])] = 1
    return W


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    mh.clear()
    if not a or "shell" in a:
        shell()
    mh.clear()
    if not a or "guts" in a:
        guts()
