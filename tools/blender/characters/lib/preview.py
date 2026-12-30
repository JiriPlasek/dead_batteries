"""Fast stick-figure strips for judging motion without starting Blender."""
import numpy as np
from PIL import Image, ImageDraw

from . import anim
from .anim import CANON, I, N, PAR

LINES = [(PAR[i], i) for i in range(len(N)) if PAR[i] >= 0 and N[i] != "Hips" and not N[i].endswith("Eye") and N[i] != "Jaw"]


def strip(clips, path, frames=10, size=150, sk=CANON, views=("side", "front"), title=True, scale=None):
    """clips: list of (label, Clip). One row per clip and view."""
    if not isinstance(clips, (list, tuple)):
        clips = [(clips.name, clips)]
    rows = []
    for label, c in clips:
        Q, P = c.world(sk)
        fr = np.unique(np.linspace(0, len(c) - 1, frames).round().astype(int))
        s = scale or size / 2.15
        for v in views:
            im = Image.new("RGB", (size * frames, size), (32, 33, 36))
            d = ImageDraw.Draw(im)
            for k, f in enumerate(fr):
                ox, oy = size * k + size / 2, size * 0.94
                ax = 1 if v == "side" else 0
                sg = 1
                d.line([(size * k + 4, oy), (size * (k + 1) - 4, oy)], fill=(90, 90, 90))
                X = P[f, :, ax] * sg if v == "side" else P[f, :, 0]
                Z = P[f, :, 2]
                depth = P[f, :, 0] if v == "side" else P[f, :, 1]
                pt = lambda i: (ox + X[i] * s, oy - Z[i] * s)
                for a, b in sorted(LINES, key=lambda l: depth[l[1]]):
                    n = N[b]
                    col = (235, 120, 90) if n.startswith("Left") else (110, 170, 240) if n.startswith("Right") else (225, 225, 215)
                    finger = any(x in n for x in ("Thumb", "Index", "Middle", "Ring", "Little"))
                    d.line([pt(a), pt(b)], fill=col, width=1 if finger else 4)
                h = pt(I["Head"])
                up = anim.q_rot(Q[f, I["Head"]], np.array([0, 0.11, 0.02]))
                fwd = anim.q_rot(Q[f, I["Head"]], np.array([0, 0.09, 0.13]))
                hx = (up[1] if v == "side" else up[0]) * s
                hz = up[2] * s
                r = 0.1 * s
                d.ellipse([h[0] + hx - r, h[1] - hz - r, h[0] + hx + r, h[1] - hz + r], outline=(225, 225, 215), width=2)
                fx = (fwd[1] if v == "side" else fwd[0]) * s
                d.line([h[0] + hx, h[1] - hz, h[0] + fx, h[1] - fwd[2] * s], fill=(255, 220, 80), width=2)
                for sd in ("Left", "Right"):
                    so = sk.sole_world(Q[f:f + 1], P[f:f + 1], sd)[0]
                    sx = so[:, 1] if v == "side" else so[:, 0]
                    d.line([(ox + sx[j] * s, oy - so[j, 2] * s) for j in range(3)], fill=(120, 220, 120), width=2)
                d.text((size * k + 4, 2), str(f), fill=(160, 160, 160))
            if title:
                d.text((4, 14), "%s %s n=%d" % (label, v, len(c)), fill=(255, 230, 120))
            rows.append(im)
    H = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)))
    y = 0
    for r in rows:
        H.paste(r, (0, y))
        y += r.height
    H.save(path)
    return H.size
