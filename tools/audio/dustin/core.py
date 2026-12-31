"""The workbench for Dustin's track: files, a cache, filters that move, clippers that do not alias, oscillators, envelopes, rooms.
Everything is float64 or float32 at 44.1 kHz; mono is (n,), stereo is (n, 2). Nothing here ever touches the sound card."""
import hashlib
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DL = os.path.join(ROOT, ".cache", "dl")
WORK = os.path.join(ROOT, ".cache", "audio_work", "dustin")
KEEP = os.path.join(WORK, "keep")
os.makedirs(KEEP, exist_ok=True)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(WORK, "numba"))

from numba import njit  # noqa: E402
from scipy import signal  # noqa: E402

SR = 44100
G1 = 48.99942949771866                       # equal temperament, A4 = 440


def calm():
    """Below normal priority, so that whoever sits at this PC does not notice."""
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)
    except Exception:  # noqa: BLE001
        pass


calm()
sys.dont_write_bytecode = True


# --- files -------------------------------------------------------------------------------------------------------------

def tag(*key):
    h = hashlib.blake2b(digest_size=12)
    for k in key:
        h.update(k.tobytes() if isinstance(k, np.ndarray) else repr(k).encode())
        h.update(b"|")
    return h.hexdigest()


_mem = {}


def keep(name, key, make, disk=True):
    """Slow things are made once. name and key together say what it is; raise a number in the key when the recipe changes."""
    t = name + "_" + tag(name, key)
    if t in _mem:
        return _mem[t]
    p = os.path.join(KEEP, t + ".npy")
    if disk and os.path.exists(p):
        x = np.load(p)
    else:
        x = np.asarray(make(), dtype=np.float32)
        if disk:
            q = "%s.%d.tmp" % (p, os.getpid())
            with open(q, "wb") as f:
                np.save(f, x)
            os.replace(q, p)
    _mem[t] = x
    return x


def forget():
    _mem.clear()


def rng(seed):
    return np.random.default_rng(seed)


# --- levels ------------------------------------------------------------------------------------------------------------

def g(db):
    return 10.0 ** (np.asarray(db) / 20.0) if np.ndim(db) else 10.0 ** (db / 20.0)


def db(v):
    return 20.0 * np.log10(np.abs(v) + 1e-12)


def peak(x):
    return float(np.max(np.abs(x))) if len(x) else 0.0


def norm(x, to=1.0):
    return x * (to / (peak(x) + 1e-12))


def rms(x):
    """Of the parts that are not silence."""
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    k = m > 0.02 * (m.max() + 1e-12)
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64)[k] ** 2)) + 1e-12) if k.any() else 1e-12


def unit(x):
    return x / rms(x)


def stereo(x):
    return np.stack([x, x], axis=1) if x.ndim == 1 else x


def mono(x):
    return x if x.ndim == 1 else x.mean(axis=1)


def _ksos(fs=SR):
    f0, gg, q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    k = np.tan(np.pi * f0 / fs)
    vh = 10 ** (gg / 20)
    vb = vh ** 0.4996667741545416
    a0 = 1 + k / q + k * k
    s1 = [(vh + vb * k / q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0, 1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0]
    f0, q = 38.13547087602444, 0.5003270373238773
    k = np.tan(np.pi * f0 / fs)
    a0 = 1 + k / q + k * k
    return np.array([s1, [1, -2, 1, 1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0]])


KSOS = _ksos()


def blocks(x, win=0.4, hop=0.1):
    """K-weighted power of overlapping blocks (ITU BS.1770)."""
    y = stereo(np.asarray(x, dtype=np.float64))
    y = signal.sosfilt(KSOS, y, axis=0)
    c = np.concatenate([[0.0], np.cumsum((y ** 2).sum(axis=1))])
    w, h = int(win * SR), int(hop * SR)
    if len(y) <= w:
        return np.array([c[-1] / w])
    i = np.arange(0, len(y) - w + 1, h)
    return (c[i + w] - c[i]) / w


def lufs(x, win=0.4):
    """Integrated loudness with the usual two gates."""
    p = blocks(x, win, win / 4)
    v = -0.691 + 10 * np.log10(p + 1e-15)
    a = p[v > -70]
    if not len(a):
        return -99.0
    rel = -0.691 + 10 * np.log10(a.mean()) - 10
    b = p[v > max(rel, -70)]
    return float(-0.691 + 10 * np.log10(b.mean() + 1e-15))


def true_peak(x):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        return max(true_peak(x[:, i]) for i in range(x.shape[1]))
    m = 0.0
    for a in range(0, len(x), 1 << 19):
        m = max(m, float(np.abs(signal.resample_poly(x[max(0, a - 64): a + (1 << 19) + 64], 4, 1)).max()))
    return 20 * np.log10(m + 1e-12)


# --- filters that stand still ---------------------------------------------------------------------------------------------

def sos(kind, f, a, q=0.7, fs=SR):
    """kind: bell, low, high (shelves; a = dB), lp, hp (a = order), bp (a unused), notch."""
    if kind in ("lp", "hp"):
        return signal.butter(a, min(f, fs * 0.49), "lowpass" if kind == "lp" else "highpass", fs=fs, output="sos")
    A, w = 10 ** ((a or 0) / 40), 2 * np.pi * min(f, fs * 0.49) / fs
    c, s = np.cos(w), np.sin(w)
    if kind == "bell":
        al = s / (2 * q)
        b, d = [1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A]
    elif kind == "bp":
        al = s / (2 * q)
        b, d = [al, 0, -al], [1 + al, -2 * c, 1 - al]
    elif kind == "notch":
        al = s / (2 * q)
        b, d = [1, -2 * c, 1], [1 + al, -2 * c, 1 - al]
    else:
        r, k = 2 * np.sqrt(A) * s / 2 * np.sqrt(2.0), 1 if kind == "high" else -1
        b = [A * ((A + 1) + k * (A - 1) * c + r), -2 * k * A * ((A - 1) + k * (A + 1) * c), A * ((A + 1) + k * (A - 1) * c - r)]
        d = [(A + 1) - k * (A - 1) * c + r, 2 * k * ((A - 1) - k * (A + 1) * c), (A + 1) - k * (A - 1) * c - r]
    return np.array([[b[0] / d[0], b[1] / d[0], b[2] / d[0], 1.0, d[1] / d[0], d[2] / d[0]]])


def eq(x, *bands, fs=SR):
    """bands: ("bell", Hz, dB, q), ("low", Hz, dB), ("high", Hz, dB), ("lp" or "hp", Hz, order), ("bp", Hz, 0, q)."""
    if not bands:
        return x
    return signal.sosfilt(np.concatenate([sos(b[0], b[1], b[2], *(b[3:4]), fs=fs) for b in bands]), x, axis=0)


def lp0(x, f, order=2, fs=SR):
    """Low-pass without any delay (forwards and backwards)."""
    return signal.sosfiltfilt(signal.butter(order, f, "lowpass", fs=fs, output="sos"), x, axis=0)


def hp0(x, f, order=2, fs=SR):
    return signal.sosfiltfilt(signal.butter(order, f, "highpass", fs=fs, output="sos"), x, axis=0)


def tilt(x, db_per_oct, pivot=1000.0, lo=40.0, hi=16000.0):
    """Turns the whole spectrum around one point, without touching the phase."""
    n = len(x)
    m = signal.fftconvolve
    k = 2048
    f = np.fft.rfftfreq(k, 1 / SR)
    h = 10 ** (db_per_oct * np.log2(np.clip(f, lo, hi) / pivot) / 20)
    h = np.roll(np.fft.irfft(h), k // 2) * np.hanning(k)
    y = m(x, h if x.ndim == 1 else h[:, None], axes=0)
    return y[k // 2: k // 2 + n]


# --- filters that move -----------------------------------------------------------------------------------------------------

@njit(cache=True, fastmath=True)
def _svf(x, gg, kk, mode, out):
    for c in range(x.shape[1]):
        a1 = a2 = 0.0
        for i in range(x.shape[0]):
            w = gg[i]
            k = kk[i]
            d = 1.0 / (1.0 + w * (w + k))
            hi = (x[i, c] - (w + k) * a1 - a2) * d
            v1 = w * hi
            band = v1 + a1
            a1 = band + v1
            v2 = w * band
            lo = v2 + a2
            a2 = lo + v2
            if mode == 0:
                out[i, c] = lo
            elif mode == 1:
                out[i, c] = band * k
            elif mode == 2:
                out[i, c] = hi
            else:
                out[i, c] = lo + hi


def sweep(x, f, q=0.7, mode="lp", fs=SR):
    """State variable filter; f (Hz) and q may be curves with one value per sample. mode: lp, bp (peak 1), hp, notch."""
    x = np.asarray(x, dtype=np.float64)
    m = x[:, None] if x.ndim == 1 else x
    n = len(m)
    w = np.tan(np.pi * np.clip(np.broadcast_to(np.asarray(f, dtype=np.float64), n), 5.0, fs * 0.47) / fs)
    k = 1.0 / np.broadcast_to(np.asarray(q, dtype=np.float64), n)
    out = np.empty(m.shape)
    _svf(np.ascontiguousarray(m), np.ascontiguousarray(w), np.ascontiguousarray(k), {"lp": 0, "bp": 1, "hp": 2, "notch": 3}[mode], out)
    return out[:, 0] if x.ndim == 1 else out


@njit(cache=True, fastmath=True)
def _bellmove(x, gg, kk, aa, out):
    """Peaking filter with a moving gain: x + (A^2 - 1) * k * band."""
    for c in range(x.shape[1]):
        a1 = a2 = 0.0
        for i in range(x.shape[0]):
            A = aa[i]
            w = gg[i]
            k = kk[i] / A
            d = 1.0 / (1.0 + w * (w + k))
            hi = (x[i, c] - (w + k) * a1 - a2) * d
            v1 = w * hi
            band = v1 + a1
            a1 = band + v1
            v2 = w * band
            lo = v2 + a2
            a2 = lo + v2
            out[i, c] = x[i, c] + (A * A - 1.0) * k * band


def bell(x, f, gain_db, q=1.0, fs=SR):
    """Moving peak or dip; f, gain_db and q may be curves."""
    x = np.asarray(x, dtype=np.float64)
    m = x[:, None] if x.ndim == 1 else x
    n = len(m)
    w = np.tan(np.pi * np.clip(np.broadcast_to(np.asarray(f, dtype=np.float64), n), 5.0, fs * 0.47) / fs)
    k = 1.0 / np.broadcast_to(np.asarray(q, dtype=np.float64), n)
    a = 10 ** (np.broadcast_to(np.asarray(gain_db, dtype=np.float64), n) / 40)
    out = np.empty(m.shape)
    _bellmove(np.ascontiguousarray(m), np.ascontiguousarray(w), np.ascontiguousarray(k), np.ascontiguousarray(a), out)
    return out[:, 0] if x.ndim == 1 else out


VOWELS = {"a": (730, 1090, 2440), "e": (530, 1840, 2480), "i": (270, 2290, 3010), "o": (570, 840, 2410), "u": (300, 870, 2240), "y": (240, 1900, 2500), "ae": (660, 1720, 2410), "er": (490, 1350, 1690)}


def mouth(x, path, q=6.0, mix=1.0, shift=1.0, fs=SR, gains=(1.0, 0.8, 0.45)):
    """Three resonances that wander from vowel to vowel. path: [(position 0..1, vowel), ...]."""
    n = len(x)
    u = np.linspace(0, 1, n)
    p = [a for a, _ in path]
    y = np.zeros_like(np.asarray(x, dtype=np.float64))
    for k in range(3):
        f = np.exp(np.interp(u, p, [np.log(VOWELS[v][k] * shift) for _, v in path]))
        y = y + gains[k] * sweep(x, f, q * (1 + 0.35 * k), "bp", fs)
    return mix * y + (1 - mix) * x


# --- making things louder than they are ---------------------------------------------------------------------------------------

def soft(x, drive=0.0, bias=0.0, hard=2.0):
    """hard = 2 rounds softly like a valve, 8 is close to a flat cut. Peak level 1."""
    v = x * g(drive) + bias
    f = v / (1 + np.abs(v) ** hard) ** (1 / hard)
    return f - bias / (1 + abs(bias) ** hard) ** (1 / hard) if bias else f


def fold(x, amount):
    """Folds the wave back over itself instead of cutting it."""
    return np.sin(np.asarray(amount) * x)


def up(x, k):
    return signal.resample_poly(np.asarray(x, dtype=np.float64), k, 1, axis=0, window=("kaiser", 8.0)) if k > 1 else np.asarray(x, dtype=np.float64)


def down(x, k):
    return signal.resample_poly(x, 1, k, axis=0, window=("kaiser", 9.0)) if k > 1 else x


def drive(x, amount=6.0, bias=0.0, hard=2.0, k=4, pre=(), post=(), keep_level=True):
    """Clipper with the filters around it, calculated at k times the rate."""
    n = len(x)
    r = rms(x)
    y = up(x / (r * 3.0), k)
    if pre:
        y = eq(y, *pre, fs=SR * k)
    y = soft(y, amount, bias, hard)
    if post:
        y = eq(y, *post, fs=SR * k)
    y = down(y, k)[:n]
    y = y - y.mean(axis=0) if bias else y
    return y / rms(y) * r if keep_level else y


@njit(cache=True)
def _comp(key, thr, slope, knee, ca, cr, out):
    e = 0.0
    for i in range(len(key)):
        a = key[i]
        e += (a - e) * (ca if a > e else cr)
        v = 20 * np.log10(e + 1e-9) - thr
        if v <= -knee:
            r = 0.0
        elif v < knee:
            r = slope * (v + knee) ** 2 / (4 * knee)
        else:
            r = slope * v
        out[i] = 10 ** (-r / 20)


def comp(x, thr=-20.0, ratio=4.0, att=3.0, rel=90.0, knee=4.0, key=None, wet=1.0):
    """Compressor, both sides move together. thr is relative to the RMS of the sound (0 = RMS)."""
    x = np.asarray(x, dtype=np.float64)
    k = np.abs(x if key is None else key)
    k = k if k.ndim == 1 else k.max(axis=1)
    k = k / (rms(k) + 1e-12)
    out = np.empty(len(x))
    _comp(k, float(thr), 1 - 1 / ratio, knee, 1 - np.exp(-1 / (att * SR / 1000)), 1 - np.exp(-1 / (rel * SR / 1000)), out)
    out = 1 - wet + wet * out
    return x * (out if x.ndim == 1 else out[:, None])


# --- shapes -------------------------------------------------------------------------------------------------------------------

def ease(n):
    return 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, max(int(n), 1)))


def ends(x, a_ms=1.0, b_ms=8.0):
    """Round corners at both ends, against clicks."""
    x = np.array(x, dtype=np.float64)
    a, b = min(int(a_ms * SR / 1000), len(x)), min(int(b_ms * SR / 1000), len(x))
    if a > 1:
        w = ease(a)
        x[:a] *= w if x.ndim == 1 else w[:, None]
    if b > 1:
        w = ease(b)[::-1]
        x[-b:] *= w if x.ndim == 1 else w[:, None]
    return x


def line(n, *pts):
    """Straight lines between (position 0..1, value)."""
    return np.interp(np.linspace(0, 1, n), [p for p, _ in pts], [v for _, v in pts])


def glide(n, *pts):
    """The same for frequencies: straight in octaves."""
    return np.exp(np.interp(np.linspace(0, 1, n), [p for p, _ in pts], [np.log(v) for _, v in pts]))


def fit(x, n):
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros((n - len(x),) + x.shape[1:], dtype=x.dtype)])


def lay(*parts):
    """Sum of (sound, start in seconds, dB)."""
    parts = [p if len(p) == 3 else (*p, 0.0) for p in parts]
    st = any(p[0].ndim == 2 for p in parts)
    n = max(int(round(t * SR)) + len(x) for x, t, _ in parts)
    out = np.zeros((n, 2) if st else n)
    for x, t, d in parts:
        i = int(round(t * SR))
        out[i: i + len(x)] += (stereo(x) if st else x) * g(d)
    return out


def pan(x, p):
    """-1 left, 1 right, equal power."""
    th = (np.asarray(p) + 1) * np.pi / 4
    l, r = np.cos(th) * np.sqrt(2), np.sin(th) * np.sqrt(2)
    if x.ndim == 1:
        return np.stack([x * l, x * r], axis=1)
    return np.stack([x[:, 0] * l, x[:, 1] * r], axis=1)


def width(x, amount):
    m, s = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2 * amount
    return np.stack([m + s, m - s], axis=1)


def mono_below(x, f=120.0):
    m, s = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2
    s = eq(s, ("hp", f, 4))
    return np.stack([m + s, m - s], axis=1)


def spread(x, amount=0.6, seed=1, lo=250.0):
    """Mono in, stereo out: a few short echoes with opposite signs, the bottom stays in the middle. Sums back to mono cleanly."""
    if x.ndim == 2:
        return x
    r = rng(seed)
    s = np.zeros(len(x))
    for d, a in zip(r.uniform(0.006, 0.029, 5), (0.9, -0.8, 0.7, -0.6, 0.45)):
        i = int(d * SR)
        if i < len(x):
            s[i:] += a * x[: len(x) - i]
    s = eq(s, ("hp", lo, 2)) * amount * 0.55
    return np.stack([x + s, x - s], axis=1)


# --- time ---------------------------------------------------------------------------------------------------------------------

@njit(cache=True, fastmath=True)
def _read(x, pos, out):
    """Reads x at any position, cubic between the samples."""
    n = x.shape[0]
    for c in range(x.shape[1]):
        for i in range(len(pos)):
            p = pos[i]
            j = int(np.floor(p))
            if j < 1 or j >= n - 2:
                out[i, c] = x[j, c] if 0 <= j < n else 0.0
                continue
            f = p - j
            a, b, d, e = x[j - 1, c], x[j, c], x[j + 1, c], x[j + 2, c]
            out[i, c] = b + 0.5 * f * (d - a + f * (2 * a - 5 * b + 4 * d - e + f * (3 * (b - d) + e - a)))


def read(x, pos):
    x = np.asarray(x, dtype=np.float64)
    m = x[:, None] if x.ndim == 1 else x
    out = np.zeros((len(pos), m.shape[1]))
    _read(np.ascontiguousarray(m), np.ascontiguousarray(np.asarray(pos, dtype=np.float64)), out)
    return out[:, 0] if x.ndim == 1 else out


def tape(x, speed, n=None, start=0.0):
    """Playback with a speed curve (one value per output sample, or one number). Pitch and time move together."""
    if np.ndim(speed) == 0:
        n = n or int((len(x) - start) / speed)
        return read(x, start + np.arange(n) * speed)
    return read(x, start + np.concatenate([[0.0], np.cumsum(speed)[:-1]]))


def semi(s):
    return 2.0 ** (np.asarray(s) / 12.0) if np.ndim(s) else 2.0 ** (s / 12.0)


def stretch(x, length=1.0, semis=0.0, crisp=True, formant=False):
    """Length and pitch apart from each other (Rubber Band inside pedalboard)."""
    import pedalboard as pb
    y = np.asarray(stereo(x) if x.ndim == 1 else x, dtype=np.float32).T
    y = pb.time_stretch(y, SR, stretch_factor=1.0 / length, pitch_shift_in_semitones=semis, high_quality=True, transient_mode="crisp" if crisp else "smooth",
                        preserve_formants=formant)
    y = np.asarray(y.T, dtype=np.float64)
    return y[:, 0] if x.ndim == 1 else y


# --- oscillators ----------------------------------------------------------------------------------------------------------------

@njit(cache=True, fastmath=True)
def _saw(f, ratio, ph, gl, gr, out):
    """One sawtooth with rounded corners. f: cycles per sample."""
    for i in range(len(f)):
        d = f[i] * ratio
        ph += d
        if ph >= 1.0:
            ph -= 1.0
        v = 2.0 * ph - 1.0
        if ph < d:
            u = ph / d
            v -= u + u - u * u - 1.0
        elif ph > 1.0 - d:
            u = (ph - 1.0) / d
            v -= u * u + u + u + 1.0
        out[i, 0] += gl * v
        out[i, 1] += gr * v


def saws(f, fs=SR, voices=7, cents=14.0, seed=1, wide=0.9, center=1.0):
    """A stack of detuned saws around one pitch curve. Returns stereo, about unit RMS."""
    f = np.asarray(f, dtype=np.float64) / fs
    r = rng(seed)
    out = np.zeros((len(f), 2))
    for v in range(voices):
        u = 0.0 if voices == 1 else 2.0 * v / (voices - 1) - 1.0
        det = np.sign(u) * abs(u) ** 1.35 * cents
        a = center if abs(u) < 1e-6 else 0.75
        th = (np.clip(u * wide * (1 if v % 2 else -1), -1, 1) + 1) * np.pi / 4
        _saw(f, 2.0 ** (det / 1200), r.random(), a * np.cos(th), a * np.sin(th), out)
    return out / np.sqrt(voices) * 1.6


def phase(f, fs=SR, start=0.0):
    return start + np.concatenate([[0.0], np.cumsum(np.asarray(f, dtype=np.float64))[:-1]]) / fs


def noise(n, seed=0, color=0.0, ch=1):
    """White (0), pink (1), brown (2)."""
    r = rng(seed).standard_normal((n, ch))
    if color:
        z = np.fft.rfft(r, axis=0)
        k = np.arange(len(z), dtype=np.float64)
        k[0] = 1
        r = np.fft.irfft(z * (k ** (-color / 2))[:, None], n, axis=0)
    r = r / r.std(axis=0)
    return r[:, 0] if ch == 1 else r


def wander(n, cents, seed, speed=0.5):
    """A slow random walk of the pitch, as a factor per sample."""
    from scipy.interpolate import CubicSpline
    k = max(4, int(n / SR * speed * 4) + 5)
    p = CubicSpline(np.arange(k), rng(seed).normal(0, 1, k))(np.linspace(0, k - 1, n))
    return 2 ** (cents * p / 1200)


# --- rooms ------------------------------------------------------------------------------------------------------------------------

def room_ir(rt=2.0, pre=0.012, lo=180.0, hi=9000.0, damp=0.45, seed=3, early=12, size=0.045, build=0.03, bass=1.15):
    """A room that does not exist, one decay time per octave. rt: seconds at 1 kHz, damp: how much faster the top dies, size: seconds
    over which the first reflections arrive, build: seconds until the wash is full. Stereo, unit energy."""
    def make():
        n = int((rt * max(1.0, bass) * 1.25 + pre + 0.1) * SR)
        t = np.arange(n) / SR
        r = rng(seed)
        out = np.zeros((n, 2))
        w = r.standard_normal((n, 2))
        edges = [0, 125, 250, 500, 1000, 2000, 4000, 8000, 22050]
        for k in range(8):
            c = [90, 180, 355, 710, 1410, 2830, 5660, 11000][k]
            d = rt * (bass if c < 300 else 1.0) * (1.0 if c <= 1000 else (1000 / c) ** damp)
            if k == 0:
                s = signal.butter(4, edges[1], "lowpass", fs=SR, output="sos")
            elif k == 7:
                s = signal.butter(4, edges[7], "highpass", fs=SR, output="sos")
            else:
                s = signal.butter(4, [edges[k], edges[k + 1]], "bandpass", fs=SR, output="sos")
            out += signal.sosfilt(s, w, axis=0) * (10 ** (-3 * t / d))[:, None]
        out *= (1 - np.exp(-t / build))[:, None] ** 0.8
        e = np.zeros((n, 2))
        for q in range(early):
            i = int(r.uniform(0.12, 1.0) * size * SR)
            p = r.uniform(-1, 1)
            a = r.choice([-1, 1]) * r.uniform(5, 11) * np.exp(-2.2 * i / (size * SR))
            e[i, 0] += a * np.cos((p + 1) * np.pi / 4)
            e[i, 1] += a * np.sin((p + 1) * np.pi / 4)
        out = eq(out + eq(e, ("lp", 6500, 1)), ("hp", lo, 2), ("lp", hi, 2))
        out = np.concatenate([np.zeros((int(pre * SR), 2)), out])
        return out / np.sqrt((out ** 2).sum(axis=0))
    return keep("ir", (3, rt, pre, lo, hi, damp, seed, early, size, build, bass), make)


def reverb(x, tail=None, **k):
    """Only the answer of the room, as long as x (or tail seconds longer)."""
    h = room_ir(**k)
    y = np.asarray(stereo(x), dtype=np.float32)
    if tail:
        y = np.concatenate([y, np.zeros((int(tail * SR), 2), np.float32)])
    return signal.oaconvolve(y, h, axes=0)[: len(y)]


def wet(x, db_=-10.0, tail=1.0, **k):
    """Dry plus room."""
    y = reverb(x, tail, **k) * g(db_)
    y[: len(x)] += stereo(x)
    return y


@njit(cache=True, fastmath=True)
def _echo(x, d, fb, lpc, hpc, ping, out):
    n = x.shape[0]
    buf = np.zeros((d, 2))
    l = np.zeros(2)
    h = np.zeros(2)
    p = 0
    for i in range(n):
        a, b = buf[p, 0], buf[p, 1]
        out[i, 0] = a
        out[i, 1] = b
        for c in range(2):
            v = a if c == 0 else b
            l[c] += lpc * (v - l[c])
            h[c] += hpc * (l[c] - h[c])
        a, b = l[0] - h[0], l[1] - h[1]
        if ping:
            m = 0.5 * (x[i, 0] + x[i, 1])
            buf[p, 0] = m + fb * b
            buf[p, 1] = fb * a
        else:
            buf[p, 0] = x[i, 0] + fb * a
            buf[p, 1] = x[i, 1] + fb * b
        p += 1
        if p == d:
            p = 0


def echo(x, sec, fb=0.45, lo=300.0, hi=4500.0, ping=True):
    """Only the repeats."""
    out = np.zeros((len(x), 2))
    _echo(np.ascontiguousarray(np.asarray(stereo(x), dtype=np.float64)), max(1, int(round(sec * SR))), fb, 1 - np.exp(-2 * np.pi * hi / SR), 1 - np.exp(-2 * np.pi * lo / SR), ping, out)
    return out


@njit(cache=True, fastmath=True)
def _moddelay(x, dl, fb, out):
    """One delay line with a moving, interpolated tap."""
    n = len(x)
    m = 8192
    buf = np.zeros(m)
    for i in range(n):
        p = i - dl[i]
        j = int(np.floor(p))
        f = p - j
        v = buf[j % m] * (1 - f) + buf[(j + 1) % m] * f if p > 0 else 0.0
        out[i] = v
        buf[i % m] = x[i] + fb * v


def chorus(x, depth=0.0018, base=0.009, rates=(0.61, 0.83, 1.07), amount=0.7):
    """Three slowly moving copies on each side."""
    y = stereo(np.asarray(x, dtype=np.float64))
    n = len(y)
    t = np.arange(n) / SR
    out = y.copy()
    for i, r in enumerate(rates):
        for c in (0, 1):
            o = np.empty(n)
            _moddelay(np.ascontiguousarray(y[:, c]), (base + depth * np.sin(2 * np.pi * (r * t + i / 3 + 0.5 * c))) * SR, 0.0, o)
            out[:, c] += amount * o
    return out / (1 + amount)


def flanger(x, rate=0.2, lo=0.0006, hi=0.006, fb=0.6, amount=0.8, sync=None):
    y = stereo(np.asarray(x, dtype=np.float64))
    n = len(y)
    t = np.arange(n) / SR
    out = y.copy()
    for c in (0, 1):
        o = np.empty(n)
        u = 0.5 - 0.5 * np.cos(2 * np.pi * (rate * t + 0.12 * c)) if sync is None else sync
        _moddelay(np.ascontiguousarray(y[:, c]), lo * SR * (hi / lo) ** u, fb, o)
        out[:, c] += amount * o
    return out / (1 + 0.5 * amount)


# --- names of notes --------------------------------------------------------------------------------------------------------------------

NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name):
    """"Ab4" -> 68. C4 is middle C, 60."""
    n = NAMES[name[0]]
    i = 1
    while i < len(name) and name[i] in "#b":
        n += 1 if name[i] == "#" else -1
        i += 1
    return n + 12 * (int(name[i:]) + 1)


def hz(m):
    return 440.0 * 2.0 ** ((np.asarray(m, dtype=np.float64) - 69) / 12) if np.ndim(m) else 440.0 * 2.0 ** ((m - 69) / 12)


def spell(m, flats=True):
    return ("C Db D Eb E F Gb G Ab A Bb B" if flats else "C C# D D# E F F# G G# A A# B").split()[int(m) % 12] + str(int(m) // 12 - 1)
