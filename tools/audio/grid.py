"""How exactly do the kicks of a track sit on its beat? Needed where the game moves to the music.
python -I tools/audio/grid.py file bpm first_beat [from= to= skip=]      times in seconds, prints the error of every kick
The ruler is the track's own average kick attack: each beat is slid along it until it fits best."""
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
from dsp import SR  # noqa: E402

BANDS = {"attack": (1000, 8000, 1.0), "body": (90, 400, 3.0)}


def curve(m, band):
    """Loudness curve of one band in dB-like steps, one value per sample."""
    lo, hi, ms = BANDS[band]
    s = signal.butter(3, [lo, hi], "bandpass", fs=SR, output="sos")
    e = signal.sosfiltfilt(s, m) ** 2
    n = int(ms * SR / 1000) | 1
    k = signal.windows.hann(n)
    e = signal.fftconvolve(e, k / k.sum(), "same")
    return 0.5 * np.log(np.maximum(e, 0) + 1e-6)


def fit(c, at, reach=0.015, pre=0.025, post=0.035, rounds=4):
    """at: expected times in seconds. Returns lag in ms (later = positive) and how well each one fits (1 = the same)."""
    L, R, M = int(pre * SR), int(post * SR), int(reach * SR)
    p = np.round(np.asarray(at) * SR).astype(int)
    ok = (p - L - M >= 0) & (p + R + M < len(c))
    seg = np.stack([c[i - L - M: i + R + M] for i in p[ok]])
    n = L + R
    lag = np.zeros(len(seg), int)
    q = np.zeros(len(seg))
    for _ in range(rounds):
        cut = np.stack([s[M + l: M + l + n] for s, l in zip(seg, lag)])
        t = np.median(cut, axis=0)
        t = (t - t.mean()) / (np.std(t) * n + 1e-9)
        for i, s in enumerate(seg):
            cs, cs2 = np.cumsum(np.insert(s, 0, 0)), np.cumsum(np.insert(s * s, 0, 0))
            mean = (cs[n:] - cs[:-n]) / n
            sd = np.sqrt(np.maximum((cs2[n:] - cs2[:-n]) / n - mean ** 2, 1e-9))
            r = np.correlate(s, t, "valid") / sd
            lag[i] = int(np.argmax(r[: 2 * M + 1])) - M
            q[i] = r[lag[i] + M]
        lag = np.clip(lag - int(np.median(lag)), -M, M)      # the ruler itself stays where it is
    full = np.full(len(p), np.nan)
    fq = np.zeros(len(p))
    full[ok], fq[ok] = lag / SR * 1000, q
    return full, fq, t


def start(tpl, pre=0.025):
    """Milliseconds after the beat at which the average attack sets in: the foot of its steepest rise."""
    d = np.gradient(tpl)
    top = int(np.argmax(d))
    j = top
    while j > 0 and d[j] > 0.3 * d[top]:
        j -= 1
    return (j / SR - pre) * 1000


def main():
    a = sys.argv[1:]
    opt = dict(v.split("=") for v in a if "=" in v)
    f, bpm, first = [v for v in a if "=" not in v][:3]
    m = dsp.decode(f)
    m = m.mean(axis=1) if m.ndim > 1 else m
    P = 60 / float(bpm)
    n = int((len(m) / SR - float(first)) / P)
    i = np.arange(n)
    t = float(first) + i * P
    use = (t >= float(opt.get("from", 0))) & (t <= float(opt.get("to", 1e9)))
    for band in BANDS:
        lag, q, tpl = fit(curve(np.asarray(m, dtype=np.float64), band), t[use])
        g = (q > 0.85) & np.isfinite(lag)
        k = np.polyfit(i[use][g], lag[g], 1)
        r = lag[g] - np.polyval(k, i[use][g])
        print("%-7s %d of %d beats have a clear kick; tempo that fits them %.4f bpm; scatter %.2f ms, worst %.2f ms, drift over the whole %.2f ms; it sets in %.1f ms after the beat"
              % (band, g.sum(), use.sum(), 60 / (P + k[0] / 1000), r.std(), np.abs(r).max(), k[0] * (i[use][g].max() - i[use][g].min()), start(tpl)))


if __name__ == "__main__":
    main()
