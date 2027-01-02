"""Writes docs/credits_audio.md from what the builds really used.   python -I tools/audio/make_credits.py
With --music-only, update just the new original scores in both credits files.
The game reads the two tables (must be credited, free to use); the file list at the end is the full record."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "docs", "credits_audio.md")
SHORT = {"CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/", "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0/", "CC BY 2.5": "https://creativecommons.org/licenses/by/2.5/",
         "CC0": "https://creativecommons.org/publicdomain/zero/1.0/"}
PACKS = {  # OpenGameArt packs, key before the colon -> title, author, page
    "kenney_casino": ("Casino Audio", "Kenney (kenney.nl)", "https://opengameart.org/content/54-casino-sound-effects-cards-dice-chips"),
    "kenney_digital": ("Digital SFX Set", "Kenney (kenney.nl)", "https://opengameart.org/content/63-digital-sound-effects-lasers-phasers-space-etc"),
    "kenney_interface": ("Interface Sounds", "Kenney (kenney.nl)", "https://opengameart.org/content/interface-sounds"),
    "kenney_jingles": ("Music Jingles", "Kenney (kenney.nl)", "https://opengameart.org/content/85-short-music-jingles"),
    "kenney_rpg": ("RPG Audio", "Kenney (kenney.nl)", "https://opengameart.org/content/50-rpg-sound-effects"),
    "kenney_ui": ("UI SFX Set", "Kenney (kenney.nl)", "https://opengameart.org/content/51-ui-sound-effects-buttons-switches-and-clicks"),
    "rd_100sfx": ("100 CC0 SFX", "rubberduck", "https://opengameart.org/content/100-cc0-sfx"),
    "rd_100sfx2": ("100 CC0 SFX #2", "rubberduck", "https://opengameart.org/content/100-cc0-sfx-2"),
    "rd_breaking": ("75 CC0 breaking / falling / hit SFX", "rubberduck", "https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx"),
    "rd_creature": ("80 CC0 creature SFX", "rubberduck", "https://opengameart.org/content/80-cc0-creature-sfx"),
    "rd_creature2": ("80 CC0 creature SFX #2", "rubberduck", "https://opengameart.org/content/80-cc0-creture-sfx-2"),
    "rd_loops": ("30 CC0 SFX loops", "rubberduck", "https://opengameart.org/content/30-cc0-sfx-loops"),
    "rd_metalwood": ("100 CC0 metal and wood SFX", "rubberduck", "https://opengameart.org/content/100-cc0-metal-and-wood-sfx"),
    "rd_rpg": ("80 CC0 RPG SFX", "rubberduck", "https://opengameart.org/content/80-cc0-rpg-sfx"),
    "rd_scifi": ("60 CC0 Sci-Fi SFX", "rubberduck", "https://opengameart.org/content/60-cc0-sci-fi-sfx"),
    "rd_water": ("40 CC0 water / splash / slime SFX", "rubberduck", "https://opengameart.org/content/40-cc0-water-splash-slime-sfx"),
}
FONT = ("MuseScore_General SoundFont (instrument samples)",
        "Frank Wen (FluidR3, copyright 2000-2002, 2008); Michael Cowgill (FluidR3Mono, 2014-17); S. Christian Collins (MuseScore_General, 2018-19); Ethan Winer (temple blocks, 2002); Michael Schorsch (drumline cymbals, 2016)",
        "https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/", "MIT")


def load(name, default=None):
    p = name if os.path.isabs(name) else os.path.join(HERE, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def row(*c):
    return "| " + " | ".join(re.sub(r"\s+", " ", str(x)).replace("|", "/").strip() for x in c) + " |"


def ids(v):
    return ", ".join(sorted(set(v)))


def insert_music(text, credits):
    """Keep the other credits, including hand-written notes, exactly as they are."""
    tracks = {k for group in credits for k in group}
    out = []
    found = False
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        old = re.search(r" \| tools/audio/build_[^|]+ \| own work \| music: (.+) \|$", body)
        if old and set(old[1].split(", ")) <= tracks:
            continue
        out.append(line)
        if body.endswith(" | music: down_boss |"):
            found = True
            ending = line[len(body):]
            out.extend(r + ending for r in credits.values())
    if not found:
        raise ValueError("Missing down_boss credit")
    return "".join(out)


def main():
    if sys.argv[1:] not in ([], ["--music-only"]):
        sys.exit("Usage: make_credits.py [--music-only]")
    used = {}
    for f in ("sfx_used.json", "ambience_used.json"):
        for id, keys in (load(f) or {}).items():
            for k in keys:
                used.setdefault(k, []).append(id)
    son = load("sonniss_sources.json")
    music = load(os.path.join(ROOT, "game", "audio", "music.json"), {})
    must, free, files, strange = [], [], {}, []
    scores = {}
    pieces = {}                                      # one piece may be used for several tracks
    for id, m in music.items():
        pieces.setdefault((m["title"], m["author"], m["url"], m["licence"]), []).append(id)
    for (title, author, url, lic), v in pieces.items():
        r = [title, author, url, None, "music: %s (cut, levelled%s)" % (", ".join(v), ", made to loop" if music[v[0]].get("loop", True) else "")]
        if lic in ("CC BY 4.0", "CC BY 3.0", "CC BY 2.5"):
            r[3] = "[%s](%s), modified" % (lic, SHORT[lic])
            must.append(r)
        elif lic == "CC0" or lic.startswith("Public domain"):
            r[3] = "CC0 1.0" if lic == "CC0" else "Public domain"
            free.append(r)
        elif lic == "own work" and v[0] in ("down", "down_boss"):
            free.append([title, author, "tools/audio/build_down.py", lic, "music: " + v[0]])
        elif lic == "own work" and v == ["boss3"]:
            free.append([title, author, "tools/audio/locked_rotor.py", lic, "music: boss3"])
        elif lic == "own work" and v[0].startswith("dustin_"):
            free.append([title, author, "tools/audio/build_lockjaw.py", lic, "music: " + ", ".join(v)])
        elif lic == "own work" and url.startswith("tools/audio/build_"):
            credit = [title, author, url, lic, "music: " + ", ".join(v)]
            free.append(credit)
            scores[tuple(v)] = row(*credit)
        elif lic == "own work":
            free.append([title, author, "tools/audio/dies_irae.py", "own work; the tunes are in the public domain", "music: " + ", ".join(v)])
            used.setdefault("soundfont:MuseScore_General", []).extend(v)       # organ, strings, harpsichord, choir
        else:
            strange.append((", ".join(v), lic))
    if "--music-only" in sys.argv:
        for path in (OUT, os.path.join(ROOT, "CREDITS.md")):
            with open(path, encoding="utf-8", newline="") as f:
                before = f.read()
            after = insert_music(before, scores)
            if after != before:
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(after)
            print("%s: %d original scores" % (path, len(scores)))
        return
    libs, packs = {}, {}
    for k, v in used.items():
        if k.startswith("soundfont"):
            must.append([FONT[0], FONT[1], FONT[2], "MIT, notices must stay", "notes played in: " + ids(v)])
        elif k in son:
            libs.setdefault((son[k]["library"], son[k]["bundle"], son[k]["url"]), []).append((k, v))
        elif k.split(":")[0] in PACKS:
            packs.setdefault(k.split(":")[0], []).append((k.split(":", 1)[1], v))
        else:
            strange.append((k, "no source on record, used in " + ids(v)))
    for p, v in sorted(packs.items()):
        t, a, u = PACKS[p]
        free.append([t, a, u, "CC0 1.0", ids(i for _, w in v for i in w)])
        files["%s, %s (CC0 1.0, %s)" % (a, t, u)] = sorted(n for n, _ in v)
    voice = load(os.path.join(ROOT, "game", "audio", "voice.json"), {})
    if voice:
        free.append(["Kokoro-82M, voice of Dale, of the Landlord, of the robot vacuum and of its monks (speech model; the recordings were made with it)", "hexgrad; ONNX version by thewh1teagle and taylorchu", "https://huggingface.co/hexgrad/Kokoro-82M", "Apache 2.0", "all announcements, the robot and the choir in boss3_fast"])
    n_lib = 0
    for (lib, bundle, url), v in sorted(libs.items(), key=lambda i: i[0][0].lower()):
        q = re.split(r"\s+[-–—]\s+", lib.strip(), maxsplit=1)
        vendor, title = (q[0], q[1]) if len(q) == 2 else (lib, "sound library")
        free.append(["%s (%s)" % (title, bundle), vendor, url, "Sonniss GameAudioGDC licence", ids(i for _, w in v for i in w)])
        files["%s (%s)" % (lib.strip(), bundle)] = sorted(os.path.basename(son[k]["file"]) for k, _ in v)
        n_lib += 1
    if strange:
        for s in strange:
            print("NO CLEAR LICENCE:", *s)
        sys.exit(1)
    head = "| Asset | Author | Source | Licence | Used for |\n|---|---|---|---|---|\n"
    t = """# Audio credits

Generated by `tools/audio/make_credits.py` from what the audio builds really used. Nothing here is non-commercial, share-alike or sampling-only.

The way down (AUD-0048) uses original procedural effects from tools/audio/sfx_down.py and an original flood recording generated with OpenAI Sound (tools/audio/down_water.wav).

The table_rattle effects use original Foley generated with OpenAI Sound.
The Till uses original modal synthesis and clockwork Foley generated with OpenAI Sound.
Jump pads combine original resonances with Foley generated with OpenAI Sound.
Crop Duster motor and dive use OpenAI Sound (tools/audio/motor64.wav). Other Crop Duster effects synthesized in tools/audio/sfx_duster.py.

The van chime, petrol hose and acid spray use OpenAI Sound (tools/audio/van.wav and tools/audio/hose.wav). These, roof_over and saucer_lock layer the credited vehicle, liquid and electrical effects in tools/audio/sfx_small.py.

Best Before 1987 layers the credited impacts and scrapes with steel, pressure and food Foley generated with OpenAI Sound (tools/audio/sheet.wav, barrel.wav, strain.wav, pinhole.wav, beans.wav and the hose above). Recipe in tools/audio/sfx_tins.py.

The Moth combines OpenAI Sound fabric, sail and powder takes (tools/audio/felt.wav, sail.wav and scales.wav) with the credited cloth, paper and room effects in tools/audio/sfx_moth.py. Dale uses the same Kokoro voice and tannoy as the other announcements.

The desk fan and table drop use OpenAI Sound (tools/audio/deskfan.wav and tools/audio/timber.wav). They and whoosh_flip reuse the credited room, car, cloth and impact effects in tools/audio/sfx_small.py.

Round door grinding generated with OpenAI Sound (tools/audio/roll63.wav). Rams, switch and shutter synthesized in tools/audio/sfx_down.py.
The Residents' Association layers existing project Foley with rat calls generated with OpenAI Sound (tools/audio/rats62.wav).
The happy_tune organ waltz and drum machine are original music for Dead Batteries.

Everything was changed: cut, mixed, filtered, pitched, levelled or made to loop. No file ships as it was downloaded. Sounds without a source below
are computed by the scripts in `tools/audio/`. Four tunes are old and free: the "Dies irae" (Gregorian chant, 13th century) and the Toccata and
Fugue in D minor (J. S. Bach, BWV 565) in the music of the last boss, "Colonel Bogey" (Kenneth J. Alford, 1914) and "Greensleeves"
(traditional) as car horns.

## Must be credited in the game

"""
    t += head + "\n".join(row(*r) for r in must)
    t += "\n\n## Free to use without credit\n\n" + head + "\n".join(row(*r) for r in free)
    t += """

## Licence notes

- Sonniss GameAudioGDC licence: royalty-free, also in commercial products, may be changed, no credit needed. The sounds may not be sold or passed on as sounds, nobody may claim to have made them, and they may not be used to train or feed AI. It is the same in every yearly bundle.
%s- CC BY asks for the name, the title, a link to the source, the licence and a word that the work was changed. All five are in the first table.
%s
## Every file that was used

""" % ("- The voices of Dale, of the Landlord, of the robot vacuum and of its choir are synthetic (Kokoro-82M, Apache 2.0).\n" if voice else "", "- Bogart VGM asks for this link as well: https://www.facebook.com/BogartVGM/\n" if any("Bogart" in m["author"] for m in music.values()) else "")
    for k in sorted(files, key=str.lower):
        t += "- **%s**: %s\n" % (k, "; ".join(files[k]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(t)
    print("%s: %d must be credited, %d free (%d Sonniss libraries), %d files" % (OUT, len(must), len(free), n_lib, sum(map(len, files.values()))))


if __name__ == "__main__":
    main()
