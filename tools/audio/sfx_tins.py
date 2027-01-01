"""Best Before 1987. The metal leads, the contents catch up late."""
import numpy as np
from scipy import signal
from dsp import SR

from foley import Foley
from sfxlib import sfx

# Seconds, variants, level before the gain in beans1987.gd.
SPEC = dict(creak=(.8, 1, -21), tip=(.5, 1, -21), topple=(.7, 4, -20),
            join=(.25, 2, -21), open=(.9, 2, -18), wakes=(2.2, 1, -18),
            roll_loop=(5, 1, -26), ram=(.9, 2, -16), climb=(1.4, 2, -16),
            wind=(1.25, 2, -16), coil=(1.5, 2, -16), squeeze=(.9, 2, -18),
            hit=(.5, 3, -18), off=(.8, 3, -18), hiss=(1.3, 2, -20),
            burst=(1.3, 3, -19), spit=(.4, 3, -21), splat=(.5, 3, -20),
            tear=(1.8, 1, -17), last=(.7, 1, -22), swell=(2.15, 1, -20),
            whistle_loop=(3.5, 1, -25), finale=(3, 1, -18))
FAR = {"wakes", "tear", "finale", "climb", "coil", "open"}
FOUR = {"topple", "join", "burst", "splat"}
WARN = {"ram", "climb", "wind", "coil", "hiss", "swell"}


def render(k, d, i):
    loop = k.endswith("_loop")
    f = Foley(d + (.5 if loop else 0), 198700 + list(SPEC).index(k)*10 + i)
    cut, u = f.cut, f.u
    r = u(.91, 1.07)
    v = i + 1

    def rim(at, gain, rate, dur=.22, stroke=None):
        j = f.rng.integers(4) if stroke is None else stroke
        cut("sheet", at, gain, rate, dur, [.843, 3.433, 4.042, 4.943][j],
            band=(90, 5100), release=dur*.34)

    def drum(at, gain, rate=.86, dur=.55, which=0):
        cut("barrel", at, gain, rate*r, dur, [1.14, 2.648, 3.291, 4.969][which],
            band=(38, 1560), release=dur*.4)

    def wet(at, gain, speed=.7, dur=.4):
        cut("beans", at, gain, speed, dur, u(.29, .47), band=(73, 3500), release=.06)

    def rain(at, end, count):
        cut("beans", at, .63, .85, end-at, 1.66, release=(end-at)*.4)
        for t in sorted(u(at, end, count)):
            a = (t-at)/(end-at)
            cut("blood_drip_wood", t, (.3-.19*a)*u(.55, 1), u(.61, 1.64), .135,
                take=int(f.rng.integers(1, 7)))

    def grind(at, gain, length, low, high, start=2.6, **kwargs):
        cut("strain", at, gain, low, length, start, end_speed=high, band=(95, 3600), **kwargs)

    def peel(at, length, speed, gain):
        # A long rip catches on the rolled seam, a succession of short tears.
        cut("tear_metal", at, gain, speed, length, take=v, end_speed=speed*1.17)
        for t in np.arange(0, length-.035, .031):
            cut("sheet", at+t, gain*u(.15, .41), speed*u(.76, 1.27), .066,
                u(3.41, 3.64), band=(350, 5700))

    if k == "creak":
        rim(0, .34, .47)
        grind(0, .74, .66, .35, .59, 3.68, release=.07)
        cut("wire_creak", 0, .75, .74, .668, .95, release=.046)
        drum(.32, .53, .62, .31)
    elif k == "tip":
        cut("knife_scrape", 0, .78, .58, .47, .24, end_speed=.77)
        cut("scrape_loop", 0, .56, .65, .35, 1.31)
        peel(.027, .31, .68, .47)
        rim(.333, 1, .77, .16)
    elif k == "topple":
        drum(0, 1, [.82, .98, 1.14, .91][i], .53, i)
        cut("roadkill_thump", 0, .68, .64*r, .29, take=2*v)
        rim(.006, .77, [.41, .32, .55, .38][i], .16, i)
        wet([.109, .051, .133, .08][i], [.38, .68, .47, .54][i], u(.41, .73), .35)
        if i in (0, 2):
            cut("scrape_loop", .049, .32, .57, .258, 1.15+i, end_speed=.24)
        else:
            rim(.155+.021*i, .34, u(.35, .6), .18)
    elif k == "join":
        rim(0, 1, .62, .115, i)
        rim(.027+.01*i, .53, .81, .087, 3-i)
        cut("worm_squelch", .021, .81, .99, .21, take=v)
    elif k == "open":
        cut("beer_open", 0, .86, .51*r, .43, take=v)
        drum(0, 1, 1.1, .33)
        cut("pinhole", 0, .45, .5, .314, .98, release=.189)
        cut("tear_metal", .058, .82, .63, .57, take=v, end_speed=1.31)
        peel(.071, .47, .63*r, .62)
        cut("beans", .406, .91, .68*r, .48, 1.551)
    elif k == "wakes":
        # The second lid opens at this instant. Let the body answer it.
        rim(0, .58, .77, .31, 2)
        for j in range(12):
            t = j*.104
            grind(t, .21+.032*j, .68, u(.27, .54), u(.29, .48), u(1.2, 4.5),
                  attack=.066, release=.23)
            rim(t, .16+.022*j, u(.24, .38), .28)
        drum(.89, 1.21, .94, .64)
        cut("beans", 1.41, 1, .49, .78, 1.5)
        cut("hose", 1.48, .82, .68, .71, 2.17, end_speed=.49)
    elif k == "roll_loop":
        cut("roll63", 0, .85, .79, start=.51, band=(42, 1410))
        cut("barrel", 0, .73, .55, start=2.48, band=(45, 870))
        for t in np.arange(.08, 5.5, .5):
            rim(t, u(.21, .4), u(.28, .42), .14)
            drum(t+.012, .69, 1.04, .31, 2)
            wet(t+.242, u(.26, .49), u(.4, .67), .27)
    elif k == "ram":
        # The bellows collapse in four closing gaps and kick back.
        rim(0, 1, .51*r, .19, i)
        for j, t in enumerate([0, .185, .313, .401, .457]):
            drum(t, .59, .83+j*.12, .17, j%4)
            rim(t+.019, .56, .39+j*.11, .13)
        drum(.526, 1.21, .91)
        cut("scrape_loop", .489, .78, .46, .404, .31+i, end_speed=1.5)
        wet(.601, .32)
    elif k == "climb":
        rim(0, 1, .83, .154, 2)
        for j, t in enumerate([0, .27, .53, .78, .99, 1.18]):
            speed = .37 + j*.145
            cut("scrape_loop", t, .54, speed, .194, u(.16, 3.13), end_speed=speed*1.41)
            rim(t+.036, .58, speed, .2, (i+1)%4)
            cut("bullet_impact_dirt", t+.07, .39, speed, .135, take=1+j%3)
    elif k == "wind":
        rim(0, 1, 1.04*r, .24, 0)
        if i == 1:
            cut("strain", .023, .56, .62, .56, 1.34, end_speed=.72, attack=.055, release=.153)
        grind(0, .61, d, .51*r, .88, 3.65, envelope=lambda t: .41+t**2)
        peel(0, d, .46, .71)
        for t in np.linspace(.08, 1.19, 17):
            rim(t, u(.12, .31), .49+.37*t, .106)
        cut("wire_creak", 0, .76, .52, d, .29, take=v, end_speed=1.43)
        cut("strain", .23, .46, .29, d-.23, 2.45, end_speed=.48, attack=.14)
    elif k == "coil":
        drum(0, 1, 1.17, .4)
        rim(0, 1, .33, .36, 1)
        for j, t in enumerate([0, .65, 1.13]):
            cut("roll63", t, .63+.25*j, .42+j*.24, .69, .76+i+j, end_speed=1.08+j*.18,
                band=(112, 700+j*750), attack=.05, release=.12)
            grind(t, .46+.2*j, .67, .42+j*.18, .21+j*.14, 4.48, attack=.07)
            rim(t+.14, .5, .28+j*.14, .33)
    elif k == "squeeze":
        for j in range(7):
            rim(.012*j, .67, u(.27, .77), .38)
        cut("tear_metal", 0, .81, .51, .54, take=v+2)
        drum(.116, 1.4)
        cut("beans", .217, .99, 1.31, .68, 1.49)
        cut("hose", .226, .47, .86, .42, 5.35)
    elif k == "hit":
        drum(0, 1, .95, .4, i)
        rim(0, .92, .37*r, .31)
        cut("crash_heavy", .016, .85, 1.29, .43, take=v)
        cut("tin_hit", .031, .45, 1.56, take=v)
    elif k == "off":
        rim(0, .79, .58*r)
        cut("tear_metal", 0, .9, .8*r, .53, take=v+2)
        peel(0, .356, .88*r, .86)
        cut("pinhole", .162, .32, .62, .279, .96)
        drum(.328, 1.16, 1.04)
        rim(.345, 1, .69, .43)
        wet(.395, .72)
    elif k == "hiss":
        rim(0, .58, 1.27, .116, 1)
        cut("pinhole", 0, .835, .73, .74, 1.69+i*.47, end_speed=.52,
            band=(810, 7600), attack=.023, release=.43)
        cut("pinhole", 0, .73, .5, d, 1.36, end_speed=.74, band=(1570, 1640),
            envelope=lambda t: (.17+t)*(.72+.28*np.cos(t*(9+1.4*i))))
        cut("pinhole", 0, 1, .48*r, d, .96, end_speed=.92,
            envelope=lambda t: (.24+t)*(.72+.28*np.cos(t*(9+1.4*i))))
        cut("whoosh_heavy", .315, .61, .49, .53, take=v)
        cut("whoosh_heavy", .873, .88, .75, .41, take=v+2)
    elif k in ("burst", "finale"):
        big = k == "finale"
        drum(0, 1.39, .82, .75)
        cut("explosion_medium", 0, .78 if big else .54, .77 if big else 1.11*r,
            1.72 if big else .79, take=4 if big else v, band=(41, 2450))
        rim(0, 1, .68, .39)
        rim(.033, .73, .37, .88 if big else .43)
        cut("beans", .053, 1.04, .48 if big else .84, .83, 1.523)
        rain(.316, 2.23 if big else 1.22, 87 if big else 24)
        if big:
            cut("sheet", .031, .58, .32, 1.16, 4.916, release=.38)
            cut("barrel", .073, .68, .67, 1.45, 1.12, release=.48)
            rim(.903, .44, .81)
            # The lid hits the ceiling, then wobbles to a stop on the floor.
            for j in range(10):
                rim(2.359+.54*(1-.74**j), .47*.81**j, .95+.04*j, .098, 1)
            cut("bullet_casing_drop", 2.364, .24, .81, .54, take=4)
    elif k == "spit":
        cut("worm_squelch", 0, .95, .74*r, .31, take=v)
        wet(0, 1, 1.46, .28)
        cut("hose", .054, .51, .8, .31, 2.14+i*.073, end_speed=1.91)
        rim(.015, .26, .42, .17)
    elif k == "splat":
        cut("gib_splat", 0, .82, .7, .39, take=v+2)
        cut("roadkill_thump", 0, .72, .66, .28, take=v)
        cut("beans", 0, 1, .76*r, .46, 1.694+i*.021)
        rain(.173, .46, 6)
    elif k == "tear":
        drum(0, 1.32)
        cut("tear_metal", 0, .98, .83, .71, take=5)
        for j in range(9):
            rim(.041*j, .64, u(.39, .91), .238)
        peel(.041, .732, .63, 1.06)
        grind(.08, .46, .64, .44, .68, 3.69)
        grind(.11, .51, .65, .92, .74, 4.68)
        cut("knife_scrape", .084, .94, 1.12, .71, take=3, end_speed=.67)
        for j, t in enumerate([.768, 1.136]):
            drum(t, .64, 1+j*.21, .41, j+1)
            cut("pinhole", t, .49, .22+j*.13, .59, 1.31, attack=.071, release=.32)
            wet(t+.068, .38, .48+j*.21, .58)
    elif k == "last":
        rim(0, .86, .68, .53)
        cut("barrel", .055, .71, 1.38, .642, 3.27, end_speed=.89)
        cut("sheet", .116, .38, .54, .54, 5.279, release=.16)
    elif k == "swell":
        rim(0, 1.38, .93, .187, 1)
        grind(0, .61, d, .22, .58, 2.72)
        for j, t in enumerate(2.11*(1-np.linspace(1, .05, 14)**1.89)):
            drum(t, .61, .81+.041*j, .264, j%4)
            rim(t+.009, .39+.018*j, u(.35, .63)+.028*j, .237)
    elif k == "whistle_loop":
        cut("pinhole", 0, 1, .634, start=.84)
        # The same steam excites a narrow slot that flutters under pressure.
        # Let the game do the long pitch rise.
        b, a = signal.iirpeak(1670, 62, fs=SR)
        slot = signal.lfilter(b, a, f.x)
        t = f.t
        pos = t + .00063*np.sin(41*t) + .0013*np.sin(17*t) + .00021*np.sin(72*t)
        f.put(np.interp(pos, t, slot), 0, 1.16)
    else:
        raise KeyError(k)
    if loop:
        return f.loop()
    f.reflection((.033, .19), (.067, -.115), (.102, .067))
    if k == "creak":
        f.x[f.t > .729] = 0
    if k == "hiss" or (k == "wind" and i == 1):
        return f.finish(True, drive=1.39, strike=1.24 if k == "hiss" else 1.1)
    return f.finish(k in WARN)


def register(k, d, count, mix):
    # The old limiter left the second wind 0.406 dB lower. Keep its 200 ms mix.
    @sfx("tins_"+k, mix, range_m=130 if k in FAR else 90, voices=4 if k in FOUR else 2,
         rel=[0, -.406] if k == "wind" else None,
         loop=k.endswith("_loop"), pitch_var=0, start=-150, end=-150, out=9)
    def takes():
        return [render(k, d, i) for i in range(count)]


for key, spec in SPEC.items():
    register(key, *spec)
