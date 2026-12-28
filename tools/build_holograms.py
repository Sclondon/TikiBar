# The jukebox's holograms, from creatures the user already has (GameCommon: the sea nettle, Warren's octopus, the scarlet
# macaw), fitted to the projector: feet at the origin, 0.8 m tall, under 0.9 m across, one skin each.
#   blender -b --factory-startup --python tools/build_holograms.py [-- jelly octopus parrot]
# jelly and octopus are put on a small skeleton here and keyed as a 4 s loop called "loop" (tools/holo_<name>.blend to
# edit); the macaw keeps its own clips (perch, bob, flap) and sits in a hoop.
import bpy, math, os, sys
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GC = "C:/Projects/GameCommon/godot"
SRC = {"jelly": GC + "/sea-nettle/files/creatures/sea_nettle/models/sea_nettle_lo.glb",
       "octopus": GC + "/octopus/files/creatures/octopus/models/octopus.glb",
       "parrot": GC + "/parrot/files/creatures/parrot/models/parrot.glb"}
want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["jelly", "octopus", "parrot"]
TAU = math.tau
FPS, FRAMES = 15, 60


def begin(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    bpy.ops.import_scene.gltf(filepath=SRC[name])
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)


def bare(o, uv=False):
    """Only the shape: one plain material, no spare layers."""
    me = o.data
    me.materials.clear()
    me.materials.append(bpy.data.materials.new("hologram"))
    for p in me.polygons:
        p.material_index = 0
        p.use_smooth = True
    while me.color_attributes:
        me.color_attributes.remove(me.color_attributes[0])
    while not uv and me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])


def turn(pb, axis, angle):
    """A turn about a line in the skeleton's own space as it was built, whatever way the bone lies."""
    q = pb.bone.matrix_local.to_quaternion()
    return q.inverted() @ Quaternion(axis, angle) @ q


def finish(name, arm, mesh):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, FRAMES
    if arm.animation_data and arm.animation_data.action and name != "parrot":
        arm.animation_data.action.name = "loop"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "holo_%s.blend" % name))
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", "holo_%s.glb" % name), export_format="GLB", export_yup=True,
                              export_image_format="NONE", export_vertex_color="NONE", export_all_influences=False,
                              export_optimize_animation_size=True, export_force_sampling=True)
    mesh.data.calc_loop_triangles()
    print("HOLO", name, "triangles", len(mesh.data.loop_triangles), "bones", len(arm.data.bones), "size",
          os.path.getsize(os.path.join(ROOT, "models", "holo_%s.glb" % name)))


def key(arm, f):
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=f)
        if pb.name in ("root", "bell", "mantle", "body"):
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("scale", frame=f)


# ------------------------------------------------------------------ the jellyfish
if "jelly" in want:
    begin("jelly")
    o = next(q for q in bpy.data.objects if q.type == "MESH")
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply()
    # the bell is only a rough one from afar: smoothed once, so its edge glows as a clean line
    names = [m.name for m in o.data.materials]
    print("MATS", names)
    strand = [p.material_index in [i for i, n in enumerate(names) if "strands" in n] for p in o.data.polygons]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    for p, st in zip(o.data.polygons, strand):
        p.select = not st
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.remove_doubles(threshold=0.002)
    bpy.ops.mesh.subdivide(number_cuts=1, smoothness=1.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    bare(o)
    CUT, SQUASH, SIZE = -0.12, 0.34, 0.305
    foot = CUT + (min(v.co.z for v in o.data.vertices) - CUT) * SQUASH
    for v in o.data.vertices:
        z = v.co.z if v.co.z > CUT else CUT + (v.co.z - CUT) * SQUASH
        v.co = Vector((v.co.x, v.co.y, z - foot)) * SIZE
    rim, crown = (CUT - foot) * SIZE, max(v.co.z for v in o.data.vertices)
    ad = bpy.data.armatures.new("jelly")
    arm = bpy.data.objects.new("jelly_rig", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(n, a, b, parent=None):
        e = ad.edit_bones.new(n)
        e.head, e.tail = a, b
        e.parent = ad.edit_bones.get(parent) if parent else None

    bone("root", (0, 0, crown), (0, 0, crown - 0.05))
    bone("bell", (0, 0, crown), (0, 0, rim), "root")
    LINKS = 6
    zs = [rim * (1 - i / LINKS) for i in range(LINKS + 1)]
    lines = [("mid", 0, 0)] + [("t%d" % k, 0.85 * 0.9 * SIZE * math.cos(TAU * k / 8), 0.85 * 0.9 * SIZE * math.sin(TAU * k / 8)) for k in range(8)]
    for n, x, y in lines:
        for i in range(LINKS):
            bone("%s_%d" % (n, i), (x, y, zs[i]), (x, y, zs[i + 1]), "bell" if i == 0 and n != "mid" else "root" if i == 0 else "%s_%d" % (n, i - 1))
    bpy.ops.object.mode_set(mode="OBJECT")
    groups = {b.name: o.vertex_groups.new(name=b.name) for b in ad.bones}
    for v in o.data.vertices:
        x, y, z = v.co
        r = math.hypot(x, y)
        if z > rim:
            t = min(1, r / (0.9 * SIZE))
            groups["bell"].add([v.index], max(0.15, t), "REPLACE")
            groups["root"].add([v.index], 1 - max(0.15, t), "REPLACE")
            continue
        f = (rim - z) / rim * LINKS - 0.5
        i = int(math.floor(f))
        w = f - i
        parts = [(max(0, min(LINKS - 1, i)), 1 - w), (max(0, min(LINKS - 1, i + 1)), w)]
        if r < 0.55 * SIZE:
            chains = [("mid", 1.0)]
        else:
            s = (math.atan2(y, x) % TAU) / TAU * 8
            chains = [("t%d" % (int(s) % 8), 1 - s % 1), ("t%d" % ((int(s) + 1) % 8), s % 1)]
        for c, cw in chains:
            for j, jw in parts:
                if cw * jw > 0.001:
                    groups["%s_%d" % (c, j)].add([v.index], cw * jw, "ADD")
    o.parent = arm
    o.modifiers.new("skin", "ARMATURE").object = arm
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for f in range(FRAMES + 1):
        t = f / FRAMES
        beat = (t * 2) % 1.0
        # quick to close, slow to open
        shut = math.sin(math.pi * min(1, beat / 0.36) / 2) ** 2 if beat < 0.36 else math.cos(math.pi * (beat - 0.36) / 0.64 / 2) ** 2
        b = arm.pose.bones
        b["bell"].scale = (1 - 0.2 * shut + 0.05, 1 + 0.16 * shut, 1 - 0.2 * shut + 0.05)
        b["root"].location = arm.data.bones["root"].matrix_local.to_3x3().inverted() @ Vector((0, 0, 0.035 * math.sin(TAU * (t * 2 - 0.32))))
        for n, x, y in lines:
            k = int(n[1]) if n != "mid" else 0
            a = TAU * k / 8
            for i in range(LINKS):
                lag = i * 0.13
                puff = math.sin(TAU * (t * 2 - 0.12 - lag))
                roam = math.sin(TAU * (t - lag * 0.8) + k * 2.4)
                if n == "mid":
                    q = turn(b["mid_%d" % i], (1, 0, 0), 0.11 * roam) @ turn(b["mid_%d" % i], (0, 1, 0), 0.11 * math.cos(TAU * (t - lag * 0.8)))
                else:
                    tangent = (-math.sin(a), math.cos(a), 0)
                    out = (math.cos(a), math.sin(a), 0)
                    q = turn(b["%s_%d" % (n, i)], tangent, -0.06 * (i == 0) + 0.1 * puff) @ turn(b["%s_%d" % (n, i)], out, 0.1 * roam)
                b["%s_%d" % (n, i)].rotation_quaternion = q
        key(arm, f)
    finish("jelly", arm, o)

# ------------------------------------------------------------------ the octopus
if "octopus" in want:
    begin("octopus")
    arm = next(q for q in bpy.data.objects if q.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name != "octopus_lo":
            bpy.data.objects.remove(o)
    o = bpy.data.objects["octopus_lo"]
    bare(o)
    REACH, SIZE, UP = 0.5, 0.157, 0.4
    names = {g.index: g.name for g in o.vertex_groups}
    M = o.matrix_world.copy()

    def shorter(p):
        r = math.hypot(p.x, p.y)
        k = (1 + (r - 1) * REACH) / r if r > 1 else 1
        return Vector((p.x * k, p.y * k, p.z)) * SIZE + Vector((0, 0, UP))

    armed = [max(((g.weight, names[g.group]) for g in v.groups), default=(0, ""))[1].startswith("arm") for v in o.data.vertices]
    for v, a in zip(o.data.vertices, armed):
        p = M @ v.co
        v.co = shorter(p) if a else p * SIZE + Vector((0, 0, UP))
    A = arm.matrix_world.copy()
    o.parent = None
    o.matrix_world.identity()
    # every other bone of an arm is enough here
    for v in o.data.vertices:
        gone = [(g.group, g.weight) for g in v.groups if names[g.group].startswith("arm") and int(names[g.group].split("_")[2]) % 2]
        for g, w in gone:
            a, k, j = names[g].split("_")
            o.vertex_groups["arm_%s_%d" % (k, int(j) - 1)].add([v.index], w, "ADD")
    for g in list(o.vertex_groups):
        if g.name.startswith("arm") and int(g.name.split("_")[2]) % 2:
            o.vertex_groups.remove(g)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for b in eb:
        b.use_connect = False
    for b in list(eb):
        if b.name.startswith("arm"):
            k, j = b.name.split("_")[1:]
            if int(j) % 2:
                continue
            if int(j):
                b.parent = eb["arm_%s_%d" % (k, int(j) - 2)]
    for b in list(eb):
        if b.name.startswith("arm") and int(b.name.split("_")[2]) % 2:
            eb.remove(b)
    for b in eb:
        h, t = A @ b.head, A @ b.tail
        f = shorter if b.name.startswith("arm") else (lambda p: p * SIZE + Vector((0, 0, UP)))
        b.head, b.tail = f(h), f(t)
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.matrix_world.identity()
    o.parent = arm
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    o.modifiers.new("skin", "ARMATURE").object = arm
    ways = {}
    for k in range(8):
        d = arm.data.bones["arm_%d_18" % k].head_local - arm.data.bones["arm_%d_0" % k].head_local
        ways[k] = math.atan2(d.y, d.x)
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    if arm.animation_data:
        arm.animation_data_clear()
    for f in range(FRAMES + 1):
        t = f / FRAMES
        b = arm.pose.bones
        b["body"].location = arm.data.bones["body"].matrix_local.to_3x3().inverted() @ Vector((0, 0, 0.025 * math.sin(TAU * t)))
        breath = math.sin(TAU * t * 2)
        b["mantle"].scale = (1 + 0.05 * breath, 1 - 0.03 * breath, 1 + 0.05 * breath)
        b["mantle"].rotation_quaternion = turn(b["mantle"], (1, 0, 0), 0.06 * math.sin(TAU * t + 0.6))
        for k in range(8):
            a = ways[k]
            tangent = (-math.sin(a), math.cos(a), 0)   # turning about it dips the arm's end
            ph = (k * 3 % 8) / 8
            open_ = 0.5 + 0.5 * math.sin(TAU * (t + ph))
            for j in range(10):
                u = j / 9
                down = 0.36 * (1 - 0.35 * open_) if j < 4 else 0
                curl = (0.12 + 0.72 * u) * (0.75 + 0.45 * open_) if j >= 4 else 0
                wave = 0.13 * math.sin(TAU * (t + ph) - j * 0.75)
                side = 0.12 * math.sin(TAU * (t + ph * 2) - j * 0.6) * (0.4 + u)
                n = "arm_%d_%d" % (k, j * 2)
                b[n].rotation_quaternion = turn(b[n], tangent, down - curl + wave) @ turn(b[n], (0, 0, 1), side)
        key(arm, f)
    finish("octopus", arm, o)

# ------------------------------------------------------------------ the scarlet macaw, as it is, with three of its clips
if "parrot" in want:
    begin("parrot")
    arm = next(q for q in bpy.data.objects if q.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name != "Parrot":
            bpy.data.objects.remove(o)
    print("CLIPS", [a.name for a in bpy.data.actions], bpy.context.scene.render.fps, [t.name for t in arm.animation_data.nla_tracks] if arm.animation_data else "")
    keep = ("perch", "bob", "flap")
    for a in list(bpy.data.actions):
        if a.name.split("_")[0] not in keep:
            bpy.data.actions.remove(a)
    for t in list(arm.animation_data.nla_tracks):
        if not t.strips or t.strips[0].action is None:
            arm.animation_data.nla_tracks.remove(t)
    o = bpy.data.objects["Parrot"]
    bare(o, True)
    bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=6, major_radius=0.27, minor_radius=0.009,
                                     location=(0, 0, 0.25), rotation=(math.pi / 2, 0, 0))   # the hoop it sits in
    hoop = bpy.context.object
    bpy.ops.object.transform_apply()
    for l in hoop.data.uv_layers[0].data:
        l.uv = (0.002, 0.002)
    hoop.data.uv_layers[0].name = o.data.uv_layers[0].name
    hoop.vertex_groups.new(name="root").add(range(len(hoop.data.vertices)), 1.0, "REPLACE")
    bpy.ops.object.select_all(action="DESELECT")
    hoop.select_set(True)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()
    finish("parrot", arm, o)
    im = bpy.data.images.load(os.path.join(os.path.dirname(SRC["parrot"]), "parrot_scarlet.png"))
    im.scale(256, 256)
    im.filepath_raw = os.path.join(ROOT, "textures", "holo_parrot.png")
    im.file_format = "PNG"
    im.save()
