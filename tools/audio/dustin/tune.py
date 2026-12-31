"""Is the tune audible in the finished mix? For every note that the score wants, the strongest pitch class in the mix at that moment is looked up
(harmonic sum over a fine spectrum). python -I tune.py file.mp3 info.json   (info: "tunes": [[name, [[midi, start s, length s], ...]], ...])"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import look  # noqa: E402
from core import SR, spell  # noqa: E402


def salience(s, lo=57, hi=93):
    """Harmonic sum for every semitone from lo to hi."""
    n = 1 << 16
    w = np.hanning(len(s))[:, None]
    S = np.sqrt((np.abs(np.fft.rfft(s * w, n, axis=0)) ** 2).sum(1))
    f = np.arange(len(S)) * SR / n
    # flatten: every third of an octave counts the same
    e = np.interp(f, f[::64], [S[max(1, int(i * 0.8)): int(i * 1.25) + 2].mean() for i in range(0, len(S), 64)])
    S = np.minimum(S / (e + 1e-9), 6.0)
    out = np.zeros(hi - lo + 1)
    for k in range(lo, hi + 1):
        f0 = 440 * 2 ** ((k - 69) / 12)
        for h in range(1, 9):
            a, b = f0 * h * 2 ** (-0.35 / 12), f0 * h * 2 ** (0.35 / 12)
            if b > 9000:
                break
            i, j = int(a * n / SR), int(b * n / SR) + 2
            out[k - lo] += S[i:j].max() / h ** 0.5
    return out


def check(x, notes, side=False):
    """-> per note: (rank of the intended pitch class, strongest pitch class)"""
    r = []
    for m, a, l in notes:
        i, j = int((a + min(0.05, l * 0.3)) * SR), int((a + l) * SR)
        s = x[i:j]
        if len(s) < 1500:
            continue
        v = salience(s if not side else (s[:, :1] - s[:, 1:]))
        pc = np.array([max(v[k] for k in range(len(v)) if (k + 57) % 12 == c) for c in range(12)])
        o = np.argsort(-pc)
        r.append((int(np.where(o == int(m) % 12)[0][0]) + 1, int(o[0]), int(m) % 12, l))
    return r


def main():
    x = look.decode(sys.argv[1])
    I = json.load(open(sys.argv[2]))
    names = "C C# D Eb E F F# G G# A Bb B".split()
    for name, notes in I["tunes"]:
        r = check(x, notes)
        if not r:
            continue
        w = np.array([q[3] for q in r])
        one = np.array([q[0] == 1 for q in r])
        two = np.array([q[0] <= 2 for q in r])
        print("%-26s %3d notes: strongest %3.0f %%, among the first two %3.0f %% (by length %3.0f %%)   %s" % (name, len(r), 100 * one.mean(), 100 * two.mean(), 100 * (one * w).sum() / w.sum(), " ".join(names[q[2]] if q[0] == 1 else "%s(%d:%s)" % (names[q[2]], q[0], names[q[1]]) for q in r[:34])))


if __name__ == "__main__":
    main()
