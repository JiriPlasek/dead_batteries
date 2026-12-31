"""Photographs the things of Act 3 the way the game draws them: its surface shader rebuilt in nodes, lamp light, a car for scale.

  build with run_blender.sh, then:  see.py -- <picture.jpg> <shot> <shot> … [--size=960x540] [--cols=2] [--col] [--title=…]
  shot:  id:az,el,dist,x,y,z[,lens]        a camera that looks at a point
         id@x,y,z,heading[,back[,up]]      the game's camera behind a car that stands there (heading in degrees, 0 = +Y)
         id                                 the shots listed in the module
  several things in one picture:  id+other/x,y,z,turn/+another/…/:view
"""
import json          # noqa: F401
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy          # noqa: E402
import fk          # noqa: E402
import kit          # noqa: E402
import preview          # noqa: E402
from mathutils import Matrix, Vector          # noqa: E402

TEX = [os.path.join(fk.OUT, "%s_%s.jpg"), os.path.join(fk.kit.ROOT, "game", "assets", "structures", "floor", "%s_%s.jpg"),
       os.path.join(fk.kit.ROOT, "game", "assets", "textures", "%s", "%s_%s.jpg"), os.path.join(fk.kit.ROOT, "game", "assets", "room", "textures", "%s", "%s_%s.jpg")]
DUST, AMOUNT = (0.25, 0.22, 0.17), float(os.environ.get("DUST", "0.3"))
CARS = os.path.join(kit.ROOT, "game", "assets", "vehicles")


def find(set_, kind):
    for t in TEX:
        f = t % ((set_, kind) if t.count("%s") == 2 else (set_, set_, kind))
        if os.path.exists(f):
            return f
    return None


def srgb(c):
    return tuple(q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in c)


def surface(mat):
    """surface.gdshader and surface_flat.gdshader of the game, line for line as far as nodes go."""
    name = mat.name.split(".")[0]
    d = kit.MATERIALS.get(name, {"flat": "ff00ff"})
    if "glow" in d:          # shines less where the vertices are dirty
        N = preview.Nodes(mat)
        out, p = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeBsdfPrincipled")
        N.t.links.new(p.outputs[0], out.inputs[0])
        vc = N.new("ShaderNodeVertexColor")
        vc.layer_name = "Color"
        r = N.new("ShaderNodeSeparateColor", Color=vc.outputs[0]).outputs[0]
        t = N.math("DIVIDE", N.math("SUBTRACT", N.math("MULTIPLY", N.math("SUBTRACT", 1.0, r), 1.3), 0.1), 0.8, cl=True)
        t = N.math("MULTIPLY", N.math("MULTIPLY", t, t), N.math("SUBTRACT", 3.0, N.math("MULTIPLY", t, 2.0)))
        p.inputs["Base Color"].default_value = (*preview.lin(d["flat"]), 1)
        p.inputs["Emission Color"].default_value = (*preview.lin(d["flat"]), 1)
        N.put(p.inputs["Emission Strength"], N.math("MULTIPLY", d["glow"], N.math("SUBTRACT", 1.0, N.math("MULTIPLY", t, 0.6))))
        mat.use_backface_culling = True
        return
    if d.get("glass"):          # the game mixes it over what is behind by one number
        N = preview.Nodes(mat)
        out, p = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeBsdfPrincipled")
        p.inputs["Base Color"].default_value = (*preview.lin(d["flat"]), 1)
        p.inputs["Roughness"].default_value = d.get("rough", 0.06)
        p.inputs["Specular IOR Level"].default_value = d.get("specular", 0.8)
        m = N.new("ShaderNodeMixShader")
        m.inputs[0].default_value = d.get("alpha", 0.12)
        N.t.links.new(N.new("ShaderNodeBsdfTransparent").outputs[0], m.inputs[1])
        N.t.links.new(p.outputs[0], m.inputs[2])
        N.t.links.new(m.outputs[0], out.inputs[0])
        mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = True
        return
    N = preview.Nodes(mat)
    out, p = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeBsdfPrincipled")
    N.t.links.new(p.outputs[0], out.inputs[0])
    vc = N.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    R, G, B = N.new("ShaderNodeSeparateColor", Color=vc.outputs[0]).outputs
    uv = N.new("ShaderNodeTexCoord").outputs["UV"]
    geo = N.new("ShaderNodeNewGeometry")
    up = N.new("ShaderNodeSeparateXYZ", Vector=geo.outputs["Normal"]).outputs[2]

    def step(a, b, x):
        t = N.math("DIVIDE", N.math("SUBTRACT", x, a), b - a, cl=True)
        return N.math("MULTIPLY", N.math("MULTIPLY", t, t), N.math("SUBTRACT", 3.0, N.math("MULTIPLY", t, 2.0)))

    def tex(set_, kind, vec, data=True):
        f = find(set_, kind)
        if not f:
            print("MISSING", set_, kind)
            return None
        return N.image(f, vec, data)
    nor = None
    if "set" in d:
        m = N.new("ShaderNodeMapping", Vector=uv)
        m.inputs["Scale"].default_value = (1.0 / d.get("tile", 2.0),) * 3
        c = tex(d["set"], "diff", m.outputs[0], False) or (0.5, 0.5, 0.5)
        am = tex(d["set"], "arm", m.outputs[0])
        nor = tex(d["set"], "nor", m.outputs[0])
        ao, rough, metal = N.new("ShaderNodeSeparateColor", Color=am).outputs if am else (1.0, 0.8, 0.0)
        l = N.new("ShaderNodeRGBToBW", Color=c).outputs[0]
        if d.get("desaturate"):
            c = N.mix(d["desaturate"], c, N.new("ShaderNodeCombineColor", Red=l, Green=l, Blue=l).outputs[0])
        if d.get("tint"):
            c = N.mix(1.0, c, preview.lin(d["tint"]), "MULTIPLY")
    else:
        c, ao, rough, metal = preview.lin(d["flat"]), 1.0, d.get("rough", 0.6), d.get("metal", 0.0)
        nz = N.new("ShaderNodeTexNoise", Vector=geo.outputs["Position"], Scale=1.2, Detail=7.0).outputs[0]
        rough = N.math("ADD", rough, N.math("MULTIPLY", N.math("SUBTRACT", nz, 0.5), 0.3), cl=True)
        l = 0.4
    k = N.math("ADD", 0.9, N.math("MULTIPLY", B, 0.2))
    c = N.mix(1.0, c, N.new("ShaderNodeCombineColor", Red=k, Green=k, Blue=k).outputs[0], "MULTIPLY")
    grime = N.math("SUBTRACT", 1.0, R)
    broken = step(0.15, 0.85, N.math("ADD", N.math("MULTIPLY", grime, 1.25), N.math("MULTIPLY", N.math("SUBTRACT", 0.5, l), 0.5)))
    c = N.mix(N.math("MULTIPLY", broken, 0.75), c, N.mix(1.0, c, (0.36, 0.29, 0.22), "MULTIPLY"))
    wear = step(0.55, 0.9, N.math("MULTIPLY", G, N.math("ADD", 0.6, l)))
    c = N.mix(N.math("MULTIPLY", wear, 0.5), c, N.mix(1.0, N.mix(1.0, c, (1.35, 1.35, 1.35), "MULTIPLY"), (0.03, 0.03, 0.03), "ADD"))
    lie = N.math("MULTIPLY", N.math("MULTIPLY", step(0.55, 0.95, up), d.get("dust", 1.0) * AMOUNT),
                 N.math("ADD", 0.35, N.math("MULTIPLY", 0.65, step(0.25, 0.7, N.math("MULTIPLY", ao, N.math("SUBTRACT", 1.2, l))))))
    lie = N.math("MINIMUM", lie, 0.8)
    c = N.mix(lie, c, DUST)
    # the game darkens closed corners by its own ambient occlusion; vertex red stands in for it here
    k = N.math("ADD", 0.45, N.math("MULTIPLY", R, 0.55))
    c = N.mix(1.0, c, N.new("ShaderNodeCombineColor", Red=k, Green=k, Blue=k).outputs[0], "MULTIPLY")
    N.put(p.inputs["Base Color"], c)
    N.put(p.inputs["Roughness"], N.math("ADD", N.math("MULTIPLY", N.math("ADD", rough, N.math("MULTIPLY", broken, 0.2), cl=True), N.math("SUBTRACT", 1.0, lie)), N.math("MULTIPLY", 0.95, lie)))
    N.put(p.inputs["Metallic"], N.math("MULTIPLY", metal, N.math("MULTIPLY", N.math("SUBTRACT", 1.0, lie), N.math("SUBTRACT", 1.0, N.math("MULTIPLY", broken, 0.6)))))
    if nor:
        nm = N.new("ShaderNodeNormalMap", Color=nor)
        nm.inputs["Strength"].default_value = 1.05
        N.put(p.inputs["Normal"], nm.outputs[0])
    if "--backs" not in sys.argv:
        mat.use_backface_culling = True


def floor(size=700.0):
    """The shop's floor from very near: old lino with grit on it. Only for the pictures, the game has its own."""
    me = bpy.data.meshes.new("ground")
    s = size / 2
    me.from_pydata([(-s, -s, -0.004), (s, -s, -0.004), (s, s, -0.004), (-s, s, -0.004)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("ground", me)
    m = bpy.data.materials.new("ground_")
    N = preview.Nodes(m)
    out, p = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeBsdfPrincipled")
    N.t.links.new(p.outputs[0], out.inputs[0])
    pos = N.new("ShaderNodeNewGeometry").outputs["Position"]
    f = find("old_linoleum_flooring_01", "diff")
    a = N.new("ShaderNodeMapping", Vector=pos)
    a.inputs["Scale"].default_value = (1 / 34.0,) * 3
    c = N.image(f, a.outputs[0]) if f else (0.2, 0.16, 0.12)
    n1 = N.new("ShaderNodeTexNoise", Vector=pos, Scale=0.05, Detail=9.0, Roughness=0.7).outputs[0]
    n2 = N.new("ShaderNodeTexNoise", Vector=pos, Scale=6.0, Detail=6.0, Roughness=0.8).outputs[0]
    c = N.mix(0.72, c, (0.085, 0.066, 0.046))
    c = N.mix(N.math("MULTIPLY", N.math("SUBTRACT", n1, 0.42), 2.2, cl=True), c, (0.030, 0.023, 0.017))
    c = N.mix(N.math("MULTIPLY", N.math("SUBTRACT", n2, 0.62), 4.0, cl=True), c, (0.15, 0.125, 0.09))
    N.put(p.inputs["Base Color"], c)
    N.put(p.inputs["Roughness"], N.math("ADD", 0.42, N.math("MULTIPLY", n1, 0.55), cl=True))
    b = N.new("ShaderNodeBump", Height=n2)
    b.inputs["Strength"].default_value = 0.35
    b.inputs["Distance"].default_value = 0.06
    N.put(p.inputs["Normal"], b.outputs[0])
    me.materials.append(m)
    bpy.context.scene.collection.objects.link(ob)


def lights():
    """A lamp high above on one side, the grey of a window from the other."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    o, bg, grad, tc, sep, rmp = (nt.nodes.new(q) for q in ("ShaderNodeOutputWorld", "ShaderNodeBackground", "ShaderNodeMix", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ",
                                                          "ShaderNodeMapRange"))
    grad.data_type = "RGBA"
    grad.inputs[6].default_value = (0.10, 0.085, 0.065, 1)
    grad.inputs[7].default_value = (0.34, 0.36, 0.40, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], rmp.inputs[0])
    rmp.inputs[1].default_value, rmp.inputs[2].default_value = -0.1, 0.8
    nt.links.new(rmp.outputs[0], grad.inputs[0])
    nt.links.new(grad.outputs[2], bg.inputs[0])
    nt.links.new(bg.outputs[0], o.inputs[0])
    bg.inputs[1].default_value = 1.05
    for name, az, el, col, e, ang in (("lamp", -48, 44, (1.0, 0.80, 0.56), 4.3, 2.5), ("window", 130, 32, (0.62, 0.76, 1.0), 0.9, 12.0)):
        l = bpy.data.lights.new(name, "SUN")
        l.energy, l.color, l.angle = e, col, math.radians(ang)
        s = bpy.data.objects.new(name, l)
        sc.collection.objects.link(s)
        a, b = math.radians(az), math.radians(el)
        s.rotation_euler = (-Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)))).to_track_quat("-Z", "Y").to_euler()
    r = sc.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_percentage = 100
    sc.eevee.taa_render_samples = int(os.environ.get("SPP", "24"))
    sc.eevee.use_raytracing = os.environ.get("RT", "0") == "1"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = float(os.environ.get("EV", "0.1"))


def place(gid, at, col):
    before = set(bpy.data.objects)
    f = os.path.join(kit.OUT, gid + ".glb")
    if not os.path.exists(f):
        f = os.path.join(fk.kit.ROOT, "game", "assets", "structures", gid + ".glb")
    if not os.path.exists(f):
        f = os.path.join(fk.kit.ROOT, "game", "assets", "characters", "machines", gid + ".glb")
    bpy.ops.import_scene.gltf(filepath=f)
    for o in set(bpy.data.objects) - before:
        if o.parent is None:
            o.matrix_world = Matrix.Translation(at[:3]) @ kit.mat_rot(at[4] if len(at) > 4 else 0, at[5] if len(at) > 5 else 0, at[3] if len(at) > 3 else 0) @ o.matrix_world
        if o.type == "MESH":
            is_col = o.name.split(".")[0].endswith("_col")
            o.hide_render = is_col != (col == "only") if col != "both" else False


def camera(eye, at, lens=None, vfov=None):
    sc = bpy.context.scene
    c = sc.camera
    if c is None:
        c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(c)
        sc.camera = c
    c.location = eye
    c.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    c.data.sensor_fit = "VERTICAL" if vfov else "HORIZONTAL"
    c.data.sensor_width, c.data.sensor_height = 36.0, 36.0
    c.data.lens = 18.0 / math.tan(math.radians(vfov) / 2) if vfov else lens
    c.data.clip_start, c.data.clip_end = 0.05, 1500


def one(shot, size, col):
    """Renders one picture and returns its path."""
    kit.reset()
    if "@" in shot:
        ids, v = shot.split("@")
    elif ":" in shot:
        ids, v = shot.split(":")
    else:
        raise SystemExit("what kind of shot is " + shot)
    v = [float(q) for q in v.split(",")]
    for part in ids.split("+"):
        q = part.strip("/").split("/")
        place(q[0], [float(k) for k in q[1].split(",")] if len(q) > 1 else (0, 0, 0, 0), col)
    if col:
        a, b = preview.simple("col_", (0.25, 0.42, 0.2), 0.8), preview.simple("wire_", (0.02, 0.03, 0.02), 0.8)
        for o in bpy.data.objects:
            if o.type == "MESH" and o.name.split(".")[0].endswith("_col"):
                o.data.materials.clear()
                o.data.materials.append(a)
                o.data.materials.append(b)
                wf = o.modifiers.new("w", "WIREFRAME")
                wf.thickness, wf.use_replace, wf.use_even_offset, wf.material_offset = 0.05, False, False, 1
    for m in list(bpy.data.materials):
        if m.name.split(".")[0] in kit.MATERIALS:
            surface(m)
    lights()
    floor()
    if "@" in shot:
        x, y, z, h = v[:4]
        back, up = (v[4] if len(v) > 4 else 6.0), (v[5] if len(v) > 5 else 2.3)
        a = math.radians(h)
        d = Vector((-math.sin(a), math.cos(a), 0))
        pitch = v[6] if len(v) > 6 else 0.0
        preview.car(x, y, z, h, pitch, k=0.57)
        d2 = (d * math.cos(math.radians(pitch)) + Vector((0, 0, 1)) * math.sin(math.radians(pitch))).normalized()
        p = Vector((x, y, z))
        camera(p - d2 * back + Vector((0, 0, up)), p + d2 * 5 + Vector((0, 0, 0.9)), vfov=72.0)
    else:
        az, el, dist = v[:3]
        a, e = math.radians(az), math.radians(el)
        at = Vector(v[3:6])
        camera(at + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * dist, at, v[6] if len(v) > 6 else 35.0)
        for i in range(7, len(v) - 3, 4):
            preview.car(v[i], v[i + 1], v[i + 2], v[i + 3], k=0.57)
    r = bpy.context.scene.render
    r.resolution_x, r.resolution_y = size
    r.image_settings.file_format = "PNG"
    f = os.path.join(kit.ROOT, ".cache", "floor", "see", "%s_%d.png" % (abs(hash(shot + str(col))), os.getpid()))
    r.filepath = f
    bpy.ops.render.render(write_still=True)
    return f


def main(argv):
    opt = {a[2:].split("=")[0]: (a.split("=", 1) + ["1"])[1] for a in argv if a.startswith("--")}
    a = [q for q in argv if not q.startswith("--")]
    out, shots = a[0], a[1:]
    if not os.path.isabs(out):
        out = os.path.join(kit.ROOT, out)
    size = tuple(int(q) for q in opt.get("size", "960x540").split("x"))
    all_ = []
    for s in shots:
        if ":" in s or "@" in s:
            all_.append(s)
        else:
            import build
            all_ += [s + q if q[0] in ":@+" else q for q in build.module_for(s).SHOTS[s]]
    pics = [one(s, size, {"1": "only", "both": "both"}.get(opt.get("col"))) for s in all_]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    code = ("import sys\nfrom PIL import Image,ImageDraw,ImageFont\nout,cols,title=sys.argv[1],int(sys.argv[2]),sys.argv[3]\nf=[Image.open(p).convert('RGB') for p in sys.argv[4:]]\n"
            "w,h=f[0].size\nc=min(cols,len(f))\nr=-(-len(f)//c)\nt=34 if title else 0\no=Image.new('RGB',(c*w+(c-1)*6,r*h+(r-1)*6+t),(12,12,12))\n"
            "for i,q in enumerate(f): o.paste(q,((i%c)*(w+6),t+(i//c)*(h+6)))\n"
            "if title: ImageDraw.Draw(o).text((10,7),title,(225,215,195),font=ImageFont.load_default(20))\n"
            "o.save(out,quality=90)")
    subprocess.run([preview.PY, "-I", "-c", code, out, opt.get("cols", "2"), opt.get("title", ""), *pics], check=True)
    for f in pics:
        os.remove(f)
    print("PICTURE", out, len(pics))


if __name__ == "__main__" and "--" in sys.argv:
    main(sys.argv[sys.argv.index("--") + 1:])
