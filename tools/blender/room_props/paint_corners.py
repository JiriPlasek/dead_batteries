"""Labels for the things in the corners of the Room. paint_corners.py [name ...]"""
import json
import os
import sys

from paintkit import *       # noqa: F401,F403
from paintkit import Art, Image, ImageDraw, ImageFilter, aged, arr, img, math, np     # noqa: E402

INK = "#1B1A18"
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".cache", "room", "art")


def fish():
    a = Art(122, 46, 14, "#d6c9a4")
    a.rect(2.2, 2.2, 117.6, 41.6, None, 0, INK, 0.35)
    a.text(61, 6.6, "PIKE", "oldb", 7.6, INK, track=3.0)
    a.text(61, 19.6, "11 lb. 4 oz.  Taken by Mr D. Pritchard", "old", 4.0, INK, w=112)
    a.text(61, 26.8, "from the Moorside Canal, 4 June 1998,", "old", 4.0, INK, w=112)
    a.text(61, 34.0, "while looking for his keys.", "old", 4.0, INK, w=112)
    a.save("fish_label", dict(seed=700, fade=0.10, yellow=0.6, dirt=0.4, edge=0.8, scuffs=0.0))


def plates():
    for n, y, s, seed in (("plate_2008", "2008", "THURSDAY CLUB", 710), ("plate_2009", "2009", "NOT HELD", 711), ("plate_2020", "2020", "ONE ENTRY", 712)):
        a = Art(50, 28, 20, "#d2b26c")
        a.rect(1.2, 1.2, 47.6, 25.6, None, 1.0, "#2a2012", 0.25)
        a.text(25, 4.2, "SECOND PLACE", "oldb", 4.4, "#1d160c", w=42)
        a.text(25, 11.6, y, "oldb", 5.2, "#1d160c", w=40, track=0.5)
        a.text(25, 20.4, s, "old", 3.2, "#1d160c", w=40, track=0.4)
        a.save(n, dict(seed=seed, fade=0.0, yellow=0.1, dirt=0.35, edge=0.7, scuffs=0.10))


def tapes():
    for i, (n, w, t) in enumerate((("tape_empty", 128, "EMPTY. ASK DENISE."), ("tape_leave", 124, "LEAVE IT. IT WORKS."), ("tape_tray", 78, "IN TRAY"))):
        a = Art(w, 19, 12, "#b59a62")
        a.text(w / 2, 5.2, t, "hand", 8.6, "#1e1c1a", w=w - 12, ang=0.6)
        a.save(n, dict(seed=720 + i, fade=0.05, yellow=0.2, dirt=0.4, edge=0.7, scuffs=0.0))


def digits(d, x, y, h, text, col, gap=0.42):
    """What a camera of 1998 burnt into the corner: seven segments."""
    seg = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
    w, e = h * 0.5, h * 0.045
    for ch in text:
        if ch in seg:
            P = dict(a=(0, 0, w, 0), b=(w, 0, w, h / 2), c=(w, h / 2, w, h), d=(0, h, w, h), e=(0, h / 2, 0, h), f=(0, 0, 0, h / 2), g=(0, h / 2, w, h / 2))
            for q in seg[ch]:
                x0, y0, x1, y1 = P[q]
                if y0 == y1:
                    x0, x1 = x0 + e, x1 - e
                else:
                    y0, y1 = y0 + e, y1 - e
                d.line([(x + x0 - (y0 - h) * 0.12, y + y0), (x + x1 - (y1 - h) * 0.12, y + y1)], fill=col, width=max(2, int(h * 0.11)))
            x += w + h * gap
        elif ch == "'":
            d.line([(x + h * 0.1, y - h * 0.02), (x + h * 0.06, y + h * 0.18)], fill=col, width=max(2, int(h * 0.11)))
            x += h * 0.28
        else:
            x += h * 0.55


def carton():
    a = Art(150, 200, 6, "#8d7048")
    for x in (34, 116):                                                         # it stands in the bin the wrong way up
        a.poly([(x, 150), (x - 17, 172), (x - 7, 172), (x - 7, 190), (x + 7, 190), (x + 7, 172), (x + 17, 172)], "#2a1c12")
    a.text(75, 158, "THIS", "anton", 9, "#2a1c12")
    a.text(75, 174, "WAY UP", "anton", 9, "#2a1c12")
    a.text(75, 22, "J. SPARROW", "slab", 10, "#2a1c12", w=128)
    a.text(75, 38, "BATTERIES, WHOLESALE", "barlow", 5.4, "#2a1c12", w=128, track=0.6)
    a.text(75, 58, "4000 x AA", "anton", 16, "#2a1c12", w=128)
    a.save("carton", dict(seed=740, fade=0.12, yellow=0.1, dirt=0.4, edge=0.7, folds=[("y", 0.5)], scuffs=0.2))


def wedding():
    raw = Image.open(ART + "/wedding_raw.png").convert("RGB")
    at = json.load(open(ART + "/wedding_raw.json"))["groom"]
    W, H = raw.size
    k = 2
    st = Image.new("RGB", (W, H), (0, 0, 0))
    digits(ImageDraw.Draw(st), W * 0.045, H * 0.905, H * 0.042, "4 10 '98", (255, 118, 30))
    glow = arr(st.filter(ImageFilter.GaussianBlur(5))) * 0.8 + arr(st.filter(ImageFilter.GaussianBlur(1.2)))
    a = arr(raw.filter(ImageFilter.GaussianBlur(1.3)))
    a = np.clip(a * 1.42 - 0.03, 0, 1) ** 0.90
    a = a + glow * 0.95
    lum = a.mean(-1, keepdims=True)
    a = lum + (a - lum) * 0.86
    a = np.clip(a, 0, 1) * (0.93, 0.84, 0.74) + (0.050, 0.030, 0.036)                  # twenty-eight years on a counter
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = ((x / W - 0.5) ** 2 + (y / H - 0.5) ** 2)[..., None]
    a = a * (1.04 - 0.55 * v)
    a = a + np.random.default_rng(3).normal(0, 0.012, a.shape)
    # a key, for quite a while
    r = np.random.default_rng(11)
    cx, cy, rx, ry = at[0] * W * k, (at[1] + 0.040) * H * k, 0.062 * W * k, 0.128 * H * k
    m = Image.new("L", (W * k, H * k), 0)
    d = ImageDraw.Draw(m)
    for n in range(9):                                                          # to and fro, in several goes
        g = math.radians(r.normal(-60, 12) if n % 3 else r.normal(52, 14))
        ox, oy = r.normal(0, 0.16) * rx, r.normal(0, 0.13) * ry
        ca, sa, e = math.cos(g), math.sin(g), int(r.integers(13, 22))
        lim = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)                         # half the width of the face across the strokes
        pts = []
        for i in range(e + 1):
            u = -1 + 2 * i / e + r.normal(0, 0.05)
            c = math.sqrt(max(0.05, 1 - min(1, abs(u)) ** 2)) * math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
            q = (1 if i % 2 else -1) * c * r.uniform(0.60, 1.30)
            pts.append((cx + ox + ca * q - sa * u * lim * 0.9 + r.normal(0, 6), cy + oy + sa * q + ca * u * lim * 0.9 + r.normal(0, 6)))
        d.line(pts, fill=int(r.uniform(190, 255)), width=int(r.integers(5, 10)), joint="curve")
    for i in range(7):                                                          # and a few that slipped
        g, ln = math.radians(r.normal(-55, 14)), r.uniform(1.3, 2.1) * ry
        px, py = cx + r.uniform(-0.6, 0.6) * rx, cy + r.uniform(-0.6, 0.6) * ry
        d.line([(px - math.cos(g) * ln * 0.4, py - math.sin(g) * ln * 0.4), (px + math.cos(g) * ln * 0.6, py + math.sin(g) * ln * 0.6)], fill=int(r.uniform(190, 250)), width=int(r.integers(4, 8)))
    m1 = arr(m.resize((W, H), Image.LANCZOS).convert("RGB"))[..., :1]
    m2 = arr(m.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.LANCZOS).convert("RGB"))[..., :1]
    a = a * (1 - np.clip(m2 * 1.5, 0, 1)) + np.array((0.62, 0.36, 0.22)) * np.clip(m2 * 1.5, 0, 1) * 1.0                    # the colours go one layer at a time
    n = np.random.default_rng(5).uniform(0.90, 1.0, (H, W, 1))
    a = a * (1 - m1) + np.array((0.86, 0.83, 0.76)) * n * m1
    im = aged(img(np.clip(a, 0, 1)), seed=730, fade=0.02, yellow=0.12, dirt=0.18, edge=0.35, px=8.0, scuffs=0.10)
    im.save(ART + "/photo_wedding.png")


ALL = dict(fish=fish, plates=plates, tapes=tapes, carton=carton, wedding=wedding)

if __name__ == "__main__":
    for q in sys.argv[1:] or ALL:
        ALL[q]()
        print("painted", q, flush=True)
