"""Patches for Surge XT, all our own: pads, plucks, stabs, an acid line, basses, a toy keyboard. Notes are (midi, velocity, start s, length s)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
import surge  # noqa: E402
from core import SR, chorus, eq, hz  # noqa: E402


def _saw3(det=0.14, vo=6, o2=1, l2=0.5, o3=-1, l3=0.6):
    return dict(a_osc1_type="classic", a_osc1_param5=det, a_osc1_param6=vo, a_osc2_type="classic", a_osc2_octave=o2, a_osc2_param5=det * 0.8, a_osc2_param6=max(1, vo - 2), a_mute_o2=0, a_level_o2=l2,
                a_osc3_type="classic", a_osc3_octave=o3, a_osc3_param5=det * 0.4, a_osc3_param6=2, a_mute_o3=0, a_level_o3=l3, a_volume=0.6)


PATCH = {
    "pad": dict(_saw3(0.16, 6, 1, 0.35, -1, 0.5), a_filter1_type="lp24", a_filter1_cutoff=26.0, a_filter1_resonance=0.08, a_filter1_keytrack=0.4, a_env1_attack=-1.4, a_env1_release=-0.5, a_env1_sustain=0.9, a_vca_velsense=-12.0, a_drift=0.3),
    "strings": dict(_saw3(0.11, 5, 1, 0.55, 0, 0.6), a_osc3_param0=-1.0, a_osc3_param1=0.32, a_filter1_type="obxd4", a_filter1_cutoff=34.0, a_filter1_resonance=0.05, a_filter1_keytrack=0.5, a_env1_attack=-2.6, a_env1_release=-1.2, a_env1_sustain=0.95,
                    a_lowcut=-22.0, a_vca_velsense=-10.0, a_drift=0.35),
    "pluck": dict(_saw3(0.12, 5, 1, 0.6, -1, 0.35), a_filter1_type="lp24", a_filter1_cutoff=2.0, a_filter1_resonance=0.18, a_filter1_envmod=46.0, a_filter1_keytrack=0.5, a_env2_decay=-2.9, a_env2_sustain=0.0, a_env2_release=-3.0,
                  a_env1_decay=-1.9, a_env1_sustain=0.0, a_env1_release=-2.6, a_vca_velsense=-14.0),
    "spark": dict(a_osc1_type="fm2", a_osc1_param0=0.35, a_osc1_param1=4, a_osc1_param2=0.18, a_osc1_param3=7, a_osc2_type="classic", a_osc2_octave=1, a_mute_o2=0, a_level_o2=0.25, a_osc2_param5=0.1, a_osc2_param6=4, a_filter1_type="hp12", a_filter1_cutoff=2.0,
                  a_env1_decay=-2.2, a_env1_sustain=0.0, a_env1_release=-2.0, a_volume=0.7, a_vca_velsense=-14.0),
    "stab": dict(_saw3(0.18, 4, -1, 0.7, 0, 0.5), a_osc3_pitch=0.09, a_filter1_type="obxd4", a_filter1_cutoff=8.0, a_filter1_resonance=0.32, a_filter1_envmod=38.0, a_filter1_keytrack=0.3, a_env2_decay=-2.6, a_env2_sustain=0.05, a_env1_decay=-1.7, a_env1_sustain=0.0,
                 a_env1_release=-3.5, a_ws_type=24, a_ws_drive=2.0, a_vca_velsense=-8.0),
    "reese": dict(a_osc1_type="classic", a_osc1_param5=0.22, a_osc1_param6=3, a_osc2_type="classic", a_osc2_pitch=0.13, a_mute_o2=0, a_level_o2=0.9, a_osc3_type="sine", a_osc3_octave=-1, a_mute_o3=0, a_level_o3=0.7, a_filter1_type="ladder", a_filter1_cutoff=-3.0,
                  a_filter1_resonance=0.15, a_env1_attack=-5.0, a_env1_release=-3.0, a_ws_type=41, a_ws_drive=6.0, a_volume=0.6),
    "super": dict(_saw3(0.17, 7, 1, 0.6, 0, 0.55), a_osc3_param0=-1.0, a_osc3_param1=0.42, a_filter1_type="obxd4", a_filter1_cutoff=40.0, a_filter1_resonance=0.08, a_filter1_envmod=22.0, a_filter1_keytrack=0.4, a_env2_decay=-2.4, a_env2_sustain=0.35,
                  a_env1_attack=-7.5, a_env1_decay=-2.0, a_env1_sustain=0.8, a_env1_release=-3.4, a_ws_type=41, a_ws_drive=4.0, a_vca_velsense=-6.0, a_drift=0.2),
    "toy": dict(a_osc1_type="fm2", a_osc1_param0=0.22, a_osc1_param1=3, a_osc1_param2=0.10, a_osc1_param3=11, a_osc2_type="sine", a_osc2_octave=1, a_mute_o2=0, a_level_o2=0.3, a_env1_attack=-8.0, a_env1_decay=-0.4, a_env1_sustain=0.0, a_env1_release=-0.8, a_drift=1.2,
                a_volume=0.8, a_vca_velsense=-12.0),
    "organ": dict(a_osc1_type="sine", a_osc2_type="sine", a_osc2_octave=1, a_mute_o2=0, a_level_o2=0.6, a_osc3_type="sine", a_osc3_octave=-1, a_mute_o3=0, a_level_o3=0.8, a_ws_type=41, a_ws_drive=6.0, a_env1_attack=-5.0, a_env1_release=-2.5, a_volume=0.6),
    "vox": dict(_saw3(0.15, 6, 0, 0.5, -1, 0.5), a_filter1_type="bp12", a_filter1_cutoff=8.0, a_filter1_resonance=0.35, a_filter2_type="bp12", a_filter2_cutoff=20.0, a_filter2_resonance=0.45, a_env1_attack=-1.8, a_env1_release=-0.8, a_drift=0.4, a_volume=0.9),
}
ACID = dict(a_osc1_type="classic", a_osc1_param0=0.0, a_osc2_type="classic", a_osc2_param0=-1.0, a_mute_o2=0, a_level_o2=0.35, a_filter1_type="diode", a_filter1_cutoff=-10.0, a_filter1_resonance=0.86, a_filter1_envmod=38.0, a_env2_decay=-3.0, a_env2_sustain=0.0, a_env2_release=-4.0,
            a_env1_decay=-1.8, a_env1_sustain=0.4, a_env1_release=-5.0, a_ws_type=41, a_ws_drive=9.0, a_polymode=4, a_portamento=-5.0, a_volume=0.7)


def play(name, notes, sec, cut=None, tail=0.0, bpm=174.0, mod=(("velocity", "a_filter1_cutoff", 10.0),), **more):
    """cut: automation of the first filter: [(second, semitones from A 440)]."""
    p = dict(ACID if name == "acid" else PATCH[name])
    p.update(more)
    a = {}
    if cut:
        n = int(sec * 200)
        c = np.interp(np.arange(n) / 200, [q for q, _ in cut], [q for _, q in cut])
        a = {"A Filter 1 Cutoff": (np.clip(c, -60, 70) + 60) / 130.0}
    if "a_filter1_type" not in p:
        mod = ()
    x = surge.play(p, [(m, v, max(0.0, t), l) for m, v, t, l in notes], sec + tail, mod=tuple(mod), auto=a, bpm=bpm)
    return x


def acid(steps, step_s, sec, cut=None, **k):
    """steps: list of (midi or None, accent 0/1, slide 0/1)."""
    notes = []
    for i, s in enumerate(steps):
        if s is None or s[0] is None:
            continue
        m, acc, sl = s
        notes.append((m, 120 if acc else 78, i * step_s, step_s * (1.08 if sl else 0.55)))
    return play("acid", notes, sec, cut, mod=(("velocity", "a_filter1_envmod", 26.0), ("velocity", "a_filter1_cutoff", 8.0)), **k)
