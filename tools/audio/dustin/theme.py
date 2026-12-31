"""The theme of Dustin and everything that is derived from it, as data. Written in A minor; every function takes a transposition.

One rhythm (quarter, two eighths, half: TAKE out the TRASH) and one movement (the note, the one above, the one below, the note again: he turns on
the spot). Four bars climb over i VI iv V, four bars fall over i VI bII V, and the last note is the leading note, so that it has to go round again.
Times are in beats of the written bar (4 per bar)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import midi  # noqa: E402


def n(s):
    """"A4 Bb4" -> [69, 70]; "-" is a rest"""
    return [None if q == "-" else midi(q) for q in s.split()]


CHORDS = ["Am", "F", "Dm", "E", "Am", "F", "Bb", "E7"]
ROOT = [midi(q) for q in ("A1", "F1", "D2", "E1", "A1", "F1", "Bb1", "E1")]               # where a kick has weight
RH = [(0, 1), (1, 0.5), (1.5, 0.5), (2, 2)]                                                 # TAKE out the TRASH
RH6 = [(0, 1), (1, 0.5), (1.5, 0.5), (2, 1), (3, 0.5), (3.5, 0.5)]

MEL = [n("A4 Bb4 G#4 A4"), n("C5 D5 B4 C5"), n("F5 G5 E5 F5"), n("E5 F5 D5 E5 F5 G#5"), n("A5 G5 F5 E5"), n("F5 E5 D5 C5"), n("D5 C5 Bb4 F5"), n("E5 D5 B4 G#4")]
WORDS = ["pul vis me us", "ve ni ad me", "ni hil ma net", "om ni a hau ri o", "cla ma cla ma", "ne mo ve nit", "to tus me us", "mun da bo te"]

# four voices that carry it, note against note where the melody moves, held where it rests
ALTO = [n("E4 F4 E4 E4"), n("A4 A4 G4 A4"), n("A4 Bb4 A4 A4"), n("G#4 A4 G#4 B4 D5 D5"), n("E5 E5 D5 C5"), n("C5 C5 Bb4 A4"), n("Bb4 A4 G4 D5"), n("B4 B4 G#4 E4")]
TENOR = [n("C4 D4 B3 C4"), n("F4 F4 D4 F4"), n("D4 D4 C#4 D4"), n("B3 C4 B3 E4 G#4 B4"), n("C5 C5 A4 A4"), n("A4 A4 F4 F4"), n("F4 F4 D4 Bb4"), n("G#4 G#4 E4 D4")]
BASSV = [n("A3 A3 E3 A3"), n("F3 F3 G3 F3"), n("D3 D3 A3 D3"), n("E3 E3 E3 G#3 B3 E3"), n("A3 C4 D4 A3"), n("F3 G3 Bb3 F3"), n("Bb3 F3 G3 Bb2"), n("E3 E3 E3 E3")]

# violins above it: moves while the theme rests, falls while the theme climbs. (beat, length, note)
_c = ["- - - - E6 D6 C6 B5", "A5 . . . C6 Bb5 A5 G5", "A5 . . . D6 C6 Bb5 A5", "G#5 . . . B5 C6 D6 E6", "E6 . . . C6 D6 E6 C6", "A5 . . . A5 Bb5 C6 A5", "Bb5 . . . D6 C6 Bb5 A5", "G#5 . . . B5 A5 G#5 F5"]


def _parse(row):
    out = []
    for i, q in enumerate(row.split()):
        if q == ".":
            out[-1][1] += 0.5
        elif q != "-":
            out.append([i * 0.5, 0.5, midi(q)])
    return [tuple(q) for q in out]


COUNTER = [_parse(r) for r in _c]
# horns and cellos: long notes, half steps where the harmony allows it
HORN = [[(0, 4, midi("C4"))], [(0, 2, midi("C4")), (2, 2, midi("A3"))], [(0, 2, midi("A3")), (2, 2, midi("D4"))], [(0, 2, midi("D4")), (2, 1, midi("C4")), (3, 1, midi("B3"))],
        [(0, 2, midi("C4")), (2, 2, midi("E4"))], [(0, 2, midi("F4")), (2, 2, midi("C4"))], [(0, 2, midi("D4")), (2, 2, midi("F4"))], [(0, 2, midi("E4")), (2, 2, midi("D4"))]]

TONES = {"Am": [9, 0, 4], "F": [5, 9, 0], "Dm": [2, 5, 9], "E": [4, 8, 11], "Bb": [10, 2, 5], "E7": [4, 8, 11, 2]}
SCALE = {"Am": [9, 11, 0, 2, 4, 5, 8], "F": [5, 7, 9, 10, 0, 2, 4], "Dm": [2, 4, 5, 7, 9, 10, 1], "E": [4, 5, 8, 9, 11, 0, 2], "Bb": [10, 0, 2, 4, 5, 7, 9], "E7": [4, 5, 8, 9, 11, 2]}


def tone(ch, k, lo):
    """k-th chord tone counted upwards from the first one at or above lo."""
    t = sorted(TONES[ch])
    m = [q for q in range(lo, lo + 60) if q % 12 in t]
    return m[k] if k >= 0 else [q for q in range(lo - 1, lo - 40, -1) if q % 12 in t][-k - 1]


def upper(ch, m):
    return next(q for q in range(m + 1, m + 5) if q % 12 in SCALE[ch])


def chord(i, lo=57, count=4):
    """Notes of bar i, close position from lo upwards."""
    return [tone(CHORDS[i], k, lo) for k in range(count)]


def figure(i, lo=69, kind=0):
    """Sixteen running notes for bar i: they turn on the spot like the theme does."""
    c = CHORDS[i]
    a, b, d, e, f = (tone(c, k, lo) for k in range(5))
    if kind == 0:                                  # turn, then climb and come back
        return [a, upper(c, a), a - 1, a, b, a, b, d, e, d, b, d, e, upper(c, e), e - 1, e]
    if kind == 1:                                  # broken chord with a pedal
        return [a, d, b, d, a, e, b, e, a, f, d, f, a, e, d, b]
    if kind == 2:                                  # falling
        return [f, e, d, b, e, d, b, a, d, b, a, tone(c, -1, lo), b, a, tone(c, -1, lo), a]
    return [a, b, d, e, d, b, a, b, d, e, f, e, d, b, a, a - 1]


def melody(bars=range(8), stretch=1, up=0, legato=0.96):
    """[(midi, start beat, length in beats, bar)] with every beat counted `stretch` times."""
    out = []
    for k, i in enumerate(bars):
        r = RH6 if len(MEL[i]) == 6 else RH
        for (b, l), m in zip(r, MEL[i]):
            out.append((m + up, (k * 4 + b) * stretch, l * stretch * legato, i))
    return out


def voice(table, bars=range(8), stretch=1, up=0, legato=0.96):
    out = []
    for k, i in enumerate(bars):
        r = RH6 if len(table[i]) == 6 else RH
        for (b, l), m in zip(r, table[i]):
            out.append((m + up, (k * 4 + b) * stretch, l * stretch * legato, i))
    return out


def longline(table, bars=range(8), stretch=1, up=0, legato=0.96):
    return [(m + up, (k * 4 + b) * stretch, l * stretch * legato, i) for k, i in enumerate(bars) for b, l, m in table[i]]


if __name__ == "__main__":
    from core import spell
    bad = 0
    V4 = [MEL, ALTO, TENOR, BASSV]
    names = "SATB"
    prev = None
    for i in range(8):
        assert len({len(v[i]) for v in V4}) == 1, i
        assert len(WORDS[i].split()) == len(MEL[i]), i
        for k in range(len(MEL[i])):
            now = [v[i][k] for v in V4]
            strong = k in (0, 3) or (len(MEL[i]) == 6 and k == 3)
            out = [names[q] for q in range(4) if now[q] % 12 not in TONES[CHORDS[i]]]
            if strong and out:
                print("bar %d note %d: not in %s: %s %s" % (i + 1, k + 1, CHORDS[i], out, [spell(q) for q in now]))
                bad += 1
            if any(now[q] < now[q + 1] for q in range(3)):
                print("bar %d note %d: voices cross %s" % (i + 1, k + 1, [spell(q) for q in now]))
                bad += 1
            if prev:
                for a in range(4):
                    for b in range(a + 1, 4):
                        if now[a] != prev[a] and now[b] != prev[b] and (now[a] - now[b]) % 12 in (0, 7) and (prev[a] - prev[b]) % 12 == (now[a] - now[b]) % 12:
                            print("bar %d note %d: parallel %s in %s%s  %s -> %s" % (i + 1, k + 1, {0: "octaves", 7: "fifths"}[(now[a] - now[b]) % 12], names[a], names[b], [spell(q) for q in prev], [spell(q) for q in now]))
                            bad += 1
            prev = now
    for i in range(8):
        print(CHORDS[i], " mel", [spell(q) for q in MEL[i]], " fig", " ".join(spell(q) for q in figure(i)))
        for b, l, m in COUNTER[i]:
            if b in (0, 2) and m % 12 not in TONES[CHORDS[i]]:
                print("   counter not in chord:", b, spell(m))
    print("problems:", bad)
