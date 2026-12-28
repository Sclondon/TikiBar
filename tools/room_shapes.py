# Shapes that go round the middle of the room, shared by the room, the booths and the bar's fittings. Angles go round
# from the front (-Y in Blender, +Z in Godot) toward +X. Sizes that several scripts must agree on are here too.
import bpy, bmesh, math
from mathutils import Vector, Matrix
import tiki_shapes as S

TAU = math.tau

# ---- the plan, in metres from the middle ----
BACKBAR_R, BACKBAR_Z = 1.05, 0.92      # cupboards under the bottles
SHELF_R = 0.78                         # the bottle shelves above; the lid carries the jukebox (its foot is 0.56)
SHELVES, LID = (1.3, 1.72, 2.14), 2.56
WORK_R, WORK_Z = 2.05, 0.9             # inner edge and height of the bartender's worktop: a 1 m walkway in between
BAR_IN, BAR_OUT, BAR_Z = 2.36, 2.97, 1.1   # the raised bar top the drinks stand on
DRINK_R, DRINKS = 2.73, 56
FLAP = 0.3                             # radians: 0.8 m of lift-up counter, at the back
STOOL_R = 3.4
CLEAR_IN, CLEAR_OUT = 3.7, 7.4         # the camera's way round: nothing above 0.8 m between these
ROOM_R, WALL_H, APEX = 9.7, 5.0, 7.3
HOLES, HOLE_R, HOLE_Z = 8, 1.05, 2.72
BAY = TAU / HOLES                       # one bay of the seating, middle of one totem to the next
TABLE_R = 8.2                          # its table, 0.45 in radius
NOOK_R, NOOK_Z = 8.88, 0.45            # the totem stands on the planter's soil between two bays
EDGE_R, EDGE_Z, TOP_R, TOP_CZ = 2.55, 3.78, 0.1, 5.3   # canopy

# Half of a bay's back line, from its middle to the totem: (metres along at r 8.8, distance from the middle of the room).
# The other half mirrors it, so bays run into each other in one smooth wave.
BAY_LINE = [(0, 9.5), (0.85, 9.46), (1.5, 9.22), (1.9, 8.75), (2.05, 8.36), (2.35, 8.09), (2.85, 7.99), (3.4558, 7.97)]


def at(a, r, z):
    return Vector((r * math.sin(a), -r * math.cos(a), z))


def mark(name, a, r, z, inward=False):
    e = S.empty(name, at(a, r, z))
    e.rotation_euler = (0, 0, a + (math.pi if inward else 0))
    return e


def crisp(o, deg=35):
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))
    return o


def sweep(name, material, prof, a0=0.0, a1=TAU, seg=0.1, tile=1.0, u_repeat=None, smooth=True):
    """A closed outline of (r, z) carried round from a0 to a1; a full turn closes on itself, less gets flat ends."""
    full = abs(a1 - a0 - TAU) < 1e-6
    n = len(prof)
    rm = max(p[0] for p in prof)
    segs = max(2, round((a1 - a0) / seg))
    rep = u_repeat if u_repeat is not None else (a1 - a0) * rm / tile
    if full:
        rep = max(1, round(rep))
    d = [0.0]
    for i in range(n):
        p, q = prof[i], prof[(i + 1) % n]
        d.append(d[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    rows = segs if full else segs + 1
    vs = [[bm.verts.new(at(a0 + (a1 - a0) * i / segs, r, z)) for (r, z) in prof] for i in range(rows)]
    for i in range(segs):
        j = (i + 1) % rows
        for k in range(n):
            m = (k + 1) % n
            f = bm.faces.new((vs[i][k], vs[j][k], vs[j][m], vs[i][m]))
            for l, (uu, vv) in zip(f.loops, ((i, d[k]), (i + 1, d[k]), (i + 1, d[k + 1]), (i, d[k + 1]))):
                l[uv].uv = (uu / segs * rep, vv / tile)
    if not full:
        for row, rev in ((vs[0], False), (vs[-1], True)):
            f = bm.faces.new(row if rev else list(reversed(row)))
            for l in f.loops:
                k = row.index(l.vert)
                l[uv].uv = (prof[k][0] / tile, prof[k][1] / tile)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    o = S._new_obj(name, bm, material, smooth=False)
    return crisp(o) if smooth else o


def block(name, material, r0, r1, z0, z1, a0=0.0, a1=TAU, **kw):
    return sweep(name, material, [(r0, z0), (r1, z0), (r1, z1), (r0, z1)], a0, a1, **kw)


def wall_sheet(name, material, tile, z0, z1, a0, a1, hole=None, upright=False, r=ROOM_R):
    """A piece of the round wall seen from inside, with a round hole in it if asked. upright: boards stand on end."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    w = (a1 - a0) * r / 2
    mid = (a0 + a1) / 2
    pts = {}

    def v(s, z):
        key = (round(s, 5), round(z, 5))
        if key not in pts:
            pts[key] = (bm.verts.new(at(mid + s / r, r, z)), s, z)
        return pts[key]

    def quad(c):
        f = bm.faces.new([p[0] for p in c])
        for l, p in zip(f.loops, c):
            t = ((mid * r + p[1]) / tile, p[2] / tile)
            l[uv].uv = (t[1], t[0]) if upright else t

    if hole is None:
        n = 8
        for i in range(n):
            s0, s1 = -w + 2 * w * i / n, -w + 2 * w * (i + 1) / n
            quad([v(s0, z0), v(s0, z1), v(s1, z1), v(s1, z0)])
    else:
        hz, hr = hole
        cors = [math.atan2(z - hz, s) % TAU for s in (-w, w) for z in (z0, z1)]
        angs = sorted(set([round(x, 6) for x in cors] + [round(TAU * i / 40, 6) for i in range(40)]))
        steps, rows = 6, []
        for t in angs:
            c, s = math.cos(t), math.sin(t)
            reach = min([w / abs(c) if abs(c) > 1e-6 else 1e9,
                         ((z1 - hz) / s) if s > 1e-6 else ((z0 - hz) / s) if s < -1e-6 else 1e9])
            rows.append([v(c * (hr + (reach - hr) * k / steps), hz + s * (hr + (reach - hr) * k / steps))
                         for k in range(steps + 1)])
        for i in range(len(rows)):
            a, b = rows[i], rows[(i + 1) % len(rows)]
            for k in range(steps):
                quad([a[k], b[k], b[k + 1], a[k + 1]])
    for f in bm.faces:  # every face toward the middle of the room
        f.normal_update()
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.y * c.y > 0:
            f.normal_flip()
    return S._new_obj(name, bm, material, smooth=True)


def bamboo_sheet(name, z0, z1, pole=0.13, r=ROOM_R, node=0.35, a0=0.0, a1=TAU):
    """A wall of upright half-round poles as one rippled sheet, seen from inside: cheap, and reads as real bamboo."""
    n = round((a1 - a0) * r / pole)
    full = abs(a1 - a0 - TAU) < 1e-6
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    cross = [(0.0, 0.0), (0.17, 0.75), (0.5, 1.0), (0.83, 0.75)]
    cols = []
    for i in range(n):
        for (u, out) in cross:
            a = a0 + (a1 - a0) * (i + u) / n
            cols.append(((bm.verts.new(at(a, r - out * pole * 0.45, z0)), bm.verts.new(at(a, r - out * pole * 0.45, z1))), i + u))
    if not full:
        cols.append(((bm.verts.new(at(a1, r, z0)), bm.verts.new(at(a1, r, z1))), n))
    m = len(cols)
    for i in range(m if full else m - 1):
        (a, ua), (b, ub) = cols[i], cols[(i + 1) % m]
        if ub < ua:
            ub += n
        f = bm.faces.new((a[0], a[1], b[1], b[0]))
        shift = (int(ua) * 0.37) % 1.0  # each pole's rings at their own height
        for l, t in zip(f.loops, ((ua, z0), (ua, z1), (ub, z1), (ub, z0))):
            l[uv].uv = (t[0] * 0.5, t[1] / node + shift)
        f.normal_update()
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.y * c.y > 0:
            f.normal_flip()
    return S._new_obj(name, bm, "bamboo", smooth=True)


def hoop(name, material, R, r, z, segs=80, sides=6, repeat=20):
    return S.torus(name, R, r, material, Matrix.Translation((0, 0, z)), segs_R=segs, segs_r=sides, u_repeat=repeat)


def drink_angle(i):
    """Where the i-th drink stands: 0-5 across the front, then on round to the right, stepping over the flap."""
    step = (TAU - FLAP) / DRINKS
    t = (i - 2.5) * step
    return t + FLAP if t > math.pi - FLAP / 2 - 0.02 else t


def canopy_z(r):
    return EDGE_Z + (TOP_CZ - EDGE_Z) * (EDGE_R - r) / (EDGE_R - TOP_R)


def tube(name, material, pts, radii, sides=6, u_rep=1.0, v_rep=4.0, closed=False):
    """A pipe along any run of points, capped at both ends (or joined into a loop)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    if not hasattr(radii, "__len__"):
        radii = [radii] * n
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    side = None
    rings = []
    for i, p in enumerate(pts):
        d = (pts[(i + 1) % n] - pts[i - 1]) if closed else (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        d.normalize()
        if side is None:
            side = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        side = (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        rings.append([bm.verts.new(p + (side * math.cos(TAU * k / sides) + up * math.sin(TAU * k / sides)) * radii[i])
                      for k in range(sides)])
    for i in range(n if closed else n - 1):
        a, b = rings[i], rings[(i + 1) % n]
        for k in range(sides):
            m = (k + 1) % sides
            f = bm.faces.new((a[k], a[m], b[m], b[k]))
            for l, t in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                l[uv].uv = (t[0] / sides * u_rep, t[1] / (n - 1) * v_rep)
    if not closed:
        for ring, t in ((rings[0], 0), (rings[-1], v_rep)):
            f = bm.faces.new(ring)
            for l in f.loops:
                l[uv].uv = (0.5, t)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if not closed and bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    elif closed:
        bm.faces.ensure_lookup_table()
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return S._new_obj(name, bm, material, smooth=True)


class Blades:
    """Many thin leaves in one mesh, one strip of leaves.png each (both sides are drawn, so one skin is enough)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()

    def add(self, pts, widths, across, strip, v0=0.0, v1=1.0):
        """pts from root to tip; the last one is a point. across = the way its width lies; strip 0-9 straw, 10-15 green."""
        rows = []
        n = len(pts) - 1
        for i, p in enumerate(pts):
            t = v0 + (v1 - v0) * i / n
            if i == n:
                rows.append(((self.bm.verts.new(p), 0.5, t),))
            else:
                w = across * widths[i] / 2
                rows.append(((self.bm.verts.new(p - w), 0.1, t), (self.bm.verts.new(p + w), 0.9, t)))
        for i in range(n):
            a, b = rows[i], rows[i + 1]
            c = (a[0], a[1], b[1], b[0]) if len(b) == 2 else (a[0], a[1], b[0])
            f = self.bm.faces.new([q[0] for q in c])
            for l, q in zip(f.loops, c):
                l[self.uv].uv = ((strip + q[1]) / 16, 0.01 + 0.98 * q[2])

    def make(self, name):
        return S._new_obj(name, self.bm, "leaves", smooth=True)


_made = set()


def gather(name):
    """Everything made since the last call goes under one empty called `name`."""
    e = S.empty(name, (0, 0, 0))
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name not in _made:
            o.parent = e
            _made.add(o.name)
    return e


def half_pole(name, a, r, z0, z1, rad, first, node=0.35):
    """The outward half of an upright bamboo pole , for a row nobody sees the back of."""
    zs = [(z0, 1.0), (z1, 1.0)]  # straight: the joints are painted (a bulge this small only reads as roof tiles)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    ts = [-1.75, -0.8, 0.0, 0.8, 1.75]
    rows = [[bm.verts.new(at(a, r, z) + Matrix.Rotation(a, 3, "Z") @ Vector((math.sin(t) * rad * k, -math.cos(t) * rad * k, 0)))
             for t in ts] for z, k in zs]
    for i in range(len(rows) - 1):
        for j in range(4):
            f = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
            for l, (jj, ii) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                l[uv].uv = (jj / 8 + a, (zs[ii][0] - z0 - first) / node)
            f.normal_update()
            c = f.calc_center_median() - at(a, r, 0)
            if f.normal.dot(Vector((c.x, c.y, 0))) < 0:
                f.normal_flip()
    return S._new_obj(name, bm, "bamboo", smooth=True)
