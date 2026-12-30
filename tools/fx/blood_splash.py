"""blood_splash.png: four splashes of eight frames, one per row, 256 px cells.  A blob of liquid (liquid.py) is thrown apart; sheets,
strings and drops come out of the simulation.   R thickness, G 0, B surface height (for normals), A opacity with crisp edges.

    python blood_splash.py [--n 80000] [--only 0,2]"""
import argparse
import time

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from fxlib import GREY, SAND, SHOTS, bleed, check_margins, down, pack, save_png, smoothstep, srgb
from liquid import Liquid

CELL, SS = 256, 4
W = CELL * SS
TIMES = (0.022, 0.055, 0.105, 0.175, 0.27, 0.39, 0.54, 0.72)

# V outward speed. spiky/wave: how uneven it is over the directions (strings). A/nw: random stirring (drops). push: one-sided throw.
# visc: high keeps strings together. skin: only an outer shell is filled (sheets with holes). flat: squash of the depth direction.
ROWS = [
    dict(seed=5, V=1.05, spiky=0.55, wave=0.70, fine=0.30, A=0.25, nw=0.9, visc=0.045, alpha=1.15),
    dict(seed=23, V=0.80, spiky=0.75, wave=0.90, fine=0.35, A=0.22, nw=0.8, visc=0.055, alpha=1.3, push=(1.05, 0.55, 0.0)),
    dict(seed=34, V=1.15, spiky=0.35, wave=0.80, fine=0.25, A=0.16, nw=1.0, visc=0.035, alpha=0.8, skin=0.62, flat=0.55),
    dict(seed=47, V=1.20, spiky=0.80, wave=0.45, fine=0.55, A=0.46, nw=0.6, visc=0.030, alpha=1.0),
]


def ball(n, r, rng):
    d = (4 / 3 * np.pi * r ** 3 / n) ** (1 / 3)
    k = int(r / d) + 2
    g = np.arange(-k, k + 1) * d
    x, y, z = np.meshgrid(g, g, g, indexing="ij")
    p = np.stack([x.ravel(), y.ravel(), z.ravel()], 1) + rng.uniform(-0.25, 0.25, (x.size, 3)) * d
    return p[(p ** 2).sum(1) < r * r], d


def vector_noise(p, wave, seed, octaves=3, gain=0.6):
    rng = np.random.default_rng(seed)
    out, amp = np.zeros_like(p), 1.0
    for _ in range(octaves):
        for _ in range(28):
            k = rng.standard_normal(3)
            k *= 2 * np.pi / (wave * np.linalg.norm(k)) * rng.uniform(0.7, 1.3)
            out += amp * np.outer(np.cos(p @ k + rng.uniform(0, 6.283)), rng.standard_normal(3)) / np.sqrt(14)
        amp, wave = amp * gain, wave * 0.5
    return out


def direction_noise(u, wave, seed, n=40):
    rng = np.random.default_rng(seed)
    out = np.zeros(len(u))
    for _ in range(n):
        k = rng.standard_normal(3)
        k *= 2 * np.pi / (wave * np.linalg.norm(k)) * rng.uniform(0.7, 1.4)
        out += np.cos(u @ k + rng.uniform(0, 6.283))
    return out / np.sqrt(n / 2)


def simulate(s, n, radius=0.060):
    rng = np.random.default_rng(s["seed"])
    p, d = ball(n, radius, rng)
    r = np.linalg.norm(p, axis=1) + 1e-9
    if s.get("skin"):
        keep = r > s["skin"] * radius
        p, r = p[keep], r[keep]
    u = p / r[:, None]
    S = np.exp(s["spiky"] * direction_noise(u, s["wave"], s["seed"] + 1) + s["fine"] * direction_noise(u, 0.25, s["seed"] + 2))
    push = np.array(s.get("push", (0, 0, 0)), float)
    if push.any():
        S *= np.exp(0.9 * (u @ push) / np.linalg.norm(push))
    S /= S.mean()
    S = 2.3 * np.tanh(S / 2.3)                                             # no run-away drops
    v = u * (S * (r / radius) ** s["alpha"] * s["V"])[:, None] * np.array([1, 1, s.get("flat", 1.0)])
    v += s["A"] * vector_noise(p, radius * s["nw"], s["seed"] + 3) + push * ((0.08 + 0.92 * r / radius) * (0.45 + 0.55 * (u @ push) / max(np.linalg.norm(push), 1e-9)))[:, None]
    L, t, out = Liquid(p, v, d), 0.0, []
    shaken = 0
    for tk in TIMES:
        while t < tk - 1e-9:
            dt = min(0.004, tk - t)
            late = smoothstep(0.18, 0.60, t)                               # strings hold at first, then pinch off into drops
            L.step(dt, stiff=0.02 + 0.012 * late, near=0.04 + 0.020 * late, visc=s["visc"] * (1 - 0.80 * late), drag=1.9, accel=(0, -0.10, 0))
            t += dt
            if t > 0.24 + 0.10 * shaken and shaken < 3:                    # tiny ripples along the strings: where they will break
                L.v += s.get("ripple", 0.034) * vector_noise(L.x, 0.016, s["seed"] + 9 + shaken, 1)
                shaken += 1
        out.append(L.x[:, :2].copy())
    return out, d


def thickness(xy, zoom, d, blur):
    """Liquid depth at every sample of the picture, in final pixels."""
    px, py = (xy[:, 0] * zoom + 0.5) * W - 0.5, (0.5 - xy[:, 1] * zoom) * W - 0.5
    ok = (px > 1) & (py > 1) & (px < W - 2) & (py < W - 2)
    px, py = px[ok], py[ok]
    i, j = np.floor(px).astype(int), np.floor(py).astype(int)
    a, b = px - i, py - j
    img = np.zeros(W * W)
    for di, wi in ((0, 1 - a), (1, a)):
        for dj, wj in ((0, 1 - b), (1, b)):
            img += np.bincount((j + dj) * W + i + di, wi * wj, W * W)
    return ndi.gaussian_filter(img.reshape(W, W) * (d * zoom * CELL) ** 3 * SS * SS, blur * SS).astype(np.float32)


def draw(T, cut):
    """Thickness picture to one R G B A frame."""
    c = (np.arange(W) + 0.5) / W
    e = np.minimum(c, 1 - c)
    T = T * np.minimum(smoothstep(0.030, 0.085, e)[:, None], smoothstep(0.030, 0.085, e)[None, :])   # strings run thin before the border
    m = T > cut
    # whole drops that come near the border are left out: nothing is ever cut in half
    lab, n = ndi.label(m)
    if n:
        e = int(W * 0.035)
        edge = np.ones_like(m)
        edge[e:-e, e:-e] = False
        bad = np.unique(lab[edge & m])
        if len(bad):
            m &= ~np.isin(lab, bad)
    T = np.where(ndi.binary_dilation(m, iterations=6), T, 0)
    a = smoothstep(cut * 0.80, cut * 1.25, T) * ndi.binary_dilation(m, iterations=2)
    dist = ndi.distance_transform_edt(m) / SS                              # pixels from the edge
    dome = np.sqrt(np.clip(1 - (1 - np.clip(dist / 3.6, 0, 1)) ** 2, 0, 1))  # round lip along every edge
    body = np.clip(T / 9.0, 0, 1) ** 0.6
    h = ndi.gaussian_filter((0.52 * dome + 0.48 * body) * m, 0.55 * SS)
    r = 1 - np.exp(-T / 4.5)
    A = down(a, SS)
    q = down(np.stack([r * a, h * a], -1), SS) / np.maximum(A, 1e-4)[..., None]
    q = bleed(q, A, keep=0.25, reach=10)
    return np.stack([q[..., 0], np.zeros_like(A), q[..., 1], A], -1).astype(np.float32)


def preview(frames, bg, light=(-0.45, 0.65, 0.62)):
    """What the engine can make of it: dark red absorption by thickness, normal from height, one hard highlight."""
    out = []
    L = np.array(light) / np.linalg.norm(light)
    H = L + np.array([0, 0, 1])
    H /= np.linalg.norm(H)
    for f in frames:
        r, b, a = f[..., 0], f[..., 2], f[..., 3:4]
        gy, gx = np.gradient(b)
        n = np.stack([-gx * 3.2, gy * 3.2, np.ones_like(b)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        t = -np.log(np.clip(1 - r, 0.01, 1)) * 4.5
        body = np.stack([0.46 * np.exp(-t / 10) + 0.02, 0.030 * np.exp(-t / 3), 0.022 * np.exp(-t / 3)], -1)
        dif = 0.35 + 0.9 * np.clip(n @ L, 0, 1)
        spec = np.clip(n @ H, 0, 1) ** 70 * 1.3
        c = body * dif[..., None] + spec[..., None]
        out.append(srgb(c * a + np.array(bg) * (1 - a)))
    return np.concatenate(out, 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=80000)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    pick = [int(i) for i in a.only.split(",")] if a.only else range(4)
    frames, t0 = [], time.time()
    for i in pick:
        xy, d = simulate(ROWS[i], a.n)
        # fit: the web itself fills the cell, only the furthest few drops are lost
        reach = np.percentile(np.abs(xy[-1]).max(1), ROWS[i].get("fit", 90))
        zoom = 0.40 / reach
        for k, p in enumerate(xy):
            z = zoom * (1.0 + 0.10 * (1 - k / 7))
            frames.append(draw(thickness(p, z, d, 0.95), 0.34 + 0.10 * (k / 7) ** 2))
        print(f"row {i}: zoom {zoom:.2f}, {time.time() - t0:.0f} s, alpha at the border {check_margins(frames[-8:]):.3f}")
    page = np.concatenate([np.concatenate([preview(frames[8 * r:8 * r + 8], bg) for bg in (GREY,)], 1) for r in range(len(frames) // 8)], 0)
    page2 = np.concatenate([preview(frames[8 * r:8 * r + 8], SAND) for r in range(len(frames) // 8)], 0)
    tag = "_wip" if a.only else ""
    Image.fromarray((np.concatenate([page, page2], 0) * 255).astype(np.uint8)).save(f"{SHOTS}/blood_splash{tag}_sheet.jpg", quality=93)
    if not a.only:
        at = pack(frames, 8, 4)
        Image.fromarray((np.concatenate([at[..., 0], at[..., 2], at[..., 3]], 0) * 255).astype(np.uint8)).save(f"{SHOTS}/blood_splash_channels.png")
        print(save_png(at, "blood_splash.png"))
