"""medkit.glb: a dented enamel first-aid tin out of a garage. One mesh, one material, one 1024 texture set.

blender -b --factory-startup -P medkit.py
1. builds the tin, unwraps it into fixed rectangles and writes down position, normal and openness of every texel
2. medkit_paint.py paints colour, normal, arm and emission from that (plain Python with numpy, scipy and Pillow)
3. both go into game/assets/pickups/medkit.glb

The normals of the mesh are those of the undented tin; the dents are in the geometry (silhouette) and in the
normal map (light). Front is +Y, the viewer's right hand there is -X.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402

SIZE = 1024
PX = 400.0                              # texels per metre on the tin
W, D, RC = 0.73, 0.35, 0.10             # half width, half depth, corner radius
Z0, ZR, Z1 = -0.50, 0.045, 0.30         # bottom, rim of the lid, top
TMP = os.path.join(k.ROOT, ".cache", "guns", "t", "medkit")
PY = os.path.join(k.ROOT, ".cache", "venv", "Scripts", "python.exe")
ID = {"strip": 1, "strip2": 2, "top": 3, "bottom": 4, "tape": 10, "tape2": 11, "plaster": 12, "steel": 20, "wire": 21, "grip": 22}

# centre, radius, depth, direction of the blow
DENTS = [((0.50, D, -0.31), 0.21, 0.040, (0, -1, 0)), ((-0.20, D, 0.285), 0.17, 0.034, (0.1, -0.7, -0.7)),
         ((-W + 0.02, D - 0.02, Z0 + 0.04), 0.26, 0.060, (0.62, -0.5, 0.6)), ((0.27, -D, -0.33), 0.25, 0.042, (0, 1, 0)),
         ((W, -0.10, 0.16), 0.20, 0.032, (-1, 0, -0.2)), ((-0.47, -0.10, Z1), 0.21, 0.026, (0, 0, -1)),
         ((W - 0.02, -D + 0.03, Z1 - 0.03), 0.17, 0.040, (-0.6, 0.6, -0.55)), ((-W, 0.05, -0.36), 0.17, 0.026, (1, 0, 0))]


def dent(p):
    """How far every point has been pushed in, as a vector, and how close it is to the middle of a blow."""
    p = np.asarray(p, float).reshape(-1, 3)
    o, c = np.zeros_like(p), np.zeros(len(p))
    for cen, r, d, way in DENTS:
        q = np.linalg.norm(p - np.asarray(cen), axis=1) / r
        a = np.where(q < 1, (1 - np.minimum(q, 1) ** 2) ** 2, 0)
        o += (a * d)[:, None] * unit(np.asarray(way, float))
        c = np.maximum(c, np.clip(1 - q, 0, 1))
    return o, c


class Skin:
    """Faces with a normal, a texel position and two loose coordinates at every corner."""

    def __init__(self):
        self.v, self.f, self.n, self.uv, self.st, self.id = [], [], [], [], [], []

    def face(self, pts, nrm, uv, st, gid):
        # triangles straight away: the dents bend the quads, and everybody has to agree on how
        o = len(self.v)
        self.v += [np.asarray(q, float) for q in pts]
        nr = [unit(np.asarray(q, float)) for q in nrm]
        for i in range(1, len(pts) - 1):
            t = (0, i, i + 1)
            self.f.append(tuple(o + j for j in t))
            self.n.append([nr[j] for j in t])
            self.uv.append([tuple(uv[j]) for j in t])
            self.st.append([tuple(st[j]) for j in t])
            self.id.append(ID[gid])

    def tris(self):
        return sum(len(q) - 2 for q in self.f)


# --------------------------------------------------------------------------------------------------------------
# the tin
# --------------------------------------------------------------------------------------------------------------
def columns():
    """Half way round: front, corner, left side, corner. (x, y, nx, ny, length so far)"""
    out, s = [], 0.0
    fx = W - RC
    fy = D - RC
    for x in np.linspace(fx, -fx, 9):
        out.append((x, D, 0.0, 1.0, fx - x))
    s = 2 * fx
    for a in (120, 150, 180):
        c, n = math.cos(rad(a)), math.sin(rad(a))
        out.append((-fx + RC * c, fy + RC * n, c, n, s + RC * rad(a - 90)))
    s += RC * PI / 2
    for y in np.linspace(fy, -fy, 5)[1:]:
        out.append((-W, y, -1.0, 0.0, s + fy - y))
    s += 2 * fy
    for a in (210, 240, 270):
        c, n = math.cos(rad(a)), math.sin(rad(a))
        out.append((-fx + RC * c, -fy + RC * n, c, n, s + RC * rad(a - 180)))
    return out, s + RC * PI / 2


def profile():
    """Bottom to top: pairs of (offset, z, normal out, normal up)."""
    rb, rt, lid = 0.045, 0.060, 0.012
    seg = []
    arc = lambda cx, cz, r, a: (cx + r * math.cos(rad(a)), cz + r * math.sin(rad(a)), math.cos(rad(a)), math.sin(rad(a)))
    p = [arc(-rb, Z0 + rb, rb, a) for a in (-90, -60, -30, 0)]
    seg += list(zip(p, p[1:]))
    zs = [Z0 + rb, -0.36, -0.26, -0.15, -0.05, ZR]
    seg += [((0, a, 1, 0), (0, b, 1, 0)) for a, b in zip(zs, zs[1:])]
    seg.append(((0, ZR, 0, -1), (0.017, ZR, 0, -1)))
    p = [(0.017, ZR, 0.75, -0.66), (0.024, ZR + 0.010, 1, 0.0), (0.021, ZR + 0.024, 0.85, 0.52), (lid, ZR + 0.035, 0.90, 0.43)]
    seg += list(zip(p, p[1:]))
    p = [(lid, ZR + 0.035, 1, 0), (lid, 0.16, 1, 0), (lid, Z1 - rt, 1, 0)]
    seg += list(zip(p, p[1:]))
    p = [arc(lid - rt, Z1 - rt, rt, a) for a in (0, 30, 60, 90)]
    seg += list(zip(p, p[1:]))
    out, t = [], 0.0
    for a, b in seg:
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        out.append((a, b, t, t + ln))
        t += ln
    return out, t


COLS, SLEN = columns()
PROF, TLEN = profile()
FLAT = PROF[-1][1][0]           # offset of the ring where the lid turns flat
RECT = {"strip": (8, 8), "strip2": (8, 8 + int(TLEN * PX) + 9), "top": (8, 8 + 2 * (int(TLEN * PX) + 9))}


def tin(sk):
    for half, name in ((1, "strip"), (-1, "strip2")):
        x0, y0 = RECT[name]
        for (a, b, t0, t1) in PROF:
            for p, q in zip(COLS, COLS[1:]):
                cs = [(p, a, t0), (q, a, t0), (q, b, t1), (p, b, t1)]
                pts, nrm, uv, st = [], [], [], []
                for (x, y, nx, ny, s), (o, z, nr, nz), t in cs:
                    pts.append((half * (x + nx * o), half * (y + ny * o), z))
                    nrm.append((half * nx * nr, half * ny * nr, nz))
                    uv.append((x0 + s * PX, y0 + (TLEN - t) * PX))
                    st.append((s, t))
                sk.face(pts, nrm, uv, st, name)
    ring = [(h * (x + nx * FLAT), h * (y + ny * FLAT)) for h in (1, -1) for x, y, nx, ny, s in COLS[:-1]]
    inner = [(x, y) for x in np.linspace(-0.55, 0.55, 8) for y in (-0.19, 0.0, 0.19)]
    cap(sk, ring, inner, Z1, 1, "top", RECT["top"], PX)
    rb = PROF[0][0][0]
    low = [(h * (x + nx * rb), h * (y + ny * rb)) for h in (1, -1) for x, y, nx, ny, s in COLS[:-1]]
    cap(sk, low, [], Z0, -1, "bottom", RECT["bottom"], PX / 2)


def cap(sk, ring, inner, z, up, name, at, ppm):
    pts = [Vector(q) for q in ring + inner]
    n = len(ring)
    vs, _, fs, *_ = delaunay_2d_cdt(pts, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-6)
    xm, ym = max(q[0] for q in ring), max(q[1] for q in ring)
    for f in fs:
        q = [vs[i] for i in f]
        ar = sum(q[i].x * q[(i + 1) % len(q)].y - q[(i + 1) % len(q)].x * q[i].y for i in range(len(q)))
        if ar * up < 0:
            q = q[::-1]
        uv = [(at[0] + (xm - w.x) * ppm, at[1] + (ym + w.y if up > 0 else ym - w.y) * ppm) for w in q]
        sk.face([(w.x, w.y, z) for w in q], [(0, 0, up)] * len(q), uv, [(-w.x, -w.y if up > 0 else w.y) for w in q], name)


RECT["bottom"] = (8 + int(2 * (W + FLAT) * PX) + 12, RECT["top"][1])


# --------------------------------------------------------------------------------------------------------------
# things on the tin
# --------------------------------------------------------------------------------------------------------------
def strip(sk, mid, nrm, across, w, name, at, ppm, thick=0.0045, lift=(0, 0), wob=0.0, seed=1):
    """Tape along a path: mid and nrm per station, across = unit vector over its width."""
    r = np.random.RandomState(seed)
    mid, nrm = np.asarray(mid, float), unit(np.asarray(nrm, float))
    ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]
    ac = np.asarray(across, float)
    ac = np.broadcast_to(ac, mid.shape)
    lo = mid + nrm * thick
    lo[0] += nrm[0] * lift[0]
    lo[-1] += nrm[-1] * lift[1]
    e = [lo - ac * w / 2, lo + ac * w / 2]
    for side_ in (0, 1):        # torn ends are never square
        e[side_][0] += unit(lo[0] - lo[1]) * r.uniform(0, 0.022)
        e[side_][-1] += unit(lo[-1] - lo[-2]) * r.uniform(0, 0.022)
    uv = lambda i, s: (at[0] + (s * w) * ppm, at[1] + ln[i] * ppm)
    m = len(mid)
    for i in range(m - 1):
        quad = [(i, 0), (i, 1), (i + 1, 1), (i + 1, 0)]
        p = [e[s][j] for j, s in quad]
        if np.cross(p[1] - p[0], p[3] - p[0]) @ nrm[i] < 0:
            quad = quad[::-1]
            p = p[::-1]
        sk.face(p, [nrm[j] for j, s in quad], [uv(j, s) for j, s in quad], [(ln[j], (s - 0.5) * w) for j, s in quad], name)
        for s in (0, 1):
            q = [e[s][i], e[s][i + 1], e[s][i + 1] - nrm[i + 1] * (thick + 0.006), e[s][i] - nrm[i] * (thick + 0.006)]
            sd = ac[i] * (1 if s else -1)
            ix = [(i, 0), (i + 1, 0), (i + 1, 1), (i, 1)]
            if np.cross(q[1] - q[0], q[3] - q[0]) @ sd < 0:
                q, ix = q[::-1], ix[::-1]
            sk.face(q, [unit(sd + nrm[i] * 0.6)] * 4, [(uv(j, s)[0] + (0.8 if s == 0 else -0.8) * (1 - b), uv(j, s)[1]) for j, b in ix],
                    [(ln[j], (s - 0.5) * w) for j, b in ix], name)
    return ln[-1]


def tapes(sk):
    # one where the second latch used to be, holding the lid down
    x = -0.505
    o = 0.012
    st = [((0.085, Z1), (0, 0, 1)), ((0.20, Z1), (0, 0, 1)), ((D + FLAT, Z1), (0, 0, 1))]
    c = (D + o - 0.060, Z1 - 0.060)
    st += [((c[0] + 0.060 * math.cos(rad(a)), c[1] + 0.060 * math.sin(rad(a))), (0, math.cos(rad(a)), math.sin(rad(a)))) for a in (60, 30, 0)]
    st += [((D + o, 0.13), (0, 1, 0)), ((D + 0.0245, ZR + 0.012), (0, 1, 0.1)), ((D + 0.017, ZR - 0.018), (0, 1, -0.3)), ((D + 0.001, ZR - 0.048), (0, 1, -0.1)), ((D, -0.042), (0, 1, 0))]
    mid = [(x + 0.022 * (i / 10 - 0.5), y, z) for i, ((y, z), n) in enumerate(st)]
    a = strip(sk, mid, [n for _, n in st], (1, 0.0, 0.0), 0.128, "tape", RECT["tape"], PX, lift=(0.0, 0.010), seed=3)
    # one round the back corner, over a crack
    mid, nrm, acr = [], [], []
    cols = [q for q in COLS if q[4] > 1.05 and q[4] < 1.75]
    for i, (px_, py_, nx, ny, s) in enumerate(cols):
        z = -0.40 - 0.05 * (s - 1.3)
        mid.append((-px_, -py_, z))
        nrm.append((-nx, -ny, 0))
        tan = np.array((ny, -nx, 0.0)) * -1
        acr.append(unit(np.cross(unit(tan + np.array((0, 0, -0.05))), (-nx, -ny, 0))))
    b = strip(sk, mid, nrm, np.array(acr), 0.118, "tape2", RECT["tape2"], PX, lift=(0.006, 0.0), seed=8)
    return a, b


def plaster(sk, at=(0.50, -0.315), deg=24.0, ln=0.34, w=0.105, ppm=480.0):
    """Sticking plaster across the first dent: it bridges the hole instead of following it."""
    x0, y0 = RECT["plaster"]
    c, s = math.cos(rad(deg)), math.sin(rad(deg))
    n = 6
    ends = [(ln / 2 - w / 2 + w / 2 * math.sin(PI * i / n), w / 2 * math.cos(PI * i / n)) for i in range(n + 1)]
    out = np.array(ends + [(-a, -b) for a, b in ends])
    pad = np.array([(0.058, 0.040), (0.066, 0.0), (0.058, -0.040), (-0.058, -0.040), (-0.066, 0.0), (-0.058, 0.040)])
    rings = [(out, -0.004), (out * (1 - 0.004 / np.abs(out).max(0)), 0.0045), (out * 0.93, 0.0060)]

    def pos(q, h):
        a, b = q
        p = np.array((at[0] - a * c + b * s, D, at[1] + a * s + b * c))
        d, _ = dent(p)
        return p + np.array((0, h, 0)) + d[0] * 0.30

    m = len(out)
    for (r0, h0), (r1, h1) in zip(rings, rings[1:]):
        for i in range(m):
            j = (i + 1) % m
            q = [(r0[i], h0), (r0[j], h0), (r1[j], h1), (r1[i], h1)]
            put(sk, [pos(*t) for t in q], [t[0] for t in q], (x0, y0), ppm, ln, w, tilt=0.6 if h0 < 0 else 0.1)
    # pad under the cloth
    in_, ih = rings[-1]
    pts = [Vector(q) for q in in_] + [Vector(q) for q in pad]
    vs, _, fs, *_ = delaunay_2d_cdt(pts, [(i, (i + 1) % m) for i in range(m)] + [(m + i, m + (i + 1) % 6) for i in range(6)], [], 1, 1e-6)
    for f in fs:
        q = [np.array(vs[i]) for i in f]
        h = [0.0135 if i >= m else ih for i in f]
        put(sk, [pos(t, z) for t, z in zip(q, h)], q, (x0, y0), ppm, ln, w)


def put(sk, p, ab, at, ppm, ln, w, tilt=0.0):
    if np.cross(p[1] - p[0], p[2] - p[0])[1] < 0:
        p, ab = p[::-1], ab[::-1]
    nr = [unit(np.array((-tilt * np.sign(a) * (abs(a) > ln / 2 - w / 2), 1.0, tilt * np.sign(b) * (abs(b) > w * 0.3)))) for a, b in ab]
    # the strip lies upright in the texture: length runs down
    sk.face(p, nr, [(at[0] + (b + w / 2) * ppm, at[1] + (a + ln / 2) * ppm) for a, b in ab], [tuple(t) for t in ab], "plaster")


def pipe(sk, path, r, n, name, at, ppm, scale=None):
    """Round bar with its skin laid out flat: length to the right, girth downwards."""
    P = np.asarray(path, float)
    tn = unit(np.gradient(P, axis=0))
    ref = np.array((0, 1.0, 0))
    ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    rr = np.full(len(P), r) if scale is None else r * np.asarray(scale, float)
    for i in range(len(P) - 1):
        for j in range(n):
            pts, nr, uv, st = [], [], [], []
            for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)):
                u = unit(np.cross(tn[a], ref))
                w = np.cross(tn[a], u)
                an = TAU * b / n
                q = u * math.cos(an) + w * math.sin(an)
                pts.append(P[a] + q * rr[a])
                nr.append(q)
                uv.append((at[0] + ln[a] * ppm, at[1] + (TAU * r * b / n) * ppm))
                st.append((ln[a], TAU * r * b / n))
            if np.cross(pts[1] - pts[0], pts[3] - pts[0]) @ nr[0] < 0:
                pts, nr, uv, st = pts[::-1], nr[::-1], uv[::-1], st[::-1]
            sk.face(pts, nr, uv, st, name)
    for a, sg in ((0, -1), (len(P) - 1, 1)):
        u = unit(np.cross(tn[a], ref))
        w = np.cross(tn[a], u)
        rim = [P[a] + (u * math.cos(TAU * j / n) + w * math.sin(TAU * j / n)) * rr[a] for j in range(n)]
        if np.cross(rim[1] - rim[0], rim[2] - rim[0]) @ (tn[a] * sg) < 0:
            rim = rim[::-1]
        c = (at[0] + ln[a] * ppm, at[1] + 3)
        sk.face(rim, [tn[a] * sg] * n, [(c[0] - 2 * sg * (j % 2), c[1] + j) for j in range(n)], [(ln[a], 0.0)] * n, name)


def hardware():
    """Latch, hinges and handle brackets as ordinary kit geometry, (geo, name)."""
    out = []
    # snap latch on the viewer's left
    x, y = 0.505, D
    out.append(box(0.135, 0.014, 0.090, 0.004, 1, "metal").move(x, y + 0.006, -0.018))
    lever = [(y + 0.013, -0.052), (y + 0.030, -0.066), (y + 0.036, -0.062), (y + 0.034, -0.030), (y + 0.041, 0.020), (y + 0.041, 0.085),
             (y + 0.034, 0.128), (y + 0.018, 0.140), (y + 0.014, 0.134), (y + 0.029, 0.118), (y + 0.031, 0.080), (y + 0.030, 0.022), (y + 0.022, -0.030)]
    out.append(xplate(lever, x - 0.043, x + 0.043, 0, mat="metal"))
    out.append(box(0.105, 0.022, 0.030, 0.004, 1, "metal").move(x, y + 0.018, 0.150))
    # hinges
    for hx in (-0.42, 0.42):
        y = -D
        out.append(cyl(0.017, 0.170, 8, mat="metal").rot("y", 90).move(hx, y - 0.026, ZR + 0.004))
        out.append(box(0.150, 0.010, 0.070, 0.003, 1, "metal").move(hx, y - 0.004, ZR - 0.045))
        out.append(box(0.150, 0.010, 0.066, 0.003, 1, "metal").move(hx, y - 0.016, ZR + 0.062))
    # brackets of the handle
    for bx in (-0.345, 0.345):
        out.append(box(0.115, 0.090, 0.010, 0.003, 1, "metal").move(bx, 0, Z1 + 0.004))
        strap = [(-0.030, Z1 + 0.006), (-0.026, Z1 + 0.030), (0.0, Z1 + 0.041), (0.026, Z1 + 0.030), (0.030, Z1 + 0.006)]
        out.append(xplate(strap, bx - 0.022, bx + 0.022, 0, mat="metal"))
    return out


HANDLE_TILT = -14.0


def handle(sk):
    z = Z1 + 0.018
    top = 0.466
    half = [(0.308, z), (0.384, z), (0.402, z + 0.007), (0.410, z + 0.024), (0.406, z + 0.048), (0.366, top - 0.040), (0.350, top - 0.016), (0.328, top - 0.003), (0.300, top)]
    path = [(-x, 0.0, h) for x, h in half] + [(x, 0.0, h) for x, h in half[::-1]]
    m = T(0, 0, z) @ R("x", HANDLE_TILT) @ T(0, 0, -z)
    mv = lambda p: (m @ np.append(np.asarray(p, float), 1))[:3]
    pipe(sk, [mv(p) for p in path], 0.0115, 6, "wire", RECT["wire"], PX)
    xs = [-0.185, -0.180, -0.165, 0.165, 0.180, 0.185]
    pipe(sk, [mv((x, 0, top)) for x in xs], 0.029, 8, "grip", RECT["grip"], PX, scale=[0.45, 0.85, 1.0, 1.0, 0.85, 0.45])


def corners_of(geo):
    """Triangles or quads with weighted normals, by way of the kit."""
    ob = k.finish("tmp", geo, 1, 0.1, ao=False)
    me = ob.data
    cn = np.empty(len(me.loops) * 3)
    me.corner_normals.foreach_get("vector", cn)
    cn = cn.reshape(-1, 3)
    for p in me.polygons:
        yield [np.array(me.vertices[me.loops[i].vertex_index].co) for i in p.loop_indices], cn[list(p.loop_indices)], np.array(p.normal)
    bpy.data.objects.remove(ob)


def pack(sk, geos, region, ppm, gap=3):
    """Box-projected islands of the hardware on shelves inside region (x, y, w, h)."""
    isl = {}
    for gi, g in enumerate(geos):
        for pts, nr, fn in corners_of(g):
            ax = int(np.argmax(np.abs(fn)))
            sg = 1 if fn[ax] > 0 else -1
            up = np.array((0, 0, 1.0)) if ax != 2 else np.array((0, 1.0, 0))
            n = np.zeros(3)
            n[ax] = sg
            right = np.cross(-n, up)
            isl.setdefault((gi, ax, sg), []).append((pts, nr, [(p @ right, -(p @ up)) for p in pts]))
    rec = []
    for key, fs in isl.items():
        a = np.array([q for f in fs for q in f[2]])
        rec.append((a.max(0) - a.min(0), a.min(0), fs))
    rec.sort(key=lambda q: -q[0][1])
    x, y, hh = region[0], region[1], 0
    for (w, h), lo, fs in rec:
        pw, ph = w * ppm + gap, h * ppm + gap
        if x + pw > region[0] + region[2]:
            x, y, hh = region[0], y + hh, 0
        if y + ph > region[1] + region[3]:
            raise SystemExit("Error: hardware does not fit its part of the texture")
        for pts, nr, uv in fs:
            q = [(x + (u - lo[0]) * ppm + gap / 2, y + (v - lo[1]) * ppm + gap / 2) for u, v in uv]
            sk.face(pts, nr, q, [(u, v) for u, v in uv], "steel")
        x, hh = x + pw, max(hh, ph)
    return y + hh


# --------------------------------------------------------------------------------------------------------------
# texels
# --------------------------------------------------------------------------------------------------------------
def rasterise(sk):
    """What lies under every texel: position, normal, loose coordinates and part number."""
    pos, nrm, st = np.zeros((SIZE, SIZE, 3), np.float32), np.zeros((SIZE, SIZE, 3), np.float32), np.zeros((SIZE, SIZE, 2), np.float32)
    gid = np.zeros((SIZE, SIZE), np.int16)
    best = np.full((SIZE, SIZE), -9.0)
    for f, n, uv, s, i in zip(sk.f, sk.n, sk.uv, sk.st, sk.id):
        for c in range(1, len(f) - 1):
            t = (0, c, c + 1)
            a, b, d = (np.array(uv[q]) for q in t)
            den = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1])
            if abs(den) < 1e-6:
                continue
            lo, hi = np.floor(np.minimum(np.minimum(a, b), d)).astype(int) - 1, np.ceil(np.maximum(np.maximum(a, b), d)).astype(int) + 1
            lo, hi = np.maximum(lo, 0), np.minimum(hi, SIZE)
            if (hi <= lo).any():
                continue
            X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
            u = ((X - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (Y - a[1])) / den
            v = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / den
            w = 1 - u - v
            m = np.minimum(np.minimum(u, v), w)
            size = math.sqrt(abs(den))
            ok = m * size > -0.9            # a little over the edge
            sl = (slice(lo[1], hi[1]), slice(lo[0], hi[0]))
            ok &= m > best[sl]
            if not ok.any():
                continue
            best[sl][ok] = m[ok]
            for tgt, src in ((pos, [sk.v[f[q]] for q in t]), (nrm, [n[q] for q in t]), (st, [np.array(s[q]) for q in t])):
                tgt[sl][ok] = (w[..., None] * src[0] + u[..., None] * src[1] + v[..., None] * src[2])[ok]
            gid[sl][ok] = i
    return pos, unit(nrm), st, gid


def openness(sk, pos, nrm, gid, rays=48, reach=0.32, step=3):
    bvh = BVHTree.FromPolygons([tuple(p) for p in sk.v], sk.f)
    dirs = k._hemisphere(rays)
    out = np.full((SIZE // step + 1, SIZE // step + 1), np.nan, np.float32)
    ys, xs = np.nonzero(gid[::step, ::step])
    for y, x in zip(ys, xs):
        p, n = pos[y * step, x * step].astype(float), nrm[y * step, x * step].astype(float)
        a = np.array((0, 0, 1.0)) if abs(n[2]) < 0.9 else np.array((1.0, 0, 0))
        t = np.cross(a, n)
        t /= np.linalg.norm(t)
        w = dirs @ np.array((t, np.cross(n, t), n))
        o = Vector(p + n * 0.004)
        c = 0.0
        for q in w:
            h = bvh.ray_cast(o, Vector(q), reach)[3]
            if h is not None:
                c += 1 - h / reach
        out[y, x] = 1 - c / rays
    return out


def build():
    os.makedirs(TMP, exist_ok=True)
    right = RECT["strip"][0] + int(SLEN * PX) + 12
    RECT["tape"], RECT["tape2"], RECT["plaster"] = (right, 8), (right + 60, 8), (right + 116, 8)
    y = RECT["bottom"][1] + int(2 * (D + PROF[0][0][0]) * PX / 2) + 10
    RECT["wire"], RECT["grip"] = (RECT["bottom"][0], y), (RECT["bottom"][0], y + 38)
    sk = Skin()
    tin(sk)
    body = len(sk.v)
    tris = [("tin", sk.tris())]
    tapes(sk)
    tris.append(("tape", sk.tris()))
    plaster(sk)
    tris.append(("plaster", sk.tris()))
    handle(sk)
    tris.append(("handle", sk.tris()))
    end = pack(sk, hardware(), (right, 300, SIZE - right - 6, 420), 330.0)
    tris.append(("hardware", sk.tris()))
    print("MEDKIT triangles so far", tris, "hardware ends at", int(end), "strip", int(SLEN * PX), "x", int(TLEN * PX), {a: b for a, b in RECT.items()})
    pos, nrm, st, gid = rasterise(sk)
    push = np.zeros((SIZE, SIZE), np.float32)
    near = np.zeros((SIZE, SIZE), np.float32)
    m = (gid > 0) & (gid < 10)
    o, c = dent(pos[m])
    push[m], near[m] = (o * nrm[m]).sum(1), c
    # now the blows fall on the metal as well
    v = np.array(sk.v)
    v[:body] += dent(v[:body])[0]
    sk.v = list(v)
    ao = openness(sk, rasterise(sk)[0], nrm, gid)
    ppm = np.full((SIZE, SIZE), PX, np.float32)
    ppm[gid == ID["bottom"]] = PX / 2
    ppm[gid == ID["plaster"]] = 480.0
    ppm[gid == ID["steel"]] = 330.0
    np.savez(os.path.join(TMP, "texels.npz"), pos=pos, nrm=nrm, st=st, gid=gid, push=push, near=near, ao=ao, ppm=ppm)
    json.dump({"PX": PX, "W": W, "D": D, "RC": RC, "Z0": Z0, "ZR": ZR, "Z1": Z1, "SLEN": SLEN, "TLEN": TLEN, "RECT": RECT, "ID": ID,
               "zt": [[a[1], t0] for a, b, t0, t1 in PROF] + [[PROF[-1][1][1], TLEN]]}, open(os.path.join(TMP, "layout.json"), "w"))
    return sk


def mesh_of(sk):
    me = bpy.data.meshes.new("medkit")
    # share corners again wherever everything but the texture agrees
    key, idx, vs = {}, [], []
    for p in sk.v:
        q = tuple(np.round(p, 5))
        if q not in key:
            key[q] = len(vs)
            vs.append(tuple(p))
        idx.append(key[q])
    fs, keep = [], []
    for i, f in enumerate(sk.f):
        q = tuple(idx[j] for j in f)
        if len(set(q)) == len(q):
            fs.append(q)
            keep.append(i)
    me.from_pydata(vs, [], fs)
    me.polygons.foreach_set("use_smooth", [True] * len(fs))
    ul = me.uv_layers.new(name="UVMap")
    ul.data.foreach_set("uv", [q for i in keep for u, v in sk.uv[i] for q in (u / SIZE, 1 - v / SIZE)])
    me.normals_split_custom_set([tuple(n) for i in keep for n in sk.n[i]])
    me.update()
    ob = bpy.data.objects.new("medkit", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def material():
    m = bpy.data.materials.new("medkit")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    p = next(n for n in N if n.type == "BSDF_PRINCIPLED")

    def tex(name, data):
        im = bpy.data.images.load(os.path.join(TMP, "medkit_%s.png" % name))
        im.name = "medkit_" + name
        if data:
            im.colorspace_settings.name = "Non-Color"
        t = N.new("ShaderNodeTexImage")
        t.image = im
        return t.outputs[0]

    L.new(tex("diff", False), p.inputs["Base Color"])
    nm = N.new("ShaderNodeNormalMap")
    L.new(tex("nor", True), nm.inputs["Color"])
    L.new(nm.outputs[0], p.inputs["Normal"])
    sp = N.new("ShaderNodeSeparateColor")
    L.new(tex("arm", True), sp.inputs[0])
    L.new(sp.outputs[1], p.inputs["Roughness"])
    L.new(sp.outputs[2], p.inputs["Metallic"])
    g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gn = N.new("ShaderNodeGroup")
    gn.node_tree = g
    L.new(sp.outputs[0], gn.inputs[0])
    L.new(tex("emit", False), p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 1.0
    return m


if __name__ == "__main__":
    gk.reset()
    sk = build()
    subprocess.run([PY, os.path.join(gk.HERE, "medkit_paint.py"), TMP], check=True)
    ob = mesh_of(sk)
    ob.data.materials.append(material())
    lo, hi = np.array(sk.v).min(0), np.array(sk.v).max(0)
    path = os.path.join(k.OUT_PICKUPS if "draft" not in sys.argv else TMP, "medkit.glb")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_image_format="AUTO", export_materials="EXPORT",
                              export_vertex_color="NONE", export_normals=True, export_tangents=False, export_animations=False, export_extras=False)
    print("MEDKIT tris %d  size %.3f x %.3f x %.3f  z %.3f..%.3f  %d KB" % (k.tri_count(ob), *(hi - lo), lo[2], hi[2], os.path.getsize(path) // 1024))
