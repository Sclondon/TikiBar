# Everything a working bar has, round the ring: beer taps, mixing tools, garnishes, till, ice well, sinks, board, blender,
# press, fridges, speed rails, glass shelves, bin, hanging glass racks, towels.
#   blender -b --factory-startup --python tools/build_barware.py
# Saves tools/barware.blend, exports models/barware.glb (joined, one mesh a material). Built round the room's middle.
# Where each group stands is in STATIONS below (degrees from the front). Speed rail bottles are the game's own bottles:
# the empties rail_<n> mark them (bar_room.gd fills them).
# NOTHING on the bar top may stand farther out than r 2.55 (the drinks start at 2.62) or behind the first six drinks.
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S
from room_shapes import *
from bits_sheet import put, fold

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()
T, R, D = Matrix.Translation, Matrix.Rotation, math.radians
rnd = random.Random(12)
STATIONS = {"mixing": 48, "garnish": -48, "taps": 132, "till": -132,          # on the bar top
            "ice": 26, "board": -30, "press": -58, "blender": -72, "sink": 150, "sink2": 108, "drainer": 129}
TOP_R, IN_R = 2.46, 2.21  # middle of the bar top's inner strip; middle of the worktop
BT, WT = BAR_Z, WORK_Z


def on(deg, r, z, dx=0.0, dy=0.0, turn=0.0):
    """A frame standing at that angle: X to the right as you face the bar, -Y outward."""
    a = D(deg)
    return T(at(a, r, z)) @ R(a, 4, "Z") @ T((dx, dy, 0)) @ R(turn, 4, "Z")


def lathe(m, prof, cell, segs=14, mat="bits"):
    o = S.lathe("part", prof, mat, segs=segs, matrix=m)
    return put(o, cell) if mat.startswith("bits") else o


def box(m, w, d, h, cell, mat="bits", z=0.0, bevel=0.0, tile=0.3):
    o = S.box("part", (-w / 2, -d / 2, z), (w / 2, d / 2, z + h), mat, tile=tile, matrix=m, bevel=bevel)
    return put(o, cell) if mat.startswith("bits") else o


def pipe(m, pts, r, cell, sides=6, mat="bits"):
    o = tube("part", mat, [m @ Vector(p) for p in pts], r, sides=sides)
    return put(o, cell) if mat.startswith("bits") else o


def glass(m, kind, up=True):
    P = {"tall": [(0, 0), (0.033, 0), (0.038, 0.15), (0, 0.15)], "rocks": [(0, 0), (0.038, 0), (0.042, 0.085), (0, 0.085)],
         "wine": [(0, 0), (0.036, 0), (0.007, 0.012), (0.007, 0.08), (0.036, 0.11), (0.042, 0.15), (0.034, 0.19), (0, 0.19)],
         "coupe": [(0, 0), (0.036, 0), (0.007, 0.012), (0.007, 0.09), (0.05, 0.12), (0.055, 0.15), (0, 0.15)]}[kind]
    if not up:
        m = m @ R(math.pi, 4, "X")
    return S.lathe("part", P, "glassware", segs=8, matrix=m)


# ---- mixing: on a rubber mat ----
s = STATIONS["mixing"]
box(on(s, TOP_R, BT), 0.62, 0.17, 0.012, "rubber")
z = BT + 0.012
lathe(on(s, TOP_R, z, -0.24), [(0, 0), (0.037, 0), (0.045, 0.13), (0.04, 0.16), (0.026, 0.19), (0.026, 0.215), (0.018, 0.235), (0, 0.24)], "steel")  # cobbler shaker
lathe(on(s, TOP_R, z, -0.14), [(0, 0), (0.034, 0), (0.046, 0.17), (0, 0.17)], "steel")   # tin
lathe(on(s, TOP_R, z, -0.13, 0.0) @ T((0.012, 0, 0.15)) @ R(0.12, 4, "Y"), [(0, 0), (0.042, 0), (0.032, 0.13), (0, 0.13)], "steel")
S.lathe("part", [(0, 0), (0.05, 0), (0.054, 0.15), (0.05, 0.15), (0.046, 0.015), (0, 0.015)], "glassware", segs=14, matrix=on(s, TOP_R, z, -0.02))  # mixing glass
for k in range(5):
    box(on(s, TOP_R, z + 0.02 + 0.02 * k, -0.02 + rnd.uniform(-0.015, 0.015), rnd.uniform(-0.015, 0.015), rnd.random()), 0.03, 0.03, 0.028, "ice")
pipe(on(s, TOP_R, z, -0.02), [(0.01, 0, 0.02), (0.035, 0.01, 0.16), (0.055, 0.015, 0.29)], 0.0045, "steel", 5)       # bar spoon
for dx, h in ((0.075, 0.09), (0.135, 0.075)):   # jiggers
    lathe(on(s, TOP_R, z, dx), [(0, 0), (0.024, 0), (0.007, h * 0.45), (0.007, h * 0.5), (0.028, h), (0, h)], "brass" if dx > 0.1 else "steel", 12)
m = on(s, TOP_R, z, 0.215)                      # hawthorne strainer, muddler
lathe(m, [(0, 0), (0.042, 0), (0.042, 0.006), (0, 0.006)], "steel", 16)
o = S.torus("part", 0.036, 0.005, "bits", m @ T((0, 0, 0.01)), segs_R=16, segs_r=4)
put(o, "steel_dark")
pipe(m, [(0.03, 0, 0.004), (0.12, 0.01, 0.01)], 0.007, "steel", 5)
lathe(on(s, TOP_R, z + 0.018, 0.2, 0.058) @ R(math.pi / 2, 4, "Y"), [(0, -0.1), (0.018, -0.1), (0.012, 0.03), (0.016, 0.1), (0, 0.11)], "wood", 8)

# ---- garnishes: a steel tray of heaps, straws, parasols, napkins ----
s = STATIONS["garnish"]
box(on(s, TOP_R, BT), 0.5, 0.15, 0.012, "steel")
for dx, sx, dy, sy in ((0, 0.5, -0.072, 0.008), (0, 0.5, 0.072, 0.008), (-0.247, 0.008, 0, 0.15), (0.247, 0.008, 0, 0.15), (-0.125, 0.006, 0, 0.14), (0, 0.006, 0, 0.14), (0.125, 0.006, 0, 0.14)):
    box(on(s, TOP_R, BT, dx, dy), sx, sy, 0.05, "steel")
for k in range(9):   # lime wheels
    m = on(s, TOP_R, BT + 0.03 + 0.004 * k, -0.187 + rnd.uniform(-0.022, 0.022), rnd.uniform(-0.03, 0.03)) @ R(rnd.uniform(-0.5, 0.5), 4, "X") @ R(rnd.uniform(-0.5, 0.5), 4, "Y")
    o = S.lathe("part", [(0, 0), (0.028, 0), (0.028, 0.006), (0, 0.006)], "bits", segs=12, matrix=m)
    uv = o.data.uv_layers.active.data          # each wheel's face takes the whole round picture
    inv = m.inverted()
    for p in o.data.polygons:
        for li in p.loop_indices:
            v = inv @ o.data.vertices[o.data.loops[li].vertex_index].co
            uv[li].uv = (v.x, v.y)
    put(o, "lime" if k % 4 else "orange")
for k in range(8):   # pineapple wedges
    m = on(s, TOP_R, BT + 0.018 + 0.006 * k, -0.062 + rnd.uniform(-0.025, 0.025), rnd.uniform(-0.035, 0.035), rnd.random() * 6)
    o = S.prism("part", [(0, 0), (0.05, 0), (0.042, 0.036)], -0.007, 0.007, "bits", tile=0.05, matrix=m @ R(rnd.uniform(-0.4, 0.4), 4, "X"))
    put(o, "pineapple")
for k in range(14):  # cherries
    o = S.ellipsoid("part", on(s, TOP_R, BT + 0.025 + 0.012 * (k // 6), 0.062 + rnd.uniform(-0.038, 0.038), rnd.uniform(-0.045, 0.045)).translation, (0.0125,) * 3, "bits", segs=8, rings=5)
    put(o, "cherry")
b = Blades()
for k in range(26):  # mint
    m = on(s, TOP_R, BT + 0.02, 0.187 + rnd.uniform(-0.035, 0.035), rnd.uniform(-0.045, 0.045), rnd.random() * 6)
    b.add([m @ Vector((0, 0, 0.01)), m @ Vector((0.014, 0, 0.035)), m @ Vector((0.036, 0, 0.045 + rnd.uniform(-0.01, 0.02)))], [0.008, 0.024, 0],
          (m.to_3x3() @ Vector((0, 1, 0))).normalized(), 10 + rnd.randrange(6), 0.55, 1.0)
b.make("mint")
m = on(s + 8.5, TOP_R, BT)
lathe(m, [(0, 0), (0.036, 0), (0.042, 0.11), (0.036, 0.11), (0.034, 0.02), (0, 0.02)], "wood", 12)
for k in range(9):
    a = TAU * k / 9
    pipe(m, [(math.cos(a) * 0.012, math.sin(a) * 0.012, 0.03), (math.cos(a) * 0.036, math.sin(a) * 0.036, 0.23 + 0.02 * (k % 3))], 0.0045, "straw_red", 5)
m = on(s - 8.5, TOP_R, BT)
S.lathe("part", [(0, 0), (0.035, 0), (0.04, 0.09), (0, 0.09)], "glassware", segs=10, matrix=m)
for k, cell in enumerate(("parasol_red", "parasol_teal", "parasol_red", "parasol_teal")):
    a = TAU * k / 4 + 0.4
    mm = m @ T((math.cos(a) * 0.022, math.sin(a) * 0.022, 0.03)) @ R(0.32, 4, Vector((-math.sin(a), math.cos(a), 0)))
    pipe(mm, [(0, 0, 0), (0, 0, 0.17)], 0.003, "wood", 4)
    lathe(mm, [(0, 0.166), (0.055, 0.135), (0.055, 0.138), (0, 0.172)], cell, 10)
m = on(s - 14.5, TOP_R, BT)
for k in range(3):
    box(on(s - 14.5, TOP_R, BT, turn=0.12 * k), 0.13, 0.13, 0.024, "paper", z=0.025 * k)

# ---- beer taps ----
s = STATIONS["taps"]
box(on(s, TOP_R, BT), 0.56, 0.17, 0.016, "steel")
box(on(s, TOP_R, BT + 0.001), 0.5, 0.13, 0.017, "rubber")
ends = []
for dx in (-0.2, 0.2):
    m = on(s, TOP_R + 0.02, BT, dx)
    lathe(m, [(0, 0), (0.06, 0), (0.06, 0.02), (0.036, 0.04), (0.033, 0.34), (0, 0.34)], "brass", 14)
m = on(s, TOP_R + 0.02, BT + 0.35)
S.lathe("part", [(0, -0.3), (0.035, -0.3), (0.05, -0.285), (0.05, 0.285), (0.035, 0.3), (0, 0.3)], "brass", segs=14, matrix=m @ R(math.pi / 2, 4, "Y"), u_repeat=2, v_scale=2)
for dx in (-0.18, 0.0, 0.18):   # the bartender's side is +Y (inward)
    mm = on(s, TOP_R + 0.02, BT + 0.35, dx)
    pipe(mm, [(0, 0.04, 0), (0, 0.085, 0.005), (0, 0.105, -0.02), (0, 0.108, -0.085)], 0.013, "steel", 7)
    pipe(mm, [(0, 0.07, 0.0), (0, 0.075, 0.07)], 0.011, "brass", 6)
    h = mm @ T((0, 0.075, 0.06)) @ R(math.pi, 4, "Z")   # a little carved tiki for a handle, facing the bartender
    S.lathe("part", [(0, 0), (0.022, 0), (0.026, 0.03), (0.02, 0.045), (0.03, 0.07), (0.033, 0.15), (0.028, 0.19), (0.034, 0.2), (0.03, 0.235), (0, 0.24)], "carved", segs=10,
            matrix=h, u_repeat=2, v_scale=4)
    for ss in (-1, 1):
        for face in (h, h @ R(math.pi, 4, "Z")):
            S.ellipsoid("part", (face @ Vector((ss * 0.012, -0.029, 0.15))), (0.009, 0.007, 0.011), "bone", segs=6, rings=4)
    for face in (h, h @ R(math.pi, 4, "Z")):
        S.ellipsoid("part", (face @ Vector((0, -0.029, 0.1))), (0.02, 0.008, 0.01), "bone", segs=8, rings=4)

# ---- till, bitters stand, napkins ----
s = STATIONS["till"]
m = on(s, TOP_R - 0.005, BT, turn=math.pi)     # its keys face the bartender
box(m, 0.38, 0.2, 0.1, None, "carved", tile=0.4, bevel=0.008)
o = S.prism("part", [(-0.1, 0.1), (0.1, 0.1), (0.1, 0.33), (0.02, 0.33), (-0.1, 0.17)], -0.17, 0.17, "carved", tile=0.4, matrix=m @ R(math.pi / 2, 4, "Z"))
a = math.atan2(0.16, 0.12)
km = m @ T((0, -0.043, 0.252)) @ R(a, 4, "X")
o = box(km, 0.29, 0.17, 0.01, "till_keys", z=0.0)
box(m @ T((0, 0.04, 0.33)), 0.3, 0.05, 0.07, "till_window")
box(m @ T((0, -0.101, 0.02)), 0.32, 0.008, 0.06, "brass")
lathe(m @ T((0, -0.108, 0.05)) @ R(math.pi / 2, 4, "X"), [(0, 0), (0.01, 0), (0.014, 0.012), (0, 0.018)], "steel", 8)
pipe(m, [(0.19, 0, 0.2), (0.225, 0, 0.2), (0.225, -0.07, 0.25)], 0.008, "brass", 6)

# ---- the worktop: ice well and scoop ----
s = STATIONS["ice"]
def well(deg, w, d, fill, lip="steel"):
    m = on(deg, IN_R, WT)
    box(m, w, d, 0.004, fill, z=0.001)
    for dx, sx, dy, sy in ((0, w + 0.04, -d / 2, 0.02), (0, w + 0.04, d / 2, 0.02), (-w / 2, 0.02, 0, d), (w / 2, 0.02, 0, d)):
        box(on(deg, IN_R, WT, dx, dy), sx, sy, 0.018, lip)
    return m
m = well(s, 0.6, 0.24, "ice")
for k in range(34):
    mm = on(s, IN_R, WT + rnd.uniform(0.0, 0.028), rnd.uniform(-0.27, 0.27), rnd.uniform(-0.09, 0.09)) @ R(rnd.random() * 6, 4, Vector((rnd.random(), rnd.random(), 1)).normalized())
    box(mm, 0.036, 0.036, 0.032, "ice", z=-0.01)
m = on(s, IN_R, WT + 0.055, 0.12, 0.0, 0.7)    # scoop, stuck in the ice
lathe(m @ R(math.pi / 2, 4, "Y"), [(0, -0.07), (0.028, -0.07), (0.036, -0.03), (0.036, 0.05), (0, 0.055)], "steel", 10)
pipe(m, [(-0.06, 0, 0), (-0.17, 0, 0.03)], 0.01, "steel", 6)
# sinks, taps, a drainer with glasses upside down
for key in ("sink", "sink2"):
    s = STATIONS[key]
    w = 0.52 if key == "sink" else 0.36
    m = well(s, w, 0.24, "steel_dark")
    lathe(on(s, IN_R, WT + 0.004), [(0, 0), (0.024, 0), (0.024, 0.003), (0, 0.003)], "black", 12)
    lathe(on(s, IN_R + 0.15, WT), [(0, 0), (0.03, 0), (0.022, 0.03), (0, 0.03)], "steel", 10)
    pipe(on(s, IN_R + 0.15, WT), [(0, 0, 0.02), (0, 0, 0.24), (0, 0.03, 0.3), (0, 0.09, 0.32), (0, 0.14, 0.29), (0, 0.15, 0.24)], 0.012, "steel", 8)
    for ss in (-1, 1):
        lathe(on(s, IN_R + 0.15, WT, ss * 0.08), [(0, 0), (0.014, 0), (0.014, 0.04), (0.026, 0.045), (0.022, 0.06), (0, 0.062)], "brass", 8)
s = STATIONS["drainer"]
box(on(s, IN_R, WT), 0.5, 0.25, 0.014, "rubber")
for i in range(5):
    for j in range(2):
        glass(on(s, IN_R, WT + 0.014 + (0.15 if i % 2 else 0.085), (i - 2) * 0.095, (j - 0.5) * 0.11), "tall" if i % 2 else "rocks", up=False)
# board with a knife and half limes
s = STATIONS["board"]
box(on(s, IN_R, WT, turn=0.06), 0.42, 0.25, 0.024, None, "koa", tile=0.6, bevel=0.005)
mm = on(s, IN_R, WT + 0.026, 0.06, 0.03, 0.35)
o = S.prism("part", [(-0.13, -0.016), (0.03, -0.016), (0.03, 0.016), (-0.1, 0.014)], 0.0, 0.003, "bits", tile=0.1, matrix=mm @ R(-math.pi / 2, 4, "X"))
put(o, "steel")
box(mm, 0.1, 0.024, 0.016, "black")
o = bpy.data.objects[-1] if False else None
for k in range(4):
    c = on(s, IN_R, WT + 0.024, -0.13 + 0.065 * k, -0.05 + 0.03 * (k % 2))
    lathe(c, [(0, 0), (0.027, 0), (0.022, 0.017), (0.01, 0.027), (0, 0.028)], "lime_skin", 10)
# citrus press
m = on(STATIONS["press"], IN_R + 0.03, WT)
box(m, 0.16, 0.2, 0.025, "steel", bevel=0.006)
pipe(m, [(0, -0.06, 0.02), (0, -0.06, 0.33)], 0.016, "steel", 8)
lathe(m @ T((0, 0.03, 0.15)), [(0, 0), (0.05, 0.0), (0.055, 0.035), (0.045, 0.035), (0.03, 0.01), (0, 0.01)], "steel", 12)
lathe(m @ T((0, 0.03, 0.22)), [(0, 0), (0.03, 0), (0.045, 0.03), (0.02, 0.05), (0.02, 0.09), (0, 0.09)], "steel", 12)
pipe(m, [(0, -0.02, 0.15), (0, -0.06, 0.15)], 0.012, "steel", 6)
pipe(m, [(0, -0.07, 0.32), (0, 0.03, 0.31), (0.0, 0.2, 0.4)], 0.012, "steel", 7)
S.ellipsoid("part", m @ Vector((0, 0.21, 0.405)), (0.022, 0.022, 0.022), "shadow", segs=8, rings=5)
# blender
m = on(STATIONS["blender"], IN_R, WT)
lathe(m, [(0, 0), (0.085, 0), (0.085, 0.03), (0.062, 0.12), (0.055, 0.14), (0, 0.14)], "steel", 14)
box(m @ T((0, 0.078, 0.03)), 0.05, 0.012, 0.03, "till_keys")
S.lathe("part", [(0, 0.145), (0.05, 0.145), (0.075, 0.35), (0.068, 0.35), (0.044, 0.155), (0, 0.155)], "glassware", segs=12, matrix=m)
lathe(m, [(0, 0.156), (0.043, 0.156), (0.056, 0.25), (0, 0.255)], "parasol_red", 12)
bpy.data.objects[-1]
lathe(m, [(0, 0.35), (0.077, 0.35), (0.074, 0.375), (0.03, 0.38), (0.028, 0.4), (0, 0.4)], "black", 12)
pipe(m, [(0.07, 0, 0.33), (0.115, 0, 0.32), (0.11, 0, 0.21), (0.058, 0, 0.19)], 0.01, "black", 6)

# ---- under the worktop: fridges, speed rails, glass shelves, towels, a bin ----
for deg in (-97, -82, 78, 93):
    a = D(deg)
    h = 0.125
    for z0, z1 in ((0.12, 0.17), (0.8, 0.85)):
        put(block("part", "bits", WORK_R - 0.005, WORK_R + 0.06, z0, z1, a - h, a + h, seg=0.07), "steel")
    for ss in (-1, 1):
        b0, b1 = sorted((a + ss * h, a + ss * (h - 0.022)))
        put(block("part", "bits", WORK_R - 0.005, WORK_R + 0.06, 0.17, 0.8, b0, b1, seg=0.07), "steel")
    o = block("part", "bits_glow", WORK_R + 0.012, WORK_R + 0.05, 0.17, 0.8, a - h + 0.02, a + h - 0.02, seg=0.05)
    uv = o.data.uv_layers.active.data
    for p in o.data.polygons:
        for li in p.loop_indices:
            v = o.data.vertices[o.data.loops[li].vertex_index].co
            uv[li].uv = (-math.atan2(v.x * math.cos(a) + v.y * math.sin(a), v.x * math.sin(a) - v.y * math.cos(a)), v.z)
    put(o, "fridge")
    pipe(on(deg + 5.4, WORK_R - 0.03, 0), [(0, 0, 0.35), (0, 0, 0.65)], 0.011, "brass", 6)
n = 0
for deg in (14, 38, -18, -44):   # speed rails: a steel trough on the front of the underbar
    a = D(deg)
    put(sweep("part", "bits", [(1.93, 0.42), (2.09, 0.42), (2.09, 0.6), (2.075, 0.6), (2.075, 0.435), (1.945, 0.435), (1.945, 0.52), (1.93, 0.52)], a - 0.17, a + 0.17, seg=0.06), "steel")
    mark("rail_%d" % n, a, 2.01, 0.436, inward=True)
    n += 1
for deg in (-155, -127, 168 - 5):
    a = D(deg)
    w = 0.17 if deg < 0 else 0.12
    block("part", "shadow", WORK_R + 0.03, WORK_R + 0.055, 0.14, 0.84, a - w, a + w, seg=0.07)
    for z in (0.15, 0.4, 0.64):
        block("part", "koa", WORK_R - 0.03, WORK_R + 0.06, z - 0.015, z, a - w, a + w, seg=0.07)
        k = 6 if w > 0.15 else 4
        for i in range(k):
            glass(T(at(a + (i - (k - 1) / 2) * 0.054, WORK_R + 0.012, z)), ("rocks", "tall", "coupe")[int(z * 4) % 3])
for deg in (62, -108):   # towels over a rail
    m = on(deg, WORK_R - 0.03, 0.72)
    pipe(m, [(-0.16, 0, 0), (0.16, 0, 0)], 0.009, "brass", 6)
    box(m, 0.22, 0.032, 0.34, "towel", z=-0.33, bevel=0.006)
m = on(60, 1.8, 0)
lathe(m, [(0, 0), (0.15, 0), (0.17, 0.5), (0.175, 0.52), (0.16, 0.58), (0.06, 0.64), (0, 0.64)], "steel", 18)
box(on(60, 1.8, 0.585, 0, 0.09), 0.12, 0.05, 0.03, "black")

# ---- glass racks hanging from the canopy at the two back posts ----
for deg in (135, -135):
    a = D(deg)
    for r in (1.52, 1.68, 1.84):
        block("part", "koa", r - 0.02, r + 0.02, 2.93, 2.955, a - 0.25, a + 0.25, seg=0.07, tile=0.6)
    for ss in (-1, 0, 1):
        c = a + ss * 0.22
        S.bamboo("part", at(c, 1.47, 2.97), at(c, 1.9, 2.97), 0.02, segs=6)
    for i in range(6):
        for j, r in enumerate((1.6, 1.76)):
            glass(T(at(a + (i - 2.5) * 0.08, r, 2.96)), "wine" if j else "coupe", up=False)
    for ss in (-1, 1):
        c = a + ss * 0.22
        pipe(Matrix.Identity(4), [at(c, 1.68, 2.97), at(c, 1.68, canopy_z(1.68) - 0.05)], 0.009, "brass", 5)

fold(bpy.data.objects, {"brass": "brass", "shadow": "black", "bone": "paper"})
S.export(os.path.join(HERE, "barware.blend"), os.path.join(ROOT, "models", "barware.glb"), images=False)
print("TRIS", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH"})
