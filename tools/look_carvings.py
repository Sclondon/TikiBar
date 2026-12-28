# Pictures of the finished totems or jukebox in warm light: four sides, above and close up.
#   blender -b tools/totems.blend --python tools/look_carvings.py -- <out folder, full path> [views: front,right,back,left,above,face_a..]
import bpy, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look_kit

a = sys.argv[sys.argv.index("--") + 1:]
out = a[0]
os.makedirs(out, exist_ok=True)
want = a[1].split(",") if len(a) > 1 else ["front", "right", "back", "left", "above"]
look_kit.ready()
look_kit.bar_lights()
tot = sorted((o for o in bpy.data.objects if o.name.startswith("totem_")), key=lambda o: o.name)
FACE = {"a": 2.25, "b": 1.3, "c": 2.2, "d": 2.0, "a2": .75, "b2": 2.35, "c2": .85, "d2": .75}
for v in want:
    p = os.path.join(out, v + ".png")
    turn = {"front": 0, "right": -90, "back": 180, "left": 90}.get(v, 0)
    for o in tot:
        o.rotation_euler.z = math.radians(turn if not v.startswith("face") else -22)
    if v.startswith("face_"):
        k = v[5:]
        o = bpy.data.objects["totem_" + k[0]]
        for q in tot:
            q.hide_render = q is not o
        look_kit.shoot(p, (o.location.x, 0, FACE[k]), 1.3, 1.2, px=900)
        for q in tot:
            q.hide_render = False
    elif v == "above":
        look_kit.shoot(p, (0, 0, 1.9), 3.9, 4.4, way=(0, -1, 1.1))
    else:
        look_kit.shoot(p, (0, 0, 1.8), 3.8, 4.4)
