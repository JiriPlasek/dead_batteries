"""scorch.png: four burnt marks on the ground from above, 2 x 2 cells of 512 px.  R (= G = B) darkness, A opacity.
0 round blast  1 blast to one side (+X)  2 burnt fuel patch  3 small sharp star

Soot is sprayed as millions of single specks: every ray is a bundle of flight directions with its own reach, so streaks, grain and the
ragged soft edge come from the same thing. Below that lies a charred patch that follows the ground noise.

    python scorch.py [--only 0,2]"""
import argparse

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from blood_decals import drops, sizes
from fxlib import GREY, SAND, SHOTS, bleed, check_margins, down, noise2, pack, save_png, smoothstep, srgb

CELL, SS = 512, 2
W = CELL * SS


def spray(rng, seed, n, rays, reach, width, sub=26, fine=0.004, bias=0.0, uneven=0.45, curl=0.012, fall=1.6, near=1.1, start=0.0, at=0.0, body=0.45):
    """Soot density picture. A ray is a bundle of `sub` thin straight streaks with their own reach, so its tip is feathered.
    reach in parts of the half cell, width = angle of a bundle, bias > 0 throws to +X, body = share of soot between the rays."""
    th = rng.uniform(-np.pi, np.pi, rays)
    s = rng.lognormal(0, 0.60, rays) * np.exp(bias * np.cos(th))
    L = reach * np.exp(uneven * rng.normal(0, 1, rays)) * np.exp(0.50 * bias * (np.cos(th) - 0.4))
    w = width * rng.lognormal(0, 0.5, rays)
    # the streaks inside each bundle
    t2 = (th[:, None] + w[:, None] * rng.standard_normal((rays, sub))).ravel()
    s2 = (s[:, None] * rng.lognormal(0, 0.7, (rays, sub))).ravel()
    q = np.exp(-0.5 * ((t2 - np.repeat(th, sub)) / np.repeat(w, sub)) ** 2)
    L2 = np.repeat(L, sub) * (0.45 + 0.55 * q) * np.exp(0.22 * rng.standard_normal(rays * sub))
    k = rng.choice(rays * sub, n, p=s2 / s2.sum())
    r = start + (L2[k] - start) * (1 - (1 - rng.random(n)) ** (1 / fall)) ** near
    a = t2[k] + fine * (0.7 + 2.2 * r) * rng.standard_normal(n)               # softer further out
    loose = rng.random(n) < body                                            # soot that is not in any ray
    a = np.where(loose, rng.vonmises(0, bias * 0.7, n) if bias else rng.uniform(-np.pi, np.pi, n), a)
    r = np.where(loose, reach * 0.62 * np.exp(0.32 * bias * (np.cos(a) - 0.4)) * np.abs(rng.normal(0, 0.62, n)), r)
    x, y = r * np.cos(a), r * np.sin(a)
    f = [noise2((256, 256), 5, seed + 3 + q, 2) for q in range(2)]
    c = [(y * 0.5 + 0.5) * 255, (x * 0.5 + 0.5) * 255]
    fx, fy = [ndi.map_coordinates(g, c, order=1, mode="nearest") for g in f]
    x, y = x + curl * (1 + 2 * loose) * r * fx + at, y + curl * (1 + 2 * loose) * r * fy
    px, py = np.floor((x * 0.5 + 0.5) * W).astype(int), np.floor((y * 0.5 + 0.5) * W).astype(int)
    ok = (px >= 0) & (py >= 0) & (px < W) & (py < W)
    return np.bincount(py[ok] * W + px[ok], minlength=W * W).reshape(W, W).astype(np.float32) / (n / W ** 2)


def mark(seed, n=5_000_000, base=0.5, base_r=0.42, base_soft=0.34, base_rag=0.40, ash=0.0, ash_r=0.18, gain=1.0, specks=160, shift=0.0, stretch=1.0, **kw):
    rng = np.random.default_rng(seed)
    c = (np.arange(W) + 0.5) / W * 2 - 1
    X, Y = np.meshgrid(c, c)
    r = np.hypot((X - shift) / stretch, Y)
    big, mid, fine, grain = [noise2((W, W), k, seed + 10 + k, o) for k, o in ((4, 4), (14, 5), (60, 4), (330, 2))]
    soot = np.zeros((W, W), np.float32)
    parts = kw.pop("sprays")
    for q, p in enumerate(parts):
        p = dict(p)
        amount, share, blur = p.pop("amount"), p.pop("share", 1.0), p.pop("blur", 0.75)
        soot += amount * ndi.gaussian_filter(spray(rng, seed + 50 * q, int(n * share), **p), blur * SS)
    char = smoothstep(base_r + base_soft, base_r - base_soft, r + base_rag * (0.30 * big + 0.16 * mid + 0.06 * fine)) * base
    # soot sticks to grains and lies in the hollows
    d = (soot + 2.6 * char) * np.exp(0.36 * fine + 0.24 * grain + 0.42 * mid) * gain
    # the middle is blown clean or burnt to pale ash
    pale = ash * smoothstep(ash_r * 1.9, 0.0, r + 0.55 * ash_r * (0.55 * big + 0.60 * mid + 0.35 * fine)) if ash else 0.0
    T, wet = np.zeros((W, W)), np.zeros((W, W))
    m = specks
    a = rng.uniform(-np.pi, np.pi, m)
    keep = rng.random(m) < np.exp(1.2 * kw.get("bias", 0) * (np.cos(a) - 1))
    q = 256 * (0.30 + 0.57 * rng.random(m) ** 1.2)
    x, y = 256 + 256 * shift + q * np.cos(a), 256 + q * np.sin(a)
    drops(T, wet, rng, x[keep], y[keep], sizes(rng, m, 0.45, 2.2, 2.6)[keep], a[keep], 1.2 + 2.2 * rng.random(keep.sum()), 1 + 4 * rng.random(keep.sum()) ** 2)
    spots = ndi.gaussian_filter(smoothstep(0.36, 0.70, wet).astype(np.float32), 0.75 * SS) * np.clip(0.75 + 0.5 * grain, 0.2, 1)
    e = np.minimum((c + 1) / 2, 1 - (c + 1) / 2)
    fade = np.minimum(smoothstep(0.035, 0.13, e)[:, None], smoothstep(0.035, 0.13, e)[None, :])
    d = d * fade
    A = 1 - np.exp(-1.25 * d)
    A = 1 - (1 - A) * (1 - spots * fade)
    A = smoothstep(0.035, 1.0, A) ** 0.85                                   # no veil of single specks over the whole cell
    R = np.clip(1 - np.exp(-0.80 * d) + 0.65 * spots, 0, 1)
    R = R * (1 - pale) + pale * np.clip(0.20 + 0.16 * mid + 0.12 * fine + 0.10 * grain, 0.02, 0.6)
    A2, R2 = down(A.astype(np.float32), SS), down((R * A).astype(np.float32), SS)
    R2 = R2 / np.maximum(A2, 1e-3)
    R2 = bleed(R2[..., None], A2, keep=0.10, reach=20)[..., 0]
    return np.stack([R2, R2, R2, A2], -1).astype(np.float32)


MARKS = [
    dict(seed=5, base=0.55, base_r=0.30, base_soft=0.30, ash=0.80, ash_r=0.17,
         sprays=[dict(amount=0.62, rays=64, reach=0.60, width=0.050, uneven=0.24),
                 dict(amount=0.10, rays=34, reach=0.86, width=0.010, sub=8, fine=0.0025, near=0.8, uneven=0.12, body=0.1, share=0.4, blur=0.5)]),
    dict(seed=16, base=0.62, base_r=0.20, base_soft=0.24, shift=-0.27, stretch=1.25, ash=0.7, ash_r=0.12,
         sprays=[dict(amount=0.62, rays=70, reach=0.52, width=0.045, uneven=0.24, bias=1.25, at=-0.27, body=0.36),
                 dict(amount=0.09, rays=34, reach=0.70, width=0.010, sub=8, fine=0.0025, near=0.8, uneven=0.12, body=0.1, bias=1.5, at=-0.27, share=0.4, blur=0.5)]),
    dict(seed=27, base=1.05, base_r=0.46, base_soft=0.20, base_rag=0.72, ash=0.95, ash_r=0.30, specks=60,
         sprays=[dict(amount=0.42, rays=90, reach=0.62, width=0.09, uneven=0.20, curl=0.05, fine=0.02, body=0.7)]),
    dict(seed=38, base=0.35, base_r=0.13, base_soft=0.14, ash=0.85, ash_r=0.10, specks=260,
         sprays=[dict(amount=0.30, rays=44, reach=0.48, width=0.034, uneven=0.40, body=0.25),
                 dict(amount=0.15, rays=30, reach=0.80, width=0.011, sub=9, fine=0.0028, near=0.85, uneven=0.20, body=0.05, share=0.5, blur=0.5)]),
]


def preview(frames, bg):
    out = []
    for f in frames:
        r, a = f[..., :1], f[..., 3:]
        col = np.array([0.16, 0.135, 0.11]) * (1 - r) ** 1.5 + np.array([0.010, 0.008, 0.007])
        out.append(srgb(col * a + np.array(bg) * (1 - a)))
    return np.concatenate(out, 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    o = ap.parse_args()
    fr = [mark(**MARKS[int(i)]) for i in (o.only.split(",") if o.only else range(4))]
    print(f"alpha at the border {check_margins(fr):.3f}")
    page = np.concatenate([preview(fr, GREY), preview(fr, SAND), np.concatenate([np.repeat(f[..., :1], 3, -1) for f in fr], 1), np.concatenate([np.repeat(f[..., 3:], 3, -1) for f in fr], 1)], 0)
    Image.fromarray((np.clip(page, 0, 1) * 255).astype(np.uint8)).save(f"{SHOTS}/scorch{'_wip' if o.only else ''}_sheet.jpg", quality=93)
    if not o.only:
        print(save_png(pack(fr, 2, 2), "scorch.png"))
