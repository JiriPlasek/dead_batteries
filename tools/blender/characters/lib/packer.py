"""Packs UV islands tightly: bitmaps of the islands are slid into the first free place (numba)."""
from .common import np

import numba as nb


@nb.njit(cache=True)
def _mask(tri, W, H, pad, out):
    """Cells within `pad` of any triangle."""
    for t in range(len(tri)):
        x0, y0, x1, y1, x2, y2 = tri[t, 0, 0], tri[t, 0, 1], tri[t, 1, 0], tri[t, 1, 1], tri[t, 2, 0], tri[t, 2, 1]
        xa, xb = max(int(min(x0, x1, x2) - pad - 1), 0), min(int(max(x0, x1, x2) + pad + 1), W - 1)
        ya, yb = max(int(min(y0, y1, y2) - pad - 1), 0), min(int(max(y0, y1, y2) + pad + 1), H - 1)
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                if out[y, x]:
                    continue
                px, py = x + .5, y + .5
                if abs(d) > 1e-12:
                    a = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / d
                    b = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / d
                    if a >= 0 and b >= 0 and a + b <= 1:
                        out[y, x] = True
                        continue
                best = 1e18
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
                    best = min(best, (ax + ex * s - px) ** 2 + (ay + ey * s - py) ** 2)
                if best <= pad * pad:
                    out[y, x] = True


def _bits(m):
    """Rows as 64-bit words, with room for shifting."""
    h, w = m.shape
    n = (w + 63) // 64
    q = np.zeros((h, n * 64), bool)
    q[:, :w] = m
    k = np.uint64(1) << np.arange(64, dtype=np.uint64)
    return (q.reshape(h, n, 64) * k).sum(-1, dtype=np.uint64)


@nb.njit(cache=True)
def _place(occ, bits, w, S, ylim):
    """First free place, lowest row first. occ (S rows, words + 1)."""
    h, n = bits.shape
    for y in range(0, ylim - h + 1):
        x = 0
        while x <= S - w:
            wd, sh = x >> 6, x & 63
            hit = False
            for r in range(h):
                o = occ[y + r]
                for k in range(n):
                    b = bits[r, k]
                    if b == 0:
                        continue
                    if o[wd + k] & (b << np.uint64(sh)):
                        hit = True
                        break
                    if sh and (o[wd + k + 1] & (b >> np.uint64(64 - sh))):
                        hit = True
                        break
                if hit:
                    break
            if not hit:
                return y, x
            x += 1
    return -1, -1


@nb.njit(cache=True)
def _put(occ, bits, y, x):
    h, n = bits.shape
    wd, sh = x >> 6, x & 63
    for r in range(h):
        for k in range(n):
            b = bits[r, k]
            occ[y + r, wd + k] |= b << np.uint64(sh)
            if sh:
                occ[y + r, wd + k + 1] |= b >> np.uint64(64 - sh)


def _upright(P):
    """Rotation that gives the smallest bounding box."""
    from scipy.spatial import ConvexHull
    try:
        H = P[ConvexHull(P).vertices]
    except Exception:
        return 0.0
    best = (1e18, 0.0)
    for a, b in zip(H, np.roll(H, -1, 0)):
        an = np.arctan2(*(b - a)[::-1])
        c, s = np.cos(-an), np.sin(-an)
        q = H @ np.array([[c, s], [-s, c]])
        A = np.prod(q.max(0) - q.min(0))
        if A < best[0]:
            best = (A, -an)
    return best[1]


def pack(islands, size=2048, pad=6, grid=1024, rounds=7, verbose=True):
    """islands: list of (t,3,2) triangles in equal units. Returns (scale, [(R 2x2, offset)]) so that uv = P @ R * scale + offset in 0..1."""
    pre = []
    for t in islands:
        a = _upright(t.reshape(-1, 2))
        c, s = np.cos(a), np.sin(a)
        pre.append(np.array([[c, s], [-s, c]]))
    cr = lambda a, b: a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    A = sum(.5 * np.abs(cr(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])).sum() for t in islands)
    if verbose:
        e = np.array([np.ptp(t.reshape(-1, 2), 0).max() for t in islands])
        print("islands: area %.3f, largest extents %s" % (A, np.round(np.sort(e)[::-1][:6], 2)), flush=True)
    turn = [np.array([[1.0, 0], [0, 1]]), np.array([[0, 1.0], [-1, 0]]), np.array([[-1.0, 0], [0, -1]]), np.array([[0, -1.0], [1, 0]])]
    p = pad / size * grid / 2

    def attempt(sc):
        k = sc * grid
        items = []
        for i, t in enumerate(islands):
            v = []
            for r in turn:
                R = pre[i] @ r
                q = t @ R * k
                lo = q.reshape(-1, 2).min(0) - p - .5
                q = q - lo
                w, h = np.ceil(q.reshape(-1, 2).max(0) + p + .5).astype(int)
                if w > grid or h > grid:
                    continue
                m = np.zeros((h, w), bool)
                _mask(q.astype(np.float64), w, h, float(p), m)
                v.append((_bits(m), w, h, R, lo))
            if not v:
                return None
            items.append((max(v[0][1], v[0][2]) ** 1.2 * min(v[0][1], v[0][2]), i, v))
        items.sort(key=lambda x: -x[0])
        occ = np.zeros((grid, grid // 64 + 3), np.uint64)
        occ[:, grid // 64:] = np.uint64(0xFFFFFFFFFFFFFFFF)
        out = [None] * len(islands)
        for _, i, v in items:
            best = None
            for b, w, h, R, lo in v:
                y, x = _place(occ, b, w, grid, grid)
                if y >= 0 and (best is None or y + h < best[0]):
                    best = (y + h, y, x, b, R, lo)
            if best is None:
                return None
            _, y, x, b, R, lo = best
            _put(occ, b, y, x)
            out[i] = (R, (np.array([x, y]) - lo) / grid)
        return out
    hi = np.sqrt(.95 / A)
    lo_, res = 0, None
    s = np.sqrt(.70 / A)
    for r in range(rounds):
        o = attempt(s)
        if o is None:
            hi = s
        else:
            lo_, res = s, o
        if lo_ == 0:
            s *= .88
        elif hi / lo_ < 1.012:
            break
        else:
            s = .5 * (lo_ + hi)
    while res is None:
        s *= .85
        res = attempt(s)
        lo_ = s
    if verbose:
        print("packed %d islands, %.0f%% filled" % (len(islands), 100 * A * lo_ ** 2), flush=True)
    return lo_, res
