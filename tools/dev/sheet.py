"""Puts several screenshots on one page.  python sheet.py out.jpg cols width img1 img2 ..."""
import sys
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = []
for p in sys.argv[4:]:
    im = Image.open(p).convert("RGB")
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    ImageDraw.Draw(im).text((8, 6), p.replace("\\", "/").split("/")[-1], fill=(255, 255, 0))
    ims.append(im)
rows = (len(ims) + cols - 1) // cols
h = max(i.height for i in ims)
sheet = Image.new("RGB", (cols * w, rows * h))
for k, im in enumerate(ims):
    sheet.paste(im, ((k % cols) * w, (k // cols) * h))
sheet.save(out, quality=88)
