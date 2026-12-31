"""Painted crowd character from all sides, venv: python texlook.py <id> [out.png] ["name:angle:x,y,z|Joint:dist:height:fov" ...]
Frames of clips: python texlook.py <id> [out.png] [--tile 300,330,25] --clips idle@0,10,20:35 walk@0,5,10:60 ...   (tile: width, height, field of view)"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import crowd, soft, texview  # noqa

tile = (300, 330, 25)
if "--tile" in sys.argv:
    k = sys.argv.index("--tile")
    tile = tuple(int(x) for x in sys.argv[k + 1].split(","))
    del sys.argv[k:k + 2]
look = {"--at": None, "--high": None}  # --at x,y,z: what the frames look at, --high m: height of the camera
for k in look:
    if k in sys.argv:
        i = sys.argv.index(k)
        look[k] = [float(x) for x in sys.argv[i + 1].split(",")]
        del sys.argv[i:i + 2]
cid = sys.argv[1]
out = next((x for x in sys.argv[2:] if x.endswith(".png")), "tex_%s.png" % cid)
views = [x for x in sys.argv[2:] if not x.endswith(".png")]
frames = views[views.index("--clips") + 1:] if "--clips" in views else []
if frames:
    views = []
d = crowd.load(cid)
M, J, H = texview.Model(cid, d), d["J"], d["atlas"].co[:, 2].max()
hz = 0.5 * (J["Head"][2] + H)
size = (480, 600)
if frames:
    import crowd2_anim as ca
    clips, meta, sk, _ = ca.base.fitted(cid)
    ims, lab = [], []
    for v in frames:
        nm, rest = v.split("@")
        fs, _, an = rest.partition(":")
        c = clips[nm]
        sw = getattr(ca.base, "swing_" + cid, None)
        own = sw(nm, c, sk, d) if sw else None
        for x in fs.split(","):
            k = int(x) % len(c)
            V, Mv = texview.posed(M, c, k, sk, own)
            a = np.radians(float(an or 40))
            q = 3.1 * H
            at = look["--at"] or [0, 0, H * .47]
            ims.append(texview.shot(M, (at[0] + np.sin(a) * q, at[1] + np.cos(a) * q, (look["--high"] or [H * .62])[0]), tuple(at), tile[2], tile[:2], 2, V, Mv))
            lab.append("%s %d/%d" % (nm, k, len(c) - 1))
    n = max(len(v.split("@")[1].split(":")[0].split(",")) for v in frames)
    soft.sheet(ims, n, lab).save(WORK / out)
    print({k: (v["length_s"], v.get("event_s", v.get("speed_mps", ""))) for k, v in meta.items()})
    print("look", WORK / out)
    sys.exit()
if not views:
    vs = [("front", 0, (0, 0, H * .5), 2.6 * H, H * .55, 24), ("three-quarter", 35, (0, 0, H * .5), 2.6 * H, H * .6, 24), ("side", 90, (0, 0, H * .5), 2.6 * H, H * .55, 24), ("back", 180, (0, 0, H * .5), 2.6 * H, H * .6, 24),
          ("face", 0, (0, .05, hz), .95 * H, hz + .02, 17), ("face 3/4", 40, (0, .05, hz), .95 * H, hz + .05, 17), ("chest", 12, (0, .03, J["Head"][2] * .80), 1.2 * H, J["Head"][2] * .85, 20), ("back 3/4", 205, (0, 0, J["Head"][2] * .85), 1.3 * H, J["Head"][2] * .95, 20)]
else:
    vs = []
    size = (640, 640)
    for v in views:
        nm, a, at, dist, z, fov = v.split(":")
        vs.append((nm, float(a), tuple(J[at]) if at in J else tuple(float(x) for x in at.split(",")), float(dist), float(z), float(fov)))
soft.sheet([texview.turn(M, *v, size=size) for v in vs], 4 if not views else 3, [v[0] for v in vs]).save(WORK / out)
print("look", WORK / out)
