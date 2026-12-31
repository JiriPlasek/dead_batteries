"""Surfaces for the second map that nobody has photographed: the hull of the saucer, hazard stripes, crumpled foil, cardboard.
Everything is computed and repeats without a seam. Own work.

usage: python -I textures_area.py [name ...]
Writes game/assets/textures/<name>/<name>_diff|_nor|_arm.jpg (arm = occlusion, roughness, metal).
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "textures")


def noise(n, cells, seed, beta=2.0):
    """Periodic noise, average 0, spread 1: energy falls with the frequency above `cells` waves per picture."""
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.standard_normal((n, n)))
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(n, 1 / n), np.fft.fftfreq(n, 1 / n)))
    f *= 1.0 / (1.0 + (k / cells) ** beta) * (k > 0)
    a = np.fft.ifft2(f).real
    return (a - a.mean()) / a.std()


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cells(n, count, seed, relax=3):
    """Periodic Voronoi: number of the cell, distance to its wall in pixels, and the seeds."""
    r = np.random.default_rng(seed)
    p = r.random((count, 2)) * n
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    q = np.stack([xx.ravel(), yy.ravel()], 1)
    for i in range(relax + 1):
        t = cKDTree(p, boxsize=n)
        d, k = t.query(q, 2)
        if i < relax:                       # move every seed toward the middle of its cell
            for j in range(count):
                e = q[k[:, 0] == j] - p[j]
                e = (e + n / 2) % n - n / 2
                p[j] = (p[j] + e.mean(0) * 0.8) % n
    a, b = p[k[:, 0]], p[k[:, 1]]
    m = (b - a + n / 2) % n - n / 2
    x = (q - a + n / 2) % n - n / 2
    L = np.linalg.norm(m, axis=1)
    wall = L / 2 - (x * m).sum(1) / L
    return k[:, 0].reshape(n, n), wall.reshape(n, n), x.reshape(n, n, 2), p


def normal(h, strength):
    """Normal map (green up) of a height in pixels."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * strength
    v = np.stack([-dx, dy, np.ones_like(h)], 2)
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    return v * 0.5 + 0.5


def save(name, diff, nor, ao, rough, metal, q=90):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    px = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    px(diff).save(os.path.join(d, name + "_diff.jpg"), quality=q, subsampling=0)
    px(nor).save(os.path.join(d, name + "_nor.jpg"), quality=q, subsampling=0)
    one = lambda a: np.broadcast_to(a, ao.shape)
    px(np.stack([ao, one(rough), one(metal)], 2)).save(os.path.join(d, name + "_arm.jpg"), quality=q, subsampling=0)
    print("SET", name, diff.shape, "average", (diff.mean((0, 1)) * 255).round(1))


def alien_hull():
    """Near black, in plates that nobody has riveted; a film like oil on water. 8 m wide."""
    n = 1024
    k, wall, x, p = cells(n, 30, 5)
    r = np.random.default_rng(9)
    warp = noise(n, 5, 21) * 0.0
    groove = 1 - step(0.0, 5.0, wall + warp)
    bevel = step(0.0, 16.0, wall)
    ang = r.random(len(p)) * np.pi
    kind = r.random(len(p))
    A = ang[k]
    u, v = x[..., 0] * np.cos(A) + x[..., 1] * np.sin(A), -x[..., 0] * np.sin(A) + x[..., 1] * np.cos(A)
    inside = step(16, 22, wall)
    rib = (np.abs(((v + 7) % 14) - 7) < 1.5) * (np.abs(v) < 40) * (kind[k] < 0.30) * inside       # fine grooves side by side
    R = np.hypot(u, v)
    rings = ((np.abs(R - 26) < 1.6) | (np.abs(R - 40) < 1.6) & (np.sin(np.arctan2(v, u) * 3) > -0.2)) * ((kind[k] >= 0.30) & (kind[k] < 0.52)) * inside
    slot = ((np.abs(v) < 3.2) & (np.abs(u) < 34)) * ((kind[k] >= 0.52) & (kind[k] < 0.72)) * inside
    fine = ndi.gaussian_filter(((rib > 0) | (rings > 0) | (slot > 0)).astype(float), 0.7, mode="wrap")
    h = 7 * bevel - 5 * groove - 2.6 * fine + 1.6 * noise(n, 3, 31, 3.0) + 0.5 * noise(n, 14, 33, 3.0) + 0.05 * noise(n, 120, 35)
    h = ndi.gaussian_filter(h, 0.6, mode="wrap")
    film = 0.5 + 0.5 * np.sin(2.1 * noise(n, 2.2, 41, 3.0) + 1.3 * noise(n, 7, 43, 3.0) + r.random(len(p))[k] * 2.2)
    a, b, c = np.array([0.150, 0.250, 0.245]), np.array([0.235, 0.165, 0.285]), np.array([0.275, 0.235, 0.150])
    f = film[..., None]
    tint = np.where(f < 0.5, a + (b - a) * f * 2, b + (c - b) * (f * 2 - 1))
    base = np.array([0.150, 0.165, 0.175]) * (0.9 + 0.22 * r.random(len(p))[k])[..., None]
    veil = (0.38 + 0.18 * np.clip(noise(n, 4, 47, 2.4), -1.5, 1.5))[..., None]
    diff = base * (1 - veil) + tint * veil
    diff *= (1 - 0.62 * groove - 0.35 * fine)[..., None]
    diff += (0.030 * step(0.4, 2.0, noise(n, 60, 49, 2.5)))[..., None]
    rough = 0.33 + 0.05 * (r.random(len(p))[k] - 0.5) * 2 + 0.055 * noise(n, 9, 51, 2.2) + 0.22 * groove + 0.10 * step(0.6, 1.8, noise(n, 5, 53, 2.6))
    save("alien_hull", diff, normal(h, 0.55), 1 - 0.75 * groove - 0.3 * fine, np.clip(rough, 0.2, 0.85), 0.88 - 0.4 * groove)


def hazard():
    """Yellow and black at 45 degrees on concrete, driven over often. One yellow and one black stripe per width."""
    n = 1024
    yy, xx = np.mgrid[0:n, 0:n]
    w = noise(n, 10, 61, 3.0) * 1.6 + noise(n, 60, 62, 2.5) * 0.8
    t = ((xx + yy + w) % n) / n
    d = np.minimum(np.abs(t - 0.25), np.abs(t - 0.75)) * 0
    yellow = step(0.0, 0.0035, t) * (1 - step(0.5, 0.5035, t))
    hold = noise(n, 7, 63, 1.6) * 0.7 + noise(n, 70, 65, 1.5) * 0.5
    gone = step(1.15, 1.45, hold)                            # paint that has come off
    thin = step(0.3, 1.6, noise(n, 24, 67, 2.0)) * 0.35
    con = np.array([0.40, 0.385, 0.36]) * (1 + 0.10 * noise(n, 40, 69, 1.6))[..., None]
    y = np.array([0.800, 0.560, 0.075]) * (1 + 0.05 * noise(n, 8, 71, 2.0))[..., None]
    k = np.array([0.075, 0.070, 0.066]) * (1 + 0.12 * noise(n, 8, 73, 2.0))[..., None]
    paint = k + (y - k) * yellow[..., None]
    paint = paint * (1 - thin[..., None]) + con * thin[..., None] * 0.8
    diff = paint + (con - paint) * gone[..., None]
    dirt = np.clip(0.10 + 0.10 * noise(n, 3, 75, 2.2), 0, 0.4)[..., None]
    diff = diff * (1 - dirt) + np.array([0.13, 0.115, 0.095]) * dirt
    h = -2.2 * ndi.gaussian_filter(gone, 0.8, mode="wrap") + 0.32 * noise(n, 90, 77, 1.4) + 0.5 * noise(n, 12, 79, 2.6)
    save("hazard", diff, normal(h, 0.45), 1 - 0.25 * gone, 0.52 + 0.28 * gone + 0.05 * noise(n, 20, 81), 0.0)


def foil():
    """Gold rescue foil that has been crumpled and pulled flat again; the colour comes from the tint."""
    n = 512
    h = np.zeros((n, n))
    r = np.random.default_rng(3)
    for c, s, a in ((26, 5, 1.0), (90, 7, 0.42), (300, 9, 0.18)):
        k, wall, x, p = cells(n, c, s, 1)
        g = r.normal(size=(len(p), 2)) * 0.42
        L = n / np.sqrt(c)
        h += a * ((x * g[k]).sum(2) + 0.35 * np.minimum(wall, L * 0.3))
    h = ndi.gaussian_filter(h, 0.7, mode="wrap")
    tone = 0.80 + 0.05 * noise(n, 5, 83)
    diff = np.repeat(tone[..., None], 3, 2)
    save("foil", diff, normal(h, 0.9), np.clip(0.9 + 0.05 * noise(n, 20, 85), 0, 1), np.clip(0.24 + 0.05 * noise(n, 6, 87), 0.12, 0.6), 1.0)


def cardboard():
    """Plain brown board, a little damp, with the ripple of what is inside it."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n]
    rip = np.sin(2 * np.pi * xx / n * 64)
    sp = noise(n, 150, 91, 1.0)
    base = np.array([0.560, 0.420, 0.285])
    diff = base * (1 + 0.035 * noise(n, 5, 93)[..., None] + 0.030 * sp[..., None] + 0.018 * rip[..., None])
    st = step(0.9, 1.5, noise(n, 3, 95, 3.0)) * 0.22
    diff *= (1 - st)[..., None]
    h = 0.35 * rip + 0.18 * sp + 1.0 * noise(n, 6, 97, 3.0)
    save("cardboard", diff, normal(h, 0.35), np.full((n, n), 0.95), np.clip(0.86 + 0.04 * sp, 0, 1), 0.0)


ALL = {f.__name__: f for f in (alien_hull, hazard, foil, cardboard)}
if __name__ == "__main__":
    for q in sys.argv[1:] or ALL:
        ALL[q]()
