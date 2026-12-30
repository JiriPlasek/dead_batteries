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
from lib.look import SIDES, Clothes, Head, Skin, dirty_cloth, eyes, front_point, pocket, sleeve_uv, teeth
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
BROW = {"ron": dict(z_in=0.0150, z_mid=0.0210, z_out=0.0135, thick=0.0056)}


def ron(want):
    cid, out = "ron", {}
    a, b, mix = skin_files(cid)
    if "skin" in want:
        s = Skin(cid, a, b, mix, tone=(1.0, 0.90, 0.84), sat=1.05, wrinkles=1.0, dark=0.90)
        M, P = s.M, s.P
        s.ruddy(0.75, 0.65, 0.5, 0.5, neck=0.35).capillaries(0.5).tired(0.40, 0.6).spots(0.22, density=0.16)
        b = face.beard(P, M, cheek=0.004, low=0.004) * s.head
        s.under_hair(b, (0.070, 0.056, 0.046), 0.62).brows(BROW[cid], (0.060, 0.045, 0.034), 0.8)
        s.under_hair(ron_scalp(P, M, s.scalp), (0.085, 0.074, 0.066), 0.85, seed=93)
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
        leather(c, c.mask("boots"), (0.070, 0.040, 0.022), 0.5, 95, 0.75)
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
        h.brows(BROW[cid], 17, 0.0125, bushy=0.35)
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


HAIR = {}
ALL = ("ron", "denise", "father_mike", "kev", "svetlana", "terry", "marcus", "pat", "dale")
PARTS = ("skin", "eyes", "teeth", "cloth", "hair")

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
        hero.export(cid, HAIR[cid], {k: mats[k] for k in PARTS}, NOTES.get(cid, "") if "NOTES" in globals() else "")
        print(cid, "painted in %.0fs" % (time.time() - t0), flush=True)
