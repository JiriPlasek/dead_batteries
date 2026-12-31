"""Mesh reduction by quadric errors with a weight per vertex: a deviation of 1 mm where the weight is 3 counts like 3 mm.
Keeps the shape of small things (teeth, claws, the rim of a scale) far better than Blender's collapse with a vertex group.
In Blender: lowpoly.reduce(). 800,000 faces take about ten seconds."""
import heapq

import numba as nb
import numpy as np


@nb.njit(cache=True)
def _best(q, pa, pb, out):
    """Point of least error of a quadric (10 numbers: a11 a12 a13 a22 a23 a33 b1 b2 b3 c), its error."""
    a, b, c, d, e, f, x, y, z, k = q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8], q[9]
    c11, c12, c13 = d * f - e * e, c * e - b * f, b * e - c * d
    det = a * c11 + b * c12 + c * c13
    tr = (a + d + f) / 3.0
    ok = det > 1e-7 * tr * tr * tr
    if ok:
        c22, c23, c33 = a * f - c * c, b * c - a * e, a * d - b * b
        out[0] = -(c11 * x + c12 * y + c13 * z) / det
        out[1] = -(c12 * x + c22 * y + c23 * z) / det
        out[2] = -(c13 * x + c23 * y + c33 * z) / det
        L = 0.0
        m = 0.0
        for i in range(3):
            L += (pa[i] - pb[i]) ** 2
            m += (out[i] - 0.5 * (pa[i] + pb[i])) ** 2
        ok = m < 2.0 * L
    if ok:
        return max(_err(q, out[0], out[1], out[2]), 0.0)
    best = 1e30
    bt = 0.0
    for i in range(9):
        t = i / 8.0
        v = _err(q, pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t, pa[2] + (pb[2] - pa[2]) * t)
        if v < best:
            best, bt = v, t
    for i in range(3):
        out[i] = pa[i] + (pb[i] - pa[i]) * bt
    return max(best, 0.0)


@nb.njit(cache=True)
def _err(q, x, y, z):
    return q[0] * x * x + q[3] * y * y + q[5] * z * z + 2 * (q[1] * x * y + q[2] * x * z + q[4] * y * z) + 2 * (q[6] * x + q[7] * y + q[8] * z) + q[9]


@nb.njit(cache=True)
def _shape(p, t, a, b, new, nxt, head, dead, cosmin, qmin):
    """Would the faces round a (or b) stay the right way up and not become slivers? Returns a factor for the cost, -1: forbidden."""
    worst = 1.0
    for v, o in ((a, b), (b, a)):
        c = head[v]
        while c >= 0:
            f = c // 3
            if not dead[f]:
                i, j = t[f, (c + 1) % 3], t[f, (c + 2) % 3]
                if i != o and j != o:
                    ux, uy, uz = p[i, 0] - p[v, 0], p[i, 1] - p[v, 1], p[i, 2] - p[v, 2]
                    wx, wy, wz = p[j, 0] - p[v, 0], p[j, 1] - p[v, 1], p[j, 2] - p[v, 2]
                    ax, ay, az = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                    ux, uy, uz = p[i, 0] - new[0], p[i, 1] - new[1], p[i, 2] - new[2]
                    wx, wy, wz = p[j, 0] - new[0], p[j, 1] - new[1], p[j, 2] - new[2]
                    bx, by, bz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                    la, lb = np.sqrt(ax * ax + ay * ay + az * az), np.sqrt(bx * bx + by * by + bz * bz)
                    if lb < 1e-14:
                        return -1.0
                    if la > 1e-14 and (ax * bx + ay * by + az * bz) < cosmin * la * lb:
                        return -1.0
                    ex, ey, ez = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]
                    s = ux * ux + uy * uy + uz * uz + wx * wx + wy * wy + wz * wz + ex * ex + ey * ey + ez * ez
                    k = 3.4641 * lb / s
                    if k < qmin:
                        worst = max(worst, qmin / max(k, 1e-3))
            c = nxt[c]
    return worst


@nb.njit(cache=True)
def _links(t, a, b, nxt, head, dead, mark, stamp, rim):
    """Can the edge go without tying the surface into a knot? Counts common neighbours and common faces."""
    c = head[a]
    na = 0
    while c >= 0:
        f = c // 3
        if not dead[f]:
            for k in (1, 2):
                v = t[f, (c + k) % 3]
                if mark[v] != stamp:
                    mark[v] = stamp
                    na += 1
        c = nxt[c]
    c = head[b]
    both = shared = nb_ = 0
    while c >= 0:
        f = c // 3
        if not dead[f]:
            i, j = t[f, (c + 1) % 3], t[f, (c + 2) % 3]
            if i == a or j == a:
                shared += 1
            for v in (i, j):
                if mark[v] == stamp:
                    mark[v] = -stamp
                    both += 1
                    nb_ += 1
                elif mark[v] != -stamp and mark[v] != stamp + 1000000000:
                    mark[v] = stamp + 1000000000
                    nb_ += 1
        c = nxt[c]
    if shared == 0 or shared > 2 or both != shared:
        return False
    if shared == 2 and rim[a] and rim[b]:
        return False
    return na + nb_ - 4 <= 13


@nb.njit(cache=True)
def collapse(p, t, Q, att, target, rim, cosmin, qmin, stop):
    n, m = len(p), len(t)
    head, tail, nxt = np.full(n, -1), np.full(n, -1), np.full(3 * m, -1)
    for f in range(m):
        for k in range(3):
            c, v = 3 * f + k, t[f, k]
            if head[v] < 0:
                head[v] = c
            else:
                nxt[tail[v]] = c
            tail[v] = c
    dead = np.zeros(m, nb.boolean)
    ver = np.zeros(n, np.int64)
    mark = np.zeros(n, np.int64)
    q, new = np.empty(10), np.empty(3)
    heap = [(0.0, 0, 0, 0, 0)]
    heap.pop()
    for f in range(m):
        for k in range(3):
            a, b = t[f, k], t[f, (k + 1) % 3]
            if a < b or rim[a]:
                for i in range(10):
                    q[i] = Q[a, i] + Q[b, i]
                e = _best(q, p[a], p[b], new)
                s = _shape(p, t, a, b, new, nxt, head, dead, cosmin, qmin)
                if s > 0:
                    heap.append((e * s, a, b, 0, 0))
    heapq.heapify(heap)
    alive = m
    stamp = 0
    last = 0.0
    while alive > target and len(heap):
        e, a, b, va, vb = heapq.heappop(heap)
        if ver[a] != va or ver[b] != vb:
            continue
        if e > stop:
            break
        stamp += 1
        if not _links(t, a, b, nxt, head, dead, mark, stamp, rim):
            continue
        for i in range(10):
            q[i] = Q[a, i] + Q[b, i]
        e2 = _best(q, p[a], p[b], new)
        s = _shape(p, t, a, b, new, nxt, head, dead, cosmin, qmin)
        if s < 0:
            continue
        if e2 * s > e * 1.05 + 1e-18:  # neighbours have moved since: come back when it is its turn
            heapq.heappush(heap, (e2 * s, a, b, va, vb))
            continue
        last = e
        d = 0.0
        r = 0.0
        for i in range(3):
            d += (p[b, i] - p[a, i]) ** 2
            r += (p[b, i] - p[a, i]) * (new[i] - p[a, i])
        r = min(max(r / max(d, 1e-20), 0.0), 1.0)
        for i in range(3):
            p[a, i] = new[i]
        for i in range(10):
            Q[a, i] = q[i]
        for i in range(att.shape[1]):
            att[a, i] = att[a, i] * (1 - r) + att[b, i] * r
        rim[a] = rim[a] or rim[b]
        ver[a] += 1
        ver[b] = -1
        c = head[b]
        while c >= 0:
            f = c // 3
            if not dead[f]:
                if t[f, 0] == a or t[f, 1] == a or t[f, 2] == a:
                    dead[f] = True
                    alive -= 1
                else:
                    t[f, c % 3] = a
            c = nxt[c]
        nxt[tail[a]] = head[b]
        tail[a] = tail[b]
        # drop dead corners, then offer the new edges
        c = head[a]
        prev = -1
        stamp += 1
        while c >= 0:
            f = c // 3
            if dead[f]:
                if prev < 0:
                    head[a] = nxt[c]
                else:
                    nxt[prev] = nxt[c]
                if tail[a] == c:
                    tail[a] = prev
                c = nxt[c]
                continue
            prev = c
            c = nxt[c]
        if head[a] < 0:
            continue
        c = head[a]
        while c >= 0:
            f = c // 3
            for k in (1, 2):
                v = t[f, (c + k) % 3]
                if mark[v] == stamp:
                    continue
                mark[v] = stamp
                for i in range(10):
                    q[i] = Q[a, i] + Q[v, i]
                e2 = _best(q, p[a], p[v], new)
                s = _shape(p, t, a, v, new, nxt, head, dead, cosmin, qmin)
                if s > 0:
                    heapq.heappush(heap, (e2 * s, a, v, ver[a], ver[v]))
            c = nxt[c]
    return dead, last


def quadrics(p, t, w, reg, rim_weight):
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    n = np.cross(b - a, c - a)
    A = np.linalg.norm(n, axis=1)
    n = n / np.maximum(A, 1e-20)[:, None]
    A = A / 2 * (w[t].mean(1) ** 2) / 3
    d = -np.sum(n * a, 1)

    def planes(n, d, k):
        return np.stack([n[:, 0] ** 2, n[:, 0] * n[:, 1], n[:, 0] * n[:, 2], n[:, 1] ** 2, n[:, 1] * n[:, 2], n[:, 2] ** 2, n[:, 0] * d, n[:, 1] * d, n[:, 2] * d, d * d], 1) * k[:, None]
    Q = np.zeros((len(p), 10))
    K = planes(n, d, A)
    for i in range(3):
        np.add.at(Q, t[:, i], K)
    va = np.zeros(len(p))
    for i in range(3):
        np.add.at(va, t[:, i], A)
    va *= reg
    Q[:, 0] += va; Q[:, 3] += va; Q[:, 5] += va
    Q[:, 6:9] -= va[:, None] * p
    Q[:, 9] += va * np.sum(p * p, 1)
    E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    fn = np.concatenate([n, n, n])
    key = np.sort(E, 1) @ np.array([len(p), 1])
    _, first, cnt = np.unique(key, return_index=True, return_counts=True)
    rim = np.zeros(len(p), bool)
    o = first[cnt == 1]
    if len(o):
        e = E[o]
        rim[e] = True
        dv = p[e[:, 1]] - p[e[:, 0]]
        L = np.linalg.norm(dv, axis=1)
        nn = np.cross(dv / np.maximum(L, 1e-12)[:, None], fn[o])
        K = planes(nn, -np.sum(nn * p[e[:, 0]], 1), L * L * rim_weight * w[e].mean(1) ** 2)
        for i in range(2):
            np.add.at(Q, e[:, i], K)
    return Q, rim


def reduce(co, tri, target, w=None, att=None, reg=0.004, angle=78, shape=0.16, rim_weight=1.0, stop=1e30):
    """Returns co, tri, att of the reduced mesh and the last error. w: weight per vertex; att: values that move along (n, k)."""
    p = np.array(co, np.float64)
    t = np.array(tri, np.int64)
    w = np.ones(len(p)) if w is None else np.asarray(w, float)
    att = np.zeros((len(p), 1), np.float32) if att is None else np.array(att, np.float32)
    c0 = p.mean(0)
    p -= c0
    Q, rim = quadrics(p, t, w, reg, rim_weight)
    dead, last = collapse(p, t, Q, att, int(target), rim, float(np.cos(np.radians(angle))), shape, stop)
    t = t[~dead]
    use = np.unique(t)
    new = np.full(len(p), -1)
    new[use] = np.arange(len(use))
    return p[use] + c0, new[t], att[use], last

