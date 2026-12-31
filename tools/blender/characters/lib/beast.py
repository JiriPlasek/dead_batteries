"""Creatures that are not built like people. A skeleton of any shape whose bones are turned like the world at rest, so every
rotation reads the same: +X nose up, +Y leans to its right, +Z turns to its left. Weights grown over a sculpt, clips with leg IK
and gaits, export, and frames for the quick viewer. Pure numpy; X = its right, Y = front, Z = up."""
import json

from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

from .common import OUT_CROWD, mat_from_q, norm, np, q_continuous, q_exp, q_from_mat, q_inv, q_log, q_mul, q_rot, q_slerp, smoothstep, to_gltf

FPS = 30
D = np.radians


def rv(deg):
    return q_exp(np.radians(np.asarray(deg, float)))


def both(bones):
    """Bones of the right side -> right and left. Names begin with Right."""
    out = []
    for n, p, a, b, r in bones:
        out.append((n, p, a, b, r))
        m = np.array([-1.0, 1, 1])
        out.append((n.replace("Right", "Left"), p.replace("Right", "Left"), np.asarray(a, float) * m, np.asarray(b, float) * m, r))
    return out


class Rig:
    """bones: [(name, parent or None, head, tail, thickness)], parents first."""

    def __init__(self, bones):
        self.names = [b[0] for b in bones]
        self.i = {n: k for k, n in enumerate(self.names)}
        self.par = np.array([self.i[b[1]] if b[1] else -1 for b in bones])
        self.J, self.T = np.array([b[2] for b in bones], float), np.array([b[3] for b in bones], float)
        self.rad = np.array([b[4] for b in bones], float)
        assert len(self.names) == len(set(self.names)) and all(p < k for k, p in enumerate(self.par))

    def __len__(self):
        return len(self.names)

    def j(self, n):
        return self.J[self.i[n]].copy()

    def t(self, n):
        return self.T[self.i[n]].copy()

    def pick(self, *names):
        """Indices; a name may end in *."""
        return [k for k, n in enumerate(self.names) if any(n == q or (q.endswith("*") and n.startswith(q[:-1])) for q in names)]


# ---------------------------------------------------------------- weights
def neighbours(p):
    """Averaging matrix over the edges of a part, and the median edge."""
    from scipy.sparse import coo_matrix, diags
    nxt = np.arange(len(p.lv)) + 1
    nxt[p.ls + p.lt - 1] = p.ls
    a, b = p.lv, p.lv[nxt]
    A = coo_matrix((np.ones(2 * len(a), np.float32), (np.r_[a, b], np.r_[b, a])), shape=(len(p.co),) * 2).tocsr()
    A.data[:] = 1
    A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)).astype(np.float32) @ A
    return A, np.median(np.linalg.norm(p.co[a] - p.co[b], axis=1))


def grow(p, rig, spread=0.03, only=None, split=None, small=None, stiff=None):
    """Weights (n, bones): each vertex first belongs to the nearest bone (distance over thickness), then the borders melt along the
    surface over about `spread` metres. only: bones that may own anything. split(co, label) -> label corrects the first division.
    small: {bone or prefix*: factor of the spread there}. stiff: vertices that keep exactly one bone."""
    co = p.co
    use = range(len(rig)) if only is None else rig.pick(*only)
    d = np.full((len(co), len(rig)), 99.0)
    for k in use:
        a, e = rig.J[k], rig.T[k] - rig.J[k]
        s = np.clip((co - a) @ e / max(e @ e, 1e-12), 0, 1)
        d[:, k] = np.linalg.norm(co - a - s[:, None] * e, axis=1) / rig.rad[k]
    lab = d.argmin(1)
    if split is not None:
        lab = split(co, lab)
    A, step = neighbours(p)
    mob = np.ones(len(rig))
    for n, f in (small or {}).items():
        mob[rig.pick(n)] = f
    mob = mob[lab].astype(np.float32)
    for _ in range(3):
        mob = np.asarray(A @ mob)
    X = np.zeros((len(co), len(rig)), np.float32)
    X[np.arange(len(co)), lab] = 1
    X0 = X.copy()
    k = (mob * 0.9)[:, None]
    for _ in range(int(np.ceil((spread / step) ** 2 * 1.3))):
        X = X + k * (A @ X - X)
        if stiff is not None:
            X[stiff] = X0[stiff]
    X[X < 0.015] = 0
    p.W = X.astype(float) / X.sum(1, keepdims=True)
    return p


def hang_on(p, rig, bone):
    """A part that follows one bone."""
    p.W = np.zeros((len(p.co), len(rig)))
    p.W[:, rig.i[bone]] = 1
    return p


def like(p, src, rig, only=None, k=6, rigid=False):
    """Weights of the nearest points of the body."""
    from scipy.spatial import cKDTree
    d, i = cKDTree(src.co).query(p.co, k=k)
    w = 1 / np.maximum(d, 1e-5)
    W = np.einsum("nk,nkb->nb", w / w.sum(1, keepdims=True), src.W[i])
    if only is not None:
        m = np.zeros(len(rig), bool)
        m[rig.pick(*only)] = True
        W[:, ~m] = 0
    if rigid:
        W[:] = W.mean(0)
    p.W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    return p


# ---------------------------------------------------------------- clips
def track(n, *keys):
    """(n, k) values between keys (frame, value or vector), without overshoot; holds before the first and after the last."""
    f = np.array([k[0] for k in keys], float)
    v = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys])
    if len(f) == 1:
        return np.repeat(v, n, 0)
    return PchipInterpolator(f, v)(np.clip(np.arange(n, dtype=float), f[0], f[-1]))


def wave(n, cycles=1, phase=0.0, amp=1.0):
    """Sine over a loop of n frames (the last equals the first)."""
    return amp * np.sin(2 * np.pi * (cycles * np.arange(n) / (n - 1) + phase))


class Clip:
    def __init__(self, rig, n):
        self.rig = rig
        self.q = np.tile(np.array([0, 0, 0, 1.0]), (n, len(rig), 1))
        self.p = np.zeros((n, 3))
        self.s = {}  # {bone: (n,3)} size of bones that carry nothing else

    def __len__(self):
        return len(self.p)

    def copy(self):
        c = Clip(self.rig, len(self))
        c.q, c.p, c.s = self.q.copy(), self.p.copy(), {k: v.copy() for k, v in self.s.items()}
        return c

    def frames(self, idx):
        c = Clip(self.rig, 1)
        c.q, c.p, c.s = self.q[idx].copy(), self.p[idx].copy(), {k: v[idx].copy() for k, v in self.s.items()}
        return c

    def move(self, v):
        """Shifts the root by (3,) or (n,3) metres."""
        self.p = self.p + np.asarray(v, float)
        return self

    def turn(self, bone, deg):
        """Turns a bone (and what hangs on it) by degrees about x, y, z of its parent, on top of what is there."""
        i = self.rig.i[bone]
        self.q[:, i] = q_mul(np.broadcast_to(rv(deg), (len(self), 4)), self.q[:, i])
        return self

    def size(self, bone, s):
        s = np.asarray(s, float)
        self.s[bone] = np.broadcast_to(s[:, None] if s.ndim == 1 and len(s) == len(self) else s, (len(self), 3)).copy()
        return self

    def world(self):
        r, n = self.rig, len(self)
        Q, P = np.empty((n, len(r), 4)), np.empty((n, len(r), 3))
        for i, p in enumerate(r.par):
            if p < 0:
                Q[:, i], P[:, i] = self.q[:, i], r.J[i] + self.p
            else:
                Q[:, i] = q_mul(Q[:, p], self.q[:, i])
                P[:, i] = P[:, p] + q_rot(Q[:, p], np.broadcast_to(r.J[i] - r.J[p], (n, 3)))
        return Q, P

    def ends(self):
        """World position of every bone's tail."""
        Q, P = self.world()
        return P + q_rot(Q, np.broadcast_to(self.rig.T - self.rig.J, P.shape))

    def reach(self, chain, tip, aim, pole, w=None):
        """chain: upper, lower, foot. The end of the foot goes to `tip`, the foot points along `aim`, the knee towards `pole`
        (all world, per frame or fixed). w: how much of it (per frame), the rest stays as it was. Returns how much was missing (m)."""
        r, n = self.rig, len(self)
        u, l, f = (r.i[b] for b in chain)
        tip, aim, pole = (np.broadcast_to(np.asarray(x, float), (n, 3)) for x in (tip, aim, pole))
        aim = norm(aim)
        Q, P = self.world()
        A = P[:, u]
        L1, L2, L3 = np.linalg.norm(r.J[l] - r.J[u]), np.linalg.norm(r.J[f] - r.J[l]), np.linalg.norm(r.T[f] - r.J[f])
        C = tip - aim * L3
        d = C - A
        dist = np.linalg.norm(d, axis=1)
        e = d / np.maximum(dist, 1e-9)[:, None]
        g = np.clip(dist, abs(L1 - L2) * 1.02 + 1e-4, (L1 + L2) * 0.998)
        k = norm(pole - np.sum(pole * e, 1, keepdims=True) * e)
        ca = np.clip((L1 * L1 + g * g - L2 * L2) / (2 * L1 * g), -1, 1)
        K = A + e * (L1 * ca)[:, None] + k * (L1 * np.sqrt(1 - ca * ca))[:, None]
        C = A + e * g[:, None]
        n0 = norm(np.cross(r.J[l] - r.J[u], r.J[f] - r.J[l]))
        n1 = norm(np.cross(K - A, C - K))

        def turned(a0, a1):
            a0, a1 = norm(a0), norm(a1)
            z0, z1 = norm(n0 - (n0 @ a0) * a0), norm(n1 - np.sum(n1 * a1, 1, keepdims=True) * a1)
            F0 = np.stack([np.cross(a0, z0), a0, z0], -1)
            F1 = np.stack([np.cross(a1, z1), a1, z1], -1)
            return q_from_mat(F1 @ F0.T)
        Wu, Wl, Wf = turned(r.J[l] - r.J[u], K - A), turned(r.J[f] - r.J[l], C - K), turned(r.T[f] - r.J[f], aim)
        new = [q_mul(q_inv(Q[:, r.par[u]]), Wu), q_mul(q_inv(Wu), Wl), q_mul(q_inv(Wl), Wf)]
        for i, q in zip((u, l, f), new):
            self.q[:, i] = q if w is None else q_slerp(self.q[:, i], q, np.broadcast_to(w, n))
        return np.maximum(dist - (L1 + L2) * 0.998, 0)

    def close(self):
        self.q[-1], self.p[-1] = self.q[0], self.p[0]
        for v in self.s.values():
            v[-1] = v[0]
        return self


def blend(a, b, w, bones=None):
    """a -> b by w (per frame) on the given bones (all: root shift too)."""
    c = a.copy()
    w = np.broadcast_to(np.asarray(w, float), len(a))
    idx = range(len(a.rig)) if bones is None else a.rig.pick(*bones)
    for i in idx:
        c.q[:, i] = q_slerp(a.q[:, i], b.q[:, i], w)
    if bones is None:
        c.p = a.p + (b.p - a.p) * w[:, None]
        for k in set(a.s) | set(b.s):
            one = np.ones((len(a), 3))
            c.s[k] = a.s.get(k, one) + (b.s.get(k, one) - a.s.get(k, one)) * w[:, None]
    return c


def hold(c, f, n):
    return c.frames(np.full(n, f))


def late(x, k=1.0, loop=False):
    """The same movement k frames later (n, ...)."""
    n = len(x)
    f = np.arange(n) - k
    if loop:
        f = f % (n - 1)
    f = np.clip(f, 0, n - 1)
    a = np.floor(f).astype(int)
    t = (f - a).reshape((-1,) + (1,) * (x.ndim - 1))
    return x[a] * (1 - t) + x[np.minimum(a + 1, n - 1)] * t


def pendulum(c, bone, length, loop, damp=3.0, down=(0, 0, -1.0), rest=None, reach=None, stiff=0.0, most=70.0, floor=None, turns=6):
    """Something limp that hangs from the head of a bone. Its rest direction is that of the bone's own axis; it wants to point
    `down` and lags behind when the body moves. stiff: pull (1/s2) back to where the parent holds it. Sets the bone's rotation."""
    r = c.rig
    i = r.i[bone]
    Q, P = c.world()
    p0 = P[:, i]
    ax = norm(r.T[i] - r.J[i])
    G = 9.81 * norm(np.asarray(down, float))
    held = q_rot(Q[:, r.par[i]], np.broadcast_to(ax if rest is None else norm(np.asarray(rest, float)), p0.shape))
    n, sub = len(c), 12
    dt = 1 / FPS / sub
    x, v = p0[0] + held[0] * length, np.zeros(3)
    out = np.empty((n, 3))
    for t in range(turns if loop else 1):
        for f in range(n - 1 if loop else n):
            a, b = p0[f], p0[(f + 1) % (n - 1)] if loop else p0[min(f + 1, n - 1)]
            ha, hb = held[f], held[(f + 1) % (n - 1)] if loop else held[min(f + 1, n - 1)]
            out[f] = norm(x - a)
            for s in range(sub):
                o = a + (b - a) * (s + 1) / sub
                h = norm(ha + (hb - ha) * (s + 1) / sub)
                v = v + (G - damp * v + stiff * (o + h * length - x)) * dt
                y = x + v * dt
                y = o + norm(y - o) * length
                if floor is not None and y[2] < floor:
                    y[2] = floor
                v = (y - x) / dt
                sp = np.linalg.norm(v)
                v = v * min(1.0, 12.0 / max(sp, 1e-9))
                x = y
    if loop:
        out[-1] = out[0]
    # not further from the body than `most`
    cos = np.clip(np.sum(out * held, 1), -1, 1)
    a = np.degrees(np.arccos(cos))
    k = np.where(a > most, most / np.maximum(a, 1e-6), 1.0)
    from .common import q_between
    dq = q_between(held, out)
    dq = q_slerp(np.tile(np.array([0, 0, 0, 1.0]), (n, 1)), dq, k)
    W = q_mul(dq, q_mul(Q[:, r.par[i]], np.broadcast_to(q_between(ax, ax if rest is None else norm(np.asarray(rest, float))), (n, 4))))
    c.q[:, i] = q_mul(q_inv(Q[:, r.par[i]]), W)
    return c


def jelly(c, bone, loop, freq=3.0, damp=0.28, gain=1.0, most=12.0, turns=6):
    """Fat, sacs, jowls: the end of the bone hangs on a spring and is late whenever the body moves. Adds a rotation to the bone."""
    r = c.rig
    i = r.i[bone]
    Q, P = c.world()
    a = q_rot(Q[:, i], np.broadcast_to(r.T[i] - r.J[i], (len(c), 3)))
    p = P[:, i] + a
    n, sub, w = len(c), 10, 2 * np.pi * freq
    dt = 1 / FPS / sub
    x, v, out = p[0].copy(), np.zeros(3), np.zeros((n, 3))
    m = n - 1 if loop else n
    for t in range(turns if loop else 1):
        for f in range(m):
            out[f] = x - p[f]
            b = p[(f + 1) % m] if loop else p[min(f + 1, n - 1)]
            for k in range(sub):
                o = p[f] + (b - p[f]) * (k + 1) / sub
                v = v + (w * w * (o - x) - 2 * damp * w * v) * dt
                x = x + v * dt
    if loop:
        out[-1] = out[0]
    e = np.cross(a, out) / np.sum(a * a, 1, keepdims=True) * gain
    k = np.linalg.norm(e, axis=1, keepdims=True)
    lim = np.radians(most)
    e = e * np.where(k > 1e-6, lim * np.tanh(k / lim) / np.maximum(k, 1e-6), 1.0)
    c.q[:, i] = q_mul(q_inv(Q[:, r.par[i]]), q_mul(q_exp(e), Q[:, i]))
    return c


def lift(c, skin, bones, gap=0.03, loop=False, soft=1.6):
    """Moves the root up, softly, where the lowest vertex of these bones would come nearer to the floor than `gap`."""
    k = np.isin(skin.W.argmax(1), c.rig.pick(*bones))
    need = np.maximum(gap - skin.at(c)[:, k, 2].min(1), 0)
    x = need[:-1] if loop else need
    how = "wrap" if loop else "nearest"
    x = gaussian_filter1d(maximum_filter1d(x, 2 * int(np.ceil(2 * soft)) + 1, mode=how), soft, mode=how)
    c.p[:, 2] += np.append(x, x[0]) if loop else x
    return c


# ---------------------------------------------------------------- walking
def step_path(n, phase, duty, stride, lift, soft=0.55, peak=0.42):
    """Where a foot is relative to its middle place while the ground runs away backwards: (n,3), the last frame equals the first.
    It is on the ground for `duty` of the loop, starting `phase` before frame 0."""
    u = (np.arange(n) / (n - 1) + phase) % 1.0
    y = stride * (0.5 - u / duty)
    v = np.clip((u - duty) / (1 - duty), 0, 1)
    m = -stride * (1 - duty) / duty * soft
    h00, h10, h01, h11 = 2 * v ** 3 - 3 * v ** 2 + 1, v ** 3 - 2 * v ** 2 + v, -2 * v ** 3 + 3 * v ** 2, v ** 3 - v ** 2
    y = np.where(u < duty, y, -stride / 2 * h00 + m * h10 + stride / 2 * h01 + m * h11)
    b = np.log(0.5) / np.log(peak)
    z = np.where(u < duty, 0, lift * np.sin(np.pi * v ** b) ** 1.25)
    return np.stack([0 * y, y, z], -1), u < duty


def ground_speed(stride, duty, n):
    return stride / duty / ((n - 1) / FPS)


def level(c, bone, deg=(0, 0, 0), w=1.0):
    """The bone keeps its direction in the world, turned by deg (fixed or per frame), by w."""
    i = c.rig.i[bone]
    Q, _ = c.world()
    p, n = c.rig.par[i], len(c)
    c.q[:, i] = q_mul(q_inv(Q[:, p]), q_slerp(Q[:, i], np.broadcast_to(rv(deg), (n, 4)), np.broadcast_to(np.asarray(w, float), n)))
    return c


class Legs:
    """Feet of a rig. sets: {key: (upper, lower, foot)}. Knows where each stands at rest, how the foot points, where the knee goes."""

    def __init__(self, R, sets):
        self.R, self.sets, self.tip, self.aim, self.pole, self.short, self.last = R, sets, {}, {}, {}, {}, {}
        for k, (u, l, f) in sets.items():
            A, K, C = R.j(u), R.j(l), R.j(f)
            e = norm(C - A)
            self.tip[k], self.aim[k] = R.t(f), norm(R.t(f) - C)
            self.pole[k] = norm((K - A) - ((K - A) @ e) * e)

    def _turn(self, n, turn):
        t = np.asarray(turn, float)
        return np.stack([t, 0 * t, 0 * t], -1) if t.ndim == 1 and len(t) == n and n != 3 else np.broadcast_to(np.array([float(t), 0, 0]) if t.ndim == 0 else t, (n, 3))

    def _go(self, c, k, tip, aim, pole, w):
        self.last[k] = (tip, aim, pole, w)
        miss = c.reach(self.sets[k], tip, aim, pole, w)
        if w is not None:
            miss = miss * (np.asarray(w) > 0.5)
        self.short[k] = max(self.short.get(k, 0), float(miss.max()))
        return miss

    def put(self, c, k, off=(0, 0, 0), turn=0.0, w=None, pole=None):
        """Foot k in the world: its place at rest + off, turned by degrees (one number: toe forward and up)."""
        n, u = len(c), self.R.i[self.sets[k][0]]
        q = c.world()[0][:, self.R.par[u]]
        aim = q_rot(rv(self._turn(n, turn)), np.broadcast_to(self.aim[k], (n, 3)))
        return self._go(c, k, self.tip[k] + np.asarray(off, float), aim, q_rot(q, np.broadcast_to(self.pole[k] if pole is None else pole, (n, 3))), w)

    def tuck(self, c, k, tip, turn=0.0, w=None, pole=None):
        """Foot k relative to the body: `tip` in coordinates of the rest pose, carried along by the bone the leg hangs on."""
        n, u = len(c), self.R.i[self.sets[k][0]]
        b = self.R.par[u]
        Q, P = c.world()
        q = Q[:, b]
        at = P[:, b] + q_rot(q, np.broadcast_to(np.asarray(tip, float) - self.R.J[b], (n, 3)))
        aim = q_rot(q_mul(q, rv(self._turn(n, turn))), np.broadcast_to(self.aim[k], (n, 3)))
        return self._go(c, k, at, aim, q_rot(q, np.broadcast_to(self.pole[k] if pole is None else pole, (n, 3))), w)

    def clear(self, c, skin, floor=0.0, keys=None, rounds=3):
        """Feet that were put somewhere last: raised where a toe or a heel would dip into the floor."""
        for k in keys or self.last:
            own = np.isin(skin.W.argmax(1), [self.R.i[b] for b in self.sets[k][1:]])
            tip, aim, pole, w = self.last[k]
            tip = np.broadcast_to(tip, (len(c), 3)).copy()
            for _ in range(rounds):
                low = skin.at(c)[:, own, 2].min(1) - floor
                if low.min() > -0.002:
                    break
                tip[:, 2] += np.maximum(-low, 0)
                self._go(c, k, tip, aim, pole, w)
        return c

    def said(self, name):
        """Prints and forgets by how much legs were too short."""
        m = {k: round(v, 3) for k, v in self.short.items() if v > 0.004}
        if m:
            print("   %s: legs too short by" % name, m)
        self.short.clear()

    def gait(self, c, land, stride, duty, lift, lean=14.0, curl=-34.0, base=None, soft=0.55, peak=0.42):
        """Steps of a loop. land: {key: when it touches down (0..1)}; stride, lift: metres (one value or per key);
        lean: how far the foot tips forward at the front end of its step, curl: and back while it swings; base: {key: shift}."""
        n = len(c)
        g = lambda v, k: v[k] if isinstance(v, dict) else v
        for k, t in land.items():
            off, _ = step_path(n, 1.0 - t, duty, g(stride, k), g(lift, k), soft, peak)
            y, z = off[:, 1] / (0.5 * g(stride, k)), off[:, 2] / max(g(lift, k), 1e-6)
            self.put(c, k, off + np.asarray((base or {}).get(k, (0, 0, 0)), float), g(lean, k) * y + g(curl, k) * z * (0.62 - 0.38 * y))
        return c


# ---------------------------------------------------------------- the finished skin
class Skin:
    """Vertices of the low mesh for floor checks and pictures."""

    def __init__(self, d, rig, only=None):
        A = d["atlas"]
        t = A.lv[A.tris()]
        if only:
            t = t[np.isin(A.pid, [d["names"].index(n) for n in only if n in d["names"]])]
        self.v = np.unique(t)
        self.co, self.W, self.rig, self.d = A.co[self.v], A.W[self.v], rig, d

    def without(self, *names):
        """The same without some parts (hair may go through the floor)."""
        return Skin(self.d, self.rig, [n for n in self.d["names"] if n not in names])

    def at(self, c):
        return skinned(self.co, self.W, c)[0]

    def low(self, c):
        return self.at(c)[:, :, 2].min(1)

    def who(self, c, f):
        """Bone of the lowest vertex."""
        z = self.at(c.frames([f]))[0, :, 2]
        k = int(z.argmin())
        return self.rig.names[int(self.W[k].argmax())], float(z[k])


def skinned(co, W, c, normals=False):
    r = c.rig
    Q, P = c.world()
    R = mat_from_q(Q)
    n = len(c)
    V = np.zeros((n, len(co), 3))
    M = np.zeros((n, len(co), 3, 3)) if normals else None
    for b in np.nonzero(W.any(0))[0]:
        k = np.nonzero(W[:, b])[0]
        q = co[k] - r.J[b]
        s = c.s.get(r.names[b])
        x = np.einsum("fij,fkj->fki", R[:, b], q[None] * (s[:, None] if s is not None else 1.0)) if s is not None else np.einsum("fij,kj->fki", R[:, b], q)
        V[:, k] += W[k, b][None, :, None] * (x + P[:, b][:, None])
        if normals:
            M[:, k] += W[k, b][None, :, None, None] * R[:, b][:, None]
    return V, M


def posed(M, c, f):
    """For texview.shot: vertices and normal rotations of one frame."""
    V, R = skinned(M.A.co, M.A.W, c.frames([f]), True)
    return V[0], R[0]


def stand_on(c, skin, frames=None, sink=0.0):
    """Moves the root up or down so that the lowest point lies on the floor. frames: weight per frame (1: exactly on the floor,
    0: only lifted out of it)."""
    z = skin.low(c) + sink
    w = np.ones(len(c)) if frames is None else np.broadcast_to(np.asarray(frames, float), len(c))
    c.p[:, 2] -= np.where(z < 0, z, z * w)
    return c


# ---------------------------------------------------------------- export
def export(cid, d, rig, clips, meta, out=OUT_CROWD, mat="body", double_sided=True, more=None):
    from . import crowd, glb
    A = d["atlas"]
    n = len(rig)
    assert n <= 32, "%s: %d bones" % (cid, n)
    w = glb.Writer(cid)
    sid = w.skeleton(rig.names, rig.par, np.tile(np.eye(3), (n, 1, 1)), rig.J)
    prim = crowd.primitive(A, d["no"], d["ta"], A.W, mat, double_sided)
    w.mesh(cid, [prim], sid)
    root = rig.names[int(np.nonzero(rig.par < 0)[0][0])]
    sized = sorted({b for c in clips.values() for b in c.s})
    assert not [b for b in sized if rig.i[b] in set(rig.par.tolist())], "a bone that changes its size carries others"
    for nm, c in clips.items():
        Q, _ = c.world()
        w.animation(nm, FPS, glb.world_to_local(rig.names, rig.par, mat_from_q(Q)), to_gltf(rig.j(root) + c.p), root)
        an = w.g["animations"][-1]
        for b in sized:  # the axes of a bone at rest are those of Blender's world
            s = c.s.get(b, np.ones((len(c), 3))).copy()
            if np.abs(s - 1).max() < 3e-5:  # see glb.animation: a track at rest would be dropped
                s[0] = 1.0002
            t = w.acc((np.arange(len(c)) / FPS).astype(np.float32), "SCALAR", None, True)
            an["samplers"].append({"input": t, "output": w.acc(s.astype(np.float32), "VEC3"), "interpolation": "LINEAR"})
            an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": w.bone_base + rig.i[b], "path": "scale"}})
    w.save(out / (cid + ".glb"))
    p = out / (cid + ".json")
    js = json.load(open(p)) if p.exists() else {"materials": {}}
    js["clips"], js["bones"], js["triangles"] = meta, n, int(len(prim["tri"]))
    js.update(more or {})
    json.dump(js, open(p, "w"), indent=1)
    print(cid, "tris", len(prim["tri"]), "verts", len(prim["co"]), "bones", n, {k: (v["length_s"], v.get("event_s", v.get("speed_mps", ""))) for k, v in meta.items()})


def check(clips, skin, loops):
    """Prints what would be seen: floor, gaps in loops, jumps between frames."""
    for k, c in clips.items():
        V = skin.at(c)
        z = V[:, :, 2].min(1)
        step = np.linalg.norm(np.diff(V, axis=0), axis=2).max(1)
        gap = np.abs(c.q[0] - c.q[-1]).max() + np.abs(c.p[0] - c.p[-1]).max()
        say = []
        if z.min() < -0.012:
            f = int(z.argmin())
            say.append("floor %.3f @%d %s" % (z.min(), f, skin.who(c, f)[0]))
        if k in loops and gap > 1e-6:
            say.append("GAP %.4f" % gap)
        print("   %-12s %3d frames  z %.3f..%.2f  y %.2f..%.2f  x %.2f  fastest %.2f m/frame @%d  %s" % (k, len(c), z.min(), V[:, :, 2].max(), V[:, :, 1].min(), V[:, :, 1].max(), np.abs(V[:, :, 0]).max(), step.max(), int(step.argmax()), "; ".join(say)))
