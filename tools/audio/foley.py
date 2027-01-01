"""Cut a Sound take or a piece of the project's credited Foley onto a fixed clock."""
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

import dsp
from dsp import SR


@lru_cache(maxsize=64)
def source(name, take):
    path = Path(__file__).with_name(name + ".wav")
    if not path.exists():
        stem = Path(dsp.ROOT, "game/assets/audio/sfx", f"{name}_{take}")
        path = stem.with_suffix(".wav")
        if not path.exists():
            path = stem.with_suffix(".ogg")
    x, sr = sf.read(path, always_2d=True)
    return signal.resample_poly(x.mean(axis=1), SR, sr)


class Foley:
    def __init__(self, seconds, seed):
        self.x = np.zeros(round(seconds * SR))
        self.t = np.arange(len(self.x)) / SR
        self.rng = np.random.default_rng(seed)
        self.u = self.rng.uniform

    def put(self, y, at, gain, attack=.001, release=.008):
        """Relative peak, with a soft cut at each end. Return the layer for further shaping."""
        j = round(at * SR)
        size = min(len(y), len(self.x) - j)
        if size <= 0:
            raise ValueError(f"Empty cut at {at}")
        t = self.t[:size]
        env = np.clip(np.minimum(t / attack, (t[-1] - t) / release), 0, 1)
        z = env * y[:size]
        z *= gain / max(1e-8, np.max(abs(z)))
        self.x[j:j+size] += z
        return z

    def cut(self, name, at, gain, speed=1., length=None, start=0., take=1,
            end_speed=None, band=None, attack=.001, release=.012, envelope=1.):
        """Tape ramp, in source seconds per second. Times other than start are on the final clock."""
        a = source(name, take)
        n = len(self.x) - round(at * SR)
        if length is not None:
            n = min(n, round(length * SR))
        speed_end = speed if end_speed is None else end_speed
        if max(speed, speed_end) > 1:
            # Leave headroom for the speed-up before reading into a 44.1 kHz buffer.
            a = dsp.lp(a, 19500 / max(speed, speed_end), 6)
        pos = start * SR + np.cumsum(np.linspace(speed, speed_end, n))
        y = np.interp(pos, np.arange(len(a)), a, right=0)
        if band:
            y = dsp.bp(y, *band)
        if callable(envelope):
            y = y * envelope(self.t[:n])
        return self.put(y, at, gain, attack, release)

    def reflection(self, *taps):
        dry = self.x.copy()
        for delay, gain in taps:
            n = round(SR * delay)
            self.x[n:] += gain * dry[:-n]

    def loop(self, overlap=.5):
        """Overlap the extra half second and put the encoder boundary on a quiet slope."""
        y = dsp.loop(np.tanh(self.x), overlap, corr=False)
        # Match energy on either side at several playback rates.
        at = np.arange(SR//4, len(y)-SR//4, 17)
        energy = np.cumsum(y.astype(float)**2)
        score = abs(y[at]-y[at-1]) / np.std(np.diff(y))
        for w in (1102, 2205, 3969):
            score += abs(np.log((energy[at+w]-energy[at]+1e-8) / (energy[at]-energy[at-w]+1e-8)))
        return np.roll(y, -at[np.argmin(score)])

    def finish(self, warning=False, drive=1.6, strike=1.65):
        x = self.x
        if warning:
            # Leave room for sustained air or metal under the strike. Check both
            # the peak time and the following 40 ms windows after levelling.
            edge = np.max(abs(x[:round(.008 * SR)]))
            gain = max(1., strike * np.max(abs(x)) / edge)
            x *= np.interp(self.t, [0, .008, .013], [gain, gain, 1.])
        y = np.tanh(x * drive / np.max(abs(x)))
        return dsp.fade(y, .25, 6)
