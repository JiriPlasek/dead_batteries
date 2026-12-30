"""Plays small scores on a General MIDI soundfont, straight to a file (nothing is sent to the speakers).
Needs .cache/dl/fluidsynth (LGPL tool, only used here at build time) and .cache/dl/musescore_general (MIT soundfont)."""
import glob
import os
import subprocess
import tempfile

import mido
import numpy as np

import dsp

SF = os.path.join(dsp.DL, "musescore_general", "MuseScore_General.sf3")
# General MIDI programs used here, counted from 0
ORGAN, THEATRE, CHURCH, ACCORDION, GLOCK, VIBES, MARIMBA, TUBULAR = 16, 18, 19, 21, 9, 11, 12, 14
XYLO = 13
STRINGS, CHOIR, TRUMPET, TROMBONE, TUBA, MUTED, HORN, BRASS = 48, 52, 56, 57, 58, 59, 60, 61
TIMPANI, PIANO, HONKY, BASS, FRETLESS, PIZZ, HARP, CELESTA = 47, 0, 3, 33, 35, 45, 46, 8
BASSOON, CLARINET, TENOR_SAX, BARI_SAX, OVERDRIVE, DISTORTION, MUSICBOX, STEEL = 70, 71, 66, 67, 29, 30, 10, 114
DRUMS = -1


def play(parts, tail=1.5, bpm=120, gain=0.5, reverb=False, transpose=0):
    """parts: [(program, volume 0-127, [(beat, note or [notes], beats long, velocity), ...])]. Returns stereo audio."""
    exe = glob.glob(os.path.join(dsp.DL, "fluidsynth", "app", "**", "fluidsynth.exe"), recursive=True)[0]
    tpb = 480
    mid = mido.MidiFile(ticks_per_beat=tpb)
    head = mido.MidiTrack()
    head.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))
    mid.tracks.append(head)
    ch = 0
    end = 0.0
    for prog, vol, notes in parts:
        if prog == DRUMS:
            c = 9
        else:
            c = ch
            ch += 1
            if ch == 9:
                ch += 1
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        ev = []
        if prog != DRUMS:
            ev.append((0, 0, mido.Message("program_change", channel=c, program=prog)))
        ev.append((0, 0, mido.Message("control_change", channel=c, control=7, value=vol)))
        for beat, note, dur, vel in notes:
            for n in (note if isinstance(note, (list, tuple)) else [note]):
                n = n + (transpose if prog != DRUMS else 0)
                ev.append((int(beat * tpb), 2, mido.Message("note_on", channel=c, note=n, velocity=vel)))
                ev.append((int((beat + dur) * tpb), 1, mido.Message("note_off", channel=c, note=n, velocity=0)))
            end = max(end, beat + dur)
        ev.sort(key=lambda e: (e[0], e[1]))
        now = 0
        for t, _, m in ev:
            tr.append(m.copy(time=t - now))
            now = t
        tr.append(mido.MetaMessage("end_of_track", time=int(tail * bpm / 60 * tpb)))
    with tempfile.TemporaryDirectory(dir=dsp.WORK) as tmp:
        mp, wp = os.path.join(tmp, "s.mid"), os.path.join(tmp, "s.wav")
        mid.save(mp)
        r = subprocess.run([exe, "-n", "-i", "-q", "-R", "1" if reverb else "0", "-C", "0", "-g", str(gain), "-r", str(dsp.SR), "-O", "float",
                            "-T", "wav", "-F", wp, SF, mp], capture_output=True, stdin=subprocess.DEVNULL)
        if not os.path.exists(wp):
            raise RuntimeError(r.stderr.decode(errors="replace") + r.stdout.decode(errors="replace"))
        x = dsp.decode(wp)
    n = int((end * 60 / bpm + tail) * dsp.SR)
    dsp.used.add("soundfont:MuseScore_General")
    return np.asarray(x[:n], dtype=np.float32)


def mono(x):
    return (x[:, 0] + x[:, 1]) * 0.5
