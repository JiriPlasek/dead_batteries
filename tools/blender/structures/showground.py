"""What a travelling stunt show leaves behind: painted boards next to the jumps, light masts, an arch over the track.
Boards face -Y (+Z in the game), towards somebody who drives in +Y."""
import math

import kit
import parts
from kit import Matrix, Vector, cuts, lerp, linspace

IDS = ["jump_sign", "track_lights", "start_gate"]
SHOTS = {
    "jump_sign": dict(views=[(204, 8, 8.6, (0, 0, 1.75), 36), (-34, 12, 8.6, (0, 0.2, 1.75), 36)], cars=[(3.3, -0.4, 0, 8)]),
    "track_lights": dict(views=[(24, 3, 16, (0, 0, 4.4), 32), (-30, -6, 5.4, (0, 0.2, 7.9), 34)], cars=[(1.9, 0.5, 0, 14)]),
    "start_gate": dict(views=[(202, 7, 19, (0, 0, 3.6), 32), (-34, 12, 18, (0, 0, 3.6), 32)], cars=[(-1.6, -2.6, 0, 4)]),
}


def picture(v, name, w, h, x, y, z0):
    """One flat rectangle that shows all of a picture, facing -Y, lower edge at z0. The game swaps the picture. Its four corners sit
    in the angle of the frame: without the high `dirt` they would darken the whole of it."""
    with v.part(b=0.5):
        v.face([(x - w / 2, y, z0), (x + w / 2, y, z0), (x + w / 2, y, z0 + h), (x - w / 2, y, z0 + h)], "sign_" + name, [(0, 0), (1, 0), (1, 1), (0, 1)],
               out=(0, -1, 0), dirt=50.0)


def jump_sign(i):
    s = kit.Structure(i, seed=301, reach=1.8, rise=0.4)
    v, c, vc = s.v, s.c, s.vc
    rng = v.rng
    W, H, Z0 = 4.0, 2.0, 1.35
    picture(v, "ad_1", W, H, 0.0, -0.03, Z0)
    c.box(4.2, 0.14, 2.1, (0, 0.03, 1.3), base=True)
    # ---------- boards behind it: whatever was left of a fence
    x, k = -W / 2 - 0.08, 0
    while x < W / 2 + 0.02:
        w = min(rng.uniform(0.2, 0.3), W / 2 + 0.08 - x)
        top = Z0 + H + rng.uniform(-0.012, 0.03)
        v.board((x + w / 2, -0.008, Z0 - rng.uniform(0.0, 0.09)), (x + w / 2 + rng.uniform(-0.006, 0.006), -0.008, top), w - 0.008, 0.026, rng.choice(("planks_dark",) * 5 + ("planks_white", "planks_blue", "planks_raw")), up=(0, -1, 0))
        x += w
        k += 1
    # frame, nailed on by eye
    for z, a, b, r, mt in ((Z0 - 0.02, -2.12, 2.08, 0.25, "planks_white"), (Z0 + H + 0.025, -2.09, 2.13, -0.3, "planks_white")):
        d = math.sin(math.radians(r)) * 2.1
        v.board((a, -0.045, z - d), (b, -0.045, z + d), 0.085, 0.03, mt, up=(0, -1, 0), seg=4)
    for x, dz in ((-W / 2 - 0.045, 0.02), (W / 2 + 0.045, -0.03)):
        v.board((x, -0.047, Z0 - 0.06), (x, -0.047, Z0 + H + 0.05 + dz), 0.1, 0.03, "planks_white", up=(0, -1, 0), seg=2)
        for z in (Z0 + 0.06, Z0 + 1.0, Z0 + H - 0.08):
            v.rivet((x, -0.062, z), (0, -1, 0), 0.014, 0.006)
    # ---------- battens, posts, props
    for z, r in ((Z0 + 0.3, 0.3), (Z0 + 1.62, -0.5)):
        d = math.sin(math.radians(r)) * 2
        v.board((-2.02, 0.028, z - d), (2.05, 0.028, z + d), 0.14, 0.04, "planks_dark", up=(0, 1, 0), seg=3)
    for x, h, tl in ((-1.55, 3.72, 0.6), (1.5, 3.55, -0.9)):
        d = math.tan(math.radians(tl)) * h
        v.bar((x, 0.115, -0.7), (x + d, 0.115, h), 0.13, 0.13, "planks_dark", up=(0, 1, 0), c=0.012, step=0.7)
        c.bar((x, 0.115, -0.7), (x + d, 0.115, h), 0.13, 0.13, up=(0, 1, 0))
        for g in (v, c):
            g.bar((x + 0.1, 1.55, -0.25), (x + d * 0.7 + 0.1, 0.17, 2.72), 0.1, 0.06, "planks_raw", up=(1, 0, 0))
        v.bar((x + 0.1, 1.62, -0.35), (x + 0.1, 1.42, 0.34), 0.07, 0.07, "planks_dark", up=(1, 0, 0))
        for z in (Z0 + 0.3, Z0 + 1.62):
            v.bolt((x + d * 0.5, -0.0, z), (0, 1, 0), 0.02, 0.07)
        v.stain((x, 0.1, 0.0), (0.3, 0.3, 0.5), 0.4)
    # something heavy on one foot
    parts.tyre(v, 0.31, 0.2, (-1.52, 0.115, 0.1), (0.06, 0.05, 1), 14)
    c.cyl(0.31, 0.2, (-1.52, 0.115, 0.0), 10)
    for x, y, r, sd in ((1.42, 0.42, 0.14, 3), (1.66, -0.1, 0.11, 4), (1.3, -0.08, 0.09, 6)):
        v.chunk(r, (x, y, 0.0), "concrete_cracked", seed=sd, rest=0.3)
    # ---------- bulbs, their cable, and what used to feed them
    pts = [(x, -0.045, Z0 + H + 0.07 + 0.002 * k) for k, x in enumerate(linspace(-1.92, 1.92, 9))]
    parts.bulbs(v, pts, 0.05, 7, 0.75, 7, "lamp_warm", (0, -0.25, 1))
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        if k != 6:
            v.cable((a[0], 0.0, a[2] + 0.005), (b[0], 0.0, b[2] + 0.005), 0.05 if k != 2 else 0.12, 0.008, 5, 4)
    a = pts[-1]
    v.tube([(a[0], 0.0, a[2]), (a[0] + 0.05, 0.02, a[2] - 0.15), (1.68, 0.21, 2.9), (1.6, 0.2, 2.0), (1.63, 0.2, 1.0), (1.72, 0.24, 0.2), (1.95, 0.3, 0.02), (2.1, 0.42, 0.2)], 0.008, 4, "rubber")
    with v.at(2.14, 0.5, 0.0, rz=24, ry=4):
        v.box(0.3, 0.18, 0.19, (0, 0, -0.02), "plastic_black", base=True, c=0.012)
        v.box(0.29, 0.17, 0.02, (0, 0, 0.17), "plastic_red", base=True, c=0.006)
        for x in (-0.1, 0.1):
            v.cyl(0.013, 0.03, (x, -0.03, 0.19), 6, "metal_white_rust")
    for k in range(5):
        v.stain((rng.uniform(-2, 2), 0.0, Z0 + rng.uniform(-0.1, 0.4)), (0.4, 0.2, 0.5), rng.uniform(0.15, 0.35))
    return s


def track_lights(i):
    """Steel mast, four floodlights in two rows that look to +Y and down. Three still work."""
    s = kit.Structure(i, seed=311, reach=1.4, rise=0.4)
    v, c = s.v, s.c
    rng = v.rng
    v.box(0.8, 0.8, 0.5, (0, 0, -0.32), "concrete_dirty", base=True, c=0.03, step=0.4)
    c.box(0.8, 0.8, 0.5, (0, 0, -0.32), base=True)
    v.box(0.42, 0.42, 0.03, (0, 0, 0.18), "metal_rust", base=True)
    for x in (-0.16, 0.16):
        for y in (-0.16, 0.16):
            v.bolt((x, y, 0.21), (0, 0, 1), 0.026, 0.04)
    zz = [0.2, 0.6, 1.4, 2.4, 3.6, 4.8, 6.0, 7.2, 8.2, 9.0]
    sway = lambda z: 0.0012 * z * z                 # leans a little, the wind mostly comes from one side
    v.tube([(sway(z), 0, z) for z in zz], 0.1, 10, "metal_grey", radii=[lerp(0.115, 0.062, (z - 0.2) / 8.8) for z in zz], wear=0.3, uvrand=False)
    c.tube([(0, 0, 0.1), (sway(9), 0, 9.0)], 0.1, 8)
    for z in (3.6, 6.6):
        v.cyl(0.115, 0.07, (sway(z), 0, z), 10, "metal_rust", smooth=False)
    for k in range(18):                             # rungs
        z = 2.5 + 0.33 * k
        if k in (5, 11, 12):
            continue
        sg = 1 if k % 2 else -1
        v.tube([(sway(z) + sg * 0.08, -0.02, z), (sway(z) + sg * 0.24, -0.02, z), (sway(z) + sg * 0.24, -0.02, z + 0.04)], 0.011, 4, "metal_rust")
    # ---------- frame and lamps
    x0 = sway(8.5)
    for z, r in ((8.05, 0.0), (8.75, -1.5)):
        with v.at(x0, 0.1, z, ry=r):
            v.channel((-0.95, 0, 0), (0.95, 0, 0), 0.05, 0.09, 0.008, "metal_rust", up=(0, 0, 1))
    for x in (-0.9, 0.9):
        v.bar((x0 + x, 0.1, 7.98), (x0 + x, 0.1, 8.8), 0.05, 0.05, "metal_rust", up=(0, 1, 0))
    v.bar((x0 - 0.86, 0.09, 7.98), (x0, 0.05, 7.3), 0.04, 0.04, "metal_rust", up=(0, 1, 0))
    v.bar((x0 + 0.86, 0.09, 7.98), (x0, 0.05, 7.3), 0.04, 0.04, "metal_rust", up=(0, 1, 0))
    lamps = []
    for k, (x, z, yaw, down, lit) in enumerate(((-0.55, 8.05, 14, 30, True), (0.55, 8.05, -12, 32, True), (-0.55, 8.75, 8, 24, True), (0.57, 8.75, -38, 58, False))):
        with v.at(x0 + x, 0.2, z + 0.02, rz=yaw):
            for sg in (-1, 1):                      # fork
                v.bar((sg * 0.25, 0.0, 0.0), (sg * 0.25, 0.14, 0.05), 0.035, 0.008, "metal_rust", up=(1, 0, 0))
            v.box(0.5, 0.012, 0.035, (0, -0.0, 0), "metal_rust")
            with v.at(0, 0.16, 0.06, rx=-90 - down):       # local z = the way it shines
                v.lathe([(0.03, -0.24), (0.1, -0.22), (0.11, -0.1), (0.2, 0.0), (0.25, 0.1), (0.262, 0.1)], 14, "metal_green" if k != 2 else "metal_grey", wear=[0.2, 0.3, 0.1, 0.1, 0.9])
                v.lathe([(0.262, 0.1), (0.24, 0.08), (0.004, 0.115)], 14, "lamp_warm" if lit else "iron_dark", mats=["metal_rust", "lamp_warm" if lit else "iron_dark"])
                p = v.M @ Vector((0, 0, 0.1))
                d = v.M.to_3x3() @ Vector((0, 0, 1))
                if lit:
                    lamps.append((p, d))
    v.cable((x0 + 0.57, 0.1, 8.7), (x0 + 0.75, 0.42, 8.45), 0.2, 0.012, 6, 4)
    v.tube([(x0 - 0.4, 0.06, 8.02), (x0 - 0.1, -0.06, 7.7), (sway(6) + 0.02, -0.095, 6.0), (sway(3), -0.105, 3.0), (0.0, -0.13, 1.75)], 0.014, 5, "rubber")
    v.box(0.3, 0.16, 0.42, (0, -0.19, 1.35), "metal_grey", base=True, c=0.012)
    v.box(0.05, 0.03, 0.1, (0.06, -0.28, 1.55), "plastic_red")
    # ---------- the voice of the show
    with v.at(sway(6.1) + 0.02, 0.1, 6.1, rz=-24, rx=-96):
        v.lathe([(0.03, 0.0), (0.05, 0.12), (0.09, 0.24), (0.19, 0.38), (0.20, 0.38)], 12, "metal_white_rust", wear=[0, 0, 0.1, 0.9])
        v.lathe([(0.19, 0.38), (0.08, 0.24), (0.004, 0.14)], 12, "iron_dark", dirt=0.6)
    with v.at(sway(4.2), 0.135, 4.2, ry=2.5):
        v.box(1.5, 0.03, 0.58, (0, 0, 0), "metal_dark_rust", c=0.006)
        v.sign("applaud", 1.46, 0.5418, 0.019, -0.271, nx=2)
        for z in (-0.18, 0.18):
            v.box(0.26, 0.05, 0.03, (0, -0.03, z), "metal_rust")
    v.stain((0, 0, 0.2), (0.4, 0.4, 0.7), 0.4)
    for z in (3.5, 6.5, 7.9):
        v.stain((sway(z), 0, z), (0.2, 0.2, 0.9), rng.uniform(0.3, 0.55))
    p = sum((q for q, _ in lamps), Vector()) / len(lamps)
    d = sum((q for _, q in lamps), Vector()).normalized()
    kit.write_json("track_lights", {"about": "Lamps that work, in the mast's own axes (Y up, metres), and one light that stands for all of them.", "light": {"at": kit.godot(p + d * 0.12), "direction": kit.godot(d)},
                                    "lamps": [{"at": kit.godot(q), "direction": kit.godot(w)} for q, w in lamps]})
    return s


def pennants(v, a, b, sag, n, L=0.34, w=0.2, seed=1, gone=0.12, swing=(0.0, 0.06), hold=()):
    """String of small flags. swing = how far the wind lifts their tips along x and y."""
    rng = kit.random.Random(seed)
    a, b = Vector(a), Vector(b)

    def at(t):
        q = a.lerp(b, t)
        q.z -= sag * 4 * t * (1 - t)
        return q
    v.tube([at(k / 10) for k in range(11)], 0.006, 3, "rubber", caps=False)
    for k in range(n):
        if rng.random() < gone:
            continue
        t = (k + 0.5) / n
        d = (at(t + 0.01) - at(t - 0.01)).normalized()
        p, q = at(t) - d * w / 2, at(t) + d * w / 2
        tip = at(t) + Vector((swing[0] * rng.uniform(0.3, 1.6), swing[1] * rng.uniform(-1.0, 1.8), -L * rng.uniform(0.75, 1.0)))
        m = ("metal_red", "plaster_white", "plastic_orange", "metal_blue")[k % 4]
        N = (q - p).cross(tip - p).normalized()
        with v.part():
            v.face([p, q, tip], m, out=N, dirt=0.85, wear=[0, 0, 0.8])
            v.face([p - N * 0.002, q - N * 0.002, tip - N * 0.002], m, out=N * -1, dirt=0.75, wear=[0, 0, 0.8])


def start_gate(i):
    """Two scaffold towers, timber across, the board facing -Y (+Z in the game). Clear: 9 m wide, 5 m high."""
    s = kit.Structure(i, seed=321, reach=1.8, rise=0.4)
    v, c = s.v, s.c
    rng = v.rng
    IN, OUT, D, TOP = 4.56, 5.72, 0.56, 7.75
    r = 0.026
    # ---------- towers
    for sg in (-1, 1):
        P = [(sg * x, y) for x in (IN + 0.05, OUT) for y in (-D, D)]
        for k, (x, y) in enumerate(P):
            top = TOP + (0.0, 0.12, 0.36, 0.05)[k] + rng.uniform(-0.03, 0.03)
            v.tube([(x, y, -0.02), (x + rng.uniform(-0.01, 0.01), y, 3.8), (x, y, top)], r, 6, "metal_rust" if k != 2 else "metal_yellow_rust", wear=0.4)
            v.cyl(0.036, 0.09, (x, y, 3.7), 6, "metal_dark_rust", smooth=False)
            v.box(0.15, 0.15, 0.012, (x, y, 0.045), "metal_rust", base=True)
        for y in (-D, D):                            # boards under the feet
            v.board((sg * (IN - 0.03), y, 0.02), (sg * (OUT + 0.22), y, 0.02), 0.23, 0.05, "planks_dark")
        lifts = [0.35, 2.15, 3.95, 5.12, 6.35, 7.45]
        for k, z in enumerate(lifts):
            for y in (-D, D):
                v.rod((sg * (IN - 0.08), y + 0.055 * (1 if y > 0 else -1), z), (sg * (OUT + 0.12), y + 0.055 * (1 if y > 0 else -1), z + rng.uniform(-0.02, 0.02)), r, 6, "metal_rust")
            for x in (IN + 0.05, OUT):
                if (sg, k, x) == (1, 1, OUT):
                    continue
                v.rod((sg * x + sg * 0.055, -D - 0.12, z + 0.06), (sg * x + sg * 0.055, D + 0.12, z + 0.06), r, 6, "metal_rust")
            for x, y in P:                           # couplers
                v.box(0.09, 0.1, 0.07, (x + sg * 0.02, y * 1.05, z + 0.02), "metal_dark_rust")
        for k, (z0, z1) in enumerate(zip(lifts, lifts[1:])):
            a, b = (IN + 0.05, OUT) if k % 2 else (OUT, IN + 0.05)
            y = D + 0.05 if (k + (sg > 0)) % 2 else -D - 0.05
            if (sg, k) != (-1, 2):
                v.rod((sg * a, y, z0 + 0.05), (sg * b, y, z1 - 0.05), 0.022, 5, "metal_rust")
            if k in (0, 1, 3):
                v.rod((sg * (OUT + 0.05), -D if k % 2 else D, z0), (sg * (OUT + 0.05), D if k % 2 else -D, z1), 0.022, 5, "metal_rust")
        for k in range(4):                           # a floor for whoever waved the flag
            y = -0.42 + 0.28 * k
            if (sg, k) == (1, 2):
                v.board((sg * (IN + 0.1), y, 4.08), (sg * (OUT + 0.02), y + 0.1, 3.72), 0.24, 0.04, "planks_dark", jag=(0, 0.1))
                continue
            v.board((sg * (IN - 0.05 + 0.04 * (k % 2)), y, 4.05), (sg * (OUT + 0.15), y, 4.05 + rng.uniform(-0.01, 0.01)), 0.25, 0.045, "planks_dark" if k != 1 else "planks_raw", seg=2)
        for k, (x, y, rz) in enumerate(((IN + 0.35, -D - 0.08, 6), (IN + 0.8, -D + 0.02, -8), (IN + 0.55, -D - 0.02, 4), (OUT - 0.1, D + 0.05, 84))):       # sandbags
            z = 0.045 if k != 2 else 0.19
            with v.at(sg * x, y, z, rz=rz):
                v.box(0.5, 0.28, 0.15, (0, 0, 0), "fabric", base=True, c=0.05, dirt=0.9)
        c.box(OUT - IN + 0.12, 2 * D + 0.2, TOP, (sg * (OUT + IN) / 2, 0, -0.05), base=True)
        v.stain((sg * 5.1, 0, 0.0), (1.0, 1.0, 0.5), 0.35)
    parts.ladder(v, (5.0, D + 0.13, 0.0), (5.0, D + 0.13, 4.7), 0.38, (0, 1, 0), 0.3, gone=(6,), fix=(0.06, 0.06))
    # ---------- timber across
    W, H, Z0, Y = 8.0, 2.0, 5.3, -D - 0.24
    for y, z, h, sag in ((-D - 0.12, 5.2, 0.2, 0.02), (D + 0.1, 5.22, 0.2, 0.03), (-D - 0.12, 7.32, 0.16, 0.01), (D + 0.1, 7.36, 0.16, 0.03)):
        for a, b, dy in ((-5.85, 0.5, 0.0), (-0.5, 5.9, 0.05 if y > 0 else -0.0)):
            v.board((a, y + dy, z), (b, y + dy, z), h, 0.05, "planks_raw" if a > -1 and z > 7.35 else "planks_dark", up=(0, 1, 0), bow=0.0, seg=5, c=0.0)
    for k in range(7):                               # joists and struts between front and back
        x = -4.2 + 1.4 * k
        v.box(0.07, 2 * D + 0.2, 0.12, (x, 0, 5.24), "planks_dark", grain=(0, 1, 0), uvrand=True)
        if k < 6:
            a, b = (5.3, 7.3) if k % 2 else (7.3, 5.3)
            v.bar((x, D + 0.07, a), (x + 1.4, D + 0.07, b), 0.09, 0.035, "planks_dark", up=(0, 1, 0))
        v.bar((x, -D - 0.08, 5.1), (x, -D - 0.08, 7.42), 0.1, 0.06, "planks_dark", up=(0, 1, 0), step=1.2)
    c.box(2 * OUT, 2 * D + 0.4, 2.32, (0, 0, 5.08), base=True)
    # ---------- board on planks
    picture(v, "ad_1", W, H, 0.0, Y - 0.018, Z0)
    k, z = 0, Z0 - 0.06
    while z < Z0 + H + 0.02:
        h = min(rng.uniform(0.19, 0.26), Z0 + H + 0.07 - z)
        for a, b in ((-W / 2 - rng.uniform(0.04, 0.12), -0.7 + (k % 2) * 1.6), (-0.695 + (k % 2) * 1.6, W / 2 + rng.uniform(0.04, 0.12))):
            v.board((a, Y, z + h / 2), (b, Y, z + h / 2 + rng.uniform(-0.004, 0.004)), h - 0.008, 0.028, rng.choice(("planks_dark",) * 5 + ("planks_white", "planks_blue")), up=(0, -1, 0), seg=2)
        z += h
        k += 1
    for z, x0, x1 in ((Z0 - 0.04, -4.07, 4.05), (Z0 + H + 0.04, -4.05, 4.08)):       # frame
        v.board((x0, Y - 0.032, z), (0.4, Y - 0.032, z), 0.09, 0.03, "planks_white", up=(0, -1, 0), seg=3)
        v.board((0.405, Y - 0.032, z), (x1, Y - 0.032, z + 0.012), 0.09, 0.03, "planks_white", up=(0, -1, 0), seg=3)
    for x in (-W / 2 - 0.045, W / 2 + 0.045):
        v.board((x, Y - 0.034, Z0 - 0.08), (x, Y - 0.034, Z0 + H + 0.08), 0.09, 0.03, "planks_white", up=(0, -1, 0), seg=2)
    pts = [(x, Y - 0.03, Z0 + H + 0.1) for x in linspace(-3.8, 3.8, 11)]
    parts.bulbs(v, pts, 0.055, 7, 0.7, 5, "lamp_warm", (0, -0.2, 1))
    for a, b in zip(pts, pts[1:]):
        v.cable((a[0], Y + 0.01, a[2]), (b[0], Y + 0.01, b[2]), 0.06, 0.008, 4, 3)
    # ---------- red light, for ever
    with v.at(4.74, -D - 0.35, 4.33, rz=-4):
        v.box(0.26, 0.2, 0.74, (0, 0, 0), "metal_yellow_rust", base=True, c=0.015)
        for k, mt in enumerate(("plastic_white", "plastic_orange", "neon_red")):
            z = 0.14 + 0.23 * k
            v.cyl(0.082, 0.02, (0, -0.1, z), 10, mt, axis=(0, -1, 0), smooth=False)
            with v.part():                           # visor
                arc = [(0.098 * math.cos(q), z + 0.098 * math.sin(q), 0.06 + 0.1 * math.sin(q)) for q in linspace(-0.15, math.pi + 0.15, 8)]
                for (x0, z0, l0), (x1, z1, l1) in zip(arc, arc[1:]):
                    q = [(x0, -0.1, z0), (x1, -0.1, z1), (x1, -0.1 - l1, z1), (x0, -0.1 - l0, z0)]
                    n = Vector((x0 + x1, 0, z0 + z1 - 2 * z)).normalized()
                    v.face(q, "metal_yellow_rust", out=n, wear=[0, 0, 0.8, 0.8], smooth=True)
                    v.face([Vector(p) - n * 0.004 for p in q], "iron_dark", out=-n, smooth=True)
        v.bar((0, 0.1, 0.62), (-0.12, 0.36, 0.62), 0.04, 0.04, "metal_rust")
    # ---------- flags
    pennants(v, (-OUT, -D - 0.03, TOP + 0.29), (0.0, Y, Z0 + H + 0.55), 0.3, 14, seed=3, swing=(0.05, 0.07))
    pennants(v, (0.0, Y, Z0 + H + 0.55), (OUT, -D - 0.03, TOP + 0.29), 0.34, 14, seed=4, swing=(0.05, 0.07))
    v.bar((0.0, Y + 0.05, Z0 + H - 0.2), (0.0, Y + 0.05, Z0 + H + 0.57), 0.05, 0.04, "planks_dark", up=(0, 1, 0))
    for sg in (-1, 1):
        pennants(v, (sg * OUT, -D - 0.05, 5.0), (sg * (OUT + 0.75), -D - 0.3, 0.1), 0.05, 10, seed=6 + sg, gone=0.2, swing=(0.1, 0.06))
        v.rod((sg * (OUT + 0.76), -D - 0.3, -0.2), (sg * (OUT + 0.72), -D - 0.3, 0.16), 0.014, 5, "metal_rust")
        x = sg * OUT
        v.rod((x, D, TOP - 0.4), (x + sg * 0.04, D, TOP + 1.75), 0.016, 5, "planks_raw")
        for a in range(5):                           # chequered flags, or what is left
            q = [(k / 5, w) for k, w in ((a, 0), (a + 1, 0), (a + 1, 1), (a, 1))]
            f = lambda u, w: (x + sg * 0.04 - 1.1 * u, D + 0.10 * math.sin(u * 5.5 + sg) * u ** 0.5, TOP + 0.98 + 0.73 * w - 0.22 * u * u)
            v.face([f(*p) for p in q], "sign_checker", q, smooth=True)
    return s


def BUILD(i):
    return {"jump_sign": jump_sign, "track_lights": track_lights, "start_gate": start_gate}[i](i)
