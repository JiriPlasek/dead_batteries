"""What crashed: a saucer of 64 m, broken in two, its left half (-X) under the ground, its right edge 11 m in the air.

saucer_wreck  the gap runs along Y, 11 m wide between upright torn walls. Heading +X one drives up over the left half, jumps the gap, crosses
              the right half and leaves it at its raised edge. Along the trench (Y) the earth it has pushed up is a quarter pipe on both sides
              of the gap
hull_plate_a  pieces of the hull that lie about as ramps, heading +Y
hull_plate_b
hull_plate_c
saucer_core   what is still glowing
"""
import math

import a51
import kit
import parts
from a51 import body, linspace, quad, strip, wallface
from kit import Vector, clamp, lerp, rad

IDS = ["saucer_wreck", "hull_plate_a", "hull_plate_b", "hull_plate_c", "saucer_core"]
SHOTS = {
    "saucer_wreck": dict(night=True, views=[(158, 13, 96, (1, 0, 3.0), 30), (180, 5, 58, (0, -20, 5.5), 26), (52, 11, 80, (8, 0, 4.0), 30), (210, 40, 100, (0, 0, 0), 30)],
                         cars=lambda: [(-19.0, 3.0, top_at(-19.0 + OFF, 3.0)[0] + 0.05, -90, 28, 0), (0.6, -23, 0.0, 0), (26, -3, top_at(26 - OFF, -3.0)[0] + 0.05, -90, 0, 0)]),
    "hull_plate_a": dict(night=True, views=[(150, 12, 24, (0, 0, 1.2), 30), (20, 10, 26, (0, 0, 1.2), 30)], cars=[(1.0, -2.0, 0.75, 0, 10, 0)]),
    "hull_plate_b": dict(night=True, views=[(145, 12, 20, (0, 0, 0.9), 30)], cars=[(1.0, -2.0, 0.5, 0, 9, 0)]),
    "hull_plate_c": dict(night=True, views=[(145, 12, 16, (0, 0, 0.7), 30), (30, 9, 17, (0, 0, 0.7), 30)], cars=[(3.6, -4.5, 0.0, 20)]),
    "saucer_core": dict(night=True, views=[(20, 8, 17, (0, 0, 2.8), 30)], cars=[(4.6, 1.5, 0, 200)]),
}

TILT, ZC, RIM = rad(15.0), 2.5, 31.5
CT, ST = math.cos(TILT), math.sin(TILT)
GAP, NR = 5.5, 0.25                             # half width of the gap, rounding of its lips
OFF = GAP + 0.24                                # each half is moved away from the middle by this
DEEP = -5.0


def wt(r):
    """Upper side of the disc over its own middle plane."""
    return 0.5 + (RIM * RIM - r * r) / 152.0 + 1.6 * math.exp(-(r / 9.0) ** 4)


def wb(r):
    return -(0.5 + 4.2 * (1 - (r / RIM) ** 2))


def place(X, Y, W):
    """From the disc to where it lies (before the halves are moved apart)."""
    return Vector((X * CT - W * ST, Y, ZC + X * ST + W * CT))


def _solve(x, y, w):
    X = x / CT
    for _ in range(14):
        X = (x + w(math.hypot(X, y)) * ST) / CT
    return X


def top_at(x, y):
    """(height of the upper side over a place on the ground, the disc's own X there)."""
    X = _solve(x, y, wt)
    return ZC + X * ST + wt(math.hypot(X, y)) * CT, X


def bot_at(x, y):
    X = _solve(x, y, wb)
    return ZC + X * ST + wb(math.hypot(X, y)) * CT, X


def edge_r(f):
    """Radius of the hull f degrees away from the gap: a piece of the rim is missing on both sides of it."""
    return lerp(27.5, RIM, kit.smooth(14.0, 28.0, f))


def ray(fi, rho):
    return rho * math.cos(rad(fi)), rho * math.sin(rad(fi))


def edge(fi, f, at):
    """How far out along a ray the hull ends, and its height there."""
    want, lo, hi = edge_r(f), 10.0, 36.0
    for _ in range(40):
        m = (lo + hi) / 2
        x, y = ray(fi, m)
        if math.hypot(at(x, y)[1], y) < want:
            lo = m
        else:
            hi = m
    return lo, at(*ray(fi, lo))[0]


def slope(fi, rho):
    """How steeply the upper side rises along a ray toward the middle, in radians."""
    e = 0.05
    return math.atan2(top_at(*ray(fi, rho - e))[0] - top_at(*ray(fi, rho + e))[0], 2 * e)


def from_gap(fi):
    return abs(abs((fi + 180.0) % 360.0 - 180.0) - 90.0)


NB = 21                                                                     # pieces of the bank


def bank_line(R, a, L):
    """Points (distance from the toe, height) of a bank: foot of radius R up to the angle a, then L metres straight, in NB equal pieces."""
    tot = R * a + L
    out = []
    for i in range(NB + 1):
        s = tot * i / NB
        if s <= R * a:
            out.append((R * math.sin(s / R), R * (1 - math.cos(s / R))))
        else:
            q = s - R * a
            out.append((R * math.sin(a) + q * math.cos(a), R * (1 - math.cos(a)) + q * math.sin(a)))
    return out


def rows_in(end):
    """Rows of the hull from the middle to its edge: fine over the dome, coarser outside."""
    return [0.35, 1.2, 2.4, 3.6, 4.8, 6.0, 7.2, 8.4, 9.6, 10.8, 12.0, 13.2] + [lerp(13.2, end, i / 6) for i in range(1, 7)]


def left_profile(fi):
    """(rows of the hull [(rho, z)], rows of the bank [(rho, z)] from the hull to the toe, how the hull ends)."""
    f = from_gap(fi)
    R = lerp(6.0, 10.0, kit.smooth(10.0, 60.0, f))
    re, ze = edge(fi, f, top_at)
    need = lambda rho: top_at(*ray(fi, rho))[0] - R * (1 - math.cos(slope(fi, rho)))
    if need(re) >= 0:                           # the edge stands clear of the ground: the bank ends at it
        a = math.acos(max(-1.0, 1 - ze / R))
        L = 0.0
        if a > rad(62):
            a = rad(62)
            L = (ze - R * (1 - math.cos(a))) / math.sin(a)
        end, z1 = re, ze
    else:                                       # the bank runs into the hull without a kink
        lo, hi = re - 12.0, re
        for _ in range(40):
            m = (lo + hi) / 2
            if need(m) > 0:
                lo = m
            else:
                hi = m
        end = lo
        a, L, z1 = slope(fi, end), 0.0, top_at(*ray(fi, end))[0]
    B = bank_line(R, a, L)
    U = B[-1][0]
    bank = []
    for u, z in reversed(B):
        q = clamp(z / max(1e-6, B[-1][1]))
        bank.append((end + U - u, z + a51.dip(u) * (1 - q ** 3)))
    return [(r, top_at(*ray(fi, r))[0]) for r in rows_in(end)], bank, a


def right_profile(fi):
    """(upper side from the middle to the edge, round the edge, lower side inwards, the bank from inside the hull to its toe)."""
    f = from_gap(fi)
    ra, za = edge(fi, f, top_at)
    rb, zb = edge(fi, f, bot_at)
    top = [(r, top_at(*ray(fi, r))[0]) for r in rows_in(ra)]
    A, B = Vector((ra, za)), Vector((rb, zb))
    m, h = (A + B) / 2, (A - B) / 2
    o = Vector((h.y, -h.x)).normalized() * 0.5
    rim = [tuple(m + h * math.cos(rad(b)) + o * math.sin(rad(b))) for b in linspace(0, 180, 8)]
    # the bank: up to the edge beside the gap, then it gives way and ends under the belly
    k = kit.smooth(14.0, 27.0, f)
    low = lambda r: bot_at(*ray(fi, r))[0]
    lo, hi = 0.5, rb
    for _ in range(40):                         # where the belly is 2.6 m over the ground
        q = (lo + hi) / 2
        if low(q) < 2.6:
            lo = q
        else:
            hi = q
    R0, a0 = 6.0, rad(62)
    L0 = max(0.0, (za - R0 * (1 - math.cos(a0))) / math.sin(a0))
    t0 = ra + R0 * math.sin(a0) + L0 * math.cos(a0)
    t1 = lo + 3.1
    R, a, toe = lerp(R0, 3.2, k), lerp(a0, rad(80), k), lerp(t0, t1, k)
    if k <= 0:
        line = bank_line(R, a, L0)
    else:                                       # as far as it takes to disappear in the hull
        L = 0.0
        while L < 8:
            r, z = toe - (R * math.sin(a) + L * math.cos(a)), R * (1 - math.cos(a)) + L * math.sin(a)
            if (z > low(r) + 0.35 and r < rb - 0.2) or z > za - 0.4:
                break
            L += 0.05
        line = bank_line(R, a, L)
    U = line[-1][0]
    bank = [(toe - u, z + a51.dip(u) * (1 - clamp(z / line[-1][1]) ** 3)) for u, z in reversed(line)]
    ri = lo - 2.0
    belly = [(r, low(r)) for r in linspace(rb, max(1.5, ri), 7)]
    return top, rim, belly, bank


def spokes(a0, a1, n=62):
    """Directions of the columns: closer together near the gap."""
    return [lerp(a0, a1, i / n) for i in range(n + 1)]


def grid(prof, sg, fis):
    """P[i][j] of a list of profiles: row i, column j."""
    n = len(prof[0])
    return [[Vector((sg * OFF + ray(fi, p[i][0])[0], ray(fi, p[i][0])[1], p[i][1])) for p, fi in zip(prof, fis)] for i in range(n)]


def lip(pts, sg):
    """Rounded edge along the gap: rows of points from the hull to where the upright wall begins. sg = -1 for the left half."""
    out = []
    h = Vector((-sg, 0, 0))
    n = 5
    for i in range(1, n + 1):
        r = []
        for p in pts:
            y = p.y
            e = 0.05
            x = p.x - sg * OFF
            z = lambda q: top_at(q, y)[0]
            nn = Vector((-(z(x + e) - z(x - e)) / (2 * e), 0, 1)).normalized()
            d = nn.angle(h)
            s = (h - nn * nn.dot(h)).normalized()
            b = d * i / n
            c = p - nn * NR
            r.append(c + (nn * math.cos(b) + s * math.sin(b)) * NR)
        out.append(r)
    return out


def halves(g, mats=None):
    """Everything of the wreck that is driven on. Returns what the finished model builds upon."""
    res = {}
    for sg in (-1, 1):
        fis = spokes(90, 270) if sg < 0 else spokes(-90, 90)
        if sg < 0:
            prof = [left_profile(f) for f in fis]
            parts_ = [("hull", 0, "metal_grey"), ("bank", 1, "concrete_dirty")]
        else:
            prof = [right_profile(f) for f in fis]
            parts_ = [("hull", 0, "metal_grey"), ("rim", 1, "metal_grey"), ("belly", 2, "metal_grey"), ("bank", 3, "concrete_dirty")]
        G = {}
        for name, k, mat in parts_:
            P = grid([p[k] for p in prof], sg, fis)
            if name == "bank" and sg < 0:
                P[0] = [q.copy() for q in G["hull"][-1]]
            if name == "rim":
                P[0] = [q.copy() for q in G["hull"][-1]]
            G[name] = P
            down = Vector((0, 0, -1)) if name in ("hull", "bank") else None
            if name == "belly":
                Q = [[p + Vector((0, 0, 1)) for p in r] for r in P]
            elif name == "rim":
                Q = [[Vector((lerp(p.x, sg * OFF, 0.05), p.y * 0.95, (P[0][j].z + P[-1][j].z) / 2)) for j, p in enumerate(r)] for r in P]
            else:
                Q = [[p + down for p in r] for r in P]
            body(g, P, Q, mat=(mats or {}).get(name, mat), bottom=False, edges="", seed=71 + k, uv=(lambda p, i, j: (p.x, p.y)) if name in ("hull", "bank", "belly") else None,
                 panel=(4, 8) if name == "hull" else None, wear=0.1 if name != "hull" else 0.0)
        # the middle: a fan round the point where all rays begin
        H = G["hull"]
        c = Vector((sg * OFF, 0, top_at(0, 0)[0]))
        for a, b in zip(H[0], H[0][1:]):
            g.face([c, a, b], (mats or {}).get("hull", "metal_grey"), out=(0, 0, 1), smooth=True)
        # along the gap: from the toe on one side over everything to the toe on the other
        n = len(fis) - 1
        col = lambda name, j: [r[j] for r in G[name]]
        ja, jb = (0, n) if sg < 0 else (n, 0)                                 # the columns at +Y and at -Y
        over = lambda j: list(reversed(col("bank", j))) + list(reversed(col("hull", j)))[1:]
        line = over(ja) + [c] + list(reversed(over(jb)))
        hull_line = list(reversed(col("hull", ja))) + [c] + col("hull", jb)
        G["c"], G["fis"], G["line"], G["hull_line"] = c, fis, line, hull_line
        top_line = [q.copy() for q in line]
        L = [top_line] + lip_any(top_line, sg)
        with g.part():
            for r0, r1 in zip(L, L[1:]):
                for i in range(len(r0) - 1):
                    quad(g, [r0[i], r0[i + 1], r1[i + 1], r1[i]], (mats or {}).get("hull", "metal_grey") if abs(r0[i].y + r0[i + 1].y) < 55 else (mats or {}).get("bank", "concrete_dirty"),
                         out=(-sg, 0, 0.6), smooth=True)
        G["wall"] = L[-1]
        res[sg] = G
    return res


def lip_any(pts, sg):
    """Like lip(), for a line that also goes down the banks: there the edge gets less and less round toward the ground."""
    out = []
    n = 5
    h = Vector((-sg, 0, 0))
    for i in range(1, n + 1):
        r = []
        for p in pts:
            x, y = p.x - sg * OFF, p.y
            on_hull = abs(y) < 27.4
            e = 0.05
            tilt = (top_at(x + e, y)[0] - top_at(x - e, y)[0]) / (2 * e) if on_hull else ST * clamp(p.z / 4.0)
            nn = Vector((-tilt, 0, 1)).normalized()
            R = NR
            d = nn.angle(h)
            s = (h - nn * nn.dot(h)).normalized()
            b = d * i / n
            c = p - nn * R
            r.append(c + (nn * math.cos(b) + s * math.sin(b)) * R)
        out.append(r)
    return out


def wreck():
    s = a51.Thing("saucer_wreck", seed=601, reach=6.0, rise=1.0, rays=30, grime=0.35)
    v, c = s.v, s.c
    for g in ((c, v) if a51.GREY else (c,)):
        G = halves(g)
        for sg in (-1, 1):
            W = G[sg]["wall"]
            x = sum(p.x for p in W) / len(W)
            poly = [(p.y, p.z) for p in W] + [(W[-1].y, DEEP), (W[0].y, DEEP)]
            wallface(g, poly, [], lambda u, z: (x, u, z), "concrete_dirty", 2.5, (-sg, 0, 0))
        if g is c:
            info = G
            for sg in (-1, 1):                  # close it under the ground
                toe = G[sg]["bank"][-1]
                for a, b in zip(toe, toe[1:]):
                    g.face([a, b, Vector((b.x, b.y, DEEP)), Vector((a.x, a.y, DEEP))])
                g.face([Vector((p.x, p.y, DEEP)) for p in toe])
    for sg, n in ((-1, "left"), (1, "right")):
        G = info[sg]
        W = G["wall"]
        toe = G["bank"][-1]
        top = max(p.z for p in G["line"])
        bend = 0.0
        for name in ("hull", "bank"):
            P = G[name]
            for j in range(len(P[0])):
                for i in range(1, len(P) - 1):
                    a, b = P[i][j] - P[i - 1][j], P[i + 1][j] - P[i][j]
                    if a.length > 1e-3 and b.length > 1e-3:
                        bend = max(bend, math.degrees(a.angle(b)))
        print("RIDE saucer_wreck %s: wall at x %.2f, up to %.2f; toe x %.2f to %.2f, y %.2f to %.2f; bend along a ray %.2f deg" % (
            n, sum(p.x for p in W) / len(W), top, min(p.x for p in toe), max(p.x for p in toe), min(p.y for p in toe), max(p.y for p in toe), bend))
    A = [(from_gap(f), round(math.degrees(left_profile(f)[2]), 1), round(left_profile(f)[1][0][1], 2)) for f in (90, 95, 100, 105, 110, 115, 120, 135, 150, 180)]
    print("RIDE saucer_wreck bank (degrees from the gap, angle at the hull, height there):", A)
    R = info[1]
    print("RIDE saucer_wreck raised edge: x %.2f, top %.2f, clear under it %.2f" % (max(p.x for p in R["rim"][3]), R["hull"][-1][len(R["fis"]) // 2].z, R["rim"][-1][len(R["fis"]) // 2].z))
    if not a51.GREY:
        dress(s)
    return s


TT = math.tan(TILT)
RAYS = (3, 11, 19, 27, 35, 43, 51, 59)                                          # columns with a joint
DECKS = (0.80, 3.70, 6.60)
RIBS = (-24.0, -19.0, -14.0, -9.5, -5.0, -2.1, 2.1, 5.0, 9.5, 14.0, 19.0, 24.0)


def dress(s):
    v = s.v
    rng = kit.random.Random(17)
    H = "hull_alien"
    G = halves(v, {"hull": H, "rim": H, "belly": H, "bank": "burnt_earth"})
    for sg in (-1, 1):
        K = a51.Skin(G[sg]["hull"], flip=True)
        if K.nor(5, 30).z < 0:
            K = a51.Skin(G[sg]["hull"])
        n = len(G[sg]["fis"]) - 1
        last = len(G[sg]["hull"]) - 1
        cw = lambda i: (K.at(i, 31.5) - K.at(i, 30.5)).length                  # width of a column in that row
        # joints: a dark groove with light in it, dead in places
        for j in RAYS:
            i0, i1 = (6 if j % 16 == 3 else 10), last - 0.35
            K.patch(v, "hull_inner", i0, i1, lambda i, j=j: j - 0.24 / cw(i), lambda i, j=j: j + 0.24 / cw(i), 0.008)
            cut = [float(i0) + 0.15] + sorted(rng.uniform(i0 + 1, i1 - 1) for _ in range(2)) + [i1 - 0.15]
            for a, b in zip(cut, cut[1:]):
                m = rng.choice(("alien_glow", "alien_glow", "alien_glow", "alien_dim", None)) if sg > 0 else rng.choice(("alien_glow", "alien_dim", "alien_dim", None))
                if m:
                    K.patch(v, m, a, b - 0.12, lambda i, j=j: j - 0.075 / cw(i), lambda i, j=j: j + 0.075 / cw(i), 0.014)
        for i, w in ((3.0, 0.4), (10.0, 0.5), (14.6, 0.5), (last - 0.45, 0.5)):
            h = (K.at(min(last, i + 0.5), 31) - K.at(i - 0.5, 31)).length
            K.patch(v, "hull_inner", i - w * 0.5 / h, i + w * 0.5 / h, 0.4 / cw(i), n - 0.4 / cw(i), 0.010)
            for a, b in zip((0,) + RAYS, RAYS + (n,)):
                m = rng.choice(("alien_glow", "alien_glow", "alien_dim", None)) if sg > 0 else rng.choice(("alien_glow", "alien_dim", None, None))
                if m:
                    K.patch(v, m, i - 0.085 / h, i + 0.085 / h, max(a + 0.35 / cw(i), 0.5 / cw(i)), min(b - 0.35 / cw(i), n - 0.5 / cw(i)), 0.016)
        # portholes round the dome
        for j in range(3, n, 4):
            K.patch(v, "hull_inner", 6.55, 7.45, j - 0.42 / cw(7), j + 0.42 / cw(7), 0.008)
            K.patch(v, "alien_glow" if rng.random() < (0.75 if sg > 0 else 0.3) else "alien_dim", 6.68, 7.32, j - 0.28 / cw(7), j + 0.28 / cw(7), 0.014)
        # tape along the edge of the gap: somebody has measured it and thought better of it
        Y = linspace(-26.4, 26.4, 45)
        x = sg * 0.42
        strip(v, [(x + sg * OFF, y, top_at(x, y)[0]) for y in Y], [(-ST, 0, 1)] * 45, 0.7, "hazard", lift=0.022)
        if sg < 0:
            K.mark(v, "weather_balloon", 13.05, 15.75, 22.5, 39.5, "-i", 0.022)
        else:
            K.patch(v, "hazard", last - 0.42, last - 0.02, 17, 45, 0.020)
            for j in (13, 24, 38, 49):
                K.mark(v, "no_step", 15.45, 15.9, j - 1.25 / cw(15.6), j + 1.25 / cw(15.6), "-i", 0.018)
            E = a51.Skin(G[sg]["rim"])
            if E.nor(3, 31).x < 0:
                E = a51.Skin(G[sg]["rim"], flip=True)
            for j in range(9, 55, 3):                                          # lights round the edge
                E.patch(v, "alien_glow" if j % 2 else "alien_dim", 2.6, 4.4, j - 0.55 / 1.5, j + 0.55 / 1.5, 0.016)
        inside(s, G[sg], sg, rng)
    for y in (-10.5, 13.0):
        s.lamp((0.0, y, 3.4), (0, 0, -1), "green")


def inside(s, G, sg, rng):
    """What one sees of the ship from the trench: decks, ribs, cables, light that should be out by now. All of it lies behind the
    upright plane the cars can touch."""
    v = s.v
    W = sorted(((p.y, p.z) for p in G["wall"]), key=lambda q: q[0])
    xw = sum(p.x for p in G["wall"]) / len(G["wall"])
    zt = lambda y: a51.height_at([(y_, z_) for y_, z_ in W], y)
    zb = lambda y: bot_at(0.0, y)[0]
    at = lambda y, z, d=0.0: Vector((xw + sg * d, y, z + sg * d * TT))         # d metres into the hull
    out = (-sg, 0, 0)
    ye = 27.2
    ys = linspace(-ye, ye, 29)
    top, low = [(y, zt(y) - 0.36) for y in ys], [(y, zb(y) + 0.28) for y in ys]
    lens = low + list(reversed(top))
    poly = [q for q in W] + [(W[-1][0], DEEP), (W[0][0], DEEP)]
    wallface(v, poly, [lens], lambda u, z: at(u, z), "burnt_earth", 2.6, out)
    # the skin in section, with a line of light in it
    for a, b in zip(ys, ys[1:]):
        for z0, z1, m, e in ((zt, lambda y: zt(y) - 0.38, "hull_alien", 0.012), (lambda y: zt(y) - 0.15, lambda y: zt(y) - 0.23, "alien_glow", 0.02),
                             (lambda y: zb(y) + 0.30, lambda y: zb(y) - 0.06, "hull_alien", 0.012), (lambda y: zb(y) + 0.16, lambda y: zb(y) + 0.10, "alien_dim", 0.02)):
            v.face([at(a, z0(a), -e), at(b, z0(b), -e), at(b, z1(b), -e), at(a, z1(a), -e)], m, out=out)
    D = 3.4
    wallface(v, lens, [], lambda u, z: at(u, z, D), "hull_inner", 3.2, out)
    for y in (-ye, ye):
        v.face([at(y, zb(y) + 0.2, 0), at(y, zt(y), 0), at(y, zt(y), D), at(y, zb(y) + 0.2, D)], "hull_inner")
    hw = lambda z: max([abs(y) for y in linspace(0, ye, 60) if zb(y) + 0.3 < z < zt(y) - 0.4] or [0.0])
    for k, z in enumerate(DECKS):
        w = hw(z)
        if k == 0:
            w = min(w, 26.5)
        for a, b in zip(linspace(-w, w, 9), linspace(-w, w, 9)[1:]):
            v.face([at(a, z, 0.05), at(b, z, 0.05), at(b, z, D), at(a, z, D)], "hull_inner", out=(0, 0, 1))
            v.face([at(a, z - 0.24, 0.05), at(b, z - 0.24, 0.05), at(b, z - 0.24, D), at(a, z - 0.24, D)], "hull_inner", out=(0, 0, -1))
            v.face([at(a, z, 0.04), at(b, z, 0.04), at(b, z - 0.24, 0.04), at(a, z - 0.24, 0.04)], "hull_alien", out=out, wear=0.3)
        for i in range(5):
            y = rng.uniform(-w + 1, w - 4)
            v.face([at(y, z - 0.10, 0.03), at(y + 2.6, z - 0.10, 0.03), at(y + 2.6, z - 0.15, 0.03), at(y, z - 0.15, 0.03)], "alien_dim", out=out)
    for y in RIBS:
        z0, z1 = zb(y) + 0.1, zt(y) - 0.2
        a51.sheet2(v, [at(y, z0, 0.05), at(y, z1, 0.05), at(y, z1, D), at(y, z0, D)], "hull_inner", (0, 1, 0))
        for d in (-0.17, 0.17):
            v.face([at(y + d, z0, 0.03), at(y + d, z1, 0.03), at(y + d, z1, 0.45), at(y + d, z0, 0.45)], "hull_alien", out=(0, d, 0))
        v.face([at(y - 0.17, z0, 0.03), at(y + 0.17, z0, 0.03), at(y + 0.17, z1, 0.03), at(y - 0.17, z1, 0.03)], "hull_alien", out=out, wear=0.4)
    # cells: (from rib, to rib, deck) and what is in them
    work = (7, 8, 0) if sg > 0 else (3, 4, 0)
    for k in range(-1, 3):
        for r in range(len(RIBS) - 1):
            y0, y1 = RIBS[r], RIBS[r + 1]
            ym = (y0 + y1) / 2
            f = DECKS[k] if k >= 0 else zb(ym) + 0.3
            c = min(DECKS[k + 1] - 0.24 if k + 1 < 3 else 99.0, zt(ym) - 0.4)
            if c - f < 1.3 or f < zb(y0) or f < zb(y1) or (r == 5):
                continue
            if (r, r + 1, k) == work:
                continue
            what = rng.choice(("slits", "slits", "panel", "pods", "pipes", "dark")) if k >= 0 else rng.choice(("slits", "pipes", "dark"))
            hh = c - f
            if what == "slits":
                m = rng.choice(("alien_glow", "alien_glow", "alien_dim"))
                for i in range(int((y1 - y0 - 0.8) / 0.55)):
                    y = y0 + 0.55 + 0.55 * i
                    if rng.random() < 0.8:
                        v.face([at(y - 0.05, f + 0.3, D - 0.04), at(y + 0.05, f + 0.3, D - 0.04), at(y + 0.05, f + hh * 0.86, D - 0.04), at(y - 0.05, f + hh * 0.86, D - 0.04)], m, out=out)
            elif what == "panel":
                a, b = ym - 1.1, ym + 1.1
                w = rng.choice(("alien_dim", "alien_dim", "alien_glow"))       # they write in little blocks
                for i in range(3):
                    y, z = a, f + hh * 0.85 - 0.36 * i
                    while z > f + 1.0 and y < b - 0.12:
                        q = min(b - y, rng.choice((0.12, 0.2, 0.34, 0.5)))
                        if rng.random() < 0.8:
                            g = rng.choice((0.0, 0.0, 0.13))
                            v.face([at(y, z - 0.26 + g, D - 0.03), at(y + q, z - 0.26 + g, D - 0.03), at(y + q, z, D - 0.03), at(y, z, D - 0.03)], w, out=out)
                        y += q + 0.09
                p = at(ym, f, D - 1.1)
                v.box(0.7, 2.6, 0.75, (p.x, p.y, p.z + 0.37), "hull_alien", c=0.12)
                for i in range(5):
                    q = at(ym - 0.9 + 0.45 * i, f, D - 1.47)
                    v.box(0.02, 0.16, 0.16, (q.x, q.y, q.z + 0.45), "alien_glow" if rng.random() < 0.6 else "beacon_red")
            elif what == "pods":
                m = max(1, int((y1 - y0 - 0.6) / 1.35))
                for i in range(m):
                    p = at(ym + (i - (m - 1) / 2) * 1.35, f, 1.9)
                    h = min(2.1, hh * 0.85)
                    with v.at(*p):
                        v.lathe([(0.5, 0.0), (0.5, 0.16)], 9, "hull_alien")
                        v.lathe([(0.34, 0.16), (0.42, h * 0.35), (0.40, h * 0.7), (0.24, h * 0.93), (0.004, h)], 9, "alien_dim" if rng.random() < 0.75 else "hull_inner")
                        v.lathe([(0.45, h * 0.44), (0.47, h * 0.5), (0.45, h * 0.56)], 9, "hull_alien")
            elif what == "pipes":
                for i in range(int((y1 - y0 - 0.5) / 0.7)):
                    p, q = at(y0 + 0.5 + 0.7 * i, f, 2.5 - 0.5 * (i % 2)), at(y0 + 0.5 + 0.7 * i, c, 2.5 - 0.5 * (i % 2))
                    v.tube([p, q], 0.13 + 0.05 * (i % 3), 6, "hull_alien" if i % 3 else "metal_grey", caps=False)
    # the shaft in the middle: the core sat here
    p = at(0.0, zb(0) + 0.3, 1.7)
    ht = zt(0) - zb(0) - 0.7
    with v.at(*p):
        for i in range(6):
            z0, z1 = ht * i / 6, ht * (i + 1) / 6
            v.lathe([(1.0, z0 + 0.04), (1.35, z0 + 0.12), (1.35, z0 + 0.5), (1.0, z0 + 0.58), (1.0, z0 + 0.04)], 12, "hull_alien")
            v.lathe([(0.72, z0 + 0.5), (0.72, z1 + 0.1)], 10, "alien_glow" if (i in (1, 2, 4) if sg > 0 else i == 1) else "alien_dim")
        for a in (45, 135, 225, 315):                                          # what holds the rings
            q = Vector((1.17 * math.cos(rad(a)), 1.17 * math.sin(rad(a)), 0))
            v.bar(q, q + Vector((0, 0, ht + 0.3)), 0.12, 0.12, "hull_inner", caps=False)
    # torn plates, cables that hang out
    for i in range(34):
        y = -26 + 52 * i / 33 + rng.uniform(-0.4, 0.4)
        w, h = rng.uniform(0.35, 0.9), rng.uniform(0.3, 1.25)
        z = zt(clamp(y, -26.5, 26.5)) - 0.34
        v.face([at(y - w / 2, z, 0.01), at(y + w / 2, z, 0.01), at(y + rng.uniform(-0.3, 0.3), z - h, 0.12)], "hull_alien", out=out, wear=0.8)
    for i in range(11):
        a = rng.uniform(-23, 19)
        b = a + rng.uniform(1.5, 4.5)
        pa, pb = at(a, zt(a) - 0.4, 0.14), at(b, zt(b) - 0.4 if rng.random() < 0.6 else DECKS[1] - 0.3, 0.14)
        v.cable(pa, pb, rng.uniform(0.6, 2.4), 0.05, 7, 3, "rubber" if i % 3 else "alien_dim")
    r0, r1 = RIBS[work[0]], RIBS[work[1]]
    ym = (r0 + r1) / 2
    z = DECKS[0]
    p = lambda y, d, h=0.0: at(y, z, d) + Vector((0, 0, h))
    turn = -90.0 if sg > 0 else 90.0                                            # looks into the hull
    if sg > 0:                                                                 # two of them cut it into handy pieces
        a51.figure(v, p(ym - 0.9, 1.7), turn, "mil_green", "iron_dark", "work")
        q = p(ym - 0.9, 2.5, 1.22)
        v.ball(0.10, q, 6, 4, "lamp_flood")
        for i in range(9):
            b = rng.uniform(0, math.tau)
            e = q + Vector((-0.35 * abs(math.cos(b)), 0.55 * math.sin(b), rng.uniform(-0.6, 0.35)))
            a51.flat(v, q, e, 0.022, "lamp_sodium", n=out)
        a51.figure(v, p(ym + 1.2, 1.0), 40.0, "plastic_orange", "fabric", "stand", hat="paint_yellow")
        for d in (0.0, 0.34):
            v.cyl(0.14, 1.25, p(r0 + 0.65 + d, 2.4), 8, "paint_red" if d else "metal_blue")
        k = p(r1 - 0.7, 0.75)                                                  # work lamp on a tripod
        for a in (0, 120, 240):
            v.rod(k + Vector((0.4 * math.cos(rad(a)), 0.4 * math.sin(rad(a)), 0)), k + Vector((0, 0, 1.55)), 0.025, 4, "metal_grey", caps=False)
        a51.flood_head(v, k + Vector((0, 0, 1.75)), (sg * 0.7, -0.8, -0.15), 0.6, 0.4, "lamp_warm")
        s.lamp(at(ym, z + 1.9, -1.2), out, "warm")
    else:                                                                      # and here it is just past four
        c = p(ym, 1.5)
        v.cyl(0.55, 0.05, c + Vector((0, 0, 0.70)), 10, "planks_raw")
        v.rod(c, c + Vector((0, 0, 0.7)), 0.05, 5, "metal_grey", caps=False)
        for d in (-0.25, 0.2):
            v.cyl(0.05, 0.09, c + Vector((0.1, d, 0.75)), 6, "paint_white")
        with v.at(c.x - 0.1, c.y + 0.02, c.z + 0.75):
            v.lathe([(0.09, 0.0), (0.12, 0.07), (0.07, 0.17), (0.02, 0.2)], 8, "plastic_blue")
        for d, who in ((-1.05, 0), (1.05, 1)):
            q = c + Vector((0, d, 0))
            v.box(0.42, 0.42, 0.44, q + Vector((0, 0, 0.22)), "planks_raw")
            if who:
                a51.figure(v, q, 180.0, "plastic_orange", "fabric", "sit", hat="paint_white")
            else:
                a51.grey(v, q, 0.0, 1.45)
        v.rod(c + Vector((0, 0, 2.62)), c + Vector((0, 0, 1.95)), 0.012, 4, "rubber", caps=False)
        v.cyl(0.05, 0.16, c + Vector((0, 0, 1.8)), 6, "lamp_warm")
        s.lamp(at(ym, z + 1.8, -1.0), out, "warm")
    # their way up
    parts.ladder(v, at(ym + 0.4, -4.4, -0.05), at(ym + 0.4, z + 0.9, -0.05), 0.5, out, pitch=0.42, r=0.02, mat="metal_yellow_rust", every=9.0)


# ------------------------------------------------------------------------------------------------- pieces of the hull

PLATES = {"hull_plate_a": (14.0, 9.0, 3.2, 3), "hull_plate_b": (11.0, 8.0, 2.4, 4), "hull_plate_c": (8.0, 6.0, 1.6, 5)}      # length, width, height, seed


def plate_line(L, H):
    R = (L * L + H * H) / (2 * H)
    return a51.curve([("a", R, math.degrees(math.asin(L / R)))], u=-L / 2, step=1.0), R


def plate_body(g, L, W, H, seed, mat="metal_grey", side="metal_grey"):
    line, R = plate_line(L, H)
    xs = linspace(-W / 2, W / 2, 9)
    P = [[Vector((x, u, z + a51.dip(u + L / 2))) for x in xs] for u, z, a, s in line]
    a = line[-1][2]
    t, n = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
    for o, h in a51.nose(0.2, 4)[1:]:
        P.append([p + t * o + n * h for p in P[len(line) - 1]])
    body(g, P, [[Vector((p.x, p.y, -0.5)) for p in r] for r in P], mat=mat, side=side, bottom=g.iscol, seed=seed)
    return line, R, math.degrees(a)


def hull_plate(i):
    L, W, H, seed = PLATES[i]
    s = a51.Thing(i, seed=610 + seed, reach=2.5, rise=0.5, rays=28, grime=0.4)
    line, R, a = plate_body(s.c, L, W, H, seed)
    print("RIDE %s R %.1f, lip %.1f deg, %.2f high" % (i, R, a, H))
    if a51.GREY:
        plate_body(s.v, L, W, H, seed)
        return s
    v = s.v
    rng = kit.random.Random(seed)
    line, R, a = plate_body(v, L, W, H, seed, "hull_alien", "hull_inner")
    xs = linspace(-W / 2, W / 2, 9)
    K = a51.Skin([[Vector((x, u, z + a51.dip(u + L / 2))) for x in xs] for u, z, _, _ in line], flip=True)
    n = len(line) - 1
    for j in ((2, 6) if W > 7 else (4,)):
        K.patch(v, "hull_inner", 1.2, n - 0.5, j - 0.24, j + 0.24, 0.008)
        K.patch(v, "alien_glow", 1.6, n * 0.62, j - 0.07, j + 0.07, 0.014)
        K.patch(v, "alien_dim", n * 0.66, n - 0.7, j - 0.07, j + 0.07, 0.014)
    for i in ((n * 0.5,) if L < 10 else (n * 0.33, n * 0.7)):
        h = (K.at(min(n, i + 0.5), 4) - K.at(i - 0.5, 4)).length
        K.patch(v, "hull_inner", i - 0.24 / h, i + 0.24 / h, 0.3, 7.7, 0.010)
        K.patch(v, "alien_dim" if i > n * 0.5 else "alien_glow", i - 0.07 / h, i + 0.07 / h, 0.5, 7.5, 0.016)
    h = (K.at(n, 4) - K.at(n - 1, 4)).length
    K.patch(v, "edge_yellow", n - 0.42 / h, n - 0.12 / h, 0, 8, 0.016)
    K.mark(v, "no_step", n - 1.75 / h, n - 0.95 / h, 4 - 1.9 / W * 8, 4 + 1.9 / W * 8, "+i", 0.018)
    # broken edges: bright where the skin is cut, ribs under it
    for sg in (-1, 1):
        x = sg * (W / 2 + 0.008)
        P = [(x, u, z + a51.dip(u + L / 2)) for u, z, _, _ in line if z > 0.12]
        for p, q in zip(P, P[1:]):
            v.face([(p[0], p[1], p[2] - 0.03), (q[0], q[1], q[2] - 0.03), (q[0], q[1], q[2] - 0.15), (p[0], p[1], p[2] - 0.15)], "alien_dim", out=(sg, 0, 0))
        for k in range(int(L / 1.6)):
            u = L / 2 - 0.5 - 1.6 * k
            z = a51.height_at([(e[0], e[1]) for e in line], u) - 0.2
            if z > 0.3:
                v.box(0.10, 0.26, z + 0.3, (x, u, (z - 0.3) / 2), "hull_alien")
    e = 0.2 * (math.cos(rad(a)) + math.sin(rad(a)))                            # the high end is an upright wall behind the rounded lip
    y, z = L / 2 + e, H + 0.2 * (math.sin(rad(a)) - math.cos(rad(a)))
    for x in linspace(-W / 2 + 0.3, W / 2 - 0.3, int(W / 1.1)):
        v.box(0.26, 0.14, z + 0.2, (x, y, (z - 0.24) / 2), "hull_alien")
    for z0, z1, m in ((z - 0.22, z - 0.34, "alien_glow"), (z * 0.45, z * 0.45 - 0.07, "alien_dim")):
        v.face([(-W / 2, y + 0.075, z0), (W / 2, y + 0.075, z0), (W / 2, y + 0.075, z1), (-W / 2, y + 0.075, z1)], m, out=(0, 1, 0))
    return s


def core():
    s = a51.Thing("saucer_core", seed=620, reach=2.5, rise=0.5, rays=28, grime=0.3)
    for g in ((s.v, s.c) if a51.GREY else (s.c,)):
        g.lathe([(3.0, -0.3), (3.0, 0.25), (2.75, 0.5), (2.3, 0.75), (2.0, 1.4), (2.25, 2.4), (2.4, 3.4), (2.2, 4.6), (1.5, 5.6), (0.6, 6.0)], 24, "metal_grey", caps=(True, True))
    if a51.GREY:
        return s
    v = s.v
    # an egg of light in a cage of eight ribs
    prof = [(0.5, 0.9), (1.25, 1.3), (1.72, 2.2), (1.86, 3.2), (1.72, 4.2), (1.2, 5.1), (0.5, 5.55), (0.02, 5.65)]
    v.lathe(prof, 16, mats=["alien_glow", "alien_glow", "alien_core", "alien_core", "alien_glow", "alien_glow", "alien_glow"])
    for z, r in ((2.05, 1.84), (3.2, 2.04), (4.3, 1.84)):
        v.lathe([(r - 0.12, z - 0.13), (r + 0.12, z - 0.10), (r + 0.12, z + 0.10), (r - 0.12, z + 0.13)], 20, "hull_alien")
    for a in range(0, 360, 45):
        c, q = math.cos(rad(a)), math.sin(rad(a))
        L = [(2.2, 0.35), (1.98, 1.35), (2.18, 2.4), (2.3, 3.4), (2.12, 4.55), (1.5, 5.45), (0.55, 5.86)]
        v.tube([(r * c, r * q, z) for r, z in L], 0.17, 6, "hull_alien", up=(-q, c, 0), radii=[0.24, 0.17, 0.15, 0.15, 0.15, 0.17, 0.2])
    v.lathe([(0.7, 5.72), (0.62, 5.95), (0.3, 6.02), (0.02, 6.02)], 12, "hull_alien")
    v.lathe([(2.72, 0.48), (2.32, 0.72), (2.1, 0.80), (1.2, 0.84), (0.45, 0.98)], 24, "hull_inner")
    # clamped into a steel dish by people who had no manual
    v.lathe([(2.98, -0.3), (2.98, 0.24)], 24, "hazard")
    v.lathe([(2.98, 0.24), (2.74, 0.49), (2.62, 0.49)], 24, "metal_grey")
    for a in range(22, 382, 45):
        c, q = math.cos(rad(a)), math.sin(rad(a))
        v.bar((2.9 * c, 2.9 * q, 0.25), (2.05 * c, 2.05 * q, 1.5), 0.22, 0.12, "metal_yellow_rust", up=(c, q, 0))
        v.box(0.3, 0.3, 0.24, (2.62 * c, 2.62 * q, 0.55), "metal_dark_rust")
    for a in (70, 200, 330):
        c, q = math.cos(rad(a)), math.sin(rad(a))
        v.tube([(2.0 * c, 2.0 * q, 1.0), (2.7 * c, 2.7 * q, 0.85), (2.96 * c, 2.96 * q, 0.3), (2.98 * c, 2.98 * q, -0.2)], 0.09, 5, "rubber")
    with v.facing((0, 2.86, 0.0), (0, 1)):
        v.box(1.3, 0.24, 0.9, (0, -0.02, 0.62), "metal_grey", c=0.03)
    a51.wall_mark(v, "l_press", 1.14, (0, 2.965, 0.72), (0, 1), y=0.02)
    s.lamp((0, 3.4, 3.4), (0, 0, -1), "green")
    return s


def BUILD(i):
    if i == "saucer_wreck":
        return wreck()
    if i == "saucer_core":
        return core()
    return hull_plate(i)
