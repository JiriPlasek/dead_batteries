"""Books of Dale's: platforms, a tent to jump, a pile with a cutting mat over it, and a lever arch file whose cover hangs to the floor."""
import math

import atlas
import fk
import kit
import lines
from fk import Fr, M, UP, Vector, lerp, linspace, rad

IDS = ["book_a", "book_b", "book_c", "book_d", "book_e", "book_open", "book_stairs", "binder"]
SIZE = {"book_a": (11.0, 15.0, 2.9, True), "book_b": (9.0, 14.0, 1.9, False), "book_c": (13.5, 17.5, 2.2, True), "book_d": (8.6, 13.4, 3.0, False), "book_e": (12.2, 16.0, 1.5, True)}
# sheet, front cover, back; colour of the cloth where a binding has no jacket
DRESS = {"book_a": (1, "a", "a_spine", None), "book_b": (1, "b", "b_spine", None), "book_c": (3, "c", "c_spine", "green"), "book_d": (2, "d", "d_spine", None),
         "book_e": (2, "e", "e_spine", None)}
SHOTS = {}
PASTE = (300, 240, 420, 330)          # plain paper, on the sheet of bits


def cover(sheet, name, bx, by):
    """Place on a front cover: x runs from the fore edge to the spine, y from the head to the tail."""
    x0, y0, x1, y1 = atlas.BOOKS[sheet][name]
    return lambda x, y: atlas.uv(lerp(x0 + 1, x1 - 1, min(1.0, max(0.0, 0.5 - x / bx))), lerp(y0 + 1, y1 - 1, min(1.0, max(0.0, 0.5 + y / by))))


def backing(sheet, name, by):
    """Place on a spine: y from the head to the tail, k = 0 at the back cover, 1 at the front cover."""
    x0, y0, x1, y1 = atlas.BOOKS[sheet][name]
    if y1 - y0 > x1 - x0:          # stands in its sheet
        return lambda y, k: atlas.uv(lerp(x0 + 1, x1 - 1, k), lerp(y0 + 1, y1 - 1, min(1.0, max(0.0, 0.5 + y / by))))
    return lambda y, k: atlas.uv(lerp(x0 + 1, x1 - 1, min(1.0, max(0.0, 0.5 + y / by))), lerp(y1 - 1, y0 + 1, k))


def solid(p, x, y, z, rz, size, sid):
    bx, by, bz, hard = size or SIZE[sid]
    with p.c.at(x, y, z, rz=rz):
        fk.tablet(p.c, kit.rrect(-bx / 2, -by / 2, bx / 2, by / 2, 0.12, 1), 0.0, bz, 0.16, 0.0, 2)


def hardback(v, bx, by, bz, mat, place, back, cloth=None, name="pages", slip=None, off=0.0):
    """Closed book on its back cover, spine at +X, foot of its cover toward +Y. mat = sheet with its print, place(x, y) and back(y, k)
    = where on it; cloth = tinted material for the parts without a print."""
    hx, hy = bx / 2, by / 2
    t, o = 0.2, 0.25
    O = kit.rrect(-hx, -hy, hx - 0.25, hy, 0.12, 2)
    for z0, top in ((0.0, False), (bz - t, True)):
        own = cloth if cloth and not (top and place) else mat
        side = dict() if cloth else dict(suv=fk.border(O, place))
        fk.tablet(v, O, z0, z0 + t, 0.07, None, 2, cloth or mat, top=own, step=2.5, faces="ts", topuv=None if own == cloth else place, **side)
        i0 = len(v.F)
        with v.part():
            v.region(kit.offset(kit.ccw(O), 0.07), [], M("bits"), None, height=lambda x, y: z0, down=True)
        fk.spot(v, i0, PASTE)
    # the boards look out over the leaves: their inside is papered
    i0 = len(v.F)
    for a, b, c, d in ((-hx + 0.06, -hy + 0.06, -hx + 0.55, hy - 0.06), (-hx + 0.55, -hy + 0.06, hx - 0.4, -hy + 0.5), (-hx + 0.55, hy - 0.5, hx - 0.4, hy - 0.06)):
        with v.part():
            v.region(kit.rect(a, b, c, d), [], M("bits"), None, z=t + 0.012)
    fk.spot(v, i0, PASTE)
    fk.pages(v, -hx + o, hx - 0.42, -hy + o, hy - o, t, bz - t, name, 0.16, 4, off)
    n = 8
    ys = kit.cuts(-hy, hy, 2.5)
    arc = [(hx - 0.32 + 0.32 * math.cos(q), bz / 2 + (bz / 2) * math.sin(q)) for q in [rad(a) for a in linspace(-90, 90, n + 1)]]
    spine(v, arc, ys, mat, back)
    # head bands: a stitch of red at both ends of the back
    i0 = len(v.F)
    for y in (-hy + o - 0.03, hy - o + 0.03):
        v.tube([(a - 0.30, y, lerp(z, bz / 2, 0.16)) for a, z in arc], 0.085, 5, M("bits"), caps=False)
    fk.spot(v, i0, (310, 711, 350, 720))
    if slip:
        marker(v, slip, bz * 0.62)


def spine(v, arc, ys, mat, back, t=0.16):
    """Curved back of a hardback; arc = (x, z) from below to above."""
    n = len(arc)
    mz = sum(a[1] for a in arc) / n
    inn = [(a[0] - t, lerp(a[1], mz, 0.08)) for a in arc]
    acc = [0.0]
    for a, b in zip(arc, arc[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    k = [q / acc[-1] for q in acc]
    dark = [atlas.uv(*q) for q in ((300, 330), (340, 330), (340, 300), (300, 300))]
    with v.part():
        for y0, y1 in zip(ys, ys[1:]):
            for i in range(n - 1):
                a, b = arc[i], arc[i + 1]
                v.face([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], mat, [back(y0, k[i]), back(y1, k[i]), back(y1, k[i + 1]), back(y0, k[i + 1])],
                       out=(1, 0, (a[1] + b[1]) / 2 - mz), smooth=True, wear=0.1)
                a, b = inn[i], inn[i + 1]
                v.face([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], M("bits"), dark, out=(-1, 0, 0), smooth=True)
        for y, sg in ((ys[0], -1), (ys[-1], 1)):
            e = y - sg * 0.12
            for i in range(n - 1):
                v.face([(arc[i][0], y, arc[i][1]), (arc[i + 1][0], y, arc[i + 1][1]), (inn[i + 1][0], y, inn[i + 1][1]), (inn[i][0], y, inn[i][1])], mat,
                       [back(y, k[i]), back(y, k[i + 1]), back(e, k[i + 1]), back(e, k[i])], out=(0, sg, 0), wear=0.6)


def marker(v, at, z):
    """A bus ticket between the leaves: (x, y, turn, how far it looks out). It lies in the block and droops outside."""
    x, y, rz, out = at
    x0, y0, x1, y1 = atlas.BITS["slip"]
    w, h = 3.07, 9.6

    def fn(a, b):          # b: 0 deep inside .. 1 the end one sees
        d = max(0.0, b * h - (h - out))
        return ((a - 0.5) * w, b * h - h + out, -0.06 * d ** 1.7)
    with v.at(x, y, z, rz=rz):
        fk.sheet(v, fn, [0.0, 0.5, 1.0], [1 - (out + 0.1) / h] + linspace(1 - out / h, 1.0, 5), M("bits"), lambda a, b: atlas.uv(lerp(x0 + 1, x1 - 1, a), lerp(y1 - 2, y0 + 1, b)), 0.03)


def curl(x, y, bx, by, a, b):
    """How far the corners of a paper cover stand up: a at the head, b at the tail of its fore edge; the whole edge a little."""
    hx, hy = bx / 2, by / 2
    e = 0.07 * max(0.0, 1 - (x + hx) / 3.5) ** 2
    for q, sg, r in ((a, -1, 2.4), (b, 1, 2.9)):
        d = ((x + hx) + (hy - sg * y)) / r          # folds along a diagonal
        e += q * max(0.0, 1 - d) ** 1.6
    return e


def paperback(v, bx, by, bz, mat, place, back, name="pages2", up=(0.10, 0.42), off=0.0):
    hx, hy = bx / 2, by / 2
    f = lambda x, y: curl(x, y, bx, by, *up)          # noqa: E731
    xs = [-hx, -hx + 0.35, -hx + 0.8, -hx + 1.3, -hx + 1.9, -hx + 2.7, 0.0, hx - 0.42, hx - 0.07]
    ys = [-hy, -hy + 0.5, -hy + 1.1, -hy + 1.8, -hy + 2.6, -hy * 0.4, hy * 0.1, hy - 3.2, hy - 2.4, hy - 1.7, hy - 1.1, hy - 0.5, hy]
    t = 0.05
    fk.sheet(v, lambda x, y: (x, y, bz + f(x, y)), xs, ys, mat, place, t, M("bits"), lambda x, y: atlas.uv(360 + 4 * x, 285 + 4 * y), rim="uvV")
    # back, pushed in a little by being read, and the lower cover
    prof = [(hx - 0.07, bz, 1.0), (hx - 0.015, bz - 0.03, 0.985)] + [(hx - 0.02 - 0.10 * math.sin(math.pi * q), lerp(bz - 0.1, 0.1, q), lerp(0.95, 0.05, q)) for q in linspace(0, 1, 5)] + [
        (hx - 0.015, 0.03, 0.015), (hx - 0.07, 0.0, 0.0)]
    with v.part():
        yy = kit.cuts(-hy, hy, 2.5)
        for (x0, z0, k0), (x1, z1, k1) in zip(prof, prof[1:]):
            for a, b in zip(yy, yy[1:]):
                v.face([(x0, a, z0), (x0, b, z0), (x1, b, z1), (x1, a, z1)], mat, [back(a, k0), back(b, k0), back(b, k1), back(a, k1)], smooth=True, wear=0.15, out=(1, 0, (z0 + z1) / 2 - bz / 2))
    O = kit.rrect(-hx, -hy, hx - 0.05, hy, 0.06, 1)
    fk.tablet(v, O, 0.0, t, 0.02, None, 1, mat, faces="s", suv=fk.border(O, place))
    fk.pages(v, -hx + 0.05, hx - 0.07, -hy + 0.03, hy - 0.03, t, bz - t, name, 0.0, 1, off, top=True, lift=lambda x, y: 0.35 * f(x, y))


def dressed(p, sid):
    bx, by, bz, hard = SIZE[sid]
    n, front, sp, cloth = DRESS[sid]
    solid(p, 0, 0, 0, 0, None, sid)
    m, place, back = M("books%d" % n), cover(n, front, bx, by), backing(n, sp, by)
    k = IDS.index(sid)
    if hard:
        slip = {"book_a": (-1.9, by / 2 - 0.25, 4.0, 1.5), "book_c": (2.6, -by / 2 + 0.25, 176.0, 1.1)}.get(sid)
        hardback(p.v, bx, by, bz, m, place, back, M("cloth_" + cloth) if cloth else None, "pages" if k % 2 == 0 else "pages2", slip, 3.1 * k)
    else:
        paperback(p.v, bx, by, bz, m, place, back, "pages2", {"book_b": (0.10, 0.42), "book_d": (0.34, 0.16)}[sid], 3.7 * k)


def tent(p):
    ln = lines.tent()
    v, c = p.v, p.c
    X = 11.0
    fr = fk.frames(ln, 1.0, 4.0, y0=-13.7, z0=lines.CARD)
    sec = fk.band(X, lines.CARD, 11)
    S = ln.S
    x0, y0, x1, y1 = atlas.BOOKS[4]["wrap"]

    def print_(s, w, inn=0.0):          # the front cover is the way up; its head lies toward +X
        s, w = lerp(s, S / 2, inn), lerp(w, 0.0, inn)
        return atlas.uv(lerp(x1 - 2, x0 + 2, s / S), lerp(y1 - 2, y0 + 2, min(1.0, max(0.0, 0.5 + w / (2 * X)))))

    def uv(i, j, f):
        w, h = sec[j % len(sec)]
        if f == 0:
            return atlas.uv(360 + 4 * w, 285 + 2 * (fr[i].s - S / 2))
        return print_(fr[i].s, w, 0.0 if h > -0.02 else 0.02)
    fk.loft(v, fr, lambda i, f: sec, lambda j: M("bits") if j == 0 else M("books4"), capmat=M("books4"), wear=lambda j: 0.4 if 0 < j < 6 else 0.05, uv=uv, capuv=lambda w, h: print_(0.05, w * 0.98, 0.004))
    # ---------- the two halves of the leaves hang below the covers; the text can be read while driving through
    mid = S / 2
    half = X - 0.3
    pg = atlas.BOOKS["page"]
    for sg, name in ((-1, "left"), (1, "right")):
        s0, s1 = mid - 0.55, 1.35              # from the spine to the fore edge
        ks = linspace(0, 1, 15)
        out, inn = [], []
        for k in ks:
            s = lerp(s0, s1, k)
            y, z, a = ln.at(s)
            y, z = y - 13.7, z + lines.CARD
            t = 1.25 * (1 - 0.55 * k ** 3) * kit.smooth(-0.05, 0.22, k) + 0.12
            n = (-math.sin(a), math.cos(a))
            o = lines.CARD + 0.03
            out.append((y - n[0] * o, z - n[1] * o))
            inn.append((y - n[0] * (o + t), max(0.03, z - n[1] * (o + t))))
        acc = [0.0]
        for a, b in zip(inn, inn[1:]):
            acc.append(acc[-1] + math.dist(a, b))
        a0, b0, a1, b1 = pg[name]

        def text(k, x):
            u = acc[k] / acc[-1]
            return atlas.uv(lerp(a0 + 2, a1 - 2, 1 - u if sg < 0 else u), lerp(b1 - 2, b0 + 2, 0.5 + x / (2 * half)))
        xs = kit.cuts(-half, half, 2.7)
        P = lambda q, x: (x, -sg * q[0], q[1])          # noqa: E731
        with v.part(b=0.5):
            for i in range(len(ks) - 1):
                for u, w in zip(xs, xs[1:]):
                    v.face([P(inn[i], u), P(inn[i], w), P(inn[i + 1], w), P(inn[i + 1], u)], M("page"), [text(i, u), text(i, w), text(i + 1, w), text(i + 1, u)], out=(0, 0, -1), smooth=True)
                for x, d in ((-half, -1), (half, 1)):
                    q = [(inn[i], acc[i], 0), (inn[i + 1], acc[i + 1], 0), (out[i + 1], acc[i + 1], 1), (out[i], acc[i], 1)]
                    v.face([P(a, x) for a, _, _ in q], M("bits"), [fk.strip("pages2", l + 5.0 * (d > 0), h, 16.0) for _, l, h in q], out=(d, 0, 0))
            for u, w in zip(xs, xs[1:]):
                q = [(inn[-1], u, 0), (inn[-1], w, 0), (out[-1], w, 1), (out[-1], u, 1)]
                v.face([P(a, x) for a, x, _ in q], M("bits"), [fk.strip("pages", x, h, 16.0) for _, x, h in q], out=(0, -sg, 0.2))
    # somebody got as far as this: a bus ticket near the front, hanging out at the foot
    f = Vector((0, 0, 0))
    y, z, a = ln.at(7.6)
    d = (math.cos(a), math.sin(a))
    n = (-math.sin(a), math.cos(a))
    f = Vector((-half, y - 13.7 - n[0] * 0.62, z + lines.CARD - n[1] * 0.62))
    b0, c0, b1, c1 = atlas.BITS["slip"]

    def fn(a, b):
        w = (a - 0.5) * 3.07
        l = b * 9.6 - 7.4
        q = max(0.0, l)
        return (f.x - l + 0.02 * q * q, f.y + d[0] * w, f.z + d[1] * w - 0.07 * q ** 1.7)
    fk.sheet(v, fn, [0.0, 0.5, 1.0], [6.4 / 9.6] + linspace(7.5 / 9.6, 1.0, 5), M("bits"), lambda a, b: atlas.uv(lerp(b1 - 1, b0 + 1, a), lerp(c1 - 2, c0 + 1, b)), 0.03)
    # ---------- collision: one body pushed along the spine, its upper side is the way over, its lower side the tunnel
    up = [(f.p.y, f.p.z) for f in fr]
    low = []
    for f in fr[::2]:
        k = abs(f.p.y)
        z = f.p.z - (1.65 if k < 9.5 else 1.65)
        if z > 0.35 and k < 10.0:
            low.append((f.p.y, z))
    w = 1.1
    poly = [(-13.7 - w, -0.04), (low[0][0] - 0.3, -0.04)] + [(y, z) for y, z in low] + [(low[-1][0] + 0.3, -0.04), (13.7 + w, -0.04)] + list(reversed(up))
    P = [Vector((0, a, b)) for a, b in poly]
    k = len(P)
    with c.part():
        for x0, x1 in zip(kit.cuts(-X, X, 5.5), kit.cuts(-X, X, 5.5)[1:]):
            for i in range(k):
                a, b = P[i], P[(i + 1) % k]
                c.face([(x0, a.y, a.z), (x0, b.y, b.z), (x1, b.y, b.z), (x1, a.y, a.z)], smooth=True)
        pts, T = kit.triangulate(kit.ccw([(q.y, q.z) for q in P]))
        for x, sg in ((-X, -1), (X, 1)):
            for t in T:
                c.face([(x, pts[i][0], pts[i][1]) for i in t], out=(sg, 0, 0))
    print("TENT ridge %.2f, steepest %.1f, tunnel %.2f high" % (max(f.p.z for f in fr), ln.steepest(), max(z for _, z in low)))


def stairs(p):
    v, c = p.v, p.c
    ln = lines.MAT
    fr = fk.frames(ln, 1.0, 2.0, y0=-19.5, z0=lines.CARD)
    sec = fk.band(7.0, lines.CARD, 7)
    mt = atlas.MAT
    fk.loft(v, fr, lambda i, f: sec, M("mat"), wear=lambda j: 0.6 if 0 < j < 6 else 0.05,
            uv=lambda i, j, f: ((sec[j % len(sec)][0] * 0.995 / mt["half"] + 1) / 2, (fr[i].s + 0.4) / mt["run"]), capuv=lambda w, h: ((w * 0.99 / mt["half"] + 1) / 2, 0.02 + h * 0.05))
    fk.solid(c, fr, lambda i, f, d: fk.band(7.0, 0.24, [-6.85, 0.0, 6.85], seg=0, drop=d), n=0.1)
    fk.wedge(c, fr[0], 7.0, lines.CARD)
    fk.wedge(c, fk.back(fr[-1]), 6.9, lines.CARD, 1.0, 6.3)
    import player
    player.fill(c, fr, 6.9, 1.0)
    end = ln.end[1] - 19.5

    def under(z):                   # where the lower side of the mat is z high
        return next(f.at(0, -lines.CARD).y for f in fr if f.at(0, -lines.CARD).z >= z - 0.02)
    h = 2.1
    y2, y1 = under(2 * h), under(h)
    # piles of three, two and one; every book a little askew. Only the backs of the first pile can be read
    kinds = [("s3", "green"), ("s2", "red"), ("s1", "blue"), ("s1", "blue"), ("s3", "green"), ("s2", "red")]
    n_ = 0
    for k, (y, n) in enumerate(((19.5 - 5.6, 3), (y2 + 5.3, 2), (y1 + 4.9, 1))):
        for i in range(n):
            t = [0.0, 1.2, -0.8, 0.7, -1.4, 0.5][(k * 2 + i) % 6]
            deep = {3: 11.0, 2: 10.4, 1: 9.6}[n]
            size = (deep, 16.6 - 0.25 * ((k + i) % 3), h, True)
            solid(p, 0.15 * t, y, i * h, 90 + t * 0.6, size, "x")
            name, tint = kinds[n_]
            n_ += 1
            with v.at(0.15 * t, y, i * h, rz=90 + t * 0.6):
                hardback(v, size[0], size[1], h, M("books3"), None, backing(3, name, size[1]), M("cloth_" + tint), "pages" if n_ % 2 else "pages2", None, 2.7 * n_)
    fk.check_foot("mat", ln)
    print("STAIRS mat ends at y %.2f, books begin at %.2f and %.2f" % (end, y2, y1))


def binder(p):
    v, c = p.v, p.c
    ln = lines.BINDER
    y0 = -ln.end[1] / 2 - 0.3
    fr = fk.frames(ln, 1.0, 2.0, y0=y0, z0=lines.CARD)
    ye = fr[-1].p.y
    sec = fk.band(10.0, lines.CARD, 10)
    K = M("cloth_black")
    fk.loft(v, fr, lambda i, f: sec, K, wear=lambda j: 0.8 if 0 < j < 6 else 0.05)
    fk.solid(c, fr, lambda i, f, d: fk.band(10.0, 0.3, [-9.8, 0.0, 9.8], seg=0, drop=d), n=0.25)
    fk.wedge(c, fr[0], 10.0, lines.CARD)
    import player
    player.fill(c, fr, 9.8, 1.4, 0.28)
    # spine, back cover
    p.c.box(20.0, 0.24, 4.95, (0, ye + 0.1, 0), c=0.07, base=True, step=2.5)
    v.box(20.0, 0.24, 4.95, (0, ye + 0.1, 0), K, c=0.07, base=True, step=2.5)
    v.box(20.0, 18.2, 0.2, (0, ye - 9.0, 0.0), K, c=0.06, base=True, step=3.0)
    c.box(20.0, 8.0, 0.2, (0, ye - 4.0, -0.02), base=True)
    # label and finger hole on the back of the file, steel along its lower corners
    yb = ye + 0.22
    with v.at(m=kit.Matrix.Translation((1.8, yb, 2.55)) @ kit.Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))):
        fk.patch(v, M("bits"), atlas.BITS["label"], 12.0, 3.5, 0.03, 4, 1)
    with v.at(m=kit.Matrix.Translation((-7.0, yb, 2.35)) @ kit.Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))):
        v.lathe([(1.02, 0.0), (1.0, 0.06), (0.92, 0.10), (0.84, 0.06), (0.80, -0.10)], 32, M("steel"), wear=0.6)
        fk.disc(v, 0.82, -0.02, 0.012, (0, 0), 32, 0.004, M("black"), seg=1, bottom=False)
    for sx in (-1, 1):
        for y in (ye + 0.1, ye - 17.9):
            v.box(1.5, 0.5, 0.34, (sx * 9.32, y, -0.02), M("steel"), c=0.05, base=True)
            v.box(0.5, 1.5, 0.34, (sx * 9.80, y + (-0.6 if y > 0 else 0.6), -0.02), M("steel"), c=0.05, base=True)
    lever(p, 0.0, ye - 1.05)
    # what should be inside
    fk.laid(v, ln, (-0.8, 9.6), -7.0, 14.0, 7.0, atlas.BITS["envelope"], y0, lines.CARD)
    fk.check_foot("binder", ln)


def lever(p, x, y):
    """Lever arch mechanism, close to the back of the file so that a car gets past it."""
    v, c = p.v, p.c
    S = M("steel")
    z = 0.2
    v.box(10.2, 1.7, 0.10, (x, y, z), S, c=0.03, base=True)
    for u in (-4.6, 4.6):
        fk.screw(v, (x + u, y, z + 0.10), 0.26, 0.10, S, 20 + 40 * (u > 0))
    for u in (-2.56, 2.56):
        # posts on the plate, arches over them, a finger wide apart where they meet
        v.tube([(x + u, y + 0.45, z + 0.1), (x + u, y + 0.45, z + 2.7)], 0.19, 10, S)
        q = [(x + u, y - 0.45, z + 0.1), (x + u, y - 0.45, z + 2.5)] + [(x + u, y - 0.45 * math.cos(rad(a)), z + 2.5 + 0.95 * math.sin(rad(a))) for a in (30, 60, 90, 120, 150, 172)]
        v.tube(q, 0.17, 10, S)
    v.tube([(x - 3.3, y - 0.45, z + 0.32), (x + 3.3, y - 0.45, z + 0.32)], 0.2, 10, S)
    v.tube([(x + 3.25, y - 0.45, z + 0.32), (x + 3.7, y - 0.45, z + 0.7), (x + 4.15, y - 0.43, z + 3.0), (x + 4.35, y - 0.42, z + 3.55)], 0.16, 10, S)
    c.box(7.6, 1.6, 3.7, (x + 0.7, y, 0.1), c=0.3, base=True)


def BUILD(sid):
    p = fk.Piece(sid, seed=540 + IDS.index(sid))
    if sid in SIZE:
        dressed(p, sid)
    else:
        {"book_open": tent, "book_stairs": stairs, "binder": binder}[sid](p)
    return p
