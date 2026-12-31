"""Pictures for the record player: its record (label, grooves as a strip that runs round), strobe dots, the control panel; and the sleeve.

  .cache/venv/Scripts/python.exe tools/blender/floor/art_player.py [player] [sleeve] [--look=picture.jpg]
Orchestra, label and titles are made up.
"""
import math
import sys

import numpy as np

import tex as T
from atlas import PLAYER
from tex import Sheet, blur, noise, ss, strokes
import paintkit as K
from paintkit import Art

PX = 128
LABEL, GROOVE, STROBE, PANEL, PLATE, COUNTER = (PLAYER[k] for k in ("label", "groove", "strobe", "panel", "plate", "counter"))
RED, CREAM, INK = "#7c1f1a", "#d8cba8", "#17130f"


def label():
    """100 mm across."""
    a = Art(102, 102, 8.0, RED)
    a.oval(51, 51, 50, fill=RED)
    a.rect(0, 0, 102, 41, "#8a251d")
    a.oval(51, 51, 49.2, line=CREAM, lw=0.35)
    a.oval(51, 51, 16.8, line="#5e1612", lw=0.5)
    # signal arm of the label
    a.rect(49.6, 9.5, 2.8, 17.0, CREAM)
    a.poly([(52.0, 10.4), (69.0, 5.6), (70.2, 9.2), (53.0, 14.2)], CREAM)
    a.poly([(64.6, 6.9), (66.8, 6.3), (68.0, 9.9), (65.8, 10.5)], RED)
    a.oval(51, 10.8, 3.0, fill=CREAM)
    a.text(33.5, 13.0, "SIDINGS", "oswald", 6.0, CREAM, "c", wght=600, track=0.6)
    a.text(33.5, 20.6, "RECORDS", "oswald", 2.4, CREAM, "c", wght=400, track=2.0)
    a.text(77, 19.6, "STEREO", "oswald", 2.6, CREAM, "c", wght=500, track=0.5)
    a.text(15.5, 45.2, "SIDE", "oswald", 2.2, CREAM, "c", wght=400, track=0.4)
    a.text(15.5, 49.0, "2", "oswald", 7.6, CREAM, "c", wght=600)
    a.text(86.5, 45.2, "SRS 1104", "oswald", 2.5, CREAM, "c", wght=500)
    a.text(86.5, 49.6, "33 1/3 RPM", "oswald", 2.5, CREAM, "c", wght=400)
    a.text(86.5, 54.0, "B/TOTTON 3", "oswald", 1.7, CREAM, "c", wght=400)
    a.text(51, 30.6, "MUSIC FOR WAITING ROOMS", "oswald", 4.0, CREAM, "c", 78, wght=600, track=0.15)
    a.text(51, 36.4, "Volume Four", "oldi", 2.9, CREAM, "c")
    rows = [("1. Please Take a Seat", "3.12"), ("2. Theme from “Reception”", "2.58"), ("3. The Doctor Is Running Late", "11.40"), ("4. Carpet", "3.05"), ("5. Please Take a Seat (Reprise)", "0.41")]
    y = 69.0
    for t, d in rows:
        a.text(25.5, y, t, "oswald", 1.9, CREAM, "l", wght=400)
        a.text(76.5, y, d, "oswald", 1.9, CREAM, "r", wght=400)
        y += 3.7
    a.text(51, 88.0, "THE REGIONAL LIGHT ORCHESTRA", "oswald", 2.2, CREAM, "c", wght=600, track=0.1)
    a.text(51, 91.8, "cond. Leonard Tibbs", "oldi", 1.8, CREAM, "c")
    a.arc(51, 51, 47.1, "UNAUTHORISED ENJOYMENT, HIRING, LENDING OR PUBLIC PERFORMANCE OF THIS RECORD PROHIBITED", "oswald", 1.35, CREAM, 182, 0.36, False, 400, 0.88)
    a.arc(51, 51, 47.1, "MADE IN LEICESTER", "oswald", 1.35, CREAM, 352, 0.42, False, 400)
    # a name in biro, as on everything that was ever lent out
    a.text(28, 60.5, "D. Pritchard", "caveat", 3.6, "#1c2a55", "c", ang=6)
    a.text(29, 65.2, "NOT BIG RON", "caveat", 2.2, "#1c2a55", "c", ang=6)
    return K.aged(a.done(), 3, 0.18, 0.18, 0.45, edge=0.35, grain=0.015, px=8.0, scuffs=0.3)


def grooves(s):
    """The strip that is wound round the record twice."""
    y0, y1 = GROOVE
    h, w = y1 - y0, 2048
    r = np.random.default_rng(5)
    m = (1.0 / 128)
    rad_ = 9.6 - np.arange(h) * m * (6.4 / (h * m))          # radius of each row
    # plays: lead-in, five tracks with gaps, run-out
    gap = np.zeros(h)
    for q in (9.42, 8.30, 7.32, 4.95, 3.98, 3.86):
        gap = np.maximum(gap, np.exp(-((rad_ - q) / 0.035) ** 2))
    lead = (rad_ > 9.42) | (rad_ < 3.86)
    # loudness along the way: bands lighter and darker
    v = noise(h, w, 9, 6, 5, 0.75, (0.6, 60.0), "u") * 0.6 + noise(h, w, 60, 7, 3, 0.6, (1.0, 3.0), "u") * 0.4
    loud = ss(0.2, 0.85, v)
    fine = noise(h, w, 3.0, 8, 2, 0.8, (0.7, 90.0), "u", False) - 0.5
    fine2 = np.where(np.arange(h)[:, None] % 2 == 0, 1.0, -1.0) * (0.6 + 0.4 * noise(h, w, 40, 9, 2))
    play = np.where(lead[:, None], 0.10, 1.0) * (1 - gap)[:, None]
    q = slice(y0, y1)
    s.c[q] = T.col("#0f0e10") * (0.75 + 0.75 * loud * play + 0.35 * (1 - play))[..., None]
    s.n[q, :, 1] = (fine * 0.9 + fine2 * 0.16) * play * (0.45 + 0.8 * loud) * 0.55
    s.n[q, :, 0] = 0
    s.r[q] = 0.34 - 0.10 * (1 - play) + 0.12 * loud * play
    s.m[q] = 0
    # what it has been through: straight scratches of the disc are curves here
    it = []
    for i in range(330):
        a, rr = r.random() * 2 * math.pi, r.uniform(3.4, 9.5)
        x, y = rr * math.cos(a), rr * math.sin(a)
        t, L = r.random() * 7, r.uniform(0.3, 2.6) * (2.0 if i < 14 else 1.0)
        pts, last = [], None
        for k in range(9):
            px_, py = x + math.cos(t) * L * k / 8, y + math.sin(t) * L * k / 8
            R = math.hypot(px_, py)
            if not 3.25 < R < 9.58:
                break
            an = math.atan2(py, px_)
            if last is not None:
                an += round((last - an) / (2 * math.pi)) * 2 * math.pi
            last = an
            pts.append((an / math.pi * w, (9.6 - R) / 6.4 * h))
        if len(pts) > 2:
            it.append((pts, float(r.uniform(0.7, 1.0) if i > 14 else r.uniform(1.4, 2.4)), float(r.uniform(0.15, 0.6) if i > 14 else 0.95)))
    k = strokes(h, w, it, "u")
    s.c[q] = s.c[q] * (1 - k[..., None] * 0.55) + T.col("#8d8a86") * k[..., None] * 0.55
    s.r[q] += k * 0.25
    f = T._resize(T.scan("Fingerprints005", ("alpha",))["alpha"], 2048, 2048)[300:300 + h]
    f = ss(0.10, 0.8, f)
    s.r[q] += f * 0.22
    s.c[q] += (f * 0.05)[..., None]
    # grey house dust, thicker toward the middle of each half turn
    d = T._resize(T.scan("SurfaceImperfections015", ("alpha",))["alpha"], 2048, 2048)[600:600 + h]
    d = d * ss(0.25, 0.9, noise(h, w, 240, 11, 5, 0.6, (1, 1.8), "u"))
    s.c[q] = s.c[q] * (1 - d[..., None] * 0.42) + T.col("#857b6b") * d[..., None] * 0.42
    s.r[q] += d * 0.45


def panel():
    """Black anodised plate with the controls' names, 144 x 48 mm. The speed knob stands at (59, 25.6), the switch at (113.6, 20.8)."""
    a = Art(144, 48, 8.0, "#141312")
    a.rect(1.4, 1.4, 141.2, 45.2, None, 1.8, "#8d877a", 0.4)
    W = "#cfc7b4"
    a.text(6.5, 6.0, "BELLOW", "oswald", 5.4, W, "l", wght=600, track=1.1)
    a.text(6.5, 14.0, "TRANSCRIPTION UNIT TU-9", "oswald", 1.9, W, "l", 34, wght=400, track=0.2)
    a.line([(6.5, 18.2), (40, 18.2)], "#8d877a", 0.3)
    a.text(12.5, 24.4, "MAINS", "oswald", 2.0, W, "l", wght=400, track=0.3)
    a.text(6.5, 33.4, "SERIAL No. 000412", "oswald", 1.7, W, "l", wght=400, track=0.2)
    a.text(6.5, 37.2, "MADE IN ENGLAND, MOSTLY", "oswald", 1.7, W, "l", wght=400, track=0.2)
    cx, cy = 59.2, 25.6
    for i in range(-6, 7):
        t = math.radians(i * 15)
        r0, r1 = 14.4, 17.4 if i in (-4, 0, 4) else 15.6
        a.line([(cx + r0 * math.sin(t), cy - r0 * math.cos(t)), (cx + r1 * math.sin(t), cy - r1 * math.cos(t))], W, 0.45)
    for i, t in ((-4, "33"), (0, "45"), (4, "78")):
        q = math.radians(i * 15)
        a.text(cx + 20.4 * math.sin(q), cy - 20.0 * math.cos(q) - 1.4, t, "oswald", 2.9, W, "c", wght=500)
    a.text(cx, 41.0, "SPEED (APPROX.)", "oswald", 1.8, W, "c", wght=400, track=0.35)
    cx, cy = 113.6, 20.8
    a.oval(cx, cy, 21.4, line="#8d877a", lw=0.4)
    a.text(83.5, 10.0, "START", "oswald", 3.0, W, "c", wght=500, track=0.4)
    a.text(83.5, 27.0, "STOP", "oswald", 3.0, "#b8442f", "c", wght=500, track=0.4)
    a.text(83.5, 41.0, "PLEASE WAIT FOR ARM", "oswald", 1.8, W, "c", wght=400, track=0.2)
    return a.done()


def plate():
    """Aluminium badge 62.5 x 15.6 mm (4 x 1 m)."""
    a = Art(64, 16, 8.0, "#b8b2a4")
    a.rect(0.8, 0.8, 62.4, 14.4, None, 1.0, "#3a352d", 0.35)
    a.text(32, 3.6, "BELLOW", "oswald", 6.2, "#23201b", "c", wght=600, track=2.4)
    a.text(32, 11.6, "HIGH FIDELITY · LOW EXPECTATIONS", "oswald", 1.45, "#23201b", "c", 56, wght=400, track=0.24)
    return a.done()


def scale():
    """Ring of the counterweight: grams."""
    a = Art(126, 8, 8.0, "#191817")
    for i in range(42):
        x = 1.5 + 3.0 * i
        a.line([(x, 0.6), (x, 4.6 if i % 5 == 0 else 2.6)], "#d8d0be", 0.45)
        if i % 5 == 0:
            a.text(x + 0.2, 5.2, str(i // 5 % 4), "oswald", 2.0, "#d8d0be", "l", wght=500)
    return a.done()


def player():
    s = Sheet(2048, 2048, PX, "#0f0e10", 0.45, 0.0, "u")
    grooves(s)
    x, y, R = LABEL
    lab = K.arr(label().convert("RGB").resize((2 * R + 16, 2 * R + 16), K.Image.LANCZOS))
    s.c[y - R - 8:y + R + 8, x - R - 8:x + R + 8] = lab
    s.r[y - R - 8:y + R + 8, x - R - 8:x + R + 8] = 0.62
    paper = T.piece("Paper001", 12.8, 832, 832, 128, wrap=False)
    s.n[0:832, 0:832] = paper["nor"] * 0.5
    pw = K.arr(panel().convert("RGB").resize((PANEL[2] - PANEL[0], PANEL[3] - PANEL[1]), K.Image.LANCZOS))
    s.c[PANEL[1]:PANEL[3], PANEL[0]:PANEL[2]] = pw
    s.r[PANEL[1]:PANEL[3], PANEL[0]:PANEL[2]] = 0.42
    pw = K.arr(plate().convert("RGB").resize((PLATE[2] - PLATE[0], PLATE[3] - PLATE[1]), K.Image.LANCZOS))
    s.c[PLATE[1]:PLATE[3], PLATE[0]:PLATE[2]] = pw
    s.r[PLATE[1]:PLATE[3], PLATE[0]:PLATE[2]] = 0.32
    s.m[PLATE[1]:PLATE[3], PLATE[0]:PLATE[2]] = 0.8
    pw = K.arr(scale().convert("RGB").resize((COUNTER[2] - COUNTER[0], COUNTER[3] - COUNTER[1]), K.Image.LANCZOS))
    s.c[COUNTER[1]:COUNTER[3], COUNTER[0]:COUNTER[2]] = pw
    # a strip of masking tape and the colours of four thin wires
    x0, y0, x1, y1 = PLAYER["tape"]
    t = noise(y1 - y0, x1 - x0, 40, 12, 4, 0.7, (4, 0.12), False)
    s.c[y0:y1, x0:x1] = T.col("#b9a478") * (0.82 + 0.25 * t)[..., None]
    s.r[y0:y1, x0:x1] = 0.8
    for (x0, y0, x1, y1), c in zip(PLAYER["wires"], ("#9c2a20", "#c9c2b0", "#2b4a7c", "#3f6b3a")):
        s.c[y0 - 6:y1 + 6, x0 - 4:x1 + 4] = T.col(c)
    # strobe: rows of dots, a different number in each for 33, 45, 50 and 60 cycles
    y0, y1 = STROBE
    s.c[y0 - 8:y1 + 8] = T.col("#a9a49a")
    s.m[y0 - 8:y1 + 8], s.r[y0 - 8:y1 + 8] = 0.8, 0.35
    X = np.arange(2048) / 2048
    for k, n in enumerate((30, 36, 41, 50)):
        a, b = y0 + 4 + k * 15, y0 + 15 + k * 15
        on = ((X * n) % 1.0 < 0.5)
        s.c[a:b, on] = T.col("#141312")
        s.m[a:b, on], s.r[a:b, on] = 0.0, 0.5
    # everything that is not the record gets handled
    low = np.zeros((2048, 2048), np.float32)
    low[STROBE[0] - 8:] = 1
    low[:PANEL[3] + 8, PANEL[0] - 8:] = 1
    k = T.scratches(2048, 2048, 420, 14, (30, 420), (0.5, 1.4), 0.0, 0.6, 0.15, 2.0, "u") * low
    s.paint(k, "#8f897d", 0.6, a=0.6)
    d = s.noise(0.9, 15, 5, 0.65)
    s.dirt(ss(0.35, 1.0, d) * low, "#6a5a45", 0.6, 0.25, 16, 0.7)
    s.dirt(ss(0.55, 1.0, d) * (1 - low) * (np.arange(2048)[:, None] < 836), "#6a4a35", 0.5, 0.1, 17, 0.6)
    s.litter(18, 1.0, 1.0)
    s.save("floor_player", 90)


# ---------------------------------------------------------------- the sleeve, 315 mm square

def chair(a, x, y, k, col, dark, legs="#3b3a38"):
    """Plastic shell chair on steel legs, seen from the front, a little from above. x, y = middle between its front feet."""
    P = lambda *q: [(x + u * k, y - v * k) for u, v in q]          # noqa: E731
    for sx in (-1, 1):
        a.line(P((sx * 15, 0), (sx * 12.5, 24)), legs, 1.5 * k)
        a.line(P((sx * 12, 7), (sx * 10.5, 26)), legs, 1.2 * k, a=0.8)
    a.poly(P((-17, 24), (17, 24), (15.5, 31), (-15.5, 31)), dark)
    a.poly(P((-17.5, 26.5), (17.5, 26.5), (14.5, 34), (-14.5, 34)), col)
    q = [(-14.5, 33), (14.5, 33), (17, 52), (15, 60), (8, 63.5), (-8, 63.5), (-15, 60), (-17, 52)]
    a.poly(P(*q), col)
    a.poly(P((-9.5, 36), (9.5, 36), (11.5, 52), (9.5, 57.5), (-9.5, 57.5), (-11.5, 52)), dark, 0.35)
    a.rect(x - 5.5 * k, y - 58.2 * k, 11 * k, 2.6 * k, dark, 1.2 * k)


def sleeve_art():
    a = Art(315, 315, 6.5, "#c99a3a", 2)
    # the room: wall, floor, skirting
    a.rect(0, 0, 315, 315, "#d3a64a")
    a.rect(0, 118, 315, 122, "#b9762e")
    a.rect(0, 118, 315, 3.0, "#8a4f22")
    a.poly([(0, 240), (315, 240), (315, 315), (0, 315)], "#5c3a22")
    a.rect(0, 234, 315, 6.5, "#e0c48a")
    for i in range(-8, 24):          # tiles of the floor
        a.line([(157 + (i - 7.5) * 16, 240), (157 + (i - 7.5) * 46, 315)], "#4a2d1a", 0.8)
    for v in (247, 257, 271, 291):
        a.line([(0, v), (315, v)], "#4a2d1a", 0.8)
    # picture rail, a window with a blind, the hatch
    a.rect(24, 134, 62, 44, "#e8d9ae", 1, "#6d3d1c", 2.2)
    for i in range(7):
        a.line([(26, 139 + i * 5.7), (84, 139 + i * 5.7)], "#b99a62", 1.5)
    a.rect(232, 130, 60, 48, "#6d3d1c", 1)
    a.rect(236, 134, 52, 40, "#2f2620")
    a.rect(228, 176, 68, 5, "#e0c48a")
    a.rect(243, 146, 38, 13, "#e8d9ae")
    a.text(262, 149.4, "CLOSED", "oswald", 5.4, "#7c1f1a", "c", wght=600, track=0.6)
    # the clock everybody looks at
    a.oval(157.5, 152, 23, fill="#3a241a")
    a.oval(157.5, 152, 20.4, fill="#efe3c2")
    for i in range(12):
        t = math.radians(i * 30)
        a.line([(157.5 + 16.6 * math.sin(t), 152 - 16.6 * math.cos(t)), (157.5 + 19.0 * math.sin(t), 152 - 19.0 * math.cos(t))], "#3a241a", 1.5 if i % 3 == 0 else 0.8)
    a.line([(157.5, 152), (157.5 - 9.5, 152 - 6.0)], "#3a241a", 2.0)
    a.line([(157.5, 152), (157.5 + 3.4, 152 + 14.6)], "#3a241a", 1.4)
    a.line([(157.5, 155), (157.5 - 2.5, 152 - 16)], "#a8321e", 0.6)
    a.oval(157.5, 152, 1.7, fill="#3a241a")
    # five chairs, nobody, one umbrella
    for i, c in enumerate((("#c2451f", "#8d2d14"), ("#c2451f", "#8d2d14"), ("#e0c48a", "#ab8c55"), ("#c2451f", "#8d2d14"), ("#c2451f", "#8d2d14"))):
        chair(a, 52 + i * 52.6, 262, 0.98, *c)
    a.line([(231, 263), (246, 206)], "#20303a", 2.6)
    a.poly([(238, 236), (246, 206), (249.5, 207), (241, 249), (236, 251)], "#20303a")
    a.line([(246.3, 206), (248.0, 199.5), (252, 198.6), (253.4, 202)], "#8a5a2c", 2.0)
    # a rubber plant that has given up
    a.poly([(2, 262), (24, 262), (21, 285), (5, 285)], "#8a4a2a")
    a.line([(13, 262), (12, 214), (15, 196)], "#4b4a26", 1.8)
    for x, y, t, L in ((13, 246, 200, 17), (13, 238, -28, 18), (12, 226, 215, 18), (13, 218, -45, 17), (14, 205, 190, 15), (15, 198, -70, 15), (15, 197, -140, 13)):
        q = math.radians(t)
        ex, ey = x + L * math.cos(q), y - L * math.sin(q)
        nx, ny = math.sin(q) * L * 0.24, math.cos(q) * L * 0.24
        a.poly([(x, y), ((x + ex) / 2 + nx, (y + ey) / 2 + ny), (ex, ey), ((x + ex) / 2 - nx, (y + ey) / 2 - ny)], "#46542c" if L > 14 else "#7b6a2e")
    # the title
    a.text(16, 15.5, "MUSIC FOR", "oswald", 24, "#4a1c12", "l", wght=700, track=0.4)
    a.text(16, 47.5, "WAITING ROOMS", "oswald", 36, "#4a1c12", "l", 283, wght=700)
    a.rect(16, 92.5, 283, 1.6, "#4a1c12")
    a.text(16, 98.5, "VOL. 4", "oswald", 11.5, "#a8321e", "l", wght=700, track=0.5)
    a.text(299, 99.4, "THE REGIONAL LIGHT ORCHESTRA", "oswald", 8.6, "#4a1c12", "r", wght=500, track=0.25)
    a.text(299, 21.0, "STEREO", "oswald", 6.0, "#4a1c12", "r", wght=600, track=1.6)
    a.text(299, 30.0, "also plays quietly", "oldi", 4.4, "#4a1c12", "r")
    a.text(300, 302.5, "SIDINGS · SRS 1104", "oswald", 3.6, "#e0c48a", "r", wght=500, track=0.4)
    a.text(16, 296.0, "Includes “The Doctor Is Running Late” (11.40)", "oswald", 5.2, "#e0c48a", "l", wght=500)
    # printed a little off its register, grain of a four colour print
    im = a.done().convert("RGB")
    q = K.arr(im).copy()
    q[..., 0] = np.roll(q[..., 0], 3, 1)
    q[..., 2] = np.roll(q[..., 2], (-2, 2), (0, 1))
    g = 1 - q.mean(-1)
    q *= (1 - 0.13 * K.halftone(0.25 + g * 0.5, 7.0, 25))[..., None]
    # shade of the room toward its corners
    yy, xx = np.mgrid[0:q.shape[0], 0:q.shape[1]] / q.shape[0]
    q *= (1.05 - 0.38 * np.hypot((xx - 0.5) * 1.0, (yy - 0.52) * 1.1) ** 2 * 1.6)[..., None]
    b = Art(315, 315, 6.5, None, 1)
    b.im = K.img(q).convert("RGBA")
    b.d = K.ImageDraw.Draw(b.im)
    # what shops did to it
    s = Art(34, 22, 10, "#e2622a")
    s.text(17, 3.2, "OXBOW ROAD HOSPICE SHOP", "oswald", 2.0, "#2a1009", "c", 31, wght=500)
    s.text(17, 7.6, "20p", "oswald", 9.4, "#2a1009", "c", wght=700)
    b.paste(s.done(), 262, 40, 34, 22, 5)
    s = Art(26, 15, 10, "#d9d2bf")
    s.text(13, 3.6, "10p", "hand", 7.4, "#1d2b57", "c")
    b.paste(s.done(), 268, 50.5, 26, 15, -7)
    b.text(150, 283.5, "PROPERTY OF D. PRITCHARD — LAST WARNING", "caveat", 6.0, "#1b2452", "c", ang=-1.2, a=0.9)
    return b.im.convert("RGB")


def sleeve():
    art = sleeve_art().resize((2048, 2048), K.Image.LANCZOS)
    px = 2048 / 20.16
    s = Sheet(2048, 2048, px, rough=0.58, wrap=False)
    s.c = K.arr(K.aged(art, 21, 0.16, 0.30, 0.42, edge=0.9, grain=0.012, rings=((92, 210, 41),), px=6.5, scuffs=0.32)).copy()
    Y, X = np.mgrid[0:2048, 0:2048].astype(np.float32)
    p = T.piece("Paper005", 20.16, 2048, 2048, px, wrap=False)
    s.n = p["nor"] * 0.55
    # the record has pressed its outline through: worn ring
    r0 = np.hypot(X - 1040, Y - 1012) / px
    n1, n2 = s.noise(1.4, 31, 5, 0.65), s.noise(0.10, 32, 4, 0.75)
    w = np.exp(-((r0 - 9.35) / 0.16) ** 2) * 0.9 + np.exp(-((r0 - 9.0) / 0.55) ** 2) * 0.35 + np.exp(-((r0 - 3.2) / 0.20) ** 2) * 0.35
    wear = np.clip(w * ss(0.25, 0.85, n1) * ss(0.30, 0.72, n2) * 1.4, 0, 1)
    s.paint(wear, "#d9ceb3", 0.85, a=0.85)
    s.relief(np.exp(-((r0 - 9.45) / 0.10) ** 2) * 0.03 - np.exp(-((r0 - 9.8) / 0.25) ** 2) * 0.02)
    # edges rubbed to the board, corners soft and dented
    d = np.minimum(np.minimum(X, 2047 - X), np.minimum(Y, 2047 - Y)) / px
    c = np.minimum(np.minimum(np.hypot(X, Y), np.hypot(2047 - X, Y)), np.minimum(np.hypot(X, 2047 - Y), np.hypot(2047 - X, 2047 - Y))) / px
    e = ss(0.30, 0.0, d - 0.25 * n1 + 0.15) * ss(0.2, 0.7, n2) + ss(1.7, 0.2, c - n1 * 0.9)
    s.paint(np.clip(e, 0, 1), "#cdbd9c", 0.9, a=0.9)
    # folds at two corners, a tear stuck with tape long ago
    for x0, y0, x1, y1 in ((0, 1720, 372, 2048), (1790, 0, 2048, 305)):
        t = np.abs((X - x0) * (y1 - y0) - (Y - y0) * (x1 - x0)) / math.hypot(x1 - x0, y1 - y0) / px
        k = np.exp(-(t / 0.035) ** 2)
        s.paint(k * ss(0.2, 0.6, n2), "#e2d7bd", 0.9, a=0.9)
        s.relief(np.exp(-(t / 0.10) ** 2) * 0.05)
    k = T.scratches(2048, 2048, 700, 33, (40, 800), (0.5, 1.2), None, 0.4, 0.12, 2.2, False)
    s.paint(k, "#dccfb0", 0.7, a=0.5)
    # tyre marks have not been added: the players do that themselves
    s.dirt(ss(0.35, 1.0, s.noise(1.7, 34, 6, 0.68)), "#5f4a33", 0.55, 0.12, 35, 0.7)
    s.dirt(ss(0.62, 1.0, s.noise(0.45, 36, 5, 0.7)), "#3f3020", 0.45, 0.12, 37, 0.8)
    s.litter(38, 0.9, 0.8)
    s.save("floor_sleeve", 90)


if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")] or ["player", "sleeve"]
    for q in a:
        {"player": player, "sleeve": sleeve}[q]()
    lk = [q.split("=", 1)[1] for q in sys.argv if q.startswith("--look=")]
    if lk:
        T.board([(q, T.lit("floor_" + q)) for q in a], lk[0], 2, (1300, 1300))
