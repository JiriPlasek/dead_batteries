"""Crop Duster. Duration, variants, mix, radius, polyphony."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
from dsp import SR, loop
from sfxlib import sfx

SPEC = dict(engine_loop=(7,1,-32,260,1), bell=(.7,3,-13,120,2),
    creak=(1.3,2,-21,60,1), cough=(.3,3,-15,120,3), oil_loop=(7,1,-23,120,1),
    hiss=(.9,1,-16,120,1), spray_loop=(7,1,-24,120,1), prop=(.4,2,-17,60,2),
    band=(.9,1,-14,260,1), line=(1.4,1,-15,260,1), dive=(3,1,-17,260,1),
    plough=(2.4,1,-16,260,1), wing=(.7,2,-17,120,2), reel=(6.5,1,-20,260,1))


def render(k,d,i):
    rng = np.random.default_rng(6400+10*list(SPEC).index(k)+i)
    u = rng.uniform
    n = round(SR*d)
    t = np.arange(n)/SR
    p = t/d
    x = np.zeros(n)

    def air(lo,hi):
        y = signal.sosfilt(signal.butter(3,[lo,hi],'band',fs=SR,output='sos'),rng.normal(size=n))
        return y/y.std()

    def tone(f):
        return np.sin(2*np.pi*np.cumsum(np.broadcast_to(f,t.shape))/SR)

    def knock(at,f,a,tau):
        j = round(at*SR)
        s = t[:min(n-j,round(7*tau*SR))]
        y = sum(w*np.sin(6.283*f*r*s) for r,w in [(1,1),(2.31,.6),(4.13,.3)])
        x[j:j+len(s)] += a*np.exp(-s/tau)*(y+.45*rng.normal(size=len(s))*np.exp(-5*s/tau))

    if k in ('engine_loop','dive'):
        src,hz = sf.read(Path(__file__).with_name('motor64.wav'),always_2d=True)
        y = src.mean(axis=1)
        speed = .51 if k=='engine_loop' else .55+.99*p
        x = np.interp(np.cumsum(np.broadcast_to(speed,t.shape))*hz/SR+hz,np.arange(len(y)),y)
        x /= x.std()
        if k=='dive':
            x = (.16+p**2)*(x+.63*p*air(120,3900)+.38*tone(270+680*p**2))
        else:
            x = signal.sosfilt(signal.butter(8,2250,fs=SR,output='sos'),x)
    elif k=='bell':
        f = 1140*u(.98,1.02)
        for r,a,b in [(1,1,6),(1.008,.32,7),(2.63,.65,10),(4.51,.35,18),(6.1,.19,32)]:
            x += a*tone(f*r)*np.exp(-b*t)
        knock(0,680,.55,.009)
    elif k=='cough':
        x = (air(70,490)+tone(u(130,160)*np.exp(-6*t)))*np.exp(-16*t)
        knock(0,112,3,.035)
        knock(u(.08,.13),185,1.1,.024)
    elif k in ('band','line'):
        thin = k=='line'
        f = 690+1600*p**1.4 if thin else 68+210*np.exp(-21*t)
        x = sum(tone(f*r)/r for r in range(1,7))*np.exp(-3*p)
        knock(0,870 if thin else 190,1,.014)
        x += .35*air(700,4700)*np.exp(-100*(p-.31)**2)
    elif k=='oil_loop':
        x = air(45,355)*(1+.24*tone(7+3*tone(.65)))+.16*air(500,2300)
        for at in u(0,d,90):
            knock(at,u(500,1900),u(.1,.6),.003)
    elif k in ('spray_loop','hiss'):
        x = air(2300,10800)*(.5+.1*tone(13+4*tone(.8)))+.25*air(460,2050)
        if k=='hiss':
            x *= .11+p**1.6
            for at in u(.48,.88,16):
                knock(at,u(900,1250),.32,.009)
            knock(.86,410,1,.026)
        else:
            x += .18*air(1400,6000)*air(30,90)
    elif k=='reel':
        at = 0
        while at<d:
            knock(at,470+75*at,1-at/7,.014)
            knock(at+.009,1130,.4*(1-at/7),.006)
            at += .32/(1+at**1.7)
    elif k=='prop':
        for j in range(4):
            knock(j*.061,u(150,210),1,.026)
            knock(j*.061+.004,u(710,830),.48,.041)
    elif k=='creak':
        knock(0,178,.32,.035)
        x += .15*air(900,4700)*np.sin(np.pi*p)
        for at in sorted(u(0,d,52)):
            knock(at,148+at*116,u(.1,.65),.027)
        for offset in (0,17):
            x += .23*tone(190+offset+150*p+4*tone(12))*np.sin(np.pi*p)**2
    else:  # wing fracture or a sliding box
        slide = k=='plough'
        x = (.32*air(750,6800)+(.6 if slide else .1)*air(80,480))*(1-p)
        knock(0,160,1.8,.046)
        for at in u(0,d,160 if slide else 48):
            knock(at,u(220,1650),u(.1,.85)*(1-at/d),u(.002,.021))
        if slide:
            knock(2.21,132,1.45,.05)
    if k.endswith('_loop'):
        return loop(x,.55)
    if k in ('dive','hiss'):
        x *= np.clip((d-t-.006)/.009,0,1)
    return np.tanh(.75*x)


def register(k,d,count,mix,radius,voices):
    @sfx('duster_'+k,mix,range_m=radius,voices=voices,loop=k.endswith('_loop'),
         pitch_var=0,start=-150,end=-150,out=2 if k=='dive' else 16)
    def takes():
        return [render(k,d,i) for i in range(count)]


for key, spec in SPEC.items():
    register(key,*spec)
