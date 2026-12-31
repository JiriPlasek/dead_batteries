"""Group 1, second half: ashtrays, cigarettes, packets, lighter. Built in millimetres. An atlas of its own, because the ember glows."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roomkit import *       # noqa: E402,F401,F403
from roomkit import M4, MM, Geo, Part, Prop, Sh, after, bake, bare, cylmap, dirty, game, lin, mm, painted, plastic, printed      # noqa: E402

rng = np.random.default_rng


def smoke_materials():
    s = Sh("filter")
    sp = s.ss(0.62, 0.72, s.noise(900, 2))
    c = s.mix(lin("#b4783a"), lin("#7d4a1e"), sp)
    c = s.mix(c, lin("#4a2a12"), s.ss(0.5, 0.75, s.noise(130, 4)))
    s.out(c, 0.75)
    s = Sh("cigpaper")
    c = s.mix(lin("#cfc7b4"), lin("#7d6748"), s.ss(0.42, 0.78, s.noise(160, 5)))
    s.out(c, 0.9, 0.0, s.wave(900, axis="Z", detail=0), 0.15)
    s = Sh("burnt")
    n = s.noise(520, 5, 0.7)
    s.out(s.mix(lin("#0c0a09"), lin("#6d6862"), s.ss(0.5, 0.72, n)), 0.95, 0.0, n, 0.8)
    s = Sh("ash")
    n = s.noise(230, 6, 0.75)
    c = s.mix(lin("#2a2725"), lin("#8f8a84"), s.ss(0.30, 0.72, n))
    c = s.mix(c, lin("#d8d3cc"), s.ss(0.70, 0.82, s.noise(480, 3, seed=2.0)))
    c = s.mix(c, lin("#3a2414"), s.mul(s.ss(0.6, 0.75, s.noise(90, 3, seed=4.0)), 0.6))
    s.out(c, 0.97, 0.0, n, 0.9, depth=0.002)
    s = Sh("ember")
    n = s.noise(600, 4, 0.7)
    s.out(s.mix(lin("#120604"), lin("#5a1a08"), n), 0.9, 0.0, n, 0.6, emit=s.mix((0.02, 0.0, 0.0), (1.0, 0.16, 0.012), s.ss(0.34, 0.60, n)))
    printed("tray_band", "ashtray_band.png", 0.22, dirt=0.5, paper="#d8cfb8", wear=0.8, extend="REPEAT")
    s = Sh("tray_glaze")
    c = s.shade(lin("#20362a"), s.add(0.8, s.mul(s.noise(20, 4), 0.4)))
    so = s.ss(0.40, 0.72, s.noise(48, 5, 0.65))
    c = s.mix(c, lin("#0e0c0a"), s.mul(so, 0.55))
    e = s.mul(s.ss(0.5, 0.65, s.add(s.mul(s.edge(0.0015), 0.7), s.mul(s.noise(90, 4), 0.35))), 0.8)
    c = s.mix(c, lin("#cfc5ad"), e)
    s.out(c, s.add(0.16, s.mul(so, 0.45)))
    bare("tray_tin", "#a59f92", 0.36, rust=0.35, dirt=1.0, dust=0.0)
    s = Sh("tray_soot")
    n = s.noise(60, 5, 0.65)
    c = s.mix(lin("#8c867b"), lin("#17130f"), s.ss(0.20, 0.62, n))
    s.out(c, s.add(0.45, s.mul(n, 0.4)), s.mixf(0.9, 0.1, s.ss(0.25, 0.62, n)))
    printed("packet", "cigarettes.png", 0.42, dirt=0.3, paper="#cfc8b4", wear=0.4, r=0.0008)
    s = Sh("packet_in")
    s.out(lin("#bdb7a6"), 0.8)
    s = Sh("silver")
    n = s.math("ABSOLUTE", s.sub(s.noise(160, 5, 0.6, dist=0.8), 0.5))
    s.out(lin("#bdbab2"), 0.32, 0.9, s.ss(0.0, 0.14, n), 0.8, depth=0.001)
    s = Sh("lighter_body")
    liq = s.ss(0.0445, 0.0440, s.xyz(2))
    c = s.mix(lin("#7a1712"), lin("#4e0d0a"), liq)
    c, ro = dirty(s, c, s.add(0.16, s.mul(s.noise(60, 5), 0.18)), amount=0.6)
    s.out(c, ro)
    bare("lighter_metal", "#a9a59c", 0.25, rust=0.1, dirt=0.8)
    plastic("lighter_black", "#121110", 0.45, dirt=0.4)
    s = Sh("match")
    s.out(s.mix(lin("#c2a06a"), lin("#8a6a3c"), s.noise(1.0, 3, vec=s.pos((900, 900, 40)))), 0.85)


# ---------------------------------------------------------------- cigarettes

def butt(ln=24.0, seed=0, bend=0.05, n=9):
    """A cigarette end standing on its filter, burnt end up."""
    r = rng(seed)
    f = 15.0 + 3 * r.random()
    g = lathe([(0, 0), (3.6, 0), (3.95, 0.5), (3.95, f)], n, "filter", caps=(False, False), ang=60)
    q = lathe([(3.9, f), (3.9, ln - 3), (3.7, ln - 1.2), (2.6, ln + 0.6), (0, ln + 1.0)], n, "cigpaper", caps=(False, False), ang=60)
    q.m = ["burnt" if q.v[list(c)].mean(0)[2] > ln - 3.2 else "cigpaper" for c in q.f]
    kx, ky = (r.random(2) - 0.5) * bend

    def crumple(p):
        t = np.clip(p[:, 2] - f * 0.8, 0, None)
        s = 1 + 0.10 * np.sin(p[:, 2] * 1.3 + seed) * (p[:, 2] > f)
        return np.stack([p[:, 0] * s + kx * t ** 2, p[:, 1] * s + ky * t ** 2, p[:, 2]], 1)
    return join(g, q).warp(crumple)


def cigarette(ln=83.0, lit=None, n=12):
    """Lies along +Z, filter at 0. lit: how much of it is ash hanging on."""
    g = [lathe([(0, 0.6), (3.4, 0), (3.95, 0.4), (3.95, 24)], n, "filter", caps=(False, False), ang=60)]
    if lit is None:
        g.append(lathe([(3.9, 24), (3.9, ln - 0.3), (3.6, ln), (0, ln - 0.4)], n, "cigpaper", caps=(False, False), ang=60))
        return join(*g)
    g.append(lathe([(3.9, 24), (3.9, ln - 1.4)], n, "cigpaper", caps=(False, False), ang=60))
    g.append(lathe([(3.9, ln - 1.4), (3.85, ln)], n, "burnt", caps=(False, False), ang=60))
    g.append(lathe([(3.85, ln), (3.9, ln + 1.2), (3.75, ln + 2.4)], n, "ember", caps=(False, False), ang=60))
    r = rng(4)
    pr = [(3.75, ln + 2.4)] + [(3.45 + 0.45 * r.random(), ln + 2.4 + lit * t) for t in np.linspace(0.12, 0.9, 7)] + [(2.2, ln + 2.4 + lit), (0, ln + 2.9 + lit)]
    a = lathe(pr, n, "ash", caps=(False, False), ang=60)
    z0 = ln + 2.4
    a = a.warp(lambda p: np.stack([p[:, 0] * (1 + 0.08 * np.sin(p[:, 2] * 3)), p[:, 1] - 0.010 * np.clip(p[:, 2] - z0, 0, None) ** 2 * (1 if lit else 0), p[:, 2]], 1))
    return join(*g, a)


# ---------------------------------------------------------------- trays

def notched(g, at, z_from, depth, width):
    """Presses rests for cigarettes into a rim."""
    def fn(p):
        a = np.degrees(np.arctan2(p[:, 1], p[:, 0]))
        q = p.copy()
        for c in at:
            d = np.abs((a - c + 180) % 360 - 180)
            w = 0.5 + 0.5 * np.cos(np.clip(d / width, 0, 1) * PI)
            q[:, 2] -= w * depth * smoothstep(z_from, z_from + depth * 0.7, p[:, 2])
        return q
    return g.warp(fn)


def heap(r_, z, seed, mat="ash", n=22, m=7, tall=9.0):
    r = rng(seed)
    ph = r.random(6) * 6
    V, F = [(0, 0, z + tall)], []
    for j in range(1, m + 1):
        for i in range(n):
            a, q = TAU * i / n, j / m
            h = tall * (1 - q ** 1.7) + 1.8 * math.sin(3 * a + ph[0] + q * 4) * math.sin(q * PI) + 1.2 * math.sin(7 * a + ph[1]) * q * (1 - q) * 3
            V.append((q * r_ * math.cos(a), q * r_ * math.sin(a), z + h))
    for i in range(n):
        k_ = (i + 1) % n
        F.append([0, 1 + i, 1 + k_])
        F += [[1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + k_, 1 + j * n + k_] for j in range(m - 1)]
    return Geo(V, F, mat, 70)


def ends(kinds, spots, seed, r_, z, tall, keep=None):
    """Butts of a few kinds thrown on a heap: list of parts. keep: (x, y, r) that stays free."""
    r = rng(seed)
    at = [[] for _ in range(kinds)]
    done = []
    for i in range(spots):
        for _ in range(40):
            q, a = r_ * math.sqrt(r.random()), r.random() * TAU
            x, y = q * math.cos(a), q * math.sin(a)
            if all(math.hypot(x - u, y - v) > 8.5 for u, v in done) and (keep is None or math.hypot(x - keep[0], y - keep[1]) > keep[2]):
                break
        done.append((x, y))
        zz = z + tall * (1 - (q / (r_ * 1.25)) ** 1.7) + 3.0 + 1.6 * r.random()
        tilt = 90 + r.normal() * 17
        m = M4(x, y, zz, r.random() * 360, tilt) @ T(0, 0, -11 * MM)
        at[i % kinds].append(m)
    return [Part(mm(butt((21, 26, 23, 30, 19)[k_ % 5], 40 + k_)), at[k_], dens=0.8) for k_ in range(kinds) if at[k_]]


def props():
    P = []
    # the brewery's own ashtray, full
    n = 40
    body = [lathe([(0, 2), (58, 2), (60, 0), (64, 0), (66, 2), (68, 6)], n, "tray_glaze", caps=(False, False), ang=60),
            lathe([(68, 6), (70.5, 10), (72, 34), (71.6, 37)], n, "tray_band", caps=(False, False), ang=60),
            lathe([(71.6, 37), (69.5, 41), (66, 42.5), (62.5, 41), (60, 37), (56, 17), (52, 12), (0, 11)], n, "tray_glaze", caps=(False, False), ang=60)]
    body = [notched(join(*body), (45, 165, 285), 33.0, 8.0, 9.0)]
    dirt = heap(54.5, 17.0, 3, tall=11)
    m1 = rod((-20, 24, 31), (22, 38, 37), 1.0, 4, "match")
    P.append(Prop("ashtray_full", [Part(mm(body + [dirt, m1]), maps={"tray_band": cylmap(6 * MM, 37 * MM, 90 - 60, 360)}, dens={None: 0.75, "tray_band": 1.0, "ash": 0.8})] + ends(5, 23, 7, 45, 17, 11),
                  "Old Regret pub ashtray, full since Tuesday."))
    # tin ashtray with one burning
    n = 48
    tray = [lathe([(0, 1.2), (36, 1.2), (40, 0), (44, 1.6), (50, 9), (55, 21), (57.5, 23.6), (60.5, 24), (61.5, 22.8), (61.0, 21.9)], n, "tray_tin", caps=(False, False), ang=50),
            lathe([(61.0, 21.9), (57.8, 22.4), (54, 20), (48.6, 9.4), (43, 3.4), (0, 3.0)][::1], n, "tray_soot", caps=(False, False), ang=50)]
    tray = notched(join(*tray), (17, 137, 257), 17.0, 5.5, 8.5)
    dirt = heap(34, 3.0, 5, tall=3.5, n=18, m=5)
    a = math.radians(17)
    ln, ash_ = 58.0, 11.0
    # rests in the notch: filter outside and lower, ember over the bowl
    d = np.array([-math.cos(a), -math.sin(a), 0.17])
    d /= np.linalg.norm(d)
    seat = np.array([58.5 * math.cos(a), 58.5 * math.sin(a), 22.6])
    p0 = seat - d * 33.0
    m = np.asarray(aim(d, (0, 0, 1), p0))
    cig = cigarette(ln, ash_).xf(m)
    ember = (m @ np.array([0, 0, ln + 1.2, 1]))[:3]
    tip = (m @ np.array([0, -0.010 * ash_ ** 2, ln + 2.9 + ash_, 1]))[:3]
    P.append(Prop("ashtray_cigarette", [Part(mm([tray, dirt, cig]), dens={None: 0.8, "filter": 1.3, "cigpaper": 1.3, "ember": 1.6, "ash": 1.0})] + ends(3, 6, 9, 29, 3.0, 3.0, (tip[0] + 6, tip[1], 21)),
                  "Tin ashtray with one still burning in the rest. tip: where the smoke starts; ember: the glowing ring (it glows in the picture, a small flickering light of 1 cm is up to you).",
                  tip=game(tip * MM), ember=game(ember * MM)))
    # loose ones
    P.append(Prop("cigarette", Part(mm(cigarette().rot("y", 90).move(-41.5, 0, 3.95)), dens=1.3), "One cigarette, not lit, lying along x with its filter at -x.", grip=game((-0.030, 0, 0.004))))
    r = rng(31)
    b = [M4(x, y, 3.9, r.random() * 360, 90 + r.normal() * 2) for x, y in ((0, 0), (34, 11), (-28, 19), (12, -30), (-22, -24))]
    P.append(Prop("cigarette_ends", [Part(mm(butt(23, 51)), b[:3]), Part(mm(butt(28, 52)), b[3:])], "Five ends that missed the ashtray."))
    # packets
    S = np.diag((MM, MM, MM, 1.0))

    def sheet_(p, c, nrm):
        """Unfolded packet, 156 by 112 mm: front, side, back, side, and the top under the front."""
        x, y, z = (p / MM).T
        u, v = np.zeros(len(p)), np.zeros(len(p))
        side = np.argmax(np.abs(nrm), 1)
        for f, uu, vv in ((nrm[:, 1] > 0.5, 27.5 - x, 88 - z), (nrm[:, 1] < -0.5, 78 + x + 27.5, 88 - z), ((side == 0) & (nrm[:, 0] < 0), 55 + 11.5 - y, 88 - z),
                          ((side == 0) & (nrm[:, 0] > 0), 133 + y + 11.5, 88 - z), ((side == 2) & (nrm[:, 2] > 0), 27.5 - x, 88 + y + 11.5),
                          ((side == 2) & (nrm[:, 2] <= 0), 27.5 - x, 88 - y + 11.5)):
            u[f], v[f] = uu[f], vv[f]
        return np.stack([u / 156, 1 - v / 112], 1)

    def skin(g):
        """Print on the packet: normals are told from where a face lies on the box."""
        def fn(p, c):
            q = c / MM - np.array([0, 0, 44.0])
            e = np.abs(q) / np.array([27.5, 11.5, 44.0])
            nr = np.zeros_like(q)
            i = np.argmax(e, 1)
            nr[np.arange(len(q)), i] = np.sign(q[np.arange(len(q)), i])
            return sheet_(p, c, nr)
        return fn
    lower = box(55, 23, 66, 0.9, 1, "packet").move(z=33)
    upper = box(55.3, 23.3, 22, 0.9, 1, "packet").move(z=77)
    P.append(Prop("cigarette_packet", Part(mm([lower, upper]), maps={"packet": skin(None)}, dens=1.7), "Chaplain King Size, shut, standing up. Lay it down by turning it."))
    P.append(open_packet(skin(None), S))
    P.append(Prop("lighter", Part(mm(lighter().rot("x", 90).move(0, 40, 6.2)), dens=1.0), "Throw-away lighter lying on its back, nearly empty."))
    return P


def open_packet(skin, S):
    """Lying on its back, lid open, four left and one half out."""
    t = 0.7
    g = []
    # tray: outer skin with a lower front, inner card a little higher
    front = plate(np.array([(-27.5, 0), (27.5, 0), (27.5, 60), (-27.5, 60)], float), t, 0, mat="packet").rot("x", 90).move(0, 11.5 - t / 2, 0)
    backp = plate(np.array([(-27.5, 0), (27.5, 0), (27.5, 66), (-27.5, 66)], float), t, 0, mat="packet").rot("x", 90).move(0, -11.5 + t / 2, 0)
    g += [front, backp]
    for sx in (1, -1):
        w = plate(np.array([(-11.5, 0), (11.5, 0), (11.5, 60), (-11.5, 66)], float), t, 0, mat="packet").rot("x", 90).rot("z", 90)
        g.append(w.move(sx * (27.5 - t / 2), 0, 0))
    g.append(box(55, 23, t, 0, 1, "packet").move(z=t / 2))
    inner = plate(np.array([(-26.4, 30), (26.4, 30), (26.4, 73), (12, 73), (9, 69), (-9, 69), (-12, 73), (-26.4, 73)], float), 0.6, 0, mat="packet_in").rot("x", 90).move(0, 10.3, 0)
    g.append(inner)
    foil = plate(np.array([(-25, 30), (25, 30), (25, 75), (16, 79), (3, 76), (-9, 80), (-25, 77)], float), 0.4, 0, mat="silver").rot("x", 90).move(0, -9.6, 0)
    g.append(foil.warp(lambda p: p + np.stack([0 * p[:, 0], 0.8 * np.sin(p[:, 0] * 0.6) + 0.02 * np.clip(p[:, 2] - 60, 0, None) ** 2 * 0.3, 0 * p[:, 0]], 1)))
    lid = [plate(np.array([(-27.8, 60), (27.8, 60), (27.8, 88), (-27.8, 88)], float), t, 0, mat="packet").rot("x", 90).move(0, 11.7 - t / 2, 0),
           plate(np.array([(-27.8, 66), (27.8, 66), (27.8, 88), (-27.8, 88)], float), t, 0, mat="packet").rot("x", 90).move(0, -11.7 + t / 2, 0),
           box(55.6, 23.4, t, 0, 1, "packet").move(z=88 - t / 2)]
    for sx in (1, -1):
        w = plate(np.array([(-11.7, 66), (11.7, 60), (11.7, 88), (-11.7, 88)], float), t, 0, mat="packet").rot("x", 90).rot("z", 90)
        lid.append(w.move(sx * (27.8 - t / 2), 0, 0))
    lid = join(*lid)
    down = R("x", 90)                                                   # laid on its back: front up, top away from the reader
    down = T(0, 44, 11.7) @ down
    hinge = T(0, -11.7, 66) @ R("x", 128) @ T(0, 11.7, -66)
    cigs = []
    for i, (x, y, z) in enumerate(((-21, 4.6, 4), (-12.6, 4.6, 4), (-4.2, 4.6, 27), (12.6, 4.4, 4), (20.8, -4.0, 4))):
        cigs.append(cigarette(n=10).rot("x", 180).move(x, y, 83 + z - 4 + 1.5))
    body = join(*g)
    parts = [Part(mm(body.xf(down)), maps={"packet": after(S @ down @ np.linalg.inv(S), skin)}, dens={None: 0.7, "packet": 1.5}),
             Part(mm(lid.xf(down @ hinge)), maps={"packet": after(S @ down @ hinge @ np.linalg.inv(S), skin)}, dens=1.3), Part(mm(join(*cigs).xf(down)), dens={None: 0.35, "filter": 0.9})]
    return Prop("cigarette_packet_open", parts, "The same, open and lying on its back: five left, one half out.")


def lighter():
    """80 mm, standing, wheel up."""
    e = lambda w, d, z, n=18: np.array([(w / 2 * np.sign(math.cos(q)) * abs(math.cos(q)) ** 0.8, d / 2 * np.sign(math.sin(q)) * abs(math.sin(q)) ** 0.8, z) for q in np.linspace(0, TAU, n, endpoint=False)])       # noqa: E731
    g = [loft([e(22, 10.5, 0), e(24.6, 12, 1.2), e(24.6, 12, 58), e(24, 11.6, 59)], mat="lighter_body", ang=50),
         loft([e(23.6, 11.2, 59), e(23.6, 11.2, 63)], mat="lighter_black", ang=50),
         loft([e(23, 11.4, 63), e(22.4, 11, 78), e(21, 10, 79.5)], mat="lighter_metal", ang=50).filter(lambda c, n: not (c[0] < -1.0 and c[2] > 64)),
         cyl(4.6, 6.4, 16, 0.6, 1, "lighter_metal").rot("x", 90).move(-4.5, 0, 72), box(9, 8, 4, 1.2, 1, "lighter_black").rot("y", 18).move(-8.2, 0, 65.5),
         box(13, 9, 14, 0, 1, "lighter_black").move(4.0, 0, 70)]
    return join(*g)


if __name__ == "__main__":
    ids, flags = argv()
    reset()
    smoke_materials()
    P = [p for p in props() if not ids or p.id in ids]
    bake("smoke", P, 1024, quick="--quick" in flags)
