# Pictures of every separate mesh in a .blend, lit and with its picture on: front, left, back, right, above (and below),
# one row each, several rows to a sheet. Faces turned the wrong way show as holes for closed materials.
#   blender -b tools/garnishes.blend --python tools/look_each.py -- <full path to an out dir> [cell px] [name name ...]
import bpy, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out, px, only = argv[0], int(argv[1]) if len(argv) > 1 else 260, argv[2:]
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.refresh_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = 24
sc.cycles.use_denoising = True
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = sc.render.resolution_y = px
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.36, 0.30, 1)
sc.world = w
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 2.6
sun.data.angle = 0.3
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
cam.data.lens = 60
cam.data.clip_start = 0.001
sc.collection.objects.link(cam)
sc.camera = cam
for m in bpy.data.materials:       # one-sided materials: a face seen from behind is see-through
    if m.use_nodes and m.name != "food_leaf":
        nt = m.node_tree
        outn = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        shader = outn.inputs["Surface"].links[0].from_socket
        mixn, geo, clear = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(geo.outputs["Backfacing"], mixn.inputs[0])
        nt.links.new(shader, mixn.inputs[1])
        nt.links.new(clear.outputs[0], mixn.inputs[2])
        nt.links.new(mixn.outputs[0], outn.inputs["Surface"])
meshes = [o for o in bpy.data.objects if o.type == "MESH" and (not only or o.name in only)]
rows, sheet = [], 0


def flush():
    global rows, sheet
    if not rows:
        return
    a = np.concatenate(rows[::-1], axis=0)
    im = bpy.data.images.new("s", a.shape[1], a.shape[0])
    im.pixels.foreach_set(a.ravel())
    im.filepath_raw = os.path.join(out, "each_%d.png" % sheet)
    im.file_format = "PNG"
    im.save()
    print("SHEET", im.filepath_raw)
    rows, sheet = [], sheet + 1


for o in meshes:
    for q in bpy.data.objects:
        if q.type == "MESH":
            q.hide_render = q is not o
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    lo, hi = (Vector([f(p[i] for p in pts) for i in range(3)]) for f in (min, max))
    mid, reach = (lo + hi) / 2, (hi - lo).length * 1.75
    shots = []
    for d in ((0, -1, 0.15), (-1, 0, 0.15), (0, 1, 0.15), (1, 0, 0.15), (0, -0.25, 1), (0, -0.4, -1)):
        d = Vector(d).normalized()
        cam.location = mid + d * reach
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sun.rotation_euler = (-(d + Vector((-0.4, 0, 0.9)))).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, "_one.png")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath, check_existing=False)
        a = np.empty(px * px * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        shots.append(a.reshape(px, px, 4))
        bpy.data.images.remove(im)
    rows.append(np.concatenate(shots, axis=1))
    if len(rows) == 5:
        flush()
flush()
