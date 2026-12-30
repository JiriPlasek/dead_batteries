"""Hair for the hero characters: a painted strand atlas and alpha cards that are combed over the scalp.
Everything is numpy, so hair can be tuned without rebuilding the body."""
from .common import np, norm, smoothstep

import numba as nb

SIZE = 1024
COLW = 128  # five clump columns for long hair (0-3 dense to split, 4 thin), one column of short tufts, small tiles on the right
TILE = {"lash": (768, 0, 256, 256), "brow0": (768, 256, 64, 256), "brow1": (832, 256, 64, 256), "brow2": (896, 256, 64, 256), "wisp": (960, 256, 64, 256), "fuzz": (768, 512, 256, 512),
        "short0": (640, 0, 128, 256), "short1": (640, 256, 128, 256), "short2": (640, 512, 128, 256), "short3": (640, 768, 128, 256)}
SHORT = ["short0", "short1", "short2", "short3"]


@nb.njit(cache=True)
def _draw(X, Wd, sh, gr, z, A, S, G, Z):
    n, H = X.shape
    W = A.shape[1]
    for i in range(n):
        for y in range(H):
            w = Wd[i, y]
            if w <= 0.02:
                continue
            cx = X[i, y]
            for px in range(max(0, int(cx - w - 1)), min(W, int(cx + w + 2))):
                d = abs(px + 0.5 - cx)
                cov = min(1.0, max(0.0, w + 0.5 - d))
                if cov <= 0:
                    continue
                q = d / (w + 0.5)
                prof = np.sqrt(max(0.0, 1 - q * q))
                a0 = A[y, px]
                a = cov + a0 * (1 - cov)
                S[y, px] = (sh[i] * (0.60 + 0.40 * prof) * cov + S[y, px] * a0 * (1 - cov)) / a
                G[y, px] = (gr[i] * cov + G[y, px] * a0 * (1 - cov)) / a
                Z[y, px] = (z[i] + prof * w * 0.55) * cov + Z[y, px] * (1 - cov)
                A[y, px] = a


def column(w, h, seed, n=130, width=(0.7, 1.6), fill=26, clumps=2, converge=0.7, wave=(1.5, 2.0), length=(0.72, 1.0), taper=0.30, margin=0.05, coarse=0.0, curl=0.0, start=0.12):
    """One card texture, root on top. Returns alpha, shade, grey id, height."""
    rng = np.random.default_rng(seed)
    v = (np.arange(h) + 0.5) / h
    k = fill + n
    x0 = rng.uniform(margin, 1 - margin, k)
    base = np.arange(k) < fill
    x0[base] = np.linspace(margin * 1.6, 1 - margin * 1.6, fill)[rng.permutation(fill)]
    c = np.sort(rng.uniform(0.18, 0.82, clumps)) if clumps > 1 else np.array([rng.uniform(0.42, 0.58)])
    near = c[np.argmin(np.abs(x0[:, None] - c), 1)]
    s = smoothstep(0.05, 1.0, v)[None] * (converge * rng.uniform(0.75, 1.1, k))[:, None]
    X = x0[:, None] * (1 - s) + (near + (x0 - near) * 0.22)[:, None] * s
    ph, fr = rng.uniform(0, 6.28, (k, 1)), rng.uniform(0.6, 1.5, (k, 1)) * wave[1]
    am = wave[0] / w * rng.uniform(0.4, 1.5, (k, 1))
    X = X + am * (np.sin(ph + fr * 6.28 * v[None]) - np.sin(ph)) * v[None] ** 0.6
    if curl:
        cph = rng.uniform(0, 0.9, (k, 1)) + (np.arange(k)[:, None] % 3) * 0.5
        X = X + curl * np.sin(cph + 6.28 * wave[1] * v[None]) * smoothstep(0, 0.15, v)[None]
    if coarse:
        from scipy.ndimage import gaussian_filter1d
        X = X + gaussian_filter1d(rng.normal(0, 1, (k, h)), h * 0.035, axis=1) * coarse / w * 12
    L = rng.uniform(*length, k)[:, None]
    W0 = rng.uniform(*width, k)[:, None]
    W0[base] = w / max(fill, 1) * 0.62
    L[base] = rng.uniform(length[0] * 0.55, length[0] * 0.95, fill)[:, None]
    Wd = W0 * (1 - smoothstep(L - taper, L, v[None])) * (v[None] < L)
    st = (rng.uniform(0, 1, k) ** 1.5 * start)[:, None]  # roots do not start on one line
    Wd = Wd * smoothstep(st - 0.004, st + 0.035, v[None])
    z = rng.uniform(0, 6, k)
    z[base] -= 6
    o = np.argsort(z)
    sh = 0.42 + 0.58 * np.clip((z - z.min()) / (z.max() - z.min()), 0, 1) ** 0.8
    sh = sh * rng.uniform(0.72, 1.12, k)
    A, S, G, Z = (np.zeros((h, w)) for _ in range(4))
    _draw(X[o] * w, Wd[o], sh[o], rng.uniform(0, 1, k)[o], z[o] * 0.6, A, S, G, Z)
    return A, S, G, Z


STYLES = {
    "straight": [dict(n=150, clumps=3, converge=0.45, wave=(1.6, 1.2)), dict(n=140, clumps=2, converge=0.75, wave=(2.0, 1.5)), dict(n=110, clumps=4, converge=0.8, fill=18, wave=(2.5, 1.6), length=(0.6, 1)),
                 dict(n=120, clumps=1, converge=0.85, wave=(2.0, 1.3)), dict(n=46, clumps=3, converge=0.7, fill=4, wave=(3.0, 1.5), length=(0.5, 1)), dict(n=16, clumps=2, converge=0.5, fill=0, wave=(6, 1.2), length=(0.6, 1), width=(0.6, 1.0))],
    "wiry": [dict(n=130, clumps=3, converge=0.35, wave=(3.0, 3.0), coarse=0.5, width=(0.8, 1.9), length=(0.6, 1)), dict(n=120, clumps=2, converge=0.6, wave=(3.5, 2.6), coarse=0.6, width=(0.8, 2.0), length=(0.55, 1)),
             dict(n=100, clumps=4, converge=0.55, fill=16, wave=(4, 3), coarse=0.6, width=(0.8, 1.8), length=(0.5, 1)), dict(n=110, clumps=1, converge=0.8, wave=(3, 2.5), coarse=0.5, width=(0.8, 1.9)),
             dict(n=44, clumps=3, converge=0.4, fill=3, wave=(5, 2.6), coarse=0.8, length=(0.4, 1)), dict(n=18, clumps=2, converge=0.3, fill=0, wave=(8, 2), coarse=0.9, length=(0.5, 1), width=(0.6, 1.1))],
    "short": [dict(n=230, clumps=5, converge=0.35, wave=(1.5, 1.0), width=(0.5, 1.2), length=(0.45, 1.0), taper=0.5, fill=30), dict(n=210, clumps=4, converge=0.5, wave=(2.0, 1.2), width=(0.5, 1.2), length=(0.4, 1.0), taper=0.5, fill=26),
              dict(n=170, clumps=6, converge=0.6, fill=18, wave=(2.2, 1.2), width=(0.5, 1.2), length=(0.35, 1), taper=0.5), dict(n=180, clumps=3, converge=0.6, wave=(2.0, 1.3), width=(0.5, 1.2), length=(0.4, 1.0), taper=0.5),
              dict(n=80, clumps=4, converge=0.6, fill=4, wave=(2.5, 1.2), width=(0.5, 1.1), length=(0.35, 1), taper=0.5), dict(n=30, clumps=3, converge=0.4, fill=0, wave=(4, 1.2), length=(0.4, 1), width=(0.5, 0.9), taper=0.5)],
    "curly": [dict(n=130, clumps=2, converge=0.6, wave=(2, 2.2), curl=0.13, width=(0.8, 1.8)), dict(n=120, clumps=1, converge=0.8, wave=(2, 2.6), curl=0.16, width=(0.8, 1.8)), dict(n=100, clumps=3, converge=0.5, fill=16, wave=(3, 2.0), curl=0.10),
              dict(n=110, clumps=1, converge=0.85, wave=(2, 3.1), curl=0.18), dict(n=44, clumps=2, converge=0.6, fill=3, wave=(4, 2.4), curl=0.16, length=(0.5, 1)), dict(n=16, clumps=2, converge=0.4, fill=0, wave=(5, 2.2), curl=0.2, length=(0.6, 1), width=(0.6, 1.0))],
}


def atlas(style="straight", seed=1, lash=None, lash_gain=1.0):
    """Alpha, shade, grey id, height (all SIZE x SIZE) for one head of hair."""
    M = [np.zeros((SIZE, SIZE)) for _ in range(4)]

    def put(x, y, t):
        for a, b in zip(M, t):
            a[y:y + b.shape[0], x:x + b.shape[1]] = b
    for i, kw in enumerate(STYLES[style][:5]):
        put(i * COLW, 0, column(COLW, SIZE, seed * 17 + i, **kw))
    k = dict(straight=dict(wave=(1.5, 0.7)), short=dict(wave=(1.5, 0.7)), wiry=dict(wave=(2.5, 0.8), coarse=0.35), curly=dict(wave=(2.0, 0.9), curl=0.10))[style]
    for i, (n, fl, cl, ln) in enumerate(((70, 18, 3, (0.5, 1)), (64, 15, 4, (0.45, 1)), (56, 11, 2, (0.45, 1)), (30, 3, 3, (0.4, 1)))):
        x, y, w, h = TILE["short%d" % i]
        put(x, y, column(w, h, seed * 23 + i, n=n, fill=fl, clumps=cl, converge=0.45, width=(0.8, 1.8), length=ln, taper=0.55, start=0.22, **k))
    for i, (n, fl, cl, ln) in enumerate(((17, 0, 2, (0.6, 1)), (14, 0, 3, (0.55, 1)), (10, 0, 2, (0.5, 1)))):  # airy: the brow itself is painted on the skin
        x, y, w, h = TILE["brow%d" % i]
        put(x, y, column(w, h, seed * 31 + i, n=n, fill=fl, clumps=cl, converge=0.50, wave=(3.0, 0.8), width=(0.9, 1.8), length=ln, taper=0.55, margin=0.10, start=0.30))
    x, y, w, h = TILE["wisp"]
    put(x, y, column(w, h, seed * 37, n=7, fill=0, clumps=1, converge=0.4, wave=(6, 1.1), width=(0.5, 0.9), length=(0.6, 1), margin=0.2))
    # short fuzz seen from above: dots and commas
    x, y, w, h = TILE["fuzz"]
    rng = np.random.default_rng(seed + 5)
    n = 2600
    fx, fy, L = rng.uniform(0, w, n), rng.uniform(0, h, n), rng.integers(5, 13, n)
    f = [np.zeros((h, w)) for _ in range(4)]
    for i in range(n):
        yy = (int(fy[i]) + np.arange(L[i])) % h
        X = np.full((1, h), -9.0)
        Wd = np.zeros((1, h))
        X[0, yy] = fx[i] + np.linspace(0, rng.normal(0, 3), L[i])
        Wd[0, yy] = np.linspace(1.2, 0.5, L[i])
        _draw(X, Wd, np.array([rng.uniform(0.5, 1)]), np.array([rng.uniform()]), np.array([rng.uniform(0, 3)]), *f)
    put(x, y, f)
    if lash is not None:
        from PIL import Image
        x, y, w, h = TILE["lash"]
        a = np.asarray(Image.open(lash).convert("RGBA").resize((w, h), Image.LANCZOS), float)[..., 3] / 255.0
        a = np.clip(a * 1.5 * lash_gain, 0, 1)
        put(x, y, (a, a * 0 + 0.35, a * 0, a * 0))
    return M


def haze(A, amount=0.32, radius=2.2):
    """Raises alpha between neighbouring strands to just below the cutout threshold: invisible up close, but
    smaller mip levels then stay above 0.5 where hair is dense, so it does not melt away at a distance."""
    from scipy.ndimage import gaussian_filter
    g = gaussian_filter(A, radius)
    x, y, w, h = TILE["brow0"]
    g[y:y + h, x:x + 256] = 0
    return np.maximum(A, amount * smoothstep(0.10, 0.34, g))


def maps(M, col, grey=0.0, greycol=(0.40, 0.385, 0.36), root=0.45, tips=(1.0, 1.0, 1.0), rough=0.52, greasy=0.0, lash_col=(0.012, 0.009, 0.007), brow_col=None, brow_grey=None, relief=1.0,
         vary=0.35, column_grey=None):
    """RGBA colour (linear), normal (tangent space) and arm maps."""
    from . import noise as nz
    A, S, G, Z = M
    v = (np.arange(SIZE) + 0.5)[:, None] / SIZE
    vv = np.broadcast_to(v, A.shape).copy()
    for k, (x, y, w, h) in TILE.items():
        vv[y:y + h, x:x + w] = np.linspace(0, 1, h)[:, None]
    C = np.zeros(A.shape + (3,))
    C[:] = np.asarray(col, float)
    g = np.full(A.shape, float(grey))
    if column_grey is not None:  # five long columns, then the four short tufts
        for i, q in enumerate(column_grey[:5]):
            g[:, i * COLW:(i + 1) * COLW] = q
        for i, q in enumerate(column_grey[5:9]):
            x, y, w, h = TILE["short%d" % i]
            g[y:y + h, x:x + w] = q
    if brow_col is not None:
        x, y, w, h = TILE["brow0"]
        C[y:y + h, x:x + 192] = np.asarray(brow_col, float)
        g[y:y + h, x:x + 192] = grey if brow_grey is None else brow_grey
    gm = smoothstep(0.08, -0.08, G - g)[..., None]
    C = C * (1 - gm) + np.asarray(greycol) * gm
    C = C * (1 + vary * (G - 0.5) * 2)[..., None]
    C = C * (0.30 + 0.95 * S)[..., None]
    C = C * (root + (1 - root) * smoothstep(0.0, 0.28, vv))[..., None]
    t = smoothstep(0.45, 1.0, vv)[..., None]
    C = C * (1 - t) + C * np.asarray(tips) * t
    x, y, w, h = TILE["lash"]
    C[y:y + h, x:x + w] = np.asarray(lash_col)
    # colour bleeds out of the strands, so that mip maps stay clean
    from scipy import ndimage
    idx = ndimage.distance_transform_edt(A < 0.35, return_distances=False, return_indices=True)
    C = C[idx[0], idx[1]]
    Zs = ndimage.gaussian_filter(Z, 0.7)
    gy, gx = np.gradient(Zs)
    n = norm(np.stack([-gx * 0.55 * relief, gy * 0.15 * relief, np.ones_like(gx)], -1))
    n[y:y + h, x:x + w] = [0, 0, 1]
    ao = np.clip(0.45 + 0.6 * S, 0, 1) * (0.55 + 0.45 * smoothstep(0, 0.3, vv))
    r = np.clip(rough - 0.22 * greasy + 0.12 * (G - 0.5), 0.2, 0.95)
    return np.concatenate([np.clip(C, 0, 0.9), haze(A)[..., None]], -1), n, np.stack([ao, r, 0 * r], -1)


# ================================================================ cards
class Hair:
    """Collects cards. Every vertex: position, normal, tangent, uv, bone weights, blend shape offsets."""

    def __init__(self, body, J, extra=(), seed=1):
        """body: whole body Part; extra: garments that hair must stay outside of."""
        from scipy.spatial import cKDTree
        self.b, self.J = body, J
        self.vn = body.vnormals()
        self.C = np.concatenate([body.co] + [q.co for q in extra])
        self.CN = np.concatenate([self.vn] + [q.vnormals() for q in extra])
        self.tree = cKDTree(self.C)
        self.rng = np.random.default_rng(seed)
        self.out = []
        self.morphs = sorted({k[3:] for k in body.extra if k[:3] in ("mx_", "my_", "mz_")})
        self.D = {m: np.stack([body.extra["m%s_%s" % (a, m)] for a in "xyz"], -1) for m in self.morphs}
        h = J["Head"]
        self.centre = np.array([0, h[1] + 0.005, h[2] + 0.085])

    def roots(self, mask, n, seed=None, weight=None, jitter=0.0):
        """n well-spread points on the skin where mask (per vertex) > 0.5. Returns nearest vertices, positions, normals."""
        from .props import spread_points
        b = self.b
        rng = np.random.default_rng(int(self.rng.integers(1e6)) if seed is None else seed)
        t = b.lv[b.tris()]
        m = np.asarray(mask, float)
        k = m[t].max(1) > 0.5
        t = t[k]
        A, B, C = b.co[t[:, 0]], b.co[t[:, 1]], b.co[t[:, 2]]
        ar = np.linalg.norm(np.cross(B - A, C - A), axis=1)
        ar = ar if weight is None else ar * np.asarray(weight, float)[t].mean(1)
        q = max(n * 14, 600)
        i = rng.choice(len(t), q, p=ar / ar.sum())
        u, v = rng.random(q), rng.random(q)
        s = u + v > 1
        u[s], v[s] = 1 - u[s], 1 - v[s]
        w = np.stack([1 - u - v, u, v], -1)
        ok = (m[t[i]] * w).sum(1) > 0.5
        i, w = i[ok], w[ok]
        P = np.einsum("nkc,nk->nc", b.co[t[i]], w)
        j = spread_points(P, min(n, len(P)), int(rng.integers(1e6)), None)
        i, w, P = i[j], w[j], P[j]
        N = norm(np.einsum("nkc,nk->nc", self.vn[t[i]], w))
        return t[i, w.argmax(1)], P, N

    def grow(self, R, N, flow, length, gap=0.004, lift=0.25, gravity=0.5, stick=0.6, curl=0.08, steps=14, follow=None, k=0.55, slack=0.006, tilt=None, sink=0.0015):
        """Paths (n, steps+1, 3) and surface normals along them. follow(p, n, t) -> direction to be combed in."""
        n = len(R)
        arr = lambda v: np.broadcast_to(np.asarray(v, float), (n,))
        length, gap, lift, gravity = arr(length), arr(gap), arr(lift), arr(gravity)
        F = flow(R, N) if callable(flow) else np.broadcast_to(np.asarray(flow, float), (n, 3))
        F = norm(F - np.sum(F * N, -1, keepdims=True) * N)
        p = R - N * sink
        v = norm(F + N * lift[:, None])
        bend = self.rng.normal(0, curl, (n, 3))
        P, M = [p], [N]
        for s in range(steps):
            t = (s + 1) / steps
            m = M[-1]
            if follow is not None:
                f = follow(p, m, t)
                f = norm(f - np.sum(f * m, -1, keepdims=True) * m)
                v = norm(v * (1 - k) + f * k)
            v = norm(v + np.array([0, 0, -1.0]) * (gravity * 2.2 / steps)[:, None] + bend * 2 / steps + self.rng.normal(0, curl * 0.35, (n, 3)))
            q = p + v * (length / steps)[:, None]
            _, j = self.tree.query(q, k=5)
            m = norm(self.CN[j].sum(1))
            c = self.C[j].mean(1)
            h = np.sum((q - c) * m, -1)
            g = gap * min(1.0, (s + 1) / 2.5)
            low = np.maximum(g - h, 0)
            high = np.maximum(h - (g + slack + 0.03 * t * (1 - stick)), 0) * stick
            q = q + m * (low - high)[:, None]
            v = norm(q - p)
            p = q
            P.append(p)
            M.append(m)
        return np.stack(P, 1), np.stack(M, 1)

    def cards(self, P, M, width, col, root_ix, segs=6, profile=(0.75, 1.0, 1.0, 0.85, 0.65), bow=0.16, bones=None, W=None, round_=0.55, flat=0.35, tile=None, morph=True, twist=0.0, helix=None,
              tips=1.0, vmax=1.0):
        """Turns paths into ribbons. col: atlas column per card (0..5) or tile name. bow: height of the middle line in widths."""
        n, st = P.shape[0], P.shape[1] - 1
        width = np.broadcast_to(np.asarray(width, float), (n,))
        f = np.linspace(0, st, segs + 1)
        i0 = np.minimum(f.astype(int), st - 1)
        a = (f - i0)[None, :, None]
        X = P[:, i0] * (1 - a) + P[:, i0 + 1] * a
        O = norm(M[:, i0] * (1 - a) + M[:, i0 + 1] * a)
        T = norm(np.gradient(X, axis=1))
        O1 = norm(O - np.sum(O * T, -1, keepdims=True) * T)
        S = np.cross(T, O1)
        if np.any(twist):
            tw = np.broadcast_to(np.asarray(twist, float), (n,))[:, None, None] * np.linspace(0, 1, segs + 1)[None, :, None]
            O1, S = O1 * np.cos(tw) + S * np.sin(tw), S * np.cos(tw) - O1 * np.sin(tw)
        if helix is not None:
            r, turns = helix
            ph = self.rng.uniform(0, 6.28, (n, 1))
            an = (ph + np.linspace(0, 1, segs + 1)[None] * 6.28 * turns)[..., None]
            en = smoothstep(0, 0.25, np.linspace(0, 1, segs + 1))[None, :, None]
            X = X + r * en * (np.cos(an) * O1 + np.sin(an) * S)
            T = norm(np.gradient(X, axis=1))
            O1 = norm(np.cos(an) * O1 + np.sin(an) * S)
            O1 = norm(O1 - np.sum(O1 * T, -1, keepdims=True) * T)
            S = np.cross(T, O1)
        w = width[:, None] * np.interp(np.linspace(0, 1, segs + 1), np.linspace(0, 1, len(profile)), profile)[None]
        w = w[..., None]
        co = np.stack([X - S * w / 2, X + O1 * w * bow, X + S * w / 2], 2)  # n, rings, 3, 3
        ball = norm(X - self.centre) if flat else O1
        base = norm(O1 * (1 - flat) + ball * flat + O * 0.3)
        no = norm(np.stack([base - S * round_, base, base + S * round_], 2))
        u01 = np.array([0.0, 0.5, 1.0])
        v01 = np.linspace(0, vmax, segs + 1)
        if tile is None:
            col = np.broadcast_to(np.asarray(col, int), (n,))
            flip_ = self.rng.random(n) < 0.5
            u = (np.where(flip_[:, None], 1 - u01, u01) * (COLW - 6) + 3 + col[:, None] * COLW) / SIZE
            v = np.broadcast_to((2 + v01 * (SIZE - 4)) / SIZE, (n, segs + 1))
        else:
            tl = [tile] * n if isinstance(tile, str) else list(tile)
            q = np.array([TILE[t] for t in tl], float)
            flip_ = self.rng.random(n) < 0.5
            u = (q[:, :1] + 2 + np.where(flip_[:, None], 1 - u01, u01) * (q[:, 2:3] - 4)) / SIZE
            v = (q[:, 1:2] + 2 + v01[None] * (q[:, 3:4] - 4)) / SIZE
        uv = np.stack(np.broadcast_arrays(u[:, None, :], 1 - v[:, :, None]), -1)
        # tangent along +u; the image's v runs down the card
        sg = np.where(flip_, -1.0, 1.0)[:, None, None, None]
        ta = norm(S[:, :, None] - np.sum(S[:, :, None] * no, -1, keepdims=True) * no) * sg
        bs = np.sign(np.sum(np.cross(no, ta) * -T[:, :, None], -1, keepdims=True))
        R3 = (segs + 1) * 3
        tri = []
        for r in range(segs):
            for c in range(2):
                a0, b0, c0, d0 = r * 3 + c, r * 3 + c + 1, (r + 1) * 3 + c, (r + 1) * 3 + c + 1
                tri += [(a0, b0, d0), (a0, d0, c0)]
        tri = np.array(tri)
        # front side = the side the normals are on
        e1, e2 = co[0].reshape(-1, 3)[tri[0, 1]] - co[0].reshape(-1, 3)[tri[0, 0]], co[0].reshape(-1, 3)[tri[0, 2]] - co[0].reshape(-1, 3)[tri[0, 0]]
        if np.dot(np.cross(e1, e2), O1[0, 0]) < 0:
            tri = tri[:, ::-1]
        T_ = (tri[None] + np.arange(n)[:, None, None] * R3).reshape(-1, 3)
        if W is None:
            if bones == "root":
                W = self.b.W[root_ix]
            else:
                from . import skel
                W = np.zeros((n, self.b.W.shape[1]))
                W[:, skel.HERO_IDX[bones or "Head"]] = 1
        Wv = np.repeat(W, R3, 0) if W.ndim == 2 else W.reshape(-1, W.shape[-1])
        md = {}
        for m in self.morphs:
            d = self.D[m][root_ix] if (morph and root_ix is not None) else np.zeros((n, 3))
            md[m] = np.repeat(d, R3, 0)
        self.out.append(dict(co=co.reshape(-1, 3), no=no.reshape(-1, 3), uv=uv.reshape(-1, 2), ta=np.concatenate([ta, np.where(bs == 0, 1, bs)], -1).reshape(-1, 4), tri=T_, W=Wv, md=md))
        return len(T_)

    def raw(self, co, no, uv, tri, W, md=None):
        """Any other mesh that uses the hair atlas (eyelashes)."""
        e1, e2 = co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]]
        d1, d2 = uv[tri[:, 1]] - uv[tri[:, 0]], uv[tri[:, 2]] - uv[tri[:, 0]]
        r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        r = np.where(np.abs(r) < 1e-12, 1e-12, r)
        t = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]
        T = np.zeros_like(co)
        for k in range(3):
            np.add.at(T, tri[:, k], norm(t))
        T = norm(T - np.sum(T * no, -1, keepdims=True) * no)
        self.out.append(dict(co=co, no=no, uv=uv, ta=np.concatenate([T, np.ones((len(co), 1))], 1), tri=tri, W=W, md=md or {m: np.zeros_like(co) for m in self.morphs}))

    def merge(self):
        o, r = 0, {k: [] for k in ("co", "no", "uv", "ta", "W", "tri")}
        md = {m: [] for m in self.morphs}
        for d in self.out:
            for k in ("co", "no", "uv", "ta", "W"):
                r[k].append(d[k])
            for m in self.morphs:
                md[m].append(d["md"][m])
            r["tri"].append(d["tri"] + o)
            o += len(d["co"])
        r = {k: np.concatenate(v) for k, v in r.items()}
        r["md"] = {m: np.concatenate(v) for m, v in md.items()}
        return r


def flat_on(N, d):
    d = np.broadcast_to(np.asarray(d, float), N.shape)
    return norm(d - np.sum(d * N, -1, keepdims=True) * N)
