"""Construction kit for the buildings, ramps and wrecks of Act 1.

A Geo collects faces together with everything a face needs later: material, UVs in metres, edge wear, a random number
per loose part. Finishing turns it into a mesh, casts rays for ambient occlusion, adds grime and writes the vertex
colours the game's surface shader reads:

  Color.r  ambient occlusion and grime (1 = open and clean)
  Color.g  edge wear (1 = exposed edge)
  Color.b  random per loose part

Conventions: metres, Z up, the front of a thing faces +Y. Things that hang on a wall are modelled with their back in the
plane y = 0 and stick out toward +Y; Geo.facing() turns them the right way.
"""
import json
import math
import os
import random
import sys
import time
from contextlib import contextmanager

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

if os.name == "nt":         # somebody works on this PC: builds and previews wait for whatever they do
    import ctypes
    _k32 = ctypes.windll.kernel32
    _k32.GetCurrentProcess.restype = ctypes.c_void_p
    _k32.SetPriorityClass(ctypes.c_void_p(_k32.GetCurrentProcess()), 0x4000)       # below normal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SIGNS = os.path.join(ROOT, "game", "assets", "structures", "signs")
OUT = os.environ.get("KIT_OUT") or os.path.dirname(SIGNS)          # KIT_OUT: build somewhere else, to try things out
SHOTS = os.path.join(ROOT, "shots", "structures")
MATERIALS = json.load(open(os.path.join(ROOT, "game", "maps", "env_materials.json"), encoding="utf-8"))
TAU = math.tau

# Direction in which boards, ribs and rolls run in each texture ("v" = up the picture)
GRAIN = {"planks_dark": "v", "planks_white": "v", "planks_blue": "u", "planks_raw": "u", "plywood": "u",
         "corrugated": "v", "corrugated_rust": "v", "container_green": "v", "container_red": "v",
         "cladding_green": "v", "roof_bitumen": "u", "asphalt": "v", "roof_tiles": "v", "roof_shingle": "v"}
# Where the gaps between boards are, in metres across the texture, so that a single modelled board shows a single board
SEAMS = {
    "planks_dark": [0.119, 0.334, 0.559, 0.787, 1.008, 1.232, 1.457, 1.682, 1.902, 2.119],
    "planks_white": [0.004, 0.146, 0.287, 0.428, 0.570, 0.711, 0.854, 0.998, 1.143, 1.291, 1.434, 1.574, 1.719, 1.861, 2.004],
    "planks_blue": [0.117, 0.447, 0.773, 1.104, 1.439, 1.779, 2.117],
    "planks_raw": [0.064, 0.164, 0.270, 0.375, 0.479, 0.576, 0.680, 0.789, 0.893, 0.994, 1.094, 1.201, 1.303, 1.410,
                   1.525, 1.639, 1.748, 1.846, 1.953, 2.064],
}
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


# ---------------------------------------------------------------- small maths

def rad(d):
    return d * math.pi / 180.0


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def smoother(t):
    t = clamp(t)
    return t * t * t * (t * (t * 6 - 15) + 10)


def linspace(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)] if n > 1 else [a]


def cuts(a, b, step):
    """a..b in equal pieces of at most `step`."""
    n = max(1, int(math.ceil(abs(b - a) / step - 1e-6))) if step else 1
    return [a + (b - a) * i / n for i in range(n + 1)]


def fbm(p, scale=1.0, octaves=3, seed=0.0):
    """Smooth noise, about -1..1."""
    p = Vector(p) * scale + Vector((seed * 17.13, seed * 5.71, seed * 9.37))
    v, a, s = 0.0, 1.0, 0.0
    for _ in range(octaves):
        v += noise.noise(p) * a
        s += a * 0.6
        a *= 0.5
        p = p * 2.03
    return max(-1.0, min(1.0, v / s))


def mat_rot(rx=0.0, ry=0.0, rz=0.0):
    return (Matrix.Rotation(rad(rz), 4, "Z") @ Matrix.Rotation(rad(ry), 4, "Y") @ Matrix.Rotation(rad(rx), 4, "X"))


def frame(d, up=Z):
    """Rotation whose local Z runs along d and whose local Y is as close to `up` as possible."""
    d = Vector(d).normalized()
    up = Vector(up)
    if abs(d.dot(up.normalized())) > 0.999:
        up = Y if abs(d.y) < 0.9 else X
    x = up.cross(d).normalized()
    y = d.cross(x)
    return Matrix(((x.x, y.x, d.x, 0), (x.y, y.y, d.y, 0), (x.z, y.z, d.z, 0), (0, 0, 0, 1)))


def newell(pts):
    n = Vector((0.0, 0.0, 0.0))
    k = len(pts)
    for i in range(k):
        a, b = pts[i], pts[(i + 1) % k]
        n.x += (a[1] - b[1]) * (a[2] + b[2])
        n.y += (a[2] - b[2]) * (a[0] + b[0])
        n.z += (a[0] - b[0]) * (a[1] + b[1])
    return n


# ---------------------------------------------------------------- flat outlines

def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rrect(x0, y0, x1, y1, r, seg=3):
    r = min(r, (x1 - x0) / 2 - 1e-4, (y1 - y0) / 2 - 1e-4)
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(seg + 1):
            q = rad(a + 90 * i / seg)
            out.append((cx + r * math.cos(q), cy + r * math.sin(q)))
    return out


def circle(r, n, cx=0.0, cy=0.0, a0=0.0):
    return [(cx + r * math.cos(a0 + TAU * i / n), cy + r * math.sin(a0 + TAU * i / n)) for i in range(n)]


def area2(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def ccw(p):
    return list(p) if area2(p) > 0 else list(reversed(p))


def dens(loop, step, closed=True):
    """Split long edges of an outline."""
    if not step:
        return list(loop)
    out = []
    n = len(loop)
    for i in range(n if closed else n - 1):
        a, b = loop[i], loop[(i + 1) % n]
        k = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step - 1e-6)))
        out += [(lerp(a[0], b[0], j / k), lerp(a[1], b[1], j / k)) for j in range(k)]
    if not closed:
        out.append(tuple(loop[-1]))
    return out


def offset(poly, d):
    """Move an outline inward (d > 0, counter-clockwise outline), mitred and clamped."""
    n = len(poly)
    out = []
    for i in range(n):
        a, b, c = Vector(poly[i - 1][:2]), Vector(poly[i][:2]), Vector(poly[(i + 1) % n][:2])
        u, v = (b - a), (c - b)
        if u.length < 1e-9 or v.length < 1e-9:
            out.append((b.x, b.y))
            continue
        u.normalize()
        v.normalize()
        m = Vector((-u.y - v.y, u.x + v.x))
        if m.length < 1e-6:
            m = Vector((-u.y, u.x))
        m.normalize()
        k = max(0.35, m.dot(Vector((-u.y, u.x))))
        q = b + m * (d / k)
        out.append((q.x, q.y))
    return out


def ragged(a, b, amp, step, seed, rough=0.5, keep_ends=True):
    """Broken line from a to b (2D), without b."""
    a, b = Vector(a[:2]), Vector(b[:2])
    d = b - a
    L = d.length
    n = max(2, int(L / step))
    side = Vector((-d.y, d.x)).normalized()
    rng = random.Random(seed)
    out = []
    for i in range(n):
        t = i / n
        if i and keep_ends or not keep_ends:
            w = fbm((t * L, seed * 3.7, 0.0), 0.9 / max(step * 3, 0.1), 3, seed) * amp + rng.uniform(-1, 1) * amp * rough * 0.5
            t2 = t + rng.uniform(-0.3, 0.3) / n
        else:
            w, t2 = 0.0, t
        q = a + d * t2 + side * w
        out.append((q.x, q.y))
    return out


def blob(cx, cy, rx, ry, seed, n=16, rough=0.35):
    """Irregular patch outline."""
    rng = random.Random(seed)
    out = []
    for i in range(n):
        a = TAU * i / n
        k = 1 + rough * fbm((math.cos(a) * 1.3, math.sin(a) * 1.3, seed), 1.4, 3, seed) + rng.uniform(-1, 1) * rough * 0.3
        out.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return out


def inside(p, poly):
    x, y = p[0], p[1]
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi, xj, yj = poly[i][0], poly[i][1], poly[j][0], poly[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def _np_inside(Q, poly):
    c = np.zeros(len(Q), bool)
    P = np.asarray(poly, float)[:, :2]
    j = len(P) - 1
    for i in range(len(P)):
        xi, yi, xj, yj = P[i, 0], P[i, 1], P[j, 0], P[j, 1]
        m = (yi > Q[:, 1]) != (yj > Q[:, 1])
        if yj != yi:
            c ^= m & (Q[:, 0] < (xj - xi) * (Q[:, 1] - yi) / (yj - yi) + xi)
        j = i
    return c


def _np_edge_dist(Q, poly):
    P = np.asarray(poly, float)[:, :2]
    best = np.full(len(Q), 1e9)
    for i in range(len(P)):
        a, b = P[i - 1], P[i]
        d = b - a
        L = d @ d
        t = np.clip(((Q - a) @ d) / L, 0, 1) if L > 1e-12 else np.zeros(len(Q))
        best = np.minimum(best, np.hypot(*(Q - a - t[:, None] * d).T))
    return best


def triangulate(outline, holes=(), step=None, jitter=0.0, seed=1, extra=(), lines=()):
    """Flat region with holes to (points, triangles). Outline and holes are used as they are (dens() them first), so
    neighbours that share an edge share its points. `extra` are further inside points, `lines` are creases to keep."""
    loops = [ccw(outline)] + [ccw(h) for h in holes]
    pts, faces = [], []
    for lp in loops:
        faces.append(list(range(len(pts), len(pts) + len(lp))))
        pts += [Vector((p[0], p[1])) for p in lp]
    edges = []
    for ln in lines:
        k = len(pts)
        pts += [Vector((p[0], p[1])) for p in ln]
        edges += [(k + i, k + i + 1) for i in range(len(ln) - 1)]
    if step:
        O = np.asarray(loops[0], float)
        lo, hi = O.min(0), O.max(0)
        nx, ny = max(1, round((hi[0] - lo[0]) / step)), max(1, round((hi[1] - lo[1]) / step))
        gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], nx + 1), np.linspace(lo[1], hi[1], ny + 1))
        Q = np.stack([gx.ravel(), gy.ravel()], 1)
        if jitter:
            Q = Q + np.random.RandomState(seed).uniform(-jitter, jitter, Q.shape) * step
        ok = _np_inside(Q, loops[0]) & (_np_edge_dist(Q, loops[0]) > step * 0.42)
        for h in loops[1:]:
            ok &= ~_np_inside(Q, h) & (_np_edge_dist(Q, h) > step * 0.36)
        for ln in lines:
            for i in range(len(ln) - 1):
                ok &= _np_edge_dist(Q, [ln[i], ln[i + 1]]) > step * 0.3
        pts += [Vector(q) for q in Q[ok]]
    pts += [Vector((p[0], p[1])) for p in extra]
    v, _, f, _, _, _ = delaunay_2d_cdt(pts, edges, faces, 1, 1e-6, False)
    out = []
    for t in f:
        c = ((v[t[0]].x + v[t[1]].x + v[t[2]].x) / 3, (v[t[0]].y + v[t[1]].y + v[t[2]].y) / 3)
        if not inside(c, loops[0]) or any(inside(c, h) for h in loops[1:]):
            continue
        a, b, c2 = v[t[0]], v[t[1]], v[t[2]]
        if (b.x - a.x) * (c2.y - a.y) - (b.y - a.y) * (c2.x - a.x) < 0:
            t = (t[0], t[2], t[1])
        out.append(tuple(t))
    return [(p.x, p.y) for p in v], out


# ---------------------------------------------------------------- the collector

class Geo:
    def __init__(s, name, seed=7, col=False):
        s.name, s.iscol = name, col
        s.P, s.F, s.FM, s.FU, s.FW, s.FB, s.FS, s.FD = [], [], [], [], [], [], [], []
        s.mats, s.midx = [], {}
        s.M = Matrix.Identity(4)
        s.rng = random.Random(seed)
        s._weld, s._b, s._uvo = None, 0.0, (0.0, 0.0)
        s.stains = []
        s.default_smooth = False

    # -------- contexts
    @contextmanager
    def at(s, x=0.0, y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0, m=None):
        old = s.M
        s.M = old @ (m if m is not None else Matrix.Translation((x, y, z)) @ mat_rot(rx, ry, rz))
        try:
            yield s
        finally:
            s.M = old

    @contextmanager
    def facing(s, p, n=(0, 1), tilt=0.0):
        """Local frame on a wall: +Y points along n (seen from above), Z up."""
        a = math.degrees(math.atan2(n[1], n[0])) - 90
        with s.at(p[0], p[1], p[2], rz=a, rx=tilt):
            yield s

    @contextmanager
    def warp(s, fn):
        """Bend everything built inside the block: fn(world point) gives the new point."""
        n0 = len(s.P)
        yield s
        for i in range(n0, len(s.P)):
            q = fn(Vector(s.P[i]))
            s.P[i] = (q[0], q[1], q[2])

    @contextmanager
    def part(s, b=None, uvrand=False):
        """One loose part: welded, one random number, one texture offset."""
        old = s._weld, s._b, s._uvo
        s._weld = {}
        s._b = s.rng.random() if b is None else b
        s._uvo = (s.rng.random() * 8, s.rng.random() * 8) if uvrand else (0.0, 0.0)
        try:
            yield s
        finally:
            s._weld, s._b, s._uvo = old

    @contextmanager
    def _auto(s, uvrand=False):
        if s._weld is not None:
            yield s
        else:
            with s.part(uvrand=uvrand):
                yield s

    # -------- faces
    def vert(s, p):
        q = s.M @ Vector(p)
        k = (round(q.x * 5000), round(q.y * 5000), round(q.z * 5000))
        w = s._weld
        if w is None:
            s.P.append((q.x, q.y, q.z))
            return len(s.P) - 1
        i = w.get(k)
        if i is None:
            i = w[k] = len(s.P)
            s.P.append((q.x, q.y, q.z))
        return i

    def face(s, pts, mat="concrete", uv=None, wear=0.0, smooth=False, grain=None, out=None, dirt=1.0, uvo=None):
        """pts counter-clockwise seen from outside, or give `out`, a direction the face must look to."""
        n = newell(pts)
        if n.length < 1e-10:
            return
        if out is not None and n.dot(Vector(out)) < 0:
            pts = list(reversed(pts))
            if uv is not None:
                uv = list(reversed(uv))
            if not isinstance(wear, (int, float)):
                wear = list(reversed(wear))
            n = -n
        ids = [s.vert(p) for p in pts]
        keep = [i for i in range(len(ids)) if ids[i] != ids[i - 1]]
        if len(keep) < 3 or len({ids[i] for i in keep}) < 3:
            return
        n.normalize()
        if s.iscol:
            uv = [(0.0, 0.0)] * len(pts)
        elif uv is None:
            U, V = uv_axes(n, mat, grain)
            ox, oy = uvo or s._uvo
            uv = [(U.dot(Vector(p)) + ox, V.dot(Vector(p)) + oy) for p in pts]
        if isinstance(wear, (int, float)):
            wear = [wear] * len(pts)
        s.F.append(tuple(ids[i] for i in keep))
        s.FU.append(tuple(tuple(uv[i]) for i in keep))
        s.FW.append(tuple(wear[i] for i in keep))
        m = s.midx.get(mat)
        if m is None:
            m = s.midx[mat] = len(s.mats)
            s.mats.append(mat)
        s.FM.append(m)
        s.FB.append(s._b)
        s.FS.append(bool(smooth))
        s.FD.append(dirt)

    def stain(s, p, r, amount=0.5):
        """Darken the vertices around a point (oil, soot, water)."""
        s.stains.append((tuple(s.M @ Vector(p)), r if isinstance(r, tuple) else (r, r, r), amount))

    # -------- solids
    def box(s, sx, sy, sz, at=(0, 0, 0), mat="concrete", c=0.0, step=None, faces="xXyYzZ", grain=None, wear=1.0,
            mats=None, base=False, dirt=1.0, uvrand=False, taper=None):
        """Box, `at` is its centre (or the middle of its underside with base=True), c = chamfer.
        taper = (fx, fy) scales the top."""
        if s.iscol:
            c, step, faces = 0.0, None, "xXyYzZ"
        h = (sx / 2, sy / 2, sz / 2)
        ctr = (at[0], at[1], at[2] + (h[2] if base else 0))
        c = min(c, h[0] * 0.8, h[1] * 0.8, h[2] * 0.8)
        g = [cuts(-h[i] + c, h[i] - c, step) for i in range(3)]

        def pt(q):
            if taper:
                k = (q[2] + h[2]) / (2 * h[2])
                q = (q[0] * lerp(1, taper[0], k), q[1] * lerp(1, taper[1], k), q[2])
            return (q[0] + ctr[0], q[1] + ctr[1], q[2] + ctr[2])
        has = {(("xyz").index(f.lower()), 1 if f.isupper() else -1) for f in faces}
        name = {(i, sg): ("xyz"[i].upper() if sg > 0 else "xyz"[i]) for i in range(3) for sg in (1, -1)}
        mats = mats or {}
        with s._auto(uvrand):
            for (ax, sg) in sorted(has):
                a, b = (ax + 1) % 3, (ax + 2) % 3
                o = [0, 0, 0]
                o[ax] = sg
                m = mats.get(name[(ax, sg)], mat)
                for i in range(len(g[a]) - 1):
                    for j in range(len(g[b]) - 1):
                        ps = []
                        for u, v in ((g[a][i], g[b][j]), (g[a][i + 1], g[b][j]), (g[a][i + 1], g[b][j + 1]), (g[a][i], g[b][j + 1])):
                            q = [0, 0, 0]
                            q[ax], q[a], q[b] = sg * h[ax], u, v
                            ps.append(pt(q))
                        s.face(ps, m, grain=grain, out=o, dirt=dirt, wear=0.0 if c else wear * 0.35)
            if c <= 0:
                return
            for p, q, r in ((0, 1, 2), (1, 2, 0), (0, 2, 1)):
                for sp in (1, -1):
                    for sq in (1, -1):
                        if (p, sp) not in has or (q, sq) not in has:
                            continue
                        o = [0, 0, 0]
                        o[p], o[q] = sp, sq
                        m = mats.get(name[(p, sp)], mat)
                        for i in range(len(g[r]) - 1):
                            ps = []
                            for z, on in ((g[r][i], 0), (g[r][i + 1], 0), (g[r][i + 1], 1), (g[r][i], 1)):
                                w = [0, 0, 0]
                                w[r] = z
                                w[p] = sp * (h[p] - (c if on else 0))
                                w[q] = sq * (h[q] - (0 if on else c))
                                ps.append(pt(w))
                            s.face(ps, m, grain=grain, out=o, wear=wear, dirt=dirt)
            for sx_ in (1, -1):
                for sy_ in (1, -1):
                    for sz_ in (1, -1):
                        if (0, sx_) in has and (1, sy_) in has and (2, sz_) in has:
                            e = (h[0] - c, h[1] - c, h[2] - c)
                            sg = (sx_, sy_, sz_)
                            ps = []
                            for k in range(3):
                                ps.append(pt([sg[i] * (h[i] if i == k else e[i]) for i in range(3)]))
                            s.face(ps, mats.get(name[(2, sz_)], mat), grain=grain, out=sg, wear=wear, dirt=dirt)

    def bar(s, p0, p1, w, h, mat="metal_rust", up=(0, 0, 1), c=0.0, prof=None, step=None, wear=1.0, caps=True, uvrand=True,
            ext=0.0):
        """Straight member from p0 to p1. Rectangular w x h, or a profile outline (x, y) with y along `up`."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        if L < 1e-6:
            return
        d /= L
        p0, L = p0 - d * ext, L + 2 * ext
        with s.at(m=Matrix.Translation(p0) @ frame(d, up)):
            if prof is None or s.iscol:
                if prof is not None:
                    xs, ys = [q[0] for q in prof], [q[1] for q in prof]
                    w, h = max(xs) - min(xs), max(ys) - min(ys)
                    s.box(w, h, L, ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, L / 2), mat)
                else:
                    s.box(w, h, L, (0, 0, L / 2), mat, c=c, grain=(0, 0, 1), step=step, wear=wear, uvrand=uvrand)
                return
            pr = ccw(prof)
            zs = cuts(0, L, step)
            with s._auto(uvrand):
                for i in range(len(pr)):
                    a, b = pr[i], pr[(i + 1) % len(pr)]
                    for k in range(len(zs) - 1):
                        s.face([(a[0], a[1], zs[k]), (b[0], b[1], zs[k]), (b[0], b[1], zs[k + 1]), (a[0], a[1], zs[k + 1])],
                               mat, grain=(0, 0, 1), wear=wear * 0.35)
                if caps:
                    s.face([(q[0], q[1], 0) for q in reversed(pr)], mat, wear=wear * 0.6)
                    s.face([(q[0], q[1], L) for q in pr], mat, wear=wear * 0.6)

    def ibeam(s, p0, p1, w=0.2, h=0.3, t=0.02, tf=0.025, mat="metal_rust", up=(0, 0, 1), step=None, ext=0.0):
        a, b, c = w / 2, h / 2, t / 2
        s.bar(p0, p1, w, h, mat, up, prof=[(-a, -b), (a, -b), (a, -b + tf), (c, -b + tf), (c, b - tf), (a, b - tf), (a, b),
                                           (-a, b), (-a, b - tf), (-c, b - tf), (-c, -b + tf), (-a, -b + tf)], step=step, ext=ext)

    def angle(s, p0, p1, w=0.08, t=0.01, mat="metal_rust", up=(0, 0, 1), flip=False, ext=0.0, step=None):
        k = -1 if flip else 1
        s.bar(p0, p1, w, w, mat, up, prof=[(0, 0), (k * w, 0), (k * w, t), (k * t, t), (k * t, w), (0, w)], ext=ext, step=step)

    def channel(s, p0, p1, w=0.08, h=0.2, t=0.012, mat="metal_rust", up=(0, 0, 1), flip=False, ext=0.0, step=None):
        k = -1 if flip else 1
        b = h / 2
        s.bar(p0, p1, w, h, mat, up, prof=[(0, -b), (k * w, -b), (k * w, -b + t), (k * t, -b + t), (k * t, b - t),
                                           (k * w, b - t), (k * w, b), (0, b)], ext=ext, step=step)

    def board(s, p0, p1, w=0.2, t=0.03, mat="planks_dark", up=(0, 0, 1), bow=0.0, seg=1, jag=(0.0, 0.0), twist=0.0,
              wear=0.7, c=0.0, dirt=1.0, seed=None):
        """One plank from p0 to p1; `up` is the direction its wide face looks to. The texture is laid so that exactly one
        plank of the picture covers it. jag = length of splintered ends."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        if L < 1e-5:
            return
        rng = random.Random(seed) if seed is not None else s.rng
        F = Matrix.Translation(p0) @ frame(d, up)
        if s.iscol:
            with s.at(m=F):
                s.box(w, t, L, (0, 0, L / 2))
            return
        sm = SEAMS.get(mat)
        k = rng.randrange(len(sm) - 1) if sm else 0
        e = 0.008
        lo, hi = (sm[k] + e, sm[k + 1] - e) if sm else (rng.random() * 2, 0)
        if not sm:
            hi = lo + w
        off = rng.random() * 6
        gk = GRAIN.get(mat, "v")

        def uv(across, along):
            a = lerp(lo, hi, across)
            return (a, along + off) if gk == "v" else (along + off, a)
        ends = [None, None]
        for q in (0, 1):
            if jag[q] > 0:
                n = 5
                pr = []
                for i in range(n + 1):
                    pr.append((i / n, rng.uniform(0.0, 1.0) * jag[q] if i % 2 else rng.uniform(0.3, 1.0) * jag[q] * 0.5))
                ends[q] = pr
            else:
                ends[q] = [(0, 0.0), (1, 0.0)]
        zs = cuts(max(jag[0], 0.0) * 1.05, L - max(jag[1], 0.0) * 1.05, None if seg <= 1 else (L / seg))

        def P(x, y, z):
            q = z / L
            y += bow * math.sin(math.pi * q)
            if twist:
                a = rad(twist) * (q - 0.5)
                x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
            return (x, y, z)
        with s.at(m=F), s.part():
            for sg in (1, -1):
                y = sg * t / 2
                for i in range(len(zs) - 1):
                    q = [(-w / 2, zs[i], 0), (w / 2, zs[i], 1), (w / 2, zs[i + 1], 1), (-w / 2, zs[i + 1], 0)]
                    s.face([P(a, y, z) for a, z, _ in q], mat, [uv(k_, z) for a, z, k_ in q], out=(0, sg, 0), dirt=dirt)
                for q in (0, 1):
                    if jag[q] > 0:
                        zb = zs[0] if q == 0 else zs[-1]
                        poly = [(-w / 2, zb, 0), (w / 2, zb, 1)]
                        for (k_, dz) in reversed(ends[q]):
                            poly.append((lerp(-w / 2, w / 2, k_), dz if q == 0 else L - dz, k_))
                        s.face([P(a, y, z) for a, z, _ in poly], mat, [uv(k_, z) for a, z, k_ in poly], out=(0, sg, 0), dirt=dirt,
                               wear=[0, 0] + [0.8] * len(ends[q]))
            for sg in (1, -1):
                x = sg * w / 2
                k_ = 0.98 if sg > 0 else 0.02
                zz = [ends[0][-1 if sg > 0 else 0][1]] + zs + [L - ends[1][-1 if sg > 0 else 0][1]]
                for i in range(len(zz) - 1):
                    if zz[i + 1] - zz[i] < 1e-6:
                        continue
                    s.face([P(x, -t / 2, zz[i]), P(x, -t / 2, zz[i + 1]), P(x, t / 2, zz[i + 1]), P(x, t / 2, zz[i])], mat,
                           [uv(k_, zz[i]), uv(k_, zz[i + 1]), uv(k_ - sg * 0.1, zz[i + 1]), uv(k_ - sg * 0.1, zz[i])],
                           out=(sg, 0, 0), wear=wear, dirt=dirt)
            for q in (0, 1):
                e_ = ends[q]
                for i in range(len(e_) - 1):
                    za, zb = (e_[i][1], e_[i + 1][1]) if q == 0 else (L - e_[i][1], L - e_[i + 1][1])
                    xa, xb = lerp(-w / 2, w / 2, e_[i][0]), lerp(-w / 2, w / 2, e_[i + 1][0])
                    s.face([P(xa, -t / 2, za), P(xb, -t / 2, zb), P(xb, t / 2, zb), P(xa, t / 2, za)], mat,
                           [uv(e_[i][0], za), uv(e_[i + 1][0], zb), uv(e_[i + 1][0], zb + 0.03), uv(e_[i][0], za + 0.03)],
                           out=(0, 0, -1 if q == 0 else 1), wear=wear, dirt=dirt * 0.85)

    def tube(s, path, r, n=8, mat="metal_rust", closed=False, caps=True, wear=0.25, up=(0, 0, 1), radii=None, smooth=True,
             uvrand=True, squash=1.0):
        """Round bar, pipe, cable or neon along a path."""
        P = [Vector(p) for p in path]
        m = len(P)
        if m < 2:
            return
        T = []
        for i in range(m):
            a = P[i - 1] if (i or closed) else P[0]
            b = P[(i + 1) % m] if (i < m - 1 or closed) else P[-1]
            q = b - a
            T.append(q.normalized() if q.length > 1e-9 else Vector((0, 0, 1)))
        u = Vector(up)
        if abs(u.normalized().dot(T[0])) > 0.95:
            u = X if abs(T[0].x) < 0.9 else Y
        N = [(u - T[0] * u.dot(T[0])).normalized()]
        for i in range(1, m):
            q = T[i - 1].rotation_difference(T[i])
            v = q @ N[-1]
            N.append((v - T[i] * v.dot(T[i])).normalized())
        acc = [0.0]
        for i in range(1, m):
            acc.append(acc[-1] + (P[i] - P[i - 1]).length)
        rings = []
        for i in range(m):
            B = T[i].cross(N[i])
            rr = radii[i] if radii else r
            rings.append([P[i] + (N[i] * math.cos(TAU * k / n) * squash + B * math.sin(TAU * k / n)) * rr for k in range(n)])
        cir = TAU * r
        with s._auto(uvrand):
            ox, oy = s._uvo
            for i in range(m if closed else m - 1):
                j = (i + 1) % m
                la, lb = acc[i], acc[j] if j else acc[-1] + (P[0] - P[-1]).length
                for k in range(n):
                    k2 = (k + 1) % n
                    s.face([rings[i][k], rings[i][k2], rings[j][k2], rings[j][k]], mat,
                           [(cir * k / n + ox, la + oy), (cir * (k + 1) / n + ox, la + oy), (cir * (k + 1) / n + ox, lb + oy),
                            (cir * k / n + ox, lb + oy)], smooth=smooth, wear=wear)
            if caps and not closed:
                s.face(list(reversed(rings[0])), mat, wear=wear)
                s.face(rings[-1], mat, wear=wear)

    def rod(s, p0, p1, r, n=8, mat="metal_rust", **k):
        s.tube([p0, p1], r, n, mat, **k)

    def cable(s, p0, p1, sag=0.5, r=0.015, seg=8, n=4, mat="rubber"):
        p0, p1 = Vector(p0), Vector(p1)
        pts = []
        for i in range(seg + 1):
            t = i / seg
            q = p0.lerp(p1, t)
            q.z -= sag * 4 * t * (1 - t)
            pts.append(q)
        s.tube(pts, r, n, mat)

    def lathe(s, prof, n=24, mat="metal_white_rust", a0=0.0, a1=360.0, smooth=True, wear=0.0, caps=False, mats=None, uvr=None,
              dirt=1.0):
        """Spin a (radius, height) line around local Z. Going up the line, the outside is where the radius grows."""
        full = abs(a1 - a0) >= 359.9
        A = [rad(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        if isinstance(wear, (int, float)):
            wear = [wear] * (len(prof) - 1)
        with s._auto():
            v = 0.0
            for j in range(len(prof) - 1):
                (r0, z0), (r1, z1) = prof[j], prof[j + 1]
                L = math.hypot(r1 - r0, z1 - z0)
                if L < 1e-7:
                    continue
                rr = uvr or max((r0 + r1) / 2, 0.02)
                m = mats[j] if mats else mat
                for i in range(n):
                    a, b = A[i], (A[i + 1] if not (full and i == n - 1) else A[0])
                    au, bu = A[i], A[i + 1]
                    s.face([(r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(b), r0 * math.sin(b), z0),
                            (r1 * math.cos(b), r1 * math.sin(b), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)], m,
                           [(au * rr, v), (bu * rr, v), (bu * rr, v + L), (au * rr, v + L)], smooth=smooth, wear=wear[j], dirt=dirt)
                v += L
            if caps:
                (r0, z0), (r1, z1) = prof[0], prof[-1]
                if r0 > 1e-4:
                    s.face([(r0 * math.cos(a), r0 * math.sin(a), z0) for a in reversed(A[:n] if full else A)], mats[0] if mats else mat)
                if r1 > 1e-4:
                    s.face([(r1 * math.cos(a), r1 * math.sin(a), z1) for a in (A[:n] if full else A)], mats[-1] if mats else mat)

    def cyl(s, r, h, at=(0, 0, 0), n=16, mat="metal_rust", c=0.0, r2=None, axis=(0, 0, 1), wear=1.0, caps=True, smooth=True,
            top=None, step=None):
        """Cylinder standing on `at`, along `axis`."""
        r2 = r if r2 is None else r2
        if s.iscol:
            c, step = 0, None
        with s.at(m=Matrix.Translation(at) @ frame(axis, Y if abs(axis[2]) > 0.9 else Z)):
            with s._auto():
                zs = cuts(c, h - c, step)
                pr = [(lerp(r, r2, z / h), z) for z in zs]
                s.lathe(pr, n, mat, smooth=smooth)
                if c:
                    s.lathe([(r - c, 0), (pr[0][0], c)], n, mat, wear=wear, smooth=smooth)
                    s.lathe([(pr[-1][0], h - c), (r2 - c, h)], n, mat, wear=wear, smooth=smooth)
                if caps:
                    s.face([(p[0], p[1], h) for p in circle(r2 - c, n)], top or mat, out=(0, 0, 1))
                    s.face([(p[0], p[1], 0) for p in circle(r - c, n)], mat, out=(0, 0, -1))

    def ball(s, r, at=(0, 0, 0), n=12, m=8, mat="metal_rust", sz=1.0, z0=-90.0, z1=90.0):
        with s.at(*at):
            s.lathe([(r * math.cos(rad(lerp(z0, z1, i / m))), r * sz * math.sin(rad(lerp(z0, z1, i / m)))) for i in range(m + 1)], n, mat)

    def torus(s, R, r, at=(0, 0, 0), n=20, m=8, mat="rubber", axis=(0, 0, 1), a0=0.0, a1=360.0):
        full = abs(a1 - a0) >= 359.9
        pts = [(R * math.cos(rad(lerp(a0, a1, i / n))), R * math.sin(rad(lerp(a0, a1, i / n))), 0) for i in range(n + (0 if full else 1))]
        with s.at(m=Matrix.Translation(at) @ frame(axis, Y if abs(axis[2]) > 0.9 else Z)):
            s.tube(pts, r, m, mat, closed=full, up=(0, 0, 1))

    def sweep(s, prof, path, mat="metal_rust", up=(0, 0, 1), closed=False, open_prof=False, caps=True, wear=0.35, smooth=False,
              ups=None, uvrand=False, flip=False):
        """Profile (x = to the right of travel, y = up) pushed along a path, mitred at corners."""
        P = [Vector(p) for p in path]
        m = len(P)
        pr = list(prof) if open_prof else ccw(prof)
        rings, acc = [], [0.0]
        for i in range(m):
            a = (P[i] - P[i - 1]).normalized() if (i or closed) else (P[1] - P[0]).normalized()
            b = (P[(i + 1) % m] - P[i]).normalized() if (i < m - 1 or closed) else a
            t = a + b
            t = t.normalized() if t.length > 1e-6 else a
            u = Vector(ups[i] if ups else up)
            x = t.cross(u).normalized()
            y = x.cross(t).normalized()
            k = 1.0 / max(0.4, t.dot(b))
            rings.append([P[i] + x * (q[0] * k) + y * q[1] for q in pr])
            if i:
                acc.append(acc[-1] + (P[i] - P[i - 1]).length)
        per = [0.0]
        for i in range(1, len(pr) + 1):
            a, b = pr[i - 1], pr[i % len(pr)]
            per.append(per[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
        nk = len(pr) - 1 if open_prof else len(pr)
        gk = GRAIN.get(mat, "v")
        with s._auto(uvrand):
            ox, oy = s._uvo
            for i in range(m if closed else m - 1):
                j = (i + 1) % m
                la, lb = acc[i], acc[j] if j else acc[-1] + (P[0] - P[-1]).length
                for k in range(nk):
                    k2 = (k + 1) % len(pr)
                    q = [rings[i][k2], rings[i][k], rings[j][k], rings[j][k2]]
                    u = [(per[k + 1], la), (per[k], la), (per[k], lb), (per[k + 1], lb)]
                    if gk == "u":
                        u = [(b, a) for a, b in u]
                    u = [(a + ox, b + oy) for a, b in u]
                    if flip:
                        q.reverse()
                        u.reverse()
                    s.face(q, mat, u, wear=wear if not callable(wear) else wear(k), smooth=smooth)
            if caps and not closed and not open_prof:
                s.face(rings[0], mat, wear=0.5)
                s.face(list(reversed(rings[-1])), mat, wear=0.5)

    # -------- flat things with outlines
    def region(s, outline, holes=(), mat="concrete", step=1.0, z=0.0, down=False, grain=None, wear=0.0, jitter=0.0, seed=1,
               height=None, smooth=False, uv=None, dirt=1.0, extra=(), lines=()):
        """Flat (or with height(x, y), gently curved) piece in the local XY plane, looking up."""
        if s.iscol and height is None:
            step = None
        P, T = triangulate(outline, holes, step, jitter, seed, extra, lines)
        with s._auto():
            for t in T:
                q = [(P[i][0], P[i][1], height(*P[i]) if height else z) for i in t]
                if down:
                    q.reverse()
                s.face(q, mat, [uv(*P[i]) for i in (reversed(t) if down else t)] if uv else None, grain=grain, wear=wear,
                       smooth=smooth, dirt=dirt)

    def slab(s, outline, t, mat="concrete", side=None, bottom=None, holes=(), step=1.0, c=0.0, z=0.0, faces="tbs", grain=None,
             rough=None, rows=1, seed=1, edge=None, hole_side=None, wear=1.0, bstep=None):
        """Plate with top at z and thickness t. rough(i) gives the depth of the broken surface at outline point i.
        edge: longest edge piece along the outline (default step)."""
        O = dens(ccw(outline), None if s.iscol else (edge or step))
        H = [dens(ccw(h), None if s.iscol else (edge or step)) for h in holes]
        if s.iscol:
            c, rows = 0.0, 1
        side, bottom = side or mat, bottom or mat
        with s._auto():
            Oi = offset(O, c) if c else O
            Hi = [list(reversed(offset(list(reversed(h)), c))) if c else h for h in H]
            if "t" in faces:
                s.region(Oi, Hi, mat, step, z, grain=grain, seed=seed)
            if "b" in faces:
                s.region(O, H, bottom, bstep or step, z - t, down=True, grain=grain, seed=seed)
            for lp, li, hole in [(O, Oi, False)] + [(h, i, True) for h, i in zip(H, Hi)]:
                if "s" not in faces:
                    break
                n = len(lp)
                rng = random.Random(seed)
                nor = offset(lp, 1.0)
                rowz = [z - c - (t - c) * k / rows for k in range(rows + 1)]
                grid = []
                for k in range(rows + 1):
                    line = []
                    for i in range(n):
                        x, y = lp[i]
                        if rough and 0 < k < rows + (0 if "b" in faces else 1) and not hole:
                            q = rough(i) * rng.uniform(-1.0, 0.7)
                            x, y = x + (nor[i][0] - x) * q, y + (nor[i][1] - y) * q
                        line.append((x, y, rowz[k]))
                    grid.append(line)
                m = (hole_side or side) if hole else side
                for i in range(n):
                    j = (i + 1) % n
                    mid = ((lp[i][0] + lp[j][0]) / 2, (lp[i][1] + lp[j][1]) / 2)
                    nx, ny = lp[j][1] - lp[i][1], lp[i][0] - lp[j][0]
                    o = (-nx, -ny, 0) if hole else (nx, ny, 0)
                    if c:
                        s.face([(*li[i], z), (*lp[i], z - c), (*lp[j], z - c), (*li[j], z)], mat, out=(o[0], o[1], 1), wear=wear,
                               grain=grain)
                    for k in range(rows):
                        s.face([grid[k][i], grid[k + 1][i], grid[k + 1][j], grid[k][j]], m, out=o, wear=0.0 if c else 0.2)
        return O

    def plate(s, outline, t, mat="metal_rust", holes=(), wear=0.8, c=0.0, grain=None, back=True, z=0.0, side=None, uvrand=True,
              top=None):
        """Small flat part with its top at z + t, cheap (no inside points)."""
        O = ccw(outline)
        with s._auto(uvrand):
            Oi = offset(O, c) if c else O
            if holes:
                P, T = triangulate(Oi, holes)
                for q in T:
                    s.face([(*P[i], z + t) for i in q], top or mat, grain=grain)
                    if back:
                        s.face([(*P[i], z) for i in reversed(q)], mat, grain=grain)
            else:
                s.face([(*p, z + t) for p in Oi], top or mat, grain=grain)
                if back:
                    s.face([(*p, z) for p in reversed(O)], mat, grain=grain)
            n = len(O)
            for i in range(n):
                j = (i + 1) % n
                o = (O[j][1] - O[i][1], O[i][0] - O[j][0], 0)
                if c:
                    s.face([(*Oi[i], z + t), (*O[i], z + t - c), (*O[j], z + t - c), (*Oi[j], z + t)], mat, out=(o[0], o[1], 1), wear=wear)
                s.face([(*O[i], z + t - c), (*O[i], z), (*O[j], z), (*O[j], z + t - c)], side or mat, out=o, wear=wear * 0.6, grain=grain)
            for h in holes:
                h = ccw(h)
                for i in range(len(h)):
                    a, b = h[i], h[(i + 1) % len(h)]
                    s.face([(*a, z + t), (*a, z), (*b, z), (*b, z + t)], side or mat, out=(a[1] - b[1], b[0] - a[0], 0), wear=wear * 0.6)

    def sheet(s, w, h, mat="corrugated_rust", t=0.012, nx=3, ny=3, bend=None, wear=0.5, grain=(0, 1, 0), cut=None, uvrand=True,
              dirt=1.0, back=None, smooth=True):
        """Thin sheet, 0..w by 0..h in the local XY plane, looking up. bend(x, y) lifts it, cut(x, y) True drops a cell."""
        xs, ys = linspace(0, w, nx + 1), linspace(0, h, ny + 1)
        f = bend or (lambda x, y: 0.0)

        def q(x, y, dz):
            r = f(x, y)
            return (r[0], r[1], r[2] + dz) if isinstance(r, tuple) else (x, y, r + dz)
        have = {(i, j) for i in range(nx) for j in range(ny) if not (cut and cut((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2))}
        with s._auto(uvrand):
            ox, oy = s._uvo
            U, V = uv_axes(Z, mat, grain)

            def uv(x, y):
                p = Vector((x, y, 0))
                return (U.dot(p) + ox, V.dot(p) + oy)
            for i, j in sorted(have):
                c4 = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
                s.face([q(*p, t / 2) for p in c4], mat, [uv(*p) for p in c4], smooth=smooth, dirt=dirt)
                s.face([q(*p, -t / 2) for p in reversed(c4)], back or mat, [uv(*p) for p in reversed(c4)], smooth=smooth, dirt=dirt * 0.9)
                for (di, dj), (a, b) in (((0, -1), (0, 1)), ((1, 0), (1, 2)), ((0, 1), (2, 3)), ((-1, 0), (3, 0))):
                    if (i + di, j + dj) not in have:
                        s.face([q(*c4[a], t / 2), q(*c4[a], -t / 2), q(*c4[b], -t / 2), q(*c4[b], t / 2)], mat,
                               [uv(*c4[a]), uv(*c4[a]), uv(*c4[b]), uv(*c4[b])], wear=wear, out=(di, dj, 0) if not bend else None)

    def grid(s, fn, us, vs, mat="concrete", uv=None, smooth=True, wear=None, flip=False, skip=None, closed_u=False, dirt=1.0,
             uvo=(0.0, 0.0), swap=False, mats=None):
        """Surface fn(u, v) over two lists of parameters; looks to du x dv. UVs follow arc length in metres."""
        P = [[Vector(fn(u, v)) for v in vs] for u in us]
        nu, nv = len(us), len(vs)
        mu, mv = nu // 2, nv // 2
        if uv is None:
            au, av = [0.0], [0.0]
            for i in range(1, nu):
                au.append(au[-1] + sum((P[i][k] - P[i - 1][k]).length for k in (0, mv, nv - 1)) / 3)
            for j in range(1, nv):
                av.append(av[-1] + sum((P[k][j] - P[k][j - 1]).length for k in (0, mu, nu - 1)) / 3)

            def uvf(i, j):
                a, b = au[i] + uvo[0], av[j] + uvo[1]
                return (b, a) if swap else (a, b)
        else:
            def uvf(i, j):
                return uv(us[i], vs[j])
        with s._auto():
            for i in range(nu - 1):
                for j in range(nv - 1):
                    if skip and skip((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2):
                        continue
                    ij = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    if flip:
                        ij.reverse()
                    w = [wear(us[a], vs[b]) for a, b in ij] if wear else 0.0
                    m = mats((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2) if mats else mat
                    s.face([P[a][b] for a, b in ij], m, [uvf(a, b) for a, b in ij], smooth=smooth, wear=w, dirt=dirt)
        return P

    def shell(s, fn, us, vs, t, mat="concrete", inner=None, side=None, uv=None, smooth=True, closed_u=False, swap=False, wear=0.8,
              rim="uvUV", skip=None):
        """Curved sheet with thickness: fn(u, v) is the face that is driven on, the back lies t behind it."""
        eps = 1e-4
        U0, U1, V0, V1 = us[0], us[-1], vs[0], vs[-1]

        def nrm(u, v):
            du, dv = eps * (U1 - U0), eps * (V1 - V0)
            a = Vector(fn(min(u + du, max(U0, U1)), v)) - Vector(fn(max(u - du, min(U0, U1)), v))
            b = Vector(fn(u, min(v + dv, max(V0, V1)))) - Vector(fn(u, max(v - dv, min(V0, V1))))
            return a.cross(b).normalized()

        def back(u, v):
            return Vector(fn(u, v)) - nrm(u, v) * t
        with s._auto():
            s.grid(fn, us, vs, mat, uv, smooth, skip=skip, swap=swap)
            s.grid(back, us, vs, inner or mat, uv, smooth, flip=True, skip=skip, swap=swap)
            sm = side or mat
            for key, line in (("u", [(U0, v) for v in vs]), ("U", [(U1, v) for v in vs]), ("v", [(u, V0) for u in us]), ("V", [(u, V1) for u in us])):
                if key not in rim:
                    continue
                for a, b in zip(line, line[1:]):
                    q = [fn(*a), back(*a), back(*b), fn(*b)]
                    if key in "uV":
                        q.reverse()
                    s.face(q, sm, wear=wear)

    # -------- walls
    def wall(s, p0, p1, z0, z1, t=0.25, out="plaster_white", inn=None, holes=(), top=None, step=1.0, jamb=None, cap=None,
             mit=(True, True), ends=(False, False), cham=(0.03, 0.03), dmg=(), rel=False, grain=None, under="brick_old", inner=True,
             dirt=1.0, sill=None, cut=()):
        """Wall from p0 to p1 with its outside on the right hand side.
        holes: (a0, a1, z0, z1) with a = world x or y along the wall (distance from p0 if rel), or outlines [(a, z), ...].
        top: [(a, z), ...] broken upper edge. dmg: (a, z, ra, rz, seed) patches where the outer coat fell off.
        mit: shorten the inside for a mitred outside corner. cham: chamfer at the corner of each end."""
        p0, p1 = Vector((p0[0], p0[1])), Vector((p1[0], p1[1]))
        d = p1 - p0
        L = d.length
        d /= L
        axis = 0 if abs(d.x) > abs(d.y) else 1

        def al(a):
            return a if rel else (a - p0[axis]) * (1 if d[axis] > 0 else -1)
        F = Matrix(((d.x, -d.y, 0, p0.x), (d.y, d.x, 0, p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        # local frame: x along the wall, y into the building, z up
        H = []
        for h in holes:
            if isinstance(h[0], (int, float)):
                a, b = sorted((al(h[0]), al(h[1])))
                H.append(rect(a, h[2], b, h[3]))
            else:
                H.append([(al(q[0]), q[1]) for q in h])
        if s.iscol:
            dmg, cham, step = (), (0, 0), None
        c0, c1 = cham
        tp = [(al(a), z) for a, z in top] if top else [(0, z1), (L, z1)]
        if tp[0][0] > tp[-1][0]:
            tp.reverse()

        def topz(x):
            for (xa, za), (xb, zb) in zip(tp, tp[1:]):
                if xa <= x <= xb:
                    return za if xb - xa < 1e-9 else lerp(za, zb, (x - xa) / (xb - xa))
            return tp[0][1] if x < tp[0][0] else tp[-1][1]

        def outline(a, b):
            mid = [q for q in tp if a + 1e-4 < q[0] < b - 1e-4]
            return [(a, z0), (b, z0), (b, topz(b))] + [q for q in reversed(mid)] + [(a, topz(a))]
        ma, mb = (t if mit[0] else 0.0), (t if mit[1] else 0.0)
        Oo, Oi = outline(c0, L - c1), outline(ma, L - mb)
        Oo, Oi = dens(ccw(Oo), step), dens(ccw(Oi), step)
        Hd = [dens(ccw(h), step) for h in H]
        inn = inn or out
        jamb = jamb or out
        cap = cap or out
        pat = []
        for a, z, ra, rz, sd in dmg:
            pat.append((ccw(blob(al(a), z, ra, rz, sd, 15, 0.45)), sd))
        with s.at(m=F), s._auto():
            P, T = triangulate(Oo, Hd + [q for q, _ in pat], step)
            for q in T:
                s.face([(P[i][0], 0, P[i][1]) for i in q], out, out=(0, -1, 0), grain=grain, dirt=dirt)
            for q, sd in pat:
                for i in range(len(q)):
                    a, b = q[i], q[(i + 1) % len(q)]
                    s.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], 0.03, b[1]), (a[0], 0.03, a[1])], out,
                           out=(-(b[1] - a[1]), 0, b[0] - a[0]), wear=0.9)
                s.face([(a[0], 0.03, a[1]) for a in q], under, out=(0, -1, 0), dirt=0.85)
            if inner:
                P, T = triangulate(Oi, Hd, step)
                for q in T:
                    s.face([(P[i][0], t, P[i][1]) for i in q], inn, out=(0, 1, 0), grain=grain, dirt=dirt)
                for h in Hd:
                    for i in range(len(h)):
                        a, b = h[i], h[(i + 1) % len(h)]
                        s.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], t, b[1]), (a[0], t, a[1])],
                               (sill or jamb) if abs(b[1] - a[1]) < 0.02 and b[0] > a[0] else jamb,
                               out=(-(b[1] - a[1]), 0, b[0] - a[0]), wear=0.25)
                ot = sorted([q for q in Oo if abs(q[1] - topz(q[0])) < 1e-5 and q[1] > z0 + 1e-3])
                for a, b in zip(ot, ot[1:]):
                    def inx(x):
                        return ma + (x - c0) / max(1e-6, L - c0 - c1) * (L - ma - mb)
                    s.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (inx(b[0]), t, b[1]), (inx(a[0]), t, a[1])], cap, out=(0, 0, 1), wear=0.5)
                for k, (xo, xi) in enumerate(((c0, ma), (L - c1, L - mb))):
                    if ends[k] or s.iscol:
                        zz = cuts(z0, topz(xo), step)
                        for a, b in zip(zz, zz[1:]):
                            s.face([(xo, 0, a), (xo, 0, b), (xi, t, b), (xi, t, a)], jamb, out=(-1 if k == 0 else 1, 0, 0), wear=0.35)
                if s.iscol:
                    s.face([(c0, 0, z0), (L - c1, 0, z0), (L - mb, t, z0), (ma, t, z0)], out, out=(0, 0, -1))
            if c1 and not ends[1]:
                zz = cuts(z0, topz(L), step)
                for a, b in zip(zz, zz[1:]):
                    s.face([(L - c1, 0, a), (L, c1, a), (L, c1, b), (L - c1, 0, b)], out, out=(1, -1, 0), wear=1.0)

    # -------- bits
    def bolt(s, p, d=(0, 0, 1), r=0.02, h=0.015, mat="metal_rust"):
        if s.iscol:
            return
        with s.at(m=Matrix.Translation(p) @ frame(d)), s.part():
            c = circle(r, 6)
            s.face([(*q, h) for q in c], mat, wear=0.8)
            for i in range(6):
                a, b = c[i], c[(i + 1) % 6]
                s.face([(*a, 0), (*b, 0), (*b, h), (*a, h)], mat, wear=0.5)

    def rivet(s, p, d=(0, 0, 1), r=0.022, h=0.014, mat="metal_rust"):
        if s.iscol:
            return
        with s.at(m=Matrix.Translation(p) @ frame(d)), s.part():
            c = circle(r, 4, a0=0.6)
            for i in range(4):
                s.face([(*c[i], 0), (*c[(i + 1) % 4], 0), (0, 0, h)], mat, wear=0.8, smooth=True)

    def chunk(s, r, at=(0, 0, 0), mat="concrete_cracked", seed=None, flat=0.7, wear=0.35, dirt=1.0, rest=None):
        """Lump of rubble with its middle at `at`; rest = share of r that its lowest corner goes below `at` instead."""
        rng = random.Random(seed) if seed is not None else s.rng
        q = Quaternion((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)), rng.uniform(0, 3))
        a, b, c = r * rng.uniform(0.75, 1.25), r * rng.uniform(0.6, 1.1), r * flat * rng.uniform(0.6, 1.1)
        v = []
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1):
                    v.append(q @ Vector((x * a * rng.uniform(0.45, 1.0), y * b * rng.uniform(0.45, 1.0), z * c * rng.uniform(0.5, 1.0))))
        if rest is not None:
            dz = Vector((0, 0, min(p.z for p in v) + rest * r))
            v = [p - dz for p in v]
        ctr = sum(v, Vector()) / 8
        with s.at(*at), s.part(uvrand=True):
            for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                p = [v[i] for i in f]
                m = sum(p, Vector()) / 4 - ctr
                s.face([p[0], p[1], p[2]], mat, out=m, wear=wear, dirt=dirt)
                s.face([p[0], p[2], p[3]], mat, out=m, wear=wear, dirt=dirt)

    def rebar(s, p, d, L=0.8, bend=0.5, r=0.014, mat="metal_rust", seed=None, seg=4):
        rng = random.Random(seed) if seed is not None else s.rng
        p, d = Vector(p), Vector(d).normalized()
        side = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1.2, 0.6)))
        side = (side - d * side.dot(d)).normalized()
        pts = [p - d * 0.05]
        for i in range(1, seg + 1):
            t = i / seg
            pts.append(p + d * L * t * (1 - 0.3 * bend * t) + side * L * bend * t * t)
        s.tube(pts, r, 5, mat, caps=True)

    def sign(s, name, w, h, y=0.0, z0=0.0, x=0.0, nx=2, nz=1, bend=None, wear=0.0, uv=(0.0, 0.0, 1.0, 1.0), smooth=False):
        """Picture facing +Y, its lower edge at z0, centred on x. uv = the part of the picture to show (u0, v0, u1, v1)."""
        if s.iscol:
            return
        with s._auto():
            for i in range(nx):
                for j in range(nz):
                    q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    ps, us = [], []
                    for a, b in q:
                        u, v = a / nx, b / nz
                        px, pz = x + w / 2 - w * u, z0 + h * v
                        ps.append((px, y + (bend(u, v) if bend else 0.0), pz))
                        us.append((lerp(uv[0], uv[2], u), lerp(uv[1], uv[3], v)))
                    s.face(ps, "sign_" + name, us, wear=wear, out=(0, 1, 0), smooth=smooth)


class Both:
    """Send the same calls to several Geos, usually the visible one and the collision."""

    def __init__(s, *g):
        s.g = g

    def __getattr__(s, name):
        fs = [getattr(q, name) for q in s.g]

        def call(*a, **k):
            r = [f(*a, **k) for f in fs]
            return _Ctx(r) if hasattr(r[0], "__enter__") else r[0]
        return call


class _Ctx:
    def __init__(s, c):
        s.c = c

    def __enter__(s):
        for q in s.c:
            q.__enter__()

    def __exit__(s, *e):
        for q in reversed(s.c):
            q.__exit__(*e)


def uv_axes(n, mat, grain=None):
    gk = GRAIN.get(mat)
    if grain is not None:
        g = Vector(grain)
        t = g - n * g.dot(n)
        if t.length > 0.25:
            t.normalize()
            if gk == "u":
                return t, n.cross(t)
            return t.cross(n), t
    up = Z if abs(n.z) < 0.9 else Y
    v = (up - n * up.dot(n)).normalized()
    return v.cross(n), v


# ---------------------------------------------------------------- meshes, occlusion, export

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        if name not in MATERIALS and not name.startswith("sign_"):
            raise SystemExit("unknown material: " + name)
        m = bpy.data.materials.new(name)
        spec = MATERIALS.get(name, {})
        hexa = spec.get("flat") or spec.get("tint") or "9a9488"
        col = [((int(hexa[i:i + 2], 16) / 255.0) ** 2.2) for i in (0, 2, 4)]
        m.use_nodes = True
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b:
            b.inputs["Base Color"].default_value = (*col, 1)
            b.inputs["Roughness"].default_value = spec.get("rough", 0.8)
            b.inputs["Metallic"].default_value = spec.get("metal", 0.0)
    return m


def _hemisphere(n):
    """Cosine weighted directions around +Z, evenly spread."""
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        r, a = math.sqrt(u), i * 2.399963
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(max(0.0, 1 - u))))
    return np.array(out)


def _bvh(geos):
    P, F = [], []
    for g in geos:
        k = len(P)
        P += g.P
        ghost = getattr(g, "ghost", ())                             # materials that throw no shade: ink on something
        F += [tuple(i + k for i in f) for f, m in zip(g.F, g.FM) if g.iscol or g.mats[m] not in ghost]
    return BVHTree.FromPolygons([Vector(p) for p in P], F, epsilon=0.0)


def mesh_object(geo, name=None, origin=(0, 0, 0), sharp=38.0, blockers=None, reach=3.5, rays=36, ground=0.0, grime=0.5,
                rise=0.5, colours=True, ao=1.0, floor=0.22):
    """Geo to Blender object with vertex colours. ground = height of the soil (None: there is none)."""
    name = name or geo.name
    me = bpy.data.meshes.new(name)
    o = Vector(origin)
    me.from_pydata([(p[0] - o.x, p[1] - o.y, p[2] - o.z) for p in geo.P], [], geo.F)
    ob = bpy.data.objects.new(name, me)
    ob.location = o
    bpy.context.scene.collection.objects.link(ob)
    if geo.iscol:
        me.update()
        return ob
    nl = len(me.loops)
    for m in geo.mats:
        me.materials.append(_material(m))
    me.polygons.foreach_set("material_index", np.array(geo.FM, np.int32))
    me.polygons.foreach_set("use_smooth", np.array(geo.FS, bool))
    uv = me.uv_layers.new(name="UVMap")
    flat = np.array([c for f in geo.FU for c in f], np.float32)
    uv.data.foreach_set("uv", flat.ravel())
    me.update()
    me.set_sharp_from_angle(angle=rad(sharp))
    if not colours:
        return ob
    ln = np.zeros(nl * 3, np.float32)
    me.corner_normals.foreach_get("vector", ln)
    ln = ln.reshape(-1, 3)
    lv = np.array([i for f in geo.F for i in f], np.int64)
    key = np.round(ln * 6).astype(np.int64)
    key = lv * 4096 + (key[:, 0] + 7) * 256 + (key[:, 1] + 7) * 16 + (key[:, 2] + 7)
    _, first, inv = np.unique(key, return_index=True, return_inverse=True)
    P = np.array(geo.P)[lv[first]]
    N = ln[first]
    bvh = blockers or _bvh([geo])
    D = _hemisphere(rays)
    amb = np.zeros(len(P))
    for i in range(len(P)):
        n = N[i]
        a = np.array((0.0, 0.0, 1.0)) if abs(n[2]) < 0.9 else np.array((1.0, 0.0, 0.0))
        t = np.cross(a, n)
        t /= max(1e-9, math.sqrt(t @ t))
        b = np.cross(n, t)
        W = D[:, :1] * t + D[:, 1:2] * b + D[:, 2:] * n
        org = P[i] + n * 0.02
        ov = Vector(org)
        occ = 0.0
        for w in W.tolist():
            h = bvh.ray_cast(ov, Vector(w), reach)
            dist = h[3]
            if dist is None:
                if ground is None or w[2] > -1e-3:
                    continue
                dist = (ground - org[2]) / w[2]
                if dist > reach:
                    continue
                dist = max(dist, 0.0)
                occ += 0.8 * (1 - dist / reach) ** 1.2
            else:
                occ += (1 - dist / reach) ** 1.2
        amb[i] = 1 - occ / rays
    amb = np.clip(amb, 0, 1) ** ao
    # dirt: splash zone at the foot of walls, blotches everywhere, stains where the builder asked for them
    nz = np.array([fbm(p, 0.55, 3, 1.0) for p in P])
    nf = np.array([fbm(p, 2.2, 2, 2.0) for p in P])
    val = amb * (0.93 + 0.12 * nz + 0.05 * nf)
    if ground is not None:
        hgt = np.clip(P[:, 2] - ground, 0, None)
        side = 1 - np.clip(N[:, 2], 0, 1)
        val *= 1 - grime * side * np.exp(-hgt / rise) * (0.75 + 0.5 * nz)
    for c, r, k in geo.stains:
        q = ((P - np.array(c)) / np.array(r)) ** 2
        val *= 1 - k * np.exp(-q.sum(1) * 1.6)
    val = np.clip(val, floor, 1.0)
    dl = np.array([geo.FD[k] for k, f in enumerate(geo.F) for _ in f])
    wl = np.array([w for f in geo.FW for w in f])
    bl = np.array([geo.FB[k] for k, f in enumerate(geo.F) for _ in f])
    wn = np.clip(0.8 + 0.6 * nf, 0.25, 1.0)
    col = np.ones((nl, 4), np.float32)
    col[:, 0] = np.clip(val[inv] * dl, floor * 0.8, 1)
    col[:, 1] = np.clip(wl * wn[inv], 0, 1)
    col[:, 2] = bl
    at = me.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER")
    at.data.foreach_set("color", col.ravel())
    me.color_attributes.active_color = at
    me.color_attributes.render_color_index = 0
    return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def open_edges(ob):
    """Edges that do not have exactly two faces: 0 means closed."""
    from collections import Counter
    # weld by position first: pieces are separate, but each must close on itself
    key = {}
    idx = []
    for v in ob.data.vertices:
        k = tuple(round(c * 2000) for c in v.co)
        idx.append(key.setdefault(k, len(key)))
    n = Counter()
    for p in ob.data.polygons:
        vs = [idx[i] for i in p.vertices]
        for a, b in zip(vs, vs[1:] + vs[:1]):
            if a != b:
                n[(min(a, b), max(a, b))] += 1
    return sum(1 for c in n.values() if c % 2)


def put(tmp, path):
    """Move a finished file into place; waits while the game or its importer has the old one open."""
    for _ in range(90):
        try:
            os.replace(tmp, path)
            return path
        except OSError:
            time.sleep(1)
    raise SystemExit("cannot replace %s: another program keeps it open" % path)


def export(name, obs):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(bpy.app.tempdir, name + ".glb")
    for o in bpy.context.scene.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_image_format="NONE", export_materials="EXPORT", export_vertex_color="NAME", export_vertex_color_name="Color",
        export_all_vertex_colors=False, export_normals=True, export_tangents=False, export_texcoords=True,
        export_animations=False, export_skins=False, export_morph=False, export_cameras=False, export_lights=False,
        export_extras=False)
    return put(path, os.path.join(OUT, name + ".glb"))


def godot(p):
    """Blender point to Godot axes."""
    return [round(float(p[0]), 4), round(float(p[2]), 4) + 0.0, round(float(-p[1]), 4) + 0.0]


def write_json(name, data):
    p = os.path.join(bpy.app.tempdir, name + ".json")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    print("JSON", put(p, os.path.join(OUT, name + ".json")))


class Structure:
    """What a builder returns: the visible Geo `v`, the collision Geo `c`, both at once as `vc`, and extra nodes."""

    def __init__(s, name, seed=7, **opts):
        s.name = name
        s.v = Geo(name, seed)
        s.c = Geo(name + "_col", seed, col=True)
        s.vc = Both(s.v, s.c)
        s.extra = []
        s.opts = opts

    def node(s, name, origin, seed=3):
        """A further separate node with its own pivot; build it in world coordinates."""
        g = Geo(name, seed)
        s.extra.append((g, origin))
        return g

    def finish(s):
        geos = [s.v] + [g for g, _ in s.extra]
        bv = _bvh(geos)
        obs = [mesh_object(s.v, blockers=bv, **s.opts)]
        for g, o in s.extra:
            if g.iscol:
                obs.append(mesh_object(g, origin=o))
            else:
                obs.append(mesh_object(g, origin=o, blockers=bv, **s.opts))
        if s.c.F:
            obs.append(mesh_object(s.c))
        path = export(s.name, obs)
        lo = np.array(s.v.P).min(0)
        hi = np.array(s.v.P).max(0)
        rep = {"id": s.name, "tris": {o.name: tris(o) for o in obs}, "min": [round(float(q), 2) for q in lo],
               "max": [round(float(q), 2) for q in hi], "materials": sorted({m for g in geos for m in g.mats}),
               "col_open_edges": sum(open_edges(o) for o in obs if o.name.endswith("_col")), "kb": os.path.getsize(path) // 1024}
        print("BUILT", json.dumps(rep))
        if os.environ.get("KIT_PROFILE"):       # where do the triangles go?
            from collections import Counter
            n = Counter()
            for g in geos:
                for f, m in zip(g.F, g.FM):
                    n[g.mats[m]] += len(f) - 2
            print("PROFILE", dict(n.most_common(14)))
        return rep
