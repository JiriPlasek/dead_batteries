"""What the Landlord hangs from before he wakes up: a brass screw eye in his roof with a fishing line knotted to it. wire_reel.glb

One node, `reel`. Its origin is where the line leaves upwards, out of a crimped sleeve: whatever the game draws from there on may be
thicker than what the knot is tied in. The roof is ROOF below that, and the thread goes on a bit further, so that it may stand on a
slope or astride a ridge.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import NO, Rig, noise3  # noqa: E402

ROOF = 1.2
LINE = 0.043  # radius of the line in the knot
SLEEVE, LONG = 0.138, 0.270  # the sleeve above it: radius and length. It hides the end of any line up to 0.125
WIRE, EYE = 0.076, 0.205  # the brass: how thick, and the radius of the ring
TOP = -0.615  # where the middle of the ring's wire is at the top

#: places for it on his roofs: what is there, azimuth, distance from his middle, height of the roof (Godot axes, the ship at rest),
#: and the height of the boards that lie over it once landlord_ramps.glb is on him
THREE = (("flat roof, front", 82, 15.0, 5.67), ("ridge of the gable house, between two chimneys", 202, 15.1, 6.56), ("flat roof, rear right", 322, 15.0, 5.53))
FOUR = (("flat roof, front right", 70, 15.0, 5.67), ("low flat roof, left", 160, 15.0, 4.50, 4.93), ("flat roof, rear left", 250, 15.0, 5.80), ("low flat roof, right", 340, 15.0, 4.50, 4.78))


def spot(what, a, r, h, boards=None):
    x, z = round(r * math.cos(k.rad(a)), 2), round(-r * math.sin(k.rad(a)), 2)
    q = {"where": what, "roof": [x, h, z], "origin": [x, round(h + ROOF, 2), z]}
    if boards:
        q |= {"roof_with_ramps": [x, boards, z], "origin_with_ramps": [x, round(boards + ROOF, 2), z]}
    return q


def screw_eye():
    """Bent from one piece of wire: up out of the roof, once round, and nearly back to where it began."""
    c = TOP - EYE
    low = c - EYE
    ring_ = [(EYE * math.sin(a), c - EYE * math.cos(a)) for a in np.radians(np.linspace(38, 338, 10))]
    path = [(0.0, 0.0, low - 0.16), (0.004, 0.0, low - 0.055), (0.050, 0.0, low + 0.006)] + [(x, 0.0, z) for x, z in ring_]
    g = [tube(path, WIRE, 6, mat="brass", caps=False, ang=80, wear=0.9, up=(0, 1, 0), start=0.0)]
    end, d = np.array(path[-1]), unit(np.array(path[-1]) - path[-2])
    g.append(Geo([end + (np.array((0, 1.0, 0)) * math.sin(a) + np.cross((0, 1.0, 0), d) * math.cos(a)) * WIRE for a in np.linspace(0, TAU, 6, endpoint=False)], [tuple(range(6))], "brass", 30, 0.8))
    if g[-1].normals()[0][0] @ d < 0:
        g[-1].f = [q[::-1] for q in g[-1].f]
    z = low - 0.13
    prof = [(WIRE * 0.98, z), (WIRE * 0.74, z - 0.030), (WIRE * 1.24, z - 0.068), (WIRE * 0.74, z - 0.105), (0.0, z - 0.29)]
    g.append(lathe(prof[::-1], 6, "brass", caps=NO, ang=40, wear=0.9))
    return g


def knot():
    """A clinch knot: once through the eye, three times round itself, pulled tight, and the end cut off."""
    b, h, n = TOP + WIRE + 0.040, -LONG, 3
    pitch = (h + 0.010 - b) / n
    g = []
    for i in range(n):  # each turn by itself, so that it is round and what is between two of them is an edge
        f = 1.0 - 0.055 * i
        z = b + pitch * i
        g.append(lathe([(LINE * 2.25 * f, z - 0.004), (LINE * 2.95 * f, z + pitch * 0.5), (LINE * 2.25 * f, z + pitch + 0.004)], 6, "white", caps=NO, ang=180, wear=0.0, start=0.5 * i))
        g[-1] = g[-1].warp(lambda v: np.column_stack([v[:, 0], v[:, 1], v[:, 2] + 0.24 * v[:, 0]]))  # they climb
    r = WIRE + LINE * 0.90
    loop = [(0.0, r * 0.62, b + 0.05)] + [(0.0, r * math.cos(a), TOP + r * math.sin(a)) for a in np.radians((22, -26, -74, -106, -154, -202))] + [(0.0, -r * 0.62, b + 0.05)]
    g.append(tube(loop, LINE, 5, mat="white", caps=False, ang=180, wear=0.0, up=(1, 0, 0)))
    a, d = np.array((0.07, 0.04, b + 0.045)), unit(np.array((1.0, 0.45, 0.40)))
    g.append(rod(a, a + d * 0.16, LINE * 0.92, 5, "white", wear=0.0).filter(lambda c, m: m @ d > -0.5))
    return g


def sleeve():
    """Brass tube with both ends of the line in it, squeezed flat in the middle with the wrong tool."""
    s, w = SLEEVE, 0.70
    rows = [(s, -LONG, 1.0), (s * 1.07, -LONG * 0.68, w), (s * 1.07, -LONG * 0.36, w), (s, 0.0, 1.0)]
    n = 8
    v = [(r * math.cos(t), r * q * math.sin(t), z) for r, z, q in rows for t in TAU * (np.arange(n) + 0.5) / n]
    f = [(a * n + j, a * n + (j + 1) % n, (a + 1) * n + (j + 1) % n, (a + 1) * n + j) for a in range(len(rows) - 1) for j in range(n)]
    f += [tuple(range((len(rows) - 1) * n, len(rows) * n))]
    return [Geo(v, f, "brass", 35, 0.9).xf(R("z", 35))]


def grime(v, n):
    q = noise3(v * 6.0, 3)
    return np.clip(0.55 * smoothstep(0.45, 0.75, q) + 0.45 * smoothstep(-ROOF + 0.25, -ROOF, v[:, 2]), 0, 0.8)


def build(name="wire_reel"):
    k.reset()
    parts = {"eye": screw_eye(), "knot": knot(), "sleeve": sleeve()}
    print("  ", {n: join(g).tris() for n, g in parts.items()})
    rig = Rig(name, 48, 0.4)
    rig.part("reel", join([join(g) for g in parts.values()]), grime=grime)
    return rig.write(extra={
        "roof": -ROOF, "line_radius": LINE, "sleeve_radius": SLEEVE,
        "note": "origin where the line leaves upwards, out of a sleeve that hides the end of any line up to 0.125 in radius; the roof is %.1f below it" % ROOF,
        "places": [spot(*q) for q in THREE], "places_for_four": [spot(*q) for q in FOUR],
    })


if __name__ == "__main__":
    build()
