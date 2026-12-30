"""Modelled accessories for the playable people: cap, collars, spectacles, chains, lanyard, apron. Pure numpy."""
from .common import np, norm, frame, smoothstep
from . import props, skel
from .part import Part
from .props import copy_weights, flip, grid, merge, move, part, strap, tube


def outward(p, centre):
    """Faces turned away from a point (or axis point) inside."""
    c0 = p.fcenters() - np.asarray(centre, float)
    return flip(p) if np.mean(np.sum(c0 * p.vnormals()[p.lv[p.ls]], -1)) < 0 else p


def smooth_ring(r, k=2):
    for _ in range(k):
        r = 0.25 * np.roll(r, 1, 0) + 0.5 * r + 0.25 * np.roll(r, -1, 0)
    return r


# ---------------------------------------------------------------- headgear
def trucker_cap(fit, sides=26, visor=0.070, tilt=7.0, crown=0.024, name="cap"):
    """Mesh-back cap with a stiff printed front. extra: cu around (-1..1, 0 = front middle), ch 0 band .. 1 button, cv 1 on the visor, cin 1 inside."""
    c, a, b, top = fit
    t = np.arange(sides) / sides * 2 * np.pi  # 0 = right, 90 = front
    ct, st = np.cos(t), np.sin(t)
    a, b = a * 1.045 + 0.002, b * 1.035 + 0.002
    H = top - c[2] + crown
    front = smoothstep(0.15, 0.85, st)
    prof = [(0.0, 1.0), (0.16, 1.02), (0.36, 1.015), (0.56, 0.96), (0.74, 0.845), (0.88, 0.66), (0.965, 0.40), (1.0, 0.13)]
    rows, ex_h = [], []
    for h, s in prof:
        k = s + 0.085 * front * np.interp(h, [0, 0.3, 0.62, 0.85, 1.0], [0, 0.25, 0.9, 1.0, 0.2])
        z = H * h + 0.016 * front * np.interp(h, [0, 0.4, 0.8, 1], [0, 0.5, 1, 0.3])
        rows.append(np.stack([a * k * ct, b * k * st, z], -1))
        ex_h.append(np.full(sides, h))
    P = np.array(rows)
    dome = outward(grid(name, P, True, "Head", cap1=True), [0, 0, 0.03])
    ang = (np.arctan2(ct, st) / np.pi)
    dome.extra = {"cu": np.concatenate([np.tile(ang, len(prof)), [0]]), "ch": np.concatenate([np.concatenate(ex_h), [1]]), "cv": np.zeros(len(dome.co)), "cin": np.zeros(len(dome.co))}
    I = P[:4].copy()
    I[..., :2] *= 0.965
    I[0, :, :2] *= 1.02
    inner = flip(outward(grid(name, I, True, "Head"), [0, 0, 0.03]))
    inner.extra = {"cu": np.tile(ang, 4), "ch": np.repeat([0, .16, .36, .56], sides), "cv": np.zeros(len(inner.co)), "cin": np.ones(len(inner.co))}
    lip = np.stack([I[0], P[0]])
    lp = grid(name, lip, True, "Head")
    if lp.vnormals()[:, 2].mean() > 0:
        lp = flip(lp)
    lp.extra = {"cu": np.tile(ang, 2), "ch": np.zeros(2 * sides), "cv": np.zeros(2 * sides), "cin": np.ones(2 * sides)}
    # visor
    nu, nv = 15, 5
    u = np.linspace(-1, 1, nu)
    th = np.pi / 2 - u * np.radians(66)
    rows = []
    for k, v in enumerate(np.linspace(0, 1, nv)):
        L = visor * (1 - 0.16 * u ** 2 - 0.55 * np.abs(u) ** 7) * v
        x = a * 1.005 * np.cos(th) * (1 + 0.06 * v)
        y = b * 1.005 * np.sin(th) + L * (0.35 + 0.65 * np.cos(u * 1.15))
        z = 0.004 - 0.017 * np.abs(u) ** 2.0 * (0.35 + 0.65 * v) - 0.010 * v
        rows.append(np.stack([x, y, z], -1))
    V = np.array(rows)
    up = grid(name, V, False, "Head")
    up = up if up.vnormals()[:, 2].mean() > 0 else flip(up)
    W = V.copy()
    W[..., 2] -= 0.0030
    dn = grid(name, W, False, "Head")
    dn = dn if dn.vnormals()[:, 2].mean() < 0 else flip(dn)
    e0 = np.concatenate([V[:, 0], V[-1, 1:-1], V[::-1, -1]])
    e1 = np.concatenate([W[:, 0], W[-1, 1:-1], W[::-1, -1]])
    ed = outward(grid(name, np.stack([e0, e1]), False, "Head"), [0, b * 0.8, 0])
    for q, inn in ((up, 0), (dn, 1), (ed, 0)):
        n = len(q.co)
        q.extra = {"cu": q.co[:, 0] / a, "ch": (q.co[:, 1] - b * 0.4) / 0.1, "cv": np.ones(n), "cin": np.full(n, inn)}
    btn = tube(name, np.array([[0, 0, H + 0.001], [0, 0, H + 0.005]]), [0.0085, 0.006], 8, "Head")
    btn.extra = {"cu": np.zeros(len(btn.co)), "ch": np.ones(len(btn.co)), "cv": np.zeros(len(btn.co)), "cin": np.zeros(len(btn.co))}
    q = merge(name, dome, inner, lp, up, dn, ed, btn)
    r = np.radians(tilt)
    R = np.array([[1, 0, 0], [0, np.cos(r), -np.sin(r)], [0, np.sin(r), np.cos(r)]])
    return move(q, R, c)


# ---------------------------------------------------------------- collars
def neck_edge(p, J, r0=0.05, r1=0.16, n=36):
    """Points of a garment's neck opening, ordered by angle around the neck (0 = front, + towards the character's right)."""
    from .cloth import boundary
    b = p.co[boundary(p)]
    c = J["Neck"]
    d = b - c
    k = (np.hypot(d[:, 0], d[:, 1]) < r1) & (np.abs(d[:, 2]) < 0.14)
    return b[k], np.arctan2(d[k][:, 0], d[k][:, 1])


def stand_collar(p, J, open_=38, height=0.045, lean=0.10, thick=0.010, gap=0.002, n=30, name="collar", rise=0.0, clear=None):
    """Padded stand-up collar on the neck opening of a garment. open_: half opening in front (degrees). extra: ku -1..1 around, kv 0..1 up, kin inside."""
    E, an = neck_edge(p, J)
    c = np.asarray(J["Neck"], float)
    A = np.radians(np.linspace(open_, 360 - open_, n))
    A = (A + np.pi) % (2 * np.pi) - np.pi
    base = []
    for t in A:
        w = np.exp(-(((an - t + np.pi) % (2 * np.pi) - np.pi) / 0.16) ** 2) + 1e-9
        base.append((E * w[:, None]).sum(0) / w.sum())
    base = np.array(base)
    for _ in range(3):
        base[1:-1] = 0.25 * base[:-2] + 0.5 * base[1:-1] + 0.25 * base[2:]
    d = base - c
    d[:, 2] = 0
    d = norm(d)
    if clear is not None:  # stay outside of hair, neck, inner collar
        r = np.sum((base - c) * d, -1)
        base = base + d * np.maximum(clear - r, 0)[:, None]
    up = np.array([0, 0, 1.0])
    prof = [(gap + thick, -0.006), (gap + thick * 1.15, 0.35 * height), (gap + thick * 1.05, 0.75 * height), (gap + thick * 0.75, height), (gap + 0.2 * thick, height), (gap, 0.72 * height), (gap, 0.0)]
    P = np.array([base + d * (o + lean * h)[..., None] + up * (h + rise * np.cos(A) * -0.5)[..., None] for o, h in ((np.float64(o), np.float64(h)) for o, h in prof)])
    q = outward(grid(name, P, False, "Neck"), c + [0, 0, height / 2])
    m = np.sum((q.fcenters() - c) * q.vnormals()[q.lv[q.ls]], -1)
    q.extra = {"ku": np.tile(np.linspace(-1, 1, n), len(prof)), "kv": np.repeat([0, .35, .75, 1, 1, .72, 0], n), "kin": np.repeat([0, 0, 0, 0.3, 0.7, 1, 1], n).astype(float)}
    # closed ends
    ends = []
    for k in (0, n - 1):
        ring = P[:, k]
        co = np.concatenate([ring, ring.mean(0, keepdims=True)])
        f = [(i, i + 1, len(ring)) for i in range(len(ring) - 1)] + [(len(ring) - 1, 0, len(ring))]
        e = part(name, co, f, "Neck")
        ax = P[:, k].mean(0) - P[:, 1 if k == 0 else n - 2].mean(0)
        if np.mean(e.vnormals() @ ax) < 0:
            e = flip(e)
        e.extra = {"ku": np.full(len(co), -1.0 if k == 0 else 1.0), "kv": np.append([0, .35, .75, 1, 1, .72, 0], 0.5), "kin": np.zeros(len(co))}
        ends.append(e)
    q = merge(name, q, *ends)
    return copy_weights(q, [p], k=6)


def clerical_collar(parts, J, centre=None, normal=(0, 0.38, 1.0), height=0.030, n=30, offset=0.0025, tab=0.020):
    """Black band around the neck; the white tab shows in front. extra: ku angle -1..1 (0 = front), kv 0..1 up."""
    c = np.asarray(centre if centre is not None else J["Neck"] + np.array([0, 0.012, 0.045]), float)
    _, (mid, d, along, N) = strap("collar", parts, c, normal, width=0.020, offset=offset, n=n, hull=True)
    pr = [(-0.5, 0.0), (-0.45, 0.0022), (0.45, 0.0022), (0.5, 0.0), (0.42, -0.0025)]
    P = np.array([mid + N * height * a + d * o for a, o in pr])
    q = outward(grid("collar", P, True, "Neck"), c)
    t = np.arange(n) / n * 2
    t = np.where(t > 1, t - 2, t)
    q.extra = {"ku": np.tile(t, len(pr)), "kv": np.repeat([0, 0.08, 0.92, 1.0, 1.0], n)}
    return copy_weights(q, parts, k=6), (mid, d, N)


# ---------------------------------------------------------------- spectacles
def _lens(shape, w, h, n):
    a = np.arange(n) / n * 2 * np.pi
    c, s = np.cos(a), np.sin(a)
    if shape == "round":
        x, z = w * c, h * s
    elif shape == "square":
        k = 3.4
        x, z = w * np.sign(c) * np.abs(c) ** (2 / k), h * np.sign(s) * np.abs(s) ** (2 / k)
        x = x * (1 + 0.05 * z / h)
    elif shape == "cat":
        k = 2.5
        x, z = w * np.sign(c) * np.abs(c) ** (2 / k), h * np.sign(s) * np.abs(s) ** (2 / k)
        z = z + 0.30 * h * smoothstep(0.1, 1.0, x / w) * smoothstep(-0.6, 0.6, z / h)
        x = x * (1 + 0.08 * smoothstep(0, 1, z / h))
    else:  # oversized 80s
        k = 2.8
        x, z = w * np.sign(c) * np.abs(c) ** (2 / k), h * np.sign(s) * np.abs(s) ** (2 / k)
        x = x * (1 - 0.10 * smoothstep(0.2, -1, z / h))
    return x, z


def spectacles(body, M, J, shape="square", w=0.0245, h=0.0185, t=0.0021, depth=0.0030, out=0.017, down=0.003, bridge=0.0045, n=16, slide=0.0, spread=0.0, name="glasses"):
    """Frames without lenses, sitting on the nose and over the ears. extra gt: 0 rim, 1 temple, 2 bridge; ga: angle on the rim."""
    e = np.array([0, M["ey"], M["ez"]])
    dx = 0.5 * (abs(M["eye"]["L"][0]) + abs(M["eye"]["R"][0])) + spread
    y0 = max(M["ey"] + out, M["mouth"][1] - 0.05)
    ps = []
    tilt = np.radians(7)

    def lens():
        x, z = _lens(shape, w, h, n)
        k = smoothstep(0.15, 1.0, -x / w) * smoothstep(-0.10, -1.0, z / h)  # cut away beside the nose
        return x + 0.26 * w * k, z + 0.10 * h * k
    # as far forward as the cheeks and the nose want it
    x, z = lens()
    for _ in range(2):
        need = []
        for s in (-1, 1):
            X, Z = s * dx + s * x, e[2] - down - slide + z
            Y = front_depth([body], X, Z)
            need.append(np.nanmax(Y + 0.0022 - (y0 - slide * 0.35 - 4.5 * np.maximum(x + 0.004, 0) ** 2 + np.sin(tilt) * z)))
        y0 += float(np.clip(max(need), 0, 0.012))
    print("  spectacles %.1f mm in front of the eyes, still %.1f mm short" % ((y0 - M["ey"]) * 1000, max(0, max(need)) * 1000))
    for s in (-1, 1):
        x, z = lens()
        c = np.array([s * dx, y0 - slide * 0.35, e[2] - down - slide])
        yb = -4.5 * np.maximum(x + 0.004, 0) ** 2 * 1.0
        ring = c + np.stack([s * x, yb + np.sin(tilt) * z, z], -1)
        rad = norm(np.stack([s * x / w ** 2, 0 * x, z / h ** 2], -1))
        f = np.array([0, 1.0, 0])
        P = np.array([ring + rad * t * a + f * depth * b for a, b in ((-0.5, 0.5), (0.5, 0.5), (0.5, -0.5), (-0.5, -0.5), (-0.5, 0.5))])[:4]
        P = np.concatenate([P, P[:1]])
        g = grid(name, P, True, "Head")
        cc = np.concatenate([np.repeat(ring[None], 5, 0).reshape(-1, 3)])
        if np.mean(np.sum((g.fcenters() - np.tile(ring, (4, 1))) * g.vnormals()[g.lv[g.ls]], -1)) < 0:
            g = flip(g)
        g.extra = {"gt": np.zeros(len(g.co)), "ga": np.tile(np.arange(n) / n, 5)}
        ps.append(g)
        hinge = c + np.array([s * w * 1.02, -4.5 * w * w, h * 0.45])
        E = M["earR"] if s > 0 else M["earL"]
        ear = np.array([s * (abs(E["c"][0]) - 0.004), E["front"] - 0.012, E["top"] - 0.004])
        q = body.co[(np.abs(body.co[:, 2] - ear[2]) < 0.012) & (body.co[:, 0] * s > 0) & (np.abs(body.co[:, 1] - 0.5 * (hinge[1] + ear[1])) < 0.02)]
        sidew = np.abs(q[:, 0]).max() + 0.003 if len(q) else abs(ear[0])
        path = np.array([hinge, [s * max(abs(hinge[0]) + 0.003, sidew), 0.55 * hinge[1] + 0.45 * ear[1], 0.5 * (hinge[2] + ear[2])], ear, ear + [s * -0.002, -0.022, -0.010], ear + [s * -0.004, -0.032, -0.030]])
        a = tube(name, path, [t * 0.85, t * 0.75, t * 0.75, t * 0.85, t * 0.7], 4, "Head", up=(0, 0, 1))
        a.extra = {"gt": np.ones(len(a.co)), "ga": np.zeros(len(a.co))}
        ps.append(a)
    ix = dx - w
    c = np.array([0, y0 - slide * 0.35, e[2] - down - slide + h * 0.28])
    path = np.array([[-ix, c[1], c[2]], [-ix * 0.45, c[1] + 0.002, c[2] + bridge], [ix * 0.45, c[1] + 0.002, c[2] + bridge], [ix, c[1], c[2]]])
    a = tube(name, path, t * 0.75, 5, "Head", up=(0, 0, 1))
    a.extra = {"gt": np.full(len(a.co), 2.0), "ga": np.zeros(len(a.co))}
    ps.append(a)
    return merge(name, *ps)


# ---------------------------------------------------------------- around the neck
def loop_path(parts, J, back=0.03, front=-0.30, offset=0.005, n=40, hull=True, x=0.0):
    """Where a necklace or lanyard lies: a tilted plane through the nape and the chest cuts the clothes. back/front: heights relative to the neck joint."""
    c = np.asarray(J["Neck"], float)
    yb, yf = c[1] - 0.07, c[1] + 0.13
    s = (front - back) / (yf - yb)
    N = norm(np.array([0, -s, 1.0]))
    o = c + np.array([x, 0, back + s * (c[1] - yb)])
    _, (mid, d, along, N) = strap("loop", parts, o, N, width=0.004, offset=offset, n=n, hull=hull)
    return mid, d, N


def cast(parts, O, D, far=0.30):
    """Farthest hit of rays from O (n,3) along D (n,3), nan where there is none. Returns distances."""
    out = np.full(len(O), np.nan)
    for p in parts:
        t = p.lv[p.tris()]
        A, B, C = p.co[t[:, 0]], p.co[t[:, 1]], p.co[t[:, 2]]
        e1, e2 = B - A, C - A
        for i in range(len(O)):
            h = np.cross(D[i], e2)
            a = np.sum(e1 * h, -1)
            ok = np.abs(a) > 1e-12
            f = np.where(ok, 1 / np.where(ok, a, 1), 0)
            q = O[i] - A
            u = f * np.sum(q * h, -1)
            w = np.cross(q, e1)
            v = f * (w @ D[i])
            tt = f * np.sum(e2 * w, -1)
            m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (tt > 1e-5) & (tt < far)
            if m.any():
                out[i] = np.nanmax([out[i], tt[m].max()])
    return out


def necklace(parts, J, drop, neck=0.068, low=0.010, back=0.015, offset=0.004, n=44, lie=0.12, first=0.0):
    """A cord, chain or lanyard as it hangs: round the back of the neck, over the slope beside it, straight down to the pendant.
    drop: how far below the neck joint its lowest point is. Closed path, starts at the pendant. Returns points and outward directions."""
    c = np.asarray(J["Neck"], float)
    key = [((0, -0.075, back), (0, -1, 0.35)), ((0.045, -0.052, back + 0.010), (0.6, -0.7, 0.45)), ((neck, -0.008, back + 0.006), (0.60, -0.10, 0.80)), ((neck * 1.08, 0.042, back - 0.022), (0.30, 0.45, 0.84)),
           ((neck * 1.0, 0.085, back - 0.052), (0.10, 0.88, 0.46))]
    z1 = back - 0.052
    m = 9
    for t in np.linspace(0, 1, m)[1:]:
        key.append(((neck * (1 - t) ** (1 + first) + low * t, 0.10, z1 + (-drop - z1) * t), (0.05 * (1 - t), 1, 0.30 * (1 - t) + 0.05)))
    key.append(((0, 0.10, -drop - 0.004), (0, 1, 0.05)))
    K, D = np.array([k[0] for k in key], float), np.array([k[1] for k in key], float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))])
    h = n // 2
    q = np.linspace(L[-1], 0, h + 1)
    at = lambda A: np.stack([np.interp(q, L, A[:, k]) for k in range(3)], -1)
    P, D = at(K), norm(at(D))
    P = np.concatenate([P, (P * [-1, 1, 1])[1:-1][::-1]]) + c
    D = np.concatenate([D, (D * [-1, 1, 1])[1:-1][::-1]])
    for it in range(4):
        o = P - D * lie
        t = cast(parts, o, D, lie + 0.11)
        k = np.arange(len(P))
        bad = np.isnan(t)
        if bad.any():
            t[bad] = np.interp(k[bad], k[~bad], t[~bad], period=len(P))
        P = o + D * (t + offset)[:, None]
        if it < 3:
            P = smooth_ring(P, 2)
    return P, D


def turn_collar(parts, J, centre=None, normal=(0, 0.40, 1.0), stand=0.016, fall=0.040, spread=0.030, open_=7.0, point=0.45, n=40, thick=0.0022, name="collar", over=()):
    """Turn-down collar: a low stand round the neck, folded over outwards, with points in front. extra: ku -1..1 around, kv 0 at the neck seam .. 1 at the outer edge, kin inside."""
    from .hero import outside
    c = np.asarray(centre if centre is not None else J["Neck"] + np.array([0, 0.010, 0.018]), float)
    _, (mid, d, along, N) = strap("collar", parts, c, normal, width=0.012, offset=0.003, n=180, hull=True)
    a = np.arange(180) * 2.0
    a = np.where(a > 180, a - 360, a)
    k = np.argsort(a)
    A = np.linspace(-180 + 0, 180 - 0, 4 * n + 1)
    ang = np.concatenate([np.linspace(open_, 40, n // 3, endpoint=False), np.linspace(40, 320, n - 2 * (n // 3), endpoint=False), np.linspace(320, 360 - open_, n // 3 + 1)])
    w = (ang + 180) % 360 - 180
    M = np.stack([np.interp(w, a[k], mid[k][:, j], period=360) for j in range(3)], -1)
    O = norm(np.stack([np.interp(w, a[k], d[k][:, j], period=360) for j in range(3)], -1))
    up = np.array([0, 0, 1.0])
    f = 1 + point * np.exp(-((np.abs(w) - open_ - 4) / 13.0) ** 2)  # the points
    rows = [(0.0, 0.0, 0), (stand * 0.6, 0.0008, 0), (stand, 0.003, 0), (stand * 1.02, 0.0065, 0), (stand * 0.6, 0.0100, 0.10), (0.0, 0.40 * spread + 0.004, 0.40), (0.0, 0.75 * spread, 0.75), (0.0, spread, 1.0)]
    P = []
    for z, o, t in rows:
        q = M + O * (o * np.where(t > 0.3, f, 1))[:, None] + N * z if t < 0.3 else M + O * (o * (0.75 + 0.25 * f))[:, None] - up * (fall * t * f - stand * 0.25)[:, None]
        P.append(q)
    P = np.array(P)
    g = grid(name, P, False, "Neck")
    top = g.vnormals().reshape(len(rows), len(ang), 3)[5]
    if np.mean(np.sum(top * O, -1)) < 0:
        g = flip(g)
    kv = np.repeat([0, 0.06, 0.12, 0.18, 0.25, 0.5, 0.78, 1.0], len(ang))
    if over:
        q = outside(g.copy(), list(over), 0.0035)
        m = smoothstep(0.2, 0.45, kv)[:, None]
        g.co = g.co * (1 - m) + q.co * m
    g.extra = {"ku": np.tile(np.interp(ang, [open_, 360 - open_], [-1, 1]), len(rows)), "kv": kv, "kin": np.zeros(len(g.co))}
    # the back of the cloth
    b = g.copy()
    b.co = b.co - b.vnormals() * thick
    b = flip(b)
    b.extra = {k_: v.copy() for k_, v in g.extra.items()}
    b.extra["kin"] = np.ones(len(b.co))
    # its edge
    R, C = len(rows), len(ang)
    ix = np.arange(R * C).reshape(R, C)
    rim = np.concatenate([ix[:, 0], ix[-1, 1:], ix[:-1, -1][::-1]])
    co = np.concatenate([g.co[rim], b.co[rim]])
    m_ = len(rim)
    e = part(name, co, [(i, i + 1, i + 1 + m_, i + m_) for i in range(m_ - 1)], "Neck")
    ce = g.co.mean(0)
    if np.mean(np.sum((e.fcenters() - ce) * e.vnormals()[e.lv[e.ls]], -1)) < 0:
        e = flip(e)
    e.extra = {k_: np.tile(v[rim], 2) for k_, v in g.extra.items()}
    return copy_weights(merge(name, g, b, e), parts, k=6)


def beads(name, path, r, n, sides=6, bone="UpperChest", drop=0):
    """String of pearls: octahedron-like balls along a closed path. extra bi: index, bz: height on the ball."""
    P = np.concatenate([path, path[:1]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    q = np.linspace(0, L[-1], n + 1)[:-1]
    C = np.stack([np.interp(q, L, P[:, k]) for k in range(3)], -1)
    co, f = [], []
    a = np.arange(sides) / sides * 2 * np.pi
    for i, c in enumerate(C):
        o = len(co)
        co.append(c + [0, 0, r])
        for zz in (0.5, -0.5):
            co += [c + r * np.array([np.cos(t) * 0.866, np.sin(t) * 0.866, zz]) for t in a]
        co.append(c - [0, 0, r])
        for j in range(sides):
            k = (j + 1) % sides
            f += [(o, o + 1 + j, o + 1 + k), (o + 1 + j, o + 1 + sides + j, o + 1 + sides + k, o + 1 + k), (o + 1 + sides + j, o + 1 + 2 * sides, o + 1 + sides + k)]
    p = part(name, np.array(co), f, bone)
    return p if np.sum((p.fcenters() - np.repeat(C, 3 * sides, 0)) * p.vnormals()[p.lv[p.ls]]) > 0 else flip(p)


def ribbon(name, path, out, width, thick=0.0012, closed=True, bone="UpperChest"):
    """Flat band along a path; out: outward direction per point. extra ra: 0..1 along, rb: -1..1 across."""
    path, out = np.asarray(path, float), norm(np.asarray(out, float))
    T = norm(np.roll(path, -1, 0) - np.roll(path, 1, 0)) if closed else norm(np.gradient(path, axis=0))
    S = norm(np.cross(T, out))
    P = np.array([path - S * width / 2, path - S * width / 2 + out * thick, path + S * width / 2 + out * thick, path + S * width / 2])
    g = grid(name, P, closed, bone)
    m = g.vnormals()[len(path):3 * len(path)]
    if np.mean(np.sum(m * np.tile(out, (2, 1)), -1)) < 0:
        g = flip(g)
    g.extra = {"ra": np.tile(np.linspace(0, 1, len(path)), 4), "rb": np.repeat([-1, -1, 1, 1], len(path)).astype(float)}
    return g


def card(name, centre, w, h, t=0.0022, normal=(0, 1, 0), up=(0, 0, 1), bone="Chest"):
    """Name badge, ID card. extra cx, cy: -1..1 on the face, cf: 1 on the front face."""
    n = norm(np.asarray(normal, float))
    u = norm(np.asarray(up, float) - np.dot(up, n) * n)
    r = np.cross(u, n)  # image right as seen from the front
    r = -r if np.dot(np.cross(r, u), n) < 0 else r
    c = np.asarray(centre, float)
    P = [c + r * w / 2 * a + u * h / 2 * b + n * t * d for d in (1, 0) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    # split the front face so that its picture stays separate
    co = np.array(P + P[:4])
    f[0] = (8, 9, 10, 11)
    p = part(name, co, f, bone)
    if np.sum((p.fcenters() - (c + n * t / 2)) * np.array([np.cross(p.co[q[1]] - p.co[q[0]], p.co[q[2]] - p.co[q[0]]) for q in f])) < 0:
        p = flip(p)
    sx = np.array([-1, 1, 1, -1.0])
    sy = np.array([-1, -1, 1, 1.0])
    p.extra = {"cx": np.tile(sx, 3), "cy": np.tile(sy, 3), "cf": np.concatenate([np.zeros(8), np.ones(4)])}
    return p


# ---------------------------------------------------------------- hanging cloth
def front_depth(parts, X, Z, far=1.0):
    """Largest y of the parts at each (x, z), seen from the front; nan where there is nothing."""
    from .atlas import np as _np  # noqa
    Y = np.full(X.shape, np.nan)
    for p in parts:
        t = p.lv[p.tris()]
        A, B, C = p.co[t[:, 0]], p.co[t[:, 1]], p.co[t[:, 2]]
        d = (B[:, 0] - A[:, 0]) * (C[:, 2] - A[:, 2]) - (C[:, 0] - A[:, 0]) * (B[:, 2] - A[:, 2])
        ok = np.abs(d) > 1e-12
        A, B, C, d = A[ok], B[ok], C[ok], d[ok]
        for i in np.ndindex(X.shape):
            x, z = X[i], Z[i]
            v = ((x - A[:, 0]) * (C[:, 2] - A[:, 2]) - (C[:, 0] - A[:, 0]) * (z - A[:, 2])) / d
            w = ((B[:, 0] - A[:, 0]) * (z - A[:, 2]) - (x - A[:, 0]) * (B[:, 2] - A[:, 2])) / d
            m = (v >= 0) & (w >= 0) & (v + w <= 1)
            if m.any():
                y = (A[:, 1] + v * (B[:, 1] - A[:, 1]) + w * (C[:, 1] - A[:, 1]))[m].max()
                Y[i] = y if np.isnan(Y[i]) else max(Y[i], y)
    return Y


def hull_rows(X, Y):
    """Upper concave hull of y(x) for every row: cloth spans hollows."""
    from scipy.spatial import ConvexHull  # noqa
    Y = Y.copy()
    for r in range(len(Y)):
        x, y = X[r], Y[r]
        k = np.nonzero(~np.isnan(y))[0]
        if len(k) < 2:
            continue
        h = []
        for i in k:
            while len(h) >= 2 and (y[h[-1]] - y[h[-2]]) * (x[i] - x[h[-2]]) <= (y[i] - y[h[-2]]) * (x[h[-1]] - x[h[-2]]) * 1.0 and (x[i] - x[h[-2]]) > 0:
                h.pop()
            h.append(i)
        Y[r] = np.interp(x, x[h], y[h])
    return Y


def apron(parts, J, top, waist, hem, w_top=0.115, w_waist=0.235, w_hem=0.255, nx=25, nz=44, gap=0.008, name="apron"):
    """Bib apron as a sheet laid over the front. extra au -1..1, av 0 top .. 1 hem."""
    v = np.linspace(0, 1, nz)
    z = np.where(v < 0.42, top + (waist - top) * v / 0.42, waist + (hem - waist) * (v - 0.42) / 0.58)
    hw = np.interp(v, [0, 0.12, 0.42, 1.0], [w_top, w_top * 1.05, w_waist, w_hem])
    u = np.linspace(-1, 1, nx)
    X, Z = u[None] * hw[:, None], np.repeat(z[:, None], nx, 1)
    Y = front_depth(parts, X, Z)
    for r in range(nz):  # past the body's silhouette: carry on backwards
        k = np.nonzero(~np.isnan(Y[r]))[0]
        if len(k):
            for side, i0 in ((range(k[0] - 1, -1, -1), k[0]), (range(k[-1] + 1, nx), k[-1])):
                for i in side:
                    Y[r, i] = Y[r, i0] - 2.2 * abs(X[r, i] - X[r, i0])
        else:
            Y[r] = Y[r - 1]
    Y = hull_rows(X, Y)
    for r in range(1, nz):  # hangs from the belly
        if v[r] > 0.36:
            Y[r] = np.maximum(Y[r], Y[r - 1] - 0.0016)
    from scipy.ndimage import gaussian_filter
    Y = gaussian_filter(Y, (1.0, 1.2)) + gap
    p = grid(name, np.stack([X, Y, Z], -1), False, "Chest")
    if p.vnormals()[:, 1].mean() < 0:
        p = flip(p)
    p.extra = {"au": np.tile(u, nz), "av": np.repeat(v, nx)}
    uv = np.stack([np.tile(u, nz) * 0.25, 1 - np.repeat(v, nx) * (top - hem)], -1)
    p.uv = uv[p.lv]
    return copy_weights(p, parts, k=14)
