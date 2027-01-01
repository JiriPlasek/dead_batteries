"""silk.png: a web made in a hurry, tileable both ways. R threads, G how much of the web has to be left for this one to hold (1 tears first),
B the thin stuff between them.
Knots all over it, threads from knot to knot, rungs in the corners between two threads as every spider makes them, a few long ones across.
U runs across the car, V along it: the threads are pulled tight over the bodywork, so more of them run along U.

    python silk.py [--seed 3]"""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import Delaunay

from fxlib import SHOTS, down, noise2, save_png

N, SS = 1024, 4
W = N * SS
TILE = [np.array([dx, dy], float) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]


def knots(apart, rng, tries=6000):
    """Points on a torus, none closer to the next than `apart` (V counts one and a half times)."""
    p = []
    for _ in range(tries):
        q = rng.random(2)
        if all(np.hypot(*(((q - o + 0.5) % 1.0 - 0.5) * (1.0, 1.5))) > apart for o in p):
            p.append(q)
    return np.array(p)


def line(a, b, bow, n=18):
    """From a to b, hanging through by `bow` of its length to one side."""
    t = np.linspace(0, 1, n)[:, None]
    d = b - a
    return a + d * t + np.array([-d[1], d[0]]) * bow * 4 * t * (1 - t)


def web(rng):
    """Every thread: points, width in pixels, how dense, when it tears."""
    out = []
    p = knots(0.15, rng)
    all_ = np.concatenate([p + o for o in TILE])
    tri = Delaunay(all_ * (1.0, 1.5))
    edges = set()
    for s in tri.simplices:
        for i in range(3):
            a, b = sorted((s[i], s[(i + 1) % 3]))
            m = (all_[a] + all_[b]) / 2
            if 0 <= m[0] < 1 and 0 <= m[1] < 1:
                edges.add((int(a), int(b)))
    # The same edge must not turn up twice, once on either side of the seam.
    edges = sorted(edges)
    kept = {}
    for a, b in edges:
        if rng.random() < 0.16:
            continue
        n = rng.integers(1, 4)
        kept[(a, b)] = True
        for _ in range(n):
            j = rng.normal(0, 0.006, (2, 2))
            out.append((line(all_[a] + j[0], all_[b] + j[1], rng.normal(0, 0.035)), rng.uniform(2.4, 5.6), rng.uniform(0.75, 1.0), rng.uniform(0.0, 0.65)))
    # Rungs: in the corner between two threads, sagging towards the knot.
    for s in tri.simplices:
        c = all_[s].mean(0)
        if not (0 <= c[0] < 1 and 0 <= c[1] < 1):
            continue
        for i in range(3):
            if rng.random() < 0.42:
                continue
            k, a, b = all_[s[i]], all_[s[(i + 1) % 3]], all_[s[(i + 2) % 3]]
            t = rng.uniform(0.10, 0.2)
            stop = rng.uniform(0.45, 0.95)
            tears = rng.uniform(0.25, 0.95)
            while t < stop:
                q0, q1 = k + (a - k) * t * rng.uniform(0.96, 1.04), k + (b - k) * t * rng.uniform(0.96, 1.04)
                u = np.linspace(0, 1, 14)[:, None]
                q = q0 + (q1 - q0) * u + (k - (q0 + q1) / 2) * rng.uniform(0.16, 0.34) * 4 * u * (1 - u)
                if rng.random() < 0.12:                  # Hangs by one end.
                    q = q[: rng.integers(5, 10)]
                out.append((q, rng.uniform(1.0, 2.2), rng.uniform(0.45, 0.85), np.clip(tears + rng.normal(0, 0.1), 0, 1)))
                t += rng.uniform(0.05, 0.11)
    # Long ones, laid while it ran round the car.
    for _ in range(46):
        a = rng.random(2)
        d = np.array([1.0, rng.normal(0, 0.32)]) * rng.uniform(0.4, 1.1)
        out.append((line(a, a + d, rng.normal(0, 0.03), 30), rng.uniform(1.0, 2.8), rng.uniform(0.4, 0.9), rng.uniform(0.05, 0.9)))
    # And hair, for want of a better word.
    for _ in range(240):
        a = rng.random(2)
        d = np.array([rng.normal(0, 1), rng.normal(0, 0.6)]) * rng.uniform(0.05, 0.22)
        out.append((line(a, a + d, rng.normal(0, 0.12)), rng.uniform(0.6, 1.0), rng.uniform(0.25, 0.5), rng.uniform(0.35, 1.0)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=3)
    seed = ap.parse_args().seed
    rng = np.random.default_rng(seed)
    threads = sorted(web(rng), key=lambda t: t[1] * t[2])
    cov, when = Image.new("L", (W, W), 0), Image.new("L", (W, W), 0)
    dc, dw = ImageDraw.Draw(cov), ImageDraw.Draw(when)
    for q, wide, dense, tears in threads:
        for o in TILE:
            x = (q + o) * W
            if x[:, 0].max() < -40 or x[:, 1].max() < -40 or x[:, 0].min() > W + 40 or x[:, 1].min() > W + 40:
                continue
            pts = [tuple(v) for v in x]
            dw.line(pts, fill=int(1 + 254 * tears), width=round(wide * SS) + 8, joint="curve")
            dc.line(pts, fill=int(255 * dense), width=max(round(wide * SS), 1), joint="curve")
    c, w = np.asarray(cov, np.float32) / 255, np.asarray(when, np.float32) / 255
    thread = down(c, SS)
    # Where there is no thread the time of the nearest one counts, or the seams between them would tear too early.
    has = w > 0
    idx = ndi.distance_transform_edt(~has[::SS, ::SS], return_distances=False, return_indices=True)
    tears = down(np.where(has, w, 0), SS) / np.maximum(down(has.astype(np.float32), SS), 1e-3)
    tears = np.where(down(has.astype(np.float32), SS) > 0.25, tears, w[::SS, ::SS][tuple(idx)])
    near = ndi.gaussian_filter(thread, 9, mode="wrap") * 2.2 + ndi.gaussian_filter(thread, 26, mode="wrap") * 1.8
    cloud = noise2((N, N), 7, seed + 1, 4, periodic=(True, True))
    fine = noise2((N, N), 60, seed + 2, 3, periodic=(True, True))
    cloud = (cloud - cloud.min()) / np.ptp(cloud)
    fine = (fine - fine.min()) / np.ptp(fine)
    veil = np.clip(near * (0.25 + 1.1 * cloud ** 2) * (0.6 + 0.8 * fine), 0, 1)
    img = np.stack([np.clip(thread, 0, 1), np.clip(tears, 0, 1), veil], -1)
    print("threads", len(threads), "covers", round(float((thread > 0.3).mean()), 3), "veil", round(float(veil.mean()), 3), save_png(img, "silk.png"))
    os.makedirs(SHOTS, exist_ok=True)
    back = np.array([0.10, 0.06, 0.04])
    look = lambda left: back + (np.array([0.78, 0.76, 0.72]) - back) * (1 - (1 - thread * (tears < left * 1.05)) * (1 - veil * 0.35 * left))[..., None]
    Image.fromarray((np.concatenate([look(1.0), look(0.5)], 1).clip(0, 1) * 255).astype(np.uint8)).save(os.path.join(SHOTS, "silk.jpg"), quality=92)


main()
