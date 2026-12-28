# Paints the game's bottles from the fine ones: real glass and liquid (bottle_shapes.py) in front of a lit panel, rendered from
# a fan of sides and laid round each light bottle's skin, so a phone draws one opaque picture and sees thick glass, dark edges
# and light coming through the drink.
#   blender -b --factory-startup --python tools/bake_bottles.py [-- <kind> <kind> ...]      (about 6 minutes for all, on the GPU)
# Writes textures/bottles.png (1024 x 1536), textures/bottles_glow.png (half that: what is lit through) and the bottle cells of food.png.
# Look at every bottle afterwards (once in five runs the renderer lost one liquid: that bottle comes out empty; bake it again by name).
# In a cell, across = round the bottle with the front in the middle (the front gets most of the room, see round_to_u), up = height.
import bpy, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tiki_shapes as S
import bottle_shapes as B
from bottle_kinds import KINDS, WORK, BY_NAME, COLS, ROWS
from bottle_uv import round_to_u, u_to_round
import food_sheet
from paint_kit import load, save, shrink

OUT = os.path.join(os.path.dirname(HERE), "textures")
TMP = os.environ.get("TIKI_TMP", os.path.join(HERE, "__pycache__"))
os.makedirs(TMP, exist_ok=True)
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MM = 0.00036          # metres to a rendered pixel
FOLLOW, EDGE = 0.25, math.radians(84)     # the eye goes this much of the way round with the skin; past EDGE it must follow
STEP = math.radians(8)
VIEWS = [i * STEP for i in range(-6, 7)]
CW, CH = 128, 384          # a bottle is about 100 pixels wide and 330 tall on a phone at the closest the camera comes

S.clear_scene()
sc = bpy.context.scene
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.refresh_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = 72
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 24
sc.cycles.transmission_bounces = 20
sc.cycles.transparent_max_bounces = 12
sc.cycles.caustics_refractive = False
sc.cycles.blur_glossy = 0.5
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "Raw"
sc.render.image_settings.file_format = "OPEN_EXR"
sc.render.image_settings.color_depth = "32"
sc.render.film_transparent = True
w = bpy.data.worlds.new("bar")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.075, 0.040, 0.020, 1)
sc.world = w

# the eye and its lamps go round the bottle together
rig = bpy.data.objects.new("rig", None)
sc.collection.objects.link(rig)
cam = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
cam.data.type = "ORTHO"
cam.data.clip_start = 0.01
cam.rotation_euler = (math.pi / 2, 0, 0)
sc.collection.objects.link(cam)
cam.parent = rig
sc.camera = cam


def sheet(name, at, size, colour, power, turn=(math.pi / 2, 0, 0)):
    me = bpy.data.meshes.new(name)
    x, y = size[0] / 2, size[1] / 2
    me.from_pydata([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    out, e = m.node_tree.nodes.new("ShaderNodeOutputMaterial"), m.node_tree.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*colour, 1)
    e.inputs[1].default_value = power
    m.node_tree.links.new(e.outputs[0], out.inputs[0])
    me.materials.append(m)
    o.location, o.rotation_euler, o.parent = at, turn, rig
    return o


sheet("panel", (0, 0.16, 0.16), (0.155, 0.44), (1.0, 0.87, 0.64), 1.08)                          # the lit back of the shelf
sheet("key", (-0.42, -0.50, 0.30), (0.10, 0.42), (1.0, 0.93, 0.82), 11.0, (math.pi / 2, 0, -0.70))   # a tall lamp up left: the long highlight
sheet("fill", (0.50, -0.42, 0.24), (0.05, 0.34), (1.0, 0.86, 0.66), 7.0, (math.pi / 2, 0, 0.87))
sheet("front", (0, -1.4, 0.55), (0.9, 0.5), (1.0, 0.92, 0.82), 2.2, (math.pi / 2 - 0.3, 0, 0))
for o in rig.children:
    if o.type == "MESH":
        o.visible_camera = False
        if o.name != "panel":
            o.visible_transmission = False                              # the lamps are for highlights, not to be seen through the glass


def shoot(kd):
    """Pictures of the fine bottle from every view, linear, and the masks of what is not see-through."""
    half = max(max(B.skin_radius(kd, a, z) for a in (0, 0.785, 1.571)) for z in (0.02, kd["body"] * kd["h"] * 0.5, kd["body"] * kd["h"])) + 0.012
    half = max(half, kd["cap"][1] + 0.006)
    x, y = int(2 * half / MM), int((kd["h"] + 0.008) / MM)
    sc.render.resolution_x, sc.render.resolution_y = x, y
    cam.data.ortho_scale = max(x, y) * MM
    cam.location = (0, -0.8, kd["h"] / 2)
    root = B.fine(kd)
    for o in root.children:
        if o.name.startswith("label"):
            o.hide_render = True                                     # laid on by unwrap(), sharp and without a double edge
    shots = []
    for q, a in enumerate(VIEWS):
        rig.rotation_euler = (0, 0, a)
        sc.render.filepath = os.path.join(TMP, "shot.exr")
        bpy.ops.render.render(write_still=True)
        shots.append(load(sc.render.filepath)[..., :3].astype(float))
    angles = list(root["label_angles"]) if "label_angles" in root else None
    for o in list(root.children) + [root]:
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    return shots, half, angles


def unwrap(kd, shots, half, angles, cw, ch, sup=3):
    """One cell: (what a lamp lights, what glows by itself), both linear."""
    W, H = cw * sup, ch * sup
    yy, xx = np.mgrid[0:H, 0:W]
    t = 1 - (yy + 0.5) / H
    a = u_to_round((xx + 0.5) / W) * math.tau
    z = t * kd["h"]
    seen = np.clip(a, -math.radians(132), math.radians(132))
    follow = np.where(np.abs(seen) * (1 - FOLLOW) > EDGE, np.sign(seen) * (np.abs(seen) - EDGE), seen * FOLLOW)
    # the skin's own radius, from a table
    na, nz = 181, 400
    ta, tz = np.linspace(-math.pi, math.pi, na), np.linspace(0, kd["h"], nz)
    table = np.array([[B.skin_radius(kd, p, q) for p in ta] for q in tz])
    fa, fz = (seen + math.pi) / math.tau * (na - 1), np.clip(z / kd["h"], 0, 1) * (nz - 1)
    ia, iz = np.clip(fa.astype(int), 0, na - 2), np.clip(fz.astype(int), 0, nz - 2)
    da, dz = fa - ia, fz - iz
    r = (table[iz, ia] * (1 - da) + table[iz, ia + 1] * da) * (1 - dz) + (table[iz + 1, ia] * (1 - da) + table[iz + 1, ia + 1] * da) * dz
    r = r - 0.0006
    k = np.clip((follow - VIEWS[0]) / STEP, 0, len(VIEWS) - 1.001)
    k0 = k.astype(int)
    f = k - k0
    f = np.clip((f - 0.5) * 2.2 + 0.5, 0, 1)                         # mostly one view or the other: less doubling
    sh, sw = shots[0].shape[:2]
    stack = np.stack(shots)

    def sample(which):
        eye = VIEWS[0] + which * STEP
        px = (r * np.sin(seen - eye) / MM) + sw / 2 - 0.5
        py = sh / 2 - (z - kd["h"] / 2) / MM - 0.5
        px, py = np.clip(px, 0, sw - 1.001), np.clip(py, 0, sh - 1.001)
        x0, y0 = px.astype(int), py.astype(int)
        fx, fy = (px - x0)[..., None], (py - y0)[..., None]
        return (stack[which, y0, x0] * (1 - fx) + stack[which, y0, x0 + 1] * fx) * (1 - fy) + (stack[which, y0 + 1, x0] * (1 - fx) + stack[which, y0 + 1, x0 + 1] * fx) * fy
    pic = sample(k0) * (1 - f[..., None]) + sample(k0 + 1) * f[..., None]
    # what is not glass: the stopper, clay, wicker, bands, and the label
    prof = B.cap_profile(kd)
    firm = np.zeros((H, W))
    if kd["skin"] != "glass":
        firm[:] = 1
    low = prof[0][1] - (0.009 if kd["cap"][0] == "wax" else 0)
    if kd["cap"][0] != "ball":
        firm = np.maximum(firm, z > low)
    if kd["cap"][0] == "wax":                                         # the runs have uneven ends: go by darkness of the glow instead
        firm = np.where((z > low) & (z < prof[0][1]) & (kd["skin"] == "glass"), 0.6, firm)
    if kd["wicker"]:
        firm = np.maximum(firm, (z > kd["wicker"][0] * kd["h"] - 0.002) & (z < kd["wicker"][1] * kd["h"] + 0.003))
    if kd["band"] and kd["skin"] == "glass":
        zn = kd["neck"] * kd["h"]
        firm = np.maximum(firm, (z > zn + 0.006) & (z < zn + 0.020))
    lamp = pic * (0.24 + (1.9 if kd["skin"] != "glass" else 1.5) * firm[..., None])      # what is solid is lit by the bar's own lamps: paint it as light as it is
    glow = pic * (1 - 0.72 * firm[..., None])                         # (solid things get a little of the shelf's light too)
    if angles:
        _s, _p, _i, cy, hw, hh, *_ = kd["label"]
        img = load(os.path.join(HERE, "bottle_labels", kd["name"] + ".png")).astype(float)
        lh, lw = img.shape[:2]
        lx = np.interp(a, angles, np.linspace(0, 1, 65), left=-1, right=2)
        ly = (z - (cy * kd["h"] - hh)) / (2 * hh)
        inside = (lx >= 0) & (lx <= 1) & (ly >= 0) & (ly <= 1)
        px, py = np.clip(lx * lw - 0.5, 0, lw - 1.001), np.clip((1 - ly) * lh - 0.5, 0, lh - 1.001)
        x0, y0 = px.astype(int), py.astype(int)
        fx, fy = (px - x0)[..., None], (py - y0)[..., None]
        lab = (img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx) * (1 - fy) + (img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx) * fy
        m = (lab[..., 3] * inside)[..., None]
        paper = np.where(lab[..., :3] <= 0.04045, lab[..., :3] / 12.92, ((lab[..., :3] + 0.055) / 1.055) ** 2.4)
        curve = (0.80 + 0.20 * np.cos(np.clip(a * 1.1, -1.5, 1.5)))[..., None]     # it rolls away into shade
        lamp = lamp * (1 - m) + paper * curve * 0.92 * m
        wide = m[..., 0]
        for ax, by in ((0, 2), (1, 2)):                                # the glow picture is coarser: keep the drink's light off the paper's edge
            wide = np.max([np.roll(wide, q, ax) for q in range(-by, by + 1)], axis=0)
        wide = wide[..., None]
        glow = glow * (1 - wide) + np.where(m > 0, paper, 0.35) * 0.20 * wide
    return shrink(lamp, sup), shrink(glow, sup)


def encode(lin):
    lin = np.clip(lin, 0, None)
    lin = np.where(lin > 0.75, 0.75 + 0.25 * (1 - np.exp(-(lin - 0.75) / 0.25)), lin)      # bright spots roll off, not clip
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def sheet_of(name, h, w):
    p = os.path.join(OUT, name + ".png")
    if os.path.exists(p):
        a = load(p)[..., :3].astype(float)
        if a.shape == (h, w, 3):
            return a
    return np.zeros((h, w, 3))


if __name__ == "__main__":
    lamp_sheet = sheet_of("bottles", ROWS * CH, COLS * CW)
    glow_sheet = sheet_of("bottles_glow", ROWS * CH // 2, COLS * CW // 2)
    food = sheet_of("food", food_sheet.GY * 128, food_sheet.GX * 128)
    for n, kd in enumerate(KINDS):
        if only and kd["name"] not in only:
            continue
        lamp, glow = unwrap(kd, *shoot(kd), CW, CH)
        c, r = n % COLS, n // COLS
        lamp_sheet[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW] = encode(lamp)
        glow_sheet[r * CH // 2:(r + 1) * CH // 2, c * CW // 2:(c + 1) * CW // 2] = encode(shrink(glow, 2))
        print("BAKED", n, kd["name"], flush=True)
    for name in food_sheet.BOTTLES:                                   # these are lit like the fruit: one picture, a little glow of their own
        if only and "work:" + name not in only and "work" not in only:
            continue
        lamp, glow = unwrap(BY_NAME[name], *shoot(BY_NAME[name]), 128, 256)
        c, r, _w, _h = food_sheet.CELLS["bottle_" + name]
        food[r * 128:(r + 2) * 128, c * 128:(c + 1) * 128] = encode(lamp + glow * 0.85)
        print("BAKED", name, flush=True)
    save(os.path.join(OUT, "bottles.png"), lamp_sheet)
    save(os.path.join(OUT, "bottles_glow.png"), glow_sheet)
    save(os.path.join(OUT, "food.png"), food)
