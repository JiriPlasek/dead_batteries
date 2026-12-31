"""Dustin talks. One dry speaker goes in (Kokoro, Apache 2.0; a mixture of two voices, nobody real), a machine with knives comes out:
the speech lowered twice, a choir of saws that speaks along, grit that opens with the mouth, clippers behind all of it.
Also: whispers, the friendly voice of the product, single words for chopping."""
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boxes  # noqa: E402
import choir  # noqa: E402
import core  # noqa: E402
from core import SR, comp, ease, ends, eq, g, hz, keep, noise, norm, rms, saws, semi, soft, spread, stretch, sweep  # noqa: E402


def dry(name, speed=1.0):
    """Raw line at 44.1 kHz, cut tight, even in level."""
    x = signal.resample_poly(choir.raw(name), 147, 80)
    x = eq(x, ("hp", 70, 2))
    e = np.convolve(np.abs(x), np.hanning(400) / 200, "same")
    on = np.nonzero(e > 0.02 * e.max())[0]
    x = x[max(0, on[0] - 600): on[-1] + 2500]
    if speed != 1.0:
        x = stretch(x, 1 / speed)
    return ends(x / rms(x) * 0.1, 3, 25)


def lower(x, pitch, formant):
    """Pitch and size of the head apart from each other (semitones)."""
    y = core.tape(x, semi(formant))                                  # everything lower and slower
    return stretch(y, len(x) / len(y), pitch - formant, crisp=False, formant=True)


def him(name, pitch=-6.0, formant=-3.5, throat=0.45, near=False, chord=(21, 33, 33.06, 45), burnt=10.0, speed=1.0, seed=5, bright=0.0):
    """The big voice, mono, peak 1."""
    def make():
        x = dry(name, speed)
        x = comp(eq(x, ("high", 2600, 6), ("bell", 170, 3, 0.9)), -8, 6, 2, 70)
        a = lower(x, pitch, formant)
        b = lower(x, pitch - 8, formant - 2.5)
        n = min(len(a), len(b))
        a, b = a[:n], b[:n]
        car = sum(saws(np.full(n, hz(m)), SR, 3, 9.0, seed + i, 0.0).mean(axis=1) * w for i, (m, w) in enumerate(zip(chord, (0.8, 1.0, 0.8, 0.7))))
        v = boxes.vocode(a, car, 28, 95, 9500)
        b = eq(b / rms(b), ("low", 170, 4), ("bell", 750, 5, 0.8), ("bell", 2200, 5, 0.9))
        b = soft(b / 2.6, 12, 0.15, 2.4)
        e = np.convolve(np.abs(a), np.hanning(700) / 350, "same")
        e = e / (e.max() + 1e-9)
        r = sweep(noise(n, seed) * e, 700 + 1900 * e, 1.4, "bp") * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * hz(33) * np.arange(n) / SR)))
        y = (1.0 if near else 0.7) * a / rms(a) + (0.45 if near else 0.9) * v / rms(v) + throat * b / rms(b) + 0.4 * throat * r / rms(r)
        y = eq(y, ("bell", 1500, 3, 0.8), ("bell", 2900, 3 + bright, 0.9), ("low", 160, 2))
        y = core.drive(y, 5.0 if near else burnt, 0.12, 2.5, post=(("hp", 62, 2), ("lp", 8500 if near else 7000, 2)))
        y = comp(y, -4, 4, 3, 80)
        return norm(ends(y, 2, 30))
    return keep("him", (4, name, pitch, formant, throat, near, chord, burnt, speed, seed, bright), make).astype(np.float64)


def product(name, seed=1):
    """The friendly voice out of a very small speaker with a cracked cone."""
    def make():
        x = dry(name)
        x = eq(comp(x, -8, 4, 3, 80), ("hp", 340, 3), ("lp", 5600, 3), ("bell", 1500, 5, 1.4), ("bell", 2900, 5, 1.6))
        x = boxes.crush(x, 14700, 8, 0.5)
        x = soft(x / rms(x) / 3.0, 5, 0.15, 2.2)
        n = len(x)
        b = np.sin(2 * np.pi * 50 * np.arange(n) / SR) * 0.02
        return norm(ends(eq(x + b, ("hp", 300, 2), ("lp", 6500, 2)), 2, 20))
    return keep("product", (4, name, seed), make).astype(np.float64)


def whisper(name, seed=3, semis=-2.0, bright=5.0):
    """The same mouth without a throat."""
    def make():
        x = choir.raw(name)
        x = x / np.abs(x).max()
        e, hum, level = choir._envelope(x)
        n = len(e) * choir.HOP + choir.NFFT
        w = noise(n + choir.WIN, seed)
        out = np.zeros(n + choir.NFFT)
        fold = np.zeros(choir.NFFT)
        fold[0] = fold[choir.NFFT // 2] = 1
        fold[1: choir.NFFT // 2] = 2
        e = e + (bright * np.log(10) / 20 * np.clip(np.log2(np.maximum(choir.FR, 400) / 400), 0, 3) / 3)[None]
        fr = np.lib.stride_tricks.sliding_window_view(w, choir.WIN)[:: choir.HOP][: len(e)] * choir._w
        H = np.exp(np.fft.rfft(np.fft.irfft(e, choir.NFFT, axis=1) * fold, axis=1))
        y = np.fft.irfft(np.fft.rfft(fr, choir.NFFT, axis=1) * H, choir.NFFT, axis=1)
        choir._ola(out, (np.arange(len(e)) * choir.HOP).astype(np.int64), y)
        y = signal.resample_poly(out, 147, 80)
        y = eq(core.tape(y, semi(semis)), ("hp", 260, 2))
        k = np.convolve(np.abs(y), np.hanning(500) / 250, "same")
        on = np.nonzero(k > 0.03 * k.max())[0]
        y = y[max(0, on[0] - 900): on[-1] + 2500]
        return norm(ends(comp(y, -6, 4, 3, 90), 4, 40))
    return keep("whisper", (3, name, seed, semis, bright), make).astype(np.float64)


def onset(x, share=0.30):
    """Seconds until the first strong syllable: this is what has to sit on the beat."""
    e = np.abs(eq(core.mono(x), ("hp", 200, 2), ("lp", 1500, 2)))
    e = np.convolve(e, np.hanning(int(0.02 * SR)), "same")
    i = int(np.argmax(e > 0.5 * e.max()))
    while i > 0 and e[i] > share * 0.5 * e.max():
        i -= 1
    return i / SR


def syllables(x, least=0.09):
    """Rough places where something new begins, s (for looking, not for trusting)."""
    e = np.abs(eq(core.mono(x), ("hp", 200, 2), ("lp", 4000, 2)))
    e = np.convolve(e, np.hanning(int(0.03 * SR)), "same")
    e = e / e.max()
    out, low, last = [], 1.0, -1.0
    low = 0.0
    for i in range(0, len(e), 64):
        if e[i] < low:
            low = e[i]
        if e[i] > low * 2.2 + 0.05 and i / SR - last > least:
            out.append(round(i / SR, 3))
            last = i / SR
            low = 2.0
        elif low > 1.5 and e[i] < 2.0:
            low = min(low, e[i]) if i / SR - last > 0.04 else 2.0
    return out


def giant(name, note=33.0, head=0.84, flat=0.75, speed=1.0, dirt=0.35, seed=5, air=0.25, ring=5.0, doubles=3, low=0.5, top=9500.0):
    """The big voice, second design: the mouth of the speaker stays as it is (only larger), the vocal cords are thrown away and replaced by new ones that
    hum the key of the piece. note: midi of his speaking pitch (the octave above carries the words), flat: 1 is a machine on one note, 0 follows
    the melody of the speaker. dirt: share of the clipped copy. Stereo, peak 1."""
    def make():
        x = choir.raw(name)
        x = x / np.abs(x).max()
        e, hum, level = choir._envelope(x)
        T = len(e)
        on = np.nonzero(level > level.max() - 42)[0]
        a, b = max(0, on[0] - 6), min(T, on[-1] + 12)
        e, hum, level = e[a:b], hum[a:b], level[a:b]
        if speed != 1.0:
            m = int(len(e) / speed)
            u = np.linspace(0, len(e) - 1.001, m)
            k = u.astype(int)
            f = (u - k)[:, None]
            e = e[k] * (1 - f) + e[k + 1] * f
            hum, level = np.interp(u, np.arange(len(hum)), hum), np.interp(u, np.arange(len(level)), level)
        T = len(e)
        # the melody of the sentence: falls, with a push on every loud syllable
        lv = np.convolve(level, np.hanning(17) / 8, "same")
        push = np.clip((lv - np.percentile(lv, 60)) / 12, -1, 1)
        fall = np.linspace(1.2, -1.6, T)
        contour = (1 - flat) * (fall * 1.6 + push * 2.2)
        j = np.clip(choir.FR / head, 0, choir.FS / 2) / choir.FR[1]
        k = np.minimum(j.astype(int), choir.NFFT // 2 - 1)
        env = e[:, k] * (1 - (j - k)) + e[:, k + 1] * (j - k)
        c = 2500.0
        env = env + (ring * np.log(10) / 20) * np.exp(-0.5 * (np.log2(np.maximum(choir.FR, 50) / c) / 0.30) ** 2)[None] * np.clip(hum, 0, 1)[:, None]
        env = env + 0.55 * np.clip(np.log2(np.maximum(choir.FR, 400) / 400), 0, 3)[None] * 0.35
        r = core.rng(seed)
        parts = []
        for d, (oc, cents, w) in enumerate([(12, 0.0, 1.0), (12.0, 9.0, 0.6), (12.0, -8.0, 0.6), (0, 3.0, low), (19, 4.0, 0.22)][: 2 + doubles]):
            parts.append((_speak(env, hum, note + oc + contour + cents / 100, r, air, seed + d), w, 0.0 if d in (0, 3) else (-0.6 if d == 1 else 0.6)))
        n = min(len(p) for p, _, _ in parts)
        y = np.zeros((n, 2))
        for p, w, pn in parts:
            y += core.pan(p[:n] / rms(p) * w, pn)
        m = core.mono(y)
        z = eq(m, ("hp", 140, 2), ("bell", 900, 4, 0.8), ("bell", 2300, 4, 0.9))
        z = core.drive(z, 12.0, 0.12, 2.6, post=(("hp", 160, 2), ("lp", 7500, 2)))
        y = y / rms(y) * (1 - dirt) + stereo_(z / rms(z)) * dirt
        y = eq(y, ("hp", 75, 2), ("low", 170, 2), ("bell", 330, -2.5, 0.9), ("bell", 1700, 2.5, 0.8), ("high", 4500, 3), ("lp", top, 2))
        y = comp(y, -5, 3.5, 4, 90)
        return norm(ends(y, 2, 25))
    return keep("giant", (1, name, note, head, flat, speed, dirt, seed, air, ring, doubles, low, top), make).astype(np.float64)


def stereo_(m):
    return np.stack([m, m], axis=1)


def _speak(env, hum, note, r, air, seed):
    """Pulses through a moving mouth (same machine as the choir uses). note: midi per frame. 44.1 kHz, mono."""
    FS, HOP, WIN, NFFT = choir.FS, choir.HOP, choir.WIN, choir.NFFT
    T = len(env)
    tt = np.arange(T)
    f0 = 440 * 2 ** ((np.asarray(note) - 69) / 12) * np.ones(T)
    f0 = f0 * 2 ** (signal.lfilter([0.03], [1, -0.97], r.standard_normal(T)) * 9 / 1200)
    f = np.interp(np.arange(T * HOP) / HOP, tt, f0)
    ph = np.cumsum(f) / FS + r.random()
    d = f / FS
    p = ph % 1.0
    saw = 2 * p - 1
    u = p / d
    saw = saw - np.where(u < 1, u + u - u * u - 1, 0)
    u = (p - 1) / d
    saw = saw - np.where(u > -1, u * u + u + u + 1, 0)
    pulse = -np.diff(saw, prepend=saw[0]) / (2 * d) * 0.5
    pulse = pulse / np.sqrt(np.mean(pulse ** 2)) * np.sqrt(FS / 2 / f)
    hiss = r.standard_normal(T * HOP)
    breath = np.clip((choir.FR - 1500) / 5000, 0, 1) * air
    fold = np.zeros(NFFT)
    fold[0] = fold[NFFT // 2] = 1
    fold[1: NFFT // 2] = 2
    out = np.zeros(T * HOP + NFFT + WIN)
    pp = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.zeros(WIN // 2), pulse, np.zeros(WIN)]), WIN)[::HOP][:T]
    hh = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.zeros(WIN // 2), hiss, np.zeros(WIN)]), WIN)[::HOP][:T]
    H = np.exp(np.fft.rfft(np.fft.irfft(env, NFFT, axis=1) * fold, axis=1))
    v = hum[:, None]
    a = np.fft.rfft(pp * choir._w, NFFT, axis=1) * (2 / choir._w.sum()) * v * (1 - breath)
    b = np.fft.rfft(hh * choir._w, NFFT, axis=1) * (0.75 / np.sqrt(np.sum(choir._w ** 2))) * (1 - v + 0.8 * v * breath)
    choir._ola(out, (np.arange(T) * HOP).astype(np.int64), np.fft.irfft((a + b) * H, NFFT, axis=1) / (np.sum(choir._w[::HOP]) / 2))
    return signal.resample_poly(out, 147, 80)


def boss(name, semis=-5.0, speed=1.3, dirt=0.28, sub=0.40, double=0.45, seed=5):
    """The voice he has in the finished track: the speaker on a tape that runs slow (a head a third larger than a human one), two doubles left and right,
    an octave below that is only felt, and a clipped copy underneath. Stereo, peak 1. (him() is the first design: more broken, less understood.)"""
    def make():
        m = dry(name, speed)
        m = core.tape(m / rms(m), semi(semis))
        m = eq(m, ("low", 160, 3), ("bell", 350, -3, 0.9), ("bell", 2600, 4, 0.7), ("high", 4500, 6))
        m = comp(m, -6, 4, 4, 90)
        m = m / rms(m)
        n = len(m)
        y = np.zeros((n, 2))
        for c, (cents, late) in enumerate(((-13, 0.011), (11, 0.018))):
            q = core.tape(m, 2 ** (cents / 1200))
            d = int(late * SR)
            k = min(len(q), n - d)
            y[d: d + k, c] += q[:k] * double
        y += core.stereo(m)
        if sub:
            z = core.fit(lower(m, -12, -3), n)
            y += core.stereo(eq(z / rms(z), ("lp", 1800, 2))) * sub
        if dirt:
            z = core.fit(core.drive(eq(m, ("hp", 150, 2), ("bell", 1500, 5, 0.7)), 14, 0.12, 2.6, post=(("hp", 200, 2), ("lp", 7000, 2))), n)
            y += core.stereo(z / rms(z)) * dirt
        return norm(ends(y, 2, 20))
    return keep("boss", (1, name, semis, speed, dirt, sub, double, seed), make).astype(np.float64)
