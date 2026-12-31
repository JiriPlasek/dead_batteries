"""Paints the twelve kit boxes: art from boxart.py brushed over, titles, sides. paint_boxes.py [id ...] [--art <folder>]

Leaves box_<id>_top.png, box_<id>_long.png and box_<id>_short.png in .cache/room/art; sizes come from KITS (millimetres).
"""
import sys

from paintkit import *          # noqa: F401,F403
from paintkit import Art, Image, ImageDraw, arr, cloud, halftone, img, kuwahara, math, nd, np, os, rgb, ss, star, ROOT, ART

SRC = os.path.join(ROOT, ".cache", "room", "box")
INK, PA, GR, AM, RD = "#1b1a18", "#e8dfc8", "#8fb92a", "#f2b632", "#c8371a"

#            who made it, lid width, depth, height, number, parts, skill, title, what it is, the honest line, colours
KITS = {
    "repo": dict(brand="kaput", w=262, d=175, h=54, no="K-201", parts="48", skill=2, title="THE REPO", sub="MUSCLE CAR WITH RECOVERY EQUIPMENT", note="With two sets of number plates",
                 c1="#fff2cf", c2="#f2b632", band="#a8301a", paint=("Rust", "Other rust", "Matt black", "Bumper"), haze=("#e7b98a", 0.55)),
    "widowmaker": dict(brand="kaput", w=262, d=175, h=54, no="K-207", parts="61", skill=4, title="WIDOWMAKER", sub="DESERT RACING BUGGY", note="From original drawings by the late Trevor",
                       c1="#fff2cf", c2="#e8622a", band="#20586b", paint=("Sand", "Tyre", "More sand", "Bare pipe"), haze=("#ecc79a", 0.5)),
    "fat_tony": dict(brand="kaput", w=300, d=200, h=70, no="K-212", parts="77", skill=3, title="FAT TONY", sub="MONSTER PICK-UP TRUCK", note="The wheels are correct.|Please stop writing to us.",
                     c1="#fbe9c2", c2="#e2401b", band="#1b1a18", paint=("Red", "Cream", "Rubber", "Mud (own)"), haze=("#e8ad84", 0.5)),
    "mr_drippy": dict(brand="kaput", w=280, d=187, h=66, no="K-219", parts="83", skill=3, title="MR DRIPPY", sub="ICE CREAM VAN, EARLY TYPE", note="Decals for the three councils that banned it",
                      c1="#fff0d8", c2="#e98aa0", band="#7d2340", paint=("Pink", "Cream", "Teeth", "Tyre"), haze=("#2f3f6a", 0.35)),
    "low_life": dict(brand="kaput", w=262, d=175, h=50, no="K-224", parts="80", skill=5, title="LOW LIFE", sub="LOWRIDER, HOPPING TYPE", note="Suspension: 71 parts. Rest of the car: 9 parts",
                     c1="#ffe9f2", c2="#d25fd0", band="#3a1a55", paint=("Purple", "Chrome", "White wall", "Oil"), haze=("#b07ac0", 0.4)),
    "big_earl": dict(brand="kaput", w=430, d=287, h=88, no="K-300", parts="34", skill=5, title="BIG EARL", sub="ROADSIDE GIANT", note="34 parts, 6 included",
                     c1="#fff2cf", c2="#f2b632", band="#8c2a18", paint=("Skin", "Denim", "Shirt", "Eyes"), haze=("#ecc094", 0.45)),
    "last_ride": dict(brand="plinth", w=300, d=200, h=56, no="418", parts="52", skill=3, title="LAST RIDE", sub="FUNERAL COACH", note="Complete with flowers and one passenger", c1=PA, c2=PA, band="#26323f",
                      paint=("Black", "Black, polished", "Chrome", "Oak"), haze=("#33456a", 0.3)),
    "tank_wagon": dict(brand="plinth", w=360, d=180, h=60, no="233", parts="39", skill=3, title="TANK WAGON", sub="BOGIE TYPE, AS RUNNING", note="Contents not modelled", c1=PA, c2=PA, band="#9a2d22",
                       paint=("Off-white", "Rust", "Under-gear", "Weather"), haze=("#e4b48c", 0.45)),
    "telegraph_pole": dict(brand="plinth", w=116, d=460, h=46, no="101", parts="1", skill=1, title="TELEGRAPH POLE", sub="TRACKSIDE SERIES", note="Exploded drawing inside", c1=PA, c2=PA, band="#2f5a4a",
                           paint=("Brown",), haze=("#e8c49a", 0.35)),
    "petrol_station": dict(brand="middling", w=400, d=267, h=76, no="M 52", parts="140", skill=4, title="PETROL STATION", title2="(AFTER)", sub="DIORAMA No. 2", note="No. 1 (Before) is no longer made",
                           c1="#ffe98a", c2="#f08a24", band="#1f3f4a", paint=("Rust", "Cream", "Soot", "Denim"), haze=("#e9c29a", 0.45)),
    "saucer": dict(brand="middling", w=330, d=220, h=78, no="M 47", parts="26", skill=2, title="FLYING SAUCER", sub="WITH OUTBUILDING", note="Painting guide based on three witnesses", c1="#eaffb0", c2="#8fd02a", band="#142a2a",
                   paint=("Silver", "Grey", "Orange", "Timber"), haze=("#24424a", 0.3)),
    "haul_truck": dict(brand="shoganai", w=380, d=253, h=94, no="SG-08", parts="212", skill=5, title="QUARRY TRUCK", sub="LITTLE BROTHER", note="Instruction sheet is for a different model", c1=INK, c2=INK, band="#c23a22",
                       paint=("Yellow", "Rust", "Dark rust", "Glass"), haze=("#e6c096", 0.45)),
}


# ---------------------------------------------------------------- from render to painting

def painted(id_, haze, amount, W=1080, src=SRC, sat=1.24, con=1.16, name=None):
    im, z = Image.open("%s/%s.png" % (src, name or id_)).convert("RGB"), Image.open("%s/%s_z.png" % (src, name or id_)).convert("L")
    H = round(W * im.height / im.width)
    a, d = arr(im.resize((W, H), Image.LANCZOS)), arr(z.resize((W, H), Image.BILINEAR)) ** 2 * 1500
    f = (1 - np.exp(-np.maximum(d - 26, 0) / 190)) * amount * (d < 1420)
    a = a * (1 - f[..., None]) + np.array(rgb(haze)) / 255 * f[..., None]
    im = img(a)
    m = ss(5.0, 30.0, nd.gaussian_filter(d, 2.0))[..., None]
    o = arr(kuwahara(im, 2)) * (1 - m) + arr(kuwahara(im, 6, sharp=9)) * m
    lum = (o * (0.3, 0.59, 0.11)).sum(-1, keepdims=True)
    o = np.clip(lum + (o - lum) * sat, 0, 1)
    o = o + (con - 1) * 4 * (o - 0.5) * o * (1 - o)
    o = o * (1 + 0.05 * (lum - 0.45) * np.array((1.4, 0.4, -1.4))) + 0.02 * (1 - lum) ** 2 * np.array((0.0, 0.5, 1.2))
    b = 0.045 * (cloud(H, W, 26, 7, 4, 0.7, (0.4, 1.9)) - 0.5) + 0.03 * (cloud(H, W, 9, 9, 3, 0.7, (1.5, 0.6)) - 0.5)
    return img(o * (1 + b)[..., None])


def cutout(id_, src=SRC):
    im = Image.open("%s/%s_cut.png" % (src, id_)).convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox())
    al = im.getchannel("A")
    bg = Image.new("RGBA", im.size, (120, 112, 100, 255))
    bg.alpha_composite(im)
    o = arr(kuwahara(bg.convert("RGB"), 2))
    lum = o.mean(-1, keepdims=True)
    o = np.clip(lum + (o - lum) * 1.2, 0, 1)
    o = img(o + 0.55 * (o - 0.5) * o * (1 - o) * 4 * 0.5)
    o.putalpha(al)
    return o


def fitted(im, w, h):
    """Size of a picture that fills at most w x h."""
    k = min(w / im.width, h / im.height)
    return im.width * k, im.height * k


# ---------------------------------------------------------------- lettering

def logo(a, x, y, s, f, h, c1, c2, w=None, ang=0.0, skew=0.0, deep=8, step=0.22, dcol="#6d1d10", out=0.9, align="l", ocol=INK, track=0.0):
    """Title with a coloured block behind it and a fill that runs from c1 at the top to c2 at the bottom."""
    im, l, t, wd = a.word(s, f, h, "#ffffff", track)
    q = min(1.0, w * a.k / wd) if w else 1.0
    H = h * a.k
    pad = round((out + deep * step + 1) * a.k * 1.3)
    g = Image.new("L", (round(im.width * q) + 2 * pad, im.height + 2 * pad), 0)
    g.paste(im.getchannel("A").resize((round(im.width * q), im.height), Image.LANCZOS), (pad, pad))
    if skew:
        sh = math.tan(math.radians(skew))
        ex = int(abs(sh) * g.height)
        g = g.transform((g.width + ex, g.height), Image.AFFINE, (1, sh, -sh * (t + pad + H), 0, 1, 0), Image.BICUBIC)
    m = arr(g)
    fat = nd.distance_transform_edt(m < 0.5) / a.k
    o = np.clip((out - fat) * a.k + 0.5, 0, 1)
    d = np.zeros_like(o)
    for i in range(1, round(deep * step * a.k) + 1):
        d = np.maximum(d, np.pad(o, ((i, 0), (i, 0)))[:o.shape[0], :o.shape[1]])
    yy = np.clip((np.arange(m.shape[0]) - pad - t) / H, 0, 1)[:, None, None]
    fill = np.array(rgb(c1)) / 255 * (1 - ss(0.25, 0.95, yy)) + np.array(rgb(c2)) / 255 * ss(0.25, 0.95, yy)
    r = np.zeros(m.shape + (4,), np.float32)
    r[..., :3] = np.array(rgb(dcol)) / 255
    r[..., 3] = d
    for cc, mm_ in ((np.broadcast_to(np.array(rgb(ocol)) / 255, r[..., :3].shape), o), (np.broadcast_to(fill, r[..., :3].shape), m)):
        r[..., :3] = r[..., :3] * (1 - mm_[..., None]) + cc * mm_[..., None]
        r[..., 3] = np.maximum(r[..., 3], mm_)
    p = Image.fromarray((r * 255).astype(np.uint8), "RGBA")
    wd2 = wd * q
    off = {"l": 0, "c": wd2 / 2, "r": wd2}[align]
    if ang:
        cx, cy = pad + l * q + off, pad + t + H / 2
        R = int(max(p.size) * 2.2)
        big = Image.new("RGBA", (R, R), (0, 0, 0, 0))
        big.paste(p, (round(R / 2 - cx), round(R / 2 - cy)))
        big = big.rotate(ang, Image.BICUBIC)
        a._over(big, round(x * a.k - R / 2), round((y + h / 2) * a.k - R / 2))
    else:
        a._over(p, round(x * a.k - pad - l * q - off), round(y * a.k - pad - t))
    return wd2 / a.k


def roundel(a, x, y, r):
    a.oval(x, y, r, fill=INK)
    a.oval(x, y, r * 0.91, fill=GR)
    a.rect(x - r * 1.08, y - r * 0.38, r * 2.16, r * 0.76, INK, r * 0.07)
    a.text(x, y - r * 0.235, "KAPUT", "anton", r * 0.47, GR, w=r * 1.8, track=r * 0.02)
    a.text(x, y + r * 0.50, "FINE TOYS", "anton", r * 0.17, INK, w=r * 1.1, track=r * 0.02)


def plinth(a, x, y, h, col=PA, bg="#9a2d22"):
    """Pedestal and name, left edge at x; returns the width."""
    b = h * 0.86
    for yy, w in ((0.0, 1.0), (0.14, 0.80), (0.86, 1.0)):
        a.rect(x + (1 - w) * b / 2, y + yy * h, w * b, 0.14 * h, col)
    a.rect(x + 0.17 * b, y + 0.24 * h, 0.66 * b, 0.66 * h, col)
    a.text(x + b * 1.28, y + h * 0.02, "PLINTH", "bevan", h * 0.62, col, "l", track=h * 0.02)
    w = a.text(x + b * 1.30, y + h * 0.79, "MODEL CONSTRUCTION KITS", "barlow", h * 0.20, col, "l", track=h * 0.035)[1]
    return b * 1.3 + max(w, 0)


def middling(a, x, y, r):
    a.oval(x, y, r * 1.62, r * 0.80, fill="#1a1713")
    a.oval(x, y, r * 1.55, r * 0.73, fill="#e5b52c")
    a.oval(x, y, r * 1.47, r * 0.65, line="#1a1713", lw=r * 0.035)
    a.text(x, y - r * 0.36, "Middling", "oleo", r * 0.52, "#a32616", w=r * 2.5)
    a.text(x, y + r * 0.26, "ADEQUATE SINCE 1958", "barlow", r * 0.15, "#1a1713", track=r * 0.03, w=r * 1.8)


def shoganai(a, x, y, h):
    a.rect(x, y, h, h, "#c23a22")
    a.oval(x + h / 2, y + h / 2, h * 0.33, fill=PA)
    a.rect(x + h * 0.27, y + h * 0.43, h * 0.46, h * 0.14, "#c23a22")
    a.text(x + h * 1.22, y + h * 0.06, "SHOGANAI", "oswald", h * 0.50, INK, "l", track=h * 0.05, wght=700)
    a.text(x + h * 1.24, y + h * 0.76, "MODEL CO. LTD.  CANNOT BE HELPED", "barlow", h * 0.19, INK, "l", track=h * 0.02)


def skill(a, x, y, n, h, col=INK, bg=PA, on=RD):
    """SKILL LEVEL with five boxes, one of them filled."""
    a.text(x, y, "SKILL LEVEL", "barlow", h, col, "l", track=h * 0.05)
    x += a.word("SKILL LEVEL", "barlow", h, col, h * 0.05)[3] / a.k + h * 0.7
    for i in range(1, 6):
        s = h * 1.5
        a.rect(x, y - h * 0.25, s, s, on if i == n else None, 0, col, h * 0.10)
        a.text(x + s / 2, y, str(i), "barlow", h, bg if i == n else col)
        x += s + h * 0.25
    return x


def barcode(a, x, y, w, h, seed):
    r = np.random.default_rng(seed)
    a.rect(x, y, w, h, "#efe8d6")
    u = (w - 4) / 95
    p = x + 2
    while p < x + w - 2.6:
        q = u * r.integers(1, 4)
        a.rect(p, y + 1, q, h - 4.0, INK)
        p += q + u * r.integers(1, 4)
    a.text(x + w / 2, y + h - 2.4, "5 0%05d %05d %d" % (r.integers(1e5), r.integers(1e5), r.integers(10)), "type", 1.5, INK, w=w - 4)


def sticker(a, x, y, price, old=None, ang=0.0, col="#e8702a", note=None, w=25.0):
    """Dale's price gun."""
    b = Art(w, 15.5, a.px, None)
    b.rect(0, 0, w, 15.5, col, 0.8)
    b.text(w / 2, 1.6, "DALE'S HOBBY HOLE", "barlow", 1.9, INK, w=w - 3)
    b.line([(1.5, 4.6), (w - 1.5, 4.6)], INK, 0.25)
    b.text(w / 2, 6.2, price, "typeb", 4.6 if not note else 3.8, INK, w=w - 4)
    if old:
        b.line([(3, 9.4), (w - 3, 7.4)], "#1c1b22", 0.7)
    if note:
        b.text(w / 2, 11.9, note, "barlow", 1.9, INK, w=w - 3)
    a.paste(shadow(b), x, y, ang=ang)


def shadow(b, off=0.5, soft=0.35, k=0.45):
    """The thing with a small shadow under it, on a slightly larger sheet of its own."""
    al = arr(b.im.getchannel("A"))
    s = nd.gaussian_filter(np.pad(al, ((round(off * b.k), 0), (round(off * 0.6 * b.k), 0)))[:al.shape[0], :al.shape[1]], soft * b.k) * k
    o = Image.fromarray((np.dstack([np.zeros(al.shape + (3,)), s]) * 255).astype(np.uint8), "RGBA")
    o.alpha_composite(b.im)
    b.im = o
    b.d = ImageDraw.Draw(o)
    return b


def tape(a, x, y, s, w=60.0, h=17.0, ang=0.0, size=6.0, col="#cdb789"):
    """A strip of masking tape with something on it in marker."""
    b = Art(w, h, a.px, None)
    r = np.random.default_rng(len(s) + int(w))
    n = 9
    L = [(0.4 + r.uniform(0, 1.0), h * i / n) for i in range(n + 1)]
    R = [(w - 0.4 - r.uniform(0, 1.0), h * i / n) for i in range(n, -1, -1)]
    b.poly(L + R, col)
    al = b.im.getchannel("A")
    b.tint(lambda f: f * (0.92 + 0.14 * cloud(f.shape[0], f.shape[1], 14 * b.k / 4, 5, 5, 0.7, (4, 0.35)))[..., None])
    b.im.putalpha(al)
    rows = s.split("|")
    H = size * (1.45 * len(rows) - 0.45)
    for i, q in enumerate(rows):
        b.text(w / 2 + r.uniform(-1, 1), (h - H) / 2 + i * size * 1.45, q, "hand", size, "#1c1b22", w=w - 7, ang=r.uniform(-1, 1))
    a.paste(shadow(b), x, y, ang=ang)


# ---------------------------------------------------------------- the lids

def lid_kaput(id_, q, art, cut):
    w, d = q["w"], q["d"]
    a = Art(w, d, 6, PA)
    e, u = 4.2, w / 262                                                         # cream edge like on the hanging cards; u scales everything with the box
    f = Art(w - 2 * e, d - 2 * e, 6, PA)
    k = max(f.w / art.width, f.h / art.height)
    f.paste(art, (f.w - art.width * k) / 2, (f.h - art.height * k) / 2, art.width * k, art.height * k)
    H = 13.5 * u
    f.tint(lambda p: p * (1 - 0.42 * ss(0.42, 0.0, np.linspace(0, 1, p.shape[0]))[:, None, None] * ss(1.0, 0.25, np.linspace(0, 1, p.shape[1]))[None, :, None]))
    y0 = f.h - H
    f.poly([(0, y0 + 3 * u), (f.w, y0 - 3 * u), (f.w, f.h), (0, f.h)], INK)
    f.poly([(0, y0 + 3 * u), (f.w, y0 - 3 * u), (f.w, y0 - 1.6 * u), (0, y0 + 4.4 * u)], GR)
    x = 7 * u
    for s, col in (("1:64 SCALE", AM), (q["parts"] + (" PARTS" if q["parts"] != "1" else " PART"), PA), ("SKILL LEVEL %d" % q["skill"], PA), ("PAINT AND GLUE NOT INCLUDED", PA)):
        x += f.text(x, f.h - 7.4 * u, s, "anton", 3.9 * u, col, "l", track=0.18 * u)[1] + 4.2 * u
        if s[0] != "P":
            f.line([(x - 1.2 * u, f.h - 3.2 * u), (x + 0.4 * u, f.h - 8.0 * u)], GR, 0.5 * u)
            x += 3.4 * u
    f.text(f.w - 6 * u, f.h - 7.4 * u, "KIT " + q["no"], "anton", 3.9 * u, AM, "r", track=0.18 * u)
    t = f.word(q["title"], "racing", 24 * u, INK)[3] / f.k
    big = id_ == "big_earl"
    th = min(26 * u, 24 * u * (f.w * (0.70 if not big else 0.44)) / t)
    logo(f, 8 * u, 9 * u, q["title"], "racing", th, q["c1"], q["c2"], ang=2.4, skew=9, deep=9, step=0.20 * u, dcol=q["band"] if q["band"] != INK else "#5c160c", out=1.0 * u)
    y = 9 * u + th + 6.4 * u
    sw = f.word(q["sub"], "anton", 5.0 * u, PA, 0.35 * u)[3] / f.k
    f.poly([(9 * u, y + 0.8 * u), (9 * u + sw + 9 * u, y - 0.6 * u - sw * 0.02), (7.6 * u + sw + 9 * u, y + 8.4 * u - sw * 0.02), (7.6 * u, y + 9.8 * u)], q["band"])
    f.text(12.6 * u + sw / 2, y + 2.0 * u - sw * 0.01, q["sub"], "anton", 5.0 * u, PA, track=0.35 * u, ang=1.2)
    for i, s in enumerate(q["note"].split("|")):
        kw = dict(track=0.05 * u, stroke=0.35 * u, scol=INK)
        if id_ == "widowmaker":                                                 # the car is where the note would be
            f.text(f.w - 8 * u, y0 - 11 * u, s, "barlow", 4.3 * u, "#fff6e0", "r", **kw)
        else:
            f.text(9.5 * u, y + (12.4 + 6.6 * i) * u, s, "barlow", 4.3 * u, "#fff6e0", "l", **kw)
    if big:
        f.text(9.5 * u, y + 19.4 * u, "Stands 27 cm tall", "barlow", 4.3 * u, "#fff6e0", "l", track=0.05 * u, stroke=0.35 * u, scol=INK)
    roundel(f, f.w - 19 * u, 18.5 * u, 14 * u)
    m = Image.new("L", f.im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, m.width - 1, m.height - 1], 5 * u * f.k, 255)
    f.cut(m)
    a.paste(f, e, e)
    return a


def lid_plinth(id_, q, art, cut):
    w, d = q["w"], q["d"]
    a = Art(w, d, 6, PA)
    B = q["band"]
    if id_ == "telegraph_pole":                                                 # tall and narrow; it had to be
        a.rect(0, 0, w, 74, B)
        a.rect(0, 74, w, 2.2, AM)
        plinth(a, 12, 11, 16, PA)
        a.text(w / 2, 36, "TELEGRAPH", "bevan", 11.5, PA, w=w - 20)
        a.text(w / 2, 53, "POLE", "bevan", 11.5, PA, w=w - 20)
        k = (w - 10) / art.width
        ch = min(art.height * k, d - 74 - 58)
        c = art.crop((0, art.height - round(ch / k), art.width, art.height))
        a.paste(c, 5, 81, w - 10, ch)
        a.rect(5, 81, w - 10, ch, None, 0, INK, 0.5)
        y = 81 + ch + 7
        a.text(w / 2, y, "1:64 SCALE", "bevan", 6.2, B)
        a.text(w / 2, y + 11, "1 PART", "bevan", 6.2, B)
        a.text(w / 2, y + 22.6, q["note"], "oldb", 4.2, INK, w=w - 14)
        a.text(10, d - 9.2, "SERIES 1", "barlow", 3.4, INK, "l", track=0.3)
        a.text(w - 10, d - 9.2, "No. " + q["no"], "barlow", 3.4, INK, "r", track=0.3)
        return a
    u = d / 200
    H = 45 * u
    a.rect(0, 0, w, H, B)
    a.rect(0, H, w, 2.0 * u, AM)
    plinth(a, 10 * u, 8 * u, 17 * u, PA)
    a.text(w - 10 * u, 8.4 * u, q["title"], "bevan", 13.6 * u, PA, "r", track=0.5 * u)
    a.text(w - 10 * u, 28.6 * u, q["sub"], "barlow", 6.0 * u, AM, "r", track=0.9 * u)
    a.text(10.4 * u, 32.4 * u, "SERIES %s" % q["no"][0], "barlow", 4.6 * u, AM, "l", track=0.6 * u)
    x0, y0, W, D = 6 * u, H + 8 * u, w - 12 * u, d - H - 8 * u - 22 * u
    k = max(W / art.width, D / art.height)
    cw, ch = W / k, D / k
    t = {"last_ride": 0.72, "tank_wagon": 0.60}.get(id_, 0.5)
    c = art.crop((round((art.width - cw) / 2), round((art.height - ch) * t), round((art.width + cw) / 2), round((art.height - ch) * t + ch)))
    a.paste(c, x0, y0, W, D)
    a.rect(x0, y0, W, D, None, 0, INK, 0.6 * u)
    y = d - 15.5 * u
    a.text(x0 + 1, y, "1:64", "bevan", 8.4 * u, B, "l")
    a.text(x0 + 36 * u, y - 0.2 * u, "%s PARTS" % q["parts"], "barlow", 4.4 * u, INK, "l", track=0.3 * u)
    a.text(x0 + 36 * u, y + 5.6 * u, "Paint and cement not supplied", "barlow", 3.0 * u, INK, "l", track=0.1 * u)
    a.text(w - x0 - 1, y - 0.2 * u, q["note"], "oldb", 5.0 * u, INK, "r")
    a.text(w - x0 - 1, y + 6.8 * u, "Kit No. " + q["no"], "barlow", 3.0 * u, INK, "r", track=0.2 * u)
    return a


def lid_middling(id_, q, art, cut):
    w, d = q["w"], q["d"]
    u = w / 330
    a = Art(w, d, 6, INK)
    k = max(w / art.width, d / art.height)
    a.paste(art, (w - art.width * k) / 2, (d - art.height * k) / 2, art.width * k, art.height * k)
    a.tint(lambda p: p * (1 - 0.35 * ss(0.40, 0.0, np.linspace(0, 1, p.shape[0]))[:, None, None]) * (1 - 0.5 * ss(0.80, 1.0, np.linspace(0, 1, p.shape[0]))[:, None, None]))
    if id_ == "petrol_station":
        logo(a, 10 * u, 9 * u, q["title"], "bowl", 21 * u, q["c1"], q["c2"], w=w * 0.70, ang=1.5, deep=10, step=0.2 * u, dcol="#7a1f10", out=1.0 * u)
        logo(a, 12 * u, 39 * u, q["title2"], "bowl", 13 * u, "#fff2cf", "#fff2cf", ang=1.5, deep=8, step=0.18 * u, dcol="#7a1f10", out=0.9 * u)
    else:
        logo(a, 10 * u, 10 * u, "FLYING", "bowl", 21 * u, q["c1"], q["c2"], ang=2.0, deep=10, step=0.2 * u, dcol="#123c1c", out=1.0 * u)
        logo(a, 10 * u, 38 * u, "SAUCER", "bowl", 21 * u, q["c1"], q["c2"], ang=2.0, deep=10, step=0.2 * u, dcol="#123c1c", out=1.0 * u)
    y = d - 21 * u
    a.text(11 * u, y - 0.5 * u, q["sub"], "bowl", 7.0 * u, "#ffe98a", "l", stroke=0.5 * u, scol=INK)
    a.text(11 * u, y + 10.8 * u, q["note"], "barlow", 4.6 * u, "#fff6e0", "l", track=0.1 * u, stroke=0.3 * u, scol=INK)
    a.text(w - 11 * u, y - 0.5 * u, "1:64 SCALE", "bowl", 7.0 * u, "#ffe98a", "r", stroke=0.5 * u, scol=INK)
    a.text(w - 11 * u, y + 10.8 * u, "%s PIECES   KIT %s" % (q["parts"], q["no"]), "barlow", 4.6 * u, "#fff6e0", "r", track=0.1 * u, stroke=0.3 * u, scol=INK)
    middling(a, w - 36 * u, 24 * u, 17 * u)
    return a


def lid_shoganai(id_, q, art, cut):
    w, d = q["w"], q["d"]
    a = Art(w, d, 6, "#e6dfcf")
    shoganai(a, 12, 11, 17)
    a.text(w - 12, 12, "1/64 SCALE", "oswald", 7.4, INK, "r", wght=700, track=0.3)
    a.text(w - 12, 23.6, "PLASTIC CONSTRUCTION KIT", "barlow", 3.6, INK, "r", track=0.25)
    a.rect(0, 35, w, 1.1, "#c23a22")
    # the painting runs off to the right, the model stands on the bare box
    X = 118
    c = art.crop((round(art.width * 0.02), round(art.height * 0.10), round(art.width * 0.98), round(art.height * 0.90)))
    H = d - 36.1 - 52
    W = w - X
    k = max(W / c.width, H / c.height)
    c = c.crop((round(c.width - W / k), round((c.height - H / k) * 0.75), c.width, round((c.height - H / k) * 0.75 + H / k)))
    cw, ch = fitted(cut, w * 0.80, H * 1.12)
    a.paste(c, X, 36.1, W, H)
    a.text(12, 46, q["title"].split()[0], "oswald", 17.0, INK, "l", wght=700, w=100)
    a.text(12, 70, q["title"].split()[1], "oswald", 17.0, INK, "l", wght=700, w=100)
    a.text(12, 96, q["sub"].split()[0], "oswald", 7.2, "#c23a22", "l", wght=600, track=0.6)
    a.text(12, 108, q["sub"].split()[1], "oswald", 7.2, "#c23a22", "l", wght=600, track=0.6)
    a.lines(12, 126, ["MINING VEHICLE", "OUT OF ORDER SINCE 1971", "MODEL MAY BE FINISHED", "WITH OR WITHOUT WHEEL"], "barlow", 3.5, INK, 1.75, track=0.12)
    y = d - 52
    a.rect(0, y, w, 1.1, "#c23a22")
    bw = 60
    for i, (box, cap) in enumerate((((0.06, 0.05, 0.55, 0.62), "DUMP BODY WILL NOT GO DOWN"), ((0.36, 0.52, 0.72, 1.0), "SEPARATE REAR TYRES"), ((0.62, 0.10, 1.0, 0.62), "CABIN, NO SEAT"))):
        s = cut.crop((round(cut.width * box[0]), round(cut.height * box[1]), round(cut.width * box[2]), round(cut.height * box[3])))
        x = 12 + i * (bw + 6)
        a.rect(x, y + 6, bw, 34, "#c9bfa6")
        t = Art(bw, 34, 6, "#c9bfa6")
        k = max(bw / s.width, 34 / s.height)
        t.paste(s, (bw - s.width * k) / 2, (34 - s.height * k) / 2, s.width * k, s.height * k)
        a.paste(t, x, y + 6)
        a.rect(x, y + 6, bw, 34, None, 0, INK, 0.4)
        a.text(x, y + 43, cap, "barlow", 2.8, INK, "l", track=0.1)
    x = 12 + 3 * (bw + 6) + 6
    a.text(x, y + 7, "%s PARTS" % q["parts"], "oswald", 7.4, INK, "l", wght=700)
    a.text(x, y + 18.5, q["note"], "barlow", 3.9, "#c23a22", "l", track=0.05, w=w - x - 12)
    a.lines(x, y + 27, ["CEMENT AND PAINT ARE SOLD SEPARATELY.", "NOT A TOY.  ALSO NOT A TRUCK."], "barlow", 2.9, INK, 1.7, track=0.1)
    a.text(w - 12, y + 41.5, "KIT " + q["no"], "oswald", 4.4, INK, "r", wght=600)
    return a


# ---------------------------------------------------------------- the sides

def guide(a, q, cut, x, y, w, h, col, size=2.7):
    """The model from the side with letters and lines to its colours."""
    cw, ch = fitted(cut, w, h)
    a.paste(cut, x + (w - cw) / 2, y + (h - ch) / 2, cw, ch)
    return x + (w - cw) / 2, y + (h - ch) / 2, cw, ch


def keys(a, q, x, y, h, col, lead=1.75):
    for i, s in enumerate(q["paint"]):
        a.text(x, y + i * h * lead, "ABCD"[i], "barlow", h, col, "l")
        a.text(x + h * 1.5, y + i * h * lead, s, "barlow", h, col, "l", track=h * 0.03)


def sides(id_, q, art, cut):
    w, d, h = q["w"], q["d"], q["h"]
    if id_ == "telegraph_pole":
        w, d = d, w                                                             # its long side is the depth
    B, b = q["band"], q["brand"]
    out = []
    for L, kind in ((w, "long"), (d, "short")):
        lng = kind == "long"
        u = h / 60
        if b == "kaput":
            a = Art(L, h, 6, INK)
            k = L / art.width
            t = 0.62
            cy = max(0, min(art.height - h / k, art.height * t - h / k / 2))
            a.paste(art.crop((0, round(cy), art.width, round(cy + h / k))), 0, 0, L, h)
            a.tint(lambda p: p * 0.42 + np.array(rgb(B)) / 255 * 0.34)
            a.rect(0, h - 4.0 * u, L, 4.0 * u, GR)
            roundel(a, 25 * u, h * 0.47, 17.5 * u)
            x = 50 * u
            if lng:
                logo(a, x, 10 * u, q["title"], "racing", 15 * u, q["c1"], q["c2"], w=L * 0.42, skew=9, deep=6, step=0.2 * u, dcol="#160d08", out=0.8 * u)
                a.text(x, 32.4 * u, q["sub"], "anton", 4.2 * u, PA, "l", track=0.3 * u, w=L * 0.44)
                a.text(x, 41.2 * u, q["note"].replace("|", " "), "barlow", 3.5 * u, "#e8c98a", "l", track=0.05 * u, w=L * 0.44)
                a.text(x, 48.4 * u, "1:64   %s PARTS   KIT %s   SKILL LEVEL %d" % (q["parts"], q["no"], q["skill"]), "barlow", 3.0 * u, PA, "l", track=0.12 * u, w=L * 0.44)
                gx = x + L * 0.42 + 8 * u
                gw = L - gx - 34 * u
                cx, cy_, cw, ch = guide(a, q, cut, gx, 6 * u, gw, h - 16 * u, PA)
                keys(a, q, L - 31 * u, 9 * u, 3.3 * u, PA)
                barcode(a, L - 32 * u, h - 21.5 * u, 26 * u, 14 * u, len(id_) * 77 + 5)
            else:
                logo(a, x, 10 * u, q["title"], "racing", 15 * u, q["c1"], q["c2"], w=L - x - 8 * u, skew=9, deep=6, step=0.2 * u, dcol="#160d08", out=0.8 * u)
                a.text(x, 32.4 * u, q["sub"], "anton", 4.2 * u, PA, "l", track=0.3 * u, w=L - x - 8 * u)
                a.text(x, 42.0 * u, "1:64   %s PARTS   KIT %s" % (q["parts"], q["no"]), "barlow", 3.8 * u, "#e8c98a", "l", track=0.12 * u, w=L - x - 8 * u)
        elif b == "plinth":
            a = Art(L, h, 6, B)
            a.rect(0, h - 11 * u, L, 11 * u, PA)
            a.rect(0, h - 12.6 * u, L, 1.6 * u, AM)
            if lng:
                plinth(a, 9 * u, 9 * u, 17 * u, PA)
                a.text(9.4 * u, 34 * u, "SERIES %s   No. %s" % (q["no"][0], q["no"]), "barlow", 4.2 * u, AM, "l", track=0.4 * u)
                tx = L * 0.40 if id_ != "telegraph_pole" else L * 0.30
                tw = a.text(tx, 10.5 * u, q["title"], "bevan", 12.5 * u, PA, "l", w=L * 0.33 if id_ != "telegraph_pole" else L * 0.42)[1]
                a.text(tx, 30.5 * u, q["sub"], "barlow", 4.8 * u, AM, "l", track=0.6 * u, w=max(tw, 40))
                if id_ == "telegraph_pole":
                    c = cut.rotate(90, expand=True)
                    cw, ch = fitted(c, L * 0.24, h * 0.5)
                    a.paste(c, L - cw - 10 * u, 24 * u - ch / 2, cw, ch)
                else:
                    guide(a, q, cut, tx + tw + 5 * u, 4 * u, L - tx - tw - 12 * u, h - 20 * u, PA)
                a.text(9.4 * u, h - 7.6 * u, "1:64 SCALE   %s %s   PAINT AND CEMENT NOT SUPPLIED" % (q["parts"], "PARTS" if q["parts"] != "1" else "PART"), "barlow", 3.4 * u, INK, "l", track=0.25 * u)
                a.text(L - 9 * u, h - 8.2 * u, q["note"], "oldb", 4.2 * u, INK, "r")
            else:
                a.text(L / 2, 9 * u, q["title"], "bevan", 11.5 * u, PA, w=L - 16 * u)
                a.text(L / 2, 28.5 * u, q["sub"], "barlow", 4.6 * u, AM, track=0.6 * u, w=L - 16 * u)
                a.text(L / 2, 38 * u, "PLINTH   No. " + q["no"], "barlow", 3.8 * u, PA, track=0.5 * u, w=L - 16 * u)
                a.text(L / 2, h - 7.8 * u, "1:64 SCALE   %s %s" % (q["parts"], "PARTS" if q["parts"] != "1" else "PART"), "barlow", 3.8 * u, INK, track=0.3 * u)
        elif b == "middling":
            a = Art(L, h, 6, B)
            a.rect(0, 0, L, h, None, 0, "#e5b52c", 1.6 * u)
            t2 = (" " + q["title2"]) if q.get("title2") else ""
            if lng:
                middling(a, 31 * u, h * 0.40, 15 * u)
                a.text(31 * u, h * 0.70, "KIT " + q["no"], "barlow", 4.4 * u, "#e5b52c", track=0.4 * u)
                x = 62 * u
                tw = logo(a, x, 11 * u, q["title"] + t2, "bowl", 11.5 * u, q["c1"], q["c2"], w=L * 0.46, deep=5, step=0.2 * u, dcol="#0c0a08", out=0.7 * u)
                a.text(x, 30 * u, q["sub"], "bowl", 4.8 * u, "#fff2cf", "l", w=L * 0.46)
                a.text(x, 40 * u, q["note"], "barlow", 4.0 * u, "#e8c98a", "l", track=0.06 * u, w=L * 0.46)
                a.text(x, 48.4 * u, "1:64 SCALE   %s PIECES   PAINT AND CEMENT NOT INCLUDED" % q["parts"], "barlow", 2.9 * u, "#fff2cf", "l", track=0.12 * u, w=L * 0.46)
                gx = x + max(tw, L * 0.40) + 5 * u
                guide(a, q, cut, gx, 5 * u, L - gx - 34 * u, h - 10 * u, PA)
                keys(a, q, L - 31 * u, 9 * u, 3.3 * u, "#fff2cf")
                barcode(a, L - 32 * u, h - 19.5 * u, 26 * u, 14 * u, len(id_) * 77 + 5)
            else:
                middling(a, 28 * u, h * 0.47, 13.5 * u)
                x = 55 * u
                logo(a, x, 12 * u, q["title"], "bowl", 10.5 * u, q["c1"], q["c2"], w=L - x - 8 * u, deep=5, step=0.2 * u, dcol="#0c0a08", out=0.7 * u)
                a.text(x, 31 * u, (q.get("title2") + "  " if q.get("title2") else "") + q["sub"], "bowl", 4.6 * u, "#fff2cf", "l", w=L - x - 8 * u)
                a.text(x, 42 * u, "1:64   KIT " + q["no"], "barlow", 4.2 * u, "#e8c98a", "l", track=0.2 * u)
        else:
            a = Art(L, h, 6, "#e6dfcf")
            a.rect(0, h - 5, L, 5, "#c23a22")
            shoganai(a, 9, 9, 13)
            if lng:
                a.text(9, 32, q["title"], "oswald", 12.5, INK, "l", wght=700, w=L * 0.34)
                a.text(9, 50.5, q["sub"], "oswald", 6.0, "#c23a22", "l", wght=600, track=0.5)
                a.text(9, 63, q["note"], "barlow", 3.8, INK, "l", track=0.05)
                a.text(9, 72, "1/64 SCALE   %s PARTS   KIT %s" % (q["parts"], q["no"]), "barlow", 3.6, INK, "l", track=0.15)
                guide(a, q, cut, L * 0.40, 5, L * 0.42, h - 14, INK)
                keys(a, q, L - 52, 11, 4.0, INK)
                barcode(a, L - 52, h - 32, 40, 21, 419)
            else:
                a.text(9, 32, q["title"], "oswald", 12.5, INK, "l", wght=700, w=L * 0.48)
                a.text(9, 50.5, q["sub"], "oswald", 6.0, "#c23a22", "l", wght=600, track=0.5)
                a.text(9, 64, "1/64 SCALE   KIT " + q["no"], "barlow", 4.0, INK, "l", track=0.15)
                guide(a, q, cut, L * 0.54, 8, L * 0.42, h - 20, INK)
        out.append(a)
    return out


# ---------------------------------------------------------------- what the shop and the years did to them

def shop(id_, a, q):
    w, d = q["w"], q["d"]
    if id_ == "repo":
        sticker(a, w - 43, d - 47, "£14.99", True, -5)
        sticker(a, w - 38, d - 38.5, "£11.99", ang=4, col="#f0cf3a")
    elif id_ == "widowmaker":
        sticker(a, 14, d - 41, "£16.50", ang=6)
    elif id_ == "fat_tony":
        tape(a, 16, d - 48, "BOX DAMAGED|TONY FINE", 70, 21, 3, 5.4)
    elif id_ == "mr_drippy":
        sticker(a, w - 46, d - 45, "£13.00", ang=-4, col="#f0cf3a", note="NO REFUNDS")
    elif id_ == "low_life":
        sticker(a, 16, d - 40, "£15.99", ang=-3)
    elif id_ == "big_earl":
        tape(a, w - 118, d - 62, "SHOP DISPLAY.|DO NOT ASK.", 92, 28, 2.5, 7.4)
    elif id_ == "last_ride":
        tape(a, w - 92, d - 60, "HELD FOR FATHER MIKE", 80, 13, -2.5, 4.8)
    elif id_ == "tank_wagon":
        sticker(a, w - 40, 60, "£9.50", ang=5, col="#f0cf3a")
    elif id_ == "telegraph_pole":
        sticker(a, 15, 92, "£2.50", True, 4)
        sticker(a, 20, 101, "£1.00", ang=-3, col="#f0cf3a", note="LAST 140")
    elif id_ == "petrol_station":
        tape(a, 22, d - 74, "OPENED.|PROBABLY ALL THERE.", 100, 27, 2, 6.8)
    elif id_ == "saucer":
        sticker(a, w - 44, 62, "£12.00", ang=-6)
        tape(a, 16, d - 56, "CAME BACK. TWICE.", 74, 13.5, -2, 5.6)
    elif id_ == "haul_truck":
        sticker(a, w - 44, d - 84, "£24.99", True, 3)
        sticker(a, w - 40, d - 75, "£8.00", ang=-4, col="#f0cf3a", note="HEAVY")


def rub(a, seed, n=16):
    """What other boxes leave on a lid: fine scratches and a few dull patches."""
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, L, t = r.uniform(0, a.w), r.uniform(0, a.h), r.uniform(6, 60) * r.random() ** 0.5, r.normal(0.1, 0.5)
        p = [(x + L * u * math.cos(t + 0.10 * u), y + L * u * math.sin(t + 0.10 * u)) for u in np.linspace(0, 1, 7)]
        a.line(p, "#efe6d2", r.uniform(0.10, 0.26), a=r.uniform(0.12, 0.5))


WEAR = {"repo": (0.10, 0.25), "widowmaker": (0.28, 0.35), "fat_tony": (0.10, 0.25), "mr_drippy": (0.06, 0.2), "low_life": (0.08, 0.2), "big_earl": (0.12, 0.3), "last_ride": (0.12, 0.5),
        "tank_wagon": (0.20, 0.6), "telegraph_pole": (0.14, 0.5), "petrol_station": (0.10, 0.35), "saucer": (0.06, 0.3), "haul_truck": (0.08, 0.45)}


def main():
    arg = sys.argv[1:]
    src = arg[arg.index("--art") + 1] if "--art" in arg else SRC
    ids = [i for i in arg if i in KITS] or list(KITS)
    for i in ids:
        q = KITS[i]
        art, cut = painted(i, *q["haze"], src=src, W=1080 if q["w"] < 400 else 1280), cutout(i, src)
        lid = {"kaput": lid_kaput, "plinth": lid_plinth, "middling": lid_middling, "shoganai": lid_shoganai}[q["brand"]](i, q, art, cut)
        shop(i, lid, q)
        fade, yel = WEAR[i]
        s = 100 + list(KITS).index(i)
        rub(lid, 7 + list(KITS).index(i))
        lid.save("box_%s_top" % i, dict(seed=s, fade=fade, yellow=yel, dirt=0.09, edge=0.40, scuffs=0.0, grain=0.012, rings=[(q["w"] * 0.72, q["d"] * 0.60, 38)] if i in ("fat_tony", "haul_truck") else ()))
        for a, k in zip(sides(i, q, art, cut), ("long", "short")):
            a.save("box_%s_%s" % (i, k), dict(seed=s + 40, fade=fade * 0.7, yellow=yel, dirt=0.12, edge=0.35, scuffs=0.0, grain=0.012))
        print("PAINTED", i, flush=True)


if __name__ == "__main__":
    main()
