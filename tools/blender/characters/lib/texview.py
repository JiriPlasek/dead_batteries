"""Quick look at a painted crowd character without Blender: rasteriser with the three maps, one warm lamp, one cold rim light
and a bit of sky. Not a judge of light, but of drawing, seams and forms."""
import json

from .common import OUT_CROWD, norm, np
from . import soft
from .atlas import image, sample

from PIL import Image


class Model:
    def __init__(self, cid, d, folder=OUT_CROWD):
        A = d["atlas"]
        self.d, self.A, t = d, A, A.tris()
        self.uv, self.vi = A.uv[t], A.lv[t]
        self.no, self.ta = d["no"][t], d["ta"][t]
        js = json.load(open(folder / (cid + ".json")))
        mt = list(js["materials"].values())[0]
        self.diff, self.nor, self.arm = (image(str(folder / mt[k]), k == "diff", None) for k in ("diff", "nor", "arm"))


def shot(M, eye, at, fov=24, size=(480, 600), ss=2, V=None, Mv=None, exposure=1.15, night=False, bg=(0.10, 0.11, 0.125)):
    """V: posed vertices, Mv: (n,3,3) rotation per vertex for the normals."""
    W, H = size[0] * ss, size[1] * ss
    eye, at = np.asarray(eye, float), np.asarray(at, float)
    f = norm(at - eye)
    r = norm(np.cross(f, [0, 0, 1.0]))
    u = np.cross(r, f)
    V = M.A.co if V is None else V
    co = V[M.vi].reshape(-1, 3)
    no, ta = M.no.reshape(-1, 3), M.ta.reshape(-1, 4)
    if Mv is not None:
        R = Mv[M.vi].reshape(-1, 3, 3)
        no, ta = np.einsum("nij,nj->ni", R, no), np.concatenate([np.einsum("nij,nj->ni", R, ta[:, :3]), ta[:, 3:]], 1)
    q = co - eye
    Z = q @ f
    k = 0.5 * H / np.tan(np.radians(fov) / 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        S = np.stack([W / 2 + k * (q @ r) / Z, H / 2 - k * (q @ u) / Z], -1)
    tri = np.arange(len(co)).reshape(-1, 3).astype(np.int64)
    zb, tid, bar = np.zeros((H, W)), np.full((H, W), -1, np.int64), np.zeros((H, W, 3))
    soft._draw(S, Z, tri, np.arange(len(tri)), W, H, zb, tid, bar)
    m = tid >= 0
    img = np.ones((H, W, 3)) * np.asarray(bg)
    i, b = tid[m], bar[m]
    pick = lambda a: np.einsum("nkc,nk->nc", a.reshape(-1, 3, a.shape[-1])[i], b)
    p, n, tg = pick(co), norm(pick(no)), pick(ta)
    uv = np.einsum("nkc,nk->nc", M.uv[i], b)
    alb, nm, arm = sample(M.diff, uv)[:, :3], sample(M.nor, uv)[:, :3] * 2 - 1, sample(M.arm, uv)[:, :3]
    t3 = norm(tg[:, :3] - np.sum(tg[:, :3] * n, -1, keepdims=True) * n)
    bt = np.cross(n, t3) * np.where(tg[:, 3:4] < 0, -1, 1)
    v = norm(eye - p)
    back = np.sum(np.cross(co[tri[i, 1]] - co[tri[i, 0]], co[tri[i, 2]] - co[tri[i, 0]]) * v, -1) < 0
    N = norm(t3 * nm[:, :1] + bt * nm[:, 1:2] + n * np.maximum(nm[:, 2:3], 0.05))
    N = np.where(back[:, None], -N, N)
    ao, ro, me = arm[:, 0:1], np.clip(arm[:, 1:2], 0.05, 1), arm[:, 2:3]
    F0 = 0.04 * (1 - me) + alb * me
    out = np.zeros_like(alb)
    warm, cold = ((3.0, 2.75, 2.35), (0.85, 1.05, 1.45)) if not night else ((0.75, 0.90, 1.25), (1.6, 1.15, 0.65))
    for L, I in ((norm(-0.55 * r + 0.75 * u - 0.60 * f), warm), (norm(0.85 * r + 0.30 * u + 0.45 * f), cold)):
        nl, h = np.clip(N @ L, 0, 1)[:, None], norm(L + v)
        nh, nv, vh = np.clip(np.sum(N * h, -1), 0, 1)[:, None], np.clip(np.sum(N * v, -1), 0.02, 1)[:, None], np.clip(np.sum(v * h, -1), 0, 1)[:, None]
        a2 = ro ** 4
        D = a2 / (np.pi * (nh * nh * (a2 - 1) + 1) ** 2)
        kk = (ro + 1) ** 2 / 8
        G = 1 / ((nl * (1 - kk) + kk) * (nv * (1 - kk) + kk) * 4)
        F = F0 + (1 - F0) * (1 - vh) ** 5
        out += (alb * (1 - me) / np.pi + D * G * F) * nl * np.asarray(I) * (0.55 + 0.45 * ao)
    sky = (0.5 + 0.5 * N[:, 2:3]) * np.array([0.40, 0.45, 0.52]) + (0.5 - 0.5 * N[:, 2:3]) * np.array([0.16, 0.13, 0.10])
    rf = 2 * np.sum(N * v, -1, keepdims=True) * N - v
    env = np.clip(0.30 + 0.55 * rf[:, 2:3], 0.04, 1) * np.array([0.42, 0.46, 0.52])
    fr = F0 + (np.maximum(1 - ro, F0) - F0) * (1 - np.clip(np.sum(N * v, -1), 0, 1)[:, None]) ** 5
    out += (alb * (1 - me) * sky * (0.35 if night else 0.75) + fr * env * (1 - 0.6 * ro) * (0.4 if night else 1)) * ao
    x = out * exposure
    x = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    img[m] = np.clip(x, 0, 1) ** (1 / 2.2)
    img = img.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
    return Image.fromarray((img * 255).astype(np.uint8))


def turn(M, name, angle, at, dist, z, fov, **kw):
    a = np.radians(angle)
    return shot(M, (at[0] + np.sin(a) * dist, at[1] + np.cos(a) * dist, z), at, fov, **kw)


def posed(M, clip, f, sk, own=None):
    """Vertices and normal rotations of frame f. Parts on an extra bone follow the bone's parent, or turn by own[bone][f]."""
    from . import anim, skel
    from .common import mat_from_q
    A, d = M.A, M.d
    W = A.W.copy()
    par = {b[0]: b[1] for b in d["extra"].get("bones", ())}
    t = A.lv[A.tris()]
    for pn, bn in d["extra"].get("rigid", {}).items():
        v = np.unique(t[A.pid == d["names"].index(pn)])
        W[v] = 0
        W[v, anim.I[par[bn]]] = 1
    for k in d["extra"].get("locked", ()):  # fingers that do not move against the hand
        s, w = k[:-len("Fingers")] if k.endswith("Fingers") else k[:-len("Thumb")], ("Index", "Middle", "Ring", "Little") if k.endswith("Fingers") else ("Thumb",)
        j = [i for i, n in enumerate(anim.N) if n.startswith(tuple(s + x for x in w))]
        W[:, anim.I[s + "Hand"]] += W[:, j].sum(1)
        W[:, j] = 0
    Q, P = clip.trim(f, f + 1).world(sk)
    R = mat_from_q(Q[0]) @ np.swapaxes(anim.CR, 1, 2)
    J = np.stack([np.asarray(d["J"][n], float) for n in anim.N])
    u = np.nonzero(W.any(0))[0]
    V, Mv = np.zeros_like(A.co), np.zeros((len(A.co), 3, 3))
    for b in u:
        w = W[:, b]
        k = w > 0
        V[k] += w[k, None] * ((A.co[k] - J[b]) @ R[b].T + P[0, b])
        Mv[k] += w[k, None, None] * R[b]
    from .crowd import soft
    so, add = soft(d), []
    for b in d["extra"].get("bones", ()):
        if own and b[0] in own:
            k = anim.I[b[1]]
            o, Rb = np.asarray(b[2], float), own[b[0]][f] @ np.asarray(b[3], float).T
            at = P[0, k] + R[k] @ (o - J[k])
            for pn, bn in d["extra"]["rigid"].items():
                if bn == b[0]:
                    v = np.unique(t[A.pid == d["names"].index(pn)])
                    V[v], Mv[v] = at + (A.co[v] - o) @ Rb.T, Rb
            if b[0] in so:
                add.append((so[b[0]], at + (A.co - o) @ Rb.T, Rb))
    if add:
        k = 1 - sum(a[0] for a in add)
        V = V * k[:, None] + sum(w[:, None] * x for w, x, _ in add)
        Mv = Mv * k[:, None, None] + sum(w[:, None, None] * r for w, _, r in add)
    return V, Mv
