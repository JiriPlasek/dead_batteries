"""The crown: what the best driver wears. A crown cork off a bottle of Doldrum, upside down, bent on the side where the
opener was. Inside it says TRY AGAIN.

  BLENDER_TIME=300 bash tools/blender/characters/run_blender.sh tools/blender/vehicles/bottle_cap.py
Its small picture for the lists, afterwards:
  bash tools/blender/characters/run_blender.sh "$PWD/tools/blender/guns/preview.py" "$PWD/.cache/cap_look" "$PWD/game/assets/pickups/bottle_cap.glb" --alpha --size 768x512 --views list --cam list:205,24,0.9
  .cache/venv/Scripts/python.exe tools/board_pictures.py cap

One metre across, points up, its middle on the origin; the game makes it as large as it wants (game/car/bottle_cap.gd).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "guns"))
import gunkit as gk  # noqa: E402
from gunkit import Geo, PI, TAU, dice, flat, join, ringwords, words  # noqa: E402

FONTS = os.path.join(gk.k.ROOT, "game", "assets", "fonts")
ANTON, BARLOW = os.path.join(FONTS, "Anton-Regular.ttf"), os.path.join(FONTS, "BarlowCondensed-Bold.ttf")
FLUTES = 21                            # As many as the real ones have.
STEPS = 6                              # Corners for each of them.
AROUND = FLUTES * STEPS
TIN = 0.016
FLAT = [0.075, 0.145, 0.210, 0.265, 0.312, 0.355]     # Rings in the flat part, close enough to be bent.
OPENER = math.radians(38)              # From where it was pulled off the bottle.
rnd = np.random.default_rng(94)

u = np.arange(AROUND) * TAU / AROUND
# Every flute is a little different.
own = np.repeat(rnd.normal(0, 1, FLUTES), STEPS)
own = 0.5 * own + 0.25 * np.roll(own, 3) + 0.25 * np.roll(own, -3)
phase = (np.arange(AROUND) % STEPS) / STEPS
rib = np.cos(phase * TAU)              # 1 where it bulges out.
peak = 1 - np.abs(((phase + 0.5) % 1.0) * 2 - 1)      # A point, not a wave.
near = np.exp(-(((u - OPENER + PI) % TAU - PI) / 0.17) ** 2)


def ring(r, z, t):
    """t: 0 at the corner of the tin, 1 at its edge."""
    rr = r + 0.030 * t * rib + 0.006 * t * own - 0.050 * t * near
    zz = z + t * t * (0.082 * peak + 0.010 * own) - 0.062 * t * t * near
    return np.stack([rr * np.cos(u), rr * np.sin(u), np.broadcast_to(zz, u.shape)], 1)


def skin(rings, mats, ang, wear):
    """Rings of the same number of corners, from the middle outwards; the first one is closed."""
    n = AROUND
    v = np.concatenate(rings)
    f, m = [tuple(range(n))], [mats[0]]
    for j in range(len(rings) - 1):
        for i in range(n):
            k = (i + 1) % n
            f.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
            m.append(mats[j + 1])
    g = Geo(v, f, mats[0], ang, wear)
    g.m = m
    return g


def tin():
    """Outside, over the edge, and back in: one skin."""
    out = [ring(r, 0.0, 0) for r in FLAT] + [ring(0.392, 0.012, 0), ring(0.414, 0.044, 0), ring(0.428, 0.094, 0.30), ring(0.446, 0.152, 0.66), ring(0.463, 0.206, 1.0)]
    q = TIN
    back = [ring(0.463 - q * 0.45, 0.210, 1.0), ring(0.463 - q, 0.200, 1.0), ring(0.446 - q, 0.152, 0.66), ring(0.428 - q, 0.096, 0.30), ring(0.408 - q, 0.048, 0), ring(0.370, q, 0)]
    # The paint ends round the corner, where the machine that folds it has scraped it off.
    return skin(out + back, ["red"] * (len(FLAT) + 3) + ["brass"] * 8, 55, 1.0)


def liner():
    """The soft stuff that keeps the beer in, with a bead round it."""
    n = 42
    a = np.arange(n) * TAU / n
    prof = [(0.055, 0.030), (0.105, 0.030), (0.155, 0.030), (0.205, 0.030), (0.255, 0.030), (0.300, 0.030), (0.314, 0.046), (0.340, 0.048), (0.356, 0.036), (0.366, 0.018)]
    v = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], 1) for r, z in prof])
    f = [tuple(range(n))]
    for j in range(len(prof) - 1):
        f += [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for i in range(n)]
    return Geo(v, f, "paper", 50, 0.2)


def face(g, up):
    """Turns every face of a flat-ish thing the same way."""
    fn, _ = g.normals()
    g = g.copy()
    g.f = [q if fn[i][2] * up > 0 else q[::-1] for i, q in enumerate(g.f)]
    return g


def lettering():
    cut = [np.arange(-0.4, 0.4, 0.05)] * 2
    # The near half is behind the points for whoever drives after it, so the words are on the far one.
    inside = [words("TRY", "trim", ANTON, w=0.25, h=0.165, z=0.0335).move(0, 0.175, 0), words("AGAIN", "trim", ANTON, w=0.40, h=0.165, z=0.0335).move(0, -0.010, 0),
              words("TERMS APPLY", "trim", BARLOW, w=0.26, h=0.048, z=0.0335).move(0, -0.170, 0)]
    # Underneath, on the red: seen when it tumbles from one car to the next.
    outside = [ringwords("DOLDRUM", "paper", ANTON, 0.205, 0.092, 0.66, 0.0035), ringwords("WARM  FLAT  BROWN", "paper", BARLOW, 0.215, 0.052, 0.56, 0.0035).rot("z", 180)]
    star = [((0.115 if i % 2 == 0 else 0.050) * math.cos(PI / 2 + PI * i / 5), (0.115 if i % 2 == 0 else 0.050) * math.sin(PI / 2 + PI * i / 5)) for i in range(10)]
    outside.append(flat(star, "paper", 0.0035))
    return dice(join(*inside), *cut), dice(join(*outside), *cut).rot("x", 180)


def bend(v):
    """The opener has lifted this side off the bottle: with the points up that is downwards. The other side has given a bit."""
    v = v.copy()
    for a, s0, wide, most in ((OPENER, 0.10, 0.20, math.radians(27)), (OPENER + PI, 0.20, 0.16, math.radians(7))):
        d, side = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        s, t = v[:, :2] @ d, v[:, :2] @ side
        # Not a straight line, either: it goes round the thumb.
        x = s - s0 + 0.35 * t * t
        k = np.clip(x / wide, 0, 1)
        th = most * k * k * (3 - 2 * k)
        # Along the sheet, in small steps: how far out and how far down.
        g = np.linspace(0, 1, 60)
        run = np.zeros(len(v))
        down = np.zeros(len(v))
        for i in range(len(g) - 1):
            mid = (g[i] + g[i + 1]) * 0.5 * x.clip(0)
            q = np.clip(mid / wide, 0, 1)
            thq = most * q * q * (3 - 2 * q)
            h = x.clip(0) / (len(g) - 1)
            run += np.cos(thq) * h
            down += np.sin(thq) * h
        out = np.where(x > 0, s - x + run + v[:, 2] * np.sin(th), s)
        z = np.where(x > 0, v[:, 2] * np.cos(th) - down, v[:, 2])
        v[:, :2] = out[:, None] * d + t[:, None] * side
        v[:, 2] = z
    # And it has been driven over.
    v[:, 2] += 0.006 * np.sin(v[:, 0] * 9 + 1.0) * np.cos(v[:, 1] * 7)
    return v


def main():
    gk.reset()
    body = tin()
    # Seen from outside everything has to face outwards: the middle of the sheet lies between both skins.
    fn, _ = body.normals()
    n = AROUND
    flip = []
    for i, q in enumerate(body.f):
        c = body.v[list(q)].mean(0)
        j = (0 if i == 0 else (i - 1) // n + 1) - len(FLAT)
        want = np.array([0, 0, -1.0]) if j < 1 else (np.array([c[0], c[1], -0.05]) if j < 5 else (np.array([0, 0, 1.0]) if j < 7 else np.array([-c[0], -c[1], 0.06])))
        flip.append(fn[i] @ want < 0)
    body.f = [q[::-1] if b else q for q, b in zip(body.f, flip)]
    inside, outside = lettering()
    g = join(body, face(liner(), 1), face(inside, 1), face(outside, -1))
    g.v = bend(g.v)
    # The middle of the disc on the origin, one metre from point to point.
    r = np.hypot(g.v[:, 0], g.v[:, 1]).max()
    g.v = g.v / (2 * r)
    gk.write_nodes("bottle_cap", {"bottle_cap": (g, (0, 0, 0), None)}, rays=64, reach=0.35)


if __name__ == "__main__":
    main()
