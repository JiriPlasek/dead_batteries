"""Hard mode. All layers are cuts of the licensed Sonniss recordings."""
from sfxlib import (SR, fade, hit, hp, load, lp, noloop, pitch_env, seg, sfx, stack)


def local(key, db, **kw):
    return sfx(key, db, bus="ui", voices=1, pitch_var=0, start=-110, end=-110, **kw)


def cut(x, seconds):
    return x[:round(seconds * SR)]


def steel(r):
    return hit("metal_hit90", .25, .97, r, start=-12)


@local("after_the_bell", -12, out=145)
def overtime():
    takes = []
    for i, r in enumerate((.83, .91)):
        strokes = [(seg("mill_bell", i, i+1.2, r), 0, -18)]
        for j, t in enumerate((0, .13, .235, .38, .51, .625, .79, .9)):
            strike = hit("bell_waiter", 0, 1, r*(.85+.025*(j % 3)))
            strokes.extend([(fade(cut(strike, .21), 0, 58), t, -17-j%2*4),
                            (fade(cut(steel(r*1.5), .09), 0, 40), t, -23)])
        alarm = fade(cut(stack(*strokes), 1), 0, 6)
        crowd = load("pub_boo")
        takes.append(cut(stack((alarm, 0, -16),
                               (lp(seg("pub_boo", .2, 2, .65+i*.05, inn=170), 1700), .72, -17),
                               (lp(pitch_env(crowd, [.52, .43], [0, 1.6]), 850), .8, -20)), 2.2))
    return takes


@local("flat_warn", -20, out=46)
def warning():
    beep = hit("toyquad_beeps", .09, .49, start=-14)
    sag = pitch_env(beep, [.86, .84, .85, .58], [0, .09, .125, .18])
    return [cut(stack((lp(sag, 3200), 0, -16), (seg("bugzap", 0, .1), .137, -34)), .18)]


@local("flat_loop", -29, loop=True, q=7)
def starving():
    motor = load("motor_long")
    dying = pitch_env(motor, [1, .84, .89, .68, .74, .52, .96, 1],
                      [0, .54, .72, 1.3, 1.48, 2.24, 2.56, 2.8])
    sparks = [(seg("hv_weld", 11.03, 11.12, r, inn=2), t, -33)
              for t, r in ((.63, 1), (1.81, .78), (1.96, 1.3))]
    return [noloop(stack((dying, 0, -18), (hp(motor, 2400), 0, -29), *sparks), 2.4, .35)]


@local("flat_over", -18)
def restart():
    return [cut(stack((hit("switch42", .07, .4, r), 0, -16),
                      (pitch_env(load("motor_long"), [.29, 1.3*r, 1.2*r], [0, .29, .45]), .035, -19)), .45)
            for r in (.93, 1.08)]


def panel(i):
    a = (0, 7.42, 3.68)[i]
    return lp(hit("car_metal1", a, a+.33, .71+i*.06), 1900)


@local("dent", -18)
def crushed():
    return [cut(stack((panel(i), 0, -16), (lp(steel(.58+i*.06), 900), 0, -21),
                      (seg("metal_creak13", i, i+.6, .86, inn=35), .083, -25)), .5)
            for i in range(3)]


@local("dent_out", -18)
def repair():
    takes = []
    for i in range(2):
        blows = [(fade(cut(steel(r+i*.08), .35), 0, 125), t, db)
                 for t, r, db in ((0, 1.32, -18), (.19+i*.03, 1.43, -19), (.45, 1.21, -16))]
        takes.append(cut(stack(*blows, (panel(i), .477, -17)), .8))
    return takes


@local("level_turn", -21)
def detent():
    return [cut(stack((hit("button64", .05, .2, r), 0, -22),
                      (hit("switch42", .07, .4, r), .044+i*.006, -16),
                      (lp(steel(r), 630), .06, -24)), .2)
            for i, r in enumerate((.69, .76, .83))]
