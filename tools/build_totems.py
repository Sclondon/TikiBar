# The four finished totems: carves each log in numbers (carve.py, totem_designs.py, totem_skin.py), makes a light mesh of
# it, and lays the carving's colour, shade and fine relief into one picture sheet that all four share.
#   blender -b --factory-startup --python tools/build_totems.py [-- <triangles each, 5900>]
# Saves tools/totems.blend (the four side by side, to edit) and exports models/totem_a.glb .. totem_d.glb: foot at the
# origin, front to -Y, one material "totem". Pictures: textures/totems.png (colour) and textures/totems_normal.png.
# The sheet: four upright strips, a to d; across a strip = once round (the back at its edges, more room for the front),
# up it = up the log, and the top end's rings in a square at the head of the strip.
import bpy, bmesh, math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import totem_designs as T
from relief import lay_relief
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from totem_skin import Skin, blur, sample, noise, col, mix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TRIS = int(argv[0]) if argv else 5900
N = 1536                # colour sheet
STRIP, PAD = N // 4, 8
CAP = 128               # rows at the head of a strip for the top end
TONES = {"a": (.95, .98, 1.02), "b": (1.0, 1.04, 1.08), "c": (.88, .93, 1.02), "d": (.99, .98, .97)}

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sheet = np.zeros((N, N, 3), np.float32)
bumps = np.zeros((N, N, 3), np.float32)
bumps[..., 2] = 1
mat = bpy.data.materials.new("totem")
mat.use_nodes = True


class Lay:
    """Where each spot of a skin goes on its strip: along(u) and up(v) in pixels, and back again."""

    def __init__(self, S, strip):
        H, W = S.R.shape
        self.H, self.W = H, W
        R = blur(S.fine, .012 / S.cz, .012 / S.cx)
        dth = 2 * np.pi / W
        ds = np.hypot(R * dth, np.roll(R, -1, 1) - R)
        ds = blur(ds, .06 / S.cz, 1)
        a = np.abs(S.th)
        ds *= (.40 + .60 / (1 + np.exp((a - 1.9) / .16)))[None, :]
        c = np.concatenate([np.zeros((H, 1), np.float32), np.cumsum(ds, 1)], 1)
        self.edge = c / c[:, -1:]                      # (H, W + 1): share of the way round at each column's left edge
        up = np.hypot(np.gradient(R, axis=0), S.cz)[:, a < 1.3]
        up = np.percentile(up, 80, axis=1)
        up = np.convolve(np.pad(up, 20, mode="edge"), np.ones(41) / 41, "valid")
        c = np.concatenate([[0], np.cumsum(up)])
        self.rise = c / c[-1]
        self.x0, self.w = strip * STRIP + PAD, STRIP - 2 * PAD
        self.y0, self.h = PAD, N - CAP - 2 * PAD

    def to_px(self, row, column):
        """row 0..H, column 0..W (cell edges) -> pixels on the sheet, y up."""
        r = np.clip(row, 0, self.H - 1.001)
        r0 = np.floor(r).astype(int)
        f = r - r0
        c = np.clip(column, 0, self.W)
        c0 = np.minimum(np.floor(c).astype(int), self.W - 1)
        g = c - c0
        e = self.edge
        a = e[r0, c0] * (1 - g) + e[r0, c0 + 1] * g
        b = e[r0 + 1, c0] * (1 - g) + e[r0 + 1, c0 + 1] * g
        return self.x0 + (a * (1 - f) + b * f) * self.w, self.y0 + np.interp(row, np.arange(self.H + 1), self.rise) * self.h

    def cells(self):
        """For every pixel of the strip below the end square: which (row, column) of the skin it shows."""
        ny = self.h + 2 * PAD
        y = (np.arange(ny) + .5 - PAD) / self.h
        rows = np.interp(y, self.rise, np.arange(self.H + 1)) - .5
        x = (np.arange(STRIP) + .5 - PAD) / self.w
        out = np.zeros((ny, STRIP), np.float32)
        for i, r in enumerate(rows):
            e = self.edge[int(np.clip(round(r), 0, self.H - 1))]
            out[i] = np.interp(x % 1.0, e, np.arange(self.W + 1)) + np.floor(x) * self.W
        return np.repeat(rows[:, None], STRIP, 1).astype(np.float32), out - .5


def open_rings(bm):
    """The mesh's open edges as rings of corners, wound so a lid made of them faces out."""
    nxt = {}
    for e in bm.edges:
        if e.is_boundary:
            l = e.link_loops[0]
            nxt[l.link_loop_next.vert] = l.vert
    rings = []
    while nxt:
        v, first = nxt.popitem()
        ring = [v]
        while first is not ring[0]:
            ring.append(first)
            first = nxt.pop(first)
        rings.append(ring)
    return rings


def unfold(bm):
    """Making the mesh light can leave a sliver folded back on itself: find those as inside_out.py does and close them up."""
    for turn in range(12):
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bm.normal_update()
        bm.faces.ensure_lookup_table()
        bm.verts.index_update()
        tree = BVHTree.FromPolygons([v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
        bad = []
        for f in bm.faces:
            at = f.calc_center_median() + f.normal * 3e-4
            way = (f.normal + Vector((.0131, .0071, .0117))).normalized()
            hits = 0
            while hits < 40:
                hit = tree.ray_cast(at, way)
                if hit[0] is None:
                    break
                hits += 1
                at = hit[0] + way * 3e-5
            if hits % 2 or f.calc_area() < 1e-9:
                bad.append(f)
        print("  folded", len(bad))
        if not bad:
            return
        done, short = set(), []
        for f in bad:
            if not done & set(f.verts):
                e = min(f.edges, key=lambda e: e.calc_length())
                short.append(e)
                done |= {v for g in e.verts for h in g.link_faces for v in h.verts}
        bmesh.ops.collapse(bm, edges=short, uvs=False)


def light_mesh(name, S, L):
    H, W = S.R.shape
    P = S.points(blur(S.plain, .0022 / S.cz, .0022 / S.cx))
    ry = np.unique(np.round(np.linspace(0, H - 1, int(S.log.tall / .0048))).astype(int))
    cx = np.arange(0, W, 3)
    G = P[np.ix_(ry, cx)]
    G[0, :, 2], G[-1, :, 2] = 0, S.log.tall
    h, w = G.shape[:2]
    idx = np.arange(h * w).reshape(h, w)
    nx = np.roll(idx, -1, 1)
    q = np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(G.reshape(-1, 3).tolist(), [], q.tolist())
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("light", "DECIMATE")
    m.ratio = (TRIS - 220) / (len(q) * 2)
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="light")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    # shut the ends while looking for folds, so inside and outside mean something
    for r in open_rings(bm):
        bm.faces.new(r).material_index = 1
    unfold(bm)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context="FACES")
    # the join at the back: cut the faces there along it, so none lies across two edges of the strip
    back = [f for f in bm.faces if any(v.co.x > 0 for v in f.verts) and any(v.co.x < 0 for v in f.verts)
            and all(v.co.y > 0 for v in f.verts)]
    geom = back + list({e for f in back for e in f.edges}) + list({v for f in back for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0, 0, 0), plane_no=(1, 0, 0))
    bmesh.ops.dissolve_degenerate(bm, edges=[e for e in bm.edges if not e.is_boundary], dist=.0012)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    uvl = bm.loops.layers.uv.new("UVMap")
    # each corner's place on the skin: the angle is plain; the height is found by undoing the lean
    co = np.array([v.co for v in bm.verts])
    bm.verts.index_update()
    th = np.arctan2(co[:, 0], -co[:, 1])
    z = co[:, 2].copy()
    for _ in range(12):
        z = co[:, 2] - sample(S.drop, z / S.cz - .5, (th + np.pi) / (2 * np.pi) * W - .5)
    row = np.clip(z / S.cz, 0, H)
    for f in bm.faces:
        side = sum(v.co.x for v in f.verts)
        ii = [l.vert.index for l in f.loops]
        c = (th[ii] + np.pi) / (2 * np.pi) * W
        if (co[ii, 1] > 0).all():  # by the join, a corner on (or a hair past) the line belongs to its face's own side
            c = np.where(c < W / 4, W, c) if side > 0 else np.where(c > W * 3 / 4, 0, c)
        assert c.max() - c.min() < W / 3, "a face lies across the join"
        x, y = L.to_px(row[ii], c)
        for l, a, b in zip(f.loops, x, y):
            l[uvl].uv = (a / N, b / N)
        f.smooth = True
    # the two sawn ends
    ends = {}
    for e in bm.edges:
        if e.is_boundary:
            top = e.verts[0].co.z > 1
            ends.setdefault(top, []).append(e)
            e.smooth = False
    for top, es in ends.items():
        mid = bm.verts.new((0, 0, S.log.tall if top else 0))
        for e in es:
            f = bm.faces.new((e.verts[0], e.verts[1], mid))
            f.smooth = False
            f.normal_update()
            if (f.normal.z > 0) != top:
                f.normal_flip()
            for l in f.loops:
                if top:
                    k = (CAP - 2 * PAD) / 2 / .47
                    l[uvl].uv = ((L.x0 + L.w / 2 + l.vert.co.x * k) / N, (N - CAP / 2 + l.vert.co.y * k) / N)
                else:
                    l[uvl].uv = ((L.x0 + 4 + l.vert.co.x * 8) / N, (L.y0 + 4 + l.vert.co.y * 8) / N)
    print("  open or doubled edges", sum(len(e.link_faces) != 2 for e in bm.edges))
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.append(mat)
    return o


def sawn_end(S, seed):
    """The top of the log: rings, a few checks from the middle, darker to the rim."""
    y, x = np.mgrid[0:CAP, 0:STRIP].astype(np.float32)
    k = .47 / ((CAP - 2 * PAD) / 2)
    x, y = (x + .5 - STRIP / 2) * k, (y + .5 - CAP / 2) * k
    r, a = np.hypot(x * 1.04 + .02, y), np.arctan2(y, x)
    wob = noise((CAP, STRIP), 6, 14, seed) * .006
    ring = .5 + .5 * np.sin((r + wob) * 260 + 2 * np.sin(r * 40))
    c = mix(col("6a3a1d")[None, None] * np.ones((CAP, STRIP, 1), np.float32), col("8f5a30"), ring * .6)
    crack = np.min([np.abs(np.sin((a - b) / 2)) * r / (.35 - np.minimum(r, .34)) * .5 for b in (.4, 2.3, 3.9, 5.3)], 0)
    c = mix(c, col("1d0d06"), np.clip(1 - crack / .007, 0, 1) * .8)
    return mix(c, col("3a1d0e"), np.clip((r - .22) / .2, 0, .8))


def picture(name, a, data):
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    if data:
        im.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(a, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = os.path.join(ROOT, "textures", name + ".png")
    im.file_format = "PNG"
    im.save()
    print("WROTE", im.filepath_raw, w, h)
    return im


made = []
for i, k in enumerate("abcd"):
    t = time.time()
    S = Skin(T.ALL[k](), 10 + ord(k))
    L = Lay(S, i)
    rows, cols = L.cells()
    c = S.colour(TONES[k])
    # settle the colour to the sheet's coarser weave first, or thin cuts sparkle
    c = np.stack([blur(c[..., j], .75, 1.2) for j in range(3)], -1)
    x0 = i * STRIP
    sheet[:rows.shape[0], x0:x0 + STRIP] = np.clip(sample(c, rows, cols), 0, 1)
    sheet[N - CAP:, x0:x0 + STRIP] = sawn_end(S, 5 + i)
    o = light_mesh("totem_" + k, S, L)
    bumps[:rows.shape[0], x0:x0 + STRIP] = lay_relief(
        o, sample(S.normals(), rows, cols), x0, 0, (N, N))
    v = np.array([p.co for p in o.data.vertices])
    print("TOTEM", k, "triangles", len(o.data.polygons), "size", np.round(v.max(0) - v.min(0), 3), "lowest", v[:, 2].min(),
          round(time.time() - t, 1), "s")
    made.append(o)

colour = picture("totems", sheet, False)
b = bumps.reshape(N // 3, 3, N // 3, 3, 3).mean((1, 3))  # a third of the size does for the relief
b /= np.linalg.norm(b, axis=-1, keepdims=True)
relief = picture("totems_normal", b * .5 + .5, True)

nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Roughness"].default_value = .55
tx = nt.nodes.new("ShaderNodeTexImage")
tx.image = colour
nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
tn = nt.nodes.new("ShaderNodeTexImage")
tn.image = relief
nm = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

for i, o in enumerate(made):  # one at a time at the origin for the game, then side by side for the .blend
    for p in made:
        p.select_set(p is o)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", o.name + ".glb"), export_format="GLB", use_selection=True,
                              export_yup=True, export_tangents=True, export_image_format="NONE")
for i, o in enumerate(made):
    o.location.x = (i - 1.5) * 1.05
bpy.ops.file.make_paths_relative() if bpy.data.filepath else None
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "totems.blend"), relative_remap=True)
