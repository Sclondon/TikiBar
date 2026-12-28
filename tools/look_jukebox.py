# Pictures of the finished jukebox: level, from below as the bar sees it, a corner, above, and close on a front.
#   blender -b tools/jukebox_carved.blend --python tools/look_jukebox.py -- <out folder, full path>
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look_kit

out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
look_kit.ready(64)
look_kit.light((-1.2, -1.8, 1.7), 26, (1, .80, .58), .3, (0, 0, .2))
look_kit.light((1.6, -1.2, .8), 9, (1, .72, .48), .3, (0, 0, .2))
look_kit.light((.5, 1.9, 1.5), 16, (1, .78, .55), .3, (0, 0, .2))
for name, way, at, tall, wide in (("front", (0, -1, .10), (0, 0, .42), .95, 1.35), ("corner", (1, -1, -.12), (0, 0, .30), .80, 1.35),
                                  ("above", (.25, -1, 1.5), (0, 0, .25), 1.1, 1.35), ("close", (.12, -1, .25), (0, 0, .20), .55, .80),
                                  ("back", (-.4, 1, .3), (0, 0, .30), .85, 1.35), ("side", (1, 0, .2), (0, 0, .30), .85, 1.35)):
    look_kit.shoot(os.path.join(out, name + ".png"), at, tall, wide, way)
