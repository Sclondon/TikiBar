# STAND-IN totem for the round bar: the first bar's carved post, by itself, foot at the origin, face to -Y (outward),
# 2.04 m tall. The finished totem replaces models/totem.glb (keep the foot, the way it faces and the height).
#   blender -b --factory-startup --python tools/build_totem.py
import bpy, math, os, sys
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()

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


tiki("tiki", 0.0, 0.0)
for o in bpy.data.objects:  # small enough to leave the bottles and the portholes in sight
    o.data.transform(Matrix.Scale(0.85, 4))
S.export(os.path.join(HERE, "totem.blend"), os.path.join(ROOT, "models", "totem.glb"), images=False)
