"""Prints the shop: trims and shrinks the pictures from tools/dev/icons.gd, and makes the card backs, stickers and stamps.
usage: .cache/venv/Scripts/python.exe tools/pictures.py [icons] [cards]
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RAW = os.path.join(ROOT, ".cache", "icons_raw")
ICONS = os.path.join(ROOT, "game", "assets", "icons")
UI = os.path.join(ROOT, "game", "assets", "ui")
FONTS = os.path.join(ROOT, "game", "assets", "fonts")
SIZE = 288


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name + ".ttf"), size)


def icons():
    os.makedirs(ICONS, exist_ok=True)
    n = 0
    for f in sorted(os.listdir(RAW)):
        if not f.endswith(".png"):
            continue
        im = Image.open(os.path.join(RAW, f)).convert("RGBA")
        box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
        if box is None:
            print("empty", f)
            continue
        im = im.crop(box)
        side = int(max(im.size) * 1.04)
        sq = Image.new("RGBA", (side, side))
        sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
        # Shrinking with the colour multiplied by alpha: no dark or light rims.
        a = np.asarray(sq).astype(np.float32) / 255.0
        rgb = a[..., :3] * a[..., 3:]
        pre = [Image.fromarray(ch) for ch in (rgb[..., 0], rgb[..., 1], rgb[..., 2], a[..., 3])]
        pre = np.stack([np.asarray(c.resize((SIZE, SIZE), Image.LANCZOS)) for c in pre], -1)
        al = np.clip(pre[..., 3:], 0, 1)
        col = np.clip(pre[..., :3] / np.maximum(al, 1e-3), 0, 1)
        # A bit more snap than the game's camera gives.
        lum = (col * [0.3, 0.59, 0.11]).sum(-1, keepdims=True)
        col = np.clip(lum + (col - lum) * 1.22, 0, 1)
        col = np.clip(col * col * (3 - 2 * col) * 0.55 + col * 0.45, 0, 1)
        out = Image.fromarray((np.concatenate([col, al], -1) * 255 + 0.5).astype(np.uint8), "RGBA")
        out.save(os.path.join(ICONS, f), optimize=True)
        n += 1
    print("icons", n, sum(os.path.getsize(os.path.join(ICONS, f)) for f in os.listdir(ICONS) if f.endswith(".png")) // 1024, "KB")


RARITY = [(0xb9, 0xb4, 0xa6), (0x6f, 0xc2, 0x4a), (0x3f, 0x9b, 0xff), (0xb0, 0x5c, 0xff), (0xff, 0x9a, 0x1f), (0xff, 0x3d, 0x2e)]


def noise(rng, h, w, cell, octaves=4):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((max(2, h // cell + 2), max(2, w // cell + 2))).astype(np.float32)
        out += np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC)) * amp
        tot += amp
        amp *= 0.55
        cell = max(1, cell // 2)
    return out / tot


def cards():
    os.makedirs(UI, exist_ok=True)
    W, H = 600, 780
    for r, tint in enumerate(RARITY):
        rng = np.random.default_rng(40 + r)
        mask = Image.new("L", (W * 2, H * 2), 0)
        d = ImageDraw.Draw(mask)
        d.rounded_rectangle((6, 6, W * 2 - 7, H * 2 - 7), 44, fill=255)
        # The hole it hangs from.
        cx = W
        d.rounded_rectangle((cx - 96, 44, cx + 96, 76), 16, fill=0)
        d.ellipse((cx - 30, 30, cx + 30, 90), fill=0)
        mask = np.asarray(mask.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
        paper = np.ones((H, W, 3), np.float32) * np.array([232, 222, 198], np.float32) / 255
        paper *= (0.95 + 0.07 * noise(rng, H, W, 90))[..., None]
        paper *= (0.985 + 0.03 * rng.random((H, W)).astype(np.float32))[..., None]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        edge = np.minimum.reduce([xx, yy, W - 1 - xx, H - 1 - yy])
        # Printed band
        band = ((yy > 62) & (yy < 132)).astype(np.float32)
        wear = noise(rng, H, W, 26, 5)
        fibres = noise(rng, H, W, 4, 2)
        gone = np.clip((wear - 0.62) * 9 + (fibres - 0.6) * 2.2, 0, 1) * np.clip(1.25 - edge / 90, 0.12, 1)
        ink = np.array(tint, np.float32) / 255 * 0.93
        k = (band * (1 - gone * 0.8))[..., None]
        img = paper * (1 - k) + (ink * (0.94 + 0.08 * noise(rng, H, W, 60))[..., None]) * k
        for y in (62, 131):
            line = np.exp(-((yy - y) ** 2) / 1.5)[..., None] * 0.35
            img *= 1 - line
        # Bumped corners and dirty edges
        scuff = np.clip((noise(rng, H, W, 12, 4) - 0.45) * 4, 0, 1) * np.clip(1 - edge / 13, 0, 1)
        img = img * (1 - scuff[..., None] * 0.65) + np.array([0.97, 0.95, 0.9]) * scuff[..., None] * 0.65
        grime = np.clip((noise(rng, H, W, 70, 5) - 0.5) * 2.5, 0, 1) * np.clip(1 - edge / 70, 0, 1)
        img *= (1 - 0.22 * grime)[..., None]
        for _ in range(3):                       # A crease or two.
            x0, y0 = rng.uniform(0, W), rng.uniform(H * 0.2, H)
            a = rng.uniform(-0.5, 0.5) + (np.pi / 2 if rng.random() < 0.3 else 0)
            dist = np.abs((xx - x0) * np.sin(a) - (yy - y0) * np.cos(a))
            along = (xx - x0) * np.cos(a) + (yy - y0) * np.sin(a)
            c = np.exp(-(dist ** 2) / 1.2) * np.clip(1 - np.abs(along) / rng.uniform(60, 200), 0, 1) * 0.35
            img = img * (1 - c[..., None]) + c[..., None] * 0.99
        img *= (1 - 0.10 * np.clip(1 - edge / 4, 0, 1))[..., None]
        out = Image.fromarray((np.concatenate([np.clip(img, 0, 1), mask[..., None]], -1) * 255 + 0.5).astype(np.uint8), "RGBA")
        dr = ImageDraw.Draw(out)
        small = font("BarlowCondensed-Medium", 17)
        words = ["NOT A TOY. NOT A GOOD IDEA EITHER.", "CHOKING HAZARD, ESPECIALLY FOR THEM.", "KEEP AWAY FROM CHILDREN AND KEITH.",
                 "NO REFUNDS. NO RECEIPTS. NO QUESTIONS.", "WARRANTY VOID IF FOUND.", "TAKEN FROM SOMEBODY WHO WAS STILL USING IT."][r]
        dr.text((W / 2, H - 22), words, font=small, fill=(70, 58, 44, 170), anchor="mm")
        out.save(os.path.join(UI, "card_%d.png" % r), optimize=True)
    # The plastic bubble over the goods.
    BW, BH = 520, 330
    s = 2
    m = Image.new("L", (BW * s, BH * s), 0)
    ImageDraw.Draw(m).rounded_rectangle((8, 8, BW * s - 9, BH * s - 9), 60, fill=255)
    inner = m.filter(ImageFilter.GaussianBlur(16))
    m = np.asarray(m.resize((BW, BH), Image.LANCZOS)).astype(np.float32) / 255
    b = np.asarray(inner.resize((BW, BH), Image.LANCZOS)).astype(np.float32) / 255
    rim = np.clip((1 - b) * 2.0, 0, 1) * m
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    lit = np.clip(1.15 - (xx / BW + yy / BH), 0, 1)
    streak = np.clip(1 - np.abs((xx * 0.55 + yy) - 150) / 34, 0, 1) * 0.16 + np.clip(1 - np.abs((xx * 0.55 + yy) - 215) / 11, 0, 1) * 0.12
    white = np.clip(rim * (0.25 + lit * 0.9) + streak * m, 0, 1)
    dark = rim * np.clip(xx / BW + yy / BH - 0.9, 0, 1) * 0.5
    al = np.clip(white + dark, 0, 1)
    col = np.where(al > 0, white / np.maximum(al, 1e-4), 1.0)
    out = np.stack([col, col, col, al * 0.85], -1)
    Image.fromarray((out * 255).astype(np.uint8), "RGBA").save(os.path.join(UI, "blister.png"), optimize=True)
    # Price sticker: a fluorescent star, stuck on in a hurry.
    S = 256
    rng = np.random.default_rng(7)
    st = Image.new("RGBA", (S * 3, S * 3))
    d = ImageDraw.Draw(st)
    pts = []
    n = 18
    for i in range(n * 2):
        a = np.pi * i / n
        rr = (S * 3 / 2 - 10) * (1.0 if i % 2 == 0 else 0.86)
        pts.append((S * 1.5 + np.cos(a) * rr, S * 1.5 + np.sin(a) * rr))
    d.polygon(pts, fill=(242, 182, 50, 255))
    st = st.resize((S, S), Image.LANCZOS)
    a = np.asarray(st).astype(np.float32) / 255
    a[..., :3] *= (0.93 + 0.1 * noise(rng, S, S, 40))[..., None]
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] * (1.06 - 0.16 * (yy / S))[..., None], 0, 1)
    Image.fromarray((a * 255).astype(np.uint8), "RGBA").save(os.path.join(UI, "price.png"), optimize=True)
    # Rubber stamps
    for name, words, tint in (("sold", "SOLD", (176, 24, 14)), ("mine", "MINE", (176, 24, 14)), ("gone", "GONE", (60, 52, 44))):
        w, h = 460, 200
        im = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((10, 10, w - 11, h - 11), 22, outline=255, width=14)
        d.text((w / 2, h / 2 - 2), words, font=font("Anton-Regular", 138), fill=255, anchor="mm")
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
        rng = np.random.default_rng(len(words) + w)
        a *= np.clip(1.5 - np.clip((noise(rng, h, w, 14, 5) - 0.42) * 5, 0, 1) * 1.1, 0.08, 1) * (0.86 + 0.14 * rng.random((h, w)))
        out = np.zeros((h, w, 4), np.uint8)
        out[..., :3] = tint
        out[..., 3] = (a * 235).astype(np.uint8)
        Image.fromarray(out, "RGBA").save(os.path.join(UI, "stamp_%s.png" % name), optimize=True)
    print("cards done")


if __name__ == "__main__":
    todo = sys.argv[1:] or ["icons", "cards"]
    if "icons" in todo:
        icons()
    if "cards" in todo:
        cards()
