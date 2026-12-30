"""Join renders into one picture (needs pillow).

python sheet.py out.png title columns cell_width a.png b.png ... [--far x.png]
--far pastes a picture at its true small size in the corner, to judge the silhouette from a distance.
"""
import os
import sys

from PIL import Image, ImageDraw

a = sys.argv[1:]
far = None
if "--far" in a:
    i = a.index("--far")
    far = a[i + 1]
    a = a[:i] + a[i + 2:]
out, title, cols, w, files = a[0], a[1], int(a[2]), int(a[3]), a[4:]
cells = []
for f in files:
    im = Image.open(f).convert("RGB")
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    if len(files) > 4:
        ImageDraw.Draw(im).text((10, 8), os.path.basename(f)[:-4], fill=(230, 220, 190))
    cells.append(im)
rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
gap = 4
sheet = Image.new("RGB", (w * cols + gap * (cols - 1), sum(max(c.height for c in r) + gap for r in rows) - gap), (18, 18, 18))
y = 0
for r in rows:
    x = 0
    for c in r:
        sheet.paste(c, (x, y))
        x += w + gap
    y += max(c.height for c in r) + gap
if far:
    im = Image.open(far).convert("RGB")
    c = im.crop((im.width // 2 - 110, im.height // 2 - 80, im.width // 2 + 110, im.height // 2 + 80))
    sheet.paste(c, (sheet.width - 224, sheet.height - 164))
ImageDraw.Draw(sheet).text((12, 10), title, fill=(230, 220, 190))
sheet.save(out)
print(out, sheet.size)
