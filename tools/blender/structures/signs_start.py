"""Paints the board over the start gate of the dirt track, 4:1.   usage: python -I signs_start.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signs import Sign, line, poly, rrect  # noqa: E402

W, H = 1536, 384
INK, BONE, RED, YELLOW = "#1b1815", "#ece2c6", "#a3211a", "#e3ab2a"

s = Sign(W, H, BONE, 431)
s.planks(4, vertical=False, grain=0.2)
for side in (0, 1):                                  # a chequered end on either side
    for i in range(4):
        for k in range(8):
            if (i + k) % 2 == 0:
                x = i * 48 + (W - 192) * side
                s.draw(rrect(x, k * 48, x + 48, k * 48 + 48, 0), INK)
s.text("NOWHERE 500", W / 2, 142, f="alfa", col=RED, box=(1040, 168), shadow=INK, sh=(6, 6), jitter=0.4)
s.draw(line([(236, 252), (W - 236, 248)], 7), INK)
s.text("FEET. IT IS FIVE HUNDRED FEET.", W / 2, 312, f="anton", col=INK, box=(1000, 74), jitter=0.4)
s.reseam()
s.fade(0.2)
s.chips(0.05, "#6b4a33", "#9a8768", 40)
s.scratches(9)
s.bullets(6, 6, wood=True)
at = [(x, y) for x in (30, 512, 1024, W - 30) for y in (22, H - 22)]
s.points += [(x, y, 0.45) for x, y in at]
s.bolts(at, 5)
s.rust(0.55, length=0.2)
s.grime(0.34)
s.dust(0.10)
s.save("start_gate")
