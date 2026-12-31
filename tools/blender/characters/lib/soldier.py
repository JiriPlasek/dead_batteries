"""Things soldiers wear and what can go wrong with them: limbs that swell and stretch, pods that break out, webbing, a helmet.
Pure numpy, positions in metres in the shared rest pose."""
from .common import np, norm, smoothstep
from . import noise as nz, props
from .anim import CR
from .crowd import bw, comp_ids, select
from .part import Part
from .skel import HERO_IDX as HI, HERO_NAMES as HN, HERO_PARENT as HP

FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")


# ---------------------------------------------------------------- the arm
def stretch(parts, J, T, table):
    """Bones that grow: table {bone: (along, across)} factors. Children move along, the skin follows its weights. Changes parts, J, T."""
    A, t, Jn = np.tile(np.eye(3), (len(HN), 1, 1)), np.zeros((len(HN), 3)), {}
    for i, n in enumerate(HN):
        p = HN[HP[i]] if HP[i] >= 0 else None
        j = np.asarray(J[n], float)
        Jn[n] = j.copy() if p is None else Jn[p] + A[HI[p]] @ (j - np.asarray(J[p], float))
        if n in table:
            a, c = table[n]
            y = CR[i][:, 1]
            A[i] = c * np.eye(3) + (a - c) * np.outer(y, y)
        t[i] = Jn[n] - A[i] @ j
    for q in parts:
        q.co = np.einsum("nb,bij,nj->ni", q.W, A, q.co) + q.W @ t
    for n in T:
        T[n] = A[HI[n]] @ np.asarray(T[n], float) + t[HI[n]]
    J.update(Jn)


def along(Q, a, b):
    """Position of points along a bone (0..1) and their offset from it."""
    d = b - a
    s = (Q - a) @ d / (d @ d)
    return s, Q - a - s[:, None] * d


def rotten_arm(parts, J, T, side="Right"):
    """Forearm like a club, hand too large, fingers far too long. parts: the body first, then sleeves."""
    s = side
    tab = {s + "Hand": (1.22, 1.40)}
    for f in FINGERS:
        for k, g, c in (("Metacarpal", 1.15, 1.35), ("Proximal", 1.50, 1.42), ("Intermediate", 1.55, 1.30), ("Distal", 2.3, 0.95)):
            n = s + f + k
            if n in HI:
                tab[n] = (g * (0.88 if f == "Thumb" else 1.0), c)
    stretch(parts, J, T, tab)
    U, E, W = (np.asarray(J[s + k], float) for k in ("UpperArm", "LowerArm", "Hand"))
    for b in parts:
        w = bw(b, s + "LowerArm", s + "UpperArm", s + "Hand", s + "Shoulder")
        x, v = along(b.co, E, W)
        f = (0.35 + 0.75 * np.exp(-((x - 0.50) / 0.30) ** 2)) * smoothstep(-0.20, 0.15, x) * smoothstep(1.15, 0.90, x)
        xu, vu = along(b.co, U, E)
        fu = 0.36 * smoothstep(0.0, 0.75, xu) * smoothstep(1.25, 0.95, xu)
        k = bw(b, s + "LowerArm", s + "Hand") / np.maximum(w, 1e-6)
        b.co = b.co + (w * k * f)[:, None] * v + (w * (1 - k) * fu)[:, None] * vu


def lumps(b, m, amp=0.006, freq=34.0, seed=3):
    """Glands under the skin where m > 0."""
    n = b.vnormals()
    h = smoothstep(0.80, 0.10, nz.worley(b.co, freq, seed)[0]) + 0.8 * nz.fbm(b.co, freq * 0.45, 3, 0.5, seed + 1)
    b.co = b.co + n * (m * amp * h)[:, None]


# ---------------------------------------------------------------- pods
def pod(c, n, r, tall=1.25, sides=7, sink=0.30, seed=0, fine=False):
    """Egg that sticks out of the skin at c, points along n. extra podh: height 0 (skin) .. 1 (tip), podr: its radius."""
    rng = np.random.default_rng(seed)
    n = norm(np.asarray(n, float))
    x = norm(np.cross(n, [0.3, 0.9, 0.2]) if abs(n[1]) < 0.8 else np.cross(n, [1, 0, 0.2]))
    y = np.cross(n, x)
    rows = ((-sink, 0.97), (0.36, 0.95), (0.80, 0.62)) if sides > 5 else ((-sink, 0.97), (0.55, 0.84))  # height, radius
    a = np.arange(sides) / sides * 2 * np.pi
    if fine:  # the same egg, round
        return _egg(c, n, x, y, r, tall, sides, sink, rows, rng, seed)
    P, h = [], []
    for i, (e, q) in enumerate(rows):
        ph = a + (i % 2) * np.pi / sides
        P.append(c + r * (q * (np.cos(ph)[:, None] * x + np.sin(ph)[:, None] * y) * (1 + 0.06 * rng.standard_normal(sides))[:, None] + tall * e * n))
        h.append(np.full(sides, max(e, 0.0)))
    co = np.concatenate(P + [(c + r * tall * (n + 0.10 * rng.standard_normal() * x + 0.10 * rng.standard_normal() * y))[None]])
    f = []
    for i in range(len(rows) - 1):
        for j in range(sides):
            k = (j + 1) % sides
            A_, B_, C_, D_ = i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j
            f += [[A_, B_, D_], [B_, C_, D_]] if i % 2 == 0 else [[A_, B_, C_], [A_, C_, D_]]
    top, last = len(co) - 1, (len(rows) - 1) * sides
    f += [[last + j, last + (j + 1) % sides, top] for j in range(sides)]
    p = props.part("pods", co, f, "UpperChest", (0.45, 0.62, 0.22))
    if np.sum(p.vnormals() * (co - c)) < 0:
        p = props.flip(p)
    p.extra["podh"] = np.concatenate(h + [[1.0]])
    p.extra["podr"] = np.full(len(co), r)
    return p


def _egg(c, n, x, y, r, tall, sides, sink, rows, rng, seed, N=40, M=18):
    k = np.stack([1 + 0.06 * rng.standard_normal(sides) for _ in rows])
    tip = tall * (n + 0.10 * rng.standard_normal() * x + 0.10 * rng.standard_normal() * y)
    e = np.array([w[0] for w in rows] + [1.0])
    q = np.array([w[1] for w in rows] + [0.0])
    th = np.linspace(np.arccos(np.clip(-sink, -1, 1)), 0, M)
    H, a = np.cos(th), np.arange(N) / N * 2 * np.pi
    rad = np.sqrt(np.clip(1 - H ** 2, 0, 1)) ** 0.85
    P = []
    for i in range(M):
        m = np.interp(H[i], e[:-1], np.arange(len(rows)))
        j = min(int(m), len(rows) - 2)
        kk = np.interp(a, np.arange(sides + 1) / sides * 2 * np.pi, np.r_[k[j], k[j][0]]) * (1 - m + j) + np.interp(a, np.arange(sides + 1) / sides * 2 * np.pi, np.r_[k[j + 1], k[j + 1][0]]) * (m - j)
        top = tip * H[i] if H[i] > 0 else tall * H[i] * n
        P.append(c + r * (rad[i] * kk[:, None] * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * 1.02 + top))
    g = props.grid("pods", np.array(P), True, "UpperChest", (0.45, 0.62, 0.22))
    if np.sum(g.vnormals() * (g.co - c)) < 0:
        g = props.flip(g)
    d = norm(g.co - c)
    g.co = g.co + d * (r * 0.045 * nz.fbm(g.co / r, 1.6, 3, 0.5, 71 + seed))[:, None]
    g.extra["podh"] = np.repeat(np.clip(H, 0, 1), N)
    g.extra["podr"] = np.full(len(g.co), r)
    return g


def pods(b, items, seed=0, up=(0, 0, 0), at=None, fine=False):
    """items: (point near the skin, radius, height, sides). The skin of b swells round every egg; the eggs go to the nearest place
    of it. Returns (Part, [(centre, normal, r)])."""
    if at is not None:  # once more in the same places
        return props.merge("pods", *[pod(p0 + n * r * 0.18, n, r, i[2], i[3], seed=seed + k, fine=fine) for k, (i, (p0, n, r)) in enumerate(zip(items, at))]), at
    from scipy.spatial import cKDTree
    tree, vn = cKDTree(b.co), b.vnormals()
    out, at, rise = [], [], np.zeros(len(b.co))
    for i, (c, r, tall, sides) in enumerate(items):
        k = tree.query(np.asarray(c, float), k=24)[1]
        n = norm(vn[k].mean(0) + np.asarray(up, float))
        p0 = b.co[k[0]].copy()
        d = np.linalg.norm(b.co - p0, axis=1) / r
        rise = np.maximum(rise, 0.42 * r * smoothstep(1.95, 0.95, d))
        q = pod(p0 + n * r * 0.18, n, r, tall, sides, seed=seed + i)
        w = b.W[k[:8]].mean(0)
        q.W = np.tile(w / w.sum(), (len(q.co), 1))
        out.append(q)
        at.append((p0, n, r))
    b.co = b.co + vn * rise[:, None]
    b.extra["swollen"] = rise
    return props.merge("pods", *out), at


# ---------------------------------------------------------------- helmet
def helmet(h, grow=1.10, shift=(0, 0, 0), pitch=0.0, roll=0.0, sides=14):
    """M1 helmet with net, a size too large. Changes h in place, returns (light shell, loose chin strap, pivot)."""
    k = comp_ids(h)
    size = np.bincount(k)
    cx = np.array([0.0, 0.5 * (h.co[:, 1][k == 0].min() + h.co[:, 1][k == 0].max()), h.co[:, 2][k == 0].min()])
    a, b = np.radians(pitch), np.radians(roll)
    Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    R = Rx @ Ry
    out = lambda Q: (Q - cx) @ (R * grow).T + cx + np.asarray(shift, float)
    body = select(h, vmask=np.isin(k, (0, 1)))
    o = cx + [0, 0, 0.012]
    t = np.arange(sides) / sides * 2 * np.pi
    rows = []
    az = np.arctan2(body.co[:, 0], body.co[:, 1] - cx[1])
    edge = np.array([body.co[np.abs((az - x + np.pi) % (2 * np.pi) - np.pi) < np.pi / sides][:, 2].min() for x in t])
    flat = np.stack([np.sin(t), np.cos(t), 0 * t], -1)
    r0 = props._ray([body], o - [0, 0, 0.008], flat)
    lip = np.stack([flat[:, 0] * r0, flat[:, 1] * r0 + cx[1], edge], -1)
    rows.append(lip * [0.90, 1, 1] + (cx - lip) * [0, 0.10, 0] + [0, 0, 0.010])
    rows.append(lip)
    for e in (7, 24, 44, 66):
        d = np.stack([np.sin(t) * np.cos(np.radians(e)), np.cos(t) * np.cos(np.radians(e)), np.full(sides, np.sin(np.radians(e)))], -1)
        rows.append(o + d * props._ray([body], o, d)[:, None])
    top = o + [0, 0, props._ray([body], o, np.array([[0, 0, 1.0]]))[0]]
    co = np.concatenate(rows + [top[None]])
    f, n = [], sides
    for i in range(len(rows) - 1):
        for j in range(n):
            q = (j + 1) % n
            f.append([i * n + j, i * n + q, (i + 1) * n + q, (i + 1) * n + j])
    m = (len(rows) - 1) * n
    f += [[m + j, m + (j + 1) % n, len(co) - 1] for j in range(n)]
    low = props.part("helmet", co, f, "Head", (0.2, 0.22, 0.13))
    c0 = low.fcenters()
    if np.sum((c0 - o) * low.vnormals()[low.lv[low.ls]]) < 0:
        low = props.flip(low)
    low.co, h.co = out(low.co), out(h.co)
    return low, out, cx + np.asarray(shift, float)


def dangling(name, start, end, width, out, n=5, bulge=0.02, bone="Head", twist=60.0, color=(0.2, 0.2, 0.12)):
    """Strap that hangs loose from start to end. out: which way its flat side looks."""
    x = np.linspace(0, 1, n)[:, None]
    c = np.asarray(start, float) * (1 - x) + np.asarray(end, float) * x + np.asarray(out, float) * bulge * np.sin(np.pi * x)
    d = norm(np.gradient(c, axis=0))
    s = norm(np.cross(d, np.asarray(out, float)))
    o = np.cross(s, d)
    t = np.radians(twist) * x ** 2
    s = s * np.cos(t) + o * np.sin(t)
    g = props.grid(name, np.array([c - s * width / 2, c + s * width / 2]), False, bone, color)
    if np.sum(g.vnormals() @ np.asarray(out, float)) < 0:
        g = props.flip(g)
    return g
