"""Paints the horde characters' textures. venv: python crowd_paint.py shambler_a [...]"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import crowd, noise as nz, paint as pt, skel  # noqa
from lib.crowd import cw
from lib.paint import (BONE, DIRT, DRY, DUST, WET, blood_col, decal, drip, grime, leather, living_skin, muscle, recolour, rotten_skin, rust, scratches,
                       skin_relief, splash, steel, strands, text_mask, weave, wood, worn, wound)

SYS = pack("makehuman_system_assets")


def skin_png(folder):
    d = SYS / "skins" / folder
    if not d.exists():
        d = next(q for n in ("skins01", "skins02", "skins03") for q in [pack(n) / "skins" / folder] if q.exists())
    return str(max([f for f in d.iterdir() if f.suffix.lower() in (".png", ".jpg", ".jpeg") and "normal" not in f.name.lower() and "spec" not in f.name.lower()
                    and "bump" not in f.name.lower()], key=lambda f: f.stat().st_size))


def dead_eyes(c, iris=(0.50, 0.52, 0.42), glow=0.0):
    m = c.mask("eyes")
    if not m.any():
        return
    i, b, uv = c.hit["eyes"][1:]
    P = c.P[m]
    for s in ("Left", "Right"):
        e = c.J[s + "Eye"]
        k = np.sign(P[:, 0]) == np.sign(e[0])
        d = P[k] - e
        r = np.linalg.norm(d[:, [0, 2]], axis=1) / 0.0125
        front = d[:, 1] > 0
        white = np.array([0.42, 0.36, 0.25]) * (0.8 + 0.4 * nz.fbm01(P[k], 160, 3, 0.6, 3)[:, None])
        col = np.where((r < 0.47)[:, None] & front[:, None], np.asarray(iris), white)
        col = np.where((r < 0.17)[:, None] & front[:, None], np.array([0.10, 0.10, 0.09]), col)
        edge = smoothstep(0.40, 0.47, r) * smoothstep(0.55, 0.47, r)
        col = col * (1 - 0.7 * edge[:, None])
        red = smoothstep(0.6, 1.0, r) * smoothstep(0.7, 0.95, nz.ridged(P[k], 210, 2, 0.5, 5))
        col = col * (1 - 0.8 * red[:, None]) + np.array([0.25, 0.02, 0.02]) * 0.8 * red[:, None]
        q = np.nonzero(m)[0][k]
        c.alb[q] = col
        c.rough[q] = 0.22
        c.ao[q] = np.maximum(c.ao[q], 0.75)


def rotten_teeth(c):
    m = c.mask("teeth")
    if not m.any():
        return
    P = c.P[m]
    l = pt.lum(c.alb[m])
    red = c.alb[m][:, 0] / (c.alb[m][:, 1] + 1e-3)
    gum = smoothstep(1.35, 1.9, red)
    ivory = np.array([0.40, 0.30, 0.15]) * (0.55 + 0.75 * nz.fbm01(P, 90, 3, 0.6, 4))[:, None]
    col = ivory * (1 - gum[:, None]) + np.array([0.10, 0.018, 0.016]) * gum[:, None]
    c.alb[m] = col
    c.rough[m] = 0.35
    c.ao[m] = np.maximum(c.ao[m], 0.55)


def mouth_and_sockets(c, strength=1.0, eye_dark=0.8):
    """Blackened eye sockets, bloody lips, dark mouth cavity."""
    J = c.J
    sk = c.mask("skin").astype(float)
    for s in ("Left", "Right"):
        d = (c.P - (J[s + "Eye"] + [0, 0.012, -0.004])) / np.array([0.030, 0.05, 0.025])
        r = np.linalg.norm(d, axis=1) + 0.25 * nz.fbm(c.P, 40, 3, 0.6, 7)
        c.over(smoothstep(1.35, 0.35, r) * eye_dark * sk, np.array([0.035, 0.016, 0.018]))
    lips = c.x.get("g_lips", np.zeros(len(c.P))) * sk
    c.over(lips * 0.6 * strength, np.array([0.055, 0.026, 0.024]), rough=0.5)
    inside = smoothstep(0.30, 0.10, c.ao) * sk * (cw(c, "Head", "Jaw") > 0.6)
    c.over(inside * 0.95, np.array([0.020, 0.003, 0.003]), rough=0.4)


def hair_paint(c, col=(0.030, 0.022, 0.016), cover=0.9, patchy=0.4, line=0.0, seed=41, stubble=0.0):
    """Matted hair painted on the scalp, optionally stubble on the jaw."""
    sk = c.mask("skin").astype(float)
    J = c.J
    sc = c.x.get("g_scalp", np.zeros(len(c.P)))
    P = c.P
    strand = nz.fbm(P, 130, 3, 0.6, seed, scale=(1.0, 0.35, 0.25))
    a = smoothstep(0.25, 0.75, sc + 0.25 * nz.fbm(P, 38, 3, 0.6, seed + 1))
    a = a * (1 - patchy * smoothstep(0.0, 0.5, nz.fbm(P, 16, 3, 0.55, seed + 2)))
    c.over(a * cover * sk, np.asarray(col) * (1 + 0.8 * strand[:, None]), rough=0.75)
    c.relief(lambda q: 0.0010 * nz.fbm(q, 150, 2, 0.6, seed, scale=(1.0, 0.3, 0.2)), a * sk)
    if stubble > 0:
        head = J["Head"]
        z = P[:, 2] - (head[2] - 0.010)
        k = smoothstep(0.012, -0.018, z) * smoothstep(-0.115, -0.085, z) * smoothstep(0.02, 0.06, P[:, 1] - head[1] + 0.03) * cw(c, "Head", "Jaw")
        lip = c.x.get("g_lips", np.zeros(len(P)))
        k = k * (1 - lip) * sk
        dots = smoothstep(0.1, 0.8, nz.fbm(P, 420, 2, 0.6, seed + 4))
        c.over(k * stubble * (0.5 + 0.5 * dots), np.asarray(col) * 1.5, rough=0.75)


HANDS = ["%s%s" % (s, b) for s in ("Left", "Right") for b in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*", "Little*")]


def start(cid, skin):
    c = crowd.canvas(cid)
    if skin and "skin" in c.names:
        for hp in c.d["high"]["skin"]:
            hp.mat["diffuse"] = skin_png(skin)
    crowd.transfer_all(c)
    return c


def fm(c, *names):
    """Float mask of the parts that exist."""
    return c.mask(*[n for n in names if n in c.names]).astype(float)


def ahead(c, m, y=0.0):
    """Only the front half of a mask."""
    return m * smoothstep(y - 0.015, y + 0.045, c.P[:, 1])


def bloody_hands(c, S, amount=0.9, seed=31):
    n = smoothstep(-0.25, 0.35, nz.fbm(c.P, 16, 4, 0.6, seed))
    c.over(cw(c, *HANDS) * (0.40 + 0.5 * n) * S * amount, blood_col(c.P, 0.75, seed + 1), rough=0.5)


def bloody_mouth(c, S, r=0.040, length=0.13, seed=21, dry=0.7, amount=0.9):
    """Something was eaten without cutlery: dark, patchy, thicker at one corner and off the chin."""
    mo = c.J["Jaw"] + np.array([0, 0.095, -0.045])
    sg = 1 if seed % 2 else -1
    P = c.P
    br = smoothstep(-0.10, 0.22, nz.fbm(nz.warp(P, 40, 0.010, seed), 75, 4, 0.62, seed + 3))
    fine = smoothstep(0.02, 0.30, nz.fbm(P, 210, 3, 0.6, seed + 4))
    m = S * np.clip(0.10 + 0.90 * br - 0.40 * fine, 0, 1)
    splash(c, mo + [0.012 * sg, 0, -0.018], r * 0.88, amount * 0.92, seed, (1.05, 1, 0.80), only=m, dry=dry * 0.75)
    drip(c, mo + [0.016 * sg, 0, -0.018], r * 0.42, length, seed + 1, only=ahead(c, S, 0.03), dry=dry * 0.8)
    drip(c, mo + [-0.014 * sg, 0, -0.022], r * 0.30, length * 0.6, seed + 2, only=ahead(c, S, 0.03), dry=dry)


def ragged_edges(c, m, amount=0.7, col=(0.030, 0.021, 0.016)):
    c.over(np.clip(c.x.get("edge", np.zeros(len(c.P))), 0, 1) * m * amount, np.array(col))


def stains(c, m, col, amount=0.5, freq=7, seed=41):
    """Tide marks: sweat, bile, things best left unnamed."""
    n = nz.fbm(nz.warp(c.P, 9, 0.03, seed), freq, 3, 0.55, seed + 1)
    ring = smoothstep(0.10, 0.17, n) * smoothstep(0.30, 0.18, n)
    fill = smoothstep(0.10, 0.25, n) * 0.55
    c.over(np.maximum(ring, fill) * amount * m, np.asarray(col))


# ================================================================ shamblers
def paint_shambler_a():
    c = start("shambler_a", "old_caucasian_male")
    J = c.J
    S, sh, je, bo = (fm(c, n) for n in ("skin", "shirt", "jeans", "shoes"))
    sk = c.mask("skin")
    rotten_skin(c, sk, seed=3)
    skin_relief(c, S)
    hair_paint(c, stubble=0.5)
    mouth_and_sockets(c)
    m = c.mask("shirt")
    recolour(c, m, (0.150, 0.165, 0.172), keep=1.2)
    q = c.P[m]
    chk = 0.5 * (np.abs((q[:, 0] * 26) % 1 - 0.5) < 0.09) + 0.5 * (np.abs((q[:, 2] * 26) % 1 - 0.5) < 0.09)
    c.alb[m] *= (1 - 0.38 * chk)[:, None]
    recolour(c, c.mask("jeans"), (0.036, 0.043, 0.058))
    recolour(c, c.mask("shoes"), (0.026, 0.019, 0.015))
    recolour(c, c.mask("hair"), (0.022, 0.016, 0.011), keep=1.3)
    c.rough[c.mask("hair")] = 0.55
    strands(c, c.mask("locks"), (0.024, 0.017, 0.012), seed=52, greasy=0.1, rough=0.65, relief=0.6)
    cloth = sh + je
    weave(c, cloth)
    worn(c, je, 0.5)
    worn(c, sh, 0.35)
    c.rough[c.mask("shoes")] = 0.6
    grime(c, sh, 0.60, seed=11)
    grime(c, je, 0.50, seed=12, ground=0.45)
    grime(c, bo, 0.45, seed=13, ground=0.16)
    grime(c, S, 0.30, seed=14, ground=0.2)
    ck = J["Head"] + [-0.052, 0.082, -0.052]
    wound(c, ck, 0.024, axis=(0, 0.3, 1), seed=5, only=S, depth=0.004)
    fa = J["LeftLowerArm"] * 0.45 + J["LeftHand"] * 0.55
    wound(c, fa + [-0.03, -0.01, 0.015], 0.055, axis=J["LeftHand"] - J["LeftLowerArm"], seed=6, only=S * cw(c, "LeftLowerArm", "LeftHand"), squash=(1, 1, 1.1), bone=True)
    wound(c, J["Neck"] + [0.055, 0.02, 0.012], 0.042, axis=(0, 0, 1), seed=8, only=S)
    wound(c, J["RightLowerArm"] + [0.02, 0.03, 0.02], 0.045, axis=J["RightLowerArm"] - J["RightUpperArm"], seed=18, only=S * cw(c, "RightUpperArm", "RightLowerArm"))
    wound(c, np.array([-0.085, 0.13, J["Spine"][2] + 0.075]), 0.060, axis=(1, 0, 0.2), seed=9, only=S, squash=(1, 1.6, 1.1), depth=0.008)
    bloody_mouth(c, S)
    chest = np.array([0.01, 0.12, J["UpperChest"][2] + 0.045])
    splash(c, chest, 0.125, 0.92, 23, (1.0, 1.4, 1.35), only=ahead(c, sh), dry=0.75)
    drip(c, chest + [0.02, 0, -0.04], 0.10, 0.34, 24, only=ahead(c, sh), dry=0.8)
    splash(c, np.array([-0.085, 0.12, J["Spine"][2] + 0.03]), 0.10, 0.9, 25, (1.1, 1.5, 1.2), only=ahead(c, cloth), dry=0.7)
    drip(c, np.array([-0.09, 0.12, J["Hips"][2] + 0.06]), 0.07, 0.42, 26, only=ahead(c, cloth), dry=0.8)
    bloody_hands(c, S)
    splash(c, J["RightLowerLeg"] + [0, 0.06, -0.21], 0.07, 0.85, 33, only=np.clip(je + S, 0, 1))
    ragged_edges(c, cloth)
    rotten_teeth(c)
    dead_eyes(c)
    crowd.write_maps(c, double_sided=True, notes="Shambler, man in a torn shirt")


def paint_shambler_b():
    c = start("shambler_b", "middleage_caucasian_female")
    J, P = c.J, c.P
    S, D = fm(c, "skin"), fm(c, "dress")
    rotten_skin(c, c.mask("skin"), base=(0.285, 0.280, 0.235), blotch=(0.120, 0.078, 0.110), seed=23, veins=0.75)
    skin_relief(c, S)
    hair_paint(c, col=(0.034, 0.024, 0.014), patchy=0.15)
    mouth_and_sockets(c, eye_dark=0.92)
    # diner uniform: washed-out turquoise, white trim, apron
    recolour(c, c.mask("dress"), (0.060, 0.150, 0.142), keep=1.2)
    white = np.array([0.40, 0.385, 0.335])
    zn = J["Neck"][2]
    col = smoothstep(0.175, 0.165, np.linalg.norm((P - [0, 0.0, zn - 0.01]) / [1, 1, 1.25], axis=1))
    el = lambda s: norm(J[s + "LowerArm"] - J[s + "UpperArm"])
    cuff = sum(smoothstep(0.012, 0.0, np.abs((P - J[s + "LowerArm"]) @ el(s) + 0.085) - 0.018) * cw(c, s + "UpperArm", s + "LowerArm") for s in ("Left", "Right"))
    zw = J["Spine"][2] + 0.065
    wid = 0.120 + 0.035 * smoothstep(zw, zw - 0.30, P[:, 2])
    frill = 0.008 * np.sin(np.arctan2(P[:, 0], P[:, 2] - zw + 0.16) * 60)
    ap = smoothstep(0.004, -0.004, np.abs(P[:, 0]) - wid - frill) * smoothstep(0.004, -0.004, zw - 0.33 + 0.4 * P[:, 0] ** 2 - P[:, 2]) * (P[:, 2] < zw) * (P[:, 1] > 0.02)
    tie = smoothstep(0.004, -0.002, np.abs(P[:, 2] - zw) - 0.020)
    trim = np.clip(np.maximum.reduce([col, cuff, ap, tie]), 0, 1) * D
    l = pt.lum(c.alb)
    fold = np.clip(l / 0.13, 0.45, 1.5)
    c.over(trim, white * fold[:, None])
    edge = smoothstep(0.009, 0.002, np.abs(np.abs(P[:, 0]) - wid - frill)) * (P[:, 2] < zw) * (P[:, 2] > zw - 0.33) * (P[:, 1] > 0.02)
    c.over(edge * D * 0.45, np.array([0.03, 0.03, 0.028]))
    for k in range(4):
        c.over(smoothstep(0.0085, 0.0065, np.linalg.norm(P - [0.0, 0, 0] - [0, 1, 0] * P * 1.0 - [0, 0, zw + 0.055 + 0.052 * k], axis=1)) * D * (P[:, 1] > 0), white * 0.8, rough=0.4)
    tag = (np.abs(P[:, 0] + 0.085) < 0.026) & (np.abs(P[:, 2] - J["UpperChest"][2] + 0.0) < 0.010) & (P[:, 1] > 0)
    c.over(tag * D, np.array([0.35, 0.33, 0.27]), rough=0.35)
    weave(c, D)
    worn(c, D, 0.3)
    recolour(c, c.mask("shoes"), (0.23, 0.22, 0.19))
    grime(c, D, 0.58, seed=111)
    grime(c, fm(c, "shoes"), 0.75, seed=113, ground=0.12)
    grime(c, S, 0.42, seed=114, ground=0.55, dust_amount=0.35)
    stains(c, D, (0.085, 0.070, 0.035), 0.35, seed=115)
    strands(c, c.mask("locks"), (0.044, 0.031, 0.019), seed=152, greasy=0.25, rough=0.62, grey=0.10, relief=0.7)
    # throat torn out, shoulder chewed, calf stripped
    wound(c, J["Neck"] + [-0.030, 0.045, 0.030], 0.046, axis=(0, 0, 1), seed=125, only=S, depth=0.008)
    wound(c, J["RightUpperArm"] + [0.055, 0.02, 0.0], 0.060, axis=el("Right"), seed=126, only=S * cw(c, "RightUpperArm", "RightShoulder"), bone=True)
    cf = J["LeftLowerLeg"] * 0.55 + J["LeftFoot"] * 0.45
    wound(c, cf + [-0.03, 0.03, 0.0], 0.060, axis=(0, 0, 1), seed=127, only=S * cw(c, "LeftLowerLeg"), squash=(1, 1, 1.9), bone=True, ragged=0.45)
    bloody_mouth(c, S, 0.045, 0.16, 121)
    thr = np.array([-0.02, 0.10, J["UpperChest"][2] + 0.03])
    splash(c, thr, 0.112, 0.95, 123, (0.90, 1.6, 1.25), only=ahead(c, D), dry=0.42)
    drip(c, thr + [0, 0, -0.05], 0.075, 0.36, 124, only=ahead(c, D), dry=0.50)
    splash(c, np.array([0.05, 0.14, J["Hips"][2] - 0.10]), 0.070, 0.85, 128, (1.1, 1.6, 1.3), only=ahead(c, D), dry=0.62)
    bloody_hands(c, S, 0.95, 131)
    drip(c, J["LeftLowerLeg"] + [0, 0.05, 0.02], 0.05, 0.36, 129, only=S, dry=0.8)
    ragged_edges(c, D)
    rotten_teeth(c)
    dead_eyes(c, iris=(0.55, 0.57, 0.50))
    crowd.write_maps(c, double_sided=True, notes="Shambler, diner waitress in a torn uniform, one shoe")


def paint_shambler_c():
    c = start("shambler_c", "old_caucasian_male")
    J, P = c.J, c.P
    S, T, O, B = fm(c, "skin"), fm(c, "tee"), fm(c, "overalls"), fm(c, "boots")
    rotten_skin(c, c.mask("skin"), base=(0.250, 0.235, 0.200), blotch=(0.120, 0.066, 0.080), green=(0.120, 0.140, 0.085), seed=33, tint=0.80)
    skin_relief(c, S, amount=1.2)
    # what is left of the hair: a grey rim
    hd = J["Head"]
    top = smoothstep(0.075, 0.110, P[:, 2] - hd[2] + 0.30 * np.maximum(P[:, 1] - hd[1], 0) + 0.02 * nz.fbm(P, 30, 3, 0.6, 5))
    sc = c.x["g_scalp"].copy()
    c.x["g_scalp"] = sc * (1 - top)
    hair_paint(c, col=(0.115, 0.108, 0.098), cover=0.80, patchy=0.35, stubble=0.45, seed=241)
    mouth_and_sockets(c)
    recolour(c, c.mask("tee"), (0.270, 0.255, 0.215), keep=1.1)
    recolour(c, c.mask("overalls"), (0.098, 0.064, 0.036), keep=1.15)
    recolour(c, c.mask("boots"), (0.040, 0.026, 0.017))
    weave(c, T + O, amount=0.0006)
    worn(c, O, 0.60, 221, 1.9)
    stains(c, T, (0.150, 0.110, 0.045), 0.65, seed=215)
    stains(c, O, (0.018, 0.015, 0.013), 0.75, seed=216, freq=5)
    grime(c, T, 0.62, seed=211)
    grime(c, O, 0.50, seed=212, ground=0.50)
    grime(c, B, 0.55, seed=213, ground=0.18)
    grime(c, S, 0.34, seed=214)
    # the stump
    ax = norm(J["LeftHand"] - J["LeftLowerArm"])
    st = c.mask("stump")
    cut_at = J["LeftLowerArm"] * 0.42 + J["LeftHand"] * 0.58
    t = (P - cut_at) @ ax
    muscle(c, st.astype(float), np.broadcast_to(ax, P.shape), 225, fresh=0.6, fat=0.35)
    r = np.linalg.norm((P - cut_at) - t[:, None] * ax, axis=1)
    bn = st & (t > -0.010) & (np.abs(r - 0.016) < 0.014) & (np.linalg.norm(c.N0 - (c.N0 @ ax)[:, None] * ax, axis=1) > 0.35)
    c.over(bn * 0.95, BONE * (0.75 + 0.5 * nz.fbm01(P, 90, 3, 0.6, 226))[:, None], rough=0.45)
    la = S * cw(c, "LeftLowerArm", "LeftHand", "LeftUpperArm")
    near = smoothstep(-0.030, -0.004, t + 0.016 * nz.fbm(P, 40, 3, 0.6, 227)) * la
    muscle(c, near, np.broadcast_to(ax, P.shape), 228, fresh=0.5)
    c.over(smoothstep(-0.15, -0.02, t + 0.05 * nz.fbm(P, 22, 4, 0.6, 229)) * la * 0.8, blood_col(P, 0.75, 230), rough=0.45)
    wound(c, J["RightUpperArm"] + [0.02, 0.05, 0.035], 0.040, axis=(1, 0, 0), seed=235, only=S)
    wound(c, hd + [0.035, 0.055, 0.105], 0.034, axis=(0, 0, 1), seed=236, only=S, bone=True, depth=0.004)
    drip(c, hd + [0.036, 0.075, 0.085], 0.022, 0.13, 237, only=S, dry=0.75)
    bloody_mouth(c, S, 0.050, 0.14, 221)
    ch = np.array([0.0, 0.14, J["UpperChest"][2] + 0.04])
    splash(c, ch, 0.13, 0.9, 223, (1.2, 1.7, 1.0), only=ahead(c, T), dry=0.75)
    splash(c, ch + [-0.05, 0, -0.16], 0.12, 0.85, 224, (1.1, 1.7, 1.4), only=ahead(c, O), dry=0.85)
    splash(c, np.array([-0.16, 0.10, J["Hips"][2] - 0.02]), 0.12, 0.8, 238, (1.0, 1.7, 1.6), only=O, dry=0.8)
    drip(c, np.array([-0.17, 0.08, J["Hips"][2] - 0.05]), 0.07, 0.42, 239, only=O, dry=0.85)
    bloody_hands(c, S * cw(c, *[h for h in HANDS if h.startswith("Right")]), 0.9, 231)
    ragged_edges(c, T + O)
    rotten_teeth(c)
    dead_eyes(c, iris=(0.44, 0.45, 0.38))
    crowd.write_maps(c, double_sided=True, notes="Shambler, heavy man in work dungarees, left forearm missing")


# ================================================================ sprinter, bloater
def bone_axis(c):
    """Direction of the bone each texel hangs on; chest fibres fan out sideways."""
    J = c.J
    ax = np.zeros((len(c.P), 3))
    for s in ("Left", "Right"):
        for a, b in (("UpperArm", "LowerArm"), ("LowerArm", "Hand"), ("UpperLeg", "LowerLeg"), ("LowerLeg", "Foot"), ("Foot", "Toes")):
            ax += cw(c, s + a)[:, None] * norm(J[s + b] - J[s + a])
        sg = -1 if s == "Left" else 1
        ax += cw(c, s + "Shoulder")[:, None] * norm([sg, 0, 0.5])
        ax += cw(c, s + "Hand", *[s + f + "*" for f in ("Thumb", "Index", "Middle", "Ring", "Little")])[:, None] * norm(J[s + "MiddleProximal"] - J[s + "Hand"])
    sg = np.where(c.P[:, 0] < 0, -1.0, 1.0)
    ax += cw(c, "UpperChest", "Chest")[:, None] * norm(np.stack([sg, 0 * sg, 0.55 + 0 * sg], -1))
    ax += cw(c, "Spine", "Hips", "Neck")[:, None] * np.array([0, 0, 1.0])
    ax += cw(c, "Head", "Jaw")[:, None] * norm(np.stack([sg * 0.25, 0.1 + 0 * sg, 1 + 0 * sg], -1))
    return norm(ax + 1e-6)


def paint_sprinter():
    c = start("sprinter", "young_caucasian_male")
    J, P = c.J, c.P
    S, D = fm(c, "skin"), fm(c, "pants")
    rotten_skin(c, c.mask("skin"), base=(0.300, 0.290, 0.250), blotch=(0.150, 0.080, 0.090), green=(0.170, 0.175, 0.125), seed=43, veins=0.8, sores=0.25)
    skin_relief(c, S)
    # half of the skin is gone, mostly on the left
    f = 2.6 * -P[:, 0] + 0.95 * nz.fbm(nz.warp(P, 7, 0.05, 301), 4.2, 4, 0.6, 302) + 0.35 * smoothstep(0.02, 0.10, P[:, 1]) * (cw(c, "Chest", "UpperChest", "Spine") > 0.5)
    f += 0.30 * cw(c, "LeftUpperArm", "LeftLowerArm") - 0.25 * cw(c, "RightLowerArm", "RightHand") + 0.30 * cw(c, "RightLowerLeg") - 0.10
    hd = J["Head"]
    head = cw(c, "Head", "Jaw")
    fh = 14 * -(P[:, 0] + 0.004) + 0.7 * nz.fbm(P, 22, 4, 0.6, 303) + 0.15
    f = f * (1 - head) + fh * head
    raw = smoothstep(0.02, 0.10, f) * S
    rim = smoothstep(-0.16, 0.0, f) * (1 - raw) * S
    c.over(rim * 0.55, np.array([0.115, 0.045, 0.045]))
    c.over(smoothstep(-0.03, 0.02, f) * (1 - raw) * S * 0.8, np.array([0.26, 0.155, 0.095]), rough=0.5)
    ax = bone_axis(c)
    muscle(c, raw, ax, 305, fresh=0.65, fat=0.30)
    c.relief(lambda p: 0.0035 * nz.fbm((p - np.sum(p * ax, -1, keepdims=True) * ax) + np.sum(p * ax, -1, keepdims=True) * ax * 0.10, 26, 2, 0.5, 306), raw)
    n0 = nz.fbm(nz.warp(P, 7, 0.05, 301), 4.2, 4, 0.6, 302)
    # ribs on the flayed side
    rc = np.array([-0.105, 0.085, J["Chest"][2] + 0.005])
    e = np.linalg.norm((P - rc) / [0.080, 0.13, 0.115], axis=1) + 0.22 * nz.fbm(P, 18, 3, 0.6, 307)
    zone = smoothstep(1.0, 0.82, e) * raw * (cw(c, "Chest", "UpperChest", "Spine") > 0.4)
    ph = (P[:, 2] + 0.30 * np.abs(P[:, 0]) - 0.12 * P[:, 1]) / 0.034
    w = np.cos(2 * np.pi * ph)
    w = w + 0.5 * nz.fbm(P, 30, 3, 0.6, 311)
    c.over(zone * smoothstep(0.2, -0.6, w) * 0.85, np.array([0.034, 0.0065, 0.005]) * (0.6 + 0.9 * nz.fbm01(P, 60, 3, 0.6, 312))[:, None], rough=0.4)
    bone = BONE * (0.28 + 0.42 * nz.fbm01(P, 55, 4, 0.65, 308))[:, None]
    red = smoothstep(-0.3, 0.4, nz.fbm(P, 24, 4, 0.6, 313))[:, None] * 0.65
    c.over(zone * smoothstep(0.25, 0.75, w) * 0.92, bone * (1 - red) + np.array([0.105, 0.030, 0.021]) * red, rough=0.45)
    c.relief(lambda p: 0.0050 * np.cos(2 * np.pi * (p[:, 2] + 0.30 * np.abs(p[:, 0]) - 0.12 * p[:, 1]) / 0.034), zone)
    # skull shows through on the flayed half of the head
    e = np.linalg.norm((P - (hd + [-0.052, 0.030, 0.150])) / [0.052, 0.074, 0.050], axis=1) + 0.55 * nz.fbm(P, 34, 4, 0.62, 309)
    sk = smoothstep(1.06, 0.90, e) * head * raw
    c.over(smoothstep(1.40, 1.0, e) * (1 - sk) * head * raw * 0.75, np.array([0.050, 0.008, 0.006]), rough=0.38)
    crack = smoothstep(0.10, 0.02, np.abs(nz.fbm(nz.warp(P, 26, 0.012, 316), 20, 3, 0.55, 317)))
    c.over(sk * 0.92, BONE * 0.62 * (0.55 + 0.6 * nz.fbm01(P, 60, 4, 0.6, 310))[:, None] * (1 - 0.6 * crack[:, None]), rough=0.45)
    c.over(sk * smoothstep(0.05, 0.5, nz.fbm(P, 46, 4, 0.6, 318)) * 0.7, np.array([0.105, 0.020, 0.014]), rough=0.4)
    mouth_and_sockets(c, eye_dark=0.95)
    bloody_mouth(c, S, 0.050, 0.20, 321, dry=0.45)
    recolour(c, c.mask("pants"), (0.030, 0.031, 0.034))
    weave(c, D)
    worn(c, D, 0.45)
    grime(c, D, 0.55, seed=312, ground=0.4)
    grime(c, S * (1 - raw), 0.36, seed=314, ground=0.35)
    grime(c, S * raw, 0.20, seed=315, ground=0.18)
    splash(c, np.array([-0.10, 0.10, J["Hips"][2] + 0.0]), 0.15, 0.9, 323, (1.1, 1.8, 1.2), only=ahead(c, D, -0.03), dry=0.65)
    drip(c, np.array([-0.10, 0.08, J["Hips"][2] - 0.02]), 0.10, 0.45, 324, only=ahead(c, D, -0.03), dry=0.7)
    drip(c, np.array([0.03, 0.10, J["UpperChest"][2] + 0.02]), 0.09, 0.35, 325, only=ahead(c, S * (1 - raw)), dry=0.6)
    bloody_hands(c, S, 1.0, 331)
    ragged_edges(c, D)
    rotten_teeth(c)
    dead_eyes(c, iris=(0.60, 0.50, 0.30))
    crowd.write_maps(c, double_sided=True, notes="Sprinter, half the skin gone, exposed ribs on the left")


def paint_bloater():
    c = start("bloater", "middleage_caucasian_male")
    J, P = c.J, c.P
    S, V, D = fm(c, "skin"), fm(c, "vest"), fm(c, "pants")
    rotten_skin(c, c.mask("skin"), base=(0.290, 0.295, 0.165), blotch=(0.130, 0.075, 0.095), green=(0.150, 0.185, 0.075), seed=53, veins=0.95, sores=0.15, tint=0.88)
    skin_relief(c, S, amount=1.5)
    zb = 0.5 * (J["Spine"][2] + J["Hips"][2])
    tor = cw(c, "Hips", "Spine", "Chest", "UpperChest")
    # stretch marks run up the belly
    ang = np.arctan2(P[:, 0], P[:, 1] + 0.05)
    q = np.stack([ang * 0.5, 0 * ang, P[:, 2] * 0.12 + 0.02 * nz.fbm(P, 9, 2, 0.5, 402)], -1)
    sm = smoothstep(0.72, 0.93, nz.ridged(q, 26, 2, 0.5, 401)) * smoothstep(0.30, 0.12, np.abs(P[:, 2] - zb + 0.02)) * tor * S * smoothstep(-0.05, 0.15, P[:, 1])
    c.over(sm * 0.65, np.array([0.150, 0.050, 0.075]), rough=0.45)
    c.relief(lambda p: -0.0016 * smoothstep(0.72, 0.93, nz.ridged(np.stack([np.arctan2(p[:, 0], p[:, 1] + 0.05) * 0.5, 0 * p[:, 0], p[:, 2] * 0.12], -1), 26, 2, 0.5, 401)), tor * S * 0.8)
    # skin so tight that the inside shows: dark marbling
    mb = smoothstep(0.62, 0.92, nz.ridged(nz.warp(P, 8, 0.04, 403, 3), 5.5, 3, 0.55, 404)) * tor * S
    c.over(mb * 0.55, np.array([0.050, 0.048, 0.050]))
    # boils: red skirt, yellow dome, dark head
    b = c.x.get("boil", np.zeros(len(P))) * S
    c.over(smoothstep(0.02, 0.30, b) * 0.75, np.array([0.190, 0.060, 0.045]), rough=0.4)
    c.over(smoothstep(0.40, 0.95, b) * 0.92, np.array([0.400, 0.330, 0.130]) * (0.75 + 0.5 * nz.fbm01(P, 45, 3, 0.5, 405))[:, None], rough=0.20)
    f1, _, cell = nz.worley(P, 24, 406)
    pop = smoothstep(0.20, 0.10, f1) * (cell < 0.30) * smoothstep(0.6, 1.0, b)
    c.over(pop, np.array([0.060, 0.012, 0.010]), rough=0.25)
    # small pustules everywhere else
    f1, _, cell = nz.worley(nz.warp(P, 20, 0.008, 407), 30, 408)
    pu = (cell < 0.22) * S * (1 - smoothstep(0.0, 0.3, b))
    c.over(smoothstep(0.42, 0.22, f1) * pu * 0.6, np.array([0.200, 0.070, 0.055]))
    c.over(smoothstep(0.17, 0.09, f1) * pu * 0.9, np.array([0.420, 0.360, 0.170]), rough=0.2)
    c.relief(lambda p: 0.0030 * smoothstep(0.32, 0.0, nz.worley(nz.warp(p, 20, 0.008, 407), 30, 408)[0]) * (nz.worley(nz.warp(p, 20, 0.008, 407), 30, 408)[2] < 0.22), S)
    # navel
    fr = P[(np.abs(P[:, 0]) < 0.03) & (S > 0) & (tor > 0.5)]
    nv = fr[np.argmax(fr[:, 1])]
    d = np.linalg.norm((P - nv) / [1.25, 1, 0.8], axis=1)
    c.over(smoothstep(0.045, 0.012, d) * S * 0.95, np.array([0.035, 0.014, 0.014]))
    c.rough[c.mask("skin")] -= 0.13
    hair_paint(c, col=(0.050, 0.043, 0.033), cover=0.55, patchy=0.9, stubble=0.35, seed=441)
    mouth_and_sockets(c, eye_dark=0.85)
    # bile
    mo = J["Jaw"] + np.array([0, 0.095, -0.045])
    bile = lambda a: c.over(a, np.array([0.105, 0.095, 0.022]) * (0.6 + 0.8 * nz.fbm01(P, 25, 3, 0.6, 411))[:, None], rough=0.22)
    keep = c.alb.copy(), c.rough.copy()
    a1 = splash(c, mo + [0, 0, -0.015], 0.055, 1.0, 421, (1.0, 1, 0.8), only=S)
    a2 = drip(c, mo + [0, 0, -0.03], 0.060, 0.30, 422, only=np.clip(S + V, 0, 1))
    c.alb, c.rough = keep
    bile(np.clip(a1 + a2, 0, 0.92))
    recolour(c, c.mask("vest"), (0.250, 0.235, 0.185), keep=1.1)
    recolour(c, c.mask("pants"), (0.052, 0.042, 0.033))
    weave(c, V + D)
    stains(c, V, (0.140, 0.110, 0.035), 0.85, seed=415, freq=6)
    stains(c, V, (0.075, 0.070, 0.022), 0.6, seed=417, freq=10)
    grime(c, V, 0.62, seed=413)
    grime(c, D, 0.50, seed=412, ground=0.45)
    grime(c, S, 0.36, seed=414, ground=0.35)
    keep = c.alb.copy(), c.rough.copy()
    a = splash(c, np.array([0.0, 0.25, J["UpperChest"][2] - 0.02]), 0.13, 0.95, 423, (1.0, 1.8, 1.4), only=ahead(c, V))
    c.alb, c.rough = keep
    bile(a * 0.85)
    splash(c, np.array([0.10, 0.30, zb + 0.10]), 0.09, 0.85, 424, (1.2, 1.8, 0.9), only=ahead(c, np.clip(V + S, 0, 1)), dry=0.7)
    drip(c, np.array([0.10, 0.36, zb + 0.08]), 0.05, 0.22, 425, only=ahead(c, S), dry=0.7)
    wound(c, np.array([-0.17, 0.27, zb + 0.06]), 0.055, axis=(0, 0, 1), seed=426, only=S * (P[:, 1] > 0.1), depth=0.008, squash=(1.2, 1.5, 0.8))
    bloody_hands(c, S, 0.65, 431)
    ragged_edges(c, V + D)
    rotten_teeth(c)
    dead_eyes(c, iris=(0.50, 0.47, 0.22))
    crowd.write_maps(c, double_sided=True, notes="Bloater, swollen belly with boils; pop it from a distance")


# ================================================================ the living
def live_eyes(c, iris=(0.045, 0.060, 0.070)):
    dead_eyes(c, iris=iris)


def paint_gunhand():
    c = start("gunhand", "old_caucasian_male")
    J, P = c.J, c.P
    S, sh, ve, je, bo, ba, ha = (fm(c, n) for n in ("skin", "shirt", "vest", "jeans", "boots", "bandana", "hat"))
    living_skin(c, c.mask("skin"), tint=(0.62, 0.48, 0.38), dirt=0.6, seed=61)
    skin_relief(c, S)
    hair_paint(c, col=(0.055, 0.042, 0.030), patchy=0.1, stubble=0.5, seed=541)
    sk = c.mask("skin")
    for s in ("Left", "Right"):
        d = np.linalg.norm((P - J[s + "Eye"] - [0, 0.012, 0]) / [0.030, 0.05, 0.022], axis=1)
        c.over(smoothstep(1.4, 0.5, d) * 0.55 * S, np.array([0.050, 0.026, 0.020]))
    # shirt: cream with thin stripes
    m = c.mask("shirt")
    recolour(c, m, (0.300, 0.262, 0.195), keep=1.2)
    stripe = np.abs((np.arctan2(P[:, 0], P[:, 1] + 0.02) * 9 + P[:, 0] * 8) % 1 - 0.5) < 0.07
    c.over(stripe * sh * 0.6, np.array([0.055, 0.045, 0.045]))
    weave(c, sh + je + ba)
    # waistcoat
    lum0 = pt.lum(c.alb)
    leather(c, c.mask("vest"), (0.040, 0.0245, 0.0155), rough=0.6, seed=95)
    seam = smoothstep(0.004, 0.0015, np.abs(np.abs(P[:, 0]) - 0.052 - 0.075 * smoothstep(J["Chest"][2] - 0.02, J["Neck"][2] - 0.035, P[:, 2]))) * (P[:, 1] > 0)
    c.over(seam * ve * 0.7, np.array([0.12, 0.085, 0.05]))
    for k in range(4):
        d = np.linalg.norm((P - [-0.050, 0, J["Hips"][2] + 0.06 + 0.055 * k]) * [1, 0, 1], axis=1)
        c.over(smoothstep(0.0075, 0.0055, d) * ve * (P[:, 1] > 0), np.array([0.30, 0.24, 0.14]), rough=0.35, metal=0.9)
    recolour(c, c.mask("jeans"), (0.070, 0.078, 0.092), keep=1.1)
    worn(c, je, 0.65, 521, 1.8)
    leather(c, c.mask("boots"), (0.052, 0.029, 0.017), rough=0.5, seed=96, wear=0.6)
    leather(c, c.mask("belt"), (0.034, 0.020, 0.012), rough=0.5, seed=97)
    zb = J["Hips"][2] - 0.015
    ang = np.arctan2(P[:, 0], P[:, 1])
    bul = (np.abs((ang * 11) % 1 - 0.5) < 0.30) & (np.abs(P[:, 2] - zb) < 0.017) & c.mask("belt") & (np.abs(ang) > 0.35)
    c.over(bul * 0.95, np.array([0.42, 0.28, 0.11]), rough=0.32, metal=1.0)
    c.over(((np.abs(P[:, 0]) < 0.030) & (np.abs(P[:, 2] - zb) < 0.022) & (P[:, 1] > 0.05) & c.mask("belt")) * 1.0, np.array([0.33, 0.29, 0.22]), rough=0.35, metal=1.0)
    # bandana: dark red with small pale marks
    m = c.mask("bandana")
    recolour(c, m, (0.105, 0.0155, 0.0135), keep=1.1)
    f1, _, cell = nz.worley(P, 52, 551)
    c.over((smoothstep(0.30, 0.22, f1) * (cell < 0.75) * smoothstep(0.08, 0.14, f1)) * ba * 0.7, np.array([0.36, 0.31, 0.25]))
    # hat: greasy felt
    m = c.mask("hat")
    c.alb[m] = np.array([0.074, 0.051, 0.033]) * (0.75 + 0.5 * nz.fbm01(P[m], 22, 5, 0.6, 561))[:, None]
    c.rough[m] = 0.9
    hz = J["Head"][2] + 0.115
    c.over(smoothstep(0.055, 0.02, np.abs(P[:, 2] - hz - 0.045)) * smoothstep(0.135, 0.115, np.linalg.norm((P - J["Head"]) * [1, 1, 0], axis=1)) * ha * 0.6 * (0.5 + nz.fbm01(P, 30, 3, 0.6, 562)),
           np.array([0.026, 0.018, 0.012]))
    c.relief(lambda p: 0.0012 * nz.fbm(p, 40, 4, 0.6, 563), ha)
    leather(c, c.mask("hatband"), (0.022, 0.014, 0.010), seed=98)
    fr = c.d["extra"]["bones"][0][3]
    wood(c, c.mask("wood"), fr[:, 1], (0.098, 0.040, 0.019))
    steel(c, c.mask("steel"), (0.20, 0.195, 0.19), 0.42)
    rust(c, fm(c, "steel"), 0.42, 581, 30)
    for n, am, g in ((sh, 0.52, 0.3), (ve, 0.30, 0.3), (je, 0.42, 0.75), (bo, 0.35, 0.40), (ba, 0.40, 0.3), (ha, 0.35, 0.3), (S, 0.28, 0.1)):
        grime(c, n, am, seed=511 + int(am * 100), ground=g, dust_amount=0.62)
    splash(c, np.array([0.12, 0.10, J["Chest"][2]]), 0.075, 0.75, 571, (1, 1.8, 1.2), only=ahead(c, np.clip(sh + ve, 0, 1)), dry=0.95)
    live_eyes(c)
    crowd.write_maps(c, double_sided=True, notes="Gunhand, dusty raider with hat, bandana and lever-action rifle")


def paint_dynamite_dan():
    c = start("dynamite_dan", "old_caucasian_male")
    J, P = c.J, c.P
    S, O, B = fm(c, "skin"), fm(c, "overalls"), fm(c, "boots")
    living_skin(c, c.mask("skin"), tint=(0.60, 0.45, 0.36), burn=0.45, dirt=0.95, seed=661)
    skin_relief(c, S, amount=1.3)
    hair_paint(c, col=(0.070, 0.050, 0.033), patchy=0.0, stubble=0.95, seed=641)
    for s in ("Left", "Right"):
        d = np.linalg.norm((P - J[s + "Eye"] - [0, 0.012, 0]) / [0.032, 0.05, 0.026], axis=1)
        c.over(smoothstep(1.4, 0.5, d) * 0.65 * S, np.array([0.070, 0.024, 0.020]))
    # chest hair
    ch = smoothstep(0.13, 0.05, np.linalg.norm((P - [0, 0.1, J["UpperChest"][2] - 0.02]) / [1.2, 1.5, 1.1], axis=1)) * S
    c.over(ch * smoothstep(0.0, 0.6, nz.fbm(P, 170, 3, 0.6, 642, scale=(1, 1, 0.4))) * 0.75, np.array([0.050, 0.036, 0.025]))
    recolour(c, c.mask("overalls"), (0.056, 0.066, 0.082), keep=1.2)
    weave(c, O)
    worn(c, O, 0.75, 621, 2.0)
    stains(c, O, (0.014, 0.012, 0.011), 0.8, seed=615, freq=6)
    recolour(c, c.mask("boots"), (0.040, 0.025, 0.016))
    leather(c, c.mask("belt"), (0.040, 0.024, 0.014), seed=697)
    # dynamite: greasy red paper, kraft ends, tape, soot
    m = c.mask("sticks", "held")
    sl = c.x["sl"]
    red = np.array([0.185, 0.026, 0.017]) * (0.60 + 0.65 * nz.fbm01(P, 42, 5, 0.65, 671))[:, None]
    c.alb[m] = red[m]
    c.rough[m] = 0.62
    M = m.astype(float)
    c.over(M * smoothstep(0.90, 0.955, np.abs(sl)) * (sl < 1.5), np.array([0.27, 0.19, 0.11]))
    c.over(M * smoothstep(0.03, 0.01, np.abs(np.abs(sl) - 0.86) - 0.012), np.array([0.05, 0.012, 0.01]))
    c.over(M * smoothstep(0.02, 0.0, np.abs(sl - 0.12) - 0.26) * 0.85, np.array([0.36, 0.30, 0.19]) * (0.7 + 0.5 * nz.fbm01(P, 60, 3, 0.6, 672))[:, None])
    c.over(M * smoothstep(0.02, 0.0, np.abs(sl - 0.12) - 0.045) * 0.8, np.array([0.045, 0.016, 0.012]))
    c.over(M * (sl > 1.5), np.array([0.21, 0.175, 0.115]), rough=0.9)
    strands(c, c.mask("locks"), (0.085, 0.056, 0.033), grey=0.55, seed=652, greasy=0.2, rough=0.7)
    strands(c, c.mask("beard"), (0.110, 0.062, 0.031), grey=0.55, seed=653, greasy=0.1, rough=0.72)
    grime(c, O, 0.62, seed=611, ground=0.65, dust_amount=0.6)
    grime(c, B, 0.45, seed=613, ground=0.2, dust_amount=0.6)
    grime(c, S, 0.62, seed=614, ground=0.2, dust_amount=0.6)
    grime(c, M, 0.34, seed=616, ground=0.1, dust_amount=0.4)
    grime(c, fm(c, "locks", "beard"), 0.18, seed=617, ground=0.1, dust_amount=0.6)
    # powder burns on the hands and forearms
    soot = cw(c, *HANDS) + 0.7 * cw(c, "RightLowerArm", "LeftLowerArm")
    c.over(np.clip(soot, 0, 1) * smoothstep(-0.2, 0.5, nz.fbm(P, 17, 4, 0.6, 681)) * S * 0.7, np.array([0.022, 0.018, 0.015]), rough=0.9)
    rotten_teeth(c)
    live_eyes(c, iris=(0.12, 0.20, 0.22))
    crowd.write_maps(c, double_sided=True, notes="Dynamite Dan. The stick in the right hand sits on the Weapon bone")


def paint_sheriff():
    c = start("sheriff", "middleage_caucasian_male")
    J, P = c.J, c.P
    k = c.d["extra"]["scale"]
    S, sh, ar, pa, bo, ha, pl, sd = (fm(c, n) for n in ("skin", "shirt", "armour", "pants", "boots", "hat", "plates", "shield"))
    living_skin(c, c.mask("skin"), tint=(0.66, 0.50, 0.40), burn=0.45, dirt=0.40, seed=761)
    skin_relief(c, S)
    hair_paint(c, col=(0.075, 0.066, 0.055), patchy=0.05, stubble=0.35, seed=741)
    m = c.mask("shirt")
    recolour(c, m, (0.165, 0.128, 0.074), keep=1.2)
    # the tie is its own loose piece of the shirt
    i = c.hit["shirt"][1]
    hp = c.d["high"]["shirt"][0]
    comp = crowd.comp_ids(hp)
    ctr = np.array([np.abs(hp.co[comp == q][:, 0]).max() for q in range(comp.max() + 1)])
    size_ = np.bincount(comp)
    cid = comp[hp.lv[hp.tris()[i][:, 0]]]
    tie = np.zeros(len(P), bool)
    tie[m] = (ctr[cid] < 0.075 * k) & (size_[cid] > 40)
    c.over(tie, np.array([0.022, 0.018, 0.016]) * (0.7 + 0.6 * nz.fbm01(P, 60, 3, 0.5, 742))[:, None], rough=0.7)
    recolour(c, c.mask("pants"), (0.030, 0.024, 0.019), keep=1.2)
    for s in ("Left", "Right"):
        ax = norm(J[s + "Foot"] - J[s + "UpperLeg"])
        d = P - J[s + "UpperLeg"]
        o = d - (d @ ax)[:, None] * ax
        sg = -1 if s == "Left" else 1
        on = (np.abs(np.arctan2(o[:, 1], o[:, 0] * sg)) < 0.20) & (P[:, 0] * sg > 0) & (cw(c, s + "UpperLeg", s + "LowerLeg") > 0.4)
        c.over(on * pa * 0.9, np.array([0.150, 0.110, 0.052]))
    weave(c, sh + pa)
    worn(c, pa, 0.35, 721)
    recolour(c, c.mask("armour"), (0.0150, 0.0150, 0.0155), keep=0.75)
    c.relief(lambda p: 0.0006 * nz.fbm(p, 260, 2, 0.6, 722), ar)
    worn(c, ar, 0.35, 723, 2.0)
    m = c.mask("plates")
    c.alb[m] = np.array([0.020, 0.020, 0.021])
    c.rough[m] = 0.42
    scratches(c, pl, 0.75, 724, (0.12, 0.115, 0.11))
    leather(c, c.mask("boots"), (0.020, 0.014, 0.011), rough=0.42, seed=796)
    m = c.mask("hat")
    c.alb[m] = np.array([0.190, 0.146, 0.094]) * (0.78 + 0.42 * nz.fbm01(P[m], 18, 5, 0.6, 761))[:, None]
    c.rough[m] = 0.9
    c.relief(lambda p: 0.0010 * nz.fbm(p, 40, 4, 0.6, 763), ha)
    leather(c, c.mask("hatband"), (0.020, 0.013, 0.009), seed=798)
    steel(c, c.mask("badge"), (0.50, 0.36, 0.14), 0.26, 792)
    m = c.mask("glasses")
    rim = np.clip(c.x["rim"][m], 0, 1)[:, None]
    lens = np.array([0.0075, 0.0065, 0.0055]) * (1.0 + 0.9 * smoothstep(0.3, -1.0, c.x["lz"][m]))[:, None]
    c.alb[m] = lens * (1 - rim) + np.array([0.42, 0.31, 0.13]) * rim
    c.rough[m] = 0.14 + 0.16 * rim[:, 0]
    c.metal[m] = rim[:, 0]
    c.N[m] = c.N0[m]
    c.dt[m] = c.db[m] = 0
    m = c.mask("moustache")
    mu, mv = c.x["mu"][m], c.x["mv"][m]
    st = nz.fbm(np.stack([mu * 5.2 - 1.6 * mu * mv, mv * 0.35, 0 * mu], -1), 9, 3, 0.55, 743)
    c.alb[m] = np.array([0.074, 0.060, 0.046]) * (0.62 + 0.9 * smoothstep(-0.35, 0.45, st))[:, None] * (1 - 0.35 * mv)[:, None]
    c.rough[m] = 0.62
    hm = np.zeros(len(P))
    hm[m] = 0.0010 * st
    c.relief_map(hm, m.astype(float))
    # the shield: scratched black, a window, big stencilled letters
    _, _, o, F = next(b for b in c.d["extra"]["bones"] if b[0] == "Shield")
    m = c.mask("shield")
    d = P - o
    u, v, front = -(d @ F[:, 0]) / k, (d @ F[:, 2]) / k, (c.N0 @ F[:, 1]) > 0.2
    c.alb[m] = np.array([0.024, 0.0245, 0.026])
    c.rough[m] = 0.46
    win = smoothstep(0.004, 0.0, np.maximum(np.abs(u) - 0.185, np.abs(v - 0.235) - 0.075))
    frame_ = smoothstep(0.004, 0.0, np.maximum(np.abs(u) - 0.205, np.abs(v - 0.235) - 0.095)) * (1 - win)
    c.over(frame_ * sd, np.array([0.045, 0.045, 0.047]), rough=0.5)
    c.over(win * sd, np.array([0.030, 0.038, 0.036]), rough=0.10)
    c.relief(lambda p: 0.006 * smoothstep(0.010, 0.0, np.maximum(np.abs(-((p - o) @ F[:, 0]) / k) - 0.200, np.abs((p - o) @ F[:, 2] / k - 0.235) - 0.090)) *
             (1 - smoothstep(0.004, 0.0, np.maximum(np.abs(-((p - o) @ F[:, 0]) / k) - 0.185, np.abs((p - o) @ F[:, 2] / k - 0.235) - 0.075))), sd)
    tx = decal(c, m & front, text_mask("SHERIFF", 160, 0.035, 6), o + F[:, 2] * 0.045 * k, -F[:, 0], F[:, 2], 0.43 * k, F[:, 1])
    chip = smoothstep(-0.35, 0.05, nz.fbm(P, 38, 4, 0.65, 771))
    c.over(tx * (0.55 + 0.4 * chip), np.array([0.44, 0.42, 0.37]), rough=0.6)
    bar = smoothstep(0.003, 0.0, np.maximum(np.abs(u) - 0.215, np.abs(np.abs(v - 0.045) - 0.062) - 0.004)) * front
    c.over(bar * sd * chip * 0.85, np.array([0.40, 0.29, 0.10]), rough=0.6)
    scratches(c, sd, 0.9, 772, (0.16, 0.155, 0.15), F[:, 0])
    # bullet strikes
    rng = np.random.default_rng(77)
    for _ in range(9):
        hu, hv = rng.uniform(-0.22, 0.22), rng.uniform(-0.42, 0.40)
        r = np.hypot(u - hu, v - hv) + 0.003 * nz.fbm(P, 90, 2, 0.5, 773)
        c.over(smoothstep(0.022, 0.012, r) * front * sd, np.array([0.30, 0.29, 0.28]), rough=0.35, metal=0.9)
        c.over(smoothstep(0.009, 0.006, r) * front * sd, np.array([0.006, 0.006, 0.006]), rough=0.8, metal=0.0)
    fr = c.d["extra"]["bones"][0][3]
    m = c.mask("wood")
    c.alb[m] = np.array([0.018, 0.018, 0.019])
    c.rough[m] = 0.55
    steel(c, c.mask("steel"), (0.115, 0.115, 0.12), 0.36, 793)
    scratches(c, fm(c, "steel"), 0.5, 774, (0.42, 0.41, 0.40), fr[:, 1])
    # "to protect and serve" was a while ago
    for n, am, g in ((sh, 0.46, 0.3), (ar, 0.20, 0.3), (pa, 0.34, 0.55), (bo, 0.40, 0.3), (ha, 0.34, 0.3), (S, 0.24, 0.1), (pl, 0.25, 0.6)):
        grime(c, n, am, seed=711 + int(am * 100), ground=g, dust_amount=0.60)
    zlow = smoothstep(-0.10, -0.50, v)
    c.over(zlow * sd * 0.55 * nz.fbm01(P, 14, 5, 0.65, 775), DUST * 0.9, rough=0.95)
    splash(c, o + F[:, 2] * -0.12 * k - F[:, 0] * 0.10 * k, 0.16 * k, 0.8, 781, (1.2, 1.2, 1.0), only=sd * front, dry=0.8)
    drip(c, o + F[:, 2] * -0.14 * k - F[:, 0] * 0.10 * k, 0.09 * k, 0.30 * k, 782, only=sd * front, dry=0.85)
    splash(c, np.array([0.10, 0.2, J["LowerLeg" if False else "RightLowerLeg"][2] + 0.06]), 0.16, 0.65, 783, only=np.clip(pa + pl, 0, 1), dry=0.95)
    live_eyes(c)
    crowd.write_maps(c, double_sided=True, notes="Sheriff, elite: 2.4 m, riot shield on the Shield bone, pump shotgun on the Weapon bone")


if __name__ == "__main__":
    for i in sys.argv[1:]:
        t = time.time()
        globals()["paint_" + i]()
        print(i, "painted in %.1fs" % (time.time() - t), flush=True)
