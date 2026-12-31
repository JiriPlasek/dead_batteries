"""The players' clips (venv): python hero_anim.py  ->  game/assets/characters/humans/anim_library.glb, .json"""
import json
import pathlib
import pickle
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hero_move import *  # noqa
from lib import skel

CLIPS = {}
F0 = lambda k, f: (f,) + tuple(k)


def clip(fn):
    CLIPS[fn.__name__[2:]] = fn
    return fn


class Out:
    def __init__(self, c, loop=False, events=(), **info):
        self.c = Clip(untwist(c.q, GUARD.c.q[0]), c.p)
        self.loop, self.events, self.info = loop, list(events), info
        self.seconds = (len(c) - 1) / 30


GUARD = guard()
FL, FR = tuple(F_L), tuple(F_R)
LEGS = [a + b for a in SG for b in ("UpperLeg", "LowerLeg", "Foot", "Toes")]
HEAD0 = tuple(G_HEAD)
TENSE = dict(Spine=.5, Chest=.5, Head=.7, LeftUpperArm=.8, RightUpperArm=.8, LeftHand=1.0, RightHand=1.0)
KNOCK = dict(Spine=(2, 0, 0), Chest=(2, 0, 0), Head=(-3, 0, 0))
# from where the blows land to the middle of the man who takes them (he stands in his guard)
FACE, CHIN, JAW, THIGH = .32, .29, .25, .17


def step(d, hips, rot, spine, head, jaw=0, L=G_L, R=G_R, **kw):
    """A guard moved forward by d (the feet are given on their own)."""
    f = lambda a: ((a[0][0], a[0][1] + d, a[0][2]), *a[1:]) if len(a) < 5 else a
    return guard(V(*hips) + (0, d, 0), rot, spine, head, jaw, f(L), f(R), **kw)


hd = lambda n, t, l=0: (HEAD0[0] + n, HEAD0[1] + t, HEAD0[2] + l)


def fists(c, at=None):
    """Loose hands that close hard at the blow."""
    for s in SG:
        k = [(0, "fist")]
        grip(c, s, k + [(len(c) - 1, "fist")])
    return c


# ================================================================ fight: standing and moving
@clip
def c_fight_idle():
    n = 48
    w = 2 * np.pi * np.arange(n + 1) / n
    ps = []
    for a in w:
        b = .5 - .5 * np.cos(2 * a)  # two bounces per loop, the weight goes from one foot to the other
        x = np.sin(a)
        ps.append(guard((.014 * x, .012 * np.sin(a + .9), -.020 * b), (1.5 * b, 3.0 * x, -1.2 * x), (1.5 * np.sin(2 * a - .8), -2.5 * np.sin(a - .5), 1.5 * x), (-2.0 * b, -.5 * x, -1.0 * x),
                        L=((-.115 + .012 * np.sin(a - .4), .425 + .022 * np.sin(2 * a - 1.0), 1.365 - .016 * b + .010 * np.cos(2 * a - .6)), *G_L[1:]),
                        R=((G_R[0][0] + .010 * np.sin(a - .7), G_R[0][1] + .014 * np.sin(2 * a - 1.5), G_R[0][2] - .016 * b + .008 * np.cos(2 * a - 1.2)), *G_R[1:]),
                        FL=F_L + V(0, 0, 0, 5 * b, 0), FR=F_R + V(0, 0, 0, 9 * (1 - b) - 3, 0)).c)
    return Out(loopfix(Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps]))), loop=True)


def shuffle(n, step, d, first, lift=.045):
    """Boxer's steps on the spot: the foot on the side of the travel goes first, the other one follows, they never cross.
    d: direction of travel (x, y), step: metres per loop."""
    d = np.asarray(d, float)
    t = np.arange(n + 1) / n
    W = {first: (.02, .36), "Right" if first == "Left" else "Left": (.44, .80)}
    tr = {}
    for s, (a, b) in W.items():
        st = 1 - (b - a)
        u = (t - b) % 1.0  # 0 = lands
        half, m = step * st / 2, step * (1 - st)
        v = np.clip((u - st) / (1 - st), 0, 1)
        h = (2 * v ** 3 - 3 * v ** 2 + 1) * -half + (v ** 3 - 2 * v ** 2 + v) * -m + (-2 * v ** 3 + 3 * v ** 2) * half + (v ** 3 - v ** 2) * -m
        y = np.where(u < st, half - step * u, h)
        up = np.where(u < st, 0, lift * np.sin(np.pi * v))
        k = np.repeat((F_L if s == "Left" else F_R)[None], n + 1, 0).copy()
        k[:, :2] += y[:, None] * d
        k[:, 2] = up
        k[:, 3] = k[:, 3] + np.where(u < st, 10 * smoothstep(st * .6, st, u), 10 * (1 - v)) + (4 if s == "Right" else 0)
        tr[s] = k
    w = 2 * np.pi * t
    ps = []
    for i, a in enumerate(w):
        push, dip = np.sin(a - .6), .5 - .5 * np.cos(2 * a - 1.0)
        ps.append(guard((*(d * .022 * push), -.018 * dip), (3 * d[1] * push, 3 * np.sin(a), 4 * d[0] * push), (2 * np.sin(2 * a - 1), -2 * np.sin(a - .4), 0), (-3 * d[1] * push - 1.5 * dip, 0, -2 * d[0] * push),
                        L=((-.115 + .010 * np.sin(a), .425 + .020 * np.sin(2 * a - 1.4), 1.365 - .014 * dip), *G_L[1:]), R=((G_R[0][0] + .010 * np.sin(a - .5), G_R[0][1] + .014 * np.sin(2 * a - 1.9), G_R[0][2] - .014 * dip), *G_R[1:]),
                        FL=tr["Left"][i], FR=tr["Right"][i]).c)
    c = loopfix(Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps])))
    return Out(c, loop=True, metres_per_cycle=step, direction=[round(float(d[0]), 2), round(float(-d[1]), 2)])


@clip
def c_fight_walk_f():
    return shuffle(20, .62, (0, 1), "Left")


@clip
def c_fight_walk_b():
    return shuffle(20, .56, (0, -1), "Right")


@clip
def c_fight_walk_l():
    return shuffle(20, .54, (-1, 0), "Left")


@clip
def c_fight_walk_r():
    return shuffle(20, .54, (1, 0), "Right")


# ================================================================ fight: blows
# where the other one's chin is: a little to our left, because his head is over his own right side
def strike(keys, L, R, at, what, body, side, look_=None, jaw=(3, 8), grips=None, **kw):
    n = keys[-1][0] + 1
    c = play(keys, n)
    if look_:
        look(c, look_)
    bite(c, [(0, 0), (max(at - jaw[0], 1), 4), (at, jaw[1], "!"), (at + 5, jaw[1] * .5), (n - 1, 0)])
    for s, g in (grips or {}).items():
        grip(c, s, g)
    ring(c, at, KNOCK, .5, T=5, tau=3)
    c = stand(c, L, R, **kw)
    p = knuckles(c, side)[at] if side else forehead(c)[at]
    return Out(c, events=[(at, what, p)], reach_m=round(float(p[1]) + body, 2))


def knuckles(c, side):
    """Middle of the fist's front."""
    Q, P = c.world(SK)
    a, b = I[side + "IndexIntermediate"], I[side + "RingIntermediate"]
    return .5 * (P[:, a] + P[:, b])


def forehead(c):
    Q, P = c.world(SK)
    h = I["Head"]
    return P[:, h] + q_rot(q_mul(Q[:, h], q_inv(CQ[h])), np.broadcast_to(V(0, .115, .125), (len(c), 3)))


@clip
def c_jab_l():
    a = guard((0, -.018, -.012), (1, 6, 0), (2, 6, 0), (0, -10, 0), L=((-.130, .385, 1.345), *G_L[1:]))
    b = guard((.005, .100, -.030), (0, -20, 0), (0, -16, 0), (2, 36, 4), L=((-.070, .790, 1.425), (-.7, 0, -1), 2, (.25, 0, -1)), R=((.035, .138, -.112), (.35, -.3, -1), 6, (-.9, .1, -.1), "head"), shrug=(14, 8))
    d = guard((.005, .104, -.030), (0, -21, 0), (0, -17, 0), (2, 38, 4), L=((-.066, .800, 1.420), (-.7, 0, -1), 2, (.25, 0, -1)), R=((.035, .138, -.112), (.35, -.3, -1), 6, (-.9, .1, -.1), "head"), shrug=(14, 8))
    e = guard((.003, .050, -.022), (1, -6, 0), (0, -5, 0), (0, 11, 2), L=((-.110, .470, 1.370), *G_L[1:]), R=((.028, .140, -.118), *G_R[1:], "head"))
    L = [F0(FL, 0), F0(FL, 1), (3, -.100, .270, .030, 0, -14), (5, -.095, .325, 0, 0, -14, "!"), (9, -.095, .325, 0, 0, -14), (13, -.100, .250, .025, 4, -15), (16, *FL, "!"), (17, *FL)]
    R = [F0(FR, 0), (5, .135, -.205, 0, 34, -46), (9, .135, -.205, 0, 30, -46), (17, *FR)]
    return strike([(0, GUARD), (2, a), (5, b, "!"), (7, d), (11, e), (17, GUARD)], L, R, 5, "left fist lands", FACE, "Left")


@clip
def c_cross_r():
    a = guard((.022, -.045, -.022), (1, -10, 2), (0, -8, 2), (0, 16, 0), R=((.180, .200, 1.345), (.5, -.6, -1), 6, (-.9, .1, -.1)), L=((-.120, .430, 1.370), *G_L[1:]))
    b = guard((-.030, .125, -.042), (5, 46, -3), (0, 24, -6), (4, -66, -5), R=((-.035, .815, 1.415), (.7, 0, -1), 2, (-.25, 0, -1)), L=((-.118, .128, -.100), (-.4, -.3, -1), 6, (.9, .1, -.2), "head"), shrug=(6, 16))
    d = guard((-.034, .135, -.046), (6, 49, -3), (1, 26, -6), (4, -70, -5), R=((-.045, .825, 1.395), (.7, 0, -1), 2, (-.25, 0, -1)), L=((-.115, .125, -.102), (-.4, -.3, -1), 6, (.9, .1, -.2), "head"), shrug=(6, 16))
    e = guard((-.010, .060, -.032), (2, 18, -1), (0, 10, -3), (2, -26, -2), R=((.080, .440, 1.350), (.4, -.2, -1), 6, (-.9, .1, -.2)), L=((-.155, .165, -.088), *G_L[1:], "head"))
    L = [F0(FL, 0), F0(FL, 3), (5, -.100, .260, .022, 0, -14), (7, -.095, .300, 0, 0, -12, "!"), (12, -.095, .300, 0, 0, -12), (17, -.100, .240, .020, 4, -15), (20, *FL, "!"), (22, *FL)]
    R = [F0(FR, 0), F0(FR, 3), (7, .135, -.180, 0, 56, -6, "!"), (11, .135, -.180, 0, 54, -8), (18, .135, -.200, .006, 24, -42), (22, *FR)]
    return strike([(0, GUARD), (3, a), (7, b, "!"), (9, d), (14, e), (22, GUARD)], L, R, 7, "right fist lands", FACE, "Right", jaw=(3, 14))


@clip
def c_hook_l():
    a = step(.03, (-.045, 0, -.060), (4, 24, -6), (4, 8, -7), (-3, -28, 6), L=((-.345, .165, 1.225), (-1, -.5, -.35), 10, (.3, .6, -.6)), R=((.055, .132, -.115), *G_R[1:], "head"))
    b = step(.16, (.000, .045, -.035), (0, -14, 2), (-8, -12, 4), (4, 26, -4), L=((-.215, .505, 1.405), (-1, -.15, .20), 10, (.35, -.80, -.45)), R=((.058, .128, -.108), (.35, -.3, -1), 6, (-.9, .1, -.1), "head"), shrug=(20, 8))
    d = step(.16, (.020, .040, -.042), (2, -34, 4), (-6, -24, 6), (4, 58, -4), L=((.065, .500, 1.420), (-.9, .3, .10), 16, (.1, -1, -.35)), R=((.072, .114, -.106), (.35, -.3, -1), 6, (-.9, .1, -.1), "head"), shrug=(18, 8))
    e = step(.07, (.010, .010, -.025), (2, -12, 1), (0, -9, 1), (0, 20, 0), L=((-.050, .450, 1.375), (-.5, -.1, -1), 8, (.8, -.3, -.3)), R=((.040, .137, -.116), *G_R[1:], "head"))
    L = [F0(FL, 0), (2, -.105, .205, 0, 6, -12), (5, -.115, .290, .030, 2, -8), (8, -.115, .365, 0, 14, -30, "!"), (11, -.110, .365, 0, 40, -60), (15, -.110, .365, 0, 36, -52), (20, -.105, .280, .025, 8, -22), (24, *FL, "!"), (26, *FL)]
    R = [F0(FR, 0), (5, .135, -.205, 0, 12, -48), (10, .135, -.140, 0, 30, -56), (16, .135, -.130, 0, 26, -56), (22, .135, -.175, .010, 22, -52), (26, *FR)]
    return strike([(0, GUARD), (5, a), (9, b, "!"), (12, d), (19, e), (26, GUARD)], L, R, 9, "left hook lands", JAW, "Left", jaw=(3, 12))


@clip
def c_hook_r():
    a = step(.0, (.050, -.045, -.055), (3, -20, 5), (2, -14, 7), (-2, 32, -4), R=((.430, -.040, 1.245), (1, -.6, -.35), 10, (-.3, .6, -.6)), L=((-.270, .320, -.040), *G_L[1:], "head"))
    b = step(.13, (-.020, .060, -.045), (0, 50, -2), (-6, 24, -3), (4, -70, 0), R=((.030, .600, 1.425), (1, -.20, .25), 10, (-.40, -.80, -.45)), L=((-.120, .124, -.105), (-.4, -.3, -1), 6, (.9, .1, -.2), "head"), shrug=(6, 22))
    d = step(.13, (-.040, .060, -.055), (3, 66, -3), (-2, 32, -6), (3, -92, 1), R=((-.225, .555, 1.395), (.9, .35, .15), 18, (-.1, -1, -.35)), L=((-.115, .118, -.108), (-.4, -.3, -1), 6, (.9, .1, -.2), "head"), shrug=(6, 20))
    e = step(.06, (-.012, .030, -.034), (3, 24, -2), (2, 12, -3), (0, -34, 2), R=((.050, .430, 1.330), (.5, 0, -1), 8, (-.9, -.2, -.2)), L=((-.160, .165, -.090), *G_L[1:], "head"))
    L = [F0(FL, 0), F0(FL, 4), (7, -.105, .285, .030, 0, -12), (10, -.100, .360, 0, 0, -8, "!"), (16, -.100, .360, 0, 0, -8), (21, -.102, .280, .025, 6, -14), (25, *FL, "!"), (27, *FL)]
    R = [F0(FR, 0), F0(FR, 5), (10, .135, -.150, 0, 56, 4, "!"), (16, .135, -.140, 0, 58, 8), (23, .135, -.185, .010, 26, -38), (27, *FR)]
    return strike([(0, GUARD), (6, a), (10, b, "!"), (13, d), (20, e), (27, GUARD)], L, R, 10, "right hook lands", JAW, "Right", jaw=(3, 16))


@clip
def c_uppercut():
    a = step(.08, (.055, -.020, -.130), (7, -8, 6), (8, -8, 10), (-8, 14, -6), R=((.105, .190, -.165), (.5, -1, -.3), 6, (-.35, .35, .9), "shoulder"), L=((-.300, .250, -.010), *G_L[1:], "head"))
    b = step(.19, (-.025, .060, .010), (-4, 40, -4), (-12, 20, -6), (6, -58, 0), R=((-.085, .515, 1.345), (.45, -.3, -1), 4, (-.15, -1, .10)), L=((-.122, .134, -.120), (-.4, -.3, -1), 6, (.9, .1, -.2), "head"), shrug=(6, 16))
    d = step(.19, (-.030, .055, .035), (-8, 48, -4), (-20, 24, -6), (6, -70, 0), R=((-.095, .420, 1.625), (.45, 0, -1), 4, (-.15, -1, .05)), L=((-.122, .130, -.125), (-.4, -.3, -1), 6, (.9, .1, -.2), "head"), shrug=(6, 20))
    e = step(.08, (-.010, .025, -.020), (0, 16, -1), (-2, 8, -2), (0, -22, 0), R=((.060, .165, -.090), (.4, -.1, -1), 6, (-.8, -.4, 0), "head"), L=((-.165, .165, -.095), *G_L[1:], "head"))
    L = [F0(FL, 0), (3, -.105, .280, .030, 0, -14), (5, -.105, .385, 0, 0, -12, "!"), (10, -.105, .385, 0, 8, -10), (16, -.105, .385, 0, 6, -10), (22, -.103, .290, .025, 6, -14), (26, *FL, "!"), (28, *FL)]
    R = [F0(FR, 0), (3, .135, -.205, 0, 24, -46), (6, .135, -.150, .015, 26, -40), (10, .135, -.090, 0, 62, -4, "!"), (16, .135, -.090, 0, 62, -4), (23, .135, -.170, .012, 28, -38), (28, *FR)]
    return strike([(0, GUARD), (5, a), (10, b, "!"), (13, d), (20, e), (28, GUARD)], L, R, 10, "uppercut lands", CHIN, "Right", jaw=(3, 16))


def wound(k=0.0):
    """Everything he has got, drawn back behind the ear."""
    return guard((.050, -.120 - .010 * k, -.075 - .006 * k), (-4 - k, -30 - 2 * k, 6), (-14 - 2 * k, -24 - 2 * k, 8), (6, 58 + 4 * k, -8), 6, R=((.500, -.250 - .015 * k, 1.425 + .010 * k), (.8, -.8, -.5), 20, (-.4, .8, -.3)),
                 L=((-.170, .560, 1.330), (-.8, -.2, -.8), (.10, 1, .25), (.45, 0, -1)), lh="claw", FL=(-.110, .240, 0, 6, -14), FR=(.150, -.230, 0, 4, -64), shrug=(8, 14))


CHARGE = wound(1.0)


@clip
def c_heavy_charge():
    n = 46
    a = guard((.030, -.060, -.050), (0, -16, 3), (-4, -12, 4), (2, 30, -4), 3, R=((.330, .000, 1.300), (.8, -.8, -.6), 10, (-.6, .6, -.3)), L=((-.150, .520, 1.350), (-.6, -.2, -.9), (.05, 1, .3), (.6, 0, -1)), lh="open", FL=(-.108, .225, 0, 3, -15), FR=(.145, -.220, 0, 8, -58))
    c = play([(0, GUARD), (6, a), (13, wound(0)), (21, CHARGE), (n - 1, CHARGE)], n)
    f = np.arange(n)
    # 0.7 s to 1.5 s is the hold, and it loops
    w = smoothstep(12, 21, f)
    e = np.zeros((n, 3))
    r = np.random.default_rng(3)
    k = r.normal(size=(24, 3))
    k = np.stack([gaussian_filter1d(k[:, i], .8, mode="wrap") for i in range(3)], -1)
    e = (k / k.std())[(f - 21) % 24]
    for b, v in TENSE.items():
        c.rot(b, e * v * w[:, None] * .8)
        e = np.roll(e, 5, 0) if False else e[:, [1, 2, 0]]
    c.p[:, 2] += .004 * w * np.sin(2 * np.pi * (f - 21) / 12)
    bite(c, [(0, 0), (14, 6), (22, 10), (n - 1, 10)])
    c = stand(c, [F0(FL, 0), (13, -.110, .240, 0, 6, -14), (n - 1, -.110, .240, 0, 6, -14)], [F0(FR, 0), (13, .150, -.230, 0, 4, -64), (n - 1, .150, -.230, 0, 4, -64)])
    return Out(c, hold=[.7, 1.5], note="0 to 0.7 s draws back, 0.7 to 1.5 s trembles and loops; heavy_release starts from there")


@clip
def c_heavy_release():
    b = guard((-.045, .290, -.080), (-3, 54, 0), (-12, 30, 0), (14, -84, 0), R=((-.085, .845, 1.420), (.8, .1, -.6), 4, (-.40, -.2, -1)), L=((-.350, .080, 1.140), (-.8, -.8, -.3), 6, (.8, .1, -.5)), shrug=(4, 24))
    d = guard((-.070, .260, -.150), (24, 72, -6), (16, 38, -8), (-8, -108, 0), R=((-.330, .740, .960), (.7, .6, -.2), 14, (-.4, -.9, -.3)), L=((-.380, -.020, 1.060), (-.6, -.9, -.2), 6, (.8, .1, -.5)), shrug=(4, 14))
    d2 = guard((-.070, .255, -.155), (25, 73, -6), (17, 38, -8), (-10, -108, 0), R=((-.330, .720, .940), (.7, .6, -.2), 14, (-.4, -.9, -.3)), L=((-.380, -.010, 1.050), (-.6, -.9, -.2), 6, (.8, .1, -.5)), shrug=(4, 14))
    e = guard((-.030, .120, -.070), (9, 30, -2), (6, 14, -3), (-4, -42, 0), R=((.080, .195, -.170), (.5, 0, -1), 8, (-.9, -.1, -.3), "head"), L=((-.195, .155, -.140), (-.4, -.3, -1), 6, (.9, .1, -.2), "head"))
    L = [(0, -.110, .240, 0, 6, -14), (2, -.110, .330, .050, -6, -12), (5, -.105, .470, 0, 0, -8, "!"), (15, -.105, .470, 0, 0, -8), (21, -.105, .320, .040, 8, -12), (26, *FL, "!"), (30, *FL)]
    R = [(0, .150, -.230, 0, 4, -64), (5, .140, -.150, 0, 58, 2, "!"), (15, .140, -.140, 0, 60, 6), (22, .138, -.180, .012, 30, -30), (28, *FR), (30, *FR)]
    o = strike([(0, CHARGE), (5, b, "!"), (9, d), (14, d2), (21, e), (30, GUARD)], L, R, 5, "the big one lands", FACE, "Right", jaw=(3, 26), grips=dict(Left=[(0, "claw"), (5, "fist", "!"), (30, "fist")]))
    return o


@clip
def c_kick_low():
    n = 31
    q = lambda yaw, pitch: q_mul(q_exp(V(0, 0, np.radians(yaw))), q_mul(q_exp(V(np.radians(pitch), 0, 0)), CQ[I["RightFoot"]]))
    st = lambda yaw, h=0: (-.120, .310, 0, h, yaw)

    def leg(p, a, pole, rot):
        return p.ankle("Right", a, pole, rot)
    a = leg(step(.09, (-.060, .010, -.015), (0, 10, -4), (0, -6, 4), (2, 0, 0), R=((.200, .220, 1.330), (.4, -.4, -1), 6, (-.9, .1, -.1)), L=((-.130, .400, 1.370), *G_L[1:]), FL=st(4), FR=None), (.215, .100, .390), (.7, .6, .4), q(-30, -46))
    b = leg(step(.11, (-.075, .040, .005), (-14, 62, -10), (-2, -28, 8), (10, -34, 0), R=((.420, -.130, 1.080), (.5, -1, -.1), 6, (-.6, .3, -.6)), L=((-.170, .360, 1.390), (-.4, -.2, -1), 6, (.85, .1, -.25)), FL=st(52, 12), FR=None), (-.005, .905, .550), (.75, .15, .75), q(62, -58))
    d = leg(step(.11, (-.080, .035, .000), (-12, 80, -10), (-2, -36, 8), (10, -44, 0), R=((.400, -.200, 1.060), (.5, -1, -.1), 6, (-.6, .3, -.6)), L=((-.170, .350, 1.380), (-.4, -.2, -1), 6, (.85, .1, -.25)), FL=st(62, 14), FR=None), (-.330, .750, .500), (.55, .5, .8), q(92, -56))
    e = leg(step(.09, (-.055, .015, -.010), (-3, 28, -4), (0, -12, 3), (3, -14, 0), R=((.240, .150, 1.280), (.4, -.4, -1), 6, (-.9, .1, -.1)), L=((-.140, .400, 1.370), *G_L[1:]), FL=st(20, 4), FR=None), (.150, .180, .330), (.6, .7, .3), q(0, -40))
    c = play([(0, GUARD), (5, a), (10, b, "!"), (13, d), (19, e), (n - 1, GUARD)], n)
    bite(c, [(0, 0), (7, 4), (10, 14, "!"), (16, 5), (n - 1, 0)])
    f = np.arange(n)
    wr = np.maximum(smoothstep(4, 1, f), smoothstep(22, 25, f))
    c = stand(c, [F0(FL, 0), (2, -.110, .260, .025, 0, -8), (5, *st(4), "!"), (10, *st(52, 12)), (13, *st(62, 14)), (19, *st(20, 4)), (24, -.115, .270, .020, 6, -4), (28, *FL, "!"), (n - 1, *FL)],
              [F0(FR, 0), (4, .150, -.100, .080, 20, -46), (21, .140, -.020, .060, 20, -40), (25, *FR, "!"), (n - 1, *FR)], wr=wr)
    P = c.world(SK)[1]
    p = P[10, I["RightFoot"]] * .72 + P[10, I["RightLowerLeg"]] * .28
    return Out(c, events=[(10, "right shin lands", p)], reach_m=round(float(p[1]) + THIGH, 2))


@clip
def c_headbutt():
    a = guard((-.010, -.065, -.025), (-5, 14, 0), (-24, 4, 0), (-16, -14, 0), L=((-.215, .350, 1.215), (-.5, -.7, -.6), 6, (.8, .1, -.3)), R=((.215, .270, 1.190), (.5, -.7, -.6), 6, (-.8, .1, -.3)))
    b = guard((-.040, .300, .010), (6, 30, 0), (0, -8, 0), (28, -19, 0), L=((-.360, .290, 1.000), (-.6, -1, .1), 4, (.8, .1, -.4)), R=((.280, .260, .985), (.6, -1, .1), 4, (-.8, .1, -.4)))
    d = guard((-.040, .310, -.005), (8, 31, 0), (4, -8, 0), (33, -20, 0), L=((-.365, .270, .985), (-.6, -1, .1), 4, (.8, .1, -.4)), R=((.285, .240, .970), (.6, -1, .1), 4, (-.8, .1, -.4)))
    e = guard((-.015, .095, -.028), (2, 10, 0), (-4, -2, 0), (2, -6, 2), L=((-.190, .390, 1.240), *G_L[1:]), R=((.170, .320, 1.230), *G_R[1:]))
    L = [F0(FL, 0), F0(FL, 5), (8, -.100, .300, .035, -4, -12), (10, -.095, .455, 0, 0, -8, "!"), (15, -.095, .455, 0, 0, -8), (21, -.100, .320, .035, 6, -12), (25, *FL, "!"), (27, *FL)]
    R = [F0(FR, 0), (5, .135, -.205, 0, 8, -50), (10, .135, -.160, 0, 54, -30, "!"), (15, .135, -.150, 0, 52, -30), (22, .135, -.200, .008, 26, -44), (27, *FR)]
    return strike([(0, GUARD), (6, a), (10, b, "!"), (13, d), (19, e), (27, GUARD)], L, R, 10, "forehead lands", FACE, None, jaw=(3, 4))


# ================================================================ fight: defence and damage
@clip
def c_block():
    n = 25
    L, R = ((-.100, .165, .035), (-.25, .10, -1), 0, (.35, -1, 0), "head"), ((.082, .170, .025), (.30, .10, -1), 0, (-.35, -1, 0), "head")
    b = guard((0, -.030, -.060), (4, 6, 0), (10, -2, 0), (22, -4, 0), L=L, R=R, shrug=(16, 16))
    c = play([(0, GUARD), (4, b, "!"), (15, b), (n - 1, GUARD)], n)
    bite(c, [(0, 0), (n - 1, 0)])
    shiver(c, [(0, 0), (4, .6), (15, .5), (20, 0), (n - 1, 0)], TENSE, .5, 5)
    return Out(stand(c, FL, FR), hold=[.133, .5], note="0.13 to 0.5 s is the closed guard; freeze or slow it there while the button is held")


def slip(b, d, L=None, R=None, n=17):
    c = play([(0, GUARD), (4, b, "!"), (8, d), (n - 1, GUARD)], n)
    return Out(stand(c, L or FL, R or FR), invulnerable=[.07, .33])


@clip
def c_dodge_l():
    k = dict(L=((-.200, .195, -.080), *G_L[1:], "head"), R=((.045, .138, -.120), *G_R[1:], "head"))
    b = guard((-.090, -.005, -.105), (5, 8, -9), (6, -4, -22), (-4, -2, -2), **k)
    d = guard((-.095, -.002, -.112), (6, 8, -9), (7, -4, -23), (-5, -2, -2), **k)
    return slip(b, d, L=[F0(FL, 0), (4, -.185, .190, 0, 0, -12, "!"), (9, -.185, .190, 0, 0, -12), (13, -.130, .200, .020, 6, -14), (15, *FL), (16, *FL)])


@clip
def c_dodge_r():
    k = dict(L=((.100, .420, 1.235), *G_L[1:]), R=((.330, .250, 1.220), *G_R[1:]))
    b = guard((.080, -.020, -.105), (5, -10, 8), (6, -8, 20), (-4, 16, 2), **k)
    d = guard((.085, -.018, -.112), (6, -10, 8), (7, -8, 21), (-5, 16, 2), **k)
    return slip(b, d, R=[F0(FR, 0), (4, .220, -.200, 0, 12, -52, "!"), (9, .220, -.200, 0, 12, -52), (13, .165, -.205, .020, 20, -50), (15, *FR), (16, *FR)])


@clip
def c_dodge_b():
    k = dict(L=((-.200, .265, -.050), *G_L[1:], "head"), R=((.080, .215, -.070), (.9, -.2, -.6), 6, (-.9, .1, -.1), "head"))
    b = guard((.010, -.160, -.045), (-13, 0, 0), (-32, 0, 0), (28, 0, 0), **k)
    d = guard((.010, -.170, -.053), (-14, 0, 0), (-34, 0, 0), (30, 0, 0), **k)
    return slip(b, d, L=[F0(FL, 0), (4, -.105, .200, 0, -8, -16), (9, -.105, .200, 0, -8, -16), (14, *FL), (16, *FL)], R=[F0(FR, 0), (2, .140, -.290, .030, 20, -50), (4, .145, -.370, 0, 8, -52, "!"), (9, .145, -.370, 0, 8, -52), (12, .140, -.280, .030, 22, -50), (15, *FR, "!"), (16, *FR)])


@clip
def c_hit_head_l():
    """Hit on the left cheek: the head goes to his right."""
    n = 17
    a = guard((.030, -.035, -.015), (-3, -10, 5), (-8, -14, 12), (-10, -34, 20), L=((-.130, .400, 1.250), *G_L[1:]), R=((.280, .230, 1.240), (.6, -.4, -1), 6, (-.8, .1, -.2)), shrug=(10, 0))
    b = guard((.040, -.045, -.030), (0, -8, 4), (4, -10, 9), (2, -18, 12), L=((-.120, .410, 1.260), *G_L[1:]), R=((.260, .250, 1.230), (.6, -.4, -1), 6, (-.8, .1, -.2)))
    c = play([(0, GUARD), (2, a, "!"), (6, b), (n - 1, GUARD)], n)
    look(c, [(0, *HEAD0), (2, *hd(-6, -48, 24), "!"), (4, *hd(-2, -40, 20)), (9, *hd(4, -8, 4)), (n - 1, *HEAD0)])
    bite(c, [(0, 0), (2, 18, "!"), (6, 10), (n - 1, 0)])
    return Out(stand(c, FL, FR))


@clip
def c_hit_head_r():
    n = 17
    a = guard((-.040, -.030, -.015), (-3, 14, -5), (-8, 14, -12), (-10, 20, -20), L=((-.230, .370, 1.250), (-.4, -.2, -1), 6, (.85, .1, -.25)), R=((.080, .270, 1.230), *G_R[1:]), shrug=(0, 10))
    b = guard((-.046, -.040, -.030), (0, 10, -4), (4, 10, -9), (2, 8, -12), L=((-.210, .380, 1.250), (-.4, -.2, -1), 6, (.85, .1, -.25)), R=((.085, .280, 1.235), *G_R[1:]))
    c = play([(0, GUARD), (2, a, "!"), (6, b), (n - 1, GUARD)], n)
    look(c, [(0, *HEAD0), (2, *hd(-6, 34, -24), "!"), (4, *hd(-2, 28, -20)), (9, *hd(4, 4, -4)), (n - 1, *HEAD0)])
    bite(c, [(0, 0), (2, 18, "!"), (6, 10), (n - 1, 0)])
    return Out(stand(c, FL, FR))


@clip
def c_hit_body():
    n = 25
    k = dict(L=((-.015, .205, .815), (-1, -.2, .1), 10, (-.1, -.8, .6)), R=((.225, .150, .775), (1, -.5, .1), 10, (-.5, -.7, .5)), lh="loose", rh="loose", shrug=(12, 12))
    late = dict(L=((-.185, .205, -.150), *G_L[1:], "head"), R=((.060, .170, -.180), *G_R[1:], "head"), lh="loose", rh="loose", shrug=(12, 12))  # the trunk folds first, the arms come after
    a = guard((.005, -.085, -.040), (10, 6, 0), (24, -4, 0), (-10, -2, 0), 24, **late)
    b = guard((.005, -.070, -.070), (13, 6, 0), (30, -4, 2), (2, -2, 0), 14, **k)
    c = play([(0, GUARD), (2, a, "!"), (8, b), (n - 1, GUARD)], n)
    look(c, [(0, *HEAD0), (2, *hd(-22, -2), "!"), (9, *hd(8, -2)), (14, *hd(2, 0)), (n - 1, *HEAD0)])
    bite(c, [(0, 0), (2, 26, "!"), (9, 16), (n - 1, 0)])
    grip(c, "Left", [(0, "fist"), (4, "loose"), (18, "loose"), (n - 1, "fist")])
    grip(c, "Right", [(0, "fist"), (4, "loose"), (18, "loose"), (n - 1, "fist")])
    return Out(stand(c, FL, [F0(FR, 0), (3, .138, -.245, 0, 6, -52), (14, .138, -.245, 0, 8, -52), (20, .136, -.220, .012, 22, -50), (24, *FR)]))


@clip
def c_stagger():
    n = 43
    a = guard((.030, -.100, -.020), (-8, 10, 5), (-24, 6, 8), (-14, -20, 12), 16, L=((-.400, .300, 1.260), (-.6, -.7, -.5), 20, (.3, .1, -1)), R=((.440, .080, 1.330), (.6, -.7, -.5), 20, (-.3, .1, -1)), lh="open", rh="open", shrug=(4, 4))
    b = guard((-.040, -.210, -.050), (4, 6, -7), (4, 8, -12), (4, -14, -12), 10, L=((-.460, .120, 1.080), (-.6, -.8, -.4), 20, (.2, .1, -1)), R=((.320, .180, 1.130), (.6, -.7, -.5), 20, (-.3, .1, -1)), lh="open", rh="open", shrug=(0, 0))
    d = guard((.050, -.230, -.080), (10, -4, 7), (12, -4, 12), (10, 6, 14), 12, L=((-.270, .210, .990), (-.5, -.8, -.4), 20, (.6, .1, -.8)), R=((.440, .040, 1.080), (.5, -.8, -.4), 20, (-.4, .1, -.9)), lh="open", rh="open", shrug=(0, 0))
    e = guard((-.010, -.110, -.060), (6, 2, -2), (10, 0, -4), (4, 0, -8), 5, L=((-.200, .330, 1.160), (-.4, -.4, -1), 8, (.8, .1, -.4)), R=((.210, .220, 1.170), (.5, -.4, -1), 8, (-.8, .1, -.3)), lh="loose", rh="loose")
    c = play([(0, GUARD), (3, a, "!"), (12, b), (21, d), (31, e), (n - 1, GUARD)], n)
    look(c, [(0, *HEAD0), (3, *hd(-18, -26, 14), "!"), (11, *hd(6, -10, -14)), (20, *hd(16, 10, 16)), (27, *hd(12, 0, -12)), (33, *hd(-4, 0, 4)), (n - 1, *HEAD0)])
    bite(c, [(0, 0), (3, 20, "!"), (12, 10), (30, 8), (n - 1, 0)])
    for s in SG:
        grip(c, s, [(0, "fist"), (3, "open", "!"), (24, "relaxed"), (34, "loose"), (n - 1, "fist")])
    L = [F0(FL, 0), F0(FL, 2), (6, -.150, .070, .050, 6, -8), (9, -.190, -.030, 0, 0, -4, "!"), (22, -.190, -.030, 0, 6, -4), (26, -.140, .110, .045, 10, -12), (30, *FL, "!"), (n - 1, *FL)]
    R = [F0(FR, 0), F0(FR, 8), (13, .200, -.320, .045, 10, -44), (17, .215, -.430, 0, 0, -40, "!"), (29, .215, -.430, 0, 12, -40), (34, .165, -.290, .040, 24, -48), (38, *FR, "!"), (n - 1, *FR)]
    return Out(stand(c, L, R))


# ================================================================ fight: falls
def aside(c, side, keys):
    """A wrist moved aside, the elbow swung round: keys (frame, x, y, z in metres, degrees). The falls get this instead of the solver, which knows of no floor."""
    from lib import clear
    from scipy.interpolate import PchipInterpolator
    k = np.array(keys, float)
    f = np.clip(np.arange(len(c)), k[0, 0], k[-1, 0])
    o = PchipInterpolator(k[:, 0], k[:, 1:])(f)
    return clear.bent(c, side, o[:, :3], np.radians(o[:, 3]), 1.0)


def frame(c, f):
    return HP(c.trim(f, f + 1))


def moved(c, dx, dy):
    c = c.copy()
    c.p[:, :2] += (dx, dy)
    return c


def lay_up():
    """From his back to his feet, ends at the guard's place."""
    c = anim.ual("LayToIdle")
    c = aside(c, "Left", [(0, -.07, 0, 0, -15), (5, -.07, 0, 0, -15), (9, 0, 0, 0, 0)])  # room for the wide ones between their arms
    c = aside(c, "Right", [(0, .035, 0, 0, 0), (2, .035, 0, 0, 0), (6, 0, 0, 0, 0)])
    return moved(c, *(GUARD.c.p[0, :2] - c.p[-1, :2]))


@clip
def c_get_up():
    c = lay_up().warp([0, 8, 21, 33, 46], [0, 13, 28, 41, 55])
    n = len(c)
    g = play([(0, GUARD), (n - 1, GUARD)], n)
    f = np.arange(n)
    c = c.blend(g, smoothstep(37, 53, f))
    c = aside(c, "Right", [(10, 0, 0, 0, 0), (16, .04, .04, 0, -45), (25, .04, .04, 0, -45), (31, 0, 0, 0, 0), (33, 0, 0, 0, 0), (37, .05, .05, 0, 0), (41, .05, .05, 0, 0), (47, 0, 0, 0, 0)])
    for s in SG:
        grip(c, s, [(0, "relaxed"), (9, "relaxed"), (12, "flat"), (22, "relaxed"), (40, "loose"), (50, "fist"), (n - 1, "fist")])
    bite(c, [(0, 8), (12, 12), (30, 9), (n - 1, 0)])
    c = on_floor(c)
    return Out(c, start="lies on the back, the same pose as the end of knockdown")


@clip
def c_knockdown():
    lay = lay_up()
    k = anim.ual("Hit_Knockback")
    k = moved(k, *(lay.p[0, :2] - k.p[-1, :2]))
    a = guard((.020, -.070, .000), (-10, 8, 4), (-26, 6, 5), (-34, -18, 8), 20, L=((-.330, .420, 1.330), (-.6, -.7, -.5), 20, (.6, .1, -.8)), R=((.330, .230, 1.390), (.6, -.7, -.5), 20, (-.6, .1, -.8)), lh="open", rh="open")
    b = guard((.030, -.240, -.120), (-26, 10, 5), (-22, 8, 6), (4, -14, 6), 24, L=((-.440, .270, 1.260), (-.6, -.7, -.5), 20, (.4, .1, -.9)), R=((.430, .060, 1.310), (.6, -.7, -.5), 20, (-.4, .1, -.9)), lh="open", rh="open",
              FL=(-.110, .260, .060, -24, -16), FR=(.140, -.200, 0, -8, -46))
    c = play([(0, GUARD), (2, a, "!"), (6, b), (13, frame(k, 9), "!")], 14)
    f = np.arange(14)
    c = stand(c, None, [F0(FR, 0), (3, *FR), (6, .140, -.200, 0, -8, -46), (13, .140, -.180, .02, -20, -46)], wr=smoothstep(10, 6, f))
    t = k.trim(10)
    c = c.concat(t)
    # settles into the pose he gets up from
    c = c.concat(hold(frame(k, len(k) - 1), 10))
    f = np.arange(len(c))
    c = c.blend(hold(frame(lay, 0), len(c)), smoothstep(19, 38, f))
    n = len(c)
    c.q[-1], c.p[-1] = lay.q[0], lay.p[0]
    c = aside(c, "Left", [(12, 0, 0, 0, 0), (18, -.065, 0, 0, 0), (26, -.05, 0, 0, 0), (37, 0, 0, 0, 0)])
    bite(c, [(0, 0), (2, 20, "!"), (12, 24), (14, 12, "!"), (n - 1, 8)])
    for s in SG:
        grip(c, s, [(0, "fist"), (3, "open", "!"), (16, "claw"), (28, "relaxed"), (n - 1, "relaxed")])
    c = on_floor(c, smoothstep(6, 12, np.arange(n)))
    e = on_floor(hold(frame(lay, 0), 5))  # exactly the pose get_up starts with
    c = c.blend(hold(HP(e), n), smoothstep(n - 12, n - 1, np.arange(n)))
    return Out(c, events=[(13, "hits the floor", V(c.p[13, 0], c.p[13, 1], 0))])


@clip
def c_ko_back():
    """Out before he falls: stiff as a board, the arms stay up in front of him, then they sink."""
    n = 76
    a = guard((.010, -.045, .015), (-6, 10, 2), (-24, 4, 3), (-44, -14, 6), 24, L=((-.200, .440, 1.330), (-.5, -.5, -.8), 20, (.8, .1, -.4)), R=((.240, .260, 1.330), (.5, -.5, -.8), 20, (-.8, .1, -.3)), lh="claw", rh="claw")
    S = pose((.005, -.045, .903), (-2, -16, 0), (-10, 2, 0), (-22, -4, 5), 16, L=((-.175, .400, 1.235), (-.7, -.3, -.8), 30, (.5, .2, -.9)), R=((.200, .285, 1.330), (.8, -.3, -.7), 40, (-.4, .4, -.8)), FL=(-.105, .120, 0, 0, -10), FR=(.115, -.060, 0, 0, -34),
             lh="claw", rh="claw", shrug=(10, 12))
    c = play([(0, GUARD), (2, a, "!"), (8, S), (n - 1, S)], n)
    f = np.arange(n)
    c = stand(c, [F0(FL, 0), F0(FL, 2), (7, -.105, .120, 0, 0, -10), (n - 1, -.105, .120, 0, 0, -10)], [F0(FR, 0), F0(FR, 2), (7, .115, -.060, 0, 0, -34), (n - 1, .115, -.060, 0, 0, -34)])
    # the fall of a board standing on its heels
    th, om, T, t0 = np.zeros(n), np.radians(26.0), 1 / 30, 6
    x = 0.0
    for i in range(t0, n):
        th[i] = x
        for _ in range(10):
            om += 8.2 * np.sin(x + .06) * T / 10
            x += om * T / 10
    end = np.radians(88.0)
    hit = int(np.argmax(th >= end)) or n - 1
    th = np.minimum(th, end)
    d = f - hit
    b = np.where(d > 0, np.exp(-np.maximum(d, 0) / 4.5) * np.abs(np.sin(np.pi * d / 7.0)), 0)
    th = th - np.radians(2.5) * b
    piv = V(0, -.150, 0)
    R = q_exp(np.stack([th, 0 * th, 0 * th], -1))
    h = I["Hips"]
    c.q[:, h] = q_mul(q_inv(CQ[h]), q_mul(R, q_mul(np.broadcast_to(CQ[h], (n, 4)), c.q[:, h])))
    c.p = piv + q_rot(R, c.p - piv)
    down = smoothstep(hit - 5, hit, f)
    c.p[:, 2] += .030 * down + .022 * b
    # knees give, heels bounce
    leg = 9 * smoothstep(hit - 9, hit, f) * smoothstep(hit + 16, hit + 4, f) + 13 * b + 4 * down
    c.rot("LeftUpperLeg", np.stack([leg, 0 * leg, 0 * leg], -1)).rot("RightUpperLeg", np.stack([leg * .7, 0 * leg, 0 * leg], -1))
    c.rot("LeftLowerLeg", np.stack([-leg * 1.5, 0 * leg, 0 * leg], -1)).rot("RightLowerLeg", np.stack([-leg * 1.0, 0 * leg, 0 * leg], -1))
    c.rot("LeftFoot", np.stack([-26 * down, 0 * down, 12 * down], -1)).rot("RightFoot", np.stack([-30 * down, 0 * down, -16 * down], -1))
    look(c, [(0, *HEAD0), (2, *hd(-44, -14, 6), "!"), (8, -22, -4, 5), (hit - 3, 8, -4, 4), (hit, -16, -6, 3, "!"), (hit + 3, 6, -12, 0), (hit + 7, -13, -22, 0, "!"), (hit + 16, -10, -34, 0), (n - 1, -10, -40, 0)])
    c.rot("Spine", np.stack([6 * down, 0 * down, 0 * down], -1)).rot("UpperChest", np.stack([5 * down, 0 * down, 0 * down], -1))
    # the arms sink to the floor
    g = c.trim(hit + 2, hit + 3)
    g = HP(g)
    g.arm("Left", g.at("LeftUpperArm") + V(-.32, .29, -.095), (-1, -.3, .3), 6, (.2, .1, 1.0), "relaxed").arm("Right", g.at("RightUpperArm") + V(.40, .10, -.080), (1, -.3, .3), 6, (-.2, .1, 1.0), "relaxed")
    for s, a0, a1 in (("Right", hit + 5, hit + 19), ("Left", hit + 9, hit + 27)):
        u = np.clip((f - a0) / (a1 - a0), 0, 1)
        c = c.blend(hold(g, n), u ** 2.2, [s + x for x in ("Shoulder", "UpperArm", "LowerArm", "Hand")])
        grip(c, s, [(0, "fist"), (3, "claw", "!"), (a0, "claw"), (a1, "relaxed"), (n - 1, "relaxed")])
    bite(c, [(0, 0), (2, 24, "!"), (8, 14), (hit, 10), (hit + 2, 22, "!"), (hit + 12, 16), (n - 1, 18)])
    c = on_floor(c, smoothstep(hit - 6, hit, f))
    return Out(c, events=[(hit, "the back of the head hits the floor", V(0, float(c.world(SK)[1][hit, I["Head"], 1]), 0))])


@clip
def c_ko_front():
    c = death_front(GUARD, 3, 1.12, 1, 6, loose=True)
    n = len(c)
    c = Clip(untwist(c.q, GUARD.c.q[0]), c.p)
    c = aside(c, "Right", [(22, 0, 0, 0, 0), (28, .025, 0, 0, 0), (n - 1, .025, 0, 0, 0)])
    c = stand(c, FL, FR, wl=smoothstep(5, 2, np.arange(n)), wr=smoothstep(5, 2, np.arange(n)))
    for s in SG:
        grip(c, s, [(0, "fist"), (6, "loose"), (14, "relaxed"), (n - 1, "relaxed")])
    bite(c, [(0, 0), (3, 18, "!"), (20, 12), (30, 16), (n - 1, 14)])
    c = on_floor(c, smoothstep(10, 16, np.arange(n)))
    return Out(c, events=[(30, "the face hits the floor", V(0, float(c.world(SK)[1][30, I["Head"], 1]), 0))])


# ================================================================ around the table
HANG_L = ((-.124, .076, -.464), (-.78, -1, .0), 9, (.9, -.40, 0), "shoulder")
HANG_R = ((.108, .064, -.466), (.68, -1, .0), 9, (-.9, -.40, 0), "shoulder")
IL, IR = (-.125, .070, 0, 0, 13), (.120, .025, 0, 0, -19)  # feet


def idle(hips=(0, 0, 0), rot=(0, 0, 0), spine=(0, 0, 0), head=(0, 0, 0), jaw=0, L=HANG_L, R=HANG_R, FL=IL, FR=IR, **kw):
    """Stands about: weight on the right leg, belly out, shoulders forward."""
    return pose(V(.028, .010, .893) + hips, V(-3, -2, 3) + rot, V(9, 1, -4) + spine, V(-3, 1, -1) + head, jaw, L, R, FL, FR, **kw)


STAND = idle()


@clip
def c_idle_stand():
    n = 120
    w = 2 * np.pi * np.arange(n + 1) / n
    ps = []
    for a in w:
        x, br = np.sin(a), np.sin(2 * a)
        ps.append(idle((.012 * x, .006 * np.sin(a + 1), -.003 * x * x), (.5 * np.sin(a + 1), 1.5 * np.sin(a - .4), 1.2 * x), (1.0 * br, 1.0 * np.sin(a - .8), -1.4 * x),
                       (-1.2 * br + 1.5 * np.sin(a + 2), 7 * np.sin(a - 1.1) + 2.5 * np.sin(2 * a + .4), 1.5 * np.sin(a - .6)), shrug=(1.5 * br, 1.5 * br)).c)
    return Out(loopfix(Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps]))), loop=True)


# the transmitter: 18 cm wide, held at the belly, its face turned up to him
TX = V(0, .335, 1.035)


def holding(off=(0, 0, 0), tip=0.0, **kw):
    o = V(*off)
    k = np.radians(tip)
    r = lambda v: V(v[0], v[1] * np.cos(k) - v[2] * np.sin(k), v[1] * np.sin(k) + v[2] * np.cos(k))
    c = TX + o
    L = (c + r(V(-.118, -.088, -.030)), (-.75, -.7, -.35), r(V(.42, .90, .10)), r(V(.78, -.36, .50)))
    R = (c + r(V(.118, -.088, -.030)), (.75, -.7, -.35), r(V(-.42, .90, .10)), r(V(-.78, -.36, .50)))
    return idle(L=L, R=R, lh="pad", rh="pad", **kw)


@clip
def c_idle_controller():
    n = 150
    w = 2 * np.pi * np.arange(n + 1) / n
    ps = []
    for a in w:
        x = np.sin(a)
        y = np.sin(2 * a + .7)
        st = np.exp(-((a - 3.9) / .32) ** 2)  # leans into a corner
        ps.append(holding((.010 * x + .030 * st, .006 * y, .006 * np.sin(3 * a) + .010 * st), 4 * np.sin(2 * a + 2) + 5 * st, hips=(.010 * x + .015 * st, .004 * y, -.004 * st), rot=(1 + .5 * y, 1.2 * np.sin(a - .4), 1.0 * x + 3 * st),
                          spine=(5 + 1.0 * y, 1.5 * np.sin(a - .8), -1.2 * x + 4 * st), head=(19 + 2.0 * np.sin(2 * a), 5 * np.sin(a - 1.0) - 3 * st, 1.5 * x + 7 * st), jaw=1.5 + 1.5 * st, shrug=(3 + 3 * st, 3 + 3 * st)).c)
    c = Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps]))
    # thumbs: the left one works the throttle, the right one steers
    r = np.random.default_rng(5)
    f = np.arange(n)
    for s, sm in (("Left", 4.0), ("Right", 2.4)):
        e = np.stack([gaussian_filter1d(r.normal(size=n), sm, mode="wrap") for _ in range(2)], -1)
        e = e / np.abs(e).max(0)
        e = np.concatenate([e, e[:1]])
        c.rot(s + "ThumbMetacarpal", np.stack([5 * e[:, 0], 0 * e[:, 0], 9 * e[:, 1]], -1)).rot(s + "ThumbProximal", np.stack([9 * e[:, 0], 0 * e[:, 0], 0 * e[:, 0]], -1)).rot(s + "ThumbDistal", np.stack([12 * e[:, 0], 0 * e[:, 0], 0 * e[:, 0]], -1))
        c.rot(s + "IndexProximal", np.stack([4 * e[:, 1], 0 * e[:, 0], 0 * e[:, 0]], -1))
    return Out(loopfix(c), loop=True, prop="transmitter")


@clip
def c_cheer():
    n = 42
    w = 2 * np.pi * np.arange(n + 1) / n
    ps = []
    for a in w:
        u = .5 - .5 * np.cos(2 * a)  # two jumps of the arms per loop
        k = .5 - .5 * np.cos(2 * a - 1.0)
        x = np.sin(a)
        z = .012 * max(0.0, u - .55) / .45
        L = ((-.235 + .03 * x, .100 + .05 * (1 - k), 1.560 + .185 * k), (-1, .15, -.35), 4, (.85, .45, .1))
        R = ((.255 + .03 * x, .080 + .05 * (1 - k), 1.590 + .190 * k), (1, .15, -.35), 4, (-.85, .45, .1))
        ps.append(idle((-.020 + .015 * x, .010, -.055 + .070 * u + z), (2 - 5 * u, 4 * x, 2 * x), (2 - 14 * k, 5 * x, -2 * x), (-8 - 12 * k, 4 * x, -3 * x), 22 + 8 * u, L, R,
                       (-.150, .060, .0, 16 * u, 14), (.150, .020, .0, 18 * u, -18), lh="fist", rh="fist", shrug=(20 * k + 8, 20 * k + 8)).c)
    return Out(loopfix(Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps]))), loop=True)


@clip
def c_facepalm():
    n = 73

    def palm(p, gap=.030, tilt=22, hand="flat", drop=0.0):
        """The right hand over the eyes."""
        nrm, up, right = p.in_head((0, 1, 0), True), p.in_head((0, 0, 1), True), p.in_head((1, 0, 0), True)
        a = np.radians(tilt)
        f = up * np.cos(a) - right * np.sin(a)
        return p.arm("Right", p.in_head((.004, .118, .075 - drop)) + nrm * gap - f * .095, (.85, .25, -.75), f, -nrm, hand)
    k = lambda shrug, *a, **kw: idle(*a, R=None, shrug=shrug, **kw)
    b = palm(k((2, 8), (.0, .0, -.004), (1, 0, 0), (10, 2, 0), (4, -2, 0)), .150, 8, "open")
    d = palm(k((2, 10), (.0, .0, -.010), (2, 0, 0), (15, 3, 0), (14, -3, 3)), .026, 22, "flat")
    e = palm(k((8, 12), (.0, -.004, -.014), (2, 0, 0), (20, 3, 0), (22, -3, 3)), .026, 24, "relaxed", .012)
    g = palm(k((3, 6), (.0, .0, -.008), (1, 0, 0), (15, 1, 0), (16, -2, 2)), .060, 30, "relaxed", .085)
    c = play([(0, STAND), (10, b), (14, d, "!"), (26, e), (48, e), (58, g), (n - 1, STAND)], n)
    f = np.arange(n)
    # shakes his head in the hand
    q = 5 * np.sin(2 * np.pi * (f - 26) / 11) * smoothstep(26, 30, f) * smoothstep(48, 43, f)
    c.rot("UpperChest", np.stack([0 * q, q, 0 * q], -1))
    grip(c, "Right", [(0, "relaxed"), (9, "open"), (14, "flat", "!"), (24, "relaxed"), (50, "relaxed"), (n - 1, "relaxed")])
    return Out(stand(c, IL, IR), events=[(14, "palm meets the face", d.in_head((0, .12, .07)))])


@clip
def c_slam_table():
    n = 40
    a = idle((.010, -.020, -.006), (-3, -8, 3), (-12, -10, 4), (-4, 14, -2), 8, R=((.330, .080, 1.640), (1, -.3, -.2), 6, (-.5, .8, -.2)), L=((-.250, .300, 1.080), (-.6, -.8, -.3), 10, (.7, .2, -.7)), lh="open", rh="fist", shrug=(4, 18))
    b = idle((-.012, .075, -.055), (12, 8, 0), (26, 12, -3), (-18, -10, 0), 20, R=((.165, .500, .985), (.8, -.7, .1), 0, (-1, .1, 0)), L=((-.260, .330, 1.000), (-.6, -.8, -.3), 10, (.7, .2, -.7)), lh="claw", rh="fist", shrug=(4, 0), FL=(-.125, .070, 0, 8, 13), FR=(.120, .025, 0, 14, -19))
    b2 = idle((-.012, .078, -.062), (13, 8, 0), (28, 12, -3), (-20, -10, 0), 18, R=((.165, .500, .985), (.8, -.7, .1), 0, (-1, .1, 0)), L=((-.260, .325, .990), (-.6, -.8, -.3), 10, (.7, .2, -.7)), lh="claw", rh="fist", shrug=(4, 0), FL=(-.125, .070, 0, 8, 13), FR=(.120, .025, 0, 14, -19))
    c = play([(0, STAND), (9, a), (13, b, "!"), (22, b2), (n - 1, STAND)], n)
    ring(c, 13, dict(Head=(-4, 0, 0), UpperChest=(2, 0, 0), LeftUpperArm=(4, 0, 0)), .8, T=6, tau=4)
    bite(c, [(0, 0), (9, 6), (13, 22, "!"), (22, 16), (n - 1, 0)])
    grip(c, "Right", [(0, "relaxed"), (7, "fist"), (26, "fist"), (n - 1, "relaxed")])
    c = stand(c, [(0, *IL), (13, -.125, .070, 0, 8, 13), (22, -.125, .070, 0, 8, 13), (n - 1, *IL)], [(0, *IR), (13, .120, .025, 0, 14, -19), (22, .120, .025, 0, 14, -19), (n - 1, *IR)])
    p = c.world(SK)[1][13]
    k = .5 * (p[I["RightLittleProximal"]] + p[I["RightLittleIntermediate"]]) - V(0, 0, .018)
    return Out(c, events=[(13, "fist hits the table", k)], table_height_m=round(float(k[2]), 3))


@clip
def c_point():
    n = 46
    a = idle((.006, -.006, -.004), (-2, -8, 2), (-4, -10, 2), (0, 16, -2), 4, R=((.240, .230, 1.290), (.8, -.6, -.5), 14, (-.6, .2, -.8)), rh="point", shrug=(2, 10))
    low = dict(L=((-.130, -.050, -.440), (-.5, -1, 0), 9, (.9, -.4, 0), "shoulder"), rh="point", shrug=(2, 14), FR=(.120, .025, 0, 12, -19))
    b = idle((-.016, .055, -.012), (5, 12, -2), (12, 14, -2), (-6, -22, 2), 14, R=((.070, .665, 1.275), (.7, .1, -.8), (-.06, 1, .03), (-.50, 0, -1)), **low)
    b2 = idle((-.016, .060, -.014), (6, 12, -2), (13, 14, -2), (-7, -23, 2), 12, R=((.073, .670, 1.265), (.7, .1, -.8), (-.06, 1, .01), (-.50, 0, -1)), **low)
    c = play([(0, STAND), (7, a), (11, b, "!"), (29, b2), (n - 1, STAND)], n)
    f = np.arange(n)
    j = np.sin(2 * np.pi * (f - 14) / 6) * smoothstep(13, 16, f) * smoothstep(28, 24, f)
    c.rot("RightLowerArm", np.stack([6 * j, 0 * j, 0 * j], -1))
    ring(c, 11, dict(RightUpperArm=(-2, 0, 0), Head=(2, 0, 0)), .8, T=5, tau=3)
    bite(c, [(0, 0), (7, 6), (11, 16, "!"), (16, 6), (20, 14), (25, 5), (30, 10), (n - 1, 0)])
    grip(c, "Right", [(0, "relaxed"), (6, "point"), (31, "point"), (n - 1, "relaxed")])
    return Out(stand(c, IL, [(0, *IR), (11, .120, .025, 0, 12, -19), (29, .120, .025, 0, 12, -19), (n - 1, *IR)]))


@clip
def c_arms_folded():
    c = anim.ual("Idle_FoldArms_Loop").center()
    c = loopfix(on_floor(c, trunk=False))
    return Out(c, loop=True)


@clip
def c_drink():
    """From the bottle: 23 cm long, held 9 cm above its bottom, so its mouth is 14 cm above the fist."""
    n = 79
    MOUTH = (0, .122, .034)

    def sip(p, away, tip, side=(.9, -.10, -.55), hand="grip"):
        """away: gap between the bottle and the lips. tip: 0 upright, 90 level, more = bottom up."""
        m, front = p.in_head(MOUTH), p.in_head((0, 1, 0), True)
        a = np.radians(tip)
        h = norm(V(front[0] + .25, front[1], 0))
        t = V(0, 0, 1) * np.cos(a) - h * np.sin(a)  # from the fist to the bottle's mouth
        w, f, pl = held(m + front * away - t * .14, t, (-.80, -.35, .30))
        return p.arm("Right", w, side, f, pl, hand)
    k = lambda shrug, *a, **kw: idle(*a, R=None, shrug=shrug, **kw)
    w, f0, pl = held((.150, .400, 1.090), (-.12, -.05, 1), (-.45, .88, .1))
    a = idle((.0, .0, 0), (0, 0, 0), (2, 0, 0), (10, -6, 0), R=(w, (.6, -.9, -.4), f0, pl), rh="grip", shrug=(0, 2))
    b = sip(k((0, 10), (.0, -.004, 0), (-1, 0, 0), (-3, 0, 0), (-6, -3, 0), 4), .035, 40)
    d = sip(k((0, 18), (.0, -.012, 0), (-4, 0, 0), (-12, 0, 0), (-26, -2, 0), 6), .000, 100)
    d2 = sip(k((0, 20), (.0, -.014, 0), (-5, 0, 0), (-14, 0, 0), (-31, -2, 0), 6), .000, 112)
    c = play([(0, STAND), (12, a), (24, b), (32, d), (52, d2), (64, a), (n - 1, STAND)], n)
    f = np.arange(n)
    # swallows
    g = np.maximum(0, np.sin(2 * np.pi * (f - 35) / 6)) * ((f > 34) & (f < 53))
    c.rot("Neck", np.stack([1.2 * g, 0 * g, 0 * g], -1)).rot("Head", np.stack([-1.2 * g, 0 * g, 0 * g], -1))
    bite(c, [(0, 0), (22, 4), (30, 6), (53, 6), (58, 0), (n - 1, 0)])
    grip(c, "Right", [(0, "relaxed"), (8, "grip"), (68, "grip"), (n - 1, "relaxed")])
    return Out(stand(c, IL, IR), prop="bottle", drinks=[1.1, 1.75])


@clip
def c_win_pose():
    n = 79
    a = idle((.0, -.010, -.050), (8, 0, 0), (26, 0, 0), (14, 0, 0), 4, L=((-.200, .260, .980), (-.8, -.6, -.2), 0, (.6, -.7, -.3)), R=((.210, .250, .980), (.8, -.6, -.2), 0, (-.6, -.7, -.3)), lh="fist", rh="fist", shrug=(4, 4), FL=(-.170, .070, 0, 4, 18), FR=(.170, .010, 0, 4, -24))
    b = idle((-.028, -.010, -.010), (-6, 0, -3), (-20, 0, 4), (-20, 0, 1), 34, L=((-.330, .110, 1.600), (-1, -.2, -.6), 0, (.75, .55, .3)), R=((.340, .100, 1.610), (1, -.2, -.6), 0, (-.75, .55, .3)), lh="fist", rh="fist", shrug=(24, 24), FL=(-.190, .070, 0, 0, 20), FR=(.190, .010, 0, 0, -26))
    d = idle((-.028, -.010, -.030), (-3, 0, -3), (-12, 0, 4), (-16, 0, 1), 30, L=((-.270, .200, 1.370), (-1, -.4, -.5), 0, (.85, .2, .4)), R=((.280, .190, 1.380), (1, -.4, -.5), 0, (-.85, .2, .4)), lh="fist", rh="fist", shrug=(16, 16), FL=(-.190, .070, 0, 0, 20), FR=(.190, .010, 0, 0, -26))
    c = play([(0, STAND), (10, a), (17, b, "!"), (30, b), (38, d, "!"), (46, b), (54, d, "!"), (62, d), (n - 1, STAND)], n)
    ring(c, 17, dict(Head=(3, 0, 0), UpperChest=(-2, 0, 0), LeftUpperArm=(4, 0, 0), RightUpperArm=(4, 0, 0)), .8, T=6, tau=5)
    shiver(c, [(0, 0), (17, 1), (30, .8), (38, 1), (62, .6), (70, 0), (n - 1, 0)], TENSE, .6, 11)
    bite(c, [(0, 0), (10, 4), (17, 34, "!"), (31, 30), (36, 12), (39, 32, "!"), (60, 26), (70, 6), (n - 1, 0)])
    for s in SG:
        grip(c, s, [(0, "relaxed"), (8, "fist"), (66, "fist"), (n - 1, "relaxed")])
    wide = lambda a, b: [(0, *a), (4, *a), (8, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .03, 6, (a[4] + b[4]) / 2), (12, *b, "!"), (64, *b), (69, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .03, 6, (a[4] + b[4]) / 2), (74, *a, "!"), (n - 1, *a)]
    c = stand(c, wide(IL, (-.190, .070, 0, 0, 20)), wide(IR, (.190, .010, 0, 0, -26)))
    return Out(c)


@clip
def c_throw_bottle():
    n = 38
    a = idle((.010, -.055, -.030), (-6, -34, 5), (-14, -26, 6), (2, 52, -4), 6, R=((.290, -.180, 1.480), (.9, -.5, -.3), (.1, -.35, 1), (-.5, .8, .3)), L=((-.170, .430, 1.330), (-.7, -.2, -.8), 20, (.5, 0, -1)), lh="open", rh="grip", FL=(-.120, .180, .050, -6, -4), FR=(.140, -.060, 0, 4, -46), shrug=(8, 16))
    b = idle((-.030, .110, -.045), (8, 26, -4), (6, 26, -8), (2, -46, 2), 20, R=((.150, .530, 1.610), (.9, .1, -.5), (-.05, .80, .70), (-.30, .65, -.75)), L=((-.330, .120, 1.120), (-.7, -.8, -.3), 14, (.8, .2, -.5)), lh="claw", rh="grip", FL=(-.115, .300, 0, 0, -4), FR=(.135, -.060, 0, 46, -16), shrug=(4, 24))
    d = idle((-.040, .140, -.085), (20, 40, -4), (16, 32, -8), (-6, -62, 0), 14, R=((-.140, .500, .960), (.8, .5, -.2), 20, (-.5, -.6, -.6)), L=((-.350, .040, 1.040), (-.7, -.8, -.3), 14, (.8, .2, -.5)), lh="claw", rh="open", FL=(-.115, .300, 0, 0, -4), FR=(.135, -.060, 0, 58, -8), shrug=(4, 12))
    c = play([(0, STAND), (11, a), (16, b, "!"), (21, d), (n - 1, STAND)], n)
    bite(c, [(0, 0), (11, 6), (16, 22, "!"), (22, 12), (n - 1, 0)])
    grip(c, "Right", [(0, "relaxed"), (4, "grip"), (15, "grip"), (17, "open", "!"), (25, "open"), (n - 1, "relaxed")])
    L = [(0, *IL), (4, *IL), (11, -.120, .180, .060, -6, 0), (15, -.115, .300, 0, 0, -4, "!"), (25, -.115, .300, 0, 0, -4), (31, -.120, .190, .030, 6, 6), (36, *IL, "!"), (n - 1, *IL)]
    R = [(0, *IR), (6, .140, -.060, .015, 8, -46), (11, .140, -.060, 0, 4, -46), (16, .135, -.060, 0, 46, -16), (22, .135, -.060, 0, 58, -8), (31, .125, .000, .010, 20, -18), (n - 1, *IR)]
    c = stand(c, L, R)
    p = c.world(SK)[1]
    k = .5 * (p[:, I["RightMiddleProximal"]] + p[:, I["RightMiddleIntermediate"]])
    v = (k[16] - k[14]) * 15
    return Out(c, events=[(16, "bottle leaves the hand", k[16])], prop="bottle", velocity_at_release=[round(float(x), 2) for x in godot(v)])


@clip
def c_walk():
    c = anim.ual("Walk_Loop").center()
    c = loopfix(on_floor(c, trunk=False))
    P = c.world(SK)[1]
    z = {s: P[:, I[s + "Toes"], 2] for s in SG}
    v = []
    for s in SG:
        y = np.diff(P[:, I[s + "Toes"], 1])
        on = (z[s][1:] < z[s].min() + .012) & (z[s][:-1] < z[s].min() + .012)
        v += list(-y[on] * 30)
    sp = float(np.median(v))
    return Out(c, loop=True, speed_mps=round(sp, 2), metres_per_cycle=round(sp * (len(c) - 1) / 30, 3))


@clip
def c_place_hand():
    """Leans over the table and puts something small down in front of him; the hand stays there and shakes a little."""
    n = 60
    w = 2 * np.pi * np.arange(n + 1) / n
    ps = []
    for a in w:
        x, y = np.sin(a), np.sin(2 * a + .6)
        R = ((.105 + .006 * x, .700 + .006 * y, 1.052 + .006 * np.sin(a + 1.2)), (.8, -.1, -.35), (-.06, .78, -.62), (-.16, -.62, -.76))
        L = ((-.225, .370, .955), (-.7, -.7, .1), (.25, 1, -.12), (.1, -.1, -1))
        ps.append(idle((-.010 + .003 * x, .030, -.030), (14 + .4 * y, 4, 0), (24 + .6 * y, 8 + .8 * x, -2), (4 + 1.0 * y, -12 - 2 * x, 0), L=L, R=R, lh="flat", rh="pinch", shrug=(4, 4), FR=(.120, .000, 0, 14, -19)).c)
    c = loopfix(Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps])))
    return Out(c, loop=True, prop="small object", table_height_m=.92)


# ================================================================ the car in the hand
import hero_car  # noqa
CLIPS.update(hero_car.clips(idle, Out))


# ================================================================ export
ORDER = ("idle_stand idle_controller cheer facepalm slam_table point arms_folded drink walk place_hand throw_bottle win_pose fight_idle fight_walk_f fight_walk_b fight_walk_l fight_walk_r "
         "jab_l cross_r hook_l hook_r uppercut heavy_charge heavy_release kick_low headbutt block dodge_l dodge_r dodge_b hit_head_l hit_head_r hit_body stagger knockdown get_up ko_back ko_front").split() + list(hero_car.clips(idle, Out))
STANCE = {**{k: ("stand", "stand") for k in "idle_stand cheer facepalm slam_table point drink throw_bottle win_pose".split()}, "idle_controller": ("transmitter", "transmitter"), "arms_folded": ("arms folded", "arms folded"),
          "place_hand": ("bent over the table", "bent over the table"), "walk": ("walk", "walk"), "heavy_charge": ("guard", "wound up"), "heavy_release": ("wound up", "guard"), "knockdown": ("guard", "on the back"),
          "get_up": ("on the back", "guard"), "ko_back": ("guard", "out cold on the back"), "ko_front": ("guard", "out cold on the face"),
          **{k: ("over the table", "over the table") for k in hero_car.clips(idle, Out)}}
G3 = lambda v: [round(float(x), 4) for x in godot(v)]


def godot(v):
    return (float(v[0]), float(v[2]), -float(v[1]))


def held_at(c, f, bone, o, x, y, z):
    """Where a thing in the hand is, in the bone's own axes. x, y, z: its axes in the world (to its right, up, to its back)."""
    Q, P = c.world(SK)
    R = mat_from_q(Q[f, I[bone]])
    B = np.stack([R.T @ norm(V(*a)) for a in (x, y, z)], -1)
    return dict(bone=bone, position=[round(float(a), 4) for a in R.T @ (V(*o) - P[f, I[bone]])], basis_x=[round(float(a), 4) for a in B[:, 0]], basis_y=[round(float(a), 4) for a in B[:, 1]], basis_z=[round(float(a), 4) for a in B[:, 2]])


def hand_frame(c, f, s):
    """Wrist, direction of the back of the hand, side of the thumb, out of the palm."""
    P = c.world(SK)[1][f]
    h = P[I[s + "Hand"]]
    F = norm(P[I[s + "MiddleProximal"]] - h)
    T = P[I[s + "IndexProximal"]] - P[I[s + "LittleProximal"]]
    T = norm(T - F * np.dot(T, F))
    return h, F, T, np.cross(T, F) * (1 if s == "Right" else -1)


def props():
    out = {}
    c = CLIPS["idle_controller"]().c
    a, b = hand_frame(c, 0, "Left"), hand_frame(c, 0, "Right")
    k = [h + F * .075 + M * .030 for h, F, T, M in (a, b)]
    x = norm(k[1] - k[0])
    y = a[1] + b[1]
    y = norm(y - x * np.dot(x, y))
    out["transmitter"] = dict(held_at(c, 0, "RightHand", .5 * (k[0] + k[1]), x, np.cross(x, y), -y), size=[.18, .036, .10], clips=["idle_controller"],
                              origin="middle of its body; +Y out of the face with the sticks, -Z away from the player")
    c = CLIPS["drink"]().c
    h, F, T, M = hand_frame(c, 12, "Right")
    out["bottle"] = dict(held_at(c, 12, "RightHand", h + F * .085 + M * .035, np.cross(T, F), T, F), size=[.06, .23, .06], clips=["drink", "throw_bottle"],
                         origin="axis of the bottle, 9 cm above its bottom and 14 cm below its mouth; +Y towards its mouth")
    c = CLIPS["place_hand"]().c
    P = c.world(SK)[1][0]
    tip = lambda n: P[I["Right" + n + "Distal"]] + .8 * (P[I["Right" + n + "Distal"]] - P[I["Right" + n + ("Proximal" if n == "Thumb" else "Intermediate")]])
    o = (tip("Thumb") + tip("Index") + tip("Middle")) / 3
    for who in (None,) + hero_car.PLAYERS:
        e = "" if who is None else "_" + who
        out["car" + e] = dict(hero_car.hold_of(idle, who).prop(), size=[round(float(v), 4) for v in (hero_car.G.BOX[0], hero_car.G.BOX[2], hero_car.G.BOX[1])], clips=[k + e for k in ("grip_car", "grip_wide", "flick_switch")],
                              origin="middle of the car; +X its right side, +Y up, -Z its nose")
    out["small_object"] = dict(held_at(c, 0, "RightHand", o, (1, 0, 0), (0, 0, 1), (0, -1, 0)), size=[.06, .05, .10], clips=["place_hand"], origin="between the finger tips, about its middle; upright, -Z away from the player")
    return out


def doll(w, sid, names):
    """A plain figure of tubes, only so that the file has something to look at (and Godot makes a skeleton of it)."""
    par = list(skel.HERO_PARENT)
    J = SK.J
    kids = {i: [k for k in range(len(par)) if par[k] == i] for i in range(len(par))}
    rad = dict(Hips=.105, Spine=.105, Chest=.12, UpperChest=.11, Neck=.05, Head=.085, UpperLeg=.070, LowerLeg=.050, Foot=.038, Toes=.030, UpperArm=.043, LowerArm=.035, Hand=.030, Shoulder=.045)
    co, no, tri, jo = [], [], [], []
    m = 0
    for i, nm in enumerate(names):
        base = nm.replace("Left", "").replace("Right", "")
        if nm in ("Root", "Jaw", "LeftEye", "RightEye"):
            continue
        a = J[i]
        pick = {"Head": None, "UpperChest": "Neck", "Hips": "Spine", "Hand": nm + "", "Toes": None}.get(base, 0)
        if base == "Head":
            b = a + V(0, .02, .20)
        elif base == "Hand":
            b = J[I[nm.replace("Hand", "MiddleProximal")]]
        elif pick in ("Neck", "Spine"):
            b = J[I[pick]]
        elif kids[i]:
            b = J[kids[i][0]]
        else:
            b = a + (a - J[par[i]]) * (.8 if base != "Toes" else .45)
        r = rad.get(base, .009)
        d = norm(b - a)
        u = norm(np.cross(d, V(.31, .22, .92)))
        v = np.cross(d, u)
        L = np.linalg.norm(b - a)
        ring = [(0, .55), (.12, .95), (.5, 1.0), (.88, .9), (1.0, .55)]
        k = 8 if r > .02 else 5
        t = np.arange(k) * 2 * np.pi / k
        rd = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v
        for h, q in ring:
            co.append(a + d * L * h + rd * r * q)
            no.append(norm(rd + d * (h - .5) * .8))
        for x in range(len(ring) - 1):
            for y in range(k):
                p0, p1 = m + x * k + y, m + x * k + (y + 1) % k
                tri += [(p0, p1, p1 + k), (p0, p1 + k, p0 + k)]
        for e, s_ in ((0, -1), (len(ring) - 1, 1)):
            for y in range(1, k - 1):
                f = (m + e * k, m + e * k + y, m + e * k + y + 1)
                tri.append(f if s_ > 0 else f[::-1])
        jo += [i] * (k * len(ring))
        m += k * len(ring)
    co, no = np.concatenate(co), np.concatenate(no)
    jo = np.asarray(jo)
    w.mesh("mannequin", [dict(co=co, no=no, tri=np.asarray(tri), joints=np.stack([jo, 0 * jo, 0 * jo, 0 * jo], -1), weights=np.tile([1.0, 0, 0, 0], (len(co), 1)), material="mannequin")], sid)
    return len(tri)


NOTES = ("Same 56 bones, names, tree and rest rotations as every player in this folder, so the clips can be shared as they are: rotation tracks for all bones and one position track (Hips). "
         "Set Skeleton3D.motion_scale of a player to his hips_height_m / hips_height_m of this file (his JSON has it as motion_scale); then the feet stay on the floor. "
         "30 fps, in place. All points are in metres of the library's body, Godot axes: x to his right, y up, -z in front of him, origin between the feet; multiply them by motion_scale. "
         "impact: seconds from the start of the clip. impact_point: where the blow lands. reach_m: how far apart the two players have to stand for the blow to land on the face, chin or thigh of somebody of the same size who "
         "stands in fight_idle facing him; every blow is aimed at the head 11 cm left of the middle, because that is where his head is in the guard. Fight clips start and end on the first frame of fight_idle (from/to = guard), the others on the first frame of idle_stand. "
         "hold: that stretch of the clip loops cleanly or can be frozen while the button is held. metres_per_cycle: ground covered per loop, direction = [x, z]. props: position and axes of what the hand holds, in the bone's own space (multiply position by motion_scale, "
         "size is that of the thing in metres for the library's body). The jaw has keys too: shouts, breathing, blows. "
         "The car over the table: grip_car, grip_wide, flick_switch and the prop car exist once per player with _<id> at the end, solved on that player's own hand for a car of 7 x 3.2 x 2.6 cm; the ones without a name are for the "
         "library's hand (Dale, or anybody in a pinch). Thumb on the car's right side, fingers on its left. The wrist is only comfortable if the car's nose points nose_deg (degrees to the left, so about 55 to the RIGHT) away from the "
         "direction the player looks in: car basis = player's basis * Basis(UP, deg_to_rad(nose_deg)). grip_wide is the same for a car 4.2 cm wide: mix its fingers in by (width - 0.032) / 0.010. "
         "flick_switch: lets go, one finger on the switch behind the middle of the roof, click, away. hand_in_car: for every frame of it (30 fps) the wrist in the car's axes, x y z in real metres (NOT times motion_scale), "
         "then the turn of the hand bone in them as a quaternion x y z w. For a car k times as big as 7 cm add switch_in_car * (k - 1) to x y z, and the finger still meets the switch. car_at, car_nose: where the clip itself has the car (car_at times motion_scale).")


# how the hands are kept out of the bodies (lib/clear.py)
SETTLE = {"idle_controller": dict(pair=True, follow=0.0), "fight_idle": dict(ends="first"), "idle_stand": dict(ends="first"), "ko_back": None, "ko_front": None, "knockdown": None, "get_up": None,
          **{k: None for k in hero_car.clips(idle, Out)}}


def clean(name, o):
    """The clip as it goes into the game: no hand and no forearm inside anybody. Points of events go along with their hand."""
    from lib import clear
    how = SETTLE.get(name, {})
    if how is None:
        return o, dict(after=0.0, who="", frame=0)
    c, info = clear.cached(name, o.c, loop=o.loop, **how)
    A, B = o.c.world(SK)[1], c.world(SK)[1]
    ev = []
    for e in o.events:
        if e[2] is not None:
            h = [I[s + "Hand"] for s in SG]
            d = [np.linalg.norm(A[e[0], k] - e[2]) for k in h]
            k = h[int(np.argmin(d))]
            if min(d) < .22:
                m = B[e[0], k] - A[e[0], k]
                e = (e[0], e[1], e[2] + m)
                if "reach_m" in o.info:
                    o.info["reach_m"] = round(o.info["reach_m"] + float(m[1]), 2)
        ev.append(e)
    o.c, o.events = c, ev
    return o, info


def export(names=None):
    from lib import glb, hero, skel as sk_
    from lib.common import OUT_HUMANS
    names = [n for n in ORDER if not names or n in names]
    assert set(ORDER) == set(CLIPS), set(ORDER) ^ set(CLIPS)
    bones = list(hero.HB)
    par = list(sk_.HERO_PARENT)
    w = glb.Writer("rig")
    sid = w.skeleton(bones, par, anim.CR, SK.J)
    tris = doll(w, sid, bones)
    clips = {}
    for n in names:
        o, fix = clean(n, CLIPS[n]())
        c = o.c
        Q, P = c.world(SK)
        R = mat_from_q(Q.reshape(-1, 4)).reshape(len(c), len(bones), 3, 3)
        w.animation(n, 30, glb.world_to_local(bones, par, R), np.einsum("fji,fj->fi", R[:, 0], P[:, 1] - P[:, 0]), "Hips")
        d = dict(length=round(o.seconds, 3), loop=o.loop)
        d["from"], d["to"] = STANCE.get(n, ("guard", "guard"))
        ev = [dict(time=round(e[0] / 30, 3), what=e[1], **({"point": G3(e[2])} if e[2] is not None else {})) for e in o.events]
        if ev:
            d.update(impact=ev[0]["time"], events=ev)
            if "point" in ev[0]:
                d["impact_point"] = ev[0]["point"]
        d.update(o.info)
        clips[n] = d
        print("%-16s %5.2f s %s %s" % (n, o.seconds, "loop" if o.loop else "    ", {k: v for k, v in d.items() if k not in ("length", "loop", "events", "from", "to", "note", "hand_in_car")}), flush=True)
    w.save(OUT_HUMANS / "anim_library.glb")
    js = dict(materials={}, height_m=1.73, hips_height_m=round(float(SK.J[I["Hips"]][2]), 4), bones=len(bones), triangles=tris, notes=NOTES, clips=clips, props=props())
    txt = re.sub(r"\[\s+([-\d.,\se]+?)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m[1]) + "]", json.dumps(js, indent=1))  # a list of numbers on one line
    (OUT_HUMANS / "anim_library.json").write_text(txt + "\n", encoding="utf-8")
    print("%d clips, %d bones, mannequin %d tris, %.1f MB" % (len(clips), len(bones), tris, (OUT_HUMANS / "anim_library.glb").stat().st_size / 1e6))


if __name__ == "__main__":
    export([a for a in sys.argv[1:] if not a.startswith("--")])
