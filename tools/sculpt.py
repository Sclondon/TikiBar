# A small clay kit (numpy only) for the tiki mugs. A lump of clay is a block of little cells, each holding how far it is
# from the skin (minus inside) and what colour the clay is there. Shapes are pressed on, blended in or cut away; then the
# skin is taken off as a mesh, and any spot on it can be asked for its true facing, its colour and how hollow or proud it
# lies (for the glaze). Metres; z up, the front to -Y.
import numpy as np

FAR = 1.0


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def curve(pts, n=8):
    p = np.asarray(pts, float)
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])


def turn(x=0, y=0, z=0):
    """A turning about x, then y, then z, in degrees."""
    a, b, c = np.radians([x, y, z])
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


class Clay:
    def __init__(self, lo, hi, cell=.0008, colour="ffffff", rough=.2):
        self.lo, self.cell = np.array(lo, float), cell
        self.n = np.ceil((np.array(hi) - self.lo) / cell).astype(int) + 1
        self.ax = [np.float32(self.lo[i] + np.arange(self.n[i]) * cell) for i in range(3)]
        self.D = np.full(self.n, FAR, np.float32)
        self.C = np.empty((*self.n, 4), np.float32)  # colour and roughness
        self.C[:] = (*rgb(colour), rough)

    # ---------------- shapes: each gives (where, distance)
    def box(self, lo, hi, pad=.006):
        s = []
        for i in range(3):
            a = int(np.clip(np.floor((lo[i] - pad - self.lo[i]) / self.cell), 0, self.n[i]))
            b = int(np.clip(np.ceil((hi[i] + pad - self.lo[i]) / self.cell) + 1, 0, self.n[i]))
            s.append(slice(a, max(a, b)))
        return tuple(s)

    def grid(self, s):
        return (self.ax[0][s[0]][:, None, None], self.ax[1][s[1]][None, :, None], self.ax[2][s[2]][None, None, :])

    def all(self):
        return (slice(None),) * 3

    def ell(self, c, r, rot=None, pad=.008):
        c, r = np.array(c, float), np.array(r, float) * np.ones(3)
        R = np.eye(3) if rot is None else rot
        e = np.sqrt(((R * r) ** 2).sum(1))
        s = self.box(c - e, c + e, pad)
        x, y, z = self.grid(s)
        x, y, z = x - c[0], y - c[1], z - c[2]
        q = [R[0, i] * x + R[1, i] * y + R[2, i] * z for i in range(3)]
        k0 = np.sqrt(sum((q[i] / r[i]) ** 2 for i in range(3)))
        k1 = np.sqrt(sum((q[i] / r[i] ** 2) ** 2 for i in range(3)))
        return s, (k0 * (k0 - 1) / np.maximum(k1, 1e-5)).astype(np.float32)

    def chain(self, pts, n=8, pad=.008, flat=None):
        """A tube along (x, y, z, radius) points. flat = (direction, share): pressed thinner that way."""
        p = curve(pts, n) if n else np.asarray(pts, float)
        r = p[:, 3].max()
        s = self.box(p[:, :3].min(0) - r, p[:, :3].max(0) + r, pad)
        x, y, z = self.grid(s)
        best = np.full([k.stop - k.start for k in s], FAR, np.float32)
        for a, b in zip(p[:-1], p[1:]):
            e = b[:3] - a[:3]
            L = max((e * e).sum(), 1e-12)
            t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1] + (z - a[2]) * e[2]) / L, 0, 1)
            q = (x - a[0] - t * e[0], y - a[1] - t * e[1], z - a[2] - t * e[2])
            l2 = q[0] ** 2 + q[1] ** 2 + q[2] ** 2
            k = 1
            if flat is not None:
                f = np.array(flat[0], float)
                f /= np.linalg.norm(f)
                l2 = l2 + (q[0] * f[0] + q[1] * f[1] + q[2] * f[2]) ** 2 * (1 / flat[1] ** 2 - 1)
                k = flat[1] ** .5
            best = np.minimum(best, (np.sqrt(l2) - a[3] - t * (b[3] - a[3])) * k)
        return s, best

    def blade(self, pts, side, thick, n=8, rnd=.0008, pad=.008, cup=0.0):
        """A leaf, feather or fin: (x, y, z, half width) along its middle; `side` = the way it is wide.
        cup: its edges bend by this share of their reach."""
        p = curve(pts, n)
        w = p[:, 3].max() + thick
        s = self.box(p[:, :3].min(0) - w, p[:, :3].max(0) + w, pad)
        x, y, z = self.grid(s)
        best = np.full([k.stop - k.start for k in s], FAR, np.float32)
        for a, b in zip(p[:-1], p[1:]):
            e = b[:3] - a[:3]
            L = max((e * e).sum(), 1e-12)
            t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1] + (z - a[2]) * e[2]) / L, 0, 1)
            q = (x - a[0] - t * e[0], y - a[1] - t * e[1], z - a[2] - t * e[2])
            T = e / np.sqrt(L)
            B = np.array(side, float) - T * (T @ np.array(side, float))
            B /= np.linalg.norm(B)
            N = np.cross(T, B)
            u = np.abs(q[0] * B[0] + q[1] * B[1] + q[2] * B[2])
            m = np.abs(q[0] * N[0] + q[1] * N[1] + q[2] * N[2] - cup * u)
            v = np.abs(q[0] * T[0] + q[1] * T[1] + q[2] * T[2])
            W = a[3] + t * (b[3] - a[3])
            th = thick * (1 - .45 * np.clip(u / np.maximum(W, 1e-5), 0, 1) ** 2)
            d = np.sqrt(np.maximum(u - W + rnd, 0) ** 2 + np.maximum(m - th + rnd, 0) ** 2 + v ** 2) - rnd
            best = np.minimum(best, d)
        return s, best

    def lathe(self, prof, pad=.008, at=(0, 0), squash=(1, 1)):
        """A turned shape: (radius, height) points of its outline, closed on the middle line."""
        p = np.array(prof, float)
        R = p[:, 0].max()
        s = self.box((at[0] - R * squash[0], at[1] - R * squash[1], p[:, 1].min()),
                     (at[0] + R * squash[0], at[1] + R * squash[1], p[:, 1].max()), pad)
        x, y, z = self.grid(s)
        r = np.sqrt(((x - at[0]) / squash[0]) ** 2 + ((y - at[1]) / squash[1]) ** 2)
        zz = z[0, 0]
        rr = np.arange(0, r.max() + self.cell, self.cell * .5)
        U, V = np.meshgrid(rr, zz, indexing="ij")
        full = np.vstack([p, np.stack([-p[::-1, 0], p[::-1, 1]], 1)])
        d = poly2(full, U, V)
        i = np.clip(r / (self.cell * .5), 0, len(rr) - 1.001)
        a = i.astype(int)
        f = (i - a)[..., 0][..., None].astype(np.float32)
        a = a[..., 0]
        return s, (d[a] * (1 - f) + d[a + 1] * f) * min(squash)

    def round_log(self, R, tall, lean=.75):
        """A carve.Log's sheet of radii (rows up, columns round from the back by +X), metres, wrapped round the middle."""
        H, W = R.shape
        s = self.box((-R.max(), -R.max(), 0), (R.max(), R.max(), tall))
        x, y, z = self.grid(s)
        r = np.sqrt(x * x + y * y)
        th = np.arctan2(x, -y)
        c = (th + np.pi) / (2 * np.pi) * W - .5
        row = np.clip(z / tall * H - .5, 0, H - 1.001)
        Rs = sheet_at(R, np.broadcast_to(row, np.broadcast_shapes(c.shape, z.shape)), np.broadcast_to(c, np.broadcast_shapes(c.shape, z.shape)))
        return s, np.maximum((r - Rs) * lean, np.maximum(-z, z - tall)).astype(np.float32), (row, c)

    # ---------------- pressing on and cutting
    def add(self, sd, colour=None, rough=None, k=0.0):
        s, d = sd[0], sd[1]
        a = self.D[s]
        if k > 0:
            h = np.clip(.5 + .5 * (a - d) / k, 0, 1)
            new = a + (d - a) * h - k * h * (1 - h)
        else:
            h = None
            new = np.minimum(a, d)
        if colour is not None:
            w = smooth01(.5 + (a - d) / (2 * self.cell))[..., None]
            c = self.C[s]
            to = np.array((*rgb(colour), .2 if rough is None else rough), np.float32)
            if rough is None:
                c[..., :3] += (to[:3] - c[..., :3]) * w
            else:
                c += (to - c) * w
        self.D[s] = new
        return self

    def cut(self, sd, colour=None, rough=None, k=0.0):
        s, d = sd[0], -sd[1]
        a = self.D[s]
        if k > 0:
            h = np.clip(.5 - .5 * (a - d) / k, 0, 1)
            new = a + (d - a) * h + k * h * (1 - h)
        else:
            new = np.maximum(a, d)
        if colour is not None:
            self.stain((s, -d - 1.6 * self.cell), colour, rough, self.cell)
        self.D[s] = new
        return self

    def hollow(self, sd, above, colour, rough=None, k=.004):
        """The vessel's inside. The drink hides all but its top, so it is only cut down to `above`."""
        s, d = sd
        z = self.grid(s)[2]
        return self.cut((s, np.maximum(d, above - z).astype(np.float32)), colour, rough, k)

    def stain(self, sd, colour, rough=None, soft=None, much=1.0):
        s, d = sd[0], sd[1]
        w = (smooth01(.5 - d / (2 * (soft or self.cell))) * much)[..., None]
        c = self.C[s]
        c[..., :3] += (rgb(colour) - c[..., :3]) * w
        if rough is not None:
            c[..., 3:] += (rough - c[..., 3:]) * w
        return self

    def swell(self, s, h):
        """Moves the skin out by h (a block of heights in metres)."""
        self.D[s] -= h
        return self

    def soften(self, cells=1.0):
        for ax in range(3):
            self.D = blur1(self.D, cells, ax)
        return self

    # ---------------- the skin
    def mesh(self):
        """Surface nets: (points, quads), wound to face out."""
        D, n = self.D, self.n
        # two lumps touching only corner to corner would share an edge between four faces: join them there
        for _ in range(12):
            S, many = D < 0, 0
            for a, b in ((0, 1), (0, 2), (1, 2)):
                q = lambda i, j: tuple(slice(i, n[a] - 1 + i) if x == a else slice(j, n[b] - 1 + j) if x == b else slice(None) for x in range(3))
                s = [S[q(0, 0)], S[q(1, 1)], S[q(0, 1)], S[q(1, 0)]]
                for i, j, u, v in ((0, 1, 2, 3), (2, 3, 0, 1)):
                    m = s[i] & s[j] & ~s[u] & ~s[v]
                    many += int(m.sum())
                    for w in ((0, 0), (1, 1), (0, 1), (1, 0))[u:u + 1]:
                        k = D[q(*w)]
                        k[m] = -1e-5
            if not many:
                break
        S = D < 0
        cor = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        cnt = np.zeros(n - 1, np.int8)
        for i, j, k in cor:
            cnt += S[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k]
        act = np.argwhere((cnt > 0) & (cnt < 8))
        idx = np.full(n - 1, -1, np.int32)
        idx[tuple(act.T)] = np.arange(len(act))
        acc, num = np.zeros((len(act), 3), np.float32), np.zeros(len(act), np.float32)
        for a in cor:
            for ax in range(3):
                if a[ax]:
                    continue
                b = list(a)
                b[ax] = 1
                va = D[tuple((act + a).T)]
                vb = D[tuple((act + b).T)]
                m = (va < 0) != (vb < 0)
                t = np.where(m, va / np.where(m, va - vb, 1), 0)
                p = np.tile(np.array(a, np.float32), (len(act), 1))
                p[:, ax] = t
                acc[m] += p[m]
                num[m] += 1
        P = (act + acc / num[:, None]) * self.cell + self.lo
        quads = []
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            sl = [slice(1, -1)] * 3
            sl[ax] = slice(0, -1)
            sm = [slice(1, -1)] * 3
            sm[ax] = slice(1, None)
            A, B = S[tuple(sl)], S[tuple(sm)]
            for flip, m in ((False, A & ~B), (True, ~A & B)):
                e = np.argwhere(m)
                o = np.ones(3, int)
                o[ax] = 0
                e = e + o
                du, dv = np.zeros(3, int), np.zeros(3, int)
                du[u], dv[v] = 1, 1
                q = [e - du - dv, e - dv, e, e - du]
                q = np.stack([idx[tuple(c.T)] for c in q], 1)
                quads.append(q[:, ::-1] if flip else q)
        P, F = P.astype(np.float32), np.concatenate(quads)
        # bubbles shut inside the clay, and crumbs, are left out
        lab = np.arange(len(P))
        while True:
            m = lab[F].min(1)
            new = lab.copy()
            for j in range(4):
                np.minimum.at(new, F[:, j], m)
            new = new[new]
            if (new == lab).all():
                break
            lab = new
        big = np.bincount(lab[F[:, 0]]).argmax()
        F = F[lab[F[:, 0]] == big]
        used = np.unique(F)
        to = np.zeros(len(P), np.int64)
        to[used] = np.arange(len(used))
        return P[used], to[F]

    # ---------------- asking about spots on it
    def at(self, vol, p):
        q = (p - self.lo) / self.cell
        q = np.clip(q, 0, self.n - 1.001)
        a = q.astype(np.int32)
        f = (q - a).astype(np.float32)
        out = 0
        for i in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    w = np.abs(1 - i - f[:, 0]) * np.abs(1 - j - f[:, 1]) * np.abs(1 - k - f[:, 2])
                    v = vol[a[:, 0] + i, a[:, 1] + j, a[:, 2] + k]
                    out = out + v * (w if v.ndim == 1 else w[:, None])
        return out

    def slope(self, p, e=None):
        e = e or self.cell * .9
        g = np.stack([self.at(self.D, p + np.eye(3)[i] * e) - self.at(self.D, p - np.eye(3)[i] * e) for i in range(3)], -1)
        return g / (2 * e)

    def settle(self, p, steps=5, most=.004):
        """Moves spots near the skin onto it."""
        q = p.copy()
        for _ in range(steps):
            g = self.slope(q)
            d = self.at(self.D, q)[:, None] * g / np.maximum((g * g).sum(-1, keepdims=True), .05)
            q = q - np.clip(d, -most, most)
        far = np.linalg.norm(q - p, axis=1) > most * 1.5
        q[far] = p[far]
        return q

    def face_on(self, p, n, reach=.0036, step=.0003):
        """Where the skin lies in front of or behind each spot p, looking along its facing n (a leaf lying on a mug, not
        the mug under it). Spots with no skin there are settled the plain way."""
        ts = np.arange(reach, -reach - 1e-9, -step)
        best, at = np.full(len(p), 9., np.float32), np.zeros(len(p), np.float32)
        last = self.at(self.D, p + n * ts[0])
        for a, b in zip(ts[:-1], ts[1:]):
            now = self.at(self.D, p + n * b)
            hit = (last > 0) & (now <= 0)
            t = b + (a - b) * (-now / np.maximum(last - now, 1e-9))
            m = hit & (np.abs(t) < best)
            best[m], at[m] = np.abs(t[m]), t[m]
            last = now
        q = p + n * at[:, None]
        none = best > 8
        if none.any():
            q[none] = self.settle(p[none])
        return q

    def hollows(self, sizes):
        """For each size: how much more clay than air lies round every cell; on the skin 0 = flat, + = a hollow, - = an edge."""
        S = np.clip(.5 - self.D / (2 * self.cell), 0, 1).astype(np.float32)
        out = []
        for r in sizes:
            b = S
            for ax in range(3):
                b = blur1(b, r / self.cell, ax)
            out.append((b - .5) * 2)
        return out


def blur1(a, sigma, ax):
    """Three box blurs along one way, near enough to a round one."""
    w = max(1, int(round(sigma * 1.0)))
    if w < 1 or sigma < .4:
        return a
    n = 2 * w + 1
    for _ in range(3 if sigma < 6 else 2):
        p = [(0, 0)] * a.ndim
        p[ax] = (w + 1, w)
        c = np.cumsum(np.pad(a, p, mode="edge"), axis=ax, dtype=np.float64 if a.shape[ax] > 400 else np.float32)
        hi = np.take(c, range(n, c.shape[ax]), axis=ax)
        lo = np.take(c, range(0, c.shape[ax] - n), axis=ax)
        a = ((hi - lo) / n).astype(np.float32)
    return a


def poly2(p, U, V):
    best = np.full(U.shape, FAR, np.float32)
    ins = np.zeros(U.shape, bool)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0)):
        ex, ey = bx - ax, by - ay
        L = ex * ex + ey * ey
        if L < 1e-16:
            continue
        t = np.clip(((U - ax) * ex + (V - ay) * ey) / L, 0, 1)
        best = np.minimum(best, (U - ax - t * ex) ** 2 + (V - ay - t * ey) ** 2)
        if ay != by:
            ins ^= (V >= min(ay, by)) & (V < max(ay, by)) & (U < ax + (V - ay) / (by - ay) * ex)
    best = np.sqrt(best)
    return np.where(ins, -best, best).astype(np.float32)


def sheet_at(a, y, x):
    H, W = a.shape
    y0, x0 = np.floor(y).astype(np.int32), np.floor(x).astype(np.int32)
    fy, fx = (y - y0).astype(np.float32), (x - x0).astype(np.float32)
    y1 = np.minimum(y0 + 1, H - 1)
    return (a[y0, x0 % W] * (1 - fx) + a[y0, (x0 + 1) % W] * fx) * (1 - fy) + (a[y1, x0 % W] * (1 - fx) + a[y1, (x0 + 1) % W] * fx) * fy


def noise3(p, size, seed):
    """Smooth noise at points, about `size` metres a lump, -1..1."""
    r = np.random.default_rng(seed)
    N = 32
    g = r.uniform(-1, 1, (N, N, N)).astype(np.float32)
    q = p / np.array(size) + 100
    a = np.floor(q).astype(int)
    f = smooth01(q - a).astype(np.float32)
    out = 0
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                w = np.abs(1 - i - f[..., 0]) * np.abs(1 - j - f[..., 1]) * np.abs(1 - k - f[..., 2])
                out = out + w * g[(a[..., 0] + i) % N, (a[..., 1] + j) % N, (a[..., 2] + k) % N]
    return out


def etch(clay, fn, reach=.004, where=None):
    """Works the skin by a height in metres given by fn(points, colours)."""
    m = np.abs(clay.D) < reach
    if where is not None:
        m &= where
    p = (np.argwhere(m) * clay.cell + clay.lo).astype(np.float32)
    clay.D[m] -= fn(p, clay.C[m]).astype(np.float32)
