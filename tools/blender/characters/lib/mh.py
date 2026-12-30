"""MakeHuman bodies and clothes as plain numpy parts (needs Blender + MPFB)."""
import gzip
import json
import os
import pathlib

import bpy
import numpy as np

from . import skel
from .common import DL, norm, pack, q_between, mat_from_q
from .part import Part

_S = {}


def init():
    """Empty scene with MPFB switched on (in the private settings folder only)."""
    import addon_utils
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True, persistent=True)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    from bl_ext.user_default.mpfb.services.objectservice import ObjectService
    from bl_ext.user_default.mpfb.services.locationservice import LocationService
    from bl_ext.user_default.mpfb.entities.clothes.mhclo import Mhclo
    _S.update(H=HumanService, T=TargetService, O=ObjectService, L=LocationService, Mhclo=Mhclo)
    clear()


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.images, bpy.data.actions, bpy.data.node_groups):
        for d in list(coll):
            coll.remove(d)


# ---------------------------------------------------------------- Blender mesh <-> Part
def to_object(p, bones=None, name=None, collection=None):
    me = bpy.data.meshes.new(name or p.name)
    me.vertices.add(len(p.co))
    me.vertices.foreach_set("co", p.co.astype(np.float32).ravel())
    me.loops.add(len(p.lv))
    me.loops.foreach_set("vertex_index", p.lv.astype(np.int32))
    me.polygons.add(len(p.lt))
    me.polygons.foreach_set("loop_start", p.ls.astype(np.int32))
    uvl = me.uv_layers.new(name="UVMap")
    me.update(calc_edges=True)
    me.validate(verbose=False)
    if len(me.loops) == len(p.lv):
        uvl = me.uv_layers["UVMap"]
        uvl.data.foreach_set("uv", p.uv.astype(np.float32).ravel())
    else:
        raise RuntimeError("%s: mesh had invalid faces" % p.name)
    me.polygons.foreach_set("use_smooth", np.ones(len(p.lt), bool))
    for k, v in p.extra.items():
        a = me.attributes.new(k, "FLOAT", "POINT")
        a.data.foreach_set("value", v.astype(np.float32))
    o = bpy.data.objects.new(name or p.name, me)
    (collection or bpy.context.scene.collection).objects.link(o)
    if bones is not None:
        for j, b in enumerate(bones):
            w = p.W[:, j]
            vg = o.vertex_groups.new(name=b)
            nz = np.nonzero(w > 1e-4)[0]
            if len(nz):
                q = np.round(w[nz], 3)
                for val in np.unique(q):
                    if val > 0:
                        vg.add(nz[q == val].tolist(), float(val), "REPLACE")
    return o


def weights_from_object(o, bones):
    idx = {g.index: bones.index(g.name) for g in o.vertex_groups if g.name in bones}
    W = np.zeros((len(o.data.vertices), len(bones)))
    for v in o.data.vertices:
        for g in v.groups:
            j = idx.get(g.group)
            if j is not None:
                W[v.index, j] += g.weight
    return W


def from_object(o, bones=None, name=None, mat=None, evaluated=False, W=None):
    if evaluated:
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    else:
        me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    lt = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", lt)
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", lv)
    uv = None
    if me.uv_layers:
        uv = np.empty(len(me.loops) * 2, np.float32)
        (me.uv_layers.active or me.uv_layers[0]).data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
    if W is None:
        W = weights_from_object(o, bones) if bones is not None and not evaluated else np.zeros((n, len(bones or [0])))
    extra = {}
    for a in me.attributes:
        if a.domain == "POINT" and a.data_type == "FLOAT" and not a.name.startswith("."):
            v = np.empty(n, np.float32)
            a.data.foreach_get("value", v)
            extra[a.name] = v
    return Part(name or o.name, co.reshape(-1, 3), lt, lv, uv, W, mat, extra=extra)


# ---------------------------------------------------------------- material files
def read_mhmat(path):
    path = pathlib.Path(path)
    d = {"mhmat": str(path)}
    for line in open(path, encoding="utf-8", errors="replace"):
        w = line.split()
        if len(w) < 2 or w[0].startswith("#"):
            continue
        k = w[0].lower()
        if k.endswith("texture"):
            f = path.parent / " ".join(w[1:])
            if not f.exists():
                hits = [q for q in path.parent.iterdir() if q.name.lower() == f.name.lower()]
                f = hits[0] if hits else f
            if f.exists():
                d[k[:-7]] = str(f)
        elif k in ("diffusecolor",):
            d["color"] = [float(x) for x in w[1:4]]
        elif k in ("transparent", "alphatocoverage", "backfacecull"):
            d[k] = w[1].lower() == "true"
    return d


# ---------------------------------------------------------------- humans
class Human:
    def __init__(self, gender=1.0, age=0.5, muscle=0.5, weight=0.5, height=0.5, proportions=0.5, cup=0.5, firmness=0.5,
                 race=None, targets=None, files=None):
        T, H = _S["T"], _S["H"]
        m = T.get_default_macro_info_dict()
        m.update(gender=gender, age=age, muscle=muscle, weight=weight, height=height, proportions=proportions, cupsize=cup,
                 firmness=firmness)
        r = dict(asian=0.0, caucasian=1.0, african=0.0)
        r.update(race or {})
        m["race"] = r
        self.base = H.create_human(macro_detail_dict=m, scale=0.1)
        for k, w in (targets or {}).items():
            self.target(k, w)
        for f, w in (files or {}).items():
            T.load_target(self.base, str(f), weight=w, name=pathlib.Path(str(f)).name.split(".")[0])
        self.rig = H.add_builtin_rig(self.base, "default")
        self.items = []
        self.morphs = {}

    def _expression(self, units):
        """Vertex offsets of a mix of expression units, in the base mesh's own axes."""
        b = self.base
        n = len(b.data.vertices)
        d, co = np.zeros((n, 3)), np.empty(n * 3, np.float32)
        kb = b.data.shape_keys.key_blocks
        kb[0].data.foreach_get("co", co)
        basis = co.reshape(-1, 3).astype(float)
        for u, w in units.items():
            f = os.path.join(_S["L"].get_mpfb_data("targets"), "expression/units/caucasian", u + ".target.gz")
            old = {k.name for k in kb}
            _S["T"].load_target(b, f, weight=0.0, name="tmp_unit")
            k = next(k for k in kb if k.name not in old)
            k.data.foreach_get("co", co)
            d += w * (co.reshape(-1, 3) - basis)
            b.shape_key_remove(k)
        return d

    def face(self, units):
        """Settles an expression into the resting face."""
        for u, w in units.items():
            f = os.path.join(_S["L"].get_mpfb_data("targets"), "expression/units/caucasian", u + ".target.gz")
            _S["T"].load_target(self.base, f, weight=w, name="rest-" + u)

    def morph(self, name, units):
        """A blend shape: kept as per-vertex extras mx_<name>, my_<name>, mz_<name>."""
        self.morphs[name] = self._expression(units)

    def asym(self, seed, amount=0.35, skip=("top", "ear-4")):
        """Nobody's face is symmetric."""
        import random
        rng = random.Random(seed)
        d = pathlib.Path(_S["L"].get_mpfb_data("targets")) / "asym"
        names = sorted({f.name.split(".")[0].rsplit("-", 1)[0] for f in d.glob("asym-*.target.gz")})
        for n in names:
            w = rng.gauss(0, amount)
            if any(s in n for s in skip) or abs(w) < 0.05:
                continue
            self.target("asym/%s-%s" % (n, "l" if w > 0 else "r"), min(abs(w), 0.9))

    def target(self, name, w):
        """'chin/chin-width-incr', or 'eyes/*-eye-bag-incr' for both sides; a negative weight uses the opposite."""
        if "*" in name:
            self.target(name.replace("*", "l"), w)
            self.target(name.replace("*", "r"), w)
            return
        opp = {"incr": "decr", "decr": "incr", "up": "down", "down": "up", "in": "out", "out": "in", "forward": "backward",
               "backward": "forward", "concave": "convex", "convex": "concave", "compress": "uncompress"}
        if w < 0:
            a, b = name.rsplit("-", 1)
            name, w = a + "-" + opp[b], -w
        f = os.path.join(_S["L"].get_mpfb_data("targets"), name + ".target.gz")
        _S["T"].load_target(self.base, f, weight=w, name=name.split("/")[-1])

    def wear(self, mhclo, kind="Clothes", name=None):
        o = _S["H"].add_mhclo_asset(str(mhclo), self.base, asset_type=kind, subdiv_levels=0)
        self.items.append((name or pathlib.Path(str(mhclo)).stem, str(mhclo), o))
        return o

    def parts(self):
        """Everything as numpy, turned to face +Y. Returns (parts dict, J, T)."""
        for o in bpy.data.objects:
            if o.type == "ARMATURE":
                for b in o.pose.bones:
                    b.matrix_basis.identity()
        turn = np.array([-1.0, -1.0, 1.0])
        rig = self.rig
        mhb = [b.name for b in rig.data.bones]
        parent = {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones}

        def hero(n):
            q = n
            while q:
                if q == "jaw":
                    return "Jaw"
                q = parent[q]
            return skel.mh_bone_to_hero(n)
        M = np.zeros((len(mhb), len(skel.HERO_NAMES)))
        for i, n in enumerate(mhb):
            M[i, skel.HERO_IDX[hero(n)]] = 1.0
        off = np.array(rig.matrix_world.translation)
        bones = {b.name: ((np.array(b.head_local) + off) * turn, (np.array(b.tail_local) + off) * turn) for b in rig.data.bones}
        J, T = skel.joints_from_mh(bones)
        out = {}
        b = self.base
        key = b.shape_key_add(name="mix_out", from_mix=True)
        n = len(b.data.vertices)
        co = np.empty(n * 3, np.float32)
        key.data.foreach_get("co", co)
        b.shape_key_remove(key)
        p = from_object(b, name="body", W=weights_from_object(b, mhb))
        p.co = (co.reshape(-1, 3) + off) * turn
        p.W = _normalise(p.W @ M)
        groups = {g.name: g.index for g in b.vertex_groups}
        want = {g: np.zeros(n) for g in ("body", "lips", "fingernails", "toenails", "ears", "scalp", "nipple", "genitals")}
        inv = {groups[g]: g for g in want if g in groups}
        dele = {g.index: g.name for g in b.vertex_groups if g.name.startswith("Delete")}
        p.hide_by = {nm: np.zeros(n, bool) for nm in dele.values()}
        for v in b.data.vertices:
            for g in v.groups:
                if g.group in inv:
                    want[inv[g.group]][v.index] = g.weight
                elif g.group in dele and g.weight > 0.5:
                    p.hide_by[dele[g.group]][v.index] = True
        p.extra.update({"g_" + k: v for k, v in want.items() if k != "body"})
        p.extra["mh_index"] = np.arange(n, dtype=float)
        for k, d in self.morphs.items():
            for a in range(3):
                p.extra["m%s_%s" % ("xyz"[a], k)] = d[:, a] * turn[a]
        hid = {k: v for k, v in p.hide_by.items()}
        for k, v in hid.items():
            p.extra["del_" + k.split(".", 1)[-1]] = v.astype(float)
        fb = np.logical_and.reduceat(want["body"][p.lv] > 0.5, p.ls)
        q = p.keep_faces(fb)
        for k in hid:
            q.hide |= q.extra["del_" + k.split(".", 1)[-1]] > 0.5
        out["body"] = q
        for nm, path, o in self.items:
            mh = _S["Mhclo"]()
            mh.load(path)
            c = from_object(o, name=nm, W=weights_from_object(o, mhb), mat=read_mhmat(mh.material) if mh.material else {})
            c.co = (c.co + off) * turn
            c.W = _normalise(c.W @ M)
            c.mat["mhclo"] = path
            out[nm] = c
        clear()  # the original objects would shadow and occlude everything built later
        return out, J, T


def _normalise(W):
    s = W.sum(1, keepdims=True)
    bad = s[:, 0] < 1e-6
    W = W / np.where(s < 1e-6, 1, s)
    if bad.any():
        W[bad, skel.HERO_IDX["Head"]] = 1.0
    return W


# ---------------------------------------------------------------- rest pose
CANON = pathlib.Path(__file__).resolve().parents[1] / "data" / "canon.json"


def make_canon():
    """Rest orientations shared by every character, from a symmetric average adult."""
    clear()
    h = Human(gender=0.75, age=0.5, muscle=0.55, weight=0.5)
    parts, J, T = h.parts()
    for n in list(J):
        if n.startswith("Left"):
            r = "Right" + n[4:]
            m = 0.5 * (J[n] + J[r] * [-1, 1, 1])
            J[n], J[r] = m, m * [-1, 1, 1]
            if n in T:
                m = 0.5 * (T[n] + T[r] * [-1, 1, 1])
                T[n], T[r] = m, m * [-1, 1, 1]
        elif not n.startswith("Right"):
            J[n] = J[n] * [0, 1, 1]
            if n in T:
                T[n] = T[n] * [0, 1, 1]
    R = skel.canonical_frames(J, T)
    CANON.parent.mkdir(exist_ok=True)
    json.dump({"R": {k: np.round(v, 9).tolist() for k, v in R.items()}, "J": {k: np.round(v, 6).tolist() for k, v in J.items()},
               "T": {k: np.round(v, 6).tolist() for k, v in T.items()}}, open(CANON, "w"), indent=0)
    clear()
    return R, J, T


def canon():
    d = json.load(open(CANON))
    return tuple({k: np.array(v) for k, v in d[x].items()} for x in ("R", "J", "T"))


STRAIGHTEN = [s + b for s in ("Left", "Right") for b in ("Shoulder", "UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg")]
STRAIGHTEN += [s + "Thumb" + k for s in ("Left", "Right") for k in ("Metacarpal", "Proximal", "Distal")]
STRAIGHTEN += [s + f + k for s in ("Left", "Right") for f in skel.FINGERS for k in ("Proximal", "Intermediate", "Distal")]


def to_canonical_rest(parts, J, T, arm_out=0.0):
    """Re-poses a body so that its limbs point exactly along the shared rest directions.
    Returns joint positions of the new rest pose; parts are changed in place."""
    R, CJ, CT = canon()
    names, par = skel.HERO_NAMES, skel.HERO_PARENT
    G, P = {}, {}
    for i, n in enumerate(names):
        p = names[par[i]] if par[i] >= 0 else None
        if p is None:
            G[n], P[n] = np.eye(3), J[n].copy()
            continue
        P[n] = P[p] + G[p] @ (J[n] - J[p])
        G[n] = G[p]
        if n in STRAIGHTEN:
            G[n] = mat_from_q(q_between(skel.bone_dir(n, J, T), skel.bone_dir(n, CJ, CT)))
    A = np.stack([G[n] for n in names])
    t = np.stack([P[n] - G[n] @ J[n] for n in names])
    for q in parts.values():
        q.co = np.einsum("nb,bij,nj->ni", q.W, A, q.co) + q.W @ t
    nT = {n: P[n] + G[n] @ (T[n] - J[n]) for n in T}
    # stand on the floor
    z = min(q.co[:, 2].min() for q in parts.values())
    for q in parts.values():
        q.co[:, 2] -= z
    for n in P:
        if n != "Root":
            P[n] = P[n] - [0, 0, z]
    nT = {n: v - [0, 0, z] for n, v in nT.items()}
    return P, nT, R
