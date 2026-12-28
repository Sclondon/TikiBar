# Lays a fine carving's relief into a normal picture for a light mesh, pixel by pixel (no rays, so no misses).
import numpy as np


def lay_relief(o, want, x0, y0, sheet, uv=None):
    """want (rows, cols, 3) = the way the carving truly faces at each pixel of the block whose lower left corner is x0, y0
    on a sheet of (wide, high) pixels. Gives the same told in the light mesh's own terms (a tangent space normal map)."""
    ny, nx = want.shape[:2]
    me = o.data
    me.calc_tangents(uvmap="UVMap")
    n = len(me.loops)
    get = lambda src, a, k: (src.foreach_get(a, b := np.zeros(n * k, np.float32)), b.reshape(n, k))[1]
    Nl, Tl, sg = get(me.loops, "normal", 3), get(me.loops, "tangent", 3), get(me.loops, "bitangent_sign", 1)[:, 0]
    if uv is None:
        uv = np.zeros(n * 2, np.float32)
        me.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(n, 2) * np.array(sheet, np.float32)
    uv = uv - np.array((x0, y0), np.float32)
    acc_n, acc_t = np.zeros((ny, nx, 3), np.float32), np.zeros((ny, nx, 3), np.float32)
    acc_s = np.zeros((ny, nx), np.float32)
    for f in range(0, n, 3):
        a, b, c = uv[f], uv[f + 1], uv[f + 2]
        lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1
        hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
        lo, hi = np.maximum(lo, 0), np.minimum(hi, (nx, ny))
        if (hi <= lo).any():
            continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-6:
            continue
        v = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / det
        w = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / det
        u = 1 - v - w
        m = (u > -.02) & (v > -.02) & (w > -.02)
        if not m.any():
            continue
        s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        k = np.stack([u, v, w], -1)[m].astype(np.float32)
        acc_n[s][m] = k @ Nl[f:f + 3]
        acc_t[s][m] = k @ Tl[f:f + 3]
        acc_s[s][m] = sg[f]
    miss = acc_s == 0
    acc_n /= np.linalg.norm(acc_n, axis=-1, keepdims=True) + 1e-9
    acc_t -= acc_n * (acc_n * acc_t).sum(-1, keepdims=True)
    acc_t /= np.linalg.norm(acc_t, axis=-1, keepdims=True) + 1e-9
    B = np.cross(acc_n, acc_t) * acc_s[..., None]
    out = np.stack([(want * acc_t).sum(-1), (want * B).sum(-1), np.maximum((want * acc_n).sum(-1), .25)], -1)
    out[miss] = (0, 0, 1)
    print("  relief: pixels off the mesh", round(100 * miss.mean(), 2), "%")
    me.free_tangents()
    return out / np.linalg.norm(out, axis=-1, keepdims=True)
