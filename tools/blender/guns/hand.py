"""Pointing hand as a distance field, millimetres. +Y is where it points, +Z the thumb side, +X the back of the hand.

The index finger comes from finger.py; the rest is round cones with small fillets, so the creases between the fingers stay.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import finger as fg  # noqa: E402
import sdf  # noqa: E402

TIP_Y = 90.0
IZ = 30.0          # height of the index finger
CUT = 24.6         # from here to the tip the index finger is meshed finer
KNUCKLES = ((9.0, 1.00), (-11.5, 0.95), (-30.0, 0.80))      # z and size of middle, ring, little finger


def curled(p, z, q, tuck=0.0):
    """A finger folded into the palm."""
    a = np.array((5.0, -2.0, z))
    b = a + np.array((-41.0, 9.0 - tuck, 0.6)) * q
    c = b + np.array((-2.5, -27.0, 0.8)) * q
    d = c + np.array((19.0, -8.0, 0.8)) * q
    o = sdf.capsule(p, a, b, 10.6 * q, 9.6 * q)
    o = sdf.smin(o, sdf.capsule(p, b, c, 9.5 * q, 8.6 * q), 2.5)
    o = sdf.smin(o, sdf.capsule(p, c, d, 8.5 * q, 7.4 * q), 2.0)
    # knuckle bumps and joint creases
    o = sdf.smin(o, sdf.ball(p, b + np.array((-1.5, 2.0, 0)) * q, 9.4 * q), 3.0)
    for m, n, w in ((b + (c - b) * 0.10, unit(c - b), 0.7), (b + (a - b) * 0.12, unit(a - b), 0.6)):
        t = (p - m) @ n
        o = o + w * np.exp(-(t / 0.9) ** 2) * (np.linalg.norm(p - m, axis=1) < 16)
    return o


def index_space(p):
    return np.stack([p[:, 2] - IZ, -(p[:, 0] - 4.0), TIP_Y - p[:, 1]], 1)


def hand(p):
    """Distance to the hand up to the middle of the index finger."""
    q = index_space(p)
    near = q[:, 2] < fg.LEN + 6
    f = np.full(len(p), 60.0)
    f[near] = fg.skin(q[near], 0.25, 1.15, False)
    d = sdf.capsule(p, (4.0, 8.0, IZ), (3.0, -6.0, IZ - 1.0), 11.0, 12.0)
    d = sdf.smin(d, f, 3.0)
    # metacarpals make the slab of the hand
    w = np.array((1.0, -92.0, 0.0))
    body = None
    for z, z0, r0, r1 in ((IZ - 1.0, 15.0, 15.5, 13.0), (9.0, 5.0, 16.5, 13.0), (-11.5, -6.0, 16.0, 12.4), (-29.5, -15.0, 14.5, 11.0)):
        c = sdf.capsule(p, w + (0, 0, z0), (1.0, -5.0, z), r0, r1)
        body = c if body is None else sdf.smin(body, c, 9.0)
    body = sdf.smin(body, sdf.ellipsoid(p, (-13.0, -56.0, 24.0), (15.0, 32.0, 17.0), R("x", 14)), 8.0)
    body = sdf.smin(body, sdf.ellipsoid(p, (-11.0, -50.0, -23.0), (13.0, 38.0, 15.0)), 8.0)
    # knuckles and tendons on the back
    for z, r in ((IZ - 1.0, 11.6), (9.0, 12.2), (-11.5, 11.4), (-29.0, 10.0)):
        body = sdf.smin(body, sdf.ball(p, (6.0, -3.0, z), r), 5.0)
        body = sdf.smin(body, sdf.capsule(p, (13.8, -10.0, z * 0.97), (14.0, -78.0, z * 0.36), 2.6, 2.0), 4.0)
    d = sdf.smin(d, body, 4.0)
    # wrist
    s = np.array((1.0, 1.0, 0.70))
    d = sdf.smin(d, sdf.capsule(p * s, w * s, np.array((0.0, -140.0, 0.0)), 20.5, 20.5), 12.0)
    for i, (z, q_) in enumerate(KNUCKLES):
        d = sdf.smin(d, curled(p, z, q_, (0.0, 1.5, 3.0)[i]), 1.6)
    # thumb laid over the middle finger
    t = sdf.capsule(p, (-10.0, -72.0, 24.0), (-24.0, -40.0, 37.0), 14.5, 12.2)
    t = sdf.smin(t, sdf.capsule(p, (-24.0, -40.0, 37.0), (-41.0, -12.0, 31.0), 11.6, 10.2), 3.0)
    t = sdf.smin(t, sdf.capsule(p, (-41.0, -12.0, 31.0), (-46.0, 13.0, 25.5), 10.0, 8.4), 2.5)
    t = sdf.smin(t, sdf.ellipsoid(p, (-45.0, 6.0, 26.5), (9.6, 13.0, 9.4)), 2.5)
    nd = np.linalg.norm((p - np.array((-51.5, 9.0, 32.0))) @ R("y", -46)[:3, :3] / np.array((1.0, 1.35, 1.0)), axis=1)
    t = t + 0.9 * smoothstep(7.6, 6.6, nd)                                   # thumb nail bed
    m2 = np.array((-41.0, -12.0, 31.0))
    dd = unit(np.array((-5.0, 25.0, -5.5)))
    t = t + 0.6 * np.exp(-(((p - m2) @ dd) / 1.0) ** 2) * (np.linalg.norm(p - m2, axis=1) < 15)
    d = sdf.smin(d, t, 1.6)
    s_ = TIP_Y - p[:, 1]
    return np.maximum(d + 0.9 * smoothstep(0.2, 3.0, CUT - s_), CUT - 4.0 - s_)


def fingertip(p):
    """The finer mesh of the last joint. Each mesh dives under the other, so they meet in a crease instead of a gap."""
    q = index_space(p)
    s_ = q[:, 2]
    return np.maximum(fg.skin(q, 0.25, 1.15) + 0.9 * smoothstep(0.2, 3.0, s_ - CUT), s_ - CUT - 4.0)


def mesh(tris=2700, tip=660, nail=200, mat="brass", wear=0.6):
    """Hand, fine fingertip and nail as one piece of geometry."""
    g = [sdf.surface(hand, (-66, -138, -48), (30, 73, 60), 1.05, tris, mat, 180.0, wear)]
    lo, hi = (-10, TIP_Y - CUT - 6, IZ - 12), (17, TIP_Y + 2.5, IZ + 12)
    g.append(sdf.surface(fingertip, lo, hi, 0.42, tip, mat, 180.0, wear))
    g.append(sdf.surface(lambda p: fg.plate(index_space(p), 0.25), (0, TIP_Y - 17, IZ - 9), (14, TIP_Y + 2, IZ + 9), 0.26, nail, mat, 60.0, wear))
    return join(g)
