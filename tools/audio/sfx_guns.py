"""Weapon sounds, explosions, bullet impacts and specials."""
import numpy as np

import dsp
from sfxlib import *  # noqa: F401,F403
from sfxlib import at, hit, noloop, seg, sfx, stack, tilt

# --- main guns -----------------------------------------------------------------------------------------------------


@sfx("shot_nail", mix=-20, range_m=80, voices=10, pitch_var=0.07)
def shot_nail():
    out = []
    for i, (a, b, r) in enumerate(((0.055, 0.215, 1.0), (0.235, 0.42, 1.08), (0.055, 0.215, 1.1), (0.235, 0.42, 1.0), (0.055, 0.215, 0.93))):
        air = hp(seg("air_nail", 1.31, 1.5, 1.05 + 0.04 * i), 900)
        out.append(stack((hit("nailgun", a, b, r, start=-7), 0, -16), (air, 0.0, -24), (thump(170, 75, 0.12, 0.03), 0, -21)))
    return out


@sfx("shot_shotgun", mix=-13.5, lufs=-13, range_m=110, voices=6, pitch_var=0.05, limit_db=8)
def shot_shotgun():
    out = []
    pumps = ((0.03, 0.42), (1.05, 1.42), (0.03, 0.42), (1.05, 1.42))
    for i, (t, r, pr) in enumerate(((22.0, 1.0, 1.0), (28.6, 1.05, 0.95), (42.7, 0.96, 1.06), (52.6, 1.02, 0.98))):
        far = trim(load("rem870", t, t + 2.4), -14, -50)
        blast = seg("ts_slug", 0.0, 1.3, 0.94 + 0.05 * i, out=700)
        out.append(stack((blast, 0, -13), (fade(rate(far, r)[: int(1.1 * SR)], 0.5, 600), 0, -16), (thump(110, 42, 0.35, 0.08), 0, -14),
                         (seg("ts_pump", pumps[i][0], pumps[i][1], pr), 0.3, -28)))
    return out


@sfx("shot_staple", mix=-21, range_m=70, voices=10, pitch_var=0.09)
def shot_staple():
    out = []
    for i, (a, b, r) in enumerate(((0.13, 0.34, 1.0), (0.505, 0.72, 1.0), (0.13, 0.34, 1.12), (0.505, 0.72, 1.1), (0.13, 0.34, 0.9))):
        spring = seg("rd_metalwood:metal_spring_01", 0.02, 0.2, 1.1 + 0.05 * i)
        out.append(stack((hit("staplegun", a, b, r, start=-22), 0, -17), (spring, 0.006, -30), (thump(210, 95, 0.09, 0.022), 0, -22)))
    return out


@sfx("shot_rocket", mix=-17.5, range_m=100, voices=6, pitch_var=0.07)
def shot_rocket():
    out = []
    for i, (w, a, b, r) in enumerate((("whistle_cracker", 0.0, 0.9, 1.25), ("fw_whistle", 0.0, 0.85, 1.0), ("whistle_cracker", 0.05, 0.9, 1.05), ("fw_whistle", 0.02, 0.8, 0.86))):
        fizz = seg("fw_launch", 0.26, 1.0, 1.15 + 0.07 * i, out=300)
        sq = lp(seg(w, a, b, r, out=350), 7500)
        out.append(stack((fizz, 0, -17), (sq, 0.03, -23), (hit("slingshot", 0.05, 0.25, 1.2), 0, -21), (thump(140, 60, 0.16, 0.04), 0, -20)))
    return out


@sfx("torch_loop", mix=-19.5, loop=True, range_m=60, voices=4, pitch_var=0.0)
def torch_loop():
    flame = texture(even(load("flamer", 0.68, 1.82), 0.15), 4.0, 0.3, 21)
    roar = texture(even(load("fire_ignite", 1, 11), 0.5), 4.0, 0.6, 22)
    can = texture(even(hp(load("aerosol", 0.35, 2.55), 900), 0.3), 4.0, 0.5, 23)
    return [hp(stack((flame, 0, -19), (hp(roar, 150), 0, -20), (can, 0, -19)), 90)]


@sfx("shot_glue", mix=-20.5, range_m=60, voices=8, pitch_var=0.09)
def shot_glue():
    out = []
    for i, (n, r) in enumerate((("slime_05", 1.0), ("slime_09", 1.15), ("slime_13", 0.9), ("slime_01", 0.95), ("slime_05", 0.8))):
        s = hit("rd_water:" + n, None, None, r, start=-9, end=-34)
        p = hit("rd_100sfx:plop_0%d" % (1 + i % 2), None, None, 0.62 + 0.05 * i)
        out.append(firm(stack((p, 0, -18), (s[: int(0.35 * SR)], 0.008, -18), (thump(190, 70, 0.14, 0.035), 0, -18)), 15))
    return out


@sfx("shot_saw", mix=-17.5, range_m=90, voices=6, pitch_var=0.05)
def shot_saw():
    out = []
    for i, r in enumerate((1.0, 1.12, 0.9)):
        ring = seg("knife_shing", 1.36, 2.2, r, out=300)
        disc = seg("g_hubcap", 0.0, 0.7, 1.6 + 0.1 * i, out=400)
        whirr = seg("saw_circ", 10.2, 11.0, 0.8 + 0.06 * i, out=500, inn=5)
        whirr = whirr * np.exp(-np.arange(len(whirr)) / SR / 0.20)
        out.append(stack((ring, 0, -17), (disc, 0, -18), (whirr, 0, -25), (hit("slingshot", 0.05, 0.3, 0.9), 0, -20), (thump(130, 55, 0.2, 0.05), 0, -18)))
    return out


@sfx("beam_loop", mix=-22, loop=True, range_m=60, voices=4, pitch_var=0.0)
def beam_loop():
    n = 4 * SR
    t = np.arange(n) / SR
    # mains hum of a cheap soldering iron pushed far too hard
    hum = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in ((100, 0.8, 0), (200, 0.5, 1), (400, 0.35, 0.3), (800, 0.4, 2), (1600, 0.28, 0.5), (2400, 0.12, 1.3)))
    hum = hum * (1 + 0.2 * np.sin(2 * np.pi * 25 * t))
    el = texture(even(lp(load("elec_loop33", 0.3, 8.8), 9000), 0.4), 4.0, 0.5, 24)
    arc = texture(even(hp(load("weld_micro", 0.3, 8), 700), 0.4), 4.0, 0.4, 25)
    return [stack((hum.astype(np.float32), 0, -20), (el, 0, -21), (arc, 0, -23))]


@sfx("zap", mix=-18, range_m=70, voices=8, pitch_var=0.1)
def zap():
    out = []
    for i, (k, a, b, r) in enumerate((("hv_water", 0.16, 0.42, 1.0), ("hv_water", 2.29, 2.5, 1.0), ("hv_water", 3.29, 3.55, 1.1), ("hv_weld", 11.02, 11.21, 0.9), ("hv_water", 4.3, 4.58, 1.05))):
        x = seg(k, a, b, r, out=90)
        body = lp(seg("zap14", 0.0, 0.32, 1.25 + 0.08 * i, out=200), 6000)
        out.append(firm(stack((x, 0, -17), (body, 0, -20), (thump(160, 60, 0.15, 0.035), 0, -20))))
    return out


@sfx("rail_charge", mix=-20, range_m=60, voices=4, pitch_var=0.0)
def rail_charge():
    sec = 1.1
    n = int(sec * SR)
    t = np.arange(n) / SR
    f = 150 * (1500 / 150.0) ** ((t / sec) ** 1.3)
    ph = 2 * np.pi * np.cumsum(f) / SR
    coil = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.35 * np.sin(3 * ph) + 0.2 * np.sin(5.02 * ph)
    coil = coil * (0.25 + 0.75 * t / sec) * (1 + 0.3 * np.sin(2 * np.pi * np.cumsum(10 + 45 * t / sec) / SR))
    arc = seg("hv_weld", 7.3, 7.3 + sec, 1.0) * np.linspace(0.1, 1, n)[: int(sec * SR)] ** 2
    low = seg("charge1", 0.0, 1.1, 1.0)
    return [fade(stack((coil.astype(np.float32), 0, -19), (arc, 0, -25), (low, 0, -24)), 10, 18)]


@sfx("rail_shot", mix=-11.5, lufs=-12, range_m=150, voices=4, limit_db=8, pitch_var=0.04)
def rail_shot():
    out = []
    for k, a, r, sp in (("sfg4", 0.0, 1.0, "spring_07"), ("sfg41", 0.17, 0.95, "spring_03"), ("sfg4", 0.0, 1.1, "spring_05")):
        twang = seg("rd_100sfx:" + sp, 0.0, 0.5, 0.7)
        out.append(stack((seg(k, a, a + 1.2, r, out=500), 0, -12), (hit("whip", 0.08, 0.5, 1.0), 0, -16), (twang, 0.01, -22),
                         (thump(95, 34, 0.6, 0.16), 0, -13), (seg("metal_hit199", 0.0, 1.4, 1.6, out=800), 0, -20)))
    return out


@sfx("mortar_shot", mix=-15.5, range_m=110, voices=5, pitch_var=0.06)
def mortar_shot():
    out = []
    for i, t in enumerate((0.0, 5.33, 17.0)):
        tube = hit("potato1", t, t + 0.4, 0.62 + 0.04 * i)
        fizz = seg("fw_launch", 0.3, 1.2, 1.05, out=600)
        out.append(stack((tube, 0, -15), (thump(105, 40, 0.4, 0.1), 0, -14), (fizz, 0.02, -25), (seg("ex_mortar2", 0, 0.5, 1.2, out=300), 0, -20)))
    return out


# --- legendaries ---------------------------------------------------------------------------------------------------

@sfx("finger_descend", mix=-15, lufs=-15, range_m=160, voices=3, pitch_var=0.0)
def finger_descend():
    sec = 1.15
    gust = pitch_env(load("whoosh_gust", 0.25, 3.6), [1.5, 1.05], [0, sec])
    flab = pitch_env(load("whoosh_flabby", 0.55, 2.2), [1.2, 0.95], [0, sec])
    n = int(sec * SR)
    rise = np.linspace(0.12, 1, n) ** 1.7
    air = noise(sec, 31, 1.0) * rise
    sub = sweep(34, 62, sec) * rise
    gust, flab = pad(gust, n)[:n] * rise, pad(flab, n)[:n] * rise
    return [fade(stack((gust, 0, -15), (flab, 0, -18), (bp(air, 200, 2400), 0, -20), (sub, 0, -17)), 10, 30)]


@sfx("finger_squash", mix=-8.5, lufs=-10, range_m=220, voices=3, limit_db=9, pitch_var=0.03)
def finger_squash():
    out = []
    for wet, a, b, r in (("ss_juicy7", 0.0, 0.9, 0.6), ("sm_headex", 0.02, 1.0, 0.62)):
        slap = hit("face_slap4", 0.02, 0.12, 0.32)
        out.append(stack((seg("ex_deep02", 0.0, 2.6, 1.0, out=1400), 0, -12), (seg(wet, a, b, r, out=500), 0, -13), (slap, 0, -14),
                         (thump(66, 24, 1.1, 0.32), 0, -10), (seg("wood_debris13", 0.0, 1.4, 0.8, out=600), 0.03, -21)))
    return out


@sfx("lens_burn_loop", mix=-20, loop=True, range_m=90, voices=2, pitch_var=0.0)
def lens_burn_loop():
    n = 4 * SR
    t = np.arange(n) / SR
    siz = texture(even(hp(load("dryice_sizzle", 0.12, 1.55), 250), 0.12), 4.0, 0.3, 32)
    fire = texture(even(load("fire_cotton", 2, 26), 0.4), 4.0, 0.6, 33)
    ring = (np.sin(2 * np.pi * 2350 * t) + 0.6 * np.sin(2 * np.pi * 3525 * t + 1)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.75 * t) * np.sin(2 * np.pi * 5 * t))
    return [stack((siz, 0, -18), (fire, 0, -19), (ring.astype(np.float32), 0, -33))]


@sfx("paper_shot", mix=-20, range_m=70, voices=6, pitch_var=0.08)
def paper_shot():
    """The evening paper, thrown. Mostly paper: a big whoosh under it turns it into something wet."""
    src = (("paper_a4", 0.0, 0.62, 1.1), ("paper_newspaper", 0.21, 0.76, 0.95), ("paper_a4", 0.5, 1.2, 1.15), ("paper_newspaper", 0.21, 0.76, 1.18))
    return [stack((fade(hit(k, a, b, r, start=-13, end=-44)[: int(0.42 * SR)], 0.5, 140), 0, -16), (seg("whoosh_strap", 0.12, 0.5, 0.9 + 0.08 * i, out=120), 0, -28)) for i, (k, a, b, r) in enumerate(src)]


@sfx("plughole_loop", mix=-17, loop=True, range_m=110, voices=2, pitch_var=0.0)
def plughole_loop():
    sec = 6.0
    n = int(sec * SR)
    t = np.arange(n) / SR
    water = texture(even(rate(load("drain_sewer", 2, 40), 0.6), 0.6), sec, 0.7, 34)
    glug = texture(rate(load("drain_suck", 0.0, 2.6), 0.75), sec, 0.9, 35, lap=2)
    suck = texture(even(rate(load("vac_suck", 14, 35), 0.45), 0.6), sec, 0.7, 36)
    # it turns: a slow swirl through the noise, one turn every 1.5 s
    sw = 0.55 + 0.45 * np.sin(2 * np.pi * t / 1.5)
    swirl = lp(water, 700) * (1 - sw) * 1.6 + hp(water, 700) * sw
    sub = np.sin(2 * np.pi * 41 * t + 2.2 * np.sin(2 * np.pi * t / 1.5)) * (0.8 + 0.2 * np.sin(2 * np.pi * t / 1.5))
    return [stack((swirl.astype(np.float32), 0, -18), (lp(suck, 2600), 0, -21), (glug, 0, -23), (sub.astype(np.float32), 0, -20))]


@sfx("wasps_loop", mix=-20.5, loop=True, range_m=60, voices=4, pitch_var=0.05)
def wasps_loop():
    a = noloop(even(load("bees_close", 28, 36), 0.8), 6.0, 0.8)
    b = noloop(even(load("hornets", 6, 14), 0.8), 6.0, 0.8)
    c = noloop(even(rate(load("bees_close", 45, 56), 1.35), 0.8), 6.0, 0.8)
    return [stack((hp(a, 130), 0, -18), (hp(b, 90), 0, -21), (hp(c, 200), 0, -20))]


# --- explosions ----------------------------------------------------------------------------------------------------

@sfx("explosion_small", mix=-15.5, range_m=120, voices=8, pitch_var=0.09)
def explosion_small():
    src = (("ex_stflare", 0.84, 2.0, 0.9), ("ex_mortar2", 0.0, 1.1, 1.35), ("ex_real15", 0.0, 1.0, 1.4), ("ex_large3", 0.0, 0.9, 1.45), ("ex_med1", 0.0, 1.1, 1.4))
    out = []
    for i, (k, a, b, r) in enumerate(src):
        out.append(stack((hit(k, a, b, r, start=-14, end=-60, out=350), 0, -15), (thump(130 - 6 * i, 50, 0.3, 0.07), 0, -16), (hit("firecracker7", 0, 0.3, 0.9 + 0.05 * i), 0, -19)))
    return out


@sfx("explosion_medium", mix=-12.5, lufs=-13, range_m=170, voices=6, pitch_var=0.07, limit_db=8)
def explosion_medium():
    src = (("ex_med1", 0.0, 2.3, 1.0), ("ex_large7", 0.0, 2.1, 1.1), ("ex_mortar2", 0.0, 2.0, 1.0), ("ex_drone4", 0.0, 2.2, 1.1), ("ex_real15", 0.0, 1.9, 1.0))
    out = []
    for i, (k, a, b, r) in enumerate(src):
        out.append(stack((seg(k, a, b, r, out=900), 0, -13), (thump(100 - 4 * i, 38, 0.5, 0.13), 0, -14), (seg("wood_debris13", 0.1, 1.2, 1.1, out=600), 0.08, -25)))
    return out


@sfx("explosion_big", mix=-9, lufs=-10, range_m=260, voices=4, pitch_var=0.05, limit_db=9)
def explosion_big():
    src = (("ex_large8", 0.0, 3.6, 0.95, 1400), ("ex_out5", 0.0, 3.4, 1.0, 1200), ("ex_urban4", 0.0, 3.6, 0.95, 1400), ("ex_ol8", 0.0, 4.6, 1.05, 2200))
    out = []
    for i, (k, a, b, r, f) in enumerate(src):
        out.append(stack((seg(k, a, b, r, out=f), 0, -11), (thump(78 - 4 * i, 25, 1.1, 0.3), 0, -11), (seg("ex_deep02", 0, 3.0, 1.0, out=1500), 0.02, -15),
                         (seg("soil13", 0.1, 2.2, 0.9, out=700), 0.25, -24)))
    return out


# --- impacts -------------------------------------------------------------------------------------------------------

@sfx("bullet_impact_dirt", mix=-26, range_m=55, voices=8, pitch_var=0.12)
def bullet_impact_dirt():
    src = (("bi_dirt3", 0.13, 0.6, 1.1), ("bi_brick1", 0.03, 0.33, 0.9), ("bi_rock4", 0.0, 0.45, 1.1), ("gravel_hit6", 0.08, 0.45, 0.95), ("grit_dirt", 0.13, 0.5, 1.0))
    return [stack((hit(k, a, b, r, end=-36, out=60)[: int(0.34 * SR)], 0, -17), (thump(150, 70, 0.1, 0.022), 0, -21)) for k, a, b, r in src]


@sfx("bullet_impact_metal", mix=-24, range_m=60, voices=8, pitch_var=0.12)
def bullet_impact_metal():
    out = [stack((hit("bi_metal8", 0.05, 0.5, r, start=-10, end=-36, out=80), 0, -17)) for r in (1.0, 1.15)]
    for n, r in (("bfh1_metal_hit_02", 1.3), ("bfh1_metal_hit_04", 1.2), ("bfh1_metal_hit_06", 1.25)):
        out.append(stack((hit("rd_breaking:" + n, None, None, r, end=-34, out=80)[: int(0.4 * SR)], 0, -18), (hit("bi_ol16", 0, 0.12, 1.4), 0, -19)))
    return out


@sfx("bullet_impact_flesh", mix=-23, range_m=50, voices=8, pitch_var=0.1)
def bullet_impact_flesh():
    src = (("bi_flesh25", 0.2, 0.5, 1.1), ("bi_body2", 0.03, 0.3, 1.0), ("sb_stab136", 0.04, 0.3, 1.1), ("punch_spurt", 0.0, 0.25, 0.9), ("gor_w11", 0.08, 0.36, 1.0))
    return [stack((hit(k, a, b, r, end=-36, out=50), 0, -17), (hit("rd_water:slime_%02d" % (5 + i), None, None, 1.2, end=-24)[: int(0.16 * SR)], 0.006, -24),
                   (thump(140, 70, 0.1, 0.025), 0, -20)) for i, (k, a, b, r) in enumerate(src)]


@sfx("ricochet", mix=-26, range_m=70, voices=3, pitch_var=0.12)
def ricochet():
    out = []
    for i, (f0, f1, sec, fl) in enumerate(((3900, 1500, 0.5, 74), (3100, 1250, 0.62, 58), (4600, 2100, 0.4, 88), (2700, 1500, 0.55, 66))):
        n = int(sec * SR)
        t = np.arange(n) / SR
        f = f1 + (f0 - f1) * np.exp(-t / (sec * 0.4))
        ph = 2 * np.pi * np.cumsum(f * (1 + 0.012 * np.sin(2 * np.pi * fl * t))) / SR
        w = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)
        w += 0.5 * bp(noise(sec, 40 + i), 1500, 6000)
        w *= (1 + 0.55 * np.sin(2 * np.pi * fl * t)) * np.exp(-t / (sec * 0.33)) * np.minimum(t / 0.008, 1)
        tick = hit("rd_breaking:bfh1_metal_hit_0%d" % (1 + i), None, None, 1.6, end=-26)[: int(0.1 * SR)]
        out.append(reverb(stack((tick, 0, -19), (w.astype(np.float32), 0.006, -20)), "outdoor", -20, seed=6 + i)[: int((sec + 0.35) * SR)])
    return out


# --- specials ------------------------------------------------------------------------------------------------------

@sfx("special_ready", mix=-20, range_m=40, voices=1, pitch_var=0.0)
def special_ready():
    # the bell on the shop counter
    up = sweep(240, 900, 0.16) * np.linspace(0, 1, int(0.16 * SR))
    return [stack((hit("kenney_rpg:metalLatch"), 0, -21), (up, 0.03, -29), (hit("rd_100sfx:bell_01", 0.0, 1.1, 1.0), 0.15, -19))]


@sfx("missile_fly_loop", mix=-24, loop=True, range_m=70, voices=8, pitch_var=0.06)
def missile_fly_loop():
    fizz = texture(even(hp(load("fw_launch", 1.1, 3.35), 500), 0.3), 3.0, 0.4, 41)
    jet = texture(even(load("rcjet1", 54.8, 58.0), 0.3), 3.0, 0.5, 42)
    return [stack((fizz, 0, -20), (jet, 0, -21))]


@sfx("freeze_blast", mix=-14.5, lufs=-14, range_m=100, voices=3, pitch_var=0.04)
def freeze_blast():
    return [stack((seg("ice_skill3", 0.02, 1.7, 1.0, out=700), 0, -14), (lp(seg("steam_blast", 0.0, 0.7, 0.9, out=400), 9000), 0, -19), (thump(110, 45, 0.4, 0.1), 0, -17)),
            stack((seg("ice_magic", 0.55, 2.0, 1.15, out=600), 0, -15), (seg("ice_spell", 0.0, 1.2, 0.95, out=700), 0.05, -17), (lp(seg("steam_blast", 0.0, 0.7, 1.0, out=400), 9000), 0, -18),
                  (thump(100, 42, 0.4, 0.1), 0, -17))]


@sfx("shatter_ice", mix=-17.5, range_m=70, voices=6, pitch_var=0.09)
def shatter_ice():
    out = []
    for i, t in enumerate((0.0, 1.61, 3.31, 4.86)):
        out.append(stack((hit("ice_thick", t, t + 0.45, 1.1 + 0.04 * i), 0, -16), (seg("crystal_shatter", 0.0, 0.8, 1.05 + 0.05 * i, out=400), 0.004, -19),
                         (seg("ice_debris1", 0.05, 0.7, 1.0), 0.05, -26)))
    return out


@sfx("bass_drop", mix=-9.5, lufs=-11, range_m=170, voices=2, limit_db=8, pitch_var=0.0, low=22)
def bass_drop():
    a = stack((seg("epic_punch", 0.38, 2.0, 1.0, out=800), 0, -13), (seg("bassdrop_f16", 0.14, 1.75, 0.95, out=300), 0.0, -11), (thump(90, 28, 1.3, 0.42), 0, -11),
              (even(seg("rebuild_ducts", 3.0, 4.2), 0.2) * np.exp(-np.arange(int(1.2 * SR)) / SR / 0.4), 0.02, -24))
    b = stack((seg("epic_punch", 0.38, 1.6, 0.9, out=800), 0, -13), (seg("bassdrop_s10", 0.0, 2.1, 1.25, out=700), 0, -12), (thump(84, 26, 1.4, 0.45), 0, -11),
              (even(seg("rebuild_ducts", 20.0, 21.2), 0.2) * np.exp(-np.arange(int(1.2 * SR)) / SR / 0.45), 0.02, -24))
    return [a, b]


@sfx("coffin_open", mix=-15, lufs=-15, range_m=90, voices=2, pitch_var=0.03)
def coffin_open():
    creak = seg("creak39", 2.05, 4.05, 1.25, out=60)
    slab = seg("stone_door2", 0.5, 2.1, 1.1, out=300, inn=60)
    lid = hit("creak39", 4.85, 5.6, 0.8)
    return [stack((creak, 0, -18), (slab, 0, -18), (seg("grave_open", 0.0, 1.7, 1.0, out=300), 0, -18), (lid, 1.5, -14), (thump(80, 36, 0.5, 0.12), 1.5, -14))]
