"""Timing of hand-keyed clips: keys with blows, tracks of numbers, forearms that never spin round, shared by Big Earl and the players."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from . import anim
from .anim import Clip, I, REST_Q
from .common import q_exp, q_inv, q_mul, q_slerp
from .moves import keyed, rv

SG = {"Left": -1, "Right": 1}
HALF = q_exp(np.array([0, np.pi, 0]))


def spans(t, hard):
    """Splits keys at the hard ones: he arrives there with full speed."""
    out, a = [], 0
    for i in range(1, len(t)):
        if hard[i] or i == len(t) - 1:
            out.append((a, i))
            a = i
    return out


def forearm_turn(a, b, s):
    """Turn of a forearm about its own axis from one local pose to another, degrees."""
    r = q_mul(q_inv(a[..., I[s + "LowerArm"], :]), b[..., I[s + "LowerArm"], :])
    return np.degrees((2 * np.arctan2(r[..., 1], r[..., 3]) + np.pi) % (2 * np.pi) - np.pi)


def untwist(q, ref=None):
    """Forearm and hand share the twist of the wrist in two ways, half a turn of the forearm apart. Frame by frame (or key by key)
    this stays with the way of the one before, so the forearm never spins round. ref: what frame 0 goes by."""
    q = q.copy()
    for s in SG:
        l, h = I[s + "LowerArm"], I[s + "Hand"]
        for f in range(len(q)):
            a = q[f - 1] if f else ref
            if a is not None and abs(forearm_turn(a, q[f], s)) > 90:
                q[f, l], q[f, h] = q_mul(q[f, l], HALF), q_mul(q_inv(HALF), q[f, h])
    return q


def play(keys, n=None):
    """[(frame, Pose[, "!"])] -> Clip. "!" marks a blow: no slowing down into that key."""
    t = [k[0] for k in keys]
    u = untwist(np.stack([k[1].c.q[0] for k in keys]))
    keys = [(k[0], Clip(u[i:i + 1], k[1].c.p[:1])) + tuple(k[2:]) for i, k in enumerate(keys)]
    hard = [len(k) > 2 for k in keys]
    n = int(t[-1]) + 1 if n is None else n
    q, p = np.empty((n, anim.NB, 4)), np.empty((n, 3))
    for a, b in spans(t, hard):
        c = keyed([(k[0] - t[a], k[1]) for k in keys[a:b + 1]])
        q[t[a]:t[b] + 1], p[t[a]:t[b] + 1] = c.q, c.p
    q[t[-1]:], p[t[-1]:] = q[t[-1]], p[t[-1]]
    return Clip(q, p)


def track(keys, n):
    """[(frame, values...[, "!"])] -> (n, k)."""
    hard = [k[-1] == "!" for k in keys]
    v = np.array([[float(x) for x in (k[1:-1] if h else k[1:])] for k, h in zip(keys, hard)])
    t = np.array([k[0] for k in keys], float)
    out = np.empty((n, v.shape[1]))
    f = np.arange(n, dtype=float)
    if len(t) == 1:
        return np.repeat(v, n, 0)
    for a, b in spans(t, hard):
        m = (f >= t[a]) & (f <= t[b])
        out[m] = PchipInterpolator(t[a:b + 1], v[a:b + 1])(f[m]) if b > a + 1 else v[a] + (v[b] - v[a]) * ease(hard[b], hard[a], (f[m, None] - t[a]) / (t[b] - t[a]))
    out[f > t[-1]] = v[-1]
    return out


def ease(into, off, u):
    """Two keys: accelerates into a blow, otherwise soft at both ends."""
    return u ** 2 if into else 1 - (1 - u) ** 2 if off else u * u * (3 - 2 * u)


def grip(c, side, keys, fingers):
    """[(frame, name of a hand[, "!"])], fingers(name, side) -> {bone: rotation}"""
    nm = list(fingers(keys[0][1], side))
    q = np.stack([np.stack([fingers(k[1], side)[b] for b in nm]) for k in keys])
    u = track([(k[0], i) + tuple(k[2:]) for i, k in enumerate(keys)], len(c))[:, 0]
    a = np.clip(np.floor(u).astype(int), 0, max(len(keys) - 2, 0))
    b = np.minimum(a + 1, len(keys) - 1)
    c.q[:, [I[x] for x in nm]] = q_slerp(q[a], q[b], np.broadcast_to((u - a)[:, None], (len(c), len(nm))))
    return c


def look(c, keys):
    """[(frame, nod, turn, tilt[, "!"])]"""
    v = track(keys, len(c))
    c.q[:, I["Neck"]], c.q[:, I["Head"]] = rv(v * .4), rv(v * .6)
    return c


def bite(c, keys):
    c.q[:, I["Jaw"]] = q_mul(REST_Q[I["Jaw"]], rv(track(keys, len(c)) * [1.0, 0, 0]))
    return c


def ring(c, f0, bones, amp=1.0, T=7.0, tau=6.0, z=0.0):
    """Damped shake after a blow: bones = {name: degrees}."""
    f = np.arange(len(c)) - f0
    e = np.where(f > 0, np.exp(-np.maximum(f, 0) / tau) * np.sin(2 * np.pi * f / T), 0) * amp
    c.p[:, 2] += z * e
    for b, v in bones.items():
        c.rot(b, np.asarray(v, float)[None] * e[:, None])
    return c


def shiver(c, keys, bones, amp=1.0, seed=0, speed=1.6):
    """Strain: keys [(frame, strength)], bones = {name: degrees}."""
    r = np.random.default_rng(seed)
    w = track([(a, b) for a, b in keys], len(c))[:, 0] * amp
    for b, v in bones.items():
        e = gaussian_filter1d(r.normal(size=(len(c), 3)), speed / 2, axis=0, mode="wrap")
        c.rot(b, e / e.std() * v * w[:, None])
    return c


def loopfix(c):
    c.q[-1], c.p[-1] = c.q[0], c.p[0]
    return c
