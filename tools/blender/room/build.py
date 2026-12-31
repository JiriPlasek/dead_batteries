"""Builds the zones of the room one by one, so that a change does not cost a whole build.

  blender -b --factory-startup -P build.py -- shell,table,...|all [--rough]
Every zone lands in .cache/room_env/<zone>.glb with its grime; join.py makes room.glb of them. single files (lamp, stools, ...) go straight
into game/assets/room."""
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "structures")]
import common as K  # noqa: E402
import kit  # noqa: E402
import plan as L  # noqa: E402

# zone: (module, what grime sees around it: reach, rays)
ZONES = {"shell": ("shell", 0.9, 20), "roof": ("shell", 0.8, 14), "fit": ("shell", 0.5, 16), "table": ("table", 0.5, 18), "counter": ("back", 0.5, 16), "shelves": ("back", 0.35, 14), "backwall": ("back", 0.5, 16),
         "left": ("sides", 0.45, 16), "right": ("sides", 0.45, 16), "fight": ("fight", 0.5, 18), "corner": ("fight", 0.5, 18), "wall_l": ("walls", 0.4, 18), "wall_r": ("walls", 0.4, 18), "panes": ("walls", 0.2, 4), "singles": ("singles", 0.4, 24)}


def surroundings():
    """Room and furniture as plain boxes: they take light from the corners of whatever stands next to them."""
    s = kit.Geo("around", 1)
    X, b, f = L.X, -L.ZB, -L.ZF
    s.box(2 * X + 0.4, b - f + 0.4, 0.2, (0, (b + f) / 2, -0.101), "concrete")
    for x in (-X - 0.101, X + 0.101):
        s.box(0.2, b - f, 4, (x, (b + f) / 2, 2), "concrete")
    s.box(2 * X, 0.2, 4, (0, b + 0.301, 2), "concrete")
    s.box(2 * X, 0.2, 4, (0, f - 0.301, 2), "concrete")
    return s


def main(names, rough=False):
    os.makedirs(K.WORK, exist_ok=True)
    out, kit.OUT = kit.OUT, K.WORK
    for z in names:
        t = time.time()
        mod, reach, rays = ZONES[z]
        m = importlib.import_module(mod)
        kit.reset()
        if z == "singles":
            kit.OUT = out
            for name, fn in m.FILES.items():
                g = K.Geo(name, 5)
                fn(g)
                ob = kit.mesh_object(g, ground=None, reach=reach, rays=rays, sharp=35, floor=0.35)
                kit.export(name, [ob])
                print("SINGLE", name, kit.tris(ob), "tris", len(g.mats), "surfaces")
            kit.OUT = K.WORK
            continue
        g = K.Geo(z, len(z) * 7 + 3)
        m.build(g, z)
        t1 = time.time()
        bv = kit._bvh([g, surroundings()] if z not in ("shell",) else [g])
        ob = kit.mesh_object(g, blockers=bv, ground=None, reach=reach, rays=6 if rough else rays, sharp=35, floor=0.30)
        kit.export(z, [ob])
        print("ZONE %-9s %7d tris %3d surfaces  build %.0f s  grime %.0f s" % (z, kit.tris(ob), len(g.mats), t1 - t, time.time() - t1), flush=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]
    main([z for z in ZONES] if a[0] == "all" else a[0].split(","), "--rough" in a)
