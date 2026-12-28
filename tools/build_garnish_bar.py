# The fresh things on the bar's working side: what lies in the garnish tray (the tray itself is barware's) and on the cutting
# board, and on the back bar under the bottle shelves fruit, syrups, juices and dashers. The same models as on the drinks.
#   blender -b --factory-startup --python tools/build_garnish_bar.py        (after bake_bottles.py)
# Saves tools/garnish_bar.blend, exports models/garnish_bar.glb (joined: one mesh for closed things, one for leaves).
# Nothing stands farther out than r 2.55 on the bar top: the drinks start there.
import bpy, math, os, random, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tiki_shapes as S
import food_shapes as F
import bottle_shapes as B
from bottle_kinds import BY_NAME
from bottle_uv import round_to_u
from room_shapes import at, BAR_Z, WORK_Z, BACKBAR_Z

ROOT = os.path.dirname(HERE)
S.clear_scene()
T, R, D = Matrix.Translation, Matrix.Rotation, math.radians
rnd = random.Random(7)
BIG = 1.22            # a little over life size, as the drinks are, so they read from the stools


def on(deg, r, z, dx=0.0, dy=0.0, turn=0.0):
    """A frame standing at that angle round the bar: X to the right as you face the bar, -Y outward."""
    a = D(deg)
    return T(at(a, r, z)) @ R(a, 4, "Z") @ T((dx, dy, 0)) @ R(turn, 4, "Z")


def size(k=BIG):
    return Matrix.Scale(k, 4)


def bottle(name, m, k=1.12):
    kd = BY_NAME[name]
    o = B.light(kd, "work_" + name, segs=10, uv=lambda s, t: F.cuv("bottle_" + name, float(round_to_u(s)), t), mat="food")
    o.data.transform(m @ Matrix.Scale(k, 4))
    return o


# ---- the garnish tray: four boxes, left to right (its floor is 12 mm up; each box 117 wide, 135 deep)
TRAY, TOP_R, Z = -48, 2.46, BAR_Z + 0.013
for i in range(8):        # lime wheels leaning in two rows, a few of lemon and orange among them
    row = i % 2
    kind = ("lime", "lime", "lime", "lemon", "lime", "lime", "orange", "lime")[i]
    r = {"lime": 0.0255, "lemon": 0.027, "orange": 0.031}[kind]
    m = on(TRAY, TOP_R, Z, -0.187 + (row - 0.5) * 0.050, 0.050 - 0.027 * (i // 2) + rnd.uniform(-0.002, 0.002)) @ T((0, 0, r * BIG * 0.80)) @ R(-0.95 + rnd.uniform(-0.05, 0.05), 4, "X") @ R(rnd.uniform(-0.12, 0.12), 4, "Y")
    F.wheel("wheel", kind, r, 0.006, 0, 0.6, matrix=m @ size())
for i in range(5):        # pineapple wedges
    m = on(TRAY, TOP_R, Z, -0.062 + (0.020 if i % 2 else -0.018), 0.045 - 0.022 * i) @ T((0, 0, 0.012)) @ R(-0.85, 4, "X") @ R(rnd.uniform(-0.25, 0.25), 4, "Y")
    F.pineapple_wedge("pine", 0.7, m @ size(1.1), slit=False)
for i in range(13):       # cherries, some still on their stalks
    a, q = i * 2.4, 0.013 * math.sqrt(i if i < 9 else (i - 9) * 1.6)
    m = on(TRAY, TOP_R, Z + (0.018 if i > 8 else 0.0), 0.062 + q * math.cos(a), q * math.sin(a) * 1.25, rnd.random() * 6)
    F.cherry("cherry", 0.62, m @ size(1.25), stem=i in (2, 5, 9, 11))
for i in range(3):        # mint, standing in its box
    m = on(TRAY, TOP_R, Z + 0.020, 0.187 + (i - 1) * 0.030, (0.018, -0.022, 0.010)[i], rnd.random() * 6) @ R(rnd.uniform(-0.25, 0.25), 4, "X")
    F.mint_sprig("mint", 0.5, m @ size(1.35), seed=4 + i)

# ---- the cutting board on the worktop: what was just cut
BOARD, BR, BZ = -30, 2.21, WORK_Z + 0.0245
for dx, dy, kind, k in ((-0.150, -0.055, "lime", 1.0), (-0.085, -0.030, "lime", 1.0), (-0.140, 0.040, "lemon", 1.0), (-0.040, 0.062, "orange", 0.9)):
    r, long = F.FRUIT[kind]
    F.half_fruit("half", kind, 0.7, on(BOARD, BR, BZ, dx, dy, rnd.random() * 6) @ T((0, 0, r * long * k * BIG * 0.86)) @ size(k * BIG) @ R(0.22, 4, "X"))
for dx, dy, z, turn in ((0.105, -0.078, 0, 0.4), (0.140, -0.052, 0.004, 1.2), (0.168, -0.082, 0, 2.2)):   # slices
    F.wheel("wheel", "lime", 0.0255, 0.0055, 0, 0.6, matrix=on(BOARD, BR, BZ + 0.0035 + z, dx, dy, turn) @ size() @ R(-math.pi / 2 + z * 20, 4, "X"))

# ---- the back bar under the shelves: four bays between the posts, the fruit in front and opposite, the bottles beside
CZ = BACKBAR_Z


def fruit_bay(mid, full=True):
    F.bowl("bowl", 0.125, 0.068, 0.7, on(mid - 13, 0.835, CZ))
    pile = (("orange", -0.050, 0.030, 0.055, 1.0), ("lemon", 0.045, 0.040, 0.052, 1.05), ("lime", 0.055, -0.030, 0.050, 1.1), ("orange", -0.015, -0.052, 0.058, 1.0), ("lime", -0.075, -0.018, 0.056, 1.1),
            ("lemon", -0.012, 0.002, 0.100, 1.05), ("lime", 0.030, -0.008, 0.102, 1.1))
    for kind, x, y, z, k in pile:
        F.whole("fruit", kind, 0.56, on(mid - 13, 0.835, CZ, x, y) @ T((0, 0, z)) @ R(rnd.random() * 6, 4, "Z") @ R(1.2 + rnd.uniform(-0.3, 0.3), 4, "X") @ size(k))
    if not full:      # round the back: only what shows between the posts
        return
    F.pineapple("pineapple", 0.72, on(mid - 31, 0.83, CZ, turn=0.5) @ size(1.05), tall=0.145)
    r = F.FRUIT["coconut"][0]
    F.half_fruit("coconut", "coconut", 0.7, on(mid + 7, 0.90, CZ) @ T((0, 0, r * 0.80)) @ R(0.95, 4, "X"))
    F.half_fruit("coconut", "coconut", 0.7, on(mid + 15, 0.84, CZ) @ T((0, 0, r * 0.98)) @ R(0.12, 4, "X"))
    for i, name in enumerate(("syrup_simple", "syrup_grenadine", "syrup_orgeat")):
        bottle(name, on(mid + 23.5 + i * 6.8, 0.85 if i % 2 else 0.88, CZ, turn=rnd.uniform(-0.2, 0.2)))


def bottle_bay(mid, full=True):
    for i, name in enumerate(("juice_orange", "juice_pineapple", "juice_cranberry", "juice_lime")):
        bottle(name, on(mid - 31 + i * 8.4, 0.85 if i % 2 else 0.88, CZ, turn=rnd.uniform(-0.2, 0.2)))
    for i, name in enumerate(("bitters", "bitters_orange", "syrup_demerara") if full else ("syrup_simple",)):
        bottle(name, on(mid + 4.5 + i * 6.0, 0.90, CZ, turn=rnd.uniform(-0.2, 0.2)))
    if full:
        F.pineapple("pineapple", 0.72, on(mid + 30, 0.83, CZ, turn=1.7) @ size(1.05), tall=0.145)


fruit_bay(0)
fruit_bay(180, False)
bottle_bay(90)
bottle_bay(-90, False)
kinds = {}
for o in bpy.data.objects:
    if o.type == "MESH":
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        key = o.name.split(".")[0]
        kinds[key] = kinds.get(key, 0) + n
print("PARTS", kinds)
S.export(os.path.join(HERE, "garnish_bar.blend"), os.path.join(ROOT, "models", "garnish_bar.glb"), images=False)
print("TRIS", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH"})
