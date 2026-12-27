# The round tiki bar: a ring counter the drinks stand round, a round tower of bottle shelves in the middle, a round
# thatch canopy over it, and a round room with eight open portholes.
#   blender -b --factory-startup --python tools/build_round_bar.py
# Saves tools/round_bar.blend and exports models/round_bar.glb (joined, one mesh per material, no pictures inside).
# Blender Z up, metres, the middle of the bar at the origin. Angles go round from the front (-Y, Godot +Z) toward +X,
# so "to the right" as you face the bar.
# KEEP THE VIEW CLEAR: the camera goes round between r 2.2 and r 6.1, up to 4.4 m high. Nothing tall may stand there.
# Empties the game reads (turned to face outward, except wall ones, which face the bar):
#   drink_00..55   on the counter: 00-05 across the front and on round to the right; 28-55 the same, the inner row
#   bottles_0..2   height of each bottle shelf; the empty's x is the radius the bottles stand at
#   place_totem_0..3, place_jukebox, place_palm_0..7 (wall, between portholes), place_hang_0..7 (under the canopy's
#   edge), place_ceiling_0..7 (high, over the way round), porthole_0..7, lamp_0..3
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
rnd = random.Random(3)
S.clear_scene()
TAU = math.tau

DRINKS, TOP_Z = 28, 1.06
ROOM_R, WALL_H = 7.5, 4.6
HOLES, HOLE_R, HOLE_Z = 8, 0.85, 2.35


def at(a, r, z):
    return Vector((r * math.sin(a), -r * math.cos(a), z))


def mark(name, a, r, z, inward=False):
    e = S.empty(name, at(a, r, z))
    e.rotation_euler = (0, 0, a + (math.pi if inward else 0))
    return e


def arc_sheet(name, material, tile, z0, z1, a0, a1, hole=None, r=ROOM_R):
    """A piece of the round wall seen from inside, with a round hole in it if asked."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    w = (a1 - a0) * r / 2
    mid = (a0 + a1) / 2
    pts = {}

    def v(s, z):
        key = (round(s, 5), round(z, 5))
        if key not in pts:
            pts[key] = (bm.verts.new(at(mid + s / r, r, z)), s, z)
        return pts[key]

    def quad(c):
        f = bm.faces.new([p[0] for p in c])
        for l, p in zip(f.loops, c):
            l[uv].uv = ((mid * r + p[1]) / tile, p[2] / tile)

    if hole is None:
        n = 6
        for i in range(n):
            s0, s1 = -w + 2 * w * i / n, -w + 2 * w * (i + 1) / n
            quad([v(s0, z0), v(s0, z1), v(s1, z1), v(s1, z0)])
    else:
        hz, hr = hole
        cors = [math.atan2(z - hz, s) % TAU for s in (-w, w) for z in (z0, z1)]
        angs = sorted(set([round(x, 6) for x in cors] + [round(TAU * i / 40, 6) for i in range(40)]))
        STEPS = 6
        rows = []
        for t in angs:
            c, s = math.cos(t), math.sin(t)
            reach = min([w / abs(c) if abs(c) > 1e-6 else 1e9,
                         ((z1 - hz) / s) if s > 1e-6 else ((z0 - hz) / s) if s < -1e-6 else 1e9])
            rows.append([v(c * (hr + (reach - hr) * k / STEPS), hz + s * (hr + (reach - hr) * k / STEPS))
                         for k in range(STEPS + 1)])
        for i in range(len(rows)):
            a, b = rows[i], rows[(i + 1) % len(rows)]
            for k in range(STEPS):
                quad([a[k], b[k], b[k + 1], a[k + 1]])
    # every face toward the middle of the room
    for f in bm.faces:
        f.normal_update()
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.y * c.y > 0:
            f.normal_flip()
    return S._new_obj(name, bm, material, smooth=True)


def disc(name, material, tile, r, z, segs=64):
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(at(TAU * i / segs, r, z)) for i in range(segs)])
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    S.planar_uv(bm, tile)
    return S._new_obj(name, bm, material, smooth=False)


def ring(name, material, prof, segs, v_scale, u_repeat, smooth=True):
    """A closed profile (r, z) carried all the way round: faces outward whichever way it was listed."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    n = len(prof)
    d = [0.0]
    for i in range(n):
        p, q = prof[i], prof[(i + 1) % n]
        d.append(d[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    vs = [[bm.verts.new(at(TAU * i / segs, r, z)) for (r, z) in prof] for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        for k in range(n):
            m = (k + 1) % n
            f = bm.faces.new((vs[i][k], vs[j][k], vs[j][m], vs[i][m]))
            for l, (uu, vv) in zip(f.loops, ((i, d[k]), (i + 1, d[k]), (i + 1, d[k + 1]), (i, d[k + 1]))):
                l[uv].uv = (uu / segs * u_repeat, vv * v_scale)
    for f in bm.faces:
        f.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return S._new_obj(name, bm, material, smooth=smooth)


def flat_edges(o, deg=35):
    """Smooth round the ring but crisp at its corners."""
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))
    return o


# ---- room ----
disc("floor", "planks", 1.6, ROOM_R + 0.1, 0.0)
step = TAU / HOLES
for k in range(HOLES):
    mid = math.pi + step * (k + 0.5)  # a pair of portholes either side of straight behind the bar
    a0, a1 = mid - step / 2, mid + step / 2
    arc_sheet("wall_low_%d" % k, "planks", 1.3, 0.0, 1.0, a0, a1)
    arc_sheet("wall_%d" % k, "weave", 0.9, 1.0, WALL_H, a0, a1, hole=(HOLE_Z, HOLE_R))
    # brass porthole: a deep ring through the wall, an outer flange, bolts
    m = Matrix.Translation(at(mid, ROOM_R, HOLE_Z)) @ Matrix.Rotation(mid, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    # local +Z of the ring points out of the room; the flange stands proud on the room side (-Z)
    prof = [(HOLE_R - 0.07, -0.17), (HOLE_R - 0.07, 0.3), (HOLE_R + 0.03, 0.3), (HOLE_R + 0.03, 0.07),
            (HOLE_R + 0.17, 0.07), (HOLE_R + 0.17, -0.11), (HOLE_R + 0.03, -0.135), (HOLE_R - 0.01, -0.17)]
    o = ring("porthole_rim_%d" % k, "brass", prof, 40, 2.0, 12)
    o.data.transform(m)
    flat_edges(o)
    for j in range(12):
        t = TAU * (j + 0.5) / 12
        c = at(mid, ROOM_R - 0.12, HOLE_Z) + Matrix.Rotation(mid, 3, "Z") @ Vector(
            ((HOLE_R + 0.1) * math.cos(t), 0, (HOLE_R + 0.1) * math.sin(t)))
        S.ellipsoid("porthole_bolt_%d_%02d" % (k, j), c, (0.032, 0.032, 0.032), "brass", segs=8, rings=5)
    mark("porthole_%d" % k, mid, ROOM_R, HOLE_Z, inward=True)
    # bamboo post between portholes, with room for a palm in front of it
    S.bamboo("wall_post_%d" % k, at(a0, ROOM_R - 0.06, 0), at(a0, ROOM_R - 0.06, WALL_H), 0.09, segs=10,
             phase=rnd.random())
    mark("place_palm_%d" % k, a0, 6.85, 0.0, inward=True)
    mark("place_ceiling_%d" % k, a0, 4.6, 4.75, inward=True)
for nm, z, r in (("rail_low", 1.0, 0.045), ("rail_top", WALL_H - 0.05, 0.07)):
    S.torus(nm, ROOM_R - 0.05, r, "bamboo", Matrix.Translation((0, 0, z)), segs_R=64, segs_r=8, u_repeat=40)
# ceiling: a wide woven cone on bamboo rafters
APEX = 6.6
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
            l[uv].uv = (uu / N * 36, kk * 1.4)
        f.normal_update()
        if f.normal.z > 0:
            f.normal_flip()
S._new_obj("ceiling", bm, "thatch", smooth=True)
for k in range(16):
    a = TAU * k / 16
    S.bamboo("ceiling_rafter_%02d" % k, at(a, ROOM_R - 0.05, WALL_H - 0.08), at(a, 0.12, APEX - 0.12), 0.06, segs=8,
             node=0.6, phase=rnd.random())

# ---- the counter ring ----
flat_edges(ring("counter_core", "carved", [(1.26, 0.0), (1.66, 0.0), (1.66, 0.985), (1.26, 0.985)], 64, 1.2, 12))
b = 0.016
IN, OUT = 1.2, 1.84
flat_edges(ring("counter_top", "koa", [(IN + b, 0.98), (OUT - b, 0.98), (OUT, 0.98 + b), (OUT, TOP_Z - b),
                                       (OUT - b, TOP_Z), (IN + b, TOP_Z), (IN, TOP_Z - b), (IN, 0.98 + b)], 80, 0.8, 7))
n = 104
for i in range(n):
    a = TAU * i / n
    S.bamboo("counter_pole_%03d" % i, at(a, 1.7, 0.01), at(a, 1.7, 0.972), 0.047, segs=7, phase=rnd.random())
S.torus("counter_rail", 1.765, 0.03, "bamboo", Matrix.Translation((0, 0, 0.92)), segs_R=80, segs_r=8, u_repeat=16)
S.torus("foot_rail", 1.95, 0.032, "brass", Matrix.Translation((0, 0, 0.2)), segs_R=80, segs_r=8, u_repeat=24)
for k in range(16):
    a = TAU * (k + 0.5) / 16
    S.bamboo("foot_arm_%02d" % k, at(a, 1.72, 0.2), at(a, 1.95, 0.2), 0.018, segs=6)
    S.torus("counter_lash_%02d" % k, 0.04, 0.011, "rope",
            Matrix.Translation(at(a, 1.765, 0.92)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"),
            segs_R=14, segs_r=6)
for i in range(DRINKS):
    mark("drink_%02d" % i, TAU * (i - 2.5) / DRINKS, 1.57, TOP_Z)
    mark("drink_%02d" % (i + DRINKS), TAU * (i - 2) / DRINKS, 1.33, TOP_Z)  # a second row in the first one's gaps

# ---- the bottle tower ----
SHELF_R = 0.78
S.lathe("tower_foot", [(0, 0), (SHELF_R - 0.02, 0), (SHELF_R - 0.02, 1.0), (0, 1.0)], "carved", segs=48, u_repeat=6,
        v_scale=1.2)
flat_edges(bpy.data.objects["tower_foot"])
SHELVES = (1.06, 1.5, 1.94)
LID = 2.38
S.lathe("tower_back", [(0, 1.0), (0.47, 1.0), (0.47, LID - 0.02), (0, LID - 0.02)], "tapa", segs=48, u_repeat=4,
        v_scale=1.2)
flat_edges(bpy.data.objects["tower_back"])
for k, z in enumerate(SHELVES + (LID,)):
    e = 0.05 if k < 3 else 0.07
    flat_edges(S.lathe("shelf_%d" % k, [(0, z - e), (SHELF_R - 0.01, z - e), (SHELF_R, z - e + 0.01), (SHELF_R, z - 0.01),
                                        (SHELF_R - 0.01, z), (0, z)], "koa", segs=64, u_repeat=4, v_scale=0.8))
    S.torus("shelf_trim_%d" % k, SHELF_R + 0.004, 0.012, "brass", Matrix.Translation((0, 0, z - e / 2)), segs_R=64,
            segs_r=6, u_repeat=16)
for k, z in enumerate(SHELVES):
    S.empty("bottles_%d" % k, (0.66, 0, z))
for k in range(4):
    mark("place_totem_%d" % k, TAU * (k + 0.5) / 4, 0.92, 0.95)
    S.lathe("totem_stump_%d" % k, [(0, 0), (0.23, 0), (0.23, 0.95), (0, 0.95)], "carved", segs=20, u_repeat=2,
            matrix=Matrix.Translation(at(TAU * (k + 0.5) / 4, 0.92, 0)))
S.empty("place_jukebox", (0, 0, LID))

# ---- canopy ----
EDGE_R, EDGE_Z, TOP_R, TOP_CZ = 2.25, 3.5, 0.1, 4.95
BEAM_R, BEAM_Z = 2.0, 3.54


def canopy_z(r):
    return EDGE_Z + (TOP_CZ - EDGE_Z) * (EDGE_R - r) / (EDGE_R - TOP_R)


S.torus("canopy_beam", BEAM_R, 0.05, "bamboo", Matrix.Translation((0, 0, BEAM_Z)), segs_R=64, segs_r=8, u_repeat=20)
for k in range(16):
    a = TAU * k / 16
    S.bamboo("canopy_rafter_%02d" % k, at(a, EDGE_R - 0.05, canopy_z(EDGE_R - 0.05) - 0.02), at(a, 0.12, canopy_z(0.12) - 0.06),
             0.032, segs=7, phase=rnd.random())
    S.torus("canopy_lash_%02d" % k, 0.06, 0.012, "rope",
            Matrix.Translation(at(a, BEAM_R, BEAM_Z)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"),
            segs_R=14, segs_r=6)
for k in range(4):  # each totem carries a post and two arms out to the beam
    a = TAU * (k + 0.5) / 4
    S.bamboo("canopy_post_%d" % k, at(a, 0.92, 2.94), at(a, 0.92, canopy_z(0.92) - 0.02), 0.07, segs=10)
    for s in (-1, 1):
        S.bamboo("canopy_arm_%d_%d" % (k, s > 0), at(a, 0.92, 3.1), at(a + s * 0.3, BEAM_R, BEAM_Z), 0.04, segs=8)
# thatch in three overlapping skirts, each a closed shell with a ragged row of blades along its foot
TH = 0.1
LAY = [(0.05, 1.05, 0.10), (0.75, 1.72, 0.05), (1.4, EDGE_R, 0.0)]
for k, (r0, r1, up) in enumerate(LAY):
    z0, z1 = canopy_z(r0) + up, canopy_z(r1) + up
    flat_edges(ring("thatch_skirt_%d" % k, "thatch", [(r0, z0), (r1, z1), (r1, z1 + TH), (r0, z0 + TH)], 48, 1.4,
                    round(r1 * TAU / 0.7)))


def fringe(name, r, z_top, drop, seed, dense=0.62):
    rr = random.Random(seed)
    a, k = 0.0, 0
    while a < TAU - 0.02:
        w = 0.07 + 0.06 * rr.random()
        d = drop * (0.6 + 0.5 * rr.random())
        lean = (rr.random() - 0.5) * 0.04
        out = 0.03 + 0.05 * rr.random()
        S.prism("%s_%03d" % (name, k), [(-w / 2, 0), (w / 2, 0), (w * 0.14 + lean, -d), (-w * 0.14 + lean, -d)], -0.012, 0.012,
                "thatch", tile=0.35, matrix=Matrix.Translation(at(a, r, z_top)) @ Matrix.Rotation(a, 4, "Z") @
                Matrix.Rotation(-math.atan2(out, d) * 1.2, 4, "X"))
        a += w * dense / r
        k += 1


fringe("fringe_a", EDGE_R + 0.01, EDGE_Z + 0.09, 0.28, 1)
fringe("fringe_b", EDGE_R - 0.06, EDGE_Z + 0.03, 0.26, 2, 0.8)
fringe("fringe_c", 1.73, canopy_z(1.72) + 0.13, 0.26, 3, 0.8)
fringe("fringe_d", 1.06, canopy_z(1.05) + 0.18, 0.26, 4, 0.8)

# ---- eight glass-float lanterns under the canopy, either side of the totems' faces ----
for k in range(8):
    a = TAU * (k + 0.5) / 8
    c = at(a, 1.72, 2.92)
    S.ellipsoid("lamp_float_%d" % k, c, (0.1, 0.1, 0.105), "lamp_glow", segs=20, rings=10)
    for j, dz in enumerate((-0.06, 0.0, 0.06)):
        S.torus("lamp_net_%d_r%d" % (k, j), math.sqrt(0.104 ** 2 - dz ** 2), 0.006, "rope",
                Matrix.Translation(c + Vector((0, 0, dz))), segs_R=20, segs_r=5)
    for j in range(3):
        S.torus("lamp_net_%d_h%d" % (k, j), 0.108, 0.006, "rope", Matrix.Translation(c) @
                Matrix.Rotation(math.radians(30 + 60 * j), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"), segs_R=20, segs_r=5)
    S.bamboo("lamp_rope_%d" % k, c + Vector((0, 0, 0.1)), at(a, 1.72, canopy_z(1.72) + 0.02), 0.008, material="rope",
             node=0.08, segs=5)
for k in range(4):  # four lights do for the eight: one between each pair
    mark("lamp_%d" % k, TAU * (k + 0.5) / 4, 1.72, 2.45)
for k in range(8):
    mark("place_hang_%d" % k, TAU * k / 8, 1.9, 3.43)

S.export(os.path.join(HERE, "round_bar.blend"), os.path.join(ROOT, "models", "round_bar.glb"), images=False)
