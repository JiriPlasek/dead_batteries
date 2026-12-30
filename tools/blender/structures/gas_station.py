"""Earl's Gas & Guns. Origin in the middle of building plus canopy, forecourt at z = 0.03.

The clean line runs from the road between the pumps, through the open bay and out at the back; the upper one from the back
of the roof through the broken parapet, onto the canopy and off its front edge, under the sign.
"""
import math

import kit
import parts
from kit import lerp, linspace, rect

IDS = ["gas_station"]
SHOTS = {"gas_station": dict(views=[(33, 9, 33, (0.3, -0.2, 3.6), 38), (-148, 20, 34, (0, -1.0, 3.0), 38)],
                             cars=[(0.2, 11.6, 0.03, 180), (0.4, 3.4, 5.4, 174), (-1.2, -11.4, 0.03, 12)])}

BX, BY0, BY1 = 7.0, -9.35, -0.35        # building
ROOF, PAR = 4.25, 4.6
CY0, CY1, CZ0, CZ1 = -0.7, 9.3, 4.8, 5.4    # canopy
T = 0.25

TOP = {     # parapet: height along each side, 4.25 = broken away down to the roof
    "back": [(-7, 4.6), (-3.55, 4.6), (-3.3, 4.52), (-3.05, 4.55), (-2.8, 4.36), (-2.55, 4.25), (2.3, 4.25), (2.55, 4.33), (2.75, 4.47), (3.1, 4.44), (3.3, 4.6), (7, 4.6)],
    "right": [(-9.35, 4.6), (-6.4, 4.6), (-6.2, 4.5), (-5.9, 4.53), (-5.6, 4.33), (-5.3, 4.25), (-2.5, 4.25), (-2.3, 4.36), (-2.05, 4.4), (-1.85, 4.6), (-0.35, 4.6)],
    "front": [(7, 4.6), (3.35, 4.6), (3.1, 4.5), (2.85, 4.51), (2.7, 4.32), (2.5, 4.25), (-2.7, 4.25), (-2.95, 4.4), (-3.2, 4.38), (-3.4, 4.6), (-7, 4.6)],
    "left": [(-0.35, 4.6), (-4.3, 4.6), (-4.5, 4.47), (-4.9, 4.5), (-5.2, 4.42), (-5.4, 4.6), (-9.35, 4.6)],
}
SIDES = {"back": ((-BX, BY0), (BX, BY0)), "right": ((BX, BY0), (BX, BY1)), "front": ((BX, BY1), (-BX, BY1)), "left": ((-BX, BY1), (-BX, BY0))}
HOLES = {
    "back": [(-2.5, 2.5, 0.03, 3.6), (4.5, 5.7, 1.5, 2.5), (-5.7, -4.7, 0.03, 2.2)],
    "right": [(-4.5, -0.8, 0.78, 3.0), (-8.3, -7.35, 0.03, 2.2)],
    "front": [(4.5, 6.6, 0.78, 3.0), (3.15, 4.2, 0.03, 2.75), (-2.5, 2.5, 0.03, 3.6), (-6.5, -3.3, 0.03, 3.1)],
    "left": [(-6.6, -4.4, 2.05, 2.95)],
}


def pump(g, c, state="ok", seed=1):
    """1960s petrol pump, 0.72 wide, faces on both sides."""
    if c:
        c.box(0.72, 0.46, 1.6, (0, 0, 0), base=True)
    v = g
    v.box(0.78, 0.52, 0.09, (0, 0, 0), "iron_dark", base=True, c=0.01)
    v.box(0.72, 0.46, 0.84, (0, 0, 0.09), "metal_red", base=True, c=0.03, uvrand=True)
    v.box(0.74, 0.48, 0.05, (0, 0, 0.93), "chrome", base=True, c=0.01)
    v.box(0.70, 0.44, 0.60, (0, 0, 0.98), "metal_white_rust", base=True, c=0.03, uvrand=True)
    v.box(0.74, 0.48, 0.09, (0, 0, 1.57), "metal_red", base=True, c=0.035, taper=(0.94, 0.9), uvrand=True)
    for s in (0, 180):
        with v.at(rz=s):
            v.sign("pump_face", 0.52, 0.49, 0.2225, 1.03, nx=1)
            parts.frame_rect(v, -0.28, 1.01, 0.28, 1.54, 0.025, 0.02, "chrome", 0.226, c=0)
            for i in range(4):
                v.box(0.5, 0.012, 0.018, (0, 0.232, 0.62 + i * 0.07), "chrome", wear=0.6)
    if state != "globeless":
        with v.at(0, 0, 1.655):
            v.lathe([(0.1, 0), (0.09, 0.05), (0.07, 0.07)], 10, "chrome")
            with v.at(0, 0.055, 0.25, rx=90):
                v.lathe([(0.19, 0), (0.2, 0.02), (0.2, 0.09), (0.19, 0.11)], 14, "metal_white_rust")
                v.lathe([(0.004, -0.012), (0.12, -0.008), (0.19, 0.0)], 14, "plastic_red")
                v.lathe([(0.19, 0.11), (0.12, 0.118), (0.004, 0.122)], 14, "plastic_red")
    x = 0.36
    v.box(0.05, 0.1, 0.22, (x + 0.025, 0.02, 1.18), "iron_dark", c=0.01)
    if state == "dropped":
        hose = [(x, 0, 1.45), (x + 0.12, 0.02, 1.5), (x + 0.24, 0.05, 1.3), (x + 0.28, 0.08, 0.7), (x + 0.36, 0.16, 0.12), (x + 0.6, 0.34, 0.03), (x + 0.95, 0.3, 0.03), (x + 1.2, 0.5, 0.03)]
        nz = (x + 1.2, 0.5, 0.04)
    else:
        hose = [(x, 0, 1.45), (x + 0.12, 0.02, 1.5), (x + 0.22, 0.05, 1.32), (x + 0.24, 0.07, 0.8), (x + 0.2, 0.07, 0.42), (x + 0.13, 0.06, 0.36), (x + 0.09, 0.05, 0.6), (x + 0.07, 0.03, 1.02)]
        nz = (x + 0.07, 0.03, 1.05)
    v.tube(hose, 0.019, 6, "rubber")
    with v.at(*nz) if state != "dropped" else v.at(nz[0], nz[1], 0.024, ry=90, rz=39):
        v.box(0.045, 0.05, 0.2, (0, 0, 0.07), "steel", c=0.008)
        v.rod((0, 0, 0.16), (-0.05, 0, 0.3), 0.012, 5, "steel")


def ice_box(v, c):
    c.box(1.6, 0.8, 1.25, (0, 0.4, 0), base=True)
    v.box(1.56, 0.74, 0.08, (0, 0.4, 0.0), "iron_dark", base=True)
    v.box(1.6, 0.8, 0.98, (0, 0.4, 0.08), "metal_white_rust", base=True, c=0.03, step=0.6)
    v.sign("ice", 1.4, 0.48, 0.803, 0.42, nx=3)
    with v.at(0, 0.4, 1.06):
        v.box(1.62, 0.82, 0.07, (0, 0, 0), "metal_blue", base=True, c=0.02)
        for s, a in ((-1, 0), (1, 0)):
            with v.at(s * 0.4, -0.36, 0.07, rx=9 if s < 0 else 34):
                v.box(0.76, 0.7, 0.05, (0, 0.35, 0.02), "metal_white_rust", c=0.015, uvrand=True)
                v.box(0.2, 0.03, 0.04, (0, 0.71, 0.05), "chrome")


def rifle(v, L=1.1):
    v.rod((0.1, 0, 0), (L * 0.58, 0, 0.0), 0.014, 5, "iron_dark")
    v.box(0.3, 0.035, 0.06, (0.0, 0, -0.015), "iron_dark")
    v.board((0.05, 0, -0.03), (0.34, 0, -0.03), 0.045, 0.045, "planks_raw", up=(0, 0, 1))
    v.board((-0.12, 0, -0.025), (-0.46, 0, -0.09), 0.1, 0.035, "planks_raw", up=(0, 1, 0))


def BUILD(_):
    s = kit.Structure("gas_station", seed=5, reach=3.2)
    v, c, vc = s.v, s.c, s.vc

    # ---------- forecourt: cast slabs with open joints, one of them cracked through
    xs, ys = linspace(-9.0, 9.0, 5), [-12.0, -8.2, -4.2, -0.4, 3.0, 6.9, 11.0]
    for i in range(4):
        for j in range(6):
            o = rect(xs[i] + 0.012, ys[j] + 0.012, xs[i + 1] - 0.012, ys[j + 1] - 0.012)
            m = "concrete_floor" if (i in (1, 2) and j in (1, 2)) else "concrete_dirty"
            out = [j == 0, i == 3, j == 5, i == 0]          # sides of this slab where the sand begins
            if any(out):
                q = []
                for k in range(4):
                    a, b = o[k], o[(k + 1) % 4]
                    if out[k]:
                        e = [(x, y) for x, y in kit.ragged(a, b, 0.16, 0.5, i * 13 + j * 5 + k)]
                        nx, ny = ((0, 1), (-1, 0), (0, -1), (1, 0))[k]
                        q += [(x + nx * 0.14, y + ny * 0.14) for x, y in e]
                    else:
                        q.append(a)
                if (i, j) in ((3, 5), (0, 0)):              # a corner is gone altogether
                    c0 = o[2] if i else o[0]
                    q = [p for p in q if math.hypot(p[0] - c0[0], p[1] - c0[1]) > 1.25]
                rag = q
            else:
                rag = None
            if (i, j) in ((1, 5), (2, 4), (1, 0)):
                a, b = o[0], o[2]
                q = kit.ragged((lerp(o[0][0], o[1][0], 0.3), o[0][1]), (lerp(o[3][0], o[2][0], 0.75), o[2][1]), 0.35, 0.5, i * 7 + j)
                q.append((lerp(o[3][0], o[2][0], 0.75), o[2][1]))
                w = 0.022
                for poly, dz, ry in (([o[0]] + [(x - w, y) for x, y in q] + [o[3]], 0.0, 0.12), ([(x + w, y) for x, y in reversed(q)] + [o[1], o[2]], -0.004, -0.1)):
                    with v.at(0, 0, 0.03 + dz):
                        v.slab(kit.ccw(poly), 0.35, m, c=0.02, step=1.4, faces="ts")
                v.region(kit.offset(o, 0.02), (), "iron_dark", None, -0.02)
                continue
            with v.at(0, 0, 0.03 + v.rng.uniform(-0.004, 0.0)):
                v.slab(rag or o, 0.35, m, c=0.018, step=1.35, faces="ts")
    with c.part():
        o, b = rect(-9.0, -12.0, 9.0, 11.0), rect(-9.35, -12.35, 9.35, 11.35)
        c.face([(*p, 0.03) for p in o], out=(0, 0, 1))
        c.face([(*p, -0.35) for p in b], out=(0, 0, -1))
        for i in range(4):
            j = (i + 1) % 4
            c.face([(*o[i], 0.03), (*b[i], -0.35), (*b[j], -0.35), (*o[j], 0.03)], out=(b[i][0] + b[j][0], b[i][1] + b[j][1], 5))
    # broken edge of the concrete, so the slab does not end like a cake
    for k, (p, q) in enumerate((((-9.0, 11.0), (9.0, 11.0)), ((9.0, 11.0), (9.0, -12.0)), ((-9.0, -12.0), (-9.0, 11.0)), ((9.0, -12.0), (-9.0, -12.0)))):
        for t in (0.13, 0.36, 0.52, 0.81):
            t += v.rng.uniform(-0.05, 0.05)
            x, y = lerp(p[0], q[0], t), lerp(p[1], q[1], t)
            v.chunk(v.rng.uniform(0.12, 0.3), (x, y, 0.0), "concrete_dirty", flat=0.35)
    for x, y, r, k in ((0.3, 5.0, 1.5, 0.5), (-1.0, 7.8, 1.0, 0.35), (0.2, -5.0, 1.7, 0.6), (-0.6, -7.6, 1.1, 0.5), (6.6, 6.0, 1.1, 0.4), (-6.4, 4.0, 1.3, 0.4), (0.8, -2.4, 1.2, 0.4)):
        v.stain((x, y, 0.03), (r, r, 0.3), k)

    # ---------- walls
    coat = {"back": [(-4.0, 2.9, 0.75, 0.55, 3), (3.4, 1.0, 0.5, 0.8, 5), (6.3, 3.5, 0.5, 0.45, 8)],
            "right": [(-6.3, 2.7, 0.9, 0.6, 12), (-8.9, 0.8, 0.35, 0.6, 14)],
            "front": [(-3.0, 0.75, 0.16, 0.45, 21), (-6.75, 3.4, 0.18, 0.5, 23)],
            "left": [(-2.2, 1.4, 1.0, 0.8, 31), (-7.9, 3.3, 0.8, 0.5, 33), (-7.4, 0.55, 0.9, 0.4, 35)]}
    for k, (p0, p1) in SIDES.items():
        v.wall(p0, p1, -0.35, PAR, T, "plaster_white", "plaster_damaged", HOLES[k], TOP[k], 1.05, "plaster_white", "concrete", dmg=coat[k], cham=(0.05, 0.05),
               sill="concrete")
        c.wall(p0, p1, -0.35, 4.1, T, holes=HOLES[k])
        run = []        # parapet pieces that still stand
        for a, z in TOP[k] + [(TOP[k][-1][0], ROOF)]:
            if z > ROOF + 0.01:
                run.append((a, z))
            elif len(run) > 1:
                ax = 0 if k in ("back", "front") else 1
                q0, q1 = [run[0][0], p0[1]], [run[-1][0], p0[1]]
                if ax:
                    q0, q1 = [p0[0], run[0][0]], [p0[0], run[-1][0]]
                c.wall(q0, q1, ROOF - 0.1, PAR, T, top=run, mit=(False, False))
                run = []
    # roof and ceiling
    roof = rect(-BX + T, BY0 + T, BX - T, BY1 - T)
    v.region(roof, (), "roof_bitumen", 1.0, ROOF, grain=(1, 0, 0))
    v.region(rect(-2.5, BY0 + T, 2.5, BY1 - T), (), "concrete_dirty", 1.4, 4.0, down=True)
    v.region(rect(2.8, BY0 + T, BX - T, BY1 - T), (), "plaster_damaged", 1.4, 4.0, down=True)
    v.region(rect(-BX + T, BY0 + T, -2.8, BY1 - T), (), "planks_dark", 1.8, 4.05, down=True)
    c.box(2 * BX, BY1 - BY0, 0.27, (0, (BY0 + BY1) / 2, ROOF - 0.135))
    for x in (-6.4, 6.3):       # flashing strips and patches on the felt
        v.box(0.5, 7.6, 0.012, (x, -4.9, ROOF + 0.006), "roof_bitumen", grain=(0, 1, 0), wear=0.8, step=2)
    for x, y, a, b, r in ((-4.2, -3.2, 2.2, 1.4, 6), (3.6, -6.8, 1.8, 2.3, -9), (0.4, -7.8, 1.5, 1.1, 14)):
        with v.at(x, y, ROOF + 0.004, rz=r):
            v.slab(kit.rrect(-a / 2, -b / 2, a / 2, b / 2, 0.08, 2), 0.02, "roof_bitumen", c=0.008, step=1.0, z=0.012, grain=(0, 1, 0), faces="ts")
    # inside walls of the bay
    for x in (-2.65, 2.65):
        v.box(0.3, BY1 - BY0 - 2 * T, 4.0, (x, (BY0 + BY1) / 2, 2.0), "brick_painted", step=1.1, faces="xX")
        c.box(0.3, BY1 - BY0 - 2 * T, 4.2, (x, (BY0 + BY1) / 2, 1.9))

    # ---------- shop front
    bars = "steel_brushed"
    with v.facing((5.55, BY1, 0.78), (0, 1)):
        parts.window(v, 2.1, 2.22, 2, 1, bars, 0.1, ("broken", "ok"), 3, "concrete", 0.05, 0.06)
    with v.facing((BX, -2.65, 0.78), (1, 0)):
        parts.window(v, 3.7, 2.22, 3, 1, bars, 0.1, ("ok", "shards", "ok"), 4, "concrete", 0.05, 0.06,
                     boards=((-0.75, 0.35, 0.78, 0.62, 0.24), (-0.72, 1.35, 0.74, 1.12, 0.2, "planks_dark"), (-0.8, 1.72, 0.7, 1.86, 0.22)))
    with v.facing((3.675, BY1, 0.03), (0, 1)):
        parts.door(v, 1.05, 2.72, "metal_red", 38, 1, "steel_brushed", 0.1, panes="broken", kick=True, panels=False)
        parts.pane(v, -0.4, 2.25, 0.4, 2.6, -0.1, "ok")
    with v.facing((5.1, BY0, 1.5), (0, -1)):
        parts.window(v, 1.2, 1.0, 1, 1, "metal_dark_rust", 0.1, ("shards",), 6)
        for i in range(5):
            v.rod((-0.48 + i * 0.24, 0.02, -0.02), (-0.48 + i * 0.24, 0.02, 1.02), 0.013, 5, "metal_dark_rust")
    with v.facing((-BX, -5.5, 2.05), (-1, 0)):
        parts.window(v, 2.2, 0.9, 3, 1, "metal_dark_rust", 0.1, ("ok", "broken", "ok"), 9)
    for p, n, w, a, sg in (((BX, -7.825, 0.03), (1, 0), 0.95, 0, None), ((-5.2, BY0, 0.03), (0, -1), 1.0, 72, None)):
        with vc.facing(p, n):
            parts.door(v, w, 2.17, "metal_green", a, -1, "metal_dark_rust", 0.1, kick=True)
    c.box(0.06, 0.95, 2.17, (BX - 0.1, -7.825, 1.1))
    with vc.facing((-4.9, BY1, 0.03), (0, 1)):
        with vc.at(0, -0.08, 0):
            parts.shutter(v, 3.2, 3.07, 0.0, "metal_grey", 0.115, 0.16, 3, box=False)
            c.box(3.2, 0.08, 3.07, (0, 0, 0), base=True)
    # rolled up shutter over the drive-through bay, one end slipped
    with v.at(0, BY1 - 0.5, 3.79, ry=0.8):
        v.cyl(0.2, 4.9, (-2.45, 0, 0), 14, "metal_grey", axis=(1, 0, 0), step=1.0)
        for x in (-2.4, 2.4):
            v.box(0.05, 0.44, 0.44, (x, 0, 0), "metal_dark_rust", c=0.01)
    # enamel panels along the foot of the shop, two missing
    for (a0, a1, p, n, skip) in ((4.32, 6.95, lambda a: (a, BY1), (0, 1), (1,)), (-9.3, -8.35, lambda a: (BX, a), (1, 0), ()), (-7.3, -0.4, lambda a: (BX, a), (1, 0), (2,)),
                                 (-3.25, -2.55, lambda a: (a, BY1), (0, 1), ()), (-6.95, -6.55, lambda a: (a, BY1), (0, 1), ())):
        k = max(1, round((a1 - a0) / 1.15))
        for i in range(k):
            if i in skip:
                continue
            m = lerp(a0, a1, (i + 0.5) / k)
            with v.facing((*p(m), 0.05), n):
                with v.at(0, 0, 0, ry=v.rng.uniform(-0.4, 0.4)):
                    v.box((a1 - a0) / k - 0.02, 0.025, 0.68, (0, 0.012, 0.34), "metal_red", c=0.008, faces="xXYzZ", uvrand=True, step=0.7)
    # speed lines round the corner
    for z in (3.27, 3.41, 3.55):
        path = [(2.85, BY1 + 0.0, z), (BX, BY1, z), (BX, -6.9 + (z - 3.27) * 4, z)]
        v.sweep([(0.0, -0.045), (0.035, -0.035), (0.035, 0.035), (0.0, 0.045)], list(reversed(path)), "metal_red", wear=0.6)

    # ---------- what hangs on the outside
    with v.facing((0, BY1, 0), (0, 1)):
        v.box(4.7, 0.05, 0.92, (0, 0.03, 4.12), "planks_dark", grain=(1, 0, 0))
        v.sign("garage", 4.55, 0.86, 0.057, 3.69, nx=4)
    parts.gutter(v, (-7.0, BY0, 3.98), (-2.7, BY0, 3.94), (0, -1))
    parts.gutter(v, (2.75, BY0, 3.95), (7.0, BY0, 3.98), (0, -1))
    parts.downpipe(v, (-6.75, BY0), 3.95, 0.12, (0, -1))
    parts.downpipe(v, (6.75, BY0), 3.95, 0.9, (0, -1), kick=0.05)
    with v.facing((-3.6, BY0, 0), (0, -1)):
        parts.meter(v, 1.55, 2.1)
    with vc.facing((3.65, BY0, 2.2), (0, -1)):
        parts.aircon(v, seed=2)
        c.box(0.72, 0.5, 0.46, (0, 0.25, 0.23))
    with v.facing((-BX, -1.1, 1.35), (-1, 0)):
        v.sign("no_smoking", 0.62, 0.83, 0.02, 0, nx=1)
        v.box(0.64, 0.014, 0.85, (0, 0.01, 0.415), "metal_dark_rust")
    parts.vent_pipe(v, -6.2, -8.4, ROOF, 0.8)
    parts.vent_pipe(v, -5.8, -8.55, ROOF, 0.45)
    parts.vent_pipe(v, 6.3, -7.9, ROOF, 0.6, lean=9)
    parts.roof_vent(v, -6.0, -1.5, ROOF)
    parts.roof_vent(c, -6.0, -1.5, ROOF)
    parts.antenna(v, 6.4, -8.6, ROOF, 2.4, 3)
    with vc.at(5.3, -8.0, ROOF, rz=4):      # swamp cooler in the corner of the roof
        c.box(1.15, 1.15, 1.0, (0, 0, 0), base=True)
        v.box(1.1, 1.1, 0.8, (0, 0, 0.12), "metal_white_rust", base=True, c=0.03, step=0.6)
        for a in range(4):
            with v.at(rz=a * 90):
                for i in range(6):
                    with v.at(0, 0.556, 0.26 + i * 0.1, rx=-30):
                        v.box(0.86, 0.004, 0.085, (0, 0, 0), "metal_grey", wear=0.5)
                v.box(0.08, 0.08, 0.14, (0.48, 0.48, 0), "metal_dark_rust", base=True)

    # ---------- canopy
    O = [(-8.0, CY0), (8.0, CY0)] + [(8.0 - 1.3 + 1.3 * math.cos(a), CY1 - 1.3 + 1.3 * math.sin(a)) for a in linspace(0, math.pi / 2, 7)] + \
        [(-8.0 + 1.3 - 1.3 * math.sin(a), CY1 - 1.3 + 1.3 * math.cos(a)) for a in linspace(0, math.pi / 2, 7)]
    inner = kit.offset(O, 0.09)
    with v.part():
        v.region(kit.dens(inner, 1.0), (), "corrugated", 1.0, CZ1, grain=(0, 1, 0))
        OO = kit.dens(O, 1.0)
        II = kit.offset(OO, 0.09)
    gone = lambda x, y: y > 8.6 and -6.9 < x < -3.4          # the fascia is torn off here
    n = len(OO)
    P2 = kit.dens(inner, 1.0)
    bands = [(5.4, 0.09, 5.35, 0.0, "metal_white_rust", 1.0), (5.35, 0.0, 5.22, 0.0, "metal_white_rust", 0.0), (5.22, 0.0, 5.20, -0.035, "metal_red", 1.0),
             (5.20, -0.035, 5.05, -0.035, "metal_red", 0.0), (5.05, -0.035, 5.03, 0.0, "metal_red", 1.0), (5.03, 0.0, 4.84, 0.0, "metal_white_rust", 0.1),
             (4.84, 0.0, 4.80, 0.05, "metal_white_rust", 1.0)]
    with v.part():
        for za, da, zb, db, m, w in bands:
            A, B = (kit.offset(OO, da) if da else OO), (kit.offset(OO, db) if db else OO)
            u = 0.0
            for i in range(n):
                j = (i + 1) % n
                L = math.hypot(OO[j][0] - OO[i][0], OO[j][1] - OO[i][1])
                mx, my = (OO[i][0] + OO[j][0]) / 2, (OO[i][1] + OO[j][1]) / 2
                if not (gone(mx, my) and zb < 5.3):
                    v.face([(*A[i], za), (*B[i], zb), (*B[j], zb), (*A[j], za)], m, [(u, za), (u, zb), (u + L, zb), (u + L, za)], wear=w,
                           out=(OO[j][1] - OO[i][1], OO[i][0] - OO[j][0], 0.2 if za > 5.36 else 0))
                u += L
    # ceiling panels, some down; dark steel shows above them
    miss = [(-6.0, 6.95, -4.0, 8.95), (-1.0, 4.95, 1.0, 6.95), (1.0, 4.95, 2.0, 6.95), (4.0, 0.95, 6.0, 2.95)]
    ceil = kit.offset(O, 0.05)
    v.region(kit.dens(ceil, 1.2), [kit.dens(rect(*m), 1.2) for m in miss], "metal_white_rust", 1.2, CZ0, down=True)
    v.region(kit.offset(O, 0.12), (), "metal_dark_rust", 2.4, CZ1 - 0.04, down=True)
    v.region(rect(-7.0, 5.9, -2.6, 9.23), [rect(*miss[0])], "metal_dark_rust", None, CZ0 + 0.03)
    for x0, y0, x1, y1 in miss:
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            v.face([(*a, CZ0), (*b, CZ0), (*b, CZ0 + 0.05), (*a, CZ0 + 0.05)], "metal_white_rust", wear=0.8, out=((y0 + y1) / 2 * 0 + (x0 + x1) / 2 - (a[0] + b[0]) / 2, (y0 + y1) / 2 - (a[1] + b[1]) / 2, 0))
    for y in (1.6, 2.9, 5.6, 7.6, 8.4):
        v.ibeam((-7.7, y, 5.2), (7.7, y, 5.2), 0.14, 0.3, 0.02, 0.02, "metal_dark_rust")
    for x in (-5.0, 0.0, 5.0):
        v.ibeam((x, -0.4, 5.03), (x, 9.0, 5.03), 0.1, 0.12, 0.015, 0.015, "metal_dark_rust")
    with v.at(-4.06, 8.99, 4.79, rx=-58, ry=-2, rz=180):       # panel still holding on by one side
        v.sheet(1.9, 1.9, "metal_white_rust", 0.02, 3, 3, bend=lambda x, y: -0.16 * (y / 1.9) ** 2)
    with v.at(-3.6, 9.36, 5.1, rz=0, ry=61):        # fascia strip hanging from its last rivet
        v.box(2.9, 0.03, 0.5, (1.45, 0, -0.2), "metal_white_rust", c=0.008, uvrand=True, step=1.0)
        v.box(2.9, 0.03, 0.17, (1.45, 0.03, -0.14), "metal_red", c=0.008, uvrand=True)
    for x, y, lit, d in ((-2.6, 1.8, True, 0), (2.6, 3.9, True, 0), (-2.6, 6.0, False, 7), (2.6, 8.0, True, 0), (6.6, 4.4, False, 0), (-6.6, 3.4, True, 0)):
        with v.at(x, y, CZ0, rz=90):
            parts.tube_light(v, 1.5, lit, d)
    # collision: one closed plate, front corners rounded as seen
    with c.part():
        k = len(O)
        c.face([(*p, CZ1) for p in O], out=(0, 0, 1))
        c.face([(*p, CZ0) for p in O], out=(0, 0, -1))
        for i in range(k):
            a, b = O[i], O[(i + 1) % k]
            c.face([(*a, CZ1), (*a, CZ0), (*b, CZ0), (*b, CZ1)], out=(b[1] - a[1], a[0] - b[0], 0))

    # ---------- islands, posts, pumps
    for sx in (-1, 1):
        x = 4.0 * sx
        o = kit.rrect(x - 0.7, 0.9, x + 0.7, 8.7, 0.65, 4)
        q = kit.offset(o, 0.16)
        for g in (v, c):
            with g.part():
                if g is v:
                    g.region(kit.dens(q, 0.8), (), "concrete_floor", 0.8, 0.17)
                else:
                    g.face([(*p, 0.17) for p in q], out=(0, 0, 1))
                    g.face([(*p, -0.1) for p in o], out=(0, 0, -1))
                A, B = kit.dens(q, 0.8 if g is v else None), None
                if g is v:
                    B = kit.offset(A, -0.16)
                    for i in range(len(A)):
                        j = (i + 1) % len(A)
                        m = "metal_yellow_rust" if (i // 2) % 2 else "concrete_dirty"
                        g.face([(*A[i], 0.17), (*B[i], 0.02), (*B[j], 0.02), (*A[j], 0.17)], m, out=(A[j][1] - A[i][1], A[i][0] - A[j][0], 1), wear=0.5)
                else:
                    for i in range(len(q)):
                        j = (i + 1) % len(q)
                        g.face([(*q[i], 0.17), (*o[i], -0.1), (*o[j], -0.1), (*q[j], 0.17)], out=(q[j][1] - q[i][1], q[i][0] - q[j][0], 1))
        for y in (1.9, 7.7):
            c.box(0.34, 0.34, 4.8, (x, y, 0.1), base=True)
            with v.at(x, y, 0.17):
                v.lathe([(0.3, 0), (0.3, 0.05), (0.2, 0.07), (0.165, 0.2)], 12, "metal_dark_rust", wear=[0, 0.8, 0.3])
                v.lathe([(0.16, 0.18), (0.16, 0.7), (0.16, 1.15)], 14, "metal_red")
                v.lathe([(0.175, 1.13), (0.175, 1.19), (0.16, 1.2)], 14, "chrome", wear=[0.4, 1])
                v.lathe([(0.16, 1.2), (0.16, 2.3), (0.16, 3.4), (0.16, 4.35)], 14, "metal_white_rust")
                v.lathe([(0.16, 4.3), (0.24, 4.5), (0.34, 4.64)], 14, "metal_white_rust", wear=0.4)
                for a in range(6):
                    v.bolt((0.25 * math.cos(a * 1.047), 0.25 * math.sin(a * 1.047), 0.05), r=0.022, h=0.025)
    for x, y, r, st in ((4.0, 3.9, 90, "ok"), (4.0, 5.8, 90, "dropped"), (-4.0, 5.8, -90, "globeless")):
        with vc.at(x, y, 0.17, rz=r + v.rng.uniform(-3, 3)):
            pump(v, c, st)
    with vc.at(-5.35, 3.55, 0.27, rx=-88, rz=62):       # this one lost an argument with a car
        pump(v, c, "globeless")
    with v.at(-4.0, 3.9, 0.17):
        v.box(0.78, 0.52, 0.05, (0, 0, 0), "iron_dark", base=True)
        for i, (x, y) in enumerate(((-0.2, 0.1), (0.05, -0.08), (0.2, 0.12))):
            v.tube([(x, y, 0), (x, y, 0.16 + 0.05 * i), (x + 0.1, y + 0.04, 0.26 + 0.04 * i)], 0.02, 6, "metal_rust")
    for x, y in ((4.0, 1.25), (4.0, 8.35), (-4.0, 1.25), (-4.0, 8.35)):
        vc.cyl(0.085, 0.92, (x, y, 0.15), 10, "metal_yellow_rust")

    # ---------- sign on a gantry over the front edge of the canopy; cars go underneath
    w, h, z0, yy = 7.2, 2.11, 7.55, 8.75
    with v.at(0, yy, 0, ry=-1.1, rx=1.5):
        v.box(w + 0.16, 0.16, h + 0.16, (0, 0, z0 + h / 2), "metal_dark_rust", c=0.02, step=1.2)
        v.sign("earls_gas", w, h, 0.084, z0, nx=6, nz=2)
        for i in range(7):
            v.box(0.05, 0.07, h + 0.06, (-3.5 + i * 7.0 / 6, -0.11, z0 + h / 2), "metal_rust", uvrand=True)
        for x in (-2.4, 0.1, 2.5):
            with v.at(x, 0.0, z0 + h + 0.06):
                parts.lamp_gooseneck(v, 0.75, 0.4, 0.17, lit=x != 0.1)
    c.box(w + 0.16, 0.2, h + 0.16, (0, yy, z0 + h / 2 + 0.1))
    for x in (-3.3, 3.3):
        for g in (v, c):
            g.bar((x, yy - 0.12, CZ1 - 0.02), (x, yy - 0.12, z0 + h), 0.12, 0.12, "metal_rust", up=(0, 1, 0))
            g.bar((x, yy - 1.9, CZ1 - 0.02), (x, yy - 0.16, z0 + 0.5), 0.09, 0.09, "metal_rust", up=(0, 1, 0))
        v.box(0.32, 0.32, 0.02, (x, yy - 0.12, CZ1 + 0.01), "metal_dark_rust")
        v.box(0.28, 0.28, 0.02, (x, yy - 1.88, CZ1 + 0.01), "metal_dark_rust")
        for a, b in ((0.1, 0.1), (-0.1, 0.1), (0.1, -0.1), (-0.1, -0.1)):
            v.bolt((x + a, yy - 0.12 + b, CZ1 + 0.02))
    v.cable((3.3, yy - 0.1, 7.7), (5.4, -8.0, 5.2), 0.9, 0.014, 10)
    v.cable((-7.9, 1.2, 5.3), (-6.9, -4.2, 4.6), 0.25, 0.012, 6)

    # ---------- things people left
    with vc.facing((5.7, BY1, 0.03), (0, 1)):
        with vc.at(0.05, 0.06, 0, rz=3):
            ice_box(v, c)
    with vc.facing((-7.0, -2.3, 0.0), (-1, 0)):
        with vc.at(0, 0.05, 0.02, rz=-4, rx=1.5):
            parts.soda_machine(v, c)
    for x, y, n, tw in ((-7.85, -0.9, 4, 3), (-7.75, -0.05, 2, 9)):
        for i in range(n):
            parts.tyre(v, 0.36 + v.rng.uniform(-0.02, 0.03), 0.21, (x + v.rng.uniform(-0.05, 0.05), y + v.rng.uniform(-0.05, 0.05), 0.14 + i * 0.21), n=14)
        c.cyl(0.38, n * 0.21, (x, y, 0.03), 8)
    parts.tyre(v, 0.36, 0.21, (-7.3, 0.35, 0.37), (0.94, 0.05, 0.3), n=14)

    # ---------- inside the bay: tools on the walls, floor kept clear
    with v.facing((2.5, -4.8, 0), (-1, 0)):
        v.box(3.0, 0.03, 1.1, (0, 0.016, 1.75), "plywood")
        for i in range(9):
            x, h_ = -1.3 + i * 0.32, v.rng.uniform(0.25, 0.5)
            if i in (2, 5):
                continue
            v.box(0.03, 0.02, h_, (x, 0.045, 2.15 - h_ / 2), "iron_dark")
            v.box(0.08, 0.025, 0.07, (x, 0.045, 2.15 - h_), "steel")
        v.board((-1.6, 0.17, 2.62), (1.6, 0.17, 2.6), 0.3, 0.035, "planks_raw", up=(0, 0, 1))
        for x in (-1.3, 0.0, 1.3):
            v.bar((x, 0.0, 2.35), (x, 0.28, 2.58), 0.03, 0.03, "metal_dark_rust")
        for i in range(8):
            parts.can(v, -1.4 + i * 0.36 + v.rng.uniform(-0.08, 0.08), 0.16, 2.635, v.rng.uniform(0.07, 0.1), v.rng.uniform(0.16, 0.28),
                      v.rng.choice(("metal_red", "metal_yellow_rust", "metal_blue", "metal_white_rust")), 8)
    for y in (-7.9, -7.2):
        parts.tyre(v, 0.38, 0.22, (-2.36 + (0.1 if y > -7.5 else 0), y, 0.4), (0.985, 0.02, 0.17), n=14)
    for x, y in ((-1.3, -3.2), (1.3, -6.4)):
        with v.at(x, y, 4.0):
            parts.tube_light(v, 1.5, x < 0, 0 if x < 0 else 5)

    # ---------- inside the shop
    v.box(2.6, 0.6, 1.0, (5.35, -5.6, 0.03), "planks_white", base=True, uvrand=True, step=0.9, c=0.01)
    v.box(2.8, 0.75, 0.05, (5.35, -5.6, 1.03), "planks_dark", base=True, grain=(1, 0, 0), c=0.012)
    c.box(2.8, 0.7, 1.05, (5.35, -5.6, 0.03), base=True)
    v.box(0.42, 0.36, 0.26, (5.9, -5.6, 1.08), "steel", base=True, c=0.05, taper=(0.9, 0.6))
    v.box(0.34, 0.1, 0.12, (5.9, -5.7, 1.33), "steel", base=True, c=0.02)
    for x, y, r, sd in ((4.6, -2.7, 90, 3), (6.1, -3.4, 84, 5)):
        with vc.at(x, y, 0.03, rz=r):
            parts.shelf_unit(v, 1.8, 1.5, 0.42, 4, seed=sd, stock=0.45)
            parts.shelf_unit(c, 1.8, 1.5, 0.42)
    with v.facing((2.8, -4.4, 1.3), (1, 0)):        # guns: mostly outlines where guns were
        v.box(2.6, 0.03, 1.5, (0, 0.016, 0.75), "planks_dark", grain=(1, 0, 0))
        for i, z in enumerate((0.25, 0.55, 0.85, 1.2)):
            for x in (-0.5, 0.45):
                v.box(0.03, 0.12, 0.04, (x, 0.09, z - 0.05), "planks_raw")
            if i in (1, 3):
                with v.at(0, 0.1, z):
                    rifle(v)
    with v.at(4.9, -1.9, 4.0, rz=90):
        parts.tube_light(v, 1.5, True, 0)
    with v.at(5.6, -4.6, 4.0, rz=90):
        parts.tube_light(v, 1.5, False, 12)
    parts.rubble(v, [(4.4, -1.6, 6.6, -0.8), (4.6, -0.2, 6.6, 0.1)], (0.03, 0.09), 14, ("glass_dirty", "plaster_damaged"), 5, 0.04)
    parts.rubble(v, [(2.9, -10.1, 7.2, -9.5), (7.1, -6.4, 7.7, -4.6), (-7.6, -8.4, -7.1, -6.6)], (0.06, 0.2), 22, ("plaster_damaged", "brick_old", "concrete_cracked"), 8, 0.03)
    parts.rubble(v, [(-6.6, 8.2, -3.4, 9.8)], (0.04, 0.1), 5, ("metal_white_rust",), 9, 0.03)
    return s
