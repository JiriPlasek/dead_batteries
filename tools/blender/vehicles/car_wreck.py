"""Wreck: burnt-out station wagon, nose on its brake drums, tail on breeze blocks. Police aware."""
import os
import sys

import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
from car_last_ride import AF, AR, house_cage, lower_cage  # noqa: E402
from carparts import *  # noqa: E402,F403
from kit import *  # noqa: E402,F403

NO = (False, False)
HINGE = (0.845, 0.415, 0.0)


def crush(v, k1=1.0):
    """What happened to it, applied to the whole car at once."""
    v = np.asarray(v, float).copy()
    p = v.copy()
    x, y, z = p.T
    n1 = np.array([noise.noise_vector(Vector(q * 1.7 + 7.3)) for q in p])
    n2 = np.array([noise.noise_vector(Vector(q * 4.6 + 1.9)) for q in p])
    v += (n1 * 0.040 + n2 * 0.014) * k1
    # roof caved in, pillars leaning
    w = smoothstep(0.98, 1.45, z) * np.exp(-((x + 0.16) / 0.52) ** 2 - ((y + 0.22) / 0.62) ** 2)
    v[:, 2] -= 0.27 * w
    v[:, 0] += 0.075 * smoothstep(0.95, 1.5, z)
    v[:, 1] -= 0.05 * smoothstep(0.95, 1.5, z) * smoothstep(-1.2, 0.4, y)
    # shunted on the left front corner
    w = smoothstep(1.25, 2.12, y) * smoothstep(0.35, -0.85, x)
    v[:, 1] -= 0.34 * w
    v[:, 0] += 0.10 * w * smoothstep(0.0, -0.8, x)
    v[:, 2] += 0.045 * np.sin(y * 9.0) * w
    # side impact behind the right door, back broken
    q = np.linalg.norm((p - (0.90, -0.95, 0.74)) * (1, 0.75, 1), axis=1) / 0.42
    v[:, 0] -= 0.13 * np.exp(-q ** 2)
    v[:, 2] -= 0.055 * np.exp(-((y + 0.1) / 0.9) ** 2)
    return v


def limp(g, ratio=1.0):
    """Crush a part; its shading is worked out again afterwards."""
    g = g.warp(crush)
    g.n = [None] * len(g.f)
    return g if ratio >= 1 else decimate(g.clean(), ratio)


def shells():
    body, house = shell(*lower_cage(), 2, 3), shell(*house_cage(), 2, 3)
    flank = lambda c, n: n[0] > 0.3
    parts = []
    for y in (AF, AR):
        cut_arch(body, y, 0.445, 0.475, 1.0, loops=(), lip=0.026)
        parts.append(both(wheel_well(y, 0.445, 0.487, 0.50, 0.845, 0.42, 9)))
    seat_house(body, house)

    def hole(s, fn, where, depth=0.034, keep=None, mat="paint"):
        ins, _, cv = s.cut(fn, where)
        ch = [c for _, c in s.chains(cv, ins)]
        out = s.lift(ins, 0.0, keep) if keep else None
        s.remove(ins)
        for c in ch:
            s.lip(c, [(0.004, 0.002), (0.007, 0.007), (0.007, depth)], mat, back="plastic" if depth > 0.03 else None)
        return out

    side = lambda poly: (lambda p: sd_poly(p[:, 1:3], poly))
    # door gone right down to the sill, windows, tail
    ap = fillet([(0.415, 0.505), (0.430, 1.25), (-0.425, 1.25), (-0.415, 0.505)], [0.06, 0, 0, 0.06], 4, closed=True)
    door = hole(body, side(ap), lambda c, n: c[0] > 0.60 and c[2] > 0.44, 0.05, "paint")
    hole(house, side(fillet([(0.450, 0.80), (0.310, 1.02), (0.020, 1.405), (-0.405, 1.405), (-0.405, 0.80)], [0, 0.03, 0.04, 0.03, 0], 3, closed=True)), flank, 0.04)
    hole(house, side(fillet([(-0.525, 1.055), (-1.130, 1.055), (-1.115, 1.400), (-0.525, 1.400)], 0.03, 3, closed=True)), flank)
    hole(house, side(fillet([(-1.245, 1.055), (-1.950, 1.055), (-1.880, 1.385), (-1.245, 1.392)], 0.03, 3, closed=True)), flank)
    hole(house, lambda p: sd_poly(p[:, [0, 2]], fillet([(-0.632, 1.045), (0.632, 1.045), (0.520, 1.432), (-0.520, 1.432)], 0.05, 4, closed=True)), lambda c, n: n[1] > 0.35 and c[1] > -0.1)
    tail = lambda c, n: c[1] < -2.02 and (n[1] < -0.35 or n[2] > 0.3)
    hole(house, lambda p: sd_poly(p[:, [0, 2]], fillet([(-0.590, 0.40), (0.590, 0.40), (0.590, 1.00), (0.520, 1.415), (-0.520, 1.415), (-0.590, 1.00)], [0, 0, 0.2, 0.05, 0.05, 0.2], 3, closed=True)), tail)
    hole(body, lambda p: sd_poly(p[:, [0, 2]], np.array([(-0.590, 0.655), (0.590, 0.655), (0.590, 1.30), (-0.590, 1.30)])), tail)
    # nose: grille mouth and empty lamp sockets
    front = lambda c, n: n[1] > 0.45 and c[1] > 1.8
    hole(body, lambda p: sd_poly(p[:, [0, 2]], fillet([(-0.500, 0.600), (0.500, 0.600), (0.500, 0.862), (-0.500, 0.862)], 0.02, 2, closed=True)), front)
    for z in (0.815, 0.655):
        fl, _ = recess(body, lambda p, z=z: sd_circle(p[:, [0, 2]], (0.655, z), 0.072), front, 0.050, r=0.006, along=(0, 1, 0))
        parts.append(both(fl))
    lamp = fillet([(0.640, 0.680), (0.770, 0.680), (0.770, 0.900), (0.640, 0.900)], 0.012, 1, closed=True)
    fl, _ = recess(body, lambda p: sd_poly(p[:, [0, 2]], lamp), lambda c, n: n[1] < -0.45 and c[1] < -1.9, 0.045, r=0.006, along=(0, -1, 0))
    parts.append(both(fl))
    # bonnet comes off as its own sheet
    bon = fillet([(-0.655, 0.690), (0.655, 0.690), (0.630, 1.955), (-0.630, 1.955)], 0.04, 3, closed=True)
    lid = hole(body, lambda p: sd_poly(p[:, :2], bon), lambda c, n: n[2] > 0.5 and c[1] > 0.55 and c[2] > 0.88, 0.05, "paint")
    # rusted through along the sills and arches
    for poly in ([(-0.62, 0.42), (-0.55, 0.475), (-0.49, 0.455), (-0.42, 0.49), (-0.40, 0.42)], [(0.62, 0.43), (0.66, 0.50), (0.74, 0.485), (0.78, 0.43)],
                 [(-2.05, 0.46), (-2.02, 0.56), (-1.93, 0.545), (-1.90, 0.47)]):
        hole(body, side(fillet(poly, 0.012, 1, closed=True)), lambda c, n: n[0] > 0.2 and c[2] < 0.70, 0.008, None, "metal")
    # shut line of the door that stayed
    body.groove(side([(-0.500, 1.6), (-0.495, 0.505), (-1.02, 0.505), (-1.30, 0.95), (-1.30, 1.6)]), 0.012, 0.012, where=lambda c, n: n[0] > 0.3 and c[2] < 0.985)
    sk = [close_shell(body, 0.022, 0.22), close_shell(house, 0.022, 0.30)]
    return join(sk), join(parts), door, lid


def loose_panels(door, lid):
    """The right-hand door hanging on one hinge and the bonnet blown open."""
    g = []
    inner = plate(fillet([(0.36, 0.545), (0.375, 0.935), (-0.375, 0.935), (-0.365, 0.545)], 0.05, 3, closed=True), 0.012, 0,
                  [fillet(q, 0.03, 2, closed=True) for q in ([(0.29, 0.62), (0.29, 0.86), (0.05, 0.86), (0.05, 0.62)], [(-0.02, 0.62), (-0.02, 0.86), (-0.29, 0.86), (-0.29, 0.62)])], mat="paint")
    inner = inner.xf(T(0.790, 0, 0), R("z", 90), R("x", 90))
    d = join(thicken(decimate(door.copy(), 0.5), 0.016, "metal"), inner, rod((0.80, 0.34, 0.94), (0.80, 0.34, 0.55), 0.010, 5))
    d.n = [None] * len(d.f)
    h = np.array(HINGE)
    g.append(limp(d).xf(T(*(h + (0.030, 0.0, -0.02))), R("z", 48), R("x", 7), R("y", 6), T(*(-h))))
    b = both(lid).weld()
    b.n = [None] * len(b.f)
    r = k.Ref(b)
    ribs = []
    for a, c in (((-0.40, 0.80), (-0.12, 1.84)), ((0.40, 0.80), (0.12, 1.84)), ((-0.52, 1.80), (0.52, 1.80)), ((-0.50, 0.84), (0.50, 0.84))):
        hits = [r.top(lerp(a[0], c[0], t), lerp(a[1], c[1], t)) for t in np.linspace(0, 1, 9)]
        ribs.append(sweep([p - n * 0.030 for p, n in hits], [(-0.024, -0.008), (0.024, -0.008), (0.024, 0.012), (-0.024, 0.012)], normals=[n for _, n in hits], mat="metal", ang=30))
    b = join(thicken(decimate(b, 0.40), 0.014, "metal"), ribs)
    b = b.warp(lambda v: v + np.stack([0 * v[:, 0], 0 * v[:, 0], 0.16 * (np.maximum(0, v[:, 1] - 1.35) / 0.6) ** 2 * (1 + 0.8 * v[:, 0]) + 0.10 * (v[:, 0] / 0.6) ** 2 * smoothstep(0.8, 1.7, v[:, 1])], 1))
    g.append(limp(b).xf(T(0, 0.70, 0.97), R("y", -5), R("x", 37), T(0, -0.70, -0.955)))
    return join(g)


def seat(w, x, y, z, back=0.50, tilt=14, nx=5):
    """What is left of a bench: frame and springs."""
    g = [pipe([(-w / 2, 0.24, 0.0), (w / 2, 0.24, 0.0), (w / 2, -0.24, 0.0), (-w / 2, -0.24, 0.0), (-w / 2, 0.235, 0.0)], 0.014, 0.03, 5, "metal", 1, caps=False)]
    top = [(-w / 2, 0.24, 0.150), (w / 2, 0.24, 0.150), (w / 2, -0.24, 0.120), (-w / 2, -0.24, 0.120)]
    g.append(tube(top, 0.007, 4, closed=True, mat="metal"))
    rnd = random.Random(int(abs(y) * 100))
    for i in range(nx):
        for j in range(3):
            px, py = lerp(-w / 2 + 0.07, w / 2 - 0.07, i / (nx - 1)), lerp(-0.17, 0.17, j / 2)
            if rnd.random() < 0.12:
                continue
            g.append(k.helix((px, py, 0.0), (px + rnd.uniform(-0.03, 0.03), py + rnd.uniform(-0.03, 0.03), rnd.uniform(0.11, 0.19)), 0.042, 0.0055, 3, 6, 3, "metal"))
    bk = [pipe([(-w / 2, 0, 0.0), (-w / 2, 0, back), (w / 2, 0, back), (w / 2, 0, 0.0)], 0.014, 0.07, 6, "metal", 2, caps=False)]
    for i in range(4):
        zz = 0.09 + i * (back - 0.13) / 3
        m = 14
        bk.append(tube([(lerp(-w / 2, w / 2, t / m), 0.004, zz + (0.030 if t % 2 else -0.030)) for t in range(m + 1)], 0.0055, 3, mat="metal", caps=False))
    g.append(join(bk).xf(T(0, -0.25, 0.03), R("x", tilt)))
    return join(g).move(x, y, z)


def inside():
    g = []
    w = 0.655
    fl = plate([(-w, -2.12), (w, -2.12), (w, 0.56), (-w, 0.56)], 0.016, 0, [fillet([(0.28, -0.05), (0.50, 0.02), (0.46, 0.30), (0.30, 0.26)], 0.04, 2, closed=True)], mat="paint").move(z=0.430)
    g.append(fl)
    g.append(sweep([(0, 0.56, 0.44), (0, -1.15, 0.44)], [(-0.15, 0), (0.15, 0), (0.11, 0.13), (0.05, 0.165), (-0.05, 0.165), (-0.11, 0.13)], mat="paint", ang=60))
    fw = fillet([(-0.70, 0.43), (0.70, 0.43), (0.74, 0.90), (0.66, 0.975), (-0.66, 0.975), (-0.74, 0.90)], 0.04, 2, closed=True)
    g.append(plate(fw, 0.016, 0, [circle(0.055, 8) + (-0.30, 0.82), circle(0.035, 7) + (0.26, 0.70), circle(0.028, 7) + (0.40, 0.84)], mat="paint").xf(T(0, 0.62, 0), R("x", 90)))
    # dash with empty instrument holes
    d = plate(fillet([(-0.70, 0.76), (0.70, 0.76), (0.71, 0.93), (-0.71, 0.93)], 0.02, 1, closed=True), 0.012, 0,
              [circle(0.055, 10) + (-0.46, 0.85), circle(0.055, 10) + (-0.32, 0.85), rrect(0.22, 0.07, 0.01, 1) + (0.05, 0.86), rrect(0.30, 0.10, 0.01, 1) + (0.44, 0.84)], mat="metal").xf(T(0, 0.30, 0), R("x", 90))
    g.append(d)
    g.append(sweep([(-0.71, 0.30, 0.93), (0.71, 0.30, 0.93)], [(-0.30, 0.0), (0.02, 0.0), (0.02, 0.016), (-0.30, 0.02)], mat="paint", ang=40))
    st = join(torus(0.175, 0.008, 18, 4, "metal"), [rod((0, 0, 0), (0.175 * math.cos(a), 0.175 * math.sin(a), 0.0), 0.007, 4) for a in (0.3, PI - 0.3)], cyl(0.022, 0.03, 8))
    g.append(place(st, (-0.36, 0.12, 0.93), unit((0.1, -1, 0.55))))
    g.append(rod((-0.36, 0.12, 0.93), (-0.36, 0.50, 0.70), 0.016, 6))
    g.append(seat(1.16, 0, -0.10, 0.50))
    g.append(seat(1.18, 0, -0.98, 0.50, 0.46, 16))
    g.append(rod((0.02, 0.20, 0.58), (0.06, 0.08, 0.86), 0.007, 5))
    return join(g)


def under():
    g = []
    for s in (1, -1):
        g.append(pipe([(s * 0.40, 1.93, 0.52), (s * 0.40, 0.75, 0.50), (s * 0.46, 0.45, 0.40), (s * 0.46, -0.85, 0.40), (s * 0.44, -1.10, 0.56), (s * 0.44, -2.15, 0.56)], 0.042, 0.2, 6, "metal", 2))
    for y, z in ((1.88, 0.52), (0.85, 0.50), (-0.30, 0.40), (-2.05, 0.56)):
        g.append(rod((-0.42, y, z), (0.42, y, z), 0.030, 6))
    e = engine_v8(None, "metal", False).filter(lambda c, n: True)
    g.append(e.scale(1.15).move(0, 1.24, 0.700))
    # intake with nothing on it, bent fan
    g.append(lathe([(0.075, 0), (0.075, 0.05), (0.055, 0.055), (0.050, -0.01), (0, -0.01)], 10, "metal", caps=NO).move(0, 1.26, 0.935))
    for i in range(4):
        g.append(box(0.050, 0.20, 0.006, 0, mat="metal").xf(T(0, 1.565, 0.77), R("y", 90 * i + 20), R("x", 90), T(0, 0.12, 0), R("y", 28)))
    rad = [box(0.62, 0.05, 0.05, 0, mat="metal").move(0, 0, z) for z in (0.42, 0.0)] + [box(0.035, 0.05, 0.42, 0, mat="metal").move(x, 0, 0.21) for x in (-0.29, 0.29)]
    rad += [box(0.009, 0.026, 0.38, 0, mat="metal").move(x, 0, 0.21) for x in np.linspace(-0.25, 0.25, 15) if not 0.02 < x < 0.13]
    g.append(join(rad).xf(T(0.02, 1.80, 0.52), R("x", -9), R("y", 3)))
    # axles down to the drums, one rim left behind
    g.append(solid_axle(AR, 0.42, 0.665, False, cover="metal"))
    for s in (1, -1):
        g.append(lower_arm(0.30, 0.66, AF, 0.44, 0.37, 0.30, 0.14, 0.034, "metal").xf(np.eye(4) if s > 0 else S(-1, 1, 1)))
        g.append(rod((s * 0.40, AF, 0.70), (s * 0.60, AF, 0.40), 0.036, 7))
        g.append(lathe([(0.140, 0.0), (0.152, 0.012), (0.152, 0.090), (0.132, 0.104), (0.045, 0.106), (0.040, 0.14), (0, 0.14)], 16, "metal", caps=(True, False), ang=45).xf(T(s * 0.660, AF, 0.42), R("y", 90 * s)))
        for i in range(5):
            a = TAU * i / 5
            g.append(cyl(0.008, 0.045, 5, mat="metal").xf(T(s * 0.780, AF + 0.075 * math.cos(a), 0.42 + 0.075 * math.sin(a)), R("y", 90)))
        for i in range(3):
            ln = 0.56 - 0.13 * i
            g.append(sweep([(s * 0.52, AR + y, 0.36 + 0.09 * (y / 0.56) ** 2 - 0.013 * i) for y in np.linspace(-ln, ln, 7)], [(-0.03, -0.006), (0.03, -0.006), (0.03, 0.006), (-0.03, 0.006)], mat="metal", ang=30))
    # exhaust hanging off
    g.append(pipe([(0.20, 0.95, 0.46), (0.24, 0.30, 0.33), (0.30, -0.60, 0.28), (0.36, -1.55, 0.18)], 0.026, 0.2, 7, "paint", 3))
    g.append(lathe([(0.026, -0.24), (0.075, -0.22), (0.085, 0.0), (0.075, 0.22), (0.026, 0.24)], 10, "paint", caps=NO, ang=50).xf(T(0.36, -1.50, 0.19), R("x", 82), S(1.3, 1, 1)))
    return join(g)


def bullet_holes(ref_geo):
    """A burst across the right rear door and the tail."""
    r = k.Ref(ref_geo)
    one = join(lathe([(0.021, -0.001), (0.0165, 0.0045), (0.0115, 0.001), (0.0105, -0.003)], 7, "metal", caps=NO, ang=60, wear=1.0), lathe([(0.0115, 0.0012), (0, 0.0012)], 7, "trim", caps=NO))
    g = []
    rnd = random.Random(8)
    for i in range(9):
        h = r.ray((3.0, -0.66 - 0.135 * i + rnd.uniform(-0.02, 0.02), 0.845 - 0.012 * i + rnd.uniform(-0.035, 0.035)), (-1, 0, 0))
        if h:
            g.append(place(one.scale(rnd.uniform(0.85, 1.2)), h[0], h[1], spin=rnd.uniform(0, 50)))
    for i in range(7):
        h = r.ray((-3.0, 0.60 + 0.02 * i * (-1) ** i + 0.10 * i, 0.70 + rnd.uniform(-0.06, 0.08)), (1, 0, 0))
        if h:
            g.append(place(one.scale(rnd.uniform(0.85, 1.2)), h[0], h[1], spin=rnd.uniform(0, 50)))
    return join(g).wear(-1), r


def block():
    """Hollow concrete block lying on its long side, bottom on z = 0."""
    g = plate(rrect(0.39, 0.19, 0.006, 1), 0.19, 0.005, [rrect(0.135, 0.125, 0.012, 1) + (x, 0) for x in (-0.09, 0.09)], mat="accent", rim=0.010)
    return g.xf(R("x", 90)).move(0, 0.095, 0.095)


def main():
    k.reset()
    noise.seed_set(4)  # without it every build is dented differently
    quick = "--quick" in sys.argv
    sh, bits, door, lid = shells()
    skin = limp(sh, 0.50)
    parts = {"skin": skin, "bits": limp(bits), "loose": loose_panels(door, lid), "inside": limp(inside()), "under": under()}
    holes, ref = bullet_holes(skin)
    parts["holes"] = holes
    # council notice
    h = ref.ray((3.0, -2.035, 0.800), (-1, 0, 0))
    note = join(plate(rrect(0.36, 0.20, 0.004, 1), 0.0025, 0, mat="paper"), [text(t, sz, 0.0012, "red", 2, 0.0015).filter(lambda c, n: n[2] > 0.5).move(0, y, 0.003) for t, sz, y in (("POLICE", 0.092, 0.047), ("AWARE", 0.092, -0.042))]).wear(-1).scale(0.92)
    parts["notice"] = place(note, h[0] + h[1] * 0.006, h[1], (0, 0, 1), -6)
    # nose down on the drums, tail up on blocks
    tilt = T(0, AF, 0.150) @ R("x", -5.6) @ T(0, -AF, -0.42)
    out = {n: q.xf(tilt) for n, q in parts.items()}
    zr = (tilt @ np.array((0, AR, 0.42 - 0.062, 1)))[2]
    b = []
    for s, a in ((1, 6), (-1, -11)):
        yb = (tilt @ np.array((0, AR, 0.42, 1)))[1]
        n = 2
        for i in range(n):
            b.append(block().scale(1, 1, zr / n / 0.19).xf(T(s * 0.42, yb, zr / n * i), R("z", a + (90 if i % 2 else 0) + 4 * i)))
    out["blocks"] = join(b)
    for n, q in out.items():
        print("  %-7s %6d" % (n, q.tris()))
    write_car("wreck", join(list(out.values())), {}, {}, 0.15, ao_rays=16 if quick else 48, fit=4.2, reach=0.6)


if __name__ == "__main__":
    main()
