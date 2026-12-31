"""Release 0.3, the fight in the back room: fists, bones, a concrete floor, glass, and a dented bell.

What the code asks for is sorted by what gets hit. Everything here is flesh, celery, leather and one boot; nothing is a film
punch on its own. A break is made to lie on top of the hit that caused it, so it has no smack of its own."""
import numpy as np

import dsp
from sfxlib import *  # noqa: F401,F403
from sfxlib import hit, noloop, seg, sfx, stack, tilt


def firm(x, want=18.5):
    """A crack of 5 ms reads much quieter than its peak. Press it until the peak is no more than `want` dB above the loudness."""
    x = np.asarray(x, dtype=np.float32)
    for _ in range(14):
        if dsp.peak_db(x) - loud(x) <= want:
            break
        x = sat(x, 3.0)
    return x


def dry(x, wet=-19, kind="tiny", more=0.07):
    """Four walls and a low ceiling, close by."""
    return reverb(x, kind, wet)[: len(x) + int(more * SR)]


def sleeve(i, r=1.0, sec=0.24):
    k, a, b = (("f_cloth61", 0.90, 1.20), ("kenney_rpg:cloth1", None, None), ("f_cloth61", 4.00, 4.30), ("kenney_rpg:cloth3", None, None), ("f_softshell", 3.60, 3.95), ("f_cloth61", 7.40, 7.75), ("kenney_rpg:cloth2", None, None), ("f_shake_cloth", 0.13, 0.5))[i % 8]
    return hit(k, a, b, r, start=-14, end=-32, out=70)[: int(sec * SR)]


def skin(i, r=1.0, out=30, end=-26):
    """Skin on skin, eight kinds of it."""
    k, a, b, q = (("leather_smack", 2.8, 2.95, 0.95), ("face_slap4", 0.0, 0.12, 0.9), ("leather_smack", 8.2, 8.35, 0.82), ("lettuce16", 0.05, 0.22, 1.05), ("leather_smack", 13.55, 13.7, 1.08),
                  ("leather_smack", 5.5, 5.65, 0.9), ("g_flesh_axe", 2.63, 2.80, 1.0), ("leather_smack", 10.9, 11.05, 0.78))[i % 8]
    return hit(k, a, b, q * r, start=-10, end=end, out=out)


def knuckle(i, r=1.0):
    """Bone under very little skin."""
    k, a, b, q = (("head_hit2", 0.12, 0.21, 0.9), ("king_takes", 1.98, 2.12, 0.6), ("f_fist_door", 1.46, 1.60, 1.5), ("bat_head", 2.485, 2.56, 0.9), ("f_mug_wood", 0.07, 0.2, 1.1), ("f_fist_door", 2.13, 2.27, 1.7), ("head_hit2", 0.20, 0.27, 1.15))[i % 7]
    return hit(k, a, b, q * r, start=-10, end=-26, out=25)


# --- hits -----------------------------------------------------------------------------------------------------------

@sfx("punch_light", mix=-18.5, range_m=30, voices=6, pitch_var=0.1)
def punch_light():
    """A jab. Eight different ones, from a flat smack to a dull push."""
    out = []
    for i, (k, a, b, r, s, sl, f, fl, tl) in enumerate((
            ("punch_light78", 0.035, 0.2, 1.0, 0, -19, 155, -19, 1.5), ("hk21_2", 0.07, 0.25, 0.92, 5, -22, 140, -18, -1), ("punch_body3", 0.0, 0.18, 1.12, 2, -25, 120, -17, -4), ("lb_punch48", 0.19, 0.42, 1.3, 3, -17.5, 175, -23, 5),
            ("punch_grit5", 0.0, 0.2, 1.08, 1, -17, 190, -23, 4), ("g_keeper", 0.0, 0.14, 1.5, 4, -19, 170, -21, 0), ("fight4x", 2.335, 2.56, 1.4, 7, -26, 105, -16.5, -6), ("g_flesh_axe", 7.47, 7.66, 1.25, 6, -21, 180, -20, 1))):
        x = stack((hit(k, a, b, r, start=-12, end=-34, out=45), 0, -17), (skin(s)[: int(0.07 * SR)], 0, sl), (thump(f, 0.44 * f, 0.12, 0.028), 0, fl), (sleeve(i), 0.008, -29))
        out.append(firm(tilt(x, tl)))
    return out


@sfx("punch_heavy", mix=-13, lufs=-14, range_m=45, voices=4, pitch_var=0.07, limit_db=9)
def punch_heavy():
    """The one you hold the button for."""
    out = []
    for i, (k, a, b, r, low, la, lr, s, kn, f, tl) in enumerate((
            ("punch_heavy6", 0.01, 0.25, 0.95, "deep_punch2", 0.0, 0.85, 0, 0, 118, 0), ("hk21_3", 0.07, 0.4, 0.92, "punch_huge1", 0.01, 0.85, 5, 2, 104, -2), ("fight4x", 1.22, 1.6, 1.0, "low_thud10", 0.0, 0.8, 2, 3, 95, 1.5),
            ("g_flesh_axe", 4.955, 5.4, 0.92, "body_slam8", 0.17, 1.0, 6, 4, 110, 2.5), ("fight4x", 3.25, 3.65, 0.95, "deep_punch2", 0.0, 0.7, 7, 1, 88, -3), ("hk2_213h2", 1.18, 1.55, 0.9, "punch_body3", 0.0, 0.8, 1, 5, 125, 3), ("hk2_12h1", 0.77, 1.15, 0.66, "low_thud10", 0.0, 0.75, 7, 1, 84, -5))):
        x = stack((hit(k, a, b, r, start=-12, end=-40, out=90), 0, -14), (skin(s, 0.9, 40)[: int(0.09 * SR)], 0, -17), (hit(low, la, la + 0.3, lr, start=-12, end=-36, out=80), 0, -17), (thump(f, 0.37 * f, 0.30, 0.075), 0, -16.5), (knuckle(kn), 0.001, -24), (sleeve(i, 0.9), 0.02, -28))
        out.append(dry(firm(tilt(x, tl), 19)))
    return out


@sfx("punch_jaw", mix=-13, lufs=-14, range_m=45, voices=3, pitch_var=0.06, limit_db=9)
def punch_jaw():
    """A fist, a chin, and the teeth meeting without being asked."""
    out = []
    for i, (k, a, b, r, s, t, ta, tr, f) in enumerate((("hk2_213h2", 2.42, 2.75, 1.0, 1, "f_dice_wood2", 0.05, 1.0, 132), ("punch_heavy6", 0.01, 0.22, 1.12, 4, "king_takes", 1.98, 1.25, 120), ("lettuce16", 0.05, 0.3, 0.72, 7, "f_dice_board", 0.195, 0.9, 98), ("hk2_11h4", 0.12, 0.42, 0.95, 6, "f_dice_wood2", 0.185, 0.8, 112))):
        teeth = hit(t, ta, ta + 0.09, tr, start=-12, end=-28, out=20)
        x = stack((hit(k, a, b, r, start=-12, end=-36, out=70), 0, -15), (skin(s, 1.0, 35), 0, -17), (hit("head_hit2", 0.12, 0.30, (0.72, 0.88, 0.52, 0.76)[i], start=-10, end=-30, out=60), 0, (-17.5, -15.5, -19, -17)[i]), (bell(teeth, 2800, 4), 0.006 + 0.002 * i, -20), (thump(f, 46, 0.2, 0.05), 0, -15.5),
                  (hit("crep_flex", 0.80, 0.90, 0.7, start=-14, out=20), 0.012, -25), (seg("borax05", 0.0, 0.25, 1.1, out=120), 0.02, -31))
        out.append(dry(firm(x, 19)))
    return out


@sfx("punch_ribs", mix=-13.5, lufs=-14.5, range_m=45, voices=3, pitch_var=0.06, limit_db=9, low=24)
def punch_ribs():
    """Into the body: no smack to speak of, all depth, and the air that was in there."""
    out = []
    for i, (k, a, b, r, f, l) in enumerate((("punch_body3", 0.0, 0.25, 0.82, 96, "deep_punch2"), ("fight4x", 0.30, 0.62, 0.9, 88, "low_thud10"), ("g_flesh_axe", 9.84, 10.1, 0.85, 104, "body_slam8"), ("punchbag", 14.15, 14.5, 0.9, 92, "punch_huge1"), ("hk2_12h1", 0.77, 1.1, 0.72, 84, "deep_punch2"))):
        n = int(0.20 * SR)
        air = bp(noise(0.20, 610 + i), 350 + 60 * i, 2100) * np.sin(np.linspace(0, np.pi, n)) ** 1.3
        x = stack((lp(hit(k, a, b, r, start=-12, end=-38, out=100), 2600), 0, -14.5), (hit(l, 0.0 if l != "body_slam8" else 0.17, 0.4, (0.8, 0.75, 0.9, 0.8, 0.65)[i], start=-12, end=-36, out=90), 0, -16), (thump(f, 36, 0.36, 0.09), 0, -13.5), (lp(skin(i + 2), 2400), 0, -23),
                  (hit("g_celery_jse", (1.10, 5.36, 14.54, 17.80, 11.65)[i], (1.24, 5.5, 14.68, 17.9, 11.8)[i], 0.5, start=-14, out=40), 0.006, -29), (air.astype(np.float32), 0.035, -31), (sleeve(i + 1, 0.85), 0.0, -25))
        out.append(dry(firm(bell(x, 160, 2.5), 18), -21))
    return out


@sfx("punch_nose", mix=-14, lufs=-14.5, range_m=45, voices=3, pitch_var=0.06, limit_db=9)
def punch_nose():
    """Flat, bright, and then wet."""
    out = []
    for i, (s, ga, gb, w, wa, wb, f) in enumerate(((1, 0.42, 0.60, "punch_spurt", 0.02, 0.5, 170), (6, 0.70, 0.86, "gor_w14", 0.0, 0.5, 150), (3, 1.15, 1.30, "borax16", 0.0, 0.5, 185), (4, 0.86, 1.02, "gor_fg104", 0.05, 0.6, 160))):
        k, a, b, r = (("hk21_1", 0.09, 0.3, 1.1), ("punch_grit5", 0.0, 0.2, 0.95), ("lettuce16", 0.05, 0.25, 0.8), ("hk227_3", 0.12, 0.3, 1.0))[i]
        x = stack((skin(s, 0.95, 40), 0, -15.5), (hit(k, a, b, r, start=-12, end=-34, out=60), 0, -17), (hit("g_gristle", ga, gb, 0.72, start=-12, end=-34, out=50), 0.004, -19), (seg(w, wa, wb, 0.95, out=220, inn=6), 0.022, -21), (thump(f, 62, 0.13, 0.032), 0, -18), (hit("crep_fingers", 0.15, 0.24, 0.7, start=-14, out=20), 0.008, -26))
        out.append(dry(firm(x, 18.5)))
    return out


@sfx("block_hit", mix=-19, range_m=30, voices=5, pitch_var=0.09)
def block_hit():
    """It landed on a sleeve with a forearm in it. No crack, no skin."""
    out = []
    for i, (k, a, b, r, cut, f, q, ql) in enumerate((("punch_block2", 0.015, 0.22, 1.0, 1900, 175, 0, -21), ("hk227_2", 0.12, 0.3, 0.78, 1500, 128, 2, -23), ("punchbag", 9.27, 9.5, 1.15, 2600, 150, 4, -19), ("g_keeper", 0.0, 0.2, 1.05, 1100, 118, 5, -20), ("lettuce16", 0.05, 0.22, 0.6, 2300, 200, 7, -22), ("body_slam8", 0.17, 0.4, 1.35, 1300, 140, 1, -20))):
        x = stack((lp(hit(k, a, b, r, start=-12, end=-36, out=50), cut), 0, -17), (thump(f, 0.5 * f, 0.11, 0.027), 0, -19), (sleeve(q, (0.95, 0.8, 1.1, 0.85, 1.2, 1.0)[i], 0.2), 0, ql))
        out.append(firm(x, 18))
    return out


@sfx("block_arms", mix=-17.5, range_m=32, voices=5, pitch_var=0.08)
def block_arms():
    """Both forearms up, bare: it slaps, and there is bone right behind it."""
    out = []
    for i, (s, kn, kr, f, tl) in enumerate(((0, 2, 0.9, 165, -1), (3, 0, 0.62, 140, 3), (7, 5, 0.7, 215, -5), (6, 3, 1.0, 150, 4), (2, 4, 0.95, 112, 0))):
        flap = lp(hit("g_backslap", (0.125, 0.455, 0.33, 0.195, 0.39)[i], (0.19, 0.52, 0.39, 0.26, 0.45)[i], 0.5, start=-12, out=40), 3800)
        x = stack((lp(skin(s, 0.9, 45), 4200), 0, -17), (lp(knuckle(kn, kr), 3200), 0, -18), (flap, 0.002, (-24, -20, -30, -22, -26)[i]), (thump(f, 0.45 * f, (0.13, 0.10, 0.12, 0.13, 0.19)[i], (0.03, 0.022, 0.028, 0.03, 0.045)[i]), 0, (-18, -21, -18, -19, -16)[i]), (sleeve(i + 3, 1.0, 0.15), 0.01, -30))
        out.append(firm(tilt(x, tl), 18.5))
    return out


@sfx("parry_clang", mix=-15, lufs=-16, range_m=50, voices=3, pitch_var=0.05, limit_db=8)
def parry_clang():
    """You took it exactly right: the arm goes past, and something steel says so. Rings for half a second."""
    out = []
    for i, (k, a, b, r, k2, a2, b2, r2) in enumerate((("g_smithy", 0.33, 0.88, 0.62, "t_pipe_hit", 0.0, 0.36, 0.95), ("t_pipe_hit", 0.0, 0.36, 0.72, "g_smithy", 1.37, 2.0, 0.55), ("g_smithy", 0.88, 1.36, 0.5, "g_cowbell", 7.72, 8.0, 1.12), ("g_cowbell", 23.88, 24.2, 0.92, "g_smithy", 0.33, 0.88, 0.8))):
        x1, x2 = hit(k, a, b, r, start=-10, end=-44, out=260), hit(k2, a2, b2, r2, start=-10, end=-40, out=200)
        ring_ = bell_tone(1240 * (1, 0.86, 1.13, 0.94)[i], 0.75, ((1, 1.0, 1.0), (1.007, 0.8, 0.9), (2.32, 0.5, 0.55), (3.91, 0.3, 0.35), (5.4, 0.18, 0.2)), 0.16, 70 + i)
        x = stack((x1, 0, -16), (x2, 0.002, -20), (ring_, 0.001, -22), (skin(i + 1, 1.0, 25), 0, -20), (thump(190, 90, 0.09, 0.022), 0, -21), (hit("hkw21", 0.0, 0.2, 1.3, start=-20, out=60), 0.02, -31))
        out.append(reverb(firm(bell(x, 3300, -3, 0.8), 18), "room", -20)[: int(0.75 * SR)])
    return out


@sfx("headbutt", mix=-12.5, lufs=-14, range_m=40, voices=2, pitch_var=0.06, limit_db=9)
def headbutt():
    """Two skulls. It is a surprisingly wooden sound."""
    out = []
    for i, (a, b, r, h, ha, k, f, tl) in enumerate(((0.2, 0.55, 0.95, 0.80, 0.12, "king_takes", 130, 0), (1.84, 2.2, 0.85, 0.62, 0.12, "f_mug_wood", 112, -2), (3.70, 4.05, 1.0, 0.92, 0.19, "bat_head", 142, 2), (5.44, 5.8, 0.78, 0.70, 0.12, "f_fist_door", 98, -3), (0.2, 0.5, 1.12, 1.02, 0.19, "f_mug_wood", 155, 3))):
        wood = hit(k, {"king_takes": 1.98, "f_mug_wood": 8.29, "bat_head": 6.66, "f_fist_door": 2.47}[k], {"king_takes": 2.12, "f_mug_wood": 8.42, "bat_head": 6.78, "f_fist_door": 2.62}[k], (0.55, 0.7, 0.62, 0.9, 0.95)[i], start=-12, end=-28, out=35)
        x = stack((hit("headbutt_crack", a, b, r, start=-10, end=-38, out=80), 0, -14.5), (hit("head_hit2", ha, ha + 0.22, h, start=-12, end=-34, out=70), 0, -15), (wood, 0, -18.5), (thump(f, 46, 0.24, 0.06), 0, -15), (skin(i + 5, 0.9, 30), 0, -22))
        out.append(dry(firm(tilt(x, tl), 19), -18))
    return out


@sfx("kick_leg", mix=-15, lufs=-15, range_m=40, voices=4, pitch_var=0.08, limit_db=8)
def kick_leg():
    """A boot into a thigh: a slab of meat in denim."""
    out = []
    for i, (s, k, a, b, r, f, tl) in enumerate(((0, "hk115_3", 0.08, 0.32, 0.85, 125, 0), (5, "g_flesh_axe", 7.47, 7.75, 0.8, 108, 2), (2, "punchbag", 3.82, 4.05, 0.7, 118, -2), (7, "hk2_213h3", 1.52, 1.82, 0.85, 96, -3), (3, "hk227_2", 0.12, 0.3, 0.7, 135, 1))):
        thigh = hit("leather_smack", (2.8, 5.5, 8.2, 10.9, 13.55)[i], (3.05, 5.75, 8.45, 11.15, 13.8)[i], (0.68, 0.6, 0.75, 0.55, 0.64)[i], start=-10, end=-34, out=70)
        boot = lp(hit("g_boot_conc", (2.62, 10.09, 25.14, 27.13, 0.61)[i], (2.72, 10.2, 25.26, 27.25, 0.72)[i], 0.8, start=-12, out=30), 1800)
        x = stack((thigh, 0, -15), (hit(k, a, b, r, start=-12, end=-36, out=70), 0, -17), (boot, 0, -20), (thump(f, 0.38 * f, 0.24, 0.06), 0, -15), (sleeve(i + 2, 0.8), 0.0, -25))
        out.append(firm(tilt(x, tl), 18.5))
    return out


@sfx("kick_shin", mix=-14.5, lufs=-15, range_m=40, voices=4, pitch_var=0.07, limit_db=9)
def kick_shin():
    """A boot against a shin. Hard on both ends; everybody in the room feels it."""
    out = []
    for i, (kn, kr, w, wa, wb, wr, f) in enumerate(((3, 0.85, "f_mug_wood", 11.20, 11.36, 1.0, 150), (2, 0.75, "bat_head", 9.35, 9.47, 0.95, 128), (0, 0.7, "f_fist_door", 1.46, 1.62, 1.1, 165), (5, 0.8, "t_pipe_hit", 0.0, 0.12, 0.42, 140), (4, 0.65, "headbutt_crack", 1.84, 2.0, 1.25, 175))):
        x = stack((lp(knuckle(kn, kr), 5200), 0, -16), (lp(hit(w, wa, wb, wr, start=-10, end=-30, out=45), (4200, 5000, 3600, 2600, 5000)[i]), 0, -17), (skin(i + 4, 0.8, 35), 0, -20), (thump(f, 0.4 * f, 0.15, 0.036), 0, -16.5),
                  (hit("crep_knuckles", (0.10, 0.24, 0.52, 0.10, 0.24)[i], (0.17, 0.31, 0.6, 0.17, 0.31)[i], 0.8, start=-14, out=15), 0.008, -27), (sleeve(i, 0.95, 0.18), 0.0, -26))
        out.append(dry(firm(x, 18.5), -21))
    return out


# --- what gives way ----------------------------------------------------------------------------------------------------

def _crack(parts, wet, thud, room=-17, sec=0.9, want=19.0):
    """parts: (key, from, to, speed, when, loudness, low-pass) dry things that snap. wet: the same for what is around them. thud: (from Hz, to Hz, seconds, decay, loudness)."""
    L = [(shape(lp(hit(k, a, b, r, start=-14, end=-42, out=60), c), 3, -2), t, l) for k, a, b, r, t, l, c in parts]
    L += [(lp(seg(k, a, b, r, out=140, inn=3), c), t, l) for k, a, b, r, t, l, c in wet]
    f0, f1, n, d, l = thud
    x = stack(*L, (thump(f0, f1, n, d), 0, l))
    return dry(firm(x, want), room, "tiny", 0.08)[: int(sec * SR)]


@sfx("bone_break_nose", mix=-15, lufs=-15, range_m=40, voices=2, pitch_var=0.05, limit_db=9)
def bone_break_nose():
    """Small, crunchy, and immediately runny."""
    g_ = "g_gristle"
    return [
        _crack(((g_, 0.42, 0.62, 0.66, 0, -15, 9000), ("crep_fingers", 0.15, 0.24, 0.62, 0.003, -18, 7000)), (("punch_spurt", 0.02, 0.5, 0.9, 0.05, -22, 8000), ("crep_fingers", 0.5, 0.95, 0.7, 0.16, -31, 6000)), (165, 80, 0.09, 0.022, -21), sec=0.55),
        _crack(((g_, 0.70, 1.02, 0.7, 0, -15, 9000), ("crep_flex", 0.29, 0.36, 0.6, 0.0, -19, 7000), ("crep_flex", 0.80, 0.88, 0.8, 0.055, -22, 6000)), (("gor_w14", 0.0, 0.5, 0.95, 0.04, -23, 8000),), (180, 85, 0.09, 0.022, -21), sec=0.6),
        _crack((("pepper6", 0.63, 0.75, 0.78, 0, -16, 9000), (g_, 1.15, 1.40, 0.62, 0.012, -17, 9000)), (("borax16", 0.0, 0.5, 1.0, 0.05, -23, 8000), ("crep_knuckles", 0.10, 0.4, 0.8, 0.17, -31, 6000)), (150, 72, 0.10, 0.025, -21), sec=0.6),
        _crack((("bellpep2", 1.04, 1.16, 0.85, 0, -16, 9000), (g_, 0.86, 1.10, 0.8, 0.004, -16, 9000), ("crep_fingers", 0.87, 0.94, 0.7, 0.07, -23, 6000)), (("gor_w4", 0.0, 0.45, 1.05, 0.03, -23, 8000),), (170, 78, 0.09, 0.022, -21), sec=0.55)]


@sfx("bone_break_jaw", mix=-13.5, lufs=-14.5, range_m=45, voices=2, pitch_var=0.05, limit_db=9)
def bone_break_jaw():
    """A joint that comes out, a crack that goes in, and a tooth or two finding somewhere else to be."""
    return [
        _crack((("crep_flex", 0.80, 0.90, 0.52, 0, -16, 5000), ("bonecrack18", 0.21, 0.29, 0.62, 0.028, -14, 8000), ("f_dice_wood2", 0.05, 0.14, 0.95, 0.036, -21, 9000), ("f_dice_board", 0.59, 0.68, 1.1, 0.15, -29, 9000)), (("gor_bt5", 0.2, 0.6, 0.9, 0.05, -22, 7000), ("crep_fingers", 0.5, 1.05, 0.6, 0.22, -31, 5000)), (150, 60, 0.14, 0.035, -17), sec=0.85),
        _crack((("polysnap", 0.47, 0.56, 0.42, 0, -15, 7000), ("crep_knuckles", 0.10, 0.17, 0.55, 0.0, -18, 5000), ("g_celery_jse", 17.80, 17.95, 0.6, 0.030, -16, 8000), ("king_takes", 1.98, 2.1, 1.3, 0.045, -23, 9000)), (("gor_b2", 0.24, 0.6, 0.9, 0.05, -22, 7000), ("crep_knuckles", 0.24, 0.62, 0.65, 0.24, -31, 5000)), (135, 55, 0.15, 0.038, -17), sec=0.85),
        _crack((("bellpep2", 0.76, 0.86, 0.6, 0, -16, 6000), ("bonecrack34", 0.50, 0.60, 0.62, 0.02, -14, 8000), ("f_dice_board", 0.02, 0.1, 1.0, 0.032, -22, 9000), ("f_dice_wood2", 0.185, 0.27, 1.15, 0.19, -30, 9000)), (("jelly09", 0.0, 0.4, 0.8, 0.05, -23, 7000), ("crep_fingers", 1.15, 1.7, 0.6, 0.2, -31, 5000)), (160, 64, 0.14, 0.035, -17), sec=0.85),
        _crack((("pepper6", 0.63, 0.75, 0.55, 0, -16, 6000), ("crackbones", 12.09, 12.2, 0.55, 0.024, -14, 7000), ("f_dice_wood2", 0.05, 0.14, 0.75, 0.04, -21, 9000)), (("ca_snap5", 2.62, 3.0, 0.8, 0.04, -24, 7000), ("crep_flex", 0.0, 0.45, 0.6, 0.2, -31, 5000)), (142, 58, 0.15, 0.036, -17), sec=0.85)]


@sfx("bone_break_ribs", mix=-13.5, lufs=-14.5, range_m=45, voices=2, pitch_var=0.05, limit_db=9, low=26)
def bone_break_ribs():
    """Never just one. Three or four small ones in a row, inside a barrel."""
    c = "g_celery_jse"
    out = [
        _crack(((c, 1.10, 1.45, 0.62, 0, -14, 5200), ("leeks13", 0.22, 0.42, 0.7, 0.10, -18, 5000)), (("gor_fb5", 0.08, 0.6, 0.8, 0.08, -23, 4000),), (104, 42, 0.26, 0.065, -15), sec=0.95),
        _crack((("woodbones13", 0.31, 0.66, 0.72, 0, -14, 5200), (c, 5.36, 5.5, 0.6, 0.17, -18, 5000)), (("gor_bt5", 0.2, 0.75, 0.8, 0.07, -23, 4000), ("crep_fingers", 0.5, 1.05, 0.55, 0.3, -30, 4000)), (96, 40, 0.27, 0.068, -15), sec=1.0),
        _crack((("leeks13", 0.15, 0.45, 0.62, 0, -14, 5200), (c, 15.10, 15.25, 0.7, 0.21, -17, 5000)), (("gor_fbw4", 0.18, 0.7, 0.8, 0.08, -23, 4000),), (110, 44, 0.25, 0.062, -15), sec=0.95),
        _crack(((c, 14.545, 14.95, 0.8, 0, -15, 5200), (c, 15.10, 15.28, 0.62, 0.05, -15, 5200)), (("sb_crunch24", 1.93, 2.3, 0.8, 0.12, -23, 4000), ("crep_knuckles", 0.0, 0.6, 0.6, 0.32, -30, 4000)), (100, 41, 0.27, 0.066, -15), sec=1.0)]
    return [bell(x, 210, 3, 1.2) for x in out]


@sfx("bone_break_arm", mix=-12.5, lufs=-14, range_m=50, voices=2, pitch_var=0.05, limit_db=9)
def bone_break_arm():
    """One clean, dry snap, like a branch in winter. Then the two ends touch."""
    return [
        _crack((("bonecrack34", 0.50, 0.66, 0.62, 0, -13, 8500), ("g_celery_jse", 8.62, 8.75, 0.45, 0.0, -17, 6000)), (("gor_bt5", 0.2, 0.6, 0.85, 0.06, -23, 6000), ("crep_fingers", 0.5, 1.05, 0.62, 0.24, -30, 5000)), (138, 50, 0.18, 0.045, -16)),
        _crack((("leeks13", 0.29, 0.45, 0.56, 0, -13, 8500), ("froz_celery", 1.56, 1.66, 0.5, 0.001, -17, 6500)), (("sb_crunch24", 1.93, 2.3, 0.85, 0.07, -24, 6000), ("crep_knuckles", 0.0, 0.6, 0.62, 0.25, -30, 5000)), (128, 48, 0.19, 0.047, -16)),
        _crack((("g_celery_jse", 1.17, 1.33, 0.5, 0, -13, 8500), ("crackbones", 0.88, 0.98, 0.5, 0.004, -17, 6000)), (("gor_b2", 0.24, 0.6, 0.85, 0.06, -23, 6000), ("crep_fingers", 1.15, 1.65, 0.62, 0.22, -30, 5000)), (145, 52, 0.17, 0.043, -16)),
        _crack((("froz_celery", 1.56, 1.72, 0.6, 0, -13, 8500), ("wood_crack", 0.0, 0.2, 0.8, 0.0, -18, 5000)), (("ca_snap5", 0.18, 0.62, 0.85, 0.06, -24, 6000), ("crep_flex", 0.0, 0.45, 0.62, 0.24, -30, 5000)), (133, 49, 0.18, 0.045, -16))]


@sfx("bone_break_leg", mix=-11.5, lufs=-13.5, range_m=60, voices=2, pitch_var=0.05, limit_db=10, low=24)
def bone_break_leg():
    """The thickest one there is. Low, slow, and it takes its time."""
    return [
        _crack((("bonecrack34", 0.50, 0.70, 0.40, 0, -13, 6500), ("wood_crack", 0.0, 0.3, 0.55, 0.0, -15, 4500), ("g_celery_jse", 15.10, 15.3, 0.45, 0.07, -16, 5500)), (("gor_fbw4", 0.18, 0.75, 0.75, 0.10, -21, 5000), ("wood_break_small", 0.85, 1.4, 0.62, 0.16, -27, 3500), ("crep_fingers", 0.5, 1.05, 0.5, 0.36, -29, 4000)), (92, 33, 0.38, 0.095, -13), -16, 1.25, 19),
        _crack((("leeks13", 0.28, 0.48, 0.38, 0, -13, 6500), ("wood_crack", 0.0, 0.3, 0.62, 0.045, -16, 4500)), (("gor_fb5", 0.08, 0.6, 0.72, 0.09, -21, 5000), ("wood_break_small", 6.35, 6.9, 0.6, 0.14, -27, 3500), ("crep_knuckles", 0.0, 0.6, 0.5, 0.38, -29, 4000)), (86, 32, 0.40, 0.10, -13), -16, 1.25, 19),
        _crack((("froz_celery", 1.56, 1.75, 0.40, 0, -13, 6500), ("crackbones", 12.09, 12.25, 0.40, 0.03, -15, 5000), ("wood_crack", 0.0, 0.3, 0.5, 0.0, -17, 4000)), (("gor_bt5", 0.2, 0.75, 0.72, 0.10, -21, 5000), ("crep_fingers", 1.15, 1.7, 0.5, 0.34, -29, 4000)), (98, 35, 0.37, 0.092, -13), -16, 1.25, 19),
        _crack((("g_celery_jse", 1.10, 1.45, 0.42, 0, -13, 6500), ("wood_crack", 0.0, 0.3, 0.7, 0.10, -16, 4500)), (("sm_disem", 0.1, 0.6, 0.8, 0.12, -23, 5000), ("wood_break_small", 0.85, 1.4, 0.5, 0.18, -27, 3500), ("crep_flex", 0.0, 0.45, 0.5, 0.40, -29, 4000)), (90, 33, 0.39, 0.097, -13), -16, 1.25, 19)]


@sfx("bone_break_skull", mix=-11.5, lufs=-13.5, range_m=60, voices=2, pitch_var=0.04, limit_db=10)
def bone_break_skull():
    """A coconut, with somebody living in it."""
    return [
        _crack((("head_hit2", 0.12, 0.34, 0.52, 0, -14, 6000), ("melon", 4.47, 4.62, 0.62, 0.002, -14, 7000), ("bonecrack18", 0.29, 0.42, 0.55, 0.014, -15, 7500)), (("jelly09", 0.0, 0.5, 0.7, 0.08, -22, 6000), ("crep_fingers", 0.5, 1.05, 0.55, 0.3, -31, 4000)), (150, 46, 0.24, 0.06, -14), -15, 1.1, 19),
        _crack((("carapace3", 0.15, 0.32, 0.62, 0, -14, 6000), ("head_hit2", 0.19, 0.4, 0.58, 0.0, -14, 6000), ("g_celery_jse", 17.80, 18.0, 0.5, 0.016, -15, 7500)), (("gor_cf8", 0.1, 0.7, 0.8, 0.08, -23, 6000),), (138, 44, 0.26, 0.064, -14), -15, 1.1, 19),
        _crack((("bellpep2", 0.76, 0.92, 0.5, 0, -14, 6000), ("head_hit2", 0.12, 0.34, 0.45, 0.0, -14, 6000), ("crackbones", 12.09, 12.22, 0.48, 0.012, -15, 7500)), (("ss_juicy7", 0.05, 0.6, 0.75, 0.09, -23, 6000), ("crep_knuckles", 0.0, 0.6, 0.55, 0.32, -31, 4000)), (144, 45, 0.25, 0.062, -14), -15, 1.1, 19)]


# --- the floor, the glass, the signals ------------------------------------------------------------------------------------

@sfx("body_fall_concrete", mix=-14, lufs=-15, range_m=50, voices=4, pitch_var=0.06, limit_db=9, low=24)
def body_fall_concrete():
    """Somebody lies down without deciding to. Hip first, then a palm, an elbow, a boot."""
    out = []
    for i, (k, a, b, r, f, palm, pt, kn, kt, bt, bs) in enumerate((("fall_concrete", 0.14, 0.75, 0.92, 82, 3, 0.070, 4, 0.16, 0.27, 20.65), ("g_flesh_axe", 9.84, 10.2, 0.72, 74, 1, 0.045, 2, 0.21, 0.36, 21.14), ("body_slam8", 0.07, 0.45, 0.9, 88, 6, 0.095, 0, 0.13, 0.31, 24.13), ("punchbag", 9.27, 9.75, 0.75, 70, 0, 0.060, 5, 0.25, 0.42, 22.14), ("fight4x", 0.24, 0.62, 0.8, 78, 2, 0.110, 3, 0.19, 0.33, 29.15))):
        slab = lp(hit("g_boot_conc", (2.62, 10.09, 25.14, 27.13, 0.61)[i], (2.75, 10.25, 25.3, 27.3, 0.75)[i], 0.55, start=-12, out=50), 900)
        x = stack((hit(k, a, b, r, start=-13, end=-44, out=150), 0, -15.5), (slab, 0, -17), (thump(f, 34, 0.36, 0.09), 0, -14), (skin(palm, 0.85, 40), pt, -20.5), (lp(knuckle(kn, 0.8), 2600), kt, -24), (thump(f * 0.95, 42, 0.2, 0.05), pt + 0.07, -21),
                  (seg("g_boot_conc", bs, bs + 0.3, 0.95, out=90, inn=4), bt, -28), (sleeve(i, 0.8, 0.35), 0.0, -24), (sleeve(i + 3, 0.9, 0.35), 0.15, -28))
        out.append(reverb(firm(x, 18), "room", -20)[: len(x) + int(0.12 * SR)])
    return out


@sfx("bottle_break", mix=-13.5, lufs=-15, range_m=70, voices=3, pitch_var=0.06, limit_db=8)
def bottle_break():
    """Over the edge of the table, so that it becomes a weapon: wood, then glass, then the rest of it on the floor."""
    out = []
    for i, (k, a, b, r, sh, st, w) in enumerate((("glass_beer", 0.14, 1.0, 1.0, (4.22, 5.0), 0.34, 0.08), ("g_glass4", 0.09, 1.0, 0.85, (13.24, 13.95), 0.40, 6.06), ("glass_wine", 0.16, 1.0, 1.05, (10.85, 11.6), 0.30, 13.04), ("g_shards_large", 0.0, 0.9, 0.92, (16.17, 17.0), 0.37, 19.23))):
        wood = hit("f_mug_wood", w, w + 0.22, 0.7, start=-12, end=-34, out=60)
        glass = lp(hit(k, a, b, r, start=-12, end=-46, out=260), 12500)
        x = stack((wood, 0, -16), (thump(150, 66, 0.14, 0.035), 0, -17), (hit("beer_knock", 0.0, 0.16, 1.05, start=-12, out=40), 0, -20), (glass, 0.004, -15), (lp(seg("g_shards16", *sh, 1.0, out=250, inn=5), 11500), st, -23), (lp(seg("bz_glass4", 0.3, 1.1, 1.0, out=350, inn=30), 11000), 0.12, -26))
        out.append(reverb(firm(bell(x, 7000, -2, 0.7), 19), "room", -21)[: int(1.45 * SR)])
    return out


def _dented(f=0.60, seed=1, hard=1.0):
    """One blow with a spanner on a bell that has been dropped too often: it says "donk" first, then rings in two halves that disagree."""
    a = (7.72, 12.09, 14.23, 3.21)[seed % 4]
    donk = hit("g_cowbell", a, a + 0.5, f, start=-10, end=-46, out=250)
    steel = hit("t_pipe_hit", 0.0, 0.3, 1.12, start=-10, end=-40, out=120)
    old = seg("rd_100sfx:bell_03", 0.27, 1.75, f * 0.92, out=900)
    base = 418.0
    body = bell_tone(base, 2.4, ((1, 1.0, 1.0), (1.0125, 0.9, 0.95), (1.483, 0.6, 0.6), (1.499, 0.5, 0.55), (2.11, 0.55, 0.42), (2.137, 0.45, 0.4), (2.96, 0.35, 0.28), (4.07, 0.25, 0.2), (5.21, 0.16, 0.14)), 0.55, 80 + seed)
    n = len(body)
    buzz = np.where(np.arange(n) < 0.16 * SR, 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 86 * np.arange(n) / SR)), 1.0)          # the crack in it rattles while it is loud
    body = lp((body * (0.45 + 0.55 * buzz)).astype(np.float32), 7000)
    x = stack((donk, 0, -15), (body, 0.001, -16.5), (old, 0, -22), (steel, 0, -21 + 2 * hard), (hit("socket5", 2.80, 2.9, 0.8, start=-12, out=20), 0.012, -29))
    return bell(x, 3000, -2.5, 0.8)


@sfx("brawl_bell_go", mix=-13, lufs=-15, range_m=90, voices=1, pitch_var=0.0, low=120, limit_db=8)
def brawl_bell_go():
    """Once: begin."""
    return [fade(reverb(firm(_dented(0.60, 0), 18), "room", -16)[: int(2.0 * SR)], 0, 700)]


@sfx("brawl_bell_over", mix=-12.5, lufs=-15, range_m=90, voices=1, pitch_var=0.0, low=120, limit_db=8)
def brawl_bell_over():
    """Three times: that is enough. Whoever does it is in no hurry."""
    x = mix((firm(_dented(0.60, 0), 18), 0.0, 0), (firm(_dented(0.605, 1), 18), 0.46, -0.6), (firm(_dented(0.595, 2, 1.4), 18), 0.95, 0.8))
    return [fade(reverb(x, "room", -16)[: int(3.1 * SR)], 0, 900)]


# --- eight people who should be working ------------------------------------------------------------------------------------

def shout(k, a, b, semis=0.0, longer=1.0, inn=20, out=180, cut=0):
    """One group of people shouting once. Another pitch makes other people of them: throat and all."""
    x = load(k, a, b)
    if semis or longer != 1.0:
        x = stretch(x, longer, semi(semis), "formant=shifted:transients=smooth:pitchq=quality")
    return fade(lp(x, cut) if cut else x, inn, out)


def _room(x, more=0.3, wet=-13):
    """The same bare walls for everybody, so that three recordings from three places stand in one."""
    return reverb(bell(hp(x, 110), 420, 1.5, 0.8), "room", wet)[: len(x) + int(more * SR)]


def claps(times, seed, sec=2.5, lu=-20):
    """Single hands, not applause."""
    r = np.random.default_rng(seed)
    src = (2.05, 3.515, 5.487, 7.619, 2.779, 4.655)
    L = [(hit("g_clap20", src[(seed + i) % 6], src[(seed + i) % 6] + 0.12, float(r.uniform(0.82, 1.12)), start=-14, out=50), t + float(r.uniform(-0.012, 0.012)) + 0.02, lu + float(r.uniform(-3, 1))) for i, t in enumerate(times)]
    return stack(*L)[: int(sec * SR)]


OOH = (("pub_boo", 0.50, 1.76), ("pub_boo", 4.83, 5.45), ("pub_boo", 1.93, 3.02), ("pub_boo", 3.06, 4.14))


@sfx("crowd_ooh", mix=-18, lufs=-16, range_m=90, voices=2, pitch_var=0.03, low=90, start=-34)
def crowd_ooh():
    """What everybody in the room says when somebody else gets hit. Three files, in the order of how much it must have hurt."""
    a = stack((shout(*OOH[1], -1.0, 1.35, 45, 260, 3200), 0.0, -18), (shout("f_laugh9", 2.18, 2.62, -2, 1.3, 40, 200), 0.05, -24), (shout(*OOH[1], 4.5, 1.2, 60, 220, 3000), 0.07, -26), (seg("breath_int", 6.72, 6.95, 0.95, out=80, inn=30), 0.0, -30))
    b = stack((shout(*OOH[0], 0, 1.0, 50, 350, 4200), 0.0, -17), (shout(*OOH[2], -2.5, 1.1, 70, 350, 3800), 0.06, -20), (shout(*OOH[0], 5, 0.92, 70, 300, 4200), 0.09, -25), (shout("f_laugh22", 0.45, 1.1, -1, 1.15, 50, 250), 0.16, -26))
    c = stack((shout(*OOH[0], 1.5, 1.12, 30, 420, 6000), 0.0, -17), (shout(*OOH[2], 0.5, 1.2, 40, 400, 6000), 0.03, -18), (shout(*OOH[1], -2.5, 1.7, 40, 400, 5000), 0.08, -20), (shout("lads_downit", 6.44, 7.18, -2, 1.25, 40, 350, 6500), 0.05, -21), (shout(*OOH[0], 6, 1.05, 50, 350, 6000), 0.10, -24),
              (shout("hiphip", 4.55, 5.25, -3, 1.4, 60, 300), 0.12, -25), (claps((0.55, 1.18), 3, 1.8), 0.0, -29))
    return [_room(a, 0.25), _room(b, 0.3), _room(c, 0.4, -12)]


@sfx("crowd_boo", mix=-18.5, lufs=-16, range_m=90, voices=2, pitch_var=0.03, low=90, start=-34)
def crowd_boo():
    """They had money on it."""
    out = []
    for i, V in enumerate((((0, -1, 1.45, 0.0, -17), (2, -3, 1.6, 0.10, -19), (0, 3.5, 1.35, 0.16, -24)), ((2, 0, 1.7, 0.0, -17), (3, -2.5, 1.5, 0.13, -19), (1, 4, 2.2, 0.2, -25)),
                           ((3, 0.5, 1.6, 0.0, -17.5), (0, -4, 1.3, 0.06, -18.5), (2, 3, 1.4, 0.22, -23)), ((0, 1.5, 1.2, 0.0, -17), (1, -1, 2.1, 0.09, -18), (3, -4, 1.5, 0.28, -20)))):
        L = []
        for j, (o, s, l, t, lu) in enumerate(V):
            v = shout(*OOH[o], s, l, 8, 420)
            v = lp(lp(v, 1500), 2600)                                                   # lips forward: "oo" has nothing up there
            b = bp(noise(0.03, 900 + 10 * i + j), 90, 420) * np.hanning(int(0.03 * SR))        # and the lips had to open first
            L += [(v, t + 0.012, lu), (b.astype(np.float32), t, lu - 4)]
        L.append((shout(*(("f_men_cheer", 13.6, 14.8), ("hiphip", 4.5, 5.3), ("f_men_cheer", 21.5, 22.8), ("f_laugh14", 0.4, 1.4))[i], -2, 1.2, 120, 350, 2500), 0.35, -27))
        out.append(_room(stack(*L), 0.35))
    return out
