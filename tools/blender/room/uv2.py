"""Second texture coordinates for baked light: every piece of surface of the room gets a place of its own in one picture.

Triangles that hang together and look roughly the same way (nearest of six axes) are one chart, seen flat along that axis; charts are
packed as rectangles in rows. Big ones get `density` texels a metre, tiny ones a few texels each."""
import time

import bpy
import numpy as np

PAD = 2                      # empty texels round a chart, half of it round small ones
LEAST = 3                    # texels a chart has at least in each direction
# seen from far or hardly ever: fewer texels
COARSE = {"room_corrugated": 0.5, "room_corrugated_rust": 0.5, "room_skylight": 0.5, "room_kits": 0.6, "brick_old": 0.4, "asphalt": 0.2, "concrete_dirty": 0.6}
FLAT_Z = ("corrug",)         # wavy sheet: taken as flat, looking up or down


def arrays(o):
    me = o.data
    nv, nl, np_ = len(me.vertices), len(me.loops), len(me.polygons)
    co = np.zeros(nv * 3)
    me.vertices.foreach_get("co", co)
    lv = np.zeros(nl, np.int64)
    me.loops.foreach_get("vertex_index", lv)
    st, tot = np.zeros(np_, np.int64), np.zeros(np_, np.int64)
    me.polygons.foreach_get("loop_start", st)
    me.polygons.foreach_get("loop_total", tot)
    no = np.zeros(np_ * 3)
    me.polygons.foreach_get("normal", no)
    ar = np.zeros(np_)
    me.polygons.foreach_get("area", ar)
    mi = np.zeros(np_, np.int64)
    me.polygons.foreach_get("material_index", mi)
    return co.reshape(-1, 3), lv, st, tot, no.reshape(-1, 3), ar, mi


def groups(n, a, b):
    """Connected parts of n things with links a-b."""
    lab = np.arange(n)
    while len(a):
        la, lb = lab[a], lab[b]
        lo, hi = np.minimum(la, lb), np.maximum(la, lb)
        ne = lo != hi
        if not ne.any():
            break
        np.minimum.at(lab, hi[ne], lo[ne])
        while True:                                                  # everybody asks the head of his head
            l2 = lab[lab]
            if (l2 == lab).all():
                break
            lab = l2
        a, b = a[ne], b[ne]
    _, inv = np.unique(lab, return_inverse=True)
    return inv


def charts(o):
    co, lv, st, tot, no, ar, mi = arrays(o)
    names = [m.name.split(".")[0] for m in o.data.materials]
    ax = np.abs(no).argmax(1)
    for i, n in enumerate(names):
        if any(q in n for q in FLAT_Z):
            f = (mi == i) & (np.abs(no[:, 2]) > 0.15)
            ax[f] = 2
    cls = ax * 2 + (np.take_along_axis(no, ax[:, None], 1)[:, 0] < 0)
    _, weld = np.unique(np.round(co * 5000).astype(np.int64), axis=0, return_inverse=True)
    weld = weld.ravel()
    fl = np.repeat(np.arange(len(st)), tot)                          # the face of every corner
    nxt = np.arange(len(lv)) + 1
    last = st + tot - 1
    nxt[last] = st
    e0, e1 = weld[lv], weld[lv[nxt]]
    key = np.minimum(e0, e1) * (weld.max() + 1) + np.maximum(e0, e1)
    od = np.lexsort((cls[fl], key))
    k, c, f = key[od], cls[fl][od], fl[od]
    same = (k[1:] == k[:-1]) & (c[1:] == c[:-1]) & (f[1:] != f[:-1])
    part = groups(len(st), f[:-1][same], f[1:][same])
    p = co[lv]
    a = ax[fl]
    uv = np.stack([np.where(a == 0, p[:, 1], p[:, 0]), np.where(a == 2, p[:, 1], p[:, 2])], 1)
    nf = len(st)
    mid = np.stack([np.bincount(fl, uv[:, i], nf) / tot for i in (0, 1)], 1)
    proj = ar * np.abs(np.take_along_axis(no, ax[:, None], 1)[:, 0])          # what a face covers in its picture

    def box(q, part, n):
        lo, hi = np.full((n, 2), 1e9), np.full((n, 2), -1e9)
        np.minimum.at(lo, part[fl], q)
        np.maximum.at(hi, part[fl], q)
        return lo, hi
    n = part.max() + 1
    for step in range(24):
        lo, hi = box(uv, part, n)
        size = hi - lo
        rect = size[:, 0] * size[:, 1]
        cover = np.bincount(part, proj, n)
        thin = (rect > 0.012) & (cover < rect * 0.5)
        if not thin.any():
            break
        if step % 2 == 0:                                            # turn them so that they lie along their own length
            w = np.bincount(part[fl], minlength=n)
            c = np.stack([np.bincount(part[fl], uv[:, i], n) / w for i in (0, 1)], 1)
            d = uv - c[part[fl]]
            xx, yy, xy = (np.bincount(part[fl], q, n) for q in (d[:, 0] ** 2, d[:, 1] ** 2, d[:, 0] * d[:, 1]))
            t = 0.5 * np.arctan2(2 * xy, xx - yy)
            t = np.where(thin, t, 0.0)
            cs, sn = np.cos(t)[part[fl]], np.sin(t)[part[fl]]
            new = np.stack([d[:, 0] * cs + d[:, 1] * sn, -d[:, 0] * sn + d[:, 1] * cs], 1)
            l2, h2 = box(new, part, n)
            better = ((h2 - l2)[:, 0] * (h2 - l2)[:, 1] < rect * 0.98) & thin
            b = better[part[fl]]
            uv = np.where(b[:, None], new, uv)
            mid = np.stack([np.bincount(fl, uv[:, i], nf) / tot for i in (0, 1)], 1)
        else:                                                        # still hollow: cut in two across the length
            long_ = (size[:, 1] > size[:, 0]).astype(np.int64)
            m = np.take_along_axis((lo + hi) / 2, long_[:, None], 1)[:, 0]
            cut = thin[part] & (np.take_along_axis(mid, long_[part][:, None], 1)[:, 0] > m[part])
            part = np.unique(part * 2 + cut, return_inverse=True)[1]
            n = part.max() + 1
    lo, hi = box(uv, part, n)
    fac = np.ones(n)
    for i, nm in enumerate(names):
        if nm in COARSE:
            fac[part[mi == i]] = COARSE[nm]
    if o.name.endswith("table"):                                     # inside and underside of the table: nobody ever sees them
        c3 = np.stack([np.bincount(fl, p[:, i], nf) / tot for i in (0, 1, 2)], 1)
        hid = (np.abs(c3[:, 0]) < 3.62) & (np.abs(c3[:, 1]) < 3.62) & (ar > 0.02)
        fac[part[hid]] = 0.12
    return dict(o=o, u=uv[:, 0], v=uv[:, 1], part=part[fl], lo=lo, size=hi - lo, fac=fac, area=np.bincount(part, ar, n))


def rows(w, h, W):
    """Places rectangles (texels, padding included) in rows; returns x, y, height used."""
    od = np.lexsort((-w, -h))
    x, y = np.zeros(len(w), np.int64), np.zeros(len(w), np.int64)
    cx = cy = rh = 0
    lw, lh = w[od].tolist(), h[od].tolist()
    ox, oy = [], []
    for a, b in zip(lw, lh):
        if cx + a > W:
            cx, cy, rh = 0, cy + rh, 0
        if rh == 0:
            rh = b
        ox.append(cx)
        oy.append(cy)
        cx += a
    x[od], y[od] = ox, oy
    return x, y, cy + rh


def unwrap(obs, N=4096, name="UV2", scale=None):
    """Writes the coordinates into all objects as one common picture of N x N. Returns texels a metre."""
    t = time.time()
    cs = [charts(o) for o in obs]
    size = np.concatenate([c["size"] for c in cs])
    fac = np.concatenate([c["fac"] for c in cs]) * np.concatenate([np.full(len(c["fac"]), (scale or {}).get(c["o"].name.split("_", 1)[-1], 1.0)) for c in cs])
    turn = size[:, 1] > size[:, 0]
    w0, h0 = np.where(turn, size[:, 1], size[:, 0]), np.where(turn, size[:, 0], size[:, 1])

    def fit(d):
        w = np.maximum(LEAST, np.ceil(w0 * d * fac)).astype(np.int64)
        h = np.maximum(LEAST, np.ceil(h0 * d * fac)).astype(np.int64)
        w = np.minimum(w, N - 2 * PAD)
        pad = np.where(h <= 6, PAD // 2, PAD)
        return w, h, pad, rows(w + 2 * pad, h + 2 * pad, N)
    lo, hi = 10.0, 600.0
    for _ in range(14):
        d = (lo + hi) / 2
        if fit(d)[3][2] <= N:
            lo = d
        else:
            hi = d
    w, h, pad, (x, y, used) = fit(lo)
    k = 0
    for c in cs:
        n = len(c["size"])
        s = slice(k, k + n)
        k += n
        p = c["part"]
        a = (c["u"] - c["lo"][p, 0]) / np.maximum(1e-9, c["size"][p, 0])
        b = (c["v"] - c["lo"][p, 1]) / np.maximum(1e-9, c["size"][p, 1])
        tn = turn[s][p]
        a, b = np.where(tn, b, a), np.where(tn, a, b)
        e = 0.2                                                      # the edge lies a little outside the middle of the outermost texels
        uu = (x[s][p] + pad[s][p] + e + a * (w[s][p] - 2 * e)) / N
        vv = (y[s][p] + pad[s][p] + e + b * (h[s][p] - 2 * e)) / N
        me = c["o"].data
        for l in [q for q in me.uv_layers if q.name != "UVMap"]:
            me.uv_layers.remove(l)
        lay = me.uv_layers.new(name=name, do_init=False)
        lay.data.foreach_set("uv", np.stack([uu, vv], 1).astype(np.float32).ravel())
        me.uv_layers.active_index = 0
        me.uv_layers[0].active_render = True
    print("UV2 %d charts, %.0f texels a metre, %.0f%% of the picture filled, %.0f s" % (len(w), lo, 100 * (w * h).sum() / N / N, time.time() - t))
    return dict(x=x + pad, y=y + pad, w=w, h=h, N=N, density=lo)
