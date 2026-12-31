"""What is painted on the ground of Area 51 1/2: red channel white paint, green channel yellow paint.
Run: python area_lines.py   (writes game/maps/area/lines.png)"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "game", "maps", "area", "lines.png")
FONT = os.path.join(ROOT, "game", "assets", "fonts", "BarlowCondensed-Bold.ttf")
SIZE = 4096
SS = 2
M = SIZE * SS / 449.0                              # pixels per metre; the picture reaches half a metre past the map
S2 = np.sqrt(0.5)
UP, DOWN, RIGHT, LEFT = -45.0, 135.0, -135.0, 45.0
HANG = -98.0

white = Image.new("L", (SIZE * SS, SIZE * SS), 0)
yellow = Image.new("L", (SIZE * SS, SIZE * SS), 0)
dw, dy = ImageDraw.Draw(white), ImageDraw.Draw(yellow)


def px(u, v):
    x, z = S2 * (u + v), S2 * (v - u)
    return (x + 224.5) * M, (z + 224.5) * M


def box(u0, u1, v0, v1, d=None, value=255):
    (d or dw).polygon([px(u0, v0), px(u1, v0), px(u1, v1), px(u0, v1)], fill=value)


def line(pts, width, d=None, dash=None, value=255):
    """Along points (u, v); dash = (paint, gap)."""
    d = d or dw
    p = np.asarray(pts, dtype=float)
    seg = np.hypot(*np.diff(p, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])

    def at(q):
        return np.array([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])])

    spans = [(0, s[-1])]
    if dash:
        spans, q = [], 0.0
        while q < s[-1]:
            spans.append((q, min(q + dash[0], s[-1])))
            q += dash[0] + dash[1]
    for a, b in spans:
        n = max(2, int((b - a) / 0.5) + 1)
        c = np.array([at(q) for q in np.linspace(a, b, n)])
        t = np.gradient(c, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
        o = np.stack([-t[:, 1], t[:, 0]], axis=1) * width * 0.5
        d.polygon([px(*q) for q in np.vstack([c + o, (c - o)[::-1]])], fill=value)


def arc(u, v, r, a0, a1, width, d=None, dash=None):
    a = np.radians(np.linspace(a0, a1, max(8, int(abs(a1 - a0) / 3))))
    line(np.stack([u + r * np.cos(a), v + r * np.sin(a)], axis=1), width, d, dash)


def text(words, u, v, yaw, tall, wide=1.0, img=None, stencil=True, font=FONT):
    """Letters `tall` metres high, readable for somebody who comes driving with this heading."""
    img = img or white
    f = ImageFont.truetype(font, int(tall * M * 1.36))
    b = f.getbbox(words)
    t = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8), 0)
    d = ImageDraw.Draw(t)
    d.text((4 - b[0], 4 - b[1]), words, font=f, fill=255)
    if stencil:                                   # the bridges that hold a stencil together
        x = 4 - b[0]
        for ch in words:
            w = f.getlength(ch)
            if ch in "0ABDGOPQRS5689½&":
                gap = max(2, int(tall * M * 0.05))
                d.rectangle((x + w * 0.5 - gap / 2, 0, x + w * 0.5 + gap / 2, t.size[1]), fill=0)
            x += w
    t = t.resize((max(1, int(t.size[0] * wide)), t.size[1]), Image.LANCZOS)
    t = t.rotate(yaw, expand=True, resample=Image.BICUBIC)
    cx, cy = px(u, v)
    img.paste(255, (int(cx - t.size[0] / 2), int(cy - t.size[1] / 2)), t)


# --- Runway -------------------------------------------------------------------------------------------------------------

END, HALF_W = 262.0, 13.0
for v in (-HALF_W + 1.0, HALF_W - 1.0):
    line([(-END + 2, v), (END - 2, v)], 0.55)
line([(-168, 0), (168, 0)], 0.6, dash=(13.0, 9.0))
for sgn in (-1, 1):
    for k in range(12):
        v = -HALF_W + 2.6 + k * (2 * HALF_W - 5.2) / 11.0
        box(sgn * (END - 5), sgn * (END - 21), v - 0.52, v + 0.52)
    box(sgn * (END - 2.2), sgn * (END - 3.4), -HALF_W + 1.0, HALF_W - 1.0)
    for v in (-6.6, 6.6):                         # aiming points
        box(sgn * 150, sgn * 137, v - 1.7, v + 1.7)
    for d, n in ((166, 3), (124, 2), (111, 1)):   # touchdown bars
        for side in (-1, 1):
            for k in range(n):
                v = side * (4.2 + k * 2.3)
                box(sgn * d, sgn * (d - 7), v - 0.62, v + 0.62)
text("51½", -183, 0, UP, 13.0, 1.25)
text("NOTHING", 203, 0, DOWN, 6.4, 1.15)
text("TO SEE HERE", 193, 0, DOWN, 6.4, 0.86)
for k in range(4):                                # CLOSED: crosses in front of the hole
    pass
for u in (-34.0, 63.5):
    for a, b in (((-3.4, -3.4), (3.4, 3.4)), ((-3.4, 3.4), (3.4, -3.4))):
        line([(u + a[0], a[1]), (u + b[0], b[1])], 1.3, dy)

# --- Apron ----------------------------------------------------------------------------------------------------------------

line([(-131, -14.4), (-7, -14.4)], 0.22, dy)
line([(-131, -15.1), (-7, -15.1)], 0.22, dy)
for u in (HANG, -34.0):                           # out of each hangar, across the apron and onto the runway
    line([(u, -118), (u, -16)], 0.32, dy)
    for s in (-1, 1):
        a = np.radians(np.linspace(90, 0, 14))
        line([(u + s * (14 - 14 * np.sin(q)), -14 + 0 * q + 14 * (1 - np.cos(q)) * 0 - 2 + 14 * np.cos(q) * 0.0) for q in a[:1]] + [(u + s * 14 * (1 - np.cos(np.radians(k))), -14 + 14 * np.sin(np.radians(k))) for k in range(0, 91, 6)], 0.32, dy)
line([(-128, -46), (-8, -46)], 0.32, dy)
for u, turn in ((-122, 20), (-12, -24)):          # what stands here is none of anybody's business
    a = np.radians(np.arange(0, 361, 6))
    line(np.stack([u + 9.5 * np.cos(a), -34 + 9.5 * np.sin(a)], axis=1), 0.3, dash=(2.2, 1.2))
text("NOT A JET", -122, -46.5, RIGHT, 1.9)
text("ALSO NOT A JET", -14, -46.5, RIGHT, 1.9, 0.9)
text("HANGAR 18", HANG, -48.8, LEFT, 2.6)
text("HANGAR 18½", -34, -48.8, LEFT, 2.6)
text("KEEP CLEAR", -66, -20.5, UP, 1.8, img=yellow)
for u in np.arange(-86, -46, 5.0):                # hatching round the missile
    line([(u, -23.0), (u + 3.0, -26.0)], 0.35, dy)
    line([(u, -32.0), (u + 3.0, -35.0)], 0.35, dy)

# --- Pit --------------------------------------------------------------------------------------------------------------------

SV = 98.0
for k in range(48):                               # black and yellow all the way round
    if k % 2 == 0:
        a0, a1 = np.radians(k * 7.5), np.radians((k + 1) * 7.5)
        q = np.linspace(a0, a1, 6)
        ring = [(HANG + 20.6 * np.cos(t), SV + 20.6 * np.sin(t)) for t in q] + [(HANG + 18.9 * np.cos(t + 0.05), SV + 18.9 * np.sin(t + 0.05)) for t in q[::-1]]
        dy.polygon([px(*p) for p in ring], fill=255)
text("MIND THE HOLE", HANG, 72.5, RIGHT, 2.9)
line([(HANG, 16), (HANG, 66)], 0.32, dy, dash=(3.0, 2.0))
for s in (-1, 1):
    line([(HANG + s * 12.6, 15), (HANG + s * 12.6, 74)], 0.25)

# --- Quonset huts, containers, tanks --------------------------------------------------------------------------------------------

for k in range(5):
    text(str(k + 1), 95 + 24 * k, -44.6, LEFT, 2.6, 1.2)
line([(84, -47.4), (202, -47.4)], 0.25, dy)
for k in range(5):
    line([(98 + k * 9, -125), (98 + k * 9, -92)], 0.18)
text("LOST PROPERTY", 118, -91.5, LEFT, 2.0)
text("NO SMOKING", 120, 88.5, RIGHT, 2.8, img=yellow)
text("NO, REALLY", 120, 92.6, RIGHT, 2.0, img=yellow)
text("STILL NO", 84, 125, UP, 2.6, img=yellow)
for u, v, r in ((118, 125, 15.6), (150, 108, 15.6), (165, 72, 15.6)):
    arc(u, v, r, 0, 360, 0.35, dy)
for u, v in ((-170, -62), (190, 42)):
    arc(u, v, 26.4, 0, 360, 0.4)
    arc(u, v, 25.3, 0, 360, 0.2, dash=(1.5, 1.5))

# --- Gate, crash site, bunker -----------------------------------------------------------------------------------------------------

for k in range(7):                                # for pedestrians, on a base nobody is allowed onto
    box(204.0 * 0 - 45 - 4.7 + k * 1.45, -45 - 4.7 + k * 1.45 + 0.75, 206, 210.5)
text("VISITORS", -14, 211.6, RIGHT, 1.6)
text("STAFF", 14, 211.6, RIGHT, 1.4)
text("OTHER", 14, 214.4, RIGHT, 1.4)
line([(-36, 125), (6, 125)], 0.3, dy, dash=(2.0, 1.4))
text("WASH YOUR TYRES", -38, 125, UP, 1.5, 0.75)
text("NO EXIT", 14, -146, DOWN, 3.0)
line([(4, -154.5), (24, -154.5)], 0.25, dy)
line([(4, -137.5), (24, -137.5)], 0.25, dy)

out = Image.merge("RGB", (white, yellow, Image.new("L", white.size, 0))).resize((SIZE, SIZE), Image.LANCZOS)
out.save(OUT, optimize=True)
imp = OUT + ".import"
if not os.path.exists(imp):
    with open(imp, "w", encoding="utf-8", newline="\n") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://maps/area/lines.png"\n\n[params]\n\ncompress/mode=2\ncompress/high_quality=false\nmipmaps/generate=true\nmipmaps/limit=-1\ndetect_3d/compress_to=1\n')
prev = np.asarray(out).astype(np.float32)
pv = np.zeros(prev.shape[:2] + (3,), np.float32) + 40
pv = np.maximum(pv, prev[..., :1] * np.array([1, 1, 1], np.float32))
pv = np.maximum(pv, prev[..., 1:2] * np.array([1, 0.75, 0.1], np.float32))
os.makedirs(os.path.join(ROOT, "shots", "maps"), exist_ok=True)
Image.fromarray(pv.clip(0, 255).astype(np.uint8)).resize((2048, 2048), Image.LANCZOS).save(os.path.join(ROOT, "shots", "maps", "area_lines.png"))
print("lines", os.path.getsize(OUT) // 1024, "kB")
