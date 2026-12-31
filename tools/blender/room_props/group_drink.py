"""Group 1: drinking and smoking. Everything here is built in millimetres and scaled at the end."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roomkit import *       # noqa: E402,F401,F403
from roomkit import CM, FRONT, BACKSIDE, TOP, M4, MM, Geo, Part, Prop, Sh, after, bake, bare, ccw, cylmap, dirty, game, glass, lin, mm, on_floor, painted, plastic, printed      # noqa: E402
from group_smoke import butt, smoke_materials      # noqa: E402
import gunkit as gk      # noqa: E402

rng = np.random.default_rng


# ---------------------------------------------------------------- materials

def materials():
    # brown glass that looks lit from inside where it is empty or thick
    for name, lo, hi, z0, z1 in (("glass_brown", "#140904", "#47200a", 0.150, 0.195), ("glass_brown_in", "#0a0502", "#33160a", 0.150, 0.195)):
        s = Sh(name)
        z = s.xyz(2)
        f = s.add(s.mul(s.ss(z0, z1, z), 0.75), s.mul(s.ss(0.012, 0.0, z), 0.6), s.mul(s.edge(0.002), 0.5))
        c = s.mix(lin(lo), lin(hi), s.sat(s.mul(f, s.add(0.55, s.mul(s.noise(30, 3), 0.9)))))
        sm = s.mul(s.ss(0.48, 0.70, s.noise(55, 6, 0.7, dist=0.8)), 0.30)
        s.out(s.mix(c, lin("#6a5a48"), s.mul(sm, 0.25)), s.add(0.05, sm), 0.0)
    s = Sh("glass_edge")
    s.out(s.mix(lin("#3a1a08"), lin("#a5642a"), s.ss(0.45, 0.85, s.noise(220, 3))), 0.10, 0.0, s.noise(160, 3), 0.5)
    printed("beer_label", "beer_label.png", 0.42, dirt=0.25, wear=0.6)
    printed("beer_back", "beer_back.png", 0.5, dirt=0.25, wear=0.6)
    printed("beer_neck", "beer_neck.png", 0.35, dirt=0.25, wear=0.5)
    printed("pils_label", "pils_label.png", 0.35, dirt=0.25, wear=0.6)
    bare("crown", "#a58a52", 0.38, rust=0.55, dirt=0.6)
    s = Sh("crown_red")
    e = s.mul(s.ss(0.40, 0.6, s.add(s.mul(s.edge(0.0008), 0.6), s.mul(s.noise(150, 5, 0.7), 0.45))), 0.8)
    s.out(s.mix(lin("#7c1f1a"), lin("#8d857a"), e), s.add(0.35, s.mul(e, 0.1)), e)
    # crate
    plastic("crate_red", "#7a1d17", 0.5, dirt=0.9, dust=0.35, wear=0.7, r=0.002, yellow=0.12)
    for side in ("long", "short"):
        s = Sh("crate_" + side)
        base = s.shade(lin("#7a1d17"), s.add(0.9, s.mul(s.noise(12, 4), 0.2)))
        c, a = s.img("crate_%s.png" % side)
        a = s.mul(a, s.ss(0.30, 0.42, s.noise(90, 6, 0.7)))
        c = s.mix(base, c, a)
        sc = s.mul(s.ss(0.62, 0.72, s.noise(30, 8, 0.8, vec=s.pos((6, 6, 1)))), 0.35)
        c = s.mix(c, lin("#c9a79a"), sc)
        c, ro = dirty(s, c, s.add(0.45, s.mul(a, 0.1), s.mul(s.noise(50, 5), 0.15)), amount=0.9, dust=0.2)
        s.out(c, ro, 0.0, s.add(s.mul(a, 0.6), s.mul(s.noise(300, 2), 0.3)), 0.3)
    s = Sh("dark")
    s.out(lin("#070504"), 0.9)
    # tins
    bare("alu", "#b5b4b0", 0.28, rust=0.0, dirt=0.6, dust=0.05)
    for n in ("tin_pils", "tin_deputy", "tin_overtime"):
        s = Sh(n)
        c, _ = s.img(n + ".png", extend="REPEAT")
        e = s.mul(s.ss(0.45, 0.62, s.add(s.mul(s.edge(0.0012), 0.75), s.mul(s.noise(120, 5, 0.7), 0.4))), 0.9)
        c = s.mix(c, lin("#aeaca6"), e)
        c, ro = dirty(s, c, s.add(0.27, s.mul(s.noise(30, 5), 0.15)), amount=0.5, dust=0.05)
        s.out(c, ro, s.mixf(0.45, 0.95, e), s.noise(24, 3), 0.12, depth=0.0015)
    s = Sh("tin_hole")
    s.out(lin("#050404"), 0.4)
    # crockery
    for n, pic, body, ro in (("mug_kaput", "mug_kaput.png", "#d9ceb4", 0.16), ("mug_bowls", "mug_bowls.png", "#e2dcc9", 0.14)):
        for part in ("", "_plain"):
            s = Sh(n + part)
            c = s.img(pic, extend="REPEAT")[0] if not part else lin(body)
            z = s.xyz(2)
            drip = s.mul(s.ss(0.52, 0.66, s.noise(1.0, 4, 0.6, vec=s.pos((110, 110, 7)))), s.ss(0.03, 0.09, z), 0.55)
            c = s.mix(c, lin("#6e4420"), drip)
            cr = s.mul(s.ss(0.030, 0.010, s.vor(95, "DISTANCE_TO_EDGE").outputs[0]), 0.16)
            c = s.mix(c, lin("#4a3420"), cr)
            c, q = dirty(s, c, s.add(ro, s.mul(drip, 0.35), s.mul(s.noise(40, 4), 0.10)), amount=0.5)
            s.out(c, q)
    s = Sh("mug_in")
    z = s.xyz(2)
    band = s.ss(0.60, 0.98, s.wave(9.0, vec=s.pos((0, 0, 1)), dist=2.2, axis="Z", detail=3))
    c = s.mix(lin("#cdbf9e"), lin("#5b3415"), s.sat(s.add(s.mul(band, 0.75), s.mul(s.ss(0.055, 0.01, z), 0.7), s.mul(s.noise(60, 5), 0.25))))
    s.out(c, 0.28)
    s = Sh("tea")
    skin = s.ss(0.45, 0.62, s.noise(60, 5, 0.6, dist=1.4))
    c = s.mix(lin("#4a2510"), lin("#7d5533"), skin)
    s.out(s.mix(c, lin("#2a1408"), s.ss(0.9, 0.3, s.ao(0.012))), s.add(0.07, s.mul(skin, 0.25)), 0.0, skin, 0.15)
    for n, wet in (("stone", 0.0), ("stone_in", 1.0)):
        s = Sh(n)
        g = s.ss(0.052, 0.060, s.add(s.xyz(2), s.mul(s.sub(s.noise(40, 4, 0.6), 0.5), 0.02)))
        sp = s.ss(0.66, 0.74, s.noise(330, 2))
        lo = s.mix(lin("#6d4a2c"), lin("#3a2414"), sp)
        hi = s.mix(lin("#2c1a10"), lin("#6b4322"), s.ss(0.45, 0.8, s.noise(26, 5)))
        c = s.mix(lo, hi, 1.0 if wet else g)
        c, q = dirty(s, c, s.mixf(0.6, 0.14, 1.0 if wet else g), amount=0.6)
        s.out(c, q, 0.0, s.add(s.mul(g, 1.2) if not wet else 0.0, s.mul(sp, 0.2)), 0.3)
    s = Sh("masking")
    c, _ = s.img("tape_not_yours.png", extend="EXTEND")
    s.out(c, 0.8, 0.0, s.noise(1.0, 2, vec=s.pos((900, 900, 40))), 0.25)
    # whisky, cups
    s = Sh("whisky")
    c = s.mix(lin("#3e1604"), lin("#8f4509"), s.sat(s.add(s.mul(s.ss(0.0, 0.085, s.xyz(2)), 0.6), s.mul(s.edge(0.006), 0.5))))
    s.out(c, 0.06)
    printed("whisky_label", "whisky.png", 0.55, dirt=0.25, wear=0.6)
    painted("cap_black", "#17130f", "#b08a3a", 0.35, wear=0.8, r=0.0008, dirt=0.4)
    glass("glass_clear", "#cfd8d0", 0.16, 0.04)
    glass("glass_cup", "#d8d8d0", 0.26, 0.22)
    s = Sh("dregs")
    f = s.mul(s.ss(0.75, 0.35, s.ao(0.010)), s.ss(0.35, 0.6, s.noise(260, 3)))
    s.out(s.mix(lin("#5a2f0a"), lin("#b89a66"), f), s.mixf(0.08, 0.6, f), 0.0, f, 0.3)
    s = Sh("foam")
    s.out(s.mix(lin("#c9b68c"), lin("#8a6a3c"), s.noise(140, 4)), 0.8, 0.0, s.noise(420, 2), 0.4)
    for n, a in (("cup_white", 0.0), ("cup_white_in", 1.0)):
        s = Sh(n)
        z = s.xyz(2)
        c = lin("#d6cebd")
        dr = s.mul(s.ss(0.58, 0.70, s.noise(1.0, 4, 0.6, vec=s.pos((130, 130, 9)))), s.ss(0.02, 0.08, z), 0.7)
        c = s.mix(c, lin("#5a3315"), dr if not a else s.sat(s.add(s.mul(s.ss(0.045, 0.02, z), 0.9), s.mul(s.ss(0.0035, 0.001, s.math("ABSOLUTE", s.sub(z, 0.047))), 0.8), dr)))
        c, q = dirty(s, c, 0.38, amount=0.5)
        s.out(c, q, 0.0, s.noise(200, 2), 0.05)
    # food
    s = Sh("pizza")
    c, _ = s.img("pizza.png", extend="EXTEND")
    h, _ = s.img("pizza_h.png", data=True, extend="EXTEND")
    grease = s.ss(0.35, 0.75, s.noise(70, 4))
    s.out(c, s.mixf(0.62, 0.24, grease), 0.0, s.add(s.chan(h, 0), s.mul(s.noise(300, 3), 0.12)), 0.9, depth=0.004)
    s = Sh("bread")
    n = s.noise(70, 5, 0.65)
    c = s.mix(lin("#b98a4c"), lin("#6a3a16"), s.ss(0.40, 0.75, n))
    s.out(s.mix(c, lin("#24120a"), s.ss(0.70, 0.86, n)), 0.85, 0.0, s.noise(170, 4), 0.6)
    printed("pizza_lid", "pizza_box.png", 0.85, dirt=0.35, paper="#a5804f", wear=0.4, grease=0.25, r=0.0015)
    printed("pizza_side", "pizza_side.png", 0.85, dirt=0.35, paper="#a5804f", wear=0.4, r=0.0015)
    for n, grease in (("card", 0.0), ("card_greasy", 1.0)):
        s = Sh(n)
        c = s.shade(lin("#a98455"), s.add(0.88, s.mul(s.noise(20, 5), 0.24)))
        fl = s.wave(160, axis="Y", detail=0)
        c = s.shade(c, s.add(0.96, s.mul(fl, 0.05)))
        x, y = s.local(0), s.local(1)
        far = s.math("SQRT", s.add(s.mul(x, x), s.mul(y, y)))                       # soaked through where the pizza lay, a few drops outside
        lay = s.mul(s.ss(0.152, 0.118, s.add(far, s.mul(s.sub(s.noise(30, 4), 0.5), 0.05))), s.add(0.35, s.mul(s.noise(13, 5, 0.6, dist=0.4), 0.75)))
        drops = s.mul(s.ss(0.26, 0.17, s.vor(42).outputs[0]), s.ss(0.50, 0.66, s.noise(9, 3, seed=2.0)), 0.7)
        g = s.mul(s.sat(s.max(lay, drops)), grease)
        c = s.mix(c, s.shade(s.mix(c, lin("#94601f"), 0.4), 0.66), s.mul(g, 0.85))
        crumbs = s.mul(s.ss(0.10, 0.05, s.vor(260).outputs[0]), s.ss(0.55, 0.7, s.noise(25, 3, seed=5.0)), grease)
        c = s.mix(c, lin("#5a2f12"), crumbs)
        c, q = dirty(s, c, s.mixf(0.88, 0.35, g), amount=0.5, dust=0.0)
        s.out(c, q, 0.0, s.add(s.mul(fl, 0.4), crumbs), 0.25)
    s = Sh("dip")
    s.out(s.mix(lin("#c9b48a"), lin("#8a6a3a"), s.noise(80, 4)), 0.3, 0.0, s.noise(90, 3), 0.4)
    for n in ("crisps_onion", "crisps_salt", "crisps_back"):
        s = Sh(n)
        c, _ = s.img(n + ".png", extend="EXTEND")
        rid = s.math("ABSOLUTE", s.sub(s.noise(34, 5, 0.6, dist=0.5), 0.5))
        fold = s.ss(0.05, 0.0, rid)
        e = s.mul(fold, s.ss(0.45, 0.75, s.noise(200, 4)), 0.35)
        c = s.mix(c, lin("#d6d2c8"), e)
        s.out(c, s.add(0.26, s.mul(s.noise(50, 4), 0.14)), 0.15, s.add(s.mul(s.ss(0.0, 0.12, rid), 1.0), s.mul(s.noise(14, 3), 0.8)), 0.45, depth=0.003)
    s = Sh("foil")
    rid = s.math("ABSOLUTE", s.sub(s.noise(40, 5, 0.6, dist=0.5), 0.5))
    s.out(lin("#a9a7a2"), 0.28, 0.85, s.ss(0.0, 0.14, rid), 0.6, depth=0.003)
    s = Sh("crisp")
    s.out(s.mix(lin("#d09a3a"), lin("#8a4f17"), s.ss(0.45, 0.8, s.noise(110, 5))), 0.7, 0.0, s.noise(240, 4), 0.5)
    printed("mat_front", "beer_mat.png", 0.8, dirt=0.3, wear=0.7, r=0.0015)
    printed("mat_back", "beer_mat_back.png", 0.9, dirt=0.3, wear=0.3, r=0.0015)
    s = Sh("mat_edge")
    s.out(lin("#8a7750"), 0.95)


# ---------------------------------------------------------------- bottles

BOTTLE = [(0, 5), (18, 4), (25, 0.6), (28, 0), (29.4, 1.6), (30, 5), (30, 124), (29.5, 131), (27.6, 141), (23.6, 153), (19.2, 164), (16.4, 174), (14.8, 186), (13.9, 200), (13.3, 211),
          (13.3, 214.5), (14.6, 215.3), (14.8, 218.5), (13.9, 220.6), (13.9, 226.5), (13.2, 229.4), (12.0, 230)]


def radius(prof, z):
    p = np.array(prof[2:])
    return float(np.interp(z, p[:, 1], p[:, 0]))


def wrap(prof, z0, z1, off, arc, mid, n, mat):
    """A label that follows the bottle a little outside its faces: arc degrees of it, its middle at the angle mid."""
    zs = sorted({z0, z1} | {z for _, z in prof[2:] if z0 < z < z1})
    return lathe([(radius(prof, z) + off, z) for z in zs], n, mat, arc=math.radians(arc), start=math.radians(mid - arc / 2))


def bottle(label="beer_label", n=24, neck="beer_neck"):
    g = [lathe(BOTTLE, n, "glass_brown", caps=(False, False), ang=60),
         lathe([(12.0, 230), (9.8, 229.4), (9.4, 226), (9.6, 190)], n, "glass_brown_in", caps=(False, True), ang=60),
         wrap(BOTTLE, 40, 101, 0.35, 165, 90, 11, label), wrap(BOTTLE, 48, 88, 0.35, 98, 270, 7, "beer_back")]
    if neck:
        g.append(wrap(BOTTLE, 178, 197, 0.3, 178, 90, 12, neck))
    return g


def crown(mat="crown_red", n=21):
    """Crown cap, open side down at z = 0, 6 mm high."""
    g = lathe([(15.6, 0.0), (15.0, 1.5), (13.9, 4.6), (12.6, 5.8), (10.5, 6.3), (0, 6.4)], n, mat, caps=(False, False), ang=50)

    def teeth(p):
        a = np.arctan2(p[:, 1], p[:, 0])
        f = np.where(p[:, 2] < 1.0, 1 + 0.045 * np.where(np.round((a / TAU * n)) % 2 == 0, 1, -1), 1.0)
        return np.stack([p[:, 0] * f, p[:, 1] * f, p[:, 2]], 1)
    return g.warp(teeth)


def jag(n, lo, hi, seed, sharp=1.0):
    r = rng(seed)
    v = r.random(n)
    big = np.interp(np.arange(n), np.linspace(0, n, 7), np.r_[r.random(6), 0], period=n)
    v = 0.55 * big + 0.45 * v ** sharp
    v = (v - v.min()) / (v.max() - v.min())
    return lo + (hi - lo) * v


def broken_shell(prof, z_from, cut, n, rows, wall, up=True):
    """The part of a bottle between z_from and a jagged line cut[i], with thickness. up: the jagged end is on top."""
    V, F, Mt = [], [], []

    def ring(i, j, side):
        t = j / rows
        z = z_from + (cut[i] - z_from) * t
        r = radius(prof, z) - (wall if side else 0)
        a = TAU * i / n
        return (r * math.cos(a), r * math.sin(a), z)
    idx = {}
    for s in (0, 1):
        for i in range(n):
            for j in range(rows + 1):
                idx[s, i, j] = len(V)
                V.append(ring(i, j, s))
    for i in range(n):
        q = (i + 1) % n
        for j in range(rows):
            a = [idx[0, i, j], idx[0, q, j], idx[0, q, j + 1], idx[0, i, j + 1]]
            b = [idx[1, i, j], idx[1, i, j + 1], idx[1, q, j + 1], idx[1, q, j]]
            F += [a if up else a[::-1], b if up else b[::-1]]
            Mt += ["glass_brown", "glass_brown_in"]
        c = [idx[0, i, rows], idx[0, q, rows], idx[1, q, rows], idx[1, i, rows]]
        F.append(c if up else c[::-1])
        Mt.append("glass_edge")
    g = Geo(V, F, "glass_brown", 40)
    g.m = Mt
    return g


def broken_body():
    n = 34
    cut = jag(n, 104, 171, 5)
    inner_floor = lathe([(26.5, 9), (18, 11), (0, 12)], 17, "glass_brown_in", caps=(False, False), ang=60)
    low = lathe([q for q in BOTTLE if q[1] <= 5 or q[0] == 0], n, "glass_brown", caps=(False, False), ang=60)
    g = [low, broken_shell(BOTTLE, 5, cut, n, 5, 3.0), inner_floor]
    lab = wrap(BOTTLE, 40, 101, 0.35, 165, 90, 11, "beer_label")
    return g + [lab]


def broken_neck():
    """Neck and shoulder with the jagged end down: lies on its side, mouth to the left."""
    n = 30
    cut = jag(n, 137, 170, 21)
    cut = 137 + (170 - cut) * 0.95
    top = lathe([q for q in BOTTLE if q[1] >= 211], n, "glass_brown", caps=(False, False), ang=60)
    hole = lathe([(12.0, 230), (9.8, 229.4), (9.6, 211)], n, "glass_brown_in", caps=(False, False), ang=60)
    body = broken_shell(BOTTLE, 211, cut, n, 7, 3.2, up=False)
    lab = wrap(BOTTLE, 178, 197, 0.3, 178, 90, 12, "beer_neck")
    return [top, hole, body, lab]


def half(poly, p, n):
    """The part of a polygon on the side of the line through p that n points to."""
    out_ = []
    for i in range(len(poly)):
        a, b = np.asarray(poly[i - 1], float), np.asarray(poly[i], float)
        da, db = (a - p) @ n, (b - p) @ n
        if (da > 0) != (db > 0):
            out_.append(a + (b - a) * da / (da - db))
        if db > 0:
            out_.append(b)
    return np.array(out_)


def shard(k_):
    """A splinter of the wall, belly down."""
    r = rng(100 + k_)
    size, m = (46, 34, 25, 38, 17)[k_], (7, 6, 5, 4, 5)[k_]
    a = (np.sort(r.random(m)) * 0.7 / m + np.arange(m) / m) * TAU
    rad = size / 2 * (0.62 + 0.55 * r.random(m))
    o = ccw(np.stack([rad * np.cos(a) * (1.35 if k_ == 3 else 1.0), rad * np.sin(a) * (0.55 if k_ == 3 else 0.85)], 1))
    cuts = np.arange(-40, 41, 6.0)
    g = gk.dice(plate(o, 3.2, mat="glass_brown"), xs=cuts)
    g.m = ["glass_edge" if abs(q[2]) < 0.5 else ("glass_brown" if q[2] < 0 else "glass_brown_in") for q in g.normals()[0]]
    if k_ == 0:                                                                     # still has a corner of the label
        lab = plate(ccw(half(o * 0.97, np.array((3.0, 0.0)), np.array((-1.0, 0.35)))), 0.2, mat="beer_label").move(z=-1.9)
        g = join(g, gk.dice(lab, xs=cuts))

    def bend(p):
        t, q = p[:, 0] / 30.0, 30.0 - p[:, 2]
        return np.stack([q * np.sin(t), p[:, 1], 30.0 - q * np.cos(t)], 1)
    return on_floor(g.warp(bend))


# ---------------------------------------------------------------- crate

def outside(g):
    """Print only on what faces away from the middle."""
    g.m = [m if n[0] * c[0] + n[1] * c[1] > 0 and abs(n[2]) < 0.5 else "crate_red" for m, n, c in zip(g.m, g.normals()[0], (g.v[list(f)].mean(0) for f in g.f))]
    return g


def crate():
    L, W, H, t = 400.0, 300.0, 262.0, 7.0
    g = []

    def wall(w, h, holes, mat):
        o = np.array([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], float)
        return plate(o, t, 0.8, holes=holes, seg=1, mat=mat)
    slot = lambda x, z, w, h: rrect(w, h, min(w, h) * 0.45, 3) + (x, z)      # noqa: E731
    for s in (1, -1):
        hl = [slot(0, H - 34, 104, 26), slot(-140, H - 30, 74, 16), slot(140, H - 30, 74, 16)]
        a = wall(L - 8, H - 6, hl, "crate_long").rot("x", 90).rot("z", 180 if s > 0 else 0)
        g.append(outside(a.move(0, s * (W / 2 - 9), 3)))
        hs = [slot(0, H - 36, 96, 28)]
        a = wall(W - 24, H - 6, hs, "crate_short").rot("x", 90).rot("z", 90 if s > 0 else -90)
        g.append(outside(a.move(s * (L / 2 - 9), 0, 3)))
        for z, h in ((H - 9, 18), (8, 16), (76, 9)):                                    # stiffening bands
            g.append(box(L, 6, h, 1.4, 1, "crate_red").move(0, s * (W / 2 - 3), z))
            g.append(box(6, W - 12, h, 1.4, 1, "crate_red").move(s * (L / 2 - 3), 0, z))
        for x in (-L / 2 + 7, L / 2 - 7):
            g.append(box(14, 14, H, 3, 1, "crate_red").move(x, s * (W / 2 - 7), H / 2))
    g.append(box(L - 10, W - 10, 5, 0, 1, "crate_red").move(z=5))
    for i in range(1, 6):
        g.append(box(3, W - 26, 96, 0, 1, "crate_red").move(-L / 2 + 13 + i * (L - 26) / 6, 0, 56))
    for j in range(1, 4):
        g.append(box(L - 26, 3, 96, 0, 1, "crate_red").move(0, -W / 2 + 13 + j * (W - 26) / 4, 56))
    cells = [(-L / 2 + 13 + (i + 0.5) * (L - 26) / 6, -W / 2 + 13 + (j + 0.5) * (W - 26) / 4) for j in range(4) for i in range(6)]
    return g, cells


def low_bottle(cap):
    pr = [(30, 108), (30, 126), (26.5, 145), (17.4, 170), (13.3, 211), (14.8, 217), (13.9, 229), (12.0, 230)]
    g = [lathe(pr, 11, "glass_brown", caps=(False, False), ang=60)]
    if cap:
        g.append(lathe([(15.6, 0.0), (15.0, 1.5), (13.4, 5.4), (10.5, 6.3), (0, 6.4)], 11, "crown_red", caps=(False, False), ang=50).move(z=225.0))
    else:
        g.append(lathe([(12.0, 230), (9.6, 228), (9.4, 205)], 11, "glass_brown_in", caps=(False, True), ang=60))
    g.append(lathe([(radius(BOTTLE, z) + 0.6, z) for z in (178, 197)], 11, "beer_neck", caps=(False, False)))
    return mm(g).move(z=0.008)


# ---------------------------------------------------------------- tins

def tin(mat, r=33.0, h=146.0, n=28, rows=1, opened=True):
    rn = r - 6.0
    zs = [h - 14 - (h - 24) * j / rows for j in range(rows + 1)][::-1]
    pr = [(0, 8.0), (rn - 6, 5.0), (rn - 2.5, 0.8), (rn - 0.5, 0), (rn + 1.0, 1.4), (r - 1.6, 6.8), (r, 11.0)] + [(r, z) for z in zs[1:]] + [(r - 1.0, h - 9.5), (rn + 1.2, h - 3.4)]
    top = [(rn + 1.2, h - 3.4), (rn + 1.6, h - 2.8), (rn + 1.6, h - 0.5), (rn + 0.9, h), (rn, h - 0.6), (rn - 1.2, h - 4.6), (rn - 2.4, h - 5.2), (0, h - 4.9)]
    k_ = next(i for i, q in enumerate(pr) if q[1] == 11.0)
    g = [lathe(pr[:k_ + 1], n, "alu", caps=(False, False), ang=50), lathe(pr[k_:], n, mat, caps=(False, False), ang=50),
         lathe(top, n, "alu", caps=(False, False), ang=40)]
    z = h - 4.7
    ring = plate(rrect(16, 24, 7, 4), 1.1, 0.3, holes=[rrect(8.5, 9, 4, 3) + (0, 5.2)], seg=1, mat="alu")
    g.append(ring.rot("x", 4).move(0, -5.0, z + 1.6))
    g.append(cyl(2.4, 1.6, 8, 0.4, 1, "alu").move(0, 0, z + 1.6))
    if opened:
        g.append(flat_disc(8.2, 10.5, "tin_hole", 14).move(0, 13.2, z + 0.45))
    return join(*g)


def flat_disc(rx, ry, mat, n=16):
    a = np.linspace(0, TAU, n, endpoint=False)
    return Geo([(rx * math.cos(q), ry * math.sin(q), 0) for q in a], [tuple(range(n))], mat)


def squeeze(g, h, z0=0.52, depth=0.52, turn=16, shrink=0.88, lean=9, seed=0):
    """What a hand does to an empty tin."""
    r = rng(seed)
    ph = r.random(4) * 6

    def fn(p):
        x, y, z = p.T
        t = z / h
        a = np.arctan2(y, x)
        w = np.exp(-((t - z0) / 0.17) ** 2)
        e = 1 - depth * w * (0.55 + 0.45 * np.cos(2 * a + ph[0])) - 0.10 * w * np.cos(5 * a + ph[1] + 7 * t) - 0.05 * np.exp(-((t - z0) / 0.3) ** 2) * np.sin(9 * t * 3 + 3 * a + ph[2])
        tw = np.radians(turn) * smoothstep(0.25, 0.8, t)
        x, y = x * e, y * e
        x, y = x * np.cos(tw) - y * np.sin(tw), x * np.sin(tw) + y * np.cos(tw)
        z = z * (1 - (1 - shrink) * smoothstep(0.2, 0.85, t))
        b = np.radians(lean) * smoothstep(0.35, 0.75, t)
        zz = z - h * 0.45
        y2 = y * np.cos(b) - zz * np.sin(b)
        z2 = y * np.sin(b) + zz * np.cos(b) + h * 0.45
        return np.stack([x, y2, z2], 1)
    return g.warp(fn)


def stamp(g, h, to=30.0, seed=0):
    """What a boot does to one: folds up like a bellows."""
    r = rng(seed)
    ph = r.random(3) * 6

    def fn(p):
        x, y, z = p.T
        t = z / h
        a = np.arctan2(y, x)
        w = smoothstep(0.02, 0.12, t) * smoothstep(0.98, 0.88, t)
        e = 1 + w * (0.17 * np.cos(t * TAU * 3.2 + 0.9 * np.sin(2 * a + ph[0])) + 0.05 * np.cos(4 * a + ph[1]))
        z = t * to + w * 2.2 * np.cos(3 * a + ph[2] + t * 9) + 4.0 * t * np.cos(a - 0.6)
        return np.stack([x * e + 7 * t, y * e - 4 * t, z], 1)
    return g.warp(fn)


# ---------------------------------------------------------------- crockery

def mug(mat, plain, inside, h=95.0, r=41.0, n=28, liquid=None, squat=1.0):
    out_ = lathe([(0, 2), (r - 9, 2), (r - 7, 0), (r - 4.5, 0.4), (r - 1.0, 5), (r, 12), (r, h - 6), (r - 0.2, h - 1.5)], n, mat, caps=(False, False), ang=60)
    fn, _ = out_.normals()
    out_.m = [mat if abs(q[2]) < 0.6 else plain for q in fn]
    lip = lathe([(r - 0.2, h - 1.5), (r - 1.2, h), (r - 2.6, h - 0.2), (r - 3.6, h - 2.4)], n, plain, caps=(False, False), ang=80)
    zf = 7.0 if liquid is None else liquid
    inn = lathe([(r - 3.6, h - 2.4), (r - 4, h - 10), (r - 4, max(zf, 14))] + ([(r - 9, 7.4), (0, 7)] if liquid is None else []), n, inside, caps=(False, False), ang=60)
    g = [out_, lip, inn]
    if liquid is not None:
        g.append(lathe([(r - 3.9, liquid + 0.8), (r - 5.0, liquid), (0, liquid - 0.1)], n, "tea", caps=(False, False), ang=60))
    path = catmull([(-r + 2, 0, h - 18), (-r - 12, 0, h - 15), (-r - 25, 0, h - 26), (-r - 28, 0, h / 2), (-r - 20, 0, 26), (-r - 8, 0, 17), (-r + 2, 0, 16)], 3)
    prof = [(6.6 * math.cos(q), 3.8 * math.sin(q)) for q in np.linspace(0, TAU, 10, endpoint=False)]
    g.append(sweep(path, prof, up=(0, 1, 0), mat=plain, ang=80))
    return join(*g).scale(1, 1, squat)


# ---------------------------------------------------------------- boxes and bags

def slice_(a0, a1, R_=150.0, bite=0, seed=0, droop=0.0, nr=9):
    """A wedge of the pizza picture. bite: radius already eaten from the tip."""
    na = max(3, int((a1 - a0) / 7))
    r = rng(seed)
    rs = np.r_[np.linspace(bite, 122, nr - 3), 131, 140, 146, 149]
    V, F, Mt = [], [], []
    sh = lambda q: 7.5 + 13 * math.exp(-((q - 139) / 9.5) ** 2) + 0.9 * r.normal() * 0.5       # noqa: E731
    H = {}
    for i, q in enumerate(rs):
        for j in range(na + 1):
            t = math.radians(a0 + (a1 - a0) * j / na)
            rr = q + (4.0 * math.sin(j * 2.1 + seed) * (1 if i == 0 and bite else 0)) + (1.5 * math.sin(j * 1.7 + seed) if i >= len(rs) - 2 else 0)
            z = sh(q) if i < len(rs) - 1 else 7.0
            H[0, i, j] = len(V)
            V.append((rr * math.cos(t), rr * math.sin(t), z))
            H[1, i, j] = len(V)
            V.append((rr * math.cos(t) * 0.99, rr * math.sin(t) * 0.99, 0.6 if i < len(rs) - 1 else 3.0))
    for i in range(len(rs) - 1):
        for j in range(na):
            F.append([H[0, i, j], H[0, i + 1, j], H[0, i + 1, j + 1], H[0, i, j + 1]])
            Mt.append("pizza")
            F.append([H[1, i, j], H[1, i, j + 1], H[1, i + 1, j + 1], H[1, i + 1, j]])
            Mt.append("bread")
        for j, s in ((0, 1), (na, 0)):
            q = [H[0, i, j], H[1, i, j], H[1, i + 1, j], H[0, i + 1, j]]
            F.append(q if s else q[::-1])
            Mt.append("bread")
    for i, s in ((0, 0), (len(rs) - 1, 1)):
        for j in range(na):
            q = [H[0, i, j], H[1, i, j], H[1, i, j + 1], H[0, i, j + 1]]
            F.append(q if s else q[::-1])
            Mt.append("bread" if not s else "pizza")
    g = Geo(V, F, "pizza", 55)
    g.m = Mt
    return g.weld(1e-3)


def crust(a0, a1, seed):
    """All that is left when somebody does not eat the edge."""
    return slice_(a0, a1, bite=126, seed=seed, nr=5)


def pizza_box():
    """Tray and lid, each open upwards with the outside at z = 0."""
    S_, h, t = 330.0, 38.0, 3.0

    def shell(inside, outside, side):
        q = [box(S_, S_, t, 0, 1, inside).move(z=t / 2)]
        q[0].m = [outside if n[2] < -0.5 else inside for n in q[0].normals()[0]]
        for i in range(4):
            w = box(S_, t, h, 0.6, 1, inside)
            w.m = [side if n[1] > 0.5 else inside for n in w.normals()[0]]
            q.append(w.move(0, S_ / 2 - t / 2, h / 2).rot("z", 90 * i))
        return join(*q)
    return shell("card_greasy", "card", "pizza_side"), shell("card_greasy", "pizza_lid", "card").scale(1.012, 1.012, 1.0)


def bag(front, back, w=130.0, h=186.0, fat=40.0, seed=0, opened=False, nx=16, ny=20):
    """A crisp packet standing in the XZ plane, front to +Y."""
    r = rng(seed)
    ph = r.random(8) * 6

    def pt(u, v, s):
        x, z = (u - 0.5) * w, v * h
        e = (1 - (2 * u - 1) ** 2) ** 0.55 if 0 < u < 1 else 0.0
        seal = 13.0 / h
        q = np.clip((v - seal) / 0.26, 0, 1) if v < 0.5 else np.clip((1 - seal - v) / (0.20 if opened else 0.26), 0, 1)
        q = q * q * (3 - 2 * q)
        puff = fat / 2 * e * (q ** 0.6)
        n = 1.8 * math.sin(9 * u + ph[0] + 4 * v) * math.cos(7 * v + ph[1]) + 1.3 * math.sin(17 * u + ph[2]) * math.sin(13 * v + ph[3] + 5 * u)
        y = s * (puff + 0.8 + n * q * e * (1.0 if s > 0 else 0.8)) + 2.2 * math.sin(6 * u + ph[4]) * (1 - q)
        x *= 1 - 0.055 * q
        if opened and v > 1 - seal:
            y = s * (9.0 * e + 1.0) + 2.2 * math.sin(6 * u + ph[4])
        return (x, y, z + 2.0 * math.sin(5 * u + ph[5]) * (1 - q))
    V, F, Mt = [], [], []
    vs = np.r_[0, 13 / h, np.linspace(0.13, 0.87, ny - 3), 1 - 13 / h, 1]
    us = 0.5 - 0.5 * np.cos(np.linspace(0, PI, nx + 1))
    for s in (1, -1):
        o = len(V)
        for v in vs:
            for u in us:
                V.append(pt(u, v, s if 0 < u < 1 else 0.01 * s))
        k_ = nx + 1
        for j in range(len(vs) - 1):
            for i in range(nx):
                q = [o + j * k_ + i, o + j * k_ + i + 1, o + (j + 1) * k_ + i + 1, o + (j + 1) * k_ + i]
                F.append(q[::-1] if s > 0 else q)
                Mt.append(front if s > 0 else back)
    g = Geo(V, F, front, 75)
    g.m = Mt
    if opened:                                               # the inside shows where it was torn
        inn = Geo([(x * 0.985, y * 0.90, z - 0.6) for x, y, z in V], [f[::-1] for f in F], "foil", 75).filter(lambda c, n: c[2] > h * 0.80)
        g = join(g, inn)
    return g


# ---------------------------------------------------------------- the list

def props():
    P = []
    lab = {"beer_label": CM(40, 101, 165), "beer_back": CM(48, 88, 98, 270), "beer_neck": CM(178, 197, 178), "pils_label": CM(40, 101, 165)}
    dens = {None: 0.8, "beer_label": 1.75, "pils_label": 1.75, "beer_back": 1.3, "beer_neck": 1.3, "glass_brown_in": 0.25}
    P.append(Prop("beer_bottle", Part(mm(bottle()), maps=lab, dens=dens), "Brown beer bottle, opened: Old Regret best bitter. Fits the hand clips made for 'bottle'.",
                  grip=game((0, 0, 0.09)), mouth=game((0, 0, 0.23))))
    P.append(Prop("beer_bottle_b", Part(mm(bottle("pils_label", neck=None)), maps=lab, dens=dens), "The other beer: Stadthalle premium pils, opened.",
                  grip=game((0, 0, 0.09)), mouth=game((0, 0, 0.23))))
    P.append(Prop("beer_bottle_broken", Part(mm(broken_body()), maps=lab, dens={None: 0.6, "beer_label": 0.9, "glass_brown_in": 0.4}), "What stays standing when the neck comes off: jagged top edge."))
    nk = mm(broken_neck())
    m = R("y", 90) @ T(0, 0, -0.185)
    m = T(0, 0, -float(nk.xf(m).v[:, 2].min())) @ m
    P.append(Prop("beer_bottle_neck", Part(nk.xf(m), maps={"beer_neck": after(m, CM(178, 197, 178))}, dens=0.7), "The neck that belongs to it, lying down: mouth at +x, jagged end at -x."))
    for i in range(5):
        P.append(Prop("beer_shard_%d" % (i + 1), Part(mm(shard(i)), maps={"beer_label": TOP(90, 62)}, dens=0.7), "Shard %d of the same bottle%s." % (i + 1, ", with a bit of label" if i == 0 else "")))
    body, cells = crate()
    r = rng(3)
    empty = {2, 5, 9, 15, 16, 21, 22}
    caps, opn = [], []
    for i, (x, y) in enumerate(cells):
        if i in empty:
            continue
        m = M4(x + r.normal() * 1.2, y + r.normal() * 1.2, 0, r.random() * 360, r.normal() * 1.0, r.normal() * 1.0)
        (opn if i % 3 == 0 else caps).append(m)
    flat_ = {"crate_long": lambda p, c: np.where((c[:, 1] > 0)[:, None], FRONT(400, 270)(p, c), BACKSIDE(400, 270)(p, c)),
             "crate_short": lambda p, c: np.where((c[:, 0] > 0)[:, None], np.stack([p[:, 1] / 0.3 + 0.5, p[:, 2] / 0.27], 1), np.stack([0.5 - p[:, 1] / 0.3, p[:, 2] / 0.27], 1))}
    nm = {"beer_neck": CM(186, 205, 360)}
    P.append(Prop("beer_crate", [Part(mm(body), maps=flat_, dens={None: 0.30, "crate_long": 0.55, "crate_short": 0.55}), Part(low_bottle(True), caps, nm, 0.55), Part(low_bottle(False), opn, nm, 0.55)],
                  "Plastic crate of Old Regret, 17 of 24 bottles left, some already empty."))
    P.append(Prop("beer_crate_empty", Part(mm(crate()[0]), maps=flat_, dens={None: 0.16, "crate_long": 0.28, "crate_short": 0.28}), "The same crate with nothing in it. Not a seat."))
    tm = {q: cylmap(0.0, h * MM, 0, 360) for q, h in (("tin_pils", 146.0), ("tin_deputy", 146.0), ("tin_overtime", 130.0))}
    for id_, m, r_, h, txt in (("tin_pils", "tin_pils", 33, 146, "440 ml tin of Stadthalle, opened."), ("tin_deputy", "tin_deputy", 33, 146, "440 ml tin of Deputy strong cider, opened."),
                               ("tin_overtime", "tin_overtime", 26.5, 130, "Slim tin of Overtime, an energy drink.")):
        P.append(Prop(id_, Part(mm(tin(m, r_, h)), maps=tm, dens={None: 0.75, m: 1.0, "tin_hole": 0.3}), txt))
    a = tin("tin_pils", rows=16, n=30)
    uv = keep_uv(a, 146.0, "tin_pils")
    P.append(Prop("tin_pils_crushed", Part(mm(on_floor(squeeze(a, 146.0, seed=2))), maps={"tin_pils": uv}, dens={None: 0.6, "tin_pils": 0.8}), "The same tin after somebody made a point."))
    a = tin("tin_deputy", rows=18, n=30)
    uv = keep_uv(a, 146.0, "tin_deputy")
    P.append(Prop("tin_deputy_flat", Part(mm(on_floor(stamp(a, 146.0, seed=4))), maps={"tin_deputy": uv}, dens={None: 0.6, "tin_deputy": 0.7}), "Trodden flat for the recycling that nobody collects."))
    # mugs: the handle is on the right for whoever stands in front
    mm_ = lambda n: {n: cylmap(6 * MM, 88 * MM, 0, 360)}       # noqa: E731
    P.append(Prop("mug_kaput", Part(mm(mug("mug_kaput", "mug_kaput_plain", "mug_in", liquid=66)), maps=mm_("mug_kaput"), dens={None: 0.7, "mug_kaput": 1.0, "mug_in": 0.5}),
                  "Trade counter mug, two thirds full of tea with a skin on it."))
    P.append(Prop("mug_bowls", Part(mm(mug("mug_bowls", "mug_bowls_plain", "mug_in")), maps=mm_("mug_bowls"), dens={None: 0.7, "mug_bowls": 1.0, "mug_in": 0.6}),
                  "Bowls club mug, empty, with the rings of every tea it has held."))
    st = mug("stone", "stone", "stone_in", h=86, r=43, liquid=40)
    tp = lathe([(43.35, 34), (43.35, 58)], 8, "masking", arc=math.radians(85), start=math.radians(90 - 42.5))
    bt = butt(26, 3).rot("x", 84).rot("z", 40).move(-9, 7, 43.0)
    P.append(Prop("mug_tape", Part(mm([st, tp, bt]), maps={"masking": CM(34, 58, 85)}, dens={None: 0.7, "masking": 1.2, "stone_in": 0.4}), "Stoneware mug, NOT YOURS on tape, cold coffee, one cigarette end."))
    P.append(whisky())
    P += cups()
    # pizza
    base, lid = pizza_box()
    side = {"pizza_side": lambda p, c: np.stack([(p * _along(c)).sum(1) / 0.33 + 0.5, p[:, 2] / 0.038], 1)}
    shut = T(0, 0, 42) @ R("x", 180)
    P.append(Prop("pizza_box", Part(mm([base, lid.xf(shut)]), maps={**side, "pizza_lid": TOP(334, 334)}, dens={None: 0.18, "pizza_lid": 0.62, "pizza_side": 0.5, "card": 0.12}),
                  "Pizza Unit 9, closed. Nobody knows what is in it."))
    wide = T(0, -168, 40) @ R("x", 106) @ T(0, 168, -42) @ shut                       # the same lid, swung open round its back edge
    dip = join(lathe([(0, 1), (24, 1), (30, 0), (33, 26), (35, 27), (33.5, 26.6), (30.5, 9)], 20, "cup_white", caps=(False, False), ang=60),
               lathe([(30.7, 11), (0, 10.5)], 20, "dip", caps=(False, False))).move(-112, 112, 3.2)
    w2 = np.diag((MM, MM, MM, 1.0)) @ wide @ np.linalg.inv(shut) @ np.diag((1 / MM, 1 / MM, 1 / MM, 1.0))
    parts = [Part(mm([base, lid.xf(wide), dip]), maps={**side, "pizza_lid": after(w2, TOP(334, 334))}, dens={None: 0.18, "card_greasy": 0.42, "pizza_lid": 0.3, "pizza_side": 0.5, "card": 0.12})]
    whole = lambda p, c: p[:, :2] / 0.3 + 0.5            # noqa: E731
    for g, at in ((slice_(20, 64, seed=1), M4(-34, -40, 3.2)), (slice_(100, 143, bite=52, seed=2), M4(14, 14, 3.2, 200)), (crust(250, 290, 3), M4(20, 230, 3.2, 14)),
                  (crust(200, 238, 4), M4(-122, -52, 3.2, 120))):
        parts.append(Part(mm(g), [at], maps={"pizza": whole}, dens={None: 0.45, "pizza": 0.95}))
    P.append(Prop("pizza_box_open", parts, "Open box with what is left: one slice, one bitten slice, two crusts and the garlic dip."))
    P.append(lying("crisps_onion", bag("crisps_onion", "crisps_back", seed=1, fat=46), "Hodge's cheese and onion, not opened yet, lying on its back."))
    P.append(lying("crisps_open", bag("crisps_salt", "crisps_back", seed=5, fat=30, opened=True), "Hodge's ready salted, torn open, with crumbs and two crisps beside it.", crisps_loose()))
    # beer mat and caps
    mt = plate(rrect(94, 94, 7, 4), 1.6, 0.3, seg=1, mat="mat_edge").move(z=0.8)
    fn, _ = mt.normals()
    mt.m = ["mat_front" if q[2] > 0.9 else "mat_back" if q[2] < -0.9 else "mat_edge" for q in fn]
    P.append(Prop("beer_mat", Part(mm(mt), maps={"mat_front": TOP(94, 94), "mat_back": TOP(94, 94)}, dens={None: 0.3, "mat_front": 0.9, "mat_back": 0.3}), "Beer mat, front up: Old Regret."))
    mb = mt.rot("y", 180).move(z=1.6)
    P.append(Prop("beer_mat_tab", Part(mm(mb), maps={"mat_front": TOP(94, 94), "mat_back": TOP(94, 94)}, dens={None: 0.3, "mat_front": 0.3, "mat_back": 0.9}), "Beer mat, back up: who owes what."))
    r = rng(9)
    a, b = [], []
    for i, (x, y) in enumerate(((0, 0), (41, 12), (-30, 26), (18, 44), (-22, -31), (52, -26))):
        up = i % 2 == 0
        (a if i < 4 else b).append(M4(x, y, 0 if up else 6.6, r.random() * 360, 0 if up else 180) if i != 2 else M4(x, y, 4.0, 30, 24))
    P.append(Prop("bottle_caps", [Part(mm(crown_two("crown_red")), a, dens=1.3), Part(mm(crown_two("crown")), b, dens=1.3)], "Six crown caps, some of them upside down."))
    return P


def crown_two(m):
    c = crown(m)
    inn = Geo(c.v * (0.94, 0.94, 0.9), [f[::-1] for f in c.f], "alu", 50)
    return [c, inn]


def _along(c):
    """Direction along the side of a square box, left to right for whoever looks at that side."""
    x = np.abs(c[:, 0]) > np.abs(c[:, 1])
    out_ = np.zeros((len(c), 3))
    out_[~x, 0] = -np.sign(c[~x, 1])
    out_[x, 1] = np.sign(c[x, 0])
    return out_


def keep_uv(geo, h, mat):
    """Where the print of a tin is before it is crushed; the corners come back in the same order afterwards."""
    fn = cylmap(0.0, h, 0.0, 360.0)
    store = np.concatenate([fn(geo.v[list(f)], np.repeat(geo.v[list(f)].mean(0)[None], len(f), 0)) for f, m in zip(geo.f, geo.m) if m == mat])

    def back(p, c):
        assert len(p) == len(store), (len(p), len(store))
        return store
    return back


def lying(id_, g, about, extra=()):
    """A bag modelled upright, laid on its back so that its print reads from the front."""
    m = R("x", 90)
    m = T(0, 94, -float(g.xf(m).v[:, 2].min())) @ m
    s = np.diag((MM, MM, MM, 1.0))
    maps = {"crisps_onion": FRONT(132, 188), "crisps_salt": FRONT(132, 188), "crisps_back": BACKSIDE(132, 188)}
    return Prop(id_, [Part(mm(g.xf(m)), maps={k_: after(s @ m @ np.linalg.inv(s), v) for k_, v in maps.items()}, dens={None: 0.75, "crisps_back": 0.45, "foil": 0.3})] + list(extra), about)


def dish(fn, nu, nv, mat, t=1.2):
    """A round sheet fn(angle 0..1, radius 0..1) with its underside t lower."""
    V, F = [(0.0, 0.0, fn(0, 0)[2])], []
    for j in range(1, nv + 1):
        V += [fn(i / nu, j / nv) for i in range(nu)]
    for i in range(nu):
        q = (i + 1) % nu
        F.append([0, 1 + i, 1 + q])
        for j in range(nv - 1):
            F.append([1 + j * nu + i, 1 + (j + 1) * nu + i, 1 + (j + 1) * nu + q, 1 + j * nu + q])
    return join(Geo(V, F, mat, 80), Geo([(x, y, z - t) for x, y, z in V], [f[::-1] for f in F], mat, 80))


def crisps_loose():
    r = rng(12)

    def one(u, v):
        x, y = v * 21 * math.cos(TAU * u) * (1 + 0.06 * math.sin(3 * TAU * u)), v * 16 * math.sin(TAU * u) * (1 + 0.05 * math.sin(2 * TAU * u + 1))
        return (x, y, 7.5 * (x / 21) ** 2 + 1.8 * math.sin(TAU * u * 4 + 1) * v ** 3 + 2.0)
    crumbs = [ball(1.2 + r.random() * 1.4, 5, 3, "crisp").move(r.normal(0, 26), 118 + r.random() * 50, 0.8) for _ in range(12)]
    return [Part(mm(dish(one, 22, 4, "crisp", 0.9)), [M4(-22, 122, 0, 20), M4(26, 141, 0.2, 130, 4)], dens=0.7), Part(mm(crumbs), dens=0.4)]


def whisky():
    """Square-shouldered bottle, a third left."""
    s, c = 82.0, 13.0
    o = rrect(s, s, c, 4)
    a = np.arctan2(o[:, 1], o[:, 0])
    ring = lambda w, r_, z: np.c_[rrect(w, w, r_, 4), np.full(len(o), z)]       # noqa: E731
    rnd = lambda r_, z: np.c_[r_ * np.cos(a), r_ * np.sin(a), np.full(len(o), z)]       # noqa: E731
    secs = [ring(s - 10, c - 4, 0.0), ring(s - 2.5, c - 1, 1.6), ring(s, c, 5.0), ring(s, c, 158), ring(s - 2.5, c, 166), ring(s - 13, c + 2, 173), rnd(24, 180), rnd(17.5, 187), rnd(15.2, 200), rnd(15.0, 226),
            rnd(16.6, 227), rnd(16.6, 232)]
    g = [loft(secs, caps=(True, False), mat="glass_clear", ang=50)]
    lv = 62.0
    k_ = lambda q: ring(s - 7, c - 3, q)            # noqa: E731
    g.append(loft([ring(s - 16, c - 6, 9.0), k_(12.0), k_(lv), k_(lv + 0.4)], caps=(True, True), mat="whisky", ang=50))
    cap = cyl(17.4, 26, 28, 1.4, 2, "cap_black").move(z=240)
    g.append(cap)
    lab = box(70, 0.5, 78, 0, 1, "whisky_label").move(0, s / 2 + 0.35, 92)
    lab = lab.filter(lambda q, m: m[1] > 0.5)
    bk = box(70, 0.5, 78, 0, 1, "whisky_label").move(0, -s / 2 - 0.35, 92).filter(lambda q, m: m[1] < -0.5)
    bk = bk.mat("beer_back")
    return Prop("whisky_bottle", Part(mm(g + [lab, bk]), maps={"whisky_label": FRONT(70, 78, 53), "beer_back": BACKSIDE(70, 78, 53)}, dens={None: 0.6, "whisky_label": 1.7, "beer_back": 0.9, "whisky": 0.35}),
                "Glenthrift blended Scotch, matured for three years as required by law. A third is left. The glass is its own see-through surface.")


def cup(mat, h=148.0, r0=31.0, r1=46.0, n=28, wall=1.2):
    rr = lambda z: r0 + (r1 - r0) * z / h         # noqa: E731
    o = [(r0 - 5, 3.0), (r0 - 3, 0), (r0, 0.4)] + [(rr(z), z) for z in (24, 60, 96, h - 12)] + [(r1 - 0.2, h - 3), (r1 + 1.6, h - 1.4), (r1 + 1.2, h), (r1 - 0.4, h - 0.3)]
    return lathe(o, n, mat, caps=(True, False), ang=60)


def cups():
    out_ = []
    g = [cup("glass_cup"), lathe([(33.2, 27.5), (31.8, 25.6), (0, 25.2)], 28, "dregs", caps=(False, False), ang=60), lathe([(28.0, 4.0), (30.0, 5.0), (33.4, 27.5)], 28, "dregs", caps=(True, False), ang=60)]
    out_.append(Prop("plastic_cup", Part(mm(g), dens=0.6), "Clear plastic pint with a finger of beer in it. The cup is its own see-through surface."))
    fine = lathe([(r_, z) for r_, z in [(26, 3.0), (28, 0), (31, 0.4)] + [(31 + 15 * z / 148.0, z) for z in np.linspace(10, 136, 15)] + [(45.8, 145), (47.6, 146.6), (47.2, 148), (45.6, 147.7)]],
                 30, "glass_cup", caps=(True, False), ang=60)
    sq = on_floor(squeeze(fine, 148.0, 0.55, 0.60, 22, 0.82, 12, seed=7).rot("x", 84).rot("z", 35))
    lo, hi = sq.bounds()
    sq = sq.move(-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, 0)
    drop = dish(lambda u, v: (v * 15 * math.cos(TAU * u) * (1 + 0.2 * math.sin(3 * TAU * u)), v * 11 * math.sin(TAU * u), 1.6 * (1 - v * v) + 0.1), 14, 3, "dregs", 0.0).filter(lambda q, m: m[2] > 0).move(38, 48, 0)
    out_.append(Prop("plastic_cup_crushed", Part(mm([sq, drop]), dens=0.5), "The same cup, finished with."))

    def vend(n=30):
        """Ribbed vending machine cup."""
        pr = [(20.5, 3), (22.5, 0), (24.0, 0.6)]
        for i in range(12):
            z = 8 + i * 5.6
            pr += [(24.0 + z * 0.128 + 0.9, z), (24.0 + (z + 2.8) * 0.128 - 0.2, z + 2.8)]
        pr += [(34.6, 77), (36.4, 78.6), (36.0, 80), (34.2, 79.4)]
        inn = [(34.2, 79.4), (33.0, 74), (25.5, 16), (23, 4.5)]
        return [lathe(pr, n, "cup_white", caps=(True, False), ang=60), lathe(inn, n, "cup_white_in", caps=(False, True), ang=60)]
    out_.append(Prop("vending_cup", Part(mm(vend()), dens=0.7), "White vending machine cup with a coffee ring in it."))
    rim = lathe([(33.5, 73), (34.6, 77), (36.4, 78.6), (36.0, 80), (34.2, 79.4), (33.0, 74)], 26, "cup_white", caps=(False, False), ang=60)
    out_.append(Prop("vending_cup_stack", [Part(mm(vend(26)), dens=0.6), Part(mm(rim), [M4(z=9.0 * i, x=0.4 * math.sin(i * 1.7), y=0.4 * math.cos(i * 2.3)) for i in range(1, 9)], dens=0.4)],
                     "Nine of them, stacked."))
    return out_


if __name__ == "__main__":
    ids, flags = argv()
    reset()
    materials()
    smoke_materials()
    big = {"beer_crate", "beer_crate_empty", "pizza_box", "pizza_box_open", "crisps_onion", "crisps_open"}
    for name, want in (("drink", lambda p: p.id not in big), ("food", lambda p: p.id in big)):
        if ids and name not in ids:
            continue
        bake(name, [p for p in props() if want(p)], 2048, quick="--quick" in flags)
