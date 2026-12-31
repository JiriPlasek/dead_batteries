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
    return keep("product", (3, name, seed), make).astype(np.float64)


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
