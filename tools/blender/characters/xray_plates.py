"""X-ray plates: the bones inside dressed players, in clips, as the game puts them together (venv): python -I xray_plates.py"""
import pathlib
import pickle
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import anim, crowd, raster
from lib.anim import CJ, CR, I, N
import hero_anim as H

D = pickle.load(open(WORK / "xray" / "built.pkl", "rb"))


def skin(X, W, bind, Q, P):
    j, w = crowd.limit_weights(W)
    R = mat_from_q(Q)
    loc = np.einsum("nkji,nkj->nki", CR[j], X[:, None] - bind[j])
    return np.einsum("nk,nkij,nkj->ni", w, R[j], loc) + np.einsum("nk,nki->ni", w, P[j])


def plate(who, clip, f, ang, swap=(), size=(400, 560)):
    d, J = pickle.load(open(WORK / ("hero_%s.pkl" % who), "rb")), D["J"][who]
    sk, K = anim.Skeleton({n: J[i] for i, n in enumerate(N)}), J[I["Hips"], 2] / CJ[I["Hips"], 2]
    c = H.clean(clip, H.CLIPS[clip]())[0].c
    Q, P = sk.fk(c.q[f:f + 1], c.p[f:f + 1] * K)
    ms, all_ = [], []
    for g, x in d["groups"].items():
        A = x["atlas"]
        ms.append((skin(A.co, A.W, J, Q[0], P[0]), A.lv[A.tris()], np.array([0.035, 0.055, 0.075])))
        all_.append(ms[-1][0])
    for k, m in D["meshes"].items():
        b = k[:-7] if k.endswith("_broken") else k
        if (b in swap) != k.endswith("_broken"):
            continue
        X = m["co"] + m["morphs"]["fit_" + who]
        ms.append((skin(X, m["W"], CJ, Q[0], P[0]), m["tri"], np.array([1.0, 0.62, 0.52]) if b in swap else np.array([0.72, 0.88, 1.0])))
    q = np.concatenate(all_)
    e = np.radians(ang)
    r = np.array([np.cos(e), np.sin(e), 0])
    u, z = q @ r, q[:, 2]
    ctr = 0.5 * (u.min() + u.max()) * r + np.array([0, 0, 0.5 * (z.min() + z.max())])
    return raster.picture(ms, (-np.sin(e), np.cos(e), 0.0), centre=ctr, width=max(np.ptp(u) * 1.06, np.ptp(z) * 1.06 * size[0] / size[1]), size=size, mode="xray")


if __name__ == "__main__":
    ims = [plate("ron", "cross_r", 8, 70), plate("pat", "heavy_release", 7, 60), plate("kev", "hit_head_r", 4, 20, ("jaw",)), plate("marcus", "hit_body", 8, 55, ("ribcage",))]
    print(raster.sheet(ims, 4, WORK / "xray" / "plates.png", pad=2))
