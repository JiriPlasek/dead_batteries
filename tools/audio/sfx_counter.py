"""Dale's counter. Cut each small mechanism around its strongest stroke."""
import numpy as np
from sfxlib import SR, fade, hp, load, loop, lp, rate, seg, sfx, stack


def stroke(key, duration, speed=1, offset=0):
    x = load(key, offset, offset + 2)
    i = max(0, np.argmax(abs(x)) - 130)
    y = rate(x[i:i + int(SR * duration * speed) + 2], speed)
    return fade(y[:round(SR * duration)], .5, min(22, duration * 230))


@sfx("zapper_zap", -27, voices=4)
def zapper():
    return [lp(stack((stroke("hv_arcs", .063, r, offset), 0, -17),
                     (stroke("hv_water", .119, r, i * 2), .021, -27)), 4800)
            for i, (offset, r) in enumerate(((0, .76), (1, .87), (2, .81), (0, .95), (4, .72)))]


@sfx("zapper_hum_loop", -39, voices=4, range_m=22, loop=True, pitch_var=0)
def hum():
    return [loop(stack((lp(seg("l_transformer", 3, 8.5), 750), 0, -20),
                       (seg("humbuzz3", 1, 6.5), 0, -34),
                       (stroke("weld_micro", .07), 1.83, -47),
                       (stroke("weld_micro", .12, .8, 3), 4.12, -46)), .5)]


@sfx("spark_plug_hit", -23, voices=3)
def plug():
    return [stack((stroke("hv_shock", .105, r, i * 3), 0, -15),
                  (stroke("wood_hard1", .07, .55), 0, -22),
                  (stroke("weld_micro", .17, r, i * 4), .03, -26))
            for i, r in enumerate((1.1, .92, 1.25))]


UI = dict(bus="ui", voices=1)


@sfx("taxi_meter_tick", -31, **UI)
def ticks():
    return [lp(stroke("gear_click11", .05, r), 6400) for r in (.64, .72, .79, .69)]


@sfx("taxi_meter_start", -21, **UI)
def start():
    return [stack((stroke("elec_switch", .14, r), 0, -20),
                  (stroke("latch_thunk", .2, r), .11, -17),
                  (ticks()[0], .24, -25), (ticks()[1], .35, -26))
            for r in (.85, 1.05)]


def ratchet(r):
    return stroke("ratchet_click", .11, r)


@sfx("taxi_meter_paid", -19, **UI)
def paid():
    return [stack((ticks()[1], 0, -21), (ratchet(r), .06, -21),
                  (ratchet(r * .9), .22, -21), (stroke("paper_flick", .3), .13, -25),
                  (stroke("coins_register", .48, r * .78), .42, -17))
            for r in (.92, 1.07)]


@sfx("breakdown_cover", -21, voices=2, range_m=70)
def cover():
    return [stack((stroke("bell_waiter", .49, r), 0, -19),
                  (stroke("bell_waiter", .51, r), .29, -18),
                  (ratchet(.7), .38, -23), (ratchet(.78), .56, -23))
            for r in (.72, .77)]


def stamp(r):
    return stack((stroke("gear_click3", .05, .6), 0, -23),
                 (stroke("wood_hard1", .16, r), .044, -17),
                 (stroke("elec_switch", .09, 1.3), .16, -24))


@sfx("loyalty_stamp", -21, **UI)
def stamps():
    return [stamp(.76), stamp(.86)]


@sfx("loyalty_cashback", -18, **UI)
def cashback():
    return [stack((stamp(.68), 0, -16), (hp(stroke("register_drawer", .42), 70), .19, -19),
                  *((hp(stroke("paper_flick", .22, r), 140), t, -21)
                    for t, r in ((.57, .92), (.76, 1.1), (.98, .83))))]
