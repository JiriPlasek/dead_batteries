"""Quick look without Blender: a z-buffer rasteriser with soft studio shading, for judging shapes while sculpting."""
from .common import np, norm

import numba as nb
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter


@nb.njit(cache=True)
def _draw(S, Z, tri, ids, W, H, zbuf, tid, bar):
    for t in range(len(tri)):
        a, b, c = tri[t, 0], tri[t, 1], tri[t, 2]
        if Z[a] <= 0.01 or Z[b] <= 0.01 or Z[c] <= 0.01:
            continue
        x0, y0, x1, y1, x2, y2 = S[a, 0], S[a, 1], S[b, 0], S[b, 1], S[c, 0], S[c, 1]
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-9:
            continue
        xa, xb = max(int(np.floor(min(x0, x1, x2))), 0), min(int(np.ceil(max(x0, x1, x2))), W - 1)
        ya, yb = max(int(np.floor(min(y0, y1, y2))), 0), min(int(np.ceil(max(y0, y1, y2))), H - 1)
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                px, py = x + 0.5, y + 0.5
                u = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / d
                v = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / d
                w = 1 - u - v
                if u < 0 or v < 0 or w < 0:
                    continue
                iz = u / Z[a] + v / Z[b] + w / Z[c]
                if iz > zbuf[y, x]:
                    zbuf[y, x] = iz
                    tid[y, x] = t
                    bar[y, x, 0], bar[y, x, 1], bar[y, x, 2] = u / Z[a] / iz, v / Z[b] / iz, w / Z[c] / iz


def render(co, tri, no=None, col=None, eye=(0, 3, 1), at=(0, 0, 1), fov=30, size=(500, 500), ss=2, bg=(0.17, 0.18, 0.20), cull=False, spec=0.25):
    """co (n,3), tri (t,3) vertex indices, no: vertex normals, col: vertex colours (linear) or None."""
    W, H = size[0] * ss, size[1] * ss
    eye, at = np.asarray(eye, float), np.asarray(at, float)
    f = norm(at - eye)
    r = norm(np.cross(f, [0, 0, 1.0]))
    u = np.cross(r, f)
    q = co - eye
    Z = q @ f
    k = 0.5 * H / np.tan(np.radians(fov) / 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        S = np.stack([W / 2 + k * (q @ r) / Z, H / 2 - k * (q @ u) / Z], -1)
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    fn = np.cross(b - a, c - a)
    if no is None:
        no = np.zeros_like(co)
        for j in range(3):
            np.add.at(no, tri[:, j], fn)
        no = norm(no)
    if cull:
        tri = tri[np.sum(fn * (eye - a), -1) > 0]
    zb = np.zeros((H, W))
    tid = np.full((H, W), -1, np.int64)
    bar = np.zeros((H, W, 3))
    _draw(S, Z, tri.astype(np.int64), np.arange(len(tri)), W, H, zb, tid, bar)
    m = tid >= 0
    img = np.ones((H, W, 3)) * np.asarray(bg)
    t = tri[tid[m]]
    n = norm(np.einsum("nkc,nk->nc", no[t], bar[m]))
    p = np.einsum("nkc,nk->nc", co[t], bar[m])
    v = norm(eye - p)
    n = np.where(np.sum(n * v, -1, keepdims=True) < 0, -n, n)
    key = norm(-0.55 * r + 0.75 * u - 0.55 * f)
    rim = norm(0.8 * r + 0.35 * u + 0.45 * f)
    al = np.full((len(p), 3), 0.62) if col is None else np.einsum("nkc,nk->nc", col[t], bar[m])
    dif = np.clip(n @ key, 0, 1)[:, None] * np.array([1.0, 0.95, 0.86]) * 1.0 + np.clip(n @ rim, 0, 1)[:, None] * np.array([0.35, 0.42, 0.55]) * 0.7
    amb = (0.5 + 0.5 * n[:, 2:3]) * np.array([0.30, 0.33, 0.38]) + (0.5 - 0.5 * n[:, 2:3]) * np.array([0.13, 0.11, 0.10])
    h = norm(key + v)
    sp = np.clip(np.sum(n * h, -1), 0, 1)[:, None] ** 40 * spec
    # occlusion guess: darker where the surroundings are nearer than the blurred depth
    z = np.where(m, 1 / np.maximum(zb, 1e-9), 0)
    w = m.astype(float)
    ao = np.zeros((H, W))
    for s in (4 * ss, 12 * ss):
        bz = gaussian_filter(z, s) / np.maximum(gaussian_filter(w, s), 1e-3)
        ao += np.clip((z - bz) * 14, 0, 0.45)
    img[m] = al * (dif + amb) * (1 - ao[m])[:, None] + sp
    img = np.clip(img, 0, 1) ** (1 / 2.2)
    img = img.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
    return Image.fromarray((img * 255).astype(np.uint8))


def around(angle, dist, height, at):
    a = np.radians(angle)
    return (at[0] - np.sin(a) * dist, at[1] + np.cos(a) * dist, height)


def sheet(ims, cols, labels=None, pad=3):
    w, h = max(i.width for i in ims), max(i.height for i in ims)
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (cols * (w + pad), rows * (h + pad)), (8, 8, 8))
    d = ImageDraw.Draw(s)
    for k, i in enumerate(ims):
        s.paste(i, ((k % cols) * (w + pad), (k // cols) * (h + pad)))
        if labels:
            d.text(((k % cols) * (w + pad) + 5, (k // cols) * (h + pad) + 4), labels[k], fill=(255, 235, 150))
    return s
