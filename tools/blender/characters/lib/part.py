"""One mesh as plain numpy arrays."""
from .common import np, norm


class Part:
    """One mesh: co (n,3), polygons as loop arrays, uv per loop, W (n, bones) weights."""

    def __init__(self, name, co, lt, lv, uv, W, mat=None, hide=None, extra=None):
        self.name, self.co, self.lt, self.lv = name, np.asarray(co, float), np.asarray(lt, int), np.asarray(lv, int)
        self.uv = np.asarray(uv, float) if uv is not None else np.zeros((len(self.lv), 2))
        self.W = np.asarray(W, float)
        self.mat = dict(mat or {})
        self.hide = np.zeros(len(self.co), bool) if hide is None else np.asarray(hide, bool)
        self.extra = dict(extra or {})  # named per-vertex float arrays

    def copy(self):
        return Part(self.name, self.co.copy(), self.lt.copy(), self.lv.copy(), self.uv.copy(), self.W.copy(), self.mat,
                    self.hide.copy(), {k: v.copy() for k, v in self.extra.items()})

    @property
    def ls(self):
        return np.concatenate([[0], np.cumsum(self.lt)[:-1]]).astype(int)

    def tris(self):
        """(t,3) loop indices, fan triangulated."""
        out = []
        ls = self.ls
        for n in np.unique(self.lt):
            f = np.nonzero(self.lt == n)[0]
            s = ls[f]
            for k in range(1, n - 1):
                out.append(np.stack([s, s + k, s + k + 1], -1))
        return np.concatenate(out) if out else np.zeros((0, 3), int)

    def ntris(self):
        return int((self.lt - 2).sum())

    def keep_faces(self, mask):
        """New part with only the faces in mask; unused vertices are dropped."""
        mask = np.asarray(mask, bool)
        loopmask = np.repeat(mask, self.lt)
        lv = self.lv[loopmask]
        used, inv = np.unique(lv, return_inverse=True)
        return Part(self.name, self.co[used], self.lt[mask], inv, self.uv[loopmask], self.W[used], self.mat, self.hide[used],
                    {k: v[used] for k, v in self.extra.items()})

    def without_hidden(self):
        fh = np.logical_or.reduceat(self.hide[self.lv], self.ls)
        return self.keep_faces(~fh)

    def vnormals(self):
        t = self.lv[self.tris()]
        a, b, c = self.co[t[:, 0]], self.co[t[:, 1]], self.co[t[:, 2]]
        fn = np.cross(b - a, c - a)
        n = np.zeros_like(self.co)
        for k in range(3):
            np.add.at(n, t[:, k], fn)
        return norm(n)

    def fcenters(self):
        return np.add.reduceat(self.co[self.lv], self.ls, axis=0) / self.lt[:, None]
