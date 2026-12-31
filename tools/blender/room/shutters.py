"""What is painted on the roller shutters that close over the table between two acts.
Red: old white paint, green: hazard yellow, blue: grime and scratches. The picture covers the whole hole, 7 by 7 metres;
its middle column is where the two halves meet. Up in the picture is the back of the room.
Run with the venv's python: shutters.py   (writes game/assets/room/shutters/paint.png)"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "room", "shutters", "paint.png")
FONTS = os.path.join(ROOT, "game", "assets", "fonts")
SIZE = 2048
SS = 2
M = SIZE * SS / 7.02                                 # pixels per metre
rng = np.random.default_rng(51)

white = Image.new("L", (SIZE * SS, SIZE * SS), 0)
yellow = Image.new("L", (SIZE * SS, SIZE * SS), 0)


def px(x, z):
    return (x + 3.51) * M, (z + 3.51) * M


def text(words, x, z, tall, font="Anton-Regular.ttf", turn=0.0, img=None, stencil=True, wide=1.0):
    img = img or white
    f = ImageFont.truetype(os.path.join(FONTS, font), int(tall * M * 1.16))
    b = f.getbbox(words)
    t = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8), 0)
    d = ImageDraw.Draw(t)
    d.text((4 - b[0], 4 - b[1]), words, font=f, fill=255)
    if stencil:
        x0 = 4 - b[0]
        for ch in words:
            w = f.getlength(ch)
            if ch in "0ABDGOPQRS5689&":
                gap = max(3, int(tall * M * 0.055))
                d.rectangle((x0 + w * 0.5 - gap / 2, 0, x0 + w * 0.5 + gap / 2, t.size[1]), fill=0)
            x0 += w
    t = t.resize((max(1, int(t.size[0] * wide)), t.size[1]), Image.LANCZOS).rotate(turn, expand=True, resample=Image.BICUBIC)
    cx, cz = px(x, z)
    img.paste(255, (int(cx - t.size[0] / 2), int(cz - t.size[1] / 2)), t)


# Hazard stripes along both edges that meet in the middle.
d = ImageDraw.Draw(yellow)
for sgn in (-1, 1):
    z = -3.7
    while z < 3.7:
        a = [(0.0, z), (sgn * 0.13, z + 0.13), (sgn * 0.13, z + 0.26), (0.0, z + 0.13)]
        d.polygon([px(*q) for q in a], fill=255)
        z += 0.26
dw = ImageDraw.Draw(white)

# The gap is where the two halves meet.
text("MIND", -1.62, -0.72, 0.92, wide=1.12)
text("THE GAP", 1.72, -0.72, 0.92, wide=0.92)
text("KEEP YOUR HANDS", -1.62, 0.34, 0.29, wide=1.05)
text("OUT OF THE WORLD", 1.70, 0.34, 0.29, wide=1.05)
text("THAT MEANS YOU, RON.", 1.95, 0.83, 0.20, "PermanentMarker-Regular.ttf", 3.0, stencil=False)
text("THIS WAY UP", -2.55, 2.55, 0.16, turn=0.0)
for k in (-1, 1):                                    # two arrows under it
    x = -2.55 + k * 0.32
    dw.polygon([px(x, 2.72), px(x - 0.09, 2.86), px(x - 0.035, 2.86), px(x - 0.035, 3.02), px(x + 0.035, 3.02), px(x + 0.035, 2.86), px(x + 0.09, 2.86)], fill=255)
text("MAX. LOAD: 1 WORLD", 2.35, 2.92, 0.13)
text("DALE'S HOBBY HOLE", 2.35, -3.02, 0.13)
text("LEFT", -3.02, -2.98, 0.13)

w = np.asarray(white.resize((SIZE, SIZE), Image.LANCZOS), dtype=np.float32) / 255.0
y = np.asarray(yellow.resize((SIZE, SIZE), Image.LANCZOS), dtype=np.float32) / 255.0


def cloud(cells, seed):
    r = np.random.default_rng(seed)
    out = np.zeros((SIZE, SIZE), np.float32)
    amp, total = 1.0, 0.0
    for o in range(5):
        n = cells * 2 ** o
        if n > SIZE:
            break
        im = Image.fromarray((r.random((n + 1, n + 1)) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC)
        out += np.asarray(im, np.float32) / 255.0 * amp
        total += amp
        amp *= 0.55
    return out / total


wear = cloud(14, 1) * 0.65 + cloud(90, 2) * 0.35       # paint has come off in patches
keep = np.clip((wear - 0.40) / 0.09, 0, 1)
w *= 0.55 + 0.45 * keep
y *= 0.5 + 0.5 * np.clip((cloud(20, 3) - 0.36) / 0.1, 0, 1)

# Scratches run the way the shutters travel, grime sits where hands and elbows were.
sc = Image.new("L", (SIZE, SIZE), 0)
ds = ImageDraw.Draw(sc)
for _ in range(260):
    x0, z0 = rng.uniform(0, SIZE), rng.uniform(0, SIZE)
    long = rng.uniform(40, 520)
    ds.line([(x0, z0), (x0 + long, z0 + rng.normal(0, 3))], fill=int(rng.uniform(40, 170)), width=1)
g = np.asarray(sc.filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255.0
g = np.clip(g + np.clip((cloud(6, 4) - 0.52) / 0.3, 0, 1) * 0.55, 0, 1)
Image.fromarray((np.stack([w, y, g], axis=2) * 255).astype(np.uint8)).save(OUT)
print("wrote", OUT)
