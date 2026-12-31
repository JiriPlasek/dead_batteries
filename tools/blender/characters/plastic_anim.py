"""Moulded plastic in motion: one stiff piece that rocks, clacks and wobbles on its two half stands. The only hinges are hips, shoulders and neck,
and what topples over is computed as a rigid body. crowd2_anim.py takes its clips from here: made_<id>(sk, d) -> {clip: (Clip[, event frame])}."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numba

from crowd_anim import *  # noqa
from crowd_anim import PCH, at_chest, bone_of, chest_dir, hold_weapon
from lib.anim import CQ, PAR, REST_Q

SUB = 8        # steps per frame wherever something rolls over an edge
LIGHT, HEAVY = 2.2 * 9.81, 1.6 * 9.81  # small things fall fast: what rocks and rattles, and what goes down for good
rv = mv.rv


# ---------------------------------------------------------------- the figure
class Figure:
    """The finished mesh on its bones, with the weight every point has."""

    def __init__(self, sk, d):
        self.sk, self.d = sk, d
        A = d["atlas"]
        f = A.lv[A.tris()]
        use = np.unique(f)
        W = A.W[use]
        self.ix = np.argsort(-W, 1)[:, :4]
        self.w = np.take_along_axis(W, self.ix, 1)
        self.w /= self.w.sum(1, keepdims=True)
        J = np.stack([np.asarray(d["J"][n], float) for n in skel.HERO_NAMES])
        self.loc = np.einsum("nkji,nkj->nki", CR[self.ix], A.co[use][:, None] - J[self.ix])
        pid = np.zeros(len(A.co), int)
        pid[f.ravel()] = np.repeat(A.pid, 3)
        self.stand = pid[use] == d["names"].index("stand")
        a = A.co[f]
        ar = 0.5 * np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1)
        self.m = np.bincount(f.ravel(), np.repeat(ar / 3, 3), len(A.co))[use]
        self.rest = Pose(None, 0, sk)
        self.rest.c.p[0] = sk.J[I["Hips"]]

    def points(self, c, m=slice(None)):
        """World positions (frames, points, 3)."""
        Q, P = c.world(self.sk)
        out = 0
        for k in range(4):
            i = self.ix[m, k]
            q = Q[:, i]
            out = out + self.w[m, k][None, :, None] * (q_rot(q, np.broadcast_to(self.loc[m, k], q.shape[:2] + (3,))) + P[:, i])
        return out

    def still(self):
        """As he came out of the mould: legs apart on the two halves of his stand."""
        return self.rest.copy()


def quat(pitch, roll=0.0, yaw=0.0):
    """World rotation in degrees: pitch > 0 leans back, roll > 0 to his right, yaw > 0 turns to his left. He turns first and is tipped then."""
    p, r, y = np.broadcast_arrays(*(np.atleast_1d(np.asarray(x, float)) for x in (pitch, roll, yaw)))
    o = 0 * p
    return q_mul(q_mul(rv(np.stack([p, o, o], -1)), rv(np.stack([o, r, o], -1))), rv(np.stack([o, o, y], -1)))


def turned(c, R, piv0=0.0, piv1=None):
    """Everything turned by the quaternions R about piv0, which goes to piv1."""
    c = c.copy()
    piv1 = piv0 if piv1 is None else piv1
    c.p = piv1 + q_rot(R, c.p - piv0)
    h = I["Hips"]
    r = c.q[:, PAR[h]] if PAR[h] >= 0 else np.broadcast_to([0, 0, 0, 1.0], (len(c), 4))
    c.q[:, h] = q_mul(q_mul(q_mul(q_inv(r), R), r), c.q[:, h])
    return c


def buzz(n, at, hz=5.0, amp=1.0, decay=0.16, step=1.0):
    """What thin plastic does after a knock at frame `at`."""
    t = (np.arange(n) * step - at) / 30
    return np.where(t > 0, amp * np.exp(-np.maximum(t, 0) / decay) * np.sin(2 * np.pi * hz * np.maximum(t, 0)), 0)


# ---------------------------------------------------------------- standing on edges
def carried(fig, c, hop=None, v=(0.0, 0.0)):
    """Moves a finely sampled clip so that he always stands on the lowest point of his stands and that point stays where it is.
    hop: height above the floor; while it is > 0 he flies with speed v (m per step)."""
    c = c.copy()
    c.p = c.p * 0
    S = fig.points(c, fig.stand)
    n = len(c)
    h = np.zeros(n) if hop is None else hop
    z = S[..., 2]
    i = np.arange(n - 1)
    j = np.argmin(z[1:] + z[:-1], 1)
    d = -(S[i + 1, j, :2] - S[i, j, :2])
    air = np.minimum(h[1:], h[:-1]) > 1e-6
    d[air] = np.asarray(v, float)
    c.p[:, 2] = h - z.min(1)
    c.p[1:, :2] = np.cumsum(d, 0)
    return c


def toddle(fig, st, frames, roll=7.0, sway=5.0, yaw=8.0, lean=-4.0, stance=0.43, hop=0.022, knee=5.0, flex=9.0, lead=0.85, speed=1.5, shake=1.0, arms=0.0, lag=0.0, probe=None):
    """The way a child makes him walk: stiff legs, tipping from one half of the stand to the other. st: the figure with its weapon in place.
    The swing of the legs is found so that he covers `speed` metres per second."""
    from scipy.optimize import brentq
    n = frames * SUB + 1
    ph = np.arange(n) / (n - 1)

    def build(a):
        c = hold(st, n)
        for s, o in (("Left", 0.0), ("Right", 0.5)):
            u = (ph + o) % 1.0
            on = np.degrees(np.arcsin(np.clip(np.sin(np.radians(a)) * (1 - 2 * u / stance), -1, 1)))
            off = PCH([stance, stance + 0.07, 0.5 * (1 + stance) - 0.01, 0.93, 1.0], [-a, -a - 3.0, 0.12 * a, a + 2.5, a], u)
            t = np.where(u <= stance, on, off)
            o_ = 0 * t
            give = flex * np.sin(np.pi * np.clip((u - stance) / (1 - stance), 0, 1)) ** 1.5
            # the leg turns in the hip in the axes of the pelvis: forward, and both of them to the side he tips to
            k = I[s + "UpperLeg"]
            h = q_mul(q_inv(np.broadcast_to(CQ[I["Hips"]], (n, 4))), q_mul(quat(t, -sway * np.sin(2 * np.pi * ph + lead)), np.broadcast_to(CQ[k], (n, 4))))
            c.q[:, k] = h
            for b, v in (("LowerLeg", -knee - give), ("Foot", give)):
                c.q[:, I[s + b]] = q_mul(np.broadcast_to(REST_Q[I[s + b]], (n, 4)), rv(np.stack([v + o_, o_, o_], -1)))
        w = 2 * np.pi * ph
        R = quat(lean + 0.8 * np.cos(2 * w + 0.6), -roll * np.sin(w + lead), -yaw * np.cos(w))
        c = turned(c, R)
        h = np.zeros(n)
        for o in (0.0, 0.5):
            u = (ph + o) % 0.5
            h += np.where((u > stance) & (ph >= o) & (ph < o + 0.5 + 1e-9), hop * 4 * (u - stance) * (0.5 - u) / (0.5 - stance) ** 2, 0)
        return carried(fig, c, np.maximum(h, 0), (0.0, speed / 30 / SUB))
    want = speed * frames / 30
    f = lambda a: build(a).p[-1, 1] - want
    if probe:
        return [round(float(f(a) + want), 2) for a in probe]
    lo, hi = f(8.0), f(46.0)
    if lo * hi > 0:
        print("  toddle: no swing of the legs covers %.2f m, 8 degrees make %.2f, 46 make %.2f" % (want, lo + want, hi + want))
    a = brentq(f, 8.0, 46.0, xtol=0.05) if lo * hi < 0 else 28.0
    c = build(a)
    # in place: the way he goes and what is left of the sideways drift come off again
    k = np.linspace(0, 1, n)[:, None]
    c.p[:, :2] -= c.p[-1, :2] * k
    c.p[:, :2] -= c.p[:-1, :2].mean(0)
    # knocks: the upper half goes on ringing
    b = sum(buzz(n, at * frames, 4.2, 1.0, 0.20, 1 / SUB) for at in (-1.0, -0.5, 0.0, 0.5))
    side = sum(sg * buzz(n, at * frames, 3.1, 1.0, 0.22, 1 / SUB) for at, sg in ((-1.0, 1), (-0.5, -1), (0.0, 1), (0.5, -1)))
    o = 0 * b
    c.rot("Spine", np.stack([1.3 * b, o, 1.0 * side], -1) * shake)
    c.rot("Neck", np.stack([1.6 * b, o, 2.4 * side], -1) * shake)
    if arms:
        w = 2 * np.pi * (ph - lag)
        c.rot("Chest", np.stack([o, arms * np.cos(w), o], -1))
    out = Clip(c.q[::SUB], c.p[::SUB])
    print("  toddle: legs swing %.1f degrees, %.2f m per cycle of %.2f s" % (a, want, frames / 30))
    return out


# ---------------------------------------------------------------- poses, solved frame by frame
def act(fig, st, T, n=None, hips=None, turn=None, left=None, right=None, spine=None, head=None, gun=None, extra=None):
    """Every channel is a list of values at the frames T, run through without overshoot. hips: (x, y, z) relative to the still figure; turn: (pitch, roll, yaw)
    of the pelvis; left/right: (x, y, lift, tilt, yaw) of a stand relative to where it lies; spine: (bend, turn, lean); head: (nod, turn, tilt)."""
    T = np.asarray(T, float)
    n = int(T[-1]) + 1 if n is None else n
    f = np.arange(n, dtype=float)

    def run(K, m):
        if K is None:
            return np.zeros((n, m))
        K = np.array(K, float)
        if K.ndim == 1:
            return np.broadcast_to(K, (n, m)).copy()
        return np.stack([PCH(T, K[:, j], f) for j in range(m)], -1)
    sk = fig.sk
    c = hold(st, n)
    J = sk.J
    H = J[I["Hips"]]
    h, t = run(hips, 3), run(turn, 3)
    c.p = H + h
    c = turned(c, quat(t[:, 0], t[:, 1], t[:, 2]), c.p)
    if spine is not None:
        s = run(spine, 3)
        for b, w in (("Spine", 0.30), ("Chest", 0.35), ("UpperChest", 0.35)):
            c.q[:, I[b]] = rv(s * w)
    if head is not None:
        s = run(head, 3)
        c.q[:, I["Neck"]], c.q[:, I["Head"]] = rv(s * 0.4), rv(s * 0.6)
    for side, K in (("Left", left), ("Right", right)):
        w = run(K, 5)
        a = I[side + "Foot"]
        yw = quat(0, 0, w[:, 4])
        q = q_mul(yw, quat(-w[:, 3]))  # tilt > 0: the front edge goes down
        mid = np.array([J[a][0], J[a][1], 0.0])
        # turns about the ankle, tips over the front or the back edge of the stand
        e = np.where(w[:, 3:4] >= 0, [0, 0.290 - J[a][1], 0], [0, -0.135 - J[a][1], 0])
        tgt = mid + np.stack([w[:, 0], w[:, 1], w[:, 2]], -1) + q_rot(yw, e) + q_rot(q, J[a] - mid - e)
        pole = q_rot(yw, np.broadcast_to([0, 1.0, 0], (n, 3)))
        c.q = anim.ik_limb(sk, c.q, c.p, side + "Leg", tgt, pole, q_mul(q, np.broadcast_to(anim.CQ[a], (n, 4))))
    if extra:
        c = extra(c)
    if gun:
        c = gun(c, run, f)
    return c


# ---------------------------------------------------------------- a rigid body on a table
@numba.njit(cache=True)
def _roll(r, Ib, x, q, v, w, g, e, mu, dt, steps, every, X, Qo, still):
    n = len(r)
    cap = 48
    p = np.zeros((cap, 3))
    tgt = np.zeros(cap)
    jn = np.zeros(cap)
    jt = np.zeros((cap, 2))
    out = 0
    for s in range(steps):
        if s % every == 0:
            X[out] = x
            Qo[out] = q
            out += 1
        a, b, c, d = q
        R = np.array([[1 - 2 * (b * b + c * c), 2 * (a * b - c * d), 2 * (a * c + b * d)],
                      [2 * (a * b + c * d), 1 - 2 * (a * a + c * c), 2 * (b * c - a * d)],
                      [2 * (a * c - b * d), 2 * (b * c + a * d), 1 - 2 * (a * a + b * b)]])
        Iw = R @ Ib @ R.T
        v[2] -= g * dt
        m = 0
        low = 0.0
        for i in range(n):
            pz = R[2, 0] * r[i, 0] + R[2, 1] * r[i, 1] + R[2, 2] * r[i, 2]
            z = x[2] + pz
            low = min(low, z)
            if z < 0.0004 and m < cap:
                p[m, 0] = R[0, 0] * r[i, 0] + R[0, 1] * r[i, 1] + R[0, 2] * r[i, 2]
                p[m, 1] = R[1, 0] * r[i, 0] + R[1, 1] * r[i, 1] + R[1, 2] * r[i, 2]
                p[m, 2] = pz
                un = v[2] + w[0] * p[m, 1] - w[1] * p[m, 0]
                tgt[m] = -e * un if un < -0.30 else 0.0
                jn[m] = 0.0
                jt[m] = 0.0
                m += 1
        for it in range(14):
            for k in range(m):
                rx, ry, rz = p[k]
                un = v[2] + w[0] * ry - w[1] * rx
                nx, ny = ry, -rx  # r x n
                ix = Iw[0, 0] * nx + Iw[0, 1] * ny
                iy = Iw[1, 0] * nx + Iw[1, 1] * ny
                iz = Iw[2, 0] * nx + Iw[2, 1] * ny
                K = 1.0 + ix * nx + iy * ny
                dj = (tgt[k] - un) / K
                old = jn[k]
                jn[k] = max(0.0, old + dj)
                dj = jn[k] - old
                v[2] += dj
                w[0] += ix * dj
                w[1] += iy * dj
                w[2] += iz * dj
                # friction, x then y as one vector
                ux = v[0] + w[1] * rz - w[2] * ry
                uy = v[1] + w[2] * rx - w[0] * rz
                kt = 1.0 + 0.5 * ((Iw[1, 1] + Iw[0, 0]) * rz * rz + Iw[2, 2] * (rx * rx + ry * ry))
                tx, ty = jt[k, 0] - ux / kt, jt[k, 1] - uy / kt
                L = np.sqrt(tx * tx + ty * ty)
                M = mu * jn[k]
                if L > M:
                    tx, ty = tx * M / max(L, 1e-12), ty * M / max(L, 1e-12)
                dx, dy = tx - jt[k, 0], ty - jt[k, 1]
                jt[k, 0], jt[k, 1] = tx, ty
                v[0] += dx
                v[1] += dy
                # r x (dx, dy, 0)
                cx, cy, cz = -rz * dy, rz * dx, rx * dy - ry * dx
                w[0] += Iw[0, 0] * cx + Iw[0, 1] * cy + Iw[0, 2] * cz
                w[1] += Iw[1, 0] * cx + Iw[1, 1] * cy + Iw[1, 2] * cz
                w[2] += Iw[2, 0] * cx + Iw[2, 1] * cy + Iw[2, 2] * cz
        if m > 0:  # rolling and spinning do not go on for ever
            k = 1 - still * dt
            for j in range(3):
                w[j] *= k
            if m > 2 and v[0] ** 2 + v[1] ** 2 + v[2] ** 2 + w[0] ** 2 + w[1] ** 2 + w[2] ** 2 < 0.02:
                for j in range(3):
                    w[j] *= 1 - 25 * dt
                    v[j] *= 1 - 25 * dt
        for j in range(3):
            x[j] += v[j] * dt
        if low < -0.0006:
            x[2] += 0.25 * (-low - 0.0006)
        hx, hy, hz = 0.5 * dt * w[0], 0.5 * dt * w[1], 0.5 * dt * w[2]
        a, b, c, d = q
        q[0] += hx * d + hy * c - hz * b
        q[1] += hy * d + hz * a - hx * c
        q[2] += hz * d + hx * b - hy * a
        q[3] -= hx * a + hy * b + hz * c
        q /= np.sqrt((q * q).sum())
    return out


def thrown(fig, st, frames, spin=(0, 0, 0), push=(0, 0, 0), g=LIGHT, e=0.30, mu=0.40, still=0.8, z=0.0):
    """The stiff figure `st` left to itself: starts with the turning speed `spin` (rad/s, world axes: +X falls back, +Y to his right, +Z to his left) and
    the speed `push`. He tips over the edge he is pushed towards. Returns (rotations, centre of mass per frame, centre at the start)."""
    from scipy.spatial import ConvexHull
    P = fig.points(st.c if isinstance(st, Pose) else st)[0]
    com = (P * fig.m[:, None]).sum(0) / fig.m.sum()
    r = P - com
    m = fig.m / fig.m.sum()
    In = np.einsum("n,nij->ij", m, np.sum(r ** 2, 1)[:, None, None] * np.eye(3) - r[:, :, None] * r[:, None, :])
    hull = r[ConvexHull(r).vertices]
    w = np.array(spin, float)
    floor = P[P[:, 2] < P[:, 2].min() + 0.004]
    edge = floor[np.argmax(floor[:, 0] * w[1] - floor[:, 1] * w[0])]
    v = np.array(push, float) + np.cross([w[0], w[1], 0], com - edge)
    every = 160
    X, Q = np.zeros((frames, 3)), np.zeros((frames, 4))
    x = com + [0, 0, z - P[:, 2].min()]
    _roll(np.ascontiguousarray(hull), np.linalg.inv(In), x, np.array([0, 0, 0, 1.0]), v, w, g, e, mu, 1 / 30 / every, frames * every, every, X, Q, still)
    return Q, X, com


def rolled(c, Q, X, com, at=0, back=None):
    """Puts the flight of a rigid body onto a clip from frame `at` on. back: (from, to) frames over which he ends up exactly where he started."""
    n = len(c)
    i = np.clip(np.arange(n) - at, 0, len(Q) - 1)
    q, x = Q[i].copy(), X[i].copy()
    if back:
        w = smoothstep(back[0], back[1], np.arange(n))
        q = q_slerp(q, np.broadcast_to([0, 0, 0, 1.0], q.shape), w)
        x = x + (com - x) * w[:, None]
    return turned(c, q, com, x)


def grounded(fig, c, eps=0.0):
    """Lifts whole frames whose lowest point is under the floor."""
    z = fig.points(c)[..., 2].min(1)
    c = c.copy()
    c.p[:, 2] += np.maximum(eps - z, 0)
    return c


def quiver(n, amp, seed, every=(9, 17), snap=2.0, loop=True):
    """Stick and slip: stays, gives way a little, stays. (n,3) degrees."""
    r = np.random.default_rng(seed)
    f = np.arange(n, dtype=float)
    v = np.zeros((n, 3))
    t, last = r.uniform(*every), np.zeros(3)
    first = last.copy()
    while t < n - every[0]:
        new = r.uniform(-1, 1, 3)
        v += (new - last) * smoothstep(t, t + snap, f)[:, None]
        last, t = new, t + r.uniform(*every)
    if loop:
        v += (first - last) * smoothstep(n - 1 - every[0] * 0.6, n - 1 - every[0] * 0.6 + snap, f)[:, None]
    return v * np.asarray(amp, float)


# ================================================================ the rifleman
PORT = dict(g=(0.150, 0.205, -0.215), v=(-0.70, 0.34, 0.62), u=(0.5, 0.6, 0.6))


def port(c, sk, d, w=1.0):
    return hold_weapon(c, sk, d, at_chest(c, sk, PORT["g"]), chest_dir(c, sk, PORT["v"]), chest_dir(c, sk, PORT["u"]), 0.33, w, w)


def steps(n, keys):
    """Something that is moved by hand: it is here, then it is there. keys: (frame, (x, y, z)[, frames it takes])."""
    f = np.arange(n, dtype=float)
    v = np.tile(np.asarray(keys[0][1], float), (n, 1))
    for a, b in zip(keys[:-1], keys[1:]):
        v += (np.asarray(b[1], float) - np.asarray(a[1], float)) * smoothstep(b[0], b[0] + (b[2] if len(b) > 2 else 3), f)[:, None]
    return v


def dying(fig, st, n, at, spin, seed=1, tries=0, g=HEAVY, still=2.0, **kw):
    """Knocked over at frame `at`. tries > 0: looks through that many slightly different knocks for one after which he lies still in time."""
    r = np.random.default_rng(seed)
    best = None
    for k in range(max(tries, 1)):
        s = np.asarray(spin, float)
        if k:
            s = np.round(s * r.uniform(0.92, 1.12, 3) + r.uniform(-1, 1, 3) * [0, 0.22, 0.5], 2)
        Q, X, com = thrown(fig, st, n - at + 30, s, g=g, still=still, **kw)
        # how much a point one metre away moves from frame to frame
        a = 2 * np.arccos(np.clip(np.abs(np.sum(Q[1:] * Q[:-1], 1)), 0, 1)) + np.linalg.norm(np.diff(X, axis=0), axis=1)
        m = a[n - at - 9:].max()
        if best is None or m < best[0]:
            best = (m, s, Q, X, com, a)
        if m < 1e-3 and a[n - at - 20:].max() < 0.02:
            break
    m, s, Q, X, com, a = best
    # what is left of the movement dies away
    k = n - at
    w = smoothstep(k - 9, k - 1, np.arange(k))
    q = q_slerp(Q[:k], np.broadcast_to(Q[-1], (k, 4)), w)
    x = X[:k] + (X[-1] - X[:k]) * w[:, None]
    if tries or m > 0.004:
        print("  dying: spin %s, comes to rest %.4f per frame, lies after %d frames" % (np.round(s, 2).tolist(), m, at + 1 + int(np.nonzero(a > 0.01)[0].max())))
    return grounded(fig, rolled(hold(st, n), q, x, com, at))


def made_plastic_soldier_rifle(sk, d):
    """Standing, rifle across the chest, as in every bag; everything else he had to work out for himself."""
    fig = Figure(sk, d)
    st = fig.still().spine(3, 0, 0).head(-1, 0, 0)
    st = port(st.c, sk, d)
    # nobody saw that
    n = 121
    idle = hold(st, n)
    h = steps(n, [(0, (0, 0, 0)), (26, (0, 9, 0), 2), (31, (1, 19, 0), 2), (36, (1, 31, 2), 3), (58, (0, -24, -2), 4), (104, (0, -10, 0), 2), (110, (0, 0, 0), 3)])
    idle.rot("Neck", h * 0.4)
    idle.rot("Head", h * 0.6)
    Q, X, com = thrown(fig, st, 40, (0.0, -0.75, 0.10))
    idle = rolled(idle, Q, X, com, 72, (98, 108))
    idle.q[-1], idle.p[-1] = idle.q[0], idle.p[0]
    walk = toddle(fig, st, 45, flex=14)
    run = toddle(fig, st, 17, roll=6, yaw=10, lean=-10, stance=0.32, hop=0.05, knee=8, flex=20, speed=5.0, shake=0.8)

    # ---- one eye shut, had he two that open
    A = dict(hips=(0.03, -0.02, -0.035), turn=(0, 0, -34), left=(0.045, 0.17, 0, 0, -4), right=(0.030, -0.20, 0, 0, -46))

    def shoulder(kick):
        def fn(c, run_, f):
            P = c.world(sk)[1]
            k = sk.leg / CANON.leg
            eye, sh = P[:, I["RightEye"]], P[:, I["RightUpperArm"]]
            g = np.stack([0.50 * sh[:, 0] + 0.50 * eye[:, 0], sh[:, 1] + 0.350 * k - 0.030 * kick, eye[:, 2] - 0.086 * k + 0.010 * kick], -1)
            a = np.radians(7) * kick
            return hold_weapon(c, sk, d, g, np.stack([0 * a, np.cos(a), np.sin(a)], -1), (0, 0, 1), 0.245, pole_r=(1.0, -0.25, -0.55), pole_l=(-0.35, 0.1, -1.0))
        return fn
    aim_at = lambda n, kick, q=0: act(fig, fig.rest.c, [0, 1], n, spine=(5, 13, 3), head=(8, 21, 13), gun=shoulder(np.zeros(n) + kick), extra=q or None, **A)

    def nerves(c):
        v = quiver(len(c), (0.7, 0.8, 0.4), 5)
        c.rot("Spine", v)
        return c
    aim = aim_at(61, 0.0, nerves)
    aim.q[-1], aim.p[-1] = aim.q[0], aim.p[0]
    n = 18
    shoot = aim_at(n, np.interp(np.arange(n), [0, 1, 3, 9, 17], [0, 1, 0.8, 0.15, 0]))
    Q, X, com = thrown(fig, aim_at(1, 0.0), n, (0.95, 0.0, -0.16))
    shoot = rolled(shoot, Q, X, com, 1, (12, 17))

    # ---- the bayonet is the only sharp thing in the bag
    P = st.world(sk)[1]
    g0, v0, u0 = at_chest(st, sk, PORT["g"])[0], chest_dir(st, sk, PORT["v"])[0], chest_dir(st, sk, PORT["u"])[0]

    def path(G, V, U, F):
        def fn(c, run_, f):
            return hold_weapon(c, sk, d, run_(G, 3), norm(run_(V, 3)), run_(U, 3), run_(np.array(F, float)[:, None], 1), pole_r=(0.9, -0.7, -0.5), pole_l=(-0.7, 0.0, -1.0))
        return fn
    up = (0.15, 0, 1)
    a1 = act(fig, st, [0, 7, 9, 13, 16, 20, 26, 33],
             hips=[(0, 0, 0), (0, -0.10, -0.02), (0, -0.11, -0.02), (0, 0.33, -0.085), (0, 0.35, -0.09), (0, 0.33, -0.08), (0, 0.10, -0.02), (0, 0, 0)],
             turn=[(0, 0, 0), (7, 0, -28), (8, 0, -30), (-13, 0, -30), (-15, 0, -30), (-12, 0, -28), (-3, 0, -8), (0, 0, 0)],
             left=[(0,) * 5, (0, 0, 0.05, -8, 0), (0, 0.06, 0.07, -10, 0), (0, 0.46, 0, 0, 0), (0, 0.46, 0, 0, 0), (0, 0.46, 0, 0, 0), (0, 0.18, 0.06, -4, 0), (0,) * 5],
             right=[(0,) * 5, (0, 0, 0, 0, -20), (0, 0, 0, 0, -20), (0, 0, 0, 17, -20), (0, 0, 0, 19, -20), (0, 0, 0, 16, -20), (0, 0, 0, 3, -8), (0,) * 5],
             spine=[(3, 0, 0), (-3, -10, 0), (-4, -11, 0), (6, -8, -4), (7, -8, -4), (6, -7, -3), (3, -2, 0), (3, 0, 0)],
             head=[(-1, 0, 0), (0, 32, 0), (0, 34, 0), (-8, 34, 6), (-8, 34, 6), (-7, 31, 5), (-2, 8, 0), (-1, 0, 0)],
             gun=path([g0, (0.185, 0.07, 1.13), (0.185, 0.06, 1.13), (0.075, 0.72, 1.13), (0.070, 0.75, 1.12), (0.080, 0.70, 1.12), (0.13, 0.32, 1.16), g0],
                      [v0, (-0.10, 1.0, 0.10), (-0.08, 1.0, 0.08), (-0.04, 1.0, -0.14), (-0.04, 1.0, -0.16), (-0.05, 1.0, -0.10), (-0.45, 0.8, 0.45), v0],
                      [u0, up, up, up, up, up, (0.3, 0.2, 0.9), u0], [0.33, 0.24, 0.235, 0.27, 0.27, 0.27, 0.30, 0.33]))
    # ---- and it cuts, too
    low = dict(g=(0.150, 0.095, -0.235), v=(-0.45, 0.90, 0.0), u=(0.2, 0, 1))

    def held(K):
        def fn(c, run_, f):
            w = run_(np.array(K, float)[:, None], 1)
            m = {k: np.asarray(PORT[k]) * (1 - w) + np.asarray(low[k]) * w for k in low}
            return hold_weapon(c, sk, d, at_chest(c, sk, m["g"]), chest_dir(c, sk, norm(m["v"])), chest_dir(c, sk, m["u"]), 0.33, pole_r=(0.9, -0.7, -0.5), pole_l=(-0.7, 0.0, -1.0))
        return fn
    a2 = act(fig, st, [0, 8, 10, 14, 17, 22, 28, 33],
             hips=[(0, 0, 0), (0.05, -0.07, -0.02), (0.05, -0.07, -0.02), (-0.02, 0.10, -0.03), (-0.05, 0.16, -0.05), (-0.05, 0.15, -0.05), (-0.03, 0.06, -0.01), (0, 0, 0)],
             turn=[(0, 0, 0), (5, 4, -50), (5, 4, -54), (-7, -2, -14), (-10, -5, 34), (-8, -4, 31), (-2, -3, 12), (0, 0, 0)],
             left=[(0,) * 5, (0, 0, 0, 0, -18), (0, 0, 0, 0, -18), (0, 0, 0, 0, 4), (0, 0, 0, 0, 22), (0, 0, 0, 0, 20), (0, 0, 0, 0, 8), (0,) * 5],
             right=[(0,) * 5, (0.02, -0.12, 0, 0, -34), (0.02, -0.12, 0, 0, -36), (0.04, 0.12, 0.09, -4, 0), (-0.01, 0.30, 0, 0, 26), (-0.01, 0.30, 0, 0, 25), (0.03, 0.14, 0.06, 0, 10), (0,) * 5],
             spine=[(3, 0, 0), (0, -22, 0), (0, -25, 0), (6, -6, 0), (7, 17, 0), (6, 15, 0), (4, 5, 0), (3, 0, 0)],
             head=[(-1, 0, 0), (0, 52, 0), (0, 56, 0), (-4, 14, 0), (-4, -26, 0), (-3, -22, 0), (-1, -6, 0), (-1, 0, 0)],
             gun=held([0, 1, 1, 1, 1, 1, 0.6, 0]))
    # ---- skittles
    n = 24
    Q, X, com = thrown(fig, st, n, (1.0, 0.35, 0.5), g=3.6 * 9.81)
    hit = rolled(hold(st, n), Q, X, com, 0, (17, 23))
    hit.rot("Neck", np.stack([buzz(n, 0, 6, -7, 0.14), 0 * np.arange(n), buzz(n, 0, 4.5, 5, 0.18)], -1))
    db = dying(fig, st, 58, 2, (1.49, -0.45, 1.25))
    df = dying(fig, st, 58, 2, (-1.68, 0.38, -0.05))
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "aim": (aim,), "shoot": (shoot, 1), "attack": (a1, 13), "attack2": (a2, 14), "hit": (hit, 3), "death_back": (db,), "death_front": (df,)}



# ================================================================ the one with the good weapon
REST = np.array([0.0, -0.172, 0.018])   # where the shoulder sits under the tube, seen from the grip


def tube(c, sk, d, dirn, out=0.0, kick=0.0, up=(0, 0, 1)):
    """Bazooka on the right shoulder, right hand at the trigger, left hand round the front grip. dirn: where it points (world)."""
    n = len(c)
    k = sk.leg / CANON.leg
    P = c.world(sk)[1]
    b = lambda v: np.broadcast_to(np.asarray(v, float), (n, 3))
    y = norm(b(dirn))
    z = norm(b(up) - np.sum(b(up) * y, -1, keepdims=True) * y)
    W = np.stack([np.cross(y, z), y, z], -1)
    kick = np.broadcast_to(np.asarray(kick, float), (n,))
    seat = P[:, I["RightUpperArm"]] + chest_dir(c, sk, (out, 0.012, 0.082)) * k
    g = seat - np.einsum("fij,j->fi", W, REST * k) - y * kick[:, None]
    c = hold_weapon(c, sk, d, g, y, z, None, pole_r=(0.55, 0.10, -1.0))
    hold_ = g + np.einsum("fij,j->fi", W, np.array([0, 0.245, 0.010]) * k)
    fi = norm(np.einsum("fij,j->fi", W, np.array([0.42, 0.90, 0.05])))
    pa = np.einsum("fij,j->fi", W, np.array([0.90, -0.42, 0.0]))
    pa = norm(pa - np.sum(pa * fi, -1, keepdims=True) * fi)
    R = np.stack([np.cross(fi, pa), fi, pa], -1)
    c.q = anim.ik_limb(sk, c.q, c.p, "LeftArm", hold_ - fi * 0.075 * k - pa * 0.034 * k, b((-0.55, -0.1, -1.0)), q_from_mat(R))
    return anim.spread_twist(c, 0.5)


def made_plastic_soldier_bazooka(sk, d):
    """The tube never leaves the shoulder: that is how he was cast."""
    fig = Figure(sk, d)
    st = fig.still().spine(2, -4, -3).head(0, 4, -5)
    st = tube(st.c, sk, d, chest_dir(st.c, sk, (0.02, 0.985, 0.17)))
    c0 = np.array([0.02, 0.985, 0.17])
    # the tube is heavier than he is: it pulls him over to the right, slowly, until something clacks
    n = 121
    f = np.arange((n - 1) * SUB + 1) / SUB
    idle = hold(st, len(f))
    r = PCH([0, 30, 44, 78, 84, 90, 94, 98, 101, 104, 120], [0, 0, 1.2, 5.6, 5.8, 0, -1.9, 0, 0.7, 0, 0], f)
    idle = carried(fig, turned(idle, quat(0 * f, r, 0.25 * r)))
    idle.p[:, :2] += st.p[0, :2] - idle.p[:1, :2]
    idle.p[:, :2] -= (idle.p[-1:, :2] - idle.p[:1, :2]) * smoothstep(84, 112, f)[:, None]
    idle = Clip(idle.q[::SUB], idle.p[::SUB])
    h = steps(n, [(0, (0, 0, 0)), (12, (1, 12, 0), 2), (17, (2, 24, 1), 3), (46, (0, 10, -3), 3), (70, (-4, 2, -5), 5), (90, (3, 0, 4), 2), (95, (-2, 0, -2), 3), (108, (0, 0, 0), 4)])
    idle.rot("Neck", h * 0.4)
    idle.rot("Head", h * 0.6)
    idle.q[-1], idle.p[-1] = idle.q[0], idle.p[0]
    walk = toddle(fig, st, 48, roll=8, flex=14, shake=1.2)
    run = toddle(fig, st, 17, roll=6, yaw=10, lean=-10, stance=0.32, hop=0.05, knee=8, flex=20, speed=5.0, shake=0.8)

    # ---- flat shot
    A = dict(hips=(0.02, -0.02, -0.030), turn=(0, 0, -20), left=(0.035, 0.17, 0, 0, -2), right=(0.040, -0.18, 0, 0, -36))

    def level(kick):
        def fn(c, run_, f):
            a = np.radians(1.5 + 5 * kick)
            return tube(c, sk, d, np.stack([0 * a, np.cos(a), np.sin(a)], -1), kick=0.045 * kick)
        return fn
    aim_at = lambda n, kick, q=None: act(fig, fig.rest.c, [0, 1], n, spine=(4, 5, -3), head=(4, 13, -4), gun=level(np.zeros(n) + kick), extra=q, **A)

    def nerves(c):
        c.rot("Spine", quiver(len(c), (0.8, 0.7, 0.5), 8))
        return c
    aim = aim_at(61, 0.0, nerves)
    aim.q[-1], aim.p[-1] = aim.q[0], aim.p[0]
    n = 21
    shoot = aim_at(n, np.interp(np.arange(n), [0, 1, 3, 9, 17, 20], [0, 1, 0.8, 0.15, 0, 0]))
    Q, X, com = thrown(fig, aim_at(1, 0.0), n, (1.15, 0.0, -0.14), g=2.6 * 9.81)
    shoot = rolled(shoot, Q, X, com, 1, (15, 20))

    # ---- high shot: he cannot lift the tube any further, so all of him leans back
    T = [0, 7, 9, 14, 22, 24, 26, 30, 36, 44, 51]
    lay = [0.17, 0.10, 0.02, 0.04, 0.24, 0.25, 0.33, 0.27, 0.10, 0.13, 0.17]
    L = lambda a, b, lift=0.0: tuple(x * a + y * (1 - a) + (lift if i == 2 else 0) for i, (x, y) in enumerate(zip(b, (0,) * 5)))
    w = [0, 0.85, 1, 1, 1, 1, 1, 1, 1, 0.45, 0]
    up_l = [0, 0.03, 0, 0, 0, 0, 0, 0, 0, 0.05, 0]
    up_r = [0, 0, 0.02, 0, 0, 0, 0, 0, 0, 0.02, 0]

    def lob(c, run_, f):
        a = PCH(T, lay, f)
        x = PCH(T, [0.02, 0, 0, 0, 0, 0, 0, 0, 0, 0.01, 0.02], f)
        k = np.interp(f, [23, 24, 26, 34], [0, 1, 0.8, 0])
        return tube(c, sk, d, np.stack([x, np.cos(a), np.sin(a)], -1), kick=0.055 * k)
    sp0, sp1, hd0, hd1 = np.array([2, -4, -3.0]), np.array([1, 5, -3.0]), np.array([0, 4, -5.0]), np.array([2, 13, -4.0])
    thr = act(fig, st, T, hips=[tuple(np.array(A["hips"]) * v) for v in w], turn=[(0, 0, -20 * v) for v in w], left=[L(v, A["left"], u) for v, u in zip(w, up_l)],
              right=[L(v, A["right"], u) for v, u in zip(w, up_r)], spine=[tuple(sp0 + (sp1 - sp0) * v) for v in w], head=[tuple(hd0 + (hd1 - hd0) * v) for v in w], gun=lob)
    f = np.arange(len(thr), dtype=float)
    tip = PCH([0, 14, 21, 24, 27, 30, 36, 38.5, 41, 42.5, 44, 51], [0, 0, 11.5, 12.5, 17, 15.5, 0, 2.2, 0, 0.6, 0, 0], f)
    S = fig.points(aim_at(1, 0.0), fig.stand)[0]
    back = np.array([0, S[S[:, 2] < 0.01][:, 1].min(), 0.0])
    thr = turned(thr, quat(tip), back)

    # ---- he has no bayonet, but he has a tube
    a1 = act(fig, st, [0, 8, 10, 13, 16, 21, 27, 34],
             hips=[(0, 0, 0), (0, -0.09, -0.01), (0, -0.10, -0.01), (0, 0.27, -0.065), (0, 0.29, -0.07), (0, 0.25, -0.05), (0, 0.08, -0.01), (0, 0, 0)],
             turn=[(0, 0, 0), (9, 0, -8), (10, 0, -9), (-16, 0, 5), (-18, 0, 6), (-13, 0, 4), (-3, 0, 1), (0, 0, 0)],
             left=[(0,) * 5, (0, 0, 0.05, -8, 0), (0, 0.06, 0.07, -10, 0), (0, 0.42, 0, 0, 0), (0, 0.42, 0, 0, 0), (0, 0.42, 0, 0, 0), (0, 0.16, 0.06, -4, 0), (0,) * 5],
             right=[(0,) * 5, (0, 0, 0, 0, -8), (0, 0, 0, 0, -8), (0, 0, 0, 16, -8), (0, 0, 0, 18, -8), (0, 0, 0, 14, -8), (0, 0, 0, 3, -3), (0,) * 5],
             spine=[(2, -4, -3), (-4, -4, -3), (-5, -4, -3), (9, 0, -3), (10, 0, -3), (8, 0, -3), (3, -3, -3), (2, -4, -3)],
             head=[(0, 4, -5), (3, 8, -5), (3, 8, -5), (-8, 4, -4), (-8, 4, -4), (-6, 4, -4), (-1, 4, -5), (0, 4, -5)],
             gun=lambda c, run_, f: tube(c, sk, d, norm(run_([tuple(chest_dir(st, sk, c0)[0]), (0, 0.95, 0.30), (0, 0.95, 0.32), (0, 0.93, -0.37), (0, 0.92, -0.40), (0, 0.95, -0.30), (0, 0.99, 0.05), tuple(chest_dir(st, sk, c0)[0])], 3))))
    # ---- and a stiff leg
    T = [0, 3, 8, 10, 14, 17, 22, 28, 34]

    def kick(c):
        k = I["RightUpperLeg"]
        a = PCH(T, [0, -3, -24, -27, 60, 64, 40, 8, 0], np.arange(len(c), dtype=float))
        c.q[:, k] = q_mul(q_inv(np.broadcast_to(CQ[I["Hips"]], (len(c), 4))), q_mul(quat(a), np.broadcast_to(CQ[k], (len(c), 4))))
        for b in ("RightLowerLeg", "RightFoot"):
            c.q[:, I[b]] = REST_Q[I[b]]
        return c
    a2 = act(fig, st, T,
             hips=[(0, 0, 0), (-0.075, 0.01, 0.014), (-0.10, 0.02, 0.012), (-0.11, 0.02, 0.014), (-0.11, -0.01, 0.010), (-0.11, -0.02, 0.0), (-0.11, -0.01, 0.010), (-0.09, 0.0, 0.014), (0, 0, 0)],
             turn=[(0, 0, 0), (-1, -11, -4), (-7, -11, -12), (-8, -12, -13), (11, -11, 14), (12, -10, 16), (8, -11, 10), (1, -10, 2), (0, 0, 0)],
             left=[(0,) * 5, (0, 0, 0, 0, -1), (0, 0, 0, 0, -4), (0, 0, 0, 0, -4), (0, 0, 0, 0, 6), (0, 0, 0, 0, 7), (0, 0, 0, 0, 5), (0, 0, 0, 0, 1), (0,) * 5],
             spine=[(2, -4, -3), (2, -4, 3), (4, -5, 4), (4, -5, 4), (-4, -6, 5), (-4, -6, 5), (-2, -5, 4), (1, -4, 1), (2, -4, -3)],
             head=[(0, 4, -5), (0, 6, -5), (1, 14, -5), (1, 14, -5), (6, -8, -4), (6, -9, -4), (4, -5, -4), (0, 2, -5), (0, 4, -5)], extra=kick,
             gun=lambda c, run_, f: tube(c, sk, d, chest_dir(c, sk, c0)))
    n = 24
    Q, X, com = thrown(fig, st, n, (1.0, 0.25, 0.5), g=3.6 * 9.81)
    hit = rolled(hold(st, n), Q, X, com, 0, (17, 23))
    hit.rot("Neck", np.stack([buzz(n, 0, 6, -6, 0.14), 0 * np.arange(n), buzz(n, 0, 4.5, 4, 0.18)], -1))
    db = dying(fig, st, 60, 2, (1.71, 0.77, 1.56), still=2.5)
    df = dying(fig, st, 60, 2, (-1.76, -0.51, -0.60), still=2.5)
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "aim": (aim,), "shoot": (shoot, 1), "throw": (thr, 24), "attack": (a1, 13), "attack2": (a2, 14), "hit": (hit, 3), "death_back": (db,), "death_front": (df,)}


def gaps(fig, clips, reach=(0.20, 0.36)):
    """How far the left palm is from the fore-end it should hold, largest value per clip (m), and where along the barrel it lies."""
    d, sk = fig.d, fig.sk
    _, _, o, Rw = bone_of(d, "Weapon")
    k = sk.leg / CANON.leg
    H = CR[I["RightHand"]]
    out = {}
    for n, c in clips.items():
        Q, P = c.world(sk)
        h = I["RightHand"]
        loc = lambda v: P[:, h] + q_rot(Q[:, h], np.broadcast_to(H.T @ (np.asarray(v, float) - sk.J[h]), (len(c), 3)))
        want, way = loc(o), loc(np.asarray(o) + np.asarray(Rw)[:, 1])
        a = I["LeftHand"]
        L = CR[a]
        palm = P[:, a] + q_rot(Q[:, a], np.broadcast_to([0, 0.075 * k, 0.034 * k], (len(c), 3)))
        way = way - want
        y = np.sum((palm - want) * way, 1)
        g = np.linalg.norm(palm - want - way * np.clip(y, reach[0] * k, reach[1] * k)[:, None], axis=1)
        out[n] = (round(float(g.max()), 3), int(g.argmax()), "%.2f..%.2f" % (y.min(), y.max()))
    return out
