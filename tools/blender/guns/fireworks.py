"""Firework parts shared by the rocket rack, the special pod and the projectiles. Rockets point +Y."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402

LIVERY = [  # body, bands, cone
    ("red", "yellow", "yellow"), ("yellow", "red", "red"), ("white", "red", "red"), ("red", "white", "white"), ("accent", "red", "yellow"), ("white", "accent", "accent"),
]


def rocket(ln=0.36, r=0.042, stick=0.40, livery=0, n=12, fuse=True, star=True, stick_side=-90.0):
    """Paper-cased firework rocket, tail of the motor at y = 0, nose at y = ln. The stick hangs behind along its flank."""
    a, b, c = LIVERY[livery % len(LIVERY)]
    lb = ln * 0.70
    g = [ylathe([(0.0, 0.006), (r * 0.52, 0.006), (r * 0.62, -0.004), (r * 0.94, -0.004), (r, 0.002), (r, lb * 0.10)], n, "paper", ang=35)]
    for y0, y1, m, q in ((0.10, 0.17, b, 1.02), (0.17, 0.80, a, 1.0), (0.80, 0.90, b, 1.02), (0.90, 1.0, a, 1.0)):
        g.append(ylathe([(r * q, lb * y0), (r * q, lb * y1)], n, m, wear=0.4))
    g.append(ylathe([(r * 1.0, lb), (r * 1.24, lb - 0.004), (r * 1.24, lb + 0.004), (r * 0.94, lb + ln * 0.075), (r * 0.42, ln - ln * 0.065), (r * 0.12, ln - 0.004), (0.0, ln)], n, c, ang=40, wear=0.5))
    if star:
        p = []
        for i in range(10):
            q = r * (0.62 if i % 2 == 0 else 0.27)
            p.append((q * math.sin(PI * i / 5), q * math.cos(PI * i / 5)))
        for at in (0, 120, 240):
            g.append(gk.wrap_y(flat(p, b, 0.0012), r, None, at).move(0, lb * 0.50, 0))
    s = r * 0.135
    st = yplate(rrect(s * 2, s * 2), -stick, lb * 0.92, 0, mat="wood", wear=0.3)
    ang = rad(stick_side)
    g.append(st.move((r + s * 0.8) * math.cos(ang), 0, (r + s * 0.8) * math.sin(ang)))
    if fuse:
        g.append(gk.cable([(0, 0.008, 0), (r * 0.1, -0.030, r * 0.1), (-r * 0.5, -0.055, r * 0.5), (-r * 0.9, -0.040, r * 1.3)], r * 0.085, 4, 2, "paper"))
    return join(g)
