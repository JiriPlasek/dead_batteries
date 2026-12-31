"""spread.py in.png out.jpg quality [...]: fills what the baker left empty (alpha 0) with the nearest baked texel, so that mipmaps never see a seam."""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

for a, b, q in zip(sys.argv[1::3], sys.argv[2::3], sys.argv[3::3]):
    im = np.asarray(Image.open(a).convert("RGBA"))
    hole = im[..., 3] < 128
    i = nd.distance_transform_edt(hole, return_distances=False, return_indices=True)
    Image.fromarray(im[..., :3][i[0], i[1]]).save(b, quality=int(q), subsampling=0, optimize=True)
