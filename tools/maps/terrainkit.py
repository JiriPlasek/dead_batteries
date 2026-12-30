"""Shared pieces for the map generators: noise, splines, shaping, erosion, shading and file output.

The table is 448 x 448 m. Heights are sampled every metre: 449 x 449, row = z, column = x, both from -224 to 224.
Godot axes: x east, y up, z south.
"""
import json
import os

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

HALF = 224
N = HALF * 2 + 1
RIM = 16.0  # radius of the quarter pipe that runs around the table

X, Z = np.meshgrid(np.arange(-HALF, HALF + 1, dtype=np.float64), np.arange(-HALF, HALF + 1, dtype=np.float64))


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def noise(cell, seed, shape=(N, N)):
    """Smooth value noise in -1..1 with features about `cell` metres wide."""
    rng = np.random.default_rng(int(seed))
    n = int(np.ceil(max(shape) / cell)) + 4
    g = rng.uniform(-1, 1, (n, n))
    zz, xx = np.meshgrid(np.arange(shape[0]) / cell + 1.0, np.arange(shape[1]) / cell + 1.0, indexing="ij")
    return ndimage.map_coordinates(g, [zz, xx], order=3, mode="reflect") * 1.3


def fbm(cell, octaves, seed, gain=0.5):
    out = np.zeros((N, N))
    amp = 1.0
    tot = 0.0
    for i in range(octaves):
        out += noise(cell / 2 ** i, seed + i * 17) * amp
        tot += amp
        amp *= gain
    return out / tot


def ridged(cell, octaves, seed):
    out = np.zeros((N, N))
    amp = 1.0
    tot = 0.0
    for i in range(octaves):
        out += (1.0 - np.abs(noise(cell / 2 ** i, seed + i * 31))) * amp
        tot += amp
        amp *= 0.5
    return out / tot


class Path:
    """A smooth line through control points (x, z) or (x, y, z)."""

    def __init__(self, pts, step=0.5):
        p = np.asarray(pts, dtype=np.float64)
        q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
        out = []
        for i in range(1, len(q) - 2):
            p0, p1, p2, p3 = q[i - 1], q[i], q[i + 1], q[i + 2]
            n = max(2, int(np.linalg.norm(p2 - p1) / step))
            # Centripetal knots avoid overshoot at uneven spacing.
            t0 = 0.0
            t1 = t0 + np.linalg.norm(p1 - p0) ** 0.5
            t2 = t1 + np.linalg.norm(p2 - p1) ** 0.5
            t3 = t2 + np.linalg.norm(p3 - p2) ** 0.5
            t = np.linspace(t1, t2, n, endpoint=False)[:, None]
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
        out.append(q[-2][None, :])
        self.p = np.vstack(out)
        self.xz = self.p[:, [0, -1]]
        self.y = self.p[:, 1] if p.shape[1] == 3 else None
        seg = np.linalg.norm(np.diff(self.xz, axis=0), axis=1)
        self.s = np.concatenate([[0.0], np.cumsum(seg)])
        self.len = self.s[-1]
        self.tan = np.gradient(self.xz, axis=0)
        self.tan /= np.linalg.norm(self.tan, axis=1)[:, None] + 1e-9
        self.tree = cKDTree(self.xz)

    def field(self, x=None, z=None):
        """Distance, distance along, and side (+1 right of travel) for every grid point."""
        x = X if x is None else x
        z = Z if z is None else z
        d, i = self.tree.query(np.stack([x.ravel(), z.ravel()], axis=1))
        rel = np.stack([x.ravel(), z.ravel()], axis=1) - self.xz[i]
        t = self.tan[i]
        # Project on the local tangent so the field is continuous between samples.
        along = np.sum(rel * t, axis=1)
        at_end = (i == 0) | (i == len(self.s) - 1)
        across = np.abs(rel[:, 0] * -t[:, 1] + rel[:, 1] * t[:, 0])
        dist = np.where(at_end, d, across)
        side = np.sign(rel[:, 0] * -t[:, 1] + rel[:, 1] * t[:, 0])
        s = self.s[i] + np.where(at_end, 0.0, along)
        return dist.reshape(x.shape), s.reshape(x.shape), side.reshape(x.shape), i.reshape(x.shape)

    def at(self, s):
        x = np.interp(s, self.s, self.xz[:, 0])
        z = np.interp(s, self.s, self.xz[:, 1])
        return x, z

    def dir(self, s):
        i = int(np.clip(np.searchsorted(self.s, s), 0, len(self.s) - 1))
        return self.tan[i]


def arc_profile(t, width, depth):
    """0 at t=0 rising to `depth` at t=width along a circular arc (flat at the bottom, steep at the top)."""
    r = (width * width + depth * depth) / (2.0 * depth)
    t = np.clip(t, 0.0, width)
    return r - np.sqrt(np.maximum(r * r - t * t, 0.0))


def box_dist(cx, cz, hx, hz, yaw_deg):
    """Distance from a rotated rectangle, 0 inside."""
    a = np.radians(yaw_deg)
    dx, dz = X - cx, Z - cz
    # Godot yaw: positive turns counter-clockwise seen from above (x towards -z).
    lx = dx * np.cos(a) - dz * np.sin(a)
    lz = dx * np.sin(a) + dz * np.cos(a)
    ox = np.maximum(np.abs(lx) - hx, 0.0)
    oz = np.maximum(np.abs(lz) - hz, 0.0)
    return np.hypot(ox, oz)


def disc_dist(cx, cz, r):
    return np.maximum(np.hypot(X - cx, Z - cz) - r, 0.0)


def flatten(h, dist, level, blend):
    return lerp(level, h, smooth(0.0, blend, dist))


def table_inset():
    """How far inside the foot of the rim every point is (0 at the foot, growing inwards), with rounded corners."""
    half = HALF - RIM
    rc = 32.0
    qx = np.abs(X) - (half - rc)
    qz = np.abs(Z) - (half - rc)
    out = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - rc
    return -out


def sky_view(h, radius=40, dirs=16):
    """How much sky each point sees, 0..1: large scale ambient occlusion."""
    occ = np.zeros_like(h)
    for k in range(dirs):
        a = 2 * np.pi * k / dirs
        best = np.zeros_like(h)
        for r in [1, 2, 3, 5, 8, 12, 18, 26, 36]:
            if r > radius:
                break
            sh = ndimage.shift(h, (-np.sin(a) * r, -np.cos(a) * r), order=1, mode="nearest")
            best = np.maximum(best, (sh - h) / r)
        occ += np.sin(np.arctan(best))
    return np.clip(1.0 - occ / dirs, 0.0, 1.0)


def sun_visibility(h, to_sun, soft=0.05, reach=220):
    """Static terrain shadow for a fixed sun: 1 lit, 0 in shadow, with a soft edge."""
    dx, dy, dz = to_sun
    flat = np.hypot(dx, dz)
    ux, uz, rise = dx / flat, dz / flat, dy / flat
    margin = np.full_like(h, 1e9)
    r = 1.0
    while r < reach:
        sh = ndimage.shift(h, (-uz * r, -ux * r), order=1, mode="nearest")
        margin = np.minimum(margin, (h + rise * r - sh) / (soft * r + 0.15))
        r *= 1.07
        r += 0.35
    return np.clip(margin * 0.5 + 0.5, 0.0, 1.0)


def slope(h):
    gz, gx = np.gradient(h)
    return np.hypot(gx, gz)


def hydraulic(h, mask, drops=60000, seed=5):
    """Light droplet erosion. Cuts believable gullies into slopes where mask allows."""
    from numba import njit

    @njit(cache=True)
    def run(h, mask, drops, seed):
        np.random.seed(seed)
        n = h.shape[0]
        for _ in range(drops):
            x = np.random.random() * (n - 3) + 1
            z = np.random.random() * (n - 3) + 1
            dx = 0.0
            dz = 0.0
            sed = 0.0
            speed = 1.0
            water = 1.0
            for _ in range(48):
                ix = int(x)
                iz = int(z)
                fx = x - ix
                fz = z - iz
                if ix < 1 or iz < 1 or ix > n - 3 or iz > n - 3:
                    break
                h00 = h[iz, ix]
                h10 = h[iz, ix + 1]
                h01 = h[iz + 1, ix]
                h11 = h[iz + 1, ix + 1]
                gx = (h10 - h00) * (1 - fz) + (h11 - h01) * fz
                gz = (h01 - h00) * (1 - fx) + (h11 - h10) * fx
                dx = dx * 0.35 - gx * 0.65
                dz = dz * 0.35 - gz * 0.65
                L = (dx * dx + dz * dz) ** 0.5
                if L < 1e-6:
                    break
                dx /= L
                dz /= L
                nx = x + dx
                nz = z + dz
                jx = int(nx)
                jz = int(nz)
                if jx < 1 or jz < 1 or jx > n - 3 or jz > n - 3:
                    break
                ax = nx - jx
                az = nz - jz
                old = h00 * (1 - fx) * (1 - fz) + h10 * fx * (1 - fz) + h01 * (1 - fx) * fz + h11 * fx * fz
                new = h[jz, jx] * (1 - ax) * (1 - az) + h[jz, jx + 1] * ax * (1 - az) + h[jz + 1, jx] * (1 - ax) * az + h[jz + 1, jx + 1] * ax * az
                dh = new - old
                cap = max(-dh, 0.02) * speed * water * 3.0
                m = mask[iz, ix]
                if sed > cap or dh > 0:
                    dep = min(dh, sed) if dh > 0 else (sed - cap) * 0.25
                    sed -= dep
                    dep *= m
                    h[iz, ix] += dep * (1 - fx) * (1 - fz)
                    h[iz, ix + 1] += dep * fx * (1 - fz)
                    h[iz + 1, ix] += dep * (1 - fx) * fz
                    h[iz + 1, ix + 1] += dep * fx * fz
                else:
                    ero = min((cap - sed) * 0.18, -dh) * m
                    sed += ero
                    for oz in range(-1, 3):
                        for ox in range(-1, 3):
                            w = max(0.0, 2.0 - ((ox - fx) ** 2 + (oz - fz) ** 2) ** 0.5) / 8.4
                            h[iz + oz, ix + ox] -= ero * w
                speed = (max(0.0, speed * speed - dh * 3.0)) ** 0.5
                water *= 0.975
                x = nx
                z = nz
        return h

    return run(h.copy(), mask, drops, seed)


def shade(h, to_sun=(-0.75, 0.45, 0.48)):
    gz, gx = np.gradient(h)
    n = np.stack([-gx, np.ones_like(h), -gz], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    s = np.asarray(to_sun) / np.linalg.norm(to_sun)
    return np.clip(n @ s, 0, 1)


def save_f32(path, a):
    a.astype("<f4").tofile(path)


def save_json(path, d):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"), ensure_ascii=False)


def out_dir(name):
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "game", "maps", name))
    os.makedirs(root, exist_ok=True)
    return root
