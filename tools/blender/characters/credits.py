"""Writes docs/credits_characters.md: every third-party asset the character scripts use, with author, source and licence.
MakeHuman assets are found by reading the scripts themselves, so the list cannot fall behind them.
.cache/venv/Scripts/python.exe -I credits.py"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INDEX = json.load(open(ROOT / ".cache/recon/packs_index.json", encoding="utf-8"))
SYSTEM = "makehuman_system_assets"
OK = {"CC0": "CC0 1.0", "CC-BY": "CC BY 4.0"}
sys.path.insert(0, str(HERE))


def functions(path):
    """{function name: source}"""
    s = path.read_text(encoding="utf-8")
    parts = re.split(r"^def (\w+)", s, flags=re.M)
    out = {"": parts[0]}
    for n, b in zip(parts[1::2], parts[2::2]):
        out[n] = b
    return out


def used():
    """(pack, asset) -> set of characters"""
    u = {}
    for f in sorted(HERE.glob("*_geo.py")) + sorted(HERE.glob("*_paint.py")) + [HERE / "earl_base.py", HERE / "plastic_dress.py", HERE / "lib/look.py"]:
        F = functions(f)
        all_ = {"hero": "all players", "look": "all players", "earl": "big_earl", "plastic": "plastic_soldier_rifle, plastic_soldier_bazooka"}.get(f.stem.split("_")[0], "several")
        shared = [k for k in F if not re.match(r"(geo|paint)_", k)]
        for n, b in F.items():
            m = re.match(r"(?:geo|paint)_(\w+)", n)
            who = m.group(1) if m else None
            for p, a in re.findall(r'"([a-z_]+\d*):([\w\-]+)"', b):
                if p in INDEX:
                    u.setdefault((p, a), set()).add(who or all_)
            for a in re.findall(r'"(?:clothes|hair|eyes|teeth|eyebrows|eyelashes|tongue)/([\w\-]+)/', b):
                u.setdefault((SYSTEM, a), set()).add(who or all_)
            for a in re.findall(r'"(?:clothes|hair|eyes|teeth|eyebrows|eyelashes|tongue)/(\w+)/\1\.png"', b):
                u.setdefault((SYSTEM, a), set()).add(who or all_)
            for a in re.findall(r'"((?:old|middleage|young)_\w+_(?:fe)?male\d*)"', b):
                u.setdefault((SYSTEM, a), set()).add(who or all_)
            for a in re.findall(r'teeth="(teeth_\w+)"', b):
                u.setdefault((SYSTEM, a), set()).add(who or all_)
    from people import WHO
    for who, d in WHO.items():
        u.setdefault((SYSTEM, d["teeth"]), set()).add(who)
        for a in d["skin"][:2]:
            if a:
                u.setdefault(tuple(a.split(":")) if ":" in a else (SYSTEM, a), set()).add(who)
    return u


def rows():
    out = []
    for (p, a), who in sorted(used().items()):
        it = [i for i in INDEX.get(p, {}).get("items", ()) if i["name"] == a]
        if p == SYSTEM:
            out.append((a, "MakeHuman team and contributors", "https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html", "CC0 1.0", who))
            continue
        assert it, "not in the pack index: %s:%s" % (p, a)
        assert it[0]["lic"] in OK, "licence of %s is %s" % (a, it[0]["lic"])
        out.append((a, it[0]["author"], it[0]["src"].replace("http://", "https://"), OK[it[0]["lic"]], who))
    return out


HEAD = """# Character credits

Third-party work inside the character files of `game/assets/characters/`. Everything listed here was reworked: re-fitted,
cut, torn, decimated, re-coloured and baked into new textures, so no file ships in its original form.

Faces are invented (MakeHuman sliders). Everything that is not listed (weapons, hats, shields, dynamite, wounds, blood,
dirt, hair locks, fur, props, the creatures, the shapes and moulds of the plastic and fibreglass figures, hand-keyed animation)
was made for this game by the scripts in `tools/blender/characters/`.

## Must be credited in the game

"""


# found in no MakeHuman pack; creatures use nothing else
OTHER = "| Street Rat | Sean Buckley (Poly Haven) | https://polyhaven.com/a/street_rat | CC0 1.0 | rat (trunk and head stretched and re-sculpted; legs, tail, teeth and coat are ours, with its textures under the coat) |\n"


def main():
    R = rows()
    by = [r for r in R if r[3].startswith("CC BY")]
    s = HEAD
    if by:
        s += "| Asset | Author | Source | Licence | Used on |\n|---|---|---|---|---|\n"
        for a, au, src, lic, who in by:
            s += "| %s | %s | %s | [%s](https://creativecommons.org/licenses/by/4.0/), modified | %s |\n" % (a, au, src, lic, ", ".join(sorted(who)))
        s += "\n"
    s += """The bones behind the x-ray shots (`humans/xray_skeleton.glb`) are the anatomical models of BodyParts3D, reduced, joined, fitted to our
bodies, broken and textured by us. The game's credits need this line:

> BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International

| Asset | Author | Source | Licence | Used on |
|---|---|---|---|---|
| BodyParts3D, release 4.0 | The Database Center for Life Science (DBCLS), Japan | https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), modified; licence page https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html as of 2025-02-27 | xray_skeleton |

Motion capture: the walk, run and fight takes listed below come from the CMU Graphics Lab Motion Capture Database, which asks
for this sentence:

> The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

## Free of conditions (CC0), credited anyway

| Asset | Author | Source | Licence | Used on |
|---|---|---|---|---|
| MakeHuman base mesh, targets, rig weights | MakeHuman team | https://github.com/makehumancommunity/mpfb2 | CC0 1.0 (assets) | all people |
"""
    s += OTHER
    for a, au, src, lic, who in R:
        if lic.startswith("CC0"):
            s += "| %s | %s | %s | %s | %s |\n" % (a, au, src, lic, ", ".join(sorted(who)))
    s += (HERE / "data/credits_motion.md").read_text(encoding="utf-8")
    (ROOT / "docs/credits_characters.md").write_text(s, encoding="utf-8", newline="\n")
    print("docs/credits_characters.md:", len(R), "MakeHuman assets,", len(by), "need a credit")


main()
