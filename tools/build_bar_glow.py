# The counter's backlight, as in an upscale bar: a strip of lit stone let into the bar top under the drinks, a low lit
# panel behind them under a bamboo rail, and the light that spills from hidden strips (on the wood beside the stone, down
# the bar's front from under its edge, up inside the canopy, along the foot of the seating).
#   blender -b --factory-startup --python tools/build_bar_glow.py
# Paints textures/onyx.png; saves tools/bar_glow.blend; exports models/bar_glow.glb, built round the room's middle:
#   m_bar_stone  the lit stone and panel      m_bamboo, m_koa  its edges, rail and posts
#   m_bar_wash   the spilled light: open sheets that only add light, in the game's halo picture (white in the middle)
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki_shapes as S
from room_shapes import *

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ---- the stone: pale, veined, a little cloudy, darkest along both edges. No colour of its own: the mood gives it.
N = 256
rng = np.random.default_rng(9)


def noise(fx0, fy0):
    f = np.fft.fft2(rng.standard_normal((N, N)))
    fy, fx = np.fft.fftfreq(N)[:, None] * N, np.fft.fftfreq(N)[None, :] * N
    a = np.real(np.fft.ifft2(f * np.exp(-((fx / fx0) ** 2 + (fy / fy0) ** 2))))
    a -= a.min()
    return a / a.max()


v = (np.arange(N) + 0.5)[:, None] / N * np.ones((1, N))
cloud = noise(3, 3)
vein = np.exp(-(((noise(5, 6) + 0.25 * noise(16, 16)) - 0.62) / 0.035) ** 2)
g = 0.80 + 0.26 * (cloud - 0.5) + 0.10 * (noise(26, 26) - 0.5) - 0.09 * vein
g *= 0.45 + 0.55 * np.sin(np.clip(v, 0, 1) * math.pi) ** 0.7
g = np.clip(g / 0.95, 0, 1)
im = bpy.data.images.new("onyx", N, N, alpha=False)
px = np.ones((N, N, 4), dtype=np.float32)
px[..., :3] = np.stack([g, g * (0.97 + 0.03 * g), g * (0.93 + 0.07 * g)], -1)
im.pixels.foreach_set(px.ravel())
im.filepath_raw = os.path.join(ROOT, "textures", "onyx.png")
im.file_format = "PNG"
im.save()

S.MATS["bar_stone"] = ("onyx", None, 1.0, 1, 0)
S.MATS["bar_wash"] = (None, (1, 1, 1), 1.0, 0.3, 0)
S.clear_scene()
G0, G1 = math.pi + FLAP / 2 + 0.012, math.pi - FLAP / 2 + TAU - 0.012  # not on the lift-up flap
IN, OUT, SEG = 2.605, 2.865, 0.072


def sheet(name, material, rows, a0, a1, seg, tile=None, u=0.5, line=None):
    """An open strip carried round: rows = [(r, z, v)] across it. tile = metres to one picture along it, else the one u."""
    n = max(2, round((a1 - a0) / seg))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    grid = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        grid.append([(bm.verts.new(at(a, r, z)), (a - a0) * rows[0][0] / tile if tile else u, t) for r, z, t in rows])
    for i in range(n):
        for k in range(len(rows) - 1):
            c = (grid[i][k], grid[i][k + 1], grid[i + 1][k + 1], grid[i + 1][k])
            f = bm.faces.new([q[0] for q in c])
            for l, q in zip(f.loops, c):
                l[uv].uv = (q[1], q[2])
            f.normal_update()
            m = f.calc_center_median()
            up = f.normal.z if abs(f.normal.z) > 0.5 else f.normal.dot(Vector((m.x, m.y, 0)))
            if up < 0:
                f.normal_flip()
    return S._new_obj(name, bm, material, smooth=False)


# ---- the fitting ----
sheet("stone", "bar_stone", [(IN, BAR_Z + 0.0015, 0.0), (OUT, BAR_Z + 0.0015, 1.0)], G0, G1, SEG, tile=0.62)
sheet("panel", "bar_stone", [(IN - 0.012, BAR_Z + 0.004, 0.08), (IN - 0.012, BAR_Z + 0.088, 0.92)], G0, G1, SEG, tile=0.62)


def rod(name, material, r, z, rad, sides, v_rep):
    n = round((G1 - G0) / SEG)
    return tube(name, material, [at(G0 + (G1 - G0) * i / n, r, z) for i in range(n + 1)], rad, sides=sides, u_rep=0.5, v_rep=v_rep)


rod("rail", "bamboo", IN - 0.02, BAR_Z + 0.1, 0.017, 6, 46)
rod("edge_out", "bamboo", OUT + 0.004, BAR_Z + 0.001, 0.011, 4, 46)
rod("edge_in", "bamboo", IN - 0.004, BAR_Z + 0.001, 0.009, 4, 46)
sweep("panel_back", "koa", [(IN - 0.03, BAR_Z - 0.002), (IN - 0.014, BAR_Z - 0.002), (IN - 0.014, BAR_Z + 0.094), (IN - 0.03, BAR_Z + 0.094)], G0, G1, seg=SEG, tile=0.8)
for i in range(29):  # little posts, as on a lantern
    a = G0 + 0.01 + (G1 - G0 - 0.02) * i / 28
    S.box("post_%02d" % i, (-0.012, -0.008, 0.0), (0.012, 0.008, 0.094), "koa", tile=0.3,
          matrix=Matrix.Translation(at(a, IN - 0.008, BAR_Z)) @ Matrix.Rotation(a, 4, "Z"))
# the lip under the bar top that hides the strip lighting its front
sweep("lip", "koa", [(2.925, BAR_Z - 0.1), (2.955, BAR_Z - 0.1), (2.955, BAR_Z - 0.066), (2.925, BAR_Z - 0.066)], G0, G1, seg=SEG, tile=1.0)

# ---- the light that spills (v 0.5 = brightest, 1 or 0 = gone) ----
sheet("wash_top", "bar_wash", [(BAR_IN + 0.04, BAR_Z + 0.0012, 0.02), (IN - 0.03, BAR_Z + 0.0012, 0.40)], G0, G1, 0.1)
sheet("wash_top_out", "bar_wash", [(OUT + 0.01, BAR_Z + 0.0012, 0.56), (BAR_OUT - 0.02, BAR_Z + 0.0012, 0.86)], G0, G1, 0.1)
sheet("wash_front", "bar_wash", [(2.93, 0.24, 0.98), (2.93, 0.62, 0.80), (2.93, BAR_Z - 0.075, 0.52)], G0, G1, 0.1)
r0, r1 = EDGE_R - 0.34, 0.95
sheet("wash_canopy", "bar_wash", [(r0, canopy_z(r0) - 0.13, 0.54), ((r0 + r1) / 2, canopy_z((r0 + r1) / 2) - 0.12, 0.74), (r1, canopy_z(r1) - 0.11, 0.98)], 0, TAU, TAU / 40)

# along the seating: under the seat's front on to the floor, following its wave (BAY_LINE)
half = [Vector((s, r, 0)) for s, r in BAY_LINE]
ctrl = [Vector((-p.x, p.y, 0)) for p in reversed(half)] + half[1:]
ctrl = [Vector((2 * ctrl[0].x - ctrl[1].x, ctrl[1].y, 0))] + ctrl + [Vector((2 * ctrl[-1].x - ctrl[-2].x, ctrl[-2].y, 0))]
line = []
for i in range(1, len(ctrl) - 2):
    p0, p1, p2, p3 = ctrl[i - 1:i + 3]
    for k in range(3):
        t = k / 3
        line.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
bm = bmesh.new()
uv = bm.loops.layers.uv.verify()
pts = [at(BAY * k + p.x / 8.8, p.y, 0) for k in range(8) for p in line]
pts = [Matrix.Rotation(BAY / 2, 3, "Z") @ p for p in pts]
n = len(pts)
rows = []
for i in range(n):
    d = (pts[(i + 1) % n] - pts[i - 1]).normalized()
    w = Vector((-d.y, d.x, 0))
    if w.dot(pts[i]) > 0:
        w = -w
    rows.append([(pts[i] + w * o + Vector((0, 0, z)), t) for o, z, t in ((0.505, 0.33, 0.58), (0.52, 0.02, 0.52), (1.0, 0.02, 0.98))])
for i in range(n):
    for k in range(2):
        c = [rows[i][k], rows[(i + 1) % n][k], rows[(i + 1) % n][k + 1], rows[i][k + 1]]
        f = bm.faces.new([bm.verts.new(p) for p, _ in c])
        for l, (_, t) in zip(f.loops, c):
            l[uv].uv = (0.5, t)
S._new_obj("wash_seating", bm, "bar_wash", smooth=False)

S.export(os.path.join(HERE, "bar_glow.blend"), os.path.join(ROOT, "models", "bar_glow.glb"), images=False)
print("TRIS", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH"})
