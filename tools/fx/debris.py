"""debris.glb: sixteen small low-poly pieces that explosions throw around (30 to 200 triangles, about 0.25 m, origin in the centre of mass).

    blender -b --factory-startup --python debris.py -- [--preview]

--preview also renders shots/fx/debris.png. Everything is modelled here from fixed seeds; materials are plain colours, replace them by name."""
import json
import math
import os
import struct
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "fx", "debris.glb")
TMP = os.path.join(ROOT, ".cache", "fx", "debris.glb")
SHOT = os.path.join(ROOT, "shots", "fx", "debris.png")
SIZE = 0.25

#            colour (linear)          metal rough alpha
LOOK = {"rock": ((0.215, 0.130, 0.080), 0.0, 0.92, 1.0), "wood": ((0.230, 0.125, 0.055), 0.0, 0.85, 1.0), "metal": ((0.230, 0.215, 0.200), 0.9, 0.48, 1.0),
        "meat": ((0.200, 0.016, 0.012), 0.0, 0.32, 1.0), "bone": ((0.560, 0.440, 0.290), 0.0, 0.55, 1.0), "glass": ((0.420, 0.520, 0.480), 0.0, 0.06, 0.35),
        "rubber": ((0.018, 0.017, 0.016), 0.0, 0.82, 1.0)}


# ---------------------------------------------------------------- building blocks

def rand_dir(rng):
    v = Vector(rng.standard_normal(3))
    return v.normalized()


def fbm(p, scale, seed, octaves=3):
    q = Vector(p) * scale + Vector((seed * 7.13, seed * 3.71, seed * 1.37))
    return noise.fractal(q, 1.0, 2.0, octaves)


def cut(bm, co, no):
    """Chop off everything on the far side of a plane and close the wound."""
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no, clear_outer=True)
    e = [g for g in r["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
    if len(e) > 2:
        bmesh.ops.contextual_create(bm, geom=e)


def loft(bm, rings, close_start=True, close_end=True):
    """Skin a list of rings (lists of points, all of the same length)."""
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if close_start:
        bm.faces.new(vs[0][::-1])
    if close_end:
        bm.faces.new(vs[-1])
    return vs


def box(bm, c, half, rot=None, taper=1.0):
    vs = []
    for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
        t = taper if sz > 0 else 1.0
        p = Vector((sx * half[0] * t, sy * half[1] * t, sz * half[2]))
        vs.append(bm.verts.new((rot @ p if rot else p) + Vector(c)))
    for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([vs[i] for i in f])
    return vs


# ---------------------------------------------------------------- the pieces

def rock(seed, scale, cuts, worn):
    """A stone split along flat planes, then the edges worn round."""
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=3.0)
    for _ in range(cuts):
        n = rand_dir(rng)
        cut(bm, n * rng.uniform(0.66, 0.96), n)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    bmesh.ops.dissolve_degenerate(bm, dist=0.10, edges=bm.edges[:])
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(6), verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > math.radians(24)], offset=worn, segments=1, affect="EDGES", profile=0.6, clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for v in bm.verts:
        v.co += v.normal * 0.045 * fbm(v.co, 2.2, seed)
    return bm


def splinter(seed, strands, w, h, blunt, bend):
    """Wood torn along the grain: slivers grown together in the middle, each ending somewhere else. blunt: share of ends snapped off."""
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    n = strands
    edge = np.linspace(-w, w, n + 1) + np.concatenate([[0], rng.normal(0, 0.10 * w, n - 1), [0]])
    drift = rng.normal(0, 0.05, n + 1)
    for k in range(n):
        ends = []
        for side in (-1, 1):
            far = rng.uniform(0.42, 1.0) if rng.random() > 0.35 else rng.uniform(0.85, 1.0)
            ends.append((side * far, rng.random() < blunt))
        top, low = h * rng.uniform(0.72, 1.12), -h * rng.uniform(0.72, 1.12)
        rings = []
        xs = [ends[0][0], ends[0][0] * 0.62, 0.0, ends[1][0] * 0.60, ends[1][0]]
        for i, x in enumerate(xs):
            tip = i in (0, 4)
            snapped = tip and ends[0 if i == 0 else 1][1]
            f = (0.55 if snapped else 0.06) if tip else rng.uniform(0.90, 1.0)
            y0, y1 = [edge[k + q] + drift[k + q] * x * w * 2 for q in (0, 1)]
            c = (y0 + y1) / 2 + (rng.uniform(-0.3, 0.3) * (y1 - y0) if tip else 0)
            zc = (top + low) / 2 + (rng.uniform(-0.6, 0.6) * h if tip else 0)
            ring = []
            for sy, z in ((-1, low), (1, low), (1, top), (-1, top)):
                xx = x + (rng.uniform(-0.13, 0.13) if snapped else rng.uniform(-0.02, 0.02))
                ring.append(Vector((xx, c + sy * (y1 - y0) / 2 * f * 1.02, zc + (z - (top + low) / 2) * f + bend * x * x + rng.normal(0, 0.006))))
            rings.append(ring)
        loft(bm, rings)
    return bm


def scrap(seed, nx, ny, length, width, curl, crease, dent, thick=0.016, hole=None):
    """Torn, bent sheet metal with thickness."""
    rng = np.random.default_rng(seed)
    g = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx * 2 - 1, j / ny * 2 - 1
            rim = i in (0, nx) or j in (0, ny)
            u += rng.normal(0, 0.055 if not rim else 0.12) * 2 / nx * 2
            v += rng.normal(0, 0.055 if not rim else 0.17) * 2 / ny * 2
            if (i in (0, nx)) and (j in (0, ny)):                            # corners torn off at random
                k = rng.uniform(0.62, 1.05)
                u, v = u * k, v * rng.uniform(0.62, 1.05)
            u, v = max(-1.12, min(1.12, u)), max(-1.22, min(1.22, v))
            x, y = u * length, v * width
            z = dent * fbm((x, y, 0), 1.6, seed, 2)
            z += crease * abs(x * 0.6 + y * 0.8 - 0.12)
            a = curl * x                                                    # rolled up along the length
            p = Vector((math.sin(a) / curl, y, (1 - math.cos(a)) / curl)) if abs(curl) > 1e-3 else Vector((x, y, 0))
            p += Vector((-math.sin(a) * z, 0, math.cos(a) * z)) if abs(curl) > 1e-3 else Vector((0, 0, z))
            g[i, j] = p
    bm = bmesh.new()
    top = {}
    skip = hole or ()
    for q, p in g.items():
        top[q] = bm.verts.new(p)
    for i in range(nx):
        for j in range(ny):
            if (i, j) in skip:
                continue
            c = [top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1]]
            if (i + j) % 2:
                bm.faces.new(c[:3])
                bm.faces.new((c[0], c[2], c[3]))
            else:
                bm.faces.new((c[0], c[1], c[3]))
                bm.faces.new(c[1:])
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)
    return bm


def meat(seed, scale, tris, tags, torn):
    """A torn lump: soft bulges, one ripped side, a few tags of tissue."""
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    pull = [(rand_dir(rng), rng.uniform(0.45, 0.95), rng.uniform(16, 34)) for _ in range(tags)]
    side = rand_dir(rng)
    for v in bm.verts:
        d = v.co.normalized()
        r = 1 + 0.34 * fbm(d, 1.5, seed, 2) + 0.13 * fbm(d, 4.0, seed + 1, 2)
        f = max(0.0, d.dot(side))
        r -= torn * f ** 1.5 * (0.60 + 0.55 * fbm(d, 5.0, seed + 2, 2))       # the ripped side is hollow and stringy
        for t, l, k in pull:
            r += l * math.exp(k * (d.dot(t) - 1))
        v.co = Vector((d.x * r * scale[0], d.y * r * scale[1], d.z * r * scale[2]))
    me = bpy.data.meshes.new("tmp")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("tmp", me)
    bpy.context.collection.objects.link(ob)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = tris / 1280 if len(me.polygons) == 1280 else tris / len(me.polygons)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    bm.from_mesh(ev.to_mesh())
    bpy.data.objects.remove(ob)
    return bm


def bone_end(seed):
    """Broken long bone: knuckle on one side, splintered hollow break on the other."""
    rng = np.random.default_rng(seed)
    n, rings = 8, []
    prof = [(-0.98, 0.150, 0), (-0.60, 0.140, 0), (-0.10, 0.135, 0), (0.34, 0.160, 0.03), (0.62, 0.235, 0.16), (0.82, 0.275, 0.34), (0.96, 0.200, 0.42)]
    for i, (x, r, lobes) in enumerate(prof):
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            q = r * (1 + lobes * math.cos(2 * a)) * (1 + 0.05 * rng.normal())
            xx = x + (rng.uniform(-0.02, 0.34) * (0.4 + 0.6 * (k % 2)) if i == 0 else 0) + (0.10 * lobes * math.cos(2 * a) if i > 4 else 0)
            ring.append(Vector((xx, q * math.cos(a), 0.86 * q * math.sin(a) + 0.03 * math.sin(2.2 * x))))
        rings.append(ring)
    hollow = [Vector((p.x + 0.05, p.y * 0.60, p.z * 0.60)) for p in rings[0]]
    deep = [Vector((-0.45, p.y * 0.40, p.z * 0.40)) for p in rings[0]]
    bm = bmesh.new()
    loft(bm, [deep, hollow] + rings)
    return bm


def bone_rib(seed):
    rng = np.random.default_rng(seed)
    bm, rings, n = bmesh.new(), [], 6
    for i in range(9):
        t = i / 8 * 2 - 1
        a = 0.95 * t
        c = Vector((math.sin(a) * 1.05, 0, math.cos(a) * 1.05))
        out, side = Vector((math.sin(a), 0, math.cos(a))), Vector((0, 1, 0))
        w, h = 0.150 * (1 - 0.25 * t) * (1 + 0.05 * rng.normal()), 0.070 * (1 + 0.10 * rng.normal())
        ring = []
        for k in range(n):
            b = 2 * math.pi * k / n + 0.35
            p = c + side * w * math.cos(b) + out * h * math.sin(b)
            if i in (0, 8):                                                  # snapped ends
                along = Vector((math.cos(a), 0, -math.sin(a)))
                p += along * rng.uniform(-0.17, 0.17) * (1 if k % 2 else 0.3)
            ring.append(p)
        rings.append(ring)
    for r, s in ((rings[0], 1), (rings[-1], -1)):
        pass
    cap0 = [p.lerp(sum(rings[0], Vector()) / n, 0.45) + (rings[1][k] - p) * 0.30 for k, p in enumerate(rings[0])]
    cap1 = [p.lerp(sum(rings[-1], Vector()) / n, 0.45) + (rings[-2][k] - p) * 0.30 for k, p in enumerate(rings[-1])]
    loft(bm, [cap0] + rings + [cap1])
    return bm


def glass(seed):
    """A long shard, slightly curved like a car window, edges chipped."""
    rng = np.random.default_rng(seed)
    p = [(-1.0, -0.10), (-0.52, -0.40), (-0.05, -0.46), (0.36, -0.30), (0.74, -0.22), (1.02, 0.03), (0.52, 0.12), (0.16, 0.34), (-0.20, 0.27), (-0.66, 0.20)]
    p = [(x + rng.normal(0, 0.02), y + rng.normal(0, 0.02)) for x, y in p]
    bm = bmesh.new()

    def ring(z, shrink):
        return [Vector((x * (1 - shrink) + rng.normal(0, 0.006), y * (1 - 2 * shrink), z - 0.13 * x * x)) for x, y in p]
    loft(bm, [ring(-0.022, 0.030), ring(0.004, 0.0), ring(0.022, 0.018)])
    return bm


def bolt():
    bm = bmesh.new()
    def hexa(z, r, turn=0.0):
        return [Vector((r * math.cos(a), r * math.sin(a), z)) for a in [math.pi / 3 * k + turn for k in range(6)]]
    loft(bm, [hexa(0.60, 0.40), hexa(0.64, 0.445), hexa(0.93, 0.445), hexa(1.00, 0.36)])
    rings, z = [], 0.62
    for i, r in enumerate((0.205, 0.205, 0.225, 0.175, 0.225, 0.175, 0.225, 0.175, 0.150)):
        z = (0.62, 0.02, -0.10, -0.24, -0.38, -0.52, -0.66, -0.82, -0.98)[i]
        bow = 0.10 * max(0.0, 0.2 - z) ** 2                                  # bent by the blast
        rings.append([Vector((r * math.cos(a) + bow, r * math.sin(a), z + (0.05 * a / 3.1 if 1 < i < 8 else 0))) for a in [2 * math.pi * k / 7 for k in range(7)]])
    loft(bm, rings[::-1])
    return bm


def tyre(seed):
    """Piece of tread with sidewall stubs, torn off across."""
    rng = np.random.default_rng(seed)
    bm, R = bmesh.new(), 1.35
    prof = [(-0.62, -0.30), (-0.60, -0.02), (-0.46, 0.05), (0.0, 0.075), (0.46, 0.05), (0.60, -0.02), (0.60, -0.20), (0.50, -0.09), (0.0, -0.055), (-0.52, -0.10)]
    rings = []
    A = [-0.66, -0.36, -0.05, 0.27, 0.62]
    for i, a in enumerate(A):
        ring = []
        for y, z in prof:
            aa = a + (rng.normal(0, 0.085) if i in (0, len(A) - 1) else 0)
            r = R + z + rng.normal(0, 0.006)
            ring.append(Vector((math.sin(aa) * r, y * (1 + rng.normal(0, 0.012)), math.cos(aa) * r)))
        rings.append(ring)
    loft(bm, rings[::-1])
    for k in range(4):                                                       # tread blocks, two staggered rows
        for s in (-1, 1):
            a = -0.47 + 0.28 * k + 0.12 * (s > 0) + rng.normal(0, 0.012)
            rot = Matrix.Rotation(a, 3, "Y") @ Matrix.Rotation(0.30 * s, 3, "Z")
            h = rng.uniform(0.050, 0.066)
            box(bm, Vector((math.sin(a) * (R + 0.105), s * 0.28, math.cos(a) * (R + 0.105))), (0.096, 0.215, h), rot, 0.90)
    return bm


PIECES = [
    ("rock_1", "rock", lambda: rock(3, (1.0, 0.74, 0.58), 15, 0.060), 46), ("rock_2", "rock", lambda: rock(8, (1.0, 0.86, 0.72), 17, 0.050), 46),
    ("rock_3", "rock", lambda: rock(21, (1.0, 0.52, 0.40), 13, 0.045), 46), ("splinter_1", "wood", lambda: splinter(4, 5, 0.27, 0.085, 0.45, 0.05), 28),
    ("splinter_2", "wood", lambda: splinter(18, 3, 0.115, 0.075, 0.20, -0.07), 28), ("scrap_1", "metal", lambda: scrap(6, 4, 4, 1.0, 0.72, 0.55, 0.30, 0.16), 32),
    ("scrap_2", "metal", lambda: scrap(41, 8, 2, 1.5, 0.30, 1.15, 0.05, 0.10), 32), ("scrap_3", "metal", lambda: scrap(25, 5, 4, 1.0, 0.80, -0.35, -0.55, 0.34, hole=((2, 1), (2, 2))), 32),
    ("meat_1", "meat", lambda: meat(5, (1.0, 0.72, 0.50), 176, 3, 0.75), 80), ("meat_2", "meat", lambda: meat(14, (1.0, 0.55, 0.42), 160, 4, 0.55), 80),
    ("meat_3", "meat", lambda: meat(30, (1.0, 0.86, 0.34), 168, 5, 0.60), 80), ("bone_1", "bone", lambda: bone_end(2), 48), ("bone_2", "bone", lambda: bone_rib(9), 48),
    ("glass_1", "glass", lambda: glass(3), 24), ("bolt_1", "metal", bolt, 36), ("tyre_chunk_1", "rubber", lambda: tyre(7), 40),
]


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    col, metal, rough, alpha = LOOK[name]
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    return m


def finish(name, mat, bm, angle):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    co = np.array([v.co for v in bm.verts])
    s = SIZE / (co.max(0) - co.min(0)).max()
    tot, c = 0.0, Vector()
    for f in bm.faces:
        a = f.calc_area()
        tot, c = tot + a, c + f.calc_center_median() * a
    c /= tot
    for v in bm.verts:
        v.co = (v.co - c) * s
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:                                                       # box projection, 0.25 m = one tile
        k = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loops:
            p = l.vert.co / SIZE
            l[uv].uv = ((p.y, p.z), (p.x, p.z), (p.x, p.y))[k]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material(mat))
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(angle))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    if mat != "meat":                                                        # big flat faces stay flat, only the worn edges look round
        m = ob.modifiers.new("normals", "WEIGHTED_NORMAL")
        m.keep_sharp, m.weight, m.mode = True, 80, "FACE_AREA"
    return ob


def check(path):
    """Read the file back the way an engine does."""
    with open(path, "rb") as f:
        b = f.read()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20 + n])
    assert not g.get("cameras") and "KHR_lights_punctual" not in g.get("extensionsUsed", [])
    for nd in g["nodes"]:
        p = g["meshes"][nd["mesh"]]["primitives"]
        assert len(p) == 1, nd["name"]
        ac = g["accessors"]
        pos = ac[p[0]["attributes"]["POSITION"]]
        size = [round(hi - lo, 3) for lo, hi in zip(pos["min"], pos["max"])]
        t = ac[p[0]["indices"]]["count"] // 3
        moved = [k for k in ("translation", "rotation", "scale", "matrix") if k in nd]
        print(f"  {nd['name']:14s} {t:4d} triangles {'' if 30 <= t <= 200 else '<<<<'} {pos['count']:4d} vertices  size {size}  {g['materials'][p[0]['material']]['name']}  {'MOVED ' + str(moved) if moved else ''}")
    print(f"  {len(g['nodes'])} nodes, {len(b) // 1024} kB, materials {[m['name'] for m in g['materials']]}")


def preview(obs):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "OPTIX"
        pr.get_devices()
        for d in pr.devices:
            d.use = d.type == "OPTIX"
        sc.cycles.device = "GPU"
    except Exception as e:
        print("no GPU for the preview:", e)
    sc.cycles.samples = 96
    sc.cycles.use_denoising = False
    sc.render.threads_mode, sc.render.threads = "FIXED", 6
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new("floor", me)
    m = bpy.data.materials.new("floor")
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.42, 0.29, 0.18, 1)
    me.materials.append(m)
    bpy.context.collection.objects.link(fl)
    rng = np.random.default_rng(2)
    for k, ob in enumerate(obs):
        for j in range(2):                                                   # two views of each
            o = ob if j == 0 else ob.copy()
            if j:
                bpy.context.collection.objects.link(o)
            o.rotation_euler = (0.5 + 1.9 * j, 0.25 - 0.5 * j, 0.6 + 1.4 * j + 0.3 * k)
            o.location = ((k % 8 - 3.5) * 0.36, (0.52 if k < 8 else -0.24) - 0.33 * j, 0)
            bpy.context.view_layer.update()
            o.location.z = -min((o.matrix_world @ v.co).z for v in o.data.vertices) + 0.002
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 4.2, 0.02, (1, 0.86, 0.68)
    sun.rotation_euler = (math.radians(52), 0, math.radians(-38))
    bpy.context.collection.objects.link(sun)
    w = bpy.data.worlds.new("w")
    sc.world = w
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None) if w.node_tree else None
    if bg:
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.36, 0.48, 0.70, 1), 0.55
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 3.0
    cam.location, cam.rotation_euler = (0, -2.2, 3.4), (math.radians(33), 0, 0)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 2000, 1000
    sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = SHOT
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = [finish(n, m, f(), a) for n, m, f, a in PIECES]
    bpy.ops.export_scene.gltf(filepath=TMP, export_format="GLB", export_yup=True, export_apply=True, export_cameras=False, export_lights=False,
                              export_animations=False, export_vertex_color="NONE", export_extras=False)
    check(TMP)
    if "--preview" in argv:
        preview(obs)
    if "--dry" not in argv:
        os.replace(TMP, OUT)
        print("saved", OUT)


main()
