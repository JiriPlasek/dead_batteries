"""Where things are on the sheets that have a layout, in pixels from the top left corner. Read by the painters and by the models."""

# table wood: bands across the whole sheet, 128 pixels to a metre, repeats every 16 m along the grain
# (side = the lower part of the face, where no cup has stood: for whatever is upright)
WOOD = dict(px=128, face=(0, 880), side=(566, 880), raw=(880, 1650), torn=(1650, 2048))

# record player: middle and radius of the label (3.2 m); grooves from the record's edge (9.6 m, above) to the label (below), wound round
# twice; strobe dots; control panel 144 x 48 mm = 9.2 x 3.07 m; maker's plate 4 x 1 m; scale round the counterweight; plain black
PLAYER = dict(label=(416, 416, 408), groove=(848, 1664), strobe=(1680, 1744), panel=(864, 16, 2016, 400), plate=(16, 1776, 528, 1904), counter=(16, 1920, 1040, 1984),
              tape=(1100, 1780, 1420, 1900), wires=[(1440 + 32 * i, 1780, 1464 + 32 * i, 1900) for i in range(4)], dark=(1600, 1780, 2030, 2030))

# the fan's carton: two printed flaps, 92 pixels to a metre, the fold is above
FAN = dict(px=92, a=(8, 8, 1848, 974), b=(8, 1000, 1848, 1966))

# things many pieces need. Strips run across the whole sheet and repeat: cut edge of corrugated board (6.4 m long, 0.2 m high), edges of
# books (16 m long; 2.5 and 2 m high), edge of seven plies (16 m, 0.7 m). Below them single prints.
BITS = dict(flute=(8, 72), pages=(88, 408), pages2=(424, 680), ply=(696, 792),
            badge=(224, 1032, 200), sachet=(16, 1248, 296, 1580), slip=(448, 832, 640, 1432), label=(1008, 832, 2032, 1131), envelope=(1008, 1676, 1748, 2040),
            address=(16, 1600, 826, 2040), bend=(848, 832, 992, 1592), trap=(1008, 1148, 2032, 1660),
            broom=(664, 832, 832, 1432), tape=(312, 1440, 840, 1592), tape2=(1764, 1676, 2040, 1776))
# address label 9 x 4.9 m; "do not bend" 3 x 15.8 m, reads up the sheet; base of the rat trap 9 x 4.5 m, its front on the left;
# label of the broom 12 x 3.4 m, reads up the sheet; two bits of masking tape, 11 x 3.2 and 6.6 x 2.4 m

# poster that lines the tube, 420 x 594 mm on the whole sheet. Pizza box: 1 = inside of the tray, 21 x 21 m on the whole sheet, front below;
# 2 = inside of the lid (21 x 25.1 m, hinge below) and the print on the walls (21 x 2.6 m, reads down the sheet); food = lid from outside,
# the last slice (100 pixels per metre, tip on the left) and a strip of what one sees where it was cut
POSTER = dict(w=420 * 0.064, h=594 * 0.064)
PIZZA2 = dict(px=81, lid=(0, 0, 1701, 2033), wall=(1716, 0, 1927, 1701))
FOOD = dict(top=(8, 8, 1100, 1100), slice=(1120, 8, 2040, 700), crumb=(1120, 716, 2040, 780),
            bristle=(8, 1120, 520, 1632))          # hair of a broom, runs up the sheet, dusty at its upper end

# skateboard, 70 pixels per metre, 13 m = 910 pixels across; along the sheet runs the way from the broken end (tail) or to it (nose):
# tail = 12.2 to 41.2 m from the break, mid = 0 to 12.2 m, nose = its 10.14 m, round end on the left; crack = what one sees above where it
# broke (4.3 m along the sheet); wheel = middle and radius of its face (1.66 m); tread = profile across, once round along
DECK = dict(px=70, cut=12.2, tail=(8, 8, 2038, 918), mid=(8, 930, 862, 1840), nose=(880, 930, 1590, 1840), crack=(1610, 930, 2040, 1840), crack_m=4.3,
            wheel=(102, 1946, 92), tread=(212, 1856, 1402, 2036))

# books, pixels per metre and places. a, b, d, e, c = front covers, upright, spine side on the left; *_spine = backs, head on the left, front
# cover above; s1 to s3 = backs standing in the sheet, head above, front cover on the right. wrap = back, spine and front of the book that
# stands like a tent; its spine lies between the given shares of the width. left, right = the pages one drives under
BOOKS = {1: dict(px=100, a=(6, 6, 1106, 1506), b=(1126, 6, 2026, 1406), a_spine=(6, 1524, 1506, 1831), b_spine=(6, 1848, 1406, 2038)),
         2: dict(px=96, e=(6, 6, 1177, 1542), d=(1198, 6, 2024, 1292), e_spine=(6, 1560, 1542, 1728), d_spine=(6, 1746, 1292, 2034)),
         3: dict(px=96, c=(6, 6, 1302, 1686), c_spine=(6, 1704, 1686, 1934), s1=(1322, 6, 1543, 1600), s2=(1562, 6, 1783, 1600), s3=(1802, 6, 2023, 1600)),
         4: dict(px=68, wrap=(8, 8, 2036, 1504), spine=(0.468, 0.532)),
         "page": dict(px=80, left=(8, 8, 1016, 1720), right=(1032, 8, 2040, 1720))}
# cutting mat: 14 m across the sheet, 12.8 m along it, repeats along. Tints of book cloth
MAT = dict(half=7.0, run=12.8)
CLOTH = dict(green="528064", red="b44c43", blue="466088", black="4e4a47")

# toy track: one column is the whole section unrolled, 133 pixels to a metre across, middle of the lane at `mid`; the other is the plain
# underside (each half squeezed into it). It runs up the sheet and repeats every 16 m
TRACK = dict(px=133, mid=868, half=6.43, under=(1748, 2040), run=16.0)


def uv(x, y, W=2048, H=2048):
    return x / W, 1.0 - y / H
