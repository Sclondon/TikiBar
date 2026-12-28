# SIMPLE SHAPES to settle the layout: a booth, a stool, a palm, a totem-sized post, and the bar's fittings.
#   blender -b --factory-startup --python tools/build_blockout.py
# Exports models/blockout.glb with the objects block_booth (built round the room's middle, toward -Y), block_stool,
# block_palm, block_totem, block_side, block_fittings (the whole ring's, round the room's middle).
import math, os, sys, bpy
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S
from room_shapes import *

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()
made = set()


def group(name):
    """Everything made since the last call goes under one empty."""
    e = S.empty(name, (0, 0, 0))
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o not in made:
            o.parent = e
            made.add(o)


# ---- booth ----
H = BOOTH_HALF
block("booth_back", "carved", 9.0, 9.12, 0, 1.36, -H, H, seg=0.03, tile=0.8)
block("booth_back_pad", "fabric", 8.88, 9.0, 0.5, 1.24, -H + 0.012, H - 0.012, seg=0.03, tile=0.8)
block("booth_seat", "bamboo", 8.42, 9.0, 0, 0.36, -H, H, seg=0.03, tile=0.5)
block("booth_seat_pad", "fabric", 8.38, 8.89, 0.36, 0.48, -H + 0.012, H - 0.012, seg=0.03, tile=0.8)
for s in (-1, 1):
    a0, a1 = sorted((s * H, s * (H + 0.012)))
    sweep("booth_wing_%d" % s, "carved", [(7.8, 0), (9.12, 0), (9.12, 1.36), (8.75, 1.36), (7.95, 1.02), (7.8, 0.9)], a0, a1,
          seg=0.02, tile=0.8)
    a0, a1 = sorted((s * (H - 0.055), s * H))
    block("booth_side_%d" % s, "bamboo", 7.86, 8.42, 0, 0.36, a0, a1, seg=0.03, tile=0.5)
    block("booth_side_pad_%d" % s, "fabric", 7.84, 8.4, 0.36, 0.48, a0, a1, seg=0.03, tile=0.8)
T = Matrix.Translation(at(0, 7.98, 0))
S.lathe("booth_table", [(0, 0), (0.24, 0), (0.24, 0.03), (0.05, 0.06), (0.05, 0.7), (0.43, 0.71), (0.45, 0.73), (0.43, 0.75), (0, 0.75)],
        "koa", segs=24, matrix=T, u_repeat=3)
S.ellipsoid("booth_lamp", at(0, 7.98, 0.87), (0.085, 0.085, 0.11), "lamp_glow", segs=12, rings=8)
group("block_booth")

# ---- stool, palm, totem, the other side ----
S.lathe("stool_seat", [(0, 0.7), (0.17, 0.7), (0.19, 0.73), (0.17, 0.78), (0, 0.79)], "weave", segs=16, u_repeat=4, v_scale=3)
for k in range(4):
    a = TAU * (k + 0.5) / 4
    S.bamboo("stool_leg_%d" % k, at(a, 0.2, 0), at(a, 0.14, 0.7), 0.018, segs=6)
S.torus("stool_ring", 0.18, 0.013, "bamboo", Matrix.Translation((0, 0, 0.25)), segs_R=16, segs_r=5)
group("block_stool")
S.lathe("palm_basket", [(0, 0), (0.24, 0), (0.34, 0.2), (0.3, 0.42), (0.27, 0.42), (0, 0.36)], "weave", segs=18, u_repeat=6, v_scale=3)
for k in range(11):
    a = TAU * k / 11
    front = 0.5 + 0.5 * math.cos(a)  # toward the bar (-Y here): shorter and steeper there
    L = 1.15 - 0.6 * front
    top = 1.55 + 0.35 * (k % 3)
    pts = [(0.05, 0.4), (0.12, top), (0.12 + L * 0.55, top + 0.3), (0.12 + L, top - 0.05)]
    for i in range(3):
        w = (0.03, 0.03, 0.2, 0.02)
        S.bamboo("palm_leaf_%02d_%d" % (k, i), at(a, *pts[i]), at(a, *pts[i + 1]), (0.02, 0.09, 0.07)[i], material="leaf_block",
                 segs=5, node=9)
group("block_palm")
S.lathe("totem_box", [(0, 0), (0.4, 0), (0.4, 0.2), (0.34, 0.25), (0.34, 3.4), (0.4, 3.45), (0.4, 3.6), (0, 3.6)], "carved", segs=16,
        u_repeat=3)
for z in (0.9, 1.9, 2.9):
    for s in (-1, 1):
        S.ellipsoid("totem_eye_%d_%d" % (z * 10, s), (s * 0.13, -0.32, z + 0.12), (0.08, 0.05, 0.07), "shadow", segs=10, rings=6)
    S.ellipsoid("totem_mouth_%d" % (z * 10), (0, -0.33, z - 0.18), (0.2, 0.05, 0.07), "bone", segs=12, rings=6)
group("block_totem")
S.lathe("side_drum", [(0, 0), (0.22, 0), (0.27, 0.25), (0.23, 0.55), (0, 0.55)], "carved", segs=16, u_repeat=3)
group("block_side")

# ---- fittings, by station; angles from the front ----
D = math.radians


def on(a, r, z):
    return Matrix.Translation(at(a, r, z)) @ Matrix.Rotation(a, 4, "Z")


def tub(n, a, r, z, rr, h, m="steel", segs=12, top=None):
    S.lathe(n, [(0, 0), (rr * 0.85, 0), (top or rr, h), (0, h)], m, segs=segs, matrix=on(a, r, z))


def cube(n, a, r, z, w, d, h, m="steel"):
    S.box(n, (-w / 2, -d / 2, 0), (w / 2, d / 2, h), m, tile=0.4, matrix=on(a, r, z))


BT = BAR_Z
tools_r = 2.45  # the inner strip of the bar top, behind the drinks as you face them
for s, name in ((D(48), "a"), (D(-48), "b"), (D(132), "c"), (D(-132), "d")):
    cube("mat_" + name, s, tools_r, BT, 0.55, 0.16, 0.012, "shadow")
# a, right of the front: mixing
for i, (da, rr, h) in enumerate(((-0.08, 0.045, 0.24), (-0.035, 0.04, 0.2), (0.01, 0.05, 0.17), (0.06, 0.022, 0.09), (0.09, 0.022, 0.09))):
    tub("mix_%d" % i, D(48) + da, tools_r, BT + 0.012, rr, h, "steel" if i != 2 else "glassware")
# b, left of the front: garnish tray, board, press, straws, napkins
cube("garnish_tray", D(-48), tools_r, BT + 0.012, 0.42, 0.13, 0.05, "steel")
for i, m in enumerate(("leaf_block", "lamp_glow", "neon", "leaf_block")):
    cube("garnish_%d" % i, D(-48) + (i - 1.5) * 0.04, tools_r, BT + 0.05, 0.08, 0.1, 0.03, m)
tub("straws", D(-40), tools_r, BT, 0.04, 0.14, "koa")
cube("napkins", D(-57), tools_r, BT, 0.13, 0.13, 0.08, "bone")
# c: beer taps
S.bamboo("tap_bar", at(D(127), tools_r, BT + 0.36), at(D(137), tools_r, BT + 0.36), 0.05, material="brass", segs=10, node=9)
for da in (-3, 3):
    S.bamboo("tap_leg_%d" % da, at(D(132 + da), tools_r, BT), at(D(132 + da), tools_r, BT + 0.36), 0.04, material="brass", segs=8, node=9)
for da in (-3.5, 0, 3.5):
    S.bamboo("tap_handle_%d" % (da * 10), at(D(132 + da), tools_r, BT + 0.38), at(D(132 + da), tools_r + 0.02, BT + 0.62), 0.03,
             material="carved", segs=8, node=9)
# d: till, bitters
cube("till", D(-132), tools_r - 0.02, BT, 0.36, 0.2, 0.26, "carved")
# on the worktop, inside: ice well, sink with tap, drainer, board, blender, press
for nm, a, w in (("ice", 30, 0.55), ("sink", 152, 0.5), ("sink2", 105, 0.4)):
    cube(nm + "_well", D(a), 2.2, WORK_Z - 0.002, w, 0.24, 0.006, "shadow" if nm != "ice" else "bone")
    cube(nm + "_rim", D(a), 2.2, WORK_Z - 0.004, w + 0.05, 0.28, 0.004, "brass")
S.bamboo("sink_tap", at(D(152), 2.33, WORK_Z), at(D(152), 2.33, WORK_Z + 0.32), 0.015, material="brass", segs=6, node=9)
S.bamboo("sink_spout", at(D(152), 2.33, WORK_Z + 0.31), at(D(152), 2.2, WORK_Z + 0.28), 0.013, material="brass", segs=6, node=9)
cube("board", D(-30), 2.2, WORK_Z, 0.4, 0.24, 0.025, "koa")
cube("drainer", D(168 - 40), 2.2, WORK_Z, 0.4, 0.24, 0.03, "steel")
tub("blender_base", D(-75), 2.2, WORK_Z, 0.08, 0.14, "carved")
tub("blender_jug", D(-75), 2.2, WORK_Z + 0.14, 0.06, 0.22, "glassware", top=0.085)
tub("press", D(-62), 2.22, WORK_Z, 0.06, 0.24, "steel")
# under the worktop's inner edge: fridges with glass doors, glass shelves, speed rails, a bin
for a in (-105, -90, 75, 90):
    c = D(a)
    block("fridge_%d" % a, "steel", WORK_R - 0.01, WORK_R + 0.06, 0.12, 0.84, c - 0.12, c + 0.12, seg=0.06)
    block("fridge_glass_%d" % a, "glow_panel", WORK_R - 0.018, WORK_R, 0.18, 0.78, c - 0.1, c + 0.1, seg=0.05, tile=0.6)
for a in (20, 40, -20, -40, 140, -140):
    c = D(a)
    block("rail_%d" % a, "steel", WORK_R - 0.12, WORK_R + 0.05, 0.42, 0.5, c - 0.15, c + 0.15, seg=0.06)
for a in (-160, -125):
    c = D(a)
    block("glassshelf_%d" % a, "shadow", WORK_R + 0.03, WORK_R + 0.055, 0.14, 0.82, c - 0.16, c + 0.16, seg=0.06)
    for z in (0.16, 0.38, 0.6):
        for i in range(6):
            tub("shelfglass_%d_%d_%d" % (a, z * 100, i), c + (i - 2.5) * 0.05, WORK_R, z, 0.035, 0.13, "glassware", segs=8)
tub("bin", D(60), 1.88, 0.0, 0.16, 0.6, "steel", segs=16)
# hanging glass racks, either side at the back (at the canopy posts, so the four straight-on views stay clear)
for a in (135, -135):
    c = D(a)
    block("rack_%d" % a, "koa", 1.5, 1.95, 2.86, 2.9, c - 0.24, c + 0.24, seg=0.06)
    for i in range(5):
        for j, r in enumerate((1.6, 1.84)):
            S.lathe("rackglass_%d_%d_%d" % (a, i, j), [(0, 0), (0.045, 0), (0.05, 0.1), (0.008, 0.12), (0.008, 0.2), (0, 0.2)], "glassware", segs=8,
                    matrix=Matrix.Translation(at(c + (i - 2) * 0.09, r, 2.66)))
    for s in (-1, 1):
        S.bamboo("rack_rod_%d_%d" % (a, s), at(c + s * 0.2, 1.72, 2.9), at(c + s * 0.2, 1.72, 4.1), 0.012, material="brass", segs=6, node=9)
group("block_fittings")
S.export(os.path.join(HERE, "blockout.blend"), os.path.join(ROOT, "models", "blockout.glb"), join=False, images=False)
