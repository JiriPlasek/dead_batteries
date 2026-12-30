"""blood_decals.png: eight stains on the ground, seen from above, 4 x 2 cells of 512 px.
0 round splat  1 streak spray to the right  2 drips  3 smear  4 pool  5, 6 splats with satellites  7 fine speckle

Splats and spray are simulated: liquid (liquid.py) really falls on a rough floor, the stain is every place it has wetted. The pool is a
thin film creeping over uneven ground. Drips, smear and speckle are drawn from measured looking rules (tails, spines, bristles).
R thickness, G 0, B surface height (for normals), A opacity with crisp ragged edges.

    python blood_decals.py [--only 0,4] [--n 60000]"""
import argparse
import os
import time

import numba as nb
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from blood_splash import ball, preview, vector_noise
from fxlib import CACHE, GREY, SAND, SHOTS, bleed, check_margins, down, noise2, pack, save_png, smoothstep
from liquid import Liquid

CELL, SS = 512, 2
W = CELL * SS


# ---------------------------------------------------------------- simulated impacts

def blob(seed, n, a, vel, at=(0, 0), lumpy=0.35, spin=0.5, height=1.15, stretch=(1, 1, 1), d=None):
    """One falling blob: positions and velocities. Give d (particle spacing) or n."""
    rng = np.random.default_rng(seed)
    if d:
        n = 4 / 3 * np.pi * (a / d) ** 3
    p, d = ball(n, a, rng)
    p = p + 0.5 * lumpy * a * vector_noise(p, a * 2.2, seed + 1, 2, 0.5)
    p *= np.array(stretch)
    v = np.array(vel, float) + spin * vector_noise(p, a * 1.6, seed + 2, 2)
    p[:, 1] += height * a - min(0.0, float((p[:, 1] + height * a).min()))
    p[:, 0] += at[0]
    p[:, 2] += at[1]
    return p, v, d


def land(p, v, d, seed, T=0.34, dt=0.002, grav=14.0, fric=0.05, rough=0.8, visc=0.02, stiff=0.02, near=0.04, box=None):
    """Let it hit the floor y = 0. Returns every spot touched, per recorded moment, and what lies there in the end."""
    box = box or ((-0.75, -0.01, -0.75), (0.75, 0.22, 0.75))
    L = Liquid(p, v, d, box=box)
    fr = noise2((512, 512), 52, seed + 5, 4)
    spots, t, k = [], 0.0, 0
    ext = box[1][0] - box[0][0]
    while t < T:
        L.step(dt, stiff=stiff, near=near, visc=visc, accel=(0, -grav, 0))
        x, vv = L.x, L.v
        low = x[:, 1] < 0.7 * d
        x[low, 1] = 0.7 * d
        vv[low, 1] = np.maximum(vv[low, 1], 0) * 0.2
        i = np.clip(((x[low, 0] - box[0][0]) / ext * 512).astype(int), 0, 511)
        j = np.clip(((x[low, 2] - box[0][2]) / ext * 512).astype(int), 0, 511)
        vv[low] *= np.clip(1 - fric * (1 + rough * fr[j, i]), 0.3, 1)[:, None]
        out = (np.abs(x[:, 0] - 0.5 * (box[0][0] + box[1][0])) > 0.49 * ext) | (np.abs(x[:, 2]) > 0.49 * ext)
        vv[out] = 0                                                         # gone too far: stays there, never seen
        t, k = t + dt, k + 1
        m = x[:, 1] < 2.2 * d
        spots.append(np.concatenate([x[m][:, [0, 2]], L.v[m][:, [0, 2]] * dt], 1).astype(np.float32))      # place and last move
    return spots, L.x[:, [0, 2]].astype(np.float32)


def frame_of(spots, fill, q=97.0):
    """Centre and width of a square view in which the wetted area takes up `fill` of the picture."""
    p = np.unique(np.round(np.concatenate(spots[::3])[:, :2] * 300).astype(int), axis=0) / 300.0
    c = np.array([(np.percentile(p[:, i], 100 - q) + np.percentile(p[:, i], q)) / 2 for i in (0, 1)])
    r = np.percentile(np.abs(p - c).max(1), q)
    return c, 2 * r / fill


def count(p, c, width):
    q = np.floor(((p - c) / width + 0.5) * W).astype(int)
    q = q[(q >= 0).all(1) & (q < W).all(1)]
    return np.bincount(q[:, 1] * W + q[:, 0], minlength=W * W).reshape(W, W).astype(np.float32)


def picture(spots, rest, d, c, width):
    """Wetted film and remaining liquid in final pixels of depth."""
    vol = (d / width * CELL) ** 3 * SS * SS
    film = np.zeros((W, W), np.float32)
    for s in spots:
        far = float(np.percentile(np.abs(s[:, 2:]), 99.5)) if len(s) else 0.0
        k = int(np.clip(far / width * W / 3, 1, 8))                          # fast ones are drawn as short lines, not dots
        film = np.maximum(film, ndi.uniform_filter(sum(count(s[:, :2] - s[:, 2:] * j / k, c, width) for j in range(k)), 5))
    return film * vol, count(rest, c, width) * vol


# ---------------------------------------------------------------- from thickness to channels

def inside_blur(T, m, s):
    return ndi.gaussian_filter(T * m, s) / np.maximum(ndi.gaussian_filter(m.astype(np.float32), s), 1e-3)


def finish(T, wet, seed, cut=0.5, tref=None, top=0.82, rim=0.35, grit=0.10, mottle=0.12, level=0.75, bumps=1.0, keep_edges=False):
    """T liquid depth, wet = coverage field that is cut at `cut`. Both W x W. Without tref the thick parts are levelled to R = top."""
    c = (np.arange(W) + 0.5) / W
    e = np.minimum(c, 1 - c)
    fade = np.minimum(smoothstep(0.035, 0.085, e)[:, None], smoothstep(0.035, 0.085, e)[None, :])
    fine, mid = noise2((W, W), 150, seed + 90, 3), noise2((W, W), 34, seed + 91, 4)
    wet = wet * fade * np.exp(grit * fine + 0.6 * grit * mid)                # sand grains nibble at the edge
    m = wet > cut
    lab, n = ndi.label(m)
    if n and not keep_edges:                                                 # whole drops near the border go, nothing is cut in half
        k = int(W * 0.04)
        edge = np.ones_like(m)
        edge[k:-k, k:-k] = False
        bad = np.unique(lab[edge & m])
        size = np.bincount(lab.ravel())
        bad = [b for b in bad if b and size[b] < 0.02 * W * W]
        if bad:
            m &= ~np.isin(lab, bad)
    a = smoothstep(cut * 0.82, cut * 1.22, wet) * ndi.binary_dilation(m, iterations=2)
    dist = ndi.distance_transform_edt(m) / SS
    big = np.clip(ndi.gaussian_filter(ndi.maximum_filter(dist, 9), 6) / 9.0, 0, 1)
    body = (1 - level) * inside_blur(T, m, 1.6 * SS) + level * inside_blur(T, m, 7 * SS)
    T2 = body * np.exp(mottle * mid * big) * (1 + rim * big * np.exp(-((dist - 2.2) / 1.8) ** 2)) * (0.55 + 0.45 * np.clip(dist / 2.0, 0, 1))
    if tref is None:
        deep = T2[m & (big > 0.5)]
        tref = float(np.percentile(deep, 88)) / -np.log(1 - top) if deep.size > 500 else 2.2
    r = 1 - np.exp(-T2 / tref)
    dome = np.sqrt(np.clip(1 - (1 - np.clip(dist / 4.0, 0, 1)) ** 2, 0, 1))
    h = ndi.gaussian_filter((0.55 * dome + 0.35 * np.clip(r, 0, 1) + bumps * (0.05 * (1 + mid) + 0.02 * fine)) * m, 0.7 * SS)
    A = down(a.astype(np.float32), SS)
    q = down(np.stack([r * a, h * a], -1), SS) / np.maximum(A, 1e-4)[..., None]
    q = bleed(q, A, keep=0.25, reach=14)
    return np.stack([q[..., 0], np.zeros_like(A), q[..., 1], A], -1).astype(np.float32)


# ---------------------------------------------------------------- drawn drops

@nb.njit(cache=True, fastmath=True)
def _drops(T, wet, D, spines):
    """D rows: x, y, radius, direction, stretch, tail length (in radii), phase, first spine, spine count. All in picture samples."""
    n = T.shape[0]
    for k in range(D.shape[0]):
        x, y, r, ang, el, tail, ph = D[k, 0], D[k, 1], D[k, 2], D[k, 3], D[k, 4], D[k, 5], D[k, 6]
        s0, sn = int(D[k, 7]), int(D[k, 8])
        reach = r * (el + tail + 1.8) + 3
        ca, sa = np.cos(ang), np.sin(ang)
        end = el * r + tail * r
        for j in range(max(0, int(y - reach)), min(n, int(y + reach) + 1)):
            for i in range(max(0, int(x - reach)), min(n, int(x + reach) + 1)):
                dx, dy = i - x, j - y
                u, v = ca * dx + sa * dy, -sa * dx + ca * dy
                q = np.sqrt((u / (el * r)) ** 2 + (v / r) ** 2)
                th = np.arctan2(v, u / el)
                R = 1 + 0.045 * np.sin(3 * th + ph) + 0.035 * np.sin(5 * th + 2.1 * ph) + 0.025 * np.sin(8 * th + 3.7 * ph)
                for m in range(s0, s0 + sn):
                    dt = (th - spines[m, 0] + np.pi) % (2 * np.pi) - np.pi
                    R += spines[m, 1] * np.exp(-(dt * max(q, 1.0) / spines[m, 2]) ** 2)
                q /= R
                f = 1 - 0.5 * q
                t = 0.36 * r / 2 * np.sqrt(max(0.0, 1 - q * q * 0.9)) if q < 1.05 else 0.0
                if tail > 0 and 0 < u < end:
                    w = r * 0.80 * (1 - u / end) ** 1.15 + 0.35
                    g = 1 - 0.5 * abs(v) / w
                    if g > f:
                        f = g
                        t = max(t, 0.10 * w * max(0.0, 1 - (v / w) ** 2))
                if f > wet[j, i]:
                    wet[j, i] = f
                if t > T[j, i]:
                    T[j, i] = t


def drops(T, wet, rng, x, y, r, ang=0.0, el=1.0, tail=0.0, spiny=0.0):
    """Drops as stains: round ones with little spines, slanting ones as ellipses with a tail in the direction they flew. Final pixels."""
    n = len(x)
    ang, el, tail, spiny = [np.broadcast_to(np.asarray(q, float), n) for q in (ang, el, tail, spiny)]
    rows, spines = np.zeros((n, 9)), []
    for k in range(n):
        ns = int(rng.poisson(7 + 0.7 * r[k])) if spiny[k] > 0 and r[k] > 3 else 0
        rows[k] = (x[k] * SS, y[k] * SS, r[k] * SS, ang[k], el[k], tail[k], rng.uniform(0, 6.28), len(spines), ns)
        for _ in range(ns):
            spines.append((rng.uniform(-np.pi, np.pi), spiny[k] * rng.exponential(0.22), rng.uniform(0.05, 0.13)))
    _drops(T, wet, rows, np.array(spines) if spines else np.zeros((1, 3)))


def sizes(rng, n, lo, hi, power):
    """Many small ones, few big ones: radius with density r^-power."""
    e = 1 - power
    return (lo ** e + rng.random(n) * (hi ** e - lo ** e)) ** (1 / e)


# ---------------------------------------------------------------- the eight stains

def splat(seed, n, fill, a=0.05, T=0.34, extra=0, **kw):
    bk = {k: kw.pop(k) for k in ("lumpy", "spin", "stretch", "height") if k in kw}
    p, v, d = blob(seed, n, a, kw.pop("vel"), **bk)
    spots, rest = land(p, v, d, seed, T=T, **kw)
    c, width = frame_of(spots, fill)
    return simulated(spots, rest, d, c, width)


def simulated(spots, rest, d, c, width):
    film, rest = picture(spots, rest, d, c, width)
    f, r = ndi.gaussian_filter(film, 0.65 * SS), ndi.gaussian_filter(rest, 0.9 * SS)
    print(f"    view {width:.2f} around {np.round(c, 2)}, thickest {r.max():.1f}")
    return r + 0.6 * np.minimum(f, 1.0), f + 0.5 * r


def round_splat(n):
    T, wet = splat(3, n, 0.84, vel=(0, -6, 0), fric=0.10)
    return finish(T, wet, 3, cut=0.27)


def satellites(f, seed, n, r0, r1, lo=1.0, hi=7.0, power=2.4, at=(256, 256)):
    """Extra drops thrown out around a splat, merged into a finished frame."""
    rng = np.random.default_rng(seed)
    a = rng.uniform(-np.pi, np.pi, n)
    a += 0.5 * np.sin(2 * a + seed)                                         # not the same everywhere
    d = r0 + (r1 - r0) * rng.random(n) ** 1.3
    x, y = at[0] + d * np.cos(a), at[1] + d * np.sin(a)
    T, wet = np.zeros((W, W)), np.zeros((W, W))
    drops(T, wet, rng, x, y, sizes(rng, n, lo, hi, power), a + rng.normal(0, 0.1, n), 1 + 1.6 * rng.random(n) ** 2, 3.0 * rng.random(n) ** 3)
    g = finish(T, wet, seed, cut=0.5, grit=0.05, tref=2.2)
    return union(f, g)


def union(f, g):
    A = 1 - (1 - f[..., 3]) * (1 - g[..., 3])
    w = g[..., 3] * (1 - f[..., 3])
    out = f + (g - f) * (w / np.maximum(A, 1e-3))[..., None]
    out[..., 3] = A
    return out


def spray(n):
    """A handful of drops of all sizes thrown flat to the right. They land one after the other and tear into streaks."""
    rng = np.random.default_rng(8)
    d = 0.00125
    P, V = [], []
    for k in range(64):
        a = float(sizes(rng, 1, 0.0032, 0.0135, 2.2)[0]) if k > 3 else (0.0165, 0.0145, 0.012, 0.012)[k]
        far = rng.random() ** 0.75 if k > 3 else 0.16 * k
        yaw = rng.normal(0, 0.20) if k > 3 else (0.05, -0.12, 0.13, -0.03)[k]
        sp = rng.uniform(3.4, 5.2)
        vel = (sp * np.cos(yaw), -sp * rng.uniform(0.30, 0.55), sp * np.sin(yaw))
        x0 = -0.46 + 0.74 * far
        p, v, d = blob(800 + k, 0, a, vel, at=(x0, np.tan(yaw) * (x0 + 0.62)), lumpy=0.9, spin=0.7, height=1.3, d=d)
        P.append(p)
        V.append(v)
    p, v = np.concatenate(P), np.concatenate(V)
    print(f"    {len(p)} particles")
    spots, rest = land(p, v, d, 8, T=0.30, fric=0.075, visc=0.006, box=((-0.75, -0.01, -0.75), (0.75, 0.07, 0.75)))
    c, width = frame_of(spots, 0.84)
    T, wet = simulated(spots, rest, d, c, width)
    f = finish(T, wet, 8, cut=0.27)
    m = 420
    x = 40 + 440 * rng.random(m) ** 0.75
    yaw = rng.normal(0, 0.20, m)
    y = 256 + np.tan(yaw) * (x + 60)
    T, wet = np.zeros((W, W)), np.zeros((W, W))
    drops(T, wet, rng, x, y, sizes(rng, m, 0.7, 5.5, 2.5), yaw, 1.4 + 3.0 * rng.random(m), 1 + 5 * rng.random(m) ** 2)
    return union(f, finish(T, wet, 9, cut=0.5, grit=0.05, tref=2.2))


def drips(n):
    """Drops that fell straight down from something carried along: round, with little spines."""
    rng = np.random.default_rng(21)
    d = 0.00150
    P, V, at = [], [], []
    for k in range(200):
        if len(at) == 15:
            break
        s = rng.random()
        a = float(sizes(rng, 1, 0.0060, 0.0225, 1.6)[0])
        x, z = -0.40 + 0.80 * s, 0.14 * np.sin(4.6 * s + 0.6) + rng.normal(0, 0.085)
        if any(np.hypot(x - q[0], z - q[1]) < 3.6 * (a + q[2]) for q in at) and rng.random() < 0.94:
            continue
        at.append((x, z, a))
        p, v, d = blob(900 + k, 0, a, (rng.uniform(0.1, 0.5), -rng.uniform(1.9, 2.7), rng.normal(0, 0.12)), at=(x, z), lumpy=0.30, spin=0.35, d=d)
        P.append(p)
        V.append(v)
    p, v = np.concatenate(P), np.concatenate(V)
    print(f"    {len(p)} particles")
    spots, rest = land(p, v, d, 21, T=0.30, fric=0.055, visc=0.012, box=((-0.75, -0.01, -0.75), (0.75, 0.10, 0.75)))
    c, width = frame_of(spots, 0.86)
    T, wet = simulated(spots, rest, d, c, width)
    f = finish(T, wet, 21, cut=0.27)
    m = 170
    s = rng.random(m)
    x = (np.array([-0.40 + 0.80 * q for q in s]) - c[0]) / width * CELL + 256
    y = (0.14 * np.sin(4.6 * s + 0.6) + rng.normal(0, 0.085, m) - c[1]) / width * CELL + 256
    T, wet = np.zeros((W, W)), np.zeros((W, W))
    r = sizes(rng, m, 0.8, 6.5, 2.3)
    drops(T, wet, rng, x, y, r, rng.uniform(-3, 3, m), 1 + 0.35 * rng.random(m) ** 2, 0, 1.0)
    return union(f, finish(T, wet, 22, cut=0.5, grit=0.05, tref=2.2))


def smear(n):
    """Something heavy and wet was dragged to the right and lifted: a thick start, bristle lines, dry-brush end."""
    x = (np.arange(W) + 0.5) / W
    X, Y = np.meshgrid(x, x)
    T, wet = np.zeros((W, W), np.float32), np.zeros((W, W), np.float32)
    ground = noise2((W, W), 60, 311, 4)
    for k, (x0, x1, y0, bend, tilt, half, load) in enumerate(((0.10, 0.93, 0.45, 0.075, 0.02, 0.145, 1.0), (0.30, 0.86, 0.655, 0.035, 0.03, 0.020, 0.80), (0.17, 0.52, 0.275, 0.02, 0.03, 0.012, 0.75))):
        s = (X - x0) / (x1 - x0)
        yc = y0 + bend * np.sin(2.6 * s) + tilt * s
        width = half * (0.86 + 0.16 * np.sin(5 * s + k) + 0.05 * noise2((W, W), (3, 5), 320 + k, 2))
        v = (Y - yc) / width
        # lines along the way: noise that is long in s and fine in v, wandering a little
        vi, si = np.clip((v * 0.5 + 0.5 + 0.012 * np.sin(9 * s)) * 900 + 60, 0, 1019), np.clip(s * 900 + 60, 0, 1019)
        lines = noise2((1020, 1020), (30, 3), 330 + k, 4, 0.75)
        lines = ndi.map_coordinates(lines, [vi, si], order=1)
        torn = 0.030 + half * (0.50 * np.abs(v) ** 2.6 + 0.55 * noise2((W, W), 9, 340 + k, 4)) + 0.05 * lines * half / 0.145
        start = smoothstep(-0.012, 0.030, s - torn)
        l = load * (1.12 - 1.02 * np.clip(s, 0, 1) ** 1.25)
        edge = np.clip(1.25 - np.abs(v) ** 5, 0, 1)
        q = (l + 0.42 * lines * (0.35 + np.clip(s, 0, 1)) + 0.16 * ground * (0.4 + np.clip(s, 0, 1))) * edge * start
        ridge = np.exp(-((np.abs(v) - 0.93) / 0.07) ** 2) * 0.9 + 1.3 * np.exp(-((s - torn - 0.03) / 0.06) ** 2)
        t = np.clip(q - 0.30, 0, 1.2) * (2.6 + 1.5 * lines + 2.6 * ridge) * (1.25 - 0.8 * np.clip(s, 0, 1))
        wet = np.maximum(wet, q)
        T = np.maximum(T, t)
    f = finish(T, np.clip(wet, 0, 2), 31, cut=0.40, grit=0.22, level=0.15, mottle=0.10, rim=0.15, tref=2.6)
    rng = np.random.default_rng(33)
    m = 90
    px, py = rng.uniform(40, 470, m), 245 + rng.normal(0, 95, m)
    T, wet = np.zeros((W, W)), np.zeros((W, W))
    drops(T, wet, rng, px, py, sizes(rng, m, 0.8, 5.0, 2.4), rng.normal(0, 0.5, m), 1 + 1.5 * rng.random(m) ** 2, 2 * rng.random(m) ** 2, 1.0)
    return union(f, finish(T, wet, 34, cut=0.5, grit=0.05, tref=2.2))


@nb.njit(cache=True, fastmath=True, parallel=True)
def _creep(h, b, hold, src, steps, rate, k):
    """Thin film on uneven ground. A dry place is only wetted when the film next to it is deep enough for that spot; a dent in the front
    (many wet neighbours) is easier than a bump, like surface tension wants it."""
    n = h.shape[0]
    new = h.copy()
    need = np.zeros_like(h)
    for t in range(steps):
        r = rate if t < steps * 0.70 else 0.0
        for j in nb.prange(1, n - 1):
            for i in range(1, n - 1):
                c = 0
                if h[j, i] <= 0:
                    for dj in (-1, 0, 1):
                        for di in (-1, 0, 1):
                            c += h[j + dj, i + di] > 0
                need[j, i] = hold[j, i] * max(1.30 - 0.10 * c, 0.4) if h[j, i] <= 0 else 0.0
        for j in nb.prange(1, n - 1):
            for i in range(1, n - 1):
                me, H = h[j, i], h[j, i] + b[j, i]
                q = r * src[j, i]
                for e in range(4):
                    jj, ii = j + (e == 0) - (e == 1), i + (e == 2) - (e == 3)
                    if jj < 1 or ii < 1 or jj > n - 2 or ii > n - 2:
                        continue
                    he = h[jj, ii]
                    d = he + b[jj, ii] - H
                    if d > 0:
                        if he > need[j, i] and he > 0:
                            q += k * min(he, 1.5) * d
                    elif me > need[jj, ii] and me > 0:
                        q += k * min(me, 1.5) * d
                new[j, i] = max(me + q, 0.0)
        h, new = new, h
    return h


def pool(n):
    N = 384
    b = 1.05 * noise2((N, N), 6, 48, 2) + 0.42 * noise2((N, N), 14, 42, 2)
    y, x = np.mgrid[0:N, 0:N] / N
    b = (b + 0.55 * (0.5 - x) + 0.30 * (0.5 - y)).astype(np.float64)         # slopes a little down to the right and to the front
    hold = np.clip(0.72 + 0.10 * noise2((N, N), 70, 43, 3) + 0.22 * noise2((N, N), 14, 44, 2), 0.35, 2).astype(np.float64)
    src = np.zeros((N, N))
    for cx, cy, s, w in ((0.42, 0.44, 0.030, 1.0), (0.54, 0.55, 0.022, 0.5), (0.36, 0.60, 0.016, 0.22)):
        src += w * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * s * s))
    src[src < 0.10 * src.max()] = 0                                          # no tails: any trace of source would count as wet
    src /= src.sum()
    h = (src > 0) * 1.0
    steps = 14000
    h = _creep(h, b, hold, src, steps, N * N * 0.40 / (steps * 0.70), 0.15)
    print(f"    pool covers {(h > 0).mean() * 100:.0f} %, deepest {h.max():.2f}")
    wet = ndi.zoom(ndi.gaussian_filter((h > 0).astype(np.float32), 3.0), W / N, order=1, mode="nearest", grid_mode=True)
    T = np.clip(ndi.zoom(ndi.gaussian_filter(h, 2.0), W / N, order=1, mode="nearest", grid_mode=True), 0, None) * 7.0 + 0.8
    f = finish(T, wet, 41, cut=0.5, grit=0.035, level=0.35, mottle=0.0, bumps=0.12, rim=0.0, top=0.95)
    return satellites(f, 45, 60, 150, 226, 0.9, 5.0, at=(256, 256))


def speckle(n):
    rng = np.random.default_rng(71)
    m = 1500
    ox, oy = 150.0, 330.0                                                   # where it came from: up and to the right it thins out
    a, d = rng.normal(-0.62, 0.62, m), 25 + 330 * rng.random(m) ** 0.72
    x, y = ox + d * np.cos(a) + rng.normal(0, 16, m), oy + d * np.sin(a) + rng.normal(0, 16, m)
    r = np.minimum(sizes(rng, m, 0.62, 9.0, 2.75), 9.0)
    dirs = np.arctan2(y - oy, x - ox) + rng.normal(0, 0.16, m)
    el = 1 + (0.15 + 1.5 * (d / 355)) * rng.random(m)
    tail = np.where(rng.random(m) < 0.35, 3.0 * rng.random(m), 0) * (d / 355)
    T, wet = np.zeros((W, W)), np.zeros((W, W))
    drops(T, wet, rng, x, y, r, dirs, el, tail, 0.5)
    return finish(T, wet, 71, cut=0.5, grit=0.05, tref=2.2)


def medium_a(n):
    T, wet = splat(12, n, 0.70, vel=(-1.0, -6, -0.8), lumpy=0.9, spin=1.5, visc=0.004, fric=0.10)
    return satellites(finish(T, wet, 12, cut=0.27), 13, 260, 90, 226, 0.8, 6.5)


def medium_b(n):
    T, wet = splat(3, n, 0.72, vel=(0, -6, 0), visc=0.005, fric=0.05)
    return satellites(finish(T, wet, 14, cut=0.27), 15, 200, 100, 224, 0.8, 9.0)


ALL = (round_splat, spray, drips, smear, pool, medium_a, medium_b, speckle)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60000)
    ap.add_argument("--only", default="")
    o = ap.parse_args()
    pick = [int(i) for i in o.only.split(",")] if o.only else list(range(8))
    keep = os.path.join(CACHE, "decals")
    os.makedirs(keep, exist_ok=True)
    for i in pick:
        t0 = time.time()
        f = ALL[i](o.n)
        np.save(f"{keep}/{i}.npy", f)
        print(f"{i} {ALL[i].__name__}: {time.time() - t0:.0f} s, alpha at the border {check_margins([f]):.3f}, covers {(f[..., 3] > 0.5).mean() * 100:.0f} %")
    fr = [np.load(f"{keep}/{i}.npy") for i in (range(8) if not o.only else pick)]
    cols = 4 if len(fr) > 4 else len(fr)
    rows = [fr[k:k + cols] for k in range(0, len(fr), cols)]
    page = np.concatenate([np.concatenate([preview(r, bg) for r in rows if len(r) == cols], 0) for bg in (GREY, SAND)], 0)
    tag = "_wip" if o.only else ""
    Image.fromarray((np.clip(page, 0, 1) * 255).astype(np.uint8)).save(f"{SHOTS}/blood_decals{tag}_sheet.jpg", quality=93)
    if not o.only:
        at = pack(fr, 4, 2)
        Image.fromarray((np.concatenate([at[..., 0], at[..., 2], at[..., 3]], 0) * 255).astype(np.uint8)).save(f"{SHOTS}/blood_decals_channels.png")
        print(save_png(at, "blood_decals.png"))
