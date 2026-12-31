"""Everything in the Room that is made of paper or has only words on it: posters, signs, notices, bills, letters, labels.

paint_paper.py [name ...]      pictures go to .cache/room/art. The cars and Big Earl come from boxart.py's cut-outs, the rat from rat.py."""
import sys

from paintkit import *          # noqa: F401,F403
from paintkit import ART, ROOT, Art, Image, ImageFilter, arr, blend, cloud, img, math, nd, np, os, ss
from paint_boxes import roundel, tape

INK, PA, RD, GR = "#1b1a18", "#e8dfc8", "#a92c17", "#8fb92a"
BOX = ROOT.replace("\\", "/") + "/.cache/room/box/"
PEN, BIRO, REDPEN = "#1c1b22", "#22356b", "#a3231c"


def col(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def litho(id_, inks, cuts, w, soft=1.3, flip=False, gain=1.0):
    """A cut-out reduced to a few flat inks, dark to light, w pixels wide."""
    a = Image.open(BOX + id_ + "_cut.png").convert("RGBA")
    a = a.crop(a.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    a = a.resize((w, round(a.height * w / a.width)), Image.LANCZOS)
    if flip:
        a = a.transpose(Image.FLIP_LEFT_RIGHT)
    f = arr(a)
    al = f[..., 3]
    l_ = f[..., :3] @ np.array((0.30, 0.59, 0.11), np.float32) * gain
    k = soft * w / 700
    l_ = nd.gaussian_filter(l_ * al, k) / (nd.gaussian_filter(al, k) + 1e-3)
    o = np.zeros(f.shape, np.float32)
    o[..., :3] = col(inks[0])
    for c, t in zip(inks[1:], cuts):
        blend(o, c, ss(t - 0.012, t + 0.012, l_))
    o[..., 3] = ss(0.40, 0.60, nd.gaussian_filter(al, 0.8))
    return img(o)


def put(a, im, x, y, w, ang=0.0):
    a.paste(im, x, y, w, w * im.height / im.width, ang)


# ---------------------------------------------------------------- posters, 420 x 594

def race():
    a = Art(420, 594, 3, "#dccb9f")
    red = [(0, 214), (420, 104), (420, 408), (0, 486)]
    a.poly(red, RD)
    a.text(24, 26, "WORLD FINALS", "gothic", 66, INK, "l", fit=372)
    a.text(25, 108, "REMOTE CONTROLLED CARS.  SCALE 1:64.", "barlow", 8.4, INK, "l", w=250, track=0.5)
    # speed
    for i, (y, l_, h, c) in enumerate(((330, 210, 5, PA), (352, 260, 9, INK), (374, 190, 4, PA), (392, 240, 7, INK), (300, 160, 4, INK), (412, 200, 3.4, PA))):
        t = math.radians(12)
        x1, y1 = 40 + l_, y - l_ * math.tan(t)
        a.poly([(-10, y + 10 * math.tan(t)), (x1, y1), (-10, y + h + 10 * math.tan(t))], c)
    put(a, litho("widowmaker", (INK, "#4a4a40", "#c8b98a", "#efe0b6"), (0.22, 0.46, 0.68), 700), 246, 142, 150, 12)
    put(a, litho("repo", (INK, "#54301c", "#d29a3c", "#f0e2ba"), (0.20, 0.42, 0.66), 1300), 44, 236, 338, 11)
    a.line([(24, 500), (396, 500)], INK, 1.4)
    a.text(396, 510, "1998", "anton", 58, RD, "r", w=150)
    a.text(24, 508, "HALL 2, LEISURE CENTRE", "anton", 18.5, INK, "l", w=205)
    a.text(24, 535, "SUNDAY 4 OCTOBER.  DOORS 10 A.M.", "barlow", 10.5, INK, "l", w=372)
    a.text(24, 552, "ADMISSION £2.  PARKING £4.", "barlow", 10.5, RD, "l", w=372)
    a.text(24, 574, "THE CARS CANNOT SEE YOU. PLEASE STAND BACK.", "barlow", 5.4, "#4a4232", "l", track=0.5)
    a.text(262, 418, "To Dale,", "caveat", 12, PEN, "l", ang=5)
    a.text(262, 437, "who saw nothing.", "caveat", 12, PEN, "l", ang=5)
    a.text(300, 458, "Marcus", "yest", 17, PEN, "l", ang=8)
    a.save("poster_race", dict(seed=500, fade=0.16, yellow=0.30, dirt=0.35, edge=0.5, folds=[("x", 0.5), ("y", 0.5)], scuffs=0.05))


def ridge(seed, y0, amp, flat, n=60, w=420):
    """Skyline of table mountains."""
    r = np.random.default_rng(seed)
    x, y, pts = 0.0, y0, [(0, 600), (0, y0)]
    up = False
    while x < w:
        if up:
            run = r.uniform(*flat)
            pts += [(x + 3, y), (x + run * 0.5, y + r.uniform(-1.5, 1.5)), (x + run, y + r.uniform(-1, 1))]
            x += run
            d = amp * r.uniform(0.6, 1.0)
            pts += [(x + 4, y + d * 0.55), (x + 7, y + d * 0.6), (x + d * 0.75, y + d)]
            x += d * 0.75
            y = y0
        else:
            run = r.uniform(12, 46)
            pts += [(x + run, y0 + r.uniform(-1.5, 1.5))]
            x += run
            d = amp * r.uniform(0.5, 1.0)
            pts += [(x + d * 0.5, y0 - d * 0.42), (x + d * 0.5 + 3, y0 - d * 0.46), (x + d * 0.5 + 6, y0 - d)]
            x += d * 0.5 + 6
            y = y0 - d
        up = not up
    return pts + [(w, 600)]


def desert():
    a = Art(420, 594, 3, "#24414a")
    bands = ["#24414a", "#33525a", "#4f6660", "#7b7a5c", "#a88650", "#c99450", "#dba85e", "#e6bd78", "#ecca8c"]
    for i, c in enumerate(bands):
        a.rect(0, i * 44, 420, 600, c)
    a.oval(262, 252, 92, fill="#eccd90")
    a.oval(262, 252, 80, fill="#f2dfb2")
    a.poly(ridge(4, 388, 40, (30, 60)), "#c08048")
    a.poly(ridge(9, 408, 62, (36, 84)), "#9a4f2a")
    e = litho("big_earl", ("#2a1714", "#6d301d", "#b8703c", "#ecc98c"), (0.22, 0.44, 0.66), 560, 1.6)
    h = 352
    put(a, e, 58, 78, h * e.width / e.height)
    a.poly(ridge(15, 442, 44, (50, 120)), "#66291a")
    a.poly([(0, 446), (420, 436), (420, 600), (0, 600)], "#c98a4a")
    a.poly([(0, 470), (420, 452), (420, 470), (0, 500)], "#d9a25c")
    r = np.random.default_rng(3)
    for _ in range(34):
        x, y = r.uniform(0, 420), r.uniform(452, 502)
        k = (y - 440) / 60
        a.poly([(x, y), (x + 9 * k, y - 3 * k), (x + 15 * k, y)], "#8a4524")
        a.poly([(x + 15 * k, y), (x + 9 * k, y - 0.2), (x + 34 * k, y + 1.6 * k)], "#a8683a")
    a.poly([(262, 485), (322, 484), (402, 497), (300, 494)], "#8a4524")
    put(a, litho("repo", ("#1f1210", "#6d301d", "#c9552a", "#f0d9a0"), (0.24, 0.44, 0.70), 500, 1.8), 258, 458, 72)
    a.rect(0, 510, 420, 90, "#1f1512")
    a.text(210, 519, "THE DESERT", "bowl", 40, "#ecc98c", fit=368)
    a.text(210, 566, "COME AND SEE IT.  BIG EARL DID.", "barlow", 8.8, "#ecc98c", track=0.8, w=372)
    a.text(210, 582, "DESERT TOURIST OFFICE (CLOSED)", "barlow", 3.8, "#a8763f", track=0.8)
    a.save("poster_desert", dict(seed=501, fade=0.20, yellow=0.22, dirt=0.35, edge=0.55, folds=[("y", 0.36)], scuffs=0.06))


def kaput():
    a = Art(420, 594, 3, "#cf952a")
    for i in range(28):
        t0, t1 = (i * 2) * math.pi / 28, (i * 2 + 1) * math.pi / 28
        a.poly([(210, 330), (210 + 700 * math.cos(t0), 330 + 700 * math.sin(t0)), (210 + 700 * math.cos(t1), 330 + 700 * math.sin(t1))], "#dba63e")
    a.text(210, 28, "BATTERIES", "passion", 62, INK, fit=372)
    a.text(210, 108, "NOT INCLUDED.", "passion", 40, INK, fit=372)
    c = Image.open(BOX + "fat_tony_cut.png").convert("RGBA")
    c = c.crop(c.getbbox())
    k = arr(c).copy()
    q = k[..., :3]
    q = np.clip((q - 0.5) * 1.25 + 0.46, 0, 1)
    k[..., :3] = q * np.array((1.0, 0.93, 0.80), np.float32) + np.array((0.05, 0.03, 0.0), np.float32)
    c = img(k)
    sh = Image.new("RGBA", c.size, (60, 34, 10, 0))
    sh.putalpha(c.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: v // 2))
    put(a, sh, 40, 196, 352)
    put(a, c, 30, 182, 360)
    a.oval(356, 214, 34, fill=RD)
    a.text(356, 197, "SCALE", "barlow", 7, PA, track=0.6)
    a.text(356, 208, "1:64", "anton", 18, PA, w=54)
    a.text(210, 452, "THEY NEVER WERE.", "passion", 36, "#8d1f10", fit=372)
    a.rect(0, 506, 420, 88, INK)
    roundel(a, 62, 550, 33)
    a.text(116, 526, "KAPUT FINE TOYS", "anton", 15, PA, "l", w=280)
    a.text(116, 548, "ASK YOUR DEALER.", "barlow", 9, "#cf952a", "l")
    a.text(116, 562, "HE WILL NOT KNOW EITHER.", "barlow", 9, "#cf952a", "l")
    # sun from the window for thirty years, less of it where the calendar hung

    def sun(f):
        h, w = f.shape[:2]
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        x, y = x / w * 420, y / h * 594
        m = 0.42 - 0.20 * x / 420
        box = ss(236, 239, x) * ss(300, 303, y) * ss(414, 411, x) * ss(560, 557, y)
        m = m * (1 - 0.40 * box)
        g = f.mean(-1, keepdims=True)
        return f + (g * 0.35 + 0.65 * np.array((0.80, 0.75, 0.62), np.float32) - f) * m[..., None]
    a.tint(sun)
    a.save("poster_kaput", dict(seed=502, fade=0.08, yellow=0.20, dirt=0.35, edge=0.55, folds=[("x", 0.5), ("y", 0.33), ("y", 0.67)], scuffs=0.05))


# ---------------------------------------------------------------- boards and signs

CHAMPS = (("2007", "R. BARRY", ""), ("2008", "R. BARRY", ""), ("2009", "NOT HELD", "FLOOD"), ("2010", "SVETLANA", ""), ("2011", "DISPUTED", ""), ("2012", "DISPUTED", ""), ("2013", "NOT HELD", "SAME DISPUTE"), ("2014", "BIG RON", ""),
          ("2015", "DENISE", ""), ("2016", "DENISE", ""), ("2017", "FR. MIKE", "UNDER PROTEST"), ("2018", "NOT HELD", "FIRE"), ("2019", "DENISE", ""), ("2020", "D. PRITCHARD", "UNOPPOSED"), ("2021", "KEV", "NINE MINUTES"),
          ("2022", "PAT", "SINCE BANNED"), ("2023", "MARCUS", ""), ("2024", "MARCUS", ""), ("2025", "DENISE", ""))


def honours():
    G = "#c79a3f"
    a = Art(540, 780, 3, None)
    a.text(270, 26, "THURSDAY CLUB", "cinzel", 33, G, fit=440, wght=800)
    a.text(270, 74, "CHAMPIONS", "cinzel", 15, G, track=7, wght=700)
    a.rect(60, 104, 420, 1.6, G)
    a.rect(60, 107.4, 420, 0.8, G)
    for i, (y, n, q) in enumerate(CHAMPS):
        yy = 122 + i * 33.0
        a.text(84, yy, y, "oldb", 14, G, "l", track=0.8)
        w = a.text(196, yy, n, "oldb", 14, G, "l", track=0.8, w=300)[1]
        if q:
            a.text(196 + w + 9, yy + 4.2, "(" + q + ")", "oldb", 8.2, G, "l", track=0.3, w=280 - w)
    a.save("board_honours")


def bingo():
    a = Art(600, 300, 2.6, "#16233f")
    a.rect(12, 12, 576, 276, None, 10, "#d8cba4", 3.0)
    a.text(300, 44, "EYES DOWN", "bebas", 92, "#e0d3ac", fit=500)
    a.rect(50, 160, 500, 2.4, "#d8cba4")
    a.text(300, 178, "NO TALKING DURING A FULL HOUSE", "barlow", 21, "#e0d3ac", track=0.8, w=500)
    a.text(300, 228, "PALAIS BINGO & SOCIAL", "stardos", 14, "#b99a4c", track=2.4)
    a.save("sign_bingo", dict(seed=510, fade=0.06, yellow=0.12, dirt=0.35, edge=0.35, scuffs=0.05))


def battery():
    a = Art(297, 420, 4, "#d2aa2c")
    a.rect(0, 0, 297, 74, INK)
    a.text(148.5, 21, "LITHIUM BATTERIES", "anton", 24, "#e0b83a", fit=262)
    a.rect(14, 82, 269, 3, INK)
    # a cell that has eaten too much, in a triangle
    a.poly([(148.5, 96), (208, 198), (89, 198)], INK)
    a.poly([(148.5, 109), (196.5, 191.5), (100.5, 191.5)], "#d2aa2c")
    a.oval(148.5, 168, 25, 12.5, fill=INK)
    a.rect(125, 160, 47, 16, INK, 1.5)
    a.rect(172, 164, 4.4, 8, INK)
    for x in (-13, 0, 13):
        a.line([(148.5 + x, 151), (148.5 + x * 1.5, 143)], INK, 1.8)
    a.text(148.5, 210, "IF ONE SWELLS UP:", "anton", 15.5, INK, w=262)
    for i, s in enumerate(("Do not press it down again.", "Carry it outside. Walk.", "Put it in the sand bucket.", "Move your van.", "Then tell Dale.")):
        y = 238 + i * 23.5
        a.oval(27, y + 5.4, 8.6, fill=INK)
        a.text(27, y + 1.0, str(i + 1), "barlow", 8.8, "#e0b83a")
        a.text(44, y, s, "barlow", 10.6, INK, "l", w=238)
    a.rect(0, 366, 297, 54, INK)
    a.text(148.5, 376, "D. PRITCHARD, PROPRIETOR", "barlow", 7.6, "#e0b83a", track=0.6)
    a.text(148.5, 393, "THIS HAS HAPPENED 11 TIMES", "barlow", 9.4, "#e0b83a", track=0.6)
    tape(a, 146, 279, "NO SAND. USE KEV'S COAT", 132, 19, 2.4, 7.2)
    a.save("sign_battery", dict(seed=511, fade=0.10, yellow=0.15, dirt=0.35, edge=0.5, scuffs=0.05))


def lean():
    a = Art(420, 297, 3.4, "#d8caa2")
    a.rect(9, 9, 402, 279, None, 0, RD, 9)
    a.text(210, 42, "YOU LEAN ON IT,", "anton", 58, INK, fit=344)
    a.text(210, 124, "YOU BOUGHT IT.", "anton", 66, RD, fit=344)
    a.rect(38, 218, 344, 2, INK)
    a.text(210, 233, "THIS INCLUDES THE DOOR, RON.", "barlow", 15, INK, track=0.8, w=336)
    a.save("sign_lean", dict(seed=512, fade=0.08, yellow=0.28, dirt=0.42, edge=0.55, scuffs=0.05))


# ---------------------------------------------------------------- notices

def cat():
    a = Art(210, 297, 6, "#cdc6b4")
    a.text(105, 17, "MISSING", "bowl", 28, INK, fit=172)
    p = Image.open(ART + "/rat_raw.png").convert("L").crop((300, 262, 740, 572))
    f = arr(p)
    f = np.clip((f - 0.10) * 2.5, 0, 1) ** 0.9
    h, w = f.shape
    f = np.clip(f + 0.10 * (cloud(h, w, 3, 5, 3) - 0.5), 0, 1)
    f = f * 0.74 + 0.08
    a.paste(img(np.stack([f, f * 0.985, f * 0.94], -1)), 30, 56, 150, 106)
    a.rect(30, 56, 150, 106, None, 0, INK, 0.7)
    a.text(105, 171, "CAT.  ANSWERS TO COLIN.", "hand", 8.6, PEN, ang=0.6, w=184)
    a.text(105, 188, "GREY.  LONG TAIL.  SHY.", "hand", 8.6, PEN, ang=-0.5, w=184)
    a.text(105, 205, "LAST SEEN BEHIND THE FRIDGE.", "hand", 8.6, PEN, ang=0.4, w=188)
    a.text(66, 222.5, "That is not a cat.", "gochi", 6.6, REDPEN, ang=2.0)
    a.text(150, 226, "He is to me. Mike", "caveat", 6.2, BIRO, ang=-1.5)
    for i in range(10):                                                          # strips to tear off
        x = 21 * i
        a.line([(x, 240), (x, 297)], "#8a8372", 0.35)
        b = Art(56, 20, a.px, None)
        b.text(28, 3.2, "COLIN", "hand", 5.0, PEN, ang=0.8)
        b.text(28, 11.4, "FR. MIKE  960 088", "barlow", 4.0, INK, w=50)
        a.paste(b.done().rotate(90, expand=True), x + 0.5, 240.5, 20, 56)
    a.line([(0, 240), (210, 240)], "#8a8372", 0.35)
    a.save("notice_cat", dict(seed=520, fade=0.04, yellow=0.22, dirt=0.30, edge=0.45, folds=[("y", 0.41)], scuffs=0.0))


def rules():
    a = Art(210, 297, 5, "#d0c6a6")
    a.text(105, 24, "THURSDAY CLUB", "typeb", 9.6, INK, fit=150)
    a.text(105, 42, "RULES", "typeb", 6.4, INK, track=3)
    a.line([(30, 54), (180, 54)], INK, 0.5)
    y = 66
    for i, s in enumerate(("The table is the table. The floor is the floor. Know which one you are on.", "What comes off your car is yours until it stops moving.", "Nobody touches another person's controller. Not to help.",
                           "If Denise says sit down, sit down. She is a nurse.", "Last one out switches off the amplifier. At the switch, not at the wall.")):
        a.text(24, y, "%d." % (i + 1), "typeb", 4.4, INK, "l")
        y = a.para(36, y, 150, s, "type", 4.3, INK, 1.85) + 6.6
    a.line([(30, 236), (180, 236)], INK, 0.5)
    a.text(24, 243, "There were more. These are the ones that worked.", "type", 3.5, INK, "l", w=160)
    a.text(134, 262, "D. Pritchard", "yest", 9.0, BIRO, ang=4)
    a.save("sheet_rules", dict(seed=521, fade=0.06, yellow=0.34, dirt=0.35, edge=0.6, folds=[("y", 0.34), ("y", 0.67)], scuffs=0.0))


def gazette():
    a = Art(186, 200, 7, "#cbc0a2")
    a.text(8, 7, "MOORSIDE GAZETTE", "oldb", 4.4, INK, "l")
    a.text(178, 7.6, "Friday 14 March 2025        7", "old", 3.6, INK, "r")
    a.line([(6, 14.5), (180, 14.5)], INK, 0.7)
    a.text(8, 21, "'Not a front',", "oldb", 14.5, INK, "l", w=170)
    a.text(8, 44, "says shop owner", "oldb", 14.5, INK, "l", w=170)
    p = Image.open(BOX + "repo.png").convert("L").crop((150, 90, 1450, 1010)).resize((900, 637), Image.LANCZOS)      # screened as newspapers do
    f = arr(p)
    f = np.clip((f - 0.12) * 1.35, 0, 1)
    y, x = np.mgrid[0:637, 0:900].astype(np.float32)
    c, s = math.cos(0.785), math.sin(0.785)
    k = 2 * math.pi / 6.4
    dots = 0.5 + 0.25 * (np.cos((x * c + y * s) * k) + np.cos((x * s - y * c) * k))
    g = ss(0.42, 0.58, f * 0.86 + 0.07 + (dots - 0.5) * 0.62 + 0.0)
    g = g * 0.66 + 0.12
    a.paste(img(np.stack([g, g * 0.97, g * 0.88], -1)), 8, 68, 112, 79)
    a.text(8, 150, "The shop on a Thursday. Mr Pritchard asked us to use", "oldi", 2.9, INK, "l")
    a.text(8, 155, "this picture.", "oldi", 2.9, INK, "l")
    body = ("The owner of a model shop on the Moorside Industrial Estate has denied that the business is a front for anything.|\"If it was a front there would be something behind it,\" said Mr Dale Pritchard, 58.|"
            "Neighbours had reported smoke, blue flashes and a low humming on Thursday evenings.|Mr Pritchard said the humming was an amplifier. The smoke was several people. He did not wish to discuss the flashes.|"
            "Police have visited the premises twice since January. A spokesman said nothing illegal had been found, only a very large table.|One of the officers has since joined.|"
            "The shop has been in business for nineteen years. Asked whether it made money, Mr Pritchard said: \"Not in that sense.\"|The council said it had received no application for a crane.|Mr Pritchard said the crane was 1:64.|"
            "A neighbour, who did not want to be named, said the noise usually stopped at about two in the morning. \"Then somebody claps,\" she said.|"
            "Mrs Pritchard could not be reached. Mr Pritchard said he had the same problem.|The shop is open from Monday to Saturday. It sells model kits.").split("|")
    cols = [(126, 68, 53, 160), (8, 164, 53, 193), (67, 164, 53, 193), (126, 164, 53, 246)]
    n, yy = 0, cols[0][1]
    for q in body:
        out, cur = [], "   "
        for w_ in q.split():
            t = (cur + " " + w_) if cur.strip() else cur + w_
            if a.word(t, "old", 2.55, INK)[3] > cols[n][2] * a.k:
                out.append(cur)
                cur = w_
            else:
                cur = t
        out.append(cur)
        for r in out:
            if yy > cols[n][3] - 4 and n < 3:
                n += 1
                yy = cols[n][1]
            a.text(cols[n][0], yy, r, "old", 2.55, INK, "l", w=cols[n][2])
            yy += 4.45
    for x in (64, 123):
        a.line([(x, 164), (x, 191)], INK, 0.2)
    a.save("cutting_gazette", dict(seed=522, fade=0.05, yellow=0.55, dirt=0.30, edge=0.6, folds=[("x", 0.5), ("y", 0.55)], scuffs=0.0))


# ---------------------------------------------------------------- post

def letter():
    a = Art(210, 297, 5, "#d3cbb3")
    a.text(105, 18, "PYKE, HARGREAVE & PYKE", "oldb", 7.4, INK, track=1.0)
    a.text(105, 30, "SOLICITORS", "old", 3.8, INK, track=2.4)
    a.line([(24, 39), (186, 39)], INK, 0.4)
    a.text(24, 48, "Mr D. Pritchard", "type", 3.5, INK, "l")
    a.text(24, 54, "Dale's Hobby Hole", "type", 3.5, INK, "l")
    a.text(186, 48, "9 December 2026", "type", 3.5, INK, "r")
    a.text(186, 54, "Our ref. P/PRIT/19", "type", 3.5, INK, "r")
    a.text(24, 70, "Dear Mr Pritchard,", "type", 3.7, INK, "l")
    a.text(24, 81, "PRITCHARD v. PRITCHARD", "typeb", 3.9, INK, "l")
    y = 92
    for s in ("Thank you for your letter of 2 December, which was a beer mat.", "Our client does not want the Table. Our client has asked us to say so at the beginning of every letter.",
              "Our client wants half of what the Table cost. You have written that it cost \"everything\". We require receipts.", "You also ask who gets the amplifier. Nobody has asked for the amplifier.",
              "We enclose our account for this letter and for the previous nineteen."):
        y = a.para(24, y, 162, s, "type", 3.6, INK, 1.75) + 4.6
    a.text(24, y + 4, "Yours sincerely,", "type", 3.7, INK, "l")
    a.text(26, y + 16, "H. Pyke", "yest", 9.0, BIRO, "l", ang=3)
    a.text(24, y + 34, "for Pyke, Hargreave & Pyke", "type", 3.5, INK, "l")
    a.text(140, y + 20, "she can have", "hand", 6.4, PEN, ang=5)
    a.text(143, y + 30, "the hum", "hand", 6.4, PEN, ang=5)
    a.save("letter_solicitor", dict(seed=530, fade=0.04, yellow=0.16, dirt=0.28, edge=0.4, folds=[("y", 0.335), ("y", 0.667)], rings=[(152, 118, 40)], scuffs=0.0))


def bill():
    a = Art(210, 297, 5, "#d6cdb4")
    a.rect(0, 0, 210, 34, "#a0281a")
    a.text(14, 9, "MOORSIDE ELECTRICITY", "oswald", 8.4, PA, "l", wght=600)
    a.text(14, 23, "Keeping most of it on since 1948", "barlow", 4.4, PA, "l")
    a.text(14, 46, "FINAL DEMAND", "anton", 21, "#a0281a", "l", fit=140)
    y = 78
    for s in ("Dear Mr Pritchard,", "We refer to our final demand of 4 March, our final demand of 8 June and our final demand of 3 September.", "This one is different. It is red all the way across the top.",
              "96 per cent of your consumption takes place on Thursdays between 20.00 and 02.00. We have asked before what this is. We would still like to know."):
        y = a.para(14, y, 182, s, "barlow", 4.4, INK, 1.7) + 4.4
    a.rect(14, y + 4, 182, 48, None, 1, INK, 0.5)
    for i, (l_, v) in enumerate((("Balance brought forward", "2,206.40"), ("This quarter", "197.10"), ("Cost of the previous letters", "14.10"))):
        a.text(20, y + 9 + i * 8.6, l_, "barlow", 4.4, INK, "l")
        a.text(190, y + 9 + i * 8.6, v, "typeb", 4.0, INK, "r")
    a.line([(14, y + 36), (196, y + 36)], INK, 0.5)
    a.text(20, y + 40.6, "TO PAY, POUNDS", "barlow", 5.6, INK, "l")
    a.text(190, y + 40.6, "2,417.60", "typeb", 5.8, "#a0281a", "r")
    a.para(14, y + 64, 182, "If you have already paid, please disregard this letter. You have not.", "barlow", 4.4, INK, 1.7)
    a.text(118, 276, "after Christmas", "hand", 8.0, PEN, "l", ang=6)
    a.save("bill_final", dict(seed=531, fade=0.04, yellow=0.12, dirt=0.28, edge=0.4, folds=[("y", 0.335), ("y", 0.667)], scuffs=0.0))


def invoice():
    a = Art(210, 297, 5, "#cfd0b8")
    a.text(14, 16, "J. SPARROW", "slab", 10, "#24465a", "l")
    a.text(14, 31, "BATTERIES, WHOLESALE", "barlow", 5.2, "#24465a", "l", track=0.8)
    a.text(196, 17, "INVOICE", "barlow", 9.6, INK, "r", track=1.4)
    a.text(196, 32, "No. 8817", "typeb", 4.6, INK, "r")
    a.line([(14, 42), (196, 42)], "#24465a", 1.0)
    a.text(14, 48, "To: Dale's Hobby Hole", "type", 4.2, INK, "l")
    a.text(196, 48, "31 May 2026", "type", 4.2, INK, "r")
    a.rect(14, 62, 182, 9, "#24465a")
    for x, s, al in ((18, "QTY", "l"), (46, "DESCRIPTION", "l"), (192, "POUNDS", "r")):
        a.text(x, 64.4, s, "barlow", 4.2, PA, al)
    for i, (q, d, v) in enumerate((("4,000", "AA cells, zinc", "360.00"), ("288", "D cells, heavyish duty", "129.60"), ("40", "9 V blocks", "44.00"), ("1", "Pallet, not returned", "18.00"), ("1", "Pallet, returned burnt", "18.00"), ("1", "Forklift driver, cup of tea, refused", "0.00"))):
        y = 76 + i * 11
        a.text(18, y, q, "type", 4.2, INK, "l")
        a.text(46, y, d, "type", 4.2, INK, "l", w=116)
        a.text(192, y, v, "type", 4.2, INK, "r")
        a.line([(14, y + 7.6), (196, y + 7.6)], "#8b9a94", 0.25)
    a.text(150, 148, "TOTAL", "barlow", 5.6, INK, "r")
    a.text(192, 148, "569.60", "typeb", 5.2, INK, "r")
    a.line([(120, 157), (196, 157)], INK, 0.6)
    a.para(14, 172, 180, "Terms: 30 days. We make this day 212.", "type", 4.2, INK, 1.7)
    a.para(14, 184, 180, "May we ask what a shop of your size does with four thousand batteries?", "type", 4.2, INK, 1.7)
    b = Art(96, 26, 5, None)
    b.rect(1.5, 1.5, 93, 23, None, 2, "#a3231c", 1.6)
    b.text(48, 6.6, "OVERDUE", "stardos", 13, "#a3231c", w=84)
    al = arr(b.done())[..., 3]
    m = b.done()
    m.putalpha(img(al * (0.45 + 0.55 * cloud(al.shape[0], al.shape[1], 14, 3, 4))))
    a.paste(m, 24, 222, 110, 30, ang=9)
    a.text(150, 262, "uses them", "hand", 8.0, PEN, ang=-4)
    a.save("invoice_batteries", dict(seed=532, fade=0.05, yellow=0.20, dirt=0.30, edge=0.45, folds=[("y", 0.5)], scuffs=0.0))


def envelopes():
    a = Art(220, 110, 5, "#a58a5c")
    a.rect(22, 48, 92, 34, "#c9c2ae", 3)
    a.text(28, 53, "Mr D. Pritchard", "type", 3.6, "#4a463e", "l")
    a.text(28, 60, "Dale's Hobby Hole", "type", 3.6, "#4a463e", "l")
    a.text(14, 12, "THIS IS NOT A CIRCULAR", "barlow", 7.2, "#93261a", "l", track=0.4)
    a.text(14, 24, "IT WAS NOT A CIRCULAR LAST TIME", "barlow", 4.4, "#93261a", "l", track=0.3)
    a.text(158, 60, "KEEP", "hand", 9.0, PEN, ang=-4)
    a.text(162, 74, "(OUT OF SIGHT)", "hand", 6.0, PEN, ang=-4)
    a.rect(176, 10, 34, 20, None, 0, "#5a4a30", 0.5)
    a.text(193, 13.5, "POSTAGE", "barlow", 3.6, "#5a4a30")
    a.text(193, 21, "PAID", "barlow", 3.6, "#5a4a30")
    a.save("envelope_brown", dict(seed=540, fade=0.04, yellow=0.1, dirt=0.35, edge=0.6, scuffs=0.0))
    a = Art(220, 110, 5, "#c9bfa4")
    a.text(30, 48, "Mr D. Pritchard", "type", 4.2, INK, "l")
    a.text(30, 56, "Dale's Hobby Hole", "type", 4.2, INK, "l")
    a.text(30, 64, "Moorside", "type", 4.2, INK, "l")
    a.text(14, 10, "PYKE, HARGREAVE & PYKE", "oldb", 3.4, INK, "l")
    a.line([(26, 72), (112, 44)], PEN, 1.3)
    a.text(152, 74, "NOT KNOWN HERE.", "hand", 7.4, PEN, ang=3, w=100)
    a.text(158, 88, "D. PRITCHARD", "hand", 7.4, PEN, ang=3, w=84)
    a.rect(188, 9, 22, 27, "#7a4a3a")
    a.rect(190, 11, 18, 23, "#a87460")
    a.text(199, 18, "1st", "oldb", 6, "#e0d3b8")
    for i in range(5):
        a.line([(150 + (i % 2), 14 + i * 4), (204, 12 + i * 4)], "#33302a", 0.6, a=0.7)
    a.save("envelope_white", dict(seed=541, fade=0.04, yellow=0.2, dirt=0.35, edge=0.5, scuffs=0.0))


LABELS = (("label_shelf", "NOT A SHELF", 84, 18, 8.4), ("label_hot", "HOT", 46, 19, 10.0), ("label_live", "LIVE. ASK DALE", 96, 18, 7.8), ("label_spare", "SPARE (BROKEN)", 104, 18, 8.0),
          ("label_pat", "PAT'S. ASK PAT", 92, 18, 7.8), ("label_wet", "WET SINCE MAY", 94, 18, 8.0), ("label_load", "BEARS LOAD", 78, 18, 8.4), ("label_fuse", "WHO TOUCHED THIS", 118, 18, 7.8))


def labels():
    for i, (n, s, w, h, z) in enumerate(LABELS):
        a = Art(w, h, 8, "#cdb789")
        a.text(w / 2 + (i % 3 - 1), (h - z) / 2, s, "hand", z, PEN, w=w - 9, ang=(0.8, -0.9, 0.5)[i % 3])
        a.save(n, dict(seed=550 + i, fade=0.05, yellow=0.2, dirt=0.4, edge=0.7, scuffs=0.0))
    for i, (n, s, c) in enumerate((("price_a", "£4.50", "#d8662a"), ("price_b", "75p", "#d8b02a"), ("price_c", "ASK", "#d8662a"))):
        a = Art(38, 24, 10, c)
        a.text(19, 2.6, "DALE'S HOBBY HOLE", "barlow", 2.5, INK, w=33)
        a.text(19, 8.2, s, "hand", 10.5, PEN, ang=1.5 - i, w=33)
        a.save(n, dict(seed=560 + i, fade=0.18, yellow=0.1, dirt=0.35, edge=0.5, scuffs=0.0))


ALL = dict(race=race, desert=desert, kaput=kaput, honours=honours, bingo=bingo, battery=battery, lean=lean, cat=cat, rules=rules, gazette=gazette, letter=letter, bill=bill, invoice=invoice, envelopes=envelopes, labels=labels)
if __name__ == "__main__":
    for q in sys.argv[1:] or ALL:
        ALL[q]()
        print("painted", q, flush=True)
    del GR, os
