# How far round a bottle sits where across its cell: shared by the picture (bake_bottles.py) and the models (build_bottles.py).
# The front 160 degrees, all that shows on a shelf, get three quarters of the cell.
import numpy as np

FRONT, ROOM = 80 / 360, 0.375     # share of the way round from the front, and its share of the cell


def round_to_u(s):
    """s: share round, -0.5..0.5, 0 the front -> 0..1 across the cell."""
    a = np.abs(s)
    return 0.5 + np.sign(s) * np.where(a < FRONT, a / FRONT * ROOM, ROOM + (a - FRONT) / (0.5 - FRONT) * (0.5 - ROOM))


def u_to_round(u):
    a = np.abs(u - 0.5)
    return np.sign(u - 0.5) * np.where(a < ROOM, a / ROOM * FRONT, FRONT + (a - ROOM) / (0.5 - ROOM) * (0.5 - FRONT))
