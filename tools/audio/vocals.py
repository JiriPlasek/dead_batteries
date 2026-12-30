"""Looks for singing or talking in music that should have none (Whisper small; only on CC0 and CC BY music).
python -I tools/audio/vocals.py key ..."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
import music_lab as lab  # noqa: E402


def main():
    from faster_whisper import WhisperModel
    from scipy import signal
    sys.stdout.reconfigure(encoding="utf-8")
    w = WhisperModel(os.path.join(dsp.DL, "whisper_small"), device="cpu", compute_type="int8", cpu_threads=6)
    for key in sys.argv[1:]:
        x = lab.stereo(key)
        mid = signal.resample_poly(x.mean(axis=1), 160, 441).astype(np.float32)
        mid *= 0.5 / (np.abs(mid).max() + 1e-9)
        seg, info = w.transcribe(mid, beam_size=1, vad_filter=False, condition_on_previous_text=False, temperature=0.0)
        seg = list(seg)
        real = [s for s in seg if s.no_speech_prob < 0.5 and s.avg_logprob > -0.9 and s.compression_ratio < 2.2 and any(c.isalpha() for c in s.text)]
        v = list(w.transcribe(mid, beam_size=1, vad_filter=True, condition_on_previous_text=False, temperature=0.0)[0])
        print("%-28s language %s %.2f   %d of %d pieces look like words   with speech detector: %s" % (key, info.language, info.language_probability, len(real), len(seg), " / ".join("%.0f-%.0f s %s" % (s.start, s.end, s.text.strip()[:40]) for s in v)[:160] or "nothing"))
        for s in real[:6]:
            print("      %5.0f-%-5.0f  no speech %.2f  logprob %.2f  %s" % (s.start, s.end, s.no_speech_prob, s.avg_logprob, s.text.strip()[:90]))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
