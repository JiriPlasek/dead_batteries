"""The room's own surfaces. Adds them to game/maps/env_materials.json and leaves everything else in there alone.
usage: python tools/blender/room/mats.py [--new] [--to file]     --new: only what is not in there yet; --to: another copy of the file"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PATH = sys.argv[sys.argv.index("--to") + 1] if "--to" in sys.argv else os.path.join(ROOT, "game", "maps", "env_materials.json")
ROOM = {
    # scanned
    "room_floor": {"set": "worn_concrete_floor", "tile": 2.6, "tint": "c4beb0", "desaturate": 0.12, "dust": 0.5},
    "room_dado": {"set": "painted_brick", "tile": 1.8, "tint": "5f7058", "desaturate": 1.0, "dust": 0.8},
    "room_brick": {"set": "painted_brick", "tile": 1.8, "tint": "cdb286", "desaturate": 0.9, "dust": 0.8},
    "room_plaster": {"set": "white_plaster_02", "tile": 2.3, "tint": "ecd3a0", "desaturate": 0.3, "dust": 0.8},
    "room_plaster_clean": {"set": "white_plaster_02", "tile": 2.3, "tint": "f7e0b2", "desaturate": 0.26, "dust": 0.8},
    "room_boards": {"set": "wood_cabinet_worn_long", "tile": 1.0, "tint": "c8b9a2", "desaturate": 0.18, "dust": 0.6},
    "room_mahogany": {"set": "wood_table_001", "tile": 1.4, "tint": "e0d2b8", "desaturate": 0.24, "dust": 0.5},
    "room_corrugated": {"set": "worn_corrugated_iron", "tile": 2.0, "tint": "c2beb0", "desaturate": 0.45, "dust": 0.6},
    "room_corrugated_rust": {"set": "rusty_corrugated_iron", "tile": 2.0, "tint": "b4a490", "desaturate": 0.42, "dust": 0.5},
    "room_wood": {"set": "wood_table_worn", "tile": 1.0, "dust": 0.6},
    "room_pine": {"set": "coated_pine", "tile": 0.9, "tint": "d8c8b0", "dust": 0.6},
    "room_osb": {"set": "oriented_strand_board", "tile": 2.5, "tint": "93816a", "dust": 0.7},
    "room_leather": {"set": "fabric_leather_02", "tile": 0.7, "tint": "a87c5e", "dust": 0.4},
    "room_leather_red": {"set": "fabric_leather_02", "tile": 0.7, "tint": "c03a2a", "desaturate": 0.8, "dust": 0.4},
    "room_metal": {"set": "rusty_metal_sheet", "tile": 2.0, "tint": "c8c8c0", "desaturate": 0.35, "dust": 0.6},
    "room_metal_green": {"set": "rusty_metal_sheet", "tile": 2.0, "tint": "8fae94", "desaturate": 0.45, "dust": 0.6},
    "room_metal_dark": {"set": "rusty_metal_sheet", "tile": 2.0, "tint": "6e6c68", "desaturate": 0.45, "dust": 0.6},
    "room_lino": {"set": "old_linoleum_flooring_01", "tile": 2.0, "tint": "a08c70", "dust": 0.4},
    "room_carpet": {"set": "dirty_carpet", "tile": 0.6, "dust": 0.4},
    # drawn
    "room_kits": {"set": "room_kits", "tile": 1.0, "dust": 0.9},
    "room_rug": {"set": "room_rug", "tile": 1.0, "dust": 0.3},
    "room_throw": {"set": "room_throw", "tile": 0.5, "dust": 0.4},
    "room_card": {"set": "room_card", "tile": 1.0, "dust": 0.9},
    "room_peg": {"set": "room_peg", "tile": 0.2, "dust": 0.3},
    # plain
    "room_black": {"flat": "0c0b0a", "rough": 0.9, "dust": 0.0},
    "room_brass": {"flat": "a8833f", "metal": 1.0, "rough": 0.34, "dust": 0.4},
    "room_brass_old": {"flat": "5e431c", "metal": 1.0, "rough": 0.38, "dust": 0.0},
    "room_copper": {"flat": "7e4e33", "metal": 1.0, "rough": 0.46, "dust": 0.5},
    "room_cream": {"flat": "94815a", "rough": 0.42},
    "room_ivory": {"flat": "b7a67f", "rough": 0.5},
    "room_red": {"flat": "7e140d", "rough": 0.34},
    "room_green": {"flat": "24392c", "rough": 0.36},
    "room_blue": {"flat": "203448", "rough": 0.4},
    "room_yellow": {"flat": "b08416", "rough": 0.5},
    "room_tape": {"flat": "a8986e", "rough": 0.85, "dust": 0.3},
    "room_paper": {"flat": "b8a985", "rough": 0.92},
    "room_cloth": {"flat": "2c2b2a", "rough": 0.97},
    "room_cloth2": {"flat": "4b3a26", "rough": 0.97},
    "room_cloth3": {"flat": "1d2b22", "rough": 0.97},
    "room_enamel": {"flat": "cdbb8e", "rough": 0.3, "dust": 0.2},
    "room_puddle": {"flat": "14110d", "rough": 0.04, "dust": 0.0},
    "room_damp": {"set": "worn_concrete_floor", "tile": 2.6, "tint": "8f8a7e", "desaturate": 0.12, "dust": 0.0},
    "room_wet": {"set": "worn_concrete_floor", "tile": 2.6, "tint": "5e5a52", "desaturate": 0.12, "dust": 0.0},
    "room_skylight": {"set": "worn_corrugated_iron", "tile": 2.0, "tint": "a8904c", "desaturate": 0.8, "dust": 0.6},
    "room_chrome": {"flat": "9a968c", "metal": 1.0, "rough": 0.36, "dust": 0.8},
    "room_crust": {"flat": "8fa07c", "rough": 0.95, "dust": 0.0},
    "room_bottle": {"flat": "2a1a0a", "rough": 0.1, "dust": 0.2},
    "room_pane": {"flat": "4b5452", "rough": 0.34, "specular": 0.5, "glass": True},
    "room_edge": {"flat": "5c7468", "rough": 0.2, "dust": 0.0},
    "room_mirror": {"flat": "35322a", "metal": 0.5, "rough": 0.42, "dust": 0.3},
    "room_cork": {"flat": "5e4830", "rough": 0.95},
    # the small things, made by somebody else, each set with its own pictures
    "room_smoke": {"set": "smoke", "tile": 1.0, "dust": 0.2},
    "room_drink": {"set": "drink", "tile": 1.0, "dust": 0.2},
    "room_food": {"set": "food", "tile": 1.0, "dust": 0.2},
    "room_hobby": {"set": "hobby", "tile": 1.0, "dust": 0.2},
    "room_models": {"set": "models", "tile": 1.0, "dust": 0.2},
    "room_desk": {"set": "desk", "tile": 1.0, "dust": 0.2},
    "room_kit_a": {"set": "kit_a", "tile": 1.0, "dust": 0.2},
    "room_kit_b": {"set": "kit_b", "tile": 1.0, "dust": 0.2},
    "room_glass_clear": {"flat": "cfd6ce", "rough": 0.2, "specular": 0.5, "glass": True},
    "room_glass_cup": {"flat": "d6d6ce", "rough": 0.22, "glass": True},
    "room_glass_case": {"flat": "cdd6d0", "rough": 0.26, "specular": 0.5, "glass": True},
    "room_glass_edge": {"flat": "c4cec8", "rough": 0.08, "glass": True},
    "room_glass_lens": {"flat": "dce8e6", "rough": 0.02, "glass": True},
    "room_frost": {"flat": "8c8260", "glow": 0.35},
    # light
    "room_glow_green": {"flat": "8ef03a", "glow": 1.0},
    "room_glow_amber": {"flat": "ffab3d", "glow": 3.0},
    "room_glow_red": {"flat": "ff2a18", "glow": 4.0},
    "room_glow_uv": {"flat": "7f78ff", "glow": 4.5},
    "room_glow_fridge": {"flat": "cfe4ff", "glow": 3.0},
    "room_neon_amber": {"flat": "ff8a1e", "glow": 6.0},
    "room_shade": {"flat": "a07424", "glow": 0.55},
    "room_shade_green": {"flat": "1f6236", "rough": 0.12, "glow": 1.1},
    "room_tube_dying": {"flat": "cfe6ff", "glow": 5.0},         # like lamp_cold; the game turns it down when strip_3 flickers
    "sign_room_lit": {"lit": 1.6},
}


def register():
    old = open(PATH, encoding="utf-8").read()
    d = json.loads(old)
    new = {k: v for k, v in ROOM.items() if d.get(k) != v and not (k in d and "--new" in sys.argv)}
    if not new and "\t" not in old:
        return d
    d.update(new)
    lines = [" %s: %s" % (json.dumps(k), json.dumps(v)) for k, v in d.items()]
    if open(PATH, encoding="utf-8").read() != old:
        raise SystemExit("env_materials.json changed under my hands, run again")
    with open(PATH + ".part", "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(lines) + "\n}\n")
    os.replace(PATH + ".part", PATH)
    print("materials:", len(new), "new or changed")
    return d


if __name__ == "__main__":
    register()
