"""Cloth on texels: metric pattern coordinates of a garment, seams with stitches, tartan, denim, knit, nylon."""
from .common import np, norm, smoothstep
from . import atlas, noise as nz
from .paint import lum, recolour, worn  # noqa: F401


class Fabric:
    """One garment on a canvas. uv: pattern coordinates in metres (u right, v up) from the garment's own cut."""

    def __init__(self, c, name, high=None):
        self.c, self.name = c, name
        self.m = c.mask(name)
        self.f = self.m.astype(float)
        self.idx = np.nonzero(self.m)[0]
        self.hp = high or c.hp.get(name)
        if name in c.hit:
            _, self.i, self.b, uv = c.hit[name]
            p = self.hp.p
            t = self.hp.lt
            a3 = np.linalg.norm(np.cross(self.hp.B - self.hp.A, self.hp.C - self.hp.A), axis=1)
            e1, e2 = p.uv[t[:, 1]] - p.uv[t[:, 0]], p.uv[t[:, 2]] - p.uv[t[:, 0]]
            a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
            k = np.sqrt(a3 / np.maximum(a2, 1e-12))
            self.scale = np.median(k[a2 > 1e-10]) if (a2 > 1e-10).any() else 1.0
            self.raw = uv
            self.uv = uv * self.scale
        self.P = c.P[self.m]
        self.rng = np.random.default_rng(len(name) * 7 + 3)

    def full(self, v, fill=0.0):
        """Values of this garment's texels -> array over all texels."""
        v = np.asarray(v, float)
        o = np.full((len(self.c.P),) + v.shape[1:], fill, float)
        o[self.m] = v
        return o

    def seams(self, borders=True, minimum=0.02):
        """Distance in metres to the nearest seam (or hem) of the original cut, and a coordinate along it."""
        p = self.hp.p
        nxt = np.arange(len(p.lv)) + 1
        nxt[p.ls + p.lt - 1] = p.ls
        a, b = p.lv, p.lv[nxt]
        ua, ub = np.round(p.uv, 5), np.round(p.uv[nxt], 5)
        sw = a > b
        ab = np.where(sw[:, None], np.stack([b, a], 1), np.stack([a, b], 1))
        k = np.where(sw[:, None], np.concatenate([ub, ua], 1), np.concatenate([ua, ub], 1))
        _, inv, cn = np.unique(ab, axis=0, return_inverse=True, return_counts=True)
        inv = inv.ravel()
        _, i2, c2 = np.unique(np.concatenate([ab, k], 1), axis=0, return_inverse=True, return_counts=True)
        i2 = i2.ravel()
        cut = (c2[i2] == 1) & (cn[inv] >= 2)
        hem = cn[inv] == 1
        e = np.nonzero(cut | hem if borders else cut)[0]
        if not len(e):
            return np.full(len(self.P), 9.0), np.zeros(len(self.P)), np.zeros(len(self.P), bool)
        A, B = p.co[a[e]], p.co[b[e]]
        L = np.linalg.norm(B - A, axis=1)
        n = np.maximum(1, np.ceil(L / 0.003)).astype(int)
        r = np.repeat(np.arange(len(e)), n)
        s = np.concatenate([(np.arange(q) + 0.5) / q for q in n])
        Q = A[r] + (B[r] - A[r]) * s[:, None]
        d = norm(B - A)[r]
        from scipy.spatial import cKDTree
        dd, j = cKDTree(Q).query(self.P, distance_upper_bound=0.08)
        ok = np.isfinite(dd)
        j = np.where(ok, j, 0)
        q = self.P - Q[j]
        along = np.sum(q * d[j], -1)
        dist = np.where(ok, np.sqrt(np.maximum(np.sum(q * q, -1) - along ** 2, 0)), 9.0)
        return dist, np.sum(self.P * d[j], -1), ok & hem[e][r][j]

    def stitched(self, dist, along, at=0.006, depth=0.0009, pitch=0.0042, col=None, groove=True, col_amount=0.55, only=1.0):
        """Seam groove plus a row of stitches at a distance `at`."""
        c = self.c
        h = np.zeros(len(dist))
        if groove:
            h -= depth * np.exp(-(dist / 0.0014) ** 2)
            h += depth * 0.55 * smoothstep(at + 0.004, at - 0.001, dist) * smoothstep(0.0008, 0.003, dist)
        for a in (at if isinstance(at, (tuple, list)) else (at,)):
            r = np.exp(-((dist - a) / 0.0010) ** 2)
            s = smoothstep(0.18, 0.32, np.abs(((along / pitch) % 1) - 0.5) * 2 % 1)
            h -= depth * 0.55 * r
            h += depth * 0.8 * r * s
            if col is not None:
                c.over(self.full(np.clip(r * s * 1.3, 0, 1) * col_amount * only), np.asarray(col))
        c.relief_map(self.full(h * only), 1.0)
        # dirt sits in the groove
        c.over(self.full(np.exp(-(dist / 0.0018) ** 2) * 0.45 * only), np.array([0.45, 0.42, 0.40]), mul=True)

    def set(self, col, rough=None, metal=None):
        self.c.alb[self.m] = col
        if rough is not None:
            self.c.rough[self.m] = rough
        if metal is not None:
            self.c.metal[self.m] = metal

    def grain(self, freq=800, amount=0.00025, seed=3, sx=1.0, sy=1.0):
        """Thread-level roughness in pattern coordinates."""
        q = np.stack([self.uv[:, 0] * sx, self.uv[:, 1] * sy, np.zeros(len(self.uv))], -1)
        self.c.relief_map(self.full(amount * nz.fbm(q, freq, 2, 0.6, seed)), 1.0)


def bands(x, sett):
    """x in metres; sett: [(width, colour), ...] repeats."""
    w = np.array([s[0] for s in sett])
    e = np.concatenate([[0], np.cumsum(w)])
    cols = np.array([s[1] for s in sett], float)
    q = np.asarray(x) % e[-1]
    k = np.clip(np.searchsorted(e, q, "right") - 1, 0, len(w) - 1)
    out = cols[k]
    # soft edge of about a millimetre
    d0, d1 = q - e[k], e[k + 1] - q
    s = 0.0007
    a0, a1 = 0.5 * smoothstep(s, 0, d0), 0.5 * smoothstep(s, 0, d1)
    return out * (1 - a0 - a1)[:, None] + cols[(k - 1) % len(w)] * a0[:, None] + cols[(k + 1) % len(w)] * a1[:, None]


def tartan(u, v, warp, weft=None, seed=5):
    """Woven check: both thread systems show half and half, broken by the twill."""
    A, B = bands(u, warp), bands(v, weft or warp)
    t = 0.5 + 0.16 * np.sin((u + v) * 2 * np.pi / 0.0034)
    q = np.stack([u, v, 0 * u], -1)
    t = np.clip(t + 0.10 * nz.fbm(q, 260, 2, 0.6, seed), 0, 1)[:, None]
    return A * t + B * (1 - t)


def denim(f, col=(0.045, 0.075, 0.150), fade=(0.21, 0.27, 0.36), amount=0.55, seed=9, keep=0.9):
    """Keeps the photo's light and dark, dyes it, fades what sticks out."""
    c = f.c
    recolour(c, f.m, col, keep)
    q = np.stack([f.uv[:, 0], f.uv[:, 1], 0 * f.uv[:, 0]], -1)
    slub = nz.fbm(q * [1, 0.05, 1], 420, 2, 0.6, seed)
    tw = np.sin((f.uv[:, 0] * 0.9 + f.uv[:, 1]) * 2 * np.pi / 0.0030)
    c.alb[f.m] *= (1 + 0.20 * slub + 0.07 * tw)[:, None]
    e = np.clip(c.cavity(2.0), 0, 1)
    c.over(np.clip(e * 1.5, 0, 1) * f.f * amount, np.asarray(fade))
    c.rough[f.m] = 0.88
    c.relief_map(f.full(0.00014 * tw + 0.00012 * slub), 1.0)


def knit(f, pitch=0.0075, rows=None, depth=0.0016, u=None, v=None, dark=0.45, seed=3):
    """Stockinette: little V stitches. pitch: width of one stitch in metres. Returns the height for further use."""
    u = f.uv[:, 0] if u is None else u
    v = f.uv[:, 1] if v is None else v
    rows = rows or pitch * 0.72
    q = np.stack([u, v, 0 * u], -1)
    u = u + 0.0008 * nz.fbm(q, 22, 2, 0.5, seed)
    v = v + 0.0008 * nz.fbm(q, 18, 2, 0.5, seed + 1)
    x = (u / pitch) % 1 - 0.5  # one wale
    y = (v / rows + 1.15 * np.abs(x)) % 1 - 0.5
    leg = np.exp(-((np.abs(x) - 0.25) / 0.17) ** 2) * np.exp(-(y / 0.36) ** 2)
    c = f.c
    c.alb[f.m] *= (1 - dark + dark * 1.35 * leg)[:, None]
    c.relief_map(f.full(depth * leg), 1.0)
    return leg


def ribs(f, x, pitch=0.007, depth=0.0014, dark=0.35):
    r = 0.5 + 0.5 * np.cos(x / pitch * 2 * np.pi)
    f.c.alb[f.m] *= (1 - dark + dark * r)[:, None]
    f.c.relief_map(f.full(depth * r), 1.0)


def fuzz(f, amount=0.12, seed=13):
    """Pilling and lint."""
    a = smoothstep(0.35, 0.8, nz.fbm(f.P, 420, 2, 0.6, seed)) * amount
    f.c.over(f.full(a), np.clip(f.c.alb * 1.8 + 0.03, 0, 0.8))


def creases(f, amount=0.0012, freq=22, seed=17, stretch=(1, 1, 1), w=1.0):
    """Fine crumpling on top of the simulated folds."""
    s = np.asarray(stretch, float)
    f.c.relief(lambda P: amount * (nz.ridged(P * s, freq, 2, 0.5, seed) - 0.5) + amount * 0.5 * nz.fbm(P * s, freq * 2.3, 2, 0.5, seed + 1), f.f * w)


def stain(c, m, centre, radius, col, amount=0.6, seed=1, squash=(1, 1, 1), ring=0.3, rough=None):
    """Old spill with a darker rim."""
    d = np.linalg.norm((c.P - np.asarray(centre)) / (np.asarray(squash, float) * radius), axis=-1) + 0.35 * nz.fbm(c.P, 0.8 / radius, 4, 0.6, seed)
    a = smoothstep(1.0, 0.86, d) * (1 - ring + ring * smoothstep(0.55, 0.95, d))
    c.over(a * amount * m, np.asarray(col), rough=rough, mul=True)
    return a
