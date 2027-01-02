"""Edit the original performances on a bar grid and measure the decoded masters."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy import signal
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_music
import dsp
from dsp import SR, g
from music_lab import lufs

ROOT = Path(dsp.ROOT)
TAKES = ROOT / ".cache/audio_work"
PREVIEW = ROOT / "shots/audio"
MUSIC = Path(build_music.OUT)


def take(folder, name, offset=0, speed=1):
    """Offset is the first downbeat in the original WAV. Speed is target BPM / played BPM."""
    x, rate = sf.read(TAKES / folder / (name + ".wav"), dtype="float32")
    skip = round(offset * rate)
    if skip < 0:
        x = np.pad(x, ((-skip, 0), (0, 0)))
    else:
        x = x[skip:]
    if speed != 1:
        return signal.resample(x, round(len(x) * SR / (rate * speed)), axis=0)
    return signal.resample_poly(x, SR, rate, axis=0)


def ramp(n):
    return (.5 - .5 * np.cos(np.linspace(0, np.pi, n)))[:, None]


def band(x, freq, kind="highpass", order=2):
    filt = signal.butter(order, freq, kind, fs=SR, output="sos")
    return signal.sosfiltfilt(filt, x, axis=0).astype(np.float32)


def instrument(x, low, warmth, bite, drive, edge=-3):
    """Split a stereo take into complementary bands before cutting it into the score.

    The takes are stereo mixes. Separate the sustained bottom from the body
    and pick noise without moving the transients. Gains are in dB, drive is linear.
    """
    sub = band(x, 117, "lowpass", 3)
    chest = band(x, 235, "lowpass", 3)
    strings = band(x, 930, "lowpass", 2)
    pick = band(x, 2050, "lowpass", 2)
    # Parallel amp on the strings and upper bass. Keep the low fundamentals
    # and cymbals out of it and return only the growl, centred for small boxes.
    source = (strings - sub).mean(axis=1)
    amp = np.tanh(source * drive + .22) - np.tanh(.22)
    harmonics = band(amp, [235, 1820], "bandpass", 3)
    return (g(low) * sub + g(warmth) * (chest - sub) + strings - chest
            + g(bite) * (pick - strings) + g(edge) * (x - pick)
            + .024 * harmonics[:, None]).astype(np.float32)


def level(x):
    # The loudness range meter needs at least three seconds of material.
    return lufs(x if len(x) >= 4 * SR else np.tile(x, (1 + 4 * SR // len(x), 1)))[0]


def preview(name, title, x):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    path = PREVIEW / (name + ".mp3")
    with tempfile.TemporaryDirectory(dir=PREVIEW) as scratch:
        wav = Path(scratch) / "mix.wav"
        sf.write(wav, x, SR, subtype="PCM_24")
        mp3 = wav.with_suffix(".mp3")
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(wav),
                        "-codec:a", "libmp3lame", "-q:a", "2", "-metadata", "title=" + title, str(mp3)], check=True)
        y, rate = sf.read(mp3, dtype="float32")
        assert rate == SR and y.shape == x.shape and np.isfinite(y).all()
        mp3.replace(path)
    print(path.name, round(len(x) / SR, 3), "s", flush=True)


def outro(x, start, bar):
    # Let the listener hear the actual turn of the loop, then fade on the reprise.
    tail = x[start:start + 2 * bar].copy()
    tail *= ramp(len(tail))[::-1]
    return np.concatenate([x, tail])


class Score:
    """The edit uses zero-based bars. Section numbers in the game start at one."""

    def __init__(self, name, title, bpm, intro, bars, sections, meter=4):
        self.name, self.title, self.bpm, self.meter = name, title, bpm, meter
        self.beat = 60 * SR / bpm
        self.bar = round(self.beat * meter)
        self.start = self.at(intro)
        self.x = np.zeros((self.at(bars), 2), np.float32)
        self.hits = np.full(bars * meter, "-")
        self.sections = sections
        assert sections[0][0] == 0 and intro in dict(sections)
        ends = [a for a, _ in sections[1:]] + [bars]
        self.spans = [(self.at(a), self.at(b), kind) for (a, kind), b in zip(sections, ends)]

    def at(self, bars):
        return round(bars * self.meter * self.beat)

    def put(self, dest, src, start, bars, db=0, hp=0, fade=.018, pan=0):
        """Keep the pick-up before each edit, crossing into it before the transient."""
        a, b = self.at(dest), self.at(dest + bars)
        i = self.at(start)
        n = min(round(fade * SR), a, i)
        y = src[i - n:i + b - a].copy()
        if len(y) < n + b - a:
            assert n + b - a - len(y) < 3
            y = np.pad(y, ((0, n + b - a - len(y)), (0, 0)), mode="edge")
        if hp:
            y = band(y, hp)
        if n:
            y[:n] *= ramp(n)
        elif a:
            y[:88] *= ramp(88)
        if b < len(self.x):
            m = min(len(y) // 3, round(fade * SR))
            y[-m:] *= ramp(m)[::-1]
        self.x[a - n:b] += y * g(db) * np.sqrt([1 - pan, 1 + pan])

    def mark(self, a, b, pattern="xxxx"):
        assert self.meter == len(pattern)
        self.hits[a * self.meter:b * self.meter] = list(pattern * (b - a))

    def gains(self, points):
        times, db = zip(*points)
        self.x *= g(np.interp(np.arange(len(self.x)), [self.at(t) for t in times], db))[:, None]

    def shape(self, bass, presence, width, body=0):
        x = band(self.x, 25, order=3)
        x = dsp.bell(dsp.bell(x, 65, bass, .75), 1900, presence, .67)
        x = dsp.bell(x, 375, body, .8)
        # Keep the low end centred. Short reflections of the playing widen the room.
        mid = x.mean(axis=1)
        side = band((x[:, 0] - x[:, 1]) * .5, 135) * width
        room = band(mid, 460)
        for ms, amp in [(13, .11), (23, -.09), (37, .055), (61, -.034)]:
            k = round(ms * .001 * SR)
            side[k:] += amp * room[:-k]
        x[:, 0], x[:, 1] = mid + side, mid - side
        # Carve a few milliseconds before accented beats, leaving the low sustain intact.
        high = band(x, 850)
        cut = np.interp(np.arange(-245, 100), [-245, -82, -16, 5, 65, 99], [0, .87, .97, .94, 0, 0])
        for beat in np.flatnonzero(self.hits == "x"):
            i = round(beat * self.beat)
            if i:
                x[i - 245:i + 100] -= high[i - 245:i + 100] * cut[:, None]
        self.x = x

    def parts(self, x, kind):
        return np.concatenate([x[a:b] for a, b, tag in self.spans if kind == tag])

    def master(self, targets, script, playback_lufs=None):
        assert len(targets) == len(self.spans)
        points = []
        for (a, b, _), target in zip(self.spans, targets):
            gain = target - level(self.x[a:b])
            points.extend([(a, gain), (b - round(.047 * SR), gain)])
        self.x *= g(np.interp(np.arange(len(self.x)), *zip(*points)))[:, None]
        self.x[:132] *= ramp(132)
        # Feed the exact lead-in to the first loop beat into the end of the last bar.
        n = round(.032 * SR)
        self.x[-n:] += (self.x[self.start - n:self.start] - self.x[-n:]) * ramp(n)
        path = MUSIC / (self.name + ".ogg")
        drive, ceiling = 0., -1.72
        for _ in range(7):
            x = dsp.limit(self.x * g(drive), ceiling, 1.3, 38)
            dsp.write_ogg(str(path), x, 8.)
            y, rate = sf.read(path, dtype="float32")
            assert rate == SR and y.shape == x.shape
            peak = dsp.true_peak_db(y)
            loud = level(self.parts(y, "drop"))
            print(self.name, "drops %.2f LUFS, peak %.2f dBTP" % (loud, peak), flush=True)
            if peak <= -1.01 and abs(loud + 9.5) <= .3:
                break
            if peak > -1.01:
                ceiling -= peak + 1.15
            drive += (-9.5 - loud) * 1.18
        else:
            raise RuntimeError("Check gain and transients for " + self.name)
        quiet = level(self.parts(y, "break"))
        assert loud - quiet >= 8.1
        db = round(playback_lufs - level(y), 2) if playback_lufs is not None else 0.
        assert peak + db <= -1.
        entry = dict(file=path.name, bpm=self.bpm, first_beat=0., beats_per_bar=self.meter,
                     loop_start=round(self.start / SR, 6), loop_end=round(len(y) / SR, 6), db=db,
                     sections=[[a + 1, tag] for a, tag in self.sections], kicks="".join(self.hits),
                     words=[], title=self.title, author="Dead Batteries · original music made with Sound",
                     licence="own work", url="tools/audio/" + Path(script).name)
        book = json.loads(Path(build_music.JSON).read_text(encoding="utf-8"))
        book[self.name] = entry
        build_music.save(book)
        f, p = signal.welch(y.mean(axis=1), SR, nperseg=16384)
        power = lambda lo, hi: 10 * np.log10(p[(f >= lo) & (f < hi)].sum() * f[1])
        print("breaks %.2f LUFS, 25-95 Hz %.2f dB, 1-4 kHz %.2f dB, trim %.2f dB" %
              (quiet, power(25, 95), power(1000, 4000), db), flush=True)
        preview(self.name, self.title, outro(y, self.start, self.bar))
        return y
