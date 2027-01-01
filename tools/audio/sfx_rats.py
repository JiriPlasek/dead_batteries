"""Residents' Association. Layer the shipped Foley with Sound rat vocals."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt
from sfxlib import SR, sfx

SPEC = dict(sniff=(.5,3,-23), gather=(1.3,1,-15), growl=(.75,4,-22),
    bite=(.2,4,-18), order=(.7,2,-19), aye=(.15,3,-19), carried=(.5,2,-14),
    gallop_loop=(2.4,1,-23), wall=(.9,2,-15), hit=(.4,4,-18),
    objection=(.9,2,-16), spin_loop=(40/11,1,-22), gnaw_loop=(2,1,-22),
    snap=(.4,1,-17), pounce=(.35,2,-18), land=(.5,2,-17),
    hurt=(.25,4,-19), die=(1.3,2,-17), over=(2,1,-15))
HERE = Path(__file__).parent
FOLEY = HERE.parents[1]/'game/assets/audio/sfx'


def render(k,d,i):
    rng = np.random.default_rng(6200+i+10*list(SPEC).index(k))
    u = rng.uniform
    n = round(d*SR)
    t = np.arange(n)/SR
    x = np.zeros(n)
    loop = k.endswith('_loop')

    def add(src,at=0,speed=1,g=1,length=None,start=0,bend=0,take=1):
        path = HERE/'rats62.wav' if src=='call' else FOLEY/f'{src}_{take}.wav'
        a,r = sf.read(path,always_2d=True)
        a = a.mean(1)
        j = round(at*SR)
        s = t[:round((length or d)*SR)]
        pos = (start+s*(speed+bend*s/2))*r
        y = np.interp(pos,np.arange(len(a)),a,right=0)
        y *= np.clip(np.minimum(s/.001,(s[-1]-s)/.009),0,1)
        x[(j+np.arange(len(y)))%n if loop else slice(j,j+len(y))] += (g*y/max(abs(y).max(),1e-6))[:n if loop else n-j]

    def air(lo,hi,env):
        a = sosfilt(butter(2,[lo,hi],fs=SR,btype='band',output='sos'),rng.normal(size=n))
        x[:] += env*a/a.std()

    def board(at,g):
        add('footstep_wood',at,u(.45,.72),g,.42,take=int(rng.integers(1,7)))

    if k=='sniff':
        for a in [0,u(.19,.26)]:
            add('rat_sniff',a,u(.6,.81),1,.21,take=i+1)
            air(620,2900,.21*np.exp(-((t-a-.074)/.045)**2))
    elif k in ('gather','die','objection','carried','hurt','aye'):
        fixed = k=='aye'
        for j in range(5 if k=='carried' else 1):
            speed = .69 if fixed else u(.42,.59)
            bend = dict(objection=.47,die=-.24,hurt=-.75,gather=-.08).get(k,0)
            add('call',j*.008,speed,1,d,.75 if fixed else u(.42,1.04),bend)
            add('rat_squeal',j*.012,speed,.54,d,0,bend,1 if fixed else 1+(i+j)%4)
        if fixed:
            add('rat_step',.009,1,.48,take=i+1)
        if k=='objection':
            add('wire_creak',0,.63,.66)
            add('gib_splat',.12,.49,.32)
        if k=='die':
            x[:] *= np.exp(-t*1.6)
            board(.61,.51)
    elif k=='growl':
        add('rat_growl',0,.51,.5,bend=.38,take=i%3+1)
        for a in np.linspace(0,.69,12)**.82*.91:
            add('rat_bite',a,.54+a,u(.4,.86),.034)
    elif k in ('bite','snap','gnaw_loop'):
        for a in (np.arange(0,d,.137) if loop else [0]):
            add('rat_bite',a,u(.63,1.15),1,.16,take=i%3+1)
            if k!='bite':
                add('gib_splat',a+.018,u(.5,1.3),.94,.34,take=int(rng.integers(1,8)))
        if not loop:
            add('rat_trap_snap',.023,.72 if k=='bite' else .41,.91)
            board(.033,.62)
    elif k in ('order','gallop_loop'):
        for a in (np.arange(0,d,.4) if loop else [0,.28]):
            for b in [0,.074,.19,.24]:
                board(a+b,.84)
                for j in range(5):
                    add('rat_step',a+b+u(0,.05),u(.57,1.23),u(.23,.66),.12,take=j+1)
    elif k=='spin_loop':
        air(85,1480,.21*(1+.86*np.cos(2*np.pi*.55*t)))
        for a in [0,.81,1.72,2.69]:
            add('wire_creak',a,u(.44,.74),.68,1)
            add('whoosh_heavy',a,.65,.82,.95)
        m = round(.03*SR)
        x[:m] += np.linspace(x[-1]-x[0],0,m)
    elif k=='pounce':
        air(1600,5900,.4*np.exp(-8*t))
        for j in range(4):
            add('rat_step',j*.027,u(.71,1.22),.7,take=j+1)
    else:
        a = 1.13 if k=='over' else 0
        if a:
            air(240,1850,.24*np.exp(-1.83*t))
            add('call',0,.36,.33,1.1,1.51)
        board(a,1)
        board(a+.059,.82)
        add('table_creak',a+.02,u(.45,.76),.53)
        air(55,185,.42*np.exp(-abs(t-a)*12))
        if k=='hit':
            add('tin_hit',.052,u(.75,1.15),.75,take=i+1)
        if k=='wall':
            add('gate_shut',0,.87,.94)
            air(1300,5200,.1*np.exp(-abs(t-.23)*4))
            for j in range(14):
                add('rat_step',u(.16,.78),u(1,2),u(.05,.21),.09)
    if not loop:
        x[970:] += .14*x[:-970].copy()
        x *= np.clip((d-t-.003)/.011,0,1)
    return np.tanh(x)


def register(k,d,count,mix):
    @sfx('rats_'+k,mix,range_m=60 if k in ('sniff','gnaw_loop') else 110,
         loop=k.endswith('_loop'),pitch_var=0,start=-150,end=-150,out=28)
    def takes():
        return [render(k,d,i) for i in range(count)]


for key,spec in SPEC.items():
    register(key,*spec)
