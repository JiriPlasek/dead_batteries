"""Raw speech for everything that has a mouth in this track: Kokoro (Apache 2.0), dry, 24 kHz. Nothing is processed here.

Runs in the shared environment, which it only uses:  .cache/venv/Scripts/python.exe -I tools/audio/dustin/speak.py
Writes .cache/audio_work/dustin/raw/<name>.npy. What exists is not made again."""
import os
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402

try:
    import ctypes
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)
except Exception:  # noqa: BLE001
    pass

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RAW = os.path.join(ROOT, ".cache", "audio_work", "dustin", "raw")
os.makedirs(RAW, exist_ok=True)

SYL = {"pul": "pˈuːl", "vis": "vˈiːs", "me": "mˈɛː", "us": "ˈuːs", "ve": "vˈɛː", "ni": "nˈiː", "ad": "ˈaːd", "hil": "hˈiːl", "ma": "mˈaː", "net": "nˈɛːt", "om": "ˈɔːm", "a": "ˈaː", "hau": "hˈaː",
       "ri": "ɾˈiː", "o": "ˈɔː", "cla": "klˈaː", "ne": "nˈɛː", "mo": "mˈɔː", "nit": "nˈiːt", "to": "tˈɔː", "tus": "tˈuːs", "mun": "mˈuːn", "da": "dˈaː", "bo": "bˈɔː", "te": "tˈɛː",
       "du": "dˈuː", "u": "ˈuː", "mm": "mˈʌm"}
SOP = ["af_heart", "bf_emma", "af_bella", "if_sara", "ff_siwis", "bf_isabella"]
ALT = ["af_kore", "bf_alice", "ef_dora", "af_sarah", "pf_dora", "af_aoede"]
TEN = ["am_michael", "am_puck", "em_alex", "bm_fable", "pm_alex", "am_liam"]
BAS = ["bm_lewis", "am_fenrir", "bm_daniel", "am_onyx", "bm_george", "im_nicola"]
CROWD = SOP[:3] + ALT[:3] + TEN + BAS + ["am_adam", "am_echo", "am_eric", "hm_omega", "hm_psi", "am_santa"]

# what Dustin says. name: (text, speed)
LINES = {"clean": ("I am Dustin. I clean.", 0.80), "trash": ("Take out the trash.", 0.84), "feet": ("Please lift your feet.", 0.80), "spot": ("You missed a spot.", 0.78), "final": ("Final cycle.", 0.78),
         "spotless": ("Spotless.", 0.76), "dust": ("Dust.", 0.8), "clean1": ("Clean.", 0.8), "noone": ("Nobody comes.", 0.8), "full": ("Bag full.", 0.8), "empty": ("Empty me.", 0.8), "all": ("All of it.", 0.8),
         "move": ("Move.", 0.8), "under": ("I know what is under the bed.", 0.8), "hold": ("Hold still.", 0.8), "sorry": ("This will not hurt me.", 0.82), "error": ("Obstacle detected.", 0.86), "obstacle": ("You are the obstacle.", 0.82),
         "w_take": ("Take!", 0.95), "w_out": ("Out!", 0.95), "w_the": ("The!", 1.1), "w_trash": ("Trash!", 0.85), "w_lift": ("Lift!", 0.95), "w_feet": ("Feet!", 0.9), "w_dustin": ("Dustin!", 0.9), "w_no": ("No.", 0.8), "w_up": ("Up!", 0.95),
         "w_down": ("Down!", 0.9), "w_clean": ("Clean!", 0.9), "w_bag": ("Bag!", 0.9)}
# the friendly voice of the product
SYSTEM = {"sys_paused": "Cleaning paused.", "sys_resume": "Resuming.", "sys_full": "Dust bin full.", "sys_error": "Error. Please remove the obstacle.", "sys_battery": "Battery. One hundred percent.", "sys_done": "Cleaning complete.", "sys_start": "Cleaning started."}
HIM = {"bm_lewis": 0.7, "bm_george": 0.3}
# whispered and spoken Latin, for behind the walls
LATIN = {"l_pulvis": "pˈuːlvis mˈeːus. vˈeːni ad mˈeː.", "l_nihil": "nˈiːhil mˈaːnet. ˈɔmnia hˈaʊɾiɔ.", "l_clama": "klˈaːma, klˈaːma. nˈeːmɔ vˈeːnit.", "l_totus": "tˈoːtus mˈeːus. mundˈaːbɔ tˈeː."}


def main():
    import make_voice as mv
    k = mv.tts()
    t0, n = time.time(), 0

    def put(name, ps, voice, speed):
        nonlocal n
        p = os.path.join(RAW, name + ".npy")
        if os.path.exists(p):
            return
        v = sum(w * k.voices[q] for q, w in voice.items()) if isinstance(voice, dict) else k.voices[voice]
        x, fs = k.create(ps, v, speed=speed, is_phonemes=True, trim=False)
        assert fs == 24000
        np.save(p, np.asarray(x, dtype=np.float32))
        n += 1

    for name, (text, speed) in LINES.items():
        put("say_" + name, mv.phonemes(text), HIM, speed)
        put("say2_" + name, mv.phonemes(text), "bm_daniel", speed)
    for name, text in SYSTEM.items():
        put(name, mv.phonemes(text), "af_heart", 0.92)                # an American one: "paused" is a word there, and not "pours"
    for name, ps in LATIN.items():
        for v in ("bm_lewis", "af_nicole", "bf_emma", "am_onyx"):
            put("%s_%s" % (name, v), ps, v, 0.8)
    for v in CROWD:
        put("crowd_%s" % v, "dˈʌstɪn!", v, 0.85)
        put("crowd2_%s" % v, "dˈʌstɪn! dˈʌstɪn!", v, 0.95)
        put("crowdtrash_%s" % v, mv.phonemes("Take out the trash!"), v, 0.95)
        put("crowdhey_%s" % v, "hˈeɪ!", v, 0.9)
    for s, ps in SYL.items():
        for v in SOP + ALT + TEN + BAS:
            put("syl_%s_%s" % (s, v), ps + ".", v, 0.72)
    print("%d new, %.0f s" % (n, time.time() - t0))


if __name__ == "__main__":
    main()
