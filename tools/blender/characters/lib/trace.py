"""Rays against a heap of triangles: a finished person is looked at from outside, texel by texel of a simpler body."""
import numba as nb
import numpy as np


@nb.njit(cache=True)
def _build(lo, hi, cen, leaf):
    n = len(cen)
    order = np.arange(n)
    cap = 2 * n + 1
    bmin, bmax = np.empty((cap, 3)), np.empty((cap, 3))
    left, count = np.zeros(cap, np.int64), np.zeros(cap, np.int64)  # leaf: left = first triangle; inner: left = first child, count 0
    stack = np.empty((128, 3), np.int64)
    sp, used = 1, 1
    stack[0] = (0, 0, n)
    while sp:
        sp -= 1
        k, a, b = stack[sp]
        l, h = np.full(3, 1e18), np.full(3, -1e18)
        cl, ch = np.full(3, 1e18), np.full(3, -1e18)
        for i in range(a, b):
            t = order[i]
            for x in range(3):
                l[x] = min(l[x], lo[t, x])
                h[x] = max(h[x], hi[t, x])
                cl[x] = min(cl[x], cen[t, x])
                ch[x] = max(ch[x], cen[t, x])
        bmin[k], bmax[k] = l, h
        ax = 0
        for x in range(1, 3):
            if ch[x] - cl[x] > ch[ax] - cl[ax]:
                ax = x
        if b - a <= leaf or ch[ax] - cl[ax] < 1e-12:
            left[k], count[k] = a, b - a
            continue
        o = np.argsort(cen[order[a:b], ax])
        order[a:b] = order[a:b][o]
        m = (a + b) // 2
        left[k] = used
        stack[sp] = (used, a, m)
        stack[sp + 1] = (used + 1, m, b)
        sp += 2
        used += 2
    return order, bmin[:used], bmax[:used], left[:used], count[:used]


@nb.njit(cache=True, parallel=True)
def _run(O, D, T, order, bmin, bmax, left, count, A, E1, E2, FN, uv, mat, both, alpha, amat, skip, group, rgroup, oi, ob, ot):
    H, W = alpha.shape
    for r in nb.prange(len(O)):
        o, d = O[r], D[r]
        inv = np.empty(3)
        for x in range(3):
            inv[x] = 1.0 / d[x] if abs(d[x]) > 1e-12 else 1e12
        best = T[r]
        st = np.empty(96, np.int64)
        st[0], sp = 0, 1
        bi, bu, bv = -1, 0.0, 0.0
        while sp:
            sp -= 1
            k = st[sp]
            a, b = 0.0, best
            for x in range(3):
                t0, t1 = (bmin[k, x] - o[x]) * inv[x], (bmax[k, x] - o[x]) * inv[x]
                if t0 > t1:
                    t0, t1 = t1, t0
                a, b = max(a, t0), min(b, t1)
            if a > b + 1e-9:
                continue
            if count[k] == 0:
                st[sp], st[sp + 1] = left[k], left[k] + 1
                sp += 2
                continue
            for i in range(left[k], left[k] + count[k]):
                t = order[i]
                if skip[t] or (group[t] >= 0 and rgroup[r] >= 0 and group[t] != rgroup[r]):
                    continue
                dn = d[0] * FN[t, 0] + d[1] * FN[t, 1] + d[2] * FN[t, 2]
                if dn > -0.05 and not both[mat[t]]:
                    continue
                e1, e2 = E1[t], E2[t]
                p = np.array((d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]))
                det = e1[0] * p[0] + e1[1] * p[1] + e1[2] * p[2]
                if abs(det) < 1e-16:
                    continue
                s0, s1, s2 = o[0] - A[t, 0], o[1] - A[t, 1], o[2] - A[t, 2]
                u = (s0 * p[0] + s1 * p[1] + s2 * p[2]) / det
                if u < -1e-5 or u > 1 + 1e-5:
                    continue
                q0, q1, q2 = s1 * e1[2] - s2 * e1[1], s2 * e1[0] - s0 * e1[2], s0 * e1[1] - s1 * e1[0]
                v = (d[0] * q0 + d[1] * q1 + d[2] * q2) / det
                if v < -1e-5 or u + v > 1 + 1e-5:
                    continue
                w = (e2[0] * q0 + e2[1] * q1 + e2[2] * q2) / det
                if w < 0 or w >= best:
                    continue
                if mat[t] == amat:
                    x = (uv[t, 0, 0] * (1 - u - v) + uv[t, 1, 0] * u + uv[t, 2, 0] * v) % 1.0
                    y = (uv[t, 0, 1] * (1 - u - v) + uv[t, 1, 1] * u + uv[t, 2, 1] * v) % 1.0
                    if alpha[min(int((1 - y) * H), H - 1), min(int(x * W), W - 1)] < 0.4:
                        continue
                best, bi, bu, bv = w, t, u, v
        oi[r], ot[r] = bi, best
        ob[r, 0], ob[r, 1], ob[r, 2] = 1 - bu - bv, bu, bv


class Scene:
    """co, tri: triangles in metres; uv (t,3,2); mat: material per triangle; both: which materials count from behind too;
    alpha: picture that punches holes into material `amat`; group: triangles that only rays of the same group (or of none) see."""

    def __init__(self, co, tri, uv, mat, both, alpha=None, amat=-1, skip=None, group=None):
        self.A = co[tri[:, 0]].astype(float)
        self.E1, self.E2 = co[tri[:, 1]] - self.A, co[tri[:, 2]] - self.A
        fn = np.cross(self.E1, self.E2)
        self.FN = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-18)
        P = co[tri]
        self.bvh = _build(P.min(1).astype(float), P.max(1).astype(float), P.mean(1).astype(float), 4)
        self.uv, self.mat, self.both = uv.astype(float), np.asarray(mat, np.int64), np.asarray(both, bool)
        self.alpha = np.ones((1, 1), np.float32) if alpha is None else np.ascontiguousarray(alpha, np.float32)
        self.amat = amat
        self.skip = np.zeros(len(tri), bool) if skip is None else np.asarray(skip, bool)
        self.group = np.full(len(tri), -1, np.int64) if group is None else np.asarray(group, np.int64)

    def shoot(self, O, D, far, group=None):
        """First hit of every ray: triangle (-1: none), barycentrics, distance."""
        n = len(O)
        oi, ob, ot = np.empty(n, np.int64), np.empty((n, 3)), np.empty(n)
        far = np.broadcast_to(np.asarray(far, float), (n,)).copy()
        g = np.full(n, -1, np.int64) if group is None else np.asarray(group, np.int64)
        _run(np.ascontiguousarray(O, float), np.ascontiguousarray(D, float), far, *self.bvh, self.A, self.E1, self.E2, self.FN, self.uv, self.mat, self.both, self.alpha, self.amat, self.skip, self.group, g, oi, ob, ot)
        return oi, ob, ot
