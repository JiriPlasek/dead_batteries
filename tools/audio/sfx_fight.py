"""Bare knuckles in the back room of a model shop. Real thuds first; the old film punches are only a thin layer."""
import numpy as np

import dsp
from sfxlib import *  # noqa: F401,F403
from sfxlib import at, hit, noloop, seg, sfx, stack, tilt


def cloth(i, r=1.0):
    return hit("kenney_rpg:cloth%d" % (1 + i % 4), None, None, r, start=-16, end=-34, out=60)[: int(0.22 * SR)]


@sfx("whoosh_light", mix=-27, range_m=20, voices=5, pitch_var=0.1, start=-26, end=-36)
def whoosh_light():
    src = (("hkw21", 0.0, 0.2, 1.0), ("swing_high15", 0.02, 0.35, 1.1), ("hkw227", 0.0, 0.27, 1.05), ("whoosh_glove", 0.02, 0.3, 1.0), ("hkw115", 0.0, 0.2, 0.95), ("stick_swish3", 2.05, 2.3, 0.8))
    return [seg(k, a, b, r, out=50, inn=6) for k, a, b, r in src]


@sfx("whoosh_heavy", mix=-23, range_m=25, voices=4, pitch_var=0.08, start=-26, end=-36)
def whoosh_heavy():
    src = (("swing3large", 0.05, 0.5, 0.95), ("swing_low31", 0.08, 0.62, 1.05), ("whoosh_cloth174", 0.08, 0.52, 0.9), ("whoosh_short6", 2.75, 3.3, 1.1))
    out = []
    for i, (k, a, b, r) in enumerate(src):
        out.append(stack((seg(k, a, b, r, out=90, inn=8), 0, -18), (cloth(i, 0.9), 0.05, -28)))
    return out


@sfx("punch_light", mix=-18.5, range_m=30, voices=6, pitch_var=0.1)
def punch_light():
    src = (("punch_light78", 0.035, 0.2, 1.0, 0.03), ("hk21_2", 0.07, 0.25, 0.95, 2.8), ("punch_body3", 0.0, 0.18, 1.1, 5.5), ("lb_punch48", 0.19, 0.42, 1.25, 8.2), ("punch_grit5", 0.0, 0.2, 1.05, 10.9), ("lettuce16", 0.05, 0.22, 0.85, 13.55), ("hk227_3", 0.12, 0.3, 0.95, 0.03))
    out = []
    for i, (k, a, b, r, skin) in enumerate(src):
        smack = hit("leather_smack", skin, skin + 0.12, 0.95, start=-10, end=-26, out=25)
        out.append(stack((hit(k, a, b, r, start=-12, end=-36, out=45), 0, -17), (smack[: int(0.06 * SR)], 0, -19), (thump(155 - 4 * i, 68, 0.12, 0.03), 0, -19), (cloth(i), 0.01, -30)))
    return out


@sfx("punch_heavy", mix=-13, lufs=-14, range_m=45, voices=4, pitch_var=0.07, limit_db=9)
def punch_heavy():
    src = (("punch_heavy6", 0.01, 0.25, 0.95, "deep_punch2", 0.0), ("hk21_3", 0.07, 0.4, 0.95, "punch_huge1", 0.01), ("fight4x", 1.13, 1.5, 1.0, "low_thud10", 0.0), ("hk115_1", 0.08, 0.4, 0.92, "punch_body3", 0.0), ("fight4x", 3.18, 3.55, 1.0, "deep_punch2", 0.0), ("hk227_1", 0.11, 0.4, 0.9, "punch_huge1", 0.01))
    knuckle = (("celery07", 0.24), ("leeks13", 0.22), ("bellpep2", 0.63), ("pepper6", 0.62), ("bellpep2", 1.02), ("bonecrack34", 0.23))
    out = []
    for i, (k, a, b, r, low, la) in enumerate(src):
        kk, ka = knuckle[i]
        smack = hit("leather_smack", (2.8, 5.5, 8.2, 10.9, 13.55, 0.03)[i], (2.8, 5.5, 8.2, 10.9, 13.55, 0.03)[i] + 0.12, 0.85, start=-10, end=-28, out=30)
        x = stack((hit(k, a, b, r, start=-12, end=-40, out=80), 0, -14), (smack[: int(0.08 * SR)], 0, -18.5), (hit(low, la, la + 0.3, 0.85, start=-12, end=-36, out=80), 0, -16), (thump(118 - 3 * i, 42, 0.28, 0.07), 0, -14),
                  (hit(kk, ka, ka + 0.09, 0.9, start=-14, end=-28, out=25), 0.002, -25), (cloth(i, 0.9), 0.02, -29))
        out.append(reverb(x, "tiny", -20)[: len(x) + int(0.06 * SR)])
    return out


@sfx("kick_leg", mix=-15, lufs=-15, range_m=40, voices=4, pitch_var=0.08, limit_db=8)
def kick_leg():
    out = []
    for i, (t, k, a, b) in enumerate(((2.8, "hk115_3", 0.08, 0.32), (5.5, "hk21_1", 0.09, 0.3), (8.2, "hk227_2", 0.12, 0.3), (10.9, "hk2_213h3", 1.52, 1.82))):
        thigh = hit("leather_smack", t, t + 0.25, 0.68, start=-10, end=-34, out=60)
        out.append(stack((thigh, 0, -15), (hit(k, a, b, 0.85, start=-12, end=-36, out=60), 0, -18), (thump(125 - 5 * i, 48, 0.22, 0.055), 0, -15), (cloth(i, 0.85), 0.0, -26)))
    return out


@sfx("headbutt", mix=-13, lufs=-14, range_m=40, voices=2, pitch_var=0.06, limit_db=8)
def headbutt():
    out = []
    for a, b, h, r in ((0.2, 0.55, 0.12, 0.8), (1.84, 2.2, 0.12, 0.72), (5.45, 5.8, 0.12, 0.86)):
        skull = hit("head_hit2", h, h + 0.25, r, start=-12, end=-34)
        x = stack((hit("headbutt_crack", a, b, 1.0, start=-10, end=-38, out=70), 0, -14), (skull, 0, -15), (hit("king_takes", 1.98, 2.12, 0.55, start=-12, end=-28), 0, -20), (thump(130, 50, 0.22, 0.055), 0, -15))
        out.append(reverb(x, "tiny", -18)[: len(x) + int(0.06 * SR)])
    return out


@sfx("block_hit", mix=-19, range_m=30, voices=5, pitch_var=0.09)
def block_hit():
    src = (("punch_block2", 0.015, 0.22, 1.0), ("hk227_2", 0.12, 0.3, 0.8), ("punch_body3", 0.0, 0.2, 0.85), ("lettuce16", 0.05, 0.22, 0.65), ("punch_block2", 0.015, 0.22, 0.85))
    out = []
    for i, (k, a, b, r) in enumerate(src):
        # forearm: no crack, all sleeve
        dull = lp(hit(k, a, b, r, start=-12, end=-36, out=50), 1900)
        out.append(stack((dull, 0, -17), (thump(175 - 6 * i, 85, 0.11, 0.027), 0, -20), (cloth(i, 0.95), 0, -22)))
    return out


@sfx("bone_break", mix=-13, lufs=-14, range_m=45, voices=3, pitch_var=0.06, limit_db=9)
def bone_break():
    """Celery, mostly. Dry crack, then the wet part, then something small still moving."""
    src = (
        (("woodbones13", 0.15, 0.62, 0.85), ("gor_fbw4", 0.18, 0.75, 0.9), ("crep_fingers", 0.5, 1.05)),
        (("celery13", 0.63, 1.1, 0.72), ("gor_bt5", 0.2, 0.75, 0.9), ("crep_knuckles", 0.0, 0.6)),
        (("bonecrack34", 0.22, 0.66, 0.78), ("sb_crunch24", 1.93, 2.3, 0.85), ("crep_fingers", 0.85, 1.35)),
        (("polysnap", 1.5, 1.75, 0.6), ("gor_b2", 0.24, 0.6, 0.85), ("crep_fingers", 0.0, 0.5)),
        (("froz_celery", 1.48, 1.8, 0.7), ("ca_snap5", 0.18, 0.62, 0.9), ("crep_knuckles", 0.05, 0.6)),
        (("leeks13", 0.11, 0.42, 0.62), ("gor_fb5", 0.08, 0.6, 0.85), ("crep_fingers", 0.5, 1.05)),
        (("crackbones", 0.86, 1.0, 0.6), ("ca_snap5", 2.48, 2.95, 0.9), ("crep_fingers", 1.15, 1.65)),
    )
    out = []
    for i, ((c, a, b, r), (w, wa, wb, wr), (g_, ga, gb)) in enumerate(src):
        crack = shape(hit(c, a, b, r, start=-14, end=-40, out=60), 4, -2)
        wet = hit(w, wa, wb, wr, start=-16, end=-42, out=120)
        grind = seg(g_, ga, gb, 0.7, out=120)
        marrow = hit(("jelly09", "borax16", "gor_w4", "gor_w14")[i % 4], None, 0.4, 0.75, end=-36)
        x = stack((crack, 0, -13), (wet, 0.012, -16), (thump(140 - 4 * i, 52, 0.2, 0.05), 0, -16), (marrow[: int(0.35 * SR)], 0.05, -21), (grind, 0.2, -30))
        out.append(reverb(x, "tiny", -17)[: len(x) + int(0.08 * SR)])
    return out


@sfx("xray_zoom", mix=-16, lufs=-16, range_m=60, voices=1, pitch_var=0.0, start=-44)
def xray_zoom():
    """0.35 s of falling in, then the world goes quiet and something creaks under load. 1.6 s."""
    suck = seg("whoosh_titan", 0.2, 1.2, 1.5, out=10)[::-1]
    suck = pad(suck, int(0.36 * SR))[: int(0.36 * SR)] * np.linspace(0.05, 1, int(0.36 * SR)) ** 1.5
    n = int(1.25 * SR)
    t = np.arange(n) / SR
    ring_ = (np.sin(2 * np.pi * 4870 * t) + 0.5 * np.sin(2 * np.pi * 6930 * t)) * np.exp(-t / 0.4)
    hum = (np.sin(2 * np.pi * 50 * t) + 0.5 * np.sin(2 * np.pi * 100 * t) + 0.3 * np.sin(2 * np.pi * 150 * t)) * np.exp(-t / 0.55)
    strain = lp(seg("celery13", 1.15, 1.6, 0.4, out=300, inn=40), 4000)
    return [fade(stack((suck, 0, -17), (thump(95, 30, 1.1, 0.32), 0.35, -15), (hum.astype(np.float32), 0.35, -20), (ring_.astype(np.float32), 0.35, -32), (strain, 0.42, -25), (seg("subdrop2", 0.0, 1.2, 1.3, out=600), 0.35, -18)), 0, 400)]


@sfx("body_fall", mix=-16, lufs=-16, range_m=45, voices=3, pitch_var=0.06, limit_db=8)
def body_fall():
    out = []
    for i, (k, a, b, r) in enumerate((("fall_wood", 0.0, 0.7, 0.95), ("fall_concrete", 0.08, 0.8, 0.95), ("body_slam8", 0.08, 0.5, 0.9), ("fall_dirt", 0.04, 0.6, 0.85))):
        boards = hit("rd_metalwood:wood_hit_0%d" % (1 + i), None, None, 0.6, start=-12, end=-34, out=100)
        x = stack((hit(k, a, b, r, start=-14, end=-44, out=150), 0, -16), (thump(92 - 3 * i, 38, 0.35, 0.085), 0, -15), (boards[: int(0.3 * SR)], 0.004, -23), (cloth(i, 0.8), 0.0, -24),
                  (thump(80, 45, 0.2, 0.05), 0.17 + 0.02 * i, -22), (cloth(i + 1, 0.9), 0.17 + 0.02 * i, -28))
        out.append(reverb(x, "room", -20)[: len(x) + int(0.12 * SR)])
    return out


# --- voices --------------------------------------------------------------------------------------------------------

def _voices(src, out=70):
    return [hp(seg(k, a, b, r, out=out, inn=4), 80) for k, a, b, r in src]


@sfx("grunt_m", mix=-22, range_m=35, voices=6, pitch_var=0.06, low=70, start=-28, end=-40)
def grunt_m():
    return _voices((("grunts_m1", 2.3, 2.58, 1.0), ("bb_grunt10", 0.0, 0.36, 1.0), ("grunts_m1", 5.5, 5.82, 1.05), ("joshua3", 0.02, 0.32, 1.0), ("grunts_m1", 12.02, 12.45, 1.0),
                    ("brit_grunts", 0.0, 0.33, 1.0), ("grunts_m1", 33.05, 33.42, 1.0), ("grunts_m1", 39.08, 39.3, 0.95), ("anime_yell19", 0.02, 0.36, 0.95)))


@sfx("grunt_f", mix=-22, range_m=35, voices=6, pitch_var=0.06, low=110, start=-28, end=-40)
def grunt_f():
    return _voices((("grunts_f3", 2.22, 2.62, 1.0), ("grunts_f3", 7.97, 8.33, 1.0), ("grunts_f3", 12.04, 12.34, 0.97), ("grunts_f3", 13.17, 13.48, 1.0), ("grunts_f3", 22.05, 22.34, 1.0),
                    ("grunts_f3", 27.7, 28.0, 0.97), ("grunts_f3", 58.2, 58.52, 1.0), ("grunts_f3", 73.94, 74.28, 1.0), ("kb_gasp4", 0.0, 0.2, 1.0)))


@sfx("pain_m", mix=-18, range_m=45, voices=4, pitch_var=0.05, low=70, start=-28, end=-42)
def pain_m():
    return _voices((("male_pain132", 0.02, 0.9, 1.0), ("shock4", 0.01, 0.52, 1.0), ("grunts_m1", 21.55, 22.25, 1.0), ("serial1", 0.01, 0.66, 1.02), ("grunts_m1", 37.3, 38.02, 1.05), ("gm_male_death9", 0.0, 0.33, 0.97),
                    ("police_gasp", 0.02, 0.28, 1.0)), 110)


@sfx("pain_f", mix=-18, range_m=45, voices=4, pitch_var=0.05, low=110, start=-28, end=-42)
def pain_f():
    return _voices((("emma_pain20", 0.01, 0.56, 1.0), ("grunts_f1", 0.43, 0.86, 1.0), ("brit_det_pain", 0.0, 0.44, 1.0), ("grunts_f1", 11.2, 11.6, 1.0), ("fem_pain2", 0.0, 1.0, 1.0), ("grunts_f1", 14.72, 15.12, 0.97),
                    ("grunts_f1", 21.88, 22.2, 1.0), ("ashley2", 0.02, 0.6, 1.0)), 110)


# --- ringside ------------------------------------------------------------------------------------------------------

def _bell(r=0.6, sec=1.9):
    """Brass bell on a plank: a counter bell slowed down to the size of a dinner plate, with a gong's body."""
    x = seg("rd_100sfx:bell_02", 0.02, 0.52, r * 0.9, out=250)
    b = seg("rd_100sfx:bell_03", 0.27, 1.75, r, out=900)
    body = hp(seg("rd_100sfx:gong_01", 0.0, 1.4, 1.35, out=600), 500)
    clapper = hit("kenney_rpg:metalLatch", None, None, 0.7, start=-12, end=-26)[: int(0.05 * SR)]
    y = stack((x, 0, -19), (b, 0, -17), (body, 0, -20), (clapper, 0, -20))
    return fade(y[: int(sec * SR)], 0, 700)


@sfx("round_bell", mix=-15, lufs=-16, range_m=80, voices=1, pitch_var=0.0, low=200)
def round_bell():
    return [reverb(_bell(), "room", -16)[: int(2.2 * SR)]]


@sfx("ko_bell", mix=-14, lufs=-15, range_m=90, voices=1, pitch_var=0.0, low=200)
def ko_bell():
    b = _bell(0.6, 1.9)
    x = mix((b, 0.0, 0), (b, 0.21, -1), (b, 0.42, 0), (b, 0.63, 1))
    return [reverb(x, "room", -16)[: int(2.9 * SR)]]


@sfx("crowd_cheer", mix=-18, range_m=90, voices=2, pitch_var=0.03, low=90, start=-34)
def crowd_cheer():
    src = (("lads_downit", 6.05, 9.4, 1.0, 1000), ("aud_cheers13", 0.35, 3.6, 1.0, 1200), ("club50", 0.4, 3.6, 1.0, 1300), ("hiphip", 7.55, 9.55, 1.0, 500))
    return [reverb(seg(k, a, b, r, out=o, inn=30), "room", -17)[: int((b - a) * SR) + int(0.2 * SR)] for k, a, b, r, o in src]


@sfx("crowd_gasp", mix=-19, range_m=90, voices=2, pitch_var=0.03, low=100, start=-36)
def crowd_gasp():
    oof = seg("pub_boo", 1.85, 3.6, 1.12, out=700, inn=50)
    boo = seg("pub_boo", 0.15, 1.7, 1.15, out=600, inn=50)
    air = [("owen_gasp17", 0.18, 0.55, 1.0), ("police_gasp", 0.0, 0.3, 1.1), ("kb_gasp4", 0.0, 0.22, 0.95), ("brit_det_pain", 0.0, 0.42, 0.95), ("owen_gasp17", 0.18, 0.55, 0.88), ("kb_gasp4", 0.0, 0.22, 0.82)]
    out = []
    for i, (bed, order) in enumerate(((oof, (0, 1, 2, 3, 4)), (boo, (4, 5, 1, 0, 2)))):
        layers = [(seg(*air[j][:3], air[j][3], out=60, inn=5), 0.02 + 0.035 * k + (0.02 if k % 2 else 0), -20 - 1.2 * k) for k, j in enumerate(order)]
        x = stack((bed, 0.10, -18), *layers)
        out.append(reverb(x, "room", -13)[: int(2.0 * SR)])
    return out


# --- bottles -------------------------------------------------------------------------------------------------------

@sfx("bottle_smash", mix=-15, lufs=-16, range_m=70, voices=4, pitch_var=0.07)
def bottle_smash():
    src = (("glass_beer", 0.14, 1.7, 1.0), ("glass_champ", 0.18, 1.2, 1.0), ("glass_bottle5", 0.0, 1.3, 0.95), ("glass_wine", 0.16, 1.4, 1.0), ("glass_messy", 0.0, 0.95, 1.0))
    return [stack((lp(seg(k, a, b, r, out=300), 13000), 0, -16), (thump(190, 85, 0.1, 0.025), 0, -21)) for k, a, b, r in src]


@sfx("bottle_throw", mix=-23.5, range_m=35, voices=4, pitch_var=0.08, start=-26, end=-36)
def bottle_throw():
    out = []
    for i, (k, a, b, r, hz) in enumerate((("swing_norm39", 0.03, 0.62, 1.0, 11), ("whoosh_rod22", 0.05, 0.7, 1.05, 13), ("swing_low31", 0.08, 0.62, 1.2, 12))):
        x = seg(k, a, b, r, out=120, inn=10)
        t = np.arange(len(x)) / SR
        # end over end, with air across the neck
        neck = bp(noise(len(x) / SR, 300 + i), 560 + 40 * i, 680 + 40 * i) * np.interp(np.arange(len(x)), [0, len(x) * 0.3, len(x)], [0, 1, 0])
        spin = 0.55 + 0.45 * np.sin(2 * np.pi * hz * t)
        out.append(stack((x * spin, 0, -18), (neck.astype(np.float32) * spin, 0, -23)))
    return out


@sfx("bottle_hit", mix=-15, lufs=-15, range_m=60, voices=2, pitch_var=0.05, limit_db=8)
def bottle_hit():
    out = []
    for k, a, b, h in (("glass_champ", 0.18, 1.1, 0.8), ("glass_beer", 0.14, 1.2, 0.72), ("bz_glass2", 0.0, 0.9, 0.86)):
        bonk = hit("beer_knock", 0.0, 0.18, 0.9, start=-12, end=-30)
        x = stack((hit("head_hit2", 0.12, 0.37, h, start=-12, end=-34), 0, -15), (bonk, 0, -20), (lp(seg(k, a, b, 1.05, out=300), 12000), 0.008, -16), (thump(140, 58, 0.18, 0.045), 0, -16))
        out.append(x)
    return out


@sfx("heartbeat_loop", mix=-18, lufs=-22, loop=True, range_m=60, voices=1, pitch_var=0.0, low=24)
def heartbeat_loop():
    """Two beats, 0.84 s apart; one loop is 1.68 s."""
    period = 0.84
    n = int(round(2 * period * SR))
    y = np.zeros(n, np.float32)
    for i in range(2):
        beat = stack((thump(74, 40, 0.24, 0.055), 0, -16), (lp(seg("heart_throb", 0.0, 0.3, 1.15, out=120), 420), 0, -17), (thump(66, 36, 0.24, 0.06), 0.27, -19), (lp(seg("heart_throb", 0.36, 0.7, 1.15, out=150), 380), 0.27, -20),
                     (bp(noise(0.05, 310 + i), 120, 700) * np.exp(-np.arange(int(0.05 * SR)) / SR / 0.012), 0, -30))
        k = (int(i * period * SR) + np.arange(len(beat))) % n
        np.add.at(y, k, beat * (1.0 if i == 0 else 0.93))
    return [y]
