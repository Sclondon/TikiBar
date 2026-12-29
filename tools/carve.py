# A small carving kit for round timber (numpy only). A log is a sheet of radii: rows go up the log, columns go round it.
# Cuts and swellings are drawn on the sheet as flat shapes (signed distance: minus inside), so a face is designed much
# as a carver marks one out on the bark. Only the half to one side of the face's middle line is worked; the other half
# mirrors it, and a slow wobble then takes the machine-made evenness off.
#   u = distance round the log from the middle of the face, v = height, both in metres (or in a Frame's own units).
import numpy as np

FAR = 9.0


def smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def bump(d, w):
    """0 at the edge of a shape to 1 at w inside it, rounded over like a quarter circle."""
    t = np.clip(-d / w, 0, 1)
    return np.sqrt(np.maximum(0, 1 - (1 - t) ** 2))


def curve(pts, n=8, closed=False):
    """A smooth line through the points (Catmull-Rom); extra columns (a width) are carried along."""
    p = np.asarray(pts, float)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        if closed:
            a, b, c, d = p[(i - 1) % m], p[i], p[(i + 1) % m], p[(i + 2) % m]
        else:
            a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, m - 1)]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-1])
    return np.array(out)


class Log:
    def __init__(self, tall, r0, cols=1536, step=0.0014):
        self.tall, self.r0 = tall, r0
        self.half = cols // 2
        self.rows = int(round(tall / step))
        self.th = ((np.arange(self.half) + 0.5) / self.half * np.pi).astype(np.float32)
        self.z = ((np.arange(self.rows) + 0.5) / self.rows * tall).astype(np.float32)
        self.D = np.zeros((self.rows, self.half), np.float32)  # carving, on top of the turned shape
        self.glow = np.zeros((self.rows, self.half), np.float32)  # what shines by itself (bake_totem_light.py)
        self.etch = np.zeros((self.rows, self.half), np.float32)  # fine cuts the light mesh leaves to the pictures
        self.prof = np.full(self.rows, r0, np.float32)
        self.tint = np.zeros((self.rows, self.half), np.float32)  # paler wood (teeth)
        self.dark = np.zeros((self.rows, self.half), np.float32)  # smoked black: the inside of a mouth, a drilled eye

    def profile(self, pts, soft=0.02):
        """The log's turned outline: (height, radius) points."""
        p = np.array(pts, float)
        r = np.interp(self.z, p[:, 0], p[:, 1])
        k = max(1, int(soft / self.tall * self.rows))
        ker = np.hanning(2 * k + 3)[1:-1]
        self.prof = np.convolve(np.pad(r, k, mode="edge"), ker / ker.sum(), "valid").astype(np.float32)

    def frame(self, z0, s=1.0, lo=-1.0, hi=1.0):
        return Frame(self, z0, s, lo, hi)


class Frame:
    """A place on the log to carve at: v = 0 at height z0, everything `s` times life size, rows lo..hi only."""

    def __init__(self, log, z0, s, lo, hi):
        self.log, self.s = log, s
        a = int(np.clip((z0 + lo * s) / log.tall * log.rows, 0, log.rows))
        b = int(np.clip((z0 + hi * s) / log.tall * log.rows, 0, log.rows))
        self.D = log.D[a:b]
        self.T = log.tint[a:b]
        self.K = log.dark[a:b]
        self.E = log.etch[a:b]
        self.G = log.glow[a:b]
        self.th = np.broadcast_to(log.th[None, :], self.D.shape)
        self.u = np.broadcast_to((log.th * log.r0 / s)[None, :], self.D.shape)
        self.v = np.broadcast_to(((log.z[a:b] - z0) / s)[:, None], self.D.shape)

    # ---- shapes: each gives a distance, minus inside ----
    def _crop(self, pts, pad):
        lo, hi = pts.min(0) - pad, pts.max(0) + pad
        u, v = self.u[0], self.v[:, 0]
        return slice(*np.searchsorted(v, [lo[1], hi[1]])), slice(*np.searchsorted(u, [lo[0], hi[0]]))

    def blob(self, pts, mirror=False, smooth=True, pad=0.16, n=7):
        """A closed shape. mirror=True: the points are the right half, from the top of the middle line to its foot."""
        p = np.asarray(pts, float)
        if mirror:
            m = p[::-1].copy()
            m[:, 0] *= -1
            p = np.vstack([p, m[np.abs(m[:, 0]) > 1e-6]])
        if smooth:
            p = curve(p, n, closed=True)
        d = np.full(self.D.shape, FAR, np.float32)
        ys, xs = self._crop(p, pad)
        U, V = self.u[ys, xs], self.v[ys, xs]
        if U.size == 0:
            return d
        best = np.full(U.shape, FAR, np.float32)
        ins = np.zeros(U.shape, bool)
        for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0)):
            ex, ey = bx - ax, by - ay
            L = ex * ex + ey * ey
            if L < 1e-14:
                continue
            t = np.clip(((U - ax) * ex + (V - ay) * ey) / L, 0, 1)
            best = np.minimum(best, (U - ax - t * ex) ** 2 + (V - ay - t * ey) ** 2)
            if ay != by:
                c = (V >= min(ay, by)) & (V < max(ay, by))
                ins ^= c & (U < ax + (V - ay) / (by - ay) * ex)
        best = np.sqrt(best)
        d[ys, xs] = np.where(ins, -best, best)
        return d

    def stroke(self, pts, pad=0.12, n=8, smooth=True):
        """A line with a width: points of (u, v, half width)."""
        p = curve(pts, n) if smooth else np.asarray(pts, float)
        d = np.full(self.D.shape, FAR, np.float32)
        ys, xs = self._crop(p[:, :2], pad + p[:, 2].max())
        U, V = self.u[ys, xs], self.v[ys, xs]
        best = np.full(U.shape, FAR, np.float32)
        for a, b in zip(p[:-1], p[1:]):
            ex, ey = b[0] - a[0], b[1] - a[1]
            L = max(ex * ex + ey * ey, 1e-12)
            t = np.clip(((U - a[0]) * ex + (V - a[1]) * ey) / L, 0, 1)
            q = np.hypot(U - a[0] - t * ex, V - a[1] - t * ey) - (a[2] + t * (b[2] - a[2]))
            best = np.minimum(best, q)
        d[ys, xs] = best
        return d

    def ell(self, cu, cv, ru, rv, turn=0.0):
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        x, y = self.u - cu, self.v - cv
        x, y = x * c + y * s, -x * s + y * c
        k0 = np.hypot(x / ru, y / rv)
        k1 = np.hypot(x / ru ** 2, y / rv ** 2)
        return np.where(k1 > 1e-6, k0 * (k0 - 1) / np.maximum(k1, 1e-6), -min(ru, rv)).astype(np.float32)

    def band(self, v0, v1):
        return np.maximum(v0 - self.v, self.v - v1)

    def teeth_round(self, n, v0, v1, phase=0.0):
        """n triangles all the way round, points up from v0 to v1."""
        t = np.abs(((self.th / (2 * np.pi) * n + phase) % 1.0) - 0.5) * 2
        w = 2 * np.pi * self.log.r0 / self.s / n / 2
        h = v1 - v0
        k = 1 / np.hypot(1 / w, 1 / h)
        return np.maximum((self.v - (v1 - h * t)) / h * k, v0 - self.v)

    def slots_round(self, n, phase=0.0):
        """Distance from the nearest of n upright lines round the log."""
        return np.abs(((self.th / (2 * np.pi) * n + phase) % 1.0) - 0.5) * 2 * np.pi * self.log.r0 / self.s / n

    # ---- cuts: heights in the frame's units, measured from the turned outline ----
    def up(self, d, lvl, h, w):
        """Leaves a swelling standing: from lvl at its edge to lvl + h, rounded over w."""
        t = (lvl + h * bump(d, w)) * self.s
        m = (d < 0) & (t > self.D)
        self.D[...] = np.where(m, t, self.D)
        self.E[...] = np.where(m, 0, self.E)

    def over(self, d, lvl, h, w):
        """The same, but it covers what is under it even where that stood higher."""
        self.D[...] = np.where(d < 0, (lvl + h * bump(d, w)) * self.s, self.D)
        self.E[...] = np.where(d < 0, 0, self.E)
        self.T[...] = np.where(d < 0, 0, self.T)

    def down(self, d, lvl, slope=3.0):
        """Cuts a hollow to lvl with walls that lean out."""
        self.D[...] = np.minimum(self.D, (lvl + np.maximum(0, d) * slope) * self.s)

    def smoke(self, d, soft=0.02, much=1.0):
        """Blackens inside a shape (much = 0 cleans it again)."""
        k = smooth01(-d / soft)
        self.K[...] = self.K * (1 - k) if much == 0 else np.maximum(self.K, k * much)

    def cut(self, d, w, deep, fine=False):
        """A V cut along a line (d = distance from it). fine: shown in the pictures only, not in the mesh."""
        k = (deep * self.s * np.maximum(0, 1 - np.abs(d) / w)).astype(np.float32)
        if fine:
            self.E[...] = np.maximum(self.E, k)
        else:
            self.D[...] -= k

    def scroll(self, cu, cv, r, lvl, h, turns=2.2, hand=1, groove=0.013, deep=0.022, turn=0.0):
        """A round boss with a spiral cut in it."""
        x, y = self.u - cu, self.v - cv
        rr = np.hypot(x, y)
        self.over(rr - r, lvl, h, r * 0.55)
        ph = (np.arctan2(y, x * hand) + np.radians(turn)) / (2 * np.pi)
        pitch = r * 0.92 / turns
        g = np.abs(((rr / pitch - ph) % 1.0) - 0.5) * pitch
        k = smooth01((r * 0.9 - rr) / 0.02) * smooth01((rr - pitch * 0.35) / 0.01)
        self.D[...] -= (deep * self.s * np.maximum(0, 1 - g / groove) * k).astype(np.float32)

    def tooth_row(self, di, upper, mid, width, long, lvl, h, umax, gap=0.004, split=False, fangs=None):
        """Teeth along one side of a mouth. di = distance from the mouth's edge (minus inside); mid = its middle line.
        split: a gap falls on the face's middle line instead of a tooth. fangs: {tooth number: extra length}."""
        k = np.floor(self.u / width + (0.0 if split else 0.5))
        c = width * (k + (0.5 if split else 0.0))
        x = np.abs(self.u - c) - (width / 2 - gap)
        ln = np.full(self.u.shape, long, np.float32)
        for i, extra in (fangs or {}).items():
            ln = np.where(k == i, ln + extra, ln)
        y = -di - ln
        q = 0.016  # rounded corners
        d = np.hypot(np.maximum(x + q, 0), np.maximum(y + q, 0)) + np.minimum(np.maximum(x, y) + q, 0) - q
        m = ((self.v - mid) * (1 if upper else -1) > 0) & (di < 0.012) & (np.abs(c) < umax)
        self.up(np.where(m, d, FAR), lvl, h, 0.017)
        self.T[...] = np.where(m & (d < -0.001), 1.0, self.T)
        self.K[...] = np.where(m & (d < 0), 0.0, self.K)
