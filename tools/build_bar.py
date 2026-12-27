# The tiki bar: floor, woven walls, a bamboo-fronted bar with a koa top, back shelves on tapa cloth, a thatch roof on
# a bamboo beam held up by two carved tiki posts, and three glass-float lanterns.
#   blender -b --factory-startup --python tools/build_bar.py
# Saves tools/bar.blend and exports models/bar.glb. Blender: Z up, the bar's front faces -Y (Godot +Z, toward the
# camera). Metres. Empties row_<name> / row_<name>_end mark the rows drinks stand on (left and right ends, at the
# surface); lamp_<n> marks each lantern's middle (Godot puts a light there).
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
rnd = random.Random(3)
S.clear_scene()

# ---- room ----
S.box("floor", (-3.2, -9.0, -0.06), (3.2, 2.0, 0.0), "planks", tile=1.6)
S.box("wall_back", (-3.2, 1.9, 0.0), (3.2, 2.05, 5.0), "weave", tile=0.9)
S.box("wall_left", (-3.35, -1.4, 0.0), (-3.2, 2.05, 5.0), "weave", tile=0.9)
S.box("wall_right", (3.2, -1.4, 0.0), (3.35, 2.05, 5.0), "weave", tile=0.9)
for x in (-3.2, 3.2):  # bamboo trim up the front corners of the side walls
    S.bamboo("trim_%d" % (x > 0), (x, -1.4, 0.0), (x, -1.4, 4.9), 0.07, phase=rnd.random())

# ---- bar ----
S.box("bar_core", (-1.42, -0.3, 0.0), (1.42, 0.3, 0.98), "carved", tile=0.8)
S.box("bar_top", (-1.52, -0.47, 0.98), (1.52, 0.36, 1.06), "koa", tile=1.4, bevel=0.018)
x = -1.38
i = 0
while x <= 1.381:
    S.bamboo("bar_pole_%02d" % i, (x, -0.345, 0.01), (x, -0.345, 0.975), 0.045, phase=rnd.random())
    x += 0.092
    i += 1
for side in (-1, 1):
    y = -0.26
    k = 0
    while y <= 0.27:
        S.bamboo("bar_side_%d_%d" % (side > 0, k), (side * 1.466, y, 0.01), (side * 1.466, y, 0.975), 0.045,
                 phase=rnd.random())
        y += 0.092
        k += 1
S.bamboo("bar_rail_top", (-1.47, -0.4, 0.93), (1.47, -0.4, 0.93), 0.035, phase=0.3)
S.bamboo("foot_rail", (-1.4, -0.52, 0.2), (1.4, -0.52, 0.2), 0.03, phase=0.6)
for k, x in enumerate((-1.2, -0.4, 0.4, 1.2)):  # little posts holding the foot rail off the bar
    S.bamboo("foot_rail_leg_%d" % k, (x, -0.52, 0.0), (x, -0.52, 0.19), 0.022, phase=0.2)
    S.bamboo("foot_rail_arm_%d" % k, (x, -0.52, 0.2), (x, -0.37, 0.2), 0.018, phase=0.5)
for k, x in enumerate((-1.47, -0.49, 0.49, 1.47)):  # rope lashings round the top rail
    S.torus("lash_%d" % k, 0.043, 0.011, "rope", Matrix.Translation((x, -0.4, 0.93)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))

# ---- back shelves ----
S.box("back_cabinet", (-1.62, 1.32, 0.0), (1.62, 1.88, 0.98), "carved", tile=0.8)
S.box("back_counter", (-1.68, 1.26, 0.98), (1.68, 1.9, 1.03), "koa", tile=1.4, bevel=0.01)
S.box("tapa_panel", (-1.62, 1.82, 1.03), (1.62, 1.88, 2.68), "tapa", tile=0.8)
SHELF_TOPS = (1.4, 1.82, 2.24)
for k, z in enumerate(SHELF_TOPS):
    S.box("shelf_%d" % k, (-1.6, 1.42, z - 0.035), (1.6, 1.82, z), "koa", tile=1.4, bevel=0.006)
for k, x in enumerate((-1.62, -0.54, 0.54, 1.62)):
    S.bamboo("shelf_post_%d" % k, (x, 1.44, 1.03), (x, 1.44, 2.66), 0.035, phase=rnd.random())
S.bamboo("shelf_top_rail", (-1.66, 1.44, 2.66), (1.66, 1.44, 2.66), 0.035, phase=0.1)

# ---- tiki posts ----
def tiki(name, cx, cy):
    tall = 2.4
    prof = [(0.0, 0.0), (0.25, 0.0), (0.25, 0.08), (0.2, 0.16), (0.19, 0.6), (0.205, 0.65), (0.19, 0.7),
            (0.185, 1.38), (0.215, 1.48), (0.225, 1.6), (0.225, 2.2), (0.2, 2.3), (0.2, tall), (0.0, tall)]
    S.lathe(name + "_trunk", prof, "carved", segs=28, matrix=Matrix.Translation((cx, cy, 0)), v_scale=0.6)
    f = lambda x, z: (cx + x, cy, z)  # front of the head is at y = cy - 0.225
    fy = cy - 0.215
    S.ellipsoid(name + "_brow", (cx, fy + 0.01, 2.1), (0.2, 0.07, 0.05), "carved")
    for s in (-1, 1):
        S.torus(name + "_eye_%d" % (s > 0), 0.058, 0.02, "carved",
                Matrix.Translation((cx + s * 0.085, fy - 0.01, 1.98)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        S.ellipsoid(name + "_pupil_%d" % (s > 0), (cx + s * 0.085, fy + 0.005, 1.98), (0.042, 0.02, 0.042), "shadow")
    S.ellipsoid(name + "_nose", (cx, fy - 0.03, 1.86), (0.075, 0.055, 0.06), "carved")
    for s in (-1, 1):
        S.ellipsoid(name + "_nostril_%d" % (s > 0), (cx + s * 0.04, fy - 0.07, 1.835), (0.016, 0.012, 0.012), "shadow")
    mouth = Matrix.Translation((cx, fy - 0.005, 1.71)) @ Matrix.Diagonal((1.0, 1.0, 0.55, 1.0)) @ \
        Matrix.Rotation(math.pi / 2, 4, "X")
    S.torus(name + "_lips", 0.12, 0.028, "carved", mouth, segs_R=32)
    S.ellipsoid(name + "_mouth", (cx, fy + 0.01, 1.71), (0.11, 0.02, 0.055), "shadow")
    for k in range(5):  # teeth, top row and bottom row
        tx = cx - 0.072 + k * 0.036
        S.box(name + "_tooth_t%d" % k, (tx - 0.014, fy - 0.025, 1.718), (tx + 0.014, fy + 0.0, 1.752), "bone", tile=0.1)
        S.box(name + "_tooth_b%d" % k, (tx - 0.014, fy - 0.025, 1.668), (tx + 0.014, fy + 0.0, 1.702), "bone", tile=0.1)
    for s in (-1, 1):  # ears
        S.ellipsoid(name + "_ear_%d" % (s > 0), (cx + s * 0.225, cy, 1.9), (0.035, 0.06, 0.11), "carved")
    # arms carved round the belly, hands meeting at the front
    for s in (-1, 1):
        S.ellipsoid(name + "_arm_%d" % (s > 0), (cx + s * 0.15, cy - 0.11, 1.2), (0.06, 0.1, 0.17), "carved",
                    rot=Matrix.Rotation(s * 0.5, 3, "Y"))
        S.ellipsoid(name + "_hand_%d" % (s > 0), (cx + s * 0.07, cy - 0.185, 1.06), (0.065, 0.04, 0.05), "carved")
    for k, z in enumerate((0.42, 0.66)):  # carved bands
        S.torus(name + "_band_%d" % k, 0.195, 0.018, "carved", Matrix.Translation((cx, cy, z)))
    S.torus(name + "_lash", 0.205, 0.014, "rope", Matrix.Translation((cx, cy, 2.36)), u_repeat=8)


tiki("tiki_l", -1.8, -0.62)
tiki("tiki_r", 1.8, -0.62)

# ---- thatch roof ----
BEAM_Z = 2.45
S.bamboo("beam", (-2.35, -0.62, BEAM_Z), (2.35, -0.62, BEAM_Z), 0.065, phase=0.4)
front_y, back_y = -0.85, 1.92
z0, z1 = BEAM_Z + 0.06, 3.05
slope = math.atan2(z1 - z0, back_y - front_y)
L = math.hypot(z1 - z0, back_y - front_y)
roof_m = Matrix.Translation((0, front_y, z0)) @ Matrix.Rotation(slope, 4, "X")
S.box("thatch_roof", (-2.45, 0.0, 0.0), (2.45, L, 0.16), "thatch", tile=0.7, matrix=roof_m)
for k, x in enumerate((-1.6, -0.55, 0.55, 1.6)):  # rafters under the thatch
    a = Vector((x, -0.62, BEAM_Z + 0.03))
    b = roof_m @ Vector((x, L - 0.05, -0.03))
    S.bamboo("rafter_%d" % k, a, b, 0.035, phase=rnd.random())


def fringe(name, y0, y1, z_top, drop, seed):
    """A row of overlapping tapered blades of thatch hanging from the roof's front edge (each a convex prism)."""
    r = random.Random(seed)
    x = -2.45
    k = 0
    while x < 2.42:
        w = 0.07 + 0.05 * r.random()
        tip = z_top - drop * (0.55 + 0.5 * r.random())
        lean = (r.random() - 0.5) * 0.03
        poly = [(x, z_top), (x + w, z_top), (x + w * 0.62 + lean, tip), (x + w * 0.38 + lean, tip)]
        S.prism("%s_%03d" % (name, k), poly, y0, y1, "thatch", tile=0.35)
        x += w * 0.6
        k += 1


fringe("thatch_fringe_a", front_y - 0.01, front_y + 0.05, z0 + 0.12, 0.34, 1)
fringe("thatch_fringe_b", front_y + 0.07, front_y + 0.12, z0 + 0.12, 0.26, 2)

# ---- glass-float lanterns on ropes ----
lamps = []
for k, x in enumerate((-0.9, 0.0, 0.9)):
    c = Vector((x, -0.08, 1.98))
    S.ellipsoid("lamp_float_%d" % k, c, (0.11, 0.11, 0.115), "lamp_glow", segs=24, rings=12)
    # a rope net: three rings round it and four hoops over it
    for j, dz in enumerate((-0.065, 0.0, 0.065)):
        S.torus("lamp_net_%d_r%d" % (k, j), math.sqrt(0.114 ** 2 - dz ** 2), 0.006, "rope",
                Matrix.Translation(c + Vector((0, 0, dz))), segs_R=32, segs_r=6)
    for j in range(4):
        t = math.radians(22.5 + 45 * j)
        S.torus("lamp_net_%d_h%d" % (k, j), 0.118, 0.006, "rope",
                Matrix.Translation(c) @ Matrix.Rotation(t, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"),
                segs_R=32, segs_r=6)
    # the roof's underside straight above the lantern
    t =(-0.08 - front_y) / (back_y - front_y)
    roof_under = z0 + t * (z1 - z0)
    S.bamboo("lamp_rope_%d" % k, (x, -0.08, c.z + 0.11), (x, -0.08, roof_under + 0.02), 0.008, material="rope",
             node=0.08, segs=6)
    S.empty("lamp_%d" % k, c)

# ---- rows the drinks stand on ----
S.empty("row_bar", (-1.25, -0.06, 1.06))
S.empty("row_bar_end", (1.25, -0.06, 1.06))
for k, z in enumerate(SHELF_TOPS):
    S.empty("row_shelf%d" % (k + 1), (-1.42, 1.62, z))
    S.empty("row_shelf%d_end" % (k + 1), (1.42, 1.62, z))

S.export(os.path.join(HERE, "bar.blend"), os.path.join(ROOT, "models", "bar.glb"))
