"""Pictures on the model kits: one sheet of 32 invented boxes, each with its lid, long side, short side and a tall lid.

usage: python -I art_kits.py        writes game/assets/room/textures/room_kits/ and the places on the sheet to kits.json"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FONTS = os.path.join(ROOT, ".cache", "dl", "fonts")
OUT = os.path.join(ROOT, "game", "assets", "room", "textures", "room_kits")
FN = {"anton": "anton/Anton-Regular.ttf", "gothic": "leaguegothic/LeagueGothic[wdth].ttf", "bebas": "bebasneue/BebasNeue-Regular.ttf", "alfa": "alfaslabone/AlfaSlabOne-Regular.ttf",
      "racing": "racingsansone/RacingSansOne-Regular.ttf", "oleo": "oleoscript/OleoScript-Bold.ttf", "bowlby": "bowlbyone/BowlbyOne-Regular.ttf", "passion": "passionone/PassionOne-Bold.ttf",
      "stencil": "stardosstencil/StardosStencil-Bold.ttf", "barlow": "BarlowCondensed-Bold.ttf", "medium": "BarlowCondensed-Medium.ttf", "lobster": "lobster/Lobster-Regular.ttf"}
CW, CH = 512, 256
LID, LONG, SHORT, TALL = (0, 0, 320, 210), (0, 212, 320, 256), (324, 212, 512, 256), (324, 0, 512, 210)
S = 3
_f = {}


def font(n, s):
    k = (n, int(s))
    if k not in _f:
        _f[k] = ImageFont.truetype(os.path.join(FONTS, FN[n]), max(4, int(s)))
    return _f[k]


def fit(d, t, n, w, h):
    f = font(n, 100)
    b = d.textbbox((0, 0), t, font=f)
    return font(n, 100 * min(w / max(1, b[2] - b[0]), h / max(1, b[3] - b[1])))


def text(d, t, box, n, col, anchor="mm", out=None, ow=0):
    x0, y0, x1, y1 = box
    f = fit(d, t, n, x1 - x0, y1 - y0)
    b = d.textbbox((0, 0), t, font=f)
    w, h = b[2] - b[0], b[3] - b[1]
    x = {"l": x0, "m": (x0 + x1 - w) / 2, "r": x1 - w}[anchor[0]]
    y = {"t": y0, "m": (y0 + y1 - h) / 2, "b": y1 - h}[anchor[1]]
    d.text((x - b[0], y - b[1]), t, font=f, fill=col, stroke_width=int(ow), stroke_fill=out)


def mixc(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def noise(w, h, cell, rng, oct=4):
    out = np.zeros((h, w), np.float32)
    a = 1.0
    for _ in range(oct):
        g = rng.random((max(2, int(h / cell) + 2), max(2, int(w / cell) + 2))).astype(np.float32)
        out += a * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))
        a *= 0.5
        cell = max(1, cell / 2)
    return (out - out.min()) / (out.max() - out.min() + 1e-6)


# ---------------------------------------------------------------- what is on the pictures: unit canvas 0..1.52 x 0..1, y down

def wheels(d, P, xs, y, r, rim=(120, 116, 104)):
    for x in xs:
        d.ellipse([*P(x - r, y - r), *P(x + r, y + r)], fill=(20, 19, 18))
        d.ellipse([*P(x - r * .5, y - r * .5), *P(x + r * .5, y + r * .5)], fill=rim)


def poly(d, P, pts, col):
    d.polygon([P(*p) for p in pts], fill=col)


def body(d, P, pts, col, y0, y1):
    """Filled shape, lit from above: three tones by height."""
    poly(d, P, pts, col)


def subject(kind, d, P, c, r):
    dk, lt = mixc(c, (0, 0, 0), .45), mixc(c, (255, 245, 220), .38)
    gl = (150, 176, 186)
    if kind in ("bus",):
        poly(d, P, [(.36, .24), (1.17, .24), (1.2, .30), (1.2, .74), (.33, .74), (.33, .28)], c)
        poly(d, P, [(.33, .62), (1.2, .62), (1.2, .74), (.33, .74)], dk)
        poly(d, P, [(.36, .24), (1.17, .24), (1.19, .275), (.345, .275)], lt)
        for k in range(6):
            for y in (.31, .49):
                poly(d, P, [(.37 + k * .135, y), (.485 + k * .135, y), (.485 + k * .135, y + .10), (.37 + k * .135, y + .10)], gl if (k + int(y * 10)) % 5 else (232, 208, 140))
        wheels(d, P, (.52, 1.02), .755, .062)
    elif kind in ("car", "hearse", "van", "icecream", "lorry", "float"):
        if kind == "car":
            pts = [(.24, .60), (.27, .55), (.48, .53), (.60, .40), (1.14, .40), (1.25, .54), (1.27, .68), (.23, .68)]
            win = [[(.51, .53), (.615, .425), (.76, .425), (.76, .53)], [(.79, .425), (.95, .425), (.95, .53), (.79, .53)], [(.98, .425), (1.12, .425), (1.19, .53), (.98, .53)]]
        elif kind == "hearse":
            pts = [(.16, .60), (.20, .55), (.44, .53), (.55, .38), (1.24, .38), (1.32, .53), (1.33, .68), (.15, .68)]
            win = [[(.47, .53), (.565, .41), (.70, .41), (.70, .53)], [(.73, .41), (1.22, .41), (1.28, .53), (.73, .53)]]
        elif kind == "float":
            pts = [(.24, .36), (.50, .36), (.50, .42), (1.26, .42), (1.26, .70), (.24, .70)]
            win = [[(.26, .39), (.40, .39), (.40, .52), (.26, .52)]] + [[(.55 + k * .115, .45), (.645 + k * .115, .45), (.645 + k * .115, .61), (.55 + k * .115, .61)] for k in range(6)]
        elif kind == "lorry":
            pts = [(.18, .44), (.24, .34), (.44, .34), (.44, .50), (.50, .38), (1.32, .30), (1.32, .64), (1.32, .70), (.18, .70)]
            win = [[(.22, .45), (.27, .37), (.40, .37), (.40, .47), (.22, .47)]]
        else:
            pts = [(.26, .52), (.36, .34), (1.24, .32), (1.26, .70), (.24, .70), (.24, .56)]
            win = [[(.30, .51), (.385, .37), (.52, .37), (.52, .51)], [(.62, .38), (1.06, .38), (1.06, .52), (.62, .52)]]
        poly(d, P, pts, c)
        ys = [p[1] for p in pts]
        poly(d, P, [(pts[0][0] + .0, .62), (pts[-2][0], .62), (pts[-2][0], max(ys)), (pts[-1][0], max(ys))], dk)
        for w in win:
            poly(d, P, w, gl if kind != "float" else (226, 222, 205))
        if kind == "icecream":
            poly(d, P, [(.72, .32), (.80, .13), (.88, .32)], (222, 170, 96))
            d.ellipse([*P(.70, .06), *P(.90, .22)], fill=(240, 226, 206))
        wheels(d, P, (.42, 1.08), .70, .072)
    elif kind == "caravan":
        poly(d, P, [(.32, .38), (.40, .28), (1.10, .28), (1.18, .38), (1.20, .66), (.30, .66)], c)
        poly(d, P, [(.30, .54), (1.20, .54), (1.20, .60), (.30, .60)], mixc(c, (150, 60, 30), .6))
        for x in (.40, .92):
            poly(d, P, [(x, .35), (x + .18, .35), (x + .18, .49), (x, .49)], gl)
        poly(d, P, [(.68, .34), (.82, .34), (.82, .64), (.68, .64)], lt)
        poly(d, P, [(.10, .63), (.32, .60), (.32, .63), (.10, .66)], dk)
        wheels(d, P, (.80,), .68, .06)
    elif kind == "tower":
        for x, k in ((.42, 1.0), (.88, .84), (1.22, .66)):
            y1, y0 = .80, .80 - .62 * k
            L = [(x - (.17 * (1 - 1.1 * t + .75 * t * t)) * k, y1 + (y0 - y1) * t) for t in np.linspace(0, 1, 12)]
            R = [(2 * x - p[0], p[1]) for p in L]
            poly(d, P, L + R[::-1], c)
            poly(d, P, [((p[0] + x * .6) / 1.6, p[1]) for p in L] + [((p[0] * .3 + x * .7), p[1]) for p in L][::-1], lt)
            poly(d, P, [((p[0] * .6 + x * .4), p[1]) for p in R] + R[::-1], dk)
            for j in range(5):
                q = .05 + .035 * j
                d.ellipse([*P(x - q + .05 * j, y0 - .05 - .075 * j - q), *P(x + q + .05 * j, y0 - .05 - .075 * j + q)], fill=mixc((236, 230, 214), (150, 150, 150), .1 * j))
    elif kind in ("tank", "apc"):
        poly(d, P, [(.26, .56), (.40, .50), (1.14, .50), (1.28, .58), (1.22, .72), (.32, .72)], c)
        poly(d, P, [(.30, .64), (1.25, .64), (1.20, .76), (.36, .76)], (28, 26, 22))
        if kind == "tank":
            poly(d, P, [(.58, .50), (.62, .38), (.94, .36), (1.02, .50)], lt)
            poly(d, P, [(.12, .415), (.64, .41), (.64, .445), (.12, .435)], dk)
        else:
            poly(d, P, [(.46, .50), (.50, .40), (1.10, .40), (1.14, .50)], lt)
        for k in range(6):
            x = .40 + k * .15
            d.ellipse([*P(x - .05, .655), *P(x + .05, .755)], fill=dk)
    elif kind in ("ship", "ferry", "dredger", "sub"):
        if kind == "sub":
            poly(d, P, [(.14, .64), (.24, .57), (1.24, .56), (1.40, .64), (1.30, .70), (.24, .70)], dk)
            poly(d, P, [(.66, .57), (.69, .40), (.88, .40), (.93, .57)], c)
            poly(d, P, [(.77, .40), (.77, .27), (.79, .27), (.79, .40)], dk)
        else:
            poly(d, P, [(.12, .56), (1.40, .54), (1.30, .72), (.24, .72)], c)
            poly(d, P, [(.20, .66), (1.34, .65), (1.30, .72), (.24, .72)], mixc(c, (110, 24, 16), .7))
            poly(d, P, [(.46, .56), (.48, .44), (1.10, .43), (1.14, .55)], (214, 206, 186))
            poly(d, P, [(.56, .44), (.58, .35), (.92, .35), (.94, .44)], (196, 188, 168))
            for x in ((.68, .84) if kind == "ship" else (.74,)):
                poly(d, P, [(x, .35), (x + .01, .18), (x + .09, .18), (x + .10, .35)], mixc(c, (190, 60, 24), .5))
            if kind == "dredger":
                for a, b in (((.22, .56), (.34, .20)), ((.34, .20), (.60, .44)), ((.26, .56), (.34, .24))):
                    d.line([P(*a), P(*b)], fill=dk, width=int(P(.018, 0)[0] - P(0, 0)[0]))
            for k in range(9):
                poly(d, P, [(.52 + k * .065, .475), (.555 + k * .065, .475), (.555 + k * .065, .505), (.52 + k * .065, .505)], (60, 66, 70))
        for k in range(26):
            x = r.uniform(0, 1.52)
            y = r.uniform(.70, .96)
            poly(d, P, [(x, y), (x + r.uniform(.05, .2), y - .008), (x + r.uniform(.05, .2), y + .012)], mixc((196, 206, 200), (40, 66, 80), r.uniform(.1, .8)))
    elif kind in ("biplane", "prop", "jet"):
        def R(pts, a=-.16, cx=.76, cy=.46):
            return [(cx + (x - cx) * math.cos(a) - (y - cy) * math.sin(a), cy + (x - cx) * math.sin(a) + (y - cy) * math.cos(a)) for x, y in pts]
        if kind == "jet":
            poly(d, P, R([(.08, .47), (.34, .42), (1.22, .40), (1.32, .46), (1.20, .52), (.40, .52)]), c)
            poly(d, P, R([(.62, .49), (1.18, .74), (1.24, .72), (1.08, .49)]), dk)
            poly(d, P, R([(.98, .42), (1.22, .20), (1.32, .20), (1.24, .43)]), lt)
            poly(d, P, R([(.38, .42), (.48, .36), (.62, .365), (.66, .41)]), gl)
            poly(d, P, R([(1.30, .44), (1.50, .46), (1.30, .49)]), (250, 186, 84))
        else:
            poly(d, P, R([(.20, .44), (.30, .38), (.70, .38), (1.32, .43), (1.32, .48), (.70, .54), (.28, .53), (.20, .50)]), c)
            poly(d, P, R([(.40, .36), (.70, .30), (.80, .33), (.52, .40)] if kind == "prop" else [(.30, .26), (.78, .24), (.78, .275), (.30, .295)]), gl if kind == "prop" else lt)
            poly(d, P, R([(.36, .50), (.94, .66), (.98, .62), (.66, .47)] if kind == "prop" else [(.30, .56), (.78, .55), (.78, .585), (.30, .595)]), dk)
            poly(d, P, R([(1.18, .44), (1.30, .26), (1.38, .28), (1.35, .46)]), lt)
            if kind == "biplane":
                for x in (.36, .70):
                    d.line([P(*q) for q in R([(x, .28), (x, .57)])], fill=dk, width=int(P(.012, 0)[0] - P(0, 0)[0]))
                wheels(d, P, (.46,), .70, .045)
            d.ellipse([*P(.115, .27), *P(.175, .75)], fill=(196, 190, 176))
            d.ellipse([*P(1.0 - .05, .44), *P(1.0 + .05, .54)], fill=(176, 30, 20))
            d.ellipse([*P(1.0 - .022, .468), *P(1.0 + .022, .512)], fill=(226, 218, 196))
    elif kind == "heli":
        poly(d, P, [(.34, .46), (.44, .34), (.70, .33), (.82, .42), (1.32, .40), (1.32, .44), (.84, .54), (.60, .60), (.40, .57)], c)
        poly(d, P, [(.35, .46), (.44, .355), (.56, .35), (.56, .48)], gl)
        poly(d, P, [(.10, .265), (1.14, .235), (1.14, .25), (.10, .28)], (40, 38, 34))
        poly(d, P, [(1.28, .28), (1.34, .27), (1.36, .52), (1.31, .53)], dk)
        for a, b in (((.42, .66), (.84, .66)), ((.50, .58), (.48, .66)), ((.72, .57), (.74, .66))):
            d.line([P(*a), P(*b)], fill=(40, 38, 34), width=int(P(.014, 0)[0] - P(0, 0)[0]))
    elif kind == "loco":
        poly(d, P, [(.20, .44), (.94, .44), (.94, .30), (1.26, .30), (1.26, .68), (.20, .68)], c)
        poly(d, P, [(.20, .44), (.94, .44), (.94, .49), (.20, .49)], lt)
        poly(d, P, [(.28, .44), (.27, .24), (.37, .24), (.36, .44)], dk)
        d.ellipse([*P(.52, .37), *P(.62, .47)], fill=(196, 150, 60))
        poly(d, P, [(1.00, .35), (1.18, .35), (1.18, .47), (1.00, .47)], (232, 196, 120))
        for k in range(6):
            q = .05 + .03 * k
            d.ellipse([*P(.32 - q + .09 * k, .20 - .04 * k - q), *P(.32 + q + .09 * k, .20 - .04 * k + q)], fill=(214, 206, 192))
        wheels(d, P, (.32, .54, .76, .98, 1.16), .70, .085, (150, 34, 22))
    elif kind in ("crane", "rig"):
        w = int(P(.02, 0)[0] - P(0, 0)[0])
        if kind == "crane":
            for a, b in (((.62, .82), (.62, .16)), ((.70, .82), (.70, .16)), ((.18, .24), (1.36, .20)), ((.18, .28), (1.36, .24)), ((.66, .06), (.24, .24)), ((.66, .06), (1.20, .22)), ((1.18, .24), (1.18, .52))):
                d.line([P(*a), P(*b)], fill=c, width=w)
            for k in range(8):
                d.line([P(.62, .80 - k * .075), P(.70, .725 - k * .075)], fill=c, width=max(1, w // 2))
            poly(d, P, [(.20, .26), (.34, .26), (.34, .36), (.20, .36)], dk)
            poly(d, P, [(1.10, .52), (1.26, .52), (1.26, .58), (1.10, .58)], lt)
        else:
            for x in (.40, .64, .90, 1.14):
                d.line([P(x, .86), P(x + (.03 if x < .77 else -.03), .46)], fill=dk, width=w * 2)
            poly(d, P, [(.32, .40), (1.22, .40), (1.22, .48), (.32, .48)], c)
            poly(d, P, [(.80, .40), (.86, .06), (.90, .06), (.98, .40)], mixc(c, (200, 60, 20), .5))
            poly(d, P, [(.38, .28), (.70, .28), (.70, .40), (.38, .40)], lt)
            poly(d, P, [(1.20, .40), (1.34, .22), (1.36, .23), (1.24, .41)], dk)
            d.ellipse([*P(1.30, .10), *P(1.42, .25)], fill=(250, 170, 60))
    elif kind == "skip":
        poly(d, P, [(.26, .42), (1.26, .42), (1.12, .74), (.40, .74)], c)
        poly(d, P, [(.33, .58), (1.19, .58), (1.12, .74), (.40, .74)], dk)
        for k in range(9):
            x = .34 + k * .1
            poly(d, P, [(x, .43), (x + r.uniform(-.1, .1), .43 - r.uniform(.05, .22)), (x + r.uniform(.08, .16), .43)], mixc((120, 96, 70), (190, 180, 160), r.random()))
    elif kind == "toilet":
        poly(d, P, [(.52, .16), (1.00, .16), (1.00, .82), (.52, .82)], c)
        poly(d, P, [(.50, .10), (1.02, .10), (1.04, .18), (.48, .18)], lt)
        poly(d, P, [(.58, .24), (.90, .24), (.90, .80), (.58, .80)], dk)
        poly(d, P, [(.66, .30), (.82, .30), (.82, .36), (.66, .36)], (222, 214, 196))
        d.ellipse([*P(.84, .50), *P(.88, .54)], fill=(190, 40, 24))
    elif kind in ("bungalow", "block"):
        if kind == "bungalow":
            poly(d, P, [(.22, .50), (1.30, .50), (1.30, .76), (.22, .76)], c)
            poly(d, P, [(.14, .52), (.40, .30), (1.12, .30), (1.38, .52)], dk)
            poly(d, P, [(.98, .20), (1.06, .20), (1.06, .36), (.98, .36)], dk)
            for x in (.30, .96):
                poly(d, P, [(x, .56), (x + .24, .56), (x + .24, .68), (x, .68)], (236, 200, 116))
            poly(d, P, [(.68, .55), (.80, .55), (.80, .76), (.68, .76)], (120, 40, 26))
        else:
            for k in range(6):
                y = .74 - k * .105
                poly(d, P, [(.20, y - .055), (1.32, y - .055), (1.32, y), (.20, y)], c if k % 2 else lt)
                poly(d, P, [(.24, y), (1.28, y), (1.28, y + .05), (.24, y + .05)], (26, 26, 26))
                for x in (.24, .50, .76, 1.02, 1.26):
                    poly(d, P, [(x, y), (x + .03, y), (x + .03, y + .05), (x, y + .05)], dk)
    elif kind == "tractor":
        poly(d, P, [(.36, .46), (.78, .44), (.78, .60), (.36, .62)], c)
        poly(d, P, [(.78, .24), (1.10, .24), (1.14, .60), (.78, .60)], dk)
        poly(d, P, [(.82, .28), (1.06, .28), (1.08, .44), (.82, .44)], gl)
        poly(d, P, [(.46, .46), (.46, .26), (.49, .26), (.49, .46)], (30, 28, 26))
        wheels(d, P, (1.02,), .62, .17, (196, 160, 40))
        wheels(d, P, (.46,), .69, .10, (196, 160, 40))
    elif kind == "roller":
        poly(d, P, [(.42, .42), (1.12, .42), (1.16, .62), (.42, .62)], c)
        poly(d, P, [(.72, .18), (1.18, .18), (1.18, .22), (.72, .22)], lt)
        for x in (.76, 1.12):
            poly(d, P, [(x, .22), (x + .02, .22), (x + .02, .44), (x, .44)], dk)
        wheels(d, P, (.40,), .62, .17, (150, 146, 136))
        wheels(d, P, (1.08,), .64, .15, (60, 56, 50))
    elif kind == "gas":
        poly(d, P, [(.34, .34), (1.18, .34), (1.18, .78), (.34, .78)], c)
        d.ellipse([*P(.34, .28), *P(1.18, .40)], fill=lt)
        poly(d, P, [(.98, .36), (1.18, .34), (1.18, .78), (.98, .78)], dk)
        w = max(1, int(P(.012, 0)[0] - P(0, 0)[0]))
        for k in range(8):
            x = .28 + k * .137
            d.line([P(x, .80), P(x, .14)], fill=dk, width=w)
        for y in (.14, .30, .46, .62):
            d.line([P(.28, y), P(1.24, y)], fill=dk, width=w)
    elif kind == "lighthouse":
        poly(d, P, [(.68, .80), (.72, .24), (.86, .24), (.90, .80)], (222, 212, 190))
        for a, b in ((.38, .50), (.62, .74)):
            poly(d, P, [(.715 - (a - .24) * .07, a), (.865 + (a - .24) * .07, a), (.865 + (b - .24) * .07, b), (.715 - (b - .24) * .07, b)], c)
        poly(d, P, [(.72, .14), (.86, .14), (.86, .24), (.72, .24)], (252, 220, 130))
        poly(d, P, [(.70, .14), (.79, .06), (.88, .14)], dk)
        poly(d, P, [(.50, .82), (.60, .76), (1.00, .75), (1.12, .84)], (60, 54, 46))
    elif kind == "airship":
        d.ellipse([*P(.18, .26), *P(1.34, .58)], fill=c)
        d.ellipse([*P(.26, .27), *P(1.28, .42)], fill=lt)
        poly(d, P, [(.62, .57), (.92, .57), (.88, .64), (.66, .64)], dk)
        poly(d, P, [(1.16, .34), (1.36, .22), (1.38, .30), (1.26, .42)], dk)
        poly(d, P, [(1.16, .50), (1.36, .62), (1.38, .54), (1.26, .42)], dk)


SKIES = [("2e4c66", "c9b48a", "5b4a34"), ("7a3b22", "f0b45a", "3a2a1e"), ("20303a", "8f9a92", "33342c"), ("4b6a7a", "d8cfae", "6b6144"), ("1a2233", "b0603a", "221c1a"), ("5a7f8c", "e8dcb8", "77704c"),
         ("6a5a3a", "e6c980", "4a3c26"), ("33404a", "c2bfae", "4c4a3e")]
KITS = [("bus", "DOUBLE DECKER", "EMPTY", "24", "9e2418"), ("car", "BEIGE ESTATE", "", "24", "a89468"), ("caravan", "CARAVAN, DAMP", "", "24", "d8ccb0"), ("float", "MILK FLOAT", "MK II", "35", "c8b06a"),
        ("tower", "COOLING TOWERS", "THREE", "500", "8d8678"), ("tank", "TANK, STUCK", "", "35", "5f6040"), ("ship", "H.M.S. REGRETTABLE", "", "350", "4e5a60"), ("ferry", "THE LAST FERRY", "", "200", "2f5a78"),
        ("biplane", "BIPLANE, LOST", "", "48", "8e6a30"), ("prop", "NIGHT FIGHTER", "BY DAY", "72", "4a5a44"), ("jet", "JET AGE", "IT PASSED", "72", "8a9496"), ("crane", "TOWER CRANE", "", "100", "c89a28"),
        ("sub", "SUBMARINE", "LEAKS", "144", "39444a"), ("loco", "BRANCH LINE", "CLOSED", "76", "2f5a3a"), ("heli", "AIR SEA RESCUE", "NOT TODAY", "72", "c8a020"), ("skip", "SKIP, FULL", "", "24", "b88a18"),
        ("toilet", "SITE TOILET", "OCCUPIED", "12", "2f6a8a"), ("bungalow", "BUNGALOW", "", "87", "b8a07a"), ("dredger", "DREDGER No. 6", "", "200", "7a4a20"), ("lorry", "GRITTING LORRY", "", "35", "c08a18"),
        ("hearse", "HEARSE", "WITH FLOWERS", "24", "24221f"), ("van", "BURGER VAN", "CLOSED", "24", "b8462c"), ("icecream", "ICE CREAM VAN", "NOVEMBER", "24", "d2a8a0"), ("tractor", "TRACTOR", "STOLEN", "32", "a83020"),
        ("block", "MULTI-STOREY", "LEVEL 5 SHUT", "160", "8f8a7c"), ("gas", "GASHOLDER", "", "200", "5a7468"), ("lighthouse", "LIGHTHOUSE", "AUTOMATED", "100", "a02c1c"), ("roller", "ROAD ROLLER", "", "35", "4a7a4a"),
        ("apc", "TROOP CARRIER", "NO TROOPS", "35", "6a6244"), ("airship", "AIRSHIP", "BRIEFLY", "500", "9a9080"), ("van", "COUNCIL MINIBUS", "", "24", "c4bfae"), ("rig", "OIL RIG", "", "300", "b07a20")]
BRANDS = [("GLUMM", "bowlby", "b01e14", "f0dcae"), ("SPRUE & SON", "alfa", "1f3f6e", "ecd9a4"), ("TEDIUM", "racing", "d99a16", "1c1814"), ("BLEAK", "anton", "191817", "e2d4b2")]


def paint(kind, col, sky, w, h, seed):
    """The painting on a box."""
    r = random.Random(seed)
    rng = np.random.default_rng(seed)
    W, H = w * S, h * S
    a, b, g = (np.array(hexc(q), np.float32) for q in sky)
    hz = {"ship": .62, "ferry": .62, "dredger": .62, "sub": .60, "rig": .74, "jet": .93, "prop": .92, "biplane": .86, "airship": .88, "heli": .86}.get(kind, .70)
    y = np.linspace(0, 1, H)[:, None, None]
    n = noise(W, H, W / 5, rng)[..., None]
    t = np.clip(y / hz + (n - .5) * .5, 0, 1)
    im = a * (1 - t) + b * t
    im = im + np.clip(n - .55, 0, 1) * 150 * (1 - y)
    sea = np.array(hexc("33505c"), np.float32) if kind in ("ship", "ferry", "dredger", "sub", "rig") else g
    n2 = noise(W, H, W / 14, rng, 5)[..., None]
    gr = sea * (.65 + .7 * n2) * (1.15 - .5 * (y - hz) / max(.05, 1 - hz))
    im = np.where(y > hz + (n2 - .5) * .04, gr, im)
    pic = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(pic)
    k = min(W / 1.52, H / .92)
    ox, oy = (W - 1.52 * k) / 2, (H - .92 * k) / 2

    def P(x, yy):
        return (ox + x * k, oy + yy * k)
    if hz < .8 and sea is g:
        d.ellipse([*P(.18, .70), *P(1.36, .84)], fill=tuple(int(v * .45) for v in g))
    lay = Image.new("RGB", pic.size)
    before = np.asarray(pic).astype(np.int16)
    subject(kind, d, P, col, r)
    after = np.asarray(pic).astype(np.float32)
    m = (np.abs(after - before).sum(2) > 4).astype(np.float32)
    e = np.clip(m - ndi.shift(m, (S * 1.6, S * 1.2), order=1), 0, 1)
    sh = ndi.gaussian_filter(m, S * 1.5)
    after = after * (1 + (noise(W, H, W / 40, rng)[..., None] - .5) * .5) + e[..., None] * np.array([95, 85, 60]) - (np.clip(sh - ndi.shift(sh, (-S * 2, -S * 2), order=1), 0, 1) * m)[..., None] * 60
    pic = Image.fromarray(np.clip(after, 0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
    return pic


def lid(k, w, h, tall=False):
    kind, name, sub, sc, col = KITS[k]
    br = BRANDS[(k // 8) % 4] if k < 32 else BRANDS[0]
    bc, ink = hexc(br[2]), hexc(br[3])
    im = paint(kind, hexc(col), SKIES[(k * 5 + k // 8) % 8], w, h, 100 + k)
    d = ImageDraw.Draw(im)
    W, H = im.size
    b = k // 8
    if b == 0:                                          # oval badge, title at the foot
        d.rectangle([0, H * .80, W, H], fill=bc)
        d.ellipse([W * .02, H * .03, W * (.30 if not tall else .5), H * .22], fill=bc, outline=ink, width=S * 2)
        text(d, br[0], (W * .05, H * .07, W * (.27 if not tall else .46), H * .18), br[1], ink)
        text(d, name, (W * .04, H * .835, W * .76, H * .965), "gothic", ink, "lm")
        text(d, "1/" + sc, (W * .80, H * .85, W * .97, H * .95), "anton", ink, "rm")
    elif b == 1:                                        # band across the top
        d.rectangle([0, 0, W, H * .19], fill=bc)
        text(d, br[0], (W * .03, H * .04, W * .5, H * .15), br[1], ink, "lm")
        text(d, "1:" + sc + " SCALE", (W * .66, H * .055, W * .97, H * .135), "barlow", ink, "rm")
        d.rectangle([W * .0, H * .84, W * .72, H * .96], fill=ink)
        text(d, name, (W * .03, H * .858, W * .69, H * .942), "bebas", hexc("1a1714"), "lm")
    elif b == 2:                                        # yellow side stripe
        q = .20 if not tall else .26
        d.rectangle([0, 0, W * q, H], fill=bc)
        t = Image.new("L", (int(H * .9), int(W * q * .8)), 0)
        text(ImageDraw.Draw(t), br[0], (0, 0, t.width, t.height), br[1], 255)
        t = t.rotate(90, expand=True)
        im.paste(Image.new("RGB", t.size, ink), (int(W * q * .1), int(H * .05)), t)
        d = ImageDraw.Draw(im)
        text(d, name, (W * (q + .03), H * .04, W * .97, H * .19), "passion", (244, 232, 200), "rm", (20, 18, 16), S * 1.5)
        text(d, "1/" + sc, (W * .80, H * .86, W * .97, H * .96), "anton", (244, 232, 200), "rm", (20, 18, 16), S)
    else:                                               # black frame, serious
        d.rectangle([0, 0, W - 1, H - 1], outline=bc, width=int(H * .05))
        d.rectangle([0, H * .76, W, H], fill=bc)
        text(d, br[0], (W * .06, H * .80, W * .30, H * .93), br[1], (190, 40, 24), "lm")
        text(d, name, (W * .36, H * .79, W * .95, H * .885), "stencil", ink, "rm")
        text(d, (sub or "PLASTIC CONSTRUCTION KIT") + "   1:" + sc, (W * .36, H * .905, W * .95, H * .955), "barlow", ink, "rm")
    if sub and b != 3:
        text(d, sub, (W * .62, H * (.70 if b != 1 else .74), W * .97, H * (.77 if b != 1 else .81)), "barlow", (240, 226, 190), "rm", (20, 16, 12), S)
    return im.resize((w, h), Image.LANCZOS)


def side(k, w, h, short=False):
    kind, name, sub, sc, col = KITS[k]
    b = k // 8
    br = BRANDS[b]
    bc, ink = hexc(br[2]), hexc(br[3])
    W, H = w * S, h * S
    base = {0: bc, 1: ink, 2: bc, 3: bc}[b]
    im = Image.new("RGB", (W, H), base)
    d = ImageDraw.Draw(im)
    fg = {0: ink, 1: hexc("1a1714"), 2: ink, 3: ink}[b]
    if not short:
        p = paint(kind, hexc(col), SKIES[(k * 5 + b) % 8], int(h * 1.55), h, 300 + k)
        x0 = {0: .22, 1: .80, 2: .0, 3: .78}[b]
        im.paste(p, (int(W * x0), 0))
        if b == 1:
            d.rectangle([0, 0, W * .27, H], fill=bc)
            text(d, br[0], (W * .015, H * .2, W * .255, H * .8), br[1], ink)
            text(d, name, (W * .29, H * .16, W * .78, H * .66), "bebas", fg, "lm")
            text(d, "SCALE 1:" + sc, (W * .29, H * .72, W * .6, H * .90), "barlow", fg, "lm")
        elif b == 0:
            d.ellipse([W * .01, H * .12, W * .20, H * .88], fill=ink)
            text(d, br[0], (W * .03, H * .28, W * .18, H * .72), br[1], bc)
            text(d, name, (W * .45, H * .16, W * .86, H * .84), "gothic", fg, "lm")
            text(d, "1/" + sc, (W * .88, H * .25, W * .985, H * .75), "anton", fg, "rm")
        elif b == 2:
            text(d, br[0], (W * .24, H * .18, W * .44, H * .82), br[1], fg, "lm")
            text(d, name, (W * .47, H * .15, W * .86, H * .85), "passion", (150, 24, 14), "lm")
            text(d, "1/" + sc, (W * .88, H * .25, W * .985, H * .75), "anton", fg, "rm")
        else:
            text(d, br[0], (W * .02, H * .15, W * .17, H * .85), br[1], (190, 40, 24), "lm")
            text(d, name, (W * .20, H * .20, W * .66, H * .80), "stencil", fg, "lm")
            text(d, "1:" + sc, (W * .68, H * .28, W * .77, H * .72), "barlow", fg, "rm")
    else:
        if b == 1:
            d.rectangle([0, 0, W, H * .42], fill=bc)
            text(d, br[0], (W * .05, H * .08, W * .6, H * .36), br[1], ink, "lm")
            text(d, name, (W * .05, H * .50, W * .95, H * .92), "bebas", fg, "lm")
        else:
            text(d, br[0], (W * .04, H * .12, W * .40, H * .88), br[1], (190, 40, 24) if b == 3 else fg, "lm")
            text(d, name, (W * .45, H * .18, W * .96, H * .60), {0: "gothic", 2: "passion", 3: "stencil"}[b], fg, "lm")
            text(d, "1:" + sc, (W * .45, H * .66, W * .7, H * .90), "barlow", fg, "lm")
    return im.resize((w, h), Image.LANCZOS)


def age(a, seed):
    """Twenty years under strip light: paler, yellower, scuffed along the edges."""
    rng = np.random.default_rng(seed)
    h, w = a.shape[:2]
    l = a.mean(2, keepdims=True)
    f = .16 + .16 * rng.random()
    a = a * (1 - f) + (l * .75 + 45) * f * np.array([1.06, 1.0, .84])
    a = a * (.90 + .2 * noise(w, h, 30, rng)[..., None])
    yy, xx = np.mgrid[0:h, 0:w]
    e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)).astype(np.float32)
    n = noise(w, h, 5, rng, 3)
    s = np.clip(np.exp(-e / 1.3) * 1.5 * n, 0, 1)[..., None] * .75
    s = np.maximum(s, (np.clip(noise(w, h, 9, rng, 4) - .86, 0, 1) * 5)[..., None] * .5)
    return a * (1 - s) + np.array([176, 160, 130]) * s


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    sheet = np.zeros((CH * 8, CW * 4, 3), np.float32) + 90
    places = []
    for k in range(32):
        x, y = k % 4 * CW, k // 4 * CH
        e = {}
        for name, (x0, y0, x1, y1), im in (("lid", LID, lid(k, 320, 210)), ("long", LONG, side(k, 320, 44)), ("short", SHORT, side(k, 188, 44, True)), ("tall", TALL, lid(k, 188, 210, True))):
            sheet[y + y0:y + y1, x + x0:x + x1] = age(np.asarray(im, np.float32), k * 7 + x0 + y0)
            e[name] = [round(v, 5) for v in ((x + x0 + 1) / 2048, 1 - (y + y1 - 1) / 2048, (x + x1 - 1) / 2048, 1 - (y + y0 + 1) / 2048)]
        places.append(e)
    im = Image.fromarray(np.clip(sheet, 0, 255).astype(np.uint8))
    im.save(os.path.join(OUT, "room_kits_diff.jpg"), quality=90, subsampling=0)
    r = np.random.default_rng(3)
    Image.new("RGB", (16, 16), (128, 128, 255)).save(os.path.join(OUT, "room_kits_nor.jpg"), quality=95)
    n = noise(512, 512, 60, r)
    arm = np.stack([np.full_like(n, 255), 88 + 90 * n, np.zeros_like(n)], -1)
    Image.fromarray(arm.astype(np.uint8)).save(os.path.join(OUT, "room_kits_arm.jpg"), quality=88)
    json.dump(places, open(os.path.join(HERE, "kits.json"), "w"))
    print("kits", im.size)
