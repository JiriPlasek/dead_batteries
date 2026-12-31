"""What Dale sits behind: the amplifier from the bingo hall (set amp), his microphone (set mic), the till (set till).

  group_pa.py amp|mic|till [--quick]

All three are seen from behind by the camera at the counter, so backs are finished like fronts. The till is a Poly Haven scan
(CashRegister_01, CC0) with its own name plates, labels and papers taken off and ours put on."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roomkit import *       # noqa: E402,F401,F403
from roomkit import CM, M4, MM, Geo, Part, Prop, Sh, after, argv, bake, ball, bare, bounds, box, bpy, catmull, circle, cloth, cyl, dirty, flatmap, game, glass, grid, join, lathe, lin, lit, loft, math, mm, np, \
    painted, plastic, plate, printed, reset, rod, rrect, scan, sweep, text, thicken, torus, tube, wood, FRONT, PH, PI, ROOT, TAU, R, T, Matrix, Vector         # noqa: E402
import bmesh                         # noqa: E402
from mathutils.bvhtree import BVHTree           # noqa: E402
import paint_pa_numbers as N        # noqa: E402

rng = np.random.default_rng
LETTERS = ROOT + "/.cache/dl/fonts/BarlowCondensed-Bold.ttf"
W, D, ZB, ZT = 500.0, 285.0, 15.0, 230.0                                        # the case: width, depth, underside, top
PB, PF = -D / 2 + 8, D / 2 - 6                                                  # where the back and the front panel sit


def outer(g, d=None, k=0.3):
    """Without the faces that look away from the direction d (without d: towards the middle of the case)."""
    n = g.normals()[0]
    if d is None:
        c = np.array([g.v[list(q)].mean(0) for q in g.f]) - (0.0, 0.0, (ZB + ZT) / 2)
        c = np.where(np.abs(c) / (W / 2, D / 2, (ZT - ZB) / 2) > 0.93, np.sign(c), 0.0)
        ok = (n * c).sum(1) > -k
    else:
        ok = n @ np.asarray(d, float) > -k
    ix = [i for i in range(len(g.f)) if ok[i]]
    for f in ("f", "m", "w", "a", "n"):
        v = getattr(g, f)
        setattr(g, f, np.asarray(v)[ix] if isinstance(v, np.ndarray) else [v[i] for i in ix])
    return g


def label(name, w, h, m, t=0.3):
    """A flat printed thing, w x h mm, put in place by the matrix m (mm). Returns it with its picture map."""
    m = np.asarray(m, float)
    k = m.copy()
    k[:3, 3] *= MM
    g = outer(plate(np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], float), t, 0, mat=name), (0, 0, 1)).xf(m)
    return g, {name: after(k, flatmap((-w / 2 * MM, -h / 2 * MM, 0), (w * MM, 0, 0), (0, h * MM, 0)))}


def B(u, v, out=0.0, rz=0.0):
    """A place on the back, millimetres from its left and its top as one sees it; +Z of what is put there points outwards."""
    return np.asarray(T(u - 242, PB - out, ZT - 8 - v), float) @ np.asarray(R("x", 90), float) @ np.asarray(R("z", rz), float)


def F(u, v, out=0.0, rz=0.0):
    return np.asarray(T(242 - u, PF + out, ZT - 8 - v), float) @ np.asarray(R("z", 180), float) @ np.asarray(R("x", 90), float) @ np.asarray(R("z", rz), float)


def words(t, h, mat, res=1):
    """Flat letters h mm high in XY, middle at 0, looking to +Z."""
    g = text(t, 1.0, 0.0, mat, res, font=LETTERS)
    n = g.normals()[0][:, 2]
    ix = [i for i in range(len(g.f)) if n[i] > 0.5]
    for k in ("f", "m", "w", "a", "n"):
        v = getattr(g, k)
        setattr(g, k, np.asarray(v)[ix] if isinstance(v, np.ndarray) else [v[i] for i in ix])
    g = g.clean(1e-9)
    lo, hi = g.v.min(0), g.v.max(0)
    g.v = (g.v - (lo + hi) / 2) * (h / (hi[1] - lo[1]))
    return g


def lead(pts, r, m, per=3, n=5):
    return tube(catmull(pts, per), r, n, mat=m)


def common_materials():
    bare("steel", "#a9a59b", 0.30, rust=0.15, dirt=0.8, dust=0.15)
    bare("chrome", "#c9c6bd", 0.16, rust=0.10, dirt=0.6, dust=0.15)
    bare("steel_dark", "#5f5c57", 0.45, rust=0.35, dirt=0.9, dust=0.2)
    bare("brass", "#b08a4a", 0.34, rust=0.0, dirt=0.9, dust=0.1)
    plastic("bakelite", "#17110d", 0.28, dirt=0.6, dust=0.35)
    plastic("ivory", "#b7a67f", 0.42, dirt=0.8, dust=0.25)
    plastic("rubber", "#151412", 0.7, dirt=0.6, dust=0.3)
    for n, c in (("lead_grey", "#4d4b47"), ("lead_black", "#171614"), ("lead_red", "#7a1a10"), ("lead_brown", "#3d2618"), ("lead_white", "#9c9279"), ("lead_green", "#2f5a35")):
        s = Sh(n)
        c, ro = dirty(s, lin(c), 0.55, amount=0.6, dust=0.35)
        s.out(c, ro)
    s = Sh("flex")                                                              # cloth covered mains lead
    w = s.math("SINE", s.mul(s.add(s.pos(), 0.0) if False else s.local(0), 1500.0))
    c, ro = dirty(s, s.mix(lin("#3a2a1c"), lin("#a08a5c"), s.ss(0.2, 0.8, s.add(s.mul(w, 0.5), s.mul(s.noise(300, 2), 0.7)))), 0.95, amount=0.8, dust=0.3)
    s.out(c, ro, 0.0, s.noise(1500, 2), 0.3)
    s = Sh("gaffer")
    c, ro = dirty(s, s.shade(lin("#1f1e1c"), s.add(0.8, s.mul(s.noise(200, 4), 0.4))), 0.6, amount=0.4, dust=0.4)
    s.out(c, ro, 0.0, s.noise(900, 2), 0.3)


def amp_materials():
    common_materials()
    painted("case", "#4a5c44", "#7a766c", 0.36, wear=1.0, r=0.0016, var=0.10, dirt=1.0, dust=0.0, film=0.26, rust=0.6, hammer=0.0042)
    painted("back", "#43553f", "#7a766c", 0.40, wear=0.9, r=0.0012, var=0.16, dirt=1.1, dust=0.35, rust=0.6, hammer=0.0042, over="amp_back.png")
    printed("front", "amp_front.png", 0.42, dirt=0.6, paper="#7a766c", wear=0.6, r=0.0012, dust=0.1)
    printed("amp_meter", "amp_meter.png", 0.12, dirt=0.2, wear=0.0)
    printed("amp_plate", "amp_plate.png", 0.38, dirt=0.5, wear=0.5, paper="#c9c4b4")
    for n in ("tape_dale", "tape_nail", "tape_loud"):
        printed(n, n + ".png", 0.8, dirt=0.35, paper="#8a7a5a", wear=0.3, dust=0.1)
    s = Sh("tin_patch")                                                          # a beer tin, cut open and beaten flat
    c, _ = s.img("tin_pils.png", extend="REPEAT")
    e = s.mul(s.edge(0.0016), 0.9)
    scr = s.mul(s.ss(0.60, 0.64, s.noise(1.0, 4, 0.7, vec=s.pos((60, 400, 400)), seed=3.0)), 0.6)
    k = s.sat(s.add(e, scr))
    c, ro = dirty(s, s.mix(s.shade(c, 0.92), lin("#b9b5aa"), k), 0.34, amount=0.45, dust=0.0, film=0.2)
    s.out(c, ro, s.mul(k, 0.9), s.noise(26, 3), 0.5, depth=0.004)
    s = Sh("inside")
    c, ro = dirty(s, s.shade(lin("#2a251d"), s.add(0.7, s.mul(s.noise(40, 4), 0.6))), 0.8, amount=0.6, dust=0.9)
    s.out(c, ro)
    s = Sh("anode")
    s.out(s.shade(lin("#3c3a37"), s.add(0.8, s.mul(s.noise(300, 3), 0.4))), 0.5, 0.6)
    s = Sh("lamination")
    q = s.math("SINE", s.mul(s.local(0), 5200.0))
    c, ro = dirty(s, s.shade(lin("#3a332b"), s.add(0.85, s.mul(q, 0.2))), 0.5, amount=0.9, dust=0.8)
    s.out(c, ro, 0.5, q, 0.3, depth=0.0004)
    glass("glass_valve", "#c8a878", 0.16, 0.04)
    lit("glow_amber", "#ffab3d", 3.0)
    lit("glow_red", "#ff2a18", 4.0)
    lit("shade", "#a07424", 0.55, 0.6)                                          # the room's lamp shade: a weak warm glow


def valve(r, h, n=10):
    """Standing on z = 0, its glass, what is in it, and the part that glows (seen from the back only)."""
    g = [lathe([(r * 0.88, 0), (r * 0.9, h * 0.14), (r * 0.8, h * 0.16)], n, "bakelite", caps=(False, False), ang=40),
         lathe([(r * 0.8, h * 0.15), (r, h * 0.26), (r, h * 0.80), (r * 0.72, h * 0.96), (0, h)], n, "glass_valve", caps=(False, False), ang=180),
         box(r * 1.24, r * 0.62, h * 0.46, 0, 1, "anode").move(0, 0, h * 0.50), lathe([(0, h * 0.268), (r * 0.62, h * 0.268)][::-1], 8, "shade", caps=(False, False)),
         lathe([(r * 0.60, h * 0.76), (0, h * 0.76)], 8, "ivory", caps=(False, False))]
    for q in (1, -1):
        x, w = q * r * 0.20, r * 0.055
        for z0, z1 in ((0.33, 0.67), (0.18, 0.262)):
            g.append(Geo(np.array([(x - w, -r * 0.33, h * z0), (x + w, -r * 0.33, h * z0), (x + w, -r * 0.33, h * z1), (x - w, -r * 0.33, h * z1)]), [(0, 1, 2, 3)], "glow_amber", 30))
    return join(*g)


def shell():
    """The case: folded steel, open in the back for the valves, a hole with bars over them, one corner beaten in."""
    r = 9.0
    x1, z0, z1 = W / 2, ZB, ZT
    xh0, xh1 = -224.0, -40.0                                                    # the hole over the valves
    arc = lambda cx, cz, a0: [(cx + r * math.cos(math.radians(a0 + q)), cz + r * math.sin(math.radians(a0 + q))) for q in (0, 45, 90)]        # noqa: E731
    o = arc(x1 - r, z1 - r, 0) + [(x, z1) for x in (225, 205, 185, 160, 60, xh1, xh0)] + arc(-x1 + r, z1 - r, 90) + arc(-x1 + r, z0 + r, 180) + arc(x1 - r, z0 + r, 270) + [(x1, z) for z in (130, 160, 180, 200)]
    ys = [-D / 2, -118.0, -88.0, -56.0, 0.0, D / 2]
    yh0, yh1 = -118.0, 0.0
    n = len(o)
    V = [(x, y, z) for y in ys for x, z in o]
    f = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(len(ys) - 1) for i in range(n)]
    f = [q[::-1] for q in f]
    P = np.array(V, float)

    def hole(q):
        c = P[list(q)].mean(0)
        return c[2] > z1 - 0.1 and xh0 < c[0] < xh1 and yh0 < c[1] < yh1
    g = Geo(P, [q for q in f if not hole(q)], "case", 40)
    fn = g.normals()[0]
    c = np.array([P[list(q)].mean(0) for q in g.f])
    if (fn * (c - (0, 0, (z0 + z1) / 2)))[:, [0, 2]].sum() < 0:
        g.f = [q[::-1] for q in g.f]
        g.w = [w[::-1] if isinstance(w, np.ndarray) else w for w in g.w]
    out = [g]
    ins = lambda k: [((x1 - k) / x1 * x, (z0 + z1) / 2 + ((z1 - z0) / 2 - k) / ((z1 - z0) / 2) * (z - (z0 + z1) / 2)) for x, z in o]            # noqa: E731
    for y, yp, s in ((-D / 2, PB, 1), (D / 2, PF, -1)):                          # turned in edges
        a, b, d = np.array(o), np.array(ins(3.2)), np.array(ins(3.2))
        V = [(x, y, z) for x, z in a] + [(x, y, z) for x, z in b] + [(x, yp + s * 1.0, z) for x, z in d]
        f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(2) for i in range(n)]
        q = Geo(np.array(V, float), f, "case", 40)
        nn = q.normals()[0]
        if nn[:n, 1].sum() * s > 0:
            q.f = [t[::-1] for t in q.f]
            q.w = [t[::-1] if isinstance(t, np.ndarray) else t for t in q.w]
        out.append(q)
    # rim of the hole and the bars across it
    out.append(sweep([(xh0, yh0, z1), (xh1, yh0, z1), (xh1, yh1, z1), (xh0, yh1, z1)], [(-2.4, 0.9), (-2.4, -4), (1.2, -4), (1.2, 0.9)], closed=True, up=(0, 0, 1), mat="case", ang=40))
    for i in range(11):
        x = xh0 + (i + 1) * (xh1 - xh0) / 12
        out.append(box(4.2, yh1 - yh0, 2.2, 0, 1, "case").move(x, (yh0 + yh1) / 2, z1 - 0.8))
    for s in (1, -1):                                                           # louvres in the sides
        for i in range(8):
            y = 20 + i * 13.0
            w = np.array([(0, -4.2, -30), (3.4, 2.4, -26), (3.4, 2.4, 26), (0, -4.2, 30), (0, 2.4, -30), (0, 2.4, 30)], float)
            q = Geo(w, [(0, 1, 2, 3), (0, 4, 1), (3, 2, 5)], "case", 30)
            k = Geo(w, [(1, 4, 5, 2)], "inside", 30)
            z = join(q, k)
            if s < 0:
                z.v = z.v * (-1, 1, 1)
                z.f = [t[::-1] for t in z.f]
                z.w = [t[::-1] if isinstance(t, np.ndarray) else t for t in z.w]
            out.append(z.move(s * x1, y, 122))
    g = join(*out)
    c0 = np.array((x1, -D / 2, z1))

    def dent(p):                                                                # dropped once, on this corner
        d = np.linalg.norm((p - c0) * (1.0, 0.8, 1.0), axis=1)
        k = np.clip(1 - d / 88.0, 0, 1) ** 1.4
        return p + k[:, None] * np.array((-20.0, 13.0, -17.0))
    return g.warp(dent)


def amp():
    g, maps, texts = [shell()], {}, []
    # panels
    bw, bh = 484.0, 199.0
    hole = [(N.WINDOW[0] - 242, 199 - N.WINDOW[1] - N.WINDOW[3]), (N.WINDOW[0] + N.WINDOW[2] - 242, 199 - N.WINDOW[1] - N.WINDOW[3]), (N.WINDOW[0] + N.WINDOW[2] - 242, 199 - N.WINDOW[1]), (N.WINDOW[0] - 242, 199 - N.WINDOW[1])]
    o = [(-242, 0), (242, 0), (242, 150), (226, 180), (198, 199), (-242, 199)]   # the corner of the panel went with the case
    g.append(plate(np.array(o, float), 1.5, 0, holes=[np.array(hole, float)], mat="back").rot("x", 90).move(0, PB + 1.5, ZT - 8 - 199))
    g[-1] = outer(g[-1], (0, -1, 0))
    maps["back"] = flatmap((-242 * MM, 0, (ZT - 8 - bh) * MM), (bw * MM, 0, 0), (0, 0, bh * MM))
    g.append(plate(np.array([(-242, 0), (242, 0), (242, 199), (-242, 199)], float), 1.5, 0, mat="front").rot("x", 90).rot("z", 180).move(0, PF - 1.5, ZT - 8 - 199))
    g[-1] = outer(g[-1], (0, 1, 0))
    maps["front"] = FRONT(bw, bh, ZT - 8 - bh)
    # behind the window: a compartment with the valves
    x0, x1, y0, y1, zf = -228.0, -36.0, PB + 1.6, 6.0, 78.0
    q = [((x0, y0, zf), (x1, y0, zf), (x1, y1, zf), (x0, y1, zf)), ((x0, y1, zf), (x1, y1, zf), (x1, y1, ZT - 3), (x0, y1, ZT - 3)), ((x0, y0, zf), (x0, y1, zf), (x0, y1, ZT - 3), (x0, y0, ZT - 3)), ((x1, y1, zf), (x1, y0, zf), (x1, y0, ZT - 3), (x1, y1, ZT - 3))]
    P = np.array([p for f in q for p in f], float)
    g.append(Geo(P, [(0, 1, 2, 3), (4, 5, 6, 7), (8, 9, 10, 11), (12, 13, 14, 15)], "inside", 20))
    a, b = valve(19.0, 96.0), valve(10.5, 56.0, 8)
    for v, x, y, t in ((a, -196, -84, 8), (a, -146, -88, -20), (b, -106, -104, 30), (b, -78, -104, -12)):
        g.append(v.rot("z", t).move(x, y, zf))
    tr = join(box(44, 52, 56, 0, 1, "lamination").move(0, 0, 32), box(26, 66, 40, 0, 1, "inside").move(0, 0, 32))
    g.append(tr.move(-86, -42, zf))
    # window: frame and six bars
    x, y, w, h = N.WINDOW
    g.append(sweep([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(-2.0, 0), (2.4, 0), (1.6, 2.6), (-2.0, 2.6)], closed=True, up=(0, 0, 1), mat="case", ang=40).xf(B(x + w / 2, y + h / 2)))
    for i in range(6):
        g.append(box(w, 4.6, 2.0, 0, 1, "case").xf(B(x + w / 2, y + (i + 1) * h / 7, 0.6, 0.0 if i != 2 else 0.8)))
    # sockets for the microphones
    sock = join(lathe([(15, 0), (15, 1.6), (12.2, 1.8), (12.0, 7), (10.2, 7)], 12, "chrome", caps=(False, False), ang=40), lathe([(10.2, 7), (10.0, 1.0), (0, 1.0)], 12, "bakelite", caps=(False, False), ang=40))
    ring = lathe([(15, 0), (15, 1.6), (12.2, 1.8), (12.0, 3)], 12, "chrome", caps=(False, False), ang=40)
    for i, (u, v) in enumerate(N.MICS):
        g.append((ring if i in (0, 3) else sock).xf(B(u, v)))
    # terminals
    x, y, w, h = N.STRIP
    g.append(box(w, h, 10, 1.6, 1, "bakelite").xf(B(x + w / 2, y + h / 2, 5)))
    for i, u in enumerate(N.TERMS):
        g.append(lathe([(3.0, 0), (3.0, 3.8), (6.0, 4.4), (5.8, 9.4), (0, 10.4)], 6, "brass" if i not in (2,) else "lead_red", caps=(False, False), ang=40).xf(B(u, y + h / 2, 10)))
    # maker's plate, voltage selector, fuses, mains
    x, y, w, h = N.PLATE
    texts.append(label("amp_plate", w, h, B(x + w / 2, y + h / 2, 0.0), 0.8))
    for sx in (1, -1):
        for sy in (1, -1):
            if (sx, sy) != (1, -1):                                             # one of its rivets has gone
                g.append(lathe([(2.2, 0), (1.4, 1.2), (0, 1.5)], 6, "steel", caps=(False, False), ang=90).xf(B(x + w / 2 + sx * (w / 2 - 4), y + h / 2 + sy * (h / 2 - 4), 0.6)))
    texts.append(label("tape_dale", 46, 14, B(x + 80, y + h + 4.2, 1.2, -4), 0.3))
    u, v = N.SELECT
    g.append(join(lathe([(18, 0), (18, 2.2), (14.8, 3.0), (14.4, 6.5), (0, 6.5)], 12, "bakelite", caps=(False, False), ang=40), box(22, 3.0, 1.4, 0, 1, "steel").move(0, 0, 6.7), box(1.6, 6, 0.6, 0, 1, "ivory").move(0, 11, 6.7)).xf(B(u, v, 0, -20)))
    fuse = lathe([(12.0, 0), (12.0, 2.4), (9.4, 3.0), (9.0, 15.0), (0, 15.5)], 9, "bakelite", caps=(False, False), ang=40)
    g.append(join(fuse, box(12, 2.0, 0.8, 0, 1, "steel").move(0, 0, 15.6)).xf(B(*N.FUSES[1])))
    g.append(lathe([(12.0, 0), (12.0, 2.4), (9.0, 3.0), (8.0, 1.0), (0, 1.0)], 10, "bakelite", caps=(False, False), ang=40).xf(B(*N.FUSES[0])))     # the other cap is lost, and so is the fuse
    nail = join(rod((0, 0, -4), (0, 0, 20), 1.7, 6, "steel_dark"), lathe([(1.7, 19.6), (4.4, 20), (4.4, 21), (0, 21.2)], 8, "steel_dark", caps=(False, False), ang=40))
    g.append(nail.rot("y", 7).xf(B(*N.FUSES[0])))
    texts.append(label("tape_nail", 58, 11, B(N.FUSES[0][0] - 24, N.FUSES[0][1] - 21.5, 0.2, 2.5), 0.3))
    g.append(lathe([(11, 0), (11, 2.4), (4.4, 5.6)], 10, "rubber", caps=(False, False), ang=50).xf(B(*N.MAINS)))
    for u, v in ((8, 8), (8, 191), (476, 191), (212, 8), (212, 191), (408, 8)):   # screws of the back, no two alike
        k = (u * 7 + v) % 3
        s = lathe([(4.4, 0), (3.6, 1.9), (0, 2.7)], 6, ("steel", "brass", "steel_dark")[k], caps=(False, False), ang=80)
        slot = Geo(np.array([(-3.4, -0.45, 2.75), (3.4, -0.45, 2.75), (3.4, 0.45, 2.75), (-3.4, 0.45, 2.75)]), [(0, 1, 2, 3)], "bakelite", 30)
        g.append(join(s, slot).rot("z", (u * 37 + v) % 180).xf(B(u, v)))
    # the corner that was dropped: a beer tin over it, four screws and some tape
    cx, cz = W / 2, ZT
    fold = [(150, cz + 2.2), (186, cz + 1.2), (220, cz - 0.4), (238, cz - 5.5), (246, cz - 14), (249, cz - 30), (251, cz - 58), (252, cz - 84)]
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(fold), axis=0).T))])
    ny = 4
    V, UV = [], []
    for j in range(ny + 1):
        y = -D / 2 - 1.0 + j * 21.0
        for i, (x, z) in enumerate(fold):
            b = 1.4 * math.sin(i * 1.7 + j * 1.1)
            V.append((x + b * 0.4, y + (2.0 * math.sin(i * 2.3) if j == ny else 0), z + b * 0.5))
            UV.append((L[i], j * 21.0))
    m = len(fold)
    f = [(j * m + i, (j + 1) * m + i, (j + 1) * m + i + 1, j * m + i + 1) for j in range(ny) for i in range(m - 1)]
    pt = Geo(np.array(V, float), f, "tin_patch", 60)
    if pt.normals()[0][:, 2].sum() < 0:
        pt.f = [q[::-1] for q in pt.f]
        pt.w = [q[::-1] if isinstance(q, np.ndarray) else q for q in pt.w]
    g.append(pt)
    fl = outer(plate(np.array([(188, ZT + 0.5), (226, ZT - 2), (243, ZT - 11), (250, ZT - 34), (250, ZT - 74), (239, ZT - 70), (226, ZT - 47), (207, ZT - 21), (192, ZT - 12)], float), 0.9, 0, mat="tin_patch").rot("x", 90).move(0, -D / 2 - 0.6, 0), (0, -1, 0))
    g.append(fl)

    def tin(p, c):
        """The picture of the tin runs over the corner: the band with the name along the top and once more, askew, on the back."""
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        s = np.where(z > (cz - 6) * MM, x, 0.246 + (cz * MM - z))
        bk = c[:, 1] < (-D / 2 - 0.55) * MM                                      # the flap; everything else is the bent sheet
        q = math.radians(-9)
        bx, bz = x - 0.209, z - (cz - 34) * MM
        u1, v1 = 0.30 + (bx * math.cos(q) + bz * math.sin(q)) / 0.207, 0.49 + (-bx * math.sin(q) + bz * math.cos(q)) / 0.140
        return np.stack([np.where(bk, u1, 0.10 + (s - 0.15) / 0.207), np.where(bk, v1, 0.49 + (y + 0.100) / 0.140)], 1)
    maps["tin_patch"] = tin
    sc = lathe([(4.0, 0), (3.2, 1.7), (0, 2.4)], 7, "steel", caps=(False, False), ang=80)
    for x, y, z, a, b in ((164, -128, cz + 2.4, 0, 0), (168, -74, cz + 2.4, 0, 0), (251.5, -124, cz - 70, 90, 0), (251.5, -76, cz - 70, 90, 0), (241, -D / 2 - 1.5, cz - 58, 0, 90), (199, -D / 2 - 1.5, cz - 9, 0, 90)):
        g.append(sc.rot("y", a).rot("x", b).move(x, y, z))
    for y, w, x in ((-52, 24, 200),):
        s = sweep([(x - 66, y, cz + 0.9), (x, y + 1, cz + 1.4), (232, y, cz + 0.4), (246, y, cz - 6), (251, y, cz - 20), (251.6, y - 2, cz - 74)], [(w / 2, 0.25), (-w / 2, 0.25), (-w / 2, -0.25), (w / 2, -0.25)], up=(0, 1, 0) if False else (0, 0, 1), mat="gaffer", ang=60)
        g.append(s)
    texts.append(label("tape_loud", 70, 13, np.asarray(T(62, -103, ZT + 0.1), float) @ np.asarray(R("z", 3), float), 0.3))
    # front
    kn = join(lathe([(15.5, 0), (15.2, 3.0), (11.2, 5.0), (10.4, 18.4), (0, 19)], 8, "bakelite", caps=(False, False), ang=40), Geo(np.array([(-0.8, 1, 19.1), (0.8, 1, 19.1), (0.8, 10, 18.9), (-0.8, 10, 18.9)]), [(0, 1, 2, 3)], "ivory", 30))
    for i, u in enumerate((40, 100, 160, 220, 296, 356, 430)):
        k = 1.3 if i == 6 else 1.0
        g.append(kn.xf(np.diag((k, k, 1.0, 1.0))).rot("z", (-88, 135, 135, 60, 20, -12, -62)[i]).xf(F(u, 154)))
    tg = join(lathe([(8, 0), (7.6, 2.4), (4.4, 2.8), (0, 5.8)], 7, "chrome", caps=(False, False), ang=40), rod((0, 0, 4), (0, -7, 17), 1.8, 4, "chrome", 2.8))
    for i in range(4):
        g.append(tg.rot("z", 0 if i in (0, 2) else 180).xf(F(330 + i * 38, 40)))
    g.append(tg.xf(np.diag((1.3, 1.3, 1.3, 1.0))).xf(F(48, 103)))
    g.append(join(lathe([(8.4, 0), (8.0, 4), (6.4, 5)], 10, "chrome", caps=(False, False), ang=40), lathe([(6.4, 4.6), (6.0, 8), (0, 10.4)], 8, "glow_red", caps=(False, False), ang=90)).xf(F(116, 98)))
    texts.append(label("amp_meter", 92, 52, F(246, 44, 0.4), 0.5))
    g.append(sweep([(-48, -28, 0), (48, -28, 0), (48, 28, 0), (-48, 28, 0)], [(-2.2, 0), (2.4, 0), (1.4, 5.0), (-1.6, 5.0)], closed=True, up=(0, 0, 1), mat="bakelite", ang=30).xf(F(246, 44)))
    for s in (1, -1):
        x = s * 244
        g.append(tube(catmull([(x, PF, 62), (x, PF + 26, 64), (x, PF + 34, 78), (x, PF + 34, 168), (x, PF + 26, 182), (x, PF, 184)], 1), 4.6, 6, mat="chrome"))
    for sx in (1, -1):
        for sy in (1, -1):
            g.append(lathe([(11, 0), (13, ZB)], 7, "rubber", caps=(False, False)).move(sx * 214, sy * 112, 0))
    # ---- leads
    y0 = PB
    w = []

    def plug(u, v, m="chrome"):
        q = join(lathe([(11.4, 1.8), (11.6, 14), (9.4, 15.5), (8.2, 32), (4.0, 34)], 9, m, caps=(False, False), ang=40), lathe([(4.8, 33), (3.6, 47)], 6, "rubber", caps=(False, False)))
        g.append(q.xf(B(u, v)))
        return (u - 242, y0 - 46, ZT - 8 - v)
    p = plug(*N.MICS[0])
    w.append(lead([p, (p[0] - 2, p[1] - 14, p[2] - 6), (p[0] - 14, p[1] - 26, 26), (p[0] - 6, p[1] - 22, 5), (-140, -226, 4), (-60, -206, 4), (20, -222, 5), (70, -196, 9), (40, -168, 5), (-20, -150, 4), (-60, -110, 5)], 3.4, "lead_grey"))
    p = plug(*N.MICS[3], "steel_dark")
    pts = [p, (p[0] + 3, p[1] - 14, p[2] - 8), (p[0] + 10, p[1] - 22, 20)]
    for i in range(17):                                                         # a coil nobody unrolled
        t = i * TAU / 6.0
        rr = 36 + 4 * math.sin(i * 1.9)
        pts.append((-92 + rr * 1.25 * math.cos(t) + 2 * math.sin(i), -206 + rr * 0.62 * math.sin(t), 5 + i * 0.75 + 1.5 * math.sin(i * 2.7)))
    pts += [(-150, -176, 6), (-190, -150, 4), (-200, -110, 5)]
    w.append(lead(pts, 2.9, "lead_black", 2, 4))
    tw = lathe([(5, -9), (8.6, -8), (8.8, 8), (5, 9)], 8, "gaffer", caps=(False, False), ang=40).rot("y", 90).rot("z", 78).move(-138, -204, 11)
    g.append(tw.xf(np.eye(4)))
    ends = []
    for i, m, x, y, z in ((0, "lead_black", 30, -192, 13), (1, "lead_white", 22, -186, 12), (3, "lead_red", 38, -190, 13), (5, "lead_brown", 46, -186, 12), (6, "lead_brown", 53, -182, 12)):
        u = N.TERMS[i]
        q = np.array((u - 242, y0 - 15, ZT - 8 - N.STRIP[1] - N.STRIP[3] / 2))
        w.append(lead([q + (4, 1, -4), q + (5, -7, -14), q + (3 - i * 2, -20 - i * 2, -30), q + (-6 - i * 4, -30 - i * 3, -44), (x + 36 + i * 5, y - 8 - i * 3, 12 + i * 3), (x + 14, y - 3, z)], 1.6, m, 3, 3))
        ends.append((x, y, z))
    g.append(box(36, 15, 12, 1.4, 1, "ivory").rot("z", -14).move(34, -187, 9))        # connector block, not in any box
    for i in range(4):
        g.append(lathe([(2.6, 0), (0, 0.5)], 6, "brass", caps=(False, False)).move(-13 + i * 8.6, 3.4, 0).rot("z", -14).move(34, -187, 15.2))
    w.append(lead([(20, -190, 9), (-4, -196, 6), (-26, -236, 4), (30, -252, 4), (92, -236, 5), (120, -200, 12), (96, -170, 14), (60, -156, 7), (30, -128, 5), (20, -100, 5)], 4.2, "lead_grey"))
    u, v = N.MAINS
    q = np.array((u - 242, y0 - 5, ZT - 8 - v))
    w.append(lead([q, q + (0, -14, -1), q + (3, -26, -12), (214, -178, 22), (196, -188, 6), (168, -206, 5), (150, -190, 12), (166, -176, 18), (184, -192, 13), (170, -210, 6), (140, -216, 4), (100, -200, 5), (104, -160, 5), (130, -110, 5)], 4.0, "flex"))
    q = np.array((204.0, y0 - 2, 34.0))
    g.append(join(lathe([(4.6, 0), (4.4, 1.6), (2.6, 2.6), (0, 2.8)], 8, "brass", caps=(False, False), ang=80)).rot("x", 90).move(204, y0, 34))
    w.append(lead([q, q + (-6, -10, 2), q + (-20, -22, -8), (160, -170, 8), (120, -166, 7), (84, -186, 6), (40, -214, 7), (-10, -190, 6), (-34, -160, 5), (-30, -110, 5)], 1.5, "lead_green", 2, 3))
    cnt = {}
    for q in g + w:
        for f, m in zip(q.f, q.m):
            cnt[m] = cnt.get(m, 0) + len(f) - 2
    print("TRIS", sum(cnt.values()), sorted(cnt.items(), key=lambda t: -t[1]))
    parts = [Part(mm(g), maps=maps, dens={None: 0.62, "case": 0.62, "back": 1.0, "front": 0.72, "inside": 0.3, "rubber": 0.35, "tin_patch": 0.95, "anode": 0.3, "chrome": 0.5, "bakelite": 0.5}), Part(mm(w), dens=0.24)]
    for q, m in texts:
        parts.append(Part(mm(q), maps=m, dens=1.7 if "amp_plate" in m else 1.3))
    return Prop("pa_amplifier", parts, "Valve amplifier from the closed bingo hall, front to +Y, its busy side (valves behind bars, terminals, cables) is the back. The origin is the middle of its case; the cables take 0.11 m more behind it.",
                case=[round(W * MM, 3), round(ZT * MM, 3), round(D * MM, 3)], valves=game((-150 * MM, -88 * MM, 125 * MM)), meter=game(((242 - 246) * MM, PF * MM, (ZT - 52) * MM)))

# ---------------------------------------------------------------- the till

K9 = 0.82                                                                        # the scan stands 0.62 m high, ours takes the place of a smaller one
PIC = next(d for d in PH if os.path.exists(d + "/CashRegister_01/CashRegister_01.gltf")) + "/CashRegister_01/textures/CashRegister_01_%s_" + ("2k" if "_2k" in next(d for d in PH if os.path.exists(d + "/CashRegister_01/CashRegister_01.gltf")) else "1k") + ".jpg"


def S(x, y, z):
    """Millimetres of the scan (front to -Y, drawer open) to ours."""
    return np.array((-(x - 18.0) * K9, -(y + 45.0) * K9, (z - 2.0) * K9))


def till_materials():
    common_materials()
    s = Sh("till_body")                                                          # forty years of cigarettes and of hands on cream enamel
    c, _ = s.img(PIC % "diff", "src", extend="REPEAT")
    a, _ = s.img(PIC % "arm", "src", True, "REPEAT")
    ro, me = s.chan(a, 1), s.chan(a, 2)
    enamel = s.inv(s.ss(0.35, 0.65, me))
    y = s.mix(lin("#e6d8b8"), lin("#bfa574"), s.ss(0.35, 0.75, s.noise(7, 4, 0.6)))
    c = s.mix(s.shade(c, 0.58), s.shade(s.mix(c, y, 0.94, "MULTIPLY"), 0.74), enamel)
    grime = s.mul(s.ss(0.36, 0.68, s.noise(24, 6, 0.7, seed=3.0)), s.ss(0.24, 0.06, s.local(2)), 0.65)
    c = s.mix(c, lin("#3a2c1c"), grime)
    runs = s.mul(s.ss(0.56, 0.70, s.noise(1.0, 4, 0.55, vec=s.pos((70, 70, 5)), seed=8.0)), 0.35, enamel)
    c = s.mix(c, lin("#5a4224"), runs)
    e = s.mul(s.ss(0.46, 0.62, s.add(s.mul(s.edge(0.0018), 0.62), s.mul(s.noise(70, 6, 0.7, seed=1.0), 0.42))), 0.85)
    c = s.mix(c, lin("#5d5850"), e)
    c, ro = dirty(s, c, s.add(s.mul(ro, 0.85), 0.08), ao=0.022, amount=0.95, dust=0.25)
    m = s.out(c, ro, s.max(s.mul(me, 0.9), s.mul(e, 0.6)))
    q = s.n("ShaderNodeNormalMap", uv_map="src")
    s.put(q.inputs["Color"], s.img(PIC % "nor_gl", "src", True, "REPEAT")[0])
    s.put(next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Normal"], q.outputs[0])
    for n, r in (("till_name", 0.35), ("till_maker", 0.38), ("till_drums", 0.16), ("till_drum0", 0.16), ("till_flag", 0.8), ("till_flag2", 0.85), ("till_credit", 0.85), ("till_service", 0.6), ("till_roll", 0.75), ("till_tag", 0.85),
                 ("tape_kick", 0.8), ("tape_one", 0.8)):
        printed(n, n + ".png", r, dirt=0.2, paper="#8a7a5a", wear=0.25, dust=0.05)
    s = Sh("paper_plain")
    s.out(s.shade(lin("#b9ae92"), s.add(0.85, s.mul(s.noise(60, 4), 0.3))), 0.85)
    s = Sh("putty")
    s.out(s.shade(lin("#4a5a63"), s.add(0.7, s.mul(s.noise(200, 4), 0.6))), 0.7)
    s = Sh("tape_old")                                                           # clear tape that has not been clear for years
    c, ro = dirty(s, s.shade(lin("#9c7c3e"), s.add(0.8, s.mul(s.noise(80, 4), 0.4))), 0.3, amount=0.5)
    s.out(c, ro)
    wood("skewer", "#7a5a34", "#b08c5a", 0.7, axis=(12, 12, 1), wear=0.2)
    lit("glow_green", "#8ef03a", 1.3)


def till_scan():
    """The scan without its drawer full of foreign money, without foreign names, with small things in fewer triangles."""
    ob = scan("CashRegister_01")
    me = ob.data
    n = len(me.polygons)
    vs = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", vs)
    vs = vs.reshape(-1, 3) * 1000
    _, ix = np.unique(np.round(vs, 2), axis=0, return_inverse=True)
    ix = ix.reshape(-1)
    up = np.arange(ix.max() + 1)

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    fv = [[ix[v] for v in p.vertices] for p in me.polygons]
    for q in fv:
        for v in q[1:]:
            up[root(q[0])] = root(v)
    of = np.array([root(q[0]) for q in fv])
    mat = np.array([p.material_index for p in me.polygons])
    gone, cls = np.zeros(n, bool), np.zeros(n, int)
    moved = []
    for r in np.unique(of):
        f = np.flatnonzero(of == r)
        P = vs[sorted({v for i in f for v in me.polygons[i].vertices})]
        lo, hi = P.min(0), P.max(0)
        c, d = (lo + hi) / 2, hi - lo
        inside = lambda *b: all(b[k][0] - 1.5 <= lo[k] and hi[k] <= b[k][1] + 1.5 for k in range(3))      # noqa: E731,B023
        if lo[1] < -440 and hi[2] > 125 and len(f) > 60:                         # front of the drawer: pushed home
            moved += sorted({v for i in f for v in me.polygons[i].vertices})
        elif hi[2] < 120 and lo[2] > 38:                                         # what was in it, and its name plate
            gone[f] = True
        elif mat[f].any() or inside((-155, 110), (30, 147), (560, 612)) or inside((140, 195), (20, 30), (560, 590)):      # windows
            gone[f] = True
        elif inside((-66, 106), (-59, -36), (489, 522)) or inside((-124, 73), (160, 168), (507, 548)) or inside((-28, 70), (-199, -192), (170, 219)):      # names
            gone[f] = True
        elif inside((92, 130), (-216, -182), (262, 301)) or inside((82, 118), (-198, -188), (279, 322)) or inside((144, 193), (-88, -20), (510, 536)):      # key fobs, ring, receipt
            gone[f] = True
        elif max(d) < 62 and len(f) > 58:
            cls[f] = 1                                                           # turned knobs, locks and levers
        elif max(d) < 18 and 30 < len(f) <= 58:
            cls[f] = 2                                                           # screws
        elif max(d) < 40 and 30 < len(f) <= 58:
            cls[f] = 3                                                           # keys
        elif len(f) > 90 and max(d) < 160:
            cls[f] = 4                                                           # crank
        del c
    me.vertices.foreach_get("co", vsf := np.empty(len(me.vertices) * 3))
    vsf = vsf.reshape(-1, 3)
    vsf[moved, 1] += 0.172
    me.vertices.foreach_set("co", vsf.reshape(-1))
    for q in list(me.attributes):
        if q.name in ("custom_normal", "sharp_edge", "sharp_face"):
            me.attributes.remove(q)
    out = []
    for k, ratio in ((0, 1.0), (1, 0.31), (2, 0.36), (3, 0.80), (4, 0.6)):
        o = ob.copy()
        o.data = me.copy()
        bpy.context.scene.collection.objects.link(o)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in range(n) if gone[i] or cls[i] != k], context="FACES")
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(o.data)
        bm.free()
        if ratio < 1:
            md = o.modifiers.new("d", "DECIMATE")
            md.ratio = ratio
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier="d")
        print("CLASS", k, int((cls[~gone] == k).sum()), "->", sum(len(p.vertices) - 2 for p in o.data.polygons))
        out.append(o)
    bpy.data.objects.remove(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for o in out:
        o.select_set(True)
    bpy.context.view_layer.objects.active = out[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = "till"
    M = np.asarray(R("z", 180), float) @ np.diag((K9, K9, K9, 1.0)) @ np.asarray(T(-0.018, 0.045, -0.002), float)
    ob.data.transform(Matrix([list(r) for r in M]))
    ob.data.materials.clear()
    ob.data.materials.append(bpy.data.materials["till_body"])
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(38))
    ob.data.update()
    return ob


def till():
    ob = till_scan()
    t = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())

    def ray(o, d):
        """Where a ray meets the till, in mm, and the direction the surface looks to."""
        h = t.ray_cast(Vector(np.asarray(o, float) * MM), Vector(d).normalized())
        if h[0] is None:
            raise ValueError("nothing there: %s %s" % (o, d))
        n = np.array(h[1])
        return np.array(h[0]) * 1000, n if n @ np.asarray(d, float) < 0 else -n

    def on(o, d, up=(0, 0, 1), rz=0.0, out=0.0):
        """Matrix that lays a label where a ray meets the till: +Z out of the surface, +Y towards up."""
        p, n = ray(o, d)
        y = np.asarray(up, float) - n * (n @ np.asarray(up, float))
        y /= np.linalg.norm(y)
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(y, n), y, n, p + n * out
        return m @ np.asarray(R("z", rz), float)
    g, texts = [], []
    back, front = (0, 1, 0), (0, -1, 0)
    # names
    texts.append(label("till_name", 158, 30, on((35.7, -400, 430.9), back), 2.6))
    m, m2 = on((90, 300, 412.9), front), on((-93, 300, 412.9), front)            # the old plate lay in a recess: ours goes over it
    m[:3, 3] = (m[:3, 3] + m2[:3, 3]) / 2
    print("SLOPE", m[:3, 2].round(3), m2[:3, 2].round(3), m[:3, 3].round(1))
    texts.append(label("till_name", 153, 29, m, 2.6))
    texts.append(label("till_name", 153, 29, on((0.4, 300, 57.0), front), 2.6))
    texts.append(label("till_maker", 77, 37, on((-2.5, 300, 157.8), front), 0.8))
    # windows. In the one to the customers the words are lit
    x, _, z = S(-23, 0, 587.5)
    y = S(0, 141, 0)[1]
    g.append(outer(plate(np.array([(-108, -20), (108, -20), (108, 20), (-108, 20)], float), 0.5, 0, mat="bakelite"), (0, 0, 1)).rot("x", 90).move(x, y - 0.2, z))
    w = words("NO SALE", 27.0, "glow_green")
    g.append(w.rot("x", 90).move(x, y - 1.0, z))
    m = np.asarray(T(x, S(0, 39, 0)[1], z), float) @ np.asarray(R("z", 180), float) @ np.asarray(R("x", 85), float)
    texts.append(label("till_drums", 216, 38, m, 0.3))
    x2, y2, z2 = S(167.5, 25.0, 573.0)
    texts.append(label("till_drum0", 40, 20, np.asarray(T(x2, y2, z2), float) @ np.asarray(R("z", 180), float) @ np.asarray(R("x", 83), float), 0.3))
    # what the customers get to read
    m = on((10, -400, 322), back, rz=-2.2)
    texts.append(label("till_credit", 122, 86, m, 0.4))
    for u, v, a in ((-58, 40, 42), (59, 41, -40)):
        g.append(plate(np.array([(-17, -8), (17, -8), (17, 8), (-17, 8)], float), 0.25, 0, mat="tape_old").rot("z", a).move(u, v, 0.5).xf(m))
    texts.append(label("till_service", 64, 50, on((-68, -400, 196), back, rz=1.4), 0.25))
    texts.append(label("tape_one", 58, 13, on((20, -400, 153), back, rz=-1.5), 0.25))
    # the flag on a skewer in a lump of putty
    fx, fy = S(197, 142, 0)[:2]
    p, _ = ray((fx, fy, 700), (0, 0, -1))
    q = np.asarray(T(*p), float) @ np.asarray(R("y", -5), float) @ np.asarray(R("x", 4), float) @ np.asarray(R("z", 9), float)
    g.append(lathe([(10, -1), (9.4, 2.4), (6.0, 5.2), (1.6, 7.2)], 8, "putty", caps=(False, False), ang=120).xf(np.diag((1.15, 0.9, 1, 1))).xf(q))
    g.append(rod((0, 0, 2), (0, 0, 128), 1.4, 5, "skewer").xf(q))
    W_, H_, z0 = 138.0, 88.0, 32.0

    def wave(sgn):
        def fn(u, v):
            d = u * W_
            return (4 - d, sgn * 0.35 - 1.6 + 5.0 * math.sin(u * 3.4) * u, z0 + v * H_ - 7.0 * u * u)
        return fn
    a = grid(wave(-1), 6, 1, "till_flag", ang=80)
    b = grid(wave(1), 6, 1, "till_flag2", ang=80)
    for k, sg in ((a, -1), (b, 1)):
        if k.normals()[0][:, 1].sum() * sg < 0:
            k.f = [f[::-1] for f in k.f]
            k.w = [f[::-1] if isinstance(f, np.ndarray) else f for f in k.w]
    qi = np.linalg.inv(np.asarray(q, float))

    def flag(side):
        def fn(pt, c):
            l_ = pt * 1000 @ qi[:3, :3].T + qi[:3, 3]
            u = (4 - l_[:, 0]) / W_
            v = (l_[:, 2] + 7.0 * u * u - z0) / H_
            return np.stack([1 - u if side < 0 else u, v], 1)
        return fn
    texts.append((a.xf(q), {"till_flag": flag(-1)}))
    texts.append((b.xf(q), {"till_flag2": flag(1)}))
    # the day so far: a strip laid over the shelf at the side
    ys = S(0, 22, 0)[1]
    e, _ = ray((S(270, 0, 0)[0], ys, 700), (0, 0, -1))
    xe = S(282, 0, 0)[0]
    pth = [(xe + 52, e[2] + 1.0), (xe + 24, e[2] + 0.8), (xe + 4, e[2] + 1.2), (xe - 3.0, e[2] - 3.0), (xe - 5.5, e[2] - 16), (xe - 5, e[2] - 60), (xe - 9, e[2] - 105), (xe - 8, e[2] - 140), (xe - 12, e[2] - 166), (xe - 24, e[2] - 182), (xe - 36, e[2] - 178), (xe - 39, e[2] - 165)]
    pth = np.array(catmull([(u, 0, v) for u, v in pth], 2))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pth, axis=0), axis=1))])
    print("ROLL", round(L[-1]), "mm")
    sl = (S(0, 106, 468) - S(0, -49, 532))
    sl = math.degrees(math.atan2(sl[2], -sl[1]))                                # the shelf slopes away from Dale
    V, UV = [], []
    for i, pt in enumerate(pth):
        k = min(1.0, max(0.0, (L[i] - 45) / 110))
        an = math.radians(sl * (1 - 0.75 * k))
        for v in (-19.0, 19.0):
            V.append((pt[0], ys + v * math.cos(an), pt[2] - v * math.sin(an) * 1.0))
            UV.append((v, L[i]))
    f = [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(len(pth) - 1)]
    r1 = Geo(np.array(V), f, "till_roll", 80)
    nn = r1.normals()[0]
    if nn[0, 2] < 0:
        r1.f = [q_[::-1] for q_ in r1.f]
    r2 = r1.copy()
    r2.v = r1.v - r1.vnormals() * 0.35
    r2.f = [q_[::-1] for q_ in r1.f]
    r2.m = ["paper_plain"] * len(r2.f)
    g.append(r2)
    Vm, UVm = np.array(V) * MM, np.array(UV)

    def roll(pt, c):
        i = np.argmin(((pt[:, None, :] - Vm[None]) ** 2).sum(-1), axis=1)
        return np.stack([0.5 + UVm[i, 0] / 38.0, 1 - UVm[i, 1] / 250.0], 1)
    texts.append((r1, {"till_roll": roll}))
    # the key that is never taken out, with its tag; tapes
    m = on((*S(101, 0, 303)[[0]], 300, S(0, 0, 303)[2]), front)
    rg = torus(13, 0.9, 12, 3, "steel").rot("x", 62).move(0, -9, 8)
    g.append(rg.xf(m))
    texts.append(label("till_tag", 46, 25, m @ np.asarray(T(4, -37, 6), float) @ np.asarray(R("z", -76), float) @ np.asarray(R("y", 9), float), 0.4))
    texts.append(label("tape_kick", 66, 14, on((116, 300, 88), front, rz=1.2), 0.25))
    # it was made electric once: lead out of the back
    yb = S(0, 173, 0)[1]
    c = [(118, yb + 4, 34), (118, yb - 9, 32), (112, yb - 15, 14), (96, yb - 13, 4.5), (60, yb - 16, 4), (128, yb - 22, 4), (178, yb - 17, 4), (206, yb + 14, 4), (213, yb + 70, 4), (210, 60, 4), (212, 150, 4)]
    g.append(lead(c, 3.2, "flex", 3, 5))
    g.append(lathe([(7, 0), (6.4, 3), (4, 5)], 8, "rubber", caps=(False, False), ang=60).rot("x", 90).move(118, yb, 34))
    parts = [Part(ob, dens=1.0), Part(mm(join(*g)), dens={None: 0.55, "tape_old": 0.9})]
    for a, m in texts:
        parts.append(Part(mm(a), maps=m, dens={"till_name": 1.5, "till_drums": 1.0, "till_drum0": 1.0, "till_roll": 1.9, "till_flag": 1.5, "till_flag2": 1.1, "till_service": 1.9, "till_credit": 1.5, "till_maker": 1.7}.get(next(iter(m)), 1.4)))
    extra = sum(len(f) - 2 for a, _ in texts for f in a.f) + sum(len(f) - 2 for a in g for f in a.f)
    print("TILL scan", sum(len(p.vertices) - 2 for p in ob.data.polygons), "added", extra, flush=True)
    return Prop("till", parts, "Mechanical till, front (keys, drawer) to +Y. Its back has a lit NO SALE window, notices for the customers and a price flag on a skewer; crank and the day's paper strip hang on its -X side.",
                window=game((x * MM, (y - 1) * MM, z * MM)))


# ---------------------------------------------------------------- the microphone

def mic_materials():
    common_materials()
    painted("cast", "#4a5c44", "#7a766c", 0.36, wear=1.0, r=0.0016, var=0.12, dirt=1.0, dust=0.35, rust=0.3, hammer=0.0036)
    s = Sh("goose")                                                              # chromed coil of wire: ribs across the length
    q = s.n("ShaderNodeSeparateXYZ")
    s.put(q.inputs[0], s.uv("label"))
    h = s.math("SINE", s.mul(q.outputs[1], TAU / 0.0030))
    c, ro = dirty(s, s.mix(lin("#3a3733"), lin("#b9b5aa"), s.ss(-0.7, 0.5, h)), 0.24, amount=0.7, dust=0.15)
    r_ = s.mul(s.ss(0.55, 0.75, s.noise(40, 5, 0.7, seed=5.0)), 0.6)
    s.out(s.mix(c, lin("#5a3216"), r_), s.mixf(ro, 0.8, r_), s.sub(1.0, r_), h, 0.9, depth=0.0008)
    s = Sh("slot")
    s.out(lin("#0b0a09"), 0.9)
    s = Sh("mesh")
    c, ro = dirty(s, s.shade(lin("#57534b"), s.add(0.6, s.mul(s.noise(900, 2), 0.8))), 0.5, amount=0.6, dust=0.3)
    s.out(c, ro, 0.6, s.noise(1400, 2), 0.7)
    for n, r in (("mic_plate", 0.38), ("mic_bar", 0.42), ("tape_think", 0.8), ("tape_yours", 0.8)):
        printed(n, n + ".png", r, dirt=0.2, paper="#8a7a5a", wear=0.25, dust=0.05)
    painted("pencil", "#a87a1c", "#8a6a3e", 0.4, metal_under=0.0, wear=0.8, r=0.0006, dirt=0.6)
    wood("pencil_wood", "#7a5a34", "#b08c5a", 0.7, axis=(12, 12, 1), wear=0.2)
    lit("glow_red", "#ff2a18", 4.0)


def pathmap(path):
    """uv for a tube: v = metres along it."""
    P = np.asarray(path, float) * MM
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])

    def fn(p, c):
        a, b = P[:-1], P[1:]
        d = b - a
        t = np.clip(((p[:, None] - a[None]) * d[None]).sum(-1) / (d * d).sum(-1)[None], 0, 1)
        i = np.argmin(((p[:, None] - (a[None] + t[..., None] * d[None])) ** 2).sum(-1), axis=1)
        v = L[i] + t[np.arange(len(p)), i] * (L[i + 1] - L[i])
        return np.stack([np.zeros(len(p)), v], 1)
    return fn


def mic():
    """Base at one side of whoever speaks, neck bent over to his other side, head low and pointing up at him."""
    g, texts = [], []

    def wedge(p):                                                                # high at the back, low where the hand comes
        k = np.clip((p[:, 2] - 9.0) / 35.0, 0, 1)
        f = 1.0 - 0.52 * np.clip((p[:, 1] + 82.0) / 165.0, 0, 1)
        q = p.copy()
        q[:, 2] = np.where(p[:, 2] > 9.0, 9.0 + 35.0 * k * f, p[:, 2])
        return q
    secs = [[(x, y, z) for x, y in rrect(w, d, r, 3)] for w, d, r, z in ((122, 158, 16, 3), (130, 166, 20, 5), (130, 166, 20, 14), (124, 160, 18, 38), (116, 152, 15, 43), (110, 146, 13, 44))]
    b = loft([np.array(q, float) for q in secs], mat="cast", ang=30)
    g.append(b.warp(wedge))
    top = lambda y: 9.0 + 35.0 * (1.0 - 0.52 * (y + 82.0) / 165.0)                 # noqa: E731
    tilt = -math.degrees(math.atan(35.0 * 0.52 / 165.0))
    for sx in (1, -1):
        for sy in (1, -1):
            g.append(lathe([(8, 0), (9, 3.2)], 8, "rubber", caps=(False, False)).move(sx * 48, sy * 64, 0))
    at = lambda x, y, up_=0.0: np.asarray(T(x, y, top(y) + up_), float) @ np.asarray(R("x", tilt), float)            # noqa: E731
    # bar, its pivots, the lamp, the switch that keeps it on
    bar = box(96, 26, 9, 2.4, 1, "ivory").move(0, 0, 5.5)
    g.append(bar.xf(at(0, 46)))
    texts.append(label("mic_bar", 90, 21, at(0, 46, 0) @ np.asarray(T(0, 0, 10.02), float) @ np.asarray(R("z", 180), float), 0.1))
    for sx in (1, -1):
        g.append(box(6, 30, 8, 1.2, 1, "steel_dark").move(sx * 52, 0, 3).xf(at(0, 46)))
    g.append(join(lathe([(7.2, 0), (7.0, 3), (5.4, 3.8)], 10, "chrome", caps=(False, False), ang=40), lathe([(5.4, 3.4), (4.8, 6.6), (0, 8.4)], 10, "glow_red", caps=(False, False), ang=90)).xf(at(-40, 10)))
    g.append(join(box(16, 9, 1.0, 0, 1, "steel").move(0, 0, 0.5), rod((0, 0, 0), (3, 0, 10), 1.7, 6, "chrome", 2.4)).xf(at(40, 10)))
    texts.append(label("tape_think", 60, 13, at(6, 70, 0.1) @ np.asarray(R("z", 181.5), float), 0.25))
    # back: maker's plate, and whose it is
    texts.append(label("mic_plate", 74, 20, np.asarray(T(0, -82.3, 25), float) @ np.asarray(R("x", 90 - 7.0), float), 0.8))
    texts.append(label("tape_yours", 52, 13, at(34, -66, 0.1) @ np.asarray(R("z", -4), float), 0.25))
    # neck
    z0 = top(-48)
    path = [(0, -48, z0 + 2), (1, -49, z0 + 38), (-3, -51, z0 + 74), (-20, -53, 145), (-56, -50, 166), (-100, -38, 166), (-134, -14, 156), (-149, 16, 152), (-147, 40, 160)]
    end = np.array((0.24, 0.88, 0.41)) / np.linalg.norm((0.24, 0.88, 0.41))
    path.append(tuple(np.array(path[-1]) + end * 16))
    pth = catmull(path, 4)
    neck = tube(pth, 5.4, 8, mat="goose")
    g.append(lathe([(15, 0), (15, 3), (11, 6), (8.4, 15), (6.4, 16)], 12, "chrome", caps=(False, False), ang=40).move(0, -48, z0 - 0.5))
    # head
    prof = [(6.6, -8), (7.6, -7), (7.6, 6), (11, 9), (18, 19), (21.6, 33), (22.0, 42), (24.2, 43), (24.2, 48), (21.8, 49)]
    z = 49.0
    R0 = lambda h: 21.8 * math.sqrt(max(0.0, 1 - max(0.0, (h - 52.0) / 33.0) ** 2))   # noqa: E731
    fins = []
    for i in range(7):
        fins += [(R0(z + 1.6), z + 1.6), (max(1.0, R0(z + 1.6) - 3.4), z + 1.9), (max(1.0, R0(z + 4.4) - 3.4), z + 4.1), (R0(z + 4.4), z + 4.4)]
        z += 4.6
    tip = [(R0(z + 0.6), z + 0.6), (R0(z + 0.6) * 0.6, z + 2.4), (0, z + 3.0)]
    hd = lathe(prof + fins + tip, 16, "chrome", caps=(False, False), ang=40)
    c = np.array([hd.v[list(q)].mean(0) for q in hd.f])
    rr = np.hypot(c[:, 0], c[:, 1])
    for i in range(len(hd.f)):
        if c[i, 2] > 50 and rr[i] < R0(c[i, 2]) * math.cos(math.pi / 16) - 1.2 and c[i, 2] < z:
            hd.m[i] = "slot"
        elif 7 < c[i, 2] < 42:
            hd.m[i] = "cast"
    A = np.eye(4)
    xa = np.cross((0, 0, 1), end)
    xa /= np.linalg.norm(xa)
    A[:3, 0], A[:3, 1], A[:3, 2], A[:3, 3] = xa, np.cross(end, xa), end, np.array(path[-1])
    g.append(hd.xf(A))
    # the neck has gone soft: a pencil and tape hold it up
    p0, p1 = np.array((9.4, -50, z0 + 14)), np.array((6.2, -54, z0 + 84))
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    g.append(rod(p0, p1, 3.5, 6, "pencil"))
    g.append(rod(p1, p1 + d * 11, 3.4, 6, "pencil_wood", 0.7))
    g.append(rod(p1 + d * 10, p1 + d * 14, 1.0, 5, "bakelite", 0.2))
    for t_, h in ((0.24, 13.0), (0.80, 11.0)):
        m = p0 + (p1 - p0) * t_ + (-4.4, 1.0, 0)
        o = [(0.0 + 9.4 * math.cos(a), 6.6 * math.sin(a)) for a in np.linspace(0, TAU, 10, endpoint=False)]
        wr = loft([np.array([(x * k, y * k, zz) for x, y in o]) for k, zz in ((1.0, -h / 2), (1.06, 0), (1.0, h / 2))], mat="gaffer", ang=70)
        g.append(wr.rot("y", 4).rot("z", 12).move(*m))
    # lead, curled as such leads are, off to the amplifier on his right
    c = [(-60, 6, 12), (-74, 9, 9), (-92, 12, 7)]
    n = 13 * 7
    for i in range(n + 1):
        t = i / n
        a = t * 13 * TAU
        cx, cy = -96 - 190 * t, 13 - 26 * t + 6 * math.sin(t * 5.0)
        c.append((cx, cy + 6.0 * math.cos(a), 8.0 + 6.0 * math.sin(a)))
    s1 = [(-292, -14, 6), (-330, -20, 3), (-390, -25, 2.6), (-460, -18, 2.6), (-520, -10, 2.6)]
    g.append(tube(catmull(c[:3], 2), 2.3, 4, mat="lead_grey"))
    g.append(tube(c[2:], 2.0, 3, mat="lead_grey"))
    g.append(tube(catmull([c[-1]] + s1, 3), 2.3, 4, mat="lead_grey"))
    g.append(lathe([(6, 0), (5.4, 4), (3, 7)], 8, "rubber", caps=(False, False), ang=60).rot("y", -90).move(-63, 6, 12))
    parts = [Part(mm(join(*g)), dens={None: 1.0, "cast": 1.15, "chrome": 1.2, "lead_grey": 0.45, "rubber": 0.5}), Part(mm(neck), maps={"goose": pathmap(pth)}, dens=1.5)]
    for a, m in texts:
        parts.append(Part(mm(a), maps=m, dens=1.9))
    V = np.concatenate([a.v for a in g + [neck]])
    print("MIC highest", round(V[:, 2].max(), 1), "mm; triangles", sum(len(f) - 2 for a in g + [neck] + [t_[0] for t_ in texts] for f in a.f))
    tp = np.array(path[-1]) + end * 80
    return Prop("pa_microphone", parts, "Low desk microphone, front (bar to press) to +Y, towards whoever speaks. The base stands at the speaker's side, the neck bends over to -X and the head points up at the mouth; the lead runs off to -X, to the amplifier.",
                head=game(tp * MM), highest=round(float(V[:, 2].max()) * MM, 3), grip=game((0, 46 * MM, (top(46) + 10) * MM)))


if __name__ == "__main__":
    ids, flags = argv()
    for i in ids or ["amp"]:
        reset()
        if i == "amp":
            amp_materials()
            bake("amp", [amp()], 2048, quick="--quick" in flags)
        if i == "till":
            till_materials()
            bake("till", [till()], 2048, quick="--quick" in flags)
        if i == "mic":
            mic_materials()
            bake("mic", [mic()], 1024, quick="--quick" in flags)
