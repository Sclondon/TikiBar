# Models of fruit, leaves and spices, life size in metres, coloured from textures/food.png (cells in food_sheet.py).
# Used by build_garnishes.py (the pieces that go on drinks), build_garnish_bar.py (the bar's working side) and
# render_ingredients.py (the card's pictures), so every lime in the game is the same lime. `k` = detail, 1 for the game.
import bmesh, bpy, math, random
from mathutils import Matrix, Vector
import tiki_shapes as S
from food_sheet import CELLS, GX, GY

TAU = math.tau
T, R = Matrix.Translation, Matrix.Rotation
for _n in ("food", "food_leaf"):
    S.MATS.setdefault(_n, ("food", None, 0.42, 1, 0))
FRUIT = {"lime": (0.0255, 1.10), "lemon": (0.028, 1.22), "orange": (0.037, 0.98), "grapefruit": (0.050, 0.94),
         "passion": (0.031, 1.06), "coconut": (0.058, 1.06)}   # radius, length against width


def cuv(cell, x, y):
    """A place in a cell (0..1 across, 0..1 up) as a place in the whole picture, a hair in from the cell's edge."""
    c, r, w, h = CELLS[cell]
    ex, ey = 0.024 / w, 0.024 / h
    x, y = min(max(x, 0), 1), min(max(y, 0), 1)
    return ((c + (ex + x * (1 - 2 * ex)) * w) / GX, 1 - (r + h - (ey + y * (1 - 2 * ey)) * h) / GY)


class Mesh:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()

    def v(self, *p):
        return self.bm.verts.new(p if len(p) == 3 else p[0])

    def f(self, vs, uvs):
        keep = [(a, b) for i, (a, b) in enumerate(zip(vs, uvs)) if a not in vs[:i]]
        if len(keep) < 3:
            return
        face = self.bm.faces.new([q[0] for q in keep])
        for l, q in zip(face.loops, keep):
            l[self.uv].uv = q[1]

    def grid(self, rows, uv_at, loop=False):
        """rows of corners, joined; uv_at(row, column) (column runs one past the end on a closed loop)."""
        for i in range(len(rows) - 1):
            a, b = rows[i], rows[i + 1]
            n = len(a)
            for j in range(n if loop else n - 1):
                q = (j + 1) % n
                self.f([a[j], a[q], b[q], b[j]], [uv_at(i, j), uv_at(i, j + 1), uv_at(i + 1, j + 1), uv_at(i + 1, j)])

    def done(self, name, matrix=None, mat="food", closed=True, crisp=40):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        bmesh.ops.dissolve_degenerate(self.bm, dist=1e-7, edges=self.bm.edges)
        if closed:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
            if self.bm.calc_volume(signed=True) < 0:
                bmesh.ops.reverse_faces(self.bm, faces=self.bm.faces)
        if matrix is not None:
            bmesh.ops.transform(self.bm, matrix=matrix, verts=self.bm.verts)
        o = S._new_obj(name, self.bm, mat, smooth=True)
        if crisp:
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(crisp))
        return o


def join(name, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name
    return objs[0]


def placed(o, matrix):
    if matrix is not None:
        o.data.transform(matrix)
    return o


def cut(o, matrix, size, cell, at):
    """Cuts a slot out of a closed model: a box of `size` standing at `matrix`; the cut's sides take one spot of a cell."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=matrix @ Matrix.Diagonal((*size, 1)), verts=bm.verts)
    for f in bm.faces:
        for i, l in enumerate(f.loops):
            l[uv].uv = cuv(cell, at[0] + 0.05 * (i in (1, 2)), at[1] + 0.05 * (i > 1))
    tool = S._new_obj("tool", bm, o.data.materials[0].name, smooth=False)
    m = o.modifiers.new("cut", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", tool, "EXACT"
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.modifier_apply(modifier="cut")
    bpy.data.objects.remove(tool)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bm.to_mesh(o.data)
    bm.free()
    return o


# ---------------------------------------------------------------- citrus and cucumber

def wheel(name, kind, r, t, slit=0.62, k=1, wide=0.0024, turn=0.0, matrix=None):
    """A slice standing up, its face to -Y. slit = how far in from the edge the slot goes (share of r), 0 for none:
    the model's origin is the slot's inner end, so it sits down over a glass's rim that runs front to back there."""
    n = int(30 * k)
    M = Mesh()
    half = wide / 2
    if slit:
        a0 = math.asin(half / r)
        arc = [-math.pi / 2 + a0 + (TAU - 2 * a0) * i / n for i in range(n + 1)]
        up = r * (1 - slit)
    else:
        arc, up = [TAU * i / n for i in range(n)], 0.0
    mid_z = up                              # the middle stands this far above the slot's end
    levels = [(-0.5, 0.965), (-0.3, 1.0), (0.3, 1.0), (0.5, 0.965)]
    rows = []
    for y, s in levels:
        row = [M.v(math.cos(a) * r * s, y * t, math.sin(a) * r * s + mid_z) for a in arc]
        if slit:
            row[0].co.x, row[-1].co.x = half, -half
            row += [M.v(-half, y * t, 0), M.v(half, y * t, 0)]
        rows.append(row)
    ct, st = math.cos(turn), math.sin(turn)

    def face(co):
        x, z = co.x / r / 0.965 * 0.985, (co.z - mid_z) / r / 0.965 * 0.985
        return cuv(kind + "_face", 0.5 + 0.5 * (x * ct - z * st), 0.5 + 0.5 * (x * st + z * ct))
    m = len(rows[0])
    for row, y in ((rows[0], -0.5), (rows[-1], 0.5)):
        mid = M.v(0, y * t, mid_z)
        for i in range(m):
            j = (i + 1) % m
            M.f([mid, row[i], row[j]], [face(q.co) for q in (mid, row[i], row[j])])
    for a, b, v0, v1 in ((0, 1, 0.42, 0.45), (1, 2, 0.45, 0.55), (2, 3, 0.55, 0.58)):
        for i in range(m):
            j = (i + 1) % m
            vs = [rows[a][i], rows[a][j], rows[b][j], rows[b][i]]
            if slit and i >= n:   # the slot's own sides are flesh
                uvs = [face(q.co) for q in vs]
            else:
                u0, u1 = i / n, (i + 1) / n
                uvs = [cuv(kind + "_skin", u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
            M.f(vs, uvs)
    return M.done(name, matrix)


def _fruit_r(kind, s):
    """How thick a fruit is at s (-1 far end .. 1 stem end) along it: a ball, with a lime's or lemon's points."""
    if abs(s) >= 1:
        return 0.0
    ball = math.sqrt(1 - s * s)
    if kind == "lemon":
        return max(ball * (1 - 0.10 * abs(s) ** 6), 0.30 * math.sqrt(1 - abs(s) ** 5))
    if kind == "lime":
        return max(ball, 0.17 * math.sqrt(1 - abs(s) ** 7))
    return ball


def whole(name, kind, k=1, matrix=None, r=None):
    """A whole fruit standing on its far end, its middle at the origin."""
    r0, long = FRUIT[kind]
    r = r or r0
    n, m = int(18 * k), int(12 * k)
    M = Mesh()
    rows = []
    for i in range(m + 1):
        s = -math.cos(math.pi * i / m)
        rr = _fruit_r(kind, s) * r
        dip = 0.05 * r * math.exp(-((1 - s) / 0.03)) if kind in ("orange", "grapefruit") else 0
        rows.append([M.v(rr * math.sin(TAU * j / n), -rr * math.cos(TAU * j / n), s * r * long - dip) for j in range(n)])
    M.grid(rows, lambda i, j: cuv(kind + "_skin", j / n, i / m), loop=True)
    return M.done(name, matrix, crisp=50)


def half_fruit(name, kind, k=1, matrix=None, r=None, cell=None):
    """Half a fruit cut across, the cut face up (+Z). The cut's middle is at the origin."""
    r0, long = FRUIT[kind]
    r = r or r0
    n, m = int(20 * k), int(7 * k)
    M = Mesh()
    rows = []
    for i in range(m + 1):
        s = -math.cos(math.pi / 2 * i / m)
        rr = _fruit_r(kind, s) * r
        rows.append([M.v(rr * math.sin(TAU * j / n), -rr * math.cos(TAU * j / n), s * r * long) for j in range(n)])
    M.grid(rows, lambda i, j: cuv(kind + "_skin", j / n, 0.5 * i / m), loop=True)
    edge = [M.v(q.co.x * 0.985, q.co.y * 0.985, 0.0004) for q in rows[-1]]
    mid = M.v(0, 0, 0.0002)
    for j in range(n):
        q = (j + 1) % n
        fc = [cuv(cell or kind + "_face", 0.5 + 0.495 * p.co.x / r / 0.985, 0.5 + 0.495 * p.co.y / r / 0.985) for p in (edge[j], edge[q], mid)]
        M.f([rows[-1][j], rows[-1][q], edge[q], edge[j]], [fc[0], fc[1], fc[1], fc[0]])
        M.f([edge[j], edge[q], mid], fc)
    return M.done(name, matrix, crisp=35)


def wedge(name, kind, k=1, angle=62, slit=True, matrix=None):
    """A wedge cut lengthways, its sharp edge down, one cut face upright to the front. Origin: the top of its slot."""
    r, long = FRUIT[kind]
    L = r * long
    n, m = int(14 * k), int(6 * k)
    M = Mesh()
    ridge = [M.v(-L * math.cos(math.pi * i / n), 0, 0) for i in range(n + 1)]
    rows = []
    for q in range(m + 1):
        a = math.radians(angle) * q / m
        row = []
        for i in range(n + 1):
            s = -math.cos(math.pi * i / n)
            rr = _fruit_r(kind, s) * r
            row.append(M.v(s * L, rr * math.sin(a), rr * math.cos(a)))
        rows.append(row)
    M.grid(rows, lambda q, i: cuv(kind + "_skin", q / m * angle / 360, i / n))
    for row in (rows[0], rows[-1]):
        for i in range(n):
            vs = [ridge[i], ridge[i + 1], row[i + 1], row[i]]
            M.f(vs, [cuv(kind + "_long", 0.5 + 0.5 * p.co.x / L, 0.03 + 0.97 * math.hypot(p.co.y, p.co.z) / r) for p in vs])
    o = M.done(name, T((0, 0, -0.5 * r)) if slit else None, crisp=35)
    if slit:
        cut(o, T((0, 0, -0.5 * r)), (0.0024, 0.2, r), kind + "_long", (0.45, 0.4))
    return placed(o, matrix)


def lime_shell(name, k=1, matrix=None):
    """Half a lime with the juice pressed out, turned over: dome up, its open edge on the drink at z 0."""
    r = 0.0262
    n, m = int(20 * k), int(6 * k)
    M = Mesh()

    def ring(rr, z, bump=0.0):
        out = []
        for j in range(n):
            a = TAU * j / n
            q = rr * (1 + 0.05 * math.cos(2 * a) + bump * math.sin(5 * a))
            out.append(M.v(q * math.sin(a), -q * math.cos(a) * 0.94, z * (1 + 0.04 * math.sin(3 * a))))
        return out
    outer = [ring(_fruit_r("lime", math.sin(math.pi / 2 * i / m) if i < m else 1) * r, math.sin(math.pi / 2 * i / m) * r) for i in range(m)]
    outer.append([M.v(0, 0, r)] * n)
    M.grid(outer, lambda i, j: cuv("lime_skin", j / n, 0.5 + 0.49 * i / m), loop=True)
    inner = [ring(r * 0.90 * math.cos(math.pi / 2 * i / 4), r * 0.70 * math.sin(math.pi / 2 * i / 4), 0.012) for i in range(4)] + [[M.v(0, 0, r * 0.7)] * n]

    def fc(p):
        return cuv("lime_shell", 0.5 + 0.5 * p.x / r, 0.5 + 0.5 * p.y / r)
    for j in range(n):
        q = (j + 1) % n
        vs = [outer[0][j], outer[0][q], inner[0][q], inner[0][j]]
        M.f(vs, [fc(p.co) for p in vs])
        for i in range(4):
            vs = [inner[i][j], inner[i][q], inner[i + 1][q], inner[i + 1][j]]
            M.f(vs, [fc(p.co) for p in vs])
    return M.done(name, matrix, crisp=45)


def twist(name, kind, k=1, matrix=None, turns=1.7, rad=0.0068, wide=0.0085, high=0.046):
    """A curl of peel hanging over the rim: origin near its top, where it lies on the glass."""
    n = int(34 * k)
    M = Mesh()
    rows = []
    th = 0.0007
    for i in range(n + 1):
        t = i / n
        a = TAU * turns * t - 0.6
        rr = rad * (1.15 - 0.35 * t)
        w = wide / 2 * min(1, 0.35 + 5 * min(t, 1 - t)) * (1 + 0.06 * math.sin(t * 25))
        out = Vector((math.sin(a), -math.cos(a), 0))
        lie = Vector((0, 0, 1)) + 0.25 * Vector((math.cos(a), math.sin(a), 0))
        c = out * rr + Vector((0, 0, high * (0.24 - t)))
        rows.append([M.v(c + lie * w + out * (th - 0.0005)), M.v(c + out * (th + 0.0004)), M.v(c - lie * w + out * (th - 0.0005)),
                     M.v(c - lie * w * 0.93 - out * th), M.v(c + lie * w * 0.93 - out * th)])
    for i in range(n):
        for j in range(5):
            q = (j + 1) % 5
            corners = ((i, j), (i, q), (i + 1, q), (i + 1, j))
            if j < 2:
                us = [cuv(kind + "_skin", 0.1 + 0.75 * ii / n, (0.62, 0.5, 0.38)[jj]) for ii, jj in corners]
            else:
                us = [cuv("pith", 0.1 + 0.8 * (ii % 2), 0.1 + 0.2 * jj) for ii, jj in corners]
            M.f([rows[ii][jj] for ii, jj in corners], us)
    M.f(rows[0], [cuv("pith", 0.5, 0.5)] * 5)
    M.f(rows[-1], [cuv("pith", 0.5, 0.5)] * 5)
    return M.done(name, matrix, crisp=55)


def cucumber_ribbon(name, k=1, matrix=None):
    """A long thin slice folded back and forth: origin a third of the way up it."""
    n = int(44 * k)
    M = Mesh()
    L, W, th = 0.075, 0.024, 0.0009

    def at(t):
        return Vector((0.0115 * math.sin(t * math.pi * 6) * (0.75 + 0.25 * math.sin(t * math.pi)), 0.003 * math.sin(t * 9), L * (t - 0.33)))
    rows = []
    side = Vector((0, 1, 0))
    for i in range(n + 1):
        p = at(i / n)
        nn = (at(i / n + 1e-3) - p).normalized().cross(side).normalized()
        w = W / 2 * (1 if 0 < i < n else 0.85)
        rows.append([M.v(p + side * sx * w + nn * sy * th) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    us = (0.0, 1.0, 1.0, 0.0)
    for i in range(n):
        v0, v1 = (abs(((q / n * 2) % 2) - 1) for q in (i, i + 1))
        for j in range(4):
            q = (j + 1) % 4
            M.f([rows[i][j], rows[i][q], rows[i + 1][q], rows[i + 1][j]], [cuv("cucumber_long", u, v) for u, v in ((us[j], v0), (us[q], v0), (us[q], v1), (us[j], v1))])
    M.f(rows[0], [cuv("flesh_green", 0.5, 0.5)] * 4)
    M.f(rows[-1], [cuv("flesh_green", 0.5, 0.5)] * 4)
    return M.done(name, matrix, crisp=45)


# ---------------------------------------------------------------- pineapple

def pineapple_wedge(name, k=1, matrix=None, slit=True):
    """A piece of a round slice, point down, skin up, its face to the front. Origin: the top of the slot in its point."""
    ro, ri, t, half = 0.056, 0.010, 0.013, math.radians(27)
    n = int(12 * k)
    M = Mesh()
    rows = []
    for y, s in ((-0.5, 0.94), (-0.28, 1.0), (0.28, 1.0), (0.5, 0.94)):
        row = []
        for i in range(n + 1):
            a = math.pi / 2 + half - 2 * half * i / n
            rr = ro * s * (0.955 + 0.06 * abs(math.sin(i / n * math.pi * 2.5)))
            row.append(M.v(rr * math.cos(a), y * t, rr * math.sin(a)))
        row += [M.v(ri * math.sin(half), y * t, ri * math.cos(half)), M.v(-ri * math.sin(half), y * t, ri * math.cos(half))]
        rows.append(row)

    def face(p):
        return cuv("pine_flesh", 0.5 + 0.5 * p.x / ro * 0.985, 0.5 + 0.5 * p.z / ro * 0.985)
    m = len(rows[0])
    for row in (rows[0], rows[-1]):
        hub = M.v(0, row[0].co.y, ro * 0.62)
        for i in range(m):
            q = (i + 1) % m
            M.f([hub, row[i], row[q]], [face(p.co) for p in (hub, row[i], row[q])])
    vv = (0.30, 0.36, 0.52, 0.58)
    for a in range(3):
        for i in range(m):
            q = (i + 1) % m
            vs = [rows[a][i], rows[a][q], rows[a + 1][q], rows[a + 1][i]]
            if i < n:
                us = [cuv("pine_skin", 0.10 + 0.28 * ii / n, v) for ii, v in ((i, vv[a]), (i + 1, vv[a]), (i + 1, vv[a + 1]), (i, vv[a + 1]))]
            else:
                us = [cuv("pine_flesh", 0.52 + math.hypot(p.co.x, p.co.z) / ro * 0.4, 0.5 + p.co.y / t * 0.1) for p in vs]
            M.f(vs, us)
    top = 0.024
    o = M.done(name, T((0, 0, -top)) if slit else None, crisp=35)
    if slit:
        cut(o, T((0, 0, -0.022)), (0.0024, 0.1, 0.044), "pine_flesh", (0.7, 0.5))
    return placed(o, matrix)


def blade(M, length, width, bend, cell, m, rows=6, fold=0.25, profile=None, cols=2, curl=0.0):
    """One leaf as a single skin: up +Z from the origin, leaning over to -Y as it rises (bend, radians)."""
    out = []
    p, a = Vector((0, 0, 0)), 0.0
    for i in range(rows + 1):
        t = i / rows
        w = width / 2 * (profile(t) if profile else (0.55 + 1.2 * t) * (1 - t ** 2.2) ** 0.8)
        nrm = Vector((0, -math.cos(a), -math.sin(a)))
        row = []
        for j in range(cols + 1):
            u = j / cols * 2 - 1
            row.append((M.v(m @ (p + Vector((u * w, 0, 0)) + nrm * (fold * abs(u) * w - curl * (u * u) * w))), 0.5 + 0.5 * u, t))
        out.append(row)
        a = bend * (t + 1 / rows) ** 1.3
        p = p + Vector((0, -math.sin(a), math.cos(a))) * (length / rows)
    for i in range(rows):
        for j in range(cols):
            q = [out[i][j], out[i][j + 1], out[i + 1][j + 1], out[i + 1][j]]
            M.f([c[0] for c in q], [cuv(cell, c[1], c[2]) for c in q])


def pineapple_leaves(name, k=1, matrix=None):
    """Leaves from a pineapple's crown, fanned, front to -Y. Origin: where they go in behind the rim."""
    M = Mesh()
    for turn, lean, length, bend in ((0.0, 0.03, 0.105, 0.28), (0.42, -0.02, 0.088, 0.55), (-0.40, 0.0, 0.092, 0.5), (0.86, 0.02, 0.066, 0.8), (-0.8, 0.03, 0.062, 0.85)):
        m = T((0, abs(turn) * 0.004, -0.018)) @ R(turn, 4, "Y") @ R(lean, 4, "X")
        blade(M, length, 0.0165, bend, "pine_leaf", m, rows=int(7 * k), fold=0.4)
    return M.done(name, matrix, mat="food_leaf", closed=False, crisp=0)


# ---------------------------------------------------------------- small things

def lathe(name, prof, uv_at, k=1, segs=14, matrix=None, crisp=50, squash=1.0):
    """prof (radius, z) bottom to top; uv_at(share round, index) gives the picture's place."""
    n = int(segs * k)
    M = Mesh()
    rows = [[M.v(max(r, 0) * math.sin(TAU * j / n), -max(r, 0) * math.cos(TAU * j / n) * squash, z) for j in range(n)] for r, z in prof]
    M.grid(rows, lambda i, j: uv_at(j / n, i), loop=True)
    return M.done(name, matrix, crisp=crisp)


def tube(name, pts, rad, cell, k=1, sides=5, matrix=None, mat="food"):
    n = int(sides * max(1, k))
    M = Mesh()
    pts = [Vector(p) for p in pts]
    side, rows = None, []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = d.cross(Vector((0.3, 1, 0.1))).normalized() if side is None else (side - d * side.dot(d)).normalized()
        up = d.cross(side)
        r = rad[i] if hasattr(rad, "__len__") else rad
        rows.append([M.v(p + (side * math.cos(TAU * j / n) + up * math.sin(TAU * j / n)) * r) for j in range(n)])
    M.grid(rows, lambda i, j: cuv(cell, j / n, i / (len(pts) - 1)), loop=True)
    M.f(rows[0], [cuv(cell, 0.5, 0.02)] * n)
    M.f(rows[-1], [cuv(cell, 0.5, 0.98)] * n)
    return M.done(name, matrix, mat=mat, crisp=60)


def cherry(name, k=1, matrix=None, stem=True):
    """A cherry on its stem. Origin: its foot."""
    r = 0.0105
    prof = []
    m = int(9 * k)
    for i in range(m + 1):
        a = math.pi * i / m
        z = r * (1 - math.cos(a)) * 0.95
        if i > m * 0.72:
            z -= 0.0042 * ((i / m - 0.72) / 0.28) ** 2
        prof.append((r * math.sin(a) if 0 < i < m else 0.0, z))
    parts = [lathe("b", prof, lambda u, i: cuv("cherry", u, i / m), k, 16, crisp=0)]
    if stem:
        z = prof[-1][1] - 0.0008
        parts.append(tube("s", [(0, 0, z), (0.0006, 0, z + 0.008), (0.003, 0.0005, z + 0.017), (0.007, 0.001, z + 0.026), (0.0125, 0.001, z + 0.034), (0.0145, 0.001, z + 0.0365)],
                          [0.0009, 0.0006, 0.0006, 0.0006, 0.0008, 0.0013], "stem_brown", k))
    return placed(join(name, parts), matrix)


def mint_leaf(M, m, length, bend, k=1):
    rows = int(9 * k)

    def outline(t):
        if t >= 1:
            return 0.0
        base = max(0.10, math.sin(math.pi * (t * 0.93 + 0.05) ** 0.78)) ** 0.85
        return base * (1.06 if round(t * rows) % 2 else 0.93)     # toothed edge
    blade(M, length, length * 0.64, bend, "mint_leaf", m, rows=rows, fold=0.30, profile=outline, cols=2 if k == 1 else 4, curl=0.12 if k > 1 else 0.0)


def mint_sprig(name, k=1, matrix=None, seed=4):
    """A sprig's top: pairs of leaves crossing up a stem, the smallest at the crown. Origin: where it leaves the drink."""
    rnd = random.Random(seed)
    M = Mesh()
    for i, (z, length, lean, bend) in enumerate([(0.006, 0.034, 0.98, 1.0), (0.014, 0.035, 0.80, 0.95), (0.021, 0.032, 0.60, 0.9), (0.027, 0.026, 0.38, 0.75), (0.031, 0.017, 0.2, 0.5)]):
        for s in range(2 if i < 4 else 3):
            a = i * math.pi / 2 + (s * math.pi if i < 4 else s * TAU / 3) + rnd.uniform(-0.22, 0.22) + 0.35
            m = T((0, 0, z)) @ R(a, 4, "Z") @ R(lean + rnd.uniform(-0.12, 0.12), 4, "X") @ T((0, 0, 0.0022)) @ R(rnd.uniform(-0.25, 0.25), 4, "Z")
            mint_leaf(M, m, length * rnd.uniform(0.92, 1.08), bend, k)
    leaves = M.done("l", None, mat="food_leaf", closed=False, crisp=0)
    stem = tube("s", [(0.001, 0, -0.022), (0, 0, 0), (0, 0, 0.018), (0, 0, 0.033)], [0.0014, 0.0014, 0.0011, 0.0006], "stem_green", k, mat="food_leaf")
    return placed(join(name, [leaves, stem]), matrix)


def orchid(name, k=1, matrix=None):
    """A small purple orchid looking to -Y and a little up. Origin: the back of the flower, where it lies on the rim."""
    M = Mesh()
    rows = int(6 * k)

    def petal(turn, length, width, bend, back, tipped):
        m = R(turn, 4, "Y") @ T((0, back, 0.0015)) @ R(tipped, 4, "X")
        blade(M, length, width, bend, "orchid_petal", m, rows=rows, fold=0.1, cols=2 if k == 1 else 4,
              profile=lambda t: max(0.10, math.sin(math.pi * (0.06 + t * 0.94) ** 0.85)) ** 0.65 if t < 1 else 0.22)
    for turn in (0.0, 2.25, -2.25):
        petal(turn, 0.0275, 0.0135, 0.35, -0.001, -0.18)
    for turn in (1.16, -1.16):
        petal(turn, 0.0285, 0.023, 0.30, -0.0025, -0.10)
    m = R(math.pi, 4, "Y") @ T((0, -0.004, 0.000)) @ R(0.95, 4, "X")
    blade(M, 0.020, 0.0165, -1.5, "orchid_lip", m, rows=rows, fold=-0.65, cols=2 if k == 1 else 6,
          profile=lambda t: 0.45 + 0.75 * math.sin(math.pi * (t * 0.9 + 0.08)) ** 1.5 if t < 1 else 0.5)
    petals = M.done("p", None, mat="food_leaf", closed=False, crisp=0)
    column = lathe("c", [(0, 0), (0.0026, 0.0005), (0.0030, 0.004), (0.0022, 0.0075), (0, 0.0088)], lambda u, i: cuv("orchid_petal", 0.5, 0.05 + 0.02 * i), k, 8,
                   matrix=T((0, -0.001, 0.001)) @ R(math.pi / 2 + 0.25, 4, "X"))
    column.data.materials[0] = S.mat("food_leaf")
    stem = tube("s", [(0, -0.001, 0), (0, 0.004, -0.003), (0, 0.006, -0.012), (0, 0.006, -0.02)], 0.0011, "stem_green", k, mat="food_leaf")
    return placed(join(name, [petals, column, stem]), (matrix or Matrix()) @ R(-0.30, 4, "X") @ T((0, -0.004, 0)))


def cinnamon(name, k=1, matrix=None, length=0.085, thick=1.0):
    """A stick of rolled bark standing up, both edges curled in. Origin: 30 mm up it, where it meets the drink."""
    n = int(13 * k)
    th = 0.0011
    curl = []
    for i in range(n + 1):                     # one curl, from its middle outward
        t = i / n
        a = -math.pi * 0.35 - math.pi * 2.15 * (1 - t) + math.pi * 0.85
        rr = 0.0012 + 0.0024 * t
        curl.append(Vector((0.0034 + rr * math.cos(a), rr * math.sin(a))))
    pts = curl + [Vector((-p.x, p.y)) for p in reversed(curl)]
    M = Mesh()
    outer, inner = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        nn = Vector((d.y, -d.x))
        outer.append((p + nn * th * 0.5) * thick)
        inner.append((p - nn * th * 0.5) * thick)
    loop = outer + list(reversed(inner))
    rows = [[M.v(p.x * s, p.y * s, z + 0.0006 * math.sin(i * 1.7)) for i, p in enumerate(loop)]
            for z, s in ((-0.030, 0.97), (-0.0295, 1), (length - 0.0305, 1), (length - 0.030, 0.97))]
    c = len(loop)
    M.grid(rows, lambda i, j: cuv("cinnamon_bark", abs((j / c * 2) % 2 - 1), (0, 0.01, 0.99, 1)[i]), loop=True)
    for row in (rows[0], rows[-1]):
        for i in range(len(pts) - 1):
            M.f([row[i], row[i + 1], row[c - 2 - i], row[c - 1 - i]], [cuv("cinnamon_bark", 0.2 + 0.04 * q, 0.5) for q in range(4)])
    return M.done(name, matrix, crisp=50)


def olive(name, k=1, matrix=None):
    """A green olive lying front to back, its red pepper to the front. Origin: its middle (a pick goes through it left to right)."""
    r, L = 0.0088, 0.0115
    m = int(8 * k)
    prof = [(0, -L * 0.93), (0.0021, -L * 0.945), (0.0026, -L * 0.90)]
    a0 = math.asin(0.0032 / r)
    for i in range(m + 1):
        a = a0 + (math.pi - a0) * i / m
        prof.append((r * math.sin(a) if i < m else 0, -L * math.cos(a)))
    n = int(16 * k)
    M = Mesh()
    rows = [[M.v(q * math.sin(TAU * j / n), -q * math.cos(TAU * j / n), z) for j in range(n)] for q, z in prof]

    def uv(u, i, deep):
        if deep:
            return cuv("olive", u, 0.02)
        return cuv("pimento", u, i / 2) if i < 3 else cuv("olive", u, 0.12 + 0.86 * (i - 3) / m)
    for i in range(len(rows) - 1):
        for j in range(n):
            q = (j + 1) % n
            M.f([rows[i][j], rows[i][q], rows[i + 1][q], rows[i + 1][j]], [uv(jj / n, ii, i == 2) for jj, ii in ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))])
    return M.done(name, (matrix or Matrix()) @ R(-math.pi / 2, 4, "X") @ R(math.pi, 4, "X") @ R(math.pi, 4, "X"), crisp=50)


def bean(name, k=1, matrix=None):
    """A coffee bean, crease up, lying on z 0."""
    a, b, h = 0.0036, 0.0054, 0.0036
    n, m = int(12 * k), int(4 * k)
    M = Mesh()
    rows = []
    for i in range(m + 1):
        t = math.pi / 2 * i / m
        rows.append([M.v(a * math.sin(t) * math.cos(TAU * j / n), b * math.sin(t) * math.sin(TAU * j / n), h * (1 - math.cos(t)) * 0.72) for j in range(n)])
    M.grid(rows, lambda i, j: cuv("bean", 0.86 + 0.1 * math.cos(TAU * j / n), 0.5 + 0.4 * math.sin(TAU * j / n)), loop=True)
    top = rows[-1]
    z = top[0].co.z
    r2 = [M.v(q.co.x * 0.8, q.co.y * 0.85, z + h * 0.22) for q in top]
    lo = [M.v(q.co.x * 0.01, q.co.y * 0.80, z + h * 0.12) for q in top]

    def uv(q):
        return cuv("bean", 0.5 + 0.5 * q.co.x / a, 0.5 + 0.5 * q.co.y / b)
    for j in range(n):
        q = (j + 1) % n
        for vs in ([top[j], top[q], r2[q], r2[j]], [r2[j], r2[q], lo[q], lo[j]]):
            M.f(vs, [uv(p) for p in vs])
    M.f(lo, [uv(p) for p in lo])
    return M.done(name, matrix, crisp=60)


def coffee_beans(name, k=1, matrix=None):
    """Three beans laid in a star, as on an espresso martini. Origin: the middle, on the foam."""
    objs = [bean("b%d" % i, k, R(TAU * i / 3 + 0.2, 4, "Z") @ T((0, 0.0068, 0)) @ R(0.10, 4, "Y")) for i in range(3)]
    return placed(join(name, objs), matrix)


def grated_nutmeg(name, k=1, matrix=None, count=110, reach=0.017):
    """A dusting: tiny shavings lying over a patch 34 mm across, thickest in the middle. Origin: its middle, on the drink."""
    rnd = random.Random(8)
    M = Mesh()
    for i in range(int(count * k)):
        q, a = reach * rnd.random() ** 0.75, rnd.random() * TAU
        m = T((q * math.cos(a), q * math.sin(a), 0.0001)) @ R(rnd.random() * TAU, 4, "Z")
        L, W, H = rnd.uniform(0.0005, 0.0015), rnd.uniform(0.0003, 0.0006), rnd.uniform(0.0003, 0.0007)
        base = [M.v(m @ Vector(p)) for p in ((-L, -W * 0.6, 0), (L * 0.8, -W, 0), (L, W * 0.7, 0), (-L * 0.7, W, 0))]
        tip = M.v(m @ Vector((rnd.uniform(-0.3, 0.3) * L, 0, H)))
        u, v = rnd.uniform(0.1, 0.85), rnd.uniform(0.1, 0.85)
        for j in range(4):
            M.f([base[j], base[(j + 1) % 4], tip], [cuv("nutmeg", u, v), cuv("nutmeg", u + 0.1, v), cuv("nutmeg", u, v + 0.1)])
    return M.done(name, matrix, closed=False, crisp=0)


# ---------------------------------------------------------------- whole things for the bar and the pictures

def pineapple(name, k=1, matrix=None, tall=0.135, r=0.056):
    """A whole pineapple standing on its foot, crown and all (two skins: the body, and the leaves as food_leaf)."""
    n, m = int(18 * k), int(9 * k)
    prof = []
    for i in range(m + 1):
        t = i / m
        prof.append((r * (math.sin(math.pi * (0.13 + 0.75 * t)) ** 0.55) * (1 - 0.10 * t) if 0 < i < m else 0.0, tall * t if i < m else tall * 0.985))
    prof[0] = (0.0, 0.0)
    prof.insert(1, (r * 0.62, 0.0))
    top = len(prof) - 1
    body = lathe("b", prof, lambda u, i: cuv("pine_skin", (u * 2) % 1.0001 if (u * 2) <= 1 else u * 2 - 1, i / top), k, 18, crisp=60)
    M = Mesh()
    rnd = random.Random(5)
    for ring, (count, lean, length, bend) in enumerate(((8, 0.85, 0.075, 0.9), (7, 0.55, 0.095, 0.7), (5, 0.25, 0.11, 0.45), (3, 0.08, 0.105, 0.2))):
        for i in range(count):
            a = TAU * (i + 0.5 * ring) / count + rnd.uniform(-0.15, 0.15)
            m4 = T((0, 0, tall * 0.96 + ring * 0.006)) @ R(a, 4, "Z") @ T((0, -0.008 + ring * 0.002, 0)) @ R(lean, 4, "X")
            blade(M, length * rnd.uniform(0.9, 1.1), 0.020, bend, "pine_leaf", m4, rows=int(4 * k), fold=0.4)
    crown = M.done("c", None, mat="food_leaf", closed=False, crisp=0)
    if matrix is not None:
        body.data.transform(matrix)
        crown.data.transform(matrix)
    body.name, crown.name = name, name + "_crown"
    return [body, crown]


def bowl(name, r=0.13, high=0.07, k=1, matrix=None):
    """A turned wooden bowl, hollow."""
    prof = [(0, 0), (r * 0.42, 0), (r * 0.45, 0.006), (r * 0.80, high * 0.45), (r * 0.98, high * 0.92), (r, high), (r * 0.95, high), (r * 0.74, high * 0.45), (r * 0.40, 0.014), (0, 0.012)]
    return lathe(name, prof, lambda u, i: cuv("bowl_wood", (u * 3) % 1.0001 if u < 1 else 1.0, (0.02, 0.05, 0.1, 0.4, 0.92, 0.98, 0.98, 0.35, 0.1, 0.02)[i]), k, 20, matrix=matrix, crisp=50)
