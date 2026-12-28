# Small painting helpers for the picture scripts (numpy only): soft-edged shapes, noise, juice cells, saving a sheet.
# Shapes are distances: below 0 is inside. `over` lays a colour on where the distance is below 0, with a soft edge.
import math, os
import numpy as np

rng = np.random.default_rng(71)


def col(h):
    if not isinstance(h, str):
        return np.asarray(h, dtype=float)
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def mix(a, b, t):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if isinstance(t, np.ndarray):
        t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def over(img, dist, colour, soft, strength=1.0):
    m = np.clip(0.5 - dist / soft, 0, 1) * strength
    img[:] = mix(img, col(colour) if not isinstance(colour, np.ndarray) else colour, m)


def noise(h, w, fx, fy=None):
    """Even cloudy noise 0..1, about fx ups and downs across; it repeats at the edges."""
    fy = fy or fx
    f = np.fft.fft2(rng.standard_normal((h, w)))
    ky, kx = np.fft.fftfreq(h)[:, None] * h, np.fft.fftfreq(w)[None, :] * w
    out = np.real(np.fft.ifft2(f * np.exp(-((kx / fx) ** 2 + (ky / fy) ** 2))))
    lo, hi = np.percentile(out, (1, 99))
    return np.clip((out - lo) / max(hi - lo, 1e-9), 0, 1)


def cells(x, y, wrap=None, seed=3):
    """Jittered cells one unit apart: (nearest distance, second nearest, a random number 0..1 for each cell)."""
    r = np.random.default_rng(seed)
    jx, jy, jv = (r.random((64, 64)) for _ in range(3))
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    d1 = np.full(x.shape, 9.0)
    d2 = np.full(x.shape, 9.0)
    val = np.zeros(x.shape)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cx, cy = ix + ox, iy + oy
            kx = (cx % wrap if wrap else cx) % 64
            ky = cy % 64
            d = np.hypot(cx + 0.15 + 0.7 * jx[ky, kx] - x, cy + 0.15 + 0.7 * jy[ky, kx] - y)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            val = np.where(near, jv[ky, kx], val)
            d1 = np.where(near, d, d1)
    return d1, d2, val


def grid(w, h):
    """x across, y up, both 0..1."""
    yy, xx = np.mgrid[0:h, 0:w]
    return (xx + 0.5) / w, 1 - (yy + 0.5) / h


def shrink(a, k=2):
    h, w = a.shape[:2]
    return a.reshape(h // k, k, w // k, k, -1).mean(axis=(1, 3))


def save(path, rgb, alpha=None):
    import bpy
    h, w = rgb.shape[:2]
    im = bpy.data.images.new("out", w, h, alpha=alpha is not None)
    a = np.ones((h, w, 4), dtype=np.float32)
    a[..., :3] = np.clip(rgb[..., :3], 0, 1)
    if alpha is not None:
        a[..., 3] = np.clip(alpha, 0, 1)
    im.pixels.foreach_set(a[::-1].ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    print("WROTE", path)


def load(path):
    import bpy
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].copy()
