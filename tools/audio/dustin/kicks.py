"""One family of kicks. Every member has the same bones: a click, a punch that falls through the middle, a tail that sings the bass note, and a clean
sine below all of it that shares its phase with the rest. What makes them different is what happens between the clippers.

kick(kind, note, sec) -> mono, peak 1, starts at sample 0. Notes are midi numbers (A1 = 33 = 55 Hz)."""
import numpy as np

import core
from core import SR, bell, comp, db, down, ease, ends, eq, fit, g, glide, hz, keep, line, lp0, mouth, noise, norm, rms, rng, room_ir, soft, sweep, up
from scipy import signal

K = 8                                        # how many times the rate the clippers run at
FS = SR * K


def clip(x, d, hard=3.0, bias=0.0, ref=None):
    v = x / ((ref or rms(x)) * 1.6) * g(d) + bias
    y = v / (1 + np.abs(v) ** hard) ** (1 / hard)
    return y - bias / (1 + abs(bias) ** hard) ** (1 / hard) if bias else y


def small_room(x, level, rt, lo=160.0, hi=6500.0, seed=11, pre=0.0):
    """A dark little room in front of the next clipper: this is where the sand in the tail comes from."""
    y = down(x, K)
    h = room_ir(rt=rt, pre=pre, lo=lo, hi=hi, damp=0.5, seed=seed, early=5, size=0.018, build=0.004)[:, 0]
    w = signal.oaconvolve(y, h)[: len(y)]
    return x + fit(up(w, K), len(x)) * g(level) * (rms(x) / rms(w))


def chain(x, *stages, f=None):
    """The row of boxes behind the oscillator, at K times the rate. f: the pitch curve, for boxes that want to stay in tune."""
    n = len(x)
    for s in stages:
        a, b = s[0], s[1:]
        if a == "clip":
            x = clip(x, *b)
        elif a == "fold":
            x = np.sin(x / (rms(x) * 1.6) * b[0])
        elif a == "eq":
            x = eq(x, *b, fs=FS)
        elif a == "bell":                    # ("bell", ((0, Hz), (1, Hz)), dB or ((0, dB), (1, dB)), q)
            d = line(n, *b[1]) if np.ndim(b[1]) else b[1]
            x = bell(x, glide(n, *b[0]), d, b[2], fs=FS)
        elif a == "mouth":                   # ("mouth", ((0, "o"), (1, "a")), q, mix, shift)
            y = mouth(x, b[0], b[1], 1.0, b[3], fs=FS)
            x = b[2] * y * (rms(x) / rms(y)) + (1 - b[2]) * x
        elif a == "room":
            x = small_room(x, *b)
        elif a == "hold":                    # sample and hold: ("hold", rate in Hz, mix)
            i = (np.floor(np.arange(n) * b[0] / FS) * FS / b[0]).astype(int)
            x = b[1] * x[i] + (1 - b[1]) * x
        elif a == "env":
            x = x * line(n, *b)
        elif a == "whistle":                 # ("whistle", ((0, multiple), (1, multiple)), dB, fm): a tone from somewhere above, in tune with the tail
            r = glide(n, *b[0])
            q = turn(f * r)
            v = turn(np.full(n, 6.3))
            x = x + np.sin(q + b[2] * np.sin(q * 0.5 + 0.4) + 0.5 * np.sin(v)) * cross(n, 0.05, 0.12) * g(b[1]) * rms(x) * 1.4
        elif a == "sand":                    # ("sand", dB, from Hz): noise that breathes with the wave
            e = np.abs(x) / (np.abs(x).max() + 1e-9)
            w = eq(up(noise(n // K + 1, 77), K)[:n], ("hp", b[1], 2), ("lp", 14000, 2), fs=FS)
            x = x + w * e ** 1.5 * g(b[0]) * rms(x)
    return x


def fall(n, f0, parts, fs=FS):
    """Pitch curve: the note plus falling exponentials (Hz above the note, seconds)."""
    t = np.arange(n) / fs
    f = np.full(n, float(f0)) if np.ndim(f0) == 0 else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(f0)), f0)
    for a, tau in parts:
        f = f + a * np.exp(-t / tau)
    return f


def turn(f, start=0.0, fs=FS):
    return 2 * np.pi * (start + np.concatenate([[0.0], np.cumsum(f)[:-1]]) / fs)


def cross(n, a, b, fs=FS):
    """0 -> 1 between the seconds a and b."""
    t = np.arange(n) / fs
    return 0.5 - 0.5 * np.cos(np.pi * np.clip((t - a) / (b - a), 0, 1))


def click(n, seed=1, bright=1.0, fs=FS, knock=2600.0):
    """Three layers: a needle, a short knock in the middle, and a spray of noise that dies in 25 ms."""
    t = np.arange(n) / fs
    a = np.sin(turn(fall(n, 900, [(9500, 0.0011), (2400, 0.005)]))) * np.exp(-t / 0.0035)
    b = np.sin(2 * np.pi * knock * t + 1.1) * np.exp(-t / 0.0045) + 0.7 * np.sin(2 * np.pi * knock * 1.83 * t) * np.exp(-t / 0.003)
    m = n // K + 1
    w = up(noise(m, seed), K)[:n]
    c = eq(w, ("hp", 2100, 2), ("bell", 5200, 5, 0.8), ("lp", 15000, 2), fs=fs) * (np.exp(-t / 0.006) + 0.30 * np.exp(-t / 0.05))
    return 1.0 * a + 0.55 * b + 0.42 * bright * c


BASE = dict(
    seed=1, bright=1.0, click=0.62, knock=2600.0,
    drop=((240.0, 0.043), (620.0, 0.016), (2600.0, 0.0042)),      # the way down
    shape=0.0,                                                    # phase modulation of the tail by itself: 0 sine, 1.5 nearly a saw
    punch=(("clip", 10, 3.0, 0.12), ("eq", ("bell", 190, 5, 0.8), ("bell", 420, -7, 0.9), ("bell", 2300, 8, 0.8), ("hp", 45, 2)),
           ("clip", 9, 3.0), ("eq", ("bell", 760, -4, 1.0), ("bell", 4300, 6, 0.8), ("low", 90, -2)), ("clip", 5, 4.0)),
    tail=(("clip", 14, 2.2, 0.22), ("eq", ("bell", 240, 7, 1.1), ("bell", 470, -8, 1.2), ("bell", 900, 8, 1.0), ("bell", 1600, -7, 1.2), ("bell", 2800, 9, 0.9), ("hp", 60, 2)),
          ("room", -12, 0.24, 160.0, 9500.0), ("clip", 12, 2.6), ("eq", ("bell", 330, -5, 1.0), ("bell", 1250, 5, 1.0), ("high", 2600, 7), ("bell", 5200, 4, 0.9), ("lp", 13500, 2)), ("sand", -15, 3500), ("clip", 8, 3.5)),
    meet=(0.050, 0.105),                                          # where the punch hands over to the tail
    level=((0.0, 1.0), (0.45, 0.92), (0.8, 0.74), (1.0, 0.60)),   # of the tail over its length
    gap=0.016, air=0.030,                                         # the way it closes, s; the middle and the top close this much earlier
    sub=1.0, sub_level=((0.0, 0.55), (0.18, 1.0), (1.0, 0.95)), split=105.0,
    glue=3.0, gate=None, tone=(("bell", 270, -3.5, 0.8), ("high", 3300, 4.5)), thin=-7.0, top=1.75, hollow=None)                          # hollow: (dB, from s, to s): the middle steps back after the punch


KINDS = {
    # the workhorse of 174 BPM
    "hammer": dict(),
    # the same with a dirtier, wetter middle, answers the first one
    "hammer2": dict(seed=2, tail=(("clip", 16, 2.0, 0.3), ("eq", ("bell", 210, 6, 1.2), ("bell", 380, -9, 1.3), ("bell", 640, 9, 1.4), ("bell", 1100, -8, 1.4), ("bell", 1900, 9, 1.2), ("bell", 3600, 6, 1.0), ("hp", 60, 2)),
                    ("room", -9, 0.32, 160.0, 9500.0), ("clip", 13, 2.6), ("eq", ("bell", 300, -4, 1.0), ("high", 2400, 7), ("bell", 5600, 5, 0.8), ("lp", 13500, 2)), ("sand", -13, 3000), ("clip", 9, 3.5))),
    # nothing but the punch, for rolls and doubles
    "short": dict(seed=3, meet=(0.06, 0.10), drop=((215.0, 0.035), (620.0, 0.014), (2600.0, 0.004)), level=((0, 1), (0.35, 0.75), (1, 0.0)), gap=0.05, sub_level=((0, 0.7), (0.3, 1), (0.8, 0.6), (1, 0.0))),
    # the tail talks: a rich wave through a moving mouth between two clippers
    "growl": dict(seed=4, tail=(("clip", 12, 2.2, 0.2), ("mouth", ((0, "u"), (0.35, "o"), (0.7, "a"), (1, "e")), 4.5, 0.7, 1.0), ("eq", ("low", 200, 3), ("bell", 2600, 5, 1.0), ("hp", 60, 2)),
                  ("room", -15, 0.2), ("clip", 13, 2.8), ("bell", ((0, 700), (0.6, 2100), (1, 3300)), 8, 2.2), ("eq", ("high", 2200, 8), ("lp", 13500, 2)), ("sand", -16, 3500), ("clip", 8, 3.5))),
    # the same mouth closing
    "growl2": dict(seed=5, shape=0.4, tail=(("clip", 13, 2.2, 0.25), ("mouth", ((0, "a"), (0.3, "ae"), (0.65, "o"), (1, "u")), 4.5, 0.7, 1.12), ("eq", ("low", 200, 3), ("bell", 3000, 5, 1.0), ("hp", 60, 2)),
                   ("room", -13, 0.25), ("clip", 14, 2.8), ("bell", ((0, 3600), (0.5, 1500), (1, 520)), 8, 2.4), ("eq", ("high", 2000, 9), ("lp", 13500, 2)), ("sand", -15, 3000), ("clip", 8, 3.5))),
    # a circular saw: more top than bottom, screams a fifth above the third octave
    "saw": dict(seed=6, shape=1.2, tail=(("fold", 1.6), ("eq", ("bell", 520, -5, 1.0), ("bell", 1250, 7, 1.5), ("bell", 3300, 9, 1.3), ("hp", 70, 2)), ("room", -12, 0.25), ("clip", 12, 2.4, 0.15),
                ("bell", ((0, 1900), (0.25, 3400), (0.6, 2300), (1, 4200)), 10, 2.2), ("eq", ("high", 2400, 8), ("lp", 14500, 2)), ("clip", 9, 3.2), ("eq", ("bell", 7000, 3, 0.8), ("lp", 14500, 2)))),
    # the tail whistles: a narrow peak that drives the last clipper into feedback
    "scream": dict(seed=7, shape=0.4, tail=(("clip", 14, 2.2, 0.2), ("eq", ("bell", 260, 6, 1.1), ("bell", 520, -8, 1.2), ("bell", 1300, 5, 1.0), ("hp", 60, 2)), ("room", -13, 0.22), ("clip", 11, 2.6),
                   ("eq", ("low", 300, -7)), ("whistle", ((0, 18), (0.22, 36), (0.5, 32), (0.75, 32), (1, 21.4)), -4, 1.1), ("clip", 11, 3.0), ("eq", ("low", 220, 4), ("high", 3000, 4), ("lp", 14000, 2)), ("clip", 5, 3.5))),
    # a big round one for the hard techno part, less sand, more floor
    "techno": dict(seed=8, click=0.5, knock=1900.0, drop=((260.0, 0.030), (700.0, 0.011), (2600.0, 0.0035)), meet=(0.055, 0.14),
                   punch=(("clip", 9, 2.6, 0.1), ("eq", ("bell", 130, 4, 0.8), ("bell", 380, -5, 0.9), ("bell", 1900, 6, 0.8), ("hp", 38, 2)), ("clip", 8, 3.0), ("eq", ("bell", 700, -3, 1.0), ("bell", 3800, 4, 0.8)), ("clip", 4, 4.0)),
                   tail=(("clip", 9, 2.0, 0.18), ("eq", ("bell", 170, 5, 0.9), ("bell", 420, -6, 1.0), ("bell", 1100, 5, 0.9), ("bell", 2600, 5, 0.9), ("hp", 45, 2)), ("room", -11, 0.3), ("clip", 9, 2.4), ("eq", ("lp", 7000, 2)), ("clip", 4, 3.0)),
                   level=((0, 1), (0.35, 0.72), (0.8, 0.3), (1, 0.12)), sub_level=((0, 0.7), (0.25, 1), (0.75, 0.75), (1, 0.4)), gap=0.02),
    # frenchcore: a hard nut and a hollow bounce behind it
    "french": dict(seed=9, click=0.75, knock=3000.0, drop=((330.0, 0.030), (1100.0, 0.010), (3200.0, 0.003)), meet=(0.036, 0.075),
                   punch=(("clip", 12, 3.2, 0.1), ("eq", ("bell", 230, 6, 0.9), ("bell", 520, -7, 0.9), ("bell", 2700, 9, 0.8), ("hp", 50, 2)), ("clip", 10, 3.0), ("eq", ("bell", 900, -4, 1.0), ("bell", 5000, 6, 0.8)), ("clip", 6, 4.0)),
                   tail=(("clip", 15, 2.2, 0.25), ("eq", ("bell", 160, 4, 1.0), ("bell", 330, 6, 1.3), ("bell", 620, -9, 1.2), ("bell", 1500, 8, 1.1), ("bell", 3400, 7, 0.9), ("hp", 60, 2)), ("room", -15, 0.16), ("clip", 11, 2.6),
                         ("bell", ((0, 420), (1, 1500)), 7, 1.8), ("eq", ("high", 2600, 7), ("lp", 14000, 2)), ("sand", -16, 4000), ("clip", 8, 3.5))),
    # frenchcore, second half of the finale
    "french2": dict(seed=10, click=0.78, knock=3300.0, shape=0.6, drop=((360.0, 0.032), (1200.0, 0.010), (3400.0, 0.003)), meet=(0.036, 0.075),
                    tail=(("clip", 16, 2.0, 0.3), ("mouth", ((0, "o"), (0.5, "a"), (1, "ae")), 4.0, 0.35, 1.05), ("eq", ("low", 220, 3), ("bell", 620, -5, 1.2), ("bell", 3000, 8, 1.0), ("hp", 60, 2)), ("room", -12, 0.2), ("clip", 13, 2.6),
                          ("bell", ((0, 900), (1, 2600)), 9, 2.0), ("eq", ("high", 2200, 8), ("lp", 14000, 2)), ("sand", -15, 3500), ("clip", 8, 3.5))),
    # everything at once, for the last hit of a section
    "monster": dict(seed=12, click=0.8, shape=0.7, drop=((270.0, 0.062), (900.0, 0.022), (3200.0, 0.005)), meet=(0.06, 0.13),
                    tail=(("fold", 1.2), ("eq", ("bell", 220, 6, 1.0), ("bell", 480, -6, 1.1), ("bell", 1000, 8, 1.1), ("bell", 2900, 8, 0.9), ("hp", 50, 2)), ("mouth", ((0, "a"), (0.4, "o"), (0.75, "ae"), (1, "u")), 4.0, 0.35, 0.85), ("room", -8, 0.5),
                          ("clip", 12, 2.4, 0.2), ("bell", ((0, 3800), (0.5, 1100), (1, 420)), 8, 2.2), ("eq", ("high", 1900, 7), ("lp", 14000, 2)), ("sand", -17, 2500), ("clip", 8, 3.2)),
                    level=((0, 1), (0.6, 0.95), (1, 0.5)), sub_level=((0, 0.6), (0.1, 1), (1, 0.8)), gap=0.12),
}


def _make(p, f0, sec):
    n = int(sec * FS)
    f = fall(n, f0, p["drop"])
    ph = turn(f)
    x = np.sin(ph)
    if p["shape"]:
        x = np.sin(ph + p["shape"] * cross(n, 0.02, 0.09) * np.sin(ph + 0.6))
    w = cross(n, *p["meet"])
    a = chain(np.sin(ph) + p["click"] * click(n, p["seed"], p["bright"], knock=p["knock"]), *p["punch"])
    b = chain(x, *p["tail"], f=f) if sec > p["meet"][0] else 0 * x
    if p["gate"]:                                      # (pulses per second or list of (from, to) seconds, share that is open)
        b = b * (0.12 + 0.88 * p["gate"](n))
    if p["thin"] and sec > p["meet"][1]:                # one more clipper that hears less of the bass, so that the top survives it
        b = clip(eq(b, ("low", 210, p["thin"]), fs=FS), 6, 3.5)
    b = b * line(n, *p["level"])
    if p["gate"]:
        b = b * p["gate"](n)
    a, b = a / rms(a), b / rms(b)
    y = a * np.sqrt(1 - w) + b * np.sqrt(w)
    s = np.sin(ph) * line(n, *p["sub_level"]) * (p["gate"](n) * 0.5 + 0.5 if p["gate"] else 1.0)
    y = down(y, K)
    s = down(s, K)
    m = min(len(y), len(s))
    y, s = y[:m], s[:m]
    y = y - lp0(y, p["split"], 2) + lp0(s, p["split"] * 1.25, 2) * p["sub"] * 1.35       # the bottom is only the sine
    z = up(y, 4)
    z = z / (rms(z) * 1.9) * g(p["glue"])
    z = z / (1 + np.abs(z) ** 5) ** 0.2
    y = down(z, 4)[:m]
    if p["tone"]:
        y = eq(y, *p["tone"])
        z = up(y / rms(y), 4) / p["top"]               # the needles that the last filter has made go off again
        y = down(z / (1 + np.abs(z) ** 7) ** (1 / 7), 4)[:m]
    if p["air"] and sec > 0.2:                          # a breath before the next kick: only the bottom goes on
        lo = lp0(y, 150.0, 2)
        w = np.ones(m)
        e, h = int(p["air"] * SR), int(0.018 * SR)
        w[-e:] = 0
        w[-e - h: -e] = ease(h)[::-1]
        y = lo + (y - lo) * w
    if p["hollow"]:
        d, a, b = p["hollow"]
        lo = lp0(y, 230.0, 2)
        t = np.arange(len(y)) / SR
        w = 0.5 - 0.5 * np.cos(np.pi * np.clip((t - a) / (b - a), 0, 1))
        y = lo + (y - lo) * (1 - (1 - g(d)) * w)
    return norm(ends(y, 0.0, p["gap"] * 1000))


def kick(kind, note, sec, **more):
    """note: midi number or a list of (position 0..1, midi number) for a tail that moves."""
    p = dict(BASE)
    p.update(KINDS[kind])
    p.update(more)
    sec = round(float(sec), 5)
    if np.ndim(note):
        f0 = glide(4096, *[(a, hz(b)) for a, b in note])
    else:
        f0 = hz(note)
    return keep("kick", (12, kind, note, sec, sorted((k, repr(v)) for k, v in p.items() if k != "gate"), p["gate"].key if p["gate"] else None), lambda: _make(p, f0, sec)).astype(np.float64)


class Gate:
    """Opens the tail in slices. steps: string of x and - over the length, edge in ms."""

    def __init__(self, steps, open_=0.62, edge=1.5):
        self.steps, self.open, self.edge = steps, open_, edge
        self.key = (steps, open_, edge)

    def __call__(self, n):
        k = len(self.steps)
        w = np.zeros(n)
        for i, c in enumerate(self.steps):
            if c != "-":
                a, b = int(n * i / k), int(n * (i + (1.0 if c == "=" else self.open)) / k)
                w[a:b] = 1
        e = max(3, int(self.edge * FS / 1000))
        h = np.hanning(e)
        return np.convolve(w, h / h.sum(), "same")


def reverse(kind, note, sec, **more):
    """The same kick backwards: it breathes in. Ends exactly at its last sample."""
    x = kick(kind, note, sec, **more)[::-1]
    return ends(x * np.linspace(0, 1, len(x)) ** 1.6, 5, 2)


def distant(x, wall=260.0, rt=2.6, level=-4.0):
    """Two walls away: only the low end gets through, the room does the rest."""
    y = eq(x, ("lp", wall, 3), ("hp", 32, 2))
    w = core.reverb(np.concatenate([y, np.zeros(int(rt * 0.8 * SR))]), rt=rt, pre=0.03, lo=45.0, hi=700.0, damp=0.3, seed=21, bass=1.4, build=0.09)
    return core.stereo(fit(y, len(w))) * 0.7 + w * g(level) * 3.0


def speaking(name, note, sec, say, at=0.16, until=None, speed=1.0, share=0.75, seed=3, kind="monster", **more):
    """One kick whose tail has a mouth: the noise of the tail goes through the bands of a spoken line, the bottom stays what it is.
    say: function(name, speed) -> dry speech, mono, 44.1 kHz. The words begin `at` s after the hit and are stretched so that they end at `until`."""
    def make():
        import boxes
        x = kick(kind, note, sec, **more)
        n = len(x)
        m = say(name, speed)
        if until:
            m = core.stretch(m, (until - at) / (len(m) / SR))
        v = np.zeros(n)
        i = int(at * SR)
        k = min(len(m), n - i)
        v[i: i + k] = comp(m[:k] / rms(m), -8, 6, 2, 70)
        lo = lp0(x, 130.0, 2)
        hi = x - lo
        t = np.arange(n) / SR
        f = up(noise(n, seed), 1)
        car = hi / (np.sqrt(signal.oaconvolve(hi ** 2, np.hanning(4410) / np.hanning(4410).sum(), "same")) + 1e-3) + 0.12 * f       # the tail at an even level: what moves is only the mouth
        w = boxes.vocode(v, car, 26, 130, 9500, hiss=0.7)
        w = soft(w / rms(w) / 3.0, 8, 0.1, 2.4)
        q = ease(int(0.10 * SR))
        a = np.concatenate([np.zeros(int(at * 0.6 * SR)), q, np.ones(n)])[:n]                 # first the punch as it is, then the mouth takes over
        r = rms(hi[int(0.2 * SR): int(1.2 * SR)]) if n > 1.3 * SR else rms(hi)
        env = np.interp(t, [0, sec * 0.5, until or sec, (until or sec) + 0.12], [1, 0.9, 0.7, 0.0])
        y = lo + hi * (1 - share * a) + w / rms(w[np.abs(w) > 1e-4]) * r * a * env * 1.25
        return norm(ends(y, 0.0, 60))
    return keep("speaking", (3, name, repr(note), sec, at, until, speed, share, seed, kind, sorted((k, repr(v)) for k, v in more.items())), make).astype(np.float64)


def rumble(hits, sec, note, seed=5, cut=95.0, dirt=5.0):
    """The rolling floor behind a hard techno kick: the kicks through a dark room, clipped, low-passed, and pushed down whenever a kick comes. Nothing of it reaches
    above 200 Hz: there it only covers the others. hits: list of (seconds, sound)."""
    n = int(sec * SR)
    x = np.zeros(n)
    duck = np.ones(n)
    for t, k in hits:
        i = int(round(t * SR))
        m = min(len(k), n - i)
        if m > 0:
            x[i: i + m] += k[:m]
            d = int(0.165 * SR)
            q = min(d, n - i)
            duck[i: i + q] = np.minimum(duck[i: i + q], (ease(d) ** 1.6)[:q])
    w = core.reverb(eq(x, ("hp", 35, 2)), rt=0.9, pre=0.055, lo=35.0, hi=900.0, damp=0.2, seed=seed, bass=1.2, build=0.05, early=20, size=0.12)
    f0 = hz(note)
    out = np.zeros((n, 2))
    for c in (0, 1):
        y = w[:, c]
        y = y + 0.9 * eq(y, ("bp", f0 * 2, 0, 3.0)) + 0.7 * eq(y, ("bp", f0, 0, 2.5))
        z = up(y, 4)
        z = z / (rms(z) * 1.5) * g(dirt)
        z = z / (1 + np.abs(z) ** 2.5) ** 0.4
        out[:, c] = eq(down(z, 4)[:n], ("lp", cut, 2), ("lp", cut * 1.3, 2), ("hp", 34, 2))
    return core.mono_below(out, 130.0) * duck[:, None]
