# The pictures for what is outside the portholes, painted like make_textures.py's.
#   blender -b --factory-startup --python tools/make_outside_textures.py
# sky_sunset, sky_storm, sky_reef (tile across; foot at the horizon, sky drum in build_outside.py), sea (red: ripples,
# green: foam; coloured by each scene), outside_bits (8 x 4 cells: rock, leaves, corals...), shaft (added light), rain_glass and
# rain_fall (added light, both tile).
import bpy, os, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "textures")
rng = np.random.default_rng(33)


def pnoise(h, w, fx0, fy0):
    f = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    out = np.real(np.fft.ifft2(f * np.exp(-((fx / fx0) ** 2 + (fy / fy0) ** 2))))
    out -= out.min()
    return out / out.max()


def even(n):
    """The same noise with its values spread evenly over 0..1."""
    r = np.empty(n.size)
    r[np.argsort(n.ravel())] = np.linspace(0, 1, n.size)
    return r.reshape(n.shape)


def col(h):
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


def ramp(t, stops):
    out = np.ones(t.shape + (3,)) * col(stops[0][1])
    for (a, _), (b, c) in zip(stops, stops[1:]):
        s = np.clip((t - a) / (b - a), 0, 1)
        out = mix(out, col(c), s * s * (3 - 2 * s))
    return out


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


H, W = 512, 1024
v = 1 - (np.arange(H) + 0.5)[:, None] / H * np.ones((1, W))   # 0 foot, 1 top; the horizon is at 0.12

# sunset: hot at the horizon, coral, mauve, blue; long lit clouds with violet undersides
sky = ramp(v, [(0.12, "ffcf6b"), (0.24, "ff9a52"), (0.42, "f0696a"), (0.62, "a4508c"), (0.8, "4c3a80"), (1.0, "1f2558")])
for fx, fy, at, wide, lit, dark, cut in ((7, 30, 0.36, 0.1, "ffd08a", "b4466a", 0.62), (9, 22, 0.6, 0.12, "ff9d86", "6a3a7a", 0.6),
                                        (12, 60, 0.22, 0.05, "fff0b0", "e0704e", 0.66)):
    n = even(pnoise(H, W, fx, fy) + 0.35 * pnoise(H, W, 40, 90))
    m = np.clip((n - cut) * 9, 0, 1) * np.exp(-((v - at) / wide) ** 2)
    edge = np.clip((n - np.roll(n, -7, axis=0)) * 9 + 0.45, 0, 1)   # lit from below, where the sun is
    sky = mix(sky, mix(np.ones((H, W, 3)) * col(dark), col(lit), edge), m * 0.9)
save("sky_sunset", sky)

# storm: slate cloud in heavy rolls, a pale cold gap at the horizon
sky = ramp(v, [(0.12, "5d7d86"), (0.2, "3d5866"), (0.4, "24384a"), (0.7, "172536"), (1.0, "0c1422")])
n = even(pnoise(H, W, 7, 11) + 0.45 * pnoise(H, W, 18, 26) + 0.2 * pnoise(H, W, 50, 60))
roll = np.clip((n - np.roll(n, 12, axis=0)) * 6 + 0.5, 0, 1)
body = np.clip((v - 0.16) / 0.1, 0, 1)
sky = mix(sky, col("0a111c"), np.clip((n - 0.45) * 2.2, 0, 1) * body * 0.75)
sky = mix(sky, col("56707e"), np.clip((roll - 0.62) * 2.6, 0, 1) * body * (0.55 - 0.3 * v))
save("sky_storm", sky)

# reef: deep blue at the foot, bright under the surface, with far reef heads in the haze
sky = ramp(v, [(0.0, "0a3570"), (0.14, "0f549e"), (0.28, "1b84cc"), (0.42, "52c0ec"), (0.6, "a4eaff"), (1.0, "e6fdff")])
sh = even(pnoise(H, W, 26, 60) + 0.5 * pnoise(H, W, 60, 120))
sky = mix(sky, col("effeff"), np.clip((sh - 0.72) * 6, 0, 1) * np.clip((v - 0.36) / 0.2, 0, 1) * 0.6)
x = np.arange(W) / W * math.tau
for amp, base, c, seed in ((0.07, 0.17, "1868ac", 1.0), (0.07, 0.1, "0d4c8c", 4.0)):
    hill = base + amp * (0.5 * np.sin(x * 3 + seed) + 0.3 * np.sin(x * 7 + seed * 2) + 0.12 * np.sin(x * 23) + 0.08 * np.sin(x * 41 + 1))
    sky = mix(sky, col(c), np.clip((hill[None, :] - v) * 60, 0, 1) * 0.8)
save("sky_reef", sky)

# sea: red = ripples (sharp bright crests over soft troughs), green = foam streaks
N = 512
a = np.abs(pnoise(N, N, 7, 14) - 0.5) + 0.5 * np.abs(pnoise(N, N, 16, 30) - 0.5)
r = 1 - even(a)
r = r ** 2.2 * 0.8 + 0.2 * even(pnoise(N, N, 5, 8))
f = np.clip((1 - even(np.abs(pnoise(N, N, 8, 10) - 0.5) + 0.4 * np.abs(pnoise(N, N, 26, 30) - 0.5)) - 0.8) * 6, 0, 1)
save("sea", np.stack([r, f, np.zeros((N, N))], -1))

# bits: 8 x 4 cells of 128, each a shade from dark at its foot to light at its top, with its own marks
C = 128
sheet = np.zeros((C * 4, C * 8, 3))
u = (np.arange(C) + 0.5)[None, :] / C * np.ones((C, 1))
w = 1 - (np.arange(C) + 0.5)[:, None] / C * np.ones((1, C))
dots = np.zeros((C, C))
for _ in range(90):
    cx, cy = rng.integers(0, C, 2)
    dx = np.minimum(np.abs(np.arange(C) - cx), C - np.abs(np.arange(C) - cx))[None, :]
    dy = np.minimum(np.abs(np.arange(C) - cy), C - np.abs(np.arange(C) - cy))[:, None]
    dots = np.maximum(dots, np.clip(1.6 - np.hypot(dx, dy) / 2.4, 0, 1))
maze = np.clip((np.abs(pnoise(C, C, 9, 9) - 0.5) * 14), 0, 1)
CELLS = [  # foot, top, marks, mark colour, how strongly
    ("3b2a3e", "9a5a52", "noise", "f2a060", 0.5),    # 0 island rock, sun on it
    ("1f3a34", "5d7a3c", "noise", "e2a94e", 0.35),   # 1 island green
    ("3a2624", "8a5a3a", "rings", "2a1a1c", 0.5),    # 2 palm trunk
    ("173428", "5a8a3e", "ribs", "d8b04e", 0.35),    # 3 palm leaf
    ("caa36a", "ffe2a6", "noise", "b98852", 0.3),    # 4 beach
    ("1a4a7a", "4d86a8", "noise", "7fb8c8", 0.35),   # 5 reef rock
    ("c2417e", "ff9cc0", "dots", "ffe0ea", 0.8),     # 6 pink branches
    ("7a3aa8", "d08cf0", "dots", "f4d8ff", 0.7),     # 7 violet branches
    ("d9622e", "ffb45e", "dots", "fff0c0", 0.7),     # 8 orange
    ("a8862e", "f6dc6a", "maze", "7a5a20", 0.7),     # 9 brain coral
    ("2f7a5a", "9adc7a", "ribs", "e0ffb0", 0.4),     # 10 weed
    ("b03a5a", "ff7a80", "ribs", "ffc8b8", 0.5),     # 11 fan
    ("4f9ab0", "bfe8e4", "noise", "ffffff", 0.3),    # 12 sand under water
    ("2a6ab8", "7ad0f4", "rings", "d0f8ff", 0.5),    # 13 blue sponge
    ("fff0b8", "fffbe6", "noise", "fff6cc", 0.3),    # 14 the sun
]
for i, (lo, hi, mark, mc, k) in enumerate(CELLS):
    c = mix(np.ones((C, C, 3)) * col(lo), col(hi), w)
    m = {"noise": np.clip((even(pnoise(C, C, 9, 9)) - 0.5) * 2, 0, 1), "rings": (np.sin(w * math.tau * 9) > 0.55) * 1.0,
         "ribs": np.clip(np.sin(u * math.tau * 5) * 1.5 - 0.4, 0, 1), "dots": dots, "maze": 1 - maze}[mark]
    c = mix(c, col(mc), m * k)
    y, x0 = divmod(i, 8)
    sheet[y * C:(y + 1) * C, x0 * C:(x0 + 1) * C] = c
save("outside_bits", sheet)

# a shaft of light: bright along its middle, gone at both edges and the foot
h, w2 = 256, 64
uu = (np.arange(w2) + 0.5)[None, :] / w2
vv = 1 - (np.arange(h) + 0.5)[:, None] / h
s = np.clip(np.sin(uu * math.pi), 0, 1) ** 1.6 * np.clip(vv, 0, 1) ** 0.9 * np.clip((1 - vv) * 6, 0, 1)
save("shaft", s[..., None] * col("d8f6ff"))

# rain on the glass: beads that hold still, and runs with a bright bead at the foot of each
N = 512
g = np.zeros((N, N))
yy, xx = np.mgrid[0:N, 0:N]


def bead(cx, cy, r, k, tail=0):
    global g
    dx = (xx - cx + N / 2) % N - N / 2
    dy = (yy - cy + N / 2) % N - N / 2
    d = np.hypot(dx, dy / 1.15) / r
    rim = np.clip(1 - np.abs(d - 0.72) * 3.2, 0, 1) * np.clip(0.55 + dy / r * 0.7, 0, 1)   # lit at its foot, as drops are
    hl = np.clip(1 - np.hypot(dx + r * 0.3, dy + r * 0.35) / (r * 0.3), 0, 1)
    g = np.maximum(g, k * np.maximum(rim, hl))
    if tail:
        t = np.clip(-dy / tail, 0, 1)
        g = np.maximum(g, k * 0.5 * (dy < 0) * (t < 1) * (1 - t) * np.clip(1.3 - np.abs(dx + 2 * np.sin(yy / 17.0)) / (r * 0.38), 0, 1))


for _ in range(46):
    bead(*rng.integers(0, N, 2), rng.uniform(5, 11), rng.uniform(0.35, 0.8))
for _ in range(15):
    bead(*rng.integers(0, N, 2), rng.uniform(9, 15), 1.0, rng.uniform(90, 230))
save("rain_glass", g[..., None] * col("cfe6f2"))

# a plain round glow: the sun's haze, lightning in the cloud, daylight on the floor under a porthole
q = np.hypot(*np.meshgrid(np.linspace(-1, 1, 128), np.linspace(-1, 1, 128)))
save("halo", np.repeat((np.clip(1 - q, 0, 1) ** 1.7)[..., None], 3, -1))

# falling rain: thin slanting streaks of many lengths
g = np.zeros((512, 256))
for _ in range(150):
    cx, cy, ln, k = rng.integers(0, 256), rng.integers(0, 512), rng.integers(40, 150), rng.uniform(0.25, 1)
    for i in range(ln):
        t = i / ln
        g[(cy + i) % 512, (cx + int(i * 0.0)) % 256] = max(g[(cy + i) % 512, cx % 256], k * math.sin(t * math.pi) ** 0.7)
g = np.maximum(g, 0.45 * np.roll(g, 1, axis=1))
save("rain_fall", g[..., None] * col("bcd6e6"))
