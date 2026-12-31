"""Record player on its plinth, the record turns and carries cars; and the sleeve of that record as the way up."""
import math

import atlas
import fk
import kit
import lines
from fk import Fr, M, UP, Vector, lerp, linspace, rad

IDS = ["record_player", "sleeve_ramp"]
SHOTS = {}
D = lines.DECK
HX, HY = 14.5, 11.5
C = (4.0, 0.6)                  # middle of the platter
R_REC, Z_REC = 9.6, D + 0.12
PIV = Vector((-8.8, -6.0, 6.9))          # where the arm turns
TIP = Vector((0.21, 5.62, Z_REC))          # where the needle sits, 6.3 m from the middle
ARM_R = 0.32


def arm_line():
    """Middle of the tube from its pivot to the head."""
    a, b = PIV, Vector((TIP.x, TIP.y, Z_REC + 1.55))
    d = (b - a)
    d.z = 0
    d.normalize()
    return a, b - d * 1.6, d


A = atlas.PLAYER


def panel_at(x, y):
    """Place on the deck of a point of the control panel, whose measures are in millimetres of the drawing in art_player.py."""
    return -4.5 - x * 0.0625, 7.1 + y * 0.0625


def plinth(p):
    v, c = p.v, p.c
    O = kit.rrect(-HX, -HY, HX, HY, 1.6, 6)
    fk.tablet(c, O, -0.02, D, 0.35, 0.0, 2)
    side = lambda a, h: fk.wood("side", a, 4.15 - h, 0.55)          # noqa: E731
    Q = fk.tablet(v, O, 0.42, D, 0.35, 0.16, 3, M("wood"), faces="s", suv=side, wear=0.8)
    # stands on a dark base set back a little: the line of shadow all furniture of its time has
    fk.tablet(v, kit.rrect(-HX + 0.28, -HY + 0.28, HX - 0.28, HY - 0.28, 1.4, 6), 0.0, 0.62, 0.0, 0.0, 1, M("black"), faces="s")
    v.region(kit.offset(Q, 0.16), [], M("black"), None, height=lambda x, y: 0.42, down=True)
    # wooden border round the plate, mitred
    ix, iy = 13.6, 10.6
    top = kit.offset(Q, 0.35)
    cor = []
    for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
        cor.append(min(range(len(top)), key=lambda i: abs((top[i][0] * sx - HX) - (top[i][1] * sy - HY)) + (0 if top[i][0] * sx > 0 and top[i][1] * sy > 0 else 99)))
    inner = [(ix, -iy), (ix, iy), (-ix, iy), (-ix, -iy)]
    for k in range(4):
        i0, i1 = cor[k], cor[(k + 1) % 4]
        n = (i1 - i0) % len(top)
        poly = [top[(i0 + j) % len(top)] for j in range(n + 1)] + [inner[(k + 1) % 4], inner[k]]
        ax = 1 if k in (0, 2) else 0
        lim = (HX, HY)[1 - ax]
        with v.part(b=0.35 + 0.1 * k):
            v.region(poly, [], M("wood"), None, height=lambda x, y: D, uv=lambda x, y: fk.wood("side", (x, y)[ax] + 3.1 * k, 0.1 + (lim - abs((x, y)[1 - ax])) + 0.35 * k), dirt=0.8)
        a, b = Vector((*inner[k], 0)), Vector((*inner[(k + 1) % 4], 0))
        m = Vector((-a.x, -a.y, 0)) * 0.0
        s0, s1 = 0.994, 1.003
        v.face([(a.x * s1, a.y * s1, D - 0.05), (b.x * s1, b.y * s1, D - 0.05), (b.x * s0, b.y * s0, D - 0.05), (a.x * s0, a.y * s0, D - 0.05)], M("black"), out=(0, 0, 1))
    fk.tablet(v, kit.rrect(-ix + 0.07, -iy + 0.07, ix - 0.07, iy - 0.07, 0.10, 2), D - 0.10, D, 0.04, 0.0, 1, M("steel"), holes=[kit.circle(9.86, 72, *C)], step=1.5, faces="ts", edge=1.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            fk.screw(v, (sx * 12.95, sy * 9.95, D), 0.27, 0.09, M("steel"), 20 + 50 * sx + 13 * sy)
    with v.at(*C, 0):          # wall of the well
        v.lathe([(9.3, D - 0.5), (9.86, D - 0.5), (9.86, D)][::-1], 72, M("black"))
    # maker's plate on the front, control panel on the free strip
    with v.at(m=kit.Matrix.Translation((8.4, HY, 2.35)) @ kit.frame((0, 1, 0))):
        fk.patch(v, M("player"), A["plate"], 4.0, 1.0, 0.05)
        for sx in (-1, 1):
            fk.screw(v, (sx * 1.86, 0, 0.05), 0.07, 0.03, M("steel"), 40 * sx, n=8)
    with v.at(-9.0, 8.6, D, rz=180):
        fk.patch(v, M("player"), A["panel"], 9.0, 3.0, 0.025, 6, 2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                fk.screw(v, (sx * 4.33, sy * 1.33, 0.025), 0.085, 0.035, M("steel"), 31 * sx + 17 * sy, n=8)
    x, y = panel_at(9.0, 25.4)
    with v.at(x, y, D + 0.02):
        v.lathe([(0.24, 0.0), (0.24, 0.06), (0.19, 0.09)], 14, M("steel"))
        v.lathe([(0.17, 0.05), (0.15, 0.15), (0.08, 0.21), (0.0, 0.23)], 12, M("lamp"))


def record(p):
    pv, pc = p.moving("platter", (C[0], C[1], D - 0.2))
    z = Z_REC
    warp = lambda a, r: 0.055 * math.sin(2 * a + 0.6) * max(0.0, (r - 3.3) / 6.3) ** 2          # noqa: E731
    with pv.at(*C, 0):
        pv.lathe([(9.2, D - 0.45), (9.80, D - 0.45), (9.81, D - 0.02)], 96, M("steel"))
        y0, y1 = A["strobe"]
        fk.spin(pv, [(9.81, D - 0.02), (9.63, z - 0.05)], 96, M("player"), lambda t, j: atlas.uv(t * 6 * 2048, (y1, y0)[j]), 0.4)
        # the record: rounded edge, lead-in, five tracks, run-out
        g0, g1 = A["groove"]
        pr = [(9.66, z - 0.06), (R_REC, z - 0.035), (9.58, z + 0.005), (9.42, z + 0.018), (9.3, z), (7.9, z), (6.4, z), (4.8, z), (3.86, z), (3.3, z - 0.012), (3.2, z)]
        fk.spin(pv, pr, 96, M("player"), lambda t, j: atlas.uv(t * 2 * 2048, g0 + 3 + (9.66 - pr[j][0]) / 6.46 * (g1 - g0 - 6)), lambda j: 0.5 if j < 2 else 0.0, z=warp)
        fk.flat_disc(pv, 3.22, z + 0.012, A["label"], M("player"), 48, (1.0, 0.52), 0.24)
        pv.lathe([(0.26, z), (0.235, z + 0.03), (0.235, z + 0.72), (0.18, z + 0.86), (0.0, z + 0.90)], 14, M("steel"), wear=0.5)
    with pc.at(*C, 0):
        pc.lathe([(0.0, D - 0.3), (10.05, D - 0.3), (10.05, D - 0.03), (9.45, Z_REC), (0.36, Z_REC), (0.26, Z_REC + 0.8), (0.0, Z_REC + 0.9)], 96, smooth=True)


def arm(p):
    v, c = p.v, p.c
    x, y = PIV.x, PIV.y
    with c.at(x, y, 0):
        c.lathe([(0, D - 0.1), (2.15, D - 0.1), (2.1, D + 0.35), (1.3, D + 0.4), (1.25, 8.7), (0, 8.75)], 20)
    with v.at(x, y, 0):
        v.lathe([(2.12, D), (2.12, D + 0.10), (2.02, D + 0.20), (1.86, D + 0.22)], 36, M("steel"), wear=0.5)
        fk.ribbed(v, 1.86, D + 0.20, D + 0.52, 40, 0.05, M("black"), cap=False)
        v.lathe([(1.80, D + 0.52), (1.42, D + 0.54), (1.40, D + 0.60), (1.10, D + 0.62)], 36, M("steel"), wear=0.3)
        v.lathe([(1.08, D + 0.60), (1.08, 5.75), (1.34, 5.80), (1.36, 5.86), (1.36, 6.22), (1.32, 6.30), (0.0, 6.32)], 32, M("steel"), wear=0.4)
        for k in range(9):          # height scale on the column
            with v.at(0, 0, D + 0.72 + 0.085 * k, rz=90):
                v.box(0.30 if k % 4 == 0 else 0.18, 0.03, 0.022, (0, 1.075, 0), M("black"), faces="xXYzZ")
        with v.at(0, 0, 6.03, rz=-130):          # screw that clamps it
            v.cyl(0.10, 0.45, (0, 1.30, 0), 8, M("steel"), axis=(0, 1, 0))
            v.cyl(0.30, 0.16, (0, 1.68, 0), 16, M("steel"), c=0.04, axis=(0, 1, 0))
    for k in range(3):
        a = rad(30 + 120 * k)
        fk.screw(v, (x + 1.62 * math.cos(a), y + 1.62 * math.sin(a), D + 0.525), 0.12, 0.05, M("steel"), 50 * k, n=10)
    # yoke
    for sg in (-1, 1):
        v.box(0.34, 0.86, 2.45, (x + sg * 1.06, y, 6.22), M("steel"), c=0.08, base=True)
        v.cyl(0.26, 0.10, (x + sg * 1.22, y, 6.9), 14, M("steel"), c=0.03, axis=(sg, 0, 0))
        v.cyl(0.10, 0.14, (x + sg * 1.24, y, 6.9), 6, M("black"), axis=(sg, 0, 0))
    v.box(2.46, 0.86, 0.32, (x, y, 8.52), M("steel"), c=0.08)
    fk.screw(v, (x, y, 8.68), 0.42, 0.12, M("steel"), 25, n=18)
    for sg in (-1, 1):
        fk.screw(v, (x + sg * 1.05, y, 8.68), 0.13, 0.05, M("steel"), 70 * sg, n=10)
    # ---------- what moves
    av, ac = p.moving("arm", PIV)
    a, b, d = arm_line()
    e = a - d * 4.4
    q = [e, a, a + (b - a) * 0.33, a + (b - a) * 0.66, b]
    av.tube(q, ARM_R, 16, M("steel"), uvrand=False)
    back = Vector((-d.x, -d.y, 0))
    with av.at(m=kit.Matrix.Translation(a) @ kit.frame(tuple(back), UP)):          # local Z runs backwards, away from the record
        fk.ribbed(av, 1.16, 2.32, 3.98, 34, 0.045, M("black"), cap=False, bev=0.10)
        av.lathe([(1.06, 3.98), (0.72, 4.02), (0.66, 3.96), (0.30, 3.96)], 30, M("steel"), wear=0.3)
        k0, k1 = A["counter"][1], A["counter"][3]
        fk.spin(av, [(0.62, 1.98), (1.02, 2.02), (1.10, 2.10), (1.10, 2.34)], 40, M("player"), lambda t, j: atlas.uv(16 + t * 1024, lerp(k1, k0, (0.0, 0.1, 0.15, 1.0)[j])), 0.3)
        av.lathe([(0.40, 1.2), (0.52, 1.24), (0.52, 1.9), (0.40, 1.95)], 20, M("black"))
        av.lathe([(0.40, -1.62), (0.47, -1.55), (0.47, -0.9), (0.40, -0.82)], 18, M("black"))
    av.box(1.44, 1.10, 1.24, PIV, M("steel"), c=0.14)
    for sg in (-1, 1):
        fk.screw(av, PIV + Vector((sg * 0.42, 0.0, 0.62)), 0.14, 0.05, M("steel"), 30 * sg, n=10)
    # head shell: flat finger with slots, cartridge, needle, lift, four thin wires, and a coin against jumping
    h0, h1 = b, Vector((TIP.x, TIP.y, Z_REC + 0.42))
    q = (h1 - h0)
    n = q.normalized()
    s = n.cross(UP).normalized()
    av.cyl(0.40, 0.55, h0 - q.normalized() * 0.35, 18, M("black"), c=0.06, axis=tuple(n))
    m0, m1 = h0 + n * 0.15, h1 + q * 0.62
    F = kit.Matrix.Translation(m0) @ kit.frame(tuple(n), UP)          # local Z along the head, Y up
    L = (m1 - m0).length
    out = [(-0.34, 0.0), (0.34, 0.0), (0.60, 0.42), (0.60, L - 0.55), (0.42, L - 0.12), (0.20, L), (-0.20, L), (-0.42, L - 0.12), (-0.60, L - 0.55), (-0.60, 0.42)]
    slot = lambda u: [(u - 0.075, L * 0.36), (u + 0.075, L * 0.36), (u + 0.075, L * 0.74), (u - 0.075, L * 0.74)]          # noqa: E731
    R3 = kit.Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))          # plate: local x across, y along, z up
    with av.at(m=F @ R3), av.part():
        T_, tri = kit.triangulate(out, [slot(-0.36), slot(0.36)])
        for t in tri:
            av.face([(*T_[i], 0.11) for i in t], M("steel"), out=(0, 0, 1))
            av.face([(*T_[i], -0.11) for i in t], M("steel"), out=(0, 0, -1))
        for i in range(len(out)):
            u, w = out[i], out[(i + 1) % len(out)]
            av.face([(*u, -0.11), (*w, -0.11), (*w, 0.11), (*u, 0.11)], M("steel"), wear=0.9, out=(w[1] - u[1], u[0] - w[0], 0))
        for sg in (-1, 1):
            av.box(0.15, L * 0.38, 0.02, (sg * 0.36, L * 0.55, 0.0), M("black"), faces="Z")
            fk.screw(av, (sg * 0.36, L * 0.52, 0.11), 0.125, 0.07, M("steel"), 40 * sg, n=10)
        # one coin and a strip of tape
        with av.at(0.02, L * 0.24, 0.12):
            av.lathe([(0.50, 0.0), (0.50, 0.075), (0.47, 0.09), (0.44, 0.075), (0.0, 0.075)], 26, M("steel"), wear=0.8)
        with av.at(0.0, L * 0.25, 0.222, rz=12):
            fk.patch(av, M("player"), A["tape"], 1.62, 0.46, 0.012, 11, 1, bend=lambda u, w: -0.10 * kit.smooth(0.50, 0.64, abs(u)) - 0.16 * kit.smooth(0.64, 0.81, abs(u)))
    m = h0 + q * 1.05
    av.bar(m - n * 0.75 - UP * 0.36, m + n * 0.75 - UP * 0.36, 0.95, 0.55, M("black"), up=UP, c=0.08)
    av.bar(m - n * 0.10 - UP * 0.62, m + n * 0.86 - UP * 0.60, 0.62, 0.22, M("steel"), up=UP, c=0.05)
    av.rod(m + n * 0.45 - UP * 0.5, (TIP.x + n.x * 0.5, TIP.y + n.y * 0.5, Z_REC + 0.0), 0.07, 6, M("steel"))
    lift = h1 + q * 0.40
    av.tube([lift, lift + s * 0.75 + UP * 0.02, lift + s * 1.15 + UP * 0.14, lift + s * 1.42 + UP * 0.40], 0.085, 6, M("steel"))
    for i in range(4):
        o = s * (0.24 - 0.16 * i)
        x0, y0, x1, y1 = A["wires"][i]
        u0 = len(av.F)
        av.tube([h0 + n * 0.10 + o * 0.5 - UP * 0.20, h0 + n * 0.45 + o * 1.2 - UP * (0.46 + 0.05 * (i % 2)), m - n * 0.95 + o - UP * 0.44, m - n * 0.74 + o - UP * 0.38], 0.035, 4, M("player"), caps=False)
        for f in range(u0, len(av.F)):
            av.FU[f] = tuple(atlas.uv(x0 + 12, y0 + 20 + 12 * k) for k in range(len(av.FU[f])))
    ac.bar(e, b, 0.7, 0.7)
    ac.bar(a + back * 2.0, a + back * 4.3, 2.1, 2.1)
    ac.bar(h0, h1 + q * 0.62, 1.3, 0.6)
    ac.box(1.4, 1.4, 1.0, m - UP * 0.45)
    return a, b


def player(p):
    v, c = p.v, p.c
    plinth(p)
    record(p)
    a, b = arm(p)
    # ---------- arm rest
    x, y = -8.8, 5.2
    c.box(1.0, 0.7, 1.9, (x, y, D - 0.02), base=True)
    with v.at(x, y, D):
        v.lathe([(0.56, 0.0), (0.56, 0.08), (0.44, 0.14), (0.30, 0.16)], 20, M("steel"), wear=0.4)
        v.lathe([(0.28, 0.12), (0.28, 1.05), (0.24, 1.10), (0.0, 1.10)], 14, M("black"))
        v.box(1.0, 0.34, 0.22, (0, 0, 1.12), M("black"), c=0.05)
        for sg in (-1, 1):
            v.box(0.16, 0.34, 0.78, (sg * 0.42, 0, 1.48), M("black"), c=0.05)
        v.box(0.30, 0.14, 0.10, (0.36, 0, 1.86), M("black"), c=0.03)
    # ---------- speed and switch: knobs with milled edges on the panel
    for i, (kx, ky, kr, kh) in enumerate(((-11.6, 8.4, 1.25, 0.9), (-8.2, 8.7, 0.8, 0.55))):
        with c.at(kx, ky, 0):
            c.lathe([(0, D - 0.02), (kr * 1.05, D - 0.02), (kr, D + kh * 0.8), (kr * 0.86, D + kh), (0, D + kh)], 28)
        with v.at(kx, ky, D, rz=(155, 180)[i]):
            fk.ribbed(v, kr, 0.03, kh * 0.90, (32, 26)[i], kr * 0.035, M("black"), cap=False, bev=0.08)
            v.lathe([(kr - 0.10, kh * 0.90), (kr * 0.80, kh * 0.97), (kr * 0.72, kh), (0.0, kh * 0.985)], 32, M("steel"), wear=0.4)
            v.box(0.10, kr * 0.52, 0.03, (0, kr * 0.55, kh + 0.005), M("black"), faces="xXyYZ")
            if i == 0:
                v.box(0.42, 2.05, 0.30, (0, 0.18, kh + 0.12), M("black"), c=0.08, step=1.0)
    # ---------- its leads: out of the side next to the arm, along the wall and away, so that sleeves can lean on the back
    w = -HX
    for i, (gy, r, pts) in enumerate((
            (-7.0, 0.16, [(w + 0.02, -7.0, 2.2), (w - 0.42, -7.0, 1.95), (w - 0.55, -6.8, 0.9), (w - 0.50, -6.0, 0.2), (w - 0.52, -3.5, 0.16), (w - 0.40, 0.0, 0.16), (w - 1.5, 3.6, 0.16), (w - 3.8, 5.4, 0.16)]),
            (-7.9, 0.16, [(w + 0.02, -7.9, 2.2), (w - 0.40, -7.9, 1.9), (w - 0.66, -7.6, 0.8), (w - 0.86, -6.4, 0.2), (w - 0.92, -3.2, 0.16), (w - 0.80, -0.6, 0.16), (w - 1.7, 2.0, 0.16), (w - 3.9, 3.2, 0.16)]),
            (-1.0, 0.22, [(w + 0.02, -1.0, 1.7), (w - 0.5, -1.0, 1.45), (w - 0.66, -0.6, 0.7), (w - 0.55, 0.8, 0.24), (w - 0.62, 3.4, 0.22), (w - 0.52, 6.6, 0.22), (w - 0.9, 9.6, 0.22), (w - 0.3, 12.0, 0.22)]))):
        fk.cable(v, pts, r, M("black"), 7, 0.7)
        v.cyl(r * 1.9, 0.14, (w + 0.02, gy, pts[0][2]), 14, M("black"), c=0.03, axis=(-1, 0, 0))
        e, d = Vector(pts[-1]), (Vector(pts[-1]) - Vector(pts[-2])).normalized()
        if i < 2:          # plugs for the amplifier
            e.z = 0.30
            v.cyl(0.29, 0.95, e, 14, M("black"), c=0.05, axis=tuple(d))
            v.cyl(0.24, 0.30, e + d * 0.95, 12, M("steel"), axis=tuple(d))
            v.cyl(0.07, 0.62, e + d * 1.2, 8, M("steel"), axis=tuple(d))
        else:              # mains lead, cut off long ago
            for k, sg in enumerate((-1, 0, 1)):
                t = d.cross(UP) * sg
                u0 = len(v.F)
                v.tube([e, e + d * 0.35 + t * 0.12, e + d * 0.75 + t * 0.34 + UP * 0.05 * k], 0.07, 5, M("player"))
                x0, y0, x1, y1 = A["wires"][(0, 2, 3)[k]]
                for f in range(u0, len(v.F)):
                    v.FU[f] = tuple(atlas.uv(x0 + 12, y0 + 20 + 12 * q) for q in range(len(v.FU[f])))
    for sx in (-1, 1):          # hinges of the lid that is no longer there
        v.box(1.5, 0.10, 1.1, (sx * 10.6 - (2.2 if sx > 0 else 0), -HY - 0.03, 3.3), M("steel"), c=0.03)
        v.cyl(0.22, 1.5, (sx * 10.6 - (2.2 if sx > 0 else 0) - 0.75, -HY - 0.14, 3.92), 10, M("steel"), axis=(1, 0, 0))
    print("PLAYER needle at %.2f m from the middle, tube clears the record by %.2f to %.2f" % (
        math.hypot(TIP.x - C[0], TIP.y - C[1]), b.z - ARM_R - Z_REC, a.z - ARM_R - Z_REC))


def sleeve(p):
    ln = lines.SLEEVE
    fr = fk.frames(ln, 1.0, 2.0, y0=-9.75, z0=lines.CARD)
    ws = linspace(-9.96, 9.96, 13)
    sec = fk.band(10.08, lines.CARD, ws)
    K = len(sec)
    top = {j for j in range(K) if sec[j][1] > -0.06 and sec[(j + 1) % K][1] > -0.06}
    L = fr[-1].s

    def uv(i, j, f):
        w = sec[j % K][0]
        if f in top:
            return 0.5 + w / 20.2, min(0.9995, max(0.0005, fr[i].s / L))
        return (w + 0.3 * sec[j % K][1], fr[i].s) if abs(sec[j % K][0]) < 9.99 else (w, fr[i].s)
    fk.loft(p.v, fr, lambda i, f: sec, lambda j: M("sleeve") if j in top else M("card"), wear=lambda j: 0.0 if j in top else 0.4, uv=uv, capmat=M("card"))
    cs = lambda i, f, d: fk.band(10.08, 0.26, [-9.9, 0.0, 9.9], seg=0, drop=d)          # noqa: E731
    fk.solid(p.c, fr, cs, n=0.1)
    fk.wedge(p.c, fr[0], 10.08, lines.CARD)
    fk.wedge(p.c, fk.back(fr[-1]), 9.9, lines.CARD, 1.0, D)
    fill(p.c, fr, 9.9, 1.3)
    fk.check_foot("sleeve_ramp", ln)


def fill(c, fr, half, gap, t=0.24):
    """Collision only: no way in under a sheet where a car would jam."""
    q = [f for f in fr if f.p.z - t < gap]
    i = 0
    while i < len(q) - 1 and q[i].p.z - t < 0.04:
        i += 1
    q = q[max(0, i - 1):]
    if len(q) < 2:
        return
    ring = []
    for f in q:
        a, b = f.at(-half, -t + 0.05), f.at(half, -t + 0.05)
        ring.append([Vector((a.x, a.y, -0.04)), Vector((b.x, b.y, -0.04)), b, a])
    with c.part():
        for r0, r1 in zip(ring, ring[1:]):
            for j in range(4):
                k = (j + 1) % 4
                c.face([r0[k], r0[j], r1[j], r1[k]])
        c.face(ring[0])
        c.face(list(reversed(ring[-1])))


def BUILD(sid):
    p = fk.Piece(sid, seed=520 + IDS.index(sid))
    (player if sid == "record_player" else sleeve)(p)
    return p
