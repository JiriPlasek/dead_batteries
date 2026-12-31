"""Shared steps for the horde characters. Geometry runs in Blender and is cached in .cache/work;
painting and export only need numpy, so looks can be tuned without rebuilding meshes."""
import json
import pickle

from .common import OUT_CROWD, WORK, np, norm, smoothstep
from . import skel

HB = skel.HERO_NAMES
HI = skel.HERO_IDX
CB = skel.CROWD_NAMES
MAP = np.zeros((len(HB), len(CB)))
for _i, _n in enumerate(HB):
    MAP[_i, CB.index(skel.hero_to_crowd(_n))] = 1.0


def bw(p, *names):
    """Summed weight of hero bones per vertex. Names may be prefixes ending in *."""
    idx = [HI[n] for n in HB if any(n == q or (q.endswith("*") and n.startswith(q[:-1])) for q in names)]
    return p.W[:, idx].sum(1)


def comp_ids(p):
    """Loose component per vertex."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    nxt = np.arange(len(p.lv)) + 1
    nxt[p.ls + p.lt - 1] = p.ls
    m = coo_matrix((np.ones(len(p.lv)), (p.lv, p.lv[nxt])), shape=(len(p.co),) * 2)
    return connected_components(m, directed=False)[1]


def drop_small(p, faces=100):
    """Without buttons and other tiny loose bits (they stay in the high-poly part for baking)."""
    c = comp_ids(p)[p.lv[p.ls]]
    n = np.bincount(c)
    return p.keep_faces(n[c] >= faces)


def select(p, fmask=None, vmask=None):
    if vmask is not None:
        fmask = np.logical_and.reduceat(np.asarray(vmask)[p.lv], p.ls)
    return p.keep_faces(fmask)


def cut(p, d):
    """Slices a mesh exactly along d = 0 and keeps the side where d < 0. d: per-vertex array or fn(co)."""
    from .part import Part
    d = np.asarray(d(p.co) if callable(d) else d, float)
    d = np.where(np.abs(d) < 1e-6, -1e-6, d)
    t = p.tris()
    lv, uv = p.lv[t], p.uv[t]
    neg = d[lv] < 0
    c = neg.sum(1)
    V, U = [lv[c == 3]], [uv[c == 3]]
    n0 = len(p.co)
    pend = []  # (corner specs) resolved after the edge vertices are numbered

    def pick(k, first):
        m = np.nonzero(c == k)[0]
        r = np.argmax(first[m], 1)
        o = (r[:, None] + np.arange(3)) % 3
        return np.take_along_axis(lv[m], o, 1), np.take_along_axis(uv[m], o[..., None], 1)
    v1, u1 = pick(1, neg)
    v2, u2 = pick(2, ~neg)
    E = np.concatenate([v1[:, [0, 1]], v1[:, [0, 2]], v2[:, [0, 1]], v2[:, [0, 2]]])
    Es = np.sort(E, 1)
    if len(Es) == 0:
        return p.keep_faces(np.minimum.reduceat(d[p.lv], p.ls) < 0) if (d > 0).any() else p
    uq, inv = np.unique(Es, axis=0, return_inverse=True)
    inv = inv.ravel() + n0
    s = (d[uq[:, 0]] / (d[uq[:, 0]] - d[uq[:, 1]]))
    mix = lambda A: A[uq[:, 0]] + (A[uq[:, 1]] - A[uq[:, 0]]) * (s[:, None] if A.ndim > 1 else s)
    n1, n2 = len(v1), len(v2)
    i01, i02, j01, j02 = inv[:n1], inv[n1:2 * n1], inv[2 * n1:2 * n1 + n2], inv[2 * n1 + n2:]

    def em(v, u, a, b):
        k = (d[v[:, a]] / (d[v[:, a]] - d[v[:, b]]))[:, None]
        return u[:, a] + (u[:, b] - u[:, a]) * k
    V.append(np.stack([v1[:, 0], i01, i02], 1))
    U.append(np.stack([u1[:, 0], em(v1, u1, 0, 1), em(v1, u1, 0, 2)], 1))
    a1, a2 = em(v2, u2, 0, 1), em(v2, u2, 0, 2)
    V += [np.stack([j01, v2[:, 1], v2[:, 2]], 1), np.stack([j01, v2[:, 2], j02], 1)]
    U += [np.stack([a1, u2[:, 1], u2[:, 2]], 1), np.stack([a1, u2[:, 2], a2], 1)]
    V, U = np.concatenate(V), np.concatenate(U)
    q = Part(p.name, np.concatenate([p.co, mix(p.co)]), np.full(len(V), 3), V.ravel(), U.reshape(-1, 2), np.concatenate([p.W, mix(p.W)]), p.mat,
             np.concatenate([p.hide, np.zeros(len(uq), bool)]), {k: np.concatenate([v, mix(v)]) for k, v in p.extra.items()})
    a, b, e = q.co[V[:, 0]], q.co[V[:, 1]], q.co[V[:, 2]]
    ok = np.linalg.norm(np.cross(b - a, e - a), axis=1) > 1e-10
    return q.keep_faces(ok)


def tear(p, fn, seed=1, freq=26, amp=0.012, bones=HB, levels=1, flare=0.004):
    """Rips a garment: fn(co) > 0 is the missing part (metres from the edge). Edges come out ragged."""
    from . import lowpoly, noise as nz
    q = p
    if levels:
        q = lowpoly.subdivide(q, bones, levels, simple=True)
    d = fn(q.co) + amp * nz.fbm(q.co, freq, 3, 0.6, seed) + amp * 0.8 * nz.fbm(q.co, freq * 3.1, 2, 0.6, seed + 1)
    n = q.vnormals()
    e = smoothstep(0.03, 0.0, np.abs(d))
    q.co = q.co + n * (flare * e * (0.5 + nz.fbm(q.co, 40, 2, 0.5, seed + 2)))[:, None]
    q.extra["edge"] = smoothstep(0.035, 0.0, -d)
    return drop_small(cut(q, d), 24)


def sphere(c, r, sq=(1, 1, 1)):
    c, sq = np.asarray(c, float), np.asarray(sq, float)
    return lambda P: r - np.linalg.norm((P - c) / sq, axis=-1)


def above(z):
    return lambda P: P[:, 2] - z


def below(z):
    return lambda P: z - P[:, 2]


def union(*f):
    return lambda P: np.max([g(P) for g in f], axis=0)


def solid_hair(p, thr=0.35, size=1024):
    """Alpha-textured hair cards without their transparent faces (the horde has no cutouts)."""
    from . import atlas
    if not p.mat.get("diffuse"):
        return p
    img = atlas.image(p.mat["diffuse"], False, size)
    if img[..., 3].min() > 0.9:
        return p
    ls = p.ls
    fu = np.add.reduceat(p.uv, ls, axis=0) / p.lt[:, None]
    a = np.zeros(len(p.lt))
    for w in (0.0, 0.55):
        for k in range(p.lt.min()):
            a += atlas.sample(img, fu * (1 - w) + p.uv[ls + k] * w)[:, 3]
    a /= 2 * p.lt.min()
    return p.keep_faces(a > thr)


def pose_fingers(parts, J, T, pose, sides, hand_rot=None):
    """Bends the fingers of the rest mesh (grips). pose: local rotations as made by anim.finger_pose."""
    from . import anim
    from .common import mat_from_q
    names, par = HB, skel.HERO_PARENT
    G = {n: np.eye(3) for n in names}
    P = {n: np.asarray(J[n], float) for n in names}
    for i, n in enumerate(names):
        q = names[par[i]] if par[i] >= 0 else None
        if q is None:
            continue
        P[n] = P[q] + G[q] @ (J[n] - J[q])
        G[n] = G[q]
        if n in pose and n.startswith(tuple(sides)):
            Rq = anim.CR[HI[q]]
            G[n] = G[q] @ Rq @ mat_from_q(pose[n]) @ anim.CR[HI[n]].T
    A = np.stack([G[n] for n in names])
    t = np.stack([P[n] - G[n] @ J[n] for n in names])
    for q in parts:
        q.co = np.einsum("nb,bij,nj->ni", q.W, A, q.co) + q.W @ t
    return {n: P[n] for n in names}


def deform(parts, J, T, fn, joints=()):
    """Applies fn(points, part or None) -> new points to all parts; listed joints move along."""
    for q in parts:
        q.co = fn(q.co, q)
    for n in joints:
        J[n] = fn(np.asarray(J[n])[None], None)[0]


def grip_frame(J, side="Right", fwd=0.078, out=0.030, up=0.0, pitch=8.0):
    """Frame of something held in a closed hand: Y = where it points, Z = towards the thumb side. Returns R, origin."""
    from . import anim
    H = anim.CR[HI[side + "Hand"]]
    x = H[:, 0] * (1 if side == "Right" else -1)  # little finger -> index finger
    a = np.radians(pitch)
    y = H[:, 1] * np.cos(a) + x * np.sin(a)
    z = norm(x - np.dot(x, y) * y)
    R = np.stack([np.cross(y, z), y, z], -1)
    return R, np.asarray(J[side + "Hand"]) + H[:, 1] * fwd + H[:, 2] * out + x * up


def save(cid, **kw):
    pickle.dump(kw, open(WORK / ("crowd_%s.pkl" % cid), "wb"), protocol=4)


def load(cid):
    return pickle.load(open(WORK / ("crowd_%s.pkl" % cid), "rb"))


def finish_geometry(cid, low, high, J, T, scales=None, smart=(), size=1024, ao_dist=0.35, notes=None, extra=None, tight=False, folded=None):
    """low: decimated parts, high: {low name: [high parts]}. Unwraps, shades, bakes AO and caches.
    folded: fn(atlas part, names) -> vertices for the occlusion alone (wings that are spread in the model but lie flat in the game)."""
    from . import lowpoly, mh
    A = lowpoly.unwrap(low, scales or {}, size, 5, smart, tight=tight)
    no, ta = lowpoly.shading(A)
    B = A
    if folded:
        B = A.copy()
        B.co = folded(A, [p.name for p in low])
    ao = lowpoly.bake_ao(B, size // 2, 32, ao_dist)
    mh.clear()
    print("%s: %d tris, %d verts, %d islands" % (cid, A.ntris(), len(A.co), A.nisl))
    save(cid, atlas=A, no=no, ta=ta, ao=ao, names=[p.name for p in low], high=high, J=J, T=T, size=size, notes=notes, extra=extra or {})


def canvas(cid):
    from . import atlas, paint
    d = load(cid)
    A = d["atlas"]
    L = atlas.Layout(A.co[A.lv], d["no"], d["ta"], A.uv, A.tris(), d["size"], 7, A.pid)
    c = paint.Canvas(L)
    c.names = d["names"]
    ao = np.kron(d["ao"], np.ones((2, 2)))
    from scipy.ndimage import gaussian_filter
    c.ao = np.clip(gaussian_filter(ao, 1.0)[L.yx], 0, 1)
    c.W = L.interp(A.W[A.lv])
    c.x = {k: L.interp(v[A.lv]) for k, v in A.extra.items()}
    c.cid, c.d, c.J, c.T = cid, d, d["J"], d["T"]
    return c


def cw(c, *names):
    idx = [HI[n] for n in HB if any(n == q or (q.endswith("*") and n.startswith(q[:-1])) for q in names)]
    return c.W[:, idx].sum(1)


def transfer_all(c, img_size=1400, tints=None, normal_strength=None):
    from . import atlas
    for name in c.names:
        hs = c.d["high"].get(name)
        if not hs:
            continue
        m = c.mask(name)
        for hp in hs[:1]:
            c.transfer(m, atlas.HighPart(hp), img_size, tint=(tints or {}).get(name),
                       normal_strength=(normal_strength or {}).get(name, 1.0))


def write_maps(c, out=OUT_CROWD, mat="body", kind="skin", double_sided=False, ao_strength=0.85, jpg=True, notes=""):
    from . import atlas
    L = c.L
    ao = np.clip(1 - (1 - c.ao) * ao_strength, 0, 1)
    # a little occlusion goes into the colour too: the horde is drawn without screen-space AO
    alb = c.alb * (0.62 + 0.38 * smoothstep(0.0, 0.75, c.ao))[:, None]
    col = L.grow(L.full(atlas.to_srgb(alb)))
    nor = L.grow(L.full(atlas.encode_normal(c.final_normal()), 0.5))
    arm = L.grow(L.full(np.stack([ao, np.clip(c.rough, 0.08, 1), np.clip(c.metal, 0, 1)], -1)))
    b = "%s_%s" % (c.cid, mat)
    f = {"diff": b + ("_diff.jpg" if jpg else "_diff.png"), "nor": b + "_nor.png", "arm": b + "_arm.jpg"}
    out.mkdir(parents=True, exist_ok=True)
    (atlas.save_jpg if jpg else atlas.save_png)(out / f["diff"], col)
    atlas.save_png(out / f["nor"], nor)
    atlas.save_jpg(out / f["arm"], arm)
    z = c.d["atlas"].co[:, 2]
    js = {"materials": {mat: {**f, "alpha": "opaque", "double_sided": double_sided, "kind": kind}},
          "height_m": round(float(z.max()), 3), "notes": notes or c.d.get("notes") or ""}
    json.dump(js, open(out / (c.cid + ".json"), "w"), indent=1)
    return col, nor, arm


def limit_weights(W, k=4):
    W = W.copy()
    if W.shape[1] > k:
        idx = np.argsort(-W, 1)[:, :k]
    else:
        idx = np.argsort(-W, 1)
    w = np.take_along_axis(W, idx, 1)
    w[w < 0.01] = 0
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    if idx.shape[1] < 4:
        idx = np.pad(idx, ((0, 0), (0, 4 - idx.shape[1])))
        w = np.pad(w, ((0, 0), (0, 4 - w.shape[1])))
    idx = np.where(w > 0, idx, 0)
    return idx, w


def primitive(A, no, ta, W, material, double_sided=False, cutout=False):
    """Splits loops into unique vertices."""
    key = np.concatenate([A.lv[:, None], np.round(no * 2000), np.round(A.uv * 200000), np.round(ta[:, 3:4])], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    t = ta.copy()
    # average tangents of merged corners
    acc = np.zeros((len(first), 3))
    np.add.at(acc, inv, ta[:, :3])
    t = np.concatenate([norm(acc), ta[first, 3:4]], 1)
    j, w = limit_weights(W[A.lv[first]])
    return dict(co=A.co[A.lv[first]], no=norm(no[first]), uv=A.uv[first], ta=t, tri=inv[A.tris()], joints=j, weights=w, material=material,
                double_sided=double_sided, cutout=cutout)


def crowd_frames(J, extra_bones=()):
    """Rest frames for the crowd skeleton of one body. extra_bones: (name, parent, position, rotation 3x3)."""
    from . import anim
    names = list(CB)
    parents = list(skel.CROWD_PARENT)
    R = [anim.CR[HI[skel.crowd_source(n)]] for n in names]
    P = [np.asarray(J[skel.crowd_source(n)], float) for n in names]
    for n, par, p, r in extra_bones:
        parents.append(names.index(par))
        names.append(n)
        R.append(np.asarray(r, float))
        P.append(np.asarray(p, float))
    return names, np.array(parents), np.stack(R), np.stack(P)


def soft(d):
    """{extra bone: share per vertex (0..1)}; extra["soft"] names the per-vertex arrays."""
    return {b: np.clip(np.asarray(d["atlas"].extra[k], float), 0, 1) for b, k in d["extra"].get("soft", {}).items()}


def export(cid, clips, out=OUT_CROWD, mat="body", double_sided=False, extra_bones=(), extra_tracks=None, W_extra=None, extra_rot=None):
    """clips: {name: anim.Clip} already fitted to this body. extra_rot(name, clip, sk, d) -> {extra bone: (n,3,3) world rotations}."""
    from . import anim, glb
    from .common import mat_from_q, q_mul, q_exp
    d = load(cid)
    A = d["atlas"]
    extra_bones = list(extra_bones) + list(d["extra"].get("bones", ()))
    names, parents, R, P = crowd_frames(d["J"], extra_bones)
    W = A.W @ MAP
    if W_extra is not None:
        W = W_extra(W, d)
    elif len(names) > W.shape[1]:
        W = np.pad(W, ((0, 0), (0, len(names) - W.shape[1])))
        for pn, bn in d["extra"].get("rigid", {}).items():  # whole parts that hang on one bone
            v = np.unique(A.lv[A.tris()][A.pid == d["names"].index(pn)])
            W[v] = 0
            W[v, names.index(bn)] = 1
        so = soft(d)  # {bone: share per vertex}: cloth that hangs partly on a bone of its own
        W *= 1 - sum(so.values(), np.zeros(len(W)))[:, None]
        for bn, k in so.items():
            W[:, names.index(bn)] += k
    sk = anim.Skeleton(d["J"])
    locked = set(d["extra"].get("locked", ()))
    w = glb.Writer(cid)
    sid = w.skeleton(names, parents, R, P)
    prim = primitive(A, d["no"], d["ta"], W, mat, double_sided)
    w.mesh(cid, [prim], sid)
    for nm, c in clips.items():
        Q, _ = c.world(sk)
        Rw = np.empty((len(c), len(names), 3, 3))
        own = extra_rot(nm, c, sk, d) if extra_rot else {}
        for i, n in enumerate(names):
            if n in own:
                Rw[:, i] = own[n]
            elif n in locked:
                Rw[:, i] = Rw[:, parents[i]] @ (R[parents[i]].T @ R[i])
            elif i < len(CB):
                s = HI[skel.crowd_source(n)]
                q = Q[:, s]
                if n.endswith("Fingers"):  # one bone stands for the whole finger: add half of the middle joint's curl
                    side = n[:-7]
                    k = HI[side + "MiddleIntermediate"]
                    from .common import q_log
                    q = q_mul(q, q_exp(q_log(q_mul(anim.q_inv(anim.REST_Q[k]), c.q[:, k])) * 0.55))
                Rw[:, i] = mat_from_q(q)
            else:
                Rw[:, i] = Rw[:, parents[i]] @ (R[parents[i]].T @ R[i])
        w.animation(nm, 30, glb.world_to_local(names, parents, Rw), glb.to_gltf(c.p))
        if extra_tracks and nm in extra_tracks:
            extra_tracks[nm](w, w.g["animations"][-1], len(c), names)
    w.save(out / (cid + ".glb"))
    return dict(tris=len(prim["tri"]), verts=len(prim["co"]), bones=len(names), clips={k: round((len(v) - 1) / 30, 2) for k, v in clips.items()})
