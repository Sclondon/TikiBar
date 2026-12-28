# The hologram jukebox that crowns the bottle tower: a round drum of carved dark wood, the same from all four sides. Each
# side has a woven speaker under an arch of two glowing tubes; a small carved mask stands between each pair; a bamboo ring
# lashed with rope, then a deck carved like an open flower round the projector's glowing plate.
#   blender -b --factory-startup --python tools/build_jukebox_carved.py
# Saves tools/jukebox_carved.blend, exports models/jukebox_carved.glb. Foot at the origin, within r 0.56, body under 0.4 m.
# The empty `hologram` (0, 0, 0.4) is where a hologram's feet go: clear for 0.8 m up and 0.9 m across, as before.
# Pictures: textures/jukebox.png (1024 x 512) and textures/jukebox_normal.png (512 x 256).
# Materials: juke_body (wood, bamboo, brass, weave), and three to colour with a mood, painted in greys so any tint works:
#   juke_tubes, juke_plate (the projector's plate) and juke_beam (added light, fading upward).
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from carve import Log, Frame, curve, smooth01, FAR
from totem_skin import Skin, sample, noise, blur, col, mix
from totem_designs import nose, brows, mouth, eye
from relief import lay_relief

TAU = math.tau
W, H = 1024, 512
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sheet = np.zeros((H, W, 3), np.float32)
bumps = np.zeros((H, W, 3), np.float32)
bumps[..., 2] = 1

# ---- the turned shape, foot to the plate's rim: (radius, height)
TURN = [(.545, 0), (.556, .012), (.556, .040), (.535, .052), (.492, .058), (.484, .070), (.484, .245), (.478, .258),
        (.462, .272), (.440, .286), (.405, .302), (.350, .322), (.296, .336), (.285, .338)]
line = np.array([p for a, b in zip(TURN[:-1], TURN[1:]) for p in
                 (np.array(a) + (np.array(b) - np.array(a)) * t for t in np.linspace(0, 1, 9)[:-1])] + [TURN[-1]])
run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
LONG = run[-1]
R0 = .484


def along(z):
    """How far along the turned line the drum's wall is at height z."""
    return np.interp(z, [.070, .245], [run[5 * 8], run[6 * 8]])


FOLD = math.pi / 4  # the carving repeats every quarter, each quarter a mirror of itself about its middle


class Drum(Skin):
    """The carving wrapped on the turned line instead of an upright log, evened so its quarters join."""

    def points(self, R):
        s = self.log.z
        r, z = np.interp(s, run, line[:, 0]), np.interp(s, run, line[:, 1])
        dr, dz = np.gradient(blur(r[:, None].repeat(4, 1), 3, 0)[:, 0]), np.gradient(blur(z[:, None].repeat(4, 1), 3, 0)[:, 0])
        k = np.hypot(dr, dz) + 1e-9
        d = R - self.log.r0
        rr = r[:, None] + d * (dz / k)[:, None]
        zz = z[:, None] - d * (dr / k)[:, None]
        a, c = np.sin(self.th)[None], np.cos(self.th)[None]
        return np.stack([rr * a, -rr * c, zz], -1)


def quartered(a):
    """Each half quarter near a join is blended with its neighbour's, so one quarter can be laid four times."""
    n = a.shape[1]
    q = n // 4
    th = (np.arange(n) + .5) / n * TAU - math.pi
    f = np.abs(((th + FOLD) % (2 * FOLD)) - FOLD)  # 0 mid quarter .. FOLD at a join
    k = .5 * smooth01((f - (FOLD - .16)) / .16)
    k = k.reshape((1, n) + (1,) * (a.ndim - 2))
    left = ((th + FOLD) % (2 * FOLD)) < FOLD
    other = np.where(left.reshape(k.shape), np.roll(a, -q, 1), np.roll(a, q, 1))
    return a * (1 - k) + other * k


L = Log(LONG, R0, cols=2048, step=.0011)
true_th = L.th.copy()
L.th = np.abs(((true_th + FOLD) % (2 * FOLD)) - FOLD).astype(np.float32)
w0, w1 = along(.070), along(.245)
f = L.frame(w0, 1, -w0, LONG - w0)
wall = w1 - w0
# foot: a row of small points
f.up(np.maximum(np.abs(((f.th / FOLD * 6) % 1) - .5) * 2 * .031 - (.034 - (f.v + w0 - .018)) * .9, .018 - f.v - w0), .0, .006, .006)
# the arch: the wall is cut back inside it, with a raised rim outside the tubes
ARCH = (.228, .176)   # half width, height
FOOT = .000
arch = np.where(f.v < FOOT, np.maximum(f.u - ARCH[0], FOOT - f.v),
                (np.hypot(f.u / ARCH[0], (f.v - FOOT) / ARCH[1]) - 1) * ARCH[1] * .95)
f.up(np.abs(arch + .002) - .012, .0, .012, .010)
f.down(np.maximum(arch + .010, FOOT + .004 - f.v), -.014, 6)
# the mask between two arches
m = L.frame(along(.196), .245, -.62, .30)
m.u = (R0 * FOLD) / .245 - m.u
m.th = FOLD - m.th
m.down(m.blob([(.05, -.02), (.10, .08), (.24, .13), (.40, .10), (.45, 0), (.38, -.10), (.24, -.12), (.10, -.10)]), -.05, 2.5)
eye(m, [(.075, -.03), (.14, .055), (.25, .088), (.37, .06), (.43, -.02), (.32, -.075), (.18, -.08)], .03, .09)
brows(m, [(0, .10, .035), (.06, .125, .042), (.17, .195, .052), (.30, .205, .054), (.42, .13, .046), (.50, -.02, .03)], .10)
di = mouth(m, [(0, -.35), (.14, -.335), (.27, -.31), (.36, -.36), (.38, -.45), (.30, -.545), (.15, -.535), (0, -.525)], .05, .10, .04, .04)
m.tooth_row(di, True, -.60, .115, .20, .0, .05, .30, gap=.008)
nose(m, .10, -.30, .05, .16, .17, .065)
# the deck: petals round the plate, over a ring of smaller ones
d = L.frame(run[9 * 8], 1, 0, .2)
long = LONG - run[9 * 8]
for n, a0, a1, lv, ph in ((3, .012, long - .035, .0, 0.), (3, .012, long - .010, .004, .5)):
    x = np.abs(((d.th / FOLD * n + ph + .5) % 1.0) - .5) / n * FOLD * (R0 - d.v * 1.35)
    hw = FOLD / n / 2 * (R0 - d.v * 1.35)
    t = np.clip((d.v - a0) / .05, 0, 1)
    p = np.maximum(x - hw * .96 * np.sqrt(np.clip(t, 0, 1)), np.maximum(a0 - d.v, d.v - a1))
    d.over(p, lv, .011, .016)
    d.cut(np.where(p < -.004, x, FAR), .005, .006)

S = Drum(L, 41, limit=9, droop=0)
S.fine = quartered(S.fine)
S.R = quartered(S.R)
S.crack = quartered(S.crack)
S.grain = quartered(S.grain)
S.plain = S.fine
S.P = S.points(S.R)
C = quartered(S.colour((1.12, 1.06, 1.02)))
rows, cols = S.R.shape

# ---- the wood's block: 512 x 512, across = a quarter turn, up = along the turned line
B, PAD = 512, 6
y, x = np.mgrid[0:B, 0:B].astype(np.float32)
sr = (y + .5 - PAD) / (B - 2 * PAD) * rows - .5
sc = ((x + .5 - PAD) / (B - 2 * PAD) - .5) * cols / 4 + cols / 2 - .5
sheet[:B, :B] = sample(np.stack([blur(C[..., j], .5, .8) for j in range(3)], -1), sr, sc)
want_wood = sample(S.normals(), sr, sc)


# ---- the other blocks, from the bar's own pictures so it belongs with the rest
def from_picture(name, w, h, rep=(1, 1), turn=False):
    im = bpy.data.images.load(os.path.join(ROOT, "textures", name + ".png"))
    a = np.zeros(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[..., :3]
    if turn:
        a = a.transpose(1, 0, 2)
    bpy.data.images.remove(im)
    k = np.maximum(1, np.array(a.shape[:2]) * np.array((rep[1] / h, rep[0] / w)))
    a = np.stack([blur(a[..., j], k[0] * .4, k[1] * .4) for j in range(3)], -1)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    yy = ((yy + .5) / h * rep[1] % 1) * a.shape[0] - .5
    return sample(a, yy, (xx + .5) / w * rep[0] * a.shape[1] - .5)


BLOCK = {"weave": (512, 256, 256, 256), "bamboo": (768, 256, 256, 256), "brass": (512, 128, 256, 128),
         "rope": (768, 128, 256, 128), "tube": (512, 64, 256, 64), "plate": (512, 0, 256, 64), "beam": (768, 0, 256, 128)}


def put(name, a):
    bx, by, bw, bh = BLOCK[name]
    sheet[by:by + bh, bx:bx + bw] = a


# speaker: a diamond basket weave, shaded down to dark at the arch's edge
gy, gx = np.mgrid[0:256, 0:256].astype(np.float32) / 256
p, q = (gx * 1.3 + gy) * 9, (gx * 1.3 - gy) * 9
over = (np.floor(p) + np.floor(q)) % 2 < 1
sp, sq = np.abs(p % 1 - .5) * 2, np.abs(q % 1 - .5) * 2
hump = np.where(over, (1 - sp ** 4) * (.62 + .38 * (1 - sq ** 2)), (1 - sq ** 4) * (.62 + .38 * (1 - sp ** 2)))
weave = mix(np.full((256, 256, 3), col("2c170b")), np.where(over[..., None], col("c79a57"), col("a8783d")), hump)
rim = np.hypot((gx - .5) * 2, gy)
put("weave", weave * (1 - .72 * smooth01((rim - .70) / .30))[..., None] * (.72 + .28 * smooth01(gy / .15))[..., None])
put("bamboo", from_picture("bamboo", 256, 256, turn=True))
# brass: the room it would mirror is painted on, or in this renderer it reads as more bamboo
yy = np.repeat(((np.arange(128) + .5) / 128)[:, None], 256, 1)
worn = from_picture("brass", 256, 128)
worn = worn.mean(-1) / worn.mean()
brass = mix(col("2e1a08")[None, None] * np.ones((128, 256, 3), np.float32), col("8a5a1c"), smooth01((yy - .12) / .22))
brass = mix(brass, col("d99a35"), smooth01((yy - .40) / .14))
brass = mix(brass, col("fff0b8"), np.exp(-((yy - .585) / .050) ** 2))
brass = mix(brass, col("5a3712"), smooth01((yy - .68) / .10) * .85)
brass = mix(brass, col("b67c2a"), np.exp(-((yy - .90) / .06) ** 2))
put("brass", np.clip(brass * (.55 + .45 * worn[..., None]), 0, 1))
put("rope", from_picture("rope", 256, 128, (2, 1)))
# greys to tint. A tube: a white-hot line along its outer side, deeper colour at its edges
t = np.abs((np.arange(64) + .5) / 64 - .5) * 2  # 0 the side that faces out, 1 the side by the wall
put("tube", np.repeat((.26 + .74 * np.exp(-(t / .36) ** 2))[:, None, None], 256, 1).repeat(3, 2))
# the plate, middle (foot of the block) to rim: a bright heart, then rings of light with dark between, ticked like a dial
r = (np.arange(64) + .5) / 64
g = .78 + .22 * np.exp(-(r / .34) ** 2)
for a in (.40, .60, .80):
    g = g * (1 - .50 * np.exp(-((r - a) / .022) ** 2))
g = np.repeat(g[:, None], 256, 1)
tick = np.abs((np.arange(256) + .5) / 256 * 8 % 1 - .5) * 2
g[(r > .83) & (r < .95)] *= .45 + .55 * (tick > .45)
put("plate", g[..., None].repeat(3, 2))
by, bx = np.mgrid[0:128, 0:256].astype(np.float32)
by, bx = (by + .5) / 128, (bx + .5) / 128 - 1  # up the beam 0..1, across it -1..1
wide = .60 + .30 * by
soft = np.exp(-(np.abs(bx) / wide) ** 3 * 1.8) * smooth01((1 - np.abs(bx)) / .12)
ray = .88 + .12 * np.cos(bx / wide * 9) * np.cos(bx / wide * 4 + .6)
put("beam", (soft * ray * (1 - smooth01(by)) ** 1.15 * smooth01(by / .05 + .35))[..., None].repeat(3, 2))


# ---------------------------------------------------------------- the parts
def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def uv_at(block, u, v, pad=3):
    bx, by, bw, bh = BLOCK[block]
    return ((bx + pad + u * (bw - 2 * pad)) / W, (by + pad + v * (bh - 2 * pad)) / H)


def grid(name, P, UV, material, wrap=False, smooth=True):
    """A sheet of points P[i][j], each square with the corner places UV(i, j) given per square's own corners."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    vs = [[bm.verts.new(p) for p in row] for row in P]
    n = len(P[0])
    for i in range(len(P) - 1):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n
            c = [(i, j, j), (i, k, j + 1), (i + 1, k, j + 1), (i + 1, j, j)]
            pts = []
            for (a, b, jj) in c:
                if vs[a][b] not in [q[0] for q in pts]:
                    pts.append((vs[a][b], UV(a, jj, i, j)))
            if len(pts) < 3:
                continue
            fc = bm.faces.new([q[0] for q in pts])
            fc.smooth = smooth
            for l, q in zip(fc.loops, pts):
                l[uvl].uv = q[1]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat(material))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def rod(name, path, radius, block, material, sides=8, closed=False, u_rep=1.0, up=None, v_of=None, ends=True):
    """A round bar along a path of points; v runs round it (v 0.5 = the side `up` points to), u along it."""
    n = len(path)
    pts = [Vector(p) for p in path]
    rings = []
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if closed or i else pts[0]
        b = pts[(i + 1) % n] if closed or i < n - 1 else pts[-1]
        t = (b - a).normalized()
        o = up(p) if up else Vector((0, 0, 1))
        o = (o - t * o.dot(t)).normalized()
        s = t.cross(o)
        rad = radius(i) if callable(radius) else radius
        rings.append([p + rad * (o * -math.cos(TAU * k / sides) + s * math.sin(TAU * k / sides)) for k in range(sides)])
    P = list(rings)
    if closed:
        P.append(rings[0])
    elif ends:
        P = [[pts[0]] * sides] + P + [[pts[-1]] * sides]
    m = len(P) - 1

    def UV(a, jj, i, j):
        u = (a / m * u_rep)
        base = math.floor((i + .5) / m * u_rep)
        return uv_at(block, min(max(u - base, 0), 1), jj / sides)
    if closed:  # share the first ring's corners
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        vs = [[bm.verts.new(p) for p in r_] for r_ in rings]
        for i in range(n):
            for j in range(sides):
                k, h = (j + 1) % sides, (i + 1) % n
                fc = bm.faces.new((vs[i][j], vs[i][k], vs[h][k], vs[h][j]))
                fc.smooth = True
                for l, (a, b) in zip(fc.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                    l[uvl].uv = UV(a, b, i, j)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat(material))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
    else:
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        vs = [[bm.verts.new(p) for p in r_] for r_ in rings]
        for i in range(n - 1):
            for j in range(sides):
                k = (j + 1) % sides
                fc = bm.faces.new((vs[i][j], vs[i][k], vs[i + 1][k], vs[i + 1][j]))
                fc.smooth = True
                for l, (a, b) in zip(fc.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                    l[uvl].uv = UV(a, b, i, j)
        for r_, u in ((vs[0][::-1], 0), (vs[-1], 1)):
            fc = bm.faces.new(r_)
            for l in fc.loops:
                l[uvl].uv = uv_at(block, u, .5)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat(material))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
    outward(o)
    return o


def outward(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


def around(a, r, z):
    return Vector((r * math.sin(a), -r * math.cos(a), z))


# the drum itself: a turned skin whose points stand where the carving does, closed underneath and under the plate
rows_at = sorted({int(round(np.interp(k, np.arange(len(TURN)), run[::8]) / LONG * (rows - 1))) for k in
                  (0, 1, 2, 3, 4, 5, 5.17, 5.34, 5.5, 5.67, 5.84, 6, 8, 10, 11.5, 13)})
SEC = 16  # squares to a quarter
P = []
smoothP = S.points(blur(S.fine, 6, 6))
for rr in rows_at:
    ring = []
    for j in range(SEC * 4):
        ci = ((j / SEC - .5) * cols / 4 + cols / 2 - .5) % cols
        ring.append(Vector(sample(smoothP[rr:rr + 2] if rr < rows - 1 else smoothP[rr - 1:rr + 1],
                                  np.array([0. if rr < rows - 1 else 1.]), np.array([ci]))[0]))
    P.append(ring)
P = [[Vector((0, 0, P[0][0].z))] * (SEC * 4)] + P + [[Vector((0, 0, P[-1][0].z))] * (SEC * 4)]


def wood_uv(a, jj, i, j):
    u = jj / SEC - j // SEC
    v = 0 if a == 0 else 1 if a == len(P) - 1 else rows_at[a - 1] / rows
    return ((PAD + u * (B - 2 * PAD)) / W, (PAD + v * (B - 2 * PAD)) / H)


def fan_grid(name, P, UV, material):
    """Like grid, but the first and last rows are single points."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    n = len(P[0])
    rows_ = [[bm.verts.new(P[0][0])] * n] + [[bm.verts.new(p) for p in r_] for r_ in P[1:-1]] + [[bm.verts.new(P[-1][0])] * n]
    for i in range(len(P) - 1):
        for j in range(n):
            k = (j + 1) % n
            c = [(rows_[i][j], i, j), (rows_[i][k], i, j + 1), (rows_[i + 1][k], i + 1, j + 1), (rows_[i + 1][j], i + 1, j)]
            if i == 0:
                c = c[1:]
            elif i == len(P) - 2:
                c = c[:3]
            tris = [c] if len(c) == 3 else ([c[:3], [c[0], c[2], c[3]]] if (j % SEC) < SEC / 2 else [c[:2] + [c[3]], c[1:]])
            for t3 in tris:
                fc = bm.faces.new([q[0] for q in t3])
                fc.smooth = True
                for l, q in zip(fc.loops, t3):
                    l[uvl].uv = UV(q[1], q[2], i, j)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat(material))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    outward(o)
    return o


drum = fan_grid("drum", P, wood_uv, "juke_body")
# the relief wants only the front quarter, or the other three would overwrite it with their own way of facing
front = drum.copy()
front.data = drum.data.copy()
bpy.context.scene.collection.objects.link(front)
n = len(front.data.loops)
uv = np.zeros(n * 2, np.float32)
front.data.uv_layers[0].data.foreach_get("uv", uv)
uv = uv.reshape(n, 2)
for poly in front.data.polygons:
    c = poly.center
    if not (-c.y > abs(c.x)):
        for li in poly.loop_indices:
            uv[li] = (.99, .99)
front.data.calc_tangents(uvmap="UVMap")
bumps[:B, :B] = lay_relief(front, want_wood, 0, 0, (W, H), uv=uv * (W, H))
bpy.data.objects.remove(front)

# the four fronts
WALL = R0 - .012
for k in range(4):
    turn = k * TAU / 4

    def on(u, z, out):
        return around(turn + u / R0, WALL + out, z)
    # woven speaker: a curved sheet that fills the arch, its foot hidden by the sill
    rowsz, colsu = 5, 9
    wv, hv = .165, .128
    pts, places = [], {}
    for i in range(rowsz):
        for j in range(colsu):
            a = math.pi * j / (colsu - 1)
            q = i / (rowsz - 1)
            places[(i, j)] = (-math.cos(a) * wv * q, math.sin(a) * hv * q)
    for i in range(rowsz):
        pts.append([on(places[(i, j)][0], .078 + places[(i, j)][1], .004 + .010 * (1 - (i / (rowsz - 1)) ** 2)) for j in range(colsu)])
    g = grid("speaker_%d" % k, pts[1:], lambda a, jj, i, j, pl=places: uv_at(
        "weave", .5 + pl[(a + 1, jj)][0] / wv / 2, pl[(a + 1, jj)][1] / hv), "juke_body")
    bm = bmesh.new()
    bm.from_mesh(g.data)
    uvl = bm.loops.layers.uv.active
    inner = list(bm.verts)[:colsu]
    hub = bm.verts.new(on(0, .078, .014))
    for j in range(colsu - 1):
        fc = bm.faces.new((hub, inner[j], inner[j + 1]))
        fc.smooth = True
        for l, c in zip(fc.loops, ((0, 0), places[(1, j)], places[(1, j + 1)])):
            l[uvl].uv = uv_at("weave", .5 + c[0] / wv / 2, c[1] / hv)
    want = Vector((math.sin(turn), -math.cos(turn), 0))
    bm.normal_update()
    for fc in bm.faces:
        if fc.normal.dot(want) < 0:
            fc.normal_flip()
    bm.to_mesh(g.data)
    bm.free()
    face = lambda p: Vector((p.x, p.y, 0)).normalized()
    # two glowing tubes, each standing in brass feet, and a brass rib between them
    for j, (a, b, rad) in enumerate(((.208, .160, .0165), (.170, .124, .0115))):
        path = [on(-a * math.cos(math.pi * i / 12), .084 + b * math.sin(math.pi * i / 12), .010) for i in range(13)]
        rod("tube_%d_%d" % (k, j), path, rad, "tube", "juke_tubes", sides=6, up=face)
        for s in (-1, 1):
            rod("ferrule_%d_%d_%d" % (k, j, s > 0), [on(s * a, .066, .010), on(s * a, .095, .010)],
                rad + .0058, "brass", "juke_body", sides=6, up=face)
    path = [on(-.189 * math.cos(math.pi * i / 12), .084 + .142 * math.sin(math.pi * i / 12), .006) for i in range(13)]
    rod("rib_%d" % k, path, .0055, "brass", "juke_body", sides=4, up=face)
    # the sill, and a brass shell where the arch is highest
    rod("sill_%d" % k, [on(-.232 + .464 * i / 4, .071, .012) for i in range(5)], .0125, "brass", "juke_body", sides=5, up=face)
    fan = []
    N_ = 11
    for i in range(N_):
        a = math.radians(-74 + 148 * i / (N_ - 1))
        rr = .046 if i % 2 else .038
        fan.append((rr * math.sin(a), rr * math.cos(a), .034 if i % 2 else .024))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    zc = .222
    hub = bm.verts.new(on(0, zc - .010, .034))
    hub_b = bm.verts.new(on(0, zc - .010, -.004))
    fr = [bm.verts.new(on(x_, zc + z_, o_)) for x_, z_, o_ in fan]
    bk = [bm.verts.new(on(x_ * .96, zc + z_ * .96, -.004)) for x_, z_, o_ in fan]
    faces = [((hub, fr[i], fr[i + 1]), (.2, .75, .45) if i % 2 else (.2, .45, .75)) for i in range(N_ - 1)]
    faces += [((fr[i], bk[i], bk[i + 1], fr[i + 1]), (.2, .1, .1, .2)) for i in range(N_ - 1)]
    faces += [((hub_b, bk[i + 1], bk[i]), (.1, .1, .1)) for i in range(N_ - 1)]
    faces += [((hub, hub_b, bk[0], fr[0]), (.2, .1, .1, .2)), ((hub, fr[-1], bk[-1], hub_b), (.2, .2, .1, .1))]
    for vs_, v_ in faces:
        fc = bm.faces.new(vs_)
        for q, l in enumerate(fc.loops):
            l[uvl].uv = uv_at("brass", .1 + .2 * q, v_[q])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("shell_%d" % k)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat("juke_body"))
    o = bpy.data.objects.new("shell_%d" % k, me)
    bpy.context.scene.collection.objects.link(o)
    outward(o)


def hoop(name, r, z, rad, block, n, sides, u_rep):
    rod(name, [around(TAU * i / n, r, z) for i in range(n)], rad, block, "juke_body", sides=sides, closed=True, u_rep=u_rep,
        up=lambda p: (Vector((p.x, p.y, 0)).normalized() + Vector((0, 0, .8))).normalized())


hoop("hoop_foot", .538, .050, .011, "brass", 36, 5, 6)
# the bamboo ring: joints swell a little
NB = 40
rod("bamboo_ring", [around(TAU * i / NB, .466, .283) for i in range(NB)], lambda i: .0240 if i % 5 == 0 else .0205, "bamboo", "juke_body",
    sides=7, closed=True, u_rep=8, up=lambda p: (Vector((p.x, p.y, 0)).normalized() + Vector((0, 0, .5))).normalized())
for k in range(8):  # rope lashings: three turns each, over the masks and either side of the shells
    a = TAU * (k + .5) / 8
    rod("lash_%d" % k, [around(a + q, .466, .283) for q in (-.050, -.046, 0, .046, .050)], lambda i: .024 if i in (0, 4) else .0275, "rope",
        "juke_body", sides=7, ends=True, up=lambda p: Vector((p.x, p.y, 0)).normalized())
hoop("hoop_plate", .283, .346, .017, "brass", 36, 7, 6)

# the projector's plate: a shallow glowing lens (closed underneath)
NP = 24
prof = [(.272, .350), (.225, .366), (.12, .376)]
PL = [[Vector((0, 0, .345))] * NP] + [[around(TAU * j / NP, r_, z_) for j in range(NP)] for r_, z_ in prof] + [[Vector((0, 0, .380))] * NP]
SEC_OLD, SEC = SEC, 6
RAD = [1, 1, .86, .46, 0]
fan_grid("plate", PL, lambda a, jj, i, j: uv_at("plate", jj / 6 - j // 6, RAD[a], 1), "juke_plate")
SEC = SEC_OLD
# the beam: one upright sheet with soft light painted on it. In the game its material turns it to the camera (billboard
# about the upright), so the light has no hard edge from any side.
BW, BZ0, BZ1 = .46, .352, 1.12
grid("beam", [[Vector((x_, 0, z_)) for x_ in (-BW, BW)] for z_ in (BZ0, BZ1)], lambda a, jj, i, j: uv_at("beam", jj, a, 1), "juke_beam")

e = bpy.data.objects.new("hologram", None)
e.location = (0, 0, .4)
bpy.context.scene.collection.objects.link(e)


def picture(name, a, data):
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    if data:
        im.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(a, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = os.path.join(ROOT, "textures", name + ".png")
    im.file_format = "PNG"
    im.save()
    print("WROTE", im.filepath_raw, w, h)
    return im


colour = picture("jukebox", sheet, False)
b = bumps.reshape(H // 2, 2, W // 2, 2, 3).mean((1, 3))
b /= np.linalg.norm(b, axis=-1, keepdims=True)
relief = picture("jukebox_normal", b * .5 + .5, True)

for name, tint, glow in (("juke_body", (1, 1, 1), 0), ("juke_tubes", (1, .50, .16), 1.6), ("juke_plate", (1, .72, .36), 1.6),
                         ("juke_beam", (1, .62, .28), .5)):
    m = mat(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED")
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = colour
    if name == "juke_body":
        nt.links.new(tx.outputs[0], bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value = .48
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = relief
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tn.outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], bs.inputs["Normal"])
        continue
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = 1
    nt.links.new(tx.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (*[v ** 2.2 for v in tint], 1)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[1].default_value = glow
    nt.links.new(mx.outputs[2], em.inputs[0])
    out = next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL")
    if name == "juke_beam":
        tr, ad = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(tr.outputs[0], ad.inputs[0])
        nt.links.new(em.outputs[0], ad.inputs[1])
        nt.links.new(ad.outputs[0], out.inputs[0])
    else:
        nt.links.new(em.outputs[0], out.inputs[0])

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "jukebox_carved.blend"))
groups = {}
for o in bpy.data.objects:
    if o.type == "MESH":
        groups.setdefault(o.data.materials[0].name, []).append(o)
for name, objs in groups.items():
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name
    bm = bmesh.new()
    bm.from_mesh(objs[0].data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(objs[0].data)
    bm.free()
    v = np.array([q.co for q in objs[0].data.vertices])
    print("JUKEBOX", name, "triangles", sum(len(q.vertices) - 2 for q in objs[0].data.polygons), "reach",
          round(float(np.hypot(v[:, 0], v[:, 1]).max()), 3), "z", v[:, 2].min().round(3), v[:, 2].max().round(3))
bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", "jukebox_carved.glb"), export_format="GLB", export_yup=True,
                          export_tangents=True, export_image_format="NONE")
