"""Claps, hats, rides, snares, metal. Synthetic noise and real cymbals in layers, every hit a little different. All stereo, peak 1.

Real layers: VCSL and VSCO 2 CE (CC0 1.0) and Sonniss GDC recordings that are already on this PC."""
import glob
import os
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
import samples  # noqa: E402
from core import SR, comp, drive, ends, eq, fit, g, glide, keep, lay, line, noise, norm, rng, soft, spread, stereo, sweep, tape  # noqa: E402
from samples import one  # noqa: E402

STRIKE = "Idiophones/Struck Idiophones/"
USED = set()


def uses(*keys):
    """For sounds that come out of the cache: which recordings are inside."""
    USED.update((k, "") for k in keys)


def rec(key, a=0.0, b=None, sp=1.0, hp=None, rev=False):
    """A Sonniss recording that is on this PC (shots/audio/_work/dl or .cache/dl/sonniss_<year>). Stereo, peak 1. Remembers what was used."""
    f = [q for d in (os.path.join(core.ROOT, "shots", "audio", "_work", "dl"),) for q in glob.glob(os.path.join(d, key + ".*"))] + glob.glob(os.path.join(core.DL, "sonniss_*", key + ".*"))
    f = [q for q in f if q.lower().endswith((".wav", ".flac", ".mp3", ".ogg"))]
    if not f:
        raise FileNotFoundError(key)
    USED.add((key, os.path.basename(os.path.dirname(f[0]))))

    def make():
        with sf.SoundFile(f[0]) as h:
            fs = h.samplerate
            h.seek(int(a * fs))
            x = h.read(-1 if b is None else int((b - a) * fs), dtype="float32", always_2d=True).astype(np.float64)
        x = x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, axis=1)
        if fs * sp != SR:
            x = tape(eq(x, ("lp", min(0.45 * fs, 0.45 * SR / (fs * sp / SR)), 4), fs=fs), fs / SR * sp)
        x = x - x.mean(axis=0)
        if hp:
            x = eq(x, ("hp", hp, 2))
        if rev:
            x = x[::-1]
        return norm(ends(x, 1.0, 6))
    return keep("rec", (2, key, a, b, sp, hp, rev), make).astype(np.float64)


# --- made of noise and sines ---------------------------------------------------------------------------------------------------------

def _metal(n, seed, base=317.0):
    """Six squares in no relation to each other, as in every drum machine."""
    r = rng(seed)
    t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for i, k in enumerate((1.0, 1.342, 1.2312, 1.6532, 1.9523, 2.1523)):
        for c in (0, 1):
            f = base * k * (1 + 0.004 * c) * 2 ** (r.normal(0, 6) / 1200)
            y[:, c] += np.sign(np.sin(2 * np.pi * (f * t + r.random())))
    return y / 6


def hat(kind="closed", seed=1):
    def make():
        sec = {"closed": 0.075, "open": 0.26, "tick": 0.035, "shut": 0.13}[kind]
        n = int((sec + 0.05) * SR)
        t = np.arange(n) / SR
        r = rng(seed)
        x = 0.8 * eq(_metal(n, seed, 330 * r.uniform(0.94, 1.07)), ("hp", 7200, 4)) * 3.0 + 0.5 * eq(noise(n, seed + 7, ch=2), ("hp", 6500, 2), ("bell", 9500, 4, 1.0)) * 0.35
        if kind in ("closed", "tick", "shut"):
            x = x * (np.exp(-t / (sec * 0.28)) + 0.25 * np.exp(-t / (sec * 0.8)))[:, None]
            s = one("Hi-Hat Cymbal/HiHat_HitC_v%d_rr%d_Mid.wav" % (2 + seed % 3, 1 + seed % 2), sp=1.12, sec=sec + 0.05, hp=3500)
        else:
            x = x * (0.55 * np.exp(-t / 0.05) + 0.6 * np.exp(-t / 0.16))[:, None] * np.clip((sec + 0.04 - t) / 0.05, 0, 1)[:, None]
            s = one("Hi-Hat Cymbal/HiHat_HitO_rr%d_Mid.wav" % (1 + seed % 2), sp=1.12, sec=sec + 0.05, hp=3500)
        x = norm(x) + 0.8 * fit(s, n)
        x = eq(soft(x * 0.9, 5, 0.0, 2.5), ("hp", 5200 if kind != "open" else 4300, 2), ("bell", 8200, 2.5, 0.8), ("high", 12000, 2))
        return norm(ends(x, 0.1, 6))
    return keep("hat", (4, kind, seed), make).astype(np.float64)


def ride(seed=1, sec=0.5, bell=0.0):
    def make():
        n = int(sec * SR)
        t = np.arange(n) / SR
        s = one("Suspended Cymbal %d/susCymb%d_hit_stick_%s1.wav" % (1 + seed % 2, 1 + seed % 2, "f" if seed % 2 == 0 else "mf"), sp=1.05 + 0.03 * (seed % 3), sec=sec, hp=2500)
        b = one("Suspended Cymbal 1/susCymb1_hit_bell_mf1.wav", sp=1.2, sec=sec, hp=1500)
        x = norm(fit(s, n)) + (0.35 + bell) * norm(fit(b, n)) + 0.5 * norm(eq(_metal(n, seed, 415), ("hp", 6500, 4))) * np.exp(-t / 0.11)[:, None]
        x = eq(soft(x, 6, 0, 2.2), ("hp", 3200, 2), ("bell", 5200, -2, 1.0), ("high", 9000, 3))
        return norm(ends(x * np.exp(-t / (sec * 0.6))[:, None], 0.1, 40))
    return keep("ride", (3, seed, sec, bell), make).astype(np.float64)


def crash(kind="big", seed=1, sec=3.2):
    def make():
        n = int(sec * SR)
        t = np.arange(n) / SR
        a = fit(one(["Clash Cymbals 1/cymbal_crash1_ff2.wav", "Clash Cymbals 1/cymbal_crash1_ff3.wav"][seed % 2], sec=sec, hp=250), n)
        b = fit(one("Suspended Cymbal %d/susCymb%d_hit_fff1.wav" % (1 + seed % 2, 1 + seed % 2), sec=sec, hp=250), n)
        w = eq(noise(n, seed + 3, ch=2), ("hp", 3500, 2), ("lp", 14000, 1)) * (np.exp(-t / 0.35) * 0.4)[:, None]
        x = norm(a) * 0.9 + norm(b) * 0.8 + 0.5 * norm(w)
        if kind == "short":
            x = x * np.exp(-t / 0.22)[:, None]
        x = eq(soft(x, 5, 0, 2.2), ("hp", 350, 2), ("bell", 3200, -2, 0.8), ("high", 8000, 2.5))
        return norm(ends(x, 0.1, 300))
    return keep("crash", (3, kind, seed, sec), make).astype(np.float64)


def swell(sec, seed=1, rel=0.25):
    """A cymbal that comes out of nothing and ends exactly sec after its start (plus rel seconds of air)."""
    def make():
        p = ["Suspended Cymbal 2/susCymb2_cresc_4s.wav", "Suspended Cymbal 1/susCymb1_cresc_4s.wav", "Suspended Cymbal 2/susCymb2_cresc_7s.wav"][seed % 3]
        x = one(p, hp=200)
        e = np.convolve(np.abs(x).max(axis=1), np.hanning(8820), "same")
        top = int(np.argmax(e))
        sp = 1.0 if top / SR > sec else top / SR / sec
        if sp != 1.0:
            x = tape(x, max(sp, 0.6))
            top = int(top / max(sp, 0.6))
        n = int(sec * SR)
        y = x[max(0, top - n): top + int(rel * SR)]
        y = np.concatenate([np.zeros((max(0, n - top), 2)), y])
        u = np.arange(len(y)) / n
        return norm(y * np.minimum(1, u ** 1.6)[:, None] * np.clip((len(y) - np.arange(len(y))) / (rel * SR + 1), 0, 1)[:, None])
    return keep("swell", (3, sec, seed, rel), make).astype(np.float64)


def clap(seed=1, size=1.0):
    """Machine clap, six pairs of hands, a slapstick, a short bright room."""
    def make():
        n = int(0.55 * SR)
        t = np.arange(n) / SR
        r = rng(seed)
        w = eq(noise(n, seed, ch=2), ("bp", 1250, 0, 1.1), ("hp", 600, 2)) * 1.6 + eq(noise(n, seed + 1, ch=2), ("hp", 3000, 2), ("lp", 12000, 2)) * 0.35
        e = np.zeros(n)
        for q in (0.0, 0.0105 + r.normal(0, 0.0006), 0.0205 + r.normal(0, 0.0008)):
            e = np.maximum(e, np.where(t >= q, np.exp(-(t - q) / 0.0045), 0))
        e = np.maximum(e, np.where(t >= 0.030, 0.95 * np.exp(-(t - 0.030) / 0.055), 0))
        x = norm(w * e[:, None])
        h = np.zeros((n, 2))
        for i in range(6):
            s = one("Claps/Clap_rr%d.wav" % (1 + (i + seed) % 6), sec=0.4, sp=r.uniform(0.93, 1.1), hp=500)
            a = int(abs(r.normal(0.006, 0.006)) * SR)
            h[a: a + len(s)] += core.pan(s, r.uniform(-0.8, 0.8))[: n - a]
        k = fit(one("Slapstick/slapstick_rr%d.wav" % (1 + seed % 3), sec=0.3, hp=700), n)
        x = x + 0.8 * norm(h) + 0.5 * norm(k)
        x = soft(eq(x / core.rms(x) / 3, ("bell", 1100, 3, 0.8), ("bell", 3600, 4, 0.8), ("hp", 380, 2)), 9, 0.1, 2.4)
        y = core.wet(x, -11 + 2 * size, 0.0, rt=0.55, pre=0.008, lo=500, hi=10000, seed=31, size=0.03, build=0.008)[:n]
        return norm(ends(eq(y, ("hp", 420, 2), ("high", 7000, 2)), 0.1, 120))
    return keep("clap", (4, seed, size), make).astype(np.float64)


def snare(seed=1, tune=0.0, snap=1.0):
    """For rolls: a real snare, a machine one, noise."""
    def make():
        n = int(0.34 * SR)
        t = np.arange(n) / SR
        s = fit(one("Snare Drum, Modern 1/Snare2_HitSN_v%d_rr%d_Mid.wav" % ((7, 9, 6)[seed % 3], 1 + seed % 2), sec=0.33, sp=core.semi(tune) * 1.05, hp=120), n)
        f = (188 + 120 * np.exp(-t / 0.012)) * core.semi(tune)
        b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.055)
        w = eq(noise(n, seed + 5, ch=2), ("hp", 1700, 2), ("bell", 4200, 4, 0.8), ("lp", 13000, 1)) * (np.exp(-t / 0.06) + 0.25 * np.exp(-t / 0.14))[:, None]
        x = norm(s) + 0.55 * b[:, None] + 0.55 * snap * norm(w)
        x = soft(x / core.rms(x) / 2.6, 9, 0.08, 2.4)
        return norm(ends(eq(x, ("hp", 130, 2), ("bell", 420, -3, 1.0), ("high", 6000, 3)), 0.1, 25))
    return keep("snare", (3, seed, tune, snap), make).astype(np.float64)


def anvil(seed=1, sp=1.0, sec=0.8, dirt=8.0):
    """Struck metal, short: anvils, brake drums, a container door."""
    def make():
        p = ["Anvil/Anvil_Hit1_v3_rr1_Mid.wav", "Brake Drum/BrakeDrum1_Hammer_v3_rr1_Mid.wav", "Anvil/Anvil_Hit3_v3_rr1_Mid.wav", "Brake Drum/BrakeDrum2_Hammer3_v3_rr1_Mid.wav", "Anvil/Anvil_Hit2_v3_rr1_Mid.wav",
             "Brake Drum/BrakeDrum2_Susp_v2_rr1_Mid.wav", "Brake Drum/BrakeDrum1_Susp_v3_rr1_Mid.wav"][seed % 7]
        x = one(p, sec=sec, sp=sp, hp=160)
        x = soft(x / core.rms(x) / 3.2, dirt, 0.12, 2.4)
        t = np.arange(len(x)) / SR
        x = eq(x, ("hp", 220, 2), ("bell", 3200, 3, 0.9)) * np.exp(-t / (sec * 0.5))[:, None]
        return norm(ends(x, 0.1, 30))
    return keep("anvil", (3, seed, sp, sec, dirt), make).astype(np.float64)


def tom(m, sec=0.4, seed=1, dirt=8.0):
    """Tuned industrial tom for fills."""
    def make():
        n = int(sec * SR)
        t = np.arange(n) / SR
        f = core.hz(m) * (1 + 1.6 * np.exp(-t / 0.018))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (sec * 0.42)) + 0.25 * eq(noise(n, seed), ("bp", 1800, 0, 0.7)) * np.exp(-t / 0.02)
        x = drive(x, dirt, 0.15, 2.4, post=(("hp", 45, 2), ("bell", 420, -4, 1.0), ("bell", 2400, 5, 0.8)))
        return norm(ends(spread(x, 0.4, seed), 0.1, 30))
    return keep("tom", (2, m, sec, seed, dirt), make).astype(np.float64)


def gong(sec=6.0, sp=0.7, seed=0):
    p = ["Gong 1/gong_fff.wav", "Gong 1/gong_2_f.wav"][seed % 2]
    return one(p, sec=sec, sp=sp, fade=1.0)


def timp(m, sec=2.0, loud=5):
    n = max(1, 0)
    return samples.play("timpani", [(m, 127 * loud / 5.0, 0.01, sec * 0.6)], sec, seed=n, human=0.0, detune=0.0)
