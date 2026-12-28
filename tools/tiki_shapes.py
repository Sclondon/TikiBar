# Shape helpers shared by build_bar.py and build_glasses.py. Every part is a mesh made with bmesh, with UVs laid as
# its texture should run (round a pole and along it for bamboo and lathed things; flat per face elsewhere), and a
# named material. Textured materials read a picture from textures/ (all colour lives there); a few are plain colours
# (glass, liquid, glowing lanterns, bone teeth).
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(os.path.dirname(HERE), "textures")

# name: (picture or None, plain sRGB colour, roughness, alpha, glow strength)
MATS = {
    "bamboo": ("bamboo", None, 0.55, 1, 0),
    "thatch": ("thatch", None, 0.95, 1, 0),
    "planks": ("planks", None, 0.8, 1, 0),
    "weave": ("weave", None, 0.9, 1, 0),
    "carved": ("carved", None, 0.75, 1, 0),
    "koa": ("koa", None, 0.35, 1, 0),
    "glaze": ("glaze", None, 0.25, 1, 0),
    "coconut": ("coconut", None, 0.9, 1, 0),
    "rope": ("rope", None, 0.95, 1, 0),
    "tapa": ("tapa", None, 0.9, 1, 0),
    "bottles": ("bottles", None, 0.12, 1, 0),
    "steel": (None, (0.62, 0.64, 0.64), 0.35, 1, 0),
    "glassware": (None, (0.75, 0.86, 0.86), 0.1, 1, 0),
    "fabric": ("fabric", None, 0.9, 1, 0),
    "glow_panel": ("glow", None, 1.0, 1, 0),
    "leaves": ("leaves", None, 0.85, 1, 0),
    "wicker": ("wicker", None, 0.85, 1, 0),
    "bits": ("bits", None, 0.4, 1, 0),
    "bits_glow": ("bits", None, 0.4, 1, 0),
    "pool": ("pool", None, 1.0, 1, 0),
    "leaf_block": (None, (0.25, 0.45, 0.16), 0.8, 1, 0),
    "brass": ("brass", None, 0.35, 1, 0),
    "view": ("view_dusk_sea", None, 1.0, 1, 0),
    "neon": (None, (1.0, 0.45, 0.2), 0.4, 1, 0.9),
    "holo": (None, (0.4, 0.95, 0.95), 0.4, 0.2, 0.5),
    "bone": (None, (0.93, 0.87, 0.74), 0.6, 1, 0),
    "shadow": (None, (0.08, 0.05, 0.03), 1.0, 1, 0),
    "glass": (None, (0.85, 0.95, 0.92), 0.05, 0.28, 0),
    "liquid": (None, (0.95, 0.55, 0.2), 0.15, 1, 0),
    "flesh": (None, (0.96, 0.93, 0.85), 0.7, 1, 0),
    "lamp_glow": (None, (1.0, 0.66, 0.3), 0.3, 1, 0.9),
}


def srgb_to_lin(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    pic, plain, rough, alpha, glow = MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    if pic:
        img = bpy.data.images.load(os.path.join(TEX, pic + ".png"), check_existing=True)
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    else:
        lin = srgb_to_lin(plain)
        b.inputs["Base Color"].default_value = (*lin, 1.0)
        m.diffuse_color = (*lin, 1.0)
    if glow:
        b.inputs["Emission Color"].default_value = (*srgb_to_lin(plain), 1.0)
        b.inputs["Emission Strength"].default_value = glow
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND"
    return m


def _new_obj(name, bm, material, smooth, parent=None, check_closed=True):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat(material))
    if parent is not None:
        o.parent = parent
    return o


def _uv(bm):
    return bm.loops.layers.uv.verify()


def planar_uv(bm, tile, off=(0, 0, 0)):
    """Each face takes its picture flat from the axis it faces most, `tile` metres to a repeat."""
    uv = _uv(bm)
    o = Vector(off)
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co + o
            if ax == 0:
                u, v = p.y * (1 if n.x > 0 else -1), p.z
            elif ax == 1:
                u, v = p.x * (-1 if n.y > 0 else 1), p.z
            else:
                u, v = p.x, p.y
            l[uv].uv = (u / tile, v / tile)


def box(name, lo, hi, material, tile=1.0, parent=None, bevel=0.0, matrix=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    lo, hi = Vector(lo), Vector(hi)
    for v in bm.verts:
        v.co = Vector((lo.x + (v.co.x + 0.5) * (hi.x - lo.x), lo.y + (v.co.y + 0.5) * (hi.y - lo.y),
                       lo.z + (v.co.z + 0.5) * (hi.z - lo.z)))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", profile=0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    planar_uv(bm, tile)
    return _new_obj(name, bm, material, smooth=False, parent=parent)


def lathe(name, profile, material, segs=32, matrix=None, v_scale=1.0, mod=None, parent=None, smooth=True,
          u_repeat=1.0):
    """profile: (radius, z) from bottom to top; a radius of 0 closes that end on the axis. The skin faces outward
    when the profile runs bottom -> top on the outside (and back down the inside for a hollow wall).
    UV: u round the axis (u_repeat times), v = distance along the profile * v_scale."""
    bm = bmesh.new()
    uvl = _uv(bm)
    rings, vs = [], [0.0]
    for k in range(1, len(profile)):
        (r0, z0), (r1, z1) = profile[k - 1], profile[k]
        vs.append(vs[-1] + math.hypot(r1 - r0, z1 - z0))
    for (r, z) in profile:
        ring = []
        for i in range(segs):
            a = math.tau * i / segs
            rr, zz = (r, z) if mod is None else mod(a, r, z)
            ring.append(bm.verts.new((rr * math.sin(a), -rr * math.cos(a), zz)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        if profile[k][0] <= 1e-7 and profile[k + 1][0] <= 1e-7:
            continue
        for i in range(segs):
            j = (i + 1) % segs
            u0, u1 = i / segs * u_repeat, (i + 1) / segs * u_repeat
            v0, v1 = vs[k] * v_scale, vs[k + 1] * v_scale
            if profile[k][0] <= 1e-7:
                f = bm.faces.new((a[i], b[i], b[j]))
                uvs = [(0.5 * (u0 + u1), v0), (u0, v1), (u1, v1)]
            elif profile[k + 1][0] <= 1e-7:
                f = bm.faces.new((a[i], b[i], a[j]))
                uvs = [(u0, v0), (0.5 * (u0 + u1), v1), (u1, v0)]
            else:
                f = bm.faces.new((a[i], b[i], b[j], a[j]))
                uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
            # faces were made a -> b going up and i -> j going round: wound so the normal points out
            f.normal_update()
            for l, t in zip(f.loops, uvs):
                l[uvl].uv = t
    # turn the whole skin outward if it came out inward (checked by volume)
    for f in bm.faces:
        f.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces, flip_multires=False)
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    return _new_obj(name, bm, material, smooth=smooth, parent=parent)


def bamboo(name, a, b, radius, material="bamboo", node=0.35, segs=14, parent=None, phase=0.0):
    """A bamboo pole from a to b with a slight bulge at every node (one node ring of the picture per `node` m)."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    prof = [(0.0, 0.0), (radius * 0.85, 0.0)]
    z = 0.0
    n0 = (phase % 1.0) * node
    marks = []
    t = n0
    while t < L:
        marks.append(t)
        t += node
    zs = sorted(set([0.004] + [m for m in marks if 0.02 < m < L - 0.02] + [L - 0.004]))
    for m in zs:
        if 0.02 < m < L - 0.02:
            prof += [(radius, m - 0.03), (radius * 1.09, m - 0.004), (radius * 1.09, m + 0.004), (radius, m + 0.03)]
        else:
            prof.append((radius, m))
    prof += [(radius * 0.85, L), (0.0, L)]
    prof = [p for i, p in enumerate(prof) if i == 0 or p[1] >= prof[i - 1][1] - 1e-9]
    d = (b - a).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    mtx = Matrix.Translation(a) @ rot
    # v along the pole: rings of the picture sit at v = whole numbers = the node marks
    o = lathe(name, prof, material, segs=segs, matrix=mtx, parent=parent)
    uvl = o.data.uv_layers.active.data
    me = o.data
    inv = mtx.inverted()
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            local = inv @ v
            uvl[li].uv = (uvl[li].uv[0], (local.z - n0) / node)
    return o


def ellipsoid(name, centre, radii, material, rot=None, segs=20, rings=10, parent=None, tile=0.3):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    for v in bm.verts:
        c = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2]))
        if rot is not None:
            c = rot @ c
        v.co = c + Vector(centre)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    planar_uv(bm, tile)
    return _new_obj(name, bm, material, smooth=True, parent=parent)


def torus(name, R, r, material, matrix, segs_R=28, segs_r=10, parent=None, u_repeat=4.0):
    bm = bmesh.new()
    uvl = _uv(bm)
    rings = []
    for i in range(segs_R):
        a = math.tau * i / segs_R
        ring = []
        for k in range(segs_r):
            c = math.tau * k / segs_r
            d = R + r * math.cos(c)
            ring.append(bm.verts.new(matrix @ Vector((d * math.cos(a), d * math.sin(a), r * math.sin(c)))))
        rings.append(ring)
    for i in range(segs_R):
        a, b = rings[i], rings[(i + 1) % segs_R]
        for k in range(segs_r):
            l = (k + 1) % segs_r
            f = bm.faces.new((a[k], b[k], b[l], a[l]))
            uvs = [(i / segs_R * u_repeat, k / segs_r), ((i + 1) / segs_R * u_repeat, k / segs_r),
                   ((i + 1) / segs_R * u_repeat, (k + 1) / segs_r), (i / segs_R * u_repeat, (k + 1) / segs_r)]
            for lp, t in zip(f.loops, uvs):
                lp[uvl].uv = t
    for f in bm.faces:
        f.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return _new_obj(name, bm, material, smooth=True, parent=parent)


def prism(name, poly, y0, y1, material, tile=0.5, parent=None, matrix=None):
    """A flat shape in x/z (poly of (x, z), any winding) given thickness from y0 to y1."""
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for (x, z) in poly]
    back = [bm.verts.new((x, y1, z)) for (x, z) in poly]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[j], front[i], back[i], back[j]))  # against the front cap's own edge order
    for f in bm.faces:
        f.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    for f in bm.faces:
        f.normal_update()
    planar_uv(bm, tile)
    return _new_obj(name, bm, material, smooth=False, parent=parent)


def empty(name, at, parent=None):
    e = bpy.data.objects.new(name, None)
    e.location = at
    bpy.context.scene.collection.objects.link(e)
    if parent is not None:
        e.parent = parent
    return e


def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def join_by_material(keep=()):
    """One mesh per material (fewer draws in the game). Objects whose names start with a prefix in `keep`, and
    objects with a parent, stay as they are."""
    groups = {}
    for o in list(bpy.data.objects):
        if o.type != "MESH" or o.parent is not None or any(o.name.startswith(k) for k in keep):
            continue
        groups.setdefault(o.data.materials[0].name, []).append(o)
    for name, objs in groups.items():
        if len(objs) < 2:
            objs[0].name = "m_" + name
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        objs[0].name = "m_" + name


def lighten(shares):
    """Thins parts out for the game: shares = {start of a part's name: the share of its triangles to keep}."""
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            continue
        k = max((n for n in shares if o.name.startswith(n)), key=len, default=None)
        if k is None:
            continue
        o.data = o.data.copy()
        bpy.context.view_layer.objects.active = o
        m = o.modifiers.new("light", "DECIMATE")
        m.ratio = shares[k]
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="light")


def export(blend_path, glb_path, join=True, keep=(), images=True, light=None):
    """Saves the .blend with every part separate (to edit), then joins parts by material for the .glb.
    images=False leaves the pictures out: the game gives each material its look by name (scripts/looks.gd), so models
    share one copy of every picture."""
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    if light:  # (the .blend keeps the full parts)
        lighten(light)
    if join:
        join_by_material(keep)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", export_apply=True, export_yup=True,
                              export_image_format="AUTO" if images else "NONE")
    print("EXPORTED", glb_path)
