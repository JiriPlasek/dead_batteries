"""Small things beside the road: guard rail, joke road signs, the skull post, graves and a bent street light."""
import math

import kit
import parts
from kit import Vector, lerp, linspace, rad

ROAD = ["road_sign_a", "road_sign_b", "road_sign_c", "road_sign_d"]
GRAVES = ["grave", "grave_a", "grave_b", "grave_c"]
IDS = ["guard_rail"] + ROAD + ["cattle_skull_post"] + GRAVES + ["street_light_old"]
CAR = (-3.4, -2.6, 0, -35)
SHOTS = {
    "guard_rail": dict(views=[(24, 10, 7.6, (-0.2, 0.0, 0.62), 42), (207, 13, 7.6, (-0.3, 0, 0.6), 42)], cars=[(-4.2, 0.4, 0, 24)]),
    "cattle_skull_post": dict(views=[(18, 6, 7.2, (0, 0, 1.45), 42), (-38, 8, 3.6, (0, 0.1, 2.05), 42)], cars=[CAR]),
    "grave": dict(views=[(16, 14, 8.6, (0, 0, 0.45), 42), (-34, 20, 7.6, (0, 0, 0.45), 42)], cars=[CAR]),
    "street_light_old": dict(views=[(50, 6, 21, (0, 0.7, 4.1), 36), (-140, 6, 20, (0, 0.7, 4.3), 36)], cars=[(2.6, -1.2, 0, 20)]),
}
for i_ in ROAD:
    SHOTS[i_] = dict(views=[(16, 5, 7.4, (0, 0, 1.55), 42), (150, 9, 7.4, (0, 0, 1.45), 42)], cars=[CAR])
for i_ in GRAVES[1:]:
    SHOTS[i_] = dict(views=[(18, 13, 5.4, (0, 0, 0.45), 42), (-40, 20, 5.4, (0, 0, 0.4), 42)], cars=[CAR])


def spline(pts, k=3):
    """Catmull-Rom through points of any dimension, k pieces between two points."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(k):
            t = i / k
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - w) * t * t + (3 * q - p - 3 * r + w) * t ** 3) for p, q, r, w in zip(a, b, c, d)))
    return out + [tuple(pts[-1])]


def mount(p0, p1, along, off):
    """Matrix of a plate on a leaning post: z along the post, y to the front, `off` in front of its axis."""
    p0, p1 = Vector(p0), Vector(p1)
    z = (p1 - p0).normalized()
    y = (kit.Y - z * z.y).normalized()
    return kit.Matrix.Translation(p0 + z * along + y * off) @ kit.Matrix((y.cross(z), y, z)).transposed().to_4x4()


def guard_rail(s):
    """4 m along X, posts at x = -1 and 1, the waves look to the road at +Y. Pieces join at x = -2 and 2."""
    v, c = s.v, s.c
    dent = lambda x: -0.09 * math.exp(-((x + 0.35) / 0.42) ** 2)
    sag = lambda x: -0.05 * math.exp(-((x + 0.35) / 0.55) ** 2)
    xs = [2.0, 1.4, 0.75, 0.3, 0.0, -0.35, -0.7, -1.05, -1.5, -2.0]
    parts.wbeam(v, [(x, 0.09 + dent(x), 0.55 + sag(x)) for x in xs], mat="metal_white_rust")
    parts.wbeam(c, [(2.0, 0.09, 0.55), (0.3, 0.09, 0.55), (-0.35, 0.03, 0.52), (-1.05, 0.09, 0.55), (-2.0, 0.09, 0.55)])
    for g in (v, c):
        with g.at(rz=90):
            parts.rail_post(g, 0.0, -1.0, 0.0, 1, 0.74, "metal_rust", (0, 3) if g is v else (0, 0), 0.6)
            parts.rail_post(g, 0.0, 1.0, 0.0, 1, 0.72, "metal_rust", (2, -4) if g is v else (0, 0), 0.6)
    for x in (-1.9, -1.72, 1.72, 1.9):
        for z in (-0.085, 0.085):
            v.bolt((x, 0.135, 0.55 + z), (0, 1, 0), 0.018, 0.02, "metal_dark_rust")
    v.stain((-0.35, 0.1, 0.55), (0.3, 0.3, 0.25), 0.5)


# ------------------------------------------------------------------------------------------------- road signs

def upost(v, c, path, w=0.085, mat="metal_green"):
    """U-shaped steel post with its open side to the front."""
    for a, b in zip(path, path[1:]):
        v.bar(a, b, w * 0.55, 0.006, mat, up=(0, 1, 0), caps=False, wear=0.4, ext=0.004)
        for sg in (-1, 1):
            q = Vector((sg * w * 0.38, 0.018, 0))
            v.bar(Vector(a) + q, Vector(b) + q, 0.006, 0.042, mat, up=(0, 1, 0), caps=False, wear=0.6, ext=0.004)
            q = Vector((sg * w * 0.52, 0.038, 0))
            v.bar(Vector(a) + q, Vector(b) + q, w * 0.3, 0.006, mat, up=(0, 1, 0), caps=False, wear=0.4, ext=0.004)
        c.bar(a, b, 0.1, 0.1, up=(0, 1, 0))
    L = 0.0
    a, b = Vector(path[-2]), Vector(path[-1])
    n = int((b - a).length / 0.16)
    for i in range(1, n):
        p = a.lerp(b, i / n)
        v.face([(p.x - 0.012, p.y + 0.0045, p.z - 0.018), (p.x + 0.012, p.y + 0.0045, p.z - 0.018), (p.x + 0.012, p.y + 0.0045, p.z + 0.018), (p.x - 0.012, p.y + 0.0045, p.z + 0.018)], "iron_dark", out=(0, 1, 0))


def rounded(r, asp=1.0):
    """Unit square with round corners; r in picture widths, asp = width / height."""
    out = []
    for cx, cy, a0 in ((1 - r, r * asp, -90), (1 - r, 1 - r * asp, 0), (r, 1 - r * asp, 90), (r, r * asp, 180)):
        for a in (0, 30, 60, 90):
            out.append((cx + r * math.cos(rad(a0 + a)), cy + r * asp * math.sin(rad(a0 + a))))
    return out


def diamond(e=0.012, r=0.05):
    out = []
    for cx, cy, a0 in ((0.5, e, -90), (1 - e, 0.5, 0), (0.5, 1 - e, 90), (e, 0.5, 180)):
        d = Vector((math.cos(rad(a0)), math.sin(rad(a0))))
        t = Vector((-d.y, d.x))
        for k, h in ((-1, 1.0), (-0.45, 0.32), (0.45, 0.32), (1, 1.0)):
            p = Vector((cx, cy)) - d * (r * h) + t * (r * k)
            out.append((p.x, p.y))
    return out


def road_sign(s, k):
    v, c, vc = s.v, s.c, s.vc
    if k == "a":                    # hit by something at its foot, corner folded
        path = [(0, 0, -0.7), (0.0, 0, 0.45), (0.10, -0.06, 1.35), (0.22, -0.13, 3.0)]
        upost(v, c, path)
        with vc.at(m=mount(path[2], path[3], 0.18, 0.047)), vc.at(ry=1.5):
            fold = lambda a, b: 0.55 * max(0.0, (a - 0.62) + (0.26 - b) * 0.9) ** 1.4 + 0.02 * (math.cos((a - 0.5) * 4) - 1)
            parts.plate_sign(v, "road_a", 1.12, 1.4, rounded(0.05, 0.8), bend=fold, step=0.17, back="metal_white_rust")
            c.box(1.12, 0.05, 1.4, (0, 0.0, 0.0), base=True)
            for z in (0.075, 1.32):
                v.bolt((0, 0.004, z), (0, 1, 0), 0.02, 0.018, "metal_dark_rust")
    elif k == "b":                  # wooden post, leaning back
        with vc.at(rx=5, ry=-3):
            v.box(0.12, 0.12, 3.75, (0, -0.07, -0.75), "planks_dark", base=True, c=0.012, step=0.9, grain=(0, 0, 1))
            c.box(0.13, 0.13, 3.75, (0, -0.07, -0.75), base=True)
            with vc.at(0, 0, 1.38, ry=5):
                warp = lambda a, b: 0.05 * math.cos((a - 0.5) * 3.0) - 0.05 + 0.32 * max(0.0, 0.2 - b) ** 1.2
                parts.plate_sign(v, "road_b", 1.62, 1.62, diamond(), bend=warp, step=0.2, back="metal_white_rust")
                with c.at(0, 0, 0.81, ry=45):
                    c.box(1.12, 0.05, 1.12, (0, 0, 0))
                for z in (0.215, 1.405):
                    v.bolt((0, 0.004, z), (0, 1, 0), 0.022, 0.018, "metal_dark_rust")
    elif k == "c":                  # pipe bent by a car, second plate below
        path = [(0, 0, -0.7), (0, 0, 0.5), (0.03, 0.02, 0.75), (0.13, 0.05, 1.05), (0.52, 0.12, 2.0), (0.93, 0.2, 3.02)]
        v.tube(path, 0.042, 9, "metal_white_rust")
        c.tube([path[0], path[2], path[-1]], 0.06, 6, caps=True)
        with vc.at(m=mount(path[3], path[5], 0.66, 0.045)):
            warp = lambda a, b: 0.05 * (math.sin(a * 5 + 1) - math.sin(3.5)) * b + 0.5 * max(0.0, a - 0.78) ** 1.3
            parts.plate_sign(v, "road_c", 1.5, 1.5, diamond(), bend=warp, step=0.19, back="metal_white_rust")
            with c.at(0, 0, 0.75, ry=45):
                c.box(1.04, 0.05, 1.04, (0, 0, 0))
            for z in (0.2, 1.3):
                v.bolt((0, 0.004, z), (0, 1, 0), 0.02, 0.018, "metal_dark_rust")
            with vc.at(0.03, 0.004, -0.34, ry=-13):
                parts.plate_sign(v, "road_c_plate", 0.98, 0.42, rounded(0.03, 2.33), step=0.3, back="metal_white_rust")
                c.box(0.98, 0.05, 0.42, (0, 0, 0), base=True)
                v.bolt((0, 0.004, 0.33), (0, 1, 0), 0.018, 0.016, "metal_dark_rust")
    else:                           # NO, on two posts, one of them has given up
        for x, lean, h in ((-0.42, (0, 0), 2.95), (0.42, (0.05, -0.04), 2.62)):
            path = [(x, -0.05, -0.7), (x, -0.05, 0.6), (x + lean[0], -0.05 + lean[1], h)]
            v.tube(path, 0.036, 8, "metal_dark_rust")
            c.tube([path[0], path[-1]], 0.05, 6, caps=True)
        with vc.at(0, -0.008, 1.36, ry=-7, rx=-0.6):
            crumple = lambda a, b: 0.1 * max(0.0, 0.3 - a) * (1 + math.sin(b * 6.0)) + 0.6 * max(0.0, (0.2 - a) + (b - 0.8)) ** 1.3
            parts.plate_sign(v, "road_d", 1.32, 1.32, rounded(0.05), bend=crumple, step=0.18, back="metal_white_rust")
            c.box(1.32, 0.05, 1.32, (0, 0, 0), base=True)
            for x in (-0.4, 0.4):
                for z in (0.2, 1.1):
                    v.bolt((x, 0.004, z), (0, 1, 0), 0.02, 0.018, "metal_dark_rust")
    rng = v.rng
    for i in range(5):
        a = rng.uniform(0, 6.28)
        v.chunk(rng.uniform(0.05, 0.12), (0.25 * math.cos(a), 0.25 * math.sin(a), 0.01), "concrete_dirty")
    if k == "b":
        for i in range(5):
            a = i * 1.26 + 0.3
            v.chunk(rng.uniform(0.12, 0.2), (0.26 * math.cos(a), -0.05 + 0.26 * math.sin(a), 0.05), "concrete_dirty")


# ------------------------------------------------------------------------------------------------- skull post

def skull(v, k=1.35):
    """Cow skull with its crown at the origin, muzzle down, looking to +Y."""
    B = "plaster_white"
    rows = [(0.03, 0.05, 0.0, -0.05), (0.0, 0.095, 0.045, -0.085), (-0.05, 0.12, 0.08, -0.105), (-0.1, 0.128, 0.09, -0.11), (-0.135, 0.138, 0.09, -0.11), (-0.152, 0.141, 0.089, -0.11),
            (-0.168, 0.142, 0.087, -0.11), (-0.184, 0.141, 0.085, -0.108), (-0.2, 0.137, 0.084, -0.105), (-0.216, 0.131, 0.084, -0.102), (-0.238, 0.117, 0.083, -0.097), (-0.29, 0.086, 0.08, -0.083),
            (-0.35, 0.066, 0.074, -0.07), (-0.42, 0.056, 0.064, -0.055), (-0.475, 0.06, 0.05, -0.045), (-0.52, 0.062, 0.034, -0.04), (-0.545, 0.045, 0.012, -0.03)]
    A = [rad(a) for a in (5, 18, 29, 39, 50, 64, 80)]
    A += [math.pi - a for a in reversed(A)] + [rad(a) for a in (200, 232, 258, 282, 308, 340)]
    n = len(A)

    def point(r, a):
        """Position and distance from the middle of the eye in eye radii."""
        z, w, f, b = r
        x, y = math.cos(a), math.sin(a)
        px, py = math.copysign(abs(x) ** 0.8, x) * w, math.copysign(abs(y) ** 0.8, y)
        p = Vector((px, py * (f if py > 0 else -b), z)) * k
        e = math.sqrt(((z + 0.184) / 0.036) ** 2 + ((abs(px) - 0.113) / 0.032) ** 2) if y > 0 else 9.0
        o = Vector((math.copysign(0.75, px), 0.66, 0.0))
        return p - o * (0.05 * k * (1 - kit.smooth(0.55, 1.02, e))) + o * (0.009 * k * math.exp(-((e - 1.3) / 0.25) ** 2)), e
    R = [[point(r, a) for a in A] for r in rows]
    with v.part(b=0.5):
        for a, b in zip(R, R[1:]):
            for i in range(n):
                j = (i + 1) % n
                q = [a[i], a[j], b[j], b[i]]
                m = (A[i] + A[j] + (math.tau if j == 0 else 0)) / 2
                v.face([p for p, _ in q], "iron_dark" if sum(e for _, e in q) / 4 < 0.93 else B, smooth=True, out=(math.cos(m), math.sin(m), 0), wear=0.15)
        R = [[p for p, _ in r] for r in R]
        v.face(R[0], B, out=(0, 0, 1))
        v.face(R[-1], "iron_dark", out=(0, 0, -1))
    for sg in (-1, 1):
        q = [(0.008, 0.077, -0.375), (0.03, 0.072, -0.41), (0.034, 0.057, -0.468), (0.016, 0.055, -0.488), (0.007, 0.07, -0.44)]   # nose
        v.face([(sg * x * k, (y + 0.004) * k, z * k) for x, y, z in q], "iron_dark", out=(0, 1, 0))
        # horns
        dz = 0.0 if sg < 0 else -0.012
        pts = spline([(0.075, -0.02, -0.025, 0.046), (0.16, -0.02, -0.035, 0.043), (0.25, -0.005, -0.045, 0.037), (0.335, 0.02, -0.02, 0.03), (0.395, 0.05, 0.045, 0.022), (0.42, 0.07, 0.125, 0.013), (0.418, 0.08, 0.195, 0.003)], 2)
        v.tube([(sg * p[0] * k, p[1] * k, (p[2] + dz * i / 2) * k) for i, p in enumerate(pts)], 0.04 * k, 7, "adobe", radii=[p[3] * k for p in pts], wear=0.3)
    # brow ridge
    v.tube([(-0.075 * k, 0.02 * k, -0.012 * k), (0, 0.035 * k, 0.0), (0.075 * k, 0.02 * k, -0.012 * k)], 0.035 * k, 8, B, wear=0.2)


def skull_post(s):
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    with vc.at(rx=-2.5, ry=3):
        v.box(0.17, 0.17, 3.0, (0, 0, -0.75), "planks_dark", base=True, c=0.018, step=0.6, grain=(0, 0, 1), taper=(0.9, 0.9))
        c.box(0.18, 0.18, 3.05, (0, 0, -0.75), base=True)
        v.box(0.09, 0.15, 0.34, (-0.035, 0.0, 2.2), "planks_dark", base=True, c=0.02, grain=(0, 0, 1), taper=(0.75, 0.75))
        with v.at(0.01, 0.17, 2.52, rx=-9, ry=-7, rz=6):
            skull(v)
        for z in (2.32, 2.27):
            v.tube([(math.cos(a) * 0.125, 0.02 + math.sin(a) * 0.14, z + 0.02 * math.sin(a * 2)) for a in linspace(0, math.tau, 11)[:-1]], 0.006, 4, "metal_dark_rust", closed=True)
        W, H = 1.3, 0.325
        boards = ((0, 1.56, 7, -5, [(0, 0), (0.955, 0), (1, 0.5), (0.955, 1), (0, 1), (0.012, 0.62), (0.0, 0.4)]),
                  (1, 1.18, -5, 3, [(0.12, 0), (0.9, 0), (0.93, 0.3), (0.905, 0.55), (0.94, 1), (0.1, 1), (0.13, 0.55), (0.1, 0.3)]),
                  (2, 0.80, 15, 8, [(0.09, 0), (1, 0), (0.985, 0.4), (1, 1), (0.09, 1), (0.0, 0.5)]))
        for k, z, yaw, roll, out in boards:
            u = [(a, (2 - k + b) / 3) for a, b in out]
            with vc.at(0.0, 0.1, z, rz=yaw, ry=roll), v.at(0.0, 0, -(2 - k) * H - H / 2):
                parts.plate_sign(v, "post_boards", W, H * 3, u, 0.03, (lambda a, b, k=k: 0.012 * math.sin(a * 4 + k)), 0.4, "planks_dark", "planks_dark")
            with c.at(0.0, 0.1, z, rz=yaw, ry=roll):
                c.box(W * 0.92, 0.05, H * 0.9, (0, -0.02, 0))
            with v.at(0.0, 0.1, z, rz=yaw, ry=roll):
                for x, dz in ((-0.035, 0.07), (0.03, -0.08)):
                    v.rivet((x, 0.012, dz), (0, 1, 0), 0.014, 0.012, "metal_rust")
    # what is left of a fence
    P = lambda a, r, z: (r * math.cos(a), r * math.sin(a), z)
    coil = [P(0.6 * i, 0.15 + 0.012 * i + 0.03 * math.sin(i * 1.9), 0.62 - 0.017 * i) for i in range(20)] + [(0.6, 0.33, 0.13), (0.86, 0.6, 0.03), (1.0, 0.82, -0.12)]
    v.tube(coil, 0.006, 3, "metal_dark_rust", caps=False)
    for p, q in list(zip(coil, coil[1:]))[1::3]:
        m = Vector(p).lerp(Vector(q), 0.5)
        for d in ((0.03, 0.0, 0.03), (0.0, 0.03, -0.03)):
            v.bar(m - Vector(d), m + Vector(d), 0.006, 0.006, "metal_dark_rust", caps=False)
    for i in range(7):
        a = i * 0.93
        v.chunk(rng.uniform(0.1, 0.2), (0.27 * math.cos(a), 0.27 * math.sin(a), 0.04), "concrete_dirty")


# ------------------------------------------------------------------------------------------------- graves

def stones(v, seed, n=9, ry=0.92):
    r = kit.random.Random(seed)
    for i in range(n):
        a = math.tau * (i + r.uniform(-0.25, 0.25)) / n
        v.chunk(r.uniform(0.1, 0.17), (0.46 * math.cos(a), 0.4 + ry * math.sin(a), -0.01), "concrete_dirty", seed=seed * 7 + i, flat=1.15)


def grave_a(s, v, c, vc):
    """Bob: three planks on two stakes."""
    for g in (v, c):
        parts.mound(g, 0, 0.42, 0.46, 0.92, 0.17, 11, "adobe", 16, 3, 0.12, deep=0.25)
    stones(v, 3)
    with vc.at(0, -0.62, 0, rx=5, ry=-4):
        for x in (-0.3, 0.3):
            v.box(0.09, 0.07, 1.22 if x < 0 else 1.34, (x, -0.055, -0.45), "planks_dark", base=True, c=0.01, grain=(0, 0, 1), step=0.6)
        rows = [(0, 0.329), (0.333, 0.662), (0.667, 1)]
        for k, (b0, b1) in enumerate(rows):
            r = kit.random.Random(k + 5)
            e = [r.uniform(0, 0.03) for _ in range(4)]
            top = [(1 - e[1], b1), (e[2], b1)] if k < 2 else [(1 - e[1], b1 - 0.05), (0.72, b1), (0.3, b1), (e[2], b1 - 0.09)]
            with v.at(0, 0.004 * k, 0.12, ry=(0, 1.2, -0.8)[k]):
                parts.plate_sign(v, "grave_1", 0.98, 0.8, [(e[0], b0), (1 - e[3], b0)] + top, 0.028, None, 0.5, "planks_dark", "planks_dark")
        c.box(0.98, 0.09, 1.35, (0, -0.03, -0.4), base=True)


def grave_b(s, v, c, vc):
    """Marge: a stone with a chipped shoulder."""
    for g in (v, c):
        parts.mound(g, 0, 0.42, 0.46, 0.92, 0.12, 23, "adobe", 16, 3, 0.12, deep=0.25)
    stones(v, 8, 6)
    out = [(0, 0), (1, 0), (1, 0.8), (0.985, 0.88), (0.94, 0.95), (0.86, 0.99), (0.7, 1.0), (0.3, 1.0), (0.17, 0.97), (0.15, 0.9), (0.09, 0.885), (0.03, 0.84), (0.0, 0.76)]
    W = 0.94
    with vc.at(0.0, -0.62, 0.02, rx=7, ry=5):
        parts.plate_sign(v, "grave_2", W, W, out, 0.17, None, 0.3, "concrete_dirty", "concrete_dirty")
        v.box(W + 0.16, 0.34, 0.3, (0, -0.085, -0.28), "concrete_dirty", base=True, c=0.03)
        c.box(W, 0.17, W + 0.3, (0, -0.085, -0.3), base=True)
        c.box(W + 0.16, 0.34, 0.3, (0, -0.085, -0.28), base=True)
    v.chunk(0.09, (0.62, -0.42, 0.03), "concrete_dirty", seed=4)
    # flowers that did not make it
    with v.at(-0.24, -0.3, -0.06):
        v.lathe([(0.035, 0.06), (0.05, 0.11), (0.055, 0.24), (0.05, 0.24), (0.047, 0.2), (0.003, 0.2)], 9, "metal_rust", mats=["metal_rust"] * 4 + ["adobe"])
        for i in range(5):
            a = i * 1.3
            v.tube([(0, 0, 0.12), (0.05 * math.cos(a), 0.05 * math.sin(a), 0.32), (0.15 * math.cos(a), 0.15 * math.sin(a), 0.4 - 0.05 * (i % 3))], 0.004, 3, "planks_dark", caps=False)


def grave_c(s, v, c, vc):
    """The one with the debt: two boards nailed to a cross, a boot on top."""
    for g in (v, c):
        parts.mound(g, 0, 0.42, 0.46, 0.92, 0.2, 37, "adobe", 16, 3, 0.12, deep=0.25)
    stones(v, 15, 8)
    with vc.at(0, -0.62, 0, rx=-4, ry=7):
        v.board((0.0, -0.03, -0.5), (0.0, -0.03, 1.42), 0.17, 0.04, "planks_dark", up=(0, 1, 0), seg=3, jag=(0.0, 0.05))
        c.box(0.18, 0.06, 1.95, (0, -0.03, -0.5), base=True)
        with vc.at(0, 0, 0.72, ry=-5):
            parts.plate_sign(v, "grave_3", 1.02, 0.478, [(0.0, 0.03), (0.985, 0.0), (1.0, 0.5), (0.98, 0.98), (0.02, 1.0), (0.012, 0.5)], 0.03, None, 0.5, "planks_dark", "planks_dark")
            c.box(1.0, 0.06, 0.46, (0, -0.01, 0), base=True)
            for x, z in ((-0.03, 0.4), (0.04, 0.09)):
                v.rivet((x, 0.004, z), (0, 1, 0), 0.014, 0.014, "metal_rust")
        # hub cap on top
        with v.at(0.0, -0.005, 1.33, ry=4), v.at(m=kit.frame((0, 1, 0.12))):
            v.lathe([(0.17, 0.0), (0.175, 0.012), (0.14, 0.03), (0.13, 0.02), (0.06, 0.03), (0.05, 0.055), (0.004, 0.065)], 16, "chrome")
            v.lathe([(0.004, -0.002), (0.17, 0.0)], 16, "metal_dark_rust")


def grave(s, i):
    v, c, vc = s.v, s.c, s.vc
    if i != "grave":
        {"grave_a": grave_a, "grave_b": grave_b, "grave_c": grave_c}[i](s, v, c, vc)
        return
    for fn, x, y, rz in ((grave_a, 1.35, 0.05, -5), (grave_b, 0.0, -0.1, 3), (grave_c, -1.4, 0.12, 8)):
        with vc.at(x, y, 0, rz=rz):
            fn(s, v, c, vc)


# ------------------------------------------------------------------------------------------------- street light

def street_light(s):
    """8 m post that somebody has met at speed; the arm hangs toward +Y."""
    v, c, vc = s.v, s.c, s.vc
    low = [(0, 0, 0.0, 0.115), (0, 0, 0.9, 0.112)]
    way = low + spline([(0.0, 0, 0.98, 0.111), (0.05, -0.02, 1.5, 0.108), (0.19, -0.06, 2.3, 0.103), (0.5, -0.12, 4.2, 0.09), (0.74, -0.15, 6.0, 0.078), (0.86, -0.12, 7.0, 0.066)], 2)[:-1] + \
        spline([(0.86, -0.12, 7.0, 0.066), (0.92, 0.08, 7.62, 0.056), (0.95, 0.5, 7.95, 0.05), (0.95, 1.05, 7.93, 0.046), (0.94, 1.55, 7.6, 0.043), (0.93, 1.86, 7.15, 0.041)], 4)
    path, rr = [p[:3] for p in way], [p[3] for p in way]
    v.tube(path, 0.1, 10, "metal_green", radii=rr, wear=0.2)
    pick = [0, 2, 6, 10, 12, 16, 20, 24, 28, len(way) - 1]
    c.tube([path[i] for i in pick], 0.1, 7, caps=True, radii=[rr[i] + 0.012 for i in pick])
    vc.box(0.62, 0.62, 0.95, (0, 0, -0.75), "concrete_dirty", base=True, c=0.03)
    v.lathe([(0.21, 0.2), (0.21, 0.235), (0.125, 0.25), (0.125, 0.5), (0.115, 0.52)], 14, "metal_dark_rust")
    for a in range(4):
        x, y = 0.17 * math.cos(rad(45 + 90 * a)), 0.17 * math.sin(rad(45 + 90 * a))
        v.bolt((x, y, 0.235), (0, 0, 1), 0.024, 0.05, "metal_rust")
    # crease where the bumper was
    v.torus(0.117, 0.012, (0.005, 0, 0.98), 12, 5, "metal_rust")
    # hatch with the wires pulled out
    with v.at(0, 0.112, 0.62):
        v.box(0.1, 0.012, 0.24, (0, 0, 0), "iron_dark", base=True)
        v.box(0.115, 0.01, 0.25, (0.09, 0.05, -0.02), "metal_green", base=True, c=0.004)
        for k, m in enumerate(("rubber", "metal_red", "metal_blue")):
            v.tube([(-0.02 + 0.02 * k, 0.0, 0.12), (-0.05 + 0.03 * k, 0.1, 0.1 - 0.02 * k), (-0.09 + 0.05 * k, 0.15 + 0.02 * k, -0.08 - 0.05 * k)], 0.007, 4, m)
    # lamp head hanging from the end of the arm
    e, d = Vector(path[-1]), (Vector(path[-1]) - Vector(path[-2])).normalized()
    with v.at(m=kit.Matrix.Translation(e) @ kit.frame(d, (1, 0, 0))):
        v.lathe([(0.045, -0.1), (0.075, -0.08), (0.08, 0.06), (0.13, 0.12), (0.3, 0.2), (0.34, 0.32), (0.345, 0.34), (0.33, 0.34)], 16, "metal_green", wear=[0.3, 0.1, 0.1, 0.05, 0.1, 0.8, 0.8])
        v.lathe([(0.33, 0.34), (0.32, 0.32), (0.27, 0.215), (0.09, 0.14), (0.004, 0.135)], 16, "plaster_white")
        v.cyl(0.05, 0.08, (0, 0, 0.13), 10, "metal_dark_rust")
        v.ball(0.105, (0, 0, 0.29), 12, 8, "lamp_warm", sz=1.15)
        for a in range(0, 360, 60):                                   # half of the glass bowl is still there
            if a in (120, 180, 240):
                continue
            A = linspace(rad(a), rad(a + 60), 4)
            for a0, a1 in zip(A, A[1:]):
                for (r0, z0), (r1, z1) in (((0.31, 0.34), (0.27, 0.46)), ((0.27, 0.46), (0.17, 0.54))):
                    q = [(r0 * math.cos(a0), r0 * math.sin(a0), z0), (r0 * math.cos(a1), r0 * math.sin(a1), z0), (r1 * math.cos(a1), r1 * math.sin(a1), z1), (r1 * math.cos(a0), r1 * math.sin(a0), z1)]
                    v.face(q, "glass_dirty", smooth=True, out=(math.cos(a0), math.sin(a0), 0.4), wear=0.3)
                    v.face([tuple(Vector(p) * 0.985) for p in q], "glass_dirty", smooth=True, out=(-math.cos(a0), -math.sin(a0), -0.4))
                    for i, j, on in ((3, 0, a0 == A[0]), (1, 2, a1 == A[-1]), (2, 3, r1 < 0.2)):
                        if on:
                            v.face([q[i], q[j], tuple(Vector(q[j]) * 0.985), tuple(Vector(q[i]) * 0.985)], "glass_dirty", wear=1.0,
                                   out=Vector(q[i]) + Vector(q[j]) - Vector(q[(j + 1) % 4]) - Vector(q[(j + 2) % 4]))
    c.ball(0.36, tuple(e + d * 0.24), 8, 5)
    bulb = e + d * 0.29
    kit.write_json("street_light_old", {"bulb": kit.godot(bulb), "direction": kit.godot(d)})
    print("RIDE street light bulb (Godot)", kit.godot(bulb))
    # the wire that once went on to the next one
    v.cable((0.86, -0.12, 7.0), (0.5, -1.3, 4.6), 0.35, 0.012, 7, 4, "rubber")
    v.torus(0.07, 0.012, (0.86, -0.12, 7.0), 10, 4, "metal_dark_rust")
    for i in range(5):
        a = 1.1 * i
        v.chunk(v.rng.uniform(0.06, 0.13), (0.42 * math.cos(a), 0.42 * math.sin(a), 0.02), "concrete_dirty")


def BUILD(i):
    s = kit.Structure(i, seed=300 + IDS.index(i), reach=0.9, rise=0.3)
    parts.CH = 0
    if i == "guard_rail":
        guard_rail(s)
    elif i in ROAD:
        road_sign(s, i[-1])
    elif i == "cattle_skull_post":
        skull_post(s)
    elif i in GRAVES:
        grave(s, i)
    else:
        street_light(s)
    parts.CH = 1.0
    return s
