"""An orchestra out of single notes: VSCO 2 Community Edition and VCSL (both CC0 1.0).

index(name) reads a folder once, measures how far every file is out of tune and how loud it is, and remembers that. play(name, notes, sec) puts a
part together: nearest sample, turned by a few semitones at most, layers by velocity, round robin, a real release. one(name) is a single hit."""
import glob
import json
import os
import re
import sys

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
from core import DL, SR, ease, eq, fit, g, hz, keep, midi, mono, read, rng, semi  # noqa: E402

V = os.path.join(DL, "vsco2ce", "files").replace("\\", "/")
C = os.path.join(DL, "vcsl", "files").replace("\\", "/")
STR, BR, IDI, MEM = V + "/Strings/", V + "/Brass/", C + "/Idiophones/", C + "/Membranophones/Struck Membranophones/"
# name: folder, pattern, octaves between name and sound (semitones), release s, how early the sound has to start so that it speaks on the beat (s)
SETS = {
    "violins": (STR + "Violin Section/susVib", "*.wav", 12, 0.30, 0.055), "violins_spic": (STR + "Violin Section/Spic", "*.wav", 12, 0.25, 0.012), "violins_pizz": (STR + "Violin Section/Pizz", "*.wav", 12, 0.4, 0.004),
    "violins_trem": (STR + "Violin Section/Trem", "*.wav", 12, 0.3, 0.05),
    "violas": (STR + "Viola Section/susvib", "*.wav", 12, 0.32, 0.06), "violas_spic": (STR + "Viola Section/spic", "*.wav", 12, 0.25, 0.012), "violas_trem": (STR + "Viola Section/trem", "*.wav", 12, 0.3, 0.05),
    "cellos": (STR + "Cello Section/susvib", "*.wav", 12, 0.35, 0.06), "cellos_spic": (STR + "Cello Section/spic", "*.wav", 12, 0.28, 0.014), "cellos_trem": (STR + "Cello Section/trem", "*.wav", 12, 0.3, 0.05),
    "cellos_pizz": (STR + "Cello Section/pizzT", "*.wav", 12, 0.5, 0.004),
    "bass": (STR + "Solo Contrabass/SusVib", "*.wav", 12, 0.35, 0.06), "bass_spic": (STR + "Solo Contrabass/Spic", "*.wav", 12, 0.3, 0.014), "bass_trem": (STR + "Solo Contrabass/Trem", "*.wav", 12, 0.3, 0.05),
    "violin": (STR + "Solo Violin/Arco Vib", "*.wav", 0, 0.3, 0.05),
    "horn": (BR + "F Horn/sus", "*.wav", 12, 0.25, 0.03), "horn_stac": (BR + "F Horn/stac", "*.wav", 12, 0.25, 0.012), "horn_mute": (BR + "F Horn/mute", "*.wav", 12, 0.25, 0.03),
    "trombone": (BR + "Tenor Trombone/sus", "*.wav", 12, 0.22, 0.03), "trombone_stac": (BR + "Tenor Trombone/stac", "*.wav", 12, 0.22, 0.012),
    "trumpet": (BR + "Trumpet/sus", "*.wav", 12, 0.2, 0.02), "trumpet_stac": (BR + "Trumpet/stac", "*.wav", 12, 0.2, 0.01),
    "tuba": (BR + "Tuba/sus", "*.wav", 12, 0.25, 0.03), "tuba_stac": (BR + "Tuba/stac", "*.wav", 12, 0.22, 0.012),
    "organ": (V + "/Keys/Organ/Loud", "Rode_Man*.wav", 0, 0.35, 0.02), "organ_pedal": (V + "/Keys/Organ/Loud", "Rode_Pedal*.wav", 0, 0.4, 0.03),
    "organ_quiet": (V + "/Keys/Organ/Quiet", "NT5_Man*.wav", 0, 0.5, 0.03), "organ_quiet_pedal": (V + "/Keys/Organ/Quiet", "NT5_Pedal*.wav", 0, 0.5, 0.04),
    "timpani": (MEM + "Timpani 1/Hit", "*.wav", None, 1.5, 0.003), "timpani_roll": (MEM + "Timpani 1/Roll", "*.wav", None, 0.7, 0.01),
    "bells": (IDI + "Struck Idiophones/Tubular Bells 1", "*.wav", 12, 3.0, 0.002), "bells2": (IDI + "Struck Idiophones/Tubular Bells 2", "*.wav", 12, 3.0, 0.002),
    "glock": (IDI + "Struck Idiophones/Glockenspiel", "*.wav", 12, 2.0, 0.002), "kalimba": (IDI + "Plucked Idiophones/Kalimba, Kenya", "*.wav", None, 1.0, 0.002),
    "harpsi": (C + "/Chordophones/Zithers/Harpsichord, French/Sustains", "*.wav", 12, 0.18, 0.002), "harpsi_low": (C + "/Chordophones/Zithers/Harpsichord, Flemish/Sustains/Low", "*.wav", 12, 0.18, 0.002),
    "glasses": (IDI + "Friction Idiophones/Wine Glasses/Sustains/Slow", "*.wav", None, 0.8, 0.1),
}


def pitch_of(x, lo=25.0, hi=2500.0, hint=None):
    """Fundamental by normalised autocorrelation of the steadiest part; hint (Hz) decides between octaves."""
    m = mono(x)
    e = np.convolve(m ** 2, np.ones(4410) / 4410, "same")
    p = int(np.argmax(e))
    a = min(p + int(0.08 * SR), max(0, len(m) - int(0.5 * SR)))
    s = m[a: a + int(0.6 * SR)]
    if len(s) < 4000:
        s = m
    s = (s - s.mean()) * np.hanning(len(s))
    n = 1 << int(np.ceil(np.log2(len(s) * 2)))
    r = np.fft.irfft(np.abs(np.fft.rfft(s, n)) ** 2)[: len(s)]
    w = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(len(s)), n)) ** 2)[: len(s)]
    r = r / (r[0] + 1e-12) / (w / w[0] + 1e-3)
    if hint:
        lo, hi = hint * 0.89, hint * 1.12
    i0, i1 = max(1, int(SR / hi)), min(int(SR / lo) + 2, len(r) - 2)
    q = r[i0:i1]
    k = [i for i in range(1, len(q) - 1) if q[i] >= q[i - 1] and q[i] > q[i + 1] and q[i] > 0]
    if not k:
        return None, 0.0
    best = max(q[i] for i in k)
    j = next(i for i in k if q[i] >= 0.88 * best) + i0
    y0, y1, y2 = r[j - 1], r[j], r[j + 1]
    j = j + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
    return SR / j, float(best)


def wav(path, a=0.0, sec=None):
    with sf.SoundFile(path) as f:
        fs = f.samplerate
        if a:
            f.seek(min(int(a * fs), len(f)))
        x = f.read(-1 if sec is None else int(sec * fs), dtype="float32", always_2d=True)
    x = x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, axis=1)
    if fs != SR:
        q = np.gcd(fs, SR)
        x = signal.resample_poly(x, SR // q, fs // q, axis=0)
    return x


_ix = {}


def index(name):
    """[path, midi with cents, layer, seconds until the sound begins, level (loudest 50 ms RMS), length s, how sure]"""
    if name in _ix:
        return _ix[name]
    p = os.path.join(core.WORK, "index_%s.json" % name)
    if os.path.exists(p):
        _ix[name] = json.load(open(p))
        return _ix[name]
    d, pat, shift = SETS[name][:3]
    out = []
    for f in sorted(glob.glob(glob.escape(d) + "/" + pat)):
        x = wav(f, 0, 3.5)
        b = os.path.basename(f)
        said = None
        m = re.search(r"_([A-G][#b]?)(-?\d)(?:_|\.)", b)
        o = re.search(r"_(\d+)(?:_rr\d)?\.wav$", b)
        if name.startswith("organ") and o:
            i = int(o.group(1))
            said = {"organ": 35 + i, "organ_pedal": 23 + i, "organ_quiet": i - 86, "organ_quiet_pedal": i - 28}[name]
        elif m and shift is not None:
            said = midi(m.group(1) + m.group(2)) + shift
        drum = re.match(r"Timpani(\d)_(Hit|Roll)_v(\d)", b)
        if drum:                                     # a kettle has no fundamental; these are the main tones, read from its spectrum
            note, sure = {"1": (41.5, 41.95), "2": (46.8, 47.6), "3": (49.55, 49.5 if drum.group(3) == "5" else 48.6), "4": (52.45, 52.3), "5": (54.6, 54.2)}[drum.group(1)][drum.group(2) == "Roll"], 1.0
        elif said is None:
            fr, sure = pitch_of(x, 40.0 if "timp" in name else 25.0, 400.0 if "timp" in name else 2500.0)
            note = 69 + 12 * np.log2(fr / 440) if fr else 60.0
        else:
            fr, sure = pitch_of(x, hint=hz(said))
            c = 12 * np.log2(fr / hz(said)) if fr else 0.0
            note = said + (c if abs(c) < 0.45 and sure > 0.55 and not name.startswith("bells") else 0.0)
        v = re.search(r"_v[l]?(\d+)_|_vl(\d+)|_v(\d+)", b)
        w = re.search(r"_(ppp|pp|p|mp|mf|f|ff|fff)(?:_|\.|\d)", b)
        layer = int(next(q for q in v.groups() if q)) if v else ({"ppp": 1, "pp": 1, "p": 2, "mp": 3, "mf": 4, "f": 5, "ff": 6, "fff": 7}[w.group(1)] if w else 1)
        a = np.abs(x).max(axis=1)
        st = int(np.argmax(a > 0.02 * a.max()))
        e = np.sqrt(np.convolve((x ** 2).mean(axis=1), np.ones(2205) / 2205, "same"))
        out.append([f, round(float(note), 3), layer, round(max(0, st - 30) / SR, 5), float(e.max()), round(sf.info(f).duration, 2), round(sure, 2)])
    json.dump(out, open(p, "w"), indent=0)
    _ix[name] = out
    return out


_wavs = {}


def _wav(path, a, sec):
    k = (path, a)
    if k not in _wavs or _wavs[k][0] < sec:
        _wavs[k] = (sec, wav(path, a, sec))
    return _wavs[k][1]


def play(name, notes, sec, seed=1, human=0.004, detune=4.0, double=1, wide=1.0, pos=0.0, attack=0.004, release=None, early=None, curve=26.0, gain=0.0, skip=0.0):
    """notes: [(midi, velocity 1..127, start s, length s)] -> stereo. double: how many times the desk plays it, each with other samples.
    curve: dB between the softest and the loudest velocity. skip: seconds cut from the front of each sample (for slow attacks in fast lines)."""
    notes = [tuple(float(q) for q in n) for n in notes]

    def make():
        ix = index(name)
        rel = SETS[name][3] if release is None else release
        ahead = SETS[name][4] if early is None else early
        n = int(sec * SR)
        out = np.zeros((n + SR * 6, 2))
        r = rng(seed)
        turn = {}
        layers = sorted({q[2] for q in ix})
        for d in range(double):
            side = 0.0 if double == 1 else (2.0 * d / (double - 1) - 1.0)
            for m, v, t, l in sorted(notes, key=lambda q: (q[2], q[0])):
                want = layers[min(len(layers) - 1, int(v / 128.0 * len(layers)))]
                c = sorted(ix, key=lambda q: (abs(q[1] - m) + 2.2 * abs(layers.index(q[2]) - layers.index(want))))
                best = abs(c[0][1] - m) + 2.2 * abs(layers.index(c[0][2]) - layers.index(want))
                c = [q for q in c if abs(q[1] - m) + 2.2 * abs(layers.index(q[2]) - layers.index(want)) < best + 0.6] + ([q for q in c if best + 0.6 <= abs(q[1] - m) < 3.6][:2] if d else [])
                k = turn.get(m, d)
                turn[m] = k + 1
                p, note, _, st, lev, length = c[k % len(c)][:6]
                sp = semi(m - note + r.normal(0, detune) / 100.0 + side * 0.03 * (double > 1))
                tt = max(0.0, t - ahead / 1.0 + r.normal(0, human) + abs(side) * 0.004)
                w = _wav(p, st + skip, min((l + rel) * sp * 1.05 + 0.1, length - st - skip))
                k = min(int((l + rel) * SR), int(len(w) / sp) - 4)
                if k < 64:
                    continue
                y = read(w, np.arange(k) * sp)
                a = max(8, int((attack + (0.02 if skip else 0)) * SR))
                e = np.ones(k)
                e[: min(a, k)] = ease(a)[: min(a, k)]
                b = min(int(l * SR), k - 1)
                q = np.arange(k - b)
                e[b:] *= 10 ** (-3 * q / (rel * SR)) * np.minimum(1, (k - b - q) / 200.0)
                y = y * (e * g(curve * (v / 127.0 - 1.0)) / lev * 0.2)[:, None]
                if side or pos:
                    th = (np.clip(pos + 0.55 * side, -1, 1) + 1) * np.pi / 4
                    y = y * np.array([np.cos(th), np.sin(th)]) * np.sqrt(2)
                i = int(tt * SR)
                j = min(k, len(out) - i)
                if j > 0:
                    out[i: i + j] += y[:j]
        out = out[:n] / np.sqrt(double) * g(gain)
        return core.width(out, wide) if wide != 1.0 else out
    return keep("smp", (2, name, notes, round(sec, 5), seed, human, detune, double, wide, pos, attack, release, early, curve, gain, skip), make).astype(np.float64)


def one(path, a=0.0, sec=None, sp=1.0, fade=0.03, hp=None):
    """One recording, beginning at its first sound. path below VCSL or VSCO (first match)."""
    f = sorted(glob.glob(glob.escape(C) + "/**/" + path, recursive=True)) or sorted(glob.glob(glob.escape(V) + "/**/" + path, recursive=True))
    if not f:
        raise FileNotFoundError(path)

    def make():
        x = wav(f[0])
        m = np.abs(x).max(axis=1)
        st = max(0, int(np.argmax(m > 0.02 * m.max())) - 20) + int(a * SR)
        x = x[st: st + (int(sec * SR * sp) + 8 if sec else len(x))]
        if sp != 1.0:
            x = core.tape(x, sp)
        x = core.ends(x, 0.3, fade * 1000)
        return core.norm(eq(x, ("hp", hp, 2)) if hp else x)
    return keep("one", (2, path, a, sec, sp, fade, hp), make).astype(np.float64)


if __name__ == "__main__":
    for n in (sys.argv[1:] or SETS):
        r = index(n)
        if not r:
            print(n, "EMPTY", SETS[n])
            continue
        ms = sorted({round(q[1]) for q in r})
        c = [abs(q[1] - round(q[1])) * 100 for q in r]
        print("%-18s %3d files, %3d..%3d (%2d notes), layers %s, %.1f-%.1f s, starts %.3f..%.3f, cents off: mean %.0f max %.0f, unsure: %d" % (
            n, len(r), ms[0], ms[-1], len(ms), sorted({q[2] for q in r}), min(q[5] for q in r), max(q[5] for q in r), min(q[3] for q in r), max(q[3] for q in r), np.mean(c), max(c), sum(q[6] < 0.55 for q in r)))
