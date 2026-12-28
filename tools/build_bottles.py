# Every kind of bottle for the back shelves (bottle_kinds.py), life size, foot at the origin, label facing -Y.
#   blender -b --factory-startup --python tools/build_bottles.py       (after bake_bottles.py)
# Saves tools/bottles.blend (the light bottles, and the fine ones they are painted from, to edit or render) and exports
# models/bottles.glb: one object bottle_<kind> each, all on one material and one picture (textures/bottles.png), so the game
# can melt a whole shelf-full into a single draw.
import bpy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tiki_shapes as S
import bottle_shapes as B
from bottle_kinds import KINDS, COLS, ROWS
from bottle_uv import round_to_u

ROOT = os.path.dirname(HERE)
S.clear_scene()
total = 0
for n, kd in enumerate(KINDS):
    c, row = n % COLS, n // COLS

    def uv(s, t, c=c, row=row):
        return ((c + 0.012 + 0.976 * float(round_to_u(s))) / COLS, 1 - (row + 1 - (0.006 + 0.988 * t)) / ROWS)
    o = B.light(kd, "bottle_" + kd["name"], segs=12, uv=uv)
    o.location = ((n % 10) * 0.16, (n // 10) * 0.3, 0)  # spread out to look at; the game reads each at its own origin
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    total += tris
    print("BOTTLE %-18s %d" % (kd["name"], tris))
S.export(os.path.join(HERE, "bottles.blend"), os.path.join(ROOT, "models", "bottles.glb"), join=False, images=False)
print("KINDS", len(KINDS), "TRIS", total)
