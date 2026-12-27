# The drinks' glasses: rocks, highball, coupe, hurricane, tiki mug, coconut. Each is an empty glass_<kind> at the
# middle of its foot, holding <kind>_glass (the vessel), <kind>_liquid (the drink: the game colours it) and, for the
# mug and coconut, their trim. A little over life size (about 1.5x), so they read on the shelves. Blender Z up.
#   blender -b --factory-startup --python tools/build_glasses.py
# Saves tools/glasses.blend and exports models/glasses.glb.
import bpy, math, os, sys
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()

# vessel profile (outside going up, then inside going down), liquid profile (inside the vessel's inside)
KINDS = {
    "rocks": (
        [(0, 0), (0.058, 0), (0.061, 0.01), (0.063, 0.12), (0.057, 0.12), (0.054, 0.02), (0, 0.02)],
        [(0, 0.021), (0.0525, 0.021), (0.0535, 0.085), (0, 0.085)], "glass"),
    "highball": (
        [(0, 0), (0.042, 0), (0.044, 0.012), (0.046, 0.22), (0.042, 0.22), (0.04, 0.018), (0, 0.018)],
        [(0, 0.019), (0.0385, 0.019), (0.0402, 0.18), (0, 0.18)], "glass"),
    "coupe": (
        [(0, 0), (0.045, 0), (0.045, 0.006), (0.008, 0.012), (0.006, 0.09), (0.012, 0.1), (0.05, 0.115),
         (0.072, 0.15), (0.075, 0.175), (0.071, 0.175), (0.068, 0.152), (0.047, 0.12), (0.01, 0.105), (0, 0.104)],
        [(0, 0.106), (0.009, 0.107), (0.045, 0.122), (0.065, 0.15), (0, 0.15)], "glass"),
    "hurricane": (
        [(0, 0), (0.04, 0), (0.04, 0.008), (0.008, 0.02), (0.008, 0.05), (0.03, 0.07), (0.05, 0.11), (0.052, 0.15),
         (0.04, 0.2), (0.046, 0.25), (0.055, 0.28), (0.051, 0.28), (0.042, 0.25), (0.036, 0.2), (0.048, 0.15),
         (0.046, 0.11), (0.027, 0.073), (0, 0.06)],
        [(0, 0.062), (0.024, 0.075), (0.043, 0.11), (0.045, 0.15), (0.033, 0.2), (0.0365, 0.23), (0, 0.23)], "glass"),
    "tiki_mug": (
        [(0, 0), (0.055, 0), (0.06, 0.02), (0.066, 0.1), (0.06, 0.18), (0.062, 0.2), (0.055, 0.2), (0.052, 0.18),
         (0.052, 0.03), (0, 0.03)],
        [(0, 0.031), (0.049, 0.031), (0.049, 0.182), (0, 0.182)], "glaze"),
    "coconut": (
        [(0, 0), (0.04, 0.004), (0.07, 0.03), (0.085, 0.07), (0.085, 0.1), (0.078, 0.1), (0.077, 0.07),
         (0.064, 0.035), (0, 0.012)],
        [(0, 0.013), (0.062, 0.037), (0.0755, 0.07), (0.076, 0.09), (0, 0.09)], "coconut"),
}

x = 0.0
for kind, (vessel, liquid, material) in KINDS.items():
    root = S.empty("glass_" + kind, (0, 0, 0))
    v = S.lathe(kind + "_glass", vessel, material, segs=36, v_scale=3.0 if material != "glass" else 1.0,
                u_repeat=2.0 if material != "glass" else 1.0, parent=root)
    l = S.lathe(kind + "_liquid", liquid, "liquid", segs=36, parent=root)
    if kind == "tiki_mug":  # a little carved face on the front (-Y)
        S.ellipsoid("tiki_mug_brow", (0, -0.06, 0.152), (0.05, 0.016, 0.013), "glaze", parent=root, tile=0.05)
        for s in (-1, 1):
            S.ellipsoid("tiki_mug_eye_%d" % (s > 0), (s * 0.022, -0.062, 0.128), (0.013, 0.008, 0.011), "shadow",
                        parent=root)
        S.ellipsoid("tiki_mug_nose", (0, -0.068, 0.103), (0.017, 0.014, 0.02), "glaze", parent=root, tile=0.05)
        S.ellipsoid("tiki_mug_mouth", (0, -0.064, 0.066), (0.033, 0.008, 0.013), "shadow", parent=root)
        for k in range(4):
            tx = -0.018 + k * 0.012
            S.box("tiki_mug_tooth_%d" % k, (tx - 0.0045, -0.0725, 0.066), (tx + 0.0045, -0.066, 0.077), "bone",
                  tile=0.05, parent=root)
    if kind == "coconut":
        S.torus("coconut_rim", 0.0815, 0.0045, "flesh", Matrix.Translation((0, 0, 0.1)), segs_R=36, segs_r=8,
                parent=root)
    root.location.x = x  # spread out in the .blend to look at; the game reads each one at its own origin
    x += 0.25

S.export(os.path.join(HERE, "glasses.blend"), os.path.join(ROOT, "models", "glasses.glb"), join=False)
