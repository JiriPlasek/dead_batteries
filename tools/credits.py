"""Collects docs/credits_*.md into CREDITS.md (ships next to the game) and game/credits.txt (shown in the game).

Run from anywhere:  python tools/credits.py
Works whose licence asks for a credit stand in tables under a heading that starts with "Must be credited".
"""
import glob, os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ORDER = ["characters", "structures", "vehicles", "guns", "props", "fx", "audio", "polyhaven"]
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

ENGINE = """## Engine

Built with [Godot Engine](https://godotengine.org) 4.7.2. Copyright (c) 2014-present Godot Engine contributors, copyright
(c) 2007-2014 Juan Linietsky, Ariel Manzur. MIT licence: https://godotengine.org/license. Godot itself contains other
free software, listed with its licences at https://github.com/godotengine/godot/blob/4.7.2-stable/COPYRIGHT.txt.

## Fonts of the interface

| Font | Designer | Licence |
|---|---|---|
| [Anton](https://fonts.google.com/specimen/Anton) | Vernon Adams | SIL Open Font License 1.1 |
| [Barlow Condensed](https://fonts.google.com/specimen/Barlow+Condensed) | Jeremy Tribby | SIL Open Font License 1.1 |
| [Permanent Marker](https://fonts.google.com/specimen/Permanent+Marker) | Font Diner | Apache License 2.0 |

The licence texts are inside the game's data, in `assets/fonts/`.
"""


def rows(text):
    """Table rows under the headings that demand a credit."""
    on, head = False, None
    for line in text.splitlines():
        if line.startswith("#"):
            on, head = "must be credited" in line.lower(), None
        elif on and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if head is None:
                head = [c.lower() for c in cells]
            elif not set("".join(cells)) <= set("-: "):
                yield dict(zip(head, cells))
        else:
            head = None                              # The next table has a head of its own.


def plain(s):
    return LINK.sub(r"\1", s).replace("`", "").replace("**", "")


docs = {re.search(r"credits_(\w+)\.md", p)[1]: open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(ROOT, "docs", "credits_*.md"))}
names = sorted(docs, key=lambda n: (ORDER.index(n) if n in ORDER else 99, n))

md = ["# Credits", "", "Made by scripts in `tools/`, unless a table below names somebody.", "", ENGINE]
for n in names:
    text = docs[n].strip()
    text = re.sub(r"^(#+) ", lambda m: "#" + m[1] + " ", text, flags=re.M)
    md += [text, ""]
open(os.path.join(ROOT, "CREDITS.md"), "w", encoding="utf-8", newline="\n").write("\n".join(md))

must = []
for n in names:
    for r in rows(docs[n]):
        must.append((n, plain(r.get("asset", "?")), plain(r.get("author", "?")), plain(r.get("licence", "?")).split(";")[0], r))
out = ["DEAD BATTERIES", "Six grown adults. One enormous table. No insurance.", "",
       "Built with Godot Engine (MIT licence, godotengine.org/license).",
       "Fonts: Anton by Vernon Adams and Barlow Condensed by Jeremy Tribby (SIL Open Font License), Permanent Marker by Font Diner (Apache License 2.0).", ""]
music = [m for m in must if m[0] == "audio"]
if music:
    out += ["MUSIC AND SOUND"] + ['"%s" by %s (%s)' % m[1:4] for m in music]
    if any("Bogart" in m[2] for m in music):
        out += ["Bogart VGM: www.facebook.com/BogartVGM"]                  # The author asks for this link.
    out += [""]
people = {}
for m in must:
    if m[0] != "audio":
        people.setdefault((m[2], m[3]), []).append(m[1])
if people:
    out += ["CLOTHES AND MODELS, REWORKED FOR THIS GAME"] + ["%s: %s (%s)" % (a, ", ".join(v), l) for (a, l), v in sorted(people.items())] + [""]
if "mocap.cs.cmu.edu" in docs.get("characters", ""):
    out += ["MOTION CAPTURE", "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.", ""]
out += ["SCANNED MATERIALS, ROCKS, PLANTS AND SKIES", "Poly Haven and ambientCG, given away for free by people who deserve better (CC0).", "",
        "The full list with links is in the file CREDITS.md next to the game."]
open(os.path.join(ROOT, "game", "credits.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("%d sources that must be credited, from %s" % (len(must), ", ".join(names)))
