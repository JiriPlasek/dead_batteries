"""Puts the separate mask of a plant (or of wire mesh) into its picture, which is what the game's material looks for. The
colours run on under the edge, so that no seam of background shows from a distance.
    python -I tools/textures/cutout.py picture.jpg mask.png out.png [how many pixels fatter]"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

src, mask, out = sys.argv[1:4]
fat = int(sys.argv[4]) if len(sys.argv) > 4 else 1
a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
m = np.asarray(Image.open(mask).convert("L").resize((a.shape[1], a.shape[0]), Image.LANCZOS)).astype(np.float32) / 255.0
core = m > 0.85
# Every pixel outside takes the colour of the nearest one that is surely inside.
_, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
rgb = np.where(core[..., None], a, ndimage.gaussian_filter(a[iy, ix], (1.5, 1.5, 0)))
# Needles and wires vanish in the smaller sizes of a picture. A slightly fatter mask keeps them.
if fat:
    m = np.maximum(m, ndimage.grey_dilation(m, size=(fat * 2 + 1, fat * 2 + 1)) * 0.7)
im = np.dstack([rgb, m * 255.0]).clip(0, 255).astype(np.uint8)
Image.fromarray(im, "RGBA").save(out, optimize=True)
print(out, im.shape, "covered %.1f %%" % (m.mean() * 100.0), "colour", [int(c) for c in rgb[core].mean(axis=0)])
