"""Dustin's domestic machinery. Layer times are relative to the attack beat."""
import numpy as np
from sfxlib import SR, sfx, stack, hit, seg, fade, bp, bell, texture, even, loop, load, pad, pitch_env, trim


def cue(name, level, duration, focus, layers, count=2, distance=170):
    key_id = name if name == "car_battery_zap" else "dustin_" + name
    @sfx(key_id, mix=level, range_m=distance, low=125, start=-75,
         end=-80, voices=3, pitch_var=0 if name == "count" else .035,
         out=6 if name == "chew" else None, limit_db=9)
    def render():
        variants = []
        n = round(duration * SR)
        for i in range(count):
            parts = []
            for j, (key, delay, speed, gain) in enumerate(layers):
                speed *= (1, .91, 1.09, .84)[i] ** (-1 if j % 2 else 1)
                if key == "retro_vac3":
                    x = pitch_env(seg(key, 3+i, 6+i), [.65, speed, speed*1.12], [0, .075, duration])
                elif key == "knife_shing":
                    x = seg(key, 1.36, 2.2, speed)
                elif key == "l_cutlery":
                    x = hit(key, .12+i, .88+i, speed)
                else:
                    x = hit(key, r=speed)
                if delay == 0 and name in ("knives_out", "slash"):
                    x = trim(bp(x, 145, 7600), -14, -60)
                if delay == 0 and name in ("count", "car_battery_zap"):
                    peak = np.argmax(abs(x))
                    x = x[max(0, peak-round(.002*SR)):]
                if name == "car_battery_zap":
                    x = x[:round(SR * (.18 if key == "hv_arcs" else .12))]
                x = x[:n-round(delay*SR)]
                parts.append((fade(x, .6, 18), delay, gain))
            body = bp(pad(stack(*parts), n)[:n], 145, 7600, 4)
            variants.append(bell(body, focus, 4))
        return variants


cue("knives_out", -11, .5, 3400, [
    ("l_cutlery", 0, .78, -19), ("knife_shing", .055, .87, -16),
    ("latch_thunk", .31, .75, -16), ("gear_click3", .345, 1, -21)])
cue("slash", -16, .3, 2100, [
    ("swing_norm39", 0, .86, -16), ("knife_shing", .036, .63, -21)], 4)
cue("charge", -14, 1.2, 820, [
    ("retro_vac3", 0, 1.18, -16), ("bike_skid_conc", 0, .69, -19),
    ("floor_creak4", .04, .82, -24)], distance=220)
cue("ram", -12, 1, 415, [
    ("f_plasticbox", 0, .49, -15), ("f_box_hit2", .013, .64, -17),
    ("l_cutlery", .061, .76, -18), ("h_rockdust", .155, .85, -22),
    ("f_little_plastic", .51, .71, -26)], distance=220)
cue("wave", -16, .5, 1350, [
    ("whoosh_gust", 0, 1.22, -16), ("grit_dirt", .073, 1.1, -20)], 4)
cue("spit", -16, .4, 610, [
    ("air_release", 0, .58, -18), ("paper_crumple", .015, .52, -17),
    ("soil13", .088, .95, -21)], 3)
cue("lid_open", -15, .7, 1700, [
    ("latch_thunk", 0, .9, -17), ("rubber_squeak", .09, .54, -20),
    ("tape_measure", .38, .77, -18), ("gear_click11", .565, .79, -21)])
cue("lid_close", -15, .4, 520, [
    ("f_plasticbox", 0, .68, -16), ("old_lock", .11, .85, -18)])
cue("battery_hit", -21, .25, 2600, [
    ("hv_shock", 0, .76, -19), ("mud_splat3", .008, 1.36, -17)], 4)


cue("count", -10, .08, 3100, [
    ("gear_click3", 0, 1.12, -13), ("latch_thunk", 0, 1.25, -19)])
cue("thud", -16, .7, 330, [
    ("f_box_hit2", 0, .45, -19), ("mud_splat3", .01, .57, -16),
    ("paper_crumple", .045, .63, -24), ("f_little_plastic", .14, .92, -22),
    ("l_cutlery", .24, 1.23, -29), ("h_pebbles", .39, 1.3, -30)], 3)
cue("chew", -13, .7, 1400, [
    ("retro_vac3", 0, .91, -20), ("bz_glass4", .27, 1.24, -16),
    ("l_cutlery", .04, .63, -19)] + [
    ("f_plasticbox" if j % 2 else "latch_thunk", j*.077, .68+.08*(j % 3), -18)
    for j in range(9)])
cue("unplug", -11, .8, 960, [
    ("old_lock", 0, .71, -15), ("latch_thunk", .077, .61, -14),
    ("hv_shock", .084, .68, -15), ("f_plasticbox", .31, .56, -15),
    ("f_box_hit2", .54, .82, -19)], 1, 220)
cue("car_battery_zap", -10, 1.4, 2400, [
    ("hv_shock", 0, .74, -10), ("hv_arcs", .018, .62, -17),
    ("hv_arcs", .15, .81, -16), ("hv_arcs", .28, .53, -15),
    ("hv_arcs", .48, .89, -17), ("hv_arcs", .59, .66, -19),
    ("hv_arcs", .79, 1.05, -20), ("hv_shock", 1, 1.38, -24),
    ("hv_shock", 1.17, 1.6, -28), ("hv_shock", 1.28, 1.82, -31)], distance=220)


def bed(key, speed, seed):
    return texture(even(seg(key, r=speed)), 5, .42, seed)


@sfx("dustin_suck_loop", mix=-18, loop=True, range_m=170, low=150, pitch_var=0)
def suction():
    air = texture(even(load("vac_suck", 14, 35)), 5, .8, 39)
    x = stack((air, 0, -16), (bed("h_pebbles", .68, 61), 0, -23),
              (bed("f_little_plastic", .82, 71), 0, -28))
    return [loop(bell(bp(x, 210, 6800), 1150, 4), .5)]


@sfx("dustin_battery_loop", mix=-24, loop=True, range_m=170, low=125, pitch_var=0)
def battery():
    # Keep mains harmonics above the kick, with intermittent electrical ticks.
    hum = bp(bed("g_humbuzz", 1, 51), 146, 960)
    sparks = bed("hv_arcs", .92, 81)
    t = np.arange(len(sparks)) / SR
    sparks *= (.5 + .5*np.sin(9*t + 2*np.sin(4*t)))**6
    return [loop(stack((hum, 0, -19), (bp(sparks, 2000, 5200), 0, -25)), .5)]
