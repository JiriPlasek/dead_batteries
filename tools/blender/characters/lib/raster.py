"""Quick pictures of triangle meshes without Blender (numba z-buffer): shaded, or like an x-ray plate."""
import numba as nb
import numpy as np
from PIL import Image

from .common import norm


@nb.njit(cache=True)
def _fill(P, F, C, N, w, h, Z, I, mode, thick):
    for t in range(len(F)):
        a, b, c = F[t]
        x0, y0, x1, y1, x2, y2 = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]
        d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-9:
            continue
        xa, xb = max(int(np.floor(min(x0, x1, x2))), 0), min(int(np.ceil(max(x0, x1, x2))), w - 1)
        ya, yb = max(int(np.floor(min(y0, y1, y2))), 0), min(int(np.ceil(max(y0, y1, y2))), h - 1)
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                u = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / d
                v = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / d
                if u < 0 or v < 0 or u + v > 1:
                    continue
                s = 1 - u - v
                z = s * P[a, 2] + u * P[b, 2] + v * P[c, 2]
                nz_ = s * N[a, 2] + u * N[b, 2] + v * N[c, 2]
                nx = s * N[a, 0] + u * N[b, 0] + v * N[c, 0]
                ny = s * N[a, 1] + u * N[b, 1] + v * N[c, 1]
                q = np.sqrt(nx * nx + ny * ny + nz_ * nz_) + 1e-9
                nx, ny, nz_ = nx / q, ny / q, nz_ / q
                if mode == 0:
                    if z > Z[y, x]:
                        Z[y, x] = z
                        if nz_ < 0:
                            nx, ny, nz_ = -nx * 0.6, -ny * 0.6, -nz_ * 0.6
                        l = 0.16 + 0.62 * max(0.45 * nx + 0.55 * ny + 0.70 * nz_, 0) + 0.22 * max(-0.7 * nx + 0.1 * ny + 0.4 * nz_, 0)
                        for k in range(3):
                            I[y, x, k] = (s * C[a, k] + u * C[b, k] + v * C[c, k]) * l
                else:  # what an additive rim shader shows
                    e = (1 - abs(nz_)) ** 2 * 0.55 + 0.035
                    for k in range(3):
                        I[y, x, k] += (s * C[a, k] + u * C[b, k] + v * C[c, k]) * e * thick


def picture(meshes, eye=(0, 1, 0), up=(0, 0, 1), centre=None, width=None, size=(500, 500), mode="solid", bg=(0.05, 0.055, 0.065), ss=2):
    """meshes: [(co, tris, colour (3,) or per vertex (n,3))]. Orthographic; eye: direction towards the camera."""
    f = norm(np.asarray(eye, float))
    r = norm(np.cross(np.asarray(up, float), f))
    u = np.cross(f, r)
    A = np.concatenate([m[0] for m in meshes])
    q = np.stack([A @ r, A @ u], -1)
    if centre is None:
        c = 0.5 * (q.min(0) + q.max(0))
    else:
        c = np.array([np.dot(centre, r), np.dot(centre, u)])
    W, H = size[0] * ss, size[1] * ss
    if width is None:
        e = q.max(0) - q.min(0)
        width = max(e[0], e[1] * W / H) * 1.06
    k = W / width
    I = np.zeros((H, W, 3)) + (np.asarray(bg) if mode == "solid" else 0)
    Z = np.full((H, W), -1e9)
    for m in meshes:
        co, t = m[0], np.asarray(m[1])
        col = np.asarray(m[2], float) if len(m) > 2 else np.array([0.85, 0.82, 0.74])
        if col.ndim == 1:
            col = np.broadcast_to(col, (len(co), 3))
        n = np.zeros_like(co)
        fn = np.cross(co[t[:, 1]] - co[t[:, 0]], co[t[:, 2]] - co[t[:, 0]])
        for i in range(3):
            np.add.at(n, t[:, i], fn)
        n = norm(n)
        P = np.stack([(co @ r - c[0]) * k + W / 2, H / 2 - (co @ u - c[1]) * k, co @ f], -1)
        N = np.stack([n @ r, n @ u, n @ f], -1)
        md = 0 if (m[3] if len(m) > 3 else mode) == "solid" else 1
        _fill(P, t.astype(np.int64), np.ascontiguousarray(col), N, W, H, Z, I, md, 1.0)
    I = I.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
    return Image.fromarray((np.clip(I, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


def sheet(images, cols, path, pad=4):
    w, h = max(i.width for i in images), max(i.height for i in images)
    rows = -(-len(images) // cols)
    S = Image.new("RGB", (cols * (w + pad), rows * (h + pad)), (30, 30, 34))
    for k, i in enumerate(images):
        S.paste(i, ((k % cols) * (w + pad), (k // cols) * (h + pad)))
    S.save(path)
    return S.size
