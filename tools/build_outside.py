# What is outside the portholes, for every mood, and the portholes' own glass and daylight. The camera is always 12 m or
# more from a porthole and sees past it, so everything stands in rings round the room (its middle is the origin):
#   models/outside_sea.glb   sky, sea, islands (with the sun), sun_glow, rain_fall     sunset and storm share it
#   models/outside_reef.glb  sky, reef, shafts_a, shafts_b                             (fish: tools/make_fish.gd)
#   models/windows.glb       glass (8 discs), daylight (light in the portholes and on the floor under them)
#   blender -b --factory-startup --python tools/build_outside.py
# Drawn unlit by shaders/outside.gdshader, so light and shade are in where each point reads its colour cell
# (textures/outside_bits.png: dark foot, light top). Point colours are numbers for that shader: red = how much it heaves
# with the sea, green = how much it sways, blue = when, alpha = how clear of haze it is.
# The sea and the reef's floor rise away from the room like a dish, so the horizon shows a third of the way up a porthole.
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room_shapes import at, TAU, HOLES, HOLE_R, HOLE_Z, ROOM_R

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
bpy.ops.wm.read_factory_settings(use_empty=True)
IN, FAR = 10.36, 48.0
SUN = Vector((-0.45, 0.35, 0.8)).normalized()


def mixf(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def cell(i, u, v):
    """A place in cell i of outside_bits: u, v in 0..1 (wrapped back and forth, kept off the edges)."""
    u = abs((u + 1) % 2 - 1)
    y, x = divmod(i, 8)
    return ((x + 0.04 + 0.92 * u) / 8, 1 - (y + 1) / 4 + (0.04 + 0.92 * max(0, min(1, v))) / 4)


class Part:
    def __init__(self):
        self.v, self.uv, self.c, self.f = [], [], [], []

    def p(self, co, uv, c=(0, 0, 0, 1)):
        self.v.append(tuple(co))
        self.uv.append(uv)
        self.c.append(c)
        return len(self.v) - 1

    def grid(self, rows, closed=False, out=None):
        """Faces over rows of points; `out` (a point) turns every face away from it."""
        for a, b in zip(rows, rows[1:]):
            n = len(a)
            for i in range(n if closed else n - 1):
                j = (i + 1) % n
                self.face((a[i], a[j], b[j], b[i]), out)

    def face(self, ids, out=None):
        if out is not None:
            p = [Vector(self.v[i]) for i in ids]
            n = (p[1] - p[0]).cross(p[2] - p[0])
            if n.dot(p[0] - out) < 0:
                ids = tuple(reversed(ids))
        self.f.append(ids)

    def tube(self, pts, radii, ci, sides=4, sway=0.0, phase=0.0, haze=1.0, u0=0.0, tall=None):
        """A tapering stem; its light and dark come from which way each side faces and how high it stands."""
        rows = []
        n = len(pts)
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            s = d.cross(Vector((0.3, 1, 0.1))).normalized()
            t = d.cross(s)
            row = []
            for k in range(sides):
                w = s * math.cos(TAU * k / sides) + t * math.sin(TAU * k / sides)
                lit = 0.5 + 0.5 * w.dot(SUN)
                hi = i / (n - 1) if tall is None else (p.z - tall[0]) / tall[1]
                row.append(self.p(p + w * radii[i], cell(ci, u0 + k / sides, 0.1 + 0.4 * hi + 0.5 * lit),
                                  (0, sway * (hi if tall is None else max(0, hi)), phase, haze)))
            rows.append(row)
        for a, b, p, q in zip(rows, rows[1:], pts, pts[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                self.face((a[i], a[j], b[j], b[i]), (p + q) / 2)
        if radii[-1] > 0.02:
            self.face(tuple(rows[-1]), pts[-2])

    def make(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        uv = me.uv_layers.new(name="UVMap")
        for l in me.loops:
            uv.data[l.index].uv = self.uv[l.vertex_index]
        ca = me.color_attributes.new("numbers", "FLOAT_COLOR", "POINT")
        for i, c in enumerate(self.c):
            ca.data[i].color = c
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = 0
        for p in me.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        m = bpy.data.materials.get("outside") or bpy.data.materials.new("outside")
        if not m.use_nodes:   # so the .blend shows its colours
            m.use_nodes = True
            t = m.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(os.path.join(ROOT, "textures", "outside_bits.png"))
            m.node_tree.links.new(t.outputs[0], next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0])
        me.materials.append(m)
        print("PART", name, "triangles", sum(len(f) - 2 for f in self.f))
        return o


def export(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", name + ".glb"), export_format="GLB", use_selection=True,
                              export_yup=True, export_normals=False, export_materials="NONE", export_vertex_color="ACTIVE")
    print("EXPORTED", name)


# ------------------------------------------------------------------ sky: a drum, its picture four times round
def sky(name):
    s = Part()
    rows = []
    for z, v in ((-6, 0.0), (3.0, 0.12), (4.4, 0.22), (6.4, 0.38), (9.0, 0.55), (13, 0.73), (20, 0.9), (32, 1.0)):
        rows.append([s.p(at(TAU * i / 48, FAR, z), (i / 48 * 4, v)) for i in range(49)])
    s.grid(rows)
    return s.make(name)


def sea_z(r):
    return 1.35 + 1.65 * ((r - IN) / (FAR - IN)) ** 0.8


# ------------------------------------------------------------------ sea
s = Part()
R = [IN, 10.8, 11.3, 11.9, 12.6, 13.4, 14.3, 15.3, 16.5, 18, 20, 22.5, 26, 30, 36, 42, FAR]
rows = []
for r in R:
    rows.append([s.p(at(TAU * i / 144, r, sea_z(r)), (i / 144 * 20, math.log(r / IN) * 4.2),
                     (mixf(1, 0.12, (r - 12) / 24), 0, 0, 1 - ((r - IN) / (FAR - IN)) ** 0.7)) for i in range(145)])
s.grid(rows)
sea = s.make("sea")

# ------------------------------------------------------------------ islands, palms, the sun
s = Part()
rnd = random.Random(12)


def palm(foot, tall, lean, phase, haze):
    top = foot + Vector((lean * math.cos(phase * 9), lean * math.sin(phase * 9), tall))
    pts = [foot.lerp(top, t) + Vector((0, 0, tall * 0.12 * math.sin(math.pi * t))) for t in (0, 0.25, 0.5, 0.75, 1)]
    s.tube(pts, [0.13, 0.1, 0.085, 0.075, 0.07], 2, 5, 0.5, phase, haze, tall=(foot.z, tall * 1.6))
    for k in range(11):
        a = TAU * (k + rnd.random() * 0.5) / 11
        out = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-math.sin(a), math.cos(a), 0))
        ln, up = rnd.uniform(1.0, 1.4), rnd.uniform(0.25, 0.75)
        mids, l, r = [], [], []
        for i in range(6):
            t = i / 5
            c = pts[-1] + out * ln * t + Vector((0, 0, up * t - 1.35 * up * t * t - 0.55 * t * t))
            w = 0.24 * math.sin(math.pi * min(1, 0.12 + t * 0.88)) + 0.01
            g = (0, 0.5 + 0.7 * t, phase + 0.1 * math.sin(k), haze)
            lit = 0.75 - 0.45 * t
            mids.append(s.p(c, cell(3, 0.5, lit), g))
            l.append(s.p(c - side * w - Vector((0, 0, w * 0.6)), cell(3, 0.0, lit - 0.25), g))
            r.append(s.p(c + side * w - Vector((0, 0, w * 0.6)), cell(3, 1.0, lit - 0.05), g))
        s.grid([l, mids])
        s.grid([mids, r])


def island(a, r, wide, tall, palms, seed, haze):
    c = at(a, r, sea_z(r) - 0.12)
    rn = random.Random(seed)
    off = Vector((seed * 3.1, 0, 0))
    rows = []
    for j in range(8):
        t = j / 7   # 0 rim, 1 top
        row = []
        for i in range(20):
            b = TAU * i / 20
            q = 1 - t
            w = wide / 2 * (q ** 0.7) * (1 + 0.3 * noise.noise(Vector((math.cos(b) * 1.4, math.sin(b) * 1.4, t)) + off))
            z = tall * (t ** 0.75) * (0.85 + 0.45 * noise.noise(Vector((math.cos(b) * 2, math.sin(b) * 2, t * 2)) + off)) if j else 0
            p = c + Matrix.Rotation(a, 3, "Z") @ Vector((math.cos(b) * w, math.sin(b) * w * 0.55, z))
            lit = 0.5 + 0.5 * Vector((math.cos(b), math.sin(b), 0.5)).normalized().dot(Matrix.Rotation(-a, 3, "Z") @ SUN)
            row.append(s.p(p, cell(4 if j < 2 else 1 if t > 0.45 else 0, i / 3.0, 0.15 + 0.75 * lit * (0.5 + 0.5 * t)), (0, 0, 0, haze)))
        rows.append(row)
    s.grid(rows, True, c)
    for k in range(palms):
        b, w = rn.uniform(-1, 1), wide * 0.3
        foot = c + Matrix.Rotation(a, 3, "Z") @ Vector((b * w, -0.2, tall * (0.35 + 0.5 * (1 - abs(b)))))
        palm(foot, rn.uniform(1.5, 2.5), rn.uniform(0.2, 0.8), rn.random(), haze)


# (from the opening view the left porthole looks at the sun, the right one at the first island)
D = math.radians
for args in ((D(164), 29, 5.4, 1.1, 4, 3, 0.8), (D(26), 26, 4.2, 0.9, 3, 5, 0.85), (D(292), 31, 6.5, 1.5, 4, 8, 0.75),
             (D(108), 34, 7.0, 1.3, 5, 11, 0.7), (D(338), 27, 3.4, 0.7, 2, 14, 0.85), (D(68), 24, 2.6, 0.5, 1, 17, 0.9),
             (D(245), 28, 3.4, 0.8, 2, 21, 0.8)):
    island(*args)
for a, w, h, seed in ((140, 17, 2.4, 31), (182, 13, 1.7, 32), (222, 15, 2.1, 33), (265, 20, 2.8, 34), (315, 16, 2.0, 35),
                      (5, 19, 2.6, 36), (50, 14, 1.8, 37), (88, 18, 2.5, 38)):
    island(D(a), 43, w, h, 0, seed, 0.28)
sun_at = at(D(195.5), 46.8, 4.35)
n = Vector((sun_at.x, sun_at.y, 0)).normalized()
side = Vector((-n.y, n.x, 0))
islands = s.make("islands")

s = Part()   # the sun: a clean disc (read from the glow's bright middle), its haze, and its path on the water
for _ in range(2):   # added twice, so it is nearly white
    s.face(tuple(s.p(sun_at + side * math.cos(TAU * i / 28) * 1.25 + Vector((0, 0, math.sin(TAU * i / 28) * 1.25)),
                     (0.5 + 0.03 * math.cos(TAU * i / 28), 0.5 + 0.03 * math.sin(TAU * i / 28))) for i in range(28)), sun_at * 2)
c, w = sun_at - n * 0.6 + Vector((0, 0, 0.2)), 7.5
s.grid([[s.p(c + side * x * w + Vector((0, 0, z * w)), ((x + 1) / 2, (z + 1) / 2)) for x in (-1, 1)] for z in (-1, 1)])
rows = []   # its path on the water, as a long glow lying on the dish
for i in range(9):
    r = mixf(12, 46, i / 8)
    rows.append([s.p(at(D(195.5), r, sea_z(r) + 0.1) + side * x * (0.5 + 0.035 * r), ((x + 1) / 2, 0.5 + 0.49 * (1 - i / 8)),
                     (mixf(1, 0.12, (r - 12) / 24), 0, 0, 1)) for x in (-1, 1)])
s.grid(rows)
sun_glow = s.make("sun_glow")

s = Part()   # rain falling just outside, slanting
rows = [[s.p(at(TAU * i / 40, 11.3, z), (i / 40 * 26 + z * 0.045, z / 5.5)) for i in range(41)] for z in (0.5, 6.0)]
s.grid(rows)
rain = s.make("rain_fall")
sea_parts = [sky("sky"), sea, islands, sun_glow, rain]
export("outside_sea", sea_parts)

# ------------------------------------------------------------------ the reef
s = Part()
rnd = random.Random(77)


def floor_z(a, r):
    p = Vector((math.cos(a) * r * 0.32, math.sin(a) * r * 0.32, 0))
    return 1.2 + 1.1 * min(1, (r - IN) / 15) + 0.5 * noise.noise(p) + 0.25 * noise.noise(p * 2.7)


def hazy(r):
    return mixf(1.0, 0.2, (r - 13) / 16)


rows = []
for r in (IN, 11.2, 12.2, 13.4, 15, 17, 19.5, 22.5, 26, 30):
    rows.append([s.p(at(TAU * i / 96, r, floor_z(TAU * i / 96, r)), cell(12, i * 0.37, 0.35 + 1.1 * noise.noise(Vector((i * 0.4, r, 3)))),
                     (0, 0, 0, hazy(r))) for i in range(97)])
s.grid(rows)


def dome(a, r, wide, tall, ci, seg=12, rings=5, lump=0.25):
    c = at(a, r, floor_z(a, r) - 0.15 * tall)
    off = Vector((rnd.random() * 50, 0, 0))
    rows = []
    for j in range(rings + 1):
        e = math.pi / 2 * j / rings
        row = []
        for i in range(seg):
            b = TAU * i / seg
            d = Vector((math.cos(b) * math.cos(e), math.sin(b) * math.cos(e), math.sin(e)))
            k = 1 + lump * 2 * noise.noise(d * 1.6 + off)
            lit = 0.5 + 0.5 * d.dot(Vector((0, 0, 1)))
            row.append(s.p(c + Vector((d.x * wide / 2, d.y * wide / 2, d.z * tall)) * k, cell(ci, i / 2.0 + j * 0.3, lit * 0.95), (0, 0, 0, hazy(r))))
        rows.append(row)
    s.grid(rows, True, c)


def branches(a, r, tall, ci, flat=False):
    foot = at(a, r, floor_z(a, r) - 0.1)
    span = (foot.z, tall)
    turn = Matrix.Rotation(a, 3, "Z")

    def grow(p, d, ln, rad, depth):
        q = p + d * ln
        s.tube([p, p.lerp(q, 0.55) + Vector((0, 0, ln * 0.05)), q], [rad, rad * 0.8, rad * 0.62], ci, 4, 0, 0, hazy(r), rnd.random(), span)
        if depth:
            for _ in range(2 if depth < 2 or rnd.random() < 0.6 else 3):
                e = d + turn @ Vector((rnd.uniform(-0.75, 0.75), rnd.uniform(-0.75, 0.75) * (0.12 if flat else 1), rnd.uniform(0.0, 0.5)))
                grow(q, e.normalized(), ln * rnd.uniform(0.62, 0.85), rad * 0.66, depth - 1)

    for k in range(5 if flat else 4):
        x = (k - 2) * 0.45 if flat else rnd.uniform(-0.8, 0.8)
        grow(foot, (turn @ Vector((x, 0 if flat else rnd.uniform(-0.8, 0.8), 1))).normalized(), tall * rnd.uniform(0.3, 0.4), 0.05 + tall * 0.05, 2)


def sponges(a, r, tall, ci):
    for _ in range(5):
        p = at(a + rnd.uniform(-0.35, 0.35) / r, r + rnd.uniform(-0.3, 0.3), 0)
        p.z = floor_z(a, r) - 0.1
        h, w = tall * rnd.uniform(0.5, 1), rnd.uniform(0.09, 0.15)
        d = Vector((rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 1))
        s.tube([p, p + d * h * 0.5, p + d * h], [w * 0.7, w, w * 1.15], ci, 7, 0, 0, hazy(r), 0, (p.z, tall))


def weed(a, r, tall):
    for _ in range(9):
        b = a + rnd.uniform(-0.5, 0.5) / r
        p = at(b, r + rnd.uniform(-0.3, 0.3), floor_z(b, r) - 0.05)
        side = Matrix.Rotation(b + rnd.uniform(-0.6, 0.6), 3, "Z") @ Vector((1, 0, 0))
        h, ph, bend = tall * rnd.uniform(0.6, 1), rnd.random(), rnd.uniform(-0.3, 0.3)
        rows = []
        for i in range(6):
            t = i / 5
            q = p + Vector((0, 0, h * t)) + side * (0.08 * math.sin(t * 7 + ph * 6) + bend * t * t)
            w = 0.075 * (1 - t) ** 0.6 + 0.01
            rows.append([s.p(q + side * x * w, cell(10, 0.5 + x * 0.5, 0.15 + 0.8 * t), (0, 1.3 * t, ph, hazy(r))) for x in (-1, 1)])
        s.grid(rows)


for i in range(20):   # rock heads standing in the haze
    a = TAU * (i + rnd.random() * 0.7) / 20
    dome(a, rnd.uniform(18, 26), rnd.uniform(3, 6), rnd.uniform(1.0, 2.2), 5, 14, 6, 0.3)
KINDS = ["pink", "brain", "weed", "violet", "sponge", "fan", "orange", "brain2", "weed", "pink", "fan2", "sponge"]
for i in range(54):   # the garden near the glass: low in the picture, taller to the sides
    a = TAU * (i + rnd.uniform(-0.3, 0.3)) / 54
    r = rnd.uniform(12.8, 17.5)
    t = rnd.uniform(0.95, 1.7)
    k = KINDS[(i * 7) % 12]
    dome(a, r, rnd.uniform(1.2, 2.2), rnd.uniform(0.4, 0.75), 5, 9, 3, 0.35)
    if k in ("pink", "violet", "orange"):
        branches(a, r, t, {"pink": 6, "violet": 7, "orange": 8}[k])
    elif k in ("fan", "fan2"):
        branches(a, r, t * 1.2, 11 if k == "fan" else 7, True)
    elif k in ("brain", "brain2"):
        dome(a, r, 1.2 * t, 0.75 * t, 9 if k == "brain" else 6, 12, 5, 0.06)
    elif k == "sponge":
        sponges(a, r, t * 1.1, 13 if i % 2 else 8)
    else:
        weed(a, r, t * 1.5)
whole = s.make("reef")
reef = []  # in four quarters round the room, so what is behind the camera is not drawn
for k in range(4):
    o = whole.copy()
    o.data = whole.data.copy()
    o.name = o.data.name = "reef_%d" % k
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if int((math.atan2(f.calc_center_median().x, -f.calc_center_median().y) / TAU + 1.125) % 1 * 4) != k], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    reef.append(o)
bpy.data.objects.remove(whole, do_unlink=True)
shafts = []
for which in range(2):
    s = Part()
    for i in range(13):
        a = TAU * (i + 0.5 * which + rnd.uniform(-0.25, 0.25)) / 13
        r = rnd.uniform(15, 24)
        lean, w = 1.8, rnd.uniform(0.35, 0.8)
        side = Matrix.Rotation(a, 3, "Z") @ Vector((1, 0, 0))
        foot, top = at(a, r, 1.2) + side * lean, at(a, r, 8.5) - side * lean
        s.grid([[s.p(p + side * x * k, ((x + 1) / 2, v), (0, 0, 0, 1)) for x in (-1, 1)] for p, k, v in ((foot, w * 2.2, 0), (top, w, 1))])
    shafts.append(s.make("shafts_" + "ab"[which]))
export("outside_reef", [sky("sky_reef")] + reef + shafts)

# ------------------------------------------------------------------ the portholes' glass and the daylight they let in
g, d = Part(), Part()
for k in range(HOLES):
    a = math.pi + TAU / 16 + k * TAU / HOLES
    turn = Matrix.Rotation(a, 3, "Z")
    c = at(a, ROOM_R + 0.4, HOLE_Z)
    rim = HOLE_R - 0.095
    ids = []
    for i in range(32):
        x, z = math.cos(TAU * i / 32) * rim, math.sin(TAU * i / 32) * rim
        ids.append(g.p(c + turn @ Vector((x, 0, z)), (x / 2 + k * 0.37, z / 2 + k * 0.61)))
    g.face(tuple(ids), at(a, ROOM_R + 2, HOLE_Z))
    rows = []
    for y, v in ((0.6, 0.52), (0.2, 0.68), (-0.15, 0.9)):   # light down the porthole's throat, fading into the room
        rows.append([d.p(at(a, ROOM_R + y, HOLE_Z) + turn @ Vector((math.cos(TAU * i / 32), 0, math.sin(TAU * i / 32))) * 0.935,
                         (0.5, v)) for i in range(33)])
    d.grid(rows)
    d.grid([[d.p(at(a, r, 0.036) + turn @ Vector((x, 0, 0)), ((x / w + 1) / 2, v)) for x in (-w, 0, w)] for r, w, v in ((3.5, 1.7, 0), (5.5, 1.5, 0.5), (7.45, 1.3, 1))])
export("windows", [g.make("glass"), d.make("daylight")])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "outside.blend"))
