"""Texel-level work: rasterise the low-poly UV layout, look up the matching point on the
high-poly parts, move colour and normals across, and write the final maps."""
from .common import np, norm, to_gltf  # noqa: F401  (venv path)

import numba as nb
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree


@nb.njit(cache=True)
def _raster(uv, size, tri_id, bary, pad):
    """uv (t,3,2) in pixels. Every texel whose centre is inside a triangle (or within pad of it) gets the
    triangle and barycentric coordinates; inside hits win over padded ones."""
    H = W = size
    best = np.full((H, W), 1e9, np.float32)
    for t in range(len(uv)):
        x0, y0 = uv[t, 0, 0], uv[t, 0, 1]
        x1, y1 = uv[t, 1, 0], uv[t, 1, 1]
        x2, y2 = uv[t, 2, 0], uv[t, 2, 1]
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-12:
            continue
        xa = max(int(np.floor(min(x0, x1, x2) - pad)), 0)
        xb = min(int(np.ceil(max(x0, x1, x2) + pad)), W - 1)
        ya = max(int(np.floor(min(y0, y1, y2) - pad)), 0)
        yb = min(int(np.ceil(max(y0, y1, y2) + pad)), H - 1)
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                px, py = x + 0.5, y + 0.5
                a = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / d
                b = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / d
                c = 1 - a - b
                if a >= 0 and b >= 0 and c >= 0:
                    dist = 0.0
                    ca, cb, cc = a, b, c
                else:
                    # closest point on the triangle outline
                    dist = 1e9
                    ca = cb = cc = 0.0
                    for e in range(3):
                        if e == 0:
                            ax, ay, bx, by = x0, y0, x1, y1
                        elif e == 1:
                            ax, ay, bx, by = x1, y1, x2, y2
                        else:
                            ax, ay, bx, by = x2, y2, x0, y0
                        ex, ey = bx - ax, by - ay
                        L = ex * ex + ey * ey
                        s = 0.0 if L < 1e-12 else min(max(((px - ax) * ex + (py - ay) * ey) / L, 0.0), 1.0)
                        dd = (ax + ex * s - px) ** 2 + (ay + ey * s - py) ** 2
                        if dd < dist:
                            dist = dd
                            if e == 0:
                                ca, cb, cc = 1 - s, s, 0.0
                            elif e == 1:
                                ca, cb, cc = 0.0, 1 - s, s
                            else:
                                ca, cb, cc = s, 0.0, 1 - s
                    dist = np.sqrt(dist) + 1e-3
                    if dist > pad:
                        continue
                if dist < best[y, x]:
                    best[y, x] = dist
                    tri_id[y, x] = t
                    bary[y, x, 0], bary[y, x, 1], bary[y, x, 2] = ca, cb, cc
    return best


@nb.njit(cache=True, inline="always")
def _cpt(p, a, b, c):
    """Closest point on triangle, returns squared distance and barycentrics."""
    ab, ac, ap = b - a, c - a, p - a
    d1 = ab[0] * ap[0] + ab[1] * ap[1] + ab[2] * ap[2]
    d2 = ac[0] * ap[0] + ac[1] * ap[1] + ac[2] * ap[2]
    if d1 <= 0 and d2 <= 0:
        u, v, w = 1.0, 0.0, 0.0
    else:
        bp = p - b
        d3 = ab[0] * bp[0] + ab[1] * bp[1] + ab[2] * bp[2]
        d4 = ac[0] * bp[0] + ac[1] * bp[1] + ac[2] * bp[2]
        if d3 >= 0 and d4 <= d3:
            u, v, w = 0.0, 1.0, 0.0
        else:
            vc = d1 * d4 - d3 * d2
            if vc <= 0 and d1 >= 0 and d3 <= 0:
                t = d1 / (d1 - d3)
                u, v, w = 1 - t, t, 0.0
            else:
                cp = p - c
                d5 = ab[0] * cp[0] + ab[1] * cp[1] + ab[2] * cp[2]
                d6 = ac[0] * cp[0] + ac[1] * cp[1] + ac[2] * cp[2]
                if d6 >= 0 and d5 <= d6:
                    u, v, w = 0.0, 0.0, 1.0
                else:
                    vb = d5 * d2 - d1 * d6
                    if vb <= 0 and d2 >= 0 and d6 <= 0:
                        t = d2 / (d2 - d6)
                        u, v, w = 1 - t, 0.0, t
                    else:
                        va = d3 * d6 - d5 * d4
                        if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
                            t = (d4 - d3) / ((d4 - d3) + (d5 - d6))
                            u, v, w = 0.0, 1 - t, t
                        else:
                            dn = 1.0 / (va + vb + vc)
                            v, w = vb * dn, vc * dn
                            u = 1 - v - w
    q = a * u + b * v + c * w - p
    return q[0] * q[0] + q[1] * q[1] + q[2] * q[2], u, v, w


@nb.njit(cache=True, parallel=True)
def _closest(P, Nn, A, B, C, TN, cand, nbias, outi, outb, outd):
    for i in nb.prange(len(P)):
        best, bi = 1e18, -1
        b0 = b1 = b2 = 0.0
        for k in range(cand.shape[1]):
            t = cand[i, k]
            if t < 0:
                continue
            d, u, v, w = _cpt(P[i], A[t], B[t], C[t])
            # prefer surfaces that face the same way
            dn = TN[t, 0] * Nn[i, 0] + TN[t, 1] * Nn[i, 1] + TN[t, 2] * Nn[i, 2]
            s = d + (nbias * (0.25 - dn)) ** 2 if dn < 0.25 else d
            if s < best:
                best, bi = s, t
                b0, b1, b2 = u, v, w
        outi[i] = bi
        outb[i, 0], outb[i, 1], outb[i, 2] = b0, b1, b2
        outd[i] = np.sqrt(best)


class HighPart:
    """A high-poly part prepared for lookups."""

    def __init__(self, part, name=None):
        self.p = part
        t = part.tris()
        self.lt = t
        v = part.lv[t]
        self.v = v
        self.A, self.B, self.C = part.co[v[:, 0]], part.co[v[:, 1]], part.co[v[:, 2]]
        fn = np.cross(self.B - self.A, self.C - self.A)
        self.area = np.linalg.norm(fn, axis=1) * 0.5
        self.TN = norm(fn)
        self.vn = part.vnormals()
        # tangents along UV0
        uv = part.uv[t]
        e1, e2 = self.B - self.A, self.C - self.A
        d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        r = np.where(np.abs(r) < 1e-12, 1e-12, r)
        self.tan = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]
        self.bit = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
        vt, vb = np.zeros_like(part.co), np.zeros_like(part.co)
        for k in range(3):
            np.add.at(vt, v[:, k], norm(self.tan) * self.area[:, None])
            np.add.at(vb, v[:, k], norm(self.bit) * self.area[:, None])
        self.vt, self.vb = vt, vb
        # sample points for candidate search
        cen = (self.A + self.B + self.C) / 3
        size = np.sqrt(np.maximum(self.area, 1e-12))
        med = np.median(size)
        pts, ids = [cen, self.A, self.B, self.C], [np.arange(len(cen))] * 4
        big = np.nonzero(size > 1.5 * med)[0]
        rng = np.random.default_rng(1)
        for i in big:
            n = int(min(400, (size[i] / med) ** 2 * 3))
            a, b = rng.random(n), rng.random(n)
            m = a + b > 1
            a[m], b[m] = 1 - a[m], 1 - b[m]
            pts.append(self.A[i] + a[:, None] * e1[i] + b[:, None] * e2[i])
            ids.append(np.full(n, i))
        self.ids = np.concatenate(ids)
        self.tree = cKDTree(np.concatenate(pts))

    def lookup(self, P, Nn, k=14, nbias=0.02):
        d, j = self.tree.query(P, k=k, workers=-1)
        cand = self.ids[np.minimum(j, len(self.ids) - 1)].astype(np.int64)
        oi, ob, od = np.empty(len(P), np.int64), np.empty((len(P), 3)), np.empty(len(P))
        _closest(np.asarray(P, float), np.asarray(Nn, float), self.A, self.B, self.C, self.TN, cand, float(nbias), oi, ob, od)
        return oi, ob, od

    def attr(self, i, b, name):
        a = self.p.extra[name]
        return (a[self.v[i]] * b).sum(1)

    def uv0(self, i, b):
        return np.einsum("nkc,nk->nc", self.p.uv[self.lt[i]], b)

    def normal(self, i, b):
        return norm(np.einsum("nkc,nk->nc", self.vn[self.v[i]], b))

    def frame(self, i, b):
        n = self.normal(i, b)
        t = np.einsum("nkc,nk->nc", self.vt[self.v[i]], b)
        t = norm(t - np.sum(t * n, -1, keepdims=True) * n)
        bt = np.einsum("nkc,nk->nc", self.vb[self.v[i]], b)
        s = np.sign(np.sum(np.cross(n, t) * bt, -1, keepdims=True))
        s = np.where(s == 0, 1, s)
        return t, np.cross(n, t) * s, n


_img = {}


def image(path, srgb=True, size=None):
    """Float RGBA image, linear if srgb. Cached."""
    key = (str(path), srgb, size)
    if key not in _img:
        im = Image.open(path)
        im = im.convert("RGBA")
        if size and max(im.size) > size:
            im = im.resize((size * im.width // max(im.size), size * im.height // max(im.size)), Image.LANCZOS)
        a = np.asarray(im, np.float32) / 255.0
        if srgb:
            a = np.concatenate([to_linear(a[..., :3]), a[..., 3:]], -1)
        _img[key] = a
    return _img[key]


def to_linear(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(np.asarray(c, np.float32), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def sample(img, uv, blur=0.0):
    """Bilinear, repeating. uv with v up."""
    H, W = img.shape[:2]
    if blur > 0:
        img = ndimage.gaussian_filter(img, (blur, blur, 0), mode="wrap")
    x = uv[:, 0] * W - 0.5
    y = (1 - uv[:, 1]) * H - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    a = img[y0 % H, x0 % W] * (1 - fx) + img[y0 % H, (x0 + 1) % W] * fx
    b = img[(y0 + 1) % H, x0 % W] * (1 - fx) + img[(y0 + 1) % H, (x0 + 1) % W] * fx
    return a * (1 - fy) + b * fy


class Layout:
    """Texels of a low-poly mesh. co, no, ta, uv are per loop; tri = loop indices (t,3)."""

    def __init__(self, co, no, ta, uv, tri, size, pad=6, tri_part=None):
        self.size = size
        px = np.stack([uv[:, 0] * size, (1 - uv[:, 1]) * size], -1)[tri]
        tid = np.full((size, size), -1, np.int32)
        bar = np.zeros((size, size, 3), np.float32)
        dist = _raster(px.astype(np.float64), size, tid, bar, float(pad))
        self.mask = tid >= 0
        self.core = dist <= 0
        self.yx = np.nonzero(self.mask)
        self.t = tid[self.yx]
        self.b = bar[self.yx].astype(float)
        L = tri[self.t]
        self.L = L
        self.P = np.einsum("nkc,nk->nc", co[L], self.b)
        self.N = norm(np.einsum("nkc,nk->nc", no[L], self.b))
        T = np.einsum("nkc,nk->nc", ta[L][..., :3], self.b)
        self.T = norm(T - np.sum(T * self.N, -1, keepdims=True) * self.N)
        self.Bt = np.cross(self.N, self.T) * ta[L[:, 0], 3:4]
        self.part = None if tri_part is None else tri_part[self.t]
        self.coverage = float(self.core.mean())

    def interp(self, a):
        """Per-loop attribute -> texels."""
        a = np.asarray(a, float)
        return np.einsum("nk...,nk->n...", a[self.L], self.b)

    def full(self, v, fill=0.0):
        v = np.asarray(v)
        out = np.full((self.size, self.size) + v.shape[1:], fill, np.float32)
        out[self.yx] = v
        return out

    def grow(self, img):
        """Fills everything outside the islands with the nearest texel, so mip maps do not bleed black."""
        idx = ndimage.distance_transform_edt(~self.mask, return_distances=False, return_indices=True)
        return img[idx[0], idx[1]]

    def blur(self, v, sigma):
        """Blur within the islands."""
        v = np.asarray(v, float)
        f = self.full(v)
        m = self.mask.astype(np.float32)
        s = (sigma, sigma) + (0,) * (f.ndim - 2)
        a = ndimage.gaussian_filter(f, s)
        b = ndimage.gaussian_filter(m, sigma)
        a = a / np.maximum(b, 1e-4).reshape(b.shape + (1,) * (f.ndim - 2))
        return a[self.yx]

    def bump(self, height, strength=1.0):
        """World-space normal change from a height function h(P) -> metres. Returns perturbed normals (n,3)."""
        e = 0.0008
        h0 = height(self.P)
        dt = (height(self.P + self.T * e) - h0) / e
        db = (height(self.P + self.Bt * e) - h0) / e
        return dt * strength, db * strength


def save_png(path, a, mode="RGB"):
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(a, mode if a.ndim == 3 else "L").save(path, optimize=True)


def save_jpg(path, a, q=92):
    a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(a, "RGB").save(path, quality=q, subsampling=0)


def encode_normal(n):
    return norm(n) * 0.5 + 0.5
