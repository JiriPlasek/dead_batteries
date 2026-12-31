"""The music of the last boss, written down: two pieces that share a key, a robot and a tune.

The tune is the Gregorian "Dies irae" (13th century, public domain): day of wrath, that day will turn the world to ashes,
which is what a vacuum cleaner would call a good day. In both pieces the kicks themselves play it, everything else goes on
top. boss3: 160 beats a minute, monks, bells, one screaming saw. boss3_fast: 200 beats a minute, and above the same bass
Johann Sebastian Bach's Toccata and Fugue in D minor (BWV 565, public domain), moved to A minor and played by us.
To look at single layers: python -I tools/audio/dies_irae.py boss3|boss3_fast out_folder [layer ...]"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
from dsp import SR, g  # noqa: E402
from hardstyle import (Song, beeps, bell, boom, chorus, clap, clip, crash, echo, ends, eq, hall, hat, hoover, hz, lead, monks, motor, played,  # noqa: E402
                       robot, rush, say, screech, snare, squash, stress, sweep, wall)

# --- the tunes ----------------------------------------------------------------------------------------------------------------
# Dies irae, syllable by syllable, in semitones above its last note
DIES = [("di", 3), ("es", 2), ("i", 3), ("rae", 0), ("di", 2), ("es", -2), ("il", 0), ("la", 0)]
SOLVET = [("sol", 3), ("vet", 3, 5), ("sae", 3, 2), ("clum", 0, -2), ("in", 2), ("fa", 3), ("vil", 2), ("la", 0)]
TESTE = [("tes", -5), ("te", -2, 0), ("da", 0), ("vid", 0, -2), ("cum", 2), ("si", 3), ("byl", 2), ("la", 0)]
Am, E, F, G, C, Dm = (0, 3, 7), (7, 11, 2), (8, 0, 3), (10, 2, 5), (3, 7, 10), (5, 8, 0)
CHORDS = {id(DIES): [Am, E, Am, F, G, C, Dm, Am], id(SOLVET): [Am, F, Am, F, E, F, E, Am], id(TESTE): [Am, C, F, Dm, E, F, E, Am]}


def names(text, up=7):
    """Note names to semitones above A4. Bach wrote in D minor, seven semitones up (or five down) is A minor."""
    out = []
    for w in text.split():
        q = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}[w[0]] + w.count("#") - w[1:].count("b")
        out.append(q + 12 * (int(w[-1]) - 4) + up)
    return out


# BWV 565: bars 4 to 7 (triplets that climb), 8 to 10 (triplets that fall), 12 to 15, and the subject of the fugue
CLIMB = names("D5 E5 C#5 " * 4 + "F5 G5 E5 " * 4 + "A5 Bb5 G5 " * 4, -5)
FALL = names("G5 Bb5 E5 G5 Bb5 E5 F5 A5 D5 F5 A5 D5 E5 G5 C5 E5 G5 C5 D5 F5 Bb4 D5 F5 Bb4 C5 E5 A4 C5 E5 A4 Bb4 D5 G4 Bb4 D5 G4 A4 C5 F4 A4 C5 F4 G4 Bb4 E4 G4 Bb4 E4")
FALL_ROOTS = [(2 * i, 2, q) for i, q in enumerate((2, 0, -2, -4, -5, 5, 3, 2))]
STAIRS = names("D5 E5 F5 D5 E5 F5 G5 E5 F5 G5 A5 F5 G5 A5 Bb5 G5 A5 F5 G5 E5 F5 D5 E5 C#5 D5 A4 Bb4 G4 A4 F4 G4 E4 F4 D4 G4 E4 F4 D4 E4 C#4 D4 A3 Bb3 G3 A3 F3 G3 E3 "
               "F3 D3 G3 E3 F3 D3 E3 C#3 D3 F3 A3 D4 F4 A4 D5 F5")
STAIRS_ROOTS = [(i, 1, q) for i, q in enumerate((0, 2, 3, 5, 3, -1, 0, -2, 0, -1, 0, -2, 3, 7, 0, 0))]
SUBJECT = names("A5 G5 A5 F5 A5 E5 A5 D5 A5 C#5 A5 D5 A5 E5 A5 F5 A5 A4 A5 B4 A5 C#5 A5 D5 A5 C#5 A5 D5 A5 E5 A5 F5", -5)
SUBJECT_ROOTS = [(i, 1, q) for i, q in enumerate((0, 0, -1, 0, 7, 7, -1, 0))]


def tune(syllables, beats, start=0.0):
    """(beat, beats, semitones) of every note."""
    out = []
    for i, (_, *q) in enumerate(syllables):
        d = beats / len(q)
        out += [(start + i * beats + j * d, d, v) for j, v in enumerate(q)]
    return out


def shift(ev, beat=0.0, up=0):
    return [(b + beat, d, q + up) for b, d, q in ev]


def chain(*parts):
    """Lists of events one after the other: (events, beats they last)."""
    out, t = [], 0.0
    for ev, d in parts:
        out += shift(ev, t)
        t += d
    return out


def at(ev, beat):
    return [q for b, _, q in ev if b <= beat + 1e-6][-1]


def notes(s, ev, octave=4):
    return [(b, d, hz(q + s.key, octave)) for b, d, q in ev]


# --- drums --------------------------------------------------------------------------------------------------------------------------

FOUR = (0, 1, 2, 3)
HALF = (0, 1, 2, 2.5, 3, 3.5)
PUSH = (0, 1, 2, 3, 3.5)
TURN = (0, 1, 2, 2.75, 3.5)
EIGHT = (0, .5, 1, 1.5, 2, 2.5, 3, 3.5)
TRIP = (0, 1, 2, 2 + 1 / 3, 2 + 2 / 3, 3, 3 + 1 / 3, 3 + 2 / 3)
TRIPS = tuple(i / 3 for i in range(12))
ROLL = (0, .5, 1, 1.5, 2, 2.25, 2.5, 2.75, 3, 3.25, 3.5, 3.75)
GAP = (0, 1, 2)                                     # the last beat stays empty


def beat(s, b, bars, roots, kind, fills=None, climb=None, punch=False, db=0.0):
    """The kicks. roots: events that say which note lies under which beat. fills: {bar: rhythm}. climb: bars in which the
    last two beats rise, one semitone per kick. punch: with a second blow on every off-beat."""
    for bar in range(bars):
        pos = (fills or {}).get(bar, FOUR)
        end = 3.0 if pos is GAP else 4.0
        up = 0
        for x, y in zip(pos, pos[1:] + (end,)):
            q = at(roots, bar * 4 + x)
            if climb and bar in climb and x > 2:
                up += 1
            t, d = (b + bar) * 4 + x, y - x
            k = kind if d >= 1 or kind != "doom" else "raw"
            hard = 1.0 if x % 1 == 0 else 0.7
            if punch and d == 1:
                s.kick(t, 0.5, q, k, db, 1.0)
                s.punch(t + 0.5, 0.5, q, kind)
            else:
                s.kick(t, d, q + up, k, db + (1.0 if k == "doom" else 0.0), hard, (0.020 if k == "saw" else 0.012) if d >= 0.5 else 0.004)


def drums(s, b, bars, thick=1, skip=()):
    for i in range(int(bars * 4)):
        if i // 4 in skip:
            continue
        s.put("hats", b * 4 + i + 0.5, hat(0.085, 1 + i % 3), -1.0, 0.10)
        if thick > 1:
            for q, v in ((0.0, -9.0), (0.25, -7.0), (0.75, -6.0)):
                s.put("hats", b * 4 + i + q, hat(0.03, 5 + i % 4, False), v, -0.25)
        if i % 2:
            s.put("claps", b * 4 + i, clap(3 + i % 4 // 2))
        if thick > 2:                                              # somebody hits a sheet of metal
            s.put("crash", b * 4 + i, ends(crash(0.5, 20 + i % 2), 0, 120), -7.0)


def roll(s, b, bars, steps, up=7.0):
    """Snare roll. steps: hits per beat, one number per half bar."""
    total = bars * 4.0
    for h, per in enumerate(steps):
        for i in range(int(per * 2)):
            x = h * 2 + i / per
            u = x / total
            s.put("snare", b * 4 + x, snare(round(up * u * 2) / 2), -15 + 15 * u ** 0.8 - (0 if i % per == 0 else 2.5))


# --- voices of the church ---------------------------------------------------------------------------------------------------------------

def loud(x):
    return x / (np.sqrt(np.mean(np.asarray(x) ** 2)) + 1e-12)


def choir(s, t, syllables, beats, parts=(-24, -17, -12), hard=0.0, n=14, db=0.0, bus="monks", seed=5, real=0.0):
    """Monks who know the words, on top of a sampled choir that only knows "ah". parts: the voices of the setting,
    semitones from the tune as written around A4. real: dB of the sampled choir against the singers."""
    m = max(n, len(parts))
    x = monks([(w, [(v, beats / len(q)) for v in q]) for w, *q in syllables], s.P, [hz(p + s.key) for p in parts], m, seed, hard, 0.030 if beats * s.P > 0.6 else 0.018)
    y = played(52, [(b, d * 1.02, tuple(q + s.key + p for p in parts), 112) for b, d, q in tune(syllables, beats)], s.bpm, 0.9)
    i = int(0.3 * SR)
    out = np.zeros((max(len(x), len(y) + i), 2))
    out[: len(x)] += loud(x)
    out[i: i + len(y)] += loud(y) * g(real)
    if hard:                                                          # from the choir stalls to the football ground
        out = squash(out, -22, 4, 4, 90)
        out = clip(eq(loud(out) * 0.35, ("hp", 170, 2), ("bell", 2600, 4 * hard, 0.8)), 4 + 8 * hard, 0.04, 2.5)
    s.put(bus, t - 0.3 / s.P, loud(out), db)


def organ(s, t, ev, db=0.0, tail=1.6, drive=0.0, bus="organ", program=19):
    """ev: (beat, beats, semitones or tuple, loudness)."""
    ev = [(b, d, tuple(q + s.key for q in (k if isinstance(k, tuple) else (k,))), v) for b, d, k, v in ev]
    x = played(program, ev, s.bpm, tail)
    if drive:
        x = clip(eq(loud(x) * 0.35, ("hp", 180, 2)), drive, 0.05, 2.5)
    s.put(bus, t, loud(x), db)


def toll(s, t, q=0, db=0.0, octave=3, hard=1.0):
    """The bell, made of a calculated one and the tubular bells of an orchestra."""
    x = bell(hz(q + s.key, octave), 7.0, 3, 0.35 * hard)
    y = played(14, [(0, 6, (q + s.key + 12 * (octave - 4), q + s.key + 12 * (octave - 5)), 118)], s.bpm, 4.0)
    n = min(len(x), len(y))
    x = x / np.abs(x).max()
    y = y / np.abs(y).max()
    out = x.copy()
    out[:n] += 0.8 * y[:n]
    s.put("bell", t, ends(out / np.abs(out).max(), 0, 500), db)


def run(s, t, seq, step, db=0.0, seed=1, up=0, bus="run", strings=True, bite=0.5, drive=9.0, dark=1.0, curtain=False, accent=4):
    """Bach at full speed: a harpsichord and a string orchestra behind one hard saw. seq: semitones above A4 or None."""
    ev = [(i * step, step * 0.92, q + up) for i, q in enumerate(seq) if q is not None]
    x = loud(lead([(b, step * 0.86, hz(q + s.key, 4)) for b, _, q in ev], s.P, ((-1, 0.45), (0, 1.0), (1, 0.35)), 11.0, drive, 0.004, 0, seed, bite=bite, dark=dark))
    k = [(b, d, q + s.key, 118 if round(b / step) % accent == 0 else 100) for b, d, q in ev]
    h = loud(played(6, k, s.bpm, 0.5))
    n = max(len(x), len(h))
    out = np.zeros((n, 2))
    out[: len(x)] += x
    out[: len(h)] += h * 0.55
    if strings:
        v = loud(played(48, [(max(b - 0.03 / s.P, 0), d, (q, q - 12), v) for b, d, q, v in k], s.bpm, 0.5))
        out[: min(n, len(v))] += v[:n] * 0.50
    out = clip(eq(loud(out) * 0.35, ("hp", 190, 2)), 5, 0.05, 2.5)                              # one amplifier for all of them, and it is too small
    if curtain:
        out = sweep(out, 380 * (13000 / 380) ** (np.linspace(0, 1, n) ** 1.1), 1.1)
    s.put(bus, t, loud(out), db)


# --- what happens between the drops -----------------------------------------------------------------------------------------------------

def speak(s, t, text, stutter=False, db=0.0, speed=0.92):
    x = robot(text, hz(s.key, 1), speed)
    first = int(stress(say(text, speed)) * SR)
    if stutter:                                  # the first syllable three times before the whole thing
        c = ends(x[first: first + int(0.42 * s.P * SR)], 3, 12)
        for i in range(3):
            s.put("voice", t - 1.5 + 0.5 * i, c, db - 4 + 1.5 * i)
    s.put("voice", t - first / SR / s.P, x, db)
    s.words.append((t - (1.5 if stutter else 0), t + (len(x) - first) / SR / s.P, text))


def build(s, b, bars, call, chant, steps, stutter=False, seq=None, speed=0.92, hard=0.25, crowd=False, late=0.0):
    """The warning. The last bar is empty but for his voice. chant: [(beat, syllables, beats each)]. seq: a run in triplets."""
    P, last = s.P, bars - 1
    n = int(last * 4 * P * SR)
    s.put("rise", b * 4, ends(motor(last * 4 * P, 24, 460, 0.8), 40, 15) * (np.linspace(0.2, 1, n) ** 1.6)[:, None], 0)       # he spins up
    m = min(last, 3)
    r = rush(m * 4 * P, 400, 9500, 1.3)
    s.put("rise", (b + last - m) * 4, ends(r, 60, 12) * (np.linspace(0, 1, len(r)) ** 2)[:, None], -3)
    end = last * 4
    ev = []
    for t0, syl, d in chant:
        choir(s, b * 4 + t0, syl, d, (-24, -17, -12, -12), hard, 16, -5.0 + 4.0 * t0 / end, "monks", 5, 0.0)
        ev += shift(tune(syl, d), t0)
    if ev:
        # the orchestra trembles along, and the saw stands behind a curtain that opens
        x = loud(played(44, [(q0, d, (q + s.key - 24, q + s.key - 12, q + s.key - 5, q + s.key), int(60 + 60 * q0 / end)) for q0, d, q in ev], s.bpm, 0.1))[: n]
        s.put("strings", b * 4, ends(x, 200, 15) * (np.linspace(0.35, 1, len(x)) ** 1.3)[:, None], 0)
        x = loud(lead(notes(s, ev), P, ((-1, 0.7), (0, 1.0), (1, 0.4)), 16.0, 10.0, 0.016, seed=21, bite=0.6, dark=2.0))[: n]
        s.put("lead", b * 4, ends(sweep(x, 260 * (11000 / 260) ** (np.linspace(0, 1, len(x)) ** 1.5), 1.2), 5, 10), -4.0)
    if seq:
        run(s, b * 4, seq, 1 / 3, -1.0, 23, curtain=True, accent=3)
    x = loud(played(47, [(i / 4, 0.25, -36 + s.key, int(50 + 70 * i / (end * 4))) for i in range(end * 4)], s.bpm, 0.05))[: n]
    s.put("drum", b * 4, ends(x, 5, 15) * (np.linspace(0.1, 1, len(x)) ** 1.5)[:, None], 0)
    # kicks as long as there is room for them
    quiet = last - len(steps) / 2
    for i in range(int(quiet * 4)):
        s.kick(b * 4 + i, 1, 0, "raw", -8.0, 0.6, 0.12, 500 + 60 * i)
        if i % 2:
            s.put("claps", b * 4 + i, clap(3), -4)
    roll(s, b + quiet, len(steps) / 2, steps)
    if crowd:                                                        # they have been waiting for this
        for i, w in enumerate((DIES[:4], DIES[4:])):
            choir(s, b * 4 + 6 * i, w, 1, (-12, -5, 0, -24), 0.7, 24, 1.0, "choir", 9 + i, 2.0)
    s.put("boom", (b + last) * 4, boom(), -5)
    s.put("crash", (b + last) * 4, crash(1.6, 8), -8)
    s.hush.append(((b + last) * 4, (b + bars) * 4))
    speak(s, (b + last) * 4 + late, call, stutter, 0.0, speed)


def power_down(s, b, seed=3, saw=True):
    """Somebody pulls the plug: everything that sings sinks to the floor."""
    s.put("boom", b * 4, boom(2.0, 150, 32), -3)
    s.put("crash", b * 4, crash(3.0, 7), -5)
    if saw:
        s.put("lead", b * 4, loud(lead([(0, 0.5, hz(s.key, 4))], s.P, seed=seed, fall=4.0 * s.P, vib=0, bite=0.8, dark=3.0)), -8)
    s.put("rise", b * 4, ends(motor(8 * s.P, 430, 13, 0.6, 9), 5, 700), -6)


def breath(s, t, beats=4, db=-9.0):
    r = rush(beats * s.P, 700, 7000, 1.6, 0.8, 12)
    s.put("rise", t, ends(r, 30, 8) * (np.linspace(0, 1, len(r)) ** 3)[:, None], db)


def drone(s, b, beats, db=0.0):
    """The lowest pipes, and a draught."""
    organ(s, b * 4, [(0, beats - 0.5, (-36, -29, -24), 80)], db, 1.8, bus="pedal")
    w = rush(beats * s.P, 260, 330, 1.0, 0.7, 14)
    s.put("pedal", b * 4, ends(loud(w), 900, 500), db - 9)


def vigil(s, b):
    """Eight quiet bars: he is stuck, the monks pray, he complains about the bin, and tries to join in."""
    power_down(s, b)
    drone(s, b, 32)
    for i, v in ((0, 0), (8, -2), (16, -3), (24, -2)):
        toll(s, b * 4 + i, 0, v)
    speak(s, b * 4 + 5, "Cleaning interrupted.", db=-3.5)
    choir(s, b * 4 + 10, DIES, 1.5, (-24, -24, -17, -12), 0.0, 16)
    speak(s, b * 4 + 22.5, "Please empty the bin.", db=-3.5)
    s.put("beeps", b * 4 + 27, beeps(notes(s, tune(DIES, 0.5), 5), s.P))
    breath(s, (b + 7) * 4)


def pause(s, b, text, song=None):
    """Four quiet bars. song: what the buzzer plays, in events."""
    power_down(s, b)
    drone(s, b, 16)
    for i in (0, 8):
        toll(s, b * 4 + i, 0, -1.0)
    speak(s, b * 4 + 4.5, text, db=-3.5)
    s.put("beeps", b * 4 + 10, beeps(notes(s, song or tune(DIES, 0.5), 5), s.P))
    breath(s, (b + 3) * 4)


# --- melodies in the drops ------------------------------------------------------------------------------------------------------------------

DARK, FULL, HIGH = ((-1, 0.8), (0, 1.0), (1, 0.25)), ((-1, 0.7), (0, 1.0), (1, 0.45)), ((-1, 0.45), (0, 0.9), (1, 0.8))


def three(syllables, start=0.0):
    """Every syllable becomes three hits, long long short, over two beats."""
    out = []
    for i, (_, *q) in enumerate(syllables):
        t = start + 2 * i
        out += [(t, 0.60, q[0]), (t + 0.75, 0.60, q[0]), (t + 1.5, 0.42, q[-1])]
    return out


def sing(s, b, ev, octs=FULL, db=0.0, seed=1, up=0, bite=0.8, dark=2.0, drive=10.0, glide=0.010, octave=4):
    s.put("lead", b * 4, loud(lead(notes(s, shift(ev, 0, up), octave), s.P, octs, 16.0, drive, glide, 16.0, seed, bite=bite, dark=dark)), db)


def power(s, b, ev, db=0.0, chord=(0, 7), octave=3, seed=5):
    """Hollow chords, root and fifth, no third: neither happy nor sad, only big."""
    s.put("wall", b * 4, loud(wall([(t, d, q + s.key, chord) for t, d, q in ev], s.P, octave, seed=seed, top=6500)), db)


def answer(s, t, hits, db=0.0, seed=7):
    """Screeches. hits: (beat, beats, semitones, bend)."""
    s.put("screech", t, loud(screech([(b, d, hz(q + s.key, 4), k) for b, d, q, k in hits], s.P, seed)), db)


def stalls(s, b, syllables, beats, db=0.0, drive=6.0):
    """The organ with full chords under the tune, the tune on top."""
    ev = []
    for i, ((_, *q), c) in enumerate(zip(syllables, CHORDS[id(syllables)])):
        for j, v in enumerate(q):
            top = v + 12 if v < 0 else v
            low = [p - 24 + (12 if p < 3 else 0) for p in c]
            ev.append((i * beats + j * beats / len(q), beats / len(q) * 1.0, tuple(sorted({top, top - 12, v - 24, *low})), 112))
    organ(s, b * 4, ev, db, 0.6, drive, "stalls")


REE = [(0, 0.45, 0, -3), (0.5, 0.45, 0, 4), (1.0, 0.9, 1, -10)]                    # answers of the metal, two beats each
YAW = [(0, 0.70, -12, 12), (0.75, 0.20, 0, 0), (1.0, 0.20, 0, 0), (1.25, 0.70, 3, -14)]
TEETH = [(0.5, 0.40, 0, -4), (1.5, 0.40, 0, 5), (2.5, 0.22, 0, 0), (2.75, 0.22, 0, 0), (3.25, 0.22, 1, 0), (3.5, 0.45, 1, -9),
         (4.5, 0.40, 0, -4), (5.5, 0.40, -2, 5), (6.25, 0.22, 0, 0), (6.5, 0.22, 0, 0), (6.75, 0.22, 0, 0), (7.25, 0.65, 3, -15)]


def boss3():
    s = Song(160, 0, 96)
    # 0 intro: a bell, the beat behind a wall, then the door opens
    for b, v in ((0, 0), (2, -2), (4, 0), (6, -2)):
        toll(s, b * 4, 0, v)
    drone(s, 0, 28, 1.0)
    for i in range(16):
        s.kick(i, 1, 0, "doom", -5 + 4 * i / 16, 0.5, 0.010, 170 * 9 ** (i / 16))
    beat(s, 4, 3, [(0, 11, 0), (10, 1, 1), (11, 1, -2)], "doom")
    drums(s, 4, 3)
    choir(s, 12, DIES, 2, (-24, -24, -17), 0.0, 16)
    answer(s, 26, YAW, -3)
    s.put("crash", 16, crash(2.6, 9), -4)
    s.put("boom", 28, boom(), -5)
    s.put("crash", 28, crash(2.0, 8), -6)
    s.hush.append((28, 32))
    speak(s, 28, "I am the night cleaner.")
    # 8 build
    build(s, 8, 8, "Obstacle detected.", [(0, DIES, 2), (16, SOLVET, 1.5)], (2, 2, 4, 4, 8, 8), speed=1.0)
    # 16 the first drop: one note in the floor, the chant above it in three hits per syllable
    floor = [(0, 14, 0), (14, 1, 1), (15, 1, -2), (16, 14, 0), (30, 1, 1), (31, 1, -1)]
    beat(s, 16, 8, floor, "doom", {3: PUSH, 7: TURN})
    drums(s, 16, 8)
    sing(s, 16, three(DIES[:7]), DARK, 0, 41)
    sing(s, 20, three(SOLVET[:7]), DARK, 0, 42)
    for b in (19, 23):
        answer(s, b * 4 + 2, YAW if b == 19 else REE, 0, b)
    power(s, 16, floor, -1)
    # 24 the floor starts to move: the kicks take over the tune
    ev = chain((tune(DIES, 2), 16), (tune(SOLVET, 2), 16))
    beat(s, 24, 8, ev, "doom", {3: HALF, 7: ROLL}, {7})
    drums(s, 24, 8, 2)
    sing(s, 24, three(DIES), FULL, 0, 43)
    sing(s, 24, three(DIES), DARK, -5, 44, 7)
    sing(s, 28, three(SOLVET), FULL, 0, 45)
    sing(s, 28, three(SOLVET), DARK, -5, 46, 7)
    power(s, 24, ev, 0)
    choir(s, 24 * 4, DIES, 2, (-24, -12, -5), 0.45, 18, -3, "choir")
    choir(s, 28 * 4, SOLVET, 2, (-24, -12, -5), 0.45, 18, -2, "choir")
    for b in (16, 20, 24, 28):
        toll(s, b * 4, 0, -2 if b % 8 else 0)
        if b % 8 == 0:
            s.put("crash", b * 4, crash(2.6, b))
    # 32 and 88: the long quiet part, the loop lies between the two
    for b in (32, 88):
        vigil(s, b)
    # 40 build
    build(s, 40, 8, "Dust to dust.", [(0, TESTE, 2), (16, DIES, 1.5)], (2, 2, 4, 4, 8, 8), speed=0.86, late=0.5)
    # 48 the second drop: nothing but the kicks, and they sing
    two = lambda x, y: chain((tune(x, 1), 8), (tune(y, 1), 8))
    for i, (x, y) in enumerate(((DIES, SOLVET), (DIES, TESTE), (DIES, SOLVET), (DIES, TESTE))):
        b, ev = 48 + 4 * i, two(x, y)
        beat(s, b, 4, ev, "raw", {1: PUSH, 3: (HALF, TURN, TRIP, ROLL)[i]}, {3} if i > 1 else None)
        if i == 0:
            for q in (0, 8):
                answer(s, b * 4 + q, TEETH, 0, 11 + q)
        if i:
            sing(s, b, ev, (DARK, DARK, FULL, HIGH)[i], -1 if i < 3 else 0, 50 + i, glide=0.020)
        if i > 1:
            sing(s, b, ev, DARK, -6, 60 + i, 7, glide=0.020)
            if i == 2:
                run(s, b * 4, above(ev, 16), 0.25, -3, 70 + i)
        if i == 3:
            choir(s, b * 4, x, 1, (-24, -12, -5, 0), 0.6, 20, 0, "choir", 6, 2.0)
            choir(s, b * 4 + 8, y, 1, (-24, -12, -5, 0), 0.6, 20, 0, "choir", 6, 2.0)
        power(s, b, ev, -3 if i < 2 else -1)
    drums(s, 48, 8)
    drums(s, 56, 8, 2)
    for b in (48, 56):
        s.put("crash", b * 4, crash(2.6, b))
        toll(s, b * 4, 0, 0)
    # 64 short pause, 68 short build
    pause(s, 64, "Please clean the sensors.")
    build(s, 68, 4, "Removing obstacle.", [(0, DIES, 1.5)], (4, 4, 4, 8, 8, 8), stutter=True)
    # 72 the mass: monks, organ, saw and kicks, all the same tune
    ev = chain((tune(DIES, 2), 16), (tune(SOLVET, 2), 16))
    beat(s, 72, 8, ev, "doom", {3: HALF, 7: TRIP})
    drums(s, 72, 8, 2)
    for b, syl, sd in ((72, DIES, 81), (76, SOLVET, 82)):
        choir(s, b * 4, syl, 2, (-24, -17, -12, -5, 0), 0.5, 24, 3, "choir", 7, 1.0)
        stalls(s, b, syl, 2, 0)
        sing(s, b, tune(syl, 2), DARK, -6, sd, glide=0.030)
        toll(s, b * 4, 0, 0)
    power(s, 72, ev, -2)
    # 80 and once more at double speed, with the runs on top
    for i, (x, y) in enumerate(((DIES, SOLVET), (DIES, TESTE))):
        b, ev = 80 + 4 * i, two(x, y)
        beat(s, b, 4, ev, ("saw", "raw")[i], {1: HALF, 3: (TRIP, ROLL)[i]} if i == 0 else {0: EIGHT, 1: EIGHT, 2: EIGHT, 3: ROLL}, {3})
        sing(s, b, ev, HIGH, 0, 90 + i, glide=0.020)
        if i:
            sing(s, b, ev, DARK, -6, 92 + i, 7, glide=0.020)
        run(s, b * 4, above(ev, 16), 0.25, -5 if i else -2, 94 + i)
        for q, syl in ((0, x), (8, y)):
            choir(s, b * 4 + q, syl, 1, (-24, -12, -5, 0), 0.6, 20, 0 if i else -4, "choir", 6, 2.0)
            if i:
                stalls(s, b + q // 4, syl, 1, -2)
        power(s, b, ev, -1)
    drums(s, 80, 8, 3)
    toll(s, 320, 0, 0)
    for b in (72, 80):
        s.put("crash", b * 4, crash(2.6, b))
    s.sections = [[1, "intro"], [9, "build"], [17, "drop"], [33, "break"], [41, "build"], [49, "drop"], [65, "break"], [69, "build"], [73, "drop"], [89, "break"]]
    s.loop = 41
    return s


def above(ev, beats, pedal=7):
    """The chant as Bach would have fingered it: one note that never changes, and in the gaps between the kicks the tune."""
    out = []
    for i in range(int(beats * 4)):
        q = at(ev, i / 4) + 12
        out.append(pedal if i % 2 == 0 else (q if i % 8 != 5 else {3: 5, 2: 3, 0: 2, -2: 0, 5: 7, -5: -2}[q - 12] + 12))
    return out


# --- 200 beats a minute ------------------------------------------------------------------------------------------------------------------------

def toccata(s, b):
    """The most famous organ in the world, in the wrong place. He has something to say in the rests."""
    s.put("boom", b * 4, boom(2.0, 150, 32), 0)
    s.put("crash", b * 4, crash(3.0, 7), -2)
    s.put("rise", b * 4, ends(motor(8 * s.P, 430, 13, 0.6, 9), 5, 700), -2)
    two = lambda t, d, q, v=118: (t, d, (q, q - 12), v)
    ev = [two(0, 0.30, 7), two(0.30, 0.30, 5), two(0.60, 4.2, 7), two(5, 0.5, 5), two(5.5, 0.5, 3), two(6, 0.5, 2), two(6.5, 0.5, 0), two(7, 1.0, -1), two(8, 2.6, 0),
          two(16, 0.30, -5), two(16.30, 0.30, -7), two(16.60, 2.7, -5), two(19.5, 0.75, -10), two(20.25, 0.75, -9), two(21, 0.75, -13), two(21.75, 1.6, -12)]
    ev += [(24, 7.9, (-36, -24), 110)] + [(24.75 + 0.75 * i, 7.15 - 0.75 * i, q, 110) for i, q in enumerate((-13, -10, -7, -4, -1, 2, 5))]
    organ(s, b * 4, ev, 0, 1.8)
    speak(s, b * 4 + 11.3, "Help. I am stuck.", db=-1.5)
    m = int(7.8 * s.P * SR)
    x = loud(played(47, [(i / 6, 0.2, -36, int(30 + 70 * i / 48)) for i in range(48)], s.bpm, 0.1))[:m]
    s.put("drum", b * 4 + 24, x * (np.linspace(0.05, 0.6, len(x)) ** 1.5)[:, None], 0)
    breath(s, (b + 7) * 4, 4, -7)


def boss3_fast():
    s = Song(200, 0, 80)
    # the file starts with the same build that it ends with, and jumps from there back to the first drop
    for b in (0, 76):
        build(s, b, 4, "Maximum suction.", [(0, DIES, 1.5)], (4, 4, 8, 8), speed=1.08)

    def go(b, ev, kind="french", fills=None, climb=None, thick=2, bars=4):
        beat(s, b, bars, ev, kind, fills, climb, kind != "saw")
        drums(s, b, bars, thick)
        power(s, b, ev, -2)

    a2, b2 = tune(DIES, 2), tune(SOLVET, 2)
    aa = chain((tune(DIES, 1), 8), (tune(SOLVET, 1), 8))
    ac = chain((tune(DIES, 1), 8), (tune(TESTE, 1), 8))
    # 4 the chant in the kicks, and the runs above it
    go(4, a2, fills={3: HALF})
    run(s, 16, above(a2, 16), 0.25, 0, 81)
    sing(s, 4, a2, DARK, -3, 80, glide=0.020)
    go(8, b2, fills={3: TRIP})
    run(s, 32, above(b2, 16), 0.25, 0, 82)
    sing(s, 8, b2, DARK, -4, 83, glide=0.020)
    go(12, FALL_ROOTS, fills={3: HALF})
    run(s, 48, FALL, 1 / 3, 0, 84, accent=3)
    go(16, a2, fills={3: ROLL}, climb={3})
    run(s, 64, above(a2, 16), 0.25, -6, 85)
    sing(s, 16, a2, HIGH, 0, 86, glide=0.020)
    choir(s, 64, DIES, 2, (-24, -12, -5, 0), 0.5, 20, -1, "choir", 7, 1.0)
    # 20 the toccata, 28 the part of it that climbs
    toccata(s, 20)
    build(s, 28, 4, "You are dust.", [], (4, 4, 8, 8), seq=CLIMB, late=0.25)
    # 32 the fugue
    fugue = chain((SUBJECT_ROOTS, 8), (tune(DIES, 1), 8))
    go(32, fugue, fills={1: PUSH, 3: HALF})
    run(s, 128, SUBJECT + above(tune(DIES, 1), 8), 0.25, 0, 87)
    go(36, STAIRS_ROOTS, fills={3: TRIP})
    run(s, 144, STAIRS, 0.25, 0, 88)
    go(40, FALL_ROOTS, fills={1: HALF, 3: HALF}, thick=3)
    run(s, 160, FALL, 1 / 3, 0, 89, accent=3)
    sing(s, 40, [(t, d * 0.96, q) for t, d, q in FALL_ROOTS], DARK, -3, 90, glide=0.030)
    go(44, a2, fills={3: ROLL}, climb={3}, thick=3)
    run(s, 176, above(a2, 16), 0.25, -6, 91)
    sing(s, 44, a2, HIGH, 0, 92, glide=0.020)
    choir(s, 176, DIES, 2, (-24, -12, -5, 0), 0.5, 20, 0, "choir", 7, 1.0)
    # 48 a pause in which the buzzer tries the toccata, 52 the last build, two semitones higher
    pause(s, 48, "Please empty the bin.", [(0, 0.25, 7), (0.25, 0.25, 5), (0.5, 1.5, 7), (2.25, 0.25, 5), (2.5, 0.25, 3), (2.75, 0.25, 2), (3, 0.25, 0), (3.25, 0.5, -1), (3.75, 1.2, 0)])
    s.key = 2
    build(s, 52, 4, "You will be collected.", [], (4, 4, 8, 8), crowd=True)
    # 56 the hardest thing in the game: they shout, he answers
    crowd = lambda b, syl, v=0: choir(s, b * 4, syl, 1, (-24, -12, -5, 0), 0.75, 28, v, "choir", 9, 2.0)
    d1, s1, t1 = tune(DIES, 1), tune(SOLVET, 1), tune(TESTE, 1)
    go(56, d1, "hell", {1: PUSH}, thick=3, bars=2)
    crowd(56, DIES)
    sing(s, 56, d1, FULL, -2, 93, glide=0.020)
    go(58, s1, "saw", {1: HALF}, thick=3, bars=2)
    run(s, 232, above(s1, 8), 0.25, 0, 94)
    go(60, d1, "hell", {1: PUSH}, thick=3, bars=2)
    crowd(60, DIES)
    sing(s, 60, d1, FULL, -2, 95, glide=0.020)
    go(62, t1, "saw", {1: TRIPS}, {1}, thick=3, bars=2)
    run(s, 248, above(t1, 8), 0.25, 0, 96)
    go(64, a2, "hell", {0: EIGHT, 1: EIGHT, 2: EIGHT, 3: ROLL}, {3}, thick=3)
    choir(s, 256, DIES, 2, (-24, -17, -12, -5, 0), 0.6, 28, 1, "choir", 9, 1.0)
    stalls(s, 64, DIES, 2, 0)
    sing(s, 64, a2, HIGH, 0, 97, glide=0.020)
    go(68, d1, "saw", {1: TRIP}, thick=3, bars=2)
    crowd(68, DIES, 1)
    go(70, s1, "saw", {0: TRIPS, 1: ROLL}, {1}, thick=3, bars=2)
    crowd(70, SOLVET, 1)
    sing(s, 68, aa, HIGH, 0, 99, glide=0.020)
    run(s, 272, above(aa, 16), 0.25, -4, 100)
    s.put("hoover", 224, hoover([(t, d * 0.9, h) for t, d, h in notes(s, chain((aa, 16), (ac, 16)), 3)], s.P, 5.0, 101, 9.0))
    s.put("hoover", 272, hoover([(t, d * 0.9, h) for t, d, h in notes(s, aa, 3)], s.P, 5.0, 102, 9.0))
    s.key = 0
    pause(s, 72, "Cleaning interrupted.")
    for b in (4, 12, 32, 40, 56, 64):
        s.put("crash", b * 4, crash(2.2, b))
        toll(s, b * 4, 2 if b in (56, 64) else 0, 0)
    s.sections = [[1, "build"], [5, "drop"], [21, "break"], [29, "build"], [33, "drop"], [49, "break"], [53, "build"], [57, "drop"], [73, "break"], [77, "build"]]
    s.loop = 5
    s.kicks.append((s.bars * 4, 1.0))                         # the first kick after the jump
    return s


# --- the mix -----------------------------------------------------------------------------------------------------------------------------------
# loudness of each layer (LUFS while it plays), how far the kicks push it down (dB, hold s, back s), room (seconds, dB), echo (dB)
MIX = {
    "kick": (-9.0, None, None, None), "lead": (-12.5, (14, 0.040, 0.10), (1.7, -13), -18), "run": (-12.0, (12, 0.030, 0.045), (1.5, -13), -20), "wall": (-18.0, (16, 0.055, 0.17), (1.7, -14), None),
    "screech": (-14.0, (11, 0.030, 0.07), (1.9, -12), -15), "hoover": (-17.0, (13, 0.040, 0.12), (1.7, -15), None), "choir": (-14.0, (13, 0.040, 0.10), (2.4, -8), None),
    "stalls": (-17.0, (14, 0.040, 0.13), (2.6, -9), None), "bell": (-21.5, (8, 0.030, 0.12), (4.5, -8), None), "monks": (-21.5, (6, 0.03, 0.12), (4.4, -6), None),
    "organ": (-18.5, None, (3.6, -7), None), "pedal": (-28.0, None, (3.6, -9), None), "strings": (-22.0, (6, 0.03, 0.12), (2.4, -9), None), "drum": (-22.0, None, (2.4, -9), None),
    "hats": (-23.0, (4, 0.02, 0.05), None, None), "claps": (-22.0, None, (1.7, -14), None), "snare": (-14.0, None, (1.7, -14), None), "crash": (-24.0, (6, 0.03, 0.12), None, None),
    "boom": (-20.0, None, (1.7, -16), None), "rise": (-18.0, (6, 0.03, 0.12), None, None), "voice": (-17.0, None, (0.7, -21), None), "beeps": (-22.0, None, (3.6, -8), -14)}


def layers(s):
    """Every layer at its place in the mix."""
    import music_lab as lab
    out = {}
    for name, x in s.bus.items():
        lv, duck, wet, rep = MIX[name]
        x = x * np.float32(g(lv - lab.lufs(x)[0]))
        y = x
        if rep is not None:
            y = y + echo(x, 0.75 * s.P) * np.float32(g(rep))
        if wet:
            big = wet[0] > 3
            y = y + hall(x, wet[0], 0.035 if big else 0.015, 150 if big else 350, 4500 if big else 8000) * np.float32(g(wet[1]))
        if duck:
            y = y * s.duck(*duck)
        if name not in ("voice", "kick", "boom"):
            y = y * s.silence()
        out[name] = y.astype(np.float32)
    return out


SONGS = {"boss3": boss3, "boss3_fast": boss3_fast}


def main():
    import soundfile as sf
    sys.stdout.reconfigure(encoding="utf-8")
    id, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    s = SONGS[id]()
    parts = layers(s)
    for name in [a for a in sys.argv[3:] if a in parts]:
        sf.write(os.path.join(out, "%s_%s.wav" % (id, name)), parts[name][: s.n], SR, subtype="FLOAT")
    mix = sum(parts.values())[: s.n]
    sf.write(os.path.join(out, id + ".wav"), mix, SR, subtype="FLOAT")
    print(id, "%.1f s" % (len(mix) / SR), "peak %.1f dB" % dsp.peak_db(mix), s.sections)


if __name__ == "__main__":
    main()
