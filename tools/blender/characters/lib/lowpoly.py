"""Blender side of mesh reduction: hiding skin under clothes, decimation, unwrapping, packing, AO."""
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import mh
from .common import norm


def bvh(part):
    t = part.lv[part.tris()]
    return BVHTree.FromPolygons([Vector(v) for v in part.co], [tuple(int(k) for k in f) for f in t])


def hide_under(body, covers, dist=0.05, inside=0.012, erode=1, keep=None):
    """Marks body vertices that a garment covers. keep: boolean vertex mask that must stay visible."""
    n = body.vnormals()
    hid = np.zeros(len(body.co), bool)
    for c in covers:
        tree = bvh(c)
        for i in range(len(body.co)):
            if hid[i]:
                continue
            p = Vector(body.co[i] - n[i] * inside)
            h = tree.ray_cast(p, Vector(n[i]), dist + inside)
            if h[0] is not None:
                hid[i] = True
    # shrink the hidden area so that hems never show a gap
    e0 = body.lv
    e1 = np.concatenate([np.roll(body.lv[s:s + k], -1) for s, k in zip(body.ls, body.lt)]) if len(body.lt) < 200000 else body.lv
    for _ in range(erode):
        vis = ~hid
        touch = np.zeros(len(hid), bool)
        touch[e0[vis[e1]]] = True
        touch[e1[vis[e0]]] = True
        hid &= ~touch
    if keep is not None:
        hid &= ~(keep(body.co) if callable(keep) else keep)
    body.hide |= hid
    return hid


def _obj(part, bones, name=None):
    for o in list(bpy.data.objects):
        o.select_set(False)
    o = mh.to_object(part, bones, name)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    return o


def apply_all(o):
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def subdivide(part, bones, levels=1, simple=False):
    o = _obj(part, bones)
    m = o.modifiers.new("s", "SUBSURF")
    m.levels = levels
    m.subdivision_type = "SIMPLE" if simple else "CATMULL_CLARK"
    m.uv_smooth = "PRESERVE_BOUNDARIES"
    apply_all(o)
    p = mh.from_object(o, bones, part.name, part.mat)
    bpy.data.objects.remove(o)
    p.W /= np.maximum(p.W.sum(1, keepdims=True), 1e-9)
    return p


def neat(part, dist=.0004):
    """Triangles without slivers, twin faces, edges with more than two faces or sheets that only touch in a corner,
    so that reduction does not get stuck."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    n = len(part.co)
    t = part.lv[part.tris()]
    pr = cKDTree(part.co).query_pairs(dist, output_type="ndarray")
    if len(pr):  # only along edges: two walls close together stay apart
        E = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
        pr = pr[np.isin(pr[:, 0] * n + pr[:, 1], E[:, 0] * n + E[:, 1])]
    lab = connected_components(coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(n, n)), directed=False)[1] if len(pr) else np.arange(n)
    first = np.zeros(lab.max() + 1, int)
    first[lab[::-1]] = np.arange(n)[::-1]
    t = first[lab[t]]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    _, inv, cnt = np.unique(np.sort(t, 1), axis=0, return_inverse=True, return_counts=True)
    t = t[cnt[inv.ravel()] == 1]
    # one vertex per fan of faces
    m = len(t)
    c = np.concatenate([np.stack([t[:, i], t[:, j], np.arange(m) * 3 + i, np.arange(m) * 3 + j], 1) for i, j in ((0, 1), (1, 2), (2, 0))])
    k = np.sort(c[:, :2], 1) @ np.array([n, 1])
    o = np.argsort(k, kind="stable")
    c, k = c[o], k[o]
    st = np.nonzero(np.r_[True, k[1:] != k[:-1]])[0]
    ln = np.diff(np.r_[st, len(k)])
    i = st[ln == 2]
    x, y = [c[i]], [c[i + 1]]
    P = part.co
    for s_, l in zip(st[ln > 2], ln[ln > 2]):  # bodies touching along an edge: join the faces of the same body
        g = c[s_:s_ + l]
        fw = [q for q in g if q[0] == g[0][0]]
        bw = [q for q in g if q[0] != g[0][0]]
        ax = norm(P[g[0][1]] - P[g[0][0]])
        inn = lambda q: (lambda d: norm(d - d @ ax * ax))(P[t[q[2] // 3]].mean(0) - P[q[0]])
        for q in fw:
            if not bw:
                break
            d1 = inn(q)
            n1 = np.cross(P[q[1]] - P[q[0]], d1)
            n1 = norm(n1)
            an = [np.arctan2(-(inn(w) @ n1), inn(w) @ d1) % (2 * np.pi) for w in bw]
            w = bw.pop(int(np.argmin(an)))
            x.append(q[None])
            y.append(w[None])
    x, y = np.concatenate(x), np.concatenate(y)
    i = x
    flip = x[:, 0] != y[:, 0]
    a0, a1 = x[:, 2], np.where(flip, y[:, 3], y[:, 2])
    b0, b1 = x[:, 3], np.where(flip, y[:, 2], y[:, 3])
    fan = connected_components(coo_matrix((np.ones(2 * len(i)), (np.r_[a0, b0], np.r_[a1, b1])), shape=(3 * m, 3 * m)), directed=False)[1]
    _, first = np.unique(fan, return_index=True)
    src = t.ravel()[first]
    q = mh.Part(part.name, part.co[src], np.full(m, 3), fan, None, part.W[src], part.mat, None, {k_: v[src] for k_, v in part.extra.items()})
    return q


def unpinch(part):
    """Edges on which two sheets of the surface touch (four faces) get a middle point for each sheet."""
    co, t, W, ex = part.co, part.lv.reshape(-1, 3), part.W, dict(part.extra)
    for _ in range(12):
        n = len(co)
        e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        f = np.tile(np.arange(len(t)), 3)
        k = np.sort(e, 1) @ np.array([n, 1])
        o = np.argsort(k, kind="stable")
        e, f, k = e[o], f[o], k[o]
        st = np.nonzero(np.r_[True, k[1:] != k[:-1]])[0]
        ln = np.diff(np.r_[st, len(k)])
        used, new, ends, drop = set(), [], [], []
        for s_, l in zip(st[ln > 2], ln[ln > 2]):
            g = [(int(e[i][0]), int(e[i][1]), int(f[i])) for i in range(s_, s_ + l)]
            if any(x[2] in used for x in g):
                continue
            a, b = g[0][:2]
            fw, bw = [x for x in g if x[0] == a], [x for x in g if x[0] != a]
            ax = norm(co[b] - co[a])
            inn = lambda q: (lambda d: norm(d - d @ ax * ax))(co[t[q[2]]].mean(0) - co[a])
            for q in fw:
                if not bw:
                    break
                d1 = inn(q)
                n1 = np.cross(ax, d1)
                w = bw.pop(int(np.argmin([np.arctan2(-(inn(x) @ n1), inn(x) @ d1) % (2 * np.pi) for x in bw])))
                m = n + len(ends)
                ends.append((a, b))
                for x in (q, w):
                    c = [v for v in t[x[2]] if v not in (a, b)][0]
                    new += [(x[0], m, c), (m, x[1], c)]
                    drop.append(x[2])
                    used.add(x[2])
        if not ends:
            break
        E = np.array(ends)
        co = np.concatenate([co, 0.5 * (co[E[:, 0]] + co[E[:, 1]])])
        W = np.concatenate([W, 0.5 * (W[E[:, 0]] + W[E[:, 1]])])
        ex = {q: np.concatenate([v, 0.5 * (v[E[:, 0]] + v[E[:, 1]])]) for q, v in ex.items()}
        t = np.concatenate([np.delete(t, drop, 0), np.array(new)])
    return mh.Part(part.name, co, np.full(len(t), 3), t.ravel(), None, W, part.mat, None, ex)


def decimate(part, tris, bones, importance=None, planar=None):
    """Edge-collapse to about `tris` triangles. importance: per-vertex 0..1 (1 = keep detail)."""
    if part.ntris() <= tris:
        o = _obj(part, bones)
        m = o.modifiers.new("t", "TRIANGULATE")
        apply_all(o)
    else:
        if importance is not None:
            part.extra["imp"] = np.clip(importance, 0, 1)
        o = _obj(part, bones)
        vg = None
        if importance is not None:
            vg = o.vertex_groups.new(name="_imp")
            q = np.round(np.clip(importance, 0, 1), 2)
            for v in np.unique(q):
                if v > 0:
                    vg.add(np.nonzero(q == v)[0].tolist(), float(v), "REPLACE")
        m = o.modifiers.new("d", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.use_collapse_triangulate = True
        if vg:
            m.vertex_group = "_imp"
            m.invert_vertex_group = True
            m.vertex_group_factor = 1.0
        lo, hi = 0.0, 1.0
        r = tris / part.ntris()
        for _ in range(9):
            m.ratio = r
            dg = bpy.context.evaluated_depsgraph_get()
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            n = sum(len(p.vertices) - 2 for p in me.polygons)
            e.to_mesh_clear()
            if n > tris:
                hi = r
            else:
                lo = r
            if abs(n - tris) <= max(4, tris * 0.01) and n <= tris:
                break
            r = 0.5 * (lo + hi)
        if n > tris:
            m.ratio = lo
        apply_all(o)
        if vg:
            g = o.vertex_groups.get("_imp")
            if g:
                o.vertex_groups.remove(g)
    p = mh.from_object(o, bones, part.name, part.mat)
    me = o.data
    bpy.data.objects.remove(o)
    p.W /= np.maximum(p.W.sum(1, keepdims=True), 1e-9)
    p.extra.pop("imp", None)
    return clean(p)


def reduce(part, tris, weight=None, **opt):
    """Like decimate, with the quadric errors of lib/qem.py. weight: per vertex, how much a deviation counts there (1 = normal)."""
    from . import qem
    keys = [k for k, v in part.extra.items() if np.ndim(v) == 1 and len(v) == len(part.co)]
    att = np.concatenate([part.W] + [np.asarray(part.extra[k], float)[:, None] for k in keys], 1)
    co, t, att, last = qem.reduce(part.co, part.lv[part.tris()], tris, weight, att, **opt)
    n = part.W.shape[1]
    W = att[:, :n].astype(float)
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    p = mh.Part(part.name, co, np.full(len(t), 3), t.ravel(), None, W, part.mat, None, {k: att[:, n + i].astype(float) for i, k in enumerate(keys)})
    return clean(p)


def clean(p, area=1e-10):
    t = p.lv[p.tris()] if (p.lt == 3).all() else None
    if t is None:
        return p
    a = np.linalg.norm(np.cross(p.co[t[:, 1]] - p.co[t[:, 0]], p.co[t[:, 2]] - p.co[t[:, 0]]), axis=1)
    ok = a > area
    # collapsing can leave two faces on the same three corners; Blender's validate() drops one of them
    _, first = np.unique(np.sort(t, 1), axis=0, return_index=True)
    one = np.zeros(len(t), bool)
    one[first] = True
    return p.keep_faces(ok & one)


def settle(p, base, gap=0.002, rounds=16, step=0.004, facing=0.5, deep=1.0):
    """Lifts straps and belts until no point of their outer faces lies closer than `gap` over the reduced surface `base`.
    What stands out further than `deep` is left to poke through."""
    from mathutils.bvhtree import BVHTree
    t0 = base.lv[base.tris()]
    bv = BVHTree.FromPolygons(base.co.tolist(), t0.tolist())
    bn = base.vnormals()
    t = p.lv[p.tris()]
    co = p.co.copy()
    for r in range(rounds):
        a, b, c = co[t[:, 0]], co[t[:, 1]], co[t[:, 2]]
        fn = norm(np.cross(b - a, c - a))
        L = np.max([np.linalg.norm(a - b, axis=1), np.linalg.norm(b - c, axis=1), np.linalg.norm(c - a, axis=1)], 0)
        up = np.zeros_like(co)
        need = np.zeros(len(co))
        worst = 0.0
        for i in range(len(t)):
            m = int(np.clip(np.ceil(L[i] / step), 1, 14))
            u, v = np.meshgrid(np.arange(m + 1), np.arange(m + 1))
            k = (u + v) <= m
            w = np.stack([m - u[k] - v[k], u[k], v[k]], -1) / m
            for q in w:
                x = q @ co[t[i]]
                loc, n_, j, dist = bv.find_nearest(x.tolist())
                if loc is None:
                    continue
                n_ = np.array(n_)
                s = norm(bn[t0[j]].mean(0))
                if fn[i] @ s < facing:
                    continue
                h = gap - (x - np.array(loc)) @ n_
                if h <= 1e-5 or h > deep:
                    continue
                if h > worst:
                    worst, spot = h, x
                e = h * q / max(q @ q, 0.3)
                for g in range(3):
                    if e[g] > need[t[i, g]]:
                        need[t[i, g]] = e[g]
                        up[t[i, g]] = s
        if worst < 2e-4:
            break
        co += up * (np.minimum(need, 0.006) * 0.9)[:, None]
    print("  settled %s: %d rounds, %.1f mm left%s" % (p.name, r + 1, worst * 1000, " at (%.2f %.2f %.2f)" % tuple(spot) if worst > 2e-3 else ""))
    p.co = co
    return p


def join(parts):
    """One Part from several; adds face array part_id."""
    co, lt, lv, uv, W, pid, off = [], [], [], [], [], [], 0
    keys = set().union(*[p.extra.keys() for p in parts])
    ex = {k: [] for k in keys}
    for i, p in enumerate(parts):
        co.append(p.co); lt.append(p.lt); lv.append(p.lv + off); uv.append(p.uv); W.append(p.W)
        pid.append(np.full(len(p.lt), i))
        for k in keys:
            ex[k].append(p.extra.get(k, np.zeros(len(p.co))))
        off += len(p.co)
    j = mh.Part("joined", np.concatenate(co), np.concatenate(lt), np.concatenate(lv), np.concatenate(uv), np.concatenate(W),
                extra={k: np.concatenate(v) for k, v in ex.items()})
    j.pid = np.concatenate(pid)
    return j


def _islands(me, uvl):
    """Island id per polygon from UV connectivity."""
    n = len(me.polygons)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
    uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get("uv", uv)
    uv = np.round(uv.reshape(-1, 2), 6)
    lt = np.empty(n, np.int32); me.polygons.foreach_get("loop_total", lt)
    pol = np.repeat(np.arange(n), lt)
    ls = np.concatenate([[0], np.cumsum(lt)[:-1]])
    nxt = np.arange(len(lv)) + 1
    nxt[ls + lt - 1] = ls
    a = np.concatenate([lv[:, None], uv], 1)
    b = a[nxt]
    sw = lv > lv[nxt]
    e = np.where(sw[:, None], np.concatenate([b, a], 1), np.concatenate([a, b], 1))
    _, inv = np.unique(e, axis=0, return_inverse=True)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = coo_matrix((np.ones(len(inv)), (inv.ravel(), pol)), shape=(inv.max() + 1, n)).tocsr()
    return connected_components(m.T @ m, directed=False)[1]


def _flatten(p, method="MINIMUM_STRETCH"):
    """Unwraps a part along the borders of p.chart; charts that fold over are divided again."""
    from . import charts
    for attempt in range(5):
        o = _obj(p, None)
        me = o.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        c = p.chart
        for e in bm.edges:
            f = e.link_faces
            e.seam = bool(len(f) != 2 or c[f[0].index] != c[f[1].index])
        bm.to_mesh(me)
        bm.free()
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        kw = dict(iterations=24, no_flip=True) if method == "MINIMUM_STRETCH" else {}
        bpy.ops.uv.unwrap(method=method, fill_holes=False, correct_aspect=False, margin=0.0, **kw)
        bpy.ops.object.mode_set(mode="OBJECT")
        q = mh.from_object(o, None, p.name, p.mat, W=p.W)
        bpy.data.objects.remove(o)
        t = q.lv.reshape(-1, 3)
        uv = q.uv.reshape(-1, 3, 2)
        a3 = np.linalg.norm(np.cross(q.co[t[:, 1]] - q.co[t[:, 0]], q.co[t[:, 2]] - q.co[t[:, 0]]), axis=1)
        d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        a2 = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
        bad = []
        for k in np.unique(c):
            m = c == k
            sg = np.sign(np.sum(a2[m]))
            flip = a3[m][a2[m] * sg <= 0].sum() / max(a3[m].sum(), 1e-12)
            r = np.abs(a2[m]) / np.maximum(a3[m], 1e-12)
            r = r / max(np.average(r, weights=a3[m]), 1e-12)
            thin = np.average(r < .12, weights=a3[m])
            if m.sum() > 1 and (flip > .01 or thin > .08 or _overlap(uv[m]) > .02):
                bad.append(k)
        if not bad or attempt == 4:
            for k in np.unique(c):  # what the solver gave up on is laid flat as it is
                m = c == k
                r = np.abs(a2[m]).sum() / max(a3[m].sum(), 1e-14)
                e = np.ptp(uv[m].reshape(-1, 2), 0).max()
                if not r > 1e-6 or e * e > 400 * np.abs(a2[m]).sum():
                    P = q.co[t[m]]
                    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]).sum(0)
                    n = norm(n) if np.linalg.norm(n) > 1e-14 else np.array([0, 0, 1.0])
                    x = norm(np.cross(n, [.3, .2, .9]))
                    uv[m] = np.stack([P @ x, P @ np.cross(n, x)], -1)
            q.uv = uv.reshape(-1, 2)
            return q, len(np.unique(c)), len(bad)
        p.chart = charts.split(p, c.copy(), bad, 46 - 8 * attempt)


def _overlap(uv, n=220):
    """Share of a chart that lies on top of itself."""
    from . import atlas
    lo, hi = uv.reshape(-1, 2).min(0), uv.reshape(-1, 2).max(0)
    q = ((uv - lo) / max((hi - lo).max(), 1e-12) * (n - 2) + 1).astype(np.float64)
    cov = _cover(q, n)
    return (cov > 1).sum() / max((cov > 0).sum(), 1)


def _cover(q, n):
    c = np.zeros((n, n), int)
    for (x0, y0), (x1, y1), (x2, y2) in q:
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-9:
            continue
        xa, xb = int(min(x0, x1, x2)), int(max(x0, x1, x2)) + 1
        ya, yb = int(min(y0, y1, y2)), int(max(y0, y1, y2)) + 1
        Y, X = np.mgrid[ya:yb + 1, xa:xb + 1]
        px, py = X + .5, Y + .5
        a = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / d
        b = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / d
        m = (a > 1e-6) & (b > 1e-6) & (1 - a - b > 1e-6)
        c[np.clip(Y[m], 0, n - 1), np.clip(X[m], 0, n - 1)] += 1
    return c


def unwrap(parts, scales, size=1024, pad=5, smart=(), angle=66, sew=True, tight=False):
    """Joins the low parts, unwraps each along its old seams (or by smart projection for names in `smart`, or along
    the charts in part.chart), scales islands by importance and packs one atlas. Returns the joined Part with the new UVs."""
    done = []
    for p in parts:
        if getattr(p, "chart", None) is not None:
            q, nc, nb_ = _flatten(p, getattr(p, "flatten", "MINIMUM_STRETCH"))
            if nb_:
                print("  %s: %d of %d charts still fold" % (p.name, nb_, nc))
            o = _obj(q, None)
        else:
            o = _obj(p, None)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            if p.name in smart:
                bpy.ops.uv.smart_project(angle_limit=np.radians(angle), island_margin=0.0, area_weight=0.6, correct_aspect=False, scale_to_bounds=False)
            else:
                bpy.ops.uv.select_all(action="SELECT")
                bpy.ops.uv.seams_from_islands(mark_seams=True, mark_sharp=False)
                bpy.ops.uv.unwrap(method="ANGLE_BASED", fill_holes=False, correct_aspect=False, margin=0.0)
            bpy.ops.object.mode_set(mode="OBJECT")
            q = mh.from_object(o, None, p.name, p.mat, W=p.W)
        q.isl = _islands(o.data, o.data.uv_layers.active)
        bpy.data.objects.remove(o)
        # equal texel density inside the part, island by island
        t = q.tris()
        assert (q.lt == 3).all()
        a3 = np.linalg.norm(np.cross(q.co[q.lv[t[:, 1]]] - q.co[q.lv[t[:, 0]]], q.co[q.lv[t[:, 2]]] - q.co[q.lv[t[:, 0]]]), axis=1)
        uv = q.uv
        d1, d2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
        a2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
        ni = q.isl.max() + 1
        s3, s2 = np.bincount(q.isl, a3, ni), np.bincount(q.isl, a2, ni)
        k = np.sqrt(np.minimum(s3 / np.maximum(s2, 1e-14), 1e4 * np.median(s3 / np.maximum(s2, 1e-14)))) * scales.get(p.name, 1.0)
        fs = getattr(p, "face_scale", None)
        if fs is not None:
            k = k * (np.bincount(q.isl, a3 * fs, ni) / np.maximum(np.bincount(q.isl, a3, ni), 1e-14))
        li = np.repeat(q.isl, q.lt)
        cnt = np.bincount(li, minlength=ni)
        cen = np.stack([np.bincount(li, uv[:, c], ni) / cnt for c in (0, 1)], -1)
        q.uv = (uv - cen[li]) * k[li][:, None]
        T, C, fi = q.uv.reshape(-1, 3, 2), q.co[q.lv].reshape(-1, 3, 3), q.isl
        for i in range(ni):  # an island far longer than its piece of the body was unwrapped into nonsense
            m = fi == i
            s_ = scales.get(p.name, 1.0) * (fs[m].mean() if fs is not None else 1)
            if np.ptp(T[m].reshape(-1, 2), 0).max() > 2.2 * s_ * np.linalg.norm(np.ptp(C[m].reshape(-1, 3), 0)):
                n_ = norm(np.cross(C[m][:, 1] - C[m][:, 0], C[m][:, 2] - C[m][:, 0]).sum(0))
                x_ = norm(np.cross(n_, [.31, .22, .92]))
                T[m] = np.stack([C[m] @ x_, C[m] @ np.cross(n_, x_)], -1) * s_
        q.uv = T.reshape(-1, 2)
        done.append(q)
    j = join(done)
    if tight:
        from . import packer
        isl = np.concatenate([q.isl + o_ for q, o_ in zip(done, np.cumsum([0] + [q.isl.max() + 1 for q in done[:-1]]))])
        T = j.uv.reshape(-1, 3, 2)
        sc, pl = packer.pack([T[isl == k] for k in range(isl.max() + 1)], size, pad)
        for k, (R, off) in enumerate(pl):
            T[isl == k] = T[isl == k] @ R * sc + off
        r = mh.Part("atlas", j.co, j.lt, j.lv, T.reshape(-1, 2), j.W, extra=j.extra)
        r.pid, r.nisl = j.pid, isl.max() + 1
        return r
    o = _obj(j, None)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="ANY", scale=True, merge_overlap=False,
                            margin_method="FRACTION", margin=pad / size, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    r = mh.from_object(o, None, "atlas", W=j.W)
    r.pid = j.pid
    r.extra = j.extra
    r.nisl = int(_islands(o.data, o.data.uv_layers.active).max() + 1)
    bpy.data.objects.remove(o)
    return r


def shading(part, sharp_deg=None):
    """Per-loop normals and tangents exactly as Blender and Godot (MikkTSpace) see them."""
    o = _obj(part, None)
    me = o.data
    if sharp_deg:
        bpy.ops.object.shade_smooth_by_angle(angle=np.radians(sharp_deg), keep_sharp_edges=False)
        apply_all(o)
        me = o.data
    me.calc_tangents(uvmap=me.uv_layers.active.name)
    n = len(me.loops)
    no = np.empty(n * 3, np.float32); me.loops.foreach_get("normal", no)
    ta = np.empty(n * 3, np.float32); me.loops.foreach_get("tangent", ta)
    bs = np.empty(n, np.float32); me.loops.foreach_get("bitangent_sign", bs)
    me.free_tangents()
    bpy.data.objects.remove(o)
    return no.reshape(-1, 3).astype(float), np.concatenate([ta.reshape(-1, 3), bs[:, None]], 1).astype(float)


def bake_ao(part, size=512, samples=24, distance=0.35, threads=8, others=()):
    """Ambient occlusion of the finished low mesh in its own atlas (Cycles, CPU). others: Parts that only cast."""
    near = [_obj(q, None, "near") for q in others]
    o = _obj(part, None, "ao")
    img = bpy.data.images.new("ao", size, size, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    m = bpy.data.materials.new("ao")
    m.use_nodes = True
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = img
    nt.nodes.active = n
    o.data.materials.append(m)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.render.threads_mode = "FIXED"
    sc.render.threads = threads
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = distance
    sc.render.bake.margin = 8
    bpy.ops.object.bake(type="AO", margin=8, use_clear=True)
    a = np.empty(size * size * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(size, size, 4)[::-1, :, 0].copy()
    for q in near + [o]:
        bpy.data.objects.remove(q)
    bpy.data.images.remove(img)
    bpy.data.materials.remove(m)
    return a
