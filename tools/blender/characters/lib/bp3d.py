"""Real bones: BodyParts3D 4.0, (c) The Database Center for Life Science, CC Attribution 4.0 International.
https://dbarchive.biosciencedbc.jp/en/bodyparts3d/ - only read as data, straight out of the archives in .cache/dl/bodyparts3d.
Everything comes back in build space: metres, X = character's right, Y = front, Z = up, soles at z = 0."""
import functools
import zipfile

from .common import DL, np, norm
from .part import Part

DIR = DL / "bodyparts3d"
FLOOR = -0.0705  # soles of his feet in the original

L = dict(
    skull="FJ3200 FJ3274 FJ3380 FJ3309 FJ3281 FJ3386 FJ3394 FJ3199 FJ3269 FJ3375 FJ3287 FJ3392 FJ3272 FJ3378 FJ3265 FJ3371 FJ3273 FJ3379 FJ3395 FJ3263 FJ3369",
    mandible="FJ3289", hyoid="FJ2772",
    sternum="FJ3290 FJ3178 FJ3153",
    ribs_l="FJ3228 FJ3229 FJ3230 FJ3231 FJ3232 FJ3233 FJ3234 FJ3235 FJ3236 FJ3225 FJ3226 FJ3227",
    ribs_r="FJ3334 FJ3336 FJ3338 FJ3340 FJ3342 FJ3344 FJ3346 FJ3347 FJ3348 FJ3330 FJ3331 FJ3332",
    cart_l="FJ3239 FJ3242 FJ3245 FJ3248 FJ3251 FJ3254 FJ3255", cart_r="FJ3333 FJ3335 FJ3337 FJ3339 FJ3341 FJ3343 FJ3345",
    # atlas, axis, C3-C7, T1-T12, L1-L5
    vertebrae="FJ3176 FJ3177 FJ3161 FJ3164 FJ3167 FJ3170 FJ3172 FJ3158 FJ3160 FJ3163 FJ3166 FJ3169 FJ3171 FJ3173 FJ3174 FJ3175 FJ3154 FJ3155 FJ3156 FJ3157 FJ3159 FJ3162 FJ3165 FJ3168",
    # below the axis ... below L5
    discs="FJ3202 FJ3213 FJ3218 FJ3219 FJ3220 FJ3221 FJ3222 FJ3223 FJ3224 FJ3203 FJ3204 FJ3205 FJ3206 FJ3207 FJ3208 FJ3209 FJ3210 FJ3211 FJ3212 FJ3214 FJ3215 FJ3216 FJ3217",
    hip_l="FJ3288", hip_r="FJ3152", sacrum="FJ3393",
    clavicle="FJ3237", scapula="FJ3279", humerus="FJ3262", radius="FJ3277", ulna="FJ3286",
    # scaphoid, lunate, triquetral, pisiform, trapezium, trapezoid, capitate, hamate
    carpals="FJ3278 FJ3268 FJ3285 FJ3276 FJ3283 FJ3284 FJ3257 FJ3261",
    # thumb, index, middle, ring, little
    metacarpals="FJ3240 FJ3243 FJ3246 FJ3249 FJ3252",
    prox="FJ3318 FJ3313 FJ3316 FJ3317 FJ3314", mid=". FJ3296 FJ3299 FJ3291 FJ3297", dist="FJ3188 FJ3183 FJ3186 FJ3187 FJ3184",
    femur="FJ3259", tibia="FJ3282", fibula="FJ3260", patella="FJ3275",
    # talus, calcaneus, navicular, cuneiforms, cuboid
    tarsals="FJ3280 FJ3256 FJ3307 FJ3271 FJ3264 FJ3267 FJ3258",
    metatarsals="FJ3241 FJ3244 FJ3247 FJ3250 FJ3253",
    toe1="FJ3329 FJ3328 FJ3311 FJ3312 FJ3315", toe2=". FJ3293 FJ3294 FJ3295 FJ3298", toe3="FJ3182 FJ3179 FJ3180 FJ3181 FJ3185")
L = {k: v.split() for k, v in L.items()}


@functools.lru_cache(None)
def _zip(name):
    z = zipfile.ZipFile(DIR / name)
    return z, {n.rsplit("/", 1)[-1].split(".")[0]: n for n in z.namelist() if n.endswith(".obj")}


def _read(fid, arc="partof_BP3D_4.0_obj_99.zip"):
    z, names = _zip(arc)
    V, F = [], []
    for l in z.read(names[fid]).decode("utf-8", "replace").splitlines():
        if l.startswith("v "):
            V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith("f "):
            f = [int(x.split("/")[0]) - 1 for x in l.split()[1:]]
            F += [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]
    V, F = np.array(V) * 0.001, np.array(F, int)
    return V * [-1, -1, 1] - [0, 0, FLOOR], F  # turned to face +Y; a turn keeps left and right


def weld(V, F, eps=1e-5):
    _, i, inv = np.unique(np.round(V / eps).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    F = inv.ravel()[F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])
    F = F[ok]
    _, k = np.unique(np.sort(F, 1), axis=0, return_index=True)
    F = F[np.sort(k)]
    V = V[i]
    u, j = np.unique(F, return_inverse=True)
    return V[u], j.reshape(-1, 3)


def shells(V, F):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(V)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]])
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False)[1]


def volume(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)


def part(fids, name="bone", arc="partof_BP3D_4.0_obj_99.zip", least=0.0):
    """One Part out of one or more element files; extra 'el' holds the index of the element."""
    fids = [fids] if isinstance(fids, str) else [f for f in fids if f != "."]
    Vs, Fs, el, n = [], [], [], 0
    for k, f in enumerate(fids):
        V, F = weld(*_read(f, arc))
        c = shells(V, F)
        keep = np.zeros(c.max() + 1, bool)
        ext = np.array([np.ptp(V[c == q], axis=0).max() for q in range(c.max() + 1)])
        keep[ext >= max(least, 0.12 * ext.max())] = True
        F = F[keep[c[F[:, 0]]]]
        if volume(V, F) < 0:
            F = F[:, ::-1]
        u, j = np.unique(F, return_inverse=True)
        V, F = V[u], j.reshape(-1, 3)
        Vs.append(V)
        Fs.append(F + n)
        el.append(np.full(len(V), float(k)))
        n += len(V)
    V, F = np.concatenate(Vs), np.concatenate(Fs)
    return Part(name, V, np.full(len(F), 3), F.ravel(), None, np.zeros((len(V), 1)), extra={"el": np.concatenate(el)})


def bone(key, name=None, side="Left", k=None, **kw):
    """A named bone of the left side; the right one is its mirror image, so both sides share every number."""
    p = part(L[key] if k is None else L[key][k], name or key, **kw)
    if side == "Right":
        mirror(p)
    return p


def mirror(p):
    p.co = p.co * [-1, 1, 1]
    nxt = p.lv.reshape(-1, 3)[:, ::-1]
    p.lv = nxt.ravel().copy()
    return p


def teeth(upper=True):
    """The crowns and roots as one Part, sorted by element."""
    z, names = _zip("teeth.zip")
    P = part(sorted(names), "teeth", "teeth.zip")
    return P


# ---------------------------------------------------------------- landmarks
def sphere(P, keep=0.8, rounds=6):
    """Sphere through the points; the worst ones are left out."""
    m = np.ones(len(P), bool)
    for _ in range(rounds):
        A = np.concatenate([2 * P[m], np.ones((m.sum(), 1))], 1)
        x = np.linalg.lstsq(A, (P[m] ** 2).sum(1), rcond=None)[0]
        c, r = x[:3], np.sqrt(max(x[3] + x[:3] @ x[:3], 0))
        e = np.abs(np.linalg.norm(P - c, axis=1) - r)
        m = e <= np.quantile(e, keep)
    return c, r


@functools.lru_cache(None)
def marks():
    """Joint centres and axes of the left side and the middle, measured on the bones."""
    M = {}
    g = lambda k, i=None: part(L[k] if i is None else L[k][i]).co
    # hip: centre of the femoral head; knee: middle of the condyles; hinge: medial direction, straight across the condyles
    f = g("femur")
    M["hip"], M["hip_r"] = sphere(f[(f[:, 2] > f[:, 2].max() - 0.050) & (f[:, 0] > f[:, 0].max() - 0.044)], 0.85)
    k = f[f[:, 2] < f[:, 2].min() + 0.030]
    a, b = k[k[:, 0] < np.median(k[:, 0])], k[k[:, 0] >= np.median(k[:, 0])]
    pa, pb = a[a[:, 1] < a[:, 1].min() + 0.012].mean(0), b[b[:, 1] < b[:, 1].min() + 0.012].mean(0)  # backs of the condyles
    M["knee"] = np.array([0.5 * (k[:, 0].min() + k[:, 0].max()), 0.5 * (pa[1] + pb[1]) + 0.020, f[:, 2].min() + 0.021])
    M["knee_axis"] = norm((pb - pa) * [1, 1, 0])  # towards the middle
    t, fi, ta = g("tibia"), g("fibula"), g("tarsals", 0)
    top = ta[ta[:, 2] > ta[:, 2].max() - 0.012]
    M["ankle"] = np.array([top[:, 0].mean(), top[:, 1].mean(), ta[:, 2].max() - 0.012])
    M["ball"] = np.mean([0.5 * (g("metatarsals", i)[np.argsort(-g("metatarsals", i)[:, 1])[:12]].mean(0) + g("toe1", i)[np.argsort(g("toe1", i)[:, 1])[:12]].mean(0)) for i in (1, 2)], 0)
    M["toetip"] = np.mean([g("toe3", i)[np.argmax(g("toe3", i)[:, 1])] for i in (1, 2)], 0)
    M["heel"] = g("tarsals", 1)[np.argmin(g("tarsals", 1)[:, 1])]
    # shoulder: centre of the humeral head; elbow: middle of the trochlea and capitulum
    h = g("humerus")
    M["shoulder"], M["shoulder_r"] = sphere(h[(h[:, 2] > h[:, 2].max() - 0.036) & (h[:, 0] > h[:, 0].max() - 0.034)], 0.85)
    e = h[h[:, 2] < h[:, 2].min() + 0.045]
    lat, med = e[np.argsort(e[:, 0])[:8]].mean(0), e[np.argsort(-e[:, 0])[:8]].mean(0)
    low = h[h[:, 2] < h[:, 2].min() + 0.016]
    M["elbow"] = np.array([low[:, 0].mean(), low[:, 1].mean(), h[:, 2].min() + 0.010])
    M["elbow_axis"] = norm(med - lat)
    r, u = g("radius"), g("ulna")
    M["radial_head"] = r[r[:, 2] > r[:, 2].max() - 0.006].mean(0)
    rl, ul = r[r[:, 2] < r[:, 2].min() + 0.012], u[u[:, 2] < u[:, 2].min() + 0.010]
    M["ulna_head"] = ul.mean(0)
    M["radius_end"] = rl.mean(0)
    ca = np.concatenate([g("carpals", i) for i in (0, 1, 2)])
    M["wrist"] = np.array([*np.concatenate([rl, ul]).mean(0)[:2], 0.5 * (min(r[:, 2].min(), u[:, 2].min()) + ca[:, 2].max()) - 0.002])
    end = lambda P, d, n=14: P[np.argsort(-(P @ d))[:n]].mean(0)
    # knuckles: half way between the ends of the neighbours
    for i, n in enumerate(("Thumb", "Index", "Middle", "Ring", "Little")):
        c = [g("metacarpals", i), g("prox", i)] + ([g("mid", i)] if i else []) + [g("dist", i)]
        ax = [norm(q[np.argmin(q[:, 2])] - q[np.argmax(q[:, 2])]) for q in c]
        J = [end(c[0], -ax[0])]
        for a_, b_, da, db in zip(c[:-1], c[1:], ax[:-1], ax[1:]):
            J.append(0.5 * (end(a_, da) + end(b_, -db)))
        J.append(end(c[-1], ax[-1], 6))
        M[n] = np.array(J)  # base of the metacarpal, knuckles, tip
    # trunk
    v = [g("vertebrae", i) for i in range(24)]
    d = [g("discs", i) for i in range(23)]
    M["discs"] = np.array([q.mean(0) for q in d])  # C2/C3 ... L5/S1
    M["atlas"] = v[0][v[0][:, 2] > np.quantile(v[0][:, 2], 0.6)].mean(0)
    M["spinous"] = np.array([q[np.argmin(q[:, 1])] for q in v])
    cl = g("clavicle")
    M["sc"], M["ac"] = cl[np.argsort(-cl[:, 0])[:14]].mean(0), cl[np.argsort(cl[:, 0])[:14]].mean(0)
    return M
