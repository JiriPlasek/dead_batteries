"""Things that move or break and therefore come in files of their own. Origin on the floor, or where they hang or turn."""
import math

from common import *  # noqa: F401,F403
import fight
import plan as L


def lamp(g):
    """The lamp over The Table. Origin is the hook; the shade ends 1.21 m below it (y 2.45), 1.30 m wide."""
    # hook, chain, flex
    g.torus(0.026, 0.006, (0, 0, -0.018), 14, 7, "iron_dark", (0, 1, 0), -60, 240)
    chain_links(g, (0, 0, -0.045), (0, 0, -0.70), 0.034, 0.0052, "metal_dark_rust", 6, 10)
    pts = [(0.02, 0.0, 0.02)] + [(0.024 * math.cos(i * 1.15), 0.024 * math.sin(i * 1.15), -0.05 - i * 0.045) for i in range(15)] + [(0.0, 0.0, -0.745)]
    g.tube(pts, 0.0055, 6, "rubber")
    # gallery with vents, cap
    g.lathe([(0.0005, -0.700), (0.022, -0.702), (0.030, -0.715), (0.075, -0.735), (0.092, -0.752), (0.092, -0.800), (0.100, -0.812), (0.100, -0.830)][::-1], 28, "room_metal_green", wear=[0.3, 0.5, 0.2, 0.6, 0.5, 0.2, 0.2])
    for k in range(10):
        a = math.tau * k / 10
        with g.at(rz=math.degrees(a)):
            g.box(0.030, 0.002, 0.026, (0, 0.0925, -0.776), "room_black", faces="Y")
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        g.bolt((0.1 * math.cos(a), 0.1 * math.sin(a), -0.821), (math.cos(a), math.sin(a), 0), 0.009, 0.008, "steel")
    # shade: deep, wide, rolled edge, one dent
    pr = [(0.100, -0.828), (0.165, -0.850), (0.270, -0.900), (0.390, -0.972), (0.500, -1.050), (0.585, -1.122), (0.634, -1.176), (0.648, -1.205)]

    def dent(p, r):
        a = math.atan2(p.y, p.x)
        q = math.exp(-((a - 0.9) / 0.13) ** 2 - ((p.z + 1.12) / 0.06) ** 2)
        return p * 1.0 if q < 0.01 else Vector((p.x * (1 - 0.055 * q), p.y * (1 - 0.055 * q), p.z))
    with g.warp(lambda p: dent(p, 0)):
        g.lathe(pr[::-1], 64, "room_metal_green", wear=[0.8, 0.35, 0.1, 0, 0, 0, 0.2])
        g.lathe([(r - 0.004, z - 0.004) for r, z in pr], 64, "room_enamel")
        g.torus(0.6475, 0.0085, (0, 0, -1.2045), 64, 8, "room_metal_green")
    for r, z in ((0.33, -0.937), (0.545, -1.090)):                    # pressed rings
        g.torus(r, 0.0045, (0, 0, z + 0.0035), 56, 5, "room_metal_green")
    # bulb with its cage
    g.cyl(0.030, 0.07, (0, 0, -0.905), 16, "room_ivory", c=0.004)
    with g.at(0, 0, -1.02):
        g.lathe([(0.0005, -0.082), (0.030, -0.078), (0.056, -0.056), (0.066, -0.024), (0.060, 0.012), (0.042, 0.050), (0.027, 0.085), (0.026, 0.112)], 24, "lamp_warm")
    for k in range(6):
        a = math.tau * k / 6
        c, s = math.cos(a), math.sin(a)
        g.tube(bend_path([(0.034 * c, 0.034 * s, -0.90), (0.095 * c, 0.095 * s, -0.955), (0.098 * c, 0.098 * s, -1.07), (0.030 * c, 0.030 * s, -1.135)], 0.04, 4), 0.0026, 5, "steel")
    for r, z in ((0.0975, -0.985), (0.0985, -1.055), (0.030, -1.135)):
        g.torus(r, 0.0026, (0, 0, z), 26, 5, "steel")
    # pull cord with a wooden acorn, and a strip that caught flies
    g.tube([(0.36, 0.10, -0.955), (0.365, 0.10, -1.20), (0.362, 0.102, -1.42)], 0.0016, 4, "room_paper")
    with g.at(0.362, 0.102, -1.46):
        g.lathe([(0.0005, 0.0), (0.011, 0.008), (0.014, 0.022), (0.006, 0.040), (0.0005, 0.042)], 10, "room_wood")


def stool_a(g):
    fight.pub_stool(g)


def stool_b(g):
    fight.bar_stool(g)


def chair(g):
    fight.school_chair(g)


def shutter_door(g):
    """Small door in the roller shutter. Origin at its hinges on the floor, leaf along +X, closed; the room side looks to +Y."""
    x0, x1, y0, y1 = L.WICKET
    W, H = x1 - x0, y1 - y0
    m = "room_metal"
    g.box(W - 0.008, 0.040, H - 0.008, (W / 2, 0, H / 2), m, c=0.004, step=0.5)
    for x in (0.03, W - 0.03):
        g.box(0.05, 0.012, H - 0.02, (x, 0.024, H / 2), "room_metal_dark", c=0.003)
    for z in (0.03, H * 0.52, H - 0.03):
        g.box(W - 0.11, 0.012, 0.05, (W / 2, 0.024, z), "room_metal_dark", c=0.003)
    g.box(W - 0.13, 0.004, 0.26, (W / 2, 0.022, 0.20), "steel_brushed", c=0.001)
    for z in (0.22, H / 2, H - 0.22):
        g.cyl(0.012, 0.11, (0.0, 0.030, z - 0.055), 10, "iron_dark", c=0.002)
    # panic bar
    for x in (0.13, W - 0.13):
        g.box(0.055, 0.06, 0.12, (x, 0.05, 1.02), "room_metal_dark", c=0.006)
    g.rod((0.13, 0.092, 1.02), (W - 0.13, 0.092, 1.02), 0.015, 10, "room_red")
    pic(g, "push", W / 2, 1.13, 0.0215, 0.15)
    # bolt, spyhole, letter flap with a draught brush, signs
    g.rod((W - 0.10, 0.030, 1.52), (W - 0.02, 0.030, 1.52), 0.008, 8, "steel")
    g.box(0.10, 0.012, 0.045, (W - 0.09, 0.024, 1.52), "steel", c=0.002)
    g.cyl(0.012, 0.008, (W / 2, 0.020, 1.56), 12, "room_brass", axis=(0, 1, 0), c=0.002)
    g.box(0.26, 0.010, 0.06, (W / 2, 0.026, 0.78), "room_brass", c=0.003)
    g.box(0.24, 0.006, 0.040, (W / 2, 0.033, 0.78), "room_brass", c=0.002)
    pic(g, "warn", W / 2 - 0.20, 1.72, 0.0215, 0.13, 4)
    pic(g, "t_lean", W / 2 + 0.10, 1.70, 0.0215, 0.20, -3)
    g.box(W - 0.05, 0.022, 0.03, (W / 2, 0.018, 0.012), "rubber", c=0.003)
    with g.at(W / 2, 0, 0, rz=180):                                  # the side to the yard
        for i in range(12):
            g.box(W - 0.10, 0.004, 0.10, (0, 0.021, 0.12 + i * 0.155), "room_metal_dark", c=0.001)


FILES = {"lamp": lamp, "stool_a": stool_a, "stool_b": stool_b, "chair": chair, "shutter_door": shutter_door}
