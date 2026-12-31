"""Clip sets of the crowd of acts 2 and 3. venv: python crowd2_anim.py grey [...]     (--strip: stick figures only)"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import crowd_anim as base
from crowd_anim import *  # noqa
from crowd_anim import PCH

SPIDER = anim.finger_pose(per_finger={"Index": (6, 34, 22), "Middle": (14, 30, 20), "Ring": (2, 38, 24), "Little": (10, 34, 22)}, spread=1.9, thumb=(-10, 14, 18))


def quiet_hips(c, k=0.5, bounce=0.4, sk=anim.CANON):
    """Less twist and bounce in the pelvis of a loop, the feet stay where they were."""
    Q, P = c.world(sk)
    feet = {s: (P[:, I[s + "Foot"]].copy(), Q[:, I[s + "Foot"]].copy()) for s in ("Left", "Right")}
    c = c.copy()
    h = anim.q_continuous(c.q[:, 0 if False else I["Hips"]])
    m = anim.q_norm(h[:-1].mean(0))
    c.q[:, I["Hips"]] = anim.q_slerp(np.broadcast_to(m, h.shape), h, np.full(len(c), 1 - k))
    z = c.p[:-1, 2].mean()
    c.p[:, 2] = z + (c.p[:, 2] - z) * bounce
    for s, (p, q) in feet.items():
        c.q = anim.ik_limb(sk, c.q, c.p, s + "Leg", p, None, q)
    return c


def jumps(c, keys, bones=(("Neck", 0.4), ("Head", 0.6))):
    """Head that never drifts: it is here, and then it is there. keys: (frame, nod, turn, tilt), each reached within 4 frames."""
    f = np.arange(len(c), dtype=float)
    v = np.tile(np.array(keys[0][1:], float), (len(f), 1))
    for a, b in zip(keys[:-1], keys[1:]):
        v = v + (np.array(b[1:], float) - np.array(a[1:], float)) * smoothstep(b[0] - 4, b[0], f)[:, None]
    for n, w in bones:
        c.rot(n, v * w)
    return c


def reach_of(sk, side="Right"):
    a = [I[side + n] for n in ("UpperArm", "LowerArm", "Hand")]
    return np.linalg.norm(sk.J[a[1]] - sk.J[a[0]]) + np.linalg.norm(sk.J[a[2]] - sk.J[a[1]])


# ================================================================ grey
def set_grey():
    st = Pose(ual("Idle_Loop")).hips(dz=-0.075, pitch=8, yaw=-12).spine(15, 7, 0).head(-13, 5, 0)
    st.foot("Left", -0.075, 0.10, yaw=6).foot("Right", 0.085, -0.11, yaw=-22, heel=3)
    st.hand("Left", (-0.13, 0.27, -0.22), (-0.9, -0.5, -0.5), (0.45, 0.75, -0.60), (0.10, -0.55, -0.85), rel="chest").fingers("Left", SPIDER)
    idle = additive(st, loop_len(ual("Idle_Loop"), 96), 0.7)
    idle = mv.keep_feet(idle)
    idle = jumps(idle, [(0, 0, 0, -9), (20, -4, 20, 13), (43, 5, 12, 15), (58, 0, -24, -10), (80, 4, -20, -4), (94, 0, 0, -9)])
    for at, v in ((0.16, (16, 0, 0)), (0.20, (-10, 0, 6)), (0.55, (22, 0, -8)), (0.60, (-12, 0, 0))):  # the free hand types on nothing
        mv.jerk(idle, "LeftHand", v, at, 2.0)
    idle.q[-1], idle.p[-1] = idle.q[0], idle.p[0]

    def stalk(loop, bend, nod, k=0.6, bounce=0.35, low=-0.05):
        c = quiet_hips(mv.raise_hips(loop, low), k, bounce)
        up = Pose(st).spine(bend, 0, 0).head(nod, 0, 0)
        up.hand("Left", (-0.15, 0.25, -0.20), (-0.9, -0.5, -0.5), (0.35, 0.85, -0.45), (0.10, -0.45, -0.88), rel="chest").fingers("Left", SPIDER)
        return mix(c, mv.hold(up, len(c)))
    walk = stalk(loop_len(mv.stride(ual("Walk_Loop"), 1.18, 1.15), 28), 19, -20)
    walk = sway(sway(walk, "Head", (0, 0, 5), 1, 0.0), "Chest", (0, 5, 0), 1, 0.25)
    run = stalk(loop_len(mv.stride(ual("Jog_Fwd_Loop"), 0.66, 1.05), 17), 26, -30, 0.45, 0.6, -0.045)
    run = sway(sway(run, "Chest", (0, 9, 0), 1, 0.25), "Head", (0, -5, 4), 1, 0.25)
    ap = Pose(st).hips(dy=0.01, dz=0.01, pitch=4, yaw=-34).spine(7, 10, -3).head(4, 26, 15)
    ap.foot("Left", -0.06, 0.15, yaw=-2).foot("Right", 0.12, -0.17, yaw=-52)
    ap.hand("Left", (-0.24, 0.06, -0.30), (-0.8, -0.8, -0.2), (-0.15, 0.55, -0.85), (0.55, 0.10, -0.30), rel="chest").fingers("Left", SPIDER)
    aim = mv.keep_feet(additive(ap, loop_len(ual("Idle_Loop"), 60), 0.35))
    aim = sway(aim, "Head", (0, 0, 5), 1, 0.0)
    rec = Pose(ap).hips(dy=-0.022).add(Spine=(-3, -5, 0), Chest=(-4, -7, 0), Neck=(5, 4, 0), Head=(5, 4, -5))
    rec.foot("Left", -0.06, 0.15, yaw=-2).foot("Right", 0.12, -0.17, yaw=-52)
    shoot = keyed([(0, ap), (2, rec), (7, keyed([(0, rec), (10, ap)]).trim(6, 7)), (17, ap)])
    b = Pose(idle)
    a1, e1 = mv.swipe(idle, "Left", 0.92, 0.95, 0.20, 0.02, 14)
    anim.set_fingers(a1, anim.CLAW, ("Left",))
    L, R = b.at("LeftToes"), b.at("RightToes")

    def bt(dy, dz, pitch, yaw, bend, turn, nod, ht, step, h):
        p = Pose(idle).hips(dy=dy, dz=dz, pitch=pitch, yaw=yaw).spine(bend, turn, 0).head(nod, ht, 0)
        return p.foot("Right", R[0], R[1] + step, heel=0 if step else 3, yaw=-14 if step else -22).foot("Left", L[0], L[1], heel=h, yaw=6)
    a2 = keyed([(0, b), (8, bt(-0.04, 0.02, 0, -34, 2, -22, -6, 36, 0.0, 0)), (13, bt(0.13, -0.08, 17, 14, 20, 20, -16, -18, 0.30, 22)), (17, bt(0.14, -0.11, 23, 18, 28, 24, -14, -22, 0.30, 30)), (31, b)])
    hit, eh = mv.flinch(idle, 1.35, 26, 1.0, 0.12)
    jumps(hit, [(0, 0, 0, 0), (6, 0, 0, 16), (18, 0, 0, 0)])
    db = start_from(idle, ual("Death01").trim(4).speed(1.08), 5)
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "aim": (aim,), "shoot": (shoot, 1), "attack": (a1, e1), "attack2": (above_floor(a2), 13), "hit": (hit, eh), "death_back": (db,),
            "death_front": (mv.death_front(idle, 61, 1.12, -1, 8),)}


def post_grey(name, c, sk, d):
    n = len(c)
    f = np.arange(n, dtype=float)
    low = dict(g=(0.175, 0.37, -0.19), v=(-0.10, 0.98, 0.16), u=(0.12, -0.15, 1))
    pr = (0.30, -0.70, -1.0)
    put = lambda g, v, u, w=1.0: hold_weapon(c, sk, d, at_chest(c, sk, g), chest_dir(c, sk, v), chest_dir(c, sk, u), None, w, pole_r=pr)
    if name in ("aim", "shoot"):
        P = c.world(sk)[1]
        kick = np.interp(f, [0, 1, 3, 9, 17], [0, 1, 0.8, 0.2, 0]) if name == "shoot" else 0 * f
        sh = P[:, I["RightUpperArm"]]
        L = reach_of(sk)
        g = sh + np.stack([0 * f - 0.045, L * 1.03 - 0.05 * kick, 0.022 + 0.050 * kick], -1)
        return hold_weapon(c, sk, d, g, np.stack([0 * f, np.cos(0.42 * kick), np.sin(0.42 * kick)], -1), (0.22, 0, 1), None, pole_r=(0.7, 0.0, -0.9))
    if name == "attack2":  # the barrel comes down on something
        T = [0, 8, 13, 17, 31]
        pc = lambda K: np.stack([PCH(T, np.array(K, float)[:, j], f) for j in range(3)], -1)
        g = pc([low["g"], (0.24, 0.10, 0.34), (0.10, 0.50, 0.10), (0.02, 0.44, -0.22), low["g"]])
        v = norm(pc([low["v"], (0.05, -0.10, 1.0), (-0.10, 1.0, 0.05), (-0.25, 0.75, -0.75), low["v"]]))
        u = pc([low["u"], (0.0, -1.0, 0.0), (0.1, 0.0, 1.0), (0.1, 0.7, 0.75), low["u"]])
        return put(g, v, u)
    if name == "run":
        return put((0.175, 0.34, -0.17), (-0.08, 0.92, 0.42), (0.12, -0.4, 1))
    if name.startswith("death"):
        return put(low["g"], low["v"], low["u"], 1 - smoothstep(1, 10, f))
    return put(low["g"], low["v"], low["u"])


# ================================================================ things that dangle
def pendulum(X, out, L, loop=False, lean=0.05, damp=1.7, floor=0.02, sub=10, reach=None, most=75.0):
    """Direction (n,3) in which something hangs from the moving points X. L: distance of its weight, reach: of its far end.
    out: side on which there is no body. most: degrees it may swing away from straight down."""
    n = len(X)
    X, out = np.asarray(X, float), norm(np.asarray(out, float))
    m = n - 1 if loop else n
    turns = 5 if loop else 1
    i = np.arange(m * turns + (1 if loop else 0)) % m if loop else np.arange(n)
    X_, N_ = X[i], out[i]
    p = X_[0] - [0, 0, L]
    v = np.zeros(3)
    dt = 1 / (30 * sub)
    D = np.empty((len(i), 3))
    reach = reach or L
    cap = -np.cos(np.radians(most))

    def fix(q, x, nn):
        d = norm(q - x)
        for _ in range(3):
            k = d @ nn
            if k < lean:
                d = norm(d + nn * (lean - k))
            low = max((floor - x[2]) / reach, -1.0)  # the far end stays on top of the ground
            z = min(max(d[2], low), max(cap, low))
            if z != d[2]:
                h = d[:2] if np.hypot(*d[:2]) > 1e-6 else nn[:2] + 1e-6
                d = np.array([*(norm(h) * np.sqrt(max(1 - z * z, 0))), z])
        return x + d * L
    p = fix(p, X_[0], N_[0])
    D[0] = (p - X_[0]) / L
    for f in range(1, len(i)):
        for k in range(sub):
            t = (k + 1) / sub
            x, nn = X_[f - 1] * (1 - t) + X_[f] * t, norm(N_[f - 1] * (1 - t) + N_[f] * t)
            v = (v + np.array([0, 0, -9.81]) * dt) * np.exp(-damp * dt)
            q = fix(p + v * dt, x, nn)
            v = (q - p) / dt
            v *= min(1.0, 14.0 / max(np.linalg.norm(v), 1e-9))
            p = q
        D[f] = (p - x) / L
    if not loop:
        return D
    a, b = D[-m - 1:-1], D[-2 * m - 1:-m - 1]
    w = smoothstep(0.7, 1.0, np.arange(m) / m)[:, None]  # the last round runs into itself
    d = norm(a * (1 - w) + b * w)
    return np.concatenate([d, d[:1]])


def dangle(c, sk, d, name, L, out, loop, **kw):
    """World rotations of an extra bone that hangs (rest: straight down); out: rest direction away from the body."""
    _, par, o, F = bone_of(d, name)
    Q, P = c.world(sk)
    k = I[par]
    R = mat_from_q(Q[:, k]) @ CR[k].T
    X = P[:, k] + R @ (np.asarray(o, float) - np.asarray(d["J"][par], float))
    out = norm(np.asarray(out, float))
    N_ = R @ out
    D = pendulum(X, N_, L, loop, **kw)

    def basis(z, y):
        y = y - np.sum(y * z, -1, keepdims=True) * z
        y = norm(y)
        return np.stack([np.cross(y, z), y, z], -1)
    return basis(-D, N_) @ basis(np.array([0, 0, 1.0]), out).T @ np.asarray(F, float)


# ================================================================ tall one
def set_arm(c, sk, side, wrist, pole, fingers=None, palm=None, w=1.0):
    """Wrist to world points, elbow towards pole, fingers and palm along world directions (constant or per frame)."""
    b = lambda v: np.broadcast_to(np.asarray(v, float), (len(c), 3))
    rot = None
    if fingers is not None:
        y = norm(b(fingers))
        z = norm(b(palm) - np.sum(b(palm) * y, -1, keepdims=True) * y)
        rot = q_from_mat(np.stack([np.cross(y, z), y, z], -1))
    c.q = anim.ik_limb(sk, c.q, c.p, side + "Arm", b(wrist), b(pole), rot, w)
    return c


def lagged(x, k, loop):
    """x a few frames late and a little softer."""
    from scipy.ndimage import gaussian_filter1d
    if loop:
        y = gaussian_filter1d(np.roll(x[:-1], k, 0), 1.5, axis=0, mode="wrap")
        return np.concatenate([y, y[:1]])
    i = np.maximum(np.arange(len(x)) - k, 0)
    return gaussian_filter1d(x[i], 1.5, axis=0, mode="nearest")


HOOK = anim.finger_pose(curl=(16, 26, 18), spread=1.3, thumb=(4, 10, 10))


def set_tall_one():
    src = ual("Idle_Loop")
    st = Pose(src).hips(dz=-0.075, pitch=12, yaw=-7).spine(27, 6, 0).head(-30, 0, 0)
    st.foot("Left", -0.150, 0.10, yaw=10).foot("Right", 0.155, -0.10, yaw=-24)
    idle = additive(st, loop_len(src, 120), 1.0)
    f = np.arange(121) / 120 * 2 * np.pi
    idle.p[:, 0] += 0.018 * np.sin(f)
    idle.p[:, 2] -= 0.010 * (1 - np.cos(f)) / 2
    idle = mv.keep_feet(idle)
    idle = jumps(idle, [(0, 0, 0, -4), (26, 3, 24, 9), (62, 4, 20, 11), (76, -3, -26, -7), (104, 0, -22, -9), (118, 0, 0, -4)], (("Neck", 0.45), ("Head", 0.55)))
    idle = sway(sway(idle, "Chest", (2.0, 0, 0), 2, 0.0), "Chest", (0, 0, 2.5), 1, 0.1)
    idle.q[-1], idle.p[-1] = idle.q[0], idle.p[0]

    def gait(loop, bend, nod, twist, bob, k, low, dy=0.0):
        c = quiet_hips(mv.raise_hips(loop, low, dy), k, bob)
        up = Pose(st).spine(bend, 0, 0).head(nod, 0, 0)
        c = mix(c, mv.hold(up, len(c)))
        c = sway(sway(c, "Chest", (0, twist, 0), 1, 0.25), "UpperChest", (0, twist * 0.6, 0), 1, 0.25)
        c = sway(sway(c, "Neck", (0, -twist * 0.7, 0), 1, 0.25), "Head", (0, -twist * 0.7, 0), 1, 0.25)
        return sway(sway(c, "Chest", (1.6, 0, 0), 2, 0.1), "Neck", (-2.4, 0, 0), 2, 0.02)
    walk = gait(loop_len(mv.stride(ual("Walk_Loop"), 0.98, 1.3), 44), 33, -36, 7, 0.9, 0.6, -0.065)
    run = gait(loop_len(mv.stride(ual("Jog_Fwd_Loop"), 0.66, 1.15), 32), 40, -46, 10, 0.75, 0.6, -0.07)
    b = Pose(idle)
    L, R = b.at("LeftToes"), b.at("RightToes")

    def bt(dy, dz, pitch, yaw, bend, turn, nod, ht, sl=0.0, hl=0, sr=0.0, hr=0, lz=0.0, rz=0.0):
        p = Pose(idle).hips(dy=dy, dz=dz, pitch=pitch, yaw=yaw).spine(bend, turn, 0).head(nod, ht, 0)
        return p.foot("Left", L[0], L[1] + sl, z=lz, heel=hl, yaw=10).foot("Right", R[0], R[1] + sr, z=rz, heel=hr, yaw=-24)
    # both fists from above
    a1 = keyed([(0, b), (7, bt(-0.03, -0.05, 14, -4, 26, 0, -26, 0)), (14, bt(-0.05, 0.05, -4, 0, -12, 0, 6, 0, 0.10, 0, 0, 10, 0.06)), (18, bt(0.06, -0.03, 12, 0, 16, 0, -12, 0, 0.30, 0, 0, 22, 0.04)),
                (21, bt(0.17, -0.19, 34, 0, 50, 0, -44, 0, 0.32, 0, 0, 36)), (25, bt(0.18, -0.23, 37, 0, 55, 0, -44, 0, 0.32, 0, 0, 40)), (36, bt(0.09, -0.10, 22, -3, 36, 2, -34, 0, 0.16, 6, 0, 16)), (50, b)])
    # the back of an armoured arm
    a2 = keyed([(0, b), (10, bt(-0.02, -0.10, 16, 20, 26, 34, -26, -30, 0, 0, 0, 14)), (14, bt(0.06, -0.12, 18, 4, 28, 4, -30, 4, 0, 6, 0.10, 6)), (17, bt(0.09, -0.13, 18, -14, 28, -22, -30, 26, 0, 12, 0.16, 0)),
                (22, bt(0.08, -0.12, 14, -28, 24, -40, -26, 40, 0, 20, 0.16, 0)), (30, bt(0.05, -0.09, 13, -24, 25, -30, -28, 34, 0, 12, 0.10, 0)), (44, b)])
    # head down behind the plates, straight through
    bash = keyed([(0, b), (9, bt(-0.07, -0.16, 22, -4, 34, 0, -34, 0, 0, 0, 0, 8)), (13, bt(0.10, -0.12, 28, 0, 34, 0, -40, 0, 0.26, 0, 0, 26, 0.05)), (16, bt(0.27, -0.13, 32, 0, 30, 0, -46, 0, 0.38, 0, 0, 44)),
                  (21, bt(0.28, -0.16, 30, 0, 32, 0, -44, 0, 0.38, 0, 0.0, 42)), (30, bt(0.12, -0.10, 20, -4, 30, 2, -34, 0, 0.19, 8, 0, 18)), (42, b)])
    # something heavy, from where it stood
    thr = keyed([(0, b), (11, bt(-0.10, -0.06, 2, -36, 6, -34, -6, 56, 0.06, 0, 0, 0, 0.03)), (15, bt(0.05, -0.06, 12, -4, 14, 0, -16, 6, 0.24, 0, 0, 18)), (17, bt(0.12, -0.08, 18, 10, 24, 18, -24, -20, 0.26, 0, 0, 30)),
                 (22, bt(0.14, -0.12, 26, 18, 38, 28, -34, -34, 0.26, 0, 0, 38)), (32, bt(0.08, -0.08, 18, 6, 32, 14, -32, -14, 0.13, 6, 0, 14)), (44, b)])
    hit, eh = mv.flinch(idle, 0.55, 16, 1.15, 0.05)
    db = start_from(idle, ual("Death01").trim(5).speed(0.80), 8)
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "attack": (above_floor(a1), 21), "attack2": (above_floor(a2), 17), "bash": (above_floor(bash), 16), "throw": (above_floor(thr), 17),
            "hit": (hit, eh), "death_back": (db,), "death_front": (mv.death_front(idle, 71, 0.80, 1, 5, loose=True),)}


def post_tall_one(name, c, sk, d):
    n = len(c)
    f = np.arange(n, dtype=float)
    loop = name in LOOPS
    _, P = c.world(sk)
    S = {s: P[:, I[s + "UpperArm"]].copy() for s in ("Left", "Right")}
    A = reach_of(sk)
    mid = 0.5 * (S["Left"] + S["Right"])
    sg = {"Left": -1.0, "Right": 1.0}
    fy = {s: P[:, I[s + "Toes"], 1] for s in S}
    step = fy["Left"] - fy["Right"]
    amp = max(np.ptp(step) / 2, 1e-6)
    ph = (step - step.mean()) / amp if name in ("walk", "run") else 0 * f   # +1: left foot in front
    fwd, base_y, out, flex = {"walk": (0.34, 0.10, 0.15, 0.05), "run": (0.70, 0.12, 0.20, 0.13)}.get(name, (0.0, 0.10, 0.16, 0.0))

    def hanging(s):
        """Long arms that are carried along rather than swung."""
        x = lagged(ph * sg[s], 3, loop) if name in ("walk", "run") else 0 * f
        y = base_y + fwd * x
        r = A * (0.955 - flex * (0.5 + 0.5 * x) - (0.02 if s == "Left" else 0.0))
        z = -np.sqrt(np.maximum(r * r - y * y - out * out, 0.01))
        w = S[s] + np.stack([0 * f + out * sg[s], y, z], -1)
        if name in ("hit", "idle"):  # a moment late
            w = w + (lagged(S[s], 3, loop) - S[s]) * [0.7, 0.7, 0]
        tilt = 0.25 + 0.75 * np.maximum(x, -0.3) * (1.0 if name == "run" else 0.6)
        fi = np.stack([0 * f - 0.05 * sg[s], tilt, 0 * f - 1], -1)
        return w, fi, np.array([-0.80 * sg[s], -0.55, 0.0]), np.array([0.55 * sg[s], -1.0, 0.0])

    def keys(T, K):
        return np.stack([PCH(T, np.array(K, float)[:, j], f) for j in range(np.shape(K)[1])], -1)
    H = {s: hanging(s) for s in S}
    at = lambda k, s, v: mid[k] + np.array([v[0] * sg[s], v[1], v[2]])  # v: sideways away from the middle, front, up
    plan = {}
    if name == "attack":
        T = [0, 7, 14, 17, 19, 21, 25, 36, 50]
        for s in S:
            w, fi, pa, po = H[s]
            W = [w[0], at(7, s, (0.42, 0.30, -0.85)), at(14, s, (0.17, -0.34, 1.12)), at(17, s, (0.15, 0.40, 1.32)), at(19, s, (0.14, 1.10, 0.72)), [0.14 * sg[s], 2.18, 0.27], [0.15 * sg[s], 2.16, 0.24], at(36, s, (0.34, 0.75, -1.02)), w[-1]]
            F = [fi[0], (-0.2 * sg[s], 0.4, -0.9), (0, -0.55, 0.8), (0, 0.35, 0.95), (0, 0.95, 0.2), (0, 0.75, -0.66), (0, 0.72, -0.7), (0, 0.45, -0.9), fi[-1]]
            G = [pa, pa, (-sg[s], 0, 0), (-sg[s], 0, 0), (-sg[s], 0, 0), (-sg[s], 0, -0.1), (-sg[s], 0, -0.1), pa, pa]
            O = [po, (sg[s], -0.4, 0.1), (sg[s], 0.35, 0.25), (sg[s], 0.2, 0.3), (sg[s], 0, 0.4), (sg[s], -0.1, 0.5), (sg[s], -0.1, 0.5), (0.8 * sg[s], -0.8, 0.1), po]
            plan[s] = (keys(T, W), keys(T, F), keys(T, G), keys(T, O))
        fist = np.interp(f, [0, 8, 14, 30, 46], [0, 1, 1, 1, 0])
    elif name == "attack2":
        T = [0, 10, 14, 17, 20, 23, 30, 44]
        w, fi, pa, po = H["Right"]
        a = lambda k, v: mid[k] + v
        W = [w[0], a(10, (-0.62, 0.55, -0.62)), a(14, (-0.10, 1.35, -0.72)), a(17, (0.62, 1.42, -0.66)), a(20, (1.36, 0.86, -0.42)), a(23, (1.58, 0.22, -0.30)), a(30, (1.20, 0.10, -0.80)), w[-1]]
        F = [fi[0], (-0.9, 0.35, -0.4), (-0.35, 1.0, -0.25), (0.25, 1.0, -0.2), (0.85, 0.5, -0.1), (1.0, 0.0, -0.1), (0.6, 0.0, -0.9), fi[-1]]
        G = [pa, (0.1, -1.0, -0.3), (-0.9, -0.4, -0.1), (-0.95, 0.1, -0.1), (-0.5, 0.9, 0.0), (0.0, 1.0, 0.0), (-0.6, -0.3, 0.2), pa]
        O = [po, (0.7, 0.2, 0.7), (0.9, 0.0, 0.4), (0.7, -0.6, 0.3), (0.3, -0.9, 0.2), (0.0, -1.0, 0.2), (0.3, -1.0, 0.0), po]
        plan["Right"] = tuple(keys(T, x) for x in (W, F, G, O))
        w, fi, pa, po = H["Left"]
        W = [w[0], w[10] + [-0.10, -0.35, 0.10], w[14] + [-0.10, -0.10, 0.04], w[17] + [-0.12, 0.20, 0.08], w[20] + [-0.05, 0.42, 0.16], w[23] + [0.0, 0.45, 0.20], w[30] + [0, 0.25, 0.08], w[-1]]
        plan["Left"] = (keys(T, W), fi, pa, po)
        fist = np.interp(f, [0, 8, 14, 24, 40], [0, 0.7, 1, 0.6, 0])
    elif name == "bash":
        T = [0, 9, 13, 16, 21, 30, 42]
        for s in S:
            w, fi, pa, po = H[s]
            hi = 0.10 if s == "Right" else -0.04
            W = [w[0], at(9, s, (-0.16, 0.62, -0.32 + hi)), at(13, s, (-0.14, 0.85, 0.02 + hi)), at(16, s, (-0.10, 0.98, 0.16 + hi)), at(21, s, (-0.08, 0.96, 0.10 + hi)), at(30, s, (0.36, 0.55, -0.95)), w[-1]]
            F = [fi[0], (-0.55 * sg[s], 0.2, 0.8), (-0.35 * sg[s], 0.1, 1.0), (-0.3 * sg[s], 0.05, 1.0), (-0.3 * sg[s], 0.05, 1.0), (-0.1 * sg[s], 0.5, -0.8), fi[-1]]
            G = [pa, (0, -1, 0.1), (0, -1, 0.05), (0, -1, 0.05), (0, -1, 0.05), pa, pa]
            O = [po, (sg[s], 0.3, -0.8), (sg[s], 0.5, -0.7), (0.9 * sg[s], 0.7, -0.6), (0.9 * sg[s], 0.6, -0.7), (0.9 * sg[s], -0.6, -0.1), po]
            plan[s] = tuple(keys(T, x) for x in (W, F, G, O))
        fist = np.interp(f, [0, 8, 14, 24, 40], [0, 1, 1, 1, 0])
    elif name == "throw":
        T = [0, 7, 11, 14, 17, 19, 23, 32, 44]
        w, fi, pa, po = H["Right"]
        a = lambda k, v: mid[k] + v
        W = [w[0], a(7, (1.10, -0.55, -0.45)), a(11, (1.08, -0.72, 0.62)), a(14, (0.66, 0.10, 1.12)), a(17, (0.22, 1.15, 0.86)), a(19, (0.02, 1.42, 0.10)), a(23, (-0.35, 1.05, -0.92)), a(32, (0.20, 0.72, -1.15)), w[-1]]
        F = [fi[0], (0.7, -0.7, 0.0), (0.2, -0.6, 0.8), (0.1, 0.0, 1.0), (0.0, 0.8, 0.6), (-0.1, 1.0, -0.4), (-0.4, 0.4, -0.9), (-0.2, 0.5, -0.9), fi[-1]]
        G = [pa, (0, 0, 1), (0, 0.6, 0.8), (0, 1, 0.1), (0, 0.6, -0.8), (0, -0.4, -1), (-0.4, -1, 0), pa, pa]
        O = [po, (0.4, -0.6, 0.4), (1.0, 0.3, 0.2), (1.0, 0.5, 0.3), (1.0, 0.0, 0.5), (0.9, -0.2, 0.5), (0.8, -0.3, 0.5), (0.7, -0.8, 0.1), po]
        plan["Right"] = tuple(keys(T, x) for x in (W, F, G, O))
        w, fi, pa, po = H["Left"]
        W = [w[0], w[7] + [-0.15, 0.55, 0.30], w[11] + [-0.10, 1.05, 0.90], w[14] + [-0.20, 0.75, 0.70], w[17] + [-0.35, 0.10, 0.30], w[19] + [-0.35, -0.15, 0.25], w[23] + [-0.30, -0.35, 0.25], w[32] + [-0.10, -0.12, 0.05], w[-1]]
        plan["Left"] = (keys(T, W), keys(T, [fi[0], (0, 0.8, -0.6), (0, 1, 0), (0, 0.9, -0.4), (-0.2, 0.5, -0.9), (-0.2, 0.2, -1), (-0.2, 0, -1), fi[32], fi[-1]]), pa, po)
        fist = np.interp(f, [0, 6, 16, 18, 30, 42], [0, 0.55, 0.55, 0, 0, 0])
    else:
        fist = 0 * f
    dead = name.startswith("death")
    w_ = 1 - smoothstep(1, 11, f) if dead else 1.0
    for s in S:
        w, fi, pa, po = plan.get(s, H[s])
        set_arm(c, sk, s, w, po, fi, pa, w_)
    c = anim.spread_twist(c, 0.5)
    anim.set_fingers(c, HOOK)
    if fist.max() > 0:
        anim.set_fingers(c, anim.FIST, w=0.62 * fist)
    if name == "idle":  # one finger after the other
        for s, t0 in (("Left", 0.30), ("Right", 0.70)):
            mv.jerk(c, s + "Hand", (0, 0, 9 * sg[s]), t0, 7)
    skin = base.Skin(d, 1)
    c = hands_up(c, sk, skin, 0.055)  # the one finger bone of the horde reaches lower than the three joints it stands for
    if loop:
        c.q[-1], c.p[-1] = c.q[0], c.p[0]
    return c


def hands_up(c, sk, skin, eps=0.01):
    """Lifts wrists wherever fingers would go through the floor."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    reg = skin.regions()
    for s in ("Left", "Right"):
        ix = reg.get(s[0] + "arm")
        for _ in range(3):
            up = np.maximum(eps - skin.zv(c, sk)[:, ix].min(1), 0)
            if up.max() < 2e-3:
                break
            up = gaussian_filter1d(maximum_filter1d(up, 5), 1.2, mode="nearest")
            Q, P = c.world(sk)
            k = I[s + "Hand"]
            c.q = anim.ik_limb(sk, c.q, c.p, s + "Arm", P[:, k] + np.stack([0 * up, 0 * up, up], -1), None, Q[:, k])
    return c


def gear_up(c, sk, d, bone="Weapon", side="Right", eps=0.004):
    """Lifts the hand wherever the thing in it would go through the floor."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    A = d["atlas"]
    pid = [d["names"].index(p) for p, b in d["extra"]["rigid"].items() if b == bone]
    v = A.co[np.unique(A.lv[A.tris()][np.isin(A.pid, pid)])]
    k = I[side + "Hand"]
    loc = (v - np.asarray(d["J"][side + "Hand"], float)) @ CR[k]
    c = c.copy()
    for _ in range(4):
        Q, P = c.world(sk)
        z = q_rot(Q[:, k][:, None].repeat(len(v), 1), np.broadcast_to(loc, (len(c),) + loc.shape))[..., 2].min(1) + P[:, k, 2]
        up = np.maximum(eps - z, 0)
        if up.max() < 2e-3:
            break
        up = gaussian_filter1d(maximum_filter1d(up, 5), 1.0, mode="nearest")
        c.q = anim.ik_limb(sk, c.q, c.p, side + "Arm", P[:, k] + np.stack([0 * up, 0 * up, up], -1), None, Q[:, k])
    return c


def after_grey(name, c, sk, d):
    return gear_up(c, sk, d) if name.startswith("death") else c


def swing_tall_one(name, c, sk, d):
    loop = name in LOOPS
    r = {}
    for s in ("Left", "Right"):
        E, W = d["J"][s + "LowerArm"], d["J"][s + "Hand"]
        o = np.asarray(bone_of(d, s + "HandChain")[2], float)
        a = norm(W - E)
        v = o - E
        r[s + "HandChain"] = dangle(c, sk, d, s + "HandChain", 0.13 if s == "Left" else 0.07, v - v @ a * a, loop, reach=0.25 if s == "Left" else 0.13, damp=3.0)
    K, Q = d["J"]["RightLowerLeg"], d["J"]["RightFoot"]
    a, v = norm(Q - K), np.asarray(bone_of(d, "RightFootChain")[2], float) - K
    r["RightFootChain"] = dangle(c, sk, d, "RightFootChain", 0.10, v - v @ a * a, loop, reach=0.19, damp=4.0, most=85.0)
    r["ChestPass"] = dangle(c, sk, d, "ChestPass", 0.14, (0, 1, 0), loop, lean=0.0, damp=5.0, reach=0.24, most=50.0)
    return r


# ================================================================ soldiers
def falling_over(n, t0, start=4.0, w0=0.55, L=1.75, end=88.0, bounce=5.0, back=0.22):
    """Angle in degrees of something stiff that tips over at frame t0: free fall about its edge, one bounce. Returns (angles, frame of impact)."""
    a, w, out, hit = np.radians(start), w0, [], None
    for f in range(n):
        if f < t0:
            out.append(start * smoothstep(0, t0, f))
            continue
        if hit is None:
            out.append(np.degrees(a))
            for _ in range(20):
                w += 1.5 * 9.81 / L * np.sin(a) / 600
                a += w / 600
            if np.degrees(a) >= end:
                hit = f + 1
        else:
            u = (f - hit) / 30 / back
            out.append(end - bounce * 4 * u * (1 - u) if u < 1 else end)
    return np.array(out), hit or n - 1


def topple(base, stiff, n, t0=5, yaw=0.0, back=True, flop=None, sk=anim.CANON, **kw):
    """Goes rigid (pose stiff), then falls over in one piece, backwards or on the face. flop: pose of the arms after the impact."""
    c = keyed([(0, Pose(base)), (t0, stiff), (n - 1, stiff)])
    a, hit = falling_over(n, t0, **kw)
    Q, P = stiff.c.world(sk)
    s_ = [sk.sole_world(Q, P, s)[0] for s in ("Left", "Right")]
    y = min(q[:, 1].min() for q in s_) if back else max(q[:, 1].max() for q in s_)
    piv = np.array([stiff.c.p[0, 0], y, 0.0])
    r = np.radians(a) * (1 if back else -1)
    w = np.radians(yaw) * smoothstep(t0, hit, np.arange(n))
    o = 0 * r
    c.p = piv + q_rot(q_mul(q_exp(np.stack([o, o, w], -1)), q_exp(np.stack([r, o, o], -1))), c.p - piv)
    c.q[:, I["Hips"]] = q_mul(q_mul(q_exp(np.stack([o, w, o], -1)), q_exp(np.stack([-r, o, o], -1))), c.q[:, I["Hips"]])  # the same turn, in the axes of the hips: left, up, front
    if flop is not None:
        w = smoothstep(hit - 1, hit + 7, np.arange(n))
        arms = [b for b in mv.ARMS]
        c = c.blend(hold(flop, n), w, arms)
    return c, hit


def loose_hat(c, sk, loop, gain=1.7, most=7.0, bone="Head", extra=None):
    """World rotation of something that sits on the head and is always a little late. extra: (n,3) degrees on top, in head axes."""
    from scipy.ndimage import gaussian_filter1d
    from lib.common import mat_from_q as mq
    Q, _ = c.world(sk)
    k = I[bone]
    q = anim.q_continuous(Q[:, k])
    m = len(q) - 1
    if loop:
        d = anim.q_log(q_mul(np.roll(q[:-1], -1, 0), anim.q_inv(np.roll(q[:-1], 1, 0)))) * 0.5
        d = gaussian_filter1d(d, 1.2, axis=0, mode="wrap")
        d = np.concatenate([d, d[:1]])
    else:
        i = np.arange(len(q))
        d = anim.q_log(q_mul(q[np.minimum(i + 1, m)], anim.q_inv(q[np.maximum(i - 1, 0)]))) * 0.5
        d = gaussian_filter1d(d, 1.2, axis=0, mode="nearest")
    v = -d * gain
    a = np.linalg.norm(v, axis=1, keepdims=True)
    v = v * np.minimum(1, np.radians(most) * np.tanh(a / np.radians(most)) / np.maximum(a, 1e-9))
    W = mq(q_exp(v)) @ mq(q) @ CR[k].T
    if extra is not None:
        W = W @ mq(q_exp(np.radians(extra)))
    return W


def set_infected_soldier():
    """The drill is still in there somewhere. The arm has other plans."""
    st = Pose(ual("Idle_Loop")).hips(dx=0.02, dz=-0.030, pitch=3, roll=4, yaw=-5).spine(9, -4, 9).head(4, 4, -15)
    st.foot("Left", -0.095, 0.03, yaw=9).foot("Right", 0.120, -0.03, yaw=-16)
    st.hand("Left", (-0.075, 0.015, -0.515), (-0.5, -1, 0.1), (0.02, 0.12, -1), (1, 0.05, 0.1)).fingers("Left", anim.RELAXED)
    st.hand("Right", (0.215, 0.075, -0.455), (0.8, -0.8, 0.0), (0.10, 0.25, -1), (-0.75, 0.15, 0.0)).fingers("Right", HOOK)
    idle = additive(st, loop_len(ual("Idle_Loop"), 120), 0.9)
    # he starts to salute, and forgets what for
    f = np.arange(121, dtype=float)
    up = Pose(st).add(Chest=(-4, 0, -4), UpperChest=(-4, 0, -4)).head(-4, 0, -6)
    up.hand("Right", (0.205, 0.235, 0.060), (1, -0.3, -0.1), (-0.75, 0.10, 0.62), (-0.1, -0.75, -0.6))
    half = Pose(st).add(Chest=(-2, 0, -3), UpperChest=(-3, 0, -2)).head(2, -4, -10)
    half.hand("Right", (0.260, 0.265, -0.120), (1, -0.4, -0.5), (-0.55, 0.55, 0.50), (-0.35, -0.65, -0.6))
    sal = keyed([(0, st), (38, st), (50, half), (55, up), (61, half), (66, up), (74, up), (86, st), (120, st)], lag={"RightHand": 1.5})
    w = smoothstep(34, 46, f) * smoothstep(92, 82, f)
    idle = idle.blend(sal, w, mv.arm("Right") + ["Chest", "UpperChest", "Neck", "Head"])
    idle = mv.keep_feet(sway(sway(idle, "Chest", (2.4, 0, 1.6), 1, 0.1), "Hips", (0, 0, 1.2), 1, 0.6))
    for at, bone, v, wd in ((0.12, "Head", (0, 16, 8), 1.7), (0.19, "Head", (-6, -20, -6), 1.8), (0.47, "RightLowerArm", (0, 0, 9), 1.3), (0.52, "RightLowerArm", (0, 0, -11), 1.3), (0.56, "RightHand", (14, 0, 0), 1.4),
                            (0.80, "Head", (0, 24, 10), 2.0), (0.84, "LeftHand", (18, 0, 0), 1.6), (0.88, "Head", (8, -12, -8), 1.7)):
        idle = mv.jerk(idle, bone, v, at, wd)
    idle.rot("Jaw", np.stack([13 + 4 * np.sin(f / 120 * 2 * np.pi * 3), 0 * f, 0 * f], -1))
    idle.q[-1], idle.p[-1] = idle.q[0], idle.p[0]

    def quick_march(n, stride, air, lift, bounce, bend, swing, low, seed):
        """Legs of a run, slow enough for the horde to play it three times as fast; the left arm keeps time, the right one is luggage."""
        c = mv.raise_hips(loop_len(mv.stride(ual("Jog_Fwd_Loop"), stride, lift, bounce, air=air), n), low)
        c = quiet_hips(c, 0.8, 0.8)
        t = np.arange(len(c)) / n * 2 * np.pi
        P = c.world()[1]
        d = P[:, I["RightFoot"], 1] - P[:, I["LeftFoot"], 1]
        ph = np.angle(np.sum(d[:-1] * np.exp(-1j * t[:-1])))
        beat = np.cos(t + ph)  # +1: right foot in front
        tr = Pose(st).spine(bend, -4, 9).head(-bend * 0.62, 4, -13)
        keys = []
        for k in range(9):
            b = beat[int(round(k / 8 * n))]
            u = Pose(tr).add(Spine=(0, 5 * b, 0), Chest=(0, 7 * b, 0))
            u.hand("Left", (-0.13 - 0.02 * b, 0.02 + swing * b, -0.47 + 0.16 * abs(b) ** 1.5), (-0.5, -1, 0.0), (0.05, 0.25 + 0.9 * b, -0.85 + 0.55 * abs(b)), (1, 0.1, 0.0)).fingers("Left", anim.FIST)
            u.hand("Right", (0.27 + 0.03 * b, 0.05 - 0.17 * b, -0.43), (0.9, -0.7, 0.1), (0.12, 0.30 - 0.5 * b, -1), (-0.8, 0.1, 0.0)).fingers("Right", HOOK)
            keys.append((round(k / 8 * n), u))
        keys[-1] = (n, keys[0][1])
        up = keyed(keys)
        up.q[-1] = up.q[0]
        c = mix(c, up)
        c = sway(sway(c, "Head", (5, 0, 7), 1, 0.1 + ph / 6.28), "Neck", (3, 0, 0), 2, 0.05)
        c.rot("Jaw", np.stack([17 + 5 * np.sin(2 * t), 0 * t, 0 * t], -1))
        c.q[-1], c.p[-1] = c.q[0], c.p[0]
        return above_floor(c)
    walk = quick_march(48, 0.42, 0.85, 0.95, 0.40, 17, 0.30, 0.055, 1)
    run = quick_march(18, 0.50, 0.95, 1.05, 0.45, 25, 0.34, 0.050, 2)
    b = Pose(idle)
    L, R = b.at("LeftToes"), b.at("RightToes")

    def bt(dy, dz, pitch, yaw, bend, turn, lean, nod, ht, sl=0.0, hl=0, sr=0.0, hr=0, lz=0.0, rz=0.0, jaw=12):
        p = Pose(idle).hips(dy=dy, dz=dz, pitch=pitch, yaw=yaw).spine(bend, turn, lean).head(nod, ht, -8).jaw(jaw)
        return p.foot("Left", L[0], L[1] + sl, z=lz, heel=hl, yaw=9).foot("Right", R[0], R[1] + sr, z=rz, heel=hr, yaw=-16)
    lh = lambda p, v, el=(-1, -0.3, -0.3), fi=(0, 0.6, -0.6): p.hand("Left", v, el, fi, (0.6, -0.3, -0.6), rel="chest")
    rh = lambda p, v, el, fi, pa: p.hand("Right", v, el, fi, pa, rel="chest").fingers("Right", anim.CLAW)
    # the arm goes up like a sack of coal and comes down like one
    k1 = rh(lh(bt(-0.05, -0.03, 0, -22, -6, -26, 10, -8, 24, jaw=22), (-0.26, 0.36, -0.04)), (0.30, -0.10, 0.40), (1, 0.1, 0.4), (0.05, -0.55, 0.85), (-0.1, 0.8, 0.5))
    k1b = rh(lh(bt(-0.04, 0.0, -4, -20, -12, -22, 8, -10, 22, 0.10, 0, 0, 8, 0.05, jaw=30), (-0.27, 0.36, 0.02)), (0.20, -0.06, 0.52), (1, 0.3, 0.4), (-0.10, -0.70, 0.70), (0, 0.7, 0.7))
    k2 = rh(lh(bt(0.12, -0.10, 20, 6, 22, 12, -2, -16, -10, 0.27, 0, 0, 24, jaw=34), (-0.30, 0.16, -0.18)), (0.06, 0.52, 0.06), (1, 0.0, 0.3), (-0.10, 1, -0.25), (0, -0.2, -1))
    k3 = rh(lh(bt(0.14, -0.16, 30, 12, 36, 20, -4, -18, -16, 0.28, 0, 0, 34, jaw=18), (-0.32, 0.05, -0.22)), (-0.02, 0.38, -0.36), (1, 0.1, 0.4), (-0.20, 0.75, -0.85), (0, -0.7, -0.7))
    k4 = rh(lh(bt(0.09, -0.09, 18, 2, 22, 6, 6, -8, -4, 0.15, 8, 0, 14, jaw=14), (-0.28, 0.12, -0.26)), (0.16, 0.26, -0.40), (1, -0.3, 0.1), (0.0, 0.5, -0.9), (-0.6, -0.3, -0.4))
    a1 = keyed([(0, b), (8, k1), (10, k1b), (13, k2), (16, k3), (20, k3), (27, k4), (38, b)], lag={"RightHand": 0.7})
    # helmet first
    h1 = bt(-0.07, -0.02, -6, 0, -10, 0, 4, -26, 0, 0, 0, 0, 6, jaw=26)
    h2 = bt(0.15, -0.08, 22, 0, 24, 0, 0, 20, 0, 0.28, 0, 0, 28, jaw=6)
    h3 = bt(0.17, -0.11, 28, 0, 32, 0, 0, 26, 0, 0.28, 0, 0, 32, jaw=6)
    for p_, z in ((h1, -0.30), (h2, -0.38), (h3, -0.36)):
        lh(p_, (-0.30, -0.14, z), (-1, -0.8, 0), (0, -0.4, -1))
        rh(p_, (0.34, -0.14, z), (1, -0.8, 0), (0, -0.4, -1), (-0.8, 0, 0))
    a2 = keyed([(0, b), (9, h1), (14, h2), (17, h3), (33, b)])
    hit, eh = mv.flinch(idle, 1.2, -22, 1.0)
    # attention!
    att = Pose(ual("Idle_Loop")).hips(x=0, dz=0.012, pitch=-2).spine(-7, 0, 0).head(-6, 0, 0).jaw(4)
    att.foot("Left", -0.055, 0.0, yaw=22).foot("Right", 0.055, 0.0, yaw=-22)
    att.hand("Left", (-0.055, -0.005, -0.535), (-0.4, -1, 0), (0, 0.03, -1), (1, 0, 0)).fingers("Left", anim.FIST)
    att.hand("Right", (0.150, -0.010, -0.500), (0.6, -1, 0), (0.04, 0.05, -1), (-1, 0, 0))
    fl = Pose(att).head(6, 24, 10)
    fl.hand("Left", (-0.40, 0.01, -0.33), (-1, -0.4, 0), (-0.75, 0.05, -0.6), (0.1, 1, 0), rel="chest").hand("Right", (0.44, 0.02, -0.26), (1, -0.4, 0), (0.8, 0.1, -0.5), (0, 1, 0), rel="chest")
    db, hb = topple(idle, att, 56, 6, 9.0, True, fl)
    w = smoothstep(hb - 1, hb + 4, np.arange(56.0))
    db.rot("Head", np.stack([10 * w, 24 * w, 6 * w], -1))
    df = mv.death_front(idle, 33, 1.08, 1, -12)
    for c in (hit, df):
        c.rot("Jaw", (12, 0, 0))
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "attack": (above_floor(a1), 13), "attack2": (above_floor(a2), 14), "hit": (hit, eh), "death_back": (db,), "death_front": (df,)}


def post_infected_soldier(name, c, sk, d):
    return hands_up(c, sk, base.Skin(d, 1), 0.03)


def swing_infected_soldier(name, c, sk, d):
    n, extra = len(c), None
    if name == "death_back":
        extra = np.stack([-13 * smoothstep(38, 46, np.arange(n)), 0 * np.arange(n), 9 * smoothstep(38, 46, np.arange(n))], -1)
    if name == "death_front":
        extra = np.stack([9 * smoothstep(28, 38, np.arange(n)), 0 * np.arange(n), 0 * np.arange(n)], -1)
    return {"HeadHelmet": loose_hat(c, sk, name in LOOPS, extra=extra), "ChestTag": dangle(c, sk, d, "ChestTag", 0.09, (0, 1, 0), name in LOOPS, lean=0.05, damp=5.0, reach=0.17, most=55.0)}


def set_infected_soldier_b():
    """The same drill with the other arm. Something is missing on his head, and he keeps checking."""
    out = {k: (v[0].mirror(), *v[1:]) for k, v in set_infected_soldier().items()}
    st = Pose(out["idle"][0]).jaw(13)
    f = np.arange(121, dtype=float)
    idle = additive(st, loop_len(ual("Idle_Loop").mirror(), 120), 0.9)
    hd = st.at("Head")

    def r(v, fi, pa, nod=0.0, turn=0.0, tilt=0.0, el=(1, 0.15, -0.25)):
        p = Pose(st).add(Neck=(nod * 0.4, turn * 0.4, tilt * 0.4), Head=(nod * 0.6, turn * 0.6, tilt * 0.6))
        return p.hand("Right", hd + v, el, fi, pa, rel="world").fingers("Right", anim.RELAXED)
    up = r((0.150, 0.130, 0.170), (-0.35, 0.1, 0.95), (-0.95, -0.2, -0.2), 4, 0, -4)
    over = r((0.098, 0.045, 0.262), (-0.90, 0.05, 0.12), (-0.15, 0, -1), 7, 0, -3)
    on = r((0.092, 0.040, 0.226), (-0.92, 0.05, -0.10), (-0.10, 0, -1), 9, 0, -3)
    find = r((0.055, 0.050, 0.262), (-0.95, 0.10, 0.05), (-0.05, 0, -1), 5, 0, -7)
    away = r((0.190, 0.160, 0.215), (-0.50, 0.30, 0.80), (-0.75, -0.3, -0.5), -7, -12, 5)
    look = r((0.105, 0.385, -0.120), (-0.25, 0.10, 0.95), (-0.20, -1.0, 0.10), 9, -16, 8, (1, -0.2, -0.8))
    look2 = r((0.095, 0.375, -0.150), (-0.35, 0.12, 0.92), (-0.10, -1.0, 0.15), 13, -14, -4, (1, -0.2, -0.8))
    pat = keyed([(0, st), (22, st), (36, up), (43, over), (47, on), (51, over), (55, on), (59, over), (65, find), (68, find), (74, away), (84, look), (92, look2), (99, look2), (114, st), (120, st)], lag={"RightHand": 1.0, "Head": 1.5})
    w = smoothstep(18, 28, f) * smoothstep(118, 110, f)
    idle = idle.blend(pat, w, mv.arm("Right") + ["Neck", "Head"])
    idle = mv.keep_feet(sway(sway(idle, "Chest", (2.4, 0, -1.6), 1, 0.1), "Hips", (0, 0, -1.2), 1, 0.6))
    for at, bone, v, wd in ((0.08, "Head", (0, -16, -8), 1.7), (0.14, "LeftLowerArm", (0, 0, -9), 1.3), (0.19, "LeftLowerArm", (0, 0, 11), 1.3), (0.56, "Head", (-8, 6, 0), 1.2), (0.72, "LeftHand", (14, 0, 0), 1.5)):
        idle = mv.jerk(idle, bone, v, at, wd)
    idle.rot("Jaw", np.stack([4 * np.sin(f / 120 * 2 * np.pi * 3), 0 * f, 0 * f], -1))
    idle.q[-1], idle.p[-1] = idle.q[0], idle.p[0]
    out["idle"] = (idle,)
    db = start_from(idle, ual("Death01").mirror().trim(5).speed(1.08), 6)
    db.rot("Jaw", (14, 0, 0))
    out["death_back"] = (db,)
    return out


def post_infected_soldier_b(name, c, sk, d):
    return hands_up(c, sk, base.Skin(d, 1), 0.03)


def swing_infected_soldier_b(name, c, sk, d):
    return {"ChestTag": dangle(c, sk, d, "ChestTag", 0.045, (0, 1, 0), name in LOOPS, lean=0.05, damp=4.0, reach=0.07, most=60.0)}


PAGE = np.array([0.135, 0.031, 0.030])  # middle of the page as seen from the wrist: along the fingers, out of the palm, towards the thumb
READING = anim.finger_pose(per_finger={"Index": (8, 12, 8), "Middle": (48, 70, 38), "Ring": (56, 76, 42), "Little": (62, 78, 44)}, spread=0.4, thumb=(20, 34, 30))


def page_frame(tilt, yaw=0.0, roll=0.0):
    """Axes of the clipboard as columns: along the lines, out of the page, up the page. tilt: 90 = it stands upright, 0 = it lies flat."""
    a, y, r = np.radians([tilt, yaw, roll])
    nn = np.array([0, -np.sin(a), np.cos(a)])
    up = np.array([0, np.cos(a), np.sin(a)])
    x = np.array([1.0, 0, 0])
    x, up = x * np.cos(r) + up * np.sin(r), up * np.cos(r) - x * np.sin(r)
    M = np.array([[np.cos(y), -np.sin(y), 0], [np.sin(y), np.cos(y), 0], [0, 0, 1]])
    return M @ np.stack([x, nn, up], -1)


def hold_page(p, c, tilt, yaw=0.0, roll=0.0, pole=(-0.9, -0.5, -0.7)):
    """Left hand holds the clipboard with the middle of the page at c, a point relative to the head joint."""
    F = page_frame(tilt, yaw, roll)
    c = p.at("Head") + c
    return p.hand("Left", c - F @ PAGE, pole, F[:, 0], F[:, 1], rel="world"), F, c


def set_infected_scientist():
    """Has not looked up from his form since it happened. The board is good for hitting, too."""
    src = ual("Idle_Loop")
    st = Pose(src).hips(dx=-0.01, dz=-0.050, pitch=7, roll=-2, yaw=6).spine(27, 2, 3).head(4, -4, 3).jaw(7)
    st.foot("Left", -0.110, 0.05, yaw=14).foot("Right", 0.105, -0.05, yaw=-22)

    def read(q=None, nod=0.0, turn=0.0, tilt=0.0, c=(-0.005, 0.330, -0.285), a=52, y=0.0, r=3.0):
        p = Pose(q or st).add(Neck=(nod * 0.4, turn * 0.4, tilt * 0.4), Head=(nod * 0.6, turn * 0.6, tilt * 0.6))
        o = Pose(q or st)
        _, F, m = hold_page(o, np.array(c), a, y, r)
        for b in mv.arm("Left"):
            p.c.q[0, I[b]] = o.c.q[0, I[b]]
        return p, F, m

    def write(p, F, m, u, v, off):
        """Right index finger on the page: u to the right of its middle, v up, off in front of it."""
        d = norm(np.array([-0.62, 0.62, -0.42]))
        t = m + F @ np.array([u, off, v])
        return p.hand("Right", t - d * 0.182, (1, -0.35, -0.75), d, (-0.45, 0.05, -0.9), rel="world").fingers("Right", READING)
    base_ = write(*read(), 0.055, -0.05, 0.075)
    f = np.arange(121, dtype=float)
    idle = additive(base_, loop_len(src, 120), 0.7)
    K = [(0, base_)]
    for fr, u, v, off, nod in ((8, -0.055, 0.075, 0.012, 1), (12, -0.055, 0.075, 0.002, 1), (24, 0.060, 0.070, 0.002, 2), (28, 0.070, 0.066, 0.020, 2), (34, -0.060, 0.030, 0.003, 4), (37, -0.050, 0.018, 0.001, 4), (40, -0.022, 0.050, 0.004, 4), (46, 0.020, 0.030, 0.045, 3)):
        K.append((fr, write(*read(None, nod), u, v, off)))
    # looks up at you, thinks about it, writes that down as well
    for fr, nod, turn, tilt in ((54, -30, 3, 0), (59, -33, 4, -8), (76, -33, 5, -9), (80, -30, 4, 7)):
        K.append((fr, write(*read(None, nod, turn, tilt), 0.045, 0.0, 0.080)))
    for fr, u, v, off, nod in ((88, -0.055, -0.020, 0.010, 5), (91, -0.055, -0.022, 0.001, 5), (103, 0.055, -0.030, 0.001, 6), (106, 0.060, -0.030, 0.030, 6)):
        K.append((fr, write(*read(None, nod), u, v, off)))
    K.append((120, base_))
    act = keyed(K, lag={"RightHand": 0.4})
    idle = idle.blend(act, np.ones(121), mv.arm("Right") + mv.arm("Left") + ["Neck", "Head"])
    idle = mv.keep_feet(sway(sway(idle, "Chest", (1.5, 0, 0.8), 2, 0.1), "Hips", (0, 0, 1.0), 1, 0.6))
    for at, bone, v, wd in ((0.30, "Head", (3, 0, 9), 1.5), (0.55, "Head", (0, 9, -8), 1.4), (0.60, "Head", (0, -10, 6), 1.4), (0.80, "RightHand", (10, 0, 0), 1.2), (0.97, "Head", (0, 7, 7), 1.5)):
        idle = mv.jerk(idle, bone, v, at, wd)
    idle.rot("Jaw", np.stack([3 * np.sin(f / 120 * 2 * np.pi * 5), 0 * f, 0 * f], -1))  # reads it out to himself
    idle.q[-1], idle.p[-1] = idle.q[0], idle.p[0]

    def errand(n, stride, air, lift, bounce, bend, swing, low):
        """Small quick steps, the horde plays them three times as fast. He reads on the way."""
        c = mv.raise_hips(loop_len(mv.stride(ual("Jog_Fwd_Loop"), stride, lift, bounce, air=air), n), low)
        c = quiet_hips(c, 0.7, 0.7)
        t = np.arange(len(c)) / n * 2 * np.pi
        P = c.world()[1]
        d = P[:, I["RightFoot"], 1] - P[:, I["LeftFoot"], 1]
        ph = np.angle(np.sum(d[:-1] * np.exp(-1j * t[:-1])))
        beat = np.cos(t + ph)
        tr = Pose(st).spine(bend, 2, 3).head(-bend * 0.18, -4, 3)
        keys = []
        for k in range(9):
            b = beat[int(round(k / 8 * n))]
            u = Pose(tr).add(Spine=(0, 4 * b, 0), Chest=(0, 5 * b, 0), Head=(0, -4 * b, 0))
            u, _, _ = hold_page(u, np.array([-0.005, 0.300 + 0.012 * b, -0.275 + 0.012 * abs(b)]), 56, 0.0, 3 + 4 * b)
            u.hand("Right", (0.17 + 0.02 * b, 0.06 - swing * b, -0.46 + 0.10 * abs(b)), (0.8, -0.8, 0.0), (0.05, 0.45 - 0.7 * b, -0.95 + 0.3 * abs(b)), (-0.9, 0.1, 0.0)).fingers("Right", HOOK)
            keys.append((round(k / 8 * n), u))
        keys[-1] = (n, keys[0][1])
        up = keyed(keys)
        up.q[-1] = up.q[0]
        c = sway(sway(mix(c, up), "Head", (4, 0, 5), 1, 0.1 + ph / 6.28), "Neck", (2, 0, 0), 2, 0.05)
        c.rot("Jaw", np.stack([5 + 3 * np.sin(2 * t), 0 * t, 0 * t], -1))
        c.q[-1], c.p[-1] = c.q[0], c.p[0]
        return above_floor(c)
    walk = errand(48, 0.38, 0.85, 0.80, 0.40, 31, 0.13, 0.030)
    run = errand(18, 0.47, 0.95, 0.95, 0.45, 37, 0.17, 0.028)
    b = Pose(idle)
    L, R = b.at("LeftToes"), b.at("RightToes")

    def bt(dy, dz, pitch, yaw, bend, turn, lean, nod, ht, sl=0.0, hl=0, sr=0.0, hr=0, lz=0.0, rz=0.0, jaw=12):
        p = Pose(idle).hips(dy=dy, dz=dz, pitch=pitch, yaw=yaw).spine(bend, turn, lean).head(nod, ht, 3).jaw(jaw)
        return p.foot("Left", L[0], L[1] + sl, z=lz, heel=hl, yaw=14).foot("Right", R[0], R[1] + sr, z=rz, heel=hr, yaw=-22)
    lh = lambda p, v, el, fi, pa: p.hand("Left", v, el, fi, pa, rel="chest")
    rh = lambda p, v, el=(1, -0.4, -0.3), fi=(0, 0.6, -0.8): p.hand("Right", v, el, fi, (-0.6, -0.3, -0.6), rel="chest").fingers("Right", HOOK)
    # edge first, like chopping kindling
    k1 = rh(lh(bt(-0.05, -0.02, 0, 20, 4, 24, -8, -14, -22, jaw=20), (-0.27, -0.06, 0.36), (-1, 0.1, 0.4), (0.10, -0.45, 0.90), (0.95, 0.30, 0.10)), (0.26, 0.30, -0.10))
    k1b = rh(lh(bt(-0.05, 0.0, -4, 22, -4, 22, -6, -16, -20, 0, 6, 0.10, 0, 0, 0.05, jaw=28), (-0.17, -0.04, 0.47), (-1, 0.3, 0.4), (0.05, -0.65, 0.75), (0.98, 0.10, 0.10)), (0.27, 0.32, -0.04))
    k2 = rh(lh(bt(0.12, -0.09, 18, -4, 26, -10, 2, -22, 10, 0, 24, 0.27, 0, jaw=30), (-0.03, 0.50, 0.08), (-1, 0.0, 0.3), (0.10, 1, 0.10), (1, -0.05, 0.05)), (0.30, 0.12, -0.20))
    k3 = rh(lh(bt(0.14, -0.15, 28, -10, 40, -18, 4, -26, 14, 0, 34, 0.28, 0, jaw=18), (0.02, 0.40, -0.32), (-1, 0.1, 0.4), (0.15, 0.85, -0.70), (1, -0.05, -0.05)), (0.32, 0.02, -0.26))
    k4 = rh(lh(bt(0.08, -0.08, 16, 0, 32, -6, 2, -4, 4, 0, 14, 0.15, 8, jaw=10), (-0.16, 0.36, -0.26), (-1, -0.3, -0.2), (0.75, 0.70, -0.30), (0.45, -0.75, 0.45)), (0.28, 0.10, -0.30))
    a1 = keyed([(0, b), (8, k1), (10, k1b), (13, k2), (16, k3), (20, k3), (28, k4), (38, b)], lag={"LeftHand": 0.6})
    # flat side, backhand
    s1 = rh(lh(bt(-0.03, -0.03, 2, -26, 14, -30, 4, -8, 26, jaw=16), (0.16, 0.24, 0.10), (-0.8, 0.5, -0.4), (0.85, -0.35, 0.25), (0.35, 0.90, 0.10)), (0.30, 0.02, -0.26))
    s2 = rh(lh(bt(0.09, -0.07, 10, 2, 20, 4, -2, -14, 0, 0.22, 0, 0, 20, jaw=28), (-0.12, 0.50, 0.06), (-1, 0.2, 0.1), (0.30, 1.0, 0.05), (-1.0, 0.30, 0.0)), (0.30, -0.04, -0.30))
    s3 = rh(lh(bt(0.10, -0.08, 12, 24, 18, 28, -4, -10, -14, 0.24, 0, 0, 24, jaw=20), (-0.50, 0.26, 0.04), (-1, -0.4, -0.2), (-0.80, 0.60, 0.05), (-0.60, -0.80, 0.0)), (0.32, -0.02, -0.30))
    a2 = keyed([(0, b), (9, s1), (13, s2), (16, s3), (20, s3), (33, b)], lag={"LeftHand": 0.5})
    hit, eh = mv.flinch(idle, 1.0, 18, 1.0)
    # on his face: what is on his back wants to be on top. The last thing he does is look at the form
    db = mv.death_front(idle, 41, 1.05, -1, 9, loose=True)
    df = mv.death_front(idle, 44, 1.10, 1, -10, loose=True)
    for c in (hit, db, df):
        c.rot("Jaw", (6, 0, 0))
    return {"idle": (idle,), "walk": (walk,), "run": (run,), "attack": (above_floor(a1), 13), "attack2": (above_floor(a2), 13), "hit": (hit, eh), "death_back": (db,), "death_front": (df,)}


def post_infected_scientist(name, c, sk, d):
    return hands_up(c, sk, base.Skin(d, 1), 0.03)


def swing_infected_scientist(name, c, sk, d):
    r = {b: dangle(c, sk, d, b, 0.22, (0, -1, 0), name in LOOPS, lean=0.02, damp=3.5, reach=0.44, most=80.0) for b in ("CoatLeft", "CoatRight")}
    if name.startswith("death"):  # once he lies there it lies on his legs
        Q, _ = c.world(sk)
        up = (mat_from_q(Q[:, I["Hips"]]) @ CR[I["Hips"]].T)[:, 2, 2]
        w = smoothstep(0.70, 0.25, up)
        for b in r:
            k = I[b.replace("Coat", "") + "UpperLeg"]
            leg = q_from_mat(mat_from_q(Q[:, k]) @ CR[k].T @ mat_from_q(mv.rv([11, 0, 0])))
            r[b] = mat_from_q(anim.q_slerp(q_from_mat(r[b]), leg, w))
    return r


from plastic_anim import made_plastic_soldier_bazooka, made_plastic_soldier_rifle  # noqa

for _k, _v in list(globals().items()):  # the builder looks its functions up over there
    if _k.startswith(("set_", "post_", "after_", "tracks_", "swing_", "made_")):
        setattr(base, _k, _v)


def muzzle(cid, part=None):
    """Writes into the json where the muzzle is: in the Weapon bone and, for aim and shoot, in the model (Godot axes, metres)."""
    from lib.common import mat_from_q
    clips, meta, sk, d = base.fitted(cid)
    _, par, o, Rw = bone_of(d, "Weapon")
    o, Rw = np.asarray(o, float), np.asarray(Rw, float)
    A = d["atlas"]
    parts = [part] if part else [n for n, b in d["extra"]["rigid"].items() if b == "Weapon"]
    v = np.unique(A.lv[A.tris()][np.isin(A.pid, [d["names"].index(n) for n in parts])])
    q = (A.co[v] - o) @ Rw
    y = q[:, 1].max()
    e = q[q[:, 1] > y - 0.012]
    m = np.array([0.5 * (e[:, 0].min() + e[:, 0].max()), y, 0.5 * (e[:, 2].min() + e[:, 2].max())])
    way = np.array([0, 1.0, 0])
    if "tip" in d["extra"]:  # the foremost point is a bayonet
        m, way = np.asarray(d["extra"]["tip"], float), np.asarray(d["extra"]["tip_dir"], float)
    gd = lambda p: [round(float(x), 4) for x in (p[0], p[2], -p[1])]
    k = I[par]
    out = {"bone": "Weapon", "in_bone": gd(m)}
    for nm in ("aim", "shoot") + (("throw",) if "tip" in d["extra"] else ()):
        if nm in clips:
            Q, P = clips[nm].world(sk)
            f = int(round(meta[nm].get("event_s", 0) * 30))
            R_ = mat_from_q(Q[f, k]) @ CR[k].T
            out[nm] = gd(P[f, k] + R_ @ (o + Rw @ m - np.asarray(d["J"][par], float)))
            out[nm + "_dir"] = gd(R_ @ Rw @ way)
    if "throw" in out:  # the game takes the last of throw and shoot: what he fires while leaning back is what counts
        out["flat"], out["flat_dir"] = out["shoot"], out["shoot_dir"]
        out["shoot"], out["shoot_dir"] = out["throw"], out["throw_dir"]
    p = OUT_CROWD / (cid + ".json")
    js = json.load(open(p))
    js["muzzle"] = out
    json.dump(js, open(p, "w"), indent=1)
    print("  muzzle", out)


def room(cid):
    """Room every clip needs, in Godot's axes, into the json."""
    from plastic_anim import Figure
    clips, _, sk, d = base.fitted(cid)
    fig = Figure(sk, d)
    p = OUT_CROWD / (cid + ".json")
    js = json.load(open(p))
    al = []
    for k, c in clips.items():
        V = fig.points(c)
        a, b = V.min((0, 1)), V.max((0, 1))
        a, b = [[round(float(x), 3) for x in v] for v in ((a[0], a[2], -b[1]), (b[0], b[2], -a[1]))]
        js["clips"][k]["box"] = [a, b]
        al.append((a, b))
    js["box"] = [np.min([a for a, _ in al], 0).tolist(), np.max([b for _, b in al], 0).tolist()]
    json.dump(js, open(p, "w"), indent=1)
    print("  box", js["box"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--strip" in a:
        a.remove("--strip")
        from lib.preview import strip
        for i in a:
            clips, meta, sk, d = base.fitted(i)
            strip([(k, v) for k, v in clips.items()], str(WORK / ("strip_%s.png" % i)), frames=12, size=100, sk=sk, views=("side", "front"), scale=100 / (2.15 * sk.leg / CANON.leg))
            print(i, meta)
    else:
        for i in a:
            base.build(i)
            if "Weapon" in [b[0] for b in crowd.load(i)["extra"].get("bones", ())]:
                muzzle(i)
            if "made_" + i in globals():
                room(i)
