"""Pieces for the motorway that was never finished: the frames that carry it, its broken ends and the sign above it. The deck itself
is swept by the map script. Its section, which everything here continues: road at z = 0 between x -5 and 5, parapets 0.5 m wide and
0.85 m high outside of that, slab 0.4 m thick, two box girders 1.6 m wide and 1.1 m deep below it at x = -2.8 and 2.8.

flyover_pier    origin in the middle of the underside of the girders, everything hangs down from there
flyover_break   origin in the middle of the road surface at the clean cut, the ragged end reaches to +Y
gantry_sign     origin on the road surface, feet on the parapets"""
import math
import random

import kit
import parts
from kit import Matrix, Vector, clamp, cuts, fbm, frame, lerp, linspace, rect

IDS = ["flyover_pier", "flyover_pier_b", "flyover_break", "flyover_break_b", "gantry_sign"]


def deck(z, y0, y1):
    """Stand-in for the swept deck, for the pictures only."""
    def f(g):
        g.box(10.0, y1 - y0, 0.07, (0, (y0 + y1) / 2, z - 0.07), "asphalt", base=True, step=1.5)
        g.box(11.0, y1 - y0, 0.33, (0, (y0 + y1) / 2, z - 0.4), "concrete", base=True, step=1.5)
        for q in (-1, 1):
            g.box(0.5, y1 - y0, 0.85, (q * 5.25, (y0 + y1) / 2, z), "concrete", base=True, step=1.5)
            g.box(1.6, y1 - y0, 1.12, (q * 2.8, (y0 + y1) / 2, z - 1.5), "concrete", base=True, step=1.5)
    return f


SHOTS = {
    "flyover_pier": dict(views=[(32, 4, 19, (0, 0, -4.6), 32), (-158, 9, 16, (0, 0, -3.6), 32)], cars=[(-1.2, 1.5, -9.0, 12)], ground=-9.0, stage=deck(1.5, -16, 9)),
    "flyover_pier_b": dict(views=[(28, 4, 19, (0, 0, -4.6), 32), (-150, 9, 16, (0, 0, -3.6), 32)], cars=[(1.4, 1.5, -9.0, -12)], ground=-9.0, stage=deck(1.5, -16, 9)),
    "flyover_break": dict(views=[(158, 24, 11.5, (0, 0.6, -0.3), 32), (30, -9, 10.5, (0, 0.2, -1.0), 32)], cars=[(-1.6, -3.2, 0, 4)], ground=-9.0, stage=deck(0.0, -20, 0)),
    "gantry_sign": dict(views=[(200, 6, 21, (0, 0, 5.0), 32), (-28, 10, 21, (0, 0, 5.2), 32)], cars=[(-1.6, -3.4, 0, 3)], ground=-9.0, stage=deck(0.0, -40, 40)),
    "flyover_break_b": dict(views=[(-158, 24, 11.5, (0, 0.6, -0.3), 32), (-30, -9, 10.5, (0, 0.2, -1.0), 32)], cars=[(1.6, -3.2, 0, -4)], ground=-9.0, stage=deck(0.0, -20, 0)),
}


# ---------------------------------------------------------------- concrete that lost its corners

def member(v, a, b, L, hits=(), mat="concrete", core="concrete_dirty", c=0.05, step=0.6, across=0.6, cover=0.055, seed=1, caps=(True, True)):
    """Rectangular concrete member standing on the local origin, a wide along x, b along y, L high. hits = places where a corner
    broke away down to the steel: (sign of x, sign of y, height, half length, depth, seed). step, across = size of the faces along
    and across it: rain marks need a quarter of a metre."""
    rng = random.Random(seed)
    bad = {(h[0], h[1]) for h in hits}
    fine = (0.0, 0.08, 0.18, 0.3)

    def side(h, q0, q1):
        """Places along a side from -h to h, close together next to a broken corner."""
        lo = [-h + c + f for f in (fine if q0 else fine[:1])]
        hi = [h - c - f for f in (fine if q1 else fine[:1])][::-1]
        return lo[:-1] + cuts(lo[-1], hi[0], across) + hi[1:]
    A, B = a / 2, b / 2
    ring = [(A, y) for y in side(B, (1, -1) in bad, (1, 1) in bad)]
    ring += [(-x, B) for x in side(A, (1, 1) in bad, (-1, 1) in bad)]
    ring += [(-A, -y) for y in side(B, (-1, 1) in bad, (-1, -1) in bad)]
    ring += [(x, -B) for x in side(A, (-1, -1) in bad, (1, -1) in bad)]
    zs = [z for z in cuts(0, L, step) if not any(abs(z - h[2]) < h[3] * 1.08 for h in hits)]
    for h in hits:
        zs += [z for z in linspace(h[2] - h[3] * 1.04, h[2] + h[3] * 1.04, max(5, int(h[3] * 2.1 / 0.12)) + 1) if 0 <= z <= L]
    zs = sorted(set([0.0, L] + zs))
    zs = [z for i, z in enumerate(zs) if i == 0 or z - zs[i - 1] > 1e-4]
    jit = {(k, i): rng.uniform(-1, 1) for k in range(len(zs)) for i in range(len(ring))}
    wob = [rng.uniform(0.72, 1.12) for _ in zs]

    def move(p, k, i):
        x, y = p
        off = 0.0
        for sx, sy, z0, rz, dep, sd in hits:
            t = abs(zs[k] - z0) / rz
            if t >= 1:
                continue
            D = dep * (1 - t ** 2.4) ** 0.55 * (wob[k] + 0.25 * fbm((zs[k] * 3.1, sd, 0), 1.0, 2, sd))
            n = (-sx / math.sqrt(2), -sy / math.sqrt(2))
            u = (x - sx * A) * n[0] + (y - sy * B) * n[1]
            if u < D:
                e = D - u + 0.022 * jit[(k, i)] * min(1.0, D * 8)
                if e > 0:
                    x, y, off = x + n[0] * e, y + n[1] * e, max(off, e)
        return x, y, off
    G = [[move(p, k, i) for i, p in enumerate(ring)] for k in range(len(zs))]
    m = len(ring)
    with v.part(uvrand=True):
        for k in range(len(zs) - 1):
            for i in range(m):
                j = (i + 1) % m
                q = [(G[k][i], zs[k]), (G[k][j], zs[k]), (G[k + 1][j], zs[k + 1]), (G[k + 1][i], zs[k + 1])]
                raw = sum(1 for p, _ in q if p[2] > 0.008)
                pts = [(p[0], p[1], z) for p, z in q]
                o = (sum(p[0] for p in pts) / A, sum(p[1] for p in pts) / B, 0)
                edge = ring[i][0] != ring[j][0] and ring[i][1] != ring[j][1]
                if raw:
                    w = [0.9 if 0.0 < p[2] < 0.05 else 0.35 for p, _ in q]
                    v.face(pts[:3], core, wear=w[:3], out=o)
                    v.face([pts[0], pts[2], pts[3]], core, wear=[w[0], w[2], w[3]], out=o)
                else:
                    v.face(pts, mat, wear=0.8 if edge else 0.0, out=o, grain=(0, 0, 1))
        for on, k, z in ((caps[0], 0, 0.0), (caps[1], -1, L)):
            if on:
                v.face([(p[0], p[1], z) for p in G[k]], mat, out=(0, 0, 1 if z else -1))
    # the steel under it
    e = cover + 0.02
    for sx, sy, z0, rz, dep, sd in hits:
        r2 = random.Random(sd)
        bars = [(sx * (A - e), sy * (B - e))]
        if dep > 0.2:
            bars += [(sx * (A - e), sy * (B - e - 0.2)), (sx * (A - e - 0.2), sy * (B - e))]
        for x, y in bars:
            bow = r2.uniform(0.0, 0.035)
            v.tube([(x, y, max(0.02, z0 - rz)), (x + sx * bow, y + sy * bow, clamp(z0 + r2.uniform(-0.2, 0.2) * rz, 0.1, L - 0.1)), (x, y, min(L - 0.02, z0 + rz))], 0.016, 5, "metal_rust", caps=False)
        for z in cuts(z0 - rz * 0.85, z0 + rz * 0.85, 0.26):
            if r2.random() < 0.12 or not 0.08 < z < L - 0.08:
                continue
            z += r2.uniform(-0.03, 0.03)
            x, y = sx * (A - cover), sy * (B - cover)
            v.tube([(sx * (A - 0.5), y, z), (x - sx * 0.03, y, z), (x, y - sy * 0.03, z), (x, sy * (B - 0.5), z)], 0.008, 4, "metal_rust", caps=False)


def band(v, a, b, z, h=0.03, out=0.004, c=0.05, dirt=0.5):
    """Mark of the joint between two lifts of shuttering."""
    A, B = a / 2 + out, b / 2 + out
    p = [(A, -B + c), (A, B - c), (A - c, B), (-A + c, B), (-A, B - c), (-A, -B + c), (-A + c, -B), (A - c, -B)]
    with v.part():
        for i in range(8):
            q, w = p[i], p[(i + 1) % 8]
            v.face([(*q, z), (*w, z), (*w, z + h), (*q, z + h)], "concrete_dirty", out=(q[0] + w[0], q[1] + w[1], 0), dirt=dirt, wear=0.6)


def tie_holes(v, a, b, zs, xs=(-0.36, 0.36), r=0.024):
    """Holes that the shuttering ties left."""
    for z in zs:
        for n, d, k in (((1, 0), a / 2, 0), ((-1, 0), a / 2, 0), ((0, 1), b / 2, 1), ((0, -1), b / 2, 1)):
            for w in xs:
                p = (n[0] * (d + 0.003) + (w if k else 0), n[1] * (d + 0.003) + (0 if k else w), z)
                with v.facing(p, n), v.part():
                    v.face([(q[0], 0, q[1]) for q in kit.circle(r, 6)], "iron_dark", out=(0, 1, 0), dirt=0.45)


# ---------------------------------------------------------------- frame

def pier(i):
    b_ = i.endswith("_b")
    s = kit.Structure(i, seed=203 if b_ else 201, reach=2.6, rise=0.5, ground=None)
    v, c = s.v, s.c
    rng = v.rng
    TOP, LOW, END = -0.10, -1.40, 5.8
    if b_:
        beam = [(-1, -1, 9.3, 1.05, 0.24, 11), (1, -1, 5.2, 0.55, 0.17, 12), (1, -1, 0.35, 0.5, 0.26, 13), (-1, 1, 11.2, 0.6, 0.2, 14)]
        cols = {-1: {1: [(1, 1, 1.25, 0.8, 0.2, 21)], 3: [(-1, -1, 1.2, 0.6, 0.17, 22)], 4: [(1, -1, 1.1, 0.7, 0.23, 23)]},
                1: {2: [(-1, 1, 1.2, 0.95, 0.25, 24)], 4: [(1, 1, 1.4, 0.45, 0.16, 25)]}}
    else:
        beam = [(-1, -1, 3.1, 0.95, 0.25, 1), (1, -1, 10.2, 0.6, 0.18, 2), (-1, -1, 11.3, 0.45, 0.24, 3), (1, 1, 0.5, 0.7, 0.2, 4)]
        cols = {-1: {1: [(1, -1, 1.2, 0.6, 0.17, 5)], 2: [(1, 1, 1.15, 0.95, 0.26, 6)], 4: [(-1, 1, 1.0, 0.6, 0.2, 7)]},
                1: {2: [(-1, 1, 1.1, 0.85, 0.24, 9)], 3: [(-1, -1, 1.3, 0.55, 0.16, 8)]}}
    # ---------- cap beam, thinner towards its ends
    thin = lambda p: Vector((p.x, p.y, TOP + (p.z - TOP) * lerp(1.0, 0.66, clamp((abs(p.x) - 5.0) / 0.8))))
    with v.warp(thin), v.at(m=Matrix.Translation((-END, 0, (TOP + LOW) / 2)) @ frame((1, 0, 0), (0, 0, 1))):
        member(v, 1.6, TOP - LOW, 2 * END, beam, seed=3 + b_, step=0.24, across=0.45)
    with c.at(0, 0.8, 0, rx=90):
        z = TOP + (LOW - TOP) * 0.66
        c.plate([(-END, TOP), (-END, z), (-5.0, LOW), (5.0, LOW), (END, z), (END, TOP)], 1.6)
    for x in (-3.25, -2.35, 2.35, 3.25):        # what the girders lie on
        v.box(0.62, 0.8, 0.045, (x, 0, TOP - 0.01), "concrete_dirty", base=True, c=0.01, dirt=0.8)
        v.box(0.46, 0.6, 0.05, (x, 0, TOP + 0.032), "rubber", base=True, dirt=0.8)
        v.box(0.5, 0.64, 0.02, (x, 0, TOP + 0.08), "metal_rust", base=True)
    for sg in (-1, 1):
        # ---------- column in five lifts
        zs = linspace(-13.0, LOW + 0.04, 6)
        for k in range(5):
            H = zs[k + 1] - zs[k]
            with v.at(sg * 4.4 + rng.uniform(-0.004, 0.004), rng.uniform(-0.004, 0.004), zs[k]):
                member(v, 1.2, 1.2, H, cols[sg].get(k, ()), seed=k * 7 + sg + 40 * b_, caps=(k == 0, False), step=0.6, across=0.24)
                if k:
                    band(v, 1.2, 1.2, -0.015)
                tie_holes(v, 1.2, 1.2, [q for q in (0.55, H - 0.55) if not any(abs(q - h[2]) < h[3] for h in cols[sg].get(k, ()))])
        c.box(1.2, 1.2, 13.0 + LOW + 0.04, (sg * 4.4, 0, -13.0), base=True)
        for g in (v, c):                        # haunch in the inner corner
            with g.at(sg * 3.8, 0.6, LOW, rx=90):
                pr = [(sg * 0.02, 0.02), (-sg * 0.55, 0.02), (-sg * 0.55, 0.0), (0, -0.55), (sg * 0.02, -0.55)]
                g.plate(pr, 1.2, "concrete", wear=0.7, uvrand=False)
    # ---------- iron rungs up one column, a rain pipe down the other
    sr = -1 if b_ else 1
    gone = {4, 11, 12, 19, 26} if b_ else {2, 9, 17, 18, 23}
    for k in range(31):
        z = LOW - 0.75 - 0.35 * k
        if k in gone:
            continue
        x, q = sr * 5.0, sr * 0.15
        dz = -0.07 if k in (6, 20) else 0.0
        v.tube([(x - q * 0.2, -0.2, z), (x + q, -0.2, z + dz), (x + q, 0.2, z + dz * 0.2), (x - q * 0.2, 0.2, z)], 0.012, 4, "metal_rust", caps=False)
    x, y = -sr * 4.05, -0.95
    v.tube([(x, y, -0.02), (x, y, -4.9)], 0.075, 9, "metal_dark_rust")
    v.tube([(x + 0.02, y, -6.05), (x - sr * 0.22, -0.69, -8.5)], 0.075, 9, "metal_dark_rust")      # leans on the column
    for z in (-1.0, -2.6, -4.6, -6.35):
        q = 0.8 if z > LOW else 0.6
        v.tube([(x + 0.085 * math.cos(t), y + 0.085 * math.sin(t), z) for t in linspace(0, math.tau, 9)[:-1]], 0.014, 4, "metal_rust", closed=True)
        v.box(0.05, abs(y) - q - 0.07, 0.012, (x, -(q + abs(y) - 0.08) / 2, z), "metal_rust")
    # ---------- what people had to say
    if b_:
        with v.at(0.6, 0.804, 0):
            v.sign("jump_coward", 5.6, 1.094, 0, LOW + 0.12, nx=8, nz=2)
        with v.facing((-4.36, -0.604, 0), (0, -1)):
            v.sign("graffiti", 1.08, 0.72, 0, -7.2, nx=2, nz=2)
        with v.facing((-3.796, 0.02, 0), (1, 0)):
            v.sign("get_down", 0.98, 0.88, 0, -5.4, nx=2, nz=2)
    else:
        with v.at(0.35, 0.804, 0):
            v.sign("flyover_date", 6.2, 1.15, 0, LOW + 0.08, nx=8, nz=2)
        with v.facing((1.2, -0.804, 0), (0, -1)):
            v.sign("jump_coward", 5.4, 1.055, 0, LOW + 0.14, nx=8, nz=2)
        with v.facing((4.42, 0.604, 0), (0, 1)):
            v.sign("get_down", 0.98, 0.88, 0, -4.7, nx=2, nz=2)
        with v.facing((-3.796, 0.0, 0), (1, 0)):
            v.sign("graffiti", 1.08, 0.72, 0, -5.75, nx=2, nz=2)
    # ---------- rain and rust
    for x in (-3.25, -2.35, 2.35, 3.25):
        for sg in (-1, 1):
            v.stain((x + rng.uniform(-0.1, 0.1), sg * 0.8, TOP), (0.3, 0.5, rng.uniform(0.7, 1.4)), rng.uniform(0.4, 0.65))
    for k in range(54):                         # runs down the beam
        sg = rng.choice((-1, 1))
        v.stain((rng.uniform(-5.7, 5.7), sg * 0.8, TOP + 0.05), (rng.uniform(0.09, 0.2), 0.3, rng.uniform(0.4, 1.7)), rng.uniform(0.4, 0.85))
    for sg in (-1, 1):
        for k in range(26):                     # and down the columns
            a, d = rng.uniform(-0.55, 0.55), rng.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
            v.stain((sg * 4.4 + d[0] * 0.6 + d[1] * a, d[1] * 0.6 + d[0] * a, LOW + rng.uniform(-0.6, 0.2) - (rng.uniform(0, 5) if k > 16 else 0)),
                    (rng.uniform(0.1, 0.22) if d[1] else 0.3, rng.uniform(0.1, 0.22) if d[0] else 0.3, rng.uniform(1.2, 5.0)), rng.uniform(0.4, 0.85))
        v.stain((sg * END, 0, TOP - 0.5), (0.5, 1.2, 0.5), 0.35)
        for k in range(1, 5):                   # joints
            v.stain((sg * 4.4, 0, -13.0 + 2.328 * k), (0.9, 0.9, 0.12), rng.uniform(0.1, 0.35))
    v.stain((x, y + 0.35, -5.6), (0.4, 0.4, 1.6), 0.5)
    return s


# ---------------------------------------------------------------- broken end

def stump(v, loop, y1, holes=(), y0=-0.3, back=0.012, mat=None, core=None, step=0.2, rows=3, lines=(), seed=1, close=None):
    """Prism along +Y that ends in a break. loop = its section (x, z), counter-clockwise, points close together; y1(x, z) = where it
    breaks. Up to y = 0 it keeps `back` inside the section, because there the swept deck covers it. mat(nx, nz, x, z) and core(x, z)
    name the materials of the outside and of the break. close = y of the wall that ends a hollow."""
    mat = mat or (lambda nx, nz, x, z: "concrete_dirty" if nz < -0.5 else "concrete")
    core = core or (lambda x, z: "concrete_dirty")
    loops = [(kit.ccw(loop), 1)] + [(kit.ccw(h), -1) for h in holes]
    with v.part():
        for lp, sg in loops:
            inn = kit.offset(lp, back * sg) if back else lp
            n = len(lp)
            for i in range(n):
                j = (i + 1) % n
                p, q, pi, qi = lp[i], lp[j], inn[i], inn[j]
                nx, nz = (q[1] - p[1]) * sg, (p[0] - q[0]) * sg
                k = math.hypot(nx, nz)
                m = mat(nx / k, nz / k, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                a, b = y1(*p), y1(*q)
                R = []
                if y0 < 0:
                    R += [[(pi[0], y0, pi[1]), (qi[0], y0, qi[1])], [(pi[0], -0.006, pi[1]), (qi[0], -0.006, qi[1])]]
                R += [[(p[0], a * t, p[1]), (q[0], b * t, q[1])] for t in [r / rows for r in range(rows + 1)]]
                for r in range(len(R) - 1):
                    last = r == len(R) - 2
                    v.face([R[r][0], R[r][1], R[r + 1][1], R[r + 1][0]], m, out=(nx, 0, nz), grain=(0, 1, 0), wear=[0, 0, 0.9, 0.9] if last else 0.0,
                           dirt=1.0 if sg > 0 else 0.55)
        P, T = kit.triangulate(loops[0][0], [h for h, _ in loops[1:]], step, 0.12, seed, lines=lines)
        for t in T:
            c = [sum(P[i][k] for i in t) / 3 for k in (0, 1)]
            v.face([(P[i][0], y1(*P[i]), P[i][1]) for i in t], core(*c), out=(0, 1, 0), wear=0.3)
        if y0 < 0:                              # its other end, inside the deck
            inn = [kit.offset(lp, back * sg) if back else lp for lp, sg in loops]
            P, T = kit.triangulate(inn[0], inn[1:])
            for t in T:
                v.face([(P[i][0], y0, P[i][1]) for i in t], "concrete", out=(0, -1, 0))
    if close is not None:
        for h, _ in loops[1:]:
            v.face([(p[0], close, p[1]) for p in h], "iron_dark", out=(0, 1, 0), dirt=0.4)


def droop(v, p, L, side, drop, up=0.0, r=0.011, seg=5, n=5, mat="metal_rust"):
    """Reinforcing bar out of a break: goes forward, then gives in to its weight and to whoever drove over it. Returns its tip."""
    pts = [Vector((p[0], p[1] - 0.12, p[2]))]
    for k in range(1, seg + 1):
        t = k / seg
        pts.append(Vector((p[0] + side * L * t * t, p[1] + L * t * (1 - 0.32 * drop * t), p[2] + L * (up * t - drop * t * t))))
    v.tube(pts, r, n, mat)
    return pts[-1]


def broken(i):
    b_ = i.endswith("_b")
    m = -1 if b_ else 1
    sd = 47 if b_ else 41
    s = kit.Structure(i, seed=sd, reach=2.2, rise=0.5, ground=None)
    v, c = s.v, s.c
    rng = v.rng
    # ---------- where the road ends: a line with corners, nothing smooth about it
    if b_:
        line = [(-5.5, 0.72), (-5.0, 0.66), (-4.45, 1.12), (-3.9, 1.02), (-3.1, 1.75), (-2.45, 1.92), (-2.2, 1.52), (-1.35, 1.38), (-1.1, 0.86), (0.2, 0.72), (0.55, 0.98),
                (1.5, 1.2), (1.75, 1.66), (2.6, 2.1), (3.35, 1.98), (3.6, 1.5), (4.3, 1.36), (4.65, 0.88), (5.1, 0.6), (5.5, 0.56)]
    else:
        line = [(-5.5, 2.02), (-5.05, 2.1), (-4.5, 1.72), (-4.2, 1.2), (-3.4, 1.06), (-3.15, 0.78), (-2.1, 0.66), (-1.75, 0.92), (-1.0, 1.02), (-0.75, 1.42),
                (0.1, 1.58), (0.35, 1.94), (1.1, 2.14), (1.6, 1.86), (1.85, 1.3), (2.9, 1.12), (3.2, 0.74), (4.2, 0.6), (4.6, 0.92), (5.5, 1.06)]

    def E(x):
        for (xa, ya), (xb, yb) in zip(line, line[1:]):
            if xa <= x <= xb:
                return lerp(ya, yb, (x - xa) / (xb - xa))
        return line[0][1] if x < 0 else line[-1][1]

    def slab(x, z):
        y = E(x) + 0.07 * fbm((x * 2.6, z * 5.0, sd), 1.0, 3, sd) + 0.05 * math.sin(x * 23.0 + sd) * (1 if z < -0.02 else 0.4)
        y += 0.16 * fbm((x * 0.9, 3.0, sd), 1.0, 2, sd + 1) * clamp(-z / 0.4)              # the underside broke somewhere else
        if z > -0.001:
            y -= 0.05 + 0.07 * abs(fbm((x * 1.9, 9.0, sd), 1.0, 2, sd)) + 0.13 * abs(math.sin(x * 41.3 + sd)) ** 1.5      # asphalt crumbled further back
        return clamp(y, 0.42, 2.25)
    xs = sorted(set([round(q[0], 4) for q in line] + [round(q, 4) for q in linspace(-5.5, 5.5, 56)]))
    xs = [x for k, x in enumerate(xs) if k == 0 or x - xs[k - 1] > 0.07 or x == 5.5]
    if xs[-1] - xs[-2] < 0.07:
        del xs[-2]
    TA = -0.07
    loop = [(x, -0.4) for x in xs] + [(5.5, z) for z in (-0.3, -0.18, TA)] + [(x, 0.0) for x in reversed(xs)] + [(-5.5, z) for z in (TA, -0.18, -0.3)]
    stump(v, loop, slab, mat=lambda nx, nz, x, z: "asphalt" if nz > 0.5 and abs(x) < 5.0 else "concrete_dirty" if nz < -0.5 else "concrete",
          core=lambda x, z: "asphalt" if z > TA else "concrete_dirty", step=0.12, rows=5, lines=[[(x, TA) for x in xs[1:-1]]], seed=sd)
    c.box(11.0, 1.0, 0.4, (0, 0.2, -0.2))
    # ---------- parapets
    for sg in (-1, 1):
        root = E(sg * 5.25)
        e0 = root - (0.28 if sg == -m else 0.42)
        lean = 0.55 if sg == -m else 0.2
        f = lambda x, z: max(0.05, e0 - lean * z + 0.10 * fbm((x * 3, z * 3.1, sg), 1.0, 3, sd) + 0.035 * math.sin(z * 31 + x * 17))
        lp = kit.dens(rect(5.0, 0.0, 5.5, 0.85) if sg > 0 else rect(-5.5, 0.0, -5.0, 0.85), 0.14)
        stump(v, lp, f, mat=lambda nx, nz, x, z: "concrete", step=0.13, rows=4, seed=sd + sg)
        for k in range(5):                      # bars along the parapet
            x, z = sg * rng.uniform(5.1, 5.4), [0.14, 0.32, 0.5, 0.66, 0.76][k]
            droop(v, (x, f(x, z), z), rng.uniform(0.5, 1.15), rng.uniform(-0.25, 0.25), rng.uniform(0.15, 0.7), rng.uniform(-0.1, 0.25), 0.009)
        y = e0 + 0.02                           # and what stood in it, on the piece that lost it
        while y < root - 0.05:
            for x in (5.1, 5.4):
                h = rng.uniform(0.12, 0.6)
                v.tube([(sg * x, y, -0.05), (sg * x, y + 0.01, h * 0.55), (sg * (x + rng.uniform(-0.12, 0.12)), y + rng.uniform(0.02, 0.2), h)], 0.008, 4, "metal_rust")
            y += 0.17
    # ---------- box girders, hollow
    for x0 in (-2.8, 2.8):
        lng = x0 * m < 0
        e = (1.62 if lng else 0.72) if not b_ else (1.95 if lng else 0.95)
        f = lambda x, z: clamp(e + 0.32 * fbm((x * 1.2, z * 1.4, x0), 1.0, 2, sd) + 0.10 * fbm((x * 4, z * 4, x0), 1.0, 2, sd) + 0.22 * (z + 0.95) * (1 if lng else -1), 0.3, 2.25)
        out = kit.dens(rect(x0 - 0.8, -1.5, x0 + 0.8, -0.392), 0.2)
        hole = kit.dens(rect(x0 - 0.55, -1.27, x0 + 0.55, -0.6), 0.2)
        stump(v, out, f, [hole], step=0.15, rows=5, seed=sd + 7, close=-0.27)
        for k in range(3):                      # tendons in their ducts
            x = x0 - 0.42 + 0.42 * k
            y = f(x, -1.385)
            v.tube([(x, y - 0.1, -1.385), (x, y + rng.uniform(0.02, 0.09), -1.385)], 0.036, 8, "metal_dark_rust")
            for q in range(4):
                droop(v, (x + 0.016 * (q % 2 * 2 - 1), y + 0.05, -1.385 + 0.016 * (q // 2 * 2 - 1)), rng.uniform(0.3, 0.95), rng.uniform(-0.5, 0.5), rng.uniform(0.3, 0.9), 0.05, 0.0065, 4, 4, "steel" if q == 3 else "metal_rust")
        for k in range(9):                      # corners and webs
            x, z = x0 + (-0.68, 0.68, -0.68, 0.68, -0.68, 0.68, -0.3, 0.05, 0.4)[k], (-1.42, -1.42, -1.1, -1.05, -0.72, -0.78, -0.47, -0.48, -0.47)[k]
            droop(v, (x, f(x, z), z), rng.uniform(0.4, 1.0), rng.uniform(-0.35, 0.35), rng.uniform(0.2, 0.9), 0.0, 0.011, 4)
    # ---------- the piece that did not quite fall
    xc = -0.05 if b_ else 0.35
    W, D = 1.5, 1.25
    ye = max(slab(xc + q, -0.2) for q in (-0.7, -0.35, 0.0, 0.35, 0.7))
    M = Matrix.Translation((xc, ye + 0.12, -0.98)) @ kit.mat_rot(-79, 0, 7 * m) @ kit.mat_rot(0, 0, -9 * m)
    o = [(-W / 2, 0.04), (-0.3, -0.06), (0.25, 0.05), (W / 2, -0.04), (W / 2 - 0.12, 0.5), (W / 2 + 0.05, 0.86), (0.3, D - 0.12), (0.05, D), (-0.45, D - 0.2), (-W / 2 + 0.14, 0.72)]
    if b_:
        o = [(-x, y) for x, y in reversed(o)]
    with v.at(m=M):
        parts.closed_plate(v, o, 0.38, 0.35, None, "asphalt", "concrete_dirty", "concrete_dirty", 3, 0.12, sd, edge=0.22, cap=(0.07, "asphalt"))
        for k in range(6):
            x = -0.55 + 0.22 * k
            droop(v, (x, D - 0.3, -0.14 if k % 2 else -0.3), rng.uniform(0.35, 0.75), rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.4), 0.0, 0.011, 4)
    for k in range(7):
        x = -0.62 + 0.205 * k
        z = -0.13 if k % 2 else -0.31
        a = Vector((xc + x, slab(xc + x, z) - 0.1, z))
        q = M @ Vector((x + 0.03, 0.12, -0.14 if k % 2 else -0.27))
        d = rng.uniform(0.1, 0.24)
        if k == 5:                              # this one let go
            droop(v, (a.x, a.y + 0.1, a.z), 0.7, 0.2, 0.7, 0.0, 0.011)
            continue
        v.tube([a, a + Vector((0, 0.16, 0.0)), Vector((lerp(a.x, q.x, 0.35), max(a.y, q.y) + d, lerp(a.z, q.z, 0.35))), Vector((lerp(a.x, q.x, 0.7), max(a.y, q.y) + d * 0.8, lerp(a.z, q.z, 0.72))), q], 0.011, 5, "metal_rust")
    # ---------- reinforcing bars, two layers
    x = -5.3
    k = 0
    while x < 5.35:
        k += 1
        z = -0.13 if k % 2 else -0.32
        if not xc - 0.72 < x < xc + 0.72 and rng.random() > 0.1:
            L = rng.uniform(0.5, 1.6) if rng.random() < 0.7 else rng.uniform(0.25, 0.5)
            up = z > -0.2 and rng.random() < 0.45           # some still point at where the road was meant to go
            tip = droop(v, (x, slab(x, z), z), L * (0.7 if up else 1.0), rng.uniform(-0.35, 0.35), rng.uniform(0.0, 0.3) if up else rng.uniform(0.25, 0.85),
                        rng.uniform(0.15, 0.6) if up else rng.uniform(-0.15, 0.06), 0.011)
            if rng.random() < 0.12:
                v.chunk(rng.uniform(0.05, 0.1), tip, "concrete_dirty", seed=k + sd)
        x += rng.uniform(0.13, 0.24)
    # bars across, laid bare by the break
    for a, b, z in (((-4.4, -2.0, -0.14), (0.4, 1.9, -0.31), (3.0, 4.6, -0.14)) if not b_ else ((-4.9, -3.6, -0.31), (-1.4, 0.6, -0.14), (2.2, 4.2, -0.31))):
        pts = [(x, min(slab(x, z), slab(clamp(x - 0.15, -5.4, 5.4), z), slab(clamp(x + 0.15, -5.4, 5.4), z)) + rng.uniform(-0.03, 0.05), z + rng.uniform(-0.015, 0.015)) for x in linspace(a, b, 8)]
        v.tube(pts, 0.009, 4, "metal_rust")
    # ---------- cracks that are next in line
    for (ax, ay), (bx, by), am, n in (((-4.9, 0.32), (-1.2, 0.5), 0.10, 14), ((0.4, 0.28), (0.95, 1.7), 0.06, 8), ((2.0, 0.42), (4.9, 0.18), 0.08, 12), ((-2.4, 0.03), (-2.1, 0.55), 0.04, 5)):
        q = [p for p in parts.crack_line((ax * m, ay, 0), (bx * m, by, 0), am, n, sd + n) if p.y < min(slab(p.x, 0.0), slab(p.x - 0.1, 0.0), slab(p.x + 0.1, 0.0)) - 0.03]
        parts.crack(v, q, (0, 0, 1), 0.035, 0.004)
    # loose bits on the last metre
    for k in range(14):
        x = rng.uniform(-4.8, 4.8)
        y = rng.uniform(0.15, 1.0) * (E(x) - 0.2)
        if y > 0.72:
            v.chunk(rng.uniform(0.025, 0.07), (x, y, 0.01), rng.choice(("asphalt", "concrete_dirty")), seed=sd + k * 3)
    for k in range(9):
        v.stain((rng.uniform(-5, 5), rng.uniform(0.3, 1.6), 0.0), (0.35, 0.35, 0.3), rng.uniform(0.15, 0.4))
    for sg in (-1, 1):
        v.stain((sg * 5.0, 0.5, 0.0), (0.14, 2.0, 0.12), 0.5)
    return s


# ---------------------------------------------------------------- overhead sign

def gantry(i):
    """Stands on the parapets, faces -Y (+Z in the game): towards whoever drives in +Y. Clear height 6.6 m."""
    s = kit.Structure(i, seed=211, reach=1.8, rise=0.4, ground=None)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    FOOT, PX = 0.85, 5.25
    T0, T1, TY = 7.72, 8.72, 0.36              # lattice beam: lower and upper chord, half its width
    for sg in (-1, 1):
        x = sg * PX
        # ---------- foot, bolted to the parapet
        v.box(0.47, 0.72, 0.045, (x, 0, FOOT), "metal_rust", base=True, c=0.006)
        for dx in (-0.17, 0.17):
            for dy in (-0.29, 0.29):
                v.bolt((x + dx, dy, FOOT + 0.045), (0, 0, 1), 0.03, 0.05)
        for dy, r in ((0.15, 0), (-0.15, 180)):
            with v.at(x, dy, FOOT + 0.04, rz=r):
                q = [(0.0, 0.0), (0.2, 0.0), (0.2, 0.05), (0.03, 0.42), (0.0, 0.42)]
                for dx in (-0.1, 0.1):
                    with v.at(m=Matrix(((0, 0, 1, dx - 0.008), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))):
                        v.plate(q, 0.016, "metal_rust", uvrand=False)
        # ---------- post
        v.box(0.3, 0.3, T1 + 0.25 - FOOT, (x, 0, FOOT), "metal_grey", base=True, c=0.03, step=0.6)
        c.box(0.3, 0.3, T1 + 0.25 - FOOT, (x, 0, FOOT), base=True)
        v.box(0.34, 0.34, 0.03, (x, 0, T1 + 0.25), "metal_rust", base=True)
        for z in (T0 - 0.05, T1 + 0.02):
            v.box(0.36, 0.86, 0.09, (x, 0, z - 0.045), "metal_rust", base=True)
        v.stain((x, 0, FOOT), (0.4, 0.5, 0.9), 0.5)
        v.stain((x, 0, T0 - 0.3), (0.3, 0.3, 1.4), 0.4)
    # ladder on the left post, from a height at which it is somebody else's problem
    parts.ladder(v, (-PX, 0.2, 3.1), (-PX, 0.2, T1 + 0.1), 0.34, (0, 1, 0), 0.32, gone=(4, 9, 10), fix=(0.05, 0.05))
    v.box(0.3, 0.18, 0.5, (PX, 0.24, 2.0), "metal_grey", base=True, c=0.012)
    v.tube([(PX + 0.08, 0.22, 2.5), (PX + 0.08, 0.2, 5.0), (PX + 0.09, 0.2, T0)], 0.02, 5, "metal_dark_rust")
    # ---------- lattice beam
    n = 10
    X_ = linspace(-PX + 0.15, PX - 0.15, n + 1)
    for z, up in ((T0, (0, 0, 1)), (T1, (0, 0, -1))):
        for y in (-TY, TY):
            v.angle((X_[0], y, z), (X_[-1], y, z), 0.1, 0.012, "metal_grey", up=up, flip=(y > 0) == (z > 8.2), step=1.1)
    for k in range(n):
        a, b = X_[k], X_[k + 1]
        for y in (-TY, TY):
            if (k, y) == (6, TY):               # one has come off
                v.rod((a, y, T0 + 0.04), (a + 0.5, y + 0.2, T0 - 0.75), 0.022, 5, "metal_rust")
                continue
            z0, z1 = (T0, T1) if k % 2 else (T1, T0)
            v.rod((a, y, z0), (b, y, z1), 0.024, 5, "metal_rust", caps=False)
        v.rod((a, -TY if k % 2 else TY, T1), (b, TY if k % 2 else -TY, T1), 0.018, 5, "metal_rust", caps=False)
        v.rod((a, -TY if k % 2 else TY, T0), (b, TY if k % 2 else -TY, T0), 0.018, 5, "metal_rust", caps=False)
        if k:
            for y in (-TY, TY):
                v.rod((a, y, T0), (a, y, T1), 0.02, 5, "metal_rust", caps=False)
            v.rod((a, -TY, T0), (a, TY, T0), 0.02, 5, "metal_rust", caps=False)
            v.rod((a, -TY, T1), (a, TY, T1), 0.02, 5, "metal_rust", caps=False)
    c.box(2 * PX, 2 * TY + 0.1, T1 - T0 + 0.1, (0, 0, (T0 + T1) / 2))
    # ---------- board
    W, H, Z0, Y = 7.2, 3.375, 6.72, -0.62
    curl = lambda u, w: 0.42 * max(0.0, 1 - math.hypot((1 - u) * 5.2, w * 2.9)) ** 1.6        # lower right corner blown forward
    with v.facing((0.15, Y, 0), (0, -1)):
        with v.at(0, 0, Z0):
            parts.plate_sign(v, "interstate", W, H, t=0.012, bend=curl, step=0.42, back="metal_grey")
        with v.at(-2.1, 0, Z0 + H + 0.05, ry=-1.0):
            parts.plate_sign(v, "last_exit", 2.62, 0.614, t=0.01, step=0.6, back="metal_grey")
    c.box(W, 0.16, H, (0.15, Y + 0.05, Z0), base=True)
    for k in range(6):                          # stiffeners, seen from behind
        x = 0.15 - W / 2 + 0.45 + k * (W - 0.9) / 5
        v.channel((x, Y + 0.02, Z0 + 0.12), (x, Y + 0.02, Z0 + H - (0.05 if k != 4 else -0.55)), 0.06, 0.1, 0.01, "metal_rust", up=(1, 0, 0), flip=True, step=1.2)
        for z in (T0 + 0.05, T1 - 0.05):
            v.bar((x, Y + 0.05, z), (x, -TY, z), 0.05, 0.07, "metal_rust")
    v.channel((2.9, Y + 0.02, Z0 + H), (2.9, Y + 0.02, Z0 + H + 0.6), 0.06, 0.1, 0.01, "metal_rust", up=(1, 0, 0), flip=True)
    for z in (Z0 + 0.35, Z0 + H - 0.4):
        v.angle((0.15 - W / 2 + 0.1, Y + 0.02, z), (0.15 + W / 2 - (0.1 if z > 8 else 1.6), Y + 0.02, z), 0.06, 0.008, "metal_rust", step=1.4)
    with v.at(0.4, Y + 0.017, 0):
        v.sign("wrong_way", 4.2, 1.2305, 0, T1 + 0.12, nx=4, nz=2)
    # ---------- lamps that were to light it, from above: below they would hide the lettering from whoever drives up
    top = Z0 + H
    for x, lit in ((-2.93, False), (-0.41, True)):
        v.tube([(x, -TY, T1), (x, Y + 0.15, T1 + 0.3), (x, Y + 0.15, top + 0.02), (x, Y - 0.08, top + 0.2), (x, Y - 1.1, top + 0.27)], 0.028, 6, "metal_rust")
        with v.at(x, Y - 1.16, top + 0.2, rx=-50 if lit else -28, rz=0 if lit else -9):
            v.box(0.62, 0.24, 0.13, (0, 0, 0), "metal_grey", c=0.02)
            v.box(0.54, 0.02, 0.09, (0, 0.121, 0), "lamp_cold" if lit else "plastic_white", faces="xXYzZ")
    v.tube([(2.11, -TY, T1), (2.11, Y + 0.15, T1 + 0.3), (2.11, Y + 0.15, top - 0.25)], 0.028, 6, "metal_rust")       # somebody needed a lamp
    v.tube([(2.11, Y + 0.15, top - 0.25), (2.13, Y + 0.25, top - 0.13), (2.17, Y + 0.32, top - 0.3), (2.15, Y + 0.3, top - 0.62)], 0.011, 4, "rubber")
    for k in range(9):
        v.stain((rng.uniform(-3.3, 3.6), Y, Z0 + rng.uniform(0, H)), (rng.uniform(0.2, 0.7), 0.3, rng.uniform(0.4, 1.2)), rng.uniform(0.12, 0.3))
    return s


def BUILD(i):
    if i.startswith("flyover_pier"):
        return pier(i)
    if i.startswith("flyover_break"):
        return broken(i)
    return gantry(i)
