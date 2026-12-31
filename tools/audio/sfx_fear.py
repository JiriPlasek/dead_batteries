"""Release 0.4: fear. The moment the whole desert comes for you at once, coyotes, and what lives under the sand.

The voices are real ones: people, dogs, coyotes and an Aztec death whistle, slowed down or sped up like tape. What is far away
is dull and has more echo than voice; what comes nearer loses both."""
import numpy as np
from scipy import ndimage, signal

import dsp
from sfxlib import *  # noqa: F401,F403
from sfxlib import at, firm, hit, noloop, seg, sfx, stack, tilt
from sfx_landlord import endless, fit, grow, once, out_in, ring, ring_in


def frames(x, fn):
    """Changes a sound moment by moment: fn gets its spectrum as (pitch, time), the pitches in Hz and the times in s."""
    n, hop = 2048, 512
    f, t, S = signal.stft(np.asarray(x, dtype=np.float64), SR, nperseg=n, noverlap=n - hop)
    y = signal.istft(S * fn(np.abs(S), f[:, None], t[None]), SR, nperseg=n, noverlap=n - hop)[1]
    return pad(y[: len(x)].astype(np.float32), len(x))


def nearer(x, cut, dry, wet, room="canyon", curve=1.0):
    """Comes closer (or goes away): each pair is (at the start, at the end). cut: the highest pitch that gets through the air, in Hz;
    dry: the level of the thing itself; wet: the level of its echo, both in dB."""
    n = len(x)
    y = frames(x, lambda A, f, t: 1 / np.sqrt(1 + (f / (cut[0] * (cut[1] / cut[0]) ** (np.clip(t * SR / n, 0, 1) ** curve))) ** 4))
    u = np.linspace(0, 1, n) ** curve
    echo = reverb(y * g(wet[0] + (wet[1] - wet[0]) * u), room, 0.0)
    echo[:n] -= y * g(wet[0] + (wet[1] - wet[0]) * u)
    echo[:n] += y * g(dry[0] + (dry[1] - dry[0]) * u)
    return echo.astype(np.float32)


@once
def quiet_night(key, over=8.0, floor=-30.0):
    """A recording of the night without the night: only what stands out of the usual level at its own pitch is left."""
    def gate(A, f, t):
        L = 20 * np.log10(A + 1e-9)
        k = 1 / (1 + np.exp(-(L - np.median(L, axis=1, keepdims=True) - over) / 1.5))
        return g(floor * (1 - ndimage.uniform_filter(k, (3, 3))))
    return frames(load(key), gate)


def turned(x):
    """The same circle, begun where nothing happens."""
    k = int(0.05 * SR)
    e = 10 * np.log10(np.mean(np.asarray(x[: len(x) // k * k], dtype=np.float64).reshape(-1, k) ** 2, axis=1) + 1e-10)
    calm = np.abs(e - np.roll(e, 1)) + 0.5 * np.abs(e - np.roll(e, 2)) + 0.5 * np.abs(np.roll(e, -1) - np.roll(e, 1))
    return np.roll(x, -int(np.argmin(calm)) * k)


# --- the rush -------------------------------------------------------------------------------------------------------

CROWDS = (("y_battle", 0.03, 4.5), ("y_agony", 0.95, 5.1), ("f_mixed_aaah", 0.03, 4.6), ("g_fem_party", 0.02, 3.9), ("y_agony", 6.35, 10.6), ("group_scream3", 0.03, 6.9), ("y_agony", 11.55, 15.1), ("f_mixed_aaah", 16.03, 20.7), ("g_fem_party", 4.0, 8.0),
          ("f_mixed_aaah", 8.33, 13.0))


@sfx("horde_scream", mix=-12.5, lufs=-13, range_m=470, bus="ui", voices=1, pitch_var=0.02, limit_db=9, start=-30, end=-46, low=36, lead=1.3)
def horde_scream():
    """Everybody out there, at once, from one direction. The first are far away and dull; every 0.15 s another dozen joins in, and all of
    them are coming. Nearest at 2.1 to 2.5 s. Then they need their breath for running. The front they come from is 68 m away, and there
    it is as loud as it says here; that is what the long range is for.
    The game starts it together with the horn. At the same moment they bury each other, so the horn is alone for 1.3 s and is then
    answered: it is loudest at 3.3 to 3.5 s, and that is when the first of them are there."""
    out = []
    for i, (seed, slow, turn) in enumerate(((8, 0.77, 0), (11, 0.80, 4))):
        r = dsp.rng(seed)
        L = []
        for j in range(15):
            t = 0.0 if j < 1 else 1.92 * (j / 14) ** 0.85 + r.uniform(-0.05, 0.05)
            k, a, b = CROWDS[(j + turn) % len(CROWDS)]
            a += 0 if j < len(CROWDS) else r.uniform(0.0, 0.8)
            q = slow * r.uniform(0.91, 1.09)
            stop = 2.42 + 0.5 * r.random()
            L.append((at(seg(k, a, min(b, a + (stop - t) * q), q, out=r.uniform(140, 380), inn=4, ch=j % 2), -20), t, r.uniform(-4, 0) + (5 if not j else 0)))
        for k, a, b, q, t in (("ca_z32", 3.12, 4.4, 0.85, 0.7), ("matias_z3", 5.4, 7.3, 1.0, 1.0), ("ca_z32", 4.87, 6.3, 0.72, 1.25)):   # those who cannot scream any more
            L.append((at(seg(k, a, b, q, out=250, inn=40), -20), t, -7))
        for q, t in ((0.62 + 0.05 * i, 0.9), (0.80, 1.25)):                      # a whistle the Aztecs took to war, for the edge
            L.append((at(seg("y_whistle1", 0.05, 1.5, q, out=250, inn=60), -20), t, -9))
        voices = pad(hp(mix(*L), 190), int(2.95 * SR))[: int(2.95 * SR)]
        x = nearer(voices, (1900, 14000), (-12.5, 0), (-13, -17), curve=0.7)[: int(3.4 * SR)]
        n = len(x)
        ground = dsp.loop_noise(n, 50 + i, 36, 150, -5) * np.interp(np.arange(n) / SR, [0, 1.0, 2.4, 3.3], [0.0, 0.15, 1, 0.0]) * (1 + 0.5 * dsp.loop_noise(n, 60 + i, 2, 9))
        out.append(stack((sat(shelf(x, 2300, 6), 8), 0, -14), (ground, 0, -23)))
    return out


def join(a, b, ms=60):
    """One recording goes over into another one, at the same loudness."""
    k = int(ms * SR / 1000)
    w = np.linspace(0, np.pi / 2, k)
    b = b * g(loud(a[-int(0.2 * SR):]) - loud(b[: int(0.2 * SR)]))
    return np.concatenate([a[:-k], a[-k:] * np.cos(w) + b[:k] * np.sin(w), b[k:]]).astype(np.float32)


@sfx("posse_horn", mix=-14, lufs=-14, range_m=200, bus="ui", voices=1, pitch_var=0.0, limit_db=7, start=-34, end=-44, low=40)
def posse_horn():
    """The siren of a Sherman tank, turned by hand, and the whistle of a locomotive where there are no rails. The whistle stands and
    stops at 2.1 s; the siren climbs through it, and is still on its way down when the canyon answers."""
    q = 0.80
    siren = join(rate(load("t_siren_hand", 0.22, 1.72), q), rate(load("t_siren_hand", 4.93, 6.6), q * 0.955))
    siren = siren * np.interp(np.arange(len(siren)) / SR, [0, 0.5, 1.4, 2.4, 3.1], [0.5, 0.75, 1, 1, 0.0])
    whistle = fade(rate(load("y_hudson", 2.02, 4.02), 0.95), 6, 170)
    below = fade(rate(load("y_hudson", 2.02, 3.07), 0.5), 25, 200)
    x = stack((hp(whistle, 120) * g(np.linspace(1.5, -1.5, len(whistle))), 0, -15.5), (below, 0, -23), (siren, 0, -15.5))
    return [fade(reverb(sat(x, 5), "canyon", -13)[: int(3.35 * SR)], 3, 500)]


# --- an ordinary one starts to run ----------------------------------------------------------------------------------

@sfx("lunge_snarl", mix=-13.5, lufs=-14, range_m=60, voices=3, pitch_var=0.05, limit_db=8, start=-24, end=-40)
def lunge_snarl():
    """A scream on the way in, not out: the throat closes, the note climbs a little, and it stops dead because the lungs are full. Five
    throats; every one of them a person, with a dog or a dead man underneath."""
    out = []
    for (k, a, b, way, sec, back), (low, la, lb), lv, hot in (
            (("choke3", 0.02, 0.97, (0.95, 1.0, 1.12), 0.72, False), ("y_dog24", 3.86, 4.9), -22, 0),
            (("esm_breath5", 0.0, 0.93, (1.0, 1.0, 1.06), 0.78, False), ("ca_z32", 3.15, 4.2), -23, 6),
            (("choke3", 1.45, 1.90, (0.70, 0.72, 0.82), 0.58, False), ("y_dog33", 7.0, 7.9), -25, 8),
            (("serial1", 0.0, 1.0, (1.10, 1.15, 1.35), 0.62, True), ("y_dog24", 3.9, 4.9), -20, 0),
            (("bb_scream7", 0.10, 0.44, (0.55, 0.58, 0.70), 0.52, False), ("ca_z32", 4.9, 5.8), -20, 4)):
        v = load(k, a, b)
        v = fade(grow(pitch_env(v[::-1].copy() if back else v, list(way), [0, 0.35 * sec, sec]), 3), 3, 22)
        n = len(v)
        air = fade(seg("breath_strong", 0.25, 0.96, 0.71 / sec, inn=2)[:n], 2, 25)
        x = stack((v, 0, -14), (hp(air, 900), 0, -24), (seg(low, la, lb, 1.0, inn=4)[:n], 0, lv))
        out.append(reverb(sat(x, hot) if hot else x, "outdoor", -25)[: n + int(0.10 * SR)])
    return out


# --- coyotes --------------------------------------------------------------------------------------------------------

@sfx("coyote_howl", mix=-19, lufs=-17, range_m=220, voices=3, pitch_var=0.05, start=-34, end=-42, low=120)
def coyote_howl():
    """One of them calls, and it is not alone. All real, recorded in Oregon at night; a little slower than life, because these are the
    size of a car. The answers are further away than the question."""
    fall, loud_, sutton = quiet_night("y_coy_fall"), quiet_night("y_coy_loud"), quiet_night("y_coy_sutton")

    def cut(x, a, b, r, o=120):
        return fade(rate(x[int(a * SR):int(b * SR)], r), 15, o)
    out = []
    for lead, others in (
            ((fall, 10.45, 12.0, 0.80), ((sutton, 46.62, 48.0, 0.86, 0.62, -5), (loud_, 38.9, 40.2, 0.74, 1.05, -8))),
            ((fall, 23.25, 25.0, 0.86), ((fall, 10.9, 12.3, 0.72, 0.55, -6), (loud_, 21.9, 23.2, 0.82, 1.0, -8), (sutton, 16.2, 17.2, 0.9, 1.35, -9))),
            ((sutton, 46.60, 48.1, 0.76), ((fall, 34.15, 35.7, 0.78, 0.5, -4), (loud_, 32.0, 33.6, 0.80, 0.95, -8)))):
        L = [(at(hp(cut(*lead), 300), -20), 0.0, 0.0)]
        for x, a, b, r, t, d in others:
            L.append((at(reverb(lp(hp(cut(x, a, b, r), 300), 2600), "canyon", -4), -20), t, d))
        out.append(fade(reverb(lp(mix(*L), 5200), "canyon", -9)[: int(2.6 * SR)], 10, 600))
    return out


@sfx("coyote_growl", mix=-18, lufs=-16, range_m=45, voices=3, pitch_var=0.08, start=-26, end=-40)
def coyote_growl():
    """Teeth first. Dogs of every size, slowed down until none of them is small."""
    out = []
    for k, a, b, r in (("y_dog33", 7.02, 7.80, 0.70), ("y_dog24", 3.86, 4.72, 0.80), ("y_yorkie", 12.20, 12.98, 0.75)):
        v = seg(k, a, b, r, out=170, inn=6)
        out.append(shelf(sat(hp(v, 60), 4), 180, 3, high=False))
    return out


@sfx("coyote_bite", mix=-16.5, lufs=-15, range_m=40, voices=4, pitch_var=0.08, limit_db=9, end=-40)
def coyote_bite():
    """The jaw shuts, something that is not meat breaks, and the head goes from side to side with it. The throat never stops."""
    out = []
    for (teeth, ta, tq), (crack, ca, cb, cq, cl), (tear, ea, eb, eq, el), hz, (voice, va, vb, vq, vt, vl, dirt) in (
            (("f_fist_door", 1.46, 1.65), ("celery13", None, None, 0.96, -18.3), ("l_skinpeel", 2.24, 2.68, 0.93, -19.8), 9.5, ("y_dog33", 10.14, 10.60, 0.70, 0.026, -13.6, 3.4)),
            (("bat_head", 2.485, 1.54), ("celery13", None, None, 1.01, -15.4), ("cardboard_tear", 1.50, 1.95, 1.07, -17.3), 11.0, ("y_dog33", 1.00, 1.40, 0.92, 0.0, -12.2, 5.0)),
            (("king_takes", 1.98, 1.68), ("y_crushrattle", 1.03, 1.15, 0.80, -17.1), ("cardboard_tear", 0.30, 0.75, 0.90, -17.6), 9.0, ("y_dog24", 3.90, 4.36, 0.93, 0.009, -14.9, 6.0)),
            (("f_fist_door", 1.46, 1.27), ("polysnap", None, None, 0.87, -15.4), ("l_tape_rips", 0.50, 1.00, 0.76, -19.0), 9.0, ("y_dog33", 10.14, 10.60, 0.86, 0.031, -13.2, 2.6))):
        jaw = stack((hit(teeth, ta, ta + 0.12, tq, start=-10, end=-26, out=25), 0, -16), (hit(crack, ca, cb, cq, start=-14, out=50)[: int(0.16 * SR)], 0.001, cl), (thump(165, 78, 0.10, 0.022), 0, -21))
        rip = seg(tear, ea, eb, eq, out=140, inn=8)[: int(0.46 * SR)]
        rip = out_in(rip * (0.35 + 0.65 * np.abs(np.sin(np.pi * hz * np.arange(len(rip)) / SR))), 0.30, 0.10)
        snarl = sat(hp(seg(voice, va, vb, vq, out=130, inn=8), 70), dirt)
        out.append(firm(stack((jaw, 0, -14.5), (rip, 0.05, el), (snarl, vt, vl)), 15)[: int(0.62 * SR)])
    return out


@sfx("coyote_yelp", mix=-17, lufs=-15.5, range_m=55, voices=4, pitch_var=0.06, start=-24, end=-42)
def coyote_yelp():
    """It dies: one cry, and what is left of the air."""
    out = []
    for k, a, b, way, sec in (("y_pointer", 20.385, 21.50, (1.22, 1.20, 1.02), 0.92), ("y_pointer", 12.72, 13.95, (1.42, 1.40, 1.15), 0.86), ("y_collie", 7.92, 8.50, (0.80, 0.80, 0.66), 0.74)):
        v = pitch_env(load(k, a, b), list(way), [0, 0.5 * sec, sec])
        v = out_in(fade(v, 2, 260), 0.55, 0.25)
        out.append(reverb(v, "outdoor", -22)[: len(v) + int(0.10 * SR)])
    return out


# --- the worm -------------------------------------------------------------------------------------------------------

@once
def stones():
    """Rocks landing on rocks, one at a time."""
    return [at(hp(seg("y_rockdrop", a, b, 1.0, out=70), 60), -20) for a, b in ((0.450, 0.535), (0.538, 0.62), (0.70, 0.80), (0.815, 0.90), (0.905, 1.02), (1.88, 1.985), (1.988, 2.06), (2.12, 2.20), (2.22, 2.33))]


def rain(seed, count, first, tau, last, size=(0.45, 0.95), top=6500):
    """What went up comes down again, fewer and fewer."""
    r = dsp.rng(seed)
    S = stones()
    L = []
    for _ in range(count):
        t = min(last, first + r.exponential(tau))
        far = r.random()
        L.append((lp(rate(S[int(r.integers(len(S)))], r.uniform(*size)), top - 0.6 * top * far), t, -10 * far - 6 * (t - first) / (last - first)))
    return mix(*L)


@sfx("worm_rumble_loop", mix=-19, loop=True, range_m=130, voices=2, pitch_var=0.0, low=30)
def worm_rumble_loop():
    """It pushes itself along under the sand, four pushes in five seconds, none like the one before. The low part goes through the
    floor; the stones above it say where it is."""
    sec = 5.0
    n = int(sec * SR)
    p = np.arange(n) / n * 4
    push = np.interp(p % 1, [0, 0.12, 0.42, 1.0], [0.30, 0.55, 1.0, 0.30]) * np.interp(p, [0, 0.4, 1.4, 2.4, 3.4, 4.0], [0.92, 1.0, 0.78, 1.08, 0.86, 0.92])
    deep = ring("y_rumblef", 30.0, sec, 1.25, xf=1.0, tonal=False, win=0.5)
    earth = dsp.loop_noise(n, 71, 45, 380, -4) * (1 + 0.45 * dsp.loop_noise(n, 72, 5, 24))
    rocks = texture(rate(load("y_crushed", 11.4, 16.0), 0.40), sec, 0.45, 5, 4)
    sand = texture(rate(load("y_pebbles", 0.4, 6.0), 0.55), sec, 0.40, 6, 4)
    r = dsp.rng(9)
    body = ring_in(sec, [(lp(seg("y_mutation", a, a + 0.55, 0.42, out=300, inn=120), 900), t, r.uniform(-3, 0)) for a, t in ((0.25, 0.30), (15.2, 1.62), (11.35, 2.75), (32.3, 4.05))])
    big = ring_in(sec, [(lp(rate(stones()[k], q), 1800), t, d) for k, q, t, d in ((0, 0.34, 0.52, 0), (5, 0.40, 1.71, -3), (3, 0.30, 2.90, 0), (8, 0.42, 3.33, -5), (1, 0.36, 4.21, -2))])
    x = stack((deep * push, 0, -21), (earth * push, 0, -20), (lp(np.tile(rocks, 3), 1900)[n:2 * n] * push ** 1.3, 0, -21), (lp(np.tile(sand, 3), 3400)[n:2 * n] * push ** 2, 0, -25), (body, 0, -25), (big, 0, -23))
    return [turned(sat(np.tile(x, 3), 4)[n:2 * n])]


@sfx("worm_burst", mix=-10.5, lufs=-11, range_m=220, voices=2, pitch_var=0.04, limit_db=10, low=26, end=-46)
def worm_burst():
    """The ground breaks open in the first 0.03 s. What comes out roars through a throat full of slime for a second and a half, and
    what was lying on top of it comes down again for as long."""
    out = []
    for i, (crack, f, r1, r2) in enumerate(((5.452, 96, 0.80, 0.62), (11.13, 88, 0.72, 0.56))):
        ground = stack((sat(thump(f, 0.36 * f, 1.0, 0.17), 7), 0, -14), (hit("y_treestones", crack, crack + 1.0, 0.85, start=-14, out=500), 0, -14), (hit("soil13", 0.03, 1.3, 0.80, start=-14, out=500), 0, -16),
                       (hp(hit("stone_house", (5.215, 8.550)[i], (6.0, 9.35)[i], 0.70, start=-14, out=400), 90), 0, -16), (hp(out_in(hit("y_sandwood", 0.0, 1.35, 0.75, start=-20, out=600), 0.35, 0.05), 200), 0, -18))
        a = pitch_env(load("y_combo13", 0.12, 3.4), [r1 * 1.12, r1, 0.86 * r1], [0, 0.5, 1.9])
        b = pitch_env(load("y_camel7", 0.0, 1.2), [r2 * 1.15, r2, 0.9 * r2], [0, 0.6, 1.75])
        c = seg("seabeast4", 0.10 + 1.6 * i, 1.9 + 1.6 * i, 0.80, out=500, inn=5)
        roar = stack((fade(a, 25, 700), 0, -14), (fade(b, 20, 300), 0.03, -16.5), (hp(c, 500), 0.0, -19))
        roar = out_in(sat(shelf(roar, 250, -4, high=False), 5), 0.75, 0.75)
        down = rain(20 + i, 34, 0.45, 0.62, 2.30)
        sand = fade(seg("y_crushed", (56.2, 6.0)[i], (59.0, 8.9)[i], 1.0, out=1200, inn=350), 0, 0)
        x = stack((firm(ground, 13), 0, -12), (roar, 0.02, -13.5), (down, 0, -20), (hp(sand, 250), 0.35, -23), (lp(seg("y_mutation", (0.22, 32.15)[i], (1.0, 33.1)[i], 0.6, out=300, inn=20), 3500), 0.10, -20))
        x[0] = 1e-3
        out.append(reverb(x, "outdoor", -19)[: int(2.75 * SR)])
    return out


SLAP = 0.30                                 # it lands on you this long after the whip starts


@sfx("worm_lunge", mix=-13.5, lufs=-13, range_m=90, voices=3, pitch_var=0.05, limit_db=9, start=-80, end=-42)
def worm_lunge():
    """Two metres of wet muscle come round. The slap is at 0.30 s."""
    out = []
    for i, (wa, wr, cr, wet, wb, slap, sr, f) in enumerate(((0.30, 0.80, 2.05, 0.24, 1.0, 2.8, 0.52, 92), (0.27, 0.70, 2.60, 15.10, 0.95, 8.2, 0.46, 84), (0.31, 0.92, 3.12, 25.00, 1.1, 5.5, 0.50, 100))):
        n = int(SLAP * SR)
        air = grow(seg("whip", wa, 0.75, wr, out=8), 9)[-n:]
        gust = grow(seg("l_cable", cr, cr + 0.7, 1.7 + 0.2 * i, out=8), 12)[:n]
        drip = grow(seg("y_mutation", wet, wet + 0.32 * wb, wb, out=8, inn=20), 9)[-n:]
        way = pad(stack((fade(air, 30, 6), 0, -16), (fade(gust, 60, 6), max(0, SLAP - len(gust) / SR), -18), (hp(drip, 300), max(0, SLAP - len(drip) / SR), -18)), n)[:n]
        land = stack((hp(hit("leather_smack", slap, slap + 0.2, sr, start=-12, end=-30, out=80), 55), 0, -14), (hit("gor_w14", 0.10, 0.50, 0.70 + 0.1 * i, start=-10, out=150), 0, -15), (hit("jelly09", 0.066, 0.30, 0.60, start=-12, out=80), 0.004, -17),
                     (thump(1.7 * f, 0.62 * f, 0.22, 0.045), 0, -18.5), (out_in(seg("y_mutation", (0.50, 18.30, 32.80)[i], (0.95, 18.75, 33.2)[i], 0.85, out=200), 0.12, 0.02), 0.01, -17))
        x = np.concatenate([way, firm(land, 14)])
        x[0] = 1e-3
        out.append(reverb(x, "outdoor", -21)[: int(0.95 * SR)])
    return out


@sfx("worm_bite", mix=-13, lufs=-13, range_m=75, voices=2, pitch_var=0.05, limit_db=9, end=-42)
def worm_bite():
    """A mouth without teeth shuts on a car: flesh on sheet metal, the metal gives way, and then it sucks."""
    out = []
    for i, (scrap, sr, dent, da, db, rub, ra) in enumerate(((2.02, 0.62, "y_crushrattle", 2.32, 2.75, "y_metalrub", 0.42), (6.06, 0.56, "y_crushrattle", 2.86, 3.25, "y_sheet20", 0.34))):
        shut = stack((hit("gor_w11", 0.10, 0.45, 0.70, start=-14, out=120), 0, -15), (hit("leather_smack", 13.55, 13.72, 0.50, start=-12, end=-30, out=80), 0, -15), (hit("y_hitscrap", scrap, scrap + 0.4, sr, start=-16, out=200), 0.003, -14.5), (thump(130, 52, 0.25, 0.055), 0, -17))
        give = stack((hit(dent, da, db, 0.75, start=-18, out=150), 0.11, -17), (hit("car_metal1" if not i else "car_metal2", None, None, 0.80, start=-20, out=200)[: int(0.35 * SR)], 0.16, -19), (seg(rub, ra, ra + 0.45, 0.60, out=250, inn=40), 0.18, -24))
        suck = stack((seg("y_mutation", (11.36, 21.62)[i], (11.62, 22.0)[i], 0.62, out=120, inn=60), 0.30, -17), (seg("y_squeeze", 0.15 + 0.6 * i, 0.75 + 0.6 * i, 0.8, out=250, inn=80), 0.22, -21))
        out.append(reverb(firm(stack((shut, 0, -13), (give, 0, -15), (suck, 0, -17)), 15), "outdoor", -23)[: int(1.0 * SR)])
    return out


@sfx("worm_hiss", mix=-17.5, lufs=-16, range_m=90, voices=2, pitch_var=0.05, start=-30, end=-42)
def worm_hiss():
    """Air, pressed out past a lot of slime. It has seen you, as far as it can see."""
    out = []
    for i, (r, snake, low, sq) in enumerate(((0.95, 0.55, 0.62, 0.40), (0.78, 0.48, 0.50, 0.95))):
        v = seg("rdg_hiss11", 0.22, 1.66, r, out=260, inn=25)[: int(1.45 * SR)]
        n = len(v)
        bite = fade(rate(load("y_snake"), snake)[:n], 40, 300)
        air = fade(hp(texture(load("y_squeeze", sq, sq + 1.3), n / SR, 0.25, 3 + i, 4), 1200)[:n], 60, 300)
        slime = fade(rate(load("y_wriggle", (12.9, 2.3)[i], (14.9, 4.3)[i]), 0.85)[:n], 40, 250)
        gurgle = fade(rate(load("vb_gurgle2"), low)[:n], 60, 300)
        x = stack((v, 0, -16), (bite, 0, -16), (air, 0, -18), (slime, 0, -20.5), (gurgle, 0.05, -21.5))
        out.append(reverb(x * np.interp(np.arange(len(x)) / len(x), [0, 0.12, 0.6, 1], [0.7, 1, 0.9, 0.5]), "outdoor", -23)[: int(1.5 * SR)])
    return out


@sfx("worm_die", mix=-12, lufs=-12.5, range_m=200, voices=2, pitch_var=0.04, limit_db=8, start=-80, end=-46)
def worm_die():
    """The same throat, and the air goes out of it for good: down an octave, wetter and wetter. The rest of it reaches the ground at
    1.75 s."""
    out = []
    for i, (r, body, sea) in enumerate(((0.92, "y_roar13", 1.7), (0.84, "y_raptor", 0.2))):
        fall = [0, 0.35, 1.1, 2.2]
        a = pitch_env(np.tile(load("y_combo13", 0.12, 3.3), 1), [1.35 * r, 1.30 * r, 0.85 * r, 0.52 * r], fall)
        b = pitch_env(load("seabeast4", sea, 4.8), [1.30 * r, 1.25 * r, 0.80 * r, 0.50 * r], fall)
        c = pitch_env(load(body, 0.27, 1.75), [1.0 * r, 1.05 * r, 0.70 * r, 0.45 * r], fall)
        d = pitch_env(load("vb_ether4", 0.0, 1.7), [1.25 * r, 1.20 * r, 0.75 * r, 0.45 * r], fall)
        n = int(2.2 * SR)
        voice = stack(*[(fade(v, 8, 500), 0, l) for v, l in ((a, -15), (b, -15.5), (c, -17), (d, -17.5))])[:n]
        t = np.arange(len(voice)) / SR
        bubble = 1 - np.interp(t, [0.4, 2.2], [0, 0.75]) * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 2.2], [26, 9])) / SR))
        hush = [0, 1.15, 1.60, 1.70, 2.2]
        voice = voice * bubble * np.interp(t, hush, [1, 0.80, 0.55, 0.08, 0.03])
        wet = fade(texture(load("y_gush", 24.0, 31.0), 2.3, 0.22, 5 + i, 4), 300, 700)
        wet = wet * np.interp(np.arange(len(wet)) / SR, [0, 1.35, 1.60, 1.70, 2.3], [0.25, 1, 0.8, 0.15, 0.3])
        land = stack((sat(thump(118, 46, 0.45, 0.085), 5), 0, -16), (hp(hit("soil13", 0.03, 1.0, 0.62, start=-9, out=500), 45), 0, -16), (hit("y_fleshdrop", (13.78, 25.88)[i], (14.1, 26.3)[i], 0.70, start=-8, out=200), 0, -15.5),
                     (hit("mud_splat3", None, None, 0.55, start=-10, out=250), 0.002, -16), (hp(hit("y_sandwood", 0.0, 1.3, 0.8, start=-20, out=700), 300), 0.03, -23))
        x = stack((sat(voice, 6), 0, -13), (hp(wet, 200), 0.1, -20), (land, 1.75, -16.5))
        x[0] = 1e-3
        out.append(reverb(x, "outdoor", -19)[: int(2.85 * SR)])
    return out


@sfx("worm_squelch", mix=-17.5, lufs=-15.5, range_m=65, voices=6, pitch_var=0.09, limit_db=9, end=-40)
def worm_squelch():
    """Something hit it. It is mostly water."""
    out = []
    for i, (body, a, b, r, wet, wa, wr, gel) in enumerate((("gor_w14", 0.11, 0.45, 0.85, 0.42, 0.72, 0.95, "borax05"), ("gor_w11", 0.10, 0.45, 0.90, 18.24, 18.50, 0.85, "borax22"), ("y_fleshdrop", 2.25, 2.50, 1.00, 25.05, 25.35, 0.90, "borax16"), ("gor_w4", 0.0, 0.5, 0.80, 11.50, 11.75, 0.80, "borax63"))):
        x = stack((hp(hit(body, a, b, r, start=-14, out=120), 75), 0, -15), (hit("leather_smack", (2.8, 10.96, 5.5, 13.55)[i], (2.95, 11.05, 5.66, 13.70)[i], 0.75, start=-12, end=-28, out=50), 0, -18), (seg("y_mutation", wet, wa, wr, out=140, inn=2), 0.006, -15.5), (hit(gel, None, None, 0.75, start=-16, out=90)[: int(0.28 * SR)], 0.02, -18))
        out.append(firm(x, 16))
    return out


@sfx("worm_dive", mix=-16, lufs=-14.5, range_m=130, voices=2, pitch_var=0.05, start=-28, end=-44, low=30)
def worm_dive():
    """Down again. The hole closes behind it: sand runs in, then a few stones, and the ground is flat at 1.6 s."""
    out = []
    for i in range(2):
        slide = seg("y_wriggle", (12.9, 2.2)[i], (15.0, 4.3)[i], 0.72, out=900, inn=8)[: int(1.3 * SR)]
        gulp = [(seg("y_mutation", a, b, q, out=140, inn=20), t, l) for a, b, q, t, l in (((3.42, 3.75, 0.60, 0.0, -17), (18.10, 18.40, 0.50, 0.46, -20)) if not i else ((21.62, 22.05, 0.55, 0.0, -17), (28.38, 28.70, 0.48, 0.52, -20)))]
        low = pitch_env(load("y_rumblef", 40.0 + 9 * i, 46.0 + 9 * i), [1.6, 1.0, 0.7], [0, 0.6, 1.6])
        low = fade(low, 20, 900)
        pour = fade(seg("y_pebbles", (0.25, 24.0)[i], (2.4, 26.2)[i], 0.85, inn=120), 0, 1500)[: int(2.1 * SR)]
        rocks = fade(seg("y_crushed", (34.6, 44.0)[i], (36.4, 45.8)[i], 0.70, inn=60), 0, 1500)
        close = stack((hit("soil13", 0.03, 0.8, 0.75, start=-14, out=400), 0, -16), (lp(hit("y_treestones", 0.05, 0.9, 0.7, start=-18, out=400), 900), 0, -19))
        x = stack((slide, 0, -19), *gulp, (low, 0, -18), (lp(hp(pour, 250), 6000), 0.10, -18), (rocks, 0.2, -20), (close, 0.62, -20), (rain(40 + i, 9, 0.8, 0.35, 1.75, top=5000), 0, -24))
        out.append(reverb(x, "outdoor", -22)[: int(2.1 * SR)])
    return out


# --- they have got hold of you --------------------------------------------------------------------------------------

@sfx("grab_car", mix=-15, lufs=-14.5, range_m=60, voices=4, pitch_var=0.06, limit_db=8, end=-42)
def grab_car():
    """Two hands come down on thin sheet metal, one after the other, and stay. They slide until the fingers find an edge."""
    out = []
    for (p1, m1), (p2, m2), gap, q, palm, cut, (drag, da, db, dq), after, dl, (nail, na, nb, nq), nl in (
            ((10.97, ("y_crushrattle", 0.05, 0.25)), (5.49, ("y_crushrattle", 1.03, 1.15)), 0.114, 0.86, -23, 130, ("car_scrapes", 3.20, 3.72, 1.18), 0.044, -13.0, ("weap_scrapes", 0.05, 0.60, 0.95), -18.3),
            ((13.56, ("car_scrapes", 0.94, 1.10)), (13.56, ("y_crushrattle", 0.05, 0.25)), 0.128, 1.07, -20, 180, ("car_scrapes", 1.70, 2.20, 1.06), 0.039, -14.5, ("y_nailsmetal", 0.05, 0.55, 0.95), -22.5),
            ((8.19, ("y_crushrattle", 0.05, 0.25)), (2.79, ("car_metal1", 7.455, 7.75)), 0.087, 0.90, -23, 170, ("car_scrapes", 3.20, 3.72, 1.00), 0.033, -14.5, ("y_nailsmetal", 1.10, 1.60, 1.03), -19),
            ((5.49, ("car_scrapes", 0.94, 1.10)), (10.97, ("car_scrapes", 0.245, 0.50)), 0.089, 1.03, -23, 150, ("car_scrapes", 2.15, 2.68, 1.01), 0.060, -13.7, ("y_nailsmetal", 0.65, 1.15, 0.94), -17.5)):
        def hand(p, m, k):
            return hp(stack((hit("leather_smack", p, p + 0.19, 0.95 * k, start=-12, end=-30, out=60), 0, palm), (hit(*m, q * k, start=-16, out=150), 0.002, -14)), cut)
        x = stack((hand(p1, m1, 1.0), 0, -14), (hand(p2, m2, 0.94), gap, -15), (hp(seg(drag, da, db, dq, out=230, inn=35), 300), gap + after, dl), (hp(seg(nail, na, nb, nq, out=200, inn=60), 1200), gap + after + 0.03, nl))
        out.append(reverb(firm(x, 13.5), "outdoor", -24)[: int(0.70 * SR)])
    return out


@sfx("tear_metal", mix=-16, lufs=-15, range_m=60, voices=3, pitch_var=0.08, limit_db=8, end=-42)
def tear_metal():
    """A handful of car. It screeches, it crumples, and something small is not on the car any more. Short, because each of them does it
    twice a second."""
    out = []
    for rip, (rub, rq, rl), (crush, cq, ct, cl), (bit_, bq, bt, bl) in (
            (("y_sheet20", 1.160, 1.60, 0.99), (("car_scrapes", 1.70, 2.20), 0.96, -14.8), (("y_cans3", 0.345, 0.70), 0.99, 0.006, -19.7), (("y_dropscrap", 0.235, 0.60), 1.00, 0.288, -19.0)),
            (("car_scrapes", 1.675, 2.10, 0.73), (("metal_scrape_med", 8.25, 8.80), 0.99, -16.6), (("y_crush06", 0.022, 0.24), 0.77, 0.133, -18.0), (("y_scrappile", 1.37, 1.75), 0.98, 0.222, -22.5)),
            (("car_scrapes", 1.675, 2.10, 0.83), (("y_metalrub", 0.47, 0.90), 0.87, -18.2), (("y_cans3", 0.57, 0.95), 0.87, 0.192, -19.0), (("y_scrappile", 1.37, 1.75), 1.02, 0.311, -20.0)),
            (("car_scrapes", 1.675, 2.10, 0.88), (("weap_scrapes", 0.05, 0.60), 0.96, -16.6), (("y_cans3", 0.345, 0.70), 0.77, 0.086, -17.8), (("y_cans3", 0.77, 1.10), 0.87, 0.293, -20.4)),
            (("car_scrapes", 3.250, 3.72, 0.74), (("car_scrapes", 2.20, 2.70), 0.90, -18.5), (("y_cans3", 0.345, 0.70), 0.71, 0.011, -18.5), (("y_cans3", 0.77, 1.10), 1.09, 0.228, -20.9))):
        bite = hit("y_crush06", 0.022, 0.13, 0.9, start=-10, out=60)
        x = stack((bite, 0, -20), (hit(*rip, start=-14, out=110), 0, -14), (hp(seg(*rub, rq, out=130, inn=4), 400), 0, rl), (hit(*crush, cq, start=-14, out=80), ct, cl), (hit(*bit_, bq, start=-14, out=170), bt, bl))
        x = x * np.interp(np.arange(len(x)) / SR, [0, 0.25, 0.7], [1.0, 1.0, 0.6])
        out.append(reverb(firm(x, 14), "outdoor", -25)[: int(0.62 * SR)])
    return out


# --- drums ----------------------------------------------------------------------------------------------------------

BEAT = 60 / 140.0


@once
def big_drum():
    """The one that counts: a kettle drum slowed down, a big drum, and an oil barrel under it."""
    x = stack((fade(rate(load("timpani", 0.008, 1.5), 0.60), 0.3, 1500), 0, -14), (fade(rate(load("y_bigdrum", 0.026, 1.0), 1.0), 0.3, 650), 0, -16), (lp(hit("y_barrel", 11.19, 12.0, 0.40, start=-14, out=300), 2200), 0.0, -17), (thump(100, 41, 0.45, 0.10), 0, -17.5))
    x = x * np.exp(-np.maximum(np.arange(len(x)) / SR - 0.10, 0) / 0.42)
    return at(hp(fade(sat(x, 4), 0.3, 300), 34), -14)


@once
def small_drums():
    """Eight more, all of them low, damped with the other hand."""
    out = []
    for i, (t, q) in enumerate(((2.150, 0.52), (4.580, 0.49), (6.868, 0.55), (9.118, 0.51), (13.255, 0.48), (15.472, 0.56), (17.638, 0.50), (19.812, 0.53))):
        skin = lp(rate(load("timpani", 0.008, 0.6), 0.84 - 0.018 * (i % 4)), 1300)
        tin = lp(hit("y_barrel", t, t + 0.35, q, start=-12, out=200), 1600)
        x = stack((skin, 0, -14), (tin, 0, -16), (thump(108, 62, 0.16, 0.035), 0, -19))
        x = x * np.exp(-np.maximum(np.arange(len(x)) / SR - 0.03, 0) / 0.085)
        out.append(at(hp(fade(x, 0.3, 60)[: int(0.34 * SR)], 52), -18))
    return out


@sfx("rush_drums_loop", mix=-18.5, lufs=-19.5, loop=True, range_m=200, bus="ui", voices=1, pitch_var=0.0, low=30, limit_db=8)
def rush_drums_loop():
    """Twenty beats at 140, 8.571 s. The small drums run; the big one comes 8, 8, 6, 6, 4, 4, 2, 2 half beats after the last time, so
    it closes in on you, and then it takes a breath and starts again. Under it something rises half an octave in every round and never
    arrives. Beat one is at 0."""
    sec = 20 * BEAT
    n = int(round(sec * SR))
    big, small = big_drum(), small_drums()
    r = dsp.rng(140)
    L, p = [], 0
    for k, gap in enumerate((8, 8, 6, 6, 4, 4, 2, 2)):
        L.append((big if k % 2 == 0 else rate(big, 0.95), p * BEAT / 2, (0.5, -2.5, -2, -2, -1.5, -1, -1, -0.5)[k]))
        p += gap
    for k in range(3, 40):                                                       # half beats; two of silence after the first blow
        d = -9 + 5 * (k / 40) ** 1.3 + (1.0 if k % 2 == 0 else -1.0)
        for m in range(2):                                                       # two people, and one of them is always a little late
            L.append((small[(k * 5 + k // 8 + 3 * m) % 8], k * BEAT / 2 + m * r.uniform(0.007, 0.018), d - 5 * m + r.uniform(-1, 1)))
        if k >= 34:                                                              # the last three beats have twice as many
            L.append((small[(k * 3 + 1) % 8], (k + 0.5) * BEAT / 2 + r.uniform(0, 0.006), d - 2.5 + r.uniform(-1, 1)))
    drums = ring_in(sec, L)

    def rises(src, hz, low, octaves, mid, wide):
        e = endless(src, hz, low, octaves, 2 * sec, mid, wide)
        return (e + np.roll(e, n))[:n]                                           # two sets half an octave apart: after one round they have changed places
    drone = stack((rises(ring("y_rising", 20.0, 8.0, 1.0, win=2.5), 142, 34, 5, 130, 0.65), 0, -20), (rises(ring("y_agony", 1.2, 3.0, 0.5, win=1.5), 420, 60, 5, 260, 0.6), 0, -25))
    drone = drone * np.interp(np.arange(n) / SR, [0, 0.45, sec - 0.02, sec], [1.0, 0.55, 1.12, 1.0])
    drone = lp(np.tile(drone, 3), 700)[n:2 * n]
    x = np.tile(stack((drums, 0, -15), (drone, 0, -24)), 3)
    return [reverb(sat(x, 3), "canyon", -18, tail=False)[n:2 * n]]


@sfx("rush_over", mix=-14, lufs=-14, range_m=200, bus="ui", voices=1, pitch_var=0.0, limit_db=7, start=-34, end=-46, low=28)
def rush_over():
    """Whatever held you lets go: one last blow of the big drum, a long way down, the thing that kept rising is gone, and somebody who
    had been holding his breath stops doing that."""
    sec = 1.6
    n = int(sec * SR)
    boom = stack((fade(rate(load("y_bigdrum", 0.026, 2.0), 0.9), 0.3, 1300)[:n], 0, -14), (lp(big_drum(), 900), 0, -15))
    sky = pitch_env(load("y_rising", 60.0, 64.0), [1.0, 1.0, 0.94], [0, 0.40, sec])[:n]
    sky = lp(sky, 700) * np.interp(np.arange(len(sky)) / SR, [0, 0.04, 0.6, sec], [0.0, 1.0, 0.45, 0.0])
    air = fade(seg("t_breath_scared", 0.0, 1.6, 0.9, inn=60)[: int(1.3 * SR)], 100, 700)
    x = stack((boom, 0, -14), (sky, 0, -21), (hp(air, 300), 0.22, -20.5))
    return [fade(reverb(sat(x, 4), "canyon", -16)[: int(1.62 * SR)], 0, 600)]


# --- not much left --------------------------------------------------------------------------------------------------

@sfx("heart_car_loop", mix=-16.5, lufs=-19, loop=True, range_m=60, voices=1, pitch_var=0.0, low=30, limit_db=8)
def heart_car_loop():
    """Eight beats in 4.000 s, two a second. A real heart, heard through a chest, at the pace of somebody who is being chased. With
    every beat the wires that should not touch touch; the sixth time they stick for a moment."""
    sec = 4.0
    n = int(sec * SR)
    r = dsp.rng(3)
    L = []
    for k, t in enumerate((26.442, 27.352, 28.208, 29.092, 30.082, 31.097, 32.148, 33.200)):                     # where each beat begins
        L.append((seg("t_heart", t - 0.06, t + 0.87, 1.75, out=45, inn=15), 0.5 * k, 0))
        L.append((at(thump(92, 48, 0.2, 0.045), -20), 0.5 * k + 0.032, -3))
    heart = hp(sat(at(np.tile(ring_in(sec, [(at(x, -20), t, d) for x, t, d in L]), 3), -14), 8), 36)[n:2 * n]
    fizz = []
    for k in range(8):
        stuck = 0.42 if k == 5 else 0.12
        fizz.append((hp(seg("hv_arcs", 1.0 + 0.9 * k, 1.0 + 0.9 * k + stuck, 1.0, out=60, inn=2), 700), 0.5 * k + 0.034, (-1 if k == 5 else -5) + r.uniform(-1.5, 1.5)))
        fizz.append((hp(seg("hv_water", 0.4 + 0.5 * k, 0.4 + 0.5 * k + stuck, 1.0, out=60, inn=2), 900), 0.5 * k + 0.040, (-3 if k == 5 else -7) + r.uniform(-1.5, 1.5)))
    fizz = lp(np.tile(ring_in(sec, [(at(x, -20), t, d) for x, t, d in fizz]), 3), 9000)[n:2 * n]
    hum = hp(ring("l_transformer", 1.0, sec, 1.0, xf=0.5, win=1.0), 260)
    u = (np.arange(n) / SR - 0.034) % 0.5
    x = np.tile(stack((heart, 0, -14), (fizz, 0, -25), (lp(hum, 2500) * (0.12 + 0.88 * np.exp(-u / 0.09)), 0, -31)), 3)
    return [reverb(x, "tiny", -22, tail=False)[n:2 * n]]


# --- money ----------------------------------------------------------------------------------------------------------

@sfx("bet_placed", mix=-16, lufs=-15, range_m=16, bus="ui", voices=2, pitch_var=0.04, limit_db=8, end=-44)
def bet_placed():
    """A palm full of coins comes down on a wooden table. One of them has not finished."""
    out = []
    for palm, wood, wr, c1, spin, sa, sr in ((2.79, "h_bridge_small", 1.35, (9.0, 9.55), "coin_spin", 7.455, 0.96), (13.56, "h_bridge_avg", 1.45, (22.20, 22.80), "coin_spin", 0.400, 1.06)):
        slap = stack((hp(hit("leather_smack", palm, palm + 0.18, 1.15, start=-12, end=-30, out=50), 90), 0, -15), (hp(seg(wood, 0.0, 0.42, wr, out=150), 110), 0, -16), (lp(hit("h_knock_heavy", 0.578, 0.80, 1.2, start=-14, out=80), 1800), 0, -18))
        many = hit("coins_gather", c1[0], c1[1], 0.95, start=-14, out=220)
        hand = seg("coins2_vz", 0.325, 0.57, 0.92, out=110)
        last = fade(seg(spin, sa, sa + 0.62, sr, out=260), 4, 0)
        x = stack((slap, 0, -14.5), (hand, 0.0, -16), (many, 0.012, -17.5), (last, 0.13, -23))
        out.append(reverb(firm(x, 15), "room", -23)[: int(0.85 * SR)])
    return out


@sfx("bet_lost", mix=-17, lufs=-16, range_m=16, bus="ui", voices=1, pitch_var=0.03, limit_db=7, start=-28, end=-44)
def bet_lost():
    """Somebody else's sleeve goes over the table and takes all of it along: over the edge, into a pocket, gone."""
    sweep = join(seg("coins_gather", 9.0, 9.42, 0.95, out=6, inn=10), seg("coins_gather", 22.18, 22.66, 0.95, out=60, inn=4), 60)
    n = len(sweep)
    sweep = sweep * np.interp(np.arange(n) / n, [0, 0.2, 0.75, 1], [0.8, 1, 0.8, 0.45])
    arm = seg("cloth_mv8", 0.0, 0.9, 1.0, out=250, inn=40)
    pocket = lp(seg("coins_pouch", 2.67, 3.22, 0.85, out=280, inn=6), 5200)
    x = stack((sweep, 0, -15), (hp(arm, 200), 0, -23), (pocket, n / SR - 0.03, -20.5))
    return [reverb(x, "room", -22)[: int((n / SR + 0.66) * SR)]]


@sfx("coyote_pant_loop", mix=-25, lufs=-21, loop=True, range_m=35, voices=3, pitch_var=0.08, low=200)
def coyote_pant_loop():
    """Quick breath through a long nose, five times in and out. For when one of them stands there and thinks about it. Cut from one pause
    to another, so there is nothing to hear at the join."""
    x = rate(hp(load("y_pantnose", 2.76, 9.20), 420, 4), 1.5)
    return [fade(lp(shelf(x, 2500, 3, high=False), 8500), 15, 15)]
