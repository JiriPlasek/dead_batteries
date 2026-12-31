"""The instruments of the last boss, second attempt: heavy, not epic. An industrial hard techno kick on a low G, the pressure
that never lets go between the kicks, and a workshop full of things nobody wants to hear in the dark.

Everything low is calculated here and lies on one note, 49 Hz. The noises on top are recordings from the Sonniss bundles (metal,
chains, breath, a siren, an old vacuum cleaner), bent until they fit. The voice is Kokoro-82M, see make_voice.py."""
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
import hardstyle as hs  # noqa: E402
from dsp import SR, g  # noqa: E402
from hardstyle import clip, down, ease, ends, eq, squash, sweep  # noqa: E402

G1 = 48.999                                  # the note everything stands on
OS = 4
_memo = {}


def note(semi):
    """Semitones above the low G."""
    return G1 * 2.0 ** (semi / 12.0)


def loud(x):
    """RMS of the parts that are not silence is 1."""
    x = np.asarray(x, dtype=np.float64)
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    k = m > 0.02 * m.max()
    return x / (np.sqrt(np.mean(x[k] ** 2)) + 1e-12)


def lp4(x, f, fs=SR):
    return signal.sosfiltfilt(signal.butter(2, f, "lowpass", fs=fs, output="sos"), x, axis=0)


# --- the kick -----------------------------------------------------------------------------------------------------------

def kick(semi=0, sec=0.36, dirt=1.0, hold=0.55, bark=1.0, bend=0.0, top=None):
    """One blow. A click, a fall onto the note within 40 ms, and then the note itself, nearly square, until `sec`.
    hold: share of the time at full level. dirt: the torn middle. bend: semitones the tail sinks by its end."""
    key = (semi, int(sec * SR), dirt, hold, bark, bend, top)
    if key in _memo:
        return _memo[key]
    fs = SR * OS
    n = int(sec * SR) * OS
    t = np.arange(n) / fs
    e = lambda tau: np.exp(-t / tau)
    f0 = note(semi) * 2 ** (bend / 12 * np.clip(t / sec, 0, 1) ** 1.5)
    ph = 2 * np.pi * np.cumsum(f0 * (1 + 2.6 * e(0.012) + 0.95 * e(0.034)) + 1300 * e(0.0020)) / fs
    s = np.sin(ph)
    body = np.where(t < hold * sec, 1.0, np.cos(np.clip((t - hold * sec) / ((1 - hold) * sec), 0, 1) * np.pi / 2) ** 0.8)
    lv = (0.52 + 0.48 * np.where(t < 0.100, 1.0, np.exp(-(t - 0.100) / 0.050))) * body
    # the weight: the sine, squared off. The offset makes the even harmonics, which small speakers need to guess the note
    sub = clip(1.0 * s + 0.30 * np.sin(2 * ph + 0.5), 13, 0.22, 2.2)
    sub = eq(sub, ("lp", 420, 2), ("bell", 105, 4.0, 1.2), ("bell", 175, 4.0, 1.0), ("bell", 49, -1.5, 1.0), fs=fs)
    # the dirt: the same wave folded and torn, loud at first, then only a growl
    r = np.random.default_rng(3)
    grit = signal.resample_poly(r.standard_normal(n // OS + 2), OS, 1)[:n]
    fold = np.sin((5.5 + 15 * e(0.055)) * s + 0.7) + 0.30 * grit * (0.25 + e(0.03))
    fold = clip(eq(fold, ("hp", 170, 2), ("bell", 330, 4, 0.8), ("bell", 640, 1.5, 0.9), fs=fs), 12, 0.1, 2.6)
    fold = eq(fold, ("hp", 190, 2), ("lp", 1900, 2), fs=fs) * (0.26 + 0.74 * e(0.060)) + 0.35 * eq(fold, ("hp", 1500, 2), ("lp", 7000, 2), fs=fs) * e(0.022)
    head = clip(s, 18, 0.1, 3.0) * e(0.030)
    x = sub * lv + dirt * 0.34 * fold * body + 0.55 * bark * eq(head, ("hp", 90, 1), ("lp", 5200, 2), fs=fs)
    x = clip(x, 3.5, 0.0, 5.0)
    y = down(eq(x, ("hp", 27, 2), ("lp", 14000, 4), fs=fs), OS)
    t = np.arange(len(y)) / SR
    y = y / np.abs(y).max()
    y += 0.34 * np.sin(2 * np.pi * np.cumsum(1500 + 4200 * np.exp(-t / 0.0012)) / SR) * np.minimum(t / 0.0002, 1) * np.exp(-t / 0.0018)
    if top:
        y = eq(y, ("lp", top, 2), ("lp", top * 1.6, 2))
    y = ends(y, 0.0, 6.0)
    y /= np.abs(y).max()
    _memo[key] = y
    return y


def rumble(hits, n, drive=16.0, rt=1.3, cut=120.0, seed=11, depth=0.03, hole=0.105, back=0.110, harm=1.0):
    """What the kicks leave behind: their own echo in a concrete hall, everything above `cut` taken away, driven until it is
    one steady pressure, and pushed aside for the first moment of every kick. hits: (sample, kick, gain). Mono."""
    x = np.zeros(n + SR)
    for i, k, a in hits:
        j = min(len(k), len(x) - i)
        x[i: i + j] += k[:j] * a
    r = np.random.default_rng(seed)
    m = int(rt * 1.2 * SR)
    t = np.arange(m) / SR
    h = r.standard_normal(m) * 10 ** (-3 * t / rt) * np.minimum(t / 0.012, 1)
    y = signal.fftconvolve(eq(x, ("lp", 260, 2), ("hp", 34, 2)), h)[: len(x)]
    y = eq(y, ("lp", cut, 4), ("hp", 36, 2))
    y /= np.sqrt(np.mean(y[: n] ** 2)) + 1e-12
    # the same level all the time, whatever the hall does
    e = np.sqrt(signal.sosfiltfilt(signal.butter(1, 6.0, fs=SR, output="sos"), y ** 2).clip(1e-6))
    y = y / np.maximum(e, 0.05)
    z = signal.resample_poly(y, OS, 1)
    z = clip(z, drive, 0.20, 2.2)
    z = down(eq(z, ("lp", 300, 2), ("bell", 110, 1.5 * harm, 1.0), fs=SR * OS), OS)[: len(x)]
    c = np.ones(len(x))
    pre, a, b = int(0.014 * SR), int(hole * SR), int(back * SR)
    for i, k, v in hits:
        if v < 0.5:
            continue
        w = np.concatenate([1 - (1 - depth) * ease(pre), np.full(a, depth), depth + (1 - depth) * ease(b)])
        o = i - pre
        if o < 0:
            w, o = w[-o:], 0
        w = w[: len(c) - o]
        c[o: o + len(w)] = np.minimum(c[o: o + len(w)], w)
    return eq(z * c, ("hp", 32, 2))[:n]


def turn(semi=0, sec=0.085, vowel=480.0, teeth=1.0, seed=1):
    """One turn of the motor, a sixteenth long: the bass between the kicks when he is in a hurry. vowel: Hz, how far the
    mouth is open."""
    key = ("turn", semi, int(sec * SR), int(vowel), teeth)
    if key in _memo:
        return _memo[key]
    fs = SR * OS
    n = int(sec * SR) * OS
    t = np.arange(n) / fs
    f = note(semi) * (1 + 0.55 * np.exp(-t / 0.007))
    ph = 2 * np.pi * np.cumsum(f) / fs
    s = np.sin(ph)
    sub = eq(clip(s + 0.34 * np.sin(2 * ph + 0.5), 13, 0.22, 2.2), ("lp", 400, 2), ("bell", 110, 3.5, 1.1), fs=fs)
    m = np.sin((5 + 9 * np.exp(-t / 0.030)) * s + 0.8) + 0.25 * signal.resample_poly(np.random.default_rng(seed).standard_normal(n // OS + 2), OS, 1)[:n]
    v = vowel * (1.35 - 0.5 * t / sec)
    m = sweep(m, v, 2.2, "band", fs) + 0.6 * sweep(m, 2.5 * v, 2.6, "band", fs)
    m = clip(eq(m, ("hp", 170, 2), fs=fs) * 1.6, 13, 0.12, 2.6)
    m = eq(m, ("hp", 180, 2), ("lp", 3200, 2), fs=fs)
    x = clip(sub + 0.55 * teeth * m, 3, 0.0, 5.0) * np.minimum(t / 0.0025, 1) * (0.72 + 0.28 * np.exp(-t / 0.03))
    y = ends(down(eq(x, ("hp", 28, 2), fs=fs), OS), 1.0, 9.0)
    y /= np.abs(y).max()
    _memo[key] = y
    return y


# --- recordings, bent ----------------------------------------------------------------------------------------------------

def rec(key, a=None, b=None, semi=0.0, rev=False):
    """A piece of a recording, mono. semi: played slower or faster, so lower means longer as well."""
    x = dsp.load(key, a, b)
    if semi:
        x = dsp.rate(x, 2.0 ** (semi / 12.0))
    x = np.asarray(x[::-1] if rev else x, dtype=np.float64)
    return ends(x / (np.abs(x).max() + 1e-9), 1.0 if not rev else 8.0, 12.0)


def burn(x, drive=12.0, lo=90.0, hi=6000.0, bias=0.12, soft=2.6, scoop=3.0):
    """An amplifier that has had enough. scoop: dB taken away around 3 kHz, where it would only hurt."""
    x = np.asarray(x, dtype=np.float64)
    x = eq(x, ("hp", lo, 2))
    y = signal.resample_poly(x / (np.sqrt(np.mean(x ** 2)) * 3.2 + 1e-12), OS, 1, axis=0)
    y = clip(y, drive, bias, soft)
    y = down(eq(y, ("hp", lo, 2), ("lp", hi, 2), ("bell", 3000, -scoop, 0.8), fs=SR * OS), OS)[: len(x)]
    return y / (np.abs(y).max() + 1e-9)


def wide(x, amount=0.6, seed=1):
    """Mono in, stereo out, the bottom stays in the middle."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        return x
    s = np.zeros_like(x)
    r = np.random.default_rng(seed)
    for d, a in zip(r.uniform(0.007, 0.031, 4), (0.9, -0.8, 0.7, -0.6)):
        i = int(d * SR)
        if i < len(x):
            s[i:] += a * x[: len(x) - i]
    s = eq(s, ("hp", 220, 2)) * amount * 0.6
    return np.stack([x + s, x - s], axis=1)


def mono_low(x, f=130.0):
    """Whatever lies below f comes from the middle."""
    m, s = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2
    s = signal.sosfilt(signal.butter(2, f, "highpass", fs=SR, output="sos"), s)
    s = signal.sosfilt(signal.butter(2, f, "highpass", fs=SR, output="sos"), s)
    return np.stack([m + s, m - s], axis=1)


def drift(n, cents, seed, speed=0.35):
    """A slow random walk of the pitch, as a factor per sample."""
    r = np.random.default_rng(seed)
    k = max(4, int(n / SR * speed * 4) + 4)
    from scipy.interpolate import CubicSpline
    p = CubicSpline(np.arange(k), r.normal(0, 1, k))(np.linspace(0, k - 1, n))
    return 2 ** (cents * p / 1200)


def dread(sec, notes=(12, 13, 18.4), seed=4, open_=(260, 900), drive=14.0, shake=0.0):
    """A cluster that does not belong together: the note, the one right above it, and nearly the tritone, all wandering."""
    n = int(sec * SR)
    out = np.zeros((n, 2))
    r = np.random.default_rng(seed)
    for i, q in enumerate(notes):
        for j in range(3):
            f = note(q) * drift(n, 22, seed * 50 + i * 7 + j) * 2 ** (r.normal(0, 9) / 1200) / SR
            th = (np.clip((j - 1) * 0.75, -1, 1) + 1) * np.pi / 4
            hs._saw(f, 1.0, r.random(), np.cos(th) / (1 + 0.25 * i), np.sin(th) / (1 + 0.25 * i), out)
    c = open_[0] * (open_[1] / open_[0]) ** np.linspace(0, 1, n)
    out = sweep(out / 4, c * drift(n, 260, seed + 3, 0.8), 1.6)
    if shake:                                                       # something in there turns
        t = np.arange(n) / SR
        out *= (1 - 0.55 * (0.5 + 0.5 * np.sin(2 * np.pi * shake * t)) ** 2)[:, None]
    out = np.stack([burn(out[:, 0], drive, 70, 3800), burn(out[:, 1], drive, 70, 3800)], axis=1)
    return mono_low(out)


def howl(sec, f0=9.0, f1=98.0, curve=1.6, seed=5, drive=16.0, mouth=(230, 1100)):
    """The motor, from nothing: first single strokes, then a tone, then a howl."""
    n = int(sec * SR)
    u = np.linspace(0, 1, n)
    f = f0 * (f1 / f0) ** (u ** curve) * drift(n, 14, seed, 2.0)
    x = np.zeros((n, 2))
    hs._saw(f / SR, 1.0, 0.0, 0.7, 0.7, x)
    hs._saw(f / SR, 1.0095, 0.3, 0.5, 0.0, x)
    hs._saw(f / SR, 0.9920, 0.6, 0.0, 0.5, x)
    hs._saw(f / SR, 0.5, 0.2, 0.4, 0.4, x)
    c = mouth[0] * (mouth[1] / mouth[0]) ** (u ** 1.3)
    y = 0.6 * sweep(x, c, 4.0, "band") + 0.35 * sweep(x, 2.3 * c, 4.0, "band") + 0.35 * sweep(x, 400, 0.8)
    y = np.stack([burn(y[:, 0], drive, 45, 4200), burn(y[:, 1], drive, 45, 4200)], axis=1)
    return mono_low(y)


def startup(key="vac_suck", a=2.0, sec=8.0, lo=0.10, hi=1.0, curve=1.4, semi=0.0):
    """A recorded vacuum cleaner whose motor is only now being switched on."""
    n = int(sec * SR)
    u = np.linspace(0, 1, n)
    v = lo * (hi / lo) ** (u ** curve) * 2 ** (semi / 12)
    x = dsp.load(key).astype(np.float64)
    p = (a * SR + np.cumsum(v)) % (len(x) - 2)
    i = p.astype(int)
    y = x[i] * (1 - (p - i)) + x[i + 1] * (p - i)
    return y / np.abs(y).max()


def stopdead(x, ms=2.0):
    """Cuts instead of fading."""
    return ends(x, 3.0, ms)


def scrape(sec=0.09, f=1900.0, seed=1, up=1.25):
    """A stiff brush over concrete."""
    n = int(sec * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    x = r.standard_normal(n) * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * (150 + 40 * r.random()) * t)))
    x = sweep(x, f * up ** (t / sec), 1.3, "band") + 0.4 * sweep(x, 2.1 * f * up ** (t / sec), 1.6, "band")
    x *= np.minimum(t / 0.006, 1) * np.exp(-t / (sec * 0.42))
    return ends(x / np.abs(x).max(), 0, 6)


def ride(seed=2, sec=0.32):
    """A cymbal that goes through the same amplifier as everything else."""
    if ("ride", seed, sec) in _memo:
        return _memo[("ride", seed, sec)]
    n = int(sec * SR)
    t = np.arange(n) / SR
    x = hs._metal(sec, seed)[:n] / 2.4 + 0.5 * np.random.default_rng(seed).standard_normal(n)
    x = eq(x, ("hp", 5200, 3), ("lp", 13000, 2)) * (np.exp(-t / 0.10) + 0.6 * np.exp(-t / 0.012)) * np.minimum(t / 0.0008, 1)
    x = clip(x / np.abs(x).max(), 9, 0.05, 2.4)
    _memo[("ride", seed, sec)] = ends(x / np.abs(x).max(), 0, 25)
    return _memo[("ride", seed, sec)]


def thud(semi=0, sec=1.3, drop=3.4):
    """The floor gives way."""
    n = int(sec * SR)
    t = np.arange(n) / SR
    f = note(semi) * (0.62 + drop * np.exp(-t / 0.055) + 0.38 * np.exp(-t / 0.5))
    x = clip(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.42), 9, 0.15, 2.4)
    return ends(x / np.abs(x).max(), 0.5, 160)


# --- his voice ------------------------------------------------------------------------------------------------------------

def deep(text, pitch=-7.0, speed=0.86, near=False, note_=2 * G1, burnt=10.0):
    """Too low, too slow, no expression. near: right behind you, without any room."""
    x = hs.say(text, speed, pitch)
    x = squash(eq(x, ("hp", 55, 2), ("high", 2600, 7), ("bell", 170, 3, 0.9)), -28, 6, 2, 70)
    x = x / np.std(x)
    v = hs.vocode(x, [note_ / 2, note_, note_ * 2 ** (1.06 / 12), note_ * 2.01])
    v = v / np.std(v) * (0.45 if near else 1.0) + (1.25 if near else 1.0) * x
    if near:
        v = clip(eq(v / 3.4, ("low", 190, 5), ("bell", 2300, 3, 0.9)), 6, 0.08, 2.4)
        v = eq(v, ("hp", 48, 2), ("lp", 7500, 2))
    else:
        v = clip(eq(v / 4.0, ("bell", 1500, 4, 0.8), ("bell", 2800, 3, 1.0)), burnt, 0.14, 2.6)
        v = eq(v, ("hp", 70, 2), ("bell", 150, 4, 0.9), ("lp", 5200, 2))
    return ends(v / np.abs(v).max(), 3, 30)


# --- the song --------------------------------------------------------------------------------------------------------------

class Song(hs.Song):
    """hardstyle.Song, but the low end belongs to the kick alone and is kept in one place."""

    def __init__(self, bpm, bars):
        super().__init__(bpm, 0, bars)
        self.low = []                                                # (beat, kick, gain) for the rumble
        self.rests = []                                              # (from, to) beats without rumble

    def hit(self, beat, beats=1.0, semi=0, db=0.0, push=1.0, gap=0.86, roll=True, **k):
        x = kick(semi, max(0.06, beats * self.P * gap), **k)
        self.put("kick", beat, x, db)
        self.kicks.append((beat, push))
        if roll:
            self.low.append((beat, x, g(db)))
        return x

    def pressure(self, **k):
        """The rumble of all kicks, silent where the song wants silence."""
        y = rumble([(self.at(b), x, a) for b, x, a in self.low], self.size, **k)
        c = np.zeros(self.size)
        for b, x, a in self.low:                                      # only as long as there are kicks: half a beat after the last one it is gone
            i = self.at(b)
            c[i: i + int(1.02 * self.P * SR)] = 1.0
        for a, b in self.rests:
            c[self.at(a): self.at(b)] = 0.0
        w = int(0.006 * SR)
        c = np.convolve(c, np.ones(w) / w, "same")
        return y * c


def side(x):
    return np.stack([x, x], axis=1) if x.ndim == 1 else x


def layers(s, mix, rum=-6.0, **rk):
    """Every layer at its level. mix: bus -> (LUFS while it plays, how far a kick pushes it down (dB, hold, back) or None,
    room (seconds, dB, low cut, high cut) or None)."""
    import music_lab as lab
    out = {}
    if s.low:
        y = s.pressure(**rk)
        s.bus["rumble"] = side(y).astype(np.float32)
    for name, x in s.bus.items():
        lv, duck, room = mix[name]
        v = lab.lufs(x)[0]
        x = x * np.float32(g(lv - v))
        y = x
        if room:
            y = y + hs.hall(x, room[0], 0.018 if room[0] < 2 else 0.035, room[2], room[3]) * np.float32(g(room[1]))
        if duck:
            y = y * s.duck(*duck)
        if name not in ("voice", "kick", "rumble", "near"):
            y = y * s.silence(-60.0)
        if name not in ("kick", "rumble"):
            y = mono_low(y)
        out[name] = y.astype(np.float32)
    return out
