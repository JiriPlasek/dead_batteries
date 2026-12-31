"""Shapes of the fly that sculpt, geometry, paint and animation share: wings, rings of the hind body, the strip of fly paper.
Build space: X = its right, Y = front, Z = up, metres."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa

V = lambda *a: np.array(a, float)

# ---------------------------------------------------------------- hind body
EDGES = (-.222, -.312, -.400, -.468)      # where one plate ends over the next, at the ridge


def ring(P):
    """(how far through its ring 0..1, on the hind body, number of the ring)"""
    y = P[:, 1] + .030 * (np.abs(P[:, 0]) / .2) ** 2 - .05 * np.clip(.52 - P[:, 2], 0, .2)
    e = np.r_[-.140, EDGES, -.545]
    k = np.clip(np.searchsorted(-e, -y) - 1, 0, len(e) - 2)
    f = (e[k] - y) / (e[k] - e[k + 1])
    return np.clip(f, 0, 1), smoothstep(-.150, -.190, P[:, 1]), k


# ---------------------------------------------------------------- wings: only their veins, the skin between them is air
HINGE = V(.170, .092, .672)
LENGTH = .82
# (along the wing 0..1, across it: + towards the front edge), in lengths of the wing
VEINS = {
    "costa": (((.00, .030), (.10, .066), (.22, .092), (.38, .112), (.55, .118), (.72, .104), (.86, .070), (.96, .018)), (.0150, .0060)),
    "sc": (((.03, .032), (.20, .068), (.41, .113)), (.0062, .0040)),
    "r1": (((.04, .026), (.24, .052), (.42, .082), (.58, .117)), (.0080, .0050)),
    "r2": (((.17, .038), (.36, .040), (.60, .064), (.82, .083)), (.0060, .0045)),
    "r4": (((.20, .034), (.42, .002), (.68, -.004), (.95, .024)), (.0070, .0045)),
    "m": (((.03, .008), (.24, -.026), (.48, -.066), (.70, -.092), (.775, -.080), (.83, -.030), (.925, .040)), (.0075, .0042)),
    "rm": (((.44, .002), (.455, -.062)), (.0045, .0045)),
    "dm": (((.665, -.089), (.625, -.176)), (.0045, .0045)),
    "cu": (((.06, -.002), (.28, -.078), (.46, -.134), (.70, -.212)), (.0065, .0036)),
    "a": (((.05, -.012), (.18, -.090), (.33, -.190)), (.0055, .0034)),
    "rear": (((.96, .018), (.985, -.050), (.93, -.135), (.80, -.193), (.62, -.224), (.42, -.215), (.26, -.165), (.13, -.105), (.045, -.050)), (.0042, .0052)),
}
SWEEP = (15.0, 5.0, -4.0)     # degrees back
RISE = (52.0, 4.0, -44.0)     # degrees up: three blades, spread over the stroke, are what the eye keeps of two hundred beats a second
TWIST = (-16.0, -6.0, 14.0)   # leading edge down on the way down


def wing_frame(k):
    """Right wing k (1..3) at rest: columns along it, towards its front edge, out of its plane."""
    a, b, t = (np.radians(x[k - 1]) for x in (SWEEP, RISE, TWIST))
    e = V(np.cos(b) * np.cos(a), -np.cos(b) * np.sin(a), np.sin(b))
    f0 = norm(V(0, 1, 0) - e * e[1])
    n0 = np.cross(e, f0)
    f = f0 * np.cos(t) + n0 * np.sin(t)
    return np.stack([e, f, np.cross(e, f)], -1)


def wing_point(k, u, v, w=0.0):
    F = wing_frame(k)
    return HINGE + F @ (V(u, v, w) * LENGTH)


def camber(u, v):
    """The veins do not lie in one plane: the front ones stand up, the rear ones hang (in lengths of the wing)."""
    return .020 * np.sin(np.pi * np.clip(u, 0, 1)) * np.clip(1 - np.abs(v + .02) / .22, 0, 1) - .030 * u ** 2 + .010 * np.sin(v * 60) * np.clip(u * 3, 0, 1) * .3


# ---------------------------------------------------------------- what it could tear itself away from
PAPER = [V(.030, -.485, .400), V(.034, -.540, .235), V(.030, -.575, .065), V(.036, -.600, -.105)]
PAPER_W = .155
