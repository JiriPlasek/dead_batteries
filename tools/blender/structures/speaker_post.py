"""Drive-in speaker post, a small extra: rows of these stand in front of the screen."""
import math

import kit
import parts
from kit import Vector

IDS = ["speaker_post"]
SHOTS = {"speaker_post": dict(views=[(30, 10, 5.5, (0, 0, 0.75), 38), (70, 12, 5.0, (0, 0, 0.75), 38)], cars=[(-2.6, -0.6, 0, 4)])}


def BUILD(_):
    s = kit.Structure("speaker_post", seed=161, reach=1.0, rise=0.35)
    v, c, vc = s.v, s.c, s.vc
    with v.at(ry=2.5, rx=-2):
        v.lathe([(0.035, -0.5), (0.035, 1.28), (0.05, 1.3), (0.05, 1.34), (0.004, 1.37)], 10, "metal_white_rust", wear=0.3)
        v.box(0.12, 0.09, 0.16, (0, 0, 1.18), "metal_dark_rust", c=0.012)
        for sg in (-1, 1):
            v.tube([(sg * 0.04, 0, 1.2), (sg * 0.16, 0, 1.23), (sg * 0.17, 0, 1.15)], 0.009, 5, "metal_dark_rust")
        with v.at(-0.19, 0.0, 1.06, ry=-4):
            speaker(v)
    # the other one hangs from its wire
    with v.at(0.27, 0.05, 0.16, rx=80, rz=30):
        speaker(v)
    v.tube([(0.05, 0, 1.12), (0.12, 0.02, 0.9), (0.14, 0.03, 0.4), (0.2, 0.05, 0.06), (0.27, 0.05, 0.12)], 0.008, 5, "rubber")
    v.tube([(-0.05, 0, 1.12), (-0.09, 0.05, 0.85), (-0.17, 0.02, 0.93)], 0.008, 5, "rubber")
    vc.box(0.42, 0.42, 0.5, (0, 0, -0.36), "concrete_dirty", base=True, c=0.03)
    c.box(0.1, 0.1, 1.35, (0, 0, 0), base=True)
    return s


def speaker(v):
    v.box(0.17, 0.09, 0.22, (0, 0, 0), "metal_grey", c=0.02, step=0.1)
    for k in range(5):
        v.box(0.12, 0.006, 0.009, (0, 0.047, 0.055 - k * 0.022), "iron_dark")
    v.cyl(0.016, 0.02, (0, 0.045, -0.075), 8, "chrome", axis=(0, 1, 0))
    v.tube([(0, -0.03, 0.1), (0, -0.05, 0.16), (0, -0.1, 0.15), (0, -0.1, 0.06)], 0.007, 4, "metal_dark_rust")
