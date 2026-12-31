"""Clip sets of the horde, fitted to each body and written into the GLBs.
venv: python crowd_anim.py shambler_a [...]     (--strip: stick-figure preview only)"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import anim, crowd, skel  # noqa
from lib import moves as mv
from lib.anim import CANON, CR, Clip, I, cmu, jk, ual
from lib.moves import Pose, above_floor, additive, hold, keyed, loop_len, mix, posture, start_from, sway

LOOPS = ("idle", "walk", "run", "aim")


# ---------------------------------------------------------------- body
def body_skeleton(d):
    """Joint offsets plus sole points measured on the finished mesh."""
    A = d["atlas"]
    J = d["J"]
    sole = {}
    for s in ("Left", "Right"):
        w = A.W[:, [skel.HERO_IDX[s + "Foot"], skel.HERO_IDX[s + "Toes"]]].sum(1) > 0.5
        q = A.co[w]
        z = q[:, 2].min()
        low = q[q[:, 2] < z + 0.02]
        f, t = J[s + "Foot"], J[s + "Toes"]
        dirn = norm(np.array([t[0] - f[0], t[1] - f[1], 0]))
        a = (low - f) @ dirn
        heel = np.array([*(f + dirn * a.min())[:2], z])
        tip = np.array([*(f + dirn * a.max())[:2], z + 0.004])
        ball = np.array([t[0], t[1], z])
        sole[s] = (heel, ball, tip)
    return anim.Skeleton(J, sole)


class Skin:
    """Moves the low mesh with a clip, to find out what touches the floor."""

    def __init__(self, d, step=2):
        A = d["atlas"]
        rigid = [d["names"].index(n) for n in d["extra"].get("rigid", {}) if n not in d["extra"].get("solid", ())]
        v = np.unique(A.lv[A.tris()][~np.isin(A.pid, rigid)])[::step]
        W = A.W[v]
        self.ix = np.argsort(-W, 1)[:, :4]
        self.w = np.take_along_axis(W, self.ix, 1)
        self.w /= self.w.sum(1, keepdims=True)
        J = np.stack([np.asarray(d["J"][n], float) for n in skel.HERO_NAMES])
        loc = A.co[v][:, None] - J[self.ix]
        self.loc = np.einsum("nkji,nkj->nki", CR[self.ix], loc)

    def z(self, clip, sk):
        return self.zv(clip, sk).min(1)

    def zv(self, clip, sk):
        """Height of every vertex in every frame."""
        Q, P = clip.world(sk)
        z = np.zeros((len(clip), len(self.ix)))
        for k in range(4):
            q = Q[:, self.ix[:, k]]
            z += self.w[:, k] * (q_rot(q, np.broadcast_to(self.loc[:, k], q.shape[:2] + (3,)))[..., 2] + P[:, self.ix[:, k], 2])
        return z

    def regions(self):
        """Vertex index lists per body region."""
        nm = np.array([skel.HERO_NAMES[i].replace("Left", "L").replace("Right", "R") for i in self.ix[:, 0]])
        reg = {"head": ("Head", "Jaw"), "chest": ("UpperChest", "Chest"), "hips": ("Hips",), **{s + k: tuple(s + b for b in v) for s in "LR" for k, v in
               {"thigh": ("UpperLeg",), "shin": ("LowerLeg",), "foot": ("Foot", "Toes"), "arm": ("LowerArm", "Hand")}.items()}}
        return {k: np.nonzero(np.isin(nm, v))[0] for k, v in reg.items() if np.isin(nm, v).any()}

    def report(self, clip, sk):
        """Lowest point (cm) of each body region in the last frame."""
        z = self.zv(clip.trim(len(clip) - 1), sk)[-1] * 100
        return " ".join("%s %.0f" % (k, z[i].min()) for k, i in self.regions().items())


LIE = (("Hips", 0), ("Spine", 0), ("Chest", 0), ("Neck", 0), ("LeftUpperLeg", 0), ("RightUpperLeg", 0), ("LeftLowerLeg", 0), ("RightLowerLeg", 0),
       ("LeftUpperArm", 0), ("LeftUpperArm", 2), ("RightUpperArm", 0), ("RightUpperArm", 2))


def lie_down(c, sk, skin, w):
    """Bends a fallen body a few degrees here and there until chest, hips, limbs and head rest on the floor."""
    from scipy.optimize import least_squares
    reg = skin.regions()
    k = sk.leg / CANON.leg
    pull = {"head": 0.5, "chest": 1.0, "hips": 1.0, "Lthigh": 0.0, "Rthigh": 0.0, "Lshin": 0.15, "Rshin": 0.15, "Lfoot": 0.8, "Rfoot": 0.8, "Larm": 0.7, "Rarm": 0.7}

    def bent(x, v, w):
        q, p = x.q.copy(), x.p.copy()
        p[:, 2] += v[0] * 0.01 * k * w
        for a, (b, ax) in zip(v[1:], LIE):
            r = np.zeros((len(x), 3))
            r[:, ax] = np.radians(a) * w
            q[:, I[b]] = q_mul(q[:, I[b]], q_exp(r))
        return anim.Clip(q, p, x.name)
    last = c.trim(len(c) - 1)

    def res(v):
        z = skin.zv(bent(last, v, np.ones(1)), sk)[0] / k * 100
        out = [np.where(z[i].min() < 0, -2.5, pull[n]) * z[i].min() for n, i in reg.items()]
        return np.concatenate([out, v * np.r_[0.02, 0.22, 0.22, 0.22, 0.12, 0.12, 0.12, 0.18, 0.18, 0.14, 0.14, 0.14, 0.14]])
    lim = np.r_[30, 14, 12, 12, 30, 22, 22, 25, 25, 28, 28, 28, 28].astype(float)
    x0 = np.zeros(13)
    # knees only bend one way
    lo, hi = -lim, lim.copy()
    for j, s in ((7, "Left"), (8, "Right")):
        bend = np.degrees(anim.q_log(q_mul(anim.q_inv(anim.REST_Q[I[s + "LowerLeg"]]), last.q[0, I[s + "LowerLeg"]])))[0]
        hi[j] = np.clip(-bend, 0.01, lim[j])
    v = least_squares(res, x0, bounds=(lo, hi), diff_step=0.02, x_scale=5.0, max_nfev=40).x
    return bent(c, v, w)


def settle(clip, sk, skin, lying=False):
    """No vertex under the floor; bodies that lie down actually lie on it."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    c = clip.copy()
    k = sk.leg / CANON.leg
    z = skin.z(c, sk)
    if lying and c.p[-1, 2] / k < 0.30:
        c = lie_down(c, sk, skin, smoothstep(0.45, 0.24, c.p[:, 2] / k) if (c.p[:, 2] / k).max() > 0.45 else np.ones(len(c)))
        z = skin.z(c, sk)
    up = np.maximum(-z, 0)
    if lying:
        w = smoothstep(0.52, 0.30, c.p[:, 2] / k)
        off = up * (1 - w) - z * w
    else:
        off = up
    if np.abs(off).max() > 1e-4:
        off = gaussian_filter1d(np.maximum(off, maximum_filter1d(up, 3)) if not lying else off, 1.2, mode="nearest")
        c.p[:, 2] += off
        for _ in range(3):  # what the smoothing let slip through
            z = skin.z(c, sk)
            if z.min() > -0.004:
                break
            c.p[:, 2] += gaussian_filter1d(maximum_filter1d(np.maximum(-z, 0), 5), 0.8, mode="nearest")
    return c


def ground_speed(clip, sk):
    """How fast the floor should move under an in-place cycle (m/s): the lowest sole point is the one that carries."""
    Q, P = clip.world(sk)
    q = np.concatenate([sk.sole_world(Q, P, s) for s in ("Left", "Right")], 1)  # (f, 6, 3)
    k = sk.leg / CANON.leg
    j = np.argmin(q[..., 2], 1)[:-1]
    f = np.arange(len(q) - 1)
    d = q[f + 1, j] - q[f, j]
    ok = (q[f, j, 2] < 0.02 * k) & (np.abs(d[:, 2]) < 0.006 * k) & (d[:, 1] < 0)
    return float(np.median(-d[ok, 1]) * 30) if ok.sum() > 2 else 0.0


# ---------------------------------------------------------------- arms that hold things, solved on the actual body
def chest_frame(c, sk):
    Q, P = c.world(sk)
    R = mat_from_q(Q[:, I["UpperChest"]])
    return P, np.stack([-R[..., 0], R[..., 2], R[..., 1]], -1), P[:, I["UpperChest"]]  # columns: right, front, up


def at_chest(c, sk, v):
    """Offsets (right, front, up) in metres of a 1.8 m body -> world points."""
    _, F, o = chest_frame(c, sk)
    v = np.broadcast_to(np.asarray(v, float) * sk.leg / CANON.leg, (len(c), 3))
    return o + np.einsum("fij,fj->fi", F, v)


def chest_dir(c, sk, v):
    _, F, _ = chest_frame(c, sk)
    return np.einsum("fij,fj->fi", F, np.broadcast_to(np.asarray(v, float), (len(c), 3)))


def bone_of(d, name):
    return next(b for b in d["extra"]["bones"] if b[0] == name)


def hold_weapon(c, sk, d, grip, dirn, up=(0, 0, 1), fore=None, wr=1.0, wl=1.0, pole_r=(0.7, -0.5, -0.7), pole_l=(-0.6, -0.1, -1.0)):
    """Puts the grip at world point `grip`, muzzle along `dirn`; fore: distance of the left hand along the barrel."""
    _, _, o, Rw = bone_of(d, "Weapon")
    J = sk.J
    k = sk.leg / CANON.leg
    H = CR[I["RightHand"]]
    n = len(c)
    b = lambda v: np.broadcast_to(np.asarray(v, float), (n, 3))
    y = norm(b(dirn))
    z = norm(b(up) - np.sum(b(up) * y, -1, keepdims=True) * y)
    W = np.stack([np.cross(y, z), y, z], -1)
    RH = W @ (H.T @ Rw).T
    ph = b(grip) - np.einsum("fij,j->fi", RH, H.T @ (o - J[I["RightHand"]]))
    c.q = anim.ik_limb(sk, c.q, c.p, "RightArm", ph, b(pole_r), q_from_mat(RH), wr)
    if fore is not None:
        fp = b(grip) + W[..., 1] * fore * k + W[..., 2] * 0.0 * k
        fi = norm(W[..., 0] * 0.86 + W[..., 1] * 0.42 + W[..., 2] * 0.28)
        pa = norm(W[..., 2] - np.sum(W[..., 2] * fi, -1, keepdims=True) * fi)
        RL = np.stack([np.cross(fi, pa), fi, pa], -1)
        c.q = anim.ik_limb(sk, c.q, c.p, "LeftArm", fp - fi * 0.075 * k - pa * 0.034 * k, b(pole_l), q_from_mat(RL), wl)
    return anim.spread_twist(c, 0.5)


def hold_shield(c, sk, d, ua, fa, front, w=1.0):
    """Left arm behind the shield. ua, fa: world directions of upper arm and forearm; the plate turns towards `front`."""
    _, _, o, F = bone_of(d, "Shield")
    n = len(c)
    b = lambda v: np.broadcast_to(np.asarray(v, float), (n, 3))
    w = np.broadcast_to(np.asarray(w, float), (n,))
    k = I["LeftLowerArm"]
    q0 = c.q.copy()
    _, P = c.world(sk)
    J = sk.J
    ua = norm(b(ua))
    wrist = P[:, I["LeftUpperArm"]] + ua * np.linalg.norm(J[k] - J[I["LeftUpperArm"]]) + norm(b(fa)) * np.linalg.norm(J[I["LeftHand"]] - J[k])
    q = anim.ik_limb(sk, c.q, c.p, "LeftArm", wrist, ua, None, 1.0)
    Q, _ = sk.fk(q, c.p)
    ax = q_rot(Q[:, k], b((0, 1, 0)))
    out = q_rot(Q[:, k], b(CR[k].T @ F[:, 1]))
    f = b(front) - np.sum(b(front) * ax, -1, keepdims=True) * ax
    a = np.arctan2(np.sum(np.cross(out, norm(f)) * ax, -1), np.sum(out * norm(f), -1))
    q[:, k] = q_mul(q[:, k], q_exp(np.stack([0 * a, a, 0 * a], -1)))
    q[:, I["LeftHand"]] = anim.REST_Q[I["LeftHand"]]
    for i in (I["LeftUpperArm"], k, I["LeftHand"]):
        q0[:, i] = q_slerp(q0[:, i], q[:, i], w)
    c.q = q0
    return c


# ================================================================ the dead
def zombie_jaw(clips, deg):
    for k, v in clips.items():
        c = v[0]
        if np.abs(anim.q_log(c.q[:, I["Jaw"]])).max() < 1e-3 or k in LOOPS:
            c.rot("Jaw", (deg, 0, 0))
    return clips


def set_shambler_a():
    idle = sway(posture(ual("Zombie_Idle_Loop"), Head=(0, 0, 7), Chest=(0, 4, 0)), "Head", (0, 5, 4), 1, 0.2)
    idle = loop_len(idle, 54)
    walk = sway(posture(ual("Zombie_Walk_Fwd_Loop"), Head=(0, 0, 6)), "Head", (0, 0, 6), 1, 0.1)
    run = mix(mv.stride(ual("Jog_Fwd_Loop"), 0.50, 0.8, 0.8), walk)
    run = above_floor(loop_len(posture(run, Spine=(6, 0, 0), Chest=(6, 0, 0), Head=(-10, 0, 6)), 24))
    a1 = start_from(idle, ual("Zombie_Scratch").speed(1.45), 4)
    a1 = mv.enter_leave(a1, idle, 0, 8)
    a2, e2 = mv.lunge_bite(idle, 0.95)
    hit, eh = mv.flinch(idle, 1.4, 24)
    return zombie_jaw({"idle": (idle,), "walk": (walk,), "run": (run,), "attack": (a1, 13), "attack2": (a2, e2), "hit": (hit, eh),
                       "death_back": (start_from(idle, ual("Death01").trim(5).speed(1.15), 6),), "death_front": (mv.death_front(idle, 3, 1.0, 1, 10),)}, 9)


def set_shambler_b():
    """Drags the left leg, head on one shoulder."""
    tilt = dict(Head=(4, 0, -16), Neck=(0, 0, -8), UpperChest=(4, 0, -4))
    base = Pose(ual("Idle_Loop")).hips(dz=-0.035, dx=0.02, pitch=4, roll=5).spine(14, -6, -7).head(8, 0, -24)
    base.foot("Left", -0.15, -0.10, heel=16, yaw=24).foot("Right", 0.09, 0.05)
    base.hand("Left", (-0.09, 0.04, -0.49), fingers=(0, 0.2, -1), palm=(1, 0.2, 0)).hand("Right", (0.14, 0.20, -0.40), fingers=(-0.1, 0.8, -0.6), palm=(-0.5, -0.2, -0.8))
    mv.claws(base)
    idle = additive(base, loop_len(ual("Zombie_Idle_Loop").mirror(), 66), 0.75)
    idle = mv.keep_feet(sway(sway(idle, "Head", (6, 0, 6), 1, 0.3), "Chest", (0, 3, 3), 1))
    walk = mv.cycle("91_24", 0.8, 99, 40, 80)
    walk = posture(loop_len(walk, 50), **tilt)
    w2 = loop_len(ual("Zombie_Walk_Fwd_Loop").mirror(), 50)
    walk = walk.blend(w2, 0.55, mv.arm("Right"))
    walk = above_floor(anim.set_fingers(walk, anim.CLAW))
    j = mv.stride(ual("Jog_Fwd_Loop"), 0.62, 0.8)
    run = mix(j, walk, w=0.8).blend(walk.resample(len(j)), 0.42, ["LeftUpperLeg", "LeftLowerLeg", "LeftFoot"])
    run = above_floor(loop_len(posture(run, Chest=(10, 0, 0), LeftUpperArm=(24, 0, 0), RightUpperArm=(20, 0, 0)), 26))
    a1, e1 = mv.swipe(idle, "Right", 1.15, 1.0, 0.18)
    a2, e2 = mv.overhead(idle, 1.1, 0.8)
    hit, eh = mv.flinch(idle, 1.5, -26, 1.1)
    back = start_from(idle, cmu("90_18", 0.60, 2.35).smooth(0.8), 7)
    return zombie_jaw({"idle": (idle,), "walk": (walk,), "run": (run,), "attack": (a1, e1), "attack2": (a2, e2), "hit": (hit, eh),
                       "death_back": (back,), "death_front": (mv.death_front(idle, 8, 0.92, -1, -16),)}, 13)


def set_shambler_c():
    """Heavy, one-armed; the trunk does the work."""
    base = Pose(ual("Idle_Loop")).hips(dz=-0.05, pitch=6).spine(20, 0, 3).head(-4, 6, 8)
    base.foot("Left", -0.15, 0.04, yaw=14).foot("Right", 0.15, -0.04, yaw=-16)
    base.hand("Right", (0.20, 0.06, -0.47), fingers=(0, 0.25, -1), palm=(-0.6, -0.5, 0)).hand("Left", (-0.24, 0.10, -0.30), (-1, -0.4, 0.1))
    mv.claws(base)
    idle = additive(base, loop_len(ual("Idle_Loop"), 84), 1.6)
    idle = mv.keep_feet(sway(sway(idle, "Spine", (3, 0, 4), 1), "Head", (4, 6, 0), 1, 0.35))
    walk = mv.cycle("104_03", 0.8, 99, 50, 80)
    walk = loop_len(walk, 56)
    arms = hold(base, len(walk))
    walk = walk.blend(arms, 0.80, mv.ARMS)
    walk = sway(sway(posture(walk, Spine=(10, 0, 0), Chest=(8, 0, 0), Head=(-10, 0, 8)), "Chest", (0, 9, 0), 1, 0.25), "RightUpperArm", (14, 0, 0), 1, 0.05)
    walk = above_floor(sway(walk, "LeftUpperArm", (14, 0, 0), 1, 0.55))
    run = mv.cycle("77_22", 0.8, 99, 34, 60)
    run = run.blend(hold(base, len(run)), 0.6, mv.ARMS)
    run = above_floor(loop_len(sway(sway(run, "RightUpperArm", (24, 0, 0), 1), "LeftUpperArm", (24, 0, 0), 1, 0.5), 25))
    a1, e1 = mv.swipe(idle, "Right", 1.25, 1.15, 0.26)
    a1 = a1.blend(additive(idle.trim(0, 1), a1, 0.35, bones=mv.arm("Left")), 1.0, mv.arm("Left"))
    a2, e2 = mv.overhead(idle, 1.2, 1.0, both=False)
    a2 = a2.blend(additive(idle.trim(0, 1), a2, 0.4, bones=mv.arm("Left")), 1.0, mv.arm("Left"))
    hit, eh = mv.flinch(idle, 1.0, 14, 1.25)
    return zombie_jaw({"idle": (idle,), "walk": (walk,), "run": (run,), "attack": (a1, e1), "attack2": (a2, e2), "hit": (hit, eh),
                       "death_back": (start_from(idle, jk("knockdown").smooth(0.8).speed(0.85), 6),), "death_front": (mv.death_front(idle, 12, 0.88, 1, -8),)}, 8)


def pounce(base, t=1.0):
    b = Pose(base)
    L, R = b.at("LeftToes"), b.at("RightToes")
    a = mv.claws(Pose(base).hips(dy=-0.08, dz=-0.10, pitch=34).spine(26, 0, 0).head(-46, 0, 0).jaw(16))
    a.foot("Left", L[0], L[1], heel=12).foot("Right", R[0], R[1], heel=20)
    u = mv.claws(Pose(base).hips(dy=0.18, dz=0.18, pitch=26).spine(-10, 0, 0).head(-24, 0, 0).jaw(40))
    f = mv.claws(Pose(base).hips(dy=0.34, dz=0.30, pitch=34).spine(4, 0, 0).head(-34, 0, 0).jaw(44))
    g = mv.claws(Pose(base).hips(dy=0.36, dz=-0.10, pitch=40).spine(28, 0, 0).head(-46, 0, 0).jaw(10))
    for s, q in (("Left", L), ("Right", R)):
        m = -1 if s == "Left" else 1
        a.hand(s, (0.34 * m, -0.24, -0.30), (0.6 * m, -1, 0.2), (0.2 * m, -0.3, -1), (0, 1, 0), rel="chest")
        h = u.at("Hips")
        u.ankle(s, (0.12 * m, h[1] - 0.34 - 0.06 * m, h[2] - 0.62), (0, 1, 0.1), q_mul(mv.rv([-55, 0, 0]), anim.CQ[I[s + "Foot"]]))
        u.hand(s, (0.24 * m, 0.42, 0.26), (m, 0, 0.1), (0, 1, 0.5), (0, 0.5, -1), rel="chest")
        h = f.at("Hips")
        f.ankle(s, (0.13 * m, h[1] - 0.22 + 0.10 * m, h[2] - 0.50), (0, 1, 0.2), q_mul(mv.rv([-40, 0, 0]), anim.CQ[I[s + "Foot"]]))
        f.hand(s, (0.20 * m, 0.55, 0.12), (m, 0, 0.1), (0, 1, 0), (0, 0, -1), rel="chest")
        g.foot(s, q[0], q[1] + 0.32 + 0.06 * m, heel=16)
        g.hand(s, (0.12 * m, 0.40, -0.40), (m, 0, 0.3), (0, 0.6, -0.9), (0, -0.7, -0.5), rel="chest")
    mid = mv.claws(Pose(base).hips(dy=0.16, dz=-0.02))
    mid.foot("Left", L[0], L[1] + 0.14, z=0.05, heel=20).foot("Right", R[0], R[1] + 0.20, heel=8)
    T = np.round(np.array([0, 7, 11, 15, 20, 23, 29, 36]) * t)
    g2 = g.copy().hips(dz=-0.02)
    return above_floor(keyed(list(zip(T, (b, a, u, f, g, g2, mid, b))))), int(T[4])


def set_sprinter():
    """Never quite still, then far too fast."""
    cr = ual("Crouch_Idle_Loop")
    base = Pose(cr).hips(dz=0.20, pitch=30).spine(26, 6, 0).head(-44, 0, 8)
    base.foot("Left", -0.13, 0.13, yaw=10).foot("Right", 0.14, -0.15, yaw=-18, heel=14)
    base.hand("Left", (-0.16, 0.26, -0.36), fingers=(0.2, 0.9, -0.4), palm=(0.4, -0.2, -0.9)).hand("Right", (0.22, 0.16, -0.38), fingers=(-0.2, 0.8, -0.6), palm=(-0.4, -0.3, -0.9))
    mv.claws(base).jaw(12)
    idle = additive(base, loop_len(cr, 60), 1.0)
    idle = mv.keep_feet(sway(idle, "Chest", (4, 5, 0), 2))
    for a, v in ((0.18, (0, 34, 10)), (0.27, (10, -26, -12)), (0.62, (-8, 20, 18)), (0.66, (0, -30, -14)), (0.71, (8, 24, 10))):
        idle = mv.jerk(idle, "Head", v, a, 1.6)
    idle = mv.jerk(mv.jerk(idle, "RightUpperArm", (0, 0, 22), 0.24, 2.0), "LeftLowerArm", (0, 0, -30), 0.68, 1.8)
    walk = ual("Crouch_Fwd_Loop")
    walk = posture(walk, Hips=(8, 0, 0), Chest=(8, 0, 0), Head=(-22, 0, 0))
    walk = mv.raise_hips(walk, 0.15)
    walk = walk.blend(hold(base, len(walk)), 0.55, mv.ARMS)
    walk = above_floor(loop_len(sway(sway(walk, "LeftUpperArm", (18, 0, 0), 1), "RightUpperArm", (18, 0, 0), 1, 0.5), 38))
    run = posture(ual("Sprint_Loop"), Spine=(8, 0, 0), Chest=(8, 0, 0), Head=(-20, 0, 0))
    n = len(run)
    t = np.arange(n) / (n - 1) * 2 * np.pi
    fl = keyed([(0, Pose(run, 0).hand("Left", (-0.30, 0.42, 0.10), (-1, 0, -0.3), (0, 1, 0.2), (0, 0.2, -1), rel="chest").hand("Right", (0.44, -0.34, 0.02), (1, -0.4, 0.2), (0.3, -0.6, 0.4), (0, 1, 0), rel="chest")),
                (n // 2, Pose(run, n // 2).hand("Left", (-0.46, -0.30, 0.20), (-1, -0.4, 0.2), (-0.3, -0.5, 0.7), (0, 1, 0), rel="chest").hand("Right", (0.26, 0.46, 0.16), (1, 0, -0.3), (0, 1, 0.3), (0, 0.2, -1), rel="chest")),
                (n - 1, Pose(run, 0).hand("Left", (-0.30, 0.42, 0.10), (-1, 0, -0.3), (0, 1, 0.2), (0, 0.2, -1), rel="chest").hand("Right", (0.44, -0.34, 0.02), (1, -0.4, 0.2), (0.3, -0.6, 0.4), (0, 1, 0), rel="chest"))])
    run = run.blend(fl, 0.72, mv.ARMS)
    anim.set_fingers(run, anim.CLAW)
    run.rot("Head", np.stack([6 * np.sin(2 * t), 9 * np.sin(t + 0.7), 11 * np.sin(2 * t + 1)], -1))
    run.rot("Jaw", (22, 0, 0))
    run = above_floor(loop_len(run, 18))
    a1, e1 = mv.swipe(idle, "Right", 0.62, 1.1, 0.26, jaw=30)
    a1b, _ = mv.swipe(idle, "Left", 0.62, 1.1, 0.20, jaw=34)
    k = int(round(18 * 0.62)) + 2
    a1 = a1.trim(0, k + 4).concat(a1b.trim(3), 4)
    a2, e2 = pounce(idle, 0.95)
    hit, eh = mv.flinch(idle, 1.3, 34, 0.75)
    df = mv.death_front(idle, 21, 1.45, -1, 14)
    db = start_from(idle, ual("Hit_Knockback").speed(0.80), 3)
    db = db.concat(hold(db.trim(len(db) - 1), 12))
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "attack": (a1, e1), "attack2": (a2, e2), "hit": (hit, eh), "death_back": (db,), "death_front": (df,)}


def set_bloater():
    """Waddles with the arms held off a body that will not let them hang."""
    base = Pose(ual("Idle_Loop")).hips(dy=0.02, dz=-0.02, pitch=-7).spine(-6, 0, 0).head(12, 0, 4)
    base.foot("Left", -0.23, 0.02, yaw=24).foot("Right", 0.23, 0.0, yaw=-24)
    base.hand("Left", (-0.36, 0.10, -0.36), (-1, -0.5, -0.1), (-0.25, 0.35, -0.9), (0.9, 0.3, -0.2)).hand("Right", (0.36, 0.08, -0.36), (1, -0.5, -0.1), (0.25, 0.35, -0.9), (-0.9, 0.3, -0.2))
    idle = additive(base, loop_len(ual("Idle_Loop"), 72), 1.0)
    idle = mv.keep_feet(sway(sway(sway(idle, "Spine", (4.5, 0, 0), 2), "Chest", (-4, 0, 0), 2, 0.08), "Head", (4, 0, 5), 1, 0.2))
    idle = sway(sway(idle, "LeftUpperArm", (0, 0, 4), 2, 0.1), "RightUpperArm", (0, 0, -4), 2, 0.1)

    def waddle(src, n, roll, wide, arm):
        c = loop_len(src, n)
        c = c.blend(hold(base, len(c)), 0.85, mv.UPPER)
        t = np.arange(len(c)) / n * 2 * np.pi
        # weight rolls over the standing leg
        QL = c.world()[1]
        ph = np.unwrap(np.angle(np.exp(1j * t)))
        dz = QL[:, I["RightFoot"], 2] - QL[:, I["LeftFoot"], 2]
        a = np.angle(np.sum(dz * np.exp(-1j * t)))
        lean = np.sin(ph + a + np.pi / 2)  # +1 when the right foot is in the air
        c.p[:, 0] += -0.045 * roll / 8 * lean
        feet = {s: QL[:, I[s + "Foot"]].copy() for s in ("Left", "Right")}
        frot = {s: c.world()[0][:, I[s + "Foot"]].copy() for s in ("Left", "Right")}
        c.rot("Hips", np.stack([0 * t, 0 * t, -roll * lean], -1))
        for b, w in (("Spine", 0.5), ("Chest", 0.7), ("UpperChest", 0.4)):
            c.rot(b, np.stack([0 * t, 0 * t, roll * w * lean * 0.8], -1))
        for s, m in (("Left", -1), ("Right", 1)):
            f = feet[s]
            f[:, 0] += wide * m
            f[:, 1] *= 0.80
            c.q = anim.ik_limb(CANON, c.q, c.p, s + "Leg", f, np.array([0.45 * m, 1, 0]), q_mul(np.broadcast_to(mv.rv([0, 0, -16 * m]), frot[s].shape), frot[s]))
        c.rot("LeftUpperArm", np.stack([arm * np.sin(ph + a), 0 * t, 0 * t], -1))
        c.rot("RightUpperArm", np.stack([-arm * np.sin(ph + a), 0 * t, 0 * t], -1))
        return above_floor(c)
    walk = waddle(ual("Walk_Loop"), 44, 9, 0.11, 12)
    run = waddle(mv.stride(ual("Jog_Fwd_Loop"), 0.55, 0.7, 0.7), 26, 12, 0.10, 26)
    b = Pose(idle)
    L, R = b.at("LeftToes"), b.at("RightToes")

    def st(dy, dz, pitch, bend, nod, step, hand, j=10, heel=0):
        p = Pose(idle).hips(dy=dy, dz=dz, pitch=pitch).spine(bend, 0, 0).head(nod, 0, 0).jaw(j)
        p.foot("Left", L[0], L[1], heel=heel, yaw=24).foot("Right", R[0], R[1] + step, yaw=-20)
        for s in ("Left", "Right"):
            m = -1 if s == "Left" else 1
            p.hand(s, (hand[0] * m, hand[1], hand[2]), (m, -0.6, 0), rel="chest")
        return p
    # belly bump
    w = st(-0.12, -0.06, 14, 18, -14, 0, (0.46, 0.16, -0.24))
    c1 = st(0.24, -0.02, -20, -16, 22, 0.28, (0.50, -0.20, -0.10), 24, 18)
    e = st(0.22, -0.05, -10, -6, 10, 0.28, (0.48, 0.0, -0.26), 12, 14)
    a1 = above_floor(keyed([(0, b), (10, w), (16, c1), (21, e), (36, b)], lag={"Head": 1.5, "LeftHand": 1.5, "RightHand": 1.5, "LeftLowerArm": 0.8, "RightLowerArm": 0.8}))
    # empties himself over the audience
    h1 = st(-0.08, 0.0, -14, -22, -22, 0, (0.40, 0.02, -0.34), 8)
    h2 = st(0.10, -0.10, 20, 30, -34, 0.18, (0.38, 0.22, -0.38), 46, 8)
    h3 = st(0.11, -0.12, 24, 34, -26, 0.18, (0.38, 0.20, -0.40), 48, 8)
    h4 = st(0.05, -0.06, 14, 18, 6, 0.18, (0.38, 0.14, -0.40), 22, 4)
    a2 = keyed([(0, b), (13, h1), (19, h2), (24, h3), (28, h2), (33, h3), (38, h2), (46, h4), (60, b)])
    hit, eh = mv.flinch(idle, 0.8, 10, 1.3, 0.06)
    for i in range(8, len(hit)):
        pass
    # too round to lie on the front: goes to the knees and slumps over the belly
    y0 = b.c.p[0, 1]

    def kneel(z, pitch, bend, nod, hands, dy=0.0):
        p = Pose(idle).hips(y=y0 + 0.10 + dy, z=z, pitch=pitch).spine(bend, 0, 3).head(nod, 10, 10).jaw(18)
        for s, x in (("Left", -0.26), ("Right", 0.27)):
            p.ankle(s, (x, y0 - 0.30, 0.10), (0.35 * np.sign(x), 1, -0.4), q_mul(mv.rv([-62, 0, 0]), anim.CQ[I[s + "Foot"]]))
            m = np.sign(x)
            p.hand(s, (hands[0] * m, hands[1], hands[2]), (m, -0.6, 0.2))
        return p
    s1 = st(0.05, -0.02, -14, -18, -20, 0, (0.52, -0.10, -0.06), 26, 6)
    s2 = Pose(idle).hips(dy=0.06, dz=-0.24, pitch=6).spine(4, 0, 0).head(20, 0, 8)
    s2.foot("Left", L[0], L[1], heel=30, yaw=24).foot("Right", R[0], R[1], heel=36, yaw=-24)
    s2.hand("Left", (-0.36, 0.10, -0.34)).hand("Right", (0.36, 0.08, -0.34))
    s3 = kneel(0.50, 4, 4, 26, (0.34, 0.12, -0.36))
    s4 = kneel(0.46, 40, 22, 30, (0.30, 0.20, -0.42), 0.10)
    s5 = kneel(0.48, 34, 18, 22, (0.32, 0.18, -0.42), 0.09)
    s6 = kneel(0.45, 42, 26, 40, (0.28, 0.20, -0.44), 0.10)
    df = keyed([(0, b), (6, s1), (16, s2), (24, s3), (33, s4), (37, s5), (43, s6), (60, s6)], lag={"Head": 1.5})
    db = start_from(idle, ual("Death01").trim(5).speed(0.9), 8)
    db = db.blend(hold(base, len(db)), 0.45, mv.ARMS)
    return zombie_jaw({"idle": (idle,), "walk": (walk,), "run": (run,), "attack": (a1, 16), "attack2": (above_floor(a2), 19), "hit": (hit, eh), "death_back": (db,), "death_front": (above_floor(df),)}, 7)


# ================================================================ the armed
def set_gunhand():
    st = Pose(ual("Idle_Loop")).hips(dz=-0.035, pitch=3, yaw=-24).spine(5, 8, 0).head(2, 14, 0)
    st.foot("Left", -0.10, 0.17, yaw=2).foot("Right", 0.15, -0.15, yaw=-46, heel=2)
    idle = additive(st, loop_len(ual("Idle_Loop"), 76), 1.2)
    idle = mv.keep_feet(sway(idle, "Head", (0, 9, 0), 1, 0.1))
    ap = Pose(ual("Idle_Loop")).hips(dy=0.02, dz=-0.055, pitch=5, yaw=-36).spine(9, 16, 3).head(8, 20, 12)
    ap.foot("Left", -0.08, 0.22, yaw=-6).foot("Right", 0.16, -0.20, yaw=-58, heel=0)
    aim = mv.keep_feet(additive(ap, loop_len(ual("Idle_Loop"), 60), 0.45))
    rec = Pose(ap).hips(dy=-0.030, dz=0.0).add(Spine=(-3, -3, 0), Chest=(-4, -4, 0), Neck=(3, 0, 0), Head=(-4, 0, 0))
    rec.foot("Left", -0.08, 0.22, yaw=-6).foot("Right", 0.16, -0.20, yaw=-58)
    shoot = keyed([(0, ap), (2, rec), (7, keyed([(0, rec), (10, ap)]).trim(6, 7)), (18, ap)])
    walk = posture(ual("Walk_Loop"), Spine=(4, 0, 0), Chest=(3, -6, 0), Head=(-3, 6, 0))
    walk = loop_len(walk, 34)
    run = posture(mv.stride(ual("Jog_Fwd_Loop"), 0.62, 0.9), Spine=(5, 0, 0), Chest=(5, -6, 0), Head=(-8, 6, 0))
    run = loop_len(run, 22)
    b = Pose(idle)
    L, R = b.at("LeftToes"), b.at("RightToes")

    def bt(dy, dz, pitch, yaw, bend, turn, nod, ht, step, h):
        return Pose(idle).hips(dy=dy, dz=dz, pitch=pitch, yaw=yaw).spine(bend, turn, 0).head(nod, ht, 0).foot("Left", L[0], L[1] + step, yaw=2).foot("Right", R[0], R[1], heel=h, yaw=-40)
    a1 = keyed([(0, b), (9, bt(-0.06, -0.04, 0, -44, 0, -16, 2, 50, 0.0, 0)), (14, bt(0.16, -0.08, 14, 12, 12, 24, -6, -20, 0.22, 34)), (18, bt(0.18, -0.10, 18, 20, 16, 30, -4, -26, 0.22, 40)), (32, b)])
    k = start_from(idle, jk("kick").smooth(0.6), 5)
    k = mv.enter_leave(k, idle, 0, 8)
    hit, eh = mv.flinch(idle, 1.2, 22)
    db = start_from(idle, ual("Hit_Knockback").speed(0.72), 4)
    db = db.concat(hold(db.trim(len(db) - 1), 12))
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "aim": (aim,), "shoot": (shoot, 1), "attack": (above_floor(a1), 14), "attack2": (k, 13), "hit": (hit, eh), "death_back": (db,),
            "death_front": (mv.death_front(idle, 31, 1.05, 1, -10),)}


def post_gunhand(name, c, sk, d):
    n = len(c)
    f = np.arange(n, dtype=float)
    low = dict(grip=(0.15, 0.17, -0.235), dirn=(-0.62, 0.66, -0.34))
    port = dict(grip=(0.14, 0.21, -0.20), dirn=(-0.72, 0.32, 0.62))
    if name in ("idle", "walk", "hit"):
        return hold_weapon(c, sk, d, at_chest(c, sk, low["grip"]), chest_dir(c, sk, low["dirn"]), chest_dir(c, sk, (0.3, 0.3, 1)), 0.33)
    if name in ("run", "attack2"):
        return hold_weapon(c, sk, d, at_chest(c, sk, port["grip"]), chest_dir(c, sk, port["dirn"]), chest_dir(c, sk, (0.5, 0.6, 0.6)), 0.33)
    if name in ("aim", "shoot"):
        P = c.world(sk)[1]
        eye = np.median(P[:, I["RightEye"]], 0)
        k = sk.leg / CANON.leg
        kick = np.interp(f, [0, 1, 3, 9, 18], [0, 1, 0.75, 0.15, 0]) if name == "shoot" else 0 * f
        sh = P[:, I["RightUpperArm"]]
        g = np.stack([0.55 * sh[:, 0] + 0.45 * eye[0], sh[:, 1] + 0.345 * k - 0.035 * kick, np.full(n, eye[2] - 0.082 * k) + 0.012 * kick], -1)
        g[:, 2] += (P[:, I["UpperChest"], 2] - P[0, I["UpperChest"], 2]) * 0.8
        return hold_weapon(c, sk, d, g, np.stack([0 * f, np.cos(0.13 * kick), np.sin(0.13 * kick)], -1), (0, 0, 1), 0.335, pole_r=(1.0, -0.25, -0.55), pole_l=(-0.35, 0.1, -1.0))
    if name == "attack":  # the butt comes round
        T = [0, 9, 14, 18, 32]
        pc = lambda K: np.stack([PCH(T, np.array(K)[:, j], f) for j in range(3)], -1)
        g = pc([(0.15, 0.17, -0.235), (0.26, 0.05, -0.12), (0.06, 0.42, 0.06), (-0.08, 0.36, 0.02), (0.15, 0.17, -0.235)])
        v = norm(pc([(-0.62, 0.66, -0.34), (-0.35, 0.55, 0.75), (-0.25, -0.75, 0.62), (0.35, -0.85, 0.45), (-0.62, 0.66, -0.34)]))
        u = pc([(0.3, 0.3, 1), (0.3, -0.7, 0.7), (0.2, 0.6, 0.8), (0.2, 0.5, 0.9), (0.3, 0.3, 1)])
        return hold_weapon(c, sk, d, at_chest(c, sk, g), chest_dir(c, sk, v), chest_dir(c, sk, u), 0.26)
    # deaths: the left hand lets go
    w = 1 - smoothstep(0, 7, f)
    return hold_weapon(c, sk, d, at_chest(c, sk, low["grip"]), chest_dir(c, sk, low["dirn"]), chest_dir(c, sk, (0.3, 0.3, 1)), 0.33, w, w)


def PCH(t, v, f):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(np.asarray(t, float), np.asarray(v, float))(np.clip(f, t[0], t[-1]))


def set_dynamite_dan():
    talk = ual("Idle_Talking_Loop")
    idle = loop_len(posture(talk, Spine=(6, 0, 0), Chest=(6, 0, 0), Head=(-4, 0, 7)), 80)
    for a, v in ((0.22, (0, 24, 10)), (0.30, (0, -22, -8)), (0.74, (10, 14, 12))):
        idle = mv.jerk(idle, "Head", v, a, 2.6)
    walk = posture(ual("Walk_Loop"), Spine=(6, 0, 0), Chest=(6, 0, 0), Head=(-8, 0, 0))
    walk = loop_len(sway(sway(walk, "Head", (0, 12, 5), 1), "Chest", (0, 0, 4), 1, 0.25), 32)
    wk = Pose(walk, 0)
    r = mv.stride(ual("Jog_Fwd_Loop"), 0.65)
    run = posture(r, Spine=(5, 0, 0), Chest=(5, 0, 0), Head=(-10, 0, 0))
    up = Pose(run).hand("Right", (0.34, 0.04, 0.34), (1, -0.3, -0.2), (0.1, 0.25, 1), (-0.6, 0.6, 0), rel="chest")
    run = run.blend(hold(up, len(run)), 0.88, mv.arm("Right"))
    run = loop_len(sway(sway(run, "RightLowerArm", (14, 0, 10), 2), "Head", (0, 8, 7), 1), 21)
    b = Pose(idle)
    a1, e1 = mv.swipe(idle, "Right", 0.85, 1.05, 0.24, jaw=16, claw=False)
    k = mv.enter_leave(start_from(idle, jk("kick").smooth(0.6), 5), idle, 0, 8)
    th = ual("OverhandThrow").speed(1.05)
    th = mv.enter_leave(start_from(idle, th, 4), idle, 0, 9)
    hit, eh = mv.flinch(idle, 1.3, 26)
    db = start_from(idle, cmu("90_18", 0.66, 2.3).smooth(0.8), 6)
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "attack": (a1, e1), "attack2": (k, 13), "throw": (th, 11), "hit": (hit, eh), "death_back": (db,),
            "death_front": (mv.death_front(idle, 41, 1.1, -1, 8),)}


def tracks_dynamite_dan():
    """The stick leaves the hand at the release and is back at the end of the clip."""
    def f(w, an, n, names):
        r = 11
        t = np.array([0, r / 30, (r + 1) / 30, (n - 4) / 30, (n - 1) / 30], np.float32)
        s = np.array([1, 1, 0.001, 0.001, 1], np.float32)
        an["samplers"].append({"input": w.acc(t, "SCALAR", None, True), "output": w.acc(np.repeat(s[:, None], 3, 1).astype(np.float32), "VEC3"), "interpolation": "LINEAR"})
        an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": w.bone_base + names.index("Weapon"), "path": "scale"}})
    return {"throw": f}


def set_sheriff():
    st = Pose(ual("Idle_Loop")).hips(dz=-0.05, pitch=3, yaw=-14).spine(6, 6, 0).head(4, 8, 0)
    st.foot("Left", -0.17, 0.17, yaw=8).foot("Right", 0.19, -0.16, yaw=-38)
    idle = mv.keep_feet(sway(additive(st, loop_len(ual("Idle_Loop"), 84), 1.1), "Head", (0, 7, 0), 1))
    ap = Pose(st).hips(dy=0.03, dz=-0.03, pitch=7, yaw=-20).spine(9, 4, 0).head(4, 14, 5).foot("Left", -0.17, 0.20, yaw=6).foot("Right", 0.20, -0.18, yaw=-42)
    aim = mv.keep_feet(additive(ap, loop_len(ual("Idle_Loop"), 60), 0.5))
    rec = Pose(ap).hips(dy=-0.045).add(Spine=(-3, -5, 0), Chest=(-4, -8, 0), Head=(-3, 6, 0)).foot("Left", -0.17, 0.20, yaw=6).foot("Right", 0.20, -0.18, yaw=-42)
    shoot = keyed([(0, ap), (2, rec), (9, keyed([(0, rec), (10, ap)]).trim(6, 7)), (24, ap)])
    walk = loop_len(posture(ual("Walk_Loop"), Spine=(6, 0, 0), Chest=(4, 0, 0), Head=(-6, 0, 0)), 42)
    walk = sway(walk, "Chest", (0, 0, 3), 1, 0.2)
    run = loop_len(posture(mv.stride(ual("Jog_Fwd_Loop"), 0.60, 0.8), Spine=(8, 0, 0), Chest=(6, 0, 0), Head=(-10, 0, 0)), 27)
    b = Pose(idle)
    L, R = b.at("LeftToes"), b.at("RightToes")

    def bt(dy, dz, pitch, yaw, bend, turn, nod, ht, sl, h, sr=0.0, lz=0.0):
        p = Pose(idle).hips(dy=dy, dz=dz, pitch=pitch, yaw=yaw).spine(bend, turn, 0).head(nod, ht, 0)
        return p.foot("Left", L[0], L[1] + sl, z=lz, yaw=6).foot("Right", R[0], R[1] + sr, heel=h, yaw=-36)
    bash = keyed([(0, b), (10, bt(-0.10, -0.08, 6, 22, 10, 20, 0, -34, 0.0, 0)), (13, bt(0.06, -0.06, 8, 2, 8, 8, 0, -8, 0.22, 18, 0, 0.05)), (16, bt(0.24, -0.12, 14, -22, 8, -14, -4, 30, 0.36, 36)),
                  (21, bt(0.24, -0.13, 13, -22, 8, -12, -4, 28, 0.36, 34)), (38, b)])
    a1 = keyed([(0, b), (10, bt(-0.05, -0.04, 0, -30, -4, -20, 2, 44, 0.0, 0)), (15, bt(0.16, -0.09, 14, 8, 16, 18, -6, -20, 0.20, 26)), (20, bt(0.17, -0.12, 20, 14, 22, 24, -4, -26, 0.20, 32)), (36, b)])
    k = mv.enter_leave(start_from(idle, jk("kick").smooth(0.6).speed(0.85), 6), idle, 0, 9)
    hit, eh = mv.flinch(idle, 0.7, 10, 1.1, 0.05)
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "aim": (aim,), "shoot": (shoot, 1), "bash": (above_floor(bash), 16), "attack": (above_floor(a1), 15), "attack2": (k, 15), "hit": (hit, eh),
            "death_back": (start_from(idle, ual("Death01").trim(5).speed(0.92), 7),), "death_front": (mv.death_front(idle, 51, 0.85, 1, 6),)}


def post_sheriff(name, c, sk, d):
    n = len(c)
    f = np.arange(n, dtype=float)
    low_g, low_d = (0.29, 0.08, -0.40), (0.02, 0.90, -0.42)
    # upper arm, forearm and facing of the shield in the chest's frame (right, front, up)
    GU, GF, GN = (-0.42, 0.42, -0.80), (0.92, 0.36, 0.10), (-0.28, 0.96, 0.06)
    cd = lambda v: chest_dir(c, sk, v)
    level = lambda v, k=0.7: v * [1, 1, 1 - k]  # the plate stays upright although the back bends

    def guard(c, ua=GU, fa=GF, fr=GN, w=1.0, k=0.7):
        return hold_shield(c, sk, d, chest_dir(c, sk, ua), level(chest_dir(c, sk, fa), k), level(chest_dir(c, sk, fr), k) + [0, 0, 0.05], w)
    if name in ("aim", "shoot"):
        kick = np.interp(f, [0, 1, 4, 12, 24], [0, 1, 0.7, 0.15, 0]) if name == "shoot" else 0 * f
        g = at_chest(c, sk, (0.25, 0.40, 0.03)) + np.stack([0 * f, -0.07 * kick, 0.03 * kick], -1)
        c = hold_weapon(c, sk, d, g, np.stack([0 * f, np.cos(0.22 * kick), np.sin(0.22 * kick)], -1), pole_r=(1, -0.3, -0.6))
        return hold_shield(c, sk, d, (-0.36, 0.58, -0.73), (0.95, 0.28, 0.04), (-0.12, 1, 0.03))
    if name == "bash":
        T = [0, 10, 13, 16, 21, 38]
        pc = lambda K: np.stack([PCH(T, np.array(K, float)[:, j], f) for j in range(3)], -1)
        c = hold_weapon(c, sk, d, at_chest(c, sk, low_g), chest_dir(c, sk, low_d))
        ua = pc([GU, (-0.62, -0.05, -0.78), (-0.40, 0.70, -0.60), (-0.16, 0.98, -0.10), (-0.16, 0.97, -0.16), GU])
        fa = pc([GF, (0.62, 0.78, 0.05), (0.90, 0.42, 0.10), (0.93, 0.34, 0.12), (0.93, 0.34, 0.10), GF])
        fr = pc([GN, (-0.75, 0.66, 0.05), (-0.3, 0.95, 0.05), (-0.1, 1, 0.14), (-0.1, 1, 0.14), GN])
        return guard(c, ua, fa, fr, 1.0, 0.8)
    if name == "attack":
        T = [0, 10, 15, 20, 36]
        pc = lambda K: np.stack([PCH(T, np.array(K, float)[:, j], f) for j in range(3)], -1)
        g = pc([low_g, (0.34, -0.02, 0.34), (0.20, 0.50, 0.10), (0.04, 0.42, -0.34), low_g])
        v = norm(pc([low_d, (0.1, -0.35, 1.0), (-0.1, 0.95, 0.35), (-0.3, 0.7, -0.7), low_d]))
        u = pc([(0, 0.3, 1), (0, -1, -0.2), (0, -0.3, 1), (0, 0.6, 0.8), (0, 0.3, 1)])
        c = hold_weapon(c, sk, d, at_chest(c, sk, g), chest_dir(c, sk, v), chest_dir(c, sk, u), pole_r=(1, -0.2, -0.3))
        return guard(c, pc([GU, (-0.40, 0.62, -0.67), (-0.80, 0.05, -0.60), (-0.86, -0.10, -0.50), GU]), pc([GF, GF, (0.45, 0.88, 0.05), (0.40, 0.90, 0.0), GF]),
                     pc([GN, GN, (-0.88, 0.46, 0.05), (-0.90, 0.40, 0.05), GN]), 1.0, 0.8)
    w = 1 - smoothstep(2, 14, f) if name.startswith("death") else 1.0
    c = hold_weapon(c, sk, d, at_chest(c, sk, low_g), chest_dir(c, sk, low_d), wr=w)
    if name == "run":
        return guard(c, (-0.46, 0.50, -0.73), (0.90, 0.42, 0.05), (-0.36, 0.92, 0.1), 1.0, 0.9)
    return guard(c, w=w)


# ---------------------------------------------------------------- export
def sets_for(cid):
    return globals()["set_" + cid]()


def fitted(cid, d=None):
    d = d or crowd.load(cid)
    sk = body_skeleton(d)
    skin = Skin(d)
    post = globals().get("post_" + cid)
    out, meta = {}, {}
    made = globals().get("made_" + cid)  # clips that were made on this very body: nothing left to fit
    for k, v in (made(sk, d) if made else sets_for(cid)).items():
        c = v[0]
        if not made:
            c = anim.fit(c, sk)
            c = above_floor(c, sk)
            if post:
                c = post(k, c, sk, d)
            c = settle(c, sk, skin, k.startswith("death"))
        if globals().get("after_" + cid):
            c = globals()["after_" + cid](k, c, sk, d)
        if k in LOOPS:
            c.q[-1], c.p[-1] = c.q[0], c.p[0]
        out[k] = c
        m = {"length_s": round((len(c) - 1) / 30, 3), "loop": k in LOOPS}
        if len(v) > 1:
            m["event_s"] = round(v[1] / 30, 3)
        if k in ("walk", "run"):
            m["speed_mps"] = {"walk": 1.5, "run": 5.0}[k] if made else round(ground_speed(c, sk), 2)
        meta[k] = m
        z = skin.z(c, sk)
        gap = float(np.abs(c.q[0] - c.q[-1]).max())
        if z.min() < -0.012 or (k in LOOPS and gap > 1e-6):
            print("  WARN %s %s floor %.3f gap %.4f" % (cid, k, z.min(), gap))
    return out, meta, sk, d


def build(cid):
    clips, meta, sk, d = fitted(cid)
    tr = globals().get("tracks_" + cid)
    r = crowd.export(cid, clips, double_sided=True, extra_tracks=tr() if tr else None, extra_rot=globals().get("swing_" + cid))
    p = OUT_CROWD / (cid + ".json")
    js = json.load(open(p)) if p.exists() else {"materials": {}}
    js["clips"] = meta
    js["bones"], js["triangles"] = r["bones"], r["tris"]
    js["extra_bones"] = [b[0] for b in d["extra"].get("bones", ())]
    json.dump(js, open(p, "w"), indent=1)
    print(cid, "tris", r["tris"], "bones", r["bones"], {k: (v["length_s"], v.get("event_s", v.get("speed_mps", ""))) for k, v in meta.items()})


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--floor" in a:
        a.remove("--floor")
        for i in a:
            clips, meta, sk, d = fitted(i)
            for k in ("death_back", "death_front"):
                print("%-22s %-12s %s" % (i, k, Skin(d, 1).report(clips[k], sk)))
    elif "--strip" in a:
        a.remove("--strip")
        from lib.preview import strip
        for i in a:
            clips, meta, sk, d = fitted(i)
            strip([(k, v) for k, v in clips.items()], str(WORK / ("strip_%s.png" % i)), frames=12, size=100, sk=sk, views=("side", "front"), scale=100 / (2.15 * sk.leg / CANON.leg))
            print(i, meta)
    else:
        for i in a:
            build(i)
