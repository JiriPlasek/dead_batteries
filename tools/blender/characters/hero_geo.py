"""Geometry of the playable people and Dale. Blender: bash run_blender.sh hero_geo.py ron [...]"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import anim, cloth, crowd, face, gear, hero, lowpoly, mh, props, skel  # noqa
from lib import noise as nz
from lib.crowd import above, below, bw, comp_ids, cut, drop_small, select, sphere, union
from crowd_geo import wardrobe
from people import WHO

SYS = pack("makehuman_system_assets")
B, HI = skel.HERO_NAMES, skel.HERO_IDX
SIDES = (("Left", -1), ("Right", 1))
HAND = ["%s%s" % (s, k) for s, _ in SIDES for k in ("Hand", "Thumb*", "Index*", "Middle*", "Ring*", "Little*")]


# ---------------------------------------------------------------- people
def person(cid, *garments):
    """garments: (name, 'pack:asset')."""
    w = WHO[cid]
    h = mh.Human(targets=w["targets"], **w["macro"])
    h.asym(*w["asym"])
    for k, u in hero.MORPHS.items():
        h.morph(k, u)
    h.face(w["rest"])
    t = w["teeth"]
    h.wear(SYS / "eyes/low-poly/low-poly.mhclo", "Eyes", "eyes")
    h.wear(SYS / ("teeth/%s/%s.mhclo" % (t, t)), "Teeth", "teeth")
    h.wear(SYS / "tongue/tongue01/tongue01.mhclo", "Tongue", "tongue")
    h.wear(SYS / "eyelashes/eyelashes01/eyelashes01.mhclo", "Eyelashes", "lashes")
    for n, g in garments:
        h.wear(wardrobe(g), name=n)
    P, J, T = h.parts()
    J, T, R = mh.to_canonical_rest(P, J, T)
    P["body"].hide[:] = False
    # own eyeballs: round, with a cornea, one picture for both
    eyes = []
    for s, sg in SIDES:
        q = P["eyes"].co[P["eyes"].co[:, 0] * sg > 0]
        c, r = hero.sphere_fit(q)
        J[s + "Eye"] = c
        eyes.append(hero.eyeball(c, r, s + "Eye"))
    P["eyes"] = props.merge("eyes", *eyes)
    P["eyes"].mat = {}
    return P, J, T


def inner_mouth(b, M):
    """Vertices behind the lips: what falls apart from the face when the lips are taken away."""
    keep = np.logical_and.reduceat(b.extra["g_lips"][b.lv] < 0.5, b.ls)
    q = b.copy()
    q.extra["_i"] = np.arange(len(b.co), dtype=float)
    q = q.keep_faces(keep)
    c = comp_ids(q)
    out = np.zeros(len(b.co), bool)
    n = np.bincount(c)
    for k in np.argsort(-n)[1:]:
        m = c == k
        ce, w = q.co[m].mean(0), np.abs(q.co[m][:, 0]).max()
        if n[k] >= 20 and w < 0.055 and np.linalg.norm(ce - (M["mouth"] - [0, 0.05, 0])) < 0.09:
            out[q.extra["_i"][m].astype(int)] = True
    print("  inside of the mouth: %d vertices of %s pieces" % (out.sum(), (n > 20).sum() - 1))
    return out


def skin_scale(p):
    f = lambda *n: bw(p, *n)[p.lv[p.ls]]
    head, hand = f("Head", "Jaw") > 0.5, f(*HAND) > 0.5
    inner = p.extra["inner"][p.lv[p.ls]] > 0.5
    return np.where(inner, 0.3, np.where(head, 1.75, np.where(hand, 1.15, 0.8)))


def skin_on(b, J, covers, dist=0.08, erode=1, keep=None, tris=12200, feet=True, hands=0.75):
    """Low skin mesh: only what shows, detail kept where people look."""
    M = face.marks(b, J)
    lowpoly.hide_under(b, covers, dist=dist, erode=erode, keep=keep)
    if feet:
        b.hide |= bw(b, "LeftFoot", "LeftToes", "RightFoot", "RightToes") > 0.4
    b.extra["inner"] = inner_mouth(b, M).astype(float)
    q = drop_small(b.without_hidden(), 12)
    P = q.co
    head = bw(q, "Head", "Jaw") > 0.5
    front = head & (P[:, 1] > M["ear_front"] - 0.004) & (P[:, 2] < M["ez"] + 0.040)
    im = np.full(len(P), 0.25)
    im[bw(q, *HAND) > 0.5] = hands
    im[bw(q, "Neck") > 0.5] = 0.55
    im[head] = 0.55
    im[q.extra["g_ears"] > 0.5] = 0.65
    im[front] = 1.0
    im[(q.extra["g_scalp"] > 0.5) & ~front] = 0.12
    im[q.extra["inner"] > 0.5] = 0.0
    return lowpoly.decimate(q, tris, B, im)


def finish(cid, J, T, P, skin, cloth_items, cover=(), extra=None, smart=(), scale=None, size=2048):
    smart = tuple(smart) + tuple(n for n, _, hi, _ in cloth_items if hi is None)  # modelled things have no cut to follow
    teeth = lowpoly.decimate(drop_small(P["teeth"], 4), 700, B)
    tongue = lowpoly.decimate(P["tongue"], 100, B)
    g = {"skin": dict(items=[("skin", skin, [P["body"]], 1.0)], size=2048, scale=skin_scale),
         "eyes": dict(items=[("eyes", P["eyes"], None, 1.0)], size=512, keep_uv=True, ao=False),
         "teeth": dict(items=[("teeth", teeth, [P["teeth"]], 1.0), ("tongue", tongue, [P["tongue"]], 0.8)], size=512),
         "cloth": dict(items=cloth_items, size=size, smart=smart, scale=scale)}
    ex = dict(lashes=P["lashes"], buttons=list(BUTTONS))
    BUTTONS.clear()
    ex.update(extra or {})
    hero.finish(cid, J, T, P["body"], g, cover, ex)


# ---------------------------------------------------------------- garments
def pieces(p, least=1):
    """Loose pieces, biggest first."""
    c = comp_ids(p)
    n = np.bincount(c[p.lv[p.ls]])
    return [select(p, vmask=c == k) for k in np.argsort(-n) if n[k] >= least]


BUTTONS = []


def no_buttons(hi, share=0.03):
    """Takes the tiny pieces off a garment and remembers where they sat (they are painted back on)."""
    c = comp_ids(hi)
    f = c[hi.lv[hi.ls]]
    n = np.bincount(f)
    small = (n > 0) & (n < share * n.max())
    main = hi.keep_faces(~small[f])
    H = None
    for k in np.nonzero(small)[0]:
        q = hi.co[c == k]
        ce = q.mean(0)
        r = 0.5 * np.sort(np.ptp(q, axis=0))[-1]
        if r > 0.03:
            continue
        if H is None:
            from lib.atlas import HighPart
            H = HighPart(main)
        i, b, _ = H.lookup(ce[None], np.array([[0, 0, 0.0]]), 14, 0.0)
        BUTTONS.append((hi.name, ce, H.normal(i, b)[0], r))
    return main


def trousers_on(P, J, name="trousers", shoes=None, grow=0.05, levels=2, bend=0.4, stiff=14, frames=46, tris=4300, part=None, **kw):
    p = part if part is not None else P[name]
    waist = lambda q: smoothstep(q.co[:, 2].max() - 0.06, q.co[:, 2].max() - 0.02, q.co[:, 2])
    lo, hi = cloth.drape(p, P["body"], B, pin=waist, grow=grow, levels=levels, bend=bend, stiff=stiff, frames=frames, start=cloth.STRIDE, J=J, extra=[shoes] if shoes is not None else [], **kw)
    hi = no_buttons(hi)
    return lowpoly.decimate(hi, tris, B), hi


def top_on(P, J, p, pin, over=(), grow=0.05, levels=2, bend=0.12, stiff=10, frames=46, tris=6000, start=cloth.ARMS_UP, **kw):
    lo, hi = cloth.drape(p, P["body"], B, pin=pin, grow=grow, levels=levels, bend=bend, stiff=stiff, frames=frames, start=start, J=J, extra=list(over), **kw)
    hi = no_buttons(hi)
    return lowpoly.decimate(hi, tris, B), hi


def as_is(p, tris, levels=1, simple=False, fine=False):
    """Low and high version of a garment that keeps its own shape. fine: the low one is cut down from the high one (coarse originals)."""
    p = no_buttons(p)
    hi = lowpoly.subdivide(p, B, levels, simple) if levels else p
    return lowpoly.decimate(hi if fine else p, tris, B), hi


def dressed(b, trousers, J):
    """The body with its trousers on, as one closed smooth surface for other clothes to hang over."""
    q = b.copy()
    q.hide[:] = False
    k = smoothstep(J["Hips"][2] + 0.26, J["Hips"][2] + 0.16, q.co[:, 2]) * (np.abs(q.co[:, 0]) < 0.30) * (bw(q, *HAND) + bw(q, "LeftLowerArm", "RightLowerArm") < 0.3)
    r = hero.outside(q.copy(), [trousers], 0.0035, 5)
    d = r.co - q.co
    q.co = q.co + d * k[:, None]
    return iron(q, lambda Q: 0.8 * k, 6)


def iron(p, weight, rounds=60):
    """Smooths creases out of a garment where weight(co) > 0."""
    q = p.copy()
    nxt = np.arange(len(q.lv)) + 1
    nxt[q.ls + q.lt - 1] = q.ls
    # double points at uv seams move together
    _, one = np.unique(np.round(q.co, 5), axis=0, return_inverse=True)
    one = one.ravel()
    e0, e1 = one[q.lv], one[q.lv[nxt]]
    m = one.max() + 1
    co = np.zeros((m, 3))
    co[one] = q.co
    w = np.clip(weight(co), 0, 1)[:, None]
    n = np.bincount(e0, minlength=m) + np.bincount(e1, minlength=m)
    if len(w) != m:  # per vertex instead of per place
        w = np.maximum.reduceat(w[np.argsort(one, kind="stable")], np.searchsorted(np.sort(one), np.arange(m)))
    for _ in range(rounds):
        a = np.zeros_like(co)
        np.add.at(a, e0, co[e1])
        np.add.at(a, e1, co[e0])
        co = co * (1 - 0.6 * w) + 0.6 * w * a / n[:, None]
    q.co = co[one]
    return q


def collar_pin(J, lo=-0.02, hi=0.03, width=0.13):
    return lambda p: smoothstep(J["Neck"][2] + lo, J["Neck"][2] + hi, p.co[:, 2]) * (np.abs(p.co[:, 0]) < width)


def shoes_on(P, name, hem, tris=1700, gap=0.035):
    s = cut(P[name], above(hem + gap))
    return lowpoly.decimate(s, tris, B), s


def along_arm(J, s):
    a, b = J[s + "LowerArm"], J[s + "Hand"]
    return a, norm(b - a), np.linalg.norm(b - a)


def sleeve_cut(J, frac, sides=("Left", "Right")):
    """Positive beyond a point on the forearm (0 elbow, 1 wrist)."""
    def f(Q):
        d = np.full(len(Q), -1.0)
        for s in sides:
            a, ax, L = along_arm(J, s)
            t = (Q - a) @ ax
            near = np.linalg.norm((Q - a) - t[:, None] * ax, axis=1) < 0.13
            d = np.where(near & (Q[:, 0] * (-1 if s == "Left" else 1) > 0), t - frac * L, d)
        return d
    return f


def arm_only(p, s):
    """The part of a garment that belongs to one forearm."""
    return select(p, fmask=np.minimum.reduceat(bw(p, s + "LowerArm", s + "UpperArm", s + "Hand")[p.lv], p.ls) > 0.5)


def cuffs(P, J, garment, frac, profile, n=20, name="cuffs"):
    out = []
    for s, sg in SIDES:
        a, ax, L = along_arm(J, s)
        out.append(hero.ring_profile(name, [arm_only(garment, s)], a + ax * L * frac, ax, profile, n=n))
    return props.merge(name, *out)


def cloth_hidden(p, covers, dist=0.05, erode=2):
    """Without the faces that another garment hides completely."""
    q = p.copy()
    q.hide[:] = False
    lowpoly.hide_under(q, covers, dist=dist, inside=0.004, erode=erode)
    return drop_small(q.without_hidden(), 30)


def body_shell(b, region, offset=0.006, smooth=6, name="shell", levels=1):
    """A garment front that is just the body, a little further out and without its details. region(co) > 0 stays."""
    q = b.copy()
    q.hide[:] = False
    q = lowpoly.subdivide(select(q, vmask=region(q.co) > -0.06), B, levels)
    nxt = np.arange(len(q.lv)) + 1
    nxt[q.ls + q.lt - 1] = q.ls
    e0, e1 = q.lv, q.lv[nxt]
    n = np.bincount(e0, minlength=len(q.co)) + np.bincount(e1, minlength=len(q.co))
    for _ in range(smooth * 4):
        a = np.zeros_like(q.co)
        np.add.at(a, e0, q.co[e1])
        np.add.at(a, e1, q.co[e0])
        q.co = 0.5 * q.co + 0.5 * a / n[:, None]
    q.co = q.co + q.vnormals() * offset
    q.co += np.maximum(0, 0)
    q = hero.outside(q, [b], offset * 0.7)
    q = cut(q, lambda P: -region(P))
    q.name = name
    q.extra = {}
    return q


def armholes(J, at=-0.012, slope=0.36):
    """Positive beyond the shoulder seam."""
    def f(Q):
        a = np.full(len(Q), -1.0)
        for s, sg in SIDES:
            a = np.maximum(a, (Q - (J[s + "UpperArm"] + [sg * at, 0, 0.0])) @ norm(np.array([sg * 0.93, 0.0, -slope])))
        return a
    return f


def neck_front(J, low=0.10, width=0.10, up=0.08):
    """Skin that stays although a collar covers it: the throat."""
    def f(Q):
        z = Q[:, 2] - J["Neck"][2]
        return (np.abs(Q[:, 0]) < width) & (z > -low) & (z < up) & (Q[:, 1] > J["Neck"][1] - 0.03 - 0.6 * np.maximum(z, 0))
    return f


# ================================================================ Ron
def geo_ron(cid="ron"):
    P, J, T = person(cid, ("shirt", "shirts02:elvs_male_shirt_untucked_bd1"), ("trousers", "pants02:mindfront_male_trousers_1"), ("boots", "shoes03:mindfront_shoes_biker_boots_male"))
    b = P["body"]
    hem = P["trousers"].co[:, 2].min()
    boots_lo, boots = shoes_on(P, "boots", hem, 2200)
    jeans_lo, jeans = trousers_on(P, J, shoes=boots, tris=4000)
    shirt_lo, shirt = top_on(P, J, P["shirt"], collar_pin(J), over=[jeans], tris=6200)
    roll = sleeve_cut(J, 0.30)  # sleeves rolled to below the elbow
    shirt_lo, shirt = cut(shirt_lo, roll), cut(shirt, roll)
    cf = cuffs(P, J, shirt, 0.27, [(0.030, -0.004), (0.031, 0.004), (0.020, 0.0085), (0.004, 0.0075), (-0.002, 0.0055), (-0.012, 0.0085), (-0.026, 0.0065), (-0.030, -0.002)])
    # padded bodywarmer over it, hanging open
    src = pieces(P["shirt"])[0]
    shell = lowpoly.subdivide(cut(src, lambda Q: Q[:, 2] - J["Neck"][2] - 0.004), B, 1)
    hole = armholes(J)
    nk, hz = J["Neck"], J["Hips"][2]

    def off(Q):  # armholes, neck, front opening, hem
        neck = 0.094 - np.hypot(Q[:, 0], (Q[:, 1] - nk[1] - 0.012) * 0.92) - 0.55 * np.maximum(nk[2] - 0.01 - Q[:, 2], 0)
        z = np.clip((nk[2] - Q[:, 2]) / 0.5, 0, 1)
        front = np.where(Q[:, 1] > nk[1] + 0.02, 0.050 + 0.075 * z ** 0.8 - np.abs(Q[:, 0] - 0.006), -1.0)
        return np.max([hole(Q), neck, front, hz - 0.045 - Q[:, 2]], axis=0)
    vest = cut(shell, off)
    z = vest.co[:, 2]
    n = norm(vest.vnormals() * [1, 1, 0.35])
    puff = 0.015 + 0.012 * np.abs(np.sin(np.pi * (z - hz) / 0.082)) ** 0.7
    vest.co = vest.co + n * (puff * smoothstep(0.0, 0.03, -off(vest.co) + 0.012))[:, None]
    vest = hero.outside(vest, [shirt], 0.007)
    collar = gear.stand_collar(vest, J, open_=33, height=0.052, lean=0.16, thick=0.013, n=26, clear=0.090)
    vest = hero.rim(vest, 0.012)
    vest.name = "vest"
    vest_hi = lowpoly.subdivide(vest, B, 1, simple=True)
    vest_lo = lowpoly.decimate(vest, 3600, B)
    cap = gear.trucker_cap(props.head_fit(b, J, 0.088))
    skin = skin_on(b, J, [shirt_lo, jeans_lo, boots_lo, cf], keep=neck_front(J))
    under = cloth_hidden(shirt_lo, [vest_lo])
    finish(cid, J, T, P, skin, [("shirt", under, [shirt], 0.95), ("cuffs", cf, None, 0.9), ("vest", vest_lo, [vest_hi], 0.9), ("collar", collar, None, 0.9), ("trousers", jeans_lo, [jeans], 0.8), ("boots", boots_lo, [boots], 0.8), ("cap", cap, None, 1.25)],
           cover=[shirt, vest, collar])


# ================================================================ Denise
def geo_denise(cid="denise"):
    P, J, T = person(cid, ("tunic", "shirts01:namuhekam_male_polo_shirt"), ("trousers", "pants02:elvs_male_trouser"), ("shoes", "makehuman_system_assets:shoes05"))
    b = P["body"]
    hem = P["trousers"].co[:, 2].min()
    sh_lo, sh = shoes_on(P, "shoes", hem, 1500)
    tr_lo, tr = trousers_on(P, J, shoes=sh, tris=3600, grow=0.04)
    nk = J["Neck"]

    def neck(Q):  # collar off: V in front, round behind
        x, y, z = np.abs(Q[:, 0]), Q[:, 1] - nk[1], Q[:, 2] - nk[2]
        plane = z - (side + (y / -0.080) * (rear - side))  # over the shoulders and round the back
        plane = np.where((np.hypot(x, y) < 0.14) & (y < 0.03), plane, -1.0)
        v = np.where((y > 0.0) & (x < 0.13), (z + 0.128) * 0.62 - x * 0.62 * (side + 0.128) / wide, -1.0)
        return np.maximum(plane, v)
    db = dressed(b, tr, J)
    wide = 0.088
    q = b.co - nk
    k = (np.abs(np.abs(q[:, 0]) - wide) < 0.012) & (np.abs(q[:, 1]) < 0.02) & (q[:, 2] > -0.10) & (q[:, 2] < 0.08)
    side = q[k][:, 2].max() + 0.004
    k = (np.abs(q[:, 0]) < 0.015) & (q[:, 1] < -0.02) & (np.abs(q[:, 2]) < 0.10)
    rear = float(np.interp(0.074, np.sort(-q[k][:, 1]), q[k][:, 2][np.argsort(-q[k][:, 1])]))
    print("  neckline: shoulder %.3f back %.3f from the neck joint" % (side, rear))
    tn = hero.outside(P["tunic"].copy(), [db], 0.006)
    pin = lambda p: smoothstep(nk[2] - 0.050, nk[2] - 0.020, p.co[:, 2]) * (np.abs(p.co[:, 0]) < 0.115)
    tn_lo, tn = top_on(dict(P, body=db), J, tn, pin, grow=0.040, bend=0.22, stiff=11, tris=6400)
    tn_lo, tn = drop_small(cut(tn_lo, neck), 60), drop_small(cut(tn, neck), 400)
    for q in (tn_lo, tn):
        hero.outside(q, [b], 0.0045)
        hero.outside(q, [pieces(tr)[0]], 0.0050, 5, where=lambda Q: smoothstep(J["Hips"][2] + 0.035, J["Hips"][2] + 0.005, Q[:, 2]))
    tn_lo = hero.rim(tn_lo, 0.0035)
    mid, d = gear.necklace([tn, b], J, 0.285, neck=0.070, low=0.010, offset=0.0035, n=48)
    lan = gear.ribbon("lanyard", mid, d, 0.013)
    props.copy_weights(lan, [tn], k=5)
    k = np.argmin(mid[:, 2])
    c = mid[k] + np.array([0, 0.004, -0.060])
    badge = gear.card("badge", c, 0.060, 0.090, normal=(0.06, 1, 0.12))
    props.copy_weights(badge, [tn], k=8, rigid=True)
    clip = props.box("badge", (0.012, 0.005, 0.020), 0.0, "Chest")
    clip = props.move(clip, t=c + [0, 0.001, 0.052])
    props.copy_weights(clip, [tn], k=8, rigid=True)
    clip.extra = {}
    # fob watch, pinned upside down
    x0 = -0.088
    y = gear.front_depth([tn], np.array([[x0]]), np.array([[J["UpperChest"][2] - 0.01]]))[0, 0]
    w0 = np.array([x0, y + 0.003, J["UpperChest"][2] - 0.01])
    fob = props.merge("fob", props.move(props.box("fob", (0.026, 0.003, 0.007), 0.0, "UpperChest"), t=w0 + [0, 0.002, 0.016]), props.move(props.box("fob", (0.008, 0.002, 0.030), 0.0, "UpperChest"), t=w0 + [0, 0.002, 0.0]),
                      props.cylinder("fob", w0 + [0, 0.000, -0.026], w0 + [0, 0.007, -0.026], 0.0155, 0.0145, 14, "UpperChest"))
    props.copy_weights(fob, [tn], k=8, rigid=True)
    around = lambda Q: (np.hypot(Q[:, 0], Q[:, 1] - nk[1]) < 0.125) & (np.abs(Q[:, 2] - nk[2]) < 0.10)
    skin = skin_on(b, J, [tn_lo, tr_lo, sh_lo], keep=lambda Q: neck_front(J, 0.15, 0.11)(Q) | around(Q))
    finish(cid, J, T, P, skin, [("tunic", tn_lo, [tn], 1.0), ("trousers", cloth_hidden(tr_lo, [tn_lo]), [tr], 0.8), ("shoes", sh_lo, [sh], 0.9), ("lanyard", lan, None, 1.0), ("badge", props.merge("badge", badge, clip), None, 1.6), ("fob", fob, None, 1.4)],
           cover=[tn])


# ================================================================ Father Mike
def geo_father_mike(cid="father_mike"):
    P, J, T = person(cid, ("suit", "suits03:mindfront_m_suit_01"), ("shoes", "shoes02:mindfront_shoes_oxford_male"))
    b = P["body"]
    q = pieces(P["suit"])
    print("  suit pieces", [(len(x.lt), np.round(x.co.min(0), 2), np.round(x.co.max(0), 2)) for x in q[:12]])
    jacket, trousers = q[0], q[1]
    buttons = [x for x in q[3:] if len(x.lt) < 100 and np.ptp(x.co[:, 2]) < 0.05]  # not the tie
    jacket = props.merge("jacket", jacket, *buttons) if buttons else jacket
    jacket.mat, jacket.name = P["suit"].mat, "jacket"
    hem = trousers.co[:, 2].min()
    sh_lo, sh = shoes_on(P, "shoes", hem, 1500)
    trousers.name = "trousers"
    tr_lo, tr = as_is(trousers, 3400, 1)
    ja_lo, ja = as_is(jacket, 5600)
    nk = J["Neck"]

    def front(Q):
        return np.min([0.045 + 0.24 * np.clip(Q[:, 2] - J["Spine"][2] - 0.04, 0, 0.36) - np.abs(Q[:, 0]), Q[:, 1] - J["Chest"][1] - 0.02, nk[2] + 0.052 + 0.30 * (Q[:, 1] - nk[1] - 0.03) * -1 - Q[:, 2], Q[:, 2] - J["Spine"][2]], axis=0)
    shirt = hero.inside(body_shell(b, front, 0.007, 8, "shirt"), [ja], 0.005, where=lambda Q: smoothstep(nk[2] - 0.05, nk[2] - 0.10, Q[:, 2]))
    shirt_lo = lowpoly.decimate(shirt, 1100, B)
    col, (mid, d, N) = gear.clerical_collar([b], J, J["Neck"] + np.array([0, 0.010, 0.036]), (0, 0.42, 1.0), 0.034, offset=0.005)
    # small wooden cross on a cord
    mid, d = gear.necklace([shirt, ja], J, 0.235, neck=0.074, low=0.004, back=0.022, offset=0.003, n=44)
    cord = props.tube("cross", np.concatenate([mid, mid[:1]]), 0.0012, 4, "UpperChest", caps=False)
    props.copy_weights(cord, [shirt, ja], k=5)
    k = np.argmin(mid[:, 2])
    c = mid[k] + np.array([0, 0.004, -0.030])
    cr = props.merge("cross", props.move(props.box("cross", (0.0085, 0.0055, 0.058), 0.0015, "Chest"), t=c), props.move(props.box("cross", (0.036, 0.0052, 0.0085), 0.0015, "Chest"), t=c + [0, 0, 0.011]))
    props.copy_weights(cr, [shirt], k=8, rigid=True)
    skin = skin_on(b, J, [ja_lo, tr_lo, sh_lo, shirt_lo], keep=neck_front(J, 0.02, 0.10, 0.10))
    finish(cid, J, T, P, skin, [("jacket", ja_lo, [ja], 1.0), ("shirt", shirt_lo, [shirt], 0.9), ("trousers", cloth_hidden(tr_lo, [ja_lo]), [tr], 0.8), ("shoes", sh_lo, [sh], 0.8), ("collar", col, None, 1.2), ("cross", props.merge("cross", cord, cr), None, 1.0)],
           cover=[ja, col])


# ================================================================ Kev
def geo_kev(cid="kev"):
    P, J, T = person(cid, ("hoodie", "shirts02:elvs_hooded_sweat_jacket1"), ("trousers", "pants02:mindfront_male_trousers_2"), ("shoes", "shoes02:punkduck_running_shoes_01"), ("beanie", "hats03:mindfront_knitted_hat_01"))
    b = P["body"]
    hem = P["trousers"].co[:, 2].min()
    sh_lo, sh = shoes_on(P, "shoes", hem, 1500)
    tr_lo, tr = trousers_on(P, J, shoes=sh, tris=3800, grow=0.09, levels=1, bend=0.4)
    pin = lambda p: smoothstep(J["Neck"][2] - 0.045, J["Neck"][2] + 0.0, p.co[:, 2])
    ho_lo, ho = top_on(P, J, P["hoodie"], pin, over=[tr], grow=0.07, levels=0, bend=0.9, stiff=12, tris=8200)
    be = P["beanie"]
    be_lo, be = as_is(be, 900, 2)
    skin = skin_on(b, J, [ho_lo, tr_lo, sh_lo, be_lo], keep=neck_front(J, 0.10, 0.10))
    finish(cid, J, T, P, skin, [("hoodie", ho_lo, [ho], 1.0), ("trousers", cloth_hidden(tr_lo, [ho_lo]), [tr], 0.8), ("shoes", sh_lo, [sh], 0.9), ("beanie", be_lo, [be], 1.2)], cover=[ho])


# ================================================================ Svetlana
def geo_svetlana(cid="svetlana"):
    P, J, T = person(cid, ("suit", "suits01:toigo_female_suit_2"), ("shoes", "shoes02:culturalibre_sneakers"))
    b = P["body"]
    q = pieces(P["suit"])
    print("  suit pieces", [(len(x.lt), np.round(x.co.min(0), 2), np.round(x.co.max(0), 2)) for x in q[:12]])
    up = [x for x in q if x.co[:, 2].min() > J["LeftLowerLeg"][2]]
    trousers = next(x for x in q if x.co[:, 2].min() <= J["LeftLowerLeg"][2])
    jacket = up[0]
    rest_ = up[1:]
    hem = trousers.co[:, 2].min()
    sh_lo, sh = shoes_on(P, "shoes", hem, 1700)
    trousers.name = "trousers"
    tr_lo, tr = as_is(trousers, 3800, 1)
    jacket.name = "jacket"
    ja_lo, ja = as_is(jacket, 5600, 0)
    blouse = props.merge("blouse", *rest_)
    blouse.mat, blouse.name = P["suit"].mat, "blouse"
    bl_lo, bl = as_is(blouse, 2200, 0)
    skin = skin_on(b, J, [ja_lo, tr_lo, sh_lo, bl_lo], keep=neck_front(J, 0.10, 0.10))
    finish(cid, J, T, P, skin, [("jacket", ja_lo, [ja], 1.0), ("blouse", cloth_hidden(bl_lo, [ja_lo]), [bl], 0.95), ("trousers", cloth_hidden(tr_lo, [ja_lo]), [tr], 0.85), ("shoes", sh_lo, [sh], 0.9)], cover=[ja, bl])


# ================================================================ Terry
def geo_terry(cid="terry"):
    P, J, T = person(cid, ("suit", "makehuman_system_assets:male_casualsuit05"), ("shoes", "makehuman_system_assets:shoes04"))
    b = P["body"]
    q = pieces(P["suit"])
    print("  suit pieces", [(len(x.lt), np.round(x.co.min(0), 2), np.round(x.co.max(0), 2)) for x in q[:8]])
    jacket = q[0]
    trousers = next(x for x in q if x.co[:, 2].min() <= J["LeftLowerLeg"][2])
    others = [x for x in q[1:] if x is not trousers]
    hem = trousers.co[:, 2].min()
    sh_lo, sh = shoes_on(P, "shoes", hem, 1500)
    trousers.name = "trousers"
    tr_lo, tr = trousers_on(P, J, part=trousers, shoes=sh, tris=3800, grow=0.05)
    jacket.name = "jacket"
    ja_lo, ja = as_is(jacket, 5200)
    shirt = props.merge("shirt", *others)
    shirt.mat, shirt.name = P["suit"].mat, "shirt"
    sh2_lo, sh2 = as_is(shirt, 1900)
    mid, d, N = gear.loop_path([b], J, back=0.020, front=-0.085, offset=0.0025, n=40)
    chain = props.tube("chain", np.concatenate([mid, mid[:1]]), 0.0022, 5, "UpperChest", caps=False)
    props.copy_weights(chain, [b], k=5)
    skin = skin_on(b, J, [ja_lo, tr_lo, sh_lo, sh2_lo], keep=neck_front(J, 0.15, 0.09))
    finish(cid, J, T, P, skin, [("jacket", ja_lo, [ja], 1.0), ("shirt", cloth_hidden(sh2_lo, [ja_lo]), [sh2], 1.0), ("trousers", cloth_hidden(tr_lo, [ja_lo]), [tr], 0.8), ("shoes", sh_lo, [sh], 0.8), ("chain", chain, None, 1.0)], cover=[ja, sh2])


# ================================================================ Marcus
def geo_marcus(cid="marcus"):
    P, J, T = person(cid, ("suit", "suits03:elvs_racing_fire_suit_male1"), ("trousers", "pants02:mindfront_male_trousers_1"), ("shoes", "shoes02:culturalibre_sneakers"))
    b = P["body"]
    hem = P["trousers"].co[:, 2].min()
    sh_lo, sh = shoes_on(P, "shoes", hem, 1700)
    tr_lo, tr = trousers_on(P, J, shoes=sh, tris=4000)
    z0 = J["Hips"][2] + 0.035
    top = cut(pieces(P["suit"])[0], below(z0))
    top.name = "jacket"
    top = hero.outside(top, [tr], 0.006)
    ja_lo, ja = as_is(top, 6800, 0)
    c = np.array([0, J["Hips"][1] + 0.01, z0 + 0.004])
    band = hero.ring_profile("band", [ja, tr], c, (0, 0, 1), [(0.012, 0.001), (0.006, 0.009), (-0.016, 0.0115), (-0.040, 0.009), (-0.050, 0.004), (-0.050, -0.004)], n=40)
    skin = skin_on(b, J, [ja_lo, tr_lo, sh_lo], keep=neck_front(J, 0.06, 0.10))
    finish(cid, J, T, P, skin, [("jacket", ja_lo, [ja], 1.05), ("band", band, None, 1.0), ("trousers", cloth_hidden(tr_lo, [ja_lo, band]), [tr], 0.8), ("shoes", sh_lo, [sh], 0.9)], cover=[ja])


# ================================================================ Pat
def geo_pat(cid="pat"):
    P, J, T = person(cid, ("cardigan", "shirts02:mindfront_lusekofta"), ("trousers", "pants02:elvs_male_trouser"), ("shoes", "makehuman_system_assets:shoes01"))
    b = P["body"]
    hem = P["trousers"].co[:, 2].min()
    sh_lo, sh = shoes_on(P, "shoes", hem, 1500)
    tr_lo, tr = trousers_on(P, J, shoes=sh, tris=3400, grow=0.05, bend=0.5)
    nk = J["Neck"]

    def front(Q):  # down into the waistband
        z = Q[:, 2] - nk[2]
        return np.min([0.030 + 0.135 * smoothstep(-0.17, -0.07, z) - np.abs(Q[:, 0]), nk[2] + 0.018 - 0.35 * (Q[:, 1] - nk[1]) - Q[:, 2], Q[:, 2] - J["Hips"][2] + 0.03], axis=0)
    blouse = body_shell(b, front, 0.005, 7, "blouse")
    ca_lo, ca = as_is(P["cardigan"], 5600, 1, fine=True)
    for q in (ca_lo, ca):
        hero.outside(q, [blouse, b], 0.0045)
        hero.outside(q, [pieces(tr)[0]], 0.0045, where=lambda Q: smoothstep(J["Hips"][2] + 0.035, J["Hips"][2] + 0.005, Q[:, 2]))
        q.co = iron(q, lambda Q: 0.8 * smoothstep(J["Hips"][2] + 0.14, J["Hips"][2] + 0.09, Q[:, 2]) * (np.abs(Q[:, 0]) < 0.25), 12).co
        hero.outside(q, [blouse, b], 0.0035)
    hero.inside(blouse, [ca], 0.003, where=lambda Q: smoothstep(nk[2] - 0.05, nk[2] - 0.10, Q[:, 2]))
    bl_lo = cloth_hidden(lowpoly.decimate(blouse, 1500, B), [ca_lo])
    col = gear.turn_collar([b], J, stand=0.014, fall=0.034, spread=0.026, over=[blouse, ca], name="blousecollar")
    M = face.marks(b, J)
    gl = gear.spectacles(b, M, J, "oversize", 0.0255, 0.0215, 0.0022, 0.0028, out=0.018, down=0.006, slide=0.003, n=16)
    mid, d = gear.necklace([blouse, b, col], J, 0.085, neck=0.064, low=0.020, offset=0.0045, n=48, first=-0.45)
    pearls = gear.beads("pearls", mid, 0.0043, 44, 5)
    props.copy_weights(pearls, [b], k=5)
    skin = skin_on(b, J, [ca_lo, tr_lo, sh_lo, bl_lo], keep=neck_front(J, 0.06, 0.10))
    finish(cid, J, T, P, skin, [("cardigan", ca_lo, [ca], 1.0), ("blouse", bl_lo, [blouse], 0.9), ("blousecollar", col, None, 0.9), ("trousers", cloth_hidden(tr_lo, [ca_lo]), [tr], 0.8), ("shoes", sh_lo, [sh], 0.9), ("glasses", gl, None, 1.6), ("pearls", pearls, None, 0.9)], cover=[ca])


# ================================================================ Dale
def geo_dale(cid="dale"):
    P, J, T = person(cid, ("shirt", "shirts02:elvs_male_shirt_tie_tucked1"), ("trousers", "pants02:elvs_male_trouser"), ("shoes", "makehuman_system_assets:shoes02"))
    b = P["body"]
    hem = P["trousers"].co[:, 2].min()
    sh_lo, sh = shoes_on(P, "shoes", hem, 1500)
    tr_lo, tr = trousers_on(P, J, shoes=sh, tris=3400, grow=0.045)
    st_lo, st = as_is(P["shirt"], 5800, 1)
    hz = J["Hips"][2]
    flat = [pieces(st)[0], pieces(tr)[0]]  # without tie, belt loops, buckle
    print("  shirt pieces", [(len(x.lt), np.round(x.co.min(0), 2), np.round(x.co.max(0), 2)) for x in pieces(st)[:6]], "trousers", [len(x.lt) for x in pieces(tr)[:6]])
    ap = gear.apron(flat, J, J["UpperChest"][2] + 0.035, hz + 0.075, J["LeftLowerLeg"][2] + 0.115)
    ap_hi = lowpoly.subdivide(ap, B, 1)
    # folds that fall from the waist
    u, v = ap_hi.extra["au"], ap_hi.extra["av"]
    ap_hi.co[:, 1] += 0.006 * smoothstep(0.42, 0.85, v) * (np.sin(u * 9.0 + 0.8) + 0.5 * np.sin(u * 17 + 2.0)) + 0.0025 * nz.fbm(ap_hi.co, 9, 2, 0.5, 4)
    ap_hi = iron(hero.outside(ap_hi, flat[:1], 0.006), lambda Q: 0.9 * smoothstep(0.17, 0.12, np.abs(Q[:, 2] - hz - 0.05)), 45)
    top_ = lambda Q: Q[:, 2] > J["UpperChest"][2] - 0.02  # the tie goes under the bib
    r = hero.outside(ap_hi.copy(), [st], 0.004, 5)
    ap_hi.co = np.where(top_(ap_hi.co)[:, None], r.co, ap_hi.co)
    ap_hi = iron(ap_hi, lambda Q: 0.5 * top_(Q), 3)
    ap_lo = lowpoly.decimate(ap_hi, 2400, B)
    def under(Q):  # well inside of the apron's outline, in front
        z = Q[:, 2]
        wide = np.interp(z, [hz - 0.20, hz + 0.075, hz + 0.115, J["UpperChest"][2] + 0.035], [0.20, 0.165, 0.150, 0.088]) - 0.018
        return (np.abs(Q[:, 0]) < wide) & (z < J["UpperChest"][2] + 0.008) & (Q[:, 1] > J["Hips"][1] + 0.05)
    st_lo, tr_lo = select(st_lo, vmask=~under(st_lo.co)), select(tr_lo, vmask=~(under(tr_lo.co) & (tr_lo.co[:, 2] > hz - 0.05)))
    # neck strap and waist tie
    top = J["UpperChest"][2] + 0.035
    e = ap_hi.co[(ap_hi.extra["av"] < 0.02) & (np.abs(ap_hi.extra["au"]) > 0.95)]
    y = e[:, 1].mean()
    c = np.array([0, J["Neck"][1] - 0.055, J["Neck"][2] + 0.030])
    straps = []
    for sg in (-1, 1):
        q = [np.array([sg * 0.108, y + 0.002, top - 0.012])]
        for t in np.linspace(0.12, 1.0, 9):
            a = t * np.pi / 2
            x = sg * (0.108 * (1 - t) ** 0.6 * 0.75 + 0.075 * np.cos(a) ** 0.7)
            yy = (1 - t) ** 1.2 * (y - 0.02) + (1 - (1 - t) ** 1.2) * c[1]
            zz = np.interp(t, [0, 0.35, 0.6, 0.85, 1.0], [top, J["Neck"][2] + 0.005, J["Neck"][2] + 0.040, J["Neck"][2] + 0.034, c[2]])
            q.append(np.array([x, yy, zz]))
        straps.append(np.array(q))
    from lib.atlas import HighPart
    H = HighPart(st)
    rib = []
    for q in straps:
        path = np.array([np.stack([np.interp(np.linspace(0, len(q) - 1, 18), np.arange(len(q)), q[:, k])]) for k in range(3)])[:, 0].T
        i, bb, _ = H.lookup(path, norm(path - (J["Neck"] - [0, 0, 0.10])), 14, 0.02)
        sp = np.einsum("nkc,nk->nc", np.stack([H.A[i], H.B[i], H.C[i]], 1), bb)
        nn = H.normal(i, bb)
        near = np.linalg.norm(path - sp, axis=1) < 0.09
        path = np.where(near[:, None], sp + nn * 0.004, path)
        for _ in range(3):
            path[1:-1] = 0.25 * path[:-2] + 0.5 * path[1:-1] + 0.25 * path[2:]
        r = hero.outside(gear.ribbon("straps", path, nn, 0.024, closed=False), [st], 0.003)
        rib.append(r)
    waist = hero.ring_profile("straps", [st, tr], [0, J["Hips"][1] + 0.01, hz + 0.070], (0, 0, 1), [(0.012, 0.002), (0.012, 0.0036), (-0.012, 0.0036), (-0.012, 0.002)], n=34)
    waist.extra = {}
    for r in rib:
        r.extra = {}
    straps = props.copy_weights(props.merge("straps", *rib, waist), [st, tr], k=5)
    M = face.marks(b, J)
    gl = gear.spectacles(b, M, J, "square", 0.0250, 0.0175, 0.0024, 0.0032, out=0.018, down=0.005, slide=0.005, n=16)
    skin = skin_on(b, J, [st_lo, tr_lo, sh_lo], keep=neck_front(J, 0.05, 0.10))
    finish(cid, J, T, P, skin, [("shirt", cloth_hidden(st_lo, [ap_lo]), [st], 1.0), ("trousers", cloth_hidden(tr_lo, [ap_lo, st_lo]), [tr], 0.8), ("apron", ap_lo, [ap_hi], 1.0), ("straps", straps, None, 0.8), ("shoes", sh_lo, [sh], 0.8), ("glasses", gl, None, 1.6)], cover=[st])


if __name__ == "__main__":
    mh.init()
    for i in sys.argv[sys.argv.index("--") + 1:]:
        t = time.time()
        print("==", i, flush=True)
        globals()["geo_" + i]()
        print(i, "geometry done in %.0fs" % (time.time() - t), flush=True)
