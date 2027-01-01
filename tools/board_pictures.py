"""Prints what the scoreboard is made of: the paper the numbers stand on, the card of the best driver, everybody's
photograph and the stamp for machines.
usage: .cache/venv/Scripts/python.exe tools/board_pictures.py [sheet] [faces] [card] [stamp] [cap] [ball] [ball=trophy_ball]
The photographs come from tools/dev/faces.gd (.cache/faces_raw), the small cap from tools/blender/vehicles/bottle_cap.py, and
what the cup of the best driver reflects from tools/dev/room_ball.gd (.cache/ball_*.raw).
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pictures import ROOT, UI, font, noise

OUT = os.path.join(UI, "board")
RAW = os.path.join(ROOT, ".cache", "faces_raw")
PAPER = np.array([232, 222, 198], np.float32) / 255
INK = np.array([27, 26, 24], np.float32) / 255


def save(a, name):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"), optimize=True)
    print(name, a.shape[1], "x", a.shape[0], os.path.getsize(os.path.join(OUT, name + ".png")) // 1024, "KB")


def aged(rng, h, w):
    """Paper that has been lying next to a till for thirty years."""
    img = np.ones((h, w, 3), np.float32) * PAPER
    img *= (0.945 + 0.085 * noise(rng, h, w, 160))[..., None]
    img *= (0.985 + 0.03 * rng.random((h, w)).astype(np.float32))[..., None]
    # Foxing: brown where it was damp once.
    damp = np.clip((noise(rng, h, w, 210, 5) - 0.56) * 4.0, 0, 1)
    img *= 1 - damp[..., None] * np.array([0.03, 0.065, 0.13], np.float32)
    # Fibres.
    for _ in range(w * h // 9000):
        x, y = rng.integers(4, w - 16), rng.integers(4, h - 16)
        n, a = rng.integers(5, 13), rng.uniform(0, np.pi)
        t = np.linspace(0, n, n * 2)
        xs = np.clip((x + np.cos(a) * t + np.sin(t * 0.4) * 1.4).astype(int), 0, w - 1)
        ys = np.clip((y + np.sin(a) * t).astype(int), 0, h - 1)
        img[ys, xs] *= rng.uniform(0.90, 0.97)
    return img


def crease(img, x0, y0, a, long, strong):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = (xx - x0) * np.sin(a) - (yy - y0) * np.cos(a)
    along = (xx - x0) * np.cos(a) + (yy - y0) * np.sin(a)
    k = np.clip(1.2 - np.abs(along) / long, 0, 1) * strong
    lit = np.exp(-((d - 1.0) ** 2) / 1.3) * k
    dark = np.exp(-((d + 1.6) ** 2) / 3.0) * k
    soft = np.exp(-np.abs(d) / 16.0) * np.sign(d) * k * 0.10
    return img * (1 - dark * 0.30 + soft)[..., None] * (1 - lit[..., None] * 0.5) + lit[..., None] * 0.5 * np.array([0.97, 0.95, 0.9])


def ring(img, cx, cy, r, rng):
    """Where the mug stood."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.arctan2(yy - cy, xx - cx)
    d = np.hypot(xx - cx, yy - cy)
    wob = 1.8 * np.sin(a * 2 + 0.7) + 1.1 * np.sin(a * 5 + 2.0)
    strong = np.clip(0.62 + 0.45 * np.sin(a + 2.2) + 0.25 * np.sin(a * 3 + 1.0), 0.06, 1)
    n = noise(rng, h, w, 9, 3)
    line = np.exp(-((d - r - wob) ** 2) / 9.0) * strong * (0.55 + 0.7 * n)
    inner = np.exp(-((d - r + 7 - wob) ** 2) / 34.0) * strong * 0.35
    drop = np.exp(-((np.hypot(xx - cx - r * 0.86, yy - cy - r * 0.92) - 7.5) ** 2) / 5.0) * 0.55
    k = np.clip(line + inner + drop, 0, 1)[..., None] * 0.62
    return img * (1 - k * (1 - np.array([0.60, 0.40, 0.22], np.float32)))


def thumb(img, cx, cy, rng, strong=0.26):
    """Somebody has been at the axle grease."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (xx - cx) * 0.94 + (yy - cy) * 0.34, -(xx - cx) * 0.34 + (yy - cy) * 0.94
    d = np.hypot(u / 25.0, v / 34.0)
    warp = noise(rng, h, w, 26, 2) * 7
    lines = 0.5 + 0.5 * np.sin(np.hypot(u * 1.1, v * 0.72 + 7) * 1.42 + warp)
    k = np.clip(1.25 - d, 0, 1) * np.clip(lines * 1.5 - 0.35, 0, 1) * np.clip(1.4 * noise(rng, h, w, 14, 3) - 0.12, 0, 1)
    return img * (1 - (k * strong * 2.0)[..., None] * (1 - INK))


def sheet(name, w, h, foot, seed):
    """The body, and under it the strip with the lower edge. The strip fades in, so that it can be laid over the body at
    any height."""
    rng = np.random.default_rng(seed)
    H = h + foot
    img = aged(rng, H, w)
    yy, xx = np.mgrid[0:H, 0:w].astype(np.float32)
    # The edge is not quite straight, and at the top it was torn off a pad.
    wobble = (noise(rng, H, w, 60, 4) - 0.5) * 5 + (noise(rng, H, w, 5, 2) - 0.5) * 2.2
    teeth = 3.2 * np.abs(np.sin(xx * np.pi / 13.0)) - 1.0
    left, right = xx - 3 + wobble, w - 4 - xx + wobble
    top = yy - 5 - teeth + wobble * 0.6
    low = H - 5 - yy + wobble * 0.8
    edge = np.minimum.reduce([left, right, top, low])
    alpha = np.clip(edge + 0.5, 0, 1)
    grime = np.clip((noise(rng, H, w, 80, 5) - 0.44) * 2.6, 0, 1) * np.clip(1 - edge / 95, 0, 1)
    img *= (1 - 0.20 * grime)[..., None]
    img *= (1 - 0.13 * np.clip(1 - edge / 7, 0, 1))[..., None]
    lit = np.clip(1 - np.abs(edge - 2.0) / 1.6, 0, 1) * 0.35
    img = img * (1 - lit[..., None]) + lit[..., None] * np.array([0.96, 0.94, 0.88])
    img = crease(img, w * 0.5, h * 0.36, 0.004, w, 0.55)          # Folded in three, for the back pocket.
    img = crease(img, w * 0.5, h * 0.72, -0.005, w, 0.45)
    img = crease(img, w * 0.985, 40, 2.25, 85, 0.8)                 # A dog's ear.
    img = crease(img, w * 0.3, h * 0.55, 0.9, 120, 0.25)
    if w > 800:
        img = ring(img, w * 0.885, 128, w * 0.062 + 18, rng)
    img = thumb(img, w - 66, H - 52, rng)
    alpha[h:h + 34] *= (np.linspace(0, 1, 34) ** 1.4)[:, None]
    save(np.concatenate([img, alpha[..., None]], -1), name)


def faces():
    """Prints from an instant camera: cropped to the head, flash on, colours a bit off."""
    for f in sorted(os.listdir(RAW)):
        im = Image.open(os.path.join(RAW, f)).convert("RGB")
        k = im.width / 1200.0
        im = im.crop([int(v * k) for v in (232, 170, 1012, 950)]).resize((384, 384), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32) / 255
        rng = np.random.default_rng(sum(map(ord, f)))
        lum = (a * [0.3, 0.59, 0.11]).sum(-1, keepdims=True)
        a = lum + (a - lum) * 0.80
        # The film cannot do black, and goes green in the shadows and yellow in the lights.
        a = np.clip(a, 0, 1) ** 0.86
        a = np.array([0.055, 0.062, 0.050]) + a * np.array([0.945, 0.905, 0.815])
        a = np.clip(a * a * (3 - 2 * a) * 0.45 + a * 0.55, 0, 1)
        yy, xx = np.mgrid[0:384, 0:384].astype(np.float32) / 383.0 - 0.5
        a *= (1 - 0.62 * np.clip(np.hypot(xx, yy) - 0.36, 0, 1) ** 1.2 * 1.6)[..., None]
        a += (rng.normal(0, 0.012, (384, 384, 1)) + rng.normal(0, 0.006, (384, 384, 3))).astype(np.float32)
        a *= (0.985 + 0.03 * noise(rng, 384, 384, 90))[..., None]
        save(np.concatenate([a, np.ones((384, 384, 1), np.float32)], -1), "face_" + f[:-4])


def card():
    """The best driver of an act, sold the way everything is sold here: on a card, under plastic, one only."""
    W, H = 800, 1180
    rng = np.random.default_rng(1994)
    s = 2
    m = Image.new("L", (W * s, H * s), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((6 * s, 6 * s, (W - 7) * s, (H - 7) * s), 30 * s, fill=255)
    d.rounded_rectangle(((W / 2 - 62) * s, 30 * s, (W / 2 + 62) * s, 52 * s), 11 * s, fill=0)
    d.ellipse(((W / 2 - 21) * s, 20 * s, (W / 2 + 21) * s, 62 * s), fill=0)
    mask = np.asarray(m.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    img = aged(rng, H, W)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    edge = np.minimum.reduce([xx, yy, W - 1 - xx, H - 1 - yy])
    # The print: rays in two reds behind the person, darker towards the rim, in the dots of a cheap press.
    B, T = 786.0, 26.0
    cx, cy = 400.0, 500.0
    ang = np.arctan2(yy - cy, xx - cx)
    ray = np.clip(np.sin(ang * 14.0) * 9.0 + 0.5, 0, 1)
    far = np.hypot((xx - cx) / 470.0, (yy - cy) / 560.0)
    hot = np.array([0.965, 0.69, 0.16], np.float32)
    red = np.array([0.86, 0.23, 0.09], np.float32)
    deep = np.array([0.42, 0.055, 0.03], np.float32)
    k = np.clip(far, 0, 1)[..., None]
    a = hot * (1 - k) + red * k
    b = red * (1 - k * 0.6) + deep * k * 0.6
    ink = a * ray[..., None] + b * (1 - ray[..., None])
    gx, gy = (xx * 0.866 + yy * 0.5) / 7.0, (-xx * 0.5 + yy * 0.866) / 7.0
    dots = np.hypot(gx - np.round(gx), gy - np.round(gy)) * 7.0
    ink = ink * (1 - (np.clip(np.clip(far - 0.42, 0, 1) * 7.5 - dots + 0.8, 0, 1) * 0.42)[..., None])
    inside = np.clip(np.minimum.reduce([xx - T, W - T - xx, yy - T, B - yy]) + 0.5, 0, 1)
    # A wave along the lower edge of the print, and a black line on it.
    wave = B - 26 + 20 * np.sin(xx / W * np.pi * 1.15 + 0.4)
    inside *= np.clip(wave - yy + 0.5, 0, 1)
    wear = noise(rng, H, W, 30, 5)
    fibres = noise(rng, H, W, 4, 2)
    gone = np.clip((wear - 0.66) * 9 + (fibres - 0.6) * 2.0, 0, 1) * np.clip(1.3 - edge / 90, 0.05, 1)
    k = (inside * (1 - gone * 0.85))[..., None]
    img = img * (1 - k) + ink * (0.95 + 0.07 * noise(rng, H, W, 80))[..., None] * k
    line = np.clip(1 - np.abs(yy - wave - 7) / 5.0, 0, 1) * np.clip(np.minimum(xx - T, W - T - xx) + 0.5, 0, 1) * (1 - gone * 0.85)
    img = img * (1 - line[..., None]) + INK * line[..., None]
    # The letters. Tilted, with a shadow, as if there were four more in the set.
    let = Image.new("L", (W * s, H * s), 0)
    d = ImageDraw.Draw(let)
    d.text((W * s / 2, 176 * s), "MVP", font=font("Anton-Regular", 236 * s), fill=255, anchor="mm")
    let = let.rotate(4.0, center=(W * s / 2, 176 * s), resample=Image.BICUBIC)
    a = np.asarray(let.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    fat = np.asarray(let.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    fat = np.clip(fat * 9.0, 0, 1)
    drop = np.zeros_like(fat)
    for i in range(0, 15):
        drop = np.maximum(drop, np.roll(np.roll(fat, i, 0), i // 2, 1))
    worn = 1 - gone * 0.7
    img = img * (1 - (drop * worn)[..., None]) + INK * (drop * worn)[..., None]
    cream = np.array([0.955, 0.915, 0.80], np.float32) * (0.95 + 0.08 * noise(rng, H, W, 50))[..., None]
    k = (a * worn)[..., None]
    img = img * (1 - k) + cream * k
    # Corners that have been bumped, dirt, creases.
    scuff = np.clip((noise(rng, H, W, 12, 4) - 0.45) * 4, 0, 1) * np.clip(1 - edge / 15, 0, 1)
    img = img * (1 - scuff[..., None] * 0.65) + np.array([0.97, 0.95, 0.9]) * scuff[..., None] * 0.65
    grime = np.clip((noise(rng, H, W, 70, 5) - 0.5) * 2.5, 0, 1) * np.clip(1 - edge / 80, 0, 1)
    img *= (1 - 0.22 * grime)[..., None]
    img = crease(img, W * 0.94, H * 0.045, 0.8, 90, 0.9)
    img = crease(img, W * 0.12, H * 0.80, -0.5, 130, 0.4)
    img *= (1 - 0.10 * np.clip(1 - edge / 4, 0, 1))[..., None]
    save(np.concatenate([img, mask[..., None]], -1), "card_mvp")


def stamp():
    """For machines. They are allowed to play, but not to win."""
    w, h = 300, 150
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, w - 9, h - 9), 18, outline=255, width=11)
    d.text((w / 2, h / 2 - 1), "BOT", font=font("Anton-Regular", 104), fill=255, anchor="mm")
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
    rng = np.random.default_rng(3)
    a = a * np.clip(1.5 - np.clip((noise(rng, h, w, 14, 5) - 0.44) * 5, 0, 1) * 1.0, 0.1, 1) * (0.86 + 0.14 * rng.random((h, w)))
    out = np.ones((h, w, 4), np.float32)
    out[..., :3] = np.array([44, 62, 104], np.float32) / 255
    out[..., 3] = a * 0.9
    save(out, "stamp_bot")


def cap():
    """The small cap, from the picture of the model (.cache/cap_raw.png)."""
    raw = os.path.join(ROOT, ".cache", "cap_raw.png")
    im = Image.open(raw).convert("RGBA")
    box = im.getchannel("A").point(lambda a: 255 if a > 10 else 0).getbbox()
    im = im.crop(box)
    w = 224
    h = round(im.height * w / im.width)
    a = np.asarray(im).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    a = np.stack([np.asarray(Image.fromarray(a[..., i]).resize((w, h), Image.LANCZOS)) for i in range(4)], -1)
    a[..., :3] /= np.maximum(a[..., 3:], 1e-3)
    save(a, "cap")


def ball(name="cup_ball"):
    """The room all the way round, from six squares, as light: the fourth root of a quarter of it, because most of it is dark."""
    n = 512
    ways = [((1, 0, 0), (0, 0, 1), (0, 1, 0)), ((-1, 0, 0), (0, 0, -1), (0, 1, 0)), ((0, 1, 0), (1, 0, 0), (0, 0, 1)), ((0, -1, 0), (1, 0, 0), (0, 0, -1)), ((0, 0, 1), (-1, 0, 0), (0, 1, 0)), ((0, 0, -1), (1, 0, 0), (0, 1, 0))]
    side = [np.nan_to_num(np.fromfile(os.path.join(ROOT, ".cache", "ball_%d.raw" % i), np.float16).reshape(n, n, 3).astype(np.float32)) for i in range(6)]
    w, h, fine = 1024, 512, 2
    v, u = np.mgrid[0:h * fine, 0:w * fine].astype(np.float32)
    a, b = ((u + 0.5) / (w * fine) - 0.5) * 2 * np.pi, (v + 0.5) / (h * fine) * np.pi
    d = np.stack([np.sin(a) * np.sin(b), np.cos(b), -np.cos(a) * np.sin(b)], -1)
    out = np.zeros(d.shape, np.float32)
    for (f, r, up), im in zip(ways, side):
        z = d @ np.array(f, np.float32)
        ok = z > 0.5
        x, y = (d @ np.array(r, np.float32)) / np.where(ok, z, 1), (d @ np.array(up, np.float32)) / np.where(ok, z, 1)
        ok &= (np.abs(x) <= 1) & (np.abs(y) <= 1)
        out[ok] = im[np.clip(((0.5 - y[ok] * 0.5) * n).astype(int), 0, n - 1), np.clip(((x[ok] * 0.5 + 0.5) * n).astype(int), 0, n - 1)]
    out = np.minimum(out, 12.0).reshape(h, fine, w, fine, 3).mean((1, 3))
    print("light: middle %.3f, brightest %.1f" % (np.median(out), out.max()))
    to = os.path.join(ROOT, "game", "assets", "room", name + ".jpg")
    Image.fromarray((np.clip(out / 4, 0, 1) ** 0.25 * 255 + 0.5).astype(np.uint8)).save(to, quality=93, subsampling=0)
    print(name, w, "x", h, os.path.getsize(to) // 1024, "KB")


if __name__ == "__main__":
    todo = sys.argv[1:] or ["sheet", "faces", "card", "stamp"]
    if "sheet" in todo:
        sheet("sheet_wide", 1480, 860, 96, 5)
        sheet("sheet_slim", 1010, 860, 96, 6)
        sheet("sheet_note", 540, 620, 70, 8)
    if "faces" in todo:
        faces()
    if "card" in todo:
        card()
    if "stamp" in todo:
        stamp()
    if "cap" in todo:
        cap()
    for t in todo:
        if t.startswith("ball"):
            ball(*t.split("=")[1:])
