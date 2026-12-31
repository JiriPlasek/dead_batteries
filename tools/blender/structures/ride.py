"""Things cars drive on that are not flat: curves with steady curvature, and decks of boards or panels laid on them.

A track is a list of frames. Each frame has a point p, the travel direction t, the surface normal n and b = t x n, which is to the
right of travel. Visible deck and collision share the same points, so wheels and eyes agree.
"""
import math

import kit
from kit import Vector, lerp


class Fr:
    __slots__ = ("p", "t", "n", "b", "s")

    def __init__(f, p, t, n, s=0.0):
        f.p, f.t = Vector(p), Vector(t).normalized()
        n = Vector(n)
        f.n = (n - f.t * n.dot(f.t)).normalized()
        f.b = f.t.cross(f.n)
        f.s = s

    def at(f, w, h=0.0):
        """Point w to the right and h above the surface."""
        return f.p + f.b * w + f.n * h


def curve(kappa, S, fine=0.02, z0=0.0, y0=0.0):
    """Integrate a curvature kappa(s) in the vertical plane that travels along +Y. Returns [(s, y, z, angle)] every `fine` metres."""
    n = int(math.ceil(S / fine))
    h = S / n
    out, y, z, a = [(0.0, y0, z0, 0.0)], y0, z0, 0.0
    for i in range(n):
        s = i * h
        k1, k2, k4 = kappa(s), kappa(s + h / 2), kappa(s + h)
        am = a + h / 4 * (k1 + k2)
        a1 = a + h / 6 * (k1 + 4 * k2 + k4)
        y += h / 6 * (math.cos(a) + 4 * math.cos(am) + math.cos(a1))
        z += h / 6 * (math.sin(a) + 4 * math.sin(am) + math.sin(a1))
        a = a1
        out.append((s + h, y, z, a))
    return out


def pick(line, s):
    """Interpolated entry of a curve() result."""
    n = len(line) - 1
    S = line[-1][0]
    t = max(0.0, min(1.0, s / S)) * n
    i = min(n - 1, int(t))
    return tuple(lerp(a, b, t - i) for a, b in zip(line[i], line[i + 1]))


def window(s, S, lin, lout):
    """0 to 1 to 0 with no kink anywhere."""
    q = 1.0
    if lin > 0:
        q = min(q, kit.smoother(s / lin))
    if lout > 0:
        q = min(q, kit.smoother((S - s) / lout))
    return q


def ramp(height, angle, lin=3.0, lout=1.5, lead=0.0):
    """Ramp profile that starts flat and ends at `angle` degrees and `height`; curvature fades in over lin and out over lout
    metres. lead = flat metres in front."""
    a1 = math.radians(angle)

    def make(S):
        area = S - lin / 2 - lout / 2          # integral of the window
        k = a1 / area
        return lambda s: k * window(s, S, lin, lout)
    lo, hi = max(lin + lout, 0.5), 400.0
    for _ in range(50):
        m = (lo + hi) / 2
        if curve(make(m), m, 0.05)[-1][2] < height:
            lo = m
        else:
            hi = m
    S = (lo + hi) / 2
    ln = curve(make(S), S, 0.01)
    if lead:
        ln = [(0.0, 0.0, 0.0, 0.0)] + [(s + lead, y + lead, z, a) for s, y, z, a in ln]
        k = int(round(lead / 0.05))
        ln = [(lead * i / k, lead * i / k, 0.0, 0.0) for i in range(k)] + ln[1:]
        # equal steps again
        T = ln[-1][0]
        n = int(T / 0.01)
        out, j = [], 0
        for i in range(n + 1):
            s = T * i / n
            while j < len(ln) - 2 and ln[j + 1][0] < s:
                j += 1
            a, b = ln[j], ln[j + 1]
            q = 0 if b[0] - a[0] < 1e-9 else (s - a[0]) / (b[0] - a[0])
            out.append(tuple(lerp(u, w, q) for u, w in zip(a, b)))
        ln = out
    return ln


def straight_frames(line, x=0.0, step=0.5, y0=0.0, z0=0.0, max_deg=4.0):
    """Frames along a vertical-plane curve, no more than step metres and max_deg degrees apart."""
    S = line[-1][0]
    n = max(int(math.ceil(S / step)), 1)
    out = []
    for i in range(n + 1):
        s, y, z, a = pick(line, S * i / n)
        out.append(Fr((x, y + y0, z + z0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a)), s))
    return out


def dive(fr, up=0.02, down=0.07, n=3):
    """Lift a track a finger above the sand and let its first pieces dip under it, so that nothing flickers and nothing bumps."""
    for i, f in enumerate(fr):
        f.p.z += up - (up + down) * (1 - kit.smooth(0, n, i))


def deck(v, c, fr, ws, t=0.07, mat="planks_dark", kind="boards", mats=None, edge=None, under="planks_dark", side=None, ragged=0.0, wear=0.12, per=2, end0=None,
         end1=None, smooth=True, grid_under=1, cth=None, skip=None, uvs=1.0,
         top=True, panel=None, nose=0.25):
    """Lay a deck over frames. ws = offsets across, kind = "boards" (planks across the track, `per` boards of the picture in every
    strip) or "sheet" (picture runs along the track). mats(i, j) picks a material per strip and column. end0/end1(w) shift the first
    and last row along the travel direction. ragged = how much the board ends differ in length. cth = thickness of the collision.
    panel = (strips, columns): sheets of that many cells, each with its own shade. top=False leaves the surface to somebody else.
    wear is a number or a function of (offset across, distance).
    nose = radius in which the collision rounds off beyond the last edge. That is the way the middle of a wheel really takes over an
    edge (wheels are rays in the game). A square edge is a trap: a car that is pressed down hard drags its belly over the lip, the
    sweep test of the physics catches the edge, and the car is thrown up."""
    m, k = len(fr), len(ws)

    def P(i, j, h=0.0, w=None):
        f = fr[i]
        q = f.at(ws[j] if w is None else w, h)
        if i == 0 and end0:
            q = q + f.t * end0(ws[j])
        if i == m - 1 and end1:
            q = q + f.t * end1(ws[j])
        return q
    if c is not None:
        T = cth or max(t, 0.12)
        arc = [(nose * math.sin(math.radians(q)), nose * math.cos(math.radians(q)) - nose) for q in range(0, 91, 15)] if nose else [(0.0, 0.0)]

        def E(i, j):
            """The edge across the deck at this corner, from the riding surface down: one point, or the round end."""
            return [P(i, j, h) + fr[i].t * s for s, h in arc] if i == m - 1 else [P(i, j)]

        def B(i, j):
            return E(i, j)[-1] if nose and i == m - 1 else P(i, j, -T)
        with c.part():
            for i in range(m - 1):
                for j in range(k - 1):
                    if skip and skip(i, j):
                        continue
                    a, b, d, e = (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)
                    # same diagonal as the visible deck
                    c.face([P(*a), P(*b), P(*d)], smooth=True)
                    c.face([P(*a), P(*d), P(*e)], smooth=True)
                    c.face([B(*a), B(*d), B(*b)])
                    c.face([B(*a), B(*e), B(*d)])
                    for (di, dj), (p, q) in (((0, -1), (e, a)), ((0, 1), (b, d)), ((-1, 0), (a, b)), ((1, 0), (d, e))):
                        ni, nj = i + di, j + dj
                        if 0 <= ni < m - 1 and 0 <= nj < k - 1 and not (skip and skip(ni, nj)):
                            continue
                        ep, eq = E(*p), E(*q)
                        if di == 1 and i == m - 2:
                            for p0, p1, q0, q1 in zip(ep, ep[1:], eq, eq[1:]):
                                c.face([p0, p1, q1, q0], smooth=True)
                            if not nose:
                                c.face([ep[0], B(*p), B(*q), eq[0]])
                        else:
                            c.face(ep + [x for x in (B(*p), B(*q)) if x not in (ep[-1], eq[-1])] + eq[::-1])
    if v is None:
        return P
    sm = kit.SEAMS.get(mat)
    gk = kit.GRAIN.get(mat, "v")
    rng = v.rng
    side = side or mat
    acc = [0.0]
    for i in range(1, m):
        acc.append(acc[-1] + (fr[i].p - fr[i - 1].p).length)
    shade = {}
    with v.part():
        for i in range(m - 1):
            v._b = rng.random()
            if kind == "boards":
                q = rng.randrange(len(sm) - per) if sm else 0
                u0, u1 = (sm[q] + 0.004, sm[q + per] - 0.004) if sm else (0.0, acc[i + 1] - acc[i])
                off = rng.random() * 7
                e0, e1 = (rng.uniform(-1, 1) * ragged, rng.uniform(-1, 1) * ragged) if ragged else (0.0, 0.0)
            for j in range(k - 1):
                if skip and skip(i, j):
                    continue
                mt = mats(i, j) if mats else mat
                w0, w1 = ws[j], ws[j + 1]
                if panel:
                    v._b = shade.setdefault((i // panel[0], j // panel[1]), rng.random())
                if kind == "boards":
                    if ragged and j == 0:
                        w0 -= e0
                    if ragged and j == k - 2:
                        w1 += e1
                    if mt != mat:
                        s2 = kit.SEAMS.get(mt)
                        if s2:
                            pp = min(per, len(s2) - 1)
                            q2 = rng.randrange(max(1, len(s2) - pp))
                            a0, a1 = s2[q2] + 0.004, s2[min(q2 + pp, len(s2) - 1)] - 0.004
                        else:
                            a0, a1 = u0, u1
                    else:
                        a0, a1 = u0, u1
                    uv = [(a0, w0 + off), (a0, w1 + off), (a1, w1 + off), (a1, w0 + off)]
                    if kit.GRAIN.get(mt, "v") == "u":
                        uv = [(b, a) for a, b in uv]
                else:
                    uv = [(w0 * uvs, acc[i] * uvs), (w1 * uvs, acc[i] * uvs), (w1 * uvs, acc[i + 1] * uvs), (w0 * uvs, acc[i + 1] * uvs)]
                    if kit.GRAIN.get(mt, "v") == "u":
                        uv = [(b, a) for a, b in uv]
                ps = [P(i, j, 0, w0), P(i, j + 1, 0, w1), P(i + 1, j + 1, 0, w1), P(i + 1, j, 0, w0)]
                wr = [wear(ws[b], acc[a]) for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))] if callable(wear) else [wear] * 4
                if top:
                    v.face([ps[0], ps[1], ps[2]], mt, uv[:3], wear=wr[:3], smooth=smooth)
                    v.face([ps[0], ps[2], ps[3]], mt, [uv[0], uv[2], uv[3]], wear=[wr[0], wr[2], wr[3]], smooth=smooth)
                for (di, dj), (p, q) in (((0, -1), (3, 0)), ((0, 1), (1, 2)), ((-1, 0), (0, 1)), ((1, 0), (2, 3))):
                    ni, nj = i + di, j + dj
                    if 0 <= ni < m - 1 and 0 <= nj < k - 1 and not (skip and skip(ni, nj)):
                        continue
                    na, nb = (fr[i].n, fr[i + 1].n) if dj else ((fr[i].n,) * 2 if di < 0 else (fr[i + 1].n,) * 2)
                    if dj < 0:
                        na, nb = nb, na
                    A, B = ps[p], ps[q]
                    v.face([A, A - na * t, B - nb * t, B], side, [(uv[p][0], uv[p][1]), (uv[p][0], uv[p][1] + t), (uv[q][0], uv[q][1] + t), uv[q]], wear=0.85)
    if under:
        cols = [ws[0]] + [ws[int(round(j * (k - 1) / grid_under))] for j in range(1, grid_under)] + [ws[-1]] if not skip else ws
        with v.part():
            for i in range(m - 1):
                v._b = rng.random()
                for j in range(len(cols) - 1):
                    if skip and skip(i, j):
                        continue
                    a, b = ws.index(cols[j]), ws.index(cols[j + 1])
                    ps = [P(i, a, -t), P(i + 1, a, -t), P(i + 1, b, -t), P(i, b, -t)]
                    uv = [(acc[i], cols[j]), (acc[i + 1], cols[j]), (acc[i + 1], cols[j + 1]), (acc[i], cols[j + 1])]
                    if kit.GRAIN.get(under, "v") == "u":
                        uv = [(q, p) for p, q in uv]
                    v.face(ps, under, uv, smooth=smooth, dirt=0.75)
    return P


def ribbon(v, fr, w0, w1, h, mat, wear=0.2, every=None, t=None):
    """Thin line painted or lying on a deck, from offset w0 to w1. every(i) says which stretches get it."""
    acc = 0.0
    with v.part():
        for i in range(len(fr) - 1):
            L = (fr[i + 1].p - fr[i].p).length
            if every is None or every(i):
                a, b = fr[i], fr[i + 1]
                v.face([a.at(w0, h), a.at(w1, h), b.at(w1, h), b.at(w0, h)], mat, [(w0, acc), (w1, acc), (w1, acc + L), (w0, acc + L)], wear=wear, smooth=True)
            acc += L


def picture(v, fr, name, w0, w1, s0, s1, h=0.004, nw=8):
    """A sign picture lying on the deck between the distances s0 (its lower edge) and s1."""
    idx = [f for f in fr if s0 - 1e-6 <= f.s <= s1 + 1e-6]
    with v.part():
        for a, b in zip(idx, idx[1:]):
            for j in range(nw):
                q0, q1 = lerp(w0, w1, j / nw), lerp(w0, w1, (j + 1) / nw)
                u0, u1 = j / nw, (j + 1) / nw
                va, vb = (a.s - s0) / (s1 - s0), (b.s - s0) / (s1 - s0)
                v.face([a.at(q0, h), a.at(q1, h), b.at(q1, h), b.at(q0, h)], "sign_" + name, [(u0, va), (u1, va), (u1, vb), (u0, vb)], smooth=True)


def seams(v, fr, ws, rows, cols, w=0.014, mat="iron_dark", h=0.003, gap=0.0, seed=1):
    """Dark joints between panels: across at the frame numbers `rows`, along at the offsets `cols`."""
    rng = kit.random.Random(seed)
    for i in rows:
        f = fr[i]
        for a, b in zip(ws, ws[1:]):
            if rng.random() >= gap:
                with v.part(b=0.5):
                    v.face([f.at(a, h) - f.t * w / 2, f.at(b, h) - f.t * w / 2, f.at(b, h) + f.t * w / 2, f.at(a, h) + f.t * w / 2], mat, dirt=0.5)
    for q in cols:
        ribbon(v, fr, q - w / 2, q + w / 2, h, mat)


def facets(P, rows, cols):
    """Largest angle between neighbouring pieces along the ride and longest piece, for the build log."""
    big, long_ = 0.0, 0.0
    for j in range(cols):
        d = [(P(i + 1, j) - P(i, j)) for i in range(rows - 1)]
        for a, b in zip(d, d[1:]):
            big = max(big, math.degrees(a.angle(b)))
        long_ = max(long_, max(q.length for q in d))
    return round(big, 2), round(long_, 2)


def round_shell(g, r0, r1, za, ys, n=96, hole=None, half=0, rows=None, step=0.5, seed=3, mat="concrete", ends=(True, True), trim=None):
    """Closed tube along Y between the radii r0 and r1 with its axis at height za, made for driving inside and on top. hole = outline
    of an opening in the crown, unrolled: (way round at the middle radius, y); it has to lie within `half` corners each side of the
    crown and between the numbers rows = (first, last) of ys. trim(k, sign) gives y of the two ends at corner k (0 = crown).
    Meant for collision."""
    rm, t = (r0 + r1) / 2, (r1 - r0) / 2
    top = n // 2

    def P(k, y, r):
        a = kit.TAU * (k % n) / n - math.pi / 2
        if trim and y in (ys[0], ys[-1]):
            y = trim((top - k) % n, -1 if y == ys[0] else 1)
        return Vector((r * math.cos(a), y, za + r * math.sin(a)))
    with g.part(b=0.4):
        for i, (y0, y1) in enumerate(zip(ys, ys[1:])):
            for k in range(n):
                if hole and rows[0] <= i < rows[1] and top - half <= k < top + half:
                    continue
                for r, sg in ((r0, -1), (r1, 1)):
                    f = [P(k, y0, r), P(k, y1, r), P(k + 1, y1, r), P(k + 1, y0, r)]
                    m = (f[0] + f[2]) / 2
                    g.face(f, mat, smooth=True, out=Vector((m.x, 0, m.z - za)) * sg)
        for y, sg, on in ((ys[0], -1, ends[0]), (ys[-1], 1, ends[1])):
            if on:
                for k in range(n):
                    g.face([P(k, y, r0), P(k + 1, y, r0), P(k + 1, y, r1), P(k, y, r1)], mat, out=(0, sg, 0))
    if not hole:
        return
    st = kit.TAU / n * rm

    def roll(p):
        a = p[0] / rm
        return Vector(((rm + p[2]) * math.sin(a), p[1], za + (rm + p[2]) * math.cos(a)))
    X = [st * k for k in range(-half, half + 1)]
    ya, yb = ys[rows[0]], ys[rows[1]]
    mid = ys[rows[0] + 1:rows[1]]
    O = [(x, ya) for x in X] + [(X[-1], y) for y in mid] + [(x, yb) for x in reversed(X)] + [(X[0], y) for y in reversed(mid)]
    nor = kit.offset(hole, 1.0)
    with g.warp(roll), g.part(b=0.4):
        for h, dn in ((-t, True), (t, False)):
            g.region(O, [hole], mat, step, height=lambda x, y: h, down=dn, smooth=True, seed=seed)
        m = len(hole)
        for i in range(m):
            j = (i + 1) % m
            g.face([(*hole[i], -t), (*hole[j], -t), (*hole[j], t), (*hole[i], t)], mat, out=(nor[i][0] - hole[i][0], nor[i][1] - hole[i][1], 0))
