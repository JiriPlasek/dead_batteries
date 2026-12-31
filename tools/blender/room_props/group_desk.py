"""Group 4, Dale's counter: monitor with a separate screen, desk fan, account book, jar, radio (set desk). group_desk.py [--quick]

The monitor's body is a Poly Haven scan (television_02, CC0); everything else is made here."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roomkit import *       # noqa: E402,F401,F403
from roomkit import CM, M4, MM, Combo, Geo, Part, Prop, Sh, after, argv, bake, ball, bare, bounds, box, bpy, catmull, circle, cloth, cyl, dirty, flatmap, game, glass, grid, join, lathe, lin, lit, math, mm, np, \
    painted, plastic, plate, printed, reset, rod, rrect, scan, sweep, thicken, torus, tube, wood, FRONT, PI, TAU, R, T, Vector         # noqa: E402
import bmesh                 # noqa: E402
from mathutils.bvhtree import BVHTree           # noqa: E402

rng = np.random.default_rng


def desk_materials():
    lit("screen", "#26302c", 0.35, 0.12)                                        # whoever wants a picture on it swaps this material: uv 0..1, top left = 0, 0 in the game
    bare("steel", "#b1ada4", 0.26, rust=0.12, dirt=0.7, dust=0.1)
    bare("wire", "#a9a59b", 0.32, rust=0.45, dirt=0.9, dust=0.35)
    bare("brass", "#b08a4a", 0.32, rust=0.0, dirt=0.9, dust=0.1)
    bare("copper_coin", "#7c4a2c", 0.42, rust=0.0, dirt=1.0, dust=0.0)
    bare("silver_coin", "#a09c92", 0.36, rust=0.0, dirt=1.0, dust=0.0)
    plastic("black_plastic", "#141311", 0.42, dirt=0.5, dust=0.3)
    plastic("cable", "#1b1a18", 0.55, dirt=0.5, dust=0.2)
    painted("fan_enamel", "#5d6f68", "#4a4038", 0.34, wear=0.9, r=0.0014, rust=0.4, dirt=0.9, dust=0.4)
    painted("fan_blade", "#b3a684", "#5a5048", 0.38, wear=0.7, r=0.0012, rust=0.3, dirt=1.2, dust=0.8)
    painted("tin_red", "#7a1f16", "#a59f92", 0.40, wear=0.8, r=0.001, rust=0.4, dirt=0.8, dust=0.3)
    for n, r in (("fan_badge", 0.35), ("fan_switch", 0.5), ("tape_not3", 0.8), ("tape_telly", 0.8), ("vigil", 0.4), ("radio_dial", 0.10), ("jar_label", 0.8), ("jar_label_2", 0.8), ("ledger_label", 0.85)):
        printed(n, n + ".png", r, dirt=0.25, paper="#8a7a5a", wear=0.3)
    glass("glass_clear", "#cfdcd4", 0.13, 0.05)
    s = Sh("page")                                                              # both pages in one picture each
    for n in ("ledger_l", "ledger_r"):
        s = Sh(n)
        c, _ = s.img(n + ".png", extend="EXTEND")
        s.out(s.shade(c, 0.92), 0.88, 0.0, s.noise(300, 3), 0.10)
    s = Sh("page_edge")
    l = s.math("SINE", s.mul(s.local(2), 5200.0))                                   # noqa: E741
    c = s.shade(s.mix(lin("#c3b68e"), lin("#8f7c55"), s.ss(0.35, 0.8, s.noise(40, 4))), s.add(0.80, s.mul(s.add(l, 1.0), 0.12)))
    s.out(c, 0.92, 0.0, l, 0.25, depth=0.0005)
    cloth("book_cloth", "#5a1c18", "#431512", 1500, 0.9, dirt=0.9)
    s = Sh("book_leather")
    c, ro = dirty(s, s.shade(lin("#2c1c12"), s.add(0.7, s.mul(s.noise(180, 5), 0.6))), 0.55, amount=0.6, dust=0.2)
    s.out(c, ro, 0.0, s.noise(420, 4), 0.35)
    s = Sh("ribbon")
    s.out(lin("#6b1a14"), 0.8, 0.0, s.noise(900, 2), 0.2)
    plastic("biro_clear", "#8d99a0", 0.2, dirt=0.3)
    plastic("biro_blue", "#1d3478", 0.35, dirt=0.4)
    # radio
    s = Sh("leatherette")
    c, ro = dirty(s, s.shade(lin("#2b1d14"), s.add(0.75, s.mul(s.noise(60, 4), 0.5))), 0.5, amount=0.8, dust=0.3)
    e = s.mul(s.ss(0.45, 0.62, s.add(s.mul(s.edge(0.0016), 0.62), s.mul(s.noise(90, 5, 0.7), 0.42))), 0.9)
    s.out(s.mix(c, lin("#8d7350"), e), ro, 0.0, s.vor(900).outputs["Distance"], 0.4)
    s = Sh("radio_face")
    c, ro = dirty(s, s.mix(lin("#b9a983"), lin("#8f7a50"), s.ss(0.35, 0.8, s.noise(8, 4))), 0.45, amount=0.9, dust=0.3)
    q = s.ss(0.60, 0.63, s.noise(30, 3, 0.35, seed=21.0))                              # somebody painted a ceiling next to it
    s.out(s.mix(c, lin("#d9d0ba"), q), s.mixf(ro, 0.75, q), 0.0, q, 0.3)
    s = Sh("grille")                                                             # punched metal with cloth behind
    p = 3.4 * MM
    fx = lambda i, o=0.0: s.sub(s.math("FRACT", s.add(s.mul(s.local(i), 1 / p), o)), 0.5)                                   # noqa: E731
    d0 = s.math("SQRT", s.add(s.math("POWER", fx(0), 2.0), s.math("POWER", fx(2), 2.0)))
    d1 = s.math("SQRT", s.add(s.math("POWER", fx(0, 0.5), 2.0), s.math("POWER", fx(2, 0.5), 2.0)))
    h = s.ss(0.26, 0.21, s.math("MINIMUM", d0, d1))
    c, ro = dirty(s, s.shade(lin("#9a8d6c"), s.add(0.85, s.mul(s.noise(50, 4), 0.3))), 0.4, amount=0.9, dust=0.35)
    s.out(s.mix(c, lin("#120d08"), h), s.mixf(ro, 0.95, h), s.mul(s.inv(h), 0.8), s.inv(h), 0.8, depth=0.0008)
    s = Sh("needle")
    s.out(lin("#c22a14"), 0.4)
    wood("handle", "#3a2414", "#6f4a2a", 0.4, wear=0.7, axis=(14, 1, 14), scale=30, varnish=0.4)


# ---------------------------------------------------------------- monitor

def crt():
    k = 0.72
    M = np.asarray(R("z", 180), float) @ np.diag((k, k, k, 1.0))
    M = np.asarray(T(0, 0.012, 0), float) @ M
    ob = scan("television_02", None, m=M)
    t = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    x0, x1, z0, z1 = -0.1135, 0.1135, 0.1030, 0.2670                             # the opening, and a little under its frame
    nx, nz = 12, 9
    zc = (z0 + z1) / 2
    q = [(x, z, t.ray_cast(Vector((x, 1.0, z)), Vector((0, -1, 0)))[0].y) for x in np.linspace(-0.105, 0.105, 11) for z in np.linspace(0.110, 0.260, 9)]
    q = np.array(q)
    form = lambda x, z: np.stack([x * 0 + 1.0, x ** 2, (z - zc) ** 2, z - zc, (x * (z - zc)) ** 2], -1)                               # noqa: E731
    fit = np.linalg.lstsq(form(q[:, 0], q[:, 1]), q[:, 2], rcond=None)[0]        # the glass bulges like this
    bm = bmesh.new()                                                            # the scan's own glass goes
    bm.from_mesh(ob.data)
    old = [f for f in bm.faces if abs(f.calc_center_median().x) < 0.1135 and 0.1030 < f.calc_center_median().z < 0.2675 and 0.064 < f.calc_center_median().y < 0.1005 and f.normal.y > 0.5]
    print("GLASS", len(old), "faces off")
    bmesh.ops.delete(bm, geom=old, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()

    def at(u, v):
        x, z = x0 + (x1 - x0) * u, z0 + (z1 - z0) * v
        return (x, float(form(np.float64(x), np.float64(z)) @ fit) + 0.0004, z)
    P = [at(i / nx, j / nz) for j in range(nz + 1) for i in range(nx + 1)]
    F = [(j * (nx + 1) + i + 1, j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1) for j in range(nz) for i in range(nx)]
    scr = Geo(np.array(P), F, "screen", 180)
    front = max(p[1] for p in P)
    tp = plate(np.array([(-33, 0), (33, 0), (33, 13), (-33, 13)], float), 0.25, 0, mat="tape_telly").rot("x", 90).rot("z", 180)
    y = t.ray_cast(Vector((0.08, 1.0, 0.030)), Vector((0, -1, 0)))[0].y * 1000
    tp = tp.rot("y", 2.2).move(66, y + 0.1, 24)
    pl = plate(np.array([(-36, 0), (36, 0), (36, 8), (-36, 8)], float), 0.7, 0, mat="vigil").rot("x", 90).rot("z", 180).move(99, 93.1, 64.3)          # over the name it came with
    lead = tube(catmull([(-60, -145, 60), (-70, -178, 40), (-30, -205, 5), (60, -200, 4), (130, -215, 4)], 5), 3.2, 6, mat="cable")
    print("SCREEN", [round(q, 4) for q in (x0, x1, z0, z1)], "front", round(front, 4))
    return Prop("crt_monitor", [Part(ob, dens=0.85), Part(scr, maps={"screen": FRONT((x1 - x0) * 1000, (z1 - z0) * 1000, z0 * 1000)}),
                                Part(mm([tp, pl]), maps={"tape_telly": after(T(66 * MM, 0, 24 * MM) @ R("y", 2.2), FRONT(66, 13)), "vigil": FRONT(72, 8, 64.3, 99)}, dens=1.6), Part(mm(lead), dens=0.25)],
                "Nine inch security monitor. Its glass is a surface of its own, material 'screen', uv 0..1 over the whole picture.", screen=[round(x1 - x0, 3), round(z1 - z0, 3)])


# ---------------------------------------------------------------- fan

def fan():
    H, RC = 232.0, 124.0                                                        # height of the axis, radius of the cage
    g = [lathe([(0, 0), (76, 0), (80, 3), (80, 9), (74, 17), (48, 25), (22, 31), (15, 40), (13, 58), (0, 58)], 28, "fan_enamel", caps=(False, False), ang=40)]
    sw = join(box(72, 26, 16, 3, 1, "fan_enamel"), plate(np.array([(-34, -9), (34, -9), (34, 9), (-34, 9)], float), 0.5, 0, mat="fan_switch").move(z=8.0)).rot("x", -28).move(0, 66, 15)
    g.append(sw)
    keys = [box(9, 8, 7 if i != 1 else 3.5, 1.2, 1, "black_plastic").move(24.5 - i * 16.1, -3.5, 8 + (3.5 if i != 1 else 1.75)) for i in range(4)]
    g.append(join(*keys).rot("x", -28).move(0, 66, 15))
    tp = plate(np.array([(-13, -4), (13, -4), (13, 4), (-13, 4)], float), 0.2, 0, mat="tape_not3").move(-23.8, 5.0, 8.8).rot("x", -28).move(0, 66, 15)
    g.append(tp)
    g.append(rod((0, 0, 50), (0, -14, H - 44), 9.5, 12, "steel"))
    g.append(sweep([(-30, -14, H - 20), (-26, -14, H - 44), (26, -14, H - 44), (30, -14, H - 20)], [(9, 2.4), (-9, 2.4), (-9, -2.4), (9, -2.4)], up=(0, 1, 0), mat="fan_enamel", ang=40))
    motor = lathe([(0, -74), (20, -73), (38, -64), (48, -44), (50, -20), (48, 4), (40, 16), (16, 20), (13, 34), (0, 34)], 24, "fan_enamel", caps=(False, False), ang=46).rot("x", -90)
    g.append(motor.move(0, -36, H))
    for i in range(7):
        a = -60 + i * 20
        g.append(box(3, 0.8, 22, 0, 1, "black_plastic").move(0, -36 - 71.0, 0).move(0, 0, 0).rot("y", 0).move((i - 3) * 6.0, 0, H))
        del a
    # cage: two bowls of wire
    N = 22
    for s in (1, -1):
        dy = 24.0 if s > 0 else 20.0
        prof = [(20, dy + 8), (56, dy + 9), (92, dy + 4), (114, dy - 6), (RC, 0)]
        for i in range(N):
            t = i * TAU / N
            pts = catmull([(q * math.cos(t), s * y, q * math.sin(t)) for q, y in prof], 2)
            g.append(tube(pts, 0.95, 3, mat="wire", caps=False).move(0, 14, H))
        for q, y in ((56, dy + 9), (92, dy + 4)):
            g.append(torus(q, 1.1, 32, 3, "wire").rot("x", 90).move(0, 14 + s * y, H))
    g.append(torus(RC, 2.6, 36, 4, "wire").rot("x", 90).move(0, 14, H))
    g.append(lathe([(0, 2.6), (18, 2.4), (22, 0), (22, -2.5), (0, -2.5)], 24, "fan_enamel", caps=(False, False), ang=40).rot("x", -90).move(0, 14 + 32, H))
    g.append(plate(circle(17.5, 24), 0.3, 0, mat="fan_badge").rot("x", -90).move(0, 14 + 34.6, H))
    g.append(lathe([(21, -1.4), (21, 1.4)], 24, "fan_enamel", caps=(False, False)).rot("x", -90).move(0, 14 - 28, H))
    lead = tube(catmull([(0, -74, 7), (12, -110, 3), (70, -130, 3), (130, -112, 3), (180, -124, 3)], 5), 2.8, 6, mat="cable")
    sm = T(0, 66 * MM, 15 * MM) @ R("x", -28)
    maps = {"fan_badge": flatmap((17.5 * MM, 0, (H - 17.5) * MM), (-35 * MM, 0, 0), (0, 0, 35 * MM)), "fan_switch": after(sm, flatmap((34 * MM, 9 * MM, 0), (-68 * MM, 0, 0), (0, -18 * MM, 0))),
            "tape_not3": after(sm, flatmap(((-23.8 + 13) * MM, 9.0 * MM, 0), (-26 * MM, 0, 0), (0, -8 * MM, 0)))}
    body = Prop("desk_fan_body", [Part(mm(g), maps=maps, dens={None: 0.55, "wire": 0.22, "fan_badge": 1.8, "tape_not3": 1.6, "fan_switch": 1.1}), Part(mm(lead), dens=0.25)],
                "Table fan without its blades. hub: where desk_fan_blades goes, they turn about the axis that points to the front.", hub=game((0, 14 * MM, H * MM)))
    # blades, seen from the front they turn to the left
    b = [lathe([(0, 13), (10, 12), (17, 6), (19, -4), (18, -12), (0, -12)], 18, "fan_blade", caps=(False, False), ang=50).rot("x", -90)]

    def wing(u, v):
        q = 14 + 92 * u
        w = (0.30 + 0.62 * math.sin(min(1.0, u * 1.12) * PI * 0.62)) * (1 - 0.35 * max(0.0, u - 0.8) / 0.2)
        a = (v - 0.5) * w * 1.28 + 0.10 * u
        twist = math.radians(38 - 16 * u)
        x = q * a
        return (x * math.cos(twist) * 0.95, x * math.sin(twist) * 0.75, q * math.cos(a * 0.55))
    one = thicken(grid(wing, 7, 6, "fan_blade", ang=70), 1.0)
    for i in range(4):
        b.append(one.rot("y", 90 * i))
    blades = Prop("desk_fan_blades", Part(mm(b), dens=0.6), "The blades of desk_fan, origin in the hub, axis to the front.")
    return [body, blades], [Combo("desk_fan", [(body, np.eye(4)), (blades, np.asarray(T(0, 14 * MM, H * MM) @ R("y", 17), float))], "Table fan, all in one piece. Speed 3 is taped over.")]


# ---------------------------------------------------------------- account book

def ledger():
    W, D = 200.0, 290.0
    prof = [(1.5, 6.0), (6, 12.5), (16, 17.0), (36, 18.0), (80, 15.6), (140, 12.6), (185, 11.2), (201, 10.8)]
    P = catmull([(a, 0, b) for a, b in prof], 2)
    parts, maps = [], {}
    for s, n, k in ((1, "ledger_l", 1.0), (-1, "ledger_r", 0.82)):
        pts = np.array([(p[0], p[2] * k + (0 if s > 0 else 0.6)) for p in P])
        m = len(pts)
        V = [(s * x, y, z) for y in (-D / 2, -D / 6, D / 6, D / 2) for x, z in pts]
        F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(3) for i in range(m - 1)]
        if s < 0:
            F = [f[::-1] for f in F]
        parts.append(Geo(np.array(V), F, n, 180))
        for y, o in ((-D / 2, -1), (D / 2, 1)):                                   # edges of the paper
            v = [(s * x, y, z) for x, z in pts] + [(s * x, y, 3.0) for x, _ in pts]
            f = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)]
            if s * o > 0:
                f = [q[::-1] for q in f]
            parts.append(Geo(np.array(v), f, "page_edge", 30))
        x, z = pts[-1]
        v = [(s * x, -D / 2, 3.0), (s * x, D / 2, 3.0), (s * x, D / 2, z), (s * x, -D / 2, z)]
        parts.append(Geo(np.array(v), [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], "page_edge", 30))
        maps[n] = flatmap(((s * 101 + 100) * MM, D / 2 * MM, 0), (-W * MM, 0, 0), (0, -D * MM, 0))
        parts.append(box(208, D + 10, 3.0, 0.8, 1, "book_cloth").move(s * 105, 0, 1.5))
        for q in (1, -1):                                                       # leather corners
            parts.append(plate(np.array([(0, 0), (42, 0), (0, 42)], float)[::1], 3.5, 0.4, mat="book_leather").rot("z", {(1, 1): 180, (1, -1): 90, (-1, 1): -90, (-1, -1): 0}[(s, q)]).move(s * 209.6, q * (D / 2 + 5.4), -0.2))
    parts.append(box(9, D + 10, 3.6, 0.8, 1, "book_leather").move(0, 0, 1.6))
    parts.append(sweep(catmull([(3, -150, 6), (4, -60, 15), (-2, 60, 14), (8, 146, 10), (14, 166, 2), (18, 190, 0.8)], 4), [(4, 0.3), (-4, 0.3), (-4, -0.3), (4, -0.3)], up=(0, 0, 1), mat="ribbon", ang=60))
    # biro, lying where he stopped adding up
    b = join(rod((0, 0, 0), (0, 118, 0), 3.7, 6, "biro_clear"), rod((0, 118, 0), (0, 126, 0), 3.6, 6, "biro_blue"), rod((0, 0, 0), (0, -14, 0), 3.4, 6, "steel", 0.6), rod((0, 70, 0), (0, 118, 0), 4.3, 8, "biro_blue"),
             box(1.6, 34, 1.6, 0, 1, "biro_blue").move(0, 97, 5.4))
    parts.append(b.rot("z", 62).move(-60, 70, 19.6))
    return Prop("ledger", Part(mm(parts), maps=maps, dens={None: 0.35, "ledger_l": 1.0, "ledger_r": 1.0, "biro_clear": 0.6, "biro_blue": 0.6}), "Account book, open at the page that hurts, with a biro on it. To be read from the front.")


# ---------------------------------------------------------------- jar

def coin(r, h, m, n=10):
    return lathe([(0, h * 0.86), (r * 0.82, h * 0.86), (r * 0.88, h), (r, h), (r, 0), (0, 0)], n, m, caps=(False, False), ang=40)


def jar():
    q = rng(41)
    r, H = 58.0, 196.0
    gl = lathe([(0, 1.0), (50, 1.0), (56, 4), (r, 10), (r, 150), (56, 162), (47, 172), (45, 176), (45, H)], 28, "glass_clear", caps=(False, False), ang=60)
    lid = lathe([(48.6, H - 20), (48.6, H - 1), (47, H + 1), (0, H + 1)], 26, "tin_red", caps=(False, False), ang=40)
    slot = box(34, 4.4, 0.6, 0, 1, "black_plastic").move(4, 0, H + 1.05).rot("z", 12)
    heap = lathe([(0, 4), (52, 4), (54.5, 8), (54.5, 34), (46, 41), (24, 47), (0, 50)], 20, "copper_coin", caps=(False, False), ang=40)
    parts = [Part(mm([gl, lid, slot, heap]), dens={None: 0.45})]
    kinds = ((10.1, 1.65, "copper_coin"), (12.9, 1.85, "copper_coin"), (12.2, 1.85, "silver_coin"), (9.0, 1.7, "silver_coin"))
    at = [[] for _ in kinds]
    for i in range(28):                                                         # against the glass
        k = int(q.integers(0, 4))
        a, z = q.uniform(0, TAU), q.uniform(12, 32)
        at[k].append(np.asarray(T(0, 0, z * MM) @ R("z", math.degrees(a)) @ T(52.6 * MM, 0, 0) @ R("y", 90 + q.normal() * 9) @ R("z", q.uniform(0, 360)), float))
    for i in range(30):                                                         # on top of the heap
        k = int(q.integers(0, 4))
        a, d = q.uniform(0, TAU), 44 * math.sqrt(q.random())
        z = np.interp(d, (0, 24, 46), (50, 47, 41))
        at[k].append(np.asarray(M4(d * math.cos(a), d * math.sin(a), z - 0.6 + q.uniform(0, 2.5), q.uniform(0, 360), q.normal() * 13, q.normal() * 13), float))
    for (cr, h, m), l in zip(kinds, at):
        if l:
            parts.append(Part(mm(coin(cr, h, m)), l, dens=0.7))
    a1 = 110 / (r + 0.5) * 180 / PI
    a2 = 60 / (r + 0.5) * 180 / PI
    lab = [lathe([(r + 0.5, 78), (r + 0.5, 118)], 14, "jar_label", caps=(False, False), arc=math.radians(a1), start=math.radians(90 - a1 / 2)),
           lathe([(r + 0.5, 52), (r + 0.5, 67)], 9, "jar_label_2", caps=(False, False), arc=math.radians(a2), start=math.radians(96 - a2 / 2))]
    back = [thicken(x, 0.3, "ledger_label_back") for x in lab]
    del back
    parts.append(Part(mm(lab), maps={"jar_label": CM(78, 118, a1), "jar_label_2": CM(52, 67, a2, 96)}, dens=1.2))
    return Prop("jar_divorce", parts, "Sweet jar with a slot cut in its lid and a savings target.")


# ---------------------------------------------------------------- radio

def radio():
    W, D, H = 288.0, 76.0, 178.0
    g = [box(W, D, H, 9, 2, "leatherette").move(z=H / 2 + 3)]
    y = D / 2
    face = plate(rrect(W - 22, H - 22, 5, 2), 1.6, 0.5, mat="radio_face").rot("x", 90).rot("z", 180).move(0, y - 0.6, H / 2 + 3)
    g.append(face)
    dz = 119.0
    dial = plate(np.array([(-88, 0), (88, 0), (88, 44), (-88, 44)], float), 0.8, 0, mat="radio_dial").rot("x", 90).rot("z", 180).move(-34 + 0.0, y + 1.0, dz)
    g.append(dial)
    g.append(sweep([(sx * 89.5 - 34, 0, dz + 22 + sz * 23.5) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(-1.6, -1.4), (1.6, -1.4), (1.0, 1.4), (-1.0, 1.4)], closed=True, up=(0, 1, 0), mat="steel", ang=30).move(0, y + 1.8, 0))
    g.append(box(1.2, 0.8, 26, 0, 1, "needle").move(-54, y + 2.0, dz + 20))
    gr = plate(rrect(150, 88, 5, 2), 0.8, 0, mat="grille").rot("x", 90).rot("z", 180).move(-47, y + 0.8, 62)
    g.append(gr)
    g.append(sweep([(sx * 76 - 47, 0, 62 + sz * 45) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(-1.5, -1.2), (1.5, -1.2), (1.0, 1.4), (-1.0, 1.4)], closed=True, up=(0, 1, 0), mat="steel", ang=30).move(0, y + 1.4, 0))
    for i, (x, z, r) in enumerate(((92, 138, 17), (92, 92, 17), (66, 38, 9), (92, 38, 9), (118, 38, 9))):
        if i != 3:                                                              # one knob is a cork now
            k = join(lathe([(r + 1.5, 0), (r, 1.6), (r * 0.94, 12), (r * 0.8, 14), (0, 14)], 20 if r > 10 else 14, "black_plastic", caps=(False, False), ang=40), lathe([(0, 14.6), (r * 0.6, 14.4), (r * 0.66, 13.8)][::-1], 16, "steel", caps=(False, False), ang=40),
                     box(1.4, r * 0.8, 0.5, 0, 1, "needle").move(0, r * 0.45, 14.5))
            g.append(k.rot("z", (30, -50, 100, 0, 200)[i]).rot("x", -90).move(x, y + 0.8, z))
        else:
            g.append(lathe([(7, 0), (8, 16), (7.6, 17), (0, 17)], 12, "handle", caps=(False, False), ang=40).rot("x", -90).rot("z", 3).move(x, y + 0.6, z))
    for sx in (1, -1):
        g.append(cyl(6, 10, 14, 1, 1, "steel").rot("y", 90).move(sx * (W / 2 - 1), 0, H - 10))
        for sy in (1, -1):
            g.append(cyl(5, 4, 10, mat="black_plastic").move(sx * (W / 2 - 22), sy * (D / 2 - 14), 2))
    g.append(sweep(catmull([(-W / 2 - 4, 0, H - 10), (-W / 2 + 4, 0, H + 18), (-60, 0, H + 34), (60, 0, H + 34), (W / 2 - 4, 0, H + 18), (W / 2 + 4, 0, H - 10)], 4), [(8, 2.0), (-8, 2.0), (-8, -2.0), (8, -2.0)], up=(0, 1, 0), mat="leatherette", ang=40))
    # a coat hanger where the aerial was
    o = np.array((-W / 2 + 34, -D / 2 + 16, H + 2))
    hook = [(0, 0, 56), (0, 0, 84), (4, 1, 108), (-3, -1, 130), (0, 0, 153)]          # bent straight and pushed into the hole
    arc = [(-151 + 11 * math.cos(math.radians(a)), 0, 7 + 11 * math.sin(math.radians(a))) for a in (105, 145, 180, 225, 270)]
    tri = [(0, 0, 60), (-40, 0, 50)] + arc + [(-x, y_, z) for x, y_, z in arc[::-1]] + [(40, 0, 50), (0, 0, 60)]
    hang = [tube(catmull(hook, 3), 1.2, 5, mat="wire"), tube([(2.0 * math.cos(i * 1.9), 2.0 * math.sin(i * 1.9), 58 + i * 1.6) for i in range(12)], 1.1, 4, mat="wire")]
    w = [tube([(p[0], p[1], p[2]) for p in tri], 1.2, 5, mat="wire")]
    hang = join(*(hang + w)).rot("x", 180).move(z=150).rot("y", 14).rot("z", 24).move(*(o + (0, 0, -2)))
    g.append(hang)
    g.append(join(cyl(6, 8, 10, 0.8, 1, "steel"), box(12, 13, 6, 1, 1, "tape_not3").move(0, 0, 8)).move(*o))
    return Prop("radio", Part(mm(g), maps={"radio_dial": FRONT(176, 44, dz, -34)}, dens={None: 0.55, "radio_dial": 1.25, "wire": 0.25, "steel": 0.5}), "Murmur portable radio. A coat hanger does for an aerial, a cork for one of the knobs.", dial=game(((-34) * MM, y * MM, (dz + 22) * MM)))


def props():
    fb, combo = fan()
    return [crt()] + fb + [ledger(), jar(), radio()], combo


if __name__ == "__main__":
    ids, flags = argv()
    reset()
    desk_materials()
    P, more = props()
    if ids:
        P = [p for p in P if p.id in ids]
        more = []
    bake("desk", P, 2048, quick="--quick" in flags, combos=more)
