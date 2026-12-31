"""Draws what sketch.gd has written down, on one processor core.  python sketch.py [--size=1280x720] name [name ...]"""
import sys, os, json
import numpy as np
from numba import njit
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, ".cache", "sketch")
OUT = os.path.join(SRC, "out")
CROWD = os.path.join(ROOT, "game", "assets", "characters", "crowd")


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


class Parcel:
    def __init__(self, name):
        p = os.path.join(SRC, name)
        self.info = json.load(open(p + ".json", encoding="utf-8"))
        self.data = open(p + ".bin", "rb").read()

    def get(self, d):
        if isinstance(d, str):
            d = self.info[d]
        a = np.frombuffer(self.data, dtype="<" + d["type"], count=d["len"] // np.dtype(d["type"]).itemsize, offset=d["at"])
        return a.reshape(-1, d["wide"])


@njit(cache=True)
def raster(P, tri, C, UV, tex, use_tex, col, dep, nor, N, W, H):
    """P: x, y in pixels, z = 1/distance. Keeps the nearest."""
    th, tw = tex.shape[0], tex.shape[1]
    for t in range(tri.shape[0]):
        a, b, c = tri[t, 0], tri[t, 1], tri[t, 2]
        za, zb, zc = P[a, 2], P[b, 2], P[c, 2]
        if za <= 0 or zb <= 0 or zc <= 0:
            continue
        xa, ya, xb, yb, xc, yc = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]
        area = (xb - xa) * (yc - ya) - (xc - xa) * (yb - ya)
        if abs(area) < 1e-9:
            continue
        x0 = max(int(np.floor(min(xa, xb, xc))), 0); x1 = min(int(np.ceil(max(xa, xb, xc))), W - 1)
        y0 = max(int(np.floor(min(ya, yb, yc))), 0); y1 = min(int(np.ceil(max(ya, yb, yc))), H - 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + 0.5, y + 0.5
                w1 = ((px - xa) * (yc - ya) - (xc - xa) * (py - ya)) / area
                w2 = ((xb - xa) * (py - ya) - (px - xa) * (yb - ya)) / area
                w0 = 1.0 - w1 - w2
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6:
                    continue
                z = w0 * za + w1 * zb + w2 * zc
                if z <= dep[y, x]:
                    continue
                dep[y, x] = z
                k0, k1, k2 = w0 * za / z, w1 * zb / z, w2 * zc / z
                if use_tex:
                    u = (k0 * UV[a, 0] + k1 * UV[b, 0] + k2 * UV[c, 0]) % 1.0
                    v = (k0 * UV[a, 1] + k1 * UV[b, 1] + k2 * UV[c, 1]) % 1.0
                    tx, ty = min(int(u * tw), tw - 1), min(int(v * th), th - 1)
                    for i in range(3):
                        col[y, x, i] = tex[ty, tx, i] * C[a, i]
                else:
                    for i in range(3):
                        col[y, x, i] = k0 * C[a, i] + k1 * C[b, i] + k2 * C[c, i]
                for i in range(3):
                    nor[y, x, i] = k0 * N[a, i] + k1 * N[b, i] + k2 * N[c, i]


def normals(V, tri):
    n = np.zeros_like(V)
    f = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]])
    for k in range(3):
        np.add.at(n, tri[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


class Picture:
    def __init__(self, cam, fov, W, H):
        c = np.array(cam, dtype=np.float64).reshape(3, 4)
        self.R, self.o, self.W, self.H = c[:, :3], c[:, 3], W, H
        self.f = 0.5 * H / np.tan(np.radians(fov) * 0.5)
        self.col = np.zeros((H, W, 3)); self.col[:] = lin(np.array([0.10, 0.11, 0.13]))
        self.dep = np.zeros((H, W)); self.nor = np.zeros((H, W, 3))
        self.over = []
        L = np.array([0.45, 0.8, 0.35]); self.L = L / np.linalg.norm(L)
        side = np.cross(self.L, [0, 1, 0]); side /= np.linalg.norm(side)
        self.LR = np.stack([side, np.cross(side, self.L), self.L], axis=1)
        self.S = 2048; self.sd = np.zeros((self.S, self.S)); self.span = 60.0
        self.mid = self.o - self.R[:, 2] * 20.0

    def to_screen(self, V):
        p = (V - self.o) @ self.R
        d = -p[:, 2]
        good = d > 0.05
        q = np.zeros((len(V), 3))
        dd = np.where(good, d, 1.0)
        q[:, 0] = self.W * 0.5 + p[:, 0] / dd * self.f
        q[:, 1] = self.H * 0.5 - p[:, 1] / dd * self.f
        q[:, 2] = np.where(good, 1.0 / dd, 0.0)
        return q

    def to_light(self, V):
        p = (V - self.mid) @ self.LR
        k = self.S / self.span
        return np.stack([self.S * 0.5 + p[:, 0] * k, self.S * 0.5 + p[:, 1] * k, 0.5 + p[:, 2] * 0.002], axis=1)

    def add(self, V, tri, C, UV=None, tex=None, shadow=True):
        V = V.astype(np.float64); tri = tri.astype(np.int64)
        N = normals(V, tri)
        t = tex if tex is not None else np.zeros((1, 1, 3))
        u = UV.astype(np.float64) if UV is not None else np.zeros((len(V), 2))
        raster(self.to_screen(V), tri, C.astype(np.float64), u, t, tex is not None, self.col, self.dep, self.nor, N, self.W, self.H)
        if shadow:
            z = np.zeros((self.S, self.S, 3))
            raster(self.to_light(V), tri, C.astype(np.float64), u, np.zeros((1, 1, 3)), False, z, self.sd, z, N, self.S, self.S)

    def finish(self):
        hit = self.dep > 0
        ys, xs = np.nonzero(hit)
        d = 1.0 / self.dep[hit]
        p = np.stack([(xs + 0.5 - self.W * 0.5) / self.f * d, -(ys + 0.5 - self.H * 0.5) / self.f * d, -d], axis=1) @ self.R.T + self.o
        n = self.nor[hit]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        view = self.o - p; view /= np.linalg.norm(view, axis=1, keepdims=True)
        n = np.where((n * view).sum(1, keepdims=True) < 0, -n, n)
        q = self.to_light(p)
        lx, ly = np.clip(q[:, 0].astype(int), 0, self.S - 1), np.clip(q[:, 1].astype(int), 0, self.S - 1)
        lit = np.where(self.sd[ly, lx] > q[:, 2] + 0.0003, 0.12, 1.0)
        diff = np.maximum((n * self.L).sum(1), 0.0) * lit
        amb = 0.32 + 0.22 * n[:, 1]
        self.col[hit] = self.col[hit] * (diff * 1.9 + amb)[:, None]
        fog = np.clip(d / 140.0, 0, 1)[:, None] ** 1.5
        self.col[hit] = self.col[hit] * (1 - fog) + lin(np.array([0.13, 0.14, 0.16])) * fog
        for ln in self.over:
            self._line(*ln)
        x = np.clip(self.col, 0, None); x = x / (1.0 + x * 0.35)
        s = np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - 0.055)
        return Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8))

    def line(self, a, b, wa, wb, col, ka, kb, add):
        self.over.append((np.array(a, float), np.array(b, float), wa, wb, np.array(col, float), ka, kb, add))

    def _line(self, a, b, wa, wb, col, ka, kb, add):
        q = self.to_screen(np.stack([a, b]))
        if q[0, 2] <= 0 or q[1, 2] <= 0:
            return
        n = int(max(abs(q[1, 0] - q[0, 0]), abs(q[1, 1] - q[0, 1]), 1)) + 1
        for i in range(min(n, 4000)):
            u = i / max(n - 1, 1)
            x, y, z = q[0] * (1 - u) + q[1] * u
            w = max((wa * (1 - u) + wb * u) * z * self.f, 0.8)
            k = min(ka * (1 - u) + kb * u, 1.0)
            r = int(np.ceil(w))
            for yy in range(int(y) - r, int(y) + r + 1):
                for xx in range(int(x) - r, int(x) + r + 1):
                    if 0 <= xx < self.W and 0 <= yy < self.H and self.dep[yy, xx] < z * 1.002:
                        e = np.hypot(xx + 0.5 - x, yy + 0.5 - y) / w
                        if e < 1.0:
                            al = k * (1 - e * e) * (1.0 if n < 3 else 0.6)
                            self.col[yy, xx] = self.col[yy, xx] + col * al if add else self.col[yy, xx] * (1 - al) + col * al


_seen = {}


def model(name):
    if name not in _seen:
        p = Parcel("model_" + name)
        bones = p.get("bones").astype(np.float64).reshape(p.info["rows"], p.info["cols"], 4)
        im = Image.open(os.path.join(CROWD, p.info["diff"])).convert("RGB"); im.thumbnail((1024, 1024))
        _seen[name] = (p.get("v"), p.get("uv"), p.get("i"), p.get("b"), p.get("w") / 255.0, bones, lin(np.asarray(im) / 255.0))
    return _seen[name]


def skin(m, row):
    v, uv, tri, b, w, bones, tex = m
    y = int(row); k = row - y
    r = bones[min(y, len(bones) - 1)] * (1 - k) + bones[min(y + 1, len(bones) - 1)] * k
    M = r.reshape(-1, 3, 4)
    h = np.concatenate([v, np.ones((len(v), 1))], axis=1)
    out = np.zeros((len(v), 3))
    for i in range(4):
        out += np.einsum("nij,nj->ni", M[b[:, i]], h) * w[:, i:i + 1]
    return out


def draw(name, W, H):
    p = Parcel(name)
    pic = Picture(p.info["cam"], p.info["fov"], W, H)
    g = p.get("ground"); x0, z0, n = p.info["ground_at"]
    gx, gz = np.meshgrid(np.arange(n) + x0, np.arange(n) + z0)
    V = np.stack([gx.ravel(), g[:, 0], gz.ravel()], axis=1)
    k = np.arange(n * n).reshape(n, n)
    a, b, c, d = k[:-1, :-1].ravel(), k[:-1, 1:].ravel(), k[1:, :-1].ravel(), k[1:, 1:].ravel()
    # Each square has its own corners, so that the boards can be told apart.
    q = np.stack([a, b, c, d], axis=1).ravel(); VV = V[q]
    base = np.arange(len(a)) * 4
    tri = np.concatenate([np.stack([base, base + 2, base + 1], 1), np.stack([base + 1, base + 2, base + 3], 1)])
    board = (np.floor(gx[:-1, :-1].ravel() / 4) % 2 * 0.06 + ((np.floor(gz[:-1, :-1].ravel() / 10) + np.floor(gx[:-1, :-1].ravel() / 4)) % 2) * 0.04)
    C = np.repeat((np.array([0.115, 0.08, 0.055])[None] * (0.8 + board[:, None] * 5)), 4, axis=0)
    C = np.where(np.repeat(g[a, 1] > 0.5, 4)[:, None], C * 0.45, C)
    # Marks lie on the ground.
    pic.add(VV, tri, C, shadow=False)
    for e in p.info["crowd"]:
        m = model(e["model"])
        for r in p.get(e):
            X = r[:12].reshape(3, 4)
            col, cust = r[12:16], r[16:20]
            v = skin(m, cust[0])
            if cust[2] > 0.01:
                v = v * (1 - cust[2]) + skin(m, cust[1]) * cust[2]
            v = v @ X[:, :3].T + X[:, 3]
            heat = max(min(col[2] - 1.0, 1.0), 0.0); frost = col[2] if col[2] <= 1.0 else 0.0
            c = np.tile(np.array([1.0, 1.0, 1.0]) * (1 - 0.7 * heat) + np.array([1.5, 2.2, 2.8]) * frost + col[1] * 0.8, (len(v), 1))
            pic.add(v, m[2], c, m[1], m[6])
    for t in p.info["things"]:
        v = p.get(t["v"]); C = np.tile(lin(np.array(t["tint"])), (len(v), 1))
        if "c" in t:
            C = p.get(t["c"])
        pic.add(v, p.get(t["i"]), C)
    for mk in p.get("marks"):
        for rad, k in ((mk[3], 1.0), (mk[3] * mk[4], 0.5)):
            pts = [(mk[0] + np.cos(a) * rad, mk[1] + 0.06, mk[2] + np.sin(a) * rad) for a in np.linspace(0, 2 * np.pi, 49)]
            for i in range(48):
                pic.line(pts[i], pts[i + 1], 0.06, 0.06, mk[5:8] * 1.5, k, k, False)
    for s in p.get("strips"):
        pic.line((s[3], s[7], s[11]), (s[0], s[4], s[8]), s[16], s[17], s[12:15], s[18], s[19], s[15] <= 0.5)
    for s in p.get("beams"):
        pic.line(s[0:3], s[3:6], s[6], s[6], s[7:10], 1.0, 1.0, True)
    for s in p.get("dots"):
        o = np.array([s[3], s[7], s[11]]); pic.line(o, o + 1e-4, s[0] * 0.5, s[0] * 0.5, s[12:15], 1.0, 1.0, True)
    os.makedirs(OUT, exist_ok=True)
    f = os.path.join(OUT, name + ".png")
    pic.finish().save(f)
    print(f)


W, H = 1280, 720
for a in sys.argv[1:]:
    if a.startswith("--size="):
        W, H = map(int, a[7:].split("x"))
    else:
        draw(a, W, H)
