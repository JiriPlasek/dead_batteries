"""Seamless 3D noise evaluated at texel positions (numba)."""
from .common import np  # sets up the venv path first

import numba as nb


@nb.njit(cache=True, inline="always")
def _h(ix, iy, iz, s):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + s * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) & 0xFFFFFFFF


@nb.njit(cache=True, inline="always")
def _g(h, x, y, z):
    k = h & 15
    u = x if k < 8 else y
    v = y if k < 4 else (x if k == 12 or k == 14 else z)
    return (u if (k & 1) == 0 else -u) + (v if (k & 2) == 0 else -v)


@nb.njit(cache=True, inline="always")
def _perlin(x, y, z, s):
    ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    fx, fy, fz = x - ix, y - iy, z - iz
    u, v, w = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10), fz * fz * fz * (fz * (fz * 6 - 15) + 10)
    r = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                g = _g(_h(ix + a, iy + b, iz + c, s), fx - a, fy - b, fz - c)
                r += g * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return r


@nb.njit(cache=True, parallel=True)
def _fbm(P, freq, octaves, gain, seed, ridged):
    n = len(P)
    out = np.empty(n, np.float32)
    for i in nb.prange(n):
        a, f, r, t = 1.0, freq, 0.0, 0.0
        for o in range(octaves):
            v = _perlin(P[i, 0] * f, P[i, 1] * f, P[i, 2] * f, seed + o * 17)
            if ridged:
                v = 1.0 - 2.0 * abs(v)
            r += v * a
            t += a
            a *= gain
            f *= 2.03
        out[i] = r / t
    return out


@nb.njit(cache=True, parallel=True)
def _worley(P, freq, seed):
    n = len(P)
    f1 = np.empty(n, np.float32)
    f2 = np.empty(n, np.float32)
    cell = np.empty(n, np.float32)
    for i in nb.prange(n):
        x, y, z = P[i, 0] * freq, P[i, 1] * freq, P[i, 2] * freq
        ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        a, b, c = 9.0, 9.0, 0.0
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                for dz in range(-1, 2):
                    h = _h(ix + dx, iy + dy, iz + dz, seed)
                    px = ix + dx + (h & 1023) / 1023.0
                    py = iy + dy + ((h >> 10) & 1023) / 1023.0
                    pz = iz + dz + ((h >> 20) & 1023) / 1023.0
                    d = (px - x) ** 2 + (py - y) ** 2 + (pz - z) ** 2
                    if d < a:
                        b = a
                        a = d
                        c = (_h(ix + dx, iy + dy, iz + dz, seed + 91) & 0xFFFF) / 65535.0
                    elif d < b:
                        b = d
        f1[i], f2[i], cell[i] = np.sqrt(a), np.sqrt(b), c
    return f1, f2, cell


def _p(P, scale):
    P = np.asarray(P, np.float64).reshape(-1, 3)
    return P if scale is None else P * np.asarray(scale, float)


def fbm(P, freq=1.0, octaves=4, gain=0.5, seed=0, scale=None):
    """About -1..1, mean 0."""
    return _fbm(_p(P, scale), float(freq), int(octaves), float(gain), int(seed), False) * 1.5


def fbm01(P, freq=1.0, octaves=4, gain=0.5, seed=0, scale=None):
    return np.clip(fbm(P, freq, octaves, gain, seed, scale) * 0.5 + 0.5, 0, 1)


def ridged(P, freq=1.0, octaves=3, gain=0.5, seed=0, scale=None):
    """0..1, bright thin lines."""
    return np.clip(_fbm(_p(P, scale), float(freq), int(octaves), float(gain), int(seed), True), 0, 1)


def worley(P, freq=1.0, seed=0, scale=None):
    """Distance to nearest and second nearest point (in cells) and a random value per cell."""
    return _worley(_p(P, scale), float(freq), int(seed))


def warp(P, freq, amp, seed=0, octaves=2):
    P = np.asarray(P, float)
    return P + amp * np.stack([fbm(P, freq, octaves, 0.5, seed + 31 * k + 5) for k in range(3)], -1)
