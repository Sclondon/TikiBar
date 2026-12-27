# Paints the bar's tiling pictures into textures/ (every colour of the bar lives in these, not in shaders).
#   blender -b --factory-startup --python tools/make_textures.py
# Each picture tiles both ways (noise made periodic through the FFT). 512 px squares.
import bpy, os, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "textures")
os.makedirs(OUT, exist_ok=True)
N = 512
rng = np.random.default_rng(7)


def pnoise(size, freq, h=None, w=None):
    """Periodic smooth noise in 0..1: white noise kept below `freq` cycles across the tile."""
    h = h or size
    w = w or size
    a = rng.standard_normal((h, w))
    f = np.fft.fft2(a)
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    if isinstance(freq, tuple):
        r = np.sqrt((fx / freq[0]) ** 2 + (fy / freq[1]) ** 2)
    else:
        r = np.sqrt(fx ** 2 + fy ** 2) / freq
    f *= np.exp(-r * r)
    out = np.real(np.fft.ifft2(f))
    out -= out.min()
    out /= max(out.max(), 1e-9)
    return out


def col(hexs):
    hexs = hexs.lstrip("#")
    return np.array([int(hexs[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


def save(name, rgb):
    """rgb: (N, N, 3) sRGB floats, row 0 at the TOP of the picture."""
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(rgba[::-1].ravel())  # Blender stores rows bottom-up
    img.filepath_raw = os.path.join(OUT, name + ".png")
    img.file_format = "PNG"
    img.save()
    print("WROTE", img.filepath_raw)


yy, xx = np.mgrid[0:N, 0:N] / N  # yy down the picture (v), xx across (u)

# Bamboo: u goes round the pole, v along it; one node ring per tile, at v = 0 (the build puts a bulge there).
streak = pnoise(N, (40, 1.5))
blot = pnoise(N, 6)
base = mix(col("c99a4e"), col("e6c27a"), streak * 0.8 + blot * 0.3)
base = mix(base, col("8f6a35"), (pnoise(N, (90, 3)) > 0.78) * 0.35)
d = np.minimum(yy, 1 - yy)  # distance to the node line
ring = np.exp(-(d / 0.012) ** 2)
halo = np.exp(-(d / 0.05) ** 2)
base = mix(base, col("f0d79a"), halo * 0.35)
base = mix(base, col("5e3d1c"), ring * 0.9)
save("bamboo", base)

# Thatch (dried palm / grass): strands along v, light and dark, ragged.
s1 = pnoise(N, (110, 2.5))
s2 = pnoise(N, (45, 1.2))
th = mix(col("8a6a35"), col("d7b56e"), s1 * 1.1 - 0.15)
th = mix(th, col("b48a4a"), s2 * 0.5)
gaps = (pnoise(N, (160, 4)) < 0.25)
th = mix(th, col("3d2a14"), gaps * 0.7)
th *= (0.85 + 0.25 * pnoise(N, 5))[..., None]
save("thatch", th)

# Floor planks: four boards across the tile (along u), wood grain, dark seams, a butt joint per board.
grain = pnoise(N, (2, 60))
wave = np.sin((yy * 4 % 1) * 6 + grain * 9) * 0.5 + 0.5
pl = mix(col("6b4325"), col("9a6a3f"), grain * 0.7 + wave * 0.25)
board = np.floor(yy * 4)
tone = (np.sin(board * 12.9898) * 43758.5453) % 1
pl *= (0.82 + 0.3 * tone)[..., None]
seam = np.minimum(yy * 4 % 1, 1 - yy * 4 % 1)
pl = mix(pl, col("2a170b"), np.exp(-(seam / 0.018) ** 2))
butt = np.abs(((xx + tone * 0.7) % 1) - 0.5)
pl = mix(pl, col("2a170b"), (butt < 0.004) * 0.9)
save("planks", pl)

# Woven mat (lauhala): strips over and under, 8 each way, each strip shaded round and slightly different.
k = 8
cu = xx * k
cv = yy * k
iu, iv = np.floor(cu), np.floor(cv)
fu, fv = cu - iu, cv - iv
over = ((iu + iv) % 2) == 0
across = np.where(over, fv, fu)  # across the strip on top
shade = np.sin(across * math.pi) ** 0.6
strip_id = np.where(over, iv, iu)
vary = (np.sin(strip_id * 7.31 + over * 3.1) * 0.5 + 0.5)
fib = pnoise(N, (70, 70))
wm = mix(col("6e5233"), col("a8885e"), vary * 0.6 + fib * 0.3)
wm *= (0.45 + 0.6 * shade)[..., None]
save("weave", wm)

# Carved dark wood (tiki posts, bar top): wavy grain along v, darker figure.
g = pnoise(N, (3, 25))
wv = np.sin(xx * 40 + g * 14 + pnoise(N, 4) * 6) * 0.5 + 0.5
cw = mix(col("3a2112"), col("7a4a28"), wv * 0.55 + g * 0.45)
cw = mix(cw, col("a8703d"), (pnoise(N, (6, 60)) > 0.8) * 0.25)
save("carved", cw)

# Koa bar top: warmer, glossy-looking reddish wood with long grain.
g = pnoise(N, (2, 30))
wv = np.sin(yy * 30 + g * 12) * 0.5 + 0.5
kb = mix(col("6e3518"), col("b5632d"), wv * 0.5 + g * 0.5)
kb = mix(kb, col("d98a4a"), (pnoise(N, (80, 2)) > 0.82) * 0.3)
save("koa", kb)

# Tiki mug glaze: drippy teal over brown clay, speckled.
drip = pnoise(N, (30, 3))
tm = mix(col("1d6f6a"), col("3fb0a0"), pnoise(N, 10))
tm = mix(tm, col("5a3a22"), (drip + (1 - yy) * 0.0 > 0.72) * 0.85)
tm = mix(tm, col("e8f4ea"), (rng.random((N, N)) > 0.992) * 0.6)
save("glaze", tm)

# Coconut shell: hairy brown fibres.
f1 = pnoise(N, (90, 8))
cn = mix(col("3b2413"), col("8a5a30"), f1 * 1.2 - 0.1)
cn = mix(cn, col("b98a55"), (pnoise(N, (200, 10)) > 0.8) * 0.4)
save("coconut", cn)

# Rope / lashing: twisted strands on the diagonal.
tw = np.sin((xx * 6 + yy * 12) * math.tau) * 0.5 + 0.5
rp = mix(col("6e5432"), col("d2b07a"), tw * 0.8 + pnoise(N, 40) * 0.3)
save("rope", rp)

# Back of the shelves: dark tapa cloth with a printed pattern of triangles and bars.
bg = mix(col("2d170c"), col("4a2814"), pnoise(N, 12))
ty = (yy * 4) % 1
tx = (xx * 8) % 1
tri = (np.abs(tx - 0.5) * 2 < ty) & (ty < 0.5)
bar = (np.abs(ty - 0.75) < 0.05)
dots = ((tx - 0.5) ** 2 + (ty - 0.88) ** 2 < 0.006)
tapa = mix(bg, col("b07a45"), (tri | bar | dots) * 0.8)
save("tapa", tapa)
