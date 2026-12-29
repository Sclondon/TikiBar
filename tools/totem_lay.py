# Where each spot of a carved totem lies on the sheet the four share (textures/totems*.png): four upright strips, a to d;
# across a strip = once round (the back at its edges, more room for the front), up it = up the log.
import numpy as np
from totem_skin import blur

N = 1536                # the sheet, in pixels
STRIP, PAD = N // 4, 8
CAP = 128               # rows at the head of a strip for the top end


class Lay:
    """Where each spot of a skin goes on its strip: along(u) and up(v) in pixels, and back again."""

    def __init__(self, S, strip):
        H, W = S.R.shape
        self.H, self.W = H, W
        R = blur(S.fine, .012 / S.cz, .012 / S.cx)
        dth = 2 * np.pi / W
        ds = np.hypot(R * dth, np.roll(R, -1, 1) - R)
        ds = blur(ds, .06 / S.cz, 1)
        a = np.abs(S.th)
        ds *= (.40 + .60 / (1 + np.exp((a - 1.9) / .16)))[None, :]
        c = np.concatenate([np.zeros((H, 1), np.float32), np.cumsum(ds, 1)], 1)
        self.edge = c / c[:, -1:]                      # (H, W + 1): share of the way round at each column's left edge
        up = np.hypot(np.gradient(R, axis=0), S.cz)[:, a < 1.3]
        up = np.percentile(up, 80, axis=1)
        up = np.convolve(np.pad(up, 20, mode="edge"), np.ones(41) / 41, "valid")
        c = np.concatenate([[0], np.cumsum(up)])
        self.rise = c / c[-1]
        self.x0, self.w = strip * STRIP + PAD, STRIP - 2 * PAD
        self.y0, self.h = PAD, N - CAP - 2 * PAD

    def to_px(self, row, column):
        """row 0..H, column 0..W (cell edges) -> pixels on the sheet, y up."""
        r = np.clip(row, 0, self.H - 1.001)
        r0 = np.floor(r).astype(int)
        f = r - r0
        c = np.clip(column, 0, self.W)
        c0 = np.minimum(np.floor(c).astype(int), self.W - 1)
        g = c - c0
        e = self.edge
        a = e[r0, c0] * (1 - g) + e[r0, c0 + 1] * g
        b = e[r0 + 1, c0] * (1 - g) + e[r0 + 1, c0 + 1] * g
        return self.x0 + (a * (1 - f) + b * f) * self.w, self.y0 + np.interp(row, np.arange(self.H + 1), self.rise) * self.h

    def cells(self):
        """For every pixel of the strip below the end square: which (row, column) of the skin it shows."""
        ny = self.h + 2 * PAD
        y = (np.arange(ny) + .5 - PAD) / self.h
        rows = np.interp(y, self.rise, np.arange(self.H + 1)) - .5
        x = (np.arange(STRIP) + .5 - PAD) / self.w
        out = np.zeros((ny, STRIP), np.float32)
        for i, r in enumerate(rows):
            e = self.edge[int(np.clip(round(r), 0, self.H - 1))]
            out[i] = np.interp(x % 1.0, e, np.arange(self.W + 1)) + np.floor(x) * self.W
        return np.repeat(rows[:, None], STRIP, 1).astype(np.float32), out - .5
