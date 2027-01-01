"""The back room, and what it does to the table."""
import numpy as np

import dsp
from sfxlib import *  # noqa: F401,F403
from sfxlib import at, firm, hit, noloop, seg, sfx, stack, tilt



@sfx("ash_tap", mix=-15, bus="room", range_m=600, voices=1, pitch_var=.025, end=-95, out=26)
def ash_tap():
    takes = []
    for i, gap in enumerate((.124, .143, .133)):
        layers = []
        for j, t in enumerate((0, gap)):
            a = .12 + .38 * i + .18 * j
            knock = hit("wood_hard1", 0, .14, 1.12 + .06*i - .09*j, out=75)
            leaf = seg("paper_crumple", a, a+.28, 1.24, out=115)
            layers.extend([(lp(knock, 3200), t, -17-2*j), (lp(leaf, 6900), t, -24-j)])
        takes.append(stack(*layers)[:int(.35*SR)])
    return takes


@sfx("ash_land", mix=-32, bus="room", range_m=90, voices=6, pitch_var=.065, end=-95, out=110)
def ash_land():
    takes = []
    for i in range(4):
        a = .08 + .52*i
        b = 1 + 2.2*i
        body = seg("paper_crumple", a, a+.21, .53+.04*i, out=240)
        grit = seg("paper_crumple", a+.19, a+.51, 1.31, out=135)
        steam = seg("air_nail", 1.338, 1.85, .65+.02*i, inn=45, out=390)
        spit = seg("fire_crackle", b, b+1, 1.15, inn=30, out=320)
        takes.append(stack((lp(body, 1550), 0, -17), (grit, .043, -23),
                           (hp(steam, 1450), .095, -26), (spit, .12, -24))[:int(.9*SR)])
    return takes


@sfx("ash_burn_loop", mix=-37, loop=True, bus="room", range_m=45, voices=1, pitch_var=0)
def ash_burn_loop():
    embers = dsp.rate(load("fire_crackle", .5, 11), 1.19)
    return [noloop(lp(hp(embers, 260), 6400), 7.5, .85)]


@sfx("table_rattle", mix=-18, lufs=-18, bus="room", range_m=900, voices=1, pitch_var=0, start=-110, end=-100, out=5)
def table_rattle():
    """Align the strongest contacts to the steps, with smaller loose objects between them."""
    import soundfile as sf
    from scipy.signal import resample_poly
    from pathlib import Path

    source, sr = sf.read(Path(__file__).with_name("table_rattle_source.wav"), always_2d=True)
    takes = []
    for speed, order in ((100, [0, 1, 2, 3, 4]), (85, [2, 0, 4, 1, 3])):
        x = resample_poly(source.mean(axis=1), SR * 100, sr * speed)
        grains = []
        for a, b in ((.25, .6), (1, 1.4), (1.8, 2.4), (3.6, 4.2), (5, 5.7)):
            lo, hi = [round(t * SR * 100 / speed) for t in (a, b)]
            peak = lo + np.argmax(abs(x[lo:hi]))
            grains.append(fade(x[peak - 441:peak + 15435] / abs(x[peak]), 6, 120))
        y = np.zeros(round(2.45 * SR))
        def contact(t, i, gain):
            pos = round(t * SR) - 441
            grain = grains[order[i % 5]][:len(y) - pos]
            y[pos:pos + len(grain)] += gain * grain

        for i, t in enumerate((.010, .087, .154, .253, .31, .423, .58, .69, .81, .89, 1.01, 1.05, 1.16,
                               1.35, 1.48, 1.59, 1.76, 1.79, 1.87, 1.97, 2.09, 2.16, 2.21, 2.26, 2.31, 2.35, 2.39)):
            contact(t, i + 2, .055 + .32 * (t / 2.45) ** 3)
        for i, (t, gain) in enumerate(zip((.2, .95, 1.7, 2.431), (.32, .51, .74, 1.1))):
            contact(t, i, gain)
            contact(t + .012, i + 1, gain * .58)
        takes.append(np.pad(fade(y, out_ms=7), (0, 441)))
    return takes


@sfx("sneeze_gale", mix=-18, lufs=-17, bus="room", range_m=900, voices=1, pitch_var=0, start=-110, end=-100)
def sneeze_gale():
    takes = []
    t = np.arange(5 * SR) / SR
    for r, delay in ((0.71, 0.0), (0.82, 0.23)):
        air = even(seg("whoosh_gust", 0.1 + delay, 3.6, r * 0.74), 0.18)
        grit = seg("bike_gravel", delay, 3.4, r + 0.35, inn=170, out=650)
        x = stack((dsp.lp(air, 3100), 0, -17), (dsp.lp(grit, 5200), 0.19, -26),
                  (seg("paper_slide", r=r, out=120), 0.52 + delay, -29),
                  (seg("paper_flick", r=r + 0.25, out=190), 1.64 - delay, -30),
                  (seg("paper_a4", r=r, out=210), 2.45 + delay, -32))
        shape = np.interp(t, [0, .38, 1.3, 2.9, 4, 5], [0, 1, .84, .93, .32, 0])
        takes.append((x[:len(t)] * shape).astype(np.float32))
    return takes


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


@sfx("strip_light_hum_loop", mix=-37, loop=True, bus="room", range_m=9, voices=4, pitch_var=0.0)
def strip_light_hum_loop():
    """A pair of tubes on British mains: 100 hertz and what sits on top of it, and the choke fizzing."""
    sec = 10.0
    hum = noloop(even(load("g_school_light", 5.0, 16.6), 0.8), sec, 1.2, True)
    n = len(hum)
    fizz = noloop(even(hp(load("g_tube", 30.0, 42.0), 2600, 4), 0.25), n / SR, 1.0)
    t = np.arange(n) / SR
    comb = sum(a * np.sin(2 * np.pi * round(f * n / SR) * SR / n * t + p) for f, a, p in ((100, 0.7, 0.2), (200, 1.0, 1.3), (300, 0.35, 0.4), (400, 0.4, 2.2), (600, 0.22, 0.9), (800, 0.12, 0.1), (1200, 0.07, 1.7)))
    return [stack((hum, 0, -20), (fizz, 0, -29), (comb.astype(np.float32), 0, -25))]


@sfx("strip_light_flicker", mix=-28, bus="room", range_m=14, voices=2, pitch_var=0.05, start=-34)
def strip_light_flicker():
    """The tube goes out and has to be asked twice. Tinks of the starter, and hum in between."""
    k = "g_school_light"
    out = []
    for i, tinks in enumerate(((0.0, 0.17, 0.52), (0.0, 0.08, 0.13, 0.61), (0.0, 0.36), (0.0, 0.05, 0.29, 0.34, 0.83))):
        L = []
        for j, t in enumerate(tinks):
            L.append((hit("kenney_rpg:metalClick", None, None, 1.7 + 0.12 * j, start=-12, end=-30)[: int(0.05 * SR)], t, -33 - 1.5 * (j % 2)))
            L.append((hp(hit(k, 2.284, 2.544, 1.0 + 0.05 * i + 0.04 * j, start=-14, end=-40, out=90), 500), t + 0.002, -24 - 2.0 * (j % 3)))
            if j + 1 < len(tinks):
                L.append((seg(k, 2.82, 2.82 + min(0.30, tinks[j + 1] - t), 1.0, out=30, inn=8), t + 0.01, -28))
        x = stack(*L, (seg(k, 2.80, 3.70, 1.0, out=350, inn=20), tinks[-1] + 0.03, -27))
        out.append(reverb(firm(x, 17.5), "room", -17)[: int((tinks[-1] + 0.95) * SR)])
    return out


@sfx("lamp_swing", mix=-27, bus="room", range_m=14, voices=2, pitch_var=0.05, start=-36)
def lamp_swing():
    """Something hit the lamp over the table: the chain takes it up, and the hook complains until it hangs still again."""
    out = []
    for i, (a, b, r, clinks) in enumerate(((0.0, 1.5, 1.0, ((0.0, 0.40, 1.0), (0.55, 1.12, 0.85))), (2.6, 4.9, 1.1, ((0.0, 1.27, 0.8), (0.8, 0.42, 0.9), (1.55, 0.70, 0.8))), (0.0, 1.5, 0.86, ((0.0, 1.12, 0.72), (0.9, 1.29, 0.95))),
                                           (3.1, 4.7, 0.92, ((0.0, 0.41, 0.8), (0.32, 1.12, 1.05), (1.1, 0.78, 0.8))), (0.3, 1.55, 1.12, ((0.0, 1.28, 1.0), (0.62, 0.41, 0.75))))):
        L = [(seg("metal_creak13", a, b, r, out=300, inn=40), 0.05, -20)]
        for j, (t, c, q) in enumerate(clinks):
            L.append((lp(hit("g_barn_chain", c - 0.02, c + 0.2, q, start=-16, end=-40, out=90), 7000), t, -20 - 2.5 * j))
        L.append((seg("t_chain_move", (0.0, 4.15, 10.0, 3.65, 8.0)[i], (0.55, 5.1, 10.8, 4.4, 8.6)[i], 0.9, out=300, inn=5), 0.0, -25))
        out.append(reverb(stack(*L), "room", -16)[: int(((b - a) / r + 0.25) * SR)])
    return out


@sfx("chair_scrape", mix=-24, bus="room", range_m=14, voices=2, pitch_var=0.06)
def chair_scrape():
    return [reverb(seg("chair_fiber", a, b, r, out=90, inn=8), "room", -15)[: int((b - a) / r * SR) + int(0.15 * SR)] for a, b, r in ((0.0, 0.9, 1.0), (2.2, 3.1, 0.95), (3.3, 4.0, 1.0), (5.3, 6.1, 0.92))]


@sfx("beer_open", mix=-24, bus="room", range_m=14, voices=2, pitch_var=0.04)
def beer_open():
    cap = stack((seg("beercap", 1.44, 1.62, 1.0, out=60), 0, -18), (hit("bottlecaps", 0.24, 0.5, 1.0, start=-16), 0.32, -27))
    can = stack((hit("cola_open", 0.0, 0.5, 1.0, start=-20, out=200), 0, -18), (seg("can_open_pour", 1.0, 1.6, 1.0, out=200), 0.05, -24))
    big = seg("bf002", 0.0, 0.95, 1.0, out=250)
    # the opener slips once before the cap gives in, and a can that is opened slowly
    slip = stack((seg("beercap", 0.05, 0.30, 0.95, out=40), 0, -21), (seg("beercap", 1.44, 1.62, 1.1, out=70), 0.24, -18), (hit("bottlecaps", 0.24, 0.5, 1.12, start=-16), 0.62, -28))
    slow = seg("can_open_pour", 0.94, 1.62, 0.94, out=220)
    return [firm(reverb(x, "room", -17)[: len(x) + int(0.12 * SR)], 16.5) for x in (cap, can, big, slip, slow)]


# --- table events: everything here is heard from the size of a toy car ---------------------------------------------

@sfx("table_bump", mix=-13, lufs=-14, bus="room", range_m=600, voices=1, pitch_var=0.04, limit_db=8, low=24)
def table_bump():
    """Somebody walks into the table, heard from the tabletop: the slab, everything that hangs under it, and what stands on it."""
    src = (("wood_hard1", 0.0, 1.2, 0.45, "dice_roll", 0.1, 0.7, 0.6), ("plank_drop2", 0.0, 1.2, 0.51, "dice_roll", 0.1, 0.7, 0.6), ("wood_hard1", 0.0, 1.2, 0.57, "dice_roll", 0.1, 0.7, 0.6),
           ("wood_door9", 4.69, 5.25, 0.62, "f_mug_wood", 0.0, 1.0, 0.8), ("fall_wood", 0.0, 0.9, 0.7, "f_dice_wood2", 0.0, 0.9, 0.7))
    out = []
    for i, (k, a, b, r, t, ta, tb, tr) in enumerate(src):
        slab = hit(k, a, b, r, start=-12, out=300)
        rattle = seg("rebuild_ducts", 4.0 + 6 * i, 5.4 + 6 * i, 0.9, out=700)
        rattle = rattle * np.exp(-np.arange(len(rattle)) / SR / 0.5)
        x = stack((slab, 0, -14), (thump(74 - 4 * (i % 3), 25, 1.0, 0.26), 0, -12), (seg("boom_dist2", 0, 2.0, 0.9, out=1100), 0, -18), (rattle, 0.03, -24), (seg(t, ta, tb, tr, out=300), 0.10, -27))
        out.append(reverb(x, "big", -14)[: int(2.2 * SR)])
    return out


def _settle(x, rise=0.03, hold=0.07, tau=0.15):
    """Small things that were all thrown up at once and come down again: a crowd of clicks that thins out."""
    t = np.arange(len(x)) / SR
    return (x * np.minimum(t / rise, 1.0) * np.where(t < hold, 1.0, np.exp(-(t - hold) / tau))).astype(np.float32)


def _mug(r, *hits):
    """A mug that leaves the table and lands: (place in the recording, s, loudness), ..."""
    return stack(*[(seg("f_mug_wood", a, a + 0.15, r, out=70), t, l) for a, t, l in hits])


@sfx("fist_on_table", mix=-17, lufs=-15, bus="room", range_m=16, voices=2, pitch_var=0.05, limit_db=8, low=45)
def fist_on_table():
    """A grown man's fist, once, on the wooden rim. The table does not mind. What stands on it jumps and lands again: plastic, tin, a mug."""
    hands = ((1.198, 1.42, 0.80, 0.95, "h_bridge_small", 1.0), (0.880, 1.17, 0.80, 1.06, "h_bridge_large", 1.05), (0.578, 0.80, 0.74, 0.9, "h_bridge_small", 0.88), (0.310, 0.56, 0.86, 1.0, "h_bridge_avg", 0.96))
    things = (((seg("h_lego", 5.30, 5.72, 0.9, out=120), 0.055, -22.5), (seg("f_tray", 8.455, 8.90, 1.05, out=200), 0.060, -25.5), (_settle(seg("h_mug_spin", 1.215, 1.80, 1.0, out=150), 0.004, 0.10, 0.19), 0.085, -20.5)),
              ((seg("h_domino_box", 0.22, 0.90, 0.85, out=120), 0.045, -23.5), (seg("bottlecaps", 0.24, 0.62, 0.9, out=150), 0.075, -26.5), (_mug(1.0, (19.198, 0.0, -20), (0.332, 0.128, -24), (0.425, 0.205, -29)), 0.100, -20.5)),
              ((np.concatenate([seg("h_lego", 4.015, 4.21, 0.95, out=60), seg("h_lego", 5.40, 5.62, 0.95, out=90)]), 0.060, -22.5), (seg("f_tray", 4.862, 5.25, 0.92, out=200), 0.050, -25.5), (_settle(seg("h_mug_spin", 10.515, 10.88, 0.94, out=120), 0.004, 0.10, 0.17), 0.075, -20.5)),
              ((lp(seg("h_pieces", 0.235, 0.72, 0.9, out=120), 6500), 0.050, -23.5), (seg("h_dishes", 0.415, 0.60, 0.92, out=90), 0.070, -26.5), (_mug(0.94, (8.603, 0.0, -20), (8.702, 0.11, -23), (0.425, 0.20, -28)), 0.110, -20.5)))
    out = []
    for i, ((a, b, r, br, slab, sr), (plastic, tin, mug)) in enumerate(zip(hands, things)):
        fist = stack((hit("h_knock_heavy", a, b, r, start=-18, out=70), 0, -14), (hit("body_slam8", None, None, br, start=-14, out=100)[: int(0.2 * SR)], 0, -21), (hp(seg(slab, 0.0, 0.58, sr, out=200), 95), 0.001, -21))
        fist = bell(bell(fist, 170, 3.0, 0.9), 450, 2.0, 1.0)
        x = stack((fist, 0, -14), (_settle(plastic[0], 0.015, 0.10, 0.15), *plastic[1:]), (_settle(tin[0], 0.003, 0.08, 0.14), *tin[1:]), mug)
        out.append(reverb(firm(x, 15), "room", -25)[: int((0.80, 0.75, 0.72, 0.78)[i] * SR)])
    return out


@sfx("fist_on_table_far", mix=-9, lufs=-11, range_m=400, voices=2, pitch_var=0.04, limit_db=9, low=24)
def fist_on_table_far():
    """The same fist for somebody three centimetres tall. It comes through the ground: the wood of the whole world, then the houses hop, then the dust."""
    out = []
    for i, (a, b, r, slab, sb, sr, lr) in enumerate(((1.198, 1.42, 0.34, "h_bridge_small", 0.50, 0.42, 0.55), (0.880, 1.17, 0.31, "h_bridge_large", 0.55, 0.46, 0.48), (0.578, 0.80, 0.37, "h_bridge_xl", 0.60, 0.50, 0.60))):
        fist = hit("h_knock_heavy", a, b, r, start=-16, out=300)
        wood = hp(seg(slab, 0.0, sb, sr, out=350), 48)
        lid = hp(hit("h_chest", 1.055, 1.60, lr, start=-16, out=400), 48)
        ground = sat(at(thump((70, 64, 76)[i], 27, 0.9, 0.20), -14), 7)
        houses = seg(*(("h_domino_box", 0.13, 0.62, 0.52), ("h_case", 1.26, 1.80, 0.55), ("h_lego", 5.30, 5.72, 0.46))[i], out=300)
        panels = seg("rebuild_ducts", 4.0 + 6 * i, 4.8 + 6 * i, 0.8, out=400)
        dust = seg(*(("h_rockdust", 0.42, 2.30, 0.95), ("h_pebbles", 1.56, 3.30, 0.90), ("h_rockdust", 0.18, 2.10, 0.85))[i], out=600)
        dirt = seg("soil13", 0.05 + 0.25 * i, 1.4 + 0.25 * i, 0.9, out=700)
        x = stack((fist, 0, -11), (wood, 0, -12), (lid, 0.004, -13), (ground, 0, -16), (seg("boom_dist2", 0, 1.3, 1.0, out=800), 0, -20), (_settle(houses, 0.02, 0.22, 0.20), 0.085, -17), (_settle(panels, 0.02, 0.18, 0.22), 0.06, -20),
                  (_settle(dust, 0.10, 0.40, 0.35), 0.20, -20), (_settle(dirt, 0.05, 0.30, 0.35), 0.13, -21.5))
        out.append(fade(reverb(firm(x, 13.5), "big", -15)[: int(1.75 * SR)], 0, 500))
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


def _bottle_contact(r):
    board = hit("wood_hard1", 0, .23, .70*r, start=-12, out=110)
    glass = hit("beer_knock", 0, .16, .79*r, start=-12, out=65)
    ring = hit("wineglass_hit", 1.08, 1.48, .64*r, start=-14, out=290)
    return board, glass, ring


@sfx("bottle_set", mix=-18, bus="room", range_m=600, voices=1, pitch_var=0, end=-95)
def bottle_set():
    takes = []
    for r in (.94, 1.04):
        board, glass, ring = _bottle_contact(r)
        slosh = lp(seg("ginger_pour", .4, .94, .72*r, inn=32), 2200)
        x = stack((board, 0, -15), (glass, .003, -20), (ring, .006, -27), (slosh, .052, -31))
        takes.append(fade(x[:SR//2], 0, 130))
    return takes


@sfx("bottle_tip", mix=-12, bus="room", range_m=600, voices=1, pitch_var=0, end=-95)
def bottle_tip():
    takes = []
    for i, r in enumerate((1.02, .91)):
        board, glass, ring = _bottle_contact(r)
        layers = [(glass, 0, -21), (ring, .002, -26), (board, .5, -15),
                  (glass, .502, -15), (rate(ring, .84), .505, -21)]
        for j, t in enumerate((.145 + .016*i, .284, .373, .642, .746, .875)):
            rim = hit("f_mug_wood", 0, .15, r*(1.12 - .065*j), out=70)
            layers.append((rim, t, (-29, -26, -24, -23, -26, -30)[j]))
        pour = lp(seg("ginger_pour", .6+i, 1.6+i, .59*r), 3400)
        for t, length, gain in ((.708, .18, -24), (.921, .14, -25), (1.104, .22, -28)):
            a = int((t-.7)*SR)
            layers.append((fade(pour[a:a+int(length*SR)], 20, 84), t, gain))
        takes.append(fade(stack(*layers)[:int(1.3*SR)], 0, 65))
    return takes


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


# --- in and out of the table ------------------------------------------------------------------------------------------------

def _air(sec, f, amp, seed, q=0.9):
    """Air going past, with its pitch and its loudness drawn as curves: f and amp are [(seconds, value), ...]."""
    n = int(sec * SR)
    t = np.arange(n) / SR
    fc = np.exp(np.interp(t, [a for a, _ in f], [np.log(b) for _, b in f]))
    am = np.interp(t, [a for a, _ in amp], [b for _, b in amp])
    out = np.zeros(n)
    w = noise(sec, seed, 0.4).astype(np.float64)
    step = 512
    win = np.hanning(2 * step)
    fr = np.fft.rfftfreq(2 * step, 1 / SR)
    for i in range(0, n - 2 * step, step):
        c = fc[i + step]
        m = 1 / (1 + ((fr / c - c / np.maximum(fr, 1)) / q) ** 2) ** 1.1
        out[i:i + 2 * step] += np.fft.irfft(np.fft.rfft(w[i:i + 2 * step] * np.sqrt(win)) * m) * np.sqrt(win) / np.sqrt(np.mean(m ** 2) + 1e-9)
    return (out / (np.std(out) + 1e-9) * am).astype(np.float32)


@sfx("camera_rise", mix=-20, lufs=-17, bus="sfx", voices=1, pitch_var=0.02, low=30, start=-40, out=400)
def camera_rise():
    """Up and out of the table. The camera gathers speed for 1.15 s, then the picture is the room: the wind stops, and it is small and close in here."""
    out = []
    for i, (kr, seed) in enumerate(((1.0, 501), (1.05, 502))):
        up = 1.15
        air = _air(1.45, ((0, 170 - 20 * i), (0.5, 420), (up - 0.03, 2300 + 500 * i), (1.45, 700)), ((0, 0), (0.18, 0.08), (0.7, 0.5), (up - 0.05, 1.0), (up + 0.05, 0.28), (1.45, 0)), seed)
        rec = seg("g_trans49", 0.05, 1.32, kr, out=140, inn=60)                            # its own peak is at 1.10 s
        low = seg("g_rising", 0.0, 1.1, 1.0 - 0.04 * i, out=60, inn=30)
        glide = _air(1.0, ((0, 520), (0.5, 380 - 60 * i), (1.0, 210)), ((0, 0), (0.12, 0.5), (0.4, 0.4), (1.0, 0)), seed + 10, 0.7)
        x = stack((air, 0, -17), (rec, 0.06, -19.5), (low, 0.04, -20), (thump(74, 38, 0.3, 0.07), up, -23), (glide, up, -28))
        dry_ = x.copy()
        k = int((up + 0.02) * SR)
        big = reverb(x[:k], "canyon", -15)[: len(x)]
        big[k:] *= np.linspace(1, 0, max(1, len(big) - k)) ** 3                                                     # the big world is left behind...
        dry_[: len(big)] = np.where(np.arange(len(big)) < k, big, dry_[: len(big)] + 0.6 * big)
        out.append(reverb(dry_, "tiny", -18)[: int(2.15 * SR)])                                                      # ...and the walls come closer
    return out


@sfx("camera_dive", mix=-19, lufs=-17, bus="sfx", voices=1, pitch_var=0.02, low=26, start=-40, out=500)
def camera_dive():
    """From somebody's eyes down to a car the size of a finger. It takes 0.85 s; on the way everything else becomes enormous."""
    out = []
    for i, seed in enumerate((511, 512)):
        d = 0.85
        air = _air(1.5, ((0, 2100 + 500 * i), (0.35, 2900), (d, 420), (1.5, 130)), ((0, 0.02), (0.15, 0.2), (0.42, 0.75), (0.74, 1.0), (d + 0.08, 0.6), (1.5, 0)), seed)
        rec = seg("g_doppler", 0.16, 1.3, 0.86 + 0.08 * i, out=350, inn=25)                                          # goes past at 0.3
        low = seg("whoosh_gust", 0.35, 2.4, 1.15, out=700, inn=60)
        x = stack((air, 0, -17), (rec, 0.33, -19), (low, 0.05, -21), (thump(68, 27, 0.8, 0.2), d - 0.02, -18), (seg("boom_dist2", 0.0, 1.0, 1.1, out=600), d - 0.03, -24))
        out.append(reverb(x, "canyon", -13)[: int(2.0 * SR)])
    return out


# --- shoes ----------------------------------------------------------------------------------------------------------------------

@sfx("stamp_land", mix=-17, range_m=400, voices=1, pitch_var=.025, low=155, end=-95, out=110)
def stamp_land():
    takes = []
    for i, a in enumerate((2.8, 8.2)):
        layers = [
            (hit("leather_smack", a, a + .15, .81 + .08*i), 0, -17),
            (hit("face_slap4", .02, .12, .55 + .07*i), .009, -19),
            (hp(seg("soil13", .05 + .2*i, 1.2, .88, out=650), 1800), .032, -28),
        ]
        for j, t in enumerate((.025, .097, .21, .38, .61, .91, 1.23)):
            b = (.008, .536, 1.062, 1.56)[(i+j) % 4]
            board = seg("f_step_loop", b, b + .35, .63 + .04*((j+i) % 3), out=190)
            layers.append((lp(board, 3600 - 400*j), t, -20 - 3*j))
        takes.append(reverb(firm(stack(*layers), 14), "room", -14)[:round(1.6*SR)])
    return takes


@sfx("stamp_peel", mix=-21, range_m=150, voices=1, pitch_var=.03, end=-95, out=45)
def stamp_peel():
    takes = []
    for i, a in enumerate((12.9, 2.2)):
        release = .535 + .035*i
        gum = pitch_env(hit("y_wriggle", a, a+1, 1, start=-15), [.48, .72, 1.85], [0, .35, release])
        snap = hit("face_slap4", .02, .12, 1.24 + .18*i)
        sole = seg("f_step_loop", .536, .86, .83, out=180)[::-1]
        x = stack((fade(sole, 30, 60), 0, -26), (fade(gum, 1, 7), 0, -18), (snap, release, -21))
        takes.append(reverb(x, "room", -19)[:round(.7*SR)])
    return takes

@sfx("footstep_concrete", mix=-27, bus="room", range_m=16, voices=8, pitch_var=0.08)
def footstep_concrete():
    """Work boots on a painted concrete floor that nobody has swept. Whole steps, heel to toe: cut short they turn into a hammer."""
    out = []
    for i, (a, b, r) in enumerate(((0.606, 1.586, 1.0), (2.626, 7.218, 0.95), (10.090, 3.770, 1.05), (18.134, 13.962, 0.92), (24.130, 8.462, 1.0), (28.654, 22.010, 1.07), (17.126, 15.834, 0.97), (20.658, 18.290, 1.03))):
        x = stack((seg("g_boot_conc", a, a + 0.40, r, out=60), 0, -21), (seg("g_asphalt", b, b + 0.40, r, out=60), 0, -18))
        out.append(reverb(firm(x, 17), "room", -18)[: int(0.5 * SR)])
    return out


@sfx("footstep_wood", mix=-27, bus="room", range_m=16, voices=8, pitch_var=0.08)
def footstep_wood():
    """Boards with nothing underneath them."""
    out = []
    for i, (a, k, b, r, tl) in enumerate(((0.008, "g_boot_conc", 1.106, 1.0, 0), (0.536, "f_step_c3", 0.0, 0.95, 1), (1.062, "g_boot_conc", 3.122, 1.05, -2), (1.560, "f_step_c5", 0.0, 1.0, 2), (0.536, "g_boot_conc", 21.138, 0.9, 2), (0.008, "f_step_c5", 0.0, 1.1, -1), (1.560, "g_boot_conc", 12.110, 1.08, 0))):
        L = [(seg("f_step_loop", a, a + 0.42, r, out=80), 0, -18), (seg(k, b, b + 0.42, r, out=80), 0.006, -20 if k[0] == "g" else -18.5)]
        if k[0] == "f":
            L.append((seg("g_boot_conc", 25.138, 25.5, r, out=80), 0.008, -23))
        out.append(reverb(firm(tilt(stack(*L), tl), 17), "room", -19)[: int(0.5 * SR)])
    return out


# --- things in hands ---------------------------------------------------------------------------------------------------------------

def _plastic(i, r=1.0):
    k, a = (("remote_drop", 0.152), ("f_pad3", 0.940), ("f_phone_drop", 0.280), ("remote_drop", 0.404), ("f_pad1", 3.816), ("f_pad3", 2.112), ("remote_drop", 0.588))[i % 7]
    return hit(k, a, a + 0.18, r, start=-14, end=-38, out=50)


@sfx("controller_drop", mix=-20, lufs=-16, bus="room", range_m=25, voices=2, pitch_var=0.05)
def controller_drop():
    """A radio transmitter, let go of over a table: the case, the aerial, and the batteries inside it finding a new place."""
    out = []
    for i, T in enumerate(((0.0, 0.17, 0.26), (0.0, 0.13, 0.30, 0.37), (0.0, 0.21), (0.0, 0.09, 0.19, 0.25))):
        L = [(_plastic(i + 2 * j, 0.82 + 0.07 * j), t, -17.5 - 3.5 * j) for j, t in enumerate(T)]
        L += [(lp(hit("wood_hard1", 0.0, 0.2, 0.8 + 0.05 * i, start=-14, out=60), 2200), 0, -19), (thump(110, 62, 0.14, 0.035), 0, -20),
              (hit("rd_100sfx:spring_05", 0.02, 0.4, 2.1, start=-16, out=90), T[1] + 0.01, -30), (seg("f_little_plastic", 0.064, 0.40, 1.25, out=100), 0.05 + T[1], -27)]
        out.append(reverb(firm(stack(*L), 18), "room", -19)[: int((T[-1] + 0.40) * SR)])
    return out


@sfx("car_pickup_from_box", mix=-25, lufs=-17, bus="room", range_m=16, voices=2, pitch_var=0.05, start=-32, limit_db=8)
def car_pickup_from_box():
    """Flaps, a hand between the cardboard, and a car that comes out of it."""
    out = []
    for i, (o, m, lift) in enumerate(((0.300, 9.604, 0.52), (1.720, 13.740, 0.48), (4.680, 17.252, 0.60), (7.236, 18.272, 0.50))):
        x = stack((seg("f_box_open4", o, o + 0.42, 1.0, out=120, inn=5), 0, -19), (seg("f_box_manip", m, m + 0.50, 1.05, out=160, inn=20), 0.26, -20), (seg("f_box_slide4", 0.1, 0.55, 1.15, out=180, inn=40), lift - 0.08, -25),
                  (hit("rd_100sfx:spring_05", 0.02, 0.4, 1.7 + 0.1 * i, start=-16, out=120), lift + 0.06, -31), (_plastic(i + 1, 0.95), lift + 0.03, -25), (_plastic(i + 3, 1.1), lift + 0.17, -29), (seg("rc_steer", *((0.62, 0.78), (0.8, 0.97), (0.38, 0.56), (0.0, 0.16))[i], 0.8, out=40), lift + 0.12, -34))
        out.append(reverb(firm(x, 18.5), "room", -20)[: int((lift + 0.55) * SR)])
    return out


@sfx("room_rain_loop", mix=-39, loop=True, bus="room", range_m=14, voices=1, pitch_var=0.0)
def room_rain_loop():
    """Rain on the one high window of the back room, heard from under the lamp. Somebody should fix the gutter."""
    sec = 24.0
    near = noloop(even(load("f_rain_window", 74.0, 100.0), 1.5), sec, 1.5)
    far = noloop(even(load("f_rain_glass", 40.0, 66.0), 1.2), sec, 1.5)
    x = stack((lp(near, 5200), 0, -20), (lp(far, 1600), 0, -23))
    return [lp(reverb(np.tile(x, 3), "room", -13), 6500)[len(x): 2 * len(x)]]


@sfx("beer_wave_loop", mix=-20, loop=True, bus="room", range_m=200, voices=1, pitch_var=0)
def beer_wave_loop():
    surge = texture(rate(load("ginger_pour", .3, 3.3), .29), 8, 1.5, 140)
    wash = texture(rate(load("smartsplash", .06, .7), .48), 8, .65, 141, lap=5)
    foam = texture(load("can_open_pour", 3, 5.5), 8, .6, 142)
    return [noloop(stack((lp(surge, 190), 0, -19), (wash, 0, -20),
                         (hp(foam, 1800), 0, -24)), 7, .85)]


@sfx("beer_fizz_loop", mix=-36, loop=True, bus="room", range_m=40, voices=1, pitch_var=0)
def beer_fizz_loop():
    bubbles = texture(even(load("can_open_pour", 3, 5.5), .18), 7, .34, 143, lap=5)
    return [noloop(hp(bubbles, 1650, 10), 6, .7)]


@sfx("beer_hit", mix=-12, bus="room", range_m=120, voices=4, end=-95, out=100)
def beer_hit():
    takes = []
    for i, a in enumerate((0, 7.42, 3.68)):
        door = hit("car_metal1", a, a+.32, .91+.06*i, out=180)
        slap = hit("smartsplash", .06, .7, .83+.08*i, out=440)
        runoff = seg("ginger_pour", .5+.5*i, 1.6+.5*i, 1.1, inn=35)
        takes.append(stack((door, 0, -17), (slap, 0, -14),
                           (runoff, .08, -26))[:int(.9*SR)])
    return takes


@sfx("fire_out", mix=-32, bus="room", range_m=70, voices=4, end=-95, out=90)
def fire_out():
    takes = []
    for i in range(4):
        hiss = texture(load("dryice_sizzle", .12, 1.55), .7, .13, 144+i)
        steam = seg("air_nail", 1.338, 1.85, .96+.04*i, inn=50, out=340)
        x = stack((hp(hiss, 1400), 0, -16), (hp(steam, 2200), .13, -23))
        takes.append(x[:int(.59*SR)] * np.exp(-np.arange(int(.59*SR))/(.16*SR)))
    return takes


def _room_motor():
    return stack((load("fridge_rhythm", .2, 3), 0, -20),
                 (load("g_school_light", 2.82, 5), 0, -23))


@sfx("mains_sag", mix=-13, voices=1, pitch_var=0, bus="room", end=-95, out=65)
def mains_sag():
    takes = []
    for i in range(3):
        times = [0, .08, .33, .42, .58, .7]
        bed = pitch_env(_room_motor(), [1, 1, .52+.06*i, .53, 1.03, 1], times)
        bed *= np.interp(np.arange(len(bed))/SR, times, [.6, 1, .09, .08, 1, .8])
        relay = hit("lightswitch19", .01, .12, .62+.06*i)
        takes.append(stack((bed, 0, -15), (relay, .13+.02*i, -16),
                           (rate(relay, 1.3), .45, -19)))
    return takes


@sfx("mains_back", mix=-16, voices=1, pitch_var=0, bus="room", start=-105, end=-95, out=230)
def mains_back():
    layers = [(hit("lightswitch19", .01, .1, 1.9), 0, -20),
              (hit("coin_spin", 0, .24, 1.3), 0, -21),
              (hit("steel_barrel", 0, .16, 1.8), .11, -23),
              (seg("coins_register", .43, .95, 1.4), .12, -16),
              (seg("ratchet_click", 13.43, 13.93, 2.8), .4, -18)]
    for t, duration in ((.6, .18), (1.22, .13), (1.6, 1.8)):
        layers.append((hit("lightswitch19", .01, .12, 1.2), t, -16))
        layers.append((hit("g_school_light", 2.284, 2.544, 1.35, out=85), t, -19))
        bed = pitch_env(_room_motor(), [.78, 1], [0, duration])
        bed *= np.linspace(.22, 1, len(bed))
        layers.append((fade(bed, 5, 45), t, -20))
    return [stack(*layers)]


@sfx("dark_loop", mix=-35, loop=True, bus="room", voices=1, pitch_var=0)
def dark_loop():
    wind = texture(rate(load("whoosh_gust", .25, 3.6), .46), 14, 2, 151)
    board = seg("floor_creak4", 2.85, 4.4, .84, inn=80, out=500)
    drip = hit("smartsplash", .06, .25, 1.65, out=80)
    return [noloop(stack((lp(wind, 740), 0, -22), (lp(rate(wind, .54), 65), 0, -29),
                         (board, 3.35, -20), (drip, 8.7, -24),
                         (lp(drip, 1300), 8.81, -35)), 12, 1)]


def _flint(i):
    speed = .78+.065*i
    wheel = seg("ratchet_click", 13.43, 13.68, speed, out=65)
    grit = seg("dryice_sizzle", .2, .5, 1.3, out=120)
    return stack((wheel, 0, -17), (hp(grit, 2400), .05, -22),
                 (hit("lightswitch19", .01, .12, speed), .18, -18),
                 (seg("fire_crackle", 1+i, 1.3+i, 1.2, out=160), .1, -24))


@sfx("lighter_strike", mix=-16, bus="room", range_m=400, end=-95)
def lighter_strike():
    return [_flint(i) for i in range(3)]


@sfx("lighter_light", mix=-15, bus="room", range_m=400, end=-95, out=145)
def lighter_light():
    return [stack((_flint(i), 0, -17),
                  (lp(seg("fire_ignite", 0, .78, 1.4+.1*i, inn=20), 1800), .2, -15),
                  (seg("air_hiss3", .1, .7, 1.2), .2, -25))[:int(.7*SR)] for i in range(2)]


@sfx("lighter_flame_loop", mix=-33, loop=True, bus="room", range_m=400, voices=1, pitch_var=0)
def lighter_flame_loop():
    gas = texture(even(load("air_hiss3", .1, .7), .1), 6, .18, 152, lap=5)
    flutter = seg("fire_wind", 8.8, 13.2, 1.3, inn=550, out=850)
    return [noloop(stack((hp(gas, 950), 0, -21), (lp(flutter, 950), 1, -26)), 5, .65)]
