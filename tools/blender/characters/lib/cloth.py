"""Lets garments hang on a body with Blender's cloth solver, so that folds are real geometry."""
import time

import bpy
import numpy as np

from . import lowpoly, mh
from .common import norm, smoothstep
from .crowd import comp_ids
from .part import Part


def boundary(p):
    """Boolean per vertex: lies on an open edge."""
    nxt = np.arange(len(p.lv)) + 1
    nxt[p.ls + p.lt - 1] = p.ls
    e = np.sort(np.stack([p.lv, p.lv[nxt]], -1), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    b = np.zeros(len(p.co), bool)
    b[u[c == 1].ravel()] = True
    return b


def weld(p, d=0.0004, seam=0.004, minimum=60):
    """Sews panels together: merges doubles, and open edges of bigger pieces that lie within `seam` of each other."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    n = len(p.co)
    pr = cKDTree(p.co).query_pairs(d, output_type="ndarray")
    comp = comp_ids(p)
    fc = np.bincount(comp[p.lv[p.ls]], minlength=comp.max() + 1)
    b = np.nonzero(boundary(p) & (fc[comp] >= minimum))[0]
    if seam and len(b):
        t = cKDTree(p.co[b])
        dd, j = t.query(p.co[b], k=8, distance_upper_bound=seam)
        out = []
        for i in range(len(b)):
            for k in range(1, 8):
                if np.isfinite(dd[i, k]) and comp[b[i]] != comp[b[j[i, k]]]:
                    out.append((b[i], b[j[i, k]]))
                    break
        if out:
            pr = np.concatenate([pr, np.array(out)]) if len(pr) else np.array(out)
    if not len(pr):
        return p
    _, lab = connected_components(coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(n, n)), directed=False)
    k = lab.max() + 1
    cnt = np.bincount(lab, minlength=k)
    avg = lambda A: np.stack([np.bincount(lab, A[:, c], k) for c in range(A.shape[1])], -1) / cnt[:, None]
    q = Part(p.name, avg(p.co), p.lt, lab[p.lv], p.uv, avg(p.W), p.mat, extra={e: np.bincount(lab, v, k) / cnt for e, v in p.extra.items()})
    # faces that lost a corner
    bad = np.zeros(len(q.lt), bool)
    for s in np.unique(q.lt):
        f = np.nonzero(q.lt == s)[0]
        c = np.sort(q.lv[q.ls[f][:, None] + np.arange(s)], 1)
        bad[f] = (np.diff(c, axis=1) == 0).any(1)
    return q.keep_faces(~bad) if bad.any() else q


def posed(parts, J, turn):
    """turn: {bone: rotation vector in degrees, world axes}. New positions of every part (linear blend skinning)."""
    from . import skel
    from .common import mat_from_q, q_exp
    N, par = skel.HERO_NAMES, skel.HERO_PARENT
    G, P = {}, {}
    for i, n in enumerate(N):
        a = N[par[i]] if par[i] >= 0 else None
        G[n] = np.eye(3) if a is None else G[a]
        P[n] = np.asarray(J[n], float) if a is None else P[a] + G[a] @ (np.asarray(J[n]) - J[a])
        if n in turn:
            G[n] = G[n] @ mat_from_q(q_exp(np.radians(np.asarray(turn[n], float))))
    A = np.stack([G[n] for n in N])
    t = np.stack([P[n] - G[n] @ J[n] for n in N])
    return [np.einsum("nb,bij,nj->ni", q.W, A, q.co) + q.W @ t for q in parts]


# where a garment starts before it settles into the rest pose: folds appear where they do in life
ARMS_UP = {"LeftUpperArm": (0, 34, -8), "RightUpperArm": (0, -34, 8), "LeftLowerArm": (0, 8, 22), "RightLowerArm": (0, -8, -22), "LeftShoulder": (0, 6, 0), "RightShoulder": (0, -6, 0)}
STRIDE = {"LeftUpperLeg": (30, 9, 0), "RightUpperLeg": (30, -9, 0), "LeftLowerLeg": (-48, 0, 0), "RightLowerLeg": (-48, 0, 0)}


def bind(small, src, dst):
    """Moves loose bits (buttons, pockets, buckles) with the cloth they sit on. src, dst: same mesh before and after."""
    from .atlas import HighPart
    H = HighPart(src)
    i, b, _ = H.lookup(small.co, small.vnormals(), 12, 0.0)
    v = H.v[i]

    def frames(p):
        q = p.copy()
        t = q.lv[q.tris()]
        n = norm(np.einsum("nkc,nk->nc", q.vnormals()[t[i]], b))
        e = norm(q.co[t[i, 1]] - q.co[t[i, 0]])
        e = norm(e - np.sum(e * n, -1, keepdims=True) * n)
        return np.einsum("nkc,nk->nc", q.co[t[i]], b), np.stack([e, np.cross(n, e), n], -1)
    c0, F0 = frames(src)
    c1, F1 = frames(dst)
    # every loose piece moves as one stiff thing
    out = small.copy()
    comp = comp_ids(small)
    for k in range(comp.max() + 1):
        m = comp == k
        A, B = np.einsum("nji,nj->ni", F0[m], small.co[m] - c0[m]), F1[m]
        moved = c1[m] + np.einsum("nij,nj->ni", B, A)
        if m.sum() < 400:
            a, c = small.co[m], moved
            ma, mc = a.mean(0), c.mean(0)
            U, _, Vt = np.linalg.svd((a - ma).T @ (c - mc))
            D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
            moved = (a - ma) @ (Vt.T @ D @ U.T).T + mc
        out.co[m] = moved
    return out


def drape(part, body, bones, pin=None, **kw):
    """Like _drape, but remembers results: a simulation with the same input is not run twice."""
    import hashlib
    import pickle
    from .common import WORK
    pv = None if pin is None else np.asarray(pin(part) if callable(pin) else pin, float)
    h = hashlib.sha1()
    for q in [part, body] + list(kw.get("extra", ())):
        h.update(np.round(q.co, 6).tobytes())
        h.update(np.asarray(q.lv, np.int64).tobytes())
    h.update(b"" if pv is None else np.round(pv, 4).tobytes())
    h.update(repr(sorted((k, v) for k, v in kw.items() if k not in ("extra", "J"))).encode())
    f = WORK / "drape" / (h.hexdigest()[:20] + ".pkl")
    if f.exists():
        print("  draped %s: remembered" % part.name)
        return pickle.load(open(f, "rb"))
    r = _drape(part, body, bones, pv, **kw)
    f.parent.mkdir(exist_ok=True)
    pickle.dump(r, open(f, "wb"), protocol=4)
    return r


def _drape(part, body, bones, pin=None, levels=1, grow=0.04, frames=40, bend=0.6, stiff=12.0, mass=0.30, gap=0.0035, minimum=150, gravity=1.0,
           keep=0.0, seed=1, quality=5, start=None, J=None, move=24, extra=(), seam=0.004, share=0.4):
    """Returns (low, high): the garment as it falls, in its own resolution and subdivided.
    pin: per-vertex 0..1 (1 stays). grow: extra cloth (0.04 = 4 % too large). keep: how much of the old shape to mix back.
    start: pose (see posed) from which body and cloth travel to the rest pose during the first `move` frames."""
    t0 = time.time()
    part = part.copy()
    part.extra["_pin"] = np.zeros(len(part.co)) if pin is None else np.asarray(pin, float)
    part = weld(part, seam=seam)
    comp = comp_ids(part)
    fc = np.bincount(comp[part.lv[part.ls]], minlength=comp.max() + 1)
    big = fc >= max(minimum, share * fc.max())
    fm = big[comp[part.lv[part.ls]]]
    part = part.copy()
    main, small = part.keep_faces(fm), part.keep_faces(~fm)
    hi = lowpoly.subdivide(main, bones, levels) if levels else main.copy()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    sc.gravity = (0, 0, -9.81 * gravity)
    cols = []
    S = posed([hi, body] + list(extra), J, start) if start else None

    def travel(o, a, b):
        """Shape key from a to b over the first frames."""
        o.shape_key_add(name="Basis", from_mix=False)
        k = o.shape_key_add(name="rest", from_mix=False)
        k.data.foreach_set("co", np.asarray(b, np.float32).ravel())
        for f in range(1, move + 1, 3):
            k.value = float(smoothstep(1, move, f))
            k.keyframe_insert("value", frame=f)
        k.value = 1.0
        k.keyframe_insert("value", frame=move)
    for n, q in enumerate((body,) + tuple(extra)):
        r = q
        if start:
            r = q.copy()
            r.co = S[n + 1]
        c = mh.to_object(r, None, "col")
        if start:
            travel(c, r.co, q.co)
        m = c.modifiers.new("c", "COLLISION")
        c.collision.thickness_outer = gap
        c.collision.thickness_inner = 0.02
        c.collision.cloth_friction = 8
        cols.append(c)
    r = hi
    if start:
        r = hi.copy()
        r.co = S[0]
    o = mh.to_object(r, None, "cloth")
    if start:
        travel(o, r.co, hi.co)
    pg = o.vertex_groups.new(name="pin")
    pv = np.round(np.clip(hi.extra["_pin"], 0, 1), 2)
    for v in np.unique(pv):
        if v > 0:
            pg.add(np.nonzero(pv == v)[0].tolist(), float(v), "REPLACE")
    m = o.modifiers.new("cloth", "CLOTH")
    s, cs = m.settings, m.collision_settings
    s.quality = quality
    s.mass = mass
    s.air_damping = 1.5
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness = stiff * 0.4
    s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = 8
    s.shear_damping = 8
    s.bending_damping = 0.8
    s.shrink_min = -grow
    s.vertex_group_mass = "pin"
    s.pin_stiffness = 1.0
    s.use_dynamic_mesh = False
    cs.use_collision = True
    cs.distance_min = gap
    cs.collision_quality = 3
    cs.use_self_collision = False
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    co = np.empty(len(e.data.vertices) * 3, np.float32)
    e.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(float)
    for q in cols + [o]:
        bpy.data.objects.remove(q, do_unlink=True)
    sc.frame_set(1)
    bad = ~np.isfinite(co).all(1) | (np.linalg.norm(co - hi.co, axis=1) > 0.25)
    if bad.any():
        print("  cloth: %d vertices ran away" % bad.sum())
        co[bad] = hi.co[bad]
    sim = hi.copy()
    sim.co = co * (1 - keep) + hi.co * keep
    low = main.copy()
    low.co = sim.co[:len(main.co)].copy()
    if len(small.lt):
        moved = bind(small, hi, sim)
        low, sim = join2(low, moved), join2(sim, moved)
    for q in (low, sim):
        q.extra.pop("_pin", None)
        q.mat = part.mat
        q.name = part.name
    print("  draped %s: %d faces in %.0fs, moved %.1f mm on average" % (part.name, len(hi.lt), time.time() - t0, 1000 * np.linalg.norm(sim.co[:len(main.co)] - main.co, axis=1).mean()))
    return low, sim


def join2(a, b):
    j = lowpoly.join([a, b])
    return Part(a.name, j.co, j.lt, j.lv, j.uv, j.W, a.mat, extra=j.extra)
