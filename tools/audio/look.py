"""Look at sounds: prints measurements and draws contact sheets (waveform over spectrogram) so they can be judged without
playing them.
Run:  python -I tools/audio/look.py sheet <out.png> <key-or-file>[@from-to] ...
      python -I tools/audio/look.py stats <key-or-file> ...
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from scipy import signal  # noqa: E402

import dsp  # noqa: E402

SR = dsp.SR
FONT = ImageFont.load_default(size=12)
# dark to bright, readable steps
STOPS = np.array([[8, 8, 14], [40, 20, 80], [130, 30, 100], [225, 80, 50], [250, 180, 60], [255, 255, 215]], dtype=float)
LUT = np.stack([np.interp(np.linspace(0, 1, 256), np.linspace(0, 1, 6), STOPS[:, i]) for i in range(3)], 1).astype(np.uint8)


def spec(x, w, h, fmin=50.0, fmax=20000.0, span=75.0):
    n = 2048
    if len(x) < n:
        x = np.pad(x, (0, n - len(x)))
    hop = max(32, len(x) // (w * 2))
    f, t, S = signal.stft(x, SR, "hann", n, n - hop if hop < n else 0, nfft=n, padded=True, boundary="zeros")
    P = np.abs(S) ** 2
    # columns
    cols = np.linspace(0, P.shape[1], w + 1).astype(int)
    P = np.stack([P[:, a:max(b, a + 1)].max(axis=1) for a, b in zip(cols[:-1], cols[1:])], 1)
    edges = np.geomspace(fmin, fmax, h + 1)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        i0, i1 = np.searchsorted(f, [lo, hi])
        if i1 <= i0:
            k = (lo + hi) / 2 / (SR / n)
            i = int(k)
            rows.append(P[i] * (1 - (k - i)) + P[min(i + 1, len(f) - 1)] * (k - i))
        else:
            rows.append(P[i0:i1].max(axis=0))
    D = 10 * np.log10(np.array(rows)[::-1] + 1e-14)
    top = np.max(D)
    v = np.clip((D - top + span) / span, 0, 1)
    return LUT[(v * 255).astype(np.uint8)]


def centroid(x):
    P = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = f > 40
    return float(np.sum(f[m] * P[m]) / (np.sum(P[m]) + 1e-20))


def parse(arg):
    a = b = None
    if "@" in arg:
        arg, r = arg.rsplit("@", 1)
        a, b = [float(v) if v else None for v in r.split("-")]
    return arg, a, b


def get(arg):
    key, a, b = parse(arg)
    return key, dsp.load(key, a, b), a or 0.0


def cell(img, d, x0, y0, w, h, arg):
    try:
        key, x, t0 = get(arg)
    except Exception as e:  # noqa: BLE001
        d.text((x0, y0), "%s: %s" % (arg, e), fill=(255, 90, 90), font=FONT)
        return
    name = os.path.splitext(os.path.basename(key))[0] if os.path.exists(key) else key
    sec = len(x) / SR
    lab = "%s  %.2fs  %.0f LUFS  pk %.0f  c %.0f" % (name[:46], sec, dsp.loud(x), dsp.peak_db(x), centroid(x))
    d.text((x0 + 2, y0), lab, fill=(235, 235, 235), font=FONT)
    wh = 30
    # waveform
    cols = np.linspace(0, len(x), w + 1).astype(int)
    p = np.max(np.abs(x)) + 1e-9
    mid = y0 + 16 + wh // 2
    for i, (a, b) in enumerate(zip(cols[:-1], cols[1:])):
        s = x[a:max(b, a + 1)]
        d.line([(x0 + i, mid - s.max() / p * wh / 2), (x0 + i, mid - s.min() / p * wh / 2)], fill=(110, 200, 120))
    sh = h - 16 - wh - 14
    img.paste(Image.fromarray(spec(x, w, sh)), (x0, y0 + 16 + wh))
    # frequency marks
    for fr in (100, 1000, 10000):
        y = y0 + 16 + wh + sh * (1 - np.log(fr / 50.0) / np.log(20000 / 50.0))
        d.line([(x0, y), (x0 + 5, y)], fill=(255, 255, 255))
    # time marks
    steps = [0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]
    st = next((s for s in steps if sec / s <= 12), 60)
    k = np.ceil(t0 / st) * st
    while k <= t0 + sec:
        xx = x0 + (k - t0) / sec * w
        d.line([(xx, y0 + h - 14), (xx, y0 + h - 10)], fill=(200, 200, 200))
        d.text((xx + 2, y0 + h - 14), ("%.2f" % k).rstrip("0").rstrip(".") if k else "0", fill=(170, 170, 170), font=FONT)
        k += st


def sheet(out, args, ncol=2, cw=740, chh=150):
    nrow = (len(args) + ncol - 1) // ncol
    img = Image.new("RGB", (ncol * (cw + 10), nrow * (chh + 4)), (24, 24, 28))
    d = ImageDraw.Draw(img)
    for i, a in enumerate(args):
        cell(img, d, (i % ncol) * (cw + 10) + 4, (i // ncol) * (chh + 4), cw, chh, a)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out)


def stats(args):
    for a in args:
        try:
            key, x, t0 = get(a)
        except Exception as e:  # noqa: BLE001
            print(a, "MISSING", e)
            continue
        ev = dsp.events(x)
        print("%-18s %7.2fs loud %6.1f peak %5.1f cent %5.0f | %s" % (
            key[-18:], len(x) / SR, dsp.loud(x), dsp.peak_db(x), centroid(x),
            " ".join("%.2f-%.2f(%.0f,%.0f)" % (s + t0, e + t0, dsp.loud(x[int(s * SR):int(e * SR) + 1]),
                                              centroid(x[int(s * SR):int(e * SR) + 64])) for s, e in ev[:40])))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "sheet":
        sheet(sys.argv[2], sys.argv[3:])
    elif sys.argv[1] == "sheet3":
        sheet(sys.argv[2], sys.argv[3:], 3, 500, 130)
    else:
        stats(sys.argv[2:])
