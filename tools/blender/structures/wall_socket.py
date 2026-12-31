"""Double socket on the wall of the shop. One half is burnt, from the other hangs a plug that somebody has pulled half out. Below it a piece of
card catches the sparks: who comes up the wall there is thrown back into the room, over everybody who was behind. The flex runs out over the
floor and stands up in a loop on the way to the wall.

The wall is y = 0, the room lies toward -Y. The game builds the wall itself: flat floor up to y -16, then a cove of radius 16."""
import math

import a51
import kit
import under as u
from box_fort import stick
from kit import Matrix, Vector, clamp, lerp, rad

IDS = ["wall_socket"]
ZC, W, H = 25.9, 9.4, 5.5                   # the plate: height of its middle, size
D0, D1, D2 = 1.0, 2.3, 2.75                 # distance from the wall: front of the wooden block, of the box, of the plate
GANG = 2.32
CX0, CX1, CR = -10.0, 3.6, 12.0             # the card: sides, radius
B0, B1 = -20.0, 40.0                        # it goes on from the cove at 20 degrees before the vertical, and 40 beyond
LANE = (CX0 + CX1) / 2
R = 0.2                                     # flex
RING, YR = 4.9, -32.0                       # the loop
FLEX = "plastic_orange"


def cove(y):
    """Height of the floor at y: the game's cove in front of the wall."""
    return 16.0 - math.sqrt(256.0 - min(16.0, max(0.0, y + 16.0)) ** 2)


def lay(x, y, r=R):
    """Middle of something round that lies on the floor or on the cove."""
    t = math.asin(clamp((y + 16.0) / 16.0))
    return Vector((x, y if t <= 0 else -16.0 + (16.0 - r) * math.sin(t), r if t <= 0 else 16.0 - (16.0 - r) * math.cos(t)))


def soft(pts, cuts=4, closed=False):
    """Soft bends through all points."""
    P = [Vector(p) for p in pts]
    Q, out = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]], []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for k in range(cuts):
            t = k / cuts
            out.append(b * (2 * t ** 3 - 3 * t * t + 1) + (c - a) * 0.5 * (t ** 3 - 2 * t * t + t) + c * (3 * t * t - 2 * t ** 3) + (d - b) * 0.5 * (t ** 3 - t * t))
    return out + [P[-1]]


# ------------------------------------------------------------------------------------------------- the card

def arc(b):
    """(distance from the wall, height) of the card; b = its slope beyond the vertical."""
    k = 16.0 - CR
    return 16.0 - k * math.cos(rad(B0)) - CR * math.cos(rad(b)), 16.0 + k * math.sin(rad(B0)) + CR * math.sin(rad(b))


def guard(s):
    g, c = s.v, s.c
    total = CR * rad(B1 - B0)
    q = kit.random.Random(9)

    def at(x, a, d=0.0):
        b = B0 + math.degrees(a / CR)
        y, z = arc(b)
        d += 0.10 * (1 - kit.smooth(0.0, 1.2, a))                    # its lower end goes under the edge of the lino
        return Vector((x, -(y - d * math.cos(rad(b))), z + d * math.sin(rad(b))))
    out = [(CX0, 0.0), (CX1, 0.0), (CX1 + 0.05, total * 0.5), (CX1 - 0.1, total - 0.35), (CX1 - 0.5, total), (0.4, total - 0.12), (-3.4, total + 0.05), (-7.0, total - 0.1), (CX0 + 0.4, total), (CX0, total - 0.4), (CX0 + 0.08, total * 0.45)]
    burnt = []
    for x, a, r in ((-1.2, 10.9, 0.62), (-3.9, 11.3, 0.34), (-2.7, 9.2, 0.26)):
        burnt.append([(x + r * q.uniform(0.75, 1.2) * math.cos(math.tau * i / 9), a + r * q.uniform(0.75, 1.2) * math.sin(math.tau * i / 9)) for i in range(9)])
        g.stain(at(x, a), r * 2.6 + 0.5, 0.85)
    if not g.iscol:
        uv = lambda x, a: (x + 3.0, a + 1.0)
        a51.wallface(g, out, burnt, lambda x, a: at(x, a), "floor_card", step=1.5, out=(0, -1, 0), uv=uv, smooth=True)
        a51.wallface(g, out, burnt, lambda x, a: at(x, a, 0.07), "floor_card", step=1.5, out=(0, 1, 0), uv=uv, smooth=True, dirt=0.7)
        for loop in [out] + burnt:
            for p, r in zip(kit.dens(kit.ccw(loop), 1.5), kit.dens(kit.ccw(loop), 1.5)[1:] + kit.dens(kit.ccw(loop), 1.5)[:1]):
                o = Vector((r[1] - p[1], 0, p[0] - r[0])) * (1 if loop is out else -1)
                g.face([at(*p), at(*r), at(*r, 0.07), at(*p, 0.07)], "floor_card", out=o, wear=0.4)
        stick(g, lambda x, a: at(x, a), (0, -1, 0.1), "sparks", 9.6, LANE + 0.2, 5.6, roll=1.5, lift=0.035)
        # parcel tape along its lower edge
        for x0, x1, k in ((CX0 - 0.5, LANE + 0.9, 0.0), (LANE - 0.7, CX1 + 0.6, 0.025)):
            P = [[at(x, a) if a >= 0.6 else lino(x, a) for x in kit.linspace(x0, x1, 5)] for a in (-1.25, -0.5, 0.65, 1.7)]
            a51.Skin(P, flip=True).patch(g, "room_tape", 0, 3, 0, 4, 0.045 + k)
        for x, a in ((-9.3, 10.6), (-6.6, 10.9), (3.0, 10.5)):       # used matches keep it off the wall
            p = at(x, a, 0.14)
            w = Vector((x + q.uniform(-0.3, 0.3), 0.0, p.z - q.uniform(0.5, 1.2)))
            g.bar(w, p, 0.15, 0.15, mat="room_pine")
            g.ball(0.15, tuple(p.lerp(w, 0.06)), 6, 4, "room_black", sz=1.2)
    # felt: the card and everything between it and the wall; what falls in from above slides off
    B = kit.linspace(B0, B1, 16)
    P, Q = [], []
    for i, b in enumerate(B):
        y, z = arc(b)
        P.append([Vector((x, -y + (0.08 if i == 0 else 0.0), z)) for x in (CX0, CX1)])
        Q.append([Vector((x, 0.6, z)) for x in (CX0, CX1)])
    y, z = arc(B1)
    P.append([Vector((x, 0.0, z + 3.7)) for x in (CX0, CX1)])
    Q.append([Vector((x, 0.6, z + 3.7)) for x in (CX0, CX1)])
    a51.body(c, P, Q)


def lino(x, a):
    """The lino below the card, a metres (negative) from the card's lower edge."""
    t = rad(90.0 + B0) + a / 16.0
    return Vector((x, -16.0 + 16.0 * math.sin(t), 16.0 - 16.0 * math.cos(t)))


# ------------------------------------------------------------------------------------------------- the socket

def rounded(w, h, r, n=3):
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270)):
        out += [(cx + r * math.cos(rad(a0 + 90 * i / n)), cy + r * math.sin(rad(a0 + 90 * i / n))) for i in range(n + 1)]
    return out


def slot(x, y, w, h):
    return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]


def socket(s):
    g = s.v
    # its wooden block, the old one, with holes from the socket before this one
    g.box(12.8, D0, 9.0, (0.1, -D0 / 2, 27.05), "under_mahogany", c=0.22, faces="xXyzZ", grain=(1, 0, 0), step=2.4)
    for x, z in ((-5.7, 30.9), (5.8, 30.8), (5.85, 23.2)):
        u.screw(g, (x, -D0, z), (0, -1, 0), 0.28, mat="under_brass", seg=6)
    for x in (-3.2, 3.4):
        with g.at(m=u.on((x, -D0 - 0.012, 30.95), (0, -1, 0))):
            g.face([(0.13 * math.cos(math.tau * i / 6), 0.13 * math.sin(math.tau * i / 6), 0) for i in range(6)], "room_black", out=(0, 0, 1))
    g.box(9.75, D1 - D0, 5.85, (0, -(D0 + D1) / 2, ZC), "under_cream", c=0.10, faces="xXyzZ")
    u.label(g, "kettle", 3.5, (-3.0, -D0, 29.75), (0, -1, 0), roll=2.5, lift=0.03)
    u.label(g, "not_kettle", 5.5, (2.7, -D0, 29.85), (0, -1, 0), roll=-1.5, lift=0.03)
    # the plate has turned on the one screw it still has
    piv = Vector((W / 2 - 0.84, 0.0, 0.0))
    with g.at(m=u.on((0, -D1, ZC), (0, -1, 0)) @ Matrix.Translation(piv) @ kit.mat_rot(rz=1.8) @ Matrix.Translation(-piv)):
        t = D2 - D1
        outer, inner = rounded(W, H, 0.5), rounded(W - 0.24, H - 0.24, 0.4)
        holes = []
        for x in (-GANG, GANG):
            holes += [slot(x, 0.42, 0.36, 0.66), slot(x - 0.70, -0.98, 0.54, 0.36), slot(x + 0.70, -0.98, 0.54, 0.36), slot(x, 1.78, 1.02, 1.36)]
        holes.append([(0.84 - W / 2 + 0.15 * math.cos(math.tau * i / 6), 0.15 * math.sin(math.tau * i / 6)) for i in range(6)])
        face = lambda a, b: (a, b, t)
        a51.wallface(g, inner, holes, face, "under_cream", step=0.95, out=(0, 0, 1), uv=lambda a, b: (a + 5, b + 2))
        sheet, (u0, v0, u1, v1), _ = a51.shape("soot")
        a51.wallface(g, [(-4.45, -2.3), (0.3, -2.3), (0.3, 2.45), (-4.45, 2.45)], holes[:4], lambda a, b: (a, b, t + 0.012), "sign_" + sheet, step=3.0, out=(0, 0, 1),
                     uv=lambda a, b: (lerp(u0, u1, (a + GANG + 2.55) / 5.4), lerp(v0, v1, (b + 2.35) / 5.2)))
        with g.part():
            for i in range(len(outer)):
                j = (i + 1) % len(outer)
                a, b, c, d = outer[i], outer[j], inner[j], inner[i]
                o = (a[0] + b[0], a[1] + b[1], 0.0)
                g.face([(*a, 0.0), (*b, 0.0), (*b, t - 0.12), (*a, t - 0.12)], "under_cream", out=o, smooth=True)
                g.face([(*a, t - 0.12), (*b, t - 0.12), (*c, t), (*d, t)], "under_cream", out=(o[0], o[1], 3.0), smooth=True, wear=0.7)
            for k, h in enumerate(holes):
                deep = 0.42 if k % 4 != 3 else 0.3
                for a, b in zip(h, h[1:] + h[:1]):
                    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    ctr = (sum(p[0] for p in h) / len(h), sum(p[1] for p in h) / len(h))
                    g.face([(*a, t), (*b, t), (*b, t - deep), (*a, t - deep)], "under_cream", out=(ctr[0] - m[0], ctr[1] - m[1], 0), dirt=0.4)
                g.face([(*p, t - deep) for p in h], "room_black", out=(0, 0, 1))
        for x, on in ((-GANG, 1), (GANG, 1)):                       # both are switched on
            with g.at(x, 1.78, t - 0.05, rx=9.0 * on):
                g.box(0.92, 1.26, 0.42, (0, 0, 0.0), "under_cream", c=0.05, faces="xXyYZ")
                g.box(0.56, 0.24, 0.05, (0, 0.40, 0.22), "neon_red" if x < 0 else "paint_red", faces="xXyYZ")
        u.screw(g, (W / 2 - 0.84, 0.0, t), (0, 0, 1), 0.27, seg=8)
        g.stain((-GANG, 0.0, t), (2.6, 1.5, 3.0), 0.97)
        w = u.on((0, -D1, ZC), (0, -1, 0)) @ Matrix.Translation(piv) @ kit.mat_rot(rz=1.8) @ Matrix.Translation(-piv)
    s.lamp((-GANG, -D2 - 3.4, ZC + 2.4), None, "red")
    s.mark("spark_1", w @ Vector((-GANG, -0.6, t + 0.1)), (0, -0.55, -0.85))
    # wooden casing with the wires, up into the dark
    z = 31.45
    for h, x in ((15.6, 0.0), (15.2, 0.05), (16.4, -0.04)):
        g.box(1.9, 0.85, h, (1.2 + x, -0.42, z + h / 2), "under_mahogany", c=0.14, faces="xXyzZ", grain=(0, 0, 1))
        for q in (1.0, h - 1.0):
            u.screw(g, (1.2 + x, -0.85, z + q), (0, -1, 0), 0.24, mat="under_brass", seg=6)
        z += h + 0.12
    c = s.c
    a51.body(c, [[(x, -y, p) for p in (31.0, z)] for x, y in ((-0.9, -0.1), (0.35, 0.85), (2.05, 0.85), (3.3, -0.1))], [[(x, 0.5, p) for p in (31.0, z)] for x in (-0.9, 0.35, 2.05, 3.3)])
    a = [(-6.5, 22.3), (6.7, 22.3), (6.7, 31.8), (-6.5, 31.8)]
    b = [(-4.7, 23.0), (4.7, 23.0), (4.7, 28.8), (-4.7, 28.8)]
    f, k = [(x, 0.02, p) for x, p in a], [(x, -D2, p) for x, p in b]
    with c.part():
        m = [(x, -D0, p) for x, p in a]
        c.face(k, out=(0, -1, 0))
        c.face([(x, 0.02, p) for x, p in a], out=(0, 1, 0))
        for i in range(4):
            j = (i + 1) % 4
            o = Vector(((a[i][0] + a[j][0]) / 2, -0.5, (a[i][1] + a[j][1]) / 2 - 27.0))
            c.face([m[i], m[j], k[j], k[i]], out=o)
            c.face([f[i], f[j], m[j], m[i]], out=o)


# ------------------------------------------------------------------------------------------------- plug, flex and loop

def flex(s):
    g = s.v
    m = Matrix(((-1, 0, 0, GANG), (0, 0, 1, -D2 - 0.92), (0, 1, 0, ZC - 0.05), (0, 0, 0, 1)))
    start = u.plug(g, m @ kit.mat_rot(rx=-9.0) @ kit.mat_rot(rz=4.0), mat="floor_black", r=R)
    s.mark("spark_2", (GANG, -D2 - 0.5, ZC + 0.8), (0, -0.6, 0.8))
    nail = Vector((7.7, -0.95, 20.6))
    g.cyl(0.13, 1.7, (nail.x, 0.05, nail.z - 0.42), 6, "floor_steel", axis=(0, -1, 0.16), caps=False)
    g.cyl(0.30, 0.10, (nail.x, -1.6, nail.z - 0.16), 8, "floor_steel", axis=(0, -1, 0.16))
    hang = [start, start + Vector((0.12, 0.1, -1.0)), (3.3, -4.3, 21.7), (4.6, -3.2, 20.4), (5.9, -2.05, 19.8), (7.0, -1.2, 20.15), nail + Vector((0.05, 0, 0.05)), (8.25, -0.8, 19.6), (8.35, -0.62, 17.6), (8.3, -0.7, 13.0), lay(8.35, -1.6), lay(8.5, -3.6), lay(8.9, -6.6), lay(9.5, -10.2), lay(10.0, -14.0)]
    ground = [lay(10.0, -14.0), lay(10.3, -17.5), lay(10.4, -21.0), lay(9.6, -24.6), lay(7.3, -28.4), lay(3.6, -31.0), lay(LANE + 3.2, YR + 0.12), lay(LANE + 1.5, YR + 0.12)]
    away = [lay(LANE - 1.5, YR - 0.36), lay(LANE - 3.4, YR - 0.4), lay(-10.6, -31.9), lay(-13.8, -33.6), lay(-14.4, -37.0), lay(-12.7, -40.0), lay(-12.2, -42.0, 0.45), lay(-12.25, -42.8, 0.62)]
    ring = []
    for i in range(1, 24):
        t = math.tau * i / 24
        z = RING * (1 - math.cos(t))
        ring.append(Vector((LANE - RING * 0.97 * math.sin(t), YR + 0.12 - 0.48 * i / 24 + 0.07 * z + 0.12 * math.sin(2 * t), R + z * 1.02)))
    g.tube(soft(hang, 4), R, 6, FLEX, wear=0.0)
    path = soft(ground, 3) + [lay(LANE + 0.4, YR + 0.12)]
    g.tube(path + soft(ring, 2) + [lay(LANE - 0.4, YR - 0.36)] + soft(away, 3), R, 6, FLEX, wear=0.0)
    # black tape where it is thin already, and where it is through
    P = soft(ground, 6)
    for i in (7, 13, 19):
        g.tube(P[i:i + 2], R + 0.05, 7, "floor_black", wear=0.0)
    p, d = P[10], (P[11] - P[10]).normalized()
    side = d.cross(Vector((0, 0, 1)))
    g.tube([p - d * 0.45, p + d * 0.45], R + 0.012, 6, "room_black", wear=0.0)
    q = kit.random.Random(5)
    for k in range(6):
        a = p + d * q.uniform(-0.35, 0.35) + Vector((0, 0, R * 0.8))
        g.tube([a, a + d * q.uniform(-0.3, 0.3) + side * q.uniform(-0.3, 0.3) + Vector((0, 0, q.uniform(0.25, 0.5))), a + d * q.uniform(-0.7, 0.7) + side * q.uniform(-0.6, 0.6) + Vector((0, 0, q.uniform(0.3, 0.7)))], 0.022, 3, "under_brass", wear=0.0)
    s.mark("spark_3", p + Vector((0, 0, 0.35)), (0, 0, 1))
    # cloth tape over the foot of the loop
    A = [(-3.6, 0.02), (-1.9, 0.03), (-1.15, 0.16), (-0.62, 0.40), (0.0, 0.445), (0.5, 0.40), (1.0, 0.16), (1.8, 0.03), (3.5, 0.02)]
    rows = [[Vector((LANE + x + 0.05 * y, YR - 0.12 + y, z)) for x in (-1.55, 0.0, 1.55)] for y, z in A]
    a51.Skin(rows, flip=True).patch(g, "floor_tape", 0, len(A) - 1, 0, 2, 0.012, wear=0.15)
    for x in (-1.55, 1.55):                                         # its sides, down to the floor
        for (y0, z0), (y1, z1) in zip(A, A[1:]):
            g.face([(LANE + x + 0.05 * y0, YR - 0.12 + y0, z0 + 0.012), (LANE + x + 0.05 * y1, YR - 0.12 + y1, z1 + 0.012), (LANE + x + 0.05 * y1, YR - 0.12 + y1, 0), (LANE + x + 0.05 * y0, YR - 0.12 + y0, 0)], "floor_tape", out=(x, 0, 0), dirt=0.7)
    # what is at its other end: no kettle
    end = away[-1]
    a = -96.0
    at = end + Vector((math.cos(rad(a)), math.sin(rad(a)), 0)) * 1.0
    with g.at(at.x, at.y, 0.0, rz=a):
        g.box(2.3, 1.9, 1.25, (0.85, 0, 0.64), "floor_black", c=0.2)
        g.cyl(0.42, 1.0, (-1.1, 0, 0.62), 8, "floor_black", axis=(1, 0, 0), r2=0.62)
        for y, w in ((-0.55, 0.16), (0.0, 0.16), (0.55, 0.16)):
            z = 0.86 if y else 0.46
            g.box(0.02, w, 0.5, (2.0, y, z), "room_black", faces="X")
    c = s.c
    with c.at(at.x, at.y, 0.0, rz=a):
        low, top = [(-2.4, -1.9), (3.2, -1.9), (3.2, 1.9), (-2.4, 1.9)], [(-0.9, -0.7), (1.7, -0.7), (1.7, 0.7), (-0.9, 0.7)]
        with c.part():
            c.face([(x, y, 1.2) for x, y in top], out=(0, 0, 1))
            c.face([(x, y, -0.3) for x, y in low], out=(0, 0, -1))
            for i in range(4):
                j = (i + 1) % 4
                c.face([(*low[i], -0.3), (*low[j], -0.3), (*top[j], 1.2), (*top[i], 1.2)], out=(low[i][0] + low[j][0] - 0.8, low[i][1] + low[j][1], 1.0))
    ridge(c, soft(ground[1:] + [lay(LANE, YR - 0.12)] + away[:-2], 2))


def ridge(c, F):
    """Cars feel a flex on the floor as a soft little bump."""
    P, Q = [], []
    for i, p in enumerate(F):
        d = (F[min(len(F) - 1, i + 1)] - F[max(0, i - 1)]).normalized()
        n = Vector((-d.y, d.x, 0)).normalized()
        P.append([Vector((p.x, p.y, 0)) + n * w + Vector((0, 0, z)) for w, z in ((-2.3, -0.06), (-0.95, 0.10), (0, 0.20), (0.95, 0.10), (2.3, -0.06))])
        Q.append([Vector((p.x, p.y, -0.5)) + n * w for w in (-2.3, -0.95, 0, 0.95, 2.3)])
    a51.body(c, P, Q)


def BUILD(i):
    s = u.Thing(i, 77)
    guard(s)
    socket(s)
    flex(s)
    y, z = arc(B1)
    for v in (15, 22, 32, 45):                                      # speed at the edge of the card
        up, away = v * math.cos(rad(B1)), v * math.sin(rad(B1))
        t = (up + math.sqrt(up * up + 44 * z)) / 22
        print("RIDE edge %.1f from the wall, %.1f high; %d m/s there: up to %.0f m, lands %.0f m from the wall" % (y, z, v, z + up * up / 44, y + away * t))
    return s


def cars():
    y, z = arc(18.0)
    return [(LANE + 0.2, -27.0, 0.0, 0), (LANE - 0.8, -y, z, 0, 108.0), (LANE + 1.0, -14.0, 31.0, 0, 175.0), (14.0, -38.0, 0.0, 60)]


SHOTS = {"wall_socket": dict(shop=True, sun=(-160, 40), stage=u.shopwall, views=[(200, 9, 84, (0, -20, 13), 34), (212, 3, 25, (-0.5, -3, 23.0), 34)], cars=cars)}
