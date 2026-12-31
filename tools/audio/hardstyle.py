"""The instruments of Dustin's party speaker: hard kicks, screaming saws, a church and a robot, all on an exact grid.

Every sound is calculated here, with three exceptions: organ, harpsichord and strings are played on the soundfont of
band.py, the choir comes from singers.py, and the robot starts as Kokoro-82M (see make_voice.py) before it goes through
a vocoder. The music itself is in dies_irae.py, build_boss3.py turns it into the game files."""
import os
import sys

import numpy as np
from numba import njit
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
from dsp import SR, g  # noqa: E402

OS = 8                       # anything that is clipped hard is calculated at this many times the sample rate


def hz(semi, octave=4):
    """Semitones above A; octave 4 is the A at 440 Hz."""
    return 440.0 * 2.0 ** (octave - 4 + semi / 12.0)


def low(semi):
    """The same note where the kick and the bass live, 46 to 87 Hz."""
    s = semi % 12
    return hz(s - 12 if s > 8 else s, 1)


# --- filters and clipping at any sample rate ----------------------------------------------------------------------------

def eq(x, *bands, fs=SR):
    """bands: ("bell", Hz, dB, q), ("low", Hz, dB), ("high", Hz, dB), ("lp" or "hp", Hz, order)."""
    out = []
    for kind, f, a, *q in bands:
        if kind in ("lp", "hp"):
            out.append(signal.butter(a, f, "lowpass" if kind == "lp" else "highpass", fs=fs, output="sos"))
            continue
        A, w = 10 ** (a / 40), 2 * np.pi * f / fs
        c, s = np.cos(w), np.sin(w)
        if kind == "bell":
            al = s / (2 * q[0])
            b = [1 + al * A, -2 * c, 1 - al * A]
            d = [1 + al / A, -2 * c, 1 - al / A]
        else:
            r, k = 2 * np.sqrt(A) * s / 2 * np.sqrt(2.0), 1 if kind == "high" else -1
            b = [A * ((A + 1) + k * (A - 1) * c + r), -2 * k * A * ((A - 1) + k * (A + 1) * c), A * ((A + 1) + k * (A - 1) * c - r)]
            d = [(A + 1) - k * (A - 1) * c + r, 2 * k * ((A - 1) - k * (A + 1) * c), (A + 1) - k * (A - 1) * c - r]
        out.append(np.array([[b[0] / d[0], b[1] / d[0], b[2] / d[0], 1.0, d[1] / d[0], d[2] / d[0]]]))
    return signal.sosfilt(np.concatenate(out), x, axis=0)


def clip(x, drive=0.0, bias=0.0, hard=4.0):
    """hard = 2 rounds softly like a valve, 8 is close to a flat cut."""
    f = lambda v: v / (1 + np.abs(v) ** hard) ** (1 / hard)
    return f(x * g(drive) + bias) - f(bias)


def down(x, k=OS):
    return signal.resample_poly(x, 1, k, axis=0, window=("kaiser", 9.0))


def squash(x, thr=-24.0, ratio=4.0, att_ms=3.0, rel_ms=80.0):
    """Compressor with one gain for both sides, so that nothing wanders."""
    x = np.asarray(x, dtype=np.float64)
    p = np.abs(x).max() + 1e-9
    k = np.abs(x) / p if x.ndim == 1 else np.abs(x).max(axis=1) / p
    c = [1 - np.exp(-1 / (v * SR / 1000)) for v in (att_ms, rel_ms)]
    y = [dsp._comp(np.ascontiguousarray(v), k, thr, ratio, c[0], c[1], 6.0) for v in (x[:, None] if x.ndim == 1 else x).T]
    return y[0] if x.ndim == 1 else np.stack(y, axis=1)


def ease(n):
    return 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, max(n, 1)))


def ends(x, a_ms, b_ms):
    x = np.array(x, dtype=np.float64)
    for n, s in ((int(a_ms * SR / 1000), 1), (int(b_ms * SR / 1000), -1)):
        n = min(n, len(x))
        if n > 1:
            w = ease(n) if x.ndim == 1 else ease(n)[:, None]
            if s > 0:
                x[:n] *= w
            else:
                x[-n:] *= w[::-1]
    return x


# --- kick and bass ------------------------------------------------------------------------------------------------------

_memo = {}


def _grit(n, seed, lo, hi, fs):
    r = np.random.default_rng(seed)
    x = signal.resample_poly(r.standard_normal(n // OS + 2), OS, 1)[:n]
    return eq(x, ("hp", lo, 2), ("lp", hi, 2), fs=fs)


# how the pitch falls (a over ta, b over tb), drive of the round part, folds of the middle at first and later, its level at
# first and later, its top in Hz, how much of it is hiss
KICKS = {"doom": dict(a=250, ta=.017, b=80, tb=.042, drive=12, k0=26, k1=11, m0=.66, m1=.62, top=1500, hiss=.22),
         "raw": dict(a=260, ta=.017, b=75, tb=.045, drive=13, k0=30, k1=13, m0=.70, m1=.64, top=7000, hiss=.24),
         "french": dict(a=300, ta=.020, b=90, tb=.050, drive=16, k0=34, k1=17, m0=.82, m1=.76, top=9000, hiss=.28),
         "hell": dict(a=330, ta=.022, b=120, tb=.060, drive=20, k0=42, k1=24, m0=1.0, m1=.95, top=11000, hiss=.36),
         "saw": dict(a=300, ta=.018, b=90, tb=.045, drive=18, k0=38, k1=15, m0=.95, m1=.45, top=8000, hiss=.30)}


def kick(root, sec, kind="raw", top=None):
    """Three things one after the other: five clean milliseconds of click, a blow that falls onto its note, a torn tail that
    holds it. doom: the tail rolls on in sixteenths. raw: hardstyle, one long tail. french: shorter and louder, for 200 beats
    a minute. hell: the same with everything turned up. saw: the tail screams, two octaves above the note. top: Hz, for a kick
    behind a wall."""
    key = (round(root, 3), int(sec * SR), kind, top)
    if key in _memo:
        return _memo[key]
    P = KICKS[kind]
    fs = SR * OS
    n = int(sec * SR) * OS
    t = np.arange(n) / fs
    e = lambda tau: np.exp(-t / tau)
    z = min(1.0, (sec / 0.21) ** 0.8)                                                             # a short kick has to reach its note as well
    s = np.sin(2 * np.pi * np.cumsum(root + P["a"] * e(P["ta"] * z) + P["b"] * e(P["tb"] * z) + 2600 * e(0.0024)) / fs)
    # round and solid, and on its note sooner than the rest, or the blow would have no weight
    u = np.sin(2 * np.pi * np.cumsum(root + 0.72 * P["a"] * e(0.60 * z * P["ta"]) + 0.8 * P["b"] * e(0.70 * z * P["tb"]) + 900 * e(0.0020)) / fs)
    under = clip(eq(clip(u, P["drive"], 0.10, 2.5), ("lp", 210, 2), fs=fs), 4, 0.0, 4.0)
    # how loud and how open it is at every moment
    if kind == "doom":
        q = sec / 4
        lv = np.exp(-np.maximum(t - 0.045, 0) / 0.030)
        op = lv.copy()
        for i, a in ((1, 0.68), (2, 0.74), (3, 0.82)):
            u = t - i * q
            on = (u >= 0) & (u < q)
            v = np.minimum(u / 0.007, 1) * (0.14 + 0.86 * np.exp(-u / 0.042)) * np.clip((q - u) / 0.012, 0, 1)
            lv = np.where(on, np.maximum(lv, a * v), lv)
            op = np.where(on, np.maximum(op, 0.50 * np.exp(-u / 0.035)), op)
    else:
        lv = 0.72 + 0.28 * np.exp(-np.maximum(t - 0.035, 0) / 0.05)
        op = e(0.10)
    # the middle: the same wave folded over many times, which speaks like a vowel that closes, plus the hiss of a small hard room
    hiss = _grit(n, int(root * 10) + len(kind), 600, 7000, fs) * np.minimum(t / 0.004, 1) * (0.5 * e(0.030) + P["hiss"])
    mid = np.sin((P["k1"] + (P["k0"] - P["k1"]) * op) * s + 0.6) + hiss
    mid = clip(eq(mid, ("hp", 190, 2), ("bell", 420, 3, 0.8), ("bell", 950, 4, 0.9), ("bell", 2600, 4, 1.0), fs=fs), 11, 0.08, 3.0)
    w = np.clip(op, 0, 1) ** 0.7
    mid = eq(mid, ("hp", 150, 2), ("lp", 9500, 2), fs=fs) * w + eq(mid, ("hp", 150, 2), ("lp", P["top"], 2), fs=fs) * (1 - w)
    head = clip(clip(s, 16, 0.1, 2.5) + 0.5 * hiss, 5, 0.0, 5.0) * e(0.032)                      # the first moment stays whole
    x = under * lv * (1 - 0.25 * e(0.010)) + mid * lv * (P["m1"] + (P["m0"] - P["m1"]) * e(0.07)) * (1 - 0.5 * e(0.012)) + 1.25 * head
    if kind == "saw":
        z = np.zeros((n, 2))
        f = 4 * root * 2 ** ((7 * e(0.020) + 0.35 * np.sin(2 * np.pi * 27 * t)) / 12) / fs
        for i, c in enumerate((-9, 0, 8)):
            _saw(f, 2.0 ** (c / 1200), 0.3 * i, 0.5, 0.0, z)
        z = z[:, 0]
        c = 850 + 2400 * np.exp(-((t - 0.075) / 0.055) ** 2)
        z = clip(sweep(z, c, 2.2, "band", fs) + 0.7 * sweep(z, 2.3 * c, 3.0, "band", fs) + 0.25 * z, 17, 0.1, 2.5)
        x = 0.85 * x + 0.78 * eq(z, ("hp", 260, 2), ("lp", 9000, 2), fs=fs) * np.clip((t - 0.022) / 0.030, 0, 1) ** 2 * (0.80 + 0.20 * e(0.12))
    # the knock on its own: a short tone in the key, which small speakers can play as well
    k = np.sin(2 * np.pi * np.cumsum(root * 8 * (1 + 1.6 * e(0.006))) / fs) * np.minimum(t / 0.0004, 1) * e(0.020)
    x = clip(x + 0.5 * clip(k, 12, 0.1, 3.0) * e(0.030), 7 if kind in ("hell", "saw") else 4, 0.0, 6.0)
    y = down(eq(x, ("hp", 30, 2), ("bell", 190, -2.5, 1.0), ("lp", 15000, 4), fs=fs))
    # and in front of it something that no distortion has touched
    t = np.arange(len(y)) / SR
    a = np.minimum(t / 0.0002, 1)
    y = y / np.max(np.abs(y[: int(0.05 * SR)]))
    y += 0.55 * np.sin(2 * np.pi * np.cumsum(1700 + 5200 * np.exp(-t / 0.0012)) / SR) * a * np.exp(-t / 0.0017)
    y += 0.16 * eq(np.random.default_rng(5).standard_normal(len(y)), ("hp", 3500, 2), ("lp", 14000, 2)) * a * np.exp(-t / 0.0014)
    if top:
        y = eq(y, ("lp", top, 2))
    y = ends(y, 0.0, 9.0)
    y /= np.max(np.abs(y[: int(0.05 * SR)]))
    _memo[key] = y
    return y


def punch(root, sec, kind="french"):
    """The second blow, on the off-beat between two kicks: no click, all bass and bite."""
    key = (round(root, 3), int(sec * SR), "punch", kind)
    if key in _memo:
        return _memo[key]
    fs = SR * OS
    n = int(sec * SR) * OS
    t = np.arange(n) / fs
    ph = 2 * np.pi * np.cumsum(root * (1 + 0.9 * np.exp(-t / 0.010))) / fs
    s = np.sin(ph)
    under = clip(eq(clip(s + 0.6 * np.sin(2 * ph + 0.9), 10, 0.12, 2.5), ("lp", 240, 2), fs=fs), 4, 0.0, 4.0)
    mid = np.sin((9 + 16 * np.exp(-t / 0.030) + 8 * t / sec) * s + 0.9) + 0.2 * _grit(n, int(root * 7), 600, 7000, fs)
    mid = clip(eq(mid, ("hp", 200, 2), ("bell", 500, 3, 0.8), ("bell", 1100, 5, 0.9), ("bell", 2200, 4, 1.0), fs=fs), 11, 0.08, 3.0)
    mid = eq(mid, ("hp", 180, 2), ("lp", 8000 if kind == "hell" else 5500, 2), fs=fs)
    x = clip(under + mid * (0.85 if kind == "hell" else 0.66), 4, 0.0, 6.0) * (0.80 + 0.20 * np.exp(-t / 0.04))
    y = ends(down(eq(x, ("hp", 32, 2), ("bell", 190, -2, 1.0), fs=fs)), 2.5, 8.0)
    y /= np.max(np.abs(y))
    _memo[key] = y
    return y


# --- saws ---------------------------------------------------------------------------------------------------------------

@njit(cache=True)
def _saw(f, ratio, ph, gl, gr, out):
    """One sawtooth with its corners rounded so that it does not alias. f: cycles per sample."""
    for i in range(len(f)):
        d = f[i] * ratio
        ph += d
        if ph >= 1.0:
            ph -= 1.0
        v = 2.0 * ph - 1.0
        if ph < d:
            u = ph / d
            v -= u + u - u * u - 1.0
        elif ph > 1.0 - d:
            u = (ph - 1.0) / d
            v -= u * u + u + u + 1.0
        out[i, 0] += gl * v
        out[i, 1] += gr * v


SPREAD = np.array([-0.1100, -0.0629, -0.0195, 0.0, 0.0199, 0.0622, 0.1075]) / 0.11


def supersaw(f, fs, seed, cents=17.0, octaves=((0, 1.0),), width=0.95):
    """Seven saws per note. f: pitch in Hz for every sample."""
    r = np.random.default_rng(seed)
    out = np.zeros((len(f), 2), dtype=np.float64)
    inc = np.asarray(f, dtype=np.float64) / fs
    for o, amp in octaves:
        pans = np.array([-1.0, 0.7, -0.4, 0.0, 0.4, -0.7, 1.0]) * width * (1 if o >= 0 else 0.3)
        for v in range(7):
            a = amp * (1.0 if v == 3 else 0.72)
            th = (pans[v] + 1) * np.pi / 4
            _saw(inc, 2.0 ** (o + SPREAD[v] * cents / 1200.0), r.random(), a * np.cos(th), a * np.sin(th), out)
    return out


def pitch_line(notes, n, fs, P, glide=0.010, vib=0.0):
    """notes: (beat, beats, Hz). Returns pitch and level for every sample: one voice sliding from note to note."""
    f = np.empty(n)
    a = np.zeros(n)
    last = None
    cur = notes[0][2]
    f[:] = cur
    for i, (b, d, h) in enumerate(notes):
        s, e = int(round(b * P * fs)), int(round((b + d) * P * fs))
        nxt = int(round(notes[i + 1][0] * P * fs)) if i + 1 < len(notes) else n
        t = np.arange(min(nxt, n) - s) / fs
        if last is not None:
            c = h * (last / h) ** np.exp(-t / glide)
        else:
            c = np.full(len(t), h)
        if vib and d >= 1:
            c = c * 2 ** (vib / 1200 * np.sin(2 * np.pi * 5.8 * t) * np.clip((t - 0.16) / 0.15, 0, 1))
        f[s: s + len(t)] = c
        m = min(e, n) - s
        env = np.ones(m)
        k = min(int(0.0035 * fs), m)
        env[:k] = ease(k)
        k = min(int(0.016 * fs), m)
        env[-k:] *= ease(k)[::-1] if nxt > e + 8 or i + 1 == len(notes) or abs(notes[i + 1][2] - h) < 1 else 1 - 0.5 * ease(k)
        a[s: s + m] = env
        last = h
    return f, a


# --- the song: layers in memory, everything placed by beat ----------------------------------------------------------------

class Song:
    def __init__(self, bpm, key, bars):
        self.bpm, self.key, self.bars = bpm, key, bars
        self.P = 60.0 / bpm                                   # seconds per beat
        self.n = int(round(bars * 4 * self.P * SR))
        self.size = self.n + 4 * SR
        self.bus = {}
        self.kicks = []                                       # (beat, how hard it pushes the others away 0..1)
        self.words = []                                       # (first beat, last beat, what the robot says)
        self.hush = []                                        # (first beat, last beat) in which even the echoes stop

    def at(self, beat):
        return int(round(beat * self.P * SR))

    def put(self, bus, beat, x, db=0.0, pan=0.0):
        b = self.bus.setdefault(bus, np.zeros((self.size, 2), dtype=np.float32))
        i = self.at(beat)
        x = np.asarray(x)
        if i < 0:
            x, i = x[-i:], 0
        x = x[: self.size - i]
        if x.ndim == 1:
            th = (pan + 1) * np.pi / 4
            x = np.stack([x * np.cos(th), x * np.sin(th)], axis=1) * np.sqrt(2)
        b[i: i + len(x)] += (x * g(db)).astype(np.float32)

    def kick(self, beat, beats, root, kind, db=0.0, push=1.0, gap=0.010, top=None):
        self.put("kick", beat, kick(low(root + self.key), beats * self.P - gap, kind, top), db)
        self.kicks.append((beat, push))

    def punch(self, beat, beats, root, kind, db=-2.0, push=0.45):
        self.put("kick", beat, punch(low(root + self.key), beats * self.P - 0.016, kind), db)      # a breath before the next kick
        self.kicks.append((beat, push))

    def silence(self, floor=-30.0):
        """Gain curve that shuts the church doors."""
        c = np.ones(self.size, dtype=np.float32)
        lo, r, o = g(floor), int(0.11 * SR), int(0.004 * SR)
        for a, b in self.hush:
            i, j = self.at(a), self.at(b)
            c[i: i + r] = lo ** np.linspace(0, 1, r)
            c[i + r: j - o] = lo
            c[j - o: j] = lo + (1 - lo) * ease(o)
        return c[:, None]

    def duck(self, depth, hold=0.045, back=0.13):
        """Gain curve that makes room for the kicks."""
        c = np.ones(self.size, dtype=np.float32)
        pre = int(0.012 * SR)
        h, r = int(hold * SR), int(back * SR)
        for b, push in self.kicks:
            lo = g(-depth * push)
            s = np.concatenate([1 - (1 - lo) * ease(pre), np.full(h, lo), lo + (1 - lo) * ease(r)])
            i = self.at(b) - pre
            if i < 0:
                s, i = s[-i:], 0
            s = s[: self.size - i]
            c[i: i + len(s)] = np.minimum(c[i: i + len(s)], s)
        return c[:, None]


# --- filters that move, echoes and rooms ------------------------------------------------------------------------------------

@njit(cache=True)
def _svf(x, fc, k, mode, out):
    """State variable filter with its own cutoff for every sample (already warped: tan(pi f / fs)). mode 0 low, 1 band, 2 high."""
    for c in range(x.shape[1]):
        a1 = a2 = 0.0
        for i in range(x.shape[0]):
            gg = fc[i]
            d = 1.0 / (1.0 + gg * (gg + k))
            hi = (x[i, c] - (gg + k) * a1 - a2) * d
            v1 = gg * hi
            band = v1 + a1
            a1 = band + v1
            v2 = gg * band
            lo = v2 + a2
            a2 = lo + v2
            out[i, c] = lo if mode == 0 else (band * k if mode == 1 else hi)


def sweep(x, f, q=0.9, mode="low", fs=SR):
    x = np.asarray(x, dtype=np.float64)
    m = x[:, None] if x.ndim == 1 else x
    out = np.empty(m.shape)
    fc = np.tan(np.pi * np.minimum(np.broadcast_to(f, len(m)), fs * 0.45) / fs)
    _svf(m, np.asarray(fc, dtype=np.float64).copy(), 1.0 / q, {"low": 0, "band": 1, "high": 2}[mode], out)
    return out[:, 0] if x.ndim == 1 else out


def hall(x, rt=1.8, pre=0.020, lo=350, hi=8000, seed=3):
    """Only the room's answer, wide, as loud as what goes in."""
    n = int(rt * 1.05 * SR)
    t = np.arange(n) / SR
    w = np.random.default_rng(seed).standard_normal((n, 2))
    m = np.clip(t / (rt * 0.5), 0, 1)[:, None]
    h = (eq(w, ("lp", hi, 1)) * (1 - m) + 1.5 * eq(w, ("lp", 1900, 2)) * m) * (10 ** (-3 * t / rt) * np.minimum(t / 0.02, 1) ** 0.5)[:, None]
    h = eq(h, ("hp", lo, 2))
    h /= np.sqrt(np.sum(h ** 2, axis=0))
    y = signal.fftconvolve(np.asarray(x, dtype=np.float32), h.astype(np.float32), axes=0)[: len(x)]
    d = int(pre * SR)
    return np.concatenate([np.zeros((d, 2), np.float32), y[:-d]])


def echo(x, sec, fb=0.42, times=5, lo=450, hi=5000):
    """Repeats that jump from side to side."""
    out = np.zeros_like(x)
    y = x
    for k in range(1, times + 1):
        d = int(round(k * sec * SR))
        y = y[:, ::-1]
        if d < len(x):
            out[d:] += y[: len(x) - d] * fb ** (k - 1)
    return eq(out, ("hp", lo, 1), ("lp", hi, 1)).astype(np.float32)


def chorus(x, depth=0.0022, base=0.008, rates=(0.61, 0.83, 1.07), wet=0.8):
    """Mono in, stereo out: three slowly moving copies on each side."""
    n = np.arange(len(x), dtype=np.float64)
    out = np.stack([x, x], axis=1).astype(np.float64)
    for i, r in enumerate(rates):
        for c in (0, 1):
            d = (base + depth * np.sin(2 * np.pi * (r * n / SR + i / 3 + 0.5 * c))) * SR
            out[:, c] += wet * np.interp(n - d, n, x, left=0.0)
    return out / (1 + wet)


# --- melody instruments ------------------------------------------------------------------------------------------------------

LO = 4


def since(notes, n, fs, P):
    """Seconds since the last note began, for every sample."""
    t = np.zeros(n)
    for i, (b, *_) in enumerate(notes):
        a = int(round(b * P * fs))
        e = int(round(notes[i + 1][0] * P * fs)) if i + 1 < len(notes) else n
        t[a: e] = np.arange(max(0, min(e, n) - a)) / fs
    return t


def lead(notes, P, octaves=((-1, 0.5), (0, 1.0), (1, 0.55)), cents=17.0, drive=8.0, glide=0.009, vib=14.0, seed=1, fall=0.0, tail=0.05, bite=0.0, dark=0.0):
    """The screaming one. bite: how much every note says "yaw". dark: dB taken off the top.
    fall: seconds in which the last note collapses, as if somebody pulled the plug."""
    fs = SR * LO
    n = int(((notes[-1][0] + notes[-1][1]) * P + tail + fall) * SR) * LO
    f, a = pitch_line(notes, n, fs, P, glide, vib)
    if fall:
        i = int((notes[-1][0] + notes[-1][1]) * P * fs)
        t = np.arange(n - i) / fs / fall
        f[i:] = notes[-1][2] * 2 ** (-3.2 * np.clip(t, 0, 1) ** 1.4)
        a[i - int(0.02 * fs): i] = 1.0
        a[i:] = np.clip(1 - t, 0, 1) ** 0.8
    x = supersaw(f, fs, seed, cents, octaves)
    x = eq(x, ("hp", 260, 2), ("bell", 1150, 2.5, 0.9), ("bell", 3000, 5, 0.8), fs=fs)
    if bite:
        t = since(notes, n, fs, P)
        c = 750 + 2300 * np.exp(-((t - 0.055) / 0.050) ** 2) + 500 * np.exp(-t / 0.20)
        x = x * (1 - 0.35 * min(bite, 1)) + bite * (sweep(x, c, 3.5, "band", fs) + 0.6 * sweep(x, 2.4 * c, 4.0, "band", fs))
    x = clip(x / 3.2, drive, 0.05, 2.0) * a[:, None]
    return down(eq(x, ("hp", 200, 2), ("high", 6000, 8), ("high", 3500, -dark), ("lp", 17000, 2), fs=fs), LO)


def screech(notes, P, seed=7, drive=16.0, talk=1.0):
    """Metal on metal. notes: (beat, beats, Hz, semitones it bends to by its end)."""
    fs = SR * LO
    n = int(((notes[-1][0] + notes[-1][1]) * P + 0.12) * SR) * LO
    f = np.full(n, float(notes[0][2]))
    a = np.zeros(n)
    u = np.zeros(n)
    t = since(notes, n, fs, P)
    r = np.random.default_rng(seed)
    for i, (b, d, h, bend) in enumerate(notes):
        k = int(round(b * P * fs))
        e = int(round(notes[i + 1][0] * P * fs)) if i + 1 < len(notes) else n
        q = t[k: e]
        z = q / (d * P)
        f[k: e] = h * 2 ** ((9 * np.exp(-q / 0.012) + bend * np.clip(z, 0, 1.2) ** 2 + 0.30 * np.sin(2 * np.pi * 31 * q)) / 12)
        a[k: e] = np.minimum(q / 0.003, 1) * np.where(z < 1, 1.0, np.exp(-(q - d * P) / 0.012))
        u[k: e] = np.clip(z, 0, 1)
    ph = 2 * np.pi * np.cumsum(f) / fs
    ix = 1.6 + 3.2 * np.exp(-t / 0.07) + 1.2 * u
    out = []
    for c in (0, 1):
        q = ph * (1 + (0.0016 if c else -0.0016)) + r.uniform(0, 6)
        x = np.sin(q + ix * np.sin(1.4983 * q) + 0.9 * np.sin(3.01 * q)) + 0.55 * np.sin(2.997 * q + 1.7 * np.sin(q))
        g0 = 900 + talk * 2100 * np.sin(np.pi * np.clip(u * 1.15, 0, 1)) ** 1.5
        x = sweep(x, g0, 3.2, "band", fs) + 0.7 * sweep(x, 2.35 * g0, 4.5, "band", fs) + 0.12 * x
        out.append(clip(x, drive, 0.12, 2.5) * a)
    x = np.stack(out, axis=1)
    return down(eq(x, ("hp", 420, 2), ("bell", 2800, 4, 0.8), ("lp", 11000, 2), fs=fs), LO)


def wall(harm, P, octave=4, cents=13.0, seed=5, top=12000, width=1.0, bass_note=False):
    """The chords behind the tune. harm: (beat, beats, root, chord)."""
    fs = SR * 2
    end = harm[-1][0] + harm[-1][1]
    n = int((end * P + 0.05) * SR) * 2
    out = np.zeros((n, 2))
    r = np.random.default_rng(seed)
    for b, d, root, chord in harm:
        i, m = int(b * P * SR) * 2, int(d * P * SR) * 2
        env = np.ones(m)
        k = int(0.006 * fs)
        env[:k], env[-k:] = ease(k), ease(k)[::-1]
        for j, s in enumerate(chord + ((chord[0],) if bass_note else ())):
            s = (root + s) % 12
            h = hz(s, octave if j < len(chord) else octave - 1)
            out[i: i + m] += supersaw(np.full(m, h), fs, int(r.integers(1 << 30)), cents, width=width) * env[:, None]
    return down(clip(eq(out, ("hp", 240, 2), ("high", 5000, 5), ("lp", top, 2), fs=fs) / 6, 3, 0.0, 2.0), 2)


@njit(cache=True)
def _pulse(f, pw, ph, out):
    """Saw minus the same saw a little later: a pulse whose width can move."""
    for i in range(len(f)):
        d = f[i]
        ph = (ph + d) % 1.0
        for s, p in ((1.0, ph), (-1.0, (ph + pw[i]) % 1.0)):
            v = 2.0 * p - 1.0
            if p < d:
                u = p / d
                v -= u + u - u * u - 1.0
            elif p > 1.0 - d:
                u = (p - 1.0) / d
                v -= u * u + u + u + 1.0
            out[i] += s * v


def hoover(notes, P, rise=9.0, seed=2, drive=7.0, top=8500):
    """The rave sound that is named after what he is. notes: (beat, beats, Hz). Every note is sucked up from below."""
    fs = SR * LO
    n = int(((notes[-1][0] + notes[-1][1]) * P + 0.25) * SR) * LO
    f = np.full(n, float(notes[0][2]))
    a = np.zeros(n)
    for i, (b, d, h) in enumerate(notes):
        s = int(b * P * fs)
        e = int(notes[i + 1][0] * P * fs) if i + 1 < len(notes) else n
        t = np.arange(e - s) / fs
        o = int(d * P * fs)
        semis = -rise * np.exp(-t / 0.030) + 0.5 * np.exp(-((t - 0.13) / 0.05) ** 2) - 10 * np.clip((t - d * P) / 0.16, 0, 1)
        f[s:e] = h * 2 ** (semis / 12)
        a[s:e] = np.minimum(t / 0.006, 1) * np.where(np.arange(e - s) < o, 1.0, np.exp(-(t - d * P) / 0.045))
    t = np.arange(n) / fs
    pw = 0.5 + 0.36 * np.sin(2 * np.pi * 3.7 * t + seed)
    x = np.zeros(n)
    r = np.random.default_rng(seed)
    for o, amp in ((1.0, 1.0), (1.006, 0.6), (0.5, 0.9), (0.25, 0.45)):
        y = np.zeros(n)
        _pulse(f / fs * o, pw if o >= 1 else np.full(n, 0.5), r.random(), y)
        x += amp * y
    x = eq(x, ("hp", 150, 2), ("bell", 900, 3, 0.8), fs=fs)
    x = down(clip(x / 2.5, drive, 0.1, 2.0) * a, LO)
    return eq(chorus(x), ("hp", 170, 2), ("bell", 2500, 3, 0.8), ("lp", top, 2))


# --- the church -----------------------------------------------------------------------------------------------------------------

def bell(f, sec=7.0, seed=1, hard=1.0):
    """A church bell; f is the note one hears. Its third is always minor, which is why bells sound like funerals."""
    n = int(sec * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    out = np.zeros((n, 2))
    # partial, level, seconds to die away
    for k, a, d in ((0.5, 0.75, 6.0), (1.0, 0.70, 3.6), (1.196, 0.85, 3.2), (1.503, 0.35, 2.1), (2.0, 1.0, 2.3), (2.51, 0.35, 1.1), (2.66, 0.40, 1.0), (3.01, 0.55, 1.0),
                    (4.17, 0.50, 0.75), (5.43, 0.38, 0.50), (6.79, 0.26, 0.36), (8.21, 0.17, 0.24), (9.6, 0.12, 0.18), (11.1, 0.08, 0.13)):
        for c in (0, 1):
            w = k * f * (1 + r.normal(0, 0.0007))                  # no bell is perfectly round: two notes close together, they beat
            out[:, c] += a * (np.sin(2 * np.pi * w * t + r.uniform(0, 6)) + 0.6 * np.sin(2 * np.pi * (w + r.uniform(0.3, 1.1)) * t + r.uniform(0, 6))) * np.exp(-t / d)
    clank = eq(r.standard_normal((n, 2)), ("bell", 1900, 9, 1.5), ("hp", 700, 2), ("lp", 7500, 1)) * np.exp(-t / 0.022)[:, None]
    x = (out / 2.6 + hard * 0.5 * clank) * np.minimum(t / 0.0015, 1)[:, None]
    return ends(x / np.abs(x).max(), 0, 600)


def kept(key, make):
    """Slow things are made once and kept in the work folder."""
    import hashlib
    path = os.path.join(dsp.WORK, "take_%s.npy" % hashlib.md5(repr(key).encode()).hexdigest())
    if not os.path.exists(path):
        dsp._save(path, np.asarray(make(), dtype=np.float32))
    return np.load(path).astype(np.float64)


def played(program, notes, bpm, tail=1.6, volume=110):
    """The soundfont. notes: (beat, beats, semitones above A4 or a tuple of them, loudness 1 to 127)."""
    import band
    ev = [(float(b), [int(69 + q) for q in (k if isinstance(k, (tuple, list)) else (k,))], float(d), int(v)) for b, d, k, v in notes]
    return kept((program, volume, ev, tail, bpm), lambda: band.play([(program, volume, ev)], tail, bpm))


def monks(score, P, parts, n=14, seed=0, hard=0.0, spread=0.030, tail=0.5):
    """The singers of singers.choir. The first beat is 0.3 s in."""
    import singers
    return kept((singers.VERSION, score, round(P, 7), parts, n, seed, hard, spread, tail),
                lambda: singers.choir(score, P, parts, n, seed, tail, hard, 10.0, spread, 0.3, 22.0, 0.55, 11.0))


# --- drums and noises ---------------------------------------------------------------------------------------------------------

def _metal(sec, seed):
    """Six squares that do not fit together, as in the old drum machines."""
    t = np.arange(int(sec * SR * 4)) / (SR * 4)
    x = sum(np.sign(np.sin(2 * np.pi * f * 1.62 * t + p)) for f, p in zip((205.3, 304.4, 369.6, 522.7, 540.0, 800.0), np.random.default_rng(seed).uniform(0, 6, 6)))
    return down(x, 4)


def hat(sec=0.075, seed=1, open_=True):
    n = int(sec * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    x = 0.5 * _metal(sec, seed)[:n] / 2.4 + 0.8 * r.standard_normal(n)
    x = eq(x, ("hp", 7200, 4), ("bell", 9500, 3, 1.0), ("lp", 16000, 2))
    x *= np.minimum(t / 0.0012, 1) * (np.exp(-t / (0.050 if open_ else 0.014)))
    return ends(x / np.abs(x).max(), 0, 8)


def clap(seed=3):
    n = int(0.26 * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    x = r.standard_normal(n)
    e = sum(np.where(t >= d, np.exp(-(t - d) / 0.0045), 0) * a for d, a in ((0.0, 0.8), (0.010, 0.9), (0.021, 1.0))) + np.where(t >= 0.021, np.exp(-(t - 0.021) / 0.055), 0) * 0.55
    x = eq(x * e, ("hp", 700, 2), ("bell", 1500, 8, 1.2), ("lp", 9500, 2))
    x = clip(x / np.abs(x).max(), 8, 0, 2.5)
    return ends(x / np.abs(x).max(), 0, 20)


def snare(up=0.0, seed=4):
    """For the rolls. up: semitones higher."""
    n = int(0.17 * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    k = 2 ** (up / 12)
    body = np.sin(2 * np.pi * np.cumsum(k * (205 + 210 * np.exp(-t / 0.007))) / SR) * np.exp(-t / 0.030)
    x = eq(r.standard_normal(n), ("hp", 1500 * k, 2), ("bell", 3300 * k, 5, 0.8), ("lp", 13000, 2))
    x = x / np.std(x) * (0.42 * np.exp(-t / 0.055) + 0.35 * np.exp(-t / 0.006))
    x = clip(body * 0.75 + x, 7, 0.05, 2.5)
    return ends(x / np.abs(x).max(), 0, 15)


def crash(sec=2.6, seed=6):
    n = int(sec * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    m = _metal(sec, seed)[:n] / 2.4
    out = []
    for c in (0, 1):
        x = 0.35 * m + r.standard_normal(n)
        hi, lo = eq(x, ("hp", 6500, 2)), eq(x, ("hp", 2600, 2), ("lp", 7000, 2))
        out.append((hi * np.exp(-t / 0.55) + 0.8 * lo * np.exp(-t / 0.28)) * np.minimum(t / 0.001, 1))
    x = np.stack(out, axis=1)
    return ends(x / np.abs(x).max(), 0, 300)


def boom(sec=1.6, f0=130, f1=34):
    n = int(sec * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / 0.10)) / SR) * np.exp(-t / 0.42)
    return ends(clip(x, 5, 0, 2.5), 1, 200)


def motor(sec, r0, r1, curve=1.0, seed=8):
    """A vacuum cleaner that runs up or down. r0, r1: turns per second at the start and at the end."""
    n = int(sec * SR)
    u = np.arange(n) / n
    f = r0 * (r1 / r0) ** (u ** curve)
    ph = 2 * np.pi * np.cumsum(f) / SR
    r = np.random.default_rng(seed)
    x = np.zeros(n)
    for h, a in ((1, 0.5), (2, 0.7), (3, 0.35), (4, 0.30), (7, 0.9), (8, 0.25), (14, 0.35), (21, 0.12)):
        x += a * np.sin(h * ph + r.uniform(0, 6)) * (h * f < 14000)
    x *= 1 + 0.12 * np.sin(ph / 2)
    air = np.stack([sweep(r.standard_normal(n), 9 * f, 0.7, "band") for _ in (0, 1)], axis=1)
    lv = np.minimum(f / max(r0, r1), 1.0)
    return clip((x[:, None] * 0.30 + air * 1.1) * (lv ** 0.6)[:, None], 3, 0, 2.0)


def rush(sec, f0, f1, curve=1.0, q=1.2, seed=9):
    """Noise that climbs or falls."""
    n = int(sec * SR)
    u = np.arange(n) / n
    r = np.random.default_rng(seed)
    f = f0 * (f1 / f0) ** (u ** curve)
    return np.stack([sweep(r.standard_normal(n), f, q, "band") for _ in (0, 1)], axis=1)


def beeps(notes, P, seed=0):
    """The piezo buzzer he uses to tell you that he is stuck."""
    n = int(((notes[-1][0] + notes[-1][1]) * P + 0.1) * SR)
    out = np.zeros(n)
    for b, d, h in notes:
        m = int(d * P * 0.72 * SR)
        t = np.arange(m) / SR
        x = sum(np.sin(2 * np.pi * h * k * t) / k for k in range(1, 12, 2) if h * k < 16000)
        i = int(b * P * SR)
        out[i: i + m] += ends(x, 2.5, 9)[: n - i]
    return eq(out, ("hp", 700, 2), ("bell", 2700, 7, 1.6), ("lp", 7500, 2))


# --- his voice ------------------------------------------------------------------------------------------------------------------

_said = {}


def say(text, speed=0.92, pitch=-3.0):
    """Dry speech, lowered, 44.1 kHz."""
    if (text, speed, pitch) not in _said:
        import make_voice as mv
        x = mv.sentence(text, mv.VOICE, speed / mv.TAPE)
        _said[(text, speed, pitch)] = np.asarray(dsp.stretch(x, 1.0, dsp.semi(pitch)), dtype=np.float64)
    return _said[(text, speed, pitch)]


def stress(x):
    """Seconds until the first strong syllable starts."""
    e = np.abs(eq(x, ("hp", 250, 2), ("lp", 1100, 2)))
    e = np.convolve(e, np.hanning(int(0.03 * SR)), "same")
    i = int(np.argmax(e > 0.5 * e.max()))
    while i > 0 and e[i] > 0.18 * e.max():
        i -= 1
    return i / SR


def vocode(m, chord, bands=24, seed=11):
    """The words in m, spoken by a chord of saws; hiss takes over where a mouth would hiss."""
    n = len(m)
    c = supersaw(np.full(n, chord[0]), SR, seed, 9.0).mean(axis=1)
    for i, h in enumerate(chord[1:]):
        c = c + supersaw(np.full(n, h), SR, seed + 1 + i, 9.0).mean(axis=1) * 0.8
    hiss = np.random.default_rng(seed).standard_normal(n)
    f = np.geomspace(120, 10000, bands + 1)
    out = np.zeros(n)
    for lo, hi in zip(f[:-1], f[1:]):
        s = signal.butter(2, [lo / 1.02, hi * 1.02], "bandpass", fs=SR, output="sos")
        e = signal.sosfilt(s, m) ** 2
        e = np.sqrt(np.maximum(signal.sosfiltfilt(signal.butter(2, 80, fs=SR, output="sos"), e), 0))
        k = np.clip((lo - 2800) / 2500, 0, 1)
        w = signal.sosfilt(s, c) * (1 - k)
        w = w / (np.std(w) + 1e-9) * (1 - k) + signal.sosfilt(s, hiss) / np.std(signal.sosfilt(s, hiss)) * k
        out += w * e
    return out


def robot(text, note=55.0, speed=0.92, pitch=-3.0):
    """One dry, low note, no expression whatsoever."""
    x = say(text, speed, pitch)
    x = squash(eq(x, ("hp", 90, 2), ("high", 3000, 6)), -26, 5, 2, 60)
    x /= np.std(x)
    v = vocode(x, [note, note * 2, note * 2.01, note * 4.02])
    v = v / np.std(v) + 1.2 * x
    v = clip(eq(v / 4.0, ("bell", 1800, 4, 0.8), ("bell", 3300, 4, 1.0)), 9, 0.10, 2.5)
    v = eq(v, ("hp", 95, 2), ("bell", 220, 3, 0.8), ("lp", 6500, 2))
    return ends(v / np.abs(v).max(), 3, 25)
