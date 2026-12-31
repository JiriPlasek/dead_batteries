"""Front, back and plates of the amplifier, the microphone and the till. paint_pa.py [amp mic till]"""
import sys

from paintkit import *          # noqa: F401,F403
from paintkit import Art, math, np
from paint_boxes import tape
from paint_pa_numbers import FUSES, MAINS, MICS, PLATE, SELECT, STRIP, TERMS

INK, PA, GR, AM, RD = "#1b1a18", "#e8dfc8", "#8fb92a", "#f2b632", "#b3301a"
CR = "#cfc09a"                  # what used to be white paint
KNOBS = (("CALLER", 40), ("STAGE", 100), ("BAR", 160), ("GRAM", 220), ("BASS", 296), ("TREBLE", 356), ("ALL", 430))      # x of the knobs on the front, mm from the left


def amp_front():
    a = Art(484, 199, 5, "#8f8566")
    a.rect(0, 118, 484, 81, "#25291f")
    a.rect(0, 116.4, 484, 1.6, CR)
    a.text(20, 16, "BELLOW", "bevan", 21, INK, "l", track=1.0)
    a.text(21, 44, "PUBLIC ADDRESS AMPLIFIER", "barlow", 5.6, INK, "l", track=0.7)
    a.text(21, 54, "TYPE PA 60/4    60 WATTS INTO ANYTHING", "barlow", 4.2, "#3b3526", "l", track=0.4)
    a.rect(196, 14, 100, 60, "#25291f", 3)                                       # window of the meter, the meter itself is a part
    for i, s in enumerate(("HALL", "BAR", "GENTS", "CAR PARK")):                 # lines
        x = 330 + i * 38
        a.text(x, 17, s, "barlow", 4.4, INK, w=33)
        a.oval(x, 40, 9.5, line=INK, lw=0.6)
        a.text(x, 53, "ON", "barlow", 3.0, INK)
    a.text(387, 64, "LOUDSPEAKER LINES", "barlow", 3.4, "#3b3526", track=0.8)
    a.line([(314, 65.6), (346, 65.6)], "#3b3526", 0.4)
    a.line([(428, 65.6), (460, 65.6)], "#3b3526", 0.4)
    a.text(21, 88, "MAINS", "barlow", 4.4, INK, "l")
    a.text(60, 88, "OFF / WARM", "barlow", 3.4, INK, "l")
    for s, x in KNOBS:
        big = s == "ALL"
        r = 26 if big else 20
        for k in range(11):
            t = math.radians(225 - k * 27)
            c, q = math.cos(t), math.sin(t)
            a.line([(x + c * r, 154 - q * r), (x + c * (r + 3), 154 - q * (r + 3))], CR, 0.55)
            if k % 2 == 0:
                a.text(x + c * (r + 7), 154 - q * (r + 7) - 1.5, str(k), "barlow", 3.0, CR)
        a.text(x, 189 if not big else 190, s, "barlow", 4.6, CR, track=0.4)
    a.text(130, 122.4, "MICROPHONES", "barlow", 3.4, CR, track=1.4)
    for x, s, w, g in ((40, "DALE", 34, -1.5), (100, "(DEAD)", 38, 1.2), (430, "NO", 26, -2.0)):
        tape(a, x, 197.0 if False else 176, s, w, 11, g, 4.8)
    a.save("amp_front", dict(seed=400, fade=0.04, yellow=0.12, dirt=0.4, edge=0.4, scuffs=0.0))
    a = Art(92, 52, 8, "#d9c48a")                                               # the meter, lit from behind
    a.text(46, 6, "OUTPUT", "barlow", 3.6, INK, track=0.8)
    for i in range(21):
        t = math.radians(150 - i * 6)
        c, q = math.cos(t), math.sin(t)
        n = 4.6 if i % 5 == 0 else 2.6
        a.line([(46 + c * 44, 62 - q * 44), (46 + c * (44 + n), 62 - q * (44 + n))], RD if i > 14 else INK, 0.5)
    a.line([(46 + math.cos(math.radians(150 - i * 1.5)) * 43, 62 - math.sin(math.radians(150 - i * 1.5)) * 43) for i in range(81)], INK, 0.4)
    a.line([(46 + math.cos(math.radians(60 - i * 1.5)) * 42.4, 62 - math.sin(math.radians(60 - i * 1.5)) * 42.4) for i in range(21)], RD, 1.4)
    for i, s in enumerate(("0", "5", "10", "15")):
        t = math.radians(150 - i * 30)
        a.text(46 + math.cos(t) * 37, 62 - math.sin(t) * 37 - 1, s, "barlow", 3.4, INK)
    a.text(46, 34, "COMPLAINTS FROM 15", "barlow", 2.6, INK, track=0.2)
    t = math.radians(137)
    a.line([(46, 62), (46 + math.cos(t) * 46, 62 - math.sin(t) * 46)], INK, 0.6)
    a.save("amp_meter", dict(seed=401, fade=0.0, yellow=0.2, dirt=0.25, edge=0.5, scuffs=0.0))


def amp_back():
    a = Art(484, 199, 5, None)
    t = lambda x, y, s, h, al="c", **k: a.text(x, y, s, "barlow", h, CR, al, **k)      # noqa: E731
    for i, ((x, y), s) in enumerate(zip(MICS, ("CALLER", "STAGE", "BAR", "GRAM"))):
        t(x, 129, str(i + 1), 5.2)
        t(x, y + 19, s, 4.2, track=0.2)
    a.line([(20, 188), (196, 188)], CR, 0.5)
    t(108, 190.5, "INPUTS", 3.6, track=1.6)
    for x, s in zip(TERMS, ("0", "4", "7.5", "15", "50", "100", "100")):
        t(x, 131, s, 5.0)
    a.line([(STRIP[0], 180), (STRIP[0] + STRIP[2], 180)], CR, 0.5)
    t(STRIP[0] + STRIP[2] / 2, 183, "LOUDSPEAKERS   OHMS / 100 VOLT LINE", 4.0, track=0.5)
    x, y = SELECT
    for q, s in ((90, "240"), (180, "220"), (0, "250"), (270, "200")):
        c, d = math.cos(math.radians(q)), math.sin(math.radians(q))
        t(x + c * 27, y - d * 24 - 2, s, 4.0)
    t(x, y + 32, "VOLTS A.C.", 3.6, track=0.4)
    t(FUSES[0][0], FUSES[0][1] + 15.5, "MAINS 3 A", 4.0)
    t(FUSES[1][0], FUSES[1][1] + 15.5, "H.T. 500 mA", 4.0)
    t(MAINS[0], MAINS[1] + 17, "50 CYCLES", 3.6, track=0.2)
    a.text(222, 104, "PALAIS", "stardos", 17, "#d8caa2", "l", track=2.0, a=0.92)
    a.text(338, 104, "HALL 2", "stardos", 17, "#d8caa2", "l", track=1.0, a=0.92, w=66)
    a.save("amp_back")
    a = Art(PLATE[2], PLATE[3], 10, "#a7a294")                                   # maker's plate
    a.rect(1.6, 1.6, PLATE[2] - 3.2, PLATE[3] - 3.2, None, 1.6, INK, 0.5)
    a.rect(1.6, 1.6, PLATE[2] - 3.2, 15, INK, 1.6)
    a.text(56, 5.6, "BELLOW", "bevan", 6.8, "#b9b3a2", track=0.4)
    a.text(56, 19.4, "SOUND EQUIPMENT LTD.  GRIMSHAW ROAD WORKS", "barlow", 2.7, INK, w=102)
    for i, (l_, v) in enumerate((("TYPE", "PA 60/4"), ("SERIAL No.", "00088"), ("MAINS", "200-250 V  50 c/s  210 W"), ("VALVES", "4, WHEN NEW"))):
        yy = 26.4 + i * 6.6
        a.text(6, yy, l_, "barlow", 3.0, INK, "l")
        a.line([(30, yy + 3.9), (106, yy + 3.9)], INK, 0.2)
        a.text(31, yy - 0.1, v, "typeb", 2.9, INK, "l")
    a.rect(4, 53.6, 104, 12.0, "#a2281a", 0.8)
    a.text(56, 55.4, "NOT TO BE OPENED EXCEPT BY", "barlow", 3.0, "#d9cfb4", track=0.2)
    a.text(56, 60.4, "A COMPETENT PERSON", "barlow", 3.4, "#d9cfb4", track=0.3)
    a.save("amp_plate", dict(seed=402, fade=0.05, yellow=0.1, dirt=0.4, edge=0.4, scuffs=0.0))
    for n, s, w, h, z, g in (("tape_dale", "OR DALE", 46, 14, 7.0, 1.0), ("tape_nail", "NAIL. TEMPORARY", 58, 11, 5.0, -0.8), ("tape_loud", "KEEP. HUMS IN F", 70, 13, 6.0, 0.6)):
        a = Art(w, h, 10, "#cdb789")
        a.text(w / 2, (h - z) / 2, s, "hand", z, INK, w=w - 5, ang=g)
        a.save(n, dict(seed=410 + len(n), fade=0.05, yellow=0.2, dirt=0.4, edge=0.7, scuffs=0.0))


def amp():
    amp_front()
    amp_back()


# ---------------------------------------------------------------- the till

def till():
    a = Art(158, 30, 10, "#15120f")                                              # name plate, three times
    a.rect(1.4, 1.4, 155.2, 27.2, None, 1.2, "#a89a78", 0.45)
    a.line([(12, 15.0), (24, 15.0)], "#a89a78", 0.5)
    a.line([(134, 15.0), (146, 15.0)], "#a89a78", 0.5)
    a.text(79, 6.6, "HONESTY", "oldb", 12.4, "#c9bb95", track=2.6)
    a.text(79, 22.4, "IT COUNTS.", "barlow", 3.0, "#8d8062", track=1.6)
    a.save("till_name", dict(seed=420, fade=0.04, yellow=0.05, dirt=0.35, edge=0.3, scuffs=0.0))
    a = Art(77, 37, 12, "#9b968a")                                               # maker's plate
    a.rect(1.2, 1.2, 74.6, 34.6, None, 1.0, INK, 0.4)
    a.text(38.5, 4.2, "HONESTY", "oldb", 6.4, INK, track=0.9)
    a.text(38.5, 12.4, "CASH REGISTER CO. LTD.", "barlow", 2.8, INK, track=0.5)
    a.line([(4, 17.2), (73, 17.2)], INK, 0.3)
    for i, (l_, v) in enumerate((("MODEL", "9"), ("NUMBER", "40417"), ("LARGEST SUM", "99.99"))):
        y = 19.4 + i * 4.6
        a.text(6, y, l_, "barlow", 2.4, INK, "l")
        a.line([(26, y + 3.1), (71, y + 3.1)], INK, 0.16)
        a.text(27.5, y - 0.1, v, "typeb", 2.4, INK, "l")
    a.save("till_maker", dict(seed=421, fade=0.05, yellow=0.1, dirt=0.45, edge=0.4, scuffs=0.0))
    a = Art(213, 37, 7, "#0f0e0c")                                               # the drums behind the front window
    for i in range(1, 9):
        a.rect(i * 23.67 - 0.6, 0, 1.2, 37, "#000000")
    for i, c in enumerate("NO SALE"):
        if c != " ":
            a.text(23.67 * (i + 1.5), 8.5, c, "barlow", 20, "#c8bfa4")
    a.save("till_drums", dict(seed=422, fade=0.05, yellow=0.1, dirt=0.35, edge=0.6, scuffs=0.0))
    a = Art(38, 19, 8, "#0f0e0c")
    a.text(19, 4.5, "0", "barlow", 10, "#c8bfa4")
    a.save("till_drum0", dict(seed=423, fade=0.05, yellow=0.1, dirt=0.35, edge=0.6, scuffs=0.0))
    # price flag: a card from the box of cards that every shop has, sun-bleached
    a = Art(138, 88, 8, "#d98a2b")
    a.rect(4, 4, 130, 80, None, 3, "#7d2413", 1.6)
    a.text(69, 11.5, "WAS £12", "hand", 15.5, "#1c1b22", ang=1.0, w=98)
    a.text(69, 41, "NOW £14", "hand", 29, "#1c1b22", ang=-0.8, w=116)
    a.save("till_flag", dict(seed=424, fade=0.22, yellow=0.15, dirt=0.30, edge=0.5, folds=[("x", 0.31)], scuffs=0.0))
    a = Art(138, 88, 8, "#b9a98a")                                               # the side Dale sees
    a.text(69, 14, "IF KEV:", "hand", 13, "#1c1b22", ang=1.2)
    a.text(69, 39, "COUNT IT", "hand", 15, "#1c1b22", ang=-0.6)
    a.text(69, 63, "TWICE", "hand", 15, "#1c1b22", ang=0.8)
    a.line([(47, 82), (92, 80.6)], "#1c1b22", 1.4)
    a.save("till_flag2", dict(seed=425, fade=0.05, yellow=0.25, dirt=0.35, edge=0.5, folds=[("x", 0.31)], scuffs=0.0))
    a = Art(122, 86, 8, "#cbbf9f")                                               # index card
    for i in range(9):
        a.line([(0, 17 + i * 8.2), (122, 17 + i * 8.2)], "#7f93a6", 0.25, a=0.7)
    a.line([(0, 14.6), (122, 14.6)], "#a8442f", 0.35, a=0.8)
    a.text(61, 4.2 + 14.4, "NO CREDIT", "hand", 13.5, "#1c1b22", ang=0.8, w=100)
    for i, q in enumerate(("Not Terry.", "Not Terry's brother.", "(Same man.)")):
        a.text(61, 41.5 + i * 14.4, q, "hand", 7.4, "#1c1b22", ang=(-0.6, 0.5, -0.4)[i], w=108)
    a.save("till_credit", dict(seed=426, fade=0.06, yellow=0.35, dirt=0.4, edge=0.6, folds=[("y", 0.52)], scuffs=0.0))
    a = Art(64, 50, 11, "#bdb394")                                               # what the engineer leaves behind
    a.rect(0, 0, 64, 10.5, "#23382e")
    a.text(32, 3.2, "SERVICE RECORD", "barlow", 4.2, "#d8ceb0", track=0.6)
    a.text(4, 12.6, "DATE", "barlow", 2.3, INK, "l")
    a.text(32, 12.6, "ENGINEER", "barlow", 2.3, INK, "l")
    for i, (d, e) in enumerate((("4. 3. 84", "R. Hollis"), ("11. 2. 85", "R. Hollis"), ("6. 5. 86", "R. Hollis"), ("2009", "hit it. D.P."))):
        y = 17.2 + i * 8.0
        a.line([(3, y + 6.6), (61, y + 6.6)], INK, 0.2)
        a.text(5, y + 0.8, d, "caveat" if i < 3 else "hand", 4.2 if i < 3 else 4.6, "#22356b" if i < 3 else "#1c1b22", "l")
        a.text(32, y + 0.8, e, "caveat" if i < 3 else "hand", 4.2 if i < 3 else 4.6, "#22356b" if i < 3 else "#1c1b22", "l", w=28)
    a.line([(29, 11.5), (29, 49)], INK, 0.2)
    a.save("till_service", dict(seed=427, fade=0.12, yellow=0.2, dirt=0.4, edge=0.6, scuffs=0.0))
    a = Art(38, 250, 11, "#cfc8b2")                                              # Thursday, on paper
    a.text(19, 6, "DALE'S HOBBY HOLE", "typeb", 2.5, "#4a4458", w=34)
    a.text(19, 11, "THURSDAY", "typeb", 2.3, "#4a4458")
    t = 9 * 60 + 2
    r = np.random.default_rng(5)
    y = 18.0
    while y < 222:
        a.text(3, y, "%02d:%02d" % divmod(t, 60), "typeb", 2.2, "#4a4458", "l", a=float(r.uniform(0.7, 1.0)))
        a.text(35, y, "NO SALE", "typeb", 2.2, "#4a4458", "r", a=float(r.uniform(0.7, 1.0)))
        t += int(r.integers(4, 24))
        y += 5.4
    a.line([(3, y + 0.6), (35, y + 0.6)], "#4a4458", 0.25)
    a.text(3, y + 3.4, "TOTAL", "typeb", 2.6, "#4a4458", "l")
    a.text(35, y + 3.4, "0.00", "typeb", 2.6, "#4a4458", "r")
    a.text(19, y + 11, "THANK YOU", "typeb", 2.6, "#4a4458")
    a.save("till_roll", dict(seed=428, fade=0.05, yellow=0.12, dirt=0.15, edge=0.3, scuffs=0.0))
    a = Art(46, 25, 11, "#b08e58")                                               # tag on the key
    a.oval(5.5, 12.5, 3.4, fill="#8a4a2a")
    a.oval(5.5, 12.5, 1.6, fill="#17130f")
    a.text(26, 8.6, "TILL", "hand", 8.0, "#1c1b22", ang=1.5)
    a.save("till_tag", dict(seed=429, fade=0.05, yellow=0.2, dirt=0.4, edge=0.7, scuffs=0.0))
    for n, s, w, h, z, g in (("tape_kick", "STICKS. KICK", 66, 14, 7.0, -0.8), ("tape_one", "TILL 1 OF 1", 58, 13, 6.4, 0.8)):
        a = Art(w, h, 10, "#cdb789")
        a.text(w / 2, (h - z) / 2, s, "hand", z, INK, w=w - 5, ang=g)
        a.save(n, dict(seed=430 + len(n), fade=0.05, yellow=0.2, dirt=0.4, edge=0.7, scuffs=0.0))


# ---------------------------------------------------------------- the microphone

def mic():
    a = Art(74, 20, 12, "#a7a294")
    a.rect(1.0, 1.0, 72, 18, None, 1.0, INK, 0.4)
    a.text(37, 3.4, "BELLOW", "bevan", 5.4, INK, track=0.6)
    a.text(37, 12.2, "DESK MICROPHONE  TYPE 12", "barlow", 2.7, INK, track=0.35)
    a.save("mic_plate", dict(seed=440, fade=0.05, yellow=0.1, dirt=0.4, edge=0.4, scuffs=0.0))
    a = Art(96, 26, 10, "#b3a27a")                                               # the bar one leans on
    a.text(48, 9.6, "PRESS TO SPEAK", "barlow", 5.2, "#3a2a1a", track=1.0, a=0.85)
    a.oval(30, 14, 17, 9, fill="#cbbd98", a=0.55)                                # worn pale where his fingers go
    a.save("mic_bar", dict(seed=441, fade=0.0, yellow=0.2, dirt=0.45, edge=0.7, scuffs=0.0))
    for n, s, w, h, z, g in (("tape_think", "THINK FIRST", 60, 13, 6.2, 0.8), ("tape_yours", "NOT YOURS", 52, 13, 6.4, -1.0)):
        a = Art(w, h, 10, "#cdb789")
        a.text(w / 2, (h - z) / 2, s, "hand", z, INK, w=w - 5, ang=g)
        a.save(n, dict(seed=450 + len(s), fade=0.05, yellow=0.2, dirt=0.4, edge=0.7, scuffs=0.0))


ALL = dict(amp=amp, till=till, mic=mic)
if __name__ == "__main__":
    for q in sys.argv[1:] or ALL:
        ALL[q]()
        print("painted", q)
    del np, GR, AM, PA
