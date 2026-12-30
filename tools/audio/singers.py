"""A choir of monks who do not exist.

Kokoro voices (Apache 2.0, see make_voice.py) say Latin syllables one at a time. Here every syllable is taken apart into
what the mouth does (the resonances, 200 times a second) and what the throat does (hum or hiss). The throat is thrown
away and replaced by one that holds a note, and the vowels are stretched until they last as long as the score says.
A dozen of these, none quite in time or in tune with the others, in a stone room, are a choir.
python -I tools/audio/singers.py out.wav        a sample to look at"""
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
from dsp import SR  # noqa: E402

FS = 24000                                  # the voices come at this rate, and there is no need for more
WIN, HOP, NFFT = 1200, 120, 2048
_w = np.hanning(WIN + 1)[:-1]

# syllable -> sounds
SOUNDS = {"di": "dˈiː", "es": "ˈɛs", "i": "ˈiː", "rae": "rˈɛː", "il": "ˈiːl", "la": "lˈaː", "sol": "sˈɔːl", "vet": "vˈɛt", "sae": "sˈɛː", "clum": "klˈuːm",
          "in": "ˈiːn", "fa": "fˈaː", "tes": "tˈɛs", "te": "tˈɛ", "da": "dˈaː", "vid": "vˈiːd", "cum": "kˈuːm", "si": "sˈiː", "byl": "bˈiːl", "vil": "vˈiːl", "a": "ˈaː", "o": "ˈɔː", "u": "ˈuː", "hey": "hˈeɪ"}
VERSION = 1                                 # to be raised when the singing changes: takes are kept on disk
MEN = ["bm_lewis", "am_michael", "em_alex", "pm_alex", "am_fenrir", "bm_daniel", "im_nicola"]
_mouths = {}


def _envelope(x):
    """Resonances of every frame, freed from the harmonics of the voice (log, natural), and how much of it is hum."""
    x = np.concatenate([np.zeros(WIN // 2), x, np.zeros(WIN)])
    fr = np.lib.stride_tricks.sliding_window_view(x, WIN)[::HOP] * _w
    s = np.log(np.abs(np.fft.rfft(fr, NFFT, axis=1)) + 1e-5)
    e = s
    lift = np.zeros(NFFT)
    q = 52
    lift[:q] = lift[-q + 1:] = 1.0
    lift[q: q + 16] = np.linspace(1, 0, 16)
    lift[-q - 15: -q + 1] = np.linspace(0, 1, 16)
    for _ in range(14):
        c = np.fft.irfft(np.maximum(s, e) if _ else s, NFFT, axis=1)
        e = np.fft.rfft(c * lift, axis=1).real
    # hum or hiss: does the frame repeat itself?
    lo = signal.sosfilt(signal.butter(2, 1100, fs=FS, output="sos"), x)
    fl = np.lib.stride_tricks.sliding_window_view(lo, WIN)[::HOP]
    fl = fl - fl.mean(axis=1, keepdims=True)
    r = np.fft.irfft(np.abs(np.fft.rfft(fl, 4096, axis=1)) ** 2, axis=1)
    k = r[:, FS // 320: FS // 62].max(axis=1) / (r[:, 0] + 1e-9)
    level = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-10)
    return e, np.clip((k - 0.30) / 0.25, 0, 1), level


def mouth(voice, syl):
    """(resonances, hum, first and last frame of the vowel) of one syllable."""
    if (voice, syl) not in _mouths:
        path = os.path.join(dsp.WORK, "mouth%d_%s_%s.npz" % (VERSION, voice, syl))
        if os.path.exists(path):
            z = np.load(path)
            _mouths[(voice, syl)] = (z["e"], z["h"], int(z["a"]), int(z["b"]))
            return _mouths[(voice, syl)]
        import make_voice as mv
        k = mv.tts()
        x, _ = k.create(SOUNDS[syl] + ".", k.voices[voice], speed=0.75, is_phonemes=True, trim=False)
        x = np.asarray(x, dtype=np.float64)
        x = signal.sosfilt(signal.butter(2, 60, "highpass", fs=FS, output="sos"), x)
        x /= np.abs(x).max()
        e, hum, level = _envelope(x)
        m = np.convolve(np.where(hum > 0.5, level, -80), np.ones(9) / 9, "same")
        top = int(np.argmax(m))
        a = b = top
        while a > 0 and hum[a - 1] > 0.5 and level[a - 1] > level[top] - 7:
            a -= 1
        while b < len(level) - 1 and hum[b + 1] > 0.5 and level[b + 1] > level[top] - 7:
            b += 1
        on = np.nonzero(level > level[top] - 34)[0]
        s, t = max(on[0], a - 26), min(on[-1], b + 30)            # never more than 130 ms of consonant before, 150 after
        e = e[s: t + 1] - (level[top] * np.log(10) / 20)
        _mouths[(voice, syl)] = (e, hum[s: t + 1], a - s, b - s)
        z = _mouths[(voice, syl)]
        np.savez(path, e=z[0].astype(np.float32), h=z[1], a=z[2], b=z[3])
    return _mouths[(voice, syl)]


def sing(score, sec_per_beat, voice, base, tail=0.4, seed=0, shift=1.0, cents=0.0, late=0.0, vib=10.0, hard=0.0, lead=0.3, drift=10.0, air=0.55):
    """One singer. score: [(syllable, [(semitones, beats), ...]), ...], base: Hz of semitone 0.
    hard 0..1: from humming monk to shouting football ground. Returns mono at 44.1 kHz; the first beat is `lead` seconds in."""
    r = np.random.default_rng(seed)
    total = sum(d for _, n in score for _, d in n) * sec_per_beat
    T = int((lead + total + tail) * FS / HOP)
    env = np.full((T, NFFT // 2 + 1), -14.0)
    hum = np.zeros(T)
    gain = np.zeros(T)
    f0 = np.full(T, base)
    at = lead + late
    marks = []
    for syl, notes in score:
        d = sum(q for _, q in notes) * sec_per_beat
        marks.append((at + r.normal(0, 0.008), d, syl, notes))
        at += d
    prev = None
    for j, (t0, d, syl, notes) in enumerate(marks):
        t1 = marks[j + 1][0] if j + 1 < len(marks) else t0 + d
        if syl is None:                                           # a rest
            prev = None
            continue
        e, h, a, b = mouth(voice, syl)
        nxt = mouth(voice, marks[j + 1][2])[2] if j + 1 < len(marks) and marks[j + 1][2] else 0
        i0, i1 = int(t0 * FS / HOP), int(t1 * FS / HOP)
        coda = min(len(e) - 1 - b, max(4, (i1 - i0) // 3))
        end = max(i0 + 6, i1 - nxt - coda)                        # last frame of the vowel
        idx = np.concatenate([np.arange(a), a + (0.12 + 0.70 * np.linspace(0, 1, end - i0) ** 0.8) * (b - a), np.arange(b + 1, b + 1 + coda)])
        n = np.arange(i0 - a, i0 - a + len(idx))
        ok = (n >= 0) & (n < T)
        idx, n = idx[ok], n[ok]
        k = np.minimum(idx.astype(int), len(e) - 2)
        fr = (idx - k)[:, None]
        new = e[k] * (1 - fr) + e[k + 1] * fr
        steady = (idx >= a) & (idx <= b)
        # every frame of the vowel as loud as the others
        p = 0.5 * np.log(np.mean(np.exp(2 * new), axis=1))
        ref = np.median(p[steady])
        new[steady] += (ref - p[steady])[:, None] * 0.85
        m = min(6, len(n)) if prev is not None else 0
        w = np.ones(len(n))
        if m:
            w[:m] = np.linspace(0.15, 1, m)
        env[n] = env[n] * (1 - w[:, None]) + new * w[:, None]
        hum[n] = hum[n] * (1 - w) + h[k] * w
        gain[n] = 1.0
        prev = n[-1]
        t = t0
        for s, q in notes:
            f0[int(t * FS / HOP):] = base * 2 ** (s / 12)
            t += q * sec_per_beat
    # the throat: slides, trembles, is never quite right
    k = np.exp(-np.arange(40) / 7.0)
    f0 = np.exp(signal.lfilter(k / k.sum(), 1, np.log(f0) - np.log(f0[0])) + np.log(f0[0]))
    tt = np.arange(T) * HOP / FS
    wander = signal.lfilter([0.02], [1, -0.98], r.standard_normal(T)) * 10 * drift
    f0 = f0 * 2 ** ((cents + wander + vib * np.sin(2 * np.pi * (4.7 + 1.1 * r.random()) * tt + 6 * r.random()) * np.clip(tt / 0.4, 0, 1)) / 1200)
    f = np.interp(np.arange(T * HOP) / HOP, np.arange(T), f0)
    f = f * (1 + 0.006 * drift / 10 * signal.lfilter([0.25], [1, -0.75], np.repeat(r.standard_normal(T * 2), HOP // 2)))   # no two swings alike
    ph = np.cumsum(f) / FS + r.random()
    d = f / FS
    p = ph % 1.0
    saw = 2 * p - 1
    u = p / d
    saw = saw - np.where(u < 1, u + u - u * u - 1, 0)
    u = (p - 1) / d
    saw = saw - np.where(u > -1, u * u + u + u + 1, 0)
    pulse = -np.diff(saw, prepend=saw[0]) / (2 * d) * 0.5         # harmonics of equal size
    pulse = pulse / np.sqrt(np.mean(pulse ** 2)) * np.sqrt(FS / 2 / f)   # each about 1
    hiss = r.standard_normal(T * HOP)
    fr = np.fft.rfftfreq(NFFT, 1 / FS)
    if shift != 1.0:                                              # a bigger or a smaller head
        j = np.clip(fr / shift, 0, FS / 2) / fr[1]
        k = np.minimum(j.astype(int), NFFT // 2 - 1)
        env = env[:, k] * (1 - (j - k)) + env[:, k + 1] * (j - k)
    if hard:                                                      # more pressure, more edge
        env = env + hard * 0.9 * np.clip(np.log2(np.maximum(fr, 300) / 300), 0, 3.4)[None]
    out = np.zeros(T * HOP + NFFT)
    breath = np.clip((fr - 1500) / 5000, 0, 1) * air
    fold = np.zeros(NFFT)
    fold[0] = fold[NFFT // 2] = 1
    fold[1: NFFT // 2] = 2
    pp = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.zeros(WIN // 2), pulse, np.zeros(WIN)]), WIN)[::HOP]
    hh = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.zeros(WIN // 2), hiss, np.zeros(WIN)]), WIN)[::HOP]
    g_p, g_h = 2 / _w.sum(), 0.75 / np.sqrt(np.sum(_w ** 2))
    norm = np.sum(_w[::HOP]) / 2
    sm = np.convolve(gain, np.ones(5) / 5, "same")
    on = np.nonzero(sm > 0)[0]
    for q in range(0, len(on), 1024):
        i = on[q: q + 1024]
        H = np.exp(np.fft.rfft(np.fft.irfft(env[i], NFFT, axis=1) * fold, axis=1)) * sm[i, None]
        v = hum[i, None]
        a = np.fft.rfft(pp[i] * _w, NFFT, axis=1) * g_p * v * (1 - breath)
        b = np.fft.rfft(hh[i] * _w, NFFT, axis=1) * g_h * (1 - v + 0.8 * v * breath)
        y = np.fft.irfft((a + b) * H, NFFT, axis=1) / norm
        for m, z in zip(i * HOP, y):
            out[m: m + NFFT] += z
    out = out[WIN // 2: WIN // 2 + T * HOP]
    out = signal.sosfilt(signal.butter(2, 70, "highpass", fs=FS, output="sos"), out)
    return signal.resample_poly(out, 147, 80)


def choir(score, sec_per_beat, parts, n=12, seed=0, tail=0.4, hard=0.0, vib=10.0, spread=0.022, lead=0.3, drift=10.0, air=0.55, tune=6.0):
    """parts: Hz of semitone 0 for each voice of the setting, e.g. [110, 165, 220]. Returns stereo, first beat `lead` seconds in."""
    r = np.random.default_rng(seed)
    out = None
    for i in range(n):
        base = parts[i % len(parts)]
        v = MEN[(i * 3 + seed) % len(MEN)]
        x = sing(score, sec_per_beat, v, base, tail, seed * 100 + i, float(np.clip(r.normal(0.97, 0.05), 0.86, 1.08)), float(r.normal(0, tune)), float(r.normal(0, spread)), vib, hard, lead, drift, air)
        x = x / (np.sqrt(np.mean(x[np.abs(x) > 1e-3 * np.abs(x).max()] ** 2)) + 1e-9)
        th = (np.clip((i / max(n - 1, 1) * 2 - 1) * 0.8 + r.normal(0, 0.1), -1, 1) + 1) * np.pi / 4
        if out is None:
            out = np.zeros((len(x), 2))
        out += np.stack([x * np.cos(th), x * np.sin(th)], axis=1)[: len(out)]
    return out / np.sqrt(n)


def lay(words, notes, beats):
    """Words under notes: lay("di es i rae", [3, 2, 3, 0], 2). A note may be a list for several notes on one syllable."""
    out = []
    for w, s in zip(words.split(), notes):
        s = s if isinstance(s, (list, tuple)) else [s]
        out.append((None if w == "-" else w, [(q, beats / len(s)) for q in s]))
    return out


DIES = ("di es i rae di es il la", [3, 2, 3, 0, 2, -2, 0, 0])
TESTE = ("tes te da vid cum si byl la", [-5, [-2, 0], 0, [0, -2], 2, 3, 2, 0])
SOLVET = ("sol vet sae clum in fa vil la", [3, [3, 5], [3, 2], [0, -2], 2, 3, 2, 0])


def main():
    import soundfile as sf
    y = choir(lay(*DIES, 1) + lay(*SOLVET, 1), 0.75, [110.0, 110.0, 164.81])
    sf.write(sys.argv[1], y / np.abs(y).max() * 0.7, SR)


if __name__ == "__main__":
    main()
