# Renders a .blend from front, back, both sides and above (and one close view), to check a model by eye.
#   blender -b tools/bar.blend --python tools/look.py -- <out dir> [x,y,z reach]
# Writes front/back/left/right/top/close.png and all.png side by side is made by ffmpeg in look.sh.
import bpy, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "TEXTURE"
sc.display.shading.show_backface_culling = True  # an inside-out face shows as a hole
sc.display.shading.show_cavity = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = 640
sc.render.resolution_y = 480
target = Vector((0, 0.3, 1.4))
reach = 9.0
if len(argv) > 1:
    target = Vector([float(v) for v in argv[1].split(",")])
    reach = float(argv[2])
hide = argv[3].split(",") if len(argv) > 3 else []  # name prefixes to hide (walls in the way)
for o in bpy.data.objects:
    if any(o.name.startswith(h) for h in hide):
        o.hide_render = True
cam_d = bpy.data.cameras.new("look")
cam_d.lens = 40
cam = bpy.data.objects.new("look", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
VIEWS = {"front": (0, -1, 0.25), "left": (-1, 0, 0.25), "back": (0, 1, 0.25), "right": (1, 0, 0.25),
         "top": (0, -0.3, 1)}
for name, d in VIEWS.items():
    v = Vector(d).normalized()
    cam.location = target + v * reach
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
