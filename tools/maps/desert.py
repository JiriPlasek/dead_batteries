"""Act 1: Nowhere, Arizona. Run: python desert.py   (writes game/maps/desert/)"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

from terrainkit import *

SEED = 41
rng = np.random.default_rng(SEED)
OUT = out_dir("desert")
TO_SUN = np.array([-0.80, 0.36, 0.42])
TO_SUN = TO_SUN / np.linalg.norm(TO_SUN)

inset = table_inset()

# --- Lines ---------------------------------------------------------------------------------------------------------

road = Path([(-240, -40), (-200, -33), (-150, -18), (-95, 0), (-40, 7), (15, 2), (60, -9.5), (90, -16.2), (120, -21.6),
             (138, -24.8), (160, -28.8), (190, -34.2), (240, -43)])
canyon = Path([(-122, -126), (-72, -112), (-12, -119), (48, -112), (96, -84), (128, -52), (139, -22), (137, 12), (146, 48),
               (158, 86), (157, 124), (141, 158)])
tunnel = Path([(-94, 103.5), (-81, 94.4), (-45, 72), (8, 56), (62, 40), (100, 26), (118, 21), (124, 20)])

# Interstate 0: a motorway nobody finished. It starts on a bank of earth and stops in mid-air, pointing at the motel.
fly = Path([(-86, 54), (-63, 70), (-38, 82), (-14, 90), (10, 95.5), (34, 98.6), (47, 99), (59, 99)])
FLY_Y = 8.0


def fly_s(x):
    return float(np.interp(x, fly.xz[:, 0], fly.s))


FLY_BANK = fly_s(-38)

rd, rs, rside, _ = road.field()
cd, cs, cside, ci = canyon.field()
td, ts, tside, _ = tunnel.field()

# --- Base ----------------------------------------------------------------------------------------------------------

town = np.hypot(X / 95.0, (Z - 4) / 62.0)
calm = smooth(0.75, 1.5, town)
h = fbm(95, 3, SEED) * 3.4 * calm + fbm(26, 3, SEED + 3) * 0.55 * smooth(0.6, 1.2, town)
h += 2.2 * smooth(-60, -190, Z) * calm              # the north sits a little higher
dunes = smooth(120, 170, X) * smooth(20, 70, Z) + smooth(-120, -170, X) * smooth(60, 0, Z) * smooth(-140, -90, Z) * 0.7
wind = noise(16, SEED + 9) * 4.0
ripple = np.abs(np.sin((X * 0.86 + Z * 0.5 + wind * 1.6) / 11.5))
h += dunes * (1.0 - ripple ** 1.3) * 2.6
# The dirt jumps in the west and everything under the motorway stand on level ground.
h = flatten(h, box_dist(-164, -72, 32, 30, 0), 0.4, 14.0)
fd, fs, fside, _ = fly.field()
h = flatten(h, np.maximum(fd - 12.0, 0.0), 0.0, 16.0)

# Dry lake: dead flat, a little lower.
lake = np.hypot((X - 4) / 66.0, (Z - 160) / 38.0)
h = lerp(-1.6, h, smooth(0.86, 1.25, lake))

# --- Mesas ---------------------------------------------------------------------------------------------------------

def mesa(h, cx, cz, r, top, seed, wall=11.0):
    a = np.arctan2(Z - cz, X - cx)
    wob = 1.0 + 0.10 * np.sin(a * 3 + seed) + 0.06 * np.sin(a * 5 + seed * 2.1) + 0.035 * np.sin(a * 11 + seed * 1.7)
    d = np.hypot(X - cx, Z - cz) / wob
    # Curved foot so a fast car can ride straight up the wall, crisp lip at the top.
    t = np.clip((r + wall - d), 0, wall)
    up = arc_profile(t, wall, top)
    body = np.where(d < r, top, up)
    crown = smooth(r - 1.0, r - 10.0, d) * (fbm(22, 2, seed + 70) * 0.8 + 0.5)
    k = smooth(r + wall + 6, r + wall - 0.5, d)
    return lerp(h, body + crown + lerp(h, 0.0, k) * (1 - k), np.maximum(k, 0)), d


def pillar(h, cx, cz, r, top, floor, seed, lean=5.0):
    """A needle of rock with a flat head: nearly sheer, with a skirt of rubble at the foot."""
    a = np.arctan2(Z - cz, X - cx)
    wob = 1.0 + 0.05 * np.sin(a * 3 + seed) + 0.04 * np.sin(a * 5 + seed * 2.1) + 0.03 * np.sin(a * 9 + seed * 1.3)
    out = np.hypot(X - cx, Z - cz) / wob - r
    reach = (top - floor - 3.2) / lean
    cliff = top - lean * np.maximum(out, 0.0)
    rubble = np.where(out < reach + 6.0, floor + 3.2 - 0.62 * np.maximum(out - reach, 0.0), -99.0)
    return np.maximum(h, np.where(out < 0, top + fbm(9, 2, int(seed * 10) + 300) * 0.15, np.maximum(cliff, rubble))), out


def earth(h, pts, half, side):
    """A bank of earth: flat on top along the line through pts (x, y, z), falling off to the sides and round both ends."""
    p = Path(pts)
    d, s, _, _ = p.field()
    t = np.interp(s, p.s, ndimage.gaussian_filter1d(p.y, 5, mode="nearest"))
    return np.maximum(h, t - np.maximum(d - half, 0.0) * side)


def dirt_jump(h, x, z, yaw, shape, half, side=0.9):
    """Shovelled earth along a straight line from (x, z). shape: pieces of ("up", metres, height) = curved like a skateboard
    ramp, ("to", metres, height) = straight, ("down", metres, height) = rounded."""
    a = np.radians(yaw)
    dx, dz = -np.sin(a), -np.cos(a)
    u = (X - x) * dx + (Z - z) * dz
    v = np.abs((X - x) * -dz + (Z - z) * dx)
    us, ys = [0.0], [0.0]
    for kind, w, to in shape:
        n = max(2, int(w * 4))
        k = np.arange(1, n + 1) / n
        y0 = ys[-1]
        if kind == "up":
            ys += list(y0 + arc_profile(k * w, w, to - y0))
        elif kind == "down":
            ys += list(y0 + (to - y0) * (0.5 - 0.5 * np.cos(np.pi * k)) * 0.45 + (to - y0) * k * 0.55)
        else:
            ys += list(y0 + (to - y0) * k)
        us += list(us[-1] + k * w)
    line = np.interp(u, us, ys, left=0.0, right=0.0)
    base = 0.4
    return np.where((u >= 0) & (u <= us[-1]) & (line > 0.01), np.maximum(h, base + line - np.maximum(v - half, 0.0) * side), h)


h, m1 = mesa(h, -160, -158, 27, 21.0, 2.0, 12.0)
h, m2 = mesa(h, 160, -152, 31, 27.0, 5.0, 14.0)
h, m3 = mesa(h, -176, 46, 17, 14.0, 8.0, 9.0)

# --- Quarry: three steps down, each with a rideable wall ------------------------------------------------------------

QX, QZ, QR = -128.0, 128.0, 60.0
qa = np.arctan2(Z - QZ, X - QX)
qr = np.hypot(X - QX, Z - QZ) / (1.0 + 0.035 * np.sin(qa * 2 + 1.0) + 0.02 * np.sin(qa * 5))


def terraces(r):
    y = np.zeros_like(r)
    for r_top, r_foot, y0, y1 in [(60, 52, 0, -6), (42, 35, -6, -12), (24, 16.5, -12, -18)]:
        w = r_top - r_foot
        step = y1 + arc_profile(r - r_foot, w, y0 - y1)
        y = np.where(r < r_top, step, y)
    return y


quarry = terraces(qr)
h = lerp(quarry, h, smooth(QR - 1.0, QR + 9.0, qr))

# --- Canyon --------------------------------------------------------------------------------------------------------

bridge_s = canyon.s[np.argmin(np.hypot(canyon.xz[:, 0] - 138.5, canyon.xz[:, 1] + 24.9))]
near_bridge = np.exp(-((cs - bridge_s) / 34.0) ** 2)
WIDOW = (110.5, -71.5)                           # Widow Rock stands in the middle of the bend
widow_s = canyon.s[np.argmin(np.hypot(canyon.xz[:, 0] - WIDOW[0], canyon.xz[:, 1] - WIDOW[1]))]
near_widow = np.exp(-((cs - widow_s) / 21.0) ** 2)
wobble = noise(46, SEED + 21) * 2.0
floor_w = 5.0 + 6.0 * near_bridge + 10.0 * near_widow
depth = 11.0 + 5.0 * near_bridge + 1.2 * np.sin(cs / 37.0) + 1.5 * near_widow
wall_w = depth * 1.42 + wobble * (1.0 - near_widow)
wall_w = lerp(wall_w, 23.0, near_bridge)
prof = -depth + arc_profile(cd - floor_w, wall_w, depth)
edge = floor_w + wall_w
bed = fbm(19, 2, SEED + 33) * 0.35 * smooth(edge, 0, cd)
h = np.where(cd < edge, np.minimum(lerp(prof, h + prof, smooth(floor_w, edge, cd)) + bed, h + 40), h)

# --- Dirt tracks: smooth and fast, slightly banked ------------------------------------------------------------------

tracks = [
    ("town_drive_in", Path([(-34, 4), (-44, -30), (-36, -62), (-22, -88)]), 5.0),
    ("north_side", Path([(-22, -146), (-60, -156), (-92, -172), (-40, -178), (-4, -174)]), 6.0),
    ("town_quarry", Path([(-70, 3), (-84, 30), (-96, 56), (-108, 70)]), 5.5),
    ("quarry_lake", Path([(-72, 148), (-50, 156), (-20, 158)]), 6.0),
    ("town_motel", Path([(40, -4), (58, 24), (60, 62), (62, 92), (64, 112)]), 5.0),
    ("motel_canyon", Path([(64, 112), (98, 146), (118, 160)]), 5.0),
    ("bridge_mesa", Path([(186, -34), (190, -70), (180, -98), (166, -112)]), 5.0),
    ("mesa_west", Path([(-150, -18), (-160, 0), (-150, 24), (-140, 40), (-112, 62)]), 5.0),
]
track_mask = np.zeros((N, N))
soft = ndimage.gaussian_filter(h, 7.0)
for name, p, w in tracks:
    d, s, side, _ = p.field()
    k = 1.0 - smooth(w * 0.7, w + 5.0, d)
    ok = np.where(cd < edge + 1.5, 0.0, 1.0) * np.where(qr < QR + 1, 0.0, 1.0)
    k = k * ndimage.gaussian_filter(ok, 1.2)
    h = lerp(h, soft + 0.02 * (d / w) ** 2, k)
    track_mask = np.maximum(track_mask, 1.0 - smooth(w * 0.55, w * 0.95, d + noise(5, 77) * 0.8))

# The round through the dirt jumps is only painted; what it looks like is shovelled further down.
moto = Path([(-146, -28), (-146, -60), (-146, -92), (-152, -105), (-166, -110), (-178, -105), (-183, -92), (-183, -60), (-183, -40), (-176, -28)])
track_mask = np.maximum(track_mask, 1.0 - smooth(3.4, 5.8, moto.field()[0] + noise(5, 78) * 0.9))

# --- Road ----------------------------------------------------------------------------------------------------------

road_y = ndimage.gaussian_filter1d(ndimage.map_coordinates(ndimage.gaussian_filter(np.where(cd < edge + 4, 0.0, h), 9.0),
                                   [road.xz[:, 1] + HALF, road.xz[:, 0] + HALF], order=1, mode="nearest"), 60)
xs = road.xz[:, 0]
road_y *= smooth(80, 110, np.abs(xs)) * smooth(212, 190, np.abs(xs))
road_y *= 1.0 - np.exp(-((xs - 138) / 62.0) ** 8)
ry = np.interp(rs, road.s, road_y)
gap = np.where((cd < edge + 0.5), 1.0, 0.0)
h = np.where(gap > 0, h, lerp(ry + 0.03 * (1 - np.clip(rd / 5.5, 0, 1) ** 2), h, smooth(7.0, 17.0, rd)))

# --- Ramps out of the deep places -----------------------------------------------------------------------------------

def ramp(h, pts, width, blend=5.0):
    """A constant-ish slope cut through whatever is there. pts: (x, y, z)."""
    p = Path(pts)
    d, s, side, _ = p.field()
    y = ndimage.gaussian_filter1d(p.y, 18)
    t = np.interp(s, p.s, y)
    end = np.hypot(X - p.xz[0, 0], Z - p.xz[0, 1]) < width
    k = 1.0 - smooth(width * 0.5, width * 0.5 + blend, d)
    return lerp(h, t, k)


def lowest(x, z, r):
    return float(np.min(h[np.hypot(X - x, Z - z) < r]))


BULL = (QX, QZ)                                  # and one in the pit of the quarry
h, out_w = pillar(h, WIDOW[0], WIDOW[1], 6.4, 3.4, lowest(*WIDOW, 9), 1.7)
h, out_b = pillar(h, BULL[0], BULL[1], 6.8, 1.6, lowest(*BULL, 9), 4.4)
rocky = np.minimum(out_w, out_b)

ramps = [
    # Quarry: down one step at a time, round the outside.
    [(-104, 0.2, 66), (-118, -1.5, 76), (-140, -4.0, 80), (-162, -6.0, 92)],
    [(-172, -6.0, 118), (-166, -8.0, 142), (-152, -10.5, 156), (-134, -12.0, 159)],
    [(-116, -12.0, 156), (-104, -14.0, 144), (-104, -16.5, 132), (-114, -18.0, 126)],
    # Canyon exits.
    [(-128, 0.4, -92), (-116, -1.5, -104), (-98, -7.0, -114), (-78, -10.6, -113)],
    [(70, 0.2, -66), (74, -2.5, -82), (72, -7.5, -96), (62, -11.0, -106)],
    [(108, 0.0, 64), (122, -2.0, 74), (140, -7.0, 82), (156, -11.4, 92)],
    [(118, 0.0, 176), (128, -2.0, 172), (142, -7.5, 158), (152, -10.6, 140)],
    # Mesas: a goat path each.
    [(-118, 0.5, -178), (-126, 3.0, -188), (-146, 9.0, -196), (-172, 15.0, -194), (-186, 20.5, -174), (-172, 21.6, -160)],
    [(166, 1.0, -106), (186, 5.0, -112), (200, 12.0, -134), (200, 19.0, -158), (188, 25.0, -176), (168, 27.6, -164)],
    [(-150, 0.4, 24), (-158, 3.0, 20), (-176, 7.5, 18), (-196, 12.0, 28), (-194, 14.4, 46), (-180, 14.6, 48)],
]
for r in ramps:
    h = ramp(h, r, 9.0)

# --- Pads under buildings ------------------------------------------------------------------------------------------

# id, x, z, yaw (degrees, Godot), pad half width, pad half depth, blend; y is taken from the ground unless given
S = []


def put(id, x, z, yaw=0.0, hx=0.0, hz=0.0, blend=5.0, y=None, **more):
    global h
    if hx > 0:
        blend += 5.0
        level = y if y is not None else float(np.median(h[box_dist(x, z, hx, hz, yaw) < 0.5]))
        h = flatten(h, box_dist(x, z, hx + 0.8, hz + 0.8, yaw), level, blend)
        y = level
    S.append(dict({"id": id, "x": round(float(x), 2), "z": round(float(z), 2), "yaw": yaw,
                   "y": None if y is None else round(float(y), 3), "snap": hx <= 0 and y is None}, **more))


# The bank Interstate 0 starts on. Steady climb, no kink at the bottom.
bank_s = np.linspace(0.0, FLY_BANK + 2.5, 40)
bank_y = FLY_Y * ndimage.gaussian_filter1d(np.clip((bank_s / FLY_BANK - 0.05) / 0.84, 0, 1), 2.0, mode="nearest")
h = earth(h, [(fly.at(s)[0], float(y) - 0.04, fly.at(s)[1]) for s, y in zip(bank_s, bank_y)], 6.2, 0.62)

RAIL = 0.0                                       # the whole railway on one level, before the pads
h = flatten(h, box_dist(-112, -18, 3.5, 74, 0), RAIL, 9.0)

# Town. Buildings face -Z when yaw is 0.
put("gas_station", -26, -24, 180, 17, 13, 4, 0.0)
put("earl_plinth", 13, -27, 180, 6, 6, 3, 0.0)
put("price_sign", 2, -10.5, 96)
put("diner", 33, 24, 8, 11, 6, 4, 0.0)
put("water_tower", 58, -46, 20, 7, 7, 5)
put("chapel", -78, -52, 200, 8, 10, 5)
for gx, gz, gy in [(-92, -48, 190), (-95, -53, 205), (-90, -57, 172), (-98, -60, 185), (-93, -64, 199), (-86, -68, 180)]:
    put("grave", gx, gz, gy)
put("trailer_home_a", -64, 34, 64, 8, 4, 4)
put("trailer_home_b", -34, 40, 97, 8, 4, 4)
put("shack", -8, 34, 20, 5, 5, 4)
put("outhouse", -17, 41, 140)
put("windpump", -128, 20, 0, 4, 4, 3)
put("billboard", -124, -26, 62, ad=1)
put("billboard", 41, -21, -62, ad=2)
put("billboard", 196, -14, -96, ad=3)
put("billboard", -52, -14, 118, ad=4)
put("billboard_ramp", 92, 8, -78, 7, 7, 4)

# Motel and its pool.
put("motel", 92, 84, 90, 23, 15, 5, 0.3)
put("pool", 84, 126, 14, 17, 12, 6, 0.0)

# Bridge: decks run along the road towards the gap.
bd = road.dir(road.s[np.argmin(np.abs(road.xz[:, 0] - 138.4))])
byaw = float(np.degrees(np.arctan2(-bd[0], -bd[1])))
a = np.array([138.4, -24.9]) - bd * 34.0
b = np.array([138.4, -24.9]) + bd * 34.0
for q, away in ((a, -1.0), (b, 1.0)):      # the ground behind an abutment is exactly as high as the road
    h = flatten(h, box_dist(q[0] + bd[0] * away * 4.0, q[1] + bd[1] * away * 4.0, 7.0, 4.0, byaw), 0.0, 6.0)
put("bridge_a", a[0], a[1], round(byaw, 2), 0, 0, 0, 0.03)
put("bridge_b", b[0], b[1], round(byaw + 180, 2), 0, 0, 0, 0.03)
put("ring_of_fire_tall", 138.4, -24.9, round(byaw, 2), 0, 0, 0, 4.2)

# Drive-in: the fallen screen throws you east, towards the mesa.
put("drive_in", 31, -174, -90, 18, 18, 7, 0.0)
put("projector_booth", -52, -170, -90, 5, 5, 4)
put("stunt_ramp_big", -18, -92, 0, 5, 9, 4)
put("stunt_ramp_big", -20, -146, 180, 5, 9, 4)
put("grandstand", -44, -146, 20, 8, 5, 4)

# Dry lake.
put("loop", 0, 160, 90, 10, 30, 6, -1.6)
put("plane_nose", 62, 180, 140)
put("plane_body", 58, 158, 82, 5, 9, 4, -1.6)
put("plane_tail", 40, 188, 60)

# Railway along the west: a goods train that was never collected. A bank of earth leads up to the roofs, and two holes in the
# train have to be jumped, one of them over the road.
for i in range(12):
    put("rail_track", -112 + i * 0.0, -84 + i * 12, 0, y=RAIL - 0.12)      # half sunk in, so that the road runs over it
ROOF = RAIL - 0.12 + 4.32
for z in (29.5, 15.6, -25.0, -52.6, -66.5):
    put("boxcar", -112, z, 0, y=RAIL - 0.12)
put("flat_car", -112, -80.4, 0, y=RAIL - 0.12)
put("tank_car", -101, -36, 24, 3, 7, 4, RAIL)          # off the rails, next to the hole it left
S[-1]["y"] = round(RAIL - 0.2, 3)          # its wheels are 0.2 m above its origin
up = []
for k in range(27):                              # 5 m hollow, 5 m straight, 14.5 m round with a radius of 50 m
    q = k * 25.4 / 26.0
    y = 0.029 * q * q if q < 5 else (0.725 + 0.29 * (q - 5) if q < 10.4 else 0.725 + 0.29 * 5.4 + 0.29 * (q - 10.4) - (q - 10.4) ** 2 / 100.0)
    up.append((-112, y, 62.0 - q))
rise = up[-1][1]
h = earth(h, [(x, y / rise * (ROOF - 0.08), z) for x, y, z in up], 2.3, 1.25)

# Quarry.
put("quarry_crusher", -190, 128, -90, 9, 9, 5)
put("quarry_conveyor", -158, 176, 40, 4, 15, 4)
put("dump_truck", QX - 27.7, QZ - 10.1, -20, y=-12.0)
put("dump_truck", -96, 180, -60, 6, 8, 3)

# Interstate 0: road decks that hang in the air, what holds them up, and a span that has come down at one end.
DECKS = []


def deck(x0, x1, lip=0.0, over=0.0, dive=0.0):
    a, b = fly_s(x0), fly_s(x1)
    n = max(2, int(round((b - a) / 1.0)))
    pts = []
    for k in range(n + 1):
        s = a + (b - a) * k / n
        x, z = fly.at(s)
        y = FLY_Y + lip * smooth(b - over, b + over * 0.55, s) / smooth(b - over, b + over * 0.55, b) if lip else FLY_Y
        y -= dive * smooth(2.6, 0.0, s - a)              # the first metres dive under the road that arrives
        pts.append([round(float(x), 3), round(float(y), 3), round(float(z), 3)])
    DECKS.append({"pts": pts})
    return pts


def end_of(pts, last):
    """Where a deck stops: position, the way it points out into the air, and how much it points up."""
    p, q = (np.array(pts[-1]), np.array(pts[-2])) if last else (np.array(pts[0]), np.array(pts[1]))
    d = (p - q) / np.linalg.norm(p - q)
    return p, float(np.degrees(np.arctan2(-d[0], -d[2]))), float(np.degrees(np.arcsin(d[1])))


def broken(pts, last, kind="flyover_break"):
    p, yaw, pitch = end_of(pts, last)
    S.append({"id": kind, "x": round(float(p[0]), 3), "z": round(float(p[2]), 3), "yaw": round(yaw, 2), "pitch": round(pitch, 2),
              "y": round(float(p[1]), 3), "snap": False})


PIERS = []


def pier(pts, x):
    k = int(np.argmin([abs(p[0] - x) for p in pts]))
    p, q = np.array(pts[max(k - 1, 0)]), np.array(pts[min(k + 1, len(pts) - 1)])
    d = q - p
    PIERS.append((pts[k][0], pts[k][2], float(np.degrees(np.arctan2(-d[0], -d[2])))))
    S.append({"id": "flyover_pier" if len(PIERS) % 2 else "flyover_pier_b", "x": pts[k][0], "z": pts[k][2], "yaw": round(PIERS[-1][2], 2), "y": round(pts[k][1] - 1.5, 3), "snap": False})


west = deck(-42, -20, dive=0.5)
island = deck(-4, 12)
east = deck(36, 59, 1.2, 8.5)
pier(west, -22)
pier(island, -2.2)
pier(island, 10.2)
pier(east, 37.6)
pier(east, 56.8)
broken(west, True)
broken(island, False, "flyover_break_b")
broken(island, True)
broken(east, True, "flyover_break_b")
# The span between the island and the last piece lies on the ground at one end: a way up from below.
lo, hi = fly.at(fly_s(12.8)), fly.at(fly_s(35.95))
n = 24
DECKS.append({"pts": [[round(lerp(lo[0], hi[0], k / n), 3), round(lerp(0.02, FLY_Y - 0.03, k / n), 3), round(lerp(lo[1], hi[1], k / n), 3)] for k in range(n + 1)],
              "fallen": True})

# Stunts. Every one has a name, a board in front of it and a prize; what it takes is written in JUMPS below.
def ramp_at(kind, x, z, yaw, y=None):
    big = kind == "stunt_ramp_big"
    if y is None:
        put(kind, x, z, yaw, 5 if big else 4, 9 if big else 5, 3)
    else:
        put(kind, x, z, yaw, y=y)


def ahead(x, z, yaw, d):
    a = np.radians(yaw)
    return x - np.sin(a) * d, z - np.cos(a) * d


W_IN = 41.5                                      # from the needle back to the ramp in front of it
ramp_at("stunt_ramp", *ahead(*WIDOW, 135, W_IN), -45)
ramp_at("stunt_ramp", *ahead(*WIDOW, -45, W_IN), 135)
ramp_at("stunt_ramp", 118.6, 46.4, -76)          # over the canyon to the dunes
ramp_at("stunt_ramp_big", -56.5, 129.8, 88.5)    # into the bull's eye
ramp_at("stunt_ramp_big", 65.0, 19.0, 6.2)       # to the top of the water tower
top = float(np.median(h[np.hypot(X - 131, Z + 157) < 5]))
h = flatten(h, box_dist(131, -157, 5, 6, 80), top, 3.0)
ramp_at("stunt_ramp", 131, -157, 80, y=top)      # off the big mesa, down to the drive-in
ramp_at("stunt_ramp", -131, 61, 71)              # up the wall of the small mesa

for i, (x, z, y) in enumerate([(-176, -20, 75), (-60, -4, -80), (86, -25, 100), (180, -40, 78), (52, 10, -100), (-128, -4, -96)]):
    put("road_sign_" + "abcd"[i % 4], x, z, y)
for x, z, y in [(-70, 10, 0), (-20, 12, 0), (28, -7, 180), (72, -1, 0), (-134, -23.5, 180)]:
    put("street_light_old", x, z, y)
for x, z in [(-140, -30), (-60, 96), (30, 120), (190, 20), (-196, -90), (72, -140)]:
    put("cattle_skull_post", x, z, float(rng.uniform(0, 360)))

# A telegraph line beside the road. The game strings wires from each pole to the next one of the same line.
def along_road(x, off):
    s = float(road.s[np.argmin(np.abs(road.xz[:, 0] - x))])
    (px, pz), d = road.at(s), road.dir(s)
    return px - d[1] * off, pz + d[0] * off, round(float(np.degrees(np.arctan2(-d[0], -d[1]))), 1)


for line, xs in enumerate([(-226, -196, -166, -135, -101, -75, -46, -14, 16, 47, 80), (184, 214)]):
    for x in xs:
        put("telegraph_pole", *along_road(x, 12.0), wire=line)
# Where the road leaves the table.
for x in (-217, 217):
    for off in (-3.15, 0.0, 3.15):
        q = along_road(x, off)
        put("barrier_concrete", q[0], q[1], q[2] + float(rng.uniform(-7, 7)))
g = fly.at(FLY_BANK + 2.5)
gd = fly.dir(FLY_BANK + 2.5)
put("gantry_sign", g[0], g[1], round(float(np.degrees(np.arctan2(-gd[0], -gd[1]))), 2), y=FLY_Y)
put("start_gate", -146, -40, 0, ad="start_gate")
put("track_lights", -138.5, -56, 90)
put("track_lights", -190.5, -76, -90)
put("track_lights", -28.5, -92, 40)
put("car_transporter", -88, 14, 90, 3, 10, 4)     # the other way over the train
put("wreck_car_a", -11, 90.5, 35)                 # they tried
put("wreck_car_b", 68, 101.5, -60)
put("wreck_car_b", -207, -48, 112)
put("wreck_car_a", 176, 84, 200)

# Things that exist to be driven through. They stand in nobody's way: the game lets them fly, and the car notices nothing.
LITTER = []


def litter(kind, x, z, yaw=None, y=None):
    LITTER.append([kind, round(float(x), 2), round(float(z), 2), round(float(rng.uniform(0, 360) if yaw is None else yaw))] + ([] if y is None else [round(float(y), 2)]))


for x in (-211, 211):                             # before the end of the road
    for off in (-4.4, -2.2, 0.0, 2.2, 4.4):
        litter("traffic_cone", *along_road(x, off)[:2])
for x, side in ((97, 1), (181, -1)):              # BRIDGE OUT, more or less
    for off in (-3.0, 0.0, 3.0):
        litter("barrier_plastic", *along_road(x, off))
    for off in (-4.8, -1.5, 1.5, 4.8):
        litter("traffic_cone", *along_road(x - 4 * side, off)[:2])
q, qd = fly.at(7.0), fly.dir(7.0)                 # the way up to Interstate 0 is closed. Always was
for off in (-2.6, 0.0, 2.6):
    litter("barrier_plastic", q[0] - qd[1] * off, q[1] + qd[0] * off, np.degrees(np.arctan2(-qd[0], -qd[1])))
for ang in np.linspace(0, 2 * np.pi, 9)[:-1]:     # roadworks round the wreck under the gap
    litter("traffic_cone", -11 + 5.2 * np.cos(ang), 90.5 + 4.4 * np.sin(ang))
for x, z in [(-44.5, -14), (-46, -15.2), (-44.8, -16.4), (-45.5, -31), (-47, -30), (-8.5, -39), (-7.2, -38), (22, 34), (23.4, 34.8), (-13, 27), (111, 63), (112.4, 64), (110.6, 65.2),
             (-45, -164), (-44, -165.6), (-171, 118), (-170, 119.6), (-172.6, 119.8), (-150, 168), (-148.4, 168.8), (-86, 172), (64, 150), (66.5, 152), (52, 150), (47, 156), (70, 166)]:
    litter("drum_barrel", x, z)
for x, z in [(-121, 31), (-123.6, 32), (-122, 34.4), (-2, 42), (0.6, 43), (-71, 44), (-69, 46)]:
    litter("hay_bale", x, z)
for k in range(12):                               # round the bull's eye, open where people come from
    ang = np.radians(30 * k)
    if np.cos(ang) < 0.8:
        litter("hay_bale", -128 + 13.5 * np.cos(ang), 128 + 13.5 * np.sin(ang), -np.degrees(ang) + 90)
for s in list(np.linspace(62, 118, 11)) + list(np.linspace(178, 200, 4)):      # the outside of the bends of the dirt track
    (px, pz), d = moto.at(s), moto.dir(s)
    litter("tyre_stack", px + d[1] * 7.0, pz - d[0] * 7.0)
for x, z, yaw, wide in [(-18, -92, 0, 4.6), (-20, -146, 180, 4.6), (-56.5, 129.8, 88.5, 4.6), (65, 19, 6.2, 4.6), (118.6, 46.4, -76, 3.4)]:
    ang = np.radians(yaw)
    for e in (-1, 1):
        litter("tyre_stack", x + np.cos(ang) * wide * e + np.sin(ang) * 6.0, z - np.sin(ang) * wide * e + np.cos(ang) * 6.0)
for x, z in [(-104.5, -78), (-105, -74.5), (-176, 138), (-173.5, 140), (-165, 164), (-40, -36.5), (70, 154), (48, 162), (108, 104), (-86, 40)]:
    litter("pallet_stack", x, z)
for x, z in [(-179, 113), (-182, 111.5), (-104, -70), (-140, 170), (-137.6, 171.4), (56, 170), (-20, 27)]:
    litter("cable_spool", x, z)

# What it takes to be paid: leave the ground in one of the places `a`, touch it again in one of `b` (x, y, z, radius). `both`: the
# other way round counts as well. `through`: fly through this. run, v and how are for the test driver (tools/dev/jumps.gd):
# start here, reach this speed, and what the finger does at the edge. sign: where the board stands and which way it faces.
JUMPS = []


def jump(id, title, skulls, a, b, run, v, how="roll", both=False, through=None, sign=None, lane=None):
    if not isinstance(run, list):
        run = [run, (a[0][0], a[0][2])]
    j = {"id": id, "title": title, "skulls": skulls, "a": [[round(float(q), 2) for q in p] for p in a], "b": [[round(float(q), 2) for q in p] for p in b],
         "both": both, "run": [[round(float(q), 2) for q in p] for p in run], "v": v, "how": how}
    if through:
        j["through"] = [round(float(q), 2) for q in through]
    if lane:
        j["lane"] = [round(float(q), 1) for q in lane]
    if sign:
        x, z, yaw, picture = sign
        put("jump_sign", x, z, yaw, ad=picture)
    JUMPS.append(j)


def beside(x, z, yaw, back, right):
    """A place beside the run-up of a ramp at x, z: so far before it, so far to the right of it."""
    a = np.radians(yaw)
    return (x + np.sin(a) * back + np.cos(a) * right, z + np.cos(a) * back - np.sin(a) * right, yaw)


p20, p36, p59, p4 = (fly.at(fly_s(x)) for x in (-20, 36, 59, 4))
jump("refunds", "NO REFUNDS", 2, [(p20[0], FLY_Y, p20[1], 7), (p36[0], FLY_Y, p36[1], 7)], [(p4[0], FLY_Y, p4[1], 10)],
     [fly.at(s) for s in np.linspace(6, fly_s(-20.5), 12)], 31, "tap", sign=beside(-63, 70, -58, 4, 9) + ("jump_refunds",))
jump("vacancy", "NO VACANCY", 3, [(p59[0], 9.1, p59[1], 9), (30, 6, 98, 9)], [(92, 4.5, 99, 12), (98, 4.5, 88, 12)],
     [(-32, 101), (-2, 93.3), (10, 95.5), fly.at(fly_s(20)), fly.at(fly_s(40)), fly.at(fly_s(58.7))], 32, "roll")
jump("train", "THE 3:10 TO NOWHERE", 2, [(-112, ROOF, 9.5, 6), (-112, ROOF, -46, 6)], [(-112, ROOF, -25, 8.5)], (-112, 74), 31, "tap",
     sign=beside(-112, 62, 0, 1, 8) + ("jump_train",), lane=(-112, 80, -112, 60))
jump("widow", "WIDOW ROCK", 4, [ahead(*WIDOW, 135, W_IN - 5)[:1] + (2.6,) + ahead(*WIDOW, 135, W_IN - 5)[1:] + (9,), ahead(*WIDOW, -45, W_IN - 5)[:1] + (2.6,) + ahead(*WIDOW, -45, W_IN - 5)[1:] + (9,)],
     [(WIDOW[0], 3.4, WIDOW[1], 8.5)], ahead(*WIDOW, 135, W_IN + 34), 30, "roll", sign=beside(*ahead(*WIDOW, 135, W_IN), -45, 13, 8) + ("jump_widow",),
     lane=ahead(*WIDOW, 135, W_IN + 34) + ahead(*WIDOW, -45, W_IN + 20))
jump("bullseye", "BULL'S EYE", 4, [ahead(-56.5, 129.8, 88.5, 8)[:1] + (5.4,) + ahead(-56.5, 129.8, 88.5, 8)[1:] + (10,)], [(BULL[0], 1.6, BULL[1], 9.5)],
     ahead(-56.5, 129.8, 88.5, -44), 35.5, "roll", sign=beside(-56.5, 129.8, 88.5, 20, 10) + ("jump_bullseye",), lane=ahead(-56.5, 129.8, 88.5, -46) + (-68, 130))
jump("casket", "CLOSED CASKET CANYON", 2, [(-18, 5.4, -100, 9)], [(-20, 1.5, -150, 17)], (-17, -56), 31, "roll", both=True,
     sign=beside(-18, -92, 0, 17, 10) + ("jump_casket",))
jump("network", "OUT OF NETWORK", 3, [ahead(118.6, 46.4, -76, 5)[:1] + (2.6,) + ahead(118.6, 46.4, -76, 5)[1:] + (9,)],
     [ahead(118.6, 46.4, -76, 55)[:1] + (0.5,) + ahead(118.6, 46.4, -76, 55)[1:] + (16,)], ahead(118.6, 46.4, -76, -26), 33, "hold",
     sign=beside(118.6, 46.4, -76, 12, 8) + ("jump_network",), lane=ahead(118.6, 46.4, -76, -28) + ahead(118.6, 46.4, -76, 70))
jump("lastcall", "LAST CALL", 5, [ahead(65, 19, 6.2, 8)[:1] + (5.4,) + ahead(65, 19, 6.2, 8)[1:] + (10,)], [], ahead(65, 19, 6.2, -64), 46.5, "roll",
     through=(58, 24.4, -46, 5.5), sign=beside(65, 19, 6.2, 22, -10) + ("jump_lastcall",), lane=ahead(65, 19, 6.2, -66) + (64, 10))
jump("matinee", "MATINEE", 3, [ahead(131, -157, 80, 5)[:1] + (top + 2.6,) + ahead(131, -157, 80, 5)[1:] + (9,)], [(33, 5, -174, 18), (17, 0.4, -176, 18)],
     ahead(131, -157, 80, -36), 42, "roll", sign=beside(131, -157, 80, 8, 8) + ("jump_matinee",))
b0 = np.array([138.4, -24.9]) - bd * 9.0
b1 = np.array([138.4, -24.9]) + bd * 9.0
jump("ring", "RING OF FIRE", 2, [(b0[0], 2.2, b0[1], 14)], [(b1[0], 2.2, b1[1], 24)],
     [road.at(road.s[np.argmin(np.abs(road.xz[:, 0] - x))]) for x in (80, 90, 100, 110, 120, 128)], 32, "roll", both=True)

# Dirt jumps in the west: north through the first, up the foot of the mesa and round, back over the double. In the middle a
# heap that throws you straight up.
h = dirt_jump(h, -146, -49, 0, [("up", 11, 2.1), ("to", 15, 2.1), ("down", 11, 0.0)], 5.0)
h = dirt_jump(h, -183, -98, 180, [("up", 12, 2.7), ("to", 1.6, 0.0), ("to", 14.8, 0.0), ("to", 1.6, 2.7), ("down", 13, 0.0)], 5.0)
heap = np.hypot(X + 164, Z + 74)
h = np.where(heap < 15.0, np.maximum(h, 0.4 + np.where(heap < 3.0, 5.2, arc_profile(15.0 - heap, 12.0, 5.2))), h)

# Knolls round the town: a soft side to drive up and a short one to fly off. (x, z, length, height, way)
for kx, kz, kr, ky, kw in [(-46, -52, 10, 1.7, 40), (-14, -62, 9, 1.5, -100), (30, -66, 11, 2.0, 80), (-92, -22, 9, 1.6, -60), (-58, 16, 8, 1.4, 90),
                           (4, 62, 9, 1.6, 170), (38, 60, 11, 2.1, -90), (-28, 62, 9, 1.7, 60), (86, 44, 9, 1.6, 30), (-4, 116, 10, 1.8, 180),
                           (40, 118, 9, 1.7, 100), (-66, 118, 10, 1.9, -80), (108, -8, 9, 1.4, -110), (-96, -100, 9, 1.8, 0), (182, 60, 11, 2.2, 10),
                           (190, 130, 11, 2.3, 170), (86, -158, 10, 1.9, 90), (-70, -140, 10, 1.8, -90)]:
    ka = np.radians(kw)
    ku = (X - kx) * -np.sin(ka) + (Z - kz) * -np.cos(ka)
    kv = (X - kx) * np.cos(ka) + (Z - kz) * -np.sin(ka)
    kk = np.hypot(np.where(ku < 0, ku / (kr * 1.15), ku / (kr * 0.55)), kv / (kr * 0.85))
    h += ky * smooth(1.0, 0.0, kk)

# --- Last touches on the shape --------------------------------------------------------------------------------------

raw = h.copy()
wild = smooth(0.0, 1.0, slope(ndimage.gaussian_filter(h, 2.0)) * 1.4 - 0.55)
keep = np.minimum(1.0, smooth(10, 20, rd)) * (1 - track_mask) * wild
# Walls you ride stay smooth; the wild slopes get gullies.
ridden = np.maximum(smooth(edge + 6, edge + 1, cd), smooth(QR + 6, QR + 1, qr)) * smooth(6.0, 10.0, rocky)
h = hydraulic(h, keep * (0.55 - 0.47 * ridden) * np.where(rocky < 9.0, 0.5, 1.0), 45000, 9)
h = lerp(h, ndimage.gaussian_filter(h, 1.6), ridden * 0.6)
# Take the 1 m stair-stepping out of everything drivable but keep the lips readable. What was shovelled along the grid has none.
shovelled = np.maximum(smooth(9.0, 6.5, np.minimum(np.abs(X + 146), np.abs(X + 183)) + np.maximum(np.abs(Z + 72) - 30, 0)),
                       smooth(5.0, 3.5, np.abs(X + 112) + np.maximum(np.abs(Z - 46) - 10, 0)))
h = lerp(h, ndimage.gaussian_filter(h, 0.85), 0.85 - 0.55 * shovelled)

# The foot of the rim is exactly 0 all the way round.
h = lerp(0.0, h, smooth(-1.0, 13.0, inset))

# Storm drain. Its mouths sit on flat ground, and earth lies against the back of each headwall, over the pipe and down both
# sides, the way a culvert is built. What is left open between that earth and the headwall is filled by a block of concrete
# (game_map.gd, _collar).
holes = np.zeros((N, N), bool)
MOUTHS = []
COLLARS = []
FLOOR = -12.0
COVER = -0.35                                    # the pipe reaches up to -1.5, the headwall to 0.24
WALL = 9.3                                       # half the width of the headwall
BEHIND = 3.4                                     # where the cover begins, seen from the mouth
for s0, sgn in [(0.0, -1), (tunnel.len, 1)]:
    px, pz = tunnel.at(s0)
    tx, tz = tunnel.dir(s0) * sgn
    u = (X - px) * tx + (Z - pz) * tz
    v = np.abs(-(X - px) * tz + (Z - pz) * tx)
    # Along the pipe itself, because it bends. Beside the headwall the earth runs on to its back face and round its ends.
    beside = COVER - 1.1 * np.hypot(np.maximum(v - WALL, 0.0), np.maximum(u - 0.3, 0.0)) - 2.2 * np.maximum(9.9 - v, 0.0) * (u > 0.3)
    over = COVER - 1.1 * np.maximum(td - WALL, 0.0)
    way = ts if s0 == 0.0 else tunnel.len - ts
    mound = np.where((way > BEHIND) & (way < 45.0) & (u < -BEHIND * 0.7), over, -99.0)
    mound = np.maximum(mound, np.where((v > 8.0) & (u > -14.0) & (u < 14.0), beside, -99.0))
    h = np.maximum(h, mound)

# Level ground around the window in the middle of the drain: the paving there is flat.
wx, wz = 8.0, 56.0
wd = np.hypot(X - wx, Z - wz)
h = lerp(-0.2, h, smooth(8.6, 19.0, wd))

line_h = ndimage.map_coordinates(h, [tunnel.xz[:, 1] + HALF, tunnel.xz[:, 0] + HALF], order=1, mode="nearest")
under = np.where(line_h > -0.9)[0]
s_a, s_b = tunnel.s[under[0]], tunnel.s[under[-1]]
along = (ts > 1.4) & (ts < tunnel.len - 1.4)
open_cut = (td < 5.7) & ((ts < s_a) | (ts > s_b)) & along
h = np.where(open_cut, np.minimum(h, FLOOR - 0.7), h)
for sc, sgn in [(s_a, 1), (s_b, -1)]:
    # Only the step itself is cut away, never more: every cell that touches a hole loses its collision. The collar and the
    # slab behind it cover what is missing.
    into = (ts - sc) * sgn
    holes |= (into >= 0.0) & (into < 1.45) & (td < 5.9)
    px, pz = tunnel.at(sc + sgn * 0.4)
    tx, tz = tunnel.dir(sc)
    COLLARS.append({"x": round(float(px), 3), "z": round(float(pz), 3), "yaw": round(float(np.degrees(np.arctan2(-tx, -tz))), 3),
                    "top": round(COVER + 0.22, 2), "front": round(float(min(sc, tunnel.len - sc)) + 0.4 + 1.4, 2)})
for s0, sgn in [(0.0, -1), (tunnel.len, 1)]:
    px, pz = tunnel.at(s0)
    tx, tz = tunnel.dir(s0) * sgn
    # Local frame: u along the way out, v across.
    u = (X - px) * tx + (Z - pz) * tz
    v = -(X - px) * tz + (Z - pz) * tx
    front = (u > -3.0) & (u < 16.0) & (np.abs(v) < 7.0 + np.clip(u, 0, 16) * 0.3)
    k = ndimage.gaussian_filter(front.astype(float), 0.8)
    h = lerp(h, np.minimum(h, FLOOR), smooth(0.25, 0.7, k))
    fill = smooth(20.0, 9.0, u) * smooth(-2.0, 0.0, u) * smooth(19.0, 10.0, np.abs(v))      # what lies too low is filled up
    h = np.maximum(h, lerp(h, FLOOR, fill))
    # Earth against the outside of the wings, as high as they are and sloping away from them. Without it there is a slot
    # between wing and bank that a car gets into and not out of.
    wing = np.interp(u, [1.0, 2.2, 3.75, 5.75, 6.75, 8.3], [9.3, 6.2, 6.9, 8.05, 8.5, 8.8])
    crest = np.interp(u, [1.0, 2.75, 3.75, 4.75, 5.75, 6.75, 7.75, 9.5, 11.0], [5.4, 4.6, 4.0, 3.35, 2.65, 2.0, 1.2, 0.4, -0.2])
    berm = FLOOR + crest - np.maximum(np.abs(v) - wing - 1.8, 0.0) * 0.55
    side = (u > 0.4) & (u < 11.0) & (np.abs(v) > wing + 0.25) & (np.abs(v) < 20.0)
    h = np.where(side, np.maximum(h, berm), h)
    MOUTHS.append({"x": round(float(px), 3), "z": round(float(pz), 3), "y": FLOOR,
                   "yaw": round(float(np.degrees(np.arctan2(-tx, -tz))), 3)})

hole_c = wd < 4.4
holes |= hole_c

# Swimming pool: every cell that touches a hole goes, and the paving reaches 1.8 m out, so mark what lies inside the rim.
with open(OUT + "/../../assets/structures/pool.json", encoding="utf-8") as f:
    rim = json.load(f)["rim"]
for s in S:
    if s["id"] == "pool":
        t = np.radians(s["yaw"])
        lx = (X - s["x"]) * np.cos(t) - (Z - s["z"]) * np.sin(t)
        lz = (X - s["x"]) * np.sin(t) + (Z - s["z"]) * np.cos(t)
        dry = np.zeros((N, N), bool)
        for (x0, z0), (x1, z1) in zip(rim, rim[1:] + rim[:1]):
            if z0 != z1:
                dry ^= ((z0 > lz) != (z1 > lz)) & (lx < (x1 - x0) * (lz - z0) / (z1 - z0) + x0)
        holes |= dry

# --- Surfaces ------------------------------------------------------------------------------------------------------

sl = slope(h)
view = sky_view(h)
sun = sun_visibility(h, TO_SUN)

gravel = np.clip(0.30 + fbm(33, 4, 91) * 1.1 + smooth(0.18, 0.6, sl) * 0.7, 0, 1)
gravel = np.maximum(gravel, smooth(edge + 7, edge - 2, cd) * 0.85)
gravel = np.maximum(gravel, smooth(QR + 6, QR - 2, qr) * 0.9)
mud = smooth(1.12, 0.92, lake + noise(9, 55) * 0.06)
mud = np.maximum(mud, smooth(floor_w + 1.5, floor_w - 2.5, cd + noise(7, 58) * 1.2) * 0.75)
dirt = np.clip(track_mask * (0.8 + noise(6, 60) * 0.3), 0, 1)
dirt = np.maximum(dirt, smooth(9.5, 6.0, rd + noise(6, 61) * 1.3) * 0.75)
yard = np.maximum(smooth(3.0, 0.0, box_dist(-26, -22, 19, 16, 0)), smooth(3.0, 0.0, box_dist(33, 20, 13, 11, 8)))
yard = np.maximum(yard, smooth(3.0, 0.0, box_dist(88, 92, 24, 26, 0)))
yard = np.clip(yard + noise(8, 63) * 0.35 * (yard > 0.02), 0, 1)
scorch = np.zeros((N, N))
for sx, sz, sr in [(58, 164, 17), (QX - 14, QZ + 8, 6), (-34, 44, 7), (60, 8, 6), (-11, 91, 7), (68, 101, 8), (-112, -38, 6)]:
    scorch = np.maximum(scorch, smooth(sr, sr * 0.35, np.hypot(X - sx, Z - sz) + noise(4, 71) * 1.6))

splat = np.stack([gravel, mud, dirt, yard], axis=-1)
Image.fromarray((np.clip(splat, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT + "/splat.png")
macro = np.clip(0.5 + fbm(60, 4, 101) * 0.55, 0, 1)
masks = np.stack([view, sun, scorch, macro], axis=-1)
Image.fromarray((np.clip(masks, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT + "/masks.png")
on_bank = (fd < rd) & (fs < FLY_BANK + 2.0)
# Where the two roads' halves meet the sign flips from one sample to the next. Far from both the numbers are huge, so the zero in
# between is too narrow to be seen.
road_d = np.where(on_bank, fd * np.where(fside == 0, 1, fside), rd * np.where(rside == 0, 1, rside))
road_d = np.where((np.minimum(np.where(on_bank, fd, 1e9), rd) > 9.0) | ((gap > 0) & ~on_bank), 4000.0 * np.where(road_d < 0, -1, 1), road_d)
road_tex = np.stack([road_d,
                     np.where(on_bank, fs, rs)], axis=-1).astype("<f4")
road_tex.tofile(OUT + "/road.f32")

# --- Navigation: 4 m cells. 0 blocked, 1..255 walking ease ------------------------------------------------------------

blocked = np.zeros((N, N), bool)
FOOT = {"gas_station": [(-4.75, 4.85, 2.3, 4.6), (4.75, 4.85, 2.3, 4.6), (-4, -4.8, 0.7, 3.9), (4, -4.8, 0.7, 3.9)], "earl_plinth": [(0, 0, 4.4, 4.4)], "diner": [(0, 0, 9.4, 3.2)], "water_tower": [(0, 0, 4.5, 4.5)],
        "chapel": [(0, 0, 4, 6.5)], "trailer_home_a": [(0, 0, 6.5, 2.2)], "trailer_home_b": [(0, 0, 6.5, 2.2)], "shack": [(0, 0, 3.4, 3)],
        "motel": [(-16.7, 0, 3.6, 11.1), (-5.4, 7.5, 7.7, 3.7), (12.3, 7.5, 6.0, 3.7)], "drive_in": [(0, 0, 17.5, 16)], "projector_booth": [(0, 0, 3.5, 3.5)], "loop": [(0, 0, 9, 9)],
        "plane_body": [(0, 0, 3.8, 7)], "plane_nose": [(0, 0, 3.5, 5)], "plane_tail": [(0, 0, 4, 6)], "quarry_crusher": [(0, 0, 7.5, 7.5)],
        "quarry_conveyor": [(0, 0, 2.4, 14)], "dump_truck": [(0, 0, 4, 6.5)], "boxcar": [(0, 0, 1.7, 6.6)], "tank_car": [(0, 0, 1.6, 6)],
        "flat_car": [(0, 0, 1.7, 6.6)], "billboard_ramp": [(0, 0, 6.5, 6)], "stunt_ramp_big": [(0, 0, 4, 7)], "stunt_ramp": [(0, 0, 3, 4)],
        "grandstand": [(0, 0, 6, 3)], "pool": [(0, 0, 13, 7.5)], "windpump": [(0, 0, 2, 2)]}
FOOT.update({"flyover_pier": [(-4.4, 0, 0.9, 0.9), (4.4, 0, 0.9, 0.9)], "flyover_pier_b": [(-4.4, 0, 0.9, 0.9), (4.4, 0, 0.9, 0.9)], "car_transporter": [(0, 0, 2.2, 8.5)], "wreck_car_a": [(0, 0, 1.0, 2.3)],
             "wreck_car_b": [(0, 0, 1.0, 2.3)], "outhouse": [(0, 0, 0.9, 1.0)], "barrier_concrete": [(0, 0, 1.6, 0.4)],
             "start_gate": [(-5.4, 0, 0.8, 0.7), (5.4, 0, 0.8, 0.7)], "grave": [(0, 0, 1.5, 0.6)],
             "billboard": [(x, z, 0.5, 0.5) for x in (-5.4, -2.7, 0, 2.7, 5.4) for z in (0.2, 2.2)], "ring_of_fire_tall": [(0, 0, 6.5, 4.5)]})
for s in S:
    t = np.radians(s["yaw"])
    for fx, fz, hx, hz in FOOT.get(s["id"], []):
        blocked |= box_dist(s["x"] + fx * np.cos(t) + fz * np.sin(t), s["z"] - fx * np.sin(t) + fz * np.cos(t), hx, hz, s["yaw"]) < 0.1
# The skirt of the storm drain's mouths is a wall from outside.
for s0, sgn in [(0.0, -1), (tunnel.len, 1)]:
    px, pz = tunnel.at(s0)
    tx, tz = tunnel.dir(s0) * sgn
    u = (X - px) * tx + (Z - pz) * tz
    v = np.abs(-(X - px) * tz + (Z - pz) * tx)
    blocked |= (u > 0.6) & (u < 2.8) & (v > 5.0) & (v < 9.6)
    blocked |= (u >= 2.8) & (u < 8.4) & (v > 4.6 + 0.5 * (u - 2.8)) & (v < np.interp(u, [2.2, 3.75, 5.75, 8.3], [6.6, 7.3, 8.5, 9.2]))
# Under the fallen span there is no room to stand.
blocked |= box_dist(lerp(lo[0], hi[0], 0.2), lerp(lo[1], hi[1], 0.2), 5.6, 5.0, float(np.degrees(np.arctan2(-(hi[0] - lo[0]), -(hi[1] - lo[1]))))) < 0.1

to_save = h.copy()
save_f32(OUT + "/height.f32", to_save)
Image.fromarray((holes * 255).astype(np.uint8), "L").save(OUT + "/holes.png")
Image.fromarray((blocked * 255).astype(np.uint8), "L").save(OUT + "/blocked.png")

# --- Plants, rocks and rubbish ----------------------------------------------------------------------------------------

def ground(x, z):
    return float(ndimage.map_coordinates(h, [[z + HALF], [x + HALF]], order=1, mode="nearest")[0])


def val(a, x, z):
    return a[int(np.clip(round(z + HALF), 0, N - 1)), int(np.clip(round(x + HALF), 0, N - 1))]


free = np.ones((N, N))
free *= smooth(8.5, 12.0, rd)
free *= 1.0 - np.clip(track_mask * 1.4, 0, 1)
free *= (inset > 1.0)
for s in S:
    pads = {"motel": 26, "gas_station": 20, "drive_in": 26, "loop": 34, "diner": 13, "pool": 18, "plane_body": 11, "boxcar": 7.5, "tank_car": 7.5,
            "flat_car": 7.5, "rail_track": 5.0, "quarry_crusher": 12, "quarry_conveyor": 15, "bridge_a": 15, "bridge_b": 15, "chapel": 10}.get(s["id"], 7.0)
    free *= (np.hypot(X - s["x"], Z - s["z"]) > pads)
for k in LITTER:
    free *= (np.hypot(X - k[1], Z - k[2]) > 1.6)
free *= ~ndimage.binary_dilation(holes, iterations=6)
for m in MOUTHS:                                 # nothing grows in the mouths of the storm drain
    free *= np.hypot(X - m["x"], Z - m["z"]) > 13
# Landing and approach lanes stay clear.
free *= (fd > 10) & (moto.field()[0] > 8) & (rocky > 8)
free *= ~((np.abs(X + 112) < 8) & (np.abs(Z + 14) < 78))
LANES = [(-60, 14, -142, 14, 5), (-18, -60, -20, -170, 9), (31, -174, 120, -174, 14), (-60, 160, 60, 160, 10), (60, 158, 100, 156, 8), (138, -60, 138, 20, 12)]
for j in JUMPS:
    if j.get("lane"):
        LANES.append(tuple(j["lane"]) + (8,))
for ax, az, bx, bz, w in LANES:
    d, _, _, _ = Path([(ax, az), ((ax + bx) / 2, (az + bz) / 2), (bx, bz)]).field()
    free *= (d > w)

props = []


def scatter(ids, count, weight, scale, sink=0.0, tilt=0.0, spacing=3.0, solid=False, far=0):
    """Weighted dart throwing."""
    w = np.clip(weight * free, 0, None).ravel()
    if w.sum() <= 0:
        return
    pick = rng.choice(N * N, size=count * 6, p=w / w.sum())
    placed = []
    for k in pick:
        if len(placed) >= count:
            break
        x = k % N - HALF + rng.uniform(-0.5, 0.5)
        z = k // N - HALF + rng.uniform(-0.5, 0.5)
        if spacing > 0 and any((x - q[0]) ** 2 + (z - q[1]) ** 2 < spacing * spacing for q in placed[-900:]):
            continue
        placed.append((x, z))
        sc = rng.uniform(*scale)
        props.append([ids[rng.integers(len(ids))], round(x, 2), round(ground(x, z) - sink * sc, 2), round(z, 2), round(rng.uniform(0, 360)), round(sc, 2),
                      1 if solid else 0])


open_ground = smooth(0.55, 0.2, sl)
patch = np.clip(noise(31, 201) * 0.9 + 0.35, 0, 1)
patch2 = np.clip(noise(24, 203) * 0.9 + 0.25, 0, 1)
not_lake = smooth(0.95, 1.25, lake)
scatter(["shrub_02:0", "shrub_02:1", "shrub_02:2", "shrub_04:0", "shrub_04:1"], 1500, open_ground * patch * not_lake, (0.7, 1.5), 0.05, spacing=1.6)
scatter(["wild_rooibos_bush:0", "searsia_burchellii:0"], 380, open_ground * patch2 * not_lake, (0.6, 1.15), 0.08, spacing=3.5)
scatter(["dry_branches_medium_01:0"], 220, open_ground * not_lake, (0.7, 1.4), 0.03, spacing=4)
scatter(["namaqualand_rocks_01:0"], 520, (0.25 + smooth(0.25, 0.8, sl) * 1.6) * not_lake * smooth(0.2, 0.6, gravel), (0.5, 1.4), 0.1, spacing=3)
foot = np.exp(-((m1 - 41) / 5.0) ** 2) + np.exp(-((m2 - 47) / 6.0) ** 2) + np.exp(-((m3 - 28) / 4.5) ** 2)
scatter(["namaqualand_boulder_02:0", "namaqualand_boulder_03:0", "namaqualand_boulder_04:0", "namaqualand_boulder_05:0", "namaqualand_boulder_06:0"], 95,
        foot * smooth(1.6, 0.9, sl) + 0.012 * open_ground * not_lake, (0.7, 1.9), 0.25, spacing=9, solid=True)
scatter(["quiver_tree_01:0", "quiver_tree_02:0"], 62, open_ground * not_lake * smooth(0.75, 1.3, town), (0.8, 1.5), 0.05, spacing=13, solid=True)
scatter(["dead_quiver_trunk:0", "dead_tree_trunk_02:0"], 34, open_ground, (0.8, 1.3), 0.05, spacing=14, solid=True)

# Kinds as in run/loot.gd: 1 small battery, 2 big one, 3 medkit, 4 crate.
PRIZES = []


def prize(kind, x, y, z):
    PRIZES.append([kind, round(float(x), 2), round(float(y), 2), round(float(z), 2)])


def fly_at(x):
    return fly.at(fly_s(x))


prize(3, *(lambda p: (p[0], FLY_Y + 1.3, p[1]))(fly_at(4)))
prize(1, *(lambda p: (p[0], FLY_Y + 1.2, p[1]))(fly_at(-32)))
prize(1, *(lambda p: (p[0], FLY_Y + 1.2, p[1]))(fly_at(42)))
prize(2, 70, 11.0, 99)
prize(1, 98, 4.5 + 1.2, 86)
prize(1, 84, -2.5, 126)
prize(3, -112, ROOF + 1.3, -25)
prize(1, -112, ROOF + 1.2, 23)
prize(1, -112, ROOF + 1.2, -60)
prize(3, WIDOW[0], 3.4 + 1.3, WIDOW[1])
prize(3, BULL[0] + 1.7, 1.6 + 1.3, BULL[1])
prize(2, BULL[0] - 1.7, 1.6 + 1.3, BULL[1])
ex, ez = ahead(118.6, 46.4, -76, 51)
prize(3, ex, ground(ex, ez) + 1.3, ez)
prize(4, 58, val(h, 58, -46) + 24.6, -46)
prize(2, -19, 14.0, -119)
prize(1, -146, 0.4 + 2.1 + 1.2, -68)
prize(1, -183, ground(-183, -52) + 1.2, -52)
prize(2, -164, 0.4 + 5.2 + 6.5, -74)
mx, mz = ahead(131, -157, 80, 47)
prize(2, mx, top + 13.0, mz)

bridge_pts = {"a": [float(a[0]), float(a[1])], "b": [float(b[0]), float(b[1])]}
data = {
    "id": "desert", "sun": [round(float(v), 4) for v in TO_SUN], "structures": S, "props": props, "mouths": MOUTHS, "collars": COLLARS,
    "tunnel": {"pts": [[round(float(x), 2), round(float(z), 2)] for x, z in tunnel.xz[::4]] + [[round(float(tunnel.xz[-1][0]), 2), round(float(tunnel.xz[-1][1]), 2)]],
               "floor": -12.0, "radius": 5.0, "window": [wx, wz]},
    "road": [[round(float(x), 2), round(float(y), 3), round(float(z), 2)] for (x, z), y in zip(road.xz[::8], road_y[::8])],
    "canyon": [[round(float(x), 1), round(float(z), 1)] for x, z in canyon.xz[::10]],
    "bridge": bridge_pts, "decks": DECKS, "piers": [[round(x, 2), round(z, 2)] for x, z, _ in PIERS], "prizes": PRIZES, "jumps": JUMPS,
    "litter": LITTER, "start": [-6.0, 5.0], "boss": [13.0, -27.0],
}
save_json(OUT + "/layout.json", data)

# --- Preview --------------------------------------------------------------------------------------------------------

prev = shade(h, TO_SUN) * (0.35 + 0.65 * sun) * (0.4 + 0.6 * view)
rgb = np.stack([prev * 1.0, prev * 0.82, prev * 0.6], axis=-1)
hn = (h - h.min()) / (h.max() - h.min())
rgb = rgb * 0.8 + 0.2 * np.stack([hn, hn * 0.9, hn * 0.7], axis=-1)
rgb[rd < 5.5] = rgb[rd < 5.5] * 0.4
rgb[holes] = [1, 0, 1]
rgb[blocked] = rgb[blocked] * 0.5 + np.array([0.5, 0.1, 0.0])
for p in props:
    if p[6]:
        rgb[int(p[3] + HALF), int(p[1] + HALF)] = [0, 1, 0]
shots = os.path.abspath(os.path.join(OUT, "..", "..", "..", "shots", "maps"))
os.makedirs(shots, exist_ok=True)
Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).resize((N * 3, N * 3), Image.BICUBIC).save(shots + "/desert.png")
print("height %.1f..%.1f  props %d  structures %d  canyon %.0f m  road %.0f m  tunnel %.0f m  steep %.1f%%" % (
    h.min(), h.max(), len(props), len(S), canyon.len, road.len, tunnel.len, 100.0 * np.mean(sl > 1.2)))
