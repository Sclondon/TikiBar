# Stills of the holograms' loops: four moments from the front, one from the side, one from above, in one row each.
#   blender -b tools/holo_jelly.blend --python tools/look_holograms.py -- <full path to an out dir> <name>
import bpy, sys, os
from mathutils import Vector
out, name = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.show_cavity = True
sc.render.resolution_x = sc.render.resolution_y = 360
cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
sc.collection.objects.link(cam)
sc.camera = cam
mid = Vector((0, 0, 0.1 if name == "parrot" else 0.4))
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.data.objects if o.type == "MESH")
for i, (f, d) in enumerate(((0, (0, -1, 0.1)), (8, (0, -1, 0.1)), (16, (0, -1, 0.1)), (40, (0, -1, 0.1)), (0, (1, 0, 0.1)), (0, (0.2, -0.3, 1)))):
    sc.frame_set(f)
    v = Vector(d).normalized()
    cam.location = mid + v * 1.75
    cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, "%s_%d.png" % (name, i))
    bpy.ops.render.render(write_still=True)
    e = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    p = [e.matrix_world @ q.co for q in e.data.vertices]
    print("BOX", name, f, [round(min(q[a] for q in p), 2) for a in range(3)], [round(max(q[a] for q in p), 2) for a in range(3)])
