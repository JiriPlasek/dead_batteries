"""Small modelled things: hats, guns, straps, dynamite, badges. Pure numpy, returned as Parts."""
from .common import np, norm, frame, smoothstep
from . import skel
from .part import Part

NB = len(skel.HERO_NAMES)


def part(name, co, faces, bone="Head", color=(0.3, 0.3, 0.3), uv=None):
    lt = np.array([len(f) for f in faces])
    lv = np.array([i for f in faces for i in f])
    W = np.zeros((len(co), NB))
    W[:, skel.HERO_IDX[bone]] = 1
    p = Part(name, co, lt, lv, uv, W, {"color": color})
    if uv is None:
        # box-ish projection, good enough as seam source
        c = p.co
        p.uv = np.stack([c[p.lv, 0] + c[p.lv, 1] * 0.37, c[p.lv, 2] + c[p.lv, 1] * 0.21], -1)
    return p


def merge(name, *ps):
    co, lt, lv, uv, W, o = [], [], [], [], [], 0
    keys = set().union(*[p.extra.keys() for p in ps])
    ex = {k: np.concatenate([p.extra.get(k, np.zeros(len(p.co))) for p in ps]) for k in keys}
    for p in ps:
        co.append(p.co); lt.append(p.lt); lv.append(p.lv + o); uv.append(p.uv); W.append(p.W)
        o += len(p.co)
    return Part(name, np.concatenate(co), np.concatenate(lt), np.concatenate(lv), np.concatenate(uv), np.concatenate(W), dict(ps[0].mat), extra=ex)


def move(p, R=None, t=(0, 0, 0), s=1.0):
    q = p.copy()
    q.co = q.co * s
    if R is not None:
        q.co = q.co @ np.asarray(R).T
    q.co = q.co + np.asarray(t, float)
    return q


def flip(p):
    q = p.copy()
    for s, n in zip(q.ls, q.lt):
        q.lv[s:s + n] = q.lv[s:s + n][::-1].copy()
        q.uv[s:s + n] = q.uv[s:s + n][::-1].copy()
    return q


def grid(name, P, closed_u=False, bone="Head", color=(0.3, 0.3, 0.3), cap0=False, cap1=False):
    """P (nv, nu, 3) grid of points; faces wind so that normals point along dP/du x dP/dv."""
    nv, nu = P.shape[:2]
    co = list(P.reshape(-1, 3))
    f = []
    for v in range(nv - 1):
        for u in range(nu if closed_u else nu - 1):
            a, b = v * nu + u, v * nu + (u + 1) % nu
            f.append((a, b, b + nu, a + nu))
    if cap0:
        co.append(P[0].mean(0)); c = len(co) - 1
        f += [((u + 1) % nu, u, c) for u in range(nu)]
    if cap1:
        co.append(P[-1].mean(0)); c = len(co) - 1
        f += [((nv - 1) * nu + u, (nv - 1) * nu + (u + 1) % nu, c) for u in range(nu)]
    return part(name, np.array(co), f, bone, color)


def tube(name, path, radius, sides=8, bone="Hips", color=(0.3, 0.3, 0.3), caps=True, up=(0, 0, 1), squash=1.0):
    """Tube along a path (n,3); radius scalar or (n,)."""
    path = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(radius, float), (len(path),))
    d = np.gradient(path, axis=0)
    rings = []
    x = None
    for i in range(len(path)):
        h = np.asarray(up, float) if x is None else x
        if abs(np.dot(norm(d[i]), norm(h))) > 0.97:
            h = np.array([1.0, 0.1, 0])
        F = frame(d[i], h)
        x = F[:, 0]
        a = np.arange(sides) / sides * 2 * np.pi
        rings.append(path[i] + r[i] * (np.cos(a)[:, None] * F[:, 0] * squash - np.sin(a)[:, None] * F[:, 2]))
    return grid(name, np.array(rings), True, bone, color, caps, caps)


def cylinder(name, a, b, r0, r1=None, sides=8, bone="Hips", color=(0.3, 0.3, 0.3), caps=True):
    return tube(name, [a, b], [r0, r0 if r1 is None else r1], sides, bone, color, caps)


def box(name, size, bevel=0.0, bone="Hips", color=(0.3, 0.3, 0.3), taper=(1, 1)):
    """Axis-aligned box centred at 0, bevelled in the XZ outline, extruded along Y. taper scales the +Y end."""
    sx, sy, sz = np.asarray(size, float) / 2
    if bevel > 0:
        b = bevel
        o = np.array([[sx, sz - b], [sx - b, sz], [-sx + b, sz], [-sx, sz - b], [-sx, -sz + b], [-sx + b, -sz], [sx - b, -sz], [sx, -sz + b]])
    else:
        o = np.array([[sx, sz], [-sx, sz], [-sx, -sz], [sx, -sz]])
    P = np.stack([np.stack([o[:, 0], np.full(len(o), -sy), o[:, 1]], -1),
                  np.stack([o[:, 0] * taper[0], np.full(len(o), sy), o[:, 1] * taper[1]], -1)])
    return grid(name, P[:, ::-1], True, bone, color, True, True)


def extrude(name, outline, depth, bone="Hips", color=(0.3, 0.3, 0.3), axis="y", bevel=0.0):
    """Flat polygon outline (n,2) in XZ, counter-clockwise seen from the front (+Y), given thickness along Y."""
    o = np.asarray(outline, float)
    n = len(o)
    if bevel:
        c = o.mean(0)
        i = c + (o - c) * (1 - bevel / np.abs(o - c).max())
        rings = [(i, depth / 2), (o, depth / 2 - bevel), (o, -depth / 2)]
    else:
        rings = [(o, depth / 2), (o, -depth / 2)]
    co, f = [], []
    for ring, y in rings:
        co += [(p[0], y, p[1]) for p in ring]
    for k in range(len(rings) - 1):
        for u in range(n):
            a, b = k * n + u, k * n + (u + 1) % n
            f.append((a, a + n, b + n, b))
    f.append(tuple(range(n))[::-1])
    f.append(tuple((len(rings) - 1) * n + u for u in range(n)))
    p = part(name, np.array(co), f, bone, color)
    return p


def star(points=5, r0=1.0, r1=0.42):
    a = np.pi / 2 + np.arange(points * 2) * np.pi / points
    r = np.where(np.arange(points * 2) % 2 == 0, r0, r1)
    return np.stack([-r * np.cos(a), r * np.sin(a)], -1)[::-1]


# ---------------------------------------------------------------- hats
def head_fit(body, J, z_off=0.075):
    """Centre and half axes of the skull at a height above the head joint."""
    h = J["Head"]
    w = body.W[:, [skel.HERO_IDX["Head"]]].sum(1) > 0.9
    q = body.co[w & (np.abs(body.co[:, 2] - (h[2] + z_off)) < 0.012)]
    lo, hi = q.min(0), q.max(0)
    ears = 0.0
    c = 0.5 * (lo + hi)
    return np.array([c[0], c[1], h[2] + z_off]), 0.5 * (hi[0] - lo[0]) - ears, 0.5 * (hi[1] - lo[1]), body.co[w][:, 2].max()


def cowboy_hat(c, a, b, top, sides=20, brim=0.105, height=0.115, curl=0.045, dip=0.020, crease=0.030, pinch=0.013, tilt=8, dent=0.0, seed=0, detail=1):
    """Cattleman hat for a head with half axes a (sideways) and b (front to back) at centre c; `top` is the skull's top."""
    t = np.arange(sides) / sides * 2 * np.pi
    ct, st = np.cos(t), np.sin(t)
    a, b = a * 1.05, b * 1.05
    H = max(height, top - c[2] + 0.012)
    prof = [(0.18, 1.0), (0.42, 1.0), (0.66, 0.985), (0.80, 0.93), (0.88, 0.80), (0.94, 0.45), (1.0, 0.03)]
    rows = []
    for s, z in prof:
        x, y = a * s * ct, b * s * st
        zz = np.full(sides, H * z)
        k = smoothstep(0.75, 1.0, z)
        zz = zz - k * crease * np.exp(-(x / 0.030) ** 2) * smoothstep(-1.15, -0.4, y / b * -1 * -1 + 0.0) if False else zz - k * crease * np.exp(-(x / 0.028) ** 2)
        # front pinches
        f = np.exp(-((y - b * 0.62) / 0.035) ** 2) * np.exp(-((np.abs(x) - a * 0.62) / 0.028) ** 2) * smoothstep(0.35, 0.9, z)
        x = x - np.sign(x) * pinch * f
        zz = zz + 0.010 * k * smoothstep(-0.5, 1.0, y / b)
        rows.append(np.stack([x, y, zz], -1))
    for r in (0.12, 0.45, 0.78, 1.0):
        ex = a + brim * r * 0.95
        ey = b + brim * r * 1.08
        x, y = ex * ct, ey * st
        lift = curl * (np.abs(ct) ** 2.2) * r ** 1.7 - dip * (np.abs(st) ** 3) * r ** 1.5
        rows.append(np.stack([x, y, lift + 0.002], -1))
    P = np.array(rows)
    if dent:
        P[..., 2] += dent * np.sin(P[..., 0] * 40 + seed) * np.cos(P[..., 1] * 33 + seed * 2)
    top_ = grid("hat", P, True, "Head", cap0=True)
    top_ = flip(top_)
    U = P[-4:].copy()
    U[..., 2] -= 0.004
    U[0] = np.stack([a * 0.97 * ct, b * 0.97 * st, np.full(sides, 0.002)], -1)
    under = grid("hat", U, True, "Head")
    # hat band
    bz = [(1.012, 0.05), (1.012, 0.26)]
    band = np.array([np.stack([a * 1.0 * ct * s, b * st * s, np.full(sides, H * z)], -1) for s, z in bz])
    band = grid("hatband", band, True, "Head")
    R = frame([0, np.cos(np.radians(tilt)), -np.sin(np.radians(tilt))], [1, 0, 0])
    R = np.stack([R[:, 0], R[:, 1], R[:, 2]], -1)
    hat = merge("hat", top_, under)
    return move(hat, R, c), move(band, R, c)


# ---------------------------------------------------------------- straps on a body
def _ray(parts, o, d):
    """Farthest hit of rays from o in directions d (n,3) on the given parts."""
    best = np.zeros(len(d))
    for p in parts:
        t = p.lv[p.tris()]
        A, B, C = p.co[t[:, 0]], p.co[t[:, 1]], p.co[t[:, 2]]
        e1, e2 = B - A, C - A
        for i in range(len(d)):
            h = np.cross(d[i], e2)
            a = np.sum(e1 * h, -1)
            ok = np.abs(a) > 1e-12
            f = np.where(ok, 1 / np.where(ok, a, 1), 0)
            s = o - A
            u = f * np.sum(s * h, -1)
            q = np.cross(s, e1)
            v = f * (q @ d[i])
            tt = f * np.sum(e2 * q, -1)
            m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (tt > 1e-5)
            if m.any():
                best[i] = max(best[i], tt[m].max())
    return best


def strap(name, parts, centre, normal, width=0.04, offset=0.006, n=28, start=(0, 1, 0), color=(0.05, 0.03, 0.02), hull=True, thickness=0.0, sag=0.0):
    """Belt around whatever the plane cuts. Returns the Part and (points, outward, along) of its middle line."""
    N = norm(np.asarray(normal, float))
    F = frame(N, start)  # x = start direction, y = normal, z
    a = np.arange(n) / n * 2 * np.pi
    d = np.cos(a)[:, None] * F[:, 0] - np.sin(a)[:, None] * F[:, 2]
    o = np.asarray(centre, float)
    r = _ray(parts, o, d)
    for q in (-0.35, 0.35):
        r = np.maximum(r, _ray(parts, o + N * width * q, d))
    miss = r <= 0
    if miss.any():
        k = np.arange(n)
        r[miss] = np.interp(k[miss], k[~miss], r[~miss], period=n)
    if hull:
        from scipy.spatial import ConvexHull
        pts = np.stack([np.cos(a) * r, np.sin(a) * r], -1)
        hv = ConvexHull(pts)
        for i in range(n):
            u = np.array([np.cos(a[i]), np.sin(a[i])])
            den = hv.equations[:, :2] @ u
            m = den > 1e-9
            r[i] = np.min(-hv.equations[m, 2] / den[m])
    r = r + offset
    mid = o + d * r[:, None]
    rings = [mid - N * width / 2, mid + N * width / 2]
    if thickness:
        rings = [mid - N * width / 2 - d * thickness, mid - N * width / 2, mid + N * width / 2, mid + N * width / 2 - d * thickness]
    p = grid(name, np.array(rings), True, "Hips", color)
    # make sure it faces outwards
    c0 = p.fcenters()
    nn = p.vnormals()[p.lv[p.ls]]
    if np.mean(np.sum((c0 - o) * nn, -1)) < 0:
        p = flip(p)
    along = norm(np.roll(mid, -1, 0) - np.roll(mid, 1, 0))
    return p, (mid, d, along, N)


def copy_weights(p, src, only=None, k=4, rigid=False):
    """Weights from the nearest points of src (Part or list of Parts)."""
    from scipy.spatial import cKDTree
    src = src if isinstance(src, (list, tuple)) else [src]
    co = np.concatenate([s.co for s in src])
    W = np.concatenate([s.W for s in src])
    if only is not None:
        idx = [skel.HERO_IDX[n] for n in only]
        m = W[:, idx].sum(1) > 0.6
        co, W = co[m], W[m]
        W = W * np.isin(np.arange(W.shape[1]), idx)
    q = p.co.mean(0, keepdims=True) if rigid else p.co
    d, i = cKDTree(co).query(q, k=k)
    w = 1 / (d + 1e-4)
    X = np.einsum("nk,nkb->nb", w, W[i])
    X /= X.sum(1, keepdims=True)
    p.W = np.repeat(X, len(p.co), 0) if rigid else X
    return p


# ---------------------------------------------------------------- guns, along +Y (muzzle), top = +Z, grip at origin
WOOD, STEEL, BLACK = (0.18, 0.085, 0.040), (0.085, 0.085, 0.090), (0.03, 0.03, 0.032)


def lever_rifle(bone="RightHand", L=0.98):
    """Lever-action carbine, wooden parts and steel parts."""
    st = []
    # butt stock: swept, from the wrist to the butt plate
    ys = np.array([0.055, 0.0, -0.06, -0.14, -0.23, -0.31])
    zs = np.array([0.026, 0.014, -0.004, -0.020, -0.038, -0.055])
    hh = np.array([0.021, 0.0185, 0.021, 0.028, 0.038, 0.047])
    ww = np.array([0.0135, 0.0125, 0.0135, 0.0155, 0.0175, 0.0185])
    a = np.arange(8) / 8 * 2 * np.pi + np.pi / 8
    P = np.array([np.stack([ww[i] * np.cos(a) * 1.05, np.full(8, ys[i]), zs[i] + hh[i] * np.sin(a) * 1.05], -1) for i in range(len(ys))])
    st.append(grid("wood", P, True, bone, WOOD, True, True))
    fy = np.array([0.20, 0.24, 0.40, 0.44])
    fw = np.array([0.017, 0.0195, 0.0175, 0.013])
    P = np.array([np.stack([fw[i] * np.cos(a), np.full(8, fy[i]), 0.020 + 0.021 * np.sin(a) * fw[i] / 0.0195], -1) for i in range(4)])
    st.append(flip(grid("wood", P, True, bone, WOOD, True, True)))
    wood = merge("wood", *st)
    m = [move(box("steel", (0.030, 0.155, 0.064), 0.006, bone, STEEL), t=(0, 0.125, 0.024)),
         cylinder("steel", (0, 0.19, 0.043), (0, 0.19 + L * 0.48, 0.043), 0.0098, 0.0082, 8, bone, STEEL),
         cylinder("steel", (0, 0.20, 0.0215), (0, 0.19 + L * 0.44, 0.0215), 0.0083, None, 6, bone, STEEL),
         move(box("steel", (0.006, 0.012, 0.018), 0, bone, STEEL), t=(0, 0.19 + L * 0.465, 0.060)),
         move(box("steel", (0.012, 0.018, 0.020), 0, bone, STEEL), t=(0, 0.045, 0.062)),
         move(box("steel", (0.024, 0.020, 0.052), 0.004, bone, STEEL), t=(0, 0.42, 0.031))]
    lev = np.array([[0, 0.12, -0.010], [0, 0.112, -0.034], [0, 0.060, -0.046], [0, 0.000, -0.044], [0, -0.022, -0.032], [0, -0.012, -0.012], [0, 0.04, -0.008]])
    m.append(tube("steel", lev, 0.0042, 5, bone, STEEL, True, (1, 0, 0)))
    return wood, merge("steel", *m)


def shotgun(bone="RightHand", L=0.62):
    """Short, fat pump shotgun with pistol grip."""
    a = np.arange(8) / 8 * 2 * np.pi + np.pi / 8
    gr = np.array([[0, 0.03, 0.005], [0, 0.004, -0.035], [0, -0.018, -0.085]])
    m = [tube("steel", gr, [0.019, 0.018, 0.021], 8, bone, BLACK, True, (1, 0, 0)),
         move(box("steel", (0.044, 0.23, 0.072), 0.010, bone, BLACK), t=(0, 0.11, 0.040)),
         cylinder("steel", (0, 0.22, 0.058), (0, 0.22 + L * 0.62, 0.058), 0.0165, None, 10, bone, STEEL),
         cylinder("steel", (0, 0.22, 0.024), (0, 0.22 + L * 0.52, 0.024), 0.0145, None, 8, bone, STEEL),
         move(box("steel", (0.012, 0.05, 0.012), 0, bone, STEEL), t=(0, 0.22 + L * 0.58, 0.079)),
         tube("steel", np.array([[0, 0.085, 0.004], [0, 0.075, -0.026], [0, 0.03, -0.028], [0, 0.018, -0.006]]), 0.004, 5, bone, BLACK, True, (1, 0, 0))]
    P = np.array([np.stack([w * np.cos(a), np.full(8, y), 0.024 + w * np.sin(a)], -1) for y, w in ((0.30, 0.020), (0.315, 0.026), (0.44, 0.026), (0.455, 0.020))])
    pump = flip(grid("wood", P, True, bone, WOOD, True, True))
    return pump, merge("steel", *m)


def dynamite(L=0.19, r=0.0165, sides=8, fuse=0.05, bone="Hips"):
    """One stick standing along +Z, centred; with a fuse. extra sl: -1..1 along the stick, 2 on the fuse."""
    s = cylinder("stick", (0, 0, -L / 2), (0, 0, L / 2), r, None, sides, bone, (0.36, 0.035, 0.022))
    s.extra["sl"] = s.co[:, 2] / (L / 2)
    parts = [s]
    if fuse:
        f = tube("stick", np.array([[0, 0, L / 2], [0.002, 0.004, L / 2 + fuse * 0.5], [0.010, 0.006, L / 2 + fuse]]), 0.0028, 4, bone, (0.3, 0.25, 0.18), False, (1, 0, 0))
        f.extra["sl"] = np.full(len(f.co), 2.0)
        parts.append(f)
    return merge("stick", *parts)


def riot_shield(w=0.56, h=1.0, bend=0.10, nu=9, nv=9, bone="LeftLowerArm"):
    """Curved plate facing +Y with a window; origin at the centre. Returns plate (front+back)."""
    u, v = np.linspace(-1, 1, nu), np.linspace(-1, 1, nv)
    U, V = np.meshgrid(u, v)
    k = 1 - 0.10 * smoothstep(0.75, 1.0, np.abs(V)) * smoothstep(0.6, 1.0, np.abs(U))
    x = U * w / 2 * k
    z = V * h / 2
    y = -bend * U ** 2 - 0.012 * V ** 2
    F = np.stack([x, y, z], -1)
    front = grid("shield", F[:, ::-1], False, bone, (0.05, 0.055, 0.06))
    G = F.copy()
    G[..., 1] -= 0.012
    back = grid("shield", G, False, bone, (0.05, 0.055, 0.06))
    # rim
    ring = lambda A: np.concatenate([A[0], A[1:, -1], A[-1, -2::-1], A[-2:0:-1, 0]])
    rim = grid("shield", np.array([ring(F), ring(G)]), True, bone, (0.05, 0.055, 0.06))
    p = merge("shield", front, back, rim)
    return p


def badge(size=0.045, bone="UpperChest"):
    return extrude("badge", star(5, size, size * 0.45), 0.006, bone, (0.55, 0.38, 0.12))


# ---------------------------------------------------------------- faces
def aviators(body, J, w=0.030, h=0.026, sides=10, out=0.021, detail=1):
    """Teardrop sunglasses fitted to a face. extra rim: 1 on metal, 0 on the lenses; lz: height on the lens -1..1."""
    ps = []
    a = np.arange(sides) / sides * 2 * np.pi
    inner, outer = {}, {}
    for s in (-1, 1):
        e = 0.5 * (J["LeftEye"] + J["RightEye"]) * [0, 1, 1] + np.array([s * abs(J["LeftEye"][0]), 0, 0])
        c = e + np.array([s * 0.003, out, -0.005])

        def ring(k):
            x, z = w * np.cos(a) * k, h * np.sin(a) * k
            z = np.where(z < 0, z * 1.18, z * 0.88)
            x = x * (1 - 0.16 * np.clip(-z / h, 0, 1)) + 0.10 * np.clip(-z, 0, 1)
            y = -5.5 * np.maximum(x, -0.2 * w) ** 2 - 2.0 * z ** 2
            return c + np.stack([s * x, y, z], -1)
        r1, r2 = ring(1.0), ring(1.09)
        lens = np.concatenate([r1, c[None] + [0, 0.0008, 0]])
        f = [(i, (i + 1) % sides, sides) for i in range(sides)]
        rim = [(i, i + sides, (i + 1) % sides + sides, (i + 1) % sides) for i in range(sides)]
        L, R = part("glasses", lens, f), part("glasses", np.concatenate([r1, r2 + [0, 0.0012, 0]]), rim)
        for q in (L, R):
            if q.vnormals()[:, 1].mean() < 0:
                q.lv, q.uv = flip(q).lv, flip(q).uv
        L.extra = {"rim": np.zeros(len(L.co)), "lz": (L.co[:, 2] - c[2]) / h}
        R.extra = {"rim": np.ones(len(R.co)), "lz": np.zeros(len(R.co))}
        ps += [L, R]
        out_ = c + np.array([s * w * 1.02, -5.5 * w * w, h * 0.42])
        q = body.co[(np.abs(body.co[:, 2] - e[2]) < 0.012) & (np.abs(body.co[:, 1] - (J["Head"][1] + 0.028)) < 0.012)]
        hw = np.abs(q[:, 0]).max() + 0.003
        ear = np.array([s * hw, J["Head"][1] + 0.022, e[2] + 0.004])
        t = tube("glasses", np.array([out_, 0.5 * (out_ + ear) + [s * 0.004, 0, 0.002], ear]), 0.0016, 4, "Head", caps=False)
        t.extra = {"rim": np.ones(len(t.co)), "lz": np.zeros(len(t.co))}
        ps.append(t)
        inner[s] = c + np.array([-s * w * 0.92, 0, 0])
    for dz, k in ((0.010, 1.0), (0.017, 1.25)):
        m = np.array([inner[-1] + [-0.006 * (k - 1) * 4, -0.001, dz], 0.5 * (inner[-1] + inner[1]) + [0, 0.004, dz + 0.001], inner[1] + [0.006 * (k - 1) * 4, -0.001, dz]])
        t = tube("glasses", m, 0.0014, 4, "Head", caps=False)
        t.extra = {"rim": np.ones(len(t.co)), "lz": np.zeros(len(t.co))}
        ps.append(t)
    return merge("glasses", *ps)


def moustache(body, J, half=0.036, thick=0.0085, droop=0.020, lift=0.017, sides=6, n=11, name="moustache"):
    """One solid brush over the upper lip. extra mu: -1..1 along it, mv: 0 top .. 1 bottom."""
    from scipy.spatial import cKDTree
    m = J["Jaw"] + np.array([0, 0.095, -0.045])
    f = body.co[:, 1] > J["Head"][1] + 0.03
    co, nn = body.co[f], body.vnormals()[f]
    tree = cKDTree(co)
    u = np.linspace(-1, 1, n)
    g = np.stack([u * half, np.full(n, m[1] + 0.02), m[2] + lift - droop * np.abs(u) ** 2.2], -1)
    path = []
    for p in g:
        k = np.argsort(np.hypot(co[:, 0] - p[0], co[:, 2] - p[2]))[:4]
        path.append([p[0], co[k, 1].max() if True else 0, p[2]])
    path = np.array(path)
    path[:, 1] = np.convolve(np.pad(path[:, 1], 1, mode="edge"), [0.25, 0.5, 0.25], "valid") + 0.0015
    r = thick * (0.30 + 0.70 * (1 - np.abs(u) ** 2.6)) * (1 - 0.16 * np.exp(-(u / 0.10) ** 2))
    a = np.arange(sides) / sides * 2 * np.pi + np.pi / 2
    P = np.array([path[i] + np.stack([0 * a, np.cos(a) * r[i] * 0.72, np.sin(a) * r[i] * 1.15], -1) for i in range(n)])
    P[:, :, 2] -= 0.0035 * smoothstep(0.5, -1, np.sin(a)) * (1 - np.abs(u))[:, None]
    q = grid(name, P, True, "Head", cap0=True, cap1=True)
    if np.mean(np.sum((q.fcenters() - path.mean(0)) * q.vnormals()[q.lv[q.ls]], -1)) < 0:
        q = flip(q)
    q.extra = {"mu": np.concatenate([np.repeat(u, sides), [-1, 1]]), "mv": np.concatenate([np.tile(0.5 - 0.5 * np.sin(a), n), [0.5, 0.5]])}
    return q


# ---------------------------------------------------------------- hair
def spread_points(P, n, seed=0, weight=None):
    """n well-spaced indices into P (farthest point sampling)."""
    rng = np.random.default_rng(seed)
    w = np.ones(len(P)) if weight is None else np.asarray(weight, float)
    out = [int(rng.choice(len(P), p=w / w.sum()))]
    d = np.linalg.norm(P - P[out[0]], axis=1)
    while len(out) < min(n, len(P)):
        i = int(np.argmax(d * w))
        out.append(i)
        d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
    return np.array(out)


def locks(name, roots, normals, flow, length, width, collide, W, seed=0, lift=0.5, gravity=1.4, curl=0.25, thick=0.42, gap=0.012, rings=3, flat=None,
          profile=(0.70, 1.0, 0.80), sink=0.006):
    """Matted locks of hair: tapered three-sided tubes that leave the skin, fall and rest on the body.
    collide: (points, normals) of what they lie on. W: bone weights per root. 15 triangles each with 3 rings."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    C, CN = collide
    tree = cKDTree(C)
    n = len(roots)
    length, width = np.broadcast_to(np.asarray(length, float), (n,)), np.broadcast_to(np.asarray(width, float), (n,))
    out = []
    steps = 12
    for i in range(n):
        p = np.asarray(roots[i], float) - normals[i] * sink
        v = norm(normals[i] * lift + flow[i] + rng.normal(0, 0.5 * curl, 3))
        path, nor = [p], [np.asarray(normals[i], float)]
        bend = rng.normal(0, curl, 3)
        for s in range(steps):
            v = norm(v + np.array([0, 0, -gravity / steps * 2.2]) + bend / steps * 2 + rng.normal(0, curl / steps ** 0.5, 3) * 0.6)
            q = p + v * length[i] / steps
            _, j = tree.query(q, k=5)
            m = norm(CN[j].sum(0))
            h = np.dot(q - C[j].mean(0), m)
            g = gap * min(1.0, (s + 1) / 3)
            if h < g:
                q = q + m * (g - h)
            v = norm(q - p) * 0.8 + v * 0.2
            p = q
            path.append(q)
            nor.append(m)
        path, nor = np.array(path), np.array(nor)
        ix = np.round(np.linspace(0, steps, rings + 1)).astype(int)
        t = norm(np.gradient(path, axis=0))
        co, d3 = [], []
        along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        for k, a in enumerate(ix[:-1]):
            o = norm(nor[a] - np.dot(nor[a], t[a]) * t[a])
            sd = np.cross(t[a], o)
            w = width[i] * 0.5 * profile[min(k, len(profile) - 1)]
            co += [path[a] + sd * w - o * w * thick * 0.35, path[a] + o * w * thick * 1.25, path[a] - sd * w - o * w * thick * 0.35]
            d3 += [np.append(q - path[a], along[a]) for q in co[-3:]]
        co.append(path[-1])
        d3.append(np.append(0 * path[-1], along[-1]))
        co, d3 = np.array(co), np.array(d3)
        f, uv = [], []
        for k in range(rings - 1):
            for e in range(3):
                a, b = k * 3 + e, k * 3 + (e + 1) % 3
                f.append((a, b, b + 3, a + 3))
                uv += [(e, k), (e + 1, k), (e + 1, k + 1), (e, k + 1)]
        k = rings - 1
        for e in range(3):
            f.append((k * 3 + e, k * 3 + (e + 1) % 3, rings * 3))
            uv += [(e, k), (e + 1, k), (1.5, k + 1)]
        q = part(name, co, f, uv=np.array(uv, float) * 0.02 + [i * 0.1, 0])
        c = q.fcenters()[1]
        if np.dot(q.vnormals()[1], co[1] - path[0]) < 0:
            q = flip(q)
        q.W = np.repeat(np.asarray(W[i], float)[None], len(co), 0)
        al = np.concatenate([np.repeat(np.arange(rings) / rings, 3), [1.0]])
        # offset from the lock's own middle line and distance along it: streaks follow the hair however it bends
        q.extra = {"hx": d3[:, 0], "hy": d3[:, 1], "hz": d3[:, 2], "hs": d3[:, 3], "hl": al, "hr": np.full(len(co), rng.uniform())}
        out.append(q)
    return merge(name, *out)


# ---------------------------------------------------------------- things that came with the visitors
def turned(name, prof, z=0.0, sides=10, bone="RightHand", color=STEEL, caps=(True, True), squash=1.0):
    """Turned on a lathe: prof rows (y, radius), axis along +Y at height z."""
    a = np.arange(sides) / sides * 2 * np.pi + np.pi / sides
    P = np.array([np.stack([r * np.cos(a) * squash, np.full(sides, y), z + r * np.sin(a)], -1) for y, r in prof])
    return flip(grid(name, P, True, bone, color, *caps))


def plasma_pistol(bone="RightHand"):
    """Fat little ray gun: cast body, cooling fins, a cell of something bright on top. Returns metal and cell."""
    m = [turned("gun", [(-0.066, 0.006), (-0.060, 0.013), (-0.046, 0.022), (-0.012, 0.0295), (0.034, 0.0290), (0.076, 0.0205), (0.098, 0.0125)], 0.038, 10, bone),
         turned("gun", [(0.094, 0.0088), (0.212, 0.0074)], 0.038, 8, bone, caps=(False, False)),
         turned("gun", [(0.204, 0.0088), (0.209, 0.0140), (0.222, 0.0140), (0.228, 0.0098), (0.216, 0.0050)], 0.038, 8, bone, caps=(False, True))]
    for y, r in ((0.120, 0.0195), (0.141, 0.0178), (0.162, 0.0160)):
        m.append(turned("gun", [(y - 0.0045, 0.0075), (y - 0.0025, r), (y + 0.0025, r), (y + 0.0045, 0.0075)], 0.038, 8, bone, caps=(False, False)))
    m.append(tube("gun", np.array([[0, 0.000, 0.020], [0, -0.012, -0.020], [0, -0.026, -0.058], [0, -0.034, -0.086]]), [0.0165, 0.0150, 0.0165, 0.0190], 8, bone, STEEL, True, (1, 0, 0), squash=0.86))
    m.append(tube("gun", np.array([[0, 0.052, 0.014], [0, 0.046, -0.014], [0, 0.016, -0.026], [0, -0.012, -0.018]]), 0.0036, 4, bone, STEEL, False, (1, 0, 0)))
    for y in (-0.022, 0.062):
        m.append(move(box("gun", (0.022, 0.012, 0.026), 0.005, bone, STEEL), t=(0, y, 0.074)))
    cell = turned("cell", [(-0.018, 0.0115), (0.058, 0.0115)], 0.077, 8, bone, (0.2, 0.8, 0.15), caps=(False, False))
    return merge("gun", *m), cell


def power_pack(w=0.088, d=0.036, h=0.118, bone="UpperChest"):
    """Worn on the back: cast housing with two cells. Outside is -Y, origin on the body side."""
    m = [move(box("pack", (w, d, h), 0.014, bone, STEEL, taper=(1, 1)), t=(0, -d / 2 - 0.004, 0)),
         move(box("pack", (w * 0.62, 0.012, h * 0.52), 0.010, bone, STEEL), t=(0, -d - 0.009, -h * 0.06))]
    cells = []
    for sx in (-1, 1):
        x = sx * (w / 2 + 0.008)
        cells.append(cylinder("cell", (x, -d * 0.55, -h * 0.34), (x, -d * 0.55, h * 0.34), 0.0125, None, 8, bone, (0.2, 0.8, 0.15), False))
        for z in (-1, 1):
            m.append(cylinder("pack", (x, -d * 0.55, z * h * 0.33), (x, -d * 0.55, z * h * 0.43), 0.0150, 0.0125, 8, bone, STEEL))
    return merge("pack", *m), merge("cell", *cells)


def card(name, w, h, bone="Hips", bend=0.0, n=3, thick=0.0016, color=(0.6, 0.5, 0.35)):
    """Piece of card in the XY plane, face up (+Z), hanging from its -Y end; two faces so that it shows on both sides."""
    y = np.linspace(0, h, n + 1)
    z = bend * (y / h) ** 2
    top = np.array([[[w / 2 * s, y[i], z[i] + thick / 2] for s in (-1, 1)] for i in range(n + 1)])
    a = grid(name, top, False, bone, color)
    if a.vnormals()[:, 2].mean() < 0:
        a = flip(a)
    b = move(flip(a), t=(0, 0, -thick))
    return merge(name, a, b)


def cuff(name, r=0.060, thick=0.018, h=0.064, sides=10, bone="LeftLowerArm", color=STEEL, squash=1.0):
    """Shackle round a limb along +Y, open at both ends, with a hinge and the lug the chain hangs from (at -Z)."""
    a = np.arange(sides) / sides * 2 * np.pi + np.pi / sides
    prof = [(-h / 2, r - 0.004), (-h / 2, r + thick * 0.8), (-h / 2 + 0.006, r + thick), (h / 2 - 0.006, r + thick), (h / 2, r + thick * 0.8), (h / 2, r - 0.004)]
    P = np.array([np.stack([q * np.cos(a) * squash, np.full(sides, y), q * np.sin(a)], -1) for y, q in prof])
    m = [flip(grid(name, P, True, bone, color)), move(box(name, (0.024, h * 1.06, 0.022), 0.004, bone, color), t=((r + thick) * squash, 0, 0)),
         move(box(name, (0.020, h * 0.42, 0.024), 0.004, bone, color), t=(0, 0, -(r + thick) - 0.006))]
    return merge(name, *m)


def outward_from(p, inner):
    """Winds faces so that they look away from the point `inner` (one per face)."""
    f = p.lv[p.tris()]
    n = np.cross(p.co[f[:, 1]] - p.co[f[:, 0]], p.co[f[:, 2]] - p.co[f[:, 0]])
    k = np.repeat(np.arange(len(p.lt)), p.lt - 2)
    return p if np.sum(n * (p.co[f].mean(1) - np.asarray(inner)[k])) > 0 else flip(p)


def chain_links(name, n, L=0.082, w=0.050, r=0.0085, bone="LeftLowerArm", color=STEEL, seed=0, sides=3, segs=8):
    """Links hanging straight down (-Z) from the origin; every other one is turned by a quarter."""
    rng = np.random.default_rng(seed)
    out, z = [], 0.0
    for k in range(n):
        a = np.arange(segs) / segs * 2 * np.pi + np.pi / segs * (segs % 4 == 0) + np.pi / 2 * (segs % 4 != 0)
        q = np.stack([np.cos(a) * (w / 2 - r) * 1.08, 0 * a, np.sin(a) * (L / 2 - r) * 1.08], -1)
        t = (np.pi / 2 if k % 2 else 0) + rng.uniform(-0.25, 0.25)
        R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
        q = q @ R.T + [0, 0, z - L / 2]
        n_ = R @ np.array([0, 1.0, 0])
        c = q.mean(0)
        rings = []
        for i in range(segs):
            u = norm(q[i] - c)
            b = np.arange(sides) / sides * 2 * np.pi + np.pi / 2
            rings.append(q[i] + r * (np.cos(b)[:, None] * n_ + np.sin(b)[:, None] * u))
        rings.append(rings[0])
        g = grid(name, np.array(rings), True, bone, color)
        seg = np.arange(len(g.lt)) // sides
        out.append(outward_from(g, 0.5 * (q[seg] + q[(seg + 1) % segs])))
        z -= L - 2.4 * r
    return merge(name, *out)
