"""The music of the last boss, where the game moves to the beat: two pieces of our own on an exact grid.
python -I tools/audio/build_boss3.py [--try] [id ...]        --try writes to .cache/audio_work/boss3 instead of the game

Writes game/assets/audio/music/<id>.ogg, a preview for people without the game (shots/audio/*.mp3) and, in music.json,
everything the game needs to know where it is in the bar: bpm, first_beat (seconds, start of the first kick), beats_per_bar,
sections [[bar, name], ...], kicks (one letter per beat of the file, x = there is a kick on it) and words [[from, to, text],
...] in seconds, what the robot says. Bars count from 1, bar n starts at first_beat + (n - 1) * 4 * 60 / bpm."""
import json
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_music as bm  # noqa: E402
import dies_irae  # noqa: E402
import locked_rotor
import dsp  # noqa: E402
import music_lab as lab  # noqa: E402
from dsp import SR, g  # noqa: E402
from hardstyle import clip  # noqa: E402

DROP = -9.5                   # loudness inside the drops: twice as loud as the other music, on purpose
PEAK = -1.0                   # true peak of the finished file, after the ogg encoder has had its way with it
SHOTS = os.path.join(dsp.ROOT, "shots", "audio")
CHANT = "made for this game, on the tune of the Dies irae (Gregorian chant, 13th century)"
ABOUT = {"boss3": dict(title="Locked Rotor", author="made for Dead Batteries", preview=("locked_rotor", 1, None)),
         "boss3_fast": dict(title="Dust to Dust (Maximum Suction)", author=CHANT + " and the Toccata and Fugue in D minor by J. S. Bach (BWV 565)", preview=("hardstyle_2", 21, 77))}


def bars(s):
    """[(first bar from 0, bar after the last, name)]"""
    return [(a - 1, b - 1, n) for (a, n), b in zip(s.sections, [q[0] for q in s.sections[1:]] + [s.bars + 1])]


def only(s, x, name):
    B = 4 * s.P * SR
    return np.concatenate([x[int(a * B): int(b * B)] for a, b, n in bars(s) if n == name])


def press(x, gain, ceil):
    """Deliberate clipping, calculated at four times the sample rate; a limiter catches the little that is left."""
    c = g(ceil)
    y = signal.resample_poly(np.asarray(x * gain, dtype=np.float32), 4, 1, axis=0)
    y = signal.resample_poly(c * clip(y / c, 0, 0.0, 5.0), 1, 4, axis=0)[: len(x)]
    return np.asarray(dsp.limit(y, ceil, 1.0, 30.0), dtype=np.float64)


def master(s, x, ceil):
    """As loud as it takes for the drops to be at DROP. What follows the end is the loop start, and the filters should know it."""
    i = int(round((s.loop - 1) * 4 * s.P * SR))
    x = np.asarray(dsp.hp(np.concatenate([x, x[i: i + 2 * SR]]), 28), dtype=np.float64)
    gain = g(DROP - lab.lufs(only(s, x, "drop"))[0])
    for _ in range(10):
        y = press(x, gain, ceil)[: s.n]
        off = DROP - lab.lufs(only(s, y, "drop"))[0]
        if abs(off) < 0.03:
            break
        gain *= g(1.4 * off)
    n = int(0.004 * SR)                                        # what comes before the jump is the same music as before its target
    f = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))[:, None]
    y[-n:] = y[-n:] * (1 - f) + y[i - n: i] * f
    return y


def preview(id, y, s):
    name, a, b = ABOUT[id]["preview"]
    B = 4 * s.P * SR
    os.makedirs(SHOTS, exist_ok=True)
    if b is None:
        sf.write(os.path.join(SHOTS, name + ".wav"), y, SR, subtype="PCM_24")
    x = y[int((a - 1) * B): int((b - 1) * B) if b else len(y)].copy()
    n = int(1.6 * SR)
    x[-n:] *= (np.cos(np.linspace(0, np.pi / 2, n)) ** 1.5)[:, None]
    n = int(0.01 * SR)
    x[:n] *= np.linspace(0, 1, n)[:, None]
    path = os.path.join(SHOTS, name + ".mp3")
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", "256k",
                        "-metadata", "title=" + ABOUT[id]["title"], path], input=x.astype(np.float32).tobytes(), capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode(errors="replace"))
    print("   preview %s, %.0f s, %.1f MB" % (path, len(x) / SR, os.path.getsize(path) / 1e6))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--try" in sys.argv:
        bm.OUT = os.path.join(dsp.ROOT, ".cache", "audio_work", "boss3")
        bm.JSON = os.path.join(bm.OUT, "music.json")
    os.makedirs(bm.OUT, exist_ok=True)
    for id in [a for a in sys.argv[1:] if not a.startswith("--")] or list(ABOUT):
        if id == "boss3":
            s = locked_rotor.score()
            layers = locked_rotor.layers(s)
        else:
            s = dies_irae.SONGS[id]()
            layers = dies_irae.layers(s)
        mix = sum(layers.values())[: s.n].astype(np.float64)
        del layers
        path = os.path.join(bm.OUT, id + ".ogg")
        ceil = -1.7
        while True:
            y = master(s, mix, ceil)
            dsp.write_ogg(path, y, 6.0)
            z = np.asarray(dsp.decode(path), dtype=np.float64)
            top = dsp.true_peak_db(z)
            if top <= PEAK:
                break
            ceil -= top - PEAK + 0.05
        ls = (s.loop - 1) * 4 * s.P
        on = {round(b) for b, push in s.kicks if abs(b - round(b)) < 1e-6}
        hits = "".join("x" if b in on else "-" for b in range(s.bars * 4))
        js = json.load(open(bm.JSON, encoding="utf-8")) if os.path.exists(bm.JSON) else {}
        js[id] = {"file": id + ".ogg", "bpm": float(s.bpm), "first_beat": 0.0, "beats_per_bar": 4, "loop_start": round(ls, 4), "loop_end": round(len(y) / SR, 4), "db": 0.0,
                  "sections": s.sections, "kicks": hits, "words": [[round(a * s.P, 2), round(b * s.P, 2), t] for a, b, t in sorted(s.words)],
                  "title": ABOUT[id]["title"], "author": ABOUT[id]["author"], "licence": "own work", "url": ""}
        bm.save(js)
        print("%-12s %6.1f s  %.2f bpm  %d bars  loop from bar %d (%.3f s)  true peak of the ogg %.2f dB (ceiling %.2f)" % (id, len(y) / SR, s.bpm, s.bars, s.loop, ls, top, ceil), flush=True)
        print("   " + "   ".join("%s %.1f LUFS" % (n, lab.lufs(only(s, z, n))[0]) for n in ("drop", "break", "build")))
        for a, b, name in bars(s):
            print("   bar %3d %-6s %6.1f LUFS  %s" % (a + 1, name, lab.lufs(z[int(a * 4 * s.P * SR): int(b * 4 * s.P * SR)])[0], " ".join(hits[i * 4: i * 4 + 4] for i in range(a, b))))
        if "--try" not in sys.argv:
            preview(id, y, s)


if __name__ == "__main__":
    main()
