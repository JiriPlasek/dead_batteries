"""A coat painted lock by lock, in texture space: every lock follows the way the hair lies on the surface, those nearer to the head cover the
roots of those behind them. Also streaks of single hairs (noise smeared along the same field)."""
import numba as nb
from .common import np, norm, smoothstep


@nb.njit(cache=True)
def _smear(noise, dx, dy, isl, jump, n):
    H, W = noise.shape
    out = np.zeros_like(noise)
    for i in range(H):
        for j in range(W):
            if isl[i, j] == 0:
                continue
            s, k = noise[i, j], 1
            for sg in (-1.0, 1.0):
                me = isl[i, j]
                x, y = j + .5, i + .5
                a0, b0 = i, j
                for _ in range(n):
                    x += sg * dx[a0, b0]
                    y += sg * dy[a0, b0]
                    a, b = int(y), int(x)
                    if a < 0 or b < 0 or a >= H or b >= W or isl[a, b] != me or (jump[a, b] == -2 and jump[a0, b0] >= 0):
                        t = jump[a0, b0]            # over the seam, to where the surface goes on
                        if t < 0:
                            break
                        a, b = t // W, t % W
                        x, y, me = b + .5, a + .5, isl[a, b]
                    s += noise[a, b]
                    k += 1
                    a0, b0 = a, b
            out[i, j] = s / np.sqrt(k)
    return out


@nb.njit(cache=True)
def _locks(sx, sy, length, width, lift, sway, dx, dy, isl, jump):
    H, W = isl.shape
    top = np.full((H, W), -9.0, np.float32)
    along = np.zeros((H, W), np.float32)
    across = np.zeros((H, W), np.float32)
    who = np.full((H, W), -1, np.int32)
    bx, by, bs = np.zeros(8), np.zeros(8), np.zeros(8, np.int64)
    for k in range(len(sx)):
        n = int(length[k] * 1.6)
        bx[0], by[0], bs[0] = sx[k], sy[k], 0
        todo, made = 1, 1
        while todo:
            todo -= 1
            x, y, s0 = bx[todo], by[todo], bs[todo]
            me = isl[int(y), int(x)]
            px, py = 0.0, 0.0
            was = False
            for s in range(s0, n):
                t = s / n
                a, b = int(y), int(x)
                if a < 0 or b < 0 or a >= H or b >= W or isl[a, b] != me:
                    break
                ex, ey = dx[a, b], dy[a, b]
                if s > s0 and ex * px + ey * py < 0:         # the field turned round: a crest between two sides
                    break
                px, py = ex, ey
                w = width[k] * (.55 + .45 * min(t / .25, 1.0)) * (1 - t) ** .55 + .25
                rise = min(t / .20, 1.0)
                h = lift[k] + rise * rise * (3 - 2 * rise) * (1.0 - .34 * t)
                m = int(w * 1.7) + 1
                for i in range(-m, m + 1):
                    q = i / (m + .01)
                    u, v = x - ey * q * w, y + ex * q * w
                    c, d = int(v), int(u)
                    if c < 0 or d < 0 or c >= H or d >= W or isl[c, d] != me:
                        continue
                    hh = h - .30 * q * q
                    if hh > top[c, d]:
                        top[c, d], along[c, d], across[c, d], who[c, d] = hh, t, q, k
                z = sway[k] * np.sin(t * 5.0 + sway[k] * 40)
                x += (ex - ey * z) * .625
                y += (ey + ex * z) * .625
                a1, b1 = int(y), int(x)
                if not was and made < 6 and jump[a, b] >= 0 and (a1 < 0 or b1 < 0 or a1 >= H or b1 >= W or isl[a1, b1] != me or jump[a1, b1] == -2):
                    was = True                      # goes on beyond the seam as well, and here into the margin
                    g = jump[a, b]
                    bx[todo], by[todo], bs[todo] = g % W + .5, g // W + .5, s + 1
                    todo += 1
                    made += 1
    return top, along, across, who


def islands(A, L):
    """Number (from 1) of the piece of the atlas each texel lies on."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, node = np.unique(np.concatenate([A.lv[:, None], np.round(A.uv * 1e5)], 1), axis=0, return_inverse=True)
    node = node.ravel()
    t = node.reshape(-1, 3)
    n = node.max() + 1
    g = coo_matrix((np.ones(2 * len(t)), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n))
    return connected_components(g, directed=False)[1][node[L.L[:, 0]]] + 1


class Coat:
    def __init__(self, c, lie, flow=None):
        """lie: direction per texel (3D). flow: optional (mask, column, row): directions given in the picture itself."""
        L = self.L = c.L
        e = np.stack([np.sum(lie * L.T, -1), -np.sum(lie * L.Bt, -1)], -1)
        if flow is not None:
            m, u, v = flow
            e[m] = np.stack([u[m], v[m]], -1)
        e = e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-6)
        self.dx, self.dy = L.full(e[:, 0]).astype(np.float32), L.full(e[:, 1]).astype(np.float32)
        self.isl = L.full(islands(c.d["atlas"], L)).astype(np.int32)
        self.jump = self.seams()

    def seams(self):
        """For the texels along the edge of an island: the texel of another one that lies next to it on the surface (row * size + column). -1: none, -2: margin outside the triangles."""
        from scipy.ndimage import minimum_filter, maximum_filter
        from scipy.spatial import cKDTree
        L, S = self.L, self.isl.shape[1]
        core = L.core & L.mask
        same = core & (minimum_filter(np.where(core, self.isl, 0), 3) == maximum_filter(np.where(core, self.isl, 0), 3))
        yx = L.yx
        k = np.nonzero((core & ~same)[yx])[0]
        g = np.nonzero(core[yx])[0]
        isl = self.isl[yx]
        out = np.where(L.mask & ~core, -2, -1).astype(np.int32)
        t = cKDTree(L.P[g])
        near, idx = t.query(L.P[k], 24, distance_upper_bound=.012)
        ok = (idx < len(g))
        gi = np.where(ok, g[np.minimum(idx, len(g) - 1)], 0)
        good = ok & (isl[gi] != isl[k][:, None]) & (np.sum(L.N[gi] * L.N[k][:, None], -1) > .3)
        first = good.argmax(1)
        has = good.any(1)
        q = gi[np.arange(len(k)), first][has]
        out[yx[0][k[has]], yx[1][k[has]]] = yx[0][q] * S + yx[1][q]
        return out

    def streaks(self, seed, n=9, fine=0.0):
        """Hairs: mean 0, spread 1. fine: how many texels wide they are blurred first."""
        from scipy.ndimage import gaussian_filter
        z = np.random.default_rng(seed).normal(size=self.isl.shape).astype(np.float32)
        if fine:
            z = gaussian_filter(z, fine)
        o = _smear(z, self.dx, self.dy, self.isl, self.jump, n)[self.L.yx]
        return o / max(o.std(), 1e-6)

    def locks(self, density, length, width, seed, sway=.10, rough=.55):
        """density: locks per texel, length and width (half) in texels, all per texel. Gives per texel: height (-9: none), 0 at the root .. 1 at the tip, across (-1..1), and the texel in which the lock on top is rooted (-1: none)."""
        g = np.random.default_rng(seed)
        k = np.nonzero(g.random(len(density)) < density)[0]
        yx = self.L.yx
        r = lambda a, b: g.uniform(a, b, len(k)).astype(np.float32)
        top, al, ac, who = _locks((yx[1][k] + g.random(len(k))).astype(np.float32), (yx[0][k] + g.random(len(k))).astype(np.float32), (length[k] * r(.65, 1.30)).astype(np.float32), (width[k] * r(.7, 1.35)).astype(np.float32),
                                  r(0, rough), (g.normal(size=len(k)) * sway).astype(np.float32), self.dx, self.dy, self.isl, self.jump)
        w = who[yx]
        return top[yx], al[yx].astype(float), ac[yx].astype(float), np.where(w >= 0, k[np.maximum(w, 0)] if len(k) else -1, -1), len(k)
