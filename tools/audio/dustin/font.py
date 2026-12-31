"""Instruments out of the sound font MuseScore_General (MIT; Frank Wen, Michael Cowgill, S. Christian Collins), played into a file by FluidSynth
(LGPL, only a tool here). Used for one thing: recorded human voices on "ah" and "oh" that stand behind the choir which sings the words."""
import glob
import os
import subprocess
import sys
import tempfile

import mido
import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402
from core import DL, SR, keep, rng  # noqa: E402

SF = os.path.join(DL, "musescore_general", "MuseScore_General.sf3")
AAH, OOH = 52, 53
TPB = 960                                                     # at 120 BPM: 1920 ticks per second


def play(program, notes, sec, seed=1, desks=4, cents=9.0, late=0.012, width=0.9, attack=0, release=0, peak=True):
    """notes: [(midi, velocity 1..127, start s, length s)] -> stereo, peak 1. desks: how many players, each a little out of tune, out of time and in his own place."""
    notes = [tuple(round(float(q), 4) for q in n) for n in notes]

    def make():
        exe = glob.glob(os.path.join(DL, "fluidsynth", "app", "**", "fluidsynth.exe"), recursive=True)[0]
        r = rng(seed)
        mid = mido.MidiFile(ticks_per_beat=TPB)
        head = mido.MidiTrack()
        head.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
        mid.tracks.append(head)
        for d in range(desks):
            c = d if d < 9 else d + 1
            tr = mido.MidiTrack()
            mid.tracks.append(tr)
            place = 0.0 if desks == 1 else 2.0 * d / (desks - 1) - 1.0
            ev = [(0, 0, mido.Message("program_change", channel=c, program=program)), (0, 0, mido.Message("control_change", channel=c, control=7, value=100)),
                  (0, 0, mido.Message("control_change", channel=c, control=10, value=int(np.clip(64 + 63 * width * place, 0, 127)))),
                  (0, 0, mido.Message("control_change", channel=c, control=91, value=0)), (0, 0, mido.Message("control_change", channel=c, control=93, value=0)),
                  (0, 0, mido.Message("pitchwheel", channel=c, pitch=int(np.clip(r.normal(0, cents) if d else 0, -40, 40) * 40.96)))]
            if attack:
                ev.append((0, 0, mido.Message("control_change", channel=c, control=73, value=int(attack))))
            if release:
                ev.append((0, 0, mido.Message("control_change", channel=c, control=72, value=int(release))))
            for m, v, a, l in notes:
                t = max(0.0, a + (abs(r.normal(0, late)) if d else 0))
                vv = int(np.clip(v + r.normal(0, 4), 1, 127))
                ev.append((int(t * 1920) + 2, 2, mido.Message("note_on", channel=c, note=int(round(m)), velocity=vv)))
                ev.append((int((t + l) * 1920) + 1, 1, mido.Message("note_off", channel=c, note=int(round(m)), velocity=0)))
            ev.sort(key=lambda e: (e[0], e[1]))
            now = 0
            for t, _, m in ev:
                tr.append(m.copy(time=t - now))
                now = t
            tr.append(mido.MetaMessage("end_of_track", time=int(1.5 * 1920)))
        with tempfile.TemporaryDirectory(dir=core.WORK) as tmp:
            mp, wp = os.path.join(tmp, "s.mid"), os.path.join(tmp, "s.wav")
            mid.save(mp)
            q = subprocess.run([exe, "-n", "-i", "-q", "-R", "0", "-C", "0", "-g", "0.4", "-r", str(SR), "-O", "float", "-T", "wav", "-F", wp, SF, mp], capture_output=True, stdin=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
            if not os.path.exists(wp):
                raise RuntimeError(q.stderr.decode(errors="replace") + q.stdout.decode(errors="replace"))
            x, fs = sf.read(wp, dtype="float64", always_2d=True)
        assert fs == SR
        return core.fit(x, int(sec * SR))
    x = keep("font", (3, program, notes, round(sec, 4), seed, desks, cents, late, width, attack, release), make).astype(np.float64)
    return core.norm(x) if peak else x
