"""Boxes for the mixing desk that core.py does not have: a three band compressor that also lifts what is quiet, a vocoder, ducking, gates, stutters."""
import os
import sys

import numpy as np
from numba import njit
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
from core import SR, db, ease, eq, g, rms, stereo  # noqa: E402


@njit(cache=True, fastmath=True)
def _updown(key, lo, hi, up, down, ca, cr, top, out):
    e = 0.0
    for i in range(len(key)):
        a = key[i]
        e += (a - e) * (ca if a > e else cr)
        v = 20 * np.log10(e + 1e-7)
        r = 0.0
        if v > hi:
            r = -(v - hi) * down
        elif v < lo:
            r = min((lo - v) * up, top) * min(1.0, max(0.0, (v + 78.0) / 24.0))
        out[i] = 10 ** (r / 20)


def split(x, f1=140.0, f2=2600.0):
    """Three bands that add up to the original (no phase error: made by subtraction of zero-phase filters)."""
    lo = core.lp0(x, f1, 2)
    hi = x - core.lp0(x, f2, 2)
    return lo, x - lo - hi, hi


def ott(x, depth=0.5, gains=(0.0, 0.0, 0.0), f=(140.0, 2600.0), lo=-30.0, hi=-20.0, att=(12.0, 6.0, 2.5), rel=(160.0, 110.0, 70.0), top=18.0, lift=1.0):
    """Every band is pressed towards the same level from both sides. Level in = level out."""
    x = stereo(np.asarray(x, dtype=np.float64))
    r = rms(x)
    y = x / r * 0.08
    out = np.zeros_like(y)
    for b, q, a, t in zip(split(y, *f), gains, att, rel):
        k = np.abs(b).max(axis=1)
        c = np.empty(len(k))
        _updown(k, lo, hi, 0.6 * depth * lift, 0.75 * depth, 1 - np.exp(-1 / (a * SR / 1000)), 1 - np.exp(-1 / (t * SR / 1000)), top, c)
        out += b * c[:, None] * g(q)
    return out / rms(out) * r


def vocode(m, carrier, bands=28, lo=90.0, hi=11000.0, fast=70.0, hiss=0.9, seed=11):
    """The words in m, spoken by the carrier; noise takes over where a mouth would hiss. Mono."""
    n = min(len(m), len(carrier))
    m, c = m[:n], core.mono(carrier)[:n]
    ns = core.noise(n, seed)
    f = np.geomspace(lo, hi, bands + 1)
    out = np.zeros(n)
    lpf = signal.butter(2, fast, fs=SR, output="sos")
    for a, b in zip(f[:-1], f[1:]):
        s = signal.butter(2, [a / 1.03, min(b * 1.03, SR * 0.48)], "bandpass", fs=SR, output="sos")
        e = np.sqrt(np.maximum(signal.sosfiltfilt(lpf, signal.sosfilt(s, m) ** 2), 0))
        k = np.clip((a - 3000) / 2500, 0, 1) * hiss
        w = signal.sosfilt(s, c)
        w = w / (np.std(w) + 1e-9) * (1 - k)
        if k:
            z = signal.sosfilt(s, ns)
            w = w + z / np.std(z) * k
        out += w * e
    return out


def ducker(n, hits, depth=0.9, hold=0.02, back=0.16, ahead=0.004, power=1.0):
    """Gain curve that makes room for the kicks. hits: [(second, strength 0..1, length s or None)]."""
    c = np.ones(n)
    a = int(ahead * SR)
    for h in hits:
        t, s = h[0], h[1]
        ln = h[2] if len(h) > 2 and h[2] else None
        hd = int(hold * SR)
        bk = int((min(back, max(0.04, ln - hold)) if ln else back) * SR)
        shape = np.concatenate([1 - ease(a), np.zeros(hd), ease(bk) ** power])
        v = 1 - depth * s * (1 - shape)
        i = int(round(t * SR)) - a
        j0, j1 = max(0, -i), min(len(v), n - i)
        if j1 > j0:
            c[i + j0: i + j1] = np.minimum(c[i + j0: i + j1], v[j0:j1])
    return c


def chop(x, step_s, pattern, open_=0.55, edge=0.002):
    """Rhythmic gate: pattern of digits 0..9 (level), one per step."""
    n = len(x)
    st = int(round(step_s * SR))
    w = np.zeros(n)
    for i in range(0, n // st + 1):
        c = pattern[i % len(pattern)]
        if c not in "-0":
            w[i * st: i * st + int(st * (1.0 if c == "=" else open_))] = 1.0 if c in "x=" else int(c) / 9.0
    k = np.hanning(max(3, int(edge * 2 * SR)))
    w = np.convolve(w, k / k.sum(), "same")
    return x * (w if x.ndim == 1 else w[:, None])


def stutter(x, at, step, times, shrink=1.0, pitch=0.0, decay=0.0):
    """Catches the piece that begins at `at` (s) and repeats it. Returns the piece only: times * step s long."""
    i = int(at * SR)
    out, st = [], step
    for k in range(times):
        n = int(st * SR)
        p = x[i: i + n]
        if pitch:
            p = core.fit(core.tape(x[i: i + int(n * 2 ** (pitch * k / 12)) + 8], 2 ** (pitch * k / 12)), n)
        out.append(core.ends(p, 0.5, 2) * g(-decay * k))
        st *= shrink
    return np.concatenate(out)


def tapestop(x, at, sec, curve=1.4):
    """The motor is switched off at `at`: pitch and speed fall to nothing within sec. Same length as x, silence after it."""
    i, n = int(at * SR), int(sec * SR)
    v = np.maximum(1 - np.linspace(0, 1, n) ** curve, 0.0)
    y = core.tape(np.asarray(x[max(0, i - 4):], dtype=np.float64), v, start=4.0 if i >= 4 else 0.0)
    y = core.ends(y, 0, min(60, sec * 300))
    out = np.array(x, dtype=np.float64)
    out[i:] = 0
    m = min(n, len(out) - i)
    out[i: i + m] = y[:m]
    return out


def shuffle(x, step, order):
    """Cuts x into slices of step seconds and plays them in another order (None is silence, negative is backwards: -1 is slice 0 reversed)."""
    n = int(round(step * SR))
    out = np.zeros((n * len(order),) + x.shape[1:])
    for i, k in enumerate(order):
        if k is None:
            continue
        rev = k < 0
        s = x[(-k - 1 if rev else k) * n:][:n]
        if len(s):
            s = core.ends(s[::-1] if rev else s, 0.7, 2)
            out[i * n: i * n + len(s)] = s
    return out


def slices(x, step_s, order, semis=None, edge=1.5, gate=0.92):
    """Chops a word: order holds the start of every slice in seconds (None: silence, negative: that place backwards), semis their pitches."""
    n = int(round(step_s * SR))
    out = np.zeros((n * len(order),) + x.shape[1:])
    for i, a in enumerate(order):
        if a is None:
            continue
        sp = 2 ** ((semis[i] if semis else 0) / 12)
        j = int(abs(a) * SR)
        s = np.asarray(x[j: j + int(n * sp) + 16], dtype=np.float64)
        if a < 0:
            s = s[::-1]
        s = core.fit(core.tape(s, sp), n) if sp != 1 else core.fit(s, n)
        s[int(n * gate):] = 0
        out[i * n: i * n + n] = core.ends(s, edge, edge) if gate >= 1 else core.fit(core.ends(s[: int(n * gate)], edge, edge * 2), n)
    return out


def crush(x, rate=9000.0, bits=7, mix=1.0):
    i = (np.floor(np.arange(len(x)) * rate / SR) * SR / rate).astype(int)
    y = x[i]
    p = core.peak(x) + 1e-9
    y = np.round(y / p * 2 ** (bits - 1)) / 2 ** (bits - 1) * p
    return mix * y + (1 - mix) * x


def auto(n, *pts):
    """Automation in dB between (second, dB)."""
    return g(np.interp(np.arange(n) / SR, [p for p, _ in pts], [v for _, v in pts]))
