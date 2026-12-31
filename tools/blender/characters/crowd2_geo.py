"""Geometry of the crowd of acts 2 and 3. Blender: bash run_blender.sh crowd2_geo.py grey [...]
The visitors come out of alien_sculpt.py, the soldiers out of MakeHuman."""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crowd_geo import *  # noqa
from lib import charts, creature as cr, soldier as so  # noqa


CH = (62, 0.0006)  # charts of a sculpted skin: how far faces may turn away (degrees), smallest area (m2)


def sculpt(cid):
    d = pickle.load(open(WORK / ("sculpt_%s.pkl" % cid), "rb"))
    P = dict(d["parts"])
    P["body"] = P.pop("skin")
    P["body"].name = "body"
    P["body"].hide[:] = False
    P["body"].W = cr.heels(P["body"].co, P["body"].W, d["J"])
    return d, P, d["J"], d["T"]


def out_of(b, o, d):
    """Where a ray from inside leaves the body."""
    r = props._ray([b], np.asarray(o, float), norm(np.asarray(d, float))[None])[0]
    return np.asarray(o, float) + norm(np.asarray(d, float)) * r


def low_parts(items):
    """[(name, shape, triangles, [high], uv scale, options)]: like crowd_geo.finish, for sculpts: tidies the mesh first,
    reduces it with a given importance and cuts it into charts. options: neat, imp, charts (limit, smallest), scale (per face fn),
    settle (gap over the first part), weight (per vertex, instead of imp: reduce with lib/qem.py)."""
    low, high, sc = [], {}, {}
    for name, shape, budget, hi, s, o in items:
        q = shape
        if o.get("neat"):
            q = lowpoly.neat(q)
            if callable(o.get("weight")):  # crumbs the noise left floating
                q = lowpoly.unpinch(crowd.drop_small(q, 2000))
            if callable(o.get("imp")):
                o["imp"] = o["imp"](q)
            if callable(o.get("weight")):
                o["weight"] = o["weight"](q)
        p = lowpoly.reduce(q, budget, o["weight"], **o.get("qem", {})) if o.get("weight") is not None else lowpoly.decimate(q, budget, B, o.get("imp"))
        p.name = name
        if o.get("settle"):
            bn = low[0].extra.get("bone")
            if o.get("on"):
                lowpoly.settle(p, next(q for q in low if q.name == o["on"]), o["settle"], deep=0.022)
            elif bn is None:
                lowpoly.settle(p, low[0], o["settle"])
            else:  # horn may poke through
                lowpoly.settle(p, select(low[0], vmask=bn < 0.3), o["settle"], facing=0.8, deep=0.030)
        if o.get("charts"):
            g = regions(p) if o.get("regions") else o["groups"](p.fcenters()) if o.get("groups") else None
            p.chart = charts.charts(p, *o["charts"], groups=g)
            if o.get("regions"):
                hd = bw(p, "Head", "Jaw")[p.lv.reshape(-1, 3)].mean(1) > 0.5
                hn = bw(p, *["%s%s" % (s_, k) for s_ in ("Left", "Right") for k in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*")])[p.lv.reshape(-1, 3)].mean(1) > 0.5
                ft = bw(p, "LeftFoot", "RightFoot", "LeftToes", "RightToes")[p.lv.reshape(-1, 3)].mean(1) > 0.5
                print("  %s: trunk %d, arms %d (hands %d), legs %d (feet %d), neck %d, head %d" % (name, (g == 0).sum(), np.isin(g, (1, 2)).sum(), hn.sum(), np.isin(g, (3, 4)).sum(), ft.sum(), ((g == 5) & ~hd).sum(), hd.sum()))
        if o.get("loops"):
            p.chart = in_loops(p, o["loops"])
        fc = p.fcenters()
        p.face_scale = (o["scale"](p, fc) if o.get("scale") else np.ones(len(p.lt))) * np.where(fc[:, 2] < 0.03, 0.75, 1.0)
        low.append(p)
        if hi:
            high[name] = hi
        sc[name] = s
    return low, high, sc


def regions(p):
    """Head, arms, legs and trunk by the weights: keeps the charts of a naked body short."""
    f = p.lv.reshape(-1, 3)
    arm = [bw(p, *["%s%s" % (s, k) for k in ("UpperArm", "LowerArm", "Hand", "Thumb*", "Index*", "Middle*", "Ring*", "Little*")])[f].mean(1) for s in ("Left", "Right")]
    leg = [bw(p, *["%s%s" % (s, k) for k in ("UpperLeg", "LowerLeg", "Foot", "Toes")])[f].mean(1) for s in ("Left", "Right")]
    head = bw(p, "Neck", "Head", "Jaw")[f].mean(1)
    g = np.stack([np.full(len(f), 0.5), *arm, *leg, head], -1)
    return g.argmax(1)


def in_loops(p, n):
    """Charts of belts: every loose loop in n pieces round its middle, along the longest way."""
    k = crowd.comp_ids(p)[p.lv[p.ls]]
    c, out = p.fcenters(), np.zeros(len(p.lt), int)
    for i in np.unique(k):
        m = k == i
        x = c[m] - c[m].mean(0)
        u = np.linalg.svd(x, full_matrices=False)[2]
        a = (np.arctan2(x @ u[1], x @ u[0]) / (2 * np.pi)) % 1.0
        out[m] = i * n + np.minimum((a * n).astype(int), n - 1)
    return charts.crumbs(p, out, 0.0002)


def finish2(cid, J, T, items, extra=None, ao_dist=0.35, smart=(), limit=5000):
    low, high, sc = low_parts(items)
    total = sum(p.ntris() for p in low)
    print("  budget:", " ".join("%s %d" % (p.name, p.ntris()) for p in low), "=", total)
    print("  charts:", " ".join("%s %d" % (p.name, p.chart.max() + 1) for p in low if getattr(p, "chart", None) is not None))
    assert total <= limit, "%s is over the triangle budget" % cid
    crowd.finish_geometry(cid, low, high, J, T, sc, smart=smart, ao_dist=ao_dist, extra=extra, tight=True)


# ================================================================ grey
def geo_grey(cid="grey"):
    d, P, J, T = sculpt(cid)
    b = P["body"]
    # ---- on the body, while the hand is still open
    tors = [select(b, vmask=bw(b, *TORSO) > 0.55)]
    zh = 0.760
    belt, _ = props.strap("belt", tors, (0, 0, zh), (0, 0.10, 1), 0.030, 0.0035, 32, thickness=0.006)
    props.copy_weights(belt, b, only=["Hips", "Spine"])
    a, c = np.array([0.058, 0.0, 1.130]), np.array([-0.100, 0.0, zh + 0.044])  # over his right shoulder, down to the left hip
    band, _ = props.strap("belt", tors, 0.5 * (a + c), np.cross([0, 1, 0], c - a), 0.026, 0.0035, 44, thickness=0.006)
    props.copy_weights(band, b, only=list(TORSO))
    buckle = props.move(props.box("gun", (0.040, 0.010, 0.036), 0.006, "Hips"), None, out_of(b, (0, 0, zh), (0, 1, 0.05)) + [0, 0.010, 0])
    props.copy_weights(buckle, b, only=["Hips", "Spine"], rigid=True)
    pack_, cells = props.power_pack()
    back = out_of(b, (0, 0, 1.020), (0, -1, 0))
    R = np.array([[1, 0, 0], [0, np.cos(0.10), -np.sin(0.10)], [0, np.sin(0.10), np.cos(0.10)]])
    pack_, cells = (props.move(q, R, back + [0, 0.004, 0]) for q in (pack_, cells))
    # ---- tag on the toe of whoever was on the table
    toe = J["LeftToes"] + CR_("LeftToes") @ np.array([0.0195, 0.030, 0.0])
    f = CR_("LeftToes")
    ring = np.array([toe + 0.0125 * (np.cos(t) * f[:, 0] + np.sin(t) * np.array([0, 0, 1.0])) + f[:, 1] * 0.002 * np.sin(3 * t) for t in np.arange(7) / 6 * 2 * np.pi])
    string = props.tube("tag", ring, 0.0013, 3, "LeftToes", (0.5, 0.45, 0.35), False)
    tag = props.card("tag", 0.038, 0.062, "LeftToes", bend=0.004)
    y = norm(np.array([0.62, 0.78, 0.0]))  # lies on the floor beside the toe
    start = toe + y * 0.0135
    start[2] = 0.0085
    y = norm(y - [0, 0, 0.085])
    F = np.stack([norm(np.cross(y, [0, 0, 1.0])), y, np.cross(norm(np.cross(y, [0, 0, 1.0])), y)], -1)
    tag = props.merge("tag", string, props.move(tag, F, start))
    # ---- gun in the hand
    gun, cell = props.plasma_pistol()
    g = anim.finger_pose(per_finger={"Index": (34, 62, 34), "Middle": (54, 80, 46), "Ring": (58, 80, 46), "Little": (58, 80, 46)}, spread=0.3, thumb=(14, 26, 30))
    ex = holding(P, J, T, "Right", g, "Weapon", {"gun": gun, "cell_g": cell}, pitch=14, fwd=0.066, out=0.021)

    def imp(q):
        head = smoothstep(1.215, 1.27, q.co[:, 2])
        hand = bw(q, *["%s%s" % (s, k) for s in ("Left", "Right") for k in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*")])
        return np.clip(0.30 + 0.10 * head + 0.45 * np.maximum(q.extra["lid"], q.extra["mouth"]) + 0.36 * hand + 0.20 * bw(q, "LeftToes", "RightToes") + 0.16 * bw(q, "LeftFoot", "RightFoot") + 0.42 * bw(q, "Jaw"), 0, 0.92)
    scale = lambda p, fc: 1.0 + 0.75 * smoothstep(1.20, 1.28, fc[:, 2]) - 0.15 * smoothstep(0.70, 0.60, fc[:, 2])
    rig_ = {"gun": "Weapon", "cell_g": "Weapon"}
    finish2(cid, J, T, [("skin", b, 3930, [b], 1.0, dict(neat=True, imp=imp, charts=CH, regions=True, scale=scale)), ("eyes", low_eyes(d), 130, None, 1.5, {}),
                        ("belt", props.merge("belt", belt, band), 200, None, 0.75, dict(settle=0.0022, loops=3)), ("pack", pack_, 130, None, 0.9, {}), ("cells", rename(cells, "cells"), 40, None, 0.8, {}),
                        ("tag", tag, 60, None, 1.5, {}), ("gun", P["gun"], 380, None, 1.0, {}), ("cell_g", P["cell_g"], 20, None, 0.9, {}), ("buckle", rename(buckle, "buckle"), 30, None, 0.9, {})],
            smart=("gun", "pack", "tag", "belt", "eyes", "buckle", "cells", "cell_g"), extra={"bones": [ex], "rigid": rig_, "locked": ["RightFingers", "RightThumb"], "sculpt": {k: d[k] for k in ("eyes", "dims", "mouth")}})


# ================================================================ tall one
def hang(p, top, bone_name, parent, extra):
    """A part that swings from the point `top`: gets a bone of its own (rest: straight down)."""
    q = props.move(p, None, top)
    extra["bones"].append((bone_name, parent, np.asarray(top, float), np.eye(3)))
    extra["rigid"][q.name] = bone_name
    return q


def geo_tall_one(cid="tall_one"):
    d, P, J, T = sculpt(cid)
    b = P["body"]
    ex = {"bones": [], "rigid": {}, "sculpt": {k: d[k] for k in ("eyes", "dims", "mouth", "arc")}}
    steel, hanging = [], []
    for s, m, n in (("Left", -1, 4), ("Right", 1, 2)):
        E, W = J[s + "LowerArm"], J[s + "Hand"]
        ax = norm(W - E)
        c = E * 0.07 + W * 0.93
        arm = select(b, vmask=bw(b, s + "LowerArm", s + "Hand") > 0.5)
        up = norm(np.array([0, 0, 1.0]) - ax[2] * ax)
        F = np.stack([np.cross(ax, up), ax, up], -1)
        r = np.quantile([props._ray([arm], c + ax * o, norm(np.cos(t) * F[:, 0] + np.sin(t) * F[:, 2])[None])[0] for o in (-0.02, 0.02) for t in np.arange(12) / 12 * 2 * np.pi], 0.75)
        cf = props.cuff("steel", r + 0.004, 0.017, 0.066, 10, s + "LowerArm")
        steel.append(cr.rigid(props.move(cf, F, c), s + "LowerArm"))
        lug = c + F @ np.array([0, 0, -(r + 0.004 + 0.017 + 0.012)])
        ch = props.chain_links("chain_" + s[0].lower(), n, bone=s + "LowerArm", seed=5 + n, segs=6)
        hanging.append(hang(ch, lug, s + "HandChain", s + "LowerArm", ex))
    K, Q = J["RightLowerLeg"], J["RightFoot"]
    ax = norm(Q - K)
    c = K * 0.16 + Q * 0.84
    up = norm(np.array([0.35, -1.0, 0]) - (np.array([0.35, -1.0, 0]) @ ax) * ax)
    F = np.stack([np.cross(ax, up), ax, up], -1)
    leg = select(b, vmask=bw(b, "RightLowerLeg", "RightFoot") > 0.5)
    r = max(props._ray([leg], c, norm(np.cos(t) * F[:, 0] + np.sin(t) * F[:, 2])[None])[0] for t in np.arange(12) / 12 * 2 * np.pi)
    steel.append(cr.rigid(props.move(props.cuff("steel", r + 0.004, 0.016, 0.060, 10, "RightLowerLeg"), F * [1, 1, 1], c), "RightLowerLeg"))
    lug = c + F @ np.array([0, 0, -(r + 0.032)])
    hanging.append(hang(props.chain_links("chain_f", 3, bone="RightLowerLeg", seed=3, segs=6), lug, "RightFootChain", "RightLowerLeg", ex))
    # what is left of the table it was strapped to
    hide = select(b, vmask=b.extra["bone"] < 0.05)
    tors = [select(hide, vmask=bw(hide, *TORSO) > 0.55)]
    zb = 1.775
    belt, _ = props.strap("strap", tors, (0, -0.03, zb), (0, 0.06, 1), 0.078, 0.004, 32, thickness=0.009)
    props.copy_weights(belt, b, only=["Hips", "Spine", "Chest", "UpperChest"])
    fr = out_of(b, (0, -0.03, zb), (0.25, 1, 0))
    bk = props.copy_weights(props.move(props.box("steel", (0.074, 0.016, 0.100), 0.008, "Spine"), None, fr + [0, 0.014, 0]), b, only=["Spine", "Chest"], rigid=True)
    steel.append(bk)
    end = ribbon("strap", taut(hide, [(-0.098, 0.070, 1.768), (-0.140, 0.080, 1.660), (-0.172, 0.095, 1.560), (-0.178, 0.100, 1.450), (-0.170, 0.100, 1.370)], 0.012, 24, 30), 0.066, hide, 7)
    props.copy_weights(end, b, only=["Hips", "Spine"])
    # VISITOR
    nk = [select(b, vmask=bw(b, "Neck", "UpperChest", "LeftShoulder", "RightShoulder") > 0.5)]
    low = out_of(b, (0, 0.0, 2.165), (0, 1, 0)) + [0, 0.012, 0]
    rb = []
    for m in (-1, 1):
        g = [low + [0.004 * m, 0, 0], (0.034 * m, 0.170, 2.280), (0.070 * m, 0.165, 2.400), (0.100 * m, 0.150, 2.520), (0.122 * m, 0.110, 2.630), (0.128 * m, 0.030, 2.700), (0.085 * m, -0.070, 2.730), (0.004 * m, -0.120, 2.735)]
        rb.append(ribbon("lanyard", taut(hide, g, 0.010, 40, 60), 0.024, hide, 12, True))
    lan = props.merge("lanyard", *rb)
    props.copy_weights(lan, b, only=["Chest", "UpperChest", "Neck", "LeftShoulder", "RightShoulder"])
    cardp = props.card("pass", 0.150, 0.205, "UpperChest", bend=0.0, n=1, thick=0.007)
    cardp = props.move(cardp, np.stack([np.array([1.0, 0, 0]), np.array([0, 0, -1.0]), np.array([0, 1.0, 0])], -1), (0, 0.004, -0.030))
    clip = props.move(props.box("pass", (0.026, 0.010, 0.036), 0.0, "UpperChest"), None, (0, 0.002, -0.014))
    hanging.append(hang(props.merge("pass", cardp, clip), low, "ChestPass", "UpperChest", ex))

    def weight(q):
        both = lambda *k: bw(q, *[s + x for s in ("Left", "Right") for x in k])
        head = smoothstep(2.74, 2.86, q.co[:, 2])
        return 1.0 + 0.7 * head + 2.0 * head * smoothstep(0.16, 0.30, q.co[:, 1]) + 4.6 * np.maximum(q.extra["lid"], q.extra["mouth"]) + 0.25 * both("Hand", "Thumb*", "Index*", "Middle*", "Ring*") + 0.35 * both("Toes", "Foot") - 0.28 * both("LowerArm", "UpperArm")
    scale = lambda p, fc: 1.0 + (0.30 + 0.65 * smoothstep(0.18, 0.26, fc[:, 1])) * smoothstep(2.70, 2.85, fc[:, 2]) - 0.22 * smoothstep(1.45, 1.2, fc[:, 2])
    items = [("skin", b, 3990, [b], 1.0, dict(neat=True, weight=weight, qem=dict(reg=0.002, shape=0.12), charts=CH2, regions=True, scale=scale)), ("eyes", low_eyes(d, 3, 10), 100, None, 1.3, {}),
             ("strap", props.merge("strap", belt, end), 180, None, 0.8, dict(settle=0.004, loops=3)), ("steel", props.merge("steel", *steel), 300, None, 0.9, {}),
             ("lanyard", lan, 80, None, 1.0, dict(settle=0.003)), ("pass", hanging[-1], 40, None, 1.7, {})]
    items += [(h.name, h, 400, None, 0.9, {}) for h in hanging[:-1]]
    finish2(cid, J, T, items, smart=("strap", "steel", "lanyard", "pass", "eyes", "chain_l", "chain_r", "chain_f"), extra=ex, ao_dist=0.6)


CH2 = (62, 0.0024)


# ================================================================ soldiers
def bloused(pants, boots, J, top=0.300, over=0.055):
    """Trouser legs end just under the edge of the boots, gathered over it."""
    q = crowd.cut(lowpoly.subdivide(pants, B, 2), below(top))
    boots = drop_small(boots, 600)
    for s in ("Left", "Right"):
        K, A = J[s + "LowerLeg"], J[s + "Foot"]
        m = np.sign(q.co[:, 0]) == np.sign(K[0])
        z = q.co[:, 2]
        t = np.clip((z - A[2]) / (K[2] - A[2]), 0, 1)[:, None]
        ax = A + (K - A) * t
        bo = boots.co[(np.sign(boots.co[:, 0]) == np.sign(K[0])) & (np.abs(boots.co[:, 2] - top - 0.01) < 0.03)]
        c = 0.5 * (bo.min(0) + bo.max(0))
        ax[:, :2] += (c[:2] - (A + (K - A) * np.clip((top - A[2]) / (K[2] - A[2]), 0, 1))[:2]) * smoothstep(top + 0.16, top + 0.02, z)[:, None]
        d = q.co - ax
        d[:, 2] = 0
        r = np.linalg.norm(d, axis=1)
        an, bn = np.arctan2(d[:, 0], d[:, 1]), np.arctan2(bo[:, 0] - c[0], bo[:, 1] - c[1])
        rb = np.linalg.norm(bo[:, :2] - c[:2], axis=1)
        k = np.array([rb[np.abs((bn - x + np.pi) % (2 * np.pi) - np.pi) < 0.35].max(initial=0.05) for x in np.linspace(-np.pi, np.pi, 25)])
        edge = np.interp(an, np.linspace(-np.pi, np.pi, 25), k) + 0.005
        puff = edge + 0.021 * np.sin(np.pi * np.clip((z - top) / over, 0, 1) ** 0.8) + 0.004 * np.sin(9 * np.arctan2(d[:, 0], d[:, 1]) + 3 * t[:, 0])
        w = smoothstep(top + 0.14, top + over, z) * m
        want = np.where(z < top + over, puff, np.maximum(puff, r * 0.86))
        q.co = q.co + d / np.maximum(r, 1e-6)[:, None] * ((want - r) * w)[:, None]
    return q


def flask(name, bone="Hips"):
    """Canteen in its cover, standing along +Z, flat side to -Y."""
    a = props.tube(name, np.array([[0, 0, z] for z in (-0.082, -0.070, 0.0, 0.048, 0.066, 0.070, 0.090)]), [0.040, 0.057, 0.064, 0.056, 0.022, 0.018, 0.017], 8, bone, (0.2, 0.2, 0.12), True, (0, 1, 0), 0.56)
    return a


def geo_infected_soldier(cid="infected_soldier"):
    h = mh.Human(gender=1, age=0.55, muscle=0.55, weight=0.38, height=0.55, proportions=0.6,
                 targets={"head/head-fat-decr": 0.5, "cheek/*-cheek-inner-decr": 0.6, "cheek/*-cheek-bones-incr": 0.4, "eyes/*-eye-bag-incr": 0.6, "eyes/*-eye-push2-in": 0.6,
                          "chin/chin-jaw-drop-incr": 0.3, "chin/chin-prominent-incr": 0.3, "nose/nose-hump-incr": 0.3, "neck/neck-scale-horiz-decr": 0.2})
    common_wear(h)
    h.wear(wardrobe("shirts02:elvs_male_shirt_untucked_bd1"), name="shirt")
    h.wear(wardrobe("pants01:cortu_cargo_pants"), name="pants")
    h.wear(wardrobe("shoes03:mindfront_shoes_biker_boots_male"), name="boots")
    h.wear(wardrobe("hats02:mrgreaterthan_m1_helmet"), name="helmet")
    P, J, T = rest(h)
    b, shirt, pants, boots = P["body"], drop_small(P["shirt"], 300), P["pants"], P["boots"]
    # ---- the arm that is no longer his
    so.rotten_arm([b, shirt], J, T)
    b = lowpoly.subdivide(b, B, 1)
    hd, ne = J["Head"], J["Neck"]
    side = smoothstep(-0.02, 0.05, b.co[:, 0]) * bw(b, "Neck", "Head", "Jaw", "UpperChest")
    sick = bw(b, "RightLowerArm", "RightHand") + 0.8 * bw(b, "RightUpperArm") + 0.5 * bw(b, "RightShoulder") + 0.35 * side * smoothstep(hd[2] + 0.06, hd[2] - 0.02, b.co[:, 2])
    so.lumps(b, np.clip(sick, 0, 1), 0.011, 26)
    U, E, W = J["RightUpperArm"], J["RightLowerArm"], J["RightHand"]

    def on(a, d, f, s_, ang, r=0.11):
        t = np.radians(ang)
        return a + d * s_ + r * (np.cos(t) * -f[:, 2] + np.sin(t) * f[:, 0])
    F, Fu = CR_("RightLowerArm"), CR_("RightUpperArm")
    eggs = [(on(E, W - E, F, a, g), r, hh, n) for a, g, r, hh, n in ((0.08, -5, .032, 1.3, 7), (0.30, 22, .044, 1.2, 8), (0.42, -28, .030, 1.4, 7), (0.52, 62, .022, 1.2, 5), (0.63, 8, .026, 1.5, 6), (0.80, 40, .018, 1.3, 5), (0.80, -20, .021, 1.3, 5))]
    eggs += [(on(U, E - U, Fu, a, g), r, hh, n) for a, g, r, hh, n in ((-0.02, 0, .046, 1.25, 8), (0.14, 48, .032, 1.3, 7), (0.24, 0, .034, 1.4, 7), (0.17, -50, .026, 1.3, 6), (0.46, -15, .020, 1.2, 5))]
    eye = J["RightEye"]
    eggs += [((0.080, 0.02, ne[2] + 0.055), .023, 1.2, 6), ((0.090, -0.02, ne[2] + 0.010), .032, 1.3, 7), ((0.075, 0.075, hd[2] - 0.045), .013, 1.0, 5), (eye + [0.004, 0.03, 0.000], .022, 0.95, 7), (eye + [0.034, 0.005, -0.030], .012, 1.0, 5)]
    pods, at = so.pods(b, eggs, up=(0, 0, 0.15))
    pods_hi, _ = so.pods(None, eggs, at=at, fine=True)
    b.extra["sick"] = np.clip(sick, 0, 1)
    # ---- fatigues
    arm = norm(E - U)
    near = lambda Q: 0.100 - np.linalg.norm(Q - U - ((Q - U) @ arm)[:, None] * arm, axis=1)
    fs = union(lambda Q: np.minimum(np.where(Q[:, 0] > 0.13, (Q - U) @ arm + 0.012, -1.0), near(Q)), lambda Q: np.where(Q[:, 0] > 0.30, 0.1, -1.0), sphere(U + [0.0, -0.01, 0.05], 0.085, (1.0, 1.2, 1.0)), sphere(J["LeftLowerArm"] + [0.0, -0.05, -0.02], 0.050, (1.1, 1.0, 0.9)),
               sphere((0.135, 0.06, J["Spine"][2] + 0.05), 0.055, (0.8, 1.2, 1.5)), below(J["Hips"][2] - 0.085))
    jacket = tear(shirt, fs, seed=23, amp=0.020, flare=0.006)
    fp = union(sphere(J["RightLowerLeg"] + [0.0, 0.06, 0.02], 0.056, (1.0, 1.2, 1.1)), sphere(J["LeftUpperLeg"] + [-0.07, 0.04, -0.27], 0.045, (0.9, 1.4, 1.6)))
    legs = bloused(pants, boots, J)
    legs = tear(legs, fp, seed=29, amp=0.013)
    # ---- helmet, too large, strap torn
    cap, out, piv = so.helmet(P["helmet"], 1.12, (0, -0.002, -0.022), 5, -5)
    strap = so.dangling("strap", out(np.array([[-0.084, 0.072, 1.708]]))[0], (-0.112, 0.075, 1.565), 0.016, (-1, 0.3, 0))
    # ---- webbing
    zb = J["Hips"][2] + 0.055
    tors = torso_only(jacket, legs)
    belt, (mid, dr, al, N) = props.strap("web", tors, (0, 0.0, zb), (0, 0.06, 1), 0.052, 0.005, 22)
    props.copy_weights(belt, jacket, only=["Hips", "Spine"])
    az = np.degrees(np.arctan2(mid[:, 0], mid[:, 1]))

    def on_belt(q, deg, dz=0.0, off=0.0, tilt=0.0):
        k = int(np.argmin(np.abs((az - deg + 180) % 360 - 180)))
        o = norm(dr[k] * [1, 1, 0])
        x = np.cross(o, [0, 0, 1.0])
        t = np.radians(tilt)
        z = np.array([0, 0, 1.0]) * np.cos(t) + x * np.sin(t)
        q = props.move(q, np.stack([np.cross(o, z), o, z], -1), mid[k] + o * off + [0, 0, dz])
        return props.copy_weights(q, [jacket, legs], only=["Hips", "Spine"], rigid=True)
    kit = [on_belt(props.box("kit", (0.088, 0.046, 0.108), 0.014, taper=(0.90, 0.92)), g, -0.012, 0.020, tl) for g, tl in ((-34, 0), (36, 3), (-78, -2))]
    kit.append(on_belt(flask("kit"), 122, -0.040, 0.034, 5))
    kit.append(on_belt(props.box("kit", (0.058, 0.012, 0.046), 0.006), 0, 0, 0.004))
    sus = []
    for m in (-1, 1):
        f0 = out_of(jacket, (0.080 * m, 0.0, zb + 0.02), (0, 1, 0))
        g = [f0, (0.082 * m, 0.135, J["Chest"][2]), (0.088 * m, 0.13, J["UpperChest"][2]), (0.092 * m, 0.06, ne[2] - 0.075), (0.090 * m, -0.03, ne[2] - 0.055), (0.070 * m, -0.14, J["UpperChest"][2] + 0.04), (0.045 * m, -0.14, J["Chest"][2]), (0.030 * m, -0.12, zb + 0.02)]
        sus.append(ribbon("web", taut(jacket, g, 0.005, 34, 12, 0.013), 0.040, jacket, 15))
    web = props.merge("web", belt, props.copy_weights(props.merge("web", *sus), jacket, only=list(TORSO)))
    # ---- declared
    ex = {"bones": [("HeadHelmet", "Head", piv, np.eye(3))], "rigid": {"helmet": "HeadHelmet", "strap": "HeadHelmet"}, "solid": ["helmet"], "pods": at}
    top = out_of(jacket, (-0.088, 0.0, J["UpperChest"][2] + 0.035), (0, 1, 0)) + [0, 0.026, 0]
    card = props.move(props.card("tag", 0.088, 0.140, "UpperChest", bend=0.004, n=2, thick=0.004), np.stack([np.array([1.0, 0, 0]), np.array([0, 0, -1.0]), np.array([0, 1.0, 0])], -1), (0, 0.003, -0.030))
    string = props.tube("tag", np.array([[0, -0.006, 0.0], [0.004, 0.002, -0.018], [0, 0.003, -0.036]]), 0.0016, 3, "UpperChest", caps=False)
    tag = hang(props.merge("tag", card, string), top, "ChestTag", "UpperChest", ex)
    # ---- what nobody sees
    keep = lambda Q: np.maximum(np.where(Q[:, 2] > J["Hips"][2] - 0.05, fs(Q), -1), np.where(Q[:, 2] < J["Hips"][2] - 0.02, fp(Q), -1)) > -0.040
    lowpoly.hide_under(b, [jacket, legs, boots], dist=0.06, erode=1, keep=lambda Q: keep(Q) | (bw(b, "Neck") > 0.25))
    lowpoly.hide_under(b, [cap], dist=0.05, erode=2)
    b.hide |= bw(b, "LeftFoot", "LeftToes", "RightFoot", "RightToes") > 0.5
    skin = drop_small(b.without_hidden(), 40)
    face = smoothstep(0.02, 0.09, skin.co[:, 1] - hd[1]) * (bw(skin, "Head", "Jaw") > 0.5)
    hands = bw(skin, *["%s%s" % (s_, k) for s_ in ("Left", "Right") for k in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*", "Little*")])
    w_skin = 1.0 + 2.2 * face + 0.7 * hands - 0.35 * bw(skin, "RightUpperArm", "RightLowerArm")
    eyes = select(P["eyes"], vmask=P["eyes"].co[:, 0] < 0)
    scale = lambda p_, fc: np.where((fc[:, 2] > hd[2] - 0.06) & (fc[:, 1] > hd[1]), 1.9, np.where(fc[:, 0] > 0.2, 1.05, 1.0))
    one = lambda q: np.ones(len(q.co))
    shoes = drop_small(boots, 600)
    k_ = comp_ids(P["helmet"])
    steel_ = select(P["helmet"], vmask=np.isin(k_, (1, 6)))  # the net is painted
    steel_.mat = {"color": (0.5, 0.5, 0.5)}
    finish2(cid, J, T, [("skin", skin, 2040, [b], 1.0, dict(weight=w_skin, scale=scale, charts=(64, 0.0010), regions=True)), ("pods", pods, 480, [pods_hi], 1.15, {}), ("jacket", jacket, 850, [P["shirt"]], 0.82, dict(weight=one(jacket), charts=(70, 0.0040), regions=True)),
                        ("pants", legs, 640, [pants], 0.75, dict(weight=one(legs), charts=(75, 0.0050), regions=True)), ("boots", shoes, 330, [boots], 0.68, dict(weight=one(shoes), charts=(75, 0.0030))), ("helmet", cap, 200, [steel_], 1.0, {}), ("strap", strap, 12, None, 0.9, {}),
                        ("web", web, 130, None, 0.85, dict(settle=0.003, on="jacket")), ("kit", props.merge("kit", *kit), 260, None, 0.85, {}), ("tag", tag, 40, None, 2.3, {}),
                        ("eyes", eyes, 30, [P["eyes"]], 1.5, {}), ("teeth", P["teeth"], 110, [P["teeth"]], 1.15, {})],
            smart=("teeth", "kit", "web", "tag", "strap", "pods"), extra=ex)


def egg_on(J, side, k):
    """fn(along, angle, radius): a point beside a long bone (upper arm: k = "UpperArm"), angle 0 = back of the arm, + towards the thumb."""
    A, Z = J[side + k], J[side + ("LowerArm" if k == "UpperArm" else "Hand")]
    f, m = CR_(side + k), 1 if side == "Right" else -1

    def at(s_, ang, r=0.11):
        t = np.radians(ang)
        return A + (Z - A) * s_ + r * (np.cos(t) * -f[:, 2] + m * np.sin(t) * f[:, 0])
    return at


def geo_infected_soldier_b(cid="infected_soldier_b"):
    """The helmet had to go. There is no room for it any more."""
    h = mh.Human(gender=1, age=0.50, muscle=0.80, weight=0.62, height=0.50, proportions=0.45,
                 targets={"head/head-square": 0.6, "chin/chin-width-incr": 0.6, "neck/neck-scale-horiz-incr": 0.6, "nose/nose-scale-horiz-incr": 0.6, "nose/nose-hump-decr": 0.3,
                          "forehead/forehead-scale-vert-decr": 0.4, "mouth/mouth-scale-horiz-incr": 0.4, "eyes/*-eye-scale-decr": 0.3, "eyes/*-eye-push2-in": 0.4})
    common_wear(h)
    h.wear(wardrobe("shirts01:toigo_basic_tucked_t-shirt"), name="tee")
    h.wear(wardrobe("pants01:cortu_cargo_pants"), name="pants")
    h.wear(wardrobe("shoes03:mindfront_shoes_biker_boots_male"), name="boots")
    h.wear(wardrobe("equipment03:mindfront_tactical_vest_male"), name="vest")
    P, J, T = rest(h)
    b, tee, pants, boots, vest = (P[k] for k in ("body", "tee", "pants", "boots", "vest"))
    so.rotten_arm([b, tee], J, T, "Left")
    b = lowpoly.subdivide(b, B, 1)
    hd, ne, eye = J["Head"], J["Neck"], J["LeftEye"]
    hc = np.array([0.0, eye[1] - 0.085, eye[2] + 0.015])  # middle of the skull
    nest = hc + [-0.062, -0.005, 0.075]
    sick = bw(b, "LeftLowerArm", "LeftHand") + 0.8 * bw(b, "LeftUpperArm") + 0.5 * bw(b, "LeftShoulder") + 0.9 * smoothstep(0.135, 0.060, np.linalg.norm(b.co - nest, axis=1)) * bw(b, "Head", "Jaw")
    so.lumps(b, np.clip(sick, 0, 1), 0.010, 26, 5)
    fo, up_ = egg_on(J, "Left", "LowerArm"), egg_on(J, "Left", "UpperArm")
    eggs = [(fo(a, g), r, hh, n) for a, g, r, hh, n in ((0.02, -12, .036, 1.25, 7), (0.24, 24, .050, 1.2, 8), (0.36, -36, .027, 1.4, 6), (0.52, 6, .037, 1.35, 7), (0.66, -24, .024, 1.3, 5), (0.74, 30, .020, 1.3, 5), (0.86, -2, .022, 1.2, 5))]
    eggs += [(up_(a, g), r, hh, n) for a, g, r, hh, n in ((0.34, 14, .031, 1.3, 6), (0.52, -34, .021, 1.2, 5))]
    skull = lambda *d: out_of(b, hc, d)
    eggs += [(skull(*d), r, hh, n) for d, r, hh, n in (((-0.62, 0.06, 0.82), .062, 1.20, 8), ((-0.98, 0.10, 0.26), .049, 1.2, 8), ((-0.42, 0.76, 0.62), .038, 1.2, 7), ((0.02, -0.30, 1.0), .044, 1.3, 8), ((-0.66, -0.68, 0.50), .052, 1.2, 8),
                                                      ((-0.95, -0.60, -0.10), .031, 1.2, 6), ((-0.05, 0.48, 0.95), .028, 1.3, 6), ((-0.80, 0.68, 0.06), .023, 1.2, 5), ((0.42, 0.06, 0.92), .025, 1.2, 6), ((-0.10, -0.98, 0.34), .034, 1.2, 6), ((-0.74, 0.62, -0.42), .015, 1.1, 5))]
    eggs += [(eye + [-0.002, 0.03, 0.000], .021, 0.95, 7), ((-0.090, -0.02, ne[2] + 0.030), .030, 1.3, 7)]
    pods, at = so.pods(b, eggs, up=(0, 0, 0.12))
    pods_hi, _ = so.pods(None, eggs, at=at, fine=True)
    b.extra["sick"] = np.clip(sick, 0, 1)
    # ---- undershirt, trousers, the vest over it
    U, E = J["LeftUpperArm"], J["LeftLowerArm"]
    arm = norm(E - U)
    ft = union(lambda Q: np.where(Q[:, 0] < -0.13, (Q - U) @ arm + 0.005, -1.0), sphere(U + [0.01, 0.02, 0.04], 0.070, (1.0, 1.2, 1.0)))
    shirt = tear(tee, ft, seed=33, amp=0.018, flare=0.005)
    fp = union(sphere(J["LeftLowerLeg"] + [0.0, 0.06, 0.03], 0.058, (1.0, 1.2, 1.1)), sphere(J["RightUpperLeg"] + [0.05, 0.05, -0.20], 0.048, (0.9, 1.4, 1.7)))
    legs = tear(bloused(pants, boots, J), fp, seed=39, amp=0.013)
    kv = comp_ids(vest)
    big = int(np.argmax([np.ptp(vest.co[kv == i][:, 0]) for i in range(kv.max() + 1)]))
    vest_lo = select(vest, vmask=kv == big)
    # its magazine pouches are a dozen thin shells each: one box instead, the picture comes from the shells
    vn, boxes = vest.vnormals(), []
    pieces = [i for i in range(kv.max() + 1) if 0.09 < np.ptp(vest.co[kv == i][:, 0]) < 0.12 and np.ptp(vest.co[kv == i][:, 2]) > 0.2]
    pieces.sort(key=lambda i: -np.prod(np.ptp(vest.co[kv == i], axis=0)))
    taken = []
    for i in pieces:
        q = vest.co[kv == i]
        c = 0.5 * (q.min(0) + q.max(0))
        if any(np.linalg.norm(c - t) < 0.05 for t in taken):  # the magazine inside
            continue
        taken.append(c)
        near = np.argsort(np.linalg.norm((vest.co - c) * [1, 1, 0.3], axis=1) + 9 * (kv != big))[:40]
        o = norm(vn[near].mean(0) * [1, 1, 0])
        x = np.cross(o, [0, 0, 1.0])
        a, b_ = (q - c) @ x, (q - c) @ o
        c = c + x * 0.5 * (a.min() + a.max()) + o * 0.5 * (b_.min() + b_.max())
        B_ = props.box("pouch", (np.ptp(a) * 0.98, np.ptp(b_), np.ptp(q[:, 2])), 0.009, taper=(0.97, 0.93))
        boxes.append(props.copy_weights(props.move(B_, np.stack([-x, o, [0, 0, 1.0]], -1) if np.cross(-x, o)[2] > 0 else np.stack([x, o, [0, 0, 1.0]], -1), c), vest_lo, rigid=True))
    print("  pouches", len(boxes))
    pouch = props.merge("pouch", *boxes)
    # ---- on the legs: one knee pad, an empty holster
    k = J["RightLowerLeg"]
    front = out_of(legs, k + [0, 0, 0.01], (0, 1, 0))
    pad = props.copy_weights(props.move(props.box("kit", (0.112, 0.034, 0.150), 0.022, taper=(0.74, 0.74)), None, front + [0, 0.008, 0]), legs, only=["RightUpperLeg", "RightLowerLeg"], rigid=True)
    one_leg = select(legs, vmask=legs.co[:, 0] > 0.0)
    bands = []
    for z, g in ((k[2] - 0.045, ("RightUpperLeg", "RightLowerLeg")), (J["RightUpperLeg"][2] - 0.150, ("RightUpperLeg", "Hips"))):
        c = one_leg.co[np.abs(one_leg.co[:, 2] - z) < 0.02]
        q, (mid, dr, _, _) = props.strap("web", [one_leg], (0.5 * (c[:, 0].min() + c[:, 0].max()), 0.5 * (c[:, 1].min() + c[:, 1].max()), z), (0, 0, 1), 0.036, 0.0045, 12)
        bands.append(props.copy_weights(q, one_leg, only=list(g)))
    i = int(np.argmax(mid[:, 0]))
    ho = props.move(props.box("kit", (0.046, 0.105, 0.190), 0.014, taper=(0.85, 0.70)), None, mid[i] + [0.020, -0.004, -0.030])
    ho = props.copy_weights(ho, one_leg, only=["RightUpperLeg", "Hips"], rigid=True)
    kit = props.merge("kit", pad, ho)
    web = props.merge("web", *bands)
    # ---- dog tags
    ex = {"bones": [], "rigid": {}, "pods": at}
    over = props.merge("over", b, shirt, vest)
    ch = out_of(over, (0.004, 0.0, J["UpperChest"][2] + 0.090), (0, 1, 0)) + [0, 0.014, 0]
    lean = max((max(out_of(over, ch * [1, 0, 1] - [x, 0, d], (0, 1, 0))[1] for x in (-0.030, 0.0, 0.030)) + 0.012 - ch[1]) / d for d in (0.020, 0.040, 0.062))  # they lie on the chest
    plates = []
    for x, y, r in ((-0.012, 0.0040, 8), (0.013, 0.0000, -10)):
        t = np.radians(r)
        q = props.card("tag", 0.034, 0.060, "UpperChest", n=1, thick=0.0026)
        dn = norm(np.array([np.sin(t), lean * np.cos(t), -np.cos(t)]))
        ac = norm(np.cross(dn, [0, 1.0, 0]))
        plates.append(props.move(q, np.stack([ac, dn, np.cross(ac, dn)], -1), (x, y, -0.002)))
    tag = hang(props.merge("tag", *plates), ch, "ChestTag", "UpperChest", ex)
    cord = []
    for m in (-1, 1):
        g = [(0.004 + 0.002 * m, ch[1] + 0.002, ch[2] + 0.004), (0.036 * m, 0.080, 0.5 * (ch[2] + ne[2]) + 0.005), (0.062 * m, 0.035, ne[2] - 0.034), (0.062 * m, -0.020, ne[2] + 0.004), (0.022 * m, -0.055, ne[2] + 0.012)]
        x = taut(over, g, 0.004, 16, 8, 0.008)
        cord.append(props.copy_weights(props.tube("cord", x[::3], 0.0028, 3, "Neck", (0.5, 0.5, 0.5), False), b, only=list(TORSO)))
    cord = props.merge("cord", *cord)
    # ---- what nobody sees
    keep = lambda Q: np.maximum(np.where(Q[:, 2] > J["Hips"][2], ft(Q), -1), np.where(Q[:, 2] < J["Hips"][2] - 0.02, fp(Q), -1)) > -0.040
    lowpoly.hide_under(b, [shirt, legs, boots], dist=0.06, erode=1, keep=lambda Q: keep(Q) | (bw(b, "Neck") > 0.25))
    lowpoly.hide_under(b, [vest], dist=0.06, erode=3, keep=lambda Q: bw(b, "Neck") > 0.25)
    b.hide |= bw(b, "LeftFoot", "LeftToes", "RightFoot", "RightToes") > 0.5
    skin = drop_small(b.without_hidden(), 40)
    lowpoly.hide_under(shirt, [vest], dist=0.06, erode=2)
    under = drop_small(shirt.without_hidden(), 60)
    face = smoothstep(0.02, 0.09, skin.co[:, 1] - hd[1]) * (bw(skin, "Head", "Jaw") > 0.5)
    hands = bw(skin, *["%s%s" % (s_, k) for s_ in ("Left", "Right") for k in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*", "Little*")])
    w_skin = 1.0 + 2.2 * face + 0.7 * hands - 0.35 * bw(skin, "LeftUpperArm", "LeftLowerArm")
    eyes = select(P["eyes"], vmask=P["eyes"].co[:, 0] > 0)
    scale = lambda p_, fc: np.where((fc[:, 2] > hd[2] - 0.06) & (fc[:, 1] > hd[1]), 1.9, np.where((fc[:, 2] > hd[2] - 0.06), 1.35, np.where(fc[:, 0] < -0.2, 1.05, 1.0)))
    one = lambda q: np.ones(len(q.co))
    shoes = drop_small(boots, 600)
    finish2(cid, J, T, [("skin", skin, 2050, [b], 1.0, dict(weight=w_skin, scale=scale, charts=(64, 0.0010), regions=True)), ("pods", pods, 640, [pods_hi], 1.1, {}), ("tee", under, 200, [tee], 0.85, dict(weight=one(under), charts=(70, 0.0030), regions=True)),
                        ("vest", vest_lo, 520, [vest], 0.95, dict(weight=one(vest_lo), charts=(62, 0.0016))), ("pouch", pouch, 180, [vest], 1.0, {}), ("pants", legs, 610, [pants], 0.75, dict(weight=one(legs), charts=(75, 0.0050), regions=True)), ("boots", shoes, 330, [boots], 0.68, dict(weight=one(shoes), charts=(75, 0.0030))),
                        ("web", web, 60, None, 0.85, dict(settle=0.003, on="pants")), ("kit", kit, 100, None, 0.9, {}), ("cord", cord, 80, None, 0.8, {}), ("tag", tag, 12, None, 1.8, {}), ("eyes", eyes, 30, [P["eyes"]], 1.5, {}), ("teeth", P["teeth"], 110, [P["teeth"]], 1.15, {})],
            smart=("teeth", "kit", "web", "tag", "cord", "pods", "pouch"), extra=ex)



def hem_chains(p, z, least=0.25):
    """Vertices along the open edges a horizontal cut has left, each from one end to the other, if longer than `least` metres."""
    t = p.lv[p.tris()]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    n = len(p.co)
    key = set((e[:, 0] * n + e[:, 1]).tolist())
    on = np.abs(p.co[:, 2] - z) < 1e-5
    nx = {int(a): int(b) for a, b in e if on[a] and on[b] and (int(b) * n + int(a)) not in key}
    ends_ = set(nx.values())
    out = []
    for a in [a for a in nx if a not in ends_]:
        c, seen = [a], {a}
        while c[-1] in nx and nx[c[-1]] not in seen:
            c.append(nx[c[-1]])
            seen.add(c[-1])
        if np.linalg.norm(np.diff(p.co[c], axis=0), axis=1).sum() > least:
            out.append(np.array(c))
    return out


def long_coat(jacket, z0, H, J, rows=14):
    """Lengthens a jacket down to the knees: open in front, folds, a slit behind. extra tailL, tailR: how much a point hangs on
    the bones of the tails, tz: 0 at the old hem .. 1 at the new one."""
    from scipy.ndimage import gaussian_filter1d
    p = crowd.cut(jacket, below(z0))
    chains = hem_chains(p, z0)
    al = p.co[np.concatenate(chains)]
    c = np.array([0.0, 0.5 * (al[:, 1].min() + al[:, 1].max())])
    co, tri, W = [p.co], [p.lv[p.tris()]], [p.W]
    ex = {k: [np.zeros(len(p.co))] for k in ("tailL", "tailR", "tz")}
    n0 = len(p.co)
    t = np.linspace(0, 1, rows + 1)[1:]
    for ch in chains:
        top = p.co[ch]
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=1))]
        print("  hem: %d points, %.2f m, ends %s %s" % (len(ch), L[-1], top[0].round(3), top[-1].round(3)))
        tn = gaussian_filter1d(norm(np.gradient(top, axis=0)), 4, axis=0, mode="nearest")
        out = norm(np.stack([tn[:, 1], -tn[:, 0], 0 * L], -1))
        if np.mean(np.sum(out[:, :2] * (top[:, :2] - c), 1)) < 0:
            out = -out
        az = np.arctan2(top[:, 0], top[:, 1] - c[1])  # 0 = front, +- pi = back
        back, side = smoothstep(1.4, 2.8, np.abs(az)), np.abs(np.sin(az))
        flare = 0.040 + 0.030 * side + 0.035 * back
        # the free edges: in front they swing apart, behind there is a slit
        mid = np.sign(top[:, 0].mean())
        open_ = np.zeros(len(L))
        for d, q in ((L, top[0]), (L[-1] - L, top[-1])):
            open_ += smoothstep(0.24, 0.0, d) * (0.085 if q[1] > c[1] else 0.026) * mid
        grid = []
        for k in t:
            fold = 0.017 * k * np.sin(L * 2 * np.pi / 0.145 + 0.8 * np.sin(L * 9) + 0.5 * k + mid) * (0.55 + 0.45 * back)
            q = top + out * (flare * k ** 1.15 + fold)[:, None]
            q[:, 2] = z0 - H * k - 0.012 * np.sin(L * 11 + mid) * k
            q[:, 0] += open_ * k
            grid.append(q)
        m = len(ch)
        ids = np.concatenate([ch[None], n0 + np.arange(rows * m).reshape(rows, m)])
        a, b, d, e = ids[:-1, :-1].ravel(), ids[:-1, 1:].ravel(), ids[1:, 1:].ravel(), ids[1:, :-1].ravel()
        f = np.concatenate([np.stack([a, b, d], -1), np.stack([a, d, e], -1)])
        co.append(np.concatenate(grid))
        C = np.concatenate(co)
        nn = np.cross(C[f[:, 1]] - C[f[:, 0]], C[f[:, 2]] - C[f[:, 0]])
        o = np.tile(np.tile(0.5 * (out[:-1] + out[1:]), (rows, 1)), (2, 1))
        tri.append(f[:, ::-1] if np.sum(nn * o) < 0 else f)
        # ---- weights: the fronts go with the thighs, the back hangs
        k = np.repeat(t, m)
        x, bk = co[-1][:, 0], np.tile(back, rows)
        R = smoothstep(-0.055, 0.055, x)
        leg = smoothstep(-0.10, 0.22, k) * (0.97 - 0.67 * bk)
        tail = smoothstep(0.0, 0.30, k) * (0.03 + 0.64 * bk)
        w = np.tile(p.W[ch], (rows, 1)) * np.maximum(1 - leg - tail, 0)[:, None]
        w[:, HI["LeftUpperLeg"]] += leg * (1 - R)
        w[:, HI["RightUpperLeg"]] += leg * R
        w[:, HI["Hips"]] += tail
        W.append(w / w.sum(1, keepdims=True))
        for n, v in (("tailL", tail * (1 - R)), ("tailR", tail * R), ("tz", k)):
            ex[n].append(v)
        n0 += rows * m
    lv = np.concatenate(tri)
    return mh.Part("coat", np.concatenate(co), np.full(len(lv), 3), lv.ravel(), None, np.concatenate(W), {"color": (0.5, 0.5, 0.5)}, None, {n: np.concatenate(v) for n, v in ex.items()})


def geo_infected_scientist(cid="infected_scientist"):
    """Took his work home with him. Still writing it all down."""
    h = mh.Human(gender=1, age=0.80, muscle=0.35, weight=0.34, height=0.54, proportions=0.5,
                 targets={"head/head-oval": 0.6, "head/head-fat-decr": 0.4, "nose/nose-scale-vert-incr": 0.6, "nose/nose-hump-incr": 0.4, "nose/nose-point-down": 0.4, "chin/chin-width-decr": 0.5, "chin/chin-prominent-decr": 0.4,
                          "forehead/forehead-scale-vert-incr": 0.6, "neck/neck-scale-horiz-decr": 0.4, "ears/*-ear-scale-incr": 0.4, "eyes/*-eye-bag-incr": 0.5})
    common_wear(h)
    h.wear(wardrobe("suits01:toigo_male_suit_tie_and_jacket"), name="suit")
    h.wear(wardrobe("shoes02:mindfront_shoes_oxford_male"), name="shoes")
    h.wear(wardrobe("glasses02:punkduck_glasses_modern_form"), name="specs")
    P, J, T = rest(h)
    b, suit, shoes, specs = P["body"], P["suit"], P["shoes"], P["specs"]
    # ---- the hand that holds the clipboard
    g = anim.finger_pose(per_finger={"Index": (14, 22, 14), "Middle": (16, 24, 16), "Ring": (18, 26, 18), "Little": (22, 28, 20)}, spread=0.6, thumb=(2, 30, 26))
    J.update(crowd.pose_fingers([b], J, T, g, ("Left",)))
    F = CR_("LeftHand")
    fi, pa = F[:, 1], F[:, 2]
    up = -F[:, 0]  # little finger -> index finger
    o = J["LeftHand"] + fi * 0.050 + pa * 0.031 + up * 0.010
    board = props.box("board", (0.235, 0.330, 0.004), 0.0, "LeftHand")
    clip_ = props.move(props.box("board", (0.085, 0.030, 0.014), 0.003, "LeftHand"), None, (0, 0.150, 0.008))
    paper = props.move(props.card("paper", 0.212, 0.290, "LeftHand", n=2, bend=0.006, thick=0.002), None, (0, -0.158, 0.0042))
    Fb = np.stack([fi, up, np.cross(fi, up)], -1)
    s_ = 1 if Fb[:, 2] @ pa > 0 else -1  # its front looks away from the palm
    Fb = np.stack([fi, up, pa], -1) if s_ > 0 else np.stack([-fi, up, np.cross(-fi, up)], -1)
    place = lambda q: props.move(q, Fb, o + fi * 0.085 + up * 0.020)
    board, paper = place(props.merge("board", board, clip_)), place(paper)
    b = lowpoly.subdivide(b, B, 1)
    hd, ne, ub, eye = J["Head"], J["Neck"], J["UpperChest"], J["LeftEye"]
    # ---- what grew on him: a hump that has gone through the coat, more of it in front
    ray = lambda x, z, d: out_of(b, (x, 0.0, z), d)
    eggs = [(ray(x, ub[2] + z, d), r, hh, n) for x, z, d, r, hh, n in ((-0.070, 0.020, (-0.25, -1, 0.25), .080, 1.15, 8), (0.048, 0.060, (0.15, -1, 0.35), .062, 1.2, 8), (-0.020, 0.115, (0.0, -0.8, 0.8), .056, 1.25, 8), (-0.125, 0.080, (-0.4, -0.8, 0.7), .052, 1.25, 8),
                                                                       (0.100, -0.030, (0.3, -1, 0.0), .044, 1.3, 7), (-0.105, -0.105, (-0.3, -1, -0.1), .047, 1.3, 7), (0.010, -0.080, (0.0, -1, 0.0), .038, 1.3, 7), (0.120, 0.070, (0.4, -0.9, 0.5), .032, 1.3, 6), (0.060, -0.140, (0.1, -1, -0.1), .026, 1.3, 6))]
    front = [(ray(x, ub[2] + z, d), r, hh, n) for x, z, d, r, hh, n in ((0.078, -0.060, (0.15, 1, 0.1), .050, 1.2, 8), (0.030, -0.125, (0.0, 1, 0.0), .035, 1.3, 7), (0.118, -0.125, (0.35, 1, 0.0), .031, 1.3, 6), (0.105, 0.010, (0.2, 1, 0.2), .026, 1.3, 6), (0.070, -0.170, (0.1, 1, 0.0), .023, 1.3, 5))]
    more = [((-0.075, -0.010, ne[2] + 0.030), .032, 1.3, 7), ((-0.045, -0.060, ne[2] + 0.055), .026, 1.3, 6), ((-0.060, 0.050, hd[2] - 0.035), .017, 1.2, 5), (eye + [-0.004, 0.03, -0.002], .0215, 0.95, 7), (eye + [-0.030, 0.012, -0.024], .012, 1.0, 5)]
    trunk = eggs + front
    eggs = trunk + more
    sick = np.zeros(len(b.co))
    for c_, r, _, _ in eggs:
        sick = np.maximum(sick, 0.9 * smoothstep(3.0 * r, 1.0 * r, np.linalg.norm(b.co - c_, axis=1)))
    so.lumps(b, sick, 0.006, 30, 9)
    pods, at = so.pods(b, eggs, up=(0, 0, 0.10))
    pods_hi, _ = so.pods(None, eggs, at=at, fine=True)
    b.extra["sick"] = np.clip(sick, 0, 1)
    # ---- the suit: its jacket becomes the coat
    k = comp_ids(suit)
    wide = [np.ptp(suit.co[k == i][:, 0]) for i in range(k.max() + 1)]
    low = [suit.co[k == i][:, 2].min() for i in range(k.max() + 1)]
    ij, it = int(np.argmax(wide)), int(np.argmin(low))
    jacket, trousers = select(suit, vmask=k == ij), select(suit, vmask=k == it)
    small = [i for i in range(k.max() + 1) if i not in (ij, it) and suit.co[k == i][:, 2].max() > 1.4]
    collar = max(small, key=lambda i: np.ptp(suit.co[k == i][:, 0]))
    suit.extra = {"tie": np.isin(k, [i for i in small if i != collar]).astype(float)}
    shirt = select(suit, vmask=np.isin(k, small))
    jacket.extra, trousers.extra = {}, {}
    z0 = J["Hips"][2] - 0.060
    coat = long_coat(jacket, z0, z0 - (J["LeftLowerLeg"][2] - 0.045), J)
    for q in (coat, shirt):  # over the swellings
        n = q.vnormals()
        for p0, _, r in at[:len(trunk)]:
            q.co = q.co + n * (0.50 * r * smoothstep(2.4, 1.0, np.linalg.norm(q.co - p0, axis=1) / r))[:, None]
    coat_hi = coat
    holes = [sphere(p0 + n * (0.018 + 0.2 * r), r * 1.30 + 0.008) for p0, n, r in at[:len(trunk)]]
    fc = union(*holes, sphere(J["RightLowerArm"] + [0.0, -0.05, -0.02], 0.042, (1.1, 1.0, 0.9)))
    coat = tear(coat, fc, seed=53, amp=0.012, flare=0.008)
    shirt = tear(shirt, union(*holes[-len(front):]), seed=57, amp=0.010, flare=0.003)
    ex = {"bones": [], "rigid": {}, "pods": at, "soft": {"CoatLeft": "tailL", "CoatRight": "tailR"}, "locked": ["LeftFingers", "LeftThumb"]}
    yb = coat.co[np.abs(coat.co[:, 2] - z0) < 0.02][:, 1].min()
    for s, m in (("Left", -1), ("Right", 1)):
        ex["bones"].append(("Coat" + s, "Hips", np.array([0.085 * m, yb + 0.03, z0 + 0.02]), np.eye(3)))
    # ---- pens in the breast pocket, a badge
    px = -0.085
    pt_ = lambda x, z: out_of(coat, (x, 0.0, z), (0, 1, 0))
    pens = []
    for i, (x, dz, a) in enumerate(((px - 0.016, 0.000, 3), (px, 0.006, -2), (px + 0.015, -0.004, 5))):
        q = pt_(x, ub[2] - 0.028)
        r = np.radians(a)
        d = np.array([np.sin(r), 0, np.cos(r)])
        pens.append(props.tube("pens", np.array([q - d * 0.030 + [0, 0.004, dz], q + d * 0.030 + [0, 0.005, dz]]), 0.0048, 4, "UpperChest", caps=True))
    pens = props.copy_weights(props.merge("pens", *pens), coat, only=list(TORSO), rigid=True)
    gx, gz = np.linspace(-0.033, 0.033, 5), np.linspace(-0.075, -0.169, 6)
    grid = np.array([[pt_(px + 0.004 + a, ub[2] + z) for a in gx] for z in gz])
    q0 = grid[0].mean(0)
    dn = norm(grid[-1].mean(0) - q0)
    x = grid[:, -1].mean(0) - grid[:, 0].mean(0)
    x = norm(x - x @ dn * dn)
    nb = np.cross(x, dn)
    nb = nb * np.sign(nb[1])
    q0 = q0 + nb * (0.0095 + max(0.0, float(((grid - q0) @ nb).max())))
    x = np.cross(dn, nb)
    badge = props.move(props.card("badge", 0.066, 0.094, "UpperChest", n=1, thick=0.003), np.stack([x, dn, np.cross(x, dn)], -1), q0)
    props.copy_weights(badge, coat, only=list(TORSO), rigid=True)
    # ---- glasses: one lens has been pushed out from behind
    ks = comp_ids(specs)
    lens = [i for i in range(ks.max() + 1) if 0.035 < np.ptp(specs.co[ks == i][:, 0]) < 0.060 and np.ptp(specs.co[ks == i][:, 1]) < 0.03 and np.ptp(specs.co[ks == i][:, 2]) < 0.06]
    print("  glasses:", ks.max() + 1, "pieces,", len(lens), "lenses", [specs.co[ks == i].mean(0).round(3).tolist() for i in lens])
    left = [i for i in lens if specs.co[ks == i][:, 0].mean() < 0]
    glass = select(specs, vmask=np.isin(ks, [i for i in lens if i not in left])) if lens else None
    frame_ = select(specs, vmask=~np.isin(ks, lens))
    for q in (glass, frame_):
        if q is not None:
            q.W[:] = 0
            q.W[:, HI["Head"]] = 1
            q.extra = {}
    # ---- hair: what is left of it stands out at the sides
    sp = b.extra["g_scalp"] > 0.5
    ring = sp & (b.co[:, 2] < eye[2] + 0.055) & (b.co[:, 1] < hd[1] + 0.055)
    P0, N0 = shell_points(b)
    flow = lambda R, N: comb(N, np.stack([0.45 * np.sign(R[:, 0]), np.full(len(R), -0.75), np.full(len(R), -0.30)], -1)) + 0.30 * N
    ring &= b.co[:, 2] > hd[2] - 0.012
    hair = scalp_locks(b, J, 36, 61, flow, lambda R, N: 0.055 + 0.045 * (np.sin(R[:, 2] * 900) * 0.5 + 0.5), lambda R, N: 0.030 + 0.012 * (np.sin(R[:, 1] * 700) * 0.5 + 0.5), (P0, N0), where=ring, name="hair", lift=0.50, gravity=0.55, curl=0.65, gap=0.006, thick=0.20)
    # ---- what nobody sees
    keep = lambda Q: np.where(Q[:, 2] > J["Spine"][2], fc(Q), -1) > -0.045
    lowpoly.hide_under(b, [coat, shirt, trousers, shoes], dist=0.08, erode=1, keep=lambda Q: keep(Q) | (bw(b, "Neck") > 0.25))
    b.hide |= (bw(b, "LeftFoot", "LeftToes", "RightFoot", "RightToes", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg", "Hips") > 0.5)
    skin = drop_small(b.without_hidden(), 40)
    lowpoly.hide_under(shirt, [coat], dist=0.05, erode=2)
    linen = drop_small(shirt.without_hidden(), 40)
    trousers = crowd.cut(trousers, above(z0 + 0.03))
    zh = coat.co[:, 2].min()
    lowpoly.hide_under(trousers, [coat], dist=0.14, erode=2, keep=lambda Q: (Q[:, 2] < zh + 0.15) | ((np.abs(Q[:, 0]) < 0.15) & (Q[:, 1] > 0.0)))
    print("  trousers: %d of %d points hidden" % (trousers.hide.sum(), len(trousers.co)))
    trousers = drop_small(trousers.without_hidden(), 40)
    sole = drop_small(shoes, 200)
    face = smoothstep(0.02, 0.09, skin.co[:, 1] - hd[1]) * (bw(skin, "Head", "Jaw") > 0.5)
    hands = bw(skin, *["%s%s" % (s_, k) for s_ in ("Left", "Right") for k in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*", "Little*")])
    dome = (bw(skin, "Head") > 0.5) * smoothstep(eye[2] + 0.02, eye[2] + 0.06, skin.co[:, 2])
    w_skin = 1.0 + 2.2 * face + 0.7 * hands + 1.3 * dome * (1 - face)
    eyes = select(P["eyes"], vmask=P["eyes"].co[:, 0] > 0)
    scale = lambda p_, fc_: np.where((fc_[:, 2] > hd[2] - 0.06) & (fc_[:, 1] > hd[1]), 1.9, np.where(fc_[:, 2] > hd[2] - 0.06, 1.3, 1.0))
    one = lambda q: np.ones(len(q.co))
    w_coat = 1.0 + 0.9 * smoothstep(0.12, 0.17, coat.co[:, 1]) * (coat.co[:, 2] > ub[2] - 0.2) * (np.abs(coat.co[:, 0]) < 0.14)
    items = [("skin", skin, 1480, [b], 1.0, dict(weight=w_skin, scale=scale, charts=(64, 0.0008), regions=True)), ("pods", pods, 760, [pods_hi], 1.0, {}), ("coat", coat, 1340, [coat_hi], 0.86, dict(weight=w_coat, charts=(66, 0.0030), regions=True)),
             ("shirt", linen, 130, [suit], 1.0, dict(weight=one(linen), charts=(70, 0.0010))), ("pants", trousers, 250, [trousers], 0.60, dict(weight=one(trousers), charts=(75, 0.0050), regions=True)), ("shoes", sole, 220, [shoes], 0.62, dict(weight=one(sole), charts=(75, 0.0020))),
             ("frame", frame_, 150, None, 1.0, dict(weight=one(frame_), charts=(75, 0.0001))), ("hair", hair, 560, None, 0.6, {}), ("board", board, 60, None, 0.8, {}), ("paper", paper, 10, None, 1.15, {}), ("pens", pens, 40, None, 0.9, {}), ("badge", badge, 4, None, 2.0, {}),
             ("eyes", eyes, 30, [P["eyes"]], 1.5, {}), ("teeth", P["teeth"], 110, [P["teeth"]], 1.15, {})]
    if glass is not None:
        items.append(("glass", glass, 16, None, 1.6, dict(weight=one(glass))))
    finish2(cid, J, T, items, smart=("teeth", "pods", "hair", "board", "paper", "pens", "badge", "glass"), extra=ex)



# ================================================================ plastic soldiers
def base_half(side, J, S, t=0.030, a=0.345, b=0.245, n=15):
    """Half of the oval stand he was moulded on, snapped off between his feet. extra top: 1 on the upper face."""
    sg = -1 if side == "Left" else 1
    rng = np.random.default_rng(11)  # both halves show the same break
    yc = 0.080 * S
    x0 = 0.052
    ye = b * np.sqrt(1 - (x0 / a) ** 2)
    edge = np.stack([x0 + 0.013 * rng.uniform(-1, 1, 7) + 0.004 * sg, np.linspace(-ye, ye, 7)], -1)
    edge[0], edge[-1] = (x0, -ye), (x0, ye)
    th = np.linspace(np.arctan2(ye / b, x0 / a), np.arctan2(-ye / b, x0 / a), n)[1:-1]
    rim = np.stack([a * np.cos(th), b * np.sin(th)], -1)
    P = np.concatenate([edge, rim]) * [sg, 1] + [0, yc]
    if sg > 0:  # counter-clockwise from above
        P = P[::-1]
    m = len(P)
    cen = P.mean(0)
    nrm = np.stack([np.roll(P, -1, 0)[:, 1] - np.roll(P, 1, 0)[:, 1], -(np.roll(P, -1, 0)[:, 0] - np.roll(P, 1, 0)[:, 0])], -1)
    nrm = norm(nrm)
    rings_ = [(P - 0.0045 * nrm, t), (P, t - 0.0060), (P + 0.0015 * nrm, 0.0040), (P - 0.004 * nrm, 0.0)]
    co = np.concatenate([np.c_[q, np.full(m, z)] for q, z in rings_] + [[[*cen, t]], [[*cen, 0.0]]])
    f = []
    for k in range(m):
        q = (k + 1) % m
        f.append((4 * m, k, q))
        f.append((4 * m + 1, 3 * m + q, 3 * m + k))
        for r in range(3):
            f.append((r * m + k, (r + 1) * m + k, (r + 1) * m + q, r * m + q))
    p = props.part("stand", co, f, side + "Foot")
    p.extra = {"top": np.r_[np.ones(m), np.zeros(3 * m), 1.0, 0.0]}
    return p


def ironed(p, m, rounds=60):
    """A copy whose marks (m > 0) are smoothed away: what is only a few millimetres deep belongs into the normal map."""
    q = p.copy()
    f = q.lv[q.tris()]
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    k = np.minimum(1.0, 3 * m)[:, None]
    n = np.maximum(np.bincount(e[:, 0], minlength=len(q.co)), 1)[:, None]
    for _ in range(rounds):
        a = np.stack([np.bincount(e[:, 0], q.co[e[:, 1], j], len(q.co)) for j in range(3)], -1) / n
        q.co = q.co + 0.8 * k * (a - q.co)
    return q


def plastic(cid, who, pitch, fwd, out, budget):
    S, T0 = 1.045, 0.030
    d = pickle.load(open(WORK / ("sculpt_plastic_%s.pkl" % who), "rb"))
    b, J, T, src = d["skin"], d["J"], d["T"], d["src"]
    b.name = "skin"
    b.hide = np.zeros(len(b.co), bool)
    # ---- how he hangs on his bones: as the man did, but every joint is a stiff hinge
    a = [src[k] for k in ("body", "shirt", "pants", "boots", "helmet")]
    props.copy_weights(b, a, k=6)
    W = b.W ** 1.7
    W[:, HI["Head"]] += W[:, HI["Jaw"]] + W[:, HI["LeftEye"]] + W[:, HI["RightEye"]]
    W[:, [HI["Jaw"], HI["LeftEye"], HI["RightEye"]]] = 0
    for s in ("Left", "Right"):
        W[:, HI[s + "Foot"]] += W[:, HI[s + "Toes"]]
        W[:, HI[s + "Toes"]] = 0
        sole = smoothstep(0.17, 0.11, b.co[:, 2]) * (np.sign(b.co[:, 0]) == (-1 if s == "Left" else 1))
        W = W * (1 - sole)[:, None]
        W[:, HI[s + "Foot"]] += sole
    x, y, z = b.co.T
    g = b.extra["gear"]

    def stick(m, **w):
        nonlocal W
        W = W * (1 - m)[:, None]
        for k, v in w.items():
            W[:, HI[k]] += m * v
    stick(np.maximum(b.extra["helmet"], smoothstep(1.545, 1.565, z) * (np.abs(x) < 0.14)), Head=1.0)
    stick(smoothstep(-0.086, -0.100, y) * smoothstep(1.050, 1.062, z) * smoothstep(0.19, 0.17, np.abs(x)) * smoothstep(1.62, 1.60, z), UpperChest=0.6, Chest=0.4)
    stick(g * smoothstep(1.066, 1.056, z) * smoothstep(0.84, 0.86, z) * smoothstep(0.30, 0.26, np.abs(x)), Hips=1.0)
    b.W = W / W.sum(1, keepdims=True)
    # ---- up on the stand
    up = lambda q: q * S + [0, 0, T0]
    b.co = up(b.co)
    for k in J:
        J[k] = up(np.asarray(J[k], float)) if k != "Root" else np.asarray(J[k], float) * 0
    for k in T:
        T[k] = up(np.asarray(T[k], float))
    R, o = crowd.grip_frame(J, "Right", fwd, out, 0.0, pitch)
    gun = props.move(d["gun"], R, o)
    gun.name = "gun"
    gun.W = np.zeros((len(gun.co), len(HI)))
    gun.W[:, HI["RightHand"]] = 1
    gun.hide = np.zeros(len(gun.co), bool)
    stand = props.merge("stand", *[base_half(s, J, S, T0) for s in ("Left", "Right")])
    hd = J["Head"][2]
    fc = smoothstep(0.05, 0.11, b.co[:, 1] - J["Head"][1]) * smoothstep(hd - 0.09, hd - 0.06, b.co[:, 2]) * (b.co[:, 2] < hd + 0.09) * (np.abs(b.co[:, 0]) < 0.10)

    def weigh(q):
        f_ = smoothstep(0.05, 0.11, q.co[:, 1] - J["Head"][1]) * smoothstep(hd - 0.09, hd - 0.06, q.co[:, 2]) * (q.co[:, 2] < hd + 0.09) * (np.abs(q.co[:, 0]) < 0.10)
        hand = bw(q, *["%s%s" % (s_, k) for s_ in ("Left", "Right") for k in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*", "Little*")])
        return 1.0 + 2.6 * f_ + 0.7 * hand + 0.5 * q.extra["gear"] + 1.4 * q.extra["helmet"]
    scale = lambda p_, c: np.where((c[:, 2] > hd - 0.08) & (c[:, 1] > J["Head"][1] + 0.03) & (c[:, 2] < hd + 0.09), 1.55, np.where(c[:, 2] > hd - 0.05, 1.12, 1.0))
    ex = {"bones": [("Weapon", "RightHand", o, R)], "rigid": {"gun": "Weapon"}, "locked": ["RightFingers", "RightThumb", "LeftFingers", "LeftThumb"], "tip": np.asarray(d["tip"]), "tip_dir": np.asarray(d["aim"])}
    b0, gun0 = (ironed(q, smoothstep(0.02, 0.10, q.extra["bite"])) for q in (b, gun))
    finish2(cid, J, T, [("skin", b0, budget, [b], 1.0, dict(neat=True, weight=weigh, charts=(62, 0.0009), regions=True, scale=scale)),
                        ("gun", gun0, 480, [gun], 1.0, dict(weight=np.ones(len(gun.co)), charts=(66, 0.0004), groups=lambda c: np.digitize((c - o) @ R[:, 1], (-0.02, 0.42)))), ("stand", stand, 260, None, 0.75, {})],
            smart=("stand",), extra=ex, ao_dist=0.30)


def geo_plastic_soldier_rifle(cid="plastic_soldier_rifle"):
    """Bag of a hundred, one pound fifty. Somebody had a magnifying glass."""
    plastic(cid, "rifle", 24, 0.082, 0.025, 4260)


def geo_plastic_soldier_bazooka(cid="plastic_soldier_bazooka"):
    """The one with the good weapon was always the first to be lost under the sofa."""
    plastic(cid, "bazooka", 12, 0.082, 0.026, 4260)


def taut(b, pts, gap, n, rounds, most=None):
    """A band pulled tight along a few guide points: it spans hollows and stays `gap` outside the body (and at most `most`)."""
    from scipy.spatial import cKDTree
    pts = np.asarray(pts, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    x = np.stack([np.interp(np.linspace(0, L[-1], n), L, pts[:, k]) for k in range(3)], -1)
    tree, vn = cKDTree(b.co), b.vnormals()

    def out(x):
        for _ in range(4):
            k = tree.query(x, k=8)[1]
            nn = norm(vn[k].mean(1))
            h = np.sum((x - b.co[k].mean(1)) * nn, 1)
            x = x + nn * (np.maximum(gap - h, 0) - (np.maximum(h - most, 0) if most else 0))[:, None]
        return x
    x = out(x)
    for _ in range(rounds):
        x[1:-1] += 0.5 * (0.5 * (x[:-2] + x[2:]) - x[1:-1])
        x = out(x)
    return x


def ribbon(name, pts, width, body, n=9, sym=False):
    """Flat band along points that lie on the body; the other edge follows the surface too. sym: ends in the middle of the back."""
    from scipy.interpolate import CubicSpline
    pts = np.asarray(pts, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    c = CubicSpline(L, pts)(np.linspace(0, L[-1], n))
    from scipy.spatial import cKDTree
    k = cKDTree(body.co).query(c, k=30)[1]
    nn = norm(body.vnormals()[k].mean(1))
    if sym:
        nn = np.concatenate([nn, nn[::-1][1:] * [-1, 1, 1]])
    from scipy.ndimage import gaussian_filter1d
    nn = norm(gaussian_filter1d(nn, 1.2, axis=0, mode="nearest"))[:n]
    t = norm(np.gradient(c, axis=0))
    s = norm(np.cross(t, nn))
    g = props.grid(name, np.array([c - s * width / 2, c + s * width / 2]), False, "UpperChest", (0.03, 0.05, 0.10))
    if np.mean(np.sum(g.vnormals() * np.concatenate([nn, nn]), -1)) < 0:
        g = props.flip(g)
    return g


def CR_(n):
    return anim.CR[HI[n]]


def rename(p, name):
    q = p.copy()
    q.name = name
    return q


def low_eyes(d, rings=3, n=12):
    from alien_sculpt import almond
    ps = [almond(d["eyes"][s][0], d["eyes"][s][1], *d["dims"], rings=rings, n=n) for s in ("Left", "Right")]
    return cr.rigid(props.merge("eyes", *ps), "Head")


if __name__ == "__main__":
    mh.init()
    for i in sys.argv[sys.argv.index("--") + 1:]:
        t = time.time()
        print("==", i)
        globals()["geo_" + i]()
        print(i, "geometry done in %.1fs" % (time.time() - t), flush=True)
