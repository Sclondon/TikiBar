# The two small brass lamps in the planter at a totem's foot, tilted up at it, and the haze of their light.
#   blender -b --factory-startup --python tools/build_totem_uplight.py
# Saves tools/totem_uplight.blend, exports models/totem_uplight.glb. The origin is the totem's own foot (it faces -Y), so it
# goes on the same place_totem_ marks. Lamp places must match LAMPS in tools/bake_totem_light.py.
# Materials: brass, and totem_halo (added light, in the mood's colour: the lenses and one card of haze before the foot).
import bpy, bmesh, math, os, sys
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
S.MATS["totem_halo"] = (None, (1.0, 0.62, 0.32), 1.0, 0.5, 1.0)
S.clear_scene()
LAMPS = ((-.40, -.50, .13), (.40, -.50, .13))


def lit(name, pts, uvs):
    """A flat face of light; uvs are places on textures/halo.png (its middle is the bright part)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    for l, t in zip(f.loops, uvs):
        l[uv].uv = t
    return S._new_obj(name, bm, "totem_halo", smooth=False)


for k, p in enumerate(LAMPS):
    at = Vector(p)
    aim = (Vector((p[0] * .25, -.12, 1.15)) - at).normalized()
    turn = Matrix.Translation(at) @ Vector((0, 0, 1)).rotation_difference(aim).to_matrix().to_4x4()
    S.lathe("lamp_can_%d" % k, [(0, -.135), (.040, -.135), (.052, -.10), (.054, -.02), (.068, -.012), (.070, .004), (.058, .004), (.052, -.016), (0, -.018)],
            "brass", segs=12, matrix=turn, u_repeat=2, v_scale=3)
    S.lathe("lamp_spike_%d" % k, [(0, 0), (.014, 0), (.014, .075), (0, .075)], "brass", segs=6,
            matrix=Matrix.Translation(at - aim * .10 - Vector((0, 0, .075))))
    ring = [turn @ Vector((.054 * math.cos(math.tau * i / 10), .054 * math.sin(math.tau * i / 10), -.010)) for i in range(10)]
    lit("lamp_lens_%d" % k, ring, [(.5 + .10 * math.cos(math.tau * i / 10), .5 + .10 * math.sin(math.tau * i / 10)) for i in range(10)])
    # its haze: a card that leans back with the beam, from the lens up the totem
    w, h = .46, 1.7
    foot = at + Vector((0, 0, -.02))
    top = foot + Vector((-p[0] * .55, .02, h))
    lit("lamp_haze_%d" % k, [foot + Vector((-w * .55, 0, 0)), foot + Vector((w * .55, 0, 0)), top + Vector((w, 0, 0)), top + Vector((-w, 0, 0))],
        [(.12, .5), (.88, .5), (1, 1), (0, 1)])
S.export(os.path.join(HERE, "totem_uplight.blend"), os.path.join(ROOT, "models", "totem_uplight.glb"), images=False)
for o in bpy.data.objects:
    if o.type == "MESH":
        print("UPLIGHT", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), "triangles")
