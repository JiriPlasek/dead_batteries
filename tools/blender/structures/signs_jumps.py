"""Paints the boards in front of the named jumps: hand lettered on planks, with skulls for how hard it is.

usage: python -I signs_jumps.py [name ...] [--sheet out.jpg]
Every picture lands in game/assets/structures/signs/<name>.png (material sign_<name>, board 2:1).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signs import OUT, ROOT, Sign, bez, ellipse, frame, line, poly, rays, rrect, star  # noqa: E402

W, H = 1024, 512
INK, BONE, RED, YELLOW = "#1b1815", "#ece2c6", "#a3211a", "#e3ab2a"
SKULLS = {"jump_" + j["id"]: j["skulls"] for j in json.load(open(os.path.join(ROOT, "game", "maps", "desert", "layout.json")))["jumps"]}


def skull(s, x, y, k, col=BONE, hole=INK):
    s.draw(ellipse(x, y - 0.12 * k, 0.5 * k, 0.46 * k), col)
    s.draw(rrect(x - 0.27 * k, y + 0.12 * k, x + 0.27 * k, y + 0.52 * k, 0.08 * k), col)
    for e in (-1, 1):
        s.draw(ellipse(x + e * 0.19 * k, y - 0.06 * k, 0.13 * k, 0.145 * k), hole)
        s.draw(line([(x + e * 0.09 * k, y + 0.32 * k), (x + e * 0.09 * k, y + 0.52 * k)], 0.045 * k), hole)
    s.draw(poly([(x, y + 0.08 * k), (x + 0.07 * k, y + 0.22 * k), (x - 0.07 * k, y + 0.22 * k)]), hole)


def skulls(s, name, x, y, k=74, col=BONE, hole=INK, dim=None, right=False):
    """Four places, as many filled as the jump is bad for you."""
    n = SKULLS[name]
    for i in range(4 if dim else n):
        skull(s, x + (i - (4 if dim else n) + 1 if right else i) * k * 1.12, y, k, col if i < n else dim, hole)


def board(base, seed, n=9):
    s = Sign(W, H, base, seed)
    s.planks(n, vertical=True, grain=0.2)
    return s


def done(s, name, fade=0.22, chips=0.055, bul=4):
    s.reseam()
    s.fade(fade)
    s.chips(chips, "#6b4a33", "#9a8768", 40)
    s.scratches(9)
    s.bullets(bul, 6, wood=True)
    s.points += [(x, y, 0.45) for x in (56, 512, 968) for y in (26, 486)]
    s.bolts([(x, y) for x in (56, 512, 968) for y in (26, 486)], 5)
    s.rust(0.55, length=0.2)
    s.grime(0.34)
    s.dust(0.10)
    s.save(name)


def stripes(s, y0, y1, col=INK, w=54):
    for i in range(-2, int(W / (2 * w)) + 3):
        x = i * 2 * w
        s.draw(poly([(x, y1), (x + w, y1), (x + w + (y1 - y0), y0), (x + (y1 - y0), y0)]), col)


def jump_refunds():
    s = board(YELLOW, 401)
    stripes(s, 0, 62)
    stripes(s, H - 62, H)
    s.text("NO REFUNDS", 512, 182, f="alfa", col=INK, box=(900, 128), jitter=0.5)
    s.text("JUMP IT OR DRIVE HOME.", 400, 340, f="anton", col=RED, box=(660, 74), jitter=0.5)
    skulls(s, "jump_refunds", 966, 345, 84, INK, YELLOW, right=True)
    done(s, "jump_refunds")


def jump_train():
    s = board("#e4dbc2", 403)
    s.draw(rrect(0, 0, W, 116, 0), INK)
    for x in (70, 954):                                     # the crossing's crossed boards
        for a in (-1, 1):
            s.draw(line([(x - 44, 58 - a * 34), (x + 44, 58 + a * 34)], 17), BONE)
    s.text("ALL ABOARD", 512, 60, f="alfa", col=BONE, box=(640, 62), track=0.04)
    s.text("THE 3:10", 330, 206, f="rye", col=RED, box=(520, 104), shadow=INK, sh=(5, 5))
    s.text("TO NOWHERE", 512, 332, f="rye", col=RED, box=(900, 104), shadow=INK, sh=(5, 5))
    s.text("NOW DEPARTING WITHOUT YOU.", 512, 442, f="anton", col=INK, box=(900, 58), jitter=0.4)
    skulls(s, "jump_train", 966, 206, 92, INK, "#e4dbc2", right=True)
    done(s, "jump_train")


def jump_widow():
    s = board("#2a2623", 405)
    s.text("WIDOW ROCK", 512, 112, f="alfa", col=BONE, box=(920, 112), jitter=0.5)
    s.draw(line([(60, 196), (964, 192)], 8), RED)
    s.text("WIDOWS SO FAR:", 60, 268, f="anton", col=YELLOW, box=(460, 58), anchor="lm", jitter=0.5)
    r = np.random.default_rng(7)
    x = 66
    for g in range(3):                                      # tally: 5, 5 and one fresh
        for i in range((5, 5, 1)[g]):
            if i < 4:
                s.draw(line([(x + i * 30 + r.uniform(-3, 3), 334), (x + i * 30 + r.uniform(-4, 4), 446)], 12), BONE if g < 2 else RED, wob=1.6)
            else:
                s.draw(line([(x - 16, 434), (x + 110, 350)], 12), BONE, wob=1.6)
        x += 172
    s.text("AND COUNTING.", 512, 392, f="brush", col=RED, box=(320, 60), anchor="lm", jitter=1.6)
    skulls(s, "jump_widow", 956, 272, 92, BONE, "#2a2623", right=True)
    done(s, "jump_widow", 0.16)


def jump_bullseye():
    s = board("#dfd3b3", 407)
    for i, r in enumerate((224, 180, 134, 88, 42)):
        s.draw(ellipse(250, 256, r, r), (RED, BONE, RED, BONE, INK)[i])
    s.draw(line(bez((300, 214), (420, 120), (520, 60), (560, 40), 20), 9), INK, op=0.5)
    s.text("BULL'S EYE", 754, 122, f="alfa", col=INK, box=(480, 96), jitter=0.5)
    s.text("AIM FOR THE MIDDLE.", 754, 236, f="anton", col=RED, box=(470, 62), jitter=0.5)
    s.text("THE REST IS GRAVEL.", 754, 322, f="anton", col=INK, box=(470, 62), jitter=0.5)
    n = SKULLS["jump_bullseye"]
    for i in range(n):
        skull(s, 754 + (i - (n - 1) / 2) * 104, 428, 90, INK, "#dfd3b3")
    done(s, "jump_bullseye", 0.2, 0.05, 7)


def jump_casket():
    s = board("#243036", 409)
    c = lambda pts: [(270 + x * 1.0, 270 + y * 1.0) for x, y in pts]
    s.draw(poly(c([(-226, -52), (-130, -104), (214, -70), (214, 58), (-130, 92), (-226, 40)])), "#6f4326")
    s.draw(poly(c([(-206, -42), (-124, -84), (196, -54), (196, 44), (-124, 72), (-206, 30)])), "#8a5633")
    for w in (-128, 126):                                   # a coffin that would pass inspection
        s.draw(ellipse(270 + w, 372, 58, 58), INK)
        s.draw(ellipse(270 + w, 372, 26, 26), BONE)
    s.draw(line(c([(-60, -6), (100, -6)]), 17), BONE)
    s.draw(line(c([(-14, -46), (-14, 40)]), 17), BONE)
    s.text("CLOSED", 748, 104, f="alfa", col=BONE, box=(480, 92), jitter=0.5)
    s.text("CASKET", 748, 214, f="alfa", col=BONE, box=(480, 92), jitter=0.5)
    s.text("CANYON", 748, 324, f="alfa", col=RED, box=(480, 92), shadow=INK, sh=(5, 5), jitter=0.5)
    s.text("FAMILY RATES.", 660, 440, f="brush", col=YELLOW, box=(320, 56), jitter=1.2)
    skulls(s, "jump_casket", 960, 438, 78, BONE, "#243036", right=True)
    done(s, "jump_casket", 0.16)


def jump_network():
    s = board("#e6e2d4", 411)
    s.draw(rrect(0, 0, W, 158, 0), "#1f6a78")
    s.draw(rrect(48, 50, 144, 108, 4), "#e6e2d4")
    s.draw(rrect(67, 30, 125, 128, 4), "#e6e2d4")
    s.text("OUT OF NETWORK", 590, 80, f="anton", col="#e6e2d4", box=(800, 96), track=0.02, jitter=0.2)
    s.text("YOUR INSURANCE DOES NOT", 512, 238, f="anton", col=INK, box=(900, 72), jitter=0.3)
    s.text("COVER THE OTHER SIDE.", 512, 336, f="anton", col=RED, box=(900, 72), jitter=0.3)
    s.text("or this one, frankly", 44, 440, f="hand", col="#27409a", box=(560, 52), anchor="lm", jitter=1.4)
    skulls(s, "jump_network", 962, 440, 84, INK, "#e6e2d4", right=True)
    done(s, "jump_network")


def jump_lastcall():
    s = board("#3a1916", 413)
    s.text("LAST CALL", 430, 128, f="lobster", col=YELLOW, box=(760, 126), shadow=INK, sh=(7, 7))
    s.text("FREE DRINKS FOR ANYONE", 420, 264, f="anton", col=BONE, box=(730, 58), jitter=0.4)
    s.text("WHO MAKES IT.", 420, 346, f="anton", col=BONE, box=(480, 58), jitter=0.4)
    s.text("nobody has.", 236, 440, f="brush", col="#e6b9a8", box=(330, 60), jitter=1.6)
    g = lambda pts: [(906 + x, 236 + y) for x, y in pts]    # a glass that has been waiting since 1964
    s.draw(poly(g([(-78, -120), (78, -120), (60, 170), (-60, 170)])), "#d6cfb8", op=0.55)
    s.draw(poly(g([(-70, -60), (70, -60), (56, 158), (-56, 158)])), "#d18f22")
    s.draw(poly(g([(-78, -92), (-50, -126), (0, -112), (44, -130), (80, -92), (70, -44), (-70, -44)])), BONE)
    n = SKULLS["jump_lastcall"]
    for i in range(n):
        skull(s, 470 + i * 96, 436, 84, BONE, "#3a1916")
    done(s, "jump_lastcall", 0.18)


def jump_matinee():
    s = board("#d8cdb0", 415)
    s.draw(rrect(0, 0, W, 72, 0), INK)
    s.draw(rrect(0, H - 72, W, H, 0), INK)
    for i in range(18):
        for y in (20, H - 52):
            s.draw(rrect(16 + i * 58, y, 48 + i * 58, y + 32, 6), "#d8cdb0")
    s.draw(rays(800, 256, 420, 16, 5), "#c2b48f", op=0.7)
    s.text("MATINEE", 380, 158, f="alfa", col=RED, box=(660, 104), shadow=INK, sh=(6, 6))
    s.text("LAND ON THE SCREEN.", 380, 276, f="anton", col=INK, box=(660, 62), jitter=0.4)
    s.text("BE THE MOVIE.", 380, 366, f="anton", col=INK, box=(660, 62), jitter=0.4)
    n = SKULLS["jump_matinee"]
    for i in range(n):
        skull(s, 870 + (i % 2 - 0.5) * 118 * (1 if n > 1 else 0), 256 + (i // 2 - (0.5 if n > 2 else 0)) * 122, 108, INK, "#d8cdb0")
    done(s, "jump_matinee")


ALL = {n: f for n, f in list(globals().items()) if n.startswith("jump_") and callable(f)}

if __name__ == "__main__":
    a = sys.argv[1:]
    out = None
    if "--sheet" in a:
        i = a.index("--sheet")
        out = a[i + 1]
        del a[i:i + 2]
    for n in a or list(ALL):
        ALL[n]()
    if out:
        names = a or list(ALL)
        sh = Image.new("RGB", (2 * 700, math.ceil(len(names) / 2) * 360), "#101010")
        for i, n in enumerate(names):
            sh.paste(Image.open(os.path.join(OUT, n + ".png")).convert("RGB").resize((690, 345), Image.LANCZOS), (5 + i % 2 * 700, 7 + i // 2 * 360))
        sh.save(out, quality=88)
