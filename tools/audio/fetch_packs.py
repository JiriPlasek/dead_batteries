"""Download the CC0 sound packs used by the game (OpenGameArt mirrors), politely and once.

Every pack goes into its own new folder .cache/dl/oga_<name>/ and is treated as data only.
Run:  python -I tools/audio/fetch_packs.py
"""
import json
import os
import sys
import time
import urllib.request
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DL = os.path.join(ROOT, ".cache", "dl")
UA = "Mozilla/5.0 (compatible; asset-fetch/1.0)"
OGA = "https://opengameart.org/sites/default/files/"

# name: (zip file, page, author, licence)
PACKS = {
    "kenney_interface": ("kenney_interfaceSounds.zip", "https://opengameart.org/content/interface-sounds", "Kenney (kenney.nl)", "CC0 1.0"),
    "kenney_casino": ("kenney_casino-audio.zip", "https://opengameart.org/content/54-casino-sound-effects-cards-dice-chips", "Kenney (kenney.nl)", "CC0 1.0"),
    "kenney_rpg": ("RPGsounds_Kenney.zip", "https://opengameart.org/content/50-rpg-sound-effects", "Kenney (kenney.nl)", "CC0 1.0"),
    "kenney_digital": ("Digital_SFX_Set.zip", "https://opengameart.org/content/63-digital-sound-effects-lasers-phasers-space-etc", "Kenney (kenney.nl)", "CC0 1.0"),
    "kenney_ui": ("UI_SFX_Set.zip", "https://opengameart.org/content/51-ui-sound-effects-buttons-switches-and-clicks", "Kenney (kenney.nl)", "CC0 1.0"),
    "kenney_jingles": ("jingleSounds_Kenney.zip", "https://opengameart.org/content/85-short-music-jingles", "Kenney (kenney.nl)", "CC0 1.0"),
    "rd_100sfx": ("100-CC0-SFX_0.zip", "https://opengameart.org/content/100-cc0-sfx", "rubberduck", "CC0 1.0"),
    "rd_100sfx2": ("sfx_100_v2.zip", "https://opengameart.org/content/100-cc0-sfx-2", "rubberduck", "CC0 1.0"),
    "rd_creature": ("80-CC0-creature-SFX_0.zip", "https://opengameart.org/content/80-cc0-creature-sfx", "rubberduck", "CC0 1.0"),
    "rd_creature2": ("80-CC0-creature-sfx-2.zip", "https://opengameart.org/content/80-cc0-creture-sfx-2", "rubberduck", "CC0 1.0"),
    "rd_breaking": ("sfx_breaking_and_falling.zip", "https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx", "rubberduck", "CC0 1.0"),
    "rd_water": ("water-splash-slime-sfx.zip", "https://opengameart.org/content/40-cc0-water-splash-slime-sfx", "rubberduck", "CC0 1.0"),
    "rd_metalwood": ("100-CC0-wood-metal-SFX.zip", "https://opengameart.org/content/100-cc0-metal-and-wood-sfx", "rubberduck", "CC0 1.0"),
    "rd_rpg": ("80-CC0-RPG-SFX_0.zip", "https://opengameart.org/content/80-cc0-rpg-sfx", "rubberduck", "CC0 1.0"),
    "rd_loops": ("sfx_loops.zip", "https://opengameart.org/content/30-cc0-sfx-loops", "rubberduck", "CC0 1.0"),
    "rd_scifi": ("60-sci-fi-sfx_0.zip", "https://opengameart.org/content/60-cc0-sci-fi-sfx", "rubberduck", "CC0 1.0"),
}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for name, (fname, page, author, licence) in PACKS.items():
        folder = os.path.join(DL, "oga_" + name)
        zpath = os.path.join(folder, fname)
        if not os.path.exists(zpath):
            os.makedirs(folder, exist_ok=True)
            req = urllib.request.Request(OGA + fname, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            with open(zpath + ".part", "wb") as f:
                f.write(data)
            os.replace(zpath + ".part", zpath)
            with open(os.path.join(folder, "source.json"), "w", encoding="utf-8") as f:
                json.dump({"file": OGA + fname, "page": page, "author": author, "licence": licence}, f, indent=1)
            time.sleep(1.0)
        out = os.path.join(folder, "files")
        if not os.path.isdir(out):
            with zipfile.ZipFile(zpath) as z:
                z.extractall(out)
        n = sum(len(fs) for _, _, fs in os.walk(out))
        print("%-18s %7.1f MB  %4d files" % (name, os.path.getsize(zpath) / 1e6, n))


if __name__ == "__main__":
    main()
