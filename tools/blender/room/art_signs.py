"""Everything written or printed in the room: labels, plates, posters on one sheet, lit glass on another. Also the rug, cardboard and
pegboard.

usage: python -I art_signs.py       writes game/assets/room/signs/*.png, textures/room_{rug,card,peg}/ and atlas.json (places on the sheets)"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FONTS = os.path.join(ROOT, ".cache", "dl", "fonts")
SIGNS = os.path.join(os.environ.get("ROOM_OUT") or os.path.join(ROOT, ".cache", "room_env", "stage"), "signs")
TEX = os.path.join(os.environ.get("ROOM_OUT") or os.path.join(ROOT, ".cache", "room_env", "stage"), "textures")
FN = {"anton": "anton/Anton-Regular.ttf", "gothic": "leaguegothic/LeagueGothic[wdth].ttf", "bebas": "bebasneue/BebasNeue-Regular.ttf", "alfa": "alfaslabone/AlfaSlabOne-Regular.ttf",
      "racing": "racingsansone/RacingSansOne-Regular.ttf", "oleo": "oleoscript/OleoScript-Bold.ttf", "bowlby": "bowlbyone/BowlbyOne-Regular.ttf", "passion": "passionone/PassionOne-Bold.ttf",
      "stencil": "stardosstencil/StardosStencil-Bold.ttf", "barlow": "BarlowCondensed-Bold.ttf", "medium": "BarlowCondensed-Medium.ttf", "lobster": "lobster/Lobster-Regular.ttf",
      "marker": "PermanentMarker-Regular.ttf", "hand": "gochihand/GochiHand-Regular.ttf", "brush": "caveatbrush/CaveatBrush-Regular.ttf", "lime": "limelight/Limelight-Regular.ttf",
      "type": "courierprime/CourierPrime-Regular.ttf", "road": "overpass/Overpass[wght].ttf", "rye": "rye/Rye-Regular.ttf", "playfair": "playfairdisplaysc/PlayfairDisplaySC-Black.ttf",
      "monoton": "monoton/Monoton-Regular.ttf", "yester": "yesteryear/Yesteryear-Regular.ttf"}
S = 2
_f = {}


def font(n, s):
    k = (n, int(s))
    if k not in _f:
        p = os.path.join(FONTS, FN[n])
        if not os.path.exists(p):
            d = os.path.join(FONTS, os.path.dirname(FN[n]))
            p = os.path.join(d, next(q for q in os.listdir(d) if q.endswith(".ttf")))
        _f[k] = ImageFont.truetype(p, max(4, int(s)))
    return _f[k]


def H(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + ((a,) if a is not None else ())


def noise(w, h, cell, rng, oct=4, st=(1, 1)):
    out = np.zeros((h, w), np.float32)
    a = 1.0
    for _ in range(oct):
        g = rng.random((max(2, int(h / cell / st[1]) + 2), max(2, int(w / cell / st[0]) + 2))).astype(np.float32)
        out += a * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))
        a *= 0.55
        cell = max(1, cell / 2)
    return (out - out.min()) / (out.max() - out.min() + 1e-6)


class C:
    """Canvas in finished pixels, drawn twice as big."""

    def __init__(s, w, h, bg=None):
        s.w, s.h = w, h
        s.im = Image.new("RGBA", (w * S, h * S), H(bg) if bg else (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)

    def rect(s, x0, y0, x1, y1, c=None, line=None, w=1, r=0):
        s.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], r * S, fill=H(c) if c else None, outline=H(line) if line else None, width=int(w * S))

    def oval(s, x0, y0, x1, y1, c=None, line=None, w=1):
        s.d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=H(c) if c else None, outline=H(line) if line else None, width=int(w * S))

    def line(s, pts, c, w=1):
        s.d.line([(p[0] * S, p[1] * S) for p in pts], fill=H(c), width=int(w * S), joint="curve")

    def poly(s, pts, c):
        s.d.polygon([(p[0] * S, p[1] * S) for p in pts], fill=H(c))

    def text(s, t, x0, y0, x1, y1, f="anton", c="1b1a18", a="mm", rot=0.0, out=None, ow=0, size=None):
        W, HH = (x1 - x0) * S, (y1 - y0) * S
        q = font(f, 100)
        b = s.d.textbbox((0, 0), t, font=q)
        k = 100 * min(W / max(1, b[2] - b[0]), HH / max(1, b[3] - b[1]))
        if size:
            k = min(k, size * S)
        q = font(f, k)
        b = s.d.textbbox((0, 0), t, font=q)
        w, h = b[2] - b[0], b[3] - b[1]
        x = x0 * S + {"l": 0, "m": (W - w) / 2, "r": W - w}[a[0]]
        y = y0 * S + {"t": 0, "m": (HH - h) / 2, "b": HH - h}[a[1]]
        if rot:
            t2 = Image.new("RGBA", (int(w + 40), int(h + 40)), (0, 0, 0, 0))
            ImageDraw.Draw(t2).text((20 - b[0], 20 - b[1]), t, font=q, fill=H(c), stroke_width=int(ow * S), stroke_fill=H(out) if out else None)
            t2 = t2.rotate(rot, Image.BICUBIC, expand=True)
            s.im.alpha_composite(t2, (max(0, int(x + w / 2 - t2.width / 2)), max(0, int(y + h / 2 - t2.height / 2))))
            s.d = ImageDraw.Draw(s.im)
        else:
            s.d.text((x - b[0], y - b[1]), t, font=q, fill=H(c), stroke_width=int(ow * S), stroke_fill=H(out) if out else None)

    def done(s):
        return np.asarray(s.im.resize((s.w, s.h), Image.LANCZOS), np.float32)


def age(a, seed, fade=.12, dirt=.35, edge=.6, yellow=.5, scratch=.3):
    """Time, smoke and fingers. Only the colour changes, alpha stays."""
    rng = np.random.default_rng(seed)
    h, w = a.shape[:2]
    c = a[..., :3]
    l = c.mean(2, keepdims=True)
    c = c * (1 - fade) + (l * .7 + 50) * fade
    c = c * (1 - yellow * np.array([.06, .16, .38]))
    n = noise(w, h, max(20, min(w, h) / 3), rng)[..., None]
    c = c * (1 - dirt * np.clip(n - .35, 0, 1) * 1.1)
    yy, xx = np.mgrid[0:h, 0:w]
    e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)).astype(np.float32)
    k = np.exp(-e / (min(w, h) * .05 + 1)) * edge * noise(w, h, 12, rng)
    c = c * (1 - .6 * k[..., None])
    s = np.clip(noise(w, h, 6, rng, 3, (6, .6)) - .84, 0, 1) * 6 * scratch
    c = c * (1 - s[..., None]) + np.array([120, 112, 96]) * s[..., None]
    a = a.copy()
    a[..., :3] = np.clip(c, 0, 255)
    return a


def chip(a, seed, amount=.35, cell=9):
    """Paint or print flaked off: alpha goes in places."""
    rng = np.random.default_rng(seed)
    n = noise(a.shape[1], a.shape[0], cell, rng, 4) * .6 + noise(a.shape[1], a.shape[0], cell * 9, rng, 2) * .4
    a = a.copy()
    a[..., 3] *= np.clip((n - amount) * 9, 0, 1)
    return a


ITEMS = {}          # name: (picture, metres wide, sheet)


def put(name, a, metres, sheet="room"):
    ITEMS[name] = (a, metres, sheet)


def tape(name, t, seed, col="cdbb8c", w=None, f="marker", ink="1d1b1a"):
    """A strip of masking tape with something written on it, 24 mm high."""
    h = 60
    tw = font(f, 38).getlength(t)
    w = w or int(max(90, tw + 46))
    c = C(w, h, col)
    c.text(t, 16, 11, w - 16, 49, f, ink, rot=random.Random(seed).uniform(-1.2, 1.2), size=38)
    a = age(c.done(), seed, .05, .30, .5, .35, .1)
    rng = np.random.default_rng(seed)
    y = np.arange(h)
    for side in (0, 1):
        j = (noise(4, h, 5, rng, 3)[:, 1] * 9).astype(int)
        for i in y:
            if side == 0:
                a[i, :j[i], 3] = 0
            else:
                a[i, w - 1 - j[i]:, 3] = 0
    a[..., :3] *= (.93 + .1 * noise(w, h, 4, rng, 2, (12, .5)))[..., None]
    put(name, a, w / 2500)


def scrawl(name, t, m, seed, ink="1b1a19", f="marker", h=96):
    """Marker straight on cardboard: letters only."""
    lines = t.split("|")
    w = int(max(font(f, 60).getlength(q) for q in lines) + 30)
    c = C(w, h * len(lines))
    for i, q in enumerate(lines):
        c.text(q, 10, h * i + 14, w - 10, h * (i + 1) - 14, f, ink, rot=random.Random(seed + i).uniform(-1.5, 1.5), size=60)
    put(name, chip(c.done(), seed, .16, 7), m)


def plate(name, w, h, bg, lines, m, seed, line=None, r=8, screws=True, **k):
    c = C(w, h)
    c.rect(0, 0, w - 1, h - 1, bg, r=r)
    if line:
        c.rect(6, 6, w - 7, h - 7, None, line, 3, r=max(1, r - 3))
    for (t, x0, y0, x1, y1, f, col) in lines:
        c.text(t, x0 * w, y0 * h, x1 * w, y1 * h, f, col)
    if screws:
        for x, y in ((14, 14), (w - 14, 14), (14, h - 14), (w - 14, h - 14)):
            c.oval(x - 5, y - 5, x + 5, y + 5, "6a655a")
            c.line([(x - 4, y - 2), (x + 4, y + 2)], "24211d", 1.5)
    a = age(c.done(), seed, **k)
    put(name, a, m)


def unlit():
    for i, (n, t) in enumerate((("ron", "RON"), ("svet", "SVETLANA"), ("pat", "PAT"), ("terry", "TERRY"), ("denise", "DENISE"), ("kev", "KEV"), ("marcus", "MARCUS"), ("father", "FR. MIKE"), ("dale", "DALE'S. HANDS OFF"),
                                ("lean", "DO NOT LEAN"), ("mains", "MAINS"), ("notmains", "NOT MAINS"), ("what", "?"), ("wife", "WIFE'S SIDE (HISTORIC)"), ("lamp", "LAMP"), ("fridge", "FRIDGE"), ("desert", "DESERT"),
                                ("dont", "DON'T"), ("ask", "ASK DALE"), ("dead", "DEAD"), ("dead2", "ALSO DEAD"), ("ok", "OK (WAS)"), ("live", "LIVE. PROBABLY"), ("moles", "MIND YOUR KNEES"), ("since", "SINCE 2006"),
                                ("volts", "240 V"), ("volts2", "MORE V"), ("north", "NORTH"), ("fuse", "FUSE No. 9"), ("onoff", "ON            OFF"), ("glue", "WET GLUE 2009"), ("spare", "SPARE"), ("borrowed", "BORROWED"),
                                ("heat", "HEATER: NO"), ("mic", "MIC 1 OF 1"), ("caps", "CAPS IN HERE"), ("pay", "PAY FIRST"), ("wasps", "DOES NOT DO WASPS"))):
        tape("t_" + n, t, 40 + i, ("cdbb8c", "c9b27c", "d3c6a0", "b9a876")[i % 4])
    for i, (n, t, m) in enumerate((("vhs", "VHS", .16), ("trees", "TREES|1:64", .24), ("trees2", "TREES|(SAD)", .24), ("xmas", "XMAS DECS", .30), ("divorce", "DIVORCE|(PAPERS)", .30), ("divorce2", "DIVORCE|(OTHER)", .28), ("misc", "MISC", .18),
                                   ("misc2", "MISC MISC", .28), ("sheep", "SHEEP|SPARE", .24), ("rocks", "ROCKS", .22), ("men", "LITTLE MEN|NO LEGS", .34), ("legs", "LEGS", .16), ("tax", "TAX 98-04", .28), ("lids", "LIDS", .16),
                                   ("mums", "MUM'S", .20), ("do_not", "DO NOT|OPEN", .24), ("opened", "I OPENED IT", .28), ("fences", "FENCES", .22), ("bingo", "BINGO BALLS|(NO 57)", .36), ("clear", "HOUSE|CLEARANCE", .34), ("batteries", "BATTERIES", .30), ("keep", "KEEP?", .18))):
        scrawl("m_" + n, t, m, 90 + i)
    plate("danger", 300, 200, "caa21e", [("DANGER", .1, .07, .9, .40, "anton", "1b1a18"), ("415 VOLTS", .1, .44, .9, .70, "anton", "1b1a18"), ("IT WAS LIKE THIS WHEN WE GOT IT", .08, .77, .92, .91, "barlow", "1b1a18")], .15, 1, "1b1a18")
    plate("flies", 420, 84, "b9ad8c", [("LAST FLIGHT", .05, .12, .60, .88, "anton", "2a2925"), ("INSECT KILLER", .64, .16, .95, .50, "barlow", "8a1a10"), ("MODEL 1 (OF 1)", .64, .54, .95, .86, "barlow", "2a2925")], .20, 6)
    plate("switch", 340, 90, "1c1a18", [("MAIN SWITCH", .08, .2, .92, .8, "bebas", "d8cba8")], .13, 2, "a89878")
    plate("days", 460, 330, "e0d3b0", [("DAYS SINCE LAST INCIDENT", .06, .07, .94, .24, "bebas", "8a1a10"), ("0", .30, .27, .70, .80, "anton", "1b1a18"), ("BEST SO FAR: 2", .1, .84, .9, .94, "barlow", "1b1a18")], .36, 3, "8a1a10")
    plate("exit", 520, 180, "1d5a34", [("FIRE EXIT", .06, .16, .94, .62, "barlow", "ddd2b2"), ("PUSH BAR. THEN SHOULDER.", .06, .70, .94, .90, "barlow", "ddd2b2")], .50, 4, "ddd2b2")
    plate("smoking", 300, 330, "ded1ae", [("NO SMOKING", .06, .70, .94, .86, "barlow", "8a1a10"), ("AFTER 9 PM: SMOKING", .08, .885, .92, .955, "medium", "1b1a18")], .26, 5, "8a1a10", yellow=1.0)
    c = C(300, 330)
    c.oval(55, 18, 245, 208, None, "a02014", 20)
    c.rect(90, 104, 196, 122, "d8cba4")
    c.rect(196, 104, 214, 122, "c0641c")
    c.line([(84, 48), (216, 178)], "a02014", 18)
    a, b = ITEMS["smoking"][0], age(c.done(), 6, yellow=1.0)
    k = b[..., 3:] / 255
    a[..., :3] = a[..., :3] * (1 - k) + b[..., :3] * k
    plate("office", 420, 120, "2a2622", [("OFFICE", .1, .14, .9, .66, "playfair", "c9a24e"), ("KNOCK AND LEAVE", .2, .72, .8, .88, "medium", "c9a24e")], .30, 7, "c9a24e")
    plate("refunds", 560, 220, "e2d6b4", [("NO REFUNDS.  NO RETURNS.", .05, .10, .95, .42, "anton", "8a1a10"), ("NO EYE CONTACT.", .05, .50, .95, .82, "anton", "1b1a18")], .52, 8, None, r=3, screws=False, yellow=.9)
    plate("paint", 420, 150, "20304a", [("SHOPLIFTERS WILL BE", .06, .12, .94, .44, "bebas", "ded1ae"), ("PAINTED", .06, .48, .94, .88, "bebas", "ded1ae")], .34, 9, "ded1ae")
    plate("ext", 170, 260, "a51c10", [("WATER", .1, .08, .9, .26, "anton", "e8dcb8"), ("FOR FIRES AND TEA", .06, .32, .94, .40, "barlow", "e8dcb8"), ("1. PULL PIN", .1, .52, .9, .60, "medium", "e8dcb8"), ("2. AIM AT KEV", .1, .64, .9, .72, "medium", "e8dcb8"), ("3. STAND BACK", .1, .76, .9, .84, "medium", "e8dcb8")], .11, 10, None, r=2, screws=False)
    plate("serial", 260, 110, "6d6a62", [("PALAIS BINGO & SOCIAL", .06, .12, .94, .40, "barlow", "15130f"), ("EST. 1961   CLOSED 2004", .06, .50, .94, .70, "medium", "15130f"), ("SER. No. 00088", .06, .76, .94, .90, "medium", "15130f")], .09, 11, "15130f")
    plate("push", 210, 80, "8f7a3c", [("PUSH", .1, .16, .9, .84, "playfair", "1d1810")], .13, 12, "1d1810")
    plate("coin", 200, 110, "9c1c12", [("10p", .08, .1, .55, .9, "anton", "eadcb0"), ("OR|".strip("|"), .60, .16, .92, .44, "barlow", "eadcb0"), ("£1", .60, .5, .92, .9, "anton", "eadcb0")], .08, 13, "eadcb0", screws=False)
    # house rules, by hand
    c = C(520, 720, "e4d9b8")
    c.text("THE TABLE. RULES.", 26, 26, 494, 92, "marker", "a01c10")
    c.line([(26, 104), (490, 98)], "a01c10", 5)
    for i, q in enumerate(("1. THURSDAYS ONLY", "2. NO LEANING", "3. IF IT MOVES, SHOOT IT", "4. IF IT IS MINE, DON'T", "5. NO LIQUIDS NEAR 1987", "6. BATTERIES ARE NOT TOYS", "7. LOSERS HOOVER", "8. DISPUTES: FLOOR SIDE", "9. THERE IS NO RULE 9", "10. SEE RULE 2")):
        c.text(q, 30, 122 + i * 56, 490, 164 + i * 56, "marker", "1d1b1a", "lm", random.Random(i).uniform(-.8, .8), size=38)
    c.text("DALE", 330, 672, 480, 712, "marker", "24408a", "rm", 3)
    put("rules", age(c.done(), 14, .06, .35, .8, .8, .15), .58)
    # league
    c = C(900, 640, "22302a")
    c.rect(0, 0, 899, 639, None, "5a4128", 26)
    c.text("THURSDAY LEAGUE", 60, 44, 840, 104, "brush", "ded8c4")
    c.line([(60, 116), (840, 112)], "cfc8b2", 3)
    c.text("CARS LOST", 520, 124, 660, 152, "brush", "cfc8b2")
    c.text("PAID", 740, 124, 830, 152, "brush", "cfc8b2")
    r = random.Random(4)
    for i, (n, k, p) in enumerate((("RON", 23, "NO"), ("SVETLANA", 4, "YES"), ("PAT", 17, "SAYS SO"), ("TERRY", 31, "NO"), ("DENISE", 9, "YES"), ("KEV", 40, "KEV"), ("MARCUS", 12, "IN KIND"), ("FR. MIKE", 7, "FORGIVEN"))):
        y = 160 + i * 54
        c.text(n, 70, y, 330, y + 40, "brush", "e4dcc4", "lm", r.uniform(-1, 1), size=44)
        x = 360
        for j in range(k):
            if j % 5 == 4:
                c.line([(x - 40, y + 34), (x - 2, y + 6)], "ded8c4", 3)
                x += 12
            else:
                c.line([(x + r.uniform(-1, 1), y + 5), (x + r.uniform(-2, 2), y + 36)], "ded8c4", 3)
                x += 10
        c.text(p, 730, y, 850, y + 38, "brush", "d8b04a" if p == "NO" else "ded8c4", "lm", r.uniform(-2, 2), size=34)
    a = c.done()
    n = noise(900, 640, 60, np.random.default_rng(9), 4, (3, 1))[..., None]
    a[30:-30, 30:-30, :3] = (a[..., :3] * .86 + 40 * n)[30:-30, 30:-30]
    put("league", a, 1.10)
    # dartboard
    c = C(600, 600)
    c.oval(0, 0, 599, 599, "161412")
    seg = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]

    def ring(r0, r1, a0, a1, col):
        p = [(300 + r1 * math.sin(math.radians(q)), 300 - r1 * math.cos(math.radians(q))) for q in np.linspace(a0, a1, 7)]
        p += [(300 + r0 * math.sin(math.radians(q)), 300 - r0 * math.cos(math.radians(q))) for q in np.linspace(a1, a0, 7)]
        c.poly(p, col)
    for i in range(20):
        a0, a1 = i * 18 - 9, i * 18 + 9
        k = i % 2
        ring(20, 226, a0, a1, "17150f" if not k else "cdb98a")
        ring(136, 148, a0, a1, "9a2418" if not k else "2c5c38")
        ring(214, 226, a0, a1, "9a2418" if not k else "2c5c38")
        q = math.radians(i * 18)
        c.text(str(seg[i]), 300 + 258 * math.sin(q) - 20, 300 - 258 * math.cos(q) - 17, 300 + 258 * math.sin(q) + 20, 300 - 258 * math.cos(q) + 17, "barlow", "c9bd9c")
        q = math.radians(i * 18 - 9)
        c.line([(300 + 20 * math.sin(q), 300 - 20 * math.cos(q)), (300 + 226 * math.sin(q), 300 - 226 * math.cos(q))], "8d8878", 1.6)
    for q in (20, 136, 148, 214, 226):
        c.oval(300 - q, 300 - q, 300 + q, 300 + q, None, "8d8878", 1.6)
    c.oval(280, 280, 320, 320, "2c5c38", "8d8878", 1.6)
    c.oval(291, 291, 309, 309, "9a2418")
    a = age(c.done(), 15, .06, .3, .2, .5, .1)
    rng = np.random.default_rng(3)
    for _ in range(420):
        x, y = 300 + rng.normal() * 85, 300 + rng.normal() * 85 - 30
        a[int(y):int(y) + 2, int(x):int(x) + 2, :3] *= .25
    put("darts", a, .455)
    c = C(300, 640, "1c211e")
    c.rect(0, 0, 299, 639, None, "4a3420", 16)
    c.text("HOME", 34, 34, 140, 66, "brush", "d8d0ba")
    c.text("AWAY", 164, 34, 268, 66, "brush", "d8d0ba")
    for x, v in ((40, (501, 441, 381, 380, 379)), (170, (501, 501, 501, 498, "BAR"))):
        for i, q in enumerate(v):
            c.text(str(q), x, 86 + i * 62, x + 90, 128 + i * 62, "brush", "d8d0ba", "mm", 0, size=46)
            if i < len(v) - 1:
                c.line([(x + 8, 110 + i * 62), (x + 84, 104 + i * 62)], "bfb8a4", 3)
    c.text("RON OWES 4 PINTS", 30, 470, 270, 510, "brush", "d8b04a", rot=-3)
    c.text("AND A DOOR", 50, 530, 250, 566, "brush", "d8b04a", rot=-2)
    put("chalk", age(c.done(), 16, .05, .2, .2, .1, .3), .34)
    # plan of the table: real contour lines
    f = os.path.join(ROOT, "game", "maps", "desert", "height.f32")
    hgt = np.fromfile(f, np.float32).reshape(449, 449)
    hh = ndi.zoom(ndi.gaussian_filter(hgt, 2.0), 1000 / 449, order=1)[:1000, :1000]
    ln = np.zeros_like(hh)
    for st, w in ((1.5, .45), (7.5, 1.0)):
        q = np.floor(hh / st)
        e = (np.abs(np.diff(q, axis=0, append=q[-1:])) + np.abs(np.diff(q, axis=1, append=q[:, -1:])) > 0).astype(np.float32)
        ln = np.maximum(ln, ndi.gaussian_filter(e, .5) * w * 1.6)
    c = C(1300, 1000, "1d3a5e")
    for i in range(27):
        c.line([(i * 50, 0), (i * 50, 999)], "2b4c74", 1)
        c.line([(0, i * 50), (1299, i * 50)], "2b4c74", 1)
    a = c.done()
    k = np.clip(ln, 0, 1)[..., None][:, :960] * .85
    a[20:980, 20:980, :3] = a[20:980, 20:980, :3] * (1 - k[20:980]) + np.array([206, 214, 210]) * k[20:980]
    c.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").resize((1300 * S, 1000 * S), Image.BICUBIC)
    c.d = ImageDraw.Draw(c.im)
    c.rect(18, 18, 982, 982, None, "d2d8d2", 3)
    c.rect(1000, 18, 1282, 982, None, "d2d8d2", 3)
    c.text("THE TABLE", 1014, 40, 1268, 100, "bebas", "dfe2d8")
    c.text("SHEET 114 OF 114", 1014, 108, 1268, 132, "barlow", "dfe2d8")
    c.text("SCALE 1:64", 1014, 142, 1268, 166, "barlow", "dfe2d8")
    for i, (q, col) in enumerate((("FINAL", "dfe2d8"), ("FINAL 2", "dfe2d8"), ("FINAL (NEW)", "dfe2d8"), ("MORE ROCKS", "e8b23a"), ("SHE SAYS NO", "e8b23a"), ("SHE HAS LEFT", "e8b23a"), ("MORE ROCKS", "e8b23a"))):
        c.text(q, 1016, 210 + i * 58, 1266, 250 + i * 58, "marker" if i > 2 else "type", col, "lm", 0 if i < 3 else random.Random(i).uniform(-3, 3), size=40)
    c.text("DRAWN: D.   CHECKED: D.", 1014, 900, 1268, 924, "barlow", "dfe2d8")
    c.text("APPROVED: NOBODY", 1014, 936, 1268, 960, "barlow", "dfe2d8")
    for (x, y, q) in ((300, 330, "MOVE THIS?"), (610, 720, "GOOD"), (420, 560, "TOO MANY CACTI. NO SUCH THING"), (700, 200, "FALLS OFF HERE")):
        c.text(q, x, y, x + 300, y + 32, "marker", "e8b23a", "lm", 4, size=30)
    c.oval(280, 300, 470, 420, None, "e8b23a", 4)
    put("plan", age(c.done(), 17, .10, .35, .7, .35, .3), 1.24)
    # frequency pegs
    c = C(700, 260, "cbbd96")
    c.text("27 MHz. TAKE YOUR PEG. NO PEG, NO DRIVE. NO DRIVE, NO SULKING.", 20, 14, 680, 48, "barlow", "1b1a18")
    for i, (q, col) in enumerate((("BROWN", "5a3a20"), ("RED", "9a2014"), ("ORANGE", "c8641c"), ("YELLOW", "c8a020"), ("GREEN", "2f6a3a"), ("BLUE", "26508a"), ("KEV", "77716a"), ("DO NOT USE", "1b1a18"))):
        x = 20 + i * 84
        c.rect(x, 62, x + 72, 128, col)
        c.text(q, x + 2, 136, x + 70, 156, "barlow", "1b1a18")
    put("pegs", age(c.done(), 18, .08, .3, .7, .6, .2), .62)
    # calendar
    c = C(360, 520, "e0d6b8")
    c.rect(0, 0, 359, 250, "5f7a80")
    c.poly([(0, 250), (0, 170), (90, 120), (180, 180), (260, 100), (359, 160), (359, 250)], "4c5a3c")
    c.poly([(150, 250), (190, 170), (210, 170), (290, 250)], "8c8674")
    c.text("ROUNDABOUTS OF THE NORTH", 14, 10, 346, 36, "barlow", "ece2c4")
    c.text("DECEMBER", 14, 262, 346, 304, "bebas", "8a1a10")
    for i in range(31):
        x, y = 14 + (i + 3) % 7 * 48, 318 + (i + 3) // 7 * 38
        c.text(str(i + 1), x, y, x + 40, y + 26, "barlow", "8a1a10" if (i + 3) % 7 == 3 else "1b1a18")
        if (i + 3) % 7 == 3:
            c.oval(x - 2, y - 6, x + 42, y + 32, None, "26408a", 3)
    put("calendar", age(c.done(), 19, .1, .3, .6, .7, .1), .30)
    # papers
    for i in range(4):
        c = C(210, 297, ("e4dcc2", "dcd4bc", "e6dcb4", "d8d6cc")[i])
        r = random.Random(60 + i)
        head = ("INVOICE", "FINAL DEMAND", "DEAR DALE", "COUNCIL NOTICE")[i]
        c.text(head, 16, 16, 194, 44, "barlow", ("1b1a18", "a01c10", "1b1a18", "1b1a18")[i], "lm")
        for j in range(18):
            y = 60 + j * 11
            c.line([(16, y), (16 + r.uniform(80, 178), y)], "57534a", 1.4)
        if i == 1:
            c.text("PAID?  NO", 40, 170, 190, 215, "marker", "26408a", rot=14)
        c.oval(110, 190, 176, 256, None, "8d6a3a", 4)
        put("paper%d" % i, age(c.done(), 61 + i, .05, .25, .5, .5, .0), .21)
    # floor lettering, stencilled in white and walked on
    c = C(1200, 220)
    c.text("DISPUTES", 6, 10, 1194, 210, "stencil", "c8bea2")
    put("disputes", chip(c.done(), 20, .37, 14), 2.2)
    c = C(700, 110)
    c.text("ONE AT A TIME (OR NOT)", 6, 10, 694, 100, "stencil", "c8bea2")
    put("onetime", chip(c.done(), 21, .37, 11), 1.15)
    # office lettering in gold on frosted glass
    c = C(460, 190)
    c.text("D. PRITCHARD", 10, 12, 450, 76, "playfair", "a47c34")
    c.text("PROPRIETOR", 70, 98, 390, 140, "playfair", "a47c34")
    put("door", chip(c.done(), 22, .22, 8), .50)
    c = C(360, 360)                                    # clock without hands
    c.oval(0, 0, 359, 359, "d9cda8", "2a2621", 10)
    for i in range(60):
        q = math.radians(i * 6)
        r0 = 150 if i % 5 else 142
        c.line([(180 + r0 * math.sin(q), 180 - r0 * math.cos(q)), (180 + 160 * math.sin(q), 180 - 160 * math.cos(q))], "1b1a18", 2 if i % 5 else 5)
    for i in range(12):
        q = math.radians((i + 1) * 30)
        c.text(str(i + 1), 180 + 120 * math.sin(q) - 18, 180 - 120 * math.cos(q) - 16, 180 + 120 * math.sin(q) + 18, 180 - 120 * math.cos(q) + 16, "barlow", "1b1a18")
    c.text("PALAIS", 140, 96, 220, 118, "playfair", "8a1a10")
    put("clock", age(c.done(), 23, .05, .25, .2, .9, .05), .36)
    # front of the fuse box, amplifier and till
    c = C(420, 130, "b5aa8c")
    for i, q in enumerate(("TABLE", "LAMP", "FRIDGE", "SHUTTER", "KETTLE", "???")):
        c.text(q, 8 + i * 68, 12, 68 + i * 68, 40, "marker", "1b1a18")
        c.line([(4 + i * 68, 0), (4 + i * 68, 130)], "7d7460", 1.5)
    c.text("PULL ONE. SEE WHAT HAPPENS.", 14, 84, 406, 116, "marker", "8a1a10")
    put("fusecard", age(c.done(), 24, .05, .3, .5, .7, .1), .26)
    c = C(960, 420, "4a5450")
    c.rect(8, 8, 951, 411, None, "2a302e", 6)
    c.text("PALAIS", 30, 24, 330, 84, "yester", "cdbd8c", "lm")
    c.text("PUBLIC ADDRESS  60 WATT  VALVE", 520, 36, 930, 66, "barlow", "cdbd8c", "rm")
    for i, q in enumerate(("MIC", "BINGO", "SHOUT", "BASS", "TREBLE", "MASTER")):
        x = 90 + i * 156
        for j in range(11):
            a_ = math.radians(-140 + j * 28)
            c.line([(x + 58 * math.sin(a_), 292 - 58 * math.cos(a_)), (x + 68 * math.sin(a_), 292 - 68 * math.cos(a_))], "cdbd8c", 2.4)
        c.text(q, x - 50, 372, x + 50, 398, "barlow", "cdbd8c")
    put("amp", age(c.done(), 25, .05, .25, .4, .4, .35), .48)
    c = C(520, 200, "8a1a10")                          # crate
    c.text("DOLDRUM ALES", 20, 26, 500, 110, "alfa", "e4d6ac")
    c.text("BREWED UNDER PROTEST", 60, 130, 460, 172, "barlow", "e4d6ac")
    put("crate", age(c.done(), 26, .1, .4, .6, .4, .6), .30)
    c = C(560, 380, "14100c")                          # bar mirror sign
    c.rect(14, 14, 545, 365, None, "a8843c", 5)
    c.text("DOLDRUM", 40, 50, 520, 170, "playfair", "c9a24e")
    c.text("PALE ALE. VERY PALE.", 80, 190, 480, 236, "barlow", "c9a24e")
    c.text("SERVED FLAT SINCE 1902", 110, 300, 450, 332, "medium", "c9a24e")
    put("ale", age(c.done(), 27, .05, .2, .3, .3, .4), .62)
    c = C(200, 200, "caa21e")
    c.poly([(100, 14), (190, 176), (10, 176)], "1b1a18")
    c.poly([(100, 44), (166, 162), (34, 162)], "caa21e")
    c.text("!", 84, 70, 116, 152, "anton", "1b1a18")
    put("warn", age(c.done(), 28, .05, .3, .6, .3, .3), .12)
    c = C(420, 90, "caa21e")
    c.text("THE BATTERIES ARE NOT DEAD", 14, 16, 406, 74, "barlow", "1b1a18")
    put("notdead", age(c.done(), 29, .05, .3, .7, .3, .4), .26)


def person(c, x, y, h, col, arm=None, wide=1.0):
    """Somebody in an old photograph, feet at y."""
    w = h * .15 * wide
    c.oval(x - h * .062, y - h, x + h * .062, y - h * .855, col)
    c.poly([(x - w * .28, y - h * .87), (x + w * .28, y - h * .87), (x + w, y - h * .79), (x + w * 1.05, y - h * .45), (x + w * .72, y - h * .44), (x + w * .66, y), (x + w * .1, y), (x, y - h * .40), (x - w * .1, y), (x - w * .66, y),
            (x - w * .72, y - h * .44), (x - w * 1.05, y - h * .45), (x - w, y - h * .79)], col)
    if arm:
        c.line([(x + w * .85, y - h * .76), (x + w * .85 + arm[0] * h, y - h * .76 - arm[1] * h)], col, h * .06)


def photo(name, seed, cap, fn, w=300, h=220, m=.26, ink="1d1b1a"):
    """Sepia print in a card mount with a line of handwriting under it."""
    c = C(w, h, "b9a67c")
    fn(c, w, h)
    a = c.done()
    rng = np.random.default_rng(seed)
    a[..., :3] = ndi.gaussian_filter(a[..., :3], (1.1, 1.1, 0))
    g = a[..., :3].mean(2, keepdims=True) / 255
    g = np.clip((g - .06) * 1.08 + (rng.normal(0, .035, g.shape)), 0, 1)
    yy, xx = np.mgrid[0:h, 0:w]
    v = 1 - .5 * (((xx / w - .5) * 1.5) ** 2 + ((yy / h - .5) * 1.5) ** 2)[..., None]
    a[..., :3] = g * v * np.array([226, 196, 146]) + np.array([22, 15, 9])
    c = C(w + 44, h + 78, "d8ccaa")
    c.im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").resize((w * S, h * S), Image.BICUBIC), (22 * S, 22 * S))
    c.text(cap, 20, h + 32, w + 24, h + 64, "marker", ink, rot=random.Random(seed).uniform(-1.5, 1.5), size=24)
    put(name, age(c.done(), seed, .05, .30, .5, .8, .15), m, "room_b")


def walls():
    """Bigger things for the walls round the open floor, on a sheet of their own."""
    rng = np.random.default_rng(5)
    # the board that hung over the shop before the neon: hand painted, then nineteen winters
    W, HH = 1960, 400
    c = C(W, HH, "1f3a30")
    c.rect(18, 18, W - 19, HH - 19, None, "b08a3c", 7)
    c.rect(34, 34, W - 35, HH - 35, None, "b08a3c", 2)
    for dx, col in ((7, "0e1a15"), (4, "7a2418"), (0, "e2d3a4")):
        c.text("DALE\u2019S HOBBY HOLE", 90 + dx, 52 + dx, W - 90 + dx, 262 + dx, "playfair", col)
    c.text("MODELS  \u00b7  RAILWAYS  \u00b7  RACING CARS  \u00b7  ADVICE", 150, 296, W - 150, 344, "playfair", "c9a24e")
    a = age(c.done(), 201, .18, .45, .9, .4, .7)
    wood = noise(W, HH, 5, rng, 3, (24, .5))[..., None]
    n = noise(W, HH, 26, rng, 5, (2.2, 1)) * .7 + noise(W, HH, 260, rng, 2) * .3
    yy = np.linspace(0, 1, HH)[:, None]
    bare = np.clip((n + .13 * np.abs(yy - .5) * 2 - .62) * 14, 0, 1)[..., None]
    a[..., :3] = a[..., :3] * (1 - bare) + (np.array([104, 92, 76]) * (.55 + .7 * wood)) * bare
    for i in range(1, 4):                              # joints of the boards
        a[i * 100 - 1:i * 100 + 1, :, :3] *= .35
        a[i * 100 + 1:i * 100 + 3, :, :3] *= 1.12
    put("fascia", a, 3.0, "room_b")
    # vinyl banner
    W, HH = 1500, 330
    c = C(W, HH, "b8a987")
    c.rect(0, 0, W, 34, "7a1c12")
    c.rect(0, HH - 34, W, HH, "7a1c12")
    c.text("GRAND RE-OPENING", 60, 58, W - 60, 208, "anton", "7a1c12")
    c.text("SECOND ATTEMPT.   FREE TEA (ONE).", 230, 228, W - 230, 280, "barlow", "22201d")
    for x in (24, W / 3, 2 * W / 3, W - 24):
        for y in (17, HH - 17):
            c.oval(x - 9, y - 9, x + 9, y + 9, "8c8674", "2a2622", 3)
    a = age(c.done(), 202, .16, .5, .6, .7, .1)
    fold = .82 + .25 * noise(W, HH, 60, rng, 3, (.35, 6))[..., None]
    a[..., :3] *= fold
    put("banner", a, 2.5, "room_b")
    # print on the brewery mirror: gilt, with holes where the silver shows
    W, HH = 1000, 700
    c = C(W, HH)
    c.rect(26, 26, W - 27, HH - 27, None, "b8903e", 6, r=30)
    c.rect(44, 44, W - 45, HH - 45, None, "b8903e", 2, r=20)
    c.text("DOLDRUM", 120, 90, W - 120, 270, "playfair", "c9a24e")
    c.line([(180, 296), (420, 296)], "c9a24e", 4)
    c.line([(580, 296), (820, 296)], "c9a24e", 4)
    c.text("EST.", 440, 280, 496, 312, "playfair", "c9a24e")
    c.text("1902", 506, 280, 566, 312, "playfair", "c9a24e")
    c.text("PALE ALES", 250, 330, 750, 410, "playfair", "a83420")
    c.poly([(500, 440), (560, 520), (440, 520)], "c9a24e")               # an anvil that sinks
    c.rect(420, 520, 580, 546, "c9a24e")
    for k in range(3):
        c.line([(330 + 30 * k, 566 + 14 * k), (670 - 30 * k, 566 + 14 * k)], "c9a24e", 4)
    c.text("BREWED UNDER PROTEST", 260, 620, 740, 652, "barlow", "c9a24e")
    put("mirror", chip(c.done(), 203, .20, 10), 1.25, "room_b")
    # how a dispute is settled
    c = C(520, 740, "dccfa8")
    c.rect(12, 12, 507, 727, None, "7a1c12", 6)
    c.text("DISPUTES", 40, 34, 480, 128, "anton", "7a1c12")
    c.text("PROCEDURE", 40, 134, 480, 176, "barlow", "1d1b1a")
    for i, (q, z) in enumerate((("1.", "STEP INTO THE BOX."), ("2.", "GLASSES OFF. YOURS."), ("3.", "NO TOOLS OVER 9 INCHES."), ("4.", "NOT THE FACE. (KEV: THE FACE.)"), ("5.", "LAST ONE STANDING IS RIGHT."), ("6.", "HE MAKES THE TEA."))):
        y = 206 + i * 72
        c.text(q, 40, y, 84, y + 44, "anton", "7a1c12", "lm")
        c.text(z, 92, y + 2, 484, y + 42, "barlow", "1d1b1a", "lm", size=36)
    c.text("STILL UNHAPPY? SEE OTHER SIDE.", 60, 654, 460, 690, "barlow", "7a1c12")
    put("procedure", age(c.done(), 204, .08, .40, .8, .8, .4), .54, "room_b")

    def league(c, w, h):
        c.rect(0, 0, w, h, "8c7a58")
        c.rect(0, h * .62, w, h, "4a3c28")
        for i, (x, k) in enumerate(((40, .74), (84, .80), (124, .70), (166, .78), (208, .72), (252, .82))):
            person(c, x, h * .97, h * k, ("2a2118", "3a2e20", "241c14", "33281c")[i % 4], wide=(1, 1.25, .9, 1.1, 1, 1.3)[i])
        c.rect(20, h * .80, w - 20, h * .90, "a08a60")

    def third(c, w, h):
        c.rect(0, 0, w, h, "9a8864")
        c.rect(0, h * .75, w, h, "5a4a30")
        person(c, w * .42, h * .99, h * .92, "2a2118", (.18, .10), 1.15)
        c.poly([(w * .66, h * .16), (w * .76, h * .16), (w * .73, h * .28), (w * .72, h * .36), (w * .70, h * .36), (w * .69, h * .28)], "e8dcb4")

    def jump(c, w, h):
        c.rect(0, 0, w, h, "b4a47c")
        c.poly([(0, h), (0, h * .74), (w * .34, h * .52), (w * .34, h)], "3a2e20")
        c.rect(w * .34, h * .88, w, h, "55452e")
        with_ = [(150, 60), (246, 44), (252, 66), (236, 80), (160, 92)]
        c.poly(with_, "201812")
        for x, y in ((174, 96), (232, 82)):
            c.oval(x - 13, y - 13, x + 13, y + 13, "100c08")

    def absent(c, w, h):
        c.rect(0, 0, w, h, "85734f")
        c.rect(0, h * .7, w, h, "3e3222")
        c.rect(118, 92, 182, 134, "2a2118")
        c.rect(112, 134, 188, 146, "2a2118")
        for x in (116, 180):
            c.rect(x, 146, x + 5, 204, "2a2118")

    def opening(c, w, h):
        c.rect(0, 0, w, h, "a09a88")
        c.rect(30, 62, 270, 186, "4e4231")
        c.rect(30, 62, 270, 90, "2a3a30")
        c.text("DALE'S HOBBY HOLE", 50, 66, 250, 86, "playfair", "e2d3a4")
        c.rect(60, 104, 150, 170, "c8b890")
        c.rect(180, 104, 226, 186, "221a12")
        c.rect(0, 186, w, h, "5a5448")
        person(c, 164, 196, 84, "15100c")
        r = random.Random(9)
        for _ in range(90):
            x, y = r.uniform(0, w), r.uniform(0, h)
            c.line([(x, y), (x - 3, y + 12)], "c8c2ae", 1)

    def dog(c, w, h):
        c.rect(0, 0, w, h, "a8946a")
        c.rect(0, h * .78, w, h, "62523a")
        c.oval(96, 96, 216, 172, "2e241a")
        c.oval(186, 58, 246, 112, "2e241a")
        c.poly([(190, 74), (178, 116), (200, 104)], "1a1410")
        c.poly([(236, 84), (262, 92), (240, 104)], "2e241a")
        for x in (112, 134, 178, 200):
            c.rect(x, 150, x + 12, 196, "2e241a")
        c.line([(98, 130), (70, 104)], "2e241a", 7)

    def cropped(c, w, h):
        c.rect(0, 0, w, h, "9c8a64")
        person(c, w * .33, h * 1.02, h * .9, "2a2118", None, 1.15)
        person(c, w * .60, h * 1.02, h * .82, "5a3a2a")
        p = [(w * .50, 0)]
        r = random.Random(4)
        p += [(w * (.50 + r.uniform(-.025, .025)), h * k / 9) for k in range(1, 10)] + [(w, h), (w, 0)]
        c.poly(p, "e2d6b4")

    def wreck(c, w, h):
        c.rect(0, 0, w, h, "aa9870")
        c.rect(0, h * .72, w, h, "54452e")
        r = random.Random(6)
        for _ in range(34):
            x, y, q = r.gauss(150, 44), h * .80 - abs(r.gauss(0, 26)), r.uniform(8, 30)
            t = r.uniform(0, 6.28)
            c.poly([(x + q * math.cos(t + k * 1.6 + r.uniform(-.3, .3)), y + q * .6 * math.sin(t + k * 1.6)) for k in range(4)], r.choice(("1a1410", "3a2e20", "6a5638", "281e14")))
        c.oval(206, 150, 240, 184, "100c08")
    for i, (cap, fn) in enumerate((("THURSDAY LEAGUE, 2009", league), ("ME. THIRD. (OF THREE)", third), ("KEV, BRIEFLY", jump), ("TERRY (ABSENT)", absent), ("OPENING DAY. DRY SPELL", opening), ("THE MANAGER, 2007-15", dog), ("ME, HAPPY", cropped), ("NOBODY'S FAULT", wreck))):
        photo("photo%d" % i, 220 + i, cap, fn)
    # cards for the board by the door
    for i, (t, col, ink) in enumerate((("FOR SALE|ONE CAR. RUNS.|(AWAY)", "dccf9e", "24408a"), ("WANTED|OPPONENT.|ANY STANDARD", "d8cdb4", "1d1b1a"), ("DRUMMER|HAS LEFT.|KEEP THE DRUMS", "c8b46a", "8a1a10"), ("BATTERIES|BOUGHT. SOLD.|BURIED", "d4c8a4", "1d1b1a"),
                                       ("LOST|FAITH. REWARD.|ASK FR. MIKE", "d8d2c0", "24408a"), ("ROOM TO LET|NO MODELLERS", "cfae9a", "1d1b1a"), ("KEV|IS BARRED|UNTIL THURSDAY", "dccf9e", "8a1a10"), ("SWAP|LAWNMOWER FOR|LAWN", "b8c4b0", "1d1b1a"))):
        c = C(230, 150, col)
        for k in range(5):
            c.line([(8, 44 + k * 24), (222, 44 + k * 24)], "a8a08c", 1)
        for k, q in enumerate(t.split("|")):
            c.text(q, 14, 10 + k * 46, 216, 48 + k * 46, "marker", ink, "mm", random.Random(i * 7 + k).uniform(-2, 2), size=34)
        put("card%d" % i, age(c.done(), 240 + i, .06, .3, .6, .6, .1), .15, "room_b")
    # number plates of cars that did not come back
    for i, t in enumerate(("OU 71 OUT", "D 34 D", "KEV 1N")):
        c = C(260, 62, "c8b04a" if i % 2 else "cfc8b4")
        c.rect(3, 3, 256, 58, None, "1b1a18", 2, r=6)
        c.text(t, 16, 10, 244, 52, "road", "1b1a18")
        put("plate%d" % i, age(c.done(), 260 + i, .05, .4, .9, .3, .8), .52, "room_b")


def more():
    """What the fights are seen against: who won, and what the last tenant had painted on the wall."""
    rng = np.random.default_rng(77)
    W, HH = 1500, 620
    c = C(W, HH)
    c.text("A TIDY SHOP", 14, 12, W - 14, 288, "gothic", "3d1610", "lt")
    c.text("IS A SAFE SHOP", 14, 332, W - 14, 608, "gothic", "3d1610", "lt")
    a = c.done()
    a[..., :3] *= (.80 + .34 * noise(W, HH, 90, rng, 4))[..., None]
    n = noise(W, HH, 7, rng, 5) * .52 + noise(W, HH, 170, rng, 3) * .48
    yy, xx = np.mgrid[0:HH, 0:W].astype(np.float32)
    n += .15 * np.exp(-((xx / W - .46) / .20) ** 2 - ((yy / HH - .76) / .22) ** 2)              # the word that matters lasted longest
    a[..., 3] *= np.clip((n - .345) * 9, 0, 1)
    put("ghost", a, 2.45, "room_c")
    # stencilled on the inside of the shutter
    W, HH = 1500, 330
    c = C(W, HH)
    c.text("DELIVERIES TUESDAY", 14, 8, W - 14, 150, "stencil", "c4bb9e", "mt")
    c.text("NOT THIS TUESDAY", 170, 190, W - 170, HH - 10, "stencil", "c4bb9e", "mb")
    a = c.done()
    n = noise(W, HH, 9, rng, 5) * .5 + noise(W, HH, 150, rng, 3) * .5
    a[..., 3] *= np.clip((n - .31) * 7, 0, 1) * .9
    a[..., :3] *= (.70 + .42 * noise(W, HH, 60, rng, 4))[..., None]
    put("deliveries", a, 2.12, "room_c")
    # printed on cartons
    ink = "35200f"
    c = C(300, 190)
    for x in (52, 128):
        c.poly([(x, 14), (x + 34, 62), (x + 13, 62), (x + 13, 130), (x - 13, 130), (x - 13, 62), (x - 34, 62)], ink)
    c.rect(14, 142, 166, 154, ink)
    c.text("THIS", 184, 16, 292, 58, "barlow", ink, "lm")
    c.text("WAY", 184, 62, 292, 104, "barlow", ink, "lm")
    c.text("UP", 184, 108, 292, 150, "barlow", ink, "lm")
    c.text("(IT WAS)", 14, 160, 166, 186, "barlow", ink, "lm")
    put("print_up", chip(c.done(), 311, .24, 5), .15, "room_c")
    c = C(300, 190)
    c.poly([(30, 14), (110, 14), (98, 70), (78, 88), (78, 128), (104, 142), (104, 152), (36, 152), (36, 142), (62, 128), (62, 88), (42, 70)], ink)
    c.text("FRAGILE", 128, 14, 294, 74, "barlow", ink, "lm")
    c.text("SO IS THE DRIVER", 128, 84, 294, 116, "barlow", ink, "lm")
    c.line([(128, 130), (294, 130)], ink, 4)
    put("print_glass", chip(c.done(), 312, .24, 5), .15, "room_c")
    for i, (brand, q) in enumerate((("GLUMM", ("QTY 48     COLOUR: BEIGE", "NOT WANTED ON VOYAGE")), ("SPRUE & SON", ("QTY 24     PARTS: MOST", "GLUE NOT INCLUDED")), ("TEDIUM", ("QTY 60     ASSORTED, ALIKE", "KEEP DRY. KEEP THEM.")))):
        c = C(520, 190)
        c.text(brand, 12, 10, 508, 108, ("anton", "alfa", "bowlby")[i], ink, "lm")
        c.line([(12, 118), (508, 118)], ink, 5)
        c.text(q[0], 12, 126, 508, 154, "barlow", ink, "lm")
        c.text(q[1], 12, 158, 508, 186, "barlow", ink, "lm")
        put("print_kits%d" % i, chip(c.done(), 313 + i, .24, 5), .25, "room_c")
    # arguments, won
    W, HH = 1240, 860
    c = C(W, HH, "cfc6a6")
    c.text("ARGUMENTS", 44, 30, 560, 126, "marker", "a01c10", "lm")
    c.text("SETTLED ON THE FLOOR SIDE", 600, 44, 1196, 84, "marker", "1d1b1a", "rm", size=36)
    c.text("(CARPET NOT INCLUDED)", 720, 88, 1196, 122, "marker", "1d1b1a", "rm", size=30)
    c.line([(40, 142), (1200, 136)], "1d1b1a", 4)
    for x0, x1, t in ((330, 520, "WON"), (770, 900, "LOST"), (940, 1200, "REMARKS")):
        c.text(t, x0, 152, x1, 188, "marker", "24408a", "lm", size=34)
    r = random.Random(12)
    for i, (n_, won, lost, rem) in enumerate((("RON", 14, "9", "KNEE"), ("DENISE", 22, "0", "ASK KEV"), ("KEV", 1, "47", "WALL, TWICE"), ("PAT", 11, "11", "TEA AT HALF TIME"), ("SVETLANA", 29, "1", "LET HIM"),
                                              ("TERRY", 0, "3", "NOT THERE"), ("FR. MIKE", 18, "2", "SAYS SORRY FIRST"), ("MARCUS", 9, "6", "CHAIR"), ("DALE", 0, "0", "OWNS THE FLOOR"))):
        y = 200 + i * 70
        c.line([(40, y + 62), (1200, y + 60 + r.uniform(-2, 2))], "a49a80", 1.5)
        c.text(n_, 44, y + 6, 320, y + 54, "marker", "1d1b1a", "lm", r.uniform(-1.2, 1.2), size=48)
        x = 334
        for j in range(won):
            if j % 5 == 4:
                c.line([(x - 45, y + 48), (x - 3, y + 12)], "a01c10", 4)
                x += 15
            else:
                c.line([(x + r.uniform(-1, 1), y + 10), (x + r.uniform(-3, 3), y + 52)], "a01c10", 4)
                x += 11.5
        c.text(lost, 770, y + 8, 880, y + 54, "marker", "1d1b1a", "lm", r.uniform(-3, 3), size=46)
        c.text(rem, 940, y + 12, 1200, y + 52, "marker", "24408a", "lm", r.uniform(-1.5, 1.5), size=34)
    c.line([(470, 842), (1190, 838)], "a01c10", 3)
    a = age(c.done(), 301, .05, .42, .7, .9, .5)
    s = np.clip(noise(W, HH, 120, rng, 3, (5, .8)) - .52, 0, 1)[..., None] * .5               # where somebody wiped it with a sleeve
    a[..., :3] = a[..., :3] * (1 - s) + np.array([176, 160, 128]) * s
    put("tally", a, 1.18, "room_c")
    # towel of the brewery
    W, HH = 860, 380
    c = C(W, HH, "4a1712")
    for x in (0, W - 74):
        c.rect(x, 0, x + 74, HH, "b9a578")
        c.rect(x + 14, 0, x + 26, HH, "4a1712")
        c.rect(x + 48, 0, x + 60, HH, "4a1712")
    c.text("DOLDRUM", 108, 56, W - 108, 226, "playfair", "c9b27c")
    c.text("PALE ALES.  ABSORBS MOST OF IT.", 128, 262, W - 128, 304, "barlow", "c9b27c")
    a = age(c.done(), 302, .14, .5, .3, .5, .0)
    a[..., :3] *= (.74 + .42 * noise(W, HH, 2.4, rng, 2) + .06 * np.sin(np.arange(HH) / 2.2)[:, None])[..., None]
    yy, xx = np.mgrid[0:HH, 0:W].astype(np.float32)
    for x, y, q in ((250, 210, 74), (600, 150, 96), (430, 300, 60)):
        d = np.hypot(xx - x, yy - y) / q + (noise(W, HH, 50, rng, 3) - .5) * .5
        a[..., :3] *= (1 - .45 * np.clip((1 - d) * 5, 0, 1))[..., None]
    put("towel", a, .50, "room_c")
    # back of the amplifier
    W, HH = 960, 420
    c = C(W, HH, "2c342d")
    c.rect(10, 10, W - 11, HH - 11, None, "161a17", 4)
    for i in range(9):
        c.rect(40 + i * 34, 50, 58 + i * 34, 250, "0b0c0b", r=8)
    c.text("PALAIS BINGO & SOCIAL CLUB", 372, 40, 920, 88, "stencil", "c9bd94", "lm")
    c.text("NOT TO LEAVE THE BUILDING", 372, 96, 920, 130, "stencil", "c9bd94", "lm")
    for i, t in enumerate(("HORN 1", "HORN 2", "HORN 3 (STOLEN)", "MIC", "EARTH")):
        x = 420 + i * 112
        c.oval(x - 24, 178, x + 24, 226, "121412", "8d8878", 3)
        c.oval(x - 9, 193, x + 9, 211, "050505")
        c.text(t, x - 52, 236, x + 52, 256, "barlow", "b9ae8a")
    c.rect(40, 290, 620, 376, "b99a24", r=3)
    c.text("NO USER SERVICEABLE PARTS INSIDE.", 56, 300, 604, 332, "barlow", "1b1a18", "lm")
    c.text("NO SERVICEABLE USERS OUTSIDE.", 56, 338, 604, 368, "barlow", "1b1a18", "lm")
    c.rect(690, 292, 900, 372, "c8bfa2")
    c.text("PAT TESTED", 700, 298, 890, 330, "barlow", "1b1a18")
    c.text("PAT FAILED", 700, 334, 890, 366, "marker", "a01c10", rot=-2)
    for x, y in ((24, 24), (W - 24, 24), (24, HH - 24), (W - 24, HH - 24)):
        c.oval(x - 8, y - 8, x + 8, y + 8, "7d7868", "1b1a18", 2)
        c.line([(x - 5, y - 3), (x + 5, y + 3)], "1b1a18", 2)
    put("amp_back", age(c.done(), 303, .08, .5, .7, .3, .8), .475, "room_c")


SPINES = (("VAT", "red"), ("VAT (REAL)", "black"), ("COMPLAINTS A-J", "green"), ("COMPLAINTS KEV", "green"), ("COMPLAINTS KEV 2", "green"), ("INSURANCE (LAPSED)", "blue"), ("WARRANTIES (NONE)", "red"),
          ("DIVORCE I", "black"), ("DIVORCE II", "black"), ("DIVORCE III (APPEAL)", "black"), ("LEAGUE 98-09", "blue"), ("RECEIPTS, SOME", "red"), ("SOLICITORS", "blue"), ("NOT MINE", "green"))


def office():
    """What stands behind Dale: lever arch files, and the two directories under his monitor."""
    cols = {"red": "701a14", "green": "2a4232", "blue": "26394e", "black": "1d1b1a"}
    r = random.Random(8)
    for i, (t, col) in enumerate(SPINES):
        W, HH = 130, 500
        c = C(W, HH, cols[col])
        c.rect(18, 34, 112, 318, "c9bd9a", r=3)
        c.rect(18, 34, 112, 58, cols[col] if col != "black" else "701a14", r=3)
        c.line([(26, 300), (104, 300)], "8a7c5e", 2)
        c.oval(41, 392, 89, 440, "0c0b0a", "a09a8a", 6)              # the ring to pull it out by
        lab, pen = C(232, 78), "24408a" if i % 3 == 1 else "1d1b1a"
        k = t.find(" ", len(t) // 2 - 1) if len(t) > 11 else -1
        if k > 0:
            lab.text(t[:k], 4, 2, 228, 40, "marker", pen, rot=r.uniform(-1.5, 1.5), size=42)
            lab.text(t[k + 1:], 4, 40, 228, 77, "marker", pen, rot=r.uniform(-1.5, 1.5), size=42)
        else:
            lab.text(t, 4, 6, 228, 72, "marker", pen, rot=r.uniform(-1.5, 1.5), size=56)
        q = lab.im.rotate(90, Image.BICUBIC, expand=True)
        c.im.alpha_composite(q, (26 * S, 62 * S))
        a = age(c.done(), 330 + i, .06, .45, .8, .7, .6)
        put("file%d" % i, a, .065, "room_c")
    for i, (bg, ink, t, t2) in enumerate((("b8921f", "1b1a18", "TRADE DIRECTORY 1994", "SOME STILL ANSWER"), ("b9ab86", "24304a", "RESIDENTS A-Z", "M TORN OUT"))):
        c = C(570, 80, bg)
        c.rect(0, 0, 569, 9, ink)
        c.rect(0, 71, 569, 79, ink)
        c.text(t, 22, 16, 372, 64, "anton", ink, "lm")
        c.text(t2, 392, 24, 550, 58, "barlow", ink, "rm")
        put("dir%d" % i, age(c.done(), 350 + i, .08, .5, .8, .6, .7), .285, "room_c")


def throw():
    """Wool throw, woven thread by thread: 256 threads of 2 mm each way, so that it repeats after half a metre."""
    T, P = 256, 4
    n = T * P
    rng = np.random.default_rng(41)
    camel, coal, green, cream, red = (138, 112, 76), (40, 36, 33), (56, 68, 47), (170, 154, 118), (112, 36, 26)
    half = [camel] * 20 + [coal] * 3 + [camel] * 5 + [green] * 22 + [cream] * 2 + [green] * 8 + [red] * 4
    sett = np.array(half + half[::-1], np.float32)                   # 128 threads
    line = np.concatenate([sett, sett])
    warp, weft = line * rng.normal(1, .07, (T, 1)).astype(np.float32), line * rng.normal(1, .07, (T, 1)).astype(np.float32)
    yy, xx = np.mgrid[0:n, 0:n]
    i, j = xx // P, yy // P
    top = ((i + j) % 4) < 2                                          # two over, two under
    across = np.where(top, xx % P, yy % P) + .5
    along = np.where(top, (yy + P * i) % (4 * P), (xx + P * (j + 2)) % (4 * P)) / (2.0 * P) % 1.0
    hill = np.sin(across / P * math.pi) * (.55 + .45 * np.sin(along * math.pi))
    c = np.where(top[..., None], warp[i], weft[j])
    fuzz = ndi.gaussian_filter(rng.random((n, n)).astype(np.float32), .8, mode="wrap")
    fuzz = (fuzz - fuzz.mean()) / fuzz.std()
    c = c * (.62 + .46 * hill + .07 * fuzz)[..., None]
    big = noise(n, n, 260, rng, 3)
    c = c * (.86 + .26 * big)[..., None]
    pill = (ndi.gaussian_filter(rng.random((n, n)).astype(np.float32), 2.2, mode="wrap"))
    pill = np.clip((pill - np.quantile(pill, .985)) / pill.std(), 0, 1)
    c = c + pill[..., None] * np.array([34, 30, 24])
    save("room_throw", c, hill * 1.0 + fuzz * .10 + pill * 1.2, .97, q=90)


def lit():
    """Glass with a lamp behind it."""
    W, HH = 560, 640
    c = C(W, HH, "2a0c08")                             # top glass of the fruit machine
    for i in range(24):
        a0, a1 = math.radians(i * 15), math.radians(i * 15 + 7.5)
        c.poly([(280, 300), (280 + 700 * math.sin(a0), 300 - 700 * math.cos(a0)), (280 + 700 * math.sin(a1), 300 - 700 * math.cos(a1))], "7a1a0c")
    c.oval(70, 150, 490, 470, "e0a02c", "5a1408", 10)
    c.oval(100, 180, 460, 440, "2a0c08")
    c.text("NUDGE", 60, 30, 500, 140, "bowlby", "f6cf5a", out="2a0c08", ow=4)
    c.text("REGRET", 40, 500, 520, 612, "bowlby", "f6cf5a", out="2a0c08", ow=4)
    c.text("&", 240, 190, 320, 260, "bowlby", "f2e2b0")
    c.text("JACKPOT", 150, 270, 410, 320, "anton", "f2e2b0")
    c.text("£5", 180, 330, 380, 420, "anton", "f6cf5a")
    put("fruit_top", c.done(), .54, "room_lit")
    c = C(560, 250, "14100e")                          # reels
    r = random.Random(3)
    for i in range(3):
        x = 40 + i * 166
        c.rect(x, 16, x + 148, 234, "e8dcb8")
        for j, y in enumerate((-22, 78, 178)):
            k = r.choice(("lemon", "cherry", "bar", "seven", "plum", "bell"))
            cy = y + 46
            if k == "lemon":
                c.oval(x + 34, cy - 26, x + 114, cy + 26, "e0b41e", "6a4a08", 3)
            elif k == "cherry":
                c.line([(x + 50, cy + 14), (x + 78, cy - 34), (x + 100, cy + 10)], "3a5a20", 4)
                c.oval(x + 32, cy, x + 68, cy + 36, "b01c14", "4a0a06", 3)
                c.oval(x + 82, cy - 4, x + 118, cy + 32, "b01c14", "4a0a06", 3)
            elif k == "bar":
                c.rect(x + 20, cy - 20, x + 128, cy + 20, "1b1a18")
                c.text("BAR", x + 30, cy - 15, x + 118, cy + 15, "alfa", "e8dcb8")
            elif k == "seven":
                c.text("7", x + 44, cy - 34, x + 104, cy + 34, "alfa", "b01c14")
            elif k == "plum":
                c.oval(x + 44, cy - 30, x + 104, cy + 30, "5a2a6a", "2a0e34", 3)
            else:
                c.poly([(x + 74, cy - 32), (x + 104, cy + 18), (x + 114, cy + 28), (x + 34, cy + 28), (x + 44, cy + 18)], "d89a1e")
        for q in range(14):
            c.rect(x, 16 + q, x + 148, 17 + q, "%02x%02x%02x" % ((40 + q * 12,) * 3))
            c.rect(x, 234 - q, x + 148, 235 - q, "%02x%02x%02x" % ((40 + q * 12,) * 3))
    c.line([(20, 125), (540, 125)], "b01c14", 4)
    put("fruit_reels", c.done(), .50, "room_lit")
    c = C(560, 300, "2a0c08")                          # belly glass
    for i in range(12):
        c.poly([(i * 60 - 40, 300), (i * 60, 0), (i * 60 + 24, 0), (i * 60 - 10, 300)], "6a160a")
    c.text("YOU MAY HAVE WON", 40, 34, 520, 90, "bebas", "f2e2b0")
    c.text("BEFORE", 90, 110, 470, 220, "bowlby", "f6cf5a", out="2a0c08", ow=4)
    c.text("PAYS OUT IN VOUCHERS", 120, 246, 440, 278, "barlow", "f2e2b0")
    put("fruit_belly", c.done(), .54, "room_lit")
    c = C(620, 200, "1a4a6a")                          # head of the fridge
    c.poly([(0, 200), (0, 130), (150, 90), (320, 140), (470, 80), (620, 120), (620, 200)], "d8e4e0")
    c.text("SQUALL", 40, 14, 580, 130, "racing", "e8efe8", out="123048", ow=4)
    c.text("THE DRINK THAT IS COLD", 120, 152, 500, 184, "barlow", "123048")
    put("fridge", c.done(), .62, "room_lit")
    c = C(300, 90, "0c1410")                           # till
    c.text("NO SALE", 20, 14, 280, 76, "bebas", "7ce04a")
    put("till", c.done(), .20, "room_lit")
    c = C(200, 130, "e8c878")                          # meter of the amplifier
    c.line([(24, 100), (56, 60), (100, 44), (144, 60), (176, 100)], "1b1a18", 3)
    c.line([(144, 60), (176, 100)], "b01c14", 7)
    c.line([(100, 122), (138, 50)], "1b1a18", 3)
    c.text("VU", 80, 84, 120, 106, "barlow", "1b1a18")
    put("vu", c.done(), .085, "room_lit")
    c = C(260, 90, "0a1408")                           # call display: the last number
    c.text("88", 60, 8, 200, 82, "anton", "e0761c")
    put("call", c.done(), .24, "room_lit")
    W, HH = 700, 470                                   # cigarette machine
    c = C(W, HH, "7a2016")
    c.rect(0, 0, W, 120, "d8c490")
    c.text("CHAPLAIN", 40, 14, 660, 92, "playfair", "7a2016")
    c.text("FOR THE LAST FEW WALKS", 170, 94, 530, 114, "barlow", "7a2016")
    for i, (n, col, x2) in enumerate((("CHAPLAIN", "c8b070", "KING SIZE"), ("CHAPLAIN", "8fa0a8", "MENTHOL"), ("STOIC", "3a4a5e", "FILTER"), ("WIDOW", "20201e", "SLIMS"), ("CHAPLAIN", "a83420", "UNTIPPED"), ("EMPTY", "5a4a3a", "SINCE MAY"))):
        x = 22 + i * 111
        c.rect(x, 140, x + 100, 292, col, "2a120c", 3)
        c.text(n, x + 8, 150, x + 92, 178, "playfair", "e8dcb8" if i not in (0,) else "5a1a10")
        c.oval(x + 28, 190, x + 72, 234, None, "e8dcb8", 3)
        c.text(x2, x + 10, 254, x + 90, 278, "barlow", "e8dcb8")
        c.rect(x + 18, 306, x + 82, 330, "e8dcb8")
        c.text("£4.80" if i != 4 else "£4.79", x + 22, 308, x + 78, 328, "barlow", "1b1a18")
    c.text("EXACT MONEY. NO CHANGE IN HERE, OR ANYWHERE.", 60, 372, 640, 404, "barlow", "e8dcb8")
    c.text("PULL DRAWER. THEN PULL AGAIN.", 160, 420, 540, 446, "barlow", "e8dcb8")
    put("cigs", age(c.done(), 270, .04, .3, .5, .6, .2), .70, "room_lit")


def pack():
    json_ = {}
    for sheet, W in (("room", 4096), ("room_b", 2048), ("room_c", 2048), ("room_lit", 1280)):
        it = sorted([(n, a, m) for n, (a, m, s) in ITEMS.items() if s == sheet], key=lambda q: -q[1].shape[0])
        x = y = row = 4
        pos = []
        for n, a, m in it:
            h, w = a.shape[:2]
            if x + w + 8 > W:
                x, y, row = 4, y + row + 8, 0
            pos.append((n, a, m, x, y))
            x += w + 8
            row = max(row, h)
        Hh = int(math.ceil((y + row + 8) / 256) * 256)
        out = np.zeros((Hh, W, 4), np.float32)
        for n, a, m, x, y in pos:
            h, w = a.shape[:2]
            out[y:y + h, x:x + w] = a
            for k in range(1, 4):                        # the picture runs on a little over its own edge
                out[y - k, x:x + w], out[y + h - 1 + k, x:x + w] = a[0], a[-1]
                out[y - k:y + h + k, x - k], out[y - k:y + h + k, x + w - 1 + k] = out[y - k:y + h + k, x], out[y - k:y + h + k, x + w - 1]
            json_[n] = {"sheet": sheet, "uv": [round(v, 6) for v in (x / W, 1 - (y + h) / Hh, (x + w) / W, 1 - y / Hh)], "w": m, "h": round(m * h / w, 4)}
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")
        rgb = np.asarray(im).copy()                     # colour under the holes, so that nothing white bleeds in
        hole = rgb[..., 3] < 8
        idx = ndi.distance_transform_edt(hole, return_distances=False, return_indices=True)
        rgb[..., :3] = rgb[idx[0], idx[1], :3]
        Image.fromarray(rgb, "RGBA").save(os.path.join(SIGNS, sheet + ".png"), optimize=True)
        print(sheet, W, Hh, len(it))
    json.dump(json_, open(os.path.join(HERE, "atlas.json"), "w"), indent=0)


def save(name, diff, nor=None, rough=.8, metal=0, q=88):
    d = os.path.join(TEX, name)
    os.makedirs(d, exist_ok=True)
    Image.fromarray(np.clip(diff, 0, 255).astype(np.uint8)).save(os.path.join(d, name + "_diff.jpg"), quality=q)
    h, w = diff.shape[:2]
    if nor is None:
        Image.new("RGB", (16, 16), (128, 128, 255)).save(os.path.join(d, name + "_nor.jpg"), quality=95)
    else:
        gy, gx = np.gradient(nor)
        n = np.stack([-gx, gy, np.ones_like(nor)], -1)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(os.path.join(d, name + "_nor.jpg"), quality=92)
    r = rough if isinstance(rough, np.ndarray) else np.full((16, 16), rough, np.float32)
    arm = np.stack([np.full_like(r, 1), r, np.full_like(r, metal)], -1)
    Image.fromarray(np.clip(arm * 255, 0, 255).astype(np.uint8)).save(os.path.join(d, name + "_arm.jpg"), quality=88)


def card():
    """Kraft board: even brown paper with short fibres, the flutes showing through as soft lines, knocks and scuffs."""
    n = 1024
    rng = np.random.default_rng(5)

    def wrap(cell, oct=4):                                # noise that repeats, so that no seam shows on a big box
        a = noise(n * 2, n * 2, cell, rng, oct)[:n + n // 4, :n + n // 4]
        k = np.linspace(0, 1, n // 4, dtype=np.float32)
        a[:n // 4] = a[:n // 4] * k[:, None] + a[n:] * (1 - k[:, None])
        a[:, :n // 4] = a[:, :n // 4] * k[None, :] + a[:, n:] * (1 - k[None, :])
        return a[:n, :n]
    x = np.arange(n) / n * 2 * math.pi
    ribs = (.5 + .5 * np.sin(x * 144))[None, :] ** 1.5 * (.55 + .45 * wrap(120, 3))
    big, mid, fine = wrap(260, 3), wrap(34, 3), rng.random((n, n)).astype(np.float32)
    fine = ndi.gaussian_filter(fine, .8, mode="wrap")
    fine = (fine - fine.mean()) / fine.std()
    im = np.array([150, 118, 80], np.float32) * (1 + (big[..., None] - .5) * .16 + (mid[..., None] - .5) * .07 + fine[..., None] * .022 - .030 * ribs[..., None])
    im += (big[..., None] - .5) * np.array([10, 0, -9], np.float32)
    lay = Image.new("L", (n, n), 0)                       # fibres and scuffs
    d = ImageDraw.Draw(lay)
    r = random.Random(9)
    for _ in range(2600):
        a, q, X, Y = r.uniform(0, 6.28), r.uniform(2, 7), r.uniform(0, n), r.uniform(0, n)
        d.line([(X, Y), (X + q * math.cos(a), Y + q * math.sin(a))], fill=r.randrange(60, 200), width=1)
    dark = np.asarray(lay, np.float32) / 255
    lay = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(lay)
    for _ in range(26):
        a, q, X, Y = r.gauss(0, .5) + r.choice((0, 1.57)), r.uniform(20, 170), r.uniform(0, n), r.uniform(0, n)
        d.line([(X, Y), (X + q * .5 * math.cos(a), Y + q * .5 * math.sin(a)), (X + q * math.cos(a + .1), Y + q * math.sin(a + .1))], fill=r.randrange(70, 190), width=r.choice((1, 1, 2)))
    scuff = np.asarray(lay.filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255
    im = im * (1 - .20 * dark[..., None]) * (1 + .16 * scuff[..., None])
    save("room_card", im, ribs * .28 + mid * 2.2 + fine * .06 - scuff * .5, .88, q=90)


def peg():
    n = 512
    rng = np.random.default_rng(6)
    im = np.array([112, 78, 48], np.float32) * (1 + (noise(n, n, 60, rng)[..., None] - .5) * .35 + (noise(n, n, 3, rng, 2)[..., None] - .5) * .2)
    yy, xx = np.mgrid[0:n, 0:n]
    k = n / 8
    d = np.hypot((xx % k) - k / 2, (yy % k) - k / 2)
    hole = np.clip((k * .115 - d) / 1.5 + .5, 0, 1)
    im = im * (1 - hole[..., None] * .92)
    save("room_peg", im, -hole * 6, .74)


def rug():
    """Knotted carpet, drawn knot by knot (768 x 512) and then walked on for thirty years."""
    W, H, K = 768, 512, 4
    x, y = np.meshgrid(np.arange(W) - W / 2 + .5, np.arange(H) - H / 2 + .5)
    ax, ay = np.abs(x), np.abs(y)
    red, brick, navy, ink, rust, gold, cream, teal = range(8)
    P = np.array([(98, 24, 20), (122, 42, 26), (28, 38, 60), (24, 17, 17), (142, 66, 28), (150, 108, 50), (172, 150, 110), (40, 66, 62)], np.float32)
    im = np.full((H, W), red)
    tri = lambda t, p: np.abs((t / p + .5) % 1 - .5) * p              # noqa: E731    distance to the next multiple of p
    # field: rows of eight-sided guls, small crosses between them
    px, py = 88.0, 62.0
    B = 66                                                            # width of all borders together
    nx, ny = round((W - 2 * B) / px), round((H - 2 * B) / py)
    px, py = (W - 2 * B) / nx, (H - 2 * B) / ny

    def cell(ox, oy):
        u = (x + (W / 2 - B) - ox * px) % px - px / 2
        v = (y + (H / 2 - B) - oy * py) % py - py / 2
        return u, v
    u, v = cell(0, 0)
    au, av = np.abs(u), np.abs(v)
    im[av < .8] = navy
    im[au < .8] = navy
    a, b = 33.0, 22.0

    def octo(k):
        return (au < a * k) & (av < b * k) & (au / a + av / b < 1.42 * k)
    im[octo(1.0)] = ink
    im[octo(.94)] = cream
    im[octo(.87)] = np.where((u > 0) ^ (v > 0), navy, rust)[octo(.87)]
    for q in ((15, 8.5), (22, 4.5), (9.5, 12.5)):                     # three leaves in every quarter
        d = np.abs(au - q[0]) + np.abs(av - q[1])
        im[octo(.80) & (d < 3.6)] = cream
        im[octo(.80) & (d < 1.5)] = red
    im[octo(.42)] = ink
    im[octo(.36)] = cream
    im[octo(.29)] = brick
    im[(np.maximum(au, av * 1.2) < 4.2) & (np.minimum(au, av) < 1.1)] = gold
    u, v = cell(.5, .5)
    au, av = np.abs(u), np.abs(v)
    d = au * .8 + av
    im[d < 13] = ink
    im[d < 11] = gold
    im[d < 9] = teal
    im[d < 6] = cream
    im[d < 3] = brick
    for s in (12, 17):                                                # hooks at its points
        im[(np.abs(au - s) < 1.1) & (av < 5.2) & (av > 1.2)] = cream
        im[(np.abs(av - s * .8) < 1.1) & (au < 6.2) & (au > 1.2)] = cream
    im[(av < 1.1) & (au < 19) & (au > 12)] = cream
    im[(au < 1.1) & (av < 15) & (av > 9)] = cream
    # borders, from the outside in
    e = np.minimum(W / 2 - ax, H / 2 - ay)                            # distance to the edge
    side = (W / 2 - ax) < (H / 2 - ay)
    t = np.where(side, y, x)                                          # along the edge
    n = np.where(side, round(H / 32), round(W / 32))
    p = np.where(side, H, W) / n
    z = tri(t, p)
    z2 = tri(t + p / 2, p)
    im[e < B] = ink
    im[(e >= 4) & (e < 12)] = np.where((tri(t, p / 4) < p / 16 + (e - 8) * .5), gold, brick)[(e >= 4) & (e < 12)]
    im[(e >= 14) & (e < 52)] = navy
    m = (e >= 14) & (e < 52)
    f = np.abs(e - 33)
    d = np.maximum(z, f) + .42 * np.minimum(z, f)
    im[m & (d < 15.5)] = ink
    im[m & (d < 14)] = brick
    im[m & (d < 10.5)] = cream
    im[m & (np.minimum(z, f) < 2.2) & (d < 13)] = gold
    im[m & (d < 6.2)] = teal
    im[m & (d < 3)] = cream
    im[m & (z2 * 1.1 + f < 5.5)] = cream
    im[m & (z2 * 1.1 + f < 3)] = rust
    im[m & (np.abs(f - 16.5) < 1.1) & (z2 < 6)] = gold
    m = (e >= 54) & (e < 62)
    im[m] = np.where(tri(t, p / 4) < p / 16 - (e - 58) * .5, cream, rust)[m]
    im[(e >= 64) & (e < 66)] = gold
    rng = np.random.default_rng(8)
    c = P[im]
    # one bath of dye after the other, and no two knots alike
    bands = ndi.gaussian_filter1d(rng.standard_normal(H), 9) * 3.2 + ndi.gaussian_filter1d(rng.standard_normal(H), 2.5) * .8
    c = c * (1 + .085 * bands[:, None, None] * np.array((1.0, .9, .6), np.float32))
    c = c * (1 + .13 * rng.standard_normal((H, W, 1)).clip(-2, 2)).astype(np.float32)
    c = np.repeat(np.repeat(c, K, 0), K, 1)
    HH, WW = H * K, W * K
    yy, xx = np.mgrid[0:HH, 0:WW].astype(np.float32)
    jx = (noise(WW, HH, 9, rng, 2) - .5) * 5 + (noise(WW, HH, 210, rng, 3) - .5) * 26
    jy = (noise(WW, HH, 9, rng, 2) - .5) * 5 + (noise(WW, HH, 210, rng, 3) - .5) * 26
    c = np.stack([ndi.map_coordinates(c[..., i], [yy + jy, xx + jx], order=1, mode="nearest") for i in range(3)], -1)
    kx, ky = ((xx + jx) / K) % 1 - .5, ((yy + jy) / K) % 1 - .5
    knot = np.clip(1.15 - 2.6 * (kx * kx + ky * ky * 1.3), 0, 1)
    # worn where people stand, down to the threads in places
    U, V = xx / WW * 2 - 1, yy / HH * 2 - 1
    big = noise(WW, HH, 620, rng, 5)
    walk = np.exp(-((V * .9 - .35 * U) ** 2) * 3.0) * .30 + np.exp(-((U - .25) ** 2 * 5 + (V + .1) ** 2 * 4)) * .22
    wear = np.clip((big - .52) * 2.3 + walk, 0, 1)
    fine = noise(WW, HH, 26, rng, 3)
    thin = np.clip(wear * 1.35 - .10 + (fine - .5) * 1.0, 0, 1)
    one = rng.random((H + 40, W + 40)).astype(np.float32)             # every knot has its own day to go
    one = one[np.clip((yy + jy) / K + 20, 0, H + 39).astype(int), np.clip((xx + jx) / K + 20, 0, W + 39).astype(int)]
    bare = np.clip((wear + (fine - .5) * .55 - .60 - (one - .5) * .62) * 9, 0, 1)
    l = c.mean(2, keepdims=True)
    c = c + (l - c) * (.16 + thin * .34)[..., None]
    c *= (.60 + .46 * knot * (1 - .45 * thin))[..., None]
    warp = .66 + .36 * np.abs(np.sin(xx * math.pi / 5.0)) + .12 * np.sin(yy * math.pi / 2.0)
    c = c * (1 - bare[..., None] * .86) + np.array((98, 82, 60), np.float32) * (warp * bare * .86)[..., None]
    # beer, tea, something else: a tide mark round each, brown rather than black
    for k in range(11):
        cx, cy, r = rng.uniform(.06, .94) * WW, rng.uniform(.06, .94) * HH, rng.uniform(60, 230)
        d = np.hypot(xx - cx, (yy - cy) * rng.uniform(.8, 1.3)) / r + (noise(WW, HH, 190, rng, 4) - .5) * 1.5
        body = np.clip((1 - d) * 7, 0, 1)
        rim = np.exp(-((d - .97) / .05) ** 2)
        q = (body * rng.uniform(.10, .30) + rim * rng.uniform(.10, .26)) * (.75 + .5 * fine)
        c *= 1 - q[..., None] * np.array((.80, .95, 1.10), np.float32)
    for k in range(7):                                                # cigarettes
        cx, cy, r = rng.uniform(.1, .9) * WW, rng.uniform(.1, .9) * HH, rng.uniform(9, 15)
        d = np.hypot(xx - cx, yy - cy) / r
        c *= (1 - .55 * np.clip(2.1 - d, 0, 1))[..., None] * np.array((1, .93, .85), np.float32) ** np.clip(2.6 - d, 0, 1)[..., None]
    dirt = .74 + .28 * noise(WW, HH, 330, rng, 4)
    c *= dirt[..., None]
    save("room_rug", c, knot * 1.1 * (1 - .75 * thin) + (1 - bare) * 1.6 + warp * bare * .5, .96, q=90)


if __name__ == "__main__":
    os.makedirs(SIGNS, exist_ok=True)
    unlit()
    walls()
    more()
    office()
    lit()
    pack()
    if "--card" in sys.argv:
        card()
    elif "--rug" in sys.argv:
        rug()
    elif "--throw" in sys.argv:
        throw()
    elif "--signs" not in sys.argv:
        card()
        peg()
        rug()
        throw()
