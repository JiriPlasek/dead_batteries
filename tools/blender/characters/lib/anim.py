"""Motion clips on the shared skeleton: loading, retargeting, editing, IK. Pure numpy/scipy.

A Clip holds local rotations q (frames, bones, 4) and the hips position p (frames, 3) for the
canonical body, 30 fps, build space (X right, Y front, Z up). Rotations never depend on body size.
"""
import json
import pathlib

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation

from . import skel
from .common import (DL, WORK, frame, mat_from_q, norm, q_between, q_continuous, q_exp, q_from_mat, q_inv, q_log, q_mul,
                     q_norm, q_rot, q_slerp, smoothstep)

FPS = 30.0
N = skel.HERO_NAMES
I = skel.HERO_IDX
PAR = skel.HERO_PARENT
NB = len(N)

_c = json.load(open(pathlib.Path(__file__).resolve().parents[1] / "data" / "canon.json"))
CR = np.stack([np.array(_c["R"][n]) for n in N])
CJ = np.stack([np.array(_c["J"][n]) for n in N])
CT = {k: np.array(v) for k, v in _c["T"].items()}
CQ = q_from_mat(CR)
REST_Q = np.stack([q_from_mat(CR[i]) if PAR[i] < 0 else q_from_mat(CR[PAR[i]].T @ CR[i]) for i in range(NB)])


class Skeleton:
    """Joint offsets of one body (rest rotations are shared by all of them)."""

    def __init__(self, J=None, sole=None):
        J = CJ if J is None else np.stack([np.asarray(J[n], float) for n in N])
        self.J = J
        self.off = np.stack([J[i] if PAR[i] < 0 else CR[PAR[i]].T @ (J[i] - J[PAR[i]]) for i in range(NB)])
        # sole points in foot / toe space
        self.sole = {}
        for s in ("Left", "Right"):
            f, t = I[s + "Foot"], I[s + "Toes"]
            if sole and s in sole:
                heel, ball, tip = sole[s]
            else:
                d = CR[t][:, 1]
                heel = np.array([J[f][0], J[f][1], 0]) - d * 0.055
                ball = np.array([J[t][0], J[t][1], 0.0])
                tip = np.array([J[t][0], J[t][1], 0]) + d * 0.075
                heel[2] = ball[2] = tip[2] = 0
            self.sole[s] = (CR[f].T @ (heel - J[f]), CR[f].T @ (ball - J[f]), CR[t].T @ (tip - J[t]))
        self.leg = np.linalg.norm(J[I["LeftLowerLeg"]] - J[I["LeftUpperLeg"]]) + np.linalg.norm(J[I["LeftFoot"]] - J[I["LeftLowerLeg"]])
        self.hip_h = J[I["LeftUpperLeg"]][2]

    def fk(self, q, p):
        """World rotations (as quaternions) and joint positions."""
        f = len(q)
        Q = np.empty((f, NB, 4))
        P = np.empty((f, NB, 3))
        for i in range(NB):
            a = PAR[i]
            if a < 0:
                Q[:, i] = q[:, i]
                P[:, i] = 0
            else:
                Q[:, i] = q_mul(Q[:, a], q[:, i])
                P[:, i] = P[:, a] + q_rot(Q[:, a], np.broadcast_to(self.off[i], (f, 3)))
            if N[i] == "Hips":
                P[:, i] = p
        return Q, P

    def sole_world(self, Q, P, s):
        f, t = I[s + "Foot"], I[s + "Toes"]
        h, b, k = self.sole[s]
        n = len(Q)
        return np.stack([P[:, f] + q_rot(Q[:, f], np.broadcast_to(h, (n, 3))),
                         P[:, f] + q_rot(Q[:, f], np.broadcast_to(b, (n, 3))),
                         P[:, t] + q_rot(Q[:, t], np.broadcast_to(k, (n, 3)))], 1)


CANON = Skeleton()


class Clip:
    def __init__(self, q, p, name=""):
        self.q, self.p, self.name = np.array(q, float), np.array(p, float), name

    def __len__(self):
        return len(self.q)

    def copy(self, name=None):
        return Clip(self.q.copy(), self.p.copy(), name or self.name)

    def world(self, sk=CANON):
        return sk.fk(self.q, self.p)

    # ---- time
    def at(self, t):
        """Sample at fractional frames."""
        t = np.clip(np.asarray(t, float), 0, len(self) - 1)
        a = np.minimum(t.astype(int), len(self) - 1)
        b = np.minimum(a + 1, len(self) - 1)
        u = t - a
        return Clip(q_slerp(self.q[a], self.q[b], np.broadcast_to(u[:, None], (len(t), NB))),
                    self.p[a] + (self.p[b] - self.p[a]) * u[:, None], self.name)

    def trim(self, a, b=None):
        b = len(self) if b is None else b
        return Clip(self.q[a:b], self.p[a:b], self.name)

    def resample(self, n):
        return self.at(np.linspace(0, len(self) - 1, int(n)))

    def speed(self, k):
        return self.resample(max(2, round((len(self) - 1) / k) + 1))

    def warp(self, src, dst):
        """Time warp: source frame src[i] plays at output frame dst[i]."""
        t = np.arange(int(round(dst[-1])) + 1)
        from scipy.interpolate import PchipInterpolator
        return self.at(PchipInterpolator(np.asarray(dst, float), np.asarray(src, float))(t))

    def reverse(self):
        return Clip(self.q[::-1], self.p[::-1], self.name)

    def concat(self, other, blend=0):
        """Other follows this one, cross-faded over `blend` frames."""
        if blend <= 0:
            return Clip(np.concatenate([self.q, other.q]), np.concatenate([self.p, other.p]), self.name)
        u = smoothstep(0, 1, (np.arange(blend) + 1) / (blend + 1))
        qa, qb = self.q[-blend:], other.q[:blend]
        q = q_slerp(qa, qb, np.broadcast_to(u[:, None], (blend, NB)))
        p = self.p[-blend:] * (1 - u[:, None]) + other.p[:blend] * u[:, None]
        return Clip(np.concatenate([self.q[:-blend], q, other.q[blend:]]), np.concatenate([self.p[:-blend], p, other.p[blend:]]), self.name)

    def loop(self, blend):
        """Seamless loop: the last `blend` frames melt into the frames before the start. Clip shortens by `blend`.
        The result's last frame equals its first one, so it can be played as a closed loop."""
        n = len(self) - blend
        c = self.trim(blend, blend + n)
        u = smoothstep(0, 1, (np.arange(blend) + 1) / blend)
        c.q[-blend:] = q_slerp(c.q[-blend:], self.q[:blend], np.broadcast_to(u[:, None], (blend, NB)))
        c.p[-blend:] = c.p[-blend:] * (1 - u[:, None]) + self.p[:blend] * u[:, None]
        return Clip(np.concatenate([c.q[-1:], c.q]), np.concatenate([c.p[-1:], c.p]), self.name)

    def close(self, k=4):
        """Spreads the small gap between last and first frame over k frames at both ends."""
        c = self.copy()
        n = len(c)
        d = q_log(q_mul(q_inv(c.q[-1]), c.q[0]))
        dp = c.p[0] - c.p[-1]
        w = np.zeros(n)
        for i in range(k):
            w[n - 1 - i] = 0.5 * (1 - i / k)
            w[i] = -0.5 * (1 - i / k)
        w = w[:, None, None]
        c.q = q_mul(c.q, q_exp(d[None] * w))
        c.p = c.p + dp[None] * w[:, 0]
        c.q[-1], c.p[-1] = c.q[0], c.p[0]
        return c

    def shift(self, k):
        """Rotate the start of a closed loop by k frames."""
        q, p = self.q[:-1], self.p[:-1]
        q, p = np.roll(q, -k, 0), np.roll(p, -k, 0)
        return Clip(np.concatenate([q, q[:1]]), np.concatenate([p, p[:1]]), self.name)

    # ---- space
    def mirror(self):
        q = np.empty_like(self.q)
        for i, n in enumerate(N):
            m = n
            if n.startswith("Left"):
                m = "Right" + n[4:]
            elif n.startswith("Right"):
                m = "Left" + n[5:]
            q[:, I[m]] = self.q[:, i] * [1, -1, -1, 1]
        return Clip(q, self.p * [-1, 1, 1], self.name)

    def heading(self, deg):
        """Turns the whole clip about the vertical axis."""
        c = self.copy()
        a = q_exp(np.array([0, 0, np.radians(deg)]))
        h = I["Hips"]
        Q = q_mul(np.broadcast_to(CQ[0], c.q[:, h].shape), c.q[:, h])
        c.q[:, h] = q_mul(q_inv(CQ[0]), q_mul(a, Q))
        c.p = q_rot(a, c.p)
        return c

    def in_place(self, keep_sway=True, drift=None):
        """Removes horizontal travel, keeping the sway around it."""
        c = self.copy()
        t = np.arange(len(c))
        if drift is None:
            for k in (0, 1):
                fit = np.polyfit(t, c.p[:, k], 1)
                c.p[:, k] -= np.polyval(fit, t) if keep_sway else c.p[:, k]
        return c

    def center(self):
        c = self.copy()
        c.p[:, :2] -= c.p[:, :2].mean(0)
        return c

    # ---- layering
    def rot(self, bone, rv, w=1.0, space="local"):
        """Adds a rotation (degrees, axis-angle vector; (3,) or (frames,3)).
        local: about the bone's own axes; world: about world axes; parent: about the parent's axes."""
        i = I[bone]
        rv = np.radians(np.asarray(rv, float))
        w = np.asarray(w, float)
        rv = rv * (w[:, None] if w.ndim else w)
        d = q_exp(np.broadcast_to(rv, (len(self), 3)))
        if space == "local":
            self.q[:, i] = q_mul(self.q[:, i], d)
        elif space == "parent":
            self.q[:, i] = q_mul(d, self.q[:, i])
        else:
            Q, _ = self.world()
            P = Q[:, PAR[i]]
            self.q[:, i] = q_mul(q_mul(q_inv(P), q_mul(d, P)), self.q[:, i])
        return self

    def blend(self, other, w, bones=None):
        """Mix towards another clip of the same length. w: number or per-frame array."""
        c = self.copy()
        w = np.broadcast_to(np.asarray(w, float), (len(self),)) if np.ndim(w) == 0 else np.asarray(w, float)
        idx = list(range(NB)) if bones is None else [I[b] for b in bones]
        c.q[:, idx] = q_slerp(self.q[:, idx], other.q[:, idx], np.broadcast_to(w[:, None], (len(self), len(idx))))
        if bones is None or "Hips" in bones:
            c.p = self.p * (1 - w[:, None]) + other.p * w[:, None]
        return c

    def smooth(self, s, bones=None):
        c = self.copy()
        idx = list(range(NB)) if bones is None else [I[b] for b in bones]
        qq = q_continuous(c.q[:, idx])
        c.q[:, idx] = q_norm(gaussian_filter1d(qq, s, axis=0, mode="nearest"))
        if bones is None:
            c.p = gaussian_filter1d(c.p, s, axis=0, mode="nearest")
        return c

    # ---- IK, in the canonical body
    def set_world_rot(self, bone, Q):
        """Gives a bone a world rotation (f,4) without moving its parent."""
        W, _ = self.world()
        i = I[bone]
        self.q[:, i] = q_mul(q_inv(W[:, PAR[i]]), np.broadcast_to(Q, W[:, i].shape))
        return self

    def ik(self, limb, target, pole=None, end_rot=None, w=1.0, sk=CANON):
        self.q = ik_limb(sk, self.q, self.p, limb, target, pole, end_rot, w)
        return self


LIMB = {}
for _s in ("Left", "Right"):
    LIMB[_s + "Arm"] = (_s + "UpperArm", _s + "LowerArm", _s + "Hand")
    LIMB[_s + "Leg"] = (_s + "UpperLeg", _s + "LowerLeg", _s + "Foot")


def _hinge(limb):
    """Normal of the bend plane of a limb in the axes of its upper bone: what is left to go by when the limb is straight."""
    a, b, c = (I[x] for x in LIMB[limb])
    n = CR[a].T @ np.cross(CJ[b] - CJ[a], CJ[c] - CJ[b])
    k = 0 if limb.endswith("Leg") else 2
    return np.eye(3)[k] * np.sign(n[k])


def bend_way(Q, P, limb, u=None):
    """Where the elbow or knee points (square to the line u from the root to the end of the limb), the hinge axis, and how far to trust
    the points themselves: a limb that is almost straight has no bend plane of its own, there the hinge of the bone counts."""
    a, b, c = (I[x] for x in LIMB[limb])
    A, B, C = P[:, a], P[:, b], P[:, c]
    u = norm(C - A) if u is None else u
    hinge = q_rot(Q[:, a], np.broadcast_to(_hinge(limb), (len(Q), 3)))
    bend = np.degrees(np.arccos(np.clip(np.sum(norm(B - A) * norm(C - B), -1), -1, 1)))
    kb = smoothstep(4.0, 14.0, bend)[:, None]
    v = norm(B - A - np.sum((B - A) * u, -1, keepdims=True) * u) * kb + norm(np.cross(u, hinge)) * (1 - kb)
    return norm(v), hinge, kb


def ik_limb(sk, q, p, limb, target, pole=None, end_rot=None, w=1.0, stretch=0.998):
    """Two-bone IK. target (f,3) for wrist or ankle, pole: direction (world) in which elbow or knee points
    (default: keep the current one). end_rot: world rotation of the hand or foot (default: keep)."""
    a, b, c = (I[x] for x in LIMB[limb])
    Q, P = sk.fk(q, p)
    f = len(q)
    q_in, q = q, q.copy()
    T = np.broadcast_to(np.asarray(target, float), (f, 3))
    w = np.broadcast_to(np.asarray(w, float), (f,))
    A, B, C = P[:, a], P[:, b], P[:, c]
    T = C + (T - C) * w[:, None]
    l1, l2 = np.linalg.norm(B - A, axis=-1), np.linalg.norm(C - B, axis=-1)
    d = T - A
    L = np.linalg.norm(d, axis=-1)
    Lc = np.clip(L, abs(l1 - l2) * 1.02 + 1e-4, (l1 + l2) * stretch)
    u = norm(d)
    # the way the joint points now, carried along with the line: seen from the new line the old knee of a leg that is almost straight may
    # lie on the wrong side, and the whole leg would turn round
    way, hinge, kb = bend_way(Q, P, limb)
    way = q_rot(q_between(C - A, d), way)
    if pole is None:
        v = way
    else:
        v = np.broadcast_to(np.asarray(pole, float), (f, 3))
        v = norm(v) * w[:, None] + way * (1 - w[:, None])
    v = v - np.sum(v * u, -1, keepdims=True) * u
    v = norm(v)
    ca = np.clip((l1 ** 2 + Lc ** 2 - l2 ** 2) / (2 * l1 * Lc), -1, 1)
    sa = np.sqrt(1 - ca ** 2)
    B2 = A + (u * ca[:, None] + v * sa[:, None]) * l1[:, None]
    C2 = A + u * Lc[:, None]
    # turn each bone by the smallest rotation, then line the hinge up with the new bend plane
    r1 = q_between(B - A, B2 - A)
    QA = q_mul(r1, Q[:, a])
    n_old = norm(np.cross(B - A, C - B)) * kb + hinge * (1 - kb)
    n_new = np.cross(v, u)
    n_rot = q_rot(r1, n_old)
    ax = norm(B2 - A)
    n0 = n_rot - np.sum(n_rot * ax, -1, keepdims=True) * ax
    n1 = n_new - np.sum(n_new * ax, -1, keepdims=True) * ax
    ok = (np.linalg.norm(n_old, axis=-1) > 1e-4) & (np.linalg.norm(n1, axis=-1) > 1e-5)
    ang = np.where(ok, np.arctan2(np.sum(np.cross(norm(n0), norm(n1)) * ax, -1), np.sum(norm(n0) * norm(n1), -1)), 0.0)
    QA = q_mul(q_exp(ax * ang[:, None]), QA)
    q[:, a] = q_mul(q_inv(Q[:, PAR[a]]), QA)
    QB = q_mul(QA, q[:, b])
    dirb = q_rot(QB, np.broadcast_to(sk.off[c], (f, 3)))
    QB = q_mul(q_between(dirb, C2 - B2), QB)
    q[:, b] = q_mul(q_inv(QA), QB)
    E = Q[:, c] if end_rot is None else q_slerp(Q[:, c], np.broadcast_to(end_rot, (f, 4)), w)
    q[:, c] = q_mul(q_inv(QB), E)
    q[w <= 0] = q_in[w <= 0]
    return q


def spread_twist(clip, k=0.55):
    """Moves part of the wrist's twist into the forearm so skin does not candy-wrap at the wrist."""
    c = clip.copy()
    for s in ("Left", "Right"):
        h, l = I[s + "Hand"], I[s + "LowerArm"]
        rel = q_mul(c.q[:, h], q_inv(REST_Q[h]))
        tw = q_continuous(rel)
        a = 2 * np.unwrap(np.arctan2(tw[:, 1], tw[:, 3]), period=np.pi)
        a = (a + np.pi) % (2 * np.pi) - np.pi if np.abs(a).max() > 2 * np.pi else a
        d = q_exp(np.stack([0 * a, a * k, 0 * a], -1))
        c.q[:, l] = q_mul(c.q[:, l], d)
        c.q[:, h] = q_mul(q_inv(d), c.q[:, h])
    return c


# ---------------------------------------------------------------- sources
def _ual_map(style):
    m = {}
    if style == 1:
        m = {"Hips": "DEF-hips", "Spine": "DEF-spine.001", "Chest": "DEF-spine.002", "UpperChest": "DEF-spine.003", "Neck": "DEF-neck",
             "Head": "DEF-head"}
        for s, x in (("Left", ".L"), ("Right", ".R")):
            m.update({s + "Shoulder": "DEF-shoulder" + x, s + "UpperArm": "DEF-upper_arm" + x, s + "LowerArm": "DEF-forearm" + x,
                      s + "Hand": "DEF-hand" + x, s + "UpperLeg": "DEF-thigh" + x, s + "LowerLeg": "DEF-shin" + x, s + "Foot": "DEF-foot" + x,
                      s + "Toes": "DEF-toe" + x, s + "ThumbMetacarpal": "DEF-thumb.01" + x, s + "ThumbProximal": "DEF-thumb.02" + x,
                      s + "ThumbDistal": "DEF-thumb.03" + x})
            for f, g in zip(skel.FINGERS, ("index", "middle", "ring", "pinky")):
                for k, j in zip(("Proximal", "Intermediate", "Distal"), ("01", "02", "03")):
                    m[s + f + k] = "DEF-f_%s.%s%s" % (g, j, x)
    else:
        m = {"Hips": "pelvis", "Spine": "spine_01", "Chest": "spine_02", "UpperChest": "spine_03", "Neck": "neck_01", "Head": "Head"}
        for s, x in (("Left", "_l"), ("Right", "_r")):
            m.update({s + "Shoulder": "clavicle" + x, s + "UpperArm": "upperarm" + x, s + "LowerArm": "lowerarm" + x, s + "Hand": "hand" + x,
                      s + "UpperLeg": "thigh" + x, s + "LowerLeg": "calf" + x, s + "Foot": "foot" + x, s + "Toes": "ball" + x,
                      s + "ThumbMetacarpal": "thumb_01" + x, s + "ThumbProximal": "thumb_02" + x, s + "ThumbDistal": "thumb_03" + x})
            for f, g in zip(skel.FINGERS, ("index", "middle", "ring", "pinky")):
                for k, j in zip(("Proximal", "Intermediate", "Distal"), ("01", "02", "03")):
                    m[s + f + k] = "%s_%s%s" % (g, j, x)
    return m


def _flat_hand():
    """Reference for straight fingers, palm flat: each finger bone relative to the hand frame."""
    out = {}
    for s, sg in (("Left", 1.0), ("Right", -1.0)):
        H = CR[I[s + "Hand"]]
        for f, splay in zip(skel.FINGERS, (7.0, 0.0, -6.0, -13.0)):
            a = np.radians(splay) * sg
            # finger directions in the hand frame: along Y, spread in the palm plane (X)
            y = np.array([-np.sin(a) * sg * sg, np.cos(a), 0.0]) if s == "Left" else np.array([-np.sin(a), np.cos(a), 0.0])
            for k in ("Proximal", "Intermediate", "Distal"):
                out[s + f + k] = q_from_mat(frame(y, np.array([1.0, 0, 0])))
        for k in ("ThumbMetacarpal", "ThumbProximal", "ThumbDistal"):
            out[s + k] = q_from_mat(H.T @ CR[I[s + k]])
    return out


FLAT = _flat_hand()


def retarget(names, W, ref, m, fps_name="", hips_hint=None):
    """W (f,n,4,4) and ref (n,4,4) in build space, any scale; m: hero bone -> source bone."""
    f = len(W)
    ix = {k: names.index(v) for k, v in m.items() if v in names}
    pos, rpos = W[..., :3, 3], ref[..., :3, 3]
    rot = W[..., :3, :3] / np.linalg.norm(W[..., :3, :3], axis=-2, keepdims=True)
    rr = ref[..., :3, :3] / np.linalg.norm(ref[..., :3, :3], axis=-2, keepdims=True)
    G = np.empty((f, NB, 3, 3))
    have = np.zeros(NB, bool)
    for i, n in enumerate(N):
        if n not in ix:
            continue
        s = ix[n]
        d = np.einsum("fij,kj->fik", rot[:, s], rr[s])  # world rotation away from the reference pose
        side = "Left" if n.startswith("Left") else "Right" if n.startswith("Right") else ""
        b = n[len(side):]
        if b in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg"):
            child = {"UpperArm": "LowerArm", "LowerArm": "Hand", "Hand": "MiddleProximal", "UpperLeg": "LowerLeg", "LowerLeg": "Foot"}[b]
            if side + child in ix:
                y = rpos[ix[side + child]] - rpos[s]
            else:
                y = rpos[s] - rpos[ix[side + "LowerArm"]]
            x = np.array([1.0, 0, 0]) if "Leg" in b else np.array([0, -1.0, 0]) * (1 if side == "Left" else -1)
            A = frame(y, x)
        elif side and (b.startswith(tuple(skel.FINGERS)) or b.startswith("Thumb")):
            H = frame(rpos[ix[side + "MiddleProximal"]] - rpos[ix[side + "Hand"]], np.array([0, -1.0, 0]) * (1 if side == "Left" else -1))
            A = H @ mat_from_q(FLAT[n])
        else:
            A = CR[i]
        G[:, i] = np.einsum("fij,jk->fik", d, A)
        have[i] = True
    Q = np.empty((f, NB, 4))
    q = np.empty((f, NB, 4))
    for i in range(NB):
        a = PAR[i]
        if have[i]:
            Q[:, i] = q_from_mat(G[:, i])
            q[:, i] = Q[:, i] if a < 0 else q_mul(q_inv(Q[:, a]), Q[:, i])
        else:
            q[:, i] = REST_Q[i]
            Q[:, i] = q[:, i] if a < 0 else q_mul(Q[:, a], q[:, i])
    # hips: put the middle of the hip joints where the source has it, scaled by leg length
    L, R = ix["LeftUpperLeg"], ix["RightUpperLeg"]
    sleg = np.linalg.norm(rpos[ix["LeftLowerLeg"]] - rpos[L]) + np.linalg.norm(rpos[ix["LeftFoot"]] - rpos[ix["LeftLowerLeg"]])
    k = CANON.leg / sleg
    mid = 0.5 * (pos[:, L] + pos[:, R]) * k
    offm = 0.5 * (CANON.off[I["LeftUpperLeg"]] + CANON.off[I["RightUpperLeg"]])
    p = mid - q_rot(Q[:, I["Hips"]], np.broadcast_to(offm, (f, 3)))
    # height: reference standing pose of the source maps to our standing pose
    rmid = 0.5 * (rpos[L] + rpos[R])[2] * k
    p[:, 2] += CANON.hip_h - rmid if hips_hint is None else hips_hint
    return Clip(np.stack([q_continuous(q[:, i]) for i in range(NB)], 1), p)


def ground(clip, contact=0.02):
    """Shifts the clip vertically so that its lowest sole point over time sits on the floor."""
    Q, P = clip.world()
    z = np.minimum(CANON.sole_world(Q, P, "Left")[..., 2].min(1), CANON.sole_world(Q, P, "Right")[..., 2].min(1))
    clip.p[:, 2] -= np.percentile(z, 5)
    return clip


_cache = {}


def ual(name):
    """Clip from Quaternius' Universal Animation Library 1 or 2."""
    from . import glb
    if "ual1" not in _cache:
        names, par, rest, clips = glb.sample_clips(DL / "ual1/glTF/AnimationLibrary_Godot_Standard.gltf", FPS)
        C = np.array([[-1.0, 0, 0, 0], [0, 0, 1.0, 0], [0, 1.0, 0, 0], [0, 0, 0, 1.0]])
        ref = clips["A_TPose"][0]
        _cache["ual1"] = (names, np.einsum("ij,njk->nik", C, ref), {k: np.einsum("ij,fnjk->fnik", C, v) for k, v in clips.items()})
        z = np.load(WORK / "ual2_raw.npz")
        cl = {k.split("|")[-1]: z[k] for k in z.files if k.startswith("clip:")}
        _cache["ual2"] = ([str(x) for x in z["names"]], cl["A_TPose"][0], cl)
    for lib, st in (("ual1", 1), ("ual2", 2)):
        names, ref, clips = _cache[lib]
        if name in clips:
            c = retarget(names, clips[name], ref, _ual_map(st))
            c.name = name
            return c
    raise KeyError(name)


def ual_names():
    ual("Idle_Loop")
    return list(_cache["ual1"][2]) + list(_cache["ual2"][2])


CMU_MAP = {"Hips": "Hips", "Spine": "LowerBack", "Chest": "Spine", "UpperChest": "Spine1", "Neck": "Neck", "Head": "Head"}
for _s in ("Left", "Right"):
    CMU_MAP.update({_s + "Shoulder": _s + "Shoulder", _s + "UpperArm": _s + "Arm", _s + "LowerArm": _s + "ForeArm", _s + "Hand": _s + "Hand",
                    _s + "UpperLeg": _s + "UpLeg", _s + "LowerLeg": _s + "Leg", _s + "Foot": _s + "Foot", _s + "Toes": _s + "ToeBase"})


def read_bvh(path):
    names, par, off, chans = [], [], [], []
    stack, cur = [], None
    lines = iter(open(path, errors="replace"))
    for line in lines:
        w = line.split()
        if not w:
            continue
        if w[0] in ("ROOT", "JOINT"):
            names.append(w[1])
            par.append(stack[-1] if stack else -1)
            off.append([0, 0, 0])
            chans.append([])
            cur = len(names) - 1
        elif w[0] == "End":
            names.append(names[cur] + "_end")
            par.append(stack[-1])
            off.append([0, 0, 0])
            chans.append([])
            cur = len(names) - 1
        elif w[0] == "{":
            stack.append(cur)
        elif w[0] == "}":
            stack.pop()
        elif w[0] == "OFFSET":
            off[cur] = [float(x) for x in w[1:4]]
        elif w[0] == "CHANNELS":
            chans[cur] = w[2:]
        elif w[0] == "Frames:":
            nf = int(w[1])
        elif w[0] == "Frame":
            dt = float(w[2])
            break
    data = np.array([[float(x) for x in l.split()] for l in lines if l.strip()])
    return names, np.array(par), np.array(off, float), chans, data[:nf], dt


def bvh_world(names, par, off, chans, data):
    f = len(data)
    n = len(names)
    G = np.zeros((f, n, 4, 4))
    k = 0
    for i in range(n):
        R = np.broadcast_to(np.eye(3), (f, 3, 3)).copy()
        t = np.broadcast_to(off[i], (f, 3)).copy()
        order, cols = "", []
        for c in chans[i]:
            if c.endswith("position"):
                t[:, "XYZ".index(c[0])] = data[:, k]
            else:
                order += c[0]
                cols.append(data[:, k])
            k += 1
        if order:
            R = Rotation.from_euler(order.upper(), np.stack(cols, -1), degrees=True).as_matrix()
        M = np.zeros((f, 4, 4))
        M[:, :3, :3], M[:, :3, 3], M[:, 3, 3] = R, t, 1
        G[:, i] = M if par[i] < 0 else G[:, par[i]] @ M
    return G


def cmu(take, start=0.0, end=None, grounded=True):
    """Seconds start..end of a CMU take."""
    key = "cmu" + take
    if key not in _cache:
        _cache[key] = read_bvh(DL / "cmu/bvh" / (take + ".bvh"))
    names, par, off, chans, data, dt = _cache[key]
    fps = 1.0 / dt
    end = (len(data) - 1) / fps if end is None else min(end, (len(data) - 1) / fps)
    m = int(round((end - start) * FPS)) + 1
    ix = np.clip(np.round((start + np.arange(m) / FPS) * fps).astype(int), 0, len(data) - 1)
    # average a few neighbouring samples: 120 fps mocap is noisy
    G = bvh_world(names, par, off, chans, data[ix])
    ref = bvh_world(names, par, off, chans, np.zeros((1, data.shape[1])))[0]
    C = np.array([[-1.0, 0, 0, 0], [0, 0, 1.0, 0], [0, 1.0, 0, 0], [0, 0, 0, 1.0]])
    G, ref = np.einsum("ij,fnjk->fnik", C, G), np.einsum("ij,njk->nik", C, ref)
    c = retarget(names, G, ref, CMU_MAP)
    c = relaxed_hands(c)
    c.name = take
    return ground(c) if grounded else c


JK_MAP = {"Hips": "Hips", "Spine": "Spine", "Chest": "Chest", "Neck": "Neck", "Head": "Head"}
for _s in ("Left", "Right"):
    JK_MAP.update({_s + b: _s + b for b in ("Shoulder", "UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")})


def jk(name, grounded=True):
    """One of the CC0 procedural motions by Jaehyun Cho."""
    names, par, off, chans, data, dt = read_bvh(DL / "jk_anims/bvh" / (name + ".bvh"))
    G = bvh_world(names, par, off, chans, data)
    ref = bvh_world(names, par, off, chans, np.zeros((1, data.shape[1])))[0]
    C = np.array([[-1.0, 0, 0, 0], [0, 0, 1.0, 0], [0, 1.0, 0, 0], [0, 0, 0, 1.0]])
    G, ref = np.einsum("ij,fnjk->fnik", C, G), np.einsum("ij,njk->nik", C, ref)
    c = relaxed_hands(retarget(names, G, ref, JK_MAP))
    c.name = name
    return ground(c) if grounded else c


# ---------------------------------------------------------------- hands
def finger_pose(curl=(20, 25, 15), thumb=(10, 10, 10), spread=1.0, per_finger=None, thumb_in=0.0):
    """Local rotations for all finger bones. Curl in degrees for the three joints (0 = flat hand).
    per_finger: optional {finger: (a,b,c)}."""
    out = {}
    X = lambda d: q_exp(np.radians(np.array([d, 0, 0.0])))
    for s in ("Left", "Right"):
        for f in skel.FINGERS:
            c = (per_finger or {}).get(f, curl)
            flat = q_slerp(np.array([0, 0, 0, 1.0]), FLAT[s + f + "Proximal"], np.array(spread))
            out[s + f + "Proximal"] = q_mul(flat, X(c[0]))
            out[s + f + "Intermediate"] = X(c[1])
            out[s + f + "Distal"] = X(c[2])
        r = I[s + "ThumbMetacarpal"]
        yz = q_exp(np.radians(np.array([0, 0, (thumb_in if s == "Left" else -thumb_in)])))
        out[s + "ThumbMetacarpal"] = q_mul(q_mul(REST_Q[r], yz), X(thumb[0]))
        out[s + "ThumbProximal"] = q_mul(REST_Q[I[s + "ThumbProximal"]], X(thumb[1]))
        out[s + "ThumbDistal"] = q_mul(REST_Q[I[s + "ThumbDistal"]], X(thumb[2]))
    return out


RELAXED = finger_pose(per_finger={"Index": (18, 25, 15), "Middle": (24, 32, 20), "Ring": (28, 36, 22), "Little": (30, 36, 22)}, thumb=(0, 5, 5))
FIST = finger_pose(per_finger={"Index": (82, 100, 62), "Middle": (86, 102, 62), "Ring": (88, 102, 62), "Little": (90, 98, 60)}, spread=0.25,
                   thumb=(22, 38, 48), thumb_in=0)
CLAW = finger_pose(per_finger={"Index": (12, 55, 40), "Middle": (8, 62, 42), "Ring": (16, 58, 40), "Little": (24, 50, 36)}, spread=1.6,
                   thumb=(-8, 22, 30))


def set_fingers(clip, pose, sides=("Left", "Right"), w=1.0):
    for n, q in pose.items():
        if n.startswith(tuple(sides)):
            i = I[n]
            clip.q[:, i] = q_slerp(clip.q[:, i], np.broadcast_to(q, (len(clip), 4)), np.broadcast_to(np.asarray(w, float), (len(clip),)))
    return clip


def relaxed_hands(c):
    return set_fingers(c, RELAXED)


# ---------------------------------------------------------------- fit to a body
def fit(clip, sk, feet=True, iters=2):
    """Clip for another body: scaled hips, soles kept at the canonical height above the floor, knees re-solved."""
    k = sk.leg / CANON.leg
    Q, P = clip.world(CANON)
    c = clip.copy()
    c.p = clip.p * k
    # same distance between hip joints and floor in proportion
    c.p[:, 2] += (sk.hip_h - CANON.hip_h * k)
    h = I["Hips"]
    c.p += q_rot(Q[:, h], np.broadcast_to(0, (len(c), 3))) * 0
    if not feet:
        return c
    for s in ("Left", "Right"):
        want = CANON.sole_world(Q, P, s)
        low = want[..., 2].min(1) * k
        a = I[s + "Foot"]
        for _ in range(iters):
            Q2, P2 = sk.fk(c.q, c.p)
            now = sk.sole_world(Q2, P2, s)
            tgt = P2[:, a].copy()
            tgt[:, 2] += low - now[..., 2].min(1)
            c.q = ik_limb(sk, c.q, c.p, s + "Leg", tgt)
    return c
