"""Geometry of the horde characters. Blender: bash run_blender.sh crowd_geo.py shambler_a [...]"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import anim, crowd, lowpoly, mh, props, skel  # noqa
from lib import noise as nz
from lib.crowd import above, below, bw, comp_ids, drop_small, select, solid_hair, sphere, tear, union

SYS = pack("makehuman_system_assets")
B = skel.HERO_NAMES
HI = skel.HERO_IDX
TORSO = ("Hips", "Spine", "Chest", "UpperChest", "LeftShoulder", "RightShoulder", "Neck")
GRIP = anim.finger_pose(per_finger={"Index": (52, 74, 40), "Middle": (60, 80, 42), "Ring": (64, 80, 42), "Little": (66, 76, 40)}, spread=0.3, thumb=(16, 28, 30))
CUP = anim.finger_pose(per_finger={"Index": (30, 48, 30), "Middle": (34, 52, 30), "Ring": (38, 52, 30), "Little": (40, 50, 30)}, spread=0.5, thumb=(-4, 14, 18))


def wardrobe(name, kind="clothes"):
    p, a = name.split(":")
    d = pack(p) / kind / a
    if not d.exists():
        d = next(q for q in pack(p).glob("*/" + a))
    return next(iter(sorted(d.glob("*.mhclo"))))


def common_wear(h, eyes=True, teeth="teeth_shape04"):
    if eyes:
        h.wear(SYS / "eyes/low-poly/low-poly.mhclo", "Eyes", "eyes")
    if teeth:
        h.wear(SYS / ("teeth/%s/%s.mhclo" % (teeth, teeth)), "Teeth", "teeth")


def rest(h):
    P, J, T = h.parts()
    J, T, R = mh.to_canonical_rest(P, J, T)
    P["body"].hide[:] = False
    return P, J, T


def face_importance(b, J):
    f = smoothstep(0.02, 0.10, b.co[:, 1] - J["Head"][1]) * (bw(b, "Head", "Jaw") > 0.5)
    return 0.25 + 0.35 * f


def torso_only(*ps):
    out = []
    for p in ps:
        m = bw(p, *TORSO) > 0.55
        out.append(select(p, vmask=m))
    return out


def scalp_locks(b, J, n, seed, flow, length, width, collide, where=None, name="locks", **kw):
    """Hair locks rooted on the scalp (or where a mask says)."""
    m = (b.extra["g_scalp"] > 0.5) if where is None else where
    ix = np.nonzero(m)[0]
    vn = b.vnormals()
    pick = ix[props.spread_points(b.co[ix], n, seed)]
    R, N = b.co[pick], vn[pick]
    g = lambda v: v(R, N) if callable(v) else v
    q = props.locks(name, R, N, g(flow), g(length), g(width), collide, b.W[pick], seed, **kw)
    q.W[:] = 0
    q.W[:, HI["Head"]] = 1
    return q


def comb(N, d):
    """Direction d laid flat onto the surface with normals N."""
    d = np.broadcast_to(np.asarray(d, float), N.shape)
    return norm(d - np.sum(d * N, -1, keepdims=True) * N)


def shell_points(*ps):
    """Points and normals that hair must stay outside of."""
    return np.concatenate([p.co for p in ps]), np.concatenate([p.vnormals() for p in ps])


def finish(cid, J, T, items, head_scale=1.75, extra=None, ao_dist=0.35, smart=()):
    """items: (name, shape part, triangle budget, [parts that carry the texture], uv scale)."""
    low, high, sc = [], {}, {}
    for name, shape, budget, hi, s in items:
        imp = face_importance(shape, J) if name == "skin" else None
        p = lowpoly.decimate(shape, budget, B, imp)
        p.name = name
        fc = p.fcenters()
        k = np.ones(len(p.lt))
        if name == "skin":
            k = np.where(bw(p, "Head", "Jaw")[p.lv[p.ls]] > 0.5, head_scale, 1.0)
        p.face_scale = k * np.where(fc[:, 2] < 0.03, 0.6, 1.0)
        low.append(p)
        if hi:
            high[name] = hi
        sc[name] = s
    total = sum(p.ntris() for p in low)
    print("  budget:", " ".join("%s %d" % (p.name, p.ntris()) for p in low), "=", total)
    assert total <= 5000, "%s is over the triangle budget" % cid
    crowd.finish_geometry(cid, low, high, J, T, sc, smart=smart, ao_dist=ao_dist, extra=extra)


def holding(P, J, T, side, pose, bone, parts, pitch=20.0, fwd=0.078, out=0.030, up=0.0):
    """Closes a hand and puts a prop into it. parts: {name: Part in prop space}. Returns the extra bone."""
    Jn = crowd.pose_fingers([P[k] for k in P if k in ("body", "gloves")], J, T, pose, (side,))
    J.update(Jn)
    R, o = crowd.grip_frame(J, side, fwd, out, up, pitch)
    for k, p in parts.items():
        P[k] = props.move(p, R, o)
        P[k].name = k
    return (bone, side + "Hand", o, R)


def set_down(P, J, scale=1.0):
    """Scales everything and stands it on the floor."""
    z = min(p.co[:, 2].min() for p in P.values())
    for p in P.values():
        p.co = (p.co - [0, 0, z]) * scale
    for n in J:
        J[n] = (J[n] - [0, 0, z]) * scale if n != "Root" else J[n] * 0


# ================================================================ shamblers
def geo_shambler_a(cid="shambler_a"):
    h = mh.Human(gender=1, age=0.68, muscle=0.42, weight=0.30, height=0.52, proportions=0.55,
                 targets={"head/head-fat-decr": 0.7, "cheek/*-cheek-inner-decr": 0.5, "cheek/*-cheek-bones-incr": 0.5, "eyes/*-eye-bag-incr": 0.6,
                          "nose/nose-hump-incr": 0.5, "nose/nose-scale-vert-incr": 0.3, "chin/chin-jaw-drop-incr": 0.35, "mouth/mouth-scale-horiz-incr": 0.35,
                          "eyes/*-eye-push2-in": 0.6, "forehead/forehead-temple-decr": 0.6, "neck/neck-scale-horiz-decr": 0.3})
    common_wear(h)
    h.wear(wardrobe("shirts02:elvs_male_shirt_untucked_bd1"), name="shirt")
    h.wear(wardrobe("pants02:mindfront_male_trousers_1"), name="jeans")
    h.wear(SYS / "clothes/shoes02/shoes02.mhclo", name="shoes")
    h.wear(SYS / "hair/short02/short02.mhclo", "Hair", "hair")
    P, J, T = rest(h)
    b, shirt, jeans, shoes = P["body"], P["shirt"], P["jeans"], P["shoes"]
    el = J["RightLowerArm"]
    arm = norm(J["RightLowerArm"] - J["RightUpperArm"])
    f1 = union(lambda Q: np.where(Q[:, 0] > 0.12, (Q - (el - arm * 0.05)) @ arm, -1.0), sphere((-0.085, 0.10, J["Spine"][2] + 0.075), 0.085, (0.8, 1.2, 1.3)),
               sphere((-0.17, 0.0, J["LeftUpperArm"][2] + 0.05), 0.07, (1.1, 1, 0.8)), sphere((0.11, -0.13, J["Chest"][2]), 0.07, (0.7, 1, 1.9)),
               below(J["Hips"][2] - 0.085))
    shirt_hi = tear(drop_small(shirt, 300), f1, seed=3, amp=0.02)
    f2 = union(sphere(J["LeftLowerLeg"] + [0, 0.05, 0.0], 0.062, (1.1, 1.3, 0.75)), sphere(J["RightLowerLeg"] + [0.0, 0.02, -0.21], 0.05, (1.0, 1.6, 1.0)))
    jeans_hi = tear(jeans, f2, seed=9, amp=0.014)
    shoe = select(shoes, vmask=shoes.co[:, 0] > 0)
    hd = J["Head"]
    bald = union(sphere(hd + [0.055, -0.03, 0.135], 0.036, (1, 1.3, 1)), sphere(hd + [-0.02, -0.10, 0.10], 0.030, (1.2, 1, 1.4)))
    hair = tear(solid_hair(P["hair"], 0.4), bald, seed=31, amp=0.016, freq=45, flare=0.002)
    fringe = b.extra["g_scalp"] > 0.5
    loose = scalp_locks(b, J, 16, 5, lambda R, N: comb(N, np.stack([0.5 * np.sign(R[:, 0] + 0.02), np.where(R[:, 1] > hd[1] + 0.03, 0.9, -0.3), np.full(len(R), -0.6)], -1)),
                        lambda R, N: 0.055 + 0.030 * (np.arange(len(R)) * 0.618 % 1), 0.017, shell_points(b, shirt, hair), where=fringe & (b.co[:, 2] < hd[2] + 0.165), lift=0.0,
                        gravity=0.7, curl=0.35, gap=0.0035, rings=3, sink=-0.006, thick=0.35)
    keep = lambda Q: (np.maximum(np.where(Q[:, 2] > J["Hips"][2] - 0.05, f1(Q), -1), f2(Q)) > -0.035)
    lowpoly.hide_under(b, [shirt_hi, jeans_hi, shoe], dist=0.06, erode=1, keep=keep)
    b.hide |= (bw(b, "RightFoot", "RightToes") > 0.5) & (b.co[:, 2] < 0.10)
    skin = drop_small(b.without_hidden(), 8)
    finish(cid, J, T, [("skin", skin, 2060, [b], 1.0), ("shirt", shirt_hi, 1020, [shirt], 0.85), ("jeans", jeans_hi, 1000, [jeans], 0.8), ("shoes", shoe, 160, [shoes], 0.75),
                       ("hair", hair, 300, [P["hair"]], 0.8), ("locks", loose, 240, None, 0.7),
                       ("eyes", P["eyes"], 72, [P["eyes"]], 1.6), ("teeth", P["teeth"], 130, [P["teeth"]], 1.2)], smart=("teeth",))


def geo_shambler_b(cid="shambler_b"):
    h = mh.Human(gender=0, age=0.55, muscle=0.38, weight=0.36, height=0.45, proportions=0.6, cup=0.45,
                 targets={"head/head-fat-decr": 0.6, "cheek/*-cheek-inner-decr": 0.6, "eyes/*-eye-bag-incr": 0.7, "eyes/*-eye-push2-in": 0.6, "chin/chin-jaw-drop-incr": 0.4,
                          "mouth/mouth-scale-horiz-incr": 0.4, "nose/nose-scale-vert-incr": 0.25, "neck/neck-scale-horiz-decr": 0.4})
    common_wear(h)
    h.wear(wardrobe("dress01:wdg_mycenaean_tunic"), name="dress")
    h.wear(wardrobe("shoes02:dressupdoc_maryjane1"), name="shoes")
    P, J, T = rest(h)
    b, dress, shoes = P["body"], P["dress"], P["shoes"]
    f = union(sphere((0.16, 0.0, J["RightUpperArm"][2] + 0.02), 0.085, (1.0, 1.2, 0.9)), sphere((0.09, 0.14, J["Hips"][2] - 0.23), 0.10, (0.6, 1.0, 2.0)),
              lambda Q: (J["LeftLowerLeg"][2] + 0.06 + 0.10 * np.sin(Q[:, 0] * 11 + 1.0) * (Q[:, 1] > -0.2) + 0.05 * np.sin(Q[:, 0] * 31)) - Q[:, 2])
    dress_hi = tear(dress, f, seed=5, amp=0.022, levels=2)
    shoe = select(shoes, vmask=shoes.co[:, 0] < 0)
    lowpoly.hide_under(b, [dress_hi, shoe], dist=0.09, erode=1,
                       keep=lambda Q: ((f(Q) > -0.035) & (Q[:, 2] > 0.2)) | ((Q[:, 2] > 0.2) & (Q[:, 2] < J["LeftLowerLeg"][2] + 0.27)))
    b.hide |= (bw(b, "LeftFoot", "LeftToes") > 0.5) & (b.co[:, 2] < 0.05)
    # greasy hair in rat's tails, parted in the middle, some of it across the face
    hd = J["Head"]
    front = (b.extra["g_scalp"] > 0.5) & (b.co[:, 1] > hd[1] + 0.02)
    col = shell_points(b, dress)
    frac = lambda R: np.arange(len(R)) * 0.618 % 1
    l1 = scalp_locks(b, J, 12, 3, lambda R, N: comb(N, np.stack([np.where(R[:, 0] < 0.03, -0.30, 0.55), np.full(len(R), 0.5), np.full(len(R), -0.8)], -1)),
                     lambda R, N: 0.17 + 0.17 * frac(R), lambda R, N: 0.011 + 0.009 * frac(R[::-1]), col, where=front, lift=0.05, gravity=2.4, curl=0.16, gap=0.006, rings=4, thick=0.3, sink=-0.008)
    sp = b.extra["g_scalp"] > 0.5
    part_ = lambda R, N: comb(N, np.stack([np.sign(R[:, 0] - 0.012) * (0.55 + 0.5 * smoothstep(0.0, 0.08, R[:, 1] - hd[1])), np.full(len(R), -0.55), np.full(len(R), -0.45)], -1))
    top = sp & (b.co[:, 2] > hd[2] + 0.085)
    l2 = scalp_locks(b, J, 22, 4, part_, lambda R, N: 0.36 + 0.12 * frac(R), lambda R, N: 0.046 + 0.016 * frac(R[::-1]), col, where=top, lift=0.03, gravity=1.9, curl=0.15, gap=0.013,
                     rings=4, thick=0.32, sink=0.002)
    l3 = scalp_locks(b, J, 9, 8, part_, lambda R, N: 0.24 + 0.12 * frac(R), lambda R, N: 0.040 + 0.012 * frac(R), col, where=sp & ~top, lift=0.03, gravity=2.2, curl=0.15, gap=0.009,
                     rings=3, thick=0.32, sink=0.002)
    l2 = props.merge("locks", l2, l3)
    loose = props.merge("locks", l1, l2)
    skin = drop_small(b.without_hidden(), 8)
    finish(cid, J, T, [("skin", skin, 2350, [b], 1.0), ("dress", dress_hi, 1000, [dress], 0.9), ("shoes", shoe, 110, [shoes], 0.7), ("locks", loose, 900, None, 0.7),
                       ("eyes", P["eyes"], 72, [P["eyes"]], 1.6), ("teeth", P["teeth"], 130, [P["teeth"]], 1.2)], smart=("teeth",))


def geo_shambler_c(cid="shambler_c"):
    h = mh.Human(gender=1, age=0.82, muscle=0.5, weight=0.80, height=0.50, proportions=0.35,
                 targets={"stomach/stomach-pregnant-incr": 0.45, "neck/neck-double-incr": 0.8, "eyes/*-eye-bag-incr": 0.8, "nose/nose-volume-incr": 0.6, "nose/nose-scale-horiz-incr": 0.5,
                          "head/head-square": 0.5, "ears/*-ear-scale-incr": 0.5, "eyes/*-eye-push2-in": 0.4, "chin/chin-width-incr": 0.4})
    common_wear(h)
    h.wear(wardrobe("makehuman_system_assets:male_worksuit01"), name="overalls")
    h.wear(wardrobe("shoes03:mindfront_shoes_biker_boots_male"), name="boots")
    P, J, T = rest(h)
    b, suit, boots = P["body"], P["overalls"], P["boots"]
    # the left arm ends halfway down the forearm
    ax = norm(J["LeftHand"] - J["LeftLowerArm"])
    cut = J["LeftLowerArm"] * 0.42 + J["LeftHand"] * 0.58
    lim = lambda Q: np.where(Q[:, 0] < -0.22, (Q - cut) @ ax, -1.0)
    body_cut = tear(b, lim, seed=4, amp=0.016, freq=40, flare=0.0)
    near = b.co[(np.abs(lim(b.co)) < 0.02) & (b.co[:, 0] < -0.22)]
    c = near.mean(0)
    r = np.median(np.linalg.norm((near - c) - ((near - c) @ ax)[:, None] * ax, axis=1))
    F = frame(ax, [0, 1, 0])
    a = np.arange(10) / 10 * 2 * np.pi
    ring = lambda s, off: c + ax * off + r * s * (np.cos(a)[:, None] * F[:, 0] - np.sin(a)[:, None] * F[:, 2])
    stump = props.grid("stump", np.array([ring(0.97, -0.030), ring(0.90, -0.004), ring(0.60, -0.012)]), True, "LeftLowerArm", cap1=True)
    bones = [props.tube("stump", np.array([c + F[:, 0] * o - ax * 0.02, c + F[:, 0] * o + ax * 0.012, c + F[:, 0] * o + ax * L]), [0.0085, 0.0080, 0.0050], 6, "LeftLowerArm")
             for o, L in ((0.016, 0.040), (-0.016, 0.028))]
    if np.mean(np.sum((stump.fcenters() - (c - ax * 0.05)) * stump.vnormals()[stump.lv[stump.ls]], -1)) < 0:
        stump = props.flip(stump)
    for i in range(2):
        q = bones[i]
        if np.mean(np.sum((q.fcenters() - q.co.mean(0)) * q.vnormals()[q.lv[q.ls]], -1)) < 0:
            bones[i] = props.flip(q)
    stump = props.merge("stump", stump, *bones)
    comp = comp_ids(suit)
    big = np.argsort(-np.bincount(comp))[:2]
    z = [suit.co[comp == k][:, 2].min() for k in big]
    tee, dung = select(suit, vmask=comp == big[int(np.argmax(z))]), select(suit, vmask=comp == big[int(np.argmin(z))])
    ft = union(sphere((0.12, 0.05, J["RightUpperArm"][2] + 0.045), 0.075, (1.2, 1.0, 0.8)), sphere((-0.10, 0.14, J["UpperChest"][2] + 0.03), 0.05, (1.2, 1, 0.8)))
    tee_hi = tear(drop_small(tee, 60), ft, seed=6, amp=0.016)
    fd = union(sphere(J["RightLowerLeg"] + [0, 0.07, 0.0], 0.06, (1.1, 1.2, 0.9)), sphere(J["LeftUpperLeg"] + [-0.05, -0.05, -0.2], 0.06, (1.2, 1.5, 1.2)))
    dung_hi = tear(drop_small(dung, 200), fd, seed=7, amp=0.014)
    boots = crowd.cut(boots, above(dung_hi.co[:, 2].min() + 0.045))
    lowpoly.hide_under(body_cut, [tee_hi, dung_hi, boots], dist=0.07, erode=1, keep=lambda Q: np.maximum(ft(Q), fd(Q)) > -0.035)
    body_cut.hide |= (bw(body_cut, "LeftFoot", "LeftToes", "RightFoot", "RightToes") > 0.5)
    skin = drop_small(body_cut.without_hidden(), 8)
    finish(cid, J, T, [("skin", skin, 1950, [b], 1.0), ("tee", tee_hi, 560, [suit], 0.8), ("overalls", dung_hi, 1300, [suit], 0.85), ("boots", boots, 420, [boots], 0.7),
                       ("stump", stump, 120, [stump], 1.2), ("eyes", P["eyes"], 72, [P["eyes"]], 1.6), ("teeth", P["teeth"], 120, [P["teeth"]], 1.2)], smart=("teeth", "stump"))


# ================================================================ sprinter, bloater
def geo_sprinter(cid="sprinter"):
    h = mh.Human(gender=1, age=0.42, muscle=0.88, weight=0.16, height=0.55, proportions=0.75,
                 targets={"head/head-fat-decr": 1.0, "cheek/*-cheek-inner-decr": 0.9, "cheek/*-cheek-bones-incr": 0.6, "chin/chin-jaw-drop-incr": 0.9, "mouth/mouth-scale-horiz-incr": 0.8,
                          "eyes/*-eye-scale-incr": 0.5, "eyes/*-eye-push2-in": 0.5, "nose/nose-scale-depth-decr": 0.7, "nose/nose-volume-decr": 0.5, "stomach/stomach-tone-incr": 1.0,
                          "torso/torso-vshape-incr": 0.5, "neck/neck-scale-horiz-decr": 0.3, "hands/*-hand-fingers-length-incr": 0.6})
    common_wear(h, teeth="teeth_shape02")
    h.wear(wardrobe("pants02:mindfront_male_trousers_2"), name="pants")
    P, J, T = rest(h)
    b, pants = P["body"], P["pants"]
    zl, zr = J["LeftLowerLeg"][2], J["RightLowerLeg"][2]
    f = lambda Q: np.where(Q[:, 0] < 0, zl - 0.10 - Q[:, 2], zr + 0.11 - Q[:, 2]) + 0.02 * np.sin(Q[:, 0] * 60) + 0.02 * np.sin(Q[:, 1] * 47)
    g = sphere((-0.17, 0.06, J["LeftUpperLeg"][2] - 0.18), 0.085, (0.9, 1.3, 1.9))
    pants_hi = tear(pants, union(f, g), seed=8, amp=0.03, flare=0.010)
    lowpoly.hide_under(b, [pants_hi], dist=0.06, erode=1, keep=lambda Q: (union(f, g)(Q) > -0.045))
    skin = drop_small(b.without_hidden(), 8)
    finish(cid, J, T, [("skin", skin, 3850, [b], 1.0), ("pants", pants_hi, 780, [pants], 0.75), ("eyes", P["eyes"], 72, [P["eyes"]], 1.6), ("teeth", P["teeth"], 220, [P["teeth"]], 1.4)],
           head_scale=1.7, smart=("teeth",))


def geo_bloater(cid="bloater"):
    h = mh.Human(gender=1, age=0.62, muscle=0.3, weight=1.0, height=0.55, proportions=0.2,
                 targets={"stomach/stomach-pregnant-incr": 1.0, "neck/neck-double-incr": 1.0, "head/head-fat-incr": 1.0, "head/head-round": 0.6, "cheek/*-cheek-volume-incr": 1.0,
                          "torso/measure-waist-circ-incr": 1.0, "torso/measure-hips-circ-incr": 1.0, "eyes/*-eye-bag-incr": 1.0, "nose/nose-volume-incr": 0.6, "chin/chin-jaw-drop-incr": 0.5,
                          "hip/hip-scale-depth-incr": 0.5, "torso/torso-scale-depth-incr": 0.5})
    common_wear(h)
    h.wear(wardrobe("shirts03:elvs_male_tankshirt1"), name="vest")
    h.wear(wardrobe("pants01:toigo_wool_pants"), name="pants")
    P, J, T = rest(h)
    b = P["body"]
    zb = 0.5 * (J["Spine"][2] + J["Hips"][2])

    def swell(Q, p):
        Q = Q.copy()
        t = bw(p, "Hips", "Spine", "Chest") + 0.7 * bw(p, "UpperChest") + 0.30 * bw(p, "LeftUpperLeg", "RightUpperLeg")
        off = 0.0 if p.name == "body" else 0.009
        e = np.array([0, 0.055, zb + 0.035])
        d = Q - e
        rad = np.stack([np.full(len(Q), 0.335), np.where(d[:, 1] > 0, 0.345, 0.225), np.where(d[:, 2] > 0, 0.33, 0.275)], -1) + off
        r = np.linalg.norm(d / rad, axis=1)
        k = 0.10
        h = np.clip(0.5 + 0.5 * (r - 1) / k, 0, 1)
        rn = r * h + 1 * (1 - h) + k * h * (1 - h)  # smooth maximum of the body and the sack
        Q = Q + d * ((rn / np.maximum(r, 1e-3) - 1) * t)[:, None]
        d = Q - e
        front = smoothstep(0.02, 0.30, d[:, 1])
        Q[:, 2] -= t * front * (0.085 * np.exp(-((d[:, 2] + 0.12) / 0.17) ** 2))  # it hangs
        Q[:, 1] += t * front * 0.02 * np.exp(-((d[:, 2] + 0.16) / 0.12) ** 2)
        for s in ("Left", "Right"):  # swollen limbs
            for a, j, g in ((s + "UpperArm", s + "LowerArm", 0.018), (s + "LowerArm", s + "Hand", 0.013), (s + "UpperLeg", s + "LowerLeg", 0.022), (s + "LowerLeg", s + "Foot", 0.014)):
                ax = norm(J[j] - J[a])
                v = Q - J[a]
                Q = Q + norm(v - (v @ ax)[:, None] * ax) * (g * p.W[:, HI[a]])[:, None]
        return Q
    crowd.deform([P["body"], P["vest"], P["pants"]], J, T, swell)
    b0 = b.copy()
    b = lowpoly.subdivide(b, B, 1)
    # boils: big ones are real geometry
    rng = np.random.default_rng(7)
    n = b.vnormals()
    tor = (bw(b, "Hips", "Spine", "Chest", "UpperChest", "LeftShoulder", "RightShoulder", "LeftUpperArm", "RightUpperArm", "Neck") > 0.7) & (b.co[:, 2] > zb - 0.18)
    cand = np.nonzero(tor)[0]
    boils = []
    for _ in range(4000):
        i = rng.choice(cand)
        r = rng.uniform(0.016, 0.040)
        if all(np.linalg.norm(b.co[i] - q) > (r + s) * 1.05 for q, s in boils):
            boils.append((b.co[i].copy(), r))
        if len(boils) >= 26:
            break
    d = np.zeros(len(b.co))
    for q, r in boils:
        x = np.linalg.norm(b.co - q, axis=1) / r
        d = np.maximum(d, r * 0.62 * np.sqrt(np.clip(1 - x * x, 0, 1)))
    b.co = b.co + n * d[:, None]
    b.extra["boil"] = np.clip(d / 0.012, 0, 1)
    vest = P["vest"]
    fv = union(lambda Q: (zb + 0.075 + 0.10 * np.cos(Q[:, 0] * 7) * 0 + 0.55 * np.abs(Q[:, 0]) ** 1.4 * 0 + 0.03 * np.sin(Q[:, 0] * 23)) - Q[:, 2], sphere((-0.12, 0.20, J["Chest"][2] + 0.03), 0.09, (1.0, 1.4, 1.2)),
               sphere((0.17, 0.05, J["UpperChest"][2] - 0.05), 0.07, (1, 1.2, 1.4)))
    vest_hi = tear(vest, fv, seed=12, amp=0.024, flare=0.008)
    pants = P["pants"]
    fp = union(lambda Q: J["RightLowerLeg"][2] - 0.07 - Q[:, 2] + np.where(Q[:, 0] < 0, -0.12, 0.0) + 0.02 * np.sin(Q[:, 1] * 50), sphere((0.20, 0.02, J["RightUpperLeg"][2] - 0.10), 0.09, (0.8, 1.3, 1.6)),
               lambda Q: Q[:, 2] - (zb - 0.075 - 0.10 * smoothstep(0.02, 0.2, Q[:, 1])))
    pants_hi = tear(pants, fp, seed=13, amp=0.020, flare=0.006)
    lowpoly.hide_under(b, [vest_hi, pants_hi], dist=0.05, erode=2, keep=lambda Q: (np.where(Q[:, 2] > zb, fv(Q), fp(Q)) > -0.035))
    skin = drop_small(b.without_hidden(), 30)
    finish(cid, J, T, [("skin", skin, 3700, [b], 1.0), ("vest", vest_hi, 420, [vest], 0.8), ("pants", pants_hi, 620, [pants], 0.75), ("eyes", P["eyes"], 60, [P["eyes"]], 1.5),
                       ("teeth", P["teeth"], 110, [P["teeth"]], 1.2)], head_scale=1.35, smart=("teeth",), extra={"boils": boils}, ao_dist=0.25)


# ================================================================ humans of the desert
def geo_gunhand(cid="gunhand"):
    h = mh.Human(gender=1, age=0.62, muscle=0.6, weight=0.45, height=0.6, proportions=0.6,
                 targets={"cheek/*-cheek-inner-decr": 0.5, "eyes/*-eye-bag-incr": 0.5, "eyes/*-eye-height2-decr": 0.6, "nose/nose-hump-incr": 0.6, "nose/nose-scale-depth-incr": 0.3,
                          "eyebrows/eyebrows-trans-down": 0.5, "forehead/forehead-trans-forward": 0.2})
    common_wear(h, teeth=None)
    h.wear(wardrobe("shirts02:elvs_male_shirt_untucked_bd1"), name="shirt")
    h.wear(wardrobe("pants02:punkduck_male_classic_jeans"), name="jeans")
    h.wear(wardrobe("shoes03:mindfront_shoes_biker_boots_male"), name="boots")
    h.wear(wardrobe("masks02:culturalibre_bandana_mask"), name="bandana")
    P, J, T = rest(h)
    b, shirt, jeans, boots, band = P["body"], P["shirt"], P["jeans"], P["boots"], P["bandana"]
    wood, steel = props.lever_rifle()
    ex = holding(P, J, T, "Right", GRIP, "Weapon", {"wood": wood, "steel": steel}, pitch=24, fwd=0.080, out=0.024)
    J.update(crowd.pose_fingers([b], J, T, CUP, ("Left",)))
    shirt = drop_small(shirt, 300)
    shirt = crowd.cut(shirt, below(J["Hips"][2] - 0.045))
    # waistcoat: a second skin over the shirt, open in front
    n = shirt.vnormals()
    ves = shirt.copy()
    ves.co = ves.co + n * 0.011
    tor = bw(ves, "Hips", "Spine", "Chest", "UpperChest", "LeftShoulder", "RightShoulder")
    zt, zc = J["Neck"][2] - 0.035, J["Chest"][2]
    opening = lambda Q: np.where(Q[:, 1] > 0.02, 0.040 + 0.075 * smoothstep(zc - 0.02, zt, Q[:, 2]) - np.abs(Q[:, 0]), -1)
    arms = lambda Q: np.abs(Q[:, 0]) - (0.152 - 0.03 * smoothstep(J["UpperChest"][2], zt + 0.03, Q[:, 2]))
    ves = select(ves, vmask=bw(ves, "Hips", "Spine", "Chest", "UpperChest", "LeftShoulder", "RightShoulder", "LeftUpperArm", "RightUpperArm") > 0.5)
    for cutter in (opening, arms, lambda Q: Q[:, 2] - zt - 0.030, lambda Q: J["Hips"][2] + 0.020 - 0.035 * smoothstep(0.03, 0.15, Q[:, 1]) * smoothstep(0.10, 0.03, np.abs(Q[:, 0])) - Q[:, 2]):
        ves = crowd.cut(ves, cutter)
    vest_hi = drop_small(ves, 150)
    jeans = crowd.cut(jeans, below(np.percentile(boots.co[:, 2], 99.5) - 0.045))
    c, a, bb, top = props.head_fit(b, J, 0.080)
    hat, hband = props.cowboy_hat(c + [0, 0.004, 0], a, bb, top, sides=18, brim=0.10, curl=0.055, tilt=9)
    belt, info = props.strap("belt", torso_only(shirt, jeans, b), (0, 0.01, J["Hips"][2] - 0.015), (0.10, 0.02, 1), 0.050, 0.008, 22)
    props.copy_weights(belt, jeans)
    hol = props.box("belt", (0.030, 0.090, 0.20), 0.008, "RightUpperLeg", taper=(1, 1))
    hol = props.move(hol, None, (J["RightUpperLeg"][0] + 0.105, 0.02, J["Hips"][2] - 0.135))
    props.copy_weights(hol, jeans, only=["Hips", "RightUpperLeg"], rigid=True)
    belt = props.merge("belt", belt, hol)
    lowpoly.hide_under(b, [shirt, jeans, boots, hat], dist=0.07, erode=1)
    lowpoly.hide_under(b, [band], dist=0.05, erode=0)
    b.hide |= bw(b, "LeftFoot", "LeftToes", "RightFoot", "RightToes") > 0.5
    lowpoly.hide_under(shirt, [vest_hi], dist=0.03, erode=1)
    shirt_v = shirt.without_hidden()
    skin = drop_small(b.without_hidden(), 8)
    finish(cid, J, T, [("skin", skin, 1130, [b], 1.0), ("shirt", shirt_v, 760, [P["shirt"]], 0.8), ("vest", vest_hi, 420, [P["shirt"]], 0.85), ("jeans", jeans, 720, [P["jeans"]], 0.8),
                       ("boots", boots, 400, [boots], 0.75), ("bandana", band, 230, [band], 1.3), ("hat", hat, 470, [hat], 0.9), ("hatband", hband, 36, [hband], 0.9), ("belt", belt, 130, [belt], 0.9),
                       ("wood", P["wood"], 150, [P["wood"]], 1.0), ("steel", P["steel"], 210, [P["steel"]], 0.9), ("eyes", P["eyes"], 60, [P["eyes"]], 1.5)],
           smart=("wood", "steel", "belt"), extra={"bones": [ex], "rigid": {"wood": "Weapon", "steel": "Weapon"}, "locked": ["RightFingers", "RightThumb", "LeftFingers", "LeftThumb"]})


def geo_dynamite_dan(cid="dynamite_dan"):
    h = mh.Human(gender=1, age=0.70, muscle=0.66, weight=0.50, height=0.5, proportions=0.45,
                 targets={"eyes/*-eye-scale-incr": 0.7, "eyes/*-eye-bag-incr": 0.6, "nose/nose-volume-incr": 0.7, "nose/nose-scale-horiz-incr": 0.4, "cheek/*-cheek-bones-incr": 0.4,
                          "stomach/stomach-pregnant-incr": 0.2, "eyebrows/eyebrows-angle-up": 0.6, "ears/*-ear-wing-incr": 0.6})
    common_wear(h)
    h.wear(wardrobe("makehuman_system_assets:male_worksuit01"), name="overalls")
    h.wear(wardrobe("shoes03:mindfront_shoes_biker_boots_male"), name="boots")
    P, J, T = rest(h)
    b, suit, boots = P["body"], P["overalls"], P["boots"]
    comp = comp_ids(suit)
    big = np.argsort(-np.bincount(comp))[:2]
    z = [suit.co[comp == k][:, 2].min() for k in big]
    dung = select(suit, vmask=comp == big[int(np.argmin(z))])
    fd = union(sphere(J["LeftLowerLeg"] + [0, 0.07, 0.02], 0.055, (1.2, 1.2, 0.8)), sphere(J["RightUpperLeg"] + [0.06, 0.06, -0.24], 0.05, (1.2, 1.2, 1.2)))
    dung_hi = tear(dung, fd, seed=17, amp=0.016)
    stick = props.dynamite(0.21, 0.0175, 8, 0.055, "RightHand")
    # in the hand it points up past the thumb
    up = props.move(stick, np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1.0]]), (0, 0, 0.045))
    ex = holding(P, J, T, "Right", GRIP, "Weapon", {"held": up}, pitch=6, fwd=0.082, out=0.027)
    tors = torso_only(b, dung)
    belt, (mid, dr, al, N) = props.strap("belt", tors, (0, 0.0, J["Hips"][2] + 0.035), (0.05, 0.05, 1), 0.050, 0.010, 26)
    props.copy_weights(belt, dung)
    st = []
    ang = np.arctan2(dr[:, 0], dr[:, 1])
    for t in np.radians([-100, -78, -56, -34, -12, 12, 34, 56, 78, 100]):
        i = int(np.argmin(np.abs(ang - t)))
        F = np.stack([al[i], dr[i], N], -1)
        F[:, 0] = np.cross(F[:, 1], F[:, 2])
        s = props.move(props.dynamite(0.17, 0.0165, 7, 0.0, "Hips"), F, mid[i] + dr[i] * 0.019 + N * 0.006)
        props.copy_weights(s, dung, only=["Hips", "Spine"], rigid=True)
        st.append(s)
    zs, zh = J["LeftUpperArm"][2] + 0.03, J["Hips"][2] + 0.09
    diag = np.array([0.16, 0, zh]) - np.array([-0.085, 0, zs])
    band, (mid, dr, al, N) = props.strap("belt", tors, (0.03, 0.0, 0.5 * (zs + zh)), np.cross([0, 1, 0], diag), 0.055, 0.010, 30)
    props.copy_weights(band, [b, dung], only=list(TORSO))
    front = np.nonzero((mid[:, 1] > 0.05) & (mid[:, 2] < zs - 0.06) & (mid[:, 2] > zh + 0.0))[0]
    front = front[np.argsort(mid[front, 2])]
    for i in front[:: max(1, len(front) // 6)][:7]:
        F = np.stack([al[i], dr[i], N], -1)
        F[:, 0] = np.cross(F[:, 1], F[:, 2])
        s = props.move(props.dynamite(0.15, 0.0155, 7, 0.0, "Chest"), F, mid[i] + dr[i] * 0.018)
        props.copy_weights(s, [b, dung], only=["Spine", "Chest", "UpperChest"], rigid=True)
        st.append(s)
    sticks = props.merge("sticks", *st)
    boots = crowd.cut(boots, above(dung_hi.co[:, 2].min() + 0.045))
    # hair that has not met a comb in years, and the beard to go with it
    hd = J["Head"]
    col = shell_points(b, dung)
    frac = lambda R: np.arange(len(R)) * 0.618 % 1
    sp = b.extra["g_scalp"] > 0.5
    f1 = lambda R, N: comb(N, np.stack([np.sign(R[:, 0]) * (0.35 + 0.8 * smoothstep(0.02, 0.09, R[:, 1] - hd[1])), np.full(len(R), -0.75), np.full(len(R), -0.35)], -1))
    top = props.merge("locks",
                      scalp_locks(b, J, 24, 11, f1, lambda R, N: 0.24 + 0.12 * frac(R), lambda R, N: 0.052 + 0.020 * frac(R[::-1]), col, where=sp, lift=0.42, gravity=1.7, curl=0.36, gap=0.026,
                                  thick=0.75),
                      scalp_locks(b, J, 14, 21, f1, lambda R, N: 0.13 + 0.09 * frac(R), lambda R, N: 0.030 + 0.014 * frac(R[::-1]), col, where=sp, lift=0.8, gravity=1.3, curl=0.6, gap=0.034,
                                  thick=0.7, rings=2))
    q = b.co - hd
    face = (bw(b, "Head", "Jaw") > 0.7) & (b.extra["g_lips"] < 0.3) & (b.extra.get("g_ears", np.zeros(len(b.co))) < 0.3)
    jaw = face & (q[:, 2] < -0.030) & (q[:, 2] > -0.125) & (q[:, 1] > 0.015)
    chin = jaw & (q[:, 1] > 0.075) & (q[:, 2] < -0.068)
    lip = face & (np.abs(q[:, 0]) < 0.024) & (np.abs(q[:, 0]) > 0.004) & (q[:, 2] > -0.052) & (q[:, 2] < -0.036) & (q[:, 1] > 0.08)
    b1 = scalp_locks(b, J, 13, 12, lambda R, N: N * [0.8, 0.8, 0.0] + np.array([0, 0.12, -0.8]), lambda R, N: 0.10 + 0.05 * frac(R), 0.046, col, where=jaw, lift=0.5, gravity=1.3, curl=0.30,
                     gap=0.018, thick=0.8, rings=2)
    b2 = scalp_locks(b, J, 9, 13, lambda R, N: N * [0.5, 0.5, 0.0] + np.array([0, 0.15, -0.9]), lambda R, N: 0.17 + 0.07 * frac(R), 0.050, col, where=chin, lift=0.4, gravity=1.4, curl=0.28,
                     gap=0.022, thick=0.8)
    b3 = scalp_locks(b, J, 6, 14, lambda R, N: np.stack([np.sign(R[:, 0]) * 0.9, np.full(len(R), 0.25), np.full(len(R), -0.45)], -1), 0.075, 0.024, col, where=lip, lift=0.4, gravity=1.2,
                     curl=0.15, gap=0.010, thick=0.8, rings=2) if lip.sum() > 3 else None
    beard = props.merge("beard", *[x for x in (b1, b2, b3) if x is not None])
    beard.W[:] = 0
    beard.W[:, HI["Jaw"]] = 0.6
    beard.W[:, HI["Head"]] = 0.4
    belts = props.merge("belt", belt, band)
    lowpoly.hide_under(b, [dung_hi, boots], dist=0.06, erode=1, keep=lambda Q: fd(Q) > -0.035)
    b.hide |= bw(b, "LeftFoot", "LeftToes", "RightFoot", "RightToes") > 0.5
    skin = drop_small(b.without_hidden(), 8)
    finish(cid, J, T, [("skin", skin, 1950, [b], 1.0), ("overalls", dung_hi, 1000, [suit], 0.8), ("boots", boots, 330, [boots], 0.7), ("belt", belts, 112, [belts], 0.8),
                       ("sticks", sticks, 480, [sticks], 0.8), ("held", P["held"], 60, [P["held"]], 1.2), ("beard", beard, 360, None, 0.9),
                       ("locks", top, 460, None, 0.75), ("eyes", P["eyes"], 60, [P["eyes"]], 1.6), ("teeth", P["teeth"], 90, [P["teeth"]], 1.1)],
           smart=("teeth", "sticks", "held"), extra={"bones": [ex], "rigid": {"held": "Weapon"}, "locked": ["RightFingers", "RightThumb"]})


def geo_sheriff(cid="sheriff"):
    h = mh.Human(gender=1, age=0.72, muscle=0.85, weight=0.72, height=0.62, proportions=0.6,
                 targets={"chin/chin-width-incr": 0.8, "chin/chin-prominent-incr": 0.5, "head/head-square": 0.8, "neck/neck-scale-horiz-incr": 0.8, "torso/torso-scale-horiz-incr": 0.6,
                          "torso/measure-shoulder-dist-incr": 0.8, "nose/nose-hump-incr": 0.5, "eyes/*-eye-bag-incr": 0.6, "stomach/stomach-pregnant-incr": 0.25, "hands/*-hand-scale-incr": 0.6})
    common_wear(h, teeth=None)
    h.wear(wardrobe("shirts02:elvs_male_shirt_tie_tucked1"), name="shirt")
    h.wear(wardrobe("pants02:elvs_male_trouser"), name="pants")
    h.wear(wardrobe("shoes03:mindfront_shoes_biker_boots_male"), name="boots")
    h.wear(wardrobe("equipment03:mindfront_tactical_vest_male"), name="armour")
    P, J, T = rest(h)
    b, shirt, pants, boots, arm = P["body"], P["shirt"], P["pants"], P["boots"], P["armour"]
    P["glasses"], P["moustache"] = props.aviators(b, J), props.moustache(b, J, half=0.040, thick=0.0100, droop=0.026)
    pump, steel = props.shotgun()
    ex = holding(P, J, T, "Right", GRIP, "Weapon", {"wood": pump, "steel": steel}, pitch=14, fwd=0.082, out=0.024)
    J.update(crowd.pose_fingers([b], J, T, GRIP, ("Left",)))
    # riot shield strapped to the left forearm: it covers the back of the arm
    ua, la = J["LeftLowerArm"], J["LeftHand"]
    ax = norm(la - ua)
    H = anim.CR[HI["LeftLowerArm"]]
    HR = anim.CR[HI["LeftHand"]]
    outw = -HR[:, 2]  # back of the hand
    outw = norm(outw - np.dot(outw, ax) * ax)
    F = np.stack([ax, outw, np.cross(ax, outw)], -1)  # thumb side is up, letters read the right way round
    o = ua * 0.30 + la * 0.70 + outw * 0.085 - F[:, 2] * 0.075  # hangs a little low: the face stays in view
    sh = props.move(props.riot_shield(0.56, 0.98, 0.09), F, o)
    exs = ("Shield", "LeftLowerArm", o, F)
    c, a, bb, top = props.head_fit(b, J, 0.078)
    hat, hband = props.cowboy_hat(c + [0, 0.004, 0], a, bb, top, sides=18, brim=0.105, curl=0.030, dip=0.014, height=0.125, tilt=7)
    n = arm.vnormals()
    bd = props.badge(0.050)
    ch = np.array([-0.085, 0, J["UpperChest"][2] - 0.005])
    fr = arm.co[(np.abs(arm.co[:, 0] - ch[0]) < 0.03) & (np.abs(arm.co[:, 2] - ch[2]) < 0.03)]
    bd = props.move(bd, None, (ch[0], fr[:, 1].max() + 0.006, ch[2]))
    props.copy_weights(bd, arm, rigid=True)
    pads = []
    for s in ("Left", "Right"):  # knee and shoulder plates
        k = J[s + "LowerLeg"]
        q = props.move(props.box("plates", (0.115, 0.035, 0.17), 0.030, s + "LowerLeg", taper=(0.72, 0.72)), None, k + [0, 0.085, 0.0])
        pads.append(q)
        u = J[s + "UpperArm"]
        d = norm(J[s + "LowerArm"] - u)
        ou = norm(np.array([-0.6 if s == "Left" else 0.6, 0.0, 0.8]) - np.dot([-0.6 if s == "Left" else 0.6, 0.0, 0.8], d) * d)
        F2 = np.stack([np.cross(ou, -d), ou, -d], -1)
        q = props.move(props.box("plates", (0.135, 0.032, 0.17), 0.035, s + "UpperArm", taper=(0.74, 0.74)), F2, u + d * 0.055 + ou * 0.088)
        pads.append(q)
    plates = props.merge("plates", *pads)
    arm_lo = drop_small(arm, 60)
    boots = crowd.cut(boots, above(pants.co[:, 2].min() + 0.05))
    P["boots"] = boots
    lowpoly.hide_under(b, [shirt, pants, boots, hat], dist=0.07, erode=1)
    b.hide |= bw(b, "LeftFoot", "LeftToes", "RightFoot", "RightToes") > 0.5
    lowpoly.hide_under(shirt, [arm], dist=0.06, erode=1)
    sh_v = drop_small(shirt.without_hidden(), 60)
    skin = drop_small(b.without_hidden(), 8)
    k = 2.4 / hat.co[:, 2].max()
    P.update(shirt_v=sh_v, skin_v=skin, armour_lo=arm_lo, shield=sh, hat=hat, hatband=hband, badge=bd, plates=plates)
    set_down(P, J, k)
    ex = (ex[0], ex[1], ex[2] * k, ex[3])
    exs = (exs[0], exs[1], exs[2] * k, exs[3])
    finish(cid, J, T, [("skin", P["skin_v"], 1000, [b], 1.0), ("shirt", P["shirt_v"], 560, [shirt], 0.8), ("armour", P["armour_lo"], 980, [arm], 0.9), ("pants", pants, 620, [pants], 0.8),
                       ("boots", boots, 340, [boots], 0.7), ("hat", P["hat"], 430, [P["hat"]], 0.85), ("hatband", P["hatband"], 36, [P["hatband"]], 0.8), ("badge", P["badge"], 36, [P["badge"]], 1.6),
                       ("plates", P["plates"], 120, [P["plates"]], 0.8), ("shield", P["shield"], 230, [P["shield"]], 0.95), ("wood", P["wood"], 60, [P["wood"]], 0.9),
                       ("steel", P["steel"], 190, [P["steel"]], 0.85), ("glasses", P["glasses"], 130, [P["glasses"]], 1.6), ("moustache", P["moustache"], 140, [P["moustache"]], 1.5)],
           smart=("wood", "steel", "plates", "shield", "badge", "glasses"),
           extra={"bones": [ex, exs], "rigid": {"wood": "Weapon", "steel": "Weapon", "shield": "Shield"}, "locked": ["RightFingers", "RightThumb", "LeftFingers", "LeftThumb"], "scale": k}, ao_dist=0.45)


if __name__ == "__main__":
    mh.init()
    ids = sys.argv[sys.argv.index("--") + 1:]
    for i in ids:
        t = time.time()
        print("==", i)
        globals()["geo_" + i]()
        print(i, "geometry done in %.1fs" % (time.time() - t), flush=True)
