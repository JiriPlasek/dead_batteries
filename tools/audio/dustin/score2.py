"""The score, second half: how he gets up, the first drop, the bridge, the spin-up, the finale and the end. Same rules as score.py, whose helpers it uses."""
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
from core import SR, ease, ends, eq, fit, g, glide, hz, keep, lay, midi, noise, norm, rng, spread, stereo, sweep, tape  # noqa: E402
from kicks import kick  # noqa: E402
from score import (CHOIR, KEEP_MOUTH, MEN, Part, air, big_lead, boom, broken, chant, dread, fall, fill, ghost, groove, him, impact, order, raw_lead, rise, runs_down, spin, sung, throw, ticks, toybox, vowels, word)  # noqa: E402

S = leads.scream


def says(p, bar, beat, name, text, d=0.0, ch="voice", how="alone", ahead=0.0, **k):
    """One line of his, written down with its time."""
    x = him(name, **k)
    p.put(ch, bar, beat, x, d, ahead=ahead)
    p.s.said.append((p.t0 + p.t(bar, beat) - ahead, text, "Dustin", how))
    return len(x) / SR


# --- sounds of this half ----------------------------------------------------------------------------------------------------------------

def piezo(notes, sec):
    """The buzzer that every such machine has. notes: (midi, velocity, s, s)"""
    def make():
        n = int(sec * SR)
        x = np.zeros(n)
        for m, v, a, l in notes:
            i, k = int(a * SR), int(l * SR)
            u = np.arange(k) / SR
            s = sum(np.sin(2 * np.pi * hz(m) * j * u) / j for j in range(1, 40, 2) if hz(m) * j < 15000)
            s = ends(s, 1, 6)[: n - i]
            x[i: i + len(s)] += s * v / 127
        return norm(eq(x, ("hp", 800, 2), ("bell", 2600, 10, 3.0), ("bell", 4200, 8, 4.0), ("lp", 8000, 2)))
    return keep("piezo", (1, [tuple(round(float(q), 4) for q in w) for w in notes], sec), make).astype(np.float64)


def behind(hits, sec, wall, level, rt=2.8, seed=21, hall=((0, 1.6),)):
    """Kicks behind a door that opens. hits: [(s, sound)], wall: [(s, Hz)], level: [(s, dB)], hall: [(s, share of the room)]: the wider the door, the less of it."""
    n = int(sec * SR)
    x = np.zeros(n)
    for t, k in hits:
        i = int(t * SR)
        m = min(len(k), n - i)
        if m > 0:
            x[i: i + m] += k[:m]
    tt = np.arange(n) / SR
    f = np.exp(np.interp(tt, [a for a, _ in wall], [np.log(b) for _, b in wall]))
    y = sweep(sweep(x, f, 0.7, "lp"), f * 1.2, 0.6, "lp")
    w = core.reverb(y, rt=rt, pre=0.03, lo=45.0, hi=1500.0, damp=0.3, seed=seed, bass=1.4, build=0.08)
    w = w * np.interp(tt, [a for a, _ in hall], [b for _, b in hall])[:, None]
    return (stereo(y) + w) * g(np.interp(tt, [a for a, _ in level], [b for _, b in level]))[:, None]


def idle(sec, speed=0.55, top=1100.0, turn=0.11, seed=3):
    """The motor in no hurry, wandering from side to side."""
    D.uses("retro_vac3")

    def make():
        x = D.rec("retro_vac3", 3.0, 9.0)
        n = int(sec * SR)
        p = np.cumsum(speed * (1 + 0.03 * np.sin(2 * np.pi * 0.23 * np.arange(n) / SR) + 0.012 * np.sin(2 * np.pi * 5.1 * np.arange(n) / SR)))
        k = len(x) - 6000
        m = p % (2 * k)
        y = core.read(x, np.where(m < k, m, 2 * k - m) + 10)                                                   # there and back, so that no seam is heard
        y = core.mono(eq(y, ("hp", 45, 2), ("lp", top, 2), ("bell", 220, 4, 0.8)))
        th = (0.75 * np.sin(2 * np.pi * turn * np.arange(n) / SR + seed) + 1) * np.pi / 4
        return norm(np.stack([y * np.cos(th), y * np.sin(th)], axis=1))
    return keep("idle", (2, sec, speed, top, turn, seed), make).astype(np.float64)


def walks(sec, turns=2.0, seed=1, speed=0.7):
    """Something large on wheels goes round you: louder and brighter in front, duller behind, and it bends a little in pitch as it passes."""
    D.uses("retro_vac3", "gear_seq45")

    def make():
        n = int(sec * SR)
        t = np.arange(n) / SR
        a = 2 * np.pi * turns * (t / sec) ** 1.15 + 0.6
        front = 0.5 + 0.5 * np.cos(a)                                                                          # 1 in front, 0 behind
        x = D.rec("retro_vac3", 3.0, 9.0)
        v = speed * (1 + 0.035 * np.sin(a))
        k = len(x) - 6000
        m = np.cumsum(v) % (2 * k)
        y = core.mono(core.read(x, np.where(m < k, m, 2 * k - m) + 10))
        z = D.rec("gear_seq45", 0.3, 3.2)
        zz = core.mono(np.concatenate([z] * int(sec / 2.9 + 2)))[:n]
        y = y / core.rms(y) + 0.5 * zz / core.rms(zz)
        y = sweep(y, 500 * (6500 / 500) ** front, 0.6, "lp") * (0.45 + 0.55 * front)
        y = eq(y, ("hp", 55, 2))
        q = np.sin(a)
        th = (0.95 * q + 1) * np.pi / 4
        return norm(ends(np.stack([y * np.cos(th), y * np.sin(th)], axis=1), 300, 160))
    return keep("walks", (2, sec, turns, seed, speed), make).astype(np.float64)


def roll(p, bar, bars, d0=-14.0, d1=0.0, steps=(1.0, 0.5, 0.25, 0.125), at=(0.30, 0.62, 0.90), up=7.0, claps=True):
    """A snare that hurries, over `bars` bars."""
    n = 0
    for k in range(int(bars * 4 * 8)):
        q = k / 8.0
        u = q / (bars * 4)
        st = steps[sum(u >= a for a in at)]
        if abs(q / st - round(q / st)) > 1e-6:
            continue
        acc = 0 if abs(q % 1) < 1e-6 else -3.0 if abs(q % 0.5) < 1e-6 else -6
        p.put("snare", bar, q, D.snare(n % 5, round(up * u ** 1.6, 1)), d0 + (d1 - d0) * u ** 0.8 + acc + p.r.normal(0, 0.5), 0.12 * (-1) ** n)
        if claps and abs(q % 1) < 1e-6 and u > 0.15:
            p.put("clap", bar, q, D.clap(n % 4), d0 * 0.55 + 7 * u)
        n += 1


# steps of the acid line: note, accent, slide. One octave and a bit around A2
_ = None
ACID = [[(45, 1, 0), (45, 0, 0), (46, 0, 1), (45, 0, 0), (57, 1, 0), (45, 0, 0), (44, 0, 1), (45, 0, 0), (45, 1, 0), (57, 0, 0), (46, 0, 1), (45, 0, 0), (52, 1, 0), (53, 0, 1), (52, 0, 0), (44, 0, 1)],
        [(45, 1, 0), _, (45, 0, 0), (48, 0, 1), (47, 1, 0), (45, 0, 0), _, (45, 0, 0), (57, 1, 0), (56, 0, 1), (57, 0, 0), (45, 0, 0), (48, 1, 0), (47, 0, 1), (45, 0, 0), (44, 0, 1)],
        [(45, 1, 0), (53, 0, 1), (52, 0, 0), (45, 0, 0), (46, 1, 0), (45, 0, 0), (57, 0, 0), (45, 0, 1), (44, 1, 0), (45, 0, 0), _, (56, 0, 0), (57, 1, 0), (45, 0, 1), (46, 0, 0), (45, 0, 0)],
        [(52, 1, 0), (52, 0, 0), (53, 0, 1), (52, 0, 0), (64, 1, 0), (52, 0, 0), (51, 0, 1), (52, 0, 0), (50, 1, 0), (53, 0, 1), (52, 0, 0), (50, 0, 0), (47, 1, 0), (50, 0, 1), (47, 0, 0), (44, 0, 1)]]


def acid(p, bar, patterns, cut, d=0.0, bpm=160.0):
    """patterns: one number per bar, None: silent; cut: [(bar inside, semitones)]"""
    st = [None if s is None else (s[0] + p.up, s[1], s[2]) for k in patterns for s in (ACID[k] if k is not None else [None] * 16)]
    sec = p.t(bar + len(patterns)) - p.t(bar)
    p.whole("acid", pads.acid(st, p.b / 4, sec + 0.1, cut=[(p.t(bar + a) - p.t(bar), c) for a, c in cut], bpm=bpm), d, bar)


# --- the intro: 16 bars at 160 -----------------------------------------------------------------------------------------------------------------

def intro(song, bar=0, up=-2):
    p = Part(song, bar, 16, up)
    put, whole = p.put, p.whole
    whole("air", air(p.t(15)))
    # 1-4: a switch far away, a jingle (the head of the theme, on a buzzer), a friendly sentence, a motor that needs two attempts
    put("hit", 0, 0, impact(0, 4.5), -4)
    j = [(81, 3.0, 0.92, 0), (82, 4.0, 0.45, 0), (80, 4.5, 0.45, 0), (81, 5.0, 1.7, 0)]
    whole("bip", piezo([(m + 12, v, a, l) for m, v, a, l in p.notes(j, 110, hum=0)], p.t(2)))
    p.tune("buzzer", [(m + 12, a, l, i) for m, a, l, i in j])
    put("sys", 1, 3.1, V.product("sys_start"), 3)
    p.s.said.append((p.t0 + p.t(1, 3.1), "Cleaning started.", "product", "alone"))
    a = spin(1.1, 0.22, 0.62, 0.8)
    put("motor", 2, 2.6, ends(boxes.tapestop(a, 0.62, 0.42, 1.3), 5, 60), 2)
    put("motor", 3, 1.6, D.anvil(2, 0.7, 0.8), -10)
    put("motor", 3, 2.0, ends(spin(1.0, 0.22, 0.60, 0.7), 5, 250), 1)
    x = idle(round(p.t(10) - p.t(3, 3.2), 3))
    put("motor", 3, 3.2, x * np.minimum(1, np.arange(len(x)) / SR / 0.8)[:, None], -3)
    # 5-10: the box tries the theme at half speed and swallows the last note of every bar; something behind the door keeps time
    toy = []
    for k, (m, o, u) in enumerate(((69, 70, 68), (72, 74, 71), (77, 79, 76), (76, 77, 74), (81, 79, 77), (77, 76, 74))):
        toy += [(m, k * 4, 1.9, k), (o, k * 4 + 2, 0.95, k), (u, k * 4 + 3, 0.95, k)]
    toy = toy[:-2]                                                                               # and there he comes
    z = p.notes(toy, lambda a, i: 104 if a % 8 < 0.1 else 84, 4)
    whole("toy", toybox(z, p.t(10) - p.t(4) - 0.03, seed=5, wow=1.3), 0, 4)
    p.tune("music box, first try", toy, 4)
    whole("toyfx", ticks([p.t(q // 8, (q % 8) * 0.5) for q in range(32, 79) if q % 8 not in (2, 5)]), -12)
    men = {0: (60, 45), 1: (57, 41), 2: (57, 50), 3: (59, 40), 4: (60, 45), 5: (57, 41)}
    p.mouths("hum", vowels(p, [(k * 4, 3.95, dict(zip("TB", men[k]))) for k in range(6)], 4, "u", 0.6, n=5, seed=121, edge=-0.15, ring=1.0, air=0.55, dyn=[(0, -9), (p.t(10) - p.t(4), 0)]), 0, 4)
    hits = [(p.t(b, a), kick("techno", 33 + up, p.b - 0.004)) for b in range(5, 10) for a in range(4)]
    whole("kfar", behind(hits, p.t(10) + 1.2, [(0, 90), (p.t(5), 95), (p.t(10), 330)], [(0, -16), (p.t(5), -15), (p.t(10), -6)]))
    acid(p, 7, [0, 0, 1], [(0, -34), (3, -20)], -3)
    n2 = [(m, a, 11.9, 0) for m, a in ((45, 0), (46, 0))]
    x = samples.play("cellos_trem", p.notes(n2, 100, 7), p.t(10) - p.t(7), 180, 0.004, 8, double=2, attack=0.8, release=0.1)
    whole("dread", x * np.linspace(0.15, 1, len(x))[:, None] ** 1.5, 0, 7)
    x = samples.play("violins_trem", p.notes([(81, 0, 7.9, 0), (82, 0, 7.9, 0)], 100, 8), p.t(10) - p.t(8), 181, 0.004, 8, double=2, attack=0.8, release=0.1)
    whole("dread", x * np.linspace(0.05, 1, len(x))[:, None] ** 1.7, 0, 8)
    put("far", 6, 2.0, D.anvil(3, 0.6, 1.6, 3.0), -3, 0.6)
    put("far", 7, 3.0, D.anvil(5, 0.7, 1.6, 3.0), -4, -0.7)
    put("far", 4, 0, D.rec("z_bowed", 1.4, 8.0, 0.9), -9)
    put("far", 8, 0.0, choir.crowd("crowd", seed=41), 1, ahead=0.35)
    put("far", 9, 0.0, choir.crowd("crowd", seed=42), 3, ahead=0.35)
    # 11-12: everything stops. He introduces himself
    put("hit", 10, 0, stereo(boom(2.0, 90, float(hz(33 + up)))), -7)
    ghost(p, 10, 1.0, him("say_clean"), 0, 1.5)
    says(p, 10, 1.0, "say_clean", "I am Dustin. I clean.", 0)
    whole("motor2", idle(2.6, 0.42, 500.0, 0.2, 8), 0, 10)
    # 13-15: the door opens
    hits = [(p.t(b, a) - p.t(12), kick("techno", 33 + up, p.b - 0.004)) for b in range(12, 15) for a in range(4)]
    whole("kfar", behind(hits, p.t(15) - p.t(12), [(0, 260), (p.t(3) * 0.6, 1400), (p.t(3), 12000)], [(0, -4), (p.t(3), 4)], 1.0, hall=((0, 0.8), (p.t(3), 0.05))), 0, 12)
    acid(p, 12, [0, 1, 3], [(0, -20), (3, 10)], -7)
    roll(p, 12, 3, -13, 0)
    put("riser", 12, 0, rise(round(p.t(15) - p.t(12), 3), 240, 9500, 28, 1.7, 0.5, 2.3))
    put("riser", 12, 0, spin(round(p.t(15) - p.t(12), 3), 0.35, 2.0), -1)
    put("riser", 15, 0, D.rec("t_piercing", 0.2, 4.30), -6, ahead=4.10)
    for k in range(12):
        put("tomb", 12, k, D.tom(33 + up + (0 if k < 8 else 12), 0.45, k % 3), -9 + 0.6 * k)
    dread(p, 12, [((81, 82), 57, 45), ((82, 83), 58, 46), ((84, 85), 60, 44)], 19, 0)
    head = [(m + 12 * (k // 2), k * 2 + a * 0.5, l * 0.45, 0) for k in range(6) for (a, l), m in zip(Th.RH, Th.MEL[0])]            # the head of the theme, twice as fast, under a lid that lifts
    x = leads.hoover(p.notes([(m - 12, a, l, i) for m, a, l, i in head], 112, 12), p.t(15) - p.t(12))
    whole("hoover", sweep(x, glide(len(x), (0, 180), (0.6, 900), (1, 9000)), 0.9, "lp"), 0, 12)
    for bb, bt, d, sd in ((12, 0, -7, 43), (13, 0, -4, 44), (14, 0, -1, 45), (14, 2, 0, 46)):
        put("crowd", bb, bt, choir.crowd("crowd", seed=sd), d, ahead=0.35)
    # 16: nothing but the order
    order(p, 15, 0.5, ch="voice")
    for (a, l), dd in zip(Th.RH, (-4, -8, -8, -1)):
        put("tom", 15, a, D.tom(28 + up, 0.7, 1), dd)
        put("metal", 15, a, D.anvil(3, 0.62, 0.9), dd - 2)
    p.suck(16, 0, "hammer", 33, 1.0, -2)
    return p


# --- the first drop: 32 bars at 160 --------------------------------------------------------------------------------------------------------------

def drop1(song, bar, up=-2):
    p = Part(song, bar, 32, up)
    put, whole = p.put, p.whole
    b = p.b
    floor = []

    def T(bb, a, kind, m, l=1.0, d=0.0, low=True, **k):
        """a kick that the floor remembers"""
        p.kick(bb, a, kind, m, l, d, **k)
        if low:
            floor.append((p.t(bb, a), kick(kind, m + up, max(0.05, p.t(bb, a + l) - p.t(bb, a) - 0.004), **k) * g(d)))

    def rumble(a, e, m, seed):
        z, y = p.t(a), p.t(e)
        whole("rumble", kicks.rumble([(t - z, x) for t, x in floor if z - 1e-6 <= t < y - 1e-6], y - z, m + up, seed), 0, a)

    # ---- bars 1-8: the floor, the acid, and a hoover (what else) that plays the first half of the theme, one bar at a time; in between somebody answers
    put("hit", 0, 0, impact(0, 3.0, False), 0)
    put("crash", 0, 0, D.crash("big", 1, 3.5), 1)
    put("fx", 0, 0, fall(3.2, 9000, 160, 25), -2)
    for bb in range(8):
        for a in range(4):
            if bb == 3 and a == 3:
                T(3, 3, "techno", 33, 0.5)
                T(3, 3.5, "short", 33, 0.5, -1)
            elif bb == 7 and a >= 2:
                continue
            else:
                T(bb, a, "techno", 33)
        if bb in (1, 4, 5):
            T(bb, 3.75, "short", 33, 0.25, -5, low=False)
    for k in range(3):
        T(7, 2 + k / 3.0, "short", 33 + k, 1 / 3.0, -0.5)
    rumble(0, 7, 33, 5)
    rumble(7, 8, 33, 6)
    acid(p, 0, [0, None, 1, None, 0, None, 2, None], [(0, -12), (3.9, 0), (4, -6), (8, 9)])                      # it is silent where the hoover speaks
    ev = [(m - 12, a + bb * 4, l, i) for i, bb in enumerate((1, 3, 5, 7)) for m, a, l, _i in Th.melody([i], legato=0.9)]
    whole("hoover", leads.hoover(p.notes(ev, 116), p.t(8) + 0.2), 0, 0)
    p.tune("hoover, first half", ev)
    word(p, 0, 0, "say_clean", 0.25, [1.396, 1.396, None, 1.396, 1.633, 1.727, 1.82, None], None, 0)
    word(p, 2, 3, "say_clean", 0.25, [0.518, None, 0.518, 0.76], None, -1)
    put("scr", 2, 1, S("yoi", 57 + up, b * 1.9, ((0, 0), (0.55, 0), (1, 7)), 102, trem=(6, 14, 0.7)), -1)
    chant(p, "scr", 2, 3, [81, 82, 80, 81], 0.25, "eyow", 0, 101)
    word(p, 4, 2, "say_clean", 0.25, [1.633, None, 1.633, None, 1.633, 1.633, 1.633, 1.633], [0] * 4 + [0, 2, 4, 6], -1)
    put("scr", 4, 3, S("metal", 69 + up, b * 0.95, ((0, 0), (0.5, 0), (1, -12)), 103), -1)
    put("scr", 6, 0, S("eyow", 62 + up, b * 0.9, ((0, 5), (0.2, 0), (1, 0)), 104), 0)
    put("scr", 6, 1.5, S("eyow", 62 + up, b * 0.45, ((0, 5), (0.2, 0), (1, 0)), 105), -1)
    chant(p, "scr", 6, 2, [69, 70, 68, 69, 72, 74, 71, 72], 0.25, "metal", -1, 106)
    stab = lambda bb, times, i, v=112, l=0.2, lo=57: [(m, bb * 4 + a, l, i) for a in times for m in Th.chord(i, lo, 3)]  # noqa: E731
    whole("stab", pads.play("stab", p.notes(stab(4, (0.75, 1.5, 2.5), 0) + stab(6, (0.75, 2.75, 3.5), 2) + stab(5, (0.5, 1.5, 2.5, 3.5), 1, 90) + stab(7, (0.5, 1.5), 3, 100), 112, 0), p.t(8) + 0.5, cut=[(0, 2), (p.t(8), 16)], bpm=160.0), 0)
    x = choir.crowd("crowdhey", seed=141)
    for bb, bt, d in ((0, 0, 0), (4, 0, 0), (6, 3, -2)):
        put("crowd", bb, bt, x, d, ahead=0.35)
    groove(p, range(0, 4), "7.5.6.5.", claps=(), open_=True, metal=5)
    groove(p, range(4, 7), "8.578.67", claps=(1, 3), open_=True, metal=5)
    groove(p, [7], "8.578...", claps=(1,), open_=False, metal=3)
    put("riser", 6, 0, rise(round(p.t(7, 3) - p.t(6), 3), 400, 9000, 22, 2.0, 0.4, 1.5), -6)
    put("vox", 7, 3.0, him("say_w_clean"), 2, ahead=V.onset(him("say_w_clean")))
    throw(p, 7, 3.0, him("say_w_clean"), ahead=V.onset(him("say_w_clean")))
    for k in range(4):
        put("snare", 7, 3 + k * 0.25, D.snare(k, 2 + k), -5 + k, 0.15 * (-1) ** k)

    # ---- bars 9-16: the men come in. The theme at half speed, in octaves, over the kicks; stabs in threes against them; the bass begins to walk
    put("hit", 8, 0, impact(1, 2.6, False), -1)
    put("crash", 8, 0, D.crash("big", 2, 3.5), 0)
    put("fx", 8, 0, fall(2.6, 8000, 170, 26), -3)
    root = {0: 33, 1: 29, 2: 38, 3: 40}
    for bb in range(8, 16):
        i = (bb - 8) // 2
        for a in range(4):
            if bb == 11 and a == 3:
                T(bb, 3, "techno", root[i], 0.5)
                T(bb, 3.5, "techno", root[i] + 3, 0.5, -1)
            elif bb == 15 and a == 3:
                for k in range(4):
                    T(bb, 3 + k * 0.25, "short", root[i] + k, 0.25, -1)
            else:
                T(bb, a, "techno", root[i])
        if bb % 2 == 1 and bb < 15:
            T(bb, 2.75, "short", root[i], 0.25, -4, low=False)
    for i in range(4):
        rumble(8 + 2 * i, 10 + 2 * i, root[i], 7 + i)
    slow = Th.melody(range(4), 2, legato=0.97)
    for k, (ins, o, d) in enumerate((("trombone", -12, 0), ("horn", -12, -1), ("tuba", -24, -1))):
        whole("brass", samples.play(ins, p.notes([(m + o, a, l, i) for m, a, l, i in slow], 116, 8), p.t(8) + 0.6, 280 + k, 0.008, 6, double=2, attack=0.012, release=0.25), d, 8)
    x = sung(p, {"T2": (Th.MEL, -12), "B2": (Th.MEL, -24)}, range(4), 2, 8, 0.8, seed=101, balance={"T2": 1.0}, **MEN)
    p.mouths("chant", x, 0, 8)
    p.tune("horns and men", [(m - 12, a, l, i) for m, a, l, i in slow], 8)
    x = sung(p, {"S": Th.MEL, "A": Th.ALTO}, [2, 3], 2, 12, 0.8, seed=102, **CHOIR)
    p.mouths("chant", x, -5, 12)
    whole("pedal", samples.play("organ_pedal", p.notes([(r, i * 8, 7.9, i) for i in range(4) for r in (Th.ROOT[i] if Th.ROOT[i] > 28 else 40, (Th.ROOT[i] if Th.ROOT[i] > 28 else 40) + 12)], 110, 8), p.t(8) + 0.6, 151, release=0.3), 0, 8)
    whole("organ", samples.play("organ", p.notes([(m, i * 8, 7.9, i) for i in range(4) for m in Th.chord(i, 57, 3)], 104, 8), p.t(8) + 0.6, 152, release=0.3), 1.5, 8)
    three = (0, 0.75, 1.5, 2.0, 2.75, 3.5)
    sb = [(m, bb * 4 + a, 0.3 if a < 3 else 0.45, bb // 2) for bb in range(8) for a in three for m in Th.chord(bb // 2, 57, 3)]
    whole("stab", pads.play("stab", p.notes(sb, lambda a, i: 118 if abs(a % 4) < 0.01 or abs(a % 4 - 1.5) < 0.01 or abs(a % 4 - 2.75) < 0.01 else 92, 8), p.t(8) + 0.5, cut=[(0, -4), (p.t(4), 10), (p.t(8), 26)], bpm=160.0), 0, 8)
    acid(p, 12, [0, 1, 3, 3], [(0, -12), (4, 12)])
    for bb, m in ((8, 57), (10, 53), (12, 62), (14, 64)):
        put("bells", bb, 0, samples.play("bells", [(m + up, 118, 0.01, 4.0)], 5.0, 2, release=1.5), 6)
    put("vox", 9, 3.0, him("say_w_dustin"), -1, ahead=V.onset(him("say_w_dustin")))
    word(p, 11, 2, "say_w_take", 0.25, [0.0, None, 0.0, 0.0, None, 0.0, 0.0, 0.0], None, -2)
    put("scr2", 13, 2.0, S("yoi", 62 + up, b * 1.8, ((0, -5), (0.3, 0), (1, 5)), 111, 15.0), 0)
    put("scr2", 15, 0, S("eyow", 76 + up, b * 0.95, ((0, -3), (0.2, 0), (1, 0)), 112), 0)
    chant(p, "scr2", 15, 1, [76, 77, 74, 76, 77, None, 80, None], 0.25, "beep", 0, 113)
    groove(p, range(8, 12), "8.6.8.6.", ride=True, metal=7)
    groove(p, range(12, 15), "96879687", ride=True, metal=7)
    groove(p, [15], "968796..", claps=(1,), open_=True, ride=False)
    for bb, w, d in ((8, "crowd", 1), (12, "crowd", 1), (14, "crowdhey", 0), (15, "crowdhey", 1)):
        put("crowd", bb, 0, choir.crowd(w, seed=150 + bb), d, ahead=0.35)
    put("riser", 14, 0, rise(round(p.t(16) - p.t(14), 3), 300, 9500, 23, 1.8, 0.5, 2.0), -2)
    roll(p, 14, 2, -13, -3, (1.0, 0.5, 0.25, 0.25), claps=False)
    put("crash", 12, 0, D.crash("big", 1, 3.0), -3)

    # ---- bars 17-20: everybody expects the floor to come back. It does not: one hit, "Hold still.", something limps round the room, "Nobody comes."
    p.kick(16, 0, "monster", 28, 0.8, 0)
    put("hit", 16, 0, impact(2, 0.9, False), -3)
    says(p, 16, 1.12, "say_hold", "Hold still.", 1.0)
    throw(p, 16, 1.12, him("say_hold"), 0.22, d=-1)
    brk = [("x.....x..x......", "....x..g.g..x..g"), ("x..x......x..x..", "....x..g..g.x.gg")]
    for k, (kk, ss) in enumerate(brk):
        bb = 17 + k
        for i, c in enumerate(kk):
            if c == "x":
                p.kick(bb, i * 0.25, "techno" if i == 0 else "short", (33, 34)[k], 1.0 if i == 0 else 0.5, -1.0)
        for i, c in enumerate(ss):
            if c != ".":
                put("break", bb, i * 0.25 + (0.02 if i % 2 else 0), D.snare((i + k) % 5, -2 if c == "x" else -4, 1.0), 0 if c == "x" else -11 + p.r.normal(0, 1), 0.1 * (-1) ** i)
        for i in range(16):
            put("break", bb, i * 0.25 + (0.02 if i % 2 else 0), D.hat("closed" if i % 4 else "shut", i % 6), -12 + (3 if i % 2 == 0 else 0) + p.r.normal(0, 1), 0.3 * np.sin(i))
    put("break", 17, 3.5, D.anvil(5, 0.8, 0.5), -4)
    put("break", 18, 1.5, D.anvil(1, 0.7, 0.5), -5)
    dread(p, 17, [((81, 82), 57, 45), ((82, 85), 58, 46)], 29, 2)
    for bb, a, l, m, k in ((17, 0, 3.9, 69, 0), (18, 0, 1.9, 70, 1), (18, 2, 1.95, 68, 2)):
        put("siren", bb, a, S("siren", m + 12 + up, l * b, ((0, (-3, -1, 2)[k]), (0.1, 0), (0.8, 0), (1, (0, 0, -7)[k])), 34 + k, 25.0), 0)
    whole("reese", pads.play("reese", p.notes([(33, 0, 3.9, 0), (34, 4, 3.9, 6)], 116, 17), p.t(19) - p.t(17) + 0.05, cut=[(0, -10), (p.t(2), 14)], bpm=160.0), 0, 17)
    whole("toy", toybox(p.notes([(81, 0, 1, 0), (82, 1, 0.5, 0), (80, 1.5, 0.5, 0), (81, 2, 2, 0)], 100, 18), p.t(1) * 1.0, seed=6, wow=2.0), -6, 18)
    put("hit", 19, 0, stereo(boom(1.6, 110, float(hz(28 + up)))), -3)
    ghost(p, 19, 0.15, him("say_noone"), 6, 0.9)
    says(p, 19, 0.15, "say_noone", "Nobody comes.", 0.5)
    throw(p, 19, 0.15, him("say_noone"), d=-2)
    p.suck(20, 0, "hammer", 33, 1.0, 0)

    # ---- bars 21-28: now. Harder kicks that follow the chords, and the whole theme
    put("hit", 20, 0, impact(1, 3.0, False), 1)
    put("crash", 20, 0, D.crash("big", 1, 4.0), 1)
    put("fx", 20, 0, fall(3.0, 9000, 150, 27), -2)
    for i, r in enumerate((33, 29, 38, 28, 33, 29, 34, 28)):
        for a in range(4):
            if i in (3, 7) and a == 3:
                continue
            two = i in (1, 3, 5) and a == 3
            p.kick(20 + i, a, "growl" if i % 2 and a == 2 else ("hammer", "techno")[a % 2], r + (2 if two and i in (1, 5) else 0), 0.5 if two else 1.0, 0)
            if two:
                p.kick(20 + i, a + 0.5, "short", r + 12 if r < 32 else r, 0.5, -1)
    fill(p, 23, 1.0, 28, steps=(0.25,), rise_=7)
    for k in range(6):
        p.kick(27, 3 + k / 6.0, "short", 28 + k, 1 / 6.0, -1.2, 0.8)
        put("snare", 27, 3 + k / 6.0, D.snare(k % 5, 2 + k), -4 + 0.5 * k, 0.15 * (-1) ** k)
    ev = [(m - 12, a, l, i) for m, a, l, i in Th.melody(range(8), legato=0.92)]
    whole("raw", raw_lead(p, ev[: sum(q[3] < 4 for q in ev)], 20, p.t(4) + 0.1, 77), 0, 20)
    ev2 = [(m, a - 16, l, i) for m, a, l, i in ev if i >= 4]
    whole("raw", raw_lead(p, ev2, 24, p.t(4) + 0.1, 78), -2.5, 24)
    whole("hoover", leads.hoover(p.notes(ev2, 118, 24), p.t(4) + 0.2, 8), 0, 24)
    p.tune("raw lead and hoover, all of it", ev, 20)
    sb = [(m, i * 4 + a, 0.3, i) for i in range(8) for a in (0.5, 1.5, 2.5, 3.5) for m in Th.chord(i, 57, 3)]
    whole("stab", pads.play("stab", p.notes(sb, 100, 20), p.t(8) + 0.5, cut=[(0, 4), (p.t(8), 22)], bpm=160.0), -1, 20)
    run = [(m, k * 4 + j * 0.25, 0.2, i) for k, i in enumerate(range(8)) for j, m in enumerate(Th.figure(i, 57, (1, 1, 0, 2)[k % 4]))]
    whole("spic", samples.play("cellos_spic", p.notes(run, lambda a, i: 112 if abs(a % 0.75) < 0.01 else 78, 20), p.t(8) + 0.5, 156, 0.003, 4, double=2), 0, 20)
    acid(p, 20, [0, 1, 2, 3, 0, 1, 2, 3], [(0, -12), (3.9, 2), (4, -2), (8, 16)])
    order(p, 23, 0, last=False)
    x = him("say_w_trash")
    put("vox", 23, 2.0, x, 0, ahead=V.onset(x))
    order(p, 27, 0, 1.0)
    throw(p, 27, 2.0, him("say_w_trash"), ahead=V.onset(him("say_w_trash")), d=-2)
    put("scr", 21, 3, S("yoi", 65 + up, b * 0.95, ((0, 0), (0.4, 0), (1, 7)), 121), -2)
    put("scr", 25, 3, S("metal", 72 + up, b * 0.95, ((0, 0), (0.5, 0), (1, -9)), 122, gate="x-xx"), -2)
    groove(p, range(20, 24), "8.6.8.67", ride=False, metal=3)
    groove(p, range(24, 28), "9..7..8.", ride=True, metal=3)
    broken(p, range(24, 27), 0, 1)
    for bb, w, d in ((20, "crowd", 1), (22, "crowdhey", 0), (24, "crowd", 1), (26, "crowdhey", 0)):
        put("crowd", bb, 0, choir.crowd(w, seed=170 + bb), d, ahead=0.35)
    put("crash", 24, 0, D.crash("big", 2, 3.0), -1)
    p.suck(24, 0, "hammer", 33, 0.5, -3)

    # ---- bars 29-32: he turns on the spot. Kick, raw lead and a snare play the same thing, twice as fast in every bar and higher each time; then the last bar
    # of the theme in unison, and somebody pulls the plug on its last note
    put("crash", 28, 0, D.crash("big", 1, 3.0), 0)
    turn, beats = [], []
    for z, st, os_ in ((0, 1.0, (0,)), (4, 0.5, (3, 6)), (8, 0.25, (8, 9, 10, 11))):
        for k, o in enumerate(os_):
            for (a, l), m, r in zip(Th.RH, Th.MEL[0], (33, 34, 32, 33)):
                turn.append((m - 12 + o, z + (k * 4 + a) * st, l * st * 0.88, 0))
                beats.append((z + (k * 4 + a) * st, l * st, r + (o if o < 6 else o - 12), st))
    whole("raw", raw_lead(p, turn, 28, p.t(3) + 0.05, 79), 1.0, 28)
    whole("hoover", leads.hoover(p.notes([q for q in turn if q[1] >= 4], 118, 28), p.t(3) + 0.05, 9), -1, 28)
    p.tune("faster on the spot", turn, 28)
    for a, l, m, st in beats:
        long = l >= 0.99
        p.kick(28, a, "growl2" if long and st == 1.0 else "hammer2" if long else "short", m, l, 0 if long else -0.8)
        if a >= 4:
            put("snare", 28, a, D.snare(len(turn) % 5 + int(a * 4) % 3, 1 + a * 0.6), -9 + 0.7 * a, 0.12 * (-1) ** int(a * 4))
    for a in (1.0, 3.0, 5.0, 7.0, 9.0, 11.0):
        put("clap", 28, a, D.clap(int(a) % 4), -1)
    for a in np.arange(0, 12, 0.5):
        put("ohat" if a % 1 else "hat", 28, a, D.hat("open" if a % 1 else "tick", int(a) % 5), -1)
    put("riser", 28, 0, spin(round(p.t(31) - p.t(28), 3), 0.6, 2.1, 1.2), -2)
    put("crowd", 30, 0, choir.crowd("crowd", seed=181), 0, ahead=0.35)
    put("crowd", 30, 2, choir.crowd("crowd", seed=182), 1, ahead=0.35)
    last = Th.melody([7])
    for k, ((a, l), m) in enumerate(zip(Th.RH, (28, 26 + 12, 35, 32))):
        p.kick(31, a, "monster" if k == 3 else "hammer", m, min(l, 2.0), 0)
        put("metal", 31, a, D.anvil(1, 0.8, 0.7), 4)
        put("timpx", 31, a, samples.play("timpani", [(52 + up, 127, 0.01, 1.0)], 1.4, 3), 0)
    whole("raw", raw_lead(p, [(m - 12, a, l, i) for m, a, l, i in last], 31, p.t(1) + 0.2, 80), 1.0, 31)
    for ins, u, d, sd in (("trumpet_stac", 0, -1, 1), ("trombone_stac", -12, 0, 2), ("horn_stac", -12, 0, 3), ("violins_spic", 12, -1, 4), ("cellos_spic", -24, 0, 6)):
        whole("tutti", samples.play(ins, p.notes(last, 122, 31, u), 1.6, 190 + sd, 0.004, 5, double=2), d, 31)
    whole("tutti", samples.play("trombone", p.notes([(m - 12, a, l, i) for m, a, l, i in last[-1:]] + [(52, 2, 1.9, 7), (59, 2, 1.9, 7), (62, 2, 1.9, 7)], 122, 31), 1.6, 196, 0.004, 5, double=2, attack=0.006), 0, 31)
    x = choir.choir({"S": choir.words(Th.WORDS[7], [(m + up, KEEP_MOUTH + a * b, l * b) for m, a, l, i in last]), "T": choir.words(Th.WORDS[7], [(m + up - 12, KEEP_MOUTH + a * b, l * b) for m, a, l, i in last]),
                     "A": choir.words(Th.WORDS[7], [(m + up, KEEP_MOUTH + a * b, l * b) for m, a, l, i in Th.voice(Th.ALTO, [7])]), "B": choir.words(Th.WORDS[7], [(m + up - 12, KEEP_MOUTH + a * b, l * b) for m, a, l, i in last])},
                    2.2, n=6, seed=191, edge=0.9, ring=9.0, spread=0.008)
    p.s.put("chant", p.t0 + p.t(31) - KEEP_MOUTH, x, 1.0)
    return p


# --- the bridge: 16 bars, half as fast ------------------------------------------------------------------------------------------------------------

def wall(notes, sec, seed=1, top=4600.0, d=16.0):
    """Four guitars that are none: saws an octave and a fifth apart through two clippers and a cabinet, hard left and right. notes: (midi, velocity, s, s)"""
    def make():
        out = np.zeros((int(sec * SR), 2))
        for c in (0, 1):
            f, a, s, v = leads.plan(notes, sec, slide=0.012, vib=(4.6 + c, 9, 0.4), sus=0.95, rel=0.05, att=0.004)
            x = np.zeros(len(f))
            for j, (r, lv) in enumerate(((1.0, 1.0), (1.4983, 0.75), (2.0, 0.5))):
                x += lv * core.saws(f * r * (1 + (0.0016 if c else -0.0016)), leads.FS, 1, 0, seed * 7 + 3 * c + j, 0.0).mean(axis=1)
            t = np.exp(-s / 0.03)
            x = eq(x, ("hp", 70, 2), ("bell", 700, 5, 0.7), fs=leads.FS) * a * (1 + 0.6 * t)
            x = leads._clip(x, d, 2.4, 0.12)
            x = eq(x, ("bell", 420, -4, 0.8), ("bell", 1700, 4, 0.7), fs=leads.FS)
            x = leads._clip(x, 6.0, 3.0)
            x = eq(x, ("hp", 75, 2), ("bell", 120, 3, 1.0), ("bell", 2700, 4, 0.9), ("lp", top, 4), fs=leads.FS)
            out[:, c] = fit(core.down(x, leads.K), len(out))
        return out / core.rms(out) * 0.25
    return keep("wall", (1, [tuple(round(float(q), 4) for q in w) for w in notes], sec, seed, top, d), make).astype(np.float64)


def bridge(song, bar, up=0):
    p = Part(song, bar, 16, up)
    put, whole = p.put, p.whole
    b = p.b
    # 1-8: the theme at half speed and very low. One kick per bar, one snare, bells
    put("hit", 0, 0, impact(1, 5.0), 1)
    put("hit", 0, 0, D.gong(6.0, 0.7), -7)
    put("crash", 0, 0, D.crash("big", 2, 4.5), 1)
    four = range(4)
    low = [(m - 24, a, l, i) for m, a, l, i in Th.melody(four, 2, legato=0.98)]
    whole("wall", wall(p.notes(low, 118, 0), p.t(8) + 0.1, 1), 0, 0)
    p.tune("bridge, low", [(m + 12, a, l, i) for m, a, l, i in low], 0)
    for ins, o, d, sd in (("trombone", 12, 0, 201), ("tuba", 0, 0, 202), ("horn", 24, -2, 203)):
        whole("brass", samples.play(ins, p.notes([(m + o, a, l, i) for m, a, l, i in low], 120, 0), p.t(8) + 0.8, sd, 0.008, 6, double=2, attack=0.01, release=0.25), d, 0)
    x = sung(p, {"T2": (Th.MEL, -12), "B2": (Th.MEL, -24)}, four, 2, 0, 1.0, seed=201, **MEN)
    p.mouths("choir", x, 0, 0)
    dread(p, 0, [((81, 82), 57, 45), ((81, 88), 57, 45), ((84, 86), 57, 41), ((84, 89), 57, 41), ((86, 88), 62, 50), ((89, 91), 62, 50), ((88, 89), 56, 52), ((92, 93), 56, 52)], 49, 0)
    kk = [("monster", 33), ("growl", 33), ("monster", 29), ("growl2", 29), ("monster", 38), ("growl", 38), ("monster", 28), ("saw", 28)]
    for i, (k, m) in enumerate(kk):
        p.kick(i, 0, k, m, 2.0 if k == "monster" else 1.5, 0)
        if i % 2:
            p.kick(i, 1.5, "short", m, 0.5, -1)
        put("clap", i, 2, D.clap(i % 4, 2.0), 4)
        put("snare", i, 2, D.snare(i % 5, -5, 1.2), 1)
        put("metal", i, 2, D.anvil(3 + i % 2 * 2, 0.62, 1.0), 4)
        for a in (0, 1, 2, 3):
            put("ride", i, a, D.ride(1 + a % 3, 0.8, 0.5 if a % 2 == 0 else 0.1), 0 if a % 2 == 0 else -4, 0.3)
        if i in (3, 7):
            for j in range(6 if i == 3 else 9):
                put("tom", i, 3 - (0 if i == 3 else 0.5) + j / 6.0, D.tom(38 - j + up, 0.35, j % 3), -3 + 0.4 * j, 0.5 - j * 0.12)
        if i in (0, 4):
            put("crash", i, 0, D.crash("big", i % 2, 4.0), 0)
        elif i % 2 == 0:
            put("crash", i, 0, D.crash("short", i), -3)
    for bb, m in ((0, 57), (2, 53), (4, 50), (6, 52)):
        put("bells", bb, 0, samples.play("bells2", [(m + 12 + up, 120, 0.01, 5.0)], 6.0, 2, release=2.0), 6)
    word(p, 3, 2.5, "say_w_no", 0.5, [0.0, 0.0, 0.0], [0, -3, -6], 0)
    put("fx", 4, 0, D.rec("t_screech_beast", 0.35, 3.2, 0.72), -4)
    put("fx", 0, 0, fall(3.4, 7000, 120, 31), -2)
    put("swell", 8, 0, D.swell(p.t(8) - p.t(6), 2, 0.05), -2, ahead=p.t(8) - p.t(6))
    # 9-12: nothing. It goes round you once, twice, and stops
    put("hit", 8, 0, stereo(boom(2.8, 80, float(hz(28 + up)))), -2)
    whole("air", air(p.t(16) - p.t(8) + 0.5), 0, 8)
    put("walks", 8, 0.8, walks(round(p.t(10, 0.6) - p.t(8, 0.8), 3), 1.6))
    for k, (bb, a) in enumerate(((8, 2), (9, 0), (9, 2), (10, 0), (10, 2.5), (11, 1), (11, 3))):
        put("heart", bb, a, kicks.distant(kick("techno", 33 + up, 0.5), 150, 2.2), -1)
        put("heart", bb, a + 0.55, kicks.distant(kick("techno", 33 + up, 0.4), 130, 2.0), -6)
    x = him("say_spot", speed=0.95)
    ghost(p, 10, 1.6, x, 2, 2.2, 0.7)
    says(p, 10, 1.6, "say_spot", "You missed a spot.", -1.5, speed=0.95)
    throw(p, 10, 1.6, x, 0.4, d=-2)
    # 13-16: the box again: the last bar of the theme, which it never reached. Its last note gets stuck, and something else takes that note over
    toy = [(m, a, l, i) for m, a, l, i in Th.melody([7], 2)]
    st = [(68, 8 + k * 1.0, 0.8, 7) for k in range(0, 4)] + [(68, 12 + k * 0.5, 0.4, 7) for k in range(0, 8)]
    z = p.notes(toy + st, lambda a, i: 96 if a < 8 else 84, 12)
    whole("toy", toybox(z, p.t(16) - p.t(12), seed=7, wow=1.4), 0, 12)
    p.tune("music box, last bar", toy, 12)
    whole("toyfx", ticks([p.t(12, q * 0.5) for q in range(0, 30) if q % 8 not in (2, 5)]), -12)
    x = samples.play("violins_trem", p.notes([(68, 0, 15.9, 7), (69, 0, 15.9, 7), (80, 6, 9.9, 7)], 90, 12), p.t(16) - p.t(12), 210, 0.004, 8, double=2, attack=1.2, release=0.1)
    whole("dread", x * np.linspace(0.1, 1, len(x))[:, None] ** 1.6, 0, 12)
    beeps = [8, 10, 11] + [12 + k * 0.5 for k in range(8)]
    whole("bip", piezo([(m, v, a, l) for m, v, a, l in p.notes([(92, a, 0.16, 7) for a in beeps], lambda a, i: 40 + 5.5 * a, 12, hum=0)], p.t(16) - p.t(12)), 0, 12)
    for k in range(4):
        put("tomb", 15, k, D.tom(33 + up, 0.5, k % 3), -9 + 1.5 * k)
    p.suck(16, 0, "hammer", 33, 2.0, -5)
    return p


# --- the spin-up: 8 bars, the machine goes from 174 to 200 and everything it carries climbs with it by a whole tone -----------------------------------

def spinup(song, bar, up=0):
    p = Part(song, bar, 8, up)
    put, whole = p.put, p.whole
    end = 26.0                                                                                       # beats until he speaks
    lift = lambda a: 2.0 * min(1.0, a / end)  # noqa: E731                                          # semitones: the tape runs faster
    n = 0
    a = 0.0
    while a < end - 1e-6:                                                                            # kicks: quarters, eighths, sixteenths
        st = 1.0 if a < 16 else 0.5 if a < 22 else 0.25
        k = "techno" if a < 8 else "hammer" if st == 1.0 else "french" if st == 0.5 and n % 2 == 0 else "short"
        p.kick(0, a, k, round(33 + lift(a), 2), st, -4 + 4 * min(1, a / 12.0) - (0.7 if st < 1 and n % 2 else 0), 0.9)
        a += st
        n += 1
    head = Th.MEL[0]
    run = []
    k = 0
    a = 0.0
    while a < end - 1e-6:                                                                            # the head of the theme, over and over: four notes a bar, then a half bar, then a beat
        st = 2.0 if a < 8 else 1.0 if a < 16 else 0.5
        for (q, l), m in zip(Th.RH, head):
            if a + q * st / 2 < end - 0.05:
                run.append((m + lift(a + q * st / 2), a + q * st / 2, l * st / 2 * 0.9, 0))
        a += 2 * st
        k += 1
    sec = p.t(0, end) - p.t(0)
    whole("raw", raw_lead(p, [(m - 12, a, l, i) for m, a, l, i in run], 0, sec + 0.05, 61, open_=glide(400, (0, 500), (0.4, 1600), (0.8, 6000), (1, 9500))), 0, 0)
    six = [(m + lift(j * 0.25), j * 0.25, 0.2, 0) for j in range(int(end * 4)) for m in [Th.figure(0, 57, (0, 1)[(j // 16) % 2])[j % 16]]]
    acc = lambda a, i: 112 if abs(a % 1) < 0.01 else 80  # noqa: E731
    whole("spic", samples.play("cellos_spic", p.notes(six, acc, 0), sec + 0.4, 221, 0.004, 4, double=2), 0, 0)
    whole("spic", samples.play("violas_spic", p.notes([(m + 12, a, l, i) for m, a, l, i in six if a >= 8], acc, 0), sec + 0.4, 222, 0.004, 4), -1, 0)
    whole("spic", samples.play("violins_spic", p.notes([(m + 24, a, l, i) for m, a, l, i in six if a >= 16], acc, 0), sec + 0.4, 223, 0.004, 4, double=2), 0, 0)
    whole("arp", pads.play("pluck", p.notes([(m + 12, a, l, i) for m, a, l, i in six], acc, 0), sec + 0.4, cut=[(0, -16), (sec * 0.5, 2), (sec, 30)], bpm=187.0), 0, 0)
    for k in range(6):                                                                               # the choir climbs too, one vowel per bar
        o = lift(k * 4)
        x = vowels(p, [(0, 3.95 if k < 5 else 5.9, {"S": 81 + o - (12 if k < 2 else 0), "A": 76 + o - (12 if k < 2 else 0), "T": 60 + o, "B": 45 + o})], k, "a" if k > 1 else "o", 0.4, n=5, seed=230 + k, edge=0.2 + 0.12 * k, ring=6.0)
        p.s.put("choir2", p.t0 + p.t(k) - KEEP_MOUTH, x, -9 + 1.8 * k)
    roll(p, 0, 6.5, -16, 0, up=8)
    put("riser", 0, 0, rise(round(sec, 3), 200, 9500, 33, 1.7, 0.6, 2.6))
    put("riser", 0, 0, spin(round(sec, 3), 0.35, 2.3), 0)
    put("riser", 0, end, D.rec("t_piercing", 0.2, 4.30), -4, ahead=4.10)
    for k in range(26):
        put("ohat", 0, k + 0.5, D.hat("open", k % 5), -8 + 8 * k / 26)
    for bb, bt, w, d, sd in ((2, 0, "crowdhey", -5, 51), (3, 0, "crowdhey", -4, 52), (4, 0, "crowd", -3, 53), (5, 0, "crowd", -1, 54), (5, 2, "crowd", 0, 55), (6, 0, "crowd", 1, 56)):
        put("crowd", bb, bt, choir.crowd(w, seed=sd), d, ahead=0.35)
    # the gap
    ghost(p, 6, 2.9, him("say_final", speed=1.12), 6, 0.8, ahead=0.10)
    says(p, 6, 2.9, "say_final", "Final cycle.", 1.0, speed=1.12, ahead=0.10)
    p.suck(8, 0, "hammer", 35, 1.0, 0)
    put("swell", 8, 0, D.swell(p.t(8) - p.t(7, 1.0), 1, 0.02), -4, ahead=p.t(8) - p.t(7, 1.0))
    return p


# --- the finale: 48 bars at 200 ----------------------------------------------------------------------------------------------------------------------

KB = [[33] * 4, [29] * 4, [38] * 4, [28, 28, 32, 35], [33] * 4, [29] * 4, [34] * 4, [28, 28, 32, 35]]           # what the kicks sing: the root of the bar, and a way up where the theme takes a breath. (When they walked all the time, nobody could hear the tune.)


def machine(ev, step=0.25, share=0.8, least=0.6):
    """Long notes as repeated short ones."""
    out = []
    for m, a, l, i in ev:
        if l < least:
            out.append((m, a, l, i))
        else:
            k = int(round(l / 0.96 / step)) if l / 0.96 / step >= 1 else 1
            out += [(m, a + j * step, step * share, i) for j in range(k)]
    return out


def bounce(p, bar, i, kinds, roots=None, half=(), tri=(), skip=(), d=0.0, push=(), words=False):
    """One bar of frenchcore: four kicks on the bass line of theme bar i. half: beats that are doubled, tri: beats that become triplets, push: beats with a short one
    right before the next. words: the second beat becomes two short ones, which is the rhythm of the theme and of what he says."""
    r = roots or KB[i]
    for a in range(4):
        if a in skip:
            continue
        if words and a == 1:
            p.kick(bar, 1, "short", r[1], 0.5, d - 0.8)
            p.kick(bar, 1.5, "short", r[1], 0.5, d - 0.8)
            continue
        if a in push:
            p.kick(bar, a, kinds[a % len(kinds)], r[a], 0.75, d)
            p.kick(bar, a + 0.75, "short", r[a] + (12 if r[a] < 31 and a == 3 else 0), 0.25, d - 1.5)
            continue
        if a in tri:
            for k in range(3):
                p.kick(bar, a + k / 3.0, "french" if k == 0 else "short", r[a] + (0, 0, 3)[k], 1 / 3.0, d - (0.3 if k == 0 else 1.2), 0.9)
        elif a in half:
            p.kick(bar, a, kinds[a % len(kinds)], r[a], 0.5, d)
            p.kick(bar, a + 0.5, "short", r[a] + (12 if r[a] < 31 else 0), 0.5, d - 1)
        else:
            p.kick(bar, a, kinds[a % len(kinds)], r[a], 1.0, d)


def finale(song, bar, up=2):
    p = Part(song, bar, 48, up)
    put, whole = p.put, p.whole
    b = p.b
    eight = range(8)
    run = lambda bars, kinds, lo=69: [(m, k * 4 + j * 0.25, 0.2, i) for k, i in enumerate(bars) for j, m in enumerate(Th.figure(i, lo, kinds[k % len(kinds)]))]  # noqa: E731
    acc3 = lambda a, i: 116 if abs(a % 1) < 0.01 else 88 if abs(a % 0.5) < 0.01 else 72  # noqa: E731

    # ---- 1-8: a harpsichord at 200 beats per minute. The theme in quills and bows over the bouncing floor
    put("hit", 0, 0, impact(1, 3.0, False), 1)
    put("crash", 0, 0, D.crash("big", 1, 4.0), 1)
    put("fx", 0, 0, fall(3.0, 9000, 150, 41), -2)
    for i in eight:
        bounce(p, i, i, ("french",) if i < 4 else ("french2",), half=(3,) if i in (1, 5) else (), tri=(3,) if i == 3 else (), skip=(3,) if i == 7 else ())
    fill(p, 7, 1.0, 28, steps=(0.25,), rise_=8)
    m1 = Th.melody(eight, legato=0.90)
    v = lambda a, i: 122 if abs(a % 4) < 0.01 or abs(a % 4 - 2) < 0.01 else 104  # noqa: E731
    whole("harpsil", samples.play("harpsi", p.notes(machine(m1), v, 0), p.t(8) + 0.5, 241, 0.002, 4, double=2), 0, 0)
    whole("harpsil", samples.play("harpsi", p.notes([(m - 12, a, l, i) for m, a, l, i in m1], v, 0), p.t(8) + 0.5, 242, 0.002, 4), -2, 0)
    whole("strings", samples.play("violins_spic", p.notes(machine(m1), 120, 0), p.t(8) + 0.5, 243, 0.004, 5, double=2), 3, 0)
    whole("lead2", leads.lead(p.notes(m1, 110, 0), p.t(8) + 0.3, seed=63, octs=((0, 1.0, 5), (-1, 0.5, 3)), body=0.8, d=6.0, sus=0.35, bite=0.8), 1, 0)
    p.tune("finale, harpsichord", m1, 0)
    whole("harpsi", samples.play("harpsi", p.notes(run(eight, (1, 0, 1, 2), 57), acc3, 0), p.t(8) + 0.5, 244, 0.003, 4), 0, 0)
    whole("spic", samples.play("cellos_spic", p.notes(run(eight, (1, 0, 1, 2), 45), acc3, 0), p.t(8) + 0.5, 245, 0.003, 4, double=2), 0, 0)
    whole("synstr", pads.play("strings", p.notes([(m, k * 4, 3.96, i) for k, i in enumerate(eight) for m in Th.chord(i, 57, 4)], 100, 0), p.t(8) + 0.5, cut=[(0, 22), (p.t(8), 44)], bpm=200.0), 0, 0)
    groove(p, range(0, 4), "7.5.6.5.", claps=(), open_=True, metal=None)
    groove(p, range(4, 7), "8.578.57", claps=(1, 3), open_=True, metal=3)
    groove(p, [7], "8.578.57", claps=(1,), open_=False, metal=3)
    for bb, w, d in ((0, "crowdhey", 1), (2, "crowdhey", 0), (4, "crowd", 1), (6, "crowdhey", 0)):
        put("crowd", bb, 0, choir.crowd(w, seed=60 + bb), d, ahead=0.35)
    put("crash", 4, 0, D.crash("big", 2, 3.0), -2)
    put("vox", 3, 2.0, him("say_w_clean"), 0, ahead=V.onset(him("say_w_clean")))
    put("riser", 6, 0, rise(round(p.t(8) - p.t(6), 3), 400, 9000, 42, 2.0, 0.4, 1.5), -4)

    # ---- 9-16: the lead has it, the choir stands behind it, the kicks open their mouths
    put("hit", 8, 0, impact(0, 2.6, False), 0)
    put("crash", 8, 0, D.crash("big", 1, 4.0), 1)
    put("fx", 8, 0, fall(2.4, 9000, 200, 43), -4)
    for i in eight:
        bounce(p, 8 + i, i, ("french",) if i < 4 else ("french2",), half=(3,) if i == 5 else (), tri=(3,) if i == 3 else (2, 3) if i == 6 else (), skip=(3,) if i == 7 else (), push={0: (1,), 1: (3,), 2: (1,)}.get(i, ()))
    fill(p, 15, 1.0, 28, steps=(0.25, 0.125), rise_=8)
    whole("lead", big_lead(p, machine(m1, 0.5, 0.86, 1.5), v, 8, p.t(8) + 0.3, 64, 0.35), 0, 8)
    p.tune("finale, lead", m1, 8)
    whole("counter", leads.lead(p.notes([(m, k * 4 + a, l * 0.9, i) for k, i in enumerate(eight) for a, l, m in Th.COUNTER[i]], 108, 8), p.t(8) + 0.3, seed=65, octs=((0, 1.0, 5), (1, 0.3, 3)), cents=11.0, body=0.6, d=6.0, bite=0.8, sus=0.55), 0, 8)
    parts = {q: [] for q in "SATB"}
    for i in eight:
        w = Th.WORDS[i].split()
        for q, tab in (("S", Th.MEL), ("A", Th.ALTO), ("T", Th.TENOR), ("B", Th.BASSV)):
            for a, l, m, sy in ((0, 1.95, tab[i][0], w[0]), (2, 1.95, tab[i][3], w[-1])):
                parts[q].append((sy, [(m + up, KEEP_MOUTH + p.t(8 + i, a) - p.t(8), l * b)]))
    x = choir.choir(parts, KEEP_MOUTH + p.t(8) + 0.6, seed=251, spread=0.010, balance={"S": 2}, **CHOIR)
    p.s.put("choir2", p.t0 + p.t(8) - KEEP_MOUTH, x, 0)
    whole("harpsi", samples.play("harpsi", p.notes(run(eight, (0, 1, 2, 1), 69), acc3, 8), p.t(8) + 0.5, 246, 0.003, 4), 0, 8)
    whole("arp", pads.play("pluck", p.notes(run(eight, (1, 0, 1, 2), 69), acc3, 8), p.t(8) + 0.5, cut=[(0, 6), (p.t(8), 28)], bpm=200.0), 0, 8)
    x = pads.play("strings", p.notes([(m, k * 4, 3.96, i) for k, i in enumerate(eight) for m in Th.chord(i, 57, 4)], 100, 8), p.t(8) + 0.5, cut=[(0, 34), (p.t(8), 50)], bpm=200.0)
    whole("synstr", boxes.chop(x, b / 4, "9069069069069696", 0.72, 0.004), 0, 8)
    whole("brass", samples.play("trombone_stac", p.notes(Th.voice(Th.BASSV, eight), 118, 8), p.t(8) + 0.6, 247, 0.004, 5, double=2), 0, 8)
    groove(p, range(8, 12), "8.578.57", claps=(1, 3), ride=True, metal=6)
    groove(p, range(12, 15), "96879687", claps=(1, 3), ride=True, metal=6)
    groove(p, [15], "96879687", claps=(1,), open_=False)
    for bb, bt, w, d in ((8, 0, "crowd", 1), (10, 0, "crowdhey", 0), (12, 0, "crowd", 1), (14, 0, "crowdtrash", 1)):
        put("crowd", bb, bt, choir.crowd(w, seed=60 + bb), d, ahead=0.35)
    put("scr", 9, 3, S("eyow", 76 + up, b * 0.95, ((0, -4), (0.15, 0), (1, -7)), 131), -2)
    put("scr", 13, 3, S("yoi", 64 + up, b * 0.95, ((0, 0), (1, 9)), 132), -2)
    put("vox", 11, 2.0, him("say_w_dustin"), 0, ahead=V.onset(him("say_w_dustin")))
    throw(p, 11, 2.0, him("say_w_dustin"), ahead=V.onset(him("say_w_dustin")), d=-1)
    put("riser", 13, 0, rise(round(p.t(16) - p.t(13), 3), 300, 9500, 44, 2.0, 0.5, 2.0), -3)
    put("swell", 16, 0, D.swell(p.t(16) - p.t(14), 0, 0.05), -2, ahead=p.t(16) - p.t(14))

    # ---- 17-32: the same tune half as fast, sung by everybody, while the small notes run on above it. (Bach did this with hymns)
    put("hit", 16, 0, impact(2, 4.0, False), 1)
    put("hit", 16, 0, D.gong(6.0, 0.7), -9)
    put("crash", 16, 0, D.crash("big", 2, 4.5), 1)
    slow = Th.melody(eight, 2)
    for i in eight:
        for h in (0, 1):
            bb = 16 + 2 * i + h
            if i == 7:
                continue
            r = [Th.ROOT[i]] * 4 if h == 0 else KB[i]
            if i < 2:                                                             # the first four bars walk at half the pace, like the hymn does
                p.kick(bb, 0, "hammer", r[0], 2.0)
                p.kick(bb, 2, "growl" if h else "hammer", r[0], 1.0 if i and h else 2.0)
                for k in range(4 if i and h else 0):
                    p.kick(bb, 3 + k * 0.25, "short", r[0] + k, 0.25, -1)
                continue
            if i == 5 and h == 1:
                bounce(p, bb, i, ("hammer", "french"), r, skip=(1, 2, 3))
                continue
            bounce(p, bb, i, ("hammer", "french") if i < 4 else ("hammer", "french2"), r, half=(3,) if h and i % 2 == 0 else (), tri=(3,) if h and i in (1, 3) else ())
    x = sung(p, {"S": Th.MEL, "A": Th.ALTO, "T": Th.TENOR, "B": Th.BASSV}, range(0, 7), 2, 16, 0.6, seed=252, balance={"S": 3.0, "B": 1.0}, **CHOIR)
    p.mouths("choir", x, 0, 16)
    x = sung(p, {"T2": (Th.MEL, -12)}, range(4, 7), 2, 24, 0.6, seed=253, **MEN)
    p.mouths("choir", x, -5, 24)
    p.tune("finale, choir", [q for q in slow if q[3] < 7], 16)
    whole("brass", samples.play("horn", p.notes([(m, a, l, i) for m, a, l, i in slow if i < 7], 116, 16), p.t(14) + 0.8, 248, 0.008, 6, double=2, attack=0.015), 2, 16)
    whole("brass", samples.play("trombone", p.notes(Th.voice(Th.BASSV, range(0, 7), 2), 114, 16), p.t(14) + 0.8, 249, 0.008, 6, double=2, attack=0.015), 0, 16)
    whole("brass", samples.play("trumpet", p.notes([(m, a - 32, l, i) for m, a, l, i in slow if 4 <= i < 7], 122, 24), p.t(6) + 0.8, 250, 0.008, 5, double=2, attack=0.015), 1, 24)
    og = [(m, 8 * i, 7.9, i) for i in range(7) for m in Th.chord(i, 57, 4)] + [q for q in slow if q[3] < 7]
    whole("organ", samples.play("organ", p.notes(og, 112, 16), p.t(14) + 0.6, 251, release=0.3), 1.5, 16)
    dbl = [i for i in range(7) for h in (0, 1)]
    figs = run(dbl, (1, 0, 1, 2, 0, 2, 3, 1), 69)
    whole("leadr", leads.lead(p.notes(figs, acc3, 16), p.t(14) + 0.2, seed=66, octs=((0, 1.0, 5), (1, 0.45, 5)), body=0.9, d=5.0, sus=0.5, bite=0.8, rel=0.03, gap=0.006), 0, 16)
    whole("harpsi", samples.play("harpsi", p.notes(figs, acc3, 16), p.t(14) + 0.4, 252, 0.003, 4, double=2), 1, 16)
    whole("strings", samples.play("violins", p.notes([(m, (k * 4 + a) * 2, l * 1.96, i) for k, i in enumerate(range(7)) for a, l, m in Th.COUNTER[i]], 118, 16), p.t(14) + 0.5, 254, 0.006, 6, double=2, attack=0.02, release=0.2, skip=0.03), 1, 16)
    whole("synstr", pads.play("strings", p.notes([(m, k * 8, 7.96, i) for k, i in enumerate(range(7)) for m in Th.chord(i, 57, 4)], 100, 16), p.t(14) + 0.3, cut=[(0, 30), (p.t(14), 50)], bpm=200.0), 0, 16)
    groove(p, range(16, 20), "8...8...", claps=(2,), open_=True)
    groove(p, range(20, 24), "8.578.57", claps=(1, 3), open_=True, ride=True, metal=6)
    groove(p, range(24, 27), "96879687", claps=(1, 3), open_=True, ride=True, metal=6)
    groove(p, [28, 29], "96879687", claps=(1, 3), open_=True, ride=True, metal=3)
    for bb in (20, 24, 28):
        put("crash", bb, 0, D.crash("big", bb % 3, 3.5), -1)
    put("hit", 24, 0, impact(1, 2.6, False), -2)
    for i in range(4):
        put("timpx", 16 + 2 * i, 0, samples.play("timpani", [((45, 53, 50, 52)[i] + up, 127, 0.01, 1.5)], 2.0, 3), -3)
    # "nemo venit": the floor holds its breath for a bar, and he translates
    says(p, 27, 0.15, "say_noone", "Nobody comes.", 0, how="over the choir", speed=1.22)
    put("tom", 27, 0, D.tom(29 + up, 0.7, 1), 0)
    for k in range(6):
        put("tom", 27, 3 + k / 6.0, D.tom(29 + k + up, 0.3, k % 3), -5 + k)
    # 31-32: the choir alone on the last bar of the theme. Its last chord slides up by half a tone, and the whole house with it
    w = Th.WORDS[7].split()
    parts = {}
    for q, tab, bal in (("S", Th.MEL, 0), ("A", Th.ALTO, 0), ("T", Th.TENOR, 0), ("B", Th.BASSV, 0), ("T2", [None] * 7 + [[m - 12 for m in Th.MEL[7]]], 0)):
        nn = [(tab[7][k] + up, KEEP_MOUTH + p.t(30, 2 * a) - p.t(30), (p.t(30, 2 * (a + l)) - p.t(30, 2 * a)) * 0.995) for k, (a, l) in enumerate(Th.RH)]
        m, t0, l = nn[3]
        parts[q] = choir.words(w[:3], nn[:3]) + [(w[3], [(m, t0, l * 0.52), (m + 1, t0 + l * 0.52, l * 0.46)])]
    x = choir.choir(parts, KEEP_MOUTH + p.t(2) + 0.4, n=10, seed=254, edge=0.2, ring=5.0, balance={"S": 2.0}, dyn=[(0, 0), (KEEP_MOUTH + p.t(1), -2), (KEEP_MOUTH + p.t(2), 3)])
    p.mouths("choir", x, 1.5, 30)
    p.tune("finale, choir alone", Th.melody([7], 2)[:3], 30)
    o7 = [(m, a * 2, l * 1.96, 7) for tab in (Th.MEL, Th.ALTO, Th.TENOR, Th.BASSV) for (a, l), m in list(zip(Th.RH, tab[7]))[:3]]
    o7 += [(tab[7][3] + h, 4 + 2.05 * h, 2.0 if not h else 1.9, 7) for tab in (Th.MEL, Th.ALTO, Th.TENOR, Th.BASSV) for h in (0, 1)] + [(40 + h, 4 + 2.05 * h, 2.0 if not h else 1.9, 7) for h in (0, 1)]
    whole("organ", samples.play("organ", p.notes(o7, 116, 30), p.t(2) + 0.2, 255, release=0.15), 1.5, 30)
    whole("pedal", samples.play("organ_pedal", p.notes([(28, 0, 4, 7), (40, 0, 4, 7), (28, 4, 2.0, 7), (40, 4, 2.0, 7), (29, 6.05, 1.8, 7), (41, 6.05, 1.8, 7)], 116, 30), p.t(2) + 0.2, 256, release=0.15), 0, 30)
    put("hit", 30, 0, stereo(boom(2.4, 110, float(hz(28 + up)))), -3)
    put("riser", 30, 0, rise(round(p.t(32) - p.t(30) - 0.12, 3), 200, 9500, 45, 1.7, 0.5, 2.0), -2)
    put("riser", 30, 0, spin(round(p.t(32) - p.t(30) - 0.12, 3), 0.8, 2.6, 1.0), -4)
    roll(p, 31, 0.9, -10, -1, (0.25, 0.25, 0.125, 0.125), claps=False)
    p.suck(32, 0, "hammer", 36 - up, 1.0, -1)

    # ---- 33-48: half a tone higher, and nothing is held back
    last16(p, 32, up + 1)
    return p


def last16(q, z, up):
    """C minor. First the theme, all of it; then both halves of the theme at the same time: they were made for each other."""
    p = Part(q.s, q.bar + z, 16, up)
    put, whole = p.put, p.whole
    b = p.b
    eight = range(8)
    put("hit", 0, 0, impact(1, 3.0, False), 2)
    put("hit", 0, 0, D.gong(6.0, 0.7), -9)
    put("crash", 0, 0, D.crash("big", 1, 4.0), 2)
    put("fx", 0, 0, fall(3.0, 9000, 150, 51), -1)
    for i in eight:
        bounce(p, i, i, ("french",) if i < 4 else ("french2",), half=(3,) if i in (1, 5) else (), tri=(3,) if i == 3 else (), skip=(3,) if i == 7 else ())
        bounce(p, 8 + i, i, ("french2",) if i not in (3, 7) else ("french2", "french2", "growl", "growl2"), half=(3,) if i == 5 else (), skip=(3,) if i == 7 else (), push={0: (1,), 1: (3,), 2: (1,)}.get(i, ()), words=i == 6)
    for k in range(6):
        p.kick(7, 3 + k / 6.0, "short", 28 + k, 1 / 6.0, -1.2, 0.8)
        put("snare", 7, 3 + k / 6.0, D.snare(k % 5, 2 + k), -3 + 0.5 * k, 0.15 * (-1) ** k)
    m1 = Th.melody(eight, legato=0.90)
    v = lambda a, i: 122 if abs(a % 4) < 0.01 or abs(a % 4 - 2) < 0.01 else 106  # noqa: E731
    acc3 = lambda a, i: 116 if abs(a % 1) < 0.01 else 88 if abs(a % 0.5) < 0.01 else 72  # noqa: E731
    fat = dict(octs=((-1, 0.6, 3), (0, 1.0, 9), (1, 0.8, 7)), body=1.7)
    whole("lead", big_lead(p, machine(m1, 0.5, 0.86, 1.5), v, 0, p.t(8) + 0.3, 71, 0.4, **fat), 0, 0)
    p.tune("last lead 1", m1, 0)
    # the first half of the tune on the lead against the second half in the choir and the brass, then the other way round
    h1, h2 = Th.melody(range(4), legato=0.9), Th.melody(range(4, 8), legato=0.9)
    ld = [(m, a, l, i + 4) for m, a, l, i in h1] + [(m, a + 16, l, i) for m, a, l, i in h2]
    whole("lead", big_lead(p, ld, v, 8, p.t(8) + 0.3, 72, 0.4, **fat), 0.5, 8)
    p.tune("last lead 2", ld, 8)
    against = [(m - 12, a, l, i) for m, a, l, i in h2] + [(m - 12, a + 16, l, i + 4) for m, a, l, i in h1]
    for k, (ins, o) in enumerate((("trumpet", 0), ("horn", 0), ("trombone", 0))):
        nt = [(m + o - (12 if ins == "trombone" and a < 16 else 0), a, l, i) for m, a, l, i in against]
        whole("brass", samples.play(ins, p.notes(nt, 123, 8), p.t(8) + 0.6, 261 + k, 0.005, 5, double=2, attack=0.008), 3 - k * 0.5, 8)
    p.tune("last brass", against, 8)
    ln = []
    for bars, off in ((range(4, 8), 0), (range(0, 4), 16)):
        for k, i in enumerate(bars):
            r = Th.RH6 if len(Th.MEL[i]) == 6 else Th.RH
            for (a, l), m, sy in zip(r, Th.MEL[i], Th.WORDS[i].split()):
                ln.append((sy, m - 12 + up, KEEP_MOUTH + p.t(0, off + k * 4 + a), l * b * 0.98))
    x = choir.choir({"S": [(s, [(m, t, l)]) for s, m, t, l in ln], "T": [(s, [(m, t, l)]) for s, m, t, l in ln], "B": [(s, [(m - 12, t, l)]) for s, m, t, l in ln]}, KEEP_MOUTH + p.t(8) + 0.6, n=10, seed=261, edge=0.25, ring=5.0, spread=0.008)
    p.s.put("choir2", p.t0 + p.t(8) - KEEP_MOUTH, x, 1.5)
    # the first time the choir has the four voices
    parts = {k: [] for k in "SATB"}
    for i in eight:
        w = Th.WORDS[i].split()
        for k, tab in (("S", Th.MEL), ("A", Th.ALTO), ("T", Th.TENOR), ("B", Th.BASSV)):
            for a, l, m, sy in ((0, 1.95, tab[i][0], w[0]), (2, 1.95, tab[i][3], w[-1])):
                parts[k].append((sy, [(m + up, KEEP_MOUTH + p.t(i, a), l * b)]))
    x = choir.choir(parts, KEEP_MOUTH + p.t(8) + 0.5, seed=262, spread=0.010, balance={"S": 2}, **CHOIR)
    p.s.put("choir2", p.t0 - KEEP_MOUTH, x, 0)
    whole("brass", samples.play("trombone_stac", p.notes(Th.voice(Th.BASSV, eight), 122, 0), p.t(8) + 0.6, 263, 0.004, 5, double=2), 0, 0)
    whole("brass", samples.play("trumpet_stac", p.notes([q_ for q_ in m1 if abs(q_[1] % 4) < 0.01 or abs(q_[1] % 4 - 2) < 0.01], 122, 0), p.t(8) + 0.6, 264, 0.004, 5, double=2), 0, 0)
    al = Th.voice(Th.ALTO, eight, legato=0.88)
    whole("lead2", leads.lead(p.notes(al, 104, 0), p.t(8) + 0.3, seed=73, octs=((0, 1.0, 7), (1, 0.4, 5)), body=0.2, d=7.0), 0, 0)
    cm = [(m, k * 4 + a, l * 0.9, i) for k, i in enumerate(eight) for a, l, m in Th.COUNTER[i]]
    whole("counter", leads.lead(p.notes(cm, 110, 0), p.t(8) + 0.3, seed=74, octs=((0, 1.0, 5), (1, 0.3, 3)), cents=11.0, body=0.6, d=6.0, bite=0.8, sus=0.55), 0, 0)
    whole("strings", samples.play("violins", p.notes(cm, 122, 0), p.t(8) + 0.5, 265, 0.006, 6, double=2, attack=0.01, release=0.18, skip=0.06), 2, 0)
    figs = [(m, k * 4 + j * 0.25, 0.2, i) for k, i in enumerate(list(eight) * 2) for j, m in enumerate(Th.figure(i, 69, (1, 0, 1, 2, 0, 1, 3, 1)[k % 8]))]
    whole("arp", pads.play("pluck", p.notes(figs, acc3, 0), p.t(16) + 0.3, cut=[(0, 10), (p.t(16), 34)], bpm=200.0), 0, 0)
    whole("harpsi", samples.play("harpsi", p.notes(figs, acc3, 0), p.t(16) + 0.3, 266, 0.003, 4), 0, 0)
    x = pads.play("strings", p.notes([(m, k * 4, 3.96, i) for k, i in enumerate(list(eight) * 2) for m in Th.chord(i, 57, 4)], 104, 0), p.t(16) + 0.3, cut=[(0, 36), (p.t(16), 52)], bpm=200.0)
    whole("synstr", boxes.chop(x, b / 4, "9069069069069696", 0.72, 0.004), 0, 0)
    og = [(m, k * 4, 3.9, i) for k, i in enumerate(list(eight) * 2) for m in Th.chord(i, 57, 4)] + [(m, a, l, i) for m, a, l, i in m1] + [(m, a + 32, l, i) for m, a, l, i in against]
    whole("organ", samples.play("organ", p.notes(og, 114, 0), p.t(16) + 0.4, 267, release=0.2), 0, 0)
    groove(p, range(0, 4), "96879687", claps=(1, 3), ride=True, metal=6)
    groove(p, range(4, 7), "96879687", claps=(1, 3), ride=True, metal=3)
    groove(p, [7], "96879687", claps=(1,), open_=False)
    groove(p, range(8, 12), "96879687", claps=(1, 3), ride=True, metal=3)
    groove(p, range(12, 15), "9..7..8.", claps=(1, 3), ride=True, metal=3)
    broken(p, range(12, 15), 0, 3)
    for bb, d in ((4, 0), (8, 2), (10, -2), (12, 1), (14, -1)):
        put("crash", bb, 0, D.crash("big", bb % 3, 3.5), d)
    put("hit", 8, 0, impact(0, 2.6, False), 1)
    put("fx", 8, 0, fall(2.4, 9000, 200, 52), -3)
    put("swell", 8, 0, D.swell(p.t(2), 0, 0.05), -2, ahead=p.t(2))
    put("riser", 5, 0, rise(round(p.t(3), 3), 400, 9000, 53, 2.0, 0.4, 1.5), -3)
    put("riser", 11, 0, rise(round(p.t(4), 3), 300, 9800, 54, 1.8, 0.6, 2.4), -1)
    put("riser", 11, 0, spin(round(p.t(4), 3), 0.7, 2.4, 1.1), -4)
    for bb, bt, w, d, sd in ((0, 0, "crowd", 1, 81), (2, 0, "crowdhey", 0, 82), (3, 2, "crowdtrash", 1, 83), (4, 0, "crowd", 1, 84), (6, 0, "crowdhey", 0, 85), (8, 0, "crowd", 2, 86), (9, 0, "crowd", 1, 87), (10, 0, "crowdtrash", 2, 88), (12, 0, "crowd", 2, 89), (13, 0, "crowd", 1, 90), (14, 0, "crowdtrash", 2, 91)):
        put("crowd", bb, bt, choir.crowd(w, seed=sd), d, ahead=0.35)
    order(p, 7, 1)
    throw(p, 7, 2.0, him("say_w_trash"), ahead=V.onset(him("say_w_trash")))
    put("scr", 5, 3, S("eyow", 76 + up, b * 0.95, ((0, -4), (0.15, 0), (1, -7)), 141), -2)
    put("scr", 11, 3, S("yoi", 64 + up, b * 0.95, ((0, 0), (1, 9)), 142), -1)
    # the last bar of the theme: four hits, all of them together, and then the note it has always asked for
    for (a, l), m in zip(Th.RH, (28, 38, 35, 32)):
        put("timpx", 15, a, samples.play("timpani", [(52 + up, 127, 0.01, 1.0)], 1.4, 3), 0)
        put("hit", 15, a, D.anvil(1, 0.8, 0.7), -8)
        put("tom", 15, a, D.tom(28 + up, 0.6, 1), 1)
    for k in range(6):
        p.kick(15, 3 + k / 6.0, "short", 28 + k, 1 / 6.0, -1.0, 0.8)
        put("snare", 15, 3 + k / 6.0, D.snare(k % 5, 2 + k), -2 + 0.5 * k, 0.15 * (-1) ** k)
    return p


def after(song, bar, up=3):
    """The last hit, the machine runs down, and the box finally finds the way home."""
    p = Part(song, bar, 4, up)
    put, whole = p.put, p.whole
    p.kick(0, 0, "monster", [(0, 33), (0.5, 33), (1, 21)], 8.0, 1.0)
    put("hit", 0, 0, impact(1, 5.0, False), 2)
    put("hit", 0, 0, D.gong(6.0, 0.7), -6)
    put("crash", 0, 0, D.crash("big", 2, 4.5), 2)
    n4 = [(m, 0, 7.0, 0) for m in (45, 52, 57, 60, 64, 69)]
    whole("organ", samples.play("organ", p.notes(n4, 118, 0), 4.0, 271, release=0.6), 2, 0)
    for ins, ns, d in (("violins_trem", (69, 76, 81), 0), ("cellos_trem", (45, 52, 57), 0), ("trombone", (45, 52, 57), 0), ("trumpet", (64, 69, 72), -2), ("horn", (57, 60, 64), 0)):
        whole("tutti", samples.play(ins, p.notes([(m, 0, 5.0, 0) for m in ns], 122, 0), 4.0, 272, 0.004, 5, double=2, attack=0.006, release=0.6), d, 0)
    x = vowels(p, [(0, 5.0, {"S": 81, "A": 72, "T": 64, "B": 45})], 0, "a", 1.2, n=10, seed=273, edge=0.3, ring=5.0, dyn=[(0, 3), (KEEP_MOUTH + 0.9, 0), (KEEP_MOUTH + 1.8, -14)])
    p.s.put("choir2", p.t0 - KEEP_MOUTH, x, 3)
    put("vac", 0, 0.0, runs_down(5.0), 0)
    # seconds from here on: the box, by itself, a little slower with every note
    t = 4.3
    z = []
    for m, l in ((76, 1.0), (74, 0.52), (71, 0.56), (68, 1.35), (69, 2.6)):
        z.append((m + up, 88, t, l))
        t += l
    p.s.put("toy", p.t0, toybox(z, t + 1.0, seed=9, wow=1.0), 0)
    p.s.tunes.append(("the box finds the end", [(m, round(p.t0 + a, 4), l) for m, v, a, l in z]))
    p.s.put("toyfx", p.t0, ticks([4.0 + 0.31 * k * (1 + 0.012 * k) for k in range(14)]), -10)
    x = him("say_spotless")
    p.s.put("voice", p.t0 + 9.75, x, -2.0)
    p.s.said.append((p.t0 + 9.75, "Spotless.", "Dustin", "alone"))
    p.s.put("hit", p.t0 + 11.35, D.anvil(2, 0.55, 1.2, 4.0), -13)                                      # a switch
    p.s.put("air", p.t0, air(11.4))
    return p
