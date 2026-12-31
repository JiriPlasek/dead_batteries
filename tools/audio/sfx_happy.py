"""Happy hour. The 30-second stereo WAV uses loop2d for transport only."""
import numpy as np
import soundfile as sf
from scipy import signal
from sfxlib import SR, dsp, fade, norm, rate, sfx


def source(key):
    dsp.used.add(key)
    x, sr = sf.read(dsp.find(key), always_2d=True)
    return rate(x.mean(axis=1), sr / SR)


def put(y, at, x):
    i = round(at * SR)
    y[i:i+len(x)] += x[:len(y)-i]


def axis(sec):
    return np.arange(round(sec*SR)) / SR


@sfx("happy_bell", -12, pitch_var=0, voices=1, range_m=900, out=40)
def bell():
    strike = norm(dsp.trim(source("bell_waiter"), -25, -55))
    result = []
    for speed in (.68, .74):
        y = np.zeros(2*SR)
        for t, gain, r in [(0, .9, 1), (.22, .76, .992), (.46, 1, 1.006)]:
            put(y, t, gain*rate(strike, speed*r))
        result.append(fade(y, 0, 240))
    return result


def neon(on):
    t = axis(1.8 if on else .8)
    click = norm(dsp.trim(source("lightswitch19")[441:5100], -24, -45))
    buzz = source("street_buzz2")
    y = .52*np.sin(2*np.pi*(57*t + 4*(1-np.exp(-35*t))))*np.exp(-19*t)
    put(y, 0, rate(click, .54 if on else .35))
    for i, at in enumerate([.05,.20,.30,.45] if on else [.04,.11,.19,.28]):
        tick = fade(rate(click, 1.15+.16*i)[:1500], 0, 9)
        put(y, at, .47*tick)
        b = norm(buzz[(6+i)*SR:(8+i)*SR])
        if on:
            put(y, at, .26*fade(b[:1750], 1, 24))
            put(y, at+.24, .33*tick)
            put(y, at+.24, .31*fade(b, 360, 0))
        else:
            put(y, 0, .25*fade(b[:round(at*SR)], 0, 14))
    if not on:
        y += .22*np.sin(2*np.pi*(122*t-52*t*t))*np.exp(-4*t)
    return [fade(y, 0, 750 if on else 300)]


@sfx("neon_on", -19, pitch_var=0, voices=1, bus="ui", out=12)
def start():
    return neon(True)


@sfx("neon_off", -18, pitch_var=0, voices=1, bus="ui", out=12)
def stop():
    return neon(False)


@sfx("happy_tune", -16, pitch_var=0, voices=1, loop=True)
def waltz():
    y = np.zeros((30*SR, 2))
    beat = 60/144
    rng = np.random.default_rng(16)

    def organ(at, midi, duration, gain, pan):
        t = axis(duration)
        phase = 2*np.pi*440*2**((midi-69)/12)*(t+.00046*np.sin(3.9*(at+t)))
        wave = np.sin(phase)+.36*np.sin(2*phase)+.16*np.sin(3*phase)+.08*np.sin(4*phase)
        x = fade(wave*(.72+.28*np.exp(-14*t)), 5, min(85, duration*310))
        put(y, at, gain*x[:,None]*[1-pan,1+pan])

    chords = dict(C=(48,55,60,64), F=(53,57,60,65), G=(55,59,62,65),
                  A=(57,57,60,64), D=(50,57,62,65), E=(52,56,59,62))
    # Six eighth-note slots per measure. Dashes hold, dots rest.
    melody = ("E-GAEC G---E. F-AD-F B--AG. E-GAEC A--GF. D-FB-A G---.. "
              "A-CBAG E--DE. F-ADFA B---G. A-CBAG E-F#E. D-FEDB G---.. "
              "E-GAEC G---E. F-AD-F B--AG. A-GE-C F-ED-A B-DG-B C-----").split()
    notes = dict(zip("CDEFGAB#", [72,74,76,77,79,81,71,78]))
    for bar, (key, line) in enumerate(zip("CCDGAFGG" "AEDGACDG" "CCDGAFGC", melody)):
        at = bar*1.25
        final = bar == 23
        root, *triad = chords[key]
        organ(at, root, .94 if final else .32, .62, -.04)
        for j in ([0] if final else [0,1,2]):
            pos = at+j*beat
            if j or final:
                for n in triad:
                    organ(pos, n, .96 if final else .19, .21, -.23)
            t = axis(.19)
            drum = (.66*np.sin(2*np.pi*(114*t+2*(1-np.exp(-60*t))))*np.exp(-24*t)
                    if not j else .12*rng.normal(size=len(t))*np.exp(-32*t))
            put(y, pos, fade(drum, .4, 25)[:,None])
        for j, note in enumerate(line):
            if note in notes:
                holds = len(line[j+1:])-len(line[j+1:].lstrip("-"))
                organ(at+j*beat/2, notes[note], (holds+1)*beat*.45, .55, .16)
    y = signal.sosfilt(signal.butter(8, 100, 'highpass', fs=SR, output='sos'), np.tanh(y), axis=0)
    y[-SR//3:] *= np.linspace(1,0,SR//3)[:,None]
    return [y*dsp.g(-16-dsp.loud_mean(y))]
