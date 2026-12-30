"""A billboard that went over backwards: 13 x 12 m of poster at 22 degrees. Drive on at -Y, over the top toward +Y."""
import math

import kit
import parts
import ride
from kit import Vector, cuts, linspace, rad

IDS = ["billboard_ramp"]
SHOTS = {"billboard_ramp": dict(views=[(-160, 21, 22, (0, -0.2, 1.4), 34), (38, 9, 21, (0, 0.6, 1.7), 34)], cars=[(-2.2, 0.6, 2.12, 0, 21.8, 0), (-3.4, 7.2, 0, 60)])}
W, S = 6.5, 12.9


def BUILD(_):
    s = kit.Structure("billboard_ramp", seed=127, reach=2.6, rise=0.4)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    k = rad(22) / (4.6 - 2.3)
    line = ride.curve(lambda q: k * ride.window(q, 4.6, 2.3, 2.3) if q < 4.6 else 0.0, S)
    y0 = -line[-1][1] / 2
    fr = ride.straight_frames(line, 0, 0.45, y0, -0.035)
    ws = linspace(-W, W, 9)
    P = ride.deck(v, c, fr, ws, 0.07, "planks_dark", "boards", under="planks_dark", grid_under=4, cth=0.14, top=False, side="planks_white")
    ride.picture(v, fr, "fallen", -W, W, 0.0, fr[-1].s, 0.0, 10)
    print("RIDE billboard_ramp", ride.facets(P, len(fr), len(ws)), "top", round(fr[-1].p.z, 2), "length", round(line[-1][1], 2))
    # trim that is still nailed to three sides
    n = len(fr)
    for w in (-W - 0.06, W + 0.06):
        for a in range(4, n - 1, 5):
            b = min(a + 5, n - 1)
            if (w > 0 and a == 14) or b <= a:
                continue
            with v.part(uvrand=True):
                v.sweep([(-0.05, -0.14), (0.05, -0.14), (0.05, 0.012), (-0.05, 0.012)], [fr[i].at(w) for i in range(a, b + 1)], "planks_white", ups=[fr[i].n for i in range(a, b + 1)], wear=0.6)
    f = fr[-1]
    for a, b in ((-6.5, -2.4), (-2.35, 2.2), (4.0, 6.5)):
        v.board(f.at(a, -0.06) + f.t * 0.03, f.at(b, -0.06) + f.t * 0.03, 0.15, 0.04, "planks_white", up=f.t)
    # stringers and the old posts, flat against its back
    for i in range(5, n, 6):
        f = fr[i]
        v.channel(f.at(-W + 0.05, -0.15), f.at(W - 0.05, -0.15), 0.07, 0.15, 0.012, "metal_rust", up=f.n, step=3.2)
    lamps = []
    for j, x in enumerate((-5.3, -2.65, 0.0, 2.65, 5.3)):
        a, b = next(i for i, q in enumerate(fr) if q.p.z > 0.55), n - 2
        p, q = fr[a].at(x, -0.38), fr[b].at(x, -0.38)
        d = (q - p).normalized()
        v.ibeam(p, q + d * (0.9 if j % 2 else 0.2), 0.24, 0.3, 0.018, 0.024, "metal_rust", up=fr[b].n, step=2.5)
        if j % 2:
            nn = fr[b].n
            lamps.append(kit.Matrix.Translation(q + d * 0.72 - nn * 0.155) @ kit.Matrix(((-nn).cross(d), -nn, d)).transposed().to_4x4())
        # its own back braces are what holds it up
        for t, y in ((0.93, 0.35), (0.5, 0.15)):
            if (j, t) == (3, 0.93):
                continue
            h = p.lerp(q, t)
            foot = Vector((h.x + rng.uniform(-0.25, 0.25), h.y - y + rng.uniform(-0.2, 0.2), -0.5))
            v.ibeam(foot, h - fr[b].n * 0.15, 0.2, 0.22, 0.016, 0.02, "metal_rust", up=(1, 0, 0), step=2.4)
            c.bar(foot, h, 0.2, 0.22, up=(1, 0, 0))
            v.box(0.75, 0.75, 0.5, (foot.x, foot.y, -0.38), "concrete_dirty", base=True, c=0.03, uvrand=True)
        if j < 4:
            h0, h1 = p.lerp(q, 0.9), Vector((x + 2.65, fr[b].p.y - 0.6, -0.05))
            v.rod(h0 - fr[b].n * 0.3, h1, 0.022, 5, "metal_dark_rust")
    # lamps bent under it, loose boards
    for m in lamps:
        with v.at(m=m):
            parts.lamp_gooseneck(v, 1.1, 0.4, 0.24, lit=False)
    for i in range(9):
        x, y, a, L = rng.uniform(-7.6, 7.6), rng.uniform(5.7, 7.4), rng.uniform(0, 3.1), rng.uniform(0.8, 2.2)
        v.board((x, y, 0.03), (x + math.cos(a) * L, y + math.sin(a) * L, 0.04), 0.2, 0.03, "planks_dark" if i % 3 else "planks_white", jag=(0.1, 0.25), twist=5)
    parts.rubble(v, [(-7.2, -4, -6.8, 5), (6.8, -4, 7.3, 5)], (0.05, 0.18), 12, ("concrete_dirty",), 3)
    v.stain((0, y0, 0), (7, 0.9, 0.4), 0.35)
    return s
