"""The lines one drives along in Act 3, in the plane of travel: distance s, way y (forward), height z, angle a. No Blender needed.

Everything here is metres of the game (1 m = 1/64 m of the real thing), so mm(…) turns a ruler's millimetres into it.
usage: python tools/blender/floor/lines.py       prints heights, lengths, steepest slopes and tightest radii of all ramps
"""
import math

MM = 0.064


def mm(*q):
    return q[0] * MM if len(q) == 1 else tuple(v * MM for v in q)


def smoother(t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return t * t * t * (t * (t * 6 - 15) + 10)


class Line:
    """Points of a profile, evenly spaced. seg = [(length, curvature)], curvature changes softly over `ease` metres."""

    def __init__(self, segs, ease=1.5, z0=0.0, a0=0.0, fine=0.02):
        cut, s = [], 0.0
        for L, k in segs:
            cut.append((s, s + L, k))
            s += L
        self.S = s

        def kap(q):
            k = cut[0][2]
            for (a0_, b0, k0), (a1, b1, k1) in zip(cut, cut[1:]):
                e = min(ease, (b0 - a0_), (b1 - a1)) / 2
                k += (k1 - k0) * (smoother((q - b0 + e) / (2 * e)) if e > 1e-6 else float(q >= b0))
            return k
        self.kap = kap
        n = int(math.ceil(s / fine))
        h = s / n
        y, z, a = 0.0, z0, a0
        self.p = [(0.0, y, z, a)]
        for i in range(n):
            q = i * h
            k1, k2, k4 = kap(q), kap(q + h / 2), kap(q + h)
            am, a1 = a + h / 4 * (k1 + k2), a + h / 6 * (k1 + 4 * k2 + k4)
            y += h / 6 * (math.cos(a) + 4 * math.cos(am) + math.cos(a1))
            z += h / 6 * (math.sin(a) + 4 * math.sin(am) + math.sin(a1))
            a = a1
            self.p.append((q + h, y, z, a))

    def at(self, s):
        """(y, z, angle) at the distance s."""
        n = len(self.p) - 1
        t = max(0.0, min(1.0, s / self.S)) * n
        i = min(n - 1, int(t))
        t -= i
        a, b = self.p[i], self.p[i + 1]
        return tuple(u + (v - u) * t for u, v in zip(a[1:], b[1:]))

    def at_y(self, y):
        """(s, z, angle) where the line is y forward."""
        lo, hi = 0, len(self.p) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if self.p[m][1] < y:
                lo = m
            else:
                hi = m
        a, b = self.p[lo], self.p[hi]
        t = 0.0 if b[1] - a[1] < 1e-9 else max(0.0, min(1.0, (y - a[1]) / (b[1] - a[1])))
        return a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t

    @property
    def end(self):
        return self.p[-1]

    def steepest(self):
        return max(math.degrees(abs(q[3])) for q in self.p)

    def tightest(self):
        """Smallest radius where the line curves up (at the foot) and where it curves down (on the crest)."""
        up = max(self.kap(self.S * i / 400) for i in range(401))
        dn = -min(self.kap(self.S * i / 400) for i in range(401))
        return (1 / up if up > 1e-4 else float("inf")), (1 / dn if dn > 1e-4 else float("inf"))


def solve(fn, target, lo, hi):
    """x between lo and hi for which fn(x) = target; fn grows."""
    for _ in range(60):
        m = (lo + hi) / 2
        if fn(m) < target:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def s_curve(rise, r_foot, r_top, lead=0.0, tail=0.0, total=None, slope=None, ease=1.5):
    """Flat, bends up, straight, bends flat again. Either the whole length or the slope (degrees) is given."""
    def make(a, mid):
        return Line([(max(lead, 1e-3), 0.0), (r_foot * a, 1 / r_foot), (max(mid, 1e-3), 0.0), (r_top * a, -1 / r_top), (max(tail, 1e-3), 0.0)], ease)
    if slope is not None:
        a = math.radians(slope)
        mid = solve(lambda m: make(a, m).end[2], rise, 0.0, 200.0)
        return make(a, mid)

    def by(a):
        return make(a, total - lead - tail - (r_foot + r_top) * a)
    top = (total - lead - tail) / (r_foot + r_top)
    return by(solve(lambda a: by(a).end[2], rise, 0.02, min(top, 1.2)))


def kick(rise, slope, r_foot, lead=0.0, ease=1.5):
    """Flat, bends up, then straight to the lip."""
    a = math.radians(slope)

    def make(m):
        return Line([(max(lead, 1e-3), 0.0), (r_foot * a, 1 / r_foot), (max(m, 1e-3), 0.0)], ease)
    return make(solve(lambda m: make(m).end[2], rise, 0.0, 200.0))


# ---------------------------------------------------------------- the pieces

CARD = 0.2                      # thickness of cardboard, of a record in its sleeve, of the toy track: what one can roll over
TRACK_IN, TRACK_LIP, TRACK_W = 4.5, 0.8, 4.95           # half width between the lips, height of the lips, half width outside
DECK = 4.2                      # top of the record player

# all of these are the upper side of something CARD thick: they begin at that height and `rise` comes on top
SLEEVE = s_curve(DECK, 14.0, 12.0, 0.8, 1.2, total=mm(315))
FAN_Y = 2.4                     # edge of the fan's carton
FLAP = s_curve(FAN_Y - CARD, 9.0, 9.0, 0.3, 0.3, total=10.5)     # its flaps
MAT = s_curve(6.3, 16.0, 16.0, 1.0, 1.0, total=30.0)
PIZZA = Line([(21.0, 0.0), (12.0 * math.radians(25), 1 / 12.0), (25.1 - 12.0 * math.radians(25), 0.0)], 1.5)
RAMP7 = s_curve(7.0, 33.0, 33.0, 0.0, 0.0, total=None, slope=24.0, ease=3.0)
KICKER = kick(3.2, 26.0, 28.0, 1.0)
BINDER = kick(4.8, 17.0, 14.0, 0.4)
NOSE = Line([(2.8, 0.0), (9.0 * math.radians(20), 1 / 9.0), (4.2, 0.0)], 1.2)                        # snapped-off nose of the board
LEG = s_curve(6.0, 14.0, 14.0, 0.5, 0.5, slope=21.0)             # up the broken end of the table's leg
SPLINT = s_curve(1.6, 14.0, 14.0, 0.3, 0.3, slope=11.0)          # split end of a plank, relative to the plank
TONGUE = s_curve(0.3, 8.0, 8.0, 0.2, 0.2, slope=6.0, ease=0.4)   # parcel tape into the tube
LEAD = s_curve(0.2, 8.0, 8.0, 0.1, 0.1, slope=5.0, ease=0.3)     # end of the toy track
PAN = Line([(0.6, 0.0), (0.7, 1 / 6.5), (5.4, 0.0), (6.0 * math.radians(66), 1 / 6.0), (0.6, 0.0)], 0.8)


def tent(half=13.7, slope=28.0, foot=12.0, ridge=1.9):
    """The open book standing like a tent: up one cover, over the spine, down the other."""
    a = math.radians(slope)

    def make(m):
        return Line([(foot * a, 1 / foot), (m, 0.0), (2 * ridge * a, -1 / ridge), (m, 0.0), (foot * a, 1 / foot)], 1.0)
    return make(solve(lambda m: make(m).end[1], 2 * half, 0.5, 60.0))


def board():
    """The skateboard: broken end on the floor, straight up to the wheels, then its tail. Returns the line and the distance of the bolts."""
    a = math.radians(12.4)
    up = solve(lambda m: Line([(0.8, 0.0), (14.0 * a, 1 / 14.0), (m, 0.0)]).end[2], 6.0, 1.0, 90.0)
    k = math.radians(20.0)
    return Line([(0.8, 0.0), (14.0 * a, 1 / 14.0), (up + 1.4, 0.0), (9.0 * k, 1 / 9.0), (6.4, 0.0)], 1.5), 0.8 + 14.0 * a + up


def loop(R=10.0, lin=10.0, off=5.2, run=None, step=0.02):
    """Centre line of the track's loop, the way loop.py lays it: x, y, z, angle, sideways slope A (bank = A sin angle)."""
    S = 2 * math.pi * R + lin

    def kap(s):
        return min(1.0, smoother(s / lin), smoother((S - s) / lin)) / R
    n = int(S / step)
    h = S / n
    y = z = a = 0.0
    p, I = [(0.0, 0.0, 0.0)], [0.0]
    for i in range(n):
        q = i * h
        k1, k2, k4 = kap(q), kap(q + h / 2), kap(q + h)
        am, a1 = a + h / 4 * (k1 + k2), a + h / 6 * (k1 + 4 * k2 + k4)
        y += h / 6 * (math.cos(a) + 4 * math.cos(am) + math.cos(a1))
        z += h / 6 * (math.sin(a) + 4 * math.sin(am) + math.sin(a1))
        I.append(I[-1] + h * (2 - math.cos(a) - math.cos(a1)) / 2)
        a = a1
        p.append((y, z, a))
    A = 2 * off / I[-1]
    mid = p[-1][0] / 2
    return [(-off + A * i, q[0] - mid, q[1], q[2]) for i, q in zip(I, p)], A


def track_rise(rise, length, ease=3.0):
    """Way up of the toy track over an exact length on the ground, flat at both ends, bending as gently as it goes."""
    def make(k):
        half = solve(lambda q: Line([(q, k), (q, -k)], ease).end[2], rise, 0.5, 80.0)
        return Line([(half, k), (half, -k)], ease)
    k = solve(lambda k: -make(k).end[1], -length, 0.001, 0.2)
    return make(k)


if __name__ == "__main__":
    for name, ln in dict(sleeve=SLEEVE, flap=FLAP, tent=tent(), binder=BINDER, nose=NOSE, mat=MAT, pizza=PIZZA, track_ramp=track_rise(7.0, 32.0), track_ramp_low=track_rise(3.5, 24.0),
                         kicker=KICKER, pan=PAN, leg=LEG, splint=SPLINT, tongue=TONGUE, lead=LEAD, board=board()[0]).items():
        s, y, z, a = ln.end
        r, t = ln.tightest()
        print("%-15s along %5.1f  on the ground %5.1f  up %5.2f  leaves at %5.1f deg  steepest %4.1f  foot R %5.1f  crest R %5.1f" % (
            name, s, y, z, math.degrees(a), ln.steepest(), r, t))
    p, A = loop()
    print("loop: first bend at y %.2f, last at %.2f, top %.2f, y from %.2f to %.2f, sideways slope %.3f" % (
        p[0][1], p[-1][1], max(q[2] for q in p), min(q[1] for q in p), max(q[1] for q in p), A))
