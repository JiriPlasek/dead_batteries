"""Zombies and gore, soldiers, aliens, insects, toys, and the three bosses."""
import numpy as np
from scipy.signal import lfilter

import dsp
import synth
from sfxlib import *  # noqa: F401,F403
from sfxlib import at, cached, hit, noloop, seg, sfx, stack, tilt


def hollow(x, f=88.0, fb=0.72, wet_db=-4.0, tail=0.8):
    """As if inside a big empty shell: a feedback comb with damping (Big Earl is fibreglass with nothing in him)."""
    x = np.concatenate([x, np.zeros(int(tail * SR), np.float32)]).astype(np.float64)
    y = np.zeros_like(x)
    for ff, a in ((f, 1.0), (f * 1.47, 0.7), (f * 2.13, 0.45)):
        d = int(SR / ff)
        den = np.zeros(d + 2)
        den[0], den[d], den[d + 1] = 1.0, -fb * 0.55, -fb * 0.45
        y += a * lfilter([1.0], den, x)
    y *= np.sqrt(np.mean(x ** 2) + 1e-12) / np.sqrt(np.mean(y ** 2) + 1e-12)
    return (x + y * g(wet_db)).astype(np.float32)


def ring(sec, items):
    """Place short sounds on a circle, so the end runs over into the start: [(signal, start s, dB), ...]."""
    n = int(round(sec * SR))
    out = np.zeros(n, np.float32)
    for x, t, db in items:
        i = (int(t * SR) + np.arange(len(x))) % n
        np.add.at(out, i, x * g(db))
    return out


# --- zombies -------------------------------------------------------------------------------------------------------

@sfx("zombie_idle", mix=-26, range_m=38, voices=5, pitch_var=0.1, low=70)
def zombie_idle():
    src = (("ca_z02", 1.0, 2.5, 1.0), ("z6_09", 0.0, 1.9, 1.0), ("z3_10", 0.0, 1.7, 1.0), ("z2_12", 0.85, 1.72, 0.92), ("mutant1", 0.0, 1.7, 1.0),
           ("corroded", 0.1, 1.7, 1.0), ("matias_z3", 2.25, 3.9, 0.82), ("ssfx_z4", 0.1, 1.6, 0.95), ("z2_12", 1.75, 2.7, 1.0))
    return [hp(seg(k, a, b, r, out=260, inn=15), 90) for k, a, b, r in src]


@sfx("zombie_attack", mix=-21, range_m=50, voices=5, pitch_var=0.09, low=60)
def zombie_attack():
    src = (("ca_z32", 0.08, 1.2, 1.12), ("dd2_att13", 0.18, 0.95, 1.0), ("snarl2", 0.08, 1.0, 0.95), ("ca_z32", 3.05, 4.2, 1.15), ("ca_mv11", 8.6, 9.25, 1.0), ("gtzc9", 0.0, 1.1, 1.1))
    return [lp(seg(k, a, b, r, out=140), 7000) for k, a, b, r in src]


@sfx("zombie_death", mix=-20, range_m=55, voices=6, pitch_var=0.1, low=60)
def zombie_death():
    src = (("sb_pd121", 0.0, 1.2, 1.1), ("dd_death10", 0.04, 0.95, 1.0), ("dd2_death2", 0.08, 1.3, 1.15), ("orc_pain5", 0.08, 1.15, 1.1),
           ("ca_rage13", 1.48, 2.4, 1.0), ("esm_death5", 1.1, 2.0, 1.0), ("troll_hurt1", 0.0, 0.6, 1.1), ("dd2_call9", 0.04, 0.9, 1.0))
    return [seg(k, a, b, r, out=220) for k, a, b, r in src]


@sfx("sprinter_scream", mix=-16.5, range_m=90, voices=3, pitch_var=0.07, low=90)
def sprinter_scream():
    src = (("si_scream7", 0.74, 2.6, 1.12), ("mangled12", 0.0, 1.5, 1.05), ("si_scream7", 3.45, 5.3, 1.22), ("screech_mon2", 0.0, 0.95, 0.9))
    out = []
    for k, a, b, r in src:
        x = seg(k, a, b, r, out=260)
        out.append(reverb(x, "outdoor", -17)[: len(x) + int(0.35 * SR)])
    return out


@sfx("bloater_gurgle", mix=-21, range_m=50, voices=3, pitch_var=0.08)
def bloater_gurgle():
    out = []
    for a, b, r in ((0.05, 1.75, 0.85), (1.75, 3.6, 0.9), (0.9, 2.5, 0.75)):
        x = seg("vb_gurgle2", a, b, r, out=250, inn=20)
        belly = lp(seg("dd_mouth2", 0.0, 1.6, 0.6, out=300), 700)
        out.append(stack((x, 0, -18), (belly, 0.1, -23)))
    return out


@sfx("bloater_burst", mix=-13, lufs=-14, range_m=90, voices=4, limit_db=8, pitch_var=0.07)
def bloater_burst():
    out = []
    for k, a, b, r, p in (("ss_juicy7", 0.0, 0.8, 0.8, "slime_16"), ("sm_headex", 0.0, 0.95, 0.85, "slime_10"), ("gor_fg49", 0.02, 0.6, 0.7, "slime_22")):
        rain = seg("guts4", 0.2, 1.5, 0.95, out=700, inn=30)
        gas = lp(seg("air_hiss3", 0.1, 0.7, 0.8, out=350), 5000)
        out.append(stack((hit(k, a, b, r, start=-14, out=250), 0, -14), (thump(105, 36, 0.4, 0.1), 0, -14), (hit("mud_splat3", 0.03, 0.7, 0.85, start=-14, out=200), 0.01, -17),
                         (gas, 0, -24), (rain, 0.09, -23)))
    return out


# --- gore ----------------------------------------------------------------------------------------------------------

@sfx("gib_splat", mix=-18.5, range_m=50, voices=8, pitch_var=0.13)
def gib_splat():
    src = (("sb_splat153", 0.04, 0.32, 0.95), ("gor_w11", 0.08, 0.4, 0.9), ("gor_fg104", 0.08, 0.5, 0.95), ("borax05", 0.13, 0.5, 0.95), ("ss_wound5", 0.0, 0.3, 0.9),
           ("gor_cf8", 0.03, 0.35, 0.9), ("lb_oranges6", 0.0, 0.35, 0.8), ("sb_splat153", 0.54, 0.85, 0.85))
    return [firm(stack((hit(k, a, b, r, start=-16, end=-42, out=90), 0, -17), (thump(120, 60, 0.14, 0.03), 0, -21)), 16.5) for k, a, b, r in src]


@sfx("bone_crunch", mix=-20.5, range_m=45, voices=6, pitch_var=0.12)
def bone_crunch():
    src = (("gor_b2", 0.24, 0.5, 0.95), ("celery07", 0.2, 0.52, 0.9), ("leeks13", 0.21, 0.42, 0.85), ("bonecrack18", 0.0, 0.45, 0.95), ("bonecrack34", 0.22, 0.62, 0.95),
           ("pepper6", 0.6, 0.95, 0.85), ("polysnap", 0.7, 0.95, 0.8), ("woodbones13", 0.15, 0.55, 0.95))
    out = []
    for i, (k, a, b, r) in enumerate(src):
        wet = hit(("gor_w4", "borax16", "jelly09", "gor_w14")[i % 4], None, 0.4, 0.95, end=-36)
        out.append(firm(stack((hit(k, a, b, r, start=-18, end=-42, out=70), 0, -17), (thump(150, 70, 0.12, 0.028), 0, -21), (wet[: int(0.22 * SR)], 0.01, -24)), 16.5))
    return out


@sfx("roadkill_thump", mix=-16.5, range_m=65, voices=8, pitch_var=0.12)
def roadkill_thump():
    """The sound of the whole game: a small body meeting a bumper."""
    src = (("body_slam8", 0.08, 0.4, 1.15, "gor_w4", "chassis"), ("punch_body3", 0.0, 0.25, 0.9, "borax16", ""), ("deep_punch2", 0.0, 0.25, 0.9, "jelly09", ""), ("fall_dirt", 0.04, 0.4, 1.2, "gor_w14", ""),
           ("lb_punch48", 0.18, 0.5, 1.0, "gor_w11", ""), ("hk21_3", 0.07, 0.35, 0.95, "sb_stab136", ""), ("low_thud10", 0.0, 0.25, 1.2, "gor_w4", ""), ("head_hit2", 0.12, 0.4, 0.9, "borax16", ""))
    out = []
    for i, (k, a, b, r, w, _) in enumerate(src):
        wet = hit(w, None, 0.45, 1.05, end=-36)[: int(0.2 * SR)]
        shell = hit("kenney_rpg:metalPot%d" % (1 + i % 3), None, None, 1.5 + 0.12 * i, end=-28)[: int(0.09 * SR)]
        out.append(stack((hit(k, a, b, r, start=-14, end=-38, out=70), 0, -16), (thump(135 - 3 * i, 48, 0.22, 0.055), 0, -16), (wet, 0.006, -23), (lp(shell, 3500), 0, -26)))
    return out


# --- guns and engines of the other side ----------------------------------------------------------------------------

@sfx("rifle_shot", mix=-15.5, range_m=130, voices=5, pitch_var=0.07, limit_db=9)
def rifle_shot():
    out = []
    for i, t in enumerate((8.06, 16.05, 24.06, 36.06)):
        near = hit("rem700", t, t + 0.25, 1.1, start=-12, end=-40)
        far = hit("rem700far", t - 0.03, t + 1.0, 1.08, start=-14, end=-60, out=450)
        out.append(stack((near, 0, -19), (far[: int(0.85 * SR)], 0, -15), (thump(150, 60, 0.18, 0.04), 0, -18)))
    return out


@sfx("dynamite_fuse", mix=-23, range_m=45, voices=4, pitch_var=0.05)
def dynamite_fuse():
    fizz = np.tile(noloop(even(hp(load("fw_launch", 0.62, 3.4), 500), 0.25), 1.6, 0.9), 3)[: int(3.2 * SR)]
    crackle = texture(even(hp(load("fw_crackle", 2.6, 3.9), 1200), 0.3), 3.2, 0.6, 62)
    return [fade(stack((fizz, 0, -20), (crackle, 0, -30)), 0, 60)]


@sfx("enemy_car_loop", mix=-22, loop=True, range_m=75, voices=5, pitch_var=0.04)
def enemy_car_loop():
    x = noloop(even(load("rzr_steady", 76, 82), 0.6), 5.0, 0.6)
    return [tilt(x, -1)]


@sfx("drone_loop", mix=-23.5, loop=True, range_m=60, voices=5, pitch_var=0.05)
def drone_loop():
    a = noloop(even(load("s900_steady", 38, 44), 0.5), 5.0, 0.6)
    b = noloop(even(load("toyquad", 8, 14), 0.5), 5.0, 0.6)
    return [stack((a, 0, -20), (b, 0, -25))]


@sfx("sheriff_shot", mix=-13.5, lufs=-13.5, range_m=150, voices=4, pitch_var=0.05, limit_db=9)
def sheriff_shot():
    out = []
    for t in (1.0, 5.0, 9.62):
        x = hit("sw44", t, t + 0.75, 0.88, start=-12, end=-60, out=300)
        dry = stack((x, 0, -14), (thump(120, 42, 0.35, 0.09), 0, -14), (seg("ex_mortar2", 0.0, 0.7, 1.3, out=400), 0, -20))
        out.append(reverb(dry, "canyon", -13)[: int(1.7 * SR)])
    return out


# --- aliens --------------------------------------------------------------------------------------------------------

@sfx("alien_chatter", mix=-23, range_m=45, voices=5, pitch_var=0.12, low=90)
def alien_chatter():
    src = (("alien_comm3", 0.0, 1.0, 1.0), ("funmon10", 0.0, 1.02, 1.0), ("alien_comm3", 1.6, 3.0, 1.15), ("bbc88", 0.0, 0.92, 1.0), ("funmon10", 1.12, 2.05, 1.05), ("bbg281", 0.0, 0.8, 1.05), ("alien_comm3", 4.15, 5.7, 1.05))
    return [hp(seg(k, a, b, r, out=120, inn=6), 160) for k, a, b, r in src]


@sfx("alien_death", mix=-19.5, range_m=55, voices=5, pitch_var=0.1, low=80)
def alien_death():
    out = []
    for i, (k, a, b, r) in enumerate((("alien_death1", 0.04, 1.3, 1.15), ("alien_dmg1", 0.0, 0.9, 1.0), ("twinhead3", 0.0, 1.4, 1.2), ("blackboss4", 0.04, 1.4, 1.3), ("tinymon_pain", 1.75, 2.9, 1.1))):
        goo = hit("rd_water:slime_%02d" % (4 + 2 * i), None, None, 0.9, end=-34)[: int(0.4 * SR)]
        out.append(stack((seg(k, a, b, r, out=220), 0, -17), (goo, 0.05, -25)))
    return out


@sfx("alien_shot", mix=-18.5, range_m=90, voices=6, pitch_var=0.08)
def alien_shot():
    src = (("laser2", 0.26, 0.85, 1.15), ("laser4", 0.07, 0.65, 1.1), ("gm_zap8", 0.0, 0.55, 1.1), ("blaster6", 0.0, 0.5, 1.0))
    return [stack((lp(hit(k, a, b, r, start=-14, end=-44, out=160), 9000), 0, -17), (thump(210, 70, 0.16, 0.04), 0, -20)) for k, a, b, r in src]


@sfx("saucer_loop", mix=-21, loop=True, range_m=90, voices=4, pitch_var=0.04)
def saucer_loop():
    sec = 4.0
    t = np.arange(int(sec * SR)) / SR
    a = synth.theremin_loop(sec, 392, 71)
    b = synth.theremin_loop(sec, 523, 72)
    rotor = noloop(even(load("dssp_rotor41", 3, 9), 0.5), sec, 0.6)
    wob = 1 + 0.35 * np.sin(2 * np.pi * 3.0 * t)
    return [stack((a * wob, 0, -23), (b * wob[::-1], 0, -26), (rotor * wob, 0, -20))]


@sfx("tractor_beam_loop", mix=-19, loop=True, range_m=80, voices=2, pitch_var=0.0)
def tractor_beam_loop():
    sec = 4.0
    t = np.arange(int(sec * SR)) / SR
    holo = noloop(even(load("holo_loop", 0.5, 6.5), 0.5), sec, 0.6)
    low = synth.theremin_loop(sec, 131, 73, 0.7)
    mid = synth.theremin_loop(sec, 196, 74, 0.5)
    # rising tones that never arrive
    sh = np.zeros(len(t))
    for k in range(6):
        p = (t / sec + k / 6.0) % 1.0
        f = 110 * 2 ** (p * 4)
        ph = 2 * np.pi * 110 * sec / (4 * np.log(2)) * (2 ** (p * 4) - 1)
        sh += np.sin(ph) * np.sin(np.pi * p) ** 2
    trem = 1 + 0.4 * np.sin(2 * np.pi * 9 * t)
    return [stack((holo, 0, -21), (low * trem, 0, -21), (mid * trem, 0, -24), (sh.astype(np.float32), 0, -22))]


# --- insects and toys ----------------------------------------------------------------------------------------------

@cached
def _claw_ticks():
    out = []
    for t in (0.15, 0.305, 0.46, 1.02, 1.20, 1.355, 2.77, 3.68, 5.37, 9.72, 11.47, 14.95):
        x = trim(load("tallons", t - 0.02, t + 0.08), -16, -30, 0.5, 6)
        out.append(at(fade(x[: int(0.05 * SR)], 0.3, 14), -20))
    return out


@sfx("insect_skitter_loop", mix=-27, loop=True, range_m=32, voices=5, pitch_var=0.1)
def insect_skitter_loop():
    sec = 3.0
    r = dsp.rng(81)
    ticks = _claw_ticks()
    items, t = [], 0.0
    # six legs, in uneven bursts
    while t < sec - 0.02:
        x = ticks[int(r.integers(len(ticks)))]
        items.append((rate(x, r.uniform(1.0, 1.7)), t, r.uniform(-9, 0)))
        t += r.uniform(0.026, 0.05) if (t * 2.0) % 1.0 < 0.8 else r.uniform(0.06, 0.12)
    legs = lp(ring(sec, items), 11000)
    husk = texture(even(hp(load("poly_insect", 0.3, 6.6), 500), 0.4), sec, 0.4, 82)
    return [stack((legs, 0, -20), (lp(husk, 9000), 0, -25))]


@sfx("insect_squash", mix=-19.5, range_m=45, voices=6, pitch_var=0.12)
def insect_squash():
    src = (("carapace3", 0.01, 0.3, 1.1, "borax16"), ("crab_attack9", 0.0, 0.25, 1.1, "gor_w4"), ("froz_onion", 0.5, 0.8, 1.0, "jelly09"), ("orange3", 0.14, 0.5, 1.15, "gor_w14"),
           ("celery13", 0.65, 0.95, 1.0, "gor_w11"), ("sb_crunch24", 1.93, 2.15, 1.0, "borax16"))
    return [stack((hit(k, a, b, r, start=-14, end=-38, out=70), 0, -17), (hit(w, None, 0.4, 0.95, end=-36)[: int(0.25 * SR)], 0.008, -20), (thump(150, 65, 0.13, 0.03), 0, -20)) for k, a, b, r, w in src]


@sfx("insect_screech", mix=-17.5, range_m=60, voices=4, pitch_var=0.1, low=120)
def insect_screech():
    src = (("insect_vo2", 0.0, 0.62, 0.95), ("insectoid1", 0.53, 1.5, 1.3), ("swampfish8", 0.1, 0.85, 1.25), ("screech12", 1.0, 2.0, 1.45))
    return [lp(seg(k, a, b, r, out=150, inn=4), 10000) for k, a, b, r in src]


def _toy(x, r):
    """A voice chip in a plastic soldier: small speaker, too loud, slightly too fast."""
    x = rate(x, r)
    x = bp(x, 520, 4600, 3)
    x = bell(bell(x, 1750, 7, 1.6), 3300, 4, 2.5)
    x = sat(at(x, -12), 9)
    # eight thousand samples a second, held
    k = 4
    held = np.repeat(lp(x, 4800, 4)[::k], k)[: len(x)]
    x = lp(0.45 * x[: len(held)] + 0.55 * held, 7500, 3)
    return reverb(x, "tiny", -10)[: len(x) + int(0.05 * SR)]


@sfx("toy_soldier_shout", mix=-22, range_m=50, voices=3, pitch_var=0.07, low=300)
def toy_soldier_shout():
    src = (("brit_tango", 0.0, 1.05, 1.32), ("brit_cover", 0.0, 1.42, 1.36), ("brit_giveup", 0.0, 0.62, 1.32), ("battle9", 0.0, 0.85, 1.42), ("brit_grunts", 0.0, 0.36, 1.35), ("grunt_shout317", 0.4, 0.86, 1.45))
    return [_toy(seg(k, a, b, 1.0, out=30), r) for k, a, b, r in src]


@sfx("chatter_teeth_loop", mix=-22, loop=True, range_m=45, voices=5, pitch_var=0.08)
def chatter_teeth_loop():
    sec = 3.0
    r = dsp.rng(83)
    clacks = [hit("king_takes", 0.88, 1.05, 1.35, start=-14, end=-32), hit("king_takes", 1.97, 2.15, 1.45, start=-14, end=-32), hit("chips8", 0.17, 0.3, 1.1, start=-14, end=-30), hit("dice_roll", 0.12, 0.25, 1.1, start=-14, end=-30)]
    clacks = [at(fade(c[: int(0.045 * SR)], 0.3, 12), -20) for c in clacks]
    items = []
    n = 33
    for i in range(n):
        t = i * sec / n
        c = clacks[int(r.integers(2)) if i % 2 == 0 else 2 + int(r.integers(2))]
        items.append((rate(c, r.uniform(0.94, 1.06)), t + r.uniform(0, 0.004), 0 if i % 2 == 0 else -5))
    works = texture(even(load("windup_toy", 0.15, 2.15), 0.2), sec, 0.5, 84)
    return [stack((ring(sec, items), 0, -19), (hp(works, 700), 0, -25))]


@sfx("fly_buzz_loop", mix=-24, loop=True, range_m=40, voices=4, pitch_var=0.1)
def fly_buzz_loop():
    sec = 4.0
    a = texture(even(load("fly2", 0.36, 0.98), 0.12), sec, 0.42, 85, lap=2)
    b = texture(even(load("fly31", 8.45, 9.2), 0.15), sec, 0.5, 86, lap=2)
    t = np.arange(int(sec * SR)) / SR
    near = 0.65 + 0.35 * np.sin(2 * np.pi * t / sec) * np.sin(2 * np.pi * 3 * t / sec + 1)
    return [stack((a * near, 0, -20), (b, 0, -22))]


@sfx("rat_squeal", mix=-18.5, range_m=55, voices=3, pitch_var=0.1, low=200)
def rat_squeal():
    out = []
    for i, (a, b, r) in enumerate(((0.0, 0.55, 1.7), (0.85, 1.45, 1.85), (1.5, 2.15, 1.75), (0.3, 1.2, 2.0))):
        out.append(lp(seg("pig_baby", a, b, r, out=70, inn=6), 9000))
    return out


# --- Big Earl, 17 metres of fibreglass -----------------------------------------------------------------------------

@sfx("giant_step", mix=-10, lufs=-12, range_m=260, voices=3, limit_db=9, pitch_var=0.05, low=24)
def giant_step():
    out = []
    for i, (t, k, r) in enumerate(((0.05, "steel_barrel", 0.75), (1.69, "factory_door", 0.8), (3.35, "steel_barrel", 0.68), (6.33, "factory_door", 0.72), (7.79, "steel_barrel", 0.82))):
        step = hit("heavy_steps3", t, t + 0.95, 0.85, start=-20, end=-60, out=300)
        shell = fade(rate(load(k, 0.0, 1.2), r), 0.5, 700)
        dirt = seg("soil13", 0.05 + 0.2 * i, 1.0 + 0.2 * i, 0.85, out=500)
        x = stack((step, 0, -14), (shell, 0.0, -15), (thump(70 - 2 * i, 24, 0.9, 0.24), 0, -11), (dirt, 0.05, -22))
        out.append(reverb(x, "outdoor", -14)[: int(1.9 * SR)])
    return out


@sfx("giant_laugh", mix=-12, lufs=-13, range_m=300, voices=1, limit_db=8, pitch_var=0.02)
def giant_laugh():
    out = []
    for k, a, b, r in (("laugh_half", 0.36, 1.95, 0.56), ("laugh_police", 0.08, 1.62, 0.55), ("laugh_deep11", 0.0, 1.14, 0.5)):
        x = tilt(seg(k, a, b, r, out=250), 2)
        x = hollow(sat(at(x, -16), 4), 96, 0.74, -3)
        out.append(reverb(x, "canyon", -11)[: int((b - a) / r * SR) + int(1.3 * SR)])
    return out


@sfx("giant_groan", mix=-12.5, lufs=-13, range_m=280, voices=2, limit_db=8, pitch_var=0.04)
def giant_groan():
    out = []
    for v, a, b, r, m0, m1 in (("male_pain132", 0.0, 0.88, 0.42, 0.2, 2.6), ("gm_male_death9", 0.0, 0.5, 0.36, 2.2, 4.2), ("orc_pain5", 1.42, 2.9, 0.62, 3.0, 5.6)):
        voice = hollow(sat(at(seg(v, a, b, r, out=250), -16), 4), 84, 0.76, -3)
        metal = seg("metal_groan13", m0, m1, 1.0, out=600, inn=20)
        x = stack((voice, 0, -13), (metal, 0, -20))
        out.append(reverb(x, "canyon", -12)[: int(3.4 * SR)])
    return out


@sfx("giant_fall", mix=-8, lufs=-10, range_m=400, voices=1, limit_db=9, pitch_var=0.0, low=22)
def giant_fall():
    out = []
    for w, h in (("metal_moans4", "ex_deep02"), ("metal_groan13", "ex_large8")):
        creak = seg(w, 0.3, 2.2, 1.15, out=200, inn=30)
        crack = seg("wood_break_small", 0.8, 2.5, 0.7, out=200, inn=20)
        air = bp(noise(1.1, 91, 1.0), 90, 1200) * np.linspace(0, 1, int(1.1 * SR)) ** 2
        t = 1.75
        x = stack((creak, 0, -20), (crack, 0.1, -21), (fade(air, 0, 30), t - 1.08, -19), (seg(h, 0, 3.0, 0.9, out=1200), t, -11), (thump(58, 19, 1.8, 0.5), t, -10),
                  (fade(rate(load("factory_door", 0, 3), 0.62), 0.5, 1500), t, -13), (seg("rusty_collapse", 0.0, 3.0, 0.75, out=900), t + 0.03, -16), (seg("rust_debris20", 0.05, 3.3, 0.85, out=1200), t + 0.35, -19),
                  (thump(50, 22, 1.2, 0.3), t + 0.62, -15), (seg("steel_barrel", 0, 1.4, 0.6, out=900), t + 0.62, -18), (seg("soil13", 0.1, 2.4, 0.7, out=1200), t + 0.5, -22))
        out.append(reverb(x, "canyon", -14)[: int(6.4 * SR)])
    return out


# --- the Landlord --------------------------------------------------------------------------------------------------

@sfx("ufo_hum_loop", mix=-18, loop=True, range_m=350, voices=1, pitch_var=0.0, low=24)
def ufo_hum_loop():
    sec = 8.0
    t = np.arange(int(sec * SR)) / SR
    a = noloop(even(load("mothership5", 3, 14), 1.0), sec, 1.5)
    b = noloop(even(load("dssp_airy27", 4, 16), 1.0), sec, 1.5)
    # a low chord that beats against itself: whole numbers of turns, so it closes
    tones = sum(v * np.sin(2 * np.pi * round(f * sec) / sec * t + p) for f, v, p in ((41.25, 1, 0), (41.75, 0.8, 1), (61.8, 0.5, 2), (82.5, 0.45, 0.4), (123.75, 0.35, 1.4), (247.5, 0.2, 0.2), (249.0, 0.2, 2.2), (371.25, 0.1, 0.5)))
    wail = synth.theremin_loop(sec, 247, 92, 0.2)
    return [stack((a, 0, -21), (b, 0, -23), (tones.astype(np.float32), 0, -20), (wail, 0, -31))]


@sfx("ufo_beam_charge", mix=-14, lufs=-15, range_m=350, voices=1, pitch_var=0.0)
def ufo_beam_charge():
    sec = 2.4
    n = int(sec * SR)
    t = np.arange(n) / SR
    f = 70 * (900 / 70.0) ** ((t / sec) ** 1.5)
    ph = 2 * np.pi * np.cumsum(f) / SR
    up = (np.sin(ph) + 0.6 * np.sin(1.5 * ph) + 0.4 * np.sin(2.01 * ph) + 0.25 * np.sin(3 * ph)) * (0.15 + 0.85 * (t / sec) ** 1.5)
    up *= 1 + 0.5 * np.sin(2 * np.pi * np.cumsum(5 + 22 * (t / sec) ** 2) / SR)
    a = seg("super_blaster4", 0.0, 1.66, 0.7, out=20)
    b = seg("erosion1", 0.85, 1.96, 0.75, out=20)
    return [fade(stack((up.astype(np.float32), 0, -17), (pad(a, n)[:n], 0, -18), (b, sec - len(b) / SR, -19)), 20, 25)]


@sfx("ufo_beam_fire", mix=-10, lufs=-11, range_m=400, voices=1, limit_db=8, pitch_var=0.0)
def ufo_beam_fire():
    beam = lp(even(seg("laser_cannon2", 1.85, 5.4, 0.7, out=1500), 0.4), 7000)
    n = len(beam)
    t = np.arange(n) / SR
    beam = beam * np.exp(-np.maximum(t - 2.2, 0) / 0.6)
    low = np.sin(2 * np.pi * 46 * t + 1.5 * np.sin(2 * np.pi * 23 * t)) * np.exp(-np.maximum(t - 2.2, 0) / 0.5)
    x = stack((seg("super_blaster4", 1.62, 3.6, 0.8, out=700), 0, -13), (beam, 0.02, -15), (low.astype(np.float32), 0, -14), (seg("ex_deep02", 0, 2.4, 0.9, out=1200), 0, -15), (thump(80, 24, 1.2, 0.35), 0, -13),
              (seg("laser_beam4", 0.0, 2.2, 0.6, out=900), 0, -19))
    return [reverb(x, "canyon", -16)[: int(4.6 * SR)]]


# --- Dustin --------------------------------------------------------------------------------------------------------

@sfx("vacuum_loop", mix=-17, loop=True, range_m=170, voices=1, pitch_var=0.0)
def vacuum_loop():
    sec = 6.0
    a = noloop(even(rate(load("retro_vac3", 1.6, 10.4), 0.88), 0.6), sec, 1.2)
    brush = np.tile(noloop(even(rate(load("mower3", 1.6, 4.4), 0.6), 0.4), 3.0, 0.5), 2)
    r = dsp.rng(93)
    # five kitchen knives held on with tape. Very quiet: any louder and nobody hears a vacuum cleaner any more
    knives = [at(fade(hit("rd_metalwood:tools_0%d" % (1 + i), None, None, 1.1 + 0.08 * i, end=-34)[: int(0.25 * SR)], 0.3, 60), -20) for i in range(5)]
    items = []
    t = 0.0
    while t < sec:
        items.append((knives[int(r.integers(len(knives)))], t, r.uniform(-12, 0)))
        t += r.uniform(0.09, 0.34)
    return [stack((a, 0, -18), (brush, 0, -26), (ring(sec, items), 0, -40))]


@sfx("vacuum_rev", mix=-14, lufs=-15, range_m=200, voices=2, pitch_var=0.04)
def vacuum_rev():
    out = []
    for a, top, sec in ((3.0, 1.55, 1.5), (5.0, 1.75, 1.2)):
        x = pitch_env(even(load("retro_vac3", a, a + 3.2), 0.6), [0.6, top, top * 0.86], [0, sec * 0.55, sec])
        n = len(x)
        x = x * np.interp(np.arange(n) / n, [0, 0.12, 0.5, 0.8, 1], [0.15, 0.5, 1.0, 0.9, 0.2])
        k = seg("weap_scrapes", 7.2, 8.1, 0.95, out=200)
        out.append(stack((x, 0, -15), (k, sec * 0.3, -25)))
    return out


def _speaker(x, lo=500, hi=5200):
    x = bell(bp(x, lo, hi), 1900, 5, 1.4)
    return reverb(sat(at(x, -14), 5), "tiny", -14)


@sfx("vacuum_beep", mix=-17.5, range_m=140, voices=1, pitch_var=0.0, low=200)
def vacuum_beep():
    """It would like to go home to its dock."""
    b = synth.beep
    tunes = (
        [(784, 0.13, 1.0, 0.0), (659, 0.30, 0.94, 0.17)],
        [(740, 0.16, 0.98, 0.0), (698, 0.16, 0.98, 0.20), (659, 0.46, 0.86, 0.40)],
        [(988, 0.08, 1.0, 0.0), (988, 0.08, 1.0, 0.15), (740, 0.34, 0.9, 0.31)],
        [(587, 0.17, 1.33, 0.0), (523, 0.38, 0.84, 0.26)],
        [(880, 0.1, 1.0, 0.0), (784, 0.1, 1.0, 0.13), (659, 0.1, 1.0, 0.26), (523, 0.5, 0.78, 0.39)],
    )
    return [_speaker(mix(*[(b(f, d, gl, 0.4), t, 0) for f, d, gl, t in tune])) for tune in tunes]


@sfx("knife_scrape", mix=-19, range_m=90, voices=3, pitch_var=0.08)
def knife_scrape():
    out = []
    for t0, t1, r in ((2.45, 3.3, 0.95), (4.87, 5.95, 0.92), (7.23, 8.2, 0.95), (12.0, 13.0, 0.9)):
        x = seg("weap_scrapes", t0, t1, r, out=160, inn=5)
        out.append(lp(x, 10500))
    x = seg("knife_metal2", 0.0, 1.3, 1.0, out=150, inn=5)
    out.append(lp(x, 9500))
    return out


@sfx("vacuum_powerdown", mix=-13.5, lufs=-15, range_m=220, voices=1, pitch_var=0.0)
def vacuum_powerdown():
    spin = seg("retro_vac3", 10.2, 16.4, 0.88, out=500)
    b = synth.beep
    dying = _speaker(mix((b(784, 0.16, 1.0, 0.4), 0, 0), (b(659, 0.18, 0.99, 0.4), 0.24, 0), (b(523, 0.22, 0.97, 0.4), 0.5, 0), (b(392, 1.15, 0.5, 0.4), 0.82, 0)))
    clunk = hit("breaker_on", 0.04, 0.6, 0.8)
    return [stack((clunk, 0, -17), (spin, 0, -15), (dying, 2.5, -20), (seg("powerdown19", 0.0, 0.54, 0.45, out=200), 0.05, -23))]

# The Floor. Layers are (source, tape speed, delay, relative dB).
def floor_cue(key, duration, *layers, ticks=None):
    rat = key.startswith("rat_")
    attack = key.endswith(("_bite", "_shot", "_snap", "_rocket"))
    warning = key.endswith(("_growl", "_windup"))

    @sfx(key, mix=-18 if warning else -16.5 if attack else -17,
         voices=6 if key in ("plastic_shot", "plastic_break") else 4,
         range_m=65 if rat else 45, low=85 if rat else 220,
         start=-70, end=-90, out=8 if key == "fly_yelp" else duration * 150)
    def variants():
        result = []
        for i, speed in enumerate((.94, 1., 1.07)):
            parts = []
            for j, (source, pitch, delay, db) in enumerate(layers):
                speed_j = speed if j % 2 == 0 else 1 / speed
                if source == "pig_baby":
                    a = (.02, .83, 1.46)[i]
                    x = seg(source, a, a + .68, pitch * speed_j, out=95)
                elif source == "fly2":
                    x = seg(source, .36 + i * .06, .98, pitch * speed_j)
                else:
                    x = hit(source, 0, 4, pitch * speed_j, start=-19)
                parts.append((x[:int(SR * duration)], delay * speed_j, db - 18))
            if ticks:
                source, times = ticks
                click = hit(source, 0, 2, start=-14)
                for n, t in enumerate(times):
                    x = rate(click, speed * (1.45 - .09 * (n % 3)))
                    parts.append((fade(x[:int(.035 * SR)], .3, 10), t / speed, -20 - n % 3))
            y = stack(*parts)
            size = round(duration * SR)
            result.append(np.pad(y[:size], (0, max(0, size - len(y)))))
        return result


floor_cue("roach_growl", .52, ("air_hiss3", 1.6, .04, -3), ("ants", 1.2, 0, 0),
          ticks=("dice_roll", (0, .023, .06, .15, .175, .21, .29)))
floor_cue("roach_bite", .29, ("carapace3", 1.45, 0, 0), ("celery07", 1.65, .04, -3), ("ants", 1.3, .075, -7))
floor_cue("roach_yelp", .38, ("bonecrack18", 1.6, 0, 0), ("carapace3", 1.12, .05, -2), ("polysnap", 1.4, .11, -5))
floor_cue("spider_growl", .73, ("y_snake", .66, 0, 0), ("insect_tex86", .8, .07, -6),
          ticks=("king_takes", (0, .046, .09, .18, .29, .33, .39, .48)))
floor_cue("spider_bite", .36, ("sb_stab136", 1.29, 0, 0), ("ss_juicy7", 1.1, .035, -3), ("y_snake", .76, .07, -9))
floor_cue("spider_yelp", .46, ("crep_flex", 1.3, 0, 0), ("crep_knuckles", 1.1, .115, -3),
          ticks=("king_takes", (0, .09, .155, .21, .25, .28, .302, .32)))
floor_cue("rat_growl", .8, ("breath_strong", .71, 0, 0), ("pig_baby", .73, .045, -3), ("y_pantnose", .78, .29, -5))
floor_cue("rat_bite", .52, ("bonecrack34", .86, 0, -2), ("y_sheet20", 1.21, .028, 0), ("pig_baby", 1.18, .076, -7))
floor_cue("rat_yelp", 1.2, ("pig_baby", 1.64, 0, 0), ("pig_baby", 1.35, .29, -3),
          ("pig_baby", 1.09, .58, -7), ("breath_strong", .92, .48, -12))
floor_cue("rat_trap_snap", .4, ("stick_swish3", 2, 0, -6), ("wood_hard1", .93, .073, 0),
          ("clamp", 1.25, .07, -1), ("coathanger", 1.65, .085, -5))
floor_cue("plastic_shot", .26, ("staplegun", 1.55, 0, -2), ("firecracker7", 1.85, .007, 0), ("chips8", 1.4, .046, -6))
floor_cue("plastic_rocket", .6, ("cardboard_gnarl", 1.5, 0, -5), ("fw_launch", 1.3, .018, 0), ("fw_whistle", 1.18, .085, -4))
floor_cue("plastic_break", .51, ("polysnap", 1.1, 0, 0), ("h_lego", 1.23, .047, -3), ("scrabble_drop", 1.2, .15, -6))
floor_cue("teeth_windup", .6, ("windup_toy", 1.1, 0, -3), ("latch_thunk", 1.65, .47, 0),
          ticks=("ratchet_click", (.0, .034, .07, .11, .155, .204, .26, .326, .405)))
floor_cue("teeth_bite", .35, ("king_takes", .65, 0, 0), ("tin_lid", .84, .019, -2), ("king_takes", .8, .095, -5))
floor_cue("teeth_yelp", .58, ("gear_spin8", 1.8, 0, -3), ("coathanger", 1.28, .034, 0), ("windup3", 2, .073, -4))
floor_cue("fly_yelp", .4, ("fly2", .78, 0, 0), ("fly2", .61, .15, -4), ("face_slap4", 1.75, .306, -2))


# Act 3 floor enemies. Keep the warning transient clear of the lower combat bed.
def silk_cue(key, duration, level):
    scatter = key == "roach_scatter"

    @sfx(key, mix=level, voices=3, range_m=90 if scatter else 45, low=220,
         start=-70, end=-90, out=duration * 160)
    def variants():
        result = []
        for i, speed in enumerate((.95, 1.05) if scatter else (.93, 1., 1.08)):
            rng = np.random.default_rng(3000 + i)
            parts = []

            def layer(source, rate, delay, level_db, length):
                x = hit(source, r=rate * speed)[:round(length * SR)]
                parts.append((dsp.fade(x, 0, length * 230), delay, level_db))

            if scatter:
                layer("insect_tex86", 1.35, 0, -20, 1.2)
                feet = [hit(k, r=2 * speed) for k in ("dice_roll", "king_takes")]
                for j in range(430):
                    t = rng.uniform(0, 1.15)
                    x = dsp.rate(feet[j % 2][:1400], rng.uniform(.72, 1.5))
                    parts.append((dsp.fade(x, 0, 13), t, -28 - 21*t + rng.uniform(-5, 2)))
            elif key == "spider_thread":
                for src, gain in (("insect_tex86", -25), ("tape_measure", -19)):
                    x = hit(src, r=speed)
                    y = dsp.pitch_env(np.tile(x, 1 + 4*SR//len(x)), [1.9, 1.6, .58], [0, .6, 1.8])
                    parts.append((dsp.fade(y, 2, 430), 0, gain))
            elif key == "spider_drop":
                layer("l_zither1", 1.65, 0, -14, .31)
                layer("polysnap", 1.23, 0, -17, .11)
                layer("whoosh_gust", 1.8, .03, -21, .47)
                for j in range(8):
                    layer("ratchet_click", rng.uniform(1, 2), .045 + j*.016, -30, .036)
            elif key == "web_hit":
                layer("tin_lid", .89, 0, -21, .24)
                layer("ss_juicy7", 1.15, 0, -16, .29)
                layer("l_tape_short", .8, .08, -19, .42)
                layer("l_zither1", .85, .19, -25, .26)
            else:
                layer("l_tape_duct", 1.25, 0, -18, .54)
                for j, t in enumerate((0, .09, .16, .22, .27, .395)):
                    layer(("paper_rip2", "l_tape_short")[j % 2], .84 + j*.12, t, -21+j, .19)
                layer("polysnap", 1.44, .43, -18, .17)
            y = stack(*parts)
            size = round(duration * SR)
            result.append(np.pad(y[:size], (0, max(0, size - len(y)))))
        return result


silk_cue("roach_scatter", 1.2, -17)
silk_cue("spider_thread", 1.8, -21)
silk_cue("spider_drop", .5, -12)
silk_cue("web_hit", .5, -16)
silk_cue("web_tear", .6, -16)

# Act 3. Keep the same chess-piece attack and wing recording as the loops.
@sfx("teeth_rundown", mix=-16, voices=4, range_m=45, start=-70, end=-90, out=26)
def teeth_rundown():
    result = []
    for i, times in enumerate(((0, .094, .216, .38, .61, .962), (0, .102, .24, .42, .65, .954))):
        parts = []
        for j, t in enumerate(times):
            a = (.88, 1.97)[(i+j)%2]
            speed = 1.38 - .14*j
            jaw = hit("king_takes", a, a+.18, speed, start=-14)
            parts.append((fade(jaw[:int(SR*(.146 if j == 5 else .072))], .3, 15), t, -17))
            parts.append((seg("windup_toy", .15+j*.15, .29+j*.15, speed, out=18), t, -27))
        result.append(stack(*parts)[:round(1.1*SR)])
    return result


@sfx("teeth_key", mix=-20, voices=4, range_m=45, pitch_var=.02, start=-70, end=-90, out=25)
def teeth_key():
    return [stack((hit("latch_thunk", 0, 2, speed, start=-16), 0, -19),
                  (hp(seg("windup_toy", a, a+.24), 900), 0, -25))[:round(.18*SR)]
            for a, speed in zip((.15, .44, .75, 1.1), (1.72, 1.83, 1.78, 1.69))]


@sfx("fly_dart", mix=-18, voices=4, range_m=45, start=-70, end=-90, out=18)
def fly_dart():
    t = np.linspace(0, 1, round(.18*SR))
    wing = load("fly2", .36, .98)
    result = []
    for i in range(4):
        pos = .05*i*SR + np.cumsum(.85 + .08*i + .95*np.sin(np.pi*t))
        result.append(np.interp(pos, np.arange(len(wing)), wing)*(.35+.65*np.sin(np.pi*t)))
    return result


@sfx("fly_land", mix=-18, voices=4, range_m=45, start=-70, end=-90, out=22)
def fly_land():
    result = []
    for i, speed in enumerate((.94, 1., 1.07)):
        parts = [(seg("fly2", .36+i*.05, .465+i*.05, 1., out=3), 0, -19),
                 (hit("car_metal1", 0, .38, 1.2*speed), .103, -25)]
        for j, t in enumerate((.10, .119, .163, .19, .244, .297)):
            foot = hit("jelly09", 0, .4, speed*(1.9-.13*j), start=-15)
            parts.append((fade(foot[:int(.104*SR)], .4, 24), t, -20-j*.8))
        result.append(stack(*parts)[:round(.4*SR)])
    return result


floor_cue("fly_bite", .35, ("jelly09", 1.45, 0, 0), ("gor_w11", 1.6, .085, -3),
          ("mud_splat3", 1.7, .19, -1))


# Act 3 rat. Keep the warning in sync with the turn even on repeat plays.
@sfx("trap_sweep", mix=-14, pitch_var=0, voices=2, range_m=65, start=-100, end=-100)
def trap_sweep():
    for i, speed in enumerate((.52, .63)):
        chain = hit("chain_scrape", 23.91-i*.1, 24.31-i*.1, .72, start=-16, out=180)
        wind = seg("whoosh_gust", 1.57-.65*speed, 1.57+.25*speed, speed)
        t = np.arange(len(wind))/SR - .65
        wind *= np.exp(-abs(t)/.105)
        yield stack((chain, 0, -26), (wind, 0, -15), (dsp.lp(wind, 210), 0, -21))


@sfx("rat_sniff", mix=-18, voices=2, range_m=65, start=-100, end=-100)
def rat_sniff():
    for i, times in enumerate(((0,.24,.59), (0,.18,.39,.61), (0,.31,.59))):
        layers = []
        for j, t in enumerate(times):
            length = min(.8-t, .16+.025*j)
            speed = .57+.05*((i+j)%4)
            a = 3.36+.018*j-.012*i
            nose = seg("breath_strong", a, a+length*speed, speed, inn=32, out=65)
            wet = hit("drain_suck", .14+.01*i, .24, .81+.06*j, start=-13, out=35)
            layers.extend([(nose, t, -17-j%2*3), (wet, t, -23-j)])
        yield stack(*layers)


@sfx("boards_burst", mix=-12, voices=2, range_m=120, start=-100, end=-100)
def boards_burst():
    for i, speed in enumerate((.65, .76)):
        yield stack((seg("fall_wood", 0, speed*1.4, speed, out=220), 0, -19),
                    (seg("wood_break_small", 13.23, 14, speed, out=190), .012, -15),
                    (seg("wood_break_small", .8, 1.8, .91+i*.13, out=230), .12, -20),
                    (seg("f_woodpieces7", r=.84+i*.12), .32+i*.09, -23),
                    (seg("f_woodpieces7", .12, .62, 1.24, out=140), 1.4-.5/1.24+.028*i, -30))


@sfx("lino_heave", mix=-18, voices=2, range_m=100, pitch_var=0, start=-100, end=-100)
def lino_heave():
    for i, speed in enumerate((.58, .66)):
        layers = [(lp(hit("metal_creak13", r=speed), 1800), 0, -21),
                  (seg("fire_crackle", 2+i*3, 3.6+i*3, .92), 0, -24),
                  (hit("g_stones_conc", r=.83), .47, -29)]
        for j, t in enumerate((.002, .39, .63, .82, .96, 1.06, 1.13, 1.17)):
            rate = speed + .14*((j*3+i)%5)
            layers.append((hit("polysnap", r=rate, start=-14)[:5000], t, -24+j))
        x = stack(*layers)[:round(1.2*SR)]
        x *= np.interp(np.arange(len(x))/SR, [0, .85, 1.05, 1.2], [.13, .32, .91, 1])
        yield fade(x, 3, 4)


@sfx("lino_burst", mix=-12, voices=2, range_m=120, start=-100, end=-100)
def lino_burst():
    for i, speed in enumerate((.56, .64)):
        layers = [(hit("fall_concrete", r=speed, start=-14), .005, -16),
                  (hit("gravel_hit6", r=speed+.1), .075, -19),
                  (hit("g_stones_conc", r=.79+i*.12), .24, -23),
                  (hit("g_stones_conc", r=1.16-i*.1), .78, -30)]
        for j, t in enumerate((0, .009, .027, .064, .14)):
            layers.append((hit("polysnap", r=speed*(2.1, 1, 1.5, .76, 1.8)[j], start=-12), t, -15-j))
        yield fade(stack(*layers)[:round(1.4*SR)], 0, 130)


@sfx("trap_drag_loop", mix=-23, loop=True, range_m=90, voices=2, pitch_var=0)
def trap_drag_loop():
    layers = [(lp(seg("desk_scrape", .42, 4.65, .76), 3700), 0, -19),
              (seg("t_chain_heavy", 1.4, 6.5, .89), 0, -25),
              (seg("t_steel_drag", 12, 16, .83), 0, -30)]
    for i, t in enumerate((.59, .93, 1.72, 2.26, 2.48, 3.42)):
        layers.append((hit("wood_hard1", 0, .18, .64 + .07 * (i % 3), out=65), t, -24 - i % 4))
        if i in (0, 3, 5):
            layers.append((hit("rd_100sfx:spring_05", .02, .38, 1.35 + .09*i, out=90), t+.032, -32))
    return [noloop(stack(*layers), 3.72, .38)]


@sfx("rat_step", mix=-24, lufs=-19, range_m=80, voices=6, pitch_var=.085,
     rel=(0, -3, -1, -4, -2), out=105)
def rat_step():
    steps = []
    for i, (r, delay) in enumerate(((.72, .031), (.92, .057), (.81, .045), (.97, .024), (.76, .067))):
        # Different deck contacts under the pad, with a staggered pair of nail taps.
        deck = dsp.load("f_socks_wood", i*2, i*2+2)
        a = max(0, np.argmax(abs(deck)) - int(.014*SR))
        layers = [(lp(dsp.rate(deck[a:], r), 1800), 0, -19),
                  (lp(hit("fall_wood", 0, .36, r, start=-16), 470), 0, -18)]
        for j, p in enumerate((.05, .185)):
            nail = hit("f_dice_wood2", p, p+.072, 1.6*r, start=-15, out=20)
            layers.append((nail, delay + j*(.011+.004*i), -25 - 4*j - i%3))
        steps.append(stack(*layers)[:int(.30*SR)])
    return steps


# Plastic soldiers. Align the floor and shell transients for a single contact.
def _shell(i, speed, duration):
    a = (1.640, 3.468, 1.956, 4.124, 2.168)[i % 5]
    return hit("f_plasticbox", a, a+duration*speed, speed, start=-16, end=-75, out=26)


@sfx("plastic_hit", mix=-24, range_m=45, end=-80, out=25)
def plastic_hit():
    return [stack((lp(_shell(i, speed, .12), 5800), 0, -19),
                  (hit("f_little_plastic", .064, .127, speed, out=16), 0, -25))
            for i, speed in enumerate((1.26, 1.15, 1.32, 1.21, 1.12))]


@sfx("plastic_clatter", mix=-21, range_m=45, end=-80, out=42)
def plastic_clatter():
    return [stack((_shell(i, speed, .19), 0, -18),
                  (lp(hit("king_takes", a, a+.18, speed, start=-14, end=-70, out=42), 2200), 0, -21))
            for i, speed in enumerate((.83, .91, .96, .8, .88))
            for a in [(.88, 1.97)[i % 2]]]


@sfx("rifles_up", mix=-18, voices=3, range_m=45, end=-85, out=55)
def rifles_up():
    return [stack(*[(_shell(i+j, .92+.09*((i+j)%4), .21 if j == 5 else .078), t, -17-3*(j%2))
                    for j, t in enumerate(times)])
            for i, times in enumerate(((0,.009,.052,.066,.123,.14), (0,.015,.065,.079,.114,.139),
                                       (0,.012,.043,.058,.129,.143)))]


@sfx("plastic_melt", mix=-19, voices=3, range_m=45, end=-85, out=320)
def plastic_melt():
    result = []
    for i in range(2):
        layers = [(seg("fire_crackle", 2+i*3, 3.5+i*3, inn=8), 0, -22),
                  (seg("dryice_sizzle", .12, 1.55, .91+.04*i, inn=12, out=440), 0, -19)]
        for j, t in enumerate((.04, .13, .33, .39, .62, .91, 1.22)):
            a = (3.048, 3.54, 4.416, 4.86, 13.796, 15.56)[(j+2*i)%6]
            layers.append((hit("f_blood_drips", a, a+.16, 1.12-.1*j, start=-12, out=45), t, -22))
        result.append(stack(*layers)[:round(1.5*SR)])
    return result
