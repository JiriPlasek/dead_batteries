"""Contact sheet of feel.gd pictures.  out.jpg name gun[,gun...] frames x,y,w,h"""
import sys
from PIL import Image, ImageDraw
out, name, guns, frames, box = sys.argv[1:6]
guns = guns.split(","); frames = [int(f) for f in frames.split(",")]
x, y, w, h = [int(v) for v in box.split(",")]
W = 1800 // min(len(frames), 3); H = round(W * h / w)
cols = min(len(frames), 3); rows = -(-len(frames) // cols)
sheet = Image.new("RGB", (W * cols, H * rows * len(guns)))
d = ImageDraw.Draw(sheet)
for i, g in enumerate(guns):
    for k, n in enumerate(frames):
        a = Image.open(f"shots/dev/feel_{name}_{g}_{n}.jpg").crop((x, y, x + w, y + h)).resize((W, H), Image.LANCZOS)
        sheet.paste(a, (W * (k % cols), H * (rows * i + k // cols)))
    d.text((6, H * rows * i + 4), g, fill=(255, 255, 0))
sheet.save(out, quality=88)
