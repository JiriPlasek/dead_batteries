"""Big Earl: tools to pose and time him. Clips are posed on the shared human skeleton with his proportions
(earl_rig.SK, 30 fps, build space X right, Y front, Z up); World turns them into his own rigid bones."""
import pickle

import earl_rig as rig
import earl_sculpt as S
from earl_rig import HERO, NAMES, PARENT, SIDES, SK, SP, SQ, SR
from lib import anim
from lib.anim import CQ, Clip, I, N, REST_Q, ik_limb
from lib.common import *  # noqa
from lib.keys import SG, bite, ease, forearm_turn, grip as grip_with, look, loopfix, play, shiver as shake, track, untwist  # noqa: F401
from lib.moves import Pose, hold, keyed, rv
from scipy.interpolate import PchipInterpolator  # noqa: F401
from scipy.ndimage import gaussian_filter1d

BONES = NAMES + ["gun", "cig"]
PAR = np.array([-1 if PARENT[n] is None else NAMES.index(PARENT[n]) for n in NAMES] + [NAMES.index("hips"), NAMES.index("head")])
WELD = {n: rig.ST.c.q[0, I[n]].copy() for n in rig.WELD}
V = lambda *a: np.array(a, float)

# ---------------------------------------------------------------- hands: curls of (knuckle, middle joint, tip), thumb
H = {
    "statue": None,
    "flat": ((2, 3, 3), (3, 4, 3), (4, 5, 3), (5, 5, 3), (-40, 4, 2), 1.15),
    "open": ((8, 14, 8), (12, 18, 10), (15, 20, 10), (17, 20, 10), (-10, 4, 6), 1.1),
    "half": ((22, 36, 20), (30, 42, 24), (34, 44, 26), (36, 44, 26), (-4, 4, 10), .8),
    "claw": ((6, 52, 36), (4, 58, 38), (10, 56, 38), (16, 50, 36), (-8, 4, 26), 1.4),
    "fist": ((76, 104, 55), (82, 108, 58), (84, 108, 58), (86, 106, 58), (16, 4, 46), .25),
    "gun": ((40, 26, 10), (66, 92, 50), (70, 94, 50), (72, 94, 50), (4, 4, 26), .3),
    "point": ((2, 5, 4), (80, 106, 58), (84, 106, 58), (86, 106, 58), (14, 4, 46), .4),
    "pinch": ((46, 50, 22), (30, 40, 22), (34, 42, 24), (36, 42, 24), (12, 4, 26), .5),
    "flicked": ((4, 6, 4), (16, 24, 14), (26, 34, 20), (32, 38, 22), (-6, 4, 6), .9),
    "rope": ((58, 78, 40), (68, 92, 50), (74, 96, 50), (78, 96, 50), (10, 4, 36), .3),
}


def fingers(name, side):
    k = H[name]
    if k is None:
        return {n: rig.ST.c.q[0, I[n]] for n in N if n.startswith(side) and any(f in n for f in ("Thumb", "Index", "Middle", "Ring", "Little"))}
    f = anim.finger_pose(per_finger=dict(zip(("Index", "Middle", "Ring", "Little"), k[:4])), thumb=k[4], spread=k[5])
    return {n: q for n, q in f.items() if n.startswith(side)}


# ---------------------------------------------------------------- boots: rigid from heel to tip
def _boot():
    J = SK.J
    out = {}
    for s in SG:
        f, t = I[s + "Foot"], I[s + "Toes"]
        ball = np.array([J[t][0], J[t][1], 0.0])
        d = norm((J[t] - J[f]) * [1, 1, 0])
        out[s] = dict(v=J[f] - ball, d=d, pts=np.array([d * -.205, d * -.120, d * 0, d * .030, d * .062 + [0, 0, .011]]), roll=d * .034, heel=d * -.200)
    return out


BOOT = _boot()


def ankle(side, k):
    """k (f, 5): where the ball of the boot would be if it stood flat (x, y), how high its lowest point is, heel up (+) or toes up (-)
    in degrees, turn to the left in degrees. Returns ankle positions and world rotations of the foot."""
    k = np.atleast_2d(np.asarray(k, float))
    b, f = BOOT[side], len(k)
    X, Z = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    Y = np.repeat(q_exp(Z[None] * np.radians(k[:, 4:5])), 1, 0)
    ax = np.cross(b["d"], Z)  # the boot's own right
    R = q_mul(Y, q_exp(-ax[None] * np.radians(k[:, 3:4])))
    r = lambda q, v: q_rot(q, np.broadcast_to(v, (f, 3)))
    piv = np.where(k[:, 3:4] > 0, b["roll"], b["heel"])
    pt = q_rot(Y, piv)
    low = np.min([(pt + q_rot(R, p - piv))[:, 2] for p in b["pts"]], 0)
    A = pt + q_rot(R, b["v"] - piv)
    A[:, :2] += k[:, :2]
    A[:, 2] += k[:, 2] - low
    return A, q_mul(R, CQ[I[side + "Foot"]])


class EP(Pose):
    """One frame of Earl. Starts from the statue."""

    def __init__(self, base=None):
        super().__init__(rig.ST if base is None else base, 0, SK)

    def copy(self):
        return EP(self.c)

    def spine(self, bend=0.0, turn=0.0, lean=0.0):
        for b, w in (("Spine", .45), ("Chest", .55)):
            self.c.q[0, I[b]] = rv([bend * w, turn * w, lean * w])
        return self

    def boots(self, L=None, R=None, pole=None):
        for s, k in (("Left", L), ("Right", R)):
            if k is not None:
                a, q = ankle(s, k)
                self.c.ik(s + "Leg", a, knee(k)[0] if pole is None else np.asarray(pole, float), q, sk=SK)
        return self

    def shrug(self, l=0.0, r=0.0):
        return self.add(LeftShoulder=(-l, 0, 0), RightShoulder=(-r, 0, 0))

    def arm(self, side, pos, pole, fing, palm, hand=None, rel="shoulder"):
        """fing: where the fingers point; a number instead of a direction: straight on from the forearm, bent that much towards the palm."""
        if np.ndim(fing) == 0:
            self.hand(side, pos, pole, rel=rel)
            d = norm(self.at(side + "Hand") - self.at(side + "LowerArm"))
            pl = np.asarray(palm, float)
            pl = norm(pl - np.dot(pl, d) * d)
            a = np.radians(fing)
            fing, palm = d * np.cos(a) + pl * np.sin(a), pl * np.cos(a) - d * np.sin(a)
        self.hand(side, pos, pole, fing, palm, rel)
        return self.fist(side, hand) if hand else self

    def fist(self, side, name):
        self.c.q[0, [I[n] for n in fingers(name, side)]] = np.stack(list(fingers(name, side).values()))
        return self


def pose(hips=(0, -.010, .826), rot=(2, 0, 0), spine=(7, 0, 0), head=(8, 0, 0), jaw=0, R=None, L=None, shrug=(0, 0), rh="half", lh="half", base=None):
    """rot: pitch forward, turn left, lean right. R, L: (wrist from the shoulder, elbow direction, fingers, palm[, rel])."""
    p = EP(base)
    p.hips(*hips, pitch=rot[0], yaw=rot[1], roll=rot[2]).spine(*spine).head(*head).jaw(jaw)
    p.set(LeftShoulder=(0, 0, 0), RightShoulder=(0, 0, 0)).shrug(*shrug)
    for s, a, h in (("Left", L or REST_L, lh), ("Right", R or REST_R, rh)):
        p.arm(s, *a[:4], h, *(a[4:] or ("shoulder",)))
    return p


REST_R = ((.170, .040, -.435), (.60, -.80, .05), (-.02, .26, -1), (-1, .10, 0))
REST_L = ((-.163, .050, -.432), (-.60, -.80, .05), (.02, .28, -1), (1, .10, 0))
BELT_L = ((0.000, .146, -.340), (-1.0, -.55, .05), (.34, .06, -.94), (.30, -.95, .05))
BELT_R = ((0.000, .146, -.340), (1.0, -.55, .05), (-.34, .06, -.94), (-.30, -.95, .05))
FOOT_L, FOOT_R = (-.155, .100, 0, 0, 9), (.160, .122, 0, 0, -10)


def knee(k):
    """Knees point where the boot points."""
    a = np.radians(np.atleast_2d(k)[:, 4] * .75)
    return np.stack([-np.sin(a), np.cos(a), 0 * a], -1)


# ---------------------------------------------------------------- planting
def stand(c, L=None, R=None, wl=None, wr=None, pole=None):
    """Keeps the boots on their tracks; w: 1 on the track, 0 as posed."""
    c = c.copy()
    n = len(c)
    for s, k, w in (("Left", L, wl), ("Right", R, wr)):
        if k is None:
            continue
        k = track(k, n) if isinstance(k, list) else np.broadcast_to(np.asarray(k, float), (n, 5))
        a, q = ankle(s, k)
        c.q = ik_limb(SK, c.q, c.p, s + "Leg", a, knee(k) if pole is None else pole, q, 1.0 if w is None else w)
    return c


def planted(keys, L, R, until):
    """Gives every key up to that frame legs that stand on the tracks."""
    for k in keys:
        if k[0] <= until and k[1] is not IDLE_:
            k[1].boots(*[(track(t, until + 1)[k[0]] if isinstance(t, list) else t) for t in (L, R)])
    return keys


IDLE_ = None


def reach(c, side, pos, rot=None, w=1.0, pole=None):
    """Puts a wrist on a track (world)."""
    c = c.copy()
    c.q = ik_limb(SK, c.q, c.p, side + "Arm", pos, pole, rot, w)
    return c


# ---------------------------------------------------------------- weight
RING = dict(Spine=(2.2, 0, 0), Chest=(2.0, 0, 0), Neck=(-1.5, 0, 0), Head=(-3.0, 0, 0), LeftUpperArm=(2.5, 0, 0), RightUpperArm=(2.5, 0, 0), LeftLowerArm=(0, 0, 3), RightLowerArm=(0, 0, -3), Jaw=(3, 0, 0))


def thud(c, f0, amp=1.0, T=7.0, tau=6.0, z=-.010, **bones):
    """The whole hollow man rings after a blow."""
    f = np.arange(len(c)) - f0
    e = np.where(f > 0, np.exp(-np.maximum(f, 0) / tau) * np.sin(2 * np.pi * f / T), 0) * amp
    c.p[:, 2] += z * e
    for b, v in (bones or RING).items():
        c.rot(b, np.asarray(v, float)[None] * e[:, None])
    return c


STRAIN = dict(Spine=.7, Chest=.7, Head=1.0, LeftUpperArm=1.0, RightUpperArm=1.0, LeftLowerArm=1.2, RightLowerArm=1.2, LeftHand=1.5, RightHand=1.5)


def shiver(c, keys, amp=1.0, seed=0, bones=None, speed=1.6):
    """Strain: keys [(frame, strength)]."""
    return shake(c, keys, bones or STRAIN, amp, seed, speed)


# ---------------------------------------------------------------- his own bones
def marks():
    """Cigarette frame, from the sculpt (kept in a file, the fields take a while)."""
    f, src = WORK / "earl_marks.pkl", WORK / "earl_pieces.pkl"
    if f.exists() and f.stat().st_mtime > src.stat().st_mtime:
        return pickle.load(open(f, "rb"))
    S.build_fields()
    c0, d, L, r = S.C["cig"]
    m = dict(cig=(c0, d, L, r))
    pickle.dump(m, open(f, "wb"))
    return m


MARK = marks()
GUN_R, GUN_P = S.gun_frame()
CIG_P = MARK["cig"][0]
CIG_R = frame(MARK["cig"][1], np.array([1.0, 0, 0]))


def rest():
    """Rest frames of all 34 bones: rotations, positions."""
    R, P = rig.frames()
    return np.stack(R + [GUN_R, CIG_R]), np.stack(P + [GUN_P, CIG_P])


REST_R3, REST_P3 = rest()
HI = [I[HERO[n]] for n in NAMES]
G, CI = len(NAMES), len(NAMES) + 1

# how the revolver lies in his right hand (hand axes: X thumb side, Y fingers, Z palm)
_t = np.radians(9)
HELD_R = np.stack([V(0, 0, -1), V(-np.sin(_t), np.cos(_t), 0), V(np.cos(_t), np.sin(_t), 0)], -1)
HELD_P = V(.026, .205, .054)


class World:
    """World rotations (f, 34, 3, 3) and joints (f, 34, 3) of a clip."""

    def __init__(self, c, gun=None, cig=None):
        c = c.copy()
        for n, q in WELD.items():
            c.q[:, I[n]] = q
        self.clip = c
        Q, P = c.world(SK)
        n = len(c)
        self.R, self.P = np.empty((n, len(BONES), 3, 3)), np.empty((n, len(BONES), 3))
        self.R[:, :G], self.P[:, :G] = mat_from_q(Q[:, HI]), P[:, HI]
        for b, par, extra in ((G, "hips", gun), (CI, "head", cig)):
            i = NAMES.index(par)
            rel_r, rel_p = REST_R3[i].T @ REST_R3[b], REST_R3[i].T @ (REST_P3[b] - REST_P3[i])
            self.R[:, b] = self.R[:, i] @ rel_r
            self.P[:, b] = self.P[:, i] + self.R[:, i] @ rel_p
            if extra is not None:
                extra(self, b)

    def bone(self, n):
        i = BONES.index(n)
        return self.R[:, i], self.P[:, i]

    def point(self, bone, rest_point):
        """Track of a point given in the rest pose."""
        i = BONES.index(bone)
        return self.P[:, i] + self.R[:, i] @ (REST_R3[i].T @ (np.asarray(rest_point, float) - REST_P3[i]))


def in_hand(w):
    """Where the revolver is when he holds it."""
    R, P = w.bone("hand_r")
    return R @ HELD_R, P + R @ HELD_P


def mix(b, w, R1, P1, k):
    """Moves bone b towards another frame, k (f,) 0..1."""
    q = q_slerp(q_from_mat(w.R[:, b]), q_from_mat(R1), k)
    w.R[:, b] = mat_from_q(q)
    w.P[:, b] = w.P[:, b] * (1 - k[:, None]) + P1 * k[:, None]


# ---------------------------------------------------------------- his real outline, for floors and contacts
class Shell:
    """Vertices of the finished pieces, each on its bone."""

    def __init__(self, step=1):
        d = pickle.load(open(WORK / "earl_low_shell.pkl", "rb"))
        F = d["F"]
        from earl_cut import PIECES
        t = F.lv.reshape(-1, 3)
        co, bone = [], []
        for i, n in enumerate(d["names"]):
            if n in PIECES:
                v = np.unique(t[(F.pid == i) & (F.kind == 0)])[::step]
                co.append(F.co[v])
                bone.append(np.full(len(v), BONES.index(PIECES[n][1])))
        co, self.bone = np.concatenate(co), np.concatenate(bone)
        self.co = co
        self.loc = np.einsum("nji,nj->ni", REST_R3[self.bone], co - REST_P3[self.bone])

    def low(self, w, bones=None):
        """Lowest point of the wanted bones per frame: height and place."""
        m = np.ones(len(self.bone), bool) if bones is None else np.isin(self.bone, [BONES.index(b) for b in bones])
        b, l = self.bone[m], self.loc[m]
        z = np.einsum("fni,ni->fn", w.R[:, b, 2], l) + w.P[:, b, 2]
        i = z.argmin(1)
        f = np.arange(len(z))
        xy = np.einsum("fij,fj->fi", w.R[f, b[i], :2], l[i]) + w.P[f, b[i], :2]
        return z[f, i], np.concatenate([xy, z[f, i][:, None]], 1)

    def table(self, w, f=-1):
        """Lowest height of every bone in one frame, in centimetres of the model."""
        return {b: round(float(self.low(w, [b])[0][f]) * 100, 1) for b in NAMES if (self.bone == BONES.index(b)).any()}


def above(c, shell, bones=None, start=0, eps=0.0, sm=0.0, **kw):
    """Lifts the whole body where a piece would sink into the floor."""
    z = shell.low(World(c, **kw), bones)[0]
    up = np.maximum(eps - z, 0) * (np.arange(len(c)) >= start)
    if sm:
        up = np.maximum(gaussian_filter1d(up, sm), up)
    c = c.copy()
    c.p[:, 2] += up
    return c


HANDS = {s: [b + x for b in ("hand_", "thumb_", "thumb_2_", "index_", "index_2_", "fingers_", "fingers_2_")] for s, _, x in SIDES}


def settle(c, shell, bones, w=1.0):
    """Lets the whole body down (or up) until the lowest of these pieces rests on the floor."""
    c = c.copy()
    c.p[:, 2] -= shell.low(World(c), bones)[0] * w
    return c


def hands_up(c, shell, start=0, exact=None, lift=0.0):
    """No hand below the floor. exact = {side: (f,) 0..1}: there it also comes down until it rests on it (or hangs `lift` above)."""
    n = len(c)
    f = np.arange(n)
    for s in SG:
        e = np.zeros(n) if exact is None or s not in exact else np.broadcast_to(np.asarray(exact[s], float), (n,))
        l = lift[s] if isinstance(lift, dict) else lift
        for _ in range(3):
            d = l - shell.low(World(c), HANDS[s])[0]
            d = np.where(d > 0, d, d * e) * (f >= start)
            if np.abs(d).max() < .0004:
                break
            _, P = c.world(SK)
            c = reach(c, s, P[:, I[s + "Hand"]] + d[:, None] * [0, 0, 1.0])
    return c


def press(c, s, tilt, on=1.0):
    """Fingers stay flat on the floor while the heel of the hand is up (tilt < 0, degrees)."""
    t = np.radians(np.broadcast_to(np.asarray(tilt, float) * on, (len(c),)))
    for b in ("Index", "Middle", "Ring", "Little"):
        i = I[s + b + "Proximal"]
        c.q[:, i] = q_mul(c.q[:, i], q_exp(np.stack([t, 0 * t, 0 * t], -1)))
    return c


ARM = float(np.linalg.norm(SK.off[I["RightLowerArm"]]) + np.linalg.norm(SK.off[I["RightHand"]]))


def lean_in(c, T, on, most=.978, sm=0.0, wrap=False):
    """Bends him down where an arm would not reach its place on the floor. T = {side: (f, 3) wrist}, on = {side: (f,) 0..1}."""
    n = len(c)
    for _ in range(5):
        _, P = c.world(SK)
        need = np.zeros(n)
        for s in T:
            d = P[:, I[s + "UpperArm"]] - np.broadcast_to(np.asarray(T[s], float), (n, 3))
            l = np.linalg.norm(d, axis=1)
            need = np.maximum(need, np.maximum(l - ARM * most, 0) * np.broadcast_to(on[s], (n,)) / np.maximum(d[:, 2] / l, .3) / .48)
        if need.max() < .002:
            break
        if sm:
            g = np.concatenate([gaussian_filter1d(need[:-1], sm, mode="wrap")] * 2)[:n] if wrap else gaussian_filter1d(need, sm, mode="nearest")
            need = np.maximum(g, need) if not wrap else g * 1.15
        c.rot("Hips", np.degrees(need)[:, None] * [1.0, 0, 0])
    return c


def stick(c, side, bone, W, R, w=1.0, pole=None):
    """A hand that rests on him: W, R = wrist and world rotation (matrix) in the statue pose, carried along by one of his bones (shared name)."""
    Q, P = c.world(SK)
    B = mat_from_q(Q[:, I[bone]]) @ SR[bone].T
    p = P[:, I[bone]] + np.einsum("fij,j->fi", B, np.asarray(W, float) - SP[bone])
    v = None if pole is None else np.einsum("fij,j->fi", B, np.asarray(pole, float))
    return reach(c, side, p, q_from_mat(B @ R), w, v)


ON_BELT = dict(side="Left", bone="Hips", W=SP["LeftHand"], R=SR["LeftHand"], pole=(-1.0, -.55, .05))
ON_BELLY = dict(side="Right", bone="Spine", W=V(.208, .184, 1.015), R=mat_from_q(rig.moves.hand_rot((-1, .10, .10), (-.12, -1, .02))), pole=(1.0, -.45, -.25))
