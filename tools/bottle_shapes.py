# The shape of every bottle (rows of bottle_kinds.py), at two levels: a fine one with real glass walls, liquid, stopper and
# label, only ever rendered (bake_bottles.py paints the game's picture from it, render_ingredients.py the card's
# pictures), and a light closed skin for the game, laid on that picture. Label faces -Y, foot at the origin.
import bpy, bmesh, math
from mathutils import Matrix, Vector
import tiki_shapes as S

TAU = math.tau
DETAIL = 1.0         # of the fine bottles: render_ingredients.py uses less, its pictures are small and its .blend is kept


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def shoulder(shape, t):
    """Share of the way from the neck's width (0) to the body's (1), t from the shoulder's foot (0) to its top (1)."""
    if shape == "round":
        return (1 - smooth(t)) * 0.45 + 0.55 * math.sqrt(max(0.0, 1 - t ** 2.2))
    if shape == "square":
        return (1 - t ** 3.4) ** 0.62 if t < 1 else 0.0
    if shape == "bell":
        return (1 - t) ** 1.9 * 0.55 + 0.45 * (1 - smooth(t))
    return 1 - smooth(t ** 0.92)                                    # slope


def heights(kd):
    h = kd["h"]
    style, cr, ch, _c = kd["cap"]
    return kd["body"] * h, kd["neck"] * h, h - ch


def radius(kd, z):
    """The glass's outside at height z, before the cross-section's shape."""
    r, nr = kd["r"], kd["nr"]
    z_sh, z_nk, z_top = heights(kd)
    foot = 0.0055
    if z < foot:
        rr = r * (0.90 + 0.10 * math.sqrt(max(0, 1 - (1 - z / foot) ** 2)))
    elif z < z_sh:
        rr = r
    elif z < z_nk:
        rr = nr + (r - nr) * shoulder(kd["shape"], (z - z_sh) / (z_nk - z_sh))
    else:
        rr = nr
        lip = 0.011
        if z > z_top - lip:                                         # the moulded lip under the stopper
            rr += 0.0026 * smooth((z - z_top + lip) / 0.0022)
    if kd["waist"] and z < z_nk:
        at, amount = kd["waist"]
        rr *= 1 + amount * math.exp(-((z / kd["h"] - at) / 0.10) ** 2)
    for at, proud in kd["rings"]:
        rr += proud * math.exp(-((z - at * kd["h"]) / 0.0022) ** 2)
    return rr


def across(kd, a, rr, z, fine=True):
    """Turns a round radius into the bottle's own cross-section at angle a (0 = the front)."""
    z_sh, z_nk, _t = heights(kd)
    body = 1.0 - smooth((z - z_sh) / (z_nk - z_sh))                 # square, faceted or flat only below the neck
    ca, sa = abs(math.cos(a)), abs(math.sin(a))
    if kd["sq"] > 0:
        p = 2 + 7 * kd["sq"] * body
        rr *= (1 - kd["sq"] * body * 0.06) / max((ca ** p + sa ** p) ** (1 / p), 1e-6)
    if kd["poly"]:
        n = kd["poly"]
        q = (a + math.pi / n) % (TAU / n) - math.pi / n              # a flat side to the front
        flat = math.cos(math.pi / n) / math.cos(q) * 1.03
        rr *= 1 + (min(flat, 1.0) - 1) * body
    if kd["flat"] < 1:
        f = 1 + (kd["flat"] - 1) * body
        rr *= math.hypot(sa, ca * f)
    if fine and kd["flute"]:
        n, deep, z0, z1 = kd["flute"]
        k = z / kd["h"]
        rr -= deep * abs(math.sin(a * n / 2)) ** 0.7 * smooth((k - z0) / 0.02) * smooth((z1 - k) / 0.03)
    return rr


def cap_profile(kd, fine=False):
    """The stopper's outside, (radius, height) from the lip up. The first point is at the bottle's top."""
    style, cr, ch, _c = kd["cap"]
    _a, _b, z = heights(kd)
    h, nr = kd["h"], kd["nr"]
    if style == "cork":        # a turned wooden head on a cork
        k = z + ch * 0.30
        return [(nr * 0.93, z - 0.0005), (nr * 0.93, k), (cr * 0.96, k + 0.0003), (cr, k + 0.0016), (cr, h - 0.002), (cr * 0.93, h - 0.0004), (cr * 0.86, h)]
    if style == "ball":        # a glass stopper
        k = z + ch * 0.22
        b = (h - k) / 2
        return [(nr * 1.0, z - 0.0005), (nr * 1.0, z + 0.002), (nr * 0.62, k)] + \
            [(max(cr * math.sin(math.pi * t), nr * 0.62 if t < 0.5 else 0.0008), k + b * (1 - math.cos(math.pi * t))) for t in ([0.14 + 0.83 * i / 26 for i in range(27)] if fine else (0.2, 0.32, 0.44, 0.56, 0.7, 0.84, 0.95))]
    if style == "wax":
        return [(nr + 0.0033, z - 0.013), (nr + 0.0040, z - 0.010), (nr + 0.0036, z), (cr, z + ch * 0.35), (cr, h - 0.004), (cr * 0.92, h - 0.001), (cr * 0.7, h)]
    if style == "foil":
        return [(nr + 0.0008, z - 0.016), (nr + 0.0010, z - 0.0155), (nr + 0.0034, z - 0.009), (nr + 0.0036, z), (cr, z + 0.004), (cr, h - 0.002), (cr * 0.9, h)]
    if style == "fizz":        # foil gathered over a wired cork
        return [(nr + 0.0010, z - 0.004), (nr + 0.0012, z), (nr + 0.0042, z + ch * 0.42), (nr + 0.0020, z + ch * 0.50), (cr * 0.92, z + ch * 0.62), (cr, z + ch * 0.80), (cr * 0.88, h - 0.004), (cr * 0.5, h)]
    if style == "crown":
        return [(cr, z - 0.0018), (cr, z), (cr * 0.92, h - 0.0012), (cr * 0.80, h)]
    if style == "dasher":
        return [(cr * 0.92, z - 0.0005), (cr, z + 0.001), (cr, z + ch * 0.62), (cr * 0.8, z + ch * 0.68), (cr * 0.55, h - 0.001), (cr * 0.42, h)]
    if style == "spout":       # a pourer
        return [(cr, z - 0.0005), (cr, z + ch * 0.22), (cr * 0.72, z + ch * 0.30), (cr * 0.50, z + ch * 0.42), (cr * 0.36, h - 0.001), (cr * 0.30, h)]
    return [(cr, z - 0.004), (cr, h - 0.0015), (cr * 0.94, h)]        # screw


def skin_radius(kd, a, z):
    """How far out the bottle's outermost surface is at angle a and height z: glass, wicker or stopper."""
    _s, _n, z_top = heights(kd)
    prof = cap_profile(kd)
    rr = across(kd, a, radius(kd, min(z, z_top)), z) if z <= z_top else 0.0
    if z >= prof[0][1]:
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            if z0 <= z <= z1:
                return max(rr, r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-9))
        return max(rr, prof[-1][0])
    if kd["wicker"] and kd["wicker"][0] * kd["h"] <= z <= kd["wicker"][1] * kd["h"]:
        rr += 0.0032
    return rr


# ---------------------------------------------------------------- the light one

def light_heights(kd):
    """The few heights the game's bottle has corners at."""
    z_sh, z_nk, z_top = heights(kd)
    h = kd["h"]
    zs = [0.0, 0.0040]
    if kd["wicker"]:
        a, b = kd["wicker"][0] * h, kd["wicker"][1] * h
        zs += [a, a + 0.001, b, b + 0.001]
    if kd["waist"]:
        at, _q = kd["waist"]
        zs += [z for z in (h * (at - 0.14), h * (at - 0.07), h * at, h * (at + 0.07), h * (at + 0.14)) if 0.012 < z < z_sh - 0.005]
    zs.append(z_sh)
    steps = {"round": (0.28, 0.56, 0.80), "square": (0.50, 0.78, 0.93), "bell": (0.16, 0.38, 0.68), "slope": (0.24, 0.50, 0.77)}[kd["shape"]]
    zs += [z_sh + (z_nk - z_sh) * t for t in steps] + [z_nk]
    for at, proud in kd["rings"]:
        if proud > 0.0018:
            zs += [at * h - 0.003, at * h, at * h + 0.003]
    prof = cap_profile(kd)
    below = prof[0][1] - 0.0004
    if below > z_top - 0.012:
        zs += [z_top - 0.0112, z_top - 0.0085]
    zs = [z for z in sorted(set(zs)) if z < below - 0.0004] + [below]
    return zs, prof


def light(kd, name, segs=16, uv=None, mat="bottles"):
    """uv(share round -0.5..0.5 with 0 the front, height 0..1) -> a place in the picture."""
    if kd["poly"]:
        n = kd["poly"]
        angs = sorted({round((TAU * i / n + s * (math.pi / n - 0.10)) % TAU, 5) for i in range(n) for s in (-1, 1)})
    elif kd["sq"] > 0.5:
        angs = sorted({round((math.pi / 2 * i + s) % TAU, 5) for i in range(4) for s in (-0.70, -0.42, 0.42, 0.70)})
    else:
        angs = [TAU * i / segs for i in range(segs)]
    angs = sorted((a if a <= math.pi + 1e-4 else a - TAU) for a in angs)
    n = len(angs)
    zs, prof = light_heights(kd)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    rows = []
    for z in zs:
        rows.append(([skin_radius(kd, a, z) for a in angs], z))
    for r, z in prof:
        rows.append(([r] * n, z))
    vs = [[bm.verts.new((r * math.sin(a), -r * math.cos(a), z)) for r, a in zip(rr, angs)] for rr, z in rows]
    h = kd["h"]

    def at(j):                                                       # share round, running on past the back
        return angs[j % n] / TAU + (1 if j >= n else 0)
    for i in range(len(vs) - 1):
        for j in range(n):
            q = (j + 1) % n
            f = bm.faces.new((vs[i][j], vs[i][q], vs[i + 1][q], vs[i + 1][j]))
            u0, u1 = at(j), at(j + 1)
            for l, (u, z) in zip(f.loops, ((u0, rows[i][1]), (u1, rows[i][1]), (u1, rows[i + 1][1]), (u0, rows[i + 1][1]))):
                if u1 > 0.5:                                         # the strip over the back seam: mirrored, never cut
                    u = u if u <= 0.5 else 0.5
                l[uvl].uv = uv(u, z / h)
    for row, t, flip in ((vs[0], 0.0, True), (vs[-1], 0.999, False)):
        f = bm.faces.new(list(reversed(row)) if flip else row)
        for l in f.loops:
            l[uvl].uv = uv(0.05 * math.sin(math.atan2(l.vert.co.x, -l.vert.co.y)), t)
    for f in bm.faces:
        f.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    o = S._new_obj(name, bm, mat, smooth=True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
    return o


# ---------------------------------------------------------------- the fine one

def _surface(rows, close_ends=(False, False)):
    """rows of rings of points -> a mesh; each end closed with a point fan if asked."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in ring] for ring in rows]
    n = len(rows[0])
    for i in range(len(vs) - 1):
        for j in range(n):
            q = (j + 1) % n
            bm.faces.new((vs[i][j], vs[i][q], vs[i + 1][q], vs[i + 1][j]))
    for end, ring in zip(close_ends, (vs[0], vs[-1])):
        if end:
            c = bm.verts.new(sum((v.co for v in ring), Vector()) / n)
            for j in range(n):
                bm.faces.new((ring[j], ring[(j + 1) % n], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _object(name, bm, material, parent, smooth=True, angle=40):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(material)
    if smooth:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    o.parent = parent
    return o


def _ring(kd, z, n, inset=0.0, up=None):
    out = []
    for j in range(n):
        a = TAU * j / n
        r = max(across(kd, a, radius(kd, z), z) - inset, 0.0005)
        out.append((r * math.sin(a), -r * math.cos(a), z if up is None else up))
    return out


def _lin(h):
    return S.srgb_to_lin(tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)))


def _mat(name, build):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
        build(m.node_tree)
    return m


def _principled(nt, colour, rough=0.4, metal=0.0, coat=0.0, bump=None, ramp=None):
    out, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if bump or ramp:
        co = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (bump or ramp)[0]
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Detail"].default_value = 5
        nt.links.new(co.outputs["Object"], mp.inputs[0])
        nt.links.new(mp.outputs[0], ns.inputs["Vector"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Distance"].default_value = bump[1]
            nt.links.new(ns.outputs[0], bp.inputs["Height"])
            nt.links.new(bp.outputs[0], b.inputs["Normal"])
        if ramp:
            cr = nt.nodes.new("ShaderNodeValToRGB")
            cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 0.38, 0.66
            cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (*ramp[1], 1), (*ramp[2], 1)
            nt.links.new(ns.outputs[0], cr.inputs[0])
            nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return b


def glass_mat(kd):
    c = kd["glass"]

    def build(nt):
        out, g = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfGlass")
        g.inputs["IOR"].default_value = 1.48
        g.inputs["Roughness"].default_value = 0.0
        g.inputs["Color"].default_value = (*(_lin(c) if c else (0.97, 0.99, 0.98)), 1)
        # each wall is crossed about four times (two skins a wall): the colour is meant for the whole bottle
        if c:
            g.inputs["Color"].default_value = (*[x ** 0.30 for x in _lin(c)], 1)
        nt.links.new(g.outputs[0], out.inputs["Surface"])
    return _mat("glass_" + (c or "clear"), build)


def liquid_mat(kd):
    lin = [max(x, 0.0015) for x in _lin(kd["liquid"])]

    def build(nt):
        out, g = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfGlass")
        g.inputs["IOR"].default_value = 1.35
        g.inputs["Roughness"].default_value = 0.0
        if kd["milky"]:
            p = nt.nodes.new("ShaderNodeBsdfPrincipled")
            p.inputs["Base Color"].default_value = (*lin, 1)
            p.inputs["Roughness"].default_value = 0.25
            t = nt.nodes.new("ShaderNodeEmission")                      # cloudy: light scatters all through it, so it is simply bright
            t.inputs["Color"].default_value = (*lin, 1)
            t.inputs["Strength"].default_value = 0.92
            m = nt.nodes.new("ShaderNodeMixShader")
            m.inputs[0].default_value = 0.80
            nt.links.new(p.outputs[0], m.inputs[1])
            nt.links.new(t.outputs[0], m.inputs[2])
            nt.links.new(m.outputs[0], out.inputs["Surface"])
            return
        nt.links.new(g.outputs[0], out.inputs["Surface"])
        a = nt.nodes.new("ShaderNodeVolumeAbsorption")               # colour by depth: `liquid` is what 2.3 radii let through
        d = -math.log(min(lin)) / (kd["r"] * 2.3)
        a.inputs["Density"].default_value = d
        a.inputs["Color"].default_value = (*[1 - math.log(x) / math.log(min(lin)) if x < 1 else 1.0 for x in lin], 1)
        nt.links.new(a.outputs[0], out.inputs["Volume"])
    return _mat("liquid_%s" % kd["name"], build)


def cap_mat(kd, part="cap"):
    style, _r, _h, c = kd["cap"]
    lin = _lin(c)
    dark = tuple(x * 0.45 for x in lin)
    if part == "cork":
        return _mat("cork", lambda nt: _principled(nt, _lin("c39a62"), 0.9, bump=((300, 300, 300), 0.0006), ramp=((420, 420, 420), _lin("9a6f3c"), _lin("d9b47c"))))
    if style == "cork":
        return _mat("wood_" + c, lambda nt: _principled(nt, lin, 0.45, coat=0.3, ramp=((60, 60, 700), dark, tuple(min(1, x * 1.5) for x in lin))))
    if style == "wax":
        return _mat("wax_" + c, lambda nt: _principled(nt, lin, 0.28, coat=0.5, bump=((90, 90, 60), 0.0012)))
    if style in ("foil", "fizz"):
        return _mat("foil_" + c, lambda nt: _principled(nt, tuple(min(1, x * 1.25) for x in lin), 0.30, metal=0.55, bump=((260, 260, 45), 0.0007)))
    if style == "ball":
        def build(nt):
            out, g = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfGlass")
            g.inputs["IOR"].default_value = 1.5
            g.inputs["Color"].default_value = (*[x ** 0.5 for x in lin], 1)
            nt.links.new(g.outputs[0], out.inputs["Surface"])
        return _mat("ball_" + c, build)
    if style == "crown" or (style == "screw" and sum(lin) > 1.0):
        return _mat("metal_" + c, lambda nt: _principled(nt, lin, 0.30, metal=0.45))
    if style == "spout":
        return _mat("spout_" + c, lambda nt: _principled(nt, lin, 0.32, coat=0.3, metal=0.4 if c == "c9cdcc" else 0.0))
    return _mat("plastic_" + c, lambda nt: _principled(nt, lin, 0.35, coat=0.2))


def label_picture(kd):
    """The label painted once and kept beside the scripts (tools/bottle_labels), as a Blender picture with alpha."""
    import os
    from label_art import label
    from paint_kit import save
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bottle_labels")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, kd["name"] + ".png")
    if not os.path.exists(path):
        rgb, a = label(kd)
        save(path, rgb, a)
    return bpy.data.images.load(path, check_existing=True)


def fine(kd, matrix=None):
    """The rendered bottle: an empty called fine_<kind> with its parts under it. Returns it."""
    root = bpy.data.objects.new("fine_" + kd["name"], None)
    bpy.context.scene.collection.objects.link(root)
    n = int(96 * DETAIL) // 8 * 8
    up = int(110 * DETAIL)
    z_sh, z_nk, z_top = heights(kd)
    h = kd["h"]
    zs = [0, 0.0006, 0.0014, 0.0028, 0.0044] + [0.0055 + (z_top - 0.0055) * i / up for i in range(up + 1)]
    solid = kd["skin"] != "glass"
    rows = [_ring(kd, z, n) for z in zs]
    if solid:
        def build(nt):
            lin = _lin(kd["glass"])
            if kd["skin"] == "clay":
                _principled(nt, lin, 0.55, coat=0.12, bump=((40, 40, 130), 0.0009), ramp=((30, 30, 60), tuple(x * 0.7 for x in lin), tuple(min(1, x * 1.6 + 0.01) for x in lin)))
            else:
                _principled(nt, lin, 0.16, coat=0.6, bump=((30, 30, 30), 0.0004))
        _object("body", _surface(rows, (True, True)), _mat(kd["skin"] + "_" + kd["name"], build), root)
        if kd["band"]:
            for z0, z1 in ((z_sh * 1.10, z_sh * 1.13), (z_sh * 1.17, z_sh * 1.19)):
                _object("line", _surface([_ring(kd, z0 + (z1 - z0) * i / 3, n, -0.0003) for i in range(4)]), _mat("line_" + kd["band"], lambda nt: _principled(nt, _lin(kd["band"]), 0.5)), root)
            for i in range(24):
                a = TAU * i / 24
                z = z_sh * 1.15
                r = across(kd, a, radius(kd, z), z)
                bm = bmesh.new()
                bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.0016, matrix=Matrix.Translation((r * math.sin(a), -r * math.cos(a), z)))
                _object("dot", bm, bpy.data.materials["line_" + kd["band"]], root)
    else:
        wall = 0.0024
        floor = kd["foot"]
        inner = []                                                  # the bore, from the lip down to the floor's dome
        for z in reversed([floor + (z_top - floor) * i / up for i in range(up + 1)]):
            near = min(1.0, (z - floor) / 0.010)
            inner.append(_ring(kd, z, n, wall + kd["r"] * 0.22 * (1 - math.sqrt(max(0, 1 - (1 - near) ** 2)))))
        bm = _surface(rows + inner, (True, True))
        _object("glass", bm, glass_mat(kd), root)
        zl = kd["fill"] * h
        lrows = []
        for z in [floor + (zl - floor) * i / up for i in range(up + 1)]:
            near = min(1.0, (z - floor) / 0.010)
            lrows.append(_ring(kd, z, n, wall - 0.0002 + kd["r"] * 0.22 * (1 - math.sqrt(max(0, 1 - (1 - near) ** 2)))))
        _object("liquid", _surface(lrows, (True, True)), liquid_mat(kd), root)
    # the stopper
    prof = cap_profile(kd, True)
    style, cr, ch, c = kd["cap"]
    cn = 96 if DETAIL == 1 else 64

    def cap_ring(r, z, i):
        out = []
        for j in range(cn):
            a = TAU * j / cn
            rr = r
            if style == "screw" and 0 < i < len(prof) - 1 or style == "screw" and i == 0:
                rr += 0.0004 * math.cos(a * 32)
            if style == "crown" and i == 0:
                rr += 0.0009 * math.cos(a * 21)
            zz = z
            if style == "wax" and i == 0:                            # runs of wax down the neck
                zz -= 0.006 * max(0, math.sin(a * 3 + 1)) ** 2 + 0.004 * max(0, math.sin(a * 5 + 3)) ** 3
                rr = radius(kd, zz) + 0.0010
            out.append((rr * math.sin(a), -rr * math.cos(a), zz))
        return out
    dense = [prof[0]]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        steps = max(1, int((z1 - z0) / 0.0025))
        dense += [(r0 + (r1 - r0) * s / steps, z0 + (z1 - z0) * s / steps) for s in range(1, steps + 1)]
    if style in ("cork",):
        bm = _surface([cap_ring(r, z, 9) for r, z in dense[:1] + [p for p in dense if p[1] <= z_top + ch * 0.30]], (True, True))
        _object("cork", bm, cap_mat(kd, "cork"), root)
        dense = [p for p in dense if p[1] > z_top + ch * 0.30 - 1e-6]
        dense = [(cr * 0.5, dense[0][1])] + dense
    rows = [cap_ring(r, z, i if i == 0 else (len(prof) - 1 if i == len(dense) - 1 else 1)) for i, (r, z) in enumerate(dense)]
    _object("cap", _surface(rows, (True, True)), cap_mat(kd), root, angle=30)
    if style in ("cork", "ball") and not solid:                      # what goes down into the neck
        plug = kd["nr"] - 0.0026
        rows = [[(plug * math.sin(TAU * j / 48), -plug * math.cos(TAU * j / 48), z) for j in range(48)] for z in (z_top - 0.020, z_top + 0.001)]
        _object("plug", _surface(rows, (True, True)), cap_mat(kd, "cork") if style == "cork" else cap_mat(kd), root)
    if kd["band"] and not solid:
        z0, z1 = z_nk + 0.006, z_nk + 0.020
        _object("band", _surface([_ring(kd, z, n, -0.0005) for z in (z0, z1)]), _mat("line_" + kd["band"], lambda nt: _principled(nt, _lin(kd["band"]), 0.5)), root)
    if kd["wicker"]:
        z0, z1 = kd["wicker"][0] * h, kd["wicker"][1] * h
        m = _mat("wicker_cane", lambda nt: _principled(nt, _lin("c4934e"), 0.65, bump=((900, 900, 900), 0.0003), ramp=((120, 120, 400), _lin("8a5a26"), _lin("d9ac66"))))
        stakes = 30
        for i in range(stakes):                                      # uprights
            a = TAU * i / stakes
            pts = [(lambda r, z: Vector((r * math.sin(a), -r * math.cos(a), z)))(across(kd, a, radius(kd, z), z) + 0.0011, z) for z in [z0 + (z1 - z0) * q / 14 for q in range(15)]]
            _tube("stake", pts, 0.0012, m, root)
        turns = int((z1 - z0) / 0.0040)
        for q in range(turns + 1):                                   # strands over and under
            z = z0 + (z1 - z0) * q / turns
            pts = []
            for i in range(stakes * 4):
                a = TAU * i / (stakes * 4)
                over = math.cos(a * stakes / 2 + (math.pi if q % 2 else 0))
                r = across(kd, a, radius(kd, z), z) + 0.0013 + 0.0015 * over
                pts.append(Vector((r * math.sin(a), -r * math.cos(a), z)))
            _tube("strand", pts, 0.0019, m, root, closed=True)
        for z in (z0, z1):
            for ph in (0, math.pi):
                pts = []
                for i in range(160):
                    a = TAU * i / 160
                    r = across(kd, a, radius(kd, z), z) + 0.0022 + 0.0013 * math.cos(a * 40 + ph)
                    pts.append(Vector((r * math.sin(a), -r * math.cos(a), z + 0.0013 * math.sin(a * 40 + ph))))
                _tube("rim", pts, 0.0017, m, root, closed=True)
    if kd["label"]:
        hw, hh, cy = kd["label"][4], kd["label"][5], kd["label"][3] * h
        img = label_picture(kd)
        lift = 0.0005 + (0.0040 if kd["wicker"] else 0)
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.verify()
        N, M = 48, 24
        # equal steps along the skin, so the picture is not stretched where the bottle curves
        span, table, a = 0.0, [(0.0, 0.0)], 0.0
        while span < hw * 1.02 and a < math.pi:
            r0 = across(kd, a, radius(kd, cy), cy, False)
            r1 = across(kd, a + 0.01, radius(kd, cy), cy, False)
            span += math.hypot(r1 * math.sin(a + 0.01) - r0 * math.sin(a), r1 * math.cos(a + 0.01) - r0 * math.cos(a))
            a += 0.01
            table.append((span, a))

        def ang(s):
            for (s0, a0), (s1, a1) in zip(table, table[1:]):
                if s0 <= abs(s) <= s1:
                    return math.copysign(a0 + (a1 - a0) * (abs(s) - s0) / (s1 - s0), s)
            return math.copysign(table[-1][1], s)
        vs = []
        for i in range(M + 1):
            z = cy - hh + 2 * hh * i / M
            row = []
            for j in range(N + 1):
                a = ang(-hw + 2 * hw * j / N)
                r = across(kd, a, radius(kd, z), z, False) + lift
                row.append(bm.verts.new((r * math.sin(a), -r * math.cos(a), z)))
            vs.append(row)
        for i in range(M):
            for j in range(N):
                f = bm.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]))
                for l, (u, v) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                    l[uvl].uv = (u / N, v / M)

        def build(nt):
            b = _principled(nt, (1, 1, 1), 0.62)
            out = next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL")
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = img
            clear, mixn = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            nt.links.new(t.outputs["Alpha"], mixn.inputs[0])
            nt.links.new(clear.outputs[0], mixn.inputs[1])
            nt.links.new(b.outputs[0], mixn.inputs[2])
            nt.links.new(mixn.outputs[0], out.inputs["Surface"])
        _object("label", bm, _mat("label_" + kd["name"], build), root)
        root["label_angles"] = [ang(-hw + 2 * hw * j / 64) for j in range(65)]
    if matrix is not None:
        root.matrix_world = matrix
    return root


def _tube(name, pts, rad, material, parent, closed=False, sides=6):
    n = len(pts)
    rows = []
    for i, p in enumerate(pts):
        d = (pts[(i + 1) % n] - pts[i - 1]) if closed else (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        d.normalize()
        out = Vector((p.x, p.y, 0)).normalized()
        up = d.cross(out).normalized()
        out = up.cross(d)
        rows.append([p + (out * math.cos(TAU * k / sides) + up * math.sin(TAU * k / sides)) * rad for k in range(sides)])
    if closed:
        rows.append(rows[0])
    bm = _surface(rows, (not closed, not closed))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    return _object(name, bm, material, parent, angle=80)
