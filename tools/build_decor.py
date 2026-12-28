# The room's loose things: palms in belly baskets, rattan stools, booths, lanterns, net floats, puffer fish lamps, nets,
# shells, a carved panel, floor mats, drum, rope, light pools.
#   blender -b --factory-startup --python tools/build_decor.py
# Saves tools/decor.blend, exports models/decor.glb. Each is an empty decor_<name> with its parts under it, foot (or
# hook, for hanging things) at the origin, front to -Y. decor_booth is built round the room's middle, toward -Y.
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S
from room_shapes import *
from bits_sheet import put, fold

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()
T, R = Matrix.Translation, Matrix.Rotation


def bit(o, cell, turn=False):
    return put(o, cell, turn)


def ball(name, c, rad, cell, mat="bits", segs=14, rings=8, squash=1.0):
    prof = [(math.sin(math.pi * i / rings) * rad, -math.cos(math.pi * i / rings) * rad * squash) for i in range(rings + 1)]
    prof[0], prof[-1] = (0, prof[0][1]), (0, prof[-1][1])
    return bit(S.lathe(name, prof, mat, segs=segs, matrix=T(c)), cell)


# ---- palms ----
def soft(v, lim):
    return lim * math.tanh(v / lim)


def palm(name, seed, tall):
    rnd = random.Random(seed)
    prof = [(0, 0), (0.22, 0), (0.33, 0.1), (0.37, 0.24), (0.33, 0.38), (0.29, 0.45), (0.31, 0.5), (0.29, 0.52), (0.26, 0.5), (0.27, 0.42), (0, 0.4)]
    S.lathe("basket", prof, "wicker", segs=20, u_repeat=5, v_scale=2.2)
    S.torus("basket_rim", 0.3, 0.02, "rope", T((0, 0, 0.505)), segs_R=20, segs_r=5, u_repeat=16)
    for s in (-1, 1):
        tube("basket_handle", "rope", [(s * (0.33 + 0.1 * math.sin(math.pi * i / 6)), (i / 6 - 0.5) * 0.24, 0.4 + 0.13 * math.sin(math.pi * i / 6))
                                       for i in range(7)], 0.017, sides=5, v_rep=6)
    b = Blades()

    def bound(p):  # clear of the camera's way (-Y) and of the wall (+Y)
        y = soft(p.y, 0.95) if p.y < 0 else soft(p.y, 0.55)
        return Vector((soft(p.x, 1.5), y, p.z))

    stems = 6
    for s in range(stems):
        sa = TAU * (s + rnd.random() * 0.5) / stems
        h = tall * (0.38 + 0.3 * rnd.random())
        foot = Vector((math.cos(sa) * 0.1, math.sin(sa) * 0.1, 0.4))
        head = Vector((math.cos(sa) * 0.26, math.sin(sa) * 0.2, h))
        mid = foot.lerp(head, 0.5) + Vector((math.cos(sa), math.sin(sa), 0)) * 0.03
        tube("stem", "bamboo", [foot, mid, head], [0.022, 0.018, 0.013], sides=5, v_rep=3)
        for q in range(3):
            fa = sa + (q - 1) * 0.95 + rnd.uniform(-0.25, 0.25)
            way = Vector((math.cos(fa), math.sin(fa), 0))
            L = tall * rnd.uniform(0.42, 0.6)
            up = rnd.uniform(0.75, 1.15) if q != 1 else rnd.uniform(1.0, 1.5)
            seg = 9
            rach = []
            for i in range(seg + 1):
                t = i / seg
                rach.append(bound(head + way * L * (t * 0.95) + Vector((0, 0, 1)) * L * (up * t - (0.62 + up * 0.55) * t * t)))
            tube("rachis", "leaves", rach, [0.011 * (1 - 0.8 * i / seg) + 0.002 for i in range(seg + 1)], sides=3)
            for l in bpy.data.objects[-1:]:
                pass
            pairs = 17
            for i in range(pairs):
                t = 0.13 + 0.87 * i / (pairs - 1)
                k = min(int(t * seg), seg - 1)
                p = rach[k].lerp(rach[k + 1], t * seg - k)
                d = (rach[k + 1] - rach[k]).normalized()
                side = d.cross(Vector((0, 0, 1)))
                side = side.normalized() if side.length > 0.05 else way.cross(Vector((0, 0, 1)))
                ll = L * 0.38 * math.sin(math.pi * (0.16 + 0.8 * t)) ** 0.7
                for s2 in (-1, 1):
                    o = (side * s2 * 0.82 + d * 0.55 + Vector((0, 0, 0.12))).normalized()
                    drop = Vector((0, 0, -1)) * ll
                    tip = p + o * ll + drop * rnd.uniform(0.25, 0.5)
                    b.add([p, bound(p + o * ll * 0.5 + drop * 0.05), bound(tip)], [0.02, 0.039, 0], d, 10 + rnd.randrange(6), 0.15, 1.0)
    b.make("fronds")
    # the rachises were made as leaves: lay them on a green strip
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith("rachis") and "laid" not in o:
            for l in o.data.uv_layers.active.data:
                l.uv = ((11.5 + (l.uv[0] - 0.5) * 0.4) / 16, 0.2 + 0.1 * min(l.uv[1], 4) / 4)
            o["laid"] = 1
    gather(name)


palm("decor_palm_a", 3, 2.5)
palm("decor_palm_b", 11, 2.05)

# ---- stool ----
S.lathe("seat", [(0, 0.7), (0.16, 0.7), (0.195, 0.72), (0.2, 0.75), (0.18, 0.785), (0.1, 0.8), (0, 0.8)], "wicker", segs=20, u_repeat=4, v_scale=2.4)
S.torus("seat_rim", 0.19, 0.018, "bamboo", T((0, 0, 0.7)), segs_R=20, segs_r=5, u_repeat=4)
for k in range(4):
    a = TAU * (k + 0.5) / 4
    tube("leg", "bamboo", [at(a, 0.23, 0), at(a, 0.19, 0.4), at(a, 0.165, 0.7)], 0.017, sides=5, v_rep=2)
    a2 = a + TAU / 4
    p, q = at(a, 0.195, 0.42), at(a2, 0.195, 0.42)
    tube("arch", "bamboo", [p.lerp(q, i / 5) + Vector((0, 0, 0.24 * math.sin(math.pi * i / 5))) for i in range(6)], 0.01, sides=4, v_rep=2)
    S.torus("lash", 0.024, 0.009, "rope", T(at(a, 0.196, 0.4)), segs_R=6, segs_r=3)
for z, r in ((0.24, 0.208), (0.41, 0.192)):
    S.torus("ring", r, 0.012, "bamboo", T((0, 0, z)), segs_R=16, segs_r=4, u_repeat=4)
gather("decor_stool")

# ---- one bay of the seating: it joins to the next at the totems with no seam ----
def bay_curve(n):
    """n + 1 points of the back line across one bay, evenly spaced, each with its way into the room; and the length."""
    half = [Vector((s, r, 0)) for s, r in BAY_LINE]
    ctrl = [Vector((-p.x, p.y, 0)) for p in reversed(half)] + half[1:]
    ctrl = [Vector((2 * ctrl[0].x - ctrl[1].x, ctrl[1].y, 0))] + ctrl + [Vector((2 * ctrl[-1].x - ctrl[-2].x, ctrl[-2].y, 0))]
    fine = []
    for i in range(1, len(ctrl) - 2):
        p0, p1, p2, p3 = ctrl[i - 1:i + 3]
        for k in range(24):
            t = k / 24
            fine.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    fine.append(ctrl[-2])
    fine = [at(p.x / 8.8, p.y, 0) for p in fine]
    d = [0.0]
    for a, b in zip(fine, fine[1:]):
        d.append(d[-1] + (b - a).length)
    pts, k = [], 0
    for i in range(n + 1):
        want = d[-1] * i / n
        while k < len(d) - 2 and d[k + 1] < want:
            k += 1
        pts.append(fine[k].lerp(fine[k + 1], (want - d[k]) / max(d[k + 1] - d[k], 1e-9)))
    ways = []
    for i in range(n + 1):
        t = pts[min(i + 1, n)] - pts[max(i - 1, 0)]
        if i in (0, n):  # at a join the line runs square across, so both bays agree
            t = Matrix.Rotation((-1 if i == 0 else 1) * BAY / 2, 3, "Z") @ Vector((1, 0, 0))
        w = Vector((-t.y, t.x, 0)).normalized()
        ways.append(w if w.dot(-pts[i]) > 0 or abs(w.dot(pts[i].normalized())) < 0.4 and w.dot(Vector((0, 1, 0))) > 0 else -w)
    return pts, ways, d[-1]


def tall(p):
    """How high the back is: high round the table, low in front of the totem."""
    t = min(max((p.length - 8.1) / 1.05, 0), 1)
    return 0.72 + 0.62 * t * t * (3 - 2 * t)


def run(name, material, n, prof, tile, repeats=None, smooth=True, shape=None, hidden=()):
    """An outline of (distance into the room, height) carried along the bay. prof(back height) gives it, closed; its
    pattern runs along the curve by true length, a whole number of times to a bay, so it meets itself at the joins. hidden: sides of the outline nobody can see, left out."""
    pts, ways, L = bay_curve(n)
    rep = repeats or max(1, round(L / tile))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    rows, mids = [], []
    for i in range(n + 1):
        out = prof(tall(pts[i]))
        if shape:
            out = shape(out, L * i / n)
        rows.append([bm.verts.new(pts[i] + ways[i] * d + Vector((0, 0, z))) for d, z in out])
        mids.append(sum((v.co for v in rows[-1]), Vector()) / len(out))
        if i == n // 2:
            ref = out
    m = len(rows[0])
    d = [0.0]
    for k in range(m):
        p, q = ref[k], ref[(k + 1) % m]
        d.append(d[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
    for i in range(n):
        for k in range(m):
            j = (k + 1) % m
            f = bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][j], rows[i][j]))
            for l, (u, v) in zip(f.loops, ((i, d[k]), (i + 1, d[k]), (i + 1, d[k + 1]), (i, d[k + 1]))):
                l[uv].uv = (u / n * rep, v / tile)
    # wound one way all along: outward, judged by the whole skin
    out = 0.0
    for f in bm.faces:
        f.normal_update()
    bm.faces.ensure_lookup_table()
    for q, f in enumerate(bm.faces):
        out += f.normal.dot(f.calc_center_median() - (mids[q // m] + mids[q // m + 1]) / 2) * f.calc_area()
    if out < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.delete(bm, geom=[f for q, f in enumerate(list(bm.faces)) if q % m in hidden], context="FACES")
    return S._new_obj(name, bm, material, smooth=smooth)


def pleats(out, s, wide=0.2):
    """Stuffed upright channels: the front of the pad swells between its seams."""
    k = abs(math.sin(math.pi * s / wide)) ** 0.6
    return [(d + (0.055 * k - 0.03 if d > 0.12 else 0), z) for d, z in out]


pts, ways, LENGTH = bay_curve(64)
PLEAT = LENGTH / round(LENGTH / 0.28)
crisp(run("back_shell", "carved", 36, lambda h: [(-0.11, 0), (-0.11, h - 0.03), (-0.08, h), (0.05, h), (0.07, h - 0.03), (0.07, 0)], 0.8, hidden=(4, 5)))
run("back_pad", "fabric", round(LENGTH / PLEAT) * 4, lambda h: [(0.06, 0.46), (0.16, 0.47), (0.2, 0.52), (0.19, (h + 0.45) / 2), (0.17, h - 0.1), (0.12, h - 0.05), (0.06, h - 0.05)],
    0.62, shape=lambda o, s: pleats(o, s, PLEAT), hidden=(6,))
run("seat_pad", "fabric", 36, lambda h: [(0.08, 0.34), (0.5, 0.33), (0.555, 0.36), (0.575, 0.415), (0.555, 0.47), (0.49, 0.5), (0.2, 0.49), (0.08, 0.48)], 0.62, hidden=(6, 7))
poles = round(LENGTH / 0.095)
run("seat_front", "bamboo", poles * 2, lambda h: [(0.42, 0.03), (0.47, 0.03), (0.47, 0.335), (0.42, 0.335)], 0.35, repeats=round(poles / 2),
    shape=lambda o, s: [(d + (0.03 * abs(math.sin(math.pi * s * poles / LENGTH)) ** 0.5 if d > 0.45 else 0), z) for d, z in o], hidden=(0, 2, 3))
P2, W2, _ = bay_curve(48)
P3, W3, _ = bay_curve(30)
for nm, d, up, r, mt in (("top_rail", -0.02, 0.018, 0.045, "bamboo"), ("seat_rail", 0.49, None, 0.022, "bamboo"), ("foot_rail", 0.49, -1, 0.02, "bamboo")):
    line = [p + w * d + Vector((0, 0, tall(p) + up if up is not None and up > 0 else 0.33 if up is None else 0.03)) for p, w in zip(P3, W3)]
    line = [line[0] - (line[1] - line[0]) * 0.02] + line[1:-1] + [line[-1] + (line[-1] - line[-2]) * 0.02]
    tube(nm, mt, line, r, sides=5, u_rep=0.5, v_rep=26)
for i in range(4, 48, 8):
    p, w = P2[i], W2[i]
    a = math.atan2(w.y, w.x)
    S.torus("rail_lash", 0.05, 0.013, "rope", T(p + w * -0.02 + Vector((0, 0, tall(p) + 0.018))) @ R(a, 4, "Z") @ R(math.pi / 2, 4, "X"), segs_R=8, segs_r=4)
# the planter behind the low back, half at each end of the bay: soil, and small leaves along its rim
bm = bmesh.new()
uvl = bm.loops.layers.uv.verify()
for i in range(48):
    if min(P2[i].length, P2[i + 1].length) > 9.3:
        continue
    c = [P2[i] - W2[i] * 0.08, P2[i + 1] - W2[i + 1] * 0.08]
    e = [q.normalized() * (ROOM_R - 0.02) for q in c]
    f = bm.faces.new([bm.verts.new(Vector((q.x, q.y, NOOK_Z))) for q in (c[0], c[1], e[1], e[0])])
    for l in f.loops:
        l[uvl].uv = (l.vert.co.x / 0.5, l.vert.co.y / 0.5)
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
S._new_obj("soil", bm, "coconut", smooth=False)
b = Blades()
rnd = random.Random(21)
for i in list(range(0, 13)) + list(range(35, 48)):
    for q in range(3):
        p = P2[i].lerp(P2[i + 1], rnd.random())
        w = W2[i]
        foot = p - w * rnd.uniform(0.16, 0.34) + Vector((0, 0, NOOK_Z))
        lean = (w * rnd.uniform(-0.3, 1.0) + w.cross(Vector((0, 0, 1))) * rnd.uniform(-0.9, 0.9)).normalized()
        h = rnd.uniform(0.28, 0.5)
        b.add([foot, foot + lean * h * 0.35 + Vector((0, 0, h * 0.8)), foot + lean * h * 0.85 + Vector((0, 0, h * rnd.uniform(0.6, 0.95)))], [0.03, 0.055, 0],
              lean.cross(Vector((0, 0, 1))).normalized(), 10 + rnd.randrange(6), 0.1, 1.0)
b.make("planter_leaves")
C = at(0, TABLE_R, 0)
S.lathe("table_top", [(0, 0.7), (0.4, 0.7), (0.44, 0.715), (0.44, 0.745), (0.42, 0.755), (0, 0.755)], "koa", segs=24, matrix=T(C), u_repeat=3)
S.torus("table_rim", 0.44, 0.02, "bamboo", T(C + Vector((0, 0, 0.73))), segs_R=24, segs_r=6, u_repeat=9)
S.lathe("table_leg", [(0, 0), (0.25, 0), (0.26, 0.04), (0.12, 0.09), (0.07, 0.2), (0.1, 0.36), (0.07, 0.5), (0.1, 0.63), (0.2, 0.7), (0, 0.7)], "carved", segs=14, matrix=T(C),
        u_repeat=2)
bit(S.lathe("lamp_glow", [(0, 0.79), (0.05, 0.79), (0.075, 0.83), (0.085, 0.89), (0.075, 0.95), (0.05, 0.99), (0, 0.99)], "bits_glow", segs=14, matrix=T(C)), "lantern_barrel")
S.lathe("lamp_foot", [(0, 0.755), (0.07, 0.755), (0.06, 0.795), (0, 0.795)], "brass", segs=12, matrix=T(C))
S.lathe("lamp_cap", [(0, 0.985), (0.062, 0.985), (0.03, 1.02), (0, 1.03)], "brass", segs=12, matrix=T(C))
gather("decor_booth")

# ---- hanging things: hook at the origin, the thing below it on its rope ----
def rope(z, r=0.009):
    tube("rope", "rope", [(0, 0, 0.0), (0, 0, z)], r, sides=5, v_rep=abs(z) * 10)


def cap(z, r):
    S.lathe("cap", [(0, z - 0.02), (r, z - 0.02), (r * 0.7, z + 0.03), (0, z + 0.045)], "bamboo", segs=10, u_repeat=2, v_scale=4)


rope(-0.55)
ball("globe", (0, 0, -0.75), 0.2, "lantern_globe", "bits_glow", 18, 10)
cap(-0.565, 0.075)
gather("decor_globe")
rope(-0.7)
bit(S.lathe("barrel", [(0, -1.32), (0.13, -1.32), (0.19, -1.18), (0.205, -1.02), (0.19, -0.86), (0.13, -0.72), (0, -0.72)], "bits_glow", segs=16), "lantern_barrel")
for z, r in ((-1.33, 0.14), (-1.18, 0.2), (-0.86, 0.2), (-0.71, 0.14)):
    S.torus("hoop", r, 0.016, "bamboo", T((0, 0, z)), segs_R=16, segs_r=5, u_repeat=4)
gather("decor_barrel")
for name, lens in (("blue", 0.5), ("green", 0.9), ("red", 0.7), ("amber", 0.35)):
    rope(-lens, 0.011)
    rr = {"blue": 0.24, "green": 0.19, "red": 0.21, "amber": 0.16}[name]
    ball("float", (0, 0, -lens - rr), rr, "float_" + name, segs=16, rings=9)
    S.torus("float_knot", 0.035, 0.018, "rope", T((0, 0, -lens - 0.005)), segs_R=8, segs_r=5)
    gather("decor_float_" + name)
# puffer fish lamp, nose to -Y
rope(-0.5)
c = Vector((0, 0, -0.7))
body = ball("puffer", c, 0.19, "puffer", "bits_glow", 16, 10, 0.92)
for p in body.data.vertices:
    d = p.co - c
    if d.y < 0:
        p.co.y = c.y + d.y * (1.0 + 0.25 * max(0, 1 - (d.x ** 2 + d.z ** 2) / 0.012))
rnd = random.Random(5)
bm = bmesh.new()
uvl = bm.loops.layers.uv.verify()
n = 70
for i in range(n):  # spines, even over the body
    z = 1 - 2 * (i + 0.5) / n
    q = math.sqrt(1 - z * z)
    d = Vector((q * math.cos(i * 2.39996), q * math.sin(i * 2.39996), z))
    if d.y < -0.86:
        continue
    foot = c + Vector((d.x * 0.186, d.y * 0.186, d.z * 0.171))
    s1 = d.orthogonal().normalized()
    s2 = d.cross(s1)
    base = [bm.verts.new(foot + (s1 * math.cos(TAU * k / 3) + s2 * math.sin(TAU * k / 3)) * 0.013) for k in range(3)]
    tip = bm.verts.new(foot + d * 0.075 + Vector((0, 0.012, 0)))
    for k in range(3):
        f = bm.faces.new((base[k], base[(k + 1) % 3], tip))
        for l, t in zip(f.loops, ((0, 0.4), (1, 0.4), (0.5, 0.0))):
            l[uvl].uv = t
    bm.faces.new((base[2], base[1], base[0]))
bit(S._new_obj("spines", bm, "bits_glow", smooth=False), "puffer")
for s in (-1, 1):
    ball("eye", c + Vector((s * 0.115, -0.13, 0.055)), 0.036, "black", segs=10, rings=6)
    S.ellipsoid("fin", c + Vector((s * 0.205, 0.0, -0.02)), (0.07, 0.012, 0.05), "bits", segs=8, rings=5)
    bit(bpy.data.objects["fin" if s < 0 else "fin.001"], "shell_cream")
bit(S.ellipsoid("tail", c + Vector((0, 0.235, 0)), (0.012, 0.075, 0.065), "bits", segs=8, rings=5), "shell_cream")
bit(S.torus("mouth", 0.028, 0.012, "bits", T(c + Vector((0, -0.232, -0.01))) @ R(math.pi / 2, 4, "X"), segs_R=8, segs_r=5), "shell_pink")
gather("decor_puffer")

# ---- a draped net, hooks 2.2 m apart along X, hanging from the origin's height ----
b = Blades()
NX, NY = 15, 6
grid = []
for j in range(NY + 1):
    row = []
    for i in range(NX + 1):
        x = i / NX * 2 - 1
        sag = (1 - x * x) * (0.42 + 0.42 * j / NY) + 0.12 * j / NY * (1 + 0.3 * math.sin(i * 2.2))
        row.append(Vector((x * (1.1 - 0.05 * j), -0.05 - 0.1 * math.sin(math.pi * i / NX) * j / NY, -sag)))
    grid.append(row)
for j in range(NY + 1):
    for i in range(NX + 1):
        for (jj, ii) in ((j + 1, i + 1), (j + 1, i - 1)):
            if jj <= NY and 0 <= ii <= NX:
                p, q = grid[j][i], grid[jj][ii]
                b.add([p, p.lerp(q, 0.5), q], [0.024, 0.024, 0.024], (q - p).cross(Vector((0, 1, 0))).normalized(), 4, 0.45, 0.6)
b.make("net")
tube("net_edge", "rope", grid[0], 0.014, sides=5, v_rep=20)
gather("decor_net")

# ---- shells, flat on a wall behind them (+Y) ----
def shell(name, cell, wide):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    ribs, rows = 12, 4
    vs = []
    for j in range(rows + 1):
        t = j / rows
        line = []
        for i in range(ribs + 1):
            a = math.radians(-78 + 156 * i / ribs)
            rr = wide * (0.08 + 0.92 * t) * (1 + (0.025 if i % 2 else 0.0) * t)
            line.append(bm.verts.new((math.sin(a) * rr, -0.075 * math.sin(math.pi * (0.12 + 0.72 * t)) * math.cos(a * 0.8) - (0.009 if i % 2 else 0), math.cos(a) * rr)))
        vs.append(line)
    for j in range(rows):
        for i in range(ribs):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for l, t in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uvl].uv = (t[0] / ribs, t[1] / rows)
            f.normal_update()
            if f.normal.y > 0:
                f.normal_flip()
    bit(S._new_obj("shell", bm, "bits", smooth=False), cell)
    bit(S.ellipsoid("hinge", (0, -0.02, 0.005), (wide * 0.3, 0.025, wide * 0.1), "bits", segs=8, rings=5), cell)
    gather(name)


shell("decor_shell_pink", "shell_pink", 0.2)
shell("decor_shell_cream", "shell_cream", 0.15)

# ---- carved panel, its back to +Y ----
o = S.box("panel", (-0.36, -0.05, -0.72), (0.36, 0.0, 0.72), "bits", tile=1)
uvs = o.data.uv_layers.active.data
for p in o.data.polygons:
    for li in p.loop_indices:
        v = o.data.vertices[o.data.loops[li].vertex_index].co
        uvs[li].uv = (v.x + 0.36, v.z + 0.72) if abs(p.normal.y) > 0.5 else (0.01 if abs(p.normal.x) > 0.5 else v.x + 0.36, v.z + 0.72)
bit(o, "panel")
gather("decor_panel")

# ---- floor things ----
def mat(name, w, d, border):
    S.box("mat", (-w / 2, -d / 2, 0.0), (w / 2, d / 2, 0.014), "wicker", tile=0.9)
    S.box("mat_band", (-w / 2 + 0.12, -d / 2 + 0.12, 0.0), (w / 2 - 0.12, d / 2 - 0.12, 0.018), border, tile=0.8)
    S.box("mat_middle", (-w / 2 + 0.27, -d / 2 + 0.27, 0.0), (w / 2 - 0.27, d / 2 - 0.27, 0.022), "wicker", tile=0.6)
    b = Blades()
    r2 = random.Random(2)
    n = int(d / 0.035)
    for s in (-1, 1):
        for i in range(n):
            y = -d / 2 + d * (i + 0.5) / n
            L = r2.uniform(0.1, 0.17)
            b.add([Vector((s * w / 2, y, 0.012)), Vector((s * (w / 2 + L * 0.6), y + r2.uniform(-0.015, 0.015), 0.011)),
                   Vector((s * (w / 2 + L), y + r2.uniform(-0.03, 0.03), 0.006))], [0.02, 0.024, 0], Vector((0, 1, 0)), r2.randrange(10), 0.5, 1.0)
    b.make("fringe")
    gather(name)


mat("decor_mat", 2.6, 1.5, "fabric")
S.lathe("mat_round", [(0, 0), (0.95, 0), (0.95, 0.014), (0, 0.016)], "wicker", segs=36, u_repeat=10, v_scale=1.6)
S.torus("mat_edge", 0.95, 0.02, "rope", T((0, 0, 0.012)), segs_R=40, segs_r=4, u_repeat=40)
S.torus("mat_ring", 0.62, 0.014, "rope", T((0, 0, 0.014)), segs_R=32, segs_r=4, u_repeat=28)
gather("decor_mat_round")
bit(S.lathe("drum", [(0, 0), (0.2, 0), (0.26, 0.2), (0.25, 0.42), (0.21, 0.56), (0, 0.56)], "bits", segs=18), "drum_side")
bit(S.lathe("drum_skin", [(0, 0.55), (0.2, 0.55), (0.2, 0.575), (0, 0.58)], "bits", segs=18), "drum_skin")
for z, r in ((0.02, 0.21), (0.3, 0.262), (0.55, 0.215)):
    S.torus("drum_rope", r, 0.014, "rope", T((0, 0, z)), segs_R=18, segs_r=5, u_repeat=14)
gather("decor_drum")
turns = 4
n = 22 * turns
tube("coil", "rope", [((0.27 - 0.012 * (i // 22)) * math.cos(TAU * i / 22), (0.27 - 0.012 * (i // 22)) * math.sin(TAU * i / 22), 0.05 + 0.085 * i / 22)
                      for i in range(n)] + [(0.33, -0.18, 0.3), (0.4, -0.3, 0.12), (0.48, -0.42, 0.045), (0.62, -0.45, 0.045)], 0.05, sides=6, v_rep=52)
gather("decor_coil")
# a floor lantern to light the gap between booths
S.lathe("foot", [(0, 0), (0.17, 0), (0.18, 0.05), (0.13, 0.08), (0, 0.08)], "carved", segs=14, u_repeat=2)
bit(S.lathe("glow", [(0, 0.08), (0.13, 0.08), (0.17, 0.22), (0.175, 0.36), (0.16, 0.5), (0.12, 0.6), (0, 0.6)], "bits_glow", segs=16), "lantern_barrel")
for z, r in ((0.09, 0.14), (0.35, 0.178), (0.6, 0.125)):
    S.torus("hoop", r, 0.015, "bamboo", T((0, 0, z)), segs_R=16, segs_r=5, u_repeat=4)
S.lathe("lid", [(0, 0.6), (0.14, 0.6), (0.05, 0.67), (0, 0.68)], "bamboo", segs=12, u_repeat=2, v_scale=3)
gather("decor_floor_lantern")
# lamp light lying on something flat, 2 m across: added over it, so it needs no light
bm = bmesh.new()
uvl = bm.loops.layers.uv.verify()
f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
for l, t in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    l[uvl].uv = t
S._new_obj("pool", bm, "pool", smooth=False)
gather("decor_pool")
fold(bpy.data.objects, {"brass": "brass", "shadow": "black", "bone": "paper"})
S.export(os.path.join(HERE, "decor.blend"), os.path.join(ROOT, "models", "decor.glb"), join=False, images=False, light={
    # seen from 5 m at the nearest (the camera never leaves the bar): what a phone cannot show is left out
    "back_pad": .60, "seat_pad": .8, "rail_lash": .55, "top_rail": .7, "seat_rail": .6, "foot_rail": .6, "rachis": .5, "basket": .55, "basket_rim": .6,
    "basket_handle": .5, "stem": .6, "hoop": .55, "drum_rope": .5, "eye": .4, "puffer": .8, "coil": .6, "mat_edge": .6, "net": .7, "float_knot": .6})
for e in bpy.data.objects:
    if e.name.startswith("decor_"):
        print("TRIS", e.name, sum(len(p.vertices) - 2 for c in e.children for p in c.data.polygons))
