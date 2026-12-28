# The bar's canopy: shaggy thatch in tiers of separate blades over a thin dark skin, bamboo ribs and rope bands outside,
# rafters inside, four slim posts from the back bar.
#   blender -b --factory-startup --python tools/build_canopy.py
# Saves tools/canopy.blend, exports models/canopy.glb. Built round the room's middle; sizes in room_shapes.py.
import math, os, random, sys
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S
from room_shapes import *

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()
rnd = random.Random(8)
slope = (TOP_CZ - EDGE_Z) / (EDGE_R - TOP_R)
down = Vector((1, 0, -slope)).normalized()  # (out, -, up) going down the roof
nrm = Vector((slope, 0, 1)).normalized()


def lay(b, a, r, lift, length, hang, w, last=False):
    """One blade: it lies down the slope from radius r, then bends over and hangs."""
    twist = rnd.uniform(-0.07, 0.07)
    out0, z0 = r, canopy_z(r) + lift
    L1 = length * 0.55
    p = [(out0, z0), (out0 + down.x * L1 * 0.6, z0 + down.z * L1 * 0.6 + 0.012), (out0 + down.x * L1, z0 + down.z * L1)]
    p.append((p[-1][0] + (hang * 0.36 if last else 0.13), p[-1][1] - (hang * rnd.uniform(0.75, 1.0) if last else 0.06 + hang * 0.5)))
    pts = [at(a + twist * i / 3 / max(o, 0.5) * 1.4, o, z) for i, (o, z) in enumerate(p)]
    across = Vector((math.cos(a), math.sin(a), rnd.uniform(-0.35, 0.35))).normalized()
    b.add(pts, [w * 0.8, w, w * 0.75, 0], across, rnd.randrange(10), 0.25, 1.0)


b = Blades()
tiers = [(0.06, 0.62, 0.05), (0.42, 0.62, 0.042), (0.8, 0.64, 0.036), (1.2, 0.66, 0.03), (1.6, 0.66, 0.024), (2.0, 0.6, 0.016)]
for k, (r, length, lift) in enumerate(tiers):
    foot = r + length * 0.55
    last = k == len(tiers) - 1
    for row in range(2):
        n = round(foot * TAU / 0.047)
        for i in range(n):
            a = TAU * (i + rnd.random() * 0.9) / n
            hang = rnd.uniform(0.3, 0.58) if last else rnd.uniform(0.05, 0.1)
            if last and rnd.random() < 0.18:
                hang *= 0.45  # gaps in the fringe
            lay(b, a, r + rnd.uniform(-0.08, 0.08) - 0.1 * row, lift + 0.012 * row, length * rnd.uniform(0.85, 1.12), hang,
                rnd.uniform(0.045, 0.085), last)
b.make("thatch_blades")
# the dark skin under the blades
sweep("thatch_skin", "thatch", [(0.05, canopy_z(0.05) - 0.02), (EDGE_R - 0.12, canopy_z(EDGE_R - 0.12) - 0.02),
                                (EDGE_R - 0.12, canopy_z(EDGE_R - 0.12)), (0.05, canopy_z(0.05))], seg=TAU / 32, tile=0.8)
# outside: ribs of bamboo and two rope bands
for k in range(8):
    a = TAU * (k + 0.5) / 8
    pts = [at(a, r, canopy_z(r) + 0.1) for r in (0.1, 0.9, 1.7, 2.35)]
    tube("rib_%d" % k, "bamboo", pts, 0.03, sides=6, v_rep=7)
for r, up in ((0.78, 0.115), (1.62, 0.1)):
    n = 64
    tube("rope_band_%d" % (r * 100), "rope", [at(TAU * i / n, r, canopy_z(r) + up + 0.012 * math.sin(i * 2.1)) for i in range(n)], 0.024,
         sides=5, v_rep=TAU * r * 5, closed=True)
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        S.torus("rib_lash_%d_%d" % (r * 100, k), 0.045, 0.014, "rope",
                Matrix.Translation(at(a, r, canopy_z(r) + 0.1)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"),
                segs_R=8, segs_r=4)
S.lathe("crown", [(0, TOP_CZ - 0.02), (0.13, TOP_CZ - 0.02), (0.1, TOP_CZ + 0.13), (0.14, TOP_CZ + 0.2), (0, TOP_CZ + 0.22)], "rope", segs=12, u_repeat=4,
        v_scale=6)
# inside: beam, rafters, posts and arms
BEAM_R, BEAM_Z = EDGE_R - 0.3, canopy_z(EDGE_R - 0.3) - 0.09
hoop("beam", "bamboo", BEAM_R, 0.045, BEAM_Z, segs=48, repeat=24)
hoop("purlin", "bamboo", 1.25, 0.03, canopy_z(1.25) - 0.075, segs=32, repeat=14)
for k in range(16):
    a = TAU * k / 16
    S.bamboo("rafter_%02d" % k, at(a, EDGE_R - 0.12, canopy_z(EDGE_R - 0.12) - 0.05), at(a, 0.12, canopy_z(0.12) - 0.06), 0.028,
             segs=5, node=0.6, phase=rnd.random())
PR = SHELF_R + 0.035
for k in range(4):
    a = TAU * (k + 0.5) / 4
    S.bamboo("post_%d" % k, at(a, PR, BACKBAR_Z), at(a, PR, canopy_z(PR) - 0.04), 0.034, segs=8)
    for s in (-1, 1):
        S.bamboo("arm_%d_%d" % (k, s > 0), at(a, PR, 3.45), at(a + s * 0.28, BEAM_R, BEAM_Z), 0.028, segs=6)
    S.torus("post_lash_%d" % k, 0.05, 0.02, "rope", Matrix.Translation(at(a, PR, 3.46)), segs_R=10, segs_r=5)
S.export(os.path.join(HERE, "canopy.blend"), os.path.join(ROOT, "models", "canopy.glb"), images=False)
