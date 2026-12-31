"""Keeps hands and forearms out of the player's own head, trunk and legs: one library for people of very different build, so
every clip is tried on all of them and the arms give way until it is clean on each. The surface of a person is cut up by bones
(those pieces hardly change their shape), hands and forearms are samples of the real skinned mesh."""
import pickle

from .common import WORK, np, norm, q_between, q_exp, q_inv, q_mul, q_rot, q_slerp, mat_from_q
from . import anim, crowd
from .anim import CJ, CR, I, N, NB, ik_limb

IDS = ("ron", "denise", "father_mike", "kev", "svetlana", "terry", "marcus", "pat", "dale")
SIDES = ("Left", "Right")
FINGERS = ("Hand", "Thumb", "Index", "Middle", "Ring", "Little")
PIECES = {"Head": ("Head", "Jaw"), "Neck": ("Neck",), "UpperChest": ("UpperChest", "LeftShoulder", "RightShoulder"), "Chest": ("Chest",), "Spine": ("Spine",), "Hips": ("Hips",),
          "LeftUpperLeg": ("LeftUpperLeg",), "RightUpperLeg": ("RightUpperLeg",), "LeftLowerLeg": ("LeftLowerLeg",), "RightLowerLeg": ("RightLowerLeg",)}


def _pick(P, n, seed=0):
    """Evenly spread choice of n points."""
    if len(P) <= n:
        return np.arange(len(P))
    k = [int(np.argmax(P[:, 1]))]
    d = np.linalg.norm(P - P[k[0]], axis=1)
    for _ in range(n - 1):
        k.append(int(d.argmax()))
        d = np.minimum(d, np.linalg.norm(P - P[k[-1]], axis=1))
    return np.array(k)


class Person:
    def __init__(self, cid, n_hand=80, n_arm=44):
        d = pickle.load(open(WORK / ("hero_%s.pkl" % cid), "rb"))
        self.id, J = cid, {k: np.asarray(v, float) for k, v in d["J"].items()}
        self.J = np.stack([J[n] for n in N])
        self.sk = anim.Skeleton({n: J[n] for n in N})
        self.K = J["Hips"][2] / CJ[I["Hips"]][2]
        rng = np.random.default_rng(1)

        def sample(A, area):
            t = A.lv[A.tris()]
            if "inner" in A.extra:
                t = t[(A.extra["inner"][t] < 0.5).all(1)]
            nv = A.vnormals()
            a = 0.5 * np.linalg.norm(np.cross(A.co[t[:, 1]] - A.co[t[:, 0]], A.co[t[:, 2]] - A.co[t[:, 0]]), axis=1)
            k = rng.choice(len(t), int(a.sum() / area), p=a / a.sum())
            b = rng.dirichlet((1, 1, 1), len(k))
            mix = lambda X: np.einsum("nk,nkc->nc", b, X[t[k]])
            return mix(A.co), norm(mix(nv)), mix(A.W)
        from scipy.spatial import cKDTree
        G = [g["atlas"] for m, g in d["groups"].items() if m == "skin" or m.startswith("cloth")]
        co, W = np.concatenate([A.co for A in G]), np.concatenate([A.W for A in G])
        S, SN, SW = sample(d["body"], 3.0e-5)  # the naked body is closed; where clothes lie over it, it swells up to them
        ct = cKDTree(np.concatenate([sample(g["atlas"], 1.5e-5)[0] for m, g in d["groups"].items() if m.startswith("cloth")]))
        off = np.zeros(len(S))
        for h in np.arange(0.0, 0.0501, 0.005):
            off = np.where(ct.query(S + SN * h)[0] < 0.0065, h, off)
        off[SW[:, I["Head"]] + SW[:, I["Jaw"]] > 0.5] = 0  # no hats: a hand on the face goes below them
        S = S + SN * off[:, None]
        self.swell = off
        self.piece = {}
        own = np.stack([SW[:, [I[b] for b in bs]].sum(1) for bs in PIECES.values()], 1)
        arms = SW[:, [i for n, i in I.items() if any(k in n for k in ("Arm",) + FINGERS)]].sum(1)
        top = own.argmax(1)
        for q, b in enumerate(PIECES):
            m = (top == q) & (own[:, q] > 0.30) & (arms < 0.35)
            i = I[b]
            self.piece[b] = ((S[m] - self.J[i]) @ CR[i], SN[m] @ CR[i])  # in the bone's own axes
        self.part = {}
        jt, wt = crowd.limit_weights(W)
        for s in SIDES:
            h = np.nonzero(W[:, [i for n, i in I.items() if n.startswith(s) and any(k in n for k in FINGERS)]].sum(1) > 0.7)[0]
            f = np.nonzero(W[:, I[s + "LowerArm"]] > 0.7)[0]
            for nm, idx, n in (("hand", h, n_hand), ("arm", f, n_arm)):
                k = idx[_pick(co[idx], n)]
                loc = np.einsum("nkji,nkj->nki", CR[jt[k]], co[k][:, None] - self.J[jt[k]])
                e, w = self.J[I[s + "LowerArm"]], self.J[I[s + "Hand"]]
                self.part[s, nm] = (loc, jt[k], wt[k], np.clip((co[k] - e) @ (w - e) / np.dot(w - e, w - e), 0, 1))
        self.trees()

    def trees(self):
        from scipy.spatial import cKDTree
        self.tree = {b: cKDTree(p) for b, (p, n) in self.piece.items()}
        self.ball = {b: (p.mean(0), np.linalg.norm(p - p.mean(0), axis=1).max()) for b, (p, n) in self.piece.items()}

    def world(self, q, p):
        Q, P = self.sk.fk(q, p * self.K)
        return mat_from_q(Q.reshape(-1, 4)).reshape(len(q), NB, 3, 3), P

    def points(self, R, P, s, nm):
        loc, j, w, u = self.part[s, nm]
        return np.einsum("nk,fnkij,nkj->fni", w, R[:, j], loc) + np.einsum("nk,fnki->fni", w, P[:, j])

    def inside(self, X, R, P, skip=(), margin=0.0, bound=0.10):
        """X (f, n, 3) world. How deep each point is below the surface (minus the distance if it is outside), the way out and
        the piece. The nearest samples of all the pieces together decide, so the open ends of the pieces do no harm."""
        f, n, _ = X.shape
        D, W, S, H = np.full((f, n, 5), np.inf), np.zeros((f, n, 5, 3)), np.zeros((f, n, 5)), np.full((f, n), -1)
        for q, b in enumerate(PIECES):
            if b in skip:
                continue
            i = I[b]
            L = np.einsum("fji,fnj->fni", R[:, i], X - P[:, None, i])
            c, r = self.ball[b]
            m = np.linalg.norm(L - c, axis=-1) < r + 0.05
            if not m.any():
                continue
            d, k = self.tree[b].query(L[m], 5, distance_upper_bound=bound)
            ok = np.isfinite(d[:, 0])
            if not ok.any():
                continue
            pp, nn = self.piece[b]
            d, k = d[ok], np.minimum(k[ok], len(pp) - 1)
            v = L[m][ok]
            a = np.stack(np.nonzero(m), 1)[ok]
            sd = np.einsum("nki,nki->nk", v[:, None] - pp[k], nn[k])
            nw = np.einsum("nij,nkj->nki", R[a[:, 0], i], nn[k])
            x, y = a[:, 0], a[:, 1]
            H[x, y] = np.where(d[:, 0] < D[x, y, 0], q, H[x, y])
            d_ = np.concatenate([D[x, y], d], 1)
            o = np.argsort(d_, 1)[:, :5]
            D[x, y] = np.take_along_axis(d_, o, 1)
            S[x, y] = np.take_along_axis(np.concatenate([S[x, y], sd], 1), o, 1)
            W[x, y] = np.take_along_axis(np.concatenate([W[x, y], nw], 1), o[..., None], 1)
        near = np.isfinite(D[..., 0])
        got = np.isfinite(D)
        cnt = np.maximum(got.sum(-1), 1)
        neg, pos = ((S < 0) & got).sum(-1), ((S > 0) & got).sum(-1)
        real = -S[..., 0] > 0.6 * D[..., 0]  # inside a body the nearest skin lies straight behind its normal; beside an open edge it does not
        dep = np.where(near & real & (neg >= 0.8 * cnt), D[..., 0], np.where(near & (pos >= 0.8 * cnt), -np.minimum(np.abs(S[..., 0]) + 0.35 * (D[..., 0] - np.abs(S[..., 0])), D[..., 0]), -1.0))
        dep = np.where(near & (dep == -1.0), -0.002, dep)  # on an edge: neither in nor out
        return dep, norm(np.where(got[..., None], W, 0).sum(2) + 1e-12), H


_P = {}


def people(ids=IDS):
    f = WORK / "people.pkl"
    new = max((WORK / ("hero_%s.pkl" % i)).stat().st_mtime for i in ids)
    if not _P and f.exists() and f.stat().st_mtime > new:
        _P.update(pickle.load(open(f, "rb")))
    miss = [i for i in ids if i not in _P]
    for i in miss:
        _P[i] = Person(i)
    if miss:
        pickle.dump(_P, open(f, "wb"), protocol=4)
    return [_P[i] for i in ids]


def _smooth(v, s, loop):
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    if len(v) < 4:
        return v
    if loop:
        a = np.concatenate([v[:-1]] * 3)
        return np.concatenate([gaussian_filter1d(a, s, axis=0)[len(v) - 1:2 * (len(v) - 1)], gaussian_filter1d(a, s, axis=0)[len(v) - 1][None]])
    return gaussian_filter1d(v, s, axis=0, mode="nearest")


def bent(c, side, o, sw, follow):
    """The clip with the wrist moved by o (f, 3) and the elbow swung round the line from shoulder to wrist by sw (f,) radians."""
    q = c.q.copy()
    use = (np.linalg.norm(o, axis=1) > 1e-5) | (np.abs(sw) > 1e-4)
    if not use.any():
        return c.copy()
    Q, P = c.world()
    u, l, h = [I[side + b] for b in ("UpperArm", "LowerArm", "Hand")]
    T = P[:, h] + o
    ax = norm(T - P[:, u])
    e = P[:, l] - P[:, u]
    e = e - np.sum(e * ax, -1, keepdims=True) * ax
    pole = q_rot(q_exp(ax * sw[:, None]), norm(e))
    er = Q[:, h]
    n = ik_limb(anim.CANON, q, c.p, side + "Arm", T, pole, er, 1.0)
    if follow:
        d = c.copy()
        d.q = n
        _, P2 = d.world()
        turn = q_between(P[:, h] - P[:, l], P2[:, h] - P2[:, l])
        er = q_mul(q_slerp(np.tile([0, 0, 0, 1.0], (len(q), 1)), turn, np.full(len(q), follow)), er)
        n = ik_limb(anim.CANON, q, c.p, side + "Arm", T, pole, er, 1.0)
    q[use] = n[use]
    r = c.copy()
    r.q = q
    return r


def settle(c, loop=False, margin=0.006, skip=(), ids=IDS, rounds=5, steps=7, sm=1.1, follow=1.0, ends=True, say="", only=SIDES, front=1.0, pair=False):
    """Returns the clean clip and what had to be moved. ends: which frames stay as they are because other clips share them (True: the
    first and the last, "first"; in a loop only if it says "first"). pair: both hands hold one thing, they move together."""
    n = len(c)
    f_ = np.arange(n)
    keep = np.ones(n)  # 0 where nothing may change
    if ends == "first" or (ends and not loop):
        keep = np.minimum(keep, np.clip(f_ / 1.0, 0, 1))
    if (ends is True and not loop) or (ends == "first" and loop):
        keep = np.minimum(keep, np.clip((n - 1 - f_) / 1.0, 0, 1))
    ps = people(ids)
    O = {s: np.zeros((n, 3)) for s in SIDES}
    S = {s: np.zeros(n) for s in SIDES}
    base = c
    worst0 = None

    def apply():
        r = base
        for s in only:
            r = bent(r, s, O[s], S[s], follow)
        return r
    cur = base.copy()
    for rd in range(rounds):
        act = np.ones(n, bool)
        for it in range(steps):
            fr = np.nonzero(act)[0]
            if len(fr) == 0:
                break
            _, PC = cur.world()
            chest = np.einsum("fij,j->fi", mat_from_q(q_mul(cur.world()[0][:, I["UpperChest"]], np.tile(q_inv(anim.CQ[I["UpperChest"]]), (n, 1)))), np.array([0, 1.0, 0]))
            chest = norm(chest * [1, 1, 0.25])
            V, U, big = {s: np.zeros((n, 3)) for s in SIDES}, {s: np.zeros(n) for s in SIDES}, np.zeros(n)
            top = {s: np.zeros(n) for s in SIDES}
            for p in ps:
                R, P = p.world(cur.q[fr], cur.p[fr])
                for s in only:
                    u, l, h = [I[s + b] for b in ("UpperArm", "LowerArm", "Hand")]
                    for nm in ("hand", "arm"):
                        X = p.points(R, P, s, nm)
                        dep, way, wh = p.inside(X, R, P, skip, margin)
                        need = dep + margin
                        k = need.argmax(1)
                        a = np.arange(len(fr))
                        x = need[a, k]
                        bad = x > 0
                        if not bad.any():
                            continue
                        w = way[a, k]
                        head = np.isin(wh[a, k], [0, 1])
                        trunk = np.isin(wh[a, k], [2, 3, 4, 5])
                        deep = np.clip((x - margin) / 0.03, 0, 1)
                        w = norm(w + chest[fr] * (front * (0.35 + 1.3 * deep) * (head | trunk))[:, None])
                        v = w * (x / p.K)[:, None]
                        if nm == "hand":
                            t = np.ones(len(fr))
                        else:
                            t = p.part[s, nm][3][k]
                        g = fr[bad]
                        big[g] = np.maximum(big[g], x[bad])
                        hand_ = bad & (t > 0.45)
                        for z in np.nonzero(hand_)[0]:
                            f = fr[z]
                            if x[z] > top[s][f]:
                                top[s][f] = x[z]
                                V[s][f] = v[z] / max(t[z], 0.5)
                        el = bad & (t <= 0.75) & (nm == "arm")
                        if el.any():
                            A, B, C = P[:, u], P[:, l], P[:, h]
                            ax = norm(C - A)
                            r = (B - A) - np.sum((B - A) * ax, -1, keepdims=True) * ax
                            tg = np.cross(ax, r)
                            rr = np.maximum(np.sum(r * r, -1), 0.05 ** 2)
                            da = np.sum(v * p.K * tg, -1) / rr / np.maximum(1 - t, 0.25)
                            for z in np.nonzero(el)[0]:
                                f = fr[z]
                                if abs(da[z]) > abs(U[s][f]):
                                    U[s][f] = np.clip(da[z], -0.35, 0.35)
            if rd == 0 and it == 0:
                worst0 = big.copy()
            if big.max() <= 0.0005:
                break
            if pair:
                k = np.linalg.norm(V[SIDES[0]], axis=1) > np.linalg.norm(V[SIDES[1]], axis=1)
                V = {s: np.where(k[:, None], V[SIDES[0]], V[SIDES[1]]) for s in SIDES}
            for s in only:
                O[s] += 0.8 * V[s]
                S[s] = np.clip(S[s] + 0.7 * U[s], -1.3, 1.3)
            act = big > 0.0005
            cur = apply()
        # even it out over time, never less than what was needed
        for s in only:
            o, w = _smooth(O[s] * keep[:, None], sm, loop), _smooth(S[s] * keep, sm, loop)
            O[s], S[s] = o * keep[:, None], w * keep
        cur = apply()
    # what is left
    left = np.zeros(n)
    who = [""] * n
    for p in ps:
        R, P = p.world(cur.q, cur.p)
        for s in only:
            for nm in ("hand", "arm"):
                dep, _, wh = p.inside(p.points(R, P, s, nm), R, P, skip)
                x = dep.max(1)
                for f in np.nonzero(x > left)[0]:
                    left[f] = x[f]
                    who[f] = "%s %s %s in %s" % (p.id, s, nm, list(PIECES)[wh[f, dep[f].argmax()]])
    info = dict(before=float(worst0.max() - margin) if worst0 is not None else 0.0, after=float(left.max()), frame=int(left.argmax()), who=who[int(left.argmax())],
                moved={s: float(np.linalg.norm(O[s], axis=1).max()) for s in SIDES}, swung={s: float(np.degrees(np.abs(S[s]).max())) for s in SIDES}, O=O, S=S, left=left)
    if say:
        print("  %-15s before %3.0f mm, after %3.0f mm (@%d %s) | wrist moved L %3.0f R %3.0f mm, elbow L %2.0f R %2.0f deg" % (say, info["before"] * 1000, info["after"] * 1000, info["frame"], info["who"], *[info["moved"][s] * 1000 for s in SIDES], *[info["swung"][s] for s in SIDES]), flush=True)
    return cur, info


def cached(name, c, **kw):
    """settle, but only when the clip, the people or this file have changed since the last time."""
    import hashlib
    from . import clear as me
    import pathlib
    f = WORK / "settled" / (name + ".pkl")
    f.parent.mkdir(exist_ok=True)
    people()
    k = hashlib.sha1(np.round(c.q, 6).tobytes() + np.round(c.p, 6).tobytes() + repr(sorted(kw.items())).encode() + pathlib.Path(me.__file__).read_bytes()
                     + b"".join(np.round(p.part["Right", "hand"][0], 5).tobytes() + np.round(p.piece["Spine"][0], 5).tobytes() for p in people())).hexdigest()
    if f.exists():
        d = pickle.load(open(f, "rb"))
        if d["key"] == k:
            r = c.copy()
            r.q, r.p = d["q"], d["p"]
            return r, d["info"]
    r, i = settle(c, say=name, **kw)
    pickle.dump(dict(key=k, q=r.q, p=r.p, info=i), open(f, "wb"))
    return r, i
