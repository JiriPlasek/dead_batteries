"""A crumpled hundred, bent, standing on its long edge so that it shows a face to everybody. Print: banknote_paint.py.

Paper coordinates: s along the note (left to right seen from the front, which looks to +Y), v up, h out of the front.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
import texkit as tk  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402

LN, HT = 1.70, 0.72
EAR = ((0.590, HT), (LN / 2, 0.500))         # fold of the dog-ear
TMP = tk.TMP + "/banknote"
SIZE, H = 1024, 434


def hash2(i, j, seed):
    q = (np.asarray(i, np.int64) * 374761393 + np.asarray(j, np.int64) * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    q = ((q ^ (q >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((q ^ (q >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, seed):
    i, j = np.floor(x), np.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (hash2(i, j, seed) * (1 - f) + hash2(i + 1, j, seed) * f) * (1 - g) + (hash2(i, j + 1, seed) * (1 - f) + hash2(i + 1, j + 1, seed) * f) * g - 0.5


def crumple(s, v):
    """How far the paper stands off its smooth bend."""
    h = 0.115 * np.abs(v - HT * 0.52) - 0.018                                    # folded lengthwise once
    h = h + 0.085 * noise(s * 3.1 + 9, v * 3.1, 3) + 0.092 * noise(s * 6.7, v * 6.7 + 4, 5) + 0.058 * noise(s * 13.0 + 2, v * 13.0, 8)
    return h


def heading(s):
    """Direction of the paper seen from above, in degrees."""
    q = 50 * np.tanh(s / 0.34)
    q = q - 15 * smooth(s, LN / 4, 0.020) + 13 * smooth(-s, LN / 4, 0.020)      # quarter folds
    return q + 24 * smooth(s, 0.80, 0.06) - 30 * smooth(-s, 0.76, 0.07)          # curled ends


def smooth(s, at, w):
    return 0.5 + 0.5 * np.tanh((s - at) / w)


SS_ = np.linspace(-LN / 2 - 0.05, LN / 2 + 0.05, 2401)
TH = np.radians(heading(SS_))
STEP = SS_[1] - SS_[0]
PX_ = -np.cumsum(np.cos(TH)) * STEP
PY_ = -np.cumsum(np.sin(TH)) * STEP
PX_ -= np.interp(0, SS_, PX_)
PY_ -= np.interp(0, SS_, PY_)


def bend(s, v, h):
    """Paper to world."""
    t = np.radians(heading(s))
    b = 0.055 * (v / HT) ** 2 - 0.02 * v
    n = np.stack([-np.sin(t), np.cos(t), np.zeros_like(t)], -1)
    return np.stack([np.interp(s, SS_, PX_), np.interp(s, SS_, PY_), v], -1) + n * (h + b)[..., None]


def sheet(seed=5):
    """Points and triangles of the flat note, denser than needed nowhere."""
    rnd = np.random.RandomState(seed)
    e0, e1 = np.array(EAR)
    loop = []

    def run(a, b, n):
        a, b = np.array(a), np.array(b)
        t = (np.arange(n) + np.r_[0, rnd.uniform(-0.25, 0.25, n - 1)]) / n
        loop.extend([tuple(a + (b - a) * q) for q in t])

    a, b, c, d = (-LN / 2, 0), (LN / 2, 0), (LN / 2, HT), (-LN / 2, HT)
    run(a, b, 17)
    run(b, e1, 5)
    run(e1, c, 2)
    run(c, e0, 2)
    run(e0, (-0.300, HT), 9)
    loop.extend([(-0.300, HT), (-0.318, HT - 0.105)])           # a small tear
    run((-0.324, HT), d, 6)
    run(d, a, 7)
    m = len(loop)
    pts = list(loop)
    edges = [(i, (i + 1) % m) for i in range(m)]
    # points on the fold of the ear and on the old folds
    i0, i1 = loop.index(tuple(e0)), loop.index(tuple(e1))
    ear = [tuple(e0 + (e1 - e0) * q) for q in (0.26, 0.51, 0.76)]
    o = len(pts)
    pts += ear
    edges += [(i0, o), (o, o + 1), (o + 1, o + 2), (o + 2, i1)]
    nrm = unit(np.array((-(e1 - e0)[1], (e1 - e0)[0])))
    dist = lambda p: float((np.asarray(p) - e0) @ nrm)      # noqa: E731   positive: on the ear
    far = lambda p, r: all(math.hypot(p[0] - q[0], p[1] - q[1]) > r for q in pts)      # noqa: E731
    for s in np.linspace(-0.78, 0.78, 15):
        p = (s + rnd.uniform(-0.02, 0.02), HT * 0.52 + rnd.uniform(-0.008, 0.008))
        if far(p, 0.045):
            pts.append(p)
    for x in (-LN / 4, LN / 4):
        for v in np.linspace(0.09, 0.62, 6):
            p = (x + rnd.uniform(-0.006, 0.006), v + rnd.uniform(-0.02, 0.02))
            if far(p, 0.045):
                pts.append(p)
    for _ in range(6000):
        p = (rnd.uniform(-LN / 2 + 0.03, LN / 2 - 0.03), rnd.uniform(0.03, HT - 0.03))
        if far(p, 0.066) and abs(dist(p)) > 0.035:
            pts.append(p)
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 1, 1e-6)
    P = np.array([(q[0], q[1]) for q in v])
    F = []
    for t in f:
        A, B, C = P[list(t)]
        F.append(tuple(t) if (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]) > 0 else tuple(t)[::-1])
    return P, F, np.array([dist(p) for p in P]), nrm


def build():
    P, F, dist, nrm = sheet()
    ear = np.array([max(dist[list(t)]) > 1e-4 for t in F])
    s, v = P[:, 0].copy(), P[:, 1].copy()
    # the corner folds over to the front
    on = dist > 1e-4
    s2, v2 = s - 2 * np.where(on, dist, 0) * nrm[0], v - 2 * np.where(on, dist, 0) * nrm[1]
    h = crumple(s2, v2)
    h = np.where(on, h + 0.016 + 0.13 * dist, h) + np.where(np.abs(dist) <= 1e-4, 0.004, 0)
    # lips of the tear stand apart
    k_ = np.exp(-((s - -0.31) / 0.05) ** 2) * np.clip((v - HT + 0.12) / 0.12, 0, 1)
    h = h + np.where(s > -0.312, 0.022, -0.026) * k_ * ~on
    W3 = bend(s2, v2, h)
    lo, hi = W3.min(0), W3.max(0)
    W3 -= ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])
    F = [tuple(int(i) for i in t) for t in F]
    a, b, c = (W3[[t[i] for t in F]] for i in range(3))
    fn = np.cross(b - a, c - a)
    area = np.linalg.norm(fn, axis=1)
    fn = fn / area[:, None]
    # soft normals, the ear apart from the rest
    sm = {}
    for g in (False, True):
        acc = np.zeros_like(W3)
        for i, t in enumerate(F):
            if ear[i] == g:
                for j in t:
                    acc[j] += fn[i] * area[i]
        ln = np.linalg.norm(acc, axis=1)
        sm[g] = acc / np.where(ln > 0, ln, 1)[:, None]
    vn = np.where(on[:, None], sm[True], sm[False])
    # creases: how sharply neighbours meet
    pair = {}
    for i, t in enumerate(F):
        for j in range(3):
            pair.setdefault(tuple(sorted((t[j], t[(j + 1) % 3]))), []).append(i)
    edges = []
    for (i, j), fs in pair.items():
        if len(fs) == 2:
            ang = math.acos(float(np.clip(fn[fs[0]] @ fn[fs[1]], -1, 1)))
            if ear[fs[0]] != ear[fs[1]]:
                ang = 0.7
            edges.append((P[i, 0] / LN + 0.5, P[i, 1] / HT, P[j, 0] / LN + 0.5, P[j, 1] / HT, ang))
    front = tk.openness(W3, F, W3, vn, 96, 0.45)
    rear = tk.openness(W3, F, W3, -vn, 96, 0.45)
    os.makedirs(TMP, exist_ok=True)
    uv = np.c_[P[:, 0] / LN + 0.5, P[:, 1] / HT]
    np.savez(TMP + "/sheet.npz", uv=uv, ao_front=front, ao_back=rear, edges=np.array(edges))
    print("NOTE %d points, %d faces, openness %.2f..%.2f / %.2f..%.2f, bends %.2f max" % (len(P), len(F), front.min(), front.max(), rear.min(), rear.max(), max(e[4] for e in edges)))
    return W3, F, fn, sm, ear, uv


def mesh(W3, F, fn, sm, ear, uv, thick=0.0016, soft=0.36):
    n = len(W3)
    base = np.where((np.linalg.norm(sm[False], axis=1) > 0)[:, None], sm[False], sm[True])
    vs = np.vstack([W3 + base * thick, W3 - base * thick])
    fs = list(F) + [tuple(q + n for q in t[::-1]) for t in F]
    me = bpy.data.meshes.new("banknote")
    me.from_pydata([tuple(p) for p in vs], [], fs)
    me.polygons.foreach_set("use_smooth", [True] * len(fs))
    ul = me.uv_layers.new(name="UVMap")
    q, ln = [], []
    for i, t in enumerate(F):
        q += [(uv[j, 0], 1 - (1 - uv[j, 1]) * H / SIZE) for j in t]
        ln += [unit(fn[i] * (1 - soft) + sm[bool(ear[i])][j] * soft) for j in t]
    for i, t in enumerate(F):
        q += [(1 - uv[j, 0], 0.5 - (1 - uv[j, 1]) * H / SIZE) for j in t[::-1]]
        ln += [-unit(fn[i] * (1 - soft) + sm[bool(ear[i])][j] * soft) for j in t[::-1]]
    ul.data.foreach_set("uv", [c for p in q for c in p])
    me.normals_split_custom_set([tuple(p) for p in ln])
    me.update()
    ob = bpy.data.objects.new("banknote", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


if __name__ == "__main__":
    gk.reset()
    parts = build()
    tk.paint("banknote_paint.py", TMP)
    ob = mesh(*parts)
    ob.data.materials.append(tk.pbr("banknote", TMP))
    path = os.path.join(k.OUT_PICKUPS if "draft" not in sys.argv else TMP, "banknote.glb")
    tk.export([ob], path)
    v = np.array([p.co for p in ob.data.vertices])
    print("NOTE tris %d  size %.3f x %.3f x %.3f  z %.3f..%.3f  %d KB" % (k.tri_count(ob), *(v.max(0) - v.min(0)), v[:, 2].min(), v[:, 2].max(), os.path.getsize(path) // 1024))
