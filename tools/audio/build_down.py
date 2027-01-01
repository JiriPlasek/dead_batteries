"""Original cellar scores. Render an extra bar before the loop for filter history."""
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_music as music
import dsp
from dsp import SR


def score(boss, bpm, bars):
    beat = 60 / bpm
    n = round(4 * bars * beat * SR)
    out = np.zeros((n, 2), np.float32)
    rng = np.random.default_rng(49)
    for bar in range(bars):
        def hit(pos, x, gain, pan=0):
            i = round((4 * bar + pos) * beat * SR)
            x = dsp.fade(x, 2, 22) * gain
            out[(i + np.arange(len(x))) % n] += x[:, None] * np.array([1-pan, 1+pan])

        t = np.arange(SR) / SR
        kick = np.sin(2*np.pi*(51*t - 2*np.exp(-42*t))) * np.exp(-10*t)
        for pos in ([0, 1.5, 2.75] if boss else [0, 2.5]):
            hit(pos, kick, .85 if pos == 0 else .58)
        grit = rng.normal(size=SR)
        clang = sum(np.sin(2*np.pi*f*t) for f in (371, 613, 1019, 1793))
        if boss:
            snare = dsp.bp(grit, 550, 6300) + .42*np.sin(1170*t)
            for pos in [1, 3]:
                hit(pos, (snare + .14*clang)*np.exp(-19*t), .56, .12)
            for j in range(8):
                hit(j/2, dsp.hp(grit, 6800)*np.exp(-(26 if j%2 else 79)*t),
                    .095 if j%2 else .045, (-1)**j*.39)
            notes = [(0, 0), (.75, 0), (1.5, 6), (2, 5), (2.75, 0), (3.5, 1)]
            if bar % 2:
                notes[-2:] = [(2.5, 3), (3.25, 1), (3.75, -2)]
            if bar % 16 in (10, 11):
                notes = notes[::2]
        else:
            notes = [(0, 0), (1.75, 0), (2.5, (1, -2, 0, 5)[bar//4 % 4])]
            hit(.5, dsp.lp(grit, 230)*np.sin(np.pi*t)**2, .4, .45)
        hit(3.25 if bar%2 else .75, (clang + grit)*np.exp(-7*t),
            .064 if boss else .016, rng.uniform(-.6, .6))
        for pos, pitch in notes:
            f = 46.25 * 2**(pitch/12)
            phase = 2*np.pi*f*t
            drive = np.sin(phase) + .5*np.sin(2.01*phase + .3*np.sin(phase*3))
            if boss:
                drive += .38*np.sin(3.01*phase) + .18*grit*np.exp(-40*t)
            tone = dsp.lp(np.tanh(drive*(4 if boss else 1.6)), 2100 if boss else 265)
            hit(pos, tone*np.exp(-(8 if boss else 3)*t), .49)
            hit(pos+.375, tone*np.exp(-5*t), .08, .55)
        if bar%2 == 0:
            u = np.arange(round(beat*8*SR))/SR
            for side in (-1, 1):
                freq = (138.6 if bar%8 < 6 else 130.81) + side*.27
                hit(0, np.sin(2*np.pi*freq*u)*np.sin(np.pi*u/u[-1])**2, .11, side*.8)
    pre = round(4*beat*SR)
    return music.master(np.concatenate([out[-pre:], out]), ls=pre/SR)


if __name__ == "__main__":
    for key, title, bpm, bars in [("down", "Unlisted Floor", 96, 120),
                                  ("down_boss", "The Tenant", 150, 56)]:
        x = score(key == "down_boss", bpm, bars)
        name = key + ".ogg"
        dsp.write_ogg(str(Path(music.OUT)/name), x, 6.0)
        book = json.loads(Path(music.JSON).read_text(encoding="utf-8"))
        book[key] = dict(file=name, bpm=bpm, loop_start=240/bpm, loop_end=len(x)/SR,
                         db=0.0, title=title, author="Dead Batteries", licence="own work",
                         url="tools/audio/build_down.py")
        music.save(book)
        print(key, len(x)/SR, dsp.peak_db(x), flush=True)
