"""Underground machinery, warnings and demolition. Seconds, takes, mix, metres."""
from pathlib import Path
import numpy as np
from scipy import signal
import soundfile as sf
from sfxlib import SR, sfx

SPEC = dict(
    down_siren=(3.5,1,-14,0), blast_door=(2.4,1,-16,150), gate_shut=(.8,1,-17,45),
    turret_servo=(4,1,-30,45), turret_sees=(.5,1,-16,45), turret_shot=(.15,4,-21,45),
    tins_fall=(1.6,3,-18,90), tin_hit=(.2,4,-22,45), pusher_loop=(5,1,-23,45),
    down_wire_snap=(.35,2,-16,45), wire_blast=(.9,2,-15,90), mine_tick=(.05,2,-23,45),
    mine_blast=(.8,3,-16,90), press_hiss=(.4,2,-17,45), press_slam=(.5,3,-17,90),
    lights_die=(1.6,1,-18,45), lights_back=(.9,1,-18,45), flood_loop=(6,1,-25,45),
    next_please=(.7,1,-19,45), air_low=(.4,1,-17,0),
    round_door_roll=(5,1,-22,90), ram_burst=(.9,2,-15,90),
    switch_hit=(.5,1,-18,60), side_door_up=(.9,2,-19,60))
LOOPS = {'turret_servo','pusher_loop','flood_loop','round_door_roll'}


def render(k,d,i):
    rng = np.random.default_rng(4800+i+100*list(SPEC).index(k))
    u = rng.uniform
    n = round(d*SR)
    cross = SR//2 if k in LOOPS else 0
    t = np.arange(n+cross)/SR
    x = np.zeros_like(t)
    sin = lambda f: np.sin(2*np.pi*f*t)

    def grain(lo,hi):
        sos = signal.butter(2,[lo,hi],'bandpass',fs=SR,output='sos')
        a = signal.sosfilt(sos,rng.normal(size=len(t)))
        return a/a.std()

    def strike(at,f,tau,g):
        j = round(at*SR)
        s = t[:min(len(x)-j,round(8*tau*SR))]
        f *= u(.96,1.04)
        modes = sum(a*np.sin(2*np.pi*f*r*s) for r,a in
                    [(1,1),(1.61,.52),(2.73,.34),(4.19,.18)])
        x[j:j+len(s)] += g*(modes*np.exp(-s/tau)+rng.normal(size=len(s))*.42*np.exp(-s/.002))

    def motor(freq,amp):
        phase = np.cumsum(freq)*2*np.pi/SR
        x[:] += amp*(np.sin(phase)+.43*np.sin(2*phase)+.22*np.sin(3*phase))

    if k == 'round_door_roll':
        wheel,sr = sf.read(Path(__file__).with_name('roll63.wav'),always_2d=True)
        x = signal.resample_poly(wheel.mean(1),SR,sr)[SR//4:SR//4+len(t)]
        x += x.std()*(.37*grain(105,410)+.12*grain(900,2300)*sin(2.7)**8)
    elif k == 'ram_burst':
        strike(0,690,.047,1.3)
        strike(.023,375,.082,.72)
        x += .49*grain(1450,4650)*np.interp(t,[0,.03,.19,.48,.7],[0,1,.71,.13,0])
        drop = u(.43,.56)
        strike(drop,147,.105,1.35)
        strike(drop+.106,283,.069,.48)
    elif k == 'switch_hit':
        strike(0,318,.037,.97)
        strike(.056,592,.026,1.23)
        for a in [.058,.074,.093]:
            x += .63*grain(2700,5100)*np.exp(-abs(t-a)/.004)
        strike(.108,444,.048,.29)
    elif k == 'side_door_up':
        motor(186+110*t,.106*np.clip((.8-t)*16,0,1))
        x += .085*grain(630,1770)*np.clip((.78-t)*8,0,1)
        for a in .74*np.linspace(0,1,13+i)**.86:
            strike(a,u(730,920),.024,u(.31,.59))
            strike(a+.012,473,.015,.21)
        strike(.776,226,.043,.86)
    elif k == 'flood_loop':
        water,sr = sf.read(Path(__file__).with_name('down_water.wav'),always_2d=True)
        x = signal.resample_poly(water.mean(1),SR,sr)[SR//2:SR//2+len(t)]
    elif k == 'down_siren':
        speed = np.interp(t,[0,.4,1.2,1.9,2.6,3.5],[.21,.67,.98,1,.76,.14])
        for f in (454,576):
            motor(f*speed+2*sin(4),speed**1.5)
        x += .09*grain(140,920)*speed
    elif k in ('turret_servo','blast_door','pusher_loop','gate_shut'):
        speed = .25+.75*abs(sin(.5))
        if k == 'turret_servo':
            motor(180+245*speed,.35*speed)
            x += grain(500,1650)*.15*speed*(1+.35*sin(36))
        elif k == 'pusher_loop':
            x += grain(48,260)+grain(580,1260)*(.33+.17*sin(.8))
            for a in u(0,5.4,220):
                strike(a,u(200,850),.014,u(.1,.6))
        else:
            stop = d-.28
            if k == 'blast_door':
                motor(112+13*sin(.7),.46*(t<stop))
                for a in np.arange(0,stop,.073):
                    strike(a,350,.022,.45)
            x += (grain(65,380)+.28*grain(970,2300))*np.clip((stop-t)*30,0,1)*(.18+.21*t/stop)
            strike(stop,78,.091,3)
            strike(stop+.028,304,.063,1.5)
    elif k in ('mine_blast','wire_blast','turret_shot','press_slam'):
        decay,band = {'mine_blast':(.13,580),'wire_blast':(.16,1120),
                      'turret_shot':(.028,760),'press_slam':(.071,330)}[k]
        x += grain(50,band)*np.exp(-t/decay)+grain(1400,5600)*np.exp(-t/(decay*.22))
        motor(58+125*np.exp(-t/.017),1.2*np.exp(-t/decay))
        if k == 'press_slam':
            strike(.005,152,.104,2)
            strike(.047,510,.05,.8)
        if k == 'mine_blast':
            for a in u(.04,.67,63):
                strike(a,u(460,2200),.006,.33*np.exp(-3*a))
        if k == 'wire_blast':
            for a in (.103,.209,.312):
                x[round(a*SR):] += .32*x[:-round(a*SR)].copy()
    elif k == 'tins_fall':
        for a in rng.triangular(0,.29,1.24,50):
            f = u(420,1090)
            for j in range(5):
                strike(a+.31*(1-.63**j),f,.031,.68**j)
        x += grain(240,750)*.15*np.exp(-t)
    elif k == 'tin_hit':
        strike(0,682,.037,1)
        strike(.004,251,.024,1.3)
        strike(.011,1760,.021,.55)
    elif k == 'down_wire_snap':
        strike(0,3110,.009,1.4)
        motor(u(1980,2180)+510*np.exp(-t/.03),np.exp(-t/.073))
    elif k == 'mine_tick':
        strike(0,3640,.004,1)
        strike(.009,1480,.006,.42)
    elif k == 'turret_sees':
        strike(0,871,.026,1)
        strike(.046,520,.019,.7)
        motor(690+1220*t/d,.53*np.minimum(1,t*7))
    elif k == 'press_hiss':
        x += (grain(2600,6200)+.38*grain(500,1240))*np.exp(-t/u(.13,.21))
        strike(0,493,.021,1)
    elif k == 'lights_die':
        motor(95-51*t,np.clip(1-t,0,1)*(.7+.3*sin(13)))
        for a in (.01,.08,.16,.25,.36,.51,.73):
            strike(a,108,.04,1)
        for a in (.89,1.01,1.22,1.47):
            strike(a,1210,.022,.84)
    elif k == 'lights_back':
        strike(0,119,.082,2)
        strike(.063,391,.054,1)
        for a in (.21,.28,.48,.54):
            strike(a,1760,.013,.51)
        x += (.21*sin(100)+.085*grain(2800,4700))*np.clip((t-.18)*4,0,1)
    elif k == 'next_please':
        for a,f in [(0,968),(.304,725)]:
            motor(f+6*sin(8),np.where(t>=a,np.exp(-(t-a)/.136),0))
        x = np.tanh(1.7*x)
    elif k == 'air_low':
        breath = np.sin(np.pi*t/d)**.65
        motor(825-205*t+14*sin(16),breath)
        x += .44*grain(780,2280)*breath
    else:
        raise KeyError(k)

    if cross:
        angle = np.linspace(0,np.pi/2,cross)
        x[:cross] = x[:cross]*np.sin(angle)+x[n:]*np.cos(angle)
        return x[:n]
    dry = x.copy()
    for delay,g in [(.023,.16),(.061,-.09),(.114,.064)]:
        j = round(delay*SR)
        x[j:] += g*dry[:-j]
    return np.tanh(x)


def register(k,d,count,mix,radius):
    @sfx(k,mix,range_m=radius,loop=k in LOOPS,pitch_var=0,start=-150,end=-150,voices=4)
    def takes():
        return [render(k,d,i) for i in range(count)]


for key, spec in SPEC.items():
    register(key,*spec)

