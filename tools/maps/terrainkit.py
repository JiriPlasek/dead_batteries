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


def mesa(h, cx, cz, r, top, seed, wall=11.0):
    a = np.arctan2(Z - cz, X - cx)
    wob = 1.0 + 0.10 * np.sin(a * 3 + seed) + 0.06 * np.sin(a * 5 + seed * 2.1) + 0.035 * np.sin(a * 11 + seed * 1.7)
    d = np.hypot(X - cx, Z - cz) / wob
    # Curved foot so a fast car can ride straight up the wall, crisp lip at the top.
    t = np.clip((r + wall - d), 0, wall)
    up = arc_profile(t, wall, top)
    body = np.where(d < r, top, up)
    crown = smooth(r - 1.0, r - 10.0, d) * (fbm(22, 2, seed + 70) * 0.8 + 0.5)
    k = smooth(r + wall + 6, r + wall - 0.5, d)
    return lerp(h, body + crown + lerp(h, 0.0, k) * (1 - k), np.maximum(k, 0)), d


def pillar(h, cx, cz, r, top, floor, seed, lean=5.0):
    """A needle of rock with a flat head: nearly sheer, with a skirt of rubble at the foot."""
    a = np.arctan2(Z - cz, X - cx)
    wob = 1.0 + 0.05 * np.sin(a * 3 + seed) + 0.04 * np.sin(a * 5 + seed * 2.1) + 0.03 * np.sin(a * 9 + seed * 1.3)
    out = np.hypot(X - cx, Z - cz) / wob - r
    reach = (top - floor - 3.2) / lean
    cliff = top - lean * np.maximum(out, 0.0)
    rubble = np.where(out < reach + 6.0, floor + 3.2 - 0.62 * np.maximum(out - reach, 0.0), -99.0)
    return np.maximum(h, np.where(out < 0, top + fbm(9, 2, int(seed * 10) + 300) * 0.15, np.maximum(cliff, rubble))), out


def earth(h, pts, half, side):
    """A bank of earth: flat on top along the line through pts (x, y, z), falling off to the sides and round both ends."""
    p = Path(pts)
    d, s, _, _ = p.field()
    t = np.interp(s, p.s, ndimage.gaussian_filter1d(p.y, 5, mode="nearest"))
    return np.maximum(h, t - np.maximum(d - half, 0.0) * side)


def dirt_jump(h, x, z, yaw, shape, half, side=0.9):
    """Shovelled earth along a straight line from (x, z). shape: pieces of ("up", metres, height) = curved like a skateboard
    ramp, ("to", metres, height) = straight, ("down", metres, height) = rounded."""
    a = np.radians(yaw)
    dx, dz = -np.sin(a), -np.cos(a)
    u = (X - x) * dx + (Z - z) * dz
    v = np.abs((X - x) * -dz + (Z - z) * dx)
    us, ys = [0.0], [0.0]
    for kind, w, to in shape:
        n = max(2, int(w * 4))
        k = np.arange(1, n + 1) / n
        y0 = ys[-1]
        if kind == "up":
            ys += list(y0 + arc_profile(k * w, w, to - y0))
        elif kind == "down":
            ys += list(y0 + (to - y0) * (0.5 - 0.5 * np.cos(np.pi * k)) * 0.45 + (to - y0) * k * 0.55)
        else:
            ys += list(y0 + (to - y0) * k)
        us += list(us[-1] + k * w)
    line = np.interp(u, us, ys, left=0.0, right=0.0)
    base = 0.4
    return np.where((u >= 0) & (u <= us[-1]) & (line > 0.01), np.maximum(h, base + line - np.maximum(v - half, 0.0) * side), h)


def ramp(h, pts, width, blend=5.0):
    """A constant-ish slope cut through whatever is there. pts: (x, y, z)."""
    p = Path(pts)
    d, s, side, _ = p.field()
    y = ndimage.gaussian_filter1d(p.y, 18)
    t = np.interp(s, p.s, y)
    end = np.hypot(X - p.xz[0, 0], Z - p.xz[0, 1]) < width
    k = 1.0 - smooth(width * 0.5, width * 0.5 + blend, d)
    return lerp(h, t, k)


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


# --- Models ---------------------------------------------------------------------------------------------------------

def read_glb(path):
    """Every mesh of a model as {node name: triangles [n, 3, 3]}, in the model's own space."""
    import struct
    with open(path, "rb") as f:
        raw = f.read()
    n = struct.unpack("<I", raw[12:16])[0]
    doc = json.loads(raw[20:20 + n])
    blob = raw[20 + n + 8:]

    def numbers(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        kind = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        size = np.dtype(kind).itemsize * wide
        step = v.get("byteStride", size)
        rows = np.frombuffer(blob, np.uint8, a["count"] * step - (step - size), start)
        if step == size:
            return np.frombuffer(rows.tobytes(), kind).reshape(-1, wide)
        return np.stack([np.frombuffer(rows[k * step:k * step + size].tobytes(), kind) for k in range(a["count"])])

    def matrix(node):
        if "matrix" in node:
            return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
        x, y, z, w = node.get("rotation", [0, 0, 0, 1])
        m = np.eye(4)
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(node.get("scale", [1, 1, 1]))
        m[:3, 3] = node.get("translation", [0, 0, 0])
        return m

    out = {}

    def walk(i, up):
        node = doc["nodes"][i]
        m = up @ matrix(node)
        if "mesh" in node:
            tris = []
            for p in doc["meshes"][node["mesh"]]["primitives"]:
                v = numbers(p["attributes"]["POSITION"]).astype(np.float64)
                v = v @ m[:3, :3].T + m[:3, 3]
                k = numbers(p["indices"]).ravel().astype(np.int64) if "indices" in p else np.arange(len(v))
                tris.append(v[k].reshape(-1, 3, 3))
            out[node.get("name", str(i))] = np.concatenate(tris)
        for c in node.get("children", []):
            walk(c, m)

    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(i, np.eye(4))
    return out


class Top:
    """What one stands on when one stands on a model: the highest surface that is not too steep, on a grid of its own."""

    def __init__(self, path, step=0.25, steepest=52.0):
        from numba import njit
        all_ = read_glb(path)
        hit = [t for n, t in all_.items() if n.endswith("_col")] or list(all_.values())
        t = np.concatenate(hit)
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
        self.step = step
        self.x0, self.z0 = float(t[:, :, 0].min()), float(t[:, :, 2].min())
        nx = int((t[:, :, 0].max() - self.x0) / step) + 2
        nz = int((t[:, :, 2].max() - self.z0) / step) + 2

        @njit(cache=True)
        def fill(t, ny, x0, z0, step, nx, nz, least):
            top = np.full((nz, nx), -1e9)
            flat = np.zeros((nz, nx), np.bool_)
            for k in range(len(t)):
                if abs(ny[k]) < 0.05:
                    continue
                a, b, c = t[k, 0], t[k, 1], t[k, 2]
                det = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
                if abs(det) < 1e-9:
                    continue
                i0 = max(0, int(np.floor((min(a[0], b[0], c[0]) - x0) / step)))
                i1 = min(nx - 1, int(np.ceil((max(a[0], b[0], c[0]) - x0) / step)))
                j0 = max(0, int(np.floor((min(a[2], b[2], c[2]) - z0) / step)))
                j1 = min(nz - 1, int(np.ceil((max(a[2], b[2], c[2]) - z0) / step)))
                for j in range(j0, j1 + 1):
                    for i in range(i0, i1 + 1):
                        px, pz = x0 + i * step - a[0], z0 + j * step - a[2]
                        u = (px * (c[2] - a[2]) - (c[0] - a[0]) * pz) / det
                        v = ((b[0] - a[0]) * pz - px * (b[2] - a[2])) / det
                        if u < -1e-4 or v < -1e-4 or u + v > 1.0001:
                            continue
                        y = a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1])
                        if y > top[j, i]:
                            top[j, i] = y
                            flat[j, i] = abs(ny[k]) > least
            return top, flat

        top, flat = fill(t, nrm[:, 1], self.x0, self.z0, step, nx, nz, float(np.cos(np.radians(steepest))))
        self.top = top
        self.ok = flat & (top > -1e8)

    def at(self, lx, lz):
        """Height and whether it can be stood on, for points in the model's own space."""
        i = np.round((lx - self.x0) / self.step).astype(int)
        j = np.round((lz - self.z0) / self.step).astype(int)
        inside = (i >= 0) & (j >= 0) & (i < self.top.shape[1]) & (j < self.top.shape[0])
        i, j = np.clip(i, 0, self.top.shape[1] - 1), np.clip(j, 0, self.top.shape[0] - 1)
        return self.top[j, i], self.ok[j, i] & inside


# --- What stands on a map ---------------------------------------------------------------------------------------------

def turned(x, z, yaw, lx, lz):
    """From a thing's own space to the map's."""
    a = np.radians(yaw)
    return x + lx * np.cos(a) + lz * np.sin(a), z - lx * np.sin(a) + lz * np.cos(a)


def own_space(x, z, yaw):
    """Every grid point as seen from a thing that stands at x, z."""
    a = np.radians(yaw)
    dx, dz = X - x, Z - z
    return dx * np.cos(a) - dz * np.sin(a), dx * np.sin(a) + dz * np.cos(a)


class Plan:
    """Collects what the game reads from layout.json. `h` is the ground and is changed on the way."""

    MODELS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "structures"))

    def __init__(self, h, rng):
        self.h = h
        self.rng = rng
        self.things = []
        self.litter = []
        self.jumps = []
        self.prizes = []
        self.missing = set()
        self._tops = {}

    def ground(self, x, z):
        return float(ndimage.map_coordinates(self.h, [[z + HALF], [x + HALF]], order=1, mode="nearest")[0])

    def put(self, id, x, z, yaw=0.0, hx=0.0, hz=0.0, blend=8.0, y=None, off=(0.0, 0.0), **more):
        """A structure. With hx and hz the ground under it is made level: half sizes in its own space, `off` moves that patch."""
        if hx > 0:
            cx, cz = turned(x, z, yaw, *off)
            d = box_dist(cx, cz, hx, hz, yaw)
            if y is None:
                y = float(np.median(self.h[d < 0.5]))
            self.h[:] = flatten(self.h, d, y, blend)
        s = dict({"id": id, "x": round(float(x), 3), "z": round(float(z), 3), "yaw": round(float(yaw), 2),
                  "y": None if y is None else round(float(y), 3), "snap": hx <= 0 and y is None}, **more)
        self.things.append(s)
        if not os.path.exists(os.path.join(self.MODELS, id + ".glb")):
            self.missing.add(id)
        return s

    def follow(self, ids, under=0.12, edge=1.5):
        """Lays the ground right under the surface of these structures, so that whoever walks can walk on them. Not closer than
        `edge` to where they end: what is upright there must not get a slope in front of it."""
        for s in self.things:
            if s["id"] not in ids or s["id"] in self.missing:
                continue
            if s["id"] not in self._tops:
                self._tops[s["id"]] = Top(os.path.join(self.MODELS, s["id"] + ".glb"))
            lx, lz = own_space(s["x"], s["z"], s["yaw"])
            base = s["y"] if s["y"] is not None else self.ground(s["x"], s["z"])
            y, ok = self._tops[s["id"]].at(lx, lz)
            for ox, oz in [(edge, 0), (-edge, 0), (0, edge), (0, -edge), (edge * 0.7, edge * 0.7), (-edge * 0.7, edge * 0.7), (edge * 0.7, -edge * 0.7), (-edge * 0.7, -edge * 0.7)]:
                y2, ok2 = self._tops[s["id"]].at(lx + ox, lz + oz)
                ok &= ok2 & (np.abs(y2 - y) < edge * 1.6)
            self.h[:] = np.where(ok, np.maximum(self.h, base + y - under), self.h)

    def loose(self, kind, x, z, yaw=None, y=None):
        """Something that flies when a car hits it."""
        self.litter.append([kind, round(float(x), 2), round(float(z), 2), round(float(self.rng.uniform(0, 360) if yaw is None else yaw))]
                           + ([] if y is None else [round(float(y), 2)]))

    def prize(self, kind, x, y, z):
        """Kinds as in run/loot.gd: 1 small battery, 2 big one, 3 medkit, 4 crate."""
        self.prizes.append([kind, round(float(x), 2), round(float(y), 2), round(float(z), 2)])

    def jump(self, id, title, skulls, a, b, run, v, how="roll", both=False, through=None, sign=None, lane=None, **more):
        """A jump with a name: leave the ground in one of the places `a`, touch it again in one of `b` (x, y, z, radius), or fly
        through `through`. run, v and how are for tools/dev/jumps.gd: start here, reach this speed, and what the finger does at
        the edge. sign: where the board stands and which way it faces."""
        j = {"id": id, "title": title, "skulls": skulls, "a": [[round(float(q), 2) for q in p] for p in a], "b": [[round(float(q), 2) for q in p] for p in b],
             "both": both, "run": [[round(float(q), 2) for q in p] for p in run], "v": v, "how": how}
        if through:
            j["through"] = [round(float(q), 2) for q in through]
        if lane:
            j["lane"] = [round(float(q), 1) for q in lane]
        j.update(more)
        if sign:
            self.put("jump_sign", *sign, ad="jump_" + id)
        self.jumps.append(j)


class Foot:
    """Where a model stands in the way of somebody walking: everything steep between knee and head, and what it encloses."""

    def __init__(self, path, low=0.7, high=2.2, step=0.25, steepest=54.0):
        from numba import njit
        all_ = read_glb(path)
        hit = [t for n, t in all_.items() if n.endswith("_col")] or list(all_.values())
        t = np.concatenate(hit)
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
        steep = (np.abs(nrm[:, 1]) < np.cos(np.radians(steepest))) | (steepest <= 0.0)        # 0: everything, ceilings too
        t = t[steep & (t[:, :, 1].min(axis=1) < high) & (t[:, :, 1].max(axis=1) > low)]
        self.step = step
        self.map = None
        if len(t) == 0:
            return
        self.x0, self.z0 = float(t[:, :, 0].min()) - 1.0, float(t[:, :, 2].min()) - 1.0
        nx = int((t[:, :, 0].max() - self.x0 + 1.0) / step) + 2
        nz = int((t[:, :, 2].max() - self.z0 + 1.0) / step) + 2

        @njit(cache=True)
        def fill(t, x0, z0, step, nx, nz, low, high):
            m = np.zeros((nz, nx), np.bool_)
            for k in range(len(t)):
                a, b, c = t[k, 0], t[k, 1], t[k, 2]
                longest = max(np.sqrt(((b - a) ** 2).sum()), np.sqrt(((c - a) ** 2).sum()), np.sqrt(((c - b) ** 2).sum()))
                n = min(400, int(longest / (step * 0.6)) + 2)
                for i in range(n + 1):
                    for j in range(n + 1 - i):
                        u, v = i / n, j / n
                        y = a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1])
                        if low <= y <= high:
                            x = a[0] + u * (b[0] - a[0]) + v * (c[0] - a[0])
                            z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
                            m[int((z - z0) / step + 0.5), int((x - x0) / step + 0.5)] = True
            return m

        m = fill(t, self.x0, self.z0, step, nx, nz, low, high)
        self.map = ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=2))

    def at(self, lx, lz):
        if self.map is None:
            return np.zeros(np.shape(lx), bool)
        i = np.round((lx - self.x0) / self.step).astype(int)
        j = np.round((lz - self.z0) / self.step).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < self.map.shape[1]) & (j < self.map.shape[0])
        return self.map[np.clip(j, 0, self.map.shape[0] - 1), np.clip(i, 0, self.map.shape[1] - 1)] & ok


def feet(plan, skip=()):
    """Every grid point where some structure of the plan is in a walker's way."""
    out = np.zeros((N, N), bool)
    known = {}
    for s in plan.things:
        if s["id"] in plan.missing or s["id"] in skip:
            continue
        if s["id"] not in known:
            known[s["id"]] = Foot(os.path.join(plan.MODELS, s["id"] + ".glb"))
        base = s["y"] if s["y"] is not None else plan.ground(s["x"], s["z"])
        if base - plan.ground(s["x"], s["z"]) > 2.0:          # hangs in the air
            continue
        out |= known[s["id"]].at(*own_space(s["x"], s["z"], s["yaw"]))
    return out
