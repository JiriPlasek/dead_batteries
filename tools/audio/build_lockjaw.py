import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy import signal

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "dustin")]
import build_music
import core
import dsp
from dsp import SR, g
from music_lab import lufs


ROOT = Path(dsp.ROOT)
TAKES = ROOT / ".cache/audio_work/dustin_demos"
PREVIEW = ROOT / "shots/audio"


def take(name):
    x, rate = sf.read(TAKES / name / (name + ".wav"))
    return signal.resample_poly(x, SR, rate, axis=0)


def trim(x, length):
    n = min(len(x), round(length * SR))
    y = x[:n].copy()
    y[:45] *= np.linspace(0, 1, 45)[:, None]
    y[-441:] *= np.linspace(1, 0, 441)[:, None]
    return y


class Phase:
    def __init__(self, title, bpm, start, end, sections, audio, drop):
        self.title = title
        self.bpm = bpm
        self.beat = 60 / bpm
        self.sections = sections
        self.loop = start
        self.end = end
        self.kicks = ["-"] * end
        self.x = np.zeros((self.at(end), 2))
        origin = round((drop - .002) * SR) - self.at(start)
        i = max(0, -origin)
        self.x[i:] = audio[origin + i:origin + len(self.x)]
        for (bar, kind), stop in zip(sections, [b for b, _ in sections[1:]] + [end // 4 + 1]):
            if kind == "drop":
                self.kicks[4 * (bar - 1):4 * (stop - 1)] = "x" * (4 * (stop - bar))

    def at(self, beat):
        return round(beat * self.beat * SR)

    def overlay(self, at, x, beats, db, low_cut=0):
        y = trim(x, beats * self.beat)
        if low_cut:
            y = dsp.hp(y, low_cut)
        i = self.at(at)
        self.x[i:i + len(y)] += y * g(db)

    def gain(self, points):
        t, d = zip(*points)
        self.x *= g(np.interp(np.arange(len(self.x)), [self.at(b) for b in t], d))[:, None]

    def finish(self, number):
        x = self.x
        high = dsp.hp(x, 950)
        for beat, hit in enumerate(self.kicks):
            if hit == "x" and beat:
                i = self.at(beat)
                w = np.interp(np.arange(-220, 100), [-220, -60, 67, 87], [0, .8, .8, 0])
                x[i - 220:i + 100] -= high[i - 220:i + 100] * w[:, None]
        top = dsp.hp(x.mean(axis=1), 450)
        room = core.reverb(top, rt=(.29, .38, .59)[number - 1], lo=380, hi=9200, pre=.009, damp=.55, seed=32 + number, early=15, size=.036)
        side = room[:, 0] - room[:, 1]
        side *= .18 * np.std(top) / np.std(side)
        x[:, 0] += side
        x[:, 1] -= side
        stops = [b for b, _ in self.sections[1:]] + [self.end // 4 + 1]
        drops = [(self.at(4 * (a - 1)), self.at(4 * (b - 1))) for (a, kind), b in zip(self.sections, stops) if kind == "drop"]
        loud = lufs(np.concatenate([x[a:b] for a, b in drops]))[0]
        x *= g((-9.78, -9.48, -9.23)[number - 1] - loud)
        x = dsp.limit(x, -1.72, 1.0, 36)
        if number == 3:
            t = np.arange(round(.052 * SR)) / SR
            envelope = np.interp(t, [0, .004, .018, .033, .052], [0, 0, 1, .65, 0])
            attack = np.interp(np.arange(-245, 105), [-245, -45, 70, 80], [1, 0, 0, 1])
            for seed, beat in enumerate(i for i, hit in enumerate(self.kicks) if i and hit == "x"):
                i = self.at(beat)
                x[i - 245:i + 105] *= attack[:, None]
                noise = np.random.default_rng(seed).standard_normal(len(t))
                x[i:i + len(t)] += (.045 * dsp.hp(noise, 2200) * envelope)[:, None]
        x[:44] *= np.linspace(0, 1, 44)[:, None]
        n = round(.009 * SR)
        i = self.at(self.loop)
        f = (.5 - .5 * np.cos(np.linspace(0, np.pi, n)))[:, None]
        x[-n:] += (x[i - n:i] - x[-n:]) * f
        self.x = x
        name = "dustin_%d" % number
        path = Path(build_music.OUT) / (name + ".ogg")
        for _ in range(5):
            dsp.write_ogg(str(path), x, 7.0)
            decoded, _ = sf.read(path)
            peak = dsp.true_peak_db(decoded)
            if peak <= -1:
                break
            x *= g(-1.06 - peak)
        else:
            raise RuntimeError("Peak above the ceiling for " + name)
        print(name, self.title, self.bpm, len(x) / SR, "s", peak, "dBTP", flush=True)
        return name, dict(file=path.name, bpm=self.bpm, first_beat=0.0, beats_per_bar=4,
                          loop_start=round(i / SR, 6), loop_end=round(len(x) / SR, 6), db=0.0,
                          sections=self.sections, kicks="".join(self.kicks), words=[], title=self.title,
                          author="Dead Batteries · original music made with Sound", licence="own work", url="")


def score():
    jaw, middle, hunger = map(take, ("jaw", "mid", "hunger"))
    one = Phase("Lockjaw", 172, 24, 140,
                [(1, "intro"), (5, "build"), (7, "drop"), (19, "break"), (22, "build"), (24, "drop")],
                jaw, 8.1173)
    one.overlay(0, middle[round(61.32 * SR):], 3, -5)
    one.gain([(0, 2), (23, 2), (24, 0), (71.94, 0), (72, -6.5), (84, -6.5), (87, -2), (92, 0)])
    for j in (72, 75, 76, 80, 81, 84):
        one.kicks[j] = "x"

    two = Phase("Lockjaw II · Redline", 184, 16, 176,
                [(1, "build"), (5, "drop"), (21, "break"), (25, "build"), (29, "drop")],
                middle, 5.2402)
    two.overlay(0, jaw[round(48.582 * SR):], 3, -1)
    two.kicks[0] = "x"
    two.gain([(0, 0), (79.9, 0), (80, -6), (96, -6), (108, -.5), (112, 0)])
    for b in (47.5, 135.5, 151.5):
        two.overlay(b, middle[round(2.63 * SR):], 3.75, -6, 250)

    three = Phase("Lockjaw III · Hunger", 198, 32, 168,
                  [(1, "intro"), (5, "build"), (9, "drop"), (25, "break"), (28, "build"), (29, "drop")],
                  hunger, 9.6968)
    guitar = signal.resample_poly(middle[round(.023 * SR):round(4 * SR)], 184, 198, axis=0)
    three.overlay(0, guitar, 12, -2, 150)
    three.overlay(0, middle[round(57.414 * SR):], 15, -3.5)
    three.kicks[0] = "x"
    three.gain([(0, -1), (12, -2), (16, -3), (30, -1), (32, 0), (95.92, 0), (96, -3), (108, -3), (112, 0)])
    for j in (124, 127, 135, 141, 142, 143):
        three.kicks[j] = "-"
    return [one, two, three], hunger[round(50.91 * SR):]


def main():
    phases, tail = score()
    book = json.loads(Path(build_music.JSON).read_text(encoding="utf-8"))
    book.update(phase.finish(i) for i, phase in enumerate(phases, 1))
    build_music.save(book)
    song = np.concatenate([p.x for p in phases] + [tail])
    song[-13230:] *= np.linspace(1, 0, 13230)[:, None]
    PREVIEW.mkdir(parents=True, exist_ok=True)
    wav = PREVIEW / "lockjaw_full.wav"
    sf.write(wav, song, SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(wav), "-codec:a", "libmp3lame",
                    "-q:a", "2", "-metadata", "title=Lockjaw (Dustin's Theme)", str(wav.with_suffix(".mp3"))], check=True)


if __name__ == "__main__":
    main()
