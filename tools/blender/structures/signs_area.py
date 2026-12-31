"""Pictures for the second map: what is stencilled on the concrete of Area 51½, its boards, its screens, the painted sky of the moon and the
boards in front of the named jumps.

usage: python -I signs_area.py [name ...] [--sheet out.jpg]      name = area_stencil, area_board, area_yard, area_odd, paint, area_lit, moon_sky, jump_<id>

Everything that shares a picture is packed into one sheet; signs_area.json next to this file says where each thing is:
{"exit_roof": {"sheet": "area_stencil", "uv": [u0, v0, u1, v1], "size": [w, h] in pixels}}
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signs import OUT, ROOT, Sign, bez, ellipse, frame, line, noise, poly, rays, rgb, rrect, sstep, star  # noqa: E402

BONE, YELLOW, RED, INK, OLIVE, GREY = "#e8e1cb", "#e6ad20", "#b32a1d", "#1b1916", "#4c5238", "#5d605c"
MARKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "signs_area.json")


# ------------------------------------------------------------------------------------------------- packing

def pack(sheet, items, size=2048, alpha=True, gap=6):
    """items: {name: Sign}. Puts them on shelves, the tall ones first."""
    order = sorted(items, key=lambda n: (-max(items[n].h, items[n].w), -items[n].h * items[n].w))
    im = np.zeros((size, size, 4 if alpha else 3), np.uint8)
    marks = json.load(open(MARKS)) if os.path.exists(MARKS) else {}
    marks = {k: v for k, v in marks.items() if v["sheet"] != sheet}
    free, y = [(gap, gap, size - gap, size - gap)], 0             # free rectangles, they may overlap
    for n in order:
        s = items[n]
        s.soften(0.4)
        s.grain(0.025)
        a = (np.clip(s.im, 0.012, 0.95) * 255).astype(np.uint8)
        if alpha:
            a = np.dstack([a, (np.clip(getattr(s, "alpha", np.ones((s.h, s.w))), 0, 1) * 255).astype(np.uint8)])
        w, h = s.w + gap, s.h + gap
        fit = [(q[1] + h, min(q[2] - q[0] - w, q[3] - q[1] - h), q) for q in free if q[2] - q[0] >= w and q[3] - q[1] >= h]
        if not fit:
            raise SystemExit("%s is full at %s, %d of %d pixels needed" % (sheet, n, sum(i.w * i.h for i in items.values()), size * size))
        q = min(fit)[2]
        x0, y0 = q[0], q[1]
        cut = []
        for r in free:
            if x0 >= r[2] or x0 + w <= r[0] or y0 >= r[3] or y0 + h <= r[1]:
                cut.append(r)
                continue
            cut += [c for c in ((r[0], r[1], x0, r[3]), (x0 + w, r[1], r[2], r[3]), (r[0], r[1], r[2], y0), (r[0], y0 + h, r[2], r[3])) if c[2] - c[0] > 20 and c[3] - c[1] > 20]
        free = [r for i, r in enumerate(cut) if not any(j != i and o[0] <= r[0] and o[1] <= r[1] and o[2] >= r[2] and o[3] >= r[3] and (o != r or j < i) for j, o in enumerate(cut))]
        y = max(y, y0 + h)
        im[y0:y0 + s.h, x0:x0 + s.w] = a
        marks[n] = {"sheet": sheet, "uv": [round(v, 5) for v in (x0 / size, 1 - (y0 + s.h) / size, (x0 + s.w) / size, 1 - y0 / size)], "size": [s.w, s.h]}
    im = im[:max(256, 2 ** math.ceil(math.log2(y)))] if y <= size // 2 else im
    if im.shape[0] != size:                     # only as tall as it has to be
        k = size / im.shape[0]
        for n in items:
            u0, v0, u1, v1 = marks[n]["uv"]
            marks[n]["uv"] = [u0, round(1 - (1 - v0) * k, 5), u1, round(1 - (1 - v1) * k, 5)]
    Image.fromarray(im).save(os.path.join(OUT, sheet + ".png"), optimize=True)
    with open(MARKS, "w", newline="\n") as f:
        json.dump(marks, f, indent=1, sort_keys=True)
    print("SHEET", sheet, im.shape, "%d things, filled to %d" % (len(items), y))


def more(sheet, items, gap=6):
    """Puts late things into the free places of a sheet without moving what is there: models that use it stay as they are."""
    f = os.path.join(OUT, sheet + ".png")
    im = np.array(Image.open(f))
    H, W = im.shape[:2]
    old = json.load(open(MARKS))
    marks = {k: v for k, v in old.items() if k not in items}
    for n, s in items.items():
        s.soften(0.4)
        s.grain(0.025)
        a = (np.clip(s.im, 0.012, 0.95) * 255).astype(np.uint8)
        if im.shape[2] == 4:
            a = np.dstack([a, (np.clip(getattr(s, "alpha", np.ones((s.h, s.w))), 0, 1) * 255).astype(np.uint8)])
        used = [(u0 * W - gap, (1 - v1) * H - gap, u1 * W + gap, (1 - v0) * H + gap) for u0, v0, u1, v1 in (m["uv"] for m in marks.values() if m["sheet"] == sheet)]
        o = old.get(n)
        if o and o["sheet"] == sheet and o["size"] == [s.w, s.h]:       # drawn again: stays where it is, the models need not be built again
            spot = (round(o["uv"][0] * W), round((1 - o["uv"][3]) * H))
        else:
            spot = next(((x, y) for y in range(gap, H - s.h - gap, 4) for x in range(gap, W - s.w - gap, 4) if all(x >= r[2] or x + s.w <= r[0] or y >= r[3] or y + s.h <= r[1] for r in used)), None)
        if spot is None:
            raise SystemExit("no room for %s in %s" % (n, sheet))
        x0, y0 = spot
        im[y0:y0 + s.h, x0:x0 + s.w] = a
        marks[n] = {"sheet": sheet, "uv": [round(v, 5) for v in (x0 / W, 1 - (y0 + s.h) / H, (x0 + s.w) / W, 1 - y0 / H)], "size": [s.w, s.h]}
        print("SHEET", sheet, n, "at", spot)
    Image.fromarray(im).save(f, optimize=True)
    with open(MARKS, "w", newline="\n") as f:
        json.dump(marks, f, indent=1, sort_keys=True)


def stencil(w, h, lines, col=BONE, seed=1, flake=0.13, draw=None):
    """lines: (text, x, y, box width, box height[, font[, colour[, anchor]]])."""
    s = Sign(w, h, "#808080", 700 + seed)
    s.wob = 0.35
    for t, x, y, bw, bh, *m in lines:
        f, c, an = (list(m) + ["stencil", col, "mm"][len(m):])
        s.text(t, x, y, f=f, col=c, box=(bw, bh), anchor=an, jitter=0.25, track=0.03, brush=0.16)
    if draw:
        draw(s)
    small = min([q[4] for q in lines] or [200])                 # fine print keeps its paint
    s.decal(flake if small > 80 else flake * 0.25 if small < 46 else flake * 0.5, 22 if small > 80 else 12, 0.25)
    return s


def smaller(s, k):
    """The same picture with fewer pixels."""
    w, h = round(s.w * k), round(s.h * k)
    z = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), Image.LANCZOS))
    s.im = np.stack([z(s.im[..., c]) for c in range(3)], 2)
    s.alpha = z(s.alpha)
    s.w, s.h = w, h
    return s


def emblem(s, x, y, R, col=BONE, hole=None):
    """What the base has instead of a coat of arms: a half."""
    s.draw(lambda d, k: d.ellipse([(x - R) * k, (y - R) * k, (x + R) * k, (y + R) * k], outline=255, width=int(R * 0.13 * k)), col)
    s.text("1", x - R * 0.30, y - R * 0.26, f="stencil", col=col, box=(R, R * 0.62), jitter=0)
    s.draw(line([(x - R * 0.42, y + R * 0.44), (x + R * 0.42, y - R * 0.44)], R * 0.10), col)
    s.text("2", x + R * 0.30, y + R * 0.30, f="stencil", col=col, box=(R, R * 0.62), jitter=0)


# ------------------------------------------------------------------------------------------------- stencils

def area_stencil():
    I = {}
    I["not_a_hangar"] = stencil(1536, 176, [("NOT A HANGAR", 768, 88, 1500, 150)], seed=1, flake=0.10)
    I["no_dogs"] = stencil(1536, 104, [("NO AIRCRAFT. NO SPACECRAFT. NO DOGS.", 768, 52, 1500, 74)], seed=2)
    I["please_hold"] = stencil(1024, 176, [("PLEASE HOLD", 512, 88, 990, 150)], col=INK, seed=3, flake=0.16)
    I["speak_up"] = stencil(1024, 88, [("WE ARE LISTENING. PLEASE SPEAK UP.", 512, 44, 1000, 62)], seed=4)
    I["not_a_ramp"] = stencil(1024, 96, [("THIS IS NOT A RAMP", 512, 48, 900, 74)], col=YELLOW, seed=5)
    I["side_down"] = stencil(1024, 176, [("THIS SIDE DOWN", 512, 88, 990, 140)], seed=6)
    I["born_in_bunker"] = stencil(1024, 200, [("PLEASE CLOSE THE DOOR.", 512, 54, 1000, 74), ("YOU WERE NOT BORN IN A BUNKER.", 512, 146, 1000, 74)], seed=7)
    I["under_missile"] = stencil(1024, 80, [("YOU ARE NOW UNDER THE MISSILE. WELL DONE.", 512, 40, 1004, 56)], col=YELLOW, seed=8)
    I["not_under_lid"] = stencil(768, 80, [("DO NOT STAND UNDER THE LID", 384, 40, 750, 56)], col=YELLOW, seed=9)

    def runway(s):
        s.text("SORRY.", 512, 356, f="stencil", col=YELLOW, box=(940, 230), jitter=0.2, track=0.03, brush=0.16)
    I["runway_ends"] = stencil(1024, 512, [("RUNWAY ENDS.", 512, 116, 1000, 150)], seed=10, draw=runway, flake=0.10)

    def exit_(s):
        s.draw(poly([(256, 20), (470, 226), (350, 226), (350, 330), (162, 330), (162, 226), (42, 226)]), YELLOW)
        s.cov[0:340, 246:266] = 0                                 # the bridge that holds the stencil together
    I["exit_up"] = stencil(512, 512, [("EXIT", 256, 430, 480, 130)], col=YELLOW, seed=11, draw=exit_)
    I["mind_head"] = stencil(768, 112, [("MIND YOUR HEAD", 384, 56, 750, 84)], col=YELLOW, seed=12)
    I["hut3"] = stencil(512, 176, [("HUT 3", 256, 88, 490, 150)], seed=13)
    I["hut3b"] = stencil(512, 224, [("HUT 3", 256, 76, 490, 120), ("(THE OTHER ONE)", 256, 184, 480, 50)], seed=14)
    for k in (1, 2, 3):
        I["level_%d" % k] = stencil(256, 176, [("-%d" % k, 128, 88, 230, 150)], seed=20 + k)

    def tea(s):
        s.text("TEA", 512, 118, f="stencil", col=BONE, box=(900, 200), jitter=0.2, track=0.06, brush=0.16)
    I["tea"] = stencil(1024, 400, [("STRATEGIC RESERVE. 96,000 LITRES.", 512, 288, 1000, 56), ("TWO SUGARS.", 512, 362, 700, 50, "stencil", YELLOW)], seed=15, draw=tea)
    I["kerosene"] = stencil(1024, 288, [("KEROSENE", 512, 86, 960, 150), ("NO SMOKING. WE MEAN IT THIS TIME.", 512, 236, 1000, 62, "stencil", RED)], seed=16)

    def pad(s):
        s.draw(lambda d, k: d.ellipse([14 * k, 14 * k, 754 * k, 754 * k], outline=255, width=30 * k), YELLOW)
        s.draw(poly([(224, 176), (304, 176), (304, 334), (464, 334), (464, 176), (544, 176), (544, 560), (464, 560), (464, 414), (304, 414), (304, 560), (224, 560)]), BONE)
    I["h_pad"] = stencil(768, 768, [("HUMANS ONLY", 384, 628, 420, 52, "stencil", YELLOW)], seed=17, draw=pad)
    I["nobody"] = stencil(1024, 96, [("NOBODY IN HERE. KINDLY GO AWAY.", 512, 48, 1000, 68)], col=INK, seed=18)

    def balloon(s):
        s.text("WEATHER BALLOON", 512, 74, f="brush", col="#efe9d8", box=(1000, 116), jitter=1.2, brush=0.3)
        s.text("(LARGE)", 520, 186, f="brush", col="#efe9d8", box=(420, 74), jitter=1.4, brush=0.3)
    I["weather_balloon"] = stencil(1024, 240, [], seed=19, draw=balloon, flake=0.05)
    I["emblem"] = stencil(256, 256, [], seed=30, draw=lambda s: emblem(s, 128, 128, 120))
    I["emblem_y"] = stencil(192, 192, [], seed=31, draw=lambda s: emblem(s, 96, 96, 90, YELLOW))
    I["area51"] = stencil(640, 256, [("51", 196, 128, 380, 226)], seed=32, draw=lambda s: emblem(s, 516, 128, 118))
    I["alien_1"] = stencil(512, 112, [("1 ALIEN. FRAGILE.", 256, 56, 500, 80)], seed=33)
    I["way_up"] = stencil(512, 160, [("THIS WAY UP", 256, 48, 490, 72), ("(WE THINK)", 256, 124, 360, 44)], seed=34)
    I["evidence"] = stencil(512, 160, [("EVIDENCE", 256, 50, 490, 78), ("PLEASE IGNORE", 256, 126, 400, 44, "stencil", YELLOW)], seed=35)
    I["biscuits"] = stencil(384, 72, [("BISCUITS", 192, 36, 370, 54)], col=BONE, seed=36)
    I["spare_parts"] = stencil(384, 100, [("SPARE PARTS", 192, 30, 370, 46), ("(PILOT)", 192, 76, 200, 32)], col=BONE, seed=37)
    I["probes"] = stencil(384, 100, [("PROBES", 192, 32, 370, 50), ("USED, WASHED", 192, 78, 300, 30)], col=BONE, seed=38)
    I["whom"] = stencil(1024, 88, [("TO WHOM IT MAY CONCERN", 512, 44, 1000, 66)], col=INK, seed=39)
    I["back_in_5"] = stencil(512, 64, [("BACK IN 5 MINUTES", 256, 32, 490, 46)], seed=40)
    I["no_bills"] = stencil(512, 160, [("POST NO BILLS.", 256, 46, 490, 68), ("OR ANYONE ELSE.", 256, 118, 490, 60)], seed=41)
    I["sky_back"] = stencil(1024, 112, [("SKY. THIS SIDE BACK.", 512, 56, 1000, 84)], col=BONE, seed=42)
    I["return_moon"] = stencil(1024, 176, [("PROPERTY OF STAGE 51½.", 512, 48, 900, 66), ("PLEASE RETURN MOON AFTER USE.", 512, 130, 1000, 62)], col=BONE, seed=43)
    I["away_camera"] = stencil(512, 72, [("THIS SIDE AWAY FROM CAMERA", 256, 36, 500, 42)], col=BONE, seed=44)
    I["keep_clear"] = stencil(512, 88, [("KEEP CLEAR", 256, 44, 490, 66)], col=YELLOW, seed=45)
    I["no_step"] = stencil(256, 56, [("NO STEP", 128, 28, 240, 40)], seed=46)
    I["kenneth"] = stencil(384, 88, [("KENNETH", 192, 44, 370, 66)], seed=47)
    I["tap_glass"] = stencil(512, 56, [("DO NOT TAP THE GLASS", 256, 28, 500, 38)], col=YELLOW, seed=48)
    I["plate"] = stencil(128, 48, [("51½-9", 64, 24, 120, 34)], col=INK, seed=49, flake=0.05)
    I["form_12b"] = stencil(512, 56, [("SEE FORM 12-B", 256, 28, 400, 38)], seed=50)
    I["nice"] = stencil(768, 120, [], seed=51, flake=0.05, draw=lambda s: s.text("THEY'RE QUITE NICE ACTUALLY", 384, 60, f="brush", col="#a9e04a", box=(740, 70), jitter=1.8, brush=0.4))
    I["elevation"] = stencil(768, 160, [("WELCOME TO NOWHERE", 384, 48, 750, 68), ("ELEVATION: CLASSIFIED", 384, 124, 640, 44, "stencil", YELLOW)], seed=52)
    I["clean_thoughts"] = stencil(1024, 160, [("DECONTAMINATION", 512, 50, 900, 76), ("PLEASE THINK CLEAN THOUGHTS.", 512, 128, 860, 44)], col=INK, seed=53)
    I["lid_open"] = stencil(512, 88, [("LID IS OPEN", 256, 44, 490, 66)], seed=54)
    I["lights_off"] = stencil(768, 80, [("LAST ONE OUT PLEASE TURN OFF THE MOON", 384, 40, 756, 44)], col=BONE, seed=55)
    big = ("not_a_hangar", "no_dogs", "please_hold", "speak_up", "not_a_ramp", "side_down", "born_in_bunker", "under_missile", "not_under_lid", "runway_ends", "exit_up", "mind_head", "hut3", "hut3b",
           "level_1", "level_2", "level_3", "tea", "kerosene", "h_pad", "nobody", "lid_open", "keep_clear", "emblem")
    for n, k in (("h_pad", 0.66), ("not_a_hangar", 0.8), ("no_dogs", 0.85), ("tea", 0.8), ("exit_up", 0.7), ("kerosene", 0.8), ("side_down", 0.8), ("please_hold", 0.85), ("runway_ends", 0.85), ("weather_balloon", 0.8), ("area51", 0.85), ("clean_thoughts", 0.85), ("return_moon", 0.85), ("sky_back", 0.85)):
        smaller(I[n], k)
    pack("area_stencil", {k: v for k, v in I.items() if k in big})
    pack("area_marks", {k: v for k, v in I.items() if k not in big})
    more("area_stencil", {"going_up": stencil(1024, 272, [("GOING UP", 512, 92, 960, 158), ("1ST FLOOR: HATS.  2ND FLOOR: SKY.", 512, 226, 940, 56, "stencil", YELLOW)], seed=60, flake=0.10)})


# ------------------------------------------------------------------------------------------------- boards

def sheet(w, h, base, seed, border=None, m=10):
    s = Sign(w, h, base, 800 + seed)
    s.wob = 0.25
    if border:
        s.draw(frame(m, m, w - m, h - m, 10, 6), border)
    return s


def aged(s, bul=2, fade=0.12, chips=0.035, rust=0.5):
    s.fade(fade, to="#b9b5a4")
    s.chips(chips, "#4d463c", "#8b8a84", 30, edge=0.6)
    s.scratches(6)
    if bul:
        s.bullets(bul, 4.0)
    m = 16
    s.bolts([(x, y) for x in (m, s.w - m) for y in (m, s.h - m)], 4)
    s.rust(rust, length=0.25)
    s.grime(0.28)
    return s


def rows(s, items):
    for t, y, h, *k in items:
        f, c = (list(k) + ["stencil2", INK][len(k):])
        s.text(t, s.w / 2, y, f=f, col=c, box=(s.w - 56, h), jitter=0.05, track=0.01)


def area_board():
    I = {}
    s = sheet(512, 384, "#e7e2d2", 1, RED)
    s.draw(rrect(10, 10, 502, 96, 10), RED)
    s.text("YOU ARE NOT HERE", 256, 54, f="stencil2", col="#f3eedd", box=(440, 48), jitter=0)
    for a in ((40, 130, 210, 200), (240, 120, 330, 240), (60, 230, 190, 330), (360, 150, 470, 210), (250, 270, 460, 340)):     # a plan of nothing in particular
        s.draw(frame(*a, 2, 4), GREY)
    s.draw(line([(40, 214), (228, 214), (228, 352), (470, 352)], 5), GREY)
    s.draw(line([(330, 250), (382, 302)], 13), RED)
    s.draw(line([(382, 250), (330, 302)], 13), RED)
    s.text("(and never were)", 130, 360, f="hand", col="#27409a", box=(190, 22), jitter=1.0)
    I["b_not_here"] = aged(s)

    s = sheet(512, 384, "#2f4a38", 2, "#e7e2d2")
    rows(s, [("DAYS SINCE", 66, 46, "stencil2", BONE), ("LAST INCIDENT", 126, 46, "stencil2", BONE)])
    s.draw(rrect(176, 172, 336, 344, 8), "#ece7d6")
    s.draw(rrect(246, 160, 266, 184, 4), "#8d8a80")
    s.text("0", 256, 260, f="anton", col=RED, box=(130, 124), jitter=1.6)
    s.text("(RECORD: 1)", 420, 330, f="hand", col=YELLOW, box=(130, 20), jitter=1.2)
    I["b_incident"] = aged(s)

    s = sheet(512, 384, "#d8a21b", 3, INK)
    rows(s, [("IN CASE OF", 62, 40), ("ABDUCTION", 128, 62), ("FILL IN FORM 12-B", 200, 40)])
    s.draw(rrect(26, 240, 486, 244, 0), INK)
    rows(s, [("IN TRIPLICATE. BEFORE DEPARTURE.", 274, 22), ("PENS ARE NOT PROVIDED.", 318, 22)])
    I["b_form12b"] = aged(s)

    s = sheet(512, 288, "#2b3f63", 4, BONE)
    rows(s, [("PHOTOGRAPHY PERMITTED", 84, 42, "stencil2", BONE), ("YOU WILL FORGET.", 184, 42, "stencil2", YELLOW)])
    I["b_photo"] = aged(s)

    s = sheet(512, 288, "#e7e2d2", 5, INK)
    rows(s, [("ALL VISITORS", 66, 44), ("MUST BE FROM", 132, 44), ("EARTH", 214, 62, "stencil2", RED)])
    I["b_earth"] = aged(s)

    s = sheet(512, 288, "#8e2218", 6, BONE)
    rows(s, [("THIS SIGN IS", 60, 38, "stencil2", BONE), ("CLASSIFIED", 130, 62, "stencil2", BONE), ("STOP READING.", 218, 38, "stencil2", YELLOW)])
    I["b_classified"] = aged(s)

    s = sheet(512, 384, "#45503f", 7, BONE)
    for i, (t, d) in enumerate((("LOST PROPERTY", -1), ("LOST PERSONS", 1), ("LOST TIME", 0))):
        y = 76 + i * 118
        s.draw(rrect(24, y - 50, 488, y + 50, 4), "#39422f")
        s.text(t, 200 if d >= 0 else 312, y, f="stencil2", col=BONE, box=(330, 40), jitter=0)
        x = 60 if d < 0 else 446
        p = {-1: [(-34, 0), (6, -32), (6, -12), (34, -12), (34, 12), (6, 12), (6, 32)], 1: [(34, 0), (-6, -32), (-6, -12), (-34, -12), (-34, 12), (-6, 12), (-6, 32)],
             0: [(0, -34), (32, 6), (12, 6), (12, 34), (-12, 34), (-12, 6), (-32, 6)]}[d]
        s.draw(poly([(x + a, y + b) for a, b in p]), YELLOW)
    I["b_lost"] = aged(s)

    s = sheet(512, 288, "#e7e2d2", 8, "#2f4a38")
    rows(s, [("QUEUE HERE", 72, 60, "stencil2", "#2f4a38"), ("FOR ABDUCTION", 150, 46, "stencil2", "#2f4a38"), ("AVERAGE WAIT: 3 NIGHTS", 226, 26, "stencil2", RED)])
    I["b_queue"] = aged(s)

    s = sheet(512, 288, "#d8a21b", 9, INK)
    rows(s, [("TRESPASSERS", 88, 56), ("WILL BE REPLACED", 190, 46)])
    I["b_trespass"] = aged(s, 4)

    s = sheet(512, 288, "#e7e2d2", 10, "#2b3f63")
    rows(s, [("BADGES MUST BE WORN.", 92, 38, "stencil2", "#2b3f63"), ("EYES MUST BE HUMAN.", 188, 38, "stencil2", RED)])
    I["b_badges"] = aged(s)

    s = sheet(512, 288, "#1f2321", 11, YELLOW)
    rows(s, [("LASERS ARE ON", 66, 44, "stencil2", YELLOW), ("AT NIGHT.", 130, 40, "stencil2", YELLOW), ("ALSO DURING THE DAY.", 214, 34, "stencil2", BONE)])
    I["b_lasers"] = aged(s)

    s = sheet(512, 384, "#e7e2d2", 12, INK)                       # how odd it is today
    s.text("TODAY'S THREAT LEVEL", 256, 48, f="stencil2", col=INK, box=(440, 30), jitter=0)
    for i, c in enumerate(("#4f8a3c", "#a9a531", "#dda122", "#c9601e", "#a02418")):
        a0, a1 = math.pi * (1 - i / 5), math.pi * (1 - (i + 1) / 5)
        arc = [(256 + r * math.cos(a), 276 - r * math.sin(a)) for r, A in ((176, np.linspace(a0, a1, 9)), (92, np.linspace(a1, a0, 9))) for a in A]
        s.draw(poly(arc), c)
    s.draw(poly([(246, 282), (264, 272), (150, 160)]), INK)
    s.draw(ellipse(256, 276, 16, 16), INK)
    s.text("A BIT ODD", 256, 338, f="stencil2", col=RED, box=(300, 40), jitter=0)
    I["b_threat"] = aged(s)

    s = sheet(512, 192, "#d8a21b", 13, INK)
    rows(s, [("MIND THE CRATER", 96, 56)])
    I["b_crater"] = aged(s)

    s = sheet(512, 288, "#45503f", 14, BONE)
    rows(s, [("PLEASE DO NOT", 70, 42, "stencil2", BONE), ("FEED KENNETH", 146, 50, "stencil2", YELLOW), ("KENNETH HAS EATEN.", 222, 26, "stencil2", BONE)])
    I["b_kenneth"] = aged(s)

    s = sheet(1024, 256, "#39422f", 15, BONE)
    s.text("AREA 51½", 370, 104, f="stencil2", col=BONE, box=(620, 116), jitter=0)
    s.text("ALL OTHER AREAS: PLEASE USE THE OTHER GATE.", 372, 210, f="stencil2", col=YELLOW, box=(660, 26), jitter=0)
    emblem(s, 880, 128, 96, BONE)
    I["b_area51"] = aged(s, 3)

    s = sheet(512, 192, "#8e2218", 16, BONE)
    rows(s, [("STOP.", 62, 56, "stencil2", BONE), ("HAVE YOUR EXCUSE READY.", 142, 28, "stencil2", BONE)])
    I["b_stop"] = aged(s)

    s = sheet(384, 192, "#efe9d8", 17, "#2b3f63")                 # on the back of a folding chair
    s.text("DIRECTOR", 192, 74, f="stencil2", col=INK, box=(330, 44), jitter=0)
    s.text("(DENIES IT)", 192, 134, f="stencil2", col=INK, box=(230, 26), jitter=0)
    s.grime(0.2)
    I["b_director"] = s

    s = sheet(384, 288, "#22211f", 18)                            # clapperboard
    for i in range(7):
        s.draw(poly([(i * 60 - 20, 0), (i * 60 + 14, 0), (i * 60 + 44, 52), (i * 60 + 10, 52)]), BONE)
    s.draw(rrect(0, 56, 384, 62, 0), BONE)
    for t, x, y, w, h, c in (("ONE SMALL STEP", 192, 100, 340, 30, BONE), ("SCENE  11", 104, 164, 160, 24, BONE), ("TAKE  47", 286, 164, 150, 24, YELLOW), ("SOUND: NONE. OBVIOUSLY.", 192, 236, 330, 20, BONE)):
        s.text(t, x, y, f="stencil2", col=c, box=(w, h), jitter=0.4)
    I["b_clapper"] = s

    s = sheet(512, 128, "#7a5636", 19)                            # shop front, painted wood
    s.text("GIFT SHOP", 256, 66, f="stencil2", col=BONE, box=(440, 66), jitter=0)
    I["b_gift"] = aged(s, 0)
    s = sheet(512, 288, "#d9c21c", 20)
    s.draw(star(256, 144, 250, 206, 18), "#c3281c")
    s.text("NOTHING TO SEE", 256, 112, f="stencil2", col="#fbf3da", box=(340, 40), jitter=0)
    s.text("HALF PRICE!", 256, 184, f="stencil2", col="#ffe23a", box=(320, 50), jitter=0)
    I["b_half_price"] = aged(s, 0, 0.05)
    s = sheet(256, 384, "#efe9d8", 21)                            # postcards and mugs, printed small
    for i in range(12):
        x, y = 12 + (i % 3) * 80, 12 + (i // 3) * 92
        c = ("#2b3f63", "#3a5a3a", "#8e2218", "#1f2321", "#b98a1c")[i % 5]
        s.draw(rrect(x, y, x + 72, y + 56, 2), c)
        s.draw(ellipse(x + 36, y + 24, 13, 6), "#a9e04a" if i % 2 else BONE)
        s.draw(rrect(x + 10, y + 42, x + 62, y + 48, 1), BONE)
    I["b_postcards"] = s
    pack("area_board", I, alpha=False)


# ------------------------------------------------------------------------------------------------- vehicles, containers, walls and towers

def area_yard():
    I = {}
    I["wall_1"] = stencil(768, 128, [("WALL 1 OF 1", 384, 64, 740, 104)], seed=101)
    I["other_side"] = stencil(768, 96, [("THIS IS THE OTHER SIDE", 384, 48, 744, 68)], seed=102)
    I["feel_watched"] = stencil(768, 96, [("PLEASE FEEL WATCHED.", 384, 48, 744, 72)], col=YELLOW, seed=103)
    I["tower_4"] = stencil(512, 96, [("TOWER 4 OF 3", 256, 48, 490, 74)], seed=104)

    def line_(s):
        s.text("NOWHERE LINE", 440, 78, f="stencil", col=BONE, box=(840, 130), jitter=0.2, track=0.03, brush=0.16)
        emblem(s, 944, 80, 70)
    I["nowhere"] = stencil(1024, 224, [("WE DELIVER THERE DAILY.", 440, 188, 760, 46)], seed=105, draw=line_)
    I["def_empty"] = stencil(1024, 144, [("DEFINITELY EMPTY", 512, 72, 1000, 116)], seed=106)
    I["no_knock"] = stencil(1024, 80, [("IF IT KNOCKS, DO NOT KNOCK BACK.", 512, 40, 1000, 54)], col=YELLOW, seed=107)
    I["end_open"] = stencil(640, 88, [("THIS END OPEN", 320, 44, 620, 66)], col=YELLOW, seed=108)
    I["end_open2"] = stencil(640, 88, [("SO IS THIS ONE", 320, 44, 620, 66)], col=YELLOW, seed=109)

    def jet(s):
        s.text("JET", 384, 130, f="stencil", col=BONE, box=(700, 230), jitter=0.2, track=0.06, brush=0.16)
    I["jet"] = stencil(768, 344, [("AN ORDINARY ONE. MOVE ALONG.", 384, 300, 740, 50, "stencil", YELLOW)], seed=110, draw=jet)

    def wash(s):
        s.text("LAUNDRY", 384, 86, f="stencil", col=BONE, box=(740, 140), jitter=0.2, track=0.04, brush=0.16)
    I["laundry"] = stencil(768, 224, [("(HONESTLY)", 384, 188, 420, 48)], seed=111, draw=wash)
    I["under_arrest"] = stencil(1024, 88, [("IF YOU CAN READ THIS, YOU ARE UNDER ARREST.", 512, 44, 1000, 48)], seed=112)
    I["no_overtaking"] = stencil(768, 112, [("NO OVERTAKING", 384, 56, 744, 84)], seed=113)
    I["touchpaper"] = stencil(1024, 144, [("LIGHT BLUE TOUCHPAPER.", 512, 44, 1000, 64), ("RETIRE. PREFERABLY TO THE COAST.", 512, 112, 900, 40)], col=INK, seed=114)
    I["mind_point"] = stencil(512, 88, [("MIND THE POINT", 256, 44, 490, 62)], col=INK, seed=115)
    I["gen_on"] = stencil(768, 144, [("DO NOT SWITCH OFF.", 384, 44, 740, 62), ("WE DON'T KNOW WHAT IT DOES.", 384, 108, 720, 42)], seed=116)
    I["max_load"] = stencil(512, 88, [("MAX. LOAD: 1 SECRET", 256, 44, 490, 54)], col=INK, seed=117)
    I["wipe_tyres"] = stencil(1024, 176, [("PLEASE WIPE YOUR TYRES", 512, 88, 1000, 104)], seed=118)
    I["looking"] = stencil(768, 88, [("IT IS LOOKING FOR YOU.", 384, 44, 744, 62)], col=YELLOW, seed=119)
    I["goes_round"] = stencil(768, 88, [("GOES ROUND. DO NOT ASK WHY.", 384, 44, 744, 56)], seed=120)
    I["no_climb"] = stencil(768, 144, [("DO NOT CLIMB.", 384, 44, 700, 62), ("THERE IS NOTHING UP THERE EITHER.", 384, 108, 740, 40)], col=YELLOW, seed=121)
    I["was_up"] = stencil(512, 88, [("THIS SIDE WAS UP", 256, 44, 490, 60)], seed=122)
    I["unload"] = stencil(512, 72, [("HANDLE WITH TONGS", 256, 36, 490, 50)], seed=123)

    s = sheet(192, 64, "#e8e4d6", 31)
    s.text("NOT US", 96, 33, f="stencil2", col=INK, box=(164, 38), jitter=0)
    s.draw(frame(3, 3, 189, 61, 5, 3), INK)
    I["plate_us"] = s

    s = sheet(1024, 256, "#39422f", 32, BONE)
    s.text("THANK YOU FOR NOT COMING", 512, 96, f="stencil2", col=BONE, box=(930, 78), jitter=0)
    s.text("YOU HAVE SEEN NOTHING. DRIVE SAFELY.", 512, 194, f="stencil2", col=YELLOW, box=(820, 34), jitter=0)
    I["b_thanks"] = aged(s, 3)
    s = sheet(768, 192, "#1f2321", 33, YELLOW)
    s.text("MY OTHER CAR IS A", 384, 62, f="stencil2", col=BONE, box=(620, 44), jitter=0)
    s.text("WEATHER BALLOON", 384, 130, f="stencil2", col=YELLOW, box=(660, 58), jitter=0)
    s.grime(0.15)
    I["b_sticker"] = s
    s = sheet(512, 192, "#e7e2d2", 34, RED)
    s.text("BE RIGHT BACK", 256, 66, f="stencil2", col=RED, box=(440, 50), jitter=0)
    s.text("(INVESTIGATING A LIGHT)", 256, 134, f="stencil2", col=INK, box=(430, 28), jitter=0)
    I["b_right_back"] = aged(s, 0)
    pack("area_yard", I)


# ------------------------------------------------------------------------------------------------- tunnel, shop, tank

def shade(patient, doctor, seed):
    """What the lamps inside the quarantine tunnel throw on its wall, 400 x 300 pixels for 2.9 x 2.2 m: somebody on a trolley, somebody with a
    syringe next to it. patient, doctor: "man" or "grey"."""
    s = Sign(400, 300, "#2a3338", seed)
    s.wob = 0.0
    C = "#222b30"
    P = lambda *a: s.draw(poly(a), C)
    L = lambda w, *a: s.draw(line(a, w), C)
    E = lambda x, y, rx, ry: s.draw(ellipse(x, y, rx, ry), C)
    top = 186                                                       # trolley
    P((86, top), (318, top), (318, top + 13), (86, top + 13))
    for x in (112, 292):
        L(7, (x, top + 6), (x, 284))
        E(x, 286, 10, 10)
    L(5, (112, 246), (292, 246))
    L(5, (352, 40), (352, 292))                                     # drip
    L(5, (330, 292), (374, 292))
    L(5, (340, 42), (364, 42))
    s.draw(rrect(338, 50, 366, 96, 7), C)
    L(3, (352, 96), (348, 140), (300, 158), (262, 168))
    if patient == "grey":
        E(116, 160, 39, 25)
        P((140, 144), (176, 160), (176, 178), (140, 176))
        P((160, 162), (212, 156), (262, 166), (308, 176), (308, 186), (160, 186))
        L(9, (300, 180), (312, 160))
    else:
        E(112, 164, 22, 21)
        P((88, 162), (92, 150), (98, 154), (92, 168))               # a nose, for what it is worth
        P((132, 160), (150, 150), (214, 146), (262, 160), (306, 168), (306, 186), (132, 186))
        P((292, 186), (296, 142), (312, 140), (310, 186))
        L(12, (196, 176), (204, 206), (196, 226))                   # an arm that has given up
    x = 214
    if doctor == "man":
        E(x, 38, 19, 23)
        P((x - 20, 36), (x - 25, 22), (x + 25, 22), (x + 20, 36))
        P((x - 8, 56), (x + 8, 56), (x + 34, 74), (x + 36, 190), (x + 30, 214), (x - 30, 214), (x - 36, 190), (x - 34, 74))
        L(15, (x - 24, 210), (x - 22, 286))
        L(15, (x + 22, 210), (x + 24, 286))
        P((x - 40, 292), (x - 14, 292), (x - 14, 280), (x - 26, 280))
        P((x + 12, 292), (x + 38, 292), (x + 34, 280), (x + 14, 280))
        L(17, (x - 28, 82), (x - 66, 96), (x - 60, 62))
        a = (x - 60, 56)
    else:
        P((x - 46, 26), (x - 32, 6), (x, -2), (x + 32, 6), (x + 46, 26), (x + 40, 52), (x + 16, 82), (x, 90), (x - 16, 82), (x - 40, 52))
        P((x - 5, 84), (x + 5, 84), (x + 20, 100), (x + 15, 190), (x - 15, 190), (x - 20, 100))
        L(10, (x - 9, 186), (x - 13, 290))
        L(10, (x + 9, 186), (x + 13, 290))
        L(9, (x - 17, 104), (x - 58, 116), (x - 62, 76))
        a = (x - 62, 70)
    L(12, a, (a[0] - 26, a[1] + 24))                                # syringe, the size nobody likes
    L(20, (a[0] - 6, a[1] + 6), (a[0] - 34, a[1] + 32))
    L(3, (a[0] - 34, a[1] + 32), (a[0] - 60, a[1] + 57))
    L(14, (x + 24, 90 if doctor == "man" else 108), (x + 50, 128), (x + 34, 142)) if doctor == "man" else L(9, (x + 17, 106), (x + 46, 134), (x + 34, 142))
    P((x + 20, 112), (x + 52, 118), (x + 44, 162), (x + 12, 156))   # clipboard
    s.decal(0.0, 20, 0.0)
    return s


def tee(line1, line2, col, ink, seed, face=False):
    """A shirt on its hanger."""
    s = Sign(256, 256, col, seed)
    s.wob = 0.0
    s.draw(poly([(84, 26), (108, 38), (148, 38), (172, 26), (250, 70), (222, 122), (194, 106), (196, 246), (60, 246), (62, 106), (34, 122), (6, 70)]), col)
    s.draw(line([(108, 38), (128, 46), (148, 38)], 5), INK)
    if face:
        s.draw(poly([(92, 98), (104, 80), (128, 72), (152, 80), (164, 98), (158, 122), (140, 146), (128, 152), (116, 146), (98, 122)]), ink)
        s.draw(poly([(100, 100), (120, 114), (122, 124), (108, 118)]), INK)
        s.draw(poly([(156, 100), (136, 114), (134, 124), (148, 118)]), INK)
        s.text(line1, 128, 184, f="stencil2", col=ink, box=(120, 24), jitter=0)
        s.text(line2, 128, 212, f="stencil2", col=ink, box=(120, 24), jitter=0)
    else:
        s.text(line1, 128, 112, f="stencil2", col=ink, box=(120, 34), jitter=0)
        s.text(line2, 128, 152, f="stencil2", col=ink, box=(120, 34), jitter=0)
    s.decal(0.0, 20, 0.0)
    return s


def area_odd():
    I = {}
    I["shade_1"] = smaller(shade("grey", "man", 1001), 0.9)
    I["shade_2"] = smaller(shade("man", "grey", 1002), 0.9)
    I["quarantine"] = stencil(1024, 256, [("QUARANTINE", 512, 92, 990, 150), ("FOR YOUR SAFETY. MOSTLY OURS.", 512, 214, 900, 50)], col=INK, seed=131)
    s = sheet(1024, 192, "#e8e4d6", 41, RED)
    s.text("DECONTAMINATION", 512, 70, f="stencil2", col=RED, box=(920, 72), jitter=0)
    s.text("PLEASE THINK CLEAN THOUGHTS.", 512, 146, f="stencil2", col=INK, box=(780, 34), jitter=0)
    I["b_decon"] = aged(s, 2)
    s = sheet(1024, 192, "#1f2321", 42, YELLOW)
    s.text("IF YOU STILL GLOW", 512, 66, f="stencil2", col=BONE, box=(880, 58), jitter=0)
    s.text("GO ROUND AGAIN.", 512, 136, f="stencil2", col=YELLOW, box=(720, 48), jitter=0)
    I["b_again"] = aged(s, 3)
    I["deliveries"] = stencil(1024, 256, [("DELIVERIES", 512, 92, 940, 144), ("VIA ROOF. AT SPEED.", 512, 212, 800, 58, "stencil", YELLOW)], seed=132)
    s = sheet(512, 288, "#b32a1d", 43, BONE)
    s.text("NO REFUNDS.", 256, 70, f="stencil2", col=BONE, box=(420, 48), jitter=0)
    s.text("NO RETURNS.", 256, 140, f="stencil2", col=BONE, box=(420, 48), jitter=0)
    s.text("NO WITNESSES.", 256, 214, f="stencil2", col=YELLOW, box=(430, 50), jitter=0)
    I["b_witnesses"] = aged(s, 2)
    s = sheet(512, 256, "#2f4f7a", 44, BONE)
    s.text("WE ACCEPT CASH, CARDS", 256, 82, f="stencil2", col=BONE, box=(430, 40), jitter=0)
    s.text("AND CATTLE.", 256, 164, f="stencil2", col=YELLOW, box=(400, 64), jitter=0)
    I["b_cattle"] = aged(s, 1)
    s = sheet(512, 192, "#39422f", 45, BONE)
    s.text("REAL MOON ROCK", 256, 66, f="stencil2", col=BONE, box=(430, 44), jitter=0)
    s.text("(FROM OUT THE BACK)", 256, 130, f="stencil2", col=YELLOW, box=(400, 30), jitter=0)
    I["b_rock"] = aged(s, 0)
    I["tee_1"] = smaller(tee("I SAW", "NOTHING", "#20262a", "#e8e1cb", 1011), 0.8125)
    I["tee_2"] = smaller(tee("PROBED", "AND PROUD", "#d8d2c0", "#5f9c2a", 1012, True), 0.8125)

    s = Sign(320, 512, "#8c9a86", 1013)                             # put your face here
    s.wob = 0.0
    G, D = "#87a06a", "#5d7548"
    s.draw(rrect(0, 0, 320, 512, 6), "#39506e")
    for x, y, r in ((40, 40, 3), (270, 60, 4), (90, 90, 2), (230, 24, 3), (290, 180, 3), (28, 190, 3), (60, 260, 2), (296, 280, 2)):
        s.draw(ellipse(x, y, r, r), BONE)
    s.draw(poly([(0, 420), (320, 396), (320, 512), (0, 512)]), "#8a6a45")
    s.draw(poly([(74, 120), (96, 62), (160, 38), (224, 62), (246, 120), (232, 178), (188, 232), (160, 244), (132, 232), (88, 178)]), G)
    s.draw(poly([(140, 232), (180, 232), (206, 268), (198, 400), (122, 400), (114, 268)]), G)
    s.draw(line([(122, 276), (70, 330), (52, 250)], 20), G)
    s.draw(line([(198, 276), (246, 336), (230, 380)], 20), G)
    for d in (-14, 0, 14):
        s.draw(line([(52, 252), (52 + d, 218)], 8), G)
    s.draw(line([(140, 396), (134, 470)], 24), G)
    s.draw(line([(180, 396), (186, 470)], 24), G)
    s.draw(line([(118, 300), (202, 300)], 5), D)
    s.text("GREETINGS FROM NOWHERE", 160, 492, f="stencil2", col=BONE, box=(292, 22), jitter=0)
    s.grime(0.14)
    y, x = np.mgrid[0:512, 0:320]
    s.alpha = np.where(((x - 160) / 47.0) ** 2 + ((y - 142) / 58.0) ** 2 < 1, 0.0, 1.0).astype(np.float32)
    I["cutout"] = smaller(s, 0.875)
    pack("area_odd", I)


# ------------------------------------------------------------------------------------------------- what the painter left behind

def paint():
    I = {}
    s = Sign(1000, 400, "#16283c", 1021)
    s.wob = 0.2
    G = "#a8f58c"
    for x, y, r in ((52, 60, 26), (948, 338, 30), (930, 66, 14), (70, 330, 12)):
        s.draw(star(x, y, r, r * 0.42), G)
    s.text("GLO-BRITE", 440, 128, f="stencil2", col=G, box=(650, 130), jitter=0)
    s.draw(ellipse(862, 150, 72, 72), G)
    s.text("No.", 862, 112, f="stencil2", col="#16283c", box=(70, 26), jitter=0)
    s.text("7", 862, 170, f="stencil2", col="#16283c", box=(90, 76), jitter=0)
    s.draw(rrect(40, 226, 960, 236, 4), G)
    s.text("STAYS ON ALL NIGHT.", 500, 282, f="stencil2", col=BONE, box=(800, 50), jitter=0)
    s.text("SO DO THE STAINS.", 500, 346, f="stencil2", col=BONE, box=(620, 38), jitter=0)
    s.grime(0.16)
    I["glo_side"] = s
    s = Sign(1000, 400, "#3a74b4", 1022)
    s.wob = 0.2
    for x, y, k in ((104, 78, 0.9), (640, 350, 0.8), (900, 58, 0.7)):
        for dx, dy, r in ((-46, 8, 30), (0, -8, 42), (48, 6, 32), (0, 18, 34), (-24, 18, 28), (26, 18, 28)):
            s.draw(ellipse(x + dx * k, y + dy * k, r * k, r * k * 0.8), "#c9dcec")
    s.text("SKY", 320, 204, f="stencil2", col=BONE, box=(500, 240), jitter=0, shadow="#1d3f63", sh=(7, 7))
    s.text("1 COAT", 774, 148, f="stencil2", col="#16283c", box=(360, 92), jitter=0)
    s.text("(it isn't)", 786, 258, f="hand", col="#fff6dc", box=(350, 118), jitter=0.4, brush=0.2)
    s.grime(0.16)
    I["sky_side"] = s
    I["sky_dept"] = stencil(1000, 84, [("PROPERTY OF THE SKY DEPARTMENT", 500, 42, 980, 54)], seed=141)
    I["stir"] = stencil(1000, 84, [("STIR UNTIL IT LOOKS LIKE WEATHER", 500, 42, 980, 54)], seed=142)
    pack("paint", I)


# ------------------------------------------------------------------------------------------------- things that shine

def area_lit():
    I = {}
    G, A, K = "#58ff86", "#ffb43a", "#04130a"

    def Screen(w, h, base, seed):
        q = Sign(w, h, base, seed)
        q.wob = 0.0
        return q

    def glow(s, r=5, k=0.55):
        b = np.stack([ndi.gaussian_filter(s.im[..., c], r) for c in range(3)], 2)
        s.im = np.clip(s.im + b * k, 0, 1)
        yy = np.arange(s.h)[:, None, None]
        s.im *= 0.86 + 0.14 * (yy % 3 > 0)
        return s
    s = Screen(384, 384, K, 901)                                    # radar scope
    for r in (170, 116, 62):
        s.draw(lambda d, k, r=r: d.ellipse([(192 - r) * k, (192 - r) * k, (192 + r) * k, (192 + r) * k], outline=255, width=2 * k), G, op=0.55)
    for a in range(0, 180, 30):
        s.draw(line([(192 - 170 * math.cos(math.radians(a)), 192 - 170 * math.sin(math.radians(a))), (192 + 170 * math.cos(math.radians(a)), 192 + 170 * math.sin(math.radians(a)))], 1.2), G, op=0.35)
    yy, xx = np.mgrid[0:384, 0:384] - 192.0
    ang, R = np.arctan2(yy, xx), np.hypot(xx, yy)
    sweep = np.clip(1 - ((ang + 0.9) % (2 * math.pi)) / 1.3, 0, 1) * (R < 170)
    s.im += (sweep ** 1.6)[..., None] * rgb(G) * 0.6
    for x, y, r in ((250, 120, 9), (92, 236, 5), (118, 262, 5), (142, 240, 5), (276, 286, 4)):
        s.draw(ellipse(x, y, r * 1.8, r * 0.8), G)
    s.draw(ellipse(250, 113, 7, 6), G)
    s.text("?", 284, 98, f="stencil2", col=G, box=(30, 22), jitter=0)
    I["l_radar"] = glow(s)

    s = Screen(384, 256, K, 902)
    s.text("OBJECT: UNIDENTIFIED", 20, 34, f="stencil2", col=G, box=(330, 18), anchor="lm", jitter=0)
    s.text("STILL UNIDENTIFIED", 20, 66, f="stencil2", col=G, box=(300, 18), anchor="lm", jitter=0)
    s.text("GIVEN UP IDENTIFYING", 20, 98, f="stencil2", col=G, box=(330, 18), anchor="lm", jitter=0)
    s.draw(line([(20 + i * 6, 190 + 34 * math.sin(i * 0.35) * math.exp(-((i - 30) / 16) ** 2)) for i in range(58)], 3), G)
    s.draw(rrect(20, 228, 34, 240, 0), G)
    I["l_text"] = glow(s)

    s = Screen(384, 256, "#170b02", 903)                            # three clocks
    for i, (t, h, m) in enumerate((("HERE", 3, 12), ("LONDON", 11, 12), ("THEM", 7, 66))):
        x = 68 + i * 124
        s.draw(lambda d, k, x=x: d.ellipse([(x - 50) * k, 40 * k, (x + 50) * k, 140 * k], outline=255, width=5 * k), A)
        for j in range(13 if i == 2 else 12):
            a = 2 * math.pi * j / (13 if i == 2 else 12)
            s.draw(line([(x + 38 * math.sin(a), 90 - 38 * math.cos(a)), (x + 44 * math.sin(a), 90 - 44 * math.cos(a))], 3), A)
        for L, a, w in ((24, h / 12, 6), (36, m / 60, 4)):
            s.draw(line([(x, 90), (x + L * math.sin(2 * math.pi * a), 90 - L * math.cos(2 * math.pi * a))], w), A)
        s.text(t, x, 188, f="stencil2", col=A, box=(100, 22), jitter=0)
    I["l_clocks"] = glow(s, 4)

    s = Screen(384, 128, "#120605", 904)
    r = np.random.default_rng(4)
    for j in range(4):
        for i in range(12):
            c = (G, A, "#ff3b24", "#e8f4ff", "#2a2a26")[r.choice(5, p=[0.3, 0.25, 0.12, 0.08, 0.25])]
            s.draw(rrect(12 + i * 30.5, 10 + j * 29, 34 + i * 30.5, 28 + j * 29, 3), c)
    I["l_buttons"] = glow(s, 3, 0.4)

    s = Screen(384, 128, "#2a0603", 905)
    s.text("DO NOT PRESS", 192, 40, f="stencil2", col="#ff5a3a", box=(340, 34), jitter=0)
    s.text("AGAIN", 192, 94, f="stencil2", col="#ff5a3a", box=(150, 28), jitter=0)
    I["l_press"] = glow(s, 4)
    s = Screen(384, 128, "#2a0603", 906)
    s.text("ON AIR", 192, 48, f="stencil2", col="#ff6a48", box=(330, 58), jitter=0)
    s.text("NO AIR", 192, 106, f="stencil2", col="#ff6a48", box=(120, 18), jitter=0)
    I["l_on_air"] = glow(s, 5)
    s = Screen(384, 128, "#032212", 907)
    s.text("WAY OUT", 160, 64, f="stencil2", col="#b8ffd0", box=(270, 50), jitter=0)
    s.draw(poly([(344, 22), (374, 60), (354, 60), (354, 106), (334, 106), (334, 60), (314, 60)]), "#b8ffd0")
    I["l_way_out"] = glow(s, 4, 0.4)
    s = Screen(64, 64, "#e8f6ff", 908)                            # flat light box
    I["l_white"] = s
    s = Screen(384, 128, "#02120c", 909)
    s.text("-196 °C", 120, 44, f="stencil2", col=G, box=(200, 36), jitter=0)
    s.text("KENNETH: ASLEEP", 192, 98, f="stencil2", col=G, box=(340, 24), jitter=0)
    I["l_cryo"] = glow(s, 3)
    s = Screen(384, 192, "#10060a", 910)
    s.text("OPEN", 192, 66, f="stencil2", col="#ff4fa8", box=(300, 70), jitter=0)
    s.text("TO INTERPRETATION", 192, 148, f="stencil2", col="#58e0ff", box=(340, 26), jitter=0)
    I["l_open"] = glow(s, 6, 0.7)
    pack("area_lit", I, 1024, alpha=False)


# ------------------------------------------------------------------------------------------------- the sky

def moon_sky():
    """46 m wide, 18.85 m along the curve (0 = the edge of the stage). Painted on plywood by people who had been told not to ask."""
    w, h = 2048, 839
    s = Sign(w, h, "#07080d", 950)
    s.wob = 0.5
    pm = w / 46.0
    Y = lambda m: h - m * pm                                      # metres up the curve to pixels
    s.im *= (0.75 + 0.9 * noise(w, h, 60, 1, 4, (6, 1)))[..., None]
    r = np.random.default_rng(12)
    m = s.blank()
    from PIL import ImageDraw
    d = ImageDraw.Draw(m)
    for i in range(620):                                          # stars: dabs of a small brush, none of them round
        x, y = r.uniform(0, w), r.uniform(0, Y(3.0))
        q = 1.0 + 2.6 * r.random() ** 5
        d.ellipse([(x - q) * 2, (y - q * r.uniform(0.8, 1.2)) * 2, (x + q) * 2, (y + q) * 2], fill=int(r.uniform(110, 255)))
    s.paint(m, "#f2efe2", 0.95, 0.3, 0.2)
    for x, y, k in ((300, 210, 15), (1330, 120, 18), (1720, 330, 12), (640, 420, 11), (1010, 250, 10)):     # the big ones have points, as is well known
        s.draw(star(x, y, k, k * 0.22, 4), "#f6f2e0")
    ex, ey, R = 1470, 300, 148                                    # Earth, from memory
    s.draw(ellipse(ex, ey, R + 5, R + 5), "#a9c6da", op=0.5)
    s.draw(ellipse(ex, ey, R, R), "#1f4f8c")
    land = noise(w, h, 74, 77, 4)
    yy, xx = np.mgrid[0:h, 0:w]
    disc = np.hypot(xx - ex, yy - ey) < R - 2
    s.paint(((land > 0.56) & disc).astype(np.float32), "#6d7a3a", 0.95, 0.3, 0.3)
    s.paint(((noise(w, h, 50, 79, 4, (2.6, 0.7)) > 0.63) & disc).astype(np.float32), "#e9e7dd", 0.9, 0.3, 0.6)
    s.draw(lambda dr, k: dr.arc([(ex - 26) * k, (ey - 62) * k, (ex + 14) * k, (ey - 12) * k], 150, 420, fill=255, width=7 * k), "#6d7a3a")      # England, larger than life
    night = np.clip(((xx - ex) * 0.86 + (yy - ey) * 0.5) / R * 1.5 - 0.25, 0, 0.9) * disc
    s.im *= (1 - night)[..., None]
    s.text("(home)", ex + 6, ey + R + 30, f="hand", col="#7d8794", box=(100, 18), jitter=1.0)
    for base, amp, col, sd, cell in ((3.4, 1.5, "#4b4d52", 5, 210), (2.2, 0.9, "#74757a", 6, 130), (1.1, 0.5, "#9b9b9f", 7, 90)):     # hills, each row lighter
        n = noise(w, 8, cell, sd, 4)[4]
        top = Y(base + (n - 0.5) * amp * 3.0)
        a = sstep(-1.2, 1.2, yy - top[None, :])
        s.paint(a, col, 0.97, 0.22, 0.2, (12, 1))
        edge = np.exp(-((yy - top[None, :] - 4) / 4.5) ** 2)
        s.im += edge[..., None] * 0.13
    fade = np.clip((yy - Y(0.8)) / (0.8 * pm), 0, 1)[..., None]
    s.im = s.im * (1 - fade) + rgb("#a3a3a6") * fade
    for i in range(1, 10):                                        # sheets of plywood under it
        x = int(i * w / 10)
        s.im[:, x:x + 2] *= 0.55
        s.im[:, x + 2:x + 3] *= 1.25
    for q in (4.9, 9.8, 14.7):
        y = int(Y(q))
        s.im[y:y + 2] *= 0.55
    s.chips(0.012, "#8a6a42", "#a88454", 60, edge=0.2)
    drip = noise(w, h, 9, 81, 3, (0.4, 20))
    s.im *= (1 - 0.16 * sstep(0.62, 0.8, drip))[..., None]
    s.text("SKY (NIGHT)", w - 22, h - 26, f="stencil2", col="#5a5b60", box=(150, 14), anchor="rm", jitter=0)
    s.save("moon_sky")


# ------------------------------------------------------------------------------------------------- boards of the named jumps

W, H = 1024, 512
SKULLS = {"jump_" + j["id"]: j["skulls"] for j in json.load(open(os.path.join(ROOT, "game", "maps", "area", "layout.json")))["jumps"]}


def skull(s, x, y, k, col=BONE, hole=INK):
    """Cut out of tin like the letters: a bridge through the middle holds it together."""
    s.draw(ellipse(x, y - 0.12 * k, 0.5 * k, 0.46 * k), col)
    s.draw(rrect(x - 0.27 * k, y + 0.12 * k, x + 0.27 * k, y + 0.52 * k, 0.05 * k), col)
    for e in (-1, 1):
        s.draw(ellipse(x + e * 0.20 * k, y - 0.05 * k, 0.13 * k, 0.15 * k), hole)
        s.draw(line([(x + e * 0.10 * k, y + 0.34 * k), (x + e * 0.10 * k, y + 0.54 * k)], 0.045 * k), hole)
    s.draw(line([(x, y - 0.6 * k), (x, y + 0.56 * k)], 0.05 * k), hole)


def tin(base, seed):
    s = Sign(W, H, base, seed)
    s.wob = 0.35
    s.im *= (0.95 + 0.10 * noise(W, H, 120, seed, 3))[..., None]
    return s


def tape(s, y0, y1, a=YELLOW, b=INK, w=46):
    s.draw(rrect(0, y0, W, y1, 0), b)
    d = y1 - y0
    for i in range(-2, int(W / (2 * w)) + 3):
        x = i * 2 * w
        s.draw(poly([(x, y1), (x + w, y1), (x + w + d, y0), (x + d, y0)]), a)


def done(s, name, fade=0.10):
    s.fade(fade, to="#bdb9a8")
    s.chips(0.035, "#4a443b", "#8f8e88", 34, edge=0.5)
    s.scratches(9)
    s.bullets(3, 6)
    s.bolts([(x, y) for x in (30, 512, 994) for y in (24, 488)], 6)
    s.rust(0.5, length=0.18)
    s.grime(0.28)
    s.save(name)


def jump(name, title, sub, base=OLIVE, col=BONE, subcol=YELLOW, seed=1, extra=None, foot=YELLOW):
    """One or two lines of title, a remark, the skulls, hazard tape along the bottom."""
    s = tin(base, 960 + seed)
    tape(s, H - 58, H, foot)
    dark = "#%02x%02x%02x" % tuple(int(v * 255 * 0.45) for v in rgb(base))
    if len(title) == 1:
        s.text(title[0], 512, 130, f="stencil", col=col, box=(940, 150), jitter=0.2, track=0.02)
        y = 278
    else:
        s.text(title[0], 512, 86, f="stencil", col=col, box=(940, 98), jitter=0.2, track=0.02)
        s.text(title[1], 512, 214, f="stencil", col=col, box=(940, 98), jitter=0.2, track=0.02)
        y = 316
    n = SKULLS[name]
    k = 84 if len(title) == 1 else 72
    ys = 392 if len(title) == 1 else 400
    s.text(sub, 512, y, f="stencil2", col=subcol, box=(920, 46), jitter=0.1)
    for i in range(5 if n > 4 else 4):                            # as many filled as the jump is bad for you
        skull(s, 512 + (i - (2 if n > 4 else 1.5)) * k * 1.4, ys, k, col if i < n else dark, base)
    if extra:
        extra(s)
    s.points += [(x, 24, 0.5) for x in (30, 512, 994)]
    done(s, name)


def jump_gap():
    jump("jump_gap", ["MIND THE GAP"], "IT DOES NOT MIND YOU.", "#8e2218", BONE, YELLOW, 1)


def jump_roof():
    jump("jump_roof", ["EXIT THROUGH", "THE ROOF"], "THE DOORS ARE FOR OFFICERS.", OLIVE, BONE, YELLOW, 2)


def jump_call():
    jump("jump_call", ["LONG DISTANCE", "CALL"], "CHARGES REVERSED.", "#2b3f63", BONE, YELLOW, 3)


def jump_waiting():
    jump("jump_waiting", ["CALL WAITING"], "YOUR LIFE IS IMPORTANT TO US.", "#e2dcc8", INK, "#8e2218", 4)


def jump_dealer():
    jump("jump_dealer", ["TAKE ME TO", "YOUR DEALER"], "WE COME IN PIECES.", "#1f2622", "#a9e04a", BONE, 5)


def jump_smoking():
    jump("jump_smoking", ["NO SMOKING"], "FLYING OVER THE FUEL IS FINE.", "#e2dcc8", "#8e2218", INK, 6)


def jump_countdown():
    jump("jump_countdown", ["COUNTDOWN"], "THREE. TWO. ONE. SORRY.", "#d39d1a", INK, "#8e2218", 7, foot=BONE)


def jump_step():
    jump("jump_step", ["ONE SMALL STEP"], "TAKE 47. PLEASE LAND IN SHOT.", "#22252b", BONE, YELLOW, 8)


def jump_leap():
    jump("jump_leap", ["GIANT LEAP"], "NO WIRES. NO INSURANCE.", "#22252b", YELLOW, BONE, 9)


def jump_landing():
    jump("jump_landing", ["CLEARED FOR", "LANDING"], "THE TOWER WOULD RATHER YOU DIDN'T.", "#8e2218", BONE, YELLOW, 10)


def jump_landing_site():
    jump("jump_landing_site", ["SOFT LANDING"], "SOFTNESS NOT GUARANTEED.", OLIVE, BONE, YELLOW, 11)


def jump_washboard():
    jump("jump_washboard", ["WASHBOARD"], "HOLD ON TO YOUR TEETH.", "#2f4a38", BONE, YELLOW, 12)


ALL = {n: f for n, f in list(globals().items()) if n in ("area_stencil", "area_board", "area_yard", "area_odd", "paint", "area_lit", "moon_sky") or (n.startswith("jump_") and callable(f))}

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
        names = [n for n in (a or list(ALL)) if n.startswith("jump_")]
        sh = Image.new("RGB", (3 * 520, math.ceil(len(names) / 3) * 264), "#101010")
        for i, n in enumerate(names):
            sh.paste(Image.open(os.path.join(OUT, n + ".png")).convert("RGB").resize((512, 256), Image.LANCZOS), (4 + i % 3 * 520, 4 + i // 3 * 264))
        sh.save(out, quality=88)
