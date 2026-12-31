"""Surfaces that the second map adds to game/maps/env_materials.json. Only adds or changes its own; run it after editing the list.

usage: python -I materials_area.py
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PATH = os.path.join(ROOT, "game", "maps", "env_materials.json")

MATS = {
    # the visitors
    "hull_alien": {"set": "alien_hull", "tile": 8.0, "dust": 0.3},
    "hull_inner": {"flat": "1b2422", "metal": 0.7, "rough": 0.42, "dust": 0.3},
    "alien_glow": {"flat": "9dff2e", "glow": 6.0},
    "alien_dim": {"flat": "4c9a1a", "glow": 1.0},
    "alien_core": {"flat": "d9ff96", "glow": 10.0},
    # the hosts
    "hazard": {"set": "hazard", "tile": 1.6, "dust": 0.3},
    "hazard_big": {"set": "hazard", "tile": 3.2, "dust": 0.3},
    "mil_green": {"set": "green_metal_rust", "tile": 2.0, "tint": "a7a982", "desaturate": 0.5, "dust": 0.5},
    "mil_sheet": {"set": "worn_corrugated_iron", "tile": 2.0, "tint": "aab39c", "desaturate": 0.75, "dust": 0.4},
    "mil_sheet_dark": {"set": "worn_corrugated_iron", "tile": 2.0, "tint": "6d7566", "desaturate": 0.75, "dust": 0.4},
    "paint_white": {"flat": "cdc9bb", "rough": 0.6, "dust": 0.35},
    "paint_yellow": {"flat": "c8930f", "rough": 0.55, "dust": 0.35},
    "paint_red": {"flat": "9a1d10", "rough": 0.5, "dust": 0.35},
    "paint_black": {"flat": "161513", "rough": 0.6, "dust": 0.4},
    "edge_white": {"flat": "f1ead6", "glow": 0.32},
    "edge_yellow": {"flat": "ffc01c", "glow": 0.32},
    "canvas_green": {"set": "hessian_230", "tile": 0.7, "tint": "8b9268", "desaturate": 0.8, "dust": 0.5},
    "canvas_tan": {"set": "hessian_230", "tile": 0.55, "tint": "d8ccb0", "desaturate": 0.3, "dust": 0.5},
    "foil_gold": {"set": "foil", "tile": 0.9, "tint": "eaa52a", "dust": 0.1},
    "foil_silver": {"set": "foil", "tile": 0.9, "tint": "c6cbcf", "dust": 0.1},
    "cardboard": {"set": "cardboard", "tile": 1.2, "dust": 0.3},
    "moon_dust": {"set": "gravelly_sand", "tile": 4.0, "desaturate": 1.0, "tint": "c9c9cd", "dust": 0.0},
    "burnt_earth": {"set": "burned_ground_01", "tile": 5.0, "dust": 0.3},
    "plastic_clear": {"flat": "dfeee6", "rough": 0.12, "glass": True},
    "plastic_blue": {"flat": "1d3f63", "rough": 0.42},
    "car_black": {"flat": "07080a", "rough": 0.10, "dust": 0.1},
    "tent_lit": {"flat": "dce9ee", "rough": 0.35, "glow": 0.3},
    "liquid_green": {"flat": "2f6e14", "glow": 0.35},
    # edges of panes and shards: catches a little light even at night
    "glass_edge": {"flat": "9fdcc0", "glow": 0.25},
    # what the painter of the sky left lying about
    "glow_paint": {"flat": "96f680", "glow": 1.5},
    "paint_sky": {"flat": "2f68a6", "rough": 0.45, "dust": 0.3},
    # light
    "lamp_cool": {"flat": "d6efff", "glow": 5.0},
    "lamp_flood": {"flat": "f4f8ff", "glow": 9.0},
    "lamp_sodium": {"flat": "ffb04a", "glow": 5.0},
    "beacon_red": {"flat": "ff1d0c", "glow": 7.0},
    "screen_green": {"flat": "4dff7a", "glow": 1.4},
    # sheets of stencils, boards and screens: paint that throws a little light back, screens that have their own
    "sign_area_stencil": {"lit": 0.10},
    "sign_area_marks": {"lit": 0.10},
    "sign_area_board": {"lit": 0.16},
    "sign_area_yard": {"lit": 0.10},
    "sign_area_odd": {"lit": 0.10},
    "sign_paint": {"lit": 0.12},
    "sign_area_lit": {"lit": 1.3},
    "sign_moon_sky": {"lit": 0.22},
}
for j in ("gap", "roof", "call", "waiting", "dealer", "smoking", "countdown", "step", "leap", "landing", "landing_site", "washboard"):
    MATS["sign_jump_" + j] = {"lit": 0.22}

if __name__ == "__main__":
    with open(PATH, encoding="utf-8") as f:
        d = json.load(f)
    n = [k for k in MATS if d.get(k) != MATS[k]]
    d.update(MATS)
    with open(PATH + ".new", "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(" %s: %s" % (json.dumps(k), json.dumps(v)) for k, v in d.items()) + "\n}\n")
    os.replace(PATH + ".new", PATH)
    print("changed", len(n), n)
