"""Outhouse: leaning plank box on skids, door ajar with the traditional moon, tin roof held down by a rock."""
import math

import kit

IDS = ["outhouse"]
SHOTS = {"outhouse": dict(views=[(-24, 7, 7.4, (-0.2, 0.3, 1.15), 40), (-128, 14, 7.6, (0, 0, 1.1), 40)], cars=[(3.0, -1.6, 0, -24)])}


def moon(cx, cy, r):
    out = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in kit.linspace(kit.rad(60), kit.rad(300), 9)]
    d = r * 0.62
    q = [(cx + r * math.cos(kit.rad(60)) , cy + r * math.sin(kit.rad(60)))]
    r2 = math.hypot(r * math.cos(kit.rad(60)) - d, r * math.sin(kit.rad(60)))
    a0 = math.atan2(-r * math.sin(kit.rad(60)), r * math.cos(kit.rad(60)) - d)
    a1 = math.atan2(r * math.sin(kit.rad(60)), r * math.cos(kit.rad(60)) - d)
    a0, a1 = a0 % kit.TAU, a1 % kit.TAU
    return out + [(cx + d + r2 * math.cos(a), cy + r2 * math.sin(a)) for a in kit.linspace(a0, a1, 7)[1:-1]]


def BUILD(_):
    s = kit.Structure("outhouse", seed=11, reach=1.6, rise=0.35)
    v, c = s.v, s.c
    W, D, H = 1.4, 1.45, 2.25
    lean = kit.mat_rot(1.5, 4.2, 0)

    def rh(y):          # roof height, falls to the back
        return H - 0.28 * (0.5 - y / D)
    v.box(0.16, D + 0.5, 0.16, (-W / 2 + 0.1, 0.05, 0.04), "planks_dark", grain=(0, 1, 0), uvrand=True)
    v.box(0.16, D + 0.55, 0.16, (W / 2 - 0.1, 0.1, 0.03), "planks_dark", grain=(0, 1, 0), uvrand=True)
    with v.at(m=kit.Matrix.Translation((0, 0, 0.1)) @ lean):
        # floor and frame
        for i in range(6):
            x = -W / 2 + 0.115 + i * 0.234
            v.board((x, -D / 2, 0.02), (x, D / 2, 0.02), 0.225, 0.04, "planks_dark", up=(0, 0, 1))
        for x in (-1, 1):
            for y in (-1, 1):
                v.board((x * (W / 2 - 0.05), y * (D / 2 - 0.05), 0), (x * (W / 2 - 0.05), y * (D / 2 - 0.05), rh(y * D / 2) - 0.03), 0.08, 0.08, "planks_raw",
                        up=(0, 1, 0))
        # walls: loose vertical boards of different height, one gone
        n = 8
        for i in range(n):
            y = -D / 2 + (i + 0.5) * D / n
            for x in (-1, 1):
                if (x, i) == (1, 5):
                    continue
                v.board((x * (W / 2 + 0.012), y, -0.04 + v.rng.uniform(-0.03, 0.06)), (x * (W / 2 + 0.012), y + v.rng.uniform(-0.01, 0.01), rh(y) - 0.02),
                        D / n - 0.012, 0.024, "planks_dark", up=(x, 0, 0), jag=(v.rng.choice((0, 0.05, 0.1)), 0))
            xb = -W / 2 + (i + 0.5) * W / n
            v.board((xb, -D / 2 - 0.012, -0.03 + v.rng.uniform(-0.02, 0.05)), (xb, -D / 2 - 0.012, rh(-D / 2) - (0.5 if i == 6 else 0.02)), W / n - 0.01, 0.024,
                    "planks_dark", up=(0, -1, 0), jag=(0, 0.16 if i == 6 else 0))
        # front: narrow boards beside the door, header above
        for x in (-1, 1):
            v.board((x * (W / 2 - 0.12), D / 2 + 0.012, -0.03), (x * (W / 2 - 0.12), D / 2 + 0.012, rh(D / 2) - 0.02), 0.23, 0.026, "planks_dark", up=(0, 1, 0))
        v.board((-W / 2 + 0.2, D / 2 + 0.02, 2.02), (W / 2 - 0.2, D / 2 + 0.02, 2.02), 0.3, 0.03, "planks_dark", up=(0, 1, 0))
        # door, open, one plate with the moon cut out and two ledges
        with v.at(-W / 2 + 0.24, D / 2 + 0.03, 0.05, rz=27, ry=-2):
            for i in range(4):
                a, b = 0.005 + i * 0.226, 0.22 + i * 0.226
                if i in (1, 2):
                    continue
                v.board(((a + b) / 2, 0, 0.0), ((a + b) / 2, 0, 1.83), b - a, 0.024, "planks_dark", up=(0, 1, 0), jag=(0.03, 0))
            with v.at(0.231, 0.012, 0, rx=90):
                v.plate(kit.rect(0, 0, 0.445, 1.83), 0.024, "planks_dark", holes=[moon(0.2, 1.46, 0.12)], grain=(0, 1, 0), uvrand=False)
            for z, zz in ((0.3, 0.3), (1.12, 1.12)):
                v.board((0.01, -0.025, z), (0.89, -0.025, zz), 0.12, 0.024, "planks_dark", up=(0, 1, 0))
            v.board((0.08, -0.025, 0.36), (0.82, -0.025, 1.06), 0.11, 0.022, "planks_dark", up=(0, 1, 0))
            v.sign("occupied", 0.49, 0.245, y=0.0195, z0=0.982, x=0.45)
            v.box(0.5, 0.008, 0.25, (0.45, 0.013, 1.105), "metal_white_rust")
            v.bar((0.8, 0.02, 0.86), (0.8, 0.02, 1.0), 0.03, 0.03, "metal_dark_rust")
        for z in (0.35, 1.6):
            v.box(0.16, 0.02, 0.05, (-W / 2 + 0.24, D / 2 + 0.035, z), "metal_dark_rust")
        # bench
        with v.at(0, -0.36, 0.5):
            v.plate(kit.rect(-W / 2 + 0.03, -0.34, W / 2 - 0.03, 0.24), 0.03, "planks_raw", holes=[kit.circle(0.14, 10, 0, -0.03)], grain=(1, 0, 0))
        v.box(W - 0.06, 0.03, 0.5, (0, -0.13, 0.25), "planks_raw", grain=(1, 0, 0))
        # roof
        for y in (-0.55, 0.0, 0.6):
            v.board((-W / 2 - 0.14, y, rh(y) + 0.0), (W / 2 + 0.14, y, rh(y) + 0.0), 0.07, 0.05, "planks_raw", up=(0, 1, 0))
        slope = math.degrees(math.atan2(0.28, D))
        for x0, w, dz, rz in ((-0.95, 0.98, 0.036, 0.8), (-0.02, 1.0, 0.05, -1.2)):
            with v.at(x0, -D / 2 - 0.26, rh(-D / 2) - 0.045 + dz, rx=slope, rz=rz):
                v.sheet(w, 2.02, "corrugated_rust", 0.01, 4, 3,
                        bend=lambda x, y, w=w: 0.012 * math.sin(x * 9) + (0.10 * max(0, y / 2.02 - 0.72) ** 1.4 * 3 * (x / w) ** 2 if w > 0.99 else 0.0))
        v.chunk(0.17, (0.25, -0.2, rh(-0.2) + 0.16), "concrete_cracked", seed=4)
        v.tube([(0.55, -D / 2 - 0.07, -0.1), (0.55, -D / 2 - 0.07, H + 0.35)], 0.05, 8, "metal_dark_rust")
    with c.at(m=kit.Matrix.Translation((0, 0, 0.1)) @ lean):
        c.box(W + 0.05, D + 0.05, H + 0.05, (0, 0, -0.12), base=True)
        with c.at(-W / 2 + 0.24, D / 2 + 0.03, 0.05, rz=27, ry=-2):
            c.box(0.9, 0.06, 1.83, (0.45, 0, 0), base=True)
    return s
