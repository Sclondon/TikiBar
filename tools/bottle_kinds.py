# The bottles behind the bar: one row per kind. Read by make_bottle_atlas.py (the picture) and build_bottles.py (the
# shapes), so a kind's cell in the picture and its model always agree. The order fixes the cells: add new kinds at the
# end (up to 32). Sizes in life-size metres.
#
# r body radius, h total height, body where the shoulder starts, neck where the neck starts (both as a share of h),
# nr neck radius, cap (radius, height share, colour), sq 0 round .. 1 square, flat depth against width,
# waist (share of h, how much it pinches or bulges), glass tint above the liquid, liquid colour, fill (share of h),
# label (shape, paper, ink, centre share of h, half width m, half height m, emblem), extra marks.
COLS, ROWS = 8, 4


def k(name, liquid, **kw):
    d = dict(name=name, liquid=liquid, r=0.039, h=0.30, body=0.6, neck=0.72, nr=0.0145, cap=(0.0165, 0.11, "2a2320"),
             sq=0.0, flat=1.0, waist=None, glass="b9cfc6", fill=0.68,
             label=("rect", "efe3c4", "6b2f1c", 0.33, 0.036, 0.045, "sun"), wicker=False, neck_band=None)
    d.update(kw)
    return d


KINDS = [
    k("rum_white", "bccdc6", h=0.30, body=0.62, neck=0.74, cap=(0.0165, 0.1, "d8d4c8"),
      label=("rect", "f5f1e4", "1f5f7a", 0.34, 0.036, 0.046, "palm")),
    k("rum_gold", "e2a43a", h=0.29, r=0.041, body=0.55, neck=0.7, cap=(0.0165, 0.1, "c9a24a"),
      label=("arch", "f3e2b6", "9a4a1c", 0.31, 0.036, 0.05, "sun")),
    k("rum_dark", "4a1f0c", h=0.27, r=0.045, body=0.52, neck=0.72, nr=0.017, glass="6d5a40", cap=(0.02, 0.12, "3a2413"),
      label=("rect", "d9b36a", "2c170c", 0.29, 0.042, 0.042, "ship")),
    k("rum_overproof", "c9701c", h=0.32, r=0.036, body=0.68, neck=0.8, cap=(0.0165, 0.12, "b3261a"),
      label=("rect", "b3261a", "f6d77a", 0.38, 0.034, 0.062, "flame"), neck_band="b3261a"),
    k("rum_spiced", "a8501a", h=0.27, r=0.044, body=0.5, neck=0.7, nr=0.018, waist=(0.25, 0.07), cap=(0.02, 0.1, "8a6b3c"),
      label=("oval", "efd9a0", "7a2a14", 0.27, 0.04, 0.042, "anchor")),
    k("rum_coconut", "f6f3ec", h=0.29, r=0.04, body=0.6, neck=0.74, glass="f6f3ec", fill=0.86, cap=(0.0175, 0.12, "4a2c18"),
      label=("circle", "3b2413", "f6f3ec", 0.34, 0.036, 0.036, "palm")),
    k("cachaca", "cfd09c", h=0.31, r=0.036, body=0.66, neck=0.78, glass="a9c7a0", cap=(0.0165, 0.09, "2f7a3c"),
      label=("diamond", "f3cf3f", "1f6a3a", 0.36, 0.036, 0.056, "leaf")),
    k("gin", "a9c9ca", h=0.27, r=0.041, body=0.68, neck=0.76, sq=0.85, nr=0.016, cap=(0.0195, 0.1, "20333a"),
      label=("rect", "dfeceb", "20434d", 0.36, 0.03, 0.055, "star")),
    k("vodka", "b4c6d2", h=0.33, r=0.035, body=0.78, neck=0.83, cap=(0.0165, 0.08, "b9c3c9"),
      label=("rect", "ffffff", "2b4a86", 0.42, 0.03, 0.07, "diamond")),
    k("tequila_blanco", "bfd2c0", h=0.24, r=0.047, body=0.55, neck=0.66, sq=0.9, nr=0.018, cap=(0.024, 0.15, "8a5a30"),
      label=("rect", "f4f0dd", "2f7a74", 0.29, 0.034, 0.034, "agave")),
    k("tequila_reposado", "e0b35c", h=0.25, r=0.045, body=0.48, neck=0.68, nr=0.018, waist=(0.42, -0.06),
      cap=(0.024, 0.15, "6b4022"), label=("arch", "e9d3a0", "8c3a1c", 0.27, 0.036, 0.036, "agave")),
    k("mezcal", "c9c49c", h=0.29, r=0.042, body=0.42, neck=0.7, glass="93a88f", cap=(0.0185, 0.1, "1c1a18"),
      label=("rect", "2a2624", "e8d9b4", 0.24, 0.038, 0.038, "moon"), neck_band="e8d9b4"),
    k("bourbon", "a8541a", h=0.25, r=0.046, body=0.58, neck=0.68, sq=0.7, flat=0.8, nr=0.018, cap=(0.0225, 0.14, "7a1f16"),
      label=("rect", "f0dfb4", "4a2412", 0.31, 0.04, 0.036, "barrel"), neck_band="7a1f16"),
    k("rye", "b8641f", h=0.29, r=0.039, body=0.63, neck=0.74, cap=(0.017, 0.11, "2c4a34"),
      label=("rect", "dcd2a8", "2c4a34", 0.33, 0.036, 0.052, "wheat")),
    k("scotch", "cf8a2e", h=0.29, r=0.042, body=0.66, neck=0.74, sq=0.55, glass="4f6a4a", cap=(0.0175, 0.1, "1c2430"),
      label=("diamond", "ece6d2", "1c2f55", 0.35, 0.036, 0.055, "crown")),
    k("cognac", "8c3a12", h=0.24, r=0.056, body=0.3, neck=0.62, flat=0.62, nr=0.016, cap=(0.0215, 0.18, "c49a3f"),
      label=("oval", "e6c77c", "4a1c10", 0.27, 0.036, 0.026, "grapes")),
    k("pisco", "d2d6a6", h=0.27, r=0.046, body=0.36, neck=0.72, glass="c2d3ad", cap=(0.0165, 0.1, "b0452a"),
      label=("circle", "b0452a", "f5e8c6", 0.25, 0.034, 0.034, "bird")),
    k("curacao_orange", "ea7a1c", h=0.28, r=0.043, body=0.5, neck=0.7, waist=(0.14, 0.1), cap=(0.0175, 0.1, "c49a3f"),
      label=("oval", "f7e7c0", "b84a12", 0.31, 0.034, 0.042, "orange")),
    k("curacao_blue", "1767d6", h=0.30, r=0.038, body=0.62, neck=0.76, cap=(0.0165, 0.1, "123a6b"),
      label=("circle", "f2f0e2", "1450a8", 0.36, 0.032, 0.032, "wave"), neck_band="f2f0e2"),
    k("maraschino", "ccd4c6", h=0.31, r=0.036, body=0.68, neck=0.78, wicker=True, cap=(0.0165, 0.1, "b01f2a"),
      label=("rect", "f4ecd6", "a11c28", 0.42, 0.03, 0.036, "cherry"), neck_band="b01f2a"),
    k("falernum", "eedb96", h=0.32, r=0.034, body=0.72, neck=0.82, cap=(0.0165, 0.08, "e8b23a"),
      label=("arch", "fbf3d4", "2f7a4a", 0.38, 0.03, 0.06, "flower")),
    k("red_bitter", "d3121f", h=0.31, r=0.037, body=0.74, neck=0.8, sq=0.25, cap=(0.0165, 0.08, "f0ece0"),
      label=("rect", "f4f1e6", "14306b", 0.42, 0.033, 0.034, "star")),
    k("absinthe", "7ccf3a", h=0.29, r=0.04, body=0.46, neck=0.74, glass="8fb98a", cap=(0.0175, 0.12, "1c1a18"),
      label=("oval", "1d2a1c", "bfe36a", 0.27, 0.034, 0.044, "moon")),
    k("coffee_liqueur", "2a1009", h=0.26, r=0.045, body=0.5, neck=0.66, glass="4a3020", cap=(0.0185, 0.12, "c33a1c"),
      label=("arch", "eab63c", "7a1f12", 0.28, 0.042, 0.042, "bean")),
    k("amaretto", "9c4a16", h=0.23, r=0.05, body=0.56, neck=0.66, sq=1.0, nr=0.019, cap=(0.027, 0.17, "2a1c14"),
      label=("rect", "f0dcae", "6b2c14", 0.3, 0.034, 0.024, "flower")),
    k("vermouth", "7a1f1c", h=0.32, r=0.038, body=0.6, neck=0.74, glass="3f5a3c", cap=(0.0165, 0.09, "a8842f"),
      label=("rect", "f3ead0", "8a1f22", 0.32, 0.036, 0.056, "crown"), neck_band="a8842f"),
    k("bitters", "5a1c10", h=0.17, r=0.026, body=0.6, neck=0.68, nr=0.01, cap=(0.0125, 0.15, "e9b91f"),
      label=("rect", "f3ecd8", "3a3a3a", 0.36, 0.05, 0.05, "leaf")),
    k("bitters_orange", "c9631a", h=0.16, r=0.027, body=0.62, neck=0.7, nr=0.01, cap=(0.0125, 0.16, "1c1a18"),
      label=("rect", "e8862c", "f8ecd0", 0.34, 0.028, 0.03, "orange")),
]
