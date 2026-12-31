"""The mixing desk: a clock, channels, four rooms, ducking, groups, edits of the whole mix, mastering.

Channels are filled with sounds at exact times; what happens to them afterwards stands in one table per channel (see STRIP in mix.py):
lufs (loudness of the channel by itself), eq, box (list of functions), duck (0..1), back (s), ahead (s: how long before a kick it already closes),
send {room: dB}, group, wide, auto [(s, dB)], mono."""
import os
import sys

import numpy as np
from numba import njit
from scipy import signal
from scipy.ndimage import minimum_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boxes  # noqa: E402
import core  # noqa: E402
from core import SR, db, down, ease, eq, g, lufs, mono, pan, stereo, up  # noqa: E402


class Song:
    def __init__(self, tempo, bars, tail=4.0):
        """tempo: [(bar, bpm) or (bar, bpm, bpm at the next entry)], bars counted from 0, 4 beats each."""
        self.tempo, self.bars = tempo, bars
        s, secs = 0.0, [0.0]
        k = 96                                              # steps per beat of the map
        self.k = k
        bpm = []
        for i, e in enumerate(tempo):
            a = e[0]
            b = tempo[i + 1][0] if i + 1 < len(tempo) else bars + 16
            m = int(round((b - a) * 4 * k))
            v = np.full(m, float(e[1])) if len(e) == 2 else np.linspace(e[1], e[2], m, endpoint=False) + (e[2] - e[1]) / m / 2
            bpm.append(v)
        self.bpm = np.concatenate(bpm)
        self.map = np.concatenate([[0.0], np.cumsum(60.0 / self.bpm / k)])
        self.len = self.t(bars) + tail
        self.n = int(self.len * SR)
        self.ch, self.kicks, self.marks, self.tunes, self.audit, self.said = {}, [], [], [], [], []

    def t(self, bar, beat=0.0):
        """Seconds of a place in the score."""
        x = (bar * 4 + beat) * self.k
        return float(np.interp(x, np.arange(len(self.map)), self.map))

    def beat(self, bar):
        """Length of a beat at this bar, s."""
        return 60.0 / float(self.bpm[min(len(self.bpm) - 1, int(bar * 4 * self.k))])

    def put(self, name, t, x, d=0.0, p=0.0):
        if name not in self.ch:
            self.ch[name] = np.zeros((self.n, 2), dtype=np.float32)
        x = stereo(x) if not p else pan(x, p)
        i = int(round(t * SR))
        j = max(0, -i)
        m = min(len(x) - j, self.n - i - j)
        if m > 0:
            self.ch[name][i + j: i + j + m] += (x[j: j + m] * g(d)).astype(np.float32)

    def cut(self, name, a, b, fade=0.003, d=-120.0):
        """Takes sound away between two times (gaps, gates by hand)."""
        x = self.ch[name]
        i, j, f = int(a * SR), min(int(b * SR), self.n), int(fade * SR)
        w = np.full(max(0, j - i), g(d))
        if len(w) > 2 * f > 0:
            w[:f] = 1 - (1 - g(d)) * ease(f)
            w[-f:] = 1 - (1 - g(d)) * ease(f)[::-1]
        x[i:j] *= w[:, None].astype(np.float32)


ROOMS = {"arena": dict(rt=1.9, pre=0.026, lo=380.0, hi=9500.0, damp=0.4, seed=45, size=0.05, build=0.02), "hall": dict(rt=3.4, pre=0.034, lo=240.0, hi=8200.0, damp=0.5, seed=41, size=0.07, build=0.05), "plate": dict(rt=1.5, pre=0.012, lo=420.0, hi=10500.0, damp=0.3, seed=42, size=0.03, build=0.006),
         "dark": dict(rt=5.5, pre=0.05, lo=120.0, hi=2400.0, damp=0.6, seed=43, size=0.12, build=0.14, bass=1.3), "small": dict(rt=0.45, pre=0.004, lo=320.0, hi=9000.0, damp=0.3, seed=44, size=0.02, build=0.004)}


def _stat(x, song):
    """Loudness of every bar, for the report."""
    out = []
    for b in range(song.bars):
        i, j = int(song.t(b) * SR), min(int(song.t(b + 1) * SR), len(x))
        out.append(lufs(x[i:j]) if j - i > SR // 4 and np.abs(x[i:j]).max() > 1e-5 else -99.0)
    return out


def talk(song, names=("vox", "voice"), lo=0.12):
    """0..1: where somebody speaks. Everything else steps back a little there, so that words stay words."""
    e = np.zeros(song.n)
    for k in names:
        if k in song.ch:
            v = np.abs(song.ch[k]).max(axis=1).astype(np.float64)
            if v.max() > 0:
                e = np.maximum(e, v / v.max())
    w = np.hanning(int(0.09 * SR))
    e = signal.oaconvolve(e, w / w.sum(), "same")
    return np.clip((e - 0.02) / lo, 0, 1)


def strip(x, s, n):
    """One channel through its own boxes, at its own level."""
    x = x.astype(np.float64)
    for f in s.get("box", ()):
        x = f(x)
    if s.get("eq"):
        x = eq(x, *s["eq"])
    if "wide" in s:
        x = core.width(x, s["wide"])
    if s.get("mono"):
        x = stereo(mono(x))
    x = x * g(s["lufs"] - lufs(x))
    if s.get("auto"):
        x = x * boxes.auto(n, *s["auto"])[:, None]
    return x


ROOM_FOR_WORDS = {"music": 7.0, "fx": 5.0, "kit": 2.5, "drums": 1.5, "toy": 0.0, "voice": 0.0}                        # dB
ROOM_DB = dict(arena=0.0, hall=-2.5, plate=0.0, dark=-2.0, small=0.0, echo=0.0)


def together(channels, strips, n, hits, speech, echo_s, rooms=None, room_db=None, sums=None, note=None, most=5.0):
    """Ducking, rooms, groups. channels: (name, sound) one after the other. The channels marked `front` lead; whatever else belongs to the music makes room for them,
    only in the bands and at the moments where it is in the way."""
    out = {}
    sends = {k: np.zeros((n, 2), np.float32) for k in list(ROOMS) + ["echo"]}
    curves = {}
    behind = {}

    def dc(depth, back, power=1.0, ahead=0.004):
        k = (round(depth, 3), round(back, 3), power, ahead)
        if k not in curves:
            curves[k] = boxes.ducker(n, hits, depth, 0.018, back, ahead=ahead, power=power)
        return curves[k]

    for name, x in channels:
        s = strips[name]
        for r, d in s.get("send", {}).items():
            sends[r] += (x * g(d)).astype(np.float32)
        if s.get("duck"):
            x = x * dc(s["duck"], s.get("back", 0.16), s.get("power", 1.0), s.get("ahead", 0.004))[:, None]
        gr = s.get("group", "music")
        q = s.get("talk", ROOM_FOR_WORDS.get(gr, 0.0))
        if q:
            x = x * (1 - (1 - g(-q)) * speech)[:, None]
        if note:
            note(name, x)
        if s.get("only_rooms"):                             # an echo throw: nobody hears the thing itself, only what the rooms make of it
            continue
        if gr == "music":
            gr = "front" if s.get("front") else "behind"
        if gr == "behind" and sums is not None:
            behind[name] = x.astype(np.float32)
        elif sums is not None:
            sums[name] = x.astype(np.float32)
        if gr not in out:
            out[gr] = np.zeros((n, 2))
        out[gr] += x
    if "front" in out and "behind" in out and most:
        out["behind"], single = boxes.space(out["behind"], out["front"], most, bias=3.0, more=list(behind.values()))
        for k, x in zip(behind, single):
            sums[k] = x
    elif sums is not None:
        sums.update(behind)
    R = dict(ROOMS)
    R.update(rooms or {})
    rd = dict(ROOM_DB)
    rd.update(room_db or {})
    w = np.zeros((n, 2))
    if np.abs(sends["echo"]).max() > 0:
        e = core.echo(sends["echo"], echo_s or 0.75 * 60 / 174, 0.46, 420, 5200)
        sends["hall"] += (e * g(-9)).astype(np.float32)
        w += e * g(rd["echo"])
    for k in ROOMS:
        if np.abs(sends[k]).max() > 0:
            y = core.reverb(sends[k], None, **R[k]) * g(rd[k])
            if k in ("hall", "dark"):
                y = core.width(eq(y, ("bell", 320, -3, 0.8)), 0.8)
            w += y
    w = w * dc(0.86, 0.22, 1.0, 0.030)[:, None]
    out["rooms"] = w
    if note:
        note("(rooms)", w)
    return out


def mix(song, strips, echo_s=None, verbose=True, edits=(), rooms=None, room_db=None, sums=None):
    """Everything through the desk. Returns the sum before mastering, groups, and loudness per channel and bar."""
    n = song.n
    table = {}

    def channels():
        for name in strips:
            if name in song.ch and np.abs(song.ch[name]).max() > 1e-7:
                yield name, strip(song.ch[name], strips[name], n)

    def note(name, x):
        table[name] = _stat(x, song)

    out = together(channels(), strips, n, song.kicks, talk(song), echo_s, rooms, room_db, sums, note)
    total = after(song, sum(out.values()), edits)
    if verbose:
        report(song, table)
    return total, out, table


def after(song, x, edits=()):
    """What happens to the whole mix: how loud the quiet parts are, holes, stops."""
    if getattr(song, "trim", None):
        x = x * boxes.auto(len(x), *song.trim)[:, None]
    for e in edits:
        x = e(x)
    return x


def report(song, table, step=4):
    names = sorted(table, key=lambda k: -max(table[k]))
    print("%-14s" % "bars" + " ".join("%5d" % (b + 1) for b in range(0, song.bars, step)))
    for k in names:
        v = table[k]
        cells = []
        for b in range(0, song.bars, step):
            p = [10 ** (q / 10) for q in v[b: b + step] if q > -60]
            cells.append("%5.0f" % (10 * np.log10(np.sum(p) / step)) if p else "    .")
        print("%-14s" % k + " ".join(cells))
    act = [sum(1 for k in names if table[k][b] > -45) for b in range(song.bars)]
    print("%-14s" % "active layers" + " ".join("%5.1f" % np.mean(act[b: b + step]) for b in range(0, song.bars, step)))


# --- edits of the whole mix ------------------------------------------------------------------------------------------------------------

def hole(a, b, fade=0.004, d=-90.0):
    def f(x):
        x = x.copy()
        i, j, k = int(a * SR), int(b * SR), int(fade * SR)
        w = np.full(j - i, g(d))
        w[:k] = 1 - (1 - g(d)) * ease(k)
        w[-k:] = 1 - (1 - g(d)) * ease(k)[::-1]
        x[i:j] *= w[:, None]
        return x
    return f


def stop(a, sec, until, curve=1.5):
    def f(x):
        y = x.copy()
        i, j = int(a * SR), int(until * SR)
        y[i:j] = boxes.tapestop(x[max(0, i - 8): j], 8 / SR, sec, curve)[8 if i >= 8 else 0:][: j - i]
        return y
    return f


def repeat(a, step, times, shrink=1.0, pitch=0.0, decay=0.0):
    def f(x):
        y = x.copy()
        s = boxes.stutter(x, a, step, times, shrink, pitch, decay)
        i = int(a * SR)
        y[i: i + len(s)] = s[: len(y) - i]
        return y
    return f


def close(a, b, f0, f1, mode="lp", q=0.9):
    """A filter that closes over the whole mix between two times."""
    def f(x):
        y = x.copy()
        i, j = int(a * SR), int(b * SR)
        k = int(0.02 * SR)
        z = core.sweep(x[max(0, i - SR // 4): j], np.concatenate([np.full(i - max(0, i - SR // 4), f0), core.glide(j - i, (0, f0), (1, f1))]), q, mode)[i - max(0, i - SR // 4):]
        w = np.ones(j - i)
        w[:k] = ease(k)
        w[-k:] = ease(k)[::-1]
        y[i:j] = x[i:j] * (1 - w[:, None]) + z * w[:, None]
        return y
    return f


def swallow(a, b, howl=None, semis=9.0, f1=2600.0, d=-9.0, curve=2.0, loud=-9.0):
    """He swallows the music: between two times the whole mix gets faster, higher and thinner, and at the second one it is gone. howl: the machine that does it."""
    def f(x):
        y = x.copy()
        i, j = int(a * SR), int(b * SR)
        n = j - i
        u = np.linspace(0, 1, n)
        p = np.cumsum(2 ** (semis / 12 * u ** curve))
        k = max(0, i - SR)
        z = core.read(x[k: j + 16], p - p[-1] + (j - 1 - k))                      # ends exactly where the next bar begins
        z = core.sweep(z, 45.0 * (f1 / 45.0) ** (u ** 1.25), 1.5, "hp") * g(d * u ** 1.5)[:, None]
        if howl is not None:
            h = core.fit(stereo(howl), n)
            z = z + h / core.rms(h) * core.rms(x[i:j]) * g(loud) * (u ** 1.2)[:, None]
        w = np.minimum(1, np.arange(n) / (0.012 * SR))[:, None]
        e = np.clip((n - np.arange(n)) / (0.014 * SR), 0, 1)[:, None]
        y[i:j] = x[i:j] * (1 - w) + z * w * e
        return y
    return f


# --- mastering --------------------------------------------------------------------------------------------------------------------------

@njit(cache=True)
def _gain(need, rel, out):
    v = 1.0
    for i in range(len(need)):
        if need[i] < v:
            v = need[i]
        else:
            v += (need[i] - v) * rel
        out[i] = v


def limiter(x, ceiling=-1.3, look=0.0016, rel=0.055):
    """Look-ahead limiter that works on the peaks between the samples."""
    c = g(ceiling)
    pk = np.zeros(len(x))
    for ch in range(x.shape[1]):
        for a in range(0, len(x), 1 << 19):
            i0 = max(0, a - 64)
            s = x[i0: a + (1 << 19) + 64, ch]
            u = np.abs(signal.resample_poly(s, 4, 1))[: len(s) * 4].reshape(-1, 4).max(axis=1)
            m = min(1 << 19, len(x) - a)
            pk[a: a + m] = np.maximum(pk[a: a + m], u[a - i0: a - i0 + m])
    need = np.minimum(1.0, c / (pk + 1e-9))
    w = int(look * SR) | 1
    need = minimum_filter1d(need, 2 * w + 1)
    out = np.empty(len(x))
    _gain(need, 1 - np.exp(-1 / (rel * SR)), out)
    h = np.hanning(w + 2)[1:-1]
    out = np.convolve(np.pad(out, w // 2, mode="edge"), h / h.sum(), "valid")[: len(x)]
    out = np.minimum(out, 1.0)
    return x * out[:, None], out


def clipper(x, thr=-1.0, hard=5.0, k=4):
    """Shaves the peaks off at four times the rate: rounder than a hard cut, harder than a valve."""
    c = g(thr)
    out = np.empty_like(x)
    for ch in range(x.shape[1]):
        for a in range(0, len(x), 1 << 19):
            i0 = max(0, a - 256)
            s = up(x[i0: a + (1 << 19) + 256, ch], k) / c
            s = down(s / (1 + np.abs(s) ** hard) ** (1 / hard), k) * c
            m = min(1 << 19, len(x) - a)
            out[a: a + m, ch] = s[a - i0: a - i0 + m]
    return out


def tame(x, f=3300.0, q=0.75, thr=-15.5, ratio=3.0, att=4.0, rel=70.0, top=7.0):
    """Turns one region down only when it sticks out (threshold in dB below the level of the whole)."""
    s = core.sos("bp", f, 0, q)
    b = signal.sosfilt(s, x, axis=0)
    k = np.abs(b).max(axis=1)
    a = np.abs(eq(x, ("hp", 150, 1))).max(axis=1)
    e = 1 - np.exp(-1 / (0.030 * SR))
    lv = signal.lfilter([e], [1, -(1 - e)], a)
    from core import _comp
    out = np.empty(len(x))
    _comp(k / (lv + 1e-4), float(thr + 12), 1 - 1 / ratio, 3.0, 1 - np.exp(-1 / (att * SR / 1000)), 1 - np.exp(-1 / (rel * SR / 1000)), out)
    out = np.maximum(out, g(-top))
    return x - b * (1 - out)[:, None], out


def master(x, loud, where, ceiling=-1.5, bands=(), push=None, verbose=True, steps=5, density=0.15):
    """where: (from s, to s), the part that should have the loudness `loud`. push: fixed input gain in dB instead."""
    x = core.mono_below(np.asarray(x, dtype=np.float64), 115.0)
    x = eq(x, ("hp", 27, 2), *bands)
    a, b = int(where[0] * SR), int(where[1] * SR)
    x = x * g(-14.0 - lufs(x[a:b]))
    # glue: slow, little, and it does not listen to the bass
    key = np.abs(eq(x, ("hp", 130, 2))).max(axis=1)
    x = core.comp(x, 3.0, 1.8, 25, 180, 5.0, key=key)
    x, red = tame(x)
    dens = boxes.ott(x, 0.6, lift=0.0)                                         # parallel compression, only a part of it
    x = x + density * dens
    x = x * g(-14.0 - lufs(x[a:b]))
    d = 5.0 if push is None else push

    def run(d, y):
        y = clipper(y * g(d), -0.6, 3.2)
        y = clipper(y, -0.2, 7.0)
        return limiter(y, ceiling)
    if push is None:
        seg = x[max(0, a - SR): b]
        for i in range(steps):
            y, gr = run(d, seg)
            v = lufs(y[-(b - a):])
            if abs(v - loud) < 0.08:
                break
            d += (loud - v) * 1.25
    y, gr = run(d, x)
    if verbose:
        q = y[a:b]
        print("master: input %+.1f dB, drop %.1f LUFS, whole %.1f LUFS, true peak %.2f dB, crest of the drop %.1f dB, limiter at most %.1f dB, mean %.2f dB, 2-5 kHz turned down at most %.1f dB" % (
            d, lufs(q), lufs(y), core.true_peak(y), db(core.peak(q)) - db(np.sqrt(np.mean(q ** 2))), -db(gr.min()), -db(gr[a:b]).mean(), -db(red.min())))
    return y, d


def save(path, y, kbps=320):
    import subprocess
    import soundfile as sf
    w = os.path.splitext(path)[0] + ".wav" if not path.endswith(".wav") else path
    w = os.path.join(core.WORK, os.path.basename(w))
    sf.write(w, y, SR, subtype="PCM_24")
    if path.endswith(".mp3"):
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", w, "-c:a", "libmp3lame", "-b:a", "%dk" % kbps, "-map_metadata", "-1", path], check=True)
    return w
