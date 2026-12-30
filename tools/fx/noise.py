"""Tileable noise used by most effect shaders. R soft clouds, G cells, B fine grain, A ridges.  python noise.py out.png"""
import sys
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

N = 512


def fourier(beta, lo, hi, seed):
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(N) * N
    r = np.hypot(*np.meshgrid(f, f))
    amp = np.where((r >= lo) & (r <= hi), 1.0 / np.maximum(r, 1.0) ** beta, 0.0)
    a = np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((N, N)))).real
    a = (a - a.mean()) / a.std()
    return np.clip(a * 0.19 + 0.5, 0, 1)


def cells(n, seed):
    rng = np.random.default_rng(seed)
    p = rng.random((n, 2)) * N
    tiled = np.concatenate([p + [dx * N, dy * N] for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    yy, xx = np.mgrid[0:N, 0:N]
    d, _ = cKDTree(tiled).query(np.stack([xx.ravel(), yy.ravel()], 1), k=2)
    e = (d[:, 1] - d[:, 0]).reshape(N, N)
    return np.clip(e / np.percentile(e, 97), 0, 1)


r = fourier(1.9, 2, 90, 1)
g = cells(260, 2)
b = fourier(0.6, 20, 256, 3)
a = 1.0 - np.abs(fourier(1.7, 3, 100, 4) * 2 - 1)
a = np.clip((a - a.min()) / (a.max() - a.min()), 0, 1)
Image.fromarray((np.stack([r, g, b, a], -1) * 255).astype(np.uint8), "RGBA").save(sys.argv[1])
