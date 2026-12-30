"""Blender side of mesh reduction: hiding skin under clothes, decimation, unwrapping, packing, AO."""
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import mh
from .common import norm


def bvh(part):
    t = part.lv[part.tris()]
    return BVHTree.FromPolygons([Vector(v) for v in part.co], [tuple(int(k) for k in f) for f in t])


def hide_under(body, covers, dist=0.05, inside=0.012, erode=1, keep=None):
    """Marks body vertices that a garment covers. keep: boolean vertex mask that must stay visible."""
    n = body.vnormals()
    hid = np.zeros(len(body.co), bool)
    for c in covers:
        tree = bvh(c)
        for i in range(len(body.co)):
            if hid[i]:
                continue
            p = Vector(body.co[i] - n[i] * inside)
            h = tree.ray_cast(p, Vector(n[i]), dist + inside)
            if h[0] is not None:
                hid[i] = True
    # shrink the hidden area so that hems never show a gap
    e0 = body.lv
    e1 = np.concatenate([np.roll(body.lv[s:s + k], -1) for s, k in zip(body.ls, body.lt)]) if len(body.lt) < 200000 else body.lv
    for _ in range(erode):
        vis = ~hid
        touch = np.zeros(len(hid), bool)
        touch[e0[vis[e1]]] = True
        touch[e1[vis[e0]]] = True
        hid &= ~touch
    if keep is not None:
        hid &= ~(keep(body.co) if callable(keep) else keep)
    body.hide |= hid
    return hid


def _obj(part, bones, name=None):
    for o in list(bpy.data.objects):
        o.select_set(False)
    o = mh.to_object(part, bones, name)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    return o


def apply_all(o):
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def subdivide(part, bones, levels=1, simple=False):
    o = _obj(part, bones)
    m = o.modifiers.new("s", "SUBSURF")
    m.levels = levels
    m.subdivision_type = "SIMPLE" if simple else "CATMULL_CLARK"
    m.uv_smooth = "PRESERVE_BOUNDARIES"
    apply_all(o)
    p = mh.from_object(o, bones, part.name, part.mat)
    bpy.data.objects.remove(o)
    p.W /= np.maximum(p.W.sum(1, keepdims=True), 1e-9)
    return p


def decimate(part, tris, bones, importance=None, planar=None):
    """Edge-collapse to about `tris` triangles. importance: per-vertex 0..1 (1 = keep detail)."""
    if part.ntris() <= tris:
        o = _obj(part, bones)
        m = o.modifiers.new("t", "TRIANGULATE")
        apply_all(o)
    else:
        if importance is not None:
            part.extra["imp"] = np.clip(importance, 0, 1)
        o = _obj(part, bones)
        vg = None
        if importance is not None:
            vg = o.vertex_groups.new(name="_imp")
            q = np.round(np.clip(importance, 0, 1), 2)
            for v in np.unique(q):
                if v > 0:
                    vg.add(np.nonzero(q == v)[0].tolist(), float(v), "REPLACE")
        m = o.modifiers.new("d", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.use_collapse_triangulate = True
        if vg:
            m.vertex_group = "_imp"
            m.invert_vertex_group = True
            m.vertex_group_factor = 1.0
        lo, hi = 0.0, 1.0
        r = tris / part.ntris()
        for _ in range(9):
            m.ratio = r
            dg = bpy.context.evaluated_depsgraph_get()
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            n = sum(len(p.vertices) - 2 for p in me.polygons)
            e.to_mesh_clear()
            if n > tris:
                hi = r
            else:
                lo = r
            if abs(n - tris) <= max(4, tris * 0.01) and n <= tris:
                break
            r = 0.5 * (lo + hi)
        if n > tris:
            m.ratio = lo
        apply_all(o)
        if vg:
            g = o.vertex_groups.get("_imp")
            if g:
                o.vertex_groups.remove(g)
    p = mh.from_object(o, bones, part.name, part.mat)
    me = o.data
    bpy.data.objects.remove(o)
    p.W /= np.maximum(p.W.sum(1, keepdims=True), 1e-9)
    p.extra.pop("imp", None)
    return clean(p)


def clean(p, area=1e-10):
    t = p.lv[p.tris()] if (p.lt == 3).all() else None
    if t is None:
        return p
    a = np.linalg.norm(np.cross(p.co[t[:, 1]] - p.co[t[:, 0]], p.co[t[:, 2]] - p.co[t[:, 0]]), axis=1)
    ok = a > area
    # collapsing can leave two faces on the same three corners; Blender's validate() drops one of them
    _, first = np.unique(np.sort(t, 1), axis=0, return_index=True)
    one = np.zeros(len(t), bool)
    one[first] = True
    return p.keep_faces(ok & one)


def join(parts):
    """One Part from several; adds face array part_id."""
    co, lt, lv, uv, W, pid, off = [], [], [], [], [], [], 0
    keys = set().union(*[p.extra.keys() for p in parts])
    ex = {k: [] for k in keys}
    for i, p in enumerate(parts):
        co.append(p.co); lt.append(p.lt); lv.append(p.lv + off); uv.append(p.uv); W.append(p.W)
        pid.append(np.full(len(p.lt), i))
        for k in keys:
            ex[k].append(p.extra.get(k, np.zeros(len(p.co))))
        off += len(p.co)
    j = mh.Part("joined", np.concatenate(co), np.concatenate(lt), np.concatenate(lv), np.concatenate(uv), np.concatenate(W),
                extra={k: np.concatenate(v) for k, v in ex.items()})
    j.pid = np.concatenate(pid)
    return j


def _islands(me, uvl):
    """Island id per polygon from UV connectivity."""
    n = len(me.polygons)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
    uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get("uv", uv)
    uv = np.round(uv.reshape(-1, 2), 6)
    lt = np.empty(n, np.int32); me.polygons.foreach_get("loop_total", lt)
    pol = np.repeat(np.arange(n), lt)
    ls = np.concatenate([[0], np.cumsum(lt)[:-1]])
    nxt = np.arange(len(lv)) + 1
    nxt[ls + lt - 1] = ls
    a = np.concatenate([lv[:, None], uv], 1)
    b = a[nxt]
    sw = lv > lv[nxt]
    e = np.where(sw[:, None], np.concatenate([b, a], 1), np.concatenate([a, b], 1))
    _, inv = np.unique(e, axis=0, return_inverse=True)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = coo_matrix((np.ones(len(inv)), (inv.ravel(), pol)), shape=(inv.max() + 1, n)).tocsr()
    return connected_components(m.T @ m, directed=False)[1]


def unwrap(parts, scales, size=1024, pad=5, smart=(), angle=66, sew=True):
    """Joins the low parts, unwraps each along its old seams (or by smart projection for names in `smart`),
    scales islands by importance and packs one atlas. Returns the joined Part with the new UVs."""
    done = []
    for p in parts:
        o = _obj(p, None)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        if p.name in smart:
            bpy.ops.uv.smart_project(angle_limit=np.radians(angle), island_margin=0.0, area_weight=0.6, correct_aspect=False, scale_to_bounds=False)
        else:
            bpy.ops.uv.select_all(action="SELECT")
            bpy.ops.uv.seams_from_islands(mark_seams=True, mark_sharp=False)
            bpy.ops.uv.unwrap(method="ANGLE_BASED", fill_holes=False, correct_aspect=False, margin=0.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        q = mh.from_object(o, None, p.name, p.mat, W=p.W)
        q.isl = _islands(o.data, o.data.uv_layers.active)
        bpy.data.objects.remove(o)
        # equal texel density inside the part, island by island
        t = q.tris()
        assert (q.lt == 3).all()
        a3 = np.linalg.norm(np.cross(q.co[q.lv[t[:, 1]]] - q.co[q.lv[t[:, 0]]], q.co[q.lv[t[:, 2]]] - q.co[q.lv[t[:, 0]]]), axis=1)
        uv = q.uv
        d1, d2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
        a2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
        ni = q.isl.max() + 1
        s3, s2 = np.bincount(q.isl, a3, ni), np.bincount(q.isl, a2, ni)
        k = np.sqrt(s3 / np.maximum(s2, 1e-14)) * scales.get(p.name, 1.0)
        fs = getattr(p, "face_scale", None)
        if fs is not None:
            k = k * (np.bincount(q.isl, a3 * fs, ni) / np.maximum(np.bincount(q.isl, a3, ni), 1e-14))
        li = np.repeat(q.isl, q.lt)
        cnt = np.bincount(li, minlength=ni)
        cen = np.stack([np.bincount(li, uv[:, c], ni) / cnt for c in (0, 1)], -1)
        q.uv = (uv - cen[li]) * k[li][:, None]
        done.append(q)
    j = join(done)
    o = _obj(j, None)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="ANY", scale=True, merge_overlap=False,
                            margin_method="FRACTION", margin=pad / size, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    r = mh.from_object(o, None, "atlas", W=j.W)
    r.pid = j.pid
    r.extra = j.extra
    r.nisl = int(_islands(o.data, o.data.uv_layers.active).max() + 1)
    bpy.data.objects.remove(o)
    return r


def shading(part, sharp_deg=None):
    """Per-loop normals and tangents exactly as Blender and Godot (MikkTSpace) see them."""
    o = _obj(part, None)
    me = o.data
    if sharp_deg:
        bpy.ops.object.shade_smooth_by_angle(angle=np.radians(sharp_deg), keep_sharp_edges=False)
        apply_all(o)
        me = o.data
    me.calc_tangents(uvmap=me.uv_layers.active.name)
    n = len(me.loops)
    no = np.empty(n * 3, np.float32); me.loops.foreach_get("normal", no)
    ta = np.empty(n * 3, np.float32); me.loops.foreach_get("tangent", ta)
    bs = np.empty(n, np.float32); me.loops.foreach_get("bitangent_sign", bs)
    me.free_tangents()
    bpy.data.objects.remove(o)
    return no.reshape(-1, 3).astype(float), np.concatenate([ta.reshape(-1, 3), bs[:, None]], 1).astype(float)


def bake_ao(part, size=512, samples=24, distance=0.35, threads=8, others=()):
    """Ambient occlusion of the finished low mesh in its own atlas (Cycles, CPU). others: Parts that only cast."""
    near = [_obj(q, None, "near") for q in others]
    o = _obj(part, None, "ao")
    img = bpy.data.images.new("ao", size, size, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    m = bpy.data.materials.new("ao")
    m.use_nodes = True
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = img
    nt.nodes.active = n
    o.data.materials.append(m)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.render.threads_mode = "FIXED"
    sc.render.threads = threads
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = distance
    sc.render.bake.margin = 8
    bpy.ops.object.bake(type="AO", margin=8, use_clear=True)
    a = np.empty(size * size * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(size, size, 4)[::-1, :, 0].copy()
    for q in near + [o]:
        bpy.data.objects.remove(q)
    bpy.data.images.remove(img)
    bpy.data.materials.remove(m)
    return a
