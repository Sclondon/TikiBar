# Our own illustrated bottle labels, painted with numpy: no words, no real brands. `label(kind)` gives (rgb, alpha) for a
# row of bottle_kinds.py. x runs -1..1 across the label, y -A..A up it (A = its height over its width).
import math
import numpy as np
from paint_kit import col, mix, ss, noise, shrink

TAU = math.tau
W = 300      # pixels across a label
SUP = 2


class Art:
    def __init__(self, hw, hh):
        self.a = hh / hw
        h, w = int(round(W * self.a)) * SUP, W * SUP
        yy, xx = np.mgrid[0:h, 0:w]
        self.x = (xx + 0.5) / w * 2 - 1
        self.y = (1 - (yy + 0.5) / h * 2) * self.a
        self.px = 2.0 / w
        self.img = np.ones((h, w, 3))
        self.clip = np.ones((h, w))

    # ---- laying colour down: a distance (below 0 inside) and a colour (or a picture)
    def put(self, dist, colour, strength=1.0):
        m = np.clip(0.5 - dist / (self.px * 1.6), 0, 1) * strength * self.clip
        c = colour if isinstance(colour, np.ndarray) and colour.ndim == 3 else col(colour)
        self.img = mix(self.img, c, m)

    def shade(self, dist, top, low, y0, y1, strength=1.0):
        self.put(dist, mix(col(low), col(top), np.clip((self.y - y0) / (y1 - y0), 0, 1)), strength)

    # ---- distances
    def disc(self, cx, cy, r, sx=1.0, sy=1.0):
        return (np.hypot((self.x - cx) / sx, (self.y - cy) / sy) - r) * min(sx, sy)

    def box(self, cx, cy, hw, hh, r=0.0):
        qx, qy = np.abs(self.x - cx) - hw + r, np.abs(self.y - cy) - hh + r
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r

    def line(self, pts, w0, w1=None):
        """A run of points with a width going from w0 to w1."""
        w1 = w0 if w1 is None else w1
        best = np.full(self.x.shape, 9.0)
        n = len(pts) - 1
        for i in range(n):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            dx, dy = bx - ax, by - ay
            t = np.clip(((self.x - ax) * dx + (self.y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
            w = w0 + (w1 - w0) * (i + t) / n
            best = np.minimum(best, np.hypot(self.x - ax - dx * t, self.y - ay - dy * t) - w)
        return best

    def poly(self, pts):
        inside = np.zeros(self.x.shape, bool)
        best = np.full(self.x.shape, 9.0)
        for i in range(len(pts)):
            (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
            dx, dy = bx - ax, by - ay
            t = np.clip(((self.x - ax) * dx + (self.y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
            best = np.minimum(best, np.hypot(self.x - ax - dx * t, self.y - ay - dy * t))
            if ay != by:
                inside ^= ((ay > self.y) != (by > self.y)) & (self.x < (bx - ax) * (self.y - ay) / (by - ay) + ax)
        return np.where(inside, -best, best)

    def leaf(self, cx, cy, ang, length, width):
        """A pointed leaf from its stalk out along `ang`."""
        u = ((self.x - cx) * math.cos(ang) + (self.y - cy) * math.sin(ang)) / length
        v = -(self.x - cx) * math.sin(ang) + (self.y - cy) * math.cos(ang)
        w = width / 2 * np.sin(np.clip(u, 0, 1) * math.pi) ** 0.8
        return np.maximum(np.abs(v) - w, np.maximum(-u, u - 1) * length)

    # ---- motifs
    def leafy(self, cx, cy, ang, length, width, c, vein):
        d = self.leaf(cx, cy, ang, length, width)
        self.put(d, c)
        self.put(self.line([(cx, cy), (cx + math.cos(ang) * length * 0.9, cy + math.sin(ang) * length * 0.9)], self.px * 1.4, self.px * 0.6), vein, 0.8)

    def rays(self, cx, cy, r, n, c, strength=1.0, reach=9.0):
        a = np.arctan2(self.y - cy, self.x - cx)
        rr = np.hypot(self.x - cx, self.y - cy)
        self.put(np.where((rr > r) & (rr < reach), (np.abs((a / TAU * n) % 1 - 0.5) - 0.25) * 0.4, 1.0), c, strength)

    def sea(self, y, c, light, rows=4, step=0.13):
        self.put(self.y - y, c)
        for i in range(rows):
            yy = y - step * (i + 0.5)
            self.put(np.where(self.y < y, np.abs(self.y - yy - 0.02 * np.sin(self.x * (16 - 2 * i) + i * 2)) - 0.012, 1.0), light, 0.75)

    def hills(self, y, high, c, seed=0.0, k=3.0):
        self.put(self.y - y - high * (0.5 + 0.5 * np.sin(self.x * k + seed) * np.cos(self.x * k * 0.43 + seed * 2)), c)

    def palm(self, cx, cy, s, trunk, leaf, lean=0.15):
        top = (cx + lean * s, cy + s)
        self.put(self.line([(cx, cy), (cx + lean * 0.25 * s, cy + 0.5 * s), top], 0.045 * s, 0.028 * s), trunk)
        for a, l in ((0.25, 0.62), (0.95, 0.52), (1.65, 0.5), (2.4, 0.56), (3.0, 0.62), (-0.45, 0.5), (3.65, 0.5)):
            p = [top]
            for i in range(1, 7):
                t = i / 6
                p.append((top[0] + math.cos(a) * l * s * t, top[1] + math.sin(a) * l * s * t - 0.42 * s * t * t))
            self.put(self.line(p, 0.055 * s, 0.006 * s), leaf)
        for dx in (-0.05, 0.05):
            self.put(self.disc(top[0] + dx * s, top[1] - 0.05 * s, 0.045 * s), trunk)

    def agave(self, cx, cy, s, c, light):
        for i in range(11):
            a = math.pi * (0.06 + 0.88 * i / 10)
            l = s * (0.72 + 0.28 * math.sin(a))
            self.leafy(cx, cy, a, l, 0.17 * s, c if i % 2 else light, light if i % 2 else c)
        for a in (1.2, 1.57, 1.95):
            self.leafy(cx, cy, a, s * 0.72, 0.15 * s, light, c)

    def flower(self, cx, cy, s, c, dark, heart, n=5, turn=0.3):
        for i in range(n):
            a = turn + TAU * i / n
            self.put(self.disc(cx + math.cos(a) * s * 0.52, cy + math.sin(a) * s * 0.52, s * 0.42), dark)
            self.put(self.disc(cx + math.cos(a) * s * 0.53, cy + math.sin(a) * s * 0.53, s * 0.375), c)
            self.put(self.line([(cx, cy), (cx + math.cos(a) * s * 0.62, cy + math.sin(a) * s * 0.62)], 0.035 * s, 0.008 * s), dark, 0.8)
        self.put(self.disc(cx, cy, s * 0.17), dark)
        self.put(self.disc(cx, cy, s * 0.12), heart)

    def orange(self, cx, cy, s, c, light, leaf):
        self.put(self.disc(cx, cy, s), c)
        self.put(self.disc(cx - 0.12 * s, cy + 0.12 * s, s * 0.80), light, 0.5)
        self.put(self.disc(cx - 0.35 * s, cy + 0.38 * s, s * 0.2), "ffffff", 0.45)
        self.leafy(cx, cy + s * 0.92, 0.45, s * 0.95, s * 0.42, leaf, light)
        self.leafy(cx, cy + s * 0.92, 2.5, s * 0.8, s * 0.36, leaf, light)

    def half_fruit(self, cx, cy, s, rind, pith, flesh, n=9):
        self.put(self.disc(cx, cy, s), rind)
        self.put(self.disc(cx, cy, s * 0.9), pith)
        self.put(self.disc(cx, cy, s * 0.8), flesh)
        for i in range(n):
            a = TAU * i / n + 0.2
            self.put(self.line([(cx, cy), (cx + math.cos(a) * s * 0.82, cy + math.sin(a) * s * 0.82)], s * 0.03), pith)
        self.put(self.disc(cx, cy, s * 0.09), pith)

    def berries(self, cx, cy, s, c, light, leaf, spots):
        for i, (x, y) in enumerate(spots):
            self.put(self.line([(cx, cy), (cx + x * s, cy + y * s)], 0.022 * s), leaf)
        for i, a in enumerate((0.5, 1.57, 2.6)):
            self.leafy(cx, cy, a, s * 0.8, s * 0.3, leaf, light)
        for x, y in spots:
            self.put(self.disc(cx + x * s, cy + y * s, 0.2 * s), c)
            self.put(self.disc(cx + x * s - 0.06 * s, cy + y * s + 0.07 * s, 0.055 * s), light, 0.9)

    def moon(self, cx, cy, s, c):
        self.put(np.maximum(self.disc(cx, cy, s), -self.disc(cx + s * 0.42, cy + s * 0.16, s * 0.82)), c)

    def stars(self, spots, c, s=0.03):
        for x, y in spots:
            r = np.hypot(self.x - x, self.y - y)
            a = np.arctan2(self.y - y, self.x - x)
            self.put((r - s * (0.45 + 1.0 * np.abs(np.cos(a * 2)) ** 6)), c)

    def ship(self, cx, cy, s, hull, sail, flag):
        self.put(self.poly([(cx - 0.62 * s, cy), (cx - 0.72 * s, cy + 0.24 * s), (cx - 0.5 * s, cy + 0.17 * s), (cx + 0.5 * s, cy + 0.17 * s), (cx + 0.86 * s, cy + 0.3 * s), (cx + 0.6 * s, cy)]), hull)
        for mx, h in ((-0.36, 0.95), (0.06, 1.2), (0.42, 0.9)):
            self.put(self.line([(cx + mx * s, cy + 0.1 * s), (cx + mx * s, cy + h * s)], 0.018 * s), hull)
            for y0, y1, w in ((0.26, 0.56, 0.2), (0.6, 0.84, 0.15)):
                k = h / 1.2
                self.put(self.poly([(cx + (mx - w) * s, cy + y0 * s * k), (cx + (mx + w) * s, cy + y0 * s * k), (cx + (mx + w * 0.8 + 0.06) * s, cy + y1 * s * k), (cx + (mx - w * 0.8) * s, cy + y1 * s * k)]), sail)
            self.put(self.poly([(cx + mx * s, cy + h * s), (cx + (mx + 0.2) * s, cy + (h - 0.06) * s), (cx + mx * s, cy + (h - 0.12) * s)]), flag)

    def volcano(self, cx, cy, s, c, dark, lava, glow):
        self.put(self.poly([(cx - s, cy), (cx - 0.24 * s, cy + 0.95 * s), (cx + 0.22 * s, cy + 0.95 * s), (cx + s, cy)]), c)
        self.put(self.poly([(cx + 0.05 * s, cy), (cx + 0.05 * s, cy + 0.95 * s), (cx + 0.22 * s, cy + 0.95 * s), (cx + s, cy)]), dark)
        for x1, x2 in ((-0.05, -0.32), (0.05, 0.2), (0.0, -0.06)):
            self.put(self.line([(cx + x1 * s, cy + 0.95 * s), (cx + (x1 + x2) / 2 * s + 0.05 * s, cy + 0.6 * s), (cx + x2 * s, cy + 0.12 * s)], 0.05 * s, 0.03 * s), lava)
        for i, a in enumerate((1.0, 1.35, 1.75, 2.1)):
            self.put(self.line([(cx, cy + 0.95 * s), (cx + math.cos(a) * 0.5 * s, cy + (0.95 + math.sin(a) * 0.45) * s), (cx + math.cos(a) * 0.8 * s, cy + (0.9 + math.sin(a) * 0.45) * s)], 0.045 * s, 0.015 * s), glow)

    def barrel(self, cx, cy, s, wood, dark, hoop):
        w = 0.62 + 0.14 * np.cos(np.clip((self.y - cy) / s, -1, 1) * math.pi / 1.7)
        d = np.maximum(np.abs(self.x - cx) - w * s, np.abs(self.y - cy) - 0.82 * s)
        self.put(d, wood)
        self.put(np.maximum(d, 0.16 - np.abs(((self.x - cx) / (w * s) * 2.5) % 1 - 0.5) * 0.4), dark, 0.0)
        self.put(np.maximum(d, (np.abs(((self.x - cx) / (w * s) * 2.5) % 1 - 0.5) * -1 + 0.46) * 0.3), dark)
        for y in (-0.66, -0.36, 0.36, 0.66):
            self.put(np.maximum(d, np.abs(self.y - cy - y * s) - 0.055 * s), hoop)

    def wheat(self, cx, cy, s, c, dark, ang=math.pi / 2):
        ux, uy = math.cos(ang), math.sin(ang)
        self.put(self.line([(cx, cy), (cx + ux * s, cy + uy * s)], 0.02 * s), dark)
        for i in range(6):
            t = 0.42 + 0.1 * i
            for q in (-1, 1):
                self.leafy(cx + ux * s * t, cy + uy * s * t, ang + q * 0.45, s * 0.2, s * 0.1, c, dark)
        self.leafy(cx + ux * s * 0.98, cy + uy * s * 0.98, ang, s * 0.2, s * 0.1, c, dark)

    def grapes(self, cx, cy, s, c, light, leaf):
        for i, n in enumerate((4, 3, 2, 1)):
            for j in range(n):
                x, y = cx + (j - (n - 1) / 2) * 0.36 * s, cy + (0.3 - i * 0.3) * s
                self.put(self.disc(x, y, 0.19 * s), c)
                self.put(self.disc(x - 0.05 * s, y + 0.06 * s, 0.06 * s), light, 0.8)
        for a in (0.35, 1.3, 2.7):
            self.leafy(cx, cy + 0.42 * s, a, 0.62 * s, 0.34 * s, leaf, light)

    def bird(self, cx, cy, s, body, chest, beak, eye):
        self.put(self.poly([(cx - 0.35 * s, cy - 0.1 * s), (cx - 0.1 * s, cy - 0.05 * s), (cx - 0.55 * s, cy - 1.0 * s), (cx - 0.78 * s, cy - 0.95 * s)]), body)
        self.put(self.disc(cx - 0.1 * s, cy + 0.05 * s, 0.5 * s, 0.8, 1.15), body)
        self.put(self.disc(cx + 0.08 * s, cy + 0.2 * s, 0.3 * s, 0.8, 1.1), chest)
        self.put(self.disc(cx + 0.02 * s, cy + 0.58 * s, 0.28 * s), body)
        self.put(self.poly([(cx + 0.2 * s, cy + 0.74 * s), (cx + 0.62 * s, cy + 0.74 * s), (cx + 0.9 * s, cy + 0.42 * s), (cx + 0.55 * s, cy + 0.5 * s), (cx + 0.22 * s, cy + 0.46 * s)]), beak)
        self.put(self.disc(cx + 0.1 * s, cy + 0.64 * s, 0.09 * s), "ffffff")
        self.put(self.disc(cx + 0.11 * s, cy + 0.64 * s, 0.05 * s), eye)
        self.put(self.line([(cx - 0.3 * s, cy + 0.2 * s), (cx - 0.3 * s, cy - 0.35 * s)], 0.1 * s, 0.03 * s), chest, 0.35)

    def cup(self, cx, cy, s, c, dark, drink, steam):
        self.put(self.disc(cx, cy - 0.42 * s, 0.95 * s, 1, 0.16), dark)
        self.put(self.disc(cx, cy - 0.40 * s, 0.88 * s, 1, 0.13), c)
        self.put(np.abs(self.disc(cx + 0.62 * s, cy, 0.2 * s)) - 0.05 * s, c)
        self.put(np.maximum(self.disc(cx, cy + 0.22 * s, 0.66 * s), self.y - cy - 0.22 * s), c)
        self.put(self.disc(cx, cy + 0.22 * s, 0.66 * s, 1, 0.2), dark)
        self.put(self.disc(cx, cy + 0.21 * s, 0.58 * s, 1, 0.17), drink)
        for x in (-0.25, 0.0, 0.25):
            self.put(self.line([(cx + x * s, cy + 0.42 * s), (cx + (x + 0.09) * s, cy + 0.62 * s), (cx + (x - 0.05) * s, cy + 0.82 * s), (cx + (x + 0.04) * s, cy + 1.02 * s)], 0.035 * s, 0.01 * s), steam)

    def cherries(self, cx, cy, s, c, light, leaf):
        for x, y in ((-0.36, -0.42), (0.36, -0.5)):
            self.put(self.line([(cx + 0.05 * s, cy + 0.75 * s), (cx + x * 0.7 * s, cy + 0.25 * s), (cx + x * s, cy + (y + 0.28) * s)], 0.03 * s), leaf)
            self.put(self.disc(cx + x * s, cy + y * s, 0.33 * s), c)
            self.put(self.disc(cx + (x - 0.1) * s, cy + (y + 0.12) * s, 0.08 * s), light)
        self.leafy(cx + 0.05 * s, cy + 0.72 * s, 0.1, 0.75 * s, 0.32 * s, leaf, light)

    def star(self, cx, cy, s, c, dark, n=8):
        for q, colour in ((0, dark), (1, c)):
            for i in range(n):
                a = TAU * i / n + math.pi / 2
                l = s * (1.0 if i % 2 == 0 else 0.62)
                b = a + TAU / n / 2 * (1 if q else -1)
                self.put(self.poly([(cx, cy), (cx + math.cos(a) * l, cy + math.sin(a) * l), (cx + math.cos(b) * s * 0.26, cy + math.sin(b) * s * 0.26)]), colour)

    def coconut(self, cx, cy, s, husk, dark, meat):
        self.put(self.disc(cx, cy, s), dark)
        self.put(self.disc(cx, cy, s * 0.93), husk)
        self.put(self.disc(cx, cy, s * 0.8, 1, 1), "fffaf0")
        self.put(self.disc(cx, cy, s * 0.5), meat)

    def anchor(self, cx, cy, s, c, rope):
        self.put(np.abs(self.disc(cx, cy + 0.72 * s, 0.14 * s)) - 0.045 * s, c)
        self.put(self.box(cx, cy - 0.05 * s, 0.065 * s, 0.65 * s), c)
        self.put(self.box(cx, cy + 0.42 * s, 0.34 * s, 0.055 * s, 0.03 * s), c)
        arc = [(cx + math.cos(a) * 0.62 * s, cy - 0.1 * s + math.sin(a) * 0.62 * s) for a in np.linspace(math.pi * 1.08, math.pi * 1.92, 14)]
        self.put(self.line(arc, 0.065 * s), c)
        for q in (0, -1):
            x, y = arc[q]
            d = -1 if q == 0 else 1
            self.put(self.poly([(x + 0.16 * s * d, y + 0.02 * s), (x + 0.02 * s * d, y + 0.26 * s), (x - 0.15 * s * d, y - 0.02 * s)]), c)
        self.put(self.line([(cx + 0.45 * s * math.sin(t * 6.5), cy - 0.75 * s + t * 1.4 * s) for t in np.linspace(0, 1, 26)], 0.03 * s), rope)

    def cane(self, cx, cy, s, c, dark, leaf):
        for i, (dx, h) in enumerate(((-0.3, 0.95), (0.0, 1.15), (0.28, 1.0))):
            self.put(self.line([(cx + dx * s, cy), (cx + dx * 1.25 * s, cy + h * s)], 0.075 * s), c)
            for j in range(1, 5):
                y = cy + h * s * j / 5
                self.put(self.box(cx + dx * s * (1 + 0.05 * j), y, 0.085 * s, 0.014 * s), dark)
            for a in (0.7, 1.3, 1.9, 2.5):
                self.put(self.leaf(cx + dx * 1.25 * s, cy + h * s * 0.95, a, 0.6 * s, 0.1 * s), leaf)

    def thistle(self, cx, cy, s, c, dark, leaf):
        self.put(self.line([(cx, cy - 0.9 * s), (cx, cy)], 0.05 * s), leaf)
        for q in (-1, 1):
            self.leafy(cx, cy - 0.75 * s, math.pi / 2 + q * 0.95, 0.75 * s, 0.24 * s, leaf, dark)
        for i in range(9):
            a = math.pi / 2 + (i - 4) * 0.17
            self.put(self.line([(cx, cy + 0.1 * s), (cx + math.cos(a) * 0.75 * s, cy + 0.1 * s + math.sin(a) * 0.75 * s)], 0.05 * s, 0.03 * s), c if i % 2 else dark)
        self.put(self.disc(cx, cy + 0.08 * s, 0.3 * s, 1, 0.92), leaf)
        for i in range(3):
            self.put(np.abs(self.disc(cx, cy + (0.2 + 0.12 * i) * s, 0.3 * s)) - 0.012 * s + 9 * (self.disc(cx, cy + 0.08 * s, 0.3 * s, 1, 0.92) > 0), dark, 0.7)

    def scales(self, y0, y1, c, light, n=7):
        """Rows of overlapping waves, a print pattern."""
        v = (self.y - y0) * n
        row = np.floor(v)
        u = self.x * n / 1.2 + 0.5 * (row % 2)
        r = np.hypot((u % 1) - 0.5, (v % 1) * 0.9)
        m = np.where((self.y > y0) & (self.y < y1), (np.abs((r * 5) % 1 - 0.5) - 0.2) * 0.08, 1.0)
        self.put(np.where((self.y > y0) & (self.y < y1), -1.0, 1.0), c)
        self.put(m, light)

    def tapa(self, y, h, c, n=9):
        """A band of printed triangles."""
        u = np.abs((self.x * n / 2) % 1 - 0.5) * 2
        d = np.maximum(np.abs(self.y - y) - h / 2, (u - (self.y - y + h / 2) / h) * h * 0.4)
        self.put(d, c)
        for q in (-1, 1):
            self.put(np.abs(self.y - y - q * h * 0.66) - 0.012, c)


# ---------------------------------------------------------------- the scenes. p: ink, a: first colour, b: second

def _palm(A, i, a, b, t, l):
    A.shade(A.y - 9, "bfe3ea", "fdeecb", l, t)
    A.put(A.disc(0.32, (t + l) / 2 + 0.25, 0.3), "ffd873")
    A.sea((t + l) / 2 - 0.12, a, "e8f6f4", 5)
    A.put(A.disc(-0.12, (t + l) / 2 - 0.2, 0.62, 1, 0.2), "f0d79a")
    A.palm(-0.25, (t + l) / 2 - 0.15, 0.82, b, i, 0.25)
    A.palm(0.05, (t + l) / 2 - 0.17, 0.5, b, i, -0.2)


def _sunrise(A, i, a, b, t, l):
    m = (t + l) / 2 - 0.05
    A.shade(A.y - 9, "f3a63c", "ffe9a8", l, t)
    A.rays(0, m, 0.42, 14, "fff3c4", 0.75)
    A.put(A.disc(0, m, 0.4), a)
    A.put(A.disc(0, m, 0.33), "ffd35c")
    A.hills(m - 0.32, 0.26, "8a9a3a", 0.5)
    A.hills(m - 0.5, 0.2, b, 2.0, 4)
    A.palm(-0.55, m - 0.42, 0.62, i, i, 0.2)
    A.palm(0.6, m - 0.45, 0.5, i, i, -0.25)


def _ship(A, i, a, b, t, l):
    m = (t + l) / 2 - 0.35
    A.shade(A.y - 9, a, "e9c88a", l, t)
    A.put(A.disc(0.42, m + 0.95, 0.24), "fbeec4")
    A.ship(-0.03, m, 0.92, i, "fdf3d8", b)
    A.sea(m + 0.06, "2f5f6a", "dcebdc", 5)


def _volcano(A, i, a, b, t, l):
    m = (t + l) / 2 - 0.35
    A.shade(A.y - 9, "3a0f1e", "f08a2c", l, t)
    A.stars([(-0.62, m + 1.25), (0.6, m + 1.35), (0.72, m + 0.95), (-0.75, m + 0.85)], "ffe9a8", 0.05)
    A.volcano(0, m, 0.92, "4a2030", "2a1018", "ff7a1c", "ffd54a")
    A.sea(m + 0.03, i, b, 4)
    A.palm(-0.66, m - 0.05, 0.5, "1a0a0c", "1a0a0c", 0.2)


def _anchor(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.disc(0, m, 0.8), a)
    A.rays(0, m, 0.0, 20, b, 0.35, 0.8)
    A.put(np.abs(A.disc(0, m, 0.8)) - 0.03, i)
    A.anchor(0, m + 0.02, 0.72, i, "fbeec8")


def _coco(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 16, b, 0.35)
    for q in (0.45, 1.2, 1.95, 2.7):
        A.leafy(0, m + 0.15, q, 0.95, 0.26, "3f8a4a", "bfe08a")
    A.coconut(-0.28, m - 0.14, 0.42, "8a5a30", "3b2413", "ece4d4")
    A.coconut(0.36, m - 0.28, 0.34, "8a5a30", "3b2413", "ece4d4")


def _toucan(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    for x, y, q in ((-1.0, m - 0.6, 0.6), (1.0, m - 0.7, 2.5), (-1.0, m + 0.6, -0.5), (1.0, m + 0.7, 3.7), (-0.9, m - 0.05, 0.05)):
        A.leafy(x, y, q, 0.95, 0.36, i, b)
    A.bird(0, m - 0.12, 0.72, "1c1a18", "fdf6e0", "f28a1c", "1c1a18")


def _juniper(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.put(A.line([(-0.35, m - 0.85), (-0.05, m - 0.1), (0.3, m + 0.85)], 0.03, 0.015), "5a4630")
    for k in range(11):
        f = k / 10
        x, y = -0.35 + 0.65 * f, m - 0.85 + 1.65 * f
        for q in (0.35, 2.4):
            A.put(A.leaf(x, y, q + 0.25, 0.5 * (1 - 0.4 * f), 0.075), b if k % 2 else "3f7a5c")
    for x, y in ((-0.38, 0.05), (0.33, -0.18), (0.02, -0.42), (0.42, 0.34), (-0.12, 0.42)):
        A.put(A.disc(x, m + y, 0.15), i)
        A.put(A.disc(x - 0.045, m + y + 0.05, 0.05), "a9c4e0", 0.9)


def _peaks(A, i, a, b, t, l):
    m = (t + l) / 2 - 0.4
    A.shade(A.y - 9, a, "eef6fb", l, t)
    A.put(A.disc(0.35, m + 1.0, 0.2), "ffffff")
    for x, h, w, c, d in ((-0.5, 0.75, 0.75, "9db8d2", "7b9abb"), (0.5, 0.62, 0.7, "9db8d2", "7b9abb"), (0.05, 1.12, 0.82, "5f85b0", i)):
        A.put(A.poly([(x - w, m), (x, m + h), (x + w, m)]), c)
        A.put(A.poly([(x, m), (x, m + h), (x + w, m)]), d)
        s = 0.36
        A.put(A.poly([(x, m + h), (x - w * s, m + h * (1 - s)), (x - w * 0.16, m + h * (1 - s) + 0.09), (x, m + h * (1 - s) - 0.04), (x + w * 0.17, m + h * (1 - s) + 0.1), (x + w * s, m + h * (1 - s))]), "ffffff")
    A.sea(m + 0.02, "cfe2ee", b, 3)


def _agave(A, i, a, b, t, l):
    m = (t + l) / 2 - 0.45
    A.shade(A.y - 9, a, "fbeccb", l, t)
    A.put(A.disc(0, m + 0.75, 0.42), "fff4cf")
    A.put(A.disc(0, m + 0.75, 0.35), b)
    A.hills(m + 0.18, 0.3, "b98a5a", 1.0, 2.6)
    A.hills(m + 0.02, 0.1, "8f5f38", 2.0, 5)
    A.agave(0, m, 0.78, i, "8fc0a6")
    for x in (-0.78, 0.78):
        A.agave(x, m - 0.02, 0.32, i, "8fc0a6")


def _barrel(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 18, "ffffff", 0.22)
    A.wheat(-0.42, m - 0.85, 1.5, b, i, 2.05)
    A.wheat(0.42, m - 0.85, 1.5, b, i, 1.09)
    A.barrel(0, m - 0.05, 0.62, "a8622c", "6b3414", i)


def _wheat(A, i, a, b, t, l):
    m = (t + l) / 2
    A.shade(A.y - 9, a, "f6ecc4", l, t)
    A.put(A.disc(0, m + 0.2, 0.55), "ffe9a0")
    A.hills(m - 0.5, 0.16, "c9a23c", 0.7, 3)
    for q, s in ((1.57, 1.45), (1.25, 1.32), (1.89, 1.32), (0.95, 1.05), (2.19, 1.05)):
        A.wheat(0, m - 0.85, s, b, i, q)
    A.put(A.box(0, m - 0.32, 0.17, 0.045, 0.02), i)


def _thistle(A, i, a, b, t, l):
    m = (t + l) / 2
    A.shade(A.y - 9, a, "f3ecd8", l, t)
    A.hills(m - 0.35, 0.35, "9fb0a0", 0.4, 2.5)
    A.hills(m - 0.6, 0.25, "6f8a72", 2.2, 3.5)
    A.thistle(0, m + 0.02, 0.72, b, "5c2f74", i)


def _grapes(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 22, "ffffff", 0.18)
    A.grapes(0, m - 0.02, 0.86, b, "f0c8d8", i)


def _condor(A, i, a, b, t, l):
    m = (t + l) / 2
    A.shade(A.y - 9, a, "ffe2b0", l, t)
    A.put(A.disc(0, m + 0.12, 0.46), "ffd460")
    for x, h in ((-0.55, 0.55), (0.5, 0.65), (0.0, 0.4)):
        A.put(A.poly([(x - 0.6, m - 0.75), (x, m - 0.75 + h), (x + 0.6, m - 0.75)]), b if x else "7a2c1c")
    for q in (-1, 1):
        A.put(A.poly([(0, m + 0.2), (q * 0.4, m + 0.42), (q * 0.88, m + 0.34), (q * 0.7, m + 0.24), (q * 0.74, m + 0.14), (q * 0.54, m + 0.15), (q * 0.5, m + 0.04), (q * 0.3, m + 0.06), (0, m - 0.12)]), i)
    A.put(A.disc(0, m + 0.06, 0.12, 0.8, 1.6), i)
    A.put(A.disc(0, m + 0.27, 0.075), "fdf3dc")


def _orange(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 16, "ffffff", 0.35)
    for q in (0.2, 1.1, 2.0, 2.9):
        A.leafy(0, m + 0.05, q, 0.95, 0.3, "3f7a34", "a8cf6a")
    A.orange(-0.24, m - 0.12, 0.42, b, "ffb648", "3f7a34")
    A.half_fruit(0.34, m - 0.26, 0.36, b, "fff3d6", "ff9f2c")


def _wave(A, i, a, b, t, l):
    m = (t + l) / 2
    A.shade(A.y - 9, "fdf6e0", "ffe3b0", l, t)
    A.put(A.disc(0.4, m + 0.48, 0.22), "f2703c")
    for k in range(5):
        r = 0.95 - 0.15 * k
        d = A.disc(-0.18 + 0.06 * k, m - 0.22 - 0.02 * k, r)
        A.put(np.maximum(d, -A.disc(0.42, m + 0.18 - 0.03 * k, r * 0.62)), i if k % 2 == 0 else ("fdfaf0" if k == 1 else b))
    A.sea(m - 0.42, i, "fdfaf0", 5)
    for x, y in ((0.02, 0.62), (0.18, 0.52), (-0.12, 0.7), (0.3, 0.36)):
        A.put(A.disc(x, m + y - 0.05, 0.05), "fdfaf0")


def _cherry(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 14, "ffffff", 0.4)
    A.cherries(0, m, 0.82, b, "ffc0b8", i)


def _hibiscus(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    for q in (0.3, 1.3, 2.3, 3.5, 4.4, 5.6):
        A.leafy(0, m, q, 1.05, 0.34, i, "a9d08a")
    A.flower(0, m, 0.72, b, "a8283c", "ffd84a")
    A.put(A.line([(0, m), (0.32, m + 0.42)], 0.035, 0.02), "ffe48a")


def _burst(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 24, b, 0.5)
    for q in range(4):
        A.leafy(0, m, q * math.pi / 2 + math.pi / 4, 0.85, 0.24, "2f6a4a", "a8d0a0")
    A.star(0, m, 0.72, "f7f0dc", i)
    A.put(A.disc(0, m, 0.14), b)


def _wormwood(A, i, a, b, t, l):
    m = (t + l) / 2
    A.shade(A.y - 9, a, "2f5a2c", l, t)
    A.moon(-0.12, m + 0.3, 0.42, "f6f3c0")
    A.stars([(0.52, m + 0.62), (0.36, m + 0.3), (-0.62, m + 0.75), (0.68, m + 0.05)], "f6f3c0", 0.06)
    for x, s in ((-0.5, 0.75), (0.5, 0.8), (0.0, 0.95)):
        A.put(A.line([(x, m - 1.1), (x * 0.9, m - 1.1 + s)], 0.025, 0.012), b)
        for k in range(6):
            f = 0.25 + 0.15 * k
            for q in (0.7, 2.44):
                A.put(A.leaf(x, m - 1.1 + s * f, q, 0.3 * (1.2 - f * 0.7), 0.1), b)


def _coffee(A, i, a, b, t, l):
    m = (t + l) / 2 - 0.12
    A.put(A.y - 9, a)
    A.rays(0, m + 0.2, 0, 18, "ffffff", 0.2)
    A.cup(0, m, 0.7, "fdf3dc", i, "3a1a0c", i)
    for x, q in ((-0.66, 0.5), (0.68, -0.5)):
        A.put(A.disc(x, m - 0.42, 0.14, 0.8, 1.2), i)
        A.put(A.line([(x, m - 0.55), (x + 0.03, m - 0.42), (x, m - 0.28)], 0.015), b)


def _blossom(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.put(A.line([(-0.95, m - 0.45), (-0.3, m - 0.1), (0.3, m + 0.05), (0.95, m + 0.42)], 0.05, 0.025), i)
    for x, y, q in ((-0.6, -0.3, 1.2), (0.15, 0.0, -0.7), (0.62, 0.2, 1.4), (-0.1, -0.05, 2.0)):
        A.leafy(x, m + y, q, 0.45, 0.17, "5f8a3c", "c8dc9a")
    for x, y, s in ((-0.36, 0.1, 0.32), (0.4, 0.26, 0.3), (0.02, -0.32, 0.24)):
        A.flower(x, m + y, s, "fff6f2", b, "c8402c", 5, x)


def _vine(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.put(np.abs(A.disc(0, m, 0.72)) - 0.03, i)
    for k in range(14):
        q = TAU * k / 14
        A.leafy(math.cos(q) * 0.72, m + math.sin(q) * 0.72, q + (0.8 if k % 2 else 2.2), 0.32, 0.15, "4f7a3a", "bcd68a")
    A.star(0, m, 0.5, b, i)
    A.put(A.disc(0, m, 0.1), "f7e6b0")


def _herbs(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 26, "ffffff", 0.3)
    for k, (q, s) in enumerate(((1.57, 1.0), (1.1, 0.92), (2.04, 0.92), (0.7, 0.78), (2.44, 0.78))):
        A.put(A.line([(0, m - 0.7), (math.cos(q) * s, m - 0.7 + math.sin(q) * s * 1.3)], 0.022, 0.012), i)
        for j in range(5):
            f = 0.35 + 0.15 * j
            for w in (-0.6, 0.6):
                A.leafy(math.cos(q) * s * f, m - 0.7 + math.sin(q) * s * 1.3 * f, q + w, 0.26, 0.12, i if k % 2 else "5f9a4a", "dff0b0")
    for x, y in ((-0.3, 0.45), (0.3, 0.5), (0.0, 0.72)):
        A.flower(x, m + y, 0.13, b, "b8860b", "fff4c0", 5, 0.2)
    A.put(A.box(0, m - 0.52, 0.12, 0.05, 0.02), b)


def _gentian(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    for q in (0.5, 1.57, 2.64, -0.3, 3.44):
        A.leafy(0, m - 0.45, q, 0.85, 0.28, "4f7a3a", "bcd68a")
    for x, y, s in ((-0.36, 0.2, 0.3), (0.36, 0.2, 0.3), (0, 0.46, 0.34)):
        A.flower(x, m + y, s, b, i, "fff0a0", 6, 0.26)


def _slice(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 14, "ffffff", 0.25)
    A.half_fruit(0, m, 0.66, b, "fff8e0", mix(col(b), [1, 0.93, 0.6], 0.42), 10)


def _spice(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 16, "ffffff", 0.22)
    A.berries(0, m - 0.3, 0.82, b, "e8b88a", "3f7a44", [(-0.55, 0.05), (0.5, 0.0), (-0.2, 0.42), (0.28, 0.5), (0.02, -0.22), (0.05, 0.9)])


def _cane(A, i, a, b, t, l):
    m = (t + l) / 2
    A.shade(A.y - 9, a, "fdeecb", l, t)
    A.put(A.disc(0.36, m + 0.42, 0.26), "ffcf5a")
    A.hills(m - 0.42, 0.25, "9aa84a", 1.2)
    A.cane(-0.1, m - 0.85, 1.15, "c8b04a", "6b5a1c", "4f8a3a")


def _bubbles(A, i, a, b, t, l):
    m = (t + l) / 2
    A.shade(A.y - 9, "ffffff", a, l, t)
    for x, y, r in ((-0.5, -0.5, 0.2), (0.1, -0.65, 0.13), (0.5, -0.3, 0.24), (-0.15, -0.1, 0.27), (0.35, 0.25, 0.16), (-0.52, 0.28, 0.17), (0.0, 0.55, 0.2), (0.6, 0.62, 0.11), (-0.4, 0.74, 0.1)):
        A.put(np.abs(A.disc(x, m + y, r)) - 0.035, i)
        A.put(A.disc(x - r * 0.35, m + y + r * 0.35, r * 0.18), b)


def _berry(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.berries(0, m - 0.15, 0.85, b, "ffd0c8", i, [(-0.5, -0.1), (0.45, -0.15), (0.0, -0.4), (-0.15, 0.15), (0.3, 0.4)])


def _bee(A, i, a, b, t, l):   # honeycomb and a bee
    m = (t + l) / 2
    A.put(A.y - 9, a)
    for r in range(-3, 4):
        for c in range(-3, 4):
            x, y = (c + 0.5 * (r % 2)) * 0.44, m + r * 0.38
            A.put(A.poly([(x + 0.2 * math.sin(TAU * k / 6), y + 0.2 * math.cos(TAU * k / 6)) for k in range(6)]), b)
    for q in (0.9, 2.24):
        A.put(A.leaf(0, m + 0.08, q, 0.55, 0.32), "fffaf0")
    A.put(A.disc(0, m - 0.05, 0.26, 1.35, 1), i)
    for x in (-0.12, 0.08):
        A.put(np.maximum(A.box(x, m - 0.05, 0.05, 0.3), A.disc(0, m - 0.05, 0.26, 1.35, 1)), "ffcf3a")


def _blank(A, i, a, b, t, l):
    m = (t + l) / 2
    A.put(A.y - 9, a)
    A.rays(0, m, 0, 16, b, 0.35)
    A.put(np.abs(A.disc(0, m, 0.42)) - 0.03, i)


SCENES = {n[1:]: f for n, f in list(globals().items()) if n.startswith("_") and callable(f) and not n.startswith("__")}


def label(kd):
    """The label of one kind of bottle: (rgb, alpha), W pixels across."""
    shape, paper, ink, cy, hw, hh, scene, a, b = kd["label"]
    A = Art(hw, hh)
    H = A.a
    x, y = A.x, A.y
    if shape == "rect":
        edge = A.box(0, 0, 1, H, 0.09)
    elif shape == "ticket":     # corners bitten out
        edge = np.maximum(A.box(0, 0, 1, H), 0.17 - np.hypot(np.abs(x) - 1, np.abs(y) - H))
    elif shape in ("oval", "circle"):
        q = np.hypot(x, y / H)
        edge = (q - 1) * min(1, H)
    elif shape == "arch":
        edge = np.where(y < H - 1, np.maximum(np.abs(x) - 1, -H - y), np.hypot(x, y - H + 1) - 1)
        edge = np.where(y < H - 1, A.box(0, 0, 1, H, 0.06), edge)
    else:                       # diamond, its corners cut
        edge = np.maximum((np.abs(x) + np.abs(y) / H - 1) * H / math.hypot(H, 1), np.maximum(np.abs(x) - 0.95, np.abs(y) - H * 0.93))
    A.img[:] = col(paper)
    band = shape in ("rect", "ticket", "arch") and H > 1.02        # room under the picture for a printed band
    inset = 0.13
    low = -H + (0.62 if H > 1.25 else 0.46) if band else -H
    window = edge + inset
    if band:
        window = np.maximum(window, low - y)
    A.clip = np.clip(0.5 - window / (A.px * 1.6), 0, 1)
    top = H
    SCENES[scene](A, ink, a, b, top - inset, (low if band else -top + inset))
    A.clip = np.ones(A.x.shape)
    A.put(np.abs(window) - 0.018, ink)
    A.put(np.abs(edge + 0.055) - 0.011, ink)
    if band:
        mid = (low - H) / 2 - 0.01
        room = low + H - inset
        if room > 0.36:
            A.tapa(mid + room * 0.17, room * 0.24, ink, 11)
            for k, w in ((0.17, 0.62), (0.31, 0.4)):
                A.put(A.box(0, mid - room * k, w, 0.017), ink, 0.85)
        else:
            A.tapa(mid, room * 0.4, ink, 11)
    # paper: a little mottled, browner to its edge, a pale cut edge
    h, w = x.shape
    A.img *= (0.95 + 0.08 * noise(h, w, 9))[..., None]
    A.img *= (1 - 0.13 * ss(-0.12, 0.0, edge) * (0.6 + 0.8 * noise(h, w, 14)))[..., None]
    A.put(np.abs(edge + 0.012) - 0.010, np.minimum(col(paper) * 1.06 + 0.05, 1), 0.85)
    alpha = np.clip(0.5 - edge / (A.px * 1.5), 0, 1)
    return shrink(np.clip(A.img, 0, 1), SUP), shrink(alpha[..., None], SUP)[..., 0]
