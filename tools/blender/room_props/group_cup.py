"""Dale's own cup: BEST DRIVER 1994. Whoever was the best this evening may hold it for as long as the picture takes.

  .cache/venv/Scripts/python.exe tools/blender/room_props/paint_cup.py
  BLENDER_TIME=900 bash tools/blender/characters/run_blender.sh tools/blender/room_props/group_cup.py [--quick]

It has pictures of its own (cup_diff/_arm/_nor.jpg), so nobody else's set has to be baked again, and it is not in props.json:
nothing in the Room stands it anywhere, it is brought out at the end (game/room/finale.gd). It is held by the stem, 98 mm up.
ROOM_OUT=<folder>: write there instead, for trying things.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import roomkit as rk                                                            # noqa: E402
from roomkit import (CM, FRONT, TAU, Geo, Part, Prop, Sh, argv, bake, catmull, dirty, lathe, lin, mm, np, printed, reset, tube)     # noqa: E402

LOBES = 18                                          # round the lower half of the bowl
SEG = LOBES * 4


def silver(name, cut=False):
    """Plate, and this one has been polished: every Sunday, in circles, but never down in the corners."""
    s = Sh(name)
    deep = s.inv(s.ao(0.022))
    t = s.sat(s.add(s.mul(s.ss(0.52, 0.86, s.noise(26, 6, 0.65)), 0.34), s.mul(s.ss(0.30, 0.85, deep), 0.95)))
    c = s.mix(lin("#d8d3c6"), s.mix(lin("#9c8152"), lin("#2e261d"), s.ss(0.5, 0.95, t)), s.ss(0.12, 0.85, t))
    ro = s.add(0.15, s.mul(t, 0.34), s.mul(s.sub(s.noise(90, 5, 0.7, seed=4.0), 0.5), 0.10))
    # Thumbs.
    f = s.mul(s.ss(0.60, 0.72, s.noise(30, 3, 0.5, seed=8.0)), 0.10)
    ro = s.add(ro, f)
    metal = 0.97
    h = s.mul(s.noise(500, 2), 0.05)
    if cut:
        a, _ = s.img("cup_bowl.png", "label", data=True)
        k = s.chan(a, 0)
        c = s.mix(c, lin("#0f0b07"), s.mul(k, 0.97))
        ro = s.mixf(ro, 0.70, k)
        metal = s.sub(0.97, s.mul(k, 0.95))
        deep, _ = s.img("cup_bowl_deep.png", "label", data=True)
        h = s.sub(h, s.mul(s.chan(deep, 0), 1.3))
    c, ro = dirty(s, c, ro, ao=0.012, amount=0.55)
    return s.out(c, ro, metal, h, 0.5, depth=0.0006)


def bakelite():
    s = Sh("bakelite_cup")
    c = s.mix(lin("#140e0a"), lin("#2b1810"), s.ss(0.35, 0.75, s.noise(18, 5, 0.6, dist=1.5)))
    ro = s.add(0.20, s.mul(s.noise(60, 5, 0.7), 0.16))
    c, ro = dirty(s, c, ro, amount=0.7, dust=0.35)
    return s.out(c, ro, 0.0, s.noise(300, 2), 0.03)


def bowl():
    outside = [(0, 52), (41, 52), (44.5, 53.5), (45, 56), (42, 59), (35, 62), (29.5, 67), (27, 74), (26.2, 82), (26.6, 92), (27.4, 101), (27.2, 111), (26, 121), (24.4, 129), (24.4, 133),
               (28.5, 136), (31, 139.5), (31, 142.5), (28.5, 146), (24.5, 148.5), (26, 151), (35, 155), (47, 161.5), (58.5, 170.5), (68, 182), (75, 196), (79.5, 210), (81.3, 217)]
    band = [(83.4, 219), (84.4, 221.5), (83.4, 224), (82.6, 226), (83.0, 250), (83.6, 275), (84.3, 300), (85.2, 324)]
    rim = [(87.4, 340), (91.0, 353), (94.2, 359.5), (95.6, 363), (95.2, 366), (92.8, 367.2), (90.2, 365.2)]
    inside = [(87.5, 356), (84.2, 342), (82.4, 324), (81.2, 296), (80.2, 262), (78.8, 226), (75.2, 205), (68, 188), (56, 174), (38, 163.5), (0, 160)]
    pr = outside + band + rim + inside
    g = lathe(pr, SEG, "silver", caps=(False, False), ang=42)
    first, last = len(outside) + 3, len(outside) + len(band) - 1
    for i, q in enumerate(g.f):
        r = [n // SEG for n in q]
        if min(r) >= first and max(r) <= last:
            g.m[i] = "silver_cut"
    # The lower half is beaten into lobes, outside only.
    g.v = g.v.copy()
    n = np.arange(len(g.v)) // SEG
    z, a = g.v[:, 2], np.arctan2(g.v[:, 1], g.v[:, 0])
    k = np.clip((z - 153) / 14, 0, 1) * np.clip((214 - z) / 26, 0, 1) * (n < len(outside))
    f = 1 + 0.085 * k * (np.abs(np.cos(a * LOBES / 2)) - 0.60)
    g.v[:, :2] *= f[:, None]
    # It has been dropped. Once, he says.
    for at, up, wide, deep in ((math.radians(212), 318, 17, 3.4), (math.radians(318), 262, 11, 1.5)):
        d = np.hypot(((a - at + math.pi) % TAU - math.pi) * 84, z - up) / wide
        w = np.exp(-d * d) * (n >= 20)
        g.v[:, :2] *= (1 - w * deep / 84)[:, None]
    return g


def handle(s):
    """Up from the lower bowl, out, over the rim's height and back in, with a curl at both ends."""
    p = [(76.5, 0, 203), (91, 0, 200), (110, 0, 212), (124, 0, 236), (130, 0, 268), (128, 0, 300), (117, 0, 325), (101, 0, 336), (88, 0, 332), (85.0, 0, 322)]
    h = catmull(p, 4)
    q = np.linspace(0, 1, len(h))
    main = tube([(s * x, y, z) for x, y, z in h], 6.0, 10, mat="silver", scale=[0.72 + 0.42 * math.sin(math.pi * t) ** 0.7 for t in q])
    curl = catmull([(127, 0, 306), (134.5, 0, 318), (134, 0, 331), (124.5, 0, 335), (119.5, 0, 328.5), (124, 0, 324)], 3)
    w = np.linspace(0, 1, len(curl))
    top = tube([(s * x, y, z) for x, y, z in curl], 4.4, 8, mat="silver", scale=[1.0 - 0.5 * t for t in w])
    curl = catmull([(108, 0, 209), (115, 0, 196), (110, 0, 185), (100.5, 0, 187), (100, 0, 194.5)], 3)
    low = tube([(s * x, y, z) for x, y, z in curl], 4.2, 8, mat="silver", scale=[1.0 - 0.5 * t for t in np.linspace(0, 1, len(curl))])
    return [main, top, low]


def plinth():
    return lathe([(0, 0), (54.5, 0), (56, 1.5), (56, 9), (54.8, 11), (52, 13), (50.4, 15), (50.4, 41), (51.4, 43), (51.4, 47), (49.5, 50), (45, 52), (0, 52)], 44, "bakelite_cup", ang=40)


def plate():
    """Brass, bent round the plinth."""
    r, half, z0, z1 = 51.4, 38 / 51.4, 15.6, 40.6
    n = 14
    a = np.linspace(math.pi / 2 + half, math.pi / 2 - half, n + 1)
    front = [[(r * math.cos(t), r * math.sin(t), z) for t in a] for z in (z0, z1)]
    back = [[((r - 1.1) * math.cos(t), (r - 1.1) * math.sin(t), z) for t in a] for z in (z0, z1)]
    v = np.array(front[0] + front[1] + back[0] + back[1])
    m = n + 1
    f = [(i + 1, i, m + i, m + i + 1) for i in range(n)]
    f += [(m + i + 1, m + i, 3 * m + i, 3 * m + i + 1) for i in range(n)] + [(i, i + 1, 2 * m + i + 1, 2 * m + i) for i in range(n)]
    f += [(0, 2 * m, 3 * m, m), (n, m + n, 3 * m + n, 2 * m + n)]
    g = Geo(v, f, "cup_plate", 30)
    fn, _ = g.normals()
    c = np.array([v[list(q)].mean(0) for q in f])
    mid = np.array([0, r - 0.55, (z0 + z1) / 2])
    # Every face away from the middle of the sheet it belongs to.
    out = []
    for i, q in enumerate(g.f):
        t = math.atan2(c[i][1], c[i][0])
        core = np.array([(r - 0.55) * math.cos(t), (r - 0.55) * math.sin(t), mid[2]])
        if abs(c[i][0]) > (r - 2) * math.sin(half) and abs(fn[i][2]) < 0.5 and i >= len(f) - 2:
            core = np.array([(r - 0.55) * math.cos(t) * 0.98, (r - 0.55) * math.sin(t), mid[2]])
        out.append(q if fn[i] @ (c[i] - core) > 0 else q[::-1])
    g.f = out
    return g


def tag():
    """On a loop of string round one handle."""
    w, h, cut = 58, 46, 11
    x0, z0 = -131, 158
    p = [(-w / 2, 0), (w / 2, 0), (w / 2, h - cut), (w / 2 - cut, h), (-w / 2 + cut, h), (-w / 2, h - cut)]
    n = len(p)
    v = [(x, 0.45, z) for x, z in p] + [(x, -0.45, z) for x, z in p]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    g = Geo(np.array(v, float), f, "cup_tag", 20)
    # Card that has been wet: it is not flat any more.
    g.m = ["cup_tag"] + ["card"] * (len(f) - 1)
    label = {"cup_tag": FRONT(w, h, 0, 0)}
    turn = rk.R("z", 9) @ rk.R("x", -5)
    M = rk.T(x0, 4, z0) @ turn
    g = g.xf(M)
    q = {a: rk.after(rk.T(x0 * 0.001, 0.004, z0 * 0.001) @ turn, b) for a, b in label.items()}
    hole = (M @ np.array([0, 0.9, h - 6.5, 1]))[:3]
    loop = catmull([tuple(hole + np.array([0, -1.6, 0])), (hole[0] - 1.5, -3.0, 215), (-131.0, -8.0, 240), (-131.5, 0.0, 247), (-129.0, 8.0, 240), (hole[0] + 1.5, 7.0, 214), tuple(hole + np.array([0, 0.4, 0]))], 4)
    string = tube([tuple(c) for c in loop], 0.85, 5, mat="string", caps=False)
    return g, string, q


def materials():
    silver("silver")
    silver("silver_cut", True)
    bakelite()
    printed("cup_plate", "cup_plate.png", 0.34, dirt=0.15, wear=0.3, metal=0.35, bump=0.03)
    printed("cup_tag", "cup_tag.png", 0.85, dirt=0.25, wear=0.35, paper="#d9c79c")
    s = Sh("card")
    c, ro = dirty(s, s.shade(lin("#b79c6c"), s.add(0.85, s.mul(s.noise(40, 4), 0.3))), 0.9, amount=0.5)
    s.out(c, ro)
    s = Sh("string")
    c, ro = dirty(s, s.shade(lin("#9a8a68"), s.add(0.6, s.mul(s.noise(400, 3), 0.8))), 0.95, amount=0.4)
    s.out(c, ro, 0.0, s.noise(900, 2), 0.3)


def main():
    _, flags = argv()
    reset()
    materials()
    label, string, m = tag()
    maps = {"silver_cut": CM(226, 326, 150), "cup_plate": CM(15.6, 40.6, math.degrees(76 / 51.4))}
    maps.update(m)
    g = mm([plinth(), bowl(), *handle(1), *handle(-1), plate(), label, string])
    rk.note = lambda lst: None
    bake("cup", [Prop("cup_1994", Part(g, maps=maps, dens={None: 1.0, "silver_cut": 1.5, "cup_plate": 2.4, "cup_tag": 2.2, "bakelite_cup": 0.7, "string": 0.5}), "")], 2048, quick="--quick" in flags)


if __name__ == "__main__":
    main()
