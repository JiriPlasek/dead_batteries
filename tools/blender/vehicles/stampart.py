"""Layout of the Landlord's rubber stamp, shared by the sole of the model (landlord_stamp.py) and the prints on the ground (stamp_prints.py).

Metres, x to the right and y up as one reads the print.
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
FONTS = os.path.join(ROOT, ".cache", "dl", "fonts")
FONT = os.path.join(FONTS, "anton", "Anton-Regular.ttf")

PAD = (11.0, 5.0)  # the rubber plate
#: frames: width, height, corner radius, line
FRAMES = ((10.62, 4.62, 0.42, 0.25), (9.88, 3.88, 0.16, 0.085))
GAP = 0.085  # between letters, in cap heights
KERN = {"EV": -0.035, "VI": -0.035, "CT": -0.035, "TE": -0.045, "OV": -0.045, "VE": -0.04, "OT": -0.04, "TI": -0.035, "AL": -0.02, "NA": -0.02}


def line(word, widths, w, h, space=0.30):
    """Where the letters of a line go: [(letter, x of its left edge, width factor, height factor)], centred on 0, at most w by h.

    widths: letter -> width of its ink for a cap height of 1. Letters are stretched upwards by up to 15 % to fill the height.
    """
    x, out = 0.0, []
    for i, c in enumerate(word):
        if c == " ":
            x += space
            continue
        out.append((c, x))
        x += widths[c] + (GAP + KERN.get(word[i:i + 2], 0.0) if i + 1 < len(word) else 0.0)
    k = min(w / x, h)
    up = min(h, k * 1.15)
    return [(c, (q - x / 2) * k, k, up) for c, q in out]
