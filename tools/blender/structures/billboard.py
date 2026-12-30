"""Roadside billboard, 14 x 6 m. The poster is the material sign_ad_1; the game may swap in sign_ad_2..4."""
import kit
import parts
from kit import cuts, linspace

IDS = ["billboard"]
SHOTS = {"billboard": dict(views=[(26, 2, 23, (0, 0, 5.3), 34), (-146, 7, 22, (0, -0.6, 5.0), 34)], cars=[(3.4, -0.2, 0, 62)])}
W, H, Z0 = 14.0, 6.0, 3.5


def BUILD(_):
    s = kit.Structure("billboard", seed=121, reach=2.4, rise=0.5)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    with v.part():
        v.sign("ad_1", W, H, 0.0, Z0, nx=10, nz=5)
    c.box(W + 0.3, 0.34, H + 0.3, (0, -0.15, Z0 + H / 2))
    # boards behind, a few hang loose
    n = 48
    for i in range(n):
        x = -W / 2 + (i + 0.5) * W / n
        if i in (17, 40):
            continue
        d = rng.uniform(-0.25, -0.1) if i in (9, 10, 33) else 0.0
        v.board((x, -0.03, Z0 + d), (x + rng.uniform(-0.01, 0.01), -0.03, Z0 + H + min(0, d) * 0.8), W / n - 0.012, 0.03, "planks_dark", up=(0, -1, 0), seg=3)
    v.box(W, 0.012, H, (0, -0.012, Z0 + H / 2), "planks_dark", faces="y", step=2)
    for x, y, w, h in ((0, Z0 - 0.07, W + 0.36, 0.2), (0, Z0 + H + 0.07, W + 0.36, 0.2)):
        for a, b in zip(cuts(-w / 2, w / 2, 3.7), cuts(-w / 2, w / 2, 3.7)[1:]):
            v.box(b - a - 0.012, 0.14, h, ((a + b) / 2, 0.0, y), "planks_white", c=0.015, grain=(1, 0, 0), uvrand=True, step=1.9)
    for x in (-W / 2 - 0.08, W / 2 + 0.08):
        for a, b in ((Z0 + 0.03, Z0 + 2.9), (Z0 + 2.91, Z0 + H - 0.03)):
            v.box(0.2, 0.14, b - a, (x, 0.0, (a + b) / 2), "planks_white", c=0.015, uvrand=True, step=1.5)
    # steel
    px = [-5.7, -2.85, 0.0, 2.85, 5.7]
    for k, x in enumerate(px):
        v.ibeam((x, -0.36, -1.6), (x, -0.36, Z0 + H - 0.2), 0.24, 0.3, 0.018, 0.024, "metal_rust", up=(0, 1, 0), step=2.6)
        c.box(0.26, 0.3, Z0 + 1.6, (x, -0.36, -1.6), base=True)
        if k != 3:
            v.ibeam((x, -3.3, -1.0), (x, -0.5, Z0 + H * 0.62), 0.16, 0.2, 0.014, 0.018, "metal_rust", up=(0, 1, 0), step=3)
            c.bar((x, -3.3, -1.0), (x, -0.5, Z0 + H * 0.62), 0.18, 0.2, up=(0, 1, 0))
        else:           # gave way, lies at the foot
            v.ibeam((x - 0.9, -4.6, -0.13), (x + 0.5, -0.9, 0.13), 0.16, 0.2, 0.014, 0.018, "metal_rust", up=(0.3, 0, 1))
        v.box(0.7, 0.75, 0.9, (x, -0.36, -0.78), "concrete_dirty", base=True, c=0.03, uvrand=True)
    for z in (Z0 + 0.35, Z0 + 1.9, Z0 + 3.5, Z0 + 5.4):
        v.channel((-W / 2, -0.13, z), (W / 2, -0.13, z), 0.07, 0.15, 0.012, "metal_rust", up=(0, 0, 1), step=2.8)
    for (a, za), (b, zb) in (((-5.7, 0.4), (-2.85, 3.1)), ((-2.85, 0.4), (-5.7, 3.1)), ((2.85, 0.4), (5.7, 3.1)), ((5.7, 0.4), (4.2, 1.9))):
        v.rod((a, -0.5, za), (b, -0.5, zb), 0.022, 5, "metal_dark_rust")
    # catwalk with the lamps nobody pays for
    zc = Z0 - 0.42
    for x in px:
        v.angle((x, -0.2, zc - 0.04), (x, 1.15, zc - 0.04), 0.07, 0.01, "metal_rust")
        v.bar((x, -0.2, zc - 0.65), (x, 1.05, zc - 0.07), 0.04, 0.04, "metal_rust")
    for k, y in enumerate((0.42, 0.7, 0.98)):
        for a, b in ((-W / 2 + 0.2, -2.85), (-2.85, 2.85), (2.85, W / 2 - 0.3)):
            if (k, a) == (1, -2.85):
                continue
            v.board((a, y, zc + 0.02), (b - 0.02, y + (0.0 if (k, a) != (2, 2.85) else 0.09), zc + (0.02 if (k, a) != (2, 2.85) else -0.3)), 0.25, 0.04, "planks_dark", seg=2)
    c.box(W - 0.4, 0.85, 0.08, (0, 0.7, zc))
    for i, x in enumerate((-5.0, -1.7, 1.7, 5.0)):
        if i == 1:
            v.rod((x, 0.0, Z0 + H + 0.1), (x, 0.7, Z0 + H + 0.35), 0.02, 5, "metal_dark_rust")
            continue
        with v.at(x, 0.05, Z0 + H + 0.12, rx=-8 if i != 2 else -30):
            parts.lamp_gooseneck(v, 1.35, 0.5, 0.26, lit=i != 2)
    parts.ladder(v, (-6.6, -0.55, 0.9), (-6.6, -0.55, Z0 + H + 0.4), 0.42, (0, -1, 0), 0.36, gone=(3, 11))
    for z in (Z0 + 0.35, Z0 + 1.9, Z0 + 3.5, Z0 + 5.4):
        for x in (-6.81, -6.39):
            v.bar((x, -0.56, z), (x, -0.14, z), 0.012, 0.05, "metal_rust")
    v.cable((5.7, -0.4, Z0 + H + 0.05), (6.7, -0.45, 0.4), 0.1, 0.014, 5, 4)
    v.box(0.36, 0.2, 0.5, (5.7, -0.6, 1.5), "metal_grey", c=0.015)
    for x in px:
        v.stain((x, -0.36, 0.2), (0.4, 0.5, 0.6), 0.4)
    for k in range(6):
        v.stain((rng.uniform(-6, 6), 0, Z0 + rng.uniform(-0.2, 1)), (0.7, 0.4, 0.9), rng.uniform(0.15, 0.35))
    return s
