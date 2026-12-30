"""A realistic index finger as a distance field, from measurements in millimetres.

Finger space: tip at s = 0 (z), knuckle at s = LEN, palm side +y, nail side -y.
finger() is the giant one that comes down on people; skin()/plate() are also used by the brass hand.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import sdf  # noqa: E402

LEN = 82.0
S = [8, 14, 20, 25, 31, 38, 45, 50, 56, 64, 72, 78, 82]
WID = [7.7, 8.1, 8.0, 8.4, 8.0, 8.2, 9.1, 9.7, 9.2, 9.2, 9.7, 10.4, 11.0]        # half width
PALM = [6.4, 7.1, 6.4, 6.2, 7.3, 7.8, 7.4, 7.5, 8.6, 9.7, 10.2, 10.6, 10.9]       # palm side
BACK = [5.3, 5.6, 6.2, 7.2, 6.8, 7.2, 8.3, 9.2, 8.7, 8.6, 9.3, 10.6, 11.6]        # nail side
FW, FP, FB = (pchip(list(zip(S, q))) for q in (WID, PALM, BACK))
NW, N0, N1 = 5.5, 0.6, 12.6       # nail: half width, free edge, cuticle
TIP, END = 8.0, 1.6
E = 2.15


def _curl(s, bend):
    return bend * (0.035 * np.clip(25 - s, 0, None) ** 1.15 + 0.030 * np.clip(50 - s, 0, None) ** 1.1)


def _nail_edge(x, s, grow=0.0):
    """Signed distance to the nail outline in the surface, negative on the nail."""
    r = 2.4
    w = NW + grow
    a, b = N0 - 9, N1 + grow
    dx, ds = np.abs(x) - (w - r), np.abs(s - (a + b) / 2) - ((b - a) / 2 - r)
    return np.hypot(np.clip(dx, 0, None), np.clip(ds, 0, None)) + np.minimum(np.maximum(dx, ds), 0) - r


def _implicit(x, y, s):
    q = np.clip(s, TIP, LEN)
    w = FW(q)
    h = np.where(y > 0, FP(q), FB(q))
    a = np.clip((TIP - s) / TIP, 0, None) + np.clip((s - (LEN - END)) / END, 0, None)
    return (np.abs(x / w) ** E + np.abs(y / h) ** E + a ** E) ** (1 / E) - 1, w


def skin(p, bend=1.0, wrinkles=1.0, nail=True):
    """Distance (mm) to the skin at points p (x, y, s)."""
    x, s = p[:, 0], p[:, 2]
    y = p[:, 1] - _curl(s, bend)
    f, w = _implicit(x, y, s)
    e = 0.08
    gx = (_implicit(x + e, y, s)[0] - f) / e
    gy = (_implicit(x, y + e, s)[0] - f) / e
    gs = (_implicit(x, y, s + e)[0] - f) / e
    d = f / np.maximum(np.sqrt(gx * gx + gy * gy + gs * gs), 1e-3)
    sy = y / np.maximum(np.hypot(x, y), 1e-6)
    xn = x / w
    palm, back = smoothstep(0.05, 0.55, sy), smoothstep(0.10, 0.60, -sy)
    o = np.zeros(len(p))

    def g(u, v):
        return np.exp(-(u / v) ** 2)

    for s0, dep, sig, crv in ((24.4, 0.62, 0.60, 0.8), (27.0, 0.22, 0.45, 0.6), (48.6, 0.70, 0.62, 0.9), (52.0, 0.55, 0.60, -0.7)):
        c = s - (s0 + crv * xn ** 2)
        o += (0.30 * (g(c - 1.7, 1.0) + g(c + 1.7, 1.0)) - g(c, sig)) * dep * palm
    for s0, dep, sig, crv in ((22.2, 0.22, 0.40, -1.5), (23.9, 0.34, 0.42, -0.6), (25.5, 0.34, 0.42, 0.5), (27.2, 0.22, 0.40, 1.5),
                              (45.2, 0.30, 0.50, -2.4), (47.3, 0.48, 0.52, -1.4), (49.4, 0.55, 0.55, -0.3), (51.5, 0.48, 0.52, 1.0), (53.7, 0.30, 0.50, 2.2)):
        o -= dep * g(s - (s0 + crv * xn ** 2 + 0.35 * np.sin(3.1 * xn + s0)), sig) * back
    o *= wrinkles
    if nail:
        c = _nail_edge(x, s)
        n = smoothstep(0.02, 0.25, -sy) * (s < 18)
        o += n * (-0.85 * smoothstep(0.30, -0.30, c) + 0.75 * smoothstep(-0.30, 0.30, c) * np.exp(-np.clip(c - 0.3, 0, None) / 1.5) * smoothstep(0.5, 5.5, s))
    th = np.arctan2(y, x)
    o += 0.10 * np.sin(0.55 * s + 2 * th) + 0.08 * np.sin(0.9 * s - 3 * th)
    return d - o


def plate(p, bend=1.0, t=0.55):
    """Distance (mm) to the nail plate; its sides and root sit under the skin."""
    x, s = p[:, 0], p[:, 2]
    y = p[:, 1] - _curl(s, bend)
    yc = np.interp(s, [-1.0, N0, 3.0, 8.0, N1 + 1], [-3.3, -4.05, -4.85, -5.32, -5.35]) + x * x / (2 * 7.4)
    c = _nail_edge(x, s, 0.9)
    free = (N0 + 1.7 * (np.abs(x) / NW) ** 2.2) - s
    return sdf.smax(sdf.smax(np.abs(y - yc - t / 2) - t / 2, c, 0.15), free, 0.25)


def meshes(tris=5400, nail_tris=420, bend=1.0, wrinkles=1.0, vox=0.42, mat="skin", nail="bone", wear=-1):
    g = sdf.surface(lambda p: skin(p, bend, wrinkles), (-13, -14, -2), (13, 17, LEN + 2), vox, tris, mat, 180.0, wear)
    h = sdf.surface(lambda p: plate(p, bend), (-8, -9, -2), (8, 6, 16), 0.24, nail_tris, nail, 60.0, wear)
    return g, h


def finger(length=6.0, tris=5400, nail_tris=420, **kw):
    """Finger hanging along Z, tip down, middle at the origin."""
    q = length / LEN
    return join(meshes(tris, nail_tris, **kw)).move(0, 0, -LEN / 2).scale(q, q, q)
