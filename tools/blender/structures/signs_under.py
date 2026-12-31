"""Labels, tape, biro and marker pen for the furniture of the third map, The Floor. All of it on one sheet, sign_under.

usage: python -I signs_under.py [--sheet out.jpg]            everything, packed anew
       python -I signs_under.py --late name [name...]     only these; what has a place keeps it
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import signs  # noqa: E402
from signs import OUT, SS, Sign, ellipse, frame, line, noise, poly, rgb, rrect, sstep, star  # noqa: E402
from signs_area import pack, smaller  # noqa: E402

signs.F.update(marker="../fonts/PermanentMarker-Regular.ttf", type="courierprime/CourierPrime-Bold.ttf", cond="barlowcondensed/BarlowCondensed-Bold.ttf")
INK, BIRO, RED, PAPER, TAPE = "#1a1714", "#1d2a52", "#a32a1c", "#cbb994", "#c2a874"
CHALK = "#eadfc4"                 # on bare cardboard: red and blue drown there in the orange light of the shop


def solid(s):
    s.alpha = np.ones((s.h, s.w), np.float32)
    return s


def torn(s, left=26, right=26, seed=1, teeth=3.0):
    """Tape torn off a roll: straight above and below, ragged at both ends, a little see-through."""
    r = np.random.default_rng(seed)
    x = np.arange(s.w)[None, :]
    a = np.ones((s.h, s.w), np.float32)
    for side, n in ((0, left), (1, right)):
        if not n:
            continue
        e = ndi.gaussian_filter1d(r.uniform(-1, 1, s.h), teeth) * n * 1.4 + ndi.gaussian_filter1d(r.uniform(-1, 1, s.h), s.h / 5) * n * 4 + n
        e = np.clip(e, 2, n * 3)[:, None]
        a *= sstep(e - 1.2, e + 1.2, x if side == 0 else s.w - 1 - x)
    s.alpha = a
    return s


def tape(w, h, seed, col=TAPE):
    """Masking tape that has been there for years: crepe, creases, a brown edge."""
    s = Sign(w, h, col, 900 + seed)
    crepe = noise(w, h, 5, seed * 7 + 1, 3, (0.5, 9))
    s.im *= (1 + (crepe[..., None] - 0.5) * 0.30)
    s.im *= (1 + (noise(w, h, 90, seed * 7 + 2, 4)[..., None] - 0.5) * 0.35)
    y = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None, None]
    s.im *= 1 - 0.30 * np.exp(-y / 5.0)
    s.keep[:] = 0
    return s


def paper(w, h, seed, col=PAPER, r=0, stains=2, fold=True):
    """Old card or paper: foxed, folded once, brown at the edges."""
    s = Sign(w, h, col, 930 + seed)
    s.im *= 1 + (noise(w, h, 120, seed * 5 + 1, 5)[..., None] - 0.5) * 0.30
    s.im *= 1 + (noise(w, h, 4, seed * 5 + 2, 2)[..., None] - 0.5) * 0.10
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy))
    s.im *= 1 - 0.38 * np.exp(-d / (0.035 * min(w, h)))[..., None] * (0.5 + noise(w, h, 40, seed * 5 + 3, 3))[..., None]
    q = np.random.default_rng(seed)
    for _ in range(stains):                                         # tea
        cx, cy, R = q.uniform(0.1, 0.9) * w, q.uniform(0.1, 0.9) * h, q.uniform(0.10, 0.24) * max(w, h)
        dd = np.hypot(xx - cx, yy - cy) + (noise(w, h, 30, seed * 9 + 4, 3) - 0.5) * 24
        a = (np.exp(-((dd - R) / 3.5) ** 2) * 0.5 + sstep(R, R - 6, dd) * 0.13)[..., None]
        s.im = s.im * (1 - a) + s.im * rgb("#8a5a2c") * 1.2 * a
    if fold:
        x = w * 0.5 + (yy - h / 2) * 0.01
        s.im *= (1 + 0.22 * np.exp(-((xx - x + 1.5) / 1.6) ** 2) - 0.30 * np.exp(-((xx - x - 1.5) / 2.0) ** 2))[..., None]
    solid(s)
    if r:
        m = s.blank()
        rrect(0, 0, w, h, r)(ImageDraw.Draw(m), SS)
        s.alpha = s.arr(m)
    return s


def aged(s, k=0.25, fade=0.10):
    a = s.alpha
    s.fade(fade, "#c9b78e", 0.25)
    s.scratches(5, "#8f7c58", 0.25)
    s.grime(k)
    s.alpha = a
    return s


def pen(s, t, x, y, w, h, f="hand", col=BIRO, **k):
    k = {"jitter": 2.2, "brush": 0.22, "wob": 0.35, **k}
    return s.text(t, x, y, f=f, col=col, box=(w, h), **k)


def ink(w, h, seed, fn, flake=0.05):
    """Written straight on wood or board: everything else is transparent."""
    s = Sign(w, h, "#808080", 960 + seed)
    fn(s)
    s.decal(flake, 9, 0.25)
    return s


def stamp(s, t, x, y, w, h, ang=-12, col="#6b2a5c", sub=None):
    """Rubber stamp in a frame, too little ink on one side."""
    m = Image.new("L", (int(w * SS), int(h * SS)), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([3 * SS, 3 * SS, (w - 3) * SS, (h - 3) * SS], 9 * SS, outline=255, width=int(max(3, h * 0.05) * SS))
    f = signs.font("alfa", h * (0.50 if not sub else 0.40) * SS)
    k = min(1.0, (w - 26) * SS / f.getlength(t))
    f = signs.font("alfa", h * (0.50 if not sub else 0.40) * SS * k)
    d.text((w * SS / 2, h * SS * (0.50 if not sub else 0.38)), t, font=f, fill=255, anchor="mm")
    if sub:
        d.text((w * SS / 2, h * SS * 0.76), sub, font=signs.font("cond", h * 0.24 * SS), fill=255, anchor="mm")
    m = m.rotate(ang, Image.BICUBIC, expand=True)
    full = s.blank()
    full.paste(m, (int(x * SS - m.width / 2), int(y * SS - m.height / 2)))
    a = s.arr(full) * np.clip(0.25 + 1.5 * noise(s.w, s.h, 26, s.sd(), 4), 0, 1) * np.clip(0.4 + noise(s.w, s.h, 4, s.sd(), 2), 0, 1)
    s.paint(a, col, 0.85, 0.1, 0)


def table(I):
    # price tag on a string: 6.4 x 10.4 m, both sides
    for name, seed in (("tag_front", 1), ("tag_back", 2)):
        s = paper(410, 666, seed, "#c9ad78", stains=1, fold=False)
        m = s.blank()
        poly([(92, 0), (318, 0), (410, 92), (410, 666), (0, 666), (0, 92)])(ImageDraw.Draw(m), SS)
        s.alpha = s.arr(m)
        s.draw(ellipse(205, 74, 44, 44), "#8a3b25", wob=0.1)
        if name == "tag_front":
            pen(s, "TABLE", 205, 216, 330, 92, "marker", INK)
            pen(s, "£4", 205, 372, 250, 150, "marker", RED)
            pen(s, "WOBBLES.", 205, 520, 320, 60, "marker", INK)
            s.draw(line([(52, 584), (364, 574)], 5), INK, wob=0.6)
            pen(s, "PRICE INCLUDES WOBBLE", 205, 622, 330, 26, "hand", BIRO)
        else:
            pen(s, "PAID IN FULL", 205, 190, 320, 44, "hand", BIRO)
            pen(s, "APRIL 1979.", 205, 262, 320, 44, "hand", BIRO)
            pen(s, "WILL COLLECT", 205, 350, 330, 44, "hand", BIRO)
            pen(s, "THURSDAY.", 205, 420, 320, 44, "hand", BIRO)
            stamp(s, "SOLD", 210, 552, 290, 118, -10, "#8e2418")
        aged(s, 0.22)
        m = s.arr((lambda q: (ellipse(205, 74, 22, 22)(ImageDraw.Draw(q), SS), q)[1])(s.blank()))
        s.alpha = s.alpha * (1 - m)
        I[name] = s
    # maker's label under the top: 10 x 6.6 m
    s = paper(640, 420, 3, "#d2c39c", stains=2)
    s.draw(frame(16, 16, 624, 404, 10, 5), INK)
    s.draw(frame(27, 27, 613, 393, 6, 2), INK)
    s.text("TABLE, OCCASIONAL", 320, 84, f="playfair", col=INK, box=(540, 44))
    s.draw(line([(60, 122), (580, 122)], 3), INK)
    s.text("LEGS: 4", 60, 172, f="type", col=INK, box=(520, 32), anchor="lm")
    s.text("OCCASIONALLY: 3", 60, 224, f="type", col=INK, box=(520, 32), anchor="lm")
    s.text("SEATS: NOBODY WHO ASKED", 60, 276, f="type", col=INK, box=(520, 26), anchor="lm")
    s.text("INSPECTED BY No. 9", 60, 326, f="type", col=INK, box=(420, 26), anchor="lm")
    pen(s, "No. 9 has since left", 236, 366, 330, 26, "hand", BIRO)
    stamp(s, "PASSED", 500, 186, 190, 74, 11, "#3c3f7c", "ON TO SOMEBODY ELSE")
    I["table_label"] = aged(s, 0.35)
    # notice, with gum on it later: 10 x 5 m
    s = paper(640, 300, 4, "#cfc7b0", stains=1, fold=False)
    s.draw(rrect(0, 0, 640, 78, 0), "#8e2418", wob=0.1)
    s.text("PLEASE", 320, 41, f="alfa", col="#e0d6bc", box=(560, 44))
    s.text("DO NOT STICK YOUR GUM", 320, 134, f="cond", col=INK, box=(580, 52))
    s.text("UNDER THIS TABLE.", 320, 202, f="cond", col=INK, box=(580, 52))
    s.text("THANK YOU. THE MANAGEMENT.", 320, 262, f="cond", col="#4a4238", box=(560, 26))
    I["no_gum"] = aged(s, 0.35)
    for name, w, h, t, seed, tilt in (("cat_ramp", 640, 176, "CAT RAMP", 5, 0.0), ("no_cat", 760, 168, "WE HAVE NO CAT", 6, 0.0), ("leg_three", 640, 136, "LEG 3. ALSO WOBBLES.", 7, 0.0)):
        s = tape(w, h, seed)
        pen(s, t, w / 2, h / 2 + 2, w - 96, h * 0.52, "marker", INK)
        s.grime(0.22)
        I[name] = torn(s, seed=seed)
    I["go_home"] = ink(900, 130, 8, lambda s: pen(s, "IF YOU CAN READ THIS, GO HOME.", 450, 66, 860, 78, "hand", "#d8cfb8"))
    I["was_here"] = ink(420, 150, 9, lambda s: (pen(s, "KEV WAS UNDER HERE", 210, 44, 380, 40, "hand", "#d8cfb8"), pen(s, "SO WAS RON", 220, 108, 220, 40, "hand", "#c9c4a0")))


def counter(I):
    # enamel plate on the front: 12 x 6 m
    s = Sign(768, 384, "#1f3a30", 11)
    s.draw(frame(14, 14, 754, 370, 20, 7), "#d9cfb0")
    s.text("PLEASE DO NOT KICK", 384, 104, f="playfair", col="#e4dabb", box=(660, 60))
    s.text("THE COUNTER.", 384, 190, f="playfair", col="#e4dabb", box=(660, 60))
    s.draw(line([(240, 238), (528, 238)], 3), "#d9cfb0")
    s.text("IT HAS DONE NOTHING TO YOU.", 384, 296, f="oleo", col="#d8b45a", box=(620, 42))
    s.corners(30, r=9, col="#8a7440")
    s.chips(0.035, "#5a3a22", "#2c2a28", 34)
    s.rust(0.45)
    s.grime(0.35)
    I["no_kicking"] = solid(s)
    s = paper(448, 256, 12, "#cfc6ae", stains=1, fold=False)
    s.text("STAFF ONLY.", 224, 92, f="alfa", col=RED, box=(390, 62))
    pen(s, "THERE IS ONE.", 224, 184, 360, 46, "marker", INK)
    I["staff_only"] = aged(s, 0.3)
    # a big round cell, once round (across) and along: 6.9 x 3.9 m
    s = Sign(448, 256, "#b3872c", 13)
    s.draw(rrect(0, 0, 448, 96, 0), "#26211c", wob=0.1)
    s.text("LAST GASP", 112, 176, f="racing", col="#26211c", box=(200, 48))
    s.text("LAST GASP", 336, 176, f="racing", col="#26211c", box=(200, 48))
    s.text("1.5 V WHEN IT LEFT", 112, 226, f="cond", col="#26211c", box=(200, 22))
    s.text("1.5 V WHEN IT LEFT", 336, 226, f="cond", col="#26211c", box=(200, 22))
    s.text("+", 112, 48, f="alfa", col="#c8a04a", size=70)
    s.text("+", 336, 48, f="alfa", col="#c8a04a", size=70)
    s.chips(0.05, "#7a7468", "#9a9488", 24)
    s.grime(0.45)
    I["cell"] = solid(s)


def rest(I):
    s = paper(400, 300, 21, "#c9b588", r=16, stains=1, fold=False)
    s.draw(ellipse(200, 34, 15, 15), "#2a2018", wob=0.1)
    s.text("HEATING", 200, 92, f="playfair", col=INK, box=(320, 44))
    pen(s, "ON: 1st NOVEMBER", 200, 158, 350, 34, "hand", BIRO)
    pen(s, "OFF: 2nd NOVEMBER", 200, 214, 350, 34, "hand", BIRO)
    pen(s, "WEAR A JUMPER.", 200, 266, 260, 22, "marker", RED)
    I["heating"] = aged(s, 0.25)
    for name, w, t, seed in (("kettle", 300, "KETTLE", 22), ("not_kettle", 470, "NOT THE KETTLE", 23)):
        s = tape(w, 112, seed)
        pen(s, t, w / 2, 58, w - 74, 56, "marker", INK)
        I[name] = torn(s, 18, 18, seed=seed)
    # sewn into both slippers
    s = Sign(224, 120, "#c4b48e", 24)
    s.im *= 1 + (noise(224, 120, 3, 5, 2, (4, 1))[..., None] - 0.5) * 0.3
    s.draw(frame(8, 8, 216, 112, 4, 3), "#7a2c20")
    s.text("LEFT", 112, 62, f="playfair", col="#7a2c20", box=(170, 56))
    I["left"] = solid(s)
    s = paper(256, 256, 25, "#d9b02a", stains=0, fold=False)
    m = s.blank()
    star(128, 128, 126, 104, 16)(ImageDraw.Draw(m), SS)
    s.alpha = s.arr(m)
    s.text("20p", 128, 98, f="alfa", col=RED, box=(170, 66))
    s.text("DOOR NOT", 128, 164, f="cond", col=INK, box=(170, 30))
    s.text("INCLUDED", 128, 200, f="cond", col=INK, box=(170, 30))
    I["wedge_price"] = aged(s, 0.2)
    s = paper(320, 200, 26, "#c8bfa6", r=12, stains=0, fold=False)
    s.text("MAX. 40 W", 160, 66, f="alfa", col=RED, box=(280, 50))
    pen(s, "IT CAN TAKE 100", 160, 146, 280, 38, "marker", BIRO)
    I["watts"] = aged(s, 0.3)


def fort(I):
    mk = lambda w, h, seed, fn: ink(w, h, seed, fn, 0.02)

    def crown(s, x, y, k, col=INK):
        pts = [(-1, 0.6), (-1.05, -0.45), (-0.5, 0.1), (0, -0.75), (0.5, 0.1), (1.05, -0.45), (1, 0.6), (-1, 0.6)]
        s.draw(line([(x + a * k, y + b * k) for a, b in pts], k * 0.16), col, wob=1.4)
    I["fort_dale"] = mk(1180, 330, 31, lambda s: (pen(s, "FORT DALE", 590, 190, 1120, 200, "marker", INK, jitter=3), crown(s, 660, 38, 30)))
    I["no_bosses"] = mk(760, 200, 32, lambda s: (pen(s, "NO BOSSES", 380, 88, 700, 110, "marker", CHALK, jitter=3), s.draw(line([(40, 176), (724, 168)], 9), CHALK, wob=1.5)))
    I["password"] = mk(640, 220, 33, lambda s: (pen(s, "WHAT IS THE PASSWORD?", 320, 60, 600, 62, "marker", INK), pen(s, "(it is PASSWORD)", 330, 160, 420, 44, "hand", CHALK)))
    I["drawbridge"] = mk(560, 130, 34, lambda s: pen(s, "DRAWBRIDGE", 280, 66, 520, 74, "marker", INK))

    def fragile(s):
        s.draw(frame(10, 10, 630, 310, 4, 9), INK, wob=0.2)
        s.text("FRAGILE", 380, 110, f="alfa", col=INK, box=(440, 96))
        s.draw(poly([(56, 44), (156, 44), (142, 150), (113, 172), (113, 246), (150, 266), (62, 266), (99, 246), (99, 172), (70, 150)]), INK, wob=0.3)
        s.text("THIS WAY UP", 380, 226, f="cond", col=INK, box=(430, 62))
        pen(s, "SAYS WHO", 440, 276, 200, 30, "marker", CHALK)
    I["fragile"] = mk(640, 320, 35, fragile)

    def arrows(s):
        for x in (70, 190):
            s.draw(poly([(x, 14), (x + 52, 92), (x + 20, 92), (x + 20, 226), (x - 20, 226), (x - 20, 92), (x - 52, 92)]), INK, wob=0.25)
        s.draw(line([(14, 244), (246, 244)], 9), INK, wob=0.2)
    I["arrows"] = mk(260, 256, 36, arrows)

    def contents(s):
        s.text("CONTENTS", 280, 44, f="cond", col=INK, box=(520, 50))
        s.text("1 x HOLIDAY", 280, 116, f="type", col=INK, box=(520, 46))
        s.text("(UNUSED)", 280, 176, f="type", col=INK, box=(520, 40))
    I["contents"] = mk(560, 216, 37, contents)


def late(I):
    """Came later, into the free places of the sheet: signs_under.py --late name..."""
    mk = lambda w, h, seed, fn: ink(w, h, seed, fn, 0.02)
    I["dead_ones"] = smaller(mk(760, 300, 51, lambda s: (pen(s, "DEAD BATTERIES", 380, 74, 720, 100, "marker", INK), pen(s, "DO NOT BIN.", 380, 176, 420, 54, "marker", RED), pen(s, "THEY MIGHT COME BACK.", 380, 250, 640, 50, "hand", BIRO))), 0.75)
    I["came_off"] = smaller(mk(640, 250, 52, lambda s: (pen(s, "THINGS THAT CAME", 320, 72, 600, 80, "marker", INK), pen(s, "OFF THINGS", 320, 180, 400, 80, "marker", INK))), 0.75)
    s = tape(420, 112, 53)
    pen(s, "SMILE", 140, 58, 200, 60, "marker", INK)
    pen(s, "(OPTIONAL)", 316, 62, 150, 30, "hand", BIRO)
    I["smile"] = torn(s, 18, 18, seed=53)
    # printed on the tea towel that dries on the radiator: 27 x 13 m
    I["souvenir"] = smaller(ink(1080, 522, 54, souvenir, 0.05), 0.667)
    # brass plate on the radiator: 11 x 3.4 m
    s = Sign(672, 210, "#93712f", 55)
    s.im *= 1 + (noise(672, 210, 3, 81, 2, (14, 1))[..., None] - 0.5) * 0.22
    s.draw(frame(12, 12, 660, 198, 12, 5), "#33260f")
    s.text("THE TEPID", 336, 84, f="alfa", col="#2a1f0d", box=(560, 78))
    s.text("MARK II.  WARM BY APRIL.", 336, 156, f="cond", col="#2a1f0d", box=(560, 36))
    s.corners(30, r=7, col="#6d5423")
    s.grime(0.45)
    I["tepid"] = smaller(solid(s), 0.667)
    # the box fort: a card on a cocktail stick, the end of the box Dale's slippers came in
    s = paper(320, 200, 56, "#c9b88f", r=6, stains=1, fold=False)
    pen(s, "MOAT", 160, 76, 270, 92, "marker", BIRO)
    pen(s, "SHARKS: 3", 166, 156, 220, 34, "hand", RED)
    I["moat"] = aged(s, 0.2)
    s = paper(480, 300, 57, "#c4b48c", stains=1, fold=False)
    s.draw(frame(12, 12, 468, 288, 4, 5), INK)
    s.text("SLIPPERS", 240, 72, f="playfair", col=INK, box=(400, 66))
    s.text("GENT'S. FELT. SIZE 10.", 240, 132, f="cond", col=INK, box=(400, 32))
    s.draw(line([(28, 160), (452, 160)], 3), INK)
    s.text("LEFT   2", 60, 202, f="type", col=INK, box=(200, 34), anchor="lm")
    s.text("RIGHT  0", 60, 248, f="type", col=INK, box=(200, 34), anchor="lm")
    stamp(s, "REDUCED", 354, 226, 190, 70, 9, "#8e2418")
    I["slippers"] = aged(s, 0.3)
    # the wall socket: written on the card that catches what falls out of it
    I["sparks"] = smaller(mk(640, 236, 58, lambda s: (pen(s, "USED SPARKS", 320, 78, 610, 100, "marker", INK), pen(s, "EMPTY ON FRIDAYS", 334, 186, 470, 48, "hand", CHALK))), 0.71)
    I["soot"] = soot(176, 170, 59)
    # the floor lamp: beside the switch one treads on
    s = tape(352, 150, 60)
    pen(s, "SUNRISE", 176, 58, 290, 72, "marker", INK)
    pen(s, "(ALSO SUNSET)", 180, 118, 220, 34, "hand", RED)
    I["sunrise"] = torn(s, 16, 16, seed=60)


def soot(w, h, seed):
    """What a socket leaves on its plate when it has had enough: black round the holes, up and away in specks."""
    s = Sign(w, h, "#0c0907", seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    up, across = 1 - y / h, x / w * 2 - 1
    d = np.exp(-((across + 0.02 + 0.42 * up ** 2) / (0.50 + 0.20 * up)) ** 2 * 1.5) * sstep(0.02, 0.34, up) * (1 - 0.95 * up ** 1.7)
    n = 0.45 * noise(w, h, 26, 591, 2) + 0.25 * noise(w, h, 9, 592, 2, (0.6, 1.6)) + 0.30 * noise(w, h, 2.2, 593, 1)
    s.alpha = np.clip((d + (n - 0.5) * 1.15 - 0.40) * 5.0 + 0.35, 0, 1).astype(np.float32)
    k = np.clip(1.5 - d * 1.9, 0, 1)[..., None]
    s.im = s.im * (1 - k) + rgb("#3a2413") * k
    return s


def souvenir(s):
    navy, red = "#22355c", "#97291d"
    s.text("A PRESENT FROM", 540, 40, f="cond", col=navy, box=(420, 50))
    s.text("DREARY-ON-SEA", 540, 138, f="playfair", col=red, box=(1040, 112))
    y = 356                                                         # a pier in the rain
    s.draw(line([(300, y), (806, y)], 9), navy)
    s.draw(line([(300, y - 26), (650, y - 26)], 4), navy)
    for i in range(12):
        x = 316 + i * 43
        s.draw(line([(x, y), (x, y + 62)], 6), navy)
        if i < 11:
            s.draw(line([(x, y + 8), (x + 43, y + 48)], 3), navy)
        if x < 650:
            s.draw(line([(x, y - 26), (x, y)], 3), navy)
    s.draw(rrect(664, y - 58, 792, y, 0), navy)
    s.draw(poly([(652, y - 58), (804, y - 58), (780, y - 78), (748, y - 84), (740, y - 112), (728, y - 130), (716, y - 112), (708, y - 84), (676, y - 78)]), navy)
    s.draw(line([(728, y - 126), (728, y - 156)], 4), navy)
    s.draw(poly([(730, y - 156), (764, y - 148), (730, y - 138)]), red)
    for k, (x, c) in enumerate(((684, 0), (712, 0), (740, 0), (768, 0))):
        s.draw(rrect(x - 8, y - 42, x + 8, y - 12, 7), "#c9b57c")
    for cx, cy, k in ((196, 236, 1.0), (906, 252, 0.86), (500, 232, 0.62)):
        for dx, dy, r in ((-58, 8, 34), (-20, -10, 46), (30, -4, 40), (66, 12, 28)):
            s.draw(ellipse(cx + dx * k, cy + dy * k, r * k, r * k * 0.8), navy, wob=0.2)
        s.draw(rrect(cx - 86 * k, cy + 8 * k, cx + 90 * k, cy + 36 * k, 12 * k), navy, wob=0.2)
        for i in range(8):
            a, b = cx + (-74 + i * 22) * k, cy + (50 + (i * 37) % 28) * k
            s.draw(line([(a, b), (a - 13 * k, b + 40 * k)], 4 * k + 1), navy)
    for i, (a, b) in enumerate(((96, 1000), (150, 940), (60, 1024))):
        q = y + 62 + i * 13
        s.draw(line([(a + (b - a) * t / 60, q + 4 * math.sin(t * 0.9 + i)) for t in range(61)], 4), navy)
    for x, z, k in ((610, 214, 1.0), (828, 196, 0.7)):
        s.draw(line([(x - 30 * k, z - 6 * k), (x - 14 * k, z - 14 * k), (x, z), (x + 14 * k, z - 14 * k), (x + 30 * k, z - 6 * k)], 5 * k), navy)
    s.text("LAST DRY: 1953", 540, 486, f="playfair", col=red, box=(560, 46))


def main(argv):
    I = {}
    table(I)
    counter(I)
    rest(I)
    fort(I)
    for n, k in dict(fort_dale=0.66, no_bosses=0.75, password=0.75, fragile=0.8, contents=0.75, drawbridge=0.8, table_label=0.85, no_gum=0.8, go_home=0.7, no_kicking=0.75, tag_front=0.9, tag_back=0.9, no_cat=0.9, leg_three=0.9).items():
        I[n] = smaller(I[n], k)                 # drawn large, so that the pen looks like a pen
    if "--late" in argv:
        from signs_area import more
        late(I)
        names = argv[argv.index("--late") + 1:]
        if not names or any(n not in I for n in names):
            raise SystemExit("which ones? " + " ".join(sorted(I)))
        more("under", {n: I[n] for n in names})
        return
    pack("under", I)
    if "--sheet" in argv:
        im = Image.open(os.path.join(OUT, "under.png"))
        bg = Image.new("RGB", im.size, "#7d6a50")
        bg.paste(im, (0, 0), im)
        bg.thumbnail((1500, 1500))
        bg.save(argv[argv.index("--sheet") + 1], quality=86)


if __name__ == "__main__":
    main(sys.argv[1:])
