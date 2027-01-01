"""fx.json: grid, frame count, length in seconds and a short note for every effect file that exists. Checks sizes and empty margins on the way.

    python manifest.py"""
import json
import os

import numpy as np
from PIL import Image

from fxlib import OUT, check_margins, unpack

GAS = "R lit from above, G heat, B lit from the right, A opacity (straight alpha, colour is bled outward). "
RAMP = "blackbody(G), linear radiance = (9 G^3, 6 G^4.5, 2.5 G^7) * exposure"

FILES = {
    "explosion_a.png": dict(grid=[8, 8], seconds=1.2, note=GAS + "One big fuel burst that rolls over into a dark cloud. Heat gone by about frame 30, wisps from about frame 46, empty at the end."),
    "explosion_b.png": dict(grid=[8, 8], seconds=1.2, note=GAS + "A tank going up in three blows, low, right, up: taller and uneven, burning lumps drag smoke behind them. Heat gone by about frame 30."),
    "smoke_a.png": dict(grid=[8, 8], seconds=3.0, note=GAS + "No heat. One rolling billow that grows, swirls and dissolves by itself. Any smoke colour."),
    "dust_a.png": dict(grid=[8, 8], seconds=1.5, ground=0.17, note=GAS + "No heat. Dust kicked up from flat ground; ground line at 17 % of the cell height from the bottom. Fades out by itself in even steps from about frame 23: a second long fade in the shader makes it vanish too early."),
    "fire_loop.png": dict(grid=[8, 8], seconds=1.6, loop=True, note=GAS + "Loops without a seam, real speed 40 frames per second. Nearly all in G, thin alpha: add the heat instead of blending it, with plain alpha blending that is ALBEDO = smoke + heat_ramp(G) / max(ALPHA, 0.03)."),
    "muzzle.png": dict(grid=[4, 4], seconds=0.045, single=True, note="16 single pictures. 0-7 from the side: barrel end at x = 8.5 % of the cell, middle height, flash points to +X. 8-15 from the front: centred, any rotation. Best with the heat added (premultiplied blend)."),
    "blood_splash.png": dict(grid=[8, 4], seconds=0.55, rows=["full burst", "burst thrown to the upper right", "torn sheet with holes", "fine drops"],
                             note="Four animations of 8 frames, one per row. R thickness, G 0, B surface height (take the normal from it), A crisp opacity. Ends in single drops: let gravity pull the sprite, scale it out over the last 2 frames."),
    "blood_decals.png": dict(grid=[4, 2], seconds=0, single=True, cells=["round splat", "streak spray to +X", "drips", "smear to +X", "pool", "splat with satellites", "splat with satellites", "fine speckle"],
                             note="Ground stains from above. R thickness, G 0, B surface height (normal), A crisp opacity."),
    "scorch.png": dict(grid=[2, 2], seconds=0, single=True, cells=["round blast", "blast to one side (+X)", "burnt fuel patch", "small sharp star"], note="Burnt ground from above. R darkness (0 grey ash, 1 black soot), G and B equal R, A opacity."),
    "spark.png": dict(grid=[1, 1], seconds=0, single=True, note="Streak flying to +X, bright head near the right end. A and G hold the shape, R = B = 0."),
    "glow.png": dict(grid=[1, 1], seconds=0, single=True, note="Radial falloff, exactly 0 at the border. All channels equal."),
    "silk.png": dict(grid=[1, 1], seconds=0, single=True, note="A spider's web, tileable both ways. R threads, G how much of the web has to be left for a thread to hold, B the thin stuff between them."),
    "ring.png": dict(grid=[1, 1], seconds=0, single=True, note="Shock ring. RGB white, shape in A; scale it up while fading."),
    "debris.glb": dict(note="rock_1..3, splinter_1..2, scrap_1..3, meat_1..3, bone_1..2, glass_1, bolt_1, tyre_chunk_1. About 0.25 m, origin in the centre, one material each (rock, wood, metal, meat, bone, glass, rubber)."),
}


def main():
    out = {"about": "Effect textures of Dead Batteries, all made by the scripts in tools/fx. Linear data, not colour: import without sRGB. "
                    "Frames run left to right, then top to bottom. Channels are not related to each other, so use BPTC / BC7 (import setting compress/high_quality = true, same memory) rather than DXT5, which leaves square blocks in the explosions.",
           "heat_ramp": RAMP, "files": {}}
    for name, d in FILES.items():
        path = os.path.join(OUT, name)
        if not os.path.exists(path):
            print(f"{name:18s} not there yet")
            continue
        e = dict(d)
        if name.endswith(".png"):
            im = Image.open(path)
            c, r = d["grid"]
            e["frames"] = c * r
            e["size"] = list(im.size)
            e["cell"] = [im.width // c, im.height // r]
            x = np.asarray(im.convert("RGBA"), np.float32) / 255
            fr = unpack(x, c, r)
            if d.get("loop"):
                e["fps"] = round(c * r / d["seconds"], 1)
            elif d["seconds"] and not d.get("single"):
                e["fps"] = round((c if "rows" in d else c * r) / d["seconds"], 1)
            print(f"{name:18s} {im.size[0]}x{im.size[1]} {im.mode:4s} grid {c}x{r}  alpha within 3 % of the cell border: {check_margins(fr):.3f}  "
                  f"max R G B A: {' '.join(f'{x[..., k].max():.2f}' for k in range(4))}")
        else:
            print(f"{name:18s} {os.path.getsize(path) // 1024} kB")
        keys = ["grid", "frames", "seconds", "fps", "loop", "size", "cell", "ground", "rows", "cells", "note"]
        out["files"][name] = {k: e[k] for k in keys if k in e}
    tmp = os.path.join(OUT, "..", "..", "..", ".cache", "fx", "fx.json")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, os.path.join(OUT, "fx.json"))


if __name__ == "__main__":
    main()
