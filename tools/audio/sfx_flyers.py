"""Flyers, cut from the Sonniss recordings."""
import numpy as np
from sfxlib import SR, fade, hp, load, lp, noloop, norm, pitch_env, rate, sfx, stack


def cut(key, start, duration, speed=1):
    return fade(rate(load(key, start, start + duration * speed + .01), speed)[:round(duration * SR)], 1, 12)


def attack(x):
    # Keep the strongest transient in the first few milliseconds.
    return np.tanh(5 * norm(x)) * np.interp(np.arange(len(x))/SR, [0, .008, .016, .15], [1, 1, .52, .43])


@sfx("vulture_cry", -14, voices=3, range_m=170)
def cry():
    return [attack(stack((cut("chicken_low", .866, .7, r), 0, -16),
                         (cut("chicken_high", .557, .7, r*.77), 0, -20)))
            for r in (.71, .8, .89)]


@sfx("vulture_dive", -16, voices=3, range_m=110, pitch_var=0, out=36, start=-75)
def dive():
    for_dive = []
    for r in (1, 1.14):
        x = stack((load("whoosh_gust", .6, 2), 0, -17), (load("wings_e", 0, 1.4), 0, -21))
        y = pitch_env(x, [.55, r, 1.9], [0, .62, .85])
        for_dive.append(np.tanh(12 * norm(y)) * np.geomspace(.14, 1, len(y)))
    return for_dive


@sfx("vulture_hit", -17, voices=3, range_m=90)
def grab():
    return [stack((cut("car_metal1", .51, .5, r), 0, -16),
                  (cut("metal_scrape_med", .02, .32, r*1.6), .038, -20),
                  (cut("wings_e", .02, .36, r), .14, -19)) for r in (.72, .82, .94)]


@sfx("vulture_growl", -24, voices=3)
def growl():
    return [stack((cut("air_hiss3", 1.4, .67, r), 0, -19),
                  (cut("geese3", 1.14, .48, r*.7), .09, -20),
                  (cut("chicken_several", .2, .06, r), .23, -22)) for r in (.49, .55, .63, .72)]


@sfx("vulture_yelp", -19, voices=3, range_m=80)
def yelp():
    return [stack((cut("geese3", 1.1, .31, r), 0, -16),
                  (cut("wings_e", 0, .42, r), .08, -19)) for r in (.74, .83, .95)]


def whistle(duration):
    return pitch_env(load("fw_whistle", .24, 1), [.45, 1.1], [0, duration])


@sfx("bills_loop", -31, voices=3, range_m=70, loop=True, pitch_var=0)
def flutter():
    rng = np.random.default_rng(46)
    layers = [(hp(load("air_hiss3", 0, 5.6), 800), 0, -29)]
    for i in range(54):
        t = i*.096 + rng.uniform(0, .08)
        layers.append((cut("paper_a4", rng.uniform(.03, .76), .26, rng.uniform(.65, 1.55)), t, rng.uniform(-32, -24)))
        if i % 8 == 3:
            layers.append((whistle(.38), t, -37))
    return [noloop(stack(*layers), 5)]


@sfx("bills_turn", -15, voices=3, range_m=110)
def turn():
    return [attack(stack((cut("paper_newspaper", .362, .45, r), 0, -15),
                         (cut("paper_a4", .176, .33, r*1.5), 0, -18),
                         (whistle(.39), .06, -23))) for r in (.65, .76, .9)]


@sfx("bills_hit", -25, voices=5, range_m=50)
def nail():
    return [attack(stack((cut("y_nailsmetal", .827, .096, r), 0, -19),
                         (cut("paper_flick", .598, .16, 2-r), 0, -18))) for r in (.77, .88, 1, 1.13, 1.28)]


@sfx("bills_tear", -26, voices=5)
def tear():
    return [stack((cut("paper_tear5", .16, .22, r), 0, -18),
                  (cut("paper_rip2", .7, .18, 2.5-r), .04, -21)) for r in (.93, 1.1, 1.25, 1.44, 1.6)]


@sfx("watch_loop", -32, voices=4, range_m=55, loop=True, pitch_var=.025)
def rotors():
    layers = []
    for i, r in enumerate((1.45, 1.49, 1.54, 1.57)):
        rotor = noloop(cut("motor_long", .5+i*.12, 2, r), 1.52+i*.021, .24)
        layers.append((np.tile(rotor, 4), 0, -24))
    for t in (.36, 1.67, 3.21, 4.63):
        layers.append((cut("servo_spin", 3.33, .072, 2.1), t, -31))
    return [noloop(hp(stack(*layers), 340), 5)]


@sfx("watch_focus", -20, voices=3, range_m=70, pitch_var=0)
def focus():
    return [stack(*[(cut("robo_servo", .14, d, r*q), t, -18)
                    for t, d, q in [(0, .26, 1), (.29, .21, .74), (.54, .36, 1.21)]]) for r in (.93, 1.1)]


@sfx("watch_caught", -15, voices=2, range_m=70, pitch_var=0)
def caught():
    return [attack(stack((cut("surge_relay", 9.716, .14, .78), 0, -15),
                         (pitch_env(load("motor_long", 1, 2), [.42, 1.3, 1.3], [0, .13, .33]), .02, -21)))]


@sfx("watch_lost", -20, voices=2, range_m=70)
def lost():
    return [stack((cut("ratchet_click", 0, .09), 0, -21),
                  (pitch_env(load("robo_servo", .16, 1), [r, .42], [0, .4]), 0, -17)) for r in (1.3, 1.54)]


@sfx("sky_horn", -14, lufs=-14, bus="ui", voices=1, pitch_var=0)
def alarm():
    x = load("t_siren_hand", .24, 1.76)
    y = pitch_env(x, [.96, 1.54, 1.25, 1.68], [0, .43, .58, 1.08])
    z = cut("t_siren_hand", 4.93, 1.16, 1.44)
    return [np.tanh(2.4*norm(lp(hp(stack((y, 0, -16), (z, 1.04, -16)), 320), 3500)))]


@sfx("sky_scream", -15, voices=1, range_m=470, pitch_var=0)
def flock():
    return [lp(stack((cut("geese3", a, 2, .83), 0, -18),
                     (cut("chicken_low", .51, 1, .87), .83, -19),
                     *[(cut("wings_e", 0, .45, .65+i*.075), i*.22, -24+i) for i in range(8)]), 4100)
            * np.linspace(.49, 1, 2*SR) for a in (.6, 7.3)]
