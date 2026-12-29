# Pictures of one totem turning once in warm lamp light, for the page's loading screen (web/shell.html).
#   blender -b tools/totems.blend --python tools/render_loading_totem.py -- <out folder, full path> <a|b|c|d> <frames> <high in pixels> [samples]
# The lamps stand still and the totem turns; frame 0 faces front, and the frame after the last would be frame 0 again.
# Then tools/make_loading_sheet.sh lays the frames into build/loading_totem.avif and .webp.
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look_kit

a = sys.argv[sys.argv.index("--") + 1:]
out, which, count, high = a[0], a[1], int(a[2]), int(a[3])
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type == "MESH":
        o.hide_render = o.name != "totem_" + which
tot = bpy.data.objects["totem_" + which]
tot.location = (0, 0, 0)
tot.rotation_mode = "XYZ"
tall = tot.dimensions.z
look_kit.ready(int(a[4]) if len(a) > 4 else 48)
sc.view_settings.view_transform = "Standard"
sc.render.film_transparent = True
sc.render.image_settings.color_mode = "RGBA"
sc.world.node_tree.nodes["Background"].inputs[1].default_value = .12
# a lantern high on the left, a lower amber one on the right, the bar's glow from under the front, a rim from behind
for at, power, colour, size in (((-2.2, -3.0, 3.9), 260, (1, .74, .46), .5), ((2.9, -1.6, 2.2), 60, (1, .52, .22), .4),
                                ((.2, -3.2, .3), 26, (1, .58, .28), .8), ((2.0, 2.4, 3.6), 260, (1, .62, .32), .4)):
    look_kit.light(at, power, colour, size, (0, 0, tall * .5))
cam_d = bpy.data.cameras.new("c")
cam = bpy.data.objects.new("c", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
WIDE = 1.02  # metres across a frame: the widest the totem gets while turning, and a hair more
pad = .04
cam_d.sensor_fit = "VERTICAL"
cam_d.sensor_height = 36
dist = 9.0
cam_d.lens = 36 * dist / (tall + pad * 2 + .10)
cam.location = (0, -dist, tall * .5 + .35)
from mathutils import Vector
cam.rotation_euler = (Vector((0, 0, tall * .5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.resolution_y = high
sc.render.resolution_x = int(round(high * WIDE / (tall + pad * 2 + .10) / 4)) * 4
for i in range(count):
    tot.rotation_euler = (0, 0, math.tau * i / count)
    sc.render.filepath = os.path.join(out, "f%03d.png" % i)
    bpy.ops.render.render(write_still=True)
print("TURNED", which, count, sc.render.resolution_x, sc.render.resolution_y)
