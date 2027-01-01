"""The small things on the table and on the floor. Seconds, takes, mix, metres, voices."""
import numpy as np

from foley import Foley
from sfxlib import sfx

SPEC = dict(heal_chime=(1.2, 3, -26, 40, 2), petrol_sip=(.5, 3, -22, 30, 3),
            roof_over=(.5, 3, -20, 40, 3), acid_line=(.7, 3, -16, 70, 3),
            saucer_lock=(.6, 2, -18, 70, 2),
            whoosh_flip=(.5, 3, -20, 40, 4), table_jolt=(1.6, 1, -17, 900, 1),
            fan_loop=(2*np.pi, 1, -32, 110, 1))


def render(k, d, i):
    f = Foley(d + (.5 if k == "fan_loop" else 0), 6700 + 10 * list(SPEC).index(k) + i)
    cut, u = f.cut, f.u
    if k == "heal_chime":
        # Three strokes of the van's comb. The little speaker sags under load,
        # the warm lower tine carries on ringing behind the other two.
        strokes = [(.190, 363), (2.219, 362), (3.435, 541)]
        pitches = [(405, 508, 455), (402, 454, 541), (454, 540, 402)][i]
        for j, at in enumerate([0, .196 + .012*i, .493 + .017*i]):
            start, pitch = strokes[(i+j) % 3]
            speed = pitches[j] / pitch
            cut("van", at, .65 - .06*j, speed, .65, start, end_speed=speed*.943,
                band=(190, 4600), release=.09)
            cut("van", at+.007, .26, speed*.502, .69, start, end_speed=speed*.465,
                band=(105, 1500), attack=.017, release=.15)
        cut("car_switch_click", 0, .052, .7, take=i+1, band=(110, 1500))
        f.reflection((.021, .13), (.064, .09))
    elif k == "petrol_sip":
        cut("hose", 0, 1, 1.08+i*.18, .34, [.583, 2.158, .708][i], end_speed=1.87)
        cut("shot_glue", .013, .27, 1.38, .2, take=i+2)
        cut("hose", .297, .73, .89, .19, [2.67, 1.103, 2.368][i], end_speed=.42)
        cut("tin_hit", .306, .34, u(.47, .61), .19, take=i+1, band=(79, 690))
    elif k == "roof_over":
        cut("tin_hit", 0, .46, .74, take=i+1)
        cut("scrape_loop", 0, .58, .68, .253, .47+i*.83, end_speed=1.47, release=.046)
        cut("knife_scrape", .055, .39, .87, .184, take=i+1)
        at = .245 + i*.012
        cut("land_soft", at, 1, .9, take=i+1)
        for j in range(4):
            cut("car_set_down", at+j*.003, .42, u(.86, 1.25), .203, take=j+1, band=(70, 2100))
    elif k == "acid_line":
        # Mono at the emitter. Speed falls as the stream whips past, then the
        # first drops start corroding the surface just ahead of the damage.
        cut("ink_splat", 0, 1, 1.52, .26, take=i+1, start=.008 if i == 1 else 0)
        cut("hose", 0, .77, 1.67, .42, 5.063+i*.21, end_speed=.57)
        for j in range(8):
            cut("blood_drip_wood", .025+j*.047, .34, 1.73-j*.12, .107,
                take=1+(i+j)%5)
        cut("hose", .352, .51, u(.94, 1.25), .348, 6.32+i*.37, attack=.126, band=(1800, 10900))
        if i < 2:
            # Carry the wet front behind the spit right across the road.
            cut("hose", .012, .99, 1.32, .431, 5.54+i*.32, end_speed=.67,
                band=(160, 4900), attack=.039, release=.132)
        cut("beer_fizz_loop", .482, .32, 1.24, .218, i+.4, attack=.045)
    elif k == "saucer_lock":
        # Spring contact, then a cheap light focussing. A short squeak of
        # servo goes sharp and settles into a narrow band of ballast noise.
        cut("car_switch_click", 0, 1, 1.15, take=i+1)
        cut("lock", .034, .67, 1.37, take=i+1)
        cut("servo_twitch", .057, .65, .61, .22, take=3+i, end_speed=1.31)
        cut("strip_light_flicker", .052, .33, .71, .53, take=1+i, end_speed=1.4)
        cut("saucer_loop", .069, .56, .78, .32, .8+i, end_speed=2.12,
            band=(480, 3400), attack=.039, release=.087)
        cut("saucer_loop", .318, .34, 2.1, .28, 1.23+i, end_speed=1.92,
            band=(780, 3300), attack=.053, release=.13)
    elif k == "whoosh_flip":
        cut("cloth_rustle", 0, .35, 1.65, .21, .03, take=i+1)
        cut("whoosh_heavy", 0, 1, 1.21, .38, take=i+1, end_speed=.71)
        cut("flip", .022, .47, 1.18, .38, take=i+1)
        for j in range(3+i):
            t = .109+.056*j+u(0, .019)
            cut("whoosh_light", t, .45, u(.87, 1.52), .19, take=j+1)
            cut("body_fall", t, .46-.058*j, u(1.43, 1.85), .12,
                take=1+(i+j)%4, band=(150, 3600))
    elif k == "table_jolt":
        # Wire and joint creak come from collapse.gd. The lowest point of
        # its damped oscillation is 163 ms after the wire goes.
        cut("timber", 0, .39, .85, .167, 1.931)
        cut("timber", .132, 1.2, .92, .83, 3.0)
        cut("table_bump", .147, .82, .76, .9, take=1, band=(41, 470), release=.39)
        cut("table_rattle_source", .17, .61, 1.08, .44, 1.73)
        cut("timber", .284, .63, 1.22, .89, 1.915)
        for j, t in enumerate([.21, .256, .316, .393, .443, .57]):
            cut("plastic_clatter", t, .28, u(.68, 1.19), .29, take=1+j%5)
        for j in range(14):
            cut("tooth_tick", .612+.039*j+.002*j*j, .2*.91**j,
                1.46-.037*j, .095, take=j%6+1)
        f.reflection((.029, .21), (.072, -.12), (.14, .065))
    elif k == "fan_loop":
        # floor_things.gd spins five blades at 11 rad/s. Eleven complete
        # turns in 2*pi seconds. The bearing catches once per revolution.
        cut("deskfan", 0, 1, .8, start=.74, band=(39, 1700))
        cut("deskfan", 0, .77, .98, start=1.09, band=(185, 2400),
            envelope=lambda t: 1+.49*np.cos(55*t)+.18*np.sin(11*t))
        for t in .536+np.arange(11)*d/11:
            cut("taxi_meter_tick", t, u(.14, .23), .53, .067, take=2, band=(340, 2300))
        return f.loop()
    else:
        raise KeyError(k)
    return f.finish(k in ("acid_line", "saucer_lock"), strike=1.28 if k == "acid_line" and i < 2 else 1.65)


def register(k, d, count, mix, radius, voices):
    @sfx(k, mix, range_m=radius, voices=voices, pitch_var=0, start=-150, end=-150, out=14,
         bus="room" if k == "table_jolt" else "sfx", loop=k == "fan_loop")
    def takes():
        return [render(k, d, i) for i in range(count)]


for key, spec in SPEC.items():
    register(key, *spec)
