"""The coyote: what its sculpt, geometry, paint and clips have in common. Pure numpy. X = its right, Y = front, Z = up; 1.25 m at the
withers (twice life size). The mouth is modelled open by GAPE degrees; at the back of it a chewed radio aerial is stuck."""
from lib.common import np, norm, smoothstep

V = lambda *a: np.array(a, float)
# ---------------------------------------------------------------- head: its own axes (x right, f to the nose, u up)
O = V(0, .868, 1.176)
TILT = 17.0
a_ = np.radians(TILT)
X, F, U = V(1, 0, 0), V(0, np.cos(a_), -np.sin(a_)), V(0, np.sin(a_), np.cos(a_))
HF = np.stack([X, F, U], -1)
H = lambda x, f, u: O + x * X + f * F + u * U
GAPE = 23.0
HINGE = H(0, .072, -.040)
g_ = np.radians(TILT + 3 + GAPE)
JF, JU = V(0, np.cos(g_), -np.sin(g_)), V(0, np.sin(g_), np.cos(g_))        # along the lower jaw, and up from it
JW = np.stack([X, JF, JU], -1)
JP = lambda x, f, u: HINGE + x * X + f * JF + u * JU
EYE, EYE_R = (.0490, .182, .036), .0205
EAR = {m: (H(.056 * m, .012, .070), norm(V(.42 * m, -.16, 1.0)), norm(V(.46 * m, .88, .05))) for m in (-1, 1)}      # base, up, which way it is open
EAR_L, EAR_W = .178, .056


def ear_width(a):
    return EAR_W * np.interp(a, [-.2, 0, .15, .35, .55, .75, .90, 1.0], [.80, .90, .98, 1.0, .84, .55, .27, .06])


def bones():
    A = V
    b = [("Hips", None, A(0, -.40, 1.045), A(0, -.62, 1.010), .115), ("Spine", "Hips", A(0, -.28, 1.050), A(0, .02, 1.040), .115), ("Chest", "Spine", A(0, .05, 1.030), A(0, .42, .985), .150),
         ("Neck", "Chest", A(0, .455, 1.045), A(0, .655, 1.110), .110), ("Neck1", "Neck", A(0, .655, 1.110), A(0, .840, 1.165), .095), ("Head", "Neck1", O, H(0, .42, 0), .072),
         ("HeadJaw", "Head", HINGE, JP(0, .30, 0), .026), ("HeadTongue", "HeadJaw", JP(0, .165, .004), JP(0, .300, .006), .012)]
    b += [("RightHeadEar", "Head", EAR[1][0], EAR[1][0] + EAR[1][1] * EAR_L * .9, .030)]
    b += [("Tail1", "Hips", A(0, -.665, 1.035), A(0, -.785, .870), .045), ("Tail2", "Tail1", A(0, -.785, .870), A(0, -.865, .655), .045), ("Tail3", "Tail2", A(0, -.865, .655), A(0, -.915, .400), .045)]
    b += [("RightShoulder", "Chest", A(.062, .345, 1.195), A(.112, .530, .905), .062), ("RightUpperArm", "RightShoulder", A(.112, .530, .905), A(.127, .365, .665), .052), ("RightLowerArm", "RightUpperArm", A(.127, .365, .665), A(.115, .400, .290), .030),
          ("RightHand", "RightLowerArm", A(.115, .400, .290), A(.118, .440, .062), .024), ("RightFingers", "RightHand", A(.118, .440, .062), A(.120, .545, .022), .024)]
    b += [("RightUpperLeg", "Hips", A(.090, -.490, 1.005), A(.132, -.330, .685), .080), ("RightLowerLeg", "RightUpperLeg", A(.132, -.330, .685), A(.110, -.615, .350), .036), ("RightFoot", "RightLowerLeg", A(.110, -.615, .350), A(.110, -.572, .062), .022),
          ("RightToes", "RightFoot", A(.110, -.572, .062), A(.112, -.467, .022), .024)]
    return b


def rig():
    from lib import beast
    out = []
    for x in bones():
        out += beast.both([x]) if x[0].startswith("Right") else [x]
    done, todo = [], out
    while todo:
        ok = {b[0] for b in done} | {None}
        done += [b for b in todo if b[1] in ok]
        todo = [b for b in todo if b[1] not in ok]
    return beast.Rig(done)


# four toes of a paw, from the ball of the foot: across, forward, half thickness
TOES = ((-.0370, .050, .0185), (-.0135, .080, .0200), (.0135, .082, .0200), (.0370, .052, .0185))
CLAW = .036

# ---------------------------------------------------------------- teeth. Upper ones in the head's axes, lower ones in the jaw's: x, f, u of the root, length, half width, lean forward, bow
UP = [(.0055, .3985, -.030, .013, .0036, .10, 0), (.0145, .3930, -.030, .014, .0040, .05, 0), (.0225, .3790, -.028, .046, .0085, .22, .011),
      (.0265, .3420, -.030, .014, .0060, 0, 0), (.0290, .3130, -.030, .017, .0075, 0, 0), (.0325, .2790, -.030, .020, .0090, 0, 0), (.0365, .2400, -.030, .026, .0120, 0, 0)]
LOW = [(.0050, .3180, .006, .012, .0034, .12, 0), (.0120, .3130, .006, .012, .0036, .08, 0), (.0195, .3000, .006, .042, .0080, .26, .010),
       (.0230, .2640, .004, .013, .0055, 0, 0), (.0255, .2360, .004, .016, .0068, 0, 0), (.0290, .2040, .004, .018, .0080, 0, 0), (.0325, .1690, .004, .023, .0110, 0, 0)]
# the aerial: across the back teeth, out on its left, bent where it was bitten
AERIAL = np.array([H(.062, .262, -.060), H(.020, .256, -.0575), H(-.030, .250, -.0565), H(-.080, .247, -.052), H(-.128, .262, -.044), H(-.170, .240, -.012), H(-.205, .228, .040), H(-.232, .238, .092)])


def coat_places(rng):
    """Tufts of hair that stand off: (a point near the skin, direction, length, half width, kind)."""
    n = lambda a, b=0.0: float(rng.normal(b, a))
    out = []
    top = lambda y: float(np.interp(y, [-.66, -.42, -.2, .0, .2, .36, .50, .62, .74, .80], [1.06, 1.165, 1.17, 1.165, 1.18, 1.215, 1.195, 1.200, 1.225, 1.245]))
    for i in range(52):             # mane: from between the ears to behind the shoulders
        t = i / 51
        y = .785 - .90 * t ** 1.05 + n(.008)
        x = (-1) ** i * abs(n(.014, .014)) * (1 + .9 * t)
        k = np.exp(-((y - .42) / .26) ** 2)
        out.append(((x, y, top(y)), (x * 2.2 + n(.08), -1, .16 + .42 * k + n(.07)), (.066 + .050 * k) * rng.uniform(.75, 1.25), .027 + .007 * k, "back"))
    for m in (-1, 1):
        for i in range(6):          # ruff at the sides of the neck
            a = np.radians(38 + 19 * i + n(5))
            y = .655 - .012 * i + .03 * (i % 2)
            out.append(((m * .10 * np.sin(a), y, 1.14 + .10 * np.cos(a)), (m * .30 * np.sin(a), -1, .20 * np.cos(a) - .42), rng.uniform(.075, .11), .027, "neck"))
        for i in range(4):          # behind the cheek
            out.append((H(.082 * m, .055 + .006 * i, .030 - .030 * i), (m * .26, -1, -.10 - .22 * i), rng.uniform(.055, .075), .022, "cheek"))
        for i in range(3):          # chest between the front legs
            out.append(((m * (.020 + .028 * (i % 2)), .555 - .055 * i, .84 - .050 * i), (m * .12, .15 - .4 * i, -1), rng.uniform(.06, .085), .019, "neck"))
    tail = np.array([(0, -.665, 1.035), (0, -.785, .870), (0, -.865, .655), (0, -.915, .400)])
    for i in range(24):             # what is left of a brush: nearly nothing at the root, all of it at the end
        t = .36 + .64 * (i / 23) ** .85
        s = t * 3
        k = min(int(s), 2)
        q = tail[k] + (tail[k + 1] - tail[k]) * (s - k)
        d = norm(tail[k + 1] - tail[k])
        a = i * 2.4 + n(.2)
        o = np.cos(a) * V(1, 0, 0) + np.sin(a) * np.cross(d, V(1, 0, 0))
        out.append((q + o * .035, d + o * rng.uniform(.28, .52), rng.uniform(.095, .145), .024, "tail"))
    return [(np.array(q, float), np.array(d_, float), L, r, k) for q, d_, L, r, k in out]
