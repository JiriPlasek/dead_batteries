"""Looking at music without hearing it.
python -I tools/audio/music_lab.py table [key ...]        numbers for every downloaded candidate
python -I tools/audio/music_lab.py sheet out.png key ...  loudness curve and spectrogram of whole tracks
python -I tools/audio/music_lab.py loops key [min_len]    places where the track returns to itself
python -I tools/audio/music_lab.py pairs key [min=50 bpm=.. from=.. to=..]   the same for bands without a click: on the beat
python -I tools/audio/music_lab.py biglag key s e         cross-check of a pair on the whole texture
python -I tools/audio/music_lab.py place key s e          moves such a pair exactly onto the beat
python -I tools/audio/music_lab.py joinsheet out.png key s e ...   pictures of the joins"""
import glob
import json
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp  # noqa: E402
from dsp import SR  # noqa: E402

HOP = 1024
_cache = {}


def path(key):
    if os.path.exists(key):
        return key
    p = [f for f in glob.glob(os.path.join(dsp.DL, "music_" + key, key + ".*")) if not f.endswith(".part")]
    if not p:
        raise FileNotFoundError(key)
    return p[0]


def stereo(key):
    """Whole track, 44.1 kHz stereo float."""
    if key not in _cache:
        p = path(key)
        c = dsp._cache(p, "music")
        if os.path.exists(c):
            x = np.load(c)
        else:
            x = dsp.decode(p)
            x = np.repeat(x, 2, axis=1) if x.shape[1] == 1 else x[:, :2]
            x = np.asarray(x, dtype=np.float32)
            dsp._save(c, x)
        _cache.clear()
        _cache[key] = x
    return _cache[key]


def lufs(x):
    """Integrated loudness with the usual gates, and the loudness range."""
    p = dsp.kpow(x, 0.4)[int(0.4 * SR):: int(0.1 * SR)]
    l = -0.691 + 10 * np.log10(p + 1e-12)
    a = l > -70
    rel = -0.691 + 10 * np.log10(np.mean(p[a]) + 1e-12) - 10
    b = l > max(rel, -70)
    i = -0.691 + 10 * np.log10(np.mean(p[b]) + 1e-12)
    st = -0.691 + 10 * np.log10(dsp.kpow(x, 3.0)[int(3 * SR):: SR // 2] + 1e-12)
    s = st[st > i - 20]
    return float(i), float(np.percentile(s, 95) - np.percentile(s, 10))


def spec(m, n=4096, hop=HOP):
    f, t, z = signal.stft(m, SR, nperseg=n, noverlap=n - hop, boundary="zeros", padded=True)
    return f, np.abs(z)


def feats(m):
    f, z = spec(m)
    edges = np.geomspace(50, 14000, 49)
    mel = np.stack([z[(f >= a) & (f < b)].sum(axis=0) if ((f >= a) & (f < b)).any() else z[np.argmin(np.abs(f - a))] for a, b in zip(edges[:-1], edges[1:])])
    mel = np.log(mel + 1e-3 * mel.max())
    pc = np.zeros((12, z.shape[1]))
    k = (f > 80) & (f < 3000)
    cls = np.round(12 * np.log2(f[k] / 440.0)).astype(int) % 12
    np.add.at(pc, cls, z[k])
    flux = np.maximum(np.diff(mel, axis=1, prepend=mel[:, :1]), 0).sum(axis=0)
    return mel, pc / (np.linalg.norm(pc, axis=0) + 1e-9), flux


def tempo(flux):
    fr = SR / HOP
    x = flux - np.convolve(flux, np.ones(43) / 43, "same")
    ac = signal.fftconvolve(x, x[::-1], "full")[len(x) - 1:]
    ac /= ac[0] + 1e-9
    best = []
    for bpm in np.arange(60, 200, 0.25):
        lag = 60 * fr / bpm
        v = 0
        for h, w in ((1, 1.0), (2, 0.8), (4, 0.6)):
            i = lag * h
            j = int(i)
            if j + 1 < len(ac):
                v += w * (ac[j] * (1 - i + j) + ac[j + 1] * (i - j))
        best.append((v / 2.4, bpm))
    best.sort(reverse=True)
    return best[0][1], best[0][0]


def row(key):
    x = stereo(key)
    m = x.mean(axis=1)
    i, lra = lufs(x)
    f, z = spec(m[: 200 * SR])
    p = (z ** 2).mean(axis=1)
    c = np.cumsum(p) / p.sum()
    # highest frequency that still carries something: shows how hard an mp3 was squeezed
    db = 10 * np.log10(p + 1e-15)
    top = f[np.nonzero(db > db.max() - 75)[0][-1]]
    mel, _, flux = feats(m[: 200 * SR])
    bpm, pulse = tempo(flux)
    lowr = p[(f < 150)].sum() / p.sum()
    mid = z[(f > 400) & (f < 5000)] + 1e-9
    flat = float(np.mean(np.exp(np.mean(np.log(mid), axis=0)) / np.mean(mid, axis=0)))
    on = signal.find_peaks(flux, height=np.percentile(flux, 75), distance=4)[0]
    crest = dsp.peak_db(x) - i
    return dict(key=key, sec=len(x) / SR, lufs=i, lra=lra, crest=crest, cent=float((f * p).sum() / p.sum()), top=float(top), low=float(lowr), flat=flat, bpm=bpm, pulse=pulse, hits=len(on) / (min(len(m), 200 * SR) / SR))


def table(keys):
    print("%-30s %6s %6s %5s %6s %6s %6s %5s %5s %6s %6s %5s" % ("key", "sec", "LUFS", "LRA", "crest", "centr", "top", "low", "flat", "bpm", "pulse", "hit/s"))
    for k in keys:
        try:
            r = row(k)
        except Exception as e:  # noqa: BLE001
            print("%-30s %s" % (k, e))
            continue
        print("%-30s %6.0f %6.1f %5.1f %6.1f %6.0f %6.0f %5.2f %5.2f %6.1f %6.2f %5.1f" % (k, r["sec"], r["lufs"], r["lra"], r["crest"], r["cent"], r["top"], r["low"], r["flat"], r["bpm"], r["pulse"], r["hits"]), flush=True)


def sheet(out, keys, cw=1500, h=170, a=None, b=None):
    from PIL import Image, ImageDraw, ImageFont
    import look
    font = ImageFont.load_default()
    img = Image.new("RGB", (cw, (h + 34) * len(keys)), (24, 24, 28))
    d = ImageDraw.Draw(img)
    for r, spec_ in enumerate(keys):
        key, _, rng_ = spec_.partition("@")
        x = stereo(key)
        t0, t1 = (map(float, rng_.split("-")) if rng_ else (0, len(x) / SR))
        x = x[int(t0 * SR):int(t1 * SR)]
        m = x.mean(axis=1)
        y0 = r * (h + 34)
        f, z = spec(m, 4096, max(256, len(m) // cw))
        fr = np.geomspace(40, 16000, h - 40)
        ix = np.clip(np.searchsorted(f, fr), 0, len(f) - 1)
        s = 20 * np.log10(z[ix] + 1e-6)
        s = np.clip((s - s.max() + 75) / 75, 0, 1)[::-1]
        im = look.cmap(s) if hasattr(look, "cmap") else np.stack([np.clip(s * 1.6, 0, 1), np.clip(s * 1.6 - 0.6, 0, 1), np.clip(0.4 * np.sin(s * 3), 0, 1)], axis=2)
        im = Image.fromarray((im * 255).astype(np.uint8) if im.dtype != np.uint8 else im).resize((cw, h - 40), Image.BILINEAR)
        img.paste(im, (0, y0 + 56))
        st = 10 * np.log10(dsp.kpow(x, 0.4)[:: max(1, len(x) // cw)][:cw] + 1e-9)
        pts = [(i, y0 + 54 - int(np.clip((v + 40) / 35, 0, 1) * 36)) for i, v in enumerate(st)]
        d.line(pts, fill=(110, 200, 120))
        step = 10 if t1 - t0 > 60 else 5 if t1 - t0 > 25 else 1
        for t in np.arange(np.ceil(t0 / step) * step, t1, step):
            xx = int((t - t0) / (t1 - t0) * cw)
            d.line([(xx, y0 + h + 14), (xx, y0 + h + 18)], fill=(200, 200, 200))
            d.text((xx + 2, y0 + h + 16), "%g" % t, fill=(180, 180, 180), font=font)
        d.text((4, y0 + 2), "%s  %.0f s" % (key, len(stereo(key)) / SR), fill=(255, 255, 255), font=font)
    img.save(out)


def loops(key, min_len=40.0, show=12, t_from=0.0, t_to=None):
    """Pairs (s, e) where the music around e sounds like the music around s. Returns [(score, s, e, wave match)]."""
    x = stereo(key)
    m = x.mean(axis=1)
    mel, pc, flux = feats(m)
    hop = 2
    a = mel - mel.mean(axis=1, keepdims=True)
    a /= a.std(axis=1, keepdims=True) + 1e-9
    n = a.shape[1] // hop
    A = np.concatenate([a, 2.0 * (pc - pc.mean(axis=1, keepdims=True)) / (pc.std() + 1e-9)])[:, : n * hop].reshape(-1, n, hop).mean(axis=2)
    A /= np.linalg.norm(A, axis=0) + 1e-9
    fps = SR / HOP / hop
    W = int(6 * fps)
    out = []
    lo = int(min_len * fps)
    t_to = t_to or len(m) / SR
    for lag in range(lo, n - W):
        d = np.einsum("ij,ij->j", A[:, : n - lag], A[:, lag:])
        c = np.concatenate([[0], np.cumsum(d)])
        q = (c[W:] - c[:-W]) / W
        i0, i1 = int(t_from * fps), max(int(t_from * fps) + 1, min(len(q), int(t_to * fps) - lag))
        if i1 <= i0 or i0 >= len(q):
            continue
        j = i0 + int(np.argmax(q[i0:i1]))
        out.append((float(q[j]), (j + W / 2) / fps, (j + W / 2 + lag) / fps))
    out.sort(reverse=True)
    res = []
    for sc, s, e in out:
        if any(abs(s - r[1]) < 1.0 and abs(e - r[2]) < 1.0 for r in res):
            continue
        s2, e2, rho = refine(m, s, e)
        res.append((sc, s2, e2, rho))
        if len(res) >= show:
            break
    return res


def refine(m, s, e, win=1.5, reach=0.08):
    """Exact sample offset of e against s."""
    k, r = int(win * SR), int(reach * SR)
    i, j = int(s * SR), int(e * SR)
    i = max(i, k)
    j = min(j, len(m) - k - r - 1)
    a = m[i - k:i + k].astype(np.float64)
    b = m[j - k - r:j + k + r].astype(np.float64)
    c = signal.fftconvolve(b, a[::-1], "valid")
    p = np.concatenate([[0], np.cumsum(b ** 2)])
    en = np.sqrt((p[len(a):] - p[:-len(a)])[: len(c)] * np.sum(a ** 2)) + 1e-9
    q = c / en
    o = int(np.argmax(q))
    return i / SR, (j - r + o) / SR, float(q[o])


def onsets(m, hop=44):
    """How suddenly each millisecond gets louder, in four bands, summed. The beat as a curve."""
    out = 0
    for lo, hi in ((35, 160), (160, 900), (900, 4000), (4000, 12000)):
        y = signal.sosfilt(signal.butter(2, (lo, hi), "bandpass", fs=SR, output="sos"), m)
        n = len(y) // hop
        e = np.sqrt(np.mean(y[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
        e = signal.sosfilt(signal.butter(1, 60, fs=SR / hop, output="sos"), e)
        d = np.maximum(np.diff(np.log(e + 0.02 * e.max()), prepend=np.log(e[0] + 0.02 * e.max())), 0)
        out = out + d
    return out


def hits(m, hop=44):
    """Only the clear hits of onsets(): what stays above the constant flutter of strings and tremolo."""
    o = onsets(m, hop)
    o = np.convolve(o, np.hanning(9) / np.hanning(9).sum(), "same")
    return np.maximum(o - 0.45 * np.percentile(o, 99.7), 0) + 0.02 * o


def beat_lag(m, s, e, span=4.0, reach=0.12, blur=12.0, near=None):
    """Milliseconds by which the beat around e is later than the beat around s, how well the two beats agree, and how
    much better that is than the best other offset more than 40 ms away. blur (ms) forgives human timing."""
    hop = 44
    r = int(reach * SR / hop)
    a0 = max(0, int((s - span) * SR))
    a1 = a0 + int(2 * span * SR)
    off = int((e - s) * SR)
    a1 = min(a1, len(m) - off - r * hop - 1)
    b0, b1 = a0 + off - r * hop, a1 + off + r * hop
    a, b = hits(m[a0:a1], hop), hits(m[max(b0, 0):b1], hop)
    k = np.exp(-0.5 * (np.arange(-60, 61) / max(blur, 0.5)) ** 2)
    a, b = (np.convolve(v, k / k.sum(), "same") for v in (a, b))
    w = np.ones(len(a))
    if near:  # what happens close to the cut counts most
        w = np.exp(-0.5 * ((np.arange(len(a)) * hop / SR + a0 / SR - s) / near) ** 2) + 0.05
    q = []
    for i in range(0, min(2 * r, len(b) - len(a)) + 1):
        c = b[i:i + len(a)]
        da, dc = a - np.average(a, weights=w), c - np.average(c, weights=w)
        q.append(np.sum(w * da * dc) / (np.sqrt(np.sum(w * da ** 2) * np.sum(w * dc ** 2)) + 1e-9))
    q = np.array(q)
    o = int(np.argmax(q))
    rest = np.delete(q, np.arange(max(0, o - 40), min(len(q), o + 41)))
    return (o - r) * hop / SR * 1000, float(q[o]), float(q[o] - (rest.max() if len(rest) else 0))


def place(key, s, e, look=2.6):
    """Moves a rough loop pair onto the beat: same place in the bar, cut just before a strong hit."""
    m = stereo(key).mean(axis=1).astype(np.float64)
    lag, q, _ = beat_lag(m, s, e, 4.0, 0.25, 20.0)
    e += lag / 1000
    e += beat_lag(m, s, e, 3.0, 0.045, 8.0)[0] / 1000
    # a strong hit in both parts, with as little as possible sounding right before it
    hop = 44
    t = np.arange(max(0.06, s - look), s + look, 0.001)
    t = t[t + (e - s) < len(m) / SR - 0.4]
    oa, ob = (onsets(m[max(0, int((c - look - 1) * SR)):int((c + look + 1) * SR)], hop) for c in (s, e))
    a0, b0 = max(0, int((s - look - 1) * SR)), max(0, int((e - look - 1) * SR))
    best = None
    for u in t:
        i, j = int((u * SR - a0) / hop), int(((u + e - s) * SR - b0) / hop)
        if i + 30 >= len(oa) or j + 30 >= len(ob) or i < 60 or j < 60:
            continue
        hit = oa[i + 6:i + 20].sum() * ob[j + 6:j + 20].sum()
        busy = 0.02 + oa[i - 50:i + 4].sum() + ob[j - 50:j + 4].sum()
        v = np.sqrt(hit) / busy ** 0.3
        if best is None or v > best[0]:
            best = (v, u)
    s2 = best[1]
    e2 = e + (s2 - s)
    # and the last few milliseconds by the wave itself
    k, r = int(0.12 * SR), int(0.006 * SR)
    i, j = int(s2 * SR), int(e2 * SR)
    a = m[max(0, i - k):i + k]
    c = [np.sum(a * m[j - (i - max(0, i - k)) + o:j - (i - max(0, i - k)) + o + len(a)]) / (np.sqrt(np.sum(a ** 2) * np.sum(m[j - (i - max(0, i - k)) + o:j - (i - max(0, i - k)) + o + len(a)] ** 2)) + 1e-9) for o in range(-r, r + 1)]
    o = int(np.argmax(c)) - r
    if max(c) < 0.35:
        o = 0
    e2 = (j + o) / SR
    near = beat_lag(m, s2, e2, 3.0, 0.045, 6.0, 0.7)
    if abs(near[0]) > 3 and near[1] > 0.3 and max(c) < 0.6:
        e2 += near[0] / 1000
    lag2, q2, clear = beat_lag(m, s2, e2, 4.0, 0.25, 12.0)
    return s2, e2, lag, q, lag2, q2, clear, float(max(c))


def beats(m, bpm=None, tight=120.0):
    """Beat times in seconds: a steady pulse that lands on hits (dynamic programming), each beat then moved to its hit."""
    hop = 220                      # 5 ms
    o1 = onsets(m, 44)
    o1 = np.convolve(o1, np.hanning(9) / np.hanning(9).sum(), "same")
    fr = SR / 44
    o = o1[: len(o1) // 5 * 5].reshape(-1, 5).max(axis=1)
    o = np.minimum(o / (np.percentile(o, 98) + 1e-9), 1.5)
    o = o - signal.sosfiltfilt(signal.butter(1, 1.0, fs=SR / hop, output="sos"), o)
    f = SR / hop
    if bpm is None:
        ac = signal.fftconvolve(o, o[::-1], "full")[len(o) - 1:]
        ac /= ac[0]
        best = (-1, 0)
        for b in np.arange(80, 190, 0.1):
            lag = 60 * f / b
            v = sum(w * np.interp(lag * h, np.arange(int(20 * f)), ac[: int(20 * f)]) for h, w in ((1, 1), (2, 1), (4, 1), (8, 0.6), (16, 0.3)) if lag * h < 20 * f - 2)
            best = max(best, (v, b))
        bpm = best[1]
    per = 60 * f / bpm
    c = np.zeros(len(o))
    back = np.full(len(o), -1)
    d = np.arange(int(per * 0.6), int(per * 1.6) + 1)
    pen = -tight * np.log(d / per) ** 2
    for i in range(len(o)):
        k = i - d
        ok = k >= 0
        if ok.any():
            v = c[k[ok]] + pen[ok]
            j = int(np.argmax(v))
            if v[j] > 0:
                c[i] = o[i] + v[j]
                back[i] = k[ok][j]
                continue
        c[i] = o[i]
    i = int(np.argmax(c))
    b = []
    while i >= 0:
        b.append(i)
        i = back[i]
    b = np.array(b[::-1]) * hop / SR
    out = []
    for t in b:                    # the exact hit within 30 ms, if there is one
        i = int(t * fr)
        a, z = max(0, i - 30), min(len(o1), i + 31)
        w = o1[a:z] * np.exp(-0.5 * ((np.arange(a, z) - i) / 16.0) ** 2)
        k = int(np.argmax(w))
        out.append((a + k) / fr if w[k] > 0.25 * np.percentile(o1, 99) else t)
    return np.array(out), bpm


def pairs(key, min_len=50.0, bpm=None, show=10, ctx=12, t_from=0.0, t_to=None):
    """Loop points on the beat: [(score, s, e, ms by which the beat stumbles at the join, wave match)]."""
    m = stereo(key).mean(axis=1).astype(np.float64)
    b, bpm = beats(m, bpm)
    f, z = spec(m, 2048, 512)
    edges = np.geomspace(50, 14000, 41)
    mel = np.stack([z[(f >= a) & (f < c)].sum(axis=0) if ((f >= a) & (f < c)).any() else z[np.argmin(np.abs(f - a))] for a, c in zip(edges[:-1], edges[1:])])
    mel = np.log(mel + 1e-3 * mel.max())
    f2, z2 = spec(m, 8192, 512)
    k = (f2 > 80) & (f2 < 2500)
    pc = np.zeros((12, z2.shape[1]))
    np.add.at(pc, np.round(12 * np.log2(f2[k] / 440.0)).astype(int) % 12, z2[k])
    pc = pc / (np.linalg.norm(pc, axis=0) + 1e-9)
    n = min(mel.shape[1], pc.shape[1])
    mel, pc = mel[:, :n], pc[:, :n]
    F = []
    for i in range(len(b) - 1):    # two halves of every beat
        for q0, q1 in ((0, 0.5), (0.5, 1)):
            a, c = (int((b[i] + (b[i + 1] - b[i]) * q) * SR / 512) for q in (q0, q1))
            c = max(c, a + 1)
            F.append(np.concatenate([mel[:, a:c].mean(axis=1), pc[:, a:c].mean(axis=1)]))
    F = np.array(F)
    lev = F[:, :40].mean(axis=1)
    F[:, :40] -= F[:, :40].mean(axis=0)
    F[:, :40] /= F[:, :40].std(axis=0) + 1e-9
    F[:, 40:] -= F[:, 40:].mean(axis=0)
    F[:, 40:] *= 2.2 / (F[:, 40:].std() + 1e-9)
    nb = len(b) - 1
    F = F[: 2 * nb].reshape(nb, -1)
    lev = lev[: 2 * nb].reshape(nb, 2).mean(axis=1)
    G = F / (np.linalg.norm(F, axis=1, keepdims=True) + 1e-9)
    res = []
    t_to = t_to or len(m) / SR
    med = float(np.median(np.diff(b)))
    for i in range(ctx, nb - ctx):
        if b[i] < t_from:
            continue
        for j in range(i + int(min_len / med), nb - ctx // 3):
            if b[j] > t_to:
                break
            hi = min(ctx, nb - j)
            w = np.exp(-np.abs(np.arange(-ctx, hi) + 0.5) / ctx)
            q = float(np.sum(w * np.sum(G[i - ctx:i + hi] * G[j - ctx:j + hi], axis=1)) / w.sum())
            q -= 0.05 * abs(lev[i - 4:i + hi].mean() - lev[j - 4:j + hi].mean())
            res.append((q, i, j))
    res.sort(reverse=True)
    out = []
    for q, i, j in res:
        if any(abs(b[i] - o[1]) < 2.0 and abs(b[j] - o[2]) < 2.0 or abs((b[j] - b[i]) - (o[2] - o[1])) < 0.12 and abs(b[i] - o[1]) < 6 for o in out):
            continue
        # the gaps either side of the join, against the usual gap
        g_ = [b[j] - b[j - 1], b[i + 1] - b[i]]
        near = np.diff(np.concatenate([b[j - 4:j + 1], b[j] + (b[i + 1:i + 5] - b[i])]))
        out.append((q, float(b[i]) - 0.012, float(b[j]) - 0.012, float(np.max(np.abs(near - np.median(near))) * 1000), refine(m, b[i], b[j], 0.4, 0.004)[2]))  # cut just before the hit
        if len(out) >= show:
            break
    return out, bpm, b


def biglag(key, s, e, span=10.0, reach=0.6):
    """Same question asked of the whole texture instead of the beat: by how much would the surroundings of e have to
    move to lie on the surroundings of s? Returns (seconds, match, second best match further than 60 ms away)."""
    m = stereo(key).mean(axis=1).astype(np.float64)
    hop = 256
    a0 = max(0.0, s - span)
    a1 = min(s + span, len(m) / SR - (e - s) - reach - 0.1)
    def tex(t0, t1):
        y = m[max(0, int(t0 * SR)):int(t1 * SR)]
        f, t, z = signal.stft(y, SR, nperseg=2048, noverlap=2048 - hop, boundary="zeros", padded=True)
        z = np.abs(z)
        ed = np.geomspace(60, 12000, 61)
        q = np.stack([z[(f >= a) & (f < b)].sum(axis=0) if ((f >= a) & (f < b)).any() else z[np.argmin(np.abs(f - a))] for a, b in zip(ed[:-1], ed[1:])])
        return np.log(q + 1e-3 * q.max())
    A = tex(a0, a1)
    B = tex(a0 + e - s - reach, a1 + e - s + reach)
    n = A.shape[1]
    A = A - A.mean(axis=1, keepdims=True)
    A /= np.linalg.norm(A) + 1e-9
    q = []
    for i in range(B.shape[1] - n):
        C = B[:, i:i + n]
        C = C - C.mean(axis=1, keepdims=True)
        q.append(float(np.sum(A * C) / (np.linalg.norm(C) + 1e-9)))
    q = np.array(q)
    o = int(np.argmax(q))
    far = q[np.abs(np.arange(len(q)) - o) * hop / SR > 0.06]
    return o * hop / SR - reach, float(q[o]), float(far.max())


def joinsheet(out, key, pairs, span=3.0, cw=1500, h=110):
    """Three strips per pair: the music around the loop start, around the loop end, and what the loop will play."""
    from PIL import Image, ImageDraw, ImageFont
    import look
    font = ImageFont.load_default()
    x = stereo(key).mean(axis=1)
    img = Image.new("RGB", (cw, (3 * h + 26) * len(pairs)), (24, 24, 28))
    d = ImageDraw.Draw(img)
    n = int(span * SR)

    def bit(a, b):
        a, b = int(a * SR), int(b * SR)
        y = x[max(a, 0):b]
        return np.concatenate([np.zeros(max(0, -a), dtype=y.dtype), y, np.zeros(max(0, b - max(len(x), a)), dtype=y.dtype)])[: b - a]

    for r, (s, e) in enumerate(pairs):
        y0 = r * (3 * h + 26)
        d.text((4, y0 + 2), "%s   %.3f -> %.3f   strips: around the start, around the end, end+start as looped" % (key, s, e), fill=(255, 255, 255), font=font)
        loop = np.concatenate([bit(e - span, e)[:n], bit(s, s + span)[:n]])
        for k, y in enumerate((bit(s - span, s + span), bit(e - span, e + span), loop)):
            f, z = spec(y.astype(np.float64), 1024, max(64, len(y) // cw))
            fr = np.geomspace(60, 14000, h - 34)
            q = 20 * np.log10(z[np.clip(np.searchsorted(f, fr), 0, len(f) - 1)] + 1e-6)
            q = np.clip((q - q.max() + 60) / 60, 0, 1)[::-1]
            im = look.cmap(q) if hasattr(look, "cmap") else np.stack([np.clip(q * 1.6, 0, 1), np.clip(q * 1.6 - 0.6, 0, 1), np.clip(0.4 * np.sin(q * 3), 0, 1)], axis=2)
            im = Image.fromarray((im * 255).astype(np.uint8) if im.dtype != np.uint8 else im).resize((cw, h - 34), Image.BILINEAR)
            img.paste(im, (0, y0 + 16 + k * h))
            o = onsets(y.astype(np.float64))
            o = np.convolve(o, np.hanning(15) / np.hanning(15).sum(), "same")
            o = o / (np.percentile(o, 99.7) + 1e-9)
            pts = [(int(i * cw / len(o)), y0 + 16 + k * h + h - 4 - int(np.clip(v, 0, 1) * 26)) for i, v in enumerate(o)]
            d.line(pts, fill=(110, 220, 130))
            d.line([(cw // 2, y0 + 16 + k * h), (cw // 2, y0 + 16 + k * h + h - 4)], fill=(255, 255, 255))
    img.save(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, *a = sys.argv[1:]
    if cmd == "table":
        keys = a or [os.path.basename(d)[6:] for d in sorted(glob.glob(os.path.join(dsp.DL, "music_*"))) if [f for f in os.listdir(d) if not f.endswith(".part")]]
        table(keys)
    elif cmd == "sheet":
        sheet(a[0], a[1:])
    elif cmd == "loops":
        x = stereo(a[0])
        print("%s %.1f s" % (a[0], len(x) / SR))
        for sc, s, e, rho in loops(a[0], float(a[1]) if len(a) > 1 else 40, 12, float(a[2]) if len(a) > 2 else 0, float(a[3]) if len(a) > 3 else None):
            print("  match %.3f   %7.3f -> %7.3f   (%5.1f s)   wave %.2f" % (sc, s, e, e - s, rho))
    elif cmd == "joinsheet":
        v = [float(i) for i in a[2:]]
        joinsheet(a[0], a[1], list(zip(v[::2], v[1::2])))
    elif cmd == "pairs":
        o = dict(i.split("=") for i in a[1:])
        r, bpm, b = pairs(a[0], float(o.get("min", 50)), float(o["bpm"]) if "bpm" in o else None, int(o.get("show", 10)), int(o.get("ctx", 12)), float(o.get("from", 0)), float(o["to"]) if "to" in o else None)
        gap = np.diff(b)
        print("%s  %.1f s  %.1f bpm  %d beats, gap %.0f ms +- %.0f" % (a[0], len(stereo(a[0])) / SR, 60 / np.median(gap), len(b), 1000 * np.median(gap), 1000 * np.std(gap[np.abs(gap - np.median(gap)) < 0.1])))
        for q, s, e, ms, w in r:
            print("  alike %.3f   %8.3f -> %8.3f   (%5.1f s)   beat stumbles %3.0f ms   wave %.2f" % (q, s, e, e - s, ms, w), flush=True)
    elif cmd == "biglag":
        for k in range(1, len(a) - 1, 2):
            d, q, q2 = biglag(a[0], float(a[k]), float(a[k + 1]))
            print("%-26s %9s -> %9s   end should move by %+4.0f ms   (match %.3f, next best %.3f)" % (a[0], a[k], a[k + 1], d * 1000, q, q2), flush=True)
    elif cmd == "place":
        for k in range(1, len(a) - 1, 2):
            s, e, lag, q, lag2, q2, clear, w = place(a[0], float(a[k]), float(a[k + 1]))
            print("%-18s %8s ->%8s  moved %+4.0f ms (beats agree %.2f)   now %.4f -> %.4f  %+3.0f ms (%.2f, clear by %.2f)  wave %.2f" % (a[0][:18], a[k], a[k + 1], lag, q, s, e, lag2, q2, clear, w), flush=True)


if __name__ == "__main__":
    main()
