"""The third attempt at the last boss: the hardest one. Everything stands on a low G (49 Hz), and inside every kick is the side of
a real bin lorry that somebody hits. It rings at 86 Hz, a little under the G above, and is tuned up to it.

Few things, all of them big: the blow, the floor that keeps shaking after it, a reversing beeper that learns to scream, and
bins, a digger's bucket, a printing press and compressed air for drums. Recordings: Sonniss bundles. Voice: Kokoro-82M."""
import glob
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
import hardstyle as hs  # noqa: E402
import terror as T  # noqa: E402
from dsp import SR, g  # noqa: E402
from hardstyle import clip, down, ease, ends, eq, sweep  # noqa: E402
from terror import burn, rec, wide  # noqa: E402

ROOT = T.G1                                  # 49 Hz
OS = 4
EXTRA = os.path.join(dsp.ROOT, "shots", "audio", "_work", "dl")      # recordings that are only on trial
_memo = {}


def once(key, make):
    if key not in _memo:
        _memo[key] = make()
    return _memo[key]


def src(key):
    """A recording on trial, or one that is already in the list."""
    p = glob.glob(os.path.join(EXTRA, key + ".*"))
    return p[0].replace("\\", "/") if p else key


def cut(key, a, b, semi=0.0, rev=False):
    return rec(src(key), a, b, semi, rev)


def edge(x, thr=0.25):
    """Starts where the hit starts."""
    i = int(np.argmax(np.abs(x) > thr * np.abs(x).max()))
    return x[max(0, i - int(0.0012 * SR)):]


# --- the blow -----------------------------------------------------------------------------------------------------------------

CARGO = ((16.10, 2.2), (2.36, 2.2), (11.64, 2.2), (1.53, 2.2), (35.27, 1.2))   # the side of the lorry, five places


def side_of_lorry(i=0, sec=0.13):
    """One real hit on the cargo body, only its first moment, through a torn speaker."""
    def make():
        a, semi = CARGO[i % len(CARGO)]
        x = edge(cut("z_cargo", a, a + 0.5, semi), 0.3)[: int(sec * SR)]
        t = np.arange(len(x)) / SR
        x = eq(x, ("hp", 95, 2), ("bell", 190, 3, 0.9), ("bell", 520, 3, 0.8), ("high", 1500, 9))
        x = burn(x, 15, 95, 6500, 0.10, 2.6, 2) * np.exp(-t / (sec * 0.42))
        x = sweep(x, 500 + 7500 * np.exp(-t / 0.014), 0.7)               # one hit, not the rattle after it
        return ends(x / np.abs(x).max(), 0.2, 12)
    return once(("lorry", i, sec), make)


LOW = [4.0, 2.0, 2.0, 4.5, 0.68]             # dB at the note, at its octave, at the twelfth and around 190 Hz; how much of the floor is left after the hit


EDGE = [2.6, 1.2, 1.3, 2.4]                    # the tear in its first 10 ms, the tick, the lorry, and how hard all of it is pressed together


def blow(semi=0, sec=0.35, hard=1.0, body=1.0, sink=1.4, lorry=0, roar=1.0, top=None):
    """The kick. 2 ms of tearing, a fall through the chest (300 to 60 Hz) in 40 ms, then the floor, which sinks a little.
    hard: the torn beginning. roar: how long its mouth stays open. sink: semitones the tail falls by its end."""
    key = ("blow", semi, int(sec * SR), hard, body, sink, lorry, roar, top)
    if key in _memo:
        return _memo[key]
    fs = SR * OS
    n = int(sec * SR) * OS
    t = np.arange(n) / fs
    e = lambda tau: np.exp(-t / tau)
    f0 = T.note(semi) * 2 ** (-sink / 12 * np.clip((t - 0.10) / max(sec - 0.10, 0.02), 0, 1) ** 1.5)
    ph = 2 * np.pi * np.cumsum(f0 * (1 + 2.1 * e(0.015) + 0.85 * e(0.040)) + 330 * e(0.0045) + 2400 * e(0.0009)) / fs
    s = np.sin(ph)
    hold = np.where(t < 0.60 * sec, 1.0, np.cos(np.clip((t - 0.60 * sec) / (0.40 * sec), 0, 1) * np.pi / 2))
    # the floor: a sine, squared off, with the second harmonic in it so that small speakers know the note
    low = clip(s + 0.34 * np.sin(2 * ph + 0.5), 14, 0.22, 2.3)
    low = eq(low, ("lp", 400, 2), ("bell", ROOT, LOW[0], 1.0), ("bell", 2 * ROOT, LOW[1], 1.2), ("bell", 3 * ROOT, LOW[2], 1.4), ("bell", 4.35 * ROOT, LOW[3], 1.0), fs=fs)
    low = low * (LOW[4] + (1 - LOW[4]) * np.where(t < 0.085, 1.0, np.exp(-(t - 0.085) / 0.045))) * hold
    # the tear: the same wave folded over itself, mouth open at first, shut after a tenth of a second
    r = np.random.default_rng(5)
    dust = signal.resample_poly(r.standard_normal(n // OS + 2), OS, 1)[:n]
    fold = np.sin((4.5 + 17 * e(0.030) + 4 * e(0.12)) * s + 0.8) + dust * (0.55 * e(0.012) + 0.16 * e(0.09))
    fold = clip(eq(fold, ("hp", 180, 2), ("bell", 420, 3, 0.8), ("bell", 1300, 4, 0.8), fs=fs), 15, 0.12, 3.0)
    fold = sweep(fold, 430 + 260 * roar + 7200 * e(0.016) + 2100 * roar * e(0.050), 0.8, "low", fs)
    fold = eq(fold, ("hp", 170, 2), ("bell", 3200, -3, 0.9), fs=fs) * (0.08 + 0.14 * roar + (0.92 - 0.14 * roar) * e(0.040 * (0.6 + 0.4 * roar)) + EDGE[0] * e(0.010)) * hold
    x = 1.0 * body * low + 0.62 * hard * fold
    y = down(eq(x, ("hp", 25, 2), ("lp", 15000, 4), fs=fs), OS)
    y = y / np.abs(y).max()
    t = np.arange(len(y)) / SR
    # what you feel in the teeth, and the lorry
    tick = np.sin(2 * np.pi * np.cumsum(1900 + 6500 * np.exp(-t / 0.0010)) / SR) * np.minimum(t / 0.00015, 1) * np.exp(-t / 0.0022)
    y = y + EDGE[1] * hard * tick
    if lorry is not None:
        q = side_of_lorry(lorry)
        m = min(len(q), len(y))
        y[:m] += EDGE[2] * hard * q[:m]
    z = signal.resample_poly(y, OS, 1)
    y = down(clip(z, EDGE[3], 0.0, 6.0), OS)[: len(y)]
    if top:
        y = eq(y, ("lp", top, 2), ("lp", top * 1.6, 2))
    y = ends(y, 0.0, 7.0)
    y /= np.abs(y).max()
    _memo[key] = y
    return y


# --- him ------------------------------------------------------------------------------------------------------------------------

def beep(f, sec, scream=0.0, bend=0.0, up=0.0, seed=1, shake=0.0):
    """A reversing beeper. scream 0: a clean piezo square, 1: the same one through a dying amplifier, an octave lower as well.
    up: semitones it climbs first, bend: semitones it has fallen by the end."""
    fs = SR * OS
    n = int(sec * SR) * OS
    t = np.arange(n) / fs
    u = t / sec
    c = up * np.sin(np.clip(u / 0.45, 0, 1) * np.pi / 2) + (bend - up) * np.clip((u - 0.35) / 0.65, 0, 1) ** 1.5
    c = c + shake * np.clip(u * 1.6, 0, 1) * np.sin(2 * np.pi * 27.0 * t)
    fr = f * 2 ** (c / 12) * (1 + 0.18 * np.exp(-t / 0.004))
    ph = 2 * np.pi * np.cumsum(fr) / fs
    a = clip(np.sin(ph) + 0.2 * np.sin(3 * ph + 0.3), 9, 0.10, 3.0)
    if scream:
        r = np.random.default_rng(seed)
        dust = signal.resample_poly(r.standard_normal(n // OS + 2), OS, 1)[:n]
        b = np.sin(0.5 * ph + (2.2 + 2.6 * u) * np.sin(ph * 1.0065 + 0.4)) + 0.55 * np.sign(np.sin(0.5 * ph * 0.9925)) + 0.30 * dust * (0.4 + u)
        b = clip(eq(b, ("hp", 220, 2), ("bell", 850, 5, 0.9), fs=fs), 16, 0.16, 2.6)
        v = 900 + 1500 * np.sin(np.pi * np.clip(u * 1.1, 0, 1)) ** 2
        b = 0.55 * b + 0.9 * sweep(b, v, 2.2, "band", fs)
        a = (1 - 0.62 * scream) * a + 1.15 * scream * b
        a = clip(a, 6, 0.08, 3.0)
    y = down(eq(a, ("hp", 240, 2), ("bell", 3100, -6, 0.8), ("lp", 6200, 2), fs=fs), OS)
    return ends(y / np.abs(y).max(), 1.2, 5.0)


def hiss(sec=0.085, seed=0):
    """Compressed air. The off-beat."""
    def make():
        x = edge(cut("z_pneu", 0.0, 0.9), 0.2)
        x = x[int(0.05 * SR * seed): int(0.05 * SR * seed) + int(sec * SR)]
        t = np.arange(len(x)) / SR
        h = hs.hat(sec, 1 + seed)
        n = min(len(x), len(h))
        m = edge(cut("z_bucket", 5.50, 5.9, 9 + seed), 0.3)[:n]
        m = np.pad(m, (0, n - len(m)))
        y = 0.8 * x[:n] / np.abs(x).max() + 0.7 * h[:n] / np.abs(h).max() + 0.5 * eq(m, ("hp", 3000, 2)) / 0.4
        y = clip(eq(y, ("hp", 4200, 3), ("lp", 14500, 2)) * (0.25 + 0.75 * np.exp(-t[:n] / 0.030)) * 1.6, 7, 0.05, 2.6)
        return wide(ends(y / np.abs(y).max(), 0.3, 14), 0.5, 11 + seed)
    return once(("hiss", sec, seed), make)


def bucket(i=0):
    """The clap: a digger's bucket, a sledgehammer and a pair of hands."""
    def make():
        a = edge(cut("z_bucket", 5.50, 5.95, (-2, -3.5, 0)[i % 3]), 0.3)[: int(0.24 * SR)]
        b = edge(rec("t_sledge", 0, 0.5, 1), 0.2)[: int(0.2 * SR)]
        c = hs.clap(3 + i % 3)
        n = max(len(a), len(b), len(c))
        x = np.zeros(n)
        for v, k in ((burn(a, 13, 200, 6500, scoop=3), 1.0), (burn(b, 12, 220, 6000), 0.55), (c / np.abs(c).max(), 0.55)):
            x[: len(v)] += k * v
        t = np.arange(n) / SR
        x = x * (0.22 + 0.78 * np.exp(-t / 0.055))
        return wide(ends(x / np.abs(x).max(), 0.2, 30), 0.8, 21 + i)
    return once(("bucket", i % 3), make)


def bin_(i=0, semi=0.0, sec=0.17):
    """A steel bin, tuned: 206 Hz is its note, the G below middle C is where it has to be."""
    def make():
        a = (2.81, 6.50, 3.00, 6.63)[i % 4]
        x = edge(cut("z_bin", a, a + 0.6, -0.86 + semi), 0.3)[: int(sec * SR)]
        t = np.arange(len(x)) / SR
        x = burn(eq(x, ("bell", 700, 7, 0.7), ("high", 1500, 10)), 13, 150, 5200, 0.12, 2.6, 3) * np.exp(-t / (0.5 * sec))
        return ends(x / np.abs(x).max(), 0.2, 25)
    return once(("bin", i % 4, semi, sec), make)


def press_loop(bpm, bars=1):
    """The printing press: one turn takes 1.791 s, here it takes one bar."""
    def make():
        bar = 240.0 / bpm
        x = dsp.load(src("z_press"), 7.0, 7.0 + 1.791 * (bars + 0.2)).astype(np.float64)
        x = dsp.rate(x, 1.791 / bar).astype(np.float64)
        n = int(round(bar * bars * SR))
        k = int(0.03 * SR)
        y = x[: n + k].copy()
        y[:k] = y[:k] * ease(k) + y[n: n + k] * ease(k)[::-1]
        y = eq(y[:n], ("hp", 900, 2), ("bell", 3000, -3, 0.8), ("lp", 9000, 2))
        y = clip(y / (3.0 * np.std(y)), 10, 0.05, 2.4)
        return wide(y / np.abs(y).max(), 0.8, 31)
    return once(("press", bpm, bars), make)


def debris(sec=3.4):
    """The wall comes down: stone, steel and a shelf of things, without the first hit, which is the kick's business."""
    def make():
        n = int(sec * SR)
        y = np.zeros((n, 2))
        for key, a, b, semi, gain, at_, lo, hi, sd in (("stone_house", 0.4, 4.5, -4, 1.0, 0.02, 90, 5200, 1), ("z_hold", 6.60, 8.6, -5, 1.0, 0.0, 80, 4200, 2), ("rusty_collapse", 0.0, 2.6, -3, 0.6, 0.10, 160, 5200, 3),
                                                       ("t_chain_axe", 0.0, 2.2, -5, 0.5, 0.0, 200, 5200, 4)):
            x = burn(rec(src(key), a, b, semi), 10, lo, hi, 0.1, 2.4, 3)
            x = wide(ends(x, 0.5, 400), 0.9, 40 + sd)
            i = int(at_ * SR)
            m = min(len(x), n - i)
            y[i: i + m] += gain * x[:m]
        t = np.arange(n) / SR
        y *= (0.25 * np.exp(-t / 1.1) + 0.75 * np.exp(-t / 0.35))[:, None]
        return ends(y / np.abs(y).max(), 0.3, 500)
    return once(("debris", sec), make)


# --- his voice ------------------------------------------------------------------------------------------------------------------

def him(text, pitch=-6.0, speed=0.86, throat=0.35, near=False):
    """terror.deep with somebody larger standing behind it."""
    def make():
        a = T.deep(text, pitch, speed, near, 2 * ROOT, 11.0)
        x = hs.squash(eq(hs.say(text, speed, pitch), ("hp", 55, 2)), -28, 6, 2, 70)
        low = np.asarray(dsp.stretch(x, 1.0, dsp.semi(-9)), dtype=np.float64)
        n = min(len(a), len(low))
        low = low[:n]
        low = clip(eq(low / np.std(low) / 3, ("low", 160, 5), ("bell", 700, 5, 0.8), ("bell", 2200, 5, 0.9)), 14, 0.15, 2.4)
        e = np.convolve(np.abs(low), np.hanning(900) / 450, "same")
        grit = sweep(np.random.default_rng(2).standard_normal(n) * e, 900.0, 1.2, "band") * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * ROOT * np.arange(n) / SR)))
        y = a[:n] / np.std(a[:n]) + throat * low / np.std(low) + 0.45 * throat * grit / (np.std(grit) + 1e-9)
        y = clip(y / 3.2, 7, 0.1, 2.6)
        y = eq(y, ("hp", 60, 2), ("lp", 7200 if near else 6000, 2))
        return ends(y / np.abs(y).max(), 2, 30)
    return once(("him", text, pitch, speed, throat, near), make)


def trash(sec=0.55):
    """The last word of "Take out the trash." on its own, with more air at the end."""
    def make():
        x = him("Take out the trash.", -6.0, 0.86, 0.35)[int(0.752 * SR):]
        n = int(sec * SR)
        y = np.pad(x, (0, max(0, n - len(x))))[:n]
        return ends(y / np.abs(y).max(), 1.0, 40)
    return once(("trash", sec), make)


# --- the score ------------------------------------------------------------------------------------------------------------------

LO, HI = 16 * 2 ** (6 / 12.0) * ROOT, 16 * 2 ** (7 / 12.0) * ROOT              # the beeper, 1109 Hz: a tritone over the kick. And the note above it


class Song(T.Song):
    def __init__(self, bpm, bars):
        super().__init__(bpm, bars)
        self.swell = []                                              # (from, to, dB) beats in which the floor shakes more than usual

    def pressure(self, **k):
        y = super().pressure(**k)
        for a, b, d in self.swell:
            y[self.at(a): self.at(b)] *= g(d)
        return y

    def blow(self, beat, beats=1.0, semi=0, db=0.0, push=1.0, gap=0.93, roll=True, lorry=None, **k):
        i = (0, 1, 0, 2)[int(beat) % 4] if lorry is None else lorry
        x = blow(semi, max(0.055, beats * self.P * gap), lorry=i, **k)
        self.put("kick", beat, x, db)
        self.kicks.append((beat, push))
        if roll:
            self.low.append((beat, x, g(db)))

    def bar(self, b, hits=(0, 1, 2, 3), semis=(0, 0, 0, 0), db=0.0, **k):
        """hits: beats of the bar. Every blow lasts until the next one, at most one beat."""
        h = sorted(hits)
        for i, q in enumerate(h):
            nx = h[i + 1] if i + 1 < len(h) else 4.0
            self.blow(4 * b + q, min(1.0, nx - q), semis[int(q)], db, **k)


def hook(s, beat, scream=1.0, db=0.0, last=True, half=False):
    """Beep, beep, beep, and then it is not a beeper any more. Eight beats, or four when he is in a hurry."""
    P = s.P
    z = 0.5 if half else 1.0
    for q, f in ((0.5, LO), (1.5, LO), (2.5, HI)):
        s.put("beep", beat + q * z, wide(beep(f, (0.40 if not half else 0.21) * P, scream * 0.8), 0.5, 3), db, 0.0)
    if last:
        n = 2.45 * z
        a = beep(HI, n * P, scream, bend=-13.0, up=4.0, shake=0.7 * scream, seed=int(beat))
        r = cut("t_screech_beast", 1.15, 1.15 + n * P * 1.1, 0)[: len(a)]
        r = burn(r, 9, 300, 3800, 0.1, 2.4, 4)
        a[: len(r)] += 0.55 * scream * r * np.linspace(0.3, 1, len(r))
        s.put("beep", beat + 4.5 * z, wide(T.stopdead(a / np.abs(a).max()), 0.8, 5), db)


def hats(s, b, bars, skip=(), db=0.0, eighths=False):
    for i in range(int(bars * 4)):
        if (b + i // 4) in skip:
            continue
        s.put("hats", 4 * b + i + 0.5, hiss(0.095, i % 2), db)
        if eighths:
            s.put("hats", 4 * b + i + 0.25, hiss(0.04, 1), db - 9)
            s.put("hats", 4 * b + i + 0.75, hiss(0.04, 0), db - 7)


def buckets(s, b, bars, at=(1, 3), skip=(), db=0.0):
    for i in range(bars):
        if b + i in skip:
            continue
        for q in at:
            s.put("bucket", 4 * (b + i) + q, bucket(i + q), db)


def bins(s, b, bars, skip=(), db=0.0):
    """Three against four."""
    for k in range(int(bars * 16 / 3)):
        p = k * 0.75
        if b + int(p // 4) in skip or abs(p % 1) < 1e-6:
            continue
        s.put("bins", 4 * b + p, bin_(k % 4, (0, 0, 1, -6)[k % 4]), db - (0 if k % 4 == 0 else 2.5), (-0.55, 0.5, -0.15, 0.6)[k % 4])


def press(s, b, bars, db=0.0):
    x = press_loop(s.bpm, 1)
    for i in range(bars):
        s.put("press", 4 * (b + i), x, db)


def engine(s, beat, a, sec, db=0.0, semi=-3.0, rise=1.0, stop=True):
    """The diesel, or whatever it is he has instead of one."""
    x = cut("z_revs", a, a + sec * 2 ** (semi / 12) + 0.2, semi)[: int(sec * SR)]
    x = burn(eq(x, ("bell", 160, 5, 0.8)), 15, 70, 3000, 0.14, 2.4, 3) * np.linspace(1 - rise, 1, len(x)) ** 1.2
    s.put("engine", beat, wide(ends(x, 20, 3 if stop else 250), 0.7, 8), db)


def wall(s, beat, db=0.0, big=True):
    s.put("debris", beat, debris(3.4 if big else 1.8), db)
    s.put("boom", beat, T.thud(0, 1.6 if big else 0.9, 4.2), db)


def line(s, beat, text, speed, db=0.0, pitch=-6.0):
    """He says something, and everything else has stopped for it."""
    x = him(text, pitch, speed, 0.35)
    s.put("voice", beat, wide(x, 0.4, 4), db)
    s.words.append((beat, beat + len(x) / SR / s.P, text))


def siren(s, beat, beats, a, b, db=0.0, seed=3):
    """The one on the roof, turned by hand. The recording holds 824 Hz for three seconds; here somebody turns it from a to b."""
    n = int(beats * s.P * SR)
    x = dsp.load("t_siren_hand", 1.95, 5.05).astype(np.float64)
    k = int(0.3 * SR)
    y = x[: len(x) - k].copy()
    y[:k] = y[:k] * ease(k) + x[len(x) - k:] * ease(k)[::-1]
    u = np.linspace(0, 1, n)
    p = np.cumsum(a / 824.0 * (b / a) ** (u ** 1.2) * T.drift(n, 14, seed, 1.0)) % (len(y) - 2)
    i = p.astype(int)
    y = y[i] * (1 - (p - i)) + y[i + 1] * (p - i)
    y = burn(y, 10, 220, 3600, 0.1, 2.4, 4) * np.linspace(0.12, 1, n) ** 0.9
    s.put("siren", beat, wide(ends(y, 250, 4), 0.9, 12), db)


def far(x, rt=4.5, lo=180, hi=2200):
    """The other end of a very large hall."""
    x = T.side(np.asarray(x, dtype=np.float64))
    return hs.hall(np.concatenate([x, np.zeros((int(rt * SR), 2))]), rt, 0.05, lo, hi)


def walk(x, a, b):
    """From one side to the other."""
    th = (np.linspace(a, b, len(x)) + 1) * np.pi / 4
    return np.stack([x * np.cos(th), x * np.sin(th)], 1) * 1.414


def first():
    """160: what he plays while there is still something left of you. 40 bars."""
    s = Song(160, 40)
    P = s.P
    # --- two bars: something reverses in the dark
    for i, q in enumerate((0, 2, 4, 6)):
        s.put("alarm", q, wide(beep(LO, P * 0.96, 0.12 * i), 0.4, 3), -5 + 1.6 * i)
    s.put("alarm", 0, wide(ends(cut("z_pneu", 0, 1.6), 1, 200), 0.6, 2), -7)
    engine(s, 0.5, 51.5, 6.7 * P, 0, -4, 0.9)
    v = T.startup("vac_suck", 3.0, 7.2 * P, 0.12, 1.25, 1.3)
    s.put("engine", 0, wide(ends(burn(v, 9, 160, 4600, 0.1, 2.4, 5) * np.linspace(0.05, 1, len(v)) ** 1.8, 60, 3), 0.8), -3)
    for i in range(2, 7):
        s.blow(i, 1, 0, -15 + 1.6 * i, 0.5, top=70 * 1.75 ** (i - 1), roll=False)
    s.hush.append((7.2, 8))
    # --- 2: the beat
    wall(s, 8, -3, False)
    fill = {5: dict(hits=(0, 1, 2, 3, 3.5)), 11: dict(hits=(0, 1, 2, 2.5, 3), semis=(0, 0, 0, 1)), 13: dict(hits=(0, 1, 2, 3, 3.5, 3.75), semis=(0, 0, 0, 1)),
            14: dict(hits=(0, 1, 2, 3), semis=(0, 0, 1, 1)), 15: dict(hits=(0, 0.5, 1, 1.5, 2, 2.25, 2.5, 2.75), semis=(0, 0, 1, 2))}
    for b in range(2, 16):
        if b != 9:
            s.bar(b, **fill.get(b, {}))
    press(s, 2, 7)
    press(s, 10, 5)
    hats(s, 4, 11, (9,))
    buckets(s, 6, 9, (1, 3), (9,))
    bins(s, 10, 5, (), 0)
    hook(s, 24, 0.5, -1)
    hook(s, 32, 0.7, 0, last=False)
    s.blow(36, 0.36)
    line(s, 36.36, "Take out the trash.", 0.88, pitch=-5.0)
    s.rests.append((36.25, 40))
    wall(s, 40, -4, False)
    s.put("voice", 47.0, wide(trash(), 0.5, 4), 0)
    hook(s, 48, 1.0, 0, last=False)
    hook(s, 52, 1.0, 0, last=False)
    s.put("voice", 55.0, wide(trash(), 0.5, 4), 0)
    for i in range(6):
        s.put("beep", 56 + i + 0.5, wide(beep(LO * 2 ** (i / 12), 0.42 * P, 1.0), 0.5, 3), -1)
    engine(s, 56, 55.0, 5.9 * P, 0, 0, 0.8)
    s.hush.append((63, 64))
    s.rests.append((63, 104))
    # --- 16: he stops. six seconds of a place that is much too large
    wall(s, 64, 1)
    s.put("kick", 64, blow(0, 0.9, lorry=0), 0)
    room = eq(dsp.load(src("z_hold"), 56.0, 64.5).astype(np.float64), ("hp", 60, 2), ("lp", 900, 2))
    s.put("room", 64, wide(ends(room, 900, 500), 0.9, 9), 0)
    for q, c in ((66, 0.0), (70, -0.3), (74, -0.9), (78, -2.2)):
        s.put("far", q, far(beep(LO * 2 ** (c / 12), (1.0 if c > -1 else 1.5) * P, 0.0, bend=c / 2)), 0)
    br = dsp.load("t_breath_scared").astype(np.float64)
    br = eq(br / np.abs(br).max(), ("low", 180, 5), ("high", 4500, -5))
    for q, d in ((67.6, 0), (71.9, 1), (75.4, 2), (78.6, 3)):
        s.put("breath", q, T.side(ends(br, 8, 90)), d)
    m = eq(cut("z_scrape_lfe", 0.2, 4.6, -7), ("bell", 420, 6, 0.8))
    s.put("thing", 68, walk(ends(burn(m, 5, 38, 1500, 0.12, 2.2, 0), 300, 500), -0.9, 0.1), -1)
    m = cut("z_mine", 4.9, 8.6, -2)
    s.put("thing", 73.2, walk(ends(burn(m, 5, 35, 1700, 0.12, 2.2, 0), 60, 700), 0.2, 0.95), 1)
    m = cut("z_traverse", 23.3, 30.0, -7)
    s.put("thing", 70, walk(ends(burn(m, 5, 140, 2300, 0.12, 2.2, 2), 900, 900)[: int(10 * P * SR)], 0.9, -0.6), -6)
    k = hs.played(52, [(0, 14, -8, 70), (0.5, 13.5, -7, 66), (6, 8, -14, 60)], 160, 1.5)
    k = np.asarray(k, dtype=np.float64)
    s.put("choir", 68, far(k * np.minimum(np.arange(len(k)) / (3.5 * SR), 1)[:, None], 5.0, 220, 1500)[: int(19.5 * P * SR)], 0)
    t = np.arange(int(22 * P * SR)) / SR
    sub = np.sin(2 * np.pi * ROOT * t) + 0.9 * np.sin(2 * np.pi * ROOT * 2 ** (1 / 12) * t) + 0.25 * clip(np.sin(2 * np.pi * 2 * ROOT * t), 8)
    s.put("sub", 65.5, T.side(ends(sub * np.linspace(0.15, 1, len(t)), 900, 6)), 0)
    # --- 20: it comes closer, the way these things do before a drop
    q = 80.0
    while q < 88 - 1e-6:
        u = (q - 80) / 8
        st = 1.0 if u < 0.25 else (0.5 if u < 0.62 else 0.25)
        s.put("alarm", q, wide(beep(LO * 2 ** ((-2.2 + 8.2 * u) / 12), min(0.55 * st, 0.4) * P, u), 0.3 + 0.5 * u, 3), -16 + 15 * u)
        s.put("roll", q, hs.snare(-7 + 9 * u), -14 + 13 * u)
        s.put("roll", q + st / 2, wide(bin_(int(q * 4) % 4, 5 * u), 0.6, 6), -15 + 12 * u)
        q += st
    h = T.howl(8 * P, 9, 2 * ROOT, 1.5, 7, 16)
    s.put("riser", 80, ends(h * (np.linspace(0.06, 1, len(h)) ** 1.5)[:, None], 60, 3), 0)
    v = T.startup("retro_vac3", 1.0, 7.6 * P, 0.10, 1.35, 1.2)
    s.put("riser", 80.4, wide(ends(burn(v, 9, 160, 5000, 0.1, 2.4, 5) * np.linspace(0.05, 1, len(v)) ** 1.7, 60, 3), 0.8), -1)
    for i, q in enumerate((84, 85, 86, 86.5, 87, 87.25, 87.5, 87.75)):
        s.blow(q, 0.5, 0, -13 + 1.1 * i, 0.4, top=110 * 1.35 ** i, roll=False)
    # --- 22: and it does not come
    s.put("kick", 88, blow(0, 1.1, sink=5.0, lorry=0), 0)
    s.kicks.append((88, 1.0))
    wall(s, 88, -2)
    s.put("breath", 92.9, T.side(ends(br[: int(0.40 * SR)], 8, 4)), 5)                       # somebody holds their breath
    s.hush.append((94.2, 104))
    x = him("Take out the trash.", -6.0, 0.78, 0.35, True)
    s.put("near", 97.0, T.side(x), 0)
    s.words.append((97.0, 97 + len(x) / SR / P, "Take out the trash."))
    # --- 26: the wall
    wall(s, 104, 2)
    s.put("slam", 104, cut("t_ind18", 0, 5.0, -2), 0)
    s.put("voice", 104.0, wide(trash(0.8), 0.8, 4), 1)
    fill = {27: dict(hits=(0, 1, 2, 3, 3.5)), 29: dict(hits=(0, 1, 2, 2.5, 3, 3.25, 3.5, 3.75), semis=(0, 0, 0, 1)), 31: dict(hits=(0, 1, 2, 3, 3.5)), 33: dict(hits=(0, 1, 2), semis=(0, 0, 0, 0)),
            35: dict(semis=(1, 1, 1, 1)), 36: dict(hits=(0, 1, 2, 3, 3.5)), 37: dict(hits=(0, 1, 2, 2.333, 2.667, 3, 3.333, 3.667), semis=(1, 1, -1, -1)),
            38: dict(hits=(0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5)), 39: dict(hits=(0, 0.5, 1, 1.5, 2, 2.25, 2.5, 2.75), semis=(0, 1, 2, 3))}
    for b in range(26, 40):
        s.bar(b, hard=1.1, roar=1.15, body=1.15, **fill.get(b, {}))
    press(s, 27, 12, 1)
    s.swell.append((104, 160, 0.8))
    hats(s, 27, 12, (33,))
    buckets(s, 28, 11, (1, 3), (33,))
    bins(s, 30, 9, (33,))
    hook(s, 112, 1.0)
    hook(s, 120, 1.0)
    s.put("voice", 135.0, wide(trash(), 0.6, 4), 1)
    s.rests.append((134.9, 136))
    hook(s, 136, 1.0, 1)
    hook(s, 144, 1.0, 1, last=False)
    hook(s, 148, 1.0, 1, last=False)
    s.put("voice", 151.0, wide(trash(), 0.6, 4), 0)
    siren(s, 136, 22.9, 8 * ROOT * 0.82, 8 * ROOT * 1.68)
    for i in range(7):
        s.put("beep", 152 + i + 0.5, wide(beep(LO * 2 ** (i / 12), 0.42 * P, 1.0), 0.6, 3), 0)
    engine(s, 152, 55.0, 6.9 * P, 1, 2, 0.8)
    s.hush.append((159, 160))
    s.rests.append((159, 160))
    s.put("alarm", 159.0, wide(ends(cut("z_pneu", 0, 0.8), 1, 60)[: int(0.9 * P * SR)], 0.6, 2), 2)
    s.sections = [[1, "intro"], [3, "beat"], [17, "break"], [27, "drop"]]
    s.loop = 3
    return s


def second():
    """174: what he plays when he has had enough. 16 bars and the end."""
    s = Song(174, 18)
    P = s.P
    wall(s, 0, 2)
    s.put("slam", 0, cut("t_ind18", 0, 5.0, -1), 0)
    gallop, eight, trip = (0, 1, 2, 3, 3.5), tuple(i / 2 for i in range(8)), (0, 1, 2, 2 + 1 / 3, 2 + 2 / 3, 3, 3 + 1 / 3, 3 + 2 / 3)
    fill = {1: dict(hits=gallop), 3: dict(hits=(0, 1, 2, 2.5, 3, 3.25, 3.5, 3.75), semis=(0, 0, 1, 1)), 5: dict(hits=trip, semis=(0, 0, 1, 1)), 6: dict(semis=(1, 1, 0, 0)), 
            8: dict(hits=eight), 9: dict(hits=eight, semis=(0, 0, 1, 1)), 10: dict(hits=eight), 11: dict(hits=(0, 1, 1.5, 2), semis=(0, 0, -1, 0)), 12: dict(hits=eight), 13: dict(hits=eight, semis=(1, 1, 1, 1)),
            14: dict(hits=eight, semis=(0, 0, 2, 2)), 15: dict(hits=tuple(i / 4 for i in range(13)), semis=(0, 1, 2, 3))}
    for b in range(16):
        if b == 7:
            continue
        s.bar(b, hard=1.2, roar=1.1, body=1.25, sink=1.0, **fill.get(b, {}))
        if b not in (3, 7, 11, 15) and b < 8:                                                       # the motor turns between the blows
            for i in range(16):
                if i % 4 and not any(abs(i / 4 - h) < 0.24 for h in fill.get(b, {}).get("hits", (0, 1, 2, 3))):
                    s.put("bass", 4 * b + i / 4, T.turn(0, 0.25 * P * 0.92, (420, 760, 1100, 620)[i % 4] * (1 + 0.25 * (b % 2)), 1.2), (0, -4, -1.5, 0)[i % 4])
                    s.kicks.append((4 * b + i / 4, 0.3))
    hats(s, 0, 15, (7, 11), 1, True)
    buckets(s, 1, 14, (1, 3), (7, 11), 0)
    bins(s, 4, 11, (7, 11), 0)
    for b in (0, 4, 8, 12):
        hook(s, 4 * b + (0 if b else 4), 1.0, 0, half=True)
        if b:
            hook(s, 4 * b + 4, 1.0, 0, half=True)
    s.blow(28, 0.45, sink=1.0)
    line(s, 28.55, "Collection day.", 0.90)
    s.rests.append((28.35, 32))
    wall(s, 32, -2, False)
    s.put("voice", 47.0, wide(trash(0.45), 0.6, 4), 1)
    s.rests.append((46.9, 48))
    d = T.dread(28 * P, (12, 13, 18.4), 10, (500, 1700), 15, 174 / 60 * 3)
    s.put("drone", 32, ends(d, 20, 4)[: int(27 * P * SR)], 1)
    for q in range(32, 60):
        s.put("ride", q, T.side(T.ride(2)), 0 if q % 2 == 0 else -2)
    x = burn(cut("dryice_shriek", 2.4, 5.8, -5), 9, 250, 3600)[: int(3.9 * P * SR)]
    s.put("beep", 56, wide(T.stopdead(x * np.linspace(0.2, 1, len(x))), 0.9, 6), -1)
    s.rests.append((63.3, 72))
    # it ends the way it began
    s.put("kick", 64, blow(0, 1.4, sink=7.0, lorry=0), 0)
    wall(s, 64, 1)
    h = T.howl(6.2 * P, 2 * ROOT, 6, 0.7, 9, 14, (900, 200))
    s.put("riser", 64.2, ends(h * np.linspace(1, 0.05, len(h))[:, None], 60, 200), -5)
    s.put("far", 67.0, far(beep(LO * 2 ** (-2 / 12), 2.2 * P, 0.0, bend=-9.0), 2.0), 3)
    s.sections = [[1, "drop"], [17, "end"]]
    s.loop = 1
    return s


# bus -> (loudness while it plays, how a blow pushes it away (dB, hold, back), its room (seconds, dB, low cut, high cut))
MIX = {"kick": (-9.6, None, None), "rumble": (-14.5, None, None), "boom": (-15.0, None, None), "debris": (-16.0, (7, 0.05, 0.10), (2.6, -8, 160, 4000)), "slam": (-19.0, (6, 0.05, 0.1), None),
       "hats": (-21.5, (5, 0.02, 0.04), None), "bucket": (-19.0, None, (0.7, -9, 300, 6000)), "bins": (-22.0, (9, 0.035, 0.06), (0.9, -9, 300, 4500)), "press": (-32.0, (11, 0.05, 0.09), None), "ride": (-27.0, (6, 0.03, 0.05), None),
       "beep": (-18.0, (9, 0.035, 0.05), (1.1, -11, 350, 4500)), "voice": (-14.0, (3, 0.03, 0.05), (0.9, -12, 300, 4500)), "bass": (-13.5, None, None), "siren": (-21.0, (12, 0.05, 0.10), (1.6, -10, 300, 3500)), "drone": (-21.5, (14, 0.07, 0.12), (1.8, -10, 200, 3000)),
       "engine": (-19.0, (9, 0.05, 0.08), (0.8, -12, 200, 4000)), "riser": (-18.0, None, (1.2, -10, 200, 4000)), "alarm": (-18.5, (6, 0.03, 0.05), (2.2, -9, 300, 4000)), "roll": (-19.0, None, (1.0, -9, 300, 5000)),
       "room": (-40.0, None, None), "far": (-29.0, None, None), "breath": (-26.0, None, None), "thing": (-28.0, None, (3.5, -8, 90, 1500)), "choir": (-29.0, None, None), "sub": (-24.0, None, None), "near": (-17.5, None, None)}
MIX2 = dict(MIX, rumble=(-13.5, None, None), beep=(-19.0, *MIX["beep"][1:]), bass=(-15.0, None, None), bucket=(-20.0, *MIX["bucket"][1:]), hats=(-22.5, *MIX["hats"][1:]))
