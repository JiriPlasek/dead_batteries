"""THE LOOP OF REGRET. Drive in along +Y at x = -4.5, once round, out along +Y at x = +4.5.

The track moves 9 m sideways while it turns. It is banked by just the angle at which its centre line is the straightest line on the
surface, so a car that comes in straight is led round without steering and leaves straight.
"""
import math

import kit
import parts
import ride
from kit import Vector, lerp, linspace, rad
from ride import Fr

IDS = ["loop"]
SHOTS = {"loop": dict(views=[(-128, 7, 62, (0, 0, 12.4), 36), (14, 26, 58, (0.5, 0.0, 11.6), 38)],
                      cars=[(-4.5, -19, 0.03, 0)])}
OFF, HALF = 4.5, 4.0            # sideways shift of the two lanes, half width of the track
R, LIN = 9.42, 9.0              # radius of the round part, metres over which the curve builds up
RUN = 13.0                      # straight boards before and after


def centre():
    """Centre line and frames, not quite half a metre apart."""
    S = 2 * math.pi * R + LIN
    kap = lambda s: ride.window(s, S, LIN, LIN) / R
    ln = ride.curve(kap, S, 0.01)
    # sideways: x' = A (1 - cos angle), which makes the needed bank A sin(angle)
    n = len(ln)
    h = S / (n - 1)
    I = [0.0]
    for i in range(1, n):
        I.append(I[-1] + h * (2 - math.cos(ln[i][3]) - math.cos(ln[i - 1][3])) / 2)
    A = 2 * OFF / I[-1]
    ymid = (ln[0][1] + ln[-1][1]) / 2
    out = []
    k = int(round(S / 0.455))
    for i in range(k + 1):
        j = int(round((n - 1) * i / k))
        s, y, z, a = ln[j]
        x = -OFF + A * I[j]
        out.append(Fr((x, y - ymid, z), (A * (1 - math.cos(a)), math.cos(a), math.sin(a)), (A * math.sin(a), -math.sin(a), math.cos(a)), RUN + s))
    r = int(round(RUN / 0.455))
    a, b = out[0], out[-1]
    pre = [Fr(a.p - a.t * RUN * (1 - i / r), a.t, a.n, RUN * i / r) for i in range(r)]
    post = [Fr(b.p + b.t * RUN * (i + 1) / r, b.t, b.n, b.s + RUN * (i + 1) / r) for i in range(r)]
    fr = pre + out + post
    for i, f in enumerate(fr):          # a finger above the sand, both ends dive under it
        e = min(i, len(fr) - 1 - i)
        f.p.z += 0.02 - 0.09 * (1 - kit.smooth(0, 3, e))
    return fr, len(pre), len(pre) + len(out) - 1


def BUILD(_):
    s = kit.Structure("loop", seed=101, reach=3.0, rise=0.5, rays=30)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    fr, i0, i1 = centre()
    ws = [-HALF, -HALF + 0.42, -1.75, 0.0, 1.75, HALF - 0.42, HALF]
    new = {rng.randrange(i0, i1) for _ in range(22)}

    def mats(i, j):
        if j in (0, 5):
            return "planks_white"
        return "planks_raw" if i in new else "planks_dark"
    P = ride.deck(v, c, fr, ws, 0.07, "planks_dark", "boards", mats, under="planks_dark", ragged=0.07, grid_under=3, cth=0.14, nose=0)
    print("RIDE loop: facet deg, piece m", ride.facets(P, len(fr), len(ws)), "top", round(max(f.p.z for f in fr), 2),
          "bank", round(max(math.degrees(math.asin(abs(f.b.z))) for f in fr), 1))
    kit.write_json("loop", {"about": "Centre line of the drivable surface, every other board strip: point, surface normal, travel direction. Godot axes.",
                            "width": 2 * HALF, "entry": kit.godot(fr[0].p), "exit": kit.godot(fr[-1].p),
                            "line": [[*kit.godot(f.p), *kit.godot(f.n), *kit.godot(f.t)] for f in fr[::2]]})

    # ---------- truss round the outside
    HI, HO, W = -0.27, -1.6, 3.55
    first = next(i for i in range(i0, i1) if fr[i].at(0, HO).z > 0.35)
    last = next(i for i in range(i1, i0, -1) if fr[i].at(0, HO).z > 0.35)
    step = 4
    idx = list(range(first, last, step)) + [last]
    lost = {(1, 7), (-1, 21), (1, 33)}
    for w in (-W, W):
        inn = [fr[i].at(w, HI) for i in idx]
        out = [fr[i].at(w, HO) for i in idx]
        v.tube(inn, 0.075, 6, "metal_red")
        v.tube(out, 0.095, 6, "metal_red")
        for k in range(len(idx)):
            if (1 if w > 0 else -1, k) not in lost:
                v.rod(inn[k], out[k], 0.045, 5, "metal_dark_rust", caps=False)
            if k + 1 < len(idx):
                v.rod(*((inn[k], out[k + 1]) if k % 2 else (out[k], inn[k + 1])), 0.04, 5, "metal_dark_rust", caps=False)
    for k, i in enumerate(idx):
        f = fr[i]
        v.channel(f.at(-HALF - 0.05, HI + 0.11), f.at(HALF + 0.05, HI + 0.11), 0.07, 0.17, 0.012, "metal_rust", up=f.n)
        if k % 2 == 0:
            v.rod(f.at(-W, HO), f.at(W, HO), 0.05, 5, "metal_dark_rust", caps=False)
            if k + 2 < len(idx):
                g = fr[idx[k + 2]]
                v.rod(f.at(-W, HO), g.at(W, HO), 0.028, 4, "metal_dark_rust", caps=False)
                if k % 4 == 0:
                    v.rod(f.at(W, HO), g.at(-W, HO), 0.028, 4, "metal_dark_rust", caps=False)
    for f0 in range(i0 + 6, first, 3):                      # sleepers under the part that lies on the ground
        for j in (f0, i1 - (f0 - i0)):
            f = fr[j]
            v.board(f.at(-HALF - 0.12, -0.16), f.at(HALF + 0.12, -0.16), 0.2, 0.18, "planks_dark", up=f.n)

    # ---------- low sides are closed with boards
    def skirt(sg):
        rg = range(i0 + 5, first + 5) if sg > 0 else range(i1 - 5, last - 5, -1)
        for i in rg:
            f, g = fr[i], fr[i + (1 if sg > 0 else -1)]
            for w in (-HALF + 0.03, HALF - 0.03):
                a, b = f.at(w, -0.07), g.at(w, -0.07)
                z = (a.z + b.z) / 2
                if z < 0.12 or rng.random() < 0.05:
                    continue
                m = (a + b) / 2
                v.board((m.x, m.y, -0.05), (m.x, m.y, z), abs(b.y - a.y) * 0.97, 0.03, "planks_white" if rng.random() < 0.25 else "planks_dark", up=(1 if w > 0 else -1, 0, 0),
                        jag=(0, 0.0))
    skirt(1)
    skirt(-1)

    # ---------- legs, the same on both sides (turned by 180 degrees)
    def near(z, half):
        q = [i for i in idx if (fr[i].p.y > 0) == half and abs(fr[i].p.z - z) < 6]
        return min(q, key=lambda i: abs(fr[i].at(0, HO).z - z))
    for half in (True, False):
        k = 1 if half else -1
        up = [near(z, half) for z in (5.0, 9.8, 14.6)]
        for w in (-W, W):
            inner = (w > 0) == half       # next to the other lane: no room to spread
            top = fr[up[2]].at(w * k, HO)
            foot = Vector((top.x + (0.0 if inner else -1.3 * k), k * 15.6, 0.0))
            foot.x = k * -0.45 if inner else foot.x
            v.ibeam(foot, top, 0.26, 0.3, 0.02, 0.026, "metal_rust", up=(1, 0, 0), step=4)
            c.bar(foot - Vector((0, 0, 0.3)), top, 0.28, 0.3, up=(1, 0, 0))
            parts.footing(vc, foot.x, foot.y, 1.0, 1.0, 0.25)
            for q in up[:2]:
                a = fr[q].at(w * k, HO)
                t = (a.z - foot.z) / (top.z - foot.z)
                b = foot.lerp(top, t)
                v.channel(a, b, 0.07, 0.18, 0.012, "metal_rust")
                v.rod(a, foot.lerp(top, max(0.02, t - 0.33)), 0.035, 5, "metal_dark_rust", caps=False)
        # cross bracing between the two legs
        A = [Vector((k * -0.45, k * 15.6, 0)), None]
        ta, tb = fr[up[2]].at(W * k * (1 if half else 1), HO), fr[up[2]].at(-W * k, HO)
        L = []
        for w in (-W, W):
            inner = (w > 0) == half
            top = fr[up[2]].at(w * k, HO)
            L.append((Vector((k * -0.45 if inner else top.x - 1.3 * k, k * 15.6, 0)), top))
        for t0, t1 in ((0.04, 0.34), (0.34, 0.66), (0.66, 0.98)):
            v.rod(L[0][0].lerp(L[0][1], t0), L[1][0].lerp(L[1][1], t1), 0.03, 5, "metal_dark_rust", caps=False)
            if not (half and t0 > 0.3 and t0 < 0.5):
                v.rod(L[1][0].lerp(L[1][1], t0), L[0][0].lerp(L[0][1], t1), 0.03, 5, "metal_dark_rust", caps=False)
            v.channel(L[0][0].lerp(L[0][1], t1), L[1][0].lerp(L[1][1], t1), 0.06, 0.16, 0.012, "metal_rust")
    itop = max(idx, key=lambda i: fr[i].p.z)
    ft = fr[itop]
    for w, x, y in ((-W, -17, 7.5), (-W, -17, -7.5), (W, 17, 7.5), (W, 17, -7.5)):          # guy wires
        a = ft.at(w, HO)
        v.cable(a, (x, y, 0.35), 0.7, 0.02, 8, 4, "iron_dark")
        parts.footing(vc, x, y, 0.8, 0.8, 0.2)
        v.torus(0.09, 0.02, (x, y, 0.26), 8, 4, "metal_dark_rust", axis=(0, 1, 0))

    # ---------- bulbs along both edges
    n = 0
    for i in range(first - 8, last + 8, 2):
        f = fr[i]
        for w in (-1, 1):
            q = rng.random()
            n += 1
            p = f.at(w * (HALF + 0.09), -0.035)
            if q > 0.9:
                continue
            with v.at(m=kit.Matrix.Translation(p) @ kit.frame(f.b * w, f.n)):
                v.lathe([(0.045, -0.06), (0.075, 0.03), (0.06, 0.11), (0.003, 0.14)], 5, "lamp_warm" if q < 0.72 else "plastic_white")

    # ---------- the crown
    zt = ft.at(0, HO).z
    W2, H2, z0 = 8.6, 4.3, zt + 0.55
    for y in (-0.31, 0.31):                          # two channels from truss to truss, with the posts between them
        v.channel((-W, y, zt), (W, y, zt), 0.08, 0.22, 0.014, "metal_rust", flip=y > 0)
    for x in (-3.1, 3.1):
        for y in (-0.19, 0.19):                      # between the two boards
            v.bar((x, y, zt - 0.16), (x, y, z0 + H2 + 0.25), 0.14, 0.14, "metal_rust", step=2.2)
    for sg in (1, -1):
        with v.facing((0, sg * 0.36, 0), (0, sg)):
            v.box(W2 + 0.16, 0.08, H2 + 0.16, (0, -0.05, z0 + H2 / 2), "metal_dark_rust", c=0.02, step=1.5)
            v.sign("loop", W2, H2, 0.0, z0, nx=6, nz=3)
            pts = [(x, -0.08, z) for x in linspace(-W2 / 2 - 0.02, W2 / 2 + 0.02, 15) for z in (z0 - 0.02, z0 + H2 + 0.02)]
            pts += [(x, -0.08, z) for x in (-W2 / 2 - 0.02, W2 / 2 + 0.02) for z in linspace(z0 + 0.45, z0 + H2 - 0.45, 6)]
            parts.bulbs(v, pts, 0.1, 6, 0.7, 5 + sg, socket=False)
    c.box(W2 + 0.2, 0.9, H2 + 0.2, (0, 0, z0 + H2 / 2))
    for x in (-3.1, 3.1):
        for k in (-1, 1):                            # stays down to the next nodes
            a = fr[itop + step * k].at(math.copysign(W, x), HO)
            v.rod((x, math.copysign(0.24, a.y), zt + 0.42), a, 0.04, 5, "metal_dark_rust", caps=False)
    # ---------- IN and OUT, one of each per side
    for k in (1, -1):
        for x, u in ((-OFF - HALF - 1.0, (0, 0.5, 1, 1)), (OFF + HALF + 1.0, (0, 0, 1, 0.5))):
            with vc.at(0, 0, 0, rz=0 if k > 0 else 180):
                with vc.at(x, -14.6, 0, rz=180 + (8 if x < 0 else -6), ry=1.5 if x < 0 else -4):
                    v.box(1.72, 0.05, 0.9, (0, 0, 2.05), "metal_dark_rust", c=0.012)
                    v.sign("loop_ways", 1.66, 0.83, 0.027, 1.635, nx=1, uv=u)
                    for px in (-0.6, 0.6):
                        vc.box(0.11, 0.11, 2.7, (px, -0.09, -0.4), "planks_dark", base=True, grain=(0, 0, 1))
    # ---------- odds and ends: boards that came off, a drum, a spare wheel
    for x, y, a, L in ((-9.6, 3.5, 20, 4.4), (-10.1, 4.6, 65, 3.0), (9.9, -4.2, 200, 4.0), (10.2, -2.4, 160, 2.4), (-9.3, 6.4, 100, 1.8)):
        v.board((x, y, 0.05), (x + L * math.cos(rad(a)), y + L * math.sin(rad(a)), 0.06), 0.24, 0.06, "planks_dark", jag=(0.0, 0.3), twist=6)
    with vc.at(-9.9, -11.5, 0):
        c.cyl(0.3, 0.88, n=10)
        v.lathe([(0.29, 0.0), (0.3, 0.02), (0.29, 0.04), (0.29, 0.28), (0.3, 0.3), (0.29, 0.32), (0.29, 0.56), (0.3, 0.58), (0.29, 0.6), (0.29, 0.84), (0.3, 0.86), (0.28, 0.88), (0.27, 0.87), (0.004, 0.87)], 14,
                "metal_red")
    parts.tyre(v, 0.38, 0.22, (-10.5, -10.9, 0.12), (0.06, 0.02, 1), 14)
    for f in fr[i0 + 4:i1 - 4:7]:           # tyre marks
        v.stain(f.at(rng.uniform(-1.5, 1.5)), (1.2, 1.2, 1.2), rng.uniform(0.15, 0.35))
    return s
