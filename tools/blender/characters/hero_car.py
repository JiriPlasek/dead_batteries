"""The car over the table: the right hand holds it, lets go and presses the switch on its roof. People differ in size and the car does
not, so every player has clips of their own, solved on their real hand; the ones without a name are for the library's body.
All lengths in here are real metres. hero_anim.py puts the clips into the library."""
import json
import pickle

from hero_move import *  # noqa
from lib import gripfit as G

PLAYERS = ("ron", "denise", "father_mike", "kev", "svetlana", "terry", "marcus", "pat")
RIM = (.386, .9216, .160)  # the table as the player stands at it: how far away its outer face is, how high the rim, how wide (game/room/room.gd)
DOWN, HIGH = 51.0, 1.06  # he looks this steeply down at the car (steeper, and his own hand hides it); how high it hovers, if his arm allows
SWITCH = V(0, -.014, .013)  # on the roof, behind the middle, in the car's axes
WIDE = .042  # width of the widest cars
N_HOLD, N_FLICK = 90, 42
UP = V(0, 0, 1)
VERSION = 7


def bones_of(who):
    if who is None:
        return SK, 1.0
    if who not in bones_of.known:
        d = pickle.load(open(WORK / ("hero_%s.pkl" % who), "rb"))
        J = {n: np.asarray(d["J"][n], float) for n in N}
        bones_of.known[who] = anim.Skeleton(J), float(J["Hips"][2] / CJ[I["Hips"]][2])
    return bones_of.known[who]


bones_of.known = {}


def hand_axes(phi, th, roll=0.0):
    """Hand bone in the world: its back runs phi degrees to the left of straight ahead and th degrees down, the palm looks down and back.
    roll: thumb side up."""
    p, t, r = np.radians((phi, th, roll))
    u = V(-np.sin(p), np.cos(p), 0)
    F, P = np.cos(t) * u - np.sin(t) * UP, -np.sin(t) * u - np.cos(t) * UP
    X = np.cross(F, P)
    X, P = X * np.cos(r) - P * np.sin(r), P * np.cos(r) + X * np.sin(r)
    return np.stack([X, F, P], 1)


def arm(c, who, side, pos, pole, R):
    """Wrist on a track in real metres. R (n, 3, 3) or (3, 3): the hand's axes in the world."""
    sk, K = bones_of(who)
    c = c.copy()
    n = len(c)
    b = c.copy()
    b.q[:, I[side + "LowerArm"]] = REST_Q[I[side + "LowerArm"]]
    rot = np.broadcast_to(q_from_mat(np.asarray(R, float).reshape(-1, 3, 3)), (n, 4))
    b.q = ik_limb(sk, b.q, b.p * K, side + "Arm", np.broadcast_to(np.asarray(pos, float), (n, 3)), np.asarray(pole, float), rot, 1.0)
    share(b.q, side)
    return c.blend(b, np.ones(n), [side + x for x in ("UpperArm", "LowerArm", "Hand")])


def where(c, who):
    sk, K = bones_of(who)
    return sk.fk(c.q, c.p * K)


POLE_R, POLE_L = V(1, -.15, -.42), V(-.8, -.75, -.25)


def body(idle, n, lean=.5, nod=17.0):
    """Bends over the edge of the table and looks at what is in his hand. lean: 0 nearly upright, 1 a good deal."""
    w = 2 * np.pi * np.arange(n + 1) / n
    ps = []
    for a in w:
        x, y = np.sin(a), np.sin(2 * a + .6)
        ps.append(idle((-.006 + .003 * x, .070 + .012 * lean, -.006 - .014 * lean), (-1 + 13 * lean + .3 * y, 3 + .4 * x, 0), (5 + 20 * lean + .5 * y, 5 + .5 * x, -2 + .3 * x), (nod + .5 * y, -3 - .8 * x, -1), L=None, R=None, lh="flat", rh="pinch", shrug=(3 + .5 * y, 5)).c)
    return loopfix(Clip(np.concatenate([p.q for p in ps]), np.concatenate([p.p for p in ps])))


def left_hand(c, who):
    """Lies on the rim. The height comes from the real hand, so that it neither sinks in nor floats."""
    _, K = bones_of(who)
    R = hand_axes(-24, 3)
    R = np.stack([-R[:, 0], R[:, 1], R[:, 2]], 1)
    R = R * V(1, 1, 1)[None]
    F, P = R[:, 1], R[:, 2]
    R = np.stack([np.cross(F, P), F, P], 1)
    b = Body(who or "marcus")
    z = RIM[1] + .034 * K
    for _ in range(3):
        o = arm(c, who, "Left", V(-.225 * K ** .5, RIM[0] + .012, z), POLE_L, R)
        s, k = b.sk, b.K
        if who is None:  # the library has no skin of its own size: a real one is scaled to it
            lo = b.low(Clip(o.q[:1], o.p[:1]))["LeftArm"][0]
        else:
            lo = b.low(Clip(o.q[:1], o.p[:1]))["LeftArm"][0] * k
        z += RIM[1] - .001 - lo
    return o


def eyes_on(c, who, at):
    """Eyes on the car, as far as eyes go."""
    c = c.copy()
    Q, P = where(c, who)
    h = I["Head"]
    for e in ("LeftEye", "RightEye"):
        i = I[e]
        d = norm(np.asarray(at) - P[:, i])
        f = q_rot(q_mul(Q[:, h], q_inv(CQ[h])), np.broadcast_to(V(0, 1, 0), d.shape))
        ax = np.cross(f, d)
        s = np.linalg.norm(ax, axis=-1, keepdims=True)
        a = np.minimum(np.arctan2(s[:, 0], np.sum(f * d, -1)), np.radians(26))
        t = q_mul(q_exp(ax / np.maximum(s, 1e-9) * a[:, None]), q_mul(Q[:, h], q_mul(q_inv(CQ[h]), CQ[i])))
        c.q[:, i] = q_mul(q_inv(Q[:, h]), t)
    return c


class Hold:
    """Where the hand is and how it closes round the car."""

    def __init__(self, idle, who):
        self.who = who
        key = dict(v=VERSION, who=who, down=DOWN, high=HIGH, box=list(G.BOX), wide=WIDE, along=G.ALONG)
        f = WORK / "grips" / ("%s.json" % (who or "library"))
        f.parent.mkdir(exist_ok=True)
        sk, K = bones_of(who)
        old = json.loads(f.read_text()) if f.exists() else {}
        if old.get("key") == json.loads(json.dumps(key)):
            for k in ("phi", "th", "x", "wide", "lean", "nod", "car"):
                setattr(self, k, np.asarray(old[k]))
        else:
            phi, th, off = 56.0, 40.0, V(-.05, .07, -.09) * K
            for r in range(3):
                self.stance(idle, off)
                Q, P = where(arm(self.c0, who, "Right", self.car - off, POLE_R, hand_axes(phi, th)), who)
                d = norm(P[0, I["RightHand"]] - P[0, I["RightLowerArm"]])
                phi, th = float(np.degrees(np.arctan2(-d[0], d[1]))) + 9, float(np.clip(np.degrees(np.arcsin(-d[2])) + 25, 34, 56))
                self.x, h = G.solve(who or "library", hand_axes(phi, th), phi - 90, say=r == 2)
                off = self.x[:3]
            self.phi, self.th = phi, th
            self.wide, _ = G.solve(who or "library", hand_axes(phi, th), self.x[3], width=WIDE, start=self.x)
            f.write_text(json.dumps(dict(key=key, phi=phi, th=th, x=list(self.x), wide=list(self.wide), lean=self.lean, nod=self.nod, car=list(self.car))))
        self.phi, self.th, self.lean, self.nod = float(self.phi), float(self.th), float(self.lean), float(self.nod)
        self.R = hand_axes(self.phi, self.th)
        self.off = self.x[:3]
        self.A = G.car_axes(self.x[3])
        self.K = K

    def stance(self, idle, off):
        """How far he bends, how he holds his head, and where the car is: in front of his eyes, within reach of his arm."""
        sk, K = bones_of(self.who)
        a = np.linalg.norm(np.diff(sk.J[[I["RightUpperArm"], I["RightLowerArm"], I["RightHand"]]], axis=0), axis=1).sum()
        d, w = .54 * K ** .7, np.radians(DOWN)
        t, nod = .1, 25.0
        for _ in range(12):
            c = body(idle, 4, t, nod)
            Q, P = where(c, self.who)
            e = .5 * (P[0, I["LeftEye"]] + P[0, I["RightEye"]])
            car = V(.012, e[1] + d * np.cos(w), e[2] - d * np.sin(w))
            f = q_rot(q_mul(Q[0, I["Head"]], q_inv(CQ[I["Head"]])), V(0, 1, 0))
            nod = float(np.clip(nod + np.degrees(np.arcsin(-norm(car - e)[2]) - np.arcsin(-f[2])) - 20, -5, 38))
            if np.linalg.norm(car - off - P[0, I["RightUpperArm"]]) > .90 * a:
                d *= .97
            elif car[2] > HIGH + .015 and t < .6:
                t += .05
        self.lean, self.nod, self.car, self.c0 = float(t), nod, car, Clip(c.q[:1], c.p[:1])

    def prop(self):
        """The car in the hand's axes; divided by the player's size, because the game multiplies it by that."""
        r = lambda v: [round(float(a), 4) for a in v]
        return dict(bone="RightHand", position=r(self.R.T @ self.off / self.K), basis_x=r(self.R.T @ self.A[:, 0]), basis_y=r(self.R.T @ UP), basis_z=r(-self.R.T @ self.A[:, 1]), nose_deg=round(float(self.x[3]), 1))

    def path(self, c):
        """Per frame where the wrist is in the car's axes (x its right, y up, z its back; real metres) and how the hand is turned in them (x, y, z, w)."""
        Q, P = where(c, self.who)
        B = np.stack([self.A[:, 0], UP, -self.A[:, 1]], 1)
        i = I["RightHand"]
        q = q_from_mat(B.T @ mat_from_q(Q[:, i]))
        for f in range(1, len(q)):
            if np.dot(q[f], q[f - 1]) < 0:
                q[f] = -q[f]
        return [[round(float(v), 4) for v in (*(B.T @ (P[f, i] - self.car)), *q[f])] for f in range(len(c))]


_holds = {}


def hold_of(idle, who):
    if who not in _holds:
        _holds[who] = Hold(idle, who)
    return _holds[who]


def info(h, **kw):
    g = lambda v: [round(float(a), 4) for a in (v[0], v[2], -v[1])]
    return dict(car_at=g(h.car / h.K), car_nose=g(h.A[:, 1]), **kw)


def grip_car(idle, Out, who=None, wide=False):
    h = hold_of(idle, who)
    n = N_HOLD
    c = left_hand(body(idle, n, h.lean, h.nod), who)
    a = 2 * np.pi * np.arange(n + 1) / n
    o = np.stack([.0030 * np.sin(a) + .0011 * np.sin(3 * a + 1), .0026 * np.sin(2 * a + 2) + .0008 * np.sin(5 * a), .0034 * np.sin(a + 1.3) + .0009 * np.sin(4 * a + .5)], -1)
    o = o - o[0]
    w = np.radians(np.stack([.7 * np.sin(2 * a + .4), .5 * np.sin(a + 2), .6 * np.sin(3 * a)], -1))
    w = w - w[0]
    # it hangs from the arm: the hand turns about the car, not the car about the wrist
    q = q_exp(w)
    R = mat_from_q(q) @ h.R
    pos = h.car + o - q_rot(q, np.broadcast_to(h.off, (n + 1, 3)))
    c = arm(c, who, "Right", pos, POLE_R, R)
    for b, r in G.local(G.unpack(h.wide if wide else h.x)).items():
        c.q[:, I[b]] = r
    return Out(loopfix(eyes_on(c, who, h.car + o)), loop=True, prop="car", **info(h, car_width_m=WIDE if wide else float(G.BOX[0])))


# the hand while it presses: the index finger nearly straight, the others out of the way (curl, spread, second joint, last joint)
PRESS = dict(Index=(20, 3, 26, 12), Middle=(50, 0, 62, 34), Ring=(58, -2, 66, 36), Little=(60, -4, 62, 34))
PRESS_T = (18, 2, 14, 16, 22)
AWAY = dict(Index=(14, 3, 26, 14), Middle=(26, 0, 40, 22), Ring=(32, -2, 44, 24), Little=(34, -5, 44, 24))
AWAY_T = (12, 4, 12, 10, 14)


def angles(f, t):
    return np.concatenate([np.zeros(4), *[f[k] for k in G.FING], t]).astype(float)


def flick_switch(idle, Out, who=None):
    """Lets go, comes up, one finger on the switch, away."""
    h = hold_of(idle, who)
    n = N_FLICK
    base = left_hand(body(idle, N_HOLD, h.lean, h.nod), who)
    f = np.arange(n)
    c = Clip(base.q[f].copy(), base.p[f].copy())
    lean = track([(0, 0), (12, -.6), (19, 1.6, "!"), (24, 1.0), (n - 1, -1.5)], n)[:, 0]
    for b, k in (("Spine", .3), ("Chest", .3), ("UpperChest", .4)):
        c.rot(b, np.stack([lean * k, 0 * lean, 0 * lean], -1))
    c.rot("Head", np.stack([-lean, 0 * lean, 0 * lean], -1))
    c = left_hand(c, who)
    hand = G.Hand(who or "library")
    K = hand.K
    # the finger on the switch
    Rp = hand_axes(h.phi - 6, h.th + 14)
    xp = angles(PRESS, PRESS_T)
    X, _, _, _ = hand.pose(G.unpack(xp), Rp)
    tip = np.nonzero(hand.part == "Index")[0]
    low = tip[np.argsort(X[tip, 2])[:6]].copy()
    touch = V(*X[low, :2].mean(0), X[tip, 2].min() + .0006)
    sw = h.car + h.A @ V(SWITCH[0], SWITCH[1], 0) + UP * SWITCH[2]
    on = sw - touch
    push = h.A[:, 1] * .005 - UP * .0003  # the lever goes over
    w0 = h.car - h.off
    back = norm(V(*(-h.R[:2, 1]), 0))  # where the hand came from
    P = [(0, *w0), (3, *(w0 + UP * .003)), (8, *(w0 + UP * (.034 + .034 * K) + back * .012)), (14, *(on + UP * .036 + back * .010)), (17, *(on + UP * .028 + back * .004)), (20, *on, "!"), (22, *(on + push)),
         (26, *(on + UP * .040 + back * .02)), (33, *(on + UP * .105 + back * .085)), (n - 1, *(on + UP * .125 + back * .125))]
    pos = track(P, n)
    rk = [(0, h.R), (7, h.R), (15, Rp), (24, Rp), (n - 1, hand_axes(h.phi - 10, h.th - 14))]
    u = track([(k[0], i) for i, k in enumerate(rk)], n)[:, 0]
    i = np.clip(np.floor(u).astype(int), 0, len(rk) - 2)
    qk = q_from_mat(np.stack([k[1] for k in rk]))
    R = mat_from_q(q_slerp(qk[i], qk[i + 1], u - i))
    c = arm(c, who, "Right", pos, POLE_R, R)
    x0 = h.x
    open_ = x0.copy()
    open_[4:20:4] -= (20, 20, 19, 18)
    open_[6:20:4] -= 8
    open_[20:25] += (0, -9, 0, -8, -4)
    shapes = dict(hold=x0, open=np.concatenate([x0[:4], open_[4:]]), press=xp, away=angles(AWAY, AWAY_T))
    c = grip_with(c, "Right", [(0, "hold"), (4, "open"), (10, "open"), (16, "press"), (24, "press"), (32, "away"), (n - 1, "away")], lambda name, side: G.local(G.unpack(shapes[name])))
    c = eyes_on(c, who, h.car)
    g = lambda v: [round(float(a), 4) for a in (v[0], v[2], -v[1])]
    return Out(c, events=[(3, "the fingers let go of the car", None), (20, "the finger is on the switch", sw / h.K), (22, "click", (sw + push) / h.K)], prop="car, standing where grip_car holds it",
               **info(h, impact=round(22 / 30, 3), switch_in_car=g(SWITCH), hand_in_car=h.path(c)))


def into_car(c, who, h, frames=None):
    """How deep the right hand sticks in the car, mm per frame, with the car standing still."""
    hand = G.Hand(who or "library")
    Q, P = where(c, who)
    out = []
    for f in range(len(c)) if frames is None else frames:
        a = {}
        for b in G.HAND[1:]:
            i = I[b]
            q = q_mul(q_inv(REST_Q[i]), c.q[f, i])
            v = 2 * np.arccos(np.clip(abs(q[3]), 0, 1))
            s = np.linalg.norm(q[:3])
            a[b] = np.degrees(q[:3] / max(s, 1e-9) * v * np.sign(q[3]))
        X, _, _, _ = hand.pose(a, mat_from_q(Q[f, I["RightHand"]]))
        q = (X + P[f, I["RightHand"]] - h.car) @ h.A
        out.append(-1000 * min(G.box_dist(q, G.BOX / 2).min(), 0))
    return np.array(out)


def clips(idle, Out):
    """{name: function}"""
    o = {}
    for who in (None,) + PLAYERS:
        e = "" if who is None else "_" + who
        o["grip_car" + e] = lambda who=who: grip_car(idle, Out, who)
        o["grip_wide" + e] = lambda who=who: grip_car(idle, Out, who, True)
        o["flick_switch" + e] = lambda who=who: flick_switch(idle, Out, who)
    return o


if __name__ == "__main__":
    import hero_anim as H
    for who in sys.argv[1:] or ("library",) + PLAYERS:
        who = None if who == "library" else who
        h = hold_of(H.idle, who)
        a, b = grip_car(H.idle, H.Out, who).c, flick_switch(H.idle, H.Out, who).c
        Q, P = where(a, who)
        eye = .5 * (P[0, I["LeftEye"]] + P[0, I["RightEye"]])
        d = h.car - eye
        arm_ = lambda c: np.linalg.norm(where(c, who)[1][:, I["RightHand"]] - where(c, who)[1][:, I["RightUpperArm"]], axis=1).max() / np.linalg.norm(np.diff(bones_of(who)[0].J[[I["RightUpperArm"], I["RightLowerArm"], I["RightHand"]]], axis=0), axis=1).sum()
        e = P[0, I["RightHand"]] - P[0, I["RightLowerArm"]]
        F = h.R[:, 1]
        print("%-12s x%.2f lean %.2f nod %.0f eye %.2f high, car at %s, %.2f m away, %.0f deg down | hand %.0f left, %.0f down, bent %.0f at the wrist | arm %.0f %% / %.0f %% stretched | in the car mm: hold %.1f, flick %s" % (
            who or "library", h.K, h.lean, h.nod, eye[2], np.round(h.car, 2), np.linalg.norm(d), np.degrees(np.arcsin(-d[2] / np.linalg.norm(d))), h.phi, h.th, np.degrees(np.arccos(np.dot(norm(e), F))), 100 * arm_(a), 100 * arm_(b), into_car(a, who, h, [0]).max(),
            " ".join("%.0f" % v for v in into_car(b, who, h))), flush=True)
