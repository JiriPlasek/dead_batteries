"""A choir that sings words. Kokoro says every syllable once per singer (speak.py); here the mouth is kept and the throat is thrown away: a new one
holds the note, slides, trembles, breathes. Twenty-four of them, none quite in time or in tune with the others.

A line is a list of (syllable or None, [(midi, start s, length s), ...]). The same machine whispers (no throat at all) and shouts (more edge)."""
import os
import sys

import numpy as np
from numba import njit
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
import font  # noqa: E402
from core import SR, comp, eq, g, hz, keep, rng  # noqa: E402

RAW = os.path.join(core.WORK, "raw")
FS = 24000
WIN, HOP, NFFT = 1200, 120, 2048
_w = np.hanning(WIN + 1)[:-1]
FR = np.fft.rfftfreq(NFFT, 1 / FS)
VOICES = {"S": ["af_heart", "bf_emma", "af_bella", "if_sara", "ff_siwis", "bf_isabella"], "A": ["af_kore", "bf_alice", "ef_dora", "af_sarah", "pf_dora", "af_aoede"],
          "T": ["am_michael", "am_puck", "em_alex", "bm_fable", "pm_alex", "am_liam"], "B": ["bm_lewis", "am_fenrir", "bm_daniel", "am_onyx", "bm_george", "im_nicola"]}
PLACE = {"S": -0.45, "A": 0.4, "T": -0.2, "B": 0.25}


def raw(name):
    return np.load(os.path.join(RAW, name + ".npy")).astype(np.float64)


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
    for i in range(14):
        c = np.fft.irfft(np.maximum(s, e) if i else s, NFFT, axis=1)
        e = np.fft.rfft(c * lift, axis=1).real
    lo = signal.sosfilt(signal.butter(2, 1100, fs=FS, output="sos"), x)
    fl = np.lib.stride_tricks.sliding_window_view(lo, WIN)[::HOP]
    fl = fl - fl.mean(axis=1, keepdims=True)
    r = np.fft.irfft(np.abs(np.fft.rfft(fl, 4096, axis=1)) ** 2, axis=1)
    k = r[:, FS // 420: FS // 62].max(axis=1) / (r[:, 0] + 1e-9)
    level = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-10)
    return e, np.clip((k - 0.30) / 0.25, 0, 1), level


_m = {}


def mouth(voice, syl):
    """(resonances, hum, first and last frame of the vowel) of one syllable."""
    if (voice, syl) in _m:
        return _m[(voice, syl)]
    path = os.path.join(core.WORK, "mouths", "%s_%s.npz" % (voice, syl))
    if os.path.exists(path):
        z = np.load(path)
        _m[(voice, syl)] = (z["e"].astype(np.float64), z["h"], int(z["a"]), int(z["b"]))
        return _m[(voice, syl)]
    x = raw("syl_%s_%s" % (syl, voice))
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
    s, t = max(on[0], a - 24), min(on[-1], b + 26)
    e = e[s: t + 1] - (level[top] * np.log(10) / 20)
    _m[(voice, syl)] = (e, hum[s: t + 1], a - s, b - s)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez(path, e=e.astype(np.float32), h=hum[s: t + 1], a=a - s, b=b - s)
    return _m[(voice, syl)]


@njit(cache=True)
def _ola(out, at, y):
    for i in range(len(at)):
        m = at[i]
        for j in range(y.shape[1]):
            if m + j < len(out):
                out[m + j] += y[i, j]


def sing(line, sec, voice, seed=0, shift=1.0, cents=0.0, late=0.0, vib=(5.4, 28.0), edge=0.35, ring=6.0, drift=7.0, air=0.4, dyn=None, slide=0.045, whisper=False):
    """One singer, mono, 44.1 kHz, sec long. dyn: [(second, dB)] loudness; louder is also brighter. edge: pressure in the voice. ring: dB of the
    singer's formant near 3 kHz."""
    r = rng(seed)
    T = int(sec * FS / HOP) + 1
    env = np.full((T, NFFT // 2 + 1), -14.0)
    hum = np.zeros(T)
    gain = np.zeros(T)
    f0 = np.full(T, np.nan)
    marks = [(None, None)] if not line else []
    for syl, notes in line:
        if syl is not None:
            marks.append((syl, [(m, t + late + r.normal(0, 0.008), l) for m, t, l in notes]))
    prev = None
    since = np.full(T, 0.0)
    for j, (syl, notes) in enumerate(marks):
        if syl is None:
            continue
        t0 = notes[0][1]
        t1 = notes[-1][1] + notes[-1][2]
        nxt = marks[j + 1] if j + 1 < len(marks) else None
        close = nxt is not None and nxt[1][0][1] - t1 < 0.12
        if close:
            t1 = nxt[1][0][1]
        e, h, a, b = mouth(voice, syl)
        lead = mouth(voice, nxt[0])[2] if close else 0
        i0, i1 = int(t0 * FS / HOP), int(t1 * FS / HOP)
        coda = min(len(e) - 1 - b, max(4, (i1 - i0) // 3))
        end = max(i0 + 5, i1 - lead - coda)
        idx = np.concatenate([np.arange(a), a + (0.12 + 0.70 * np.linspace(0, 1, end - i0) ** 0.8) * (b - a), np.arange(b + 1, b + 1 + coda)])
        n = np.arange(i0 - a, i0 - a + len(idx))
        ok = (n >= 0) & (n < T)
        idx, n = idx[ok], n[ok]
        if not len(n):
            continue
        k = np.clip(idx.astype(int), 0, len(e) - 2)
        fr = (idx - k)[:, None]
        new = e[k] * (1 - fr) + e[k + 1] * fr
        steady = (idx >= a) & (idx <= b)
        p = 0.5 * np.log(np.mean(np.exp(2 * new), axis=1))
        ref = np.median(p[steady])
        new[steady] += (ref - p[steady])[:, None] * 0.85
        m = min(6, len(n)) if prev is not None and n[0] - prev < 12 else 0
        w = np.ones(len(n))
        if m:
            w[:m] = np.linspace(0.15, 1, m)
        env[n] = env[n] * (1 - w[:, None]) + new * w[:, None]
        hum[n] = hum[n] * (1 - w) + h[k] * w
        gain[n] = 1.0
        u = np.linspace(0, 1, len(n))
        gain[n] *= 0.82 + 0.18 * np.sin(np.pi * np.clip(u * 1.15, 0, 1)) ** 0.7          # every long note swells a little
        prev = n[-1]
        for m_, t, l in notes:
            f0[int(max(0, t) * FS / HOP):] = hz(m_)
            since[int(max(0, t) * FS / HOP):] = t
    f0[: int(np.argmax(~np.isnan(f0)))] = f0[~np.isnan(f0)][0]
    kk = np.exp(-np.arange(60) / max(1.0, slide * FS / HOP / 2.2))
    lf = np.log(f0)
    f0 = np.exp(signal.lfilter(kk / kk.sum(), 1, lf - lf[0]) + lf[0])
    tt = np.arange(T) * HOP / FS
    wander = signal.lfilter([0.02], [1, -0.98], r.standard_normal(T)) * 10 * drift
    tremble = np.clip((tt - since - 0.12) / 0.45, 0, 1)
    f0 = f0 * 2 ** ((cents + wander + vib[1] * tremble * np.sin(2 * np.pi * vib[0] * tt + 6 * r.random() + 1.2 * np.cumsum(r.standard_normal(T)) * 0.02)) / 1200)
    f = np.interp(np.arange(T * HOP) / HOP, np.arange(T), f0)
    f = f * (1 + 0.004 * drift / 10 * signal.lfilter([0.25], [1, -0.75], np.repeat(r.standard_normal(T * 2), HOP // 2)))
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
    if shift != 1.0:
        j = np.clip(FR / shift, 0, FS / 2) / FR[1]
        k = np.minimum(j.astype(int), NFFT // 2 - 1)
        env = env[:, k] * (1 - (j - k)) + env[:, k + 1] * (j - k)
    up_ = np.clip(np.log2(np.maximum(FR, 300) / 300), 0, 3.4)
    dy = np.zeros(T) if dyn is None else np.interp(tt, [q[0] for q in dyn], [q[1] for q in dyn])
    env = env + (edge * 0.9 + np.clip(dy, -24, 6)[:, None] * 0.035) * up_[None]
    c = 2850 if voice[1] == "m" else 3250
    env = env + (ring * np.log(10) / 20) * np.exp(-0.5 * (np.log2(np.maximum(FR, 50) / c) / 0.22) ** 2)[None] * np.clip(hum, 0, 1)[:, None]
    if whisper:
        hum = np.zeros(T)
    out = np.zeros(T * HOP + NFFT)
    breath = np.clip((FR - 1500) / 5000, 0, 1) * air
    fold = np.zeros(NFFT)
    fold[0] = fold[NFFT // 2] = 1
    fold[1: NFFT // 2] = 2
    pp = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.zeros(WIN // 2), pulse, np.zeros(WIN)]), WIN)[::HOP]
    hh = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.zeros(WIN // 2), hiss, np.zeros(WIN)]), WIN)[::HOP]
    g_p, g_h = 2 / _w.sum(), 0.75 / np.sqrt(np.sum(_w ** 2))
    nrm = np.sum(_w[::HOP]) / 2
    sm = np.convolve(gain, np.ones(5) / 5, "same") * g(dy)
    on = np.nonzero(sm > 1e-5)[0]
    for q in range(0, len(on), 1024):
        i = on[q: q + 1024]
        H = np.exp(np.fft.rfft(np.fft.irfft(env[i], NFFT, axis=1) * fold, axis=1)) * sm[i, None]
        v = hum[i, None]
        a = np.fft.rfft(pp[i] * _w, NFFT, axis=1) * g_p * v * (1 - breath)
        b = np.fft.rfft(hh[i] * _w, NFFT, axis=1) * g_h * (1 - v + 0.8 * v * breath)
        _ola(out, (i * HOP).astype(np.int64), np.fft.irfft((a + b) * H, NFFT, axis=1) / nrm)
    out = out[WIN // 2: WIN // 2 + T * HOP]
    out = signal.sosfilt(signal.butter(2, 70, "highpass", fs=FS, output="sos"), out)
    return core.fit(signal.resample_poly(out, 147, 80), int(sec * SR))


def choir(parts, sec, n=6, seed=0, spread=0.013, tune=6.0, edge=0.45, ring=7.0, air=0.35, dyn=None, vib=1.0, balance=None, whisper=False, shift=1.0, real=None):
    """parts: {"S": line, "A": line, "T": line, "B": line}. n singers each. Stereo, dry.
    real: dB of the singers with the words against recorded voices that hold the same notes on "ah" (font.py), for example -6: the words come from the ones, the
    throats from the others."""
    def make():
        out = np.zeros((int(sec * SR), 2))
        for q, (p, line) in enumerate(parts.items()):
            v = p[0]
            r = rng(seed * 31 + q)
            s = np.zeros_like(out)
            for i in range(n):
                x = sing(line, sec, VOICES[v][i % 6], seed * 1000 + q * 100 + i, float(np.clip(r.normal(1.0, 0.035), 0.93, 1.07)) * (0.97 if i >= 6 else 1.0) * shift, float(r.normal(0, tune)), float(abs(r.normal(0, spread))),
                         (float(r.uniform(4.9, 6.1)), float(r.uniform(14, 34)) * vib), edge, ring, 7.0, air, dyn, whisper=whisper)
                x = x / core.rms(x)
                th = (np.clip(PLACE[v] + r.uniform(-0.55, 0.55), -1, 1) + 1) * np.pi / 4
                s += np.stack([x * np.cos(th), x * np.sin(th)], axis=1)
            out += s / np.sqrt(n) * g((balance or {}).get(p, 0.0))
        return out / 2
    k = [(p, [(s, [tuple(round(float(z), 5) for z in m) for m in nn]) for s, nn in line]) for p, line in parts.items()]
    x = keep("choir", (2, k, round(sec, 5), n, seed, spread, tune, edge, ring, air, dyn, vib, balance, whisper, shift), make).astype(np.float64)
    if real is None:
        return x
    y = np.zeros_like(x)
    for p, line in parts.items():
        v = 100 * 10 ** ((balance or {}).get(p, 0.0) / 40)
        y += font.play(font.AAH, [(m, v, max(0.0, t - 0.10), l) for _, nn in line for m, t, l in nn], sec, seed + 7, peak=False)
    if dyn:
        y = y * g(np.interp(np.arange(len(y)) / SR, [q[0] for q in dyn], [q[1] for q in dyn]))[:, None]
    r = core.rms(x)
    return x * g(real) + y / core.rms(y) * r


def words(syls, notes):
    """Syllables under notes [(midi, start s, length s), ...], one each."""
    s = syls.split() if isinstance(syls, str) else syls
    assert len(s) == len(notes), (s, len(notes))
    return [(q, [m]) for q, m in zip(s, notes)]


# --- crowds ---------------------------------------------------------------------------------------------------------------------

CROWD = ["af_heart", "bf_emma", "af_bella", "af_kore", "bf_alice", "ef_dora", "am_michael", "am_puck", "em_alex", "bm_fable", "pm_alex", "am_liam", "bm_lewis", "am_fenrir", "bm_daniel", "am_onyx", "bm_george", "im_nicola",
         "am_adam", "am_echo", "am_eric", "hm_omega", "hm_psi", "am_santa"]


def crowd(what="crowd", n=140, seed=3, spread=0.022, pitch=0.0, men=True):
    """A few hundred people who agree on one word. what: crowd, crowd2, crowdhey, crowdtrash. The loudest vowel sits at the same time for everybody."""
    def make():
        r = rng(seed)
        out = np.zeros((int(3.2 * SR), 2))
        for i in range(n):
            v = CROWD[i % len(CROWD)]
            if men and v[1] == "f" and i % 3:
                v = CROWD[6 + (i * 5) % 18]
            x = signal.resample_poly(raw("%s_%s" % (what, v)), 147, 80)
            sp = 2 ** ((r.normal(pitch, 1.3)) / 12)
            x = core.tape(x, sp)
            e = np.convolve(np.abs(x), np.hanning(1800) / 900, "same")
            a = int(np.argmax(e > 0.35 * e.max()))                        # where the first word begins
            t = 0.35 + r.normal(0, spread)
            i0 = int(t * SR) - a
            x = x / core.rms(x) * r.uniform(0.6, 1.2)
            x = eq(x, ("hp", 180, 2), ("bell", 1500, 3.5, 0.8), ("high", 3000, 3.5))
            far = r.random()
            x = eq(x, ("lp", 9000 - 5500 * far, 1)) * (1 - 0.5 * far)
            th = (r.uniform(-1, 1) + 1) * np.pi / 4
            s0, d0 = max(0, -i0), max(0, i0)
            m = min(len(x) - s0, len(out) - d0)
            out[d0: d0 + m, 0] += x[s0: s0 + m] * np.cos(th)
            out[d0: d0 + m, 1] += x[s0: s0 + m] * np.sin(th)
        return core.norm(core.soft(out / core.rms(out) / 3.5, 4, 0.05, 2.2))
    return keep("crowd", (4, what, n, seed, spread, pitch, men), make).astype(np.float64)               # the word starts 0.35 s in
