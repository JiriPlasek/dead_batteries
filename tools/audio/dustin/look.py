"""Pictures instead of ears: a constant-Q style spectrogram with waveform, bar grid and loudness curve. python -I look.py out.png file[@from-to] ... [--bpm 174 --off 0.0]"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy import signal  # noqa: E402

import core  # noqa: E402

SR = core.SR


def decode(path, a=None, b=None):
    c = ["ffmpeg", "-v", "error", "-nostdin"] + (["-ss", str(a)] if a else []) + (["-t", str(b - (a or 0))] if b else []) + ["-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)


def _map(v):
    """Dark blue, violet, orange, white."""
    p = np.array([[4, 4, 20], [40, 14, 90], [140, 30, 110], [235, 90, 50], [255, 190, 60], [255, 255, 235]], dtype=np.float64)
    u = np.clip(v, 0, 1) * (len(p) - 1)
    i = np.minimum(u.astype(int), len(p) - 2)
    f = (u - i)[..., None]
    return (p[i] * (1 - f) + p[i + 1] * f).astype(np.uint8)


def spectro(x, w=1500, h=420, lo=25.0, hi=20000.0, rng_db=70.0, top=None):
    """Two window lengths: long below 400 Hz, short above, so that both notes and hits can be seen."""
    m = core.mono(x)
    f = np.geomspace(lo, hi, h)
    img = np.zeros((h, w))
    for nper, a, b in ((8192, 0, 200), (4096, 200, 800), (1024, 800, 1e9)):
        hop = max(1, min(nper // 4, len(m) // w))
        y = np.pad(m, (nper // 2, nper))
        k = np.arange(0, len(m), hop)
        k = k[np.linspace(0, len(k) - 1, min(len(k), w * 2)).astype(int)]
        win = signal.windows.hann(nper)
        z = np.stack([np.abs(np.fft.rfft(y[i: i + nper] * win)) for i in k], axis=1) / win.sum() * np.sqrt(nper)
        ff = np.fft.rfftfreq(nper, 1 / SR)
        s = (f >= a) & (f < b)
        if not s.any():
            continue
        r = np.empty((s.sum(), z.shape[1]))
        for j, c in enumerate(f[s]):
            i0, i1 = np.searchsorted(ff, c * 2 ** (-1 / 48)), np.searchsorted(ff, c * 2 ** (1 / 48))
            r[j] = z[i0: max(i1, i0 + 1)].max(axis=0) if i1 > i0 + 1 else z[min(i0, len(z) - 1)] * 0.5 + z[max(i0 - 1, 0)] * 0.5
        e = np.linspace(0, r.shape[1], w + 1).astype(int)
        img[s] = np.stack([r[:, e[i]: max(e[i + 1], e[i] + 1)].max(axis=1) for i in range(w)], axis=1)
    d = 20 * np.log10(img + 1e-9) + 3 * np.log2(f / 1000)[:, None] * 0.5
    top = d.max() if top is None else top
    return _map((d - top + rng_db) / rng_db)[::-1], f


def picture(x, title="", bpm=None, off=0.0, w=1500, h=420, wave=90, **k):
    a, f = spectro(x, w, h, **k)
    im = Image.new("RGB", (w + 46, h + wave + 18), (12, 12, 16))
    im.paste(Image.fromarray(a), (46, 16))
    d = ImageDraw.Draw(im)
    for v in (30, 50, 100, 200, 500, 1000, 2000, 5000, 10000):
        y = 16 + h - 1 - int(np.interp(np.log(v), np.log(f), np.arange(h)))
        d.text((4, y - 5), str(v) if v < 1000 else "%dk" % (v // 1000), fill=(170, 170, 170))
        d.line([(46, y), (52, y)], fill=(255, 255, 255))
    m = x if x.ndim == 2 else core.stereo(x)
    e = np.linspace(0, len(m), w + 1).astype(int)
    c = 16 + h + wave // 2
    for i in range(w):
        s = m[e[i]: max(e[i + 1], e[i] + 1)]
        d.line([(46 + i, c - s.max() * wave / 2.05), (46 + i, c - s.min() * wave / 2.05)], fill=(90, 160, 220))
        r = np.sqrt((s ** 2).mean())
        d.line([(46 + i, c - r * wave / 2.05), (46 + i, c + r * wave / 2.05)], fill=(190, 225, 255))
    if bpm:
        b = 60.0 / bpm
        t, i = off, 0
        while t < len(m) / SR:
            q = 46 + int(t * SR / len(m) * w)
            d.line([(q, 16), (q, 16 + h + wave)], fill=(255, 255, 255) if i % 4 == 0 else (90, 90, 90))
            t += b
            i += 1
    d.text((50, 2), title + "   %.1f s, %.1f LUFS, peak %.1f dB" % (len(m) / SR, core.lufs(m), core.db(core.peak(m))), fill=(255, 255, 255))
    return im


def sheet(ims, out):
    w, h = max(i.width for i in ims), sum(i.height for i in ims)
    s = Image.new("RGB", (w, h))
    y = 0
    for i in ims:
        s.paste(i, (0, y))
        y += i.height
    s.save(out)


if __name__ == "__main__":
    av = sys.argv[1:]
    bpm = float(av[av.index("--bpm") + 1]) if "--bpm" in av else None
    off = float(av[av.index("--off") + 1]) if "--off" in av else 0.0
    ims = []
    skip = {i + 1 for i, v in enumerate(av) if v in ("--bpm", "--off")} | {i for i, v in enumerate(av) if v in ("--bpm", "--off")}
    for i, p in enumerate(av[1:], 1):
        if i in skip:
            continue
        a = b = None
        if "@" in p:
            p, r = p.rsplit("@", 1)
            a, b = (float(q) for q in r.split("-"))
        ims.append(picture(decode(p, a, b), os.path.basename(p) + (" @%g-%g" % (a, b) if b else ""), bpm, off, h=300 if len(av) > 4 else 420))
    sheet(ims, av[0])
