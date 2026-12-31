"""The same people as seen from the table: one mesh, one material, at most 6000 triangles, made from the finished ones.
Blender: bash run_blender.sh far_geo.py ron [...]   then the picture: python far_paint.py ron [...]"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import atlas, charts, crowd, face, glb, hair as hr, hero, lowpoly, mh, sdf, skel  # noqa
from lib.crowd import bw, comp_ids, select
from lib.part import Part
import bpy
from scipy.spatial import cKDTree

B, HI = skel.HERO_NAMES, skel.HERO_IDX
MORPHS = sorted(hero.MORPHS)
FINGERS = ["%s%s*" % (s, k) for s in ("Left", "Right") for k in ("Thumb", "Index", "Middle", "Ring", "Little")]
# triangles: head and neck, both arms or hands, hair, then the clothes from the inside out. 0: only in the picture.
PLAN = {
    "ron": dict(head=1050, hands=800, hair=950, cloth=dict(trousers=800, shirt=850, cuffs=110, vest=620, collar=110, boots=400, cap=230)),
    "denise": dict(head=1200, hands=1000, hair=850, cloth=dict(trousers=850, tunic=1450, shoes=360, lanyard=110, badge=12, fob=0)),
    "father_mike": dict(head=1150, hands=700, hair=950, cloth=dict(trousers=800, shirt=320, collar=130, jacket=1400, shoes=360, cross=0)),
    "kev": dict(head=1250, hands=720, hair=420, cloth=dict(trousers=850, hoodie=1900, shoes=360, beanie=380)),
    "svetlana": dict(head=1150, hands=700, hair=1050, cloth=dict(trousers=820, blouse=330, jacket=1420, shoes=400)),
    "terry": dict(head=1250, hands=720, hair=950, cloth=dict(trousers=850, shirt=240, jacket=1450, shoes=360, chain=0)),
    "marcus": dict(head=1500, hands=760, hair=0, cloth=dict(trousers=900, jacket=1750, band=140, shoes=440)),
    "pat": dict(head=1050, hands=700, hair=1150, cloth=dict(trousers=780, blouse=110, blousecollar=260, cardigan=1350, shoes=310, glasses=220, pearls=0)),
    "dale": dict(head=1350, hands=700, hair=700, cloth=dict(trousers=720, shirt=1100, apron=520, straps=130, shoes=360, glasses=220)),
}
SCALE = dict(head=2.0, hands=1.25, hair=1.15, eyes=2.0, teeth=0.9, glasses=1.2, cap=1.3, beanie=1.1, badge=1.6, lanyard=1.1, collar=1.1, blousecollar=1.1, shoes=0.8, boots=0.8, trousers=0.8)


def in_tile(uv, name):
    x, y, w, h = hr.TILE[name]
    u, v = uv[:, 0] * hr.SIZE, (1 - uv[:, 1]) * hr.SIZE
    return (u >= x) & (u < x + w) & (v >= y) & (v < y + h)


def strands(cid, H, step=0.0014):
    """Points on everything opaque in the hair, without brows, lashes and fuzz (those stay a picture on the skin). Points and weights."""
    al = atlas.image(OUT_HUMANS / (cid + "_hair_diff.png"), False)[..., 3]
    A, B_, C = (H["co"][H["tri"][:, k]] for k in range(3))
    n = np.ceil(np.maximum(np.linalg.norm(B_ - A, axis=1), np.linalg.norm(C - A, axis=1)) / step).astype(int).clip(1, 60)
    Q, U, T = [], [], []
    for k in np.unique(n):
        t = np.nonzero(n == k)[0]
        i, j = np.meshgrid(np.arange(k), np.arange(k), indexing="ij")
        m = i + j < k
        u, v = (i[m] + 0.33) / k, (j[m] + 0.33) / k
        w = np.stack([1 - u - v, u, v], -1)
        Q.append(np.einsum("sk,tkc->tsc", w, np.stack([A[t], B_[t], C[t]], 1)).reshape(-1, 3))
        U.append(np.einsum("sk,tkc->tsc", w, H["uv"][H["tri"][t]]).reshape(-1, 2))
        T.append(np.repeat(t, len(w)))
    Q, U, T = np.concatenate(Q), np.concatenate(U), np.concatenate(T)
    s = al.shape[0]
    ok = al[np.clip(((1 - U[:, 1]) * s).astype(int), 0, s - 1), np.clip((U[:, 0] * s).astype(int), 0, s - 1)] >= 0.4
    for t in ("lash", "brow0", "brow1", "brow2", "wisp", "fuzz"):
        ok &= ~in_tile(U, t)
    v = H["tri"][T[ok], 0]
    return Q[ok], H["W"][v], np.concatenate([H["morphs"][k][v] for k in MORPHS], 1)


def visible(Q, cover, c):
    """Without what is under a hat."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if cover is None:
        return np.ones(len(Q), bool)
    t = BVHTree.FromPolygons(cover.co.tolist(), cover.lv[cover.tris()].tolist())
    d = norm(Q - c)
    return np.array([t.ray_cast(Vector(q - e * 0.002), Vector(e), 0.09)[0] is None for q, e in zip(Q, d)])


def hair_shell(cid, d, H, head, hat, tris, r=0.0026, h=0.0030):
    """Hair as one body: everything within a couple of millimetres of a strand, hollows between the strands and the scalp filled."""
    Q, W, D = strands(cid, H)
    c = 0.5 * (d["J"]["LeftEye"] + d["J"]["RightEye"]) - [0, 0.08, 0]
    _, k = np.unique(np.round(Q / 0.0012).astype(int), axis=0, return_index=True)
    Q, W, D = Q[k], W[k], D[k]
    if hat is not None:
        v = visible(Q, hat, c)
        Q, W, D = Q[v], W[v], D[v]
    tree = cKDTree(Q)
    near = tree.query_ball_point(Q, 0.007, return_length=True, workers=-1)
    few = near < 0.22 * np.median(near)  # single strands
    print("  hair: %d points, %d of them alone" % (len(Q), few.sum()))
    Q, W, D = Q[~few], W[~few], D[~few]
    tree = cKDTree(Q)
    lo, hi = Q.min(0) - 0.022, Q.max(0) + 0.022
    G = sdf.from_mesh(head, h, lo=lo, hi=hi, band=0.030)
    n = G.v.shape
    P = np.stack(np.meshgrid(*[G.org[a] + h * np.arange(n[a]) for a in range(3)], indexing="ij"), -1).reshape(-1, 3)
    dq = tree.query(P, workers=-1, distance_upper_bound=0.05)[0]
    dq = np.minimum(dq, 0.05).reshape(n) - r
    ds = G.v + 0.0006
    from scipy.ndimage import gaussian_filter
    f = sdf.smin(dq, ds, 0.011)
    F = sdf.Grid(gaussian_filter(f, 0.0022 / h), G.org, h)
    p = sdf.mesh(F, F.lo, F.hi, h, coarse=2, project=2, name="hair")
    ce = p.fcenters()
    s = G.sample(ce)
    q = tree.query(ce, workers=-1)[0]
    p = p.keep_faces((s > 0.0004) & (q < 0.0062))
    cc = comp_ids(p)[p.lv[p.ls]]
    cnt = np.bincount(cc)
    p = p.keep_faces(cnt[cc] > 60)
    dist, i = tree.query(p.co, 6, workers=-1)
    w = 1 / (dist + 1e-4)
    w = w / w.sum(1, keepdims=True)
    p.W = np.einsum("nk,nkb->nb", w, W[i])
    D = np.einsum("nk,nkb->nb", w, D[i])
    ex = {"m%s_%s" % ("xyz"[a], k): D[:, 3 * j + a] for j, k in enumerate(MORPHS) for a in range(3)}
    t = Part("hair", p.co, np.full(2 * len(p.lt), 3), p.lv.reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]].ravel(), None, p.W, extra=ex)
    print("  hair body: %d triangles" % t.ntris())
    lw = lowpoly.decimate(lowpoly.neat(t), tris, B)
    lw.name = "hair"
    return lw, F


def open_beard(p, M):
    """A full beard is one body: it is cut between the moustache and the rest, so that he can shout."""
    if p is None:
        return p
    jaw = p.W[:, HI["Jaw"]]
    f = p.lv.reshape(-1, 3)
    c = p.co[f].mean(1)
    near = (np.abs(c[:, 0]) < M["half"] + 0.012) & (np.abs(c[:, 2] - M["mouth"][2]) < 0.030) & (c[:, 1] > M["mouth"][1] - 0.030)
    low = jaw[f].mean(1) > 0.5
    a, b = np.zeros(len(p.co), bool), np.zeros(len(p.co), bool)
    a[f[near & ~low]] = True
    b[f[near & low]] = True
    v = np.nonzero(a & b)[0]
    if not len(v) or not (near & low).any() or not (near & ~low).any():
        return p
    new = np.arange(len(p.co))
    new[v] = len(p.co) + np.arange(len(v))
    f = np.where((low)[:, None], new[f], f)
    W = np.concatenate([p.W, p.W[v]])
    for k, on in ((v, "Head"), (new[v], "Jaw")):
        W[k] = 0
        W[k, HI[on]] = 1
    q = Part(p.name, np.concatenate([p.co, p.co[v]]), p.lt, f.ravel(), p.uv, W, extra={k: np.concatenate([x, x[v]]) for k, x in p.extra.items()})
    print("  beard: opens along %d points" % len(v))
    return q


def eyeballs(d):
    """What shows of them: two shallow caps."""
    out = []
    A = d["groups"]["eyes"]["atlas"]
    for s, sg in (("Left", -1), ("Right", 1)):
        c = d["J"][s + "Eye"]
        r = np.median(np.linalg.norm(A.co[A.co[:, 0] * sg > 0] - c, axis=1))
        co, f, n = [c + [0, r * 1.02, 0]], [], 8
        for a in (30, 64):
            a = np.radians(a)
            co += [c + r * np.array([np.sin(a) * np.cos(p), np.cos(a), np.sin(a) * np.sin(p)]) for p in 2 * np.pi * np.arange(n) / n]
        for i in range(n):
            j = (i + 1) % n
            f += [(0, 1 + j, 1 + i), (1 + i, 1 + j, 1 + n + j), (1 + i, 1 + n + j, 1 + n + i)]
        W = np.zeros((len(co), len(B)))
        W[:, HI[s + "Eye"]] = 1
        out.append(Part("eyes", np.array(co), np.full(len(f), 3), np.array(f).ravel(), None, W))
    return out


def tooth_rows(d):
    """Two plain arches."""
    A = d["groups"]["teeth"]["atlas"]
    pid = np.zeros(len(A.co), int)
    pid[A.lv] = np.repeat(A.pid, A.lt)
    out = []
    for jaw in (False, True):
        k = (pid == d["groups"]["teeth"]["names"].index("teeth")) & ((A.W[:, HI["Jaw"]] > 0.5) == jaw)
        Q = A.co[k]
        if len(Q) < 20:
            continue
        w = np.abs(Q[:, 0]).max() * 0.86
        x = np.linspace(-w, w, 7)
        co = []
        for v in x:
            m = np.abs(Q[:, 0] - v) < w / 5
            q = Q[m][Q[m][:, 1] > Q[m][:, 1].max() - 0.006]
            z = np.percentile(q[:, 2], (4, 96)) if len(q) > 3 else (q[:, 2].min(), q[:, 2].max())
            co += [(v, q[:, 1].max() - 0.0035, z[0]), (v, q[:, 1].max() - 0.0035, z[1])]
        f = []
        for i in range(len(x) - 1):
            a, b, c, e = 2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1
            f += [(b, a, e), (b, e, c)]
        W = np.zeros((len(co), len(B)))
        W[:, HI["Jaw" if jaw else "Head"]] = 1
        out.append(Part("teeth", np.array(co, float), np.full(len(f), 3), np.array(f).ravel(), None, W))
    return out


def geo(cid):
    plan = PLAN[cid]
    d = hero.load(cid)
    J = d["J"]
    S, C = d["groups"]["skin"]["atlas"], d["groups"]["cloth"]["atlas"]
    cn = d["groups"]["cloth"]["names"]
    M = face.marks(d["body"], J)
    piece = {n: C.keep_faces(C.pid == i) for i, n in enumerate(cn)}
    for n, p in piece.items():
        p.name = n
    low = []
    # skin: the head with the neck, the arms
    c = comp_ids(S)
    hw = bw(S, "Head", "Jaw", "Neck")
    big = np.bincount(c, hw).argmax()
    head = select(S, vmask=c == big)
    H = hero.finished(cid)["hair"][0]
    hat = piece.get("cap") or piece.get("beanie")
    shell = None
    if plan["hair"]:
        whole = d["body"].copy()
        whole = select(whole, vmask=(bw(whole, "Head", "Jaw", "Neck", "UpperChest") > 0.5) & (whole.extra.get("inner", np.zeros(len(whole.co))) < 0.5))
        t = whole.tris()
        whole = Part("whole", whole.co, np.full(len(t), 3), whole.lv[t].ravel(), None, whole.W)
        shell, F = hair_shell(cid, d, H, whole, hat, plan["hair"])
        shell = open_beard(shell, M)
        deep = (F(head.co) < -0.0045) & (np.linalg.norm((head.co - M["mouth"] + [0, 0.02, 0]) * [0.8, 0.6, 1], axis=1) > 0.040)
        head = head.keep_faces(~np.logical_and.reduceat(deep[head.lv], head.ls))
    else:  # very short: the scalp swells a little
        fz = np.zeros(len(H["co"]), bool)
        fz[H["tri"][in_tile(H["uv"][H["tri"]].mean(1), "fuzz")].ravel()] = True
        dist, i = cKDTree(H["co"][fz]).query(head.co)
        k = smoothstep(0.012, 0.005, dist)
        head.co = head.co + head.vnormals() * (0.0022 * k)[:, None]
    P = head.co
    im = np.full(len(P), 0.30)
    front = (bw(head, "Head", "Jaw") > 0.5) & (P[:, 1] > M["ear_front"]) & (P[:, 2] < M["ez"] + 0.034)
    im[bw(head, "Head", "Jaw") > 0.5] = 0.45
    im[front] = 0.75
    for q, r in ((M["eye"]["L"], 0.024), (M["eye"]["R"], 0.024), (M["nose"], 0.026), (M["mouth"], 0.032)):
        im = np.maximum(im, smoothstep(r * 1.3, r * 0.8, np.linalg.norm((P - q) * [1, 0.6, 1.2], axis=1)))
    im[head.extra["g_ears"] > 0.5] = 0.50
    im[head.extra["inner"] > 0.5] = 0.0
    if not hat and not shell:
        im[(head.extra["g_scalp"] > 0.5) & ~front] = 0.35
    q = lowpoly.decimate(head, plan["head"], B, 0.93 * im)  # what is worth 1 would never give way
    q.name = "head"
    low.append(q)
    for sg in (-1, 1):
        a = select(S, vmask=(c != big) & (S.co[:, 0] * sg > 0) & (bw(S, "Left*", "Right*") > 0.3))
        im = np.where(bw(a, *FINGERS) > 0.5, 0.85, 0.55)
        q = lowpoly.decimate(a, plan["hands"] // 2, B, im)
        q.name = "hands"
        low.append(q)
    low += eyeballs(d) + tooth_rows(d)
    # clothes
    cl = {}
    for n, k in plan["cloth"].items():
        if k:
            cl[n] = lowpoly.decimate(piece[n], k, B) if piece[n].ntris() > k else piece[n]
            cl[n].name = n
    missing = [n for n in cn if n not in plan["cloth"]]
    assert not missing, missing
    low = settle(cid, low, cl, [S], piece) + ([shell] if shell is not None else [])
    for p in low:  # nothing but the shape changes goes on
        p.extra = {k: v for k, v in p.extra.items() if k[:3] in ("mx_", "my_", "mz_")}
        p.co = p.co.copy()
    merged, order = [], []
    for n in dict.fromkeys(p.name for p in low):
        g = [p for p in low if p.name == n]
        if len(g) > 1:
            j = lowpoly.join(g)
            j.name = n
            merged.append(j)
        else:
            merged.append(g[0])
        order.append(n)
    print("  " + " ".join("%s %d" % (p.name, p.ntris()) for p in merged), "=", sum(p.ntris() for p in merged))
    for p in merged:
        if p.name in ("hair", "glasses", "lanyard", "badge", "straps", "band"):
            p.chart = charts.charts(p, 78, .0016)
        elif p.name not in ("eyes", "teeth"):
            o = lowpoly._obj(p, None)
            isl = lowpoly._islands(o.data, o.data.uv_layers.active)
            bpy.data.objects.remove(o)
            p.chart = charts.crumbs(p, isl, dict(hands=.0005, head=.0010).get(p.name, .0025))
            p.flatten = "ANGLE_BASED" if p.name != "head" else "MINIMUM_STRETCH"
    print("  charts:", " ".join("%s %d" % (p.name, p.chart.max() + 1) for p in merged if getattr(p, "chart", None) is not None))
    A = lowpoly.unwrap(merged, SCALE, 1024, 4, smart=("eyes", "teeth"), angle=66, tight=True)
    no, ta = lowpoly.shading(A)
    mh.clear()
    assert A.ntris() <= 6000, A.ntris()
    pickle.dump(dict(atlas=A, no=no, ta=ta, names=order, J=J, T=d["T"]), open(WORK / ("far_%s.pkl" % cid), "wb"), protocol=4)
    print("%s_far: %d triangles, %d points, %d islands" % (cid, A.ntris(), len(A.co), A.nisl))


def above(q, p, n):
    """How far the points p lie outside of the piece q (metres, negative: inside), the way out there, and whether that says anything."""
    h = atlas.HighPart(q)
    i, b, _ = h.lookup(p, n, 10, 0.0)
    c = np.einsum("nkc,nk->nc", np.stack([h.A[i], h.B[i], h.C[i]], 1), b)
    m = h.normal(i, b)
    s = np.sum((p - c) * m, -1)
    side = np.linalg.norm(p - c - s[:, None] * m, axis=1)  # beside its edge there is no inside
    return s, m, (np.abs(s) < 0.03) & (side < 0.004)


def push(p, low, full, gap, most=0.007, stiff=False):
    """The simple piece p goes outside of the simple ones below it, but only as far as the finished one is (an ear under a hat, a
    turned-in hem stay where they are), and never more than a few millimetres."""
    first = p.co.copy()
    aim = np.full(len(first), gap)
    n = p.vnormals()
    for q in full:
        s, _, ok = above(q, first, n)
        aim = np.where(ok, np.minimum(aim, s), aim)
    for _ in range(3):
        n = p.vnormals()
        move, way = np.zeros(len(first)), n.copy()
        for q in low:
            s, m, ok = above(q, p.co, n)
            k = np.where(ok, aim - s, 0)
            better = k > move
            move[better] = k[better]
            fold = better & (np.sum(n * m, -1) < 0.45)
            way[fold] = m[fold]
        if move.max() < 1e-4:
            break
        if stiff:  # a card moves as a whole
            way[:] = norm(np.sum(way * move[:, None], 0))
            move[:] = move.max()
        d = p.co + way * move[:, None] - first
        far = np.linalg.norm(d, axis=1, keepdims=True)
        p.co = first + d * np.minimum(1, most / np.maximum(far, 1e-9))
    return p


def settle(cid, low, cl, skin0, piece):
    """Reduction moves surfaces by millimetres: every layer goes back outside of the one below it."""
    skin = [p for p in low if p.name in ("head", "hands")]
    pairs = {"ron": [("trousers", "shirt"), ("shirt", "vest"), ("shirt", "cuffs"), ("shirt", "collar"), ("boots", "trousers")],
             "denise": [("trousers", "tunic"), ("shoes", "trousers"), ("tunic", "lanyard"), ("tunic", "badge")],
             "father_mike": [("shirt", "jacket"), ("trousers", "jacket"), ("shoes", "trousers"), ("shirt", "collar")],
             "kev": [("trousers", "hoodie"), ("shoes", "trousers")],
             "svetlana": [("blouse", "jacket"), ("trousers", "jacket"), ("shoes", "trousers")],
             "terry": [("shirt", "jacket"), ("trousers", "jacket"), ("shoes", "trousers")],
             "marcus": [("trousers", "band"), ("jacket", "band"), ("shoes", "trousers")],
             "pat": [("blouse", "cardigan"), ("trousers", "cardigan"), ("cardigan", "blousecollar"), ("shoes", "trousers")],
             "dale": [("shirt", "apron"), ("trousers", "apron"), ("shirt", "straps"), ("shoes", "trousers")]}[cid]
    for n, p in cl.items():
        if n not in ("glasses", "lanyard", "badge", "straps"):
            push(p, skin, skin0, 0.0025)
    for a, b in pairs:
        if a in cl and b in cl:
            push(cl[b], [cl[a]], [piece[a]], 0.0035, stiff=b == "badge")
    return low + list(cl.values())


if __name__ == "__main__":
    mh.init()
    for i in sys.argv[sys.argv.index("--") + 1:] or list(PLAN):
        t = time.time()
        print("==", i, flush=True)
        geo(i)
        print(i, "far geometry done in %.0fs" % (time.time() - t), flush=True)
