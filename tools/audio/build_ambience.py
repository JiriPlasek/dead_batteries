"""Ambience beds: stereo, seamless, game/assets/audio/ambience/amb_*.ogg, listed in sfx.json under the same ids.
python -I tools/audio/build_ambience.py [amb_desert ...]"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
import synth  # noqa: E402
from dsp import SR, bp, even, g, hp, loop, lp, noise, rate, reverb, texture, thump  # noqa: E402

OUT = os.path.join(dsp.ROOT, "game", "assets", "audio", "ambience")
JSON = os.path.join(dsp.ROOT, "game", "audio", "sfx.json")
USED = os.path.join(dsp.HERE, "ambience_used.json")
FILE_LUFS = -24.0


def bed(key, a, sec, xf=2.0):
    """A stretch of a recording as a loop of exactly `sec` seconds, stereo."""
    return loop(dsp.load_stereo(key, a, a + sec + xf), xf, False)[: int(sec * SR)]


def around(x, *steps):
    """Filters and reverb for a loop: run over it twice and keep the second lap, so the start hears the end."""
    n = len(x)
    y = np.concatenate([x, x])
    for fn, *args in steps:
        y = fn(y, *args)
    return y[n:2 * n]


def two(x):
    return np.repeat(np.asarray(x, dtype=np.float32)[:, None], 2, axis=1)


def pan(x, p):
    """-1 left ... 1 right, constant power"""
    t = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(t), x * np.sin(t)], axis=1).astype(np.float32)


def swell(n, seed, lo, hi, parts=4):
    """Slow wandering gain that closes on itself, between lo and hi (dB)."""
    r = dsp.rng(seed)
    t = np.arange(n) / n
    y = sum(r.uniform(0.4, 1) * np.sin(2 * np.pi * (k * t + r.uniform())) for k in range(1, parts + 1))
    y = (y - y.min()) / (y.max() - y.min())
    return g(0) * 10 ** ((lo + (hi - lo) * y) / 20)


def lay(n, layers):
    """[(stereo signal, start s or None for a full-length bed, LUFS), ...] on a circle of n samples. Beds are levelled
    by their average, single events by their loudest moment."""
    out = np.zeros((n, 2), np.float32)
    for x, t, lufs in layers:
        x = x if x.ndim == 2 else two(x)
        x = x * g(lufs - (dsp.loud_mean(x) if t is None else dsp.loud(x)))
        i = (int((t or 0) * SR) + np.arange(len(x))) % n
        np.add.at(out, i, x.astype(np.float32))
    return out


def wet(x, kind, db):
    return reverb(x, kind, db)


def amb_desert():
    """Wind over dry ground, one cicada that has been told about the budget, a loose sign."""
    sec, n = 52, 52 * SR
    sign = dsp.load("sign_wind")
    far = lambda a, b, r=1.0: wet(lp(hp(rate(sign[int(a * SR):int(b * SR)], r), 250), 2600), "canyon", -2)  # noqa: E731
    cic = loop(dsp.load("cicada_noon", 0.2, 54.2), 2.0, False)[:n]
    cic = around(cic, (hp, 2500), (lp, 7000), (wet, "outdoor", -3)) * swell(n, 11, -14, 0, 3)
    return lay(n, [
        (bed("desert_loop61", 1.0, sec), None, -26),
        (around(bed("desert_soft", 3.0, sec), (hp, 55), (lp, 2500)), None, -31),
        (pan(cic, 0.45), None, -41),
        (pan(far(4.0, 6.6), -0.6), 8.5, -36), (pan(far(16.4, 18.6), -0.55), 30.0, -34), (pan(far(19.4, 21.2, 0.9), -0.65), 41.5, -38),
    ])


def amb_alien_night():
    """Crickets, a transformer, a radio nobody is on, and something underneath that is not wind."""
    sec, n = 56, 56 * SR
    t = np.arange(n) / SR
    cr = loop(dsp.load("sutton_cricket", 7.0, 37.0), 2.0, False)
    cr = around(np.tile(cr, 2)[:n], (bp, 3300, 9000, 3))
    kig = around(bed("kiger_night", 262, sec), (bp, 2800, 8000, 3))
    pad_ = bed("alien_scape2", 3.2, sec, 4.0)
    stat = texture(even(bp(dsp.load("radio_static3", 1, 25), 500, 4500), 0.5), sec, 0.8, 21)
    stat = stat * swell(n, 22, -26, 0, 5)
    p = 0.7 * np.sin(2 * np.pi * 2 * t / sec)
    stat2 = np.stack([stat * np.cos((p + 1) * np.pi / 4), stat * np.sin((p + 1) * np.pi / 4)], axis=1)
    hum = sum(a * np.sin(2 * np.pi * f * t + q) for f, a, q in ((60, 0.8, 0), (120, 1, 1), (180, 0.4, 2), (240, 0.5, 0.4), (360, 0.25, 1), (480, 0.12, 2)))
    tone = synth.theremin_loop(sec, 330, 23, 0.1) * swell(n, 24, -30, 0, 4)
    call = wet(lp(rate(dsp.load("alien_sig2", 0.0, 3.4), 0.5), 1800), "canyon", 0)
    ping = wet(lp(rate(dsp.load("metal_creak13", 2.6, 4.8), 0.6), 1500), "canyon", 0)
    return lay(n, [
        (pad_, None, -29), (pan(cr, -0.35), None, -39), (kig, None, -42), (stat2.astype(np.float32), None, -43), (pan(hum.astype(np.float32), 0.5), None, -44), (pan(around(tone, (wet, "canyon", 0)), 0.1), None, -50),
        (pan(call, 0.6), 19.0, -38), (pan(ping, -0.7), 39.0, -39),
    ])


def _steps(count, gap, seed):
    """Somebody heavy walking about, one floor up from a beetle's point of view."""
    r = dsp.rng(seed)
    x = np.zeros(int((count * gap + 1.2) * SR), np.float32)
    for i in range(count):
        s = dsp.mix((lp(dsp.load("fall_wood", 0.0, 0.5), 220) * 0.8, 0, 0), (thump(68 + r.uniform(-4, 4), 34, 0.35, 0.08), 0, -3))
        k = int((i * gap + r.uniform(-0.03, 0.03) + 0.05) * SR)
        m = min(len(s), len(x) - k)
        x[k:k + m] += s[:m] * r.uniform(0.7, 1.0)
    return wet(x, "big", -6)


def amb_floor():
    """The same room, heard from the skirting board."""
    sec, n = 48, 48 * SR
    fr = around(bed("fridge_rhythm", 12, sec), (lp, 420), (hp, 60))
    dl = noise(sec + 2, 31, 1.0), noise(sec + 2, 32, 1.0)
    draft = np.stack([loop(lp(hp(d, 45), 330), 2.0, False)[:n] for d in dl], axis=1) * swell(n, 33, -7, 0, 5)[:, None]
    slit = loop(bp(noise(sec + 2, 34), 395, 450, 3), 2.0, False)[:n] * swell(n, 35, -18, 0, 6)
    telly = around(bed("pub_walla14", 14, sec), (hp, 120), (lp, 420))
    rain = around(bed("rain_shed", 110, sec), (lp, 700))
    creak = wet(lp(dsp.load("floor_creak4", 2.85, 4.5), 1000), "big", -4)
    return lay(n, [
        (draft, None, -32), (fr, None, -32), (rain, None, -38), (telly, None, -41), (pan(slit, 0.6), None, -44),
        (pan(_steps(5, 0.66, 36), -0.4), 12.5, -29), (pan(creak, -0.3), 16.3, -34), (pan(_steps(4, 0.7, 37), 0.35), 34.0, -31),
    ])


def amb_room():
    """Back room of a model shop, quarter to one: rain, fridge, a road, a clock, and the leak."""
    sec, n = 72, 72 * SR
    fr = around(bed("fridge_rhythm", 14, sec), (hp, 60))
    rain = around(bed("rain_shed", 100, sec), (hp, 130), (lp, 5200))
    road = around(bed("motorway_night", 6, sec, 5.0), (lp, 750))
    tick = dsp.trim(dsp.load("gear_click3"), -14, -30)[: int(0.06 * SR)]
    ticks = np.zeros(n, np.float32)
    for i in range(sec):
        x = lp(rate(tick, 0.62 if i % 2 else 0.70), 3200)
        k = i * SR
        ticks[k:k + len(x)] += dsp.fade(x, 0.5, 15) * (0.8 if i % 2 else 1.0)
    ticks = wet(np.concatenate([ticks, np.zeros(SR, np.float32)]), "room", -5)
    ticks[: len(ticks) - n] += ticks[n:]
    layers = [(rain, None, -30), (fr, None, -36), (road, None, -36), (pan(ticks[:n], 0.55), None, -53)]
    for i, (t, r) in enumerate(((5.2, 1.0), (13.9, 0.94), (22.4, 1.02), (31.0, 0.97), (39.7, 1.0), (48.1, 0.95), (56.9, 1.03), (65.5, 0.98))):
        d = dsp.trim(dsp.load("rd_100sfx:plop_0%d" % (1 + i % 2)), -20, -40)
        layers.append((pan(wet(rate(d, 1.15 * r), "room", -3), -0.6), t, -39))
    return lay(n, layers)


def underground(freq, cutoff, flutter):
    n = 48 * SR
    t = np.arange(n) / SR
    hum = np.tanh(2 * np.sin(2 * np.pi * freq * t))
    air = around(bed("fridge_rhythm", 10, 48), (hp, 70), (lp, cutoff))
    air *= swell(n, freq, -flutter, 0, 9)[:, None]
    return [(air, None, -31), (pan(hum * swell(n, 49, -5, 0), .3), None, -42)]


def amb_shelter():
    pipe = wet(rate(dsp.load("t_pipe_hit"), .67), "big", -2)
    crash = wet(lp(rate(dsp.load("fall_metal"), .74), 950), "big", 1)
    return lay(48 * SR, underground(120, 1550, 7) + [
        (pan(pipe, -.5), 7, -37), (pan(pipe, -.5), 7.68, -42),
        (pan(crash, .6), 31.7, -34)])


def amb_sublevel():
    air = np.stack([loop(bp(noise(50, i), 170, 3900), 2, False) for i in (82, 83)], axis=1)
    glass = wet(lp(rate(dsp.load("wineglass_hit"), .52), 1250), "room", -4)
    return lay(48 * SR, underground(100, 240, 1) + [
        (air, None, -32), (pan(glass, .36), 13, -38),
        (pan(rate(glass, .82), -.4), 35, -41)])


def amb_skirting():
    room = around(bed("pub_walla14", 22, 48), (lp, 320))
    wood = wet(lp(dsp.load("floor_creak4", 2.85, 4.5), 1450), "room", -6)
    foot = dsp.trim(dsp.load("fall_wood"), -20, -35)
    steps = [(pan(rate(foot, 2.6 + i % 3 * .24), p * (i - 3)), start + .124*i, -40 - i % 3)
             for start, p in ((9, .18), (34, -.15)) for i in range(7)]
    return lay(48 * SR, underground(50, 350, 4) + steps + [
        (room, None, -36), (pan(wood, -.5), 17, -34), (pan(rate(wood, .68), .3), 41, -37)])


MIX = {"amb_desert": -34, "amb_alien_night": -33, "amb_floor": -33, "amb_room": -32}
MIX.update(amb_shelter=-33, amb_sublevel=-34, amb_skirting=-33)


def main():
    js = json.load(open(JSON, encoding="utf-8"))
    used = json.load(open(USED, encoding="utf-8")) if os.path.exists(USED) else {}
    os.makedirs(OUT, exist_ok=True)
    for id in sys.argv[1:] or list(MIX):
        dsp.used.clear()
        x = globals()[id]()
        x = x * g(FILE_LUFS - dsp.loud_mean(x))
        if dsp.peak_db(x) > -1.5:
            x = dsp.limit(np.concatenate([x, x]), -1.5)[len(x):]
        dsp.write_ogg(os.path.join(OUT, id + ".ogg"), x, 5.0)
        used[id] = sorted(dsp.used)
        js[id] = {"files": ["res://assets/audio/ambience/%s.ogg" % id], "db": round(MIX[id] - FILE_LUFS, 1), "pitch_var": 0.0, "max_voices": 1, "range_m": 0, "bus": "room", "loop": True}
        print("%-18s %.1f s  %.1f LUFS  peak %.1f  seam %s" % (id, len(x) / SR, dsp.loud_mean(x), dsp.peak_db(x), "%.2f / %.1f dB" % dsp.seam(x)), flush=True)
        with open(JSON + ".tmp", "w", encoding="utf-8", newline="\n") as f:
            f.write("{\n" + ",\n".join("%s: %s" % (json.dumps(k), json.dumps(v)) for k, v in js.items()) + "\n}\n")
        os.replace(JSON + ".tmp", JSON)
        json.dump(used, open(USED, "w", encoding="utf-8", newline="\n"), indent=1)


if __name__ == "__main__":
    main()
