# Draws a model's symbol for the pickers from the model itself: seen from the front, traced to a few-cornered shape.
import numpy as np
from sculpt import blur1


def trace(mask, tol=.9):
    """The outlines of the filled places of a mask, as few-cornered loops (outer ones and holes alike), biggest first."""
    M_ = np.pad(mask, 1)
    nxt = {}
    ys, xs = np.nonzero(M_)
    for y, x in zip(ys, xs):  # each filled cell's open sides, walked with the filled side on the left
        for a, b, o in (((x, y), (x + 1, y), (y - 1, x)), ((x + 1, y), (x + 1, y + 1), (y, x + 1)),
                        ((x + 1, y + 1), (x, y + 1), (y + 1, x)), ((x, y + 1), (x, y), (y, x - 1))):
            if not M_[o]:
                nxt.setdefault(a, []).append(b)
    loops = []
    while nxt:
        a = next(iter(nxt))
        loop = [a]
        while True:
            b = nxt[loop[-1]].pop()
            if not nxt[loop[-1]]:
                del nxt[loop[-1]]
            if b == loop[0]:
                break
            loop.append(b)
        q = np.array(loop, float) - 1
        for _ in range(3):  # takes the stairs out
            q = (np.roll(q, 1, 0) + q * 2 + np.roll(q, -1, 0)) / 4
        area = .5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        k = len(q) // 2
        r = fewer(list(q[:k + 1]), tol)[:-1] + fewer(list(q[k:]) + [q[0]], tol)[:-1]
        if len(r) > 2:
            loops.append((area, np.array(r)))
    return sorted(loops, key=lambda l: -abs(l[0]))


def fewer(p, tol):
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    e = b - a
    L = np.linalg.norm(e)
    d = [abs(e[0] * (q[1] - a[1]) - e[1] * (q[0] - a[0])) / L if L > 1e-6 else np.linalg.norm(q - a) for q in p]
    k = int(np.argmax(d))
    return [a, b] if d[k] < tol else fewer(p[:k + 1], tol)[:-1] + fewer(p[k:], tol)


def outline(V, F, U, C, least, dark=.72, crumbs=26):
    """How the picker draws a thing: its silhouette from the front (-Y), and its dark cuts and markings.
    V corners, F triangles, U each corner's place on the picture C; least = the size that fills the box."""
    U = np.asarray(U).reshape(-1, 3, 2)
    CH, CW = C.shape[:2]
    H, foot = V[:, 2].max() - V[:, 2].min(), V[:, 2].min()
    W = V[:, 0].max() - V[:, 0].min()
    size = max(H, W, least)
    N = 200
    mx = (V[:, 0].max() + V[:, 0].min()) / 2
    P = np.stack([(V[:, 0] - mx) / size + .5, .5 + (H / 2 + foot - V[:, 2]) / size, -V[:, 1]], 1)
    P[:, :2] *= N
    depth = np.full((N, N), -9.)
    lum = np.zeros((N, N))
    for f, u in zip(F, U):
        a, b, c = P[list(f)]
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if det >= -1e-9:  # turned away
            continue
        lo = np.maximum(np.floor(np.min([a, b, c], 0)[:2]).astype(int), 0)
        hi = np.minimum(np.ceil(np.max([a, b, c], 0)[:2]).astype(int) + 1, N)
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        v = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / det
        w = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / det
        m = (v >= -.01) & (w >= -.01) & (v + w <= 1.01)
        z = a[2] + v * (b[2] - a[2]) + w * (c[2] - a[2])
        s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        m &= z > depth[s]
        uv = u[0] + v[..., None] * (u[1] - u[0]) + w[..., None] * (u[2] - u[0])
        px = C[np.clip((uv[..., 1] * CH).astype(int), 0, CH - 1), np.clip((uv[..., 0] * CW).astype(int), 0, CW - 1), :3].mean(-1)
        depth[s] = np.where(m, z, depth[s])
        lum[s] = np.where(m, px, lum[s])
    solid = depth > -8
    def blur(a, r):
        for ax in (0, 1):
            a = blur1(a.astype(np.float32), r, ax)
        return a
    soft = blur(lum, 1.2)
    around = blur(np.where(solid, lum, 0), 16) / np.maximum(blur(solid, 16), .05)
    marks = solid & (soft < around * dark) & (blur(solid, 2) > .97)
    body = [l for l in trace(solid, .7) if abs(l[0]) > 14]
    cuts = [l for l in trace(marks, .8) if l[0] > crumbs][:26]
    flat = lambda q: [[round(float(x) / N, 3), round(float(y) / N, 3)] for x, y in q]
    return {"body": flat(body[0][1]), "holes": [flat(l[1]) for l in body[1:] if l[0] < 0], "cuts": [flat(l[1]) for l in cuts], "clear": False,
            "also": [flat(l[1]) for l in body[1:] if l[0] > 0][:24]}
