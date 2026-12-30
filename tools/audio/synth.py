"""Sounds that are made rather than recorded: motors, bells, theremin, small electronics."""
import numpy as np
from scipy import signal

import dsp
from dsp import SR


def _slow(n, seed, bands, depth_db):
    """Slow random level curve that repeats exactly after n samples."""
    r = dsp.rng(seed)
    t = np.arange(n) / n
    y = np.zeros(n)
    for k in range(1, bands + 1):
        y += r.normal() * np.cos(2 * np.pi * (k * t + r.uniform())) / k ** 0.5
    y /= np.max(np.abs(y)) + 1e-9
    return 10 ** (y * depth_db / 20)


def motor(sec, turns, orders, noise_db, noise_shape, am, drive, seed, jitter=0.0012, noise_am=0.35):
    """A small electric motor and its gears as a perfect loop.

    turns: rotor turns in the loop (whole number, so everything joins up).
    orders: {multiple of the rotor speed: level in dB}.
    noise_shape: [(Hz, dB)] of the drivetrain noise. am: depth of the level flutter once per turn."""
    n = int(sec * SR)
    r = dsp.rng(seed)
    t = np.arange(n) / n
    # the rotor never turns perfectly evenly; the wobble repeats with the loop
    wob = np.zeros(n)
    for k in range(1, 40):
        wob += r.normal() * np.sin(2 * np.pi * (k * t + r.uniform())) / k * (1 if k < 9 else 0.5)
    wob *= jitter * turns / (np.max(np.abs(np.gradient(wob, 1 / n))) + 1e-9)
    rot = turns * t + wob
    x = np.zeros(n)
    for i, (o, db) in enumerate(sorted(orders.items())):
        if o * turns / sec > 15000:
            continue
        x += dsp.g(db) * np.sin(2 * np.pi * (o * rot + r.uniform())) * _slow(n, seed + 31 * i, 7, 1.6)
    # drivetrain noise: random spectrum with the measured balance, joined up by construction
    f = np.fft.rfftfreq(n, 1 / SR)
    shape = np.interp(np.log2(np.maximum(f, 20)), [np.log2(a) for a, _ in noise_shape], [b for _, b in noise_shape])
    # shape is given per octave band, so take the band width back out
    mag = 10 ** (shape / 20) / np.sqrt(np.maximum(f, 20))
    mag[f < 60] = 0
    w = np.fft.irfft(mag * r.rayleigh(1, len(f)) * np.exp(2j * np.pi * r.uniform(0, 1, len(f))), n)
    w /= np.std(w)
    fl = 1 + noise_am * np.sin(2 * np.pi * rot) + noise_am * 0.7 * np.sin(2 * np.pi * (2 * rot + 0.2)) \
        + noise_am * 0.5 * np.sin(2 * np.pi * (6 * rot + 0.4))
    x = x * (1 + am * np.sin(2 * np.pi * rot) + 0.5 * am * np.sin(2 * np.pi * (2 * rot + 0.3)))
    tone = np.sqrt(np.mean(x ** 2))
    x = x / tone + w * np.maximum(fl, 0) * dsp.g(noise_db)
    if drive:
        # run it round twice through the clipper so its filters have settled, keep the second turn
        x = dsp.sat(np.tile(x, 3), drive)[n: 2 * n]
    return (x / np.max(np.abs(x))).astype(np.float32)


# drivetrain noise per octave, measured on the RC buggy recordings (rc_drive), softened at the top
RC_NOISE = [(60, -60), (120, -42), (250, -24), (500, -7), (1000, -1), (2000, 0), (4000, -5), (8000, -13), (16000, -26)]


def motor_loop():
    o = {1: -27, 2: -19, 3: -26, 4: -15, 5: -28, 6: -8, 8: -13, 10: -20, 12: 0, 13: -17, 11: -19, 18: -12, 24: -5, 23: -22, 25: -21,
         30: -20, 36: -11, 48: -15, 60: -22, 72: -25, 96: -32}
    x = motor(4.0, 224, o, -9.0, RC_NOISE, 0.06, 2.0, 11)
    return x


def motor_load_loop():
    o = {1: -10, 2: -5, 3: -9, 4: -3, 5: -12, 6: 0, 7: -13, 8: -6, 9: -12, 10: -10, 11: -9, 12: -1, 13: -9, 14: -14, 16: -14, 18: -8,
         22: -16, 23: -13, 24: -7, 25: -13, 30: -14, 36: -13, 48: -19, 60: -26}
    x = motor(4.0, 224, o, -7.0, [(60, -40), (120, -22), (250, -9), (500, -2), (1000, 0), (2000, -3), (4000, -9), (8000, -18), (16000, -32)],
              0.38, 9.0, 23, jitter=0.0022, noise_am=0.6)
    return x


def pluck(f, sec, bright=0.5, seed=0, decay=0.996):
    """Plucked string (Karplus-Strong) with fractional tuning."""
    n = int(sec * SR)
    period = SR / f
    N = int(period)
    frac = period - N
    r = dsp.rng(seed)
    buf = r.uniform(-1, 1, N + 1)
    k = max(1, int((1 - bright) * 12))
    buf = np.convolve(np.concatenate([buf, buf, buf]), np.ones(k) / k, "same")[N + 1:2 * (N + 1)]
    exc = np.zeros(n)
    exc[: N + 1] = buf - buf.mean()
    # y[i] = x[i] + decay * ((1-frac)*avg(y[i-N], y[i-N-1]) ...) as an IIR filter
    b = 0.5
    a = np.zeros(N + 3)
    a[0] = 1
    a[N] -= decay * (1 - b) * (1 - frac)
    a[N + 1] -= decay * ((1 - b) * frac + b * (1 - frac))
    a[N + 2] -= decay * b * frac
    return dsp.fade(signal.lfilter([1.0], a, exc).astype(np.float32), 0, 20)


GLOCK = [(1, 1.0, 1.0), (2.756, 0.32, 0.45), (5.404, 0.12, 0.2), (8.933, 0.05, 0.12)]
SOFT = [(1, 1.0, 1.0), (2.0, 0.18, 0.7), (3.01, 0.10, 0.4), (4.2, 0.05, 0.25)]


def theremin_loop(sec, f, seed, rich=0.35):
    """Wavering old science-fiction tone; loops exactly."""
    n = int(sec * SR)
    t = np.arange(n) / n
    r = dsp.rng(seed)
    cyc = round(f * sec)
    vib = round(5.6 * sec)
    ph = cyc * t + (0.018 * f / 5.6) * np.sin(2 * np.pi * vib * t) / 1.0
    for k in (1, 2, 3):
        ph = ph + 0.035 * f * sec / (2 * np.pi * k) * r.uniform(0.3, 1) * np.sin(2 * np.pi * (k * t + r.uniform()))
    x = np.zeros(n)
    for h, a in ((1, 1.0), (2, rich), (3, rich * 0.55), (4, rich * 0.25), (5, rich * 0.12)):
        x += a * np.sin(2 * np.pi * h * ph)
    x *= 1 + 0.16 * np.sin(2 * np.pi * (vib * t + 0.25))
    return (x / np.max(np.abs(x))).astype(np.float32)


def square(f, sec, duty=0.5, top=9):
    """Band-limited pulse, as from a cheap piezo buzzer."""
    t = dsp.t_axis(sec)
    x = np.zeros(len(t))
    for h in range(1, 60):
        if h * f > 16000 or h > top * 4:
            break
        x += np.sin(np.pi * h * duty) / h * np.cos(2 * np.pi * h * f * t)
    return (x / np.max(np.abs(x))).astype(np.float32)


def beep(f, sec, glide=1.0, duty=0.5, seed=0):
    """Small piezo speaker: pulse wave through a peaky resonance."""
    n = int(sec * SR)
    ff = f * glide ** np.linspace(0, 1, n)
    ph = np.cumsum(ff) / SR
    x = np.zeros(n)
    for h in range(1, 40):
        if h * f * max(1, glide) > 15000:
            break
        x += np.sin(np.pi * h * duty) / h * np.cos(2 * np.pi * h * ph)
    x = dsp.bell(dsp.hp(x, 700), 2900, 9, 2.2)
    x = dsp.lp(x, 7000)
    e = np.minimum(np.arange(n) / (0.003 * SR), 1) * np.minimum((n - np.arange(n)) / (0.012 * SR), 1)
    return (x * e / np.max(np.abs(x))).astype(np.float32)
