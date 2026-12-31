"""Cuts a triangle mesh into few, compact, nearly flat charts for unwrapping (planar proxies grown and refitted,
then tidied). Works on lib.part.Part with triangles only."""
import heapq

from .common import np, norm


class Mesh:
    def __init__(self, p, groups=None):
        self.t = p.lv.reshape(-1, 3)
        a, b, c = (p.co[self.t[:, k]] for k in range(3))
        n = np.cross(b - a, c - a)
        l = np.linalg.norm(n, axis=1)
        self.n, self.a, self.c = n / np.maximum(l, 1e-14)[:, None], .5 * l, (a + b + c) / 3
        E = np.concatenate([self.t[:, [0, 1]], self.t[:, [1, 2]], self.t[:, [2, 0]]])
        f = np.tile(np.arange(len(self.t)), 3)
        L = np.linalg.norm(p.co[E[:, 0]] - p.co[E[:, 1]], axis=1)
        key = np.sort(E, 1) @ np.array([len(p.co), 1])
        o = np.argsort(key, kind="stable")
        self.nb = [[] for _ in self.t]
        same = np.nonzero(key[o][1:] == key[o][:-1])[0]
        for i in same:
            x, y = int(f[o[i]]), int(f[o[i + 1]])
            if groups is not None and groups[x] != groups[y]:
                continue
            self.nb[x].append((y, L[o[i]]))
            self.nb[y].append((x, L[o[i]]))

    def components(self, faces):
        left, out = set(faces), []
        while left:
            s = [left.pop()]
            c = list(s)
            while s:
                for g, _ in self.nb[s.pop()]:
                    if g in left:
                        left.discard(g)
                        s.append(g)
                        c.append(g)
            out.append(np.array(c))
        return out


def grow(M, faces, seeds, axes, size, w=.18):
    """Assigns faces to the seeds, cheapest first."""
    inn = set(faces.tolist())
    lab = {}
    h = []
    k = 0
    for i, s in enumerate(seeds):
        heapq.heappush(h, (-1.0, k, int(s), i))
        k += 1
    while h:
        _, _, f, i = heapq.heappop(h)
        if f in lab:
            continue
        lab[f] = i
        for g, _ in M.nb[f]:
            if g in inn and g not in lab:
                d = M.c[g] - M.c[seeds[i]]
                heapq.heappush(h, (1 - M.n[g] @ axes[i] + w * (d @ d) / size ** 2, k, g, i))
                k += 1
    return np.array([lab[f] for f in faces])


def segment(M, faces, limit, kmax=24):
    """Labels 0..k-1 for one connected set of faces; no face more than `limit` degrees off its chart (for nearly all area)."""
    cl = np.cos(np.radians(limit))
    size = np.sqrt(M.a[faces].sum()) + 1e-9
    n, a, c = M.n[faces], M.a[faces], M.c[faces]
    ax = norm((n * a[:, None]).sum(0))
    seeds = [int(faces[np.argmax(n @ ax)])]
    axes = [ax]
    lab = np.zeros(len(faces), int)
    for _ in range(kmax):
        for it in range(4):
            lab = grow(M, faces, seeds, axes, size)
            live = np.unique(lab)
            if len(live) < len(seeds):  # two seeds on one face
                seeds, axes = [seeds[i] for i in live], [axes[i] for i in live]
                lab = np.searchsorted(live, lab)
            new = []
            for i in range(len(seeds)):
                m = lab == i
                x = norm((n[m] * a[m][:, None]).sum(0))
                axes[i] = x if np.linalg.norm(x) > .5 else axes[i]
                cen = (c[m] * a[m][:, None]).sum(0) / max(a[m].sum(), 1e-12)
                s = (1 - n[m] @ axes[i]) + .5 * np.sum((c[m] - cen) ** 2, 1) / size ** 2
                new.append(int(faces[m][np.argmin(s)]))
            if new == seeds:
                break
            seeds = new
        e = np.sum(n * np.array(axes)[lab], 1)
        bad = e < cl
        if a[bad].sum() < .012 * a.sum() or len(seeds) >= kmax:
            break
        # a new chart where a lot of area is badly served
        w = np.where(bad, a * (cl - e), 0)
        i = np.argmax(np.bincount(lab, w, len(seeds)))
        m = np.nonzero((lab == i) & bad)[0]
        for s in m[np.argsort(-(cl - e[m]) * np.sqrt(a[m]))]:
            if int(faces[s]) not in seeds:
                seeds.append(int(faces[s]))
                axes.append(n[s])
                break
        else:
            break
    return lab


def tidy(M, faces, lab, limit, small=.0007):
    """Straightens borders, dissolves crumbs, joins neighbours that fit together."""
    pos = {int(f): i for i, f in enumerate(faces)}
    n, a = M.n[faces], M.a[faces]
    nb = [[(pos[g], l) for g, l in M.nb[f] if g in pos] for f in faces]
    lim = np.cos(np.radians(min(limit + 12, 88)))
    axis = lambda k: norm((n[lab == k] * a[lab == k][:, None]).sum(0))
    for _ in range(6):
        ax = {k: axis(k) for k in np.unique(lab)}
        ch = 0
        for i in range(len(lab)):
            per = {}
            for j, l in nb[i]:
                per[lab[j]] = per.get(lab[j], 0) + l
            if not per:
                continue
            k = max(per, key=per.get)
            if k != lab[i] and per[k] > 1.15 * per.get(lab[i], 0) and n[i] @ ax[k] > lim:
                lab[i] = k
                ch += 1
        if not ch:
            break
    # charts must hang together
    nxt = 0
    out = np.zeros_like(lab)
    for k in np.unique(lab):
        for c in M.components(faces[lab == k]):
            out[[pos[int(f)] for f in c]] = nxt
            nxt += 1
    lab = out

    def borders():
        B = {}
        for i in range(len(lab)):
            for j, l in nb[i]:
                if lab[i] != lab[j]:
                    B.setdefault(lab[i], {}).setdefault(lab[j], 0)
                    B[lab[i]][lab[j]] += l
        return B
    while True:  # crumbs go to the neighbour they touch most
        B = borders()
        ar = np.bincount(lab, a, nxt)
        ks = [k for k in np.unique(lab) if k in B and ar[k] < small]
        if not ks:
            break
        k = min(ks, key=lambda x: ar[x])
        ax = axis(k)
        o = max(B[k], key=lambda x: B[k][x] * (1.2 + axis(x) @ ax))
        lab[lab == k] = o
    while True:  # neighbours that are flat enough together
        B = borders()
        best = (0, None)
        for k in B:
            for o, l in B[k].items():
                if o < k:
                    continue
                m = (lab == k) | (lab == o)
                x = norm((n[m] * a[m][:, None]).sum(0))
                e = n[m] @ x
                if a[m][e < np.cos(np.radians(limit))].sum() < .012 * a[m].sum():
                    s = l / np.sqrt(min(a[lab == k].sum(), a[lab == o].sum()))
                    if s > best[0]:
                        best = (s, (k, o))
        if best[1] is None:
            break
        lab[lab == best[1][1]] = best[1][0]
    return np.unique(lab, return_inverse=True)[1]


def charts(p, limit=68, small=.0007, kmax=24, groups=None):
    """Chart id per triangle. groups: a label per triangle; no chart reaches over the border of a group."""
    M = Mesh(p, groups)
    out = np.zeros(len(M.t), int)
    k = 0
    for f in M.components(range(len(M.t))):
        lab = segment(M, f, limit, kmax)
        lab = tidy(M, f, lab, limit, min(small, .10 * M.a[f].sum()))
        out[f] = lab + k
        k += lab.max() + 1
    return out


def crumbs(p, chart, small=.0020):
    """Pieces of a given division that hang together; those smaller than `small` go to the neighbour they touch most."""
    M = Mesh(p)
    lab, k = np.zeros(len(M.t), int), 0
    for c in np.unique(chart):
        for f in M.components(np.nonzero(chart == c)[0].tolist()):
            lab[f] = k
            k += 1
    area = np.bincount(lab, M.a, k)
    B = [dict() for _ in range(k)]
    for i in range(len(lab)):
        for j, l in M.nb[i]:
            if lab[i] != lab[j]:
                B[lab[i]][lab[j]] = B[lab[i]].get(lab[j], 0) + l
    to = np.arange(k)

    def root(x):
        while to[x] != x:
            x = to[x]
        return x
    for c in np.argsort(area):
        c = root(c)
        while area[c] < small:
            n = {}
            for o, l in B[c].items():
                o = root(o)
                if o != c:
                    n[o] = n.get(o, 0) + l
            if not n:
                break
            o = max(n, key=n.get)
            to[c] = o
            area[o] += area[c]
            for x, l in B[c].items():
                B[o][x] = B[o].get(x, 0) + l
            c = o
    return np.unique([root(x) for x in lab], return_inverse=True)[1]


def split(p, chart, bad, limit):
    """Divides the listed charts once more."""
    M = Mesh(p)
    k = chart.max() + 1
    for b in bad:
        f = np.nonzero(chart == b)[0]
        if len(f) < 2:
            continue
        loose = M.components(f)
        if len(loose) > 1:  # came to hang together only through a corner
            lab = np.zeros(len(M.c), int)
            for i, c in enumerate(loose):
                lab[c] = i
            lab = lab[f]
        else:
            lab = segment(M, f, limit, 8)
        if lab.max() == 0:  # cut across the longer side
            c = M.c[f] - M.c[f].mean(0)
            x = np.linalg.svd(c, full_matrices=False)[2][0]
            lab = (c @ x > np.median(c @ x)).astype(int)
        for i in range(1, lab.max() + 1):
            chart[f[lab == i]] = k
            k += 1
    return chart
