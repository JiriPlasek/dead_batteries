"""Paints the playable people and Dale, combs their hair and exports the GLB.
venv: python hero_paint.py ron [--only skin,cloth,eyes,teeth,hair]"""
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import atlas, fabric, face, hair as hr, hero, noise as nz, paint as pt, skel  # noqa
from lib.crowd import bw, cw
from lib.fabric import bands, denim, knit, ribs, stain, tartan
from lib.face import both, near
from lib.look import SIDES, Clothes, Head, Skin, dirty_cloth, eyes, front_point, pocket, redye, sleeve_uv, teeth
from lib.paint import decal, leather, lum, recolour, scratches, text_mask, worn
from people import skin_files


def forearm_frame(J, s, f, turn=0.0):
    """Point inside the forearm, its direction, and the outward (back of the hand) side. turn: degrees around the arm."""
    from lib import anim
    a, b = np.asarray(J[s + "LowerArm"]), np.asarray(J[s + "Hand"])
    ax = norm(b - a)
    H = anim.CR[skel.HERO_IDX[s + "Hand"]]
    d = -H[:, 2]
    d = norm(d - (d @ ax) * ax)
    e = np.cross(ax, d)
    t = np.radians(turn)
    return a + (b - a) * f, ax, d * np.cos(t) + e * np.sin(t)


# ================================================================ Ron
LEFT, UP, FRONT = (-1, 0, 0), (0, 0, 1), (0, 1, 0)  # picture right / up / towards the viewer for things on the front
BROW = {"ron": dict(z_in=0.0150, z_mid=0.0210, z_out=0.0135, thick=0.0056), "denise": dict(z_in=0.0170, z_mid=0.0225, z_out=0.0135, thick=0.0036, outer=0.050),
        "father_mike": dict(z_in=0.0165, z_mid=0.0215, z_out=0.0125, thick=0.0052), "kev": dict(z_in=0.0190, z_mid=0.0225, z_out=0.0140, thick=0.0040, outer=0.050),
        "svetlana": dict(z_in=0.0155, z_mid=0.0220, z_out=0.0145, thick=0.0036, outer=0.051), "terry": dict(z_in=0.0160, z_mid=0.0220, z_out=0.0135, thick=0.0046),
        "marcus": dict(z_in=0.0160, z_mid=0.0215, z_out=0.0145, thick=0.0046), "pat": dict(z_in=0.0190, z_mid=0.0235, z_out=0.0145, thick=0.0028, outer=0.049),
        "dale": dict(z_in=0.0165, z_mid=0.0210, z_out=0.0125, thick=0.0050)}


def ron(want):
    cid, out = "ron", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(1.0, 0.90, 0.84), sat=1.05, wrinkles=1.0, dark=0.90)
        M, P = s.M, s.P
        s.ruddy(0.75, 0.65, 0.5, 0.5, neck=0.35).capillaries(0.5).tired(0.40, 0.6).spots(0.22, density=0.16)
        b = face.beard(P, M, cheek=0.004, low=0.004) * s.head
        s.under_hair(b, (0.070, 0.056, 0.046), 0.62).brows(BROW[cid], (0.060, 0.045, 0.034), 0.8)
        rs = ron_scalp(P, M, s.scalp)
        s.under_hair(rs, (0.085, 0.074, 0.066), 0.85, seed=93)
        s.lines(forehead=0.8, crows=0.75, folds=0.6, frown=0.9)
        s.fur(smoothstep(0.02, 0.5, b) * (0.35 + 0.65 * smoothstep(1.0, 0.8, b)), (0, 0.1, -1.0), (0.050, 0.032, 0.021), 5200, 0.0085, 141, grey=0.45, greycol=(0.27, 0.25, 0.23))
        s.hairline(lambda R, n: np.stack([np.sign(R[:, 0]) * 0.10, -np.ones(len(R)), -0.45 + 0 * R[:, 0]], -1), (0.050, 0.032, 0.021), 5000, 0.014, mask=rs, grey=0.6, greycol=(0.27, 0.25, 0.23))
        s.knuckles(0.6, 0.35).hand_veins(0.7).arm_hair((0.075, 0.045, 0.028), 0.55).nail_paint(0.7)
        o, ax, side = forearm_frame(s.J, "Right", 0.52)  # DEBBIE, crossed out
        m = cw(s.c, "RightLowerArm") > 0.4
        a = decal(s.c, m, text_mask("DEBBIE", 96, 0.02, 6), o + side * 0.05, ax, np.cross(side, ax), 0.100, side)
        L = np.zeros((60, 400))
        for k, (y0, y1) in enumerate(((38, 24), (30, 34))):
            y = np.linspace(y0, y1, 400) + 3 * np.sin(np.arange(400) / 31.0 + k)
            L = np.maximum(L, smoothstep(5.0, 2.5, np.abs(np.arange(60)[:, None] - y)))
        x = decal(s.c, m, L, o + side * 0.05, ax, np.cross(side, ax), 0.118, side)
        n = 0.8 + 0.4 * nz.fbm(P, 240, 3, 0.6, 5)
        s.c.over(np.clip(a * n, 0, 1) * 0.66, np.array([0.030, 0.055, 0.066]))
        s.c.over(np.clip(x * n, 0, 1) * 0.85, np.array([0.012, 0.016, 0.022]))
        out["skin"] = s.finish()
    if "eyes" in want:
        out["eyes"] = eyes(cid, iris=(0.105, 0.150, 0.185), inner=(0.17, 0.14, 0.08), sclera=(0.60, 0.52, 0.44), veins=0.75, yellow=0.25)
    if "teeth" in want:
        out["teeth"] = teeth(cid, (0.47, 0.37, 0.22), stain=0.5)
    if "cloth" in want:
        k = Clothes(cid)
        c, J = k.c, k.J
        z0 = J["Hips"][2]
        # flannel
        f = k.fab("shirt")
        u, v, arm, hole = sleeve_uv(f, J)
        R, K, W = (0.175, 0.022, 0.018), (0.016, 0.013, 0.014), (0.36, 0.30, 0.23)
        sett = [(0.030, R), (0.004, K), (0.006, R), (0.024, K), (0.0028, W), (0.024, K), (0.006, R), (0.004, K)]
        flannel = lambda a, b: tartan(a, b, sett)
        f.set(flannel(u, v), 0.93)
        d, al, hem = f.seams()
        f.stitched(np.minimum(d, hole), al, 0.006, 0.0008, col=(0.10, 0.018, 0.015))
        f.grain(700, 0.00022)
        fabric.fuzz(f, 0.16)
        k.buttons("shirt", (0.30, 0.26, 0.20))
        # rolled cuffs: the paler inside of the cloth
        m = c.mask("cuffs")
        g = k.fab("cuffs")
        q = np.stack([c.x["ra"][m] * 0.36, c.x["rp"][m] * 0.10], -1)
        g.set(np.clip(flannel(q[:, 0], q[:, 1]) * 0.8 + 0.055, 0, 0.8), 0.95)
        worn(c, (c.mask("shirt") | m).astype(float), 0.35, 21, 1.7)
        # quilted bodywarmer
        w = k.fab("vest")
        rim = w.raw[:, 0] > 2.5
        navy = np.array([0.020, 0.028, 0.040])
        w.set(navy, 0.52)
        z = w.P[:, 2]
        ph = ((z - z0) / 0.082) % 1
        dl = np.minimum(ph, 1 - ph) * 0.082
        ph = np.arctan2(w.P[:, 0], w.P[:, 1] + 0.01) * 0.19
        w.stitched(np.where(rim, 9, dl), ph, 0.0, 0.0012, pitch=0.004, col=(0.05, 0.06, 0.075), col_amount=0.4)
        c.relief(lambda p: 0.0016 * nz.fbm(p, 60, 2, 0.5, 7, scale=(1, 1, 0.28)) + 0.0010 * nz.fbm(p, 150, 2, 0.5, 8, scale=(1, 1, 0.35)), w.full(np.exp(-dl / 0.014) * ~rim))
        fabric.creases(w, 0.0008, 34, 19)
        zip_ = rim & (np.abs(w.P[:, 0]) < 0.15) & (w.P[:, 1] > 0.05) & (z < J["Neck"][2] - 0.03)
        tooth = smoothstep(0.25, 0.4, np.abs(((z / 0.0034) % 1) - 0.5) * 2 % 1)
        c.over(w.full(zip_), w.full(np.array([0.20, 0.19, 0.17])[None] * (0.3 + 0.7 * tooth)[:, None]), rough=0.35, metal=0.8)
        q = k.fab("collar")
        q.set(navy, 0.55)
        kv, ku = c.x["kv"], c.x["ku"]
        cm = q.f
        c.over(cm * c.x["kin"], np.array([0.055, 0.050, 0.048]), rough=0.95)  # fleece inside
        c.relief(lambda p: 0.0012 * nz.fbm(p, 230, 2, 0.6, 5), cm * c.x["kin"])
        c.over(cm * np.exp(-((kv - 0.50) / 0.035) ** 2) * (1 - c.x["kin"]) * 0.6, np.array([0.4, 0.4, 0.4]), mul=True)
        c.relief(lambda p: 0.0014 * nz.fbm(p, 60, 2, 0.5, 9, scale=(1, 1, 0.3)), cm * (1 - c.x["kin"]))
        ragged = smoothstep(0.1, 0.6, nz.fbm(c.P, 30, 4, 0.6, 77))
        worn(c, (w.f + cm) * (0.4 + 0.6 * ragged), 0.35, 23, 2.6)
        logo(c, w.m, front_point(c, w.m, -0.150, J["UpperChest"][2] - 0.005) + [0, 0.02, 0], LEFT, UP, 0.085, FRONT, ("GRIMSHAW", "HAULAGE"), (0.50, 0.38, 0.12))
        for sx in (-1, 1):
            p = front_point(c, w.m, sx * 0.190, z0 + 0.100)
            pocket(w, p + [0, 0.03, 0], LEFT, UP, 0.125, 0.130, FRONT, flap=0.042)
        # jeans and boots
        t = k.fab("trousers")
        denim(t, (0.040, 0.062, 0.105), (0.19, 0.235, 0.29), 0.6)
        leather(c, c.mask("boots"), (0.070, 0.040, 0.022), 0.5, 95, 0.75, 0.00030, 0.00012)
        dirty_cloth(c, (~c.mask("cap")).astype(float), 0.42)
        stain(c, w.f, front_point(c, w.m, 0.15, z0 + 0.28), 0.030, (0.45, 0.40, 0.34), 0.7, 3)
        stain(c, f.f, front_point(c, f.m, 0.02, z0 + 0.20), 0.035, (0.50, 0.40, 0.28), 0.7, 5, (1, 1, 1.5))
        stain(c, t.f, [J["RightLowerLeg"][0], 0.1, J["RightLowerLeg"][2] + 0.17], 0.05, (0.40, 0.36, 0.32), 0.7, 6)
        pt.grime(c, (c.mask("boots") | c.mask("trousers")).astype(float), 0.35, 0.35, 11, dust=(0.12, 0.10, 0.08), dust_amount=0.5)
        ron_cap(k)
        out["cloth"] = k.finish()
    if "hair" in want:
        h = Head(cid, 3)
        M, P = h.M, h.b.co
        h.lashes()
        h.brows(BROW[cid], 9, 0.0125, bushy=0.35)
        down = np.array([0, 0.05, -1.0])
        mask = face.beard(P, M, tache=False) * (h.b.extra["g_ears"] < 0.3)
        fl = M["ment"][2] - 0.062

        def comb(R, N):
            u = face.along(R, M)
            side = np.sign(R[:, 0]) * smoothstep(0.004, 0.02, np.abs(R[:, 0]))
            return np.stack([side * (0.10 - 0.25 * (u < 0.3)), 0.35 * (1 - u) + 0.05, -np.ones(len(R))], -1)

        def length(L0, L1):
            def f(R):
                u = face.along(R, M)
                front = np.exp(-(R[:, 0] / 0.040) ** 2) * (R[:, 2] < M["lip_low"] + 0.002)
                return L0 * (1 - 0.35 * smoothstep(0.55, 1, u)) + (L1 - L0) * front
            return f
        fall = lambda p, m, t: np.broadcast_to(down, p.shape)
        side = mask * (P[:, 1] < M["ear_front"] + 0.030)  # sideburns: short and dense, down in front of the ear
        h.comb(side, 64, comb, 0.020, 0.0125, (0, 1, 2), 2, 11, tile="short", gap=0.0025, lift=0.18, gravity=0.35, stick=0.7, curl=0.06, slack=0.003, bones="root", flat=0.1, bow=0.10)
        h.comb(mask, 78, comb, length(0.026, 0.046), 0.021, (0, 1, 2), 3, 1, gap=0.004, lift=0.25, gravity=0.55, stick=0.35, curl=0.10, slack=0.012, follow=fall, k=0.25, bones="root", flat=0.1, bow=0.12, floor=fl)
        chin = mask * (P[:, 1] > M["ear_front"] + 0.022)
        h.comb(chin, 74, comb, length(0.030, 0.070), 0.019, (2, 3, 4), 4, 2, gap=0.009, lift=0.42, gravity=0.55, stick=0.35, curl=0.14, slack=0.012, follow=fall, k=0.25, bones="root", flat=0.1, bow=0.12, floor=fl)
        h.comb(chin, 30, comb, length(0.034, 0.074), 0.018, (4,), 3, 9, gap=0.013, lift=0.55, gravity=0.45, stick=0.2, curl=0.22, slack=0.016, follow=fall, k=0.2, bones="root", flat=0.1, bow=0.05, floor=fl)
        tm = face.beard(P, M) * (P[:, 2] > M["lip_top"] - 0.001) * (np.abs(P[:, 0]) < M["half"] + 0.012) * (P[:, 1] > M["mouth"][1] - 0.035)
        tf = lambda R, N: np.stack([np.sign(R[:, 0]) * (0.35 + 9 * np.abs(R[:, 0])), 0.25 + 0 * R[:, 0], -np.ones(len(R))], -1)
        h.comb(tm, 46, tf, 0.031, 0.0125, (0, 1, 1, 2), 3, 5, gap=0.005, lift=0.35, gravity=0.35, stick=0.5, curl=0.09, slack=0.006, follow=fall, k=0.15, bones="root", flat=0.0, bow=0.12)
        # what is left on the head: short, combed back, only below the cap
        sm = ron_scalp(P, M, h.sc) * (P[:, 2] < cap_line(P, h.J) - 0.004)
        back = lambda R, N: np.stack([np.sign(R[:, 0]) * 0.10, -np.ones(len(R)), -0.45 - 9 * np.maximum(M["ear_top"] + 0.025 - R[:, 2], 0)], -1)
        h.comb(sm, 120, back, 0.034, 0.019, (0, 1, 2, 2), 2, 7, tile="short", gap=0.0025, lift=0.18, gravity=0.25, stick=0.75, curl=0.05, flat=0.6, bow=0.08)
        out["hair"] = h.save("wiry", 3, 0.75, col=(0.055, 0.031, 0.018), column_grey=(0.42, 0.50, 0.70, 0.80, 0.68, 0.45, 0.55, 0.62, 0.6), greycol=(0.31, 0.29, 0.265), rough=0.62, root=0.72, tips=(1.10, 1.06, 1.02), brow_col=(0.060, 0.034, 0.020), brow_grey=0.35, relief=0.8)
        HAIR[cid] = h.merge()
    return out


def cap_line(P, J, z_off=0.088, tilt=7.0):
    """Height of the cap's lower edge at the side of each point."""
    return J["Head"][2] + z_off + np.tan(np.radians(tilt)) * (P[:, 1] - J["Head"][1] - 0.01)


def ron_cap(k):
    """WORLD'S BEST DAD. Nobody has told the cap."""
    c = k.c
    f = k.fab("cap")
    m = f.m
    cu, ch, cv, ci = (c.x[n][m] for n in ("cu", "ch", "cv", "cin"))
    P = f.P
    red, foam, mesh = np.array([0.135, 0.016, 0.014]), np.array([0.44, 0.40, 0.33]), np.array([0.115, 0.014, 0.012])
    front = (np.abs(cu) < 0.36) & (cv < 0.5)
    col = np.where(front[:, None], foam, mesh)
    col = np.where((cv > 0.5)[:, None], red, col)
    f.set(col, 0.88)
    # plastic mesh at the back
    g = ~front & (cv < 0.5) & (ci < 0.5) & (ch > 0.10)
    a = cu * 0.29
    b = P[:, 2]
    hx = np.minimum(np.abs(((a / 0.0052 + np.floor(b / 0.0045) * 0.5) % 1) - 0.5) * 2, np.abs(((b / 0.0045) % 1) - 0.5) * 2)
    hole = g * smoothstep(0.62, 0.35, 1 - hx)
    c.over(f.full(hole * 0.85), np.array([0.010, 0.006, 0.006]), rough=0.95)
    c.relief_map(f.full(-0.0009 * hole))
    # seams: panel edge, band, rows on the peak
    d = np.where(cv < 0.5, np.minimum(np.abs(np.abs(cu) - 0.36) * 0.29, np.where(np.abs(cu) < 0.36, np.abs(cu) * 0.29 + 0.0015, 9)), 9)
    f.stitched(d, b, 0.004, 0.0009, col=(0.30, 0.27, 0.22), col_amount=0.5)
    r = np.abs((((P[:, 1]) / 0.0095) % 1) - 0.5) * 0.0095
    f.stitched(np.where((cv > 0.5) & (ci < 0.5), r, 9), P[:, 0], 0.0, 0.0006, pitch=0.0036, col=(0.22, 0.05, 0.045), col_amount=0.5, groove=False)
    # print
    at = front_point(c, m, 0.0, np.percentile(P[front][:, 2], 55) + 0.0135)
    ink = np.array([0.025, 0.030, 0.085])
    T = [text_mask(t, 80, 0.05, 4) for t in ("WORLD'S", "BEST", "DAD")]
    y = 0.0225
    for t, w in zip(T, (0.066, 0.050, 0.058)):
        h = w * t.shape[0] / t.shape[1]
        a = decal(c, m, t, at + [0, 0.02, y - h / 2], LEFT, (0, -0.25, 1), w, FRONT)
        wear = smoothstep(-0.55, 0.15, nz.fbm(c.P, 210, 4, 0.65, 31))
        c.over(a * (0.35 + 0.6 * wear), ink if w != 0.058 else np.array([0.20, 0.018, 0.016]), rough=0.8)
        y -= h + 0.0045
    # sweat and oil: band, peak edge where the fingers go
    s = smoothstep(0.30, 0.02, ch) * (cv < 0.5) + smoothstep(0.62, 0.95, ch) * (cv > 0.5) * 0.7
    n = 0.5 + nz.fbm01(P, 60, 4, 0.6, 9)
    c.over(f.full(np.clip(s * n, 0, 1) * 0.62), np.array([0.42, 0.33, 0.24]), mul=True)
    salt = np.exp(-((ch - 0.30 - 0.05 * nz.fbm(P, 30, 3, 0.6, 12)) / 0.018) ** 2) * (cv < 0.5)
    c.over(f.full(salt * 0.35), np.array([0.50, 0.47, 0.42]))
    dirty_cloth(c, f.f, 0.40, 15)


def ron_scalp(P, M, sc):
    """Receding: the front corners are empty, thin on the crown."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    line = M["ey"] - 0.055 + 0.030 * np.exp(-(x / 0.022) ** 2) - 0.010 * np.abs(x) / 0.05  # front edge
    side = smoothstep(M["ez"] + 0.075, M["ez"] + 0.050, z)
    front = np.maximum(smoothstep(line + 0.006, line - 0.006, y), side * smoothstep(M["ear_front"] + 0.012, M["ear_front"] + 0.002, y))
    return np.clip(sc * 1.6, 0, 1) * front


def logo(c, m, at, right, up, width, normal, lines, col, back=None, edge=None):
    """Embroidered patch or print with one or more lines of text."""
    T = [text_mask(t, 72, 0.03, 3) for t in lines]
    W = max(t.shape[1] for t in T) + 40
    H = sum(int(t.shape[0] * 1.35) for t in T) + 40
    im = np.zeros((H, W))
    y = 26
    for t in T:
        s = min(1.0, (W - 40) / t.shape[1])
        x = (W - t.shape[1]) // 2
        im[y:y + t.shape[0], x:x + t.shape[1]] = np.maximum(im[y:y + t.shape[0], x:x + t.shape[1]], t)
        y += int(t.shape[0] * 1.35)
    Y, X = np.mgrid[0:H, 0:W]
    fr = np.minimum(np.minimum(X, W - 1 - X), np.minimum(Y, H - 1 - Y))
    if back is not None:
        c.over(decal(c, m, (fr > 2).astype(float), at, right, up, width, normal) * 0.95, np.asarray(back), rough=0.85)
    ring = ((fr > 5) & (fr < 11)).astype(float)
    a = np.maximum(im, ring)
    q = decal(c, m, a, at, right, up, width, normal)
    c.over(q * (0.8 + 0.25 * nz.fbm(c.P, 500, 2, 0.6, 3)), np.asarray(col), rough=0.7)
    c.relief_map(0.0006 * q)
    return q


# ================================================================ things several people wear
def picture(c, m, img, x, y, amount=1.0, rough=0.35):
    """Colours texels from an RGB image (sRGB 0..1); x, y: 0..1 from the left / top."""
    from scipy.ndimage import map_coordinates
    H, W = img.shape[:2]
    q = np.stack([map_coordinates(img[..., k], [y * H - 0.5, x * W - 0.5], order=1, mode="nearest") for k in range(3)], -1)
    full = np.zeros((len(c.P), 3))
    full[m] = atlas.to_linear(q)
    c.over(m.astype(float) * amount, full, rough=rough)


def id_card(lines, photo=(0.62, 0.50, 0.42), hair=(0.25, 0.17, 0.11), band=(30, 70, 120), size=(240, 360)):
    """A laminated staff card, drawn."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = size
    im = Image.new("RGB", (W, H), (226, 224, 214))
    d = ImageDraw.Draw(im)
    f = lambda s: ImageFont.load_default(s)

    def mid(y, t, s, col):
        d.text(((W - d.textlength(t, font=f(s))) / 2, y), t, fill=col, font=f(s))
    d.rectangle([0, 0, W, 78], fill=band)
    mid(10, lines[0], 27, (240, 240, 235))
    mid(44, lines[1], 20, (240, 240, 235))
    x0, y0 = W // 2 - 55, 92
    d.rectangle([x0, y0, x0 + 110, y0 + 130], fill=(150, 160, 165))
    sk, hc = tuple(int(255 * v) for v in photo), tuple(int(255 * v) for v in hair)
    d.ellipse([x0 + 10, y0 + 96, x0 + 100, y0 + 190], fill=band)
    d.ellipse([x0 + 27, y0 + 14, x0 + 83, y0 + 90], fill=hc)
    d.ellipse([x0 + 34, y0 + 26, x0 + 76, y0 + 88], fill=sk)
    d.rectangle([x0 - 2, y0 + 131, x0 + 112, y0 + 192], fill=(226, 224, 214))
    mid(232, lines[2], 38, (25, 25, 30))
    mid(280, lines[3], 23, (150, 25, 25))
    for k in range(38):
        if (k * 7919) % 5 < 3:
            d.rectangle([24 + k * 5, 320, 26 + k * 5, 346], fill=(25, 25, 30))
    return np.asarray(im, np.float32) / 255.0


def cotton(k, f, col, rough=0.9, keep=0.6, stitch=None, at=0.006, fuzz=0.10, grain=0.00018, depth=0.0007, photo=True):
    """Plain dyed cloth: keeps the photo's light and dark, stitched seams, weave."""
    if photo and f.name in k.c.hp and k.c.hp[f.name].p.mat.get("diffuse"):
        recolour(k.c, f.m, col, keep)
    else:
        f.set(np.asarray(col))
    n = 0.90 + 0.20 * nz.fbm01(f.P, 14, 4, 0.6, 5)
    k.c.alb[f.m] *= n[:, None]
    k.c.rough[f.m] = rough
    if f.name in k.c.hit:
        d, al, hem = f.seams()
        f.stitched(d, al, at, depth, col=stitch if stitch is not None else np.asarray(col) * 1.5)
        f.grain(720, grain)
    if fuzz:
        fabric.fuzz(f, fuzz)


def metal_bits(c, m, col=(0.55, 0.52, 0.46), rough=0.28):
    c.alb[m] = np.asarray(col)
    c.rough[m] = rough
    c.metal[m] = 1.0


def specs(k, col=(0.030, 0.020, 0.014), rough=0.30, metal=0.0, blotch=0.0, col2=(0.12, 0.05, 0.02)):
    """Spectacle frames; blotch: tortoiseshell."""
    c = k.c
    m = c.mask("glasses")
    a = smoothstep(-0.1, 0.35, nz.fbm(c.P[m], 170, 3, 0.55, 9))[:, None] * blotch
    c.alb[m] = np.asarray(col) * (1 - a) + np.asarray(col2) * a
    c.rough[m] = rough
    c.metal[m] = metal
    c.ao[m] = np.maximum(c.ao[m], 0.6)


# ================================================================ Denise
def denise(want):
    cid, out = "denise", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(0.98, 0.90, 0.86), sat=0.88, wrinkles=1.15, dark=0.90)
        M, P = s.M, s.P
        s.ruddy(0.35, 0.30, 0.3, 0.4).tired(0.90, 0.9, (0.60, 0.44, 0.54)).freckles(0.14, where=s.head).knuckles(0.45).hand_veins(0.35, colour=0.4).nail_paint(0.15)
        s.lines(forehead=0.45, crows=0.65, folds=0.62, mouth=0.55, frown=0.45)
        h = Head(cid, 5)
        T, N = h.scalp_point((0.05, -0.80, 0.60))
        s.under_hair(smoothstep(0.55, 0.95, s.soft_scalp()), (0.036, 0.022, 0.014), 0.9).hairline(lambda R, n: T + N * 0.012 - R, (0.046, 0.028, 0.018), grey=0.10, greycol=(0.20, 0.18, 0.16))
        s.brows(BROW[cid], (0.050, 0.030, 0.019), 0.66)
        s.mul(s.lips * 0.5, (0.86, 0.66, 0.64))
        out["skin"] = s.finish()
    if "eyes" in want:
        out["eyes"] = eyes(cid, iris=(0.085, 0.115, 0.060), inner=(0.17, 0.095, 0.035), sclera=(0.60, 0.52, 0.47), veins=0.95, seed=4)
    if "teeth" in want:
        out["teeth"] = teeth(cid, (0.56, 0.48, 0.35), stain=0.25)
    if "cloth" in want:
        k = Clothes(cid)
        c, J = k.c, k.J
        f = k.fab("tunic")
        z0 = J["Hips"][2]
        cotton(k, f, (0.030, 0.100, 0.165), 0.86, 0.35, stitch=(0.05, 0.14, 0.22), photo=False)
        d, al, hem = f.seams()
        hd = np.where(hem & (f.P[:, 2] > z0 + 0.12), d, 9.0)  # white binding at the neck and the sleeves
        trim = smoothstep(0.0098, 0.0090, hd)
        c.over(f.full(trim), np.array([0.56, 0.56, 0.53]), rough=0.85)
        c.relief_map(f.full(0.0008 * smoothstep(0.0105, 0.0090, hd)))
        f.stitched(np.where(hd < 0.03, np.abs(hd - 0.0098), 9), al, 0.0018, 0.0006, col=(0.30, 0.30, 0.29), groove=False)
        f.stitched(np.where(hem & (f.P[:, 2] < z0 + 0.05), np.abs(d - 0.020), 9), al, 0.0, 0.0008, col=(0.05, 0.14, 0.22), groove=False)
        fabric.creases(f, 0.0007, 34, 19)
        for sx in (-1, 1):
            pocket(f, front_point(c, f.m, sx * 0.095, z0 - 0.055) + [0, 0.02, 0], LEFT, UP, 0.115, 0.125, FRONT)
        p = front_point(c, f.m, 0.085, J["UpperChest"][2] - 0.035)
        pocket(f, p + [0, 0.02, 0], LEFT, UP, 0.080, 0.090, FRONT)
        for i, (dx, col) in enumerate(((-0.018, (0.02, 0.02, 0.022)), (-0.006, (0.30, 0.02, 0.018)), (0.007, (0.02, 0.05, 0.20)))):
            pen = np.ones((60, 8))
            c.over(decal(c, f.m, pen, p + [dx, 0.02, 0.048 + 0.003 * i], LEFT, UP, 0.0055, FRONT), np.asarray(col), rough=0.3)
            c.over(decal(c, f.m, pen, p + [dx - 0.0012, 0.02, 0.046 + 0.003 * i], LEFT, UP, 0.0016, FRONT) * 0.8, np.array([0.5, 0.5, 0.48]), rough=0.3)
        t = k.fab("trousers")
        cotton(k, t, (0.016, 0.019, 0.032), 0.88, 0.5)
        c.over(c.mask("shoes").astype(float) * 0.35, np.array([0.70, 0.66, 0.60]), mul=True)
        # lanyard, card, fob watch
        l = c.mask("lanyard")
        L = 1.05
        txt = text_mask("ST JUDE'S HOSPITAL      ", 40, 0.02, 2)
        x = (c.x["ra"][l] * L / (0.0085 * txt.shape[1] / txt.shape[0])) % 1
        y = 0.5 + c.x["rb"][l] * 0.5 * 0.013 / 0.0085
        from scipy.ndimage import map_coordinates
        v = map_coordinates(np.pad(txt, 2), [y * txt.shape[0] + 1.5, x * txt.shape[1] + 1.5], order=1)
        c.alb[l] = np.array([0.075, 0.018, 0.090]) + v[:, None] * 0.5
        c.rough[l] = 0.7
        m = c.mask("badge")
        c.alb[m] = np.array([0.48, 0.48, 0.46])
        c.rough[m] = 0.25
        fm = m & (c.x["cf"] > 0.5)
        picture(c, fm, id_card(("ST. JUDE'S", "HOSPITAL TRUST", "DENISE", "NIGHT STAFF")), 0.5 + 0.5 * c.x["cx"][fm], 0.5 - 0.5 * c.x["cy"][fm])
        m = c.mask("fob")
        metal_bits(c, m)
        q = c.P[m]
        lo = q[:, 2].min()
        ce = np.array([q[q[:, 2] < lo + 0.03][:, 0].mean(), 0, lo + 0.0155])
        d = np.hypot(q[:, 0] - ce[0], q[:, 2] - ce[2])
        an = np.arctan2(q[:, 0] - ce[0], q[:, 2] - ce[2])
        face_ = (d < 0.0122) & (c.N0[m][:, 1] > 0.5)
        dial = np.where(((np.abs(((an / (2 * np.pi) * 12) % 1) - 0.5) > 0.42) & (d > 0.009))[:, None], 0.03, 0.70) * np.ones(3)
        hand = ((np.abs(an - 0.6) < 0.16) & (d < 0.007)) | ((np.abs(an + 1.9) < 0.10) & (d < 0.0105)) | (d < 0.0014)
        dial[hand] = 0.02
        i = np.nonzero(m)[0][face_]
        c.alb[i], c.metal[i], c.rough[i] = dial[face_], 0.0, 0.12
        dirty_cloth(c, (f.f + t.f), 0.30, col=(0.48, 0.44, 0.42))
        stain(c, f.f, front_point(c, f.m, -0.045, J["Spine"][2] + 0.03), 0.030, (0.45, 0.30, 0.18), 0.75, 3, (1, 1, 1.4))  # coffee
        for x0, z, rr in ((0.060, J["Spine"][2] + 0.02, 0.006), (0.072, J["Spine"][2] + 0.005, 0.004), (0.050, z0 + 0.02, 0.0045)):
            p = front_point(c, f.m, x0, z)
            c.over(smoothstep(rr, rr * 0.6, np.linalg.norm(c.P - p, axis=1)) * 0.85 * f.f, np.array([0.045, 0.007, 0.006]), rough=0.7)
        out["cloth"] = k.finish()
    if "hair" in want:
        h = Head(cid, 5)
        M = h.M
        h.lashes()
        T, N = h.scalp_point((0.05, -0.80, 0.60))
        sc = h.sc
        pull = lambda R, n: T + N * 0.012 - R
        dist = lambda R: np.clip(np.linalg.norm(T - R, axis=1) * 1.12, 0.03, 0.17)
        h.comb(sc, 90, pull, dist, 0.026, (0, 1, 2, 3), 5, 1, gap=0.0035, lift=0.12, gravity=0.0, stick=0.8, curl=0.03, slack=0.004, k=0.6, steps=12, flat=0.5)
        line = sc * (np.linalg.norm(h.b.co - T, axis=1) > 0.055)
        h.comb(line, 60, pull, dist, 0.022, (0, 1, 2, 4), 5, 2, gap=0.0065, lift=0.25, gravity=0.0, stick=0.6, curl=0.08, slack=0.007, k=0.5, steps=12, flat=0.5)
        h.bun(T, N, 0.036, 26, 0.017, 0.80, loose=0.22)
        # what the shift has worked loose
        for sg in (-1, 1):
            for i in range(4):
                p = np.array([sg * (0.052 + 0.003 * i), M["ear_front"] + 0.024 - 0.008 * i, M["ez"] + 0.058 - 0.010 * i])
                q, n, _ = h.project(p[None], np.array([[sg, 0.3, 0.2]]))
                h.strands_from(q, [[sg * 0.10, 0.30 - 0.12 * i, -0.55]], 0.085 + 0.030 * h.rng.random(), 0.0060, 4 if i % 2 else 1, 6, gravity=0.9, curl=0.09, gap=0.003, k=0.0, stick=0.55)
        nape = sc * (h.b.co[:, 2] < M["ear_low"] + 0.004)
        h.comb(nape, 16, (0.1, -0.5, -1.0), 0.045, 0.010, (3,), 2, 7, tile="short", gap=0.004, lift=0.5, gravity=0.3, stick=0.1, curl=0.25)
        out["hair"] = h.save("straight", 5, col=(0.062, 0.036, 0.022), column_grey=(0.10, 0.06, 0.12, 0.05, 0.10, 0.1, 0.1, 0.1, 0.1), greycol=(0.30, 0.275, 0.25), root=0.72, tips=(1.35, 1.25, 1.12), rough=0.52, brow_col=(0.055, 0.033, 0.021), relief=0.8)
        HAIR[cid] = h.merge()
    return out


# ================================================================ Father Mike
def father_mike(want):
    cid, out = "father_mike", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(1.0, 0.92, 0.88), sat=0.95, wrinkles=1.3, dark=0.94)
        M, P = s.M, s.P
        s.ruddy(0.65, 0.55, 0.5, 0.5).capillaries(0.6).tired(0.35, 0.8).spots(0.55, density=0.30).knuckles(0.4).hand_veins(1.0, colour=0.5).nail_paint(0.05)
        s.lines(forehead=1.0, crows=0.85, folds=0.85, mouth=0.75, frown=0.35)
        s.under_hair(smoothstep(0.55, 0.95, s.soft_scalp()), (0.27, 0.25, 0.225), 0.62, seed=93)
        s.hairline(mike_flow(M), (0.24, 0.215, 0.185), 9000, 0.022, grey=0.75, greycol=(0.46, 0.44, 0.41))
        s.brows(BROW[cid], (0.24, 0.21, 0.18), 0.60, grey=0.6, greycol=(0.44, 0.42, 0.38))
        s.shadow(face.beard(P, M, 0.0, 0.006) * s.head, 0.16, (0.45, 0.43, 0.40), 0.30)
        out["skin"] = s.finish()
    if "eyes" in want:
        out["eyes"] = eyes(cid, iris=(0.150, 0.215, 0.260), inner=(0.22, 0.20, 0.13), sclera=(0.60, 0.53, 0.45), veins=0.6, yellow=0.3, seed=7, limbus=0.6)
    if "teeth" in want:
        out["teeth"] = teeth(cid, (0.50, 0.41, 0.27), stain=0.45)
    if "cloth" in want:
        k = Clothes(cid)
        c, J = k.c, k.J
        f = k.fab("jacket")
        white = smoothstep(0.25, 0.45, lum(c.alb[f.m]))
        cotton(k, f, (0.017, 0.0165, 0.0185), 0.80, 0.45, stitch=(0.022, 0.021, 0.023), at=0.0045)
        c.over(f.full(white), np.array([0.014, 0.0135, 0.0145]), rough=0.75)
        k.buttons("jacket", (0.020, 0.018, 0.017), rough=0.30)
        t = k.fab("trousers")
        cotton(k, t, (0.017, 0.0165, 0.0185), 0.82, 0.45, at=0.0045)
        s = k.fab("shirt")
        s.set(np.array([0.013, 0.0128, 0.0145]), 0.72)
        x = np.abs(s.P[:, 0])
        s.stitched(np.abs(x - 0.015), s.P[:, 2], 0.0045, 0.0007, col=(0.02, 0.02, 0.022))
        fabric.creases(s, 0.0010, 20, 17)
        for z in np.arange(J["Neck"][2] - 0.03, J["Chest"][2] - 0.02, -0.075):
            p = front_point(c, s.m, 0.0, z)
            d = np.linalg.norm(c.P - p, axis=1)
            c.over(smoothstep(0.0056, 0.0050, d) * s.f, np.array([0.030, 0.029, 0.030]), rough=0.25)
            c.relief_map(0.0012 * smoothstep(0.0058, 0.0046, d) * s.f)
        # the collar: black band, white tab in front
        m = c.mask("collar")
        ku, kv = c.x["ku"][m], c.x["kv"][m]
        tab = smoothstep(0.115, 0.105, np.abs(ku))
        c.alb[m] = np.array([0.014, 0.0135, 0.015]) * (1 - tab[:, None]) + np.array([0.66, 0.65, 0.60]) * tab[:, None]
        c.rough[m] = 0.72 - 0.30 * tab
        g = k.fab("collar")
        c.relief_map(g.full(0.0010 * smoothstep(0.112, 0.120, np.abs(ku))))
        m = c.mask("cross")
        cord = np.linalg.norm(c.P[m] - c.P[m][np.argmin(c.P[m][:, 2])], axis=1) > 0.085
        w = c.P[m]
        gr = nz.fbm(w * [6, 6, 0.35], 90, 3, 0.6, 4)
        c.alb[m] = np.where(cord[:, None], np.array([0.020, 0.016, 0.013]), np.array([0.105, 0.052, 0.024]) * (1 + 0.6 * gr[:, None]))
        c.rough[m] = np.where(cord, 0.9, 0.42)
        leather(c, c.mask("shoes"), (0.016, 0.0135, 0.0125), 0.30, 95, 0.45, 0.00012, 0.00004)
        # lint, chalk of the collar, candle wax
        lint = smoothstep(0.55, 0.85, nz.fbm(c.P, 330, 2, 0.6, 41)) * smoothstep(-0.1, 0.5, nz.fbm(c.P, 14, 3, 0.6, 42))
        c.over(lint * (f.f + t.f) * 0.20, np.array([0.22, 0.21, 0.19]))
        up = smoothstep(0.35, 0.9, c.N0[:, 2]) * f.f
        c.over(up * 0.14 * nz.fbm01(c.P, 70, 4, 0.6, 43), np.array([0.25, 0.24, 0.22]))  # dandruff and dust on the shoulders
        dirty_cloth(c, f.f + t.f, 0.22, col=(0.6, 0.58, 0.55))
        worn(c, (f.f + t.f) * smoothstep(0.0, 0.5, nz.fbm(c.P, 20, 3, 0.6, 9)), 0.30, 21, 2.2)
        out["cloth"] = k.finish()
    if "hair" in want:
        h = Head(cid, 6)
        M, P = h.M, h.b.co
        h.lashes()
        h.brows(BROW[cid], 10, 0.0145, 0.0068, bushy=0.75)
        flow = mike_flow(M)
        top = flow.top
        sc = h.sc * (P[:, 1] < M["hairline"][1] - 0.010 - 0.004 * smoothstep(0.02, 0.05, np.abs(P[:, 0])) * 4)
        ln = lambda R: 0.030 + 0.040 * top(R)
        h.comb(sc, 175, flow, ln, 0.024, (0, 1, 2), 3, 1, tile="short", gap=0.003, lift=0.22, gravity=0.15, stick=0.7, curl=0.05, slack=0.005, k=0.4)
        up = sc * (P[:, 2] > M["ear_top"] + 0.02)
        h.comb(up, 84, flow, lambda R: ln(R) * 1.12, 0.021, (0, 1, 2, 3), 4, 2, gap=0.0065, lift=0.32, gravity=0.10, stick=0.6, curl=0.07, slack=0.007, k=0.4)
        out["hair"] = h.save("straight", 6, 0.7, col=(0.30, 0.275, 0.24), column_grey=(0.85,) * 9, greycol=(0.62, 0.60, 0.56), root=0.80, tips=(1.02, 1.02, 1.0), rough=0.52, brow_col=(0.42, 0.40, 0.36), brow_grey=0.6, relief=0.8, vary=0.2)
        HAIR[cid] = h.merge()
    return out


def mike_flow(M, px=-0.034):
    """Parting on his left, combed over to the right; back and sides down."""
    top = lambda R: smoothstep(M["ear_top"] + 0.018, M["ear_top"] + 0.055, R[:, 2]) * (R[:, 0] > px - 0.002)

    def flow(R, N):
        w = top(R)[:, None]
        over = np.array([0.85, -0.55, 0.0]) + 0 * R
        down = np.stack([np.sign(R[:, 0]) * 0.05, -0.55 - 0.3 * (R[:, 1] > M["ear_front"]), -1.0 + 0 * R[:, 0]], -1)
        return over * w + down * (1 - w)
    flow.top = top
    return flow


# ================================================================ Kev
def kev(want):
    cid, out = "kev", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(0.95, 0.915, 0.88), sat=0.80, wrinkles=0.7, dark=0.93)
        M, P = s.M, s.P
        s.ruddy(0.45, 0.22, 0.55, 0.6).tired(0.95, 0.9, (0.58, 0.44, 0.55)).knuckles(0.45).hand_veins(0.5, colour=0.5).nail_paint(0.35)
        # spots
        rng = np.random.default_rng(8)
        for _ in range(16):
            x, z = rng.normal(0, 0.030), rng.choice([rng.uniform(-0.085, -0.055), rng.uniform(0.030, 0.060), rng.uniform(-0.05, -0.03)])
            p = s.on_face((x if abs(x) > 0.008 else 0.02, z))
            r0 = rng.uniform(0.0016, 0.0030)
            d = np.linalg.norm(P - p, axis=1)
            s.mul(np.exp(-(d / (r0 * 1.7)) ** 2) * 0.75 * (1 - s.lips), (1.0, 0.52, 0.48))
            s.c.over(smoothstep(r0 * 0.45, r0 * 0.2, d) * 0.5 * (rng.random() < 0.4) * (1 - s.lips), np.array([0.55, 0.42, 0.28]))
            s.c.relief_map(0.0005 * np.exp(-(d / r0) ** 2))
        bd = face.beard(P, M, -0.006, 0.004) * s.head * smoothstep(0.35, 0.05, s.lips)
        patch = smoothstep(-0.25, 0.35, nz.fbm(P, 45, 3, 0.6, 12))
        s.shadow(bd * (0.35 + 0.65 * patch), 0.22, (0.075, 0.045, 0.028), 0.85, density=0.38)
        s.under_hair(smoothstep(0.50, 0.90, s.soft_scalp()), (0.055, 0.035, 0.021), 0.85).brows(BROW[cid], (0.060, 0.038, 0.023), 0.62)
        s.hairline((0, -0.3, -1.0), (0.055, 0.035, 0.021), 7000, 0.020)
        ax = np.abs(P[:, 0])
        full = face.beard(P, M) * s.head * (1 - s.lips)
        goat = full * smoothstep(0.026, 0.012, ax) * (P[:, 2] < M["lip_low"] - 0.001) * (P[:, 1] > M["chin"][1] - 0.045)
        tuft = s.head * smoothstep(0.30, 0.02, s.lips) * smoothstep(M["mouth"][2] + 0.002, M["mouth"][2] + 0.005, P[:, 2]) * smoothstep(M["sub"][2] - 0.001, M["sub"][2] - 0.005, P[:, 2] + 0.10 * ax)
        tuft = tuft * smoothstep(M["half"] + 0.005, M["half"] - 0.006, ax) * (P[:, 1] > M["mouth"][1] - 0.03) * (0.45 + 0.55 * smoothstep(0.003, 0.010, ax))
        s.fur(goat, (0, 0.15, -1.0), (0.070, 0.044, 0.026), 1300, 0.0095, 151, spread=0.30)
        s.fur(tuft, lambda R, n: np.stack([np.sign(R[:, 0]) * 0.55, 0.1 + 0 * R[:, 0], -np.ones(len(R))], -1), (0.070, 0.044, 0.026), 380, 0.0062, 152, spread=0.25)
        s.fur(bd * patch, (0, 0.1, -1.0), (0.070, 0.044, 0.026), 1400, 0.0028, 153, spread=0.45)
        s.mul(s.lips * 0.6, (0.82, 0.74, 0.74))
        s.tee((0.055, 0.054, 0.056))
        out["skin"] = s.finish()
    if "eyes" in want:
        out["eyes"] = eyes(cid, iris=(0.115, 0.095, 0.055), inner=(0.16, 0.09, 0.03), sclera=(0.60, 0.50, 0.46), veins=1.2, pupil=0.50, seed=9)
    if "teeth" in want:
        out["teeth"] = teeth(cid, (0.62, 0.54, 0.38), stain=0.25)
    if "cloth" in want:
        k = Clothes(cid)
        c, J = k.c, k.J
        f = k.fab("hoodie")
        f.set(np.array([0.052, 0.098, 0.102]), 0.94)
        c.alb[f.m] *= (0.80 + 0.40 * nz.fbm01(f.P, 11, 5, 0.6, 5))[:, None]
        d, al, hem = f.seams(minimum=0.03)
        c.relief(lambda p: 0.0005 * nz.fbm(p, 330, 3, 0.65, 7), f.f)
        fabric.fuzz(f, 0.30)
        # ribbed cuffs and waistband
        for s_, sg in SIDES:
            A, B = J[s_ + "LowerArm"], J[s_ + "Hand"]
            ax = norm(B - A)
            t = (f.P - B) @ ax
            on = (cw(c, s_ + "Hand", s_ + "LowerArm")[f.m] > 0.4) & (t > -0.050)
            q = f.P - B - t[:, None] * ax
            u = np.arctan2(q @ np.cross(ax, [0, 0, 1.0]), q @ norm(np.array([0, 0, 1.0]) - ax * ax[2])) * 0.036
            rb = 0.5 + 0.5 * np.cos(u / 0.0042 * 2 * np.pi)
            c.relief_map(f.full(0.0011 * rb * on))
            c.over(f.full(on * (1 - rb) * 0.45), np.array([0.45, 0.45, 0.45]), mul=True)
            c.over(f.full(np.exp(-((t + 0.050) / 0.0022) ** 2) * (cw(c, s_ + "LowerArm")[f.m] > 0.4) * 0.7), np.array([0.45, 0.42, 0.42]), mul=True)
        zb = np.percentile(f.P[:, 2], 0.3)
        band = f.P[:, 2] < zb + 0.050
        u = np.arctan2(f.P[:, 0], f.P[:, 1] - J["Hips"][1]) * 0.16
        rb = 0.5 + 0.5 * np.cos(u / 0.0046 * 2 * np.pi)
        ok = band & (cw(c, "Hips", "Spine", "LeftUpperLeg", "RightUpperLeg")[f.m] > 0.5)
        c.relief_map(f.full(0.0011 * rb * ok))
        c.over(f.full(ok * (1 - rb) * 0.45), np.array([0.45, 0.45, 0.45]), mul=True)
        c.over(f.full(np.exp(-((f.P[:, 2] - zb - 0.050) / 0.0022) ** 2) * 0.6 * (cw(c, "Hips", "Spine")[f.m] > 0.4)), np.array([0.45, 0.42, 0.42]), mul=True)
        # zip
        zl = (f.P[:, 1] > J["Chest"][1]) & (np.abs(f.P[:, 0]) < 0.0055) & (f.P[:, 2] < J["Neck"][2])
        to = smoothstep(0.25, 0.4, np.abs(((f.P[:, 2] / 0.0036) % 1) - 0.5) * 2 % 1)
        c.over(f.full(zl), f.full(np.array([0.23, 0.22, 0.20])[None] * (0.35 + 0.65 * to)[:, None]), rough=0.35, metal=0.8)
        f.stitched(np.where(f.P[:, 1] > J["Chest"][1], np.abs(np.abs(f.P[:, 0]) - 0.0135), 9), f.P[:, 2], 0.0, 0.0008, col=(0.10, 0.16, 0.165), groove=False)
        # TO THE MOON
        ch = front_point(c, f.m, -0.0, J["UpperChest"][2] - 0.055)
        moon_print(c, f, ch + [0, 0.05, 0])
        for sx in (-1, 1):  # kangaroo pocket halves
            p = front_point(c, f.m, sx * 0.085, J["Spine"][2] - 0.005)
            pocket(f, p + [0, 0.03, 0], LEFT, UP, 0.125, 0.130, FRONT)
        t = k.fab("trousers")
        cotton(k, t, (0.040, 0.040, 0.043), 0.90, 0.5)
        worn(c, t.f, 0.45, 21, 2.0)
        m = c.mask("beanie")
        g = k.fab("beanie")
        recolour(c, m, (0.205, 0.105, 0.022), 1.0)
        c.rough[m] = 0.95
        c.relief(lambda p: 0.0007 * nz.fbm(p, 300, 2, 0.6, 7), g.f)
        fabric.fuzz(g, 0.25)
        dirty_cloth(c, f.f + t.f + g.f, 0.42)
        stain(c, f.f, front_point(c, f.m, 0.055, J["Chest"][2] - 0.02), 0.036, (0.50, 0.42, 0.28), 0.8, 3, (1, 1, 1.6))
        stain(c, f.f, front_point(c, f.m, -0.075, J["Spine"][2] + 0.06), 0.020, (0.45, 0.36, 0.25), 0.8, 5)
        stain(c, t.f, [J["LeftUpperLeg"][0], 0.12, J["LeftLowerLeg"][2] + 0.16], 0.040, (0.45, 0.42, 0.38), 0.7, 6)
        pt.grime(c, c.mask("shoes").astype(float), 0.4, 0.2, 11, dust=(0.14, 0.12, 0.10), dust_amount=0.6)
        out["cloth"] = k.finish()
    if "hair" in want:
        h = Head(cid, 7)
        M, P = h.M, h.b.co
        h.lashes(True)
        low = h.under("beanie", -0.004)
        sc = h.sc * low
        down = lambda R, N: np.stack([np.sign(R[:, 0]) * 0.25, np.where(R[:, 1] > M["ear_front"] + 0.01, 0.55, -0.25), -np.ones(len(R))], -1)
        side = sc * (P[:, 1] < M["ear_front"] + 0.030)
        h.comb(side, 78, down, 0.058, 0.016, (1, 2, 3), 4, 1, gap=0.0030, lift=0.04, gravity=0.8, stick=0.70, curl=0.07, slack=0.004, k=0.40)
        fr = h.sc * low * (P[:, 1] > M["ear_front"] + 0.025)
        if (fr * h.outer > 0.5).sum() > 4:
            h.comb(fr, 18, down, 0.040, 0.011, (2, 3, 4), 4, 3, gap=0.0035, lift=0.3, gravity=0.7, stick=0.35, curl=0.16, slack=0.008, k=0.2)
        out["hair"] = h.save("straight", 7, 0.8, col=(0.085, 0.054, 0.032), column_grey=(0.0,) * 9, root=0.62, tips=(1.25, 1.2, 1.1), rough=0.46, greasy=0.8, brow_col=(0.060, 0.038, 0.023), relief=0.8)
        HAIR[cid] = h.merge()
    return out


def moon_print(c, f, at):
    """A rocket, a coin and a promise, washed about forty times."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 720, 620
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    d.ellipse([190, 40, 530, 380], fill=255)
    for x, y, q in ((300, 130, 34), (420, 210, 48), (330, 280, 24), (440, 110, 20), (260, 220, 18)):
        d.ellipse([x - q, y - q, x + q, y + q], fill=130)
    d.polygon([(150, 372), (188, 300), (330, 176), (402, 150), (378, 222), (250, 360), (180, 398)], fill=0)
    d.polygon([(168, 372), (200, 306), (334, 188), (388, 164), (368, 216), (244, 346), (180, 384)], fill=255)
    d.ellipse([290, 214, 326, 250], fill=0)
    for k in range(5):
        d.line([(150 - k * 16, 392 + k * 6), (96 - k * 10, 446 + k * 4)], fill=230, width=7)
    font = ImageFont.load_default(104)
    t = "TO THE MOON"
    font = ImageFont.load_default(int(104 * 690 / d.textlength(t, font=font)))
    d.text(((W - d.textlength(t, font=font)) / 2, 440), t, fill=255, font=font, stroke_width=3, stroke_fill=255)
    a = np.asarray(im, np.float32) / 255
    q = decal(c, f.m, a, at, LEFT, UP, 0.215, FRONT)
    crack = smoothstep(0.80, 0.93, nz.ridged(nz.warp(c.P, 60, 0.003, 5), 85, 2, 0.5, 9))
    fade = 0.55 + 0.6 * nz.fbm01(c.P, 40, 4, 0.65, 33)
    c.over(np.clip(q * fade * (1 - 0.85 * crack), 0, 1) * 0.92, np.array([0.50, 0.42, 0.20]), rough=0.62)
    c.relief_map(0.0003 * q * (1 - crack))


# ================================================================ Svetlana
def svetlana(want):
    cid, out = "svetlana", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(0.98, 0.89, 0.82), sat=0.95, wrinkles=1.35, dark=0.90)
        M, P = s.M, s.P
        s.ruddy(0.40, 0.35, 0.3, 0.5).tired(0.50, 0.7).freckles(0.18, where=s.head).knuckles(0.75, 0.30).hand_veins(0.7).nail_paint(0.0)
        s.lines(forehead=0.55, crows=0.75, folds=0.75, mouth=0.55, frown=0.9)
        h = Head(cid, 8)
        T, N = h.scalp_point((0.0, -0.93, 0.42))
        s.under_hair(smoothstep(0.55, 0.95, s.soft_scalp()), (0.125, 0.084, 0.044), 0.80).hairline(lambda R, n: T + N * 0.010 - R, (0.185, 0.125, 0.064))
        s.brows(BROW[cid], (0.105, 0.070, 0.042), 0.72)
        # a seam through the right brow, one under the left eye, a bump on the nose
        for (x0, z0, x1, z1, w) in ((0.034, 0.034, 0.040, 0.010, 0.0011), (-0.040, -0.017, -0.022, -0.022, 0.0008)):
            t = np.clip(((P[:, 0] - x0) * (x1 - x0) + (P[:, 2] - M["ez"] - z0) * (z1 - z0)) / ((x1 - x0) ** 2 + (z1 - z0) ** 2), 0, 1)
            d = np.hypot(P[:, 0] - x0 - t * (x1 - x0) - 0.0008 * np.sin(t * 9), P[:, 2] - M["ez"] - z0 - t * (z1 - z0))
            a = np.exp(-(d / w) ** 2) * (P[:, 1] > M["ey"]) * s.head
            s.c.over(a * 0.70, np.array([0.60, 0.40, 0.33]), rough=0.36)
            s.c.relief_map(-0.0005 * a)
        s.lipstick((0.24, 0.085, 0.080), 0.35)
        out["skin"] = s.finish()
    if "eyes" in want:
        out["eyes"] = eyes(cid, iris=(0.120, 0.165, 0.185), inner=(0.13, 0.14, 0.12), sclera=(0.63, 0.57, 0.51), veins=0.4, seed=11, limbus=0.95)
    if "teeth" in want:
        out["teeth"] = teeth(cid, (0.62, 0.55, 0.42), stain=0.15)
    if "cloth" in want:
        k = Clothes(cid)
        c, J = k.c, k.J
        f = k.fab("jacket")
        q = c.alb[f.m]
        pink = smoothstep(1.2, 1.8, q[:, 0] / (q[:, 1] + 1e-3))
        l0 = lum(q)
        cotton(k, f, (0.060, 0.024, 0.044), 0.80, 0.5, stitch=(0.085, 0.040, 0.064), at=0.0045, photo=False)
        c.alb[f.m] *= np.clip(0.55 + 0.45 * l0 / max(np.median(l0[pink > 0.5]), 1e-3), 0.3, 1.5)[:, None]
        u, v = f.uv[:, 0], f.uv[:, 1]
        pin = smoothstep(0.0013, 0.0005, np.abs((u / 0.019) % 1 - 0.5) * 0.019)
        c.over(f.full(pin * pink * 0.38), np.array([0.30, 0.22, 0.27]))
        c.over(f.full(1 - pink), f.full(np.clip(q * 0.85, 0, 0.75)), rough=0.8)
        k.buttons("jacket", (0.030, 0.018, 0.022), rough=0.25)
        g = k.fab("blouse")
        q = c.alb[g.m]
        c.alb[g.m] = np.clip(q * np.array([0.62, 0.61, 0.58]) / max(np.percentile(lum(q), 80), 1e-3), 0, 0.68)
        c.rough[g.m] = 0.70
        k.buttons("blouse", (0.60, 0.58, 0.54), rough=0.25)
        t = k.fab("trousers")
        t.set(np.array([0.014, 0.0145, 0.018]), 0.66)
        d, al, hem = t.seams()
        t.stitched(d, al, 0.004, 0.0007, col=(0.03, 0.03, 0.034))
        for s_, sg in SIDES:  # two white stripes down the outside of each leg
            H, K, A = J[s_ + "UpperLeg"], J[s_ + "LowerLeg"], J[s_ + "Foot"]
            zz = t.P[:, 2]
            cy = np.interp(-zz, [-H[2], -K[2], -A[2]], [H[1], K[1], A[1]])
            cx = np.interp(-zz, [-H[2], -K[2], -A[2]], [H[0], K[0], A[0]])
            an = np.arctan2(t.P[:, 1] - cy, (t.P[:, 0] - cx) * sg)
            on = (t.P[:, 0] * sg > 0) & (zz < H[2] + 0.10)
            r_ = np.hypot(t.P[:, 1] - cy, t.P[:, 0] - cx)
            for o in (-0.011, 0.011):
                c.over(t.full(on * smoothstep(0.0058, 0.0046, np.abs(an * r_ - o))), np.array([0.58, 0.57, 0.54]), rough=0.6)
        fabric.creases(t, 0.0010, 40, 19)
        redye(c, c.mask("shoes"), (0.46, 0.45, 0.42))
        c.over(c.mask("shoes").astype(float) * 0.25, np.array([0.70, 0.66, 0.60]), mul=True)
        dirty_cloth(c, f.f + g.f * 0.5 + t.f, 0.22, col=(0.55, 0.50, 0.47))
        out["cloth"] = k.finish()
    if "hair" in want:
        h = Head(cid, 8)
        M = h.M
        h.lashes()
        T, N = h.scalp_point((0.0, -0.93, 0.42))
        pull = lambda R, n: T + N * 0.010 - R
        dist = lambda R: np.clip(np.linalg.norm(T - R, axis=1) * 1.14, 0.03, 0.19)
        h.comb(h.sc, 125, pull, dist, 0.027, (0, 1, 2, 3), 5, 1, gap=0.0028, lift=0.08, gravity=0.0, stick=0.95, curl=0.015, slack=0.002, k=0.75, steps=12, flat=0.55, vary=0.08)
        # tail
        n = 48
        a = h.rng.uniform(0, 6.28, n)
        x = norm(np.cross(N, [0, 0, 1.0]))
        y = np.cross(N, x)
        R = T + N * 0.014 + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * 0.010
        D = N * 1.0 + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * 0.35 + [0, 0, 0.25]
        h.strands_from(R, D, 0.27 * h.rng.uniform(0.80, 1.1, n), 0.0165, h.rng.integers(0, 5, n), 7, gravity=1.9, curl=0.06, gap=0.010, stick=0.0, lift=0.1, k=0.0, steps=16, profile=(0.6, 1.0, 1.0, 0.85, 0.55))
        ring = [T + N * (0.010 + 0.004 * j) for j in range(3)]
        h.comb(h.sc * (h.b.co[:, 2] < M["ear_low"] + 0.010), 12, (0, -0.5, 0.6), 0.030, 0.008, (3,), 2, 7, tile="short", gap=0.003, lift=0.3, gravity=0.1, stick=0.2, curl=0.25)
        for sg in (-1, 1):
            q, n_, _ = h.project([[sg * 0.056, M["ear_front"] + 0.026, M["ez"] + 0.055]], [[sg, 0.3, 0.2]])
            h.strands_from(q, [[sg * 0.3, 0.5, -0.2]], 0.10, 0.005, 4, 6, gravity=1.2, curl=0.10, gap=0.003, k=0.0, stick=0.3)
        out["hair"] = h.save("straight", 8, col=(0.36, 0.245, 0.125), column_grey=(0.0,) * 9, root=0.42, tips=(1.12, 1.12, 1.12), rough=0.42, brow_col=(0.085, 0.056, 0.034), relief=0.7, vary=0.28)
        HAIR[cid] = h.merge()
    return out


# ================================================================ Terry
def terry(want):
    cid, out = "terry", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(0.98, 0.84, 0.70), sat=1.02, wrinkles=1.45, dark=0.84)
        M, P = s.M, s.P
        s.ruddy(0.55, 0.35, 0.35, 0.5).capillaries(0.45).tired(0.75, 0.9, (0.62, 0.48, 0.50)).spots(0.30, density=0.20).knuckles(0.5).hand_veins(0.95, colour=0.4).nail_paint(0.45, col=(0.46, 0.31, 0.19))
        bd = face.beard(P, M, 0.0, 0.006) * s.head
        s.shadow(bd, 0.45, (0.030, 0.026, 0.024), 0.75, density=0.5)
        ts = terry_scalp(P, M, s.scalp)
        s.lines(forehead=0.85, crows=1.0, folds=1.0, mouth=0.85, frown=0.6)
        s.under_hair(smoothstep(0.35, 0.95, ts), (0.016, 0.0125, 0.0105), 0.92).brows(BROW[cid], (0.020, 0.016, 0.013), 0.74, grey=0.12, greycol=(0.22, 0.20, 0.18))
        s.hairline(lambda R, n: np.stack([np.sign(R[:, 0]) * 0.06, -1.0 + 0 * R[:, 0], -0.30 + 0 * R[:, 0]], -1), (0.017, 0.013, 0.011), 9000, 0.024, mask=ts, grey=0.12, greycol=(0.20, 0.185, 0.17))
        s.moles([((0.046, -0.045), 0.0022)])
        for q in ("LeftIndexIntermediate", "LeftMiddleIntermediate"):  # forty a day
            s.mul(near(P, s.J[q], 0.017) * 0.6, (0.92, 0.66, 0.36))
        out["skin"] = s.finish()
    if "eyes" in want:
        out["eyes"] = eyes(cid, iris=(0.070, 0.045, 0.024), inner=(0.12, 0.065, 0.022), sclera=(0.57, 0.48, 0.38), veins=0.95, yellow=0.6, seed=13)
    if "teeth" in want:
        out["teeth"] = teeth(cid, (0.44, 0.33, 0.17), stain=0.75, gold=(1,))
    if "cloth" in want:
        k = Clothes(cid)
        c, J = k.c, k.J
        f = k.fab("jacket")
        l0 = lum(c.alb[f.m])
        leather(c, f.m, (0.052, 0.024, 0.012), 0.42, 95, 0.55, 0.00022, 0.00014)
        c.alb[f.m] *= np.clip(l0 / np.median(l0), 0.35, 1.6)[:, None]
        d, al, hem = f.seams()
        f.stitched(d, al, 0.005, 0.0012, pitch=0.0050, col=(0.11, 0.055, 0.028))
        fabric.creases(f, 0.0010, 24, 17)
        fabric.creases(f, 0.00035, 70, 18)
        e = np.clip(c.cavity(2.5), 0, 1)
        n = smoothstep(-0.1, 0.5, nz.fbm(c.P, 26, 4, 0.65, 14))
        c.over(e * n * f.f * 0.8, np.array([0.17, 0.095, 0.050]), rough=0.62)
        edge = np.exp(-(d / 0.004) ** 2) * (0.3 + 0.7 * nz.fbm01(f.P, 60, 3, 0.6, 15))
        c.over(f.full(edge * 0.55), np.array([0.19, 0.11, 0.060]), rough=0.7)
        g = k.fab("shirt")
        u, v = g.uv[:, 0], g.uv[:, 1]
        paisley(c, g, u, v)
        k.buttons("shirt", (0.55, 0.48, 0.36))
        t = k.fab("trousers")
        recolour(c, t.m, (0.118, 0.098, 0.074), 0.35)
        d, al, hem = t.seams()
        t.stitched(d, al, 0.006, 0.0007, col=(0.15, 0.125, 0.095))
        cr = np.minimum(np.abs(t.P[:, 0] - J["LeftLowerLeg"][0]), np.abs(t.P[:, 0] - J["RightLowerLeg"][0]))
        c.relief_map(t.full(0.0011 * np.exp(-(cr / 0.003) ** 2) * (t.P[:, 1] > 0.05)))  # pressed, a while ago
        t.grain(420, 0.0003)
        leather(c, c.mask("shoes"), (0.028, 0.016, 0.011), 0.30, 95, 0.55, 0.00012, 0.00004)
        metal_bits(c, c.mask("chain"), (0.60, 0.42, 0.14), 0.25)
        m = k.fab("chain")
        c.relief_map(m.full(0.0010 * np.cos((m.P[:, 0] * 1.2 + m.P[:, 2]) / 0.0042 * 6.283)))
        dirty_cloth(c, g.f + t.f, 0.38)
        stain(c, g.f, front_point(c, g.m, 0.01, J["Chest"][2] - 0.03), 0.026, (0.55, 0.42, 0.26), 0.7, 5, (1, 1, 1.5))
        out["cloth"] = k.finish()
    if "hair" in want:
        h = Head(cid, 9)
        M, P = h.M, h.b.co
        h.lashes()
        h.brows(BROW[cid], 8, 0.0125, 0.0058, bushy=0.35)
        sc = terry_scalp(P, M, h.sc)
        lowb = lambda R: smoothstep(M["ear_mid"] + 0.01, M["ear_low"], R[:, 2])
        back = lambda R, N: np.stack([np.sign(R[:, 0]) * 0.06, -1.0 + 0.45 * lowb(R), -0.10 - 0.9 * lowb(R) - 0.5 * smoothstep(M["ear_top"] + 0.05, M["ear_top"], R[:, 2])], -1)
        h.comb(sc, 135, back, lambda R: 0.060 + 0.010 * lowb(R), 0.021, (0, 1, 2, 3), 4, 1, gap=0.0028, lift=0.10, gravity=0.05, stick=0.9, curl=0.025, slack=0.003, k=0.7, flat=0.55)
        h.comb(sc * (P[:, 2] < M["ear_low"] + 0.012), 34, lambda R, N: np.stack([np.sign(R[:, 0]) * 0.2, -0.45 + 0 * R[:, 0], -np.ones(len(R))], -1), 0.075, 0.015, (1, 2, 3, 4), 5, 3, gap=0.005, lift=0.3, gravity=0.6, stick=0.3, curl=0.12, slack=0.008, k=0.3)
        side = face.beard(P, M) * (P[:, 1] < M["ear_front"] + 0.020) * (P[:, 2] > M["ear_low"] - 0.004) * (h.b.extra["g_ears"] < 0.3)
        h.comb(side, 40, (0, 0.15, -1.0), 0.016, 0.0105, (0, 1, 2), 2, 11, tile="short", gap=0.0016, lift=0.12, gravity=0.3, stick=0.85, curl=0.05, slack=0.002, bones="root", flat=0.0)
        tash(h, 0.0065, 0.030, 52, 0.0115)
        out["hair"] = h.save("straight", 9, 0.8, col=(0.018, 0.0135, 0.0115), column_grey=(0.05, 0.04, 0.10, 0.04, 0.10, 0.25, 0.18, 0.15, 0.2), greycol=(0.24, 0.225, 0.21), root=0.85, tips=(1.1, 1.05, 1.0), rough=0.40, greasy=0.7, brow_col=(0.022, 0.017, 0.014), brow_grey=0.15, relief=0.9)
        HAIR[cid] = h.merge()
    return out


def terry_scalp(P, M, sc):
    x, y = np.abs(P[:, 0]), P[:, 1]
    line = M["hairline"][1] - 0.028 - 0.018 * smoothstep(0.012, 0.040, x)  # widow's peak
    side = smoothstep(M["ez"] + 0.075, M["ez"] + 0.050, P[:, 2]) * smoothstep(M["ear_front"] + 0.014, M["ear_front"] + 0.004, y)
    return np.clip(sc * 1.6, 0, 1) * np.maximum(smoothstep(line + 0.004, line - 0.004, y), side)


def tash(h, gap=0.005, length=0.028, n=48, width=0.012, droop=1.0, cols=(0, 1, 2, 3), wide=0.010, col_tile="short"):
    """Moustache: two wings that part under the nose."""
    M, P = h.M, h.b.co
    m = face.beard(P, M) * (P[:, 2] > M["lip_top"] - 0.001) * (np.abs(P[:, 0]) < M["half"] + wide) * (P[:, 1] > M["mouth"][1] - 0.035)
    f = lambda R, N: np.stack([np.sign(R[:, 0]) * (0.45 + 12 * np.abs(R[:, 0])), 0.2 + 0 * R[:, 0], -droop * np.ones(len(R))], -1)
    for k, (q, g) in enumerate(((n, gap * 0.6), (int(n * 0.7), gap))):
        h.comb(m, q, f, length, width, cols, 3, 5 + k, gap=g, lift=0.25 + 0.15 * k, gravity=0.3, stick=0.6, curl=0.05, slack=0.004, follow=lambda p, m_, t: np.broadcast_to([0, 0.02, -1.0], p.shape), k=0.12, bones="root", flat=0.0, tile=col_tile)


def paisley(c, f, u, v):
    """A seventies shirt: teardrops in mustard, rust and cream."""
    a, b = u / 0.056, v / 0.070
    row = np.floor(b)
    a = a + 0.5 * (row % 2)
    x, y = (a % 1) - 0.5, (b % 1) - 0.5
    flip_ = np.where((np.floor(a) + row) % 2 < 1, 1, -1)
    x = x * flip_
    # drop with a bent tip
    xx = x + 0.22 * np.maximum(y, 0) ** 1.4 * 2.2
    r = np.hypot(xx / 0.30, (y + 0.10) / np.where(y > -0.10, 0.52, 0.27))
    col = np.array([0.105, 0.038, 0.014]) + 0 * c.alb[f.m]
    for lim, q in ((1.0, (0.36, 0.27, 0.15)), (0.86, (0.27, 0.135, 0.022)), (0.62, (0.075, 0.022, 0.012)), (0.44, (0.40, 0.32, 0.19)), (0.24, (0.19, 0.055, 0.015))):
        w = smoothstep(lim + 0.03, lim - 0.03, r)[:, None]
        col = col * (1 - w) + np.array(q) * w
    dots = smoothstep(0.075, 0.055, np.hypot((a * 2 % 1) - 0.5, (b * 2 % 1) - 0.5)) * (r > 1.12)
    col = col * (1 - dots[:, None]) + np.array([0.36, 0.27, 0.15]) * dots[:, None]
    c.alb[f.m] = col * (0.85 + 0.3 * nz.fbm01(f.P, 30, 3, 0.6, 3))[:, None]
    c.rough[f.m] = 0.55
    d, al, hem = f.seams()
    f.stitched(d, al, 0.005, 0.0006, col=(0.16, 0.08, 0.03))


# ================================================================ Marcus
def marcus(want):
    cid, out = "marcus", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(1.04, 0.97, 0.92), sat=0.95, wrinkles=0.9, dark=0.95)
        M, P = s.M, s.P
        s.ruddy(0.25, 0.20, 0.2, 0.4, col=(1.12, 0.86, 0.78)).tired(0.35, 0.5, (0.72, 0.64, 0.66)).knuckles(0.35).hand_veins(0.6, colour=0.1).nail_paint(0.05)
        for q in ("Left", "Right"):  # darker over the joints, paler palms
            s.mul(smoothstep(0.0, -0.7, s._dorsal(q)) * cw(s.c, q + "Hand", q + "Thumb*", q + "Index*", q + "Middle*", q + "Ring*", q + "Little*") * 0.75, (1.75, 1.60, 1.50))
        bd = face.beard(P, M, -0.004, -0.004) * s.head
        s.under_hair(bd, (0.012, 0.009, 0.0075), 0.72)
        s.fur(bd * smoothstep(0.35, 0.05, s.lips), (0, 0.2, -1.0), (0.0085, 0.0068, 0.0060), 9000, 0.0038, 161, spread=0.75, radius=0.00013, grey=0.10, greycol=(0.12, 0.115, 0.11), relief=0.00012)
        s.under_hair(marcus_scalp(P, M, s.scalp), (0.0095, 0.0078, 0.0070), 0.93, seed=94).brows(BROW[cid], (0.010, 0.008, 0.007), 0.85)
        s.lines(forehead=0.55, crows=0.45, folds=0.55, mouth=0.35, frown=0.5)
        s.c.relief(lambda p: 0.0011 * nz.fbm(p, 330, 2, 0.6, 21), marcus_scalp(P, M, s.scalp))
        s.c.rough = np.clip(s.c.rough - 0.06 * s.oil, 0.24, 1)
        out["skin"] = s.finish()
    if "eyes" in want:
        out["eyes"] = eyes(cid, iris=(0.034, 0.019, 0.011), inner=(0.055, 0.028, 0.012), sclera=(0.58, 0.50, 0.42), veins=0.5, yellow=0.25, seed=17, limbus=0.6)
    if "teeth" in want:
        out["teeth"] = teeth(cid, (0.68, 0.62, 0.50), stain=0.1, gum=(0.20, 0.055, 0.055))
    if "cloth" in want:
        k = Clothes(cid, plain=("jacket",))  # its normal map is all lettering
        marcus_jacket(k)
        c = k.c
        t = k.fab("trousers")
        denim(t, (0.014, 0.0165, 0.023), (0.075, 0.082, 0.095), 0.5)
        redye(c, c.mask("shoes"), (0.026, 0.026, 0.028))
        c.over(c.mask("shoes").astype(float) * 0.30, np.array([0.75, 0.72, 0.68]), mul=True)
        dirty_cloth(c, t.f, 0.3)
        out["cloth"] = k.finish()
    if "hair" in want:
        h = Head(cid, 10)
        M, P = h.M, h.b.co
        h.lashes()
        sc = marcus_scalp(P, M, h.sc)
        up = smoothstep(M["ear_top"] + 0.015, M["ear_top"] + 0.050, P[:, 2])
        n = h.shell(sc, (0.0015,), 0.026, 5)
        n += h.shell(sc * up, (0.0032, 0.0050), 0.026, 6)
        bd = face.beard(P, M, -0.004, -0.006) * (h.b.extra["g_ears"] < 0.3) * h.outer * (1 - h.b.extra["g_lips"])
        n += h.shell(bd, (0.0016, 0.0032), 0.026, 7)
        print("  shells", n)
        out["hair"] = h.save("curly", 10, 0.9, col=(0.0125, 0.0098, 0.0085), column_grey=(0.05,) * 5 + (0.16, 0.12, 0.20, 0.15), greycol=(0.21, 0.20, 0.19), root=0.9, tips=(1.15, 1.1, 1.05), rough=0.68, brow_col=(0.012, 0.009, 0.008), brow_grey=0.03, relief=1.0)
        HAIR[cid] = h.merge()
    return out


def marcus_scalp(P, M, sc):
    """Sharp hairline of somebody who still goes to a proper barber."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    front = smoothstep(-0.0025, 0.0025, z - (M["hairline"][2] + 0.004 - 0.010 * smoothstep(0.030, 0.052, x) * 0)) * (x < 0.052)
    side = smoothstep(0.0025, -0.0025, y - (M["ear_front"] + 0.020 - 0.55 * np.maximum(M["ez"] + 0.020 - z, 0)))
    m = np.maximum(front * smoothstep(0.002, -0.002, x - 0.052), side)
    return np.clip(sc * 1.7, 0, 1) * m


def marcus_jacket(k):
    """Team jacket of the 1998 season. He has kept it nice."""
    c, J = k.c, k.J
    f = k.fab("jacket")
    P = f.P
    photo = c.alb[f.m]
    orange = smoothstep(2.0, 3.2, photo[:, 0] / (photo[:, 2] + 0.01)) * (photo[:, 0] > 0.25)
    white, black, team = np.array([0.52, 0.51, 0.48]), np.array([0.016, 0.0165, 0.019]), np.array([0.50, 0.125, 0.014])
    # yoke and body, split by a slanted band
    zc = J["UpperChest"][2]
    s = P[:, 2] - (zc - 0.030) + 0.32 * np.abs(P[:, 0]) * np.where(P[:, 1] > J["Chest"][1], 1, 0.4)
    col = np.where((s > 0)[:, None], black, white)
    band = np.abs(s + 0.020) < 0.020
    col = np.where(band[:, None], team, col)
    thin = np.abs(s + 0.052) < 0.0045
    col = np.where(thin[:, None], black, col)
    u, v, arm, hole = sleeve_uv(f, J)
    col = np.where((arm > 0.5)[:, None], black, col)
    for a0, w, q in ((0.0, 0.017, team), (0.030, 0.0045, white), (-0.030, 0.0045, white)):  # stripes down the sleeves
        an = np.zeros(len(P))
        for sd, sg in SIDES:
            A, E, W = J[sd + "UpperArm"], J[sd + "LowerArm"], J[sd + "Hand"]
            on = (P[:, 0] * sg > 0)
            lo = ((P - E) @ norm(W - E)) > 0
            ax = np.where(lo[:, None], norm(W - E), norm(E - A))
            c0 = np.where(lo[:, None], E, A)
            qv = P - c0 - np.sum((P - c0) * ax, -1, keepdims=True) * ax
            o = norm(np.array([sg * 0.45, 0, 0.9]) - ax * (ax @ np.array([sg * 0.45, 0, 0.9]))[:, None])
            sdv = np.cross(ax, o)
            an = np.where(on, np.arctan2(np.sum(qv * sdv, -1), np.sum(qv * o, -1)) * np.linalg.norm(qv, axis=-1), an)
        col = np.where(((arm > 0.5) & (np.abs(an - a0) < w))[:, None], q, col)
    collar = (f.raw[:, 0] > 0.130) & (f.raw[:, 0] < 0.345) & (f.raw[:, 1] > 0.934)  # its own strip in the garment's picture
    col = np.where(collar[:, None], team, col)
    f.set(col, 0.52)
    d, al, hem = f.seams()
    f.stitched(np.minimum(hole, 9), al, 0.005, 0.0009, col=(0.2, 0.2, 0.2))
    f.stitched(np.minimum(np.abs(s), np.minimum(np.abs(s + 0.040), 9)), P[:, 0], 0.003, 0.0006, col=(0.25, 0.25, 0.25), col_amount=0.3)
    # zip and zip guard
    fr = (P[:, 1] > J["Chest"][1])
    to = smoothstep(0.25, 0.4, np.abs(((P[:, 2] / 0.0036) % 1) - 0.5) * 2 % 1)
    zl = fr & (np.abs(P[:, 0]) < 0.005)
    c.over(f.full(zl), f.full(np.array([0.24, 0.23, 0.22])[None] * (0.35 + 0.65 * to)[:, None]), rough=0.35, metal=0.8)
    f.stitched(np.where(fr, np.abs(np.abs(P[:, 0]) - 0.012), 9), P[:, 2], 0.0, 0.0007, col=(0.3, 0.3, 0.3), groove=False)
    ink, amber = (0.60, 0.59, 0.55), (0.55, 0.36, 0.03)
    z = lambda x, zz: front_point(c, f.m, x, zz) + [0, 0.04, 0]

    def word(x, zz, w, t, col, size=80, stroke=0.05, back=None, normal=FRONT, right=LEFT, at=None):
        im = text_mask(t, size, stroke, 3)
        p = z(x, zz) if at is None else at
        if back is not None:
            h_, w_ = im.shape
            pad = np.ones((h_ + 26, w_ + 40))
            c.over(decal(c, f.m, pad, p, right, UP, w * (w_ + 40) / w_, normal) * 0.95, np.asarray(back), rough=0.6)
        q = decal(c, f.m, im, p, right, UP, w, normal)
        c.over(q * 0.95, np.asarray(col), rough=0.6)
        c.relief_map(0.0004 * q)
    word(-0.088, zc + 0.012, 0.082, "MARCUS", amber, stroke=0.06)
    word(0.088, zc + 0.012, 0.086, "VOLTEX RC", ink)
    word(0.0, zc - 0.122, 0.128, "KESTREL", black, 90, 0.08)
    word(0.0, zc - 0.150, 0.104, "MODEL TYRES", team, 60, 0.04)
    word(-0.108, zc - 0.215, 0.056, "TORQ-O", ink, back=(0.030, 0.060, 0.170))
    word(0.108, zc - 0.215, 0.060, "PIT LANE CELLS", (0.05, 0.05, 0.05), back=(0.50, 0.36, 0.03))
    B = c.P[f.m]
    by = lambda x, zz: (lambda q: q[np.argmin(q[:, 1])])(B[np.hypot(B[:, 0] - x, B[:, 2] - zz) < 0.012])
    bk = dict(normal=(0, -1, 0), right=(1, 0, 0))
    word(0, 0, 0.150, "TEAM", ink, 90, 0.08, at=by(0, zc + 0.02) - [0, 0.04, 0], **bk)
    word(0, 0, 0.240, "WORLD CHAMPION", black, 80, 0.07, at=by(0, zc - 0.105) - [0, 0.04, 0], **bk)
    word(0, 0, 0.130, "1998", team, 110, 0.09, at=by(0, zc - 0.165) - [0, 0.04, 0], **bk)
    word(0, 0, 0.170, "1:10 ELECTRIC OFF-ROAD", black, 50, 0.03, at=by(0, zc - 0.215) - [0, 0.04, 0], **bk)
    fabric.creases(f, 0.0008, 22, 19)
    fabric.creases(f, 0.0002, 85, 20)
    b = k.fab("band")
    b.set(black * 1.3, 0.9)
    x = np.arctan2(b.P[:, 0], b.P[:, 1] - J["Hips"][1]) * 0.165
    rb = 0.5 + 0.5 * np.cos(x / 0.0050 * 2 * np.pi)
    c.relief_map(b.full(0.0012 * rb))
    c.over(b.full((1 - rb) * 0.5), np.array([0.4, 0.4, 0.4]), mul=True)
    for s_, sg in SIDES:  # cuffs
        A, W = J[s_ + "LowerArm"], J[s_ + "Hand"]
        ax = norm(W - A)
        t = (P - W) @ ax
        on = (cw(c, s_ + "Hand", s_ + "LowerArm")[f.m] > 0.4) & (t > -0.040)
        q = P - W - t[:, None] * ax
        r0 = np.arctan2(q @ np.cross(ax, [0, 0, 1.0]), q @ norm(np.array([0, 0, 1.0]) - ax * ax[2])) * 0.036
        rb = 0.5 + 0.5 * np.cos(r0 / 0.0042 * 2 * np.pi)
        c.over(f.full(on), black * 1.3, rough=0.9)
        c.relief_map(f.full(0.0011 * rb * on))
        c.over(f.full(on * (1 - rb) * 0.45), np.array([0.45, 0.45, 0.45]), mul=True)
    dirty_cloth(c, f.f + b.f, 0.20, col=(0.55, 0.50, 0.44))


# ================================================================ Pat
def pat(want):
    cid, out = "pat", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(1.0, 0.93, 0.89), sat=0.88, wrinkles=1.5, dark=0.96)
        M, P = s.M, s.P
        s.ruddy(0.35, 0.60, 0.3, 0.25, col=(1.06, 0.74, 0.70)).capillaries(0.35).tired(0.40, 0.8).spots(0.45, density=0.28).knuckles(0.45).hand_veins(1.15, colour=0.6).nail_paint(0.0, col=(0.42, 0.10, 0.12), gloss=0.16)
        s.lines(forehead=0.8, crows=1.0, folds=0.9, mouth=0.95, lips=1.0, frown=0.25)
        away = lambda R, n: R - np.array([0, M["ey"] - 0.10, M["top"] + 0.02])
        s.under_hair(smoothstep(0.50, 0.95, s.soft_scalp()), (0.33, 0.305, 0.305), 0.70).hairline(lambda R, n: -away(R, n), (0.30, 0.275, 0.28), 8000, 0.018, grey=0.6, greycol=(0.47, 0.445, 0.455))
        s.brows(BROW[cid], (0.27, 0.21, 0.17), 0.55, n=170, grey=0.35, greycol=(0.42, 0.40, 0.38))
        s.lipstick((0.40, 0.085, 0.095), 0.62)
        powder = both(P, [0.043, M["ey"] - 0.002, M["ez"] - 0.036], 0.022) * s.head
        s.c.over(powder * 0.22, np.array([0.60, 0.29, 0.26]), rough=0.62)
        out["skin"] = s.finish()
    if "eyes" in want:
        out["eyes"] = eyes(cid, iris=(0.140, 0.200, 0.255), inner=(0.19, 0.19, 0.15), sclera=(0.61, 0.55, 0.48), veins=0.5, yellow=0.2, seed=19, limbus=0.5)
    if "teeth" in want:
        out["teeth"] = teeth(cid, (0.66, 0.60, 0.48), stain=0.05, gum=(0.33, 0.12, 0.11))  # not her own
    if "cloth" in want:
        k = Clothes(cid)
        c, J = k.c, k.J
        f = k.fab("cardigan")
        q = c.alb[f.m]
        blue = smoothstep(0.03, 0.10, q[:, 2])
        bright = smoothstep(0.10, 0.30, q[:, 2] + q[:, 1])
        base, pat_, hi = np.array([0.150, 0.090, 0.145]), np.array([0.30, 0.215, 0.285]), np.array([0.46, 0.40, 0.42])
        col = base * (1 - blue[:, None]) + pat_ * blue[:, None]
        col = col * (1 - bright[:, None]) + hi * bright[:, None]
        f.set(col, 0.95)
        knit(f, 0.0052, depth=0.0010, dark=0.30)
        fabric.fuzz(f, 0.30)
        d, al, hem = f.seams()
        f.stitched(d, al, 0.004, 0.0007, col=(0.25, 0.17, 0.24), col_amount=0.2)
        k.buttons("cardigan", (0.55, 0.50, 0.44), rough=0.20, holes=2)
        g = k.fab("blouse")
        g.set(np.array([0.56, 0.53, 0.47]), 0.75)
        flowers(c, g)
        m = c.mask("blousecollar")
        c.alb[m] = np.array([0.58, 0.55, 0.49])
        c.rough[m] = 0.75
        c.over(m * smoothstep(0.80, 0.92, c.x["kv"]) * 0.5, np.array([0.75, 0.72, 0.68]), mul=True)
        t = k.fab("trousers")
        cotton(k, t, (0.105, 0.098, 0.100), 0.93, 0.8, fuzz=0.28)
        # slippers
        m = c.mask("shoes")
        recolour(c, m, (0.135, 0.022, 0.030), 0.7)
        c.rough[m] = 0.96
        c.relief(lambda p: 0.0006 * nz.fbm(p, 380, 2, 0.6, 8), m.astype(float))
        sole = m & (c.P[:, 2] < 0.012)
        c.alb[sole] = np.array([0.050, 0.042, 0.036])
        specs(k, (0.055, 0.022, 0.026), 0.25, blotch=0.8, col2=(0.26, 0.10, 0.075))
        m = c.mask("pearls")
        c.alb[m] = np.array([0.66, 0.61, 0.54]) * (0.94 + 0.12 * nz.fbm01(c.P[m], 220, 2, 0.5, 6))[:, None]
        c.rough[m] = 0.16
        dirty_cloth(c, f.f + t.f, 0.16, col=(0.60, 0.55, 0.52))
        p = front_point(c, f.m, 0.07, J["Chest"][2] - 0.02)  # tissue up the sleeve is a given; this is a biscuit
        cr = smoothstep(0.62, 0.8, nz.fbm(c.P, 260, 2, 0.6, 17)) * near(c.P, p, 0.05)
        c.over(cr * f.f * 0.8, np.array([0.36, 0.22, 0.09]))
        out["cloth"] = k.finish()
    if "hair" in want:
        h = Head(cid, 12)
        M, P = h.M, h.b.co
        h.lashes()
        sc = h.sc
        away = lambda R, N: R - h.centre - np.array([0, -0.02, 0.10])
        # a set, every other Thursday: short hair underneath, locks wound on rollers on top
        h.comb(sc, 120, away, 0.030, 0.026, (0, 1, 2), 3, 1, tile="short", gap=0.0035, lift=0.35, gravity=0.1, stick=0.75, curl=0.10, slack=0.004, k=0.3, flat=0.55)
        h.rolls(sc, 98, seed=3)
        out["hair"] = h.save("straight", 12, 0.75, col=(0.33, 0.305, 0.315), column_grey=(0.6,) * 9, greycol=(0.55, 0.525, 0.54), root=0.62, tips=(1.08, 1.06, 1.08), rough=0.58, brow_col=(0.24, 0.19, 0.155), brow_grey=0.4, relief=0.9, vary=0.22)
        HAIR[cid] = h.merge()
    return out


def flowers(c, f):
    """Sprigs of small flowers on cream."""
    q = np.stack([f.P[:, 0], f.P[:, 2], 0 * f.P[:, 0]], -1)
    f1, f2, cell = nz.worley(q, 48, 5)
    col = np.where((cell < 0.4)[:, None], np.array([0.38, 0.10, 0.14]), np.where((cell < 0.7)[:, None], np.array([0.14, 0.16, 0.34]), np.array([0.13, 0.21, 0.10])))
    c.over(f.full(smoothstep(0.23, 0.15, f1) * 0.85), f.full(col), rough=0.75)
    c.over(f.full(smoothstep(0.07, 0.04, f1)), np.array([0.50, 0.38, 0.10]))


# ================================================================ Dale
def dale(want):
    cid, out = "dale", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(1.0, 0.90, 0.85), sat=0.98, wrinkles=1.2, dark=0.93, smooth_scalp=1.0)
        M, P = s.M, s.P
        s.ruddy(0.85, 0.55, 0.5, 0.5, neck=0.2).capillaries(0.8).tired(0.55, 0.9).spots(0.65, density=0.32).knuckles(0.45).hand_veins(0.7).nail_paint(0.35)
        s.spots(0.45, 65, 0.30, smoothstep(0.4, 0.8, s.scalp) * (P[:, 2] > M["ez"] + 0.07), size=70)
        ring = dale_scalp(P, M, s.scalp)
        # the photo's cropped hair goes from the bald part
        bald = smoothstep(0.25, 0.6, s.scalp) * (1 - ring)
        fore = np.median(s.c.alb[near(P, [0, M["ey"] + 0.012, M["ez"] + 0.055], 0.02) > 0.6], axis=0)
        s.c.over(bald * 0.80, fore * (0.90 + 0.22 * nz.fbm01(P, 45, 4, 0.6, 71))[:, None], rough=0.36)
        s.spots(0.55, 66, 0.26, bald, size=80)
        s.lines(forehead=1.0, crows=0.85, folds=0.95, mouth=0.95, frown=0.55)
        s.under_hair(ring, (0.20, 0.185, 0.17), 0.55, seed=93).brows(BROW[cid], (0.13, 0.115, 0.10), 0.60, grey=0.55, greycol=(0.38, 0.365, 0.34))
        s.hairline(lambda R, n: np.stack([np.sign(R[:, 0]) * 0.12, -0.75 + 0 * R[:, 0], -0.70 + 0 * R[:, 0]], -1), (0.12, 0.10, 0.085), 7000, 0.016, mask=ring, grey=0.7, greycol=(0.32, 0.305, 0.285))
        s.shadow(face.beard(P, M, 0.0, 0.006) * s.head, 0.25, (0.30, 0.28, 0.26), 0.45)
        # model paint that never quite comes off
        for q, col in (("RightIndexDistal", (0.10, 0.02, 0.018)), ("RightThumbDistal", (0.03, 0.07, 0.03)), ("LeftIndexDistal", (0.05, 0.05, 0.055))):
            d = near(P, s.J[q], 0.013) * smoothstep(-0.1, 0.4, nz.fbm(P, 240, 3, 0.6, 5))
            s.c.over(d * 0.8, np.array(col), rough=0.6)
        out["skin"] = s.finish()
    if "eyes" in want:
        out["eyes"] = eyes(cid, iris=(0.090, 0.100, 0.085), inner=(0.12, 0.09, 0.045), sclera=(0.59, 0.51, 0.43), veins=0.8, yellow=0.35, seed=23, limbus=0.6)
    if "teeth" in want:
        out["teeth"] = teeth(cid, (0.48, 0.38, 0.23), stain=0.5)
    if "cloth" in want:
        k = Clothes(cid)
        c, J = k.c, k.J
        f = k.fab("shirt")
        photo = c.alb[f.m].copy()
        u, v, arm, hole = sleeve_uv(f, J)
        W, B_ = (0.52, 0.51, 0.47), (0.20, 0.27, 0.34)
        f.set(tartan(u, v, [(0.0125, W), (0.0016, B_), (0.0125, W), (0.0016, (0.36, 0.22, 0.17))]), 0.85)
        d, al, hem = f.seams()
        f.stitched(np.minimum(d, hole), al, 0.005, 0.0007, col=(0.40, 0.40, 0.37))
        # tie: the photo's dark blue piece in the middle
        tie = dale_tie(k, f, photo)
        k.buttons("shirt", (0.55, 0.53, 0.47))
        t = k.fab("trousers")
        cotton(k, t, (0.070, 0.058, 0.043), 0.90, 0.5)
        a_ = k.fab("apron")
        base = np.array([0.100, 0.052, 0.026])
        a_.set(base, 0.92)
        c.alb[a_.m] *= (0.80 + 0.40 * nz.fbm01(a_.P, 16, 5, 0.6, 5))[:, None]
        q = np.stack([c.x["au"][a_.m] * 0.24, c.x["av"][a_.m] * 0.75, 0 * c.x["au"][a_.m]], -1)
        c.relief_map(a_.full(0.00035 * nz.fbm(q, 420, 2, 0.6, 3)))
        edge = np.minimum((1 - np.abs(c.x["au"][a_.m])) * 0.22, np.minimum(c.x["av"][a_.m], 1 - c.x["av"][a_.m]) * 0.72)
        a_.stitched(edge, q[:, 1] * 1.3 + q[:, 0], 0.010, 0.0010, col=(0.24, 0.15, 0.08))
        logo(c, a_.m, front_point(c, a_.m, 0, J["UpperChest"][2] - 0.045) + [0, 0.03, 0], LEFT, UP, 0.170, FRONT, ("DALE'S", "HOBBY HOLE"), (0.50, 0.40, 0.20))
        z0 = J["Hips"][2]
        for sx in (-1, 1):
            pocket(a_, front_point(c, a_.m, sx * 0.080, z0 - 0.045) + [0, 0.03, 0], LEFT, UP, 0.145, 0.150, FRONT)
        s_ = c.mask("straps")
        c.alb[s_] = base * 0.9
        c.rough[s_] = 0.92
        # thirty years of enamel paint
        rng = np.random.default_rng(5)
        tins = [(0.16, 0.018, 0.015), (0.03, 0.10, 0.035), (0.03, 0.06, 0.16), (0.50, 0.48, 0.42), (0.42, 0.28, 0.03), (0.02, 0.02, 0.022), (0.30, 0.30, 0.30)]
        for i in range(46):
            x, z = rng.normal(0, 0.085), rng.uniform(z0 - 0.28, J["Chest"][2] + 0.03)
            p = front_point(c, a_.m, x, z)
            r0 = rng.uniform(0.0015, 0.0055) if i % 7 else rng.uniform(0.008, 0.013)
            d = np.linalg.norm((c.P - p) / [1, 1, rng.uniform(1.0, 2.2)], axis=1) + r0 * 0.35 * nz.fbm(c.P, 0.9 / r0, 2, 0.6, i)
            c.over(smoothstep(r0, r0 * 0.75, d) * a_.f * 0.9, np.array(tins[rng.integers(len(tins))]), rough=0.42)
        for x, z, w in ((0.09, z0 + 0.10, 0.030), (-0.10, z0 + 0.02, 0.035)):  # wiped fingers
            p = front_point(c, a_.m, x, z)
            q = (c.P - p) / [w * 0.55, 1, w * 1.6]
            st = smoothstep(1, 0.6, np.linalg.norm(q[:, [0, 2]], axis=1)) * smoothstep(-0.2, 0.5, nz.fbm(c.P * [1, 1, 0.12], 160, 3, 0.6, 8))
            c.over(st * a_.f * 0.6, np.array([0.20, 0.19, 0.18]))
        # brushes and a pen in the bib
        p = front_point(c, a_.m, -0.075, J["UpperChest"][2] + 0.005)
        leather(c, c.mask("shoes"), (0.050, 0.028, 0.016), 0.45, 95, 0.6, 0.00018, 0.00006)
        specs(k, (0.022, 0.016, 0.013), 0.28, blotch=0.5)
        dirty_cloth(c, f.f + t.f + a_.f, 0.36)
        out["cloth"] = k.finish()
    if "hair" in want:
        h = Head(cid, 14)
        M, P = h.M, h.b.co
        h.lashes()
        h.brows(BROW[cid], 10, 0.0145, 0.0062, bushy=0.7)
        ring = dale_scalp(P, M, h.sc)
        flow = lambda R, N: np.stack([np.sign(R[:, 0]) * 0.12, -0.75 + 0 * R[:, 0], -0.70 - 6 * np.maximum(M["ear_mid"] - R[:, 2], 0)], -1)
        h.comb(ring, 130, flow, 0.034, 0.018, (0, 1, 2), 2, 1, tile="short", gap=0.0035, lift=0.35, gravity=0.3, stick=0.6, curl=0.10, slack=0.006)
        h.comb(ring, 55, flow, 0.042, 0.015, (1, 2, 3), 3, 2, gap=0.0075, lift=0.7, gravity=0.35, stick=0.35, curl=0.22, slack=0.010, k=0.3, tile="short")
        # nobody is fooled by these
        e = ring * (P[:, 0] < -0.045) * (P[:, 2] > M["ear_top"] + 0.022) * (P[:, 1] > -0.02)
        over = lambda R, N: np.stack([np.ones(len(R)), -0.22 + 0 * R[:, 0], 0.0 * R[:, 0]], -1)
        if (e > 0.5).sum() > 4:
            h.comb(e, 11, over, 0.150, 0.012, (4,), 9, 5, gap=0.0022, lift=0.1, gravity=0.0, stick=0.97, curl=0.02, slack=0.001, k=0.8, steps=18, flat=0.6, profile=(1, 1, 1, 0.9, 0.7))
        out["hair"] = h.save("straight", 14, 0.7, col=(0.115, 0.095, 0.078), column_grey=(0.72,) * 9, greycol=(0.36, 0.345, 0.32), root=0.78, tips=(1.08, 1.06, 1.04), rough=0.58, brow_col=(0.15, 0.13, 0.11), brow_grey=0.65, relief=0.85)
        HAIR[cid] = h.merge()
    return out


def dale_scalp(P, M, sc):
    """A horseshoe of hair: nothing above it since 1994."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    top = M["ear_top"] + 0.026 + 0.012 * smoothstep(0.0, -0.05, y)
    front = smoothstep(M["ear_front"] + 0.016, M["ear_front"] + 0.004, y)
    return np.clip(sc * 1.6, 0, 1) * smoothstep(top + 0.006, top - 0.006, z) * front


def dale_tie(k, f, photo):
    """Everything in the garment's picture that is not shirt grey is the tie."""
    c, J = k.c, k.J
    chroma = photo.max(1) - photo.min(1)
    x = np.abs(f.P[:, 0])
    m = (x < 0.055) & (f.P[:, 1] > J["Chest"][1]) & ((c.L.blur(f.full(chroma), 3.0)[f.m] > 0.006) | (f.raw[:, 0] > 0.52) & (f.raw[:, 1] > 0.72))
    q = f.P
    s = (q[:, 0] * 0.8 + q[:, 2]) / 0.024
    col = np.where(((s % 1) < 0.36)[:, None], np.array([0.34, 0.25, 0.07]), np.array([0.085, 0.014, 0.020]))
    c.over(f.full(m), f.full(col), rough=0.50)
    return m


HAIR = {}
ALL = ("ron", "denise", "father_mike", "kev", "svetlana", "terry", "marcus", "pat", "dale")
PARTS = ("skin", "eyes", "teeth", "cloth", "hair")

NOTES = {
    "ron": "Lorry driver, 50s. Untucked shirt, jeans, boots.",
    "denise": "Night-shift nurse, 40s. Lanyard, badge and fob watch are part of the clothes mesh.",
    "father_mike": "Priest, 60s. Cross on a chain, part of the clothes mesh.",
    "kev": "Crypto casualty, 30s. Beanie on, hood down, a black T-shirt painted on the skin under the open zip.",
    "svetlana": "Ex-boxer, chartered accountant, 40s. Blazer over tracksuit bottoms.",
    "terry": "Knows a man, 50s. Leather jacket, thin gold chain.",
    "marcus": "World champion 1998, 40s. Team jacket.",
    "pat": "Granny, 70s. Cardigan, pearls, glasses without lenses (no glass material needed).",
    "dale": "Owner of the hobby shop, 60s. Apron over shirt and tie, glasses without lenses.",
}


if __name__ == "__main__":
    a = sys.argv[1:]
    want = set(PARTS)
    if "--only" in a:
        i = a.index("--only")
        want = set(a[i + 1].split(",")) | {"hair"}
        del a[i:i + 2]
    for cid in a or ALL:
        t0 = time.time()
        js = OUT_HUMANS / (cid + ".json")
        mats = json.load(open(js))["materials"] if js.exists() else {}
        new = globals()[cid](want)
        mats.update(new)
        hero.export(cid, HAIR[cid], {k: mats[k] for k in PARTS}, NOTES.get(cid, ""))
        print(cid, "painted in %.0fs" % (time.time() - t0), flush=True)
