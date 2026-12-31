"""What is cut into Dale's cup, what is screwed to it and what hangs on it. Run with the venv python before group_cup.py; pictures go to .cache/room/art."""
import math
import os

import paintkit
from paintkit import ROOT, Art, ImageFilter

# A working copy has no fonts of its own.
if not os.path.isdir(paintkit.FONTS):
    paintkit.FONTS = os.path.join(ROOT, "..", "..", "dl", "fonts")


def leaf(a, x, y, ang, l, w):
    """A laurel leaf from its foot at x, y."""
    c, s = math.cos(ang), math.sin(ang)
    out = []
    for i in range(13):
        t = i / 12
        out.append((l * t, w * math.sin(math.pi * t) ** 0.8 * (1 - 0.35 * t)))
    pts = [(x + c * u - s * v, y + s * u + c * v) for u, v in out + [(u, -v) for u, v in out[::-1]]]
    a.poly(pts, "#ffffff")
    a.line([(x + c * l * 0.12, y + s * l * 0.12), (x + c * l * 0.82, y + s * l * 0.82)], "#000000", 0.35)


def bowl():
    """White is cut into the silver. 150 degrees of it, at the bowl's own size."""
    a = Art(222, 100, 10, "#000000")
    W = "#ffffff"
    a.text(111, 11.0, "BEST DRIVER", "oldb", 15.5, W, w=138, track=1.0)
    a.line([(45, 33.5), (177, 33.5)], W, 0.5)
    a.line([(45, 35.2), (177, 35.2)], W, 0.9)
    a.text(111, 43.5, "1994", "oldb", 30.0, W, w=80, track=1.2)
    for s in (-1, 1):
        # A branch round either side of the year.
        cx, cy, r = 111 + s * 11, 60.0, 51.0
        pts = []
        for i in range(10):
            g = math.radians(74 - i * 11.5)
            pts.append((cx + s * r * math.cos(g), cy + r * 0.66 * math.sin(g)))
        a.line(pts, W, 0.8)
        for i, (x, y) in enumerate(pts[1:], 1):
            q = pts[i - 1]
            d = math.atan2(y - q[1], x - q[0])
            for k in (-1, 1):
                leaf(a, x, y, d + k * 0.62, 9.6 - 0.35 * i, 1.9)
        leaf(a, pts[-1][0], pts[-1][1], math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]), 7.0, 1.7)
    im = a.save("cup_bowl", None).convert("L")
    # Its walls are not upright. Without this the light shows every single texel along them.
    im.filter(ImageFilter.GaussianBlur(0.42 * a.px)).save(os.path.join(paintkit.ART, "cup_bowl_deep.png"))


def plate():
    a = Art(76, 25, 20, "#c9a55c")
    a.rect(1.1, 1.1, 73.8, 22.8, None, 0.8, "#2a2012", 0.25)
    a.text(38, 5.0, "D. PRITCHARD", "oldb", 7.2, "#1d160c", w=64, track=0.5)
    a.text(38, 16.2, "SELF-NOMINATED", "oldb", 3.4, "#1d160c", w=52, track=0.7)
    for x in (3.6, 72.4):
        a.oval(x, 12.5, 1.25, None, "#8d7038", "#2a2012", 0.2)
        a.line([(x - 0.9, 13.2), (x + 0.9, 11.8)], "#2a2012", 0.35)
    a.save("cup_plate", dict(seed=1994, fade=0.0, yellow=0.1, dirt=0.35, edge=0.7, scuffs=0.12))


def tag():
    """A label on a string, because it is still his."""
    a = Art(58, 46, 18, "#cdb283")
    a.oval(29, 6.5, 4.4, None, "#a5673a")
    a.oval(29, 6.5, 1.5, None, "#241a10")
    a.text(29, 14.0, "ON LOAN", "hand", 12.0, "#1b1a18", w=50, ang=2.0)
    a.text(29, 31.5, "HANDS OFF", "hand", 4.6, "#8c2010", w=48, ang=-0.8)
    a.text(29, 38.2, "THE HANDLES", "hand", 4.6, "#8c2010", w=48, ang=-0.8)
    a.save("cup_tag", dict(seed=95, fade=0.05, yellow=0.2, dirt=0.4, edge=0.7, scuffs=0.05))


if __name__ == "__main__":
    bowl()
    plate()
    tag()
    print("cup painted", flush=True)
