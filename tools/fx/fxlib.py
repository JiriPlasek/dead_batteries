"""Shared helpers for the effect texture scripts: paths, atomic saving, colour bleed, atlas packing, preview sheets.

Channel contract of every flipbook (linear data): R lit from above, G heat, B lit from the right, A opacity.
Images in memory are float32, 0..1, row 0 at the top."""
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "fx")
CACHE = os.path.join(ROOT, ".cache", "fx")
SHOTS = os.path.join(ROOT, "shots", "fx")
for _d in (OUT, CACHE, SHOTS):
    os.makedirs(_d, exist_ok=True)


# ---------------------------------------------------------------- numbers

def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def noise2(shape, cells, seed, octaves=5, gain=0.5, periodic=(False, False)):
    """Fractal value noise with cubic interpolation, roughly -1..1. cells = lattice cells of the first octave (y, x)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    amp, tot = 1.0, 0.0
    cy, cx = (cells, cells) if np.isscalar(cells) else cells
    for _ in range(octaves):
        ny, nx = max(2, int(round(cy))), max(2, int(round(cx)))
        g = rng.standard_normal((ny if periodic[0] else ny + 4, nx if periodic[1] else nx + 4)).astype(np.float32)
        yy = np.arange(shape[0]) / shape[0] * ny + (0 if periodic[0] else 1.5)
        xx = np.arange(shape[1]) / shape[1] * nx + (0 if periodic[1] else 1.5)
        my = "grid-wrap" if periodic[0] else "mirror"
        mx = "grid-wrap" if periodic[1] else "mirror"
        # separable: interpolate along y, then along x
        c = ndi.spline_filter1d(g, 3, axis=0, mode=my)
        a = _interp1(c, yy, 0, my)
        c = ndi.spline_filter1d(a, 3, axis=1, mode=mx)
        out += amp * _interp1(c, xx, 1, mx)
        tot += amp * amp
        amp *= gain
        cy, cx = cy * 2, cx * 2
        if min(shape[0] / cy, shape[1] / cx) < 1.0:
            break
    return out / (np.sqrt(tot) * 1.6)


def _interp1(coef, t, axis, mode):
    n = coef.shape[axis]
    i = np.floor(t).astype(int)
    f = (t - i).astype(np.float32)
    w = [(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6]
    out = 0
    for k in range(4):
        j = i - 1 + k
        if mode == "grid-wrap":
            j = j % n
        else:
            j = np.abs(j)
            j = np.where(j >= n, 2 * (n - 1) - j, j)
        s = np.take(coef, j, axis=axis)
        sh = [1, 1]
        sh[axis] = -1
        out = out + s * w[k].reshape(sh)
    return out


# ---------------------------------------------------------------- images

def down(img, f):
    """Box downsample by an integer factor. Works on (h, w) and (h, w, c)."""
    h, w = img.shape[0] // f, img.shape[1] // f
    return img[:h * f, :w * f].reshape(h, f, w, f, *img.shape[2:]).mean((1, 3))


def bleed(rgb, a, keep=0.02, reach=48):
    """Push colour outward into pixels that are (nearly) transparent, so filtering and mip maps never pull in dark edges.
    Repeated weighted blurs of growing size: near pixels win, far ones only fill what is still empty."""
    rgb = np.asarray(rgb, np.float32)
    w = np.where(a > keep, 1.0, (np.clip(a / keep, 0, 1)) ** 2).astype(np.float32)
    out = rgb * w[..., None]
    have = w.copy()
    s = 1.0
    while s <= reach:
        bw = ndi.gaussian_filter(w, s, mode="constant", truncate=3)
        bc = np.stack([ndi.gaussian_filter(rgb[..., c] * w, s, mode="constant", truncate=3) for c in range(rgb.shape[2])], -1)
        fill = bc / np.maximum(bw, 1e-6)[..., None]
        ok = np.clip(bw * 60, 0, 1) * (1 - have)
        out += fill * ok[..., None]
        have += ok
        s *= 1.9
    tot = max(float(w.sum()), 1e-6)
    mean = (rgb * w[..., None]).reshape(-1, rgb.shape[2]).sum(0) / tot
    return out + mean * (1 - have)[..., None]


def cell_fade(n, margin=0.055, soft=0.05):
    """Safety mask for one cell: 1 inside, 0 within `margin` of the border. Effects should already be empty there."""
    c = (np.arange(n) + 0.5) / n
    e = np.minimum(c, 1 - c)
    m = smoothstep(margin, margin + soft, e)
    return np.minimum(m[:, None], m[None, :])


def pack(frames, cols, rows):
    n = frames[0].shape[0]
    atlas = np.zeros((rows * n, cols * frames[0].shape[1], 4), np.float32)
    for k, f in enumerate(frames):
        y, x = (k // cols) * n, (k % cols) * f.shape[1]
        atlas[y:y + n, x:x + f.shape[1]] = f
    return atlas


def unpack(img, cols, rows):
    h, w = img.shape[0] // rows, img.shape[1] // cols
    return [img[(k // cols) * h:(k // cols + 1) * h, (k % cols) * w:(k % cols + 1) * w] for k in range(cols * rows)]


def quantize(img, dither=0.0, seed=0):
    x = np.clip(img, 0, 1) * 255
    if dither:
        rng = np.random.default_rng(seed)
        x = x + (rng.random(x.shape) - rng.random(x.shape)) * 0.5 * dither * (x > 0.75)
    return np.clip(np.round(x), 0, 255).astype(np.uint8)


def save_png(img, name, folder=OUT):
    """Write next to the caches first, then move into place, so nobody ever imports half a file."""
    arr = img if img.dtype == np.uint8 else quantize(img)
    tmp = os.path.join(CACHE, "tmp_" + name)
    mode = {2: "L"}.get(arr.ndim) or {3: "RGB", 4: "RGBA"}[arr.shape[2]]
    Image.fromarray(arr, mode).save(tmp, optimize=True, compress_level=9)
    dst = os.path.join(folder, name)
    os.replace(tmp, dst)
    return dst


def load_png(name, folder=OUT):
    return np.asarray(Image.open(os.path.join(folder, name)).convert("RGBA"), np.float32) / 255


# ---------------------------------------------------------------- preview shading

def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def tonemap(x):
    """ACES-like curve (Narkowicz) so hot values roll off like they will in the engine."""
    x = np.maximum(x, 0) * 0.8
    return np.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)


def blackbody(g):
    """Preview ramp for G, linear radiance: .25 dull red, .5 orange, .75 yellow, 1 white hot. Close to a real black body."""
    g = np.clip(np.asarray(g, np.float32), 0, 1)
    return np.stack([9.0 * g ** 3, 6.0 * g ** 4.5, 2.5 * g ** 7], -1)


GREY = (0.18, 0.18, 0.18)
SAND = (0.62, 0.43, 0.26)


def shade(f, smoke=(0.10, 0.09, 0.08), bg=GREY, sun=1.6, side=0.45, amb=0.35, heat=1.0, mode="alpha"):
    """Simple preview of what the engine shader does. f is one RGBA frame or a whole atlas."""
    r, g, b, a = [f[..., i] for i in range(4)]
    lit = amb + sun * r + side * b
    col = np.asarray(smoke, np.float32) * lit[..., None] * 1.3
    em = blackbody(g) * heat
    bg = np.broadcast_to(np.asarray(bg, np.float32), col.shape)
    if mode == "alpha":
        return (col + em) * a[..., None] + bg * (1 - a[..., None])
    return col * a[..., None] + em + bg * (1 - a[..., None])     # premultiplied: heat is added on top


def sheet(frames, cols, path, smoke, bgs=(GREY, SAND), size=None, label=True, **kw):
    """Contact sheet: every frame, once per background, side by side."""
    n = frames[0].shape[0]
    w = frames[0].shape[1]
    rows = (len(frames) + cols - 1) // cols
    parts = []
    for bg in bgs:
        page = np.zeros((rows * n, cols * w, 3), np.float32)
        for k, f in enumerate(frames):
            y, x = (k // cols) * n, (k % cols) * w
            page[y:y + n, x:x + w] = srgb(tonemap(shade(f, smoke, bg, **kw)))
        parts.append(page)
    im = Image.fromarray((np.concatenate(parts, 1) * 255).astype(np.uint8))
    if label:
        d = ImageDraw.Draw(im)
        for p in range(len(bgs)):
            for k in range(len(frames)):
                d.text((p * cols * w + (k % cols) * w + 4, (k // cols) * n + 2), str(k), fill=(255, 255, 255))
    if size:
        im = im.resize((size, int(im.height * size / im.width)), Image.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, quality=92)
    return path


def channels_view(frames, cols, path, size=None):
    """R, G, B and A as four grey pages, to check each channel by itself."""
    atlas = pack(frames, cols, (len(frames) + cols - 1) // cols)
    page = np.concatenate([np.concatenate([atlas[..., 0], atlas[..., 1]], 1), np.concatenate([atlas[..., 2], atlas[..., 3]], 1)], 0)
    im = Image.fromarray((np.clip(page, 0, 1) * 255).astype(np.uint8))
    if size:
        im = im.resize((size, int(im.height * size / im.width)), Image.LANCZOS)
    im.save(path)
    return path


def check_margins(frames, margin=0.03):
    """Largest alpha found within `margin` of the cell border, over all frames. Should be 0."""
    worst = 0.0
    for f in frames:
        h, w = f.shape[:2]
        my, mx = max(1, int(h * margin)), max(1, int(w * margin))
        a = f[..., 3]
        worst = max(worst, a[:my].max(), a[-my:].max(), a[:, :mx].max(), a[:, -mx:].max())
    return float(worst)
