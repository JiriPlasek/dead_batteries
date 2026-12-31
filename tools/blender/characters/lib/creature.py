"""Bodies that no human generator makes: joints of the common skeleton in other proportions, small sculpting helpers,
and skin weights grown over the finished surface. Pure numpy."""
from .common import np, norm, smoothstep
from . import anim, skel
from .anim import CJ, CR, CT, I, N, NB, PAR
from .part import Part
from .sdf import Shape, chain, ellipsoid

SIDES = (("Left", -1), ("Right", 1))
V = lambda *a: np.array(a, float)


def _f(k, table, side):
    v = table.get(side + k if side else k, table.get(k, 1.0))
    return np.asarray(v, float) * np.ones(3)


def rig(scale, at=None, tips=None, hips=(0, 0, 0.9)):
    """Joints with the rest directions of the common skeleton. scale: {bone: factor (or x, y, z)} on the step from the parent
    to that bone; names without a side count for both. at: {bone: position} fixes a joint outright (children follow).
    tips: the same factors for the ends of the last bones. Returns J, T."""
    at, tips = at or {}, tips or {}
    J = {}
    for i, n in enumerate(N):
        if PAR[i] < 0:
            J[n] = np.zeros(3)
            continue
        s = "Left" if n.startswith("Left") else "Right" if n.startswith("Right") else ""
        k = n[len(s):]
        if n == "Hips":
            J[n] = np.asarray(hips, float).copy()
        elif n in at:
            J[n] = np.asarray(at[n], float)
        elif s and k in at:
            J[n] = np.asarray(at[k], float) * [-1 if s == "Left" else 1, 1, 1]
        else:
            J[n] = J[N[PAR[i]]] + (CJ[i] - CJ[PAR[i]]) * _f(k, scale, s)
    T = {}
    for n, p in CT.items():
        s = "Left" if n.startswith("Left") else "Right" if n.startswith("Right") else ""
        T[n] = J[n] + (p - CJ[I[n]]) * _f(n[len(s):], tips, s)
    return J, T


def frame_of(n):
    """Rest axes of a bone as columns."""
    return CR[I[n]]


def pair(make):
    """[make('Left', -1), make('Right', 1)] flattened: things that exist on both sides."""
    out = []
    for s, m in SIDES:
        r = make(s, m)
        out += r if isinstance(r, list) else [r]
    return out


def hit(field, o, d, far=0.6, n=240):
    """First place on the way from `o` (inside) along `d` where the field turns positive."""
    o, d = np.asarray(o, float), norm(np.asarray(d, float))
    t = np.linspace(0, far, n)
    v = field(o + t[:, None] * d)
    k = np.nonzero((v[1:] > 0) & (v[:-1] <= 0))[0]
    if not len(k):
        return o + d * far
    a, b = t[k[0]], t[k[0] + 1]
    for _ in range(30):
        m = 0.5 * (a + b)
        if field((o + m * d)[None])[0] > 0:
            b = m
        else:
            a = m
    return o + d * 0.5 * (a + b)


def onto(field, P, steps=12):
    """Points pulled onto the surface of a field."""
    from .sdf import gradient
    P = np.array(P, float)
    for _ in range(steps):
        g = gradient(field, P)
        P -= np.clip(field(P)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), 0.05), -0.02, 0.02)
    return P


def displaced(shape, fn, room=0.012):
    """shape with fn(P) metres added on top of its surface."""
    def f(P):
        d = shape(P)
        m = np.abs(d) < room * 3
        if m.any():
            d = d.copy()
            d[m] -= fn(P[m]) * smoothstep(room * 3, room * 1.5, np.abs(d[m]))
        return d
    return Shape(f, shape.lo - room, shape.hi + room, shape.m)


def limb(pts, radii, k=0.0):
    """Tapering tube through points, radius per point, rounded in between by a spline."""
    from scipy.interpolate import PchipInterpolator
    pts, radii = np.asarray(pts, float), np.asarray(radii, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    m = max(6, int(t[-1] / 0.03))
    u = np.unique(np.r_[np.linspace(0, t[-1], m)])
    P, R = PchipInterpolator(t, pts)(u), PchipInterpolator(t, radii)(u)
    ax = np.gradient(P, axis=0)
    seg = [(P[i], P[i + 1], R[i], R[i + 1]) for i in range(len(P) - 1)]
    lo, hi = (P - R[:, None]).min(0), (P + R[:, None]).max(0)

    def f(Q):
        d = np.full(len(Q), 9.0)
        for a, b, ra, rb in seg:
            e = b - a
            s = np.clip((Q - a) @ e / (e @ e), 0, 1)
            d = np.minimum(d, np.linalg.norm(Q - a - s[:, None] * e, axis=1) - (ra + (rb - ra) * s))
        return d
    return Shape(f, lo, hi, 0.05)


# ---------------------------------------------------------------- weights
def bone_segments(J, T):
    """Line segments that stand for each bone: (bone, a, b)."""
    out = []
    kids = {}
    for i, n in enumerate(N):
        if PAR[i] >= 0:
            kids.setdefault(N[PAR[i]], []).append(n)
    for n in N:
        if n == "Root" or n.endswith("Eye"):
            continue
        ks = [k for k in kids.get(n, []) if not k.endswith("Eye") and k != "Jaw"]
        for k in ks:
            out.append((n, J[n], J[k]))
        if n in T and not ks:
            out.append((n, J[n], np.asarray(T[n], float)))
    return out


def grow(p, J, T, spread=0.022, radius=None, fixed=None, split=None, small=0.4, lying=None):
    """Weights (n, 56) for a sculpted body. Every vertex first belongs to the nearest bone (distance divided by the
    thickness `radius` of that bone), then the borders melt along the surface over about `spread` metres; around fingers and
    toes only `small` of that. fixed: {bone: mask} hard assignments that stay. split: fn(co, label) -> label for corrections."""
    from scipy.sparse import coo_matrix, diags
    radius = radius or {}
    rad = lambda n: radius.get(n, radius.get(n.replace("Left", "").replace("Right", ""), 0.04))
    co = p.co
    D = np.full((len(co), NB), 99.0)
    for n, a, b in bone_segments(J, T):
        e = b - a
        s = np.clip((co - a) @ e / max(e @ e, 1e-12), 0, 1)
        D[:, I[n]] = np.minimum(D[:, I[n]], np.linalg.norm(co - a - s[:, None] * e, axis=1) / rad(n))
    lab = D.argmin(1)
    # the trunk is divided by height, bones there stand one on top of the other
    tr = [I[n] for n in ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head")]
    m = np.isin(lab, tr)
    z = np.array([J[n][2] for n in ("Spine", "Chest", "UpperChest", "Neck", "Head")])
    lean = np.array([0.0, 0.0, 0.0, 0.25, 0.25])  # the neck joints are cut a little lower in front
    h = np.stack([co[:, 2] - z[i] + lean[i] * (co[:, 1] - J["Neck"][1]) for i in range(5)], -1)
    lab = np.where(m, np.array(tr)[(h > 0).sum(1)], lab)
    if split is not None:
        lab = split(co, lab)
    if fixed:
        for n, k in fixed.items():
            lab = np.where(k, I[n], lab)
    W = np.zeros((len(co), NB), np.float32)
    W[np.arange(len(co)), lab] = 1
    nxt = np.arange(len(p.lv)) + 1
    nxt[p.ls + p.lt - 1] = p.ls
    a, b = p.lv, p.lv[nxt]
    A = coo_matrix((np.ones(2 * len(a), np.float32), (np.r_[a, b], np.r_[b, a])), shape=(len(co),) * 2).tocsr()
    A.data[:] = 1
    A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)).astype(np.float32) @ A
    step = np.median(np.linalg.norm(co[a] - co[b], axis=1))
    tiny = np.array([any(x in n for x in ("Thumb", "Index", "Middle", "Ring", "Little", "Toes")) for n in N])
    mob = np.where(tiny[lab], small, 1.0).astype(np.float32)
    for _ in range(3):
        mob = np.asarray(A @ mob)
    hold = np.zeros(len(co), bool)
    if fixed and lying is None:
        for n, k in fixed.items():
            hold |= k
    n = int(np.ceil((spread / step) ** 2 * 1.3))
    k = (mob * 0.9)[:, None]
    used = np.nonzero(W.any(0))[0]
    X = W[:, used]
    X0 = X.copy()
    for _ in range(n):
        X = X + k * (A @ X - X)
        if hold.any():
            X[hold] = X0[hold]
    W[:] = 0
    W[:, used] = X
    W[W < 0.015] = 0
    W = W.astype(float)
    p.W = heels(co, W / W.sum(1, keepdims=True), J)
    return p


def heels(co, W, J):
    """The heel lies behind the ankle, nearest to the end of the shin, but it is a piece of the foot."""
    W = W.copy()
    for s in ("Left", "Right"):
        a, leg, foot = np.asarray(J[s + "Foot"], float), I[s + "LowerLeg"], I[s + "Foot"]
        h = a[2]
        t = smoothstep(0.55, -0.35, (co[:, 2] - h) / h) * (np.linalg.norm(co[:, :2] - a[:2], axis=1) < 3.5 * h) * (W[:, leg] > 0)
        both = W[:, leg] + W[:, foot]
        f = np.maximum(W[:, foot], t * both)
        W[:, leg], W[:, foot] = both - f, f
    return W


def rigid(p, bone):
    p.W = np.zeros((len(p.co), NB))
    p.W[:, I[bone]] = 1
    return p
