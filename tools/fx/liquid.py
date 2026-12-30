"""Small 3D particle liquid with cohesion (double density relaxation after Clavet et al. 2005, symmetric Jacobi form).
Made for splashes: a blob with a smooth random velocity field stretches into sheets, then threads, then drops."""
import numba as nb
import numpy as np

nb.set_num_threads(min(6, nb.config.NUMBA_DEFAULT_NUM_THREADS))


@nb.njit(cache=True)
def _cell(v, lo, h, n):
    c = int((v - lo) / h)
    return 0 if v < lo else (n - 1 if c >= n else c)


@nb.njit(cache=True)
def _sort(x, h, order, start, dims, lo):
    """Counting sort into a fixed grid. What leaves the box is filed under its border cells."""
    n = x.shape[0]
    cells = dims[0] * dims[1] * dims[2]
    start[:cells + 1] = 0
    key = np.empty(n, np.int64)
    for i in range(n):
        c = _cell(x[i, 0], lo[0], h, dims[0]) + dims[0] * (_cell(x[i, 1], lo[1], h, dims[1]) + dims[1] * _cell(x[i, 2], lo[2], h, dims[2]))
        key[i] = c
        start[c + 1] += 1
    for c in range(cells):
        start[c + 1] += start[c]
    fill = start[:cells].copy()
    for i in range(n):
        c = key[i]
        order[fill[c]] = i
        fill[c] += 1


@nb.njit(parallel=True, fastmath=True, cache=True)
def _density(x, h, start, dims, lo, rho, near):
    n = x.shape[0]
    for i in nb.prange(n):
        ci, cj, ck = _cell(x[i, 0], lo[0], h, dims[0]), _cell(x[i, 1], lo[1], h, dims[1]), _cell(x[i, 2], lo[2], h, dims[2])
        r1 = r2 = 0.0
        for k in range(max(ck - 1, 0), min(ck + 2, dims[2])):
            for j in range(max(cj - 1, 0), min(cj + 2, dims[1])):
                b = dims[0] * (j + dims[1] * k)
                for q in range(start[b + max(ci - 1, 0)], start[b + min(ci + 1, dims[0] - 1) + 1]):
                    dx, dy, dz = x[q, 0] - x[i, 0], x[q, 1] - x[i, 1], x[q, 2] - x[i, 2]
                    d2 = dx * dx + dy * dy + dz * dz
                    if d2 < h * h and q != i:
                        w = 1.0 - np.sqrt(d2) / h
                        r1 += w * w
                        r2 += w * w * w
        rho[i] = r1
        near[i] = r2


@nb.njit(parallel=True, fastmath=True, cache=True)
def _relax(x, v, h, start, dims, lo, rho, near, dt, stiff, rest, stiffn, visc, out, dv):
    n = x.shape[0]
    for i in nb.prange(n):
        ci, cj, ck = _cell(x[i, 0], lo[0], h, dims[0]), _cell(x[i, 1], lo[1], h, dims[1]), _cell(x[i, 2], lo[2], h, dims[2])
        ax = ay = az = 0.0
        ux = uy = uz = 0.0
        pi, qi = stiff * (rho[i] - rest), stiffn * near[i]
        for k in range(max(ck - 1, 0), min(ck + 2, dims[2])):
            for j in range(max(cj - 1, 0), min(cj + 2, dims[1])):
                b = dims[0] * (j + dims[1] * k)
                for q in range(start[b + max(ci - 1, 0)], start[b + min(ci + 1, dims[0] - 1) + 1]):
                    dx, dy, dz = x[q, 0] - x[i, 0], x[q, 1] - x[i, 1], x[q, 2] - x[i, 2]
                    d2 = dx * dx + dy * dy + dz * dz
                    if d2 < h * h and q != i:
                        d = np.sqrt(d2) + 1e-9
                        w = 1.0 - d / h
                        f = 0.5 * (pi + stiff * (rho[q] - rest)) * w + 0.5 * (qi + stiffn * near[q]) * w * w
                        f = f * h / d
                        ax -= f * dx
                        ay -= f * dy
                        az -= f * dz
                        ux += w * (v[q, 0] - v[i, 0])
                        uy += w * (v[q, 1] - v[i, 1])
                        uz += w * (v[q, 2] - v[i, 2])
        # never move further than a fraction of the interaction radius in one go
        m = np.sqrt(ax * ax + ay * ay + az * az)
        s = 1.0 if m < 0.25 * h else 0.25 * h / m
        out[i, 0], out[i, 1], out[i, 2] = x[i, 0] + s * ax, x[i, 1] + s * ay, x[i, 2] + s * az
        dv[i, 0], dv[i, 1], dv[i, 2] = visc * ux, visc * uy, visc * uz


class Liquid:
    def __init__(self, x, v, spacing, reach=2.3, box=0.52):
        """box: half size of the neighbour grid, or its two corners ((x, y, z), (x, y, z))."""
        lo, hi = (np.full(3, -box), np.full(3, box)) if np.isscalar(box) else (np.array(box[0], float), np.array(box[1], float))
        self.x, self.v = x.astype(np.float64).copy(), v.astype(np.float64).copy()
        self.h = spacing * reach
        n = len(x)
        self.id = np.arange(n)
        self.rho, self.near = np.empty(n), np.empty(n)
        self.order = np.empty(n, np.int64)
        self.out, self.dv = np.empty_like(self.x), np.empty_like(self.x)
        self.dims, self.lo = ((hi - lo) / self.h).astype(np.int64) + 1, lo
        self.start = np.zeros(int(np.prod(self.dims)) + 1, np.int64)
        self._index()
        _density(self.x, self.h, self.start, self.dims, self.lo, self.rho, self.near)
        self.rest = float(np.percentile(self.rho, 60))                 # as packed at the start

    def _index(self):
        _sort(self.x, self.h, self.order, self.start, self.dims, self.lo)
        o = self.order
        self.x, self.v, self.id = self.x[o], self.v[o], self.id[o]

    def step(self, dt, stiff=0.02, near=0.05, visc=0.02, drag=0.0, accel=(0, 0, 0), rounds=1):
        self.v += np.asarray(accel) * dt
        self.v *= np.exp(-drag * dt)
        old = self.x.copy()
        self.x += self.v * dt
        for r in range(rounds):
            o_old = old
            _sort(self.x, self.h, self.order, self.start, self.dims, self.lo)
            o = self.order
            self.x, self.v, self.id, old = self.x[o], self.v[o], self.id[o], o_old[o]
            _density(self.x, self.h, self.start, self.dims, self.lo, self.rho, self.near)
            _relax(self.x, self.v, self.h, self.start, self.dims, self.lo, self.rho, self.near, dt, stiff, self.rest, near, visc, self.out, self.dv)
            self.x, self.out = self.out, self.x
        self.v = (self.x - old) / dt + self.dv
