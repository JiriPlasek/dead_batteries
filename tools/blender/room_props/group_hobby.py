"""Group 2, first half: paint, brushes, glue, cutting mat, scalpel, solder stand, sprues and an open kit (set hobby). Built in millimetres. group_hobby.py [--quick]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roomkit import *       # noqa: E402,F401,F403
from roomkit import CM, M4, MM, TOP, Combo, Geo, Part, Prop, Sh, argv, bake, bare, box, catmull, circle, cloth, cyl, dirty, flatmap, glass, join, lathe, lin, loft, math, mm, np, on_floor, \
    painted, plastic, plate, printed, reset, rod, rrect, sweep, text, torus, tube, PI, TAU, R, T        # noqa: E402

rng = np.random.default_rng
DRAB = {1: ("#a32a1c", "signal red"), 2: ("#6b5234", "mud"), 3: ("#57452c", "other mud"), 4: ("#7d7e79", "primer grey"), 5: ("#8fb92a", "battery green")}


def hobby_materials():
    bare("tin", "#a9a498", 0.30, rust=0.30, dirt=0.8, dust=0.05)
    bare("steel", "#b1ada4", 0.26, rust=0.08, dirt=0.6, dust=0.0)
    bare("steel_dark", "#6d6a66", 0.42, rust=0.25, dirt=0.9)
    bare("brass", "#b08a4a", 0.32, rust=0.0, dirt=0.9, dust=0.0)
    for i, (c, _) in DRAB.items():
        printed("drab_%d" % i, "drab_%d.png" % i, 0.4, dirt=0.3, paper="#a9a498", wear=0.5, r=0.0004)
        s = Sh("lid_%d" % i)                                                    # dried paint on tin
        n = s.noise(130, 5, 0.65, seed=float(i))
        m = s.ss(0.40, 0.50, s.add(n, s.mul(s.sub(s.noise(40, 3, seed=i + 3.0), 0.5), 0.6)))
        cr = s.ss(0.06, 0.0, s.vor(160, "DISTANCE_TO_EDGE").outputs[0])
        c = s.mix(lin("#8d887d"), s.shade(lin(c), s.sub(1.05, s.mul(cr, 0.4))), m)
        c, ro = dirty(s, c, s.mixf(0.36, 0.42, m), amount=0.6, dust=0.15)
        s.out(c, ro, s.mul(s.inv(m), 0.9), s.add(s.mul(m, 1.2), s.mul(cr, -0.5)), 0.45, depth=0.0005)
        s = Sh("wet_%d" % i)
        sk = s.ss(0.52, 0.62, s.noise(90, 4, seed=2.0))
        s.out(s.shade(lin(c if isinstance(c, str) else DRAB[i][0]), s.add(0.9, s.mul(sk, 0.18))), s.mixf(0.08, 0.38, sk), 0.0, s.mul(s.noise(60, 3, dist=1.0), sk), 0.3)
    printed("spray", "drab_spray.png", 0.32, dirt=0.35, paper="#a9a498", wear=0.7, r=0.0008)
    plastic("grey_cap", "#66675f", 0.45, dirt=0.6)
    plastic("nozzle", "#c9c2ae", 0.5, dirt=0.4)
    plastic("black_plastic", "#141311", 0.42, dirt=0.5, dust=0.25)
    glass("glass_clear", "#cfd8d0", 0.16, 0.04)
    s = Sh("dirty_water")
    s.out(s.mix(lin("#4a4a3a"), lin("#6a6553"), s.noise(40, 5)), 0.08)
    printed("jam", "jam.png", 0.8, dirt=0.4, paper="#cbbd98", wear=0.8)
    for n, c in (("handle_red", "#7a1c14"), ("handle_black", "#17150f"), ("handle_wood", "#a8804a"), ("handle_blue", "#23405e")):
        painted(n, c, "#a8804a", 0.3, wear=0.9, r=0.0006, metal_under=0.0, dirt=0.5, dust=0.0, scale=160)
    for n, c, tip in (("hair_brown", "#4a3018", "#a32a1c"), ("hair_pale", "#b39763", "#57452c")):
        s = Sh(n)
        f = s.noise(1.0, 3, 0.7, vec=s.pos((1500, 1500, 60)))
        s.out(s.mix(s.shade(lin(c), 0.6), lin(c), f), 0.7, 0.0, f, 0.8, depth=0.0006)
        s = Sh(n + "_tip")
        s.out(s.shade(lin(tip), s.add(0.75, s.mul(f if False else s.noise(400, 3), 0.5))), 0.45, 0.0, s.noise(500, 3), 0.6, depth=0.0006)
    printed("gripe_tube", "gripe_tube.png", 0.34, dirt=0.35, paper="#b5b0a4", wear=1.0, r=0.0009, bump=0.08)
    printed("gripe_bottle", "gripe_bottle.png", 0.5, dirt=0.4, paper="#d8cfb8", wear=0.6, r=0.0006)
    s = Sh("cement")
    s.out(s.mix(lin("#c9b98a"), lin("#a08848"), s.noise(120, 3)), 0.18, 0.0, s.noise(90, 3), 0.5)
    s = Sh("bottle_plastic")
    c, ro = dirty(s, lin("#b9b3a0"), 0.2, amount=0.5)
    s.out(c, ro)
    s = Sh("mat")
    c, _ = s.img("cutting_mat.png", extend="EXTEND")
    e = s.mul(s.edge(0.002), 0.5)
    c, ro = dirty(s, s.mix(c, lin("#0e1a14"), e), s.add(0.55, s.mul(s.sub(s.noise(30, 5), 0.5), 0.25)), amount=0.3, dust=0.12)
    s.out(c, ro, 0.0, s.noise(1100, 2), 0.12)
    s = Sh("mat_edge")
    s.out(lin("#152a21"), 0.7)
    for n, c in (("sprue_grey", "#85867f"), ("sprue_orange", "#a8481c")):
        s = Sh(n)
        k_ = s.add(0.90, s.mul(s.noise(60, 4), 0.2))
        c, ro = dirty(s, s.shade(lin(c), k_), s.add(0.34, s.mul(s.sub(s.noise(90, 4), 0.5), 0.2)), ao=0.004, amount=0.35, dust=0.1)
        s.out(c, ro, 0.0, s.noise(700, 2), 0.05)
    for n, col in (("tray_card", "#8f8879"),):
        s = Sh(n)
        c = s.shade(lin(col), s.add(0.86, s.mul(s.noise(18, 5), 0.28)))
        c, ro = dirty(s, c, 0.9, amount=0.7, dust=0.1)
        s.out(c, ro, 0.0, s.noise(600, 2), 0.1)
    printed("instructions", "instructions.png", 0.85, dirt=0.15, wear=0.0)
    printed("decals", "decals.png", 0.3, dirt=0.1, wear=0.0)
    s = Sh("paper_back")
    s.out(s.shade(lin("#cfc5ad"), s.add(0.88, s.mul(s.noise(16, 5), 0.24))), 0.88)
    s = Sh("bakelite")                                                          # solder station
    c, ro = dirty(s, s.shade(lin("#23303a"), s.add(0.9, s.mul(s.noise(20, 4), 0.2))), s.add(0.4, s.mul(s.noise(40, 4), 0.15)), amount=0.8, dust=0.2)
    bl = s.mul(s.ss(0.30, 0.18, s.vor(48).outputs[0]), s.ss(0.52, 0.62, s.noise(14, 3, seed=8.0)))      # burns
    s.out(s.mix(c, lin("#0c0a08"), bl), ro, 0.0, s.add(s.noise(500, 2), s.mul(bl, -2.0)), 0.12)
    s = Sh("sponge")
    p_ = s.vor(420).outputs[0]
    b = s.ss(0.48, 0.66, s.noise(70, 5))
    s.out(s.mix(s.mix(lin("#a88a2e"), lin("#6e5a1e"), p_), lin("#1a120a"), s.mul(b, 0.85)), 0.95, 0.0, s.add(p_, s.mul(b, -0.4)), 0.9, depth=0.0015)
    s = Sh("hot_steel")                                                         # straw to blue towards the tip
    z = s.noise(60, 4)
    s.out(s.mix(s.mix(lin("#8a7a5c"), lin("#4a4660"), s.ss(0.35, 0.6, z)), lin("#2a2624"), s.ss(0.6, 0.75, z)), 0.38, 0.95)
    s = Sh("solder")
    s.out(lin("#c5c3bd"), 0.2, 1.0, s.noise(200, 3), 0.4)
    s = Sh("cable")
    c, ro = dirty(s, lin("#191816"), 0.55, amount=0.4, dust=0.2)
    s.out(c, ro, 0.0, s.noise(500, 2), 0.1)
    printed("hot", "hot.png", 0.8, dirt=0.3, wear=0.5)
    s = Sh("grip")
    c, ro = dirty(s, lin("#8a2416"), 0.6, amount=0.7, dust=0.05)
    s.out(c, ro, 0.0, s.wave(180, axis="Z", detail=0), 0.3)


# ---------------------------------------------------------------- paint

def pot(i, n=22, shut=True):
    g = [lathe([(0, 1.0), (12.4, 1.0), (13.2, 0), (14.1, 0.5), (14.4, 1.6), (14.2, 2.2)], n, "tin", caps=(False, False), ang=40),
         lathe([(14.2, 2.2), (14.2, 18.8)], n, "drab_%d" % i, caps=(False, False)), lathe([(14.2, 18.8), (14.5, 19.4), (14.4, 20.6), (13.6, 21.0)], n, "tin", caps=(False, False), ang=40)]
    if shut:
        g.append(lathe([(13.6, 21.0), (13.9, 21.6), (13.4, 22.4), (12.2, 22.2), (11.6, 20.6), (0, 20.4)], n, "lid_%d" % i, caps=(False, False), ang=40))
    else:
        g.append(lathe([(13.6, 21.0), (12.6, 21.2), (12.2, 20.2), (13.4, 19.4), (13.4, 15.0)], n, "lid_%d" % i, caps=(False, False), ang=40))
        g.append(lathe([(13.4, 15.0), (12.8, 14.6), (0, 14.4)], n, "wet_%d" % i, caps=(False, False)))
    return join(*g)


def pot_lid(i, n=22):
    """Upside down, wet side up."""
    return lathe([(0, 1.9), (11.4, 1.9), (12.0, 0.2), (13.2, 0), (13.7, 0.7), (13.3, 1.4), (12.4, 1.6), (11.9, 3.4), (11.4, 3.5), (11.2, 2.4), (0, 2.3)][:6], n, "tin", caps=(False, False), ang=40), \
        lathe([(13.3, 1.4), (12.4, 1.6), (11.9, 3.4), (11.4, 3.5), (11.0, 2.4), (0, 2.3)], n, "wet_%d" % i, caps=(False, False), ang=40)


def paints():
    lab = {"drab_%d" % i: CM(2.2, 18.8, 360, 6) for i in DRAB}                       # the name looks to the front
    out = [Prop("paint_pot_%d" % i, Part(mm(pot(i)), maps=lab, dens={None: 1.0, "drab_%d" % i: 1.5}), "Tinlet of Drab model enamel, No. %s, shut." % nm) for i, (_, nm) in DRAB.items()]
    a, b = pot_lid(5)
    lid = T(33, 7, 0) @ R("z", 40)
    wob = lambda f: lambda p: p * np.stack([1 + 0.16 * np.sin(3 * np.arctan2(p[:, 1], p[:, 0]) + f * 9), 1 + 0.12 * np.sin(2 * np.arctan2(p[:, 1], p[:, 0]) + f * 5), np.ones(len(p))], 1)         # noqa: E731
    drip = [lathe([(4.5 * f, 0.02), (4.1 * f, 0.45 * f), (2.8 * f, 0.8 * f), (0, 0.95 * f)], 18, "wet_5", caps=(False, False), ang=90).warp(wob(f)).scale(1.25, 0.85, 1).move(x, y, 0)
            for x, y, f in ((18, 20, 1.0), (25, 24.5, 0.5), (47, 21, 0.7), (21.5, 13.5, 0.28))]
    run = sweep([(0, 14.6, 20.5), (0.3, 14.9, 15), (0.2, 14.75, 8), (0, 14.7, 5.5)], [(1.6, 0), (0.8, 0.8), (-0.8, 0.8), (-1.6, 0)], up=(0, 1, 0), mat="wet_5", ang=90).rot("z", -28)
    out.append(Prop("paint_pot_open", Part(mm([pot(5, shut=False), join(a, b).xf(lid), run] + drip), maps=lab, dens={None: 0.9, "drab_5": 1.4}), "Battery green, open and wet, its lid beside it."))
    lay = lambda i, x, y, rz: M4(x, y, 14.45, rz, 90)                           # noqa: E731
    flat = [(out[1], M4(-22, 6, 0, 30)), (out[2], M4(9, 14, 0, 190)), (out[2], M4(-7, -17, 0, 80)), (out[3], M4(24, -13, 0, 250)), (out[0], M4(-6, 0.0, 22.5, 130)), (out[4], lay(4, -40, -22, 62)),
            (out[1], M4(48, 12, 0, 320))]
    more = [Combo("paint_pots", flat, "Seven tinlets, stacked and knocked over. Three of them are mud.")]
    s = lathe([(0, 4), (19, 3), (22.5, 0), (25.6, 1.0), (26.3, 3.0), (26, 5.0)], 28, "tin", caps=(False, False), ang=40)
    can = [s, lathe([(26, 5), (26, 133)], 28, "spray", caps=(False, False)), lathe([(26, 133), (26.4, 135), (25.6, 137.5), (24, 143), (19, 151), (17.4, 153), (17.4, 156), (15.6, 157), (14.4, 154), (0, 153)], 28, "tin", caps=(False, False), ang=40),
           lathe([(6.4, 153), (6.4, 158), (6.0, 163), (5.0, 167), (3.0, 168), (0, 167.4)], 12, "nozzle", caps=(False, False), ang=40), cyl(1.6, 1.2, 8, mat="lid_4").rot("x", 90).move(0, 6.2, 162)]
    out.append(Prop("spray_can", Part(mm(can), maps={"spray": CM(5, 133, 360, 90 + 90)}, dens={None: 0.55, "spray": 0.8}), "Drab primer, grey, 400 ml, cap long gone."))
    return out, more


# ---------------------------------------------------------------- brushes, glue, knives

def brush(col, hair, ln=175.0, r=2.6, tip=13.0, wet=0.45, n=8):
    """Stands on its handle end, hair up."""
    h = ln * 0.70
    g = [lathe([(0, 0), (r * 0.42, 0.4), (r * 0.60, h * 0.35), (r, h * 0.80), (r * 0.82, h)], n, col, caps=(False, False), ang=70),
         lathe([(r * 0.86, h), (r * 0.90, h + 1), (r * 0.82, h + 24), (r * 0.80, h + 25)], n, "tin", caps=(False, False), ang=60)]
    z = h + 25
    k_ = 1 - wet
    g.append(lathe([(r * 0.78, z), (r * 0.98, z + tip * 0.35), (r * (0.98 - 0.4 * k_), z + tip * k_)], n, hair, caps=(False, False), ang=80))
    g.append(lathe([(r * (0.98 - 0.4 * k_), z + tip * k_), (r * 0.36, z + tip * 0.86), (0, z + tip)], n, hair + "_tip", caps=(False, False), ang=80))
    return join(*g)


def jar():
    n = 28
    g = [lathe([(0, 1.5), (26, 1.5), (30, 0), (33, 2.5), (34, 8), (34, 66), (32.4, 73), (29.6, 77), (29.6, 79), (31, 80), (31, 88), (30, 89.4)], n, "glass_clear", caps=(False, False), ang=60),
         lathe([(30, 89.4), (28.4, 88.4), (28.4, 78), (31, 72), (32, 66)], n, "glass_clear", caps=(False, False), ang=60)]
    g.append(lathe([(0, 4), (28, 4), (31.4, 8), (31.6, 40), (30.8, 40.6), (0, 40.2)], n, "dirty_water", caps=(False, False), ang=50))
    g.append(lathe([(34.35, 20), (34.35, 48)], 14, "jam", arc=math.radians(144), start=math.radians(90 - 72)))
    kinds = (("handle_red", "hair_brown", 178, 2.7, 14), ("handle_black", "hair_brown", 196, 2.2, 10), ("handle_wood", "hair_pale", 168, 3.6, 20), ("handle_blue", "hair_brown", 186, 2.4, 17), ("handle_black", "hair_pale", 160, 4.4, 24))
    for i, (c, h, ln, r, t) in enumerate(kinds):
        a = math.radians(20 + i * 73)
        b0 = np.array((-22 * math.cos(a), -22 * math.sin(a), 6.0))
        b1 = np.array((25.0 * math.cos(a + 0.2), 25.0 * math.sin(a + 0.2), 88.0))
        g.append(brush(c, h, ln, r, t).xf(aim(b1 - b0, at=b0)))
    return g


def glue_tube():
    """Lies on its back: cap towards the reader, crimp away."""
    L, r = 66.0, 14.6
    secs, n = [], 20
    for t in np.linspace(0, 1, 9):
        f = t ** 1.5
        w, h = r * (1 - f) + 23.0 * f, r * (1 - f) + 0.9 * f
        a = np.linspace(0, TAU, n, endpoint=False)
        dent = 1 - 0.16 * math.sin(PI * t) * np.clip(np.sin(a * 1.0 + 0.6), 0, 1) * (0.6 + 0.4 * math.sin(9 * t))
        secs.append([(w * math.cos(q), -t * L, h * math.sin(q) * dn + r * 0.96 * (1 - 0.55 * f)) for q, dn in zip(a, dent)])
    body = loft(secs[::-1], caps=(False, False), mat="gripe_tube", ang=70)
    fold = box(46, 7, 2.6, 0.7, 1, "tin").move(0, -L - 2, r * 0.96 * 0.45)
    sh = lathe([(14.6, 0), (13.6, 2.2), (7.0, 6.0), (5.4, 6.6), (5.4, 8.0)], n, "tin", caps=(False, False), ang=50).rot("x", -90).move(0, 0, r * 0.96)
    nose = lathe([(4.4, 8.0), (4.4, 12.4), (2.6, 14.0), (2.2, 24.0), (1.2, 24.6), (0, 24.0)], 10, "nozzle", caps=(False, False), ang=50).rot("x", -90).move(0, 0, r * 0.96)
    blob = lathe([(3.4, 0), (3.0, 2.2), (0, 3.2)], 9, "cement", ang=90, caps=(False, False)).scale(1, 1.2, 1).move(1.0, 26.0, 0.0)
    drop = sweep([(0, 24.0, r * 0.96), (0.2, 25.4, 9), (0.8, 26.0, 2)], circle(0.9, 6), mat="cement", ang=90)
    cap = lathe([(0, 0), (5.6, 0), (6.2, 0.6), (5.2, 14), (4.6, 14.6), (3.6, 14.4), (3.4, 6), (0, 6)], 12, "black_plastic", caps=(False, False), ang=40).move(31, 19, 0)

    def label(p, c):
        """Front of the label on top, back underneath."""
        q, m = p / MM, c / MM
        v = 1 + q[:, 1] / L
        top = m[:, 2] > r * 0.96 * (1 - 0.55 * np.clip(-m[:, 1] / L, 0, 1) ** 1.5)
        w = np.interp(-q[:, 1] / L, np.linspace(0, 1, 9), [r * (1 - t ** 1.5) + 23.0 * t ** 1.5 for t in np.linspace(0, 1, 9)])
        s = np.arcsin(np.clip(q[:, 0] / w, -1, 1)) / PI + 0.5
        return np.stack([np.where(top, 0.5 * (1 - s), 0.5 + 0.5 * s), 1 - v], 1)
    return Part(mm([body, fold, sh, nose, blob, drop, cap]), maps={"gripe_tube": label}, dens={None: 0.9, "gripe_tube": 1.5})


def scalpel():
    """Along x, blade at +x, 150 mm."""
    e = lambda x, w, h, z=2.6: [(x, w / 2 * math.cos(q), z + h / 2 * math.sin(q)) for q in np.linspace(0, TAU, 12, endpoint=False)]       # noqa: E731
    g = [loft([e(-72, 5, 3), e(-70, 7.4, 4.6), e(18, 7.4, 4.6), e(22, 6.0, 4.2)], mat="steel", ang=50),
         loft([e(22, 7.6, 5.2), e(24, 8.6, 5.2), e(38, 8.6, 5.2), e(41, 6.0, 4.6)], mat="brass", ang=40), loft([e(41, 5.0, 3.6), e(50, 4.4, 1.6)], mat="steel", ang=50)]
    g.append(plate(np.array([(46, -2.6), (60, -2.6), (79, 2.6), (79, 3.0), (60, 3.0), (46, 3.0)], float), 0.5, 0.0, mat="steel").move(0, 0, 2.35))
    for i in range(9):
        g.append(box(1.0, 7.9, 5.0, 0, 1, "steel_dark").move(24 + 0.0 - 40 + i * 3.2, 0, 2.6))
    g[-1] = g[-1]
    return on_floor(join(*g))


# ---------------------------------------------------------------- solder

def solder():
    g = [plate(rrect(172, 98, 10, 4), 16, 3.0, seg=2, mat="bakelite")]
    g.append(plate(rrect(66, 74, 5, 3), 4.0, 1.0, mat="steel_dark").move(-42, 0, 15.0))
    g.append(plate(rrect(56, 64, 4, 3), 5.0, 1.6, seg=2, mat="sponge").move(-42, 0, 17.0))
    # holder: ring post and spring, the iron stuck in from the front
    base = np.array((44.0, 14.0, 16.0))
    d = np.array((0.0, -math.cos(math.radians(38)), -math.sin(math.radians(38))))
    p0 = np.array((44.0, 36.0, 92.0))
    pts = []
    turns, n = 8.5, 13
    f = aim(d, at=p0)
    for i in range(int(turns * n) + 1):
        t = i / (turns * n)
        r = 15.0 - 4.2 * t
        pts.append((r * math.cos(i / n * TAU), r * math.sin(i / n * TAU), 88.0 * t))
    g.append(tube(pts, 1.25, 5, mat="steel").xf(f))
    g.append(rod(base + (0, 6, 0), p0 + (0, 1, -15.5), 3.2, 8, "steel_dark"))
    g.append(torus(15.6, 1.8, 18, 6, "steel_dark").xf(aim(d, at=p0)))
    # the iron: tip down in the spring
    h = [lathe([(9.0, -8), (11.4, -9), (12.0, -13), (9.6, -20), (9.2, -60), (10.4, -100), (9.0, -112), (5.0, -118), (4.0, -128), (0, -128)][::-1], 14, "grip", caps=(False, False), ang=50),
         lathe([(0, -6), (9.0, -8)][::1], 14, "black_plastic", caps=(False, False)), lathe([(3.0, 60), (4.2, 58), (4.2, 0), (6.5, -2), (6.5, -8)][::-1], 10, "hot_steel", caps=(False, False), ang=50),
         lathe([(0, 82), (1.0, 80), (2.4, 66), (2.6, 58)][::-1], 8, "solder", caps=(False, False), ang=50)]
    g.append(join(*h).xf(f))
    tail = (f @ np.array((0, 0, -127, 1)))[:3]
    path = catmull([tail, tail + (0, 18, 8), tail + (6, 52, -30), (60, 142, 16), (66, 132, 3.0), (112, 96, 3.0), (128, 24, 3.0), (108, -44, 3.0), (84, -58, 3.0)], 5)
    lead = tube(path, 2.6, 6, mat="cable")
    # a reel of solder and what it has dropped
    reel = [lathe([(6, 0), (19, 0), (19, 1.6), (8, 1.6), (8, 20), (19, 20), (19, 21.6), (6, 21.6)], 18, "black_plastic", caps=(False, False), ang=40),
            lathe([(8, 2), (16, 2), (16.4, 6), (15.6, 11), (16.5, 16), (16, 19.8), (8, 19.8)], 18, "solder", caps=(False, False), ang=60)]
    g.append(join(*reel).move(-110, 24, 0))
    r = rng(4)
    for _ in range(7):
        x, y, q = r.uniform(-20, 20), r.uniform(-40, 40), r.uniform(0.9, 2.2)
        g.append(lathe([(q, 0), (q * 0.7, q * 0.6), (0, q * 0.8)], 6, "solder", caps=(False, False), ang=90).move(x, y, 16.0))
    lab = plate(np.array([(-22, -10), (22, -10), (22, 10), (-22, 10)], float), 0.2, mat="hot").rot("x", 90).rot("z", 180).move(38, 49.3, 8.0)
    return Prop("soldering_iron", [Part(mm(g), dens={None: 0.75, "sponge": 0.9, "hot_steel": 1.0}), Part(mm(lead), dens=0.3), Part(mm(lab).scale(1, 1, 0.72), maps={"hot": flatmap((60 * MM, 0, (8 - 10) * MM * 0.72), (-44 * MM, 0, 0), (0, 0, 20 * MM * 0.72))}, dens=1.4)],
                "Soldering iron in its spring holder on a weighted base, with sponge and a reel of solder.", tip=game((p0 + d * 82) * MM))


# ---------------------------------------------------------------- sprues

CAR = [(-33, 3), (-33, 9), (-30, 11.6), (-17, 12.2), (-9, 17.4), (5, 17.8), (14, 12.6), (31, 11.0), (33, 8), (33, 3)]


def side_of_car():
    arch = lambda x: [(x - 7.2 * math.cos(q), 3 + 7.2 * math.sin(q)) for q in np.linspace(0, PI, 7)]         # noqa: E731
    o = [(-33, 3)] + CAR[1:9] + [(33, 3)] + arch(20)[::-1] + arch(-20)[::-1]
    win = [np.array([(-14.5, 12.4), (-8.2, 16.2), (-3.2, 16.4), (-3.2, 12.4)], float), np.array([(-1.6, 12.4), (-1.6, 16.4), (4.4, 16.6), (10.6, 12.6)], float)]
    return plate(np.array(o, float), 1.1, 0, holes=win, mat="x")


def half_wheel(n=10):
    return lathe([(0, 1.4), (1.6, 1.4), (2.0, 0.9), (3.6, 0.9), (4.0, 2.6), (4.6, 3.0), (6.2, 2.8), (6.7, 2.2), (6.7, 0), (0, 0)][::-1], n, "x", caps=(False, False), ang=40)


def sprue(mat, gone=(), seed=0):
    """One frame of the Repo, 176 by 124 mm, lying down. gone: parts already cut off."""
    W, H, q = 176.0, 124.0, 1.7
    r = rng(seed)
    bar = lambda a, b, r_=q: tube([a, b], r_, 5, mat="x", ang=60)                 # noqa: E731
    fr = tube([(x, y, q) for x, y in rrect(W, H, 7, 2)], q, 5, closed=True, mat="x", ang=60)
    g = [fr, bar((-W / 2, 0, q), (W / 2, 0, q)), bar((0, -H / 2, q), (0, H / 2, q))]
    gate = lambda a, b: g.append(tube([(a[0], a[1], q), (b[0], b[1], q)], 0.8, 4, mat="x", ang=60))         # noqa: E731
    P = [("side_a", side_of_car(), -44, 6, 0), ("side_b", side_of_car(), -44, 33, 0),
         ("floor", join(plate(rrect(60, 21, 2, 1), 1.0, mat="x"), *[box(1.0, 20, 1.6, 0, 1, "x").move(x, 0, 1.4) for x in (-22, -11, 0, 11, 22)]), 44, 46, 0),
         ("bonnet", join(plate(rrect(24, 21, 2, 1), 1.2, mat="x"), box(10, 7, 2.6, 0.8, 1, "x").move(-3, 0, 2.2)), 18, 17, 0), ("roof", plate(rrect(19, 19, 4, 2), 1.2, 0.4, mat="x"), 44, 17, 0),
         ("boot", plate(rrect(14, 21, 2, 1), 1.2, mat="x"), 66, 17, 0),
         ("bumper_a", box(27, 3, 3, 0.9, 1, "x").move(z=1.6), 20, -11, 0), ("bumper_b", box(27, 3, 3, 0.9, 1, "x").move(z=1.6), 20, -19, 0),
         ("grille", join(plate(rrect(24, 6, 1, 1), 0.8, mat="x"), *[box(23, 0.6, 0.8, 0, 1, "x").move(0, y, 1.2) for y in (-2, 0, 2)]), 20, -28, 0),
         ("engine", join(box(11, 8, 6, 0.8, 1, "x").move(z=3), box(4, 9.6, 3, 0.5, 1, "x").move(0, 0, 6.5), cyl(3.0, 3, 9, mat="x").rot("y", 90).move(7, 0, 3)), 16, -45, 0),
         ("pipe_a", tube([(-24, -2, 1.4), (-6, 0, 1.4), (12, 0, 1.4), (22, 2.5, 1.4)], 1.3, 5, mat="x"), 60, -48, 0), ("pipe_b", tube([(-24, -2, 1.4), (-6, 0, 1.4), (12, 0, 1.4), (22, 2.5, 1.4)], 1.3, 5, mat="x"), 60, -40, 0),
         ("gun", join(cyl(3.0, 13, 9, 0.6, 1, "x").rot("y", 90).move(-4, 0, 3), cyl(1.3, 14, 6, mat="x").rot("y", 90).move(8, 0, 3), box(3, 8, 2.4, 0.4, 1, "x").move(-5, -5, 2)), 47, -28, 0)]
    seat = join(box(7, 8, 2.4, 0.8, 1, "x").move(z=1.4), box(2.4, 8, 8, 0.8, 1, "x").move(-3.4, 0, 4))
    P += [("seat_%d" % i, seat, 44 + i * 13, -13, 0) for i in range(3)]
    for name, p, x, y, a in P:
        if name in gone:
            g.append(tube([(x, 0 if abs(y) < 32 else math.copysign(H / 2, y), q), (x, (5 if abs(y) < 32 else H / 2 - 4) * math.copysign(1, y), q)], 0.8, 4, mat="x", ang=60))
            continue
        g.append(p.rot("z", a).move(x, y, q * 0.4))
        lo, hi = p.v.min(0), p.v.max(0)
        near = 0.0 if abs(y) < 32 or name in ("side_b",) else math.copysign(H / 2, y)
        edge = y + (lo[1] if near < y else hi[1])
        for dx in ((-0.3, 0.3) if hi[0] - lo[0] > 22 else (0.0,)):
            xx = x + dx * (hi[0] - lo[0]) + (lo[0] + hi[0]) / 2
            if name == "side_b":
                gate((xx, edge + 1.0), (xx, 6 + 12.5))
            else:
                gate((xx, near), (xx, edge + (0.8 if edge > near else -0.8)))
    wh = [M4(-76 + i * 18.5, -17 - j * 26, q * 0.4, r.random() * 90) for j in range(2) for i in range(4) if "wheel_%d" % (j * 4 + i) not in gone]
    for j in range(2):
        for i in range(4):
            x, y = -76 + i * 18.5, -17 - j * 26
            out_ = 0.0 if j == 0 else -H / 2
            gate((x, out_), (x, (y + 6.4) if j == 0 else (y - 6.4)) if "wheel_%d" % (j * 4 + i) not in gone else (x, out_ + (-4 if j == 0 else 4)))
    for i, (x, y) in enumerate(((-84, 48), (84, 30), (-30, -58), (84, -30))):                 # tabs with numbers
        g.append(plate(rrect(7, 6, 1, 1), 1.1, mat="x").move(x + (3.5 if x < 0 else -3.5) * (1 if abs(x) > 50 else 0), y + (0 if abs(x) > 50 else 3), q * 0.5))
    a, b = join(*g), half_wheel()
    for z in (a, b):
        z.m = [mat] * len(z.f)
    return [Part(mm(a), dens=1.0), Part(mm(b), wh, dens=1.2)]


# ---------------------------------------------------------------- paper and card

def sheet(w, d, fn, front, back, nx=12, ny=8):
    """Printed paper lying down: fn(x, y) in mm gives its height."""
    V = [((0.5 - i / nx) * w, (0.5 - j / ny) * d) for j in range(ny + 1) for i in range(nx + 1)]
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    P = np.array([(x, y, fn(x, y)) for x, y in V])
    a = Geo(P, F, front, 60)
    b = Geo(P - (0, 0, 0.12), [f[::-1] for f in F], back, 60)
    return join(a, b)


def papers():
    fold = lambda x, y: 0.4 + 9.0 * math.exp(-((x + 0) / 26.0) ** 2) + 7.0 * max(0.0, (x - 90) / 58) ** 2 + 5.0 * max(0.0, (-y - 60) / 45) ** 2 + 1.0 * math.sin(x * 0.05) * math.sin(y * 0.06) + 1.0    # noqa: E731
    out = [Prop("instruction_sheet", Part(mm(sheet(297, 210, fold, "instructions", "paper_back", 18, 10)), maps={"instructions": TOP(297, 210)}, dens={None: 0.12, "instructions": 1.0}), "Assembly instructions for The Repo, sheet 2 of 3, unfolded.")]
    curl = lambda x, y: 0.3 + 6.0 * max(0.0, (x + y) / 90) ** 2 + 4.0 * max(0.0, (-x - 30) / 25) ** 2                # noqa: E731
    out.append(Prop("decal_sheet", Part(mm(sheet(110, 70, curl, "decals", "paper_back", 12, 8)), maps={"decals": TOP(110, 70)}, dens={None: 0.2, "decals": 1.7}), "Water slide decals for the same kit."))
    return out


def tray(w=256.0, d=170.0, h=42.0, t=1.6):
    g = [box(w, d, t, 0, 1, "tray_card").move(z=t / 2)]
    for s in (1, -1):
        g.append(box(w, t, h, 0, 1, "tray_card").move(0, s * (d - t) / 2, h / 2))
        g.append(box(t, d - 2 * t, h, 0, 1, "tray_card").move(s * (w - t) / 2, 0, h / 2))
    return join(*g).warp(lambda p: np.stack([p[:, 0], p[:, 1] + np.sign(p[:, 1]) * (2.4 * (1 - (2 * p[:, 0] / w) ** 2) * (p[:, 2] / h)) * (np.abs(p[:, 1]) > d * 0.45), p[:, 2]], 1))


def props():
    P, more = paints()
    P.append(Prop("brush_jar", Part(mm(jar()), maps={"jam": CM(20, 48, 144)}, dens={None: 0.75, "jam": 1.2, "dirty_water": 0.4}), "Jam jar with five brushes in brown water."))
    b = brush("handle_red", "hair_brown", 172, 2.8, 15).rot("y", -90).move(86, 0, 0)
    P.append(Prop("brush", Part(mm(on_floor(b)), dens=1.1), "One brush, lying down, not washed."))
    P.append(Prop("glue_tube", glue_tube(), "Tube of Gripe polystyrene cement, cap off, still running."))
    bt = [loft([[(x * s, y * s, z) for x, y in rrect(27, 27, 4, 2)] for s, z in ((0.92, 0), (1, 1.5), (1, 30), (0.9, 33), (0.5, 36))], mat="bottle_plastic", ang=50),
          lathe([(0, 36), (9.6, 36), (9.6, 50), (8.4, 52), (0, 52)], 14, "black_plastic", caps=(False, False), ang=40)]
    lab = [Geo([(-13.62, 0, 2.6), (13.62, 0, 2.6), (13.62, 0, 29.0), (-13.62, 0, 29.0)][::-1], [(0, 1, 2, 3)], "gripe_bottle").move(0, 13.62, 0).rot("z", 90 * i) for i in range(4)]

    def bot(p, c):
        """Red panels front and back, the small print on the other two sides."""
        i = np.round(np.degrees(np.arctan2(-c[:, 0], c[:, 1])) / 90.0).astype(int) % 4
        a = np.radians(90.0 * i)
        x = p[:, 0] * np.cos(a) + p[:, 1] * np.sin(a)
        L = np.array([27.0, 28.0, 27.0, 28.0]) / 110.0
        o = np.array([0.0, 27.0, 55.0, 82.0]) / 110.0
        return np.stack([o[i] + L[i] * (0.5 - x / (27.24 * MM)), (p[:, 2] / MM - 2.6) / 26.4], 1)
    P.append(Prop("glue_bottle", Part(mm(bt + lab), maps={"gripe_bottle": bot}, dens={None: 0.6, "gripe_bottle": 1.6}), "Square bottle of Gripe liquid cement, brush in the cap."))
    m = plate(rrect(450, 300, 8, 3), 2.0, 0, mat="mat")
    m.m = ["mat" if n[2] > 0.5 else "mat_edge" for n in m.normals()[0]]
    P.append(Prop("cutting_mat", Part(mm(m), maps={"mat": TOP(450, 300)}, dens={None: 0.08, "mat": 0.62}), "A3 cutting mat, cut to bits, with the outlines of things that were sprayed on it."))
    P.append(Prop("scalpel", Part(mm(scalpel()), dens=1.3), "Craft knife, blade at +x."))
    P.append(solder())
    miss = ("side_a", "bonnet", "wheel_0", "wheel_1", "wheel_4", "seat_1", "bumper_a", "engine", "gun")
    a, b2 = Prop("sprue_grey", sprue("sprue_grey"), "Frame of parts for The Repo, complete."), Prop("sprue_orange", sprue("sprue_orange", miss, 3), "The other frame, already half cut out.")
    P += [a, b2]
    P += papers()
    tr = Prop("kit_tray", Part(mm(tray()), dens=0.16), "Bottom half of a kit box, empty.")
    P.append(tr)
    ins, dec = P[-3], P[-2]
    half = np.diag((0.72, 0.72, 0.72, 1.0))
    more.append(Combo("kit_open", [(tr, np.eye(4)), (a, M4(-28, 14, 3.0, 4)), (b2, M4(26, -12, 9.5, 184, 3.0, -2.0)), (ins, M4(16, -100, 77.0, 4, -60) @ half), (dec, M4(-62, 26, 17.0, 24, 4, 5))],
                      "The kit in progress: tray with both frames, instructions and decals. Its lid is any of the kit boxes, kit_repo by rights."))
    return P, more


if __name__ == "__main__":
    ids, flags = argv()
    reset()
    hobby_materials()
    P, more = props()
    bake("hobby", [p for p in P if not ids or p.id in ids], 2048, quick="--quick" in flags, combos=[c for c in more if not ids or c.id in ids])
