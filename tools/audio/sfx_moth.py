"""A moth at toy scale. Felt for the body, canvas for the air, tissue for the skin."""
import numpy as np

from foley import Foley
from sfxlib import sfx, SR

SPEC = dict(loop=(5.4, 1, -32), wind_up=(1.05, 2, -16), beat=(1.2, 2, -17),
            shake=(1.1, 2, -17), dust_loop=(4, 1, -29), hit=(1.4, 3, -17),
            dies=(2.5, 1, -20), lands=(2, 1, -15))
FAR = {"beat", "hit", "dies", "lands"}


def render(k, d, i):
    loop = k.endswith("loop")
    f = Foley(d + (.9 if k == "loop" else .5 if loop else 0), 199400+10*list(SPEC).index(k)+i)
    u, cut = f.u, f.cut
    r = u(.89, 1.07)

    def cloth(t, gain, rate, length=.63):
        cut("felt", t, gain, rate, length, .813, band=(39, 1950), release=.13)
        cut("sail", t, .65*gain, rate, length, u(1.43, 3.18), attack=.038, release=.23)
        cut("cloth_rustle", t+.036, .37*gain, rate*.97, length, take=int(f.rng.integers(1, 8)))

    def gust(t, gain, length, speed, take):
        cut("whoosh_heavy", t, gain, speed, length, take=take, band=(42, 2200), release=.14)

    def dust(t, gain, length):
        cut("scales", t, gain, .69, length, u(3.21, 4.12), attack=.046, release=length*.22)
        cut("scales", t, .88*gain, .38, length, 4.43, band=(490, 5700), attack=.1, release=length*.32)

    if k == "loop":
        cut("sail", 0, .35, .84, start=.78, band=(50, 1210))
        cut("scales", 0, .12, .32, start=.21)
        # One more stroke for the equal-power overlap.
        for j in range(7):
            t = j*.9
            cloth(t+.022, u(.76, 1), u(.49, .62))
            gust(t, .73, .79, u(.46, .59), j%4+1)
            cut("sail", t+.462, .43, .86, .354, u(2.24, 4.68), attack=.051, release=.097)
            cut("scales", t+u(.41, .56), u(.065, .13), u(.44, .68), .32, u(.38, 1.87), attack=.074, release=.11)
        # Encode from the lull before a stroke, clear of the flutter.
        return np.roll(f.loop(.9), round(.084*SR))
    if k == "dust_loop":
        cut("scales", 0, .91, .86, start=3.31, band=(640, 11600))
        cut("scales", 0, .64, .48, start=4.04, band=(180, 6400))
        cut("scales", 0, .38, .56, start=3.67, band=(730, 5400))
        cut("sail", 0, .105, 1.18, start=1.04, band=(210, 510))
        return f.loop()
    if k == "wind_up":
        # A leading dry catch and a reverse gust. Strain follows the intake
        # and stays high until the last few milliseconds.
        cut("paper_burst", 0, .45, .81*r, .233, take=i+1, band=(510, 5900))
        cut("scales", 0, .61, .49, .65, [.57, .923][i], attack=.039, release=.29)
        cut("sail", 0, .37, .62, .69, [2.18, 1.73][i], attack=.044, release=.32)
        cut("sail", 0, .78, .67, d, 1.38+.37*i, end_speed=1.46,
            envelope=lambda t: .15+t**1.4)
        cut("scales", 0, .62, .39, d, .86, end_speed=1.14, envelope=lambda t: .3+t)
        cut("bills_tear", .587, .45, .53, .46, take=i+1)
        air = Foley(d, i)
        air.cut("whoosh_heavy", 0, .91, .37, d, .04, take=i+2)
        air.cut("felt", 0, 1, .61, d, .837)
        f.put(air.x[::-1], 0, .91, attack=.14, release=.004)
    elif k == "beat":
        # Start inside the gust. The moving air and the sail fill together.
        cut("felt", 0, 1.24, .61*r, .79, .871, band=(45, 2050))
        cut("paper_burst", 0, .41, .67, .334, take=i+1, band=(260, 4100))
        cut("felt", .04, .27, .42, .91, 5.112, release=.22)
        cut("sail", 0, 1.31, .49, .65, [1.713, 2.18][i], band=(48, 1800), release=.39)
        cut("whoosh_heavy", 0, 1.29, .41*r, .81, [.107, .042][i], take=1+i,
            band=(42, 2200), release=.36)
        cut("sail", .057, .84, .68, 1.11, 3.64+i*.11, attack=.12, release=.46)
        dust(.29, .22, .89)
    elif k == "shake":
        cut("scales", 0, .85, .55*r, d, 1.17, end_speed=1.18)
        if i == 1:
            cut("scales", .012, .87, .87, .46, .71, attack=.034, release=.122)
        cut("cloth_rustle", 0, .67, .94, .46, start=.056, take=6)
        for j, t in enumerate(1.046*(1-np.linspace(1, .05, 14)**1.56)):
            cut("scales", t, u(.46, .91), .52+j*.043, .115, u(.37, 2.01))
            cut("sail", t, .57, u(.92, 1.37), .088, u(2.71, 3.67), release=.043)
    elif k == "hit":
        cloth(0, .91, .53*r)
        cut("fist_on_table", 0, 1, .64*r, .61, take=i+1)
        cut("body_fall", .008, .71, .76, .68, take=i+1, band=(49, 1290))
        cut("scales", .092, .52, .76, .57, 1.63+i*.067)
        cut("bills_tear", .143, .46, .54*r, take=i+2)
        for j in range(6):
            t = .397+j*.158+u(0, .086)
            cut("plastic_clatter", t, u(.17, .36), u(.62, 1.09), .31, take=1+(i+j)%5)
            cut("footstep_wood", t+.01, .22, .86, .34, take=j+1)
    elif k == "dies":
        for j, t in enumerate([0, .44, .702]):
            cloth(t, 1-.22*j, .55-.057*j)
            gust(t, .81-.23*j, .61, .57, j+1)
        cut("sail", .772, .68, .68, 1.61, 3.43, end_speed=.37, release=.68)
        cut("felt", .94, .78, .31, 1.52, 5.138, end_speed=.21, release=.49)
        dust(1.04, .3, 1.43)
    elif k == "lands":
        cut("table_bump", 0, .91, .81, 1.91, take=2, band=(38, 590), release=.58)
        cut("body_fall", 0, .72, .43, 1.07, take=3, band=(47, 970))
        for j in range(3):
            cloth(.053*j, 1-.16*j, u(.29, .52), .93)
        gust(.118, .75, 1.08, .31, 3)
        dust(.064, .44, 1.91)
        cut("table_creak", .29, .29, 1.24, 1.56, take=2, band=(84, 923), release=.51)
    else:
        raise KeyError(k)
    f.reflection((.048, .11), (.081, .06))
    if k == "wind_up":
        return f.finish(True, drive=1.23, strike=1.18)
    if k == "beat" or (k == "shake" and i == 1):
        return f.finish(True, strike=1.23)
    return f.finish(k == "shake")


def register(k, d, count, mix):
    @sfx("moth_"+k, mix, range_m=260 if k in FAR else 150, voices=2 if k == "hit" else 1,
         loop=k.endswith("loop"), lufs=-22 if k == "dust_loop" else None, pitch_var=0, start=-150, end=-150, out=9)
    def takes():
        return [render(k, d, i) for i in range(count)]


for key, spec in SPEC.items():
    register(key, *spec)
