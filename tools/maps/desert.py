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
wobble = noise(46, SEED + 21) * 2.0
floor_w = 5.0 + 6.0 * near_bridge
depth = 11.0 + 5.0 * near_bridge + 1.2 * np.sin(cs / 37.0)
wall_w = depth * 1.42 + wobble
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

# --- Road ----------------------------------------------------------------------------------------------------------

road_y = ndimage.gaussian_filter1d(ndimage.map_coordinates(ndimage.gaussian_filter(np.where(cd < edge + 4, 0.0, h), 9.0),
                                   [road.xz[:, 1] + HALF, road.xz[:, 0] + HALF], order=1, mode="nearest"), 60)
xs = road.xz[:, 0]
road_y *= smooth(80, 110, np.abs(xs)) * smooth(212, 190, np.abs(xs))
road_y *= 1.0 - np.exp(-((xs - 138) / 55.0) ** 4)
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
put("windpump", -112, 20, 0, 4, 4, 3)
put("billboard", -118, -22, 62, ad=1)
put("billboard", 66, 8, -68, ad=2)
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
put("bridge_a", a[0], a[1], round(byaw, 2), 0, 0, 0, 0.03)
put("bridge_b", b[0], b[1], round(byaw + 180, 2), 0, 0, 0, 0.03)
put("ring_of_fire", 138.4, -24.9, round(byaw, 2), 0, 0, 0, 4.2)

# Drive-in: the fallen screen throws you east, towards the mesa.
put("drive_in", 22, -174, -90, 18, 18, 7, 0.0)
put("projector_booth", -52, -170, -90, 5, 5, 4)
put("stunt_ramp_big", -18, -92, 0, 5, 9, 4)
put("stunt_ramp_big", -20, -146, 180, 5, 9, 4)
put("grandstand", -44, -146, 20, 8, 5, 4)

# Dry lake.
put("loop", 0, 160, 90, 10, 30, 6, -1.6)
put("plane_nose", 62, 180, 140)
put("plane_body", 58, 158, 82, 5, 9, 4, -1.6)
put("plane_tail", 40, 188, 60)
put("stunt_ramp", -44, 134, -40, 4, 5, 3)

# Railway along the west.
for i in range(12):
    put("rail_track", -112 + i * 0.0, -84 + i * 12, 0)
put("boxcar", -112, -60, 0)
put("boxcar", -112, -46, 0)
put("tank_car", -112, -30.5, 0)
put("flat_car", -112, 38, 0)
put("boxcar", -106, 52, 38)

# Quarry.
put("quarry_crusher", -190, 128, -90, 9, 9, 5)
put("quarry_conveyor", -158, 176, 40, 4, 15, 4)
put("dump_truck", -128, 128, 25, 6, 8, 3, -18.0)
put("dump_truck", -96, 180, -60, 6, 8, 3)

# Stunts and signs.
put("stunt_ramp", 112, -122, 200, 4, 5, 3)
put("stunt_ramp", -132, 50, 90, 4, 5, 3)
put("stunt_ramp", 20, 88, 0, 4, 5, 3)
put("ring_of_fire", 20, 70, 0)
for i, (x, z, y) in enumerate([(-176, -20, 75), (-60, -4, -80), (86, -25, 100), (180, -40, 78), (52, 10, -100), (-128, -4, -96)]):
    put("road_sign_" + "abcd"[i % 4], x, z, y)
for x, z, y in [(-70, 10, 0), (-20, 12, 0), (28, -7, 0), (72, -1, 0), (-120, -20, 0)]:
    put("street_light_old", x, z, y)
for x, z in [(-140, -30), (-60, 96), (30, 120), (190, 20), (-196, -90), (72, -140)]:
    put("cattle_skull_post", x, z, float(rng.uniform(0, 360)))

# --- Last touches on the shape --------------------------------------------------------------------------------------

raw = h.copy()
wild = smooth(0.0, 1.0, slope(ndimage.gaussian_filter(h, 2.0)) * 1.4 - 0.55)
keep = np.minimum(1.0, smooth(10, 20, rd)) * (1 - track_mask) * wild
# Walls you ride stay smooth; the wild slopes get gullies.
ridden = np.maximum(smooth(edge + 6, edge + 1, cd), smooth(QR + 6, QR + 1, qr))
h = hydraulic(h, keep * (0.55 - 0.47 * ridden), 45000, 9)
h = lerp(h, ndimage.gaussian_filter(h, 1.6), ridden * 0.6)
# Take the 1 m stair-stepping out of everything drivable but keep the lips readable.
h = lerp(h, ndimage.gaussian_filter(h, 0.85), 0.85)

# The foot of the rim is exactly 0 all the way round.
h = lerp(0.0, h, smooth(-1.0, 13.0, inset))

# Tunnel: mouths sit on flat ground. Where the ground is lower than the pipe, the pipe lies open in a trench; where it
# goes under, a concrete collar hides the join.
holes = np.zeros((N, N), bool)
MOUTHS = []
COLLARS = []
FLOOR = -12.0
line_h = ndimage.map_coordinates(h, [tunnel.xz[:, 1] + HALF, tunnel.xz[:, 0] + HALF], order=1, mode="nearest")
under = np.where(line_h > -0.9)[0]
s_a, s_b = tunnel.s[under[0]], tunnel.s[under[-1]]
along = (ts > 1.4) & (ts < tunnel.len - 1.4)
open_cut = (td < 5.7) & ((ts < s_a) | (ts > s_b)) & along
near = ((ts < s_a) | (ts > s_b)) & (td < 8.0) & along
bank = lerp(FLOOR - 0.7, h, np.clip((td - 5.7) / 1.6, 0, 1))
h = np.where(near, np.minimum(h, np.where(open_cut, FLOOR - 0.7, bank)), h)
for sc, sgn in [(s_a, 1), (s_b, -1)]:
    # Only the step itself is cut away, never more: every cell that touches a hole loses its collision. The collar and the
    # slab behind it (game_map.gd, _collar) cover what is missing.
    into = (ts - sc) * sgn
    holes |= (into >= 0.0) & (into < 1.45) & (td < 5.9)
    px, pz = tunnel.at(sc + sgn * 0.4)
    tx, tz = tunnel.dir(sc)
    COLLARS.append({"x": round(float(px), 3), "z": round(float(pz), 3), "yaw": round(float(np.degrees(np.arctan2(-tx, -tz))), 3),
                    "top": round(float(max(line_h[under[0]], line_h[under[-1]])) + 1.2, 2)})
for s0, sgn in [(0.0, -1), (tunnel.len, 1)]:
    px, pz = tunnel.at(s0)
    tx, tz = tunnel.dir(s0) * sgn
    # Local frame: u along the way out, v across.
    u = (X - px) * tx + (Z - pz) * tz
    v = -(X - px) * tz + (Z - pz) * tx
    front = (u > -3.0) & (u < 16.0) & (np.abs(v) < 7.0 + np.clip(u, 0, 16) * 0.3)
    k = ndimage.gaussian_filter(front.astype(float), 0.8)
    h = lerp(h, np.minimum(h, FLOOR), smooth(0.25, 0.7, k))
    MOUTHS.append({"x": round(float(px), 3), "z": round(float(pz), 3), "y": FLOOR,
                   "yaw": round(float(np.degrees(np.arctan2(-tx, -tz))), 3)})

# Window over the middle of the tunnel.
wx, wz = 8.0, 56.0
hole_c = np.hypot(X - wx, Z - wz) < 4.4
holes |= hole_c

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
for sx, sz, sr in [(58, 164, 17), (-128, 122, 9), (-34, 44, 7), (60, 8, 6)]:
    scorch = np.maximum(scorch, smooth(sr, sr * 0.35, np.hypot(X - sx, Z - sz) + noise(4, 71) * 1.6))

splat = np.stack([gravel, mud, dirt, yard], axis=-1)
Image.fromarray((np.clip(splat, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT + "/splat.png")
macro = np.clip(0.5 + fbm(60, 4, 101) * 0.55, 0, 1)
masks = np.stack([view, sun, scorch, macro], axis=-1)
Image.fromarray((np.clip(masks, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT + "/masks.png")
road_tex = np.stack([np.where(gap > 0, 40.0, rd * np.where(rside == 0, 1, rside)), rs], axis=-1).astype("<f4")
road_tex.tofile(OUT + "/road.f32")

# --- Navigation: 4 m cells. 0 blocked, 1..255 walking ease ------------------------------------------------------------

blocked = np.zeros((N, N), bool)
FOOT = {"gas_station": [(-0, 0, 8.5, 5.5)], "earl_plinth": [(0, 0, 4.4, 4.4)], "diner": [(0, 0, 9.4, 3.2)], "water_tower": [(0, 0, 4.5, 4.5)],
        "chapel": [(0, 0, 4, 6.5)], "trailer_home_a": [(0, 0, 6.5, 2.2)], "trailer_home_b": [(0, 0, 6.5, 2.2)], "shack": [(0, 0, 3.4, 3)],
        "motel": [(0, 0, 21, 5.5)], "drive_in": [(0, 0, 17.5, 16)], "projector_booth": [(0, 0, 3.5, 3.5)], "loop": [(0, 0, 9, 9)],
        "plane_body": [(0, 0, 3.8, 7)], "plane_nose": [(0, 0, 3.5, 5)], "plane_tail": [(0, 0, 4, 6)], "quarry_crusher": [(0, 0, 7.5, 7.5)],
        "quarry_conveyor": [(0, 0, 2.4, 14)], "dump_truck": [(0, 0, 4, 6.5)], "boxcar": [(0, 0, 1.7, 6.6)], "tank_car": [(0, 0, 1.6, 6)],
        "flat_car": [(0, 0, 1.7, 6.6)], "billboard_ramp": [(0, 0, 6.5, 6)], "stunt_ramp_big": [(0, 0, 4, 7)], "stunt_ramp": [(0, 0, 3, 4)],
        "grandstand": [(0, 0, 6, 3)], "pool": [(0, 0, 13, 7.5)], "windpump": [(0, 0, 2, 2)]}
for s in S:
    for fx, fz, hx, hz in FOOT.get(s["id"], []):
        blocked |= box_dist(s["x"], s["z"], hx, hz, s["yaw"]) < 0.1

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
free *= ~ndimage.binary_dilation(holes, iterations=6)
# Landing and approach lanes stay clear.
for ax, az, bx, bz, w in [(-18, -92, -20, -146, 9), (22, -174, 120, -174, 14), (-60, 160, 60, 160, 10), (60, 158, 100, 156, 8), (138, -60, 138, 20, 12)]:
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

bridge_pts = {"a": [float(a[0]), float(a[1])], "b": [float(b[0]), float(b[1])]}
data = {
    "id": "desert", "sun": [round(float(v), 4) for v in TO_SUN], "structures": S, "props": props, "mouths": MOUTHS, "collars": COLLARS,
    "tunnel": {"pts": [[round(float(x), 2), round(float(z), 2)] for x, z in tunnel.xz[::4]] + [[round(float(tunnel.xz[-1][0]), 2), round(float(tunnel.xz[-1][1]), 2)]],
               "floor": -12.0, "radius": 5.0, "window": [wx, wz]},
    "road": [[round(float(x), 2), round(float(y), 3), round(float(z), 2)] for (x, z), y in zip(road.xz[::8], road_y[::8])],
    "canyon": [[round(float(x), 1), round(float(z), 1)] for x, z in canyon.xz[::10]],
    "bridge": bridge_pts,
    "start": [-6.0, 5.0], "boss": [13.0, -27.0],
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
