"""Car sounds. Times in the seg()/hit() calls are seconds in the source recording."""
import numpy as np

import dsp
import synth
from sfxlib import *  # noqa: F401,F403
from sfxlib import at, cached, firm, hit, noloop, seg, sfx, stack, tilt

# --- driving loops -------------------------------------------------------------------------------------------------


@cached
def _gears():
    # plastic gears of a real RC buggy at full speed, evened out and joined up
    return texture(hp(even(load("rc_crash", 1.15, 3.35), 0.2), 350), 4.0, 0.35, 3)


@sfx("motor_loop", mix=-26, loop=True, bus="engine", pitch_var=0.0, voices=12, range_m=55)
def motor_loop():
    return [stack((synth.motor_loop(), 0, -18), (_gears(), 0, -28.5))]


@sfx("motor_load_loop", mix=-27, loop=True, bus="engine", pitch_var=0.0, voices=12, range_m=55)
def motor_load_loop():
    return [stack((synth.motor_load_loop(), 0, -18), (rate(np.tile(_gears(), 1), 1.0), 0, -30))]


@sfx("tyre_gravel_loop", mix=-27, loop=True, bus="engine", pitch_var=0.0, voices=8, range_m=45)
def tyre_gravel_loop():
    crunch = texture(even(hp(load("bike_gravel", 3.6, 13.6), 180), 0.5), 6.0, 0.45, 4)
    body = texture(bp(even(load("flat_tire", 12, 18), 0.6), 60, 420), 6.0, 0.6, 5)
    return [stack((crunch, 0, -20), (body, 0, -27))]


@sfx("tyre_skid_loop", mix=-22, loop=True, bus="engine", pitch_var=0.0, voices=8, range_m=60)
def tyre_skid_loop():
    """A real car going round in circles, played half as fast again: that is about how much smaller these tyres are."""
    rubber = noloop(even(hp(rate(load("skid_circles", 102.0, 109.5), 1.45), 260, 3), 0.12), 4.0, 0.6)
    grit = texture(even(hp(load("bike_skid_gravel", 3.5, 5.0), 200), 0.12), 4.0, 0.32, 7)
    return [stack((rubber, 0, -18), (grit, 0, -27))]


@sfx("tyre_hard_loop", mix=-31, loop=True, bus="engine", pitch_var=0.0, voices=8, range_m=35)
def tyre_hard_loop():
    """Small wheels on a hard, flat floor. The recording is a car on a tyre without air, which has just this grain when it runs faster."""
    return [noloop(even(hp(rate(load("flat_tire", 11.0, 18.5), 1.3), 200), 0.4), 4.5, 0.8)]


@sfx("scrape_loop", mix=-21, loop=True, pitch_var=0.0, voices=4, range_m=55)
def scrape_loop():
    a = np.concatenate([load("metal_scrape_med", 8.25, 9.15), load("metal_scrape_med", 9.38, 9.9)])
    a = texture(even(hp(a, 160), 0.08), 4.0, 0.22, 9)
    b = texture(even(hp(load("car_scrapes", 1.75, 2.65), 200), 0.1), 4.0, 0.25, 10)
    return [stack((a, 0, -18), (b, 0, -20))]


# --- nitro ---------------------------------------------------------------------------------------------------------

@sfx("nitro_start", mix=-16.5, range_m=80, voices=8, pitch_var=0.05)
def nitro_start():
    out = []
    for r, body, t in ((1.0, seg("torch_whoosh", 0.05, 1.1), 0.02), (0.92, seg("fire_growl", 0.35, 1.7, 1.25), 0.0),
                       (1.08, seg("torch_whoosh", 0.05, 1.1, 0.85), 0.0)):
        jet = seg("fw_launch", 0.24, 1.3, r, out=450, inn=6)
        out.append(stack((jet, 0, -17), (body, t, -16), (thump(95, 38, 0.4, 0.12), 0.05, -15)))
    return out


@sfx("nitro_loop", mix=-20.5, loop=True, bus="engine", pitch_var=0.0, voices=8, range_m=80)
def nitro_loop():
    # a real RC jet turbine at full blast, with fire underneath
    jet = texture(even(hp(load("rcjet1", 54.8, 58.0), 120), 0.3), 4.0, 0.6, 11)
    fire = texture(even(load("fire_tex", 3, 20), 0.5), 4.0, 0.7, 12)
    return [stack((jet, 0, -18), (lp(fire, 500), 0, -20))]


@sfx("nitro_end", mix=-23, range_m=60, voices=6)
def nitro_end():
    out = []
    for a, b, r in ((2.42, 3.45, 0.8), (7.24, 8.0, 0.72), (9.65, 10.55, 0.86)):
        x = lp(seg("steam_short", a, b, r, out=400), 7000)
        n = len(x)
        out.append(stack((x, 0, -18), (pitch_env(np.tile(synth.motor_loop(), 1), [1.7, 0.5], [0, 0.55]) * np.linspace(1, 0, int(0.55 * SR))[: int(0.55 * SR)], 0, -27)
                         ) if n else x)
    return out


# --- air and ground ------------------------------------------------------------------------------------------------

@sfx("jump", mix=-21, range_m=50, voices=6, pitch_var=0.07)
def jump():
    out = []
    for t, r in ((0.03, 0.9), (0.44, 0.84), (0.83, 0.95), (1.23, 0.88)):
        air = seg("air_release", t, t + 0.38, r)
        spring = seg("rd_100sfx:spring_05", 0.02, 0.35, 1.3)
        out.append(stack((air, 0.012, -19), (hit("hydr_release", 0.0, 0.1, 0.8), 0, -21), (thump(120, 52, 0.25, 0.06), 0, -18), (spring, 0.01, -30)))
    return out


@sfx("double_jump", mix=-19.5, range_m=50, voices=6, pitch_var=0.07)
def double_jump():
    out = []
    for t, r, w in ((1.62, 1.2, ("swing_high15", 0.04, 0.4)), (2.05, 1.12, ("whoosh_glove", 0.02, 0.35)), (2.45, 1.26, ("swing_norm39", 0.12, 0.5))):
        air = seg("air_release", t, t + 0.36, r)
        out.append(stack((air, 0, -19), (seg(w[0], w[1], w[2], 1.25), 0.0, -18), (hit("hydr_release", 0.0, 0.1, 1.1), 0, -22), (thump(170, 80, 0.2, 0.05), 0, -20)))
    return out


@sfx("flip", mix=-20, range_m=50, voices=6)
def flip():
    return [stack((seg("swing_low31", 0.08, 0.75, 1.1), 0, -17), (seg("exo_servo", 0.12, 0.6, 1.2), 0.05, -25)),
            stack((seg("whoosh_rod22", 0.05, 0.62, 1.15), 0, -17), (seg("exo_servo", 0.12, 0.6, 1.35), 0.03, -25)),
            stack((seg("swing_norm39", 0.05, 0.6, 0.9), 0, -17), (seg("robo_servo", 0.1, 0.7, 1.3), 0.02, -26))]


def _shell(i):
    """Knock of a plastic body shell."""
    a, b = ((0.0, 0.12), (0.14, 0.28), (0.3, 0.44), (0.58, 0.72))[i % 4]
    return hit("remote_drop", a, b, (0.62, 0.7, 0.58, 0.66)[i % 4])


@sfx("land_soft", mix=-23, range_m=40, voices=6, pitch_var=0.08)
def land_soft():
    out = []
    for i, (a, b) in enumerate(((0.34, 0.47), (0.55, 0.74), (0.43, 0.55), (0.56, 0.72))):
        out.append(stack((_shell(i), 0, -20), (hit("tackle_box", a, b, 0.75 + 0.06 * i), 0.012, -21), (thump(105 + 8 * i, 48, 0.25, 0.055), 0, -17)))
    return out


@sfx("land_hard", mix=-15, range_m=70, voices=6)
def land_hard():
    out = []
    for i, (key, a, b, r) in enumerate((("car_chassis", 11.55, 12.35, 1.1), ("car_drop1", 0.98, 1.5, 1.05), ("car_chassis", 23.6, 24.5, 1.12), ("car_drop1", 0.0, 0.42, 1.12))):
        out.append(stack((hit(key, a, b, r, start=-9, end=-60, out=200), 0, -14), (_shell(i), 0, -20), (thump(110, 40, 0.4, 0.1), 0, -13)))
    return out


@sfx("slam_dive", mix=-19, range_m=70, voices=4)
def slam_dive():
    out = []
    for key, a, b, r in (("whoosh_titan", 0.0, 1.2, 1.3), ("shell_traj", 0.0, 1.1, 1.3)):
        x = load(key, a, b)
        w = pitch_env(x, [r * 0.75, r * 1.5], [0, 0.55])
        w = w * np.linspace(0.25, 1, len(w)) ** 1.5
        air = noise(0.55, 4) * np.linspace(0, 1, int(0.55 * SR)) ** 2
        out.append(fade(stack((w, 0, -18), (bp(air, 900, 5000), 0, -23)), 5, 25))
    return out


@sfx("slam_impact", mix=-10.5, lufs=-11, range_m=130, voices=4, pitch_var=0.05, limit_db=8)
def slam_impact():
    out = []
    for boom, r, dirt in (("ex_large3", 0.95, "soil13"), ("ex_mortar2", 0.9, "grit_dirt"), ("ex_real15", 1.0, "soil13")):
        out.append(stack((seg(boom, 0, 1.3, r, out=500), 0, -12), (hit("car_drop5", 0, 0.6, 1.1), 0, -16), (thump(80, 30, 0.8, 0.22), 0, -11),
                         (seg(dirt, 0.05, 1.4, 1.0, out=500), 0.05, -20)))
    return out


@sfx("supersonic", mix=-13, lufs=-13, range_m=140, voices=2, pitch_var=0.03, limit_db=8)
def supersonic():
    crack = hit("whip", 0.08, 0.6, 0.8)
    x = stack((crack, 0, -13), (crack, 0.045, -16), (seg("ex_tank12", 0, 2.2, 1.1, out=900), 0.01, -14), (thump(70, 32, 0.7, 0.2), 0, -13))
    y = stack((crack, 0, -13), (crack, 0.06, -15), (seg("howitzer", 0, 2.0, 1.15, out=800), 0.01, -14), (thump(75, 34, 0.6, 0.18), 0, -14))
    return [x, y]


# --- crashes -------------------------------------------------------------------------------------------------------

@sfx("crash_light", mix=-19, range_m=60, voices=8, pitch_var=0.08)
def crash_light():
    src = (("car_metal1", 0.0, 0.3, 1.0), ("car_metal1", 7.42, 7.75, 1.05), ("car_metal2", 0.8, 1.2, 1.1), ("car_metal1", 3.68, 4.05, 1.0),
           ("metal_jolt", 0.95, 1.25, 1.1), ("car_metal2", 3.85, 4.2, 1.15))
    out = []
    for i, (k, a, b, r) in enumerate(src):
        out.append(stack((hit(k, a, b, r), 0, -17), (_shell(i), 0.004, -21), (thump(150, 65, 0.2, 0.045), 0, -19)))
    return out


@sfx("crash_heavy", mix=-12.5, lufs=-13, range_m=100, voices=5, limit_db=8)
def crash_heavy():
    src = (("car_drop5", 0.0, 1.3, 1.1), ("car_drop10", 0.0, 1.2, 1.05), ("car_designed", 27.4, 28.9, 1.1), ("car_drop1", 0.38, 1.7, 1.1),
           ("car_designed", 49.3, 50.6, 1.12))
    out = []
    for i, (k, a, b, r) in enumerate(src):
        glass = seg("car_glass", 0.5, 1.7, 1.0 + 0.06 * i, out=500)
        out.append(stack((seg(k, a, b, r, out=420), 0, -13), (glass, 0.03, -24 - (i % 2) * 3), (thump(95, 36, 0.4, 0.1), 0, -15), (hit("metal_hit90", 0.25, 0.9, 1.2), 0, -20)))
    return out


@sfx("car_death", mix=-12.5, lufs=-13, range_m=130, voices=4, limit_db=8, pitch_var=0.04)
def car_death():
    out = []
    for i, (k, a, b, r) in enumerate((("ex_car6", 0.2, 3.4, 1.05), ("car_designed", 16.8, 19.6, 1.05))):
        # the motor gives up over everything else
        whine = pitch_env(np.concatenate([synth.motor_loop()] * 1), [1.5, 1.35, 0.12], [0, 0.35, 1.9])
        whine = whine * np.linspace(1, 0.15, len(whine))
        spark = seg("bugzap", 0.0, 0.5, 0.9)
        out.append(stack((seg(k, a, b, r, out=1200), 0, -13), (whine, 0.25, -23), (spark, 0.5, -24), (spark, 0.86, -27), (thump(85, 32, 0.6, 0.15), 0.3 if i == 0 else 0, -15)))
    return out


# --- electrics -----------------------------------------------------------------------------------------------------

def _sing(notes, vol=1.0):
    """Speed controllers beep by driving the motor windings; that is what arming an RC car sounds like."""
    x = np.zeros(0)
    for f, sec, gap in notes:
        t = t_axis(sec)
        y = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) + 0.3 * np.sin(2 * np.pi * 3 * f * t) + 0.16 * np.sin(2 * np.pi * 5 * f * t)
        y *= np.minimum(t / 0.004, 1) * np.minimum((sec - t) / 0.02, 1)
        x = np.concatenate([x, y, np.zeros(int(gap * SR))])
    return bell(hp(x, 300), 2600, 5, 1.2) * vol


@sfx("battery_empty_click", mix=-23, range_m=25, voices=2)
def battery_empty_click():
    out = []
    for r in (1.0, 0.92, 1.07):
        w = pitch_env(synth.motor_load_loop(), [0.9 * r, 0.25], [0, 0.28])
        w = w * np.linspace(1, 0, len(w)) ** 1.4
        out.append(stack((hit("button64", 0.05, 0.2, r), 0, -20), (w, 0.02, -25), (hit("lightswitch19", 0.01, 0.12, r), 0.27, -23)))
    return out


@sfx("servo_twitch", mix=-31, range_m=20, voices=4, pitch_var=0.1)
def servo_twitch():
    return [seg("rc_steer", a, b, r, out=25) for a, b, r in ((0.0, 0.16, 1.0), (0.38, 0.56, 1.0), (0.62, 0.78, 1.05), (0.8, 0.97, 0.95), (1.4, 1.62, 1.1))]


@sfx("switch_on", mix=-20, range_m=40, voices=2, pitch_var=0.0)
def switch_on():
    beeps = _sing([(1046.5, 0.085, 0.045), (1318.5, 0.085, 0.045), (1568.0, 0.16, 0.0)])
    return [stack((hit("switch42", 0.07, 0.4), 0, -19), (seg("rc_steer", 0.0, 0.16), 0.12, -28), (beeps, 0.3, -21), (seg("rc_steer", 0.38, 0.56), 0.78, -29))]


@sfx("car_place_on_table", mix=-18, range_m=60, voices=3)
def car_place_on_table():
    """Four rubber wheels on a board, one after the other, and a body shell that is only held on by clips."""
    out = []
    for i, (r, k, a, b, t2) in enumerate(((0.9, "wood_hard1", 0.0, 0.2, 0.075), (0.82, "wood_hard1", 0.0, 0.2, 0.05), (0.97, "wood_hard1", 0.0, 0.2, 0.11), (0.86, "f_mug_wood", 8.29, 8.47, 0.09), (0.93, "f_mug_wood", 19.23, 19.42, 0.06))):
        wood = lp(hit(k, a, b, 0.75 * r / 0.9, start=-14, out=60), 2500)
        out.append(firm(stack((wood, 0, -17), (_shell(i), 0.004, -20), (_shell(i + 1), t2, -25), (hit("tackle_box", (0.55, 0.34, 0.43, 0.56, 0.55)[i], (0.78, 0.47, 0.55, 0.72, 0.74)[i], r, start=-14), 0.03, (-22, -23, -21, -22, -24)[i]),
                         (seg("rd_100sfx:spring_05", 0.02, 0.4, 1.6 + 0.1 * (i % 3)), 0.03, -33), (thump(90 + 6 * (i % 3), 55, 0.25, 0.05), 0, -19)), 17.5))
    return out


@sfx("car_set_down", mix=-24, bus="room", range_m=16, voices=4, pitch_var=0.07)
def car_set_down():
    """The same car, somebody else's, put on the edge of the table without looking: light, hollow, plastic."""
    out = []
    for i, (k, a, r, k2, a2, r2, t, w) in enumerate((("f_plasticbox", 1.640, 1.0, "f_little_plastic", 0.064, 0.8, 0.060, 0.80), ("f_plasticbox", 3.468, 0.92, "f_pawns4", 0.888, 0.7, 0.045, 13.04), ("f_little_plastic", 0.064, 0.72, "f_plasticbox", 1.956, 1.1, 0.085, 8.29),
                                                       ("f_plasticbox", 4.124, 1.06, "f_pawns4", 1.692, 0.62, 0.070, 19.23), ("f_pawns4", 2.104, 0.6, "f_plasticbox", 2.168, 1.0, 0.035, 6.06))):
        wood = hit("f_mug_wood", 0.08 if i == 0 else w, (0.08 if i == 0 else w) + 0.13, 0.85, start=-12, out=45)
        x = stack((hit(k, a, a + 0.16, r, start=-14, end=-38, out=50), 0, -18), (hit(k2, a2, a2 + 0.14, r2, start=-14, end=-36, out=45), t, -22), (lp(wood, 2600), 0, -20), (_shell(i), 0.003, -23), (thump(125, 75, 0.08, 0.02), 0, -24))
        out.append(reverb(firm(x, 17.5), "room", -20)[: int(0.36 * SR)])
    return out


@sfx("car_switch_click", mix=-25, bus="room", range_m=10, voices=3, pitch_var=0.05, start=-24)
def car_switch_click():
    """The little slide switch under the shell. On is two clicks: the slider, and where it ends."""
    out = []
    for i, (r1, r2, gap) in enumerate(((0.78, 0.66, 0.030), (0.70, 0.74, 0.024), (0.84, 0.62, 0.038), (0.74, 0.70, 0.019))):
        a = hit("g_slideswitch", *((0.0, 0.05), (0.195, 0.26), (0.262, 0.32), (0.0, 0.05))[i], r1, start=-12, end=-34, out=20)
        b = hit("g_click5", 0.045, 0.12, r2 * 1.15, start=-12, end=-34, out=30)
        x = stack((a, 0, -22), (b, gap, -18), (lp(_shell(i), 1800)[: int(0.06 * SR)], gap, -24), (hit("lightswitch19", 0.01, 0.10, 0.95 + 0.08 * i, start=-12, out=30), gap, -23))
        out.append(reverb(firm(tilt(x, (0, -3, 2, -1)[i]), 18), "tiny", -20)[: int(0.2 * SR)])
    return out


@sfx("car_motor_start", mix=-24, bus="room", range_m=22, voices=4, pitch_var=0.05, start=-34, lead=0.05)
def car_motor_start():
    """Started together with car_switch_click, so it waits 0.05 s for both clicks. Switched on: the speed controller says so, the steering looks left and right, and the motor clears its throat. Ends in silence; the driving loop takes over."""
    out = []
    for i, (peak, sag, t1, t2) in enumerate(((0.95, 0.42, 0.13, 0.42), (1.10, 0.38, 0.10, 0.36), (0.80, 0.46, 0.17, 0.50), (1.02, 0.34, 0.08, 0.30))):
        end = t2 + 0.42
        w = pitch_env(np.tile(synth.motor_loop(), 1), [0.10, peak, peak * 0.93, sag, sag * 0.82], [0, t1, t1 + 0.07, t2, end])
        t = np.arange(len(w)) / SR
        w = w * np.interp(t, [0, 0.015, t1, t2, end], [0, 0.7, 1.0, 0.45, 0.0])
        gears = _gears()
        ge = pitch_env(gears[i * 20000:], [0.3, 0.9 * peak, 0.5], [0, t1, end])[: len(w)] * np.interp(t, [0, t1, t1 + 0.12, end], [0.2, 1, 0.5, 0])
        beep = lp(_sing([((1046.5, 988.0, 1046.5, 1108.7)[i], 0.055, 0.035), ((1568.0, 1480.0, 1568.0, 1661.2)[i], 0.075, 0.0)]), 5500)
        x = stack((beep, 0.0, -26), (seg("rc_steer", *((0.0, 0.16), (0.38, 0.56), (0.62, 0.78), (0.8, 0.97))[i], 1.0, out=25), 0.13, -25), (w.astype(np.float32), 0.27, -19), (ge.astype(np.float32), 0.27, -26), (_shell(i), 0.285, -27))
        out.append(reverb(x, "tiny", -20)[: int((0.27 + end + 0.05) * SR)])
    return out


@sfx("jumpstart_loop", mix=-22, loop=True, range_m=50, voices=4, pitch_var=0.0)
def jumpstart_loop():
    arc = texture(even(hp(load("weld_micro", 15.3, 24.2), 150), 0.5), 4.0, 0.5, 13)
    n = len(arc)
    t = np.arange(n) / SR
    hum = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in ((50, 0.5, 0), (100, 1.0, 0.4), (200, 0.6, 1.1), (300, 0.35, 0.2), (400, 0.22, 2.0), (600, 0.12, 0.7)))
    hum *= 1 + 0.25 * np.sin(2 * np.pi * 1.5 * t)
    return [stack((arc, 0, -20), (hum.astype(np.float32), 0, -23))]


@sfx("jumpstart_done", mix=-16, range_m=70, voices=3, pitch_var=0.03)
def jumpstart_done():
    up = pitch_env(synth.motor_loop(), [0.15, 1.1, 1.5, 0.9], [0, 0.25, 0.45, 0.85])
    up = up * np.interp(np.arange(len(up)) / SR, [0, 0.1, 0.5, 0.85], [0.2, 1, 0.9, 0])
    beeps = _sing([(1318.5, 0.07, 0.035), (1975.5, 0.17, 0.0)])
    return [stack((hit("breaker_on", 0.03, 0.6, 1.1), 0, -17), (seg("hv_weld", 11.03, 11.2), 0, -18), (up, 0.12, -19), (beeps, 0.62, -20))]


# --- horns ---------------------------------------------------------------------------------------------------------

def _airhorn(notes, bpm, seed=1):
    """Musical air horns bolted to a van: one trumpet per note, fed by a struggling compressor."""
    beat = 60.0 / bpm
    total = max(b + d for b, _, d in notes) * beat + 0.25
    out = np.zeros(int(total * SR))
    r = dsp.rng(seed)
    for b, midi, d in notes:
        n = int(d * beat * 0.93 * SR)
        t = np.arange(n) / SR
        f = 440 * 2 ** ((midi - 69) / 12) * 2 ** (r.uniform(-14, 14) / 1200)
        fr = f * 2 ** (-0.9 * np.exp(-t / 0.014) / 12) * (1 + 0.0015 * np.sin(2 * np.pi * 27 * t + r.uniform(0, 6)))
        ph = 2 * np.pi * np.cumsum(fr) / SR
        y = np.zeros(n)
        for h in range(1, 28):
            if h * f > 14000:
                break
            # a hard, nasal reed: strongest around 1 to 3 kHz
            a = h ** -0.55 * np.exp(-((np.log2(h * f / 1900.0)) / 1.7) ** 2)
            y += a * np.sin(h * ph + 0.3 * h * h)
        y += 0.05 * bp(noise(n / SR + 0.01, seed + midi)[:n], 1500, 6000)
        y *= np.minimum(t / 0.012, 1) * np.minimum((d * beat * 0.93 - t) / 0.03, 1)
        i = int(b * beat * SR)
        out[i:i + n] += y / np.max(np.abs(y))
    return sat(out, 5)


@sfx("horn_a", mix=-16, range_m=110, bus="sfx", voices=2, pitch_var=0.02)
def horn_a():
    # a very small car that wants to be left alone
    x = hp(load("fiat_horn", 0.06, 0.64), 250)
    p = fade(x[: int(0.13 * SR)], 4, 14)
    q = fade(x[: int(0.30 * SR)], 4, 30)
    return [mix((p, 0, 0), (q, 0.2, 0))]


@sfx("horn_b", mix=-15, range_m=110, voices=2, pitch_var=0.03)
def horn_b():
    x = load("clown_horn", 13.34, 14.1)
    return [hp(x, 120)]


@sfx("horn_c", mix=-16, range_m=110, voices=2, pitch_var=0.0)
def horn_c():
    # Greensleeves from an ice cream van whose battery is going
    e = 0.165
    tune = [(69, 1), (72, 2), (74, 1), (76, 1.5), (77, .5), (76, 1), (74, 2), (71, 1), (67, 1.5), (69, .5), (71, 1)]
    out = np.zeros(int(6 * SR))
    pos = 0.0
    for i, (m, d) in enumerate(tune):
        f = 440 * 2 ** ((m + 12 - 69) / 12) * 2 ** ((-18 if m == 77 else (9 if m == 71 else 0)) / 1200)
        b = bell_tone(f, 0.9, [(1, 1, 1), (2.01, 0.55, 0.6), (3.02, 0.35, 0.35), (4.96, 0.2, 0.2)], 0.38, i)
        k = int(pos * SR)
        out[k:k + len(b)] += b
        pos += d * e
    out = out[: int((pos + 0.5) * SR)]
    t = np.arange(len(out)) / SR
    end = t[-1]
    speed = 1 + 0.011 * np.sin(2 * np.pi * 1.7 * t) + 0.004 * np.sin(2 * np.pi * 7.3 * t)
    speed *= np.interp(t, [0, end * 0.62, end * 0.86, end], [1, 1, 0.72, 0.3])
    pts = np.arange(0, end * 1.25, 0.01)
    x = pitch_env(out, np.interp(pts, t, speed), pts)
    x = sat(bp(x, 550, 4200, 3), 13)
    x = bell(bp(x, 420, 4800), 1500, 5, 1.2)
    return [reverb(fade(x, 3, 200), "tiny", -14)]


@sfx("horn_d", mix=-15, range_m=110, voices=2, pitch_var=0.06)
def horn_d():
    return [seg("fart2", 0.0, 1.1, 0.9), seg("fart7", 0.55, 2.4, 1.05), seg("fart9", 0.0, 0.75, 0.8)]


@sfx("horn_e", mix=-12.5, lufs=-13, range_m=170, voices=2, pitch_var=0.02)
def horn_e():
    # it is a narrowboat's
    x = load("narrowboat_horn", 5.45, 6.95)
    low = rate(load("narrowboat_horn", 5.45, 6.75), 0.84)
    y = mix((fade(x, 12, 60), 0, 0), (fade(low, 12, 60)[: len(x)], 0, -3))
    return [reverb(sat(y, 5), "outdoor", -15)]


@sfx("horn_f", mix=-14.5, range_m=140, voices=2, pitch_var=0.0)
def horn_f():
    # Colonel Bogey (Alford, 1914). Every British adult knows the words
    k = 72 - 67
    notes = [(0, 74, .5), (.5, 71, .5), (2.5 - 1, 71, .5), (3 - 1, 72, .5), (3.5 - 1, 74, .5), (4 - 1, 83, .85), (5 - 1, 83, .85), (6 - 1, 79, 1.5)]
    return [reverb(_airhorn([(b, m + k - 12, d) for b, m, d in notes], 176, 3), "outdoor", -17)]


@sfx("horn_g", mix=-14.5, range_m=110, voices=2, pitch_var=0.06)
def horn_g():
    return [hp(seg("goose1", a, b, r, out=40), 200) for a, b, r in ((30.75, 31.6, 1.0), (3.2, 4.1, 1.0), (24.6, 25.6, 1.0))]


@sfx("horn_h", mix=-15, range_m=110, voices=2, pitch_var=0.05)
def horn_h():
    return [hp(seg("chicken_low", 0.47, 1.72, 1.0, out=60), 250), hp(seg("chicken_high", 0.4, 1.15, 1.0, out=60), 250)]
