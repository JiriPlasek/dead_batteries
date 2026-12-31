"""Release 0.4: the Landlord, 46 metres of council flats that fly on four gas boilers.

Everything about him is big and far away (30 to 150 m), so most of these are slow, low and long, and loud in the file itself:
the engine adds at most 3 dB to a file, however near it is. What has to happen at a certain moment says so."""
import functools

import numpy as np
from scipy import signal

import dsp
from sfxlib import *  # noqa: F401,F403
from sfxlib import at, firm, hit, noloop, seg, sfx, stack, tilt


def once(fn):
    """Works it out one time only, but notes its sources for the credits every time."""
    box = {}

    @functools.wraps(fn)
    def call(*a):
        if a not in box:
            mine = set(dsp.used)
            dsp.used.clear()
            box[a] = (fn(*a), set(dsp.used))
            dsp.used.update(mine)
        dsp.used.update(box[a][1])
        return box[a][0]
    return call


def out_in(x, tau, hold=0.0):
    """Dies away by itself, with a time constant."""
    t = np.arange(len(x)) / SR
    return (x * np.exp(-np.maximum(t - hold, 0) / tau)).astype(np.float32)


def grow(x, db):
    """Gets louder from the first to the last moment."""
    return (x * g(np.linspace(-db, 0, len(x)))).astype(np.float32)


# --- the lines he hangs on ------------------------------------------------------------------------------------------

PING = 0.045                                # the line goes this long after the first fibre


@sfx("wire_snap", mix=-15, lufs=-13.5, range_m=320, voices=4, pitch_var=0.04, limit_db=9, start=-80, end=-44)
def wire_snap():
    """Nylon as thick as an arm, with a quarter of a block of flats on it. The last fibres, the line, and what is left of it going
    round in the air. A tight line answers with its high notes first: that is the falling note, and it was recorded on the
    steel stays of a yacht."""
    out = []
    for i, (stay, r, tone, fib, f, whip, gust) in enumerate(((7.958, 0.78, 0.36, 3.70, 92, 1.00, 2.5), (20.330, 0.92, 0.44, 4.04, 100, 1.14, 2.9), (3.921, 0.66, 0.30, 3.86, 84, 0.90, 2.2))):
        fibres = grow(seg("l_tension", fib, fib + 0.075, 1.5, out=2), 10)[: int(PING * SR)]
        line = hp(seg("l_stays", stay, stay + 0.9, r, out=300), 230, 3)
        tang = out_in(seg("l_zither1", 0.022, 1.4, tone, out=300), 0.30)
        crack = seg("l_whipcrack", 0.452, 0.60, whip, out=60)
        lash = out_in(seg("l_cable", 2.05, 4.6, gust, out=120), 0.17, 0.05)      # nine turns a second, and fewer
        x = stack((fibres, 0, -25), (line, PING, -12.5), (tang, PING, -15), (crack, PING, -18), (thump(1.5 * f, 0.6 * f, 0.4, 0.07), PING, -20), (lash, PING + 0.03, -20),
                  (seg("whip", 0.30, 0.75, 1.1 * whip, out=90), PING + 0.17 + 0.03 * i, -22))
        out.append(reverb(firm(x, 17), "canyon", -17)[: int(1.9 * SR)])
    return out


@sfx("wire_creak", mix=-19, lufs=-16, range_m=300, voices=4, pitch_var=0.05, start=-40, out=12)
def wire_creak():
    """The same line just before: it stretches in jerks, each one tighter than the last. Ends where the line goes."""
    out = []
    for a, b, c in ((3.28, 4.52, 2.10), (4.98, 5.92, 1.02)):
        strain = load("l_tension", a, b)
        n = len(strain) / SR
        strain = pitch_env(strain, [0.42, 0.55, 0.86], [0, 0.9, 1.65])
        fine = pitch_env(load("l_tension", c, c + 0.55), [0.30, 0.36], [0, 1.65])
        hull = seg("metal_moans4", 0.2, 2.0, 0.9, inn=300, out=30)[: int(1.65 * SR)]
        x = stack((grow(strain, 16), 0, -15), (grow(fine, 12), 0.1, -20), (grow(hull, 10), 0, -24))
        out.append(fade(reverb(firm(x, 14), "outdoor", -17)[: int(min(1.65, n / 0.5) * SR)], 60, 12))
    return out


# --- his stamp ------------------------------------------------------------------------------------------------------

@sfx("stamp_out", mix=-15, lufs=-15, range_m=260, voices=2, pitch_var=0.03, limit_db=8, out=25)
def stamp_out():
    """The rod is on the ground 0.32 s after this begins, and that is where it stops."""
    out = []
    for i, (r, wr) in enumerate(((0.80, 1.0), (0.72, 0.92))):
        valve = seg("air_nail", 1.338, 1.52, r, out=60)
        gas = grow(seg("steam_blast", 0.0, 0.36, r, out=20), -8)[: int(0.33 * SR)]
        rod = grow(pitch_env(load("robot_axle", 1.0 + 6.0 * i, 3.0 + 6.0 * i), [0.9, 1.6, 3.4], [0, 0.12, 0.33]), 9)
        rush = grow(seg("metal_whoosh21", 0.05, 0.60, 1.5 * wr, out=15), 6)[: int(0.33 * SR)]
        x = stack((hit("tank_impact", 0, 0.25, 1.5 * wr, out=90)[: int(0.12 * SR)], 0, -17), (valve, 0, -15), (gas, 0.005, -19), (rod, 0.0, -20), (rush, 0.0, -20))
        out.append(fade(x[: int(0.35 * SR)], 0.5, 25))
    return out


@sfx("stamp_hit", mix=-11, lufs=-11, range_m=280, voices=3, pitch_var=0.04, limit_db=10, end=-46)
def stamp_hit():
    """Forty tonnes of wood with a wet rubber sole, on tarmac. The ink comes last and gets everywhere."""
    out = []
    for i, (stone, wood, slab, wet, wa, smack, f) in enumerate(((5.215, 0.55, 0.60, "gor_w14", 0.112, 0.80, 70), (8.550, 0.48, 0.52, "mud_splat3", 0.045, 0.70, 64), (16.02, 0.60, 0.66, "gor_w11", 0.052, 0.90, 76))):
        sole = stack((hit("leather_smack", 2.8, 2.98, 0.46, start=-12, end=-30, out=60), 0, -15), (seg(wet, wa, wa + 0.32, 0.62, out=160), 0.004, -17))
        ink = stack((seg("jelly09", 0.066, 0.20, smack, out=50), 0.012, -16), (seg("borax63", 0.29, 0.47, 0.8 * smack, out=90), 0.035, -20), (out_in(seg("sm_splat4", 2.0 + i, 2.9 + i, 0.9, out=200), 0.22), 0.09, -26))
        x = stack((hp(seg("h_bridge_xl", 0.0, 0.50, wood, out=350), 45), 0, -15), (seg("h_bridge_large", 0.0, 0.45, 1.5 * wood, out=250), 0.002, -13.5), (hit("stone_house", stone, stone + 0.9, 1.35 * slab, start=-14, out=400), 0, -14.5),
                  (thump(1.7 * f, 0.62 * f, 0.7, 0.14), 0, -15), (hp(seg("ex_deep02", 0.0, 1.1, 1.1, out=900), 50), 0.004, -17), (hp(seg("l_concrete", 0.0, 0.8, 1.1, out=600), 300), 0.002, -20), (sole, 0, -14), (ink, 0, -16))
        out.append(reverb(firm(x, 14), "outdoor", -20)[: int(1.5 * SR)])
    return out


@sfx("stamp_back", mix=-18, lufs=-16, range_m=240, voices=2, pitch_var=0.04, limit_db=8, start=-36)
def stamp_back():
    """The sole does not want to let go of the ground. Then the rod is back in its shaft after half a second, tooth by tooth, locks, and
    breathes out."""
    out = []
    for i, (peel, pa, pr) in enumerate((("l_tape_duct", 0.425, 0.42), ("l_tape_rips", 1.92, 0.40))):
        stick = grow(seg(peel, pa, pa + 0.17, pr, out=60), 8)
        suck = seg("l_skinpeel", 2.98 - 1.17 * i, 3.18 - 1.17 * i, 0.62, out=50)
        x = [(stick, 0, -16), (suck, 0.0, -19), (hit("borax16", None, None, 0.7, start=-18, out=80)[: int(0.2 * SR)], 0.16, -21)]
        k = 13
        for j in range(k):
            u = (j + 0.5) / k                                                   # equal steps of rod, on the way the rod moves
            t = 0.5 - np.sin(np.arcsin(1 - 2 * u) / 3)
            a = (0.690, 1.562, 3.168)[j % 3]
            x.append((stack((seg("ratchet_click", a, a + 0.06, 0.50 + 0.012 * j, out=30), 0, -16), (hit("steel_barrel", 0.0, 0.12, 1.7 + 0.03 * j, out=60)[: int(0.05 * SR)], 0, -21)), 0.03 + 0.5 * t, -21 + 2.5 * np.sin(np.pi * u)))
        x += [(hit("tank_impact", 0, 0.8, 1.15 - 0.1 * i, out=350)[: int(0.5 * SR)], 0.535, -17), (hit("latches4", 0.0, 0.3, 0.6, out=60)[: int(0.15 * SR)], 0.555, -20), (out_in(seg("hydr2", 0.112, 0.80, 0.85 + 0.1 * i, out=200), 0.25), 0.60, -22)]
        out.append(reverb(stack(*x), "outdoor", -21)[: int(1.35 * SR)])
    return out


# --- his paperwork --------------------------------------------------------------------------------------------------

def ring_in(sec, layers):
    """Lay clips round a circle of exactly `sec` seconds: what runs over the end goes on at the start."""
    n = int(round(sec * SR))
    out = np.zeros(n)
    for x, t, d in layers:
        np.add.at(out, (int(t * SR) + np.arange(len(x))) % n, np.asarray(x, dtype=np.float64) * g(d))
    return out.astype(np.float32)


@once
def flaps():
    """Single beats of a big sheet of paper in the air."""
    raw = (("paper_a4", 0.045, 0.155), ("paper_a4", 0.160, 0.270), ("paper_a4", 0.335, 0.400), ("paper_a4", 0.410, 0.480), ("paper_a4", 0.530, 0.660), ("paper_a4", 0.885, 0.960), ("paper_newspaper", 0.150, 0.260), ("paper_newspaper", 0.300, 0.420),
           ("paper_newspaper", 0.470, 0.590), ("paper_flick", 0.295, 0.380), ("paper_flick", 0.555, 0.640), ("paper_flick", 1.330, 1.440), ("l_newslight", 0.690, 0.760), ("l_shuffle", 0.360, 0.500), ("l_shuffle", 1.330, 1.470))
    return [at(hp(seg(k, a, b, 0.62, out=70, inn=14), 170), -20) for k, a, b in raw]


@sfx("paper_storm", mix=-23, loop=True, range_m=140, voices=2, pitch_var=0.0)
def paper_storm():
    """Unread post, hundreds of sheets as big as a car, on their way down. Every sheet beats the air a few times as it turns over;
    behind that is all the rest of it."""
    sec = 4.0
    r = dsp.rng(41)
    F = flaps()
    L = []
    for s in range(26):                                                         # sheets that can be told apart
        t, beats = r.uniform(0, sec), int(r.integers(3, 8))
        size, far, step = r.uniform(0.62, 1.15), r.uniform(0, 1) ** 1.4, r.uniform(0.085, 0.17)
        for b in range(beats):
            x = rate(F[int(r.integers(len(F)))], size * r.uniform(0.94, 1.06))
            L.append((lp(x, 9000 - 6500 * far), t, -13 * far - 7 * abs(2 * (b + 0.5) / beats - 1) + r.uniform(-2, 2)))
            t += step * r.uniform(0.8, 1.2) * (1 - 0.05 * b)
    near = ring_in(sec, L)
    mass = texture(rate(load("l_newsrum", 0.05, 4.3), 0.60), sec, 0.30, 7, 4)
    rush = texture(rate(load("l_shuffle", 2.0, 7.3), 0.52), sec, 0.24, 11, 4)
    air = dsp.loop_noise(len(near), 5, 120, 900, -4) * (1 + 0.35 * np.sin(2 * np.pi * np.arange(len(near)) / len(near) * 3)).astype(np.float32)
    bed = np.tile(stack((mass, 0, -21), (rush, 0, -22.5), (air, 0, -31)), 3)
    bed = hp(lp(bed, 5200), 160)[len(near):2 * len(near)]
    x = np.tile(stack((near, 0, -17), (bed, 0, -22.5)), 3)
    return [even(reverb(x, "outdoor", -17, tail=False), 1.0, 0.7)[len(near):2 * len(near)]]


@sfx("paper_burst", mix=-14, lufs=-14.5, range_m=150, voices=6, pitch_var=0.08, limit_db=9, end=-40)
def paper_burst():
    """A final demand goes off. A crack, the sheet goes to pieces, and the pieces take their time."""
    out = []
    r = dsp.rng(23)
    F = flaps()
    for i, (cr, rip, ra, rb, rr, f) in enumerate(((1.0, "l_magtear", 0.385, 0.82, 1.15, 150), (0.86, "paper_rip2", 0.20, 0.62, 1.10, 132), (1.12, "paper_tear5", 0.13, 0.56, 1.20, 165))):
        crack = out_in(seg("firecracker7", 0.0, 0.30, cr, out=200), 0.035, 0.01)
        burst = seg("l_tape_short", 0.205, 0.33, 0.62 + 0.1 * i, out=90)
        tear = out_in(seg(rip, ra, rb, rr, out=60), 0.10, 0.06)
        L = [(crack, 0, -14), (burst, 0.0, -15), (tear, 0.012, -13.5), (thump(f, 62, 0.3, 0.06), 0, -18)]
        t = 0.07
        for j in range(17):                                                     # shreds, fewer and fewer
            L.append((shelf(hp(rate(F[int(r.integers(len(F)))], r.uniform(1.2, 2.2)), 450), 2500, 5), t, -17.5 - 12.0 * (t / 1.0) + r.uniform(-2, 1)))
            t += 0.022 + 0.055 * j / 9 * r.uniform(0.6, 1.4)
        L.append((out_in(seg("l_shuffle", 2.6 + i, 3.7 + i, 1.15, out=300, inn=30), 0.30), 0.04, -19))
        out.append(reverb(firm(stack(*L), 14.5), "outdoor", -18)[: int(1.35 * SR)])
    return out


# --- his four boilers -----------------------------------------------------------------------------------------------

def fit(x, n):
    """Exactly n samples, for a loop whose length moved a little while its ends were made to meet."""
    return signal.resample(np.asarray(x, dtype=np.float64), n).astype(np.float32)


def ring(key, a, sec, r=1.0, xf=1.2, tonal=True, win=0.8):
    """A steady recording as a loop of exactly `sec` seconds."""
    x = even(rate(load(key, a, a + (sec + xf) * r + 0.4), r), win)
    return fit(noloop(x, sec, xf, tonal), int(round(sec * SR)))


@once
def engine(sec=8.0):
    """What the four of them sing, without the flames: mains hum that is not quite the same in any two, a boiler room, and a wet
    finger going round the rim of a wine glass, twice, at the interval nobody would choose."""
    hum = sum(ring("l_transformer", a, sec, r) for a, r in ((2.0, 0.900), (4.0, 0.9045), (7.0, 0.911), (11.0, 0.9155)))
    room = ring("l_boiler_near", 6.0, sec, 0.50, win=1.5)
    turn = np.sin(np.pi * np.arange(int(sec * SR)) / (sec * SR)) ** 2              # the two take turns
    glass = stack((ring("l_crystal", 4.0, sec, 1.42, win=2.5) * (0.2 + 0.8 * turn), 0, -20), (ring("l_crystal", 13.0, sec, 2.0, win=2.5) * (1 - 0.8 * turn), 0, -22))
    n = len(hum)
    return sat(np.tile(hum, 3), 5)[n:2 * n], room, glass                        # driven on a circle, or the join clicks


@sfx("boiler_hum_loop", mix=-20, loop=True, range_m=350, voices=1, pitch_var=0.0, low=26)
def boiler_hum_loop():
    """All four from below: gas flames, warm and wide, and inside them the note of the engines."""
    sec = 8.0
    n = int(sec * SR)
    hum, room, glass = engine(sec)
    gas = lp(np.tile(ring("l_gasburner", 3.0, sec, 0.65), 3), 2600)[n:2 * n]
    slow = dsp.loop_noise(n, 3, 3.0, 13.0)                                        # flames flap, they do not hiss
    roar = dsp.loop_noise(n, 4, 55, 420, -4) * (1 + 0.33 * slow)
    x = stack((hum, 0, -20.5), (gas, 0, -20.5), (roar, 0, -23), (room, 0, -24.5), (glass, 0, -25.5))
    return [reverb(np.tile(x, 3), "canyon", -20, tail=False)[2 * n:]]


@sfx("boiler_blow", mix=-11, lufs=-12, range_m=340, voices=3, pitch_var=0.04, limit_db=9, end=-44)
def boiler_blow():
    """One of them goes. The bang is short, because an explosion goes with it: glass, gas, the fuse box, and then the engine finds out."""
    out = []
    hum, room, glass = engine()
    for i, (pane, arcs, top, sec) in enumerate((("g_shards_large", 1.02, 1.12, 2.35), ("l_winsmall", 4.92, 1.05, 2.15))):
        bang = stack((out_in(seg("ex_ol8", 0.0, 0.9, 1.1 - 0.12 * i, out=700), 0.16, 0.03), 0, -14), (hit("breaker_on", 0.0, 0.3, 0.55, out=120), 0, -15), (out_in(seg("elec_fuse", 0.0, 0.5, 0.9, out=300), 0.10), 0, -15))
        gas = out_in(seg("fire_ignite", 0.0, 1.6, 0.9 + 0.15 * i, out=600), 0.22, 0.06)
        glas = stack((hp(seg(pane, 0.0, None, 0.92, out=200), 350), 0, -15), (hp(seg("l_glassfall", 0.0, None, 0.85, out=300), 700), 0.10, -20))
        arc = [(out_in(seg("hv_arcs", arcs, arcs + 0.38, 0.9, out=120), 0.12, 0.05), 0.02, -17)] + [(seg("hv_arcs", arcs + d, arcs + d + 0.09, 1.0, out=50, inn=4), t, l) for d, t, l in ((0.5, 0.52 + 0.1 * i, -26), (0.9, 0.83, -28), (1.3, 1.36 - 0.12 * i, -30))]
        # the note: up once more, then down, and it stumbles more and more
        way = ([1.0, top, 0.86, 0.60, 0.36, 0.20], [0, 0.10, 0.45, 1.05, 1.70, sec])
        t = t_axis(sec)
        lame = np.cumsum(np.interp(t, [0, sec], [17, 5.5])) / SR
        lame = 1 - np.interp(t, [0, 0.3, 1.2, sec], [0.0, 0.15, 0.55, 0.85]) * (0.5 + 0.5 * np.sin(2 * np.pi * lame + i))
        note = [pitch_env(np.tile(v, 2)[int((4.0 - 2.6 * i) * SR):], *way) for v in (hum, room, glass)]
        note = stack((shelf(sat(note[0], 16), 220, 8), 0, -16), (note[1], 0, -19), (sat(note[2], 9), 0, -16.5))
        note = note * lame[: len(note)] * np.interp(t[: len(note)], [0, 0.05, 1.3, sec], [0, 1, 0.8, 0.0]) ** 1.2
        x = stack((bang, 0, -13), (gas, 0.015, -16), (glas, 0.0, -15.5), *arc, (note, 0.03, -13.5))
        out.append(reverb(firm(x, 14.5), "outdoor", -18)[: int((sec + 0.45) * SR)])
    return out


# --- the people who live in him -------------------------------------------------------------------------------------

@once
def household():
    """What can fall over in a council flat, one thing at a time."""
    raw = (("l_sinkplates", 0.075, 0.55), ("l_sinkplates", 1.35, 1.65), ("l_plates", 0.24, 0.44), ("l_plates", 0.44, 0.80), ("l_china", 0.115, 0.55), ("l_china", 5.44, 5.90), ("h_dishes", 0.22, 0.75),
           ("l_cutlery", 0.12, 0.88), ("l_cutlery", 1.12, 2.40), ("glass_wine", 0.0, 0.7), ("glass_beer", 0.0, 0.7),
           ("h_cupboard", 4.77, 5.55), ("h_cupboard", 8.74, 9.30), ("h_cupboard", 11.55, 12.05), ("h_cupboard", 16.86, 17.30), ("wood_pile22", 0.0, 0.8), ("wood_debris2", 0.0, 0.8))
    return [at(hp(hit(k, a, b, 1.0, start=-20, out=90), 90), -20) for k, a, b in raw]


@sfx("estate_rattle", mix=-13.5, lufs=-14, range_m=280, voices=2, pitch_var=0.05, limit_db=9, start=-34, end=-48)
def estate_rattle():
    """Thirty flats lose their crockery at once, then a television, and somewhere at the back a piano. When it is over, a dog has an
    opinion."""
    out = []
    H = household()
    for i, (seed, tv, piano, plate, dog) in enumerate(((5, 0.58, 0.98, 1.72, 2.02), (12, 0.80, 0.46, 1.60, 1.94))):
        r = dsp.rng(seed)
        walls = []
        for j in range(46):
            t = np.clip(r.gamma(2.2, 0.19) - 0.10, 0.0, 1.40)
            k = int(r.integers(0, 11)) if r.random() < 0.62 else int(r.integers(11, len(H)))
            far = r.random() ** 0.8
            walls.append((lp(rate(H[k], r.uniform(0.80, 1.08)), 8000 - 5600 * far), t, -11 * far))
        many = reverb(mix(*walls), "concrete", -12)
        slab = stack((lp(seg("h_cupboard", 8.74, 9.6, 0.42, out=300), 900), 0, -18), (lp(seg("l_quake5", 0.4 + i, 1.9 + i, 0.8, out=500, inn=60), 400), 0, -21))
        set_ = hit("l_crt", 0.10, 1.1, 0.86, start=-16, out=300)
        up = "piano_smash" if i == 0 else "l_pianobar"
        keys = lp(seg(up, 0.05, 1.6, 0.72 + 0.10 * i, out=600), 3200)
        keys = reverb(stack((keys, 0, -20), (lp(seg("piano_string", 0.03, 1.4, 0.8, out=500), 2600), 0.05, -23)), "hall", -8)
        spin = stack(*[(hit("l_plates", 0.44, 0.62, 1.18 + 0.02 * q, start=-14, end=-30, out=60)[: int(0.09 * SR)], 0.17 * (1 - 0.86 ** q), -26 - 1.1 * q) for q in range(12)])
        bark = stack((seg("l_dogs_in", 1.62, 1.92, 0.96, out=90, inn=5), 0, -20), (seg("l_dogs_in", 0.24, 0.50, 0.99, out=90, inn=5), 0.34, -21)) if i == 0 else seg("l_dog_far", 0.02, 0.62, 0.94, out=90, inn=5)
        bark = reverb(lp(bark, 4200), "concrete", -14)
        x = stack((many, 0, -14.5), (slab, 0, -18), (set_, tv, -18.5), (keys[: int(1.9 * SR)], piano, -20.5), (spin, plate, -27), (bark, dog, -21.5))
        out.append(reverb(firm(x, 14.5), "outdoor", -17)[: int(2.95 * SR)])
    return out


DROP = 2.40                                 # landlord.gd: seconds from up there to down here


@sfx("estate_fall", mix=-8, lufs=-9.5, range_m=450, voices=1, pitch_var=0.0, limit_db=10, low=24, start=-200, end=-52, out=500)
def estate_fall():
    """Forty-six metres of building come down. The ground is at exactly 2.40 s; nothing here may move that, so the start is not
    trimmed. What rolls off him afterwards stays 10 dB and more below the impact: his edge has to be heard over it."""
    n = int(DROP * SR)
    r = dsp.rng(8)
    H = household()
    # on the way
    snap = seg("ship_creaks7", 0.44, 1.7, 0.72, out=500)
    groan = pitch_env(load("metal_groan13", 0.12, 5.2), [0.95, 0.78, 1.05], [0, 1.0, DROP])[:n]
    low = dsp.loop_noise(n, 31, 38, 260, -3) * np.linspace(0.12, 1, n) ** 1.6
    high = dsp.loop_noise(n, 32, 350, 2600, -5) * np.linspace(0.0, 1, n) ** 3.2
    gust = pitch_env(load("fire_wind", 8.8, 13.2), [0.55, 0.9, 1.5], [0, 1.5, DROP])[:n]
    slide = [(lp(rate(H[int(r.integers(len(H)))], r.uniform(0.8, 1.05)), 4200), DROP * (0.10 + 0.86 * r.random() ** 0.6), -9 * r.random()) for _ in range(26)]
    way = stack((snap, 0, -21), (grow(groan, 13), 0, -17), (low, 0, -17.5), (high, 0, -21), (grow(gust, 10), 0, -19), (mix(*slide), 0, -22))
    way = shelf(reverb(pad(way, n)[:n], "outdoor", -16, tail=False), 120, -10, high=False)       # the low end belongs to the ground
    hold = int(0.075 * SR)                                                      # the world breathes in
    way[n - hold:] *= g(np.linspace(0, -11, hold)) * np.linspace(1, 0.35, hold)
    # the ground
    windows = mix(*[(lp(hp(hit(k, None, None, q, start=-16, out=200), 500), 7500), t, d) for k, q, t, d in (("l_pane5", 0.80, 0.0, 0), ("l_winsmall", 0.90, 0.02, -2), ("bz_glass4", 0.74, 0.055, -2), ("l_pane4", 0.92, 0.11, -4), ("g_shards_large", 0.80, 0.17, -5))])
    flats = mix(*[(lp(rate(H[int(r.integers(len(H)))], r.uniform(0.75, 1.0)), 5500), min(0.9, r.exponential(0.22)), -8 * r.random()) for _ in range(30)])
    ground = stack((sat(thump(96, 33, 1.6, 0.24), 8), 0, -13.5), (out_in(hp(seg("ex_deep02", 0.0, 3.4, 0.80, out=1500), 42), 0.45, 0.02), 0, -14.5), (hit("stone_house", 2.50, 3.6, 0.42, start=-14, out=900), 0, -12), (out_in(hit("l_concrete", 0.0, 2.7, 0.78, start=-20, out=900), 0.7, 0.1), 0, -11.5),
                   (hit("tank_impact", 0, 1.5, 0.5, out=700), 0, -14),
                   (hit("rusty_collapse", 0.05, 3.2, 0.80, start=-14, out=900), 0, -16), (hit("wood_debris13", 0.0, 1.3, 0.55, start=-14, out=500), 0.004, -17), (windows, 0.01, -17), (flats, 0.02, -18))
    # and what comes after him
    rest = stack((seg("l_rubble8", 0.24, 5.0, 0.92, out=1500, inn=40), 0.12, -20), (seg("l_mine", 5.75, 9.6, 0.95, out=1800, inn=30), 0.25, -21), (seg("l_collapse8", 3.9, 7.2, 0.9, out=900, inn=60), 0.75, -24), (seg("l_tiles", 9.9, 14.2, 1.0, out=700, inn=40), 1.0, -30),
                 (seg("metal_moans4", 0.45, 4.4, 0.66, out=900, inn=200), 1.35, -24), (hit("l_sinkplates", 1.35, 1.75, 0.95, start=-18, out=120), 3.12, -29))
    x = mix((way, 0, -2), (at(firm(ground, 11.5), -9.5), DROP, 0), (rest, DROP, 0))
    x[0] = 1e-3
    return [reverb(x, "canyon", -17)[: int(6.5 * SR)]]


@sfx("rim_wub", mix=-12, lufs=-12, range_m=340, voices=6, pitch_var=0.03, limit_db=8, low=26, start=-34, out=70)
def rim_wub():
    """His edge rolls over one spot, as a coin does before it lies down: a round push from below, a boom as of a steel door, and the
    dish moans with it. Short and without a tail, because they come closer and closer together. (With more of a bend in the
    moan it turned into a cartoon.)"""
    out = []
    n = int(0.33 * SR)
    t = np.arange(n) / SR
    for i, (f, ma, mr, eu) in enumerate(((60, 1.12, 1.00, 6.30), (57, 1.22, 0.93, 7.45), (64, 1.06, 1.07, 8.10), (58, 1.30, 0.97, 9.02))):
        body = np.sin(2 * np.pi * np.cumsum(f * (1 - 0.25 * t / 0.33)) / SR) * np.minimum(t / 0.010, 1) * np.exp(-np.maximum(t - 0.06, 0) / 0.07)
        body = hp(sat(body.astype(np.float32), 12), 45)
        belly = np.minimum(t / 0.045, 1) ** 1.2 * np.exp(-np.maximum(t - 0.12, 0) / 0.075)
        moan, fifth, hull = (pitch_env(load(k, a, a + 1.4 * r), [0.62 * r, 0.66 * r, 0.60 * r], [0, 0.11, 0.33])[:n] * belly for k, a, r in (("metal_moans4", ma, mr), ("metal_moans4", ma + 0.05, 1.52 * mr), ("metal_groan13", 1.0 + 0.9 * i, 0.95 * mr)))
        door = out_in(hit("factory_door", 0.0, 0.8, 0.62 * mr, start=-14, out=200)[:n], 0.10, 0.03)
        knock = out_in(hit("tank_impact", 0.0, 0.5, 0.74 + 0.04 * i, start=-14, out=200)[:n], 0.09, 0.02)
        rail = hp(seg("l_euler", eu, eu + 0.12, 0.30, out=60)[:n], 300) * np.exp(-t / 0.09)
        grit = hp(hit("l_concrete", 0.30 * i, 0.30 * i + 0.3, 0.9, start=-14, out=200), 250)[:n]
        x = stack((body, 0, -19), (moan, 0, -14.5), (fifth, 0, -16), (bp(hull, 120, 1500), 0, -17), (door, 0, -15.5), (knock, 0.002, -18), (rail, 0, -24), (grit, 0.003, -23))
        out.append(firm(x, 13)[:n])
    return out


# --- his doors and his eye ------------------------------------------------------------------------------------------

def slats(times, r0, r1):
    """Steel slats going round the drum of a roller shutter, one after the other."""
    L = []
    for j, t in enumerate(times):
        q = r0 + (r1 - r0) * j / max(1, len(times) - 1)
        a, b = ((16.375, 16.470), (16.540, 16.640), (16.745, 16.850), (16.300, 16.370))[j % 4]
        clack = stack((seg("l_garage2", a, b, 0.95 * q, out=50, inn=2), 0, -17), (hit("steel_barrel", 0.0, 0.20, 1.9 * q, start=-14, out=60)[: int(0.07 * SR)], 0, -19), (hit("latches4", 0.290, 0.42, 0.62 * q, start=-14, out=50)[: int(0.09 * SR)], 0, -20))
        L.append((clack, t, -1.5 * (j % 3)))
    return mix(*L)


@sfx("shutter_open", mix=-14, lufs=-14.5, range_m=260, voices=2, pitch_var=0.04, limit_db=8, end=-46)
def shutter_open():
    """The roller shutter of a loading bay, in a hurry: the catch, slat after slat round the drum, and the stop at the top."""
    times = 0.10 + 0.78 * np.linspace(0, 1, 13) ** 0.82
    motor = even(seg("l_garage2", 1.05, 2.60, 1.45, out=90, inn=40), 0.3, 0.8)[: int(0.95 * SR)]
    scrape = seg("shelf_scrape", 4.70, 6.90, 2.2, out=80, inn=40)[: int(0.90 * SR)]
    sheet = grow(seg("metal_whoosh37", 0.27, 1.75, 1.55, out=60, inn=30), 5)[: int(0.92 * SR)]
    catch = stack((hit("latches4", 0.05, 0.25, 0.60, start=-16, out=120), 0, -16), (hit("tank_impact", 0.0, 0.4, 1.10, start=-14, out=160), 0.004, -17))
    stop = stack((out_in(hit("factory_door", 0.0, 0.8, 0.95, start=-14, out=400), 0.14, 0.03), 0, -15), (hit("steel_barrel", 0.0, 0.8, 0.85, start=-14, out=400), 0.0, -17), (hit("latches4", 0.29, 0.5, 0.7, start=-14, out=90), 0.012, -20))
    x = stack((catch, 0, -17), (slats(times, 0.80, 1.12), 0, -15.5), (motor, 0.05, -20), (scrape, 0.06, -20.5), (sheet, 0.04, -20.5), (stop, 0.93, -15.5))
    return [reverb(firm(x, 14.5), "outdoor", -18)[: int(1.55 * SR)]]


@sfx("shutter_close", mix=-13, lufs=-13.5, range_m=280, voices=2, pitch_var=0.04, limit_db=8, end=-46)
def shutter_close():
    """The same shutter let go: faster and faster, and then the concrete."""
    times = 0.03 + 0.72 * np.linspace(0, 1, 13) ** 0.70
    scrape = seg("shelf_scrape", 6.70, 8.30, 1.9, out=20, inn=30)[: int(0.78 * SR)]
    fall = grow(seg("l_garage2", 24.4, 25.6, 1.40, out=10, inn=20), 6)[: int(0.78 * SR)]
    slam = stack((out_in(hit("factory_door", 0.0, 1.6, 0.78, start=-14, out=700), 0.19, 0.04), 0, -13), (hit("tank_impact", 0.0, 0.9, 0.72, start=-14, out=400), 0, -15), (hit("l_concrete", 0.0, 0.5, 1.0, start=-20, out=250), 0.0, -20), (hit("latches4", 0.05, 0.25, 0.55, start=-14, out=90), 0.10, -21))
    x = stack((slats(times, 1.10, 0.86), 0, -17), (grow(scrape, 5), 0, -21), (fall, 0, -20), (slam, 0.79, -13))
    return [reverb(firm(x, 14.5), "outdoor", -17)[: int(1.65 * SR)]]


def lids(times, rates, last, ring_rate):
    """Six steel lids, each as big as a garage door, sliding over one another."""
    L = []
    for j, (t, q) in enumerate(zip(times, rates)):
        slide = seg("metal_whoosh21", 0.86, 1.14, 1.25 * q, out=70, inn=25)
        tick = stack((hit("latches4", 0.290, 0.42, 0.55 * q, start=-14, out=60)[: int(0.11 * SR)], 0, -18), (hit("steel_barrel", 0.0, 0.4, 1.25 * q, start=-14, out=110)[: int(0.16 * SR)], 0, -17))
        L += [(at(slide, -21), max(0.0, t - 0.03), 0), (at(tick, -18.5), t + 0.055, 0)]
    whine = pitch_env(load("robot_axle", 1.0, 4.0), [0.55 * ring_rate, 0.9, 0.55 / ring_rate], [0, 0.35, 0.68])
    return stack((mix(*L), 0, -16), (fade(whine, 40, 90), 0.0, -24), (last, times[-1] + 0.07, -15.5))


@sfx("eye_open", mix=-14, lufs=-14.5, range_m=330, voices=2, pitch_var=0.0, limit_db=8, end=-44)
def eye_open():
    """Six lids fold away, and the last one locks. After this he looks at you, so nothing else he does may sound like it: six
    even beats, upwards."""
    lock = stack((hit("factory_door", 0.0, 0.5, 1.25, start=-14, out=250), 0, -17), (hit("tank_impact", 0.0, 0.5, 1.30, start=-14, out=250), 0, -16), (seg("hydr2", 0.112, 0.50, 1.1, out=200), 0.03, -23))
    x = lids([0.02 + 0.098 * j for j in range(6)], [0.80 * 2 ** (j * 1.6 / 12) for j in range(6)], lock, 0.8)
    return [reverb(firm(x, 14.5), "outdoor", -17)[: int(1.15 * SR)]]


@sfx("eye_close", mix=-14, lufs=-14.5, range_m=330, voices=2, pitch_var=0.0, limit_db=8, end=-44)
def eye_close():
    """And back, downwards, with the weight of all six on the last beat."""
    shut = stack((out_in(hit("factory_door", 0.0, 0.9, 0.90, start=-14, out=400), 0.12, 0.03), 0, -14), (hit("tank_impact", 0.0, 0.7, 0.85, start=-14, out=350), 0, -15))
    x = lids([0.0 + 0.092 * j for j in range(6)], [1.30 / 2 ** (j * 1.6 / 12) for j in range(6)], shut, 1.25)
    return [reverb(firm(x, 14.5), "outdoor", -19)[: int(1.10 * SR)]]


# --- small things, up close -----------------------------------------------------------------------------------------

@sfx("window_break", mix=-13, lufs=-13.5, range_m=170, voices=5, pitch_var=0.07, limit_db=9, end=-46)
def window_break():
    """The big window of the control tower, or one of his: a pane as high as a man, and what is still falling a second later."""
    out = []
    for i, (pane, pr, sheet, rain, ra, rb) in enumerate((("l_pane5", 0.86, "l_winsmall", "l_glassfall", 0.45, 1.45), ("l_pane4", 0.92, "bz_glass4", "g_shards16", 10.72, 11.60), ("bz_glass4", 0.78, "g_shards_large", "g_shards16", 16.05, 17.75))):
        thud = stack((lp(hit("wood_hard1", None, None, 0.62, start=-14, out=150)[: int(0.30 * SR)], 2500), 0, -16), (thump(125, 55, 0.3, 0.06), 0, -19))
        burst = hp(hit(pane, None, None, pr, start=-14, out=300), 190)
        spray = hp(hit(sheet, None, None, 0.95, start=-14, out=250), 400)
        late = hp(seg(rain, ra, rb, 0.95, out=300, inn=60), 900)
        x = stack((thud, 0, -14.5), (burst, 0, -13), (spray, 0.018, -17), (late, 0.55, -24))
        out.append(reverb(firm(x, 14.5), "outdoor", -19)[: int(1.9 * SR)])
    return out


@sfx("ink_splat", mix=-19, lufs=-17, range_m=70, voices=6, pitch_var=0.09, limit_db=8, end=-40)
def ink_splat():
    """Ink out of a stamp, thin and cold, not blood: a slap, and drops that land on a car roof."""
    out = []
    for i, (slap, a, b, r, wet, wa, wb) in enumerate((("jelly09", 0.066, 0.20, 1.10, "gor_w14", 0.112, 0.30), ("borax63", 0.29, 0.47, 1.05, "gor_w11", 0.052, 0.24), ("jelly09", 0.070, 0.21, 0.92, "mud_splat3", 0.045, 0.26))):
        drops = []
        q = dsp.rng(60 + i)
        t = 0.07
        for j in range(7):
            c = float(q.uniform(2.0, 4.6))
            drops.append((hit("sm_splat4", c, c + 0.12, q.uniform(1.3, 1.9), start=-14, end=-26, out=30)[: int(0.05 * SR)] * g(-0.9 * j), t, 0))
            t += float(q.uniform(0.025, 0.075))
        flat = bp(hit("leather_smack", 2.8, 2.98, 0.95 - 0.1 * i, start=-12, end=-30, out=60), 230, 2200)
        x = stack((shelf(hp(seg(slap, a, b, r, out=60), 160), 5000, -8), 0, -16), (shelf(hp(seg(wet, wa, wb, 1.0, out=90), 160), 5000, -5), 0.002, -16.5), (flat, 0.0, -18.5), (mix(*drops), 0, -25))
        out.append(reverb(firm(x, 15), "outdoor", -23)[: int(0.75 * SR)])
    return out


@sfx("clamp_on", mix=-15, lufs=-15, range_m=70, voices=4, pitch_var=0.04, limit_db=8, end=-42)
def clamp_on():
    """A wheel clamp: the yellow plate swings round, the jaw bites, and the lock goes home. Somebody has done this before."""
    out = []
    for i, (r, teeth) in enumerate(((0.86, (0.690, 1.562, 3.168)), (0.80, (3.168, 0.690, 1.562)))):
        swing = grow(seg("metal_whoosh37", 0.30 + 0.5 * i, 0.55 + 0.5 * i, 2.2, out=8, inn=15), 8)
        jaw = stack((hit("latches4", 0.050, 0.25, r, start=-14, out=80), 0, -16), (hit("steel_barrel", 0.0, 0.5, 1.75 * r, start=-14, out=200)[: int(0.24 * SR)], 0, -16.5), (hit("tank_impact", 0.0, 0.3, 2.1 * r, start=-14, out=100)[: int(0.12 * SR)], 0, -18))
        bite = [(hit("ratchet_click", a, a + 0.07, 0.72, start=-14, out=30), 0.115 + 0.042 * j, -20 + 0.8 * j) for j, a in enumerate(teeth)]
        lock = stack((hit("old_lock", (0.285, 0.365)[i], (0.36, 0.47)[i], 0.85, start=-14, out=60), 0, -17), (hit("latches4", 0.290, 0.42, 1.0, start=-14, out=60), 0.012, -18))
        x = stack((swing, 0, -23), (jaw, 0.075, -14.5), *[(b, t + 0.03, l) for b, t, l in bite], (lock, 0.31, -16.5), (seg("t_chain_move", 0.05, 0.50, 1.15, out=150, inn=5), 0.34, -26))
        out.append(reverb(firm(x, 15), "outdoor", -22)[: int(0.95 * SR)])
    return out


@sfx("spat_out", mix=-13, lufs=-13.5, range_m=260, voices=3, pitch_var=0.04, limit_db=8, start=-80, end=-44)
def spat_out():
    """He has had enough of a car: a breath of pressure, the shot out of the pipe at 0.045 s, and all the air that comes after it.
    A thump under it turned it into a drum, so there is none. The joke is that it is so matter-of-fact."""
    out = []
    for i, (gun, a, cork, wet, wa) in enumerate((("potato1", 0.0, "l_cork", "gor_w14", 0.112), ("potato2", 6.0, "l_corkpop", "gor_w11", 0.052))):
        breath = grow(seg("air_release", 0.12, 0.30, 1.0, out=4, inn=8)[: int(0.05 * SR)], 9)
        shot = hit(gun, a, a + 0.8, 0.62 + 0.05 * i, start=-14, out=250)
        pop = lp(hit(cork, None, None, 0.34, start=-14, out=80)[: int(0.22 * SR)], 3200)
        nail = out_in(seg("air_nail", 1.338, 1.85, 0.55, out=300), 0.16, 0.03)
        gust = out_in(seg("air_release", 0.0 if i == 0 else 2.09, 1.2 if i == 0 else 3.3, 0.80, out=300, inn=3), 0.24, 0.05)
        x = stack((breath, 0, -22), (shot, 0.045, -15.5), (pop, 0.045, -18.5), (nail, 0.045, -17), (gust, 0.05, -14), (seg(wet, wa, 0.34, 0.60, out=120), 0.05, -18.5), (seg("whoosh_titan", 0.35, 1.2, 1.15, out=300, inn=40), 0.12, -18.5))
        out.append(reverb(firm(x, 14.5), "outdoor", -17)[: int(1.3 * SR)])
    return out


# --- the lift in the silo -------------------------------------------------------------------------------------------

def endless(src, hz, low, octaves, per, mid, wide):
    """A sound that rises for ever: `src` (a loop that sounds at `hz`) climbs `octaves` octaves from `low`, `per` seconds for each,
    comes out of nothing and goes into nothing, and is laid over itself once per octave. What leaves at the end of the loop is
    exactly what the next voice below it has at the start."""
    n = int(round(per * SR))
    total = n * octaves
    u = np.arange(total) / n                                                    # octaves climbed so far
    speed = low * 2.0 ** u / hz
    pos = np.cumsum(speed) - speed[0]
    pos %= len(src)
    y = np.interp(pos, np.arange(len(src) + 1), np.append(src, src[0]))
    y *= np.exp(-0.5 * ((u - np.log2(mid / low)) / wide) ** 2) * np.sin(np.pi * u / octaves) ** 0.5
    return y.reshape(octaves, n).sum(0).astype(np.float32)


@sfx("silo_lift_loop", mix=-22, loop=True, range_m=60, voices=2, pitch_var=0.0, low=60)
def silo_lift_loop():
    """A beam of light in a concrete shaft, and what is in it goes up: rubbed glass and air, always rising, never there."""
    per = 5.0
    a, b = ring("l_crystal", 4.0, 8.0, 1.0, win=2.5), ring("l_crystal1", 3.0, 6.0, 1.0, win=2.0)
    wind = dsp.loop_noise(int(6.0 * SR), 21, 420, 640) + 0.5 * dsp.loop_noise(int(6.0 * SR), 22, 800, 1150)
    n = int(round(2 * per * SR))
    half = int(n // 4)
    glass = np.tile(endless(a, 258.4, 82, 7, per, 900, 1.15), 2)
    fifth = np.roll(np.tile(endless(b, 842.0, 123, 6, per, 1300, 1.0), 2), 0)
    third = np.roll(np.tile(endless(a[::-1].copy(), 258.4, 82, 7, per, 1500, 0.9), 2), half)
    air = np.tile(endless(wind, 520, 90, 7, per, 2600, 1.3), 2)
    air2 = np.roll(np.tile(endless(wind[::-1].copy(), 520, 90, 7, per, 3600, 1.1), 2), half)
    dust = hp(even(np.tile(ring("l_shimmer", 9.0, 2 * per, 1.0, 1.5, False), 3), 1.0), 900)[n:2 * n]
    x = stack((glass[:n], 0, -19), (fifth[:n], 0, -23), (third[:n], 0, -24), (air[:n], 0, -20), (air2[:n], 0, -23), (dust, 0, -30))
    return [even(reverb(np.tile(x, 3), "concrete", -10, tail=False), 1.2, 0.5)[n:2 * n]]
