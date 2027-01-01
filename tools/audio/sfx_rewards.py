"""Money, crates, shop, interface, stings.

Two rules. The interface is made of things from a model shop (cards, price tags, a till, a hole punch), never of
synthesiser blips. And everything that means "well done" is played on the same tired organ from the closed-down bingo
hall Dale bought his loudspeakers from: one motif (F B flat D F) that gets as many notes as the prize deserves."""
import numpy as np

import band
import dsp
import synth
from sfxlib import *  # noqa: F401,F403
from sfxlib import at, cached, hit, noloop, seg, sfx, stack, tilt

C = "kenney_casino:"
R = "kenney_rpg:"


# --- the organ -----------------------------------------------------------------------------------------------------

def tremulant(x, hz=6.3, cents=16.0, am=0.14, drift=6.0):
    """The wobble of a theatre organ, with a bearing that is not what it was."""
    n = len(x)
    t = np.arange(n) / SR
    k = cents / 1200.0 * np.log(2) / (2 * np.pi * hz)
    k2 = drift / 1200.0 * np.log(2) / (2 * np.pi * 0.7)
    pos = np.arange(n) + SR * (k * np.sin(2 * np.pi * hz * t) + k2 * np.sin(2 * np.pi * 0.7 * t + 1))
    y = np.interp(pos, np.arange(n), x)
    return (y * (1 + am * np.sin(2 * np.pi * hz * t + 0.6))).astype(np.float32)


def organ(notes, bpm=120, tail=0.6, pedal=(), wet=-13.0, bright=0.0, stops=(100, 78, 46), kind="room", trem=16.0):
    """notes: [(beat, note or chord, beats, velocity), ...]"""
    a, b, c = stops
    parts = [(band.THEATRE, a, notes), (band.ORGAN, b, notes)]
    if c:
        parts.append((band.ACCORDION, c, notes))
    if pedal:
        parts.append((band.ORGAN, 105, pedal))
    x = band.mono(band.play(parts, tail=tail, bpm=bpm))
    x = tremulant(x, cents=trem)
    # old loudspeaker columns
    x = lp(bell(bell(hp(x, 85), 900, 3, 0.9), 2600, 2.5, 1.2), 7500 + 900 * bright)
    if bright:
        x = tilt(x, bright)
    return reverb(sat(at(x, -15), 3), kind, wet)


def tune(parts, bpm, tail=1.0):
    return band.mono(band.play(parts, tail=tail, bpm=bpm))


def fit(x, sec, out=250):
    return fade(x[: int(sec * SR)], 0, out)


# --- money ---------------------------------------------------------------------------------------------------------

@sfx("coin_pickup", mix=-27, range_m=30, voices=6, pitch_var=0.012, low=200)
def coin_pickup():
    """Ten files, low to high (pentatonic, F5 to D7): play them in order for a chain, or at random."""
    out = []
    clinks = ((1.05, 1.2), (1.56, 1.7), (2.24, 2.36), (2.86, 2.97), (1.05, 1.2), (1.56, 1.7), (2.24, 2.36), (2.86, 2.97), (1.05, 1.2), (1.56, 1.7))
    for i, m in enumerate((77, 79, 82, 84, 86, 89, 91, 94, 96, 98)):
        f = 440 * 2 ** ((m - 69) / 12)
        tone = bell_tone(f, 0.24, synth.SOFT, 0.060 - 0.0022 * i, seed=200 + i, attack=0.0015)
        up = bell_tone(f * 1.5, 0.24, synth.SOFT, 0.040, seed=220 + i, attack=0.0015)
        a, b = clinks[i]
        real = lp(hit("coins_count", a, b, 0.68 + 0.02 * (i % 4), start=-14, end=-30, out=30), 8500)
        x = stack((tone, 0, -18), (up, 0.028, -25), (real[: int(0.1 * SR)], 0, -25.5))
        out.append(fade(lp(x, 9500)[: int(0.2 * SR)], 0.5, 90))
    return out


@sfx("cash_big", mix=-19, range_m=60, voices=3, pitch_var=0.04, low=120)
def cash_big():
    out = []
    for i, (k, a, b, r) in enumerate((("coins_gather", 1.56, 2.4, 1.0), ("coins_register", 0.43, 0.95, 0.9), ("coins_pouch", 0.98, 1.5, 0.85))):
        coins = lp(seg(k, a, b, r, out=250), 9000)
        ding = seg("rd_100sfx:bell_01", 0.02, 0.95, 0.94 + 0.06 * i, out=500)
        notes = seg("bill_count", 0.1, 0.55, 1.1, out=60)
        out.append(stack((coins, 0, -18), (ding, 0.0, -20), (notes, 0.05, -24), (thump(170, 80, 0.12, 0.03), 0, -22)))
    return out


@sfx("battery_pickup", mix=-19, range_m=45, voices=3, pitch_var=0.03)
def battery_pickup():
    """A cell pushed into its holder, and the motor controller saying thank you."""
    out = []
    for i, notes in enumerate(((587, 784, 1175), (659, 880, 1319))):
        snap = hit(R + "metalLatch", None, None, 0.85 + 0.12 * i, start=-14)
        spring = seg("rd_metalwood:metal_spring_0%d" % (1 + i), 0.0, 0.3, 1.3, out=120)
        sing = mix(*[(fade(np.sin(2 * np.pi * f * dsp.t_axis(d)) + 0.35 * np.sin(4 * np.pi * f * dsp.t_axis(d)) + 0.2 * np.sin(6 * np.pi * f * dsp.t_axis(d)), 3, o).astype(np.float32), t, 0)
                     for f, t, d, o in zip(notes, (0.0, 0.075, 0.15), (0.07, 0.07, 0.3), (12, 12, 220))])
        hum = sweep(60, 150, 0.4) * np.linspace(0.3, 1, int(0.4 * SR))
        out.append(stack((snap, 0, -19), (spring, 0.01, -26), (sing, 0.06, -20), (fade(hum, 5, 120), 0.04, -23)))
    return out


# --- crates --------------------------------------------------------------------------------------------------------

@sfx("crate_land", mix=-15, lufs=-15, range_m=130, voices=4, pitch_var=0.07, limit_db=8)
def crate_land():
    out = []
    for i, (k, a, b, r) in enumerate((("warehouse_crate", None, 1.3, 0.85), ("rd_metalwood:wood_falling_03", None, 1.0, 0.8), ("wood_debris2", None, 1.2, 0.85),
                                      ("wood_debris13", 0.0, 0.55, 1.25), ("rd_metalwood:wood_falling_05", None, 1.0, 0.75))):
        nails = hit("rd_metalwood:tools_0%d" % (6 + i % 3), None, None, 0.9 if i < 3 else 1.15, end=-34)[: int(0.35 * SR)]
        out.append(stack((hit(k, a, b, r, start=-12, end=-44, out=250), 0, -15), (hit("wood_hard1", 0, 0.8, 0.7, start=-12, out=200), 0, -17), (thump(95, 38, 0.45, 0.11), 0, -14), (nails, 0.03, -26),
                         (seg("soil13", 0.1, 0.9, 1.0, out=400), 0.02, -25)))
    return out


@cached
def _roll():
    """Snare and timpani roll, 2.2 s, growing, stopping dead."""
    bpm, n = 120, int(2.2 * 2 / 0.052)
    r = dsp.rng(120)
    snare = [(i * 0.052, 38, 0.05, int(np.clip(26 + 78 * (i / n) ** 1.4 + r.integers(-6, 6) - (7 if i % 2 else 0), 10, 118))) for i in range(n)]
    timp = [(i * 0.11, 41, 0.2, int(np.clip(24 + 84 * (i / (n / 2.1)) ** 1.6 + r.integers(-6, 6), 8, 115))) for i in range(int(n / 2.12))]
    x = tune([(band.DRUMS, 110, snare), (band.TIMPANI, 110, timp)], bpm, 0.1)
    return x[: int(2.2 * SR)]


@sfx("crate_open_drum", mix=-19, range_m=60, voices=1, pitch_var=0.0, out=14, end=-80)
def crate_open_drum():
    """Exactly 2.2 s; start the reveal when it ends."""
    x = _roll()
    n = len(x)
    lid = seg("cardboard_tear", 0.92, 1.7, 0.85, out=200)
    creak = seg("wood_creak_tree5", 0.6, 2.6, 1.1, out=100, inn=40)
    y = stack((reverb(x, "room", -14)[:n], 0, -17), (lid, 0.0, -25), (creak[:n], 0.15, -31))[:n]
    return [fade(y, 0, 14)]


@sfx("crate_tick", mix=-24, range_m=40, voices=6, pitch_var=0.05, low=120)
def crate_tick():
    """The leather flap of a prize wheel."""
    out = []
    for i, (a, b) in enumerate(((0.95, 1.0), (1.04, 1.1), (1.12, 1.2), (1.27, 1.34))):
        peg = lp(hit("gear_spin8", a, b, 0.62, start=-14, end=-28), 7000)
        card = hit(C + "card-place-%d" % (1 + i), None, None, 1.5, start=-8, end=-24)
        out.append(firm(stack((peg[: int(0.05 * SR)], 0, -20), (card[: int(0.06 * SR)], 0, -18), (thump(420, 220, 0.05, 0.012), 0, -23)), 20))
    return out


def _thunk(v=0):
    """The box lid, first thing in every reveal."""
    return stack((hit(R + "bookClose", None, None, 0.85 + 0.05 * v, start=-14), 0, -18), (hit("wood_hard1", 0, 0.5, 0.95, start=-12, out=120), 0, -20), (thump(140, 62, 0.18, 0.04), 0, -18))


@sfx("reveal_common", mix=-19.5, range_m=60, voices=1, pitch_var=0.0)
def reveal_common():
    # one wheezing chord that gives up by a semitone
    x = organ([(0, [58, 62], 0.34, 66), (0.34, [57, 61], 0.62, 56)], 120, 0.3, stops=(80, 60, 80), wet=-16)
    x = pitch_env(x, [1.0, 1.0, 0.94], [0, 0.35, 0.8])
    return [stack((_thunk(), 0, -17), (fit(x, 0.8, 220), 0.05, -21))]


@sfx("reveal_uncommon", mix=-18, range_m=60, voices=1, pitch_var=0.0)
def reveal_uncommon():
    x = organ([(0, 65, 0.24, 78), (0.26, [70, 74], 0.8, 84)], 120, 0.4, wet=-14)
    bell_ = seg("rd_100sfx:bell_01", 0.02, 0.9, 1.0, out=500)
    return [stack((_thunk(1), 0, -18), (fit(x, 1.05, 300), 0.04, -18), (bell_, 0.17, -26))]


@sfx("reveal_rare", mix=-16.5, range_m=70, voices=1, pitch_var=0.0)
def reveal_rare():
    x = organ([(0, 65, 0.2, 86), (0.22, 70, 0.2, 88), (0.44, 74, 0.2, 90), (0.66, [65, 70, 74, 77], 1.5, 96)], 120, 0.5, [(0.66, 46, 1.4, 90)], wet=-13)
    vib = tune([(band.VIBES, 100, [(0, 77, 0.3, 84), (0.22, 82, 0.3, 84), (0.44, 86, 0.3, 86), (0.66, [82, 89], 2, 96)]), (band.DRUMS, 80, [(0.66, 57, 1, 62)])], 120, 1.0)
    return [stack((_thunk(2), 0, -17), (fit(x, 1.6, 500), 0.02, -16), (fit(vib, 1.8, 700), 0.02, -20))]


@sfx("reveal_epic", mix=-14.5, lufs=-15, range_m=90, voices=1, pitch_var=0.0)
def reveal_epic():
    n1 = [(0, 65, 0.16, 96), (0.17, 70, 0.16, 98), (0.34, 74, 0.16, 100), (0.51, 77, 0.3, 104), (1.0, [67, 70, 75], 0.45, 104), (1.5, [65, 70, 74, 77, 82], 2.1, 112)]
    x = organ(n1, 126, 0.8, [(0, 46, 0.45, 100), (1.0, 51, 0.45, 100), (1.5, 46, 2.0, 108)], wet=-12, bright=1.5)
    br = tune([(band.BRASS, 104, [(1.0, [58, 63, 67, 70], 0.42, 104), (1.5, [58, 62, 65, 70, 74], 1.9, 112)]), (band.TIMPANI, 115, [(0, 46, 0.4, 100), (1.0, 51, 0.4, 100), (1.25, 46, 0.2, 80), (1.5, 46, 2, 116)]),
               (band.GLOCK, 88, [(0, 89, 0.2, 84), (0.17, 94, 0.2, 84), (0.34, 98, 0.2, 84), (0.51, 101, 0.4, 90), (1.5, 94, 1, 92)]),
               (band.DRUMS, 104, [(0, 57, 1, 84), (1.25, 38, 0.1, 60), (1.33, 38, 0.1, 72), (1.42, 38, 0.1, 86), (1.5, 49, 2, 112), (1.5, 36, 0.3, 112)])], 126, 1.4)
    boom = seg("boom_dist2", 0.0, 1.6, 1.15, out=900)
    return [stack((_thunk(3), 0, -16), (boom, 0, -18), (fit(x, 2.3, 700), 0.0, -14.5), (reverb(fit(br, 2.5, 900), "hall", -12)[: int(2.9 * SR)], 0.0, -15))]


@sfx("reveal_legendary", mix=-11.5, lufs=-12.5, range_m=140, voices=1, pitch_var=0.0, limit_db=8)
def reveal_legendary():
    bpm = 132
    lead = [(0, [70, 74, 77, 82], 0.42, 118), (0.5, [70, 74, 77], 0.2, 110), (0.75, [70, 74, 77], 0.2, 112), (1.0, [67, 70, 75, 79], 0.9, 116), (2.0, [65, 69, 72, 77], 0.6, 116), (2.66, [67, 70, 75, 79], 0.3, 114),
            (3.0, [65, 70, 74, 77, 82, 86], 4.2, 124)]
    ped = [(0, [34, 46], 0.9, 118), (1.0, [39, 51], 0.9, 116), (2.0, [41, 53], 0.95, 118), (3.0, [34, 46], 4.2, 124)]
    x = organ(lead, bpm, 1.2, ped, wet=-10, bright=2, stops=(108, 100, 60), kind="hall", trem=20)
    br = tune([(band.BRASS, 118, [(b, [n - 12 for n in (c if isinstance(c, list) else [c])] + [c[-1]], d, v) for b, c, d, v in lead]), (band.TRUMPET, 104, [(b, c[-1], d, v) for b, c, d, v in lead]),
               (band.TROMBONE, 110, [(b, [n + 12 for n in c], d, v) for b, c, d, v in ped]), (band.TUBULAR, 100, [(0, 82, 2, 110), (3.0, 82, 3, 118), (3.0, 74, 3, 100)]),
               (band.TIMPANI, 122, [(0, 46, 0.5, 122), (0.5, 46, 0.2, 96), (0.75, 46, 0.2, 100), (1.0, 51, 0.8, 114), (2.0, 41, 0.6, 114)] + [(2.5 + 0.0625 * i, 41, 0.1, 70 + 6 * i) for i in range(8)] + [(3.0, 46, 3, 126)]),
               (band.DRUMS, 116, [(0, 49, 2, 120), (0, 36, 0.4, 122), (1.0, 57, 1, 100), (3.0, 49, 3, 124), (3.0, 57, 3, 118), (3.0, 36, 0.4, 124)] + [(2.0 + 0.1 * i, 38, 0.1, 56 + 6 * i) for i in range(10)])], bpm, 2.2)
    gong = seg("the_gong", 0.1, 4.6, 0.9, out=2200)
    hit_ = seg("epic_punch", 0.4, 2.1, 0.95, out=900)
    crowd = seg("aud_cheers13", 0.4, 4.4, 1.0, out=1700, inn=250)
    rain = lp(texture(even(load("coins_gather", 1.55, 2.3), 0.1), 2.6, 0.3, 131), 8500) * np.linspace(1, 0.05, int(2.6 * SR)) ** 1.3
    t3 = 3.0 * 60 / bpm
    y = stack((_thunk(4), 0, -14), (hit_, 0, -13), (gong, 0, -16), (thump(72, 26, 1.2, 0.35), 0, -13), (fit(x, 4.4, 1300), 0, -13), (reverb(fit(br, 4.4, 1500), "hall", -10)[: int(5.0 * SR)], 0, -13),
              (thump(66, 26, 1.0, 0.3), t3, -14), (crowd, t3 - 0.2, -20), (rain, t3 + 0.05, -23), (seg("metallic_ring", 2.2, 2.98, 1.0, out=15), t3 - 0.78, -24))
    return [fade(y[: int(5.6 * SR)], 0, 1400)]


# --- shop ----------------------------------------------------------------------------------------------------------

@sfx("buy", mix=-18.5, bus="ui", voices=2, pitch_var=0.03)
def buy():
    out = []
    for i, r in enumerate((1.0, 1.05)):
        ding = hit("antique_register", 3.3, 3.95, r, start=-20, out=200)
        bell_ = seg("rd_100sfx:bell_01", 0.0, 1.0, 1.06 + 0.05 * i, out=600)
        coins = lp(seg("coins_register", 0.43, 0.95, 1.0 + 0.08 * i, out=120), 8500)
        out.append(stack((ding, 0, -18), (bell_, 0.03, -20), (coins, 0.14, -23), (thump(150, 75, 0.14, 0.035), 0, -21)))
    return out


@sfx("sell", mix=-20.5, bus="ui", voices=2, pitch_var=0.04)
def sell():
    out = []
    for i, (a, b) in enumerate(((0.36, 0.95), (1.5, 2.2))):
        slide = hit(C + "card-shove-1", None, None, 0.95, start=-14, out=80)
        coin = lp(seg("coin_spin", a, b, 0.9, out=200), 8500)
        out.append(stack((slide, 0, -20), (coin, 0.09, -19)))
    return out


@sfx("cant_afford", mix=-21, bus="ui", voices=1, pitch_var=0.02)
def cant_afford():
    # the till drawer does not open; two flat notes on the reeds
    x = organ([(0, [53, 59], 0.17, 74), (0.24, [52, 58], 0.34, 70)], 120, 0.12, stops=(40, 30, 110), wet=-20, trem=4)
    return [stack((hit("latches4", 0.05, 0.25, 0.8, start=-14), 0, -19), (fit(x, 0.34, 60), 0.0, -21), (hit("latches4", 0.29, 0.5, 0.75, start=-14), 0.12, -22))]


@sfx("reroll", mix=-20.5, bus="ui", voices=2, pitch_var=0.05)
def reroll():
    out = []
    for i, (a, b) in enumerate(((0.12, 0.72), (1.35, 2.0), (2.25, 2.95))):
        cards = seg(C + "card-shuffle", a, b, 1.0, out=60)
        out.append(stack((cards, 0, -18), (hit(C + "card-place-%d" % (1 + i), None, None, 0.9, start=-9, end=-28), len(cards) / SR - 0.04, -19)))
    return out


@sfx("lock", mix=-21, bus="ui", voices=2, pitch_var=0.04)
def lock():
    return [stack((hit(R + "metalLatch", None, None, 0.8, start=-14), 0, -18), (hit("latches4", 0.29, 0.5, 1.0, start=-14), 0.055, -20)),
            stack((hit("latches4", 0.05, 0.25, 1.05, start=-14), 0, -19), (hit(R + "metalLatch", None, None, 0.9, start=-14), 0.06, -18))]


@sfx("upgrade_bolt", mix=-17, lufs=-16, range_m=60, voices=3, pitch_var=0.05)
def upgrade_bolt():
    """A ratchet, and the bolt sits."""
    out = []
    for i, (k, a, b, r) in enumerate((("ratchet_click", 13.43, 13.93, 1.12), ("ratchet_click", 11.75, 12.56, 1.35), ("socket5", 2.33, 3.72, 1.7))):
        turn = bell(shelf(seg(k, a, b, r, out=15), 6500, -5), 2600, 4, 0.9)
        sec = len(turn) / SR
        seat = hit("rd_metalwood:metal_hit_0%d" % (1 + i), None, None, 1.05, end=-36)[: int(0.3 * SR)]
        out.append(firm(stack((turn, 0, -17), (seat, sec, -18), (thump(170, 80, 0.12, 0.03), sec, -21)), 18))
    return out


# --- interface -----------------------------------------------------------------------------------------------------

@sfx("ui_hover", mix=-35, bus="ui", voices=4, pitch_var=0.05, low=200)
def ui_hover():
    return [hit(C + "card-slide-%d" % n, None, None, 1.5, start=-8, end=-22)[: int(0.06 * SR)] for n in (1, 2, 3, 4)]


@sfx("ui_click", mix=-25, bus="ui", voices=4, pitch_var=0.04, low=80)
def ui_click():
    # price gun: spring, stamp
    out = []
    for a, b, n in ((0.74, 0.84, 1), (1.1, 1.2, 2), (2.09, 2.18, 3)):
        out.append(stack((hit("hole_punch", a, b, 1.05, start=-14, end=-34), 0, -18), (hit(C + "card-place-%d" % n, None, None, 1.25, start=-8, end=-26)[: int(0.09 * SR)], 0.004, -20), (thump(230, 120, 0.06, 0.014), 0, -23)))
    return out


@sfx("ui_back", mix=-26, bus="ui", voices=3, pitch_var=0.04, low=80)
def ui_back():
    return [stack((hit(R + "bookFlip%d" % n, None, None, 0.9, start=-14, end=-32, out=40)[: int(0.2 * SR)], 0, -20), (hit(C + "card-place-%d" % n, None, None, 0.85, start=-8, end=-26), 0.02, -20)) for n in (1, 2)]


@sfx("ui_open", mix=-23.5, bus="ui", voices=2, pitch_var=0.03, low=70)
def ui_open():
    out = []
    for n, k in ((1, "cardboard_gnarl"), (2, "tin_lid")):
        flap = hit(C + "cards-pack-open-%d" % n, None, None, 0.9, start=-20, end=-40, out=60)
        box = hit(k, 0.02, 0.35, 1.0, start=-20, out=80)
        out.append(stack((seg(C + "cards-pack-take-out-%d" % n, 0.05, 0.36, 1.1, out=60, inn=10), 0, -21), (flap, 0.06, -19), (box, 0.02, -23)))
    return out


@sfx("ui_close", mix=-24.5, bus="ui", voices=2, pitch_var=0.03, low=60)
def ui_close():
    return [stack((seg(C + "card-shove-%d" % n, 0.1, 0.32, 1.2, out=50), 0, -22), (hit(R + "bookClose", None, None, 1.0 + 0.08 * n, start=-14), 0.05, -18)) for n in (1, 2)]


@sfx("ping", mix=-18.5, bus="ui", voices=3, pitch_var=0.0, low=200)
def ping():
    # the brass bell on the counter, hit twice
    b = seg("rd_100sfx:bell_01", 0.015, 1.1, 1.12, out=500)
    return [stack((fade(b[: int(0.4 * SR)], 0, 200), 0, -20), (b, 0.13, -18))]


@sfx("vote_cast", mix=-21, bus="ui", voices=4, pitch_var=0.04)
def vote_cast():
    """Rubber stamp on a form."""
    out = []
    for i, (k, r) in enumerate((("bookPlace1", 0.95), ("bookPlace2", 1.0), ("bookClose", 0.8))):
        out.append(stack((hit(R + k, None, None, r, start=-12, end=-34), 0, -18), (hit("hole_punch", 0.74, 0.84, 0.7, start=-14), 0, -22), (thump(170, 80, 0.12, 0.028), 0, -20),
                         (hit("paper_slide", 0.4, 0.62, 1.2, out=60), 0.06, -29)))
    return out


@sfx("vote_clash", mix=-15, lufs=-15, bus="ui", voices=2, pitch_var=0.0)
def vote_clash():
    """Two people want the same thing."""
    out = []
    for t0, t1 in ((7.23, 7.95), (4.87, 5.7)):
        steel = lp(seg("weap_scrapes", t0, t1, 1.1, out=200), 9000)
        bell_ = seg("rd_100sfx:bell_03", 0.04, 1.4, 1.0, out=600)
        low = tune([(band.TIMPANI, 120, [(0, 41, 2, 118)]), (band.TROMBONE, 95, [(0, [41, 42], 1.4, 100)]), (band.TUBA, 100, [(0, 29, 1.4, 104)])], 120, 0.6)
        out.append(stack((hit("epic_punch", 0.42, 1.3, 1.1, start=-14, out=500), 0, -17), (steel, 0, -19), (bell_, 0.05, -18), (fit(low, 1.4, 600), 0, -17)))
    return out


# --- waves and stings ----------------------------------------------------------------------------------------------

@sfx("countdown_tick", mix=-22, bus="ui", voices=2, pitch_var=0.0)
def countdown_tick():
    x = organ([(0, [58, 65], 0.16, 88)], 120, 0.1, stops=(90, 80, 20), wet=-20, trem=2)
    wood = hit("rd_metalwood:wood_hit_02", None, None, 1.2, start=-12, end=-30)[: int(0.09 * SR)]
    return [stack((fit(x, 0.2, 70), 0, -19), (wood, 0, -19))]


@sfx("countdown_go", mix=-17, bus="ui", voices=1, pitch_var=0.0)
def countdown_go():
    x = organ([(0, [65, 70, 74, 77], 1.0, 112)], 120, 0.5, [(0, 46, 0.9, 110)], wet=-13, bright=1)
    b = seg("rd_100sfx:bell_03", 0.04, 1.3, 1.05, out=600)
    return [stack((fit(x, 0.95, 350), 0, -17), (b, 0, -20), (thump(120, 55, 0.3, 0.07), 0, -18))]


@sfx("wave_start", mix=-16, lufs=-16, bus="ui", voices=1, pitch_var=0.0)
def wave_start():
    # races, bingo, war: the same call does for all three
    call = [(0, 65, 0.3, 104), (0.33, 65, 0.15, 96), (0.5, 65, 0.3, 104), (1.0, 70, 0.45, 110), (1.5, 74, 0.45, 112), (2.0, [70, 74, 77], 1.6, 116)]
    x = organ(call, 132, 0.6, [(0, 41, 0.9, 104), (1.0, 46, 0.9, 104), (2.0, 34, 1.5, 114)], wet=-13, bright=1)
    b = tune([(band.TRUMPET, 96, call), (band.TIMPANI, 116, [(0, 41, 0.4, 104), (0.5, 41, 0.3, 96), (1.0, 46, 0.4, 104), (1.5, 46, 0.3, 104), (2.0, 46, 1.6, 118)]),
              (band.DRUMS, 104, [(b_, 38, 0.1, v) for b_, v in ((0, 92), (0.33, 70), (0.5, 88), (0.83, 66), (1.0, 96), (1.33, 72), (1.5, 96), (1.67, 78), (1.83, 88))] + [(2.0, 49, 2, 108), (2.0, 36, 0.3, 112)])], 132, 1.0)
    return [stack((fit(x, 2.0, 550), 0, -16), (reverb(fit(b, 2.2, 700), "room", -14)[: int(2.4 * SR)], 0, -17))]


@sfx("wave_clear", mix=-17, lufs=-16, bus="ui", voices=1, pitch_var=0.0)
def wave_clear():
    # the same call, going home
    call = [(0, [70, 77], 0.45, 98), (0.5, [67, 75], 0.45, 94), (1.0, [65, 74], 0.45, 94), (1.5, [63, 72], 0.3, 88), (1.83, [65, 74], 0.15, 86), (2.0, [58, 62, 65, 70], 1.9, 98)]
    x = organ(call, 116, 0.7, [(0, 46, 0.9, 92), (1.0, 53, 0.45, 90), (1.5, 41, 0.45, 90), (2.0, 46, 1.8, 98)], wet=-12)
    v = tune([(band.VIBES, 96, [(b, [n + 12 for n in c], d, v - 8) for b, c, d, v in call]), (band.DRUMS, 78, [(0, 42, 0.1, 70), (0.5, 42, 0.1, 60), (1, 42, 0.1, 70), (1.5, 42, 0.1, 60), (2.0, 51, 2, 78), (2.0, 36, 0.3, 90)]),
              (band.PIZZ, 96, [(0, 46, 0.4, 96), (0.5, 53, 0.4, 88), (1.0, 53, 0.4, 92), (1.5, 41, 0.4, 92), (2.0, 46, 0.5, 100)])], 116, 1.0)
    return [stack((fit(x, 2.2, 800), 0, -17), (fit(v, 2.5, 900), 0, -18))]


@sfx("level_up", mix=-17, lufs=-16, bus="ui", voices=1, pitch_var=0.0)
def level_up():
    run = [(0, 65, 0.15, 96), (0.17, 70, 0.15, 96), (0.33, 74, 0.15, 98), (0.5, 77, 0.15, 100), (0.67, 82, 0.15, 102), (0.83, 77, 0.15, 96), (1.0, [70, 74, 77, 82], 1.6, 110)]
    x = organ(run, 128, 0.6, [(1.0, 46, 1.4, 106)], wet=-13, bright=1.5)
    v = tune([(band.GLOCK, 88, [(b, (n if not isinstance(n, list) else n[-1]) + 12, d, v) for b, n, d, v in run]), (band.DRUMS, 92, [(1.0, 49, 2, 96), (1.0, 36, 0.3, 104), (0.83, 38, 0.1, 78), (0.67, 38, 0.1, 64)])], 128, 1.0)
    harp = seg("harp_gliss", 0.15, 1.2, 1.7, out=250)
    return [stack((fit(x, 1.6, 500), 0, -16), (fit(v, 1.8, 700), 0, -21), (harp, 0, -24))]


@sfx("combo_up", mix=-23, bus="ui", voices=2, pitch_var=0.0, low=120)
def combo_up():
    """Six files, low to high."""
    out = []
    for i, n in enumerate((65, 67, 70, 72, 74, 77)):
        x = organ([(0, [n, n + 5], 0.12, 92), (0.13, [n + 5, n + 9], 0.24, 100)], 120, 0.2, stops=(95, 80, 20), wet=-17, trem=6, bright=1)
        snap = hit(C + "card-place-%d" % (1 + i % 3), None, None, 1.3, start=-8, end=-26)[: int(0.09 * SR)]
        out.append(stack((fit(x, 0.34, 130), 0, -18), (snap, 0, -22)))
    return out


@sfx("headline_sting", mix=-14.5, lufs=-15, bus="ui", voices=1, pitch_var=0.0)
def headline_sting():
    # tomorrow's front page, slapped on the counter
    slap = stack((hit("paper_newspaper", 0.1, 0.6, 0.8, start=-20, out=120), 0, -18), (hit(R + "bookPlace3", None, None, 0.7, start=-12), 0, -17), (thump(110, 48, 0.3, 0.07), 0, -17))
    news = [(0.5, [58, 65, 70, 74], 0.2, 112), (0.75, [58, 65, 70, 74], 0.2, 104), (1.0, [59, 66, 71, 75], 0.4, 112), (1.5, [58, 65, 70, 74, 77], 1.6, 118)]
    x = tune([(band.BRASS, 112, news), (band.TROMBONE, 100, [(b, [c[0] - 12, c[0]], d, v) for b, c, d, v in news]), (band.TIMPANI, 116, [(0.5, 46, 0.3, 108), (1.0, 47, 0.3, 108), (1.5, 46, 1.4, 120)]),
              (band.XYLO, 90, [(0.5 + 0.125 * i, 82 + (i % 2) * 5, 0.1, 86) for i in range(8)]), (band.DRUMS, 104, [(0.5, 49, 1, 96), (1.5, 49, 2, 112), (1.5, 36, 0.3, 112)])], 138, 0.8)
    x = lp(hp(reverb(x, "room", -12), 130), 6500)
    return [stack((slap, 0, -15), (fit(x, 2.0, 600), 0, -15))]


@sfx("boss_intro_sting", mix=-11.5, lufs=-12.5, bus="ui", voices=1, pitch_var=0.0, limit_db=8)
def boss_intro_sting():
    x = tune([(band.CHURCH, 118, [(0, [34, 41, 46, 52, 58], 5.2, 118), (2.0, [53, 59, 64], 3.2, 112)]), (band.TROMBONE, 112, [(0, [34, 46], 3.6, 118), (2.0, [40, 52], 2.4, 116)]), (band.TUBA, 118, [(0, 34, 3.6, 120)]),
              (band.CHOIR, 92, [(0.5, [58, 59, 64], 4.4, 96)]), (band.TIMPANI, 122, [(0, 34, 1, 124), (1.5, 34, 0.3, 90), (1.75, 34, 0.3, 100), (2.0, 34, 2, 124), (3.5, 34, 0.3, 90), (3.75, 34, 0.3, 100), (4.0, 34, 2, 124)]),
              (band.DRUMS, 104, [(0, 49, 3, 112), (0, 36, 0.5, 120), (2.0, 36, 0.5, 118), (4.0, 36, 0.5, 118)])], 108, 1.8)
    x = reverb(x, "hall", -9)
    braam = seg("bram5", 0.3, 4.3, 1.0, out=1700)
    groan = seg("metal_groan13", 0.2, 3.0, 0.85, out=1200, inn=30)
    return [fade(stack((fit(x, 4.6, 1500), 0, -13), (braam, 0, -15), (groan, 0.6, -21), (thump(60, 23, 1.4, 0.4), 0, -12), (seg("epic_punch", 0.4, 2.0, 0.85, out=900), 0, -15), (seg("the_gong", 0.1, 4.0, 0.7, out=2000), 0, -20)), 0, 900)]


@sfx("boss_dead", mix=-11.5, lufs=-12.5, bus="ui", voices=1, pitch_var=0.0, limit_db=8)
def boss_dead():
    lead = [(0, [58, 65, 70], 0.9, 112), (1.0, [63, 67, 72], 0.9, 114), (2.0, [65, 70, 74], 0.9, 116), (3.0, [65, 69, 75], 0.6, 114), (3.66, [65, 69, 72], 0.3, 108), (4.0, [58, 65, 70, 74, 77], 4.0, 122)]
    ped = [(0, [34, 46], 0.95, 116), (1.0, [39, 51], 0.95, 114), (2.0, [38, 50], 0.95, 114), (3.0, [29, 41], 0.95, 118), (4.0, [34, 46], 4.0, 124)]
    x = organ(lead, 112, 1.2, ped, wet=-10, bright=1.5, stops=(108, 100, 50), kind="hall", trem=18)
    b = tune([(band.BRASS, 114, lead), (band.TUBA, 112, [(b_, c[0], d, v) for b_, c, d, v in ped]), (band.TIMPANI, 120, [(0, 46, 0.9, 118), (1, 51, 0.9, 110), (2, 50, 0.9, 110), (3, 41, 0.5, 112), (3.5, 41, 0.2, 100), (3.75, 41, 0.2, 108), (4.0, 46, 3, 124)]),
              (band.TUBULAR, 104, [(0, 70, 2, 110), (4.0, 82, 4, 116)]), (band.DRUMS, 110, [(0, 49, 2, 112), (0, 36, 0.4, 118), (4.0, 49, 3, 120), (4.0, 57, 3, 110), (4.0, 36, 0.4, 120)] + [(3.0 + 0.1 * i, 38, 0.1, 52 + 6 * i) for i in range(10)])], 112, 2.0)
    crowd = seg("hiphip", 6.0, 9.3, 0.96, out=900, inn=80)
    return [fade(stack((seg("epic_punch", 0.4, 2.0, 0.95, out=900), 0, -14), (thump(64, 24, 1.3, 0.38), 0, -13), (fit(x, 5.0, 1700), 0, -14), (reverb(fit(b, 5.2, 1800), "hall", -10)[: int(5.6 * SR)], 0, -14), (crowd, 2.1, -22)), 0, 1200)]


@sfx("victory_sting", mix=-14, lufs=-14, bus="ui", voices=1, pitch_var=0.0)
def victory_sting():
    call = [(0, 65, 0.3, 108), (0.33, 65, 0.15, 100), (0.5, 65, 0.3, 108), (1.0, [65, 70], 0.45, 112), (1.5, [70, 74], 0.45, 112), (2.0, [74, 77], 0.6, 116), (2.67, [70, 74], 0.3, 110), (3.0, [70, 74, 77, 82], 3.4, 120)]
    x = organ(call, 126, 1.0, [(0, 41, 0.9, 108), (1.0, 46, 0.9, 108), (2.0, 41, 0.9, 110), (3.0, [34, 46], 3.2, 120)], wet=-11, bright=1.5, kind="hall")
    b = tune([(band.TRUMPET, 104, call), (band.TROMBONE, 100, [(1.0, [58, 62], 0.45, 104), (1.5, [58, 65], 0.45, 104), (2.0, [57, 63], 0.9, 108), (3.0, [46, 58, 62, 65], 3.2, 114)]), (band.TIMPANI, 118, [(0, 41, 0.9, 108), (1, 46, 0.9, 108), (2, 41, 0.6, 110), (2.67, 41, 0.3, 110), (3, 46, 3, 122)]),
              (band.GLOCK, 88, [(3.0, 94, 2, 100), (3.33, 98, 1, 90), (3.67, 101, 1, 92), (4.0, 106, 2, 96)]), (band.DRUMS, 106, [(b_, 38, 0.1, v) for b_, v in ((0, 96), (0.33, 74), (0.5, 92), (1.0, 98), (1.5, 98), (2.0, 100), (2.33, 80), (2.5, 88), (2.67, 96), (2.83, 104))] + [(3.0, 49, 3, 116), (3.0, 36, 0.4, 118)])], 126, 1.6)
    crowd = seg("lads_downit", 6.1, 9.6, 1.0, out=1200, inn=200)
    return [fade(stack((fit(x, 3.6, 1000), 0, -14.5), (reverb(fit(b, 3.9, 1200), "hall", -11)[: int(4.3 * SR)], 0, -14.5), (crowd, 1.3, -22)), 0, 900)]


@sfx("defeat_sting", mix=-15, lufs=-15, bus="ui", voices=1, pitch_var=0.0)
def defeat_sting():
    """The call again in the minor, and then somebody pulls the plug on the organ."""
    call = [(0, 65, 0.45, 104), (0.5, 65, 0.22, 96), (0.75, 65, 0.22, 98), (1.0, [61, 70], 0.95, 106), (2.0, [61, 68], 0.95, 102), (3.0, [58, 61, 65], 4.0, 104)]
    x = organ(call, 104, 0.6, [(0, 41, 0.95, 100), (1.0, 46, 0.95, 102), (2.0, 44, 0.95, 100), (3.0, [34, 46], 4.0, 106)], wet=-12, stops=(96, 84, 70))
    t = 3.0 * 60 / 104
    x = pitch_env(x, [1, 1, 0.97, 0.72, 0.38, 0.2], [0, t + 0.35, t + 0.6, t + 1.3, t + 2.2, t + 3.0])
    n = len(x)
    s = np.arange(n) / SR
    x = x * np.interp(s, [0, t + 0.5, t + 1.6, t + 2.6], [1, 1, 0.6, 0.0])
    click = hit("breaker_on", 0.04, 0.6, 0.85)
    return [fade(stack((fit(x, t + 2.6, 500), 0, -15), (click, t + 0.38, -21), (hit("timpani", 0, 2, 0.85, out=900), t, -19)), 0, 500)]


# Scoreboard. Keep the same paper cut for both directions of each price tag.
def _page(i, speed, duration):
    a = (.0, .21, .5, .12)[i]
    x = hit("paper_a4", a, a + .6, speed)
    return norm(fade(x[:round(duration * SR)], 1, 32))


def _press(i, speed=1):
    a = (.07, 8.29, 11.20, .07)[i]
    x = hit("f_mug_wood", a, a + .15, speed, start=-14)
    return norm(fade(lp(x, 950)[:round(.11 * SR)], .5, 48))


@sfx("board_sheet", mix=-26, bus="ui", voices=1, pitch_var=.02)
def board_sheet():
    return [hp(_page(i, r, .25), 360) for i, r in enumerate((1.12, 1.24, 1.16))]


@sfx("board_strip", mix=-22, bus="ui", voices=1, pitch_var=.02)
def board_strip():
    return [mix((norm(fade(hit("l_tape_short", r=r)[:int(.33*SR)], 1, 25)), 0, -3),
                (_press(i), .35, -1), (_page(i, .75, .15), .35, -10))
            for i, r in enumerate((.92, 1.02, 1.12))]


@sfx("board_mvp", mix=-19, bus="ui", voices=1, pitch_var=0)
def board_mvp():
    return [mix((_press(i, .78), 0, 0), (_page(i, .83, .14), 0, -5),
                (norm(hit("f_little_plastic", .064, .20, r)), .089, -7),
                (_press(i+1, 1.2), .35, -3), (_page(i+1, .91, .25), .35, -12))
            for i, r in enumerate((.91, 1.08))]


@sfx("trophy_down", mix=-14, bus="ui", voices=1, pitch_var=0, end=-100)
def trophy_down():
    out = []
    for r, delay in ((.96, .112), (1.04, .135)):
        base = hit("wood_hard1", 0, .25, .53*r, start=-12, out=180)
        brass = seg("metallic_ring", 2.26, 2.8, .48*r, inn=5)
        glass = hit("wineglass_hit", 1.08, 1.68, .84*r, start=-14, out=420)
        x = stack((lp(base, 1900), 0, -14), (lp(brass, 1250), .006, -25),
                  (glass, delay, -32))
        out.append(fade(x[:round(.9*SR)], out_ms=470))
    return out


@sfx("board_title", mix=-22, bus="ui", voices=4, pitch_var=.025)
def board_title():
    return [mix((_press(i, r), 0, 0), (lp(_page(i, r, .12), 2400), .003, -11))
            for i, r in enumerate((.81, .94, .88, 1.02))]


@sfx("board_up", mix=-24, bus="ui", voices=1, pitch_var=.02)
def board_up():
    return [hp(_page(i, 1.55, .15), 1300) for i in range(3)]


@sfx("board_down", mix=-24, bus="ui", voices=1, pitch_var=.02)
def board_down():
    return [mix((lp(_page(i, .82, .15), 1600), 0, -5), (_press(i, .86), .04, -3)) for i in range(3)]

@sfx("board_cap", mix=-15, bus="ui", voices=1, pitch_var=0.015, low=300)
def board_cap():
    out = []
    for r in (1.05, 1.12, 1.19):
        crack = hit("beercap", 1.44, 1.55, r, start=-16, out=35)
        ring = hp(seg("metallic_ring", 2.26, 2.97, 1.36*r, inn=8, out=260), 1800)
        t = np.arange(len(ring)) / SR
        spin = ring * (0.72 + 0.28*np.cos(2*np.pi*(21*r*t - 12*t*t)))
        out.append(stack((crack, 0, -16), (spin, 0.035, -23)))
    return out


@sfx("board_cap_land", mix=-19, range_m=60, voices=2, pitch_var=0.02, low=160)
def board_cap_land():
    out = []
    for i, r in enumerate((0.89, 0.95, 1.01)):
        panel = hit("rebuild_ducts", 4+6*i, 4.18+6*i, 1.3, start=-12, out=85)
        cap = hit("bottlecaps", 0.24, 0.33, r, start=-16, out=48)
        layers = [(panel, 0, -19), (rate(cap, 0.7), 0, -21)]
        for j, delay in enumerate((0.15, 0.267, 0.354, 0.418)):
            layers.append((rate(cap, 1.13+0.07*(j%2)), delay+0.004*i, -26-2*j))
        out.append(stack(*layers))
    return out
