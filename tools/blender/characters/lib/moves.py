"""Hand-keyed animation on top of lib.anim: poses built with a few readable calls, clamped key interpolation,
additive layers, and motions shared by the horde and the players.

Axes when posing. World: X = character's right, Y = front, Z = up. Torso bones, local: +X bends forward,
+Y turns left, +Z leans right. Legs, local: +X swings forward (a knee bends with -X)."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from . import anim, skel
from .anim import CANON, CJ, CQ, CR, FLAT, I, N, NB, PAR, REST_Q, Clip
from .common import frame, mat_from_q, norm, q_between, q_continuous, q_exp, q_from_mat, q_inv, q_log, q_mul, q_rot, q_slerp, smoothstep

D = np.radians


def rv(v):
    return q_exp(np.radians(np.asarray(v, float)))


def hand_rot(fingers, palm):
    """World rotation of a hand from where the fingers and the palm point (either side)."""
    y = norm(np.asarray(fingers, float))
    z = np.asarray(palm, float)
    z = norm(z - np.dot(z, y) * y)
    return q_from_mat(np.stack([np.cross(y, z), y, z], -1))


def foot_rot(yaw=0.0, heel=0.0, side="Left", roll=0.0):
    a = q_mul(rv([0, 0, yaw]), rv([-heel, 0, 0]))
    return q_mul(q_mul(a, rv([0, roll, 0])), CQ[I[side + "Foot"]])


class Pose:
    """One frame, posed step by step. Every method returns self."""

    def __init__(self, base=None, f=0, sk=CANON):
        self.sk = sk
        if base is None:
            self.c = Clip(REST_Q[None].copy(), CJ[I["Hips"]][None].copy())
        else:
            b = base.c if isinstance(base, Pose) else base
            f = f % len(b)
            self.c = Clip(b.q[f:f + 1].copy(), b.p[f:f + 1].copy())

    def copy(self):
        return Pose(self.c, 0, self.sk)

    # ---- torso
    def hips(self, x=None, y=None, z=None, pitch=None, roll=0.0, yaw=0.0, dx=0.0, dy=0.0, dz=0.0):
        p = self.c.p[0]
        for k, v in enumerate((x, y, z)):
            if v is not None:
                p[k] = v
        p += [dx, dy, dz]
        if pitch is not None:
            self.c.q[0, I["Hips"]] = q_mul(q_mul(rv([0, yaw, 0]), rv([pitch, 0, 0])), rv([0, 0, roll]))
        return self

    def set(self, **bones):
        """Local rotation relative to the rest pose, degrees (x, y, z)."""
        for b, v in bones.items():
            self.c.q[0, I[b]] = q_mul(REST_Q[I[b]], rv(v))
        return self

    def add(self, **bones):
        for b, v in bones.items():
            self.c.q[0, I[b]] = q_mul(self.c.q[0, I[b]], rv(v))
        return self

    def spine(self, bend=0.0, turn=0.0, lean=0.0):
        """Shares a bend over the three spine bones."""
        for b, w in (("Spine", 0.30), ("Chest", 0.35), ("UpperChest", 0.35)):
            self.c.q[0, I[b]] = rv([bend * w, turn * w, lean * w])
        return self

    def head(self, nod=0.0, turn=0.0, tilt=0.0):
        self.c.q[0, I["Neck"]] = rv([nod * 0.4, turn * 0.4, tilt * 0.4])
        self.c.q[0, I["Head"]] = rv([nod * 0.6, turn * 0.6, tilt * 0.6])
        return self

    def jaw(self, deg):
        self.c.q[0, I["Jaw"]] = q_mul(REST_Q[I["Jaw"]], rv([deg, 0, 0]))
        return self

    # ---- limbs
    def at(self, bone):
        _, P = self.c.world(self.sk)
        return P[0, I[bone]].copy()

    def rot_of(self, bone):
        Q, _ = self.c.world(self.sk)
        return Q[0, I[bone]].copy()

    def foot(self, side, x=None, y=0.0, z=0.0, heel=0.0, yaw=None, pole=None, toes=None, roll=0.0):
        """Plants the ball of the foot. heel: degrees the heel is lifted (or, negative, the toes)."""
        sg = -1 if side == "Left" else 1
        x = 0.10 * sg if x is None else x
        yaw = -8.0 * sg if yaw is None else yaw
        J = self.sk.J
        ball = np.array([J[I[side + "Toes"]][0], J[I[side + "Toes"]][1], 0.0])
        v = J[I[side + "Foot"]] - ball
        piv = np.zeros(3)
        if heel < 0:  # roll over the heel instead
            piv = np.array([0, v[1] - 0.05, 0])
        Q = q_mul(rv([0, 0, yaw]), rv([-heel, 0, 0]))
        t = np.array([x, y, z]) + q_rot(rv([0, 0, yaw]), piv) + q_rot(Q, v - piv)
        if pole is None:
            pole = q_rot(rv([0, 0, yaw]), np.array([0, 1.0, 0.0]))
        self.c.ik(side + "Leg", t, pole, foot_rot(yaw, heel, side, roll), sk=self.sk)
        t_ = heel * 0.9 if toes is None else toes
        self.c.q[0, I[side + "Toes"]] = q_mul(REST_Q[I[side + "Toes"]], rv([max(t_, 0), 0, 0]))
        return self

    def ankle(self, side, pos, pole=(0, 1, 0), rot=None):
        self.c.ik(side + "Leg", np.asarray(pos, float), np.asarray(pole, float), rot, sk=self.sk)
        return self

    def hand(self, side, pos, pole=None, fingers=None, palm=None, rel="shoulder", rot=None):
        """rel: 'world', 'shoulder' (offset from the shoulder joint, world axes) or 'chest' (offset in chest axes: right, front, up)."""
        pos = np.asarray(pos, float)
        if rel == "shoulder":
            pos = self.at(side + "UpperArm") + pos
        elif rel == "chest":
            pos = self.at("UpperChest") + self.chest_dir(pos)
        if pole is None:
            pole = np.array([-0.5 if side == "Left" else 0.5, -0.5, -0.8])
        if rot is None and fingers is not None:
            rot = hand_rot(fingers, palm if palm is not None else (0, 0, -1))
        self.c.ik(side + "Arm", pos, np.asarray(pole, float), rot, sk=self.sk)
        if rot is not None:
            self.c.q[:] = anim.spread_twist(self.c, 0.5).q
        return self

    def chest_dir(self, v):
        """Vector in chest axes (right, front, up) -> world."""
        Q = self.rot_of("UpperChest")
        v = np.asarray(v, float)
        return q_rot(Q, np.array([-v[0], v[2], v[1]]))

    def fingers(self, side, pose):
        for n, q in pose.items():
            if n.startswith(side):
                self.c.q[0, I[n]] = q
        return self


def keyed(keys, n=None, lag=None):
    """[(frame, Pose or one-frame Clip)] -> Clip. Every joint runs through the keys without overshoot.
    lag: {bone name: frames} lets heads and arms trail behind."""
    t = np.array([k[0] for k in keys], float)
    cs = [k[1].c if isinstance(k[1], Pose) else k[1] for k in keys]
    Q, P = np.stack([c.q[0] for c in cs]), np.stack([c.p[0] for c in cs])
    n = int(round(t[-1])) + 1 if n is None else n
    f = np.arange(n, dtype=float)
    q = np.empty((n, NB, 4))
    lag = lag or {}
    if len(t) == 1:
        return Clip(np.repeat(Q, n, 0), np.repeat(P, n, 0))
    for b in range(NB):
        a = q_continuous(Q[:, b])
        # chain of relative rotations, so large total turns stay well defined
        step = q_log(q_mul(q_inv(a[:-1]), a[1:]))
        u = np.clip(f - lag.get(N[b], 0.0), t[0], t[-1])
        if np.abs(step).max() < 1e-7:
            q[:, b] = a[0]
            continue
        ref = a[len(a) // 2]
        rel = q_log(q_mul(q_inv(ref), a))
        if np.linalg.norm(rel, axis=1).max() < 2.6:
            q[:, b] = q_mul(np.broadcast_to(ref, (n, 4)), q_exp(PchipInterpolator(t, rel)(u)))
        else:
            i = np.clip(np.searchsorted(t, u, "right") - 1, 0, len(t) - 2)
            w = smoothstep(0, 1, (u - t[i]) / (t[i + 1] - t[i]))
            q[:, b] = q_slerp(a[i], a[i + 1], w)
    p = PchipInterpolator(t, P)(np.clip(f, t[0], t[-1]))
    return Clip(q, p)


def additive(base, clip, gain=1.0, ref=0, bones=None, hips=True):
    """Adds the motion of `clip` relative to its frame `ref` onto a base clip (or a single pose)."""
    n = len(clip)
    b = base.c if isinstance(base, Pose) else base
    if len(b) == 1:
        b = Clip(np.repeat(b.q, n, 0), np.repeat(b.p, n, 0))
    b = b.resample(n) if len(b) != n else b.copy()
    d = q_mul(q_inv(clip.q[ref])[None], clip.q)
    d = q_exp(q_log(d) * gain)
    if bones is not None:
        m = np.isin(np.arange(NB), [I[x] for x in bones])
        d[:, ~m] = [0, 0, 0, 1]
    b.q = q_mul(b.q, d)
    if hips:
        b.p = b.p + (clip.p - clip.p[ref]) * gain
    return b


def posture(clip, **bones):
    """Constant local offsets on some bones (a hunch, a tilted head)."""
    c = clip.copy()
    for b, v in bones.items():
        c.rot(b, v)
    return c


UPPER = ["Spine", "Chest", "UpperChest", "Neck", "Head", "Jaw"] + [n for n in N if any(x in n for x in ("Shoulder", "Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]
ARMS = [n for n in UPPER if n.startswith(("Left", "Right"))]
LEGS = [n for n in N if any(x in n for x in ("UpperLeg", "LowerLeg", "Foot", "Toes"))]


def arm(side):
    return [n for n in ARMS if n.startswith(side)]


def sway(clip, bone, axis_deg, cycles=1, phase=0.0):
    """Adds a sine to a loop; whole cycles keep it seamless."""
    n = len(clip) - 1
    a = np.sin(2 * np.pi * (np.arange(n + 1) / n * cycles + phase))
    clip.rot(bone, np.asarray(axis_deg, float)[None] * a[:, None])
    return clip


def jerk(clip, bone, axis_deg, at, width=3.0):
    """A short twitch around relative time `at` (0..1)."""
    n = len(clip)
    a = np.exp(-((np.arange(n) - at * (n - 1)) / width) ** 2)
    a = a * np.sin(np.clip(np.arange(n) * np.pi / max(n - 1, 1), 0, np.pi)) ** 0.25
    clip.rot(bone, np.asarray(axis_deg, float)[None] * a[:, None])
    return clip


def hold(pose, n):
    c = pose.c if isinstance(pose, Pose) else pose
    return Clip(np.repeat(c.q[:1], n, 0), np.repeat(c.p[:1], n, 0))


def enter_leave(clip, base, a=4, b=8):
    """Blends the start and the end of a one-shot into a base pose, so it chains with idle."""
    n = len(clip)
    b0 = hold(base, n)
    f = np.arange(n)
    w = np.maximum(1 - smoothstep(0, a, f) if a else 0 * f, smoothstep(n - 1 - b, n - 1, f) if b else 0 * f)
    return clip.blend(b0, w)


def keep_feet(clip, ref=0, sk=CANON, sides=("Left", "Right"), w=1.0):
    """Pins the feet where they stand in frame `ref`."""
    c = clip.copy()
    Q, P = c.world(sk)
    for s in sides:
        k = I[s + "Foot"]
        c.q = anim.ik_limb(sk, c.q, c.p, s + "Leg", np.repeat(P[ref:ref + 1, k], len(c), 0), None, np.repeat(Q[ref:ref + 1, k], len(c), 0), w)
    return c


def above_floor(clip, sk=CANON, eps=0.0):
    """Lifts ankles whose soles would sink into the floor."""
    c = clip.copy()
    for s in ("Left", "Right"):
        Q, P = c.world(sk)
        z = sk.sole_world(Q, P, s)[..., 2].min(1)
        up = np.maximum(eps - z, 0)
        if up.max() > 1e-4:
            t = P[:, I[s + "Foot"]].copy()
            t[:, 2] += up
            c.q = anim.ik_limb(sk, c.q, c.p, s + "Leg", t)
    return c


# ---------------------------------------------------------------- shared moves
def death_front(base, seed=0, speed=1.0, side=1, twist=0.0, loose=False):
    """Shot in the back: arches, knees give way, topples onto the face. side: +1 head ends up turned left. loose: the hands dangle from
    the forearms (otherwise they keep the direction they have in the base, which is right for arms that hang from the start)."""
    r = np.random.default_rng(seed)
    j = lambda a: r.uniform(-a, a)
    b0 = Pose(base)
    y0 = b0.c.p[0, 1]
    lx, rx = b0.at("LeftToes")[0], b0.at("RightToes")[0]
    ly, ry = b0.at("LeftToes")[1], b0.at("RightToes")[1]
    k1 = Pose(base).hips(dy=0.07, dz=-0.03, pitch=-6, yaw=j(4)).spine(-26, j(8), j(5)).head(-28, j(12), 6 * side)
    k1.foot("Left", lx, ly, heel=8).foot("Right", rx, ry, heel=14)
    k1.hand("Left", (-0.34, -0.02, -0.30), (-0.4, -1, 0.2)).hand("Right", (0.36, -0.06, -0.24), (0.4, -1, 0.2))
    k2 = Pose(base).hips(y=y0 + 0.15, z=0.62, pitch=10, yaw=twist * 0.3).spine(4, j(10), j(8)).head(26, j(12), 10 * side)
    k2.foot("Left", lx, ly - 0.02, heel=42).foot("Right", rx, ry - 0.04, heel=50)
    k2.hand("Left", (-0.20, 0.10, -0.42), (-0.5, -0.8, 0.0)).hand("Right", (0.24, 0.02, -0.44), (0.5, -0.8, 0.0))
    k3 = Pose(base).hips(y=y0 + 0.22, z=0.475, pitch=16, yaw=twist * 0.6, roll=4 * side).spine(16, j(8), 6 * side).head(34, 8 * side, 12 * side)
    for s, x, dy in (("Left", lx, 0.02), ("Right", rx, -0.03)):
        k3.ankle(s, (x, y0 + 0.22 - 0.36 + dy, 0.10), (0, 1, -0.4), q_mul(rv([-62, 0, 0]), CQ[I[s + "Foot"]]))
    k3.hand("Left", (-0.16, 0.12, -0.46), (-0.5, -0.8, 0.0)).hand("Right", (0.20, 0.10, -0.46), (0.5, -0.8, 0.0))
    k4 = Pose(base).hips(y=y0 + 0.36, z=0.36, pitch=52, yaw=twist, roll=6 * side).spine(10, 4 * side, 4 * side).head(4, 14 * side, 10 * side)
    for s, x, dy in (("Left", lx, 0.0), ("Right", rx, -0.03)):
        k4.ankle(s, (x, y0 - 0.20 + dy, 0.095), (0, 0.6, -1), q_mul(rv([-76, 0, 0]), CQ[I[s + "Foot"]]))
    k4.hand("Left", (-0.26, 0.16, -0.36), (-0.8, -0.2, 0.3)).hand("Right", (0.30, 0.08, -0.38), (0.8, -0.2, 0.3))

    if loose:
        for k, d in ((k1, -14), (k2, 10), (k3, 22), (k4, 6)):
            for s in ("Left", "Right"):
                k.c.q[0, I[s + "Hand"]] = q_mul(REST_Q[I[s + "Hand"]], rv([d, 0, 0]))

    def prone(z, pitch, hd, arms, bend=0.0):
        p = Pose(base).hips(y=y0 + 0.52, z=z, pitch=pitch, yaw=twist, roll=3 * side).spine(bend, 0, 0).head(hd, 56 * side, 0)
        p.set(LeftUpperLeg=(3, 0, 5), RightUpperLeg=(4, 0, -9), LeftLowerLeg=(-3, 0, 0), RightLowerLeg=(-2, 0, 0), LeftFoot=(-52, 0, 14), RightFoot=(-48, 0, -22),
              LeftToes=(0, 0, 0), RightToes=(0, 0, 0))
        sl, sr = p.at("LeftUpperArm"), p.at("RightUpperArm")
        up, dn = ("Left", "Right") if side > 0 else ("Right", "Left")
        m = lambda s: -1 if s == "Left" else 1
        su, sd = (sl, sr) if side > 0 else (sr, sl)
        p.hand(up, (su[0] + 0.30 * m(up), su[1] + 0.26, 0.045 + arms), (m(up), 0, 0.15), (-0.3 * m(up), 1, 0), (0, 0, -1), rel="world")
        p.hand(dn, (sd[0] + 0.17 * m(dn), sd[1] - 0.47, 0.045 + arms * 0.7), (m(dn), 0, 0.2), (0.1 * m(dn), -1, 0), (0, 0, 1), rel="world")
        return p
    k5 = prone(0.150, 88, -6, 0.10)
    k6 = prone(0.165, 85, -16, 0.13, -5)
    k7 = prone(0.125, 90, -2, 0.0)
    k8 = prone(0.120, 90, 0, 0.0)
    T = np.array([0, 5, 13, 20, 27, 33, 36, 41, 58]) / speed
    c = keyed(list(zip(T, (b0, k1, k2, k3, k4, k5, k6, k7, k8))), lag={"Head": 1.2, "Neck": 0.8, "LeftLowerArm": 1.0, "RightLowerArm": 1.0, "LeftHand": 1.6, "RightHand": 1.6})
    anim.set_fingers(c, anim.RELAXED)
    return above_floor(c)


# ---------------------------------------------------------------- loops from mocap
def face_travel(clip):
    """Turns a travelling clip so that it walks towards +Y."""
    d = clip.p[-1, :2] - clip.p[0, :2]
    return clip.heading(np.degrees(np.arctan2(d[0], d[1])))


def find_loop(clip, tmin, tmax, vmin=0.0):
    """Start and length (frames) of the window whose ends match best in pose and speed."""
    Q, P = clip.world()
    b = [I[x] for x in ("Spine", "UpperChest", "Head", "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg",
                        "LeftFoot", "RightFoot")]
    X = (P[:, b] - P[:, :1] * [0, 0, 1] - clip.p[:, None] * [1, 1, 0]).reshape(len(clip), -1)
    V = np.gradient(X, axis=0) * 4
    F = np.concatenate([X, V], 1)
    best = (1e9, 0, tmin)
    for T in range(tmin, min(tmax, len(clip) - 2) + 1):
        d = np.linalg.norm(F[T:] - F[:-T], axis=1)
        go = np.linalg.norm(clip.p[T:, :2] - clip.p[:-T, :2], axis=1) / T * 30
        d = np.where(go < vmin, 50 + d, d)
        i = int(np.argmin(d[1:-1])) + 1 if len(d) > 3 else 0
        s = d[i] * (1 + 0.0005 * T)
        if s < best[0]:
            best = (float(s), i, T)
    return best


def cycle(take, start, end, tmin=28, tmax=70, blend=7, smooth=1.0, vmin=0.3, info=False):
    """Seamless in-place loop cut from a CMU take."""
    c = anim.cmu(take, start, end).smooth(smooth)
    c = face_travel(c)
    s, i, T = find_loop(c, tmin, tmax, vmin)
    a = max(0, i - blend)
    k = i - a
    w = c.trim(a, i + T + 1)
    # speed from the window itself, then remove it
    v = (w.p[-1, :2] - w.p[-1 - T, :2]) / T
    w = w.heading(np.degrees(np.arctan2(v[0], v[1])))
    v = (w.p[-1, :2] - w.p[-1 - T, :2]) / T
    w.p[:, :2] -= np.arange(len(w))[:, None] * v
    w.p[:, :2] -= w.p[:, :2].mean(0)
    l = w.loop(k) if k > 0 else w.close(4)
    l.name = take
    if info:
        print("%s loop at %d length %d mismatch %.3f speed %.2f m/s" % (take, i, T, s, np.linalg.norm(v) * 30))
    return l


def mix(lower, upper, bones=None, w=1.0):
    """Legs and hips of one loop with the upper body of another."""
    u = upper.resample(len(lower))
    return lower.blend(u, w, UPPER if bones is None else bones)


def loop_len(clip, frames):
    """A closed loop stretched to a new number of frames."""
    c = clip.resample(int(frames) + 1)
    c.q[-1], c.p[-1] = c.q[0], c.p[0]
    return c


def start_from(base, clip, k=5):
    """The clip begins in the base pose and takes over within k frames."""
    c = clip.copy()
    b = base.c if isinstance(base, Pose) else base
    c.p = c.p + np.array([b.p[0, 0] - c.p[0, 0], b.p[0, 1] - c.p[0, 1], 0])
    return c.blend(hold(b, len(c)), 1 - smoothstep(0, k, np.arange(len(c))))


def claws(p, side=None):
    for s in (("Left", "Right") if side is None else (side,)):
        p.fingers(s, anim.CLAW)
    return p


# Strikes: every one starts and ends in `base` and returns (clip, frame of contact).
def swipe(base, side="Right", t=1.0, power=1.0, step=0.22, height=0.0, jaw=22, claw=True):
    """Raking blow across the body with a full turn of the trunk."""
    m = 1 if side == "Right" else -1
    o = "Left" if side == "Right" else "Right"
    b = Pose(base)
    fs, fo = b.at(side + "Toes"), b.at(o + "Toes")
    fix = lambda p, dy=0.0, h1=0, h2=0: p.foot(side, fs[0], fs[1] + dy, heel=h1).foot(o, fo[0], fo[1], heel=h2)
    w = Pose(base).hips(dy=-0.05, dz=-0.03, pitch=4, yaw=-14 * m * power).spine(4, -34 * m * power, -6 * m).head(4, 26 * m, 0)
    fix(w, 0, 0, 0)
    w.hand(side, (0.40 * m, -0.16, 0.30 + height), (m, -0.5, 0.2), (0.1 * m, 0.1, 1), (-0.3 * m, 1, 0), rel="chest")
    w.hand(o, (-0.24 * m, 0.34, -0.10), None, rel="chest").jaw(jaw)
    c = Pose(base).hips(dy=0.13 * power, dz=-0.07, pitch=16, yaw=16 * m).spine(14, 22 * m * power, 0).head(-10, -14 * m, 0)
    fix(c, step * 0.9, 0, 24)
    c.hand(side, (0.10 * m, 0.55, 0.08 + height), (m, -0.2, 0.1), (-0.35 * m, 1, -0.15), (-0.8 * m, -0.1, -0.5), rel="chest")
    c.hand(o, (-0.36 * m, 0.04, -0.22), None, rel="chest").jaw(jaw * 1.3)
    e = Pose(base).hips(dy=0.15 * power, dz=-0.12, pitch=24, yaw=26 * m).spine(24, 34 * m * power, 8 * m).head(-6, -18 * m, 0)
    fix(e, step, 0, 34)
    e.hand(side, (-0.26 * m, 0.34, -0.34 + height * 0.5), (m, 0.2, 0.2), (-0.8 * m, 0.6, -0.6), (-0.4 * m, -0.6, -0.6), rel="chest")
    e.hand(o, (-0.40 * m, -0.12, -0.24), None, rel="chest").jaw(jaw * 0.7)
    if claw:
        for p in (w, c, e):
            claws(p)
    T = np.round(np.array([0, 9, 14, 18, 23, 36]) * t)
    mid = Pose(base).hips(dy=0.06, dz=-0.05, pitch=12, yaw=8 * m).spine(16, 10 * m, 2 * m).head(0, 0, 0)
    fix(mid, step * 0.35, 12, 8)
    mid.jaw(jaw * 0.5)
    k = keyed([(T[0], b), (T[1], w), (T[2], c), (T[3], e), (T[4], keyed([(0, e), (10, mid)]).trim(5, 6)), (T[5], b)], lag={"Head": -1.0, side + "Hand": 0.8})
    return above_floor(k), int(T[2])


def overhead(base, t=1.0, power=1.0, jaw=26, both=True, side="Right"):
    """Both arms up and down like a flail."""
    b = Pose(base)
    L, R = b.at("LeftToes"), b.at("RightToes")
    fix = lambda p, h=0, dy=0.0: p.foot("Left", L[0], L[1], heel=h).foot("Right", R[0], R[1] + dy, heel=h * 0.5)
    w = Pose(base).hips(dy=-0.05, dz=0.02, pitch=-8).spine(-24 * power, 0, 0).head(-16, 0, 0)
    fix(w, 6)
    c = Pose(base).hips(dy=0.12, dz=-0.10, pitch=22).spine(26 * power, 0, 0).head(-18, 0, 0)
    fix(c, 14, 0.12)
    e = Pose(base).hips(dy=0.12, dz=-0.20, pitch=34).spine(40 * power, 0, 0).head(-16, 0, 0)
    fix(e, 22, 0.14)
    for s in (("Left", "Right") if both else (side,)):
        m = -1 if s == "Left" else 1
        w.hand(s, (0.22 * m, 0.02, 0.52), (0.8 * m, 0.5, 0.2), (0.0, -0.3, 1), (0, 1, 0.3), rel="chest")
        c.hand(s, (0.14 * m, 0.56, 0.02), (0.8 * m, 0, 0.3), (0, 1, 0.1), (0, 0, -1), rel="chest")
        e.hand(s, (0.13 * m, 0.42, -0.36), (0.8 * m, 0, 0.4), (0, 0.8, -0.8), (0, -0.6, -0.8), rel="chest")
    for p, j in ((w, jaw), (c, jaw * 1.2), (e, jaw * 0.5)):
        claws(p).jaw(j)
    T = np.round(np.array([0, 11, 16, 20, 26, 38]) * t)
    mid = keyed([(0, e), (10, b)]).trim(3, 4)
    return above_floor(keyed([(T[0], b), (T[1], w), (T[2], c), (T[3], e), (T[4], mid), (T[5], b)], lag={"Head": -1.0})), int(T[2])


def lunge_bite(base, t=1.0, reach=0.30, jaw=34):
    """Grabs with both hands, pulls in and bites, worrying the head from side to side."""
    b = Pose(base)
    L, R = b.at("LeftToes"), b.at("RightToes")

    def st(dy, dz, pitch, bend, step, h, nod, turn, j, hands):
        p = Pose(base).hips(dy=dy, dz=dz, pitch=pitch).spine(bend, 0, 0).head(nod, turn, 0)
        p.foot("Left", L[0], L[1], heel=h).foot("Right", R[0], R[1] + step, heel=0)
        for s in ("Left", "Right"):
            m = -1 if s == "Left" else 1
            p.hand(s, (hands[0] * m, hands[1], hands[2]), (m, -0.2, -0.2), (-0.2 * m, 1, 0.1), (-1 * m, 0.1, -0.3), rel="chest")
        return claws(p).jaw(j)
    p1 = st(-0.05, 0.0, -4, -10, 0, 4, -8, 0, jaw * 0.6, (0.34, 0.36, 0.10))
    p2 = st(reach * 0.7, -0.09, 16, 12, reach, 22, -14, 0, jaw, (0.20, 0.52, 0.02))
    p3 = st(reach, -0.13, 24, 26, reach, 30, 4, 0, 6, (0.15, 0.32, -0.02))
    p4 = st(reach, -0.13, 24, 28, reach, 30, 8, 26, 4, (0.15, 0.30, -0.04))
    p5 = st(reach, -0.13, 24, 26, reach, 30, 6, -28, 4, (0.15, 0.30, -0.02))
    p6 = st(reach * 0.75, -0.08, 14, 4, reach, 20, -18, 14, jaw * 0.4, (0.20, 0.36, 0.0))
    T = np.round(np.array([0, 8, 14, 18, 22, 26, 31, 44]) * t)
    return above_floor(keyed(list(zip(T, (b, p1, p2, p3, p4, p5, p6, b))))), int(T[3])


def flinch(base, power=1.0, turn=20.0, t=1.0, step=0.10):
    """Takes a hit in the chest: snaps back, stumbles, recovers."""
    b = Pose(base)
    L, R = b.at("LeftToes"), b.at("RightToes")
    a = Pose(base).hips(dy=-0.06 * power, dz=-0.02, pitch=-6 * power, yaw=turn * 0.4).add(Spine=(-7 * power, turn * 0.3, 0), Chest=(-8 * power, turn * 0.4, 0), UpperChest=(-6 * power, turn * 0.4, 0),
                                                                                         Neck=(10 * power, 0, 0), Head=(16 * power, -turn * 0.5, 6))
    a.foot("Left", L[0], L[1], heel=-6).foot("Right", R[0], R[1], heel=4)
    a.add(LeftUpperArm=(12 * power, 0, 0), RightUpperArm=(12 * power, 0, 0))
    c = Pose(base).hips(dy=-0.09 * power, dz=-0.06 * power, pitch=8 * power, yaw=turn * 0.3).add(Spine=(5 * power, turn * 0.2, 4), Chest=(5 * power, turn * 0.2, 3), Neck=(-6 * power, 0, 0),
                                                                                                Head=(-10 * power, 0, -8))
    c.foot("Left", L[0], L[1] - step * power, heel=0).foot("Right", R[0], R[1], heel=6)
    T = np.round(np.array([0, 3, 8, 17]) * t)
    return above_floor(keyed([(T[0], b), (T[1], a), (T[2], c), (T[3], b)], lag={"Head": 0.5, "LeftHand": 1, "RightHand": 1})), int(T[1])


def legs_again(c, fn, sk=CANON):
    """Moves ankles with fn(side, positions) -> positions and re-solves both legs; foot angles stay."""
    c = c.copy()
    Q, P = c.world(sk)
    for s in ("Left", "Right"):
        k = I[s + "Foot"]
        c.q = anim.ik_limb(sk, c.q, c.p, s + "Leg", fn(s, P[:, k].copy()), None, Q[:, k])
    return c


def raise_hips(c, dz, dy=0.0, sk=CANON):
    """Hips higher or lower while the feet keep doing what they did."""
    Q, P = c.world(sk)
    feet = {s: (P[:, I[s + "Foot"]].copy(), Q[:, I[s + "Foot"]].copy()) for s in ("Left", "Right")}
    c = c.copy()
    c.p = c.p + [0, dy, dz]
    for s, (p, q) in feet.items():
        c.q = anim.ik_limb(sk, c.q, c.p, s + "Leg", p, None, q)
    return c


def stride(c, k, lift=1.0, bounce=1.0, sk=CANON, air=None):
    """Shorter or longer steps at the same rhythm. air: another factor for the foot that is off the ground (runs with a short contact and long legs)."""
    c = c.copy()
    m = c.p[:, 2].mean()
    c0 = c.copy()
    c.p[:, 2] = m + (c.p[:, 2] - m) * bounce
    Q, P = c0.world(sk)
    for s in ("Left", "Right"):
        a = I[s + "Foot"]
        t = P[:, a].copy()
        lo = t[:, 2].min()
        t[:, 1] *= k if air is None else k + (air - k) * smoothstep(0.03, 0.20, t[:, 2] - lo)
        t[:, 2] = lo + (t[:, 2] - lo) * lift
        c.q = anim.ik_limb(sk, c.q, c.p, s + "Leg", t, None, Q[:, a])
    return c
