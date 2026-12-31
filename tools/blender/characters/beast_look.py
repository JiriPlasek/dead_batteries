"""Quick pictures of creatures without Blender. venv: python beast_look.py <id> out.png [--tile w,h,fov] ["name:angle:x,y,z|Bone:dist:height:fov" ...]
Frames: python beast_look.py <id> out.png [--tile 360,300,28] [--at x,y,z] [--dist m] [--height m] --clips idle@0,10:35 run@0,3,6:90
A view of its own: idle@0:35:x,y,z:dist:height:fov;  --cols n: pictures per row"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import beast, crowd, soft, texview  # noqa


def opt(name, default, typ=float):
    if name in sys.argv:
        k = sys.argv.index(name)
        v = typ(sys.argv[k + 1])
        del sys.argv[k:k + 2]
        return v
    return default


vec = lambda s: tuple(float(x) for x in s.split(","))
tile = opt("--tile", None, vec)
at, dist, height, cols = opt("--at", None, vec), opt("--dist", None), opt("--height", None), opt("--cols", 0, int)
cid, out = sys.argv[1], sys.argv[2]
rest = sys.argv[3:]
frames = rest[rest.index("--clips") + 1:] if "--clips" in rest else []
d = crowd.load(cid)
R = d["extra"]["rig"]
M = texview.Model(cid, d)
co = M.A.co
lo, hi = co.min(0), co.max(0)
c, r = 0.5 * (lo + hi), 0.5 * np.linalg.norm(hi - lo)
if frames:
    import beast_anim as ba
    clips, meta = ba.made(cid)
    w, h, fov = tile or (360, 300, 28)
    ims, lab = [], []
    at = np.array(at if at else (c[0], c[1], c[2]))
    q = dist or 3.4 * r
    for v in frames:
        nm, _, f = v.partition("@")
        fs, an, *own = f.split(":") + ([] if ":" in f else ["40"])
        at_, q_, h_, fov_ = (np.array(vec(own[0])), float(own[1]), float(own[2]), float(own[3])) if own else (at, q, height if height is not None else at[2] + 0.45 * r, fov)
        for x in fs.split(","):
            k = int(x) % len(clips[nm])
            V, Mv = beast.posed(M, clips[nm], k)
            a = np.radians(float(an or 40))
            ims.append(texview.shot(M, (at_[0] + np.sin(a) * q_, at_[1] + np.cos(a) * q_, h_), at_, fov_, (int(w), int(h)), 2, V, Mv))
            lab.append("%s %d/%d" % (nm, k, len(clips[nm]) - 1))
    n = cols or max(len(v.split("@")[1].split(":")[0].split(",")) for v in frames)
    soft.sheet(ims, n, lab).save(WORK / out)
else:
    w, h, _ = tile or (560, 470, 0)
    if rest:
        vs = []
        for v in rest:
            nm, a, p, ds, z, fov = v.split(":")
            vs.append((nm, float(a), tuple(R.j(p)) if p in R.names else vec(p), float(ds), float(z), float(fov)))
    else:
        hd = 0.5 * (R.j("Head") + R.t("Head"))
        hr = np.linalg.norm(R.t("Head") - R.j("Head"))
        vs = [("three-quarter", 35, c, 3.0 * r, c[2] + 0.8 * r, 32), ("front", 0, c, 3.0 * r, c[2] + 0.3 * r, 32), ("side", 90, c, 3.0 * r, c[2] + 0.2 * r, 32), ("back 3/4", 215, c, 3.0 * r, c[2] + 1.2 * r, 32),
              ("head 3/4", 40, hd, 4.6 * hr, hd[2] + 0.9 * hr, 22), ("head side", 90, hd, 4.6 * hr, hd[2] + 0.1 * hr, 22), ("head front", 0, hd, 4.6 * hr, hd[2] - 0.2 * hr, 22), ("above", 180, c, 0.9 * r, c[2] + 3.0 * r, 32)]
    soft.sheet([texview.turn(M, *v, size=(int(w), int(h))) for v in vs], 4 if not rest else min(3, len(vs)), [v[0] for v in vs]).save(WORK / out)
print("look", WORK / out)
