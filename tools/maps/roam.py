"""Where something as wide as Dustin can go.   python roam.py [folder of a map]   (reads its layout.json and height.f32)

Writes roam.png, one point a metre:
  red    how far it is to the next thing he cannot drive over, in quarter metres
  green  how far it is to the next edge he would fall over, in quarter metres
  blue   what the thing next to it is: 0 furniture, 1 the car battery, 2 sand, 3 the wall
floor.py calls this at its end."""
import json
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

from terrainkit import *

LOW, HIGH = 0.75, 10.9                            # between his brushes and the top of his loudspeaker
STEP_DOWN = 0.55
KINDS = {"furniture": 0, "battery": 1, "sand": 2, "wall": 3}


def roam(folder):
    with open(os.path.join(folder, "layout.json"), encoding="utf-8") as f:
        lay = json.load(f)
    h = np.fromfile(os.path.join(folder, "height.f32"), "<f4").reshape(N, N)
    models = Plan.MODELS
    kind = np.full((N, N), -1, int)
    kind[table_inset() < 0.0] = KINDS["wall"]
    raised = h > LOW
    kind[raised & (kind < 0)] = KINDS["sand"]
    known = {}
    for s in lay["structures"]:
        path = os.path.join(models, s["id"] + ".glb")
        if not os.path.exists(path):
            continue
        y = s["y"] if s.get("y") is not None else float(h[int(round(s["z"] + HALF)), int(round(s["x"] + HALF))])
        key = (s["id"], round(y, 1))
        if key not in known:
            known[key] = Foot(path, low=LOW - min(y, LOW - 0.1), high=max(HIGH - y, 0.0), steepest=0.0)
        there = known[key].at(*own_space(s["x"], s["z"], s["yaw"]))
        kind[there] = KINDS["battery"] if "car_battery" in s["id"] else KINDS["furniture"]
    solid = kind >= 0
    far, (jz, jx) = ndimage.distance_transform_edt(~solid, return_indices=True)
    near = kind[jz, jx]
    deep = h < -STEP_DOWN
    edge = ndimage.distance_transform_edt(~deep) if deep.any() else np.full((N, N), 99.0)
    out = np.stack([np.clip(far * 4.0, 0, 255), np.clip(edge * 4.0, 0, 255), near.astype(float)], axis=-1)
    Image.fromarray(np.round(out).astype(np.uint8), "RGB").save(os.path.join(folder, "roam.png"))
    keep = os.path.join(folder, "roam.png.import")
    if not os.path.exists(keep):
        with open(keep, "w", newline="\n") as f:
            f.write('[remap]\n\nimporter="keep"\n')
    return far, edge, near


if __name__ == "__main__":
    folder = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else out_dir("floor")
    far, edge, near = roam(folder)
    fits = (far > 12.0) & (edge > 12.0)
    lab, n = ndimage.label(fits)
    sizes = ndimage.sum(fits, lab, range(1, n + 1))
    print("fits on %d m2 in %d pieces: %s" % (fits.sum(), n, sorted((int(s) for s in sizes), reverse=True)[:8]))
    img = np.zeros((N, N, 3), np.uint8)
    img[...] = np.array([[60, 60, 60], [90, 40, 120], [110, 90, 40], [40, 40, 40]], np.uint8)[near]
    img[far > 0] = 20
    img[fits] = (40, 110, 60)
    big = 1 + int(np.argmax(sizes))
    img[fits & (lab != big)] = (120, 110, 30)
    img[edge == 0] = (20, 40, 120)
    s = 3
    pic = Image.fromarray(img).resize((N * s, N * s), Image.NEAREST)
    shots = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "shots", "maps"))
    os.makedirs(shots, exist_ok=True)
    pic.save(shots + "/roam.png")
