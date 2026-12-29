# The recipe's menu card: a koa board with paper on it in a lashed bamboo frame. Its size follows the screen (upright phone, wide
# window), so this is a kit: scripts/menu_card.gd stretches the poles and the board and sets a lashing at each corner.
#   blender -b --factory-startup --python tools/build_menu_card.py
# One millimetre here is one unit of the card's own layout (drink_card.gd). Lies in x (across) and z (up), its face to -Y.
import bpy, math, os, sys
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S
from room_shapes import tube, gather

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()
R = 0.0135           # a pole
# a pole lies along x, a metre long and centred: stretched to length. Its joints are far apart, as on a thin cane
S.bamboo("pole", Vector((-0.5, 0, 0)), Vector((0.5, 0, 0)), R, node=0.24, segs=10)
gather("card_pole")
S.box("board", (-0.5, 0.0, -0.5), (0.5, 0.012, 0.5), "koa", tile=0.4)
gather("card_board")
# a lashing round two crossed poles, the upright one in front: three turns each way
LOOP = 12
for way in (1, -1):
    along = Vector((1, 0, way)).normalized()
    beside = Vector((-way, 0, 1)).normalized()
    for k in (-1, 0, 1):
        pts = []
        for i in range(LOOP):
            t = math.tau * i / LOOP
            c, s = math.cos(t), math.sin(t)
            pts.append(along * (R * 1.62 * c) + Vector((0, -R * 0.78 + s * R * (2.1 + 0.12 * way), 0)) + beside * k * 0.0062)
        tube("turn_%d_%d" % (way, k), "rope", pts, 0.0034, sides=5, u_rep=0.5, v_rep=3.0, closed=True)
gather("card_lash")
S.export(os.path.join(HERE, "menu_card.blend"), os.path.join(ROOT, "models", "menu_card.glb"), join=False, images=False)
print("TRIS", {o.name: sum(len(p.vertices) - 2 for c in o.children for p in c.data.polygons) for o in bpy.data.objects if o.name.startswith("card_")})
