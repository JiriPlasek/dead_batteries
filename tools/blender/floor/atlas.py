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
            bristle=(8, 1120, 520, 1632), cheddar=(540, 1120, 700, 1280), tips=(720, 1120, 880, 1280))          # hair of a broom, runs up the sheet, dusty at its upper end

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


# what fell off the table and off the shelves, the same goods as in the room. 1 = round things: can = print once round a tin (13.3 x 9 m), label, back,
# neck = of the beer bottle, mug = once round, tin = front of a tin of paint; strips across the whole sheet that repeat: band = outside of the
# ashtray (15.1 m long, 1.9 m high), tray = its inside (rim above, 5.2 m of the way down to the middle), stitch = a seam (16 m, 0.5 m), break = broken
# glazed ware (16 m; glaze above and below, 0.4 m)
GOODS1 = dict(can=(8, 8, 1124, 762), label=(1140, 8, 1783, 483), back=(1140, 492, 1538, 798), neck=(1548, 492, 1900, 645), mug=(8, 812, 1296, 1222),
              tin=(1310, 812, 2040, 1222), band=(1236, 1494), tray=(1508, 1908), stitch=(1922, 1980), snap=(1990, 2040), drab=(1795, 8, 2040, 483))
# drab = small bottle of model paint, once round (5 m) up the sheet x 2.6 m high (its foot on the right)
# 2 = flat things: front and top of the car battery (12.8 x 7.7 and 13 x 3.2 m), name plate, warning and a note on the dock (9.9 x 2.3, 4 x 3,
# 9.9 x 2.2 m), plate under the stool (8 x 4 m), insole (4.6 x 6 m, toe above), labels of the video (5 x 3.1, 9.4 x 1.25 m) and the cassette (5.7 x 2.6 m),
# matchbox (3.4 x 2.3 m and its striking side), five bits of tape on the sockets, rating plate, core of the tape roll (once round, 3.1 m wide), its layers
GOODS2 = dict(cell=(8, 8, 1032, 624), cell_top=(8, 638, 1048, 894), name=(1048, 8, 2040, 236), warn=(1048, 248, 1448, 548), note=(1048, 638, 2040, 858), seat=(8, 908, 648, 1228),
              insole=(660, 908, 1074, 1448), video=(1088, 908, 1638, 1248), video_side=(1088, 1400, 2028, 1525), cassette=(8, 1240, 635, 1526), matchbox=(1650, 908, 2040, 1172),
              strike=(1650, 1184, 2040, 1293), tapes=[(8 + 308 * i, 1540, 308 + 308 * i, 1660) for i in range(5)], rating=(1550, 1540, 2040, 1790), core=(8, 1680, 1544, 1990),
              layers=(1550, 1800, 2040, 1900), pat=(1550, 1912, 1800, 2040))
# the small stuff, one surface for all of it. Discs: middle x, middle y, radius. Otherwise corners. Metres they stand for: coins 2 and 1.6, cap 1.7, biscuit
# (upper half of it) 4.5 x 2.3, dice 1, halves of dominoes 1.5, battery labels once round 2.9 x 3.1 and 2.1 x 2.7 (plus above), cork once round 4.8 x 2.9 (wine below),
# receipt 3.6 x 6.3, cigarette 1.9 along (filter on the left) x 1.6 round, teabag 3.8, fly = hind part above, chest and an eye below, ash 3.75 and dust 3.4 (both
# repeat within their boxes), pencil 11.2 along (point on the right) x 1.4 round, lead = its cone 1.4 (point on the right), match 2.6, thread, mill 7
LITTER = dict(coins=[(1828, 1272, 130), (814, 1192, 130), (446, 1206, 130), (138, 1216, 130)], cap=(1086, 1248, 130), cap_in=(116, 1832, 108),
              pill=(1292, 1182, 64), filter=(1033, 405, 61), burnt=(1283, 1529, 61), cork_end=(527, 1965, 63),
              dice=[(1062, 1388, 1212, 1538), (970, 184, 1120, 334), (1860, 174, 2010, 324), (1850, 1412, 2000, 1562), (1850, 1570, 2000, 1720), (1314, 1728, 1464, 1878)],
              domino=[(1434, 1258, 1634, 1458), (854, 1388, 1054, 1588), (1642, 1412, 1842, 1612), (690, 1620, 890, 1820), (690, 1828, 890, 2028), (898, 1620, 1098, 1820), (898, 1828, 1098, 2028)],
              pencil=(6, 6, 1126, 176), mill=(6, 184, 946, 224), ash=(1134, 6, 1614, 486), match=(6, 232, 486, 322), biscuit=(494, 232, 962, 472),
              dust=(6, 330, 446, 770), receipt=(1622, 6, 1852, 406), domino_back=(1622, 414, 2002, 604), teabag=(454, 480, 814, 840), cork=(6, 778, 366, 1008),
              cig=(822, 494, 1172, 784), ticket=(1180, 494, 1510, 664), aa=(1518, 612, 1818, 934), marble=(1180, 672, 1500, 832), crisp=(822, 792, 1122, 1052),
              lead=(1130, 840, 1430, 1010), tin=(374, 848, 674, 968), rust=(374, 976, 674, 1066), nylon=(6, 1016, 306, 1076), aaa=(1826, 612, 2038, 892),
              thread=(1438, 942, 1718, 1052), char=(1130, 1018, 1410, 1108), rubber=(1726, 942, 1996, 1132), tooth=(1418, 1060, 1688, 1250),
              peanut=(586, 1332, 846, 1532), gum=(278, 1346, 538, 1526), brass=(6, 1356, 266, 1456), fly=(6, 1464, 256, 1714), wing=(264, 1534, 514, 1664),
              popcorn=(234, 1722, 454, 1942), crumb=(462, 1672, 682, 1892), puzzle=(1226, 1258, 1426, 1458), tea=(1106, 1620, 1306, 1820),
              crust=(1106, 1828, 1306, 1988), rubber_body=(1860, 6, 2020, 166), raisin=(1314, 1886, 1464, 2036), hull=(682, 848, 802, 998),
              puzzle_back=(1314, 1600, 1434, 1720), ivory=(522, 1540, 642, 1660), kernel=(1442, 1620, 1562, 1720), head=(6, 1950, 116, 2040),
              wires=[(1480 + 70 * i, 1736, 1542 + 70 * i, 1886) for i in range(3)], strands=(1692, 1736, 1842, 1796), tag=(1692, 1804, 1872, 1960), lint=(1480, 1894, 1684, 2044),
              fibre=[(1882 + 40 * i, 1970, 1914 + 40 * i, 2042) for i in range(4)])
# added by hand after packing: insulation of three wires (0.66 m round x 1.6 along, live, neutral, earth), their copper (1.2 along x 0.5), label on
# the string of a teabag 1.45 x 1.25 m, fluff, and what it is made of: a pale thread, a red one, a blue one, somebody's hair


# the last finds. rule = steel rule, 20.48 x 1.92 m, nought on the left; label = of the warped record (3.2 m); cards 4.03 x 5.63 m: back, ace, king, seven, nine,
# joker; tort = tortoiseshell, 2.1 x 4.2 m; torch = label round its barrel 1.9 x 4.36 m; tab = moulded on a sprue 2.03 x 0.75 m; reflector 1.6 m; warn = tape on the
# torch 4.2 x 1.35 m; rear = back of the big poster, runs across the whole sheet and repeats after 32 m, 8.75 m high, its rim above
FINDS = dict(rule=(0, 8, 2048, 200), label=(412, 616, 400), cards=[(832 + 332 * (i % 3), 216 + 460 * (i // 3), 1154 + 332 * (i % 3), 666 + 460 * (i // 3)) for i in range(6)],
             tort=(1830, 216, 2040, 636), torch=(1830, 646, 2040, 1126), tab=(8, 1030, 268, 1126), reflector=(140, 1300, 124), warn=(290, 1030, 750, 1178),
             price=(290, 1190, 490, 1314), rear=(1480, 2040))
# magazines, A4 = 13.44 x 19 m: two covers, a back cover (its head on the left), a page out of one, a card that fell out of it (9.47 x 6.7 m)
MAGS = dict(a=(8, 8, 1016, 1433), b=(1032, 8, 2040, 1433), rear=(8, 1450, 808, 2016), page=(822, 1450, 1622, 2016), card=(1636, 1450, 2036, 1733))


def uv(x, y, W=2048, H=2048):
    return x / W, 1.0 - y / H
