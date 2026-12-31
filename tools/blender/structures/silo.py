"""Missile silo. All parts share one origin: the axis of the shaft at ground level.

silo_shaft    inside radius 13, floor at -16, the wall leaves the floor in a curve of 6 m; toward +Y the storm drain of the first map joins it
              (inner radius 5, its floor level with this one), this part of it ends at y = 15
silo_rim      ring round the hole, radius 13 to 18, flush with the ground
silo_door_l   the two halves of the lid, tilted open 24 degrees with their straight edges toward the hole: ramps across it
silo_door_r
crane_ring    a crane whose arm holds a ring of 11 m over the middle of the shaft, 20 m up
bunker_mouth  the other end of the tunnel. Its origin is where the pipe ends, like pipe_mouth
"""
import math

import a51
import kit
import parts
import pipes
from a51 import body, curve, linspace, quad, rise, rise_fixed, strip, wallface
from kit import Vector, clamp, lerp, rad

IDS = ["silo_shaft", "silo_rim", "silo_door_l", "silo_door_r", "crane_ring", "bunker_mouth", "lift_plate"]
_set = lambda *no: [(i, (0, 0, 0, 0)) for i in ("silo_shaft", "silo_rim", "silo_door_l", "silo_door_r", "crane_ring") if i not in no]
_hole = [(14.5 * math.sin(rad(a)), 14.5 * math.cos(rad(a))) for a in range(0, 360, 6)]
SHOTS = {
    "silo_shaft": dict(night=True, views=[(205, 58, 44, (0, 0, -8), 26), (0, -4, 11, (0, 0, -12.0), 18), (150, 40, 62, (0, 0, 0), 32)], hole=_hole, also=_set("silo_shaft"),
                       cars=[(-3.4, 4.0, -15.97, 160), (0, -13.0 + 0.02, -7.0, 0, 90, 0)]),
    "silo_rim": dict(night=True, views=[(160, 16, 58, (0, 0, 2), 30), (200, 10, 26, (0, -12, 1), 30)], hole=_hole, also=_set("silo_rim"), cars=[(3, -17, 0.03, 20)]),
    "silo_door_l": dict(night=True, views=[(250, 14, 44, (-20, 0, 2), 30), (60, 16, 46, (-14, 0, 2), 30)], hole=_hole, also=_set("silo_door_l"), cars=[(-24, 1, 2.0, -90, 22, 0)]),
    "silo_door_r": dict(night=True, views=[(110, 14, 44, (20, 0, 2), 30), (300, 16, 46, (14, 0, 2), 30)], hole=_hole, also=_set("silo_door_r"), cars=[(24, 1, 2.0, 90, 22, 0)]),
    "crane_ring": dict(night=True, views=[(130, 7, 62, (0, -4, 10), 28), (180, -20, 30, (0, 0, 20), 28)], hole=_hole, also=_set("crane_ring"), cars=[(6, -24, 0, 20)]),
    "bunker_mouth": dict(night=True, views=[(24, 7, 46, (0, 2, 7), 28), (180, 3, 14, (0, 2, 4.6), 18), (205, 24, 44, (0, 0, 8), 32)], cars=[(2.0, 12, 0, 170), (-9.0, 8.5, 1.3, 180, 30, 0)]),
    "lift_plate": dict(night=True, views=[(200, 34, 10.5, (0, 0, 0.1), 30), (24, 9, 8.6, (0, 0, 0.5), 32)], ground=None, also=[("silo_shaft", (0, 0, 16.0, 0))], masts=(), cars=[(2.5, -2.4, 0.1, 40, 8, 0)]),
}

RI, FL, RF = 13.0, -16.0, 6.0
N = 96
TOPW = -0.35                    # where the wall of the shaft ends and the rim begins
AXT = FL + pipes.R              # height of the pipe axis
YT = 15.0                       # end of the piece of tunnel that belongs to the shaft


def prof(s):
    """Point (r, z) of the wall s metres up from where the floor begins to curve."""
    L = RF * math.pi / 2
    if s < 0:
        return RI - RF + s, FL
    if s < L:
        g = s / RF
        return RI - RF + RF * math.sin(g), FL + RF - RF * math.cos(g)
    return RI, FL + RF + s - L


def s_of(z):
    L = RF * math.pi / 2
    if z < FL + RF:
        return RF * math.acos(clamp((FL + RF - z) / RF, -1, 1))
    return L + z - (FL + RF)


NG = 23                                                                    # pieces of the curve: 3.9 degrees each
ROWS = [RF * rad(90 * i / NG) for i in range(NG + 1)] + [s_of(z) for z in (-8.35, -6.7, -5.0, -2.7, TOPW)]
I_PATCH, J_PATCH = NG + 3, 7                                                # the patch round the tunnel: rows, columns to each side


def on(s, th, h=0.0):
    """Point on the wall: s up the curve, th radians round from the tunnel, h metres into the shaft."""
    r, z = prof(s)
    n = look(s, th)
    return Vector((r * math.sin(th), r * math.cos(th), z)) + n * h


def look(s, th):
    L = RF * math.pi / 2
    g = clamp(s / RF, 0, math.pi / 2)
    return Vector((-math.sin(g) * math.sin(th), -math.sin(g) * math.cos(th), math.cos(g)))


def pipe_corner(k):
    a = kit.TAU * (k % pipes.N) / pipes.N - math.pi / 2
    return pipes.R * math.cos(a), AXT + pipes.R * math.sin(a)


def crease(k):
    """Where corner k of the pipe comes out of the wall: (x, y, z) and its place on the unrolled wall."""
    x, z = pipe_corner(k)
    z = max(z, FL)
    s = s_of(z)
    r, _ = prof(s)
    y = math.sqrt(max(0.0, r * r - x * x))
    return Vector((x, y, z)), (math.atan2(x, y) * RI, s)


def shaft_wall(g, mats=None):
    th = [kit.TAU * j / N for j in range(N)]
    P = [[on(s, t) for t in th] for s in ROWS]
    gone = lambda i, j: i < I_PATCH and (j < J_PATCH or j >= N - J_PATCH)
    body(g, P, [[p - look(s, t) * 0.5 for p, t in zip(r, th)] for r, s in zip(P, ROWS)], mat="concrete_panel", mats=mats, wrap=True, bottom=False, edges="", close=False, skip=gone,
         panel=(5, 4), uv=lambda p, i, j: (j * kit.TAU / N * RI, ROWS[i]), seed=8, wear=0.0)
    # the patch round the tunnel, unrolled
    du = kit.TAU / N * RI
    U = [du * j for j in range(-J_PATCH, J_PATCH + 1)]
    S = ROWS[:I_PATCH + 1]
    out = [(u, S[0]) for u in U] + [(U[-1], s) for s in S[1:]] + [(u, S[-1]) for u in reversed(U[:-1])] + [(U[0], s) for s in reversed(S[1:-1])]
    hole = [crease(k)[1] for k in range(pipes.N)]
    far = lambda p: min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in hole) > 0.32
    extra = [(u, s) for u in U[1:-1] for s in S[1:-1] if not kit.inside((u, s), hole) and far((u, s))]
    P2, T = kit.triangulate(out, [hole], None, extra=extra)
    with g.part(b=0.4):
        for t in T:
            q = [P2[i] for i in t]
            m = (sum(a for a, _ in q) / 3, sum(b for _, b in q) / 3)
            g.face([on(b, a / RI) for a, b in q], (mats(0, 0) if mats else "concrete_panel"), q, out=look(m[1], m[0] / RI), smooth=True)


def tunnel_stub(g, mat="concrete_dirty"):
    n = pipes.N
    C = [crease(k)[0] for k in range(n)]
    with g.part(b=0.5):
        for k in range(n):
            q = (k + 1) % n
            for i in range(4):
                a, b = i / 4, (i + 1) / 4
                p = lambda e, t: Vector((C[e].x, lerp(C[e].y, YT, t), C[e].z))
                u0, u1 = kit.TAU * k / n * pipes.R, kit.TAU * (k + 1) / n * pipes.R
                f = [p(k, a), p(k, b), p(q, b), p(q, a)]
                m = (f[0] + f[2]) / 2
                g.face(f, mat, [(u0, f[0].y), (u0, f[1].y), (u1, f[2].y), (u1, f[3].y)], smooth=True, out=(-m.x, 0, AXT - m.z))


def shaft():
    s = a51.Thing("silo_shaft", seed=531, reach=7.0, rise=0.6, rays=36, ground=None, grime=0.3)
    v, c = s.v, s.c
    for g in (v, c):
        shaft_wall(g, None)
        tunnel_stub(g)
        rr = [0.0, 3.0, 5.2, RI - RF]
        for a, b in zip(rr, rr[1:]):
            with g.part():
                for j in range(N):
                    t0, t1 = kit.TAU * j / N, kit.TAU * (j + 1) / N
                    q = [(a * math.sin(t0), a * math.cos(t0), FL), (b * math.sin(t0), b * math.cos(t0), FL), (b * math.sin(t1), b * math.cos(t1), FL), (a * math.sin(t1), a * math.cos(t1), FL)]
                    g.face(q, "metal_grate" if b < 6 else "concrete_dirty", [(p[0], p[1]) for p in q], out=(0, 0, 1))
    print("RIDE silo_shaft floor %.1f, curve R %.1f, pieces %.2f deg up and %.2f deg round, tunnel axis %.2f, crease y %.2f to %.2f" % (
        FL, RF, 90 / NG, 360 / N, AXT, min(crease(k)[0].y for k in range(pipes.N)), max(crease(k)[0].y for k in range(pipes.N))))
    if not a51.GREY:
        dress_shaft(s)
    return s


def dress_shaft(s):
    v = s.v
    K = a51.Skin([[on(q, kit.TAU * j / N) for j in range(N)] for q in ROWS], wrap=True, flip=True)
    i_ = lambda z: a51.height_at([(prof(q)[1], i) for i, q in enumerate(ROWS)][NG:], z)          # row of a height on the upright part
    K.patch(v, "hazard", i_(-1.30), i_(-0.62), 0, N, 0.008)
    K.patch(v, "edge_white", i_(-9.42), i_(-9.22), 6, N - 6, 0.010)
    K.patch(v, "edge_white", i_(-1.52), i_(-1.38), 0, N, 0.010)
    for k in range(28):                                                        # cold light all round, half way down
        j = 7.5 + 3 * k
        K.patch(v, "iron_dark", i_(-8.18), i_(-6.86), j - 0.32, j + 0.32, 0.008)
        K.patch(v, "lamp_cool", i_(-8.08), i_(-6.96), j - 0.20, j + 0.20, 0.014)
    K.mark(v, "level_1", i_(-5.0), i_(-3.2), 46.45, 49.55)
    K.mark(v, "level_2", i_(-8.2), i_(-6.84), 46.86, 49.14)
    K.mark(v, "level_3", 9, 13.4, 45.8, 50.2)
    # the way out of the shaft and into the tunnel
    H = [crease(k)[1] for k in range(pipes.N) if crease(k)[0].z > FL + 0.5]
    k0 = next(i for i in range(len(H)) if abs(H[i][0] - H[i - 1][0]) + abs(H[i][1] - H[i - 1][1]) > 2.0)
    H = H[k0:] + H[:k0]
    mid = s_of(AXT)
    A, B, run = [], [], [0.0]
    for u, q in H:
        d = Vector((u, q - mid)).normalized()
        A.append(on(q + d.y * 0.10, (u + d.x * 0.10) / RI, 0.016))
        B.append(on(q + d.y * 0.72, (u + d.x * 0.72) / RI, 0.016))
        if len(A) > 1:
            run.append(run[-1] + (B[-1] - B[-2]).length)
    with v.part(b=0.5):
        for i in range(len(A) - 1):
            v.face([A[i], B[i], B[i + 1], A[i + 1]], "hazard", [(0, run[i]), (0.62, run[i]), (0.62, run[i + 1]), (0, run[i + 1])], out=-(A[i] + A[i + 1]) * Vector((1, 1, 0)), smooth=True)
    # floor: where the beam comes out
    z = FL + 0.006
    a51.floor_ring(v, "alien_glow", 2.86, 3.10, z, 48)
    a51.floor_ring(v, "hazard", 4.75, 5.35, z, 48)
    for k in range(12):
        a51.floor_ring(v, "alien_dim", 3.35, 4.5, z, 1, 30 * k - 1.6, 30 * k + 1.6)
    for a in (0, 180):
        a51.ring_mark(v, "under_missile", 5.62, 6.62, z, a, 18)
    for a in (90, 180, 270):
        s.lamp((8.6 * math.sin(rad(a)), 8.6 * math.cos(rad(a)), -7.3), (-math.sin(rad(a)), -math.cos(rad(a)), -0.4), "cool")
    s.lamp((0, 0, FL + 1.6), (0, 0, 1), "green")


# ------------------------------------------------------------------------------------------------- where the beam comes from

def lift_plate():
    """Steel plate on the floor of the silo, 6.8 m across and 0.2 m high; one drives over it. The lamp in the middle lies under a grating,
    the collision goes straight across."""
    s = a51.Thing("lift_plate", seed=537, reach=0.6, rise=0.12, rays=30, grime=0.25)
    v, c = s.v, s.c
    N_, T = 40, 0.20
    foot = [(3.40, -0.02), (2.80, 0.175), (2.72, T)]
    A = [kit.TAU * i / N_ for i in range(N_)]
    at = lambda r, a, z: (r * math.sin(a), r * math.cos(a), z)
    rim = [[at(r, a, z) for a in A] for r, z in foot]
    c.face(rim[-1], out=(0, 0, 1))
    c.face(rim[0], out=(0, 0, -1))
    for lo, hi in zip(rim, rim[1:]):
        for i in range(N_):
            k = (i + 1) % N_
            c.face([lo[i], lo[k], hi[k], hi[i]], out=(lo[i][0] + lo[k][0], lo[i][1] + lo[k][1], 0.5))
    print("RIDE lift_plate radius %.2f, height %.2f, way up %.1f deg" % (foot[0][0], T, math.degrees(math.atan2(foot[1][1] - foot[0][1], foot[0][0] - foot[1][0]))))
    if a51.GREY:
        for i in range(2):
            for j in range(N_):
                k = (j + 1) % N_
                v.face([rim[i][j], rim[i][k], rim[i + 1][k], rim[i + 1][j]], "metal_grey", out=(rim[i][j][0], rim[i][j][1], 0.5))
        v.face(rim[-1], "metal_grey", out=(0, 0, 1))
        return s
    # the way up, striped
    L = math.hypot(foot[1][0] - foot[0][0], foot[1][1] - foot[0][1])
    w = 13 * 1.6 / N_                                                          # thirteen repeats of the stripes go round
    with v.part(b=0.5):
        for j in range(N_):
            k = (j + 1) % N_
            v.face([rim[0][j], rim[0][k], rim[1][k], rim[1][j]], "hazard", [(j * w, 0), ((j + 1) * w, 0), ((j + 1) * w, L), (j * w, L)], out=(rim[0][j][0], rim[0][j][1], 0.5), smooth=True, wear=0.25)
            v.face([rim[1][j], rim[1][k], rim[2][k], rim[2][j]], "metal_grey", out=(rim[0][j][0], rim[0][j][1], 0.5), smooth=True, wear=1.0)
    a51.floor_ring(v, "metal_grey", 2.60, 2.72, T, N_)
    # sixteen green lamps in a black channel
    a51.floor_ring(v, "iron_dark", 2.18, 2.60, T, N_)
    for k in range(16):
        a51.floor_ring(v, "alien_glow", 2.25, 2.53, T + 0.005, 2, 22.5 * k + 2.6, 22.5 * k + 19.9)
    # tread plate with louvres on two sides, writing on the other two
    R0, R1 = 1.14, 2.18
    slots = [(1.32, 1.42), (1.54, 1.64), (1.76, 1.86), (1.98, 2.08)]
    side = 3                                                                    # steps of the ring to each side of the louvres
    vent = {q % N_ for m in (N_ // 4, 3 * N_ // 4) for q in range(m - side, m + side)}
    uv = lambda p: (p[0], p[1])
    for j in range(N_):
        a0, a1 = A[j], A[j] + kit.TAU / N_
        cuts = [(R0, R1)]
        if j in vent:
            e = [R0] + [r for q in slots for r in q] + [R1]
            cuts = list(zip(e[::2], e[1::2]))
            for r0, r1 in slots:
                f = lambda r, a, z: at(r, a, z)
                v.face([f(r0, a0, T - 0.09), f(r0, a1, T - 0.09), f(r1, a1, T - 0.09), f(r1, a0, T - 0.09)], "alien_dim", out=(0, 0, 1))
                v.face([f(r1, a0, T - 0.09), f(r1, a1, T - 0.09), f(r1, a1, T), f(r1, a0, T)], "iron_dark", out=(-math.sin(a0), -math.cos(a0), 0))
                v.face([f(r0, a0, T - 0.09), f(r0, a1, T - 0.09), f(r0, a1, T), f(r0, a0, T)], "iron_dark", out=(math.sin(a0), math.cos(a0), 0))
        for r0, r1 in cuts:
            q = [at(r0, a0, T), at(r1, a0, T), at(r1, a1, T), at(r0, a1, T)]
            v.face(q, "metal_plate", [uv(p) for p in q], out=(0, 0, 1), wear=0.5 if j in vent else 0.1)
    for m in (N_ // 4, 3 * N_ // 4):                                            # ends of the louvres
        for j, sg in ((m - side, 1), (m + side, -1)):
            a = A[j]
            for r0, r1 in slots:
                v.face([at(r0, a, T - 0.09), at(r1, a, T - 0.09), at(r1, a, T), at(r0, a, T)], "iron_dark", out=(sg * math.cos(a), -sg * math.sin(a), 0))
    for a in (0, 180):
        a51.ring_mark(v, "going_up", 1.24, 2.08, T + 0.005, a, 14)
    # the lamp in the middle, under a grating
    a51.floor_ring(v, "metal_grey", 0.98, R0, T, N_)
    with v.part(b=0.4):
        for j in range(N_):
            k = (j + 1) % N_
            v.face([at(0.98, A[j], 0.07), at(0.98, A[k], 0.07), at(0.98, A[k], T), at(0.98, A[j], T)], "iron_dark", out=(-math.sin(A[j]), -math.cos(A[j]), 0), smooth=True)
    v.face([at(0.98, A[j], 0.07) for j in range(0, N_, 2)], "alien_glow", out=(0, 0, 1))
    for k in range(10):                                                        # radial bars
        a = kit.TAU * (k + 0.5) / 10
        d, q = Vector((math.sin(a), math.cos(a), 0)), Vector((math.cos(a), -math.sin(a), 0)) * 0.028
        p0, p1 = d * 0.17, d * 1.0
        up, dn = Vector((0, 0, T - 0.002)), Vector((0, 0, T - 0.07))
        v.face([p0 - q + up, p1 - q + up, p1 + q + up, p0 + q + up], "metal_grey", out=(0, 0, 1), wear=0.8)
        for g_ in (-1, 1):
            v.face([p0 + q * g_ + dn, p1 + q * g_ + dn, p1 + q * g_ + up, p0 + q * g_ + up], "metal_grey", out=q * g_, wear=0.3)
    for r in (0.42, 0.70):
        a51.floor_ring(v, "metal_grey", r - 0.025, r + 0.025, T - 0.004, 20)
    v.cyl(0.2, 0.1, (0, 0, T - 0.1), 10, "iron_dark")
    a51.floor_mark(v, "emblem_y", 0.30, (0, 0, T), 0.0, 0.004)
    for k in range(8):                                                         # bolts
        a = kit.TAU * (k + 0.5) / 8
        with v.at(*at(2.66, a, T)):
            v.cyl(0.038, 0.016, (0, 0, 0), 6, "metal_grey", wear=0.9)
    return s


# ------------------------------------------------------------------------------------------------- the rim

RO = 18.0


def rim_line():
    """(r, z) from the wall of the shaft over the edge to where the ring dips under the ground."""
    e = 0.25
    out = [(RI, TOPW), (RI, 0.03 - e)] + [(RI + e - e * math.cos(rad(q)), 0.03 - e + e * math.sin(rad(q))) for q in (22.5, 45, 67.5, 90)]
    out += [(14.6, 0.03), (16.5, 0.03)] + [(16.5 + 1.5 * t, a51.dip(1.5 * (1 - t)) + 0.01 * (1 - t)) for t in (1 / 3, 2 / 3, 1.0)]
    return out


def rim():
    s = a51.Thing("silo_rim", seed=533, reach=2.5, rise=0.4, rays=24, grime=0.25)
    v, c = s.v, s.c
    L = rim_line()
    for g in (v, c):
        P = [[Vector((r * math.sin(t), r * math.cos(t), z)) for t in a51.ring(N)] for r, z in L]
        body(g, P, [[p - Vector((0, 0, 1)) for p in r] for r in P], mat="concrete", wrap=True, bottom=False, edges="", panel=(3, 8), uv=lambda p, i, j: (p.x, p.y), wear=lambda i, j: 0.7 if 1 <= i <= 4 else 0.0)
        if g is c:
            for (r0, z0), (r1, z1) in (((RO, L[-1][1]), (RO, -0.6)), ((RO, -0.6), (RI, -0.6)), ((RI, -0.6), (RI, TOPW))):
                for t0, t1 in zip(a51.ring(N), a51.ring(N)[1:] + [kit.TAU]):
                    c.face([(r0 * math.sin(t0), r0 * math.cos(t0), z0), (r1 * math.sin(t0), r1 * math.cos(t0), z1), (r1 * math.sin(t1), r1 * math.cos(t1), z1), (r0 * math.sin(t1), r0 * math.cos(t1), z0)])
    if a51.GREY:
        return s
    z = 0.036
    a51.floor_ring(v, "hazard_big", 13.28, 14.5, z, N)
    a51.floor_ring(v, "edge_white", 14.72, 14.92, z, N)
    for q in (0, 180):
        a51.ring_mark(v, "not_under_lid", 15.2, 16.3, z, q, 16)
        for d in (-36, -24, 24, 36):
            t = rad(q + d)
            a51.disc_lamp(v, (15.75 * math.sin(t), 15.75 * math.cos(t), 0.03), (0, 0, 1), 0.17, "lamp_sodium", "iron_dark", 8, 0.02)
    return s


# ------------------------------------------------------------------------------------------------- the doors

LIPX, LIPH, DOORA, HALFW = 13.6, 6.3, 24.0, 13.0
DLINE = rise(LIPH, DOORA, 10.0, 0.0, step=1.7)
DU = DLINE[-1][0]


def door_grid():
    """Points of the left door from its toe to the lip, with the flanks: P[i][j], j from -Y to +Y."""
    main = linspace(-HALFW, HALFW, 13)
    rows = []
    for u, z, a, _ in DLINE:
        d = a51.dip(u)
        F = rise_fixed(z, 62.0, 6.0, 0.0, 16, 2, 0) if z > 1e-4 else [(0.0, 0.0, 0.0)] * 19
        U = F[-1][0]
        fl = []
        for q, h, _ in F:
            k = h / z if z > 1e-4 else 1.0
            fl.append((U - q, h + d * k + min(d, a51.dip(q)) * (1 - k)))
        x = -LIPX - (DU - u)
        rows.append([Vector((x, -HALFW - o, h)) for o, h in fl[:-1]] + [Vector((x, y, z + d)) for y in main] + [Vector((x, HALFW + o, h)) for o, h in reversed(fl[:-1])])
    t = Vector((math.cos(rad(DOORA)), 0, math.sin(rad(DOORA))))
    n = Vector((-math.sin(rad(DOORA)), 0, math.cos(rad(DOORA))))
    for a, b in a51.nose(0.25, 4)[1:]:              # the lip is rounded: a car that is pressed down must not catch it
        k = [clamp((abs(p.y) - HALFW) / 0.6) for p in rows[len(DLINE) - 1]]
        rows.append([p + (t * a + n * b) * (1 - q) + Vector((a * math.cos(rad(DOORA)) * 1.0, 0, 0)) * q * 0.4 for p, q in zip(rows[len(DLINE) - 1], k)])
    return rows, len(fl) - 1, len(main)


def door(right):
    s = a51.Thing("silo_door_r" if right else "silo_door_l", seed=535 + right, reach=4.0, rise=0.8, rays=30, grime=0.45)
    v, c = s.v, s.c
    m = -1.0 if right else 1.0
    P, nf, nm = door_grid()
    P = [[Vector((p.x * m, p.y, p.z)) for p in r] for r in P]
    for g in (v, c):
        body(g, P, [[Vector((p.x, p.y, -0.5)) for p in r] for r in P], mat="concrete_panel", bottom=g is c, edges="uUvV" if g is c else "U", panel=(5, 6), rows=1 if g is c else 3,
             uv=lambda p, i, j: (p.y, abs(p.x)), side="concrete", seed=12)
    print("RIDE %s lip at x %.2f (%.2f with the rounding), z %.2f, toe x %.2f, flanks to y %.2f" % (s.name, LIPX, max(-abs(p.x) for p in P[-1]), LIPH, DU + LIPX, max(p.y for r in P for p in r)))
    if not a51.GREY:
        dress_door(s, P, nf, nm, m)
    return s


def dress_door(s, P, nf, nm, m):
    """The lid lies on its back: a half disc of steel, its straight edge toward the hole."""
    v = s.v
    K = a51.Skin(P, flip=m < 0)
    IL = len(DLINE) - 1
    S = [DLINE[IL][3] - q[3] for q in DLINE]                                   # way to the lip
    fi = lambda d: a51.height_at([(S[i], float(i)) for i in range(IL, -1, -1)], d)
    dist = lambda i: a51.height_at([(float(k), q) for k, q in enumerate(S)], i)
    J = lambda y: nf + (y + HALFW) / (2 * HALFW) * (nm - 1)
    hw = lambda R: ((lambda i: J(math.sqrt(max(0.0, R * R - dist(i) ** 2)))), (lambda i: J(-math.sqrt(max(0.0, R * R - dist(i) ** 2)))))
    R = HALFW - 0.05
    rows = sorted({fi(d) for d in S if d < R} | {fi(R * math.cos(rad(a))) for a in (8, 16, 24, 32, 41, 50, 60, 70, 80)} | {fi(R)})
    hi, lo = hw(R)
    K.patch(v, "mil_green", 0, 0, lo, hi, 0.006, rows=rows)
    arc = lambda r, n=36, e=0.0: [K.at(fi(r * math.cos(rad(a))), J(r * math.sin(rad(a)))) for a in linspace(-90 + e, 90 - e, n + 1)]
    nor = lambda r, n=36, e=0.0: [K.nor(fi(r * math.cos(rad(a))), J(r * math.sin(rad(a)))) for a in linspace(-90 + e, 90 - e, n + 1)]
    strip(v, arc(R - 0.45, e=2), nor(R - 0.45, e=2), 0.9, "hazard_big", lift=0.012)
    strip(v, arc(R - 1.12, e=2), nor(R - 1.12, e=2), 0.2, "edge_white", lift=0.014)
    for y in (-8.667, -4.333, 4.333, 8.667):                                   # stiffeners
        d1 = math.sqrt((R - 1.3) ** 2 - y * y)
        L = K.col(J(y), fi(d1), fi(0.95))
        strip(v, *L, 0.16, "iron_dark", lift=0.012)
    for r in (4.5, 8.5):
        strip(v, arc(r, 24, 7), nor(r, 24, 7), 0.16, "iron_dark", lift=0.012)
    K.patch(v, "hazard_big", fi(0.80), IL, J(-HALFW), J(HALFW), 0.016)
    K.patch(v, "edge_white", fi(1.02), fi(0.84), J(-HALFW), J(HALFW), 0.016)
    K.mark(v, "side_down", fi(7.9), fi(5.4), J(-7.3), J(7.3), "+i", 0.020)
    # the wall under the lip: what lifted it, a warning, light for the hole
    x = P[-1][nf + 6].x
    n = (m, 0)
    a51.wall_mark(v, "not_under_lid", 11.5, (x, 0, 4.75), n)
    for y in (-8.2, 8.2):
        v.box(0.5, 1.6, 0.9, (x, y, 0.45), "metal_grey", c=0.04)
        v.cyl(0.26, 3.1, (x, y, 0.8), 10, "mil_green", caps=False)
        v.cyl(0.13, 2.0, (x, y, 3.9), 8, "steel", caps=False)
        v.box(0.4, 0.9, 0.5, (x, y, 5.75), "metal_grey", c=0.03)
    for y in (-4.1, 0.0, 4.1):
        a51.caged_lamp(v, (x, y, 3.3), n, "lamp_warm", 0.2)
    a51.bulbs(v, [Vector((x, y, 5.72)) for y in (-12.4, 12.4)], [Vector((m, 0, 0))] * 2, 0.16, "beacon_red")
    s.lamp((x + m * 1.0, 0, 3.4), (m, 0, -0.5), "warm")
    print("lid R %.2f, text %.2f m high" % (R, 2.0))


# ------------------------------------------------------------------------------------------------- the crane

CR, CT, CH, MY = 5.5, 0.55, 20.0, -19.0        # inner radius of the ring, half its thickness, height, where the mast stands


def crane():
    s = a51.Thing("crane_ring", seed=541, reach=3.5, rise=0.8, rays=30, grime=0.4)
    v, c, vc = s.v, s.c, s.vc
    for g in ((v, c) if a51.GREY else (c,)):
        g.torus(CR + CT, CT, (0, 0, CH), 48, 8, "metal_yellow_rust")
        a51.box(g, (-1.3, MY - 1.3, -0.3), (1.3, MY + 1.3, CH - 1.0), "metal_yellow_rust")
        a51.box(g, (-0.9, MY - 7.0, CH - 1.0), (0.9, -CR - CT, CH + 1.0), "metal_yellow_rust")
        a51.box(g, (-3.2, MY - 3.2, -0.5), (3.2, MY + 3.2, 0.7), "concrete")
        a51.box(g, (-1.6, MY - 7.6, CH - 2.2), (1.6, MY - 4.6, CH + 0.6), "concrete")
    if not a51.GREY:
        dress_crane(s)
    return s


def dress_crane(s):
    v = s.v
    Y, D = "metal_yellow_rust", "iron_dark"
    # ring: black and yellow by turns, small lamps underneath
    n, m = 48, 8
    R = [[Vector(((CR + CT + CT * math.cos(kit.TAU * k / m)) * math.sin(kit.TAU * j / n), (CR + CT + CT * math.cos(kit.TAU * k / m)) * math.cos(kit.TAU * j / n), CH + CT * math.sin(kit.TAU * k / m)))
          for j in range(n)] for k in range(m)]
    with v.part(b=0.5):
        for k in range(m):
            for j in range(n):
                q = (j + 1) % n
                c = Vector(((CR + CT) * math.sin(kit.TAU * (j + 0.5) / n), (CR + CT) * math.cos(kit.TAU * (j + 0.5) / n), CH))
                f = [R[k][j], R[k][q], R[(k + 1) % m][q], R[(k + 1) % m][j]]
                v.face(f, "paint_black" if j // 3 % 2 else "paint_yellow", smooth=True, out=(f[0] + f[2]) / 2 - c, wear=0.3)
    P, N_ = [], []
    for j in range(16):
        t = rad(22.5 * j + 11.25)
        d = Vector((math.sin(t), math.cos(t), 0))
        P.append(d * (CR + CT) + Vector((0, 0, CH - CT * 0.98)))
        N_.append(Vector((0, 0, -1)))
    a51.bulbs(v, P, N_, 0.15, "lamp_flood")
    # mast, arm, what balances it
    top = CH - 1.0
    a51.lattice(v, (0, MY, 0.6), (0, MY, top), 2.3, 2.3, 4, 8, 0.14, Y, web=0.9, x=True)
    v.box(2.6, 2.6, 0.36, (0, MY, top - 0.16), D, c=0.04)
    v.cyl(1.15, 0.5, (0, MY, top - 0.2), 16, "metal_grey")
    a51.lattice(v, (0, MY - 7.0, CH), (0, -CR - CT - 0.3, CH), 1.72, 1.72, 4, 9, 0.11, Y, web=0.9)
    for y, w in ((-CR - CT - 0.35, 0.3), (MY, 2.2)):
        v.box(1.9, w, 2.0, (0, y, CH), "metal_grey", c=0.03)
    for sg in (-1, 1):                                                         # two arms take hold of the ring
        a, b = Vector((sg * 0.75, -CR - CT - 0.9, CH)), Vector((sg * 2.6, -5.35, CH))
        v.bar(a, b, 0.4, 0.5, Y, caps=False)
    v.box(3.1, 2.9, 2.7, (0, MY - 6.1, CH - 0.8), "concrete", c=0.08)
    for sg in (-1, 1):
        v.box(0.02, 2.9, 0.5, (sg * 1.56, MY - 6.1, CH - 1.7), "hazard")
    v.box(3.12, 0.02, 0.5, (0, MY - 7.56, CH - 1.7), "hazard")
    # somebody is up there and has the kettle on
    z = 15.0
    for y in (-0.6, 0.7):                                                      # its beams, right through the mast
        v.bar((-1.22, MY + y, z - 0.11), (1.22, MY + y, z - 0.11), 0.14, 0.12, D)
    v.box(1.9, 1.9, 0.12, (0, MY + 0.06, z), D)
    v.box(1.9, 1.9, 0.12, (0, MY + 0.06, z + 2.5), "mil_green")
    v.box(1.82, 1.82, 0.9, (0, MY + 0.06, z + 0.5), "mil_green")
    for x in (-0.88, 0.88):
        for y in (-0.88, 0.88):
            v.box(0.08, 0.08, 1.6, (x, MY + 0.06 + y, z + 1.7), D)
    v.box(1.66, 1.66, 1.35, (0, MY + 0.06, z + 1.66), "lamp_warm")
    v.box(0.34, 0.30, 0.42, (-0.3, MY + 0.86, z + 1.2), D)                     # hat and shoulders
    v.box(0.22, 0.28, 0.24, (-0.3, MY + 0.88, z + 1.55), D)
    parts.ladder(v, (0.0, MY - 1.18, 0.7), (0.0, MY - 1.18, z), 0.42, (0, -1, 0), pitch=0.6, r=0.02, mat="metal_grey", every=6.0)
    # the way out is up
    for y in (10.1, 11.9):
        v.bar((-1.2, MY + 1.24, y), (1.2, MY + 1.24, y), 0.12, 0.18, D)
    for x in (-0.9, 0.9):
        v.bar((x, MY + 1.38, 9.42), (x, MY + 1.38, 9.80), 0.06, 0.05, D, caps=False)
    v.box(2.5, 0.10, 2.5, (0, MY + 1.36, 11.0), D)
    a51.wall_mark(v, "exit_up", 2.3, (0, MY + 1.42, 11.0), (0, 1))
    with v.facing((0, MY + 1.42, 9.35), (0, 1)):
        v.box(2.5, 0.06, 0.12, (0, -0.02, 0.1), "lamp_sodium")
    # foot
    v.box(6.4, 6.4, 1.2, (0, MY, 0.1), "concrete", c=0.10, step=2.2)
    for sg in (-1, 1):
        for (w, d, x, y) in ((6.2, 0.02, 0, sg * 3.21), (0.02, 6.2, sg * 3.21, 0)):
            v.box(w, d, 0.42, (x, MY + y, 0.36), "hazard")
    for x in (-1.15, 1.15):
        for y in (-1.15, 1.15):
            v.box(0.6, 0.6, 0.14, (x, MY + y, 0.74), D)
    v.rod((0, MY, CH + 0.8), (0, MY, CH + 2.6), 0.07, 6, "metal_grey")
    a51.beacon(v, (0, MY, CH + 2.6), 0.2)
    a51.beacon(v, (0, MY - 7.2, CH + 0.54), 0.16)
    a51.flood_head(v, (0, -CR - CT - 1.2, CH - 1.15), (0, 0.17, -1), 0.9, 0.7)
    s.lamp((0, -CR - CT - 1.1, CH - 1.7), (0, 0.17, -1), "flood")
    s.lamp((0, MY, CH + 3.6), (0, 0, -1), "red")


# ------------------------------------------------------------------------------------------------- the way in

BH, BA, BW, BY = 10.6, 55.0, 12.0, 2.2         # height and slope of the bank, half width, where its upper edge is
BLINE = rise(BH, BA, 8.0, 0.0, step=1.2)       # from the toe (u = 0) to the upper edge
BTOE = BY + BLINE[-1][0]
BACK = -5.0


def bank(y):
    """Height of the bank over a place in front of its upper edge."""
    return a51.height_at(BLINE, BTOE - y) + a51.dip(max(0.0, BTOE - y))


def mhalf(y):
    """Half width of the flat floor of the mouth."""
    t = clamp(y / BTOE)
    return 6.4 * t * t * (1.6 - 0.6 * t)


YC = BY + (BH - 2 * pipes.R - 0.02) / math.tan(rad(BA))            # here the crown of the pipe comes out of the bank


def msection(y, k_side=48, k_floor=8):
    """Points of the mouth at y from the left edge over the floor to the right edge, with the way out of the concrete."""
    w, R, e = mhalf(y), pipes.R, pipes.lift(min(y, 1.5)) - 0.105 * kit.smooth(BTOE - 1.5, BTOE, y)
    top = math.pi if y <= YC + 1e-6 else math.acos(clamp((R - (bank(y) - e)) / R, -1, 1))
    out = []
    for k in range(k_side, 0, -1):
        f = top * k / k_side
        out.append((Vector((-w - R * math.sin(f), y, R - R * math.cos(f) + e)), Vector((-math.sin(f), 0, -math.cos(f))), -w - R * f))
    for k in range(k_floor + 1):
        x = lerp(-w, w, k / k_floor)
        out.append((Vector((x, y, e)), Vector((0, 0, -1)), x))
    for k in range(1, k_side + 1):
        f = top * k / k_side
        out.append((Vector((w + R * math.sin(f), y, R - R * math.cos(f) + e)), Vector((math.sin(f), 0, -math.cos(f))), w + R * f))
    return out


def mouth_rows():
    """Where the mouth is cut into sections: through the closed part and then with the pieces of the bank."""
    yo = [BTOE - p[0] for p in reversed(BLINE)]
    return linspace(0, YC, 4), [YC] + [y for y in yo if YC + 0.15 < y < BTOE - 0.02] + [BTOE]


def mouth():
    s = a51.Thing("bunker_mouth", seed=543, reach=4.0, rise=0.8, rays=30, grime=0.45)
    v, c, vc = s.v, s.c, s.vc
    yc, yo = mouth_rows()
    z1 = BH + a51.UP
    SC, SO = [msection(y) for y in yc], [msection(y) for y in yo]
    for g in (v, c):
        with g.part(b=0.4):
            for S, shut in ((SC, True), (SO, False)):
                for a, b in zip(S, S[1:]):
                    n = len(a)
                    for k in range(n if shut else n - 1):
                        q = (k + 1) % n
                        f = [a[k][0], b[k][0], b[q][0], a[q][0]]
                        uv = [(a[k][2], f[0].y), (b[k][2], f[1].y), (b[q][2], f[2].y), (a[q][2], f[3].y)] if q else [(0, f[0].y), (0, f[1].y), (0.3, f[2].y), (0.3, f[3].y)]
                        quad(g, f, "concrete_dirty", uv, smooth=True, out=-(a[k][1] + a[q][1]))
        # the bank: over the crown in one piece, further down to the left and right of the mouth
        run = lambda y: a51.height_at([(p[0], p[3]) for p in BLINE], BTOE - y)
        yb = [BY, YC]
        P = [[Vector((x, y, bank(y))) for x in linspace(-BW, BW, 9)] for y in yb]
        body(g, P, [[p - Vector((0, 0, 1)) for p in r] for r in P], mat="concrete_panel", bottom=False, edges="", uv=lambda p, i, j: (p.x, run(yb[i])), wear=lambda i, j: 0.6 if i == 0 else 0.0)
        for sg, e in ((-1, 0), (1, -1)):
            P = [[Vector((sg * lerp(min(abs(r[e][0].x), BW - 0.2), BW, t), y, bank(y) if y < BTOE else -a51.DOWN)) for t in (0, 0.33, 0.67, 1.0)] for y, r in zip(yo, SO)]
            for q, r in zip(P, SO):
                q[0] = r[e][0].copy()
            body(g, P, [[Vector((p.x, p.y, -0.6)) for p in r] for r in P], mat="concrete_panel", side="concrete", bottom=False, edges="V", rows=1 if g is c else 4, panel=(4, 3),
                 uv=lambda p, i, j: (p.x, run(yo[i])), seed=14)
        # block round the pipe
        r = pipes.R + pipes.T
        ring_ = [(r * math.sin(rad(q)), pipes.R + r * math.cos(rad(q))) for q in linspace(0, 360, 49)[:-1]]
        wallface(g, [(-BW, -0.6), (BW, -0.6), (BW, z1), (-BW, z1)], [ring_], lambda x, z: (x, BACK, z), "concrete", 2.4, (0, -1, 0))
        ysb = linspace(BACK, BY, 4)
        for y0, y1 in zip(ysb + [BY], ysb[1:] + [YC]):
            for sg in (-1, 1):
                zs = [0.0, 1.0] if g is c else linspace(0, 1, 5)
                h0, h1 = (z1, z1) if y1 <= BY else (z1, bank(YC))
                for ta, tb in zip(zs, zs[1:]):
                    g.face([(sg * BW, y0, lerp(-0.6, h0, ta)), (sg * BW, y1, lerp(-0.6, h1, ta)), (sg * BW, y1, lerp(-0.6, h1, tb)), (sg * BW, y0, lerp(-0.6, h0, tb))], "concrete", out=(sg, 0, 0))
        for y0, y1 in zip(ysb, ysb[1:]):
            xs = linspace(-BW, BW, 9)
            for xa, xb in zip(xs, xs[1:]):
                g.face([(xa, y0, z1), (xb, y0, z1), (xb, y1, z1), (xa, y1, z1)], "concrete_panel", out=(0, 0, 1), wear=0.1)
    print("RIDE bunker_mouth bank %.1f high at %.0f deg, toe y %.2f, floor half width there %.2f, crown comes out at y %.2f" % (BH, BA, BTOE, mhalf(BTOE), YC))
    if not a51.GREY:
        dress_mouth(s, SO, yo)
    return s


def dress_mouth(s, SO, yo):
    v = s.v
    R = [BY] + list(yo)
    K = a51.Skin([[Vector((x, y, bank(y))) for x in (-BW, BW)] for y in R], flip=True)
    J = lambda x: (x + BW) / (2 * BW)
    edge = [0.0, 0.0] + [abs(r[0][0].x) for r in SO[1:]]                       # half width of the hole in each row
    half = lambda i: a51.height_at([(float(k), q) for k, q in enumerate(edge)], i)
    hz = lambda i: a51.height_at([(float(k), bank(y)) for k, y in enumerate(R)], i)
    last = len(R) - 2
    rows = [1 + k / 2 for k in range(0, 2 * (last - 1) + 1)]
    for sg in (-1, 1):
        # two leaves of steel, swung out of the way and flat against the bank
        wl = lambda i: 4.6 * math.sqrt(max(0.0, 1 - ((hz(i) - 5.0) / 4.9) ** 2))
        rr = [i for i in rows if 0.15 < hz(i) < 9.85]
        a, b = (lambda i: J(sg * (half(i) + 0.75))), (lambda i: J(sg * min(BW - 0.25, half(i) + 0.75 + wl(i))))
        K.patch(v, "mil_green", 0, 0, a, b, 0.010, rows=rr)
        c, d = (lambda i: J(sg * min(BW - 0.25, half(i) + 0.75 + wl(i)))), (lambda i: J(sg * max(half(i) + 0.75, min(BW - 0.25, half(i) + 0.75 + wl(i)) - 0.32)))
        K.patch(v, "hazard", 0, 0, c, d, 0.014, rows=rr)
        for h in (2.4, 5.0, 7.6):
            i = next(q for q in linspace(1, last, 400) if hz(q) <= h)
            K.patch(v, "iron_dark", i - 0.06, i + 0.06, J(sg * (half(i) + 0.95)), J(sg * (min(BW - 0.25, half(i) + 0.75 + wl(i)) - 0.4)), 0.014)
        # frame round the mouth
        K.patch(v, "metal_grey", 0, 0, lambda i: J(sg * half(i)), lambda i: J(sg * (half(i) + 0.62)), 0.012, rows=[i for i in rows if i >= 1])
        K.patch(v, "edge_white", 0, 0, lambda i: J(sg * (half(i) + 0.05)), lambda i: J(sg * (half(i) + 0.25)), 0.018, rows=[i for i in rows if i >= 1])
        i1 = next(q for q in linspace(1, last, 400) if hz(q) <= 6.35)
        i2 = next(q for q in linspace(1, last, 400) if hz(q) <= 3.85)
        x = half((i1 + i2) / 2) + 2.85
        K.mark(v, "emblem", i1, i2, J(sg * x - 1.5), J(sg * x + 1.5), "-i", 0.020)
        # light
        i = next(q for q in linspace(0, last, 400) if hz(q) <= 9.55)
        p, n = K.at(i, J(sg * 8.4)), K.nor(i, J(sg * 8.4))
        a51.disc_lamp(v, p, n, 0.34, "lamp_warm", "iron_dark", 10, 0.03)
        s.lamp(p + n * 1.1, (0, 0.6, -1), "warm")
        a51.bulbs(v, [Vector((sg * (BW - 0.3), BY - 0.3, BH + a51.UP))], [Vector((0, 0, 1))], 0.14, "beacon_red")
    K.patch(v, "metal_grey", 1 - 0.5, 1.0, J(-1.1), J(1.1), 0.012)
    K.patch(v, "hazard", 0.03, 0.42, 0, 1, 0.012)
    z = BH + a51.UP + 0.006
    v.face([(-BW, BY - 0.7, z), (BW, BY - 0.7, z), (BW, BY, z), (-BW, BY, z)], "hazard_big", [(0, 0), (24, 0), (24, 0.7), (0, 0.7)], out=(0, 0, 1))
    for x in (-7.0, 7.0):                                                      # air for whoever is down there
        v.face([(x - 1.3, -3.4, z), (x + 1.3, -3.4, z), (x + 1.3, -0.8, z), (x - 1.3, -0.8, z)], "metal_grate", out=(0, 0, 1))
        a51.disc_lamp(v, (x, 0.2, z - 0.006), (0, 0, 1), 0.16, "beacon_red", "iron_dark", 8, 0.02)
    # to be read on the way in
    e = msection(8.0)[52][0].z
    a51.floor_mark(v, "born_in_bunker", 8.0, (0, 11.1, e), 180.0, 0.008)
    for sg in (-1, 1):
        L = [(Vector((sg * (mhalf(y) + 0.15), y, msection(y)[52][0].z)), Vector((0, 0, 1))) for y in linspace(0.4, BTOE - 0.2, 14)]
        strip(v, [q for q, _ in L], [n for _, n in L], 0.22, "edge_yellow", lift=0.010)


def BUILD(i):
    return {"silo_shaft": shaft, "silo_rim": rim, "silo_door_l": lambda: door(False), "silo_door_r": lambda: door(True), "crane_ring": crane, "bunker_mouth": mouth, "lift_plate": lift_plate}[i]()
