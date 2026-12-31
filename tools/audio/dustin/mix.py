"""One line of the desk per channel. lufs: how loud the channel is by itself; everything else is order of the boxes: box, eq, wide, level, auto, sends, duck, group."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boxes  # noqa: E402
import core  # noqa: E402
from core import SR, comp, eq, g, stereo  # noqa: E402

ott = lambda d, **k: (lambda x: boxes.ott(x, d, **k))  # noqa: E731
press = lambda thr=-6, ratio=3, att=5, rel=90: (lambda x: comp(x, thr, ratio, att, rel))  # noqa: E731
warm = lambda d, b=0.08: (lambda x: core.drive(x, d, b, 2.2))  # noqa: E731
wide = lambda a, s=1: (lambda x: x + (core.spread(core.mono(x), a, s) - stereo(core.mono(x))))  # noqa: E731

STRIPS = {
    # --- the floor
    "kick": dict(lufs=-6.0, group="drums", send={"small": -30}, box=[lambda x: core.mono_below(x + (core.spread(core.mono(eq(x, ("hp", 1800, 2))), 0.5, 12, 1800.0) - stereo(core.mono(eq(x, ("hp", 1800, 2))))) * 0.55, 200.0)]),
    "rev": dict(lufs=-17.0, group="drums", send={"plate": -18}, eq=[("hp", 60, 2)]),
    "tom": dict(lufs=-17.0, group="drums", send={"plate": -16}, eq=[("hp", 50, 2)]),
    "tomb": dict(lufs=-19.0, group="drums", send={"hall": -14}, eq=[("hp", 45, 2)]),
    # --- the kit
    "clap": dict(lufs=-17.5, group="kit", send={'plate': -14}, eq=[("hp", 300, 2), ("bell", 2600, 1.5, 0.8)], duck=0.15, back=0.06),
    "hat": dict(lufs=-22.5, group="kit", eq=[("hp", 6000, 2)], duck=0.35, back=0.08, send={"small": -20}),
    "ohat": dict(lufs=-18.8, group="kit", eq=[("hp", 4200, 2), ("bell", 7600, 1.5, 0.8)], duck=0.55, back=0.10, send={"small": -18}),
    "ride": dict(lufs=-21.0, group="kit", eq=[("hp", 3000, 2)], duck=0.45, back=0.10, send={"plate": -20}),
    "metal": dict(lufs=-21.5, group="kit", eq=[("hp", 420, 2), ("bell", 3300, -2, 0.8)], duck=0.35, back=0.09, send={"small": -8, "plate": -16}),
    "snare": dict(lufs=-18.0, group="kit", eq=[("hp", 150, 2)], send={'plate': -14, 'arena': -20}, box=[press(-4, 4, 6, 80)]),
    "crash": dict(lufs=-18.0, group="kit", eq=[("hp", 500, 2), ("bell", 3200, -2, 0.8)], duck=0.62, back=0.14, send={'arena': -15}, ahead=0.012),
    "swell": dict(lufs=-20.0, group="fx", eq=[("hp", 90, 2)], send={"hall": -12}),
    # --- what screams
    "raw": dict(front=True, lufs=-12.3, eq=[("hp", 190, 2), ("bell", 330, -3, 1.0)], duck=0.72, back=0.055, send={"plate": -18, "small": -14}, box=[wide(0.45, 3)], ahead=0.012),
    "siren": dict(lufs=-14.0, eq=[("hp", 300, 2)], duck=0.55, back=0.08, send={"arena": -8, "echo": -14, "hall": -14}, box=[wide(0.4, 6)], ahead=0.02),
    "dread": dict(lufs=-20.0, eq=[("hp", 130, 2), ("bell", 3000, 2, 0.8)], duck=0.85, back=0.15, send={"hall": -8}, box=[ott(0.4)], wide=1.25, ahead=0.035),
    "dreadv": dict(lufs=-20.5, eq=[("hp", 110, 2), ("bell", 320, -3, 0.8), ("bell", 1200, 3, 0.8), ("high", 5000, 4)], duck=0.85, back=0.15, send={"hall": -7}, box=[ott(0.4)], wide=1.2, ahead=0.035),
    "scr": dict(lufs=-15.2, eq=[("hp", 300, 2)], duck=0.15, back=0.06, send={'plate': -13, 'arena': -12, 'echo': -15}, box=[ott(0.25), wide(0.3, 4)]),
    "scr2": dict(lufs=-14.5, eq=[("hp", 360, 2)], duck=0.62, back=0.08, send={"plate": -13, "echo": -15}, box=[ott(0.35)], ahead=0.01),
    "lead": dict(front=True, lufs=-8.6, eq=[("hp", 210, 2), ("bell", 520, -1.5, 0.8), ("bell", 3000, 1.0, 0.7)], duck=0.84, back=0.115, send={'arena': -13, 'plate': -17, 'echo': -16}, box=[ott(0.55)], ahead=0.022),
    "lead2": dict(lufs=-18.5, eq=[("hp", 260, 2), ("bell", 1500, -1.5, 0.8)], duck=0.86, back=0.13, send={'arena': -12, 'echo': -18}, box=[ott(0.3)], wide=1.25, ahead=0.026),
    "counter": dict(lufs=-15.0, eq=[("hp", 380, 2), ("bell", 1900, 1.5, 0.9)], duck=0.78, back=0.12, send={'arena': -10, 'echo': -11}, box=[ott(0.4)], wide=1.2, ahead=0.022),
    "arp": dict(lufs=-22.0, eq=[("hp", 320, 2)], duck=0.85, back=0.16, send={'arena': -12, 'echo': -10}, wide=1.3, box=[ott(0.35)], ahead=0.02),
    "leadf": dict(lufs=-19.0, eq=[("hp", 180, 2)], send={"hall": -8, "echo": -13}),
    # --- throats
    "choir": dict(front=True, lufs=-13.0, eq=[("hp", 110, 2), ("bell", 330, -2.5, 0.8), ("bell", 2700, 1.5, 0.8), ("high", 7000, 3)], send={'hall': -7, 'dark': -18}, box=[press(-2, 2.2, 20, 220)], wide=1.15),
    "choir2": dict(lufs=-15.5, eq=[("hp", 170, 2), ("bell", 350, -4, 0.8), ("bell", 2800, 2.0, 0.8), ("high", 7000, 2)], duck=0.86, back=0.14, send={'arena': -8, 'hall': -15}, box=[ott(0.25)], wide=1.2, ahead=0.03),
    "choirx": dict(lufs=-16.5, eq=[("hp", 200, 2), ("bell", 350, -3, 0.8), ("high", 6000, 4)], duck=0.5, back=0.10, send={'arena': -7, 'plate': -14}, box=[ott(0.5)], wide=1.2),
    "hum": dict(lufs=-24.0, eq=[("hp", 70, 2)], send={"dark": -3, "hall": -8}),
    "whisper": dict(lufs=-27.0, eq=[("hp", 300, 2)], send={"dark": -4, "hall": -6}, group="voice"),
    "voice": dict(lufs=-10.5, group="voice", send={"dark": -16, "plate": -20}, box=[press(-4, 3, 4, 90)]),
    "vox": dict(lufs=-11.5, group="voice", eq=[("hp", 110, 2), ("bell", 2400, 2.5, 0.7)], send={'plate': -17, 'echo': -20}, box=[press(-4, 4, 3, 80)], duck=0.12, back=0.05),
    "sys": dict(lufs=-21.0, group="voice", send={"small": -8, "hall": -13}),
    "crowd": dict(lufs=-16.0, group="voice", eq=[("hp", 220, 2), ("bell", 2500, 2, 0.8)], send={'arena': -6}, duck=0.55, back=0.1, box=[ott(0.4)]),
    # --- the orchestra
    "organ": dict(lufs=-21.5, eq=[("hp", 45, 2), ("bell", 300, -3, 0.8), ("high", 5000, 3)], duck=0.85, back=0.16, send={'hall': -12}, ahead=0.03),
    "organq": dict(lufs=-25.2, eq=[("hp", 38, 2), ("bell", 260, -2, 0.8)], send={"hall": -5, "dark": -9}),
    "strings": dict(lufs=-17.8, eq=[("hp", 60, 2), ("bell", 420, -2, 0.9), ("high", 6000, 3)], duck=0.8, back=0.14, send={'hall': -11}, box=[press(-3, 2, 15, 200)], ahead=0.026),
    "synstr": dict(lufs=-22.5, eq=[("hp", 240, 2)], duck=0.86, back=0.17, send={'arena': -10}, wide=1.35, ahead=0.03),
    "spic": dict(lufs=-19.0, eq=[("hp", 80, 2), ("bell", 350, -2, 0.9), ("bell", 3000, 3, 0.8)], duck=0.7, back=0.11, send={'arena': -10, 'plate': -14}, box=[press(-3, 3, 6, 90)], ahead=0.01),
    "harpsi": dict(lufs=-23.5, eq=[("hp", 300, 2), ("bell", 3800, 2, 0.9)], duck=0.7, back=0.11, send={'arena': -12, 'echo': -15}, box=[press(-4, 3, 4, 80)], ahead=0.01),
    "brass": dict(lufs=-16.5, eq=[("hp", 50, 2), ("bell", 320, -2, 0.9), ("bell", 2600, 3, 0.8)], duck=0.78, back=0.14, send={'hall': -11}, box=[warm(3.0)], ahead=0.026),
    "tutti": dict(lufs=-13.5, eq=[("hp", 40, 2), ("bell", 330, -2, 0.8)], send={'hall': -6}, box=[press(-3, 3, 10, 120)]),
    "timp": dict(lufs=-20.5, eq=[("hp", 50, 2), ("bell", 200, -2, 0.9), ("bell", 2800, 4, 0.8)], send={"hall": -7}),
    "timpx": dict(lufs=-16.0, eq=[("hp", 50, 2)], send={"hall": -6}),
    "solo": dict(lufs=-21.0, eq=[("hp", 180, 2), ("bell", 3200, -1.5, 1.0)], send={"hall": -4, "dark": -14}),
    "lowstr": dict(lufs=-25.0, eq=[("hp", 60, 2)], send={"hall": -6}),
    "pad": dict(lufs=-25.0, eq=[("hp", 160, 2)], send={"hall": -6}, wide=1.4),
    "bells": dict(lufs=-25.0, eq=[("hp", 150, 2)], send={"hall": -3, "dark": -6}),
    # --- the box, the hall, the machine
    "toy": dict(lufs=-16.6, send={"small": -10, "hall": -9, "echo": -20}, group="toy"),
    "toyfx": dict(lufs=-30.0, send={"small": -8, "hall": -14}, group="toy"),
    "air": dict(lufs=-41.0, group="fx"),
    "vac": dict(lufs=-22.0, group="fx", send={"hall": -12}),
    "heart": dict(lufs=-24.0, group="fx", eq=[("hp", 32, 2)]),
    "far": dict(lufs=-29.0, group="fx", send={"dark": 0, "hall": -4}),
    # --- things that happen
    "hit": dict(lufs=-16.0, group="fx", eq=[("hp", 30, 2)], duck=0.7, back=0.16, send={"dark": -16}, ahead=0.02),
    "fx": dict(lufs=-19.0, group="fx", eq=[("hp", 140, 2)], duck=0.78, back=0.15, send={'arena': -14}, ahead=0.02),
    "riser": dict(lufs=-20.5, group="fx", eq=[("hp", 160, 2), ("bell", 3500, -2, 0.7)], duck=0.7, back=0.13, send={'arena': -14}, ahead=0.02),
    "ghost": dict(lufs=-24.0, group="fx", eq=[("hp", 200, 2), ("bell", 2600, 2, 0.8)], wide=1.4, send={"hall": -10}, talk=0.0),
    "throw": dict(lufs=-16.0, group="voice", eq=[("hp", 260, 2), ("lp", 5200, 2)], only_rooms=True, send={"echo": 0, "hall": -8}),
    "broken": dict(lufs=-19.0, group="kit", eq=[("hp", 260, 2), ("bell", 2400, 2, 0.8)], duck=0.45, back=0.07, send={"small": -10, "plate": -16}, box=[press(-4, 4, 3, 60)]),
    # --- the hard techno of the first drop
    "kfar": dict(lufs=-13.5, group="drums"),
    "rumble": dict(lufs=-18.5, group="drums"),
    "acid": dict(lufs=-14.5, eq=[("hp", 170, 2), ("bell", 3000, -1.5, 0.8)], duck=0.7, back=0.09, send={"plate": -17, "echo": -15}, box=[ott(0.3), wide(0.4, 8)], ahead=0.014),
    "hoover": dict(front=True, lufs=-11.0, eq=[("hp", 150, 2), ("bell", 350, -3, 0.9), ("high", 5000, 3)], duck=0.8, back=0.10, send={"arena": -12, "plate": -18}, box=[ott(0.4)], ahead=0.02),
    "stab": dict(lufs=-16.5, eq=[("hp", 180, 2)], duck=0.6, back=0.09, send={"echo": -11, "arena": -10}, wide=1.2, box=[ott(0.3)], ahead=0.015),
    "chant": dict(front=True, lufs=-12.8, eq=[("hp", 90, 2), ("bell", 330, -3, 0.8), ("bell", 1100, 2, 0.8), ("bell", 2800, 2.0, 0.8), ("high", 7000, 2)], duck=0.8, back=0.13, send={"hall": -9, "dark": -19}, box=[ott(0.3)], wide=1.15, ahead=0.03),
    "pedal": dict(lufs=-20.5, eq=[("hp", 38, 2)], duck=0.85, back=0.16, send={"hall": -12}, ahead=0.03),
    "break": dict(lufs=-13.0, group="kit", eq=[("hp", 110, 2)], send={"plate": -13, "small": -12}, box=[press(-4, 4, 4, 70)], duck=0.2, back=0.05),
    "reese": dict(lufs=-16.0, eq=[("hp", 36, 2)], duck=0.7, back=0.10, send={"small": -16}, ahead=0.01),
    # --- small things of the intro and the bridge
    "bip": dict(lufs=-26.0, group="toy", send={"small": -6, "hall": -10}),
    "motor": dict(lufs=-26.0, group="fx", send={"small": -10, "hall": -12}),
    "motor2": dict(lufs=-35.0, group="fx", send={"hall": -12}),
    "walks": dict(lufs=-16.0, group="fx", send={"hall": -12}),
    "wall": dict(front=True, lufs=-12.5, eq=[("hp", 60, 2)], duck=0.55, back=0.12, send={"arena": -14, "hall": -15}, ahead=0.012),
    # --- the finale
    "harpsil": dict(front=True, lufs=-12.5, eq=[("hp", 220, 2), ("bell", 1200, 1.5, 0.8), ("bell", 3500, 2, 0.8)], duck=0.6, back=0.07, send={"arena": -11, "plate": -16}, box=[press(-4, 3, 4, 80), ott(0.3)], ahead=0.01),
    "leadr": dict(lufs=-19.0, eq=[("hp", 300, 2), ("bell", 2200, 1.5, 0.8)], duck=0.8, back=0.085, send={"arena": -12, "echo": -14}, box=[ott(0.3)], ahead=0.018),
}

# what is different in one of the four movements
MOVES = {
    "m1": {"throw": dict(lufs=-8.5), "ghost": dict(lufs=-22.5), "kick": dict(lufs=-6.4), "dread": dict(lufs=-21.0), "vox": dict(lufs=-16.0), "brass": dict(front=True, lufs=-14.5), "chant": dict(lufs=-16.8), "raw": dict(lufs=-10.8), "crowd": dict(lufs=-16.5), "lead": dict(lufs=-13.0), "organ": dict(lufs=-20.5), "strings": dict(lufs=-18.5), "hum": dict(lufs=-23.0), "toy": dict(lufs=-16.0), "motor": dict(lufs=-29.0), "kfar": dict(lufs=-14.5),
           "timpx": dict(duck=0.3, back=0.08), "tutti": dict(lufs=-14.5)},
    "m2": {"riser": dict(lufs=-22.0), "throw": dict(lufs=-8.5), "ghost": dict(lufs=-18.0)},
    "m3": {"kick": dict(lufs=-7.5), "choir": dict(lufs=-17.5, duck=0.6, back=0.15), "crash": dict(lufs=-21.0), "brass": dict(front=True, lufs=-12.5, duck=0.6), "wall": dict(lufs=-17.0), "dread": dict(lufs=-23.0), "dreadv": dict(lufs=-24.0),
           "raw": dict(lufs=-10.5), "spic": dict(lufs=-18.0), "bells": dict(lufs=-20.0), "choir2": dict(lufs=-14.5), "toy": dict(lufs=-19.0),
           "clap": dict(lufs=-15.5), "snare": dict(lufs=-17.0), "ride": dict(lufs=-24.0), "voice": dict(lufs=-13.0), "riser": dict(lufs=-22.0)},
    "m4": {"throw": dict(lufs=-7.0), "ohat": dict(lufs=-20.0), "choir": dict(lufs=-13.0, duck=0.72, back=0.12, ahead=0.026), "brass": dict(lufs=-15.0), "organ": dict(lufs=-20.0), "harpsi": dict(lufs=-21.0), "strings": dict(lufs=-17.5), "voice": dict(lufs=-11.0), "toy": dict(lufs=-19.0), "lead2": dict(lufs=-15.5), "crowd": dict(lufs=-18.5)},
}


def table(move=None):
    out = {k: dict(v) for k, v in STRIPS.items()}
    for k, v in MOVES.get(move, {}).items():
        out[k].update(v)
    return out
