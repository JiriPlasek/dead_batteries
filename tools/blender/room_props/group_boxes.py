"""The twelve kit boxes (sets kit_a and kit_b). group_boxes.py [a|b] [--quick]. Pictures come from paint_boxes.py."""
import re
import sys

import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from roomkit import Geo, MM, Part, Prop, R, Sh, T, bake, flatmap, lin, math, mm, np        # noqa: E402

flags = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []


def sizes():
    """w, d, h, title and note of every kit, read from the painter's table without its imaging libraries."""
    t = open(HERE + "/paint_boxes.py", encoding="utf-8").read()
    t = t[t.index("KITS = {"):]
    t = t[:t.index("\n}\n") + 2]
    g = dict(re.findall(r'^(INK|PA|GR|AM|RD) = "(#\w+)"', open(HERE + "/paint_boxes.py", encoding="utf-8").read(), re.M))
    env = {k_: g.get(k_, "#000000") for k_ in ("INK", "PA", "GR", "AM", "RD")}
    exec(t, env)                                                                # noqa: S102  our own file
    return env["KITS"]


def carton(name, picture, w, h, rough=0.36, wear=1.0, top=False):
    """Printed, laminated card. The print is gone where edges and corners have been rubbed; sizes in mm."""
    s = Sh(name)
    c, _ = s.img(picture, extend="EXTEND")
    q = s.n("ShaderNodeSeparateXYZ")
    s.put(q.inputs[0], s.uv())
    u, v = q.outputs[0], q.outputs[1]
    du = s.mul(s.math("MINIMUM", u, s.sub(1.0, u)), w)
    dv = s.mul(s.math("MINIMUM", v, s.sub(1.0, v)), h)
    e = s.math("MINIMUM", du, dv)
    cor = s.math("SQRT", s.add(s.mul(du, du), s.mul(dv, dv)))
    n, f = s.noise(150, 5, 0.7), s.noise(26, 4, 0.6, seed=2.0)
    a = s.mul(s.ss(1.9, 0.0, s.add(e, s.mul(s.sub(n, 0.42), 5.0), s.mul(s.sub(f, 0.45), 5.0))), 0.95 * wear)
    b = s.ss(9.0, 1.0, s.add(cor, s.mul(s.sub(n, 0.5), 10.0), s.mul(s.sub(f, 0.5), 12.0)))
    k_ = s.sat(s.max(a, s.mul(b, 0.9 * wear)))
    crease = s.mul(s.ss(3.2, 0.6, e), s.ss(0.35, 0.7, f), 0.30)
    c = s.shade(c, s.sub(1.0, crease))
    c = s.mix(c, s.mix(lin("#cfc3a6"), lin("#a8977a"), n), k_)
    ro = s.add(rough, s.mul(s.sub(s.noise(20, 6, 0.75, seed=3.0), 0.5), 0.34), s.mul(crease, 0.4))
    if top:                                                                    # dust, with places where fingers have been
        d = s.mul(s.ss(0.30, 0.8, s.noise(11, 5, 0.65, seed=6.0)), 0.20)
        c = s.mix(c, lin("#9b8a70"), d)
        ro = s.add(ro, s.mul(d, 0.8))
    return s.out(c, s.mixf(ro, 0.9, k_), 0.0, s.add(s.mul(s.noise(9, 4, seed=8.0), 1.2), s.mul(k_, -0.25), s.mul(s.noise(900, 2), 0.05)), 0.35, depth=0.0012)


def card(name, col="#b3a58a"):
    s = Sh(name)
    c = s.shade(lin(col), s.add(0.86, s.mul(s.noise(18, 5), 0.28)))
    c = s.mix(c, lin("#6b5a42"), s.mul(s.ss(0.5, 0.8, s.noise(9, 5, seed=4.0)), 0.35))
    return s.out(c, 0.9, 0.0, s.noise(600, 2), 0.1)


def sheet(nx, ny, fn, mat):
    """Quads over the unit square; fn(u, v) gives the point. Faces look along dP/du x dP/dv."""
    V = [fn(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    return Geo(np.array(V, float), F, mat, 40.0)


def turn(a):
    return np.asarray(R("z", a), float)


def kit_box(id_, q, sag, bow, crush, tilt=0.0, band=None):
    w, d, h = q["w"], q["d"], q["h"]
    t = "kit_" + id_
    lift = 5.0                                                                  # so much of the tray shows below the lid

    def bend(x, y, z):
        """Same for every wall, and the same again after half a turn, so that opposite walls can share their picture."""
        a, b, c = 1 - (2 * x / w) ** 2, 1 - (2 * y / d) ** 2, (z - lift) / (h - lift)
        s = math.sin(math.pi * min(1.0, max(0.0, c)))
        z -= sag * a * b * c
        z -= crush * c * sum(math.exp(-((x - q_ * w / 2) ** 2 + (y - q_ * d / 2) ** 2) / 420.0) for q_ in (1, -1))
        return x + bow * 0.7 * b * s * (2 * x / w) ** 3, y + bow * a * s * (2 * y / d) ** 3, z

    def wall(W, D, quarter):
        def at(u, v):
            x, z = (0.5 - u) * W, lift + v * (h - lift)
            if not quarter:
                return bend(x, D / 2, z)
            X, Y, Z = bend(D / 2, -x, z)
            return -Y, X, Z
        return mm(sheet(12, 3, at, t + ("_short" if quarter else "_long")))

    lid = mm(sheet(12, 8, lambda u, v: bend((0.5 - u) * w, (0.5 - v) * d, h), t + "_top"))
    m = np.eye(4)
    if tilt:                                                                    # a lid that never went down again at the front
        m = np.asarray(T(0, -d / 2 * MM, lift * MM) @ R("x", tilt) @ T(0, d / 2 * MM, -lift * MM), float)
    high = (h - lift) * MM
    P = [Part(lid, [m], {t + "_top": flatmap((w / 2 * MM, d / 2 * MM, 0), (-w * MM, 0, 0), (0, -d * MM, 0))}),
         Part(wall(w, d, False), [m, m @ turn(180)], {t + "_long": flatmap((w / 2 * MM, 0, lift * MM), (-w * MM, 0, 0), (0, 0, high))}, dens=1.12),
         Part(wall(d, w, True), [m @ turn(-90), m @ turn(90)], {t + "_short": flatmap((d / 2 * MM, 0, lift * MM), (-d * MM, 0, 0), (0, 0, high))})]
    g = [sheet(1, 1, lambda u, v: ((u - 0.5) * (w - 5), (0.5 - v) * (d - 5), 0), "kit_card")]
    for W, D, a in ((w, d, 0), (w, d, 180), (d, w, 90), (d, w, -90)):              # tray: walls up into the lid, and the lid's own edge
        g.append(sheet(1, 1, lambda u, v: ((0.5 - u) * (W - 5), D / 2 - 2.5, v * 26), "kit_card").rot("z", a))
        e = sheet(1, 1, lambda u, v: ((u - 0.5) * W, D / 2 - v * 2.6, lift + 0.02), "kit_card").rot("z", a)
        g.append(e.scale(0.001).xf(m).scale(1000.0) if tilt else e)
    P.append(Part(mm(g), dens=0.45))
    if band is not None:                                                        # rubber band all the way round
        o = [(0, -1, 0)] * 3 + [(0, -0.7, 0.7)] + [(0, 0, 1)] * 7 + [(0, 0.7, 0.7)] + [(0, 1, 0)] * 3
        path = [(band, -d / 2, z) for z in (lift + 0.1, h * 0.5, h)] + [(band, (v / 8 - 0.5) * d, h) for v in range(1, 8)] + [(band, d / 2, z) for z in (h, h * 0.5, lift + 0.1)]
        path = np.array([bend(*p) for p in path]) * 0.001 @ m[:3, :3].T * 1000 + m[:3, 3] * 1000
        path = np.concatenate([[path[0] * (1, 1, 0)], path, [path[-1] * (1, 1, 0)]])
        V = [p + (dx, 0, 0) + np.array(n) * e for p, n in zip(path, o) for dx, e in ((-3.2, 0.0), (-2.6, 1.0), (2.6, 1.0), (3.2, 0.0))]
        F = [(i * 4 + j, i * 4 + j + 1, (i + 1) * 4 + j + 1, (i + 1) * 4 + j) for i in range(len(path) - 1) for j in range(3)]
        P.append(Part(mm(Geo(np.array(V), F, "kit_band", 60.0)), dens=0.5))
    title = q["title"] + (" " + q["title2"] if q.get("title2") else "")
    return Prop(t, P, "Model kit box: %s, %s. %s" % (title.title(), q["sub"].lower(), q["note"].replace("|", " ")), title=title)


HOW = {"repo": (3.0, 1.0, 3.0), "widowmaker": (2.0, 1.4, 1.5), "fat_tony": (6.5, 2.4, 9.0), "mr_drippy": (1.5, 0.8, 1.0), "low_life": (2.4, 1.0, 2.0), "last_ride": (4.0, 1.4, 3.0),
       "telegraph_pole": (1.6, 0.8, 1.2), "big_earl": (6.0, 2.0, 4.0), "tank_wagon": (3.6, 1.4, 2.0), "petrol_station": (5.0, 1.8, 3.0), "saucer": (2.6, 1.2, 5.0), "haul_truck": (5.5, 2.2, 3.0)}
SETS = {"kit_a": ("repo", "widowmaker", "fat_tony", "mr_drippy", "low_life", "last_ride", "telegraph_pole"), "kit_b": ("big_earl", "tank_wagon", "petrol_station", "saucer", "haul_truck")}

if __name__ == "__main__":
    K = sizes()
    for set_, ids in SETS.items():
        if [f for f in flags if f in ("a", "b")] and set_[-1] not in flags:
            continue
        props = []
        card("kit_card")
        s = Sh("kit_band")
        s.out(s.shade(lin("#8a2a1c"), s.add(0.8, s.mul(s.noise(60, 4), 0.4))), 0.75)
        for i in ids:
            q = K[i]
            matt = q["brand"] in ("plinth", "middling")
            for part, W, H in (("top", q["w"], q["d"]), ("long", q["w"], q["h"]), ("short", q["d"], q["h"])):
                pic = part
                if i == "telegraph_pole" and part != "top":                     # its long side is the depth
                    pic = {"long": "short", "short": "long"}[part]
                carton("kit_%s_%s" % (i, part), "box_%s_%s.png" % (i, pic), W, H, 0.48 if matt else 0.34, top=part == "top")
            props.append(kit_box(i, q, *HOW[i], tilt=1.1 if i == "petrol_station" else 0.0, band=-78 if i == "petrol_station" else None))
        bake(set_, props, 2048, reach=0.02, quick="--quick" in flags)
