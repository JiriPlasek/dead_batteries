"""heal_area.png and heal_glow.png: the light Mr Drippy throws on the ground, seen from above: the striped, scalloped edge of an ice cream van's awning,
a faint glow inside, and a few plus signs so that nobody takes it for a warning. 1024 px, drawn four times as large and shrunk.
The outermost line is the circle that counts: 0.97 of half the width (HealLight.EDGE).

    python heal_area.py"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "game", "assets", "fx")
N, SS = 1024, 4
W = N * SS
EDGE = 0.97
SCALLOPS = 40
MINT = np.array([0.30, 1.0, 0.72])
CREAM = np.array([1.0, 0.95, 0.82])


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def main():
    half = W // 2
    ax = (np.arange(W, dtype=np.float32) + 0.5 - half) / half
    out = np.zeros((N, N, 4), np.float32)
    rows = 256
    for y0 in range(0, W, rows):
        y, x = np.meshgrid(ax[y0:y0 + rows], ax, indexing="ij")
        r = np.hypot(x, y) / EDGE
        a = np.arctan2(y, x) / (2 * np.pi) % 1.0
        k = a * SCALLOPS
        odd = np.floor(k).astype(int) % 2 == 1
        u = (k % 1.0 - 0.5) * 2                                   # Across one scallop, -1 to 1.
        px = 1.0 / half
        hem = 0.905 - 0.030 * np.sqrt(np.clip(1 - u * u, 0, 1))      # The awning hangs inwards, in half circles.
        cloth = step(hem - px, hem + px, r) * (1 - step(0.985, 0.992, r))
        seam = np.exp(-((r - hem) / 0.0035) ** 2) * (r < 0.99)
        line = step(0.984, 0.988, r) * (1 - step(0.996, 1.0, r))
        glow = (1 - step(0.86, 0.90, r)) * (0.055 + 0.11 * np.clip(r, 0, 1) ** 4)
        # Eight plus signs, upright when one looks outwards from the middle.
        p = (a * 8) % 1.0 - 0.5
        along = (r - 0.66) * 1.0
        across = p / 8 * 2 * np.pi * r
        arm, thick = 0.050, 0.0150
        plus = np.maximum((np.abs(along) < arm) & (np.abs(across) < thick), (np.abs(across) < arm) & (np.abs(along) < thick)).astype(np.float32)
        alpha = np.maximum.reduce([cloth * np.where(odd, 0.62, 0.30), seam * 0.75, line * 1.0, glow, plus * 0.42])
        cream = np.clip(cloth * ~odd * 0.9, 0, 1)[..., None]
        rgb = MINT * (1 - cream) + CREAM * cream
        block = np.concatenate([rgb * alpha[..., None], alpha[..., None]], -1)
        block = block.reshape(rows // SS, SS, N, SS, 4).mean((1, 3))
        out[y0 // SS:(y0 + rows) // SS] = block
    al = out[..., 3:4]
    rgb = np.where(al > 1e-4, out[..., :3] / np.maximum(al, 1e-4), MINT)
    img = np.concatenate([rgb, al], -1)
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "heal_area.png"), optimize=True)
    # What a decal gives off does not ask for the alpha.
    Image.fromarray((np.clip(rgb * al, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(OUT, "heal_glow.png"), optimize=True)


main()
