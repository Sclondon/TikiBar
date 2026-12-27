# STAND-IN for an indoor palm: the pot alone, foot at the origin, front to -Y. The finished palm replaces
# models/palm.glb: up to about 3.6 m tall, leaves no farther than 0.7 m toward the bar (the camera passes there).
#   blender -b --factory-startup --python tools/build_palm_spot.py
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()
S.lathe("pot", [(0, 0), (0.2, 0), (0.24, 0.04), (0.31, 0.3), (0.3, 0.46), (0.33, 0.52), (0.33, 0.56), (0.28, 0.56),
                (0.27, 0.5), (0, 0.5)], "glaze", segs=28, u_repeat=3, v_scale=1.6)
S.lathe("soil", [(0, 0.49), (0.268, 0.49), (0.2, 0.53), (0, 0.54)], "coconut", segs=20, u_repeat=2, v_scale=3)
S.export(os.path.join(HERE, "palm.blend"), os.path.join(ROOT, "models", "palm.glb"), images=False)
