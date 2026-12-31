"""What does a speech recogniser understand? (Whisper small through the shared environment, which is only used, not changed.)
.cache/venv/Scripts/python.exe -I tools/audio/dustin/hear.py file[@from-to] ..."""
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402

import make_voice as mv  # noqa: E402


def load(p):
    a = b = None
    if "@" in p:
        p, r = p.rsplit("@", 1)
        a, b = (float(q) for q in r.split("-"))
    c = ["ffmpeg", "-v", "error", "-nostdin"] + (["-ss", str(a), "-t", str(b - a)] if b else []) + ["-i", p, "-ac", "1", "-ar", "44100", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        r = mv.hear(load(p))
        print("%-40s %r" % (os.path.basename(p), r if isinstance(r, str) else r[0] if isinstance(r, tuple) else r))
