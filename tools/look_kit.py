# Warm bar light and a camera for checking pictures of the carvings (Cycles, quick).
import bpy
from mathutils import Vector


def light(at, power, colour, size=.5, aim=(0, 0, 1.8)):
    d = bpy.data.lights.new("l", "AREA")
    d.energy, d.color, d.size = power, colour, size
    o = bpy.data.objects.new("l", d)
    o.location = at
    o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def ready(samples=48):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    b.inputs[0].default_value = (.20, .14, .10, 1)
    b.inputs[1].default_value = .7
    sc.world = w


def bar_lights():
    light((-1.6, -3.4, 4.2), 150, (1, .80, .58))
    light((2.8, -2.6, 2.6), 55, (1, .72, .48))


def shoot(out, target, tall, wide, way=(0, -1, .05), px=1000):
    """Pictures `wide` by `tall` metres round `target`, from the side `way` points to."""
    sc = bpy.context.scene
    c = bpy.data.cameras.new("c")
    c.lens = 70
    c.sensor_fit = "VERTICAL" if tall >= wide else "HORIZONTAL"
    c.sensor_width = c.sensor_height = 36
    o = bpy.data.objects.new("c", c)
    sc.collection.objects.link(o)
    sc.camera = o
    t = Vector(target)
    o.location = t + Vector(way).normalized() * max(tall, wide) * 70 / 36
    o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler()
    k = px / max(tall, wide)
    sc.render.resolution_x, sc.render.resolution_y = int(wide * k), int(tall * k)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("SHOT", out)
