"""Join the renders of one model into shots/vehicles/<id>.png (needs pillow).

python sheet.py out.png title a.png b.png ...
"""
import sys

from PIL import Image, ImageDraw

out, title, files = sys.argv[1], sys.argv[2], sys.argv[3:]
ims = [Image.open(f).convert("RGB") for f in files]
cols = 2
w = 1000
cells = [im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) for im in ims]
rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
H = sum(max(c.height for c in r) + 6 for r in rows)
sheet = Image.new("RGB", (w * cols + 6, H), (18, 18, 18))
y = 0
for r in rows:
    x = 0 if len(r) == cols else (sheet.width - r[0].width) // 2
    for c in r:
        sheet.paste(c, (x, y))
        x += w + 6
    y += max(c.height for c in r) + 6
ImageDraw.Draw(sheet).text((14, 12), title, fill=(230, 220, 190))
sheet.save(out)
print(out, sheet.size)
