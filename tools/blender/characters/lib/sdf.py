"""Sculpting with distance fields: heavy moulded shapes from a few primitives, soft unions, sampled meshes,
and a sparse surface-nets mesher. Everything takes points (n,3) in metres and returns distances (negative = inside)."""
from .common import np, norm, smoothstep
from .part import Part

BIG = 1.0
EXACT = 0.0  # > 0: every shape is worked out at least this far round its box and has no pull at all beyond (no steps in wide blends)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


class Shape:
    """A field with a bounding box: far away it only answers with the distance to the box."""

    def __init__(self, fn, lo, hi, margin=0.05):
        self.fn, self.lo, self.hi, self.m = fn, np.asarray(lo, float), np.asarray(hi, float), margin

    def __call__(self, P):
        q = np.maximum(np.maximum(self.lo - P, P - self.hi), 0)
        far = np.sqrt((q * q).sum(1))
        near = far < max(self.m, EXACT)
        out = np.maximum(far, self.m) if EXACT <= 0 else far + BIG
        if near.any():
            out[near] = self.fn(P[near])
        return out


def bounds(shapes, pad=0.02):
    return np.min([s.lo for s in shapes], 0) - pad, np.max([s.hi for s in shapes], 0) + pad


def blend(*items):
    """[(shape, k), ...]: soft union in order; k = 0 hard."""
    sh = [s for s, _ in items]
    lo, hi = bounds(sh, 0.0)

    def f(P):
        d = sh[0](P)
        for s, k in items[1:]:
            e = s(P)
            d = np.minimum(d, e) if k <= 0 else smin(d, e, k)
        return d
    return Shape(f, lo, hi, 0.06)


def minus(a, b, k=0.0):
    return Shape(lambda P: np.maximum(a(P), -b(P)) if k <= 0 else smax(a(P), -b(P), k), a.lo, a.hi, a.m)


def offset(a, r):
    return Shape(lambda P: a(P) - r, a.lo - max(r, 0), a.hi + max(r, 0), a.m)


# ---------------------------------------------------------------- primitives
def _loc(P, c, R):
    q = P - np.asarray(c, float)
    return q if R is None else q @ R


def _box_of(c, r, R=None):
    c, r = np.asarray(c, float), np.asarray(r, float)
    e = r if R is None else np.abs(R) @ r
    return c - e, c + e


def ellipsoid(c, r, R=None):
    r = np.asarray(r, float) * np.ones(3)

    def f(P):
        q = _loc(P, c, R)
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1)
        return np.where(k1 < 1e-9, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
    return Shape(f, *_box_of(c, r, R))


def box(c, half, r=0.0, R=None):
    half = np.asarray(half, float)

    def f(P):
        q = np.abs(_loc(P, c, R)) - (half - r)
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return Shape(f, *_box_of(c, half, R))


def cone(a, b, ra, rb, sq=None):
    """Round cone from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax = b - a
    L = np.linalg.norm(ax)
    ax = ax / max(L, 1e-9)
    s = np.clip((ra - rb) / max(L, 1e-9), -0.99, 0.99)
    c = np.sqrt(1 - s * s)

    def f(P):
        q = P - a
        t = q @ ax
        r = np.sqrt(np.maximum((q * q).sum(1) - t * t, 0))
        # distance to the slanted side, ends by spheres
        k = t * c - r * (-s) * 1.0
        k = t * c + 0 * r
        u = (t * 1.0 - r * s / c)
        side = r * c + t * s - ra
        d = np.where(u < 0, np.sqrt(t * t + r * r) - ra, np.where(u > L, np.sqrt((t - L) ** 2 + r * r) - rb, side))
        return d
    m = max(ra, rb)
    return Shape(f, np.minimum(a - ra, b - rb), np.maximum(a + ra, b + rb), 0.05 + 0 * m)


def chain(pts, radii, k=0.0):
    """Capsules along a polyline."""
    s = [cone(pts[i], pts[i + 1], radii[i], radii[i + 1]) for i in range(len(pts) - 1)]
    return blend(*[(x, k) for x in s])


def torus(c, R0, r0, R=None, sq=(1, 1)):
    """Ring in the local XY plane."""
    def f(P):
        q = _loc(P, c, R)
        x, y = q[:, 0] / sq[0], q[:, 1] / sq[1]
        return np.hypot(np.hypot(x, y) - R0, q[:, 2]) - r0
    e = np.array([(R0 + r0) * sq[0] + r0, (R0 + r0) * sq[1] + r0, r0])
    return Shape(f, *_box_of(c, e, R))


class Tube(Shape):
    """Soft-cornered tube along a straight axis. st: rows (t, rx, ryf, ryb, ox, oy, n); t in metres from a.
    Local axes: X = xdir, Z = axis, Y = Z x X. ryf is the half depth on the +Y side."""

    def __init__(self, a, axis, xdir, st, rnd=0.01, disp=None, margin=0.05):
        from scipy.interpolate import PchipInterpolator
        a = np.asarray(a, float)
        z = norm(np.asarray(axis, float))
        x = np.asarray(xdir, float)
        x = norm(x - x @ z * z)
        self.a, self.R = a, np.stack([x, np.cross(z, x), z], -1)
        st = np.array([list(s) + [0, 0, 2.0][len(s) - 4:] if len(s) < 7 else s for s in st], float)
        self.t0, self.t1 = st[0, 0], st[-1, 0]
        self.tt = np.linspace(self.t0, self.t1, 400)
        self.st = PchipInterpolator(st[:, 0], st[:, 1:])(self.tt)
        self.rnd, self.disp = rnd, disp
        r = self.st[:, :3].max(0)
        o = np.abs(self.st[:, 3:5]).max(0)
        c = a + z * 0.5 * (self.t0 + self.t1)
        lo, hi = _box_of(c, [r[0] + o[0], max(r[1], r[2]) + o[1], 0.5 * (self.t1 - self.t0)], self.R)
        super().__init__(self.field, lo - 0.012, hi + 0.012, margin)

    def local(self, P):
        """x, y, t, and r relative to the skin (1 = on it)."""
        q = (P - self.a) @ self.R
        t = np.clip(q[:, 2], self.t0, self.t1)
        v = [np.interp(t, self.tt, self.st[:, k]) for k in range(6)]
        x, y = q[:, 0] - v[3], q[:, 1] - v[4]
        ry = np.where(y > 0, v[1], v[2])
        n = v[5]
        u = ((np.abs(x) / v[0]) ** n + (np.abs(y) / ry) ** n + 1e-12) ** (1 / n)
        return x, y, q[:, 2], u, np.minimum(v[0], ry)

    def field(self, P):
        x, y, t, u, rm = self.local(P)
        rho = np.hypot(x, y)
        d = np.where(u < 0.05, -rm * 0.95, rho - rho / np.maximum(u, 0.05))
        d = np.maximum(d, -rm)
        if self.disp is not None:
            d = d - self.disp(P, np.arctan2(x, y), t)
        e = np.maximum(self.t0 - t, t - self.t1)
        r = self.rnd
        a, b = d + r, e + r
        return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r


# ---------------------------------------------------------------- sampled fields
class Grid(Shape):
    def __init__(self, v, org, h):
        self.v, self.org, self.h = v.astype(np.float32), np.asarray(org, float), h
        hi = self.org + h * (np.array(v.shape) - 1)
        super().__init__(self.sample, self.org + 1.01 * h, hi - 1.01 * h, 0.0)

    def __call__(self, P):
        q = np.maximum(np.maximum(self.lo - P, P - self.hi), 0)
        far = np.sqrt((q * q).sum(1))
        return self.sample(np.clip(P, self.lo, self.hi)) + far

    def sample(self, P):
        from scipy.ndimage import map_coordinates
        return map_coordinates(self.v, ((P - self.org) / self.h).T, order=1, mode="nearest").astype(float)

    def smooth(self, s):
        from scipy.ndimage import gaussian_filter
        self.v = gaussian_filter(self.v, s / self.h)
        return self


def _winding(co, tri, lo, h, n):
    """How often a closed mesh goes round every sample of a grid: counted along lines in x, exact, no nearest-face guessing."""
    import numba as nb

    @nb.njit(cache=False)
    def run(co, tri, lo, h, nx, ny, nz):
        W = np.zeros((nx, ny, nz), np.int16)
        oy, oz = lo[1] + 1.37e-7, lo[2] + 2.11e-7  # never exactly through a corner
        for t in range(len(tri)):
            a, b, c = co[tri[t, 0]], co[tri[t, 1]], co[tri[t, 2]]
            d = (b[1] - a[1]) * (c[2] - a[2]) - (c[1] - a[1]) * (b[2] - a[2])
            if d == 0:
                continue
            j0 = max(int(np.ceil((min(a[1], b[1], c[1]) - oy) / h)), 0)
            j1 = min(int(np.floor((max(a[1], b[1], c[1]) - oy) / h)), ny - 1)
            k0 = max(int(np.ceil((min(a[2], b[2], c[2]) - oz) / h)), 0)
            k1 = min(int(np.floor((max(a[2], b[2], c[2]) - oz) / h)), nz - 1)
            for j in range(j0, j1 + 1):
                y = oy + j * h
                for k in range(k0, k1 + 1):
                    z = oz + k * h
                    u = ((y - a[1]) * (c[2] - a[2]) - (c[1] - a[1]) * (z - a[2])) / d
                    v = ((b[1] - a[1]) * (z - a[2]) - (y - a[1]) * (b[2] - a[2])) / d
                    if u < 0 or v < 0 or u + v > 1:
                        continue
                    i = int(np.ceil((a[0] + u * (b[0] - a[0]) + v * (c[0] - a[0]) - lo[0]) / h))  # first sample behind the face
                    if i < nx:
                        W[max(i, 0), j, k] += -1 if d > 0 else 1
        for i in range(1, nx):
            W[i] += W[i - 1]
        return W
    return run(np.ascontiguousarray(co), np.ascontiguousarray(tri.astype(np.int64)), np.asarray(lo, float), h, *[int(x) for x in n])


def _split(part, edge):
    """The same flat faces in small pieces: the search for the nearest one goes by their centres."""
    from .part import Part
    A = part.co[part.lv[part.tris()]]
    out = []
    while len(A):
        L = np.linalg.norm(A - A[:, [1, 2, 0]], axis=2).max(1)
        out.append(A[L <= edge])
        A = A[L > edge]
        m = 0.5 * (A + A[:, [1, 2, 0]])
        A = np.concatenate([np.stack(t, 1) for t in ((A[:, 0], m[:, 0], m[:, 2]), (m[:, 0], A[:, 1], m[:, 1]), (m[:, 2], m[:, 1], A[:, 2]), (m[:, 0], m[:, 1], m[:, 2]))]) if len(A) else A
    A = np.concatenate(out)
    n = len(A)
    return Part(part.name, A.reshape(-1, 3), np.full(n, 3), np.arange(3 * n), None, np.zeros((3 * n, 1)))


def from_mesh(part, h=0.003, pad=0.02, band=0.012, lo=None, hi=None, closed=False):
    """Signed distance samples of a mesh. closed: the mesh is watertight, so inside and outside can be counted exactly."""
    from scipy.ndimage import distance_transform_edt
    from .atlas import HighPart
    lo = part.co.min(0) - pad if lo is None else np.asarray(lo, float)
    hi = part.co.max(0) + pad if hi is None else np.asarray(hi, float)
    n = np.ceil((hi - lo) / h).astype(int) + 1
    ax = [lo[k] + h * np.arange(n[k]) for k in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    H = HighPart(_split(part, 4 * h) if closed else part)
    d0, _ = H.tree.query(G, k=1, workers=-1, distance_upper_bound=band * 2.2)
    near = np.isfinite(d0)
    i, b, d = H.lookup(G[near], np.zeros((near.sum(), 3)), 18, 0.0)
    c = np.einsum("nkc,nk->nc", np.stack([H.A[i], H.B[i], H.C[i]], 1), b)
    v = np.full(len(G), np.nan)
    if closed:
        v[near] = np.linalg.norm(G[near] - c, axis=1)
    else:
        nr = H.normal(i, b)
        # face normal decides where the smooth one is unsure
        s = np.sum((G[near] - c) * nr, 1)
        s2 = np.sum((G[near] - c) * H.TN[i], 1)
        sg = np.where(np.abs(s) > 0.3 * d, np.sign(s), np.sign(s2))
        v[near] = np.where(sg == 0, 1, sg) * d
    v = v.reshape(n)
    ok = np.isfinite(v)
    e, idx = distance_transform_edt(~ok, return_indices=True)
    w = v[idx[0], idx[1], idx[2]]
    v = np.where(ok, v, w + np.sign(w) * e * h)
    if closed:
        v = np.where(_winding(part.co, part.lv[part.tris()], lo, h, n) != 0, -np.abs(v), np.abs(v))
    return Grid(v, lo, h)


# ---------------------------------------------------------------- meshing
def gradient(f, P, e=0.0006):
    g = np.empty_like(P)
    for k in range(3):
        o = np.zeros(3)
        o[k] = e
        g[:, k] = (f(P + o) - f(P - o)) / (2 * e)
    return g


def _eval(f, P, n=400000):
    return np.concatenate([f(P[i:i + n]) for i in range(0, len(P), n)]) if len(P) else np.zeros(0)


def mesh(f, lo=None, hi=None, h=0.003, coarse=4, project=3, name="sdf"):
    """Surface nets on a sparse grid, vertices pulled exactly onto the surface. Returns Part with extra normals nx, ny, nz."""
    lo = f.lo - 3 * h if lo is None else np.asarray(lo, float)
    hi = f.hi + 3 * h if hi is None else np.asarray(hi, float)
    H = coarse * h
    n = np.ceil((hi - lo) / H).astype(int)
    I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3)
    d = _eval(f, lo + (I + 0.5) * H)
    B = I[np.abs(d) < H * 0.866 * 1.5 + 0.004]
    N = n * coarse + 1
    o = np.stack(np.meshgrid(*[np.arange(coarse + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
    K = (B[:, None] * coarse + o[None]).reshape(-1, 3)
    key = (K[:, 0] * N[1] + K[:, 1]) * N[2] + K[:, 2]
    uq, inv = np.unique(key, return_inverse=True)
    G = np.stack([uq // (N[1] * N[2]), (uq // N[2]) % N[1], uq % N[2]], -1)
    val = _eval(f, lo + G * h)
    val = np.where(np.abs(val) < 1e-9, 1e-9, val)
    c1 = coarse + 1
    V = val[inv.ravel()].reshape(-1, c1, c1, c1)
    co = [V[:, a:a + coarse, b:b + coarse, c:c + coarse] for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    S = np.stack([x.reshape(-1) for x in co], -1)  # corner order: 4a + 2b + c
    ci = np.stack(np.meshgrid(*[np.arange(coarse)] * 3, indexing="ij"), -1).reshape(-1, 3)
    C = (B[:, None] * coarse + ci[None]).reshape(-1, 3)
    neg = S < 0
    mix = neg.any(1) & ~neg.all(1)
    ck = (C[:, 0] * N[1] + C[:, 1]) * N[2] + C[:, 2]
    # one vertex per mixed cell
    Sm, Cm, km = S[mix], C[mix], ck[mix]
    od = np.argsort(km)
    Sm, Cm, km = Sm[od], Cm[od], km[od]
    cor = np.array([[a, b, c] for a in (0, 1) for b in (0, 1) for c in (0, 1)], float)
    acc, cnt = np.zeros((len(Sm), 3)), np.zeros(len(Sm))
    for i in range(8):
        for j in range(i + 1, 8):
            if np.abs(cor[i] - cor[j]).sum() != 1:
                continue
            m = (Sm[:, i] < 0) != (Sm[:, j] < 0)
            t = Sm[m, i] / (Sm[m, i] - Sm[m, j])
            acc[m] += cor[i] + (cor[j] - cor[i]) * t[:, None]
            cnt[m] += 1
    X = lo + (Cm + acc / cnt[:, None]) * h
    # one quad per crossed grid edge
    F = []
    for ax, far_ in ((0, 4), (1, 2), (2, 1)):
        a0, a1 = S[:, 0] < 0, S[:, far_] < 0
        m = a0 != a1
        c, s = C[m], a0[m]
        u, w = [k for k in range(3) if k != ax]
        q = []
        for du, dw in ((0, 0), (-1, 0), (-1, -1), (0, -1)):
            e = c.copy()
            e[:, u] += du
            e[:, w] += dw
            k = (e[:, 0] * N[1] + e[:, 1]) * N[2] + e[:, 2]
            j = np.minimum(np.searchsorted(km, k), len(km) - 1)
            q.append(np.where(km[j] == k, j, -1))
        q = np.stack(q, -1)
        flip = s if ax != 1 else ~s
        q = np.where(flip[:, None], q, q[:, ::-1])
        F.append(q[(q >= 0).all(1)])
    F = np.concatenate(F)
    F = F[np.array([len(set(x)) == 4 for x in F])] if len(F) < 1000 else F
    for _ in range(project):
        g = gradient(f, X)
        st = f(X)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), 0.05)
        X -= np.clip(st, -h, h)
    nr = norm(gradient(f, X))
    p = Part(name, X, np.full(len(F), 4), F.ravel(), None, np.zeros((len(X), 1)), extra={"nx": nr[:, 0], "ny": nr[:, 1], "nz": nr[:, 2]})
    # outward?
    a, b, c = X[F[:, 0]], X[F[:, 1]], X[F[:, 2]]
    if np.sum(np.cross(b - a, c - a) * nr[F[:, 0]]) < 0:
        p.lv = F[:, ::-1].ravel().copy()
    return p


def normals(p):
    return np.stack([p.extra["nx"], p.extra["ny"], p.extra["nz"]], -1)
