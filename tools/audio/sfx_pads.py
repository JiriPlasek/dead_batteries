"""AUD-0044. Jump pad Foley and resonances."""
from pathlib import Path
import numpy as np
import soundfile as sf
from dsp import SR, norm
from sfxlib import sfx


def source(i, t):
    x, sr = sf.read(Path(__file__).with_name(f'pad{i}.wav'))
    return norm(np.interp(t*sr, np.arange(len(x)), x.mean(axis=1), left=0, right=0))


@sfx('mattress_spring', -15, voices=4, range_m=90, pitch_var=0, start=-150, end=-150)
def springs():
    t = np.arange(round(.9*SR))/SR
    u = t-.08
    takes = []
    for i, speed in enumerate((.81, .92, .86, .98)):
        y = source(0, .27927+speed*u)
        y += .22*source(0, .27927+(.73+i*.03)*(u-.021))
        y += .12*np.sin(2*np.pi*(84+i*6)*u)*np.exp(-abs(u)*14)
        takes.append(y)
    return takes


@sfx('weightless_throw', -19, voices=3, range_m=90, pitch_var=0, start=-150, end=-150)
def throws():
    t = np.arange(round(1.2*SR))/SR
    takes = []
    for i in range(3):
        air = source(2, .4+t*(.68+.12*i))
        loose = source(1, .93+(t-.48-.08*i)*(.84+i*.11))
        envelope = (1-np.exp(-t/.028))*np.cos(np.pi*t/2.4)
        takes.append(envelope*(air+.38*np.tanh(5*loose)))
    return takes


@sfx('weightless_hum_loop', -32, voices=3, range_m=24, pitch_var=0, loop=True)
def hum():
    t = np.arange(7*SR)/SR
    # Overlap the decaying plate with a staggered copy, keeping both ends periodic.
    y = np.zeros_like(t)
    for offset in (0, 3.5):
        u = (t+offset)%7
        y += source(2, .75+u)*(1+u)**1.4*np.sin(np.pi*u/7)**2
    phase = 2*np.pi*t/7
    y = .36*norm(y)+np.sin(421*phase)+.23*np.sin(632*phase)+.1*np.sin(1001*phase)
    for at, f in ((1.2, 830), (1.34, 1090), (5.5, 720)):
        u = np.maximum(0, t-at)
        y += .12*np.sin(2*np.pi*f*u)*np.exp(-28*u)
    return [y]
