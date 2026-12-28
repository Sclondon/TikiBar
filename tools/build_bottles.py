# Every kind of bottle for the back shelves (bottle_kinds.py), life size, foot at the origin, label facing -Y.
#   blender -b --factory-startup --python tools/build_bottles.py       (after make_bottle_atlas.py)
# Saves tools/bottles.blend and exports models/bottles.glb: one object bottle_<kind> each, all on one material and one
# picture (textures/bottles.png), so the game can melt a whole shelf-full into a single draw.
import bpy, math, os, sys
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S
from bottle_kinds import KINDS, COLS, ROWS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.clear_scene()
SEGS = 16  # a multiple of 8, so square bottles keep their corners


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


for n, kd in enumerate(KINDS):
    r, h, nr = kd["r"], kd["h"], kd["nr"]
    z_sh, z_nk = kd["body"] * h, kd["neck"] * h
    cr, ch, _c = kd["cap"]
    z_cap = h * (1 - ch)
    prof = [(0, 0), (r * 0.9, 0), (r, 0.006)]
    if kd["waist"]:
        for i in range(1, 5):
            prof.append((r, z_sh * i / 5))
    prof.append((r, z_sh))
    for i in range(1, 5):
        t = i / 4
        prof.append((r + (nr - r) * smooth(t), z_sh + (z_nk - z_sh) * t))
    prof += [(nr, z_cap), (cr, z_cap + 0.0005), (cr, h - 0.002), (cr * 0.88, h), (0, h)]

    def shaped(a, rr, z, kd=kd, z_sh=z_sh, z_nk=z_nk, r=r, z_cap=z_cap, h=h):
        body = 1.0 - smooth((z - z_sh) / (z_nk - z_sh))  # square and flat only below the neck
        if kd["waist"]:
            at, amount = kd["waist"]
            rr *= 1 + amount * math.exp(-((z / h - at) / 0.09) ** 2) * body
        ca, sa = abs(math.cos(a)), abs(math.sin(a))
        sq = kd["sq"] * body
        if sq > 0:
            p = 2 + 7 * sq  # rounded square, the same width across the flats
            rr *= (1 - sq * 0.06) / max((ca ** p + sa ** p) ** (1 / p), 1e-6)
        if kd["flat"] < 1:
            f = 1 + (kd["flat"] - 1) * body
            rr *= math.hypot(sa, ca * f)
        return rr, z

    o = S.lathe("bottle_" + kd["name"], prof, "bottles", segs=SEGS, mod=shaped, matrix=Matrix.Rotation(math.pi, 4, "Z"))
    # the picture: u stays round the bottle (front in the middle after the half turn), v becomes the height
    c, row = n % COLS, n // COLS
    me = o.data
    uv = me.uv_layers.active.data
    for p in me.polygons:
        for li in p.loop_indices:
            z = me.vertices[me.loops[li].vertex_index].co.z / h
            u = 0.02 + 0.96 * uv[li].uv[0]
            uv[li].uv = ((c + u) / COLS, 1 - (row + 1 - (0.008 + 0.984 * z)) / ROWS)
    o.location = ((n % 10) * 0.16, (n // 10) * 0.3, 0)  # spread out to look at; the game reads each at its own origin

S.export(os.path.join(HERE, "bottles.blend"), os.path.join(ROOT, "models", "bottles.glb"), join=False, images=False)
print("KINDS", len(KINDS), "TRIS", sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons))
