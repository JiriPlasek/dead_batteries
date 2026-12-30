"""Shared steps for the playable people. Geometry runs in Blender and is cached in .cache/work/hero_<id>.pkl;
painting, hair and export run in the venv."""
import json
import pickle

from .common import OUT_HUMANS, WORK, np, norm, smoothstep
from . import crowd, skel
from .part import Part

HB, HI = skel.HERO_NAMES, skel.HERO_IDX
# expression units per blend shape; every person gets the same four
MORPHS = {
    "blink": {"eye-left-closure": 1.0, "eye-right-closure": 1.0},
    "angry": {"eyebrows-left-down": 1.0, "eyebrows-right-down": 1.0, "nose-left-elevation": 0.7, "nose-right-elevation": 0.7, "eye-left-slit": 0.35, "eye-right-slit": 0.35,
              "mouth-upward-retraction": 0.55, "mouth-depression-retraction": 0.40, "mouth-retraction": 0.10, "nose-left-dilatation": 0.6, "nose-right-dilatation": 0.6},
    "pain": {"eyebrows-left-inner-up": 0.8, "eyebrows-right-inner-up": 0.8, "eyebrows-left-down": 0.4, "eyebrows-right-down": 0.4, "eye-left-closure": 0.85, "eye-right-closure": 0.85,
             "nose-compression": 0.6, "mouth-depression-retraction": 0.8, "neck-platysma": 0.3, "mouth-retraction": 0.6},
    "grin": {"mouth-corner-puller": 1.0, "eye-left-slit": 0.45, "eye-right-slit": 0.45, "mouth-part-later": 0.3, "eyebrows-left-extern-up": 0.3, "eyebrows-right-extern-up": 0.3},
}


# ---------------------------------------------------------------- geometry pieces
def sphere_fit(P):
    A = np.concatenate([2 * P, np.ones((len(P), 1))], 1)
    x = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    return x[:3], np.sqrt(x[3] + x[:3] @ x[:3])


EYE_RINGS = np.array([0.0, 5, 10, 15, 20, 24, 27.5, 31, 38, 50, 66, 84, 104])


def eyeball(centre, R, bone, sides=18, look=(0, 0)):
    """Ball with a cornea. uv: polar around the pupil, both eyes share the picture. extra eth: angle from the pupil in degrees."""
    th = np.radians(EYE_RINGS)
    ph = np.arange(sides) / sides * 2 * np.pi
    co, uv, eth = [np.array([0, 1.035, 0.0])], [], [0.0]
    for t, d in zip(th[1:], EYE_RINGS[1:]):
        r = 1 + 0.035 * max(0.0, 1 - (d / 27.5) ** 2)
        co += [np.array([np.sin(t) * np.cos(p), np.cos(t), np.sin(t) * np.sin(p)]) * r for p in ph]
        eth += [d] * sides
    f, l = [], []
    pol = lambda k, p: (0.5 + 0.5 * (EYE_RINGS[k] / 104) ** 0.72 * np.cos(p), 0.5 + 0.5 * (EYE_RINGS[k] / 104) ** 0.72 * np.sin(p))
    for i in range(sides):
        j = (i + 1) % sides
        f.append((0, 1 + j, 1 + i))
        l += [pol(0, 0), pol(1, ph[i] + 2 * np.pi / sides), pol(1, ph[i])]
        for k in range(1, len(th) - 1):
            a, b = 1 + (k - 1) * sides + i, 1 + (k - 1) * sides + j
            f.append((a, b, b + sides, a + sides))
            p0, p1 = ph[i], ph[i] + 2 * np.pi / sides
            l += [pol(k, p0), pol(k, p1), pol(k + 1, p1), pol(k + 1, p0)]
    co = np.array(co) * R + centre
    W = np.zeros((len(co), len(HB)))
    W[:, HI[bone]] = 1
    p = Part("eyes", co, [len(x) for x in f], [i for x in f for i in x], np.array(l), W, extra={"eth": np.array(eth)})
    if np.sum((p.co - centre) * p.vnormals()) < 0:
        from .props import flip
        p = flip(p)
    return p


def rim(p, t=0.010, name=None):
    """Adds a strip of thickness t along every open edge, so that thick cloth looks thick."""
    nxt = np.arange(len(p.lv)) + 1
    nxt[p.ls + p.lt - 1] = p.ls
    a, b = p.lv, p.lv[nxt]
    k = np.minimum(a, b) * len(p.co) + np.maximum(a, b)
    u, inv, c = np.unique(k, return_inverse=True, return_counts=True)
    e = np.nonzero(c[inv.ravel()] == 1)[0]
    A, B = a[e], b[e]
    n = p.vnormals()
    v = np.unique(np.concatenate([A, B]))
    new = np.full(len(p.co), -1)
    new[v] = len(p.co) + np.arange(len(v))
    co = np.concatenate([p.co, p.co[v] - n[v] * t])
    lt = np.concatenate([p.lt, np.full(len(e), 4)])
    lv = np.concatenate([p.lv, np.stack([B, A, new[A], new[B]], 1).ravel()])
    L = np.linalg.norm(p.co[A] - p.co[B], axis=1)
    x0 = np.arange(len(e)) * 0.05
    uv = np.stack([np.stack([x0 + L, 0 * L], -1), np.stack([x0, 0 * L], -1), np.stack([x0, 0 * L + t], -1), np.stack([x0 + L, 0 * L + t], -1)], 1).reshape(-1, 2) + 3.0
    return Part(name or p.name, co, lt, lv, np.concatenate([p.uv, uv]), np.concatenate([p.W, p.W[v]]), p.mat, extra={q: np.concatenate([w, w[v]]) for q, w in p.extra.items()})


def outside(p, others, gap=0.005, tries=3, where=None):
    """Pushes a garment out until it clears what lies underneath. where(co): weight."""
    from .atlas import HighPart
    H = [HighPart(q) for q in others]
    for _ in range(tries):
        n = p.vnormals()
        move = np.zeros(len(p.co))
        for h in H:
            i, b, d = h.lookup(p.co, n, 10, 0.0)
            c = np.einsum("nkc,nk->nc", np.stack([h.A[i], h.B[i], h.C[i]], 1), b)
            m = h.normal(i, b)
            s = np.sum((p.co - c) * m, -1)
            near = np.linalg.norm(p.co - c, axis=1) < 0.05
            move = np.maximum(move, np.where(near, gap - s, 0))
        if where is not None:
            move = move * np.asarray(where(p.co), float)
        if move.max() < 1e-4:
            break
        p.co = p.co + n * np.clip(move, 0, 0.03)[:, None]
    return p


def inside(p, others, gap=0.004, tries=3, where=None):
    """Pulls an under-garment in where another one lies over it. where(co): weight."""
    from .atlas import HighPart
    H = [HighPart(q) for q in others]
    for _ in range(tries):
        n = p.vnormals()
        for h in H:
            i, b, d = h.lookup(p.co, n, 10, 0.0)
            c = np.einsum("nkc,nk->nc", np.stack([h.A[i], h.B[i], h.C[i]], 1), b)
            m = h.normal(i, b)
            q = p.co - c
            s = np.sum(q * m, -1)
            over = np.linalg.norm(q - s[:, None] * m, axis=1) < 0.35 * np.abs(s) + 0.0015  # really below it, not beside its edge
            k = 1.0 if where is None else np.asarray(where(p.co), float)
            p.co = p.co - m * (k * np.where(over & (np.abs(s) < 0.05), np.clip(s + gap, 0, 0.04), 0))[:, None]
    return p


def ring_profile(name, parts, centre, axis, profile, n=22, start=(0, 1, 0), color=(0.3, 0.3, 0.3)):
    """A roll or band around whatever the plane cuts. profile: (offset along the axis, offset outwards) in metres."""
    from . import props
    _, (mid, d, along, N) = props.strap(name, parts, centre, axis, width=0.004, offset=0.0, n=n, start=start, hull=True)
    P = np.array([mid + N * a + d * o for a, o in profile])
    g = props.grid(name, P, True, "Hips", color)
    c0 = g.fcenters() - np.asarray(centre, float)
    if np.mean(np.sum(c0 * g.vnormals()[g.lv[g.ls]], -1)) < 0:
        g = props.flip(g)
    g.extra = {"rp": np.repeat(np.linspace(0, 1, len(profile)), n), "ra": np.tile(np.arange(n) / n, len(profile))}
    return props.copy_weights(g, parts)


# ---------------------------------------------------------------- finishing (Blender)
def finish(cid, J, T, body, groups, cover=(), extra=None, ao_dist=0.30):
    """groups: {material: dict(items=[(name, low Part, [high Part] or None, uv scale)], size=2048, smart=(), scale=fn(part) or None)}.
    Every group becomes one atlas. body: full body for hair and landmarks; cover: garments hair must respect."""
    from . import lowpoly, mh
    done, total = {}, 0
    for mat, g in groups.items():
        low, high, sc = [], {}, {}
        for name, shape, hi, s in g["items"]:
            p = shape.copy()
            if not (p.lt == 3).all():
                p = lowpoly.decimate(p, 10 ** 9, HB)
            p.name = name
            if g.get("scale"):
                fs = g["scale"](p)
                if fs is not None:
                    p.face_scale = fs
            low.append(p)
            if hi:
                high[name] = hi
            sc[name] = s
        print("  %s:" % mat, " ".join("%s %d" % (p.name, p.ntris()) for p in low), "= %d" % sum(p.ntris() for p in low))
        size = g.get("size", 2048)
        if g.get("keep_uv"):
            A = lowpoly.join(low)
            A.nisl = 0
        else:
            A = lowpoly.unwrap(low, sc, size, 6, g.get("smart", ()))
        no, ta = lowpoly.shading(A)
        done[mat] = dict(atlas=A, no=no, ta=ta, names=[p.name for p in low], high=high, size=size)
        total += A.ntris()
    parts = {m: d["atlas"] for m, d in done.items()}
    for m, d in done.items():
        if groups[m].get("ao", True):
            d["ao"] = lowpoly.bake_ao(d["atlas"], min(1024, d["size"] // 2), 32, ao_dist, others=[q for k, q in parts.items() if k != m])
    mh.clear()
    print("%s: %d tris without hair, %s" % (cid, total, {m: (d["atlas"].ntris(), d["atlas"].nisl) for m, d in done.items()}))
    pickle.dump(dict(groups=done, J=J, T=T, body=body, cover=list(cover), extra=extra or {}, tris=total), open(WORK / ("hero_%s.pkl" % cid), "wb"), protocol=4)


# ---------------------------------------------------------------- painting (venv)
def load(cid):
    return pickle.load(open(WORK / ("hero_%s.pkl" % cid), "rb"))


def canvas(cid, mat, d=None):
    from . import atlas, paint
    from scipy.ndimage import gaussian_filter, zoom
    d = d or load(cid)
    g = d["groups"][mat]
    A = g["atlas"]
    L = atlas.Layout(A.co[A.lv], g["no"], g["ta"], A.uv, A.tris(), g["size"], 8, A.pid)
    c = paint.Canvas(L)
    c.names = g["names"]
    if "ao" in g:
        a = g["ao"]
        a = zoom(gaussian_filter(a, 0.8), g["size"] / a.shape[0], order=1)
        c.ao = np.clip(a[L.yx], 0, 1)
    c.W = L.interp(A.W[A.lv])
    c.x = {k: L.interp(v[A.lv]) for k, v in A.extra.items() if k[:3] not in ("mx_", "my_", "mz_")}
    c.cid, c.mat, c.d, c.J, c.T = cid, mat, g, d["J"], d["T"]
    c.hero = d
    return c


def write_maps(c, kind, double_sided=False, ao_strength=0.9, ao_colour=0.22, out=OUT_HUMANS):
    """Texture set of one material. Returns its json entry."""
    from . import atlas
    L = c.L
    ao = np.clip(1 - (1 - c.ao) * ao_strength, 0, 1)
    alb = c.alb * (1 - ao_colour + ao_colour * smoothstep(0.0, 0.8, c.ao))[:, None]
    b = "%s_%s" % (c.cid, c.mat)
    f = {"diff": b + "_diff.jpg", "nor": b + "_nor.png", "arm": b + "_arm.jpg"}
    out.mkdir(parents=True, exist_ok=True)
    atlas.save_jpg(out / f["diff"], L.grow(L.full(atlas.to_srgb(alb))), 93)
    atlas.save_png(out / f["nor"], L.grow(L.full(atlas.encode_normal(c.final_normal()), 0.5)))
    atlas.save_jpg(out / f["arm"], L.grow(L.full(np.stack([ao, np.clip(c.rough, 0.05, 1), np.clip(c.metal, 0, 1)], -1))), 90)
    return {**f, "alpha": "opaque", "double_sided": double_sided, "kind": kind}


# ---------------------------------------------------------------- export (venv)
def export(cid, hair, mats, notes="", out=OUT_HUMANS):
    """Writes <id>.glb: mesh <id> (skin, eyes, teeth, hair; with blend shapes) and mesh <id>_clothes, both on the shared skeleton."""
    from . import anim, glb
    d = load(cid)
    names = list(HB)
    R = np.stack([anim.CR[HI[n]] for n in names])
    P = np.stack([np.asarray(d["J"][n], float) for n in names])
    w = glb.Writer("rig")  # the same name in every file: the tracks of anim_library.glb go by it
    sid = w.skeleton(names, list(skel.HERO_PARENT), R, P)
    body, cloth, tris = [], [], {}
    morphs = sorted(MORPHS)
    for m, g in d["groups"].items():
        A = g["atlas"]
        p = crowd.primitive(A, g["no"], g["ta"], A.W, m, mats[m]["double_sided"], mats[m]["alpha"] == "cutout")
        tris[m] = len(p["tri"])
        if m.startswith("cloth"):
            cloth.append(p)
            continue
        p["morphs"] = [(k, *_offsets(p, A, k)) for k in morphs]
        body.append(p)
    if hair is not None:
        j, wt = crowd.limit_weights(hair["W"])
        zero = np.zeros_like(hair["co"])
        body.append(dict(co=hair["co"], no=hair["no"], uv=hair["uv"], ta=hair["ta"], tri=hair["tri"], joints=j, weights=wt, material="hair", double_sided=True, cutout=True,
                         morphs=[(k, hair["md"].get(k, zero), zero) for k in morphs]))
        tris["hair"] = len(hair["tri"])
    w.mesh(cid, body, sid)
    if cloth:
        w.mesh(cid + "_clothes", cloth, sid)
    w.save(out / (cid + ".glb"))
    H = float(max([g["atlas"].co[:, 2].max() for g in d["groups"].values()] + ([hair["co"][:, 2].max()] if hair is not None else [])))
    js = {"materials": mats, "height_m": round(H, 3), "notes": notes, "bones": len(names), "triangles": int(sum(tris.values())), "triangles_by_material": {k: int(v) for k, v in tris.items()},
          "blend_shapes": morphs}
    json.dump(js, open(out / (cid + ".json"), "w"), indent=1)
    print(cid, "height %.2f m" % H, "tris", js["triangles"], tris)
    assert js["triangles"] <= 40000, cid + " is over the triangle budget"
    return js


def _offsets(p, A, k):
    """Blend shape offsets and normal changes for the split vertices of a primitive (found again by position)."""
    if "mx_" + k not in A.extra:
        z = np.zeros_like(p["co"])
        return z, z
    from scipy.spatial import cKDTree
    D = np.stack([A.extra["m%s_%s" % (a, k)] for a in "xyz"], -1)
    # collars stay where they are, so the neck may not swell
    lowb = [HI[b] for b in ("Neck", "UpperChest", "Chest", "LeftShoulder", "RightShoulder")]
    D = D * (1 - 0.7 * np.clip(A.W[:, lowb].sum(1), 0, 1))[:, None]
    _, i = cKDTree(A.co).query(p["co"])
    d = D[i]
    q0, q1 = Part("", A.co, A.lt, A.lv, None, A.W), Part("", A.co + D, A.lt, A.lv, None, A.W)
    dn = (q1.vnormals() - q0.vnormals())[i]
    dn[np.abs(d).max(1) < 1e-6] = 0
    return d, dn
