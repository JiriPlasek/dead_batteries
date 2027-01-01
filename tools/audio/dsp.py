"""Small sound toolbox used by the build scripts. Everything is mono float32 at 44.1 kHz unless it says stereo."""
import glob
import hashlib
import os
import subprocess

import numpy as np
from numba import njit
from scipy import signal

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DL = os.path.join(ROOT, ".cache", "dl")
_main = os.path.join(ROOT, ".cache", "main_folder.txt")          # A copy made by tools/dev/adopt.sh reads the big packs where they are.
if not os.path.isdir(DL) and os.path.isfile(_main):
    DL = os.path.join(open(_main, encoding="utf-8").read().strip(), ".cache", "dl")
WORK = os.path.join(ROOT, ".cache", "audio_work")
os.makedirs(WORK, exist_ok=True)

used = set()  # source keys touched since the last clear, for the credits


# --- files ---------------------------------------------------------------------------------------------------------

def find(key):
    """Path of a source: a key from sonniss_list.txt, or "pack:name" for a file of an OpenGameArt pack."""
    if ":" in key and not os.path.isabs(key):
        pack, name = key.split(":", 1)
        hits = [p for p in glob.glob(os.path.join(DL, "oga_" + pack, "files", "**", "*"), recursive=True)
                if os.path.splitext(os.path.basename(p))[0].lower() == name.lower() and not os.path.basename(p).startswith("._")
                and os.path.splitext(p)[1].lower() in (".ogg", ".wav", ".flac", ".mp3")]
        if not hits:
            raise FileNotFoundError(key)
        return sorted(hits)[0]
    if os.path.exists(key):
        return key
    hits = [p for p in glob.glob(os.path.join(DL, "sonniss_*", key + ".*")) if not p.endswith(".part")]
    if not hits:
        raise FileNotFoundError(key)
    return hits[0]


def _channels(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of",
                          "csv=p=0", path], capture_output=True, text=True).stdout
    return int(out.strip().split("\n")[0].strip(",") or 1)


def decode(path):
    """All channels at 44.1 kHz, shape (n, ch)."""
    ch = _channels(path)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-map", "0:a:0", "-af",
                          "aresample=resampler=soxr:precision=28:osr=%d" % SR, "-f", "f32le", "-acodec", "pcm_f32le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    n = len(x) // ch
    return x[: n * ch].reshape(n, ch)


def _cache(path, tag):
    st = os.stat(path)
    h = hashlib.md5(("%s|%d|%d|%s" % (path, st.st_size, int(st.st_mtime), tag)).encode()).hexdigest()
    return os.path.join(WORK, h + ".npy")


def _save(path, x):
    """Several processes may decode the same file at once: write aside, then move into place."""
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "wb") as f:
        np.save(f, x)
    try:
        os.replace(tmp, path)
    except PermissionError:  # another process has it open, so it is already there
        os.remove(tmp)


def load(key, a=None, b=None, ch="auto"):
    """Mono audio of a source, optionally only seconds a..b. Spaced stereo pairs use the louder side, not the sum."""
    used.add(key)
    path = find(key)
    c = _cache(path, "mono-%s" % ch)
    if os.path.exists(c):
        x = np.load(c)
    else:
        m = decode(path)
        if m.shape[1] == 1:
            x = m[:, 0]
        elif isinstance(ch, int):
            x = m[:, ch]
        elif m.shape[1] == 2:
            l, r = m[:, 0], m[:, 1]
            el, er = float(np.dot(l, l)) + 1e-12, float(np.dot(r, r)) + 1e-12
            corr = float(np.dot(l, r)) / (el * er) ** 0.5
            x = (l + r) * 0.5 if corr > 0.6 else (l if el >= er else r)
        else:
            x = m[:, 0]
        x = np.ascontiguousarray(x, dtype=np.float32)
        x = x - np.mean(x)
        _save(c, x)
    i = int((a or 0) * SR)
    j = len(x) if b is None else int(b * SR)
    return x[i:j].astype(np.float32).copy()


def load_stereo(key, a=None, b=None):
    used.add(key)
    path = find(key)
    c = _cache(path, "stereo")
    if os.path.exists(c):
        x = np.load(c)
    else:
        m = decode(path)
        x = np.repeat(m, 2, axis=1) if m.shape[1] == 1 else m[:, :2]
        x = (x - x.mean(axis=0)).astype(np.float32)
        _save(c, x)
    i = int((a or 0) * SR)
    j = len(x) if b is None else int(b * SR)
    return x[i:j].copy()


# --- levels --------------------------------------------------------------------------------------------------------

def g(db):
    return 10.0 ** (db / 20.0)


def peak_db(x):
    return 20 * np.log10(float(np.max(np.abs(x))) + 1e-9)


def true_peak_db(x):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        return max(true_peak_db(x[:, i]) for i in range(x.shape[1]))
    return peak_db(signal.resample_poly(x, 4, 1))


def _k_sos(fs=SR):
    f0, G, Q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    K = np.tan(np.pi * f0 / fs)
    Vh = 10 ** (G / 20)
    Vb = Vh ** 0.4996667741545416
    a0 = 1 + K / Q + K * K
    s1 = [(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0, 1, 2 * (K * K - 1) / a0,
          (1 - K / Q + K * K) / a0]
    f0, Q = 38.13547087602444, 0.5003270373238773
    K = np.tan(np.pi * f0 / fs)
    a0 = 1 + K / Q + K * K
    s2 = [1, -2, 1, 1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    return np.array([s1, s2])


_KSOS = _k_sos()


def kpow(x, win=0.2):
    """K-weighted mean square in a sliding window (zero padded, so short sounds read quieter, as they do to an ear)."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        return kpow(x[:, 0], win) + kpow(x[:, 1], win)
    n = int(win * SR)
    y = signal.sosfilt(_KSOS, np.concatenate([x, np.zeros(n)])) ** 2
    c = np.concatenate([[0.0], np.cumsum(y)])
    lo = np.maximum(np.arange(len(y)) - n + 1, 0)
    return (c[np.arange(len(y)) + 1] - c[lo]) / n


def loud(x, win=0.2):
    """Loudest moment, in LUFS over `win` seconds."""
    return -0.691 + 10 * np.log10(float(np.max(kpow(x, win))) + 1e-12)


def loud_mean(x):
    """Average loudness of a steady sound (no gating)."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        p = sum(np.mean(signal.sosfilt(_KSOS, x[:, i]) ** 2) for i in range(2))
    else:
        p = np.mean(signal.sosfilt(_KSOS, x) ** 2)
    return -0.691 + 10 * np.log10(p + 1e-12)


@njit(cache=True)
def _limit(x, ceil, look, rel):
    n = len(x)
    out = np.empty(n)
    need = np.empty(n)
    for i in range(n):
        a = abs(x[i])
        need[i] = ceil / a if a > ceil else 1.0
    # running minimum over the look-ahead window, then smoothed
    env = 1.0
    gain = np.empty(n)
    for i in range(n):
        m = 1.0
        for j in range(i, min(n, i + look)):
            if need[j] < m:
                m = need[j]
        gain[i] = m
    for i in range(n):
        t = gain[i]
        if t < env:
            env += (t - env) * 0.12
            if env < t:
                env = t
        else:
            env += (t - env) * rel
        v = x[i] * env
        if v > ceil:
            v = ceil
        elif v < -ceil:
            v = -ceil
        out[i] = v
    return out


def limit(x, ceil_db=-1.0, look_ms=1.5, rel_ms=60.0):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        # one gain for both sides, so the picture does not wander
        m = np.max(np.abs(x), axis=1)
        gm = _limit(m, g(ceil_db), int(look_ms * SR / 1000), 1 - np.exp(-1 / (rel_ms * SR / 1000))) / np.maximum(m, 1e-9)
        return (x * gm[:, None]).astype(np.float32)
    return _limit(x, g(ceil_db), int(look_ms * SR / 1000), 1 - np.exp(-1 / (rel_ms * SR / 1000))).astype(np.float32)


@njit(cache=True)
def _comp(x, key, thr, ratio, ca, cr, knee):
    n = len(x)
    out = np.empty(n)
    e = 0.0
    for i in range(n):
        a = key[i]
        e += (a - e) * (ca if a > e else cr)
        lvl = 20 * np.log10(e + 1e-9)
        over = lvl - thr
        if over <= -knee:
            gr = 0.0
        elif over < knee:
            gr = (1 - 1 / ratio) * (over + knee) ** 2 / (4 * knee)
        else:
            gr = (1 - 1 / ratio) * over
        out[i] = x[i] * 10 ** (-gr / 20)
    return out


def comp(x, thr=-20.0, ratio=3.0, att_ms=5.0, rel_ms=80.0, knee=6.0):
    """Feed-forward compressor; the threshold is relative to a peak of 0 dBFS after peak normalising."""
    x = np.asarray(x, dtype=np.float64)
    p = np.max(np.abs(x)) + 1e-9
    y = x / p
    return (_comp(y, np.abs(y), thr, ratio, 1 - np.exp(-1 / (att_ms * SR / 1000)), 1 - np.exp(-1 / (rel_ms * SR / 1000)), knee)
            * p).astype(np.float32)


def level(x, lufs, ceil_db=-1.0, max_limit_db=6.0, win=0.2, steady=False):
    """Bring a sound to a loudness, limiting peaks. Limiting deeper than max_limit_db is refused: it stays quieter."""
    cur = loud_mean(x) if steady else loud(x, win)
    gain = lufs - cur
    over = peak_db(x) + gain - ceil_db
    if over > max_limit_db:
        gain -= over - max_limit_db
    y = np.asarray(x, dtype=np.float64) * g(gain)
    return limit(y, ceil_db) if np.max(np.abs(y)) > g(ceil_db) else y.astype(np.float32)


def norm(x, db=-1.0):
    return (x * (g(db) / (np.max(np.abs(x)) + 1e-9))).astype(np.float32)


# --- filters -------------------------------------------------------------------------------------------------------

def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, "highpass", fs=SR, output="sos"), x, axis=0).astype(np.float32)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, min(f, SR * 0.49), "lowpass", fs=SR, output="sos"), x, axis=0).astype(np.float32)


def bp(x, lo, hi, order=2):
    return hp(lp(x, hi, order), lo, order)


def _biquad(x, b, a):
    return signal.sosfilt(np.array([[b[0] / a[0], b[1] / a[0], b[2] / a[0], 1.0, a[1] / a[0], a[2] / a[0]]]), x, axis=0).astype(np.float32)


def bell(x, f, db, q=1.0):
    A = 10 ** (db / 40)
    w = 2 * np.pi * f / SR
    al = np.sin(w) / (2 * q)
    c = np.cos(w)
    return _biquad(x, [1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A])


def shelf(x, f, db, high=True, s=0.8):
    A = 10 ** (db / 40)
    w = 2 * np.pi * f / SR
    c = np.cos(w) * (1 if high else -1)
    al = np.sin(w) / 2 * np.sqrt((A + 1 / A) * (1 / s - 1) + 2)
    r = 2 * np.sqrt(A) * al
    sg = 1 if high else -1
    b = [A * ((A + 1) + (A - 1) * c + r), -2 * A * sg * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - r)]
    a = [(A + 1) - (A - 1) * c + r, 2 * sg * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - r]
    return _biquad(x, b, a)


def sat(x, drive_db=6.0, asym=0.0):
    """Soft clipping, oversampled so it does not alias; output peak equals input peak."""
    p = np.max(np.abs(x)) + 1e-9
    y = signal.resample_poly(np.asarray(x, dtype=np.float64) / p, 4, 1) * g(drive_db)
    y = np.tanh(y + asym) - np.tanh(asym)
    y = signal.resample_poly(y, 1, 4)[: len(x)]
    return (y / (np.max(np.abs(y)) + 1e-9) * p).astype(np.float32)


# --- time ----------------------------------------------------------------------------------------------------------

def rate(x, f):
    """Play faster (f > 1) or slower, like a tape: pitch and length move together."""
    if abs(f - 1) < 1e-4:
        return np.asarray(x, dtype=np.float32)
    from fractions import Fraction
    q = Fraction(1.0 / f).limit_denominator(400)
    return signal.resample_poly(np.asarray(x, dtype=np.float64), q.numerator, q.denominator, axis=0).astype(np.float32)


def semi(n):
    return 2.0 ** (n / 12.0)


def stretch(x, length=1.0, pitch=1.0, opts="transients=crisp:pitchq=quality"):
    """Change length (factor) and pitch (factor) separately with Rubber Band."""
    x = np.asarray(x, dtype=np.float32)
    ch = 1 if x.ndim == 1 else 2
    pad = np.zeros((int(0.2 * SR),) if ch == 1 else (int(0.2 * SR), 2), dtype=np.float32)
    y = np.concatenate([x, pad])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", "-", "-af",
                          "rubberband=tempo=%.6f:pitch=%.6f:%s" % (1.0 / length, pitch, opts), "-f", "f32le", "-"],
                         input=y.tobytes(), capture_output=True)
    out = np.frombuffer(raw.stdout, dtype=np.float32)
    if raw.returncode or len(out) == 0:
        raise RuntimeError(raw.stderr.decode(errors="replace"))
    out = out.reshape(-1, 2) if ch == 2 else out
    return out[: int(len(x) * length)].copy()


def fade(x, in_ms=0.0, out_ms=10.0, curve=1.0):
    x = np.array(x, dtype=np.float32)
    n = min(int(in_ms * SR / 1000), len(x))
    if n > 1:
        w = np.sin(np.linspace(0, np.pi / 2, n)) ** (2 if curve == 1.0 else curve)
        x[:n] *= (w if x.ndim == 1 else w[:, None]).astype(np.float32)
    n = min(int(out_ms * SR / 1000), len(x))
    if n > 1:
        w = np.cos(np.linspace(0, np.pi / 2, n)) ** (2 if curve == 1.0 else curve)
        x[-n:] *= (w if x.ndim == 1 else w[:, None]).astype(np.float32)
    return x


def env_db(x, ms=5.0):
    n = max(1, int(ms * SR / 1000))
    p = np.convolve(np.asarray(x, dtype=np.float64) ** 2, np.ones(n) / n, "same")
    return 10 * np.log10(p + 1e-14)


def trim(x, start_db=-32.0, end_db=-48.0, pre_ms=1.5, post_ms=20.0):
    """Cut to just before the first loud sample and to where it has died away; levels are relative to the peak."""
    p = np.max(np.abs(x)) + 1e-12
    hot = np.flatnonzero(np.abs(x) > p * g(start_db))
    a = max(0, hot[0] - int(pre_ms * SR / 1000)) if len(hot) else 0
    e = env_db(x, 10.0)
    hot = np.flatnonzero(e > np.max(e) + end_db)
    b = min(len(x), (hot[-1] if len(hot) else len(x)) + int(post_ms * SR / 1000))
    return np.array(x[a:b], dtype=np.float32)


def onsets(x, rise_db=9.0, gap_ms=90.0, floor_db=-36.0):
    """Start times (s) of separate hits."""
    e = env_db(x, 4.0)
    top = np.max(e)
    slow = env_db(x, 60.0)
    lag = int(0.03 * SR)
    base = np.concatenate([np.full(lag, -140.0), slow[:-lag]])
    hot = np.flatnonzero((e > top + floor_db) & (e > base + rise_db))
    out = []
    for i in hot:
        if not out or i - last > gap_ms * SR / 1000:
            out.append(i / SR)
        last = i
    return out


def events(x, floor_db=-34.0, gap_ms=180.0, min_ms=30.0):
    """(start, end) in seconds of stretches that stand out of the silence between takes."""
    e = env_db(x, 12.0)
    hot = e > np.max(e) + floor_db
    idx = np.flatnonzero(hot)
    out = []
    if not len(idx):
        return out
    s = last = idx[0]
    for i in idx[1:]:
        if i - last > gap_ms * SR / 1000:
            out.append((s / SR, last / SR))
            s = i
        last = i
    out.append((s / SR, last / SR))
    return [(a, b) for a, b in out if b - a >= min_ms / 1000]


def pad(x, n):
    return np.pad(x, (0, n - len(x))) if len(x) < n else x


def mix(*layers):
    """Sum of (signal, start seconds, gain dB)."""
    n = max(int(t * SR) + len(s) for s, t, _ in layers)
    out = np.zeros(n, dtype=np.float64)
    for s, t, d in layers:
        i = int(t * SR)
        out[i:i + len(s)] += np.asarray(s, dtype=np.float64) * g(d)
    return out.astype(np.float32)


def cat(*parts):
    return np.concatenate([np.asarray(p, dtype=np.float32) for p in parts])


def silence(sec):
    return np.zeros(int(sec * SR), dtype=np.float32)


# --- loops ---------------------------------------------------------------------------------------------------------

def loop(x, xfade=0.25, corr=True):
    """Seamless loop: the end is faded into the start. For tonal sounds the overlap is moved to where the waves agree."""
    x = np.asarray(x, dtype=np.float64)
    n = int(xfade * SR)
    if corr and x.ndim == 1:
        # slide the end by up to 30 ms to find the best match with the head
        head = x[:n]
        best, bi = -2.0, 0
        r = min(int(0.03 * SR), (len(x) - 2 * n) // 2)
        hn = np.sqrt(np.dot(head, head)) + 1e-12
        for s in range(0, max(r, 1), 2):
            t = x[len(x) - n - s: len(x) - s]
            c = np.dot(head, t) / (hn * (np.sqrt(np.dot(t, t)) + 1e-12))
            if c > best:
                best, bi = c, s
        x = x[: len(x) - bi]
        rho = max(0.0, best)
    else:
        rho = 0.0
    t = (np.arange(n) + 0.5) / n
    a = np.sin(t * np.pi / 2)
    b = np.cos(t * np.pi / 2)
    k = 1 / np.sqrt(1 + 2 * rho * a * b)  # constant power for whatever correlation the two ends have
    a, b = a * k, b * k
    if x.ndim == 2:
        a, b = a[:, None], b[:, None]
    body = x[:-n].copy()
    body[:n] = x[:n] * a + x[-n:] * b
    return body.astype(np.float32)


def texture(x, sec, grain=0.3, seed=1, lap=3):
    """Endless version of a noisy sound (gravel, fire, skids): short overlapping pieces from random places, laid round
    in a circle so the result loops exactly and does not repeat every second."""
    x = np.asarray(x, dtype=np.float64)
    n = int(round(sec * SR))
    k = int(grain * SR)
    if len(x) < k + 10:
        raise ValueError("source shorter than a grain")
    count = max(4, int(round(n / k * lap)))
    r = rng(seed)
    w = np.sin(np.linspace(0, np.pi, k)) ** 2
    out = np.zeros(n)
    last = -k
    for i in range(count):
        for _ in range(20):
            a = int(r.integers(0, len(x) - k))
            if abs(a - last) > k * 0.4 or len(x) < 3 * k:
                break
        last = a
        at_ = int(round(i * n / count + r.uniform(-0.15, 0.15) * n / count))
        idx = (at_ + np.arange(k)) % n
        out[idx] += x[a:a + k] * w
    return (out / np.sqrt(np.sum(w ** 2) * count / n)).astype(np.float32)


def even(x, win=0.4, amount=1.0, stereo_link=True):
    """Ride the level so a loop does not pump: divides by the slow envelope."""
    x = np.asarray(x, dtype=np.float64)
    m = x if x.ndim == 1 else np.sqrt(np.mean(x ** 2, axis=1))
    n = int(win * SR)
    w = np.hanning(n)
    w /= w.sum()
    e = np.sqrt(signal.fftconvolve(np.pad(m ** 2, n, mode="reflect"), w, "same")[n:-n] + 1e-14)
    k = (np.sqrt(np.mean(e ** 2)) / e) ** amount
    return (x * (k if x.ndim == 1 else k[:, None])).astype(np.float32)


def seam(x):
    """How much a loop's join stands out: jump at the wrap against normal sample steps, and level step in dB."""
    m = x if x.ndim == 1 else x[:, 0]
    d = np.abs(np.diff(m))
    jump = abs(float(m[0]) - float(m[-1])) / (np.percentile(d, 99) + 1e-9)
    n = int(0.03 * SR)
    lv = 10 * np.log10((np.mean(m[:n] ** 2) + 1e-12) / (np.mean(m[-n:] ** 2) + 1e-12))
    return jump, lv


# --- making sound --------------------------------------------------------------------------------------------------

def rng(seed):
    return np.random.default_rng(seed)


def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def noise(sec, seed=0, color=0.0):
    """White (0), pink (1) or brown (2) noise, about unit RMS."""
    n = int(sec * SR)
    r = rng(seed).standard_normal(n)
    if color:
        f = np.fft.rfft(r)
        k = np.arange(len(f), dtype=np.float64)
        k[0] = 1
        r = np.fft.irfft(f * k ** (-color / 2), n)
    return (r / (np.std(r) + 1e-12)).astype(np.float32)


def loop_noise(n, seed, lo, hi, tilt=0.0):
    """Noise of exactly n samples that loops perfectly, limited to a band; tilt in dB per octave."""
    f = np.fft.rfftfreq(n, 1 / SR)
    r = rng(seed)
    mag = np.zeros(len(f))
    m = (f >= lo) & (f <= hi)
    mag[m] = (f[m] / max(lo, 1.0)) ** (tilt / 6.02)
    # soft edges
    mag *= 1 / np.sqrt(1 + (np.maximum(f, 1e-3) / hi) ** 12)
    ph = r.uniform(0, 2 * np.pi, len(f))
    a = r.rayleigh(1.0, len(f))
    x = np.fft.irfft(mag * a * np.exp(1j * ph), n)
    return (x / (np.std(x) + 1e-12)).astype(np.float32)


def adsr(n, a, d, s=0.0, r=0.0, hold=0.0):
    """Simple attack/hold/decay envelope; times in seconds, decay is exponential towards s."""
    t = np.arange(n) / SR
    e = np.minimum(t / max(a, 1e-4), 1.0)
    td = np.maximum(t - a - hold, 0)
    e = e * (s + (1 - s) * np.exp(-td / max(d, 1e-4)))
    if r:
        k = int(r * SR)
        e[-k:] *= np.linspace(1, 0, k) ** 2
    return e


def sweep(f0, f1, sec, curve=1.0):
    """Sine that glides from f0 to f1 Hz exponentially."""
    t = np.linspace(0, 1, int(sec * SR)) ** curve
    f = f0 * (f1 / f0) ** t
    return np.sin(2 * np.pi * np.cumsum(f) / SR).astype(np.float32)


def thump(f0=120, f1=45, sec=0.35, decay=0.09, click=0.0):
    """The low push of an impact: a sine that drops in pitch and dies quickly."""
    n = int(sec * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.03)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / decay)
    x *= np.minimum(t / 0.0015, 1.0)
    if click:
        x[: int(0.002 * SR)] += click * np.hanning(int(0.002 * SR))
    return fade(x, 0, 30)


def bell_tone(f, sec, partials, decay, seed=0, attack=0.001):
    """Struck tone: partials are (ratio, amplitude, decay factor)."""
    n = int(sec * SR)
    t = np.arange(n) / SR
    r = rng(seed)
    x = np.zeros(n)
    for ratio, amp, df in partials:
        if f * ratio > SR * 0.45:
            continue
        x += amp * np.sin(2 * np.pi * f * ratio * t + r.uniform(0, 0.4)) * np.exp(-t / (decay * df))
    x *= np.minimum(t / attack, 1.0)
    return fade(x, 0, 25)


_irs = {}


def ir(kind="room", seed=5):
    """Synthetic impulse responses: decaying coloured noise with a few early reflections. Direct sound not included."""
    if (kind, seed) in _irs:
        return _irs[(kind, seed)]
    # length, decay time to -60 dB, low-pass at the start, low-pass at the end, high-pass, pre-delay ms, early count, spread ms
    p = {"tiny": (0.12, 0.10, 7000, 3500, 200, 1, 6, 9), "room": (0.5, 0.42, 6500, 2500, 140, 5, 10, 26),
         "concrete": (0.9, 0.75, 7500, 2800, 160, 7, 12, 38), "hall": (2.2, 1.9, 6000, 1800, 120, 18, 14, 70),
         "outdoor": (1.8, 1.5, 3500, 700, 90, 35, 9, 260), "canyon": (3.2, 2.8, 3000, 600, 70, 60, 9, 520),
         "metal": (0.8, 0.7, 11000, 6000, 350, 2, 14, 18), "big": (4.0, 3.6, 4500, 900, 60, 28, 16, 120)}[kind]
    sec, rt, l0, l1, hpf, pre, ne, spread = p
    n = int(sec * SR)
    r = rng(seed)
    w = r.standard_normal(n)
    t = np.arange(n) / SR
    bright = signal.sosfilt(signal.butter(1, l0, fs=SR, output="sos"), w)
    dark = signal.sosfilt(signal.butter(2, l1, fs=SR, output="sos"), w) * 1.6
    m = np.clip(t / (rt * 0.6), 0, 1)
    h = (bright * (1 - m) + dark * m) * 10 ** (-3 * t / rt)
    h *= np.minimum(t / (spread / 1000), 1) ** 0.5
    for _ in range(ne):
        i = int(r.uniform(0.15, 1) * spread * SR / 1000)
        h[i] += r.choice([-1, 1]) * r.uniform(4, 9) * np.exp(-i / SR / rt * 4)
    h = signal.sosfilt(signal.butter(2, hpf, "highpass", fs=SR, output="sos"), h)
    h = np.concatenate([np.zeros(int(pre * SR / 1000)), h])
    h = (h / np.sqrt(np.sum(h ** 2))).astype(np.float32)
    _irs[(kind, seed)] = h
    return h


def reverb(x, kind="room", wet_db=-12.0, tail=True, seed=5):
    h = ir(kind, seed)
    w = signal.fftconvolve(np.asarray(x, dtype=np.float64), h)
    n = len(w) if tail else len(x)
    out = np.zeros(n)
    out[: min(len(x), n)] += x[:n]
    out += w[:n] * g(wet_db)
    return out.astype(np.float32)


def shape(x, attack_db=0.0, sustain_db=0.0, fast_ms=2.0, slow_ms=40.0):
    """Transient shaper: lifts or softens the start of hits and their tails separately."""
    a = np.abs(np.asarray(x, dtype=np.float64))
    f = signal.lfilter([1 - np.exp(-1 / (fast_ms * SR / 1000))], [1, -np.exp(-1 / (fast_ms * SR / 1000))], a)
    s = signal.lfilter([1 - np.exp(-1 / (slow_ms * SR / 1000))], [1, -np.exp(-1 / (slow_ms * SR / 1000))], a)
    d = np.clip((f - s) / (f + s + 1e-9), -1, 1)
    gain = attack_db * np.maximum(d, 0) + sustain_db * np.maximum(-d, 0)
    return (x * 10 ** (gain / 20)).astype(np.float32)


def pitch_env(x, factors, times):
    """Varispeed playback along a curve: factor 1 is normal, 2 an octave up. times are output seconds."""
    x = np.asarray(x, dtype=np.float64)
    total = times[-1]
    t = np.arange(int(total * SR)) / SR
    sp = np.interp(t, times, factors)
    pos = np.cumsum(sp) - sp[0]
    pos = pos[pos < len(x) - 1]
    i = pos.astype(int)
    fr = pos - i
    xm1 = x[np.maximum(i - 1, 0)]
    x0 = x[i]
    x1 = x[np.minimum(i + 1, len(x) - 1)]
    x2 = x[np.minimum(i + 2, len(x) - 1)]
    c = (x1 - xm1) * 0.5
    v = x0 - x1
    w = c + v
    a = w + v + (x2 - x0) * 0.5
    return ((((a * fr - (w + a)) * fr + c) * fr) + x0).astype(np.float32)


# --- writing -------------------------------------------------------------------------------------------------------

def write_wav(path, x):
    import soundfile as sf
    os.makedirs(os.path.dirname(path), exist_ok=True)
    y = np.asarray(x, dtype=np.float64)
    y = y + (rng(1).random(y.shape) - rng(2).random(y.shape)) / 32768.0  # dither
    sf.write(path, np.clip(y, -1, 1), SR, subtype="PCM_16")


def write_ogg(path, x, q=5.0, meta=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    x = np.asarray(x, dtype=np.float32)
    ch = 1 if x.ndim == 1 else x.shape[1]
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", "-",
                        "-map_metadata", "-1", "-fflags", "+bitexact", "-c:a", "libvorbis", "-q:a", str(q), path],
                       input=x.tobytes(), capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode(errors="replace"))
