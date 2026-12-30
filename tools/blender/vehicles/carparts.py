"""Parts every RC car shares: shell operations, wheels, running gear, lamps, hardware."""
import math
import random

import numpy as np

import kit as k
from kit import (Geo, Ref, Surf, decimate, moulding, T, R, S, TAU, PI, aim, ball, ballend, bevel, bodyclip, bodypost, bolt, box, cable, capscrew, catmull,
                 ccw, circle, coilover, cyl, fillet, grid, hexbolt, inner_skin, inset2, join, lathe, lerp, loft, pchip,
                 place, plate, rivet, rod, rrect, sd_box, sd_circle, sd_poly, smoothstep, subd, sweep, text, thicken,
                 torus, tube, tubering, turnbuckle, unit, weld_bead)


# --------------------------------------------------------------------------
# shells
# --------------------------------------------------------------------------
def flare_fn(arches):
    """Swell the flank around each wheel arch. arches: (y, z, radius, height, width)."""
    def fn(v):
        v = np.asarray(v, float).copy()
        s = np.sign(v[:, 0]) * smoothstep(0.45, 0.62, np.abs(v[:, 0]))
        for y, z, r, h, w in arches:
            zz = np.maximum(v[:, 2] - z, 0)
            d = np.hypot(v[:, 1] - y, zz)
            q = np.where(d < r, 1.0, np.exp(-((d - r) / w) ** 2))
            v[:, 0] += s * h * q * smoothstep(z + r + w * 2.4, z + r + w * 0.6, v[:, 2])
        return v

    return fn


def shell(cage, creases, level=1, fine=3, warp=None):
    """Half game mesh and full reference from one control cage."""
    game = subd(cage, level, creases, mirror=True)
    ref = subd(cage, fine, creases, mirror=True)
    if warp is not None:
        game, ref = game.warp(warp), ref.warp(warp)
    game.v[np.abs(game.v[:, 0]) < 1e-4, 0] = 0.0
    half = game.filter(lambda c, n: c[0] > 0)
    return Surf(half, Ref(ref))


def arch_sd(y, z, r, r2=None):
    """U-shaped opening: round on top, straight down below the axle."""
    def fn(p):
        dz = np.maximum(p[:, 2] - z, 0)
        return np.hypot(p[:, 1] - y, dz) - r

    return fn


def cut_arch(s, y, z, r, zmax, xmin=0.5, lip=0.034, loops=(0.06,), mat="paint"):
    where = lambda c, n: c[0] > xmin and c[2] < zmax and abs(c[1] - y) < r + 0.5
    for q in loops:
        s.cut(arch_sd(y, z, r + q), where)
    ins, outs, curve = s.cut(arch_sd(y, z, r), where)
    ch = [c for _, c in s.chains(curve, ins)]
    s.remove(ins)
    for c in ch:
        s.lip(c, [(0.0055, 0.0018), (0.0105, 0.0085), (0.0115, lip)], mat)
    return ch


def on_shell(ref, y, z, sx=1, off=0.0):
    p, n = ref.side(y, z, sx)
    return p + n * off, n


def seat_house(body, house, inset=0.035):
    """Trim the cabin where it meets the body and open the body beneath it. Returns the belt curve."""
    def above(p):
        out = np.empty(len(p))
        for i, q in enumerate(p):
            h = body.ref.top(q[0], q[1])
            out[i] = q[2] - h[0][2] if h is not None else q[2] - 0.8
        return out

    ins, outs, curve = house.cut(above, lambda c, n: True, snap=0.3)
    ch = [c for _, c in house.chains(curve, ins)]
    house.remove(ins)
    ch.sort(key=lambda c: -len(c.p))
    c = ch[0]
    p = c.p if c.p[0][1] > c.p[-1][1] else c.p[::-1]
    poly = np.vstack([p[:, :2], (p[::-1, :2] * (-1, 1))])
    keep = [0]
    for i in range(1, len(poly)):
        if np.linalg.norm(poly[i] - poly[keep[-1]]) > 1e-4:
            keep.append(i)
    poly = ccw(poly[keep])
    hole = inset2(poly, inset)
    zlim = float(p[:, 2].min()) - 0.12
    ins, outs, _ = body.cut(lambda q: sd_poly(q[:, :2], hole), lambda c, n: c[2] > zlim and n[2] > 0.2)
    body.remove(ins)
    return c


def window(s, fn, where, depth=0.014, reveal=0.03, trim="trim", mat="glass", loops=()):
    """Cut a pane out of a shell. Returns (glass, edge curves)."""
    ins, outs, curve = s.cut(fn, where)
    ch = [c for _, c in s.chains(curve, ins)]
    gl = s.lift(ins, -depth, mat)
    s.remove(ins)
    for c in ch:
        s.lip(c, [(0.003, 0.001), (0.005, 0.005), (0.005, reveal)], trim, wear=0.3)
    return gl, ch


def recess(s, fn, where, depth, wall="paint", floor="trim", r=0.008, wear=1.0, along=None):
    """Push an area of the shell back, along its normals or a fixed outward direction. Returns (floor sheet, edge curves)."""
    ins, _, cv = s.cut(fn, where)
    ch = [c for _, c in s.chains(cv, ins)]
    fl = None
    if floor:
        fl = s.lift(ins, -depth, floor, along)
        bk = s.lift(ins, -depth - 0.012, "plastic", along)
        bk.f, bk.n = [q[::-1] for q in bk.f], [None] * len(bk.f)
        fl = join(fl, decimate(bk, angle=14))
    s.remove(ins)
    for c in ch:
        q = c
        if along is not None:
            d = np.asarray(along, float)
            q = k.Chain(c.p, np.tile(d, (len(c.p), 1)), unit(c.i - (c.i @ d)[:, None] * d), c.closed)
        s.lip(q, [(r * 0.4, r * 0.15), (r, r * 0.9), (r * 1.3, depth + 0.003)], wall, wear=wear, back="plastic" if depth > 0.05 else None)
    return fl, ch


HALF_ROUND = [(1.0, -0.3), (0.86, 0.62), (0.0, 1.0), (-0.86, 0.62), (-1.0, -0.3)]


def bead(w, h, prof=HALF_ROUND):
    return [(a * w / 2, b * h) for a, b in prof]


def flat_strip(w, h, b=0.25):
    """Moulding with chamfered edges, sits on the surface."""
    return [(-w / 2, -h * 0.4), (w / 2, -h * 0.4), (w / 2, h * (1 - b)), (w / 2 - h * b, h), (-w / 2 + h * b, h),
            (-w / 2, h * (1 - b))]


# --------------------------------------------------------------------------
# wheels (modelled about +Z, outer face up, then laid on their axle)
# --------------------------------------------------------------------------
class Carcass:
    """Tyre cross section; t is the distance along it from the crown centre line, + outwards."""

    def __init__(self, r, w, rim, lug, square=0.75, bulge=0.02, crown=0.012):
        hw = w / 2
        rc = r - lug
        self.rc, self.hw, self.rim, self.r = rc, hw, rim, r
        side = (rc + rim) / 2
        half = [(0, rc), (hw * 0.4, rc - crown * 0.25), (hw * square, rc - crown),
                (hw * (square * 0.35 + 0.65), rc - crown - (hw * (1 - square)) * 0.42),
                (hw + bulge * 0.7, lerp(rc, side, 0.55)), (hw + bulge, side), (hw + bulge * 0.4, lerp(side, rim, 0.6)),
                (hw * 0.93, rim + 0.012), (hw * 0.86, rim)]
        self.half = np.array(half, float)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.half, axis=0), axis=1))]
        self.fz, self.fr = pchip(list(zip(d, self.half[:, 0]))), pchip(list(zip(d, self.half[:, 1])))
        self.len = d[-1]
        self.d = d

    def at(self, u, t, h=0.0):
        """Point at arc length u around, t across, height h above the carcass."""
        a = abs(t)
        e = 1e-3
        z, r = self.fz(a), self.fr(a)
        lo, hi = max(a - e, 0), min(a + e, self.len)
        tz, tr = self.fz(hi) - self.fz(lo), self.fr(hi) - self.fr(lo)
        ln = math.hypot(tz, tr)
        nz, nr = -tr / ln, tz / ln
        if a < 1e-6:
            nz, nr = 0.0, 1.0
        s = 1 if t >= 0 else -1
        ang = u / self.rc
        rr = r + nr * h
        return (rr * math.cos(ang), rr * math.sin(ang), s * (z + nz * h))

    def skin(self, n=40, cuts=None):
        ts = np.delete(self.d, 1) if cuts is None else np.asarray(cuts, float)
        p = [(self.fr(t), -self.fz(t)) for t in ts[::-1]] + [(self.fr(t), self.fz(t)) for t in ts[1:]]
        # counter-clockwise in (r, z): the profile already climbs on the outside
        return lathe(p, n, "rubber", caps=(False, False), ang=60, wear=0.0)


def lug(c, A, B, h, b=0.007, taper=0.006, mat="rubber", wear=0.35):
    """Tread block between two polylines A and B given as (u, t) pairs."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    n = len(A)
    out = np.vstack([A, B[::-1]])
    sg = 1.0
    if k.area2(out) < 0:
        sg = -1.0
    e = unit(np.roll(out, -1, 0) - out)
    n1 = np.stack([-e[:, 1], e[:, 0]], 1) * sg
    n0 = np.roll(n1, 1, 0)
    inw = (n0 + n1) / np.maximum(1 + (n0 * n1).sum(1), 0.4)[:, None]
    loops = [(out - inw * taper, -0.004), (out, h - b), (out + inw * b * 0.9, h)]
    v = [c.at(p[0], p[1], q) for lp, q in loops for p in lp]
    m = 2 * n
    f = []
    for r in range(2):
        for j in range(m):
            j2 = (j + 1) % m
            f.append((r * m + j, r * m + j2, (r + 1) * m + j2, (r + 1) * m + j))
    o = 2 * m
    for i in range(n - 1):
        f.append((o + i, o + i + 1, o + m - 2 - i, o + m - 1 - i))
    g = Geo(v, f, mat, 50, wear)
    # c.at maps (u, t) to a surface whose outside is u x t
    if sg < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def tread_chevron(c, count, h, w=0.055, sweep_=0.11, inner=0.018, reach=0.92, stagger=0.5):
    """Directional V bars, the classic RC all-terrain pattern."""
    circ = TAU * c.rc
    pitch = circ / count
    edge = c.d[3] * reach + c.d[4] * (1 - reach) * 0
    edge = lerp(c.d[2], c.d[4], reach * 0.6)
    out = []
    for i in range(count):
        for s in (1, -1):
            u0 = (i + (stagger if s < 0 else 0)) * pitch
            ts = [inner, lerp(inner, edge, 0.4), lerp(inner, edge, 0.74), edge]
            us = [0, sweep_ * 0.62, sweep_ * 0.96, sweep_]
            ws = [w * 0.8, w, w * 1.05, w * 1.25]
            A = [(u0 + u, s * t) for u, t in zip(us, ts)]
            B = [(u0 + u + q, s * t) for u, t, q in zip(us, ts, ws)]
            out.append(lug(c, A, B, h))
    return join(out)


def tread_blocks(c, count, h, rows=2, gap=0.022, reach=0.7, skew=0.02, siped=False):
    """Staggered blocks with shoulder blocks that wrap over the edge."""
    circ = TAU * c.rc
    pitch = circ / count
    edge = lerp(c.d[2], c.d[4], reach)
    mid = c.d[2] * 0.62
    out = []
    for i in range(count):
        for s in (1, -1):
            u0 = (i + (0.5 if s < 0 else 0)) * pitch
            # shoulder
            ts = [mid + gap, c.d[2] * 1.02, edge]
            A = [(u0 + skew * q, s * t) for q, t in zip((0, 0.6, 1), ts)]
            B = [(u0 + skew * q + pitch - gap, s * t) for q, t in zip((0, 0.6, 1), ts)]
            out.append(lug(c, A, B, h))
            if rows == 2:
                u1 = u0 + pitch * 0.5
                ts = [gap * 0.45, mid * 0.55, mid]
                A = [(u1 + skew * q, s * t) for q, t in zip((-1.4, -0.4, 0.3), ts)]
                B = [(u1 + skew * q + pitch - gap, s * t) for q, t in zip((-1.4, -0.4, 0.3), ts)]
                out.append(lug(c, A, B, h))
    return join(out)


def tread_pins(c, count, rows, h, size=0.03):
    """Square studs in staggered rows."""
    pitch = TAU * c.rc / count
    edge = lerp(c.d[2], c.d[4], 0.45)
    out = []
    for i in range(count):
        for r in range(rows):
            t = lerp(-edge, edge, r / (rows - 1))
            u = (i + 0.5 * (r % 2)) * pitch
            q = size / 2
            out.append(lug(c, [(u - q, t - q), (u - q, t + q)], [(u + q, t - q), (u + q, t + q)], h, 0.005, 0.007))
    return join(out)


def tread_paddle(c, count, h):
    """Sand paddles: tall curved scoops right across the tyre."""
    pitch = TAU * c.rc / count
    edge = lerp(c.d[2], c.d[4], 0.35)
    out = []
    for i in range(count):
        ts = np.linspace(-edge, edge, 7)
        A = [(i * pitch - 0.075 * (1 - (t / edge) ** 2) , t) for t in ts]
        B = [(u + 0.026, t) for u, t in A]
        out.append(lug(c, A, B, h, 0.006, 0.012))
        for s in (-0.5, 0.0, 0.5):
            t = s * edge
            u = i * pitch - 0.075 * (1 - (t / edge) ** 2) + 0.024
            out.append(lug(c, [(u, t - 0.012), (u + 0.055, t - 0.008)], [(u, t + 0.012), (u + 0.055, t + 0.008)], h * 0.6,
                           0.004, 0.004))
    return join(out)


def side_blocks(c, count, h=0.012, t0=0.35, t1=0.75, frac=0.55, both=True):
    """Low blocks on the upper sidewall."""
    pitch = TAU * c.rc / count
    a, b = lerp(c.d[3], c.d[5], t0), lerp(c.d[3], c.d[5], t1)
    out = []
    for i in range(count):
        for s in ((1, -1) if both else (1,)):
            u = i * pitch
            out.append(lug(c, [(u, s * a), (u, s * b)], [(u + pitch * frac, s * a), (u + pitch * frac * 0.8, s * b)], h, 0.004,
                           0.003))
    return join(out)


def ring_text(s, c, t, size, depth=0.006, mat="accent", start=90.0, spread=None, mirror=False, res=1, bold=0.0, flat=False):
    """Raised sidewall lettering at position t across the carcass."""
    out = []
    p = np.array(c.at(0, t, 0))
    q = np.array(c.at(0, t + 0.004, 0)) - np.array(c.at(0, t - 0.004, 0))
    rr = math.hypot(p[0], p[1])
    slope = math.degrees(math.atan2(q[2], -q[0]))  # lean of the wall
    adv = size * 0.74 if spread is None else spread
    n = len(s)
    for i, ch in enumerate(s):
        if ch == " ":
            continue
        a = start - math.degrees(((i - (n - 1) / 2) * adv) / rr)
        g = k._cached(("rt", ch, size, depth, mat, res, bold), lambda: text(ch, size, depth, mat, res, bold))
        g = g.filter(lambda cc, nn: nn[2] > (0.5 if flat else -0.5))
        g = g.xf(R("z", a), T(rr, 0, p[2] - 0.002), R("y", -slope), R("z", -90))
        out.append(g)
    return join(out)


def barrel(rim, hw, dish, lip=0.02, n=30, mat="rim", back=True, ringed=False):
    """Rim shell: outer lip, drop to the dish and the inner barrel."""
    z1 = hw * 0.9
    prof = [(rim * 0.9, -hw * 0.86), (rim + 0.012, -hw * 0.9), (rim + 0.012, -hw * 0.82)]
    a = lathe(prof[::-1], n, mat, caps=(False, False))
    a.f = [q[::-1] for q in a.f]
    pr = [(rim + 0.014, z1 - lip * 0.9), (rim + 0.014, z1 - lip * 0.2), (rim + 0.007, z1), (rim - lip * 0.35, z1),
          (rim - lip * 0.62, z1 - lip * 0.35), (rim - lip * 0.8, z1 - lip * 1.6), (rim - lip * 1.1, dish), (rim * 0.86, dish - 0.05)]
    if ringed:
        pr = [(rim - lip * 0.62, z1), (rim - lip * 1.1, dish), (rim * 0.86, dish - 0.05)]
    outer = lathe(pr, n, mat, caps=(False, False), ang=40)
    inner = lathe([(rim * 0.9, -hw * 0.86), (rim * 0.86, -hw * 0.3), (rim * 0.86, dish - 0.05)], n, mat, caps=(False, False))
    inner.f = [q[::-1] for q in inner.f]
    g = [outer, a]
    if back:
        g.append(inner)
        d = lathe([(rim * 0.86, dish - 0.05), (0.0, dish - 0.05)], n // 2, "metal", caps=(False, False))
        e = d.copy()
        e.f = [q[::-1] for q in e.f]
        g += [d, e.move(z=-0.012)]
    return join(g)


def hexnut(r=0.045, h=0.04, mat="metal"):
    """Big RC wheel nut with the axle end showing."""
    return join(lathe([(r * 1.35, 0), (r * 1.3, h * 0.18), (r, h * 0.2)], 14, mat, caps=(False, False), ang=35),
                lathe([(r, h * 0.18), (r, h * 0.85), (r * 0.84, h), (r * 0.5, h)], 6, mat, caps=(False, False), ang=35),
                lathe([(r * 0.5, h), (r * 0.42, h * 0.8), (r * 0.42, h * 1.35), (r * 0.3, h * 1.5)], 8, "chrome",
                      caps=(False, True), ang=35))


def rim_mag(rim, hw, dish, spokes=5, mat="rim", lugs=5):
    """Five-spoke mag."""
    g = [barrel(rim, hw, dish, 0.022, mat="chrome"), ]
    r1 = rim - 0.02
    # face disc behind the spokes is dark
    secs = []
    for q, (r, w, z, t) in enumerate(((0.055, 0.036, 0.018, 0.05), (r1 * 0.45, 0.031, 0.030, 0.045), (r1 * 0.75, 0.030, 0.018, 0.04),
                                      (r1 * 1.0, 0.044, -0.006, 0.035))):
        z += dish
        p = [(-w, z - t), (-w, z - 0.012), (-w * 0.62, z), (0, z + 0.004), (w * 0.62, z), (w, z - 0.012), (w, z - t)]
        secs.append([(r, y, zz) for y, zz in p])
    sp = loft(secs, closed=False, mat=mat, ang=50)
    if sp.normals()[0][3][2] < 0:
        sp.f = [q[::-1] for q in sp.f]
    for i in range(spokes):
        g.append(sp.rot("z", 360 / spokes * i + 90))
    g.append(lathe([(0.088, dish - 0.05), (0.088, dish + 0.012), (0.078, dish + 0.024), (0.05, dish + 0.03),
                    (0.0, dish + 0.03)], 20, mat, caps=(False, False), ang=40))
    for i in range(lugs):
        a = TAU * (i + 0.5) / lugs + PI / 2
        g.append(hexbolt(0.011, 0.014, "chrome", False).move(0.063 * math.cos(a), 0.063 * math.sin(a), dish + 0.024))
    g.append(hexnut(0.03, 0.032).move(z=dish + 0.028))
    return join(g)


def rim_beadlock(rim, hw, dish, windows=6, bolts=12, mat="rim", ring="metal", hub="metal", n=28):
    """Dished truck rim with a bolted bead ring."""
    z1 = hw * 0.9
    g = [barrel(rim, hw, dish, 0.024, n, mat, ringed=True)]
    ro, ri = rim + 0.016, rim - 0.034
    g.append(lathe([(ro, z1 - 0.006), (ro, z1 + 0.009), (ro - 0.005, z1 + 0.014), (ri + 0.005, z1 + 0.014), (ri, z1 - 0.012)], max(n, 32), ring,
                   caps=(False, False), ang=40))
    for i in range(bolts):
        a = TAU * i / bolts
        g.append(bolt(0.011, 0.010, "metal").move((ro + ri) / 2 * math.cos(a), (ro + ri) / 2 * math.sin(a), z1 + 0.013))
    # disc with windows
    r1 = rim - 0.026
    holes = []
    for i in range(windows):
        a0 = TAU * i / windows
        da = TAU / windows * 0.30
        p = [(r1 * 0.52 * math.cos(a0 + q), r1 * 0.52 * math.sin(a0 + q)) for q in (-da * 0.8, da * 0.8)]
        p += [(r1 * 0.88 * math.cos(a0 + q), r1 * 0.88 * math.sin(a0 + q)) for q in (da, 0, -da)]
        holes.append(fillet(p, 0.014, 1, closed=True))
    disc = plate(circle(r1, n), 0.03, 0, holes, mat=mat)
    disc = disc.filter(lambda c, nn: nn[2] > -0.5 and math.hypot(c[0], c[1]) < r1 * 0.985)
    disc.v[:, 2] += dish - 0.03
    # dish the disc slightly
    rr = np.hypot(disc.v[:, 0], disc.v[:, 1])
    disc.v[:, 2] += 0.035 * (1 - (rr / r1) ** 2)
    g.append(disc)
    zc = dish + 0.03
    g.append(lathe([(r1 * 0.40, zc - 0.03), (r1 * 0.38, zc + 0.016), (r1 * 0.33, zc + 0.024), (0, zc + 0.024)], 18, mat,
                   caps=(False, False), ang=40))
    for i in range(6):
        a = TAU * (i + 0.5) / 6
        g.append(bolt(0.012, 0.012, "metal").move(r1 * 0.29 * math.cos(a), r1 * 0.29 * math.sin(a), zc + 0.024))
    g.append(hexnut(0.034, 0.04, hub).move(z=zc + 0.022))
    return join(g)


def lay(wheel, side):
    """Turn a wheel modelled about +Z onto its axle, outer face to the given side (+1 right)."""
    g = wheel.rot("y", 90)
    return g if side > 0 else g.mirror("x")


# --------------------------------------------------------------------------
# running gear
# --------------------------------------------------------------------------
def motor_can(r=0.085, ln=0.21, fins=7, n=18):
    """540-size motor lying along +Y (shaft end), centred."""
    h = ln / 2
    can = lathe([(r * 0.3, -h), (r * 0.86, -h), (r, -h + 0.012), (r, h - 0.014), (r * 0.88, h), (r * 0.36, h),
                 (r * 0.34, h + 0.016), (r * 0.14, h + 0.016)], n, "metal", caps=(True, False), ang=40)
    bell = lathe([(r * 0.62, -h - 0.028), (r * 0.9, -h - 0.02), (r * 0.93, -h + 0.006)], n, "plastic", caps=(True, False), ang=40)
    g = [can, bell, cyl(0.011, 0.08, 7, mat="chrome").move(z=h + 0.045)]
    # brush vents
    for i in range(4):
        a = 90 * i + 45
        g.append(box(0.012, 0.045, 0.05, 0, mat="plastic").xf(R("z", a), T(r * 0.985, 0, -h + 0.05)))
    if fins:
        # clip-on heat sink over the top half
        for i in range(fins):
            z = -h * 0.55 + i * ln * 0.098 * 7 / fins
            a0, a1 = rad_(-20), rad_(200)
            ro = r * 1.38
            pts = [(ro * math.cos(a), ro * math.sin(a)) for a in np.linspace(a0, a1, 9)]
            pts += [(r * 1.0 * math.cos(a), r * 1.0 * math.sin(a)) for a in np.linspace(a1, a0, 6)]
            g.append(plate(pts, ln * 0.036, 0, mat="accent").move(z=z))
        pts = [(r * 1.07 * math.cos(a), r * 1.07 * math.sin(a)) for a in np.linspace(rad_(-20), rad_(200), 9)]
        pts += [(r * 1.0 * math.cos(a), r * 1.0 * math.sin(a)) for a in np.linspace(rad_(200), rad_(-20), 6)]
        g.append(plate(pts, ln * 0.64, 0, mat="accent").move(z=-h * 0.56))
    g = join(g)
    return g.xf(R("x", -90))


def rad_(d):
    return d * PI / 180


def heatsink(w, d, h, fins=7, mat="accent"):
    g = [box(w, d, h * 0.28, 0, mat=mat).move(z=h * 0.14)]
    p = w / fins
    for i in range(fins):
        g.append(box(p * 0.42, d, h * 0.75, 0, mat=mat).move(-w / 2 + p * (i + 0.5), 0, h * 0.62))
    return join(g)


def lipo(ln=0.52, w=0.18, h=0.115, straps=(-0.13, 0.13), label="accent"):
    """Hard-case battery pack along Y with hook-and-loop straps, sits on z = 0."""
    g = [box(w, ln, h, 0.012, 2, "plastic").move(z=h / 2)]
    g.append(box(w * 1.004, ln * 0.46, h * 0.80, 0, mat=label).move(z=h * 0.5).filter(lambda c, n: abs(n[1]) < 0.5 and n[2] > -0.5))
    for y in straps:
        o = 0.006
        p = fillet([(w / 2 + o, -0.01), (w / 2 + o, h + o), (-w / 2 - o, h + o), (-w / 2 - o, -0.01)], 0.02, 3)
        path = [(a, y, b) for a, b in p]
        g.append(sweep(path, [(-0.026, -0.003), (0.026, -0.003), (0.026, 0.004), (-0.026, 0.004)], normals=None,
                       up=(1, 0, 0), mat="rubber", wear=0.2, caps=False))
        g.append(sweep(fillet([(w * 0.30, y - 0.036, h + 0.012), (w * 0.30, y + 0.036, h + 0.012), (w * 0.08, y + 0.036, h + 0.012),
                               (w * 0.08, y - 0.036, h + 0.012)], 0.0, 1, closed=True), circle(0.006, 4), closed=True,
                       mat="chrome"))
    # leads
    for i, x in enumerate((-0.035, 0.035)):
        g.append(cable([(x, ln / 2 - 0.01, h * 0.55), (x, ln / 2 + 0.05, h * 0.6), (x * 1.4 + 0.02, ln / 2 + 0.11, h * 0.95),
                        (x + 0.05, ln / 2 + 0.12, h * 1.6)], 0.011, 5, 2, "accent" if i else "rubber"))
    return join(g)


def lower_arm(xi, xo, y, zi, zo, wi=0.30, wo=0.13, t=0.034, mat="plastic"):
    """Truss A-arm for the right-hand side."""
    ln = math.hypot(xo - xi, zo - zi)
    out = [(0, -wi / 2), (ln * 0.72, -wo * 0.62), (ln, -wo / 2), (ln, wo / 2), (ln * 0.72, wo * 0.62), (0, wi / 2)]
    b = 0.026
    hl = [[(b * 1.3, -wi / 2 + b * 1.5), (ln * 0.40, -wo * 0.62 - 0.012), (ln * 0.40, -0.012), (b * 1.3, -0.012)],
          [(b * 1.3, 0.012), (ln * 0.40, 0.012), (ln * 0.40, wo * 0.62 + 0.012), (b * 1.3, wi / 2 - b * 1.5)],
          [(ln * 0.48, -wo * 0.42), (ln * 0.78, -wo * 0.36), (ln * 0.78, wo * 0.36), (ln * 0.48, wo * 0.42)]]
    g = [plate(out, t, 0.006, [fillet(q, 0.012, 1, closed=True) for q in hl], mat=mat).move(z=-t / 2)]
    for x, w in ((0, wi), (ln, wo)):
        g.append(cyl(t * 0.72, w * 1.02, 9, mat=mat).rot("x", 90).move(x, 0, 0))
        g.append(cyl(0.011, w * 1.02 + 0.05, 6, mat="chrome").rot("x", 90).move(x, 0, 0))
    a = math.degrees(math.atan2(zo - zi, xo - xi))
    return join(g).xf(T(xi, y, zi), R("y", -a))


def corner(c, y, xw, front):
    """Suspension of the right-hand wheel at axle y. c: dict of dimensions."""
    zw, w = c["zw"], c["tyre_w"]
    xo = xw - w * 0.5 - 0.005
    xi = c.get("xi", 0.17)
    zl = c.get("zl", zw - 0.085)
    zi = c.get("zi", c["z0"] + 0.05)
    s = 1 if front else -1
    g = [lower_arm(xi, xo, y, zi, zl, c.get("arm_w", 0.30))]
    # upright and axle
    g.append(bevel(box(0.06, 0.12, 0.23, mat="plastic"), 0.014, 1).move(xo + 0.012, y, zw + 0.005))
    g.append(cyl(0.062, 0.07, 12, mat="plastic").rot("y", 90).move(xo + 0.05, y, zw))
    g.append(rod((xo, y, zw), (xw + 0.02, y, zw), 0.02, 7, "chrome"))
    # drive shaft
    if c.get("drive", True):
        g.append(rod((0.13, y, zw + 0.0), (0.2, y, zw), 0.038, 9, "metal"))
        g.append(rod((0.18, y, zw), (xo - 0.02, y, zw), 0.015, 7, "metal"))
        g.append(rod((xo - 0.055, y, zw), (xo - 0.01, y, zw), 0.034, 9, "metal"))
    # upper link and steering
    g.append(turnbuckle((xi + 0.01, y - s * 0.05, zw + 0.115), (xo + 0.005, y - s * 0.035, zw + 0.105), 0.013, 0.026))
    if front:
        g.append(turnbuckle((0.10, y - 0.17, zw + 0.03), (xo + 0.0, y - 0.115, zw + 0.02), 0.012, 0.024, axis=(0, 0, 1)))
        g.append(bevel(box(0.05, 0.12, 0.024, mat="plastic"), 0.006, 1).move(xo + 0.0, y - 0.08, zw - 0.005))
    # shock on the outer side of the tower
    zt = c["zt"] if front else c.get("ztr", c["zt"])
    ys = y + s * 0.055
    top = (c.get("xt", 0.29), ys, zt - 0.03)
    bot = (lerp(xi, xo, c.get("shock_at", 0.72)), ys, lerp(zi, zl, 0.72) + 0.03)
    g.append(coilover(top, bot, c.get("shock_r", 0.052), "metal", c.get("spring", "accent"), c.get("turns", 4.8), 7, m=c.get("wire", 4)))
    g.append(rod((bot[0], y - s * 0.02, bot[2]), (bot[0], ys + s * 0.04, bot[2]), 0.012, 6, "chrome"))
    g.append(rod((top[0], y - s * 0.02, top[2]), (top[0], ys + s * 0.04, top[2]), 0.012, 6, "chrome"))
    return join(g)


def shock_tower(y, z0, zt, xt=0.29, front=True, t=0.022, mat="metal"):
    s = 1 if front else -1
    h = zt - z0
    half = [(0.15, 0), (0.16, h * 0.42), (xt + 0.045, h - 0.07), (xt + 0.03, h), (xt - 0.05, h), (0.13, h * 0.70)]
    out = half + [(-x, z) for x, z in half[::-1]]
    holes = [fillet([(-0.09, h * 0.18), (0.09, h * 0.18), (0.09, h * 0.50), (-0.09, h * 0.50)], 0.02, 1, closed=True)]
    for q in (-1, 1):
        for dx, dz in ((-0.045, -0.055), (0.0, -0.10)):
            holes.append([(q * (xt + dx) + 0.011 * math.cos(a), h + dz + 0.011 * math.sin(a)) for a in np.linspace(0, TAU, 6)[:-1]])
    g = plate(out, t, 0.004, holes, mat=mat)
    g = g.xf(T(0, y, z0), R("x", 90), T(0, 0, -t / 2))
    bolts = [capscrew(0.014, "metal", 7).xf(T(q * 0.12, y + s * t / 2, z0 + h * 0.60), R("x", -90 * s)) for q in (-1, 1)]
    return join(g, bolts)


def running_gear(c):
    """Complete RC chassis, everything the wheels hang from.

    c needs af, ar (axle y), xf, xr (wheel centre x), zw (axle height), tyre_w, z0 (chassis underside), zt (tower top).
    """
    z0, zw = c["z0"], c["zw"]
    af, ar = c["af"], c["ar"]
    w = c.get("half", 0.34)
    t = 0.03
    g = []
    y1, y2 = af + 0.24, ar - 0.24
    ya, yb = af - 0.42, ar + 0.42
    half = [(0.13, y2), (0.17, ar), (0.18, ar + 0.24), (w, yb), (w, ya), (0.18, af - 0.24), (0.17, af), (0.13, y1)]
    out = half + [(-x, y) for x, y in half[::-1]]
    out = fillet(out, 0.05, 2, closed=True)
    holes = []
    for x in (-1, 1):
        cx = x * (w * 0.52)
        L = (ya - yb)
        for i in range(3):
            cy = yb + L * (0.2 + 0.3 * i)
            holes.append(rrect(w * 0.5, L * 0.2, 0.03, 2) + (cx, cy))
    g.append(plate(out, t, 0.006 if c.get("bevels", True) else 0, holes, mat="metal").move(z=z0))
    # side rails
    for x in (-1, 1):
        g.append(box(0.03, (ya - yb) * 1.0, 0.075, 0.01, 1, "plastic").move(x * w, (ya + yb) / 2, z0 + 0.045))
    # underside screws
    for x, y in ((0.1, af + 0.12), (0.1, af - 0.12), (0.1, ar + 0.12), (0.1, ar - 0.12), (w - 0.05, ya - 0.06), (w - 0.05, yb + 0.06),
                 (0.05, (ya + yb) / 2 + 0.12), (0.05, (ya + yb) / 2 - 0.12)):
        for q in (-1, 1):
            g.append(bolt(0.014, 0.008, "chrome").xf(T(q * x, y, z0), R("x", 180)))
    # skid plates turning up at both ends
    for y, s in ((y1, 1), (y2, -1)):
        prof = [(-0.13, 0), (0.13, 0), (0.13, 0.02), (-0.13, 0.02)]
        path = fillet([(0, y - s * 0.06, z0), (0, y + s * 0.05, z0), (0, y + s * c.get("skid", 0.16), z0 + 0.10)], 0.05, 3)
        g.append(sweep(path, prof, up=(0, 0, 1), mat="plastic"))
    # gearboxes, towers, corners
    zt = c["zt"]
    for y, front in ((af, True), (ar, False)):
        s = 1 if front else -1
        gb = bevel(box(0.22, 0.26, zw - z0 + 0.10, mat="plastic"), 0.03, 1).move(0, y, (z0 + zw + 0.10) / 2 + 0.01)
        g.append(gb)
        g.append(cyl(0.085, 0.235, 14, 0.01, mat="plastic").rot("y", 90).move(0, y, zw))
        for x in (-1, 1):
            for dz in (-0.05, 0.05):
                g.append(bolt(0.012, None, "metal").xf(T(x * 0.117, y + 0.055, zw + dz), R("y", 90 * x)))
        zzt = zt if front else c.get("ztr", zt)
        g.append(shock_tower(y - s * 0.035, z0 + 0.10, zzt, c.get("xt", 0.29), front))
        r = corner(c, y, c["xf"] if front else c["xr"], front)
        g += [r, r.mirror()]
    # centre shaft and servo
    g.append(rod((0, af - 0.12, zw), (0, ar + 0.12, zw), 0.016, 7, "metal"))
    g.append(bevel(box(0.10, 0.2, 0.17, mat="plastic"), 0.012, 1).move(0.15, af - 0.30, z0 + 0.115))
    g.append(rod((0.15, af - 0.19, z0 + 0.14), (0.10, af - 0.17, z0 + 0.15), 0.02, 7, "metal"))
    if c.get("electronics", True):
        ym = (ya + yb) / 2
        g.append(lipo(0.62, 0.19, 0.12, (-0.17, 0.17)).move(-w * 0.52, ym - 0.05, z0 + t))
        if c.get("electronics") == "pack":  # just the battery, nobody sees the rest
            return join(g)
        g.append(box(0.16, 0.2, 0.07, 0.01, 1, "plastic").move(w * 0.52, ym + 0.16, z0 + t + 0.035))
        g.append(heatsink(0.14, 0.17, 0.05).move(w * 0.52, ym + 0.16, z0 + t + 0.07))
        g.append(box(0.13, 0.17, 0.06, 0.01, 1, "plastic").move(w * 0.52, ym - 0.14, z0 + t + 0.03))
    return join(g)


# --------------------------------------------------------------------------
# lamps, trim and hardware (modelled facing +Z)
# --------------------------------------------------------------------------
def round_lamp(r, dome=0.02, rim=0.012, mat="light_front", bezel="chrome", n=18, guard=False, lite=False):
    """Sealed-beam lamp: bezel, bright reflector ring, domed lens with a shielded bulb."""
    no = (False, False)
    if lite:
        return join(lathe([(r + rim, -0.03), (r + rim, 0.004), (r + rim * 0.4, 0.010), (r - 0.004, -0.010)], n, bezel, caps=no, ang=60, wear=0.4),
                    lathe([(r - 0.003, -0.008), (r * 0.62, dome * 0.62), (0, dome)], n, mat, caps=no, ang=180, wear=0.0))
    g = [lathe([(r + rim, -0.03), (r + rim, 0.004), (r + rim * 0.5, 0.011), (r - 0.002, 0.006), (r - 0.004, -0.012)], n, bezel, caps=no, ang=60,
               wear=0.4),
         lathe([(r - 0.003, -0.010), (r * 0.90, -0.002), (r * 0.875, dome * 0.11)], n, "trim", caps=no, ang=20),
         lathe([(r * 0.89, dome * 0.10), (r * 0.70, dome * 0.55), (r * 0.42, dome * 0.86), (r * 0.40, dome * 0.80)], n, mat, caps=no, ang=60, wear=0.0),
         lathe([(r * 0.43, dome * 0.70), (r * 0.345, dome * 1.0), (r * 0.29, dome * 0.84)], n // 2, bezel, caps=no, ang=60),
         lathe([(r * 0.31, dome * 0.84), (0, dome * 1.05)], n // 2, mat, caps=no, ang=180, wear=0.0)]
    if guard:
        for a in (-0.45, 0.0, 0.45):
            h = math.sqrt(max(0, 1 - a * a)) * (r + rim * 0.5)
            g.append(tube([(-h, a * r, 0.004), (-h * 0.8, a * r, dome + 0.012), (h * 0.8, a * r, dome + 0.012), (h, a * r, 0.004)], 0.005, 4, mat="metal", caps=False))
    return join(g)


def rect_lamp(w, h, t=0.02, r=0.012, rim=0.009, mat="light_rear", bezel="chrome", ribs=0, seg=1):
    """Rectangular lens with a moulded frame."""
    no = (False, False)
    p = rrect(w - rim, h - rim, r, seg)
    b = min(0.008, t * 0.45)
    n = len(p)
    q = inset2(p, b)
    v = [(x, y, -0.004) for x, y in p] + [(x, y, t - b) for x, y in p] + [(x, y, t) for x, y in q]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)]
    lens = Geo(v, f + [tuple(range(2 * n, 3 * n))], mat, 60, 0.0)
    o = rrect(w, h, r + rim * 0.5, seg)
    pr = [(rim, -0.012), (rim, t * 0.5), (rim * 0.2, t * 0.8), (-rim * 0.3, t * 0.4)]
    fr = sweep([(x, y, 0) for x, y in o], pr, closed=True, normals=(0, 0, 1), mat=bezel, wear=0.4, prof_closed=False)
    g = [lens, fr]
    for i in range(ribs):
        x = -w / 2 + w * (i + 1) / (ribs + 1)
        g.append(box(0.006, h - rim * 2, t * 0.5, 0, mat=bezel).move(x, 0, t))
    return join(g)


def marker_lamp(w, h, mat):
    """Small side marker."""
    return join(plate(rrect(w, h, 0.006, 1), 0.006, 0.002, mat="chrome"),
                plate(rrect(w - 0.014, h - 0.014, 0.004, 1), 0.012, 0.004, mat=mat, wear=0.0)).filter(lambda c, n: n[2] > -0.5)


def exhaust_tip(r=0.045, ln=0.2, mat="chrome", n=14, wall=0.007):
    """Tail pipe along +Z with a hollow end at z = 0 and the pipe going back to -ln."""
    return join(lathe([(r * 0.82, -ln), (r * 0.82, -ln * 0.55), (r, -ln * 0.45), (r, -0.004), (r - 0.003, 0), (r - wall + 0.002, 0),
                       (r - wall, -0.004), (r - wall, -ln * 0.4)], n, mat, caps=(False, False), ang=40),
                lathe([(r - wall, -ln * 0.4), (0, -ln * 0.4)], n, "plastic", caps=(False, False)))


def bullet_mirror(s=1.0):
    """Door mirror: foot on z = 0, glass looking along -Y (to the rear)."""
    g = [plate(rrect(0.035 * s, 0.09 * s, 0.015 * s, 2), 0.008 * s, 0.003 * s, mat="chrome")]
    g.append(tube(catmull([(0, 0, 0.004 * s), (0.008 * s, 0.004 * s, 0.03 * s), (0.028 * s, 0.012 * s, 0.055 * s)], 3), 0.009 * s, 7, mat="chrome"))
    head = lathe([(0.048 * s, -0.004 * s), (0.051 * s, -0.010 * s), (0.055 * s, -0.004 * s), (0.053 * s, 0.018 * s), (0.043 * s, 0.045 * s),
                  (0.024 * s, 0.066 * s), (0.0, 0.074 * s)], 14, "chrome", caps=(False, False), ang=70)
    gl = lathe([(0.0, -0.004 * s), (0.048 * s, -0.004 * s)], 14, "chrome", caps=(False, False))
    g.append(join(head, gl).xf(T(0.04 * s, 0.012 * s, 0.085 * s), R("x", -90), S(1.25, 0.86, 1.0)))
    return join(g)


def fix_out(g):
    """Flip a closed part whose faces look inwards."""
    fn, ar = g.normals()
    c = np.array([g.v[list(q)].mean(0) for q in g.f])
    c = c - g.v.mean(0)
    if float(((c * fn).sum(1) * ar).sum()) < 0:
        g = g.copy()
        g.f = [q[::-1] for q in g.f]
    return g


def door_handle(w=0.13):
    """Push-button pull, along +X."""
    p = catmull([(-w / 2, 0, 0.0), (-w * 0.40, 0, 0.023), (w * 0.40, 0, 0.023), (w / 2, 0, 0.0)], 2)
    g = [sweep(p, [(-0.010, -0.004), (0.010, -0.004), (0.008, 0.005), (-0.008, 0.005)], mat="chrome", up=(0, 0, 1), ang=60, wear=0.4)]
    for x in (-1, 1):
        g.append(lathe([(0.015, -0.002), (0.014, 0.006), (0, 0.008)], 8, "chrome", caps=(False, False)).move(x * w * 0.46, 0, 0))
    g.append(lathe([(0.010, 0.02), (0.010, 0.031), (0, 0.033)], 8, "chrome", caps=(False, False)).move(w * 0.3, 0, 0))
    return join(g)


def aerial_mount(s=1.0):
    """Spring base for the whip aerial, +Z up. The empty goes at height 0.13 * s."""
    no = (False, False)
    return join(
        lathe([(0.055 * s, -0.004), (0.054 * s, 0.010 * s), (0.02 * s, 0.018 * s)], 12, "rubber", caps=no),
        lathe([(0.026 * s, 0.014 * s), (0.026 * s, 0.03 * s), (0, 0.036 * s)], 8, "metal", caps=no),
        k.helix((0, 0, 0.032 * s), (0, 0, 0.10 * s), 0.018 * s, 0.0055 * s, 4, 7, 3, "chrome"),
        lathe([(0.0, 0.096 * s), (0.021 * s, 0.10 * s), (0.021 * s, 0.112 * s), (0.012 * s, 0.13 * s), (0, 0.13 * s)], 8, "metal", caps=no))


def gun_plate(w, d, t=0.016, legs=0.0, mat="metal", hole=0.0, corner=0.04, drop=None):
    """Bolted steel mounting plate, top surface at z = 0, centred. drop(x, y) gives the leg length at a corner."""
    out = [(-w / 2 + corner, -d / 2), (w / 2 - corner, -d / 2), (w / 2, -d / 2 + corner), (w / 2, d / 2 - corner),
           (w / 2 - corner, d / 2), (-w / 2 + corner, d / 2), (-w / 2, d / 2 - corner), (-w / 2, -d / 2 + corner)]
    holes = [circle(hole, 12)] if hole else []
    g = [plate(out, t, 0.004, holes, seg=1, mat=mat, rim=0.016).move(z=-t)]
    no = (False, False)
    for x in (-1, 1):
        for y in (-1, 1):
            px, py = x * (w / 2 - corner * 0.95), y * (d / 2 - corner * 0.95)
            g.append(bolt(0.021, None, mat).move(px, py, 0))
            lg = legs if drop is None else drop(px, py)
            if lg:
                g.append(lathe([(0.021, -t - lg), (0.021, -t)], 8, mat, caps=no, wear=0.2).move(px, py))
                g.append(lathe([(0.038, -t - lg - 0.01), (0.036, -t - lg + 0.010), (0.021, -t - lg + 0.012)], 8, "rubber", caps=no).move(px, py))
    return join(g)


def line_on(ref, pts, how, prof, mat="chrome", lift=0.0, wear=0.5, sx=1):
    """Moulding laid on a surface through 2D points seen from one side."""
    p, n = ref.path(pts, how)
    q = k.simplify(p, 0.0008)
    p, n = p[q], n[q]
    return moulding(p + n * lift, n, prof, False, mat, 60.0, wear)


def side_bracket(w=0.34, reach=0.26, h=0.24, t=0.014, mat="metal"):
    """Outrigger shelf for a side gun on the right flank.

    Back plate in the YZ plane at x = 0, shelf top at z = 0 reaching to x = reach.
    """
    back = plate(fillet([(-w / 2, 0.02), (w / 2, 0.02), (w / 2 * 0.72, -h), (-w / 2 * 0.72, -h)], 0.02, 2, closed=True), t, 0.003, mat=mat)
    back = back.xf(R("z", 90), R("x", 90))
    shelf = plate(fillet([(0, -w / 2), (reach, -w / 2 * 0.82), (reach, w / 2 * 0.82), (0, w / 2)], [0, 0.03, 0.03, 0], 3, closed=True), t, 0.004,
                  [circle(0.03, 10) + (reach * 0.55, w * 0.27), circle(0.03, 10) + (reach * 0.55, -w * 0.27)], mat=mat).move(z=-t)
    g = [back, shelf]
    for y in (-1, 1):
        gus = plate([(0, -t), (reach * 0.82, -t), (reach * 0.72, -t - 0.03), (0.02, -h * 0.86), (0, -h * 0.86)], 0.012, 0.003, mat=mat)
        g.append(gus.xf(T(0, y * w * 0.30 + 0.006, 0), R("x", 90)))
        for z in (-0.045, -h * 0.72):
            yy = y * w * (0.40 if z > -h * 0.4 else 0.20)
            g.append(hexbolt(0.019, None, mat, False).xf(T(t, yy, z), R("y", 90)))
    return join(g)


# --------------------------------------------------------------------------
# cabin
# --------------------------------------------------------------------------
def bucket_seat(w=0.40, mat="trim"):
    """Seat on z = 0 facing +Y."""
    def cush(sx, sy, sz, b, at, tilt):
        g = subd(box(sx, sy, sz, 0, mat=mat).warp(lambda v: v), 0)
        g = bevel(box(sx, sy, sz, 0, mat=mat), b, 2, clamp=True)
        return g.xf(T(*at), R("x", tilt))

    return join(cush(w, 0.44, 0.13, 0.045, (0, 0.04, 0.10), 6), cush(w, 0.12, 0.50, 0.045, (0, -0.20, 0.36), 14),
                cush(w * 0.55, 0.09, 0.15, 0.035, (0, -0.285, 0.68), 10))


def steering_wheel(r=0.15):
    """Three-spoke wheel facing +Z."""
    g = [torus(r, 0.013, 20, 6, "trim"), cyl(0.035, 0.03, 12, 0.006, mat="chrome")]
    for a in (0, 120, 240):
        g.append(box(r, 0.026, 0.008, 0, mat="metal").move(r / 2, 0, 0).rot("z", a - 90))
    return join(g)


def cabin(c):
    """Dark interior behind the glass.

    c: half (inner half width), y0 (firewall), y1 (rear bulkhead), floor, belt, seats [(x, y)], wheel_x, dash_y
    """
    w, y0, y1, zf, zb = c["half"], c["y0"], c["y1"], c["floor"], c["belt"]
    g = []
    out = [(-w, y1), (w, y1), (w, y0), (-w, y0)]
    tub = plate(out, zb - zf, 0, mat="plastic").move(z=zf).filter(lambda cc, n: n[2] < 0.5)
    g.append(tub.warp(lambda v: v + np.sign(v) * (0.012, 0.012, 0)).move(z=-0.012))
    tub.f = [q[::-1] for q in tub.f]  # seen from inside
    g.append(tub)
    dy = c.get("dash_y", y0 - 0.28)
    dash = sweep([(-w, dy, zb - 0.09), (w, dy, zb - 0.09)],
                 fillet([(-0.24, 0.05), (0.02, 0.07), (0.07, 0.045), (0.05, -0.12), (-0.24, -0.12)], 0.02, 2, closed=True) * (-1, 1),
                 mat="trim")
    g.append(dash)
    wx = c.get("wheel_x", -0.32)
    g.append(box(0.30, 0.12, 0.07, 0.02, 2, "trim").move(wx, dy - 0.03, zb - 0.015))
    g.append(place(steering_wheel(), (wx, dy - 0.17, zb - 0.06), unit((0, -1, 0.45))))
    g.append(rod((wx, dy - 0.17, zb - 0.06), (wx, dy + 0.02, zb - 0.13), 0.02, 8, "metal"))
    for x, y in c["seats"]:
        g.append(bucket_seat().move(x, y, zf + 0.02))
    if c.get("bench"):
        y = c["bench"]
        g.append(box(w * 1.8, 0.4, 0.14, 0.04, 2, "trim").move(0, y, zf + 0.16))
        g.append(box(w * 1.8, 0.12, 0.42, 0.04, 2, "trim").xf(T(0, y - 0.2, zf + 0.38), R("x", 14)))
    return join(g)


def wiper(ref, x0, x1, z0, z1, how="front"):
    """Wiper arm and blade lying on the glass between two front-view points."""
    p, n = ref.path([(lerp(x0, x1, t), lerp(z0, z1, t)) for t in np.linspace(0, 1, 6)], how)
    g = [sweep(p + n * 0.012, [(-0.004, -0.006), (0.004, -0.006), (0.003, 0.008), (-0.003, 0.008)], normals=n, mat="trim")]
    return join(g)


# --------------------------------------------------------------------------
# assembly
# --------------------------------------------------------------------------
def both(g):
    return join(g, g.mirror())


def close_shell(s, t=0.03, ratio=0.3):
    """Whole shell from a half surface: outside, edges and a coarse inside."""
    s.hem(t)
    g = join(s.geo(), s.skin(t, ratio))
    return both(g).weld()


def shelf(outline, z, t=0.012, mat="plastic"):
    """Flat dark panel visible from both sides, e.g. a parcel shelf."""
    return plate(outline, t, 0, mat=mat, wear=0.2).move(z=z - t)


def write_car(name, body, wheels, mounts, radius, folder=None, ao_rays=40, fit=None, reach=0.7):
    """Export a car and its json. wheels: {id: (geo about origin, centre)}. fit scales everything to that length."""
    import json
    import os
    folder = folder or k.OUT_VEHICLES
    if fit:
        ys = np.concatenate([body.v[:, 1]] + [g.v[:, 1] + c[1] for g, c in wheels.values()])
        q = fit / (ys.max() - ys.min())
        off = -(ys.max() + ys.min()) / 2
        m = S(q) @ T(0, off, 0)
        body = body.xf(m)
        mv = lambda p: tuple((m @ np.r_[np.asarray(p, float), 1])[:3])
        wheels = {n: (g.scale(q), mv(c)) for n, (g, c) in wheels.items()}
        mounts = {n: mv(p) for n, p in mounts.items()}
        radius = round(radius * q, 4) if not isinstance(radius, dict) else {a: round(b * q, 4) for a, b in radius.items()}
    obs = []
    tris = 0
    ob = k.finish("body", body, ao_rays, reach)
    obs.append(ob)
    tris += k.tri_count(ob)
    lo = ob.data.vertices[0].co.copy()
    v = body.v
    centres = {}
    for wid, (g, c) in wheels.items():
        w = k.finish(wid, g, max(24, ao_rays // 2), reach=0.25)
        w.location = c
        obs.append(w)
        n = k.tri_count(w)
        tris += n
        centres[wid] = k.godot(c)
    for mid, p in mounts.items():
        obs.append(k.empty(mid, p))
    path = os.path.join(folder, name + ".glb")
    k.export(path, obs)
    a, b = v.min(0), v.max(0)
    allv = np.vstack([v] + [g.v + np.asarray(c) for g, c in wheels.values()])
    a2, b2 = allv.min(0), allv.max(0)
    r2 = lambda q: [round(float(x), 4) for x in q]
    info = {
        "id": name,
        "wheel_radius": max(radius.values()) if isinstance(radius, dict) else radius,
        "wheel_centres": centres,
        "body_aabb": {"min": r2((a[0], a[2], -b[1])), "max": r2((b[0], b[2], -a[1])), "size": r2((b[0] - a[0], b[2] - a[2], b[1] - a[1]))},
        "total_size": r2((b2[0] - a2[0], b2[2] - a2[2], b2[1] - a2[1])),
        "mounts": {m: k.godot(p) for m, p in mounts.items()},
        "triangles": tris,
        "triangles_body": k.tri_count(ob),
    }
    if isinstance(radius, dict):  # different tyres front and rear
        info["wheel_radii"] = {w: radius["front" if w[6] == "f" else "rear"] for w in centres}
    with open(os.path.join(folder, name + ".json"), "w", newline="\n") as f:
        json.dump(info, f, indent=1)
    print("CAR", name, "tris", tris, "body", info["triangles_body"], "size", info["total_size"])
    return info


# --------------------------------------------------------------------------
# frames, panels, engines
# --------------------------------------------------------------------------
def pipe(pts, r=0.026, bend=0.09, n=8, mat="accent", seg=4, mirror=False, wear=0.35, caps=True):
    """Bent frame tube through points."""
    p = fillet(pts, bend, seg) if len(pts) > 2 else np.asarray(pts, float)
    g = tube(p, r, n, mat=mat, wear=wear, caps=caps)
    return both(g) if mirror else g


def hoop(pts, r=0.026, bend=0.10, n=8, mat="accent", seg=4, wear=0.35):
    """Tube through right-hand points and on through their mirror image."""
    p = np.asarray(pts, float)
    q = np.vstack([p, p[::-1] * (-1, 1, 1)])
    keep = [0] + [i for i in range(1, len(q)) if np.linalg.norm(q[i] - q[i - 1]) > 1e-6]
    return pipe(q[keep], r, bend, n, mat, seg, wear=wear)


def panel(fn, nu, nv, outline, how, t=0.014, mat="paint", inner="plastic", holes=(), lip=None, fine=3, ratio=0.5, wear=1.0):
    """Curved bodywork cut from the smooth sheet fn(u, v). outline and holes are polygons seen from `how`.

    Returns (geo, ref). The sheet's u x v must face outwards.
    """
    a = grid(fn, nu, nv, mat, wear=0.3)
    ref = Ref(grid(fn, nu * fine, nv * fine, mat))
    s = Surf(a, ref, half=False)
    ax = {"side": [1, 2], "top": [0, 1], "front": [0, 2], "rear": [0, 2]}[how]
    lip = [(-0.0035, 0.001), (-0.006, 0.005), (-0.006, t - 0.001), (0.006, t - 0.0005)] if lip is None else lip
    ins, outs, cv = s.cut(lambda p: sd_poly(p[:, ax], outline), None)
    ch = [c for _, c in s.chains(cv, ins)]
    s.remove(outs)
    for c in ch:
        s.lip(Chain_(c, -1), [(-x, d) for x, d in lip], mat, wear=wear)
    for h in holes:
        ins, outs, cv = s.cut(lambda p, h=h: sd_poly(p[:, ax], h), None)
        ch = [c for _, c in s.chains(cv, ins)]
        s.remove(ins)
        for c in ch:
            s.lip(c, [(-x, d) for x, d in lip], mat, wear=wear)
    return join(s.geo(), s.skin(t - 0.001, ratio, inner)), ref


def Chain_(c, sg):
    return k.Chain(c.p, c.n, c.i * sg, c.closed)


def bypass_shock(top, bot, r=0.042, fwd=(0, 1, 0), mat="metal", n=12):
    """Long-travel racing damper with bypass tubes and a remote reservoir."""
    top, bot = np.asarray(top, float), np.asarray(bot, float)
    d = unit(bot - top)
    ln = float(np.linalg.norm(bot - top))
    ax = unit(np.cross(np.cross(d, unit(fwd)), d))
    no = (False, False)
    g = join(
        lathe([(r * 0.5, 0.01), (r * 1.12, ln * 0.03), (r * 1.12, ln * 0.09), (r, ln * 0.10), (r, ln * 0.56), (r * 1.1, ln * 0.565), (r * 1.1, ln * 0.60),
               (0, ln * 0.605)], n, mat, caps=no),
        lathe([(r * 0.3, ln * 0.6), (r * 0.3, ln * 0.97)], 7, "chrome", caps=no, ang=180),
        [tube([(r * 0.95 * math.cos(a), r * 0.95 * math.sin(a), ln * 0.14), (r * 1.25 * math.cos(a), r * 1.25 * math.sin(a), ln * 0.17),
               (r * 1.25 * math.cos(a), r * 1.25 * math.sin(a), ln * 0.47), (r * 0.95 * math.cos(a), r * 0.95 * math.sin(a), ln * 0.50)], r * 0.22, 5,
              mat="chrome", caps=False) for a in (0.6, 1.9, 3.2)],
    ).xf(aim(d, ax, top))
    for p in (top, bot):
        g = join(g, lathe([(r * 0.3, -r * 0.5), (r * 0.62, -r * 0.5), (r * 0.62, r * 0.5), (r * 0.3, r * 0.5)], 8, mat).xf(aim(ax, d, p)))
    return g


def engine_v8(headers="zoomie", covers="chrome", stacks=True):
    """Small-block V8, crank along Y through the origin, pulleys at +Y."""
    g = [bevel(box(0.26, 0.50, 0.20, mat="metal"), 0.02, 1).move(0, 0, 0.0),
         bevel(box(0.20, 0.44, 0.12, mat="metal"), 0.025, 1).move(0, -0.01, -0.14)]
    ys = (0.165, 0.055, -0.055, -0.165)
    for s in (1, -1):
        m = R("y", 45 * s)
        head = join(bevel(box(0.13, 0.49, 0.16, mat="metal"), 0.012, 1).move(0, 0, 0.17),
                    bevel(box(0.112, 0.45, 0.055, mat=covers), 0.02, 2).move(0, 0, 0.275))
        for y in (-0.14, -0.05, 0.05, 0.14):
            head = join(head, box(0.085, 0.012, 0.014, 0, mat=covers).move(0, y, 0.306))
        for y in (-0.19, 0.19):
            head = join(head, hexbolt(0.011, None, "metal", False).move(0, y, 0.303))
        g.append(head.xf(m))
        for i, y in enumerate(ys):
            # plug lead
            a = (m @ np.array((0.07 * s, y, 0.19, 1)))[:3]
            g.append(cable([a, a + np.array((0.035 * s, -0.01, 0.02)), (0.055 * s, -0.20 - 0.008 * i, 0.33)], 0.007, 4, 2, "accent"))
            if headers == "zoomie":
                p0 = (m @ np.array((0.05 * s, y, 0.13, 1)))[:3]
                pts = [p0, (0.27 * s, y - 0.01, 0.06), (0.36 * s, y - 0.06, 0.10), (0.41 * s, y - 0.15, 0.27), (0.44 * s, y - 0.23, 0.46)]
                c = catmull(pts, 3)
                g.append(tube(c, 0.023, 10, mat="metal", caps=False, wear=0.2))
                d = unit(c[-1] - c[-2])
                g.append(place(lathe([(0.023, 0), (0.026, 0.004), (0.019, 0.006), (0.018, -0.10), (0, -0.10)], 10, "metal", caps=(False, False)), c[-1], d))
                g.append(place(lathe([(0.0, 0), (0.036, 0), (0.036, 0.010), (0.023, 0.012)], 8, "metal", caps=(False, False)), p0, unit(np.array((1.0 * s, 0, -0.3)))))
    # valley and induction
    g.append(bevel(box(0.17, 0.44, 0.07, mat="metal"), 0.015, 1).move(0, 0, 0.175))
    if stacks:
        for s in (1, -1):
            for y in ys:
                t = lathe([(0.030, 0), (0.030, 0.018), (0.022, 0.020), (0.021, 0.115), (0.027, 0.148), (0.045, 0.166), (0.042, 0.173), (0.028, 0.158),
                           (0.018, 0.120), (0, 0.110)], 12, "chrome", caps=(False, False), ang=60, wear=0.3)
                g.append(t.xf(T(0.045 * s, y, 0.205), R("y", 9 * s)))
            g.append(rod((0.082 * s, -0.20, 0.25), (0.082 * s, 0.20, 0.25), 0.008, 6, "copper" if False else "metal"))
    # distributor
    g.append(lathe([(0.02, 0.18), (0.022, 0.27), (0.045, 0.28), (0.045, 0.32), (0.03, 0.34), (0, 0.34)], 10, "plastic", caps=(False, False)).move(0, -0.225, 0))
    # pulleys and belt
    pul = [(0.0, -0.09, 0.075), (0.0, 0.10, 0.055), (0.125, 0.07, 0.035)]
    for x, z, r in pul:
        g.append(lathe([(r, 0), (r, 0.006), (r * 0.88, 0.014), (r, 0.022), (r, 0.028), (r * 0.8, 0.028), (r * 0.7, 0.016), (r * 0.3, 0.016), (r * 0.28, 0.034), (0, 0.034)],
                       14, "metal", caps=(False, False), ang=35).xf(T(x, 0.255, z), R("x", -90)))
    g.append(sweep(hull_belt([(x, z, r * 0.94) for x, z, r in pul], 0.269), [(-0.008, -0.004), (0.008, -0.004), (0.008, 0.004), (-0.008, 0.004)], closed=True,
                   mat="rubber", normals=None, up=(0, 1, 0)))
    return join(g)


def hull_belt(circ, y, n=9):
    """Belt path around pulleys given as (x, z, radius)."""
    pts = np.array([(x + r * math.cos(a), z + r * math.sin(a)) for x, z, r in circ for a in np.linspace(0, TAU, 25)[:-1]])
    o = sorted(range(len(pts)), key=lambda i: tuple(pts[i]))

    def half(seq):
        h = []
        for i in seq:
            while len(h) > 1:
                a, b, c = pts[h[-2]], pts[h[-1]], pts[i]
                if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 0:
                    h.pop()
                else:
                    break
            h.append(i)
        return h[:-1]

    h = half(o) + half(o[::-1])
    return np.array([(pts[i][0], y, pts[i][1]) for i in h])


def cv_axle(p0, p1, r=0.016):
    """Half shaft with rubber boots."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = unit(p1 - p0)
    ln = float(np.linalg.norm(p1 - p0))
    boot = [(0.052, 0), (0.050, 0.02), (0.040, 0.028), (0.044, 0.036), (0.033, 0.046), (0.036, 0.054), (0.024, 0.066), (0.016, 0.07)]
    b = lathe(boot, 10, "rubber", caps=(True, False), ang=30)
    return join(rod(p0, p1, r, 7, "metal"), b.xf(aim(d, at=p0)), b.xf(aim(-d, at=p1)))


# --------------------------------------------------------------------------
# trucks
# --------------------------------------------------------------------------
def bumper_bar(pts, z, h=0.092, r=0.09, d=0.033, mat="chrome", seg=5):
    """Pressed bumper blade; pts are the right-hand (x, y) corners from the flank to the centre line."""
    p = np.array(pts, float)
    p = np.vstack([p, p[::-1][1:] * (-1, 1)])
    rs = [0.0] + [r] * (len(pts) - 2) + [2.0] + [r] * (len(pts) - 2) + [0.0]
    path = fillet(p, rs, seg)
    a = h / 2
    prof = [(-0.014, -a * 0.86), (d * 0.18, -a), (d * 0.6, -a * 0.82), (d * 0.9, -a * 0.4), (d, 0), (d * 0.9, a * 0.4), (d * 0.6, a * 0.82),
            (d * 0.18, a), (-0.014, a * 0.86), (-0.004, 0)]
    if p[0][1] < 0:
        prof = [(-x, zz) for x, zz in prof]
    return sweep([(x, y, z) for x, y in path], prof, mat=mat, ang=50, wear=0.7)


def plate_txt(txt, w=0.30, h=0.135, size=None, res=1):
    """Number plate facing +Z."""
    n = max(len(txt), 1)
    size = size or min(h * 0.62, w * 1.45 / n)
    tx = text(txt, size, 0.004, "trim", res, 0.0012).filter(lambda c, m: m[2] > -0.5)
    return join(plate(rrect(w, h, 0.012, 1), 0.008, 0.002, mat="accent"), tx.move(z=0.008).wear(-1),
                [rivet(0.007, "chrome", 6).move(x * w * 0.34, h * 0.39, 0.008) for x in (-1, 1)])


def truck_mirror(h=0.21, w=0.115):
    """West-coast mirror for the right door: foot on x = 0, glass looking along -Y."""
    g = [bevel(box(w, 0.030, h, mat="chrome"), 0.010, 1).move(0.155, 0, 0.02),
         plate(rrect(w - 0.018, h - 0.018, 0.012, 1), 0.002, 0, mat="glass").xf(T(0.155, -0.0152, 0.02), R("x", 90))]
    for z0, z1 in ((h * 0.62, h * 0.48), (-h * 0.44, -h * 0.40)):
        g.append(tube(fillet([(0, 0.03, z0 + 0.02), (0.155, 0.03, z1 + 0.02), (0.155, 0.0, z1 + 0.02)], 0.02, 2), 0.007, 5, mat="chrome", caps=False))
        g.append(plate(rrect(0.03, 0.045, 0.006, 1), 0.006, 0, mat="chrome").xf(T(0, 0.03, z0 + 0.02), R("y", 90)))
    g.append(rod((0.155, 0.03, -h * 0.40 + 0.02), (0.155, 0.03, h * 0.48 + 0.02), 0.007, 6, "chrome"))
    return join(g)


def solid_axle(y, z, hub, front, cover="chrome", tube_r=0.062, pump=0.165):
    """Live axle with diff housing across the car at (y, z); hub is the x of the wheel flange."""
    no = (False, False)
    s = 1 if front else -1
    pr = [(tube_r * 1.25, -hub + 0.10), (tube_r, -hub + 0.12), (tube_r, -0.23), (tube_r * 1.5, -0.12), (tube_r * 1.5, 0.12),
          (tube_r, 0.23), (tube_r, hub - 0.12), (tube_r * 1.25, hub - 0.10)]
    g = [lathe(pr, 11, "metal", ang=50, caps=no).xf(T(0, y, z), R("y", 90))]
    # pumpkin facing outwards, bolted cover
    pk = [(pump * 0.42, -pump * 1.1), (pump * 0.72, -pump * 0.74), (pump * 0.98, -pump * 0.35), (pump, pump * 0.25), (pump * 1.08, pump * 0.27), (pump * 1.08, pump * 0.44)]
    cv = [(pump * 1.08, pump * 0.44), (pump * 1.06, pump * 0.50), (pump * 0.90, pump * 0.54), (pump * 0.80, pump * 0.82), (pump * 0.55, pump * 1.02), (0, pump * 1.08)]
    gg = join(lathe(pk, 14, "metal", caps=(True, False), ang=45), lathe(cv, 14, cover, caps=no, ang=50),
              [bolt(0.014, None, "metal").move(pump * 0.98 * math.cos(a), pump * 0.98 * math.sin(a), pump * 0.50) for a in np.linspace(0, TAU, 9)[:-1]],
              [box(0.012, pump * 1.5, 0.05, 0, mat=cover).move(x, 0, pump * 0.96 - abs(x) * 0.6) for x in (-0.05, 0, 0.05)])
    g.append(gg.xf(T(0, y, z), R("x", -90 * s)))
    # pinion yoke
    g.append(cyl(0.05, 0.07, 10, mat="metal").rot("x", 90).move(0, y - s * (pump * 1.1 + 0.03), z))
    # hubs and brake drums
    for q in (-1, 1):
        g.append(lathe([(0.135, 0.0), (0.145, 0.012), (0.145, 0.085), (0.132, 0.10), (0.03, 0.10)], 12, "metal", ang=50, caps=(True, False))
                 .xf(T(q * (hub - 0.03), y, z), R("y", 90 * q)))
        g.append(rod((q * hub, y, z), (q * (hub + 0.30), y, z), 0.026, 6, "metal"))
        g.append(bevel(box(0.09, 0.15, 0.24, mat="metal"), 0.02, 1).move(q * (hub - 0.075), y, z))
    if front:
        yt = y + s * 0.17
        g.append(rod((-hub + 0.10, yt, z - 0.02), (hub - 0.10, yt, z - 0.02), 0.018, 8, "metal"))
        for q in (-1, 1):
            g.append(place(ballend(0.032, "metal"), (q * (hub - 0.10), yt, z - 0.02), (0, 0, 1)))
            g.append(box(0.05, 0.16, 0.026, 0, mat="metal").move(q * (hub - 0.09), y + s * 0.10, z - 0.045))
    return join(g)


def shackle(r=0.036, rr=0.013, mat="accent", n=6):
    """Bow shackle in the XY plane, opening towards -X, with its pin."""
    a = np.linspace(-2.15, 2.15, 9)
    p = [(r * math.cos(t), r * math.sin(t), 0) for t in a]
    q = p[0]
    return join(tube(p, rr * 0.8, n, mat=mat), rod((q[0], q[1] * 1.35, 0), (q[0], -q[1] * 1.35, 0), rr * 0.75, n, "metal"))


def drive_shaft(p0, p1, r=0.030):
    """Propshaft with yokes and a slip joint."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = unit(p1 - p0)
    ln = float(np.linalg.norm(p1 - p0))
    g = [lathe([(r * 0.8, 0.05), (r, 0.075), (r, ln * 0.55), (r * 1.18, ln * 0.56), (r * 1.18, ln * 0.70), (r * 0.72, ln * 0.71), (r * 0.72, ln - 0.05)], 9, "metal",
               caps=(False, False)).xf(aim(d, at=p0))]
    for p, q in ((p0, 1), (p1, -1)):
        for a in (0, 90):
            g.append(cyl(r * 0.42, r * 2.5, 6, mat="chrome").xf(aim(d, at=p + d * q * 0.02), R("x" if a else "y", 90)))
        g.append(box(r * 2.3, r * 1.0, 0.05, 0, mat="metal").xf(aim(d, at=p + d * q * 0.045)))
    return join(g)


def link_bar(p0, p1, r=0.022, mat="metal", axis=(1, 0, 0), n=7):
    """Suspension link with rod ends."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = unit(p1 - p0)
    no = (False, False)
    ln = float(np.linalg.norm(p1 - p0))
    g = [lathe([(r * 0.62, r), (r * 0.62, 0.05), (r, 0.052), (r, ln - 0.052), (r * 0.62, ln - 0.05), (r * 0.62, ln - r)], n, mat, caps=no, ang=40, wear=0.4).xf(aim(d, at=p0))]
    for p in (p0, p1):
        g.append(place(lathe([(r * 1.55, -r * 0.8), (r * 1.55, r * 0.8)], 7, "metal"), p, axis))
    return join(g)


def blower():
    """Roots supercharger with an injector hat; base on z = 0, front of the engine at +Y."""
    no = (False, False)
    front = lambda c, n: n[1] > -0.5
    g = [box(0.27, 0.40, 0.045, 0.006, 1, "metal").move(0, 0, 0.022)]
    # twin-rotor case with cooling ribs
    out = [(-0.128, 0.045), (0.128, 0.045), (0.142, 0.085), (0.142, 0.135), (0.105, 0.185), (0.045, 0.200), (-0.045, 0.200), (-0.105, 0.185), (-0.142, 0.135), (-0.142, 0.085)]
    out = ccw(out)
    prof = []
    for i in range(7):
        y = -0.165 + 0.055 * i
        prof += [(0.0, y - 0.0095), (0.013, y - 0.0065), (0.013, y + 0.0065), (0.0, y + 0.0095)]
    prof = [(0.0, -0.20)] + prof + [(0.0, 0.20)]
    v, f = [], []
    m = len(out)
    for o, y in prof:
        v += [(x, y, z) for x, z in inset2(out, -o)]
    for i in range(len(prof) - 1):
        for j in range(m):
            j2 = (j + 1) % m
            if out[j][1] < 0.05 and out[j2][1] < 0.05:
                continue
            f.append((i * m + j, (i + 1) * m + j, (i + 1) * m + j2, i * m + j2))
    case = Geo(v, f, "metal", 50)
    if case.normals()[0][len(f) // 2][2] * (case.v[list(f[len(f) // 2])].mean(0)[2] - 0.12) < 0:
        case.f = [q[::-1] for q in case.f]
    g.append(case)
    for y, sg in ((0.212, 1), (-0.212, -1)):
        g.append(plate(inset2(out, -0.006), 0.022, 0.004, mat="chrome").xf(T(0, y + 0.011, 0), R("x", 90)))
        for x, z in ((-0.12, 0.072), (0.12, 0.072), (-0.122, 0.138), (0.122, 0.138)):
            g.append(bolt(0.010, None, "metal").xf(T(x, y + sg * 0.011, z), R("x", -90 * sg)))
    # drive snout, pulleys and belt
    g.append(lathe([(0.055, 0), (0.045, 0.03), (0.036, 0.05)], 12, "metal", caps=no).xf(T(0, 0.222, 0.125), R("x", -90)))
    for z, r in ((0.125, 0.068), (-0.10, 0.082)):
        g.append(lathe([(r * 1.1, 0), (r * 1.1, 0.008), (r, 0.010), (r, 0.080), (r * 1.1, 0.082), (r * 1.1, 0.090), (r * 0.72, 0.090), (r * 0.62, 0.070),
                        (r * 0.28, 0.10), (0, 0.10)], 14, "chrome", caps=no, ang=40).xf(T(0, 0.27, z), R("x", -90)))
    g.append(sweep(hull_belt([(0, 0.125, 0.071), (0, -0.10, 0.085)], 0.315), [(-0.033, -0.004), (0.033, -0.004), (0.033, 0.006), (-0.033, 0.006)], closed=True,
                   mat="rubber", up=(0, 1, 0)))
    # injector hat
    secs = []
    for y, w, z0, z1 in ((0.215, 0.33, 0.250, 0.395), (0.17, 0.33, 0.240, 0.395), (0.05, 0.31, 0.215, 0.385), (-0.10, 0.28, 0.205, 0.350), (-0.17, 0.25, 0.205, 0.300)):
        a = w / 2
        p = [(-a * 0.94, z0), (a * 0.94, z0), (a, lerp(z0, z1, 0.2)), (a, lerp(z0, z1, 0.72)), (a * 0.88, lerp(z0, z1, 0.94)), (a * 0.6, z1), (-a * 0.6, z1),
             (-a * 0.88, lerp(z0, z1, 0.94)), (-a, lerp(z0, z1, 0.72)), (-a, lerp(z0, z1, 0.2))]
        secs.append([(x, y, z) for x, z in p])
    hat = loft(secs, caps=(False, True), mat="chrome", ang=50)
    c = np.array([hat.v[list(q)].mean(0) for q in hat.f])
    fn, _ = hat.normals()
    if ((c - (0, 0, 0.30)) * fn).sum() < 0:
        hat.f = [q[::-1] for q in hat.f]
    g.append(thicken(hat, 0.010, "plastic"))
    for x in (-0.10, 0.0, 0.10):
        g.append(cyl(0.043, 0.008, 12, mat="chrome").filter(lambda c, n: n[2] > -0.5).xf(T(x, 0.165, 0.322), R("x", -72)))
        g.append(rod((x - 0.052, 0.170, 0.322), (x + 0.052, 0.170, 0.322), 0.006, 5, "chrome"))
    g.append(plate(rrect(0.30, 0.15, 0.03, 2), 0.004, 0, mat="plastic").xf(T(0, 0.150, 0.322), R("x", 90)).filter(front))
    g.append(box(0.20, 0.27, 0.03, 0, mat="metal").move(0, -0.02, 0.208))
    # fuel lines
    for x in (-1, 1):
        g.append(cable([(x * 0.10, -0.16, 0.26), (x * 0.19, -0.13, 0.25), (x * 0.20, 0.02, 0.17), (x * 0.17, 0.10, 0.05), (x * 0.16, 0.12, -0.02)], 0.009, 5, 3, "chrome"))
    return join(g)


# --------------------------------------------------------------------------
# steel wheels
# --------------------------------------------------------------------------
def rim_steel(rim, hw, dish, holes=10, mat="rim", cap="chrome", n=28, dome=0.045, cap_r=0.50, name=None):
    """Pressed steel wheel with a dog-dish hub cap."""
    no = (False, False)
    r1 = rim - 0.022
    g = [barrel(rim, hw, dish, 0.022, n, mat)]
    hl = []
    for i in range(holes):
        a = TAU * i / holes
        rr = r1 * 0.80
        da = TAU / holes * 0.20
        hl.append(np.array([((rr + dr) * math.cos(a + q), (rr + dr) * math.sin(a + q)) for q, dr in ((-da, -0.004), (-da * 0.4, -0.017), (da * 0.4, -0.017), (da, -0.004), (da, 0.006), (da * 0.4, 0.017), (-da * 0.4, 0.017), (-da, 0.006))]))
    disc = plate(circle(r1, n), 0.03, 0, hl, mat=mat).filter(lambda c, nn: nn[2] > -0.5 and math.hypot(c[0], c[1]) < r1 * 0.985)
    rr = np.hypot(disc.v[:, 0], disc.v[:, 1])
    disc.v[:, 2] += dish - 0.03 + 0.02 * np.sin(np.clip((rr / r1 - 0.45) / 0.55, 0, 1) * PI) + 0.028 * np.clip(1 - rr / (r1 * 0.6), 0, 1)
    g.append(disc)
    c = r1 * cap_r
    z = dish + 0.006
    g.append(lathe([(c * 1.04, z), (c * 1.06, z + 0.012), (c * 0.96, z + 0.020), (c * 0.74, z + dome * 0.78), (c * 0.40, z + dome * 1.05), (c * 0.36, z + dome * 0.92),
                    (0, z + dome * 1.02)], 20, cap, caps=no, ang=35, wear=0.4))
    return join(g)


def stepvan_horn(r=0.10, ln=0.24, mat="plastic"):
    """Chime loudspeaker, mouth towards +Y, centred on its bracket at the origin."""
    no = (False, False)
    p = [(r * 0.34, -ln * 0.52), (r * 0.36, -ln * 0.16), (r * 0.22, -ln * 0.12), (r * 0.50, ln * 0.26), (r * 1.0, ln * 0.48), (r * 0.93, ln * 0.48), (r * 0.44, ln * 0.24), (0, ln * 0.02)]
    g = lathe(p, 14, mat, caps=(True, False), ang=50, wear=0.4)
    bulb = lathe([(r * 0.26, ln * 0.10), (r * 0.12, ln * 0.27), (0, ln * 0.28)], 8, "metal", caps=no)
    return join(g, bulb).xf(R("x", -90))


def bone(ln=0.42, r=0.028, mat="accent"):
    """A thigh bone along +Z, centred."""
    h = ln / 2
    g = [lathe([(r * 1.4, -h), (r * 0.85, -h * 0.6), (r * 0.85, h * 0.6), (r * 1.4, h)], 8, mat, ang=180, caps=(False, False))]
    for z in (-h, h):
        for x in (-1, 1):
            g.append(ball(r * 1.55, 7, 5, mat).move(x * r * 1.15, 0, z + np.sign(z) * r * 0.5))
    return join(g)


def wheel_well(y, z, r, x0, x1, zlow, n=12, mat="plastic"):
    """Inner wing: curved sheet over the wheel plus the wall behind it, right-hand side."""
    a0 = math.asin(max(-1.0, min(1.0, (zlow - z) / r)))
    a = np.linspace(a0, PI - a0, n + 1)
    c = [(y + r * math.cos(t), z + r * math.sin(t)) for t in a]
    v = [(x1, *q) for q in c] + [(x0, *q) for q in c]
    f = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
    ri = r * 0.62
    ci = [(y + ri * math.cos(t), max(zlow, z + ri * math.sin(t))) for t in a]
    o = len(v)
    v += [(x0, *q) for q in ci]
    f += [(n + 1 + i, n + 2 + i, o + i + 1, o + i) for i in range(n)]
    g = Geo(v, f, mat, 60, 0.0)
    fn, _ = g.normals()
    mid = np.array((x1, y, z))
    ok = np.array([((mid - g.v[list(q)].mean(0)) @ nn) > 0 for q, nn in zip(g.f, fn)])
    g.f = [q if t else q[::-1] for q, t in zip(g.f, ok)]
    bk = g.copy()
    bk.f = [q[::-1] for q in g.f]
    bk.v = bk.v + np.array((-0.008, 0, 0.0)) + 0.008 * unit(bk.v - np.array((0, y, z))) * (0, 1, 1)
    return join(g, bk)


def drip(ref, how, a, z0, ln, r, h=0.014, mat="accent", flush=0.012):
    """Thick run of melted something, hanging from height z0 on a surface seen from `how`."""
    tc = (-1.0, -0.72, 0.0, 0.72, 1.0)
    flat, dome = (-0.3, 0.92, 1.0, 0.92, -0.3), (-0.4, 0.66, 1.0, 0.66, -0.4)
    rows = [(-0.030, r * 1.9 + 0.022, flush * 0.6, flat), (0.002, r * 1.45 + 0.012, flush * 0.96, flat), (0.024, r * 1.02, h * 0.95, dome)]
    if ln > 0.08:
        rows.append((ln * 0.58, r * 0.78, h * 1.0, dome))
    rows += [(max(ln, 0.036), r * 1.04, h * 1.35, dome), (max(ln, 0.036) + r * 0.66, r * 0.78, h * 1.2, dome), (max(ln, 0.036) + r * 0.98, r * 0.32, h * 0.55, dome),
             (max(ln, 0.036) + r * 1.04, r * 0.24, -0.004, (1, 1, 1, 1, 1))]
    v, nr = [], []
    for d, w, hh, pr in rows:
        for t, q in zip(tc, pr):
            hit = getattr(ref, how)(a + w * t, z0 - d)
            v.append(hit[0] + hit[1] * (hh * q))
            nr.append(hit[1])
    f = [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(len(rows) - 1) for j in range(4)]
    g = Geo(v, f, mat, 180, 0.2)
    if g.normals()[0][5] @ nr[7] < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def rim_cover(rim, hw, dish, fins=24, mat="chrome", twist=0.16, n=24, nut=True):
    """Full wheel cover with turbine fins, the luxury-car look."""
    no = (False, False)
    z = hw * 0.9
    g = [barrel(rim, hw, dish, 0.02, n, "rim", ringed=True)]
    g.append(lathe([(rim + 0.013, z - 0.012), (rim + 0.013, z + 0.002), (rim + 0.004, z + 0.009), (rim * 0.93, z + 0.004), (rim * 0.895, z - 0.010)], n, mat, caps=no, ang=40, wear=0.4))
    # pleated ring
    rows = [(rim * 0.895, -0.010, 0.0), (rim * 0.80, 0.0, 0.006), (rim * 0.60, 0.010, 0.010), (rim * 0.44, 0.008, 0.004)]
    m = 2 * fins
    v, f = [], []
    for r, dz, amp in rows:
        for i in range(m):
            a = TAU * i / m + twist * (rim * 0.9 - r) / rim * 2
            v.append((r * math.cos(a), r * math.sin(a), z + dz + (amp if i % 2 else -amp)))
    for j in range(len(rows) - 1):
        for i in range(m):
            i2 = (i + 1) % m
            f.append((j * m + i, j * m + i2, (j + 1) * m + i2, (j + 1) * m + i))
    g.append(Geo(v, f, mat, 12, 0.4))
    c = rim * 0.44
    g.append(lathe([(c, z + 0.002), (c * 0.98, z + 0.022), (c * 0.86, z + 0.028), (c * 0.80, z + 0.022), (c * 0.55, z + 0.036), (0, z + 0.044)], 18, mat, caps=no, ang=40, wear=0.4))
    if nut:
        g.append(hexnut(0.030, 0.030, "metal").move(z=z + 0.036))
    return join(g)


def spear(h=0.15, r=0.008, head=0.055, mat="metal", n=5):
    """Wrought-iron upright with a spear point, foot on z = 0."""
    no = (False, False)
    if n < 5:
        return lathe([(r, 0), (r, h - head), (r * 2.1, h - head * 0.52), (0, h)], n, mat, caps=no, ang=35)
    return lathe([(r, 0), (r, h - head), (r * 1.9, h - head + 0.002), (r * 1.9, h - head + 0.008), (r * 0.9, h - head + 0.012), (r * 2.1, h - head * 0.52), (0, h)], n, mat, caps=no, ang=35)


def drape(fn, u0, u1, z0, z1, tie, gather, folds=5, n=None, m=6, amp=0.012, mat="accent"):
    """Curtain tied back to one side. fn(u, z) -> (point, normal); u0 is the side it is tied to."""
    n = n or folds * 2
    v, f = [], []
    for j in range(m + 1):
        t = j / m
        z = lerp(z1, z0, t)
        # width shrinks towards the tie and opens a little below it
        if z > tie:
            q = lerp(1.0, gather, float(smoothstep(z1, tie, z)) ** 1.3)
        else:
            q = lerp(gather, gather * 1.7, float(smoothstep(tie, z0, z)))
        for i in range(n + 1):
            u = lerp(u0, lerp(u0, u1, q), i / n)
            p, nr = fn(u, z)
            v.append(p + nr * amp * (1 if i % 2 else -1) * (0.5 + 0.5 * q))
    w = n + 1
    f = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(m) for i in range(n)]
    g = Geo(v, f, mat, 70, 0.1)
    b = g.copy()
    b.f = [q[::-1] for q in b.f]
    return join(g, b)


def rim_wire(rim, hw, dish, spokes=22, n=26, mat="chrome", ears=3):
    """Laced wire wheel with a knock-off spinner."""
    no = (False, False)
    z1 = hw * 0.9
    g = [barrel(rim, hw, dish, 0.018, n, mat, ringed=True)]
    g.append(lathe([(rim + 0.013, z1 - 0.012), (rim + 0.013, z1 + 0.003), (rim + 0.004, z1 + 0.010), (rim - 0.010, z1 + 0.006), (rim - 0.014, z1 - 0.014)], n, mat, caps=no, ang=50, wear=0.3))
    zf, zb = z1 - 0.004, dish - 0.030
    hub = lathe([(0.046, zb - 0.02), (0.052, zb), (0.052, zb + 0.008), (0.034, zb + 0.016), (0.034, zf - 0.018), (0.050, zf - 0.010), (0.050, zf), (0.040, zf + 0.008), (0.040, zf + 0.018)], 14, mat, caps=no, ang=40, wear=0.3)
    g.append(hub)
    for i in range(spokes):
        a = TAU * i / spokes
        for zz, zr, tw, off, rr in ((zf - 0.004, dish + 0.004, 1, 0.0, 0.0031), (zb + 0.004, dish + 0.030, -1, 0.5, 0.0031)):
            for q in (1, -1):
                a0 = a + off * TAU / spokes
                a1 = a0 + q * tw * 0.20 + 0.25 * TAU / spokes
                p0 = (0.050 * math.cos(a0), 0.050 * math.sin(a0), zz)
                p1 = ((rim - 0.024) * math.cos(a1), (rim - 0.024) * math.sin(a1), zr)
                d = np.subtract(p1, p0)
                g.append(lathe([(rr, 0), (rr, float(np.linalg.norm(d)))], 3, mat, caps=no, ang=180, wear=0.0).xf(aim(d, at=p0)))
    # knock-off
    g.append(lathe([(0.044, zf + 0.012), (0.046, zf + 0.024), (0.036, zf + 0.036), (0.020, zf + 0.046), (0, zf + 0.049)], 14, mat, caps=no, ang=50, wear=0.4))
    ear = loft([[(0.020, -0.019, 0.0), (0.020, 0.019, 0.0), (0.020, 0.015, 0.018), (0.020, -0.015, 0.018)], [(0.060, -0.017, 0.002), (0.060, 0.013, 0.002), (0.060, 0.010, 0.015), (0.060, -0.012, 0.015)],
                [(0.098, -0.022, 0.010), (0.098, 0.002, 0.010), (0.098, 0.000, 0.019), (0.098, -0.017, 0.019)]], mat=mat, ang=40)
    for i in range(ears):
        g.append(ear.rot("z", 360 / ears * i + 90).move(z=zf + 0.018))
    return join(g)


def whitewall(c, t0, t1, n=40, mat="accent", h=0.0035):
    """Painted ring on the outer sidewall between two positions of the carcass."""
    p = [c.at(0, t, h) for t in (t0, t1)]
    pr = [(q[0], q[2]) for q in p]
    a, b = np.array(c.at(0, t0 - 0.004, -0.001)), np.array(c.at(0, t1 + 0.004, -0.001))
    pr = [(a[0], a[2])] + pr + [(b[0], b[2])]
    g = lathe(pr, n, mat, caps=(False, False), ang=60, wear=0.0)
    if g.normals()[0][1 * n][2] < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def pleated(w, secs, ribs=14, amp=0.010, mat="accent"):
    """Tuck-and-roll upholstery across the car. secs: closed (y, z) section, counter-clockwise seen from +X."""
    p = ccw(secs)
    k_ = len(p)
    rows = []
    m = ribs * 2
    for i in range(m + 1):
        x = lerp(-w / 2, w / 2, i / m)
        q = inset2(p, amp if i % 2 == 0 else 0.0)
        rows.append([(x, y, z) for y, z in q])
    return loft(rows, mat=mat, ang=60, wear=0.15)


# --------------------------------------------------------------------------
# scrapyard
# --------------------------------------------------------------------------
def spike(r=0.022, h=0.18, mat="metal", n=7, weld=True):
    """Ground-down bar welded on its foot, tip along +Z."""
    no = (False, False)
    g = lathe([(r, -0.01), (r, h * 0.12), (r * 0.14, h * 0.985), (0, h)], n, mat, caps=no, ang=50, wear=0.8)
    return join(g, lathe([(r * 1.7, -0.006), (r * 1.45, r * 0.35), (r * 0.98, r * 0.55)], n, mat, caps=no, ang=60)) if weld else g


def barbed(path, r=0.045, pitch=0.17, wire=0.0045, every=0.13, mat="metal", n=8, closed=False, phase=0.0):
    """Barbed wire wound loosely round a line (r = 0 for a straight strand)."""
    p = k.resample(path, pitch / n)
    t, N, B, _, _ = k.frames(p, closed)
    a = np.arange(len(p)) * TAU / n + phase
    rad = N * np.cos(a)[:, None] + B * np.sin(a)[:, None]
    q = p + rad * r
    g = [tube(q, wire, 3, mat=mat, caps=False, wear=0.2)]
    step = max(1, int(round(every / (max(r, 0.01) * TAU / n + pitch / n))))
    pin = lathe([(wire * 0.7, -0.030), (wire * 0.9, 0), (wire * 0.2, 0.034)], 3, mat, caps=(False, False), ang=180, wear=0.0)
    for i in range(step // 2, len(q) - 1, step):
        d = unit(q[i + 1] - q[i])
        for s in (1, -1):
            g.append(place(pin, q[i], unit(rad[i] + s * 0.8 * np.cross(d, rad[i]) + 0.2 * d)))
    return join(g)


def banner(w, h, mat="fabric", nu=10, nv=5, wave=0.05, seed=1, torn=0.14):
    """Torn flag in the XZ plane, hoisted along x = 0 (z 0..h), flying towards +X; both sides."""
    rnd = random.Random(seed)
    cut = [1 - torn * abs(rnd.gauss(0, 1)) * (1.6 if j % 3 == 1 else 0.7) for j in range(nv + 1)]

    def at(u, v):
        j = min(int(v * nv + 1e-6), nv)
        x = u * w * lerp(1, cut[j], u ** 2)
        a = u * 6.5 - v * 1.1
        return x, wave * math.sin(a) * u ** 0.7, v * h - 0.10 * h * u + 0.03 * h * math.sin(a * 1.3)

    g = grid(lambda u, v: at(u, v), nu, nv, mat, ang=80, wear=0.1)
    b = g.copy()
    b.f = [q[::-1] for q in b.f]
    return join(g, b)


def dents(points):
    """Warp function that knocks dents into sheet metal. points: (centre, radius, depth, direction)."""
    def fn(v):
        v = np.asarray(v, float).copy()
        p = v.copy()
        for c, r, h, d in points:
            q = np.linalg.norm(p - np.asarray(c, float), axis=1) / r
            v += np.outer(h * np.exp(-(q ** 2) * 1.6), unit(d))
        return v

    return fn


def lamp_bucket(r=0.1, dome=0.022, guard=False, n=22, mat="paint"):
    """Free-standing headlamp facing +Z with a domed shell behind it."""
    no = (False, False)
    g = [round_lamp(r, dome, 0.013, n=n, guard=guard),
         lathe([(0, -r * 1.15), (r * 0.45, -r * 1.06), (r * 0.85, -r * 0.70), (r + 0.0145, -r * 0.26), (r + 0.011, -r * 0.2)], n, mat, caps=no, ang=60, wear=0.4)]
    return join(g)
