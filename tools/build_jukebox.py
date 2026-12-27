# STAND-IN hologram jukebox: a round projector that crowns the bottle tower, so the hologram shows from every side.
# Foot at the origin; the empty `hologram` is where a hologram's feet go (0.8 m of clear height above it, 0.9 m wide).
#   blender -b --factory-startup --python tools/build_jukebox.py
import bpy, math, os, sys
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()
S.lathe("juke_body", [(0, 0), (0.56, 0), (0.56, 0.03), (0.5, 0.05), (0.5, 0.24), (0.44, 0.31), (0.3, 0.34), (0, 0.34)],
        "carved", segs=40, u_repeat=4, v_scale=1.5)
for z, r in ((0.045, 0.53), (0.245, 0.5)):
    S.torus("juke_trim_%d" % (z * 1000), r, 0.014, "brass", Matrix.Translation((0, 0, z)), segs_R=40, segs_r=6, u_repeat=12)
for k in range(4):  # an arched front to each bay: glowing tubes round a brass grille
    turn = Matrix.Rotation(math.tau * k / 4, 4, "Z")
    for j, w in enumerate((0.2, 0.155)):
        prev = None
        for i in range(13):  # the arch as short beads of tube along a half circle
            t = math.pi * i / 12
            p = turn @ Matrix.Translation((-w * math.cos(t), 0, 0.055 + (0.2 if j == 0 else 0.155) * math.sin(t))).translation
            ang = -w * math.cos(t)
            y = -math.sqrt(max(0.52 ** 2 - ang ** 2, 0))
            p = turn @ (Matrix.Translation((ang, y, 0)).translation + Matrix.Translation((0, 0, 0.055 + w * 0.95 * math.sin(t))).translation)
            if prev is not None:
                S.bamboo("juke_tube_%d_%d_%02d" % (k, j, i), prev, p, 0.014, material="neon", segs=6, node=9)
            prev = p
S.torus("juke_lens_rim", 0.27, 0.02, "brass", Matrix.Translation((0, 0, 0.345)), segs_R=32, segs_r=6, u_repeat=8)
S.lathe("juke_lens", [(0, 0.33), (0.255, 0.335), (0.2, 0.365), (0, 0.38)], "neon", segs=32)
# the stand-in beam: an open cone of light widening upward (drawn see-through)
S.lathe("juke_beam", [(0, 0.385), (0.2, 0.385), (0.42, 1.1), (0.0, 1.1)], "holo", segs=32)
S.empty("hologram", (0, 0, 0.4))
S.export(os.path.join(HERE, "jukebox.blend"), os.path.join(ROOT, "models", "jukebox.glb"), images=False)
