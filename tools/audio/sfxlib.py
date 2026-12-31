"""Shared by the sfx_*.py recipe files: registers a recipe per sound id and finishes what it returns.

A recipe returns a list of variations. `mix` is how loud the sound should be in the game (LUFS over 200 ms, at the
distance where nothing is attenuated); the files themselves are all levelled to `lufs`, and the difference becomes "db"
in sfx.json. So the balance of the whole game is the `mix` column, and it can be tuned in the json without a rebuild."""
import functools

import numpy as np

import dsp
from dsp import (adsr, bell, bell_tone, bp, cat, comp, env_db, even, events, fade, g, hp, level, limit, load, loop, loop_noise,  # noqa: F401
                 loud, loud_mean, lp, mix, noise, norm, pad, pitch_env, rate, reverb, rng, sat, semi, shape, shelf, silence, stretch,
                 sweep, t_axis, texture, thump, trim, SR)

REG = {}
ORDER = []


def sfx(id, mix, lufs=None, pitch_var=0.06, voices=6, range_m=60, bus="sfx", loop=False, start=-30.0, end=-50.0, out=None,
        limit_db=6.0, low=28.0, q=None, rel=None, lead=0.0):
    """Register a recipe. out: fade-out in ms (default: a tenth of the sound, at least 8 ms). low: rumble cut in Hz.
    rel: how much louder or quieter than the group each file is, for ids whose files are steps of one scale.
    lead: seconds of silence before the sound, for one that is started together with another and has to come after it."""
    def deco(fn):
        REG[id] = dict(fn=fn, mix=mix, lufs=lufs if lufs is not None else (-20.0 if loop else -16.0), pitch_var=pitch_var, voices=voices,
                       range_m=range_m, bus=bus, loop=loop, start=start, end=end, out=out, limit_db=limit_db, low=low, q=q, rel=rel, lead=lead)
        ORDER.append(id)
        return fn
    return deco


def finish(x, m):
    x = np.asarray(x, dtype=np.float32)
    if m["loop"]:
        # filter a doubled copy so the join stays perfect
        n = len(x)
        x = hp(np.tile(x, 2), m["low"])[n:]
        return level(x, m["lufs"], steady=True, max_limit_db=m["limit_db"])
    x = hp(x, m["low"])
    x = trim(x, m["start"], m["end"])
    ms = 1000.0 * len(x) / SR
    x = fade(x, 0.7, m["out"] if m["out"] is not None else max(8.0, ms * 0.12))
    x = level(x, m["lufs"], max_limit_db=m["limit_db"])
    return np.concatenate([np.zeros(int(m["lead"] * SR), np.float32), x]) if m["lead"] else x


# --- helpers for recipes -------------------------------------------------------------------------------------------

def seg(key, a=None, b=None, r=1.0, out=None, inn=0.0, ch="auto"):
    """A piece of a source, sped up or slowed down like tape, with a short fade so cutting it never clicks."""
    x = load(key, a, b, ch)
    if r != 1.0:
        x = rate(x, r)
    return fade(x, inn, out if out is not None else min(12.0, 200.0 * len(x) / SR))


def hit(key, a=None, b=None, r=1.0, start=-26.0, end=-46.0, out=None):
    """Like seg, but trimmed to the first hard transient."""
    x = load(key, a, b)
    if r != 1.0:
        x = rate(x, r)
    x = trim(x, start, end)
    return fade(x, 0.5, out if out is not None else min(30.0, 250.0 * len(x) / SR))


def at(x, lufs):
    """Level a layer to a loudness before mixing, so layer gains mean something. No limiting."""
    return (np.asarray(x, dtype=np.float32) * g(lufs - loud(x))).astype(np.float32)


def stack(*layers):
    """Mix layers given as (signal, start s, loudness): each one is levelled first."""
    return mix(*[(at(s, l), t, 0.0) for s, t, l in layers])


def tilt(x, db):
    """Brighter (+) or darker (-) around 1 kHz."""
    return shelf(shelf(x, 1000, db / 2, True, 0.6), 1000, -db / 2, False, 0.6)


def noloop(x, sec, xf=0.4, corr=False):
    """Loop of an exact length from the start of x (needs sec + xf seconds of sound)."""
    n = int(round(sec * SR))
    k = int(xf * SR)
    if len(x) < n + k:
        raise ValueError("needs %.2f s, has %.2f" % (sec + xf, len(x) / SR))
    return loop(x[: n + k], xf, corr)


def cached(fn):
    return functools.lru_cache(maxsize=None)(fn)


def firm(x, want=18.5):
    """A crack of 5 ms reads much quieter than its peak. Press it until the peak is no more than `want` dB above the loudness."""
    x = np.asarray(x, dtype=np.float32)
    for _ in range(14):
        if dsp.peak_db(x) - loud(x) <= want:
            break
        x = sat(x, 3.0)
    return x
