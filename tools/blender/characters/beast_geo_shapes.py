"""Shapes that sculpt, geometry and paint of the creatures share. Pure numpy."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import norm, np, smoothstep  # noqa


FOLD = np.array([.165, .52, .02])      # size of the roach's hind wings while nobody sees them


def smooth_path(pts, n, gamma=1.0):
    from scipy.interpolate import CubicSpline
    pts = np.asarray(pts, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    return CubicSpline(L, pts)(np.linspace(0, 1, n) ** gamma * L[-1])


def roach_rings(P):
    """Belly and back of the hind body in plates: how far along its own plate a point lies (0 front edge .. 1 hind edge), how much
    of a plate there is at all, and which one."""
    x, y = P[:, 0], P[:, 1]
    q = (0.075 - y - 0.16 * np.abs(x) ** 1.6) / 0.104
    on = smoothstep(-0.05, 0.25, q) * smoothstep(8.35, 8.0, q)
    return q - np.floor(q), on, np.floor(q)
