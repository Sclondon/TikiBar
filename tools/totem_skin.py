# From a carved Log to a whole skin: mirror it, take the evenness off, work the wood (gouge marks, grain, checks), and
# find the shade in the cuts and the wear on the edges.
import numpy as np
from carve import smooth01


def noise(shape, fy, fx, seed):
    """Smooth noise that joins up round the log: about fy waves up and fx round. Mean 0, spread 1."""
    r = np.random.default_rng(seed)
    f = np.fft.rfft2(r.standard_normal(shape).astype(np.float32))
    y = np.fft.fftfreq(shape[0])[:, None] * shape[0]
    x = np.fft.rfftfreq(shape[1])[None, :] * shape[1]
    n = np.fft.irfft2(f * np.exp(-((y / fy) ** 2 + (x / fx) ** 2)), shape).astype(np.float32)
    return (n - n.mean()) / (n.std() + 1e-9)


def blur(a, sy, sx):
    """Gaussian blur, sizes in cells; round the log it wraps, up it the edges are held."""
    p = int(min(sy * 3 + 1, a.shape[0] - 1))
    b = np.pad(a, ((p, p), (0, 0)), mode="edge")
    y = np.fft.fftfreq(b.shape[0])[:, None]
    x = np.fft.rfftfreq(b.shape[1])[None, :]
    g = np.exp(-2 * np.pi ** 2 * ((sy * y) ** 2 + (sx * x) ** 2))
    return np.fft.irfft2(np.fft.rfft2(b) * g, b.shape).astype(np.float32)[p:-p]


def sample(a, y, x):
    """Bilinear, wrapping round. Works on (H, W) or (H, W, n)."""
    H, W = a.shape[:2]
    y = np.clip(y, 0, H - 1.001)
    y0, x0 = np.floor(y).astype(np.int32), np.floor(x).astype(np.int32)
    fy, fx = (y - y0).astype(np.float32), (x - x0).astype(np.float32)
    if a.ndim == 3:
        fy, fx = fy[..., None], fx[..., None]
    y1 = np.minimum(y0 + 1, H - 1)
    return (a[y0, x0 % W] * (1 - fx) + a[y0, (x0 + 1) % W] * fx) * (1 - fy) + \
        (a[y1, x0 % W] * (1 - fx) + a[y1, (x0 + 1) % W] * fx) * fy


def col(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


class Skin:
    """Angle 0 = the front (-Y), columns go from the back round toward +X. R = radius, P = points (rows, cols, 3)."""

    def __init__(self, log, seed, limit=0.45, droop=0.20):
        def full(a):
            return np.concatenate([a[:, ::-1], a], 1)
        D, T, K, E = full(log.D), full(log.tint), full(log.dark), full(log.etch)
        H, W = D.shape
        cz, cx = log.tall / H, 2 * np.pi * log.r0 / W  # metres a cell
        self.log, self.cz, self.cx = log, cz, cx
        # a hand's unevenness: the drawing itself wanders by a few millimetres
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        wy = noise((H, W), log.tall * 2.2, 5, seed) * 0.0035 / cz
        wx = noise((H, W), log.tall * 2.2, 5, seed + 1) * 0.0035 / cx
        self.wander = (yy + wy, xx + wx)
        D, T, K, E = (sample(a, yy + wy, xx + wx) for a in (D, T, K, E))
        D = blur(D, 0.0021 / cz, 0.0021 / cx)
        E = blur(E, 0.0021 / cz, 0.0021 / cx)
        # gouge marks: shallow scoops, longer up the log than round it
        g = np.abs(noise((H, W), log.tall * 16, 2 * np.pi * log.r0 * 34, seed + 2))
        R = log.prof[:, None] + D - 0.0011 * np.exp(-g * 2.2)
        # nothing past the limit at the sides: ease it under
        th = np.linspace(-np.pi, np.pi, W, endpoint=False).astype(np.float32) + np.pi / W
        lim = limit + 0.08 * np.maximum(np.cos(th), 0)[None, :] ** 2
        self.fine = np.where(R > lim - 0.02, lim - 0.02 + 0.02 * np.tanh((R - lim + 0.02) / 0.02), R).astype(np.float32)
        self.plain = self.fine  # what the light mesh follows
        self.fine = self.fine - E
        # checks: a few long cracks that follow the grain
        circ = 2 * np.pi * log.r0
        self.grain = noise((H, W), log.tall * 1.5, circ * 55, seed + 3)
        c = noise((H, W), log.tall * 0.9, circ * 12, seed + 4)
        self.crack = np.maximum(0, 1 - np.abs(c) / 0.05) * smooth01((noise((H, W), log.tall * .9, 6, seed + 5) - 0.9) / 0.5)
        self.R = self.fine + 0.0007 * self.grain - 0.004 * self.crack
        self.T, self.K, self.th = T, K, th
        # what stands out leans down a little, so brows, lips and noses overhang as carved ones do
        ends = smooth01((log.z - 0.03) / 0.15) * smooth01((log.tall - 0.02 - log.z) / 0.15)
        out = blur(self.plain, .006 / cz, .006 / cx) - blur(self.plain, 0.06 / cz, 0.06 / cx)
        self.drop = -droop * np.clip(out, -0.05, 0.08) * ends[:, None]
        self.P = self.points(self.R)

    def points(self, R):
        s, c = np.sin(self.th)[None, :], np.cos(self.th)[None, :]
        return np.stack([R * s, -R * c, self.log.z[:, None] + self.drop], -1)

    def normals(self, P=None):
        P = self.P if P is None else P
        n = np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0))
        return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)

    def shade(self):
        """Open sky seen from each spot, 0..1: looks along 12 ways over the carving for what stands in the light."""
        q = 2  # worked at half size
        R = blur(self.fine, 1, 1)[::q, ::q]
        cz, cx = self.cz * q, self.cx * q
        occ = np.zeros_like(R)
        for k in range(12):
            a = 2 * np.pi * k / 12
            hor = np.zeros_like(R)
            for s in (.004, .009, .016, .026, .04, .06, .09):
                dy, dx = int(round(np.sin(a) * s / cz)), int(round(np.cos(a) * s / cx))
                if dy == 0 and dx == 0:
                    continue
                m = np.roll(R, (-dy, -dx), (0, 1))
                if dy > 0:
                    m[-dy:] = R[-dy:]
                elif dy < 0:
                    m[:-dy] = R[:-dy]
                hor = np.maximum(hor, (m - R - s * s / (2 * self.log.r0) * np.cos(a) ** 2) / s)
            occ += np.sin(np.arctan(hor)) * (1.25 if np.sin(a) > .4 else 0.9)  # darker under what hangs over
        yy, xx = np.mgrid[0:self.R.shape[0], 0:self.R.shape[1]].astype(np.float32)
        return sample(np.clip(1 - occ / 12, 0, 1), (yy - .5) / q, (xx - .5) / q)

    def colour(self, tone=(1, 1, 1)):
        """Oiled dark wood: black-brown in the cuts, red-brown on the flats, honey where hands have worn the edges."""
        ao = self.ao = self.shade()
        cz, cx, F, g = self.cz, self.cx, self.fine, self.grain
        H, W = F.shape
        edge = (F - blur(F, .006 / cz, .006 / cx)) / .0022
        broad = (F - blur(F, .030 / cz, .030 / cx)) / .016
        patch = noise((H, W), self.log.tall * 5, 9, 77)
        rub = np.clip(.72 + .28 * noise((H, W), self.log.tall * 9, 16, 79), .15, 1.3)  # worn here, not there
        wear = np.clip((edge * .42 + broad * .50) * np.where(edge > 0, rub, 1), -1, 1.3)
        streak = noise((H, W), self.log.tall * .8, 2 * np.pi * self.log.r0 * 22, 78)
        base = col("77401f")[None, None] * np.ones((H, W, 1), np.float32)
        base = mix(base, col("5c2f16"), .30 + .22 * streak)
        base = mix(base, col("95592c"), .18 * patch + .10 * g)
        base = mix(base, col("c98a4a"), wear * .80 + .05 * patch)
        base = mix(base, col("e3b070"), wear - .75)
        base = mix(base, col("c9965a"), blur(self.T, 1.2, 1.2) * .62 * smooth01((ao - .25) / .4))
        # the walls of a cut were never handled: raw and dark below the worn edge
        flat = np.stack([np.sin(self.th), -np.cos(self.th)], -1)[None]
        lean = (self.normals(self.points(self.fine))[..., :2] * flat).sum(-1)
        base = mix(base, col("3a1a0c"), blur(smooth01((.62 - lean) / .42), 1.2, 1.2) * .82)
        base = mix(base, col("2a1309"), (1 - smooth01((ao - .12) / .72)) * .97)
        base = mix(base, col("140804"), self.K * .9)
        base = mix(base, col("1a0b05"), np.clip(-edge - .55, 0, 1) * .75 + self.crack * .8)
        base = base * (1 + .055 * g[..., None])
        return np.clip(base * np.array(tone, np.float32), 0, 1)
