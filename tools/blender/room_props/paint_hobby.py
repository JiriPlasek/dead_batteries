"""Labels and printed matter for group 2, the hobby: paint, glue, cutting mat, instructions, decals, chargers, cells, name plates. paint_hobby.py [name ...]"""
import sys

from paintkit import *          # noqa: F401,F403
from paintkit import Art, Image, arr, blend, cloud, img, math, nd, np, os, ss, ROOT
from paint_boxes import SRC, plinth, roundel, shadow

INK, PA, GR, AM, RD = "#1b1a18", "#e8dfc8", "#8fb92a", "#f2b632", "#c8371a"
DRAB = {1: ("3", "SIGNAL RED", "#a32a1c"), 2: ("14", "MUD", "#6b5234"), 3: ("15", "OTHER MUD", "#57452c"), 4: ("22", "PRIMER GREY", "#7d7e79"), 5: ("31", "BATTERY GREEN", "#8fb92a")}


def drab(a, x, y, h, col=INK):
    """The name of the paint firm: three grey letters too many people have read as a description."""
    return a.text(x, y, "DRAB", "anton", h, col, "l", track=h * 0.06)[1]


def paint():
    for i, (n, name, c) in DRAB.items():
        a = Art(92, 17, 12, "#d9d0ba")
        a.rect(0, 0, 92, 3.2, c)
        a.rect(0, 14.6, 92, 2.4, INK)
        for x in (3, 49):
            w = drab(a, x, 5.0, 5.2)
            a.text(x, 11.4, "MODEL ENAMEL", "barlow", 1.5, INK, "l", track=0.08, w=w)
            a.text(x + w + 2.6, 5.0, "No. " + n, "barlow", 2.5, INK, "l")
            a.text(x + w + 2.6, 9.0, name, "barlow", 2.0, INK, "l", w=44 - w - 4)
            a.text(x + w + 2.6, 12.0, "14 ml", "barlow", 1.3, INK, "l")
        r = np.random.default_rng(i)
        for _ in range(3):                                                      # it has run down the outside
            x, w, L = r.uniform(4, 88), r.uniform(1.4, 3.4), r.uniform(5, 13)
            a.rect(x, -2, w, L, c, w / 2)
        a.save("drab_%d" % i, dict(seed=200 + i, fade=0.06, yellow=0.2, dirt=0.35, edge=0.3, scuffs=0.0))
    a = Art(163, 128, 7, "#6d6e6a")                                             # aerosol, 52 mm across
    a.rect(0, 0, 163, 128, "#d6cdb6")
    a.rect(0, 0, 163, 44, "#6d6e6a")
    a.rect(0, 44, 163, 1.6, INK)
    for x in (40.75, 122.25):
        w = a.word("DRAB", "anton", 20, PA, 1.2)[3] / a.k
        a.text(x, 13, "DRAB", "anton", 20, "#d6cdb6", track=1.2)
        a.text(x, 36, "MODEL ENAMELS", "barlow", 3.6, "#d6cdb6", track=0.6)
        a.text(x, 52, "PRIMER", "anton", 11, INK, track=0.5)
        a.text(x, 67, "GREY", "anton", 8, "#6d6e6a", track=0.5)
        a.line([(x - 26, 80), (x + 26, 80)], INK, 0.4)
        a.text(x, 84, "SHAKE WELL.", "barlow", 4.0, INK, track=0.1)
        a.text(x, 90.6, "LONGER THAN THAT.", "barlow", 4.0, INK, track=0.1)
        a.text(x, 100, "400 ml   No. 22", "barlow", 2.6, INK, track=0.1)
        for j in (-1, 1):
            c = (x + j * 13, 114)
            a.poly([(c[0], c[1] - 8), (c[0] + 8, c[1]), (c[0], c[1] + 8), (c[0] - 8, c[1])], RD)
            a.poly([(c[0], c[1] - 6.4), (c[0] + 6.4, c[1]), (c[0], c[1] + 6.4), (c[0] - 6.4, c[1])], "#d6cdb6")
            if j < 0:
                a.poly([(c[0], c[1] - 4.4), (c[0] + 2.8, c[1] + 0.6), (c[0] + 1.6, c[1] + 3.2), (c[0] - 1.6, c[1] + 3.2), (c[0] - 2.6, c[1] + 0.4)], INK)
            else:
                a.rect(c[0] - 0.7, c[1] - 3.6, 1.4, 4.8, INK)
                a.rect(c[0] - 0.7, c[1] + 2.2, 1.4, 1.4, INK)
        del w
    a.save("drab_spray", dict(seed=211, fade=0.05, yellow=0.2, dirt=0.3, edge=0.2, scuffs=0.0))


def glue():
    a = Art(104, 66, 10, "#c8371a")                                            # tube: front on the left half, back on the right
    a.rect(0, 0, 104, 9, AM)
    a.rect(0, 57, 104, 9, INK)
    a.text(26, 16, "GRIPE", "anton", 14.5, PA, track=0.6)
    a.text(26, 35, "POLYSTYRENE CEMENT", "barlow", 3.1, PA, track=0.25, w=46)
    a.line([(5, 41.4), (47, 41.4)], AM, 0.5)
    a.text(26, 44.6, "BONDS PLASTIC IN MINUTES,", "barlow", 2.3, PA, track=0.08)
    a.text(26, 49.0, "FINGERS AT ONCE", "barlow", 2.3, PA, track=0.08)
    a.text(26, 59.8, "24 ml", "barlow", 3.0, AM)
    a.para(56, 14, 43, "Apply thinly to one surface. Not that one. Hold until set. Do not hold with the hand you need.", "barlow", 2.1, PA, 1.7)
    a.para(56, 34, 43, "Contains solvents. Work near an open window. If you no longer mind the smell, stop.", "barlow", 2.1, PA, 1.7)
    a.text(56, 59.8, "GRIPE ADHESIVES, UNIT 3", "barlow", 2.3, AM, "l", w=43)
    a.save("gripe_tube", dict(seed=221, fade=0.04, yellow=0.15, dirt=0.3, edge=0.25, scuffs=0.0))
    a = Art(110, 27, 10, "#d9d0ba")                                            # square bottle, all the way round
    for x in (0, 55):
        a.rect(x, 0, 27, 27, "#c8371a")
        a.text(x + 13.5, 5, "GRIPE", "anton", 8.0, PA, w=22)
        a.text(x + 13.5, 16, "LIQUID", "anton", 4.4, AM, track=0.3)
        a.text(x + 13.5, 22.4, "25 ml", "barlow", 2.0, PA)
        a.lines(x + 30, 4.5, ["THIN CEMENT FOR", "CLOSE JOINTS.", "", "BRUSH IN CAP."], "barlow", 2.1, INK, 1.7)
    a.save("gripe_bottle", dict(seed=222, fade=0.04, yellow=0.2, dirt=0.35, edge=0.3, scuffs=0.0))


def mat():
    W, H = 450, 300
    a = Art(W, H, 4, "#23483a")
    L = "#8fb09a"
    x0, y0, x1, y1 = 25, 20, 425, 280
    for i in range(41):
        a.line([(x0 + i * 10, y0), (x0 + i * 10, y1)], L, 0.45 if i % 5 == 0 else 0.22, a=0.85 if i % 5 == 0 else 0.5)
    for i in range(27):
        a.line([(x0, y0 + i * 10), (x1, y0 + i * 10)], L, 0.45 if i % 5 == 0 else 0.22, a=0.85 if i % 5 == 0 else 0.5)
    for i in range(41):
        a.text(x0 + i * 10, y0 - 6.4, str(i), "barlow", 2.8, L)
        a.text(x0 + i * 10, y1 + 3.4, str(i), "barlow", 2.8, L)
    for i in range(27):
        a.text(x0 - 5.5, y1 - i * 10 - 1.4, str(i), "barlow", 2.8, L)
        a.text(x1 + 5.5, y1 - i * 10 - 1.4, str(i), "barlow", 2.8, L)
    for t in (30, 45, 60):
        a.line([(x0, y1), (x0 + 260 / math.tan(math.radians(t)), y0)], L, 0.35, a=0.6)
    a.rect(262, 243, 120, 24, "#23483a")
    a.text(322, 246.6, "SELF-HEALING", "anton", 8.4, L, track=0.6)
    a.text(322, 259.4, "CUTTING MAT  A3", "barlow", 4.2, L, track=0.5)
    r = np.random.default_rng(5)
    for _ in range(230):                                                        # it was never that good at healing
        x, y = r.normal(215, 80), r.normal(160, 55)
        t = r.choice([0, 90, r.uniform(0, 180)]) + r.normal(0, 3)
        n = r.uniform(8, 110) * r.random() ** 0.7
        d = (math.cos(math.radians(t)) * n / 2, math.sin(math.radians(t)) * n / 2)
        a.line([(x - d[0], y - d[1]), (x + d[0], y + d[1])], "#0f2219" if r.random() < 0.6 else "#6f9080", r.uniform(0.15, 0.5), a=r.uniform(0.3, 0.9))
    for (x, y, w, h, c, t) in ((92, 92, 70, 44, "#8f918c", 6), (300, 128, 46, 60, "#a32a1c", -12), (196, 214, 58, 26, "#8f918c", 3), (352, 70, 34, 20, "#b9a040", 20), (120, 200, 30, 30, "#26262a", 0)):
        b = Art(w + 24, h + 24, 4, None)                                        # overspray round something that is no longer there
        b.rect(12, 12, w, h, "#ffffff", 3)
        al = nd.gaussian_filter(arr(b.im.getchannel("A")), 7 * b.k / 4)
        hole = arr(b.im.getchannel("A"))
        n = cloud(*al.shape, 10, int(x), 5, 0.75)
        m = np.clip(al * 1.6, 0, 1) * (1 - nd.gaussian_filter(hole, 1.0)) * (0.55 + 0.7 * n)
        o = np.zeros(al.shape + (4,), np.float32)
        o[..., :3] = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) / 255
        o[..., 3] = np.clip(m, 0, 0.9)
        b.im = Image.fromarray((o * 255).astype(np.uint8), "RGBA")
        a.paste(b, x, y, ang=t)
    for _ in range(26):
        x, y, q = r.uniform(40, 410), r.uniform(30, 270), 0.4 + 2.2 * r.random() ** 3
        a.oval(x, y, q, q * r.uniform(0.6, 1.0), fill=str(r.choice(["#a32a1c", "#8f918c", "#8fb92a", "#c9b98a", "#1b1a18", "#6b5234"])))
    a.text(322, 271.6, "IT ISN'T", "hand", 6.4, "#d9d2bc", ang=2)
    a.save("cutting_mat", dict(seed=231, fade=0.12, yellow=0.12, dirt=0.35, edge=0.15, scuffs=0.0, rings=[(372, 196, 41), (388, 214, 41)]))


def drawing(id_, W, crop=None, src=SRC):
    """Line drawing of one of our models, made from its cut-out."""
    im = Image.open("%s/%s_cut.png" % (src, id_)).convert("RGBA")
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox())
    if crop:
        im = im.crop(tuple(round(q * (im.width, im.height)[i % 2]) for i, q in enumerate(crop)))
    im = im.resize((W, round(W * im.height / im.width)), Image.LANCZOS)
    al = arr(im.getchannel("A"))
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    g = arr(bg.convert("L"))
    g = nd.gaussian_filter(g, 0.6) * al + (1 - al)
    dog = nd.gaussian_filter(g, 0.8) - 0.985 * nd.gaussian_filter(g, 1.9)
    line = 1 - ss(-0.012, 0.006, dog)
    rim = np.clip(nd.gaussian_gradient_magnitude(al, 0.9) * 2.2, 0, 1)
    m = np.clip(np.maximum(line * al, rim), 0, 1)
    o = np.zeros(m.shape + (4,), np.float32)
    o[..., :3] = np.array((0.11, 0.105, 0.10))
    o[..., 3] = m
    return Image.fromarray((o * 255).astype(np.uint8), "RGBA")


def sheets():
    W, H = 297, 210                                                             # instructions, folded once
    a = Art(W, H, 6, "#ddd5c0")
    a.line([(W / 2, 4), (W / 2, H - 4)], "#b8ae96", 0.2)
    roundel(a, 17, 16, 9)
    a.text(30, 9.5, "THE REPO", "racing", 7.5, INK, "l", skew=9)
    a.text(30, 20, "KIT K-201   ASSEMBLY INSTRUCTIONS   SHEET 2 OF 3", "barlow", 2.6, INK, "l", track=0.1)
    d = drawing("repo", 900)
    step = [(10, 30, 64, 1, (0.0, 0.35, 0.45, 1.0), "Fit wheels (A) to axles (B)."), (80, 30, 62, 2, (0.42, 0.1, 1.0, 1.0), "Fit bonnet. It will not fit."),
            (10, 88, 132, 3, None, "Repeat step 1 for the other side, then step 2 with more force.")]
    for x, y, w, n, crop, s in step:
        q = drawing("repo", 700, crop)
        h = min(w * q.height / q.width, 44 if n < 3 else 74)
        w2 = h * q.width / q.height
        a.rect(x, y, w, h + 14, None, 0, INK, 0.25)
        a.paste(q, x + (w - w2) / 2, y + 7, w2, h)
        a.rect(x, y, 7, 7, INK)
        a.text(x + 3.5, y + 1.7, str(n), "anton", 3.6, PA)
        a.text(x + 9, y + 2.4, s, "barlow", 2.3, INK, "l", w=w - 11)
    a.text(10, 186, "Parts 31 to 36 are left over. This is correct.", "barlow", 3.0, INK, "l")
    a.text(10, 194, "Lost a part? Write to KAPUT Spares, enclosing the part.", "barlow", 2.6, INK, "l")
    x = W / 2 + 8
    a.text(x, 10, "PAINTING", "anton", 5.0, INK, "l", track=0.2)
    for j, (c, s) in enumerate((("A", "Rust"), ("B", "Other rust"), ("C", "Matt black"), ("D", "Bumper"))):
        a.oval(x + 3 + j * 33, 23, 2.6, line=INK, lw=0.3)
        a.text(x + 3 + j * 33, 21.8, c, "barlow", 2.4, INK)
        a.text(x + 8 + j * 33, 21.7, s, "barlow", 2.4, INK, "l")
    h = 122 * d.height / d.width
    a.paste(d, x + 5, 32, 122, h)
    y = 40 + h
    a.line([(x, y), (W - 10, y)], INK, 0.25)
    a.text(x, y + 4, "DECALS", "anton", 5.0, INK, "l", track=0.2)
    a.para(x, y + 13, 126, "Cut out the decal and dip it in warm water for 20 seconds. Slide it into position with a wet brush. It will now be in the wrong place. Wait until it is dry before you regret it.", "barlow", 2.7, INK, 1.6)
    a.para(x, y + 38, 126, "Number plates: choose the set that suits the evening. Do not fit both.", "barlow", 2.7, INK, 1.6)
    a.text(W - 10, H - 9, "Printed in a hurry", "barlow", 2.2, INK, "r")
    a.save("instructions", dict(seed=241, fade=0.02, yellow=0.25, dirt=0.25, edge=0.3, scuffs=0.0, folds=[("x", 0.5), ("y", 0.5)], rings=[(214, 150, 33)]))
    a = Art(110, 70, 10, "#a9bcc0")                                            # decals on their blue paper
    a.rect(2, 2, 106, 66, None, 1, "#7f9498", 0.2)
    for i, s in enumerate(("PAY UP", "NOT MINE")):
        a.rect(6 + i * 25, 6, 22, 7, "#e9e2cf", 0.8, INK, 0.3)
        a.text(17 + i * 25, 7.7, s, "barlow", 3.4, INK)
        a.rect(6 + i * 25, 15, 22, 7, "#e9e2cf", 0.8, INK, 0.3)
        a.text(17 + i * 25, 16.7, s, "barlow", 3.4, INK)
    for i, c in enumerate((INK, "#e9e2cf", RD)):
        a.rect(58, 6 + i * 5, 46, 3, c)
    a.text(18, 27, "13", "anton", 11, INK)
    a.text(36, 27, "13", "anton", 11, INK)
    roundel(a, 56, 33, 6.5)
    roundel(a, 72, 33, 6.5)
    a.text(94, 29, "HAMMERED", "anton", 3.6, "#c8371a", w=24)
    a.text(94, 35, "STAPLETON", "anton", 3.6, INK, w=24)
    a.text(27, 45, "IT BELONGS TO", "barlow", 3.0, INK)
    a.text(27, 49.6, "SOMEBODY ELSE", "barlow", 3.0, INK)
    for i in range(9):
        a.rect(56 + i * 5.4, 45, 2.7, 8, INK if i % 2 == 0 else AM)
    a.text(6, 62.4, "KIT K-201   DECAL SHEET   ONE CORNER HAS BEEN USED", "barlow", 1.9, "#33484c", "l")
    a.poly([(110, 52), (110, 70), (88, 70), (92, 63), (99, 62), (103, 56)], "#c9bfa6")
    a.save("decals", dict(seed=242, fade=0.02, yellow=0.1, dirt=0.2, edge=0.25, scuffs=0.0))


def power():
    a = Art(120, 74, 10, "#26262a")                                            # face of the four bay charger
    a.text(8, 6.5, "OVERNIGHT", "anton", 7.6, PA, "l", track=0.35)
    a.text(8.4, 17.2, "CHARGES BY THURSDAY", "barlow", 2.7, AM, "l", track=0.2)
    a.text(112, 7.5, "4 x AA / D", "barlow", 3.4, PA, "r")
    a.text(112, 13.6, "1.2 V  180 mA", "barlow", 2.2, "#b9b19b", "r")
    for i in range(4):
        a.text(21 + i * 26, 64.6, str(i + 1), "barlow", 3.0, "#b9b19b")
    a.save("charger_face", dict(seed=251, fade=0.05, yellow=0.1, dirt=0.3, edge=0.1, scuffs=0.06))
    a = Art(130, 80, 10, "#a02a1a")                                            # the big one with a dial
    a.rect(0, 0, 130, 80, None, 0, INK, 1.0)
    a.text(8, 7, "OVERNIGHT 12", "anton", 7.6, PA, "l", track=0.3)
    a.text(8.4, 17.6, "PACK CHARGER   7.2 / 9.6 / 12 V", "barlow", 2.6, AM, "l", track=0.15)
    a.text(70, 45, "AMPS", "barlow", 2.8, PA)
    for i in range(7):
        t = math.radians(225 - i * 45)
        a.line([(97 + 15.5 * math.cos(t), 62 - 15.5 * math.sin(t)), (97 + 18 * math.cos(t), 62 - 18 * math.sin(t))], PA, 0.6)
        a.text(97 + 21 * math.cos(t), 60.8 - 20.5 * math.sin(t), str(i), "barlow", 2.6, PA)
    a.text(20, 66, "LIVE", "barlow", 2.8, PA)
    a.text(38, 66, "FULL", "barlow", 2.8, PA)
    a.text(56, 66, "FIRE", "barlow", 2.8, PA)
    a.save("charger_big", dict(seed=252, fade=0.05, yellow=0.1, dirt=0.35, edge=0.3, scuffs=0.06))
    a = Art(36, 22, 10, "#e3dac2")                                             # meter behind glass
    for i in range(11):
        t = math.radians(140 - i * 10)
        a.line([(18 + 20 * math.cos(t), 25 - 20 * math.sin(t)), (18 + (23 if i % 5 == 0 else 21.6) * math.cos(t), 25 - (23 if i % 5 == 0 else 21.6) * math.sin(t))], INK if i < 8 else RD, 0.4)
    a.text(18, 12.6, "V", "barlow", 3.2, INK)
    t = math.radians(74)
    a.line([(18, 25), (18 + 20.5 * math.cos(t), 25 - 20.5 * math.sin(t))], RD, 0.5)
    a.save("charger_meter", dict(seed=253, fade=0.02, yellow=0.3, dirt=0.2, edge=0.2, scuffs=0.0))
    for name, L, C in (("cell_aa", 49.0, 45.6), ("cell_d", 59.0, 107.5)):      # KAPUT cells: x round, y along; upright when the plus is up
        a = Art(C, L, 12 if name == "cell_aa" else 8, INK)
        a.rect(0, 0, C, L * 0.30, GR)
        a.rect(0, L * 0.30, C, L * 0.018, AM)
        u = C / 45.6
        for k_ in ((0.5,) if name == "cell_aa" else (0.25, 0.75)):
            x = C * k_
            b = Art(L * 0.62, 11 * min(u, 1.7), a.px, None)
            b.text(b.w / 2, b.h * 0.10, "KAPUT", "anton", b.h * 0.80, GR, w=b.w * 0.96, track=0.3)
            c = b.done().rotate(90, expand=True)
            a.paste(c, x - b.h / 2, L * 0.35, b.h, b.w)
            a.text(x, L * 0.05, "+", "barlow", 3.0 * u, INK)
            a.text(x, L * 0.17, "HEAVYISH DUTY", "barlow", 2.0 * min(u, 1.6), INK, w=C * 0.40, track=0.08)
            b = Art(L * 0.60, 3.0 * min(u, 1.6), a.px, None)
            b.text(b.w / 2, 0.4, "%s  1.5 V  DO NOT CHARGE" % ("AA" if name == "cell_aa" else "D"), "barlow", b.h * 0.62, "#b9b19b", w=b.w)
            c = b.done().rotate(90, expand=True)
            a.paste(c, x + 7.4 * min(u, 1.7), L * 0.36, b.h, b.w)
        a.save(name, dict(seed=254, fade=0.02, yellow=0.06, dirt=0.15, edge=0.0, scuffs=0.05))
    a = Art(56, 26, 12, "#d6cdb6")                                             # what is stuck on the solder stand
    a.text(28, 3.6, "HOT.", "hand", 8.6, "#a32a1c", ang=1)
    a.text(28, 15.6, "ASK KEV.", "hand", 6.0, "#1c1b22", ang=-1)
    a.save("hot", dict(seed=255, fade=0.04, yellow=0.25, dirt=0.35, edge=0.5, scuffs=0.0))


def plates():
    what = {"repo": ("THE REPO", "Not for sale. Not his, either."), "widowmaker": ("WIDOWMAKER", "Table record, 2011. Still under protest."), "fat_tony": ("FAT TONY", "Second place, 2014"),
            "mr_drippy": ("MR DRIPPY", "Teeth by D. H."), "last_ride": ("LAST RIDE", "In memory of the first one"), "low_life": ("LOW LIFE", "Do not press down")}
    for i, (t, s) in what.items():
        a = Art(78, 13, 14, "#15130f")
        a.rect(0.8, 0.8, 76.4, 11.4, None, 0.6, "#a88b4a", 0.3)
        a.text(39, 2.6, t, "oldb", 3.6, "#cdb06a", track=0.3, w=70)
        a.text(39, 8.2, s, "old", 2.1, "#cdb06a", w=70)
        a.save("plate_" + i, dict(seed=260, fade=0.02, yellow=0.05, dirt=0.2, edge=0.2, scuffs=0.06))
    a = Art(70, 30, 12, "#1c1c1f")
    a.text(35, 4, "COMMANDER II", "anton", 6.0, PA, track=0.25)
    a.text(35, 13.6, "CHARGING CRADLE", "barlow", 3.0, GR, track=0.3)
    a.text(35, 21.6, "PUT IT BACK", "hand", 4.8, "#d9d2bc", ang=1)
    a.save("cradle", dict(seed=261, fade=0.03, yellow=0.05, dirt=0.3, edge=0.2, scuffs=0.06))
    a = Art(84, 30, 12, "#d9cfb6")                                             # jam jar
    a.rect(1.5, 1.5, 81, 27, None, 2, "#8a2a3a", 0.5)
    a.text(42, 6.0, "Damson", "gochi", 8.4, "#2a2540", ang=1)
    a.text(42, 18.6, "2009", "gochi", 6.0, "#2a2540", ang=-1)
    a.save("jam", dict(seed=262, fade=0.10, yellow=0.4, dirt=0.4, edge=0.6, scuffs=0.0))


if __name__ == "__main__":
    want = sys.argv[1:]
    for f in (paint, glue, mat, sheets, power, plates):
        if not want or f.__name__ in want:
            f()
            print("PAINTED", f.__name__, flush=True)
