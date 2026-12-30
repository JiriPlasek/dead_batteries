"""Paths, small maths helpers. Works in Blender's Python and in the venv."""
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
CACHE = ROOT / ".cache"
DL = CACHE / "dl"
WORK = CACHE / "work"
OUT_CROWD = ROOT / "game" / "assets" / "characters" / "crowd"
OUT_HUMANS = ROOT / "game" / "assets" / "characters" / "humans"
OUT_CHARS = ROOT / "game" / "assets" / "characters"
SHOTS = ROOT / "shots" / "characters"
for _d in (WORK, OUT_CROWD, OUT_HUMANS, SHOTS):
    _d.mkdir(parents=True, exist_ok=True)

# scipy, numba and pillow live in the project venv; Blender keeps its own numpy.
_sp = str(CACHE / "venv" / "Lib" / "site-packages")
if _sp not in sys.path:
    sys.path.append(_sp)
os.environ.setdefault("NUMBA_CACHE_DIR", str(CACHE / "numba"))

import numpy as np  # noqa: E402


def pack(name):
    """Folder of an unpacked MakeHuman pack."""
    return DL / ("mh_" + name) / "x"


# ---------------------------------------------------------------- vectors
def norm(v, axis=-1):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=axis, keepdims=True)
    return v / np.where(n < 1e-12, 1.0, n)


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- quaternions, xyzw (glTF order)
def q_mul(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax, ay, az, aw = np.moveaxis(a, -1, 0)
    bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw,
                     aw * bw - ax * bx - ay * by - az * bz], -1)


def q_inv(q):
    q = np.asarray(q, float)
    return q * np.array([-1.0, -1.0, -1.0, 1.0])


def q_norm(q):
    q = np.asarray(q, float)
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def q_rot(q, v):
    q, v = np.asarray(q, float), np.asarray(v, float)
    u, w = q[..., :3], q[..., 3:4]
    t = 2.0 * np.cross(u, v)
    return v + w * t + np.cross(u, t)


def q_axis(axis, angle):
    axis = norm(axis)
    angle = np.asarray(angle, float)[..., None]
    return np.concatenate([axis * np.sin(angle / 2), np.broadcast_to(np.cos(angle / 2), axis.shape[:-1] + (1,))
                           if angle.ndim == 1 and axis.ndim == 1 else np.cos(angle / 2)], -1) \
        if angle.shape[:-1] == axis.shape[:-1] else \
        np.concatenate([axis * np.sin(angle / 2), np.cos(angle / 2) * np.ones(np.broadcast(axis[..., :1], angle).shape)], -1)


def q_from_mat(m):
    m = np.asarray(m, float)
    s = m.shape[:-2]
    m = m.reshape(-1, 3, 3)
    q = np.empty((len(m), 4))
    t = m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]
    c = np.stack([m[:, 0, 0], m[:, 1, 1], m[:, 2, 2], t], -1).argmax(-1)
    for k in range(4):
        i = np.nonzero(c == k)[0]
        if not len(i):
            continue
        a = m[i]
        if k == 3:
            r = np.sqrt(np.maximum(1 + t[i], 1e-12)); w = r / 2; r = 0.5 / r
            q[i] = np.stack([(a[:, 2, 1] - a[:, 1, 2]) * r, (a[:, 0, 2] - a[:, 2, 0]) * r, (a[:, 1, 0] - a[:, 0, 1]) * r, w], -1)
        else:
            x, y, z = k, (k + 1) % 3, (k + 2) % 3
            r = np.sqrt(np.maximum(1 + a[:, x, x] - a[:, y, y] - a[:, z, z], 1e-12))
            o = np.empty((len(i), 4))
            o[:, x] = r / 2
            r = 0.5 / r
            o[:, y] = (a[:, y, x] + a[:, x, y]) * r
            o[:, z] = (a[:, z, x] + a[:, x, z]) * r
            o[:, 3] = (a[:, z, y] - a[:, y, z]) * r
            q[i] = o
    return q_norm(q).reshape(s + (4,))


def mat_from_q(q):
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def q_between(a, b):
    """Shortest rotation taking direction a to direction b."""
    a, b = norm(a), norm(b)
    c = np.cross(a, b)
    w = 1.0 + np.sum(a * b, -1, keepdims=True)
    q = np.concatenate([c, w], -1)
    bad = w[..., 0] < 1e-7
    if np.any(bad):
        o = np.cross(a, np.where(np.abs(a[..., :1]) < 0.9, [1.0, 0, 0], [0, 1.0, 0]))
        q = np.where(bad[..., None], np.concatenate([norm(o), np.zeros_like(w)], -1), q)
    return q_norm(q)


def q_slerp(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.asarray(t, float)[..., None]
    d = np.sum(a * b, -1, keepdims=True)
    b = np.where(d < 0, -b, b)
    d = np.abs(d).clip(0, 1)
    th = np.arccos(d)
    s = np.sin(th)
    lin = s < 1e-5
    s = np.where(lin, 1.0, s)
    wa = np.where(lin, 1 - t, np.sin((1 - t) * th) / s)
    wb = np.where(lin, t, np.sin(t * th) / s)
    return q_norm(wa * a + wb * b)


def q_continuous(q):
    """Flips signs along axis 0 so that neighbouring keys take the short way round."""
    q = np.array(q, float)
    d = np.sum(q[1:] * q[:-1], -1)
    s = np.cumprod(np.where(d < 0, -1.0, 1.0), axis=0)
    q[1:] *= s[..., None]
    return q


def q_log(q):
    q = np.asarray(q, float)
    q = np.where(q[..., 3:4] < 0, -q, q)
    v = q[..., :3]
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    a = 2 * np.arctan2(n, q[..., 3:4])
    return np.where(n < 1e-9, 2 * v, v / np.where(n < 1e-9, 1, n) * a)


def q_exp(r):
    r = np.asarray(r, float)
    a = np.linalg.norm(r, axis=-1, keepdims=True)
    k = np.where(a < 1e-9, 0.5, np.sin(a / 2) / np.where(a < 1e-9, 1, a))
    return np.concatenate([r * k, np.cos(a / 2)], -1)


def q_euler(x=0.0, y=0.0, z=0.0, order="XYZ"):
    """Degrees. Rotations applied in the given order about fixed axes."""
    ax = {"X": [1.0, 0, 0], "Y": [0, 1.0, 0], "Z": [0, 0, 1.0]}
    v = {"X": np.radians(x), "Y": np.radians(y), "Z": np.radians(z)}
    q = np.array([0, 0, 0, 1.0])
    for c in order:
        a = np.asarray(v[c], float)
        q = q_mul(q_exp(a[..., None] * np.array(ax[c])), q)
    return q


def frame(y, x_hint):
    """Right-handed basis (columns) with Y exactly along y and X as close as possible to x_hint."""
    y = norm(y)
    x = np.asarray(x_hint, float)
    x = norm(x - np.sum(x * y, -1, keepdims=True) * y)
    return np.stack([x, y, np.cross(x, y)], -1)


# Blender (Z up, front +Y) -> glTF (Y up, front -Z)
def to_gltf(v):
    v = np.asarray(v, float)
    return np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)


B2G = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])
