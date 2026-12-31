"""Picture and export of the simple bodies (venv): python far_paint.py ron [...]  ->  humans/<id>_far.glb, .json, _diff.jpg, _nor.png, _arm.jpg
Every texel looks at the finished person from outside; what it sees (skin, cloth, strands, buttons, pearls) becomes the picture."""
import json
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib.common import *  # noqa
from lib import anim, atlas, crowd, glb, hero, skel, trace  # noqa
from lib.part import Part
from scipy.ndimage import gaussian_filter

B, HI = skel.HERO_NAMES, skel.HERO_IDX
MATS = ("skin", "eyes", "teeth", "cloth", "hair")
SIZE, SS = 1024, 2
# how far outside and inside of the simple surface the real one is looked for, metres
REACH = {"head": (.009, .014), "hands": (.004, .008), "hair": (.011, .022), "eyes": (.004, .005), "teeth": (.008, .008), "glasses": (.004, .005), "lanyard": (.005, .008), "badge": (.006, .008)}
CLOTH = (.012, .018)
APART = ("glasses", "lanyard", "badge")
ONLY_PAINTED = ("pearls", "chain", "cross", "fob")


class Source:
    """The finished person: triangles of all materials, and their pictures."""

    def __init__(self, cid):
        f = hero.finished(cid)
        js = json.load(open(OUT_HUMANS / (cid + ".json")))["materials"]
        d = pickle.load(open(WORK / ("hero_%s.pkl" % cid), "rb"))["groups"]["cloth"]
        co, no, ta, tri, uv, mat, n = [], [], [], [], [], [], 0
        self.piece = []
        for k, m in enumerate(MATS):
            for p in f[m]:
                co.append(p["co"]); no.append(p["no"]); ta.append(p["ta"]); tri.append(p["tri"] + n); uv.append(p["uv"][p["tri"]])
                mat.append(np.full(len(p["tri"]), k))
                n += len(p["co"])
                self.piece += [d["names"][i] for i in d["atlas"].pid] if m == "cloth" else [m] * len(p["tri"])
        self.co, self.no, self.ta, self.tri, self.uv, self.mat = [np.concatenate(x) for x in (co, no, ta, tri, uv, mat)]
        self.piece = np.array(self.piece)
        assert len(self.piece) == len(self.tri)
        img = lambda f_, srgb: atlas.image(OUT_HUMANS / f_, srgb)
        self.tex = [(img(js[m]["diff"], True), img(js[m]["nor"], False), img(js[m]["arm"], False)) for m in MATS]
        self.scene = trace.Scene(self.co, self.tri, self.uv, self.mat, [False, False, False, False, True], self.tex[4][0][..., 3], 4)
        self.near = {}

    def look(self, P, N, out, inn, pieces):
        """What a look at P from outside meets first: triangle and place in it. Where there is nothing: the nearest thing there is."""
        ok = np.isin(self.piece, pieces)
        self.scene.skip = ~ok
        i, b, _ = self.scene.shoot(P + N * out, -N, out + inn)
        miss = np.nonzero(i < 0)[0]
        if len(miss) and pieces == ["hair"]:  # between the strands: what is beside it
            from scipy.spatial import cKDTree
            hit = np.nonzero(i >= 0)[0]
            j = hit[cKDTree(P[hit]).query(P[miss], workers=-1)[1]]
            i[miss], b[miss] = i[j], b[j]
        elif len(miss):
            key = tuple(sorted(pieces))
            if key not in self.near:
                t = np.nonzero(ok & (self.mat != 4))[0] if (ok & (self.mat != 4)).any() else np.nonzero(ok)[0]
                self.near[key] = (t, atlas.HighPart(Part("x", self.co, np.full(len(t), 3), self.tri[t].ravel(), None, np.zeros((len(self.co), 1)))))
            t, H = self.near[key]
            j, w, _ = H.lookup(P[miss], N[miss], 14, 0.02)
            i[miss], b[miss] = t[j], w
        return i, b, len(miss)

    def shade(self, i, b, D):
        """Colour (linear), occlusion/roughness/metal and normal (world) at those places. D: where the look goes."""
        uv = np.einsum("nkc,nk->nc", self.uv[i], b)
        v = self.tri[i]
        n = norm(np.einsum("nkc,nk->nc", self.no[v], b))
        t = np.einsum("nkc,nk->nc", self.ta[v][..., :3], b)
        t = norm(t - np.sum(t * n, -1, keepdims=True) * n)
        bt = np.cross(n, t) * self.ta[v[:, 0], 3:4]
        col, arm, nr = np.zeros((len(i), 3)), np.zeros((len(i), 3)), np.zeros((len(i), 3))
        for k in range(len(MATS)):
            m = self.mat[i] == k
            if not m.any():
                continue
            C, Q, R = self.tex[k]
            col[m] = atlas.sample(C, uv[m])[:, :3]
            arm[m] = atlas.sample(R, uv[m])[:, :3]
            q = atlas.sample(Q, uv[m])[:, :3] * 2 - 1
            nr[m] = q
        w = norm(t * nr[:, :1] + bt * nr[:, 1:2] + n * nr[:, 2:3])
        back = np.sum(w * D, -1) > 0  # strands seen from behind
        w[back] -= 2 * np.sum(w[back] * D[back], -1, keepdims=True) * D[back]
        return col, arm, w


def paint(cid):
    d = pickle.load(open(WORK / ("far_%s.pkl" % cid), "rb"))
    A, names = d["atlas"], d["names"]
    L = atlas.Layout(A.co[A.lv], d["no"], d["ta"], A.uv, A.tris(), SIZE * SS, 6 * SS, A.pid)
    S = Source(cid)
    cloth = [p for p in np.unique(S.piece) if p not in MATS]
    col, arm, nor = np.zeros((len(L.t), 3)), np.zeros((len(L.t), 3)), np.zeros((len(L.t), 3))
    say = []
    for k, n in enumerate(names):
        m = np.nonzero(L.part == k)[0]
        if n == "head":
            src = ["skin", "hair"] + [p for p in cloth if p in ONLY_PAINTED]
        elif n == "hands":
            src = ["skin"]
        elif n == "hair":
            src = ["hair"]
        elif n in ("eyes", "teeth"):
            src = [n]
        elif n in APART:
            src = [n]
        else:
            src = [p for p in cloth if p not in APART]
        i, b, lost = S.look(L.P[m], L.N[m], *REACH.get(n, CLOTH), src)
        col[m], arm[m], nor[m] = S.shade(i, b, -L.N[m])
        say.append("%s %.0f%%" % (n, 100 * lost / max(len(m), 1)))
    print("  not met from outside:", " ".join(say))
    if "hair" in names:  # a body of hair has no gaps to look through: a little darker towards its inside and rougher
        m = L.part == names.index("hair")
        arm[m, 1] = np.clip(arm[m, 1] + 0.08, 0, 1)
        blur = lambda v, s: L.blur(np.where((L.part == names.index("hair")).reshape(-1, 1), v, 0), s) / np.maximum(L.blur((L.part == names.index("hair")).astype(float), s), 1e-3).reshape(-1, 1)
        col[m] = 0.35 * col[m] + 0.65 * blur(col, 2.2)[m]
        arm[m] = blur(arm, 3.0)[m]
        nor[m] = norm(0.4 * nor[m] + 0.6 * blur(nor, 2.2)[m])
    # into the tangent space of the simple body
    nt = np.stack([np.sum(nor * L.T, -1), np.sum(nor * L.Bt, -1), np.sum(nor * L.N, -1)], -1)
    if "hair" in names:
        nt[L.part == names.index("hair"), :2] *= 0.6
    nt[:, 2] = np.maximum(nt[:, 2], 0.25)
    nt = norm(nt)
    # occlusion goes into the colour a little: out there nothing darkens the folds
    col = col * (0.80 + 0.20 * smoothstep(0.0, 0.8, arm[:, 0]))[:, None]

    def small(v, fill=0.0):
        """Two by two texels become one, only what is on the body counts."""
        f, w = L.full(v), L.mask.astype(np.float32)[..., None]
        q = (f * w).reshape(SIZE, SS, SIZE, SS, -1).sum((1, 3))
        c = w.reshape(SIZE, SS, SIZE, SS, 1).sum((1, 3))
        return np.where(c > 0, q / np.maximum(c, 1e-6), fill)
    from scipy.ndimage import distance_transform_edt
    has = L.mask.reshape(SIZE, SS, SIZE, SS).any((1, 3))
    ix = distance_transform_edt(~has, return_distances=False, return_indices=True)
    grow = lambda a: a[ix[0], ix[1]]
    c, r, q = grow(small(col)), grow(small(arm)), grow(small(nt))
    long_ = np.linalg.norm(q, axis=-1)  # where normals disagree inside a texel the surface is rougher
    r[..., 1] = np.clip(np.sqrt(np.clip(r[..., 1] ** 2 + 0.35 * (1 - np.clip(long_, 0, 1)), 0, 1)), 0.05, 1)
    b = cid + "_far"
    f = {"diff": b + "_diff.jpg", "nor": b + "_nor.png", "arm": b + "_arm.jpg"}
    atlas.save_jpg(OUT_HUMANS / f["diff"], atlas.to_srgb(c), 93)
    atlas.save_png(OUT_HUMANS / f["nor"], atlas.encode_normal(norm(q)))
    atlas.save_jpg(OUT_HUMANS / f["arm"], r, 90)
    # the body
    R_ = np.stack([anim.CR[HI[n]] for n in B])
    P_ = np.stack([np.asarray(d["J"][n], float) for n in B])
    w = glb.Writer("rig")
    sid = w.skeleton(list(B), list(skel.HERO_PARENT), R_, P_)
    p = crowd.primitive(A, d["no"], d["ta"], A.W, "body", True)
    shapes = sorted(hero.MORPHS)
    p["morphs"] = [(k, *hero._offsets(p, A, k)) for k in shapes]
    w.mesh(b, [p], sid)
    w.save(OUT_HUMANS / (b + ".glb"))
    big = json.load(open(OUT_HUMANS / (cid + ".json")))
    js = {"materials": {"body": {**f, "alpha": "opaque", "double_sided": True, "kind": "cloth"}}, "height_m": round(float(A.co[:, 2].max()), 3), "hips_height_m": big["hips_height_m"], "motion_scale": big["motion_scale"],
          "notes": "%s for far away: one mesh, one material, the same skeleton, clips, motion_scale and blend shapes as %s.glb. Glasses, hair and hat are part of the mesh, nothing is transparent." % (cid, cid),
          "bones": len(B), "triangles": len(p["tri"]), "blend_shapes": shapes}
    json.dump(js, open(OUT_HUMANS / (b + ".json"), "w"), indent=1)
    kb = {k: round((OUT_HUMANS / v).stat().st_size / 1024) for k, v in f.items()}
    print("%s: %d triangles, %d vertices, %.2f m, glb %d KB, pictures %s KB" % (b, len(p["tri"]), len(p["co"]), js["height_m"], (OUT_HUMANS / (b + ".glb")).stat().st_size / 1024, kb))
    assert len(p["tri"]) <= 6000


if __name__ == "__main__":
    for i in sys.argv[1:] or "ron denise father_mike kev svetlana terry marcus pat dale".split():
        t0 = time.time()
        paint(i)
        print(i, "far version painted in %.0fs" % (time.time() - t0), flush=True)
