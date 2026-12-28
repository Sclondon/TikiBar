# RETIRED 2026-12-28: tools/bake_bottles.py paints these pictures now, from real glass models. Kept only to look back at; it no longer
# fits bottle_kinds.py, so do not run it.
raise SystemExit("retired: use tools/bake_bottles.py")
# Paints every bottle into one picture, a cell each (bottle_kinds.py): liquid, clear glass above it, cap, label.
#   blender -b --factory-startup --python tools/make_bottle_atlas.py
# Writes textures/bottles.png (2048) and textures/bottles_glow.png (1024: the liquid alone, for the lit-shelf glow).
# In a cell, across = round the bottle with the front in the middle, up = height.
import bpy, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bottle_kinds import KINDS, COLS, ROWS

OUT = os.path.join(os.path.dirname(HERE), "textures")
CW, CH = 256, 512


def col(h):
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def put(img, mask, c):
    m = np.clip(mask, 0, 1)[..., None]
    img[:] = img * (1 - m) + c * m


def emblem(name, x, y):
    """Simple printed marks, x/y about -1..1, returns a 0/1 mask."""
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    if name == "sun":
        return (r < 0.45) | ((r > 0.55) & (r < 0.95) & (np.cos(a * 12) > 0.35))
    if name == "star":
        return r < 0.42 + 0.5 * np.maximum(np.cos(a * 4), 0) ** 3
    if name == "diamond":
        return (abs(x) + abs(y) * 0.8 < 0.85) & ~((abs(x) + abs(y) * 0.8 > 0.5) & (abs(x) + abs(y) * 0.8 < 0.62))
    if name == "moon":
        return (r < 0.8) & (np.hypot(x - 0.38, y - 0.15) > 0.66)
    if name == "circle":
        return r < 0.7
    if name == "wave":
        w = (y * 2.2 + 0.35 * np.sin(x * 7)) % 0.8
        return (r < 0.92) & (w < 0.4)
    if name == "flame":
        hh = (y + 0.9) / 1.8
        return (hh > 0) & (hh < 1) & (abs(x + 0.14 * np.sin(y * 5)) < 0.62 * np.sqrt(np.clip(hh, 0, 1)) * (1 - hh) * 2.1) & \
            ~((abs(x) < 0.2 * (1 - hh * 2)) & (hh < 0.45))
    if name == "palm":
        trunk = (abs(x - 0.12 * np.sin((y + 0.9) * 1.6)) < 0.07) & (y > -0.9) & (y < 0.25)
        fx, fy = x - 0.1, y - 0.25
        fr = np.hypot(fx, fy)
        fronds = np.zeros_like(x, bool)
        for d in (0.35, 1.0, 1.57, 2.14, 2.8, -0.25, 3.4):
            ang = np.arctan2(fy + 0.35 * fr * fr, fx)
            diff = np.abs((ang - d + math.pi) % math.tau - math.pi)
            fronds |= (fr < 0.85) & (diff < 0.17 * (1 - fr * 0.8))
        sand = (y < -0.8) & (y > -0.92) & (abs(x) < 0.6)
        return trunk | fronds | sand
    if name == "ship":
        hull = (y < -0.3) & (y > -0.65) & (abs(x) < 0.8 + (y + 0.3) * 0.7)
        mast = (abs(x) < 0.035) & (y > -0.3) & (y < 0.9)
        sail = (x > 0.08) & (x < 0.65 * (0.85 - y)) & (y > -0.18) & (y < 0.8)
        sail2 = (x < -0.08) & (x > -0.5 * (0.7 - y)) & (y > -0.18) & (y < 0.65)
        sea = (y < -0.75) & (y > -0.88) & (np.sin(x * 14) > -0.5) & (abs(x) < 0.95)
        return hull | mast | sail | sail2 | sea
    if name == "anchor":
        ring = (np.hypot(x, y - 0.7) < 0.2) & (np.hypot(x, y - 0.7) > 0.09)
        shank = (abs(x) < 0.07) & (y < 0.55) & (y > -0.8)
        bar = (abs(y - 0.3) < 0.07) & (abs(x) < 0.4)
        rr = np.hypot(x, y + 0.1)
        arc = (rr < 0.8) & (rr > 0.62) & (y < -0.25)
        return ring | shank | bar | arc
    if name == "leaf":
        return (abs(x) < 0.45 * np.cos(np.clip(y / 0.95, -1, 1) * math.pi / 2)) & (abs(x) > 0.035) & (abs(y) < 0.95) & \
            ((y * 5 - abs(x) * 6) % 1 > 0.22)
    if name == "agave":
        yy = y + 0.65
        rr = np.hypot(x, yy)
        an = np.arctan2(yy, x)
        return (rr < 1.35) & (yy > 0) & (np.abs((an / math.pi * 9) % 1 - 0.5) < 0.42 * (1 - rr / 1.4)) | \
            ((np.hypot(x, (yy + 0.02) * 1.6) < 0.3) & (yy > -0.12))
    if name == "barrel":
        w = 0.62 + 0.14 * np.cos(y * math.pi / 1.6)
        return (abs(y) < 0.8) & (abs(x) < w) & ~(abs(abs(y) - 0.45) < 0.05) & (abs((x / w * 2.5) % 1 - 0.5) < 0.45)
    if name == "wheat":
        stalk = (abs(x) < 0.035) & (abs(y) < 0.95)
        t = (y * 4.5) % 1
        k = np.floor(y * 4.5)
        grain = (np.hypot((abs(x) - 0.2) / 0.17, (t - 0.5) / 0.42 - (abs(x) - 0.2) * 3) < 1) & (k > -2) & (k < 4)
        return stalk | grain
    if name == "crown":
        z = 0.55 * np.abs(((x * 1.55 + 0.5) % 1) - 0.5) * 2
        return (abs(x) < 0.8) & (((y > -0.45) & (y < -0.1 + 0.8 * (0.55 - z))) | ((y > -0.7) & (y < -0.55)))
    if name == "grapes":
        m = np.zeros_like(x, bool)
        for row, n in enumerate((4, 3, 2, 1)):
            for i in range(n):
                m |= np.hypot(x - (i - (n - 1) / 2) * 0.38, y - 0.4 + row * 0.33) < 0.18
        return m | ((abs(x) < 0.04) & (y > 0.5) & (y < 0.95))
    if name == "bird":
        b = np.hypot(x / 0.55, (y + 0.1) / 0.28) < 1
        head = np.hypot(x - 0.5, y - 0.25) < 0.17
        beak = (x > 0.6) & (x < 0.95) & (abs(y - 0.24) < 0.1 * (0.95 - x) / 0.35)
        wing = (y > 0) & (y < 0.85) & (x > -0.55 + y * 0.1) & (x < 0.15 - y * 0.6)
        tail = (x < -0.35) & (x > -0.95) & (abs(y + 0.12 + (x + 0.35) * 0.4) < 0.1)
        return b | head | beak | wing | tail
    if name == "orange":
        return (r < 0.85) & ~((r > 0.68) & (r < 0.75)) & ~((r < 0.68) & (np.abs(((a / math.tau * 8) % 1) - 0.5) > 0.44))
    if name == "cherry":
        c = (np.hypot(x + 0.38, y + 0.4) < 0.34) | (np.hypot(x - 0.38, y + 0.5) < 0.34)
        stems = (y > -0.2) & (y < 0.85) & ((abs(x + 0.38 - (y + 0.2) * 0.45) < 0.04) | (abs(x - 0.38 + (y + 0.2) * 0.28) < 0.04))
        return c | stems
    if name == "flower":
        return ((r < 0.9 * np.abs(np.cos(a * 2.5 + 0.8)) ** 0.5) & (r > 0.27)) | (r < 0.17)
    if name == "bean":
        e = np.hypot(x / 0.55, y / 0.85) < 1
        return e & (abs(x - 0.13 * np.sin(y * 4)) > 0.07)
    return r < 0.6


def label_mask(shape, x, y, hw, hh):
    if shape == "rect":
        q = np.maximum(abs(x) - hw + 0.004, 0) ** 2 + np.maximum(abs(y) - hh + 0.004, 0) ** 2
        return q < 0.004 ** 2
    if shape == "oval" or shape == "circle":
        return (x / hw) ** 2 + (y / hh) ** 2 < 1
    if shape == "diamond":
        return abs(x) / hw + abs(y) / hh < 1.0
    if shape == "arch":  # straight below, round on top
        top = hh - hw
        return (abs(x) < hw) & (y > -hh) & ((y < top) | (x ** 2 + (y - top) ** 2 < hw ** 2))


W, H = COLS * CW, ROWS * CH
big = np.zeros((H, W, 3), dtype=np.float32)
glow = np.zeros((H, W, 3), dtype=np.float32)
SS = 2  # drawn twice the size, then shrunk, for smooth edges
for n, kd in enumerate(KINDS):
    h, w = CH * SS, CW * SS
    yy, xx = np.mgrid[0:h, 0:w]
    t = 1 - (yy + 0.5) / h  # height, 0 foot .. 1 cap
    s = (xx + 0.5) / w * 2 - 1  # round the bottle, 0 = front
    mx = s * math.pi * kd["r"]  # metres along the skin
    my = t * kd["h"]
    liquid = col(kd["liquid"])
    img = np.ones((h, w, 3)) * liquid
    img *= (0.72 + 0.5 * np.clip(t / kd["fill"], 0, 1))[..., None]  # deeper colour low down
    g = np.ones((h, w, 3)) * liquid * (0.35 + 0.65 * np.clip(t / kd["fill"], 0, 1))[..., None]
    put(img, t < 0.02, liquid * 0.45)
    above = t > kd["fill"]
    put(img, above, col(kd["glass"]) * 0.62)
    put(img, abs(t - kd["fill"]) < 0.004, np.minimum(liquid * 1.25 + 0.08, 1))
    g[above] = 0
    if kd["wicker"]:
        i, j = np.floor(s * 11), np.floor(t * 34)
        over = ((i + j) % 2) == 0
        sh = np.where(over, np.sin((t * 34 % 1) * math.pi), np.sin((s * 11 % 1) * math.pi)) ** 0.5
        m = (t > 0.02) & (t < kd["body"] - 0.02)
        img[m] = (col("c79a55") * (0.45 + 0.6 * sh)[..., None])[m]
        g[m] = 0
    # cap, with a seam line under it and shallow ridges round it
    ct = 1 - kd["cap"][1]
    put(img, t > ct, col(kd["cap"][2]))
    put(img, (t > ct) & (np.sin(s * math.pi * 24) > 0.6), col(kd["cap"][2]) * 0.8)
    put(img, abs(t - ct) < 0.004, col(kd["cap"][2]) * 0.5)
    if kd["neck_band"]:
        b0 = kd["neck"] + 0.02
        m = (t > b0) & (t < b0 + 0.06)
        put(img, m, col(kd["neck_band"]))
        g[m] = 0
    shape, paper, ink, cy, hw, hh, em = kd["label"]
    ly = my - cy * kd["h"]
    m = label_mask(shape, mx, ly, hw, hh)
    put(img, m, col(paper))
    g[m] = 0
    line = label_mask(shape, mx, ly, hw - 0.0025, hh - 0.0025) & ~label_mask(shape, mx, ly, hw - 0.004, hh - 0.004)
    put(img, line, col(ink))
    room = min(hw, hh) * (0.62 if shape != "diamond" else 0.42)
    tall = shape in ("rect", "arch") and hh > hw * 1.1
    e = emblem(em, mx / room, (ly - (hh * 0.18 if tall and shape == "rect" else 0)) / room)
    put(img, e & m, col(ink))
    if tall and shape == "rect":  # two rules where a real label would have its small print
        for q, ww in ((0.62, 0.6), (0.74, 0.42)):
            put(img, (abs(ly + hh * q) < 0.0011) & (abs(mx) < hw * ww), col(ink))
    small = img.reshape(CH, SS, CW, SS, 3).mean(axis=(1, 3))
    gs = g.reshape(CH, SS, CW, SS, 3).mean(axis=(1, 3))
    cx, ry = (n % COLS) * CW, (n // COLS) * CH
    big[ry:ry + CH, cx:cx + CW] = small
    glow[ry:ry + CH, cx:cx + CW] = gs


def save(name, rgb):
    hh, ww = rgb.shape[:2]
    im = bpy.data.images.new(name, ww, hh, alpha=False)
    rgba = np.ones((hh, ww, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(rgb, 0, 1)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.filepath_raw = os.path.join(OUT, name + ".png")
    im.file_format = "PNG"
    im.save()
    print("WROTE", im.filepath_raw)


save("bottles", big)
save("bottles_glow", glow.reshape(H // 2, 2, W // 2, 2, 3).mean(axis=(1, 3)))
