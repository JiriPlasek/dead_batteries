"""The back room, and what it does to the table."""
import numpy as np

import dsp
from sfxlib import *  # noqa: F401,F403
from sfxlib import at, hit, noloop, seg, sfx, stack, tilt


@sfx("neon_buzz_loop", mix=-36, loop=True, bus="room", range_m=8, voices=4, pitch_var=0.0)
def neon_buzz_loop():
    sec = 6.0
    x = noloop(even(hp(load("street_buzz2", 6, 14), 90), 0.8), sec, 1.0)
    t = np.arange(len(x)) / SR
    tube = sum(a * np.sin(2 * np.pi * 100 * k * t + p) for k, a, p in ((1, 0.5, 0), (2, 1.0, 1), (3, 0.5, 2), (4, 0.7, 0.4), (6, 0.45, 1.1), (8, 0.3, 0.2), (12, 0.2, 2.0), (16, 0.12, 0.7)))
    # a tube that is thinking about it
    flick = np.ones(len(x))
    for a, b, d in ((1.31, 1.36, 0.45), (1.42, 1.45, 0.6), (4.05, 4.12, 0.4)):
        flick[int(a * SR):int(b * SR)] = d
    flick = np.convolve(np.pad(flick, 200, mode="wrap"), np.hanning(200) / np.hanning(200).sum(), "same")[200:-200]
    return [stack((x, 0, -20), (tube.astype(np.float32) * flick, 0, -25)) * 1.0]


@sfx("fridge_hum_loop", mix=-36, loop=True, bus="room", range_m=10, voices=1, pitch_var=0.0)
def fridge_hum_loop():
    a = noloop(even(load("fridge_rhythm", 12.0, 23.5), 1.2), 9.0, 1.5)
    return [a]


@sfx("lamp_swing", mix=-28, bus="room", range_m=12, voices=2, pitch_var=0.05)
def lamp_swing():
    out = []
    for a, b, r in ((0.0, 1.5, 1.0), (2.6, 4.9, 1.1), (0.0, 1.5, 0.88)):
        out.append(reverb(seg("metal_creak13", a, b, r, out=250, inn=20), "room", -15)[: int((b - a) / r * SR) + int(0.15 * SR)])
    return out


@sfx("chair_scrape", mix=-24, bus="room", range_m=14, voices=2, pitch_var=0.06)
def chair_scrape():
    return [reverb(seg("chair_fiber", a, b, r, out=90, inn=8), "room", -15)[: int((b - a) / r * SR) + int(0.15 * SR)] for a, b, r in ((0.0, 0.9, 1.0), (2.2, 3.1, 0.95), (3.3, 4.0, 1.0), (5.3, 6.1, 0.92))]


@sfx("beer_open", mix=-24, bus="room", range_m=14, voices=2, pitch_var=0.04)
def beer_open():
    cap = stack((seg("beercap", 1.44, 1.62, 1.0, out=60), 0, -18), (hit("bottlecaps", 0.24, 0.5, 1.0, start=-16), 0.32, -27))
    can = stack((hit("cola_open", 0.0, 0.5, 1.0, start=-20, out=200), 0, -18), (seg("can_open_pour", 1.0, 1.6, 1.0, out=200), 0.05, -24))
    big = seg("bf002", 0.0, 0.95, 1.0, out=250)
    return [reverb(x, "room", -17)[: len(x) + int(0.12 * SR)] for x in (cap, can, big)]


# --- table events: everything here is heard from the size of a toy car ---------------------------------------------

@sfx("table_bump", mix=-13, lufs=-14, bus="room", range_m=600, voices=1, pitch_var=0.04, limit_db=8, low=24)
def table_bump():
    out = []
    for i, k in enumerate(("wood_hard1", "plank_drop2", "table")):
        slab = hit("wood_hard1" if k == "table" else k, 0.0, 1.2, 0.45 + 0.06 * i, start=-12, out=300)
        rattle = seg("rebuild_ducts", 4.0 + 6 * i, 5.4 + 6 * i, 0.9, out=700) * np.exp(-np.arange(int(1.4 / 0.9 * SR) + 1)[: len(seg("rebuild_ducts", 4.0 + 6 * i, 5.4 + 6 * i, 0.9))] / SR / 0.5)
        things = seg("dice_roll", 0.1, 0.7, 0.6, out=300)
        x = stack((slab, 0, -14), (thump(74 - 4 * i, 25, 1.0, 0.26), 0, -12), (seg("boom_dist2", 0, 2.0, 0.9, out=1100), 0, -18), (rattle, 0.03, -24), (things, 0.10, -27))
        out.append(reverb(x, "big", -14)[: int(2.2 * SR)])
    return out


@sfx("sneeze_giant", mix=-9, lufs=-11, bus="room", range_m=900, voices=1, pitch_var=0.0, limit_db=8, low=24, start=-40)
def sneeze_giant():
    """Two warnings, then the weather. The blast is at 2.55 s; 5 s long."""
    r = 0.62
    in1 = tilt(seg("breath_int", 6.4, 7.0, r, out=120, inn=30), -2)
    in2 = tilt(seg("breath_strong", 0.35, 1.25, r * 1.05, out=60, inn=60), -2)
    t = 2.55
    shout = tilt(seg("orc_vo4", 0.05, 0.5, 0.75, out=120), -1)
    man = tilt(seg("david3", 1.0, 1.45, 0.55, out=150), -2)
    n = int(1.5 * SR)
    e = np.minimum(np.arange(n) / (0.012 * SR), 1) * np.exp(-np.arange(n) / SR / 0.32)
    blast = bp(noise(1.5, 401, 0.6), 60, 5200) * e
    spit = lp(seg("aerosol", 0.2, 1.1, 0.7, out=700), 6000)
    drops = seg("guts4", 0.3, 2.2, 0.8, out=1200, inn=60)
    gust = seg("whoosh_gust", 1.0, 3.5, 0.75, out=1500, inn=30)
    x = stack((in1, 0.0, -21), (in2, 0.95, -18), (blast.astype(np.float32), t, -12), (shout, t - 0.03, -14), (man, t - 0.05, -15), (spit, t + 0.02, -19), (thump(80, 24, 1.3, 0.35), t, -11), (gust, t, -17), (drops, t + 0.15, -24))
    return [fade(reverb(x, "big", -11)[: int(5.6 * SR)], 0, 1200)]


@sfx("liquid_spill", mix=-15, lufs=-15, bus="room", range_m=600, voices=1, pitch_var=0.0, low=30)
def liquid_spill():
    """A glass goes over, and then the flood arrives. 4 s."""
    knock = hit("wineglass_hit", 1.08, 2.2, 0.55, start=-14, out=400)
    slosh = seg("rd_water:splash_05", None, None, 0.45, out=400)
    slosh2 = seg("smartsplash", 0.06, 0.7, 0.42, out=400)
    pour = seg("ginger_pour", 0.3, 3.3, 0.6, out=1800, inn=100)
    fizz = texture(even(hp(load("can_open_pour", 3.0, 5.5), 2500), 0.3), 3.0, 0.5, 402)
    x = stack((knock, 0, -19), (thump(90, 36, 0.6, 0.15), 0.05, -17), (slosh, 0.28, -15), (slosh2, 0.42, -17), (pour, 0.4, -18), (fade(fizz, 400, 1500), 0.7, -27), (thump(60, 28, 1.0, 0.3), 0.32, -17))
    return [fade(reverb(x, "big", -15)[: int(4.4 * SR)], 0, 1200)]


@sfx("power_cut", mix=-16, lufs=-16, bus="room", range_m=600, voices=1, pitch_var=0.0)
def power_cut():
    """Breaker, everything winds down, silence. 2.6 s."""
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    f = 100 * np.interp(t, [0, 0.1, 1.0, 2.2], [1, 0.97, 0.45, 0.12])
    ph = 2 * np.pi * np.cumsum(f) / SR
    hum = sum(a * np.sin(k * ph) for k, a in ((1, 1), (2, 0.7), (3, 0.4), (4, 0.35), (6, 0.2), (8, 0.12))) * np.exp(-t / 0.75)
    clunk = hit("breaker_on", 0.04, 0.9, 0.75, start=-14, out=300)
    neon = seg("bugzap", 0.0, 0.3, 0.8, out=150)
    fridge = fade(rate(load("latches4", 0.05, 0.25), 0.5), 0.5, 150)
    x = stack((clunk, 0, -16), (thump(110, 45, 0.4, 0.1), 0, -17), (hum.astype(np.float32), 0.02, -18), (neon, 0.03, -24), (fridge, 1.75, -25))
    return [reverb(x, "room", -14)[: int(2.7 * SR)]]


@sfx("table_creak", mix=-20, bus="room", range_m=700, voices=2, pitch_var=0.05, low=35)
def table_creak():
    out = []
    for k, a, b, r in (("wood_creak_tree5", 0.4, 2.2, 0.62), ("floor_creak4", 2.85, 4.4, 0.6), ("creak39", 0.0, 1.6, 0.6), ("wood_creak_tree5", 1.9, 3.3, 0.55)):
        x = seg(k, a, b, r, out=400, inn=30)
        out.append(reverb(stack((x, 0, -18), (thump(48, 30, 1.2, 0.4), 0.1, -26)), "big", -15)[: int(((b - a) / r + 0.4) * SR)])
    return out


@sfx("table_collapse", mix=-7.5, lufs=-10, bus="room", range_m=1500, voices=1, pitch_var=0.0, limit_db=9, low=22, start=-44)
def table_collapse():
    """End of act 2: a leg goes (0), a pause, the other leg (1.3 s), and then all of it (2.2 s). 9 s."""
    crack1 = hit("wood_break_small", 0.8, 2.6, 0.55, start=-16, out=400)
    crack2 = hit("wood_break_small", 6.3, 8.4, 0.5, start=-16, out=400)
    creak = seg("creak39", 2.0, 4.0, 0.7, out=300, inn=60)
    big = 2.2
    smash = hit("piano_smash", 0.04, 1.4, 0.55, start=-14, out=700)
    slide = seg("stone_house", 0.5, 6.0, 0.75, out=2500, inn=30)
    quake = seg("earthquake3", 8.0, 14.5, 0.9, out=3000, inn=60)
    x = stack((crack1, 0, -17), (thump(80, 30, 0.8, 0.2), 0, -15), (creak, 0.35, -20), (crack2, 1.3, -15), (thump(74, 28, 0.9, 0.25), 1.3, -14), (seg("ex_big02", 0.0, 6.0, 0.8, out=3000), big, -13), (smash, big, -13),
              (thump(56, 18, 2.4, 0.7), big, -10), (hit("warehouse_crate", None, 1.3, 0.5, start=-12, out=500), big + 0.08, -14), (slide, big + 0.1, -16), (quake, big, -17), (seg("rusty_collapse", 0, 3.0, 0.7, out=1200), big + 0.5, -20),
              (seg("wood_pile22", None, None, 0.6, out=600), big + 1.4, -20), (thump(62, 24, 1.4, 0.4), big + 0.75, -14), (seg("bz_glass4", 0, 1.2, 0.6, out=600), big + 0.35, -23), (seg("soil13", 0.1, 2.8, 0.5, out=2000), big + 1.0, -22))
    return [fade(reverb(x, "big", -14)[: int(9.0 * SR)], 0, 2500)]


@sfx("scenery_rise_loop", mix=-20, loop=True, bus="room", range_m=300, voices=2, pitch_var=0.0)
def scenery_rise_loop():
    """Stage machinery under the table: winch, wood, chain."""
    sec = 5.0
    gear = noloop(even(rate(load("gear_large2", 1, 12), 0.85), 0.6), sec, 1.0)
    wood = texture(even(load("wood_creak_tree5", 0.5, 3.1), 0.4), sec, 0.9, 403, lap=2)
    motor = noloop(even(rate(load("mower3", 1.6, 4.4), 0.42), 0.5), sec, 0.8)
    chain = texture(even(load("chain_scrape", 0.3, 2.3), 0.3), sec, 0.5, 404)
    return [stack((gear, 0, -18), (lp(motor, 2500), 0, -22), (wood, 0, -26), (chain, 0, -27))]


@sfx("cat_meow_giant", mix=-12, lufs=-12, bus="room", range_m=900, voices=1, pitch_var=0.05, limit_db=8, low=30)
def cat_meow_giant():
    """The shop cat has found the table."""
    out = []
    for k, a, b, r in (("cat_blue14", 0.28, 1.02, 0.5), ("cat_fiona63", 0.38, 0.97, 0.46), ("cat_fiona31", 0.0, 0.72, 0.5)):
        x = seg(k, a, b, r, out=200, inn=15)
        sub = lp(rate(x, 0.5)[: len(x)], 260)
        y = stack((tilt(x, -1), 0, -14), (fade(sub, 20, 200), 0, -20))
        out.append(reverb(y, "big", -11)[: int((b - a) / r * SR) + int(1.3 * SR)])
    return out
