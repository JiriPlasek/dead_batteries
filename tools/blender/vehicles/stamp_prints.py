"""What the Landlord's stamp leaves on the ground: game/assets/fx/stamp_*.png, 1024 x 512, red ink with alpha.

  .cache/venv/Scripts/python.exe tools/blender/vehicles/stamp_prints.py [evicted overdue final denied] [--out=FOLDER]

The picture is 12 x 6 m of ground, x to the right and up away from the reader; the print in it has the size of the stamp's sole.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stampart as sa  # noqa: E402

W, H, SS = 1024, 512, 2  # worked out at twice the size
M = W * SS / 12.0  # pixels in a metre
OUT = os.path.join(sa.ROOT, "game", "assets", "fx")

#: file, the word, a small line under it, seed, pressure: how hard, and leaning which way
PRINTS = {
    "evicted": ("EVICTED", None, 11, 0.62, (0.20, -0.10)),
    "overdue": ("OVERDUE", "SINCE MARCH", 23, 0.60, (-0.24, 0.06)),
    "final": ("FINAL NOTICE", "SEE PREVIOUS FINAL NOTICE", 37, 0.64, (0.10, 0.20)),
    "denied": ("DENIED", "REASON:  NO", 51, 0.64, (-0.12, -0.20)),
}


def font_at(px):
    """Anton with a cap height of px, and the ink widths of its letters for a cap height of 1."""
    f = ImageFont.truetype(sa.FONT, 1000)
    b = f.getbbox("E", anchor="ls")
    return ImageFont.truetype(sa.FONT, max(4, round(1000 * px / (b[3] - b[1]))))


def ink_widths(word):
    f = ImageFont.truetype(sa.FONT, 1000)
    e = f.getbbox("E", anchor="ls")
    cap = e[3] - e[1]
    return {c: (f.getbbox(c, anchor="ls")[2] - f.getbbox(c, anchor="ls")[0]) / cap for c in set(word) if c != " "}


def put(im, word, w, h, y, space=0.30):
    """Draw a line of letters, h metres tall at most, its middle at height y."""
    for c, x, k, up in sa.line(word, ink_widths(word), w, h, space):
        f = font_at(k * M * 2)
        b = f.getbbox(c, anchor="ls")
        g = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8))
        ImageDraw.Draw(g).text((4 - b[0], 4 - b[1]), c, font=f, fill=255, anchor="ls")
        g = g.resize((max(1, round(g.width / 2)), max(1, round(g.height / 2 * up / k))), Image.LANCZOS)
        px, py = im.width / 2 + x * M - 2, im.height / 2 - (y - up / 2) * M + b[1] / 2 * up / k - 2
        im.paste(255, (round(px), round(py)), g)


def frame(im, w, h, r, t):
    d = ImageDraw.Draw(im)
    box = lambda q: (im.width / 2 - (w / 2 - q) * M, im.height / 2 - (h / 2 - q) * M, im.width / 2 + (w / 2 - q) * M, im.height / 2 + (h / 2 - q) * M)
    m = Image.new("L", im.size)
    e = ImageDraw.Draw(m)
    e.rounded_rectangle(box(0), r * M, fill=255)
    e.rounded_rectangle(box(t), max(0.0, r - t) * M, fill=0)
    im.paste(255, (0, 0), m)
    return d


def noise(rnd, shape, cell, octaves=4, gain=0.55):
    """Smooth noise, about 0 to 1 with its middle at 0.5."""
    out, amp, tot = np.zeros(shape), 1.0, 0.0
    for _ in range(octaves):
        n = rnd.random((int(shape[0] / cell) + 4, int(shape[1] / cell) + 4))
        y, x = np.mgrid[0:shape[0], 0:shape[1]] / cell + 1.0
        out += amp * nd.map_coordinates(n, (y, x), order=1 if cell < 3 else 3, mode="nearest")
        tot += amp
        amp *= gain
        cell = max(cell / 2, 1.0)
    out /= tot
    return np.clip(0.5 + (out - out.mean()) / (out.std() * 4.2), 0, 1)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def art(word, small):
    im = Image.new("L", (W * SS, H * SS))
    for f in sa.FRAMES:
        frame(im, *f)
    if small is None:
        put(im, word, 9.05, 3.30, 0.0)
    elif len(word) > 8:
        put(im, word, 9.05, 2.10, 0.50)
        put(im, small, 8.7, 0.64, -1.24, 0.36)
    else:
        put(im, word, 9.05, 2.22, 0.58)
        put(im, small, 7.0, 0.76, -1.23, 0.36)
    return np.asarray(im, float) / 255


def splash(rnd, shape):
    """Drops thrown out from under the edge: a lot of dust, some drops, a few big ones, more of them where it landed first."""
    s = 3
    im = Image.new("L", (shape[1] * s, shape[0] * s))
    d = ImageDraw.Draw(im)
    w, h = sa.FRAMES[0][:2]
    heavy = [rnd.uniform(0, 1) for _ in range(4)]
    n = 0
    while n < 230:
        u = rnd.random()
        near = min(min(abs(u - c), 1 - abs(u - c)) for c in heavy)
        if rnd.random() > 0.16 + 0.84 * math.exp(-(near / 0.045) ** 2):
            continue
        n += 1
        t = u * 2 * (w + h)  # once round the frame
        if t < w:
            a, way = np.array((t - w / 2, -h / 2)), np.array((0.0, -1.0))
        elif t < w + h:
            a, way = np.array((w / 2, t - w - h / 2)), np.array((1.0, 0.0))
        elif t < 2 * w + h:
            a, way = np.array((w / 2 - (t - w - h), h / 2)), np.array((0.0, 1.0))
        else:
            a, way = np.array((-w / 2, h / 2 - (t - 2 * w - h))), np.array((-1.0, 0.0))
        q = rnd.normal(0, 0.5)
        v = np.array((way[0] * math.cos(q) - way[1] * math.sin(q), way[0] * math.sin(q) + way[1] * math.cos(q)))
        far = 0.05 + rnd.exponential(0.16)
        r = float(np.clip(rnd.lognormal(math.log(0.0115), 0.62), 0.006, 0.062))
        p = a + v * far
        long_ = rnd.uniform(1.0, 1.35) if r > 0.03 else rnd.uniform(1.0, 2.4)
        k = 7
        for i in range(k):  # rounder at the near end, with a point the way it was going
            z = i / (k - 1)
            c = p + v * r * (long_ - 1) * 2.2 * z
            rr = r * (1 - z ** 1.6 * 0.8) if long_ > 1.05 else r
            c, rr = ((shape[1] / 2 + c[0] * M) * s, (shape[0] / 2 - c[1] * M) * s), rr * M * s
            d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), fill=255)
    return np.asarray(im.resize((shape[1], shape[0]), Image.LANCZOS), float) / 255


def make(id_):
    word, small, seed, press, lean = PRINTS[id_]
    rnd = np.random.default_rng(seed)
    m = art(word, small)
    sh = m.shape
    Y, X = np.mgrid[0:sh[0], 0:sh[1]]
    x, y = (X - sh[1] / 2) / M / 5.5, -(Y - sh[0] / 2) / M / 2.5  # -1..1 over the sole
    # rubber gives way: outlines wander a little and corners get round
    d = nd.distance_transform_edt(m > 0.5) - nd.distance_transform_edt(m <= 0.5)
    d = nd.gaussian_filter(d, 1.6)
    fine = 0.45 if small else 1.0  # the small line would not survive what the big letters can take
    fine = np.where((y < -0.32) & (y > -0.68) & (np.abs(x) < 0.84), fine, 1.0)
    d += ((noise(rnd, sh, 26, 4) - 0.5) * 7.0 + (noise(rnd, sh, 5, 2) - 0.5) * 3.2) * fine
    d += 11.0 * step(0.74, 0.92, noise(rnd, sh, 44, 2)) * (np.maximum(np.abs(X - sh[1] / 2) / M - sa.FRAMES[0][0] / 2, np.abs(Y - sh[0] / 2) / M - sa.FRAMES[0][1] / 2) > -0.14)  # pressed out
    ink = step(-1.2, 1.2, d + 1.0)
    # how hard it was pressed, and how much of the ground's grain it reached
    p = press + lean[0] * x + lean[1] * y + (noise(rnd, sh, 330, 3) - 0.5) * 0.55 - 0.16 * step(0.25, 1.0, noise(rnd, sh, 120, 2)) * step(14, 40, d)
    grain = noise(rnd, sh, 9, 4, 0.75)
    coarse = noise(rnd, sh, 46, 4, 0.6)
    dry = 0.62 * grain + 0.38 * coarse
    have = step(-0.10, 0.10, p + 0.10 - dry * 0.92)
    # places with no ink at all: bubbles, a worn patch, hairs and cuts in the rubber
    for _ in range(int(rnd.integers(26, 44))):
        cx, cy, r = rnd.uniform(0.06, 0.94) * sh[1], rnd.uniform(0.08, 0.92) * sh[0], 1.5 + rnd.exponential(3.4)
        have *= step(r - 1.4, r + 1.4, np.hypot((X - cx) * rnd.uniform(0.7, 1.0), Y - cy))
    wx, wy = rnd.uniform(-0.8, 0.8), rnd.uniform(-0.5, 0.5)
    worn = np.exp(-((x - wx) / 0.20) ** 2 - ((y - wy) / 0.34) ** 2) * noise(rnd, sh, 22, 3)
    have *= 1 - step(0.30, 0.52, worn)
    cut = Image.new("L", (sh[1], sh[0]))
    cd = ImageDraw.Draw(cut)
    for _ in range(7):
        a = np.array((rnd.uniform(0.08, 0.92) * sh[1], rnd.uniform(0.1, 0.9) * sh[0]))
        t, ln = rnd.uniform(0, math.pi), rnd.uniform(40, 210)
        pts = [tuple(a + np.array((math.cos(t + q * 0.35), math.sin(t + q * 0.35))) * ln * q) for q in np.linspace(0, 1, 7)]
        cd.line(pts, fill=255, width=int(rnd.integers(2, 4)))
    have *= 1 - 0.85 * nd.gaussian_filter(np.asarray(cut, float) / 255, 0.8)
    # ink is pressed out from under the letters and stands at their rims, and is missing just inside
    rim = np.exp(-(np.clip(d, -2, None) / (4.2 * np.sqrt(fine))) ** 2)
    pale = np.exp(-((d - 11.0) / 5.5) ** 2)
    thick = np.clip(0.60 + 0.34 * (p - 0.5) - 0.16 * pale + (noise(rnd, sh, 60, 4) - 0.5) * 0.45, 0.22, 1.0)
    have = np.maximum(have, 0.92 * rim * step(0.30, 0.55, p + 0.25 * coarse))
    dens = ink * have * np.maximum(thick, 0.95 * rim)
    # it bounced: a second, thin print beside the first, on one side only
    a = rnd.uniform(0, 2 * math.pi)
    off = np.array((math.sin(a), math.cos(a))) * rnd.uniform(9, 13)
    g2 = nd.shift(ink, off, order=1) * step(0.36, 0.72, noise(rnd, sh, 150, 3) + 0.22 * (x * math.cos(a) - y * math.sin(a))) * step(0.42, 0.62, 1 - grain * 0.75)
    dens = np.maximum(dens, 0.36 * g2 * (1 - ink * have))
    # the edge of the plate has caught some ink and rubbed it off
    w, h = sa.PAD
    q = np.maximum(np.abs(X - sh[1] / 2) / M - w / 2, np.abs(Y - sh[0] / 2) / M - h / 2) * M
    edge = np.exp(-(q / 2.2) ** 2) * step(0.60, 0.80, noise(rnd, sh, 170, 3) * 0.75 + noise(rnd, sh, 10, 2) * 0.35)
    dens = np.maximum(dens, 0.6 * edge)
    sp = splash(rnd, sh)
    dens = np.maximum(dens, sp * (0.72 + 0.28 * coarse))
    # nothing may touch the border of the picture
    b = np.minimum.reduce([X, Y, sh[1] - 1 - X, sh[0] - 1 - Y])
    dens *= step(3, 22, b)
    # thin ink is bright, thick ink dark
    dens = np.clip(dens, 0, 1)
    thin, deep = np.array((186, 30, 20.0)), np.array((104, 7, 6.0))
    t = step(0.25, 1.0, dens)[..., None]
    rgb = thin * (1 - t) + deep * t
    alpha = np.clip(dens * 1.25, 0, 1) ** 0.85 * 0.97
    # half the size, colours weighted by their alpha, and the ink colour carried on under the clear parts
    f = lambda q: q.reshape(H, SS, W, SS, *q.shape[2:]).mean((1, 3))
    al, pr = f(alpha), f(rgb * alpha[..., None])
    col = np.where(al[..., None] > 1e-3, pr / np.maximum(al, 1e-3)[..., None], 0)
    ix = nd.distance_transform_edt(al <= 0.02, return_distances=False, return_indices=True)
    col = col[tuple(ix)]
    return Image.fromarray(np.dstack([col, al * 255]).round().clip(0, 255).astype(np.uint8), "RGBA")


if __name__ == "__main__":
    out = next((a[6:] for a in sys.argv if a.startswith("--out=")), OUT)
    for i in [a for a in sys.argv[1:] if not a.startswith("--")] or list(PRINTS):
        im = make(i)
        path = os.path.join(out, "stamp_%s.png" % i)
        im.save(path, optimize=True)
        print(path, im.size, os.path.getsize(path) // 1024, "KB")
