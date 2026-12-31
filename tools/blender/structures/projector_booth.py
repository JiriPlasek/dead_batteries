"""Projection room of the drive-in, looking at the screen (+Y). A strip of the fallen screen leans on its back: up at -Y, over the
flat roof, off at +Y."""
import math

import kit
import parts
import ride
from kit import Vector, cuts, lerp, linspace, rad

IDS = ["projector_booth"]
SHOTS = {"projector_booth": dict(views=[(34, 8, 15.5, (0.2, 0.2, 1.75), 34), (-140, 24, 16.5, (0, -0.6, 1.2), 34)], cars=[(0.0, -2.75, 1.32, 0, 40, 0), (6.3, 1.2, 0, -28)])}
X, YB, YF, H = 3.1, -0.55, 3.45, 2.85


def BUILD(_):
    s = kit.Structure("projector_booth", seed=157, reach=2.2, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    T = 0.22
    wall, inn = "brick_painted", "plaster_damaged"
    ports = [(-1.35, 1.12, -0.83, 1.5), (-0.3, 1.12, 0.22, 1.5), (0.95, 1.2, 1.25, 1.45)]
    v.wall((X, YF), (-X, YF), 0, H - 0.16, T, wall, inn, holes=[(a, b, z0, z1) for a, z0, b, z1 in ports], step=0.6)
    v.wall((-X, YF), (-X, YB), 0, H - 0.16, T, wall, inn, holes=[(YF - 1.85, YF - 0.9, 0.0, 2.1)], step=0.7)
    v.wall((-X, YB), (X, YB), 0, H - 0.16, T, wall, inn, step=0.8)
    v.wall((X, YB), (X, YF), 0, H - 0.16, T, wall, inn, step=0.8)
    c.box(2 * X, YF - YB, H + 0.2, (0, (YF + YB) / 2, -0.2), base=True)
    # plinth painted once, floor
    v.slab([(-X + T, YB + T), (X - T, YB + T), (X - T, YF - T), (-X + T, YF - T)], 0.1, "concrete_floor", z=0.05, step=1.2)
    # roof: felt with a flush metal edge
    e = 0.12
    v.region([(-X - e, YB - e), (X + e, YB - e), (X + e, YF + e), (-X - e, YF + e)], (), "roof_bitumen", 0.8, z=H, jitter=0.2)
    v.region([(-X - e, YB - e), (X + e, YB - e), (X + e, YF + e), (-X - e, YF + e)], (), "plywood", 1.5, z=H - 0.16, down=True)
    c.box(2 * X + 2 * e, YF - YB + 2 * e, 0.16, (0, (YF + YB) / 2, H - 0.16), base=True)
    for p, q, n in (((-X - e, YF + e), (X + e, YF + e), (0, 1)), ((X + e, YB - e), (-X - e, YB - e), (0, -1)), ((X + e, YF + e), (X + e, YB - e), (1, 0)), ((-X - e, YB - e), (-X - e, YF + e), (-1, 0))):
        d = Vector((q[0] - p[0], q[1] - p[1]))
        k = max(2, int(d.length / 1.6))
        for i in range(k):
            a, b = Vector(p).lerp(Vector(q), i / k), Vector(p).lerp(Vector(q), (i + 1) / k)
            if n == (1, 0) and i == 1:             # edge torn off: the timber behind it
                v.bar((a.x - 0.03, a.y + 0.02, H - 0.081), (b.x - 0.03, b.y - 0.02, H - 0.081), 0.05, 0.152, "planks_dark", up=(0, 0, 1))
                continue
            m = (a + b) / 2
            drop = 0.0 if not (n == (0, 1) and i == 3) else 0.05
            with v.part(uvrand=True):
                v.bar((a.x + n[0] * 0.006, a.y + n[1] * 0.006, H - 0.088), (b.x + n[0] * 0.006, b.y + n[1] * 0.006, H - 0.088 - drop), 0.012, 0.185, "metal_white_rust", up=(0, 0, 1))
    # patches and gravel left on the felt
    for x, y, a, b in ((-1.7, 1.2, 0.8, 0.5), (1.9, 2.4, 0.6, 0.7), (0.4, 0.4, 0.5, 0.35)):
        v.region(kit.blob(x, y, a, b, int(x * 10) + 30, 14, 0.25), (), "iron_dark", 0.6, z=H + 0.004)
    # ---------- front: ports with fire shutters, the sign above
    with v.facing((0, YF, 0), (0, 1)):
        v.sign("drivein", 3.62, 1.06, 0.075, 1.68, nx=4)
        v.box(3.7, 0.05, 1.14, (0, 0.04, 2.21), "metal_dark_rust", c=0.012)
        for x in (-1.5, 0, 1.5):
            v.box(0.06, 0.05, 0.5, (x, 0.02, 2.75), "metal_rust")
        for k, (a, z0, b, z1) in enumerate(ports):
            parts.frame_rect(v, a, z0, b, z1, 0.035, 0.06, "metal_dark_rust", y=0.01, sill=False)
            parts.pane(v, a + 0.02, z0 + 0.02, b - 0.02, z1 - 0.02, -0.1, ("ok", "hole", "gone")[k], seed=4 + k)
            if k < 2:                       # shutter on its rails, the fuse wire never burned through
                v.box(b - a + 0.1, 0.012, 0.44, ((a + b) / 2, 0.045, 0.86 if k == 1 else 1.02), "metal_grey", c=0.004, uvrand=True)
                for x in (a - 0.05, b + 0.05):
                    v.box(0.03, 0.03, 1.0, (x, 0.04, 1.1), "metal_dark_rust")
        parts.crack(v, [(q_.x, 0.004, q_.y) for q_ in parts.crack_line((-2.9, 2.5, 0), (-1.9, 0.1, 0), 0.12, 9, 4)], (0, 1, 0))
        for k in range(7):
            v.chunk(rng.uniform(0.05, 0.11), (rng.uniform(-2.8, 2.8), rng.uniform(0.15, 0.6), 0.03), "brick_painted", seed=k)
        for x in (-2.55, 2.5):
            with v.at(x, 0.02, 2.45):
                parts.lamp_gooseneck(v, 0.5, 0.2, 0.17, lit=x > 0)
    # ---------- +X: programme board with bulbs
    with v.facing((X, (YB + YF) / 2, 0), (1, 0)):
        v.box(3.62, 0.14, 1.66, (0, 0.08, 1.75), "metal_dark_rust", c=0.015, step=1.0)
        v.sign("marquee", 3.4, 1.46, 0.155, 1.02, nx=3)
        c.box(3.62, 0.15, 1.66, (0, 0.075, 1.75))
        P = [(x, 0.155, z) for x in linspace(-1.755, 1.755, 17) for z in (0.965, 2.535)] + [(x, 0.155, z) for x in (-1.755, 1.755) for z in linspace(1.16, 2.34, 7)]
        parts.bulbs(v, P, 0.035, 5, 0.62, 3, socket=False)
        v.stain((0, 0.1, 0.6), (1.8, 0.5, 0.5), 0.35)
    # ---------- -X: door left open, meter, lamp smoke pipes
    with vc.facing((-X, YF - 1.375, 0), (-1, 0)):
        parts.door(v, 0.95, 2.1, "metal_blue", angle=72, hinge=1)
        v.box(1.25, 0.5, 0.12, (0, 0.28, 0.0), "concrete_dirty", base=True, c=0.02)
        c.box(1.25, 0.5, 0.12, (0, 0.28, 0.0), base=True)
        v.sign("no_smoking", 0.5, 0.3125, 0.012, 1.45, x=0.95, nx=1)
    with v.facing((-X, YB + 0.75, 0), (-1, 0)):
        parts.meter(v, 1.5, 1.2)
        parts.downpipe(v, (-0.6, 0, 0), H - 0.2)
    for k, y in enumerate((1.1, 2.35)):
        with v.at(-2.5, y, H, ry=-3 if k else 2):
            v.lathe([(0.17, 0.0), (0.17, 0.03), (0.12, 0.06), (0.12, 0.95 - 0.2 * k), (0.112, 0.95 - 0.2 * k), (0.112, 0.25), (0.004, 0.25)], 12, "metal_white_rust", wear=0.3,
                    mats=["metal_white_rust"] * 4 + ["iron_dark"] * 2)
            if not k:
                v.lathe([(0.2, 1.05), (0.2, 1.08), (0.004, 1.24)], 12, "metal_dark_rust")
                v.lathe([(0.004, 1.03), (0.2, 1.05)], 12, "metal_dark_rust")
                for a in (0, 120, 240):
                    v.rod((0.12 * math.cos(rad(a)), 0.12 * math.sin(rad(a)), 0.9), (0.15 * math.cos(rad(a)), 0.15 * math.sin(rad(a)), 1.05), 0.008, 4, "metal_dark_rust")
        c.cyl(0.18, 1.0, (-2.5, y, H - 0.02), 8)
    with v.at(-2.5, 1.95, H, rz=20):
        v.lathe([(0.2, 0.0), (0.2, 0.03), (0.004, 0.19)], 12, "metal_dark_rust")
    parts.antenna(v, -2.72, 0.05, H, 1.9, 5)
    # ---------- inside: the projector, still pointing at nothing
    with v.at(-0.05, 1.7, 0.05):
        v.box(0.55, 0.75, 0.62, (0, 0, 0), "metal_dark_rust", base=True, c=0.02, taper=(0.7, 0.8))
        v.box(0.4, 0.85, 0.5, (0, -0.1, 0.9), "metal_green", c=0.03)
        v.box(0.3, 0.3, 0.42, (0, 0.47, 0.98), "metal_grey", c=0.03)
        v.cyl(0.07, 0.36, (0, 0.58, 1.06), 12, "chrome", axis=(0, 1, 0))
        for z, y in ((1.62, 0.25), (0.35, 0.62)):
            v.cyl(0.32, 0.02, (-0.06, y, z), 18, "metal_grey", axis=(1, 0, 0))
            v.cyl(0.32, 0.02, (0.04, y, z), 18, "metal_grey", axis=(1, 0, 0))
            v.cyl(0.24, 0.07, (-0.03, y, z), 14, "plastic_black", axis=(1, 0, 0))
        v.bar((0.1, 0.16, 1.05), (0.1, 0.26, 1.68), 0.03, 0.07, "metal_dark_rust")
        v.cyl(0.022, 0.2, (-0.08, 0.25, 1.62), 6, "steel", axis=(1, 0, 0))
        v.tube([(0, -0.3, 1.15), (0, -0.35, 1.9), (-1.2, -0.4, 2.3), (-2.4, -0.45, 2.7)], 0.08, 8, "metal_grey")
    v.box(1.6, 0.6, 0.05, (1.9, 0.0, 0.8), "plywood")
    for x in (1.2, 2.6):
        v.box(0.06, 0.5, 0.75, (x, 0.0, 0.05), "planks_dark", base=True)
    for k in range(4):
        v.cyl(0.19, 0.035, (1.7 + 0.05 * k, -0.02 + 0.02 * k, 0.826 + 0.037 * k), 14, "metal_grey")
    # ---------- strip of screen leaning on the back
    R0, R1 = 1.55, 1.35
    ang = rad(42.0)
    k0, k1 = ang / (R0 * 0.5 + 0.0), ang / (R1 * 0.5)      # smoother windows have half the area

    def make(M):
        S = R0 + M + R1

        def kap(q):
            if q < R0:
                return k0 * ride.window(q, R0, R0 / 2, R0 / 2)
            if q > R0 + M:
                return -k1 * ride.window(q - R0 - M, R1, R1 / 2, R1 / 2)
            return 0.0
        return kap, S
    lo, hi = 0.2, 6.0
    for _ in range(40):
        M = (lo + hi) / 2
        kap, S = make(M)
        if ride.curve(kap, S, 0.03)[-1][2] < H:
            lo = M
        else:
            hi = M
    kap, S = make(M)
    line = ride.curve(kap, S, 0.005)
    y1 = YB - e + 0.05
    fr = []
    q = 0.0
    while q < S - 1e-6:                    # short pieces where it bends
        fr.append(q)
        bend = q < R0 or q > R0 + M
        q += 0.065 if bend else min(0.5, max(0.1, R0 + M - q))
    fr.append(S)
    F = []
    for q in fr:
        _, y, z, a = ride.pick(line, q)
        F.append(ride.Fr((0.25, y + y1 - line[-1][1], z), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a)), q))
    for i, f in enumerate(F):
        f.p.z += 0.006 - 0.055 * (1 - kit.smooth(0, 0.8, f.s))
    ws = linspace(-1.83, 1.83, 4)
    old = {(1, 2), (3, 0)}
    P = ride.deck(v, c, F, ws, 0.05, "plaster_white", "sheet", lambda i, j: "metal_white_rust" if (i // 9, j) in old else "plaster_white", under="metal_dark_rust", side="metal_grey", cth=0.1, panel=(9, 1), nose=0)
    print("RIDE projector_booth", ride.facets(P, len(F), 4), "length", round(line[-1][1], 2), "from", round(F[0].p.y, 2), "deg", round(math.degrees(max(q[3] for q in line)), 1))
    ride.seams(v, F, ws, [min(range(len(F)), key=lambda i: abs(F[i].s - q)) for q in (1.3, 2.6, 3.9)], ws[1:-1], 0.014)
    for w in (-1.79, 1.79):                # its black border
        ride.ribbon(v, F, min(w, w * 0.9), max(w, w * 0.9), 0.003, "iron_dark")
    bent = lambda i, w, h: F[i].at(w, h)
    mids = [i for i, f in enumerate(F) if f.p.z > 0.5]
    for w in (-1.6, 0.0, 1.6):
        v.sweep([(-0.035, -0.19), (0.035, -0.19), (0.035, -0.06), (-0.035, -0.06)], [F[i].at(w) for i in mids[::3] + [mids[-1]]], "metal_rust", ups=[F[i].n for i in mids[::3] + [mids[-1]]])
    for w in (-1.6, 1.6):
        i = mids[len(mids) // 2]
        p = F[i].at(w, -0.15)
        v.board((p.x, p.y, -0.1), p, 0.1, 0.1, "planks_dark", up=(1, 0, 0))
        c.box(0.12, 0.12, p.z + 0.1, (p.x, p.y, -0.1), base=True)
    # ---------- outside: one chair for the whole audience, reels, a speaker nobody listens to
    with v.at(1.7, YF + 1.05, 0, rz=168):
        for x in (-0.19, 0.19):
            v.box(0.035, 0.035, 0.44, (x, 0.2, 0), "metal_dark_rust", base=True)
            v.box(0.035, 0.035, 0.86, (x, -0.2, 0), "metal_dark_rust", base=True)
        v.box(0.44, 0.44, 0.03, (0, 0, 0.45), "metal_red", c=0.01)
        v.box(0.42, 0.025, 0.2, (0, -0.2, 0.74), "metal_red", c=0.01)
    c.box(0.45, 0.45, 0.8, (1.7, YF + 1.05, 0), base=True)
    v.cyl(0.21, 0.04, (2.35, YF + 1.0, 0.0), 16, "metal_grey")
    v.cyl(0.21, 0.04, (2.5, YF + 0.75, 0.0), 16, "metal_white_rust")
    v.stain((0, YF, 0.2), (3.2, 0.5, 0.5), 0.35)
    return s
