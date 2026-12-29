# The totems' second picture, textures/totems_light.png, laid out like totems.png (same strips, same place for every cut):
#   red    how much light the two lamps at the foot throw up on each spot, shadows of lips, noses and brows and all
#   green  what glows by itself: each totem has its own treatment (GLOWS below)
#   blue   the light those glowing parts throw on the wood round them: teeth, lips, the walls of a cut
# Red and blue are stored as square roots, to keep their dark ends smooth. The totems, their .blend and their other
# pictures are only read here (the carving is made again in numbers, which always comes out the same).
#   blender -b --factory-startup --python tools/bake_totem_light.py [-- <abcd> <samples>]
# Lights and glowing parts are really there in Cycles, on the heavy carving, and baked onto the strips.
import bpy, math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import look_kit
import totem_designs as T
from carve import FAR, smooth01
from totem_lay import Lay, N, STRIP
from totem_skin import Skin, blur, noise, sample

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WHO = argv[0] if argv else "abcd"
SAMPLES = int(argv[1]) if len(argv) > 1 else 160
# where the lamps stand, from the totem's own foot (it faces -Y): must match tools/build_totem_uplight.py
LAMPS = ((-.40, -.50, .13), (.40, -.50, .13))


def line(d, w):
    """A soft-edged line of light where d is nought, w metres to each side."""
    return smooth01((w * 1.5 - np.abs(d)) / (w * .9))


# ---- each totem's own way of glowing. Drawn at the places totem_designs.py carves; L.glow is the sheet they paint on.
def ember_eyes(L):
    """A, the snarler: eyes like coals. The rim behind the lid burns, and cracks of heat run over the ball. Both faces."""
    for z0, s, lo, hi, pts, much in (
            (2.33, 1.04, -.98, .5, [(.075, -.045), (.15, .035), (.27, .09), (.415, .115), (.40, .02), (.30, -.06), (.17, -.095)], 1.0),
            (.825, .93, -.75, .30, [(.075, .01), (.16, .065), (.29, .065), (.40, -.005), (.32, -.065), (.18, -.07)], .85)):
        f = L.frame(z0, s, lo, hi)
        d = f.blob(pts)
        n = noise((L.rows, L.half), L.tall * 22, 2 * np.pi * L.r0 * 15, 5)
        a = int(np.clip((z0 + lo * s) / L.tall * L.rows, 0, L.rows))
        n = n[a:a + f.D.shape[0]]
        crack = np.maximum(0, 1 - np.abs(n) / .30) ** 1.5  # where the coal has split
        ball = smooth01((-d - .012) / .012)
        heat = smooth01(-d / .075)  # hottest in the middle
        g = ball * np.clip(.10 + .34 * heat + crack * (.35 + .65 * heat), 0, 1)
        g = np.maximum(g, line(d + .020, .008) * .95)
        if z0 < 1:
            g = g * (f.v < .016)  # the small face's lids are half shut
            g = np.maximum(g, line(f.v - .012, .007) * (d < -.018))
        f.G[...] = np.maximum(f.G, g * much)


def lit_mouth(L):
    """B, the shouter: a fire down its throat. The hollow glows, teeth and tongue stand dark against it; so does the grin above."""
    f = L.frame(1.45, 1, -1.2, .55)
    deep = smooth01((f.K - .15) / .6)
    fire = np.exp(-(f.u / .26) ** 2 - ((f.v + .70) / .27) ** 2)
    f.G[...] = np.maximum(f.G, deep * (f.v < -.30) * np.clip(.16 + 1.0 * fire, 0, 1))
    h = L.frame(2.41, .80, -.66, .36)
    f2 = smooth01((h.K - .10) / .5) * (h.v < -.16)
    h.G[...] = np.maximum(h.G, f2 * .9)
    # a pinpoint in each drilled eye
    f.G[...] = np.maximum(f.G, smooth01((.030 - np.hypot(f.u - .215, (f.v - .015) * .8)) / .016) * .9)


def led_lines(L):
    """C, the dreamer: one thin line of light let into the carving's own edges: leaf, brow, lids and beard."""
    c = L.frame(2.76, 1, -.05, .90)
    lf = c.blob([(0, .80), (.055, .70), (.135, .50), (.165, .30), (.12, .13), (0, .075)], mirror=True)
    c.G[...] = np.maximum(c.G, line(lf + .010, .0065))
    f = L.frame(2.36, 1.08, -1.0, .40)
    p = np.array([(0, .06, .024), (.05, .085, .030), (.14, .135, .036), (.26, .145, .038), (.38, .08, .034), (.46, -.03, .024), (.49, -.14, .010)])
    ridge = np.interp(f.u, p[:, 0], p[:, 1])
    f.G[...] = np.maximum(f.G, line(f.stroke(p) - .006, .0065) * (f.v > ridge) * smooth01((.43 - f.u) / .06))  # above the brow only
    e = f.blob([(.070, -.045), (.13, .02), (.22, .045), (.32, .005), (.365, -.065), (.27, -.105), (.15, -.105)])
    lid = (-.055 + .02 * np.cos((f.u - .21) * 12)) - f.v
    f.G[...] = np.maximum(f.G, line(lid - .004, .007) * smooth01((-e - .004) / .012))  # light under the closing lids
    b = L.frame(1.555, 1.06, -.62, .15)
    d = np.full(b.D.shape, FAR, np.float32)
    for u0, z1, top in ((.40, -.20, .11), (.315, -.31, .10), (.23, -.41, .08), (.15, -.49, .05), (.075, -.555, .04), (0, -.60, .03)):
        d = np.minimum(d, b.stroke([(u0, top, .040), (u0, top * .3 + z1 * .5, .044), (u0 * .86, z1 + .05, .034), (u0 * .70, z1, .008)]))
    b.G[...] = np.maximum(b.G, line(d + .012, .0065) * smooth01((-.06 - b.v) / .06))


def belly_lantern(L):
    """D, the grinner: a lantern in his belly, seen through the rings cut in it; both eyes lit whole; a glint up each front feather."""
    b = L.frame(.86, 1, -.75, .62)
    rr = np.hypot(b.u, b.v + .03)
    pitch = .175 * .92 / 2.0
    ph = np.arctan2(b.v + .03, b.u) / (2 * np.pi)
    g = np.abs(((rr / pitch - ph) % 1.0) - .5) * pitch
    k = smooth01((.175 * .93 - rr) / .02) * smooth01((rr - pitch * .30) / .01)
    b.G[...] = np.maximum(b.G, smooth01((.021 - g) / .014) * k * (1.0 - .35 * smooth01(rr / .17)))
    f = L.frame(2.12, 1.05, -.80, .45)
    e = f.blob([(.075, -.03), (.14, .055), (.25, .088), (.36, .06), (.43, -.02), (.32, -.075), (.18, -.08)])
    f.G[...] = np.maximum(f.G, smooth01((-e - .008) / .016) * (.62 + .30 * smooth01(-e / .07)))  # the whole eye: only the slot's far wall shows from the front
    c = L.frame(2.45, 1, -.08, .65)
    x = c.slots_round(12, .5)
    up = smooth01((c.v - .37) / .04) * smooth01((.535 - c.v) / .10)
    x2 = c.slots_round(12, 1.0)
    low = smooth01((c.v - .08) / .04) * smooth01((.325 - c.v) / .10)
    c.G[...] = np.maximum(c.G, np.maximum(line(x, .0065) * up, line(x2, .0065) * low) * smooth01((1.75 - c.th) / .5))


GLOWS = {"a": ember_eyes, "b": lit_mouth, "c": led_lines, "d": belly_lantern}

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
look_kit.ready(SAMPLES)
sc = bpy.context.scene
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 3
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0
sc.render.bake.margin = 6
sc.render.bake.use_clear = True


def strip_bake(o, name, emit):
    """Bakes the light falling on o (its own colour left out) into a picture of the whole sheet; gives grey values."""
    im = bpy.data.images.new(name, N, N, alpha=False, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    nt = o.data.materials[0].node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = im
    nt.nodes.active = t
    nt.nodes["shine"].inputs[1].default_value = emit
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"})
    a = np.zeros(N * N * 4, np.float32)
    im.pixels.foreach_get(a)
    nt.nodes.remove(t)
    bpy.data.images.remove(im)
    return a.reshape(N, N, 4)[..., :3].mean(-1)


out = np.zeros((N, N, 3), np.float32)
path = os.path.join(ROOT, "textures", "totems_light.png")
if WHO != "abcd" and os.path.exists(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    a = np.zeros(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    out = a.reshape(N, N, 4)[..., :3].copy()

for i, k in enumerate("abcd"):
    if k not in WHO:
        continue
    t0 = time.time()
    log = T.ALL[k]()
    GLOWS[k](log)
    S = Skin(log, 10 + ord(k))
    L = Lay(S, i)
    H, W = S.R.shape
    G = np.concatenate([log.glow[:, ::-1], log.glow], 1)
    G = np.clip(sample(G, *S.wander), 0, 1)  # it wobbles with the hand that cut the wood
    G = blur(G, .0016 / S.cz, .0016 / S.cx)
    # the heavy carving: every second row and column, open at the back so its edges have their own places on the strip
    ry = np.unique(np.append(np.arange(0, H, 2), H - 1))
    cx = np.append(np.arange(0, W, 2), W)
    Pt = S.P[ry][:, cx % W].astype(np.float32)
    h, w = Pt.shape[:2]
    idx = np.arange(h * w).reshape(h, w)
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4).astype(np.int32)
    me = bpy.data.meshes.new(k)
    me.vertices.add(h * w)
    me.vertices.foreach_set("co", Pt.ravel())
    me.loops.add(q.size)
    me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
    me.update()
    me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
    x, y = L.to_px(np.repeat(ry[:, None] + .5, w, 1).astype(np.float64), np.minimum(np.repeat((cx + .5)[None], h, 0), W).astype(np.float64))
    uv = np.stack([x / N, y / N], -1).reshape(-1, 2)[q.ravel()].astype(np.float32)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
    ca = me.color_attributes.new("glow", "FLOAT_COLOR", "POINT")
    gv = G[ry][:, cx % W]
    ca.data.foreach_set("color", np.repeat(gv[..., None], 4, 2).astype(np.float32).ravel())
    o = bpy.data.objects.new("heavy_" + k, me)
    sc.collection.objects.link(o)
    m = bpy.data.materials.new(k)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    dif, em, add, mo = (nt.nodes.new(n) for n in ("ShaderNodeBsdfDiffuse", "ShaderNodeEmission", "ShaderNodeAddShader", "ShaderNodeOutputMaterial"))
    em.name = "shine"
    at = nt.nodes.new("ShaderNodeVertexColor")
    at.layer_name = "glow"
    dif.inputs[0].default_value = (.42, .42, .42, 1)
    nt.links.new(at.outputs[0], em.inputs[0])
    nt.links.new(dif.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], mo.inputs[0])
    me.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    # 1: the lamps at the foot
    lamps = []
    for p in LAMPS:
        lg = look_kit.light(p, 100, (1, 1, 1), .10, (p[0] * .25, -.12, 2.2))
        lg.data.shape = "DISK"
        lg.data.spread = math.radians(110)
        lamps.append(lg)
    red = strip_bake(o, "up", 0.0)
    for lg in lamps:
        bpy.data.objects.remove(lg)
    # 2: the glowing parts by themselves
    blue = strip_bake(o, "spill", 6.0)
    x0 = i * STRIP
    s = np.s_[:, x0:x0 + STRIP]
    rs, cs = L.cells()
    ny = rs.shape[0]
    green = sample(G, rs, cs)
    r = red[s][:ny]
    ref = np.percentile(r[r > 0], 97)
    r = 1 - np.exp(-(r / ref) ** .56 * 1.7)  # the foot must not burn out, nor the crown go black
    b = blue[s][:ny]
    b = 1 - np.exp(-b * 1.1)
    block = np.zeros((N, STRIP, 3), np.float32)
    block[:ny, :, 0] = np.sqrt(blur(r, .8, .6))
    block[:ny, :, 1] = green
    block[:ny, :, 2] = np.sqrt(np.clip(blur(b, .9, .7), 0, 1))
    out[s] = block
    print("LIT", k, "up", round(float(ref), 3), "spill max", round(float(b.max()), 3), "glowing", round(100 * float((green > .3).mean()), 2), "%",
          round(time.time() - t0, 1), "s")
    bpy.data.objects.remove(o)

im = bpy.data.images.new("totems_light", N, N, alpha=False)
im.colorspace_settings.name = "Non-Color"
px = np.ones((N, N, 4), np.float32)
px[..., :3] = np.clip(out, 0, 1)
im.pixels.foreach_set(px.ravel())
im.filepath_raw = path
im.file_format = "PNG"
im.save()
print("WROTE", path)
