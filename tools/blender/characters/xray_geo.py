"""X-ray skeleton, step 2 (Blender): bash run_blender.sh xray_geo.py [intact] [broken] [body]
Reduces the bones to what a game can draw and measures how deep their hollows are. Still in the pose of the originals.
-> .cache/work/xray/low_intact.pkl, low_broken.pkl : {part name: Part}; canon.pkl: the body the bones get fitted into first."""
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import anim, bp3d as bp, hero, lowpoly, mh, props  # noqa
from lib.part import Part

OUT = WORK / "xray"
want = sys.argv[sys.argv.index("--") + 1:] or ["intact", "broken", "body"]


def ready(p):
    p.W = np.ones((len(p.co), 1))
    p.uv = np.zeros((len(p.lv), 2)) if p.uv is None else p.uv
    return p


def low(p, tris, imp=None):
    q = lowpoly.decimate(ready(p), tris, ["b"], imp)
    q.extra = {k: np.asarray(v, float) for k, v in q.extra.items()}
    return q


def occlusion(parts, reach, rays=40, seed=2):
    """How much of the sky each vertex sees past the bones of the same group."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    co, tr, n = [], [], 0
    for p in parts:
        co.append(p.co)
        tr.append(p.lv[p.tris()] + n)
        n += len(p.co)
    tree = BVHTree.FromPolygons(np.concatenate(co).tolist(), np.concatenate(tr).tolist())
    g = np.random.default_rng(seed).random((rays, 2))
    g[:, 0] = (np.arange(rays) + g[:, 0]) / rays
    for p in parts:
        N = p.vnormals()
        T = norm(np.cross(N, np.where(np.abs(N[:, 2:3]) < 0.8, [[0, 0, 1.0]], [[1.0, 0, 0]])))
        B = np.cross(N, T)
        r, z, a = np.sqrt(g[:, 0]), np.sqrt(1 - g[:, 0]), 2 * np.pi * g[:, 1]
        free = np.zeros(len(p.co))
        for x, y, w in zip(r * np.cos(a), r * np.sin(a), z):
            D = T * x + B * y + N * w
            O = p.co + N * 0.0004 + D * 0.0002
            for i in range(len(O)):
                h = tree.ray_cast(Vector(O[i]), Vector(D[i]), reach)
                free[i] += 1.0 if h[0] is None else (h[3] / reach) ** 1.0
        p.extra["ao"] = free / rays


def intact():
    P = {}
    P["skull"] = low(pickle.load(open(OUT / "skull.pkl", "rb")), 7600)
    P["mandible"] = low(bp.bone("mandible"), 1500)
    P["hyoid"] = low(bp.bone("hyoid"), 160)
    T = bp.teeth()
    for k in np.unique(T.extra["el"]):
        m = T.extra["el"] == k
        q = T.keep_faces(m[T.lv[T.ls]])
        P["tooth_%02d" % k] = low(q, 110)
    for i in range(3):
        P["sternum_%d" % i] = low(bp.bone("sternum", k=i), (170, 420, 90)[i])
    for s in "lr":
        for i in range(12):
            P["rib_%s_%02d" % (s, i + 1)] = low(bp.part(bp.L["ribs_" + s][i]), 330 if i < 10 else 180)
        for i in range(7):
            P["cart_%s_%d" % (s, i)] = low(bp.part(bp.L["cart_" + s][i]), 130)
        P["hip_" + s] = low(bp.part(bp.L["hip_" + s]), 1150)
    for i in range(24):
        P["vert_%02d" % i] = low(bp.bone("vertebrae", k=i), 330 if i < 7 else 400)
    for i in range(23):
        P["disc_%02d" % i] = low(bp.bone("discs", k=i), 56)
    P["sacrum"] = low(bp.bone("sacrum"), 850)
    for n, t in (("clavicle", 260), ("scapula", 800), ("humerus", 760), ("radius", 460), ("ulna", 480), ("femur", 960), ("tibia", 720), ("fibula", 330), ("patella", 150)):
        P[n] = low(bp.bone(n), t)
    for i in range(8):
        P["carpal_%d" % i] = low(bp.bone("carpals", k=i), 90)
    for i in range(5):
        P["mc_%d" % i] = low(bp.bone("metacarpals", k=i), 130)
        for j, n in enumerate(("prox", "mid", "dist")):
            if bp.L[n][i] != ".":
                P["ph%d_%d" % (j, i)] = low(bp.bone(n, k=i), (110, 90, 76)[j])
    for i in range(7):
        P["tarsal_%d" % i] = low(bp.bone("tarsals", k=i), (260, 300, 150, 120, 100, 110, 150)[i])
    for i in range(5):
        P["mt_%d" % i] = low(bp.bone("metatarsals", k=i), 130)
        for j, n in enumerate(("toe1", "toe2", "toe3")):
            if bp.L[n][i] != ".":
                P["toe%d_%d" % (j, i)] = low(bp.bone(n, k=i), (90, 60, 60)[j])
    print("intact:", sum(p.ntris() for p in P.values()), "triangles in", len(P), "bones", flush=True)
    G = dict(skull=(["skull"], 0.045), jaw=(["mandible"], 0.03), sp=(["vert_", "disc_", "hyoid", "sacrum", "hip_"], 0.030), rib=(["rib_", "cart_", "sternum_"], 0.030), sc=(["clavicle", "scapula"], 0.03),
             arm=(["humerus"], 0.02), fore=(["radius", "ulna"], 0.02), hand=(["carpal", "mc_", "ph"], 0.010), leg=(["femur"], 0.02), shin=(["tibia", "fibula", "patella"], 0.02), foot=(["tarsal", "mt_", "toe"], 0.016), teeth=(["tooth_"], 0.006))
    for k, (st, reach) in G.items():
        occlusion([p for n, p in P.items() if n.startswith(tuple(st))], reach)
    pickle.dump(P, open(OUT / "low_intact.pkl", "wb"), protocol=4)


def kabsch(A, B):
    """Rigid motion that takes A to B."""
    a, b = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - a).T @ (B - b))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return R, b - R @ a


def broken():
    P, moves = {}, {}
    for n, t in (("humerus_broken", 2300), ("forearm_broken", 3000), ("femur_broken", 2500), ("shin_broken", 3300), ("ribs_broken", 3200), ("jaw_broken", 2900), ("skull_broken", 10500)):
        d = pickle.load(open(OUT / (n + ".pkl"), "rb"))
        pc = d.extra["pc"].astype(int)
        C = np.stack([d.extra[k] for k in ("cx", "cy", "cz")], -1)
        M = {int(k): kabsch(d.co[pc == k], C[pc == k]) for k in np.unique(pc)}  # back to where the piece came from
        err = max(np.abs(d.co[pc == k] @ R.T + s - C[pc == k]).max() for k, (R, s) in M.items())
        fresh = np.maximum(d.extra["cut"], d.extra["mar"])
        # keep the detail where it broke
        from scipy.spatial import cKDTree
        near = cKDTree(d.co[fresh > 0.5]).query(d.co, distance_upper_bound=0.05)[0]
        imp = np.exp(-(np.minimum(near, 0.05) / 0.006) ** 2) * (0.55 if n != "skull_broken" else 0.35)
        q = low(d, t, imp)
        q.extra["pc"] = np.round(q.extra["pc"])
        p1 = q.extra["pc"].astype(int)
        c = np.zeros_like(q.co)
        for k, (R, s) in M.items():
            c[p1 == k] = q.co[p1 == k] @ R.T + s
        q.extra["cx"], q.extra["cy"], q.extra["cz"] = c.T
        P[n], moves[n] = q, M
        print("  %s %d triangles, %d pieces, rigid within %.4f mm, %d fresh vertices" % (n, q.ntris(), len(M), err * 1000, (q.extra["cut"] > 0.5).sum()), flush=True)
        occlusion([q], 0.045 if n == "skull_broken" else 0.02, 32)
    pickle.dump((P, moves), open(OUT / "low_broken.pkl", "wb"), protocol=4)


def body():
    mh.init()
    h = mh.Human(gender=.75, age=.5, muscle=.55, weight=.5)
    S = pack("makehuman_system_assets")
    h.wear(S / "eyes/low-poly/low-poly.mhclo", "Eyes", "eyes")
    h.wear(S / "teeth/teeth_base/teeth_base.mhclo", "Teeth", "teeth")
    P, J, T = h.parts()
    J, T, R = mh.to_canonical_rest(P, J, T)
    for s, sg in (("Left", -1), ("Right", 1)):
        J[s + "Eye"], _ = hero.sphere_fit(P["eyes"].co[P["eyes"].co[:, 0] * sg > 0])
    print("joints against the library's: %.2f mm" % (max(np.abs(np.asarray(J[n]) - anim.CJ[anim.I[n]]).max() for n in anim.N if "Eye" not in n) * 1000))
    pickle.dump(dict(body=P["body"], teeth=P["teeth"], J=J, T=T), open(OUT / "canon.pkl", "wb"), protocol=4)


for w in want:
    t0 = time.time()
    print("==", w, flush=True)
    globals()[w]()
    print("  %.0fs" % (time.time() - t0), flush=True)
