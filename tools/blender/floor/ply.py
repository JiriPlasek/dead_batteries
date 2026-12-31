"""The skateboard, 51 m when it was whole: its nose has snapped off and lies about as a small kicker, the rest is the longest take-off here."""
import math

import atlas
import fk
import kit
import lines
from fk import M, UP, Vector, lerp, linspace, rad

IDS = ["board", "board_nose"]
SHOTS = {}
HALF, T = 6.5, 0.7


def concave(w, half, s):
    """Edges stand up a little, except where the broken end lies flat on the floor."""
    return 0.55 * abs(w / max(half, 0.1)) ** 2.6 * min(1.0, half / HALF) * kit.smooth(0.5, 10.0, s)


def width(d):
    """Half width at the distance d from the round end."""
    if d >= 7.0:
        return HALF
    q = max(0.0, 1 - max(0.0, d) / 7.0)
    return HALF * (1 - q ** 2.4) ** (1 / 2.4)


def under(w, s, nose, far):
    """Place on the painted underside, w across, s metres from the break. far = beyond the joint of its two pictures."""
    D = atlas.DECK
    if nose:
        x0, y0, x1, y1 = D["nose"]
        return atlas.uv(x0 + (10.142 - s) * D["px"], y0 + (HALF + w) * D["px"])
    if not far:
        x0, y0, x1, y1 = D["mid"]
        return atlas.uv(x0 + s * D["px"], y0 + (HALF - w) * D["px"])
    x0, y0, x1, y1 = D["tail"]
    return atlas.uv(x0 + (s - D["cut"]) * D["px"], y0 + (HALF - w) * D["px"])


def crack(w, s):
    """Place on the splintered end, seen from above."""
    x0, y0, x1, y1 = atlas.DECK["crack"]
    return atlas.uv(x0 + 2 + s / atlas.DECK["crack_m"] * (x1 - x0 - 4), y0 + (HALF - w) * (y1 - y0) / 13.0)


def plank(p, ln, y0, nose=False, broken=4.2):
    """Deck along a line: broken end first, round end last."""
    v, c = p.v, p.c
    S = ln.S

    def section(i, f, drop=0.0, col=False):
        d = S - f.s
        h = max(0.35, width(d))
        t = lerp(0.08, T, kit.smooth(0.0, broken, f.s))
        t = min(t, max(0.05, (f.p.z + 0.03) / max(0.5, f.n.z)))
        if col:
            q = fk.band(h, max(t, 0.12), linspace(-h + 0.05, h - 0.05, 9), r=0.05, seg=1, drop=drop, under=6, shape=lambda w: concave(w, h, f.s))
        else:
            q = fk.band(h, t, linspace(-h + 0.22, h - 0.22, 13), r=0.22, seg=2, under=6, shape=lambda w: concave(w, h, f.s))
        return q

    def at(s):
        y, z, a = ln.at(s)
        return fk.Fr((0, y + y0, z + 0.03), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a)), s)
    fr = fk.frames(ln, 0.9, 2.2, y0=y0, z0=0.03)
    base = [f for f in fr if f.s < S - 7.4]          # closer steps towards the round end
    fr = base + [at(s) for s in linspace(S - 7.0, S - 0.12, 14)]
    # the same way again with a joint where the pictures end
    m = atlas.DECK["crack_m"]
    cut = [q for q in (m, atlas.DECK["cut"]) if q < S - 7.5 or q == m]
    ends = [S - d for d in (7.0, 6.2, 5.4, 4.6, 3.8, 3.1, 2.4, 1.8, 1.3, 0.9, 0.58, 0.34, 0.17, 0.06, 0.015)]
    ss = sorted([f.s for f in base if all(abs(f.s - q) > 0.25 for q in cut)] + cut + ends)
    fv = [at(s) for s in ss]
    way = {ss[0]: 0.0}              # along the edge, round the end
    for s0, s1 in zip(ss, ss[1:]):
        way[s1] = way[s0] + math.hypot(s1 - s0, max(0.35, width(S - s1)) - max(0.35, width(S - s0)))
    parts, i0 = [], 0
    for q in cut + [S]:
        i1 = min(range(len(ss)), key=lambda k: abs(ss[k] - q)) if q < S else len(ss) - 1
        if i1 > i0:
            parts.append(fv[i0:i1 + 1])
            i0 = i1
    with v.part(b=0.5):
        for k, q in enumerate(parts):
            sec = [section(0, f) for f in q]

            def uv(i, j, f, q=q, sec=sec, k=k):
                w, h = sec[i][j % len(sec[i])]
                s = q[i].s
                if f < 6:
                    return under(w, s, nose, k >= 2)
                if f < 10 or f > 24:
                    top = concave(w, max(0.35, width(S - s)), s)
                    return fk.strip("ply", way[s] + (0 if w > 0 else 7.3), 1 + (h - top) / T, 16.0)
                if s <= m + 1e-6 and k == 0:
                    return crack(-w if nose else w, s)
                return w + 3.7, s + 2.0 * nose
            fk.loft(v, q, lambda i, f, sec=sec: sec[i], lambda j, k=k: M("deck") if j < 6 else M("bits") if j < 10 or j > 24 else M("deck") if k == 0 else M("grip"),
                    caps=(k == 0, k == len(parts) - 1), wear=lambda j: 0.5 if 6 <= j <= 9 or j >= 25 else 0.05, uv=uv, capmat=M("bits"),
                    capuv=lambda w, h: fk.strip("ply", way[ss[-1]] + 0.7 - w, 1 + (h - concave(w, 1.0, S)) / T, 16.0))
    fk.solid(c, fr, lambda i, f, d: section(i, f, d, True), n=0.25)
    fk.wedge(c, fr[0], HALF, 0.12, 1.0)
    fk.check_foot(p.name, ln)
    return at


def truck(p, f):
    """Axle, wheels and what holds them under the deck; f = frame at the bolts."""
    v, c = p.v, p.c
    top = f.at(0, -T)
    y, z = top.y, top.z
    zc = 1.66
    D = atlas.DECK
    # collision: plain
    c.box(5.2, 3.6, 0.5, (0, y, z - 0.3), M("steel"), c=0.1, step=2.0)
    a = [(-4.0, zc), (4.0, zc), (2.2, zc + 0.9), (0.9, z - 0.5), (-0.9, z - 0.5), (-2.2, zc + 0.9)]
    with c._auto():
        for sg in (-1, 1):
            c.face([(x, y + sg * 0.62, h) for x, h in a], M("steel"), out=(0, sg, 0), wear=0.3)
        for i in range(len(a)):
            q, r = a[i], a[(i + 1) % len(a)]
            c.face([(q[0], y - 0.62, q[1]), (r[0], y - 0.62, r[1]), (r[0], y + 0.62, r[1]), (q[0], y + 0.62, q[1])], M("steel"), out=(r[1] - q[1], 0, q[0] - r[0]), wear=0.4)
    # wheels
    R = 1.66
    pr = [(0.0, -1.05), (0.75, -1.05), (0.8, -0.85), (R - 0.25, -0.98), (R - 0.05, -0.75), (R, -0.45), (R, 0.45), (R - 0.05, 0.75), (R - 0.25, 0.98), (0.8, 0.85), (0.75, 1.05), (0.0, 1.05)]
    vis = [(0.0, -0.80), (0.30, -0.80), (0.32, -0.86), (0.76, -0.84), (0.80, -0.92), (R - 0.34, -1.02), (R - 0.14, -0.94), (R - 0.04, -0.76), (R, -0.50), (R, 0.0), (R, 0.50), (R - 0.04, 0.76), (R - 0.14, 0.94),
           (R - 0.34, 1.02), (0.80, 0.92), (0.76, 0.84), (0.32, 0.86), (0.30, 0.80), (0.0, 0.80)]
    wx, wy, wr = D["wheel"]
    x0, y0, x1, y1 = D["tread"]
    for sg in (-1, 1):
        with p.vc.at(sg * 5.35, y, zc):
            with c.at(0, 0, 0, ry=90):
                c.lathe(pr, 16, M("steel"), wear=0.2)
            with v.at(0, 0, 0, ry=90, rz=0), v.part(b=0.5):
                n = 36
                for j in range(len(vis) - 1):
                    face = vis[j][0] <= R - 0.33 and vis[j + 1][0] <= R - 0.33

                    def place(t, k, sg=sg, face=face):
                        r, h = vis[k]
                        if face:
                            an = kit.TAU * t * (1 if h > 0 else -1) + 0.7 * sg
                            return atlas.uv(wx + wr * r / R * math.cos(an), wy - wr * r / R * math.sin(an))
                        return atlas.uv(lerp(x0, x1, t), lerp(y0 + 2, y1 - 2, h / 2.04 + 0.5))
                    fk.spin(v, vis[j:j + 2], n, M("deck"), lambda t, k, j=j, place=place: place(t, j + k), wear=0.15)
                # nut and thread on the outside
                h0 = 0.80 if sg > 0 else -0.80
                with v.at(0, 0, h0, rx=0 if sg > 0 else 180):
                    v.lathe([(0.52, 0.0), (0.52, 0.06), (0.0, 0.06)], 18, M("steel"), wear=0.4)
                    v.lathe([(0.44, 0.06), (0.44, 0.36), (0.38, 0.42), (0.0, 0.42)], 6, M("steel"), wear=0.6, smooth=False)
                    v.lathe([(0.16, 0.42), (0.16, 0.56), (0.12, 0.60), (0.0, 0.60)], 8, M("steel"), wear=0.4)
    # cast hanger: a body that swells in the middle, in it the axle
    v.rod((-4.6, y, zc), (4.6, y, zc), 0.26, 12, M("steel"))
    xs = [-4.15, -4.0, -3.0, -2.0, -1.2, 0.0, 1.2, 2.0, 3.0, 4.0, 4.15]
    lo = [0.42, 0.48, 0.52, 0.56, 0.62, 0.66, 0.62, 0.56, 0.52, 0.48, 0.42]
    hi = [0.42, 0.50, 0.62, 0.95, 1.60, 2.05, 1.60, 0.95, 0.62, 0.50, 0.42]
    wy_ = [0.42, 0.50, 0.55, 0.62, 0.72, 0.80, 0.72, 0.62, 0.55, 0.50, 0.42]
    ring = [kit.TAU * (k + 0.5) / 12 for k in range(12)]
    fr = [fk.Fr((x, y, zc), (1, 0, 0), UP, x) for x in xs]
    fk.loft(v, fr, lambda i, f: [(math.copysign(abs(math.cos(t)) ** 0.8, math.cos(t)) * wy_[i], math.sin(t) * (hi[i] if math.sin(t) > 0 else lo[i])) for t in ring], M("steel"), wear=0.25)
    # plate under the deck, king pin with its two rubbers, pivot
    n, t = f.n, f.t
    m = kit.Matrix(((1, 0, 0, 0), (0, t.y, n.y, top.y), (0, t.z, n.z, top.z), (0, 0, 0, 1)))
    with v.at(m=m):
        fk.tablet(v, kit.rrect(-2.6, -3.0, 2.6, 2.4, 0.5, 3), -0.42, 0.0, r=0.0, rb=0.12, seg=2, mat=M("steel"), faces="bs", wear=0.6)
        v.box(1.7, 1.9, 0.5, (0, 0.7, -0.62), M("steel"), c=0.14)
        for bx in (-1.75, 1.75):
            for by in (-2.35, 1.75):
                with v.at(bx, by, -0.42, rx=180):
                    v.lathe([(0.34, 0.0), (0.34, 0.22), (0.28, 0.27), (0.0, 0.27)], 6, M("steel"), wear=0.6, smooth=False)
                    v.lathe([(0.15, 0.27), (0.15, 0.46), (0.0, 0.48)], 8, M("steel"), wear=0.3)
    a, b = Vector((0, y + 0.5, z - 0.85)), Vector((0, y - 1.35, zc + 0.35))
    d = (b - a).normalized()
    v.rod(a, b + d * 0.45, 0.24, 8, M("steel"))
    for k, r0, r1 in ((0.06, 0.66, 0.60), (0.60, 0.70, 0.64)):
        q = a.lerp(b, k)
        v.tube([q, q + d * 0.10, q + d * 0.62, q + d * 0.72], 0.6, 14, M("black"), radii=[r0 - 0.08, r0, r1, r1 - 0.08])
    q = b + d * 0.02
    v.tube([q, q + d * 0.12], 0.62, 14, M("steel"))
    v.tube([q + d * 0.12, q + d * 0.42], 0.42, 6, M("steel"), smooth=False, wear=0.6)


def bolts(p, at, s):
    """Eight heads on the grip tape."""
    for bx in (-1.75, 1.75):
        for by in (-2.35, 1.75):
            f = at(s + by)
            q = f.at(bx, concave(bx, HALF, f.s))
            fk.screw(p.v, q, 0.30, 0.035, M("steel"), 20 * bx + 31 * by, True, f.n, M("black"), 12)


def BUILD(sid):
    p = fk.Piece(sid, seed=570 + IDS.index(sid))
    if sid == "board":
        ln, s = lines.board()
        y0 = -20.0
        at = plank(p, ln, y0)
        f = at(s)
        truck(p, f)
        bolts(p, at, s)
        print("BOARD axle at y %.2f, deck there %.2f high" % (f.p.y, f.p.z))
    else:
        plank(p, lines.NOSE, -4.9, True, broken=2.6)
    return p
