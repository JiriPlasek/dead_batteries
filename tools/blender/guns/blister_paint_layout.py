"""Where things are in the blister card's atlas; shared by the painter (which has Pillow) and Blender (which has not)."""
SIZE = 1024
CW, CH = 110.0, 150.0                       # card in "millimetres"
FRONT, BACK = (0, 0, 704, 960), (704, 0, 320, 436)
BOARD, STICK = (712, 452, 80, 80), (704, 548, 320, 200)      # grey edge of the board; label on the bubble
