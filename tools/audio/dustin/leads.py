"""Everything that plays a line on its own: the big lead, the thin one in its middle, and four screeches. Calculated at four times the rate.

Notes are (midi, velocity 1..127, start s, length s). A screech note may carry a dictionary: bend [(0..1, semitones)], path [(0..1, vowel)], gate "x-x-",
top [(0..1, Hz)]. Returns stereo at 44.1 kHz."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
from core import SR, bell, down, ease, eq, g, glide, hz, keep, line, mouth, noise, rms, rng, saws, sweep, up  # noqa: E402

K = 4
FS = SR * K


def plan(notes, sec, fs=FS, slide=0.010, vib=(5.6, 0.0, 0.10), att=0.002, dec=0.12, sus=0.8, rel=0.05, legato=False):
    """Curves of a line that plays one note at a time: pitch (Hz), loudness, seconds since the last start, velocity."""
    n = int(sec * fs)
    f = np.zeros(n)
    amp = np.zeros(n)
    since = np.full(n, 9.0)
    vel = np.ones(n)
    nt = sorted(notes, key=lambda q: q[2])
    if not nt:
        return np.full(n, 100.0), amp, since, vel
    t = np.arange(n) / fs
    k = np.zeros(n)
    cur = 0
    for j, q in enumerate(nt):
        m, v, a, l = q[:4]
        i = int(a * fs)
        nx = int(nt[j + 1][2] * fs) if j + 1 < len(nt) else n
        k[i:nx if nx > i else n] = m
        e = i + int(l * fs)
        r = int(rel * fs)
        z = min(n, max(i + 1, min(e + 5 * r, nx if nx > i else n)))
        u = t[i:z] - a
        w = np.clip(u / att, 0, 1) * (sus + (1 - sus) * np.exp(-u / dec))
        w = w * np.where(t[i:z] < a + l, 1.0, np.exp(-(t[i:z] - a - l) / rel))
        amp[i:z] = w * (0.35 + 0.65 * v / 127)
        since[i:z] = u
        vel[i:z] = v / 127
        cur = z
    k[: int(nt[0][2] * fs)] = nt[0][0]
    a = np.exp(-1 / (max(slide, 1e-4) * fs))
    from scipy.signal import lfilter
    s = lfilter([1 - a], [1, -a], k - k[0]) + k[0]
    if vib[1]:
        s = s + vib[1] / 100 * np.clip((since - vib[2]) / 0.12, 0, 1) * np.sin(2 * np.pi * vib[0] * t)
    if not legato:                                                  # two milliseconds of air between notes, without a click
        w = np.ones(max(3, int(0.0016 * fs)))
        amp = np.convolve(amp, w / w.sum(), "same")
    return 440 * 2 ** ((s - 69) / 12), amp, since, vel


def _clip(x, d, hard=2.4, bias=0.0):
    r = rms(x) * 1.7
    v = x / r * g(d) + bias
    y = v / (1 + np.abs(v) ** hard) ** (1 / hard)
    return y - bias / (1 + abs(bias) ** hard) ** (1 / hard) if bias else y


def lead(notes, sec, seed=1, cents=17.0, octs=((-1, 0.55, 3), (0, 1.0, 9), (1, 0.62, 7)), d=9.0, slide=0.010, vib=12.0, open_=None, bite=0.5, sus=0.78, rel=0.05, body=0.35, hiss=0.05, top=15000.0, accent=0.5, gap=0.010, blip=3.0, phase=0.35):
    """The big one. octs: (octave, level, voices). open_: Hz or curve for a low-pass over the whole line (automation)."""
    def make():
        f, a, s, v = plan(notes, sec, slide=slide, vib=(5.7, vib, 0.13), sus=sus, rel=rel)
        f = f * 2 ** (blip * np.exp(-s / 0.009) / 12)
        n = len(f)
        x = np.zeros((n, 2))
        for i, (o, lv, vo) in enumerate(octs):
            x += lv * saws(f * 2.0 ** o, FS, vo, cents * (0.55 if o < 0 else 1.0), seed * 10 + i, 0.25 if o < 0 else 0.95)
        ph = 2 * np.pi * np.cumsum(f) / FS
        sq = np.tanh(3.0 * np.sin(ph + 0.9 * np.sin(ph)))                       # the thin one in the middle: it carries the tune in mono
        x += body * sq[:, None]
        e = np.exp(-s / 0.045)
        w = noise(n // K + 1, seed + 5, ch=2)
        w = eq(w, ("hp", 5000, 2))
        w = np.stack([np.interp(np.arange(n) / K, np.arange(len(w)), w[:, c]) for c in (0, 1)], axis=1)
        x += w * hiss * (0.4 + 2.0 * e)[:, None]
        fc = np.minimum(top, 3200 + 9500 * (0.45 + 0.55 * v) * (1 - bite + bite * np.exp(-s / 0.16)) + 5000 * e)
        if open_ is not None:
            c = np.asarray(open_, dtype=np.float64)
            c = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(c)), c) if c.ndim else np.full(n, float(c))
            fc = np.minimum(fc, c)
        x = sweep(x, fc, 0.8, "lp", FS)
        x = eq(x, ("hp", 130, 2), ("bell", 420, -3, 0.9), ("bell", 2300, 3.5, 0.8), fs=FS)
        x = _clip(x * a[:, None], d, 2.2)
        x = x * np.clip(a / 0.03, 0, 1)[:, None] ** 0.5
        q = (1 + accent * np.exp(-s / 0.07)) / (1 + 0.25 * accent)              # every note speaks: a louder start, a hair of silence before it
        for t in sorted(q_[2] for q_ in notes)[1:]:
            i, w = int(t * FS), int(gap * FS)
            if i - w > 0 and i < n:
                q[i - w: i] *= 1 - 0.85 * np.hanning(2 * w)[:w] ** 0.7
        x = x * q[:, None]
        x = eq(x, ("hp", 170, 2), ("bell", 900, -1.5, 0.8), ("bell", 3400, 2.0, 0.9), fs=FS)
        x = down(x, K)[: int(sec * SR)]
        return core.flanger(x, 0.18, 0.0004, 0.0035, 0.35, phase) if phase else x
    k = None if open_ is None else core.tag(np.asarray(open_, dtype=np.float32))
    return keep("lead", (6, [tuple(q) for q in notes], sec, seed, cents, octs, d, slide, vib, k, bite, sus, rel, body, hiss, top, accent, gap, blip, phase), make).astype(np.float64)


def _voice(kind, f, ph, n, seed, u):
    """Raw material of the screeches, before anything is bent: mono."""
    if kind == "saw":
        x = saws(f, FS, 3, 9, seed, 0.0).mean(axis=1) + 0.5 * saws(f * 0.5, FS, 1, 0, seed + 1, 0.0).mean(axis=1)
        return x
    if kind == "fm":                                                 # two modulators, one of them in no relation to the note: metal
        i1 = line(n, (0, 5.0), (0.2, 2.2), (1, 3.4))
        i2 = line(n, (0, 1.2), (0.5, 2.6), (1, 0.8))
        return np.sin(ph + i1 * np.sin(ph * 1.0 + 0.3) + i2 * np.sin(ph * 2.7583))
    if kind == "feed":                                               # one oscillator that hears itself: between a sine and a scream
        return _feed(f / FS, line(n, (0, 0.7), (0.3, 1.25), (0.8, 1.0), (1, 1.4)))
    if kind == "square":
        return np.tanh(4 * np.sin(ph + 0.5 * np.sin(0.5 * ph))) + 0.6 * np.tanh(4 * np.sin(ph * 1.006))
    raise KeyError(kind)


def _feed(f, a):
    out = np.empty(len(f))
    _fb(f, a, out)
    return out


@core.njit(cache=True, fastmath=True)
def _fb(f, a, out):
    p = y1 = y2 = 0.0
    for i in range(len(f)):
        p += 2 * np.pi * f[i]
        y = np.sin(p + a[i] * (y1 + y2) * 0.5 * 1.6)
        y2 = y1
        y1 = y
        out[i] = y


# recipe: oscillator, first clipper dB, path of the mouth, sharpness, share of the mouth, second clipper, bell (Hz, dB, q), third clipper, high-pass
SCREECH = {
    "eyow": dict(osc="saw", c1=8, path=((0, "i"), (0.35, "ae"), (0.7, "o"), (1, "u")), q=7.0, mix=0.88, shift=1.35, c2=10, bell=((0, 2900), (0.5, 1900), (1, 1100)), bg=12, bq=3.5, c3=6, hp=320),
    "yoi": dict(osc="saw", c1=9, path=((0, "u"), (0.4, "o"), (0.62, "e"), (1, "i")), q=8.0, mix=0.92, shift=1.2, c2=10, bell=((0, 700), (0.5, 1500), (1, 3100)), bg=13, bq=3.5, c3=6, hp=260),
    "metal": dict(osc="fm", c1=4, path=((0, "a"), (1, "e")), q=4.0, mix=0.35, shift=1.6, c2=7, bell=((0, 3600), (0.4, 2500), (1, 4100)), bg=9, bq=4.0, c3=5, hp=420),
    "siren": dict(osc="feed", c1=6, path=((0, "a"), (0.5, "ae"), (1, "a")), q=3.5, mix=0.4, shift=1.5, c2=8, bell=((0, 2100), (1, 2900)), bg=8, bq=2.0, c3=5, hp=380),
    "beep": dict(osc="square", c1=6, path=((0, "o"), (1, "o")), q=2.5, mix=0.2, shift=1.3, c2=10, bell=((0, 2400), (1, 2400)), bg=5, bq=1.4, c3=6, hp=420),
}


def scream(kind, m, sec, bend=((0, 0), (1, 0)), seed=1, vib=0.0, path=None, gate=None, wide=0.55, up_=0.0, rel=0.03, sand=0.05, trem=None):
    """One screech of one note. bend: semitones over its length. gate: string of x and - (slices of equal length). trem: (Hz from, Hz to, depth)."""
    p = SCREECH[kind]

    def make():
        n = int(sec * FS)
        u = np.linspace(0, 1, n)
        t = np.arange(n) / FS
        s = np.interp(u, [q for q, _ in bend], [q for _, q in bend])
        s = s + vib / 100 * np.sin(2 * np.pi * 6.3 * t)
        f = hz(m) * 2 ** (s / 12)
        ph = 2 * np.pi * np.cumsum(f) / FS
        x = _voice(p["osc"], f, ph, n, seed, u)
        if trem:
            r = 2 * np.pi * np.cumsum(glide(n, (0, trem[0]), (1, trem[1]))) / FS
            x = x * (1 - trem[2] * (0.5 - 0.5 * np.cos(r)))
        x = _clip(x, p["c1"], 2.4, 0.15)
        y = mouth(x, path or p["path"], p["q"], 1.0, p["shift"], fs=FS)
        x = p["mix"] * y / rms(y) + (1 - p["mix"]) * x / rms(x)
        w = noise(n // K + 1, seed + 40)
        w = np.interp(np.arange(n) / K, np.arange(len(w)), w)
        x = x + sand * w * np.abs(x)
        x = _clip(x, p["c2"], 2.6, 0.1)
        x = bell(x, glide(n, *p["bell"]), p["bg"], p["bq"], fs=FS)
        x = eq(x, ("hp", p["hp"], 2), ("bell", 500, -3, 0.9), fs=FS)
        x = _clip(x, p["c3"], 3.0)
        e = np.ones(n)
        a = int(0.002 * FS)
        e[:a] = ease(a)
        b = min(n, int(rel * FS))
        e[-b:] *= ease(b)[::-1]
        if gate:
            k = len(gate)
            w = np.zeros(n)
            for i, c in enumerate(gate):
                if c != "-":
                    w[int(n * i / k): int(n * (i + (1.0 if c == "=" else 0.6)) / k)] = 1
            h = np.hanning(int(0.003 * FS))
            e = e * np.convolve(w, h / h.sum(), "same")
        x = eq(down(x * e, K), ("hp", p["hp"], 2), ("bell", 3000, -2, 0.8), ("lp", 14000, 2))
        x = core.spread(x, wide, seed + 9, 500.0)
        return x / rms(x) * 0.25
    return keep("scream", (5, kind, m, round(sec, 5), bend, seed, vib, path, gate, wide, rel, sand, trem), make).astype(np.float64)


def hoover(notes, sec, seed=3, rise=5.0, swoop=0.025, octs=((0.25, 0.35), (0.5, 0.8), (1.0, 1.2)), d=6.0, d2=5.0, top=9000.0, voices=2, cents=10.0, width=0.25, saw=0.3, talk=0.5):
    """The vacuum cleaner of the nineties, sharpened: pulses of changing width with a saw inside, a pitch that swoops into every note, a mouth between two clippers.
    (The first one had a chorus behind it, two octaves below and a long swoop, as the original has; nobody could follow a tune on it.)"""
    def make():
        f, a, s, v = plan(notes, sec, slide=0.02, sus=0.9, rel=0.07)
        f = f * 2 ** (-rise * np.exp(-s / swoop) / 12)
        n = len(f)
        t = np.arange(n) / FS
        x = np.zeros((n, 2))
        r = rng(seed)
        for i, (o, lv) in enumerate(octs):
            for c in (0, 1):
                for q in range(voices):
                    de = 2 ** ((q - (voices - 1) / 2) * cents / 1200)
                    pw = 0.5 + width * np.sin(2 * np.pi * (0.9 + 0.31 * i + 0.13 * q) * t + 1.7 * c + i + q)
                    z = np.cumsum(f * o * de) / FS + r.random()
                    dt = f * o * de / FS
                    y = _blep(z % 1.0, dt)
                    x[:, c] += lv * (y - (1 - saw) * _blep((z + pw) % 1.0, dt)) / np.sqrt(voices)
        x = core.eq(x, ("hp", 60, 2), fs=FS)
        x = _clip(x * a[:, None], d, 2.2) * np.clip(a / 0.03, 0, 1)[:, None] ** 0.5
        y = np.stack([mouth(x[:, c], ((0, "o"), (0.5, "a"), (1, "o")), 3.0, 1.0, 1.2, fs=FS) for c in (0, 1)], axis=1)
        x = x * (1 - talk) + y / rms(y) * rms(x) * talk
        x = _clip(eq(x, ("hp", 120, 2), ("bell", 1500, 5, 0.7), fs=FS), d2, 3.0)
        x = down(eq(x, ("bell", 500, 3, 0.8), ("bell", 1700, 4, 0.9), ("lp", top, 2), fs=FS), K)[: int(sec * SR)]
        return x / rms(x) * 0.25
    return keep("hoover", (5, [tuple(q) for q in notes], sec, seed, rise, d, d2, top, voices, cents, width, saw, talk, octs, swoop), make).astype(np.float64)


def _blep(p, d):
    v = 2 * p - 1
    u = p / d
    v = v - np.where(u < 1, u + u - u * u - 1, 0)
    u = (p - 1) / d
    return v - np.where(u > -1, u * u + u + u + 1, 0)
