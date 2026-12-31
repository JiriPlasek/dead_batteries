import functools

import numpy as np

import hardstyle as hs
import terror
from dsp import SR, g
from hardstyle import clip, ends, eq, sweep


BPM = 176
P = 60 / BPM
ROOT = 46.2493
TAU = 2 * np.pi


@functools.cache
def driver(mode, step, length):
    fs = 4 * SR
    t = np.arange(round(length * P * SR) * 4) / fs
    u = t / (P * length)
    root = ROOT * 2 ** (step / 12)
    pitch = root + 178 * np.exp(-t / .022) + 398 * np.exp(-t / .005) + 3200 * np.exp(-t / .0011)
    ph = TAU * np.cumsum(pitch) / fs
    wave = np.sin(ph)
    cone = clip(wave + .24 * np.sin(2 * ph + .6), 9, .15, 2.4)
    cone = eq(cone, ("lp", 235, 3), ("bell", 102, 3, 1), fs=fs)
    snap = np.exp(-t / .026)
    bite = np.sin(ph + (6 + 12 * snap) * np.sin(ph + .45))
    bite = clip(bite + .5 * wave, 12, .13)
    bite = eq(bite, ("hp", 165, 2), ("bell", 570, 5, 1), ("high", 3300, 4), fs=fs)
    attack = clip(bite + .94 * wave, 7) * np.exp(-t / .059)
    grit = np.random.default_rng(42).standard_normal(len(t))
    rasp = np.sin((13 + 5 * mode + 8 * np.cos(TAU * u)) * wave + .35) + .42 * grit
    throat = (540, 930, 780)[mode] * (1.35 - .58 * u + .3 * np.sin(TAU * u))
    rasp = sweep(rasp, throat, 1.8, "band", fs) + .42 * sweep(rasp, 2.7 * throat, 2.5, "band", fs)
    rasp = clip(rasp + .23 * wave, 17, .12, 3)
    rasp = eq(rasp, ("hp", 215, 3), ("lp", 6800, 2), ("bell", 2700, -4, 1), fs=fs)
    if mode == 0:
        pump = .77 + .23 * np.cos(4 * np.pi * u)
    elif mode == 1:
        pump = .87 - .13 * np.sin(TAU * u)
    else:
        pump = np.interp(u, [0, .24, .42, .49], [1, .84, .04, 0])
    if mode:
        edge = clip(wave + .4 * np.sin(2 * ph) + .044 * grit, 17, .25, 3.5)
        edge = eq(edge, ("hp", 220, 2), ("bell", 460, -7, 1), ("bell", 1240, 8, 1), ("lp", 6200, 2), fs=fs)
        edge = eq(clip(edge, 14), ("hp", 160, 2), ("high", 2600, -4), fs=fs)
        rasp = snap * rasp + .92 * edge
    x = 1.12 * cone * pump + 1.55 * attack + (.63, .88, .75)[mode] * rasp * pump
    x = eq(clip(x, 2, 0, 4), ("lp", 14500, 3), ("low", 115, 2.2), fs=fs)
    x = hs.down(x, 4)
    if mode == 2:
        i = len(x) // 2
        tail = hs.punch(root, i / SR, "hell")
        x[:i] = ends(x[:i], 0, 3)
        x[i:] = 0
        x[i:i + len(tail)] = tail * 1.37
    t = t[::4]
    tick = np.sin(TAU * (1680 * t - 7 * np.exp(-t / .0011))) * np.exp(-t / .0022)
    x += .85 * tick + .35 * np.random.default_rng(42).standard_normal(len(t)) * np.exp(-t / .004)
    return ends(x, .12, 11)


@functools.cache
def blade(step, beats, bend, sharp):
    t = np.arange(round(beats * P * SR)) / SR
    u = t / (beats * P)
    f = ROOT * 2 ** ((step + bend * u ** 2 + 2 * np.exp(-t / .008) + .16 * np.sin(34 * t)) / 12)
    ph = TAU * np.cumsum(f) / SR
    metal = np.sin(ph * 2.017 + 1.8 * np.sin(ph * 2.98)) + .7 * np.sin(ph * 1.985)
    x = np.sin(ph + metal * (2.1 + 1.6 * np.exp(-t / .09))) + .7 * np.sin(ph)
    x += .8 * np.sin(.503 * ph + .6 * np.sin(3.96 * ph))
    cutoff = (2320 if sharp else 480) * (.8 + .34 * np.sin(28 * t)) + 400 * np.exp(-t / .04)
    x = sweep(x, cutoff, 2.8, "band") + .6 * x + .36 * sweep(x, cutoff * 2.1, 3.2, "band")
    x = terror.burn(x, 14, 108, 7600 if sharp else 2900)
    if not sharp:
        x = eq(x, ("bell", 270, 6, 1), ("high", 930, -5))
    x = terror.wide(x, .64, 18)
    return ends(x * (.65 + .35 * np.exp(-t / .10))[:, None], 3, min(75, beats * P * 260))


def warning(s, bar, phase):
    end = 4 * (bar + 4)
    n = 15 if phase != 1 else 14
    s.put("engine", end - 16, ends(terror.howl(n * P, 19, 184 + 46 * phase, 1.8), 60, 16))
    s.put("air", end - 16, ends(hs.rush(n * P, 280, 11000, 1.9), 35, 18), -3)
    if phase == 2:
        s.put("alarm", end - 16, alarm(), -4)
    for i in range(n):
        if i < 8 and (phase != 2 or i % 2 == 0):
            s.put("kick", end - 16 + i, eq(driver(0, 0, .75), ("hp", 85 + 30 * i, 2)), -4)
            s.kicks.append((end - 16 + i, .6))
        if phase == 2 and i < 4:
            continue
        count = 1 if i < 4 else 2 if i < 10 else 4 if i < 13 else 6
        for j in range(count):
            s.put("roll", end - 16 + i + j / count, hs.snare(-5 + .66 * i, 6 + j), i * .55 - 8 - (2 if j else 0))
    s.hush.append((end - 16 + n, end))


def exposed(s, bar, bars):
    b = 4 * bar
    dur = bars * 4 * P
    s.put("bed", b, ends(terror.dread(dur, (11, 12, 17), open_=(700, 245), shake=1 / (2 * P)), 8, 320), -6)
    s.put("bed", b, terror.thud(-1), -3)
    s.put("engine", b, ends(hs.motor(P * 6, 176, 12), 12, 220), -7)
    for i in range(bars):
        s.put("steel", b + 4 * i + .5, terror.scrape(.31, 1200, i, 2), -7, .55 * (-1) ** i)
        if i % 2 and i < 4:
            s.put("riff", b + 4 * i + 1.5, blade(13, 1.8, -1, False), -10)
        if i >= 4:
            for j in range(1 << (i - 4)):
                gap = 4 / (1 << (i - 4))
                s.put("riff", b + 4 * i + j * gap, blade(12 + i % 2, gap * .67, -1, False), -12 + (i - 4) * 2)


def pattern(s, bar, i, mode):
    for j in range(4):
        at = bar + j
        pos = i % 8 * 4 + j
        if pos == 31 and mode == 1:
            s.hush.append((at, at + 1))
            continue
        roll = {15: 2, 29: 2, 30: 3}.get(pos, 1)
        if mode == 2 and pos in (7, 22):
            roll = 2
        step = 1 if pos in (6, 7, 14, 22, 27, 28) else -2 if pos in (12, 13, 23) else 0
        for r in range(roll):
            b = at + r / roll
            s.put("kick", b, driver(mode, step, 1 / roll), -1.6 if r else 0)
            s.kicks.append((b, .8 if r else 1))
        if roll == 1:
            s.put("hats", at + .5, hs.hat(.16, j + 4), -2 if j == 2 else 0, .2 * (-1) ** j)
        if j % 2 and (i % 8 >= 2 or mode == 2):
            s.put("snare", at + .022, hs.clap(13 + j))
        if i % 8 >= 4:
            s.put("hats", at + .75, hs.hat(.05, j + 11, False), -4, -.4)
            s.put("hats", at + .25, hs.hat(.05, j + 7, False), -7, .4)
            s.put("steel", at + .018, terror.ride(j), -5)
        if pos % 8 in (1, 4, 6):
            s.put("steel", at + .75, terror.scrape(.07, 1800, j, .6), -1, .35 * (-1) ** j)


def hook(s, b, mode, variation):
    calls = [(.5, 0, .84), (1.5, 0, .35), (2.25, 1, .46), (3.5, 0, 1.2)]
    answer = [(5.5, -2, .45), (6.25, 0, .42)]
    if variation:
        answer = [(5.25, 1, .32), (5.75, 1, .32), (6.5, 0, 1.16)]
    for at, step, beats in calls + answer:
        if (mode == 1 and at < 3) or (mode == 2 and at >= 4):
            continue
        s.put("riff", b + at, blade(step + 12, beats, -1.6 if beats > 1 else 0, False))
    if mode == 1 and not variation:
        s.put("riff", b, blade(18, 2.8, -6, True))
    if mode == 2:
        s.put("riff", b + 4.75, blade(13, 1.95 if variation else .48, -1, True), -2)


@functools.cache
def alarm():
    f = ROOT * 4
    return hs.hoover([(0, 2.8, f), (3.5, .42, f), (4.25, .48, f * 1.05946), (5, 1.6, f)], P, rise=3, top=4800)


@functools.cache
def cut():
    f = ROOT * 3
    return hs.screech([(0, .45, f, -2), (.75, .48, f, -2), (1.5, 1.3, f, -7)], P, talk=.52)


def drop(s, bar, modes):
    for block, mode in enumerate(modes):
        b = 4 * bar + 16 * block
        for i in range(4):
            pattern(s, b + i * 4, i + 4 * (block % 2), mode)
        if block % 2 == 0:
            s.put("air", b, hs.crash(1.7, bar + block))
            s.put("bed", b, ends(terror.dread(15 * P, (11, 17.1), open_=(200, 860)), 70, 180))
        else:
            s.put("air", b + 12, ends(hs.rush(P * 4, 520, 8400), 15, 30), -4)
        if bar == 68 and block == 0:
            s.put("alarm", b + 5, cut(), -1)
        elif block == 2:
            s.put("riff", b + .5, blade(13, 3.25, -13, False))
            s.put("riff", b + 6.5, blade(18, .8, -6, True))
        else:
            hook(s, b, mode, False)
        if block == 1 or (block == 3 and bar == 68):
            s.put("alarm", b + 8, alarm())
        else:
            hook(s, b + 8, mode, True)
        if mode == 1 or block == 4:
            s.put("alarm", b + 4.5, cut(), -3)
        if bar == 68 and block < 4:
            s.put("air", b, ends(hs.rush(P * 8, 8200, 490), 4, 150), -3)
            for j in (2, 6, 10, 14):
                s.put("snare", b + j, hs.snare(-4), 2)
            if block in (1, 3):
                for j in (3, 5, 11, 13):
                    s.put("steel", b + j + .5, terror.ride(j), -2)


def score():
    s = terror.Song(BPM, 88)
    s.loop = 9
    s.sections = [(1, "intro"), (5, "build"), (9, "drop"), (25, "break"), (29, "build"),
                  (33, "drop"), (57, "break"), (65, "build"), (69, "drop")]
    s.put("bed", 0, ends(terror.dread(16 * P, (11, 12, 17.1), open_=(270, 840)), 4, 60), -3)
    for b in (0, 2, 4, 6, 8, 9, 10, 11, 12, 13, 14, 15):
        s.put("kick", b, eq(driver(0, 0, 1), ("lp", 650 + b * 220, 2)), -3)
        s.kicks.append((b, 1))
    hook(s, 8, 0, False)
    warning(s, 4, 0)
    drop(s, 8, [0, 0, 1, 1])
    exposed(s, 24, 4)
    warning(s, 28, 1)
    drop(s, 32, [1, 1, 0, 1, 2, 2])
    exposed(s, 56, 8)
    warning(s, 64, 2)
    drop(s, 68, [2, 2, 1, 2, 0])
    return s


def layers(s):
    mix = {
        "kick": (-10.7, None, (.55, -16, 105, 3400)),
        "riff": (-16.8, (6, .033, .115), (1.56, -9, 260, 5100)),
        "alarm": (-16, (5, .042, .12), (1.86, -8, 290, 5200)),
        "bed": (-24, (7, .065, .17), None),
        "engine": (-18, (5, .04, .14), (.85, -12, 220, 4200)),
        "air": (-23, (3, .04, .14), None),
        "hats": (-22, None, None),
        "steel": (-23, (3, .025, .09), (.64, -10, 760, 6900)),
        "roll": (-17, None, (.65, -12, 490, 6000)),
        "snare": (-19, None, (.85, -9, 420, 5900)),
    }
    riff = s.bus["riff"]
    riff += hs.echo(riff, .75 * P, .45, 4, 390, 4300) * g(-11)
    return terror.layers(s, mix)
