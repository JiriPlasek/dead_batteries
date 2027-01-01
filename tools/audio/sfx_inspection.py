"""Landlord inspection. Duration, variants, mix, radius, polyphony."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
from dsp import SR, loop
from sfxlib import sfx

SPEC = dict(
    gas_launch=(.6,3,-17,170,4), gas_fly_loop=(4.5,1,-22,90,6),
    gas_lock=(.3,2,-13,0,1), gas_hit=(1.4,3,-12,170,4),
    inspect_open=(1.2,1,-15,260,1), inspect_charge=(3.4,1,-14,260,1),
    inspect_shot=(1.8,1,-9,260,1), inspect_hit_wall=(1.2,2,-14,170,1),
    inspect_seen_loop=(4.5,1,-19,0,1), mower_out=(1,1,-15,260,1),
    mower_up=(1.8,1,-15,260,1), mower_loop=(4.5,1,-16,260,1),
    mower_cut=(.5,3,-12,90,1), mower_wall=(1.3,3,-12,260,1),
    mower_down=(1.6,1,-15,260,1), mower_blade=(.6,2,-16,170,1),
    mower_blade_loop=(4.5,1,-19,170,2))


def render(k,d,i):
    rng = np.random.default_rng(6500+10*list(SPEC).index(k)+i)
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

    f = u(.89,1.12)
    def decay(a):
        return np.exp(-t/a)

    if k=='gas_launch':
        knock(0,127*f,2,.079)
        knock(.069,98*f,.65,.085)
        x += air(990,7900)*np.clip((t-.085)*110,0,1)*decay(.22)
    elif k=='gas_fly_loop':
        x = (air(830,7400)+.33*tone(1420+65*tone(6)))*(.69+.23*tone(21+4*tone(3))+.1*tone(47))
    elif k=='gas_lock':
        knock(0,1340*f,4,.009)
        knock(.079,1570*f,1.3,.011)
        x += .39*air(2900,9600)*p*(1+.45*tone(80+160*p))
    elif k in ('gas_hit','inspect_shot','inspect_hit_wall'):
        shot = k=='inspect_shot'
        wall = k=='inspect_hit_wall'
        knock(0,420*f if not wall else 169*f,3,.038)
        x += 2*air(950,9800)*decay(.018)+air(46,390 if wall else 210)*decay(.33)
        if shot:
            x += 3*tone(48+90*decay(.03))*decay(.39)+air(250,2600)*decay(.38)
        elif not wall:
            x += 1.8*tone(61+89*decay(.06))*decay(.21)
        for a in sorted(u(.13,d-.06,32)):
            knock(a,u(200,850) if wall else u(940,3200),.32*(1-a/d),.016 if wall else .051)
    elif k=='inspect_open':
        knock(0,245,2,.055)
        x += (.6*tone(152*decay(.4))+.39*tone(301*decay(.4)))*decay(.43)
        x += air(100,1350)*.44*np.exp(-((t-.79)/.22)**2)
        knock(.99,92,1,.057)
    elif k=='inspect_charge':
        hz = 100+716*p**3
        buzz = sum(tone(hz*j+2.7)/j for j in range(1,8))
        x = (.11+p**2)*(.72+.28*tone(2+16*p**3))*(buzz+.35*tone(hz*2)+.18*air(1600,6000))
        x *= np.clip((3.3-t)*110,0,1)
    elif k=='inspect_seen_loop':
        phase = (3*t)%1
        x = (tone(826)+.49*tone(1239)+.16*air(800,2000))*np.sin(np.pi*np.minimum(phase*3,1))**2
    elif k=='mower_out':
        for j in range(6):
            a = .15*j
            x += .45*air(420,4200)*np.exp(-((t-a-.054)/.04)**2)
            knock(a+.105,217-14*j,1.25,.056)
    elif k in ('mower_up','mower_loop','mower_down'):
        src,hz = sf.read(Path(__file__).with_name('mower65.wav'),always_2d=True)
        y = src.mean(axis=1)
        speed = np.ones(n)
        if k=='mower_up':
            speed = .18+.82*p**1.5
            for a in [0,.24,.43,.58]:
                knock(a,80,.92,.046)
        if k=='mower_down':
            speed = np.maximum(.09,1-t/1.53)
            x += .48*air(240,2700)*np.exp(-((t-1.22)/.23)**2)
            knock(1.5,71,2.4,.036)
        motor = np.interp(.5*hz+np.cumsum(speed)*hz/SR,np.arange(len(y)),y)
        chop = (.5+.5*tone(5.5*speed))**3
        x += speed*(.31*motor/motor.std()+(.09+chop)*air(56,510)+.31*tone(198*speed))
    elif k=='mower_blade_loop':
        wobble = tone(4+tone(1))
        x = (.65+.29*wobble)*(tone(573+24*wobble)+.38*tone(1350+53*wobble)+.53*air(620,5200))
    else:
        wall = k=='mower_wall'
        blade = k=='mower_blade'
        knock(0,(142 if wall else 571)*f,3,.32 if wall else .072)
        knock(.012,823*f,.88,.17)
        x += air(460,7400)*(.55+.26*tone(48))*decay(.41 if wall else .096)
        if blade:
            x += (.54*tone(1160-670*p)+air(220,2800))*np.sin(np.pi*p)**2

    if k.endswith('_loop'):
        return loop(np.tanh(x),.5,corr=False)
    if k in ('gas_lock','inspect_shot','mower_cut'):
        x += 6*air(1200,11000)*decay(.002)
    return np.tanh(.75*x)


def register(k,d,count,mix,radius,voices):
    @sfx(k,mix,range_m=radius,voices=voices,loop=k.endswith('_loop'),
         pitch_var=0,start=-180,end=-180,out=40 if k in ('gas_lock','mower_up') else 16,lufs=-12 if k=='inspect_shot' else -16)
    def takes():
        return [render(k,d,i) for i in range(count)]


for key, spec in SPEC.items():
    register(key,*spec)
