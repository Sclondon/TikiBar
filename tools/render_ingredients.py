# The small picture beside each line of a drink's recipe: every ingredient rendered once from its model into one sheet.
#   blender -b --factory-startup --python tools/render_ingredients.py [-- <name> <name> ...]     (about 2 minutes for all, on the GPU)
# Writes textures/ingredients.png (128 pixel cells, clear background) and scripts/ingredient_cells.gd (which cell is which), and saves
# tools/ingredients.blend with every model in it, each under an empty with its name, to look at or edit. Bottles come from
# bottle_kinds.py, fruit and leaves from food_shapes.py on textures/food.png. New ones go at the end of ORDER.
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tiki_shapes as S
import food_shapes as F
import bottle_shapes as B
from bottle_kinds import KINDS, WORK, PICTURED, BY_NAME
from paint_kit import load, save

ROOT = os.path.dirname(HERE)
SHEET = os.path.join(ROOT, "textures", "ingredients.png")
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
T, R, TAU = Matrix.Translation, Matrix.Rotation, math.tau
CELL, ACROSS = 128, 10
K = 2
B.DETAIL = 0.55
S.clear_scene()


def solid(name, colour, rough=0.4, **kw):
    return B._mat("x_" + name, lambda nt: B._principled(nt, B._lin(colour), rough, **kw))


def paint(o, m):
    o.data.materials[0] = m
    return o


def tilt(x=0.0, y=0.0, z=0.0):
    return R(z, 4, "Z") @ R(y, 4, "Y") @ R(x, 4, "X")


def ball(r, at, m, sx=1, sy=1, sz=1, segs=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=r, matrix=T(at) @ Matrix.Diagonal((sx, sy, sz, 1)))
    o = S._new_obj("ball", bm, "bone", smooth=True)
    return paint(o, m)


def turned(prof, m, segs=64, matrix=None, mod=None, crisp=40):
    o = S.lathe("turned", prof, "bone", segs=segs, matrix=matrix, mod=mod)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(crisp))
    return paint(o, m)


def pipe(pts, rad, m, sides=14):
    return paint(F.tube("pipe", pts, rad, "stem_green", 1, sides), m)


def cube(size, at, m, turn=(0, 0, 0), round_=0.12):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=size)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=size * round_, segments=4, affect="EDGES", profile=0.6)
    bmesh.ops.transform(bm, matrix=T(at) @ tilt(*turn), verts=bm.verts)
    return paint(S._new_obj("cube", bm, "bone", smooth=True), m)


def clear(name="ice", colour="f2fbff", rough=0.03):
    def build(nt):
        out, g = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfGlass")
        g.inputs["IOR"].default_value = 1.31
        g.inputs["Roughness"].default_value = rough
        g.inputs["Color"].default_value = (*B._lin(colour), 1)
        nt.links.new(g.outputs[0], out.inputs["Surface"])
    return B._mat("x_" + name, build)


# ---------------------------------------------------------------- fruit: a whole one behind, a cut half in front

def citrus(kind):
    r, long = F.FRUIT[kind]
    F.whole("w", kind, K, T((-r * 0.62, r * 1.25, r)) @ tilt(0.15, 1.25 if kind in ("lime", "lemon") else 0.35, 0.5))
    F.half_fruit("h", kind, K, T((r * 0.52, -r * 0.55, r * 0.93)) @ tilt(1.18, 0, 0.16))


def passion():
    r = F.FRUIT["passion"][0]
    F.whole("w", "passion", K, T((-r * 0.62, r * 1.25, r)) @ tilt(0.2, 0.9, 0.5))
    F.half_fruit("h", "passion", K, T((r * 0.52, -r * 0.55, r * 0.93)) @ tilt(1.05, 0, 0.16))


def coconut():
    r = F.FRUIT["coconut"][0]
    F.whole("w", "coconut", K, T((-r * 0.62, r * 1.2, r)) @ tilt(0.4, 0.5, 0.5))
    m = T((r * 0.50, -r * 0.6, r * 0.90)) @ tilt(0.92, 0, 0.12)
    o = F.half_fruit("h", "coconut", K, m)
    ball(r * 0.74, (0, 0, 0), solid("cream", "fffdf6", 0.2, coat=0.4), 1, 1, 0.16).data.transform(m)


def pineapple():
    F.pineapple("p", K)


def banana():
    m = B._mat("x_bananaskin", lambda nt: B._principled(nt, B._lin("f7cf2c"), 0.42, ramp=((12, 12, 12), B._lin("f0c022"), B._lin("ffdc44"))))
    brown = solid("banana_end", "4a3216", 0.7)
    for i, (a, dy) in enumerate(((0.0, 0.0), (0.42, 0.024), (0.84, 0.048))):
        pts, rad = [], []
        for q in range(26):
            t = q / 25
            b = -0.35 + 2.0 * t
            pts.append(Vector((0.085 * math.sin(b) - 0.035, dy * (1 - 0.6 * t), 0.105 - 0.085 * math.cos(b) - 0.0)))
            rad.append(0.0172 * (0.24 + 0.76 * B.smooth(t / 0.30)) * (0.22 + 0.78 * B.smooth((1 - t) / 0.34)))
        M = R(a * 0.6, 4, "Y")
        o = pipe([M @ p for p in pts], rad, m, 5)
        o.data.materials[0] = m
        mod = o.modifiers.new("s", "SUBSURF")
        mod.levels = mod.render_levels = 2
        pipe([M @ pts[-2], M @ pts[-1], M @ (pts[-1] + (pts[-1] - pts[-3]) * 0.9)], [0.0044, 0.0040, 0.0046], brown)
        ball(0.0046, M @ pts[0], brown)


def cherry():
    F.cherry("a", K, tilt(0, -0.10, 0.2) @ T((-0.011, 0, 0)))
    F.cherry("b", K, T((0.013, -0.006, 0)) @ tilt(0, -0.55, 0.1))


def mint():
    F.mint_sprig("m", K, tilt(0.35, 0, 0.35))


def cucumber():
    r = 0.021
    F.wheel("a", "cucumber", r, 0.005, 0, K, matrix=T((0.012, -0.020, r)) @ tilt(-0.35, 0, -0.1))
    F.wheel("b", "cucumber", r, 0.005, 0, K, matrix=T((-0.016, -0.010, r)) @ tilt(-0.22, 0, 0.15))
    prof = [(0, -0.055), (r * 0.6, -0.054), (r * 0.98, -0.045), (r, 0.0), (r * 0.97, 0.05), (0, 0.05)]
    F.lathe("c", prof, lambda u, i: F.cuv("cucumber_skin", u, i / 5), K, 24, matrix=T((0.004, 0.022, r)) @ tilt(0, 1.45, 0.25))


def ginger():
    m = B._mat("x_ginger", lambda nt: B._principled(nt, B._lin("d9b478"), 0.7, bump=((60, 60, 260), 0.0012), ramp=((45, 45, 160), B._lin("b88f55"), B._lin("e8cf9c"))))
    bm = bmesh.new()
    for at, r, s, t in (((0, 0, 0.022), 0.020, (1.7, 1, 0.95), 0.15), ((0.036, 0, 0.030), 0.017, (1.4, 1, 1), -0.5), ((-0.034, 0.002, 0.026), 0.017, (1.4, 0.95, 1), 0.55), ((0.008, 0, 0.044), 0.014, (0.95, 0.95, 1.5), 0.1),
                        ((-0.043, 0, 0.044), 0.0125, (0.95, 0.9, 1.4), -0.25), ((0.052, 0.0, 0.046), 0.0115, (0.9, 0.9, 1.4), 0.4), ((-0.012, -0.012, 0.018), 0.013, (1, 1.3, 0.9), 0)):
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=r, matrix=T(at) @ R(t, 4, "Y") @ Matrix.Diagonal((*s, 1)))
    o = paint(S._new_obj("root", bm, "bone", smooth=True), m)
    rm = o.modifiers.new("r", "REMESH")
    rm.mode, rm.voxel_size = "VOXEL", 0.0018
    rm.use_smooth_shade = True
    sm = o.modifiers.new("s", "SMOOTH")
    sm.iterations = 4
    turned([(0, 0), (0.0145, 0), (0.0145, 0.004), (0, 0.004)], solid("ginger_flesh", "f3dc92", 0.5, ramp=((300, 300, 300), B._lin("e8c868"), B._lin("faeab4"))), matrix=T((0.022, -0.036, 0.013)) @ tilt(1.15, 0, 0.3))


def cinnamon():
    for i, (x, z, a) in enumerate(((-0.0105, 0.0, 0.05), (0.0105, 0.0, -0.06), (0.0, 0.0125, 0.02))):
        F.cinnamon("c%d" % i, K, T((x, -z * 0.8, 0)) @ R(a, 4, "Y") @ R(0.5 * i, 4, "Z"), length=0.085, thick=1.5)
    m = solid("twine", "d8bd84", 0.9)
    for z in (0.008, 0.0112, 0.0144):
        pts = [Vector((0.0225 * math.cos(TAU * i / 40), 0.0155 * math.sin(TAU * i / 40) - 0.004, z)) for i in range(40)]
        B._tube("twine", pts, 0.0019, m, None, closed=True)


def nutmeg():
    prof = [(0.0118 * math.sin(math.pi * i / 24) ** 0.92 if 0 < i < 24 else 0, 0.0145 * (1 - math.cos(math.pi * i / 24))) for i in range(25)]
    for at, t in (((-0.011, 0.006, 0.011), (0.3, 1.2, 0.4)), ((0.012, 0.0, 0.0), (0.0, 0.1, 0.0))):
        F.lathe("n", prof, lambda u, i: F.cuv("nutmeg", (u * 2) % 1.0001, i / 24), 1, 40, matrix=T(at) @ tilt(*t))
    F.grated_nutmeg("g", 2, T((0.004, -0.017, 0)) @ Matrix.Diagonal((1.2, 0.6, 1.6, 1)))


def vanilla_flower(matrix):
    fl = F.orchid("f", K, matrix)

    def build(nt):
        b = B._principled(nt, (1, 1, 1), 0.5)
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(ROOT, "textures", "food.png"), check_existing=True)
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (*B._lin("d8b040"), 1), (*B._lin("fffbe8"), 1)
        cr.color_ramp.elements[1].position = 0.55
        nt.links.new(t.outputs[0], bw.inputs[0])
        nt.links.new(bw.outputs[0], cr.inputs[0])
        nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    return paint(fl, B._mat("x_vanilla_flower", build))


def vanilla():
    m = B._mat("x_vanilla", lambda nt: B._principled(nt, B._lin("2a140a"), 0.35, bump=((700, 700, 60), 0.0007)))
    for i, (x, b) in enumerate(((-0.010, 0.10), (0.0, -0.03), (0.010, -0.14))):
        pts = [Vector((x + b * 0.35 * (t - 0.35) ** 2 * 3 + b * (t - 0.4) * 0.35, 0.002 * i, 0.12 * t)) for t in [q / 24 for q in range(25)]]
        pipe(pts, [0.0034 * (0.35 + 0.65 * min(1, 6 * min(t, 1 - t) + 0.05)) for t in [q / 24 for q in range(25)]], m)
    vanilla_flower(T((0.006, -0.012, 0.040)) @ Matrix.Diagonal((1.15, 1.15, 1.15, 1)))


def egg():
    prof = [((0.0225 * math.sin(math.pi * i / 40)) if 0 < i < 40 else 0, 0.029 * (1 - math.cos(math.pi * i / 40)) + 0.004 * math.sin(math.pi * i / 40) ** 2 * 0) for i in range(41)]
    prof = [(r * (1 - 0.13 * (z / 0.029 - 1)), z) for r, z in prof]
    turned(prof, solid("egg_a", "e8b88a", 0.45, bump=((500, 500, 500), 0.0002)), matrix=T((-0.014, 0.014, 0)))
    turned(prof, solid("egg_b", "fbf2e2", 0.42, bump=((500, 500, 500), 0.0002)), matrix=T((0.018, -0.012, 0.0225)) @ tilt(0, 1.35, 0.35) @ T((0, 0, -0.029)))


def sugar():
    m = solid("sugar", "fffdf8", 0.55, bump=((900, 900, 900), 0.0012))
    for at, t in (((-0.0105, 0.004, 0.0085), (0, 0, 0.35)), ((0.0100, -0.001, 0.0085), (0, 0, -0.25)), ((0.0, 0.0015, 0.0258), (0, 0, 0.75))):
        cube(0.017, at, m, t, 0.06)


def coffee():
    for i, (x, y, z, a, t) in enumerate(((-0.0062, 0.001, 0, 0.5, 0), (0.0052, -0.002, 0, -0.35, 0), (-0.0012, -0.0085, 0, 1.3, 0), (0.0002, 0.0078, 0, 1.7, 0), (0.0105, 0.006, 0, 0.9, 0), (-0.0020, 0.0008, 0.0036, -0.9, 0.2), (0.0050, 0.0050, 0.0036, 0.4, -0.3))):
        F.bean("b%d" % i, 3, T((x, y, z)) @ tilt(0.25, t, a))


def olive():
    pipe([(-0.0235, 0, 0.0108), (0.026, 0, 0.0262)], 0.0008, solid("pick", "d9b070", 0.6))
    for i, x in enumerate((-0.0098, 0.0098)):
        F.olive("o%d" % i, K, T((x, 0, 0.0182 + x * 0.311)) @ tilt(0, -0.30, 0) @ Matrix.Diagonal((1.05, 1, 1.05, 1)) @ R((-0.25, 0.3)[i], 4, "X"))


def cream():
    ware = solid("jug", "3f8f94", 0.15, coat=0.7)
    prof = [(0, 0), (0.024, 0), (0.0255, 0.002), (0.034, 0.022), (0.0345, 0.032), (0.026, 0.056), (0.0275, 0.068), (0.0258, 0.068), (0.0242, 0.056), (0.032, 0.030), (0.022, 0.006), (0, 0.005)]

    def lip(a, r, z):
        k = max(0, (z - 0.050) / 0.018) * max(0, math.cos(a - 1.45)) ** 6
        return r + 0.012 * k, z + 0.004 * k
    turned(prof, ware, mod=lip)
    turned([(0, 0.050), (0.0255, 0.050), (0.0262, 0.0625), (0, 0.0625)], solid("cream", "fffdf6", 0.2, coat=0.4), mod=lip)
    pipe([(-0.0255, 0, 0.060), (-0.040, 0, 0.061), (-0.046, 0, 0.048), (-0.042, 0, 0.032), (-0.031, 0, 0.022)], 0.0036, ware)
    turned([(0.0352, 0.0265), (0.0357, 0.0280), (0.0357, 0.0310), (0.0352, 0.0325)], solid("jug_band", "f7ecd0", 0.3))


def ice_cubes():
    m = clear()
    for at, t in (((-0.0165, 0.006, 0.0145), (0, 0, 0.35)), ((0.0165, -0.002, 0.0145), (0, 0, -0.3)), ((0.001, 0.002, 0.0420), (0.15, 0.2, 0.9))):
        cube(0.028, at, m, t, 0.14)


def ice_crushed():
    rnd = random.Random(4)
    m = clear("shard", "f4fcff", 0.10)
    white = solid("frost", "e4f3f8", 0.3, coat=0.6)
    for i in range(95):
        q = rnd.random() ** 0.5
        a = rnd.random() * TAU
        r = 0.036 * q
        z = 0.027 * (1 - q ** 1.7) * rnd.uniform(0.3, 1.0) + 0.003
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rnd.uniform(0.0042, 0.0070))
        for v in bm.verts:
            v.co *= rnd.uniform(0.65, 1.15)
        bmesh.ops.transform(bm, matrix=T((r * math.cos(a), r * math.sin(a), z)), verts=bm.verts)
        paint(S._new_obj("shard", bm, "bone", smooth=False), white if i % 3 == 0 else m)


def strawberry():
    red = B._mat("x_straw", lambda nt: B._principled(nt, B._lin("d8182a"), 0.28, coat=0.4))
    seed, leaf = solid("seed", "f4cf6a", 0.5), solid("calyx", "4f9a3a", 0.6)
    for at, t, s in (((-0.012, 0.010, 0.019), (0.2, 0.12, 0.3), 1.0), ((0.015, -0.007, 0.0165), (-0.15, -0.35, -0.2), 0.88)):
        M = T(at) @ tilt(*t) @ Matrix.Scale(s, 4)
        n = 30

        def rr(z):
            q = (z + 0.019) / 0.036
            return 0.0165 * math.sin(math.pi * min(max(q, 0), 1) ** 0.62) ** 0.75
        turned([(rr(-0.019 + 0.036 * i / n) if 0 < i < n else 0, -0.019 + 0.036 * i / n) for i in range(n + 1)], red, matrix=M)
        for i in range(7):
            z = -0.013 + 0.0042 * i
            c = max(4, int(rr(z) * 640))
            for j in range(c):
                a = TAU * (j + 0.5 * (i % 2)) / c
                ball(0.00085, M @ Vector((rr(z) * math.sin(a), -rr(z) * math.cos(a), z)), seed, 0.8, 0.8, 1.4, 8)
        ms = F.Mesh()
        for i in range(8):
            F.blade(ms, 0.013, 0.007, 0.9, "mint_leaf", M @ T((0, 0, 0.0165)) @ R(TAU * i / 8, 4, "Z") @ R(1.35, 4, "X"), rows=6, cols=2)
        ms.done("calyx", None, mat="food_leaf", closed=False, crisp=0)
        pipe([M @ Vector((0, 0, 0.016)), M @ Vector((0.002, 0, 0.026))], 0.0011, leaf)


def drupes(colour, glint):
    m = B._mat("x_drupe" + colour, lambda nt: B._principled(nt, B._lin(colour), 0.25, coat=0.5))
    for at, t, s in (((-0.0105, 0.008, 0), (0, 0.1, 0), 1.0), ((0.0115, -0.004, 0), (0, -0.2, 0.7), 0.95)):
        M = T(at) @ tilt(*t) @ Matrix.Scale(s, 4)
        ball(0.0078, M @ Vector((0, 0, 0.011)), m, 1, 1, 1.25)
        for i in range(6):
            z = 0.0030 + 0.0034 * i
            r = 0.0088 * math.sqrt(max(0.05, 1 - ((z - 0.0085) / 0.0135) ** 2))
            c = max(4, int(r * TAU / 0.0046))
            for j in range(c):
                a = TAU * (j + 0.5 * (i % 2)) / c
                ball(0.00275, M @ Vector((r * math.sin(a), -r * math.cos(a), z)), m, segs=12)
        ball(0.0030, M @ Vector((0, 0, 0.0215)), m, segs=12)


def cranberry():
    m = B._mat("x_cran", lambda nt: B._principled(nt, B._lin("b8101f"), 0.18, coat=0.6, ramp=((60, 60, 60), B._lin("8a0a18"), B._lin("d8202c"))))
    for x, y, z in ((-0.0105, 0.004, 0.007), (0.0040, 0.007, 0.007), (0.0125, -0.003, 0.007), (-0.0035, -0.008, 0.007), (0.0010, 0.0005, 0.0185)):
        ball(0.0078, (x, y, z), m, 1, 1, 0.95)
    M = F.Mesh()
    for a in (0.5, -0.55):
        F.blade(M, 0.022, 0.011, 0.8, "mint_leaf", T((0, 0, 0.022)) @ R(a, 4, "Y") @ R(0.4, 4, "X"), rows=9, cols=4)
    M.done("l", None, mat="food_leaf", closed=False, crisp=0)


def round_fruit(low, high, dent=0.012, r=0.036, squash=0.92, leaf=True, blush=None, stem=0.018):
    m = B._mat("x_round" + low, lambda nt: B._principled(nt, B._lin(low), 0.32, coat=0.3, ramp=((14, 14, 9), B._lin(low), B._lin(high))))
    n = 48
    prof = []
    for i in range(n + 1):
        a = math.pi * i / n
        rr = r * math.sin(a) * (1 + 0.06 * math.cos(a) * -1)
        z = r * squash * (1 - math.cos(a)) - dent * math.exp(-((math.pi - a) / 0.33) ** 2) + dent * 0.4 * math.exp(-(a / 0.3) ** 2)
        prof.append((rr if 0 < i < n else 0, z))
    turned(prof, m)
    top = prof[-1][1]
    pipe([(0, 0, top - 0.001), (0.002, 0, top + stem * 0.6), (0.006, 0, top + stem)], [0.0016, 0.0013, 0.0019], solid("twig", "5a3a1e", 0.8))
    if leaf:
        M = F.Mesh()
        F.blade(M, 0.040, 0.020, 0.7, "mint_leaf", T((0.002, -0.002, top + stem * 0.35)) @ R(1.05, 4, "Y"), rows=9, cols=4)
        M.done("l", None, mat="food_leaf", closed=False, crisp=0)


def mango():
    m = B._mat("x_mango", lambda nt: B._principled(nt, B._lin("f2a22c"), 0.32, coat=0.3, ramp=((13, 13, 13), B._lin("e0502c"), B._lin("f7b83a"))))
    ball(0.036, (0, 0, 0.030), m, 1.28, 0.85, 0.92).data.transform(R(-0.25, 4, "Y"))
    pipe([(-0.043, 0, 0.040), (-0.049, 0, 0.044)], 0.002, solid("twig", "5a3a1e", 0.8))
    M = F.Mesh()
    F.blade(M, 0.05, 0.019, 0.6, "mint_leaf", T((-0.044, -0.004, 0.042)) @ R(0.75, 4, "Y"), rows=9, cols=4)
    M.done("l", None, mat="food_leaf", closed=False, crisp=0)


def watermelon():
    rind, white, flesh, seed = solid("melon_rind", "2f7a34", 0.35, ramp=((90, 6, 6), B._lin("1f5a28"), B._lin("6aa84a"))), solid("melon_white", "eaf3cc", 0.4), solid("melon", "ea3a48", 0.35, ramp=((90, 90, 90), B._lin("dc2c3c"), B._lin("f4606a"))), solid("pip", "1c100c", 0.3)
    for r0, r1, m, t in ((0.0, 0.050, flesh, 0.016), (0.050, 0.054, white, 0.016), (0.054, 0.058, rind, 0.0162)):
        n = 40
        a0, a1 = math.radians(-155), math.radians(-25)
        pts = [(r1 * math.cos(a0 + (a1 - a0) * i / n), r1 * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        pts += [(r0 * math.cos(a1 - (a1 - a0) * i / n), r0 * math.sin(a1 - (a1 - a0) * i / n)) for i in range(n + 1)] if r0 else [(0, 0)]
        paint(S.prism("slice", pts, -t / 2, t / 2, "bone"), m)
    for x, z in ((-0.018, -0.022), (0.0, -0.032), (0.018, -0.022), (-0.008, -0.015), (0.010, -0.013), (-0.026, -0.030 + 0.006), (0.027, -0.028 + 0.004)):
        ball(0.0019, (x, -0.0082, z), seed, 0.8, 0.4, 1.4, 12)


def basil():
    M = F.Mesh()
    for z, length, lean, bend, off in ((0.004, 0.036, 1.0, 1.1, 0.2), (0.014, 0.034, 0.72, 1.1, 1.75), (0.022, 0.024, 0.4, 0.9, 0.5)):
        for s in range(2):
            m = T((0, 0, z)) @ R(off + s * math.pi, 4, "Z") @ R(lean, 4, "X") @ T((0, 0, 0.003))
            F.blade(M, length, length * 0.72, bend, "mint_leaf", m, rows=16, cols=6, fold=0.05, curl=-0.35, profile=lambda t: max(0.05, math.sin(math.pi * min(1, t * 0.96 + 0.03) ** 0.72)) ** 0.7 if t < 1 else 0)
    M.done("l", None, mat="food_leaf", closed=False, crisp=0)
    F.tube("s", [(0.001, 0, -0.016), (0, 0, 0), (0, 0, 0.024)], 0.0016, "stem_green", K)


def rosemary():
    M = F.Mesh()
    rnd = random.Random(2)
    for i in range(64):
        z = 0.012 + 0.066 * i / 64
        F.blade(M, 0.0175 * (1.1 - 0.45 * i / 64), 0.0022, 0.35, "pine_leaf", T((0.006 * math.sin(z * 30), 0, z)) @ R(i * 2.4, 4, "Z") @ R(rnd.uniform(0.6, 0.95), 4, "X"), rows=4)
    M.done("l", None, mat="food_leaf", closed=False, crisp=0)
    F.tube("s", [(0.006 * math.sin(z * 30), 0, z) for z in (0.0, 0.02, 0.04, 0.06, 0.078)], 0.0014, "stem_brown", K)


def chili():
    red, green = solid("chili", "d01a18", 0.18, coat=0.6), solid("chili_cap", "4f8a34", 0.5)
    pts = [Vector((0.040 * t - 0.018, 0, 0.066 * (1 - t) ** 1.35 + 0.004)) for t in [q / 20 for q in range(21)]]
    pipe(pts, [0.0100 * (1 - t) ** 0.62 * min(1, 0.72 + t * 3) + 0.0004 for t in [q / 20 for q in range(21)]], red, 28)
    d = (pts[0] - pts[1]).normalized()
    pipe([pts[0] - d * 0.002, pts[0] + d * 0.003, pts[0] + d * 0.008, pts[0] + d * 0.024 + Vector((0.006, 0, 0))], [0.0088, 0.0072, 0.0026, 0.0021], green)


def salt():
    turned([(0, 0), (0.020, 0), (0.030, 0.010), (0.036, 0.018), (0.034, 0.018), (0.027, 0.010), (0, 0.006)], solid("dish", "a8622c", 0.4, coat=0.3, ramp=((30, 30, 200), B._lin("7a4420"), B._lin("b8743a"))))
    turned([(0, 0.010), (0.0325, 0.0150), (0.022, 0.0215), (0.010, 0.0285), (0, 0.0300)], solid("salt", "ffffff", 0.6, bump=((800, 800, 800), 0.0018)))


def star_anise():
    pod, seed = B._mat("x_anise", lambda nt: B._principled(nt, B._lin("7a3e1c"), 0.6, bump=((300, 300, 300), 0.0006), ramp=((160, 160, 160), B._lin("5a2a12"), B._lin("9a5a2c")))), solid("anise_seed", "c8843a", 0.15, coat=0.8)
    for i in range(8):
        M = tilt(0.95, 0, 0) @ R(TAU * i / 8, 4, "Z")
        o = ball(0.0056, (0.0115, 0, 0), pod, 1.75, 0.62, 0.9)
        cut = ball(0.0046, (0.0115, 0, 0.0036), pod, 1.75, 0.42, 0.9)
        m = o.modifiers.new("c", "BOOLEAN")
        m.operation, m.object = "DIFFERENCE", cut
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier="c")
        bpy.data.objects.remove(cut)
        o.data.transform(M)
        ball(0.0021, (0.0118, 0, 0.0014), seed, 1.4, 0.75, 1).data.transform(M)


def orchid():
    F.orchid("o", K)


FOOD = {"lime": lambda: citrus("lime"), "lemon": lambda: citrus("lemon"), "orange": lambda: citrus("orange"), "grapefruit": lambda: citrus("grapefruit"),
        "pineapple": pineapple, "passion_fruit": passion, "coconut": coconut, "banana": banana, "cherry": cherry, "mint": mint, "cucumber": cucumber,
        "ginger": ginger, "cinnamon": cinnamon, "nutmeg": nutmeg, "vanilla": vanilla, "egg": egg, "sugar": sugar, "coffee": coffee, "olive": olive,
        "cream": cream, "ice_cubes": ice_cubes, "ice_crushed": ice_crushed, "strawberry": strawberry, "raspberry": lambda: drupes("d82448", ""),
        "blackberry": lambda: drupes("2a1034", ""), "cranberry": cranberry, "apple": lambda: round_fruit("d02a24", "e8b83a"),
        "peach": lambda: round_fruit("f29a4a", "ee6a4a", 0.009, 0.034, 0.96), "mango": mango, "watermelon": watermelon, "basil": basil, "rosemary": rosemary,
        "chili": chili, "salt": salt, "star_anise": star_anise, "orchid": orchid}
WIDER = 1.24          # bottles are drawn this much stouter than life: at the size of a line of writing a true one is a sliver
# what stands at a bottle's foot, so one syrup is not another: the sizes are the pictures', not life's
FOOT = {"syrup_cinnamon": lambda: [F.cinnamon("c%d" % i, K, T((0.043 + 0.018 * i, -0.040, 0.034)) @ R(0.12 - 0.2 * i, 4, "Y"), 0.09, 1.7) for i in range(2)],
        "syrup_vanilla": lambda: [vanilla_flower(T((0.045, -0.055, 0.035)) @ Matrix.Scale(1.5, 4))],
        "syrup_ginger": lambda: [_scaled(ginger, T((0.045, -0.055, 0)) @ Matrix.Scale(0.75, 4))],
        "ginger_beer": lambda: [_scaled(ginger, T((0.040, -0.050, 0)) @ Matrix.Scale(0.68, 4))],
        "syrup_passion": lambda: [F.half_fruit("p", "passion", K, T((0.045, -0.055, 0.028)) @ tilt(1.15, 0, 0.15))],
        "syrup_raspberry": lambda: [_scaled(lambda: drupes("d82448", ""), T((0.042, -0.055, 0)) @ Matrix.Scale(1.7, 4))],
        "syrup_grenadine": lambda: [_scaled(cranberry, T((0.042, -0.055, 0)) @ Matrix.Scale(1.5, 4))],
        "syrup_orgeat": lambda: [_almonds()],
        "syrup_demerara": lambda: [_scaled(lambda: _cubes("b8783a"), T((0.042, -0.055, 0)) @ Matrix.Scale(1.25, 4))],
        "syrup_simple": lambda: [_scaled(lambda: _cubes("fffdf8"), T((0.042, -0.055, 0)) @ Matrix.Scale(1.25, 4))],
        "bitters_orange": lambda: [F.half_fruit("o", "orange", K, T((0.036, -0.040, 0.024)) @ tilt(1.15, 0, 0.15), r=0.024)],
        "lime_cordial": lambda: [F.half_fruit("l", "lime", K, T((0.045, -0.050, 0.025)) @ tilt(1.15, 0, 0.15))],
        "lemonade": lambda: [F.half_fruit("l", "lemon", K, T((0.042, -0.050, 0.026)) @ tilt(1.15, 0, 0.15))],
        "jug_apple": lambda: [_scaled(FOOD["apple"], T((0.052, -0.060, 0)) @ Matrix.Scale(0.8, 4))],
        "jug_tomato": lambda: [_scaled(lambda: round_fruit("d8281c", "e84a2c", 0.007, 0.036, 0.8, False, None, 0.006), T((0.052, -0.060, 0)) @ Matrix.Scale(0.8, 4))],
        "juice_cranberry": lambda: [_scaled(cranberry, T((0.050, -0.060, 0)) @ Matrix.Scale(1.6, 4))]}


def _scaled(make, m):
    was = set(bpy.data.objects)
    make()
    for o in set(bpy.data.objects) - was:
        o.data.transform(m)


def _cubes(c):
    m = solid("cubes" + c, c, 0.55, bump=((900, 900, 900), 0.0012))
    for at, t in (((-0.0105, 0.004, 0.0085), 0.35), ((0.0100, -0.001, 0.0085), -0.25), ((0.0, 0.0015, 0.0258), 0.75)):
        cube(0.017, at, m, (0, 0, t), 0.06)


def _almonds():
    m = B._mat("x_almond", lambda nt: B._principled(nt, B._lin("a8622c"), 0.6, bump=((200, 200, 700), 0.0008), ramp=((160, 160, 60), B._lin("8a4a1e"), B._lin("c4823e"))))
    for x, y, a, z in ((0.032, -0.052, 0.5, 0.009), (0.056, -0.050, -0.6, 0.009), (0.045, -0.062, 1.5, 0.009), (0.045, -0.052, 0.1, 0.022)):
        ball(0.011, (0, 0, 0), m, 0.95, 1.6, 0.75).data.transform(T((x, y, z)) @ tilt(0.2, 0, a))


ORDER = [k["name"] for k in KINDS] + ["syrup_simple", "syrup_demerara", "syrup_grenadine", "syrup_orgeat", "juice_cranberry"] + [k["name"] for k in PICTURED] + list(FOOD)

# ---------------------------------------------------------------- the studio
sc = bpy.context.scene
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.refresh_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = 160
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 20
sc.cycles.transmission_bounces = 16
sc.cycles.caustics_refractive = False
sc.cycles.blur_glossy = 0.5
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.color_mode = "RGBA"
BIG = 512
sc.render.resolution_x = sc.render.resolution_y = BIG
w = bpy.data.worlds.new("studio")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (1.0, 0.965, 0.89, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.62
sc.world = w
cam = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
cam.data.type = "ORTHO"
cam.data.clip_start = 0.001
sc.collection.objects.link(cam)
sc.camera = cam
key = bpy.data.objects.new("key", bpy.data.lights.new("key", "SUN"))
key.data.energy, key.data.angle = 2.3, 0.5
key.rotation_euler = (0.75, 0.0, -0.65)
sc.collection.objects.link(key)


def board(name, size, colour, power):
    me = bpy.data.meshes.new(name)
    x, y = size[0] / 2, size[1] / 2
    me.from_pydata([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    out, e = m.node_tree.nodes.new("ShaderNodeOutputMaterial"), m.node_tree.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value, e.inputs[1].default_value = (*colour, 1), power
    m.node_tree.links.new(e.outputs[0], out.inputs[0])
    me.materials.append(m)
    o.visible_camera = o.visible_shadow = o.visible_diffuse = False
    return o


# dark boards either side of the glass draw its edges; a bright strip at the left lays the long highlight
DARK = [board("dark", (1, 1), (0.10, 0.06, 0.04), 1.0) for _ in range(2)]
STRIP = board("strip", (1, 1), (1, 1, 1), 5.0)
STRIP.visible_transmission = False
studio = set(bpy.data.objects)
sheet = np.zeros((math.ceil(len(ORDER) / ACROSS) * CELL, ACROSS * CELL, 4), dtype=float)
if os.path.exists(SHEET):
    old = load(SHEET).astype(float)
    if old.shape[1] == sheet.shape[1]:
        h = min(old.shape[0], sheet.shape[0])
        sheet[:h] = old[:h]
for m in (S.mat("food"), S.mat("food_leaf")):
    b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    b.inputs["Coat Weight"].default_value = 0.25 if m.name == "food" else 0.0
    b.inputs["Subsurface Weight"].default_value = 0.12
    b.inputs["Subsurface Radius"].default_value = (0.004, 0.003, 0.0015)
shelf = 0
for n, name in enumerate(ORDER):
    was = set(bpy.data.objects)
    bottle = name in BY_NAME
    if bottle:
        root = B.fine(BY_NAME[name])
        s = 1.0 if name == "honey" else WIDER
        root.scale = (s, s, 1)
        if name in FOOT:
            FOOT[name]()
    else:
        FOOD[name]()
    new = [o for o in bpy.data.objects if o not in was]
    holder = bpy.data.objects.new(name, None)
    sc.collection.objects.link(holder)
    for o in new:
        if o.parent is None or o.parent not in new:
            o.parent = holder
    bpy.context.view_layer.update()
    if not only or name in only:
        w.node_tree.nodes["Background"].inputs[1].default_value = 0.95 if bottle else 0.66
        key.data.energy = 1.7 if bottle else 2.4
        dep = bpy.context.evaluated_depsgraph_get()
        pts = []
        for o in new:
            if o.type == "MESH":
                e = o.evaluated_get(dep)
                pts += [e.matrix_world @ v.co for v in e.data.vertices]
        up = 0.16 if bottle and name != "honey" else 0.42
        look = Vector((0, math.cos(up), -math.sin(up)))
        over = Vector((0, math.sin(up), math.cos(up)))
        xs, ys = [p.x for p in pts], [p.dot(over) for p in pts]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        span = max(max(xs) - min(xs), max(ys) - min(ys))
        cam.location = Vector((cx, 0, 0)) + over * cy - look * 1.0
        cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = span * 1.07
        mid = Vector((cx, 0, (min(p.z for p in pts) + max(p.z for p in pts)) / 2))
        half = (max(xs) - min(xs)) / 2
        for d, sx in zip(DARK, (-1, 1)):
            d.location, d.rotation_euler, d.scale = mid + Vector((sx * (half + span * 0.34), span * 0.42, 0)), (math.pi / 2, 0, sx * -0.9), (span * 0.55, span * 1.6, 1)
        STRIP.location, STRIP.rotation_euler, STRIP.scale = mid + Vector((-span * 1.1, -span * 1.2, span * 0.3)), (math.pi / 2, 0, -0.74), (span * 0.35, span * 1.3, 1)
        sc.render.filepath = os.path.join(HERE, "__pycache__", "one.png")
        bpy.ops.render.render(write_still=True)
        a = load(sc.render.filepath).astype(float)
        k = BIG // (CELL - 8)
        a[..., :3] *= a[..., 3:]                                       # shrink with the colour weighed by how solid it is
        yy = np.linspace(0, BIG, CELL - 8 + 1).astype(int)
        small = np.add.reduceat(np.add.reduceat(a, yy[:-1], axis=0), yy[:-1], axis=1)
        cnt = np.outer(np.diff(yy), np.diff(yy))[..., None]
        small = small / cnt
        # a last touch of sharpness: these are seen very small
        soft = small.copy()
        for ax in (0, 1):
            soft = (np.roll(soft, 1, ax) + soft * 2 + np.roll(soft, -1, ax)) / 4
        crisp = np.clip(small + 0.45 * (small - soft), 0, 1)
        alpha = np.clip(small[..., 3:], 0, 1)
        rgb = np.where(alpha > 0.004, crisp[..., :3] / np.maximum(alpha, 0.004), 0)
        c, r = n % ACROSS, n // ACROSS
        cell = np.zeros((CELL, CELL, 4))
        cell[4:-4, 4:-4] = np.concatenate([np.clip(rgb, 0, 1), alpha], axis=-1)
        sheet[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = cell
        print("PICTURE", n, name, flush=True)
    holder.location = ((n % ACROSS) * 0.25, (n // ACROSS) * 0.4 + 1.0, 0)      # out of the studio, set out to look at
    for o in [holder] + new:
        o.hide_render = True
save(SHEET, sheet[..., :3], sheet[..., 3])
with open(os.path.join(ROOT, "scripts", "ingredient_cells.gd"), "w", newline="\n") as f:
    f.write("class_name IngredientCells\nextends RefCounted\n## Which cell of textures/ingredients.png is which. Written by tools/render_ingredients.py: do not edit.\n\n")
    f.write("const ACROSS := %d\nconst CELL := %d\nconst NAMES: PackedStringArray = [\n" % (ACROSS, CELL))
    for i in range(0, len(ORDER), 8):
        f.write("\t" + ", ".join('"%s"' % q for q in ORDER[i:i + 8]) + ",\n")
    f.write("]\n")
if not only:
    for o in bpy.data.objects:
        o.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ingredients.blend"), compress=True)
print("PICTURES", len(ORDER))
