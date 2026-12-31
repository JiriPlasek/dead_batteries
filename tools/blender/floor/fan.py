"""A desk fan by Squall, on its back in its opened carton. The four flaps are ways up, the cage carries cars, the blades turn."""
import math

import atlas
import fk
import kit
import lines
from fk import M, UP, Vector, lerp, linspace, rad

IDS = ["fan_floor"]
SHOTS = {}
Y, RC, H = lines.FAN_Y, 9.5, 10.5


def dome(x, y):
    r = min(1.0, math.hypot(x, y) / RC)
    return 0.8 * (1 + math.cos(math.pi * r)) / 2


def BUILD(sid):
    p = fk.Piece(sid, seed=530)
    v, c = p.v, p.c
    # ---------- flaps
    ln = lines.FLAP
    L = ln.end[1]
    for n, a in enumerate((0, 90, 180, 270)):
        fr = fk.frames(ln, 1.0, 2.2, y0=-H - L + 0.02, z0=lines.CARD, rz=a)
        fk.cardboard(v, fr, 10.0, lines.CARD, 10, "fan", atlas.FAN["ab"[n % 2]], b=(0.5, 0.35, 0.65, 0.45)[n])
        for w in (-7.6 + n, -1.3, 6.9 - 0.5 * n):
            fk.staple(v, fr[2 + n % 2], w, along=n % 2 == 0)
        fk.loft(c, fr, lambda i, f: fk.band(10.0, 0.24, [-9.8, 0.0, 9.8], seg=0))
        fk.wedge(c, fr[0], 10.0, lines.CARD)
        import player
        player.fill(c, fr, 9.8, 9.0)
    fk.check_foot("fan flap", ln)
    # ---------- the platform for wheels: carton edge, cage
    n = 28
    us = linspace(-H - 0.05, H + 0.05, n + 1)
    fk.lump(c, lambda x, y: (x, y, Y + dome(x, y)), us, us)
    # ---------- carton: walls, and card round the cage
    O = kit.rect(-H, -H, H, H)
    fk.tablet(v, O, 0.0, Y - 0.2, 0.0, 0.0, 1, M("card"), step=None, faces="s", suv=lambda q, h: (q, h + 3.0))
    fk.tablet(v, O, Y - 0.2, Y, 0.0, 0.0, 1, M("bits"), top=M("card"), holes=[kit.circle(RC + 0.12, 72)], step=1.6, faces="ts", suv=lambda q, h: fk.strip("flute", q, h / 0.2, 6.4),
              topuv=lambda x, y: (y + 5.3, x + 1.7), wear=0.4)
    with v.part():
        v.lathe([(RC + 0.12, Y), (RC + 0.12, Y - 0.2)], 72, M("bits"), uvr=RC)
        for i in range(len(v.F) - 72, len(v.F)):          # cut edge of the round hole
            v.FU[i] = tuple(fk.strip("flute", u, 1.0 - q / 0.2, 6.4) for u, q in v.FU[i])
        v.lathe([(RC + 0.12, Y - 0.2), (RC + 0.12, 0.05), (0.0, 0.05)], 48, M("black"))
    # what else was in the box
    with v.at(8.55, 8.35, Y + 0.02, rz=28):
        fk.patch(v, M("bits"), atlas.BITS["sachet"], 2.24, 2.66, 0.03, 5, 5, bend=lambda x, y: 0.16 * max(0.0, 1 - (x / 1.12) ** 2) * max(0.0, 1 - (y / 1.33) ** 2) ** 0.7)
    # ---------- cage
    prof = [(1.75, Y + 0.76)] + [(r, Y + dome(r, 0) - 0.02) for r in linspace(2.6, RC - 0.1, 8)]
    m = 72
    for k in range(m):
        a = kit.TAU * k / m
        pts = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof] + [((RC + 0.02) * math.cos(a), (RC + 0.02) * math.sin(a), Y - 0.35)]
        v.tube(pts, 0.085, 4, M("steel"), caps=False)
    for r in (3.4, 5.3, 7.2, 8.7):
        v.torus(r, 0.11, (0, 0, Y + dome(r, 0) - 0.12), 56, 5, M("steel"))
    v.torus(RC, 0.2, (0, 0, Y - 0.12), 72, 7, M("steel"))
    for k in range(4):          # clips that hold both halves together, one gone
        if k == 2:
            continue
        a = rad(22 + 90 * k)
        with v.at(RC * math.cos(a), RC * math.sin(a), Y - 0.12, rz=math.degrees(a)):
            v.box(0.62, 1.05, 0.52, (0.02, 0, 0), M("black"), c=0.08)
            v.box(0.24, 0.62, 0.10, (0.16, 0, 0.28), M("black"), c=0.03)
    # badge in the middle
    v.lathe([(2.02, Y + 0.52), (2.06, Y + 0.62), (2.02, Y + 0.80), (1.90, Y + 0.87), (1.82, Y + 0.84)], 40, M("steel"), wear=0.5)
    fk.flat_disc(v, 1.83, Y + 0.835, atlas.BITS["badge"], M("bits"), 40, (1.0, 0.55))
    v.lathe([(0.0, Y + 0.50), (2.02, Y + 0.52)], 24, M("black"))
    # ---------- blades and what drives them
    g, _ = p.moving("blades", (0, 0, 1.4))
    g.lathe([(1.70, 0.62), (1.80, 0.75), (1.80, 1.75), (1.62, 1.98), (0.62, 2.05), (0.60, 2.16), (0.0, 2.18)], 32, M("mint"), wear=0.3)
    for k in range(3):
        with g.at(0, 0, 0, rz=120 * k + 15):
            g.box(0.10, 0.9, 0.05, (0.0, 1.15, 2.03), M("black"), faces="xXyYZ")
    for k in range(5):
        with g.at(0, 0, 1.4, rz=72 * k):
            def blade(u, w):
                r = lerp(1.7, 8.7, u)
                half = lerp(0.9, 2.6, math.sin(math.pi * min(1.0, u * 1.15 + 0.08)) ** 0.7) * (1.0 if u < 0.93 else 0.86)
                t = rad(lerp(34, 17, u))
                return (r, w * half * math.cos(t), -w * half * math.sin(t) + 0.10 * (1 - w * w))
            g.shell(blade, linspace(0, 1, 10), linspace(-1, 1, 6), 0.12, M("mint"))
    fk.disc(v, 2.6, 0.05, 0.7, (0, 0), 28, 0.1, M("black"))
    return p
