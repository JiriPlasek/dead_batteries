"""What stands on the trophy in raised letters, and what is cut into its plate. Run with the venv python before group_trophy.py;
what it makes goes to .cache/room/art."""
import math
import os
import sys

import numpy as np
from scipy import ndimage as nd

import paintkit
from paintkit import ROOT, Art, Image, ImageDraw, font

# A working copy has no fonts of its own.
if not os.path.isdir(paintkit.FONTS):
    paintkit.FONTS = os.path.join(ROOT, "..", "..", "dl", "fonts")

WORD = "DEAD"
CAP = 32.0                                          # mm, the height of its capitals
TRACK = 2.0                                         # mm between two letters
PX = 10                                             # of the table, to a mm
EDGE = 6.0                                          # mm round the word
ROUND = 0.35                                        # mm: no corner of a casting is sharp


def letters():
    """How far it is to the edge of the nearest letter, in mm, negative inside. Rows from the bottom up."""
    fine = 40
    f = font("anton", 1000)
    box = f.getbbox("D")
    f = font("anton", 1000 * CAP * fine / (box[3] - box[1]))
    top = f.getbbox("D")[1]
    x, at = 0.0, []
    for c in WORD:
        b = f.getbbox(c)
        at.append(x - b[0])
        x += b[2] - b[0] + TRACK * fine
    wide = x - TRACK * fine
    m = int(EDGE * fine)
    im = Image.new("L", (int(wide) + 2 * m, int(CAP * fine) + 2 * m))
    d = ImageDraw.Draw(im)
    for c, q in zip(WORD, at):
        d.text((m + q, m - top), c, font=f, fill=255)
    a = np.asarray(im) > 127
    s = (nd.distance_transform_edt(~a) - nd.distance_transform_edt(a)) / fine
    # In by a bit and out again: the corners are round afterwards, the strokes as wide as before.
    for way in (1, -1):
        b = s + way * ROUND < 0
        s = (nd.distance_transform_edt(~b) - nd.distance_transform_edt(b)) / fine
    s = nd.zoom(nd.gaussian_filter(s, 1.5), PX / fine, order=1)[::-1]
    np.savez(os.path.join(paintkit.ART, "trophy_letters.npz"), d=s.astype(np.float32), px=PX, wide=wide / fine, cap=CAP)
    print("%s: %.1f x %.1f mm" % (WORD, wide / fine, CAP), flush=True)


def plate(w=86, h=31):
    """A line along the edge that goes round the nails. The rest is left for a name."""
    a = Art(w, h, 24, "#000000")
    m, n = 2.4, 4.6
    p = []
    for cx, cy, turn in ((m, m, 90), (w - m, m, 180), (w - m, h - m, 270), (m, h - m, 360)):
        p += [(cx + n * math.cos(t), cy + n * math.sin(t)) for t in np.radians(np.linspace(turn, turn - 90, 13))]
    a.line(p, "#ffffff", 0.40, closed=True)
    a.save("trophy_plate", None)


def clean(path):
    """Nothing but the trophy. Taking the noise out leaves a breath of something in the empty part of a picture, and on a plain
    page one sees where it ends."""
    a = np.asarray(Image.open(path)).copy()
    a[~nd.binary_dilation(a[..., 3] > 128, iterations=3)] = 0
    Image.fromarray(a).save(path, optimize=True)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        clean(f)
    if not sys.argv[1:]:
        letters()
        plate()
        print("trophy painted", flush=True)
