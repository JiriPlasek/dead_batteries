"""Strider: the landlord's surveyor. A theodolite the size of a house, walking about on its own tripod. 9 m tall.

Origin on the ground under the middle. Every leg node sits unrotated at its joint in the rest pose:
leg_i_upper at the hip, leg_i_lower at the knee, leg_i_foot at the ankle. Leg 1 front right, 2 front left, 3 rear.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import kit as k  # noqa: E402
from kit import *  # noqa: E402,F403
from machineparts import NO, Rig, hubcap, hull2, lattice, ram, stud, studs  # noqa: E402

AZ = (30.0, 150.0, 270.0)       # leg directions, degrees from +X
HIP = np.array((1.02, 5.86))    # radius, height
KNEE = np.array((3.20, 4.34))
ANK = np.array((2.92, 0.62))
NECK = 6.90                     # turning plane of the head
AX = 8.12                       # height of the telescope


def frame3(az):
    """Leg plane: x outwards, y up, z sideways."""
    a = math.radians(az)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = (math.cos(a), math.sin(a), 0), (0, 0, 1), (math.sin(a), -math.cos(a), 0)
    return M


def P3(az, q, z=0.0):
    return (frame3(az) @ np.r_[q[0], q[1], z, 1])[:3]


# -- legs (built in the leg plane) ----------------------------------------
def upper():
    d = unit(KNEE - HIP)
    e = np.array((-d[1], d[0]))
    ln = float(np.linalg.norm(KNEE - HIP))
    at = lambda s, h: HIP + d * s + e * h
    g = []
    out = hull2(HIP, 0.43, KNEE, 0.33, 6, 0.300)
    pl = plate(out, 0.055, 0.014, mat="metal", wear=0.5)
    for z in (0.175, -0.230):
        g.append(pl.move(z=z))
    # top and bottom flanges
    for h, w, m in ((0.262, 0.350, "metal"), (-0.262, 0.350, "rust")):
        g.append(sweep([np.r_[at(0.40, h * 1.10), 0], np.r_[at(ln * 0.5, h * 1.0), 0], np.r_[at(ln - 0.32, h * 1.02), 0]],
                       [(-w / 2, -0.022), (w / 2, -0.022), (w / 2, 0.022), (-w / 2, 0.022)], up=np.r_[e, 0], mat=m, wear=0.4))
    # actuator on top, working the knee
    g.append(ram(np.r_[at(0.10, 0.52), 0], np.r_[at(ln - 0.10, 0.46), 0], 0.092, 0.45, 9))
    for s, h, w in ((0.10, 0.52, 0.11), (ln - 0.10, 0.46, 0.09)):
        for z in (0.075, -0.115):
            q = plate(ccw([at(s - 0.15, 0.24), at(s + 0.15, 0.24), at(s + w * 0.7, h + 0.03), at(s, h + w), at(s - w * 0.7, h + 0.03)]), 0.040, 0, mat="metal", wear=0.4)
            g.append(q.move(z=z))
    # hoses
    for z, m in ((0.085, "rubber"), (-0.085, "red")):
        g.append(cable([np.r_[at(0.02, 0.36), z], np.r_[at(0.35, 0.40), z * 1.5], np.r_[at(1.2, 0.345), z * 1.6], np.r_[at(2.1, 0.355), z * 1.5], np.r_[at(ln - 0.05, 0.30), z]], 0.026, 4, 2, m))
    # armour on the outside of the thigh
    arm = [at(0.55, 0.285), at(1.05, 0.350), at(ln - 0.35, 0.300), at(ln - 0.50, -0.140), at(1.20, -0.200), at(0.70, -0.120)]
    for sz in (1, -1):
        p = plate(ccw(arm), 0.035, 0.010, mat="metal", rim=0.035)
        g.append(p.move(z=0.262) if sz > 0 else p.move(z=-0.297))
        for q in (at(0.70, 0.20), at(1.05, 0.255), at(ln - 0.45, 0.215), at(ln - 0.58, -0.075), at(1.22, -0.130), at(0.80, -0.060)):
            g.append(place(stud(0.034), np.r_[q, sz * 0.297], (0, 0, sz)))
    g.append(lathe([(0.345, -0.33), (0.345, 0.33)], 16, "metal", wear=0.4).move(HIP[0], HIP[1], 0))
    g.append(lathe([(0.262, -0.29), (0.262, 0.29)], 14, "metal", wear=0.4).move(KNEE[0], KNEE[1], 0))
    return join(g)


BANDS = ("metal", "red", "white", "red", "white", "red", "metal")


def lower():
    d = unit(ANK - KNEE)
    e = np.array((-d[1], d[0]))      # points outwards
    if e[0] < 0:
        e = -e
    ln = float(np.linalg.norm(ANK - KNEE))
    at = lambda s, h: KNEE + d * s + e * h
    g = [lattice(np.r_[at(0.42, 0), 0], np.r_[at(ln - 0.42, 0), 0], 0.46, 0.27, 7, (0, 0, 1), 0.036, 0.019, BANDS)]
    # core: telescoping tube and a ram
    g.append(tube([np.r_[at(0.30, 0), 0], np.r_[at(1.6, 0), 0], np.r_[at(ln - 0.35, 0), 0]], 0.075, 8, mat="trim", caps=False, scale=[1.25, 1.0, 0.85]))
    # fork at the knee
    out = [at(-0.30, -0.10), at(-0.30, 0.12), at(-0.06, 0.32), at(0.36, 0.30), at(0.62, 0.23), at(0.62, -0.23), at(0.36, -0.27), at(-0.06, -0.28)]
    pl = plate(ccw(out), 0.050, 0.012, mat="metal", rim=0.04)
    for z in (0.300, -0.350):
        g.append(pl.move(z=z))
        s = 1 if z > 0 else -1
        g.append(hubcap(np.r_[KNEE, z + 0.025 + s * 0.030], (0, 0, s), 0.215, 0.075, 12, 6))
    g.append(sweep([np.r_[at(0.56, 0), -0.31], np.r_[at(0.56, 0), 0.31]], [(-0.24, -0.035), (0.24, -0.035), (0.24, 0.035), (-0.24, 0.035)], up=np.r_[d, 0], mat="metal", wear=0.6))
    # shin guard rising to a point above the knee
    sec = [(-0.62, 0.330, 0.045), (-0.30, 0.450, 0.150), (0.05, 0.500, 0.250), (0.55, 0.420, 0.270), (1.10, 0.330, 0.230), (1.42, 0.270, 0.140)]
    a = []
    for s, h, w in sec:
        a.append([np.r_[at(s, h - w * 0.55), -w], np.r_[at(s, h), -w * 0.45], np.r_[at(s, h), w * 0.45], np.r_[at(s, h - w * 0.55), w]])
    sh = k.loft(a, closed=False, mat="metal", ang=30, wear=0.8)
    n = sh.normals()[0]
    if n[4][0] < 0:
        sh.f = [q[::-1] for q in sh.f]
    g.append(thicken(sh, 0.035, "trim"))
    for s, h, w in sec[2:5]:
        for z in (-0.6, 0.6):
            q = np.r_[at(s, h - w * 0.55 * 0.28), z * w]
            nn = unit(np.r_[e * 0.9, np.sign(z) * 0.45])
            g.append(place(stud(0.036), q + nn * 0.004, nn))
    for s, h in ((0.30, 0.44), (1.05, 0.32)):
        g.append(rod(np.r_[at(s, 0.10), 0], np.r_[at(s, h), 0], 0.045, 6, "metal"))
    # hose down to the foot
    g.append(cable([np.r_[at(0.12, -0.25), 0.14], np.r_[at(0.70, -0.32), 0.10], np.r_[at(1.7, -0.255), 0.03], np.r_[at(ln - 0.7, -0.21), 0.0], np.r_[at(ln - 0.04, -0.07), 0.03]], 0.026, 4, 2, "rubber"))
    g.append(rod(np.r_[at(ln - 0.40, 0), 0], np.r_[at(ln - 0.08, 0), 0], 0.042, 8, "chrome"))
    # ankle fork
    out = [at(ln - 0.55, -0.15), at(ln - 0.55, 0.15), at(ln - 0.05, 0.19), at(ln + 0.13, 0.10), at(ln + 0.13, -0.10), at(ln - 0.05, -0.19)]
    pl = plate(ccw(out), 0.045, 0.010, mat="metal", wear=0.5)
    for z in (0.135, -0.180):
        g.append(pl.move(z=z))
        s = 1 if z > 0 else -1
        g.append(hubcap(np.r_[ANK, z + 0.0225 + s * 0.030], (0, 0, s), 0.140, 0.055, 10, 5))
    # climbing irons up the back, for whoever has to clean the lens
    for i in range(5):
        s = 1.05 + i * 0.36
        w = 0.13
        h = -lerp(0.46, 0.27, (s - 0.42) / (ln - 0.84)) / 2
        g.append(tube([np.r_[at(s, h), -w], np.r_[at(s, h - 0.14), -w], np.r_[at(s, h - 0.14), w], np.r_[at(s, h), w]], 0.016, 4, mat="metal", caps=False))
    return join(g)


def foot():
    """Cast shoe with a spike, three claws and the step you would drive a tripod in with."""
    g = [lathe([(0.150, -0.14), (0.150, 0.14)], 12, "metal", wear=0.4).move(ANK[0], ANK[1], 0)]
    U = T(ANK[0], 0, 0) @ R("x", -90)      # local z up in the leg plane, x outwards
    g.append(lathe([(0.0, 0.0), (0.050, 0.10), (0.135, 0.26), (0.250, 0.30), (0.300, 0.335), (0.300, 0.395), (0.215, 0.43), (0.125, 0.62)], 12, "metal", caps=NO, ang=40, wear=0.7).xf(U))
    for i, az in enumerate((0, 125, 235)):
        F = U @ R("z", az)
        top = [(0.12, 0.385, 0.105), (0.34, 0.425, 0.100), (0.62, 0.330, 0.080), (0.80, 0.130, 0.050), (0.835, 0.0, 0.010)]
        bot = [(0.12, 0.250), (0.36, 0.250), (0.55, 0.190), (0.665, 0.085), (0.800, 0.0)]
        secs = []
        for (x, z, w), (xb, zb) in zip(top, bot):
            secs.append([(x, -w, z - 0.02), (x, -w * 0.55, z), (x, w * 0.55, z), (x, w, z - 0.02), (xb, w * 0.8, zb), (xb, -w * 0.8, zb)])
        g.append(k.loft(secs, mat="metal", ang=40, wear=0.9).xf(F))
        p, q = (F @ np.r_[0.13, 0, 0.555, 1])[:3], (F @ np.r_[0.50, 0, 0.400, 1])[:3]
        g += [rod(p, lerp(p, q, 0.6), 0.044, 7, "metal"), rod(lerp(p, q, 0.55), q, 0.024, 6, "chrome")]
    # the step
    g.append(box(0.30, 0.16, 0.035, 0.010, 1, "yellow").xf(U, R("z", 60), T(0.36, 0, 0.42)))
    g.append(box(0.10, 0.035, 0.10, 0, mat="metal").xf(U, R("z", 60), T(0.29, 0, 0.365)))
    return join(g)


# -- body ------------------------------------------------------------------
def pelvis():
    g = []
    # hexagonal armoured drum with chamfers, flats towards the legs
    hexa = lambda r, z, a0=0.0: [(r * math.cos(math.radians(q)), r * math.sin(math.radians(q)), z) for q in (a0 + 0, a0 + 60, a0 + 120, a0 + 180, a0 + 240, a0 + 300)]
    rows = [(0.52, 5.02), (0.86, 5.20), (0.98, 5.42), (0.98, 6.26), (0.86, 6.44), (0.66, 6.52)]
    secs = []
    for r, z in rows:  # soft corners: twelve points
        q = []
        for a in range(6):
            for da in (-7, 7):
                t = math.radians(a * 60 + da)
                q.append((r * math.cos(t), r * math.sin(t), z))
        secs.append(q)
    g.append(k.loft(secs, mat="metal", ang=25, wear=0.8))
    # riveted plates on the six faces
    face = 0.98 * math.cos(math.radians(30)) + 0.012
    for a in range(6):
        az = 30 + 60 * a
        F = R("z", az) @ T(face * 1.0, 0, 5.84) @ R("y", 90) @ R("z", 90)
        if a in (0, 1, 2, 4):  # legs, and the board in front
            continue
        pl = plate(fillet([(-0.40, -0.36), (0.40, -0.36), (0.40, 0.36), (-0.40, 0.36)], 0.07, 1, closed=True), 0.045, 0.012, mat="metal", rim=0.03)
        g.append(pl.xf(F))
        pts = []
        for x in (-0.34, -0.115, 0.115, 0.34):
            for y in (-0.30, 0.30):
                pts.append(((F @ np.r_[x, y, 0.045, 1])[:3], (F @ np.r_[0, 0, 1, 0])[:3]))
        g.append(studs(pts, 0.026))
        g.append(box(0.56, 0.44, 0.02, 0, mat="trim").xf(F, T(0, 0, 0.045)))
        for i in range(6):
            g.append(box(0.56, 0.055, 0.012, 0, mat="metal", wear=0.4).xf(F, T(0, -0.185 + i * 0.074, 0.070), R("x", 38)))
    # hip yokes
    for az in AZ:
        M = frame3(az)
        out = [(0.60, 5.42), (0.60, 6.30), (0.92, 6.30), (HIP[0] + 0.22, HIP[1] + 0.26), (HIP[0] + 0.30, HIP[1]), (HIP[0] + 0.20, HIP[1] - 0.28), (0.92, 5.42)]
        pl = plate(ccw(out), 0.075, 0.018, mat="metal", rim=0.05)
        for z in (0.345, -0.420):
            g.append(pl.move(z=z).xf(M))
        for z in (0.460, -0.460):
            g.append(place(join(lathe([(0.20, -0.05), (0.20, 0.0), (0.17, 0.025), (0.0, 0.025)], 10, "metal", caps=NO), hexbolt(0.085, None, "metal", False).move(z=0.02)),
                           (M @ np.r_[HIP, z, 1])[:3], (M @ np.r_[0, 0, np.sign(z), 0])[:3]))
    # turning ring
    g.append(lathe([(0.62, 6.46), (0.76, 6.52), (0.80, 6.56), (0.80, 6.68), (0.74, 6.70), (0.74, 6.76), (0.70, 6.80), (0.0, 6.80)], 24, "metal", caps=NO, ang=40, wear=0.7))
    for i in range(18):
        t = TAU * i / 18
        g.append(place(stud(0.026), (0.802 * math.cos(t), 0.802 * math.sin(t), 6.62), (math.cos(t), math.sin(t), 0)))
    # belly: winch, chain and a plumb bob nobody should stand under
    g.append(lathe([(0.0, 4.78), (0.26, 4.80), (0.32, 4.86), (0.34, 5.04)], 14, "metal", caps=NO, wear=0.5))
    g.append(chain([(0, 0, 4.80), (0, 0, 3.62)], 0.190, 0.022, "metal", 7, 3))
    bob = [(0.0, 2.42), (0.030, 2.50), (0.075, 2.66), (0.200, 3.02), (0.232, 3.20), (0.215, 3.34), (0.130, 3.42), (0.110, 3.44), (0.110, 3.50), (0.060, 3.53), (0.050, 3.62), (0.0, 3.64)]
    g.append(lathe(bob, 14, "brass", caps=NO, ang=40, wear=0.7))
    # exhausts at the back, leaning out between the legs
    for sx in (1, -1):
        p = [(sx * 0.36, -0.62, 6.30), (sx * 0.44, -0.86, 6.48), (sx * 0.47, -0.92, 6.80), (sx * 0.47, -0.92, 7.30)]
        g.append(tube(fillet(p, 0.12, 2), 0.075, 8, mat="metal", caps=False))
        g.append(lathe([(0.100, 0.0), (0.110, 0.02), (0.110, 0.42), (0.100, 0.44), (0.080, 0.44)], 10, "rust", caps=NO, wear=0.5).move(sx * 0.47, -0.92, 6.82))
        g.append(lathe([(0.068, 7.30), (0.068, 7.20), (0, 7.20)], 9, "trim", caps=NO).move(sx * 0.47, -0.92, 0))
    # search lamps in front
    for sx in (1, -1):
        c = np.array((sx * 0.30, 0.98, 5.36))
        g.append(place(join(lathe([(0.0, -0.17), (0.085, -0.14), (0.135, -0.03), (0.150, 0.0), (0.150, 0.045), (0.128, 0.045), (0.124, 0.02)], 12, "metal", caps=NO, ang=50, wear=0.5),
                            lathe([(0.126, 0.024), (0.0, 0.040)], 12, "light_front", caps=NO, ang=180, wear=0.0)), c, (sx * 0.12, 1, -0.32)))
        g.append(rod(c - (0, 0.10, 0), c + (0, -0.24, 0.10), 0.026, 6, "metal"))
    return g


def sign():
    """Estate agent's board, unscrewed from somebody's front garden."""
    g = [plate(rrect(1.16, 0.74, 0.02, 1), 0.030, 0, mat="white", rim=0.03)]
    t = text("TO LET", 0.335, 0.008, "red", 2, 0.010)
    g.append(t.move(0, 0.115, 0.030))
    g.append(box(1.16, 0.19, 0.006, 0, mat="red", at=(0, -0.265, 0.031)).filter(lambda c, n: n[2] > -0.5))
    s = text("SUBJECT TO SURVEY", 0.100, 0.004, "white", 1, 0.001)
    g.append(s.filter(lambda c, n: n[2] > 0.5).move(0, -0.265, 0.036))
    g.append(box(0.090, 0.92, 0.060, 0, mat="wood", at=(0.0, 0.04, -0.032), wear=0.3))
    for x in (-0.52, 0.52):
        for y in (-0.31, 0.31):
            g.append(place(bolt(0.022), (x, y, 0.030)))
    return join(g)


# -- head ------------------------------------------------------------------
def head():
    g = []
    # tribrach with three levelling screws
    g.append(lathe([(0.0, NECK - 0.10), (0.62, NECK - 0.10), (0.66, NECK - 0.06), (0.66, NECK), (0.60, NECK + 0.03), (0.0, NECK + 0.03)], 20, "metal", caps=NO, wear=0.7))
    for a in (90, 210, 330):
        c = (0.50 * math.cos(math.radians(a)), 0.50 * math.sin(math.radians(a)), 0)
        g.append(lathe([(0.045, NECK), (0.045, NECK + 0.06), (0.150, NECK + 0.065), (0.160, NECK + 0.08), (0.160, NECK + 0.17), (0.150, NECK + 0.185), (0.050, NECK + 0.19), (0.050, NECK + 0.26)],
                       10, "brass", caps=NO, ang=40, wear=0.7).move(*c))
    z0 = NECK + 0.25
    g.append(lathe([(0.0, z0 - 0.02), (0.60, z0 - 0.02), (0.66, z0 + 0.03), (0.70, z0 + 0.05), (0.70, z0 + 0.20), (0.64, z0 + 0.26), (0.40, z0 + 0.28), (0.0, z0 + 0.28)], 24, "metal", caps=NO, wear=0.7))
    # graduated circle: ticks all round
    for i in range(36):
        t = TAU * i / 36
        h = 0.075 if i % 3 == 0 else 0.045
        g.append(box(0.012, 0.014, h, 0, mat="white", wear=0.0).filter(lambda c, n: n[0] > -0.5 and abs(n[2]) < 0.5).xf(R("z", math.degrees(t)), T(0.700, 0, z0 + 0.075 + h / 2)))
    # the two standards
    prof = [(-0.46, z0 + 0.24), (0.50, z0 + 0.24), (0.46, z0 + 0.55), (0.30, AX + 0.02), (0.26, AX + 0.34), (0.12, AX + 0.46), (-0.14, AX + 0.46), (-0.27, AX + 0.34), (-0.30, AX - 0.10), (-0.46, z0 + 0.60)]
    for sx in (1, -1):
        st = bevel(plate(ccw(prof), 0.25, 0, mat="metal"), 0.035, 1, 30)
        g.append(st.xf(T(sx * 0.665 - 0.125, 0, 0), R("z", 90), R("x", 90)))
        # recessed service panel
        q = plate(fillet([(-0.30, z0 + 0.34), (0.32, z0 + 0.34), (0.22, AX - 0.14), (-0.20, AX - 0.14)], 0.04, 1, closed=True), 0.022, 0.006, mat="rust" if sx < 0 else "metal", rim=0.02)
        g.append(q.xf(T(sx * 0.790 - (0.0 if sx > 0 else 0.022), 0, 0), R("z", 90), R("x", 90)))
        for y, z in ((-0.23, z0 + 0.40), (0.25, z0 + 0.40), (0.17, AX - 0.20), (-0.15, AX - 0.20)):
            g.append(place(stud(0.026), (sx * 0.812, y, z), (sx, 0, 0)))
    g.append(rod((-0.52, 0, AX), (0.52, 0, AX), 0.21, 12, "metal"))
    g.append(hubcap((-0.80, 0, AX), (-1, 0, 0), 0.225, 0.085, 14, 6))
    g.append(lathe([(0.20, 0.0), (0.20, 0.12)], 12, "metal", caps=NO).xf(T(0.78, 0, AX), R("y", 90)))
    # telescope
    Y = lambda pr, n, m, **kw: lathe(pr, n, m, caps=NO, **kw).xf(T(0, 0, AX), R("x", -90))
    g.append(Y([(0.0, -1.46), (0.135, -1.46), (0.150, -1.44), (0.150, -1.30), (0.120, -1.28), (0.120, -1.20), (0.200, -1.17), (0.210, -1.02), (0.235, -1.00), (0.235, -0.84), (0.270, -0.80),
                (0.290, -0.48)], 18, "metal", ang=40, wear=0.6))
    g.append(Y([(0.290, -0.48), (0.360, -0.44), (0.430, -0.30), (0.440, 0.0), (0.430, 0.30), (0.360, 0.44), (0.300, 0.48)], 18, "metal", ang=40, wear=0.5))
    g.append(Y([(0.300, 0.48), (0.300, 0.98), (0.340, 1.02), (0.340, 1.10), (0.310, 1.13), (0.310, 1.26), (0.440, 1.36), (0.460, 1.40), (0.470, 1.86), (0.450, 1.90), (0.415, 1.90),
                (0.400, 1.62)], 20, "metal", ang=40, wear=0.7))
    # eye: glowing ring round a dark lens
    g.append(Y([(0.400, 1.63), (0.330, 1.655), (0.300, 1.635)], 20, "glow", wear=0.0))
    g.append(Y([(0.305, 1.60), (0.302, 1.68), (0.262, 1.70), (0.255, 1.66)], 20, "metal", wear=0.5))
    g.append(Y([(0.258, 1.665), (0.170, 1.715), (0.0, 1.745)], 18, "glass", ang=180, wear=0.0))
    # cooling fins on the barrel, focus ring, vertical circle
    for i in range(5):
        y = 0.545 + i * 0.090
        g.append(Y([(0.298, y), (0.385, y + 0.008), (0.385, y + 0.030), (0.298, y + 0.038)], 16, "trim", ang=30, wear=0.6))
    g.append(place(lathe([(0.20, 0.0), (0.400, 0.0), (0.420, 0.02), (0.420, 0.055), (0.400, 0.070), (0.330, 0.070), (0.320, 0.050), (0.0, 0.050)], 24, "brass", caps=NO, wear=0.6), (0.885, 0, AX), (1, 0, 0)))
    for i in range(24):
        t = TAU * i / 24
        g.append(box(0.050 if i % 2 == 0 else 0.030, 0.010, 0.004, 0, mat="trim", wear=0.0).filter(lambda c, n: n[2] > 0.5)
                 .xf(aim((1, 0, 0), (0, 0, 1), (0.885, 0, AX)), R("z", math.degrees(t)), T(0.365, 0, 0.0715)))
    # finder scope and spirit level on top of the tube
    g.append(rod((0, -0.62, AX + 0.50), (0, 0.36, AX + 0.50), 0.060, 10, "metal"))
    g.append(place(lathe([(0.060, 0.0), (0.085, 0.03), (0.085, 0.16), (0.072, 0.16), (0.066, 0.10), (0.0, 0.10)], 10, "trim", caps=NO), (0, 0.34, AX + 0.50), (0, 1, 0)))
    for y in (-0.42, 0.18):
        g.append(box(0.050, 0.060, 0.17, 0, mat="metal", at=(0, y, AX + 0.41)))
    lv = np.array((0, 0, z0 + 0.30))
    g.append(rod(lv + (-0.24, 0.46, 0.045), lv + (0.24, 0.46, 0.045), 0.050, 10, "metal"))
    g.append(rod(lv + (-0.15, 0.468, 0.053), lv + (0.15, 0.468, 0.053), 0.0455, 10, "glow", wear=0.0))
    # carrying handle
    h = fillet([(-0.60, 0, AX + 0.44), (-0.60, 0, AX + 0.80), (0.60, 0, AX + 0.80), (0.60, 0, AX + 0.44)], 0.16, 3)
    g.append(tube(h, 0.052, 8, mat="metal", caps=False))
    g.append(tube([(-0.27, 0, AX + 0.80), (0.27, 0, AX + 0.80)], 0.075, 10, mat="rubber", ang=60))
    # battery box on the left, horn on the right, both cabled in
    g.append(box(0.20, 0.44, 0.52, 0.030, 1, "yellow", at=(-0.925, -0.10, z0 + 0.60)))
    g.append(box(0.205, 0.30, 0.10, 0, mat="trim", at=(-0.925, -0.10, z0 + 0.66)).filter(lambda c, n: abs(n[2]) < 0.5))
    g.append(cable([(-0.925, 0.02, z0 + 0.86), (-0.96, 0.10, AX + 0.10), (-0.86, 0.16, AX + 0.36), (-0.62, 0.24, AX + 0.34), (-0.36, 0.30, AX + 0.20)], 0.028, 5, 3, "rubber"))
    c = np.array((0.93, 0.36, z0 + 0.48))
    g.append(place(lathe([(0.0, -0.34), (0.075, -0.34), (0.085, -0.18), (0.055, -0.16), (0.075, 0.02), (0.135, 0.16), (0.235, 0.27), (0.240, 0.278), (0.224, 0.272), (0.118, 0.165), (0.055, 0.02), (0.0, 0.0)],
                         14, "metal", caps=NO, ang=50, wear=0.6), c, (0.10, 1, -0.10)))
    g.append(rod(c + (-0.02, -0.12, 0), (0.78, 0.18, z0 + 0.52), 0.030, 6, "metal"))
    return g


def grime(p, n):
    """Rain has been running down it for years, and the feet have been in things."""
    z = p[:, 2]
    a = np.arctan2(p[:, 1], p[:, 0])
    st = np.clip(0.5 + 0.55 * np.sin(p[:, 0] * 23 + 1.3) * np.sin(p[:, 1] * 19 + 0.4) + 0.25 * np.sin(a * 23), 0, 1)
    side = 1 - np.abs(n[:, 2])
    g = 0.10 + 0.32 * st * side
    return np.maximum(g, 0.65 * smoothstep(1.15, 0.10, z))


def main():
    k.reset()
    rig = Rig("strider", rays=40, reach=1.1)
    sg = sign().xf(T(0.01, 0.915, 5.85), R("z", 180), R("x", 90), R("z", -3.5), S(0.94))
    body = join(pelvis(), sg)
    rig.part("body", body, (0, 0, HIP[1]), grime=grime)
    rig.part("head", join(head()), (0, 0, NECK), shade=("body",), grime=grime)
    up, lo, ft = upper(), lower(), foot()
    legs = {}
    for i, az in enumerate(AZ, 1):
        F = frame3(az)
        h, kn, an = P3(az, HIP), P3(az, KNEE), P3(az, ANK)
        rig.part("leg_%d_upper" % i, up.xf(F), h, shade=("body",), grime=grime, gain=0.9)
        rig.part("leg_%d_lower" % i, lo.xf(F), kn, "leg_%d_upper" % i, grime=grime)
        rig.part("leg_%d_foot" % i, ft.xf(F), an, "leg_%d_lower" % i, grime=grime)
        legs["leg_%d" % i] = {"hip": k.godot(h), "knee": k.godot(kn), "ankle": k.godot(an), "hinge_axis": k.godot(F[:3, 2]),
                              "upper_length": round(float(np.linalg.norm(KNEE - HIP)), 4), "lower_length": round(float(np.linalg.norm(ANK - KNEE)), 4),
                              "ankle_height": round(float(ANK[1]), 4)}
    rig.empty("muzzle", (0, 1.92, AX), "head")
    rig.write(extra={"legs": legs, "note": "rest pose: all nodes unrotated; knee and ankle swing about hinge_axis, the hip about hinge_axis and the vertical"})
    for n, g in (("pelvis", join(pelvis())), ("sign", sign()), ("head", join(head())), ("upper", up), ("lower", lo), ("foot", ft)):
        print("  part", n, g.tris())


main()
