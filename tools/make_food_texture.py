# Paints textures/food.png: every fruit, leaf and spice of the garnishes and the bar's working side (cells in food_sheet.py).
#   blender -b --factory-startup --python tools/make_food_texture.py [-- <cell> <cell> ...]   (only those cells again)
# The bottle cells are left as they are: tools/bake_bottles.py fills those.
import os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paint_kit import *
from food_sheet import CELLS, GX, GY

PATH = os.path.join(os.path.dirname(HERE), "textures", "food.png")
U = 128
sheet = np.zeros((GY * U, GX * U, 3)) + 0.3
if os.path.exists(PATH):
    old = load(PATH)[..., :3].astype(float)
    sheet = old if old.shape == sheet.shape else sheet
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PICS = {}


def cell(name):
    def go(f):
        PICS[name] = f
        return f
    return go


# ---------------------------------------------------------------- citrus

FRUIT = {  # flesh deep, flesh light, thin skins between, pith, rind, rind dark, segments, pith's inner edge, rind's inner edge
    "lime": ("7fb01f", "d6ec7c", "eef5c4", "f1f3cf", "4c8f24", "2c661a", 10, 0.885, 0.95),
    "lemon": ("e2b81e", "fdee92", "fffbdc", "fffbe6", "fbd72a", "e6ae14", 9, 0.83, 0.94),
    "orange": ("e8790c", "ffc04e", "ffe9bd", "fff0d6", "f28a14", "cf5e08", 11, 0.85, 0.935),
    "grapefruit": ("d9443c", "ff9c80", "ffdccb", "fff0dc", "f5b545", "e08a2a", 12, 0.82, 0.94),
}


def juice(x, y, deep, light, seed, along, across):
    """Juice sacs: long drops lying along x (away from the middle), lit through."""
    d1, d2, v = cells(x * along + 0.35 * np.sin(y * across * 1.7), y * across, seed=seed)
    wall = ss(0.0, 0.17, d2 - d1)
    body = mix(col(deep), col(light), 0.25 + 0.5 * v + 0.25 * noise(*x.shape, 7))
    body = mix(mix(col(light), 1.0, 0.35) * np.ones(x.shape + (3,)), body, 0.35 + 0.65 * wall)
    return mix(body, 1.0, np.clip(1 - d1 / 0.2, 0, 1) * 0.35 * (v > 0.45))  # a wet glint in some


def wheel(kind, squeezed=False):
    deep, light, skin, pith, rind, rind_d, n, r_in, r_out = FRUIT[kind]

    def d(X, Y):
        h, w = X.shape
        x, y = X * 2 - 1, Y * 2 - 1
        r, a = np.hypot(x, y) * 1.015, np.arctan2(y, x)
        r = r * (1 + 0.012 * np.sin(a * 3 + 1) + 0.008 * np.sin(a * 5))
        g = np.random.default_rng(len(kind) * 7)
        edges = np.sort((np.arange(n) + g.uniform(-0.13, 0.13, n)) / n * math.tau)
        aa = (a + 0.3 + 0.03 * np.sin(r * 9)) % math.tau
        i = np.searchsorted(edges, aa.ravel()).reshape(aa.shape)
        lo = np.where(i == 0, edges[-1] - math.tau, edges[np.clip(i - 1, 0, n - 1)])
        hi = np.where(i == n, edges[0] + math.tau, edges[np.clip(i, 0, n - 1)])
        side = np.minimum(aa - lo, hi - aa) * r                     # how far from the nearest skin between segments
        half = (hi - lo) / 2
        t = (aa - (lo + hi) / 2)                                    # round the segment, 0 its middle
        img = np.ones((h, w, 3)) * col(pith)
        img *= (0.93 + 0.09 * noise(h, w, 16))[..., None]
        flesh = juice(r + (i % 7) * 3.1, t * (r + 0.25) + i * 2.3, deep, light, 5 + n, 7.5, 13)
        flesh = mix(flesh, col(deep), 0.45 * ss(0.5, 0.1, r) + 0.25 * ss(0.10, 0.02, side))
        flesh = mix(flesh, mix(col(light), 1.0, 0.25), 0.4 * ss(0.62, 0.8, r / r_in))   # light comes through nearer the rind
        # a segment: inside its two skins, rounded at the outer corners, starting off the middle
        corner = 0.10
        q1, q2 = np.maximum(corner - (side - 0.018), 0), np.maximum(corner - (r_in - r), 0)
        dist = np.maximum(np.hypot(q1, q2) - corner, np.maximum(0.018 - side, 0.1 - r))
        if squeezed:   # the juice is out: torn skins standing in a hollow
            hollow = mix(col(pith) * np.array([0.80, 0.84, 0.62]), mix(col(light), col(pith), 0.35), 0.5 + 0.5 * noise(h, w, 9))
            hollow = mix(hollow, col(deep) * 1.05, 0.5 * (noise(h, w, 22) > 0.6))
            streak = np.abs(np.sin(aa * n * 2.5 + 3 * noise(h, w, 5))) ** 6
            flesh = mix(hollow, col(skin), 0.6 * streak)
            flesh = mix(flesh, col(deep) * 0.7, 0.5 * ss(0.5, 0.05, r))
        over(img, dist, flesh, 0.02)
        img[:] = mix(img, col(skin), 0.5 * np.clip(1 - np.abs(dist - 0.004) / 0.014, 0, 1))
        over(img, r - 0.055 - 0.02 * np.sin(a * n), mix(col(pith), col(light), 0.25), 0.02)
        img[:] = mix(img, mix(col(pith), col(light), 0.55), 0.5 * ss(r_in + 0.03, r_out, r))
        ring = col(rind) * (0.9 + 0.2 * noise(h, w, 40))[..., None]
        over(img, r_out - r, ring, 0.02)
        img[:] = mix(img, col(rind_d), ss(0.975, 1.0, r) * 0.8)
        return img
    return d


for k in FRUIT:
    PICS[k + "_face"] = wheel(k)
PICS["lime_shell"] = wheel("lime", True)


def skin(kind):
    """Rind all round the fruit (left to right) from its far end (bottom) to its stem (top): oil dimples, a scar at each end."""
    deep, light, sk, pith, rind, rind_d, *_ = FRUIT[kind]

    def d(X, Y):
        h, w = X.shape
        k = {"lime": 30, "lemon": 24, "orange": 34, "grapefruit": 36}[kind]
        d1, d2, v = cells(X * k, Y * k * 0.62, wrap=k, seed=9)
        base = mix(col(rind), col(rind_d), 0.55 * noise(h, w, 3, 2) + 0.2 * noise(h, w, 9))
        if kind == "lime":
            base = mix(base, col("a9c23a"), 0.55 * ss(0.72, 0.95, noise(h, w, 2.5, 2)))
        if kind == "grapefruit":
            base = mix(base, col("ee7a4c"), 0.6 * ss(0.55, 0.95, noise(h, w, 2, 1.5)))
        base = base * (1.02 - 0.075 * ss(0.42, 0.1, d1))[..., None]
        base = mix(base, 1.0, 0.10 * np.clip(1 - np.abs(d1 - 0.42) / 0.12, 0, 1) * (v > 0.3))
        base = mix(base, col(rind_d) * 0.8, 0.6 * ss(0.12, 0.0, Y) + 0.5 * ss(0.9, 0.99, Y))
        return mix(base, col("7d8a48"), ss(0.965, 0.985, Y) * 0.9)
    return d


for k in FRUIT:
    PICS[k + "_skin"] = skin(k)


def long_cut(kind):
    """The side of a wedge: x along the fruit, y from its middle line (bottom) out to the rind (top)."""
    deep, light, sk, pith, rind, rind_d, *_ = FRUIT[kind]

    def d(X, Y):
        h, w = X.shape
        x = X * 2 - 1
        r = np.sqrt(np.clip(np.abs(x) ** 2.0 + (Y * 0.985) ** 2, 0, None))
        img = np.ones((h, w, 3)) * col(pith)
        a = np.arctan2(Y + 0.35, x)                                # the sacs fan out from the middle line
        rr = np.hypot(x, Y + 0.35)
        flesh = juice(rr, a * 0.62, deep, light, 23, 6.5, 14)
        flesh = mix(flesh, col(deep), 0.35 * ss(0.35, 0.0, Y))
        flesh = mix(flesh, mix(col(light), 1.0, 0.25), 0.35 * ss(0.55, 0.85, r))
        lim = 0.86 if kind != "lime" else 0.9
        over(img, np.maximum(r - lim, 0.035 - Y), flesh, 0.03)
        img[:] = mix(img, col(sk), 0.6 * np.clip(1 - np.abs(np.maximum(r - lim, 0.035 - Y)) / 0.02, 0, 1))
        over(img, 0.955 - r, col(rind), 0.02)
        return mix(img, col(rind_d), ss(0.985, 1.0, r) * 0.7)
    return d


for k in ("lime", "lemon", "grapefruit"):
    PICS[k + "_long"] = long_cut(k)


# ---------------------------------------------------------------- cucumber

@cell("cucumber_face")
def _(X, Y):
    h, w = X.shape
    x, y = X * 2 - 1, Y * 2 - 1
    r, a = np.hypot(x, y) * 1.01, np.arctan2(y, x)
    img = mix(col("cfe3a0"), col("eef5d2"), noise(h, w, 10)) * np.ones((h, w, 3))
    img = mix(img, col("b9d67e"), 0.7 * ss(0.62, 0.9, r))
    three = np.abs(np.sin(a * 1.5 + 0.4))
    img = mix(img, col("dcebb0"), 0.6 * (r < 0.6))
    img = mix(img, col("f6fae4"), 0.8 * np.clip(1 - np.abs(three) / 0.10, 0, 1) * (r < 0.62))
    img = mix(img, col("f4f9df"), 0.5 * np.clip(1 - np.abs(r - 0.61) / 0.04, 0, 1))
    img = mix(img, col("a9c970"), 0.4 * (np.abs(np.sin(a * 24)) ** 8) * ss(0.62, 0.7, r))
    for s in range(30):                                             # seeds in three groups, each a pale drop in a wet hollow
        t = (s % 10) / 9 - 0.5
        aa = math.tau / 3 * (s // 10) + 0.78 + t * 1.55
        rr = 0.46 - 0.17 * ((s % 10) % 2) - 0.05 * abs(t)
        cx, cy = math.cos(aa) * rr, math.sin(aa) * rr
        u = (x - cx) * math.cos(aa) + (y - cy) * math.sin(aa)
        v = -(x - cx) * math.sin(aa) + (y - cy) * math.cos(aa)
        dd = np.hypot(u / 0.085, v / (0.036 * (1 - 0.5 * u / 0.085).clip(0.4, 1.4)))
        over(img, (dd - 1.35) * 0.05, col("a8c86c"), 0.03, 0.7)
        over(img, (dd - 1) * 0.05, col("f7f5dc"), 0.02)
        over(img, (dd - 0.55) * 0.05, col("e6e4b8"), 0.03, 0.7)
    over(img, 0.925 - r, col("5d8f34"), 0.03)
    return mix(img, col("1f4d1c"), ss(0.95, 0.985, r))


@cell("cucumber_skin")
def _(X, Y):
    h, w = X.shape
    s = 0.5 + 0.5 * np.sin(X * math.tau * 9 + 1.5 * noise(h, w, 2, 1))
    b = mix(col("1d4a1e"), col("4f8a34"), s * 0.7 + 0.3 * noise(h, w, 20, 3))
    return mix(b, col("b9d08a"), 0.6 * ss(0.86, 1.0, noise(h, w, 30)))


@cell("cucumber_long")
def _(X, Y):   # a ribbon cut lengthways: skin at both edges, seeds down the middle
    h, w = X.shape
    x = np.abs(X * 2 - 1)
    b = mix(col("e9f3cd"), col("c3dc92"), ss(0.3, 0.9, x) * 0.8 + 0.25 * noise(h, w, 3, 14))
    d1, d2, v = cells(X * 4.2, Y * 9, seed=8)
    b = mix(b, col("a9c86e"), 0.6 * ss(0.36, 0.26, d1) * (x < 0.55))
    b = mix(b, col("f8f6de"), ss(0.27, 0.2, d1) * (x < 0.55))
    return mix(b, col("2c6323"), ss(0.84, 0.9, x))


# ---------------------------------------------------------------- pineapple

@cell("pine_flesh")
def _(X, Y):
    """A whole slice seen flat (a wedge takes its piece): core in the middle, fibres running out, eyes' hollows at the rim."""
    h, w = X.shape
    x, y = X * 2 - 1, Y * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    fib = noise(h, w, 26)
    b = np.zeros((h, w, 3))
    streak = 0
    for turns, share in ((60, 0.5), (60 * 2, 0.5)):                 # bundles of fibres from the core out, and finer ones in them
        d1, d2, v = cells(a / math.tau * 60 * (turns / 60), r * 3.2 + 3 * noise(h, w, 6), wrap=60, seed=12 + turns)
        streak = streak + share * (0.65 * v + 0.35 * ss(0.0, 0.3, d2 - d1))
    b = mix(col("e39a10"), col("fff3a0"), 0.5 + 1.5 * (streak - 0.52) + 0.3 * (fib - 0.5))
    b = mix(b, col("fbd23c"), 0.45 * ss(0.45, 0.75, r))
    b = mix(b, col("fdf0b0"), 0.8 * ss(0.3, 0.17, r))
    b = mix(b, col("d99a14"), 0.6 * np.clip(1 - np.abs(r - 0.27) / 0.03, 0, 1))
    eye = np.abs((a / math.tau * 14) % 1 - 0.5)
    b = mix(b, col("a8640e"), 0.75 * ss(0.17, 0.05, eye) * ss(0.78, 0.86, r))
    b = mix(b, col("e8c24a"), 0.7 * ss(0.86, 0.93, r))
    return mix(b, col("7a5a1c"), ss(0.955, 0.985, r))


@cell("pine_skin")
def _(X, Y):
    h, w = X.shape
    n, m = 9, 5   # eyes round and up; every other row shifted by half
    u, v = X * n, Y * m
    ax, ay = u % 1 - 0.5, v % 1 - 0.5                               # two grids, one in the other's gaps
    bx, by = (u + 0.5) % 1 - 0.5, (v + 0.5) % 1 - 0.5
    first = np.abs(ax) + np.abs(ay) * 0.9 < np.abs(bx) + np.abs(by) * 0.9
    fx, fy = np.where(first, ax, bx), np.where(first, ay, by)
    row = np.where(first, np.floor(v), np.floor(v + 0.5) + 20)
    u = np.where(first, u, u + 0.5)
    d = np.abs(fx) + np.abs(fy) * 0.9                               # a scale with soft corners
    fx, fy = fx * 1.25, fy * 1.25
    grain = noise(h, w, 50, 24)
    rnd_ = np.sin(np.floor(u) * 12.9 + row * 78.2) * 0.5 + 0.5
    b = mix(col("c98f24"), col("7f8a2e"), 0.35 + 0.5 * rnd_ * noise(h, w, 4))
    b = mix(b, col("e9b540"), ss(0.46, 0.18, d) * 0.65)
    b = mix(b, col("4c3412"), ss(0.38, 0.47, d))
    b = b * (0.82 + 0.33 * grain)[..., None]
    tip = np.hypot(fx * 1.0, (fy + 0.02) * 1.7)
    over(b, tip - 0.17, col("8a5a22"), 0.06)
    over(b, np.maximum(np.abs(fx) - 0.05 * (1 - (fy - 0.0) * 2.4), np.abs(fy - 0.14) - 0.2), col("d8bd84"), 0.04)   # the dry little leaf
    return b


@cell("pine_leaf")
def _(X, Y):
    h, w = X.shape
    x = X * 2 - 1
    b = mix(col("2f6b34"), col("7fae52"), 0.5 + 0.5 * np.cos(x * 2.4) - 0.3 * Y)
    b = b * (0.82 + 0.3 * noise(h, w, 22, 2))[..., None]
    b = mix(b, col("cfe0a0"), 0.45 * np.clip(1 - np.abs(x) / 0.12, 0, 1))
    b = mix(b, col("d8cf8e"), 0.8 * ss(0.16, 0.0, Y))
    b = mix(b, col("a8763a"), 0.7 * ss(0.9, 1.0, Y))
    return mix(b, col("c8d29a"), 0.7 * ss(0.88, 0.97, np.abs(x)))


# ---------------------------------------------------------------- leaves and flowers

@cell("mint_leaf")
def _(X, Y):
    """The whole leaf from its stalk (bottom) to its tip (top), midrib up the middle; it is cut out by the model's shape."""
    h, w = X.shape
    x = X * 2 - 1
    ax = np.abs(x)
    b = mix(col("2f8038"), col("6cbf4c"), 0.35 + 0.3 * noise(h, w, 5) + 0.3 * Y)
    k = 6.5
    ph = Y * k - ax * 2.3 - 0.35 * ax * ax * 2                     # side veins: leave the midrib and bend up to the edge
    f = np.abs((ph % 1) - 0.5) * 2                                  # 1 on a vein, 0 between
    b = b * (0.72 + 0.42 * np.sin(np.clip(1 - f, 0, 1) * math.pi / 2) ** 0.7)[..., None]   # puffed up between the veins
    b = mix(b, col("b6de8a"), 0.85 * ss(0.84, 0.99, f) * (1 - 0.35 * ax))
    d1, d2, v = cells(X * 26, Y * 34, seed=31)                       # the fine net
    b = mix(b, col("9ed072"), 0.28 * ss(0.12, 0.0, d2 - d1))
    b = mix(b, col("1f5f2c"), 0.45 * ss(0.0, 0.10, ax) * ss(0.22, 0.08, ax))
    b = mix(b, col("d0ecab"), 0.95 * ss(0.05, 0.02, ax * (1.6 - Y * 0.0) / (1.35 - Y)))
    return mix(b, col("2a6f30"), 0.35 * ss(0.75, 1.0, ax))


@cell("orchid_petal")
def _(X, Y):
    h, w = X.shape
    x = X * 2 - 1
    ax = np.abs(x)
    b = mix(col("fdf6fb"), col("c65aa8"), ss(0.15, 1.0, Y) * 0.75 + 0.25 * ss(0.5, 1.0, ax))
    fan = np.abs(np.sin((x / (0.35 + 0.65 * np.sin(np.clip(Y, 0.02, 1) * 2.2))) * 11 + 0.6 * noise(h, w, 3)))
    b = mix(b, col("9a2f86"), 0.5 * ss(0.35, 0.0, fan) * ss(0.02, 0.35, Y))
    b = mix(b, 1.0, 0.28 * noise(h, w, 8, 4))
    b = mix(b, col("fff7f0"), 0.6 * np.clip(1 - ax / 0.1, 0, 1) * (1 - Y))
    return mix(b, col("f0b8dd"), 0.5 * ss(0.8, 1.0, ax))


@cell("orchid_lip")
def _(X, Y):
    h, w = X.shape
    x = X * 2 - 1
    b = mix(col("7e1a6c"), col("c23a96"), ss(0.2, 1.0, Y) + 0.3 * (noise(h, w, 6) - 0.5))
    fan = np.abs(np.sin(x * 13 / (0.5 + Y)))
    b = mix(b, col("4d0f48"), 0.6 * ss(0.4, 0.0, fan))
    b = mix(b, col("f7d23c"), ss(0.34, 0.12, np.hypot(x * 0.8, (Y - 0.18) * 1.7)))
    return mix(b, col("f3a9d6"), 0.6 * ss(0.82, 1.0, np.maximum(np.abs(x), Y)))


# ---------------------------------------------------------------- spices and small things

@cell("cinnamon_bark")
def _(X, Y):
    h, w = X.shape
    b = mix(col("7a3f1c"), col("b86f38"), noise(h, w, 34, 3))
    b = mix(b, col("d99a5e"), 0.5 * ss(0.7, 1.0, noise(h, w, 60, 5)))
    b = mix(b, col("4e240e"), 0.7 * ss(0.78, 1.0, noise(h, w, 26, 2)))
    return b * (0.9 + 0.2 * noise(h, w, 5))[..., None]


@cell("bean")
def _(X, Y):   # the flat side fills the middle, crease up it
    h, w = X.shape
    x, y = X * 2 - 1, Y * 2 - 1
    b = mix(col("3a1c0e"), col("6b3a1e"), 0.6 * noise(h, w, 6, 14) + 0.3)
    c = np.abs(x - 0.13 * np.sin(y * 3.4))
    b = mix(b, col("8a5530"), 0.6 * ss(0.2, 0.1, c) * ss(1.0, 0.8, np.abs(y)))
    return mix(b, col("190a05"), ss(0.09, 0.04, c) * ss(0.98, 0.85, np.abs(y)))


@cell("nutmeg")
def _(X, Y):
    h, w = X.shape
    b = mix(col("6b3d18"), col("a8713a"), noise(h, w, 9, 9))
    return mix(b, col("56300f"), 0.8 * ss(0.62, 0.8, noise(h, w, 16, 7)))


@cell("cherry")
def _(X, Y):   # round it left to right, stem end up: deep red with light showing low down
    h, w = X.shape
    b = mix(col("6a0510"), col("c4122a"), 0.35 + 0.4 * noise(h, w, 3, 2) + 0.3 * ss(0.7, 0.2, Y))
    b = mix(b, col("ff5a4c"), 0.35 * np.exp(-((Y - 0.28) / 0.14) ** 2))
    b = mix(b, col("e8707a"), 0.3 * ss(0.86, 1.0, noise(h, w, 26)))
    return mix(b, col("3c0208"), ss(0.86, 0.98, Y))


@cell("olive")
def _(X, Y):
    h, w = X.shape
    b = mix(col("75802a"), col("b4b84e"), 0.7 * noise(h, w, 4) + 0.15)
    b = mix(b, col("d8d884"), 0.5 * ss(0.7, 0.95, noise(h, w, 30)))
    return mix(b, col("56611c"), ss(0.85, 0.97, Y) + ss(0.1, 0.0, Y))


def plain(a, b, fx=6, fy=None, spot=None):
    def d(X, Y):
        h, w = X.shape
        img = mix(col(a), col(b), noise(h, w, fx, fy))
        if spot:
            img = mix(img, col(spot), 0.7 * ss(0.75, 0.95, noise(h, w, fx * 3, (fy or fx) * 3)))
        return img
    return d


PICS["pith"] = plain("efe3b4", "fffbe6", 14)
PICS["pimento"] = plain("a81c10", "e8492c", 4)
PICS["stem_green"] = plain("3f7a30", "86b85a", 20, 3)
PICS["stem_brown"] = plain("6b3a1a", "a5742f", 20, 3)
PICS["sugar"] = plain("e6e0d2", "ffffff", 36)
PICS["wax"] = plain("8a1712", "c42c1e", 4)
PICS["flesh_green"] = plain("9cbf4a", "dcecA0".lower(), 8)
PICS["vanilla"] = plain("1f0f08", "573018", 30, 3)
PICS["ice"] = plain("a9d3e2", "f8fdff", 9)
PICS["steel"] = plain("84898b", "d6dad8", 2, 30)
PICS["ginger_cut"] = plain("e8c878", "f8e8b0", 20, 20, "cfa04e")


@cell("ginger_skin")
def _(X, Y):
    h, w = X.shape
    b = mix(col("b58a4e"), col("e2c288"), noise(h, w, 5, 9))
    ring = np.abs(np.sin(Y * 34 + 2.5 * noise(h, w, 2)))
    return mix(b, col("80572a"), 0.65 * ss(0.2, 0.0, ring) + 0.2 * noise(h, w, 30))


@cell("banana")
def _(X, Y):
    h, w = X.shape
    b = mix(col("e8b51e"), col("ffe05a"), noise(h, w, 4, 2) * 0.6 + 0.4 * np.abs(np.sin(X * math.pi * 5)))
    b = mix(b, col("7a4a14"), 0.8 * ss(0.86, 0.97, noise(h, w, 9, 6)))
    b = mix(b, col("8aa03a"), 0.6 * ss(0.8, 0.95, Y))
    return mix(b, col("3a2410"), ss(0.93, 0.98, Y) + ss(0.05, 0.02, Y))


@cell("passion_face")
def _(X, Y):
    h, w = X.shape
    x, y = X * 2 - 1, Y * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    pulp = mix(col("d98a0c"), col("ffd64a"), noise(h, w, 9))
    img = pulp * np.ones((h, w, 3))
    d1, d2, v = cells(x * 3.6 + 9, y * 3.6 + 9, seed=6)
    img = mix(img, col("ffe88a"), 0.7 * np.clip(1 - np.abs(d1 - 0.46) / 0.07, 0, 1))
    img = mix(img, col("1e120c"), ss(0.30, 0.24, d1))
    img = mix(img, col("8f7a68"), 0.7 * ss(0.16, 0.05, cells(x * 3.6 + 9.07, y * 3.6 + 8.92, seed=6)[0]) * (d1 < 0.24))
    edge = 0.74 + 0.02 * np.sin(a * 9)
    over(img, edge - r, mix(col("f6e6d4"), col("fffaf0"), noise(h, w, 12)), 0.05)
    img = mix(img, col("e3a9a0"), 0.6 * np.clip(1 - np.abs(r - 0.88) / 0.05, 0, 1))
    return mix(img, col("5a1f3c"), ss(0.91, 0.96, r))


PICS["passion_skin"] = plain("4a1836", "7c3458", 7, 7, "a86a7c")


@cell("coconut_husk")
def _(X, Y):
    h, w = X.shape
    b = mix(col("4a2c16"), col("8f6234"), noise(h, w, 46, 7))
    b = mix(b, col("c79a5e"), 0.7 * ss(0.72, 0.95, noise(h, w, 60, 9)))
    return mix(b, col("2c170a"), 0.6 * ss(0.7, 0.95, noise(h, w, 30, 5)))


@cell("coconut_meat")
def _(X, Y):   # a half seen from above: brown edge, thick white, the hollow in the middle
    h, w = X.shape
    x, y = X * 2 - 1, Y * 2 - 1
    r = np.hypot(x, y)
    b = mix(col("f2ece0"), col("ffffff"), noise(h, w, 10))
    b = mix(b, col("cfc4b2"), 0.7 * ss(0.66, 0.2, r))
    b = mix(b, col("fffdf8"), 0.8 * np.clip(1 - np.abs(r - 0.68) / 0.05, 0, 1))
    b = mix(b, col("8a5a30"), ss(0.87, 0.9, r))
    return mix(b, col("4a2c16"), ss(0.93, 0.97, r))


@cell("bowl_wood")
def _(X, Y):
    h, w = X.shape
    t = np.sin(Y * 60 + 6 * noise(h, w, 2, 1) + 2 * noise(h, w, 6, 2))
    b = mix(col("5a2c12"), col("a8622c"), 0.5 + 0.35 * t + 0.2 * (noise(h, w, 4, 40) - 0.5))
    band = np.abs(Y - 0.72) < 0.1
    zig = np.abs(((X * 14) % 1) - 0.5) * 2 < (Y - 0.62) / 0.2
    b = np.where((band & zig)[..., None], b * 0.45, b)
    return b * np.where(np.abs(np.abs(Y - 0.72) - 0.1) < 0.008, 0.5, 1.0)[..., None]


for name, f in PICS.items():
    if only and name not in only:
        continue
    c, r, w, h = CELLS[name]
    X, Y = grid(w * U * 2, h * U * 2)
    out = f(X, Y)
    sheet[r * U:(r + h) * U, c * U:(c + w) * U] = shrink(np.clip(out, 0, 1))
missing = [n for n in CELLS if n not in PICS and not n.startswith("bottle_") and n not in ("passion_long", "coconut_skin", "coconut_face")]
print("PAINTED", len(PICS), "MISSING", missing)
save(PATH, sheet)
