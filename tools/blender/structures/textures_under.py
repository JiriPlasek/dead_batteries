"""Surfaces for the furniture of the third map that are not in the house yet: ribbed cloth, for corduroy trousers and for socks.
Computed, repeats without a seam. Own work.

usage: python -I textures_under.py [name ...]
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textures_area import noise, normal, save  # noqa: E402


def under_cord():
    """Sixteen ribs side by side, upright, 3.2 m wide on the trousers. Grey, so that the colour comes from outside."""
    n, ribs = 512, 16
    y, x = np.mgrid[0:n, 0:n] / n
    wander = noise(n, 2, 1, 3.0) * 0.05 + noise(n, 9, 2, 3.0) * 0.012
    p = (x * ribs + wander) % 1.0 * 2 - 1
    rib = np.sqrt(np.clip(1 - np.abs(p) ** 2.4, 0, 1))                  # round ribs, narrow furrows
    r = np.random.default_rng(3).standard_normal((n, n))                # short pile, brushed downwards
    f = np.fft.fft2(r)
    ky, kx = np.meshgrid(np.fft.fftfreq(n, 1 / n), np.fft.fftfreq(n, 1 / n), indexing="ij")
    pile = np.fft.ifft2(f * np.exp(-(np.hypot(ky / 60, kx / 150)) ** 2)).real
    pile /= pile.std()
    bald = np.clip(noise(n, 4, 5) * 0.5 + noise(n, 20, 6) * 0.3 - 0.35, 0, 1)      # where it is worn the ribs are gone
    rib = rib * (1 - 0.55 * bald) + 0.45 * bald
    v = 0.30 + 0.46 * rib + 0.045 * pile + 0.045 * noise(n, 5, 7) + 0.10 * bald
    fluff = noise(n, 60, 8) > 3.1
    v = np.where(fluff, v + 0.16, v)
    tone = np.stack([v * 1.02, v, v * 0.97], 2)
    h = 9.0 * rib + 0.6 * pile
    save("under_cord", tone, normal(h, 0.42), np.clip(0.42 + 0.62 * rib, 0, 1), np.full((n, n), 0.96), 0.0, q=86)


ALL = {"under_cord": under_cord}

if __name__ == "__main__":
    for a in sys.argv[1:] or ALL:
        ALL[a]()
