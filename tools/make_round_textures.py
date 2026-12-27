# Two more pictures for the round bar, painted like make_textures.py's.
#   blender -b --factory-startup --python tools/make_round_textures.py
# textures/brass.png (tiles, porthole rims and trims) and textures/view_dusk_sea.png (the all-round picture of the sea
# outside the portholes: across = once round, the horizon a third of the way up).
import bpy, os, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "textures")
rng = np.random.default_rng(21)


def pnoise(h, w, fx0, fy0):
    f = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    r = (fx / fx0) ** 2 + (fy / fy0) ** 2
    out = np.real(np.fft.ifft2(f * np.exp(-r)))
    out -= out.min()
    return out / out.max()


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
    print("WROTE", im.filepath_raw)


# brass: worn gold with fine brushed lines and brown tarnish in patches
N = 256
b = mix(col("a87430"), col("e3b560"), pnoise(N, N, 60, 3) * 0.7 + pnoise(N, N, 5, 5) * 0.25)
b = mix(b, col("5a3b1c"), (pnoise(N, N, 7, 7) - 0.7) * 1.6)
save("brass", b)

# dusk sea, 2048 x 512: rows from the top
H, W = 512, 2048
v = 1 - (np.arange(H) + 0.5)[:, None] / H * np.ones((1, W))  # 0 foot .. 1 top
HZ = 0.36
up = (v - HZ) / (1 - HZ)
sky = mix(col("f4a261"), col("d9627a"), up / 0.22)
sky = mix(sky, col("6b4a8e"), (up - 0.18) / 0.3)
sky = mix(sky, col("1c2450"), (up - 0.42) / 0.5)
cl = pnoise(H, W, 14, 26)
band = np.exp(-((up - 0.3) / 0.2) ** 2)
sky = mix(sky, col("ffc59a"), np.clip((cl - 0.55) * 5, 0, 1) * band * 0.6)
sky = mix(sky, col("4a3568"), np.clip((pnoise(H, W, 10, 34) - 0.6) * 5, 0, 1) * band * 0.55)
stars = (rng.random((H, W)) > 0.9985) & (up > 0.5)
sky[stars] = col("fff3d6")
sea = mix(col("e58a6a"), col("2f6f86"), (HZ - v) / 0.09)
sea = mix(sea, col("0f2c44"), (HZ - v - 0.06) / 0.28)
rip = pnoise(H, W, 45, 150)
sea = mix(sea, col("ffcf9a"), np.clip((rip - 0.62) * 6, 0, 1) * np.exp(-(HZ - v) / 0.14) * 0.7)
img = np.where((v > HZ)[..., None], sky, sea)
# far islands along the horizon, periodic so the picture joins up behind
x = np.arange(W) / W * math.tau
hill = np.maximum(0, 0.05 * np.sin(x * 3 + 1.0) + 0.028 * np.sin(x * 7 + 2) + 0.012 * np.sin(x * 19) - 0.012)
img = np.where(((v > HZ) & (v < HZ + hill[None, :]))[..., None], col("3a3560") * (0.9 + 0.3 * (v - HZ)[..., None] / 0.06), img)
save("view_dusk_sea", img)
