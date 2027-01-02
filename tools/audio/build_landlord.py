"""Rent in Arrears. Build the two phases in order, or rebuild just the named one."""
import json
from pathlib import Path
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_mix import MUSIC, SR, Score, build_music, dsp, g, instrument, outro, preview, take


def air():
    a = Score("landlord_1", "Rent in Arrears · Right of Entry", 84, 4, 36,
              [(0, "intro"), (4, "drop"), (12, "break"), (16, "drop"),
               (24, "break"), (26, "drop"), (34, "break")])
    # Pull the rosin out of the first performance. Keep the second kit's
    # sub intact enough to take over the room when the full stomp arrives.
    rent = instrument(take(a.name, "rent"), -3., -2., 2.7, 18, -.4)
    deed = instrument(take(a.name, "deed"), -2., -.5, 2.6, 14, -.5)
    # Introduce the bowed phrase dry, then let its answer ring in the stairwell.
    a.put(0, rent, 0, 4)
    a.put(2, deed, 2, 2, -3, 92)
    a.put(4, rent, 4, 12)
    a.put(8, deed, 4, 4, -3, 135)
    a.put(16, deed, 4, 10)
    a.put(20, rent, 20, 4, -5, 124, pan=-.25)
    a.put(26, deed, 16, 10)
    a.put(26, rent, 16, 4, -4, 105, pan=.25)
    a.put(30, rent, 20, 4, -2, 110)
    a.put(34, rent, 24, 2, -6, 125)
    a.mark(4, 12, "x-x-")
    a.mark(16, 24)
    a.mark(26, 34)
    a.gains([(0, -1), (2, 0), (3.85, 0), (3.98, -5), (4, 0),
             (12, 0), (13.7, -3), (15.8, 1), (16, 0), (33, 1), (34, 0)])
    a.shape(0., -.4, 1.05, 1.)
    a.master([-17, -9.4, -21, -9., -20, -8.6, -20], __file__, playback_lufs=-10.44)


def ground():
    b = Score("landlord_2", "Rent in Arrears · Six Blades Included", 168, 5, 61,
              [(0, "build")] + [(i, tag) for j in (5, 19, 33, 47)
                                for i, tag in [(j, "drop"), (j + 12, "break")]])
    rotor = take(b.name, "rotor")
    shear = take(b.name, "shear")
    deed = take("landlord_1", "deed")
    # Each band continued its own slow take. Let the kit take over from the club kick.
    b.put(0, rotor, 0, 19)
    b.put(0, deed, 0, 4, -4, 95)
    b.put(5, shear, 5, 8, -4, 125)
    b.put(13, shear, 13, 4, -1, 115)
    b.put(19, shear, 19, 14)
    b.put(19, rotor, 19, 8, -6, 90)
    b.put(27, rotor, 27, 4, -3, 90)
    b.put(33, shear, 33, 14)
    b.put(33, rotor, 33, 12, -6, 85)
    b.put(47, rotor, 47, 12)
    b.put(47, shear, 47, 4, -5, 125, pan=-.24)
    b.put(55, shear, 55, 4, -4, 125, pan=.24)
    b.put(59, shear, 17, 2)
    b.put(60, rotor, 4, 1, -6, 150)
    for i in (5, 19, 33, 47):
        b.mark(i, i + 12)
    b.gains([(0, -2), (3.5, 1), (4, 0), (5, 0), (12, 0), (16, 1),
             (17, 0), (31, 0), (32.85, 1.5), (33, 0), (58, .7), (59, 0)])
    b.shape(1.7, -2.6, 1.18, 1.)
    b.master([-14, -9.7, -20, -9.4, -20, -9.1, -19, -9, -20], __file__)


def transition():
    # Rebuild the joined preview independently from the two shipping files.
    book = json.loads(Path(build_music.JSON).read_text(encoding="utf-8"))
    slow, fast = book["landlord_1"], book["landlord_2"]
    slow_bar = round(slow["beats_per_bar"] * 60 * SR / slow["bpm"])
    fast_bar = round(fast["beats_per_bar"] * 60 * SR / fast["bpm"])
    assert slow_bar == 2 * fast_bar
    y, rate = sf.read(MUSIC / "landlord_2.ogg", dtype="float32")
    assert rate == SR and len(y) == fast_bar * 61
    x, rate = sf.read(MUSIC / "landlord_1.ogg", dtype="float32")
    assert rate == SR and len(x) == slow_bar * 36
    # Apply the game trims. Sfx.music starts the new track immediately
    # and fades the old one from its trim minus 6 dB to -60 dB in 30 ms.
    x *= g(slow["db"])
    y *= g(fast["db"])
    n = round(.03 * SR)
    fade = g(np.linspace(0, -54 - slow["db"], n))[:, None]
    peaks = []
    for end in range(slow_bar, len(x) + 1, slow_bar):
        i = round(slow["loop_start"] * SR) if end == len(x) else end
        change = y[:n] + x[i:i + n] * fade
        joined = np.concatenate((x[end - n:end], change, y[n:n * 2]))
        peaks.append(dsp.true_peak_db(joined) - 6)
        assert np.max(np.abs(joined[n] - joined[n - 1])) < .2
    print(len(peaks), "bar changes, hottest %.2f dBTP at game gain" % max(peaks))
    assert max(peaks) < 0
    full = np.concatenate([x, outro(y, round(fast["loop_start"] * SR), fast_bar)])
    full[len(x):len(x) + n] = change
    preview("landlord", "Rent in Arrears", full)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["landlord_1", "landlord_2"]:
        {"landlord_1": air, "landlord_2": ground}[name]()
    if all((MUSIC / (key + ".ogg")).is_file() for key in ("landlord_1", "landlord_2")):
        transition()
