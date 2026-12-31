"""Procedural weathering on texels: rotten skin, wounds, blood, dirt, worn cloth. Everything is a
function of the 3D rest position, so patterns run across UV seams without a break."""
from .common import np, norm, smoothstep
from . import noise as nz
from .atlas import image, sample

DRY = np.array([0.030, 0.0072, 0.0048])
WET = np.array([0.082, 0.0056, 0.0042])
DIRT = np.array([0.062, 0.045, 0.031])
DUST = np.array([0.215, 0.158, 0.105])
BONE = np.array([0.40, 0.33, 0.22])


def lum(c):
    return c @ np.array([0.2126, 0.7152, 0.0722])


class Canvas:
    """All channels for the texels of one Layout."""

    def __init__(self, L):
        n = len(L.P)
        self.L, self.P, self.N0 = L, L.P, L.N
        self.alb = np.full((n, 3), 0.5)
        self.rough = np.full(n, 0.85)
        self.metal = np.zeros(n)
        self.ao = np.ones(n)
        self.N = L.N.copy()
        self.dt, self.db = np.zeros(n), np.zeros(n)  # slope of the painted relief along tangent / bitangent
        self.hid = np.zeros(n, int)  # which high part each texel came from
        self.hit = {}
        self.W = None

    def mask(self, *names):
        return np.isin(self.L.part, [self.names.index(n) for n in names if n in self.names])

    # ---- transfer from the high-poly parts
    def transfer(self, m, high, img_size=1400, k=14, nbias=0.02, normal_strength=1.0, tint=None):
        if not m.any():
            return
        i, b, d = high.lookup(self.P[m], self.N0[m], k, nbias)
        mat = high.p.mat
        uv = high.uv0(i, b)
        if mat.get("diffuse"):
            c = sample(image(mat["diffuse"], True, img_size), uv)
            self.alb[m] = c[:, :3]
        elif mat.get("color"):
            self.alb[m] = np.array(mat["color"]) ** 2.2
        if tint is not None:
            self.alb[m] *= tint
        t, bt, n = high.frame(i, b)
        if mat.get("normalmap") and normal_strength > 0:
            q = sample(image(mat["normalmap"], False, img_size), uv)[:, :3] * 2 - 1
            q[:, :2] *= normal_strength
            n = norm(t * q[:, :1] + bt * q[:, 1:2] + n * np.maximum(q[:, 2:3], 0.05))
        # never let a transferred normal point into the low surface
        s = np.sum(n * self.N0[m], -1)
        n = norm(n + self.N0[m] * np.maximum(0.15 - s, 0)[:, None])
        self.N[m] = n
        if mat.get("aomap"):
            self.ao[m] *= sample(image(mat["aomap"], False, img_size), uv)[:, 0]
        self.hit[high.p.name] = (m, i, b, uv)
        return i, b, uv

    # ---- compositing
    def over(self, a, col=None, rough=None, metal=None, mul=False):
        a = np.clip(a, 0, 1)
        if col is not None:
            col = np.asarray(col, float)
            if mul:
                self.alb = self.alb * (1 + (col - 1) * a[:, None])
            else:
                self.alb = self.alb * (1 - a[:, None]) + col * a[:, None]
        if rough is not None:
            self.rough = self.rough * (1 - a) + np.asarray(rough) * a
        if metal is not None:
            self.metal = self.metal * (1 - a) + np.asarray(metal) * a

    def relief(self, h, w=1.0, strength=1.0):
        """h(P) -> metres. Adds its slope to the normal."""
        a, b = self.L.bump(h, strength)
        self.dt += a * w
        self.db += b * w

    def relief_map(self, h, w=1.0):
        """Like relief, but from a height per texel (metres) instead of a function."""
        f, P = self.L.full(h), self.L.full(self.P)
        ok = self.L.full(np.ones(len(h)))
        yx = self.L.yx
        px = np.linalg.norm(np.roll(P, -1, 1) - P, axis=-1)[yx]
        good = (np.roll(ok, -1, 1) * np.roll(ok, 1, 1) * np.roll(ok, -1, 0) * np.roll(ok, 1, 0))[yx] > 0
        mpp = np.median(px[good & (px < 0.03)])
        gy, gx = np.gradient(f)
        lim = lambda g: np.clip(np.where(good, g[yx], 0) / mpp, -1.2, 1.2)
        self.dt += lim(gx) * w
        self.db -= lim(gy) * w

    def final_normal(self):
        """Tangent-space normal."""
        n = norm(self.N - self.L.T * self.dt[:, None] - self.L.Bt * self.db[:, None])
        q = np.stack([np.sum(n * self.L.T, -1), np.sum(n * self.L.Bt, -1), np.sum(n * self.N0, -1)], -1)
        q[:, 2] = np.maximum(q[:, 2], 0.08)
        return norm(q)

    def cavity(self, sigma=2.5):
        """Rough curvature from the transferred normals: >0 on ridges, <0 in folds."""
        n = self.L.full(self.N)
        t, b = self.L.T, self.L.Bt
        gy, gx = np.gradient(n, axis=(0, 1))
        dx, dy = gx[self.L.yx], gy[self.L.yx]
        c = np.sum(dx * t, -1) - np.sum(dy * b, -1)
        return np.clip(self.L.blur(c, sigma) * 4, -1, 1)


# ---------------------------------------------------------------- skin
def rotten_skin(c, m, base=(0.262, 0.262, 0.205), tint=0.84, dark=0.86, blotch=(0.125, 0.082, 0.098), green=(0.135, 0.165, 0.095), veins=0.6, seed=1,
                sores=0.35, grime=0.5, keep_detail=1.0):
    """Turns a photo skin into dead skin: drained, mottled, veined, dirty."""
    P = c.P[m]
    a = c.alb[m]
    l = lum(a)
    lm = np.median(l) + 1e-6
    det = (l / lm)[:, None] ** (1.25 * keep_detail)
    dead = np.asarray(base) * det
    a = a * (1 - tint) * dark + dead * tint * dark
    q = nz.warp(P, 9, 0.02, seed)
    b1 = smoothstep(0.02, 0.55, nz.fbm(q, 7, 4, 0.55, seed + 1))
    b2 = smoothstep(0.05, 0.6, nz.fbm(q, 13, 4, 0.55, seed + 2))
    a = a * (1 - 0.72 * b1[:, None]) + np.asarray(blotch) * det * 0.72 * b1[:, None]
    a = a * (1 - 0.55 * b2[:, None]) + np.asarray(green) * det * 0.55 * b2[:, None]
    pale = smoothstep(0.15, 0.6, nz.fbm(q, 10, 3, 0.55, seed + 12))[:, None]
    a = a * (1 - 0.35 * pale) + np.array([0.36, 0.35, 0.29]) * det * 0.35 * pale
    # veins: thin dark branching lines
    if veins > 0:
        w = nz.warp(P, 14, 0.018, seed + 3, 3)
        v = nz.ridged(w, 11, 2, 0.5, seed + 4) ** 1.0
        v = smoothstep(0.86, 0.97, v) * smoothstep(-0.1, 0.45, nz.fbm(P, 5, 2, 0.5, seed + 5))
        a = a * (1 - veins * 0.75 * v[:, None]) + np.array([0.045, 0.040, 0.060]) * veins * 0.75 * v[:, None]
    # small sores
    if sores > 0:
        f1, f2, cell = nz.worley(nz.warp(P, 30, 0.006, seed + 6), 26, seed + 7)
        s = smoothstep(0.30, 0.12, f1) * (cell < sores)
        ring = smoothstep(0.46, 0.30, f1) * (cell < sores) * (1 - s)
        a = a * (1 - 0.8 * s[:, None]) + DRY * 1.3 * 0.8 * s[:, None]
        a = a * (1 - 0.35 * ring[:, None]) + np.array([0.24, 0.10, 0.08]) * 0.35 * ring[:, None]
    g = smoothstep(-0.05, 0.6, nz.fbm(P, 18, 4, 0.6, seed + 8)) * grime
    a = a * (1 - 0.55 * g[:, None]) + DIRT * 0.9 * 0.55 * g[:, None]
    c.alb[m] = a
    c.rough[m] = np.clip(0.62 + 0.14 * nz.fbm(P, 20, 3, 0.5, seed + 9) + 0.12 * g, 0.38, 0.95)


def skin_relief(c, w, seed=3, amount=1.0):
    c.relief(lambda P: 0.0011 * amount * nz.fbm(P, 55, 3, 0.55, seed) + 0.0022 * amount * nz.fbm(P, 16, 2, 0.5, seed + 1), w)


def muscle(c, a, axis, seed=5, fresh=0.35, fat=0.25):
    """Exposed flesh. axis (n,3): fibre direction. a: 0..1 mask over all texels."""
    P = c.P
    ax = norm(axis)
    along = np.sum(P * ax, -1, keepdims=True) * ax
    q = (P - along) + along * 0.045
    f = nz.fbm(q, 130, 3, 0.6, seed)
    f2 = nz.fbm(q, 42, 2, 0.5, seed + 1)
    big = nz.fbm(P, 9, 3, 0.5, seed + 2)
    col = np.array([0.112, 0.0185, 0.0135]) * (1 + 0.65 * f[:, None] + 0.6 * f2[:, None])
    col = col * (1 - 0.45 * smoothstep(0.0, 0.8, big)[:, None]) + DRY * 0.45 * smoothstep(0.0, 0.8, big)[:, None]
    sinew = smoothstep(0.25, 0.75, nz.fbm(q, 24, 2, 0.5, seed + 3))
    col = col * (1 - fat * sinew[:, None]) + np.array([0.27, 0.155, 0.105]) * fat * sinew[:, None]
    c.over(a, np.maximum(col, 0.002), rough=np.clip(0.55 - fresh * 0.25 + 0.16 * f, 0.26, 0.8))
    c.relief(lambda p: 0.0016 * nz.fbm((p - np.sum(p * ax, -1, keepdims=True) * ax) + np.sum(p * ax, -1, keepdims=True) * ax * 0.045, 60, 2, 0.5, seed), a)


def wound(c, centre, radius, axis=(0, 0, 1), depth=0.006, seed=1, squash=(1, 1, 1), bone=False, only=None, ragged=0.35, dry=0.5):
    """A torn hole in skin or flesh: bruised rim, yellow fat edge, dark meat. Returns the inner mask."""
    d = (c.P - np.asarray(centre)) / (np.asarray(squash, float) * radius)
    r = np.linalg.norm(d, axis=-1)
    r = r + ragged * nz.fbm(c.P, 1.6 / radius, 4, 0.6, seed)
    lim = np.ones(len(r)) if only is None else np.asarray(only, float)
    bruise = smoothstep(2.1, 0.95, r) * lim
    c.over(0.75 * bruise, np.array([0.13, 0.045, 0.055]))
    rim = smoothstep(1.16, 1.02, r) * lim
    inn = smoothstep(1.0, 0.90, r) * lim
    c.over(rim * (1 - inn), np.array([0.33, 0.17, 0.10]), rough=0.45)
    muscle(c, inn, np.broadcast_to(np.asarray(axis, float), c.P.shape), seed + 3, fresh=0.6)
    c.over(inn * smoothstep(0.75, 0.2, r) * 0.65, DRY * 0.5, rough=0.3)
    if bone:
        k = smoothstep(0.52, 0.34, r + 0.15 * nz.fbm(c.P, 3.0 / radius, 3, 0.6, seed + 9)) * lim
        c.over(k, np.array([0.42, 0.33, 0.21]) * (0.8 + 0.3 * nz.fbm01(c.P, 60, 3, 0.5, seed)[:, None]), rough=0.5)
    ce, sq = np.asarray(centre), np.asarray(squash, float) * radius

    def h(P):
        q = np.linalg.norm((P - ce) / sq, axis=-1) + ragged * nz.fbm(P, 1.6 / radius, 4, 0.6, seed)
        return -depth * smoothstep(1.08, 0.72, q) + depth * 0.35 * smoothstep(1.35, 1.1, q) * smoothstep(0.98, 1.1, q)
    c.relief(h, lim)
    # blood creeping down from the hole
    drip(c, np.asarray(centre) - [0, 0, radius * 0.6], radius * 1.0, radius * 6, seed + 5, only=only, dry=dry)
    return inn


# ---------------------------------------------------------------- blood and dirt
def blood_col(P, dry, seed):
    t = np.clip(dry + 0.35 * nz.fbm(P, 12, 3, 0.5, seed), 0, 1)[:, None]
    return WET * (1 - t) + DRY * t


def soak(c, a, dry, seed):
    """Blood over whatever is there: folds stay visible, the rim dries darker, thin places let the cloth through."""
    l = lum(c.alb)
    b = c.L.blur(l, 14)
    fold = np.clip(l / np.maximum(b, 1e-4), 0.45, 1.7)[:, None]
    thin = 0.72 + 0.28 * smoothstep(-0.45, 0.25, nz.fbm(c.P, 21, 5, 0.65, seed + 7))
    rim = smoothstep(0.05, 0.35, a) * smoothstep(0.95, 0.55, a)
    col = blood_col(c.P, dry, seed) * fold * (1 - 0.45 * rim[:, None]) * (0.75 + 0.5 * nz.fbm01(c.P, 44, 4, 0.6, seed + 8))[:, None]
    c.over(a * thin, col, rough=0.50 + 0.32 * dry)


def splash(c, centre, radius, amount=1.0, seed=1, squash=(1, 1, 1), only=None, dry=0.7, drops=True):
    """Soaked patch with a broken edge and droplets around it."""
    d = (c.P - np.asarray(centre)) / (np.asarray(squash, float) * radius)
    r = np.linalg.norm(d, axis=-1)
    n = nz.fbm(nz.warp(c.P, 6 / (radius * 8), radius * 0.2, seed), 0.55 / radius, 5, 0.62, seed + 1)
    a = smoothstep(1.02, 0.80, r + 0.55 * n)
    if drops:
        f1, _, cell = nz.worley(c.P, 34, seed + 2)
        near = smoothstep(2.0, 0.9, r)
        a = np.maximum(a, smoothstep(0.34, 0.20, f1 / (0.25 + cell)) * (cell < 0.42 * near))
        f1, _, cell = nz.worley(c.P, 85, seed + 3)
        a = np.maximum(a, smoothstep(0.36, 0.22, f1 / (0.3 + cell)) * (cell < 0.40 * near))
    a = a * amount
    if only is not None:
        a = a * only
    soak(c, a * 0.94, dry, seed + 4)
    return a


def drip(c, start, width, length, seed=1, amount=0.95, only=None, dry=0.6, lean=(0, 0)):
    """Runs down from start (rest pose, so along -Z)."""
    P = c.P - np.asarray(start)
    s = np.clip(-P[:, 2] / length, 0, 1)
    x = P[:, 0] - lean[0] * -P[:, 2]
    y = P[:, 1] - lean[1] * -P[:, 2]
    q = np.stack([x, y, P[:, 2] * 0.10], -1)
    n = nz.fbm(q + 7.3 * seed, 6.0 / width * 0.35, 3, 0.55, seed)
    r = np.sqrt(x * x + (y * 0.6) ** 2) / width
    cut = 0.95 - 1.15 * s ** 0.8 + 0.75 * n
    a = smoothstep(0.0, 0.12, cut - r * (0.55 + 0.6 * s)) * smoothstep(0.02, -0.004, P[:, 2]) * (P[:, 2] > -length)
    if only is not None:
        a = a * only
    soak(c, a * amount, min(1, dry + 0.1), seed + 4)
    return a


def runs(c, path, n=12, width=(0.0018, 0.0045), length=(0.02, 0.12), seed=1, only=None, dry=0.4, amount=0.95, wobble=0.004, pool=1.0):
    """Single runs of liquid that leave a line (x, z of the rest pose) and end in a drop; pool: wet seam along the line itself."""
    rng = np.random.default_rng(seed)
    path = np.asarray(path, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    x, z = c.P[:, 0], c.P[:, 2]
    x = x + wobble * nz.fbm(c.P * [1, 0.3, 1], 34, 3, 0.55, seed + 2)
    a = np.zeros(len(x))
    lim = np.ones(len(x)) if only is None else np.asarray(only, float)
    idx = np.nonzero(lim > 0.01)[0]
    x, z = x[idx], z[idx]
    b = np.zeros(len(idx))
    for u in np.sort(rng.random(n)) * L[-1]:
        px, pz = np.interp(u, L, path[:, 0]), np.interp(u, L, path[:, 1])
        w = rng.uniform(*width)
        l = length[0] + (length[1] - length[0]) * rng.random() ** 1.8
        s = np.clip((pz - z) / l, 0, 1)
        r = w * (1.15 - 0.55 * s + 0.45 * smoothstep(0.86, 0.99, s))
        d = np.hypot(x - px, np.maximum(np.maximum(z - pz, pz - l - z), 0))
        b = np.maximum(b, smoothstep(r + 0.0009, r - 0.0009, d) * (0.72 + 0.28 * s))
    if pool:
        d = np.full(len(idx), 9.0)
        for p, q in zip(path[:-1], path[1:]):
            e = q - p
            t = np.clip(((x - p[0]) * e[0] + (z - p[1]) * e[1]) / max(e @ e, 1e-12), 0, 1)
            d = np.minimum(d, np.hypot(x - p[0] - t * e[0], z - p[1] - t * e[1]))
        k = nz.fbm(c.P[idx], 45, 4, 0.6, seed + 3)
        b = np.maximum(b, pool * smoothstep(0.0125, 0.003, d - 0.008 * k) * 0.85)
    a[idx] = b
    soak(c, a * lim * amount, dry, seed + 4)
    c.rough = np.where(a * lim > 0.4, np.minimum(c.rough, 0.22 + 0.4 * dry), c.rough)
    return a


def grime(c, m, amount=0.6, ground=0.5, seed=11, col=DIRT, dust=DUST, folds=0.6, dust_amount=0.4, settle=1.0):
    """Dirt in folds and patches, dust climbing up from the ground."""
    P = c.P
    f = np.clip(-c.cavity(3.0), 0, 1) * folds + np.clip(1 - c.ao, 0, 1) * 0.5
    n = nz.fbm(P, 9.0, 5, 0.65, seed)
    n2 = nz.fbm01(P, 34, 4, 0.6, seed + 1)
    a = np.clip(amount * (0.30 + 0.55 * smoothstep(-0.35, 0.8, n) * (0.55 + 0.9 * n2) + f), 0, 0.88) * m
    c.over(a * 0.70, np.asarray(col) * (0.7 + 0.5 * nz.fbm01(P, 60, 3, 0.5, seed + 2)[:, None]), rough=0.95)
    n3 = nz.fbm01(P, 26, 5, 0.65, seed + 3)
    z = smoothstep(ground, 0.0, P[:, 2] + 0.07 * nz.fbm(P, 11, 4, 0.6, seed + 5)) ** 1.3 * (0.35 + 0.9 * n3) * dust_amount * m
    up = smoothstep(0.25, 0.95, c.N0[:, 2]) * 0.30 * settle * dust_amount * (0.4 + 0.9 * n3) * m  # settles on shoulders and brims
    c.over(np.maximum(z, up), np.asarray(dust) * (0.75 + 0.45 * nz.fbm01(P, 90, 3, 0.55, seed + 4)[:, None]), rough=0.97)


def worn(c, m, amount=0.4, seed=21, lighten=1.7):
    """Faded, threadbare raised parts."""
    e = np.clip(c.cavity(1.5), 0, 1)
    n = nz.fbm01(c.P, 26, 4, 0.6, seed)
    a = np.clip(e * 1.6 * n + 0.35 * smoothstep(0.55, 0.85, n), 0, 1) * amount * m
    c.over(a, np.clip(c.alb * lighten + 0.02, 0, 0.7))


def weave(c, m, freq=900.0, amount=0.0004, seed=31):
    """Fine cloth grain, only for the normal map."""
    c.relief(lambda P: amount * nz.fbm(P, freq * 0.35, 2, 0.6, seed), m)


def recolour(c, m, col, keep=1.0, gamma=1.0):
    """Repaints cloth but keeps its photographed light and dark."""
    l = lum(c.alb[m])
    r = (l / max(np.median(l), 1e-5)) ** gamma
    r = 1 + (np.clip(r, 0.15, 3.0) - 1) * keep
    c.alb[m] = np.clip(np.asarray(col) * r[:, None], 0.0015, 0.85)


def living_skin(c, m, tint=(0.78, 0.60, 0.47), burn=0.35, dirt=0.45, seed=61, rough=0.55):
    """Weather-beaten living skin: tan, sunburn on what sticks out, ground-in dirt."""
    P = c.P[m]
    a = c.alb[m] * np.asarray(tint)
    b = smoothstep(-0.1, 0.6, nz.fbm(P, 14, 4, 0.6, seed)) * burn
    a = a * (1 - b[:, None]) + a * np.array([1.25, 0.70, 0.62]) * b[:, None]
    g = smoothstep(-0.15, 0.65, nz.fbm(P, 24, 5, 0.65, seed + 1)) * dirt
    a = a * (1 - 0.75 * g[:, None]) + DIRT * 0.9 * 0.75 * g[:, None]
    c.alb[m] = a
    c.rough[m] = np.clip(rough + 0.12 * nz.fbm(P, 30, 3, 0.5, seed + 2) + 0.1 * g, 0.3, 0.95)


def strands(c, m, col, grey=0.0, seed=51, rough=0.55, greycol=(0.27, 0.255, 0.23), root=0.55, relief=1.0, greasy=0.3):
    """Hair locks: streaks that follow each lock (coordinates stored with the mesh)."""
    if not m.any():
        return
    r = c.x["hr"]
    q = np.stack([c.x["hx"] + 3.1 * r, c.x["hy"] + 7.7 * r, c.x["hz"] + c.x["hs"] * 0.045], -1)
    s, s2 = nz.fbm(q, 420, 2, 0.6, seed), nz.fbm(q, 150, 2, 0.6, seed + 1)
    k = np.asarray(col) * (0.70 + 0.60 * r)[:, None]
    if grey > 0:
        g = np.clip(grey * (0.55 + 1.5 * s2 + 0.8 * (r - 0.5)), 0, 1)[:, None]
        k = k * (1 - g) + np.asarray(greycol) * g
    k = k * np.clip(1 + 0.8 * s + 0.8 * s2, 0.20, 2.2)[:, None] * (root + (1 - root) * smoothstep(0.0, 0.35, c.x["hl"]))[:, None]
    c.alb[m] = np.clip(k, 0.002, 0.8)[m]
    c.rough[m] = np.clip(rough - greasy * 0.3 + 0.22 * s, 0.25, 0.95)[m]
    c.relief_map((0.0011 * s2 + 0.0004 * s) * relief, m.astype(float))


def scratches(c, m, amount=0.5, seed=71, col=(0.30, 0.29, 0.28), axis=(1, 0.2, 0.6), freq=60, metal=None):
    """Thin straight scratches in a few directions."""
    P = c.P
    a = np.zeros(len(P))
    for k in range(4):
        ax = norm(np.asarray(axis, float) + np.random.default_rng(seed + k).normal(0, 0.7, 3))
        q = P - np.sum(P * ax, -1, keepdims=True) * ax * 0.94
        a = np.maximum(a, smoothstep(0.88, 0.97, nz.ridged(q, freq * (1 + 0.4 * k), 1, 0.5, seed + k)) * smoothstep(0.05, 0.4, nz.fbm(P, 11, 3, 0.6, seed + 20 + k)))
    a = a * amount * m
    c.over(a, np.asarray(col), rough=0.5, metal=metal)
    return a


def rust(c, m, amount=0.5, seed=81, freq=16):
    """Orange-brown rust in patches, darker in the middle."""
    n = nz.fbm(c.P, freq, 5, 0.65, seed)
    a = smoothstep(0.45 - 0.6 * amount, 0.75 - 0.5 * amount, n + 0.35 * np.clip(-c.cavity(2.0), 0, 1)) * m
    col = np.array([0.16, 0.058, 0.022]) * (0.6 + 0.9 * nz.fbm01(c.P, 70, 3, 0.6, seed + 1))[:, None]
    c.over(a * 0.9, col, rough=0.92, metal=0.0)
    return a


def steel(c, m, col=(0.30, 0.295, 0.29), rough=0.38, seed=91):
    P = c.P[m]
    c.alb[m] = np.asarray(col) * (0.8 + 0.4 * nz.fbm01(P, 30, 4, 0.6, seed))[:, None]
    c.rough[m] = np.clip(rough + 0.25 * nz.fbm(P, 45, 4, 0.6, seed + 1), 0.15, 0.9)
    c.metal[m] = 1.0


def leather(c, m, col, rough=0.55, seed=95, wear=0.5, bumps=0.0009, grain=0.0):
    P = c.P[m]
    c.alb[m] = np.asarray(col) * (0.65 + 0.75 * nz.fbm01(P, 28, 5, 0.6, seed))[:, None]
    c.rough[m] = np.clip(rough + 0.2 * nz.fbm(P, 60, 3, 0.6, seed + 1), 0.25, 0.95)
    c.relief(lambda p: bumps * nz.fbm(p, 120, 3, 0.6, seed + 2), m.astype(float))
    if grain:  # the skin's own pebbling
        f, _, _ = nz.worley(c.P, 780, seed + 4)
        c.relief_map(np.where(m, grain * smoothstep(0.05, 0.65, f), 0))
    worn(c, m.astype(float), wear, seed + 3, 2.2)


def wood(c, m, axis, col=(0.115, 0.050, 0.024), seed=101, rough=0.45):
    ax = norm(np.asarray(axis, float))
    f = lambda p, fr: nz.fbm(p - np.sum(p * ax, -1, keepdims=True) * ax * 0.93, fr, 3, 0.6, seed)
    g = f(c.P, 95)
    c.alb[m] = (np.asarray(col) * (1 + 0.9 * g)[:, None])[m]
    c.rough[m] = np.clip(rough + 0.2 * g, 0.2, 0.9)[m]
    worn(c, m.astype(float), 0.45, seed + 1, 2.0)


def text_mask(text, size=128, stroke=0.0, spacing=0):
    """Lettering as a float image. Pillow's built-in font (Aileron, CC0)."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.load_default(size)
    st = int(round(size * stroke))
    w = int(sum(f.getlength(ch) + spacing + st for ch in text) + 4 * st + 20)
    im = Image.new("L", (w, int(size * 1.35) + 2 * st), 0)
    d = ImageDraw.Draw(im)
    x = 10 + st
    for ch in text:
        d.text((x, st), ch, fill=255, font=f, stroke_width=st, stroke_fill=255)
        x += f.getlength(ch) + spacing + st
    b = im.getbbox()
    return np.asarray(im.crop(b), np.float32) / 255.0


def decal(c, m, img, origin, right, up, width, normal=None):
    """Projects an image (H,W) onto the surface; returns coverage per texel. width in metres."""
    h, w = img.shape[:2]
    right, up = norm(np.asarray(right, float)), norm(np.asarray(up, float))
    d = c.P - np.asarray(origin, float)
    u = (d @ right) / width + 0.5
    v = 0.5 - (d @ up) / (width * h / w)
    ok = (u > 0) & (u < 1) & (v > 0) & (v < 1) & np.asarray(m, bool)
    if normal is not None:
        ok &= (c.N0 @ norm(np.asarray(normal, float))) > 0.25
    out = np.zeros(len(c.P))
    from scipy.ndimage import map_coordinates
    out[ok] = map_coordinates(img, [v[ok] * h - 0.5, u[ok] * w - 0.5], order=1, mode="constant")
    return out
