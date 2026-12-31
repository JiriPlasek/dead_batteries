"""Act 2: Area 51 1/2. Run: python area.py   (writes game/maps/area/)

The base lies diagonally on the table. u runs along the runway from the south-west to the north-east, v to the right of it
(south-east). Everything here is laid out in u and v and turned at the last moment."""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

from terrainkit import *

SEED = 151
rng = np.random.default_rng(SEED)
OUT = out_dir("area")
TO_MOON = np.array([0.837, 0.375, -0.398])          # low over the far end of the runway: it can be seen from the start, and wet asphalt shines
TO_MOON = TO_MOON / np.linalg.norm(TO_MOON)

S2 = np.sqrt(0.5)
U = S2 * (X - Z)
V = S2 * (X + Z)
UP, DOWN, RIGHT, LEFT = -45.0, 135.0, -135.0, 45.0           # headings: +u, -u, +v, -v
inset = table_inset()


def W(u, v):
    """From the base's own axes to the map's."""
    return S2 * (u + v), S2 * (v - u)


def uv_box(u, v, hu, hv, r=0.0):
    """Distance from a rectangle with its sides along the runway, 0 inside; corners rounded by r."""
    a, b = np.abs(U - u) - (hu - r), np.abs(V - v) - (hv - r)
    return np.maximum(np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r, 0.0)


def uv_line(*pts):
    return Path([W(*p) for p in pts])


# --- Lines ---------------------------------------------------------------------------------------------------------

RUN_HALF = 13.0
RUN_END = 262.0
road = uv_line((-45, 268), (-45, 200), (-45, 130), (-45, 60), (-45, 13))        # in through the gate, past the silo, to the runway
rd, rs, rside, _ = road.field()
run_d = uv_box(0, 0, RUN_END, RUN_HALF)
HANG = -98.0                                     # the line on which one hangar, the way over the runway and the silo lie
LANE = 18.5                                      # degrees to the left of the runway: over the ski jump and through the tower
apron_d = uv_box(-69, -35, 64, 22)

# --- Base ----------------------------------------------------------------------------------------------------------

busy = np.minimum(np.minimum(run_d, apron_d), np.minimum(rd - 6.0, uv_box(HANG, 98, 34, 26)))
calm = smooth(4.0, 62.0, busy)
h = (fbm(84, 3, SEED) * 3.0 + 0.4) * calm + fbm(25, 3, SEED + 3) * 0.55 * smooth(3.0, 34.0, busy)
# Low waves of sand along the north side, all running the same way: fast ground for small jumps.
swell = np.sin((U * 0.35 + V * 0.94 + noise(40, SEED + 8) * 6.0) / 6.4)
h += swell * 0.8 * smooth(20, 60, busy) * smooth(-96, -130, V) * smooth(62, 84, U)

# Dry lake, with what somebody took for a moonscape.
LAKE = (-86.0, 163.0)
lake = np.hypot((X - LAKE[0]) / 72.0, (Z - LAKE[1]) / 36.0)
h = lerp(-1.2, h, smooth(0.84, 1.22, lake))


def crater(h, x, z, r, deep, lip):
    d = np.hypot(X - x, Z - z) * (1.0 + 0.05 * np.sin(np.arctan2(Z - z, X - x) * 3 + x))
    bowl = -deep + arc_profile(d - r * 0.12, r * 0.88, deep + lip)
    out = lip * smooth(r * 1.75, r, d) ** 1.4
    base = float(np.median(h[np.abs(d - r * 1.8) < 1.5]))
    return np.where(d < r, lerp(base, h, 0.15) + bowl, h + out)


# --- Radar Hill -----------------------------------------------------------------------------------------------------

HILL = 8.0
HILL_FOOT = 21.0
hill_d = uv_box(0, -207, 74, 36, 20)
up = np.where(hill_d <= 0, HILL, arc_profile(HILL_FOOT - hill_d, HILL_FOOT, HILL) + h * smooth(0, HILL_FOOT, hill_d))
h = np.where(hill_d < HILL_FOOT, up, h)

# A road up at either end, for whoever wants into a dish at speed.
for side in (-1, 1):
    h = ramp(h, [(W(side * a, -195)[0], y, W(side * a, -195)[1]) for a, y in [(99, 0.0), (93, 0.5), (84, 3.6), (75, 7.1), (66, HILL), (60, HILL)]], 15.0, 6.0)

# --- Where the visitors came down -------------------------------------------------------------------------------------

CUT_U = 40.0
cut_d = np.abs(U - CUT_U)
END_V = 187.0                                    # the lip of what they pushed up in front of them
bottom_v = [-182, -174, -166, -158, -146, -134, -118, -100, -60, -22, 0, 22, 40, 55, 72, 84, 92, 158, 164, 170, 176, 182, END_V]
bottom_y = [HILL, 4.4, 0.2, -4.0, -4.0, -4.4, -5.6, -7.0, -8.6, -9.5, -9.5, -9.5, -8.9, -8.0, -6.0, -4.8, -4.5, -4.5, -3.6, -2.0, 0.0, 2.2, 4.5]
bottom = np.interp(V, bottom_v, bottom_y)
berm = np.interp(V, [-176, -150, -128, -96, -40, -24, -19, 19, 24, 40, 74, 86, 164, 176, END_V], [0, 0, 1.2, 2.4, 2.2, 1.6, 0.0, 0.0, 1.6, 2.4, 1.8, 0.0, 0.0, 3.0, 6.0])
berm = berm * (1.0 + 0.25 * noise(17, SEED + 31) * smooth(24, 34, np.abs(V)))
wall = np.interp(V, [-182, -158, -134, -100, -60, -22, 22, 55, 72, 84, 90, 160, 168, END_V], [20, 16, 12, 11.6, 12.4, 12.8, 12.8, 12.4, 12.4, 11, 1.4, 1.4, 9, 9])
flat = np.interp(V, [-160, -134, -60, 60, 88, 92, 158, 164, END_V], [6, 5, 4.5, 4.5, 4.8, 5.6, 5.6, 5.0, 5.0])
edge = flat + wall
rise = berm - bottom
curve = bottom + arc_profile(cut_d - flat, wall, np.maximum(rise, 0.02))
over = berm * smooth(edge + 9.5, edge + 0.5, cut_d) ** 1.25
in_cut = (V > -182) & (V < END_V)
h = np.where(in_cut & (cut_d < edge), np.minimum(curve, np.maximum(h + berm, curve * (berm > 0.1))), np.where(in_cut, h + over, h))
# The front of the bank falls off quickly. Whoever comes over it is meant to fly.
beyond = V - END_V
front = np.interp(cut_d, [0, 5, 14, 24], [4.5, 4.5, 6.0, 0.0]) - np.maximum(beyond, 0.0) * 0.85
h = np.where((beyond >= 0) & (beyond < 9) & (cut_d < 24), np.maximum(h, front), h)

# Ways in and out for whoever cannot fly: two on each side, cut through the bank.
for v, side in [(-44, -1), (-44, 1), (38, -1), (38, 1)]:
    by = float(np.interp(v, bottom_v, bottom_y))
    h = ramp(h, [(*(lambda p: (p[0], y, p[1]))(W(CUT_U + side * du, v)),) for du, y in [(34, 0.0), (27, -0.4), (17, by * 0.52), (8, by * 0.94), (1, by)]], 9.0, 4.5)

# --- Things that stand on level ground ---------------------------------------------------------------------------------

plan = Plan(h, rng)


def put(id, u, v, yaw, hx=0.0, hz=0.0, blend=8.0, y=None, off=(0.0, 0.0), **more):
    return plan.put(id, *W(u, v), yaw, hx, hz, blend, y, off, **more)


h[:] = flatten(h, np.minimum(run_d, apron_d), 0.0, 12.0) * (cut_d > 17.6) + h * (cut_d <= 17.6)

lane_d = uv_line((20 - 150 * np.cos(np.radians(LANE)), -3.3 + 150 * np.sin(np.radians(LANE))), (-40, -3.3 + 60 * np.tan(np.radians(LANE)))).field()[0]
h[:] = flatten(h, np.maximum(lane_d - 7.0, 0.0), 0.0, 9.0)

put("hangar_a", HANG, -85, RIGHT, 30, 30, 10, 0.0)              # throws you over the runway, towards the silo
put("hangar_a", -34, -85, LEFT, 30, 30, 10, 0.0)               # and this one at the dishes on the hill
put("radar_dish", -34, -195, DOWN, y=HILL)
put("radar_dish", 35, -195, UP, y=HILL)
put("antenna_mast", 0, -228, DOWN, 4, 4, 5)
for k in range(5):
    put("quonset_open" if k == 2 else "quonset", 95 + 24 * k, -62, LEFT, 13.5, 14.5, 8, 0.0)
SILO = (HANG, 98.0)
h[:] = flatten(h, uv_box(SILO[0], SILO[1], 33, 23), 0.0, 9.0)
h[:] = flatten(h, uv_box(SILO[0], 45, 14, 34), 0.0, 9.0)       # the way from the runway to the pit
for part in ("silo_shaft", "silo_rim", "silo_door_l", "silo_door_r"):
    put(part, *SILO, LEFT, y=0.0)
put("crane_ring", *SILO, LEFT, y=0.0)
put("lift_plate", *SILO, LEFT, y=-16.0)
put("ski_jump", -3, 0, UP, y=0.0)
TOWER = (72.3, -22.4)                             # where a car comes past that took the ski jump along LANE at full nitro
h[:] = flatten(h, np.where(cut_d > edge + 0.5, uv_box(*TOWER, 8, 8), 99.0), 0.0, 5.0)
put("control_tower", *TOWER, UP + 22.0, y=-2.9)     # so far sunk into its hill that its cab is as high as that car
put("saucer_wreck", 40, 125, LEFT, y=0.0)
ground_ = uv_box(40, 125, 40, 34, 20)
h[:] = np.where(cut_d > 6.6, flatten(h, ground_, 0.0, 9.0), h)
put("quarantine_tunnel", -21, 125, UP, 5, 11, 6, 0.0)
put("hull_plate_a", 152, 29, DOWN + 8, 5, 8, 5)                    # What it lost on the way down. Good to jump off.
put("hull_plate_b", -178, 42, UP + 22, 5, 7, 5)
put("hull_plate_c", 194, -30, 20, 4, 5, 5)
TANKS = [(118, 125, -2.0), (150, 108, DOWN), (165, 72, UP)]        # the first where one comes down from the saucer; its ramp points at the second
for u, v, yaw in TANKS:
    put("tank_v", u, v, yaw, 16, 16, 8, 0.0)
for k in range(3):
    put("tank_h", 102 + 18 * k, 66, LEFT, 11, 20, 8, 0.0)
put("helipad", -170, -62, UP, 27, 27, 9, 0.0)
put("helipad", 190, 42, UP, 27, 27, 9, 0.0)
plan.put("moon_set", -81, 166, 0.0, 31, 26, 9, -1.2, (0.0, 3.0))
put("bunker", -215, -35, RIGHT, 16, 14, 8)
put("bunker", -150, -110, -10, 16, 14, 8)
put("bunker", -100, 150, 60, 16, 14, 8)
put("gate", -45, 226, LEFT, 8, 4, 6, 0.0)
put("gift_shop", -14, 222, DOWN, 9, 7, 6, 0.0)
put("radar_spin", 160, -98, LEFT, 5, 5, 5)
# Whoever painted the sky on the edge went home here. One runs along the wall, up the stick and over the glowing pot.
plan.put("paint_pot_blue", -200.0, -46.0, -90.0)
plan.put("paint_stirrer", -200.0, -46.0, -90.0)
plan.put("paint_pot_glow", -203.0, -31.0, -78.0)
plan.put("paint_brush", -186.0, -33.0, 20.0)

# Craters: a big one between the road and the trench, one behind the containers, and small ones on the moon.
h[:] = crater(h, *W(-6, 62), 15.0, 5.0, 1.5)
h[:] = crater(h, *W(84, -136), 14.0, 4.4, 1.6)
for x, z, r, d in [(-140, 150, 7.5, 1.9), (-126, 180, 5.0, 1.3), (-30, 152, 6.0, 1.5), (-37, 178, 8.0, 2.0), (-112, 138, 4.2, 1.1), (-62, 137, 5.0, 1.2), (-150, 172, 4.0, 1.0)]:
    h[:] = crater(h, x, z, r, d, 0.55)

# --- Patrol tracks ----------------------------------------------------------------------------------------------------

tracks = [
    (uv_line((-45, 196), (-72, 176), (-128, 122), (-150, 70), (-158, 14)), 5.0),
    (uv_line((-45, 206), (2, 206), (66, 196), (112, 168), (168, 122), (192, 104), (212, 12)), 5.0),
    (uv_line((214, -12), (212, -50), (204, -82), (150, -122), (98, -112), (64, -112)), 5.0),
    (uv_line((-128, -22), (-150, -28), (-168, -22)), 5.0),
    (uv_line((-216, -12), (-224, -60), (-196, -100), (-160, -134), (-116, -150), (-104, -196)), 5.0),
    (uv_line((-120, -146), (-70, -136), (-22, -124), (10, -112)), 4.5),
    (uv_line((74, 24), (82, 60), (86, 92), (92, 100)), 4.5),
]
track_mask = np.zeros((N, N))
soft = ndimage.gaussian_filter(h, 6.0)
kept = (hill_d > HILL_FOOT + 1) & (cut_d > edge + 1.5)
kept = ndimage.gaussian_filter(kept.astype(float), 1.2)
for p, w in tracks:
    d, s, side, _ = p.field()
    k = (1.0 - smooth(w * 0.7, w + 5.0, d)) * kept
    h[:] = lerp(h, soft + 0.02 * (d / w) ** 2, k * 0.85)
    track_mask = np.maximum(track_mask, 1.0 - smooth(w * 0.55, w * 0.95, d + noise(5, 77) * 0.8))
track_mask *= smooth(0.0, 4.0, np.minimum(run_d, apron_d))

# The road is a little higher in the middle.
h[:] = lerp(0.03 * (1 - np.clip(rd / 5.5, 0, 1) ** 2), h, smooth(7.0, 15.0, np.where(V > 10, rd, 99.0)))

# --- The way under it all -----------------------------------------------------------------------------------------------

R = 5.0
BUNK = (-6.0, -146.0)                            # where the pipe comes out, heading up the runway into the head of the trench
BUNK_Y = -4.0
line3 = [(HANG, -16.0, 83), (HANG, -16.0, 62), (HANG, -16.0, 40), (-91, -16.0, 4), (-80, -15.8, -30), (-64, -14.6, -72), (-52, -11.8, -112), (-34, -8.0, -137), (-18, -5.4, -145.6), BUNK[:1] + (BUNK_Y,) + BUNK[1:]]
pipe = Path([(W(u, v)[0], y, W(u, v)[1]) for u, y, v in line3])
pipe_y = ndimage.gaussian_filter1d(pipe.y, 14, mode="nearest")
pipe_y[:40] = -16.0
td, ts, tside, _ = pipe.field()
top = np.interp(ts, pipe.s, pipe_y) + R * 2.0
# Earth over it where it comes up: a long back that grows out of the foot of the hill.
back = top + 1.25 - np.maximum(td - 7.5, 0.0) * 0.62
back = np.where((ts > 20) & (U < BUNK[0] - 2.0), back, -99.0)
h[:] = np.maximum(h, back)
bu, bv = U - BUNK[0], V - BUNK[1]                 # bu runs out of the mouth
behind = np.where((bu > -26) & (bu < -1.0), 6.15 - np.maximum(np.abs(bv) - 12.5, 0.0) * 0.62 - np.maximum(-bu - 16.0, 0.0) * 0.5, -99.0)
h[:] = np.maximum(h, behind)
yard_ = (bu > -1.0) & (bu < CUT_U - BUNK[0]) & (np.abs(bv) < 12.0)
court = np.where(bu > -1.0, np.maximum(np.abs(bv) - 10.5, 0.0), 99.0)
floor_ = BUNK_Y + arc_profile(court, 17.0, 11.5)
h[:] = np.where((bu > -1.0) & (bu < CUT_U - BUNK[0] - 2.0) & (court < 17.0), np.minimum(h, floor_), h)

# --- Last touches on the shape ------------------------------------------------------------------------------------------

smooth_all = ndimage.gaussian_filter(h, 0.85)
hard = np.maximum(0.0 * h, smooth(4.0, 1.0, np.hypot(np.maximum(np.abs(bu) - 3.0, 0), np.maximum(np.abs(bv) - 13.0, 0))))
hard = np.maximum(hard, ((V > 88) & (V < 162) & (cut_d < 8)).astype(float))
hard = np.maximum(hard, smooth(3.0, 0.5, np.abs(V - END_V)) * (cut_d < 16) * 0.8)
h[:] = lerp(smooth_all, h, ndimage.gaussian_filter(hard, 0.7))
wild = smooth(0.35, 0.8, slope(ndimage.gaussian_filter(h, 2.0))) * (hill_d > 0) * (hill_d < HILL_FOOT)
h[:] = hydraulic(h, wild * 0.10, 16000, 9)
h[:] = lerp(0.0, h, smooth(-1.0, 13.0, inset))    # the foot of the rim is exactly 0 all the way round
flat_now = np.minimum(run_d, apron_d) <= 0
h[:] = np.where(flat_now & (cut_d > edge + 0.5), 0.0, h)

put("saucer_core", 45.2, 70, 20)                                    # This is what fell out of it.

# Under the dishes the bowl reaches into the hill.
for s in plan.things:
    if s["id"] == "radar_dish":
        lx, lz = own_space(s["x"], s["z"], s["yaw"])
        d = np.hypot(lx, lz + 6.35)
        ring = np.hypot(lx, lz)
        h[:] = lerp(HILL, h, smooth(24.0, 30.0, ring) * smooth(0.0, 6.0, box_dist(*turned(s["x"], s["z"], s["yaw"], 0, -18), 25, 12, s["yaw"])))
        h[:] = np.where(d < 15.6, np.minimum(h, HILL - 3.2 * smooth(15.6, 14.0, d)), h)
h[:] = lerp(0.0, h, smooth(-1.0, 9.0, inset))

plan.follow(["ski_jump", "moon_set", "helipad", "bunker", "silo_door_l", "silo_door_r"])
plan.follow(["saucer_wreck"], 0.15)

# --- Holes ----------------------------------------------------------------------------------------------------------------

holes = np.zeros((N, N), bool)
pit = np.hypot(U - SILO[0], V - SILO[1])
holes |= pit < 14.9
holes |= (bu > -4.6) & (bu < -0.4) & (np.abs(bv) < 6.3)
i_win = int(np.argmin(np.abs(pipe.xz @ np.array([S2, S2]) + 36.0)))
WIN = pipe.xz[i_win]
WIN_Y = float(pipe_y[i_win])
win_d = np.hypot(X - WIN[0], Z - WIN[1])
h[:] = lerp(0.0, h, smooth(8.0, 14.0, win_d))
holes |= win_d < 4.4

# What is over the pipe must be thick enough, everywhere.
over_pipe = (td < R + 0.3) & (ts > 1.0) & (ts < pipe.len - 1.0) & ~ndimage.binary_dilation(holes, iterations=2)
cover = (h - (top - R + np.sqrt(np.maximum((R + 0.5) ** 2 - td ** 2, 0.0))))[over_pipe]
print("earth over the pipe: at least %.2f m" % cover.min())

# --- Surfaces ---------------------------------------------------------------------------------------------------------------

sl = slope(h)
view = sky_view(h)
moon = sun_visibility(h, TO_MOON)
hard_ground = np.minimum(run_d, apron_d)

gravel = np.clip(0.18 + fbm(33, 4, 91) * 1.0 + smooth(0.18, 0.6, sl) * 0.7, 0, 1)
gravel = np.maximum(gravel, smooth(edge + 8, edge - 2, cut_d) * in_cut * 0.9)
gravel = np.maximum(gravel, smooth(HILL_FOOT + 4, HILL_FOOT - 8, hill_d) * 0.6)
mud = smooth(1.14, 0.94, lake + noise(9, 55) * 0.06)
dirt = np.clip(track_mask * (0.8 + noise(6, 60) * 0.3), 0, 1)
dirt = np.maximum(dirt, smooth(9.5, 6.0, np.where(V > 8, rd, 99) + noise(6, 61) * 1.3) * 0.7)
dirt = np.maximum(dirt, smooth(9.0, 1.0, run_d + noise(7, 62) * 2.0) * 0.6)
pads = [apron_d, uv_box(SILO[0], SILO[1], 32, 22), uv_box(SILO[0], 45, 13, 34), uv_box(HANG, -85, 30, 30), uv_box(-34, -85, 30, 30), uv_box(143, -62, 60, 15.5), uv_box(*TOWER, 9, 9),
        *[uv_box(u, v, 16, 16) for u, v, _ in TANKS], uv_box(120, 66, 29, 20), uv_box(-170, -62, 27, 27, 9), uv_box(190, 42, 27, 27, 9),
        uv_box(118, -106, 26, 18), uv_box(-14, 222, 12, 11), uv_box(-20, 125, 14, 9), np.where((bu > -1), np.maximum(np.abs(bv) - 9, 0) + np.maximum(bu - 26, 0), 99)]
yard = np.zeros((N, N))
for d in pads:
    yard = np.maximum(yard, smooth(2.6, 0.0, d + noise(6, 63) * 0.8))
yard *= (cut_d > edge) | (np.abs(bv) < 14)
yard = np.maximum(yard, smooth(25.0, 23.0, np.hypot(U + 34, V + 195)) * 0.8)
yard = np.maximum(yard, smooth(25.0, 23.0, np.hypot(U - 35, V + 195)) * 0.8)

# Burnt: the whole length of the trench, hottest where they went through the runway and where they stopped.
scorch = smooth(edge + 7, flat - 3, cut_d + noise(8, 71) * 3.0) * in_cut * (0.45 + 0.35 * np.exp(-(V / 40.0) ** 2) + 0.45 * np.exp(-((V - 100) / 34.0) ** 2) + 0.35 * np.exp(-((V - 165) / 14.0) ** 2))
scorch *= smooth(-170, -110, V)
for u, v, r in [(-6, 62, 13), (84, -136, 12), (-118, -30, 6), (150, 8, 9), (-160, 5, 8), (128, 100, 7)]:
    scorch = np.maximum(scorch, smooth(r, r * 0.3, np.hypot(U - u, V - v) + noise(4, 72) * 1.6) * 0.75)
for x, z, r in [(-81, 157, 5)]:
    scorch = np.maximum(scorch, smooth(r, r * 0.3, np.hypot(X - x, Z - z) + noise(4, 72) * 1.2) * 0.6)

splat = np.stack([gravel, mud, dirt, yard], axis=-1)
Image.fromarray((np.clip(splat, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT + "/splat.png")
macro = np.clip(0.5 + fbm(60, 4, 101) * 0.55, 0, 1)
masks = np.stack([view, moon, scorch, macro], axis=-1)
Image.fromarray((np.clip(masks, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT + "/masks.png")

FAR = 4000.0
road_d = rd * np.where(rside == 0, 1, rside)
road_d = np.where((rd > 9.0) | (V < 10.0), FAR * np.where(road_d < 0, -1, 1), road_d)
torn = in_cut & (cut_d < edge + 0.6 + noise(5, 88) * 0.9)
run_v = np.where((np.abs(V) > 18.0) | (np.abs(U) > RUN_END) | torn, FAR * np.where(V < 0, -1, 1), V)
np.stack([road_d, rs, run_v, U + RUN_END], axis=-1).astype("<f4").tofile(OUT + "/road.f32")


# --- What stands around -------------------------------------------------------------------------------------------------------

# Light. A mast shines the way it faces.
for u, v, yaw in [(-134, -58, -100), (-66, -57, RIGHT), (-1, -57, 170), (-132, 124, 0), (-62, 71, 100), (-58, 214, -60), (-31, 208, 60), (-2, 98, -100), (-2, 153, -20), (88, 97, 170), (86, 154, 75),
                  (120, 41, RIGHT), (136, 98, 60), (84, -45, LEFT), (131, -44, LEFT), (180, -44, LEFT), (96, -92, -20), (-198, -44, -90), (214, 64, 90), (16, 72, 60)]:
    put("floodlight_mast", u, v, yaw)
for u, v, yaw in [(-62, 236, LEFT), (-28, 236, LEFT), (-238, -20, UP), (238, 24, DOWN), (148, -136, RIGHT), (-142, 146, UP), (196, 88, DOWN)]:
    put("guard_tower", u, v, yaw)
for u, v, yaw in [(HANG - 33, 80, UP), (20, -140, UP), (92, 150, DOWN), (-8, 104, UP)]:
    put("searchlight", u, v, yaw)

# Between the hangars and the runway: what they were working on, and what it is moved with.
put("jet_tarp", -122, -34, RIGHT + 20)
put("jet_tarp", -12, -34, RIGHT - 24)
put("missile_trailer", -66, -28, UP)
put("truck_6x6", -66, -86, LEFT)
put("truck_6x6", -36, 186, LEFT + 6)
put("truck_6x6", 78, 34, 30)
put("jeep", -58, -44, 20)
put("jeep", -128, 60, -80)
put("jeep", 90, -34, 150)
put("jeep", -160, 20, 40)
put("forklift", -112, -20, 100)
put("forklift", 104, -92, -30)
put("generator", -128, 116, 0)
put("generator", 4, 156, 40)
put("generator", 92, 90, LEFT)
put("heli_broken", -196, -92, 60)
for u, v, yaw in [(-37, 203, LEFT + 4), (-37, 211, LEFT - 3), (-53, 30, LEFT + 40), (10, 214, -20)]:
    put("sedan_black", u, v, yaw)

# The container yard: streets between them, and one on top of two others to be flown over.
YARD = (118.0, -108.0)
for i, (du, dv, a, floor) in enumerate([(-15, -8, 0, 0), (-15, -5, 0, 0), (-15, 6, 0, 0), (0, -9, 90, 0), (3.2, -9, 90, 0), (1.6, -9, 90, 1), (4, 8, 0, 0), (4, 5, 0, 0), (4, 6.5, 0, 1), (18, -6, 0, 0), (18, 6, 90, 0), (21, 6, 90, 0)]):
    put("container_" + "abc"[i % 3], YARD[0] + du, YARD[1] + dv, UP + a, **({"lift": floor} if floor else {}))
# Walls against blasts: a gate through them on the way to the pit, and in front of the tanks.
for k in (-2, -1, 1, 2):
    put("blast_wall", HANG + 3.2 * k + (6.0 if k > 0 else -6.0), 40, LEFT)
for u, v, yaw in [(94, 44, LEFT), (97.2, 44, LEFT), (100.4, 44, LEFT), (152, 48, LEFT), (155.2, 48, LEFT), (178, 74, UP), (178, 77.2, UP), (-60, 150, UP), (-60, 153.2, UP), (-60, 156.4, UP)]:
    put("blast_wall", u, v, yaw)
for u, v, yaw in [(-54, 218, LEFT), (-36, 218, LEFT), (-60, 90, UP), (-60, 104, UP), (12, -136, LEFT), (12, -156, LEFT), (66, -8, UP), (66, 8, UP)]:
    put("sandbags", u, v, yaw)
for u in np.arange(-250, 251, 20.0):              # lights along the runway
    for v in (-14.2, 14.2):
        if not (12 < u < 66 or -30 < u < 24 or (-140 < u < 0 and v < 0) or (abs(u - HANG) < 16 and v > 0) or abs(u + 45) < 8):
            put("runway_light", u, v, UP)

# What flies when a car hits it.
plan.h = h
for s in (-1, 1):
    for k in range(9):
        plan.loose("fence_military", *W(-45 + s * (13 + 8.2 * k), 226), LEFT)
for u in np.arange(-12, 12.1, 3.0):               # RUNWAY CLOSED, in front of the ski jump, and where the runway ends
    if abs(u) > 4:
        plan.loose("traffic_cone", *W(-38, u))
for u, sign in [(-256, 1), (256, -1)]:
    for v in np.arange(-11, 11.1, 4.4):
        plan.loose("barrier_plastic", *W(u, v), UP + 90)
for u, v in [(64, 11), (66, 8.6), (63, -10.5), (15, 14.5), (13, 16.6), (12, -14.6), (-60, -20), (-61.6, -21), (-60.6, -22.6), (84, 106), (85.4, 107), (112, 44), (113.4, 45), (128, 88), (129.4, 87), (130, 89.5),
             (150, 80), (151.6, 81), (-116, 74), (-117.6, 75), (-80, 74), (-160, -84), (-161.6, -85), (180, 18), (181.5, 19.6), (120, 86), (121, 87.6), (92, -98), (93, -96)]:
    plan.loose("drum_barrel", *W(u, v))
for u, v in [(-24, 110), (-25.5, 112), (100, -100), (124, -96), (-104, -52), (-90, -52), (-28, -52), (76, -40), (-126, 110), (146, 112), (92, 78)]:
    plan.loose("pallet_stack", *W(u, v))
for u, v in [(-130, 84), (4, 98), (90, 86), (-74, -40), (168, -48)]:
    plan.loose("cable_spool", *W(u, v))
for u, v in [(-34, 206), (-56, 206), (-34, 194), (-56, 194)]:
    plan.loose("barrier_plastic", *W(u, v), UP + 90)
for u, v, k in [(108, -98, "a"), (110, -99.5, "b"), (127, -100, "c"), (128.4, -101, "a"), (129, -117, "a"), (130.4, -116, "c"), (101, -118, "b"), (-108, -22, "a"), (-109.4, -23.2, "a"), (-110, -25.4, "c"),
                (-72, 116, "b"), (-18, 112, "a"), (-20, 110, "c"), (22, -132, "b"), (24, -130.6, "a"), (-46, -44, "a"), (-47.5, -43, "b"), (72, 30, "b"), (73.6, 32, "a")]:
    plan.loose("crate_area_" + k, *W(u, v))
for u, v in [(-14, 140), (-11.6, 142), (-10, 144), (-13, 145.4), (-70, 128), (-68.4, 129.6), (60, 100), (61.8, 101)]:
    plan.loose("cryo_tank", *W(u, v))
# What they want you to know. To be read by somebody who drives that way (they face their own -Z).
for sign, u, v, yaw in [("not_here", -178, -16.5, UP + 12), ("trespass", -37, 235, LEFT), ("threat", -54, 212, LEFT - 8), ("earth", -30, 215, LEFT + 10), ("badges", -82, -50, LEFT - 10), ("incident", -24, -17, UP + 8),
                        ("crater", -25, 64, UP - 6), ("queue", -44, 132, UP + 6), ("form12b", -45, 117, UP - 8), ("classified", -83, 60, RIGHT + 8), ("lasers", 62, -98, LEFT + 12), ("kenneth", 134, -40, LEFT), ("lost", -54, 22, RIGHT - 10)]:
    plan.loose("sign_" + sign, *W(u, v), yaw + 180.0)
plan.loose("sign_photo", -98, 134, -4)
# The film set.
for id_, dx, dz, yaw in [("lander", 2, 1, 20), ("moon_flag", -7, -3, 30), ("film_lamp", -18, -17, 150), ("film_lamp", 19, -16, -150), ("film_lamp", 0, -26, 180), ("camera_crane", -9, -27, 160), ("director_chair", 7, -25, 175)]:
    plan.loose(id_, -81 + dx, 166 + dz, yaw)

# --- Jumps with a name ----------------------------------------------------------------------------------------------------------

def P3(u, v, y, r):
    x, z = W(u, v)
    return (x, y, z, r)


def beside(u, v, yaw, back, right):
    """A place beside a run-up: so far before the point, so far to the right of it."""
    x, z = W(u, v)
    a = np.radians(yaw)
    return (x + np.sin(a) * back + np.cos(a) * right, z + np.cos(a) * back - np.sin(a) * right, yaw)


def run_of(*pts):
    return [W(*p) for p in pts]


c, s_ = np.cos(np.radians(LANE)), np.sin(np.radians(LANE))
plan.jump("gap", "MIND THE GAP", 2, [P3(15, 0, 8.0, 13)], [P3(72, 0, 0.3, 15), P3(98, 0, 0.3, 17), P3(126, 0, 0.3, 17), P3(150, 0, 0.3, 17)], run_of((-90, 4), (20, 4)), 32, "roll", sign=beside(-3, 0, UP, 42, -17))
plan.jump("roof", "EXIT THROUGH THE ROOF", 3, [P3(HANG, -98, 6.6, 8)], [P3(HANG, 4, 0.3, 15), P3(HANG, 28, 0.3, 15), P3(HANG, 52, 0.3, 15)], run_of((HANG, -188), (HANG, -98)), 50, "roll", sign=beside(HANG, -112, RIGHT, 14, 14))
plan.jump("call", "LONG DISTANCE CALL", 4, [P3(-34, -72, 6.6, 8)], [P3(-34, -195, HILL - 0.4, 19), P3(-34, -178, HILL + 3.4, 12)], run_of((-34, 44), (-34, -72)), 53, "roll", sign=beside(-34, -58, LEFT, 16, 14))
plan.jump("waiting", "CALL WAITING", 3, [P3(-14, -195, HILL + 11.0, 13)], [P3(35, -195, HILL - 0.4, 19), P3(20, -195, HILL + 5.0, 16)], run_of((-96, -195), (-63, -195), (-13, -195)), 38, "roll", both=True, sign=beside(-66, -195, UP, 6, 17))
plan.jump("dealer", "TAKE ME TO YOUR DEALER", 3, [P3(73, 125, 10.4, 12)], [P3(118, 125, 11.4, 9.5), P3(150, 108, 11.4, 9.5)], run_of((-43, 125), (6, 125), (75.5, 125)), 31, "roll", sign=beside(-30, 125, UP, -2, -8))
def off_tank(k, *local):
    u, v, yaw = TANKS[k]
    x, z = W(u, v)
    return [turned(x, z, yaw, lx, lz) for lx, lz in local]


wind = [(11.4 * np.cos(np.radians(a)), -11.4 * np.sin(np.radians(a))) for a in range(0, 361, 24)]      # once round and up
edge_ = off_tank(0, (11.0, -3.0))[0]
plan.jump("smoking", "NO SMOKING", 3, [P3(118, 125, 11.4, 9.5), (edge_[0], 11.2, edge_[1], 6)], [P3(150, 108, 11.4, 9.5)], off_tank(0, (11.4, 40), *wind, (11.2, -5.0)), 22, "double", both=True)
plan.jump("countdown", "COUNTDOWN", 3, [P3(*SILO, -15.4, 13)], [], run_of((HANG, 60), (HANG, 90)), 12, "roll", through=P3(*SILO, 20.0, 5.6), sign=beside(HANG, 82, RIGHT, 16, 17))
plan.jump("step", "ONE SMALL STEP", 2, [(-81, 0.6, 150, 11)], [(-81, 3.0, 180, 24), (-81, 7.0, 184, 24)], [(-81, 118), (-81, 151)], 22, "roll", sign=(-66, 130, 176))
plan.jump("leap", "GIANT LEAP", 4, [(-81, 9.0, 186, 24), (-81, 3.0, 178, 24)], [], [(-81, 118), (-81, 151), (-81, 186)], 30, "roll", through=(-81, 34.0, 187.5, 7.0), lip_y=12.6)
plan.jump("landing", "CLEARED FOR LANDING", 5, [P3(15, -1.6, 8.0, 12)], [], run_of((20 - 125 * c, -3.3 + 125 * s_), (20, -3.3)), 54, "roll", through=P3(*TOWER, 19.7, 4.5), sign=beside(20 - 70 * c, -3.3 + 70 * s_, UP + LANE, 0, 8))
plan.jump("landing_site", "SOFT LANDING", 2, [P3(CUT_U, END_V - 2, 4.0, 9)], [P3(CUT_U, 214, 0.5, 16), P3(CUT_U, 238, 1.0, 18)], run_of((CUT_U, 96), (CUT_U, END_V - 0.5)), 31, "roll", sign=beside(CUT_U, 166, RIGHT, 0, 15))
plan.jump("washboard", "WASHBOARD", 3, [P3(91, -62, 4.6, 9)], [P3(143, -62, 5.4, 11), P3(167, -62, 5.4, 11)], run_of((30 + 34, -62), (91, -62)), 33, "roll", sign=beside(82, -62, UP, 6, -16))

# --- Prizes: 1 small battery, 2 big one, 3 medkit, 4 crate -----------------------------------------------------------------------

def prize(kind, u, v, y):
    x, z = W(u, v)
    plan.prize(kind, x, y, z)


prize(3, 118, 125, 12.3)                          # on the first tank, and more on the next
prize(2, 150, 108, 12.3)
prize(4, 165, 72, 12.3)
prize(2, *TOWER, 19.8)                            # in the tower
prize(4, *SILO, 24.5)                             # above the crane
prize(1, HANG, -20, 30.0)
prize(2, -34, -130, 34.0)
prize(3, 35, -195, HILL - 0.6)
prize(1, -34, -195, HILL - 0.6)
prize(2, 0, -195, HILL + 19.0)
prize(3, CUT_U, -95, 6.5)                         # floats over the trench, where nothing weighs much
prize(1, 120, 66, 6.5)
prize(1, 143, -62, 1.3)
prize(3, 191, -62, 7.8)
prize(1, 190, 42, 4.3)
prize(1, -170, -62, 4.3)
plan.prize(2, -81, 30.0, 184)
plan.prize(3, -81, 8.0, 160)
prize(2, 45, -14, 13.5)
prize(1, 112, 0, 1.2)

# --- Where feet cannot go ---------------------------------------------------------------------------------------------------------

blocked = feet(plan, skip=("silo_shaft", "silo_rim", "jump_sign", "helipad"))       # Up on the helipads nobody is safe: the ground follows them.
blocked |= uv_box(HANG, -103.5, 5.2, 9.5) <= 0       # under the ramps in the hangars
blocked |= uv_box(-34, -66.5, 5.2, 9.5) <= 0
blocked |= (pit < 17.0)
save_f32(OUT + "/height.f32", h)
Image.fromarray((holes * 255).astype(np.uint8), "L").save(OUT + "/holes.png")
Image.fromarray((blocked * 255).astype(np.uint8), "L").save(OUT + "/blocked.png")

# --- Plants, rocks and rubbish --------------------------------------------------------------------------------------------------------

free = smooth(1.5, 7.0, hard_ground) * smooth(8.0, 11.0, np.where(V > 8, rd, 99))
free *= 1.0 - np.clip(track_mask * 1.4, 0, 1)
free *= 1.0 - np.clip(yard * 1.6, 0, 1)
free *= (inset > 1.0) & ~ndimage.binary_dilation(blocked | holes, iterations=2)
free *= ~(in_cut & (cut_d < edge + 1)) | (np.abs(V) > 60)
big = {"hangar_a": 34, "radar_dish": 27, "saucer_wreck": 41, "moon_set": 36, "helipad": 29, "bunker": 19, "tank_v": 18, "tank_h": 14, "ski_jump": 26, "silo_rim": 34, "quonset": 17, "quonset_open": 17, "gift_shop": 12, "gate": 11}
for s in plan.things:
    free *= np.hypot(X - s["x"], Z - s["z"]) > big.get(s["id"], 4.5)
for k in plan.litter:
    free *= np.hypot(X - k[1], Z - k[2]) > 1.8
LANES = [uv_line((HANG, -200), (HANG, -110)), uv_line((-34, 48), (-34, -50)), uv_line((-100, -195), (100, -195)), uv_line((-45, 125), (8, 125)), uv_line((CUT_U, 186), (CUT_U, 246)),
         uv_line((60, -62), (206, -62)), Path([(-81, 112), (-81, 150)]), uv_line((60, 0), (170, 0)), uv_line((20 - 150 * c, -3.3 + 150 * s_), (-30, 13))]
for p in LANES:
    free *= p.field()[0] > 8
props = []


def scatter(ids, count, weight, scale, sink=0.0, spacing=3.0, solid=False):
    """Weighted dart throwing."""
    w = np.clip(weight * free, 0, None).ravel()
    if w.sum() <= 0:
        return
    placed = []
    for k in rng.choice(N * N, size=count * 6, p=w / w.sum()):
        if len(placed) >= count:
            break
        x = k % N - HALF + rng.uniform(-0.5, 0.5)
        z = k // N - HALF + rng.uniform(-0.5, 0.5)
        if any((x - q[0]) ** 2 + (z - q[1]) ** 2 < spacing * spacing for q in placed[-900:]):
            continue
        placed.append((x, z))
        sc = rng.uniform(*scale)
        props.append([ids[rng.integers(len(ids))], round(x, 2), round(plan.ground(x, z) - sink * sc, 2), round(z, 2), round(rng.uniform(0, 360)), round(sc, 2), 1 if solid else 0])


open_ground = smooth(0.55, 0.2, sl)
patch = np.clip(noise(31, 201) * 0.9 + 0.35, 0, 1)
patch2 = np.clip(noise(24, 203) * 0.9 + 0.25, 0, 1)
dry = smooth(0.95, 1.25, lake) * np.where(in_cut & (cut_d < edge + 6), 0.0, 1.0)
scatter(["shrub_02:0", "shrub_02:1", "shrub_02:2", "shrub_04:0", "shrub_04:1"], 900, open_ground * patch * dry, (0.6, 1.3), 0.05, 1.6)
scatter(["wild_rooibos_bush:0", "searsia_burchellii:0"], 210, open_ground * patch2 * dry, (0.6, 1.1), 0.08, 3.5)
scatter(["dry_branches_medium_01:0"], 120, open_ground * dry, (0.7, 1.4), 0.03, 4)
scatter(["namaqualand_rocks_01:0"], 420, (0.2 + smooth(0.2, 0.7, sl) * 1.6 + (in_cut & (cut_d < edge + 9)) * 0.8) * smooth(0.2, 0.6, gravel), (0.5, 1.3), 0.1, 3)
foot = np.exp(-((hill_d - HILL_FOOT + 1) / 5.0) ** 2) + 0.35 * np.exp(-((lake - 1.12) / 0.05) ** 2)
scatter(["namaqualand_boulder_02:0", "namaqualand_boulder_03:0", "namaqualand_boulder_04:0", "namaqualand_boulder_05:0", "namaqualand_boulder_06:0"], 70, foot * smooth(1.4, 0.8, sl) + 0.01 * open_ground * dry, (0.7, 1.7), 0.25, 9, True)
scatter(["quiver_tree_01:0", "quiver_tree_02:0"], 38, open_ground * dry * smooth(25, 60, busy), (0.8, 1.4), 0.05, 14, True)
scatter(["dead_quiver_trunk:0", "dead_tree_trunk_02:0"], 24, open_ground * dry, (0.8, 1.3), 0.05, 14, True)

# --- Out ------------------------------------------------------------------------------------------------------------------------------

def pts(path, step, y=None):
    xz = np.vstack([path.xz[::step], path.xz[-1:]])
    if y is None:
        return [[round(float(x), 2), round(float(z), 2)] for x, z in xz]
    return [[round(float(x), 2), round(float(q), 3), round(float(z), 2)] for (x, z), q in zip(xz, np.append(y[::step], y[-1]))]


for s in plan.things:                             # what stands on something else
    if s.get("lift"):
        s["y"] = round(plan.ground(s["x"], s["z"]) + 2.62 * s.pop("lift"), 3)
        s["snap"] = False
runway_line = [W(u, 0) for u in list(range(-240, -30, 6)) + list(range(66, 241, 6))]
data = {
    "id": "area", "sun": [round(float(v), 4) for v in TO_MOON], "structures": plan.things, "props": props, "litter": plan.litter,
    "mouths": [{"id": "bunker_mouth", "x": round(W(*BUNK)[0], 3), "y": BUNK_Y, "z": round(W(*BUNK)[1], 3), "yaw": UP}],
    "tunnel": {"pts": pts(pipe, 4), "floors": [round(float(q), 3) for q in np.append(pipe_y[::4], pipe_y[-1])], "floor": -16.0, "radius": R, "window": [round(float(WIN[0]), 3), round(float(WIN[1]), 3)]},
    "pits": [[round(W(*SILO)[0], 3), -16.0, round(W(*SILO)[1], 3), 14.0]],
    "beams": [{"x": round(W(*SILO)[0], 3), "z": round(W(*SILO)[1], 3), "y0": -16.0, "y1": 6.0, "r": 3.0}],
    "light_feet": [[round(-81.0, 1), 1, 162.0, 40.0, 80.0], [round(W(CUT_U, -95)[0], 2), -8, round(W(CUT_U, -95)[1], 2), 25.0, 34.0], [round(W(40, 125)[0], 2), -5, round(W(40, 125)[1], 2), 36.0, 40.0]],
    "road": [[round(x, 2), 0.0, round(z, 2)] for x, z in runway_line], "canyon": [[round(W(CUT_U, v)[0], 1), round(W(CUT_U, v)[1], 1)] for v in range(-160, 171, 5)],
    "prizes": plan.prizes, "jumps": plan.jumps, "start": [round(W(-205, 0)[0], 2), round(W(-205, 0)[1], 2), UP], "boss": [round(W(-20, 0)[0], 2), round(W(-20, 0)[1], 2)],
}
save_json(OUT + "/layout.json", data)

# --- Preview --------------------------------------------------------------------------------------------------------------------------------

prev = shade(h, TO_MOON) * (0.35 + 0.65 * moon) * (0.4 + 0.6 * view)
rgb = np.stack([prev * 0.8, prev * 0.86, prev * 1.0], axis=-1)
hn = np.clip((h + 16) / 32, 0, 1)
rgb = rgb * 0.75 + 0.25 * np.stack([hn, hn, hn], axis=-1)
rgb = lerp(rgb, np.array([0.62, 0.60, 0.55]) * prev[..., None], np.clip(yard, 0, 1)[..., None] * 0.6)
rgb = lerp(rgb, np.array([0.5, 0.36, 0.2]) * prev[..., None], np.clip(dirt, 0, 1)[..., None] * 0.5)
rgb = lerp(rgb, np.array([0.5, 0.12, 0.02]) * prev[..., None], np.clip(scorch, 0, 1)[..., None] * 0.6)
rgb[np.abs(run_v) < RUN_HALF] *= 0.45
rgb[np.abs(road_d) < 5.4] *= 0.45
rgb[holes] = [1, 0, 1]
rgb[blocked] = rgb[blocked] * 0.5 + np.array([0.5, 0.1, 0.0])
for z0, x0 in [(0, 0), (0, N - 1), (N - 1, 0), (N - 1, N - 1)]:
    pass
big_ = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).resize((N * 4, N * 4), Image.BICUBIC)
from PIL import ImageDraw
draw = ImageDraw.Draw(big_)
for s in plan.things:
    x, z = (s["x"] + HALF) * 4, (s["z"] + HALF) * 4
    miss = s["id"] in plan.missing
    draw.ellipse((x - 3, z - 3, x + 3, z + 3), fill=(255, 80, 80) if miss else (80, 255, 80))
    if s["id"] not in ("runway_light", "blast_wall", "jump_sign") and not s["id"].startswith("container"):
        draw.text((x + 5, z - 5), s["id"], fill=(255, 220, 120) if miss else (160, 255, 160))
for j in plan.jumps:
    for z_, col in [("a", (0, 255, 255)), ("b", (255, 255, 0))]:
        for q in j[z_]:
            draw.ellipse([(q[0] + HALF - q[3]) * 4, (q[2] + HALF - q[3]) * 4, (q[0] + HALF + q[3]) * 4, (q[2] + HALF + q[3]) * 4], outline=col)
    draw.line([((x + HALF) * 4, (z + HALF) * 4) for x, z in j["run"]], fill=(255, 255, 255), width=1)
for k in plan.prizes:
    draw.rectangle(((k[1] + HALF) * 4 - 2, (k[3] + HALF) * 4 - 2, (k[1] + HALF) * 4 + 2, (k[3] + HALF) * 4 + 2), fill=(255, 0, 255))
shots = os.path.abspath(os.path.join(OUT, "..", "..", "..", "shots", "maps"))
os.makedirs(shots, exist_ok=True)
big_.save(shots + "/area.png")
print("height %.1f..%.1f  props %d  structures %d  tunnel %.0f m  steep %.1f%%" % (h.min(), h.max(), len(props), len(plan.things), pipe.len, 100.0 * np.mean(sl > 1.2)))
print("no model yet:", " ".join(sorted(plan.missing)))
