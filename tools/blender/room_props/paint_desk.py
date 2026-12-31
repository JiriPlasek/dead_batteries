"""Printed and written matter for Dale's counter: ledger, jar, radio, monitor, fan. paint_desk.py [name ...]"""
import sys

from paintkit import *          # noqa: F401,F403
from paintkit import Art, arr, blend, cloud, img, math, np, ss
from paint_boxes import shadow, tape

INK, PA, GR, AM, RD = "#1b1a18", "#e8dfc8", "#8fb92a", "#f2b632", "#c8371a"
BLUE, PENCIL = "#22386e", "#5d5850"

OWED_ME = (("12 Nov", "Ron", "door, shop, 1", "140.00"), ("", "Ron", "says it was open", "-"), ("19 Nov", "Kev", "glue", "2.40"), ("", "Kev", "glue (other glue)", "2.40"), ("26 Nov", "Terry", "ladder, lent", "what ladder"),
           ("", "Pat", "cup, bowls, 1", "hers, she says"), ("3 Dec", "Denise", "nothing. Checked.", "0.00"), ("", "Fr. Mike", "chairs, lent, 20", "19 back"), ("10 Dec", "Svetlana", "paid. Wants receipt", "0.00"),
           ("", "Svetlana", "receipt, 1", "0.00"), ("17 Dec", "Marcus", "entry fee, 1998", "5.00"), ("", "Kev", "his investment", "*400.00"), ("24 Dec", "Ron", "door, shop, 1", "140.00"))
I_OWE = (("", "Electric", "", "1,204.16"), ("", "Electric, final", "", "1,204.16"), ("", "Electric, final (2)", "", "1,251.16"), ("", "Rates", "", "890.00"), ("", "Rent", "", "other book"),
         ("", "Tyres, 1:64", "", "312.00"), ("", "Cactus, small, 200", "", "96.00"), ("", "Cactus, small, 200", "", "96.00"), ("", "Sand", "", "44.00"), ("", "Batteries", "", "cash"),
         ("", "Solicitor, hers", "", "2,000.00"), ("", "Solicitor, mine", "", "2,400.00"), ("", "Flowers", "", "0.00"))


def page(name, head, rows, foot, side, seed):
    """One page of the account book, 200 x 290 mm. side: 1 = the spine is on the right."""
    a = Art(200, 290, 5, "#d6d2b2")
    y0, dy = 44.0, 11.4
    for i in range(22):
        a.line([(0, y0 + i * dy), (200, y0 + i * dy)], "#7f98a0", 0.28)
    a.line([(0, 32), (200, 32)], "#b0564a", 0.4)
    a.line([(0, 33.4), (200, 33.4)], "#b0564a", 0.4)
    cols = (12, 40, 82, 152, 192) if rows[0][2] else (12, 14, 130, 146, 192)
    for x in cols[1:] if rows[0][2] else cols[2:]:
        a.line([(x, 33.4), (x, 290)], "#b0564a", 0.32)
    a.line([(cols[3] + 27, 33.4), (cols[3] + 27, 290)], "#b0564a", 0.22)
    r = np.random.default_rng(seed)
    a.text(16, 13, head, "caveat", 8.6, BLUE, "l", ang=0.6, wght=600)
    w = a.word(head, "caveat", 8.6, BLUE, 0, 600)[3] / a.k
    a.line([(15, 25.6), (16 + w, 24.6)], BLUE, 0.45)
    a.text(184, 8, str(212 + seed), "oldb", 2.6, "#6d6a52", "r")
    H = 5.4
    y = y0 + dy
    for d, who, what, amt in rows:
        j = lambda q=0.6: r.normal() * q                                        # noqa: E731
        yy = y - H - 0.7 + j(0.25)
        if d:
            a.text(cols[0] + j(), yy, d, "caveat", H * 0.86, BLUE, "l", ang=j(0.5), wght=500)
        a.text(cols[1] + 2 + j(), yy, who, "caveat", H, BLUE, "l", ang=j(0.4), wght=500)
        if what:
            a.text(cols[2] + 2 + j(), yy, what, "caveat", H, BLUE, "l", ang=j(0.4), wght=500, w=cols[3] - cols[2] - 4)
        gone = amt.startswith("*")
        amt = amt.lstrip("*")
        num = amt[0].isdigit() and "." in amt
        x = 190 if num else cols[3] + 2
        a.text(x + j(0.4), yy, amt, "caveat", H if num else H * 0.9, BLUE if num else PENCIL, "r" if num else "l", ang=j(0.4), wght=500, w=39)
        if gone:
            a.line([(cols[1], yy + 3.4), (150, yy + 2.2), (192, yy + 3.0)], RD, 0.6)
        y += dy
    a.line([(cols[3], y + 0.6), (192, y + 0.2)], INK, 0.5)
    y += dy
    for s, amt, col in foot:
        a.text(cols[2] + 2 if rows[0][2] else 40, y - H - 1, s, "caveat", H, col, "l", ang=r.normal() * 0.5, wght=600)
        if amt:
            a.text(190, y - H - 1, amt, "caveat", H * 1.05, col, "r", ang=r.normal() * 0.5, wght=600)
        y += dy
    a.line([(cols[3], y - dy + 1.6), (192, y - dy + 1.2)], INK, 0.4)
    a.line([(cols[3], y - dy + 2.8), (192, y - dy + 2.4)], INK, 0.4)

    def spine(c):
        x = np.linspace(0, 1, c.shape[1])[None, :, None]
        k = (x if side > 0 else 1 - x) ** 18
        return c * (1 - 0.5 * k)
    a.tint(spine)
    a.save(name, dict(seed=300 + seed, fade=0.05, yellow=0.35, dirt=0.35, edge=0.5, scuffs=0.0, rings=((0.70, 0.86, 0.17),) if side < 0 else ()))


def ledger():
    page("ledger_l", "Owed to me", OWED_ME, (("Total", "289.80", RD), ("of which doors", "280.00", PENCIL)), 1, 0)
    page("ledger_r", "Owed by me", I_OWE, (("Total", "", RD), ("do on Friday", "", PENCIL)), -1, 1)
    a = Art(60, 90, 6, "#ad9f7a")                                               # label on the cover
    a.rect(3, 3, 54, 84, None, 0, INK, 0.5)
    a.text(30, 14, "CASH BOOK", "oldb", 5.0, INK)
    a.text(30, 28, "No. 7", "oldb", 4.0, INK)
    a.line([(9, 48), (51, 48)], INK, 0.3)
    a.text(30, 39, "D. Pritchard", "caveat", 6.0, BLUE, wght=600)
    a.save("ledger_label", dict(seed=302, yellow=0.4, dirt=0.4, scuffs=0.0))


def jar():
    a = Art(120, 46, 8, None)
    tape(a, 60, 14, "FOR THE|DIVORCE", 100, 26, -2.0, 8.0)
    a.save("jar_tape")
    a = Art(110, 40, 8, "#cdb789")
    a.text(55, 5.0, "FOR THE", "hand", 10.0, INK, ang=1.2)
    a.text(55, 21.5, "DIVORCE", "hand", 12.0, INK, ang=-0.8)
    a.save("jar_label", dict(seed=310, fade=0.05, yellow=0.2, dirt=0.35, edge=0.7, scuffs=0.0))
    a = Art(60, 15, 8, "#cdb789")
    a.text(30, 3.6, "\u00a311.40 OF \u00a34,400", "hand", 5.2, INK, w=54, ang=0.8)
    a.save("jar_label_2", dict(seed=311, fade=0.05, yellow=0.2, dirt=0.35, edge=0.7, scuffs=0.0))


def radio():
    a = Art(176, 44, 8, "#15130f")                                              # tuning scale, brown glass with cream print
    c = "#cfb98a"
    a.text(6, 4.0, "MURMUR", "yest", 5.6, c, "l")
    a.text(170, 5.0, "TWELVE TRANSISTORS", "barlow", 2.4, c, "r", track=0.5)
    a.line([(6, 27), (170, 27)], c, 0.35)
    for i in range(83):
        a.line([(6 + i * 2, 27), (6 + i * 2, 27 - (3.4 if i % 5 == 0 else 1.6))], c, 0.24)
    for i, s in enumerate(("150", "175", "200", "250", "300", "400", "500", "600", "800")):
        a.text(8 + i * 20, 17.4, s, "barlow", 2.5, c)
    for x, s in ((16, "COAST"), (41, "NORTH"), (68, "NORTH (OTHER)"), (98, "MUSIC"), (120, "TALK"), (140, "MORE TALK"), (162, "FOREIGN")):
        a.text(x, 31, s, "barlow", 2.5, AM if s in ("MUSIC",) else c)
        a.oval(x, 27, 0.7, fill=c)
    a.text(88, 38, "LONG  MEDIUM  SHORT  NONE", "barlow", 1.9, "#8d7c5a", track=0.5)
    a.save("radio_dial", dict(seed=320, fade=0.03, yellow=0.1, dirt=0.25, edge=0.2, scuffs=0.0))


def monitor():
    a = Art(70, 9, 10, "#0f0f0f")
    a.text(3, 2.6, "VIGIL", "racing", 4.0, "#b8b2a4", "l", track=0.4)
    a.text(67, 3.4, "SURVEILLANCE  9 INCH", "barlow", 2.2, "#8d887c", "r", track=0.2)
    a.save("vigil", dict(seed=330, dirt=0.25, scuffs=0.0))
    a = Art(74, 15, 9, "#cdb789")
    a.text(37, 3.4, "NOT A TELLY", "hand", 7.4, INK, w=68, ang=-0.7)
    a.save("tape_telly", dict(seed=331, fade=0.05, yellow=0.2, dirt=0.4, edge=0.7, scuffs=0.0))


def fan():
    a = Art(40, 40, 12, "#7a1c12")
    a.oval(20, 20, 19.2, fill="#7a1c12", line="#c9b27a", lw=1.0)
    a.text(20, 11.6, "NORTHERLY", "oldb", 4.0, "#d8c48e", w=33)
    a.line([(7, 18.4), (33, 18.4)], "#c9b27a", 0.4)
    a.text(20, 21.0, "TABLE FAN", "barlow", 2.6, "#d8c48e", track=0.3)
    a.text(20, 26.6, "No. 9", "barlow", 2.6, "#d8c48e", track=0.3)
    a.save("fan_badge", dict(seed=340, dirt=0.3, scuffs=0.0))
    a = Art(76, 20, 9, "#b7a678")                                               # switch plate
    for i, s in enumerate(("0", "1", "2", "3")):
        a.text(11 + i * 18, 2.6, s, "barlow", 4.4, INK)
    a.save("fan_switch", dict(seed=341, yellow=0.2, dirt=0.4, scuffs=0.0))
    a = Art(30, 9, 9, "#cdb789")
    a.text(15, 1.9, "NOT 3", "hand", 5.0, INK, w=26, ang=1.0)
    a.save("tape_not3", dict(seed=342, fade=0.05, yellow=0.2, dirt=0.4, edge=0.7, scuffs=0.0))


ALL = dict(ledger=ledger, jar=jar, radio=radio, monitor=monitor, fan=fan)
if __name__ == "__main__":
    for q in sys.argv[1:] or ALL:
        ALL[q]()
        print("painted", q)
    del shadow, arr, blend, cloud, img, math, ss
