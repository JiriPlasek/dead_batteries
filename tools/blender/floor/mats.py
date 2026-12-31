"""The surfaces of Act 3. Adds them to game/maps/env_materials.json and leaves everything else in there alone.
usage: python tools/blender/floor/mats.py [--check]        --check only says what would change

set = <set>_diff/_nor/_arm.jpg in game/assets/structures/floor; tile = metres of the game covered by one repeat (1 for sheets with
drawings, whose coordinates run from 0 to 1). dust: house dust, much less than the desert."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atlas          # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PATH = os.path.join(ROOT, "game", "maps", "env_materials.json")

# plain stand-ins for the grey models, by kind of stuff
GREY = {"card": "floor_grey_warm", "board": "floor_grey_warm", "paper": "floor_grey_light", "page": "floor_grey_light", "wood": "floor_grey_warm", "ply": "floor_grey_warm",
        "track": "floor_grey_red", "clip": "floor_grey", "steel": "floor_grey_dark", "rubber": "floor_grey_dark", "black": "floor_grey_dark", "mat": "floor_grey_green",
        "cover": "floor_grey_red", "vinyl": "floor_grey_dark"}

# only for GREY=1 and for what has no surface yet; the game does not get these
STANDIN = {
    "floor_grey": {"flat": "8c8a84", "rough": 0.8, "dust": 0.3},
    "floor_grey_warm": {"flat": "9a8468", "rough": 0.85, "dust": 0.3},
    "floor_grey_light": {"flat": "b9b4a6", "rough": 0.85, "dust": 0.3},
    "floor_grey_dark": {"flat": "34343a", "rough": 0.6, "dust": 0.3},
    "floor_grey_red": {"flat": "8e3a30", "rough": 0.6, "dust": 0.3},
    "floor_grey_green": {"flat": "39584a", "rough": 0.7, "dust": 0.3},
}

FLOOR = {
    "floor_wood": {"set": "floor_wood", "tile": 1.0, "dust": 0.5},
    "floor_steel": {"set": "floor_steel", "tile": 12.8, "dust": 0.4},
    "floor_black": {"set": "floor_plastic", "tile": 12.8, "tint": "2a2827", "dust": 0.6},
    "floor_card": {"set": "floor_card", "tile": 12.8, "dust": 0.5},
    "floor_bits": {"set": "floor_bits", "tile": 1.0, "dust": 0.4},
    "floor_fan": {"set": "floor_fan", "tile": 1.0, "dust": 0.5},
    "floor_mint": {"set": "floor_plastic", "tile": 12.8, "tint": "8fa38a", "dust": 0.8},
    "floor_track": {"set": "floor_track", "tile": 1.0, "dust": 0.4},
    "floor_clip": {"set": "floor_plastic", "tile": 12.8, "tint": "a3a19a", "dust": 0.6},
    "floor_player": {"set": "floor_player", "tile": 1.0, "dust": 0.4},
    "floor_sleeve": {"set": "floor_sleeve", "tile": 1.0, "dust": 0.4},
    "floor_books1": {"set": "floor_books1", "tile": 1.0, "dust": 0.4},
    "floor_books2": {"set": "floor_books2", "tile": 1.0, "dust": 0.4},
    "floor_books3": {"set": "floor_books3", "tile": 1.0, "dust": 0.4},
    "floor_books4": {"set": "floor_books4", "tile": 1.0, "dust": 0.4},
    "floor_page": {"set": "floor_page", "tile": 1.0, "dust": 0.3},
    "floor_mat": {"set": "floor_mat", "tile": 1.0, "dust": 0.4},
    "floor_cloth_green": {"set": "floor_cloth", "tile": 12.8, "tint": atlas.CLOTH["green"], "dust": 0.4},
    "floor_cloth_red": {"set": "floor_cloth", "tile": 12.8, "tint": atlas.CLOTH["red"], "dust": 0.4},
    "floor_cloth_blue": {"set": "floor_cloth", "tile": 12.8, "tint": atlas.CLOTH["blue"], "dust": 0.4},
    "floor_cloth_black": {"set": "floor_cloth", "tile": 12.8, "tint": atlas.CLOTH["black"], "dust": 0.4},
    "floor_tube": {"set": "floor_tube", "tile": 1.0, "dust": 0.4},
    "floor_poster": {"set": "floor_poster", "tile": 1.0, "dust": 0.3},
    "floor_pizza1": {"set": "floor_pizza1", "tile": 1.0, "dust": 0.3},
    "floor_pizza2": {"set": "floor_pizza2", "tile": 1.0, "dust": 0.3},
    "floor_food": {"set": "floor_food", "tile": 1.0, "dust": 0.3},
    "floor_grip": {"set": "floor_grip", "tile": 12.8, "dust": 0.4},
    "floor_pan": {"set": "floor_plastic", "tile": 12.8, "tint": "557f9b", "dust": 0.7},
    "floor_deck": {"set": "floor_deck", "tile": 1.0, "dust": 0.4},
    "floor_lamp": {"flat": "ff4a22", "glow": 2.2},
    # what fell off the table and off the shelves
    "floor_goods1": {"set": "floor_goods1", "tile": 1.0, "dust": 0.4},
    "floor_goods2": {"set": "floor_goods2", "tile": 1.0, "dust": 0.4},
    "floor_litter": {"set": "floor_litter", "tile": 1.0, "dust": 0.4},
    "floor_shoe": {"set": "floor_leather", "tile": 12.8, "tint": "a16a48", "dust": 0.5},
    "floor_lining": {"set": "floor_leather", "tile": 12.8, "tint": "f3c58f", "dust": 0.4},
    "floor_canvas": {"set": "floor_cloth", "tile": 12.8, "tint": "a5906c", "dust": 0.4},
    "floor_knit": {"set": "floor_knit", "tile": 12.8, "dust": 0.3},
    "floor_knit_red": {"set": "floor_knit", "tile": 12.8, "tint": "cf5a55", "dust": 0.3},
    "floor_tape": {"set": "floor_cloth", "tile": 12.8, "tint": "8d8e92", "dust": 0.4},
    "floor_red": {"set": "floor_plastic", "tile": 12.8, "tint": "d8362b", "dust": 0.6},
    "floor_yellow": {"set": "floor_plastic", "tile": 12.8, "tint": "f0a82a", "dust": 0.6},
    "floor_finds": {"set": "floor_finds", "tile": 1.0, "dust": 0.4},
    "floor_mags": {"set": "floor_mags", "tile": 1.0, "dust": 0.4},
    "floor_poster2": {"set": "floor_poster2", "tile": 1.0, "dust": 0.3},
    "floor_bulb": {"flat": "ffd68c", "glow": 3.0},
    "floor_halo": {"flat": "d99a48", "glow": 1.2},
    "floor_earth": {"flat": "a5926f", "rough": 0.95, "dust": 0.4},
    "floor_magnolia": {"flat": "c0b18a", "rough": 0.36, "dust": 0.5},
    "floor_glass_amber": {"flat": "5a2a08", "rough": 0.05, "specular": 0.8, "glass": True, "alpha": 0.55},
    "floor_glass": {"flat": "b4c0b6", "rough": 0.07, "specular": 0.7, "glass": True},
}


def main():
    raw = open(PATH, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    d = json.loads(raw)
    new = {k: v for k, v in FLOOR.items() if d.get(k) != v}
    old = [k for k in d if k.startswith("floor_") and k not in FLOOR]
    if "--check" in sys.argv:
        print("would add or change", list(new), "and drop", old)
        return
    if not new and not old:
        print("nothing to do")
        return
    # line by line, so that everybody else's lines stay as they are
    head = [q.rstrip("\r") for q in raw.split("\n")]
    end = max(i for i, q in enumerate(head) if q.strip() == "}")
    keep = [q for q in head[1:end] if q.strip() and not q.lstrip().startswith('"floor_')]
    keep[-1] = keep[-1].rstrip().rstrip(",")
    mine = [" " + json.dumps(k) + ": " + json.dumps(v, ensure_ascii=False) for k, v in FLOOR.items()]
    out = nl.join([head[0]] + [q if q.rstrip().endswith(",") else q + "," for q in keep] + [q + "," for q in mine[:-1]] + [mine[-1], "}"] + ([""] if raw.endswith("\n") else []))
    want = {k: v for k, v in d.items() if not k.startswith("floor_")}
    want.update(FLOOR)
    if json.loads(out) != want:
        raise SystemExit("would not read back the same")
    if open(PATH, encoding="utf-8", newline="").read() != raw:
        raise SystemExit("changed under my hands, run again")
    with open(PATH + ".floor", "w", encoding="utf-8", newline="") as f:
        f.write(out)
    os.replace(PATH + ".floor", PATH)
    print("added or changed", list(new), "dropped", old)


if __name__ == "__main__":
    main()
