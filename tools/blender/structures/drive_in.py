"""The drive-in screen, 34 m wide, that lay down on its own scaffolding. Drive up toward +Y from flat ground to 52 degrees at 15 m."""
import math

import kit
import parts
import ride
from kit import Vector, clamp, cuts, lerp, linspace, rad

W, H, ANG = 17.0, 15.0, 52.0
LINE = ride.ramp(H, ANG, 7.0, 4.0)
L = LINE[-1][1]
Y0 = -L / 2


def pose(s, x, rz=0.0):
    """Preview car sitting on the screen s metres up."""
    _, y, z, a = ride.pick(LINE, s)
    return (x, y + Y0 - 0.02, z + 0.03, rz, math.degrees(a), 0)


IDS = ["drive_in"]
SHOTS = {"drive_in": dict(views=[(-152, 9, 58, (0, 0.5, 5.4), 34), (33, 6, 55, (0, 3.0, 6.2), 34)], cars=[pose(12.5, -6.5), (4.5, -20.5, 0, -6), (12.0, 17.5, 0, 75)])}


def BUILD(_):
    s = kit.Structure("drive_in", seed=151, reach=4.0, rise=0.6, rays=30)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    n = int(math.ceil(LINE[-1][0] / 0.56))
    fr = ride.straight_frames(LINE, 0, LINE[-1][0] / n + 1e-6, Y0, 0.0)
    ride.dive(fr)
    m = len(fr)
    ws = linspace(-W, W, 29)
    S = fr[-1].s
    per, ib = 4, 20                     # rows per sheet, first row of the screen itself
    gone_panel = {(12, 0), (9, 13), (13, 13), (11, 1), (7, 0)}
    bite = {}
    for sg in (-1, 1):
        for i in range(m):
            q = fr[i].s / S
            b = 3.1 * kit.smooth(0.55, 1.0, q) * (0.55 + 0.9 * kit.fbm((i * 0.32, sg * 5, 2), 1.0, 3, 5)) if sg > 0 else 3.6 * kit.smooth(0.72, 1.0, q) * (0.5 + 0.9 * kit.fbm((i * 0.4, 9, 1), 1.0, 3, 8))
            bite[sg, i] = clamp(b, 0, 4.6)
    crown = [0.0 if abs((ws[j] + ws[j + 1]) / 2) < 12.0 else max(0.0, (abs((ws[j] + ws[j + 1]) / 2) - 12.0) * 0.62 + 1.5 * rng.uniform(-0.6, 0.9)) for j in range(len(ws) - 1)]

    def skip(i, j):
        x = (ws[j] + ws[j + 1]) / 2
        if i < ib or abs(x) < 12.0:
            return False
        if (i // per, j // 2) in gone_panel:
            return True
        return abs(x) > W - bite[1 if x > 0 else -1, i] or S - fr[i].s < crown[j]
    odd = {}

    def mats(i, j):
        k = (i // per, j // 2)
        if k not in odd:
            q = rng.random()
            if i < ib:
                odd[k] = "planks_dark" if q < 0.1 else "planks_white"
            else:
                odd[k] = "metal_white_rust" if q < 0.02 else ("metal_grey" if q < 0.045 else ("plaster_beige" if q < 0.08 else ("plaster_damaged" if q < 0.13 else "plaster_white")))
        if i >= ib and odd[k] == "plaster_white" and (j in (0, len(ws) - 2) or i in (ib, ib + 1) or i >= m - 3):
            return "iron_dark"
        return odd[k]
    P = ride.deck(v, c, fr, ws, 0.06, "plaster_white", "sheet", mats, under="metal_dark_rust", side="metal_grey", panel=(per, 2), cth=0.14, skip=skip, wear=0.06)
    print("RIDE drive_in", ride.facets(P, m, len(ws)), "top", round(fr[-1].p.z, 2), "length", round(L, 2), "arc", round(S, 2))
    # joints
    for i in range(per, m - 1, per):
        f = fr[i]
        for j in range(0, len(ws) - 1):
            if skip(i, j) or skip(i - 1, j) or rng.random() < 0.06:
                continue
            with v.part(b=0.5):
                v.face([f.at(ws[j], 0.003) - f.t * 0.011, f.at(ws[j + 1], 0.003) - f.t * 0.011, f.at(ws[j + 1], 0.003) + f.t * 0.011, f.at(ws[j], 0.003) + f.t * 0.011], "iron_dark", dirt=0.5)
    for j in range(2, len(ws) - 1, 2):
        for a in range(0, m - 1):
            if skip(a, j) or skip(a, j - 1):
                continue
            f, g = fr[a], fr[a + 1]
            with v.part(b=0.5):
                v.face([f.at(ws[j] - 0.011, 0.003), f.at(ws[j] + 0.011, 0.003), g.at(ws[j] + 0.011, 0.003), g.at(ws[j] - 0.011, 0.003)], "iron_dark", dirt=0.5)
    # last picture, and the tracks of those who left early
    a = min(range(m), key=lambda i: abs(fr[i].s - 0.485 * S))
    b = min(range(m), key=lambda i: abs(fr[i].s - fr[a].s - 13.4))
    ride.picture(v, fr, "the_end", -13.4, 13.4, fr[a].s, fr[b].s, 0.005, 10)
    ride.picture(v, fr, "skid", -2.1, -0.2, fr[int(m * 0.2)].s, fr[int(m * 0.52)].s, 0.007, 1)
    ride.picture(v, fr, "skid", 5.2, 7.1, fr[int(m * 0.84)].s, fr[-1].s, 0.008, 1)
    for k in range(26):                      # rain and dust
        x, i = rng.uniform(-W, W), rng.randrange(int(m * 0.35), m - 1)
        p = fr[i].at(x)
        v.stain(p, (rng.uniform(0.5, 1.8), rng.uniform(1.0, 2.6), rng.uniform(1.0, 3.0)), rng.uniform(0.08, 0.28))
    v.stain((0, Y0, 0), (W, 2.4, 0.5), 0.35)
    # sheets that let go
    for sg in (-1, 1):
        for i in range(ib + 4, m - 2, 3):
            js = [j for j in range(len(ws) - 1) if not skip(i, j) and not skip(i + 1, j)]
            j = js[-1] if sg > 0 else js[0]
            if abs(ws[j + (sg > 0)]) > W - 0.1 or rng.random() < 0.35:
                continue
            f = fr[i]
            o = f.at(ws[j + (sg > 0)], 0.0)
            M = kit.Matrix.Translation(o) @ kit.Matrix((f.b * sg, f.t, f.n * sg)).transposed().to_4x4()
            curl = rng.uniform(0.18, 0.5) * rng.choice((1, -1.4))
            wd = rng.uniform(0.7, 1.6)
            with v.at(m=M):
                v.sheet(wd, 1.1, "plaster_white" if rng.random() < 0.6 else "metal_grey", 0.012, 4, 2, bend=lambda x, y: (x * (1 - 0.1 * x), y + 0.12 * x * math.sin(i), sg * curl * x * x), back="metal_dark_rust", cut=lambda x, y: x > wd * 0.7 and y > 0.55 and i % 2)
    for x in (-9.6, 8.1, 12.4, -13.7):          # and those hanging behind the edge
        f = fr[-1]
        if skip(m - 2, min(range(len(ws) - 1), key=lambda j: abs((ws[j] + ws[j + 1]) / 2 - x))):
            continue
        with v.at(m=kit.Matrix.Translation(f.at(x, -0.07)) @ kit.Matrix((f.b, f.t, f.n)).transposed().to_4x4()):
            v.sheet(1.1, 1.5, "metal_grey", 0.012, 2, 4, bend=lambda u, w: (u, w * 0.75, -0.55 * w * w), back="metal_dark_rust")

    # ---------- steel
    X = linspace(-15.0, 15.0, 7)
    nodes = [i for i in range(per, m, per) if fr[i].p.z > 0.75]
    nodes[-1] = m - 1 if m - 1 - nodes[-1] < 3 else nodes[-1]
    if nodes[-1] != m - 1:
        nodes.append(m - 1)
    dep = lambda i: 1.75 * kit.smooth(9.0, 17.0, fr[i].s)

    def solid(x, i):
        j = min(range(len(ws) - 1), key=lambda k: abs((ws[k] + ws[k + 1]) / 2 - x))
        return not skip(max(0, min(m - 2, i)), j)
    for i in range(per, m, per):                 # purlins under the joints
        f = fr[i]
        if f.p.z < 0.35:
            continue
        for a_, b_ in ((-W, -7.6), (-7.55, 7.5), (7.55, W)):
            v.channel(f.at(a_ + 0.03, -0.15), f.at(b_ - 0.03, -0.15), 0.06, 0.16, 0.012, "metal_rust", up=f.n, step=3.8)
    f = fr[m - 1]
    for a_, b_ in ((-12.0, -4.0), (-3.95, 4.6), (4.65, 12.1)):         # beam behind the lip
        v.channel(f.at(a_, -0.16) - f.t * 0.12, f.at(b_, -0.16) - f.t * 0.12, 0.06, 0.18, 0.012, "metal_rust", up=f.n, step=3.8)
    legs = {}
    for k, x in enumerate(X):
        end = len(nodes) - (1 if k in (0, 6) else 0) - (1 if k == 6 else 0)
        nd = nodes[:end]
        top = [fr[i].at(x, -0.36) for i in nd]
        for p, q in zip(top, top[1:]):
            v.bar(p, q, 0.15, 0.24, "metal_rust", up=(0, -0.5, 0.86), ext=0.01, caps=False)
        low = [(fr[i].at(x, -0.36 - dep(i)), i) for i in nd if dep(i) > 0.12]
        for (p, _i), (q, _j) in zip(low, low[1:]):
            v.bar(p, q, 0.13, 0.13, "metal_rust", up=(0, -0.5, 0.86))
        for r, ((p, i), t) in enumerate(zip(low, top[len(top) - len(low):])):
            if dep(i) > 0.4:
                v.bar(t, p, 0.09, 0.09, "metal_dark_rust", caps=False)
            if r + 1 < len(low) and (k, r) not in ((2, 5), (5, 7)):
                v.bar(p, top[len(top) - len(low) + r + 1], 0.07, 0.07, "metal_dark_rust", caps=False)
        for a_ in range(0, len(low) - 1, 3):
            b_ = min(a_ + 3, len(low) - 1)
            c.bar(low[a_][0], low[b_][0], 0.16, 0.16)
        # legs down to the ground
        for r, yy in enumerate((3.0, 8.2, 13.0)):
            p, i = min(low, key=lambda t: abs(t[0].y - yy))
            lean = rng.uniform(-0.35, 0.35)
            foot = Vector((x + rng.uniform(-0.25, 0.25), p.y + lean, 0.0))
            legs[k, r] = (foot, p)
            if (k, r) in ((4, 2),):              # snapped: stump below, the rest hangs
                a_ = foot.lerp(p, 0.24)
                v.ibeam(foot, a_, 0.24, 0.26, 0.016, 0.022, "metal_rust", up=(1, 0, 0))
                v.ibeam(p, p + Vector((0.7, 0.5, -(p.z * 0.62))), 0.24, 0.26, 0.016, 0.022, "metal_rust", up=(1, 0, 0), step=3)
                c.bar(foot - Vector((0, 0, 0.3)), a_, 0.26, 0.28, up=(1, 0, 0))
            else:
                v.ibeam(foot, p, 0.24, 0.26, 0.016, 0.022, "metal_rust", up=(1, 0, 0), step=4)
                c.bar(foot - Vector((0, 0, 0.3)), p, 0.26, 0.28, up=(1, 0, 0))
            v.box(0.42, 0.42, 0.03, (foot.x, foot.y, 0.18), "metal_dark_rust", c=0.008)
            parts.footing(vc, foot.x, foot.y, 0.9, 0.9, 0.17)
        for r in (0, 1):                           # braces along the truss
            (a0, a1), (b0, b1) = legs[k, r], legs[k, r + 1]
            v.bar(a0.lerp(a1, 0.05), b0.lerp(b1, 0.52), 0.08, 0.08, "metal_dark_rust", caps=False)
            if (k, r) != (3, 1):
                v.bar(a1.lerp(a0, 0.04), b0.lerp(b1, 0.06), 0.08, 0.08, "metal_dark_rust", caps=False)
    for r in (0, 1, 2):                             # and across, from truss to truss
        for k in range(6):
            (a0, a1), (b0, b1) = legs[k, r], legs[k + 1, r]
            for t in ((0.5, 0.97) if r else (0.97,)):
                if (k, r, t) not in ((3, 2, 0.5), (4, 2, 0.5)):
                    v.channel(a0.lerp(a1, t), b0.lerp(b1, t), 0.06, 0.16, 0.012, "metal_rust")
            if r and k in (0, 2, 5):
                v.rod(a0.lerp(a1, 0.03), b0.lerp(b1, 0.5), 0.03, 5, "metal_dark_rust", caps=False)
                v.rod(b0.lerp(b1, 0.03), a0.lerp(a1, 0.5), 0.03, 5, "metal_dark_rust", caps=False)
            if r == 2 and k in (0, 1, 5):
                v.rod(a0.lerp(a1, 0.5), b0.lerp(b1, 0.97), 0.03, 5, "metal_dark_rust", caps=False)
                v.rod(b0.lerp(b1, 0.5), a0.lerp(a1, 0.97), 0.03, 5, "metal_dark_rust", caps=False)

    # ---------- the low sides are boarded up
    def zd(y):
        for f, g in zip(fr, fr[1:]):
            if f.p.y <= y <= g.p.y:
                return lerp(f.p.z, g.p.z, (y - f.p.y) / (g.p.y - f.p.y))
        return 0.0
    ya, yb = next(f.p.y for f in fr if f.p.z > 0.12), next(f.p.y for f in fr if f.p.z > 2.6)
    for sg in (-1, 1):
        y = ya
        while y < yb:
            top = zd(y) - 0.07
            if rng.random() > 0.07:
                v.board((sg * (W - 0.03), y + 0.14, -0.06), (sg * (W - 0.03) + rng.uniform(-0.03, 0.03), y + 0.14 + rng.uniform(-0.02, 0.02), top), 0.27, 0.028, "planks_white" if rng.random() < 0.7 else "planks_dark", up=(sg, 0, 0))
            y += 0.285
        yy = linspace(ya, yb, 9)
        with c.part():
            q0, q1 = sg * W, sg * (W - 0.06)
            lo, hi = (lambda t: (t, -0.2)), (lambda t: (t, zd(t) - 0.12))
            for y1, y2 in zip(yy, yy[1:]):
                for f in (lo, hi):
                    c.face([(q0, *f(y1)), (q0, *f(y2)), (q1, *f(y2)), (q1, *f(y1))])
                for q in (q0, q1):
                    c.face([(q, *lo(y1)), (q, *lo(y2)), (q, *hi(y2)), (q, *hi(y1))])
            for t in (yy[0], yy[-1]):
                c.face([(q0, *lo(t)), (q0, *hi(t)), (q1, *hi(t)), (q1, *lo(t))])
        # what is left of the old feet
        for y in (Y0 + 3.2, Y0 + 6.4):
            x = sg * (W + 1.0)
            vc.box(1.3, 1.7, 0.95, (x, y, -0.4), "concrete_dirty", base=True, c=0.05, step=0.7)
            for dx in (-0.32, 0.32):
                for dy in (-0.5, 0.5):
                    h = rng.uniform(0.35, 1.5)
                    v.tube([(x + dx, y + dy, 0.5), (x + dx, y + dy, 0.5 + h * 0.5), (x + dx * 1.1, y + dy + 0.35 * h, 0.5 + h * 0.9)], 0.05, 5, "metal_rust")
    # ---------- on the ground
    parts.rubble(v, [(-16, 9, 16, 16.5)], (0.05, 0.16), 14, ("concrete_dirty",), 5)
    for k in range(7):
        x, y = rng.uniform(-15, 15), rng.uniform(14.0, 17.4)
        with v.at(x, y, -0.015, rz=rng.uniform(0, 360)):
            v.sheet(1.2, rng.uniform(1.1, 2.3), "plaster_white" if k % 3 else "metal_grey", 0.012, 3, 3, bend=lambda u, w: 0.1 * math.sin(u * 2.2 + k) ** 2 + 0.05 * math.sin(w * 3 + k) ** 2, back="metal_dark_rust")
    return s
