"""Fetches what band.py needs for the jingles: the FluidSynth program (LGPL, only run while building, nothing of it is
in the game) and the MuseScore_General soundfont (MIT, its notes are in the jingles, so its names stay in the credits).
python -I tools/audio/fetch_band.py"""
import hashlib
import os
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DL = os.path.join(ROOT, ".cache", "dl")
S = "https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/"
FILES = [
    ("fluidsynth", "fs.zip", "https://github.com/FluidSynth/fluidsynth/releases/download/v2.6.4/fluidsynth-v2.6.4-win10-x64-cpp11.zip",
     "c61d0a5df1228b67efed6d7265ca51075153f6d7edb5d38bbb5fc4b806282ac4"),
    ("musescore_general", "MuseScore_General.sf3", S + "MuseScore_General.sf3",
     "5b85b6c2c61d10b2b91cddd41efcce7b25cd31c8271d511c73afafbef20b6fa3"),
    ("musescore_general", "MuseScore_General_License.md", S + "MuseScore_General_License.md",
     "5ad8d737e13c7f01f5b9674872a82a92b4ba253603e8ed14b9db12293550b4b9"),
]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    for folder, name, url, want in FILES:
        d = os.path.join(DL, folder)
        os.makedirs(d, exist_ok=True)
        to = os.path.join(d, name)
        if not os.path.exists(to):
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; asset-fetch/1.0)"})
            with urllib.request.urlopen(req, timeout=120) as r, open(to + ".part", "wb") as f:
                for b in iter(lambda: r.read(1 << 20), b""):
                    f.write(b)
            if sha(to + ".part") != want:
                sys.exit("%s is not the file these tools were made with (look at %s.part before using it)" % (url, to))
            os.replace(to + ".part", to)
        elif sha(to) != want:
            sys.exit("%s is not the file these tools were made with" % to)
        print("have", to)
    app = os.path.join(DL, "fluidsynth", "app")
    if not os.path.isdir(app):
        with zipfile.ZipFile(os.path.join(DL, "fluidsynth", "fs.zip")) as z:
            z.extractall(app)
        print("unpacked", app)


if __name__ == "__main__":
    main()
