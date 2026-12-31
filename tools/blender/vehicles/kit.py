"""Modelling kit shared by every vehicle, gun and pickup script.

Everything is built from `Geo`, a light polygon soup with per-face material,
smoothing angle, wear factor and optional corner normals. Car bodies go through
`Surf`, which cuts smooth surfaces along implicit curves (arches, windows, shut
lines) and keeps the shading of the uncut surface.

Axes: +Y is the front of the thing, +Z is up, +X is its right-hand side.
"""
import json
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ASSETS = os.environ.get("ASSETS_OUT") or os.path.join(ROOT, "game", "assets")  # another folder for a trial build
OUT_VEHICLES = os.path.join(ASSETS, "vehicles")
OUT_GUNS = os.path.join(ROOT, "game", "assets", "guns")
OUT_PICKUPS = os.path.join(ROOT, "game", "assets", "pickups")

PI = math.pi
TAU = math.tau


# --------------------------------------------------------------------------
# small maths
# --------------------------------------------------------------------------
def rad(d):
    return d * PI / 180.0


def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def S(x, y=None, z=None):
    m = np.eye(4)
    m[0, 0] = x
    m[1, 1] = x if y is None else y
    m[2, 2] = x if z is None else z
    return m


def R(axis, deg):
    c, s = math.cos(rad(deg)), math.sin(rad(deg))
    m = np.eye(4)
    if axis == "x":
        m[1:3, 1:3] = ((c, -s), (s, c))
    elif axis == "y":
        m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    else:
        m[0:2, 0:2] = ((c, -s), (s, c))
    return m


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n < 1e-12, 1.0, n)


def aim(d, up=(0, 0, 1), at=(0, 0, 0)):
    """Matrix whose local +Z points along d, local +Y leans towards up."""
    z = unit(d)
    u = np.asarray(up, float)
    if abs(float(np.dot(z, unit(u)))) > 0.985:
        u = np.array((0.0, 1.0, 0.0)) if abs(z[1]) < 0.9 else np.array((1.0, 0.0, 0.0))
    x = unit(np.cross(u, z))
    y = np.cross(z, x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, at
    return m


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def pchip(keys):
    """Monotone cubic through (x, y) keys; returns a vectorised function."""
    keys = sorted(keys)
    x = np.array([k[0] for k in keys], float)
    y = np.array([k[1] for k in keys], float)
    h = np.diff(x)
    d = np.diff(y) / h
    n = len(x)
    m = np.zeros(n)
    if n == 2:
        m[:] = d[0]
    else:
        for i in range(1, n - 1):
            if d[i - 1] * d[i] > 0:
                w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

        def end(h0, h1, d0, d1):
            e = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
            if e * d0 <= 0:
                return 0.0
            if d0 * d1 <= 0 and abs(e) > 3 * abs(d0):
                return 3 * d0
            return e

        m[0] = end(h[0], h[1], d[0], d[1])
        m[-1] = end(h[-1], h[-2], d[-1], d[-2])

    def f(q):
        q = np.asarray(q, float)
        c = np.clip(q, x[0], x[-1])
        i = np.clip(np.searchsorted(x, c, side="right") - 1, 0, n - 2)
        t = (c - x[i]) / h[i]
        t2, t3 = t * t, t * t * t
        r = ((2 * t3 - 3 * t2 + 1) * y[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
             + (-2 * t3 + 3 * t2) * y[i + 1] + (t3 - t2) * h[i] * m[i + 1])
        return float(r) if r.ndim == 0 else r

    return f


def catmull(pts, per=6, closed=False):
    """Centripetal Catmull-Rom through points; `per` samples between points."""
    p = np.asarray(pts, float)
    n = len(p)
    out = []
    segs = n if closed else n - 1
    for i in range(segs):
        if closed:
            a, b, c, d = p[(i - 1) % n], p[i], p[(i + 1) % n], p[(i + 2) % n]
        else:
            b, c = p[i], p[i + 1]
            a = p[i - 1] if i > 0 else 2 * b - c
            d = p[i + 2] if i + 2 < n else 2 * c - b
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(b - a) ** 0.5, 1e-6)
        t2 = t1 + max(np.linalg.norm(c - b) ** 0.5, 1e-6)
        t3 = t2 + max(np.linalg.norm(d - c) ** 0.5, 1e-6)
        for k in range(per):
            t = t1 + (t2 - t1) * k / per
            a1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
            a2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
            a3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    if not closed:
        out.append(p[-1])
    return np.array(out)


def fillet(pts, r, seg=4, closed=False):
    """Round the corners of a polyline. r is a number or one radius per point."""
    p = np.asarray(pts, float)
    n = len(p)
    rs = [r] * n if np.isscalar(r) else list(r)
    out = []
    for i in range(n):
        if not closed and i in (0, n - 1):
            out.append(p[i])
            continue
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if rs[i] <= 1e-6 or lu < 1e-9 or lv < 1e-9:
            out.append(b)
            continue
        u, v = u / lu, v / lv
        cosang = float(np.clip(np.dot(u, v), -1, 1))
        half = math.acos(cosang) / 2
        if half > PI / 2 - 0.01:
            out.append(b)
            continue
        cut = min(rs[i] / math.tan(half), lu * 0.49, lv * 0.49)
        rr = cut * math.tan(half)
        bis = unit(u + v)
        cen = b + bis * (rr / math.sin(half))
        s, e = b + u * cut - cen, b + v * cut - cen
        ang = PI - 2 * half
        k = max(1, int(round(seg)))
        so = math.sin(ang)
        for q in range(k + 1):
            t = q / k
            out.append(cen + (math.sin((1 - t) * ang) * s + math.sin(t * ang) * e) / so)
    return np.array(out)


def resample(path, step, closed=False):
    p = np.asarray(path, float)
    if closed:
        p = np.vstack([p, p[:1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = max(2, int(round(d[-1] / step)) + 1)
    s = np.linspace(0, d[-1], n)
    q = np.stack([np.interp(s, d, p[:, i]) for i in range(p.shape[1])], 1)
    return q[:-1] if closed else q


def simplify(path, tol, closed=False):
    """Douglas-Peucker; returns the kept indices."""
    p = np.asarray(path, float)
    n = len(p)
    if n < 4:
        return list(range(n))

    def dp(a, b, keep):
        stack = [(a, b)]
        while stack:
            i, j = stack.pop()
            if j - i < 2:
                continue
            q = p[i + 1:j]
            ab = p[j] - p[i]
            l2 = float(np.dot(ab, ab))
            t = np.clip(((q - p[i]) @ ab) / l2, 0, 1) if l2 > 1e-14 else np.zeros(len(q))
            d = np.linalg.norm(q - (p[i] + t[:, None] * ab), axis=1)
            k = int(np.argmax(d))
            if d[k] > tol:
                keep.add(i + 1 + k)
                stack.append((i, i + 1 + k))
                stack.append((i + 1 + k, j))

    keep = {0, n - 1}
    if closed:
        far = int(np.argmax(np.linalg.norm(p - p[0], axis=1)))
        keep = {0, far}
        dp(0, far, keep)
        p = np.vstack([p, p[:1]])
        dp(far, n, keep)
        keep.discard(n)
    else:
        dp(0, n - 1, keep)
    return sorted(keep)


# --------------------------------------------------------------------------
# Geo
# --------------------------------------------------------------------------
class Geo:
    __slots__ = ("v", "f", "m", "a", "w", "n")

    def __init__(self, v=None, f=None, mat="metal", ang=46.0, wear=1.0):
        self.v = np.zeros((0, 3)) if v is None else np.asarray(v, float).reshape(-1, 3)
        self.f = [] if f is None else [tuple(int(i) for i in q) for q in f]
        k = len(self.f)
        self.m = [mat] * k
        self.a = [ang] * k
        self.w = [wear] * k
        self.n = [None] * k

    # -- attributes
    def mat(self, name):
        self.m = [name] * len(self.f)
        return self

    def ang(self, a):
        self.a = [a] * len(self.f)
        return self

    def wear(self, w):
        self.w = [w] * len(self.f)
        return self

    # -- transforms (return copies)
    def copy(self):
        g = Geo()
        g.v = self.v.copy()
        g.f, g.m, g.a, g.w, g.n = list(self.f), list(self.m), list(self.a), list(self.w), list(self.n)
        return g

    def xf(self, *mats):
        m = np.eye(4)
        for q in mats:
            m = m @ np.asarray(q, float)
        g = self.copy()
        a = m[:3, :3]
        g.v = self.v @ a.T + m[:3, 3]
        flip = np.linalg.det(a) < 0
        if flip:
            g.f = [q[::-1] for q in g.f]
        if any(q is not None for q in g.n):
            it = np.linalg.inv(a).T
            g.n = [None if q is None else unit(q @ it.T)[::-1 if flip else 1] for q in g.n]
        return g

    def move(self, x=0.0, y=0.0, z=0.0):
        return self.xf(T(x, y, z))

    def rot(self, axis, deg):
        return self.xf(R(axis, deg))

    def scale(self, x, y=None, z=None):
        return self.xf(S(x, y, z))

    def mirror(self, axis="x"):
        s = [1, 1, 1]
        s["xyz".index(axis)] = -1
        return self.xf(S(*s))

    def both(self, axis="x"):
        return join(self, self.mirror(axis))

    def warp(self, fn):
        g = self.copy()
        g.v = np.asarray(fn(g.v.copy()), float)
        return g

    # -- queries
    def tris(self):
        return sum(len(q) - 2 for q in self.f)

    def bounds(self):
        return self.v.min(0), self.v.max(0)

    def normals(self):
        """Unit normal and area of every face (Newell)."""
        if not self.f:
            return np.zeros((0, 3)), np.zeros(0)
        cnt = np.array([len(q) for q in self.f])
        idx = np.fromiter((i for q in self.f for i in q), int, cnt.sum())
        start = np.r_[0, np.cumsum(cnt)[:-1]]
        nxt = np.arange(cnt.sum()) + 1
        nxt[start + cnt - 1] = start
        a, b = self.v[idx], self.v[idx[nxt]]
        c = np.cross(a, b)
        s = np.add.reduceat(c, start, axis=0)
        ln = np.linalg.norm(s, axis=1)
        return s / np.where(ln < 1e-14, 1, ln)[:, None], ln / 2

    def vnormals(self):
        fn, ar = self.normals()
        vn = np.zeros_like(self.v)
        cnt = np.array([len(q) for q in self.f])
        idx = np.fromiter((i for q in self.f for i in q), int, cnt.sum())
        np.add.at(vn, idx, np.repeat(fn * ar[:, None], cnt, axis=0))
        return unit(vn)

    def weld(self, eps=1e-5):
        if not len(self.v):
            return self
        key = np.round(self.v / eps).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        g = Geo()
        g.v = self.v[first]
        for q, m, a, w, n in zip(self.f, self.m, self.a, self.w, self.n):
            r = [int(inv[i]) for i in q]
            keep = [k for k in range(len(r)) if r[k] != r[k - 1]]
            if len(keep) < 3 or len({r[k] for k in keep}) != len(keep):
                if len({r[k] for k in keep}) < 3:
                    continue
            g.f.append(tuple(r[k] for k in keep))
            g.m.append(m)
            g.a.append(a)
            g.w.append(w)
            g.n.append(None if n is None else n[keep])
        return g

    def clean(self, eps=1e-10):
        """Drop unusable faces and unused vertices."""
        _, ar = self.normals()
        ok = [k for k, q in enumerate(self.f) if ar[k] > eps and len(set(q)) == len(q) and len(q) > 2]
        used = sorted({i for k in ok for i in self.f[k]})
        mp = {o: i for i, o in enumerate(used)}
        g = Geo()
        g.v = self.v[used]
        g.f = [tuple(mp[i] for i in self.f[k]) for k in ok]
        g.m = [self.m[k] for k in ok]
        g.a = [self.a[k] for k in ok]
        g.w = [self.w[k] for k in ok]
        g.n = [self.n[k] for k in ok]
        return g

    def filter(self, keep):
        """Keep faces where keep(centre, normal) is true."""
        fn, _ = self.normals()
        g = Geo()
        g.v = self.v
        for k, q in enumerate(self.f):
            if keep(self.v[list(q)].mean(0), fn[k]):
                g.f.append(q)
                g.m.append(self.m[k])
                g.a.append(self.a[k])
                g.w.append(self.w[k])
                g.n.append(self.n[k])
        return g.clean(0)


def join(*geos):
    flat = []
    for g in geos:
        if g is None:
            continue
        flat.extend(g) if isinstance(g, (list, tuple)) else flat.append(g)
    out = Geo()
    vs, off = [], 0
    for g in flat:
        if g is None or not g.f:
            continue
        vs.append(g.v)
        out.f.extend(tuple(i + off for i in q) for q in g.f)
        out.m.extend(g.m)
        out.a.extend(g.a)
        out.w.extend(g.w)
        out.n.extend(g.n)
        off += len(g.v)
    out.v = np.vstack(vs) if vs else np.zeros((0, 3))
    return out


# --------------------------------------------------------------------------
# bmesh / bpy round trips
# --------------------------------------------------------------------------
class _Attr:
    """Interned per-face attributes so they survive bmesh and modifiers."""

    def __init__(self):
        self.table, self.index = [], {}

    def put(self, m, a, w):
        k = (m, a, w)
        if k not in self.index:
            self.index[k] = len(self.table)
            self.table.append(k)
        return self.index[k]


ATTR = _Attr()


def to_bm(geo):
    bm = bmesh.new()
    lay = bm.faces.layers.int.new("att")
    vs = [bm.verts.new(p) for p in geo.v]
    for q, m, a, w in zip(geo.f, geo.m, geo.a, geo.w):
        try:
            f = bm.faces.new([vs[i] for i in q])
        except ValueError:
            continue
        f[lay] = ATTR.put(m, a, w)
    bm.normal_update()
    return bm


def from_bm(bm, free=True):
    lay = bm.faces.layers.int.get("att")
    bm.verts.index_update()
    g = Geo()
    g.v = np.array([v.co[:] for v in bm.verts], float).reshape(-1, 3)
    for f in bm.faces:
        g.f.append(tuple(v.index for v in f.verts))
        m, a, w = ATTR.table[f[lay]] if lay else ("metal", 46.0, 1.0)
        g.m.append(m)
        g.a.append(a)
        g.w.append(w)
        g.n.append(None)
    if free:
        bm.free()
    return g


def _to_object(geo, name="tmp"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in geo.v], [], geo.f)
    att = me.attributes.new("att", "INT", "FACE")
    att.data.foreach_set("value", [ATTR.put(m, a, w) for m, a, w in zip(geo.m, geo.a, geo.w)])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _from_mesh(me):
    g = Geo()
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    g.v = co.reshape(-1, 3)
    np_ = len(me.polygons)
    st, tot = np.empty(np_, int), np.empty(np_, int)
    me.polygons.foreach_get("loop_start", st)
    me.polygons.foreach_get("loop_total", tot)
    li = np.empty(len(me.loops), int)
    me.loops.foreach_get("vertex_index", li)
    at = np.zeros(np_, int)
    if "att" in me.attributes:
        me.attributes["att"].data.foreach_get("value", at)
    li = li.tolist()
    for s, t, k in zip(st.tolist(), tot.tolist(), at.tolist()):
        g.f.append(tuple(li[s:s + t]))
        m, a, w = ATTR.table[k]
        g.m.append(m)
        g.a.append(a)
        g.w.append(w)
        g.n.append(None)
    return g


def _evaluated(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    g = _from_mesh(me)
    ev.to_mesh_clear()
    return g


def _drop(*obs):
    for ob in obs:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)


def bevel(geo, w, seg=2, ang=30.0, prof=0.5, where=None, clamp=True):
    """Bevel every edge sharper than ang degrees (optionally filtered)."""
    bm = to_bm(geo)
    lim = rad(ang)
    es = []
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > lim:
            if where is None or where(np.array(e.verts[0].co), np.array(e.verts[1].co)):
                es.append(e)
    if es:
        bmesh.ops.bevel(bm, geom=es, offset=w, offset_type="OFFSET", segments=seg, profile=prof,
                        affect="EDGES", clamp_overlap=clamp, loop_slide=True, material=-1)
    return from_bm(bm)


def subd(geo, level=2, creases=(), mirror=False):
    """Catmull-Clark on the limit surface. creases: (vert a, vert b, weight)."""
    ob = _to_object(geo)
    me = ob.data
    if creases:
        look = {}
        for e in me.edges:
            a, b = e.vertices
            look[(min(a, b), max(a, b))] = e.index
        cr = np.zeros(len(me.edges))
        for a, b, w in creases:
            i = look.get((min(a, b), max(a, b)))
            if i is not None:
                cr[i] = max(cr[i], w)
        at = me.attributes.new("crease_edge", "FLOAT", "EDGE")
        at.data.foreach_set("value", cr)
    if mirror:
        mm = ob.modifiers.new("mirror", "MIRROR")
        mm.use_axis = (True, False, False)
        mm.use_clip = True
        mm.merge_threshold = 1e-4
    md = ob.modifiers.new("subd", "SUBSURF")
    md.levels = md.render_levels = level
    md.boundary_smooth = "PRESERVE_CORNERS"
    md.uv_smooth = "NONE"
    g = _evaluated(ob)
    _drop(ob)
    return g


def boolean(a, b, op="DIFFERENCE", solver="EXACT"):
    oa, ob = _to_object(a, "a"), _to_object(b, "b")
    md = oa.modifiers.new("b", "BOOLEAN")
    md.operation, md.solver, md.object = op, solver, ob
    if solver == "EXACT":
        md.use_hole_tolerant = True
    g = _evaluated(oa)
    _drop(oa, ob)
    return g


def decimate(geo, ratio=0.5, angle=None):
    ob = _to_object(geo)
    md = ob.modifiers.new("d", "DECIMATE")
    if angle is None:
        md.decimate_type, md.ratio = "COLLAPSE", ratio
        md.use_collapse_triangulate = True
    else:
        md.decimate_type, md.angle_limit = "DISSOLVE", rad(angle)
    g = _evaluated(ob)
    _drop(ob)
    return g


# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------
def box(sx, sy, sz, b=0.0, seg=2, mat="metal", at=(0, 0, 0), wear=1.0):
    x, y, z = sx / 2, sy / 2, sz / 2
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    g = Geo(v, f, mat, wear=wear)
    if b > 0:
        g = bevel(g, min(b, 0.49 * min(sx, sy, sz)), seg)
    g.v = g.v + np.asarray(at, float)
    return g


def lathe(prof, n=16, mat="metal", closed=False, caps=(True, True), ang=46.0, arc=TAU, start=0.0, wear=1.0):
    """Spin an (r, z) profile about Z. Counter-clockwise in (r, z) faces out."""
    pr = [(max(0.0, float(r)), float(z)) for r, z in prof]
    k = len(pr)
    full = arc > TAU - 1e-6
    cols = n if full else n + 1
    v, ids = [], []
    for r, z in pr:
        if r < 1e-7 and full:
            v.append((0, 0, z))
            ids.append([len(v) - 1] * cols)
        else:
            row = []
            for i in range(cols):
                a = start + arc * i / n
                v.append((r * math.cos(a), r * math.sin(a), z))
                row.append(len(v) - 1)
            ids.append(row)
    f = []
    for j in range(k if closed else k - 1):
        a, b = ids[j], ids[(j + 1) % k]
        for i in range(n):
            i2 = (i + 1) % cols
            q = []
            for t in (a[i], a[i2], b[i2], b[i]):
                if t not in q:
                    q.append(t)
            if len(q) > 2:
                f.append(q)
    if full and not closed:
        if caps[0] and pr[0][0] > 1e-7:
            f.append(ids[0][::-1])
        if caps[1] and pr[-1][0] > 1e-7:
            f.append(ids[-1])
    return Geo(v, f, mat, ang, wear)


def cyl(r, h, n=16, b=0.0, seg=1, mat="metal", r2=None, at=(0, 0, 0), wear=1.0):
    """Cylinder or cone along Z, centred, with optional rounded rims."""
    r2 = r if r2 is None else r2
    z0, z1 = -h / 2, h / 2
    if b <= 0:
        prof = [(r, z0), (r2, z1)]
    else:
        prof = []
        for q in range(seg + 1):
            t = q / seg * PI / 2
            prof.append((r - b + b * math.sin(t), z0 + b - b * math.cos(t)))
        for q in range(seg + 1):
            t = q / seg * PI / 2
            prof.append((r2 - b + b * math.cos(t), z1 - b + b * math.sin(t)))
    g = lathe(prof, n, mat, wear=wear)
    g.v = g.v + np.asarray(at, float)
    return g


def tubering(r_out, r_in, h, n=16, b=0.0, mat="metal", seg=1):
    """Pipe section with walls along Z, centred."""
    z = h / 2
    if b <= 0:
        prof = [(r_out, -z), (r_out, z), (r_in, z), (r_in, -z)]
    else:
        prof = [(r_out - b, -z), (r_out, -z + b), (r_out, z - b), (r_out - b, z),
                (r_in + b, z), (r_in, z - b), (r_in, -z + b), (r_in + b, -z)]
    return lathe(prof, n, mat, closed=True)


def ball(r, n=12, m=7, mat="metal"):
    prof = [(r * math.sin(PI * j / m), -r * math.cos(PI * j / m)) for j in range(m + 1)]
    return lathe(prof, n, mat, ang=180)


def torus(r, rr, n=20, m=8, mat="metal", arc=TAU, start=0.0):
    prof = [(r + rr * math.cos(TAU * j / m), rr * math.sin(TAU * j / m)) for j in range(m)]
    g = lathe(prof, n, mat, closed=True, ang=180, arc=arc, start=start)
    return g


def circle(r, n, start=0.0):
    return np.array([(r * math.cos(start + TAU * i / n), r * math.sin(start + TAU * i / n)) for i in range(n)])


def rrect(w, h, r=0.0, seg=2):
    """Rounded rectangle, counter-clockwise, centred."""
    x, y = w / 2, h / 2
    p = [(-x, -y), (x, -y), (x, y), (-x, y)]
    return np.array(p) if r <= 0 else fillet(p, r, seg, closed=True)


def area2(p):
    p = np.asarray(p, float)
    q = np.roll(p, -1, 0)
    return float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() / 2)


def ccw(p):
    p = np.asarray(p, float)
    return p if area2(p) > 0 else p[::-1]


def inset2(poly, d):
    """Offset a counter-clockwise polygon inwards by d."""
    p = np.asarray(poly, float)
    e = unit(np.roll(p, -1, 0) - p)
    n1 = np.stack([-e[:, 1], e[:, 0]], 1)
    n0 = np.roll(n1, 1, 0)
    k = 1 + (n0 * n1).sum(1)
    return p + (n0 + n1) / np.maximum(k, 0.35)[:, None] * d


def frames(P, closed=False, up=(0, 0, 1), normals=None):
    P = np.asarray(P, float)
    n = len(P)
    if closed:
        dn = unit(np.roll(P, -1, 0) - P)
        t0, t1 = np.roll(dn, 1, 0), dn
    else:
        dn = unit(P[1:] - P[:-1])
        t1 = np.vstack([dn, dn[-1:]])
        t0 = np.vstack([dn[:1], dn])
    t = unit(t0 + t1)
    if normals is not None:
        N = np.asarray(normals, float)
        N = np.tile(N, (n, 1)) if N.ndim == 1 else N
        N = unit(N - (N * t).sum(1)[:, None] * t)
    else:
        u = np.asarray(up, float)
        if abs(np.dot(unit(u), t[0])) > 0.97:
            u = np.array((0.0, 1.0, 0.0)) if abs(t[0][1]) < 0.9 else np.array((1.0, 0.0, 0.0))
        cur = unit(u - np.dot(u, t[0]) * t[0])
        N = [cur]
        for i in range(1, n):
            ax = np.cross(t[i - 1], t[i])
            s = np.linalg.norm(ax)
            if s > 1e-9:
                ax = ax / s
                ang = math.atan2(s, float(np.dot(t[i - 1], t[i])))
                c, sn = math.cos(ang), math.sin(ang)
                cur = cur * c + np.cross(ax, cur) * sn + ax * np.dot(ax, cur) * (1 - c)
            cur = unit(cur - np.dot(cur, t[i]) * t[i])
            N.append(cur)
        N = np.array(N)
        if closed:
            # spread the closing twist
            a = N[-1]
            ax = np.cross(t[-1], t[0])
            s = np.linalg.norm(ax)
            if s > 1e-9:
                ax = ax / s
                ang = math.atan2(s, float(np.dot(t[-1], t[0])))
                a = a * math.cos(ang) + np.cross(ax, a) * math.sin(ang) + ax * np.dot(ax, a) * (1 - math.cos(ang))
            tw = math.atan2(float(np.dot(np.cross(a, N[0]), t[0])), float(np.dot(a, N[0])))
            for i in range(n):
                q = tw * i / n
                N[i] = N[i] * math.cos(q) + np.cross(t[i], N[i]) * math.sin(q)
    B = np.cross(t, N)
    return t, N, B, t0, t1


def sweep(path, prof, closed=False, up=(0, 0, 1), normals=None, caps=True, mat="metal", ang=46.0,
          scale=None, prof_closed=True, wear=1.0, mitre=True):
    """Sweep a 2D profile (side, up) along a path. Side is to the right of travel."""
    P = np.asarray(path, float)
    n = len(P)
    pr = np.asarray(prof, float)
    if prof_closed:
        pr = ccw(pr)
    k = len(pr)
    t, N, B, t0, t1 = frames(P, closed, up, normals)
    v = np.empty((n * k, 3))
    for i in range(n):
        q = pr if scale is None else pr * np.asarray(scale[i])
        o = q[:, :1] * B[i] + q[:, 1:2] * N[i]
        if mitre:
            bend = t1[i] - t0[i]
            ln = np.linalg.norm(bend)
            if ln > 1e-4:
                c = bend / ln
                c = unit(c - np.dot(c, t[i]) * t[i])
                ch = max(0.4, float(np.dot(t[i], t1[i])))
                o = o + (o @ c)[:, None] * c * (1 / ch - 1)
        v[i * k:(i + 1) * k] = P[i] + o
    f = []
    for i in range(n if closed else n - 1):
        i2 = (i + 1) % n
        for j in range(k if prof_closed else k - 1):
            j2 = (j + 1) % k
            f.append((i * k + j, i2 * k + j, i2 * k + j2, i * k + j2))
    if caps and not closed and prof_closed:
        f.append(tuple(range(k)))
        f.append(tuple((n - 1) * k + j for j in range(k))[::-1])
    return Geo(v, f, mat, ang, wear)


def moulding(path, normals, prof, closed=False, mat="chrome", ang=60.0, wear=1.0, caps=True):
    """Trim strip on a surface: a sweep without the hidden underside."""
    pr = np.asarray(prof, float)
    if area2(pr) < 0:
        pr = pr[::-1]
    # start the open profile at its lowest right-hand point
    n = len(pr)
    gap = max(range(n), key=lambda i: -(pr[i][1] + pr[(i + 1) % n][1]) + 1e-3 * abs(pr[i][0] - pr[(i + 1) % n][0]))
    pr = np.roll(pr, -(gap + 1), 0)
    g = sweep(path, pr, closed=closed, normals=normals, mat=mat, ang=ang, wear=wear, caps=False, prof_closed=False)
    if caps and not closed:
        k, m = len(pr), len(np.asarray(path))
        g.f += [tuple(range(k)), tuple((m - 1) * k + j for j in range(k))[::-1]]
        for a, v in ((g.m, mat), (g.a, 30.0), (g.w, wear), (g.n, None)):
            a += [v, v]
    return g


def tube(path, r, n=8, closed=False, mat="metal", caps=True, ang=180.0, wear=0.25, up=(0, 0, 1), scale=None,
         start=None):
    st = PI / n if start is None else start
    g = sweep(path, circle(r, n, st), closed=closed, up=up, caps=caps, mat=mat, ang=ang, wear=wear, scale=scale)
    if caps and not closed:
        g.a[-1] = g.a[-2] = 30.0
    return g


def rod(p0, p1, r, n=8, mat="metal", r2=None, wear=0.3, b=0.0):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    ln = float(np.linalg.norm(p1 - p0))
    g = cyl(r, ln, n, b=b, r2=r2, mat=mat, wear=wear)
    return g.xf(aim(p1 - p0, at=(p0 + p1) / 2))


def loft(secs, closed=True, caps=(True, True), mat="metal", ang=46.0, wear=1.0):
    """Skin equal-length sections. Each closed section must turn counter-clockwise seen from the end it leaves."""
    s = [np.asarray(q, float) for q in secs]
    k = len(s[0])
    v = np.vstack(s)
    f = []
    for i in range(len(s) - 1):
        for j in range(k if closed else k - 1):
            j2 = (j + 1) % k
            f.append((i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j))
    if closed:
        if caps[0]:
            f.append(tuple(range(k))[::-1])
        if caps[1]:
            f.append(tuple((len(s) - 1) * k + j for j in range(k)))
    g = Geo(v, f, mat, ang, wear)
    # orient outwards using the signed volume when it is a closed body
    if closed and caps[0] and caps[1]:
        fn, ar = g.normals()
        c = np.array([g.v[list(q)].mean(0) for q in g.f])
        if float(((c * fn).sum(1) * ar).sum()) < 0:
            g.f = [q[::-1] for q in g.f]
    return g


def plate(outline, t, b=0.0, holes=(), seg=1, mat="metal", wear=1.0, hole_b=0.0, rim=0.0):
    """Flat plate in XY from z=0 to z=t with bevelled rim and optional holes.

    rim adds a loop that far inside the edge, so that edge wear stays at the edge of a big plate.
    """
    out = ccw(outline)
    k = len(out)
    rings = []
    if b <= 0:
        rings = [(out, 0.0), (out, t)]
    else:
        b = min(b, t * 0.49)
        for q in range(seg + 1):
            a = q / seg * PI / 2
            rings.append((inset2(out, b * (1 - math.sin(a))), b * (1 - math.cos(a))))
        for q in range(seg + 1):
            a = q / seg * PI / 2
            rings.append((inset2(out, b * (1 - math.cos(a))), t - b * (1 - math.sin(a))))
    if rim > 0:
        rings = [(inset2(out, b + rim), 0.0)] + rings + [(inset2(out, b + rim), t)]
    v, f = [], []
    for p, z in rings:
        v.extend((x, y, z) for x, y in p)
    for i in range(len(rings) - 1):
        for j in range(k):
            j2 = (j + 1) % k
            f.append((i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j))
    top0 = (len(rings) - 1) * k
    if not len(holes):
        f.append(tuple(range(k))[::-1])
        f.append(tuple(top0 + j for j in range(k)))
    else:
        loops_b, loops_t = [list(range(k))], [[top0 + j for j in range(k)]]
        for h in holes:
            h = ccw(h)[::-1]
            m = len(h)
            o = len(v)
            v.extend((x, y, 0.0) for x, y in h)
            v.extend((x, y, t) for x, y in h)
            for j in range(m):
                j2 = (j + 1) % m
                f.append((o + j, o + j2, o + m + j2, o + m + j))
            loops_b.append(list(range(o, o + m)))
            loops_t.append(list(range(o + m, o + 2 * m)))
        for loops, up in ((loops_b, False), (loops_t, True)):
            ids = [i for lp in loops for i in lp]
            tri = tessellate_polygon([[Vector((v[i][0], v[i][1], 0.0)) for i in lp] for lp in loops])
            for a, bb, c in tri:
                pa, pb, pc = (np.array(v[ids[q]][:2]) for q in (a, bb, c))
                ar = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pc[0] - pa[0]) * (pb[1] - pa[1])
                if abs(ar) < 1e-12:
                    continue
                q = (ids[a], ids[bb], ids[c])
                f.append(q if (ar > 0) == up else q[::-1])
    return Geo(v, f, mat, 40.0, wear)


def grid(fn, nu, nv, mat="paint", closed_u=False, ang=60.0, wear=1.0):
    """Surface patch from fn(u, v) -> xyz with u, v in 0..1; u x v faces out."""
    cu = nu if closed_u else nu + 1
    v = [fn(i / nu, j / nv) for i in range(cu) for j in range(nv + 1)]
    w = nv + 1
    f = [(i * w + j, ((i + 1) % cu) * w + j, ((i + 1) % cu) * w + j + 1, i * w + j + 1)
         for i in range(nu) for j in range(nv)]
    return Geo(v, f, mat, ang, wear)


def thicken(geo, t, mat=None):
    """Give an open sheet a back side and rim, thickness t behind its normals."""
    vn = geo.vnormals()
    k = len(geo.v)
    back = geo.copy()
    back.v = geo.v - vn * t
    back.f = [q[::-1] for q in geo.f]
    if mat:
        back.m = [mat] * len(back.f)
    g = join(geo, back)
    edges = {}
    for fi, q in enumerate(geo.f):
        for i in range(len(q)):
            a, b = q[i], q[(i + 1) % len(q)]
            edges[(a, b)] = fi
    for (a, b), fi in edges.items():
        if (b, a) not in edges:
            g.f.append((b, a, a + k, b + k))
            g.m.append(geo.m[fi])
            g.a.append(geo.a[fi])
            g.w.append(geo.w[fi])
            g.n.append(None)
    return g


def text(s, size=0.1, depth=0.01, mat="chrome", res=2, bold=0.0, align="CENTER", font=None):
    """Extruded lettering in XY facing +Z, using the font that ships with Blender."""
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = s
    cu.size = size
    cu.extrude = depth / 2
    cu.resolution_u = res
    cu.offset = bold
    cu.align_x = align
    cu.align_y = "CENTER"
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    g = Geo()
    if len(me.vertices):
        g = _from_mesh(me) if "att" in me.attributes else _plain(me)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    g.m = [mat] * len(g.f)
    g.a = [40.0] * len(g.f)
    g.w = [0.4] * len(g.f)
    g = g.weld(1e-6)
    g.v[:, 2] += depth / 2
    return g


def _plain(me):
    g = Geo([v.co[:] for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    return g


# --------------------------------------------------------------------------
# hardware
# --------------------------------------------------------------------------
_cache = {}


def _cached(key, fn):
    if key not in _cache:
        _cache[key] = fn()
    return _cache[key].copy()


def place(geo, at, d=(0, 0, 1), up=(0, 1, 0), spin=0.0):
    """Stand a part that was modelled along +Z on a point, along direction d."""
    return geo.xf(aim(d, up, at), R("z", spin))


def hexbolt(r=0.018, h=None, mat="metal", washer=True):
    h = r * 0.75 if h is None else h

    def make():
        g = lathe([(r, 0), (r, h * 0.72), (r * 0.82, h)], 6, mat, caps=(False, True), ang=35)
        if washer:
            g = join(g.move(z=r * 0.22), lathe([(r * 1.55, 0), (r * 1.5, r * 0.22), (r * 0.9, r * 0.22)], 10, mat,
                                               caps=(False, False), ang=35))
        return g

    return _cached(("hex", r, h, mat, washer), make)


def bolt(r=0.012, h=None, mat="metal"):
    """Plain hexagon for places where nobody looks twice."""
    h = r * 0.8 if h is None else h
    return _cached(("bolt", r, h, mat), lambda: lathe([(r, 0), (r, h)], 6, mat, caps=(False, True), ang=35))


def rivet(r=0.014, mat="metal", n=7):
    return _cached(("riv", r, mat, n), lambda: lathe(
        [(r, 0), (r * 0.92, r * 0.35), (r * 0.5, r * 0.62), (0, r * 0.7)], n, mat, ang=180))


def capscrew(r=0.018, mat="metal", n=10):
    """Socket cap screw, the one every RC car is full of."""
    def make():
        h = r * 1.1
        s = r * 0.52
        body = lathe([(r, 0), (r, h * 0.85), (r * 0.86, h), (s * 1.12, h)], n, mat, caps=(False, False), ang=35)
        sock = lathe([(s * 1.12, h), (s, h * 0.45), (0, h * 0.45)], 6 if n == 6 else n, mat, caps=(False, False), ang=35)
        return join(body, sock)

    return _cached(("cap", r, mat, n), make)


def spring(p0, p1, r, wire, turns=6.0, n=11, m=5, mat="metal"):
    """Coil spring with closed ground ends between two points."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    ln = float(np.linalg.norm(p1 - p0))
    tot = turns + 1.2
    k = int(tot * n)
    pts = []
    for i in range(k + 1):
        t = i / k * tot
        if t < 0.6:
            z = 0.0 + wire * t / 0.6
        elif t > tot - 0.6:
            z = ln - wire * (tot - t) / 0.6
        else:
            z = lerp(wire, ln - wire, (t - 0.6) / (tot - 1.2))
        a = t * TAU
        pts.append((r * math.cos(a), r * math.sin(a), z))
    g = tube(pts, wire, m, mat=mat, wear=0.15)
    return g.xf(aim(p1 - p0, at=p0))


def helix(p0, p1, r, wire, turns, n=10, m=5, mat="metal"):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    ln = float(np.linalg.norm(p1 - p0))
    k = int(turns * n)
    pts = [(r * math.cos(i / n * TAU), r * math.sin(i / n * TAU), ln * i / k) for i in range(k + 1)]
    return tube(pts, wire, m, mat=mat, wear=0.15).xf(aim(p1 - p0, at=p0))


def coilover(top, bot, r=0.05, mat_body="metal", mat_spring="accent", turns=5.0, n=9, fwd=(0, 1, 0), wire=None, m=4):
    """RC shock: threaded body, collar, coil spring, shaft and rod ends."""
    top, bot = np.asarray(top, float), np.asarray(bot, float)
    d = unit(bot - top)
    ln = float(np.linalg.norm(bot - top))
    wire = r * 0.2 if wire is None else wire
    P = lambda t: top + d * (ln * t)
    side = unit(np.cross(d, unit(fwd)))
    ax = np.cross(side, d)
    no = (False, False)
    g = join(
        lathe([(r * 0.40, ln * 0.02), (r * 0.74, ln * 0.03), (r * 0.74, ln * 0.09), (r * 0.6, ln * 0.10), (r * 0.6, ln * 0.5),
               (0, ln * 0.54)], n, mat_body, caps=no),
        lathe([(r * 0.6, ln * 0.15), (r * 1.2, ln * 0.15), (r * 1.2, ln * 0.195), (r * 0.6, ln * 0.195)], n, mat_body, caps=no),
        lathe([(r * 0.2, ln * 0.5), (r * 0.2, ln * 0.9)], 6, "chrome", caps=no, ang=180),
        lathe([(r * 0.3, ln * 0.855), (r * 1.18, ln * 0.86), (r * 1.1, ln * 0.895), (r * 0.4, ln * 0.93)], n, "plastic", caps=no),
    ).xf(aim(d, ax, top))
    g = join(g, spring(P(0.2), P(0.855), r, wire, turns, n, m, mat_spring))
    for p, q in ((top, 1), (bot, -1)):
        eye = lathe([(r * 0.24, -r * 0.4), (r * 0.52, -r * 0.4), (r * 0.52, r * 0.4), (r * 0.24, r * 0.4)], 8, "plastic")
        g = join(g, eye.xf(aim(ax, d, p)))
        g = join(g, rod(p + d * q * r * 0.4, p + d * q * r * 1.0, r * 0.3, 6, "plastic"))
    return g


def bodyclip(size=0.09, mat="chrome", m=4):
    """R-clip that holds an RC body shell on its posts; lies in XY, pin along +X."""
    s = size
    pts = [(-0.85 * s, 0.0, 0), (0.45 * s, 0.0, 0), (0.74 * s, 0.1 * s, 0), (0.74 * s, 0.3 * s, 0), (0.45 * s, 0.4 * s, 0),
           (0.22 * s, 0.24 * s, 0), (0.0, 0.1 * s, 0), (-0.3 * s, 0.17 * s, 0), (-0.8 * s, 0.24 * s, 0)]
    p = catmull(pts[1:6], 2)
    return tube(np.vstack([pts[:1], p, pts[6:]]), s * 0.05, m, mat=mat, wear=0.2)


def bodypost(z0, z1, r=0.024, clip=0.12, mat="plastic", spin=20.0):
    """Body post sticking through the shell with a clip, base at z0, shell at z1 (local)."""
    no = (False, False)
    return join(
        lathe([(r * 1.35, z0), (r * 1.35, z1 - 0.03)], 6, mat, caps=no),
        lathe([(r, z1 - 0.012), (r, z1 + r * 2.5), (r * 0.7, z1 + r * 3.1), (0, z1 + r * 3.1)], 8, mat, caps=no),
        lathe([(r * 2.5, z1), (r * 2.45, z1 + 0.008), (r * 1.02, z1 + 0.012)], 12, mat, caps=no),
        bodyclip(clip).xf(T(0, 0, z1 + r * 1.6), R("z", spin), T(-clip * 0.05, 0, 0)),
    )


def ballend(r=0.028, mat="plastic"):
    return _cached(("ballend", r, mat), lambda: join(
        lathe([(r, -r * 0.45), (r, r * 0.45)], 7, mat),
        lathe([(r * 0.6, r * 0.42), (r * 0.42, r * 0.85), (0, r * 0.98)], 6, "chrome", caps=(False, False), ang=180)))


def turnbuckle(p0, p1, r=0.014, end=0.03, axis=(0, 1, 0), mat="metal", mat_end="plastic"):
    """Adjustable link with ball cups at both ends."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = unit(p1 - p0)
    ln = np.linalg.norm(p1 - p0)
    mid = (p0 + p1) / 2
    tubeonly = lambda a, b, ra, rb, m: lathe([(ra, 0), (rb, float(np.linalg.norm(b - a)))], 6, m, caps=(False, False),
                                             ang=180, wear=0.2).xf(aim(b - a, at=a))
    g = [tubeonly(p0 + d * end, p1 - d * end, r, r, mat),
         place(lathe([(r * 1.6, -ln * 0.06), (r * 1.6, ln * 0.06)], 6, mat, ang=35), mid, d)]
    for p, q in ((p0, d), (p1, -d)):
        g.append(tubeonly(p + q * end * 0.6, p + q * (end + ln * 0.16), r * 1.65, r * 1.35, mat_end))
        g.append(place(ballend(end, mat_end), p, axis))
    return join(g)


def weld_bead(path, r=0.01, seed=0, mat="metal", m=4, step=2.6):
    """Lumpy weld run along a path."""
    rnd = random.Random(seed)
    p = resample(path, r * step)
    sc = [rnd.uniform(0.7, 1.3) for _ in p]
    return tube(p, r, m, mat=mat, scale=sc, wear=0.4)


def chain(path, link=0.07, wire=0.011, mat="metal", n=8, m=4):
    """Chain along a path; links alternate by 90 degrees."""
    pitch = link - wire * 2.2
    p = resample(path, pitch)
    lw = link * 0.62
    a = link / 2 - lw / 2
    prof = []
    for i in range(n):
        t = TAU * i / n
        x = math.cos(t) * (lw / 2 - wire)
        y = math.sin(t) * (lw / 2 - wire) + (a if math.sin(t) > 0 else -a)
        prof.append((x, y, 0))
    one = tube(prof, wire, m, closed=True, mat=mat, wear=0.5)
    out = []
    for i in range(len(p) - 1):
        d = p[i + 1] - p[i]
        mid = (p[i] + p[i + 1]) / 2
        z = unit(d)
        m4 = aim(z, (0, 0, 1) if abs(z[2]) < 0.9 else (0, 1, 0), mid) @ R("z", 90 * (i % 2) + 8 * ((i * 7) % 3 - 1)) @ R("x", 90)
        out.append(one.xf(m4))
    return join(out)


def cable(pts, r=0.012, n=6, per=6, mat="rubber", closed=False):
    return tube(catmull(pts, per, closed), r, n, mat=mat, closed=closed, wear=0.05)


def sag(p0, p1, drop, n=8):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t = np.linspace(0, 1, n + 1)[:, None]
    p = p0 + (p1 - p0) * t
    p[:, 2] -= (4 * t * (1 - t) * drop)[:, 0]
    return p


# --------------------------------------------------------------------------
# implicit curves (negative inside)
# --------------------------------------------------------------------------
def sd_poly(P, poly):
    P = np.asarray(P, float)
    a = np.asarray(poly, float)
    b = np.roll(a, -1, 0)
    e = b - a
    w = P[:, None, :] - a[None]
    t = np.clip((w * e).sum(2) / np.maximum((e * e).sum(1), 1e-14), 0, 1)
    d = np.linalg.norm(w - t[..., None] * e, axis=2).min(1)
    c1 = P[:, None, 1] >= a[None, :, 1]
    c2 = P[:, None, 1] < b[None, :, 1]
    cr = e[None, :, 0] * w[..., 1] - e[None, :, 1] * w[..., 0]
    wind = (c1 & c2 & (cr > 0)).sum(1) - (~c1 & ~c2 & (cr < 0)).sum(1)
    return np.where(wind != 0, -d, d)


def sd_circle(P, c, r):
    return np.linalg.norm(np.asarray(P, float) - np.asarray(c, float), axis=1) - r


def sd_box(P, c, hx, hy, r=0.0):
    q = np.abs(np.asarray(P, float) - np.asarray(c, float)) - np.array((hx - r, hy - r))
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


# --------------------------------------------------------------------------
# surfaces
# --------------------------------------------------------------------------
class Ref:
    """Fine copy of a surface used for positions and shading."""

    def __init__(self, geo):
        self.v = geo.v
        self.vn = geo.vnormals()
        tr = []
        for q in geo.f:
            for i in range(1, len(q) - 1):
                tr.append((q[0], q[i], q[i + 1]))
        self.t = tr
        self.bvh = BVHTree.FromPolygons([tuple(p) for p in geo.v], tr, all_triangles=True)

    def _nrm(self, p, i):
        a, b, c = self.t[i]
        A, B, C = self.v[a], self.v[b], self.v[c]
        e0, e1, e2 = B - A, C - A, p - A
        d00, d01, d11 = e0 @ e0, e0 @ e1, e1 @ e1
        d20, d21 = e2 @ e0, e2 @ e1
        den = d00 * d11 - d01 * d01
        if abs(den) < 1e-18:
            return unit(self.vn[a])
        v = min(1, max(0, (d11 * d20 - d01 * d21) / den))
        w = min(1, max(0, (d00 * d21 - d01 * d20) / den))
        u = max(0, 1 - v - w)
        return unit(self.vn[a] * u + self.vn[b] * v + self.vn[c] * w)

    def near(self, p):
        """Closest point and smooth normal."""
        loc, _, i, _ = self.bvh.find_nearest(Vector(p))
        loc = np.array(loc)
        return loc, self._nrm(loc, i)

    def normals(self, pts):
        return np.array([self.near(p)[1] for p in pts])

    def ray(self, o, d):
        """First hit from o along d: point and smooth normal, or None."""
        h = self.bvh.ray_cast(Vector(o), Vector(d).normalized())
        if h[0] is None:
            return None
        p = np.array(h[0])
        return p, self._nrm(p, h[2])

    def side(self, y, z, sx=1):
        """Point on the flank seen from the side."""
        return self.ray((sx * 5.0, y, z), (-sx, 0, 0))

    def top(self, x, y):
        return self.ray((x, y, 8.0), (0, 0, -1))

    def front(self, x, z):
        return self.ray((x, 8.0, z), (0, -1, 0))

    def rear(self, x, z):
        return self.ray((x, -8.0, z), (0, 1, 0))

    def path(self, pts, how):
        """Drop a list of 2D points on the surface; how is side, top, front or rear."""
        out, nr = [], []
        for a, b in pts:
            h = getattr(self, how)(a, b)
            if h is not None:
                out.append(h[0])
                nr.append(h[1])
        return np.array(out), np.array(nr)


def ringcap(rings, nx, ny, cap, creases=()):
    """Half-body control cage: rings around the car plus a top grid.

    rings[k][c]: c runs from the front centre line to the corner (nx), along the
    flank (ny) and back to the rear centre line (nx). cap[i][j]: i outwards from
    the centre line, j front to rear; its border is taken from the last ring.
    creases: ("ring", k, w), ("col", c, w), ("capi", i, w), ("capj", j, w) with an
    optional range of columns or rows as a fourth item.
    """
    rings = np.asarray(rings, float)
    nk, nc = rings.shape[:2]
    assert nc == 2 * nx + ny + 1, (nc, nx, ny)
    v = [tuple(p) for p in rings.reshape(-1, 3)]
    rid = lambda k, c: k * nc + c
    cid = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            if j == 0:
                cid[i, j] = rid(nk - 1, i)
            elif i == nx:
                cid[i, j] = rid(nk - 1, nx + j)
            elif j == ny:
                cid[i, j] = rid(nk - 1, nx + ny + nx - i)
            else:
                cid[i, j] = len(v)
                v.append(tuple(cap[i][j]))
    f = []
    for k in range(nk - 1):
        for c in range(nc - 1):
            f.append((rid(k, c), rid(k + 1, c), rid(k + 1, c + 1), rid(k, c + 1)))
    if cap is not None:
        for i in range(nx):
            for j in range(ny):
                f.append((cid[i, j], cid[i, j + 1], cid[i + 1, j + 1], cid[i + 1, j]))
    cr = []
    for item in creases:
        kind, q, w = item[:3]
        lo, hi = item[3] if len(item) > 3 else (0, 10 ** 6)
        if kind == "ring":
            cr += [(rid(q, c), rid(q, c + 1), w) for c in range(max(lo, 0), min(hi, nc - 1))]
        elif kind == "col":
            cr += [(rid(k, q), rid(k + 1, q), w) for k in range(max(lo, 0), min(hi, nk - 1))]
        elif kind == "capi":
            cr += [(cid[q, j], cid[q, j + 1], w) for j in range(max(lo, 0), min(hi, ny))]
        elif kind == "capj":
            cr += [(cid[i, q], cid[i + 1, q], w) for i in range(max(lo, 0), min(hi, nx))]
    return Geo(v, f, "paint", 60.0, 0.3), cr


def coons(front, side, rear, nx, ny, crown=None):
    """Fill the cap grid from its border (centre line comes from front/rear ends)."""
    front, side, rear = (np.asarray(q, float) for q in (front, side, rear))
    cap = np.zeros((nx + 1, ny + 1, 3))
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, t = i / nx, j / ny
            a = lerp(front[i], rear[i], t)
            su = side[j]
            base = lerp(front[nx], rear[nx], t)
            p = a + (su - base) * u
            p[0] = a[0] * 0 + side[j][0] * (front[i][0] / max(front[nx][0], 1e-9))
            cap[i, j] = p
    if crown is not None:
        for i in range(nx + 1):
            for j in range(ny + 1):
                cap[i, j, 2] += crown(i / nx, j / ny)
    return cap


def order_chains(edges):
    """Sort loose bmesh edges into vertex chains; returns [(verts, closed)]."""
    adj = {}
    for e in edges:
        a, b = e.verts
        adj.setdefault(a, []).append((b, e))
        adj.setdefault(b, []).append((a, e))
    left = set(edges)
    out = []
    starts = [v for v, q in adj.items() if len(q) != 2]
    for s in starts + list(adj):
        while True:
            nxt = [(b, e) for b, e in adj[s] if e in left]
            if not nxt:
                break
            ch = [s]
            cur = s
            b, e = nxt[0]
            while True:
                left.discard(e)
                ch.append(b)
                cur = b
                if cur is s or len(adj[cur]) != 2:
                    break
                c = [(q, k) for q, k in adj[cur] if k in left]
                if not c:
                    break
                b, e = c[0]
            if ch[-1] is ch[0]:
                out.append((ch[:-1], True))
            else:
                out.append((ch, False))
            if s not in starts:
                break
    return out


class Chain:
    """An ordered curve on a surface: points, normals and the direction into the cut-out."""

    def __init__(self, p, n, inward, closed):
        self.p, self.n, self.i, self.closed = p, n, inward, closed

    def thin(self, tol=0.0015):
        k = simplify(self.p, tol, self.closed)
        return Chain(self.p[k], self.n[k], self.i[k], self.closed)

    def strip(self, prof, mat="chrome", tol=0.003, lift=0.0, ang=60.0, wear=1.0, caps=True):
        """Moulding along the curve. Profile is (into the cut-out, off the surface), open at the bottom."""
        c = self.thin(tol)
        t, N, B, _, _ = frames(c.p, c.closed, normals=c.n)
        sg = np.sign((B * c.i).sum(1).mean())
        pr = np.asarray(prof, float).copy()
        pr[:, 0] *= sg
        return moulding(c.p + c.n * lift, c.n, pr, c.closed, mat, ang, wear, caps)

    def split(self, keep):
        """Pieces of the curve where keep(point) holds."""
        m = [bool(keep(q)) for q in self.p]
        n = len(m)
        if all(m):
            return [self]
        out, run = [], []
        order = list(range(n))
        if self.closed:
            s = m.index(False)
            order = [(s + k) % n for k in range(n)]
        for k in order:
            if m[k]:
                run.append(k)
            elif run:
                out.append(run)
                run = []
        if run:
            out.append(run)
        return [Chain(self.p[r], self.n[r], self.i[r], False) for r in out if len(r) > 1]


class Surf:
    """Editable half surface that remembers the shape it was cut from."""

    def __init__(self, geo, ref, half=True):
        self.ref = ref
        self.half = half
        self.base = geo
        self.bm = to_bm(geo)
        self.on = self.bm.faces.layers.int.new("on")
        self.tag = self.bm.faces.layers.int.new("tag")
        self.side = self.bm.faces.layers.int.new("side")
        self.att = self.bm.faces.layers.int.get("att")
        for f in self.bm.faces:
            f[self.on] = 1
        self.extra = []  # (geo with analytic normals)
        self.free = self.bm.edges.layers.int.new("free")
        self.org = self.bm.verts.layers.float_vector.new("org")
        self.moved = self.bm.verts.layers.int.new("moved")
        for e in self.bm.edges:
            if e.is_boundary and not (half and max(abs(v.co.x) for v in e.verts) < 1e-6):
                e[self.free] = 1

    def faces(self, where=None):
        if where is None:
            return list(self.bm.faces)
        self.bm.normal_update()
        return [f for f in self.bm.faces if where(np.array(f.calc_center_median()), np.array(f.normal))]

    def _snap_to_ref(self, p):
        q, _ = self.ref.near(p)
        if self.half and abs(p[0]) < 1e-6:
            q[0] = 0.0
        return q

    def cut(self, fn, where=None, snap=0.22, faces=None):
        """Insert the curve fn = 0. Returns (inside faces, outside faces, curve edges)."""
        bm = self.bm
        fs = dict.fromkeys(self.faces(where) if faces is None else faces)  # not sets: their order changes from run to run
        vs = list(dict.fromkeys(v for f in fs for v in f.verts))
        bm.verts.index_update()
        co = np.array([v.co[:] for v in vs])
        d = np.asarray(fn(co), float)
        d[np.abs(d) < 1e-7] = 0.0
        dv = dict(zip(vs, d.tolist()))
        rim = {v for v in vs if any(f not in fs for f in v.link_faces)}
        es = list(dict.fromkeys(e for f in fs for e in f.edges))

        def roots(pairs):
            a = np.array([p.co[:] for p, _ in pairs])
            b = np.array([q.co[:] for _, q in pairs])
            fa = np.array([dv[p] for p, _ in pairs])
            fb = np.array([dv[q] for _, q in pairs])
            lo, hi = np.zeros(len(pairs)), np.ones(len(pairs))
            t = fa / (fa - fb)
            for it in range(14):
                ft = np.asarray(fn(a + (b - a) * t[:, None]), float)
                same = np.sign(ft) == np.sign(fa)
                lo, hi = np.where(same, t, lo), np.where(same, hi, t)
                t = (lo + hi) / 2 if it % 2 else np.clip(lo + (hi - lo) * 0.5, lo, hi)
            return t, a + (b - a) * t[:, None]

        cross = [(e.verts[0], e.verts[1]) for e in es if dv[e.verts[0]] * dv[e.verts[1]] < 0]
        if cross:
            t, p = roots(cross)
            best = {}
            for (a, b), tt, pp in zip(cross, t, p):
                ln = (a.co - b.co).length
                for v, q in ((a, tt), (b, 1 - tt)):
                    if q < snap and v not in rim:
                        if self.half and abs(v.co.x) < 1e-6 and abs(pp[0]) > 1e-6:
                            continue
                        if v.is_boundary and not (self.half and abs(v.co.x) < 1e-6):
                            continue
                        if v not in best or q * ln < best[v][0]:
                            best[v] = (q * ln, pp)
            for v, (_, pp) in best.items():
                v.co = self._snap_to_ref(pp)
                dv[v] = 0.0
        pairs, eds = [], []
        for e in es:
            a, b = e.verts
            if dv[a] * dv[b] < 0:
                pairs.append((a, b))
                eds.append(e)
        if pairs:
            t, p = roots(pairs)
            for e, (a, b), tt, pp in zip(eds, pairs, t, p):
                _, nv = bmesh.utils.edge_split(e, a, float(np.clip(tt, 0.02, 0.98)))
                nv.co = self._snap_to_ref(pp) if a not in rim or b not in rim else Vector(pp)
                dv[nv] = 0.0
                nv[self.moved] = 0  # the split blends custom data of both ends
        # split faces that still see both signs
        todo = [f for f in fs if f.is_valid]
        done = []
        guard = 0
        while todo and guard < 200000:
            guard += 1
            f = todo.pop()
            lv = [l.vert for l in f.loops]
            sg = [0 if abs(dv.get(v, 1.0)) < 1e-9 else (1 if dv[v] > 0 else -1) for v in lv]
            if not (1 in sg and -1 in sg):
                done.append(f)
                continue
            n = len(lv)
            z = [i for i in range(n) if sg[i] == 0]
            cutp = None
            for i in range(len(z)):
                for j in range(i + 1, len(z)):
                    a, b = z[i], z[j]
                    if (b - a) in (1, n - 1):
                        continue
                    s1 = {sg[k] for k in range(a + 1, b)} - {0}
                    if len(s1) == 1:
                        cutp = (lv[a], lv[b])
                        break
                if cutp:
                    break
            if cutp is None:
                done.append(f)
                continue
            try:
                nf, _ = bmesh.utils.face_split(f, cutp[0], cutp[1])
            except ValueError:
                done.append(f)
                continue
            nf[self.on], nf[self.tag], nf[self.att] = f[self.on], f[self.tag], f[self.att]
            todo += [f, nf]
        inside, outside = [], []
        for f in done:
            s = sum(dv.get(v, 0.0) for v in f.verts)
            (inside if s < 0 else outside).append(f)
        ins = set(inside)
        outs = set(outside)
        curve = []
        for e in dict.fromkeys(e for f in inside for e in f.edges):
            lf = e.link_faces
            if len(lf) == 2 and ((lf[0] in ins) != (lf[1] in ins)) and (lf[0] in outs or lf[1] in outs):
                if abs(dv.get(e.verts[0], 1)) < 1e-6 and abs(dv.get(e.verts[1], 1)) < 1e-6:
                    curve.append(e)
        return inside, outside, self._refine(curve, fn)

    def _refine(self, curve, fn, tol=0.0011, depth=3, minlen=0.014):
        """Bend the inserted curve into tight corners the mesh was too coarse for."""
        for _ in range(depth):
            if not curve:
                break
            a = np.array([e.verts[0].co[:] for e in curve])
            b = np.array([e.verts[1].co[:] for e in curve])
            mid = (a + b) / 2
            ln = np.linalg.norm(b - a, axis=1)
            bad = np.nonzero((np.abs(np.asarray(fn(mid), float)) > tol) & (ln > minlen))[0]
            if not len(bad):
                break
            nr = self.ref.normals(mid[bad])
            side = unit(np.cross(nr, unit(b[bad] - a[bad])))
            pos = mid[bad].copy()
            h = 1e-3
            for _ in range(4):
                f0 = np.asarray(fn(pos), float)
                g = (np.asarray(fn(pos + side * h), float) - np.asarray(fn(pos - side * h), float)) / (2 * h)
                st = np.where(np.abs(g) > 0.2, -f0 / np.where(np.abs(g) < 0.2, 1, g), 0)
                pos += side * np.clip(st, -0.02, 0.02)[:, None]
            lim = ln[bad] * 0.45
            off = ((pos - mid[bad]) * side).sum(1)
            new = []
            for e_i, p, o, lm, nn in zip(bad, pos, off, lim, nr):
                if abs(o) > lm:
                    continue
                e = curve[e_i]
                if self._blocked(e, p, nn):
                    continue
                ne, nv = bmesh.utils.edge_split(e, e.verts[0], 0.5)
                nv.co = self._snap_to_ref(p)
                nv[self.moved] = 0
                new.append(ne)
            curve = curve + new
        return curve

    @staticmethod
    def _blocked(e, p, n):
        """Would bending edge e out to p run over another corner of its faces?"""
        a, b = np.array(e.verts[0].co), np.array(e.verts[1].co)
        t = unit(b - a)
        s = np.cross(n, t)
        h = float((p - a) @ s)
        sg = 1 if h > 0 else -1
        q = lambda x: (float((x - a) @ t), float((x - a) @ s) * sg)
        L, pu, ph = float((b - a) @ t), float((p - a) @ t), abs(h)
        for f in e.link_faces:
            for v in f.verts:
                if v in e.verts:
                    continue
                u, w = q(np.array(v.co))
                if w < -1e-4 or u < -1e-4 or u > L + 1e-4:
                    continue
                roof = ph * (u / pu if u < pu else (L - u) / max(L - pu, 1e-9))
                if w < roof + 0.0015:
                    return True
        return False

    def chains(self, edges, inside):
        """Curves with surface normals and in-surface direction towards `inside`."""
        ins = set(inside)
        out = []
        for vs, closed in order_chains(edges):
            p = np.array([v.co[:] for v in vs])
            n = self.ref.normals(p)
            if self.half:
                n[np.abs(p[:, 0]) < 1e-6, 0] = 0
                n = unit(n)
            t, N, B, _, _ = frames(p, closed, normals=n)
            # side of the cut-out: look at one inside face along the chain
            vote = 0.0
            for i in range(len(vs)):
                for f in vs[i].link_faces:
                    if f in ins:
                        c = np.array(f.calc_center_median())
                        vote += float(np.dot(B[i], c - p[i]))
            inw = B * (1 if vote >= 0 else -1)
            if self.half:
                for i in range(len(vs)):
                    if abs(p[i, 0]) < 1e-6:
                        inw[i, 0] = 0
                inw = unit(inw)
            out.append((vs, Chain(p, n, inw, closed)))
        return out

    def _emit(self, quads, v, nr, mat, ang, wear):
        g = Geo(v, quads, mat, ang, wear)
        g.n = [np.array([nr[i] for i in q]) for q in g.f]
        self.extra.append(g)

    def lip(self, chain, prof, mat="paint", ang=60.0, wear=1.0, first=None, back=None):
        """Strip hanging off a cut edge. prof: (into the opening, below the surface)."""
        pr = np.asarray(prof, float)
        if abs(pr[0]).max() > 1e-9:
            pr = np.vstack([[0, 0], pr])
        k = len(pr)
        seg = np.diff(pr, axis=0)
        # outward side of each profile segment, in (inward, depth)
        sn = unit(np.stack([seg[:, 1], -seg[:, 0]], 1))
        pn = np.empty_like(pr)
        pn[0] = (0, -1) if first is None else first
        pn[-1] = sn[-1]
        for i in range(1, k - 1):
            pn[i] = unit(sn[i - 1] + sn[i])
        n = len(chain.p)
        v = np.empty((n * k, 3))
        nr = np.empty((n * k, 3))
        for i in range(n):
            for j in range(k):
                v[i * k + j] = chain.p[i] + chain.i[i] * pr[j, 0] - chain.n[i] * pr[j, 1]
                nr[i * k + j] = unit(chain.i[i] * pn[j, 0] - chain.n[i] * pn[j, 1])
        q = []
        for i in range(n if chain.closed else n - 1):
            i2 = (i + 1) % n
            for j in range(k - 1):
                a, b, c, d = i * k + j, i2 * k + j, i2 * k + j + 1, i * k + j + 1
                nn = np.cross(v[b] - v[a], v[d] - v[a])
                m = nr[a] + nr[b] + nr[c] + nr[d]
                q.append((a, b, c, d) if float(nn @ m) >= 0 else (a, d, c, b))
        self._emit(q, v, nr, mat, ang, wear)
        if back:
            f = [t[::-1] for i, t in enumerate(q) if i % (k - 1) == k - 2]
            g = Geo(v - np.repeat(chain.i, k, axis=0) * 0.006, f, back, ang, 0.0)
            self.extra.append(g.clean())

    def groove(self, fn, w=0.012, d=0.014, where=None, mat="trim", faces=None, wear=0.25, split=None):
        """Shut line along fn = 0. Returns (inside, outside, chains)."""
        ins, outs, curve = self.cut(fn, where, faces=faces)
        if split is not None:
            curve = [e for e in curve if split(np.array(e.verts[0].co), np.array(e.verts[1].co))]
        if not curve:
            return ins, outs, []
        self._open_slivers(curve, ins, outs, w * 1.3)
        ch = self.chains(curve, ins)
        insset = set(ins)
        data = []
        for vs, c in ch:
            data.append(([tuple(np.round(q, 7)) for q in c.p], c))
        bmesh.ops.split_edges(self.bm, edges=curve)
        where_v = {}
        for f in self.bm.faces:
            for v in f.verts:
                k = tuple(np.round(v.co[:], 7))
                where_v.setdefault(k, {}).setdefault(v, []).append(f)
        out = []
        for keys, c in data:
            n = len(keys)
            A, B_ = [], []
            for i, k in enumerate(keys):
                a = b = None
                for v, fl in where_v.get(k, {}).items():
                    if any(f in insset for f in fl):
                        a = v
                    else:
                        b = v
                if a is None or b is None:
                    a = b = None  # end of the line inside the sheet: taper to nothing
                A.append(a)
                B_.append(b)
            pa, pb = c.p.copy(), c.p.copy()
            for i in range(n):
                if A[i] is not None:
                    pa[i] = c.p[i] + c.i[i] * w / 2
                    pb[i] = c.p[i] - c.i[i] * w / 2
                    A[i].co, B_[i].co = pa[i], pb[i]
                    for q in (A[i], B_[i]):
                        q[self.org] = Vector(c.p[i])
                        q[self.moved] = 1
            pm = c.p - c.n * d
            for i in range(n):
                if A[i] is None:
                    pm[i] = c.p[i]
            v = np.vstack([pa, pm, pb])
            nr = np.vstack([unit(c.n * w - c.i * d * 1.0), c.n, unit(c.n * w + c.i * d * 1.0)])
            # walls face each other across the gap
            nr[:n] = unit(c.n * 0.35 - c.i)
            nr[2 * n:] = unit(c.n * 0.35 + c.i)
            q = []
            for i in range(n if c.closed else n - 1):
                i2 = (i + 1) % n
                for r0, r1 in ((0, n), (n, 2 * n)):
                    a, b, cc, dd = r0 + i, r0 + i2, r1 + i2, r1 + i
                    nn = np.cross(v[b] - v[a], v[cc] - v[a]) + np.cross(v[cc] - v[a], v[dd] - v[a])
                    q.append((a, b, cc, dd) if float(nn @ c.n[i]) >= 0 else (a, dd, cc, b))
            self._emit(q, v, nr, mat, 60.0, wear)
            out.append(c)
        return ins, outs, out

    def _open_slivers(self, curve, ins, outs, gap):
        """Dissolve mesh edges that run so close to the curve that the groove would cross them."""
        bm = self.bm
        for f in bm.faces:
            f[self.side] = 0
        for f in ins:
            f[self.side] = 1
        for f in outs:
            f[self.side] = 2
        cs = set(curve)
        kill = {}
        for v in dict.fromkeys(v for e in curve for v in e.verts):
            p = np.array(v.co)
            for f in v.link_faces:
                for e in f.edges:
                    if e in cs or e in kill or v in e.verts or len(e.link_faces) != 2:
                        continue
                    a, b = e.link_faces
                    if a[self.side] != b[self.side] or a[self.side] == 0:
                        continue
                    q0, q1 = np.array(e.verts[0].co), np.array(e.verts[1].co)
                    d = q1 - q0
                    t = min(1.0, max(0.0, float((p - q0) @ d) / max(float(d @ d), 1e-12)))
                    if np.linalg.norm(p - q0 - d * t) < gap:
                        kill[e] = True
        for e in kill:
            if e.is_valid and len(e.link_faces) == 2 and e.link_faces[0] is not e.link_faces[1]:
                try:
                    bmesh.utils.face_join(list(e.link_faces), True)
                except (ValueError, RuntimeError):
                    pass
        ins[:] = [f for f in bm.faces if f[self.side] == 1]
        outs[:] = [f for f in bm.faces if f[self.side] == 2]

    def remove(self, faces):
        bmesh.ops.delete(self.bm, geom=list(dict.fromkeys(f for f in faces if f.is_valid)), context="FACES")

    def hem(self, t, mat="plastic"):
        """Close the gap between the outside and the inside along edges the shell was born with."""
        v, f = [], []
        for e in self.bm.edges:
            if not (e[self.free] and e.is_boundary):
                continue
            l = e.link_loops[0]
            a, b = np.array(l.vert.co), np.array(l.link_loop_next.vert.co)
            na, nb = self.ref.normals([a, b])
            i = len(v)
            v += [a, b, b - nb * t, a - na * t]
            f.append((i + 1, i, i + 3, i + 2))
        if f:
            self.extra.append(Geo(v, f, mat, 60.0, 0.3).weld())

    def paint(self, faces, mat, ang=60.0, wear=1.0):
        k = ATTR.put(mat, ang, wear)
        for f in faces:
            if f.is_valid:
                f[self.att] = k

    def lift(self, faces, offset, mat=None, along=None):
        """Detach faces, push them along the normal (or a fixed direction) and return them as Geo."""
        bmv, idx, fs = [], {}, []
        for f in faces:
            q = []
            for v in f.verts:
                if v not in idx:
                    idx[v] = len(bmv)
                    bmv.append(np.array(v.co))
                q.append(idx[v])
            fs.append(q)
        p = np.array(bmv)
        nr = self.ref.normals(p)
        if self.half:
            nr[np.abs(p[:, 0]) < 1e-6, 0] = 0
            nr = unit(nr)
        if along is not None:
            nr = np.tile(np.asarray(along, float), (len(p), 1))
        g = Geo(p + nr * offset, fs, mat or "paint", 60.0)
        g.n = [nr[list(q)] for q in g.f]
        return g

    def patch(self, fn, where, h=0.012, mat="metal", bev=0.004, wear=1.0, ang=60.0):
        """Raised sheet that follows the surface inside fn < 0 (scrap plates, vinyl, badges)."""
        s = Surf(self.base, self.ref, self.half)
        ins, outs, curve = s.cut(fn, where)
        ch = [c for _, c in s.chains(curve, ins)]
        top = s.lift(ins, h, mat)
        top.w = [wear] * len(top.f)
        out = [top]
        for c in ch:
            q = Surf.__new__(Surf)
            q.extra = []
            c2 = Chain(c.p + c.n * h, c.n, -c.i, c.closed)
            Surf.lip(q, c2, [(bev * 0.7, bev * 0.3), (bev, bev), (bev, h + 0.006)], mat, ang, wear)
            out += q.extra
        s.bm.free()
        return join(out), ch

    def skin(self, t, ratio=0.4, mat="plastic"):
        """Coarse back side of what is left of the surface."""
        bm = self.bm
        bm.verts.index_update()
        p = np.array([v[self.org][:] if v[self.moved] else v.co[:] for v in bm.verts]).reshape(-1, 3)
        nr = self.ref.normals(p)
        if self.half:
            z = np.abs(p[:, 0]) < 1e-6
            nr[z, 0] = 0
            nr = unit(nr)
        g = Geo(p - nr * t, [tuple(v.index for v in f.verts)[::-1] for f in bm.faces if f[self.on]], mat, 80.0, 0.0)
        g = g.weld().clean()
        if ratio < 1:
            src = BVHTree.FromPolygons([tuple(q) for q in g.v], g.f)
            g = decimate(g, ratio)
            # the collapse sometimes throws a corner far off the sheet
            for i, q in enumerate(g.v):
                loc, _, _, d = src.find_nearest(Vector(q))
                if d > 0.012:
                    g.v[i] = loc[:]
            g = g.clean()
        return g

    def geo(self):
        """Result with surface normals from the reference."""
        bm = self.bm
        bm.verts.index_update()
        p = np.array([v.co[:] for v in bm.verts]).reshape(-1, 3)
        nr = self.ref.normals(p)
        if self.half:
            z = np.abs(p[:, 0]) < 1e-6
            nr[z, 0] = 0
            nr = unit(nr)
        g = Geo()
        g.v = p
        for f in bm.faces:
            q = tuple(v.index for v in f.verts)
            g.f.append(q)
            m, a, w = ATTR.table[f[self.att]]
            g.m.append(m)
            g.a.append(a)
            g.w.append(w)
            g.n.append(nr[list(q)] if f[self.on] else None)
        return join(g, self.extra)


def inner_skin(geo, t, mat="plastic"):
    """Back side of a shell, t behind the surface."""
    vn = geo.vnormals()
    g = geo.copy()
    g.v = geo.v - vn * t
    g.f = [q[::-1] for q in geo.f]
    g.m = [mat] * len(g.f)
    g.w = [0.0] * len(g.f)
    g.n = [None] * len(g.f)
    return g


# --------------------------------------------------------------------------
# finishing: normals, uv, vertex colour, export
# --------------------------------------------------------------------------
def srgb(h):
    """Linear colour of a hex string."""
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in c)


# name: tint, metal, rough, glow. The same numbers as CarVisual.PARTS in the game, where the game has the name.
LOOK = {
    "paint": ("8f5a28", 0.0, 0.32, 0.0), "accent": ("c9a24b", 0.5, 0.4, 0.0), "trim": ("1a1a1b", 0.1, 0.5, 0.0), "glass": ("07090a", 0.6, 0.06, 0.0),
    "chrome": ("d6d6d8", 1.0, 0.08, 0.0), "rubber": ("131312", 0.0, 0.88, 0.0), "rim": ("9a9a9a", 0.9, 0.35, 0.0), "light_front": ("fff0cf", 0.0, 0.2, 2.2),
    "light_rear": ("c40b06", 0.0, 0.25, 0.7), "plastic": ("202022", 0.0, 0.55, 0.0), "metal": ("6e6b66", 0.95, 0.42, 0.0), "wood": ("6b4a2c", 0.0, 0.7, 0.0),
    "fabric": ("4d4436", 0.0, 0.95, 0.0), "glow": ("7dff3a", 0.0, 0.4, 5.0), "paper": ("ddd3b8", 0.0, 0.9, 0.0), "red": ("a8150e", 0.1, 0.35, 0.0),
    "yellow": ("d79a12", 0.1, 0.4, 0.0), "copper": ("b5653a", 1.0, 0.3, 0.0), "brass": ("b98e3a", 1.0, 0.28, 0.0), "white": ("cfcabc", 0.0, 0.5, 0.0),
    "bone": ("cbbf9f", 0.0, 0.7, 0.0),
    # driven by their own shaders in the game; the file carries a plain glowing version
    "led_strip": ("ff1f7a", 0.0, 0.3, 3.0), "strobe_glass": ("8fc8ff", 0.0, 0.08, 1.2), "battery_glow": ("54ff4a", 0.0, 0.3, 3.0),
    "collision": ("c8481c", 0.0, 0.7, 0.0),  # never seen in the game
    "ink_wet": ("9c0f0a", 0.0, 0.07, 0.0),  # keeps the look it has in the file
    # not in the game's table when this was written
    "rust": ("5a2c17", 0.15, 0.88, 0.0), "flesh": ("8f2f2b", 0.0, 0.22, 0.0), "plastic_green": ("39461f", 0.0, 0.5, 0.0), "glass_clear": ("5a6460", 0.0, 0.05, 0.0),
    "gun_metal": ("9c9c9e", 1.0, 0.4, 0.0), "gun_dark": ("454547", 0.8, 0.45, 0.0), "gun_painted": ("ce843a", 0.0, 0.4, 0.0), "label": ("cb504e", 0.0, 0.5, 0.0),
}
PREVIEW = {n: (srgb(c), m, r) for n, (c, m, r, _) in LOOK.items()}


# materials you can look through; the game keeps the one in the file, so their vertex colour stays white
SEE_THROUGH = {"glass_clear": 0.20}
# lamps with a material of their own: emission goes into the file and the vertex colour stays neutral (its brightness is the wear given to the faces)
OWN_LIGHT = ("led_strip", "strobe_glass", "battery_glow")
# other materials that keep the look they have in the file: their vertex colour is plain grey shade
OWN_LOOK = ("ink_wet",)


def get_material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    col, met, rough = PREVIEW.get(name, ((0.5, 0.5, 0.5), 0.0, 0.5))
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = met
    b.inputs["Roughness"].default_value = rough
    if name in SEE_THROUGH:
        b.inputs["Alpha"].default_value = SEE_THROUGH[name]
    if name in OWN_LIGHT:
        b.inputs["Emission Color"].default_value = (*col, 1)
        b.inputs["Emission Strength"].default_value = LOOK[name][3]
    m.diffuse_color = (*col, 1)
    return m


def _hemisphere(n, seed=1):
    """Cosine-weighted directions about +Z."""
    out = []
    ga = PI * (3 - math.sqrt(5))
    for i in range(n):
        u = (i + 0.5) / n
        r = math.sqrt(u)
        a = i * ga + seed
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(1 - u)))
    return np.array(out)


def ambient(v, nr, faces, rays=40, reach=0.7, blockers=None, near=0.045):
    """Openness of each vertex, 1 = open, and how much of its view ends within a few centimetres.

    Rays with distance falloff; faces are the ones that cast shade.
    """
    vs, fs = [tuple(p) for p in v], list(faces)
    if blockers is not None:
        o = len(vs)
        vs += [tuple(p) for p in blockers.v]
        fs += [tuple(i + o for i in q) for q in blockers.f]
    bvh = BVHTree.FromPolygons(vs, fs)
    dirs = _hemisphere(rays)
    out, lid = np.ones(len(v)), np.zeros(len(v))
    cast = bvh.ray_cast
    for i in range(len(v)):
        n = nr[i]
        a = np.array((0.0, 0.0, 1.0)) if abs(n[2]) < 0.9 else np.array((1.0, 0.0, 0.0))
        t = np.cross(a, n)
        ln = math.sqrt(t @ t)
        if ln < 1e-9:
            continue
        t /= ln
        b = np.cross(n, t)
        w = dirs @ np.array((t, b, n))
        o = Vector(v[i] + n * 0.003)
        occ, c = 0.0, 0
        for k in range(rays):
            h = cast(o, Vector(w[k]), reach)
            if h[3] is not None:
                q = 1 - h[3] / reach
                occ += q
                c += h[3] < near
        out[i] = 1 - occ / rays
        lid[i] = c / rays
    return out, lid


PANELS = ("paint", "accent", "metal", "gun_painted", "plastic_green", "rust", "chrome")


def uncover(openness, lid, v, ev, geo, keep=0.82, long_=0.035):
    """Corners hidden under trim take the shade of their open neighbours.

    Without this the black of a covered corner smears across the whole panel next to it.
    """
    panel = np.zeros(len(v), bool)
    for q, m in zip(geo.f, geo.m):
        if m in PANELS:
            panel[list(q)] = True
    hid = (lid > 0.42) & panel
    ln = np.linalg.norm(v[ev[:, 0]] - v[ev[:, 1]], axis=1)
    e = ev[ln > long_]
    out = openness.copy()
    for _ in range(2):
        s, c = np.zeros(len(v)), np.zeros(len(v))
        for a, b in ((0, 1), (1, 0)):
            ok = hid[e[:, a]] & ~hid[e[:, b]]
            np.add.at(s, e[ok, a], out[e[ok, b]])
            np.add.at(c, e[ok, a], 1)
        got = c > 0
        out[got] = np.maximum(out[got], s[got] / c[got] * keep)
        hid = hid & ~got
    return out


def finish(name, geo, ao_rays=40, reach=0.7, blockers=None, ao=True, origin=None, ao_gain=1.0, grime=None, uv_of=None):
    """Turn a Geo into a Blender object ready for export.

    grime(points, normals) -> 0..1 darkens the openness channel, which is where the game puts dirt.
    uv_of(points) -> (n, 2) replaces the box projection.
    """
    geo = geo.clean()
    if origin is not None:
        geo.v = geo.v - np.asarray(origin, float)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in geo.v], [], geo.f)
    names = []
    for m in geo.m:
        if m not in names:
            names.append(m)
    for m in names:
        me.materials.append(get_material(m))
    ix = {m: i for i, m in enumerate(names)}
    me.polygons.foreach_set("material_index", [ix[m] for m in geo.m])
    me.polygons.foreach_set("use_smooth", [True] * len(geo.f))

    ne, nl, nf, nv = len(me.edges), len(me.loops), len(me.polygons), len(me.vertices)
    le = np.empty(nl, int)
    me.loops.foreach_get("edge_index", le)
    lv = np.empty(nl, int)
    me.loops.foreach_get("vertex_index", lv)
    tot = np.empty(nf, int)
    me.polygons.foreach_get("loop_total", tot)
    lf = np.repeat(np.arange(nf), tot)
    fn, ar = geo.normals()
    cen = np.zeros((nf, 3))
    np.add.at(cen, lf, geo.v[lv])
    cen /= tot[:, None]
    # two faces per edge
    f0, f1 = np.full(ne, -1), np.full(ne, -1)
    cnt = np.zeros(ne, int)
    order = np.argsort(le, kind="stable")
    se, sf = le[order], lf[order]
    first = np.r_[True, se[1:] != se[:-1]]
    f0[se[first]] = sf[first]
    second = np.r_[False, first[:-1]] & ~first
    f1[se[second]] = sf[second]
    np.add.at(cnt, le, 1)
    ok = (cnt == 2) & (f0 >= 0) & (f1 >= 0)
    dot = np.ones(ne)
    dot[ok] = np.clip((fn[f0[ok]] * fn[f1[ok]]).sum(1), -1, 1)
    angd = np.degrees(np.arccos(dot))
    fa = np.asarray(geo.a, float)
    lim = np.full(ne, 180.0)
    lim[ok] = np.minimum(fa[f0[ok]], fa[f1[ok]])
    sharp = (~ok) | (angd > lim)
    at = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
    at.data.foreach_set("value", sharp)

    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)

    # weighted normals, then the exact ones where the maker supplied them
    md = ob.modifiers.new("wn", "WEIGHTED_NORMAL")
    md.mode, md.weight, md.keep_sharp = "FACE_AREA_WITH_ANGLE", 50, True
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    em = ev.to_mesh()
    cn = np.empty(nl * 3)
    em.corner_normals.foreach_get("vector", cn)
    cn = cn.reshape(-1, 3)
    ev.to_mesh_clear()
    ob.modifiers.remove(md)
    st = np.r_[0, np.cumsum(tot)[:-1]]
    for k, q in enumerate(geo.n):
        if q is not None:
            cn[st[k]:st[k] + tot[k]] = q
    cn = unit(cn)
    me.normals_split_custom_set([tuple(q) for q in cn])

    # box-projected uv, one unit per metre
    ax = np.argmax(np.abs(fn), axis=1)[lf]
    p = geo.v[lv]
    uv = np.empty((nl, 2))
    for k, (a, b) in enumerate(((1, 2), (0, 2), (0, 1))):
        s = ax == k
        uv[s, 0], uv[s, 1] = p[s, a], p[s, b]
    if uv_of is not None:
        uv = np.asarray(uv_of(geo.v if origin is None else geo.v + np.asarray(origin, float)), float)[lv]
    ul = me.uv_layers.new(name="UVMap")
    ul.data.foreach_set("uv", uv.reshape(-1))

    # vertex colour
    vn = np.zeros((nv, 3))
    np.add.at(vn, lv, (fn * ar[:, None])[lf])
    vn = unit(vn)
    # parts with negative wear (thin lettering) do not shade what they lie on
    cast = [q for q, w in zip(geo.f, geo.w) if w >= 0]
    ev_ = np.empty(ne * 2, int)
    me.edges.foreach_get("vertices", ev_)
    ev_ = ev_.reshape(-1, 2)
    openness = np.ones(nv)
    if ao:
        openness, lid = ambient(geo.v, vn, cast, ao_rays, reach, blockers, 0.045 * max(1.0, reach / 0.7))
        openness = uncover(openness, lid, geo.v, ev_, geo)
    occ = np.clip(1 - (1 - openness) * 1.15 * ao_gain, 0, 1)
    if grime is not None:
        occ *= 1 - np.clip(np.asarray(grime(geo.v if origin is None else geo.v + np.asarray(origin, float), vn), float), 0, 1)
    # convex edges
    conv = np.zeros(ne, bool)
    conv[ok] = ((cen[f1[ok]] - cen[f0[ok]]) * fn[f0[ok]]).sum(1) < 0
    ww = np.maximum(np.asarray(geo.w, float), 0.0)
    ew = np.zeros(ne)
    ew[ok] = np.where(conv[ok], smoothstep(24, 42, angd[ok]) * np.minimum(ww[f0[ok]], ww[f1[ok]]), 0)
    wear = np.zeros(nv)
    np.maximum.at(wear, ev_[:, 0], ew)
    np.maximum.at(wear, ev_[:, 1], ew)
    wear *= smoothstep(0.25, 0.7, openness)
    # loose parts
    par = list(range(nv))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    for a, b in ev_.tolist():
        ra, rb = find(a), find(b)
        if ra != rb:
            par[rb] = ra
    rnd = random.Random(7)
    val = {}
    part = np.empty(nv)
    for i in range(nv):
        r = find(i)
        if r not in val:
            val[r] = rnd.random()
        part[i] = val[r]
    rgb = np.stack([occ, wear, part, np.ones(nv)], 1)
    clear = [i for q, m in zip(geo.f, geo.m) if m in SEE_THROUGH for i in q]
    rgb[clear] = 1.0
    for q, m, w in zip(geo.f, geo.m, geo.w):
        if m in OWN_LIGHT:
            rgb[list(q), :3] = w
        elif m in OWN_LOOK:
            rgb[list(q), :3] = openness[list(q), None]
    ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", rgb.reshape(-1))
    me.color_attributes.active_color = ca
    me.color_attributes.render_color_index = 0
    if "att" in me.attributes:
        me.attributes.remove(me.attributes["att"])
    check(ob, cn)
    return ob


def check(ob, cn):
    """Report triangles whose shading disagrees with their winding (folded or inside-out faces)."""
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    vi, li = np.empty(n * 3, int), np.empty(n * 3, int)
    me.loop_triangles.foreach_get("vertices", vi)
    me.loop_triangles.foreach_get("loops", li)
    mi = np.empty(n, int)
    me.loop_triangles.foreach_get("material_index", mi)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    p = co.reshape(-1, 3)[vi.reshape(-1, 3)]
    c = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    ar = np.linalg.norm(c, axis=1) / 2
    d = (c * cn[li.reshape(-1, 3)].sum(1)).sum(1)
    bad = np.nonzero((d < 0) & (ar > 2e-6))[0]
    if len(bad):
        print("  CHECK %s: %d folded triangles, area %.5f" % (ob.name, len(bad), ar[bad].sum()))
        for i in bad[np.argsort(-ar[bad])][:6]:
            print("     ", np.round(p[i].mean(0), 3), "area %.6f" % ar[i], me.materials[mi[i]].name)


def empty(name, at, parent=None, rot=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.15
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector([float(q) for q in at])
    if rot is not None:
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = rot
    if parent is not None:
        ob.parent = parent
    return ob


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _cache.clear()
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"


def tri_count(ob):
    me = ob.data
    me.calc_loop_triangles()
    return len(me.loop_triangles)


def export(path, objs):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_image_format="NONE", export_materials="EXPORT", export_vertex_color="NAME",
        export_vertex_color_name="Color", export_all_vertex_colors=False, export_normals=True, export_tangents=False,
        export_texcoords=True, export_animations=False, export_skins=False, export_morph=False, export_cameras=False,
        export_lights=False, export_extras=False)
    print("EXPORT", path, os.path.getsize(path) // 1024, "KB")


def godot(p):
    """Blender point to Godot axes (x right, y up, z back)."""
    return [round(float(p[0]), 4) + 0.0, round(float(p[2]), 4) + 0.0, round(float(-p[1]), 4) + 0.0]
