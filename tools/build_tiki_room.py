# The room: floor, walls and portholes, the roof, the working bar island (ring counter with a lift-up flap, walkway,
# back bar with the bottle shelves) and the canopy. Sizes are in room_shapes.py, "the plan".
#   blender -b --factory-startup --python tools/build_tiki_room.py
# Saves tools/tiki_room.blend, exports models/tiki_room.glb (joined, one mesh a material, no pictures inside).
# Empties the game reads: drink_00..55, bottles_0..2 (x = the radius bottles stand at), place_jukebox, porthole_0..7,
# place_booth_0..7 (at the middle of the room, turned to its porthole), place_totem_0..7 (at the wall between booths,
# facing the bar: room for 3.6 m tall, 0.9 m wide, 0.4 m in front and 0.3 m behind the mark), place_palm_0..7,
# place_side_0..7 (the totem's other side), place_stool_0..11, lamp_0..3.
import math, os, random, sys, bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S
from room_shapes import *

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
rnd = random.Random(3)
S.clear_scene()

# ---- floor: boards laid in rings ----
bm = bmesh.new()
uv = bm.loops.layers.uv.verify()
W = 1.0
rings = [0.0] + [W * k for k in range(1, 10)] + [ROOM_R + 0.1]
for k in range(len(rings) - 1):
    r0, r1 = rings[k], rings[k + 1]
    rep = max(1, round(r1 * TAU / 1.6))
    for i in range(72):
        c = [(i, r0), (i, r1), (i + 1, r1), (i + 1, r0)]
        if r0 == 0:
            c = [(i + 0.5, 0.0), (i, r1), (i + 1, r1)]
        f = bm.faces.new([bm.verts.new(at(TAU * u / 72, r, 0)) for u, r in c])
        for l, (u, r) in zip(f.loops, c):
            l[uv].uv = (u / 72 * rep + k * 0.37, r / W)
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
S._new_obj("floor", bm, "planks", smooth=False)

# ---- walls ----
step = TAU / HOLES
WAIN, FRIEZE = 1.15, 4.15
bamboo_sheet("wall_wainscot", 0.0, WAIN)
bamboo_sheet("wall_frieze", FRIEZE, WALL_H)
for z, r in ((WAIN, 0.06), (FRIEZE, 0.06), (WALL_H - 0.05, 0.1), (0.06, 0.05)):
    hoop("wall_rail_%d" % (z * 100), "bamboo", ROOM_R - 0.05, r, z, segs=96, repeat=50)
for k in range(HOLES):
    mid = math.pi + step * (k + 0.5)
    a0, a1 = mid - step / 2, mid + step / 2
    wall_sheet("wall_%d" % k, "planks", 1.1, WAIN, FRIEZE, a0, a1, hole=(HOLE_Z, HOLE_R), upright=True)
    m = Matrix.Translation(at(mid, ROOM_R, HOLE_Z)) @ Matrix.Rotation(mid, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    R = HOLE_R
    o = sweep("porthole_rim_%d" % k, "brass", [(R - 0.1, -0.16), (R - 0.1, 0.62), (R + 0.03, 0.62), (R + 0.03, 0.08),
              (R + 0.24, 0.08), (R + 0.24, -0.12), (R + 0.2, -0.17), (R + 0.07, -0.17), (R + 0.03, -0.24),
              (R - 0.04, -0.24)], seg=TAU / 40, tile=0.5)
    # the sweep turns about Z with -Y first: lay it against the wall, its back out through it
    o.data.transform(m)
    for j in range(16):
        t = TAU * (j + 0.5) / 16
        c = at(mid, ROOM_R - 0.165, HOLE_Z) + Matrix.Rotation(mid, 3, "Z") @ Vector(
            ((R + 0.135) * math.cos(t), 0, (R + 0.135) * math.sin(t)))
        S.ellipsoid("porthole_bolt_%d_%02d" % (k, j), c, (0.04, 0.04, 0.04), "brass", segs=8, rings=5)
    mark("porthole_%d" % k, mid, ROOM_R, HOLE_Z, inward=True)
    e = S.empty("place_booth_%d" % k, (0, 0, 0))
    e.rotation_euler = (0, 0, mid)
    # between two booths: a heavy post, the totem in front of it, a palm one side and room for something the other
    S.lathe("wall_post_%d" % k, [(0, 0), (0.17, 0), (0.17, WALL_H), (0, WALL_H)], "carved", segs=12, u_repeat=2,
            matrix=Matrix.Translation(at(a0, ROOM_R - 0.08, 0)))
    mark("place_totem_%d" % k, a0, 8.62, 0.0, inward=True)
    s = 1 if k % 2 else -1
    mark("place_palm_%d" % k, a0 + s * 0.128, 8.5, 0.0, inward=True)
    mark("place_side_%d" % k, a0 - s * 0.128, 8.55, 0.0, inward=True)

# ---- roof: matting between heavy beams ----
bm = bmesh.new()
uv = bm.loops.layers.uv.verify()
N, M = 48, 5
rows = [[bm.verts.new(at(TAU * i / N, ROOM_R + 0.1 + (0.05 - ROOM_R - 0.1) * k / M, WALL_H + (APEX - WALL_H) * k / M))
         for i in range(N)] for k in range(M + 1)]
for k in range(M):
    for i in range(N):
        j = (i + 1) % N
        f = bm.faces.new((rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i]))
        for l, (uu, kk) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))):
            l[uv].uv = (uu / N * 36, kk * 1.7)
        f.normal_update()
        if f.normal.z > 0:
            f.normal_flip()
S._new_obj("roof_matting", bm, "weave", smooth=True)


def roof_z(r):
    return WALL_H + (APEX - WALL_H) * (ROOM_R + 0.1 - r) / (ROOM_R + 0.05)


for k in range(8):
    a = step * k
    S.bamboo("roof_beam_%d" % k, at(a, ROOM_R - 0.05, roof_z(ROOM_R) - 0.1), at(a, 0.15, roof_z(0.15) - 0.12), 0.12, segs=8,
             material="carved", node=20)
for r in (3.6, 5.6, 7.6):
    hoop("roof_purlin_%d" % (r * 10), "bamboo", r, 0.05, roof_z(r) - 0.05, segs=64, repeat=40)

# ---- the counter ring, with a lift-up flap at the back ----
G0, G1 = math.pi + FLAP / 2, math.pi - FLAP / 2 + TAU  # the ring runs from one side of the flap round to the other
b = 0.018
TOP = [(BAR_IN + b, BAR_Z - 0.07), (BAR_OUT - b, BAR_Z - 0.07), (BAR_OUT, BAR_Z - 0.07 + b), (BAR_OUT, BAR_Z - b),
       (BAR_OUT - b, BAR_Z), (BAR_IN + b, BAR_Z), (BAR_IN, BAR_Z - b), (BAR_IN, BAR_Z - 0.07 + b)]
sweep("bar_top", "koa", TOP, G0, G1, seg=0.075, tile=1.3)
sweep("bar_flap", "koa", TOP, G1 - TAU + 0.004, G0 - 0.004, seg=0.075, tile=1.3)
block("bar_front_core", "carved", 2.66, 2.76, 0.0, BAR_Z - 0.07, G0, G1, tile=0.8)
block("flap_door", "carved", 2.68, 2.74, 0.12, 0.92, G1 - TAU + 0.01, G0 - 0.01, tile=0.5)
for a in (G0, G1):
    S.bamboo("flap_post_%d" % (a > 4), at(a, 2.72, 0), at(a, 2.72, BAR_Z - 0.07), 0.07, segs=10)
# hinges on the flap's one side
for r in (2.5, 2.83):
    c = at(G1, r, BAR_Z + 0.004)
    S.box("flap_hinge_%d" % (r * 100), (-0.05, -0.03, -0.004), (0.05, 0.03, 0.006), "brass", tile=0.2,
          matrix=Matrix.Translation(c) @ Matrix.Rotation(G1, 4, "Z"))
n = 150
for i in range(n):
    a = G0 + 0.03 + (G1 - G0 - 0.06) * i / (n - 1)
    S.bamboo("bar_pole_%03d" % i, at(a, 2.8, 0.01), at(a, 2.8, BAR_Z - 0.075), 0.056, segs=6, phase=rnd.random())
sweep("bar_rail", "bamboo", [(2.88 + 0.035 * math.cos(t * TAU / 6), 0.97 + 0.035 * math.sin(t * TAU / 6)) for t in range(6)],
      G0, G1, seg=0.1, tile=0.35)
sweep("foot_rail", "brass", [(3.08 + 0.03 * math.cos(t * TAU / 6), 0.22 + 0.03 * math.sin(t * TAU / 6)) for t in range(6)],
      G0 + 0.06, G1 - 0.06, seg=0.1, tile=0.35)
for k in range(18):
    a = G0 + 0.1 + (G1 - G0 - 0.2) * k / 17
    S.bamboo("foot_arm_%02d" % k, at(a, 2.8, 0.22), at(a, 3.08, 0.22), 0.018, material="brass", segs=6)
# the working side: a steel worktop, set lower, over cupboards; fittings come from build_barware
block("worktop", "steel", WORK_R, 2.67, WORK_Z - 0.04, WORK_Z, G0 + 0.03, G1 - 0.03, tile=0.8)
block("underbar", "carved", WORK_R + 0.05, 2.62, 0.1, WORK_Z - 0.04, G0 + 0.03, G1 - 0.03, tile=0.8)
block("underbar_kick", "shadow", WORK_R + 0.12, 2.6, 0.0, 0.1, G0 + 0.03, G1 - 0.03)
block("floor_mat", "shadow", 1.25, 1.95, 0.0, 0.015, tile=1)
for i in range(DRINKS):
    mark("drink_%02d" % i, drink_angle(i), DRINK_R, BAR_Z)
for k in range(12):
    a = TAU * (k + 0.5) / 12
    mark("place_stool_%d" % k, a, STOOL_R, 0.0)

# ---- the back bar: cupboards and a counter, then the bottle shelves over a glowing back ----
S.lathe("backbar_kick", [(0, 0), (BACKBAR_R - 0.1, 0), (BACKBAR_R - 0.1, 0.1), (0, 0.1)], "shadow", segs=48)
crisp(S.lathe("backbar_body", [(0, 0.1), (BACKBAR_R - 0.05, 0.1), (BACKBAR_R - 0.05, BACKBAR_Z - 0.05), (0, BACKBAR_Z - 0.05)],
              "carved", segs=48, u_repeat=8, v_scale=1.2))
crisp(S.lathe("backbar_top", [(0, BACKBAR_Z - 0.05), (BACKBAR_R, BACKBAR_Z - 0.05), (BACKBAR_R, BACKBAR_Z - 0.01),
                              (BACKBAR_R - 0.01, BACKBAR_Z), (0, BACKBAR_Z)], "koa", segs=64, u_repeat=5, v_scale=0.8))
for k in range(12):  # cupboard doors
    a = TAU * (k + 0.5) / 12
    block("backbar_door_%02d" % k, "koa", BACKBAR_R - 0.06, BACKBAR_R - 0.03, 0.16, 0.82, a - 0.235, a + 0.235, tile=0.7)
    S.ellipsoid("backbar_knob_%02d" % k, at(a + (0.19 if k % 2 else -0.19), BACKBAR_R - 0.02, 0.55), (0.02, 0.02, 0.02),
                "brass", segs=8, rings=5)
crisp(S.lathe("tower_glow", [(0, BACKBAR_Z - 0.01), (0.5, BACKBAR_Z - 0.01), (0.5, LID - 0.02), (0, LID - 0.02)], "glow_panel", segs=48, u_repeat=8,
              v_scale=1 / 0.42))
for k, z in enumerate(SHELVES + (LID,)):
    e = 0.045 if k < 3 else 0.07
    crisp(S.lathe("shelf_%d" % k, [(0, z - e), (SHELF_R - 0.01, z - e), (SHELF_R, z - e + 0.01), (SHELF_R, z - 0.01),
                                   (SHELF_R - 0.01, z), (0, z)], "koa", segs=64, u_repeat=4, v_scale=0.8))
    hoop("shelf_trim_%d" % k, "bamboo", SHELF_R + 0.004, 0.02, z - e / 2, segs=64, repeat=12)
for k, z in enumerate(SHELVES):
    S.empty("bottles_%d" % k, (0.66, 0, z))
S.empty("place_jukebox", (0, 0, LID))

# ---- the canopy, on four slim posts at the shelves' rim ----
BEAM_R, BEAM_Z = EDGE_R - 0.25, EDGE_Z + 0.06


def canopy_z(r):
    return EDGE_Z + (TOP_CZ - EDGE_Z) * (EDGE_R - r) / (EDGE_R - TOP_R)


hoop("canopy_beam", "bamboo", BEAM_R, 0.05, BEAM_Z, segs=64, repeat=26)
for k in range(16):
    a = TAU * k / 16
    S.bamboo("canopy_rafter_%02d" % k, at(a, EDGE_R - 0.05, canopy_z(EDGE_R - 0.05) - 0.02),
             at(a, 0.12, canopy_z(0.12) - 0.06), 0.032, segs=6, phase=rnd.random())
for k in range(4):
    a = TAU * (k + 0.5) / 4
    S.bamboo("canopy_post_%d" % k, at(a, SHELF_R + 0.035, BACKBAR_Z), at(a, SHELF_R + 0.035, canopy_z(SHELF_R) - 0.02), 0.035,
             segs=8)
    for s in (-1, 1):
        S.bamboo("canopy_arm_%d_%d" % (k, s > 0), at(a, SHELF_R + 0.035, 3.25), at(a + s * 0.25, BEAM_R, BEAM_Z), 0.032, segs=6)
# SIMPLE SHAPE for now: three plain skirts; the shaggy thatch follows
for k, (r0, r1, up) in enumerate([(0.05, 1.3, 0.12), (0.95, 2.1, 0.06), (1.75, EDGE_R, 0.0)]):
    z0, z1 = canopy_z(r0) + up, canopy_z(r1) + up
    sweep("thatch_skirt_%d" % k, "thatch", [(r0, z0), (r1, z1), (r1 + 0.05, z1 - 0.22), (r1 + 0.09, z1 - 0.2), (r1 + 0.06, z1 + 0.1),
                                          (r0, z0 + 0.1)], seg=TAU / 48, tile=0.7)
for k in range(4):
    mark("lamp_%d" % k, TAU * k / 4, 5.0, 4.3)

S.export(os.path.join(HERE, "tiki_room.blend"), os.path.join(ROOT, "models", "tiki_room.glb"), images=False)
