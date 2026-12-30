"""Round concrete plinth for the seventeen metre cowboy, with the plaque nobody obeys."""
import math

from mathutils import Vector

import kit
import parts
from kit import fbm, lerp, rad

IDS = ["earl_plinth"]
SHOTS = {"earl_plinth": dict(views=[(24, 11, 13.5, (0.4, 0.2, 0.5), 36), (-150, 34, 15, (0, 0, 0.3), 36)], cars=[(5.6, 3.6, 0, 205)])}
R, H = 4.2, 1.2


def BUILD(_):
    s = kit.Structure("earl_plinth", seed=21, reach=2.2, rise=0.35)
    v, c, vc = s.v, s.c, s.vc
    # the shape from the ground up the side and over the edge: outline points, how worn, then the flat top from TOP inwards
    TOP = 3.0
    prof = [(4.2, -0.35), (4.2, 0.24), (4.14, 0.30), (3.98, 0.32), (3.95, 0.36), (3.90, 0.68), (3.83, 1.13), (3.76, H), (TOP, H)]
    wear = [0, 0, 1, 0.2, 0.3, 0, 0.6, 1, 0]
    WALL, EDGE = 4, len(prof) - 2
    # where lumps are missing: degrees -> half width in degrees, reach inwards, reach down
    bite = {-128: (13.5, 0.52, 0.60), 71: (7.5, 0.30, 0.34), 152: (9.0, 0.38, 0.30)}

    def point(a, k):
        r, z = prof[k]
        n = fbm((r * math.cos(a), r * math.sin(a), z), 1.3, 2) * 0.012 if WALL <= k <= EDGE else 0.0
        return r + n, z

    def dent(b, a, r, z):
        """Below 0 where the lump at b is missing; and how far the surface lies back there, down to an uneven bowl round the edge."""
        w, ri, rd = bite[b]
        q = (math.degrees(a) - b + 180) % 360 - 180
        x, y, u = q / (w * 0.9), (r - 3.8) / ri, (z - H - 0.02) / rd
        k = 1 + 0.55 * (fbm((q * 0.13, (r - z) * 1.5, b), 1.0, 3, 5) - 0.5)
        A, B, C = ri ** -2 + rd ** -2, -2 * (y / ri + u / rd), x * x + y * y + u * u - min(k, 1.04) ** 2
        return C, (-B + math.sqrt(max(B * B - 4 * A * C, 0))) / (2 * A) * (0.75 + 0.5 * fbm((q * 0.25, r * 2.5, z * 2.5 + b), 1.0, 2, 8)) if C < 0 else 0.0

    def surf(a, t):
        """Undamaged surface: radius and height."""
        k = min(int(t), len(prof) - 2)
        (r0, z0), (r1, z1) = point(a, k), point(a, k + 1)
        return lerp(r0, r1, t - k), lerp(z0, z1, t - k)

    def put(a, r, z, d=0.0):
        return (r - d) * math.cos(a), (r - d) * math.sin(a), z - d
    vc_ = (v, c)
    rng = kit.random.Random(5)

    def broken(b, a0, a1):
        """The piece of side and top around one break. Its grid is pulled onto the line of the break. Returns the heights along its
        two sides and the angles along its foot."""
        w, ri, rd = bite[b]
        rows = []
        for k in range(WALL, EDGE + 1):
            (r0, z0), (r1, z1) = prof[k], prof[k + 1]
            n = max(1, math.ceil(math.hypot(r1 - r0, z1 - z0) / 0.1))
            for i in range(n):
                r, z = lerp(r0, r1, i / n), lerp(z0, z1, i / n)
                if i == 0 or (z > H - rd - 0.12 and r > 3.76 - ri - 0.14):
                    rows.append(k + i / n)
        rows.append(float(EDGE + 1))
        n, m = round((a1 - a0) / 1.5), len(rows)
        g = {(i, j): (rad(lerp(a0, a1, i / n)), rows[j]) for i in range(n + 1) for j in range(m)}
        val = {k: dent(b, q[0], *surf(*q))[0] for k, q in g.items()}
        near = {}
        for (i, j), va in val.items():
            for e in ((i + 1, j), (i, j + 1)):
                if e not in val or (va < 0) == (val[e] < 0):
                    continue
                lo, hi = 0.0, 1.0               # where between the two points the break begins
                for _ in range(12):
                    f = (lo + hi) / 2
                    q = lerp(g[i, j][0], g[e][0], f), lerp(g[i, j][1], g[e][1], f)
                    lo, hi = (f, hi) if (dent(b, q[0], *surf(*q))[0] < 0) == (va < 0) else (lo, f)
                q = lerp(g[i, j][0], g[e][0], lo), lerp(g[i, j][1], g[e][1], lo)
                ends = [((i, j), lo), (e, 1 - lo)]
                if e[0] == i:                   # points on the bends of the profile only move sideways
                    ends = [x for x in ends if rows[x[0][1]] % 1] or ends
                k, f = min(ends, key=lambda x: x[1])
                if f < near.get(k, (9,))[0]:
                    near[k] = (f, q)
        for k, (_, q) in near.items():
            g[k], val[k] = q, 0.0
        P = {}
        for (i, j), (a, t) in g.items():
            if val[i, j] < 0:
                a, t2 = a + rad(rng.uniform(-0.35, 0.35)), t + (rng.uniform(-0.25, 0.25) * (rows[j + 1] - rows[j]))
                t = t2 if dent(b, a, *surf(a, t2))[0] < 0 else t
            r, z = surf(a, t)
            P[i, j] = put(a, r, z, dent(b, a, r, z)[1] if val[i, j] < 0 else 0.0), (a, r, z, t)
        for i in range(n):
            for j in range(m - 1):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                x = [val[k] for k in q]
                cut = 0 if (x[0] == 0 and x[2] == 0) else 1 if (x[1] == 0 and x[3] == 0) else rng.randrange(2)
                hurt = min(x) < 0
                for tri in ((q,) if not hurt and max(x) > 0 and 0 not in x else ([q[0], q[1], q[2]], [q[0], q[2], q[3]]) if cut == 0 else ([q[0], q[1], q[3]], [q[1], q[2], q[3]])):
                    gone, flat = any(val[k] < 0 for k in tri), rows[j] >= EDGE
                    uv = None if gone else [P[k][0][:2] if flat else (P[k][1][0] * R, P[k][1][2]) for k in tri]
                    we = [(0.4 if val[k] < 0 else 1.0) if gone else 0.0 if flat else lerp(wear[int(P[k][1][3])], wear[int(P[k][1][3]) + 1], P[k][1][3] % 1) for k in tri]
                    for g_ in vc_:
                        g_.face([P[k][0] for k in tri], "concrete", uv, wear=we, smooth=not (gone or flat))
        return rows, [g[i, 0][0] for i in range(n + 1)]
    # all round: broken pieces and, between them, wide plain ones that take over the points of their neighbours
    ring = []
    with v.part(), c.part():
        ends = sorted((b - w, b + w, b) for b, (w, _, _) in bite.items())
        for (a0, a1, b), (n0, _, _) in zip(ends, ends[1:] + [(ends[0][0] + 360, 0, 0)]):
            rows, foot = broken(b, a0, a1)
            n = math.ceil((n0 - a1) / 6.0)
            ring.append((foot, None))
            ring.append(([rad(lerp(a1, n0, i / n)) for i in range(n + 1)], rows))
        for x, (angles, before) in enumerate(ring):
            after = ring[(x + 2) % len(ring)][1]
            for i, (a0, a1) in enumerate(zip(angles, angles[1:])):
                for k in range(WALL if before is None else EDGE + 1):
                    q = [(a0, k), (a1, k)] + [(a1, t) for t in after if k < t < k + 1 and i == len(angles) - 2 and k >= WALL] if before else [(a0, k), (a1, k)]
                    q += [(a1, k + 1), (a0, k + 1)]
                    if before and i == 0 and k >= WALL:
                        q += [(a0, t) for t in reversed(before) if k < t < k + 1]
                    f = [put(a, *surf(a, t)) for a, t in q]
                    flat = k >= EDGE
                    for g_ in vc_:
                        g_.face(f, "concrete", [p_[:2] if flat else (a * R, p_[2]) for (a, _), p_ in zip(q, f)],
                                wear=[lerp(wear[int(t)], wear[min(int(t) + 1, EDGE + 1)], t % 1) for _, t in q], smooth=not flat)
        A = [a for angles, _ in ring for a in angles[:-1]]
        rim = [(TOP * math.cos(a), TOP * math.sin(a)) for a in A]
        v.region(rim, (), "concrete", 0.9, z=H)
        c.face([(x, y, H) for x, y in rim], out=(0, 0, 1))
        c.face([(4.2 * math.cos(a), 4.2 * math.sin(a), -0.35) for a in A], out=(0, 0, -1))
    for b, a, t, d, L in ((-128, -124, EDGE - 0.6, (0.6, 0.25, 0.5), 0.5), (-128, -131, EDGE + 0.15, (0.8, -0.2, 0.45), 0.42), (152, 153, EDGE - 0.3, (0.7, 0.2, 0.5), 0.3)):
        r, z = surf(rad(a), t)
        p = Vector(put(rad(a), r, z, dent(b, rad(a), r, z)[1]))
        o, q = Vector((math.cos(rad(a)), math.sin(rad(a)), 0)), Vector((-math.sin(rad(a)), math.cos(rad(a)), 0))
        v.rebar(p, o * d[0] + q * d[1] + Vector((0, 0, d[2])), L, 0.7, 0.016, seed=int(a) % 97)
    # form marks: construction joint and two lifting eyes
    for a in (20, 200):
        v.torus(0.09, 0.016, (3.3 * math.cos(rad(a)), 3.3 * math.sin(rad(a)), H + 0.02), 9, 5, "metal_rust", axis=(math.sin(rad(a)), -math.cos(rad(a)), 0.3), a0=0, a1=200)
    # what is left of the boots: base plates, bolts, one of them torn
    for x, r, gone in ((-1.15, 5, ()), (1.15, -7, (2, 3))):
        with v.at(x, 0.15, H, rz=r):
            v.plate(kit.rrect(-0.62, -1.25, 0.62, 1.25, 0.2, 3), 0.03, "metal_rust", c=0.008)
            v.plate(kit.rrect(-0.46, -1.0, 0.46, 1.05, 0.3, 4), 0.035, "metal_dark_rust", c=0.01, z=0.028)
            for i, (a, b) in enumerate(((-0.5, -1.1), (0.5, -1.1), (-0.5, 1.1), (0.5, 1.1), (-0.52, 0), (0.52, 0))):
                if i in gone:
                    continue
                v.rod((a, b, 0.0), (a, b, 0.13), 0.022, 6, "metal_rust")
                v.bolt((a, b, 0.03), r=0.05, h=0.045)
    for a0, a1, sd in ((-128, 30, 3), (71, 260, 5), (152, 310, 8), (71, 5, 11)):
        r = 3.8 - 1.1 * bite[a0][1]
        p = (r * math.cos(rad(a0)), r * math.sin(rad(a0)), H)
        q = (lerp(p[0], 2.6 * math.cos(rad(a1)), 0.75), lerp(p[1], 2.6 * math.sin(rad(a1)), 0.75), H)
        parts.crack(v, parts.crack_line(p, q, 0.13, 12, sd), w=0.035)
    # plaque on a sloped block
    with v.at(0, 3.72, 0.2):
        v.box(1.75, 0.62, 0.86, (0, 0.05, 0), "concrete", base=True, c=0.03, step=0.6)
        with v.at(0, 0.365, 0.12, rx=0):
            v.box(1.5, 0.03, 0.75, (0, 0.012, 0.345), "metal_dark_rust", c=0.006)
            v.sign("earl_plaque", 1.46, 0.73, 0.0285, -0.02, nx=2)
    c.box(1.75, 0.62, 0.86, (0, 3.77, 0.2), base=True)
    # offerings, in spite of the plaque
    with v.at(0.62, 4.62, 0.0):
        v.lathe([(0.10, 0), (0.17, 0.0), (0.145, 0.07), (0.135, 0.07), (0.11, 0.02), (0.004, 0.02)], 12, "steel")
        v.chunk(0.06, (0.01, 0, 0.05), "fabric", seed=3)
    for i, a in enumerate((65.0, 62.5, 110.0, 113.5)):          # on the ledge of the foot
        parts.can(v, 4.06 * math.cos(rad(a)), 4.06 * math.sin(rad(a)), 0.31, 0.035, 0.12, ("metal_red", "metal_blue", "steel", "metal_yellow_rust")[i], 7, tip=i == 1)
    bx = [(4.35 * math.cos(rad(b)) - 0.5, 4.35 * math.sin(rad(b)) - 0.5, 4.35 * math.cos(rad(b)) + 0.5, 4.35 * math.sin(rad(b)) + 0.5) for b in bite]
    parts.rubble(v, bx, (0.07, 0.24), 20, ("concrete",), 4)
    return s
