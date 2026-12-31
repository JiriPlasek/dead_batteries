"""Group 2, second half: finished cars in cases, half built ones, wheels, chargers, cells, magnifier lamp, transmitter in its cradle (set models, with glow).

The cars are the game's own at 1:64: a light copy of each is made here and the look of the full model is baked onto it. group_models.py [--quick]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roomkit import *       # noqa: E402,F401,F403
from roomkit import CM, M4, MM, Combo, Geo, Part, Prop, Sh, argv, bake, ball, bare, bounds, box, bpy, catmull, circle, cloth, cyl, dirty, flatmap, game, glass, join, lathe, lin, math, mm, np, on_floor, \
    painted, plastic, plate, printed, reset, rod, rrect, boxmap, lit, sweep, torus, tube, wood, FRONT, PI, TAU, R, T, Matrix, Vector         # noqa: E402
from mathutils.bvhtree import BVHTree           # noqa: E402

import boxart           # noqa: E402

rng = np.random.default_rng
CARS = ("repo", "widowmaker", "fat_tony", "mr_drippy", "last_ride", "low_life")


def model_materials():
    bare("steel", "#b1ada4", 0.26, rust=0.08, dirt=0.6, dust=0.0)
    bare("steel_dark", "#6d6a66", 0.42, rust=0.25, dirt=0.9)
    bare("contact", "#b9b5aa", 0.3, rust=0.45, dirt=0.8, dust=0.0)
    bare("brass", "#b08a4a", 0.32, rust=0.0, dirt=0.9, dust=0.0)
    plastic("black_plastic", "#141311", 0.42, dirt=0.5, dust=0.3)
    plastic("case_base", "#110f0d", 0.30, dirt=0.4, dust=0.35)
    glass("glass_case", "#cdd6d0", 0.045, 0.03)
    glass("glass_edge", "#c4cec8", 0.20, 0.08)
    glass("glass_lens", "#dce8e6", 0.16, 0.02)
    for i in CARS:
        printed("plate_" + i, "plate_%s.png" % i, 0.32, dirt=0.25, paper="#a88b4a", wear=0.4, r=0.0005)
    s = Sh("felt")
    s.out(s.shade(lin("#2c3a2c"), s.add(0.75, s.mul(s.noise(300, 4), 0.5))), 0.98, 0.0, s.noise(900, 3), 0.5)
    wood("block", "#4d3a26", "#8a6f4c", 0.85, wear=0.8, axis=(1, 14, 14), scale=60, dirt=0.8)
    s = Sh("tape")
    s.out(s.shade(lin("#c2a86a"), s.add(0.85, s.mul(s.noise(1.0, 4, vec=s.pos((400, 60, 400))), 0.3))), 0.8)
    s = Sh("tin_lid")
    c, ro = dirty(s, s.shade(lin("#7a1f16"), s.add(0.85, s.mul(s.noise(40, 4), 0.3))), 0.35, amount=0.7, dust=0.2)
    e = s.mul(s.edge(0.001), 0.8)
    s.out(s.mix(c, lin("#a59f92"), e), ro, s.mul(e, 0.9))
    printed("charger_face", "charger_face.png", 0.45, dirt=0.4, paper="#5b5b5f", wear=0.4, dust=0.2)
    plastic("charger_body", "#26262a", 0.5, dirt=0.7, dust=0.3)
    printed("charger_big", "charger_big.png", 0.42, dirt=0.8, paper="#8a857b", wear=0.9, r=0.0012, tone=0.72)
    painted("charger_case", "#6a1b11", "#8a857b", 0.45, wear=0.9, r=0.0012, rust=0.5, dirt=1.0, dust=0.3)
    s = Sh("meter")
    c, _ = s.img("charger_meter.png", extend="EXTEND")
    s.out(s.shade(c, 1.15), 0.10)
    lit("glow_green", "#8ef03a", 1.3)
    lit("glow_red", "#ff2a18", 4.0)
    lit("glow_amber", "#ffab3d", 3.0)
    lit("lamp_warm", "#ffc27a", 5.0)
    s = Sh("led_off")
    s.out(lin("#3a0d08"), 0.2)
    for n, c in (("lead_red", "#8f1d12"), ("lead_black", "#171614"), ("cable", "#1b1a18")):
        s = Sh(n)
        c, ro = dirty(s, lin(c), 0.5, amount=0.4, dust=0.15)
        s.out(c, ro)
    for n in ("cell_aa", "cell_d"):
        printed(n, n + ".png", 0.28, dirt=0.15, paper="#a9a498", wear=0.5, r=0.0005, extend="REPEAT")
        s = Sh(n + "_old")                                                      # has been in a drawer for eleven years
        c, _ = s.img(n + ".png", extend="REPEAT")
        L = 0.049 if n == "cell_aa" else 0.059
        q = s.n("ShaderNodeSeparateXYZ")
        s.put(q.inputs[0], s.uv())
        v = q.outputs[1]
        cr = s.ss(0.50, 0.60, s.add(s.mul(s.noise(170, 6, 0.75), 0.75), s.mul(s.sub(0.36, v), 0.75)))
        ru = s.ss(0.46, 0.64, s.add(s.mul(s.noise(60, 5, 0.65, seed=3.0), 0.8), s.mul(s.sub(0.5, v), 0.35)))
        c = s.mix(s.shade(s.mix(c, lin("#7a7360"), 0.35), 0.8), lin("#5a3218"), s.mul(ru, 0.8))
        crust = s.mix(lin("#b3b8a2"), lin("#4f8a7c"), s.ss(0.4, 0.66, s.noise(170, 4, seed=5.0)))
        c = s.mix(c, crust, cr)
        s.out(c, s.mixf(0.55, 0.95, cr), 0.0, s.add(s.mul(cr, s.add(0.5, s.noise(300, 4)))), 1.0, depth=0.0015)
        del L
    s = Sh("crust")
    n = s.noise(210, 6, 0.75)
    c = s.mix(s.mix(lin("#9aa08a"), lin("#46796d"), s.ss(0.40, 0.66, s.noise(170, 4, seed=5.0))), lin("#6a4a2a"), s.mul(s.ss(0.5, 0.7, s.noise(260, 4, seed=8.0)), 0.5))
    s.out(s.shade(c, s.add(0.55, s.mul(n, 0.8))), 0.97, 0.0, n, 1.0, depth=0.0016)
    bare("cell_end", "#b5b1a6", 0.28, rust=0.1, dirt=0.4, dust=0.0)
    bare("cell_end_old", "#8a7f6c", 0.6, rust=1.0, dirt=1.0, dust=0.0, stain="#6a4020")
    s = Sh("seal")
    s.out(lin("#1a1918"), 0.6)
    s = Sh("wrap_green")                                                        # shrink wrap round a pack
    rid = s.ss(0.0, 0.10, s.math("ABSOLUTE", s.sub(s.noise(1.0, 4, 0.6, vec=s.pos((60, 160, 60)), dist=0.5), 0.5)))
    c, ro = dirty(s, s.shade(lin("#7d9c26"), s.add(0.85, s.mul(rid, 0.2))), 0.22, amount=0.5, dust=0.1)
    s.out(c, ro, 0.0, rid, 0.35, depth=0.0008)
    s = Sh("enamel_cream")                                                      # lamp
    c, ro = dirty(s, s.mix(lin("#c9bd9b"), lin("#a8925e"), s.ss(0.35, 0.8, s.noise(9, 4))), 0.32, amount=0.9, dust=0.25)
    e = s.mul(s.ss(0.42, 0.6, s.add(s.mul(s.edge(0.0012), 0.62), s.mul(s.noise(70, 6, 0.7), 0.45))), 0.9)
    s.out(s.mix(c, lin("#3a2a1c"), e), ro, 0.0, s.mul(e, -1.0), 0.2)
    s = Sh("reflector")
    s.out(lin("#cfc7b0"), 0.35)
    printed("cradle", "cradle.png", 0.42, dirt=0.35, paper="#4a4a4e", wear=0.4)
    s = Sh("primer")
    c = s.shade(lin("#83847e"), s.add(0.92, s.mul(s.noise(200, 4), 0.16)))
    s.out(c, 0.85, 0.0, s.noise(1400, 2), 0.12)


# ---------------------------------------------------------------- our cars at 1:64

def whole(objs, name, m):
    """Mesh objects joined, with the matrix m applied: one object at the origin."""
    obs = [o for o in objs if o.type == "MESH"]
    for o in obs:
        w = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(Matrix([list(r) for r in m]) @ w)
        o.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


def light(high, tris, voxel, name, keep_under=True):
    """One closed skin over everything a model is made of, cut down to about so many triangles. What cannot be seen from outside
    is dropped, but only well away from what can be seen."""
    low = high.copy()
    low.data = high.data.copy()
    low.name = low.data.name = name
    bpy.context.scene.collection.objects.link(low)
    bpy.ops.object.select_all(action="DESELECT")
    low.select_set(True)
    bpy.context.view_layer.objects.active = low

    def use(kind, **kw):
        md = low.modifiers.new("m", kind)
        for a, b in kw.items():
            setattr(md, a, b)
        bpy.ops.object.modifier_apply(modifier="m")
    use("REMESH", mode="VOXEL", voxel_size=voxel, adaptivity=0.0)
    n = sum(len(p.vertices) - 2 for p in low.data.polygons)
    use("DECIMATE", ratio=min(1.0, 30000 / n))
    me = low.data
    tree = BVHTree.FromObject(low, bpy.context.evaluated_depsgraph_get())
    N = 60
    g = np.arange(N) + 0.5
    ph, th = np.arccos(1 - 2 * g / N), PI * (1 + 5 ** 0.5) * g
    D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
    if not keep_under:
        D = D[D[:, 2] > -0.45]
    seen = np.zeros(len(me.vertices), bool)
    for p in me.polygons:
        c, nr = p.center + p.normal * voxel * 0.25, np.array(p.normal)
        if any(tree.ray_cast(c, Vector(d))[0] is None for d in D[D @ nr > 0.05]):
            seen[list(p.vertices)] = True
    E = np.array([e.vertices[:] for e in me.edges])
    for _ in range(4):                                                          # four rows of faces further in
        k = seen[E[:, 0]] | seen[E[:, 1]]
        seen[E[k].reshape(-1)] = True
    hidden = [p.index for p in me.polygons if not seen[list(p.vertices)].any()]
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in hidden], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    left = set(bm.verts)                                                        # crumbs of the voxel grid
    while left:
        stack, isl = [left.pop()], []
        while stack:
            v = stack.pop()
            isl.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in left:
                    left.discard(w)
                    stack.append(w)
        if len(isl) < 40:
            bmesh.ops.delete(bm, geom=isl, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    use("DECIMATE", ratio=min(1.0, tris / n))
    use("TRIANGULATE")
    for l in list(me.uv_layers):
        me.uv_layers.remove(l)
    for c in list(me.color_attributes):
        me.color_attributes.remove(c)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if me.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    me.set_sharp_from_angle(angle=math.radians(50))
    lo, hi = bounds(low)
    print("LIGHT", name, len(me.polygons), "tris, hidden", len(hidden), (hi - lo).round(4), flush=True)
    return boxmap(low)


def load_car(id_, wheels=True, body=True, primer=False):
    _, new = boxart.bring("vehicles/%s.glb" % id_, id_)
    own = [o for o in new if o.type == "MESH" and ((o.name.startswith("wheel") and wheels) or (not o.name.startswith("wheel") and body))]
    for o in [o for o in new if o.type == "MESH" and o not in own]:
        bpy.data.objects.remove(o)
    if primer:
        for o in own:
            if not o.name.startswith("wheel"):
                for i, m in enumerate(o.data.materials):
                    if m.name.split(".")[0] not in ("rubber", "tyre"):
                        o.data.materials[i] = bpy.data.materials["primer"]
    return own


def shrunk(id_, tris, **kw):
    h = whole(load_car(id_, **kw), id_ + "_high", np.diag((1 / 64, 1 / 64, 1 / 64, 1.0)))
    lo, hi = bounds(h)
    h.data.transform(Matrix.Translation((0, -(lo[1] + hi[1]) / 2, -lo[2])))
    return h, light(h, tris, 0.00042, id_ + "_low", keep_under=False)


def case(id_, h):
    """Base with name plate, felt, and a box of clear plastic."""
    W, D, B = 112.0, 56.0, 15.0
    g = [plate(rrect(W, D, 3, 2), B, 1.4, seg=1, mat="case_base"), plate(rrect(W - 12, D - 12, 2, 1), 0.5, 0, mat="felt").move(z=B)]
    pl = plate(np.array([(-37, 0), (37, 0), (37, 12), (-37, 12)], float), 0.7, 0.2, mat="plate_" + id_).rot("x", 90).rot("z", 180).move(0, D / 2 - 0.1, 1.6)
    w, d = W - 5, D - 5
    c = [box(w, d, h, 0, 1, "glass_case").move(z=B + h / 2).filter(lambda q, n: q[2] > B + 0.01)]
    for s in (1, -1):
        for t in (1, -1):
            c.append(box(0.8, 0.8, h, 0, 1, "glass_edge").move(s * (w / 2 - 0.4), t * (d / 2 - 0.4), B + h / 2))
        c.append(box(w - 1.6, 0.8, 0.8, 0, 1, "glass_edge").move(0, s * (d / 2 - 0.4), B + h - 0.4))
        c.append(box(0.8, d - 1.6, 0.8, 0, 1, "glass_edge").move(s * (w / 2 - 0.4), 0, B + h - 0.4))
    return Part(mm(g + [pl] + c), maps={"plate_" + id_: FRONT(74, 12, 1.6)}, dens={None: 0.45, "plate_" + id_: 2.2})


ABOUT = {"repo": "The Repo", "widowmaker": "Widowmaker", "fat_tony": "Fat Tony", "mr_drippy": "Mr Drippy", "last_ride": "Last Ride", "low_life": "Low Life"}


def cars(quick):
    out, more = [], []
    for id_, tris, h in (("repo", 2800, 38), ("widowmaker", 3400, 40), ("fat_tony", 3200, 52), ("mr_drippy", 2800, 58), ("last_ride", 2600, 38), ("low_life", 2600, 36)):
        hi, lo = shrunk(id_, tris)
        m = T(0, 0, 15.5 * MM) @ R("z", -62)                                     # three-quarter view through the front pane
        out.append(Prop("car_case_" + id_, [case(id_, h), Part(lo, [m], uv="keep", dens=2.3, high=hi, gap=0.0016)], "Finished %s at 1:64 in a clear case with a name plate." % ABOUT[id_]))
    # Half built. Primer on the body, wheels still to come.
    hi, lo = shrunk("repo", 2400, wheels=False, primer=True)
    lo2 = bounds(hi)
    blk = [box(46, 22, 24, 1.0, 1, "block").move(0, 0, 12), box(30, 19, 1.6, 0.4, 1, "tape").move(2, 0, 24.6)]
    out.append(Prop("model_primer", [Part(mm(blk), dens=0.6), Part(lo, [T(0, 0, 25.2 * MM) @ R("z", 74) @ R("x", 3)], uv="keep", dens=1.8, high=hi, gap=0.0016)], "Body of The Repo in grey primer, taped to a block of wood to dry."))
    del lo2
    own = load_car("mr_drippy", primer=True)
    gone = [o for o in own if o.name.split(".")[0] in ("wheel_fr", "wheel_rr")]
    for o in gone:
        own.remove(o)
        bpy.data.objects.remove(o)
    h = whole(own, "drippy_wip_high", np.diag((1 / 64, 1 / 64, 1 / 64, 1.0)))
    a, b = bounds(h)
    h.data.transform(Matrix.Translation((0, -(a[1] + b[1]) / 2, -a[2])))
    lo = light(h, 2600, 0.00042, "drippy_wip_low", keep_under=False)
    wh, wl = one_wheel("mr_drippy", "wheel_fr", 10)
    prop_ = box(9, 9, 9, 0.6, 1, "block").move(-17, 0, 4.5)
    r = 7.2
    out.append(Prop("model_half", [Part(lo, [R("z", 38)], uv="keep", dens=1.9, high=h, gap=0.0016), Part(mm(prop_), [np.asarray(R("z", 38))], dens=0.5),
                                   Part(wl, [M4(-46, 26, 0, 20), M4(-30, 44, 0, 75)], uv="keep", dens=2.0, high=wh, gap=0.0014)], "Mr Drippy half built: primer, two wheels on, two to go, propped up on a bit of wood."))
    del r
    return out, more


def one_wheel(car, node, n=12):
    """A wheel lying on its inner side; lathe with the look of the real one."""
    _, new = boxart.bring("vehicles/%s.glb" % car, car)
    own = [o for o in new if o.type == "MESH" and o.name.split(".")[0] == node]
    for o in [o for o in new if o.type == "MESH" and o not in own]:
        bpy.data.objects.remove(o)
    w = own[0].matrix_world.copy()
    c = w.translation.copy()
    turn = np.asarray(R("y", -90 if c.x > 0 else 90), float)                     # its outside up
    m = turn @ np.diag((1 / 64, 1 / 64, 1 / 64, 1.0)) @ np.asarray(T(-c.x, -c.y, -c.z), float)
    h = whole(own, "%s_%s_high" % (car, node), m)
    a, b = bounds(h)
    h.data.transform(Matrix.Translation((0, 0, -a[2])))
    v = np.empty(len(h.data.vertices) * 3)
    h.data.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    q = np.hypot(v[:, 0], v[:, 1])
    ro, H = q.max(), v[:, 2].max()
    rim = ro * 0.62
    zi = np.percentile(v[(q < rim * 0.8) & (v[:, 2] > H * 0.4), 2], 70) if ((q < rim * 0.8) & (v[:, 2] > H * 0.4)).any() else H * 0.7
    g = lathe([(ro * 0.80, 0), (ro * 0.97, H * 0.12), (ro, H * 0.5), (ro * 0.97, H * 0.86), (ro * 0.82, H * 0.995), (rim * 1.04, H * 0.97), (rim * 0.92, zi), (0, zi)], n, "seal", caps=(True, False), ang=50)
    ob = roomkit.to_object("%s_%s_low" % (car, node), g, {})
    for l in list(ob.data.uv_layers):
        ob.data.uv_layers.remove(l)
    return h, boxmap(ob)


import roomkit          # noqa: E402


def wheels():
    r = rng(12)
    parts = [Part(mm([lathe([(0, 1), (50, 1), (52, 0), (53, 1.2), (53.4, 9), (54.2, 10), (53.2, 10.6), (52.4, 9.4), (52.0, 2.0), (0, 1.8)], 30, "tin_lid", caps=(False, False), ang=40)]), dens=0.45)]
    spots = []
    for _ in range(400):
        x, y = r.uniform(-42, 42), r.uniform(-42, 42)
        if math.hypot(x, y) < 40 and all(math.hypot(x - a, y - b) > 15.6 for a, b in spots):
            spots.append((x, y))
    kinds = (("repo", "wheel_fl"), ("last_ride", "wheel_rl"), ("low_life", "wheel_fl"))
    at = [[], [], []]
    for i, (x, y) in enumerate(spots[:15]):
        at[i % 3].append(M4(x, y, 1.9, r.random() * 360, r.normal() * 4, r.normal() * 4))
    for i, (x, y) in enumerate(((-12, 9), (14, -10), (4, 18))):                                             # a few on top
        at[i].append(M4(x, y, 9.4, r.random() * 360, 14 * (1 if i % 2 else -1), 9))
    at[1].append(M4(66, 22, 0, 30))
    for (c, n), m in zip(kinds, at):
        hi, lo = one_wheel(c, n)
        parts.append(Part(lo, m, uv="keep", dens=1.9, high=hi, gap=0.0014))
    return Prop("wheel_lid", parts, "Biscuit tin lid full of spare wheels, one of them got away.")


# ---------------------------------------------------------------- power

def cell(kind, old=False, n=18):
    """Standing, plus on top."""
    r, h, nub, nh, m = (7.15, 49.0, 2.7, 1.4, "cell_aa") if kind == "aa" else (16.7, 59.5, 4.75, 1.6, "cell_d")
    e = "cell_end_old" if old else "cell_end"
    skin = m + ("_old" if old else "")
    g = [lathe([(0, 0.25), (r * 0.62, 0.0), (r * 0.80, 0.3), (r * 0.86, 0.8), (r - 0.5, 0.6), (r, 1.0)], n, e, caps=(False, False), ang=40), lathe([(r, 1.0), (r, h - 0.6)], n, skin, caps=(False, False)),
         lathe([(r, h - 0.6), (r - 0.5, h), (r - 1.4, h - 0.1)], n, skin, caps=(False, False), ang=30), lathe([(r - 1.4, h - 0.1), (nub * 1.25, h - 0.2)], n, "seal", caps=(False, False)),
         lathe([(nub * 1.25, h - 0.2), (nub, h + 0.2), (nub, h + nh - 0.3), (nub * 0.85, h + nh), (0, h + nh)], 10, e, caps=(False, False), ang=40)]
    if old:                                                                     # what came out at the minus end
        q = rng(3 if kind == "aa" else 4)
        k = 15 if kind == "aa" else 22
        for i in range(k):
            t = (i + q.uniform(-0.4, 0.4)) * TAU / k * 0.86 + 0.6
            R_ = r * q.uniform(0.10, 0.20) * (1.25 if kind == "aa" else 0.85)
            b_ = ball(R_, 6, 4, "crust").warp(lambda p, q=q: p * (1 + q.normal(size=(len(p), 1)) * 0.10))
            g.append(b_.move(math.cos(t) * r * 0.97, math.sin(t) * r * 0.97, max(R_ * 0.55, q.uniform(0.2, 0.75) * r * 0.42 * (1 if i % 3 else 1.7))))
    return join(*g)


def cells():
    out, maps = [], {}
    for k_, h in (("aa", 49.0), ("d", 59.5)):
        for o in ("", "_old"):
            maps["cell_%s%s" % (k_, o)] = CM(1.0, h - 0.6, 360, 90 if k_ == "aa" else 0)
    for k_, nm in (("aa", "AA"), ("d", "D")):
        out.append(Prop("cell_" + k_, Part(mm(cell(k_)), maps=maps, dens={None: 0.9, "cell_" + k_: 1.7 if k_ == "aa" else 1.1}), "KAPUT %s cell, standing, plus on top." % nm))
        out.append(Prop("cell_%s_old" % k_, Part(mm(cell(k_, True)), maps=maps, dens={None: 0.9, "cell_%s_old" % k_: 1.7 if k_ == "aa" else 1.1}), "The same after eleven years in a drawer: leaking at the minus end."))
    aa, aao, d, do = out
    lie = lambda x, y, rz, r, ry=0.0: M4(x, y, r, rz, 90, 0) @ R("z", ry)          # noqa: E731
    more = [Combo("cells_pile", [(aa, lie(-30, 20, 20, 7.15)), (aa, lie(-10, 26, 8, 7.15, 80)), (aao, lie(14, 14, -35, 8.1, 30)), (aa, lie(-36, -6, 70, 7.15, 200)), (aao, lie(6, -18, 95, 8.1, 140)),
                                 (d, lie(48, 30, 160, 16.7, 60)), (do, M4(-62, 26, 0.0, 40)), (aa, lie(-20.5, 22.6, 14, 19.6, 120))], "Eight cells from the drawer: six AA, two D, three of them corroded.")]
    return out, more


def led(m, r=2.6):
    return join(lathe([(r + 1.0, 0), (r + 1.0, 0.8), (r, 1.0)], 10, "black_plastic", caps=(False, False), ang=30), lathe([(r, 0.6), (r * 0.98, 1.4), (r * 0.7, 2.6), (0, 3.1)], 10, m, caps=(False, False), ang=90))


def charger():
    """Four bays at the back, print and lights at the front."""
    W, D, H = 130.0, 150.0, 30.0
    front = 74.0
    g = [box(W, front, H, 2.4, 2, "charger_body").move(0, (D - front) / 2, H / 2)]
    g.append(box(W, 6, H + 4, 1.6, 1, "charger_body").move(0, -D / 2 + 3, (H + 4) / 2))
    g.append(box(W, D - front - 4, 8, 0, 1, "charger_body").move(0, -front / 2, 4))
    for i in range(5):
        g.append(box(3.4, D - front - 6, H - 4, 0.8, 1, "charger_body").move(-W / 2 + 1.7 + i * (W - 3.4) / 4, -front / 2 + 0.5, (H - 4) / 2))
    for i in range(4):
        x = W / 2 - 17.4 - i * (W - 3.4) / 4
        g.append(plate(rrect(12, 12, 2, 1), 0.8, 0, mat="contact").rot("x", 90).move(x, (D - front) / 2 - front / 2 + 0.2, 17))
        g.append(tube([(x + 4.5 * math.cos(q * 1.1) * (1 - q / 17), -D / 2 + 6 + q * 0.6, 17 + 4.5 * math.sin(q * 1.1) * (1 - q / 17)) for q in range(15)], 0.6, 4, mat="contact"))
    f = plate(np.array([(-60, -37), (60, -37), (60, 37), (-60, 37)], float), 0.3, 0, mat="charger_face").move(0, (D - front) / 2, H + 0.02)
    f.m = ["charger_face" if n[2] > 0.5 else "charger_body" for n in f.normals()[0]]
    lights = []
    for i, m in enumerate(("glow_green", "glow_red", "glow_red", "led_off")):
        lights.append(led(m).move(60 - (21 + i * 26), (D - front) / 2 - 37 + 56, H + 0.3))
    lead = tube(catmull([(30, -D / 2 + 1, 10), (32, -D / 2 - 26, 9), (60, -D / 2 - 40, 3), (110, -D / 2 - 34, 3), (150, -D / 2 - 52, 3)], 5), 3.0, 6, mat="cable")
    y0 = (D - front) / 2
    parts = [Part(mm(g + [f]), maps={"charger_face": flatmap((60 * MM, (y0 + 37) * MM, 0), (-120 * MM, 0, 0), (0, -74 * MM, 0))}, dens={None: 0.42, "charger_face": 1.0}), Part(mm(lights), dens=0.9), Part(mm(lead), dens=0.3)]
    c, maps = cell("aa"), {"cell_aa": CM(1.0, 48.4, 360, 90)}
    at = []
    for i, s in enumerate((0, 1, 2)):
        x = W / 2 - 17.4 - s * (W - 3.4) / 4
        at.append(M4(x, -D / 2 + 15 + (0 if i != 1 else 1.0), 15.4, 0, -90, 0) @ R("z", 180 + (10, -35, 150)[i]))
    parts.append(Part(mm(c), at, maps=maps, dens={None: 0.6, "cell_aa": 1.2}))
    return Prop("charger_aa", parts, "Four bay battery charger with three cells in it. First light green, two red, last one off.")


def crocodile(m):
    """Clip, hinge at the origin, mouth at +x, 40 mm."""
    j = lambda s: loft([[(x, y * w, s * (z0 + (0 if q else 1.6)) + 0.0) for y, q in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for x, w, z0 in ((-16, 3.4, 5.0), (-4, 4.0, 2.2), (6, 3.6, 2.6), (22, 2.2, 0.4))], mat="steel", ang=40)    # noqa: E731
    boot = lambda s: loft([[(x, y * w, s * (z0 + (0 if q else 2.4))) for y, q in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for x, w, z0 in ((-18, 4.2, 5.4), (-4, 4.6, 2.6), (2, 4.2, 2.4))], mat=m, ang=40)          # noqa: E731
    g = [j(1), j(-1), boot(1), boot(-1), cyl(2.0, 8, 8, mat="steel").rot("x", 90)]
    g[1].f = [q[::-1] for q in g[1].f]
    g[3].f = [q[::-1] for q in g[3].f]
    return join(*g)


def loft(secs, **kw):
    return roomkit.loft([np.array(s, float) for s in secs], **kw)


def charger_big():
    W, D, H = 134.0, 92.0, 84.0
    g = [box(W, D, H, 3.0, 2, "charger_case").move(z=H / 2 + 5)]
    fc = plate(np.array([(-65, 0), (65, 0), (65, 80), (-65, 80)], float), 0.8, 0.0, mat="charger_big").rot("x", 90).rot("z", 180).move(0, D / 2 - 0.1, 7)
    fc.m = ["charger_big" if n[1] > 0.5 else "charger_case" for n in fc.normals()[0]]
    y = D / 2 + 0.7
    px = lambda u, v: (65 - u, y, 7 + 80 - v)                                      # noqa: E731    a place on the print
    x, _, z = px(106, 22)
    me = plate(np.array([(-18, -11), (18, -11), (18, 11), (-18, 11)], float), 0.2, 0, mat="meter").rot("x", 90).rot("z", 180).move(x, y, z)
    fr = sweep([(sx * 19, 0, sz * 12) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(-1.2, -1.2), (1.2, -1.2), (1.2, 1.2), (-1.2, 1.2)], closed=True, up=(0, 1, 0), mat="black_plastic", ang=30).move(x, y + 0.8, z)
    x2, _, z2 = px(97, 62)
    kn = join(lathe([(13, 0), (13.4, 1.2), (11.4, 3.0), (10.8, 13), (9.8, 14.2), (0, 14.2)], 18, "black_plastic", caps=(False, False), ang=40), box(1.4, 9, 0.6, 0, 1, "steel").move(0, 5.5, 14.3)).rot("z", 40).rot("x", -90).move(x2, y, z2)
    lights = [led(m, 2.4).rot("x", -90).move(px(u, 59)[0], y, px(u, 59)[2]) for m, u in (("glow_green", 20), ("led_off", 38), ("glow_red", 56))]
    g += [fc, fr, kn]
    for sx in (1, -1):
        for sy in (1, -1):
            g.append(cyl(5, 5, 10, mat="black_plastic").move(sx * (W / 2 - 14), sy * (D / 2 - 14), 2.5))
        g.append(box(6, 14, 6, 1, 1, "black_plastic").move(sx * 40, 0, H + 8))
    g.append(sweep([(-40, 0, H + 8), (-38, 0, H + 21), (38, 0, H + 21), (40, 0, H + 8)], [(7, 0), (5, 2.4), (-5, 2.4), (-7, 0), (-5, -2.4), (5, -2.4)], up=(0, 1, 0), mat="black_plastic", ang=50))
    for s in range(7):
        g.append(box(0.8, 46, 3.0, 0, 1, "steel_dark").move(-W / 2 - 0.1, 0, 30 + s * 7))
    # pack on the leads
    pk = [roomkit.lathe([(0, 0.3), (10.5, 0), (11.5, 1.0), (11.5, 44), (10.5, 45), (0, 44.7)], 12, "wrap_green", caps=(False, False), ang=50).rot("x", 90).move((i - 1) * 22.6, 22, 11.5 + j * 0.0) for i in range(3) for j in range(1)]
    pk.append(box(56, 44, 20.5, 5, 1, "wrap_green").move(0, 0, 11.4))
    at = M4(-128, 70, 0, 24)
    pack = join(*pk).xf(np.diag((1000.0, 1000, 1000, 1)) @ at @ np.diag((0.001, 0.001, 0.001, 1)))
    leads = []
    for m, s in (("lead_red", 1), ("lead_black", -1)):
        end = np.array((-104 + s * 4, 96 + s * 15, 13.0))
        leads.append(tube(catmull([(30 + s * 9, D / 2 + 1, 11), (28 + s * 12, D / 2 + 26, 4), (-10 + s * 10, D / 2 + 44 + s * 10, 3), (-60, D / 2 + 60 + s * 12, 3), tuple(end)], 5), 2.0, 6, mat=m))
        g.append(crocodile(m).rot("z", 196 + 10 * s).move(*(end + (-12, 0, 0))))
        g.append(cyl(4.0, 3, 10, mat=m).rot("x", 90).move(30 + s * 9, D / 2 + 1.5, 11))
    maps = {"charger_big": FRONT(130, 80, 7), "meter": flatmap(((x + 18) * MM, 0, (z - 11) * MM), (-36 * MM, 0, 0), (0, 0, 22 * MM))}
    return Prop("charger_pack", [Part(mm(g + [pack, me]), maps=maps, dens={None: 0.5, "charger_big": 1.0, "meter": 1.4}), Part(mm(lights), dens=0.9), Part(mm(leads), dens=0.35)],
                "Old transformer charger with a dial and a lit meter, clipped to a car pack. LIVE is on. So is FIRE.")


# ---------------------------------------------------------------- lamp and cradle

def magnifier():
    """Round weighted foot, two arms with springs, a ring lamp with a lens in it. Stands 0.42 m high."""
    n = 30
    g = [lathe([(0, 0), (78, 0), (82, 2), (82, 9), (76, 15), (30, 21), (16, 26), (13, 34), (13, 46), (0, 46)], n, "enamel_cream", caps=(False, False), ang=40)]
    a, b = np.array((0.0, -20.0, 52.0)), np.array((0.0, -150.0, 300.0))
    c = np.array((0.0, 40.0, 372.0))
    for p, q in ((a, b), (b, c)):
        d = (q - p) / np.linalg.norm(q - p)
        nr = np.cross(d, (1.0, 0, 0))
        for s in (1, -1):
            g.append(sweep([p + nr * s * 9, q + nr * s * 9], [(4, 1.6), (-4, 1.6), (-4, -1.6), (4, -1.6)], up=(1, 0, 0), mat="enamel_cream", ang=30))
        for s in (1, -1):                                                       # springs at the sides
            p2, q2 = p + d * 22 + (s * 9, 0, 0), p + d * 118 + (s * 9, 0, 0)
            m = 12 * 8
            f = aim(d, at=p2)
            L = np.linalg.norm(q2 - p2)
            g.append(tube([(3.4 * math.cos(i / 8 * TAU), 3.4 * math.sin(i / 8 * TAU), L * i / m) for i in range(m + 1)], 0.7, 3, mat="steel").xf(f))
    g.append(rod((0, 0, 44), a, 6, 10, "steel_dark"))
    for p in (a, b, c):
        g.append(cyl(8.5, 26, 14, 1.5, 1, "black_plastic").rot("y", 90).move(*p))
        g.append(cyl(5.0, 34, 10, 1.0, 1, "steel").rot("y", 90).move(*p))
    head = np.array((0.0, 118.0, 338.0))
    tilt = -24.0
    H = [lathe([(60, 0), (92, 0), (97, 4), (97, 16), (90, 28), (76, 34), (62, 34), (59, 31), (59, 2)][::1], 36, "enamel_cream", caps=(False, False), ang=40)]
    H.append(lathe([(62, 0.2), (90, 0.2)][::-1], 36, "reflector", caps=(False, False)))
    H.append(torus(76, 6.5, 36, 8, "lamp_warm").move(z=-1.5))
    H.append(lathe([(59.5, 22), (59.5, 14), (57, 13.4), (57, 22.6)], 36, "black_plastic", caps=(False, False), ang=30))
    lens = lathe([(0, 24.5), (30, 23.0), (57.5, 18.5), (30, 14.0), (0, 12.5)][::-1], 32, "glass_lens", caps=(False, False), ang=180)
    H.append(lens)
    H.append(rod((0, -92, 24), (0, -72, 34), 7, 10, "steel_dark"))
    M = T(*head) @ R("x", tilt)
    g.append(join(*H).xf(M))
    back = (M @ np.array((0, -84, 32, 1)))[:3]
    g.append(tube(catmull([c + (0, 0, 0), c + (0, 6, -14), back + (0, -6, 6), back], 4), 5.5, 8, mat="steel_dark"))
    lead = tube(catmull([(0, -78, 6), (10, -110, 3), (60, -128, 3), (120, -110, 3)], 5), 2.8, 6, mat="cable")
    face = (R("x", tilt) @ np.array((0, 0, -1.0, 0)))[:3]
    return Prop("magnifier_lamp", [Part(mm(g), dens={None: 0.45, "lamp_warm": 0.5}), Part(mm(lead), dens=0.3)], "Ring lamp with a magnifying lens on a sprung arm, switched on. light: where the light comes from and which way it shines.",
                light=game((M @ np.array((0, 0, -4, 1)))[:3] * MM), light_dir=game(face))


def cradle():
    """My transmitter from the pickups, leaning in a holder that charges it."""
    _, new = boxart.bring("pickups/transmitter.glb", "pad")
    hi = whole([o for o in new], "pad_high", np.eye(4))
    keep = ("antenna",)
    del keep
    lo = light(hi, 4200, 0.0009, "pad_low")
    lean = 58.0
    m = T(0, 0.004, 0.088) @ R("x", -lean) @ R("z", 180)
    W = 128.0
    prof = [(62, 0), (62, 14), (36, 30), (18, 32), (3, 20), (-20, 62), (-32, 66), (-44, 0)]
    secs = [[(x, y, z) for y, z in prof] for x in (W / 2, W / 2 - 4, -W / 2 + 4, -W / 2)]
    secs[0] = [(W / 2, y * 0.95, z * 0.94) for y, z in prof]
    secs[-1] = [(-W / 2, y * 0.95, z * 0.94) for y, z in prof]
    g = [loft(secs, mat="black_plastic", ang=30)]
    fn, _ = g[0].normals()
    if (fn * (np.array([g[0].v[list(f)].mean(0) for f in g[0].f]) - (0, 5, 25))).sum() < 0:
        g[0].f = [q[::-1] for q in g[0].f]
        g[0].w = [w[::-1] if isinstance(w, np.ndarray) else w for w in g[0].w]
    slope = math.degrees(math.atan2(16, 26))
    lab = plate(np.array([(-35, -12), (35, -12), (35, 12), (-35, 12)], float), 0.3, 0, mat="cradle").rot("z", 180).rot("x", -slope).move(0, 49, 22.2)
    U = T(0, 49 * MM, 22.2 * MM) @ R("x", -slope)
    g.append(lab)
    light_ = led("glow_green", 2.8).rot("x", -slope).move(-50, 49, 22.2)
    for s in (1, -1):
        g.append(box(4, 3, 9, 0.6, 1, "contact").rot("x", -30).move(s * 9, 9, 28))
    lead = tube(catmull([(20, -40, 8), (26, -66, 4), (64, -84, 3), (120, -70, 3)], 5), 2.6, 6, mat="cable")
    return Prop("transmitter_cradle", [Part(mm(g), maps={"cradle": roomkit.after(U, flatmap((35 * MM, 12 * MM, 0), (-70 * MM, 0, 0), (0, -24 * MM, 0)))}, dens={None: 0.5, "cradle": 1.3}), Part(mm(light_), dens=1.0),
                                       Part(lo, [m], uv="keep", dens=1.15, high=hi, gap=0.003), Part(mm(lead), dens=0.3)], "The Commander II transmitter on its charging cradle, light on. A light copy, sticks do not move.")


def props(quick):
    P, more = cars(quick)
    P.append(wheels())
    a, b = cells()
    P += a
    more += b
    P += [charger(), charger_big(), magnifier(), cradle()]
    return P, more


if __name__ == "__main__":
    ids, flags = argv()
    reset()
    model_materials()
    P, more = props("--quick" in flags)
    bake("models", P, 2048, quick="--quick" in flags, combos=more)
