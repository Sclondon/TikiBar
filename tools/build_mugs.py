# The ten tiki vessels: takes each clay shape of mug_designs.py, makes a light mesh of it, asks the clay what every spot
# of the light mesh's picture shows (its true facing, colour, how hollow it lies), glazes it, and lays all ten on one sheet.
#   blender -b --factory-startup --python tools/build_mugs.py -- make <name> [pictures to this folder]    one mug, to tools/_mugs/
#   blender -b --factory-startup --python tools/build_mugs.py -- join                                     all of them together
# join writes tools/mug_places.json (for build_classics.py), saves tools/tiki_mugs.blend and exports models/tiki_mugs.glb: <name> (card) and <name>_lo (bar), foot at the origin,
# front to -Y, one material "tiki_mugs"; textures/tiki_mugs.png (colour; its alpha is the roughness), tiki_mugs_normal.png.
import bpy, bmesh, json, math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import sculpt
from sculpt import rgb, smooth01, noise3
import mug_designs as M
from outline_kit import outline

argv = sys.argv[sys.argv.index("--") + 1:]
CACHE = os.path.join(HERE, "_mugs")
os.makedirs(CACHE, exist_ok=True)
CELL_W, CELL_H = 1024, 408  # each mug's place on the sheet: two across, five up
SHEET = 2048
TRIS = {"parrot_mug": 4200, "puffer_mug": 3800, "pineapple_mug": 3900, "volcano_bowl": 3600, "conch_shell": 2600, "coconut": 1500,
        "barrel_mug": 2300, "bamboo_mug": 2300}
LO = 700
LO_OF = {"volcano_bowl": 740, "parrot_mug": 960, "pineapple_mug": 860}
CELL = float(os.environ.get("MUG_CELL", ".0008"))


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def unfold(bm):
    """A light mesh can keep a sliver folded back on itself: find those as inside_out.py does and close them up."""
    least = None
    for turn in range(14):
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bm.normal_update()
        bm.faces.ensure_lookup_table()
        bm.verts.index_update()
        tree = BVHTree.FromPolygons([v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
        bad = []
        for f in bm.faces:
            at = f.calc_center_median() + f.normal * 2e-5
            way = (f.normal + Vector((.0131, .0071, .0117))).normalized()
            hits = 0
            while hits < 40:
                hit = tree.ray_cast(at, way)
                if hit[0] is None:
                    break
                hits += 1
                at = hit[0] + way * 2e-6
            if hits % 2 or f.calc_area() < 1e-10:
                bad.append(f)
        if least is None or len(bad) < least[0]:
            least = (len(bad), bm.copy())
        if turn == 0:
            print("   folded", len(bad))
        if not bad:
            return turn
        if turn < 2:  # first try the other way across the pair of faces
            for f in bad:
                if f.is_valid:
                    bmesh.utils.edge_rotate(max(f.edges, key=lambda e: e.calc_length()), turn == 1)
            continue
        done, short = set(), []
        for f in bad:
            if not done & set(f.verts):
                short.append(min(f.edges, key=lambda e: e.calc_length()))
                done |= {v for g in short[-1].verts for h in g.link_faces for v in h.verts}
        bmesh.ops.collapse(bm, edges=short, uvs=False)
    print("  STILL FOLDED", least[0])
    me = bpy.data.meshes.new("least")
    least[1].to_mesh(me)
    bm.clear()
    bm.from_mesh(me)


def whole(me):
    seen = {}
    for p in me.polygons:
        for k in p.edge_keys:
            seen[k] = seen.get(k, 0) + 1
    return all(n == 2 for n in seen.values())


def lighten(P, F, tris, name):
    me = bpy.data.meshes.new(name)
    n = F.shape[1]
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, n, dtype=np.int32))
    me.update(calc_edges=True)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    m = o.modifiers.new("light", "DECIMATE")
    m.ratio = tris / (len(F) * (n - 2))
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="light")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    unfold(bm)
    for f in bm.faces:
        f.smooth = True
    print("  ", name, "triangles", len(bm.faces), "open edges", sum(len(e.link_faces) != 2 for e in bm.edges))
    bm.to_mesh(o.data)
    bm.free()
    return o


def charts(me, fine=.0004, lean=.36):
    """Cuts the skin into pieces that lie flat without folding over themselves (a leaf never shares a piece with the mug
    behind it) and lays each down square on, all at one scale. Gives (corners in the flat, piece of each face)."""
    import heapq
    n = len(me.polygons)
    V = np.array([v.co for v in me.vertices])
    F = np.array([p.vertices for p in me.polygons])
    N = np.array([p.normal for p in me.polygons])
    A = np.array([p.area for p in me.polygons])
    edge = {}
    for f in range(n):
        for j in range(3):
            edge.setdefault(frozenset((F[f, j], F[f, (j + 1) % 3])), []).append(f)
    near = [[] for _ in range(n)]
    for fs in edge.values():
        if len(fs) == 2:
            near[fs[0]].append(fs[1])
            near[fs[1]].append(fs[0])
    # a softer facing, so pieces follow the form and not each bump
    S = N * A[:, None]
    for _ in range(6):
        S = np.array([S[f] + sum((S[g] for g in near[f]), np.zeros(3)) * .5 for f in range(n)])
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    isl = np.full(n, -1)
    uv = np.zeros((n, 3, 2), np.float32)

    def cells(t):
        lo, hi = np.floor(t.min(0) / fine).astype(int), np.ceil(t.max(0) / fine).astype(int) + 1
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        X, Y = X * fine, Y * fine
        a, b, c = t
        s = [(q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0]) for p, q in ((a, b), (b, c), (c, a))]
        m = (s[0] >= 0) & (s[1] >= 0) & (s[2] >= 0)
        i, j = np.nonzero(m)
        return [(lo[0] + x, lo[1] + y) for y, x in zip(i, j)]
    k = 0
    for seed in np.argsort(-A):
        if isl[seed] >= 0:
            continue
        z = S[seed]
        x = np.cross([0, 0, 1], z) if abs(z[2]) < .9 else np.cross([0, -1, 0], z)
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        full = set()
        heap = [(0, int(seed))]
        while heap:
            _, f = heapq.heappop(heap)
            if isl[f] >= 0 or N[f] @ z < (lean if f != seed else .05):
                continue
            t = V[F[f]] @ np.stack([x, y], 1)
            c = cells(t)
            if sum(q in full for q in c) > max(1, len(c) * .04):
                continue
            full.update(c)
            isl[f] = k
            uv[f] = t
            for g in near[f]:
                if isl[g] < 0:
                    heapq.heappush(heap, (1 - N[g] @ z, g))
        k += 1
    return uv, isl


def lay_out(o, info):
    """Flattens the skin into its cell of the sheet, the inside smaller than the outside."""
    bpy.context.view_layer.objects.active = o
    o.data.uv_layers.new(name="UVMap")
    me = o.data
    uv, isl = charts(me)
    for k in range(isl.max() + 1):  # pieces kept apart, so the packing knows them
        uv[isl == k] += (k % 40 * .5, k // 40 * .5)
    at = info.get("at", (0, 0))
    r_in = max(info["r"], info.get("rx", 0)) + .002
    small = np.zeros(len(me.polygons), bool)
    for p in me.polygons:
        c, n = p.center, p.normal
        r = math.hypot(c.x - at[0], c.y - at[1])
        if (c.z < .002 and n.z < -.9) or (r < r_in and c.z < info["drink"] - .002 and c.z > info["drink"] - .014):
            small[p.index] = True
    for k in range(isl.max() + 1):
        m = isl == k
        if small[m].mean() > .6:
            q = uv[m]
            mid = q.reshape(-1, 2).mean(0)
            uv[m] = mid + (q - mid) * .3
    uv[..., 0] *= CELL_H / CELL_W
    me.uv_layers[0].data.foreach_set("uv", uv.ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=False, scale=True, margin_method="FRACTION", margin=.004, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers[0].data.foreach_get("uv", uv2 := np.zeros(len(me.loops) * 2, np.float32))
    return uv2.reshape(-1, 2), isl


def raster(me, uv, w, h):
    """For every pixel of the cell: the spot on the light mesh, and its facing and along-way there."""
    me.calc_tangents(uvmap="UVMap")
    n = len(me.loops)
    get = lambda a, k: (me.loops.foreach_get(a, b := np.zeros(n * k, np.float32)), b.reshape(n, k))[1]
    N, T, sg = get("normal", 3), get("tangent", 3), get("bitangent_sign", 1)[:, 0]
    vi = np.zeros(n, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    V = np.concatenate([co.reshape(-1, 3)[vi], N, T, sg[:, None]], 1)
    px = uv * (w, h)
    out = np.zeros((h, w, 10), np.float32)
    hit = np.full((h, w), 9., np.float32)
    for f in range(0, n, 3):
        a, b, c = px[f], px[f + 1], px[f + 2]
        lo = np.maximum(np.floor(np.min([a, b, c], 0)).astype(int) - 1, 0)
        hi = np.minimum(np.ceil(np.max([a, b, c], 0)).astype(int) + 1, (w, h))
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if (hi <= lo).any() or abs(det) < 1e-7:
            continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        v = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / det
        q = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / det
        u = 1 - v - q
        off = np.maximum(0, -np.minimum(np.minimum(u, v), q))  # a little past the edge counts, if nothing nearer
        size = math.sqrt(abs(det))
        s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        m = (off * size < 1.2) & (off * size < hit[s])
        if m.any():
            out[s][m] = np.stack([u, v, q], -1)[m].astype(np.float32) @ V[f:f + 3]
            hit[s] = np.where(m, off * size, hit[s])
    me.free_tangents()
    return out, hit < 8


def spread(a, got, turns=10):
    """Runs the colours out past the pieces' edges."""
    a, got = a.copy(), got.copy()
    for _ in range(turns):
        acc, n = np.zeros_like(a), np.zeros(got.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            g = np.roll(got, (dy, dx), (0, 1)).astype(np.float32)
            acc += np.roll(a, (dy, dx), (0, 1)) * g[..., None]
            n += g
        m = ~got & (n > 0)
        a[m] = acc[m] / n[m][:, None]
        got |= m
    a[~got] = a[got].mean(0)
    return a


def glaze(c, p, n, hol, g, clay):
    """What the kiln did: colour pooled dark in the cuts, worn thin to the clay on the edges, a few specks."""
    base, rough = c[:, :3].copy(), c[:, 3].copy()
    h1, h2, h3 = hol
    L = base.mean(1, keepdims=True)
    pool, edge = rgb(g["pool"]), rgb(g["edge"])
    keep = g.get("keep", 0)
    deep = np.clip(h1 * 1.5 + h2 * 1.4, 0, 1.0)
    dark = base * (.30 if not keep else .42) + pool * (.70 if not keep else .28)
    base += (dark - base) * smooth01(deep * 1.25)[:, None]
    # glaze thickness wanders a little, and runs down
    run = noise3(p, (.018, .018, .05), 31) * .5 + noise3(p, .008, 32) * .5
    base *= (1 + .10 * run)[:, None]
    base += (base * base / np.maximum(L, .05) - base) * (.18 * np.clip(run, 0, 1))[:, None]
    worn = np.clip((-h1 - .16) * 3.4 + (-h2 - .10) * 1.6, 0, 1) * np.clip(.75 + .6 * noise3(p, .012, 33), .2, 1.2)
    worn *= 1 - smooth01((-h3 - .5) / .2)  # leaves and feathers are thin all over: not worn
    worn = np.clip(worn, 0, 1) * g["bare"]
    to = edge if not keep else base * .55 + edge * .45
    base += (to - base) * worn[:, None]
    rough += (np.minimum(rough + .22, .6) - rough) * worn
    if g.get("grain"):
        th = np.arctan2(p[:, 0], -p[:, 1])
        q = np.stack([th * .056, th * 0, p[:, 2] * .09], 1)
        st = np.floor(((th / (2 * np.pi) * 15 + .5) % 15))
        tone = np.array([.10, -.12, .04, -.05, .13, -.09, .02, -.14, .08, 0, -.07, .11, -.03, .06, -.10])[st.astype(int) % 15]
        k = (noise3(q, .0016, 3) * .13 + noise3(q, .005, 41) * .12 + tone) * (base[:, 0] > base[:, 2] * 1.4)
        base *= (1 + k)[:, None]
    if g.get("streak"):
        th = np.arctan2(p[:, 0], -p[:, 1])
        q = np.stack([th * .05, th * 0, p[:, 2] * .06], 1)
        green = base[:, 1] > base[:, 2] * 1.4
        base *= (1 + (noise3(q, .0022, 6) * .10 + noise3(q, .008, 42) * .14) * green)[:, None]
        for z in (.042, .128):
            near = np.exp(-((p[:, 2] - z + .004) / .006) ** 2) * .45 * green * (np.hypot(p[:, 0], p[:, 1]) > .046)
            base += (rgb("5f5a22") - base) * near[:, None]
    if g["speck"]:
        s = np.maximum(noise3(p, .0016, 34), noise3(p, .0026, 35) * .95)
        base += (pool - base) * (smooth01((s - .74) / .12) * g["speck"] * 2.5)[:, None]
    ao = 1 - .62 * smooth01(np.clip(h3 * 1.35, 0, 1)) - .20 * np.clip(h2, 0, 1)
    base *= np.clip(ao, .2, 1)[:, None]
    return np.clip(base, .012, 1), np.clip(rough, .1, .95)


def make(name, pics):
    t0 = time.time()
    clear()
    clay, g, info = getattr(M, name)(CELL)
    print(name, "clay", clay.D.shape, round(time.time() - t0, 1), "s")
    clay.soften(.9)
    P, F = clay.mesh()
    print("   skin", len(F), "quads", round(time.time() - t0, 1), "s")
    o = lighten(P, F, TRIS.get(name, 3500), name)
    uv, isl = lay_out(o, info)
    me = o.data
    pos, got = raster(me, uv, CELL_W, CELL_H)
    print("   pieces", isl.max() + 1, "sheet used", round(100 * got.mean()), "%")
    q = pos[got]
    low = q[:, 3:6] / (np.linalg.norm(q[:, 3:6], axis=1, keepdims=True) + 1e-9)
    p = clay.face_on(q[:, :3], low)
    want = clay.slope(p)
    want /= np.linalg.norm(want, axis=1, keepdims=True) + 1e-9
    turned = (want * low).sum(1) < .15  # settled onto the wrong side of something thin
    want[turned] = low[turned]
    hol = [clay.at(v, p) for v in clay.hollows((.0011, .0028, .0085))]
    # colour a little inside the skin, where it is not mixed with the air
    col = clay.at(clay.C, p - want * CELL * .6)
    rgbs, rough = glaze(col, p, want, hol, g, clay)
    T = q[:, 6:9] - low * (low * q[:, 6:9]).sum(1, keepdims=True)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    B = np.cross(low, T) * np.sign(q[:, 9:10])
    tn = np.stack([(want * T).sum(1), (want * B).sum(1), np.maximum((want * low).sum(1), .25)], 1)
    tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    C = np.zeros((CELL_H, CELL_W, 4), np.float32)
    C[got] = np.concatenate([rgbs, rough[:, None]], 1)
    NM = np.zeros((CELL_H, CELL_W, 3), np.float32)
    NM[got] = tn
    C, NM = spread(C, got), spread(NM, got)
    # the lighter one for the bar: its corners read the same picture, each face from one piece of it
    vi = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    V = np.array([v.co for v in me.vertices], np.float32)
    for more in (0, 22, -18, 46, -40, 70):  # some counts come out with a pinched edge: try the next
        lo = lighten(V, vi.reshape(-1, 3), LO_OF.get(name, LO) + more, name + "_lo")
        if whole(lo.data):
            break
    lo_uv = borrow_uv(me, uv, isl, lo.data)
    out = {}
    for tag, m, u in (("hi", me, uv), ("lo", lo.data, lo_uv)):
        i = np.zeros(len(m.loops), np.int32)
        m.loops.foreach_get("vertex_index", i)
        out["F_" + tag] = i.reshape(-1, 3)
        out["V_" + tag] = np.array([v.co for v in m.vertices], np.float32)
        out["U_" + tag] = u
    np.savez_compressed(os.path.join(CACHE, name + ".npz"), C=C, N=NM, info=json.dumps(info), **out)
    print("   done", round(time.time() - t0, 1), "s")
    if pics:
        shoot(name, pics)


def borrow_uv(me, uv, isl, lo):
    co = [v.co.copy() for v in me.vertices]
    tri = [tuple(p.vertices) for p in me.polygons]
    tree = BVHTree.FromPolygons(co, tri)
    by = [np.flatnonzero(isl == k) for k in range(isl.max() + 1)]
    trees = [BVHTree.FromPolygons(co, [tri[f] for f in fs]) for fs in by]
    nor = [p.normal.copy() for p in me.polygons]
    out = np.zeros((len(lo.loops), 2), np.float32)
    for p in lo.polygons:
        # the piece most of the face lies on, among those that face its way
        votes = {}
        cs = [lo.vertices[i].co for i in p.vertices]
        for w in ((.34, .33, .33), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6)):
            at = cs[0] * w[0] + cs[1] * w[1] + cs[2] * w[2]
            for loc, n, f, d in tree.find_nearest_range(at, .004) or []:
                if nor[f].dot(p.normal) > .3:
                    votes[isl[f]] = votes.get(isl[f], 0) + 1 / (d + 3e-4)
            loc, n, f, d = tree.find_nearest(at)
            votes[isl[f]] = votes.get(isl[f], 0) + 1
        k = max(votes, key=votes.get)
        for l, c in zip(p.loop_indices, cs):
            loc, n, f, d = trees[k].find_nearest(c)
            f = by[k][f]
            a, b, e = (np.array(co[i]) for i in tri[f])
            v0, v1, v2 = b - a, e - a, np.array(loc) - a
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
            q = d00 * d11 - d01 * d01 or 1e-12
            y, z = (d11 * d20 - d01 * d21) / q, (d00 * d21 - d01 * d20) / q
            out[l] = uv[f * 3] * (1 - y - z) + uv[f * 3 + 1] * y + uv[f * 3 + 2] * z
    return out


def resized(a, n):
    """A square picture at n pixels, each the average of what it covers."""
    for ax in (0, 1):
        a = np.moveaxis(a, ax, 0)
        N = a.shape[0]
        c = np.concatenate([a[:1] * 0, np.cumsum(a, 0, dtype=np.float64)])
        e = np.arange(n + 1) * N / n
        i = np.minimum(e.astype(int), N - 1)
        v = c[i] + (c[i + 1] - c[i]) * (e - i).reshape((-1,) + (1,) * (a.ndim - 1))
        a = np.moveaxis((np.diff(v, axis=0) * n / N).astype(np.float32), 0, ax)
    return a


def picture(name, a, path=None, data=False):
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=a.shape[2] == 4)
    if data:
        im.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), np.float32)
    px[..., :a.shape[2]] = np.clip(a, 0, 1)
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(px.ravel())
    if path:
        im.filepath_raw = path
        im.file_format = "PNG"
        im.save()
    else:
        im.pack()
    return im


def material(colour, relief, drink=False):
    mat = bpy.data.materials.new("tiki_mugs")
    mat.use_nodes = True
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = colour
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Roughness"])
    r = nt.nodes.new("ShaderNodeTexImage")
    r.image = relief
    m = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(r.outputs["Color"], m.inputs["Color"])
    nt.links.new(m.outputs["Normal"], b.inputs["Normal"])
    return mat


def build(name, d, tag, mat, cell=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(d["V_" + tag].tolist(), [], d["F_" + tag].tolist())
    uv = d["U_" + tag].copy()
    if cell:
        uv = (uv * (CELL_W, CELL_H) + cell) / SHEET
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def shoot(name, out):
    """Front, left, back, right, above and a close look, lit as a kiln's shelf is."""
    clear()
    os.makedirs(out, exist_ok=True)
    d = np.load(os.path.join(CACHE, name + ".npz"))
    info = json.loads(str(d["info"]))
    mat = material(picture("c", d["C"]), picture("n", d["N"] * .5 + .5, data=True))
    o = build(name, d, "hi", mat)
    lo = build(name + "_lo", d, "lo", mat)
    lo.hide_render = True
    at = info.get("at", (0, 0))
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1, depth=.0005, location=(at[0], at[1], info["drink"]))
    q = bpy.context.object
    q.scale = (info.get("rx", info["r"]), info.get("ry", info["r"]), 1)
    lm = bpy.data.materials.new("l")
    lm.use_nodes = True
    next(n for n in lm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.7, .25, .04, 1)
    q.data.materials.append(lm)
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.28, .24, .22, 1)
    for loc, e, s, c in (((-.5, -.6, .7), 14, .3, (1, .85, .7)), ((.7, -.3, .3), 5, .4, (.8, .9, 1)), ((.1, .7, .6), 8, .3, (1, .8, .6))):
        l = bpy.data.lights.new("a", "AREA")
        l.energy, l.size, l.color = e, s, c
        a = bpy.data.objects.new("a", l)
        a.location = loc
        a.rotation_euler = (Vector((0, 0, .1)) - a.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(a)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 70
    sc.collection.objects.link(cam)
    sc.camera = cam
    V = d["V_hi"]
    mid = Vector((V.max(0) + V.min(0)) / 2)
    reach = float(np.linalg.norm(V.max(0) - V.min(0))) * 1.95
    N = 460
    sc.render.resolution_x = sc.render.resolution_y = N
    shots = []
    for i, (v, k) in enumerate((((0, -1, .22), 1), ((-1, -.25, .22), 1), ((0, 1, .22), 1), ((1, -.45, .3), 1), ((0, -.35, 1), 1), ((.45, -1, .35), .62), ((0, -1, .22), 1))):
        o.hide_render, lo.hide_render = i == 6, i != 6
        v = Vector(v).normalized()
        cam.location = mid + v * reach * k
        cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, "_%s.png" % name)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath, check_existing=False)
        im.pixels.foreach_get(a := np.zeros(N * N * 4, np.float32))
        shots.append(a.reshape(N, N, 4))
    row = np.concatenate([np.concatenate(shots[4:] + [shots[0] * 0 + 1], 1), np.concatenate(shots[:4], 1)], 0)
    picture("row", row, os.path.join(out, name + ".png"))
    print("PICTURE", os.path.join(out, name + ".png"))


def join():
    clear()
    colour = np.zeros((SHEET, SHEET, 4), np.float32)
    colour[...] = .3
    relief = np.zeros((SHEET, SHEET, 3), np.float32)
    relief[..., 2] = 1
    data, infos = [], {}
    for i, fn in enumerate(M.ALL):
        d = np.load(os.path.join(CACHE, fn.__name__ + ".npz"))
        x, y = (i % 2) * CELL_W, (i // 2) * CELL_H
        colour[y:y + CELL_H, x:x + CELL_W] = d["C"]
        relief[y:y + CELL_H, x:x + CELL_W] = d["N"]
        data.append((fn.__name__, d, (x, y)))
        infos[fn.__name__] = json.loads(str(d["info"]))
        infos[fn.__name__]["outline"] = outline(d["V_hi"], d["F_hi"], d["U_hi"], d["C"], .19, .68, 60)
        if fn.__name__ == "barrel_mug":  # its hoops, drawn plainly
            H, k = .1745, 1 / .19
            R = lambda z: (.0505 + .0085 * math.sin(math.pi * z / .174) ** .8 + .001) * k
            infos[fn.__name__]["outline"]["cuts"] = [[[round(.5 + s * R(z), 3), round(.5 + (H / 2 - z) * k, 3)] for s, z in ((-1, a), (1, a), (1, b), (-1, b))]
                                                     for a, b in ((.010, .022), (.042, .054), (.120, .132), (.152, .164))] + [
                [[round(.5 + x + w, 3), round(.5 + (H / 2 - z) * k, 3)] for w, z in ((-.009, .058), (.009, .058), (.009, .116), (-.009, .116))] for x in (-.16, 0, .16)]
    r = resized(relief, 704)
    r /= np.linalg.norm(r, axis=-1, keepdims=True)
    mat = material(picture("tiki_mugs", resized(colour, 1408), os.path.join(ROOT, "textures", "tiki_mugs.png")),
                   picture("tiki_mugs_normal", r * .5 + .5, os.path.join(ROOT, "textures", "tiki_mugs_normal.png"), True))
    made = []
    for name, d, cell in data:
        made += [build(name, d, "hi", mat, cell), build(name + "_lo", d, "lo", mat, cell)]
    for o in made:
        print("MUG", o.name, len(o.data.polygons), "triangles", [round(v, 3) for v in o.dimensions])
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", "tiki_mugs.glb"), export_format="GLB", use_selection=True, export_yup=True,
                              export_tangents=True, export_image_format="NONE")
    for i, o in enumerate(made):
        o.location = ((i // 2 - 4.5) * .26, (i % 2) * .4, 0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "tiki_mugs.blend"), relative_remap=True)
    json.dump(infos, open(os.path.join(HERE, "mug_places.json"), "w"))


if argv[0] == "make":
    make(argv[1], argv[2] if len(argv) > 2 else None)
elif argv[0] == "shoot":
    shoot(argv[1], argv[2])
else:
    join()
