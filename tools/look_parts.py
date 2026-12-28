# Pictures of each model in a library .blend (each an empty with its parts under it): front, left, back, right and above,
# side by side, framed to fit.
#   blender -b tools/decor.blend --python tools/look_parts.py -- <out dir> [name name ...]     (full path for the out dir)
import bpy, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out, only = argv[0], argv[1:]
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity = "STUDIO", "TEXTURE", True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = sc.render.resolution_y = 420
cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
cam.data.lens = 60
sc.collection.objects.link(cam)
sc.camera = cam
groups = [o for o in bpy.data.objects if o.type == "EMPTY" and o.children]
for g in groups:
    if only and g.name not in only:
        continue
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = o.parent is not g
    pts = [o.matrix_world @ v.co for o in g.children for v in o.data.vertices]
    lo, hi = (Vector([f(p[i] for p in pts) for i in range(3)]) for f in (min, max))
    mid, reach = (lo + hi) / 2, (hi - lo).length * 1.75
    shots = []
    for d in ((0, -1, 0.2), (-1, 0, 0.2), (0, 1, 0.2), (1, 0, 0.2), (0, -0.25, 1)):
        d = Vector(d).normalized()
        cam.location = mid + d * reach
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, "_one.png")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath, check_existing=False)
        a = np.empty(420 * 420 * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        shots.append(a.reshape(420, 420, 4))
        bpy.data.images.remove(im)
    row = np.concatenate(shots, axis=1)
    im = bpy.data.images.new("row", row.shape[1], row.shape[0])
    im.pixels.foreach_set(row.ravel())
    im.filepath_raw = os.path.join(out, g.name + ".png")
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
