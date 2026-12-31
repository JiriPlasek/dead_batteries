"""contact.py out.jpg "Title" columns picture [picture ...]: joins pictures into a contact sheet with their names."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

out, title, cols, *pics = sys.argv[1:]
cols = int(cols)
pics = [p for p in pics if os.path.exists(p)]
ims = [Image.open(p).convert("RGB") for p in pics]
w, h = max(i.width for i in ims), max(i.height for i in ims)
root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
f = lambda s: ImageFont.truetype(os.path.join(root, "game", "assets", "fonts", "BarlowCondensed-SemiBold.ttf"), s)         # noqa: E731
top = 40 if title else 0
o = Image.new("RGB", (cols * (w + 4) - 4, top + -(-len(ims) // cols) * (h + 4) - 4), (24, 23, 22))
d = ImageDraw.Draw(o)
if title:
    d.text((10, 4), title, (232, 223, 200), font=f(28))
for n, (i, p) in enumerate(zip(ims, pics)):
    x, y = (n % cols) * (w + 4), top + n // cols * (h + 4)
    o.paste(i, (x, y))
    d.text((x + 7, y + 4), os.path.splitext(os.path.basename(p))[0], (232, 223, 200), font=f(17))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
o.save(out, quality=90)
print(out, o.size)
