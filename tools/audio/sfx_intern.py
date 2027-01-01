"""Intern machine. Original display tones, Sound motor and project Foley."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt
from sfxlib import SR, sfx

SPEC = dict(beep_punch=(.25,1,-12), beep_lift=(.35,1,-12), beep_both=(.5,1,-12),
    beep_coffee=(.5,1,-12), beep_help=(.4,1,-13), beep_no=(.8,1,-10),
    beep_yes=(1.6,1,-10), count=(.2,1,-13), boot=(1.6,1,-17), step=(.6,4,-17),
    servo=(.6,3,-21), hatch=(.5,2,-14), bump=(.9,2,-16), power_down=(1.5,1,-16),
    hum_loop=(4,1,-27), servo_loop=(3,1,-23), swing=(.25,2,-17), punch=(1,2,-10),
    tug=(.35,3,-17), lift=(2,1,-18), drop=(.5,3,-15), coffee=(1,1,-16),
    spin=(3.2,1,-16), page=(.35,3,-19), boom=(2.6,1,-10), eject=(.7,1,-14),
    chute=(.4,1,-17), land=(.25,1,-20), run=(.08,4,-23), caught=(.5,1,-16), gone=(.5,1,-16))
HERE = Path(__file__).parent
FOLEY = HERE.parents[1]/'game/assets/audio/sfx'


def render(k,d,i):
    rng = np.random.default_rng(6100+i+10*list(SPEC).index(k))
    u = rng.uniform
    n = round(d*SR)
    t = np.arange(n)/SR
    x = np.zeros(n)
    loop = k.endswith('_loop')

    def add(src,at=0,speed=1,g=1,length=None,start=0,bend=0,take=1):
        path = HERE/'motor64.wav' if src=='call' else FOLEY/f'{src}_{take}.wav'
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

    def tone(a,l,f,g,bend=0,edge=.015):
        s=t-a
        p=2*np.pi*s*(f+.5*bend*s)
        w=np.clip(np.minimum(s/.002,(l-s)/edge),0,1)
        x[:] += g*w*(np.sin(p)+.21*np.sin(2*p)+.09*np.sin(3*p))

    def burst(a,width,g,lo=250,hi=4600):
        air(lo,hi,g*np.exp(-((t-a)/width)**2))

    v=u(.86,1.14)
    if k.startswith('beep'):
        seq=dict(punch=[(0,.23,470)],lift=[(0,.13,780),(.16,.18,1170)],
            both=[(0,.16,470),(.18,.12,780),(.32,.17,1170)],
            coffee=[(0,.48,1460),(.09,.4,1830,-1850)],
            help=[(0,.09,935),(.21,.18,1050)],
            no=[(j*.267,.19,1280-j*280) for j in range(3)],
            yes=[(j*.533,.44,720+j*280) for j in range(3)])
        for a,l,f,*b in seq[k[5:]]:
            tone(a,l,f,.52,*b,edge=.08 if k.endswith(('help','coffee')) else .014)
            if k.endswith(('no','yes')):
                tone(a,l,f+43,.41)
        if k.endswith('coffee'):
            x *= np.exp(-3*t)
    elif k=='count':
        burst(.006,.005,.5,1800,8500)
        tone(0,.18,1670,.57,edge=.15)
    elif loop:
        spectrum=np.fft.rfft(rng.normal(size=n))
        freq=np.fft.rfftfreq(n,1/SR)
        fan=np.fft.irfft(spectrum*((freq>=170)&(freq<=1700)))
        x += .12*fan/fan.std()
        for f in [188,284,376,751] if k=='hum_loop' else [335,508,1016]:
            x += .09*np.sin(2*np.pi*f*t+(.12 if k=='hum_loop' else 11)*np.sin(2*np.pi*t/d))
        if k=='servo_loop':
            x *= .8+.19*np.cos(4*np.pi*t/d)
    elif k in ('boot','power_down','servo','tug','spin'):
        rise=k=='boot'
        shape=t/d if rise else 1-t/d if k=='power_down' else np.sin(np.pi*t/d)
        add('call',0,.82*v,.4,d,.4)
        phase=2*np.pi*np.cumsum(v*(200+shape*(220 if k=='tug' else 560)))/SR
        x += shape*(.24*np.sin(phase)+.1*np.sin(2.04*phase))
        air(260,2400,.13*shape)
        if rise:
            add('switch_on',0,1,.8)
            add('car_switch_click',.14,.86,.6)
            tone(.3,.23,1180,.45)
        elif k=='power_down':
            tone(.05,1.36,990,.38,-560,.91)
            x *= 1-t/d
        elif k=='tug':
            add('plastic_break',.22,.68*v,.7)
            x *= .8+.2*np.sin(180*t)
        elif k=='spin':
            air(140,920,.38*(.5+.5*np.cos(np.cumsum(2*np.pi*(1+5*shape)/SR)))**4)
            x += .1*shape*np.sin(3.1*phase)
    elif k in ('step','punch','boom'):
        scale={'step':.52,'punch':1,'boom':2.6}[k]
        x += .94*np.sin(2*np.pi*(48*t+2.7*(1-np.exp(-35*t))))*np.exp(-11*t/scale)
        air(42,185,.48*np.exp(-5*t/scale))
        if k=='step':
            add('footstep_concrete',0,.51*v,.82,take=i+1)
            tone(.065,.18,235*v,.23,-420,.14)
            burst(.25,.13,.12)
            x *= np.clip((d-t-.014)/.05,0,1)
        else:
            add('crash_heavy',0,.76*v,.9)
            air(160,720,.26*np.exp(-2*t/scale))
            for j in range(9):
                add('plastic_break',u(.04,.79)*scale,u(.55,1.4),.45/(1+j*.2),.24)
            if k=='boom':
                add('window_break',.12,.66,.85)
                add('glass_tinkle',1.18,.79,.51)
    elif k=='swing':
        burst(.139,.052,.42,150,1290)
        burst(.121,.048,.12)
        tone(.004,.176,480*v,.2,-1700,.06)
    elif k=='lift':
        add('switch_on',0,1,.7)
        tone(.04,1.96,585,.25)
        tone(.04,1.96,877,.15)
        air(540,3700,.13*np.minimum(1,t*3))
    else:
        layers=dict(
            hatch='car_switch_click switch_hit press_hiss', bump='plastic_hit tin_hit cloth_rustle',
            drop='wire_snap footstep_concrete crash_light', coffee='bottle_hit dustin_spit spark_plug_hit',
            page='cloth_rustle paper_shot', eject='press_hiss window_break',
            chute='cloth_rustle wire_snap', land='footstep_concrete footstep_concrete',
            run='footstep_concrete', caught='dustin_spit worm_hiss', gone='wire_snap')
        for j,name in enumerate(layers[k].split()):
            a=([0,.17,.46] if k=='coffee' else [0,.072,.16])[j]
            add(name,a,v*(.62 if k in ('bump','hatch','drop') else 1.38 if k in ('run','land','caught') else 1),.85-.15*j)
        if k=='hatch':
            tone(.1,.31,580,.31,2100,.13)
            burst(.31,.14,.18,160,960)
        elif k=='bump':
            burst(.02,.09,.38,145,410)
            burst(.48,.22,.07)
            for a in [.32,.43,.5]:
                add('car_switch_click',a,u(.6,1.3),.25)
        elif k=='drop':
            tone(.084,.27,390*v,.22,-680,.22)
        elif k=='coffee':
            for j in range(16):
                burst(u(.44,.94),u(.002,.02),.26,1400,9200)
        elif k=='gone':
            tone(0,.47,940,.29,3200,.37)
            burst(.14,.11,.14,1800,6500)
        elif k=='caught':
            tone(0,.091,230,.38,4200,.054)
            burst(.18,.08,.19,610,1420)
        elif k=='chute':
            burst(.064,.045,.45,160,610)
        else:
            burst(.03,d*.29,.16,940,5300)
    if not loop and k not in ('punch','boom','step'):
        x=sosfilt(butter(5,125,fs=SR,btype='high',output='sos'),x)
    if not loop:
        x *= np.clip(np.minimum(t/.001,(d-t-.002)/.009),0,1)
    return np.tanh(x)


def register(k,d,count,mix):
    distance=130 if k.startswith('beep') or k in ('count','punch','boom') else 50 if k in ('run','land','page','hum_loop','servo_loop') else 100
    @sfx('intern_'+k,mix,range_m=distance,loop=k.endswith('_loop'),pitch_var=0,start=-150,end=-150,out=8)
    def takes():
        return [render(k,d,i) for i in range(count)]


for key,spec in SPEC.items():
    register(key,*spec)
