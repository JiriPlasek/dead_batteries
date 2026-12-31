"""spread.py arm.png in.png out.jpg quality [...]: fills what the baker left empty with the nearest baked texel, so that mipmaps never see
a seam. Empty is what has no alpha in a picture, and every texel whose occlusion, roughness and metal are all exactly 0: there a ray
from a light copy found nothing on the detailed model."""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

arm = np.asarray(Image.open(sys.argv[1]).convert("RGBA"))
none = (arm[..., :3].max(2) == 0) | (arm[..., 3] < 128)
for a, b, q in zip(sys.argv[2::3], sys.argv[3::3], sys.argv[4::3]):
    im = np.asarray(Image.open(a).convert("RGBA"))
    hole = (im[..., 3] < 128) | none
    i = nd.distance_transform_edt(hole, return_distances=False, return_indices=True)
    Image.fromarray(im[..., :3][i[0], i[1]]).save(b, quality=int(q), subsampling=0, optimize=True)
