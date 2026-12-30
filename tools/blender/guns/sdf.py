"""Small sculpting kit: signed distance functions in numpy, meshed with the OpenVDB that Blender brings along.

A shape is a function of an (n, 3) array of points returning n distances, negative inside.
surface() meshes it, thins it to a triangle budget and takes the shading normals from the field.
"""
import math

import numpy as np

import kit as k
from kit import Geo, unit


def smin(a, b, r):
    """Union with a fillet of about r."""
    if r <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / r, 0, 1)
    return b * (1 - h) + a * h - r * h * (1 - h)


def smax(a, b, r):
    return -smin(-a, -b, r)


def cut(a, b, r=0.0):
    """a without b."""
    return smax(a, -b, r)


def ball(p, c, r):
    return np.linalg.norm(p - np.asarray(c, float), axis=1) - r


def ellipsoid(p, c, r, rot=None):
    q = p - np.asarray(c, float)
    if rot is not None:
        q = q @ np.asarray(rot, float)[:3, :3]
    r = np.asarray(r, float)
    a = np.linalg.norm(q / r, axis=1)
    b = np.linalg.norm(q / (r * r), axis=1)
    return a * (a - 1) / np.maximum(b, 1e-9)


def capsule(p, a, b, ra, rb=None):
    """Round cone from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rb = ra if rb is None else rb
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-12), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)


def flatcapsule(p, a, b, ra, rb, up, sq):
    """Round cone squashed along `up` by the factor sq."""
    u = unit(np.asarray(up, float))
    m = np.eye(3) + np.outer(u, u) * (1 / sq - 1)
    a, b = np.asarray(a, float), np.asarray(b, float)
    return capsule(p @ m, a @ m, b @ m, ra, rb) * min(1.0, sq)


def rbox(p, c, half, r=0.0, rot=None):
    q = p - np.asarray(c, float)
    if rot is not None:
        q = q @ np.asarray(rot, float)[:3, :3]
    d = np.abs(q) - (np.asarray(half, float) - r)
    return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - r


def tor(p, c, R, r, axis=2):
    q = p - np.asarray(c, float)
    o = [i for i in range(3) if i != axis]
    return np.hypot(np.hypot(q[:, o[0]], q[:, o[1]]) - R, q[:, axis]) - r


def cylz(p, c, r, h, b=0.0):
    q = p - np.asarray(c, float)
    d = np.stack([np.hypot(q[:, 0], q[:, 1]) - (r - b), np.abs(q[:, 2]) - (h / 2 - b)], 1)
    return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - b


def surface(fn, lo, hi, vox, tris=None, mat="metal", ang=180.0, wear=1.0, normals=True, eps=None):
    import openvdb
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    ax = [np.arange(lo[i], hi[i] + vox, vox) for i in range(3)]
    sh = [len(a) for a in ax]
    P = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    d = np.concatenate([fn(P[i:i + 400000]) for i in range(0, len(P), 400000)]).reshape(sh)
    band = vox * 4
    g = openvdb.FloatGrid(background=band)
    g.copyFromArray(np.clip(d, -band, band).astype(np.float32))
    pts, quads = g.convertToQuads(0.0)
    v = lo + np.asarray(pts, float) * vox
    f = [tuple(int(i) for i in q) for q in quads]
    out = Geo(v, f, mat, ang, wear)
    n, a = out.normals()
    c = np.array([v[list(q)].mean(0) for q in f])
    e = vox * 0.5
    if float(((fn(c + n * e) - fn(c - n * e)) * a).sum()) < 0:
        out.f = [q[::-1] for q in out.f]
    if tris and out.tris() > tris:
        out = k.decimate(out, tris / out.tris())
        out = Geo(out.v, out.f, mat, ang, wear)
    if normals:
        e = eps or vox * 0.6
        gr = np.stack([fn(out.v + np.eye(3)[i] * e) - fn(out.v - np.eye(3)[i] * e) for i in range(3)], 1)
        gr = unit(gr)
        out.n = [gr[list(q)] for q in out.f]
    return out


def noise(p, amp, scale, seed=0, oct=3):
    """Cheap smooth noise made of sines."""
    r = np.random.RandomState(seed)
    o = np.zeros(len(p))
    for i in range(oct):
        for _ in range(3):
            w = unit(r.normal(size=3)) * scale * 2 ** i
            o += amp / 2 ** i / 3 * np.sin(p @ w + r.uniform(0, math.tau))
    return o
