"""A pair of borrowed ears: two CLAP models compare ten second windows with descriptions. Runs in the shared environment, which it only uses:
.cache/venv/Scripts/python.exe -I tools/audio/dustin/clap.py file[@from-to] ... [--pairs]"""
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, ".cache", "audio_work"))
import numpy as np  # noqa: E402

import ears  # noqa: E402

PAIRS = [("a professional dark industrial hardstyle track with choir", "a simple amateur techno loop"), ("a polished commercial hardcore techno release", "a cheap home made MIDI demo"),
         ("a complex, richly layered electronic music production", "a sparse, empty beat with sound effects"), ("a dark, terrifying, menacing rave track", "a cheerful pop song"),
         ("a memorable epic melody played by a powerful synth lead", "noise without any melody"), ("huge distorted hardstyle kick drum with deep bass", "thin weak drums without bass"),
         ("epic cinematic orchestra with a singing choir", "a dry synthesizer test tone"), ("clear, well balanced mix", "muddy, harsh, clipping, noisy recording")]
WHAT = ["hardstyle", "rawstyle", "frenchcore", "gabber hardcore techno", "hard techno", "industrial techno", "trance", "dubstep", "metal", "orchestral film score", "choir music", "horror film music", "music box", "noise music", "drum and bass", "speedcore",
        "classical organ music", "video game boss music", "ambient"]


def load(p):
    a = b = None
    if "@" in p:
        p, r = p.rsplit("@", 1)
        a, b = (float(q) for q in r.split("-"))
    c = ["ffmpeg", "-v", "error", "-nostdin"] + (["-ss", str(a), "-t", str(b - a)] if b else []) + ["-i", p, "-ac", "1", "-ar", "44100", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).astype(np.float64)


def main():
    files = [f for f in sys.argv[1:] if not f.startswith("--")]
    res = {}
    for d in ("clap_music_speech", "clap_general"):
        ears.D = os.path.join(ROOT, ".cache", "dl", d) + "/"
        ears._a = ears._t = ears._k = None
        if not os.path.exists(ears.D + "audio_model.onnx"):
            continue
        T = ears.text([q for p in PAIRS for q in p] + ["This is a %s track." % w for w in WHAT])
        for f in files:
            x = load(f)
            n = 441000
            v = [ears.audio(x[i: i + n]) for i in range(0, max(1, len(x) - n // 2), n)]
            res.setdefault(f, []).append((np.array([T @ q for q in v])))
    print("%-34s" % "" + " ".join("%6s" % q for q in ("prof", "rel", "rich", "dark", "melo", "kick", "choir", "mix")) + "   what it sounds like")
    for f, r in res.items():
        P, W = [], []
        for s in r:
            m = s.mean(axis=0)
            P.append([1 / (1 + np.exp(-30 * (m[2 * i] - m[2 * i + 1]))) for i in range(len(PAIRS))])
            g = m[2 * len(PAIRS):]
            W.append((g - g.mean()) / g.std())
        P, W = np.mean(P, axis=0), np.mean(W, axis=0)
        o = np.argsort(-W)[:4]
        print("%-34s" % os.path.basename(f)[-34:] + " ".join("%6.2f" % q for q in P) + "   " + ", ".join("%s %.1f" % (WHAT[i], W[i]) for i in o))


if __name__ == "__main__":
    main()
