"""AUD-0043. Struck modes of a common case, levers, coins and sales bell."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from dsp import SR, norm, lp, loop, bell_tone
from sfxlib import sfx

# takes, seconds, mix, metres
SPEC = dict(bell=(2,1.1,-13,180), loop=(1,5,-25,90), step=(6,.12,-24,55),
            land=(3,.7,-16,90), hop=(3,.3,-20,55), drawer=(4,.6,-18,130),
            tick=(1,.1,-21,130), gone=(1,.8,-16,180), spring=(2,.9,-15,180),
            **{'break':(2,2,-13,180)}, bits=(5,.25,-26,55))


def render(k, seconds, seed):
    r = np.random.default_rng(seed)
    u = r.uniform
    x = np.zeros(round(seconds*SR))

    def put(at, y, gain):
        i = round(at*SR)
        z = x[i:i+len(y)]
        z += gain*norm(y[:len(z)])

    def strike(at, f, decay, gain, grit=.35):
        d = min(seconds-at, 8*decay+.04)
        modes = [(1,1,1),(1.011,.32,.82),(2.68,.64,.65),(4.19,.41,.42),
                 (5.87,.26,.38),(8.2,.23,.23),(11.7,.18,.18)]
        y = bell_tone(f, d, modes, decay, int(u(1,999999)), .00028)
        t = np.arange(len(y))/SR
        tap = lp(r.normal(size=len(t)), min(13000,1300+f*6))
        put(at, y + grit*norm(tap)*3*np.exp(-t/min(.012,decay)), gain)

    def keys(a,b,n,g):
        for at in u(a,b,n):
            strike(at,u(440,1510),u(.005,.017),g*u(.45,1),.85)

    def coins(a,b,n,g):
        for at in u(a,b,n):
            strike(at,u(1980,4820),u(.027,.095),g*u(.4,1),.13)

    def release(at, duration, gain):
        for p in np.linspace(0,1,26):
            strike(at+duration*p**1.55,u(240,390),.022,gain*(1-.55*p))
        t = np.linspace(0,1,round((seconds-at)*SR))
        put(at,lp(r.normal(size=len(t)),1700)*np.sin(np.pi*t)**2,gain*1.6)

    body = u(88,124)
    if k == 'loop':
        raw, sr = sf.read(Path(__file__).with_name('till_source.wav'))
        bed = resample_poly(raw.mean(axis=1),SR,sr)
        x += .8*norm(loop(bed[SR//4:SR//4+round(5.5*SR)],.5,False))
        for i in range(30):
            a = i/6+.004
            strike(a,u(195,230),.014,.29)
            keys(a+.02,a+.09,3,.14)
            if i%2 == 0:
                coins(a+.03,a+.07,2,.075)
        return x
    if k == 'step':
        strike(0,body,.021,1,1.3)
        strike(.002,body*2.7,.011,.44)
        keys(.035,.06,2,.23)
    elif k == 'bits':
        f = u(275,1370)
        strike(0,f,.043,1,.75)
        strike(u(.073,.13),f,.025,.31)
    elif k == 'tick':
        strike(0,830,.013,1,.88)
        strike(.003,1590,.04,.32)
    elif k == 'land':
        strike(0,body*.64,.098,1,1)
        strike(.026,179,.068,.68)
        keys(.012,.29,34,.32)
        coins(.06,.48,31,.19)
    elif k == 'hop':
        for a in (0,u(.028,.052)):
            strike(a,body,.04,.9)
            release(a,.098,.24)
    elif k in ('bell','drawer'):
        sale = k == 'bell'
        strike(0,480,.023,1.22,.97)
        keys(.014,.092,6,.29)
        strike(.106 if sale else .036,1590,.34 if sale else .088,.94 if sale else .39,.055)
        a = .21 if sale else .055
        keys(a,a+.12,14,.2)
        strike(a+.123,body*1.6,.054,.72)
        if sale:
            keys(.67,.79,9,.21)
            strike(.8,body,.062,.92)
        else:
            coins(.16,.47,21,.29)
    elif k == 'gone':
        strike(0,1550,.031,.8)
        strike(.087,636,.054,.63)
        keys(.18,.31,12,.21)
        strike(.32,body,.06,1)
        strike(.433,298,.062,.75)
    elif k == 'spring':
        strike(0,body,.074,1)
        release(.015,.32,.58)
        strike(.318,72,.084,.93)
    else:
        strike(0,69,.13,1,1.4)
        keys(0,.35,45,.43)
        for a in u(.01,.56,12):
            strike(a,u(118,335),.073,.52,.8)
        release(.115,.32,.34)
        for i,a in enumerate((.32,.61,.8,.91,.98)):
            strike(a,1590,.16,.7/(1+i))
        coins(.19,.89,168,.23)
        coins(.9,1.81,32,.16)
    return x


def register(k,n,d,mix,dist):
    @sfx('till_'+k,mix,voices=4 if k in ('bits','step') else 2,range_m=dist,
         pitch_var=0,loop=k=='loop',start=-90,end=-100)
    def takes():
        return [render(k,d,4300+i) for i in range(n)]


for name, spec in SPEC.items():
    register(name,*spec)
