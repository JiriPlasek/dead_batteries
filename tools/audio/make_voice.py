"""Dale, the shop owner, talking through the tannoy of a closed-down bingo hall, and the Landlord, who is a flying
council estate and talks through his own loudspeakers (every event that starts with "ll_").

python -I tools/audio/make_voice.py                 makes every line that is new or changed, important events first
python -I tools/audio/make_voice.py car_down idle    only these events
python -I tools/audio/make_voice.py --force [...]    makes them again even if nothing changed
python -I tools/audio/make_voice.py --report         what the speech recogniser heard, worst lines first

Reads game/audio/dale_lines.json {"event": ["line", ...]}, writes game/assets/audio/voice/<event>_<n>.ogg and
game/audio/voice.json {"event": [{"file", "text", "secs"}, ...]}, which is written after every event, so it can be used
while this runs; the Landlord's lines also have "who": "landlord". The voices are Kokoro-82M (Apache 2.0, fetch_speech.py), the words are turned into sounds by misaki, and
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

RECIPE = 2                                # raise it when the sound of all lines should be made again
VOICE = {"bm_lewis": 1.0}                 # may be a mixture
SPEED = 0.96
TAPE = 0.955                              # played back a little slow: deeper, heavier, more tired
LUFS = -16.0
THREADS = 5
PASS = 0.86                               # how much of the line the recogniser must have understood

# The Landlord. Polite, bored, nasal: a letting agent reading from a form. Every sentence has the same middle note, and
# only a part of the rise and fall that a person would give it. Raise "recipe" to make all his lines again.
LL = {"recipe": 1, "voice": {"bm_fable": 0.6, "bm_george": 0.4}, "speed": 0.95, "tape": 0.94, "lufs": -15.0, "note": 122.0, "melody": 0.4, "pause": 0.62}

FIRST = """wave_start wave_last wave_clear act1_start car_down car_down_solo revive last_standing left_table roadkill big_air
kill_streak elite_spawn bloater_first defeat menu_welcome""".split()
# he is standing in the room himself in these, not at the microphone
IN_PERSON = {"fight_dale_wins", "fight_dale_loses", "table_power", "table_power_back", "board_finale", "board_finale_alone"}
DALE_SPEED = {"board_finale_3": 0.89, "till_dead_2": 0.89, "down_lost_2": 0.86}
DALE_SPEED.update({f"intern_yes_{i}": 1.15 for i in range(1, 4)})
# the microphone rings for a moment before he speaks
SQUEAL = {"menu_welcome_2", "act1_start_1", "boss2_intro_1", "victory_2"}
# the current goes instead of the switch
DYING = {"ll_dead"}
LL_SHORT_TAIL = {"ll_inspect_3", "ll_seen_3"}  # Keep both hill echoes, shorten their decay.

# line as written -> line as spoken. [word](/sounds/) sets the sounds, [word](+1) or (-1) moves the stress,
# {0.9} is a pause in seconds instead of the usual one between two sentences
SAY = {
    "Air's running low. Breathe less.": "Air's running low. {0.5} Breathe less.",
    "Somebody down there has more nerve than all of you.": "Somebody down [there](+1) has more nerve than all of you.",
    "Not by the handles. The handles are glue.": "Not by the handles! The handles are GLUE!",
    "Pat. Seventy-four years old. You should all be ashamed.": "Pat! Seventy-four years old. You should all be ashamed.",
    # menu, lobby
    "Shop's shut. Table's open.": "Shop's shut. {0.65} Table's open.",
    "Evening. Wipe your feet. Not on that. That's a village.": "Evening. {0.6} Wipe your feet. {0.8} Not on that. {0.45} That's a village.",
    "Dale's Hobby Hole. Yes, I know. I named it before the internet.": "Dale's Hobby [Hole](/hˈQᵊl/). {0.6} Yes, I know. {0.5} I named it before the internet.",
    "Another one. Lovely.": "Another one. {0.65} Lovely.",
    "Oh good. You.": "Oh good. {0.7} You.",
    "Gently. That cactus is hand painted.": "Gently. {0.5} [That](/ðˈat/) cactus is hand painted.",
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
    "Everything's priced to go. Mostly because it's evidence.": "Everything's priced to go. {0.6} Mostly because it's [evidence](/ˈɛvədəns/).",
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
    "That car's held together by paint.": "[That](/ðˈat/) car's held together by paint.",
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
    "Asleep. Technically.": "[Asleep](/ˌɐslˈiːp/). {0.7} Technically.",
    "He's gone to see his nan.": "He's gone to [see](/sˌiː/) his [nan](/nˈanː/).",
    "Still got it. Ow. Still got it.": "Still [got](/ɡˈɒt/) it. {0.45} Ow! {0.7} Still [got](/ɡˈɒt/) it.",
    # the table and the end
    "Cover your mouth. Cover your. Oh, for God's sake.": "Cover your mouth. {0.35} Cover your— {0.6} Oh, for God's sake.",
    "That's a flood. That's a lager flood.": "That's a flood. {0.6} That's a [lager](/lˈɑːɡɐ/) [flood](/flˌʌd/).",
    "That's hot. That's hot. Move.": "That's hot. {0.3} That's hot. {0.35} Move.",
    "Lights are gone. Carry on. They will.": "Lights are gone. Carry on. {0.75} They will.",
    "I didn't build that bit. I did not build that bit.": "I didn't build that bit. {0.8} I did [not](/nˈɒt/) build that bit.",
    "I've seen worse. I haven't, but I've been told to be supportive.": "I've seen worse. {0.8} I haven't, but I've been told to be supportive.",
    "Dead. The lot of you. Same time next Thursday?": "Dead. {0.5} The lot of you. {0.8} Same time next Thursday?",
    "Right. Who's helping me tidy up? Nobody. Typical.": "Right. {0.5} Who's helping me tidy up? {1.0} Nobody. {0.5} Typical.",
    "That one's not even a person. Still a better driver than you.": "That one's not even a person. {0.65} Still a better driver than [you](/jˈuː/).",
    # Area 51 and a half
    "Look up. No, higher. There you go.": "Look up. {0.7} No, higher. {0.85} There you go.",
    "That's not a weather balloon. I'd know. I've got the balloon.": "That's not a weather balloon. {0.55} I'd know. {0.7} I've [got](/ɡˈɒt/) the balloon.",
    "Oh good. It's found a parking space.": "Oh good. {0.7} It's found a parking space.",
    "Put that down. Put it down, it's not paid for.": "Put that down. {0.45} Put it down, it's not paid for.",
    "That's an abduction, that is. Nitro. Use your nitro.": "That's an abduction, that is. {0.5} Nitro. {0.4} Use your nitro.",
    "Going up. Ladies' wear, haberdashery, probing.": "Going up. {0.6} Ladies' wear, haberdashery, {0.35} probing.",
    "That's my good tripod. Who gave it a heat lamp?": "That's my good tripod. {0.65} Who gave it a heat lamp?",
    "Don't stand still for that one. That lamp's for lizards.": "Don't stand still for that one. {0.65} That lamp's for lizards.",
    "Tall lad, that. He used to be two short lads. I had some parts left over.": "Tall lad, that. {0.55} He used to be two short lads. {0.75} I had some parts left over.",
    "Mind the tall one. He throws things. He gets that from his mother.": "Mind the tall one. {0.45} He throws things. {0.75} He [gets](/ɡˈɛts/) that from his mother.",
    "Little grey fella. Blink and you'll miss him. Well. He'll blink. You'll miss him.": "Little grey fella. {0.5} Blink and you'll miss him. {0.7} Well. {0.45} [He'll](/hˈiːl/) blink. {0.4} [You'll](/jˈuːl/) miss him.",
    "Sold by the dozen, those. I've counted them. There's more than a dozen.": "Sold by the dozen, those. {0.6} I've counted them. {0.85} There's more than a dozen.",
    "I painted that. Took me a weekend. You're the first one to fall for it today.": "I painted that. {0.5} Took me a weekend. {0.7} You're the first one to fall for it today.",
    "Lovely bit of brushwork, that. Now it's got a car in it.": "Lovely bit of brushwork, that. {0.7} Now it's got a car in it.",
    "That was the control tower. Was.": "That was the control tower. {0.9} Was.",
    "Straight through the window. There's a door. There is a door.": "Straight through the window. {0.6} There's a door. {0.7} There [is](/ˈɪz/) a door.",
    "That's a lift, that is. It hasn't been inspected since the missile left.": "That's a lift, that is. {0.7} It hasn't been inspected since the missile left.",
    "It goes up. Coming down is your own business.": "It goes up. {0.7} Coming down is your own business.",
    # the rush, the coyotes, the worm
    "Oh, that's a lot of them. That's all of them.": "Oh, that's a lot of them. {0.85} That's [all](/ˈɔːl/) of them.",
    "Don't look round. No, do. No, don't.": "Don't look round. {0.8} No, [do](/dˈuː/). {0.6} No, [don't](/dˈQnt/).",
    "Well. That's most of them.": "Well. {0.75} That's [most](/mˈQst/) of them.",
    "I stopped watching. Is it finished?": "I stopped watching. {0.9} Is it finished?",
    "Coyotes. They're more scared of you than... no. No they're not.": "[Coyotes](/kIˈQtiz/). {0.6} They're more scared of you than— {0.75} no. {0.5} No, they're [not](/nˈɒt/).",
    "Them dogs aren't on the insurance.": "[Them](/ðˈɛm/) dogs aren't on the insurance.",
    "Don't feed them. You are feeding them.": "Don't feed them. {0.9} You [are](/ˈɑː/) feeding them.",
    "Something's under the sand. I did have a bucket of bait up there.": "Something's under the sand. {0.85} I [did](/dˈɪd/) have a bucket of bait up there.",
    "That's a worm. It's just a worm. It's a very big worm.": "That's a worm. {0.55} It's [just](/dʒˈʌst/) a worm. {0.95} It's a very [big](/bˈɪɡ/) worm.",
    "Whoever left the bait out, this is on you.": "Whoever left the bait out, {0.3} this is on [you](/jˈuː/).",
    "Both halves of it are cross now. That's a myth, by the way.": "Both halves of it are cross now. {0.95} That's a myth, by the way.",
    "You're smoking, mate. Not in a good way.": "You're smoking, mate. {0.75} Not in a good way.",
    "That's not a warning light. That's a goodbye light.": "That's not a warning light. {0.7} That's a [goodbye](/ɡʊdbˈI/) light.",
    # the Landlord
    "Good evening. This is a courtesy visit. It will not be courteous.": "Good evening. {0.7} This is a courtesy visit. {0.85} It will not be courteous.",
    "Tenants of the table. Your rent is nineteen years overdue.": "Tenants of the table. {0.75} Your rent is nineteen years overdue.",
    "Please remain still. You are being repossessed.": "Please remain still. {0.75} You are being repossessed.",
    "The rent is going up. So are you.": "The rent is going up. {0.85} So are you.",
    "Sign here. And here. And here.": "Sign here. {0.55} And here. {0.55} And here.",
    "Approved. Approved. Approved.": "Approved. {0.5} Approved. {0.5} Approved.",
    "Who touched the boiler?": "Who touched the [boiler](/bˈYᵊlə/)?",
    "You should have received a letter. You will now.": "You should have received a letter. {0.9} You will now.",
    "The flat comes furnished. With them.": "The flat comes furnished. {0.9} With them.",
    "Rejected. Poor references.": "Rejected. {0.7} Poor references.",
    "Your lease has been terminated. You are next.": "Your lease has been terminated. {0.95} You are next.",
    "There is a car on the roof. There is a car on the roof.": "There is a car [on](/ˈɒn/) the roof. {0.7} There is a car [on](/ˈɒn/) the roof.",
    "Get off my flat roof. It leaks.": "Get off my flat roof. {1.0} [It](/ˌɪʔ/) leaks.",
    "Meet your new neighbours.": "Meet your [new](/njˌuː/) neighbours.",
    "Please hold the lift. Somebody hold the lift.": "Please hold the lift. {0.85} Somebody hold the lift.",
    "Open-plan living. Throughout.": "Open-plan living. {0.8} Throughout.",
    "Please do not feed the tenants.": "Please do [not](/nˈɒt/) feed the tenants.",
}


# --- words to sounds -----------------------------------------------------------------------------------------------

_g2p = None
WORDS = {"batteries": "bˈatəɹiz"}         # words the dictionary gets wrong (it said "batter-ees")
NAMES = {"August"}                         # words that really are names when a sentence starts with them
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
        for w, ps in WORDS.items():
            _g2p.lexicon.golds[w] = _g2p.lexicon.golds[w.capitalize()] = ps
    from misaki.en import apply_stress
    # a capital letter can turn the first word into a name: "More of them" came out as "Mori of them"
    w = re.match(r"[A-Z][a-z]+", text)
    gold = _g2p.lexicon.golds
    if w and w[0] not in NAMES and w[0].lower() in gold and gold.get(w[0], gold[w[0].lower()]) != gold[w[0].lower()]:
        text = text[0].lower() + text[1:]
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
        o.intra_op_num_threads = THREADS
        d = os.path.join(dsp.DL, "kokoro")
        _tts = Kokoro.from_session(rt.InferenceSession(os.path.join(d, "kokoro-v1.0.onnx"), o, providers=["CPUExecutionProvider"]), os.path.join(d, "voices-v1.0.bin"))
    return _tts


def sentence(text, voice, speed, ll=False):
    """One sentence, dry, 44.1 kHz, cut tight. Said on its own: together, short ones run into each other."""
    from scipy import signal
    k = tts()
    v = sum(w * k.voices[n] for n, w in voice.items())
    x, _ = k.create(phonemes(text), v, speed=speed, is_phonemes=True, trim=False)
    x = signal.resample_poly(np.asarray(x, dtype=np.float64), 147, 80)            # 24 kHz to 44.1 kHz
    x = dsp.hp(dsp.rate(x, LL["tape"] if ll else TAPE), 60).astype(np.float64)
    a = np.nonzero(np.abs(x) > 0.02 * np.abs(x).max())[0]
    x = x[max(0, a[0] - int(0.025 * SR)): a[-1] + int(0.07 * SR)]
    if ll:
        x = monotone(x, LL["note"], LL["melody"])
    return _soft(x * g(-20 - active(x)))


def speech(say, voice=None, speed=None, ll=False):
    """The whole line, with the pauses a tired man leaves between his sentences. (A bored one leaves always the same.)"""
    voice = voice or (LL["voice"] if ll else VOICE)
    speed = speed or (LL["speed"] if ll else SPEED)
    want = [float(p) for p in re.findall(r"\{([\d.]+)\}", say)]
    sent, pause = [], []
    for i, m in enumerate(re.split(r"\s*\{[\d.]+\}\s*", say)):
        p = re.split(r"(?<=[.?!\u2014])\s+", m.strip())
        pause += [None] * (len(p) - 1) + ([want[i]] if i < len(want) else [])
        sent += p
    out = []
    for i, t in enumerate(sent):
        out.append(sentence(t, voice, speed, ll))
        if i < len(pause):
            w = pause[i] if pause[i] is not None else LL["pause"] if ll else 0.42 + 0.03 * min(len(t.split()), 5) + (0.08 if i == len(pause) - 1 else 0.0)
            out.append(np.zeros(int(max(0.0, w - 0.095) * SR)))                   # 95 ms of quiet come with the sentences
    return np.concatenate(out)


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
    line += hum * g(-44) + r.normal(size=n) * g(-60)
    if squeal:
        m = int(0.42 * SR)
        s = np.arange(m) / SR
        w = np.clip(s / 0.30, 0, 1) ** 2 * np.clip((0.42 - s) / 0.07, 0, 1)
        f = 2140 + 25 * np.sin(2 * np.pi * 5.5 * s)
        line[int(0.03 * SR):int(0.03 * SR) + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * w * g(-24)
    a, b = switch(seed), switch(seed + 1, 0.8)
    line[: len(a)] += a * g(-4)
    line[-len(b):] += b * g(-6)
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


# --- the Landlord ---------------------------------------------------------------------------------------------------

def _pitch(x, lo=60, hi=330, hop=0.005, win=0.040):
    """Pitch in Hz every 5 ms (0 where nothing hums), and the times. Of all paths through the likely periods it takes the
    one with the fewest jumps."""
    from scipy import signal
    fs = SR / 4
    y = signal.sosfilt(signal.butter(2, [50, 1200], "bandpass", fs=fs, output="sos"), signal.resample_poly(np.asarray(x, dtype=np.float64), 1, 4))
    n, a, b = int(win * fs), int(fs / hi), int(fs / lo) + 1
    y = np.concatenate([y, np.zeros(b)])
    m = max(1, int((len(y) - n - b) / (hop * fs)))
    lag = np.arange(a, b)
    at = [int(i * hop * fs) for i in range(m)]
    e = np.array([np.mean(y[k:k + n] ** 2) for k in at])
    q = np.zeros((m, len(lag)))
    for i, k in enumerate(at):
        if e[i] < np.percentile(e, 95) * 1e-3:
            continue
        w = y[k:k + n + b]
        s = w[:n] - w[:n].mean()
        p = np.concatenate([[0], np.cumsum(w ** 2)])
        q[i] = (signal.fftconvolve(w, s[::-1], "valid") / (np.sqrt((p[n:] - p[:-n]) * np.sum(s ** 2)) + 1e-9))[lag]
    jump = np.minimum(np.abs(np.log2(lag[:, None] / lag[None, :])) * 3.0, 1.2)
    score = q - 0.06 * np.log2(lag / a)
    back = np.zeros(score.shape, dtype=int)
    best = score[0]
    for i in range(1, m):
        t = best[None, :] - jump
        back[i] = t.argmax(1)
        best = score[i] + t.max(1)
    path = [int(best.argmax())]
    for i in range(m - 1, 0, -1):
        path.append(back[i][path[-1]])
    path = np.array(path[::-1])
    hums = (q[np.arange(m), path] > 0.55) & (e > np.percentile(e, 95) * 4e-3)
    return np.where(hums, fs / lag[path], 0.0), (np.arange(m) * hop + win * 0.75) * SR


def _swings(x):
    """Where the vocal cords close: one list of sample positions, a period apart, for every stretch that hums."""
    f, t = _pitch(x)
    y = np.asarray(dsp.lp(dsp.hp(x, 60), 900), dtype=np.float64)
    y *= np.sign(np.mean(y ** 3) + 1e-20)
    edge = np.flatnonzero(np.diff(np.concatenate([[0], (f > 0).astype(int), [0]])))
    out = []
    for a, b in zip(edge[::2], edge[1::2]):
        if b - a < 5:
            continue
        lo, hi = max(0, t[a] - 0.012 * SR), min(len(x) - 1, t[b - 1] + 0.012 * SR)
        c = max(range(a, b), key=lambda i: np.sum(y[max(0, int(t[i]) - 200): int(t[i]) + 200] ** 2))
        k = max(0, int(t[c] - 0.6 * SR / f[c]))
        first = k + int(np.argmax(y[k: int(t[c] + 0.6 * SR / f[c])]))
        marks = [first]
        for d in (1, -1):
            p = first
            while True:
                per = float(np.interp(p, t[a:b], SR / f[a:b]))
                h, r, q = int(per / 2), int(per * 0.16), int(p + d * per)
                if q - r - h < lo or q + r + h > hi or p - h < 0:
                    break
                ref = y[p - h: p + h]                                            # the next swing is where the wave looks the same again
                like = [np.dot(ref, y[q + j - h: q + j + h]) / (np.linalg.norm(y[q + j - h: q + j + h]) + 1e-9) * (1 - 0.25 * (j / (r + 1e-9)) ** 2) for j in range(-r, r + 1)]
                p = q + int(np.argmax(like)) - r
                marks.append(p)
        if len(marks) >= 4:
            out.append(np.array(sorted(marks)))
    return out


def monotone(x, note, melody, octave=1):
    """The same words at the same speed with the same mouth, but the voice stays near one note: it is cut into single
    swings of the vocal cords, and those are laid out again at the distance the new pitch wants. melody is the share of
    the rise and fall that is left. octave=2 gives only the hum, an octave lower."""
    from scipy import signal
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    runs = _swings(x)
    mid = np.median(np.concatenate([SR / np.diff(p) for p in runs]))
    out, win, hum = np.zeros(n + SR), np.zeros(n + SR), np.zeros(n)
    for p in runs:
        d = np.diff(p).astype(float)
        per = np.concatenate([d, d[-1:]])
        if len(per) > 5:
            per = signal.medfilt(np.pad(per, 2, mode="edge"), 5)[2:-2]
        hum[p[0]: p[-1]] = 1
        t = float(p[0])
        while t <= p[-1]:
            i = int(np.abs(p - t).argmin())
            h, k = int(np.median(d[max(0, i - 1): i + 1])), int(round(t))
            if p[i] - h >= 0 and p[i] + h <= n and k - h >= 0:
                w = np.hanning(2 * h + 1)[:-1]
                out[k - h: k + h] += x[p[i] - h: p[i] + h] * w
                win[k - h: k + h] += w
            t += octave * SR / (note * (SR / float(np.interp(t, p, per)) / mid) ** melody)
    out, win, hum = out[:n], win[:n], np.convolve(hum, np.ones(221) / 221, "same")
    if octave > 1:
        return out * hum
    m = np.clip(win / 0.5, 0, 1) * hum                                           # hisses and breath stay as they were
    return out / np.maximum(win, 0.35) * m + x * (1 - m)


def relay(seed, f):
    """A contactor the size of a shoebox, and the cones of forty loudspeakers jumping."""
    r = np.random.default_rng(seed)
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    x = 1.5 * np.sin(2 * np.pi * f * t * (1 + 0.6 * np.exp(-t / 0.02))) * np.exp(-t / 0.045) * np.minimum(t / 0.002, 1)
    x += 0.35 * np.sin(2 * np.pi * 410 * t + 1) * np.exp(-t / 0.02)
    for at, a, d in ((0.0, 1.0, 0.0016), (0.011 + 0.004 * r.random(), 0.7, 0.0022), (0.034, 0.25, 0.003)):
        i = int(at * SR)
        x[i:] += a * np.exp(-t[: n - i] / d) * r.normal(size=n - i)
    return x / np.abs(x).max()


def ship(dry, seed, dying=False):
    """Loudspeakers all round the rim of a building 46 metres wide, high up, with hills behind."""
    r = np.random.default_rng(seed)
    f64 = lambda a: np.asarray(a, dtype=np.float64)
    low = f64(dsp.lp(monotone(dry, LL["note"], LL["melody"], 2), 750))           # an octave below, for the size of him
    low *= g(-18 - active(low))
    x = f64(dsp.comp(dsp.hp(dry, 100) * g(-20 - active(dry) + 6), thr=-28, ratio=5, att_ms=4, rel_ms=140))
    for f, db, q in ((260, 1.5, 1.2), (590, -4.5, 1.1), (1080, 5.5, 1.9), (2450, 3.0, 1.5)):   # through the nose
        x = f64(dsp.bell(x, f, db, q))
    x *= g(-18 - active(x))
    lead, tail = 0.24, 0.55 if dying else 0.33
    n = int((lead + tail) * SR) + len(x)
    i = int(lead * SR)
    t = np.arange(n) / SR
    line = np.zeros(n)
    line[i:i + len(x)] += x
    twin = f64(dsp.rate(x, 2 ** (9 / 1200)))                                     # not quite one voice: nine cents and 19 ms apart,
    j = i + int(0.019 * SR)
    line[j:j + len(twin)] += twin * g(-8)
    ring = x * np.sin(2 * np.pi * 43 * t[: len(x)]) * 1.41                       # and a little metal
    line[i:i + len(x)] += f64(dsp.hp(ring, 200)) * g(-14) + low * g(-7)
    slow = np.ones(n)
    if dying:
        s = np.clip((t - (n / SR - tail)) / tail, 0, 1)
        slow = 1 - 0.7 * s ** 1.5
    ph = 2 * np.pi * 50 * np.cumsum(slow) / SR
    hum = sum(a * np.sin(k * ph + p) for k, a, p in ((1, 0.8, 0.2), (2, 1.0, 0.3), (3, 0.6, 1.9), (4, 0.5, 0.8), (6, 0.5, 2.2), (9, 0.2, 0.1), (14, 0.15, 1.2)))
    on = np.clip((t - 0.012) / 0.05, 0, 1) * np.clip((n / SR - 0.10 - t) / 0.02, 0, 1)
    line += (hum * g(-36 if dying else -43) * slow ** 2 + r.normal(size=n) * g(-62)) * on
    a, b = relay(seed, 58), relay(seed + 1, 47)
    line[: len(a)] += a * g(-3.5)
    j = n - int(0.13 * SR)
    line[j:] += b[: n - j] * g(-13 if dying else -7)
    # the amplifier, and horns taller than a man: more bottom than the tannoy, and nothing on top
    y = f64(dsp.sat(dsp.bell(dsp.hp(line, 90), 1900, 3.0, 0.8), 8.0, 0.10))
    y = f64(dsp.lp(dsp.hp(y, 125, 3), 4200, 3))
    for f, db, q in ((210, 1.0, 1.0), (480, 1.5, 2.5), (1020, 2.5, 3.0), (1650, -2.0, 2.5), (2300, 2.5, 3.0), (3300, 1.5, 4.0)):
        y = f64(dsp.bell(y, f, db, q))
    y = f64(dsp.shelf(y, 1900, 3.5))                                             # a battle is loud, the words have to get through
    y = np.concatenate([y * g(-20 - active(y)), np.zeros(int(0.75 * SR))])
    out = y.copy()
    for sec, db in ((0.011, -7), (0.027, -9), (0.052, -12)):                     # the horns further round the rim
        k = int(sec * SR)
        out[k:] += f64(dsp.lp(y, 2600, 1))[:-k] * g(db)
    near = out.copy()
    for sec, db, f in ((0.27, -10.5, 1700), (0.43, -16.0, 1100)):                # and the hills
        k = int(sec * SR)
        out[k:] += f64(dsp.lp(dsp.hp(near, 160), f))[:-k] * g(db)
    return f64(dsp.reverb(out, "outdoor", -19, tail=False))


# --- the finished file ----------------------------------------------------------------------------------------------

def landlord(event):
    return event.startswith("ll_")


def finish(y, lufs=LUFS):
    y = y * g(lufs - active(y))
    for _ in range(3):
        z = np.asarray(dsp.limit(y, -2.0, 2.0, 60.0), dtype=np.float64)
        d = lufs - active(z)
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


# Dustin's factory announcements, through a small built-in speaker.
DV = {"voice": {"bf_emma": 0.7, "bf_lily": 0.3}, "speed": 1.08, "recipe": 1}
DV_SPEED = {"dv_eaten_2": 0.94}  # separate "foreign" from "object" over Hunger


def make(id, event, say, speed=None, voice=None):
    seed = int(hashlib.md5(id.encode()).hexdigest()[:8], 16)
    if event.startswith("dv_"):
        parts = [sentence(t, DV["voice"], speed or DV["speed"]) for t in re.split(r"(?<=[.!?])\s+", say)]
        x = np.concatenate([np.r_[np.zeros(2205), monotone(dsp.rate(t, 1.12), 245, 0.32)] for t in parts])
        if len(x) > 3.92 * SR:
            x = dsp.rate(x, len(x) / (3.92 * SR))
        y = finish(dsp.lp(dsp.hp(x, 320), 7800), -15.0)
        return np.pad(y, (0, max(1323, SR - len(y))))
    dry = speech(say, voice, speed, landlord(event))
    if event == "intern_yes":
        # Keep the words and shorten the empty PA lead and room decay.
        if len(dry) > 1.81 * SR:
            dry = dsp.rate(dry, len(dry) / (1.81 * SR))
        y = tannoy(dry, seed)[int(.1 * SR):int(2.28 * SR)].copy()
        y[:220] *= np.linspace(0, 1, 220)
        y[-2205:] *= np.linspace(1, 0, 2205)
        return finish(y)
    if landlord(event):
        y = ship(dry, seed, event in DYING)
        if id in LL_SHORT_TAIL:
            y = y[:-int(0.41 * SR)]
            fade = int(0.05 * SR)
            y[-fade:] *= np.linspace(1, 0, fade)
        return finish(y, LL["lufs"])
    return finish(in_person(dry, seed) if event in IN_PERSON else tannoy(dry, seed, id in SQUEAL))


# --- does anybody understand him? -----------------------------------------------------------------------------------

_asr = None
SAME = {"fiberglass": "fibreglass", "apologize": "apologise", "civilization": "civilisation", "okay": "ok", "'em": "them", "vacuum": "vacuum", "hoover": "hoover", "fella": "fellow", "feller": "fellow",
        "oh": "o", "ooh": "o", "ow": "ow", "gonna": "going to", "yeah": "yes", "alright": "all right", "till": "til", "percent": "%", "favor": "favour", "hallway": "hall way", "windscreen": "wind screen", "neighbors": "neighbours"}
NUM = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "seventeen": 17, "nineteen": 19, "twenty": 20, "forty": 40, "fifty": 50}


def words(t):
    t = t.replace("%", " percent")
    t = t.lower().replace("’", "'").replace("-", " ").replace("½", " and a half").replace("51.5", "51 and a half")
    out = []
    for w in re.findall(r"[a-z0-9']+", t):
        w = SAME.get(w, w)
        out += w.split()
    # number words to digits: "fifty one" and "51", "two thousand and nine" and "2009"
    s = " " + " ".join(out) + " "
    s = s.replace(" two thousand and nine ", " 2009 ").replace(" twenty five ", " 25 ").replace(" fifty one ", " 51 ").replace("'", "")
    s = s.replace(" seventy five ", " 75 ")
    s = s.replace(" seventy four ", " 74 ").replace(" nineteen ninety eight ", " 1998 ")
    s = s.replace(" nineteen ninety four ", " 1994 ").replace(" ninety four ", " 94 ")
    s = s.replace(" thirty ", " 30 ").replace(" nineteen eighty six ", " 1986 ")
    s = s.replace(" ninety one ", " 91 ").replace(" nineteen eighty seven ", " 1987 ")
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
        _asr = WhisperModel(os.path.join(dsp.DL, "whisper_small"), device="cpu", compute_type="int8", cpu_threads=THREADS)
    from scipy import signal
    y = signal.resample_poly(np.asarray(x, dtype=np.float64), 160, 441).astype(np.float32)
    y = np.concatenate([np.zeros(4000, np.float32), y, np.zeros(8000, np.float32)])
    seg, _ = _asr.transcribe(y, language="en", beam_size=5, temperature=0.0, condition_on_previous_text=False, vad_filter=False)
    return " ".join(s.text.strip() for s in seg)


# --- everything together --------------------------------------------------------------------------------------------

def key(id, event, text):
    if event.startswith("dv_"):
        recipe = [DV, text]
        if id in DV_SPEED:
            recipe.append(DV_SPEED[id])
        return hashlib.sha1(json.dumps(recipe).encode()).hexdigest()[:16]
    if landlord(event):
        recipe = [LL, SAY.get(text, text), event in DYING]
        if id in LL_SHORT_TAIL:
            recipe.append("short_tail_2")
        return hashlib.sha1(json.dumps(recipe).encode()).hexdigest()[:16]
    return hashlib.sha1(json.dumps([RECIPE, VOICE, DALE_SPEED.get(id, SPEED), TAPE, LUFS, SAY.get(text, text), event in IN_PERSON, id in SQUEAL]).encode()).hexdigest()[:16]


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
            ok = [{"file": "%s_%d.ogg" % (e, i + 1), "text": t, "secs": state["%s_%d" % (e, i + 1)]["secs"], **({"who": "landlord"} if landlord(e) else {"who": "dustin"} if e.startswith("dv_") else {})} for i, t in enumerate(lines[e])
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
            usual = DV_SPEED.get(id, DV["speed"]) if e.startswith("dv_") else LL["speed"] if landlord(e) else DALE_SPEED.get(id, SPEED)
            for speed in (usual, usual * 0.93, usual * 1.06, usual * 0.87):
                y = make(id, e, SAY.get(text, text), speed)
                h = hear(y)
                a = alike(text, h)
                if best is None or a > best[0] + 0.02:
                    best = (a, y, h, speed)
                if a >= PASS:
                    break
            a, y, h, speed = best
            dsp.write_ogg(path, y, 5.0)
            z, sr = sf.read(path, dtype="float32")
            state[id] = {"key": k, "text": text, "secs": round(len(z) / sr, 3), "alike": round(a, 3), "heard": h, "speed": round(speed, 3)}
            made += 1
            print("%s %-20s %5.2f s  %.2f%s  %s" % ("ok  " if a >= PASS else "WEAK", id, len(z) / sr, a, "" if speed == usual else " (speed %.2f)" % speed, text if a >= PASS else text + "   HEARD: " + h), flush=True)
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
