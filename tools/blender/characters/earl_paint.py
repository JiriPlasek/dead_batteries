"""Big Earl, step 5 (venv): sixty years old paint, and what it hides.
python earl_paint.py [shell] [guts]   ->  game/assets/characters/big_earl_{shell,guts}_{diff.jpg,nor.png,arm.jpg}"""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import earl_rig as rig
import earl_sculpt as S
from earl_cut import Cracks
from earl_rig import NAMES, SIDES, SP, SR
from lib import atlas, paint, sdf
from lib import noise as nz
from lib.common import *  # noqa
from scipy.ndimage import gaussian_filter, map_coordinates

V = S.V
OUT = OUT_CHARS
T0 = time.time()
say = lambda *a: print("%6.1fs" % (time.time() - T0), *a, flush=True)


def hx(s):
    """#rrggbb -> linear."""
    s = s.lstrip("#")
    return atlas.to_linear(np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0).astype(float)


def line(d, w, aa=.0006):
    """1 where |d| < w (metres)."""
    return smoothstep(w + aa, w - aa, np.abs(d))


def inside(d, aa=.0007):
    """1 where d < 0."""
    return smoothstep(aa, -aa, d)


def dash(s, period=.0095, fill=.62):
    k = (s / period) % 1.0
    return smoothstep(0, .10, k) * smoothstep(fill, fill - .10, k)


def stitch(d, s, w=.0009, period=.0095):
    return line(d, w) * dash(s, period)


def seg(x, y, a, b):
    """Distance to a segment and the position along it."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.hypot(*d)
    t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / L ** 2, 0, 1)
    return np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]), t * L


def poly(x, y, pts, closed=False):
    """Distance to a polyline, position along it."""
    best, pos, s = np.full(len(x), 9.0), np.zeros(len(x)), 0.0
    P = list(pts) + ([pts[0]] if closed else [])
    for a, b in zip(P[:-1], P[1:]):
        d, t = seg(x, y, a, b)
        m = d < best
        best[m], pos[m] = d[m], (s + t)[m]
        s += float(np.hypot(b[0] - a[0], b[1] - a[1]))
    return best, pos


def arc(c, r, a0, a1, n=18, ry=None):
    a = np.radians(np.linspace(a0, a1, n))
    return [(c[0] + r * np.sin(q), c[1] + (ry or r) * np.cos(q)) for q in a]


def star(x, y, R, k=.42, n=5, rot=0.0):
    """Signed distance-like field of a star, point up."""
    a = np.arctan2(x, y) + rot
    r = np.hypot(x, y)
    p = np.pi / n
    m = np.abs((a + p) % (2 * p) - p)
    # edge from the tip (R, 0) to the notch (k R, p)
    ax, ay, bx, by = R, 0.0, k * R * np.cos(p), k * R * np.sin(p)
    px, py = r * np.cos(m), r * np.sin(m)
    ex, ey = bx - ax, by - ay
    return ((px - ax) * -ey + (py - ay) * ex) / -np.hypot(ex, ey) * 1.0


def heart(x, y, R):
    """< 0 inside, about metres."""
    x, y = np.abs(x) / R, y / R + .12
    q = (x * x + (y - .62 * np.sqrt(np.maximum(x, 0))) ** 2)
    return (np.sqrt(q) - .84) * R * .8


class Area:
    """Some texels of the canvas with their own coordinates."""

    def __init__(self, c, m):
        self.c = c
        self.i = np.nonzero(m)[0] if m.dtype == bool else m
        self.P, self.N = c.P[self.i], c.N[self.i]

    def __len__(self):
        return len(self.i)

    def over(self, a, col=None, rough=None, metal=None):
        c, i = self.c, self.i
        a = np.clip(np.broadcast_to(a, (len(i),)), 0, 1)
        if col is not None:
            c.alb[i] = c.alb[i] * (1 - a[:, None]) + np.asarray(col) * a[:, None]
        if rough is not None:
            c.rough[i] = c.rough[i] * (1 - a) + np.asarray(rough) * a
        if metal is not None:
            c.metal[i] = c.metal[i] * (1 - a) + np.asarray(metal) * a
        return self

    def tint(self, a, k):
        """Multiplies the colour."""
        a = np.clip(np.broadcast_to(a, (len(self.i),)), 0, 1)[:, None]
        self.c.alb[self.i] *= 1 + (np.asarray(k, float) - 1) * a
        return self

    def rise(self, h):
        self.c.hgt[self.i] += h
        return self

    def put(self, name, v):
        a = getattr(self.c, name)
        a[self.i] = np.maximum(a[self.i], v)
        return self

    def sub(self, m):
        return Area(self.c, self.i[m])

    def label(self, *names):
        """Component each texel belongs to: the one whose surface it lies on."""
        D = np.stack([S.C[n](self.P) if isinstance(n, str) else n(self.P) for n in names])
        return np.argmin(D, 0), D

    def text(self, txt, at, right, up, width, stroke=.03, facing=None, size=150, spacing=2):
        img = paint.text_mask(txt, size, stroke, spacing)
        h, w = img.shape
        r, u = norm(right), norm(up)
        d = self.P - np.asarray(at, float)
        x, y = d @ r / width + .5, .5 - d @ u / (width * h / w)
        ok = (x > 0) & (x < 1) & (y > 0) & (y < 1)
        if facing is not None:
            ok &= self.N @ norm(facing) > .15
        out = np.zeros(len(self.P))
        out[ok] = map_coordinates(img, [y[ok] * h - .5, x[ok] * w - .5], order=1, mode="constant")
        return out


def curved_text(x, y, txt, r, width, stroke=.05, size=150, spacing=4):
    """Lettering along an arc of radius r (centre below, at y = -r)."""
    img = paint.text_mask(txt, size, stroke, spacing)
    h, w = img.shape
    a = np.arctan2(x, y + r) * r
    q = np.hypot(x, y + r) - r
    u, v = a / width + .5, .5 - q / (width * h / w)
    ok = (u > 0) & (u < 1) & (v > 0) & (v < 1)
    out = np.zeros(len(x))
    out[ok] = map_coordinates(img, [v[ok] * h - .5, u[ok] * w - .5], order=1, mode="constant")
    return out


# ---------------------------------------------------------------- canvas
def canvas(which):
    d = pickle.load(open(WORK / ("earl_low_%s.pkl" % which), "rb"))
    F = d["F"]
    m = (F.kind == 0) | (F.kind == 3)
    L = atlas.Layout(F.co[F.lv], d["no"], d["ta"], F.uv, F.tris()[m], d["size"], 7, F.pid[m])
    c = paint.Canvas(L)
    c.names, c.d, c.F = d["names"], d, F
    k = d["size"] // d["ao"].shape[0]
    c.ao = np.clip(gaussian_filter(np.kron(d["ao"], np.ones((k, k))), 1.0)[L.yx], 0, 1)
    c.P = L.P.copy()
    n = len(c.P)
    c.hgt = np.zeros(n)
    c.keep = np.zeros(n)     # 1 = never chips (glass eyes of the job: raw patches, broken faces)
    c.rusty = np.zeros(n)    # sources of rust runs
    c.sooty = np.zeros(n)    # sources of black runs
    c.fade = np.ones(n)      # how much the sun may take
    c.calm = np.ones(n)      # 0 = the damage stays away from here
    c.dim = np.full(n, .30)  # how much of the occlusion goes into the colour
    c.x = {k_: L.interp(v[F.lv]) for k_, v in F.extra.items() if k_ in ("cap", "eth")}
    say("%s: %d texels, %.0f%% filled" % (which, n, 100 * L.coverage))
    return c


def from_high(c, high, reach=.016):
    """Positions and normals of the sculpt for every texel."""
    for i, n in enumerate(c.names):
        if n not in high:
            continue
        m = np.nonzero(c.L.part == i)[0]
        q = high[n]
        H = atlas.HighPart(q)
        if "nx" in q.extra:
            H.vn = sdf.normals(q)
        t, b, d = H.lookup(c.L.P[m], c.L.N[m], 12, .02)
        ok = d < reach
        P = np.einsum("nkc,nk->nc", np.stack([H.A[t], H.B[t], H.C[t]], 1), b)
        N = H.normal(t, b)
        s = np.sum(N * c.L.N[m], -1)
        N = norm(N + c.L.N[m] * np.maximum(.12 - s, 0)[:, None])
        c.P[m[ok]], c.N[m[ok]] = P[ok], N[ok]
    c.L.P = c.P


def write(c, name, ao_strength=.9, ao_colour=.30):
    L = c.L
    # painted relief: slope per texel, with the true size of the texels of each island
    f, P = L.full(c.hgt), L.full(L.interp(c.F.co[c.F.lv]))
    ok = L.full(np.ones(len(c.hgt))) > 0
    good = ok & np.roll(ok, -1, 1) & np.roll(ok, 1, 1) & np.roll(ok, -1, 0) & np.roll(ok, 1, 0)
    mpp = .25 * (np.linalg.norm(np.roll(P, -1, 1) - np.roll(P, 1, 1), axis=-1) + np.linalg.norm(np.roll(P, -1, 0) - np.roll(P, 1, 0), axis=-1))
    med = np.median(mpp[good])
    mpp = np.clip(gaussian_filter(np.where(good, mpp, med), 3), med * .5, med * 3)
    gy, gx = np.gradient(f)
    c.dt += np.clip(np.where(good, gx / mpp, 0), -1.1, 1.1)[L.yx]
    c.db -= np.clip(np.where(good, gy / mpp, 0), -1.1, 1.1)[L.yx]
    ao = np.clip(1 - (1 - c.ao) * ao_strength, 0, 1)
    dim = c.dim * (ao_colour / .30)
    alb = c.alb * (1 - dim + dim * smoothstep(0, .8, c.ao))[:, None]
    b = "big_earl_" + name
    OUT.mkdir(parents=True, exist_ok=True)
    atlas.save_jpg(OUT / (b + "_diff.jpg"), L.grow(L.full(atlas.to_srgb(alb))), 93)
    atlas.save_png(OUT / (b + "_nor.png"), L.grow(L.full(atlas.encode_normal(c.final_normal()), .5)))
    atlas.save_jpg(OUT / (b + "_arm.jpg"), L.grow(L.full(np.stack([ao, np.clip(c.rough, .06, 1), np.clip(c.metal, 0, 1)], -1))), 92)
    say("wrote", b)


# ---------------------------------------------------------------- palette
CREAM, CHALK = hx("#d8c79f"), hx("#e4dcc6")
SKIN, BLUSH, LIP = hx("#c98a66"), hx("#bd5a45"), hx("#a23a32")
HAIR = hx("#3b2417")
TURQ, YOKE, RED = hx("#4b8582"), hx("#d9c8a2"), hx("#9a392c")
DENIM, DENIM2, THREAD = hx("#33475f"), hx("#64788d"), hx("#bd8740")
BOOT, BOOT2, SOLE = hx("#753020"), hx("#481c12"), hx("#241812")
BELT, GUNB, HOLST = hx("#4a2a19"), hx("#7d4a28"), hx("#74431f")
BRASS, SILVER, STEEL = hx("#b8892f"), hx("#9a9b99"), hx("#55595d")
SCARF = hx("#a63e30")
PRIMER, GLASS, GEL = hx("#b0ab9d"), hx("#93805a"), hx("#c8bfa8")
RUST, RUST2 = hx("#8a4319"), hx("#4d2410")
DUSTY, MOULD, GUANO = hx("#a58a68"), hx("#2b2a20"), hx("#dedbcf")


# ---------------------------------------------------------------- clothes and skin
def trunk(c, m):
    a = Area(c, m)
    lab, D = a.label("shirt", "jeans", "belt", "gunbelt", "buckle", "bullets", "gunbuckle")
    shirt(a.sub(lab == 0))
    jeans(a.sub(lab == 1))
    # --- belt
    b = a.sub(lab == 2)
    b.over(1, BELT, .42)
    e = np.abs(b.P[:, 2] - .918)
    an = np.arctan2(b.P[:, 0], b.P[:, 1]) * .165
    b.tint(line(e - .0155, .0010), .35).rise(-.0006 * line(e - .0155, .0012))
    zig = np.abs(((an / .017) % 1) - .5) * .017 - .0042
    k = line((b.P[:, 2] - .918) - zig * 1.7, .0013) * (e < .013)
    b.over(.8 * k, hx("#8d5a30")).rise(-.0007 * k)
    # --- gun belt
    b = a.sub(lab == 3)
    b.over(1, GUNB, .45)
    e = b.P[:, 2] - S.gunbelt_z(b.P)
    b.tint(line(np.abs(e) - .0165, .0009) * dash(np.arctan2(b.P[:, 0], b.P[:, 1]) * .18), 1.9)
    b.tint(smoothstep(.017, .0215, np.abs(e)), .45)
    # --- cartridges
    b = a.sub(lab == 5)
    e = b.P[:, 2] - S.gunbelt_z(b.P)
    tip = smoothstep(.0125, .0145, e)
    b.over(1, BRASS * (1 - tip[:, None]) + hx("#8a7f74") * tip[:, None], .34, 0)
    b.tint(line(e + .0135, .0010), .4)
    # --- small buckle
    b = a.sub(lab == 6)
    b.over(1, SILVER, .3)
    c0 = V(0, 0, float(S.gunbelt_z(np.zeros((1, 3)))[0]))
    q = np.maximum(np.abs(b.P[:, 0]) / .0170, np.abs(b.P[:, 2] - c0[2]) / .0185)
    b.over(inside((q - 1) * .017), GUNB * .7, .5).rise(-.0016 * inside((q - 1) * .017, .0016))
    b.over(line(b.P[:, 2] - c0[2], .0022) * (q < 1.05), SILVER, .3).rise(.0020 * line(b.P[:, 2] - c0[2], .0022, .0012))
    b.put("rusty", .55 * line((q - 1) * .017, .003))
    # --- the buckle
    b = a.sub(lab == 4)
    x, z = -b.P[:, 0], b.P[:, 2] - .918
    b.over(1, BRASS * .95, .30)
    u = ((np.abs(x) / .052) ** 3.2 + (np.abs(z) / .0365) ** 3.2) ** (1 / 3.2)
    rope = line((u - .885) * .042, .0030, .0014) * (.55 + .45 * np.sin(np.arctan2(z, x) * 46 + u * 60))
    b.rise(.0016 * rope).tint(line((u - .80) * .042, .0012), .45)
    t = b.text("EARL", (0, 0, .911), (-1, 0, 0), (0, 0, 1), .062, .09, (0, 1, 0))
    st = inside(star(x, z - .0185, .0085), .0010)
    st = np.maximum(st, inside(star(np.abs(x) - .0335, z - .0165, .0052), .0009))
    b.rise(.0019 * np.maximum(t, st)).over(np.maximum(t, st) * .85, hx("#e2bd62"), .22)
    b.over(.75 * (1 - np.maximum(t, st)) * inside((u - .79) * .042), hx("#3a2413"), .5)
    b.put("rusty", .35 * line((u - .97) * .042, .004))


def yoke_front(x):
    q = np.abs(np.abs(x) - .105)
    return 1.262 - .046 * np.maximum(1 - q / .098, 0)


def yoke_back(x):
    q = np.abs(x)
    return 1.232 - .070 * np.maximum(1 - q / .14, 0) + .012 * np.sin(np.minimum(q, .2) / .2 * np.pi)


def shirt(a):
    P = a.P
    x, y, z = P.T
    front = y > -.012
    a.over(1, TURQ, .40)
    # yoke with piping
    zf, zb = yoke_front(x), yoke_back(x)
    d = np.where(front, z - zf, z - zb)
    slope = np.where(front, np.where(np.abs(np.abs(x) - .105) < .098, 2.35 ** .5, 1), 1.12)
    d = d / slope
    w = np.minimum(smoothstep(.0, .02, np.abs(y + .012)) + .0, 1)
    a.over(inside(-d), YOKE, .42)
    a.over(line(d, .0026), RED, .38).rise(.0011 * line(d, .0026, .0014))
    a.over(.8 * stitch(d - .0065, x, .0010), hx("#8c7a55")).over(.8 * stitch(d + .0065, x, .0010), hx("#235454"))
    f = a.sub(front)
    x, y, z = f.P.T
    pl = np.abs(x) < .020
    # button band
    for s in (-1, 1):
        f.over(.85 * line(x - s * .0148, .0011) * (z < 1.35), RED, .4).rise(.0007 * line(x - s * .0148, .0014, .001))
    f.rise(.0010 * smoothstep(.0165, .0140, np.abs(x)))
    for zc in np.arange(.968, 1.31, .062):
        r = np.hypot(x, z - zc)
        f.over(inside(r - .0068), hx("#d9d6cc"), .16).over(line(r - .0062, .0012), hx("#7f8083"), .3)
        f.rise(.0022 * np.sqrt(np.clip(1 - (r / .0070) ** 2, 0, 1))).tint(line(r - .0082, .0010), .45)
    # smile pockets with arrowheads
    for s in (-1, 1):
        cx, cz = s * .108, 1.142
        X, Z = x - cx, z - cz
        cu = Z - 5.2 * X ** 2
        w = np.abs(X) < .040
        f.over(line(cu, .0030) * w, RED, .38).tint(line(cu + .0045, .0014) * w, .4).rise(.0014 * line(cu, .0032, .0016) * w)
        for t in (-1, 1):
            q = X * t - .040
            e = Z - 5.2 * .040 ** 2
            tri = np.maximum(np.maximum(-q - .002, np.abs(e - q * .35) - .0075 * (1 - q / .017)), q - .017)
            f.over(inside(tri), RED, .38).rise(.0010 * inside(tri, .0012))
    # his name, in case he forgets
    X, Z = x + .110, z - 1.190
    t = f.text("Earl", (-.110, 0, 1.190), (-1, 0, -.02), (0, 0, 1), .072, .05, (0, 1, 0))
    f.over(t, hx("#e3d3a6"), .4).rise(.0008 * t)
    sw, _ = poly(-X, Z, arc((0, .060), .082, 154, 206, 12))
    f.over(line(sw, .0012), hx("#e3d3a6"), .4)
    # advertising space
    b = a.sub(~front)
    x, y, z = b.P.T
    t1 = curved_text(x, z - 1.128, "EARL'S", .30, .185, .045, spacing=9)
    t2 = curved_text(x, z - 1.062, "GAS & GUNS", .42, .250, .035, spacing=7)
    t = np.maximum(t1, t2)
    halo = np.clip(gauss_like(b, t), 0, 1)
    b.over(halo, hx("#7d1f18"), .4).over(t, hx("#e8d6a2"), .38)
    u, _ = poly(x, z, [(-.115, 1.020), (.115, 1.020)])
    b.over(line(u, .0024) * (np.abs(x) < .115), hx("#e8d6a2"), .4)
    for s in (-1, 1):
        b.over(inside(star(x - s * .135, z - 1.030, .013)), hx("#e8d6a2"), .4)


def gauss_like(a, t, r=2.2):
    """Widens a mask by about r texels (outline of letters)."""
    f = np.zeros(len(a.c.P))
    f[a.i] = t
    g = a.c.L.blur(f, r)[a.i]
    return smoothstep(.10, .30, g)


def jeans(a):
    P = a.P
    x, y, z = P.T
    ax = np.abs(x)
    a.over(1, DENIM, .50)
    s = np.sign(x)
    leg = np.where(x < 0, S.C["legs"]["l"](P), S.C["legs"]["r"](P))
    hipx = .090 + .012 * smoothstep(.8, .4, z)
    ang = np.arctan2(ax - hipx, y + .004)  # 0 = front, 90 = outside
    # worn pale on the thighs, whiskers at the hip, seat
    f = smoothstep(.95, .25, np.abs(ang)) * smoothstep(.80, .66, z) * smoothstep(.42, .52, z)
    n = nz.fbm(P, 9, 4, .55, 501)
    a.over(np.clip(.62 * f + .25 * n * f, 0, .8), DENIM2)
    k = np.exp(-((z - .455) / .040) ** 2) * smoothstep(1.0, .3, np.abs(ang))
    a.over(.55 * k, hx("#8297ab"))
    seat = smoothstep(-.02, -.09, y) * smoothstep(.72, .78, z) * smoothstep(.87, .82, z) * smoothstep(.02, .05, ax)
    a.over(.35 * seat, DENIM2)
    # outseam, double stitched
    o = np.where(ax > hipx - .01, y + .004 + .0 * z, 9)
    a.tint(line(o, .0015), .35).rise(.0014 * smoothstep(.0, .0016, o) * smoothstep(.016, .012, o) - .0009 * line(o, .0012))
    for e in (.0045, .0100):
        a.over(.9 * stitch(o - e, z, .0010), THREAD)
    # inseam
    i = np.where((ax < hipx - .02) & (z < .77), y + .010, 9)
    a.tint(line(i, .0014), .4)
    a.over(.8 * stitch(i - .0045, z, .0010), THREAD)
    fr = a.sub((y > 0) & (z > .70))
    x, y, z = fr.P.T
    X = -x  # picture right
    d, t = poly(X, z, [(.0, .905), (.0, .80), (.003, .765)])
    fr.tint(line(d, .0013), .35).rise(-.0008 * line(d, .0014))
    d, t = poly(X, z, [(.026, .905), (.026, .825), (.020, .803), (.002, .790)])
    fr.over(.9 * stitch(d, t, .0010), THREAD).over(.9 * stitch(d - .0055, t, .0010), THREAD)
    for s_ in (-1, 1):
        d, t = poly(X * s_, z, [(.088, .905), (.093, .872), (.112, .852), (.150, .842), (.185, .840)])
        sd = np.where(z > np.interp(X * s_, [.08, .093, .112, .15, .19], [.88, .872, .852, .842, .840]), 1, -1)
        fr.tint(line(d, .0016), .35).over(.9 * stitch(d - .006, t, .0010) * (sd < 0), THREAD).over(.9 * stitch(d - .0115, t, .0010) * (sd < 0), THREAD)
        for q in ((.090, .884), (.176, .850)):
            r = np.hypot(X * s_ - q[0], z - q[1] + .008)
            fr.over(inside(r - .0038), hx("#a8622f"), .3).rise(.0012 * inside(r - .0034, .0012))
    bk = a.sub((a.P[:, 1] < 0) & (a.P[:, 2] > .66))
    x, y, z = bk.P.T
    d, t = poly(x, z, [(0, .90), (0, .74)])
    bk.tint(line(d, .0015), .35)
    for e in (.005, .0105):
        bk.over(.85 * stitch(d - e, z, .0010) * (x > 0), THREAD)
    d, t = poly(np.abs(x), z, [(0, .862), (.18, .888)])  # yoke seam
    bk.tint(line(d, .0014), .4).over(.85 * stitch(d - .005, t, .0010), THREAD)
    for s_ in (-1, 1):
        cx, cz = s_ * .092, .800
        u, v = x - cx, z - cz
        pts = [(-.050, .046), (.050, .046), (.046, -.034), (0, -.056), (-.046, -.034)]
        d, t = poly(u, v, pts, True)
        inn = (np.abs(u) < .050 - .05 * np.maximum(.0 - v, 0)) & (v < .046) & (v > -.056 + .47 * np.abs(u))
        bk.tint(line(d, .0014), .4).rise(.0016 * smoothstep(-.0005, .0012, np.where(inn, d, -d)))
        bk.over(.9 * stitch(d - .0050, t, .0010) * inn, THREAD).over(.9 * stitch(d - .0100, t, .0010) * inn, THREAD)
        q = v - .004 + .020 * np.abs(np.sin(u * 62.8)) - .012
        bk.over(.9 * (line(q, .0011) + line(q - .007, .0011)) * inn * (d > .012), THREAD)


def arms(c, m, x):
    a = Area(c, m)
    lab, D = a.label("sleeve_" + x, "rolled_" + x)
    s = "Left" if x == "l" else "Right"
    A, ax = SP[s + "UpperArm"], norm(SP[s + "LowerArm"] - SP[s + "UpperArm"])
    t = (a.P - A) @ ax
    X = SR[s + "UpperArm"][:, 0]
    q = a.P - A - t[:, None] * ax
    an = np.arctan2(q @ np.cross(ax, X), q @ X)
    a.over(1, TURQ, .40)
    r = a.sub(lab == 1)
    r.over(1, hx("#a9bdb0"), .45)
    tr = t[lab == 1]
    r.over(line(tr - .1775, .0020), RED, .4).over(.8 * stitch(tr - .2130, an[lab == 1] * .08, .0010), hx("#4b7d7a"))
    r.tint(line(tr - .140, .003), .5)
    # sleeve seam underneath
    d = (np.abs(((an - 1.2 + np.pi) % (2 * np.pi)) - np.pi)) * .07
    a.tint(line(d, .0014) * (lab == 0), .4).over(.8 * stitch(d - .005, t, .0010) * (lab == 0), hx("#235454"))
    # bolts where the arm hangs on the body
    bolts(a, t - .026, an, .072, 7, 11 + (x == "r"))


def bolts(a, t, an, r, n, seed, size=.0062):
    k = 2 * np.pi / n
    u = ((an + seed + k / 2) % k - k / 2) * r
    d = np.hypot(t, u)
    a.over(inside(d - size), STEEL * 1.2, .45, .6).rise(.0030 * np.clip(1 - (d / size) ** 4, 0, 1) - .0008 * line(d - size, .0016))
    a.over(.8 * line(d - size, .0014), hx("#1c1511"))
    a.over(inside(d - size) * smoothstep(-.2, .5, nz.fbm(a.P, 160, 3, .6, seed)), RUST, .9, 0)
    a.put("rusty", 1.0 * inside(d - size - .001))
    a.put("keep", inside(d - size - .001))


def fore(c, m, x):
    a = Area(c, m)
    lab, D = a.label("skin_" + x, "gauntlet_" + x, "gauntstrap_" + x)
    s = "Left" if x == "l" else "Right"
    E, W = SP[s + "LowerArm"], SP[s + "Hand"]
    R = SR[s + "LowerArm"]
    t = (a.P - E) @ R[:, 1]
    q = a.P - E - t[:, None] * R[:, 1]
    an = np.arctan2(q @ R[:, 2], q @ R[:, 0])
    skin(a.sub(lab == 0))
    g = a.sub(lab == 1)
    g.over(1, hx("#4a2b18"), .46)
    l1 = np.linalg.norm(W - E)
    tg, ag = t[lab == 1], an[lab == 1]
    e = l1 - tg  # from the hand upwards
    g.over(.85 * stitch(e - .0035 + .0, ag * .055, .0010), hx("#c9a36a")).over(.85 * stitch(e - .0630, ag * .05, .0010), hx("#c9a36a"))
    for k in range(5):
        d = star((((ag + k * 2 * np.pi / 5) + np.pi) % (2 * np.pi) - np.pi) * .052, e - .0335, .0085)
        g.over(.9 * inside(d), hx("#a07a43")).rise(-.0008 * inside(d, .001))
    b = a.sub(lab == 2)
    b.over(1, hx("#2c1a10"), .42)
    ab, tb = an[lab == 2], t[lab == 2]
    k = (ab + np.pi) / (2 * np.pi) * 18
    u, v = ((k % 1) - .5) * 2 * np.pi * .056 / 18, np.minimum(np.abs(tb - l1 + .049), np.abs(tb - l1 + .018))
    d = np.hypot(u, v)
    b.over(inside(d - .0030), SILVER, .28, .3).rise(.0014 * np.sqrt(np.clip(1 - (d / .0032) ** 2, 0, 1)))
    if x == "l":  # tattoo, applied at the factory
        n = R[:, 0] * -.55 + V(0, .75, .1)
        n = norm(n - n @ R[:, 1] * R[:, 1])
        k = a.sub((lab == 0) & (q @ n > .012))
        o = E + R[:, 1] * .098
        rt = np.cross(R[:, 1], n)
        if rt @ V(-1, 0, 0) < 0:
            rt = -rt
        up = -R[:, 1] if R[2, 1] < 0 else R[:, 1]
        rt = np.cross(up, n) * -1
        rt = rt if rt @ V(-1, 0, 0) > 0 else -rt
        X, Y = (k.P - o) @ rt, (k.P - o) @ up
        ink = hx("#24424a")
        h = heart(X, Y, .024)
        k.over(.55 * inside(h), hx("#a3382e")).over(.85 * line(h, .0015), ink)
        ban = np.maximum(np.abs(X) - .031, np.abs(Y + .002 + 6 * X ** 2 - .003) - .0075)
        k.over(.9 * inside(ban), hx("#cdb58c")).over(.85 * line(ban, .0012), ink)
        k.over(.92 * k.text("MOM", o + up * -.001, rt, up, .034, .07), ink)
        for s_ in (-1, 1):
            w = star(X - s_ * .037, Y - .018, .0060)
            k.over(.8 * inside(w), ink)


def skin(a, blush=0.0):
    a.over(1, SKIN * (1 + .10 * nz.fbm(a.P, 6, 3, .5, 511))[:, None], .36)
    if blush:
        a.over(blush, BLUSH)


def head(c, m):
    a = Area(c, m)
    P = a.P
    x, y, z = P.T
    M = S.C["mouth"]
    lab, D = a.label("face", "eyes", "teeth", "tache", "brows")
    hl = S.C["hairline"](P)
    skin(a)
    # airbrush: cheeks, nose, chin, ears
    ch = np.zeros(len(P))
    for s, sg, k in SIDES:
        e, r = S.C["eye_" + k]
        ch = np.maximum(ch, np.exp(-(((x - sg * .066) / .024) ** 2 + ((z - e[2] + .042) / .021) ** 2)) * (y > .04))
    ch = np.maximum(ch, .8 * np.exp(-((x / .015) ** 2 + ((z - M["zt"] - .036) / .014) ** 2)) * (y > M["front"]))
    ch = np.maximum(ch, .45 * np.exp(-((x / .026) ** 2 + ((z - M["zb"] + .034) / .012) ** 2)) * (y > .08))
    a.over(.62 * ch * (.85 + .3 * nz.fbm(P, 20, 2, .5, 521)), BLUSH)
    # blue shadow of a beard he never had
    b = smoothstep(M["zt"] + .030, M["zt"] + .004, z) * smoothstep(1.372, 1.392, z) * smoothstep(-.005, .045, y)
    a.over(.30 * b, hx("#6f6660"))
    # creases: laughter lines, chin, under the eyes
    n = a.N
    cav = np.clip(-c.cavity(2.2)[a.i], 0, 1)
    a.over(.45 * cav * (lab == 0), hx("#7a3b28"))
    # lips
    zm = S.mouth_z(x)
    lip = (lab == 0) & (np.abs(x) < M["hw"] + .001) & (y > M["front"] - .030)
    up = inside(np.abs(z - (M["o1"] + (M["corner"][2] - M["o1"]) * (x / M["hw"]) ** 2 + .004)) - .0055 * np.sqrt(np.clip(1.02 - (x / M["hw"]) ** 2, 0, 1)), .0012)
    lo = inside(np.abs(z - (M["o0"] + (M["corner"][2] - M["o0"]) * (x / M["hw"]) ** 2 - .0048)) - .0062 * np.sqrt(np.clip(1.02 - (x / M["hw"]) ** 2, 0, 1)), .0012)
    a.over(.88 * np.maximum(up, lo) * lip, LIP, .24)
    # hair
    h = smoothstep(-.0012, .0018, hl) * (lab == 0)
    a.over(h, HAIR, .40)
    q = nz.warp(P, 16, .006, 63)
    g = np.sin(q[:, 2] * 150 + q[:, 1] * 210)
    a.tint(h, 1 + .55 * g[:, None] * np.ones(3))
    for k in (3, 4):
        w = (lab == k).astype(float)
        a.over(w, HAIR * .9, .38)
    a.tint((lab >= 3).astype(float), (1 + .45 * np.sin(nz.warp(P, 30, .003, 61)[:, 2] * 420 + np.abs(x) * 130))[:, None] * np.ones(3))
    # teeth
    k = lab == 2
    gap = np.abs(((x / .0125 + .5) % 1) - .5) * .0125
    a.over(k, hx("#e6dfc8"), .17)
    a.over(.80 * k * line(gap, .0009, .0007), hx("#5a4634")).over(.9 * k * line(z - zm, .0012, .0008), hx("#2c1a14"))
    a.over(.55 * k * smoothstep(.006, .013, np.abs(z - zm)), hx("#a8875a"))
    gold = k & (z > zm) & (np.abs(x + .0125) < .0060)
    a.over(gold, hx("#c79a35"), .18)
    # eyes: blue, surprised
    for s, sg, kx in SIDES:
        e, r = S.C["eye_" + kx]
        d = norm(P - e)
        look = norm(V(-.02 * sg, 1, -.055))
        th = np.degrees(np.arccos(np.clip(d @ look, -1, 1)))
        k = (lab == 1) & (x * sg > 0)
        a.over(k, hx("#e9e6da"), .12)
        a.over(k * smoothstep(33.5, 32, th), hx("#24303a"), .12).over(k * smoothstep(30, 28.5, th), hx("#3f7fae"), .12)
        ray = np.arctan2(d @ V(1, 0, 0), d @ V(0, 0, 1))
        a.over(.45 * k * smoothstep(29, 27, th) * smoothstep(-.1, .8, np.sin(ray * 15)), hx("#9ec3d6"))
        a.over(k * smoothstep(14.5, 13, th), hx("#0b0a0a"), .10)
        gl = np.degrees(np.arccos(np.clip(d @ norm(look + V(-.20, 0, .20)), -1, 1)))
        a.over(k * smoothstep(6.5, 5.2, gl), hx("#f4f2ea"), .12)
        # lashes and lids
        de = np.linalg.norm(P - e, axis=1) - r
        rim = (lab == 0) & (y > .04)
        ed = np.where(rim, S.C["eyes"](P), 9)
        lid = smoothstep(.0052, .0022, ed) * smoothstep(-.35, .10, (P - e)[:, 2] / r) * (np.abs(x - e[0]) < r * 1.7)
        a.over(.90 * lid, hx("#2a1810"), .35)
        lid = smoothstep(.0040, .0018, ed) * smoothstep(.10, -.35, (P - e)[:, 2] / r) * (np.abs(x - e[0]) < r * 1.7)
        a.over(.60 * lid, hx("#7c4433"))
        # he has been crying rust since 1964
        k = rim & (np.abs(x - e[0]) < r * .75) & (z < e[2]) & (ed < .0040)
        a.put("rusty", .95 * k)
        a.put("keep", .9 * ((lab == 1) & (x * sg > 0)))
    a.put("keep", .97 * (lab == 2))
    q = np.hypot(x / (M["hw"] + .016), (z - zm) / .031)
    near = smoothstep(1.55, .95, q) * (y > .05)
    for s, sg, kx in SIDES:
        e, r = S.C["eye_" + kx]
        near = np.maximum(near, .85 * smoothstep(r * 2.6, r * 1.5, np.linalg.norm(P - e, axis=1)))
    c.calm[a.i] = .42 * (1 - near) + .03 * near
    c.dim[a.i] = .12
    ear = np.linalg.norm((P - V(0, .5 * (S.C["ears"][0] + S.C["ears"][1]), .5 * (S.C["ears"][2] + S.C["ears"][3]))) * [0, 1, .75], axis=1)
    a.over(.40 * smoothstep(.036, .010, ear) * (np.abs(x) > .080) * (h < .5), BLUSH)


def hands(c, m, x):
    a = Area(c, m)
    s = "Left" if x == "l" else "Right"
    skin(a)
    cav = np.clip(-c.cavity(1.8)[a.i], 0, 1)
    a.over(.50 * cav, hx("#7a3b28"))
    pal = np.clip(a.N @ SR[s + "Hand"][:, 2], 0, 1) ** 1.5
    a.over(.22 * pal, BLUSH)
    for f, r in (("Thumb", .0118), ("Index", .0100), ("Middle", .0104), ("Ring", .0098), ("Little", .0086)):
        for j in ("Proximal", "Intermediate", "Distal") if f != "Thumb" else ("Proximal", "Distal"):
            o, R = SP[s + f + j], SR[s + f + j]
            q = (a.P - o) @ R
            near = np.hypot(q[:, 0], q[:, 2]) < .021
            if j != "Proximal" or f == "Thumb":
                k = line(q[:, 1] - .0016 * np.sin(q[:, 0] * 500), .0011, .0008) + .7 * line(q[:, 1] - .0045, .0008, .0007)
                a.over(.55 * k * near * (q[:, 2] > .001), hx("#6d3222")).over(.40 * k * near * (q[:, 2] < -.002), hx("#6d3222"))
        # nails
        o, R = SP[s + f + "Distal"], SR[s + f + "Distal"]
        q = (a.P - o) @ R
        L = {"Thumb": .030, "Index": .0245, "Middle": .0255, "Ring": .0250, "Little": .0215}[f]
        e = ((np.abs(q[:, 0]) / (r * .62)) ** 2.6 + (np.abs(q[:, 1] - L * .72) / (r * .80)) ** 2.6 + 1e-9) ** (1 / 2.6)
        k = (q[:, 2] < -.0015) & (np.hypot(q[:, 0], q[:, 2]) < .020)
        a.over(.85 * inside((e - 1) * r, .0012) * k, hx("#e0b79c"), .20).over(.65 * line((e - 1) * r, .0010) * k, hx("#6d3222"))
        a.over(.7 * inside((e - .95) * r, .001) * k * smoothstep(L * .72 + r * .42, L * .72 + r * .60, q[:, 1]), hx("#e8dcc4"))
    raw_faces(a, c.x["cap"][a.i])


def raw_faces(a, k):
    """Broken faces of solid pieces: glass and resin."""
    k = smoothstep(.35, .65, k)
    n = nz.fbm(a.P, 120, 3, .6, 531)
    a.over(k, GLASS * (.75 + .5 * n)[:, None], .8)
    a.put("keep", k)


def hat(c, m):
    a = Area(c, m)
    R, o = S.hat_frame()
    q, n = (a.P - o) @ R, a.N @ R
    lab, D = a.label("brim", "crown", "ribbon")
    r = ((np.abs(q[:, 0]) / S.BA) ** 2.25 + (np.abs(q[:, 1]) / S.BB) ** 2.25 + 1e-9) ** (1 / 2.25)
    a.over(1, CREAM, .44)
    under = (n[:, 2] < 0) & (lab == 0)
    a.tint(.65 * under, (.80, .76, .70))
    # shaded creases
    cav = np.clip(-c.cavity(3.0)[a.i], 0, 1)
    a.over(.50 * cav, hx("#7a5f3c"))
    dent = smoothstep(.215, .190, q[:, 2]) * (n[:, 2] > .4) * (lab == 1) * (q[:, 2] > .12)
    a.over(.40 * dent, hx("#8a6f48"))
    a.over(smoothstep(.962, .972, r), hx("#5c3820"), .42).tint(line((r - .962) * .29, .0014), .4)
    a.over(.8 * stitch((r - .945) * .29, np.arctan2(q[:, 0], q[:, 1]) * .31, .0010), hx("#8a6a40"))
    b = a.sub(lab == 2)
    e = q[lab == 2][:, 2] - .026 - .010 * (q[lab == 2][:, 1] / .13)
    b.over(1, hx("#6b2418"), .36).over(line(np.abs(e) - .0125, .0014), hx("#d9b45c"), .3)
    s = np.arctan2(q[lab == 2][:, 0], q[lab == 2][:, 1]) * .125
    k = np.abs(((s / .030) % 1) - .5) * .030
    d = np.abs(k) + np.abs(e) - .0075
    b.over(inside(d), hx("#d9b45c"), .3).over(inside(d + .0035), hx("#23585a"), .34).rise(.0006 * inside(d, .001))
    # sweat came through the band. nobody knows how
    w = smoothstep(.050, .046 + .0, q[:, 2] - .012 * nz.fbm(a.P, 22, 3, .55, 541)) * (lab == 1) * (q[:, 2] > .02)
    a.over(.40 * w, hx("#8a6a3c")).over(.5 * line(q[:, 2] - .012 * nz.fbm(a.P, 22, 3, .55, 541) - .049, .0022, .0015) * (lab == 1), hx("#6b4d28"))
    ins = S.C["hatcavity"](a.P) < .0012
    a.over(ins * 1.0, GLASS * (.55 + .4 * nz.fbm(a.P, 60, 3, .6, 551))[:, None], .85)
    a.put("keep", ins * 1.0)
    # water that stood in the brim has found a way
    a.put("sooty", .55 * line((r - .985) * .29, .004) * (nz.fbm(a.P, 16, 2, .5, 553) > .15))


def scarf(c, m):
    a = Area(c, m)
    a.over(1, SCARF, .44)
    f1, f2, cell = nz.worley(a.P, 34, 561)
    w = nz.fbm01(a.P, 30, 3, .6, 562)
    a.over(.85 * smoothstep(.235, .20, f1) * smoothstep(.25, .45, w), hx("#e2d3b4")).over(.8 * line((f1 - .33) / 34, .0009) * smoothstep(.25, .45, w), hx("#e2d3b4"))
    cav = np.clip(-c.cavity(2.4)[a.i], 0, 1)
    a.tint(cav, .35)


def boots(c, m, x):
    a = Area(c, m)
    F, o, up = S.C["bootframe_" + x]
    p = (a.P - o) @ F
    lab, D = a.label("upper_" + x, "sole_" + x, "spur_" + x, "strap_" + x)
    base = V(0, .002, .095) - up * .02
    q = p - base
    t = q @ up
    w = q - t[:, None] * up
    an = np.arctan2(w[:, 0], w[:, 1])  # 0 = front, + = outside
    top = .366 - .044 * np.exp(-(np.arctan2(w[:, 0], np.abs(w[:, 1])) / .42) ** 2)
    rad = np.interp(t, [0, .1, .17, .24, .375], [.055, .061, .072, .081, .090])
    a.over(1, BOOT, .34)
    u = a.sub(lab == 0)
    p_, t_, an_, top_, r_ = (v[lab == 0] for v in (p, t, an, top, rad))
    foot = (t_ < .055 + .35 * np.maximum(p_[:, 1], 0)) & (t_ < .13)
    # ---- vamp
    v = .066 + .55 * p_[:, 1] + .30 * np.abs(p_[:, 0]) - .012  # height of its upper edge
    dv = p_[:, 2] - (.128 - 1.4 * np.maximum(np.abs(np.arctan2(p_[:, 0], p_[:, 1] + .03)) - .55, 0) * .05)
    vamp = (dv < 0) & (p_[:, 1] > -.030)
    u.over(.85 * vamp, BOOT2, .28)
    k = np.where(p_[:, 1] > -.030, dv, 9)
    u.over(line(k, .0016), hx("#d6b27a"), .4)
    for e in (.0055, .0105):
        u.over(.9 * stitch(k - e, an_ * .06, .0010, .0085), hx("#e0c28c"))
    # wing tip
    X, Y = p_[:, 0], p_[:, 1]
    wt = Y - (.122 - .030 * np.abs(X) / .035 + .016 * np.exp(-(X / .008) ** 2))
    tk = (p_[:, 2] < .10) & (Y > .04)
    u.over(.85 * smoothstep(0, .0012, wt) * tk, hx("#5d2013"), .30)
    u.over(line(wt, .0014) * tk, hx("#d6b27a"), .4)
    for e in (-.0055, -.0100):
        u.over(.9 * stitch(wt - e, X, .0010, .0080) * tk, hx("#e0c28c"))
    for (cx, cy, r) in ((0, .140, .0060), (-.012, .136, .0040), (.012, .136, .0040), (0, .152, .0036)):
        d = np.hypot(X - cx, Y - cy) - r
        u.over(.9 * line(d, .0011) * tk, hx("#e0c28c"))
    # ---- shaft: flames in four rows, a star in front, scalloped collar
    sh = (dv > .008) | (Y < -.030)
    s = sh & (lab[lab == 0] == 0)
    fl = .062 * np.abs(np.cos(an_ * 1.0)) ** .8 + .020 * np.abs(np.sin(an_ * 2)) - .040
    for j, col in enumerate(("#e6cf9a", "#d08a3c", "#e6cf9a", "#7fa39a")):
        d = (t_ - (.118 + .0125 * j) - fl * 1.25) / 1.45
        u.over(.95 * line(d, .0019) * s, hx(col), .38).rise(.0007 * line(d, .0020, .0012) * s)
        d = (t_ - (.300 - .0125 * j) + fl * .55) / 1.15
        u.over(.95 * line(d, .0019) * s, hx(col), .38).rise(.0007 * line(d, .0020, .0012) * s)
    col_ = top_ - t_
    u.over(smoothstep(.0245, .0235, col_) * s, hx("#e0cda0"), .40).over(line(col_ - .0245, .0014) * s, hx("#3c140b"))
    u.over(.9 * stitch(col_ - .0200, an_ * .09, .0010) * s, hx("#8a5a30")).over(.9 * stitch(col_ - .0060, an_ * .09, .0010) * s, hx("#8a5a30"))
    for k0 in (0, np.pi):
        da = ((an_ - k0 + np.pi) % (2 * np.pi) - np.pi) * r_
        d = star(da, t_ - .2275, .0330)
        u.over(inside(d) * s, hx("#e6d5a8"), .36).over(line(d, .0017) * s, hx("#3c140b"), .4).rise(.0010 * inside(d, .0012) * s)
        u.over(.9 * stitch(d + .0055, da + t_, .0009, .0075) * s, hx("#a5452c"))
    for g in (-1, 1):  # side seams and pull straps
        da = ((an_ - g * np.pi / 2 + np.pi) % (2 * np.pi) - np.pi) * r_
        u.over(line(da, .0034) * s, hx("#d6b27a"), .4).rise(.0014 * line(da, .0034, .0018) * s)
        ps = np.maximum(np.abs(da) - .0135, np.abs(col_ - .026) - .030)
        u.over(inside(ps) * s, hx("#5d2013"), .40).rise(.0018 * inside(ps, .0016) * s).over(.9 * stitch(ps + .0035, col_ + da, .0010) * s, hx("#e0c28c"))
    # ---- sole and heel
    b = a.sub(lab == 1)
    z = p[lab == 1][:, 2]
    y = p[lab == 1][:, 1]
    b.over(1, SOLE, .62)
    sz = S.sole_z(y)
    b.over(.55 * inside(np.abs(z - sz) - .0068), hx("#3a2517"))
    b.over(.85 * line(z - sz - .0085, .0024) * dash(np.arctan2(p[lab == 1][:, 0], y - .05) * .09, .0085), hx("#c9b083"))
    hl = (y < -.004) & (z < .036)
    b.tint(.6 * hl * line(((z / .0075) % 1 - .5) * .0075, .0010), .4)
    # ---- spurs
    b = a.sub(lab >= 2)
    st = lab[lab >= 2] == 3
    b.over(1, STEEL * 1.25, .38, .25)
    b.over(st * 1.0, hx("#3b2114"), .5, 0)
    n = smoothstep(-.35, .35, nz.fbm(b.P, 55, 4, .6, 571))
    b.over(.80 * n * ~st, RUST * (.6 + .8 * nz.fbm01(b.P, 120, 3, .6, 572))[:, None], .92, 0)
    b.put("rusty", .9 * ~st)
    b.put("keep", ~st * 1.0)
    return F, o, up, base


def scribbles(c, names):
    """Things people did to him."""
    # right boot, outside: a heart, later regretted
    F, o, up = S.C["bootframe_r"]
    base = V(0, .002, .095) - up * .02
    a = Area(c, np.isin(c.L.part, [names.index("shin_r")]))
    q = (a.P - o) @ F - base
    t = q @ up
    w = q - t[:, None] * up
    an = np.arctan2(w[:, 0], w[:, 1])
    X, Y = -(an - 1.08) * .069 * 1.0, t - .172   # seen from outside, front is at picture right on his right boot
    X = -X
    k = np.abs(an - 1.08) < 1.1
    jit = lambda s: .0011 * nz.fbm(a.P, 45, 2, .5, s)
    d = np.minimum(np.abs(heart(X + jit(1), Y + jit(2), .036)), 9)
    cut = line(d, .0011, .0008)
    tx = lambda txt, x0, y0, wd: decal2(X + jit(3), Y + jit(4), txt, x0, y0, wd)
    cut = np.maximum(cut, np.maximum(tx("RON", 0, .0135, .038), tx("+ DEB", 0, -.0060, .043)))
    d1, _ = poly(X, Y, [(-.043, -.020), (-.004, .003), (.040, .030)])
    d2, _ = poly(X, Y, [(-.040, .026), (.002, .002), (.044, -.026)])
    d3, _ = poly(X, Y, [(-.041, .021), (.006, -.003), (.042, -.029)])
    cut = np.maximum(cut, .95 * np.maximum(np.maximum(line(d1, .0014), line(d2, .0014)), line(d3, .0010)))
    a.over(.92 * cut * k, hx("#c4b79c"), .8).rise(-.0009 * cut * k)
    # left boot, outside: paperwork
    F, o, up = S.C["bootframe_l"]
    a = Area(c, np.isin(c.L.part, [names.index("shin_l")]))
    q = (a.P - o) @ F - base
    t = q @ up
    w = q - t[:, None] * up
    an = np.arctan2(w[:, 0], w[:, 1])
    X, Y = -(an - 1.15) * .069, t - .178
    k = (np.abs(an - 1.15) < 1.1) * smoothstep(-.55, .05, nz.fbm(a.P, 38, 4, .6, 581))
    s = np.maximum(np.maximum(decal2(X, Y, "LAST INSPECTED", 0, .0085, .074, .03), decal2(X, Y, "JUNE 1971", 0, -.0065, .052, .03)), line(np.maximum(np.abs(X) - .043, np.abs(Y - .001) - .019), .0009))
    a.over(.82 * s * k, hx("#e4dfd0"), .6)


def decal2(X, Y, txt, x0, y0, width, stroke=.0):
    img = paint.text_mask(txt, 120, stroke, 3)
    h, w = img.shape
    u, v = (X - x0) / width + .5, .5 - (Y - y0) / (width * h / w)
    ok = (u > 0) & (u < 1) & (v > 0) & (v < 1)
    out = np.zeros(len(X))
    out[ok] = map_coordinates(img, [v[ok] * h - .5, u[ok] * w - .5], order=1, mode="constant")
    return out


def holster(c, m):
    a = Area(c, m)
    lab, D = a.label("holster", "holster_loops", "holster_hang")
    R, o = S.gun_frame()
    a.over(1, HOLST, .44)
    a.over(lab == 1, hx("#4a2814"), .42).over(lab == 2, GUNB, .45)
    x, y, z = a.P.T
    e = np.maximum(np.abs(y + .004) - .072, np.abs(z - .748) - .096)
    sk = (lab == 0) & (np.abs(x - .1945) < .009)
    a.over(.9 * sk * stitch(e + .0065, y + z, .0010), hx("#d2a86c")).tint(sk * smoothstep(-.004, 0, e), .5)
    t = (a.P - o) @ S.GUN_AXIS
    k = lab == 1
    for tc in (.010, .062, .128):
        a.over(.9 * k * stitch(np.abs(t - tc) - .0072, y * 1.0 + x, .0009, .0075), hx("#d2a86c"))
    bd = (lab == 0) & ~sk
    f = np.abs(np.sin((t * 1.0 + .35 * y) * 95)) * np.abs(np.sin((t - .35 * y) * 95))
    a.tint(.45 * bd * smoothstep(.10, .02, f), .4).rise(-.0006 * bd * smoothstep(.14, .02, f))
    ins = S.C["holster_mouth"](a.P) < .0010
    a.over(ins, hx("#1c120c"), .8)


def revolver(c, m):
    a = Area(c, m)
    R, o = S.gun_frame()
    q = (a.P - o) @ R
    G = S.C["gunparts"]
    g = G["grip"](q) < np.minimum(G["metal"](q), G["cyl"](q)) - .0004
    g &= (q[:, 2] < .012) & (q[:, 1] < -.045)
    a.over(1, STEEL * .8, .30, .55)
    a.over(g, hx("#d9c7a0"), .32, 0)
    d = np.hypot(q[:, 1] + .080, q[:, 2] + .030) - .0060
    a.over(inside(d) * g, BRASS, .3, .3)
    a.over(.5 * g * smoothstep(-.1, .6, nz.fbm(q * [1, 1, .3], 60, 3, .6, 591)), hx("#8a7248"))
    cav = np.clip(-c.cavity(1.8)[a.i], 0, 1)
    a.over(.7 * cav, hx("#0f0d0c"), .7)
    n = smoothstep(.05, .5, nz.fbm(a.P, 60, 4, .6, 592)) * ~g
    a.over(.75 * n, RUST2 * 1.4, .9, 0)
    a.put("rusty", .4 * n)


def cigarette(c, m):
    a = Area(c, m)
    c0, d, L, r = S.C["cig"]
    t = (a.P - c0) @ d
    a.over(1, hx("#e2dccb"), .55)
    a.over(smoothstep(.030, .029, t), hx("#b5793a"), .5).over(line(t - .0305, .0012), hx("#c9a24a"), .35)
    a.over(smoothstep(L - .013, L - .011, t), hx("#2b2724"), .9).over(line(t - L + .0135, .0020), hx("#b34a1c"), .6)
    a.over(.8 * smoothstep(L - .006, L - .003, t), hx("#8f8a82"), .95)
    a.over(.45 * smoothstep(.1, .6, nz.fbm(a.P, 90, 3, .6, 595)), hx("#a89878"))


def raw_patch(c, m):
    """The inside of the mould: chopped strands in yellow resin. Local metres in x and z."""
    a = Area(c, m)
    x, z = a.P[:, 0] - 5.0, a.P[:, 2]
    n = 640
    W = 0.42
    rng = np.random.default_rng(7)
    from PIL import Image, ImageDraw
    acc = np.zeros((n, n), np.float32)
    for layer in range(5):
        im = Image.new("L", (n * 2, n * 2), 0)
        dr = ImageDraw.Draw(im)
        for _ in range(620):
            p = rng.uniform(-.1, 1.1, 2) * n * 2
            an, L = rng.uniform(0, np.pi), rng.uniform(26, 44) / 1000 / W * n * 2
            e = p + L * np.array([np.cos(an), np.sin(an)])
            dr.line([tuple(p), tuple(e)], fill=int(rng.uniform(110, 255)), width=3)
        q = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255
        acc = np.maximum(acc * .80, q)
    f = map_coordinates(acc, [z / W * n - .5, x / W * n - .5], order=1, mode="nearest")
    g = nz.fbm(a.P, 14, 4, .6, 601)
    a.over(1, GLASS * (.42 + .75 * f + .22 * g)[:, None], np.clip(.58 - .25 * smoothstep(.1, .6, g) + .2 * f, .25, .9))
    a.over(.55 * smoothstep(.05, .7, nz.fbm(a.P, 7, 4, .6, 602)), hx("#5a4422"), .7)
    a.over(.60 * smoothstep(.35, .7, nz.fbm(a.P * [1, 1, .25], 24, 3, .6, 603)), RUST2, .85)
    a.over(.5 * smoothstep(.30, .7, nz.fbm(a.P, 19, 3, .6, 604)), hx("#1f1a12"), .8)
    a.rise(.0011 * f + .0009 * g)
    a.put("keep", 1.0)
    c.ao[a.i] = .60


def edge_patch(c, m):
    """The broken wall, outside (z = 0) to inside, 7 mm stretched to 32."""
    a = Area(c, m)
    x, v = a.P[:, 0] - 7.0, a.P[:, 2] / .032
    q = np.stack([x, 0 * x, v * .032 * 3.2], -1)
    lay = nz.fbm(q * [.12, 1, 1], 190, 3, .6, 611)
    f = nz.fbm(q * [.05, 1, 1], 420, 2, .6, 612)
    w = v + .05 * nz.fbm(q, 60, 3, .6, 613)
    a.over(1, GLASS * np.clip(.95 + .55 * lay + .35 * f, .25, 2)[:, None], .80)
    a.over(smoothstep(.20, .13, w), GEL, .5).over(smoothstep(.085, .05, w), PRIMER * .9, .5)
    a.over(.75 * smoothstep(.60, .98, w + .15 * lay), hx("#4a3719"), .85)
    a.over(.55 * smoothstep(.15, .6, nz.fbm(q, 26, 3, .6, 614)), RUST2 * 1.2, .9)
    a.rise(.0008 * lay + .0005 * f)
    a.put("keep", 1.0)
    c.ao[a.i] = .82


# ---------------------------------------------------------------- weather
def runs(P, src, cen, seed, length=.22, du=.0026, dz=.0030, rmin=.02):
    """Whatever starts at `src` runs down the surface. cen: function z -> axis (x, y) of the body part."""
    ax = cen(P[:, 2])
    dx, dy = P[:, 0] - ax[:, 0], P[:, 1] - ax[:, 1]
    r = max(np.median(np.hypot(dx, dy)), rmin)
    u = np.arctan2(dx, dy) * r + .0045 * nz.fbm(np.stack([0 * dx, dx * .4 + dy * .4, P[:, 2]], -1), 13, 2, .5, seed)
    z0 = P[:, 2].min()
    nu, n_z = int(np.ceil(2 * np.pi * r / du)) + 3, int(np.ceil(np.ptp(P[:, 2]) / dz)) + 3
    fu, fz = (u + np.pi * r) / du + 1, (P[:, 2] - z0) / dz + 1
    iu, iz = np.clip(np.round(fu).astype(int), 0, nu - 1), np.clip(np.round(fz).astype(int), 0, n_z - 1)
    G = np.zeros((nu, n_z))
    np.maximum.at(G, (iu, iz), src)
    U = np.stack([np.arange(nu) * du, np.zeros(nu), np.full(nu, seed * 1.7)], -1)
    n1, n2 = nz.fbm(U, 45, 3, .6, seed), nz.fbm(U, 170, 2, .6, seed + 1)
    ln = length * np.clip(.42 + .9 * n1 + .7 * n2, .05, 1.8)
    gain = np.clip(.35 + 1.0 * n2 + .9 * n1, 0, 1)
    k = np.exp(-dz / ln)
    D = np.zeros_like(G)
    run = np.zeros(nu)
    for j in range(n_z - 1, -1, -1):
        s = G[:, j] * gain
        run = np.maximum(run * k, s)
        run = np.maximum(run, .985 * .5 * (np.roll(run, 1) + np.roll(run, -1)) * k) if j % 7 == 0 else run
        D[:, j] = run
    D = gaussian_filter(D, (.55, .8), mode=("wrap", "nearest"))
    return map_coordinates(D, [np.clip(fu, 0, nu - 1), np.clip(fz, 0, n_z - 1)], order=1)


def axis_of(*pts):
    """Polyline of joints -> function z -> (x, y)."""
    p = np.array(sorted([tuple(q) for q in pts], key=lambda q: q[2]))
    return lambda z: np.stack([np.interp(z, p[:, 2], p[:, 0]), np.interp(z, p[:, 2], p[:, 1])], -1)


BODY = {}
for _n in ("chest", "belly", "back", "shoulder_l", "shoulder_r", "thigh_l", "thigh_r", "pelvis"):
    BODY[_n] = "trunk"
for _x in "lr":
    BODY.update({"shin_" + _x: "boot_" + _x, "foot_" + _x: "boot_" + _x, "upper_arm_" + _x: "arm_" + _x, "forearm_" + _x: "fore_" + _x})
    for _f in ("hand", "thumb", "thumb_2", "index", "index_2", "fingers", "fingers_2"):
        BODY["%s_%s" % (_f, _x)] = "hand_" + _x
for _n in ("face", "chin", "headback", "neck"):
    BODY[_n] = "head"
for _n in ("hat", "kerchief", "holster", "revolver", "cigarette", "raw", "edge"):
    BODY[_n] = _n


def weather(c, body):
    P, N = c.P, c.N
    names = np.array(sorted(set(BODY.values())))
    bid = np.array([list(names).index(BODY[n]) for n in c.names])[c.L.part]
    real = ~np.isin(bid, [list(names).index("raw"), list(names).index("edge")])
    paintable = real * (1 - np.clip(c.keep, 0, 1))
    up = smoothstep(.10, .95, N[:, 2])
    down = smoothstep(.0, -.8, N[:, 2])
    seam, cell = np.full(len(P), 9.0), np.full(len(P), 9.0)
    D = pickle.load(open(WORK / "earl_pieces.pkl", "rb"))["cracks"]
    for b, k in D.items():
        m = np.nonzero(bid == list(names).index(b))[0]
        ck = Cracks.load(k)
        seam[m] = ck.seam(P[m])
        cell[m] = ck.cells(P[m])[0] if not b.startswith("hand") else 9
    say("cracks")
    # ---- sun: chalky and pale above, dirty gloss below
    n1, n2 = nz.fbm(P, 5, 4, .55, 701), nz.fbm(P, 28, 4, .6, 702)
    sun = np.clip(.34 + .55 * up + .22 * smoothstep(-.2, .3, N[:, 2]) + .20 * n1 + .10 * n2 - .10 * down, 0, 1) * real * c.fade
    l = (c.alb @ np.array([.2126, .7152, .0722]))[:, None]
    pale = c.alb * .42 + (l * .88 + .085) * np.array([1.05, 1.0, .90]) * .58
    c.over(.80 * sun * (.55 + .45 * c.calm), pale)
    c.rough = np.where(real, np.clip(c.rough + .34 * sun + .06 * n2 - .06 * down, .16, .95), c.rough)
    # yellowed clear coat, mottled
    c.over(.24 * smoothstep(-.1, .7, nz.fbm(P, 3.2, 3, .5, 703)) * real, c.alb * np.array([1.02, .90, .66]))
    # ---- flash lines of the mould
    for b, ax, w in (("trunk", 1, -.006), ("hat", None, 0)):
        if ax is None:
            continue
        m = (bid == list(names).index(b)) & (np.abs(P[:, 0]) > .06)
        d = np.where(m, P[:, 1] - w + .0012 * nz.fbm(P, 30, 2, .5, 704), 9)
        c.hgt += .0010 * line(d, .0018, .0016)
        c.over(.35 * line(d, .0014, .001), c.alb * .6)
    # ---- a different blue, a different pink: repairs
    for ctr, r, col, on in ((V(.135, .06, .60), (.040, .10, .055), hx("#435a78"), "trunk"), (V(-.05, -.12, 1.06), (.055, .08, .032), hx("#5f9691"), "trunk"), (V(.42, .05, 1.36), (.05, .05, .030), hx("#d39a7c"), "fore_r"),
                            (V(-.13, .10, .205), (.03, .05, .040), hx("#93402a"), "boot_l"), (V(.20, .20, 1.62), (.055, .05, .06), hx("#e6d9b4"), "hat")):
        q = np.max(np.abs((P - ctr) / np.array(r)), 1) + .10 * nz.fbm(P, 24, 3, .6, 705)
        a = smoothstep(1.02, .97, q) * (bid == list(names).index(on)) * paintable
        c.over(.72 * a, col, np.full(len(P), .30))
        c.hgt += .0010 * smoothstep(1.06, .92, q) * (a > 0)
    # ---- crazing: the gel coat has a net of fine cracks where the sun is
    f1, f2, _ = nz.worley(nz.warp(P, 30, .004, 711), 62, 712)
    net = smoothstep(.075, .02, f2 - f1) * smoothstep(.12, .62, nz.fbm(P, 6, 3, .55, 713) + .35 * up) * paintable * c.calm
    c.over(.42 * net, hx("#3a2c1e"), np.full(len(P), .8))
    c.hgt -= .00035 * net
    # ---- long cracks that branch off the seams
    act = smoothstep(.10, .62, nz.fbm(P, 9, 4, .6, 721) + .62 * smoothstep(.045, .003, seam)) * (.25 + .75 * c.calm)
    wob = .0012 * nz.fbm(P, 70, 3, .6, 722)
    ln = smoothstep(.0002 + .0010 * act, .0003 * act, np.abs(cell + wob)) * smoothstep(.02, .35, act) * paintable
    c.over(.92 * ln, hx("#17110c"), np.full(len(P), .9))
    c.hgt -= .0009 * ln
    # ---- paint off: along the seams, on edges, at random
    n3, n4 = nz.fbm(P, 34, 5, .62, 731), nz.fbm(P, 110, 3, .6, 732)
    ridge = np.clip(c.cavity(2.0), 0, 1)
    want = (.45 + .50 * c.calm) * smoothstep(.0040 + .016 * c.calm, .0005, seam) - .40 * (1 - c.calm) + .30 * smoothstep(.006, .0, cell) * act + .85 * ridge * smoothstep(.1, .5, ridge) + .20 * up + .25 * n1
    chip = (want + .95 * n3 + .25 * n4 - 1.02) * paintable
    a = smoothstep(.0, .05, chip) * (paintable > .3)
    deep = smoothstep(.16, .24, chip) * (paintable > .3)
    edge = smoothstep(-.05, .0, chip) * (1 - a) * (paintable > .3)
    c.over(.50 * edge, c.alb * .45)
    old = smoothstep(.0, .05, chip) * smoothstep(.13, .08, chip)
    c.over(a, PRIMER * (.80 + .25 * n4)[:, None], np.full(len(P), .82))
    q = P + .5 * np.sign(N) * 0
    st = np.maximum(nz.ridged(q * [1, .25, .6], 150, 1, .5, 733), np.maximum(nz.ridged(q * [.3, 1, .8], 150, 1, .5, 734), nz.ridged(q * [.7, .6, .2], 150, 1, .5, 735)))
    st = smoothstep(.72, .96, st)
    c.over(deep, GLASS * (.55 + .85 * st + .25 * n4)[:, None], np.full(len(P), .86))
    c.hgt -= .0007 * a + .0008 * deep - .0006 * deep * st
    c.metal *= 1 - a
    # ---- rust weeps out of the cracks and off the steel, soot and algae off the ledges
    leak = smoothstep(.0045, .0008, seam) * smoothstep(.10, .45, nz.fbm(P, 30, 3, .6, 741)) + 1.0 * deep * smoothstep(.15, .6, nz.fbm(P, 22, 2, .5, 742)) * smoothstep(.012, .002, seam)
    rs = np.clip(np.maximum(c.rusty, .95 * leak), 0, 1) * real
    ledge = smoothstep(.35, .75, N[:, 2]) * smoothstep(.10, .5, nz.fbm(P, 26, 3, .6, 743))
    ss = np.clip(np.maximum(c.sooty, .55 * ledge), 0, 1) * real
    J = lambda n: SP[n]
    AX = {"trunk": axis_of((0, 0, .5), (0, 0, 1.4)), "head": axis_of((0, .02, 1.3), (0, .02, 1.7)), "hat": axis_of((0, .02, 1.3), (0, .02, 1.9)), "kerchief": axis_of((0, 0, 1), (0, 0, 2)),
          "holster": axis_of((.21, 0, .6), (.21, 0, .9)), "revolver": axis_of((.22, 0, .6), (.22, 0, .9))}
    for s, sg, x in SIDES:
        AX["boot_" + x] = axis_of(J(s + "Foot") * [1, 1, 0], J(s + "Foot"), J(s + "LowerLeg"))
        AX["arm_" + x] = axis_of(J(s + "UpperArm"), J(s + "LowerArm"))
        AX["fore_" + x] = axis_of(J(s + "LowerArm"), J(s + "Hand"))
        AX["hand_" + x] = axis_of(J(s + "Hand"), J(s + "MiddleIntermediate"))
    ru, so = np.zeros(len(P)), np.zeros(len(P))
    groups = [("trunk", None)] + [(b, None) for b in AX if b != "trunk"]
    for k, (b, _) in enumerate(groups):
        m = np.nonzero(bid == list(names).index(b))[0]
        if b == "trunk":  # legs apart
            for w, cen in ((P[m][:, 2] >= .80, AX["trunk"]), ((P[m][:, 2] < .80) & (P[m][:, 0] < 0), axis_of(J("LeftUpperLeg"), J("LeftLowerLeg"))), ((P[m][:, 2] < .80) & (P[m][:, 0] >= 0), axis_of(J("RightUpperLeg"), J("RightLowerLeg")))):
                i = m[w]
                ru[i], so[i] = runs(P[i], rs[i], cen, 751), runs(P[i], ss[i], cen, 761, .16)
            continue
        ru[m], so[m] = runs(P[m], rs[m], AX[b], 751 + k, .20 if b != "head" else .12), runs(P[m], ss[m], AX[b], 771 + k, .15)
    steep = smoothstep(1.0, .75, N[:, 2])
    so = so * steep * real * (.25 + .75 * c.calm)
    ru = ru * (.35 + .65 * steep) * real
    c.over(np.clip(.62 * so, 0, .60), MOULD * (.8 + .5 * n2)[:, None], np.full(len(P), .75))
    c.over(np.clip(1.05 * ru, 0, .86), RUST * (1 - .45 * smoothstep(.5, 1, ru))[:, None] * (.85 + .35 * n2)[:, None], np.full(len(P), .72))
    # what sixty years of smiling do to a man: rust from under both eyes
    for s, sg, x in SIDES:
        e, r = S.C["eye_" + x]
        for k, (dx, L, w, al) in enumerate(((-.30, .072, .0021, .95), (.22, .046, .0016, .75), (.62, .026, .0013, .6))):
            u = P[:, 0] - e[0] - sg * dx * r - .0016 * nz.fbm(np.stack([0 * P[:, 2], 0 * P[:, 2], P[:, 2]], -1), 60, 2, .5, 770 + k)
            t = (e[2] - r * np.sqrt(1 - dx * dx) * .86 - P[:, 2]) / L
            a = smoothstep(1.7, .55, np.abs(u) / (w * np.clip(1.15 - .5 * t, .3, 1.2))) * smoothstep(-.03, .02, t) * smoothstep(1.05, .35, t)
            a = a * (bid == list(names).index("head")) * (P[:, 1] > .05) * (1 - (c.keep > .85)) * (.75 + .5 * n2)
            c.over(np.clip(al * a, 0, .92), RUST * (.80 + .35 * n2)[:, None], np.full(len(P), .75))
    say("runs")
    # ---- birds
    guano(c, bid, names, real)
    # ---- dust, thrown up from the road and settled on every ledge
    n5 = nz.fbm01(P, 22, 5, .65, 781)
    g = smoothstep(.34, .0, P[:, 2] + .05 * n1) ** 1.25 * (.30 + .95 * n5)
    sp = smoothstep(.62, .80, nz.fbm01(P, 75, 3, .6, 782)) * smoothstep(.62, .10, P[:, 2]) * .6
    lie = up * (.22 + .55 * n5) * .55
    cre = np.clip(-c.cavity(3.0), 0, 1) * .45 + np.clip(1 - c.ao, 0, 1) * .30
    c.over(np.clip(np.maximum(np.maximum(g * .85, sp), lie) , 0, .80) * real, DUSTY * (.62 + .50 * n5)[:, None], np.full(len(P), .93))
    c.over(np.clip(cre * (.5 + .7 * n5), 0, .62) * real * (.35 + .65 * c.calm), hx("#2f241a"), np.full(len(P), .88))


def guano(c, bid, names, real):
    rng = np.random.default_rng(12)
    P, N = c.P, c.N
    L = list(names)
    n = nz.fbm(P, 85, 3, .6, 791)
    n2 = nz.fbm(P, 30, 2, .5, 792)
    spots = [("hat", 22, .72), ("trunk", 9, .75), ("hand_r", 7, .35), ("boot_l", 4, .6), ("boot_r", 3, .6), ("arm_l", 3, .5), ("arm_r", 5, .6), ("hand_l", 2, .4)]
    for b, k, lim in spots:
        m = np.nonzero((bid == L.index(b)) & (N[:, 2] > lim) & (c.x["cap"] < .5))[0]
        if b == "hat":
            R, o = S.hat_frame()
            m = m[S.C["hatcavity"](P[m]) > .003]
        if not len(m):
            continue
        near = np.nonzero(bid == L.index(b))[0]
        Q = P[near]
        for j in rng.choice(m, min(k, len(m)), replace=False):
            o, r = P[j], rng.uniform(.006, .015)
            d = Q - o
            e = np.linalg.norm(d * [1, 1, .8], axis=1)
            w = e < r * 14
            i = near[w]
            q = d[w]
            blob = smoothstep(1.0, .82, e[w] / r + .50 * n[i] + .35 * n2[i])
            # runs down whatever is steep
            h = np.hypot(q[:, 0], q[:, 1])
            fall = rng.uniform(.03, .13)
            drip = smoothstep(1.0, .7, h / (r * (.55 - .25 * np.clip(-q[:, 2] / fall, 0, 1))) + .6 * n2[i]) * (q[:, 2] < 0) * smoothstep(-fall, -fall * .7, q[:, 2]) * (N[i][:, 2] < .85)
            sat = 0
            for _ in range(5):
                f = o + np.array([*rng.normal(0, 1.9 * r, 2), 0])
                sat = np.maximum(sat, smoothstep(1, .75, np.linalg.norm((P[i] - f) * [1, 1, .5], axis=1) / (r * rng.uniform(.10, .30)) + .3 * n[i]))
            a = np.maximum(np.maximum(blob, .85 * drip), sat) * (N[i] @ N[j] > -.2)
            core = smoothstep(.55, .25, e[w] / r + .4 * n2[i])
            Area(c, i).over(.93 * a, GUANO * (1 + .10 * n[i])[:, None], .80).over(.75 * core, hx("#5d5a45"), .7).rise(.0009 * a + .0008 * core)
    say("birds")


# ---------------------------------------------------------------- the lot
def shell():
    S.build_fields()
    say("fields")
    c = canvas("shell")
    H = pickle.load(open(WORK / "earl_pieces.pkl", "rb"))["pieces"]
    from_high(c, H)
    say("detail from the sculpt")
    n = c.names
    m = lambda *b: np.isin(c.L.part, [i for i, x in enumerate(n) if BODY[x] in b])
    trunk(c, m("trunk"))
    for x in "lr":
        arms(c, m("arm_" + x), x)
        fore(c, m("fore_" + x), x)
        hands(c, m("hand_" + x), x)
        boots(c, m("boot_" + x), x)
    scribbles(c, n)
    head(c, m("head"))
    hat(c, m("hat"))
    scarf(c, m("kerchief"))
    holster(c, m("holster"))
    revolver(c, m("revolver"))
    cigarette(c, m("cigarette"))
    raw_patch(c, m("raw"))
    edge_patch(c, m("edge"))
    say("paint")
    if "--fresh" not in sys.argv:
        weather(c, BODY)
    write(c, "shell")


# ---------------------------------------------------------------- inside
def guts():
    c = canvas("guts")
    G = pickle.load(open(WORK / "earl_guts.pkl", "rb"))
    from_high(c, {k: v for k, v in G["parts"].items()}, .02)
    P, N = c.P, c.N
    n = c.names
    m = lambda *b: np.isin(c.L.part, [n.index(x) for x in b])
    from earl_guts import soft_weights
    # which way the fibres run
    W = c.L.interp(c.F.W[c.F.lv])
    ax = np.zeros_like(P)
    for i, b in enumerate(NAMES):
        ax += W[:, i:i + 1] * SR[rig.HERO[b]][:, 1]
    ax = norm(ax)
    chest = W[:, NAMES.index("chest")] * smoothstep(.0, .05, P[:, 1]) * smoothstep(1.10, 1.17, P[:, 2])
    ax = norm(ax * (1 - chest[:, None]) + V(1, 0, .25) * chest[:, None])
    fl = m("flesh", "head", "jaw", "joints", "knees")
    al = np.sum(P * ax, -1, keepdims=True) * ax
    q = (P - al) + al * .05
    f, f2, big = nz.fbm(q, 150, 3, .6, 801), nz.fbm(q, 46, 2, .5, 802), nz.fbm(P, 8, 4, .55, 803)
    cav = c.cavity(2.4)
    col = hx("#7a1814") * np.clip(1 + .55 * f + .55 * f2, .15, 2.2)[:, None]
    c.over(fl, col, .34 + .10 * f)
    dark = smoothstep(-.05, .65, big)
    c.over(.60 * dark * fl, hx("#34090a"), .46)
    c.over(.35 * smoothstep(.25, .7, nz.fbm(P, 13, 3, .5, 804)) * fl, hx("#8e3a4a"))
    sin = smoothstep(.30, .72, nz.fbm(q, 21, 2, .5, 805) + .35 * np.clip(cav, 0, 1))
    c.over(.62 * sin * fl, hx("#b58f78") * (.8 + .4 * f)[:, None], .30)
    fat = smoothstep(.38, .62, nz.fbm(P, 30, 4, .6, 806) + .25 * nz.fbm(P, 6, 2, .5, 807))
    c.over(.70 * fat * fl, hx("#b9924a"), .32)
    vn = smoothstep(.90, .975, nz.ridged(nz.warp(P, 13, .020, 808, 3), 9, 2, .5, 809)) * smoothstep(-.2, .3, nz.fbm(P, 5, 2, .5, 810))
    c.over(.80 * vn * fl, hx("#1c1830"), .30)
    c.over(np.clip(-cav, 0, 1) * .80 * fl, hx("#140304"), .38)
    c.hgt += (.0012 * f2 + .0005 * f + .0013 * vn + .0006 * sin) * fl
    # head: around the eyes and jaw
    h = m("head")
    for x, (e, r) in c.d["eyes"].items():
        d = np.linalg.norm(P - e, axis=1)
        c.over(.75 * smoothstep(r * 1.75, r * 1.15, d) * h, hx("#3a0a0c"), .25)
    M = S.C.get("mouth")
    # teeth
    t = m("teeth_up", "teeth_low")
    n1 = nz.fbm(P * [1, 1, .4], 90, 3, .6, 821)
    c.over(t, hx("#b39a62") * (1 + .35 * n1)[:, None], .30)
    zc = np.median(P[t][:, 2]) if t.any() else 0
    root = smoothstep(.006, .019, np.abs(P[:, 2] - zc))
    c.over(.75 * root * t, hx("#4a2a14"), .4)
    c.over(.6 * smoothstep(.2, .7, nz.fbm(P, 130, 3, .6, 822)) * t, hx("#2a1a10"))
    # glass wool gone bad
    w = m("wool")
    n1, n2 = nz.fbm(P, 60, 4, .65, 831), nz.fbm(P, 220, 2, .6, 832)
    c.over(w, hx("#b08a34") * np.clip(1 + .55 * n1 + .40 * n2, .2, 2)[:, None], .95)
    c.over(.70 * smoothstep(.0, .7, nz.fbm(P, 24, 4, .6, 833)) * w, hx("#4d3a16"), .95)
    c.over(.60 * smoothstep(.25, .7, nz.fbm(P, 18, 3, .6, 834)) * w, hx("#4a1210"), .6)
    c.over(np.clip(-cav, 0, 1) * .7 * w, hx("#1e1508"))
    fib = np.maximum(nz.ridged(P * [1, .3, .7], 170, 1, .5, 835), nz.ridged(P * [.3, 1, .6], 170, 1, .5, 836))
    c.over(.45 * smoothstep(.80, .97, fib) * w, hx("#e6cf86"))
    c.hgt += (.0016 * n1 + .0010 * smoothstep(.7, 1, fib)) * w
    # rods
    r = m("rod")
    x, z = P[:, 0] - 5.0, P[:, 2]
    q = np.stack([x, 0 * x, z], -1)
    n1, n2 = nz.fbm(q, 50, 5, .65, 841), nz.fbm(q, 170, 3, .6, 842)
    c.over(r, hx("#5d2e16") * np.clip(1 + .5 * n1 + .35 * n2, .3, 2)[:, None], .88)
    c.over(.7 * smoothstep(.05, .5, n1) * r, hx("#a3541d"), .92)
    c.over(.65 * smoothstep(.20, .6, nz.fbm(q, 20, 3, .6, 843)) * r, hx("#2a100c"), .55)
    rib = np.abs(np.sin((x * .8 + z * .35) * 420)) ** 6 * (nz.fbm(q, 9, 2, .5, 844) > -.1)
    c.hgt += (.0009 * rib + .0010 * n1) * r
    c.ao[r] = .9
    # eyes that have waited a long time
    for x_, (e, rad) in c.d["eyes"].items():
        k = m("eye_" + x_)
        d = norm(P - e)
        look = norm(V(.03 if x_ == "l" else -.03, 1, -.12))
        th = np.degrees(np.arccos(np.clip(d @ look, -1, 1)))
        c.over(k, hx("#cfc4a4"), .10)
        v = smoothstep(.82, .97, nz.ridged(nz.warp(P, 60, .004, 851, 2), 60, 2, .5, 852)) * smoothstep(26, 62, th)
        c.over(.85 * v * k, hx("#8a1512"), .10)
        c.over(.75 * smoothstep(48, 95, th) * k, hx("#7a2018"), .14)
        c.over(.35 * smoothstep(-.1, .6, nz.fbm(P, 40, 3, .6, 853)) * k, hx("#b09a58"))
        ray = np.arctan2(d @ V(1, 0, 0), d @ V(0, 0, 1))
        c.over(k * smoothstep(25.5, 24, th), hx("#2a2a22"), .06)
        c.over(k * smoothstep(23.5, 22, th), hx("#93a39a") * (.75 + .35 * np.sin(ray * 31 + 3 * nz.fbm(P, 90, 2, .5, 854)))[:, None], .06)
        c.over(k * smoothstep(8.5, 7.2, th), hx("#050404"), .05)
    # blood over everything low, dust nowhere: it is wet in there
    w = nz.fbm(P * [1, 1, .22], 32, 4, .6, 861)
    al_ = ~m("eye_l", "eye_r", "rod")
    c.over(.62 * smoothstep(.22, .55, w) * al_, hx("#2c0504"), .20)
    c.rough = np.clip(c.rough, .08, .96)
    write(c, "guts", .95, .45)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not a or "shell" in a:
        shell()
    if not a or "guts" in a:
        guts()
