"""Toe-pincher coffin, head end at -Y, foot at +Y. Shared by the projectile and the coffin module."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gunkit import *  # noqa: E402,F403
import gunkit as gk  # noqa: E402


def hexa(ln, head, sh, foot, at=0.29, grow=0.0):
    """Outline seen from above: head, shoulders, foot."""
    y0, y1 = -ln / 2, ln / 2
    p = np.array([(-foot / 2, y1), (-sh / 2, y0 + ln * at), (-head / 2, y0), (head / 2, y0), (sh / 2, y0 + ln * at), (foot / 2, y1)])
    return ccw(p) if not grow else np.asarray(inset2(ccw(p), -grow))


def coffin(ln=1.6, head=0.30, sh=0.60, foot=0.27, h=0.30, t=0.030, wood="wood", metal="brass", detail=1):
    """Returns box, lid and the hinge edge (origin for the lid). Bottom at z = 0."""
    out = hexa(ln, head, sh, foot)
    inn = np.asarray(inset2(out, t))
    n = len(out)
    g = []
    q = ln / 1.6
    # plinth, walls, moulding under the rim
    g.append(zplate(np.asarray(inset2(out, -0.012 * q)), 0, 0.034 * q, 0.006 * q, mat=wood))
    g.append(zplate(out, 0.030 * q, h, 0.003 * q, [inn], mat=wood))
    g.append(zplate(np.asarray(inset2(out, -0.010 * q)), h - 0.040 * q, h - 0.020 * q, 0.006 * q, [np.asarray(inset2(out, 0.004))], mat=wood))
    # quilted lining and a pillow
    lin = np.asarray(inset2(out, t + 0.002))
    g.append(zplate(lin, 0.034 * q, 0.080 * q, 0, mat="fabric", wear=-1))
    y = -ln / 2
    g.append(gk.limb(gk.round_ends([((-0.090 * q, y + 0.170 * q, 0.110 * q), 0.16 * q, 0.070 * q, 2.4), ((0.090 * q, y + 0.170 * q, 0.110 * q), 0.16 * q, 0.070 * q, 2.4)], 0.35, 2), 10, "white", up=(0, 1, 0), ang=80, wear=-1))
    # swing handles, two a side plus one at the foot
    c = np.asarray(out)
    for i in range(n):
        a, b = c[i], c[(i + 1) % n]
        d = b - a
        w = np.linalg.norm(d)
        if w < 0.8 * q:
            continue
        d = d / w
        nr = np.array((d[1], -d[0]))
        if nr @ (a + b) < 0:
            nr = -nr
        for f in ((0.24, 0.76) if w > 0.9 * q else (0.5,)):
            m = a + d * w * f
            z = h * 0.52
            for s in (-1, 1):
                pp = m + d * s * 0.070 * q
                g.append(place(lathe([(0.024 * q, 0), (0.024 * q, 0.005 * q), (0.013 * q, 0.012 * q), (0.011 * q, 0.026 * q), (0, 0.030 * q)], 8, metal, caps=NO, ang=40), (pp[0], pp[1], z), (nr[0], nr[1], 0)))
            pts = []
            for u, o, dz in ((-0.070, 0.020, 0), (-0.066, 0.034, -0.030), (-0.040, 0.040, -0.048), (0.040, 0.040, -0.048), (0.066, 0.034, -0.030), (0.070, 0.020, 0)):
                e = m + d * u * q + nr * o * q
                pts.append((e[0], e[1], z + dz * q))
            g.append(tube(pts, 0.0085 * q, 6, mat=metal, wear=1))
    box_ = join(g)
    # lid: stepped with a raised hexagon, cross and plate
    o1 = np.asarray(inset2(out, -0.016 * q))
    l = [zplate(o1, h + 0.001, h + 0.026 * q, 0.006 * q, mat=wood)]
    l.append(zplate(np.asarray(inset2(out, 0.034 * q)), h + 0.022 * q, h + 0.050 * q, 0.012 * q, mat=wood))
    zt = h + 0.050 * q
    # cross
    cy = -ln * 0.06
    w, a, b, up = 0.021 * q, 0.090 * q, 0.290 * q, 0.110 * q
    cr = [(-w, cy - b * 0.45), (w, cy - b * 0.45)]
    y0, y1, yb = cy - up * 1.35, cy + b, cy
    cr = [(-w, y1), (-w, yb + w), (-a, yb + w), (-a, yb - w), (-w, yb - w), (-w, y0), (w, y0), (w, yb - w), (a, yb - w), (a, yb + w), (w, yb + w), (w, y1)]
    l.append(zplate(ccw(np.array(cr)), zt - 0.001, zt + 0.011 * q, 0.0035 * q, mat=metal))
    # name plate at the foot
    py = ln * 0.345
    l.append(zplate(rounded([(-0.070 * q, py - 0.032 * q), (0.070 * q, py - 0.032 * q), (0.070 * q, py + 0.032 * q), (-0.070 * q, py + 0.032 * q)], 0.012 * q, 2), zt - 0.001, zt + 0.005 * q, 0.001 * q, mat=metal))
    if detail:
        tx = fit(gk.text("NEXT", 1.0, 0.001, "trim", 1, 0.0, "CENTER", CAPS).filter(lambda c_, n_: n_[2] > 0.5), w=0.105 * q, h=0.040 * q).wear(-1)
        tx.v[:, 2] = zt + 0.0062 * q
        l.append(tx.rot("z", 180).move(0, py, 0))
    # thumb screws
    for i in range(n):
        a_, b_ = c[i], c[(i + 1) % n]
        for f in ((0.5,) if np.linalg.norm(b_ - a_) < 0.7 * q else (0.18, 0.82)):
            p = (a_ + (b_ - a_) * f) * 0.985
            l.append(lathe([(0.012 * q, 0), (0.012 * q, 0.004 * q), (0.006 * q, 0.008 * q), (0, 0.009 * q)], 7, metal, caps=NO, ang=40).move(p[0], p[1], h + 0.026 * q))
    lid = join(l)
    hinge = (-(sh + foot) / 4 - 0.0, ln * 0.15, h)
    return box_, lid, np.array(hinge)
