"""The score of Dustin, section by section. Every function writes one section into the song, from a given bar on. Places are (bar, beat) inside the section.

Channel names are explained by the table in mix.py. Nothing here decides how loud a channel is, only what plays when and how hard."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boxes  # noqa: E402
import choir  # noqa: E402
import core  # noqa: E402
import drums as D  # noqa: E402
import kicks  # noqa: E402
import leads  # noqa: E402
import pads  # noqa: E402
import samples  # noqa: E402
import theme as Th  # noqa: E402
import voice as V  # noqa: E402
from core import SR, comp, ease, ends, eq, fit, g, glide, hz, keep, lay, line, midi, noise, norm, rng, semi, spread, stereo, sweep, tape  # noqa: E402
from kicks import Gate, kick, reverse  # noqa: E402

KEEP_MOUTH = 0.4
CHOIR = dict(n=10, edge=0.0, ring=4.0, real=4)                       # many singers without pressure in the throat, recorded voices behind them
MEN = dict(n=8, edge=0.25, ring=5.0, real=4)


class Part:
    """A stretch of the song with its own zero."""

    def __init__(self, song, bar, bars, up=0, seed=None):
        self.s, self.bar, self.bars, self.up = song, bar, bars, up
        self.t0 = song.t(bar)
        self.b = song.beat(bar)                                   # length of a beat where the section begins
        self.sec = song.t(bar + bars) - self.t0
        self.r = rng(100 + int((bar if seed is None else seed) * 7))

    def t(self, bar, beat=0.0):
        """Seconds from the beginning of the section."""
        return self.s.t(self.bar + bar, beat) - self.t0

    def put(self, ch, bar, beat, x, d=0.0, p=0.0, ahead=0.0):
        self.s.put(ch, self.t0 + self.t(bar, beat) - ahead, x, d, p)

    def whole(self, ch, x, d=0.0, bar=0):
        """Something that was rendered for the section from `bar` on."""
        self.s.put(ch, self.t0 + self.t(bar), x, d)

    def mouths(self, ch, x, d=0.0, bar=0, beat=0.0):
        """The same for everything that sings: those begin KEEP_MOUTH s early, because consonants stand before the beat."""
        self.s.put(ch, self.t0 + self.t(bar, beat) - KEEP_MOUTH, x, d)

    def notes(self, ev, vel=100, bar=0, up=0, accent=None, hum=5):
        """[(midi, start beat, length beats, bar of the theme)] -> [(midi, velocity, s, s)] measured from `bar`."""
        out = []
        z = self.t(bar)
        for m, b, l, i in ev:
            v = vel(b, i) if callable(vel) else vel
            a = self.t(bar, b) - z
            out.append((m + up + self.up, float(np.clip(v + self.r.normal(0, hum), 8, 127)), a, self.t(bar, b + l) - z - a))
            self.s.audit.append((round(self.t0 + self.t(bar, b), 3), round(self.t(bar, b + l) - z - a, 3), m + up, i, self.bar + bar + b / 4))
        return out

    def tune(self, name, ev, bar=0, up=0):
        """Writes down which notes an ear should be able to follow here, for tune.py."""
        self.s.tunes.append((name, [(m + up + self.up, round(self.t0 + self.t(bar, b), 4), round(self.t(bar, b + l) - self.t(bar, b), 4)) for m, b, l, i in ev]))

    # --- kicks -------------------------------------------------------------------------------------------------------------------

    def kick(self, bar, beat, kind, m, beats=1.0, d=0.0, push=1.0, gate=None, ch="kick", **k):
        a = self.t(bar, beat)
        ln = self.t(bar, beat + beats) - a
        note = [(p, q + self.up) for p, q in m] if np.ndim(m) else m + self.up
        x = kick(kind, note, max(0.05, ln - 0.004), **(dict(k, gate=Gate(gate)) if gate else k))
        self.s.put(ch, self.t0 + a, x, d)
        self.s.kicks.append((self.t0 + a, push, ln))
        self.s.marks.append((self.t0 + a, kind, round(float(np.mean([q for _, q in note]) if np.ndim(note) else note), 1), ln))

    def suck(self, bar, beat, kind="hammer", m=33, beats=1.0, d=-4.0):
        """A kick backwards that ends exactly at this place."""
        ln = self.t(bar, beat) - self.t(bar, beat - beats)
        x = reverse(kind, m + self.up, ln)
        self.s.put("rev", self.t0 + self.t(bar, beat) - ln, spread(x, 0.4, 5), d)


def him(name, speed=1.0, semis=-5.0, **k):
    """Dustin says something. speed: against the speaker's own."""
    return V.boss(name, semis, round(speed / semi(semis), 4), **k)


# --- sounds that only exist once ------------------------------------------------------------------------------------------------------

def boom(sec=2.6, f0=120.0, f1=33.0, d=6.0, seed=3):
    """The floor drops."""
    def make():
        n = int(sec * SR)
        t = np.arange(n) / SR
        f = f1 + (f0 - f1) * np.exp(-t / 0.14)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (sec * 0.33))
        x = core.drive(x, d, 0.1, 2.4, post=(("lp", 900, 2),))
        w = eq(noise(n, seed), ("lp", 700, 2)) * np.exp(-t / 0.05) * 0.4
        return norm(ends(x + w * core.peak(x), 0.3, 200))
    return keep("boom", (2, sec, f0, f1, d, seed), make).astype(np.float64)


def impact(seed=0, sec=3.5, low=True):
    """Container, slam and boom in one, with its own dark hall. low=False: without the bottom, where a kick stands at the same place."""
    D.uses("t_ind18", "z_cargo", "t_smith_plate")

    def make():
        a = D.rec("t_ind18", 0.0, 2.6)
        b = D.rec("z_cargo", (16.10, 11.60, 35.24)[seed % 3], (17.4, 12.9, 36.6)[seed % 3])
        c = D.rec("t_smith_plate", 0.0, 1.5)
        x = lay((stereo(boom(min(sec, 2.8), 140 - 20 * seed, 33)), 0, 0 if low else -60), (a, 0, -5), (b, 0, -3), (c, 0, -8), (D.crash("short", seed), 0, -12))
        x = core.soft(x / core.rms(x) / 3, 5, 0.05, 2.4)
        if not low:
            x = eq(x, ("hp", 150, 4))
        y = core.wet(x, -7, 1.6, rt=3.8, pre=0.03, lo=60, hi=3200, damp=0.5, seed=51, size=0.1, build=0.08, bass=1.2)
        return norm(ends(fit(y, int(sec * SR)), 0.2, 700))
    return keep("impact", (4, seed, sec, low), make).astype(np.float64)


def fall(sec=2.6, f0=9000.0, f1=160.0, seed=9, tone=0.35):
    """Downlifter: noise and three saws that sink."""
    def make():
        n = int(sec * SR)
        t = np.arange(n) / SR
        c = glide(n, (0, f0), (1, f1))
        x = sweep(noise(n, seed, 0.3, 2), c, 1.6, "bp") * 2.0
        f = glide(n, (0, 880), (1, 55))
        x += tone * sweep(core.saws(f, SR, 5, 40, seed), c, 1.0, "lp")
        x = core.flanger(x, 0.35, 0.0006, 0.007, 0.5, 0.7)
        return norm(ends(x * (np.exp(-t / (sec * 0.45)) * (1 - np.linspace(0, 1, n) ** 3))[:, None], 1, 60))
    return keep("fall", (2, sec, f0, f1, seed, tone), make).astype(np.float64)


def rise(sec, f0=260.0, f1=9500.0, seed=8, curve=1.7, tone=0.5, oct_=2.0, trem=True):
    """Riser: noise that opens, a stack of saws that climbs, both shake faster and faster."""
    def make():
        n = int(sec * SR)
        u = np.linspace(0, 1, n)
        c = f0 * (f1 / f0) ** (u ** 1.25)
        x = sweep(noise(n, seed, 0.2, 2), c, 1.3 + 2.2 * u, "bp") * 1.6
        f = 110 * 2 ** (oct_ * u ** 1.4)
        s = core.saws(f, SR, 7, 25, seed) + 0.7 * core.saws(f * 1.4983, SR, 5, 25, seed + 1)
        x += tone * sweep(s, 300 * (8000 / 300) ** u, 0.9, "lp")
        if trem:
            r = 2 * np.pi * np.cumsum(2.9 * 2 ** (3.0 * u)) / SR
            x *= (1 - 0.55 * (0.5 - 0.5 * np.cos(r)) * np.clip(u * 1.6, 0, 1))[:, None]
        x = core.flanger(x, 0.11, 0.0005, 0.006, 0.55, 0.6)
        return norm(ends(x * (u ** curve)[:, None], 20, 3))
    return keep("rise", (3, sec, f0, f1, seed, curve, tone, oct_, trem), make).astype(np.float64)


def spin(sec, r0=0.35, r1=1.9, curve=1.5, down=False):
    """A real vacuum cleaner on a tape that runs faster and faster."""
    D.uses("retro_vac3")

    def make():
        x = D.rec("retro_vac3", 1.6, 10.4)
        n = int(sec * SR)
        u = np.linspace(0, 1, n)
        v = r0 * (r1 / r0) ** (u ** curve)
        p = np.cumsum(v)
        x = np.concatenate([x[:-4000], x[2000:-4000], x[2000:-4000], x[2000:-4000], x[2000:]])
        y = core.read(x, p % (len(x) - 8))
        y = eq(y, ("hp", 60, 2), ("bell", 420, 3, 0.8), ("bell", 1800, 4, 0.8))
        y = core.soft(y / core.rms(y) / 2.6, 8, 0.1, 2.3)
        return norm(ends(y * (0.15 + 0.85 * u ** 1.3)[:, None], 60, 4))
    return keep("spin", (2, sec, r0, r1, curve), make).astype(np.float64)


def runs_down(sec=5.5):
    """The same machine, switched off."""
    x = D.rec("retro_vac3", 9.4, 9.4 + sec)
    t = np.arange(len(x)) / SR
    return norm(eq(x, ("hp", 45, 2), ("bell", 200, 2, 0.8)) * np.minimum(1, t / 0.05)[:, None])


def toybox(notes, sec, seed=2, wow=1.0, stop=None):
    """A music box: kalimba tines, a glockenspiel, a cheap electronic keyboard, a small wooden case, a spring that is not what it was.
    notes: (midi, velocity, s, s). stop: (s, s) the spring runs out between these two times."""
    def make():
        a = samples.play("kalimba", [(m, v, t, 1.6) for m, v, t, l in notes], sec + 2, seed, 0.006, 9.0, curve=20)
        b = samples.play("glock", [(m + 12, v, t + 0.004, 1.2) for m, v, t, l in notes], sec + 2, seed + 1, 0.004, 7.0, curve=22)
        c = pads.play("toy", [(m + 12, v, t + 0.002, max(l, 0.3)) for m, v, t, l in notes], sec + 2)
        x = 0.9 * a / core.rms(a) + 0.42 * b / core.rms(b) + 0.30 * c / core.rms(c)
        n = int(sec * SR)
        t = np.arange(n) / SR
        r = rng(seed)
        v = core.wander(n, 9.0 * wow, seed, 0.8) * 2 ** (4.0 * wow * np.sin(2 * np.pi * 0.83 * t + 1) / 1200)
        if stop:
            u = np.clip((t - stop[0]) / (stop[1] - stop[0]), 0, 1)
            v = v * (1 - 0.93 * u ** 1.5)
        x = tape(x, v)
        x = eq(x, ("hp", 260, 2), ("bell", 820, 4, 1.6), ("bell", 2300, 3, 1.4), ("lp", 7800, 2))
        x = boxes.crush(x / core.peak(x), 22050, 9, 0.35)
        return core.width(x, 0.7)
    return keep("toybox", (4, [tuple(round(float(q), 4) for q in n) for n in notes], sec, seed, wow, stop), make).astype(np.float64)


def ticks(times, seed=4):
    """The clockwork that belongs to it."""
    x = D.rec("gear_seq45", 0.3, 3.2, hp=1200)
    r = rng(seed)
    e = np.abs(x).max(axis=1)
    out = np.zeros((int((max(times) + 0.3) * SR), 2))
    for t in times:
        i = int(r.uniform(0.2, 2.6) * SR)
        i += int(np.argmax(e[i: i + 6000]))
        s = ends(x[max(0, i - 40): i + 1500], 0.3, 15) * r.uniform(0.4, 1.0)
        j = int(t * SR)
        out[j: j + len(s)] += s[: len(out) - j]
    return out


def air(sec, seed=0):
    """An empty hall that is not quite empty."""
    D.uses("z_hold")

    def make():
        x = D.rec("z_hold", 56.5, 64.0)
        n = int(sec * SR)
        out = np.zeros((n, 2))
        i, k = 0, len(x) - SR
        while i < n:
            m = min(len(x), n - i)
            w = np.minimum(1, np.minimum(np.arange(len(x)) / SR, (len(x) - np.arange(len(x))) / SR))
            out[i: i + m] += (x * w[:, None])[:m]
            i += k
            x = x[::-1]
        t = np.arange(n) / SR
        hum = sum(a * np.sin(2 * np.pi * 50 * k * t + k) for k, a in ((1, 0.5), (2, 1.0), (3, 0.35), (4, 0.5), (6, 0.2)))
        return norm(out / core.rms(out) + 0.35 * hum[:, None])
    return keep("air", (2, sec, seed), make).astype(np.float64)


def sung(p, tables, bars, stretch, bar, tail=0.8, **k):
    """The choir sings its words. tables: {"S": Th.MEL, ...}. Rendered from `bar` on, starting KEEP_MOUTH s early."""
    z = p.t(bar)
    parts = {}
    for q, tab in tables.items():
        up = 0
        if isinstance(tab, tuple):
            tab, up = tab
        ln = []
        for j, i in enumerate(bars):
            w = Th.WORDS[i].split()
            r = Th.RH6 if len(tab[i]) == 6 else Th.RH
            nn = []
            for (b, l), m in zip(r, tab[i]):
                a = p.t(bar, (j * 4 + b) * stretch) - z
                e = p.t(bar, (j * 4 + b + l) * stretch) - z
                nn.append((m + p.up + up, KEEP_MOUTH + a, (e - a) * 0.995))
            ln += choir.words(w, nn)
        parts[q] = ln
    sec = KEEP_MOUTH + p.t(bar, len(bars) * 4 * stretch) - z + tail
    return choir.choir(parts, sec, **k)


def vowels(p, chords, bar, syl="a", tail=0.8, **k):
    """Chords on one vowel. chords: [(start beat, beats, {"S": midi, ...})] counted from `bar`."""
    z = p.t(bar)
    parts = {}
    end = 0
    for b, l, c in chords:
        a, e = p.t(bar, b) - z, p.t(bar, b + l) - z
        end = max(end, e)
        for q, m in c.items():
            parts.setdefault(q, []).append((syl, [(m + p.up, KEEP_MOUTH + a, (e - a) * 0.985)]))
    return choir.choir(parts, KEEP_MOUTH + end + tail, **k)


# --- the breakdown: 32 bars -----------------------------------------------------------------------------------------------------------

PAUSE = 4


def paused(song, bar, up=0):
    """Four bars: the plug is pulled, the machine runs down, and then there is nothing in the hall but one friendly sentence. (The lid opens here.)"""
    p = Part(song, bar, PAUSE, up)
    p.put("hit", 0, 0, impact(0, 4.5))
    p.put("hit", 0, 0, D.gong(3.0, 0.62), -9)
    x = D.rec("retro_vac3", 9.4, 15.0, 1.9)                              # the real thing, switched off, a little faster than it was
    t = np.arange(len(x)) / SR
    p.put("vac", 0, 0, norm(eq(x, ("hp", 45, 2), ("bell", 200, 2, 0.8)) * (np.minimum(1, t / 0.05) * np.clip((2.75 - t) / 0.5, 0, 1))[:, None]))
    p.whole("air", air(p.t(PAUSE) + 1.0))
    p.put("sys", 2, 0.6, V.product("sys_paused"), 5)
    p.s.said.append((p.t0 + p.t(2, 0.6), "Cleaning paused.", "product", "alone"))
    return p


def breakdown(song, bar, up=0, seed=None):
    """32 bars, after paused()."""
    p = Part(song, bar, 32, up, seed)
    b = p.b
    put, whole = p.put, p.whole

    # bars 1-16: a music box, then an organ, then one violin
    whole("air", air(p.t(16) + 2.0))
    put("toyfx", 0, 0.7, D.rec("musicbox_wind", 0.0, 1.55), 3)
    whole("toyfx", ticks([p.t(q // 8, (q % 8) * 0.5) for q in range(16, 122) if q % 8 not in (3, 6) and not 60 < q < 66]), -13)

    # the box begins in bar 3 of the section and runs through the theme once: bars 3-16 carry theme bars 1-7, the eighth never comes
    off = 8
    toy = []
    for m, a, l, i in Th.melody(range(7), 2):
        if (i, m) == (3, midi("G#5")):                                                               # a tooth is missing: of all notes, this one
            continue
        toy.append((m, a + off, l, i))
        if i == 2 and m == midi("E5"):                                                              # one that catches
            toy.append((m, a + off + 0.5, 0.5, i))
    z = p.notes(toy, lambda a, i: (98, 94, 92, 90, 86, 80, 76)[i])
    whole("toy", toybox(z, p.t(16) + 0.5, stop=(p.t(13, 2.0), p.t(15, 3.6))))
    p.tune("music box", [q for q in toy if q[3] < 6])
    # the organ behind the wall: pedal from theme bar 2, chords from theme bar 3
    ped, cho = [], []
    for k in range(7):
        r = Th.ROOT[k]
        if k >= 1:
            ped.append((r + 12 if r < 33 else r, off + k * 8, 7.9, k))
        if k >= 2:
            cho += [(m, off + k * 8 + (0.15 * j), 7.8, k) for j, m in enumerate(Th.chord(k, 55, 3))]
    whole("organq", samples.play("organ_quiet_pedal", p.notes(ped, 90), p.t(16) + 1.5, 5, release=0.9))
    whole("organq", samples.play("organ_quiet", p.notes(cho, 80), p.t(16) + 1.5, 6, release=0.9), 1.0)
    # one violin plays what the theme leaves out, cellos hold on to one line below
    c2 = [(m - 12, off + (i * 4 + a) * 2, l * 2 * 0.98, i) for i in range(3, 7) for a, l, m in Th.COUNTER[i]]
    whole("solo", samples.play("violin", p.notes(c2, lambda a, i: 60 + 6 * (i - 2)), p.t(16) + 1.0, 7, human=0.012, attack=0.05, release=0.35, skip=0.03))
    h2 = [(m - 12, off + 8 + a, l, i) for m, a, l, i in Th.longline(Th.HORN, range(1, 7), 2)]
    whole("lowstr", samples.play("cellos", p.notes(h2, lambda a, i: 46 + 7 * (i - 1)), p.t(16) + 1.0, 8, human=0.012, attack=0.09, release=0.5))
    # men who hum behind the machines
    men = {"Am": (60, 45), "F": (57, 41), "Dm": (57, 50), "E": (59, 40), "Bb": (58, 46), "E7": (62, 40)}
    p.mouths("hum", vowels(p, [(off + k * 8, 7.9, dict(zip("TB", men[Th.CHORDS[k]]))) for k in range(2, 7)], 0, "u", 1.0, n=5, seed=21, edge=-0.15, ring=1.0, air=0.55, dyn=[(0, -14), (p.t(8), -8), (p.t(16), 0)]), 0)
    whole("pad", pads.play("pad", p.notes([(m, off + k * 8, 8.2, k) for k in range(1, 7) for m in Th.chord(k, 52, 4)], 84), p.t(16) + 1.0, cut=[(0, 2), (p.t(4), 6), (p.t(16), 26)]))
    # behind the walls
    for bb, bt, n, pn, d in ((4, 2.0, "l_pulvis_af_nicole", -0.7, 0), (7, 2.0, "l_nihil_bm_lewis", 0.7, -1), (10, 2.0, "l_clama_af_nicole", 0.6, -1), (12, 3.0, "l_totus_bm_lewis", -0.6, 0)):
        put("whisper", bb, bt, V.whisper(n), d, pn)
    for bb, bt, s, d, pn in ((2, 3.5, 3, -3, 0.6), (5, 1.0, 1, -5, -0.7), (6, 3.0, 5, -2, 0.3), (9, 3.5, 6, -5, -0.5), (11, 2.0, 3, -3, 0.8), (14, 1.0, 1, -4, -0.6)):
        put("far", bb, bt, D.anvil(s, 0.55 + 0.05 * s, 1.6, 3.0), d, pn)
    put("far", 3, 0, D.rec("z_bowed", 1.4, 11.0, 0.94), -8)
    put("far", 10, 0, D.rec("z_depths", 4.0, 17.0, 1.0), -6)
    for k in range(2, 15, 2):                                                                    # a heart, or a pump
        put("heart", k, 0, kicks.distant(kick("techno", 33 + up, 0.5), 150, 2.2), -0.4 * abs(8 - k))
        put("heart", k, 0.75, kicks.distant(kick("techno", 33 + up, 0.4), 130, 2.0), -5 - 0.4 * abs(8 - k))
    for k, m in ((8, 64), (12, 65), (14, 70)):
        put("bells", k, 0, samples.play("bells", [(m + up, 100, 0.01, 4.0)], 6.0, 2, release=2.0), -2)
    put("swell", 16, 0, D.swell(p.t(16) - p.t(13), 1), 0, ahead=p.t(16) - p.t(13))
    put("swell", 16, 0, norm(samples.play("timpani_roll", [(45 + up, 120, 0.0, p.t(16) - p.t(14))], p.t(16) - p.t(14) + 0.2, 3) * np.linspace(0, 1, int((p.t(16) - p.t(14) + 0.2) * SR))[:, None] ** 2), -3, ahead=p.t(16) - p.t(14))
    p.suck(16, 0, "hammer", 33, 3.0, -8)

    # bars 17-32: all of it
    full = range(0, 7)
    x = sung(p, {"S": Th.MEL, "A": Th.ALTO, "T": Th.TENOR, "B": Th.BASSV}, full, 2, 16, 1.4, seed=1, dyn=[(0, -3), (p.t(8), -1), (p.t(14), 2.0)], balance={"S": 3.0, "B": 1.0}, **CHOIR)
    p.mouths("choir", x, 0, 16)
    p.tune("choir", Th.melody(full, 2), 16)
    p.tune("violins against it", [(m, (k * 4 + a) * 2, l * 2, i) for k, i in enumerate(full) for a, l, m in Th.COUNTER[i]], 16)
    s = p.s
    # men an octave below the tune, from the fifth bar of the theme on
    x = sung(p, {"T2": (Th.MEL, -12), "B2": (Th.MEL, -12)}, range(4, 7), 2, 24, 1.4, seed=9, **MEN)
    p.mouths("choir", x, -7, 24)
    s.cut("choir", p.t0 + p.t(30) - 0.03, p.t0 + p.t(32), 0.02)
    og, op = [], []
    for k in range(7):
        og += [(m, 64 + k * 8, 7.9, k) for m in Th.chord(k, 57, 4)] + [(Th.MEL[k][0] + 0, 64 + k * 8, 1.95, k)]
        r = Th.ROOT[k] + (12 if Th.ROOT[k] < 29 else 0)
        op += [(r, 64 + k * 8, 7.9, k), (r + 12, 64 + k * 8, 7.9, k)]
    z16 = lambda ev: [(m, a - 64, l, i) for m, a, l, i in ev]  # noqa: E731
    whole("organ", samples.play("organ", p.notes(z16(og), lambda a, i: 82, 16), p.t(16) + 1.0, 11, release=0.5), -3.0, 16)
    whole("organ", samples.play("organ", p.notes([(m + o, a, l, i) for m, a, l, i in Th.melody(full, 2) for o in (0, 12)], 118, 16), p.t(16) + 1.0, 111, release=0.3), 1.0, 16)
    whole("organ", samples.play("organ_pedal", p.notes(z16(op), 110, 16), p.t(16) + 1.0, 12, release=0.6), 1.5, 16)
    # strings: the counter-melody on top, the harmony in the middle, running notes below
    lift = lambda a, i: 74 + 6.5 * i  # noqa: E731
    cm = [(m, (k * 4 + a) * 2, l * 2 * 0.98, i) for k, i in enumerate(full) for a, l, m in Th.COUNTER[i]]
    whole("strings", samples.play("violins", p.notes(cm, lift, 16), p.t(16) + 1.0, 13, 0.010, 6, double=2, attack=0.03, release=0.3, skip=0.03), 1.5, 16)
    for ins, tab, sd in (("violas", Th.ALTO, 14), ("cellos", Th.TENOR, 15)):
        whole("strings", samples.play(ins, p.notes(Th.voice(tab, full, 2), lift, 16), p.t(16) + 1.0, sd, 0.012, 6, attack=0.05, release=0.35), -3.0, 16)
    whole("strings", samples.play("bass", p.notes([(max(28, Th.ROOT[k]) if Th.ROOT[k] < 36 else Th.ROOT[k], k * 8, 7.9, k) for k in full], lift, 16), p.t(16) + 1.0, 16, attack=0.05), 0, 16)
    whole("synstr", pads.play("strings", p.notes(cm + [(m, a, l, i) for m, a, l, i in Th.melody(full, 2)], lift, 16), p.t(16) + 1.0, cut=[(0, 22), (p.t(8), 34), (p.t(14), 48)]), 0, 16)
    run = [(m, k * 8 + j * 0.5, 0.42, i) for k, i in enumerate(full) for j, m in enumerate(Th.figure(i, 57, k % 3))]
    acc = lambda a, i: (112 if abs(a % 2) < 0.01 else 78 if abs(a % 1) < 0.01 else 64) + 2 * i  # noqa: E731
    whole("spic", samples.play("cellos_spic", p.notes(run, acc, 16), p.t(16) + 1.0, 17, 0.006, 6, double=2), 0, 16)
    whole("spic", samples.play("violas_spic", p.notes(run, acc, 16, 12), p.t(16) + 1.0, 18, 0.006, 6), -2, 16)
    run2 = [(m + 12, k * 8 + j * 0.25, 0.22, i) for k, i in enumerate(range(4, 7)) for h in (0, 1) for j0, m in enumerate(Th.figure(i, 69, 1 + h)) for j in (h * 16 + j0,)]
    whole("harpsi", samples.play("harpsi", p.notes([(m - 12, a, l, i) for m, a, l, i in run2], lambda a, i: 100 if abs(a % 1) < 0.01 else 70, 24), p.t(8) + 0.5, 19, 0.003, 4), 0, 24)
    # brass
    # four horns have the tune, trombones hold what the horns used to hold
    whole("brass", samples.play("horn", p.notes(Th.melody(full, 2), lambda a, i: 82 + 6 * i, 16), p.t(16) + 1.0, 20, 0.012, 6, double=2, attack=0.02), 1.5, 16)
    whole("brass", samples.play("trombone", p.notes(Th.longline(Th.HORN, full, 2), lambda a, i: 52 + 7 * i, 16), p.t(16) + 1.0, 120, 0.012, 6, attack=0.04), -7, 16)
    whole("brass", samples.play("trombone", p.notes(Th.voice(Th.BASSV, range(4, 7), 2), 112, 24), p.t(8) + 1.0, 21, 0.01, 6, attack=0.02), 0, 24)
    whole("brass", samples.play("trumpet", p.notes(Th.melody(range(4, 7), 2), 120, 24), p.t(8) + 1.0, 22, 0.01, 5, double=2, attack=0.02), 1.0, 24)
    whole("brass", samples.play("tuba", p.notes([(Th.ROOT[k] if Th.ROOT[k] >= 29 else Th.ROOT[k] + 12, (k - 4) * 8, 7.6, k) for k in range(4, 7)], 116, 24), p.t(8) + 1.0, 23, attack=0.02), -1, 24)
    # kettles play the rhythm of the theme
    tim = {0: 45, 1: 53, 2: 50, 3: 52, 4: 45, 5: 53, 6: 46}
    ev = []
    for k in full:
        ev += [(tim[k], k * 8, 1.5, k), (tim[k], k * 8 + 2, 0.8, k), (tim[k], k * 8 + 3, 0.8, k), (tim[k], k * 8 + 4, 3, k)]
        if k in (1, 3, 5):
            ev += [(tim[k], k * 8 + 6 + j * 0.5, 0.4, k) for j in range(4)]
    whole("timp", samples.play("timpani", p.notes(ev, lambda a, i: (120 if a % 8 < 0.1 else 92 + 4 * (a % 8)) if i else 122, 16, hum=3), p.t(16) + 1.5, 24, 0.004, 0), 0, 16)
    put("hit", 16, 0, impact(1, 4.0), -2)
    put("crash", 16, 0, D.crash("big", 1, 4.0))
    put("swell", 24, 0, D.swell(p.t(24) - p.t(22), 0), 0, ahead=p.t(24) - p.t(22))
    put("crash", 24, 0, D.crash("big", 2, 4.0))
    for k in range(7):
        put("hit", 16 + 2 * k, 0, stereo(boom(2.4, 110, float(hz(max(28, Th.ROOT[k]) + up - (12 if Th.ROOT[k] >= 36 else 0))))), -8 + 0.6 * k)
    # a lead that is still under water, and the arpeggio that will come back in the drop
    ld = p.notes(Th.melody(range(4, 7), 2), 112, 24)
    whole("leadf", leads.lead(ld, p.t(8), seed=4, open_=glide(400, (0, 420), (0.45, 1300), (0.75, 5200), (1, 9500)), sus=0.95, d=7.0), 0, 24)
    ar = [(m, k * 8 + j * 0.25, 0.2, i) for k, i in enumerate(range(2, 7)) for h in (0, 1) for j0, m in enumerate(Th.figure(i, 69, (0, 1)[h])) for j in (h * 16 + j0,)]
    whole("arp", pads.play("pluck", p.notes(ar, lambda a, i: 108 if abs(a % 1) < 0.01 else 74, 20), p.t(10) + 1.0, cut=[(0, -12), (p.t(4), 0), (p.t(10), 26)]), 0, 20)

    # the last eight bars wind it up
    build(p, 24, 6.5)
    # bar 31: everybody together, at full speed: mun - da - bo - TE
    last = Th.melody([7])
    for ins, u, d, sd in (("trumpet_stac", 0, -1, 1), ("trombone_stac", -12, 0, 2), ("horn_stac", -12, 0, 3), ("violins_spic", 0, 0, 4), ("violins_spic", 12, -2, 5), ("cellos_spic", -24, 0, 6), ("bass_spic", -36, 2, 7), ("violas_spic", -12, 0, 8)):
        whole("tutti", samples.play(ins, p.notes(last, 122, 30, u), 2.4, 40 + sd, 0.004, 5, double=2), d, 30)
    whole("tutti", samples.play("organ", p.notes([(q, a, l * 0.8, i) for m, a, l, i in last for q in (m, m - 12)] + [(q, 2, 0.6, 7) for q in (52, 59, 62)], 120, 30), 2.4, 45, release=0.12), 2, 30)
    tm = [(m, a, min(l, 0.7), i) for m, a, l, i in last]
    x = choir.choir({"S": choir.words(Th.WORDS[7], [(m + up, KEEP_MOUTH + a * b, l * b) for m, a, l, i in tm]), "A": choir.words(Th.WORDS[7], [(m + up, KEEP_MOUTH + a * b, min(l, 0.7) * b) for (m, a, l, i) in Th.voice(Th.ALTO, [7])]),
                     "T": choir.words(Th.WORDS[7], [(m + up - 12, KEEP_MOUTH + a * b, l * b) for m, a, l, i in tm]), "B": choir.words(Th.WORDS[7], [(m + up - 12, KEEP_MOUTH + a * b, l * b) for m, a, l, i in tm])}, 2.2, n=6, seed=31, edge=0.9, ring=9.0, spread=0.008)
    p.s.put("choir", p.t0 + p.t(30) - KEEP_MOUTH, x, 2.0)
    for a, l in Th.RH:
        put("timpx", 30, a, samples.play("timpani", [(52 + up, 127, 0.01, 1.0), (46 + up, 90, 0.012, 1.0)], 1.6, 3), 0)
        put("hit", 30, a, D.anvil(1, 0.8, 0.7), -10)
    put("hit", 30, 2, impact(2, 3.2), -3)
    # nothing. Then he asks nicely
    fx = him("say_feet", speed=1.06)
    ghost(p, 30, 2.75, fx, 0, 1.1)
    put("voice", 30, 2.75, fx)
    p.s.said.append((p.t0 + p.t(30, 2.75), "Please lift your feet.", "Dustin", "alone"))
    put("toy", 31, 1.0, toybox([(68 + up, 100, 0.01, 1.0)], 1.8, wow=2.0), 2.0)
    p.suck(32, 0, "hammer", 33, 1.0, -2)
    put("swell", 32, 0, D.swell(p.t(32) - p.t(31, 2.0), 1, 0.05), -3, ahead=p.t(32) - p.t(31, 2.0))
    return p


def build(p, bar, bars):
    """Eight bars of getting faster: snare, claps, riser, the motor."""
    put = p.put
    n = 0
    z = []
    for k in range(int(bars * 4 * 8)):
        q = k / 8.0                                                                     # beats
        u = q / (bars * 4)
        step = 1.0 if u < 0.30 else 0.5 if u < 0.62 else 0.25 if u < 0.90 else 0.125
        if abs(q / step - round(q / step)) < 1e-6:
            z.append((q, u, step))
    for q, u, step in z:
        acc = 0 if abs(q % 1) < 1e-6 else -3.0 if abs(q % 0.5) < 1e-6 else -6
        put("snare", bar, q, D.snare(n % 5, round(7.0 * u ** 1.6, 1)), -14 + 13 * u ** 0.8 + acc + p.r.normal(0, 0.5), 0.12 * (-1) ** n)
        if abs(q % 1) < 1e-6 and u > 0.15:
            put("clap", bar, q, D.clap(n % 4), -8 + 7 * u)
        n += 1
    sec = p.t(bar, bars * 4) - p.t(bar)
    put("riser", bar, 0, rise(round(sec, 3), oct_=2.6))
    put("riser", bar, 0, spin(round(sec, 3), 0.3, 1.75), -1)
    put("riser", bar, bars * 4, D.rec("t_piercing", 0.2, 4.30), -5, ahead=4.10)
    for k in range(int(bars * 4)):
        if k >= 8:
            put("tomb", bar, k, D.tom(33 + p.up + (0 if k < 16 else 12), 0.5, k % 3), -8 + 0.35 * k)
    for k, a in enumerate((3.0, 3.5)):
        put("crowd", bar + 3, a, choir.crowd("crowd", seed=3 + k), -6, ahead=0.35)
    put("crowd", bar + 5, 2.0, choir.crowd("crowd2", seed=6), -3, ahead=0.35)


# --- the second drop: 32 bars -------------------------------------------------------------------------------------------------------------

KM = [[33, 34, 32, 33], [36, 38, 35, 36], [29, 31, 28, 29], [28, 29, 26, 28, 29, 32], [33, 31, 29, 28], [29, 28, 38, 36], [38, 36, 34, 29], [28, 38, 35, 32]]


def groove(p, bars, closed="8.6.7.6.", ride=False, claps=(1, 3), open_=True, metal=None, seed=0, d=0.0):
    """Hats, claps and metal for a number of bars, every hit a little different. Four bars make a sentence: the second one breathes in other places than the first,
    the third leaves a step out, the fourth stumbles into the next line."""
    r = p.r
    bars = list(bars)
    full = sum(c not in ".-" for c in closed) > 4
    for b in bars:
        i = (b - bars[0]) % 4
        out = {1: ((2, 1), (2, 6)), 2: ((0, 3), (2, 2)), 3: ((0, 5),)}.get(i, ()) if full else {1: ((2, 4),), 3: ((0, 4),)}.get(i, ())
        for k, c in enumerate(closed):                       # one character per sixteenth over half a bar, then again
            for h in (0, 2):
                if c in ".-":
                    continue
                late, lv, pn = (0.012 if k % 2 else 0), (int(c) - 9) * 1.7 + r.normal(0, 0.7) + d, 0.25 * np.sin(k * 1.7 + b)
                if (h, k) in out:
                    continue
                if i == 3 and h == 2 and k >= 6:             # the stumble: twice as fast, louder and louder
                    for u in (0, 1):
                        p.put("hat", b, h + (k + 0.5 * u) * 0.25, D.hat("closed", (k + u) % 6), lv - 2 + (k - 6) * 1.5 + u, pn - 0.5 * u)
                    continue
                p.put("hat", b, h + k * 0.25 + late, D.hat("shut" if i == 1 and h == 2 and k == 5 else "closed" if k % 4 else "tick", (k + b + h) % 6), lv, pn)
        if open_:
            for q in range(4):
                lv = r.normal(0, 0.6) - (1.5 if q % 2 else 0) + d
                p.put("ohat", b, q + 0.5, D.hat("shut" if i == 3 and q == 3 else "open", (q + b) % 5), lv, 0.15 * (-1) ** q)
                if i == 3 and q == 3:
                    p.put("ohat", b, 3.75, D.hat("open", b % 5), lv - 1, 0.35)
        for q in claps:
            p.put("clap", b, q, D.clap((b + q) % 4), r.normal(0, 0.4) + d)
        if i == 3 and len(claps) > 1:
            p.put("clap", b, 2.75, D.clap((b + 1) % 4), -6 + d, 0.3)
        if ride:
            for k in range(8):
                p.put("ride", b, k * 0.5, D.ride(1 + k % 3, 0.45, 0.4 if k % 2 == 0 else 0.0), (0 if k % 2 == 0 else -4) + r.normal(0, 0.6) + d, 0.3)
        if metal:
            for k in range(16):
                j = (b * 16 + k)
                if j % metal == 0:
                    p.put("metal", b, k * 0.25, D.anvil((j // metal) % 7, 1.0 + 0.12 * ((j // metal) % 3), 0.35), r.normal(-2, 1.0) - (3 if k % 4 else 0) + d, 0.7 * np.sin(j))


def fill(p, bar, beats, note, kind="short", steps=(0.25,), rise_=7, ch="kick", d=-1.0):
    """Roll of short kicks over the last `beats` of a bar; steps: lengths that follow each other."""
    a = 4.0 - beats
    k = 0
    while a < 4.0 - 1e-6:
        st = steps[min(len(steps) - 1, int((a - (4 - beats)) / beats * len(steps)))]
        u = (a - (4 - beats)) / beats
        p.kick(bar, a, kind, note + int(round(rise_ * u)), st, d - (0.8 if k % 2 else 0), 0.9)
        p.put("snare", bar, a, D.snare(k % 5, 3 + 5 * u), -5 + 4 * u, 0.15 * (-1) ** k)
        a += st
        k += 1


def big_lead(p, ev, vel, bar, sec, seed=1, share=0.35, **k):
    """The tune at full size: my own stack of saws with a hollow voice in its middle, and Surge's behind it."""
    nt = p.notes(ev, vel, bar)
    h = dict(body=1.5, d=4.0, sus=0.6, accent=0.8)
    h.update(k)
    x = leads.lead(nt, sec, seed=seed, **h)
    y = core.drive(eq(pads.play("super", nt, sec), ("hp", 170, 2), ("bell", 2400, 3, 0.8)), 4.0, 0.05, 2.2)
    n = min(len(x), len(y))
    return x[:n] / core.rms(x) * (1 - share) + y[:n] / core.rms(y) * share


def raw_lead(p, ev, bar, sec, seed=6, d=8.0, open_=None):
    """The theme as the tail of the kick would sing it: narrow, low, badly treated."""
    x = leads.lead(p.notes(ev, 116, bar), sec, seed=seed, cents=9.0, octs=((-1, 0.8, 3), (0, 1.0, 5)), d=d, vib=0.0, body=1.8, bite=0.35, sus=0.95, rel=0.02, hiss=0.02, top=9000.0, open_=open_, accent=0.8)
    n = len(x)
    y = core.mouth(x, ((0, "a"), (1, "a")), 3.0, 0.55, 1.15)
    y = core.drive(y, 5.0, 0.15, 2.4, post=(("hp", 210, 2), ("bell", 1500, 3, 0.9), ("high", 4000, 3)))
    return y


def dread(p, bar, chords, seed=0, d=0.0, grow=True):
    """What stands behind the kicks where nobody plays a tune: strings that tremble a semitone apart, men on one vowel, bowed metal.
    chords: per bar (two high notes, a middle one, a low one)."""
    n = len(chords)
    sec = p.t(bar, 0.0)
    ln = p.t(bar + n) - sec
    hi = [(m, k * 4, 3.98, k) for k, c in enumerate(chords) for m in c[0]]
    lo = [(m, k * 4, 3.98, k) for k, c in enumerate(chords) for m in (c[1], c[2])]
    vel = (lambda a, i: 70 + 50 * i / max(1, n - 1)) if grow else 104
    p.whole("dread", samples.play("violins_trem", p.notes(hi, vel, bar), ln + 0.5, 80 + seed, 0.004, 8, double=2, attack=0.05, release=0.25), d, bar)
    p.whole("dread", samples.play("cellos_trem", p.notes(lo, vel, bar), ln + 0.5, 81 + seed, 0.004, 8, double=2, attack=0.05, release=0.25), d - 1, bar)
    x = vowels(p, [(k * 4, 3.95, {"T": c[1] + (12 if c[1] < 48 else 0), "B": c[2]}) for k, c in enumerate(chords)], bar, "o", 0.6, n=5, seed=82 + seed, edge=0.35, ring=4.0, air=0.5)
    p.s.put("dreadv", p.t0 + sec - KEEP_MOUTH, x, d)


def chant(p, ch, bar, beat, notes, step=0.25, kind="eyow", d=0.0, seed=1, ln=0.9):
    """The head of the theme at sixteenth speed on a screech."""
    for k, m in enumerate(notes):
        if m is not None:
            p.put(ch, bar, beat + k * step, leads.scream(kind, m + p.up, step * p.b * ln, ((0, -4 if k == 0 else 0), (0.25, 0), (1, 0 if k < len(notes) - 1 else -5)), seed + k), d - (1.0 if k in (1, 2) else 0))


def word(p, bar, beat, name, step, order, semis=None, d=0.0, pn=0.0, ch="vox", **k):
    """A chopped word: slices of `step` beats."""
    x = boxes.slices(him(name), step * p.b, order, semis, **k)
    p.put(ch, bar, beat, x, d, pn)


def ghost(p, bar, beat, line, d=0.0, sec=1.3, part=0.55, ahead=0.0, seed=91):
    """What he is about to say, backwards and out of every wall: the echo comes before the voice. Ends where the line begins to be heard."""
    e = V.onset(line)
    x = core.mono(line)[: int((e + part) * SR)]
    k = (round(sec, 3), round(part, 3), seed, len(line), round(float(np.abs(x).sum()), 2))

    def make():
        w = core.reverb(np.concatenate([x[::-1], np.zeros(int(sec * SR))]), rt=2.8, pre=0.0, lo=220.0, hi=7000.0, damp=0.35, seed=seed, build=0.015)
        w = fit(w, len(x) + int(sec * SR))[::-1]
        n = int((sec + e) * SR)                                                   # up to the first strong syllable
        w = w[: n + int(0.10 * SR)]
        t = np.arange(len(w)) / SR
        w = w * (np.minimum(1, t / (sec * 0.5)) * np.clip(1 - (t - n / SR) / 0.10, 0, 1))[:, None]
        w = core.comp(w, -12, 2.5, 20, 200)
        return norm(ends(w, 5, 5))
    p.put("ghost", bar, beat, keep("ghost", (1, k), make).astype(np.float64), d, ahead=ahead + sec)


def throw(p, bar, beat, x, last=0.28, d=0.0, ahead=0.0):
    """Only the echo and the hall hear this: the last bit of a word (s), at the place where it sounds in the dry line. Not more of it, otherwise the echo
    talks while the word is still being said, and nobody understands either of them."""
    n = max(0, len(x) - int(last * SR))
    p.put("throw", bar, beat, ends(np.asarray(x[n:], dtype=np.float64), 12, 25), d, ahead=ahead - n / SR)


def broken(p, bars, d=0.0, seed=0, pats=("..g...xg..x..g..", "..xg..g...x.g.xg")):
    """A broken beat that runs under the straight one: rimmed snares and small toms beside the beat, never on two and four, where the claps are."""
    r = rng(500 + seed)
    for i, bar in enumerate(bars):
        for k, c in enumerate(pats[i % len(pats)]):
            if c == ".":
                continue
            late = 0.018 if k % 2 else 0.0
            x = D.snare((i + k) % 5, 3 + (k % 3), 0.7)
            n = min(len(x), int((0.11 if c == "x" else 0.06) * SR))
            p.put("broken", bar, k * 0.25 + late, ends(x[:n], 0.1, 25), (0 if c == "x" else -7) + r.normal(0, 0.8) + d, 0.45 * np.sin(k * 1.3 + i))
            if c == "x" and k > 8:
                p.put("broken", bar, k * 0.25 + late, D.tom(45 + (k % 4) * 3 + p.up, 0.16, k % 3, 6.0), -6 + d, -0.4 * np.sin(k * 1.3 + i))


def order(p, bar, d=0.0, pitch=0.0, last=True, ch="vox", **k):
    """TAKE out the TRASH, spoken in the rhythm of the theme, one word per note."""
    for (a, l), w, q in zip(Th.RH, ("take", "out", "the", "trash"), (0, -2.5, -4, 0.5)):
        if w == "trash" and not last:
            break
        x = him("say_w_" + w, 1.0 if w in ("take", "trash") else 1.15, -5.0 + pitch, **k)
        e = V.onset(x)
        if w != "trash":
            x = ends(x[: int((e + l * p.b * 0.97) * SR)], 1, 14)
        p.put(ch, bar, a, x, d + q, ahead=e)
    p.s.said.append((p.t0 + p.t(bar), "Take out the trash.", "Dustin", "alone" if ch == "voice" else "in the noise"))


def drop2(song, bar, up=0, ending=True, seed=None):
    p = Part(song, bar, 32, up, seed)
    b = p.b
    put, whole, K = p.put, p.whole, p.kick
    S = leads.scream

    # ---- bars 1-4: he sings with his feet. The first half of the theme in the kicks, somebody answers on every fourth beat
    put("hit", 0, 0, impact(0, 3.0, False), -1)
    put("crash", 0, 0, D.crash("big", 1, 3.5))
    put("fx", 0, 0, fall(3.2), -2)
    kinds = [("hammer", "short", "short", "hammer")] * 3 + [("hammer", "short", "short", "hammer2")]
    for i in range(4):
        r = Th.RH6 if len(KM[i]) == 6 else Th.RH
        for j, ((a, l), m) in enumerate(zip(r, KM[i])):
            K(i, a, kinds[i][j] if j < 4 else "hammer", m, min(l, 1.0), 0 if j in (0, 3) else -0.7)
    ev = [(m - 12, a, (0.90 if l > 1 else l * 0.86), i) for m, a, l, i in Th.melody(range(4))]
    whole("raw", raw_lead(p, ev, 0, p.t(4) + 0.1), 0, 0)
    q = b * 0.97
    p.tune("kicks and raw lead 1-4", ev, 0)
    dread(p, 0, [((81, 82), 57, 45), ((81, 82), 53, 41), ((81, 82), 57, 38), ((80, 81), 56, 40), ((84, 83), 57, 45), ((84, 83), 53, 41), ((82, 81), 58, 46), ((80, 77), 56, 40)], 0)
    chant(p, "scr", 0, 3, [81, 82, 80, 81], 0.25, "eyow", 0, 1)
    word(p, 0, 3.5, "say_w_take", 0.125, [0.0, 0.0, 0.0, 0.0], [0, 0, 0, 0], -6)
    put("scr", 1, 3, S("yoi", 60 + up, q, ((0, 0), (0.5, 0), (1, 7)), 2), 0)
    put("vox", 1, 2.5, him("say_w_take"), -2)
    put("scr", 2, 3, S("eyow", 74 + up, q * 0.5, ((0, -3), (0.2, 0), (1, 0)), 3))
    put("scr", 2, 3.5, S("metal", 69 + up, q * 0.5, ((0, 0), (1, -9)), 3))
    groove(p, range(0, 4), "7...5..6", claps=(1,), open_=False, metal=3)
    # ---- bars 5-8: second half of the theme, the tails begin to talk
    put("crash", 4, 0, D.crash("big", 2, 2.5), -3)
    p.suck(4, 0, "hammer", 33, 0.5, -5)
    kinds = [("growl", "short", "short", "growl2"), ("hammer", "short", "short", "hammer"), ("growl", "short", "short", "saw")]
    for i in range(4, 7):
        for j, ((a, l), m) in enumerate(zip(Th.RH, KM[i])):
            K(i, a, kinds[i - 4][j], m, min(l, 1.0), 0 if j in (0, 3) else -0.7)
    ev = [(m - 12, a, (0.90 if l > 1 else l * 0.86), i) for m, a, l, i in Th.melody(range(4, 8)) if i < 7]
    whole("raw", raw_lead(p, ev, 4, p.t(4) + 0.1, 7), 0, 4)
    p.tune("kicks and raw lead 5-7", ev, 4)
    ch = []                                                                       # first only the men, then all of them, on one vowel
    for i in range(7):
        for h, q_ in ((0, 0), (2, 3)):
            n4 = [t[i][q_] for t in (Th.MEL, Th.ALTO, Th.TENOR, Th.BASSV)]
            ch.append((i * 4 + h, 1.93, dict(zip("SATB", n4)) if i > 3 else dict(zip("TB", n4[2:]))))
    p.s.put("choir2", p.t0 - KEEP_MOUTH, vowels(p, ch, 0, "a", 0.5, seed=161, **CHOIR), 0)
    put("scr", 4, 3, S("yoi", 64 + up, q, ((0, 0), (0.3, 5), (1, -7)), 5, trem=(9, 26, 0.8)))
    chant(p, "scr", 5, 3, [89, 88, 86, 84], 0.25, "siren", 0, 5)
    put("scr", 6, 3, S("metal", 70 + up, q, ((0, 0), (0.6, 0), (1, 12)), 6, gate="x-xx"))
    # the eighth bar of the theme does not come here either: the floor stops, and he says it, in its rhythm
    K(7, 0, "hammer2", 28, 1.0)
    put("hit", 7, 0, impact(0, 2.4, False), 0)
    order(p, 7, 0, ch="voice")
    x = him("say_w_trash")
    throw(p, 7, 2.0, x, ahead=V.onset(x))
    for (a, l), dd in zip(Th.RH, (-60, -3, -5, 0)):
        put("tom", 7, a, D.tom(28 + up, 0.7, 1), dd)
        put("metal", 7, a, D.anvil(3, 0.62, 0.9), dd - 1)
    K(7, 3, "short", 28, 0.5, -1)
    K(7, 3.5, "short", 29, 0.25, -1)
    K(7, 3.75, "short", 32, 0.25, -1)
    groove(p, range(4, 7), "8.5.6.75", claps=(1, 3), open_=True, metal=3, d=0)
    put("riser", 6, 0, rise(round(p.t(8) - p.t(6), 3), 400, 9000, 12, 2.0, 0.4, 1.5), -7)
    # ---- bars 9-12: on all four, the theme leans against the beat (3 3 2) on the raw lead, the choir throws single syllables between
    put("hit", 8, 0, impact(1, 1.6, False), -7)
    put("crash", 8, 0, D.crash("big", 1, 3.0), -1)
    put("fx", 8, 0, fall(2.4, 7000, 200, 11), -4)
    gates = [("x=", "x=", "x=", "x="), ("x=", "x=", "x=", "x-xx"), ("x=", "x=", "x=", "x="), ("x=", "x=", "xxx", "xxx")]
    for i in range(4):
        r0 = (33, 29, 38, 28)[i]
        for a in range(4):
            gt = gates[i][a]
            if i == 3 and a >= 2:
                for t3 in range(3):
                    K(11, a + t3 / 3.0, "french", r0 + (0, 0, 1, 1, 4, 4)[(a - 2) * 3 + t3], 1 / 3.0, -0.6)
                continue
            K(8 + i, a, ("hammer", "short", "hammer", "growl" if i != 1 else "hammer2")[a], r0, 1.0 if not (i == 1 and a == 3) else 0.5, 0, 1.0, None if gt == "x=" else gt, hollow=(-10.0, 0.075, 0.135))
        if i == 1:
            K(9, 3.5, "short", r0 + 12, 0.5, -1)
    tre = [0, 0.75, 1.5, 2.0, 2.75, 3.5]
    riff = []
    for i in range(4):
        m = Th.MEL[i] if len(Th.MEL[i]) == 6 else [Th.MEL[i][0], Th.MEL[i][1], Th.MEL[i][2], Th.MEL[i][3], Th.MEL[i][0], Th.MEL[i][3]]
        riff += [(q_ - 12, i * 4 + a, ((tre[j + 1] if j < 5 else 4.0) - a) * 0.95, i) for j, (a, q_) in enumerate(zip(tre, m))]
    whole("raw", raw_lead(p, riff, 8, p.t(4) + 0.1, 8), 1.0, 8)
    p.tune("raw lead in threes", riff, 8)
    order(p, 11, 1, -3.0, last=False)
    put("crowd", 11, 2.0, choir.crowd("crowdhey", seed=21), 0, ahead=0.35)
    for i in range(4):
        c = [(w[i][0]) for w in (Th.MEL, Th.ALTO, Th.TENOR, Th.BASSV)]
        x = vowels(p, [(0, 0.55, dict(zip("SATB", c)))], 8 + i, Th.WORDS[i].split()[0], 0.5, n=5, seed=50 + i, edge=0.9, ring=8.0, spread=0.006)
        p.s.put("choirx", p.t0 + p.t(8 + i) - KEEP_MOUTH, x, 0)
        if i in (1, 3):
            p.s.put("choirx", p.t0 + p.t(8 + i, 1.5) - KEEP_MOUTH, x, -3)
    run = [(m, k * 4 + j * 0.25, 0.2, i) for k, i in enumerate(range(4)) for j, m in enumerate(Th.figure(i, 57, 1))]
    whole("harpsi", samples.play("harpsi", p.notes([q_ for q_ in run if q_[1] < 8], lambda a, i: 112 if abs(a % 0.75) < 0.01 else 78, 8, 12), p.t(4) + 0.5, 25, 0.003, 4), 0, 8)
    whole("spic", samples.play("cellos_spic", p.notes(run, lambda a, i: 112 if abs(a % 0.75) < 0.01 else 78, 8), p.t(4) + 0.5, 26, 0.003, 4, double=2), 0, 8)
    groove(p, range(8, 12), "8.578.67", claps=(1, 3), open_=True, metal=3, d=0)
    x = him("say_w_trash")
    put("vox", 11, 2.0, x, 1, ahead=V.onset(x))
    # ---- bars 13-16: one thing only. A kick that does not end: it falls, and while it falls it speaks. Then he says it himself. Then the same kick climbs back
    ln = p.t(15) - p.t(12) - 0.02
    x = kicks.speaking("say_obstacle", [(0, 33 + up), (0.18, 33 + up), (0.55, 28 + up), (1, 28 + up)], ln, V.dry, at=0.18, until=2.27,
                       level=((0, 1), (0.22, 0.95), (0.45, 0.6), (0.56, 0.1), (0.60, 0.0), (1, 0.0)), sub_level=((0, 0.6), (0.04, 1), (0.6, 1.0), (0.88, 0.7), (1, 0.0)))
    s_ = p.s
    s_.put("kick", p.t0 + p.t(12), x, 0.5)
    s_.kicks.append((p.t0 + p.t(12), 1.0, ln))
    s_.marks.append((p.t0 + p.t(12), "speaking", 28 + up, ln))
    put("hit", 12, 0, impact(2, 4.0, False), -7)
    s_.said.append((p.t0 + p.t(12) + 0.18, "You are the obstacle.", "kick", "alone"))
    x = him("say_obstacle", speed=1.15)
    a = p.t(14, 2.0) - 0.90                                                       # OB-stacle on three
    s_.put("voice", p.t0 + a, x, 0.5)
    throw(p, 14, 2.0, x, ahead=0.90)
    s_.said.append((p.t0 + a, "You are the obstacle.", "Dustin", "alone"))
    climb = (0, 1, 2, 2.5, 3, 3.25, 3.5, 3.75)
    for k, a in enumerate(climb):
        l = (climb[k + 1] if k < 7 else 4.0) - a
        K(15, a, "monster" if k < 2 else "short", 28 + (0, 1, 4, 5, 7, 8, 10, 11)[k], l, -1.5 + 0.2 * k, 1.0, **(dict(gap=0.02, level=((0, 1), (1, 0.8))) if k < 2 else {}))
    # ---- bars 17-32: the theme with everything
    climax(p, 16, ending)
    return p


def climax(p, z, ending=True):
    b, up, put, whole, K = p.b, p.up, p.put, p.whole, p.kick
    S = leads.scream
    put("hit", z, 0, impact(1, 3.0, False), 0)
    put("crash", z, 0, D.crash("big", 1, 4.0), 1)
    put("fx", z, 0, fall(3.0, 9000, 150, 15), -2)
    roots = [33, 29, 38, 28, 33, 29, 34, 28]
    for rep in (0, 1):
        for i in range(8):
            bar = z + rep * 8 + i
            r0 = roots[i]
            for a in range(4):
                if i in (3, 7) and a == 3:
                    continue
                kd = "hammer" if a % 2 == 0 else "hammer2"
                if rep and i in (3, 7) and a == 2:
                    kd = "growl"
                if rep and i in (4, 5) and a % 2:                          # then a harder nut on two and four
                    kd = "french2"
                if rep and i == 6:                                         # and in the last bar but one the feet say it too. TAKE out the TRASH
                    if a == 1:
                        K(bar, 1, "short", r0, 0.5, -0.8)
                        K(bar, 1.5, "short", r0, 0.5, -0.8)
                    else:
                        K(bar, a, kd if a == 2 else "hammer", r0, 1.0, 0, hollow=(-10.0, 0.075, 0.135))
                    continue
                if rep and i < 3:                                          # before that: a push into the third beat, then one into the next bar
                    e = a == (1 if i % 2 == 0 else 3)
                    K(bar, a, kd, r0, 0.75 if e else 1.0, 0, hollow=(-10.0, 0.075, 0.135))
                    if e:
                        K(bar, a + 0.75, "short", r0 + (12 if a == 3 and r0 < 30 else 0), 0.25, -1.5)
                    continue
                half = i % 2 == 1 and a == 3
                K(bar, a, kd, r0, 0.5 if half else 1.0, 0, hollow=(-10.0, 0.075, 0.135))
                if half:
                    K(bar, a + 0.5, "short", r0 + (12 if a == 3 and r0 < 30 else 0), 0.5, -1)
            if i == 3:
                fill(p, bar, 1.0, r0, steps=(0.25,) if not rep else (1 / 3.0 / 1.0 * 0.5,), rise_=5)
    fill(p, z + 7, 1.0, 28, steps=(0.25, 0.125), rise_=8)
    # ---- the lead
    m1 = Th.melody(range(8), legato=0.90)
    p.tune("big lead, first time", m1, z)
    p.tune("big lead, second time", m1, z + 8)
    v = lambda a, i: 122 if abs(a % 4) < 0.01 or abs(a % 4 - 2) < 0.01 else 104  # noqa: E731
    whole("lead", big_lead(p, m1, v, z, p.t(8) + 0.4, 1), 0, z)
    # second time: thicker, an octave on top, a second voice in thirds and sixths below
    whole("lead", big_lead(p, m1, v, z + 8, p.t(8) + 0.4, 2, 0.4, octs=((-1, 0.5, 3), (0, 1.0, 9), (1, 0.9, 7), (2, 0.25, 5)), body=1.8), 0, z + 8)
    al = Th.voice(Th.ALTO, range(8), legato=0.88)
    whole("lead2", leads.lead(p.notes(al, 104, z + 8), p.t(8) + 0.4, seed=3, octs=((0, 1.0, 7), (1, 0.4, 5)), body=0.2, d=7.0), 0, z + 8)
    # the counter-melody answers in every hole
    cm = [(m, k * 4 + a, l * 0.9, i) for k, i in enumerate(range(8)) for a, l, m in Th.COUNTER[i]]
    whole("counter", leads.lead(p.notes(cm, 108, z + 8), p.t(8) + 0.4, seed=5, octs=((0, 1.0, 5), (1, 0.3, 3)), cents=11.0, body=0.6, d=6.0, bite=0.8, sus=0.55), 0, z + 8)
    whole("strings", samples.play("violins", p.notes(cm, 118, z), p.t(8) + 0.6, 33, 0.006, 6, double=2, attack=0.01, release=0.18, skip=0.06), 2, z)
    whole("strings", samples.play("violins", p.notes(cm, 122, z + 8), p.t(8) + 0.6, 34, 0.006, 6, double=2, attack=0.01, release=0.18, skip=0.06), 2, z + 8)
    x = pads.play("strings", p.notes([(m, k * 4, 3.96, i) for k, i in enumerate(list(range(8)) * 2) for m in Th.chord(i, 57, 4)], 100, z), p.t(16) + 0.5, cut=[(0, 34), (p.t(16), 50)])
    whole("synstr", boxes.chop(x, b / 4, "9069069069069696", 0.72, 0.004), 0, z)                                       # threes against fours
    # sixteenths, turning on the spot
    ar = [(m, k * 4 + j * 0.25, 0.2, i) for k, i in enumerate(list(range(8)) * 2) for j, m in enumerate(Th.figure(i, 69, (0, 1, 2, 1)[k % 4]))]
    whole("arp", pads.play("pluck", p.notes(ar, lambda a, i: 114 if abs(a % 1) < 0.01 else 86 if abs(a % 0.5) < 0.01 else 70, z), p.t(16) + 0.5, cut=[(0, 4), (p.t(8), 14), (p.t(16), 26)]), 0, z)
    # the choir: first chords, then the words
    ch = []
    for i in range(8):
        n4 = [t[i][0] for t in (Th.MEL, Th.ALTO, Th.TENOR, Th.BASSV)]
        n5 = [t[i][3] for t in (Th.MEL, Th.ALTO, Th.TENOR, Th.BASSV)]
        ch += [(i * 4, 1.9, dict(zip("SATB", n4))), (i * 4 + 2, 1.95, dict(zip("SATB", n5)))]
    x = vowels(p, ch, z, "a", 0.8, seed=61, **CHOIR)
    p.s.put("choir2", p.t0 + p.t(z) - KEEP_MOUTH, x, 0)
    parts = {q: [] for q in "SATB"}
    for i in range(8):
        w = Th.WORDS[i].split()
        for q, tab, u in (("S", Th.MEL, 0), ("A", Th.ALTO, 0), ("T", Th.TENOR, 0), ("B", Th.BASSV, 0)):
            for a, l, m, sy in ((0, 1.95, tab[i][0], w[0]), (2, 1.95, tab[i][3], w[-1])):
                t_ = p.t(z + 8 + i, a) - p.t(z + 8)
                parts[q].append((sy, [(m + up + u, KEEP_MOUTH + t_, l * b)]))
    x = choir.choir(parts, KEEP_MOUTH + p.t(8) + 0.8, seed=62, spread=0.010, balance={"S": 2}, **CHOIR)
    p.s.put("choir2", p.t0 + p.t(z + 8) - KEEP_MOUTH, x, 0.5)
    og = [(m, k * 4, 3.9, i) for k, i in enumerate(range(8)) for m in Th.chord(i, 57, 4)] + [(m, a, l, i) for m, a, l, i in m1]
    whole("organ", samples.play("organ", p.notes(og, 110, z + 8), p.t(8) + 0.6, 36, release=0.2), 0, z + 8)
    whole("brass", samples.play("trombone_stac", p.notes(Th.voice(Th.BASSV, range(8)), 118, z + 8), p.t(8) + 0.6, 37, 0.004, 5, double=2), 0, z + 8)
    # ---- percussion
    groove(p, range(z, z + 4), "8.5.7.5.", claps=(1, 3))
    groove(p, range(z + 4, z + 8), "8.578.57", claps=(1, 3), metal=6)
    groove(p, range(z + 8, z + 12), "96879687", claps=(1, 3), ride=True, metal=6)
    groove(p, range(z + 12, z + 16 - 1), "9..7..8.", claps=(1, 3), ride=True, metal=6)
    broken(p, range(z + 12, z + 16 - 1), 0, 2)
    groove(p, [z + 15], "96879687", claps=(1,), ride=False, open_=False)
    for bar, d in ((z + 4, -3), (z + 8, 0), (z + 12, -2)):
        put("crash", bar, 0, D.crash("big", bar % 2, 3.0), d)
    put("hit", z + 8, 0, impact(0, 2.6, False), -2)
    put("fx", z + 8, 0, fall(2.4, 9000, 200, 16), -4)
    p.suck(z + 4, 0, "hammer", 33, 0.5, -4)
    p.suck(z + 8, 0, "hammer", 33, 1.0, -3)
    p.suck(z + 12, 0, "hammer", 33, 0.5, -4)
    put("riser", z + 6, 0, rise(round(p.t(z + 8) - p.t(z + 6), 3), 400, 9000, 17, 2.0, 0.4, 1.5), -4)
    put("riser", z + 12, 0, rise(round(p.t(z + 15) - p.t(z + 12), 3), 300, 9500, 18, 2.0, 0.5, 2.0), -4)
    put("swell", z + 8, 0, D.swell(p.t(z + 8) - p.t(z + 6), 0, 0.05), -2, ahead=p.t(z + 8) - p.t(z + 6))
    # ---- people
    for bar, a, w, d, s in ((z, 0, "crowdhey", 0, 1), (z + 3, 2, "crowd", 0, 2), (z + 7, 2, "crowd", 0, 3), (z + 8, 0, "crowdhey", 1, 4), (z + 9, 2.0, "crowd", 0, 5), (z + 11, 2, "crowd", 0, 6), (z + 13, 2.0, "crowd", 1, 7), (z + 14, 0, "crowdtrash", 1, 8)):
        put("crowd", bar, a, choir.crowd(w, seed=s), d, ahead=0.35)
    put("vox", z + 7, 3.0, him("say_w_dustin"), 0)
    throw(p, z + 7, 3.0, him("say_w_dustin"), d=-1)
    put("scr", z + 3, 3, S("eyow", 76 + up, b * 0.95, ((0, -4), (0.15, 0), (1, -7)), 21), -3)
    put("scr", z + 11, 3, S("yoi", 64 + up, b * 0.95, ((0, 0), (1, 9)), 22), -3)
    # ---- the last bar: all of them play the four notes, and then the floor goes
    e = z + 15
    # (the loop above has put kicks on beats 1-3 of the last bar; the roll starts on 4)
    for k in range(6):
        K(e, 3 + k / 6.0, "short", 28 + k, 1 / 6.0, -1.2, 0.8)
        put("snare", e, 3 + k / 6.0, D.snare(k % 5, 2 + k), -3 + 0.5 * k, 0.15 * (-1) ** k)
    put("riser", e, 0, spin(round(p.t(z + 16) - p.t(e), 3), 0.8, 2.4, 1.0), -2)
    if ending:
        f = z + 16
        K(f, 0, "monster", 33, 6.0, 0, 1.0)
        put("hit", f, 0, impact(1, 5.0, False), 1)
        put("hit", f, 0, D.gong(6.0, 0.7), -7)
        put("crash", f, 0, D.crash("big", 2, 4.5), 1)
        n4 = [(m, 0, 5.0, 0) for m in (33, 45, 52, 57, 60, 64, 69)]
        whole("organ", samples.play("organ", p.notes([q for q in n4 if q[0] > 40], 118, f), 4.0, 39, release=0.5), 0, f)
        for ins, ns, d in (("violins_trem", (69, 76, 81), 0), ("cellos_trem", (45, 52, 57), 0), ("trombone", (45, 52, 57), 0), ("trumpet", (64, 69, 72), -2), ("horn", (57, 60, 64), 0)):
            whole("tutti", samples.play(ins, p.notes([(m, 0, 4.0, 0) for m in ns], 122, f), 4.0, 40, 0.004, 5, double=2, attack=0.006, release=0.5), d, f)
        x = vowels(p, [(0, 4.5, {"S": 81, "A": 72, "T": 64, "B": 45})], f, "a", 1.0, n=6, seed=71, edge=0.9, ring=9.0, dyn=[(0, 2), (KEEP_MOUTH + 1.0, 0), (KEEP_MOUTH + 2.4, -14)])
        p.s.put("choir2", p.t0 + p.t(f) - KEEP_MOUTH, x, 2)
        put("vac", f, 0.0, runs_down(5.0), -4)
        put("sys", f + 1, 2.4, V.product("sys_full"), 0)
        p.s.said.append((p.t0 + p.t(f + 1, 2.4), "Dust bin full.", "product", "in the noise"))
