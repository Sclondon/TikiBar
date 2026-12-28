# What a polished thing in the bar reflects, painted as one small round picture: the middle is what lies behind you, the
# edge what lies straight past the thing. The dark room, the lamps' soft lights, the lit bottle shelves, a porthole.
#   blender -b --factory-startup --python tools/make_drink_shine.py        writes textures/drink_shine.png
import bpy, os
import numpy as np

N = 256
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures", "drink_shine.png")
y, x = np.mgrid[0:N, 0:N].astype(float)
x, y = (x + .5) / N * 2 - 1, (y + .5) / N * 2 - 1
r = np.hypot(x, y)
# back to the way each spot looks
rr = np.minimum(r, .999)
nz = np.sqrt(1 - rr ** 2)
X, Y, Z = 2 * nz * x, 2 * nz * y, 2 * nz * nz - 1
c = np.zeros((N, N, 3))


def lay(m, col):
    c[:] = c * (1 - m[..., None]) + np.array(col) * m[..., None]


def soft(a, lo, hi, w):
    return 1 / (1 + np.exp(-(a - lo) / w)) * 1 / (1 + np.exp((a - hi) / w))


az = np.arctan2(X, Z)  # 0 behind the looker, +-pi past the thing
c[:] = np.array([.085, .047, .028])
lay(np.clip(Y * .5 + .35, 0, 1) * .75, (.30, .17, .085))  # the lit thatch above
lay(soft(Y, -.9, -.18, .06) * .8, (.20, .085, .040))  # the koa bar below
for a, w, col, k in ((-1.02, .17, (1.0, .86, .64), .95), (-.55, .045, (.95, .72, .45), .6), (1.35, .10, (.62, .80, .86), .75), (.62, .035, (.9, .66, .4), .4)):
    lay(soft(az, a - w, a + w, .016) * soft(Y, -.42, .74, .045) * k, col)  # tall soft lights
lay(np.exp(-(((X - .15) / .20) ** 2 + ((Y - .80) / .14) ** 2) ** 2) * .95, (1, .93, .78))  # a lantern overhead
lay(soft(np.abs(az), 2.05, 3.3, .10) * soft(Y, -.35, .55, .08) * .85, (.86, .52, .20))  # the shelves behind it
lay(np.clip((r - .93) / .05, 0, 1) * .55, (.10, .055, .03))
im = bpy.data.images.new("shine", N, N, alpha=False)
px = np.ones((N, N, 4), np.float32)
px[..., :3] = np.clip(c, 0, 1)
im.pixels.foreach_set(px.ravel())
im.filepath_raw = OUT
im.file_format = "PNG"
im.save()
print("WROTE", OUT)
