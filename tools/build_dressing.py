# What stands in and on a drink, besides the fruit: ice, slush, salt and sugar rims, paper umbrellas, straws, a swizzle
# stick, picks and a flame; and light twins for the bar of these and of the garnish pieces (models/garnishes.glb).
#   blender -b --factory-startup --python tools/build_dressing.py
# Saves tools/dressing.blend; exports models/dressing.glb; writes scripts/dress_shapes.gd (every choice's symbol, traced
# from its model). Sizes are the glasses' own (about 1.5 times life). Where each piece hangs by:
#   umbrella, straw, swizzle: origin = where it leans on the lip, up +Z;  pick: its middle, along X;  ice cubes and block:
#   their middle;  crushed, slush: a mound over a drink of radius 1 (the game scales it);  crust: a coat on a lip of radius
#   10 whose thickness is 1 (the game fits both);  flame: its foot.
# The UV code (what a corner is made of) is in build_classics.py.
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import tiki_shapes as S
from outline_kit import outline

DRINK, SLUSH, ICE, CLEAR, METAL, DULL, SHINY, CRUSHED = range(8)
WHITE = (1, 1, 1)
CREAM, WOOD, CORAL, AMBER = (.96, .91, .78), (.80, .62, .36), (.88, .25, .20), (.95, .56, .10)
S.clear_scene()
S.MATS["drink_sheen"] = (None, (.9, .8, .7), .3, 1, 0)
S.MATS["drink_flame"] = (None, (1., .6, .2), .3, 1, 0)
SHEEN, FLAME = S.mat("drink_sheen"), S.mat("drink_flame")
for m in (SHEEN, FLAME):
    m.node_tree.nodes.new("ShaderNodeVertexColor")


class Bits:
    """Loose faces, each with its own corners (so colours stay crisp), melted where corners agree."""

    def __init__(self):
        self.v, self.f, self.uv, self.col, self.smooth = [], [], [], [], []

    def face(self, pts, what, col=WHITE, v=0., smooth=True):
        a = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.uv += [(what, x) for x in (v if isinstance(v, (list, tuple)) else [v] * len(pts))]
        self.col += [col] * len(pts)
        self.f.append(list(range(a, a + len(pts))))
        self.smooth.append(smooth)

    def tube(self, path, radii, n, what, col=WHITE, ends=(True, True), paint=None, squash=1.):
        """Along points; paint(i, j) gives a face's colour."""
        p = [Vector(q) for q in path]
        rings = []
        up = Vector((0, 1, 0))
        for i, q in enumerate(p):
            d = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
            x = up.cross(d)
            x = x.normalized() if x.length > .1 else Vector((1, 0, 0))
            y = d.cross(x)
            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            rings.append([q + (x * math.cos(math.tau * j / n) + y * math.sin(math.tau * j / n) * squash) * r for j in range(n)])
        for i in range(len(rings) - 1):
            for j in range(n):
                k = (j + 1) % n
                self.face((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]), what, paint(i, j) if paint else col)
        if ends[0]:
            self.face(rings[0][::-1], what, col, smooth=False)
        if ends[1]:
            self.face(rings[-1], what, col, smooth=False)
        return rings

    def build(self, name, mat=SHEEN, tint=False, angle=40):
        bm = bmesh.new()
        uvl, cl = bm.loops.layers.uv.new("UVMap"), bm.loops.layers.float_color.new("Col")
        vs = [bm.verts.new(v) for v in self.v]
        for f, s in zip(self.f, self.smooth):
            g = bm.faces.new([vs[i] for i in f])
            g.smooth = s
            for l, i in zip(g.loops, f):
                l[uvl].uv = self.uv[i]
                l[cl] = (*[c ** 2.2 for c in self.col[i]], 1)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle):
                e.smooth = False
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        me.color_attributes.active_color_index = 0
        me.color_attributes.render_color_index = 0
        if tint:
            me.color_attributes.remove(me.color_attributes[0]) if all(c == WHITE for c in self.col) else None
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        MADE.append(o)
        return o


MADE = []


# ------------------------------------------------------------------ ice
def cube(name, side, bevel, segs, what, seed):
    r = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=side)
    for v in bm.verts:
        v.co += Vector(r.uniform(-1, 1, 3) * side * .035)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", profile=.6)
    b = Bits()
    bm.normal_update()
    for f in bm.faces:
        b.face([v.co for v in f.verts], what, v=[v.co.z / side + .5 for v in f.verts])
    bm.free()
    return b.build(name, tint=True, angle=30)


def crushed(name, rings, segs, shards, seed=4):
    """A heap of broken ice: a lumpy mound with splinters set into it, every face flat."""
    r = np.random.default_rng(seed)
    b = Bits()
    G = []
    for i in range(rings + 1):
        q = 1 - i / rings
        n = 1 if i == rings else segs
        ring = []
        for j in range(n):
            a = math.tau * (j + .5 * (i % 2) + (r.uniform(-.22, .22) if 0 < i < rings else 0)) / n
            rr = q * (1 + (r.uniform(-.07, .07) if 0 < i < rings else 0))
            z = .46 * (1 - q ** 2) ** .8 + (r.uniform(-.055, .075) if i else -.06)
            ring.append((rr * math.sin(a), -rr * math.cos(a), z))
        G.append(ring)
    # each splinter carries one number: how high it lies in the heap (whole eighths) and its own share of light (the rest)
    lay = lambda q: math.floor(min(.99, .20 + np.mean([p[2] for p in q]) * 1.75) * 8) + r.uniform(.02, .97)
    for i in range(rings):
        A, B = G[i], G[i + 1]
        n = len(A)
        for j in range(n):
            k = (j + 1) % n
            if len(B) == 1:
                t = [(A[j], A[k], B[0])]
            elif i % 2 == 0:
                t = [(A[j], A[k], B[j]), (A[k], B[k], B[j])]
            else:
                t = [(A[j], A[k], B[k]), (A[j], B[k], B[j])]
            for q in t:
                b.face(q, CRUSHED, v=lay(q), smooth=False)
    for i in range(shards):
        a, q = r.uniform(0, math.tau), r.uniform(.05, .82) ** .7
        c = Vector((q * math.sin(a), -q * math.cos(a), .46 * (1 - q ** 2) ** .8 + .03))
        R = Matrix.Rotation(r.uniform(0, 6.28), 3, Vector(r.normal(size=3)).normalized())
        s = r.uniform(.07, .13)
        P = [c + R @ (Vector(p) * s) for p in ((1, .1, 0), (-.9, .2, .1), (0, .8, 0), (.1, -.8, .1), (.1, 0, .75), (0, .1, -.7))]
        for f in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
            b.face([P[j] for j in f], CRUSHED, v=lay([P[j] for j in f]), smooth=False)
    return b.build(name, tint=True, angle=1)


def slush(name, rings, segs):
    """Frozen drink piled in a turning swirl to a soft tip."""
    b = Bits()
    G = []
    for i in range(rings + 1):
        q = 1 - i / rings
        ring = []
        for j in range(segs):
            a = math.tau * j / segs
            w = q * 2.6 + a / math.tau
            ridge = .5 + .5 * math.cos(w * math.tau)
            z = .78 * (1 - q) ** .85 * (1 - .25 * q) + .085 * ridge ** .7 * min(1, q * 5) * min(1, (1 - q) * 9)
            rr = q * (1 + .035 * ridge * (1 - q))
            lean = .10 * max(0, .3 - q)  # the tip curls over
            ring.append((rr * math.sin(a) + lean, -rr * math.cos(a), z - (.05 if i == 0 else 0)))
        G.append(ring if i < rings else [tuple(np.mean(ring, 0))])
    for i in range(rings):
        A, B = G[i], G[i + 1]
        for j in range(segs):
            k = (j + 1) % segs
            b.face((A[j], A[k], B[0]) if len(B) == 1 else (A[j], A[k], B[k], B[j]), SLUSH)
    return b.build(name, tint=True, angle=80)


def crust(name, segs, cross, rough, seed=9):
    """Salt or sugar on a lip: a grainy coat over its top and a little way down outside."""
    r = np.random.default_rng(seed)
    b = Bits()
    G = []
    for j in range(segs):
        a = math.tau * j / segs
        ring = []
        for k in range(cross + 1):
            t = math.radians(-62 + 222 * k / cross)  # from down the outside, over the top, to the inside
            q = 1.0 + r.uniform(-rough, rough)
            x, z = q * math.cos(t) * .95, q * math.sin(t) * 1.0
            if k == 0:
                z -= 1.9 + r.uniform(-.7, .7)
                x *= .9
            ring.append(((10 + x) * math.sin(a), -(10 + x) * math.cos(a), z))
        G.append(ring)
    for j in range(segs):
        A, B = G[j], G[(j + 1) % segs]
        for k in range(cross):
            b.face((A[k], B[k], B[k + 1], A[k + 1]), SLUSH, smooth=rough == 0)
    return b.build(name, tint=True, angle=25)


# ------------------------------------------------------------------ paper, wood, metal, plastic
def umbrella(lo):
    tag = "_lo" if lo else ""
    R, top, drop, n = .047, .066, .0165, 8
    b = Bits()
    paper = lambda q, a, up: Vector((q * math.sin(a), -q * math.cos(a), top - drop * (q / R) ** 1.25 + up))
    steps = (0, .52, .88, 1.) if not lo else (0, 1.)
    shade = ((1, 1, 1), (.74, .74, .74))
    for p in range(n):  # panels, two tones by turns, the edge a little cut in between the ribs
        a0, a1 = math.tau * p / n, math.tau * (p + 1) / n
        am = (a0 + a1) / 2
        for i in range(len(steps) - 1):
            q0, q1 = steps[i] * R, steps[i + 1] * R
            s = shade[p % 2] if i != 1 else tuple(.86 * c for c in shade[p % 2])
            mid = .93 if i == len(steps) - 2 else .99
            sag = .0011
            A0, Am, A1 = paper(q0, a0, 0), paper(q0 * .99, am, -sag * steps[i]), paper(q0, a1, 0)
            B0, Bm, B1 = paper(q1, a0, 0), paper(q1 * mid, am, -sag), paper(q1, a1, 0)
            for up in (0, 1):  # the top side, then the under side
                quads = [(B0, Bm, Am, A0), (Bm, B1, A1, Am)] if q0 > 0 else [(B0, Bm, A0), (Bm, B1, A0)]
                for f in quads:
                    f = [v + Vector((0, 0, -.0005 * up)) for v in f]
                    b.face(f if up == 0 else f[::-1], DULL, s if up == 0 else tuple(.80 * c for c in s), smooth=False)
    b.build("umbrella_paper" + tag, tint=True, angle=8)
    c = Bits()
    k = 4 if lo else 8
    c.tube([(0, 0, -.052), (0, 0, top - .001)], .0012, k, DULL, WOOD)
    c.tube([(0, 0, top - .003), (0, 0, top + .0014), (0, 0, top + .0050)], [.0030, .0026, .0011], k, DULL, CREAM)
    if not lo:
        c.tube([(0, 0, top - .022), (0, 0, top - .015)], .0022, 8, DULL, CREAM)
        for p in range(n):  # ribs, and the cream band painted round the paper
            a = math.tau * p / n
            c.tube([paper(.002, a, -.0009), paper(R * .97, a, -.0009)], .00045, 4, DULL, WOOD)
            a1 = math.tau * (p + 1) / n
            am = (a + a1) / 2
            for q0, q1 in ((.62, .70),):
                for x, y in ((a, am), (am, a1)):
                    f = [paper(q1 * R, x, .0003 - (.0008 if x == am else 0)), paper(q1 * R, y, .0003 - (.0008 if y == am else 0)),
                         paper(q0 * R, y, .0003 - (.0006 if y == am else 0)), paper(q0 * R, x, .0003 - (.0006 if x == am else 0))]
                    c.face(f, DULL, CREAM, smooth=False)
    c.build("umbrella_stick" + tag, angle=50)


def straws(lo):
    tag = "_lo" if lo else ""
    n = 5 if lo else 12
    z0, z1 = -.046, .068

    def mouth(b, z, r, col, what, n, at=(0, 0, 0), tilt=None):
        """The open end: a lip and a dark hole."""
        ring = lambda q, h: [Vector((q * math.cos(math.tau * j / n), q * math.sin(math.tau * j / n), h)) for j in range(n)]
        M = (tilt or Matrix.Identity(3))
        T = lambda ps: [M @ p + Vector(at) for p in ps]
        a, i, d = T(ring(r, z)), T(ring(r * .74, z)), T(ring(r * .7, z - .006))
        for j in range(n):
            k = (j + 1) % n
            b.face((a[j], a[k], i[k], i[j]), what, col, smooth=False)
            b.face((i[j], i[k], d[k], d[j]), DULL, tuple(.35 * c for c in col))
        b.face(d, DULL, (.10, .07, .05), smooth=False)
    b = Bits()
    rows = 7 if lo else 40
    r = .0042
    ring = lambda h, tw=0.: [Vector((r * math.cos(math.tau * j / n + tw), r * math.sin(math.tau * j / n + tw), h)) for j in range(n)]
    turns = 5.
    tw = lambda i: math.tau * turns * i / rows
    for i in range(rows):  # the paper is wound: stripes follow the winding
        A, B = ring(z0 + (z1 - z0) * i / rows, 0 if lo else tw(i)), ring(z0 + (z1 - z0) * (i + 1) / rows, 0 if lo else tw(i + 1))
        for j in range(n):
            k = (j + 1) % n
            on = i % 2 == 0 if lo else (j % (n // 2)) < 2
            b.face((A[j], A[k], B[k], B[j]), DULL, CORAL if on else CREAM)
    mouth(b, z1, r, CREAM, DULL, n)
    b.face(ring(z0)[::-1], DULL, CREAM, smooth=False)
    b.build("straw_paper" + tag, angle=70)
    b = Bits()
    path, rad = [(0, 0, z0)], [.0048]
    for z in (-.012, .030):
        path += [(0, 0, z - .004), (0, 0, z), (0, 0, z + .003)] if not lo else [(0, 0, z)]
        rad += [.0047, .0057, .0047] if not lo else [.0055]
    path.append((0, 0, z1 - .004))
    rad.append(.0048)
    pale, dark = (.86, .74, .45), (.58, .42, .20)
    b.tube(path, rad, n, DULL, pale, (True, False), None if lo else (lambda i, j: dark if i in (2, 5) else pale))
    mouth(b, z1 - .004, .0048, (.93, .84, .60), DULL, n)
    b.build("straw_bamboo" + tag, angle=60)
    b = Bits()
    bend = [(0, 0, z0), (0, 0, .036)] + [(.030 * (1 - math.cos(t)), 0, .036 + .030 * math.sin(t)) for t in ((.35, .7) if not lo else (.7,))]
    e = Vector(bend[-1]) - Vector(bend[-2])
    e.normalize()
    bend.append(tuple(Vector(bend[-1]) + e * .030))
    b.tube(bend, .0036, n, METAL, (.95, .80, .52), (True, False))
    mouth(b, 0, .0036, (.95, .80, .52), METAL, n, bend[-1], Vector((0, 0, 1)).rotation_difference(e).to_matrix())
    b.build("straw_metal" + tag, angle=60)


def swizzle(lo):
    """A clear amber stick with a little palm on its end."""
    b = Bits()
    n = 4 if lo else 8
    b.tube([(0, 0, -.050), (0, 0, .010), (.0010, 0, .034), (.0040, 0, .056)] if not lo else [(0, 0, -.050), (0, 0, .034), (.004, 0, .056)],
           [.0018, .0018, .0021, .0014] if not lo else [.0019, .0019, .0014], n, SHINY, AMBER)
    top = Vector((.0040, 0, .0555))
    for i in range(7 if not lo else 5):
        a = math.radians(-8 + 196 * i / (6 if not lo else 4))
        d = Vector((math.cos(a), 0, math.sin(a)))
        L = .023 if d.z > .2 else .020
        mid = top + d * L * .55 + Vector((0, 0, .0035))
        tip = top + d * L + Vector((0, 0, -.0060))
        pts = [top, mid, tip] if lo else [top, top + d * L * .28 + Vector((0, 0, .0028)), mid, top + d * L * .82 + Vector((0, 0, .0005)), tip]
        rad = [.0012, .0036, .0004] if lo else [.0012, .0029, .0036, .0026, .0004]
        b.tube(pts, rad, 4, SHINY, AMBER if i % 2 else (.98, .66, .16), squash=.36)
    for x, z in ((-.0030, -.0024), (.0034, -.0028), (.0004, -.0050)) if not lo else ():
        b.tube([top + Vector((x, 0, z + .0022)), top + Vector((x, 0, z)), top + Vector((x, 0, z - .0022))], [.0008, .0025, .0008], 6, SHINY, (.80, .36, .08))
    b.build("swizzle" + ("_lo" if lo else ""), angle=60)


def pick(lo):
    b = Bits()
    n = 4 if lo else 8
    b.tube([(-.058, 0, 0), (-.050, 0, 0), (.044, 0, 0)], [.0002, .0012, .0012], n, DULL, WOOD)
    b.tube([(.042, 0, 0), (.0455, 0, 0), (.0490, 0, 0), (.0520, 0, 0)] if not lo else [(.042, 0, 0), (.047, 0, 0), (.052, 0, 0)],
           [.0012, .0038, .0038, .0010] if not lo else [.0012, .0042, .0010], n, SHINY, CORAL)
    b.build("pick" + ("_lo" if lo else ""), angle=60)


def flame(lo):
    b = Bits()
    n = 6 if lo else 14
    for k, (R, H, cols) in enumerate(((.0125, .052, ((.10, .16, .60), (.95, .42, .08), (.90, .26, .03), (.35, .05, .01))),
                                      (.0070, .030, ((.55, .45, .30), (1., .86, .45), (1., .70, .25), (.80, .35, .08))))):
        prof = [(0, 0), (.55, .06), (1., .24), (.72, .52), (.30, .80), (0, 1.)]
        P = [(r * R, z * H + .001 * k) for r, z in prof]
        for i in range(len(P) - 1):
            c = [cols[min(3, int(x * 3.4))] for x in (prof[i][1], prof[i + 1][1])]
            for j in range(n):
                q = [(r * math.sin(math.tau * (j + s) / n) + .004 * (z / H) ** 2, -r * math.cos(math.tau * (j + s) / n), z) for (r, z), s in ((P[i], 0), (P[i], 1), (P[i + 1], 1), (P[i + 1], 0))]
                a = len(b.v)
                b.face(q if P[i][0] > 0 and P[i + 1][0] > 0 else (q[0], q[2], q[3]) if P[i][0] == 0 else (q[0], q[1], q[2]), DULL)
                m = [0, 0, 1, 1] if len(b.f[-1]) == 4 else [0, 1, 1] if P[i][0] == 0 else [0, 0, 1]
                for x, w in enumerate(m):
                    b.col[a + x] = c[w]
    b.build("flame" + ("_lo" if lo else ""), FLAME, angle=180)


for lo in (False, True):
    t = "_lo" if lo else ""
    cube("ice_cube_a" + t, .0290, .0030, 1 if lo else 3, ICE, 1)
    cube("ice_cube_b" + t, .0270, .0030, 1 if lo else 3, ICE, 2)
    cube("ice_block" + t, .0600, .0050, 1 if lo else 3, CLEAR, 3)
    crushed("ice_crushed" + t, 3 if lo else 7, 9 if lo else 26, 0 if lo else 26)
    slush("slush" + t, 5 if lo else 18, 12 if lo else 44)
    crust("crust" + t, 18 if lo else 96, 2 if lo else 5, .05 if lo else .28)
    umbrella(lo)
    straws(lo)
    swizzle(lo)
    pick(lo)
    flame(lo)

# ------------------------------------------------------------------ light twins of the garnish pieces
with bpy.data.libraries.load(os.path.join(HERE, "garnishes.blend")) as (src, dst):
    dst.objects = [n for n in src.objects]
fruit = [o for o in dst.objects if o is not None and o.type == "MESH"]
for o in fruit:
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = Matrix.Identity(4)
    c = o.copy()
    c.data = o.data.copy()
    c.name = c.data.name = o.name + "_lo"
    bpy.context.scene.collection.objects.link(c)
    bpy.context.view_layer.objects.active = c
    n = sum(len(p.vertices) - 2 for p in c.data.polygons)
    m = c.modifiers.new("light", "DECIMATE")
    m.ratio = min(1, (100 if "mint" in o.name or "orchid" in o.name else 136 if "orange_w" in o.name or "slice" in o.name else 112 if "wheel" in o.name or "slice" in o.name or "olive" in o.name else 78) / n)
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="light")
    MADE.append(c)
for o in MADE:
    print("PIECE", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))

# ------------------------------------------------------------------ symbols, traced from the pieces
food = bpy.data.images.load(os.path.join(ROOT, "textures", "food.png"))
w, h = food.size
px = np.zeros(w * h * 4, np.float32)
food.pixels.foreach_get(px)
FOOD = px.reshape(h, w, 4)[..., :3] ** 2.2


def symbol(names, turn=(0, 0, 0), dark=.72, crumbs=26, both=False):
    """Several pieces as one drawing, turned (degrees about x, then z) to their best side."""
    V, F, U, C = [], [], [], []
    R = Matrix.Rotation(math.radians(turn[0]), 3, "X") @ Matrix.Rotation(math.radians(turn[2]), 3, "Z") @ Matrix.Rotation(math.radians(turn[1]), 3, "Y")
    pic, base = FOOD, 0
    flats = []
    for name in names:
        me = bpy.data.objects[name].data
        me.calc_loop_triangles()
        uv = me.uv_layers[0].data
        col = me.color_attributes[0].data if len(me.color_attributes) else None
        fruit_ = me.materials[0].name.startswith("food")
        for t in me.loop_triangles:
            F.append([len(V), len(V) + 1, len(V) + 2])
            V += [R @ me.vertices[i].co for i in t.vertices]
            if fruit_:
                U += [tuple(uv[l].uv) for l in t.loops]
            else:
                flats.append(tuple(col[t.loops[0]].color[:3]) if col else (1, 1, 1))
                U += [None] * 3
            if both:
                F.append(F[-1][::-1])
                U += U[-3:][::-1]
                flats += [] if fruit_ else flats[-1:]
    if flats:  # pieces painted by corner: one little cell of colour for each triangle
        N = int(math.ceil(math.sqrt(len(flats))))
        pic = np.zeros((N, N, 3), np.float32)
        k = 0
        for i in range(0, len(U), 3):
            if U[i] is None:
                y, x = divmod(k, N)
                pic[y, x] = flats[k]
                U[i:i + 3] = [((x + .5) / N, (y + .5) / N)] * 3
                k += 1
    return outline(np.array(V), np.array(F), np.array(U, np.float32), pic, 0, dark, crumbs)


SYMBOLS = {}
for name, turn, kw in (("lime_wheel", (0, 0, 0), {}), ("lime_wedge", (55, 0, 0), {}), ("lime_shell", (38, 0, 0), {}), ("lemon_wheel", (0, 0, 0), {}), ("lemon_twist", (0, 0, 0), {}),
                       ("orange_wheel", (0, 0, 0), {}), ("orange_twist", (0, 0, 40), {}), ("grapefruit_wedge", (55, 0, 0), {}), ("pineapple_wedge", (0, 0, 0), {}),
                       ("pineapple_leaves", (0, 0, 0), dict(both=True)), ("cherry", (0, 0, 0), {}), ("mint_sprig", (0, 0, 0), dict(both=True)), ("orchid", (0, 0, 0), dict(both=True)),
                       ("cinnamon_stick", (0, 24, 0), {}), ("grated_nutmeg", (90, 0, 0), {}), ("olive", (0, 40, 0), {}), ("cucumber_slice", (0, 0, 0), {}),
                       ("cucumber_ribbon", (0, 0, 0), {}), ("coffee_beans", (90, 0, 0), {}), ("swizzle", (0, 12, 0), dict(both=True)), ("flame", (0, 0, 0), {}),
                       ("straw_paper", (0, 18, 0), dict(crumbs=8)), ("straw_bamboo", (0, 18, 0), dict(crumbs=8, dark=.8)), ("straw_metal", (0, 8, 0), {}),
                       ("ice_block", (24, 0, 35), {}), ("pick", (0, -40, 0), {})):
    SYMBOLS[name] = symbol([name], turn, **kw)
SYMBOLS["umbrella"] = symbol(["umbrella_paper", "umbrella_stick"], (16, 26, 0), .86, both=True)

import re
src = open(os.path.join(HERE, "build_classics.py")).read()
ns = {}
exec(src[src.index("def gd(v):"):src.index("S.clear_scene()")], ns)  # the same way of writing numbers down
with open(os.path.join(ROOT, "scripts", "dress_shapes.gd"), "w", newline="\n") as f:
    f.write("class_name DressShapes\nextends RefCounted\n## Made by tools/build_dressing.py from the models themselves: do not edit by hand.\n"
            "## The symbol of everything that can go in or on a drink, drawn as GlassKinds.SHAPES are.\n\n")
    f.write("const SHAPES := {\n" + "".join('\t"%s": %s,\n' % (k, ns["gd"](v)) for k, v in SYMBOLS.items()) + "}\n")

for o in bpy.context.scene.objects:
    o.select_set(o in MADE)
bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", "dressing.glb"), export_format="GLB", use_selection=True, export_yup=True,
                          export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False)
for o in fruit:
    bpy.data.objects.remove(o, do_unlink=True)
for i, o in enumerate(MADE):
    o.location = ((i % 12) * (2.4 if o.dimensions.x > .5 else .12), i // 12 * .2, 0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "dressing.blend"))
print("DRESSING written")
