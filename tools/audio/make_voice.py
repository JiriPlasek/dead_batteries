"""Dale, the shop owner, talking through the tannoy of a closed-down bingo hall.

python -I tools/audio/make_voice.py                 makes every line that is new or changed, important events first
python -I tools/audio/make_voice.py car_down idle    only these events
python -I tools/audio/make_voice.py --force [...]    makes them again even if nothing changed
python -I tools/audio/make_voice.py --report         what the speech recogniser heard, worst lines first

Reads game/audio/dale_lines.json {"event": ["line", ...]}, writes game/assets/audio/voice/<event>_<n>.ogg and
game/audio/voice.json {"event": [{"file", "text", "secs"}, ...]}, which is written after every event, so it can be used
while this runs. The voice is Kokoro-82M (Apache 2.0, fetch_speech.py), the words are turned into sounds by misaki, and
Whisper small listens to every finished file: a line it cannot follow is tried again at other speeds, and reported if
that does not help. SAY below is the place to help with such a line."""
import hashlib
import json
import os
import re
import sys
import warnings

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
from dsp import SR, g  # noqa: E402

warnings.filterwarnings("ignore")
LINES = os.path.join(dsp.ROOT, "game", "audio", "dale_lines.json")
JSON = os.path.join(dsp.ROOT, "game", "audio", "voice.json")
OUT = os.path.join(dsp.ROOT, "game", "assets", "audio", "voice")
STATE = os.path.join(dsp.HERE, "voice_state.json")

RECIPE = 1                                # raise it when the sound of all lines should be made again
VOICE = {"bm_lewis": 1.0}                 # may be a mixture
SPEED = 0.96
TAPE = 0.955                              # played back a little slow: deeper, heavier, more tired
LUFS = -16.0
PASS = 0.86                               # how much of the line the recogniser must have understood

FIRST = """wave_start wave_last wave_clear act1_start car_down car_down_solo revive last_standing left_table roadkill big_air
kill_streak elite_spawn bloater_first defeat menu_welcome""".split()
# he is standing in the room himself in these, not at the microphone
IN_PERSON = {"fight_dale_wins", "fight_dale_loses", "table_power"}
# the microphone rings for a moment before he speaks
SQUEAL = {"menu_welcome_2", "act1_start_1", "boss2_intro_1", "victory_2"}

# line as written -> line as spoken. [word](/sounds/) sets the sounds, [word](+1) or (-1) moves the stress,
# {0.9} is a pause in seconds instead of the usual one between two sentences
SAY = {
    # menu, lobby
    "Shop's shut. Table's open.": "Shop's shut. {0.65} Table's open.",
    "Evening. Wipe your feet. Not on that. That's a village.": "Evening. {0.6} Wipe your feet. {0.8} Not on that. {0.45} That's a village.",
    "Dale's Hobby Hole. Yes, I know. I named it before the internet.": "Dale's Hobby Hole. {0.6} Yes, I know. {0.5} I named it before the internet.",
    "Another one. Lovely.": "Another one. {0.65} Lovely.",
    "Oh good. You.": "Oh good. {0.7} You.",
    # acts and waves
    "Area fifty-one and a half. The half was a budget thing.": "Area fifty one and a half. {0.65} The half was a budget thing.",
    "Nineteen years. Nineteen years, that table.": "Nineteen years. {0.8} Nineteen years, that table.",
    "Here they come. All those little people I painted. One by one.": "Here they come. {0.5} All those little people I painted. {0.65} One by one.",
    "Something's moving by the church. It's all of it.": "Something's moving by the church. {0.8} It's all of it.",
    "Look lively. They certainly are.": "Look lively. {0.6} They certainly are.",
    "Ding ding. That was the bell. I don't have a bell.": "Ding ding. {0.5} That was the bell. {0.85} I don't have a bell.",
    "One more wave. Then it gets silly.": "One more wave. {0.6} Then it gets silly.",
    "That's them dead. Again.": "That's them dead. {0.7} Again.",
    "All quiet. I'll get the hoover.": "All quiet. {0.7} I'll get the hoover.",
    "Good. Horrible. But good.": "Good. {0.55} Horrible. {0.6} But good.",
    "Well done. I'm not cleaning that.": "Well done. {0.65} I'm not cleaning that.",
    "They'll be sweeping that up for a week. I say they. I mean me.": "They'll be sweeping that up for a week. {0.6} I say [they](/ðˈA/). {0.45} I mean [me](/mˈiː/).",
    # shop
    "Twenty-five seconds. I've had longer relationships. Not many.": "Twenty-five seconds. I've had longer relationships. {0.8} Not many.",
    "Come back when you've got money. Or a sad story. No, money.": "Come back when you've got money. {0.5} Or a sad story. {0.8} No, money.",
    "That's bolted on. Well. It's on.": "That's bolted on. {0.7} Well. {0.5} It's on.",
    "Not a toy, that. Well. It is. That's what worries me.": "Not a toy, that. {0.65} Well. {0.45} It is. {0.6} That's what worries me.",
    "That was my mother's. She'll be fine.": "That was my mother's. {0.75} She'll be fine.",
    "Good eye. Bad idea. Good eye.": "Good eye. {0.6} Bad idea. {0.6} Good eye.",
    "I was hoping nobody'd notice that one.": "I was hoping [nobody'd](/nˈQbədid/) notice that one.",
    "Open it. Go on. It's stopped ticking.": "Open it. {0.4} Go on. {0.75} It's stopped ticking.",
    "Ooh. A kettle.": "Ooh. {0.7} A kettle.",
    # driving and killing
    "They had families. I painted them.": "They had families. {0.8} I painted them.",
    "That's a lot of dead. Keep it up.": "That's a lot of dead. {0.65} Keep it up.",
    "Straight under. Lovely.": "Straight under. {0.55} Lovely.",
    "Down he comes. Like my marriage.": "Down he comes. {0.7} Like my marriage.",
    "Everyone's dead except you. Awkward.": "Everyone's dead except you. {0.8} Awkward.",
    "It's all on you. God help us.": "It's all on [you](/jˈuː/). {0.7} God help us.",
    "And they're down. Tragic. Go and get them.": "And they're down. {0.5} Tragic. {0.5} Go and [get](/ɡˈɛt/) them.",
    "Man down. Well. Small car down.": "Man down. {0.65} Well. {0.5} Small car down.",
    "It lives. Against medical advice.": "It lives. {0.65} Against medical advice.",
    "I'll get it. I'll get it. Mind your backs.": "I'll [get](/ɡˈɛt/) it. {0.35} I'll [get](/ɡˈɛt/) it. {0.45} Mind your backs.",
    "It's gone under the fridge. Hang on.": "It's gone under the fridge. {0.7} Hang on.",
    "The edge is there for a reason. The reason is the floor.": "The edge is there for a reason. {0.75} The reason is the floor.",
    "Is anyone driving? Hello?": "Is anyone driving? {0.95} Hello?",
    "You're just parked. In a war.": "You're just parked. {0.75} In a war.",
    "That one I painted after the divorce. You can tell.": "That one I painted after the divorce. {0.75} You can tell.",
    "They've got cars. Who gave them cars? I gave them cars.": "They've got cars. {0.55} Who gave them cars? {0.8} [I](/ˈI/) [gave](/ɡˌAv/) them cars.",
    "The fat one goes pop. I'd not be near it.": "The fat one goes pop. I'd not be [near](/nˈɪə/) it.",
    # bosses
    "Oh no. He's off his plinth.": "Oh no. {0.7} He's off his plinth.",
    "Well, he's dead. I'll ring his wife. She's a windmill.": "Well, he's dead. {0.55} I'll ring his wife. {0.85} She's a windmill.",
    "Dustin's awake. Nobody taped knives to him. They were there when I bought him.": "Dustin's awake. {0.6} Nobody taped knives to him. {0.65} They were [there](/ðˈɛː/) when I bought him.",
    # the back room
    "Right. One each. Be adults about it. You won't be, but be adults.": "Right. One each. Be adults about it. {0.65} You [won't](/wˈQnt/) be, but be adults.",
    "Loot. Pick what you fancy. If you both fancy it, take it outside. Not outside. Here.": "Loot. Pick what you fancy. If you both fancy it, take it outside. {0.7} Not outside. {0.4} Here.",
    "Seconds out. Dignity out.": "Seconds out. {0.6} Dignity out.",
    "No biting. I can't stress that enough. Again.": "No biting. I can't stress that enough. {0.75} Again.",
    "That was a bone. That was definitely a bone.": "That was a bone. {0.7} That was definitely a bone.",
    "Asleep. Technically.": "Asleep. {0.7} Technically.",
    "Still got it. Ow. Still got it.": "Still [got](/ɡˈɒt/) it. {0.45} Ow! {0.7} Still [got](/ɡˈɒt/) it.",
    # the table and the end
    "Cover your mouth. Cover your. Oh, for God's sake.": "Cover your mouth. {0.35} Cover your— {0.6} Oh, for God's sake.",
    "That's hot. That's hot. Move.": "That's hot. {0.3} That's hot. {0.35} Move.",
    "Lights are gone. Carry on. They will.": "Lights are gone. Carry on. {0.75} They will.",
    "I didn't build that bit. I did not build that bit.": "I didn't build that bit. {0.8} I did [not](/nˈɒt/) build that bit.",
    "I've seen worse. I haven't, but I've been told to be supportive.": "I've seen worse. {0.8} I haven't, but I've been told to be supportive.",
    "Dead. The lot of you. Same time next Thursday?": "Dead. {0.5} The lot of you. {0.8} Same time next Thursday?",
    "Right. Who's helping me tidy up? Nobody. Typical.": "Right. {0.5} Who's helping me tidy up? {1.0} Nobody. {0.5} Typical.",
    "That one's not even a person. Still a better driver than you.": "That one's not even a person. {0.65} Still a better driver than [you](/jˈuː/).",
}


# --- words to sounds -----------------------------------------------------------------------------------------------

_g2p = None
PARTICLES = {"up", "down", "on", "off", "out", "in", "go", "are", "am", "is", "be", "over", "was"}


def phonemes(text):
    global _g2p
    if _g2p is None:
        import espeakng_loader
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        from misaki import en, espeak
        _g2p = en.G2P(trf=False, british=True, fallback=espeak.EspeakFallback(british=True))
    from misaki.en import apply_stress
    _, toks = _g2p(text)
    words = [i for i, t in enumerate(toks) if any(c.isalnum() for c in t.text)]
    for i in words:
        t = toks[i]
        last = i + 1 >= len(toks) or toks[i + 1].text[:1] in ".?!—…" or (toks[i + 1].text == "," and t.text.lower() in PARTICLES)
        first = i == 0 or toks[i - 1].text[:1] in ".?!—…"
        if t.phonemes and last and (first or t.text.lower() in PARTICLES) and "ˈ" not in t.phonemes:
            t.phonemes = apply_stress(t.phonemes, 2)       # "He's up." and "You." are not mumbled
    ps = "".join((t.phonemes if t.phonemes is not None else "") + t.whitespace for t in toks)
    if any(t.phonemes is None for t in toks) or "“" in ps or "❓" in ps:
        raise ValueError("no pronunciation for part of: " + text)
    return ps.strip()


# --- speech --------------------------------------------------------------------------------------------------------

_tts = None


def tts():
    global _tts
    if _tts is None:
        import onnxruntime as rt
        from kokoro_onnx import Kokoro
        o = rt.SessionOptions()
        o.intra_op_num_threads = max(2, (os.cpu_count() or 8) // 2)
        d = os.path.join(dsp.DL, "kokoro")
        _tts = Kokoro.from_session(rt.InferenceSession(os.path.join(d, "kokoro-v1.0.onnx"), o, providers=["CPUExecutionProvider"]), os.path.join(d, "voices-v1.0.bin"))
    return _tts


def gaps(x, share):
    """The pauses between sentences as (start, end) in samples. `share` says how much of the talking should lie before
    each of them (counted in sounds), so a long comma or the stop inside a word is not taken for a full stop."""
    h = int(0.005 * SR)
    n = len(x) // h
    e = np.sqrt(np.mean(x[: n * h].reshape(n, h) ** 2, axis=1) + 1e-12)
    e = 20 * np.log10(e / np.percentile(e, 98))
    best = None
    for floor, least in ((-34, 14), (-30, 10), (-26, 7), (-22, 5)):
        q = e < floor
        runs, i = [], 0
        while i < n:
            if q[i]:
                j = i
                while j < n and q[j]:
                    j += 1
                if i > 0 and j < n and j - i >= least:
                    runs.append((i, j))
                i = j
            else:
                i += 1
        talk = np.cumsum(~q) / max(1, np.sum(~q))          # share of the talking done so far
        runs = sorted(sorted(runs, key=lambda r: r[0] - r[1])[:9])
        from itertools import combinations
        for c in combinations(runs, len(share)):
            off = max(abs(talk[a] - w) for (a, b), w in zip(c, share))
            v = sum(min((b - a) * 0.005, 0.4) for a, b in c) / len(share) - 1.5 * off
            if off < 0.2 and (best is None or v > best[0]):
                best = (v, c)
        if best is not None and best[0] > 0:
            break
    return [(a * h, b * h) for a, b in best[1]] if best else []


def speech(say, voice=None, speed=SPEED):
    """Dry voice at 44.1 kHz, with the pauses a tired man leaves."""
    want = [float(p) for p in re.findall(r"\{([\d.]+)\}", say)]
    marks = re.split(r"\s*\{[\d.]+\}\s*", say)
    parts = [re.split(r"(?<=[.?!—])\s+", m.strip()) for m in marks]
    pause = []                                             # one entry per join between sentences
    for i, p in enumerate(parts):
        pause += [None] * (len(p) - 1)
        if i < len(want):
            pause.append(want[i])
    sent = [s for p in parts for s in p]
    k = tts()
    v = sum(w * k.voices[n] for n, w in (voice or VOICE).items())
    ps = [phonemes(t) for t in sent]
    x, sr = k.create(" ".join(ps), v, speed=speed, is_phonemes=True, trim=False)
    from scipy import signal
    x = signal.resample_poly(np.asarray(x, dtype=np.float64), 147, 80)            # 24 kHz to 44.1 kHz
    x = dsp.rate(x, TAPE).astype(np.float64)
    x = dsp.hp(x, 60).astype(np.float64)
    a = np.nonzero(np.abs(x) > 0.02 * np.abs(x).max())[0]
    x = x[max(0, a[0] - int(0.03 * SR)): a[-1] + int(0.09 * SR)]
    size = np.cumsum([sum(c.isalpha() or c == "\u02d0" for c in p) for p in ps])
    found = gaps(x, [v / size[-1] for v in size[:-1]]) if pause else []
    if found:
        out, at = [], 0
        for i, ((s, e), w) in enumerate(zip(found, pause)):
            words = len(sent[i].split())
            t = w if w is not None else 0.40 + 0.03 * min(words, 5) + (0.10 if i == len(pause) - 1 else 0.0)
            keep = int(min(0.06, (e - s) / SR / 3) * SR)   # the voice's own last and first breath stays
            out += [x[at:s + keep], np.zeros(max(0, int(t * SR) - 2 * keep))]
            at = e - keep
        out.append(x[at:])
        x = np.concatenate([_soft(o) for o in out])
    elif pause:
        speech.missed = len(pause)
    return x / (np.abs(x).max() + 1e-9)


speech.missed = 0


def _soft(x, ms=6):
    n = int(ms * SR / 1000)
    if len(x) < 3 * n or not np.any(x):
        return x
    x = x.copy()
    r = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))
    x[:n] *= r
    x[-n:] *= r[::-1]
    return x


# --- the loudspeaker ------------------------------------------------------------------------------------------------

def active(x):
    """Loudness of the talking itself, pauses left out."""
    p = dsp.kpow(x, 0.1)[int(0.1 * SR):: int(0.05 * SR)]
    l = -0.691 + 10 * np.log10(p + 1e-12)
    return float(-0.691 + 10 * np.log10(np.mean(p[l > l.max() - 14]) + 1e-12))


def horn(x):
    """A grey horn loudspeaker on a wall bracket: no bass, no air, and a voice of its own."""
    x = dsp.lp(dsp.hp(x, 290, 3), 4700, 4)
    for f, db, q in ((540, -2.0, 1.8), (900, 2.5, 3.0), (1700, 2.0, 4.0), (2700, 3.5, 2.4), (3700, 1.5, 5.0)):
        x = dsp.bell(x, f, db, q)
    return np.asarray(x, dtype=np.float64)


def switch(seed, soft=1.0):
    r = np.random.default_rng(seed)
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for at, a in ((0.0, 1.0), (0.006 + 0.004 * r.random(), 0.55)):
        i = int(at * SR)
        k = np.exp(-(t[: n - i]) / 0.0012)
        x[i:] += a * k * r.normal(size=n - i)
    x += 0.9 * np.sin(2 * np.pi * (150 - 700 * t) * t) * np.exp(-t / 0.011)
    return soft * x / np.abs(x).max()


def tannoy(dry, seed, squeal=False):
    r = np.random.default_rng(seed)
    x = np.asarray(dsp.comp(dsp.hp(dry, 170) * g(-20 - active(dry) + 6), thr=-24, ratio=3.5, att_ms=4, rel_ms=110), dtype=np.float64)
    x *= g(-18 - active(x))
    lead = 0.46 if squeal else 0.13 + 0.05 * r.random()
    tail = 0.20 + 0.08 * r.random()
    n = int((lead + tail) * SR) + len(x)
    line = np.zeros(n)
    i = int(lead * SR)
    line[i:i + len(x)] += x
    t = np.arange(n) / SR
    # mains hum of a tired amplifier, always there while the button is down
    hum = sum(a * np.sin(2 * np.pi * 50 * k * t + p) for k, a, p in ((2, 1.0, 0.3), (3, 0.5, 1.9), (4, 0.7, 0.8), (6, 0.5, 2.2), (7, 0.25, 0.1), (8, 0.35, 1.2), (12, 0.2, 2.9)))
    hum = hum * (1 + 0.12 * np.sin(2 * np.pi * 0.7 * t + 6 * r.random()))
    line += hum * g(-39) + r.normal(size=n) * g(-58)
    if squeal:
        m = int(0.42 * SR)
        s = np.arange(m) / SR
        w = np.clip(s / 0.30, 0, 1) ** 2 * np.clip((0.42 - s) / 0.07, 0, 1)
        f = 2140 + 25 * np.sin(2 * np.pi * 5.5 * s)
        line[int(0.03 * SR):int(0.03 * SR) + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * w * g(-24)
    a, b = switch(seed), switch(seed + 1, 0.8)
    line[: len(a)] += a * g(-6)
    line[-len(b):] += b * g(-8)
    line[:44] *= np.linspace(0, 1, 44)
    # amplifier driven a bit too hard, then the horn
    y = dsp.bell(dsp.hp(line, 220), 2400, 4.0, 0.8)
    y = np.asarray(dsp.sat(y, 7.5, 0.12), dtype=np.float64)
    y = horn(y)
    y *= g(-20 - active(y))
    # the other loudspeaker at the far end, and a room with a concrete floor
    far = np.zeros(len(y) + int(0.05 * SR))
    d = int(0.043 * SR)
    far[d:d + len(y)] = dsp.lp(y, 2300) * g(-13)
    y = np.concatenate([y, np.zeros(len(far) - len(y))]) + far
    y = np.asarray(dsp.reverb(np.concatenate([y, np.zeros(int(0.35 * SR))]), "concrete", -13, tail=False), dtype=np.float64)
    return y


def in_person(dry, seed):
    """No microphone: Dale two metres away in the back room, out of breath."""
    x = np.asarray(dsp.comp(dsp.hp(dry, 90) * g(-20 - active(dry) + 4), thr=-22, ratio=2.5, att_ms=8, rel_ms=140), dtype=np.float64)
    x = dsp.bell(dsp.lp(x, 9000, 1), 240, 1.5, 0.9)
    x = np.concatenate([np.zeros(int(0.03 * SR)), x, np.zeros(int(0.45 * SR))])
    return np.asarray(dsp.reverb(x, "concrete", -9, tail=False), dtype=np.float64)


def finish(y):
    y = y * g(LUFS - active(y))
    for _ in range(3):
        z = np.asarray(dsp.limit(y, -1.5, 2.0, 60.0), dtype=np.float64)
        d = LUFS - active(z)
        if abs(d) < 0.15:
            break
        y = y * g(d)
    # end where nothing is left to hear
    e = 20 * np.log10(np.sqrt(np.convolve(z ** 2, np.ones(441) / 441, "same")) + 1e-9)
    last = np.nonzero(e > -58)[0][-1] + 441
    z = z[: min(len(z), last + int(0.03 * SR))]
    n = int(0.06 * SR)
    z[-n:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, n))
    return z


def make(id, event, say, speed=SPEED, voice=None):
    seed = int(hashlib.md5(id.encode()).hexdigest()[:8], 16)
    dry = speech(say, voice, speed)
    return finish(in_person(dry, seed) if event in IN_PERSON else tannoy(dry, seed, id in SQUEAL))


# --- does anybody understand him? -----------------------------------------------------------------------------------

_asr = None
SAME = {"fiberglass": "fibreglass", "apologize": "apologise", "civilization": "civilisation", "okay": "ok", "'em": "them", "vacuum": "vacuum", "hoover": "hoover", "fella": "fellow", "feller": "fellow",
        "oh": "o", "ooh": "o", "ow": "ow", "gonna": "going to", "yeah": "yes", "alright": "all right", "till": "til", "percent": "%", "favor": "favour", "hallway": "hall way", "windscreen": "wind screen"}
NUM = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "seventeen": 17, "nineteen": 19, "twenty": 20, "forty": 40, "fifty": 50}


def words(t):
    t = t.lower().replace("’", "'").replace("-", " ").replace("½", " and a half").replace("51.5", "51 and a half")
    out = []
    for w in re.findall(r"[a-z0-9']+", t):
        w = SAME.get(w, w)
        out += w.split()
    # number words to digits: "fifty one" and "51", "two thousand and nine" and "2009"
    s = " " + " ".join(out) + " "
    s = s.replace(" two thousand and nine ", " 2009 ").replace(" twenty five ", " 25 ").replace(" fifty one ", " 51 ").replace("'", "")
    return [str(NUM[w]) if w in NUM else w for w in s.split()]


def alike(a, b):
    """Share of the letters that survived, words compared in order (1 = heard exactly as written)."""
    a, b = "".join(words(a)), "".join(words(b))
    if not a:
        return 1.0
    d = np.arange(len(b) + 1)
    for i, c in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, e in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (c != e))
    return 1.0 - float(d[-1]) / max(len(a), len(b))


def hear(x):
    global _asr
    if _asr is None:
        from faster_whisper import WhisperModel
        _asr = WhisperModel(os.path.join(dsp.DL, "whisper_small"), device="cpu", compute_type="int8", cpu_threads=max(2, (os.cpu_count() or 8) // 2))
    from scipy import signal
    y = signal.resample_poly(np.asarray(x, dtype=np.float64), 160, 441).astype(np.float32)
    y = np.concatenate([np.zeros(4000, np.float32), y, np.zeros(8000, np.float32)])
    seg, _ = _asr.transcribe(y, language="en", beam_size=5, temperature=0.0, condition_on_previous_text=False, vad_filter=False)
    return " ".join(s.text.strip() for s in seg)


# --- everything together --------------------------------------------------------------------------------------------

def key(id, event, text):
    return hashlib.sha1(json.dumps([RECIPE, VOICE, SPEED, TAPE, LUFS, SAY.get(text, text), event in IN_PERSON, id in SQUEAL]).encode()).hexdigest()[:16]


def write(path, data):
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(data)
    os.replace(path + ".tmp", path)


def main():
    import soundfile as sf
    sys.stdout.reconfigure(encoding="utf-8")
    opt = [a for a in sys.argv[1:] if a.startswith("--")]
    pick = [a for a in sys.argv[1:] if not a.startswith("--")]
    lines = json.load(open(LINES, encoding="utf-8"))
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    if "--report" in opt:
        for id, s in sorted(state.items(), key=lambda i: i[1]["alike"]):
            print("%.2f  %-20s %5.2f s  %s\n%32s%s" % (s["alike"], id, s["secs"], s["text"], "heard: ", s["heard"]))
        return
    order = [e for e in FIRST if e in lines] + [e for e in lines if e not in FIRST]
    made = 0
    os.makedirs(OUT, exist_ok=True)

    def publish():
        js = {}
        for e in lines:
            ok = [{"file": "%s_%d.ogg" % (e, i + 1), "text": t, "secs": state["%s_%d" % (e, i + 1)]["secs"]} for i, t in enumerate(lines[e])
                  if state.get("%s_%d" % (e, i + 1), {}).get("text") == t and os.path.exists(os.path.join(OUT, "%s_%d.ogg" % (e, i + 1)))]
            if ok:
                js[e] = ok
        write(JSON, "{\n" + ",\n".join("%s: [\n %s\n]" % (json.dumps(e), ",\n ".join(json.dumps(o, ensure_ascii=False) for o in v)) for e, v in js.items()) + "\n}\n")
        write(STATE, "{\n" + ",\n".join("%s: %s" % (json.dumps(k), json.dumps(state[k], ensure_ascii=False)) for k in state) + "\n}\n")
        return sum(map(len, js.values()))

    for e in order:
        if pick and e not in pick:
            continue
        for i, text in enumerate(lines[e]):
            id = "%s_%d" % (e, i + 1)
            k = key(id, e, text)
            path = os.path.join(OUT, id + ".ogg")
            if "--force" not in opt and state.get(id, {}).get("key") == k and state[id].get("text") == text and os.path.exists(path):
                continue
            best = None
            for speed in (SPEED, SPEED * 0.93, SPEED * 1.06, SPEED * 0.87):
                speech.missed = 0
                y = make(id, e, SAY.get(text, text), speed)
                h = hear(y)
                a = alike(text, h)
                if best is None or a > best[0] + 0.02:
                    best = (a, y, h, speed, speech.missed)
                if a >= PASS:
                    break
            a, y, h, speed, missed = best
            dsp.write_ogg(path, y, 5.0)
            z, sr = sf.read(path, dtype="float32")
            state[id] = {"key": k, "text": text, "secs": round(len(z) / sr, 3), "alike": round(a, 3), "heard": h, "speed": round(speed, 3)}
            made += 1
            print("%s %-20s %5.2f s  %.2f%s  %s%s" % ("ok  " if a >= PASS else "WEAK", id, len(z) / sr, a, "" if speed == SPEED else " (speed %.2f)" % speed, text if a >= PASS else text + "   HEARD: " + h, "   [%d pause not found]" % missed if missed else ""), flush=True)
        publish()
    # forget lines that no longer exist
    live = {"%s_%d" % (e, i + 1) for e in lines for i in range(len(lines[e]))}
    for id in [i for i in state if i not in live]:
        del state[id]
        p = os.path.join(OUT, id + ".ogg")
        if os.path.exists(p):
            os.remove(p)
    n = publish()
    weak = [i for i, s in state.items() if s["alike"] < PASS]
    print("%d lines made, %d in voice.json, %d hard to understand: %s" % (made, n, len(weak), " ".join(weak)))


if __name__ == "__main__":
    main()
