# The finished room's pictures (make_textures.py and make_round_textures.py have the older ones).
#   blender -b --factory-startup --python tools/make_room_textures.py
# leaves.png   strips to lay along single blades: 10 of dry thatch, then 6 of palm green; foot of the picture = the root
# wicker.png   flat plaited strips: baskets, stool seats, floor mats, the roof's matting (tiles)
# fabric.png   booth cushions: a printed tapa pattern (tiles)
# glow.png     the lit panel behind one shelf of bottles (tiles across)
# bits.png     a sheet of small pictures for everything small; the cells are in bits_sheet.py
# pool.png     a soft round pool of lamp light, added over floors and tables
import bpy, os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bits_sheet import CELLS, GRID
OUT = os.path.join(os.path.dirname(HERE), "textures")
rng = np.random.default_rng(33)


def noise(h, w, fx0, fy0):
    f = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    out = np.real(np.fft.ifft2(f * np.exp(-((fx / fx0) ** 2 + (fy / fy0) ** 2))))
    out -= out.min()
    return out / max(out.max(), 1e-9)


def col(h):
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


def save(name, rgb):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(rgb, 0, 1)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.filepath_raw = os.path.join(OUT, name + ".png")
    im.file_format = "PNG"
    im.save()
    print("WROTE", name)


# ---- leaves ----
N = 512
v = 1 - (np.arange(N) + 0.5)[:, None] / N * np.ones((1, N))
u = (np.arange(N) + 0.5)[None, :] / N * np.ones((N, 1))
c = np.floor(u * 16)
fu = u * 16 - c
tone = (np.sin(c * 12.9898 + 4) * 43758.5453) % 1
fib = noise(N, N, 170, 3)
straw = mix(col("5a3e1c"), col("c99a55"), v / 0.5 + (tone - 0.5) * 0.35)
straw = mix(straw, col("fbe6ae"), (v - 0.5) / 0.4 + (tone - 0.5) * 0.3)
straw = mix(straw, col("7a5526"), (fib - 0.55) * 1.6)
green = mix(col("22401c"), col("4a7a33"), v / 0.6 + (tone - 0.5) * 0.4)
green = mix(green, col("a6b45a"), (v - 0.6) / 0.6 + (tone - 0.5) * 0.4)
green = mix(green, col("16350f"), (fib - 0.6) * 1.4)
lv = np.where((c < 10)[..., None], straw, green)
lv *= (0.72 + 0.28 * np.sin(np.clip(fu, 0, 1) * math.pi) ** 0.5)[..., None]
lv = mix(lv, lv * 1.25, np.exp(-((fu - 0.5) / 0.06) ** 2) * (c >= 10))
save("leaves", lv)

# ---- wicker: a flat twill, two strips over two ----
K = 16
yy, xx = np.mgrid[0:N, 0:N] / N
iu, iv = np.floor(xx * K), np.floor(yy * K)
gu, gv = xx * K - iu, yy * K - iv
over = ((iu + iv) % 4) < 2
strip = np.where(over, iv, iu + 40)
across = np.where(over, gv, gu)
t = (np.sin(strip * 7.31) * 43758.5) % 1
w = mix(col("9a7440"), col("d3ab6c"), t * 0.7 + noise(N, N, 60, 60) * 0.35)
w = mix(w, col("6b4a22"), (((iu + iv) % 4 == 0) & (gu < 0.12)) * 0.35 + (((iu + iv) % 4 == 2) & (gv < 0.12)) * 0.35)
w *= (0.62 + 0.4 * np.sin(across * math.pi) ** 0.35)[..., None]
save("wicker", w)

# ---- fabric: bands of tapa print, brick red with cream, ochre and dark brown ----
red, cream, ochre, dark = col("8e2f22"), col("ead7ae"), col("c98a3a"), col("3a1a12")
fb = np.ones((N, N, 3)) * red
ty = yy * 4
row = np.floor(ty)
fy = ty - row
tx = xx * 8
fx = tx - np.floor(tx)
dia = (np.abs(fx - 0.5) + np.abs(fy - 0.5)) < 0.42
dia_in = (np.abs(fx - 0.5) + np.abs(fy - 0.5)) < 0.22
tri = (np.abs(fx - 0.5) * 2 < fy * 1.1 - 0.12) & (fy < 0.86)
even = row % 2 == 0
fb = np.where((even & dia)[..., None], cream, fb)
fb = np.where((even & dia_in)[..., None], dark, fb)
fb = np.where((~even & tri)[..., None], ochre, fb)
edge = (fy < 0.06) | (fy > 0.94)
fb = np.where(edge[..., None], dark, fb)
fb = np.where(((np.abs(fy - 0.1) < 0.018) | (np.abs(fy - 0.9) < 0.018))[..., None], cream, fb)
fb *= (0.86 + 0.2 * noise(N, N, 120, 120))[..., None]
save("fabric", fb)

# ---- glow ----
G = 256
gy, gx = np.mgrid[0:G, 0:G] / G
up = 1 - gy
g = 0.62 + 0.38 * np.exp(-((up - 0.42) / 0.33) ** 2) + 0.28 * (noise(G, G, 3, 2) - 0.5) + 0.12 * (noise(G, G, 14, 10) - 0.5)
g -= 0.35 * np.exp(-(up / 0.07) ** 2) + 0.45 * np.exp(-((1 - up) / 0.12) ** 2)
gl = mix(col("7a3a12"), col("e6953c"), (g - 0.2) / 0.5)
gl = mix(gl, col("ffdf94"), (g - 0.72) / 0.35)
save("glow", gl)

# ---- pool ----
P = 128
py, px = np.mgrid[0:P, 0:P] / (P - 1) * 2 - 1
r = np.hypot(px, py)
save("pool", np.clip(1 - r, 0, 1)[..., None] ** 1.8 * col("ffb15c"))

# ---- bits ----
B = 1024
C = B // GRID
sheet = np.zeros((B, B, 3)) + 0.5


def cell(name, draw):
    cx, cy, cw, ch = CELLS[name]
    h, w = ch * C, cw * C
    y, x = np.mgrid[0:h, 0:w]
    x, y = (x + 0.5) / w, 1 - (y + 0.5) / h  # x across, y up
    out = draw(x, y, h, w)
    if out.ndim == 1:
        out = np.ones((h, w, 3)) * out
    sheet[cy * C:cy * C + h, cx * C:cx * C + w] = out


def flat(a, b=None, fxy=(6, 6), k=0.6):
    a = col(a)
    b = col(b) if b else a * 0.8
    return lambda x, y, h, w: mix(a, b, noise(h, w, *fxy) * k)


cell("steel", lambda x, y, h, w: mix(col("8d9294"), col("c9cdcc"), 0.5 + 0.3 * np.sin(x * math.tau * 2) + 0.4 * (noise(h, w, 2, 40) - 0.5)))
cell("steel_dark", flat("5a5f61", "41474a"))
cell("rubber", lambda x, y, h, w: mix(col("15110f"), col("38302b"), ((np.sin(x * 60) > 0.2) & (np.sin(y * 60) > 0.2)) * 0.8))


def floats(glass_a, glass_b):
    def d(x, y, h, w):
        b = mix(col(glass_a), col(glass_b), y)
        b = mix(b, np.ones(3), np.exp(-(((x * 2 % 1) - 0.35) ** 2 / 0.012 + (y - 0.68) ** 2 / 0.012)) * 0.7)
        p, q = (x * 6 + y * 4) % 1, (x * 6 - y * 4) % 1
        n = np.minimum(np.abs(p - 0.5), np.abs(q - 0.5))
        rope = n < 0.085
        sh = n < 0.15
        b = mix(b, b * 0.45, sh)
        return np.where(rope[..., None], col("b8935a") * (0.7 + 0.4 * np.sin((x + y) * 160))[..., None] ** 1.0, b)
    return d


cell("float_blue", floats("14466e", "4fb0d6"))
cell("float_green", floats("1d5a30", "7cc67a"))
cell("float_red", floats("7a1410", "e0523c"))
cell("float_amber", floats("8a4a10", "f0b040"))


def lantern(x, y, h, w):
    g = np.exp(-((y - 0.5) / 0.36) ** 2)
    b = mix(col("d9822e"), col("ffe6a0"), g)
    p, q = (x * 5 + y * 3) % 1, (x * 5 - y * 3) % 1
    n = np.minimum(np.abs(p - 0.5), np.abs(q - 0.5))
    b = mix(b, col("6b3c14"), (n < 0.05) * 0.95)
    b = mix(b, col("6b3c14"), (np.abs(y - 0.5) < 0.02) * 0.95 + (np.abs(y - 0.12) < 0.03) + (np.abs(y - 0.88) < 0.03))
    return b


cell("lantern_globe", lantern)


def barrel(x, y, h, w):
    g = np.exp(-((y - 0.45) / 0.34) ** 2)
    b = mix(col("d07a28"), col("ffe49a"), g)
    k = x * 8 % 1
    b = mix(b, col("5e3512"), (np.abs(k - 0.5) < 0.07) * 1.0)
    d = np.minimum(np.abs((x * 8 + y * 2.0) % 1 - 0.5), np.abs((x * 8 - y * 2.0) % 1 - 0.5))
    b = mix(b, col("7a4a1c"), (d < 0.035) * 0.9)
    for yb in (0.06, 0.36, 0.66, 0.94):
        b = mix(b, col("5e3512"), np.abs(y - yb) < 0.035)
    return b


cell("lantern_barrel", barrel)
cell("puffer", lambda x, y, h, w: mix(mix(col("f7e3b0"), col("ffc96a"), np.exp(-((y - 0.4) / 0.3) ** 2)), col("a8763a"),
     np.clip((y - 0.62) * 3, 0, 1) * (0.4 + 0.6 * (noise(h, w, 9, 9) > 0.52))))
cell("puffer_eye", lambda x, y, h, w: mix(col("1a120c"), col("e8d8a8"), np.hypot(x - 0.5, y - 0.5) > 0.28))


def scallop(a, b):
    return lambda x, y, h, w: mix(mix(col(a), col(b), 0.5 + 0.5 * np.sin(y * 34)), col(a) * 0.6, np.abs(np.sin(x * math.pi * 9)) < 0.25)


cell("shell_pink", scallop("f0cdb0", "d98f78"))
cell("shell_cream", scallop("f2e6c8", "c9a878"))


def wheel(rind, flesh, pith="f3efc8"):
    def d(x, y, h, w):
        r = np.hypot(x - 0.5, y - 0.5) * 2
        a = np.arctan2(y - 0.5, x - 0.5)
        b = mix(col(flesh), col(flesh) * 1.15, noise(h, w, 12, 12))
        b = mix(b, col(pith), (np.abs((a / math.tau * 8) % 1 - 0.5) > 0.45) | (r > 0.8) | (r < 0.1))
        return mix(b, col(rind), r > 0.9)
    return d


cell("lime", wheel("2f7a24", "b5d65a"))
cell("orange", wheel("d96a12", "f7a636"))
cell("lime_skin", flat("3f8f2c", "2a6a1e"))
cell("pineapple", lambda x, y, h, w: mix(col("f0c33c"), col("c8871c"), (np.abs((x * 6 + y * 6) % 1 - 0.5) < 0.08) | (np.abs((x * 6 - y * 6) % 1 - 0.5) < 0.08)))
cell("cherry", flat("b3121e", "6b0a12"))
cell("mint", flat("4fa03c", "2a6b22", (14, 14), 1.0))
cell("ice", lambda x, y, h, w: mix(col("c9e6ee"), col("f5fcff"), noise(h, w, 14, 14) * 1.6 - 0.3))
cell("paper", flat("f3ead2", "e2d3ae", (3, 3)))


def parasol(a, b):
    return lambda x, y, h, w: mix(mix(col(a), col(b), (np.sin(x * math.tau * 8) > 0) * 0.9), col("fff4dc"), np.abs(y - 0.25) < 0.05)


cell("parasol_red", parasol("d8412f", "f2c04a"))
cell("parasol_teal", parasol("1f8f8a", "f0e0b0"))


def keys(x, y, h, w):
    b = np.ones((h, w, 3)) * col("4a2a16")
    kx, ky = x * 6 % 1, y * 5 % 1
    r = np.hypot(kx - 0.5, ky - 0.5)
    b = mix(b, col("caa048"), r < 0.42)
    shades = [col("efe6cc"), col("efe6cc"), col("b3372a"), col("2a7a72")]
    pick = (np.floor(x * 6) * 3 + np.floor(y * 5) * 7).astype(int) % 4
    return np.where((r < 0.32)[..., None], np.array(shades)[pick], b)


cell("till_keys", keys)
cell("till_window", lambda x, y, h, w: np.where((np.abs((x * 3) % 1 - 0.5) < 0.38)[..., None] & (np.abs(y - 0.5) < 0.32)[..., None], col("f4ecd2"), col("2a1a10")))


def fridge(x, y, h, w):
    b = mix(col("3a6f86"), col("d5f0f2"), 0.35 + 0.65 * (y * 2 % 1))
    cols = ["7a3a14", "2f6b34", "c9d6c8", "d9902c", "a3202a", "4a2410", "e6dfae"]
    yy_ = y * 2 % 1
    k = x * 7
    i = np.floor(k).astype(int) + np.floor(y * 2).astype(int) * 3
    f = k % 1
    body = (np.abs(f - 0.5) < 0.36) & (yy_ > 0.08) & (yy_ < 0.6)
    neck = (np.abs(f - 0.5) < 0.13) & (yy_ >= 0.6) & (yy_ < 0.84)
    c_ = np.array([col(q) for q in cols])[i % 7] * (0.75 + 0.5 * np.exp(-((f - 0.35) / 0.12) ** 2))[..., None]
    b = np.where((body | neck)[..., None], c_, b)
    lab = body & (yy_ > 0.24) & (yy_ < 0.44)
    b = np.where(lab[..., None], col("efe6cc"), b)
    return np.where((yy_ < 0.06)[..., None], col("8d9294"), b)


cell("fridge", fridge)


def panel(x, y, h, w):
    """Carved wood: a frame, a flower over leaves and lattice, cut light on dark."""
    X, Y = (x - 0.5) * 2, (y - 0.5) * 4  # Y runs -2..2
    sx = np.abs(X)
    d = np.zeros_like(X)
    for cy, s in ((1.15, 1), (-1.15, -1)):
        r, a = np.hypot(X, (Y - cy)), np.arctan2(Y - cy, X)
        d = np.maximum(d, (r < 0.62 * np.abs(np.cos(a * 2)) ** 0.5) & (r > 0.12))
        d = np.maximum(d, r < 0.08)
    r = np.hypot(X, Y)
    a = np.arctan2(Y, X)
    d = np.maximum(d, (r < 0.55) & ((r * 6 + np.abs(np.cos(a * 4)) * 1.2) % 1 > 0.5))
    leaf = (np.abs(((sx * 1.5 + np.abs(Y) * 0.9) * 3) % 1 - 0.5) < 0.24) & (sx > 0.35)
    d = np.maximum(d, leaf & (np.hypot(X, np.abs(Y) - 1.15) > 0.66) & (r > 0.62))
    frame = (sx > 0.86) | (np.abs(Y) > 1.84)
    groove = ((sx > 0.8) & (sx <= 0.86)) | ((np.abs(Y) > 1.77) & (np.abs(Y) <= 1.84))
    e = d.astype(float)
    lit = np.clip(e - np.roll(np.roll(e, 3, 0), -3, 1), -1, 1)
    b = mix(col("4a2814"), col("8f5a2e"), e * 0.85 + frame * 0.75)
    b = mix(b, col("d39a58"), np.clip(lit, 0, 1) * 0.7)
    b = mix(b, col("1f0e06"), np.clip(-lit, 0, 1) * 0.7 + groove * 0.8)
    return b * (0.85 + 0.3 * noise(h, w, 4, 40))[..., None]


cell("panel", panel)
cell("drum_skin", lambda x, y, h, w: mix(col("e6cf9c"), col("b98d50"), np.hypot(x - 0.5, y - 0.5) * 1.6))
cell("drum_side", lambda x, y, h, w: np.where(((np.abs((x * 10) % 1 - 0.5) * 2) < (1 - np.abs(y - 0.5) * 2))[..., None], col("7a2a1c"), col("d2a866")))
cell("towel", lambda x, y, h, w: mix(col("efe6d0"), col("b8402c"), (np.abs(y - 0.2) < 0.05) | (np.abs(y - 0.32) < 0.02)))
cell("black", flat("1a1512", "0c0908"))
cell("brass", flat("e0b25c", "8f5f28", (4, 20)))
cell("wood", flat("8a4f26", "4a2612", (3, 30), 1.0))
cell("straw_red", lambda x, y, h, w: mix(col("f6f0e0"), col("d8412f"), ((x + y * 6) % 0.5 < 0.25)))
save("bits", sheet)
