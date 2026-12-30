"""Landmarks of a MakeHuman head and masks built from them. Works on any points (vertices or texels)."""
from .common import np, norm, smoothstep
from .crowd import bw

import numba as nb


@nb.njit(cache=True, parallel=True)
def _blob(P, cx, cy, cz, sx, sy, sz):
    o = np.empty(len(P))
    for i in nb.prange(len(P)):
        d = ((P[i, 0] - cx) * sx) ** 2 + ((P[i, 1] - cy) * sy) ** 2 + ((P[i, 2] - cz) * sz) ** 2
        o[i] = np.exp(-1.6 * d) if d < 9 else 0.0
    return o


def marks(b, J):
    """b: the whole body Part in rest pose."""
    co = b.co
    head = bw(b, "Head", "Jaw", "LeftEye", "RightEye") > 0.5
    eL, eR = J["LeftEye"], J["RightEye"]
    ez, ey = 0.5 * (eL[2] + eR[2]), 0.5 * (eL[1] + eR[1])
    lips = b.extra["g_lips"] > 0.5
    L = co[lips]
    out = L[L[:, 1] > L[:, 1].max() - 0.022]  # without the inside of the mouth
    cl, cr = out[np.argmin(out[:, 0])], out[np.argmax(out[:, 0])]
    mz = 0.5 * (cl[2] + cr[2])
    lt, lb = out[:, 2].max(), out[:, 2].min()
    col = head & (np.abs(co[:, 0]) < 0.007)
    q = co[head & (np.abs(co[:, 0]) < 0.012) & (co[:, 2] > lt) & (co[:, 2] < ez - 0.01)]
    tip = q[np.argmax(q[:, 1])]
    q = co[col & (co[:, 2] > lt - 0.001) & (co[:, 2] < tip[2]) & (co[:, 1] > tip[1] - 0.035)]
    sub = q[np.argmin(q[:, 1])] if len(q) else np.array([0, tip[1] - 0.012, tip[2] - 0.01])
    q = co[col & (co[:, 2] < lb - 0.008) & (co[:, 2] > lb - 0.055) & (co[:, 1] > out[:, 1].mean() - 0.05)]
    chin = q[np.argmax(q[:, 1])]
    q = co[col & (co[:, 1] > chin[1] - 0.030) & (co[:, 2] < chin[2]) & (co[:, 2] > chin[2] - 0.05)]
    ment = q[np.argmin(q[:, 2])] if len(q) else chin - [0, 0.01, 0.02]
    M = dict(eye={"L": eL, "R": eR}, ez=ez, ey=ey, mouth=np.array([0, out[:, 1].max(), mz]), cl=cl, cr=cr, lip_top=lt, lip_low=lb, nose=tip, sub=sub, chin=chin, ment=ment,
             head=J["Head"], half=0.5 * (cr[0] - cl[0]))
    ears = b.extra["g_ears"] > 0.5
    for s, sg in (("L", -1), ("R", 1)):
        e = co[ears & (co[:, 0] * sg > 0)]
        M["ear" + s] = dict(c=e.mean(0), top=e[:, 2].max(), low=e[:, 2].min(), front=e[:, 1].max(), out=np.abs(e[:, 0]).max())
    h = co[head]
    M["top"] = h[:, 2].max()
    M["back"] = h[:, 1].min()
    M["ear_front"] = 0.5 * (M["earL"]["front"] + M["earR"]["front"])
    M["ear_mid"] = 0.5 * (M["earL"]["c"][2] + M["earR"]["c"][2])
    M["ear_low"] = 0.5 * (M["earL"]["low"] + M["earR"]["low"])
    M["ear_top"] = 0.5 * (M["earL"]["top"] + M["earR"]["top"])
    # forehead line: where the scalp group begins in the middle
    sc = co[(b.extra["g_scalp"] > 0.5) & (np.abs(co[:, 0]) < 0.02) & (co[:, 1] > ey - 0.06)]
    M["hairline"] = sc[np.argmin(sc[:, 2])] if len(sc) else np.array([0, ey, ez + 0.075])
    return M


def along(P, M):
    """0 at the front of the mouth .. 1 at the ear."""
    y0, y1 = M["mouth"][1] - 0.012, M["ear_front"] + 0.004
    return np.clip((y0 - P[:, 1]) / (y0 - y1), 0, 1)


def beard(P, M, cheek=0.0, low=0.0, sideburn=1.0, soft=0.006, tache=True):
    """Where a full beard grows, 0..1. cheek/low raise the upper / lower the lower edge (metres)."""
    u = along(P, M)
    ax = np.abs(P[:, 0])
    zu = np.interp(u, [0, 0.12, 0.35, 0.62, 0.84, 1.0], [M["sub"][2] - 0.001, M["mouth"][2] + 0.012, M["mouth"][2] + 0.004, M["mouth"][2] + 0.016,
                                                        M["ear_low"] + 0.030, M["ear_mid"] + 0.012 * sideburn]) + cheek
    zj = np.interp(u, [0, 0.3, 0.7, 1.0], [M["ment"][2], M["ment"][2] + 0.002, M["ment"][2] + 0.014, M["ear_low"] - 0.028])
    zl = zj - np.interp(u, [0, 0.4, 1.0], [0.030, 0.026, 0.004]) - low
    m = smoothstep(0, soft, zu - P[:, 2]) * smoothstep(0, soft, P[:, 2] - zl)
    # in front the moustache is only as wide as the mouth
    side = smoothstep(M["half"] + 0.020, M["half"] + 0.008, ax)
    up = smoothstep(M["mouth"][2] + 0.002, M["mouth"][2] + 0.008, P[:, 2]) * (u < 0.30)
    m = m * (1 - up * (1 - side))
    if not tache:
        m = m * (1 - smoothstep(M["mouth"][2] - 0.004, M["mouth"][2] + 0.004, P[:, 2]) * (u < 0.30))
    m = m * smoothstep(M["ear_front"] - 0.012, M["ear_front"] - 0.004, P[:, 1])
    return m * (P[:, 1] > M["ear_front"] - 0.02)


def near(P, c, r, sq=(1, 1, 1)):
    """Soft blob, 1 in the middle."""
    k = 1.0 / (np.asarray(sq, float) * r)
    return _blob(np.ascontiguousarray(P, dtype=np.float64), float(c[0]), float(c[1]), float(c[2]), k[0], k[1], k[2])


def both(P, c, r, sq=(1, 1, 1)):
    c = np.asarray(c, float)
    return np.maximum(near(P, c, r, sq), near(P, c * [-1, 1, 1], r, sq))
