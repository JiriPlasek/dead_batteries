"""Bar stool that did not get up again. Its dished seat came off and leans on two stumps: a ramp that throws cars lengthways through the
frame, between the upper legs, out at the other end. The snapped rung leads onto a lower leg, which is a rail 45 m long."""
import math

import a51
import kit
import under as u
from kit import Matrix, Vector, lerp, rad

IDS = ["bar_stool"]
# seat: radius, dish, tilt, place where it goes into the floor, thickness
R, DISH, TILT, TOE, THICK = 10.9, 30.0, 15.5, -6.44, 1.95
RIDE = 9.9                                      # the dish ends here
YS = -24.2                                      # middle of the seat
# frame: half the distance between two legs at the feet and at the top, its length, thickness of a leg
Q0, Q1, LEN, LEG = 9.05, 4.75, 45.4, 1.02
LEAN = math.atan((Q0 - Q1) / LEN)               # the two lower legs lie flat on the floor
TURN, FX, FY = 5.4, 2.0, -13.0                  # the frame is turned by this, middle of its feet
SEAT_BOX = (8, 908, 648, 1228)                  # brass plate on the props helper's sheet floor_goods2


def dish(x, y):
    """Height over the middle, square to the seat."""
    return min(x * x + y * y, RIDE * RIDE) / (2 * DISH)


def lie_flat(p, low=0.022, soft=0.06):
    """The dish would go 6 cm under the floor at its low end, and the floor would show in it like a bite out of the seat: there it lies on it."""
    d = p.z - low
    return Vector((p.x, p.y, low + (d if d > soft else 0.0 if d < -soft else (d + soft) ** 2 / (4 * soft))))


def seat_matrix():
    t = rad(TILT)
    zc = -(TOE * math.sin(t) + TOE * TOE / (2 * DISH) * math.cos(t))
    return Matrix.Translation((0, YS, zc)) @ kit.mat_rot(rx=TILT)


def frame_point(x, y, s):
    """Point of the frame: x, y across its axis (legs at +-q, +-q), s metres from the feet along the axis; lying on its two lower legs."""
    h = y + Q0
    Y, Z = s * math.cos(LEAN) + h * math.sin(LEAN), h * math.cos(LEAN) - s * math.sin(LEAN)
    a = rad(TURN)
    return Vector((FX + x * math.cos(a) - Y * math.sin(a), FY + x * math.sin(a) + Y * math.cos(a), Z + LEG))


def q_at(s):
    return lerp(Q0, Q1, s / LEN)


def seat(s):
    g, m = s.v, seat_matrix()
    with g.at(m=m):
        top = dish(0, RIDE)
        back = m.inverted()

        def fit(p):                             # the dish and the bead round it; from there the rim goes into the floor
            q = back @ p
            return lie_flat(p) if q.z >= -0.01 and math.hypot(q.x, q.y) < 10.15 else p

        with g.warp(fit):
            u.disc(g, RIDE, 40, "face", 3.0, dish, step=2.5, lines=(-9.3, -8.3, -7.3, -6.3, -5.4, -4.6))
            u.rim(g, [(9.3, top - THICK - 0.2), (10.2, top - THICK), (10.75, top - THICK + 0.55), (R, top - 1.0), (10.8, top - 0.42), (10.45, top - 0.08), (10.1, top + 0.05), (RIDE, top)], 40, "side", wear=[0, 0.2, 0.6, 0.5, 0.7, 0.8, 0.8, 0.3])
        u.disc(g, 9.3, 40, "raw", 9.0, z=top - THICK - 0.2, down=True, step=6.0, dirt=0.9)
        z = top - THICK - 0.2
        if "floor_goods2" in kit.MATERIALS:
            u.print_of(g, "floor_goods2", SEAT_BOX, 8.0, 4.0, (0.4, 5.4, z), (0, 0, -1), (0, 1, 0), roll=-2.0)
            for x in (-3.4, 4.2):
                for y in (3.8, 7.0):
                    u.screw(g, (x, y, z - 0.01), (0, 0, -1), 0.24)
        u.gum(g, (-7.0, 4.4, z), (0, 0, -1), 0.95, 5)
    # what is left of two legs holds it up at the back, they came out of their holes with a bit of wood
    for sg in (-1, 1):
        a = m @ Vector((sg * 4.9, 4.9, z + 0.3))
        b = Vector((a.x + sg * 0.6, a.y + 1.3, 0.55))
        u.turned(g, a, b, [(LEG, 0.0), (LEG * 0.98, (b - a).length)], 12, "raw")
        u.snapped(g, b, b - a, LEG * 0.98, 0.9, 12, 3 + sg)
    # collision: dish, rim and flat underside, rings no further apart than 4 degrees of the dish
    c = s.c
    A = [math.tau * (i + 0.5) / 32 for i in range(32)]
    prof = [(0.0, 0.0)] + [(r, dish(0, r)) for r in (2.0, 4.0, 6.0, 8.0, RIDE)] + [(10.6, top - 0.15), (R, top - 0.9), (10.3, top - THICK), (0.0, top - THICK - 0.2)]
    with c.at(m=m), c.part():
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for i in range(32):
                p, q = A[i], A[(i + 1) % 32]
                c.face([(r0 * math.cos(p), r0 * math.sin(p), z0), (r1 * math.cos(p), r1 * math.sin(p), z1), (r1 * math.cos(q), r1 * math.sin(q), z1), (r0 * math.cos(q), r0 * math.sin(q), z0)], smooth=True)


def frame(s):
    g = s.v
    leg = [(LEG * k, LEN * t) for t, k in ((0.0, 0.90), (0.10, 0.94), (0.215, 1.0), (0.235, 1.10), (0.25, 1.17), (0.265, 1.10), (0.285, 1.0), (0.45, 1.05), (0.62, 1.0), (0.64, 1.10), (0.655, 1.17), (0.67, 1.10), (0.69, 1.0), (0.985, 0.92), (1.0, 0.86), (1.0, 0.6))]
    e = [0.2, 0, 0, 0.6, 1.0, 0.6, 0, 0.3, 0, 0.6, 1.0, 0.6, 0, 0.3, 0.9, 0.2]
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        a, b = frame_point(sx * Q0, sy * Q0, 0), frame_point(sx * Q1, sy * Q1, LEN)
        u.turned(g, a, b, leg, 14, "raw", off=4.1 * i, wear=e)
        d = (b - a).normalized()
        e_ = a + d * (LEN - 0.05)
        u.turned(g, e_, b + d * 1.7, [(LEG * 0.62, 0.0), (LEG * 0.60, 1.9), (LEG * 0.5, 2.15)], 12, "raw", off=2.0, caps=(False, True))
        if i != 1:                              # rubber feet; the fourth one is still in the bar
            with g.at(m=u.on(a, d)):
                g.lathe([(0.004, -0.45), (LEG * 0.95, -0.42), (LEG * 1.16, -0.2), (LEG * 1.12, 1.6), (LEG * 1.02, 2.1), (LEG * 0.95, 2.12)], 14, "rubber", wear=0.3)
        else:
            u.sawn(_At(g, u.on(a, -d)), kit.circle(LEG * 0.9, 14), 0.0, 1)
        if sy > 0:                              # upper legs: round enough
            s.c.tube([a - d * 0.4, b + d * 1.7], LEG * 1.02, 8)
        else:
            rail(s.c, a - d * (0.4 if i != 1 else 0.0), b + d * 1.7)
    # rungs at the sides are whole, they stand upright now; the lower one is broken in the middle, the upper one is outside
    s1 = 21.1
    for sx in (-1, 1):
        a, b = frame_point(sx * q_at(s1), -q_at(s1), s1), frame_point(sx * q_at(s1), q_at(s1), s1)
        L = (b - a).length
        u.turned(g, a, b, [(0.46, 0.0), (0.66, 1.6), (0.72, L / 2), (0.66, L - 1.6), (0.46, L)], 12, "raw", off=7.0 + sx, wear=[0, 0, 0.8, 0, 0])
        s.c.tube([a, b], 0.7, 6)
    s0 = 15.4
    for sx in (-1, 1):
        a = frame_point(sx * q_at(s0), -q_at(s0), s0)
        b = frame_point(sx * (q_at(s0) - 4.4), -q_at(s0), s0 + 0.5 * sx) - Vector((0, 0, 0.25))
        u.turned(g, a, b, [(0.46, 0.0), (0.66, 1.6), (0.68, (b - a).length)], 12, "raw", off=2.0 + sx)
        u.snapped(g, b, b - a, 0.68, 2.0, 12, 5 + sx)
        s.c.tube([a, b + (b - a).normalized() * 1.0], 0.66, 6)
    for sx in (-1, 1):                          # holes where the upper one was
        a, b = frame_point(sx * q_at(s0), q_at(s0), s0), frame_point(0, q_at(s0), s0)
        d = (b - a).normalized()
        g.cyl(0.5, 0.05, a + d * LEG * 1.0, 10, "room_black", axis=d)


class _At:
    """Lets sawn() draw in a place given as a matrix."""

    def __init__(s, g, m):
        s.g, s.m = g, m

    def _auto(s):
        return s.g.at(m=s.m)

    def face(s, *a, **k):
        s.g.face(*a, **k)


def rail(c, a, b):
    """Collision of a leg that lies on the floor: flat on top, for wheels."""
    d = (b - a).normalized()
    x = Vector((d.y, -d.x, 0)).normalized()
    top = LEG * 2 - 0.05
    sec = [(-1.12, -0.05), (-1.12, 1.25), (-0.85, top), (0.85, top), (1.12, 1.25), (1.12, -0.05)]
    P = [[Vector((p.x, p.y, 0)) + x * w + Vector((0, 0, z)) for w, z in sec] for p in (a, b)]
    with c.part():
        for i in range(6):
            j = (i + 1) % 6
            c.face([P[0][i], P[0][j], P[1][j], P[1][i]], out=x * (sec[i][0] + sec[j][0]) + Vector((0, 0, sec[i][1] + sec[j][1] - 2.0)))
        c.face(P[0], out=-d)
        c.face(P[1], out=d)


def rung(s):
    """The upper rung: one end on the foot of the leg, the other splintered to nothing on the floor."""
    g = s.v
    a, b = frame_point(Q0, -Q0, 0), frame_point(Q1, -Q1, LEN)
    d = Vector((b.x - a.x, b.y - a.y, 0)).normalized()
    top = LEG * 2 - 0.05
    L = a51.dipped(a51.rise(top, 10.0, 14.0, 30.0, step=1.6))
    U = L[-1][0]
    x = Vector((d.y, -d.x, 0))
    at = lambda p, w=0.0, h=0.0: Vector((a.x, a.y, 0)) + d * (p[0] - U) + x * w + Vector((0, 0, p[1] + h))
    P = [[at(p, w) for w in (-0.85, 0.85)] for p in L]
    Q = [[at(p, w * 1.25, -p[1] - 0.12) for w in (-0.85, 0.85)] for p in L]
    a51.body(s.c, P, Q)
    r = 0.68
    pts = [(p, min(r, 0.10 + 0.17 * p[3])) for p in L]
    path = [at(p) - Vector((0, 0, k)) + Vector((0, 0, 0.04)) for p, k in pts]
    N = 12
    with g.part():
        for i in range(len(path) - 1):
            for k in range(N):
                t0, t1 = math.tau * k / N, math.tau * (k + 1) / N
                w0, w1 = max(pts[i][1], 0.55), max(pts[i + 1][1], 0.55)              # splintered: flat and wide, then round
                f = lambda j, t, w: path[j] + x * (math.sin(t) * w) + Vector((0, 0, math.cos(t) * pts[j][1]))
                c0, c1 = u.fold(k / N * 2) * 2.1, u.fold((k + 1) / N * 2) * 2.1
                bd = lambda j: "torn" if L[j][3] < 4.4 + 1.8 * math.sin(k * 2.3) else "raw"
                q = bd(i)
                g.face([f(i, t0, w0), f(i, t1, w0), f(i + 1, t1, w1), f(i + 1, t0, w1)], "floor_wood", [u.wood(q, L[i][3], c0), u.wood(q, L[i][3], c1), u.wood(q, L[i + 1][3], c1), u.wood(q, L[i + 1][3], c0)],
                       out=x * (math.sin(t0) + math.sin(t1)) + Vector((0, 0, math.cos(t0) + math.cos(t1))), smooth=True, wear=0.3 if k in (0, N - 1) else 0.0)
    e = path[-1]
    u.turned(g, e, e + d * 2.6, [(r, 0.0), (0.66, 0.4), (0.46, 0.9), (0.45, 2.4), (0.36, 2.6)], 12, "raw", caps=(False, True))


def ride_report():
    m = seat_matrix()
    a = rad(TILT) + math.atan(RIDE / DISH)
    p = m @ Vector((0, RIDE, dish(0, RIDE)))
    q = m @ Vector((0, TOE, dish(0, TOE)))
    for v in (20, 26, 32, 55):
        vz, vy = v * math.sin(a), v * math.cos(a)
        t = (vz + math.sqrt(vz * vz + 44 * p.z)) / 22
        print("RIDE seat: in at %.1f with %.1f degrees, out at y %.1f z %.1f with %.0f degrees; %d m/s: top %.1f, lands at y %.0f (frame ends at %.0f)" % (
            q.y, TILT + math.degrees(math.atan(TOE / DISH)), p.y, p.z, math.degrees(a), v, p.z + vz * vz / 44, p.y + vy * t, frame_point(0, -Q1, LEN).y))


def BUILD(i):
    s = u.Thing(i, 72)
    seat(s)
    frame(s)
    rung(s)
    ride_report()
    return s


SHOTS = {"bar_stool": dict(shop=True, sun=(-140, 40), views=[(200, 13, 62, (1, -8, 6), 30), (18, 9, 40, (0, 10, 5), 28)], cars=[(0, -29.5, 0.15, 0, 5), (0.4, -4, 11.4, 0, 12), (12.6, -22, 0.6, 11, 7), (7.5, 5, 2.0, 11, 0)])}
