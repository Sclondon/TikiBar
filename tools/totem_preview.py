# Quick picture of the carving itself (a heavy mesh, before it is made light), for designing.
#   blender -b --factory-startup --python tools/totem_preview.py -- <out.png, full path> [abcd] [turn degrees] [middle height,tall]
import bpy, os, sys, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import totem_designs as T
from totem_skin import Skin
import look_kit

a = sys.argv[sys.argv.index("--") + 1:]
out, which = a[0], a[1] if len(a) > 1 else "abcd"
turn = float(a[2]) if len(a) > 2 else 0
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for i, k in enumerate(which):
    t = time.time()
    S = Skin(T.ALL[k](cols=768, step=.0028), 10 + ord(k))
    C = S.colour()
    H, W = S.R.shape
    idx = np.arange(H * W).reshape(H, W)
    nx = np.roll(idx, -1, 1)
    q = np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4).astype(np.int32)
    me = bpy.data.meshes.new(k)
    me.vertices.add(H * W)
    me.vertices.foreach_set("co", S.P.astype(np.float32).ravel())
    me.loops.add(q.size)
    me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
    me.update()
    me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    lin = np.where(C <= .04045, C / 12.92, ((C + .055) / 1.055) ** 2.4)
    ca.data.foreach_set("color", np.concatenate([lin, np.ones((H, W, 1))], -1).astype(np.float32).ravel())
    o = bpy.data.objects.new(k, me)
    bpy.context.scene.collection.objects.link(o)
    o.location.x = (i - (len(which) - 1) / 2) * 1.05
    o.rotation_euler.z = math.radians(turn)
    m = bpy.data.materials.new(k)
    m.use_nodes = True
    n = m.node_tree.nodes.new("ShaderNodeVertexColor")
    n.layer_name = "Col"
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    m.node_tree.links.new(n.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .55
    me.materials.append(m)
    print("CARVED", k, S.R.shape, "r", S.R.min(), S.R.max(), round(time.time() - t, 1), "s")
z = [float(v) for v in a[3].split(",")] if len(a) > 3 else (1.8, 3.8)
look_kit.ready()
look_kit.bar_lights()
look_kit.shoot(out, (0, 0, z[0]), z[1], 1.05 * len(which) + .1)
