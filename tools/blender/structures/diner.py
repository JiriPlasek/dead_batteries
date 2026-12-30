"""Railcar diner on blocks. The whole shell is one rounded surface from the eaves over the crown, meant to be driven across."""
import math

import kit
import parts
from kit import lerp, linspace, rad

IDS = ["diner"]
SHOTS = {"diner": dict(views=[(30, 9, 25, (-0.4, 0.8, 2.9), 36), (-142, 27, 24, (0, 0, 1.6), 36)],
                       cars=[(4.4, 7.6, 0, 118), (3.0, 0.0, 4.36, 90)])}

LX, LY, RC = 9.0, 2.75, 1.6
FLOOR, SILL, HEAD, EAVE, CROWN = 0.5, 1.25, 2.38, 3.05, 1.35
PER = kit.dens(kit.rrect(-LX, -LY, LX, LY, RC, 9), 1.0)


def spine(p):
    return (max(-(LX - LY), min(LX - LY, p[0])), 0.0)


def roof(i, k, m=23):
    """Point k of m on the line from the eave at outline point i to the crown; equal steps of the surface angle."""
    P, Q = PER[i % len(PER)], spine(PER[i % len(PER)])
    nu = rad(90.0 * k / m)
    t = math.atan2(CROWN * math.sin(nu), LY * math.cos(nu))
    f = 1 - math.cos(t)
    return (lerp(P[0], Q[0], f), lerp(P[1], Q[1], f), EAVE + CROWN * math.sin(t))


def roof_z(x, y):
    """Height of the roof over the straight part."""
    return EAVE + CROWN * math.sqrt(max(0.0, 1 - (abs(y) / LY) ** 2))


def BUILD(_):
    s = kit.Structure("diner", seed=13, reach=2.8, rise=0.45)
    v, c, vc = s.v, s.c, s.vc
    n, M = len(PER), 23

    # ---------- roof
    with v.part():
        u = 0.0
        for i in range(n):
            a, b = PER[i], PER[(i + 1) % n]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            w = 0.0
            for k in range(M):
                q = [roof(i, k), roof(i + 1, k), roof(i + 1, k + 1), roof(i, k + 1)]
                d = (kit.Vector(q[3]) - kit.Vector(q[0])).length
                v.face(q, "metal_white_rust", [(u, w), (u + L, w), (u + L, w + d), (u, w + d)], smooth=True, wear=0.25 if k < 2 else 0.0)
                w += d
            u += L
    with c.part():          # one closed body: walls, roof, floor
        for i in range(n):
            for k in range(M):
                c.face([roof(i, k), roof(i + 1, k), roof(i + 1, k + 1), roof(i, k + 1)])
            a, b = PER[i], PER[(i + 1) % n]
            c.face([(*a, -0.1), (*b, -0.1), (*b, EAVE), (*a, EAVE)])
        c.face([(*p, -0.1) for p in reversed(PER)])
    # standing seams, one popped
    for x in linspace(-7.2, 7.2, 9):
        pts = [(x, LY * math.cos(rad(a)), 0) for a in linspace(4, 176, 17)]
        pts = [(x + (0.05 if abs(x - 3.6) < 0.1 and p[1] > 1 else 0), p[1], roof_z(x, p[1]) + 0.004) for p in pts]
        ups = [(0, math.cos(rad(a)) * CROWN, math.sin(rad(a)) * LY) for a in linspace(4, 176, 17)]
        v.sweep([(0.02, -0.01), (0.014, 0.012), (-0.014, 0.012), (-0.02, -0.01)], pts, "metal_white_rust", ups=ups, open_prof=True, wear=0.8, smooth=False)

    # ---------- walls: fluted foot, window band, enamel band with beads
    ribs = [(0.0, FLOOR - 0.05)]
    for i in range(9):
        z = FLOOR + i * 0.078
        ribs += [(0.022, z + 0.02), (0.022, z + 0.05), (0.0, z + 0.074)]
    ribs += [(0.03, SILL - 0.025), (0.035, SILL - 0.005), (0.0, SILL)]
    v.sweep(ribs, [(*p, 0) for p in PER], "steel_brushed", closed=True, open_prof=True, wear=lambda k: 0.35 if k % 3 == 1 else 0.05)
    top = [(0.0, HEAD), (0.0, HEAD + 0.06), (0.03, HEAD + 0.08), (0.03, HEAD + 0.12), (0.0, HEAD + 0.14)]
    v.sweep(top, [(*p, 0) for p in PER], "steel_brushed", closed=True, open_prof=True, wear=0.3)
    v.sweep([(0.0, HEAD + 0.14), (0.0, HEAD + 0.52)], [(*p, 0) for p in PER], "metal_red", closed=True, open_prof=True, wear=0.05)
    v.sweep([(0.0, HEAD + 0.52), (0.035, HEAD + 0.54), (0.035, HEAD + 0.6), (0.0, HEAD + 0.62), (0.0, EAVE)], [(*p, 0) for p in PER], "steel_brushed", closed=True,
            open_prof=True, wear=0.3)
    w2 = 0.62
    fr = [x for x in (-6.6, -5.15, -3.7, -2.25, 2.25, 3.7, 5.15, 6.6)]
    bk = [-5.6, -4.1, 3.6]
    hole = lambda m: kit.rrect(m - w2, SILL + 0.1, m + w2, HEAD - 0.06, 0.16, 3)
    v.wall((LX - RC, LY), (-LX + RC, LY), SILL, HEAD, 0.1, "steel_brushed", "metal_white_rust", [hole(m) for m in fr], step=0.9, mit=(False, False), cham=(0, 0), jamb="chrome")
    v.wall((-LX + RC, -LY), (LX - RC, -LY), SILL, HEAD, 0.1, "steel_brushed", "metal_white_rust", [hole(m) for m in bk], step=0.9, mit=(False, False), cham=(0, 0), jamb="chrome")
    for sx in (1, -1):
        v.wall((sx * LX, -sx * (LY - RC)), (sx * LX, sx * (LY - RC)), SILL, HEAD, 0.1, "steel_brushed", "metal_white_rust", [kit.rrect(-0.72, SILL + 0.1, 0.72, HEAD - 0.06, 0.16, 3)],
               step=0.9, mit=(False, False), cham=(0, 0), jamb="chrome")
    for cx, cy, a0 in ((LX - RC, -LY + RC, -90), (LX - RC, LY - RC, 0), (-LX + RC, LY - RC, 90), (-LX + RC, -LY + RC, 180)):
        arc = [(cx + RC * math.cos(rad(a)), cy + RC * math.sin(rad(a)), 0) for a in linspace(a0, a0 + 90, 10)]
        prof = [(0.0, SILL)] + [q for i in range(7) for q in ((0.018, SILL + 0.1 + i * 0.15), (0.0, SILL + 0.17 + i * 0.15))] + [(0.0, HEAD)]
        v.sweep(prof, arc, "steel_brushed", open_prof=True, wear=0.2)
    # glass and chrome rims
    st = ["ok", "broken", "ok", "ok", "ok", "shards", "ok", "ok", "ok", "broken", "ok"]
    k = 0
    for ms, y, ny in ((fr, LY, 1), (bk, -LY, -1)):
        for m in ms:
            with v.facing((m, y, 0), (0, ny)):
                parts.pane(v, -w2 + 0.01, SILL + 0.11, w2 - 0.01, HEAD - 0.07, -0.05, st[k], 40 + k)
                rim = [(x, 0.004, z) for x, z in kit.rrect(-w2, SILL + 0.1, w2, HEAD - 0.06, 0.16, 3)]
                v.sweep([(-0.03, 0.0), (0.012, 0.0), (0.012, 0.03), (-0.03, 0.022)], rim, "chrome", up=(0, 1, 0), closed=True, wear=0.4)
            k += 1
    for sx in (1, -1):
        with v.facing((sx * LX, 0, 0), (sx, 0)):
            parts.pane(v, -0.71, SILL + 0.11, 0.71, HEAD - 0.07, -0.05, "ok" if sx > 0 else "broken", 60)
            v.sweep([(-0.03, 0.0), (0.012, 0.0), (0.012, 0.03), (-0.03, 0.022)], [(x, 0.004, z) for x, z in kit.rrect(-0.72, SILL + 0.1, 0.72, HEAD - 0.06, 0.16, 3)], "chrome",
                    up=(0, 1, 0), closed=True, wear=0.4)
    for x in (-4.45, 4.45):
        with v.facing((x, LY, 0), (0, 1)):
            v.sign("diner_band", 4.4, 0.36, 0.006, HEAD + 0.15, nx=4)
    # awning rods without awning
    for m in fr[:4]:
        v.rod((m - w2, LY + 0.02, HEAD + 0.1), (m - w2, LY + 0.62, HEAD - 0.18), 0.009, 4, "steel")

    # ---------- porch with door and steps
    px, y0, y1 = 1.25, LY, LY + 1.5
    ph = 3.0
    v.wall((px, y1), (-px, y1), FLOOR, ph, 0.08, "steel_brushed", "metal_white_rust", [(-0.55, 0.55, FLOOR + 0.02, 2.62)], step=0.9, cham=(0.04, 0.04), jamb="chrome")
    v.wall((px, y0), (px, y1), FLOOR, ph, 0.08, "steel_brushed", "metal_white_rust", [kit.rrect(y0 + 0.3, 1.3, y1 - 0.25, 2.5, 0.14, 3)], step=0.9, mit=(False, True), cham=(0, 0.04), jamb="chrome")
    v.wall((-px, y1), (-px, y0), FLOOR, ph, 0.08, "steel_brushed", "metal_white_rust", [kit.rrect(y0 + 0.3, 1.3, y1 - 0.25, 2.5, 0.14, 3)], step=0.9, mit=(True, False), cham=(0.04, 0), jamb="chrome")
    for sx in (1, -1):
        with v.facing((sx * px, (y0 + y1) / 2, 0), (sx, 0)):
            parts.pane(v, -0.45, 1.3, 0.45, 2.5, -0.04, "ok" if sx < 0 else "broken", 71)
    # porch roof: small barrel, same curve as the big one
    arc = [(-(px + 0.12) * math.cos(rad(a)), ph + 0.42 * math.sin(rad(a))) for a in linspace(0, 180, 15)]
    v.sweep([(-x, z) for x, z in arc], [(0, y1 + 0.14, 0), (0, 3.3, 0), (0, y0 - 0.6, 0)], "metal_white_rust", open_prof=True, smooth=True, wear=0.1)
    v.face([(x, y1 + 0.14, z) for x, z in arc], "metal_red", out=(0, 1, 0), wear=0.5)
    v.box(2 * px + 0.26, 1.7, 0.06, (0, y1 - 0.72, ph - 0.03), "chrome", c=0.015)
    with v.facing((0, y1, FLOOR + 0.02), (0, 1)):
        parts.door(v, 1.1, 2.1, "metal_red", 52, 1, "chrome", 0.04, panes="ok", kick=True, panels=False)
    v.box(2.4, 1.45, 0.08, (0, y0 + 0.75, FLOOR - 0.02), "concrete_floor")
    c.box(2 * px, 1.6, ph + 0.35, (0, y0 + 0.72, 0.0), base=True)
    for i, (d, z) in enumerate(((0.36, 0.42), (0.72, 0.28), (1.08, 0.14))):
        vc.box(2.0, 0.4, z + 0.25, (0, y1 + d - 0.18, -0.25), "concrete_dirty", base=True, c=0.02)
    for x in (-0.98, 0.98):
        v.tube([(x, y1 + 0.05, 1.32), (x, y1 + 0.35, 1.3), (x, y1 + 1.0, 0.92), (x, y1 + 1.1, 0.8), (x, y1 + 1.1, 0.05)], 0.022, 7, "chrome")
        v.rod((x, y1 + 0.35, 0.3), (x, y1 + 0.35, 1.3), 0.018, 6, "chrome")

    # ---------- what it stands on: blocks, an axle, patched skirt
    for x in (-8.0, -5.4, -1.8, 1.8, 5.4, 8.0):
        for y in (-2.1, 2.1):
            for i in range(2):
                v.box(0.42, 0.42, 0.2, (x + v.rng.uniform(-0.04, 0.04), y, -0.02 + i * 0.21), "concrete_dirty", base=True, c=0.012, uvrand=True)
    for y in (-1.6, 1.6):
        v.channel((-8.2, y, 0.38), (8.2, y, 0.38), 0.12, 0.26, 0.02, "metal_dark_rust")
    for x in (-6.9, 6.7):
        for y in (-0.75, 0.75):
            v.cyl(0.4, 0.13, (x, y - 0.06, 0.32), 16, "metal_rust", axis=(0, 1, 0), c=0.02)
        v.rod((x, -1.3, 0.32), (x, 1.3, 0.32), 0.07, 8, "metal_dark_rust")
        v.box(1.5, 0.12, 0.24, (x, 1.0, 0.34), "metal_rust", c=0.02)
    v.region(kit.rrect(-8.7, -2.45, 8.7, 2.45, 1.4, 4), (), "iron_dark", 2.0, FLOOR - 0.05, down=True)
    x = -7.3
    i = 0
    while x < 7.2:
        w = v.rng.uniform(0.8, 1.15)
        if not (-1.4 < x + w / 2 < 1.4) and i not in (3, 8, 12):
            with v.facing((x + w / 2, LY - 0.06, 0.24), (0, 1)):
                with v.at(rx=v.rng.uniform(-3, 7), ry=v.rng.uniform(-1.5, 1.5)):
                    v.box(w, 0.012, 0.56, (0, 0, 0), "corrugated" if i % 4 else "corrugated_rust", uvrand=True)
        x += w + 0.01
        i += 1
    for y in (-1.6, -0.4, 0.8):
        with v.at(LX - 0.05, y, 0.24, ry=v.rng.uniform(-5, 2)):
            v.box(0.012, 1.1, 0.56, (0, 0.2, 0), "corrugated", uvrand=True)

    # ---------- inside, seen through dirty glass
    v.region(kit.offset(kit.rrect(-LX, -LY, LX, LY, RC, 4), 0.12), (), "concrete_floor", 1.8, FLOOR + 0.1)
    v.region(kit.offset(kit.rrect(-LX, -LY, LX, LY, RC, 4), 0.12), (), "plaster_white", 1.8, HEAD + 0.45, down=True)
    v.box(15.5, 0.08, 2.3, (0, -1.65, FLOOR + 0.1), "metal_white_rust", base=True, step=1.6, faces="yY")
    v.box(10.5, 0.55, 0.95, (-0.6, -0.55, FLOOR + 0.1), "metal_red", base=True, step=1.5, c=0.01)
    v.box(10.7, 0.75, 0.05, (-0.6, -0.5, FLOOR + 1.05), "steel", base=True, c=0.012)
    for i in range(7):
        parts.stool(v, -5.0 + i * 1.45, 0.25, FLOOR + 0.1, 0.74, (0, 0) if i != 2 else (26, 12))
    for x in (-6.0, -3.4, 3.3, 5.9):
        for d in (-0.75, 0.75):
            v.box(0.5, 1.0, 0.42, (x + d, 1.95, FLOOR + 0.1), "plastic_red", base=True, c=0.03)
            v.box(0.14, 1.0, 1.0, (x + d * 1.36, 1.95, FLOOR + 0.1), "plastic_red", base=True, c=0.03)
        v.box(0.7, 0.95, 0.04, (x, 1.95, FLOOR + 0.84), "plastic_white", c=0.01)
        v.rod((x, 1.9, FLOOR + 0.1), (x, 1.9, FLOOR + 0.83), 0.04, 6, "chrome")
    with v.facing((-3.4, -1.6, 0), (0, 1)):
        v.sign("diner_menu", 1.15, 0.86, 0.02, 1.72, nx=1)
    for x, lit in ((-4.6, True), (-0.4, False), (3.8, True)):
        v.rod((x, 0.2, HEAD + 0.46), (x, 0.2, 2.35), 0.01, 4, "iron_dark")
        with v.at(x, 0.2, 2.2):
            v.lathe([(0.2, 0.0), (0.13, 0.1), (0.03, 0.16)], 10, "metal_green")
            v.lathe([(0.03, 0.155), (0.12, 0.095), (0.19, 0.0)], 10, "plastic_white")
            v.cyl(0.024, 0.08, (0, 0, 0.07), 5, "iron_dark", caps=False)
            v.ball(0.06, (0, 0, 0.03), 7, 5, "lamp_warm" if lit else "plastic_white")

    # ---------- back of the house
    with v.facing((0.9, -LY, FLOOR), (0, -1)):
        with v.at(0, 0.03, 0):
            parts.door(v, 1.0, 2.0, "metal_grey", 0, 1, "steel", 0.0, kick=True)
    for i, z in enumerate((0.36, 0.18)):
        vc.box(1.3, 0.35 + 0.35 * i, 0.2, (0.9, -LY - 0.2 - 0.17 * i, z - 0.2), "planks_dark", base=True, grain=(1, 0, 0), uvrand=True)
    with v.at(5.6, -LY - 0.02, 1.9):
        v.box(0.7, 0.5, 0.7, (0, -0.24, 0), "metal_white_rust", c=0.02, uvrand=True)
        v.tube([(0, -0.3, 0.3), (0, -0.3, 1.35), (0.05, -0.32, 2.5)], 0.13, 10, "metal_white_rust")
        with v.at(0.05, -0.32, 2.52):
            v.lathe([(0.12, 0.02), (0.25, 0.08), (0.005, 0.24)], 10, "metal_white_rust")
    c.box(0.7, 0.6, 3.0, (5.6, -LY - 0.28, 1.5), base=True)
    v.stain((5.6, -LY, 2.6), (0.9, 0.6, 1.2), 0.55)
    with v.facing((-1.4, -LY, 0), (0, -1)):
        parts.meter(v, 1.55, 1.2)
    for x, z in ((-6.9, 1), (-6.2, 2)):
        parts.roof_vent(v, x + 0.2, -0.9 * z + 0.9, roof_z(0, -0.9 * z + 0.9) - 0.02, 0.2, 0.36)

    # ---------- EAT / NOT HERE on a pole by the corner
    X_, Y_ = -7.2, 4.4
    parts.footing(vc, X_, Y_, 1.1, 1.1, 0.2)
    with vc.at(X_, Y_, 0, ry=-1.2, rz=-14):
        c.box(0.26, 0.26, 8.3, (0, 0, 0), base=True)
        c.box(1.8, 0.36, 3.3, (0, 0, 5.0), base=True)
        c.box(1.9, 0.1, 0.56, (0, 0.1, 3.95), base=True)
        v.lathe([(0.24, 0.19), (0.24, 0.22), (0.13, 0.25)] + [(0.13, z) for z in linspace(0.3, 8.2, 8)], 12, "metal_white_rust")
        v.cyl(0.14, 0.04, (0, 0, 8.2), 12, "metal_dark_rust")
        w, h, z0 = 1.76, 3.2, 5.02
        for a, b, sx_, sz_ in ((0, z0 - 0.03, w + 0.12, 0.06), (0, z0 + h + 0.03, w + 0.12, 0.06), (-w / 2 - 0.03, z0 + h / 2, 0.06, h), (w / 2 + 0.03, z0 + h / 2, 0.06, h)):
            v.box(sx_, 0.36, sz_, (a, 0, b), "metal_white_rust", c=0.012, step=1.0)
        v.sign("eat", w, h, 0.165, z0, nx=2, nz=4)
        with v.at(rz=180):
            v.sign("eat", w, h, 0.165, z0, nx=2, nz=4)
        parts.neon_on(v, "eat", "eat", w, h, z0, 0.235, "neon_red", dead=(1,), r=0.021)
        pts = [(x, 0.18, z0 + h + 0.03) for x in linspace(-0.8, 0.8, 6)]
        parts.bulbs(v, [(-w / 2 - 0.03, 0.18, z) for z in linspace(z0 + 0.1, z0 + h - 0.1, 10)] + [(w / 2 + 0.03, 0.18, z) for z in linspace(z0 + 0.1, z0 + h - 0.1, 10)] + pts, 0.045, 5, 0.6, 8)
        for x in (-0.72, 0.72):
            parts.chain(v, (x, 0.1, z0 - 0.04), (x * 1.04, 0.1, 4.47 + (0.09 if x > 0 else 0)))
        with v.at(0, 0.1, 3.95, ry=-3.4):
            v.box(1.84, 0.04, 0.56, (0, 0, 0.27), "planks_dark", grain=(1, 0, 0), c=0.008)
            v.sign("not_here", 1.8, 0.54, 0.0225, 0.0, nx=2)
            with v.at(rz=180):
                v.sign("not_here", 1.8, 0.54, 0.0225, 0.0, nx=2)
    v.cable((X_ + 0.1, Y_, 7.6), (-6.4, 1.5, 4.1), 0.25, 0.014, 7)
    parts.rubble(v, [(-8.5, 2.9, -2.0, 3.3), (2.0, 2.9, 8.0, 3.3)], (0.03, 0.12), 10, ("concrete_dirty", "metal_red"), 6)
    return s
