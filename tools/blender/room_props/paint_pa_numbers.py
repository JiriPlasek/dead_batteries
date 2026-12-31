"""Where things are on the back of the amplifier: read by the picture (paint_pa.py) and by the model (group_pa.py)."""
# The back, seen from the back, mm from its left and from its top (484 x 199). The model reads these too.
WINDOW = (20, 14, 178, 108)                     # valves behind bars: x, y, w, h
MICS = [(38 + i * 47, 154) for i in range(4)]
STRIP = (222, 142, 184, 30)                     # loudspeaker terminals
TERMS = [STRIP[0] + 17 + i * 25 for i in range(7)]
PLATE = (222, 24, 112, 70)
SELECT = (372, 52)
FUSES = ((426, 44), (426, 86))
MAINS = (448, 160)
