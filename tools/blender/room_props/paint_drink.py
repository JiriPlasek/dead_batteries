"""Labels, tins, packets and a cold pizza for group 1. Run with the venv python; pictures go to .cache/room/art."""
import sys

from paintkit import *       # noqa: F401,F403
from paintkit import Art, aged, arr, blend, cloud, img, ss, star, sheet

GREEN, GOLD, CREAM, INK = "#1e3324", "#c39a4b", "#e6dabb", "#1b1a18"


def armchair(a, cx, cy, s, ink, seat=None):
    """An empty chair, seen from the front. s = its width."""
    u = s / 100.0
    P = lambda x, y: (cx + x * u, cy + y * u)       # noqa: E731
    lw = 2.2 * u
    fill = seat
    a.rect(*P(-34, -52), 68 * u, 66 * u, fill, 14 * u, ink, lw)                         # back
    for i in range(3):
        for j in range(2):
            a.oval(*P(-18 + 18 * i, -34 + 18 * j), 1.7 * u, fill=ink)
            for t in (-1, 1):
                a.line([P(-18 + 18 * i, -34 + 18 * j), P(-18 + 18 * i + 5 * t, -28 + 18 * j)], ink, 0.8 * u)
    a.rect(*P(-30, 6), 60 * u, 14 * u, fill, 5 * u, ink, lw)                            # cushion
    for x in (-50, 32):                                                                  # arms
        a.rect(*P(x, -12), 18 * u, 46 * u, fill, 8 * u, ink, lw)
        for i in range(5):
            a.line([P(x + 5 + i * 2, 4), P(x + 5 + i * 2, 28 - i * 2)], ink, 0.7 * u)
    a.rect(*P(-33, 20), 66 * u, 14 * u, fill, 2 * u, ink, lw)
    for i in range(12):
        a.line([P(-30 + i * 5.4, 23), P(-30 + i * 5.4, 32)], ink, 0.6 * u)
    for x in (-42, 38):
        a.poly([P(x, 34), P(x + 5, 34), P(x + 3.5, 44), P(x + 1.0, 44)], ink)
    a.line([P(-62, 45), P(62, 45)], ink, 1.2 * u)
    for i in range(9):
        a.line([P(-54 + i * 13, 48 + (i % 3) * 2), P(-46 + i * 13, 48 + (i % 3) * 2)], ink, 0.8 * u)


def beer_label():
    a = Art(84, 62, 14, GREEN)
    a.rect(1.6, 1.6, 80.8, 58.8, None, 2.6, GOLD, 0.7)
    a.rect(2.9, 2.9, 78.2, 56.2, None, 1.8, GOLD, 0.25)
    a.oval(42, 27.5, 22.5, 23.2, CREAM, GOLD, 0.9)
    a.oval(42, 27.5, 20.9, 21.6, None, INK, 0.25)
    armchair(a, 42, 22.4, 17.5, INK, "#c9b88f")
    a.arc(42, 27.5, 18.3, "BREWED IN THE SAME TANK SINCE 1974", "barlow", 1.5, INK, 90, 0.2)
    a.poly([(4.5, 33), (79.5, 33), (76.6, 40.4), (79.5, 47.8), (4.5, 47.8), (7.4, 40.4)], "#7c1f1a")
    a.line([(5.8, 34.0), (78.2, 34.0)], GOLD, 0.35)
    a.line([(5.8, 46.8), (78.2, 46.8)], GOLD, 0.35)
    a.text(42.35, 36.55, "OLD REGRET", "bevan", 8.2, "#1c0a08", w=66)
    a.text(42, 36.1, "OLD REGRET", "bevan", 8.2, CREAM, w=66)
    a.text(42, 50.3, "BEST BITTER", "oswald", 3.0, GOLD, track=1.1, wght=600)
    a.text(42, 55.2, "NOTHING HAS BEEN CHANGED, INCLUDING THE WATER", "barlow", 1.35, CREAM, track=0.12)
    a.text(11.5, 9, "4.1%", "oswald", 3.4, GOLD, wght=600)
    a.text(11.5, 14.2, "VOL.", "oswald", 1.7, GOLD, wght=600, track=0.3)
    a.text(72.5, 9, "330", "oswald", 3.4, GOLD, wght=600)
    a.text(72.5, 14.2, "ML", "oswald", 1.7, GOLD, wght=600, track=0.3)
    a.save("beer_label", dict(seed=3, fade=0.10, yellow=0.30, dirt=0.35, edge=0.55, rings=[(66, 50, 21)], scuffs=0.35))
    b = Art(52, 40, 14, CREAM)
    b.rect(1.2, 1.2, 49.6, 37.6, None, 1.5, GREEN, 0.5)
    b.text(26, 3.6, "OLD REGRET BREWERY CO.", "oswald", 2.0, GREEN, wght=600, track=0.2)
    b.para(3.6, 8.0, 45, "Ingredients: water, malted barley, hops, habit. Contains gluten. Best served at the temperature of the room, whatever that is.", "barlow", 1.45, INK)
    b.para(3.6, 20.2, 45, "Drinkers are asked not to write to the brewery.", "barlow", 1.45, INK)
    r = np.random.default_rng(4)
    x = 4.0
    while x < 26:
        w = r.choice([0.25, 0.4, 0.6])
        b.rect(x, 26, w, 8.0, INK)
        x += w + r.choice([0.25, 0.4])
    b.text(15, 35.0, "5 011974 000019", "type", 1.3, INK)
    b.oval(39, 30.5, 5.6, line=INK, lw=0.35)
    b.text(39, 28.2, "10p", "bevan", 2.4, INK)
    b.text(39, 32.2, "BACK, ONCE", "barlow", 1.0, INK)
    b.save("beer_back", dict(seed=5, fade=0.08, yellow=0.4, dirt=0.3, edge=0.5))
    n = Art(46, 20, 14, GREEN)
    n.rect(0, 1.3, 46, 0.5, GOLD)
    n.rect(0, 18.2, 46, 0.5, GOLD)
    n.text(23, 6.0, "OLD REGRET", "bevan", 3.4, CREAM, w=30)
    n.text(23, 12.2, "BEST BITTER", "oswald", 1.8, GOLD, wght=600, track=0.7)
    n.save("beer_neck", dict(seed=6, fade=0.1, yellow=0.2, dirt=0.3))


def hall(a, x, y, w, ink, paper):
    """A municipal building nobody has ever photographed on purpose."""
    u = w / 60.0
    a.poly([(x, y + 8 * u), (x + 60 * u, y + 8 * u), (x + 60 * u, y + 10.5 * u), (x, y + 10.5 * u)], ink)
    a.rect(x + 3 * u, y + 10.5 * u, 54 * u, 13 * u, ink)
    for i in range(9):
        a.rect(x + (5.2 + i * 5.6) * u, y + 12.6 * u, 3.6 * u, 9.0 * u, paper)
        a.rect(x + (6.8 + i * 5.6) * u, y + 12.6 * u, 0.5 * u, 9.0 * u, ink)
    a.rect(x + 1 * u, y + 23.5 * u, 58 * u, 2.0 * u, ink)
    a.rect(x - 2 * u, y + 26.4 * u, 64 * u, 0.9 * u, ink)
    a.rect(x + 40 * u, y - 7 * u, 0.7 * u, 15 * u, ink)
    a.poly([(x + 40.7 * u, y - 7 * u), (x + 48 * u, y - 5.4 * u), (x + 40.7 * u, y - 3.4 * u)], ink)


def stadthalle():
    BL, SI, RE = "#1b2f57", "#c9c6ba", "#a3261d"
    a = Art(84, 58, 14, SI)
    a.rect(0, 0, 84, 5.4, BL)
    a.rect(0, 52.6, 84, 5.4, BL)
    a.rect(0, 5.9, 84, 0.5, "#b08f45")
    a.rect(0, 51.6, 84, 0.5, "#b08f45")
    hall(a, 24, 15.0, 36, BL, SI)
    a.text(42, 33.6, "STADTHALLE", "anton", 8.0, BL, w=74, track=0.4)
    a.text(42, 44.6, "PREMIUM PILS", "oswald", 2.6, RE, wght=600, track=1.2)
    a.text(42, 48.8, "GENUINE CONTINENTAL STYLE. BREWED NEAR THE RING ROAD.", "barlow", 1.2, BL, track=0.1)
    a.text(42, 1.7, "330 ML   4.8% VOL.   SERVE COLD, IF YOU HAVE A FRIDGE", "barlow", 1.6, SI, track=0.25)
    a.save("pils_label", dict(seed=13, fade=0.08, yellow=0.25, dirt=0.35, edge=0.5, scuffs=0.35))
    # the tin: 440 ml, 207 mm round, two fronts
    t = Art(207.3, 140, 6, "#b9b7ad")
    for i in range(2):
        x = 51.8 + i * 103.65
        t.poly([(x - 48, 0), (x + 48, 0), (x + 40, 28), (x + 40, 112), (x + 48, 140), (x - 48, 140), (x - 40, 112), (x - 40, 28)], "#e4dfcf")
        t.rect(x - 43, 58, 86, 27, BL)
        t.rect(x - 43, 55.8, 86, 1.0, "#b08f45")
        t.rect(x - 43, 86.2, 86, 1.0, "#b08f45")
        hall(t, x - 26, 27, 52, BL, "#e4dfcf")
        t.text(x, 63.5, "STADTHALLE", "anton", 14.5, "#e8e2d0", w=78, track=0.5)
        t.text(x, 91, "PREMIUM PILS", "oswald", 5.4, RE, wght=600, track=1.6)
        t.text(x, 101, "GENUINE CONTINENTAL STYLE", "barlow", 3.0, BL, track=0.3)
        t.text(x, 106, "BREWED NEAR THE RING ROAD", "barlow", 3.0, BL, track=0.3)
        t.text(x, 118, "440 ML", "oswald", 4.2, BL, wght=600)
        t.text(x, 9, "4.8% VOL.", "oswald", 4.2, BL, wght=600)
        t.rect(x + 49.3, 0, 5.2, 140, BL)
        t.text(x + 51.9, 68, "PLEASE CRUSH THIS TIN RESPONSIBLY", "barlow", 2.4, "#d8d2c0", ang=90, track=0.4)
    t.save("tin_pils", dict(seed=14, fade=0.05, yellow=0.12, dirt=0.25, edge=0.0, scuffs=0.35))


def deputy():
    BK, RD, CR = "#17130f", "#8e1d14", "#dfcfa4"
    t = Art(207.3, 140, 6, BK)
    for i in range(2):
        x = 51.8 + i * 103.65
        t.rect(x - 51.8, 0, 103.65, 9, RD)
        t.rect(x - 51.8, 131, 103.65, 9, RD)
        t.rect(x - 51.8, 10.3, 103.65, 0.9, CR)
        t.rect(x - 51.8, 128.8, 103.65, 0.9, CR)
        t.poly(star(x, 44, 27, 18, 0.88), CR)
        t.oval(x, 44, 21.5, fill=RD)
        t.oval(x, 44, 19.6, line=CR, lw=0.7)
        t.poly([(x - 4.5, 29.5), (x + 4.5, 29.5), (x + 3, 35), (x - 3, 35)], CR)                          # a necktie
        t.poly([(x - 3, 35.7), (x + 3, 35.7), (x + 6.5, 54), (x, 60), (x - 6.5, 54)], CR)
        for j in range(4):
            t.line([(x - 4.2 - j * 0.4, 42 + j * 4), (x + 3.6 + j * 0.6, 39.5 + j * 4)], RD, 1.1)
        t.rect(x - 46, 74, 92, 22, CR)
        t.text(x, 78, "DEPUTY", "holt", 14, BK, w=84)
        t.text(x, 101, "STRONG CIDER", "oswald", 6.0, CR, wght=600, track=1.6)
        t.text(x, 112, "STANDS IN WHEN NEEDED", "barlow", 3.4, CR, track=0.5)
        t.text(x, 119.5, "7.5% VOL.   440 ML", "barlow", 3.4, "#b98f3f", track=0.4)
    t.save("tin_deputy", dict(seed=24, fade=0.05, yellow=0.12, dirt=0.25, edge=0.0, scuffs=0.4))


def overtime():
    BK, AM, WH = "#161616", "#e2a21f", "#dcd8c8"
    t = Art(166.5, 126, 6, WH)
    for i in range(2):
        x = 41.6 + i * 83.25
        t.rect(x - 41.7, 0, 83.4, 62, BK)
        t.poly([(x - 41.7, 62), (x + 41.7, 62), (x + 41.7, 70), (x - 41.7, 78)], BK)
        t.oval(x, 36, 23, fill=AM)
        t.oval(x, 36, 20, fill=BK)
        for h in range(12):
            q = math.radians(h * 30)
            r0 = 15.5 if h % 3 else 13.5
            t.line([(x + r0 * math.sin(q), 36 - r0 * math.cos(q)), (x + 18 * math.sin(q), 36 - 18 * math.cos(q))], AM, 1.3 if h % 3 == 0 else 0.7)
        t.line([(x, 36), (x, 23)], WH, 1.6)
        t.line([(x, 36), (x - 3.6, 45.5)], WH, 2.2)
        t.oval(x, 36, 1.8, fill=WH)
        t.text(x, 82, "OVERTIME", "gothic", 17, BK, w=68, track=0.3)
        t.text(x, 103.5, "SUGAR. CAFFEINE. TAURINE.", "barlow", 3.3, BK, track=0.3)
        t.text(x, 110, "NOT A SUBSTITUTE FOR SLEEP OR PAY", "barlow", 2.7, "#8a1f16", track=0.2)
        t.text(x, 117.5, "250 ML", "oswald", 3.2, BK, wght=600)
    t.save("tin_overtime", dict(seed=34, fade=0.04, yellow=0.15, dirt=0.25, edge=0.0, scuffs=0.35))


def cigarettes():
    """The packet laid flat: front, side, back, side (55, 23, 55, 23 mm by 88), then the top."""
    DR, LT, YE, BK = "#4b4a35", "#c9c4ab", "#d9b21f", "#141210"
    a = Art(156, 112, 12, DR)

    def warn(x, w, big, small, y=3.2, h=50):
        a.rect(x + 2.4, y, w - 4.8, h, YE)
        a.rect(x + 3.4, y + 1.0, w - 6.8, h - 2.0, BK)
        yy = y + 4.2
        for s in big:
            a.text(x + w / 2, yy, s, "anton", 7.4, "#efe9d8", w=w - 10)
            yy += 10.2
        a.line([(x + 6, yy), (x + w - 6, yy)], YE, 0.4)
        a.para(x + 6, yy + 2.6, w - 12, small, "barlow", 2.9, "#efe9d8", 1.5)
    warn(0, 55, ["YOU HAVE", "BEEN TOLD"], "Repeatedly, and by people who meant well.")
    warn(78, 55, ["STOP", "AT ANY TIME"], "Your health will improve. We cannot speak for the rest.")
    for x in (0, 78):
        a.text(x + 27.5, 64, "Chaplain", "barlow", 5.4, LT)
        a.text(x + 27.5, 72.5, "King Size", "barlow", 3.0, LT)
        a.text(x + 27.5, 80.5, "20 cigarettes", "barlow", 2.6, LT)
    for x in (55, 133):
        a.text(x + 11.5, 64, "Chaplain King Size", "barlow", 3.2, LT, ang=90)
        a.rect(x + 3.5, 3.2, 16, 30, "#e7dfc9")
        a.rect(x + 3.9, 3.6, 15.2, 29.2, None, 0, BK, 0.3)
        a.text(x + 11.5, 17, "Contains tobacco, mostly.", "barlow", 2.1, BK, ang=90)
    a.rect(0, 88, 156, 24, DR)
    a.text(27.5, 97, "Chaplain King Size", "barlow", 3.4, LT)
    a.save("cigarettes", dict(seed=44, fade=0.03, yellow=0.12, dirt=0.25, edge=0.2, scuffs=0.25))


def whisky():
    PA, BR, RD, GO = "#ddcfa8", "#2a170d", "#7a1712", "#a47a2c"
    a = Art(84, 92, 12, PA)
    a.rect(2, 2, 80, 88, None, 0.6, BR, 0.5)
    a.rect(3.4, 3.4, 77.2, 85.2, None, 0.4, GO, 0.9)
    a.text(42, 8.6, "FINEST QUALITY WE CAN DO", "oldb", 2.2, BR, track=0.5)
    for i, (dx, h) in enumerate(((-30, 9), (-21, 14), (-11, 20), (0, 15), (10, 23), (21, 16), (30, 8))):      # hills
        a.poly([(42 + dx - 13, 40), (42 + dx - 4, 40 - h * 0.8), (42 + dx, 40 - h), (42 + dx + 5, 40 - h * 0.66), (42 + dx + 14, 40)], "#8b7a52" if i % 2 else "#a08e62")
        for j in range(7):
            a.line([(42 + dx - 1 + j * 1.6, 40 - h * (0.92 - j * 0.12)), (42 + dx - 5 + j * 1.9, 40.0 - 0.5 * j)], BR, 0.18)
    a.rect(8, 40, 68, 3.0, "#8b7a52")
    a.rect(52, 33.2, 9.0, 6.8, PA, 0, BR, 0.35)                                                   # the distillery, or a garage
    a.poly([(51, 33.4), (62, 33.4), (56.5, 29.6)], BR)
    a.rect(54.4, 36, 4.2, 4.0, BR)
    a.text(42, 46.6, "Glenthrift", "yest", 12.0, RD, w=70)
    a.line([(12, 63.4), (72, 63.4)], GO, 0.5)
    a.text(42, 65.8, "BLENDED SCOTCH WHISKY", "oldb", 3.6, BR, track=0.4, w=70)
    a.text(42, 72.6, "Matured for three years, as required by law", "old", 2.3, BR)
    a.line([(12, 78.0), (72, 78.0)], GO, 0.5)
    a.text(12, 81.0, "70 cl", "oldb", 2.6, BR, "l")
    a.text(72, 81.0, "40% vol.", "oldb", 2.6, BR, "r")
    a.text(42, 81.3, "No. 4 of many", "old", 2.1, BR)
    a.save("whisky", dict(seed=54, fade=0.08, yellow=0.35, dirt=0.3, edge=0.6, rings=[(20, 80, 26)], scuffs=0.25))


def mugs():
    a = Art(258, 82, 7, "#d9ceb4")                     # trade mug
    for i in range(2):
        x = 64.5 + i * 129
        a.oval(x - 26, 39, 21.5, fill="#86a62a", line=INK, lw=1.4)
        a.text(x - 26, 30.5, "KAPUT", "anton", 11.5, INK, w=34)
        a.text(x - 26, 45.6, "FINE TOYS", "anton", 4.0, INK, w=24)
        a.text(x + 2, 26, "IT WORKED", "anton", 8.0, "#9c2416", "l")
        a.text(x + 2, 37, "WHEN WE", "anton", 8.0, "#9c2416", "l")
        a.text(x + 2, 48, "SENT IT", "anton", 8.0, "#9c2416", "l")
        a.text(x, 65, "TRADE COUNTER, 1991", "barlow", 4.0, INK, track=0.5)
    a.save("mug_kaput", dict(seed=61, fade=0.05, yellow=0.2, dirt=0.2, edge=0.0, scuffs=0.5))
    a = Art(258, 82, 7, "#e2dcc9")                     # bowls club
    G = "#23452f"
    a.rect(0, 5, 258, 1.4, G)
    a.rect(0, 76, 258, 1.4, G)
    for i in range(2):
        x = 64.5 + i * 129
        a.arc(x, 41, 27, "MOORSIDE LADIES' BOWLS CLUB", "oldb", 4.4, G, 90, 0.3)
        for bx, r, c in ((-9, 8.5, "#1a1a1a"), (7, 9.5, "#3a1410"), (0.5, 3.4, "#efe8d4")):
            by = 55 - r
            a.oval(x + bx, by, r, fill=c, line=INK, lw=0.4)
            a.oval(x + bx - r * 0.3, by - r * 0.35, r * 0.18, fill="#d8d0bc")
        a.line([(x - 26, 55.4), (x + 26, 55.4)], G, 0.9)
        a.text(x, 58.8, "RUNNERS-UP 1998", "oldb", 4.2, G, track=0.3)
        a.text(x, 66.5, "(DISPUTED)", "oldb", 3.4, "#8a1f16", track=0.4)
    a.save("mug_bowls", dict(seed=62, fade=0.06, yellow=0.2, dirt=0.2, edge=0.0, scuffs=0.45))
    a = Art(64, 24, 10, "#cdb789")                     # masking tape
    a.text(32, 7.6, "NOT YOURS", "hand", 7.6, "#1c1b22", w=52, ang=1.5)
    a.tint(lambda f: f * (0.93 + 0.12 * cloud(f.shape[0], f.shape[1], 60, 5, 5, 0.7, (4, 0.35)))[..., None])
    m = np.ones((240, 640), np.float32)
    r = np.random.default_rng(8)
    for s in (0, 1):
        e = np.repeat(r.random(60), 4)[:240] * 9
        for y in range(240):
            if s:
                m[y, 640 - int(e[y]) - 1:] = 0
            else:
                m[y, :int(e[y]) + 1] = 0
    a.cut(img(m))
    a.save("tape_not_yours", dict(seed=63, fade=0.0, yellow=0.2, dirt=0.3, edge=0.4, scuffs=0.1))


def pizza():
    """A whole one, 300 mm across, that went cold some hours ago."""
    px, S = 3.4, 1020
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    x, y = (x - S / 2) / px, (y - S / 2) / px
    r, an = np.hypot(x, y), np.arctan2(y, x)
    n1, n2, n3 = cloud(S, S, 90, 1, 5), cloud(S, S, 34, 2, 5, 0.62), cloud(S, S, 9, 3, 4, 0.7)
    w = 2.6 * np.sin(an * 5 + 1) + 1.8 * np.sin(an * 9) + 3.0 * (n1 - 0.5)
    base = np.array((0.80, 0.60, 0.33), np.float32)
    a = np.ones((S, S, 3), np.float32) * base
    a *= (0.80 + 0.35 * n3)[..., None]
    crust = ss(126, 131, r + w)
    a = blend(a, "#8a4a1c", crust * ss(0.35, 0.8, n2) * 0.85)
    a = blend(a, "#3a1c0d", crust * ss(0.66, 0.92, n2 * 0.7 + n3 * 0.3) * 0.9)
    inner = ss(130, 126, r + w)
    a = blend(a, "#8f2c12", inner)
    a = blend(a, "#6a1d0b", inner * ss(0.4, 0.9, n3))
    ch = ss(0.24, 0.40, n2 * 0.75 + n1 * 0.35) * ss(127, 119, r + w)
    a = blend(a, "#d9a23f", ch)
    a = blend(a, "#ecc877", ch * ss(0.45, 0.8, n3) * 0.8)
    a = blend(a, "#a8611d", ch * ss(0.62, 0.90, n1 * 0.4 + n2 * 0.6) * 0.8)
    a = blend(a, "#6d3a12", ch * ss(0.80, 0.98, n2 * 0.6 + n3 * 0.4) * 0.7)
    h = crust * 0.5 + inner * 0.1 + ch * (0.16 + 0.1 * n2)
    rn = np.random.default_rng(12)
    spots = [(0, 6)]
    for _ in range(4000):
        t, q = rn.random() * 2 * math.pi, 108 * math.sqrt(rn.random())
        p = (q * math.cos(t), q * math.sin(t))
        if all(math.hypot(p[0] - s[0], p[1] - s[1]) > 39 for s in spots):
            spots.append(p)
    for i, (cx, cy) in enumerate(spots):
        R = 16.5 + rn.normal() * 0.8
        q = np.hypot(x - cx, (y - cy) * (1 + rn.normal() * 0.05)) / R + 0.05 * np.sin(3 * np.arctan2(y - cy, x - cx) + i)
        m = ss(1.0, 0.95, q)
        a = blend(a, "#7a1e10", m)
        a = blend(a, "#a13a1f", m * ss(0.45, 0.75, n3) * 0.8)
        a = blend(a, "#c98a6a", m * ss(0.86, 0.97, cloud(S, S, 7, 60 + i, 2, 0.6)) * 0.7)
        a = blend(a, "#3a0f08", m * ss(0.80, 0.98, q) * 0.8)
        a = blend(a, "#d98a3a", ss(1.30, 1.02, q) * (1 - m) * inner * 0.45)
        h = h + m * (0.12 + 0.12 * q ** 4)
    lum = a.mean(-1, keepdims=True)
    a = lum + (a - lum) * 0.86
    img(a * 0.92).save(os.path.join(ART, "pizza.png"))
    img(np.clip(h, 0, 1)).save(os.path.join(ART, "pizza_h.png"))


def pizza_box():
    KR, RD, GR = "#b48c5a", "#9d2a1c", "#22492f"
    a = Art(334, 334, 3.6, KR)
    a.rect(9, 9, 316, 316, None, 4, RD, 3.2)
    a.rect(15, 15, 304, 304, None, 2, GR, 1.4)
    c = (167, 128)
    a.oval(*c, 78, fill=RD)
    a.oval(*c, 70, fill=KR)
    for i, (dx, dy) in enumerate(((-30, -28), (12, -40), (36, -4), (-8, 0), (-42, 14), (8, 38), (-22, 44))):
        a.oval(c[0] + dx, c[1] + dy, 11, fill=RD)
        a.oval(c[0] + dx - 3, c[1] + dy - 3, 2.2, fill=KR)
    t0, t1 = math.radians(12), math.radians(54)                    # one slice is already gone
    a.poly([c] + [(c[0] + 84 * math.cos(t0 + (t1 - t0) * i / 12), c[1] + 84 * math.sin(t0 + (t1 - t0) * i / 12)) for i in range(13)], KR)
    for i in range(8):
        t = math.radians(12 + 42 * i)
        a.line([c, (c[0] + 70 * math.cos(t), c[1] + 70 * math.sin(t))], KR, 1.6)
    a.text(167, 222, "PIZZA UNIT 9", "slab", 25, RD, w=270)
    a.text(167, 257, "HOT WHEN IT LEFT", "oswald", 13, GR, wght=600, track=2.4, w=270)
    a.text(167, 284, "OPPOSITE THE TYRE PLACE.  01632 960117", "barlow", 8.0, GR, track=0.8, w=270)
    a.text(167, 299, "CLOSED MONDAYS AND ONE OTHER DAY", "barlow", 6.4, GR, track=0.8, w=270)
    for i, s in enumerate(("CHEESE", "MEAT", "OTHER")):
        a.rect(24, 26 + i * 13, 8, 8, None, 0, GR, 1.0)
        a.text(36, 27 + i * 13, s, "barlow", 6, GR, "l")
    a.line([(23, 55), (27.5, 60), (35, 45)], "#1d2a55", 1.8)
    a.tint(lambda f: f * (0.97 + 0.05 * np.sin(np.arange(f.shape[0]) / a.k / 6.2 * 2 * math.pi))[:, None, None])
    a.save("pizza_box", dict(seed=71, fade=0.0, yellow=0.12, dirt=0.45, edge=0.45, scuffs=0.25, grain=0.03))
    s = Art(334, 40, 3.6, KR)
    s.text(167, 11, "PIZZA UNIT 9", "slab", 12, RD, w=200)
    s.text(167, 28.5, "THIS SIDE UP, IDEALLY", "barlow", 5.4, GR, track=0.8)
    s.save("pizza_side", dict(seed=72, fade=0.0, yellow=0.12, dirt=0.4, edge=0.4, scuffs=0.2, grain=0.03))


def crisps():
    def pack(name, col, dark, flavour, seed, note):
        a = Art(134, 190, 6, col)
        a.rect(0, 0, 134, 13, "#c9c5ba")
        a.rect(0, 177, 134, 13, "#c9c5ba")
        for i in range(34):
            a.line([(2 + i * 3.9, 1), (2 + i * 3.9, 12)], "#a8a49a", 0.5)
            a.line([(2 + i * 3.9, 178), (2 + i * 3.9, 189)], "#a8a49a", 0.5)
        a.poly([(0, 30), (134, 20), (134, 74), (0, 84)], CREAM)
        a.poly([(0, 33), (134, 23), (134, 25.4), (0, 35.4)], dark)
        a.poly([(0, 78.6), (134, 68.6), (134, 71), (0, 81)], dark)
        a.text(67, 41, "HODGE'S", "slab", 23, dark, w=118, ang=4.2)
        a.text(67, 89, flavour, "oswald", 11.5, CREAM, wght=700, w=116, track=0.6)
        a.text(67, 104, "POTATO CRISPS", "oswald", 6.0, CREAM, wght=500, track=1.4)
        r = np.random.default_rng(seed)
        for i, (x, y, s, t) in enumerate(((38, 137, 20, 14), (91, 141, 22, -20), (63, 126, 19, 40), (69, 149, 18, -6))):           # what may be inside
            e = [(x + s * math.cos(q) * (1 + 0.08 * math.sin(3 * q + i)), y + s * 0.72 * math.sin(q) * (1 + 0.10 * math.cos(2 * q + i))) for q in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
            c, sn = math.cos(math.radians(t)), math.sin(math.radians(t))
            e = [(x + (p - x) * c - (q - y) * sn, y + (p - x) * sn + (q - y) * c) for p, q in e]
            a.poly([(p + 1.6, q + 2.4) for p, q in e], dark, a=0.45)
            a.poly(e, "#d29b34")
            a.poly([(x + (p - x) * 0.86 - 1.2, y + (q - y) * 0.82 - 1.0) for p, q in e], "#e2b455")
            for j in range(9):
                p, q = x + r.normal() * s * 0.35, y + r.normal() * s * 0.22
                a.oval(p, q, 0.7 + r.random() * 1.2, fill="#a86c1f", a=0.7)
        a.text(67, 169.6, note, "barlow", 4.2, CREAM, track=0.3, w=122)
        a.oval(115, 112, 11.5, fill=CREAM)
        a.text(115, 106.5, "25 g", "oswald", 6.0, dark, wght=700)
        a.text(115, 115, "OR SO", "barlow", 3.0, dark)
        a.save(name, dict(seed=seed, fade=0.02, yellow=0.08, dirt=0.18, edge=0.0, scuffs=0.25))
    pack("crisps_onion", "#1f5a4a", "#12332b", "CHEESE & ONION", 81, "SOLD BY WEIGHT. THE REST IS AIR.")
    pack("crisps_salt", "#9b1c1f", "#4a0d10", "READY SALTED", 82, "SOLD BY WEIGHT. THE REST IS AIR.")
    b = Art(134, 190, 6, "#c9c5ba")
    b.rect(8, 20, 118, 150, "#e6e0cf")
    b.text(67, 27, "HODGE'S", "slab", 10, INK)
    b.para(14, 44, 106, "Potatoes, sunflower oil, salt, flavouring. The flavouring is not from this country and we would rather not go into it.", "barlow", 4.2, INK)
    b.text(14, 82, "TYPICAL VALUES", "barlow", 5, INK, "l")
    for i, (p, q) in enumerate((("Energy", "530 kcal"), ("Fat", "33 g"), ("Salt", "yes"), ("Protein", "6 g"), ("Potato", "some"))):
        b.line([(14, 91 + i * 8), (120, 91 + i * 8)], INK, 0.4)
        b.text(14, 93 + i * 8, p, "barlow", 4, INK, "l")
        b.text(120, 93 + i * 8, q, "barlow", 4, INK, "r")
    r = np.random.default_rng(4)
    x = 14
    while x < 66:
        w = r.choice([0.6, 1.0, 1.5])
        b.rect(x, 140, w, 22, INK)
        x += w + r.choice([0.6, 1.0])
    b.text(97, 146, "BEST BEFORE", "barlow", 4, INK)
    b.text(97, 153, "12 MAR 2019", "type", 4.6, INK)
    b.save("crisps_back", dict(seed=83, fade=0.02, yellow=0.1, dirt=0.2, edge=0.0, scuffs=0.2))


def crate():
    W = "#ddd3ba"
    a = Art(400, 270, 3, None)
    a.text(200, 122, "OLD REGRET", "bevan", 34, W, w=330)
    a.text(200, 172, "BREWERY CO.", "oswald", 16, W, wght=600, track=3.5)
    a.text(200, 212, "PROPERTY OF THE BREWERY. NOT A SEAT.", "barlow", 11, W, track=1.0, w=330)
    a.save("crate_long")
    a = Art(300, 270, 3, None)
    a.text(150, 122, "OLD REGRET", "bevan", 26, W, w=240)
    a.text(150, 163, "24", "bevan", 34, W)
    a.save("crate_short")


def mat():
    a = Art(94, 94, 9, "#e2d6b6")
    a.oval(47, 47, 43.5, fill=GREEN)
    a.oval(47, 47, 41.5, line=GOLD, lw=0.7)
    a.oval(47, 40, 21, fill="#e2d6b6")
    armchair(a, 47, 40, 27, INK, "#c9b88f")
    a.text(47, 63.0, "OLD REGRET", "bevan", 8.4, "#e2d6b6", w=66)
    a.arc(47, 47, 37.2, "HAVE ANOTHER. IT CHANGES NOTHING.", "barlow", 2.9, GOLD, 270, 0.35, inside=True)
    a.save("beer_mat", dict(seed=91, fade=0.08, yellow=0.3, dirt=0.5, edge=0.6, rings=[(40, 52, 32), (58, 38, 32)], scuffs=0.3))
    b = Art(94, 94, 9, "#cbb88e")
    for i, s in enumerate(("DALE  14.50", "KEV  22 (he says 20)", "TERRY  0.00", "PAT  owes nobody", "RON  see other mat")):
        b.text(12, 18 + i * 12.5, s, "gochi", 4.7, "#20264a", "l", w=74)
    b.line([(11, 21.0), (48, 19.6)], "#20264a", 0.7)
    b.save("beer_mat_back", dict(seed=92, fade=0.0, yellow=0.2, dirt=0.5, edge=0.6, rings=[(52, 50, 32)], scuffs=0.2))


def pub_ashtray():
    a = Art(440, 30, 5, "#20362a")
    a.rect(0, 2.0, 440, 1.0, GOLD)
    a.rect(0, 27.0, 440, 1.0, GOLD)
    for i in range(3):
        x = 73 + i * 146.6
        a.text(x, 7.2, "OLD REGRET", "bevan", 11, CREAM, w=96)
        a.text(x, 21.5, "BEST BITTER", "oswald", 3.0, GOLD, wght=600, track=1.4)
    a.save("ashtray_band", dict(seed=95, fade=0.05, yellow=0.15, dirt=0.4, edge=0.0, scuffs=0.5))


ALL = dict(beer=beer_label, pils=stadthalle, deputy=deputy, overtime=overtime, cig=cigarettes, whisky=whisky, mugs=mugs, pizza=pizza, pbox=pizza_box, crisps=crisps,
           crate=crate, mat=mat, tray=pub_ashtray)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
        print("painted", n, flush=True)
    sheet(["beer_label", "beer_back", "beer_neck", "pils_label", "tin_pils", "tin_deputy", "tin_overtime", "cigarettes", "whisky", "mug_kaput", "mug_bowls", "tape_not_yours",
           "pizza", "pizza_box", "crisps_onion", "crisps_salt", "crisps_back", "beer_mat", "beer_mat_back", "ashtray_band"], os.path.join(ART, "..", "sheet_drink.png"), 5, 480)
