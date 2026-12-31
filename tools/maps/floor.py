"""Act 3: The Floor. Run: python floor.py [folder]   (writes game/maps/floor/)

The shop floor at night, where everybody ends up when the table gives way. x runs east, z south. The counter stands in the north with
Dale behind it, the radiator on the west wall, Dustin's dock on the east wall, the floor lamp in the south-east corner. In the
south-west lies what came down from the table. A drain runs across the south and ends in a gully one can ride round.

How it is meant to be driven:
  heap -> plank over the drain -> cat ramp -> through the table -> behind the counter -> shelf -> out through its front -> arena
  toy track: loop, curve, gap -> gully -> drain -> radiator pipes -> fan
  rug -> skateboard -> over the drain -> arena;  lamp -> Fort Dale -> rug;  books -> record player, which turns"""
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from terrainkit import *

SEED = 303
rng = np.random.default_rng(SEED)
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else out_dir("floor")
os.makedirs(OUT, exist_ok=True)
TO_LAMP = np.array([0.66, 0.47, 0.60])            # the floor lamp in the south-east corner, seen from the middle
TO_LAMP = TO_LAMP / np.linalg.norm(TO_LAMP)
NORTH, SOUTH, WEST, EAST = 0.0, 180.0, 90.0, -90.0
inset = table_inset()

ARENA = (15.0, -30.0, 72.0)                       # where Dustin fights: x, z, radius. Nothing solid stands in it
DRAIN_Z, DRAIN_HALF, DRAIN_DEEP = 92.0, 11.0, 5.5
GULLY = (138.0, 92.0, 22.0, 7.5)                  # x, z, radius, depth
HEAP = (-152.0, 156.0)
RUG = (52.0, 154.5, 76.0, 50.5)                   # x, z, half sizes: 2.4 x 1.6 m of somebody's front room
RUG_UP = 0.42

# --- Ground ----------------------------------------------------------------------------------------------------------

h = fbm(95, 3, SEED) * 0.16 + fbm(26, 2, SEED + 5) * 0.05

# The rug, with a fold that nobody ever smoothed out.
rug_d = np.maximum(np.abs(X - RUG[0]) - RUG[2], np.abs(Z - RUG[1]) - RUG[3])
on_rug = smooth(0.7, -0.7, rug_d)
fold_x = -8.0 + 5.0 * np.sin(Z * 0.052) + 0.10 * (Z - 150.0)
fold = 1.7 * np.exp(-((X - fold_x) / 3.6) ** 2) * smooth(204.0, 190.0, Z) * smooth(105.0, 118.0, Z)
fold2 = 1.1 * np.exp(-((Z - 188.0 - 3.0 * np.sin(X * 0.06)) / 3.0) ** 2) * smooth(6.0, 24.0, X) * smooth(112.0, 92.0, X)
h = h * (1.0 - on_rug * 0.8) + on_rug * (RUG_UP + fold + fold2)

# What came down from the table: Arizona, mostly. Wide enough for eight cars to land on.
hx, hz = X - HEAP[0], Z - HEAP[1]
ha = np.arctan2(hz, hx)
hr = np.hypot(hx, hz) / (1.0 + 0.09 * np.sin(ha * 3 + 0.8) + 0.05 * np.sin(ha * 5 + 2.0) + 0.03 * np.sin(ha * 9))
heap = 10.5 * smooth(47.0, 9.0, hr) ** 1.12 + fbm(17, 3, SEED + 9) * 0.55 * smooth(48.0, 34.0, hr)
heap = heap * (hr < 47.0) + 0.0
second = 4.2 * smooth(21.0, 3.0, np.hypot(X + 186.0, Z - 128.0)) + 3.0 * smooth(17.0, 3.0, np.hypot(X + 112.0, Z - 184.0))
h = h + np.maximum(heap, second)

# --- The drain --------------------------------------------------------------------------------------------------------

along = np.abs(Z - DRAIN_Z)
west_end = smooth(-206.0, -184.0, X)              # it comes up to the wall, so that one can ride on up it
bottom = -DRAIN_DEEP * west_end
drain = bottom + arc_profile(along, DRAIN_HALF, DRAIN_DEEP) * west_end
in_drain = (along < DRAIN_HALF) & (X < GULLY[0]) & (X > -207.0)
gd = np.hypot(X - GULLY[0], Z - GULLY[1])
bowl = -GULLY[3] + arc_profile(np.maximum(gd - 3.0, 0.0), GULLY[2] - 3.0, GULLY[3])
kerb = 2.6 * np.exp(-((gd - GULLY[2] - 3.5) / 3.4) ** 2) * smooth(-0.35, 0.25, (X - GULLY[0]) / GULLY[2]) * smooth(0.5, -0.1, -(Z - GULLY[1]) / GULLY[2])
h = np.where(gd > GULLY[2], h + kerb, h)          # a kerb on the far side: whoever comes in from the track is turned round, not thrown out
dug = np.minimum(np.where(in_drain, drain, 99.0), np.where(gd < GULLY[2], bowl, 99.0))
h = np.where(dug < 90.0, np.minimum(h, dug), h)

h = lerp(ndimage.gaussian_filter(h, 0.7), h, smooth(2.0, 0.6, np.minimum(np.abs(along - DRAIN_HALF), 9.0)) * 0.6)
h = lerp(0.0, h, smooth(-1.0, 7.0, inset))        # the foot of the wall is exactly 0 all the way round

# --- What stands on it ---------------------------------------------------------------------------------------------------

plan = Plan(h, rng)
put = plan.put
F = "floor/"

# North: the counter, and who stands behind it.
put("counter_kick", -30, -126, SOUTH, y=0.0)
put("dale_feet", -14, -186, SOUTH, y=0.0)
put(F + "ashtray", -86, -184, 40, y=0.0)

# West: the wall with the radiator, the table that costs four pounds, and the plank that leads into it.
put("radiator", -224, -14, WEST, y=0.0)
put("table_under", -120, -50, NORTH, y=0.0)
put(F + "plank_a", -120, 77, NORTH, y=0.0)
put(F + "fan_floor", -162, -144, 8, y=0.0)
put(F + "shoe", -178, -92, -14, y=0.0)
put(F + "sock", -164, -62, 70, y=0.0)
put(F + "magazines", -172, 44, 18, y=0.0)
put(F + "record_warped", -178, 4, 64, y=0.0)
put(F + "glasses", -160, 72, 40)

# The record player and the ways onto it.
RP = (-74.0, -64.0)
put(F + "record_player", *RP, NORTH, y=0.0)
put(F + "sleeve_ramp", RP[0], RP[1] + 21.0, NORTH, y=0.0)
put(F + "steel_rule_ramp", RP[0] - 7.0, RP[1] - 21.1, SOUTH, y=0.0)
put(F + "book_stairs", RP[0], 14, NORTH, y=0.0)
put(F + "cassette", -52, -98, 30)
put(F + "vhs", -96, 48, -64)

# South: over the drain and back.
put(F + "board", -40, 126, NORTH, y=0.0)
put("bar_stool", 18, 62, EAST, y=0.0)
put("box_fort", 78, 152, WEST, y=RUG_UP)
put(F + "dustpan", -74, 178, -28, y=0.0)
put(F + "broom", -92, 194, 78, y=0.0)
put(F + "table_leg", -196, 164, 24, y=1.2)
put(F + "sprue_gate", -122, 142, 90)

# South-east: the lamp.
put("lamp_foot", 176, 184, SOUTH, y=0.0)
put(F + "bottle_broken", 150, 126, 58, y=0.0)
put(F + "card_house", 188, 118, 74, y=0.0)

# East: where Dustin lives, and what feeds him.
DOCK = (194.0, -30.0)
put(F + "dock", *DOCK, WEST, y=0.0)
put("wall_socket", 224, -72, EAST, y=0.0)
put(F + "socket_strip", 200, 14, WEST, y=0.0)
put(F + "car_battery", 96, 30, -62, y=0.0)
put(F + "tube", 172, 44, NORTH, y=0.0)
put(F + "paint_tin", 118, 40, 150, y=0.0)

# North-east: the toy track. In at the west end, loop, curve to the south, up, over a gap, and on into the gully.
LINE = -192.0
put(F + "track_end", 46, LINE, EAST, y=0.0)
put(F + "track_straight", 56, LINE, EAST, y=0.0)
put(F + "track_loop", 82, LINE + 5.2, EAST, y=0.0)
OUTZ = LINE + 10.4
put(F + "track_straight", 108, OUTZ, EAST, y=0.0)
put(F + "track_curve", 116, OUTZ + 24.0, NORTH, y=0.0)
TX, TZ = 140.0, OUTZ + 24.0                       # out of the curve, heading south
put(F + "track_ramp", TX, TZ + 16.0, SOUTH, y=0.0)
put(F + "track_straight", TX, TZ + 40.0, SOUTH, y=7.0)
put(F + "track_support_high", TX, TZ + 33.0, NORTH, y=0.0)
put(F + "track_support_high", TX, TZ + 45.0, NORTH, y=0.0)
GAP = TZ + 48.0
put(F + "track_ramp_low", TX, GAP + 18.0 + 12.0, NORTH, y=0.0)
put(F + "pizza_box", 82, -112, 135, y=0.0)
put(F + "tube_crushed", 74, -152, 82, y=0.0)
put(F + "pliers", 112, -128, 30)
put(F + "screwdriver", 104, -96, -20)
put(F + "knife_hobby", 122, -104, 60)
put(F + "brush_paint", 176, -128, 200, y=0.0)
put(F + "mug_lying", 184, -176, -40, y=0.0)
put(F + "binder", 172, -98, 180, y=0.0)


plan.h = h

# --- Jumps with a name -------------------------------------------------------------------------------------------------------

# --- Prizes: 1 small battery, 2 big one, 3 medkit, 4 crate -----------------------------------------------------------------------

plan.prize(4, -120, 38.2, -60)                    # on top of the table
plan.prize(2, 138, -6.0, 92)
plan.prize(3, -74, 6.0, -64)

# --- Where feet cannot go -------------------------------------------------------------------------------------------------------

holes = np.zeros((N, N), bool)
blocked = feet(plan, skip=("jump_sign",))

# --- Surfaces ------------------------------------------------------------------------------------------------------------------

sl = slope(h)
view = sky_view(h)
lit = sun_visibility(h, TO_LAMP)
sand = smooth(0.0, 1.2, np.maximum(heap, second)) * 1.0
sand = np.maximum(sand, smooth(0.55, 0.95, 0.5 + 0.5 * noise(7, 81) + smooth(78.0, 44.0, hr) * 0.75 - 0.45) * smooth(82.0, 46.0, hr) * 0.8)
edge = np.where(X < GULLY[0], np.maximum(along - DRAIN_HALF, -9.0), 99.0)
edge = np.minimum(edge, gd - GULLY[2])
torn = smooth(4.5, 1.5, edge + noise(9, 83) * 2.6 + noise(3.0, 84) * 0.8)               # the lino was cut round the drain, badly
for x, z, r in [(176, 184, 21), (118, -128, 19), (-150, 100, 26), (-206, -80, 20), (30, -184, 17), (204, 60, 22), (-60, 206, 16)]:
    torn = np.maximum(torn, smooth(r, r - 3.0, np.hypot(X - x, Z - z) + noise(14, int(300 + x)) * 9.0 + noise(3.5, int(500 + z)) * 1.4))
torn *= (rug_d > 1.0)
wet = np.zeros((N, N))
grime = np.clip(0.30 + fbm(38, 4, 91) * 0.55 + smooth(26.0, 3.0, inset) * 0.55, 0, 1)
for x, z, r in [(-30, -112, 46), (-14, -178, 30), (138, 92, 34), (-120, -30, 30)]:
    grime = np.maximum(grime, np.clip(smooth(r, r * 0.3, np.hypot(X - x, Z - z)) * (0.75 + noise(8, 92) * 0.4), 0, 1))
splat = np.stack([sand, torn, wet, grime], axis=-1)
Image.fromarray((np.clip(splat, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT + "/splat.png")
macro = np.clip(0.5 + fbm(60, 4, 101) * 0.55, 0, 1)
old_blood = np.zeros((N, N))
masks = np.stack([view, lit, old_blood, macro], axis=-1)
Image.fromarray((np.clip(masks, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT + "/masks.png")
np.stack([np.where(edge > 60, 4000.0, edge), X + HALF], axis=-1).astype("<f4").tofile(OUT + "/road.f32")
save_f32(OUT + "/height.f32", h)
Image.fromarray((holes * 255).astype(np.uint8), "L").save(OUT + "/holes.png")
Image.fromarray((blocked * 255).astype(np.uint8), "L").save(OUT + "/blocked.png")

# --- Out ---------------------------------------------------------------------------------------------------------------------------

data = {
    "id": "floor", "sun": [round(float(v), 4) for v in TO_LAMP], "structures": plan.things, "props": [], "litter": plan.litter, "mouths": [], "pits": [],
    "road": [[round(x, 1), 0.0, DRAIN_Z] for x in np.arange(-200, 121, 6.0)], "canyon": [[round(x, 1), DRAIN_Z] for x in np.arange(-196, 121, 6.0)],
    "prizes": plan.prizes, "jumps": plan.jumps, "start": [HEAP[0] + 4, HEAP[1] - 4, -45.0], "boss": [ARENA[0], ARENA[1]],
    "arena": list(ARENA), "dock": [DOCK[0], DOCK[1], WEST], "rug": list(RUG),
}
save_json(OUT + "/layout.json", data)

# --- Preview ------------------------------------------------------------------------------------------------------------------------------

BIG = 4
prev = shade(h, TO_LAMP) * (0.35 + 0.65 * lit) * (0.4 + 0.6 * view)
rgb = np.stack([prev * 0.80, prev * 0.78, prev * 0.70], axis=-1)
rgb = lerp(rgb, np.array([0.80, 0.62, 0.42]) * prev[..., None], np.clip(sand, 0, 1)[..., None] * 0.8)
rgb = lerp(rgb, np.array([0.42, 0.48, 0.44]) * prev[..., None], np.clip(torn, 0, 1)[..., None] * 0.9)
rgb = lerp(rgb, np.array([0.55, 0.12, 0.10]) * prev[..., None], on_rug[..., None] * 0.8)
rgb[blocked] = rgb[blocked] * 0.5 + np.array([0.5, 0.1, 0.0])
pic = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).resize((N * BIG, N * BIG), Image.BICUBIC)
draw = ImageDraw.Draw(pic)


def xy(x, z):
    return (x + HALF) * BIG, (z + HALF) * BIG


tops = {}
for s in plan.things:                             # what every model covers, seen from above
    if s["id"] in plan.missing:
        continue
    if s["id"] not in tops:
        boxes = [t for t in read_glb(os.path.join(plan.MODELS, s["id"] + ".glb")).values()]
        t = np.concatenate(boxes)
        tops[s["id"]] = (t[:, :, 0].min(), t[:, :, 0].max(), t[:, :, 2].min(), t[:, :, 2].max())
    x0, x1, z0, z1 = tops[s["id"]]
    draw.polygon([xy(*turned(s["x"], s["z"], s["yaw"], a, b)) for a, b in [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]], outline=(120, 220, 255))
    a, b = turned(s["x"], s["z"], s["yaw"], 0.0, z1), turned(s["x"], s["z"], s["yaw"], 0.0, z0)
    draw.line([xy(*a), xy(*b)], fill=(255, 255, 120), width=1)
    draw.ellipse((xy(*b)[0] - 4, xy(*b)[1] - 4, xy(*b)[0] + 4, xy(*b)[1] + 4), fill=(255, 255, 120))
for s in plan.things:
    x, z = xy(s["x"], s["z"])
    draw.text((x + 5, z - 5), s["id"].split("/")[-1], fill=(255, 120, 120) if s["id"] in plan.missing else (190, 255, 190))
for j in plan.jumps:
    for z_, col in [("a", (0, 255, 255)), ("b", (255, 255, 0))]:
        for q in j[z_]:
            draw.ellipse([*xy(q[0] - q[3], q[2] - q[3]), *xy(q[0] + q[3], q[2] + q[3])], outline=col)
    draw.line([xy(x, z) for x, z in j["run"]], fill=(255, 255, 255), width=1)
draw.ellipse([*xy(ARENA[0] - ARENA[2], ARENA[1] - ARENA[2]), *xy(ARENA[0] + ARENA[2], ARENA[1] + ARENA[2])], outline=(255, 60, 255), width=2)
for k in plan.prizes:
    x, z = xy(k[1], k[3])
    draw.rectangle((x - 3, z - 3, x + 3, z + 3), fill=(255, 0, 255))
for q in range(-200, 201, 50):
    draw.text((xy(q, 0)[0], 2), str(q), fill=(255, 255, 255))
    draw.text((2, xy(0, q)[1]), str(q), fill=(255, 255, 255))
shots = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "shots", "maps"))
os.makedirs(shots, exist_ok=True)
pic.save(shots + "/floor.png")
print("height %.1f..%.1f  structures %d  steep %.1f%%" % (h.min(), h.max(), len(plan.things), 100.0 * np.mean(sl > 1.2)))
print("no model yet:", " ".join(sorted(plan.missing)))
