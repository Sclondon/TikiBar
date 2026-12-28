# The bottles: one row per kind. Read by label_art.py (labels), bottle_shapes.py (the models, fine and light),
# bake_bottles.py (textures/bottles.png) and render_ingredients.py (the card's pictures), so they always agree.
# KINDS stand on the shelves: their order fixes their cells in the picture, so add new ones at the end (32 cells, all
# taken now). WORK are the syrups, juices and dashers of the bar's working side (cells in food_sheet.py). PICTURED exist only
# as pictures on the drinks' cards. All of it is our own: no real brand's name, label or bottle.
#
# Sizes in life-size metres. r body radius, h whole height; body, neck: where the shoulder starts and ends (share of h);
# nr neck radius; shape of the shoulder: round, slope, square, bell; waist (share of h, pinch or bulge);
# sq 0 round .. 1 square; poly flat sides (6, 8); flat depth against width; flute (how many, how deep, from, to: shares of h);
# rings moulded round it [(share of h, how proud)]; foot thickness of the glass floor; glass its own colour, or None for clear;
# liquid what the drink looks like through the bottle's middle; fill (share of h); skin: glass, ceramic, clay; wicker (from, to).
# cap (style, radius, height, colour): cork, wax, foil, screw, ball, crown, dasher, spout.
# label (shape, paper, ink, centre share of h, half width, half height, scene, colour a, colour b), or None.
COLS, ROWS = 8, 4


def k(name, liquid, **kw):
    d = dict(name=name, liquid=liquid, r=0.039, h=0.30, body=0.6, neck=0.72, nr=0.0140, shape="round", waist=None, sq=0.0, poly=0,
             flat=1.0, flute=None, rings=(), foot=0.012, glass=None, fill=0.70, skin="glass", wicker=None, band=None, milky=False,
             cap=("cork", 0.0165, 0.030, "5a3a20"), label=("rect", "efe3c4", "6b2f1c", 0.33, 0.036, 0.045, "sunrise", "f2a03c", "b5542a"))
    d.update(kw)
    return d


KINDS = [
    k("rum_white", "e6efe6", h=0.30, r=0.0385, body=0.60, neck=0.735, cap=("screw", 0.0160, 0.028, "d9d4c4"), rings=((0.80, 0.0016),),
      label=("rect", "f6f0dd", "1f5f7a", 0.335, 0.036, 0.050, "palm", "4fb0bd", "8a5a30")),
    k("rum_gold", "e39a26", h=0.285, r=0.041, body=0.52, neck=0.70, shape="slope", cap=("cork", 0.0175, 0.028, "7a4a26"), foot=0.016,
      label=("arch", "f5e4b8", "8a3a16", 0.300, 0.036, 0.050, "sunrise", "f2703c", "6b7a2c")),
    k("rum_dark", "4a1c08", h=0.265, r=0.0455, body=0.55, neck=0.70, nr=0.0165, shape="square", foot=0.015, cap=("wax", 0.0195, 0.040, "1f1512"),
      label=("rect", "e2c078", "2c170c", 0.295, 0.042, 0.043, "ship", "7fa3a8", "b03a24")),
    k("rum_overproof", "d06f16", h=0.315, r=0.0360, body=0.68, neck=0.79, cap=("wax", 0.0165, 0.045, "b3261a"), rings=((0.06, 0.0012),),
      label=("ticket", "f3dca4", "4a1210", 0.375, 0.034, 0.062, "volcano", "b3261a", "f28a2c")),
    k("rum_spiced", "a8501a", h=0.255, r=0.0560, body=0.36, neck=0.68, nr=0.0170, shape="round", cap=("cork", 0.0190, 0.030, "6b4022"), wicker=(0.02, 0.50),
      label=("oval", "f1ddab", "7a2a14", 0.31, 0.034, 0.030, "anchor", "f1c06a", "e08a3c")),
    k("rum_coconut", "f6f3ec", h=0.285, r=0.0410, body=0.55, neck=0.72, shape="slope", skin="ceramic", glass="f4eee0", cap=("cork", 0.0180, 0.032, "4a2c18"),
      label=("circle", "f3dfb0", "3b2413", 0.33, 0.036, 0.036, "coco", "8fd0c8", "e8f6ee")),
    k("cachaca", "e9e6b4", h=0.31, r=0.0365, body=0.64, neck=0.77, shape="slope", glass="a9d49c", cap=("screw", 0.0160, 0.028, "2f7a3c"),
      label=("diamond", "f7dc62", "1f5a34", 0.36, 0.037, 0.058, "toucan", "f7e9b0", "7cb84a")),
    k("gin", "cfe6e4", h=0.270, r=0.0405, body=0.70, neck=0.755, nr=0.0160, sq=0.9, shape="square", glass="b4dcdc", foot=0.018, cap=("ball", 0.0195, 0.034, "b8e0e0"),
      label=("rect", "e9f2ec", "1f3f58", 0.36, 0.030, 0.055, "juniper", "dcebe0", "6a9f7a")),
    k("vodka", "eaf2f8", h=0.325, r=0.0350, body=0.77, neck=0.825, shape="square", foot=0.022, cap=("screw", 0.0160, 0.034, "aab7c0"),
      label=("rect", "ffffff", "2b4a86", 0.42, 0.030, 0.066, "peaks", "a9cbe8", "8fb4d6")),
    k("tequila_blanco", "eaf2e6", h=0.235, r=0.0470, body=0.56, neck=0.67, nr=0.0170, poly=8, shape="slope", foot=0.018, cap=("cork", 0.0230, 0.034, "a8763e"),
      label=("rect", "f6f0dc", "2a6f66", 0.300, 0.034, 0.036, "agave", "a8dcd6", "f2c04a")),
    k("tequila_reposado", "dca346", h=0.250, r=0.0450, body=0.46, neck=0.70, nr=0.0170, shape="bell", waist=(0.42, -0.05), foot=0.016, cap=("cork", 0.0230, 0.034, "5a3218"),
      label=("arch", "f0dcae", "7a3018", 0.265, 0.035, 0.038, "agave", "f0a05a", "e0502c")),
    k("mezcal", "d8d2a8", h=0.275, r=0.0470, body=0.40, neck=0.68, nr=0.0165, shape="slope", skin="clay", glass="2b2624", band="d8b070", cap=("cork", 0.0190, 0.028, "a8763e"),
      label=("oval", "2a2320", "e8d3a4", 0.27, 0.036, 0.030, "wormwood", "3a2c34", "e8b45a")),
    k("bourbon", "a34a12", h=0.245, r=0.0460, body=0.60, neck=0.68, nr=0.0170, sq=0.72, flat=0.80, shape="square", foot=0.018, cap=("wax", 0.0210, 0.046, "7a1f16"),
      label=("rect", "f2e2b8", "4a2412", 0.310, 0.039, 0.038, "barrel", "e3c07a", "d09a3c")),
    k("rye", "b85c18", h=0.290, r=0.0390, body=0.62, neck=0.73, flute=(16, 0.0011, 0.03, 0.12), cap=("cork", 0.0175, 0.030, "33261c"), foot=0.016,
      label=("ticket", "eee0b0", "2c4a34", 0.36, 0.035, 0.050, "wheat", "d6c67a", "d9a53c")),
    k("scotch", "cf8420", h=0.285, r=0.0415, body=0.64, neck=0.73, sq=0.5, foot=0.016, cap=("foil", 0.0165, 0.052, "1c2f55"),
      label=("diamond", "f0ead4", "1c2f55", 0.355, 0.037, 0.057, "thistle", "b8cbe0", "9a5ab0")),
    k("cognac", "96400e", h=0.235, r=0.0580, body=0.26, neck=0.60, flat=0.60, nr=0.0150, shape="round", foot=0.016, rings=((0.70, 0.003),), cap=("ball", 0.0205, 0.038, "d8a84a"),
      label=("oval", "ecd08c", "4a1c10", 0.27, 0.037, 0.027, "grapes", "f0d898", "7a2a50")),
    k("pisco", "ecedc2", h=0.265, r=0.0480, body=0.34, neck=0.70, shape="slope", glass="d4e6bc", cap=("cork", 0.0175, 0.026, "8a5a30"),
      label=("circle", "f5e6c0", "6b1f14", 0.265, 0.035, 0.035, "condor", "f2a86a", "a8432a")),
    k("curacao_orange", "ea7812", h=0.270, r=0.0440, body=0.46, neck=0.68, waist=(0.15, 0.09), flute=(20, 0.0012, 0.03, 0.12), shape="round", cap=("foil", 0.0165, 0.046, "c49a3f"),
      label=("oval", "f9ebc6", "b04a10", 0.335, 0.035, 0.034, "orange", "f9d88a", "e8761c")),
    k("curacao_blue", "0a44e6", h=0.300, r=0.0385, body=0.60, neck=0.74, rings=((0.62, 0.0014), (0.05, 0.0014)), cap=("screw", 0.0160, 0.028, "e9e2cc"), band="e9e2cc",
      label=("circle", "f6f1de", "154a94", 0.36, 0.034, 0.034, "wave", "ffffff", "5fb0e0")),
    k("maraschino", "f0f2ea", h=0.305, r=0.0375, body=0.66, neck=0.77, poly=6, shape="slope", glass="c4dcc6", cap=("wax", 0.0165, 0.040, "8a1a28"),
      label=("rect", "f7eed6", "8a1a28", 0.38, 0.030, 0.044, "cherry", "f3d9a8", "c41f30")),
    k("falernum", "f0d47c", h=0.315, r=0.0345, body=0.71, neck=0.81, shape="round", cap=("cork", 0.0165, 0.026, "a8763e"), milky=True,
      label=("arch", "fcf3d6", "2f7a4a", 0.375, 0.030, 0.058, "hibiscus", "fbe6a8", "f07a6a")),
    k("red_bitter", "d8101c", h=0.305, r=0.0375, body=0.73, neck=0.80, sq=0.35, shape="square", cap=("screw", 0.0160, 0.028, "2c2a3a"),
      label=("ticket", "f5efe0", "4a1420", 0.40, 0.032, 0.044, "burst", "f2c9a0", "d8402c")),
    k("absinthe", "8fd63a", h=0.290, r=0.0410, body=0.44, neck=0.73, shape="bell", glass="b4dca8", foot=0.016, cap=("wax", 0.0175, 0.042, "1a3a20"),
      label=("oval", "e3ecc0", "1d3a1c", 0.275, 0.034, 0.044, "wormwood", "4f8a4a", "c9e88a")),
    k("coffee_liqueur", "2c0f06", h=0.255, r=0.0455, body=0.50, neck=0.66, shape="round", glass="a8845c", cap=("cork", 0.0190, 0.030, "2a1810"), rings=((0.72, 0.002),),
      label=("rect", "e9ddc2", "3a1c10", 0.275, 0.040, 0.040, "coffee", "7fb8ae", "c8863c")),
    k("amaretto", "9c4210", h=0.235, r=0.0490, body=0.50, neck=0.66, poly=6, nr=0.0165, shape="slope", foot=0.018, cap=("ball", 0.0215, 0.036, "c8803a"),
      label=("circle", "f7e8c8", "6b3018", 0.28, 0.034, 0.034, "blossom", "cfe0d0", "e88a9a")),
    k("vermouth", "7a1512", h=0.320, r=0.0380, body=0.60, neck=0.74, shape="round", glass="8aa870", cap=("foil", 0.0165, 0.062, "7a1f22"),
      label=("rect", "f5ecd2", "7a1a20", 0.325, 0.036, 0.054, "vine", "f1dcb0", "b02a30")),
    k("bitters", "5a1c0c", h=0.165, r=0.0265, body=0.58, neck=0.68, nr=0.0095, glass="c08a4a", cap=("dasher", 0.0120, 0.022, "2a2624"),
      label=("rect", "f1e6c8", "3a2a4a", 0.32, 0.024, 0.031, "gentian", "e0d0a0", "6a5ac0")),
    k("bitters_orange", "d06a18", h=0.160, r=0.0265, body=0.60, neck=0.69, nr=0.0095, glass="c08a4a", cap=("dasher", 0.0120, 0.022, "e9e0c8"),
      label=("rect", "fbead0", "a8430c", 0.32, 0.024, 0.030, "slice", "f7cf8a", "ec7a1c")),
    k("rum_aged", "8c3a0c", h=0.275, r=0.0440, body=0.50, neck=0.68, nr=0.0165, shape="round", foot=0.020, rings=((0.075, 0.0016),), cap=("cork", 0.0200, 0.032, "3a2010"),
      label=("ticket", "ead09a", "3a1a0c", 0.275, 0.040, 0.044, "cane", "f0b060", "7a4a1c")),
    k("vermouth_dry", "e8e2a0", h=0.320, r=0.0380, body=0.60, neck=0.74, shape="round", glass="9cc490", cap=("foil", 0.0165, 0.062, "2f6a44"),
      label=("rect", "f7f2de", "2a5a3c", 0.325, 0.036, 0.054, "vine", "e6eecb", "5f9a5a")),
    k("herbal", "a9bf2c", h=0.300, r=0.0385, body=0.62, neck=0.76, shape="square", glass="d8e4b8", cap=("cork", 0.0170, 0.028, "8a5a30"), rings=((0.80, 0.0016),),
      label=("arch", "f7f1da", "2f5a2c", 0.345, 0.034, 0.054, "herbs", "f0ecc0", "e8b83a")),
    k("allspice", "6b260e", h=0.250, r=0.0420, body=0.54, neck=0.69, poly=8, shape="slope", cap=("wax", 0.0175, 0.036, "3f5a34"), foot=0.016,
      label=("circle", "f3e2bc", "4a2418", 0.30, 0.033, 0.033, "spice", "e6c890", "7a3018")),
]

# ---- on the bar's working side, and in the pictures ----
_syr = dict(h=0.255, r=0.0350, body=0.60, neck=0.74, nr=0.0130, shape="round", fill=0.66, cap=("spout", 0.0135, 0.050, "c9cdcc"))
_jug = dict(h=0.250, r=0.0430, body=0.56, neck=0.74, nr=0.0190, shape="slope", fill=0.72, milky=True, cap=("spout", 0.0190, 0.046, "d8432c"), label=None)
WORK = [
    k("syrup_simple", "f4f0dc", **dict(_syr, label=("rect", "f7f0dc", "3f5a6a", 0.31, 0.026, 0.030, "bubbles", "cfe4ec", "ffffff"))),
    k("syrup_demerara", "a85a14", **dict(_syr, label=("rect", "f3dfb0", "6b3414", 0.31, 0.026, 0.030, "cane", "f0c070", "a8622c"))),
    k("syrup_grenadine", "b80c24", **dict(_syr, label=("rect", "fbe8d8", "7a1424", 0.31, 0.026, 0.030, "berry", "f7c8b0", "c41f34"))),
    k("syrup_orgeat", "f3e6cc", **dict(_syr, milky=True, label=("rect", "fdf6e6", "8a5a34", 0.31, 0.026, 0.030, "blossom", "d6e6dc", "f0a8a8"))),
    k("juice_lime", "c4d678", **dict(_jug, cap=("spout", 0.0190, 0.046, "4c9a34"))),
    k("juice_orange", "f7a01c", **dict(_jug, cap=("spout", 0.0190, 0.046, "f07a1c"))),
    k("juice_pineapple", "f6d650", **dict(_jug, cap=("spout", 0.0190, 0.046, "e8c02c"))),
    k("juice_cranberry", "c01830", **dict(_jug, milky=False, cap=("spout", 0.0190, 0.046, "a81428"))),
]
_wine = dict(h=0.300, r=0.0370, body=0.60, neck=0.76, nr=0.0140, shape="round", foot=0.014)
_fizz = dict(h=0.200, r=0.0290, body=0.55, neck=0.76, nr=0.0120, shape="slope", fill=0.80, foot=0.010)
PICTURED = [
    k("plain", "d8b47a", h=0.285, r=0.0390, body=0.60, neck=0.73, cap=("cork", 0.0170, 0.028, "8a6a48"), label=("rect", "f3e8cc", "a08058", 0.33, 0.034, 0.044, "blank", "eadcb8", "c8b088")),
    k("aperitivo", "f2641a", **dict(_wine, h=0.31, sq=0.3, cap=("screw", 0.0160, 0.028, "f0ece0"), label=("rect", "f8f0de", "b03a10", 0.36, 0.033, 0.046, "slice", "ffd89a", "f2641a"))),
    k("amaro", "3a1408", h=0.28, r=0.043, body=0.52, neck=0.70, shape="round", glass="9cae78", cap=("cork", 0.0175, 0.030, "2a1810"),
      label=("oval", "efdfb4", "3a2414", 0.31, 0.038, 0.034, "gentian", "e6cf98", "8a5a9a")),
    k("elderflower", "f0e8a4", h=0.31, r=0.0360, body=0.64, neck=0.77, poly=8, shape="slope", cap=("ball", 0.0185, 0.032, "e8dc9a"),
      label=("arch", "fbf6e2", "5a7a3a", 0.36, 0.030, 0.052, "herbs", "eef2cc", "f0d85a")),
    k("banana_liqueur", "f0c022", **dict(_wine, cap=("screw", 0.0160, 0.028, "3a2a18"), label=("circle", "fdf3cc", "5a3a10", 0.35, 0.033, 0.033, "palm", "7cc8c0", "8a5a30"))),
    k("cacao", "4a2010", h=0.27, r=0.0420, body=0.54, neck=0.70, shape="square", cap=("cork", 0.0180, 0.028, "2a1810"),
      label=("rect", "f0dcb8", "4a2010", 0.30, 0.038, 0.038, "spice", "e0a878", "5a2a14")),
    k("cassis", "3c0620", **dict(_wine, cap=("foil", 0.0165, 0.050, "4a1a44"), label=("rect", "f6e8dc", "4a1238", 0.33, 0.034, 0.044, "berry", "e8d0d8", "5a1848"))),
    k("peach_liqueur", "f4a45a", **dict(_wine, cap=("screw", 0.0160, 0.028, "e8d8b8"), label=("oval", "fdf0dc", "b0503a", 0.34, 0.033, 0.042, "blossom", "fbe0c0", "f08a8a"))),
    k("melon_liqueur", "48c838", **dict(_wine, shape="slope", cap=("screw", 0.0160, 0.028, "e9e6d0"), label=("circle", "f4f6dc", "1f6a34", 0.35, 0.033, 0.033, "burst", "d8f0b0", "4fae3c"))),
    k("berry_liqueur", "8c1030", h=0.26, r=0.0450, body=0.42, neck=0.66, shape="round", rings=((0.70, 0.002),), cap=("ball", 0.0200, 0.034, "c8405a"),
      label=("oval", "fbe9da", "7a1430", 0.29, 0.035, 0.028, "berry", "f6cfc0", "b0183c")),
    k("ginger_liqueur", "e0b04a", h=0.28, r=0.0420, body=0.54, neck=0.70, flute=(14, 0.0014, 0.03, 0.50), shape="round", cap=("cork", 0.0180, 0.030, "6b4022"),
      label=("circle", "fbeecb", "8a4a14", 0.31, 0.032, 0.032, "burst", "f7dc98", "d8902c")),
    k("sherry", "c47a22", **dict(_wine, body=0.56, waist=(0.52, 0.04), glass="a89a60", cap=("cork", 0.0165, 0.026, "2a1810"), label=("arch", "f4e6c0", "5a2a14", 0.33, 0.033, 0.050, "barrel", "ecc888", "b8863c"))),
    k("port", "5a0a18", **dict(_wine, body=0.58, waist=(0.54, 0.05), glass="8a8a68", cap=("wax", 0.0165, 0.044, "5a1420"), label=("rect", "f0dfb8", "4a1018", 0.33, 0.035, 0.046, "ship", "b8c8c0", "8a1a24"))),
    k("wine_red", "4a0814", **dict(_wine, glass="7a9468", cap=("foil", 0.0165, 0.066, "5a1420"), label=("rect", "f7f0de", "4a1420", 0.32, 0.034, 0.048, "grapes", "eadcc0", "6a1a3c"))),
    k("wine_white", "ece6a0", **dict(_wine, glass="b8d0a0", cap=("foil", 0.0165, 0.066, "c8b05a"), label=("rect", "fbf8ea", "5a6a34", 0.32, 0.034, 0.048, "grapes", "f0f0d0", "b8c84a"))),
    k("champagne", "e8cc6a", h=0.310, r=0.0440, body=0.46, neck=0.76, nr=0.0145, shape="slope", glass="6f9a5c", foot=0.02, cap=("fizz", 0.0185, 0.090, "d8ae4a"),
      label=("oval", "faf1d8", "8a6a1c", 0.27, 0.040, 0.030, "bubbles", "f7e6b0", "e8b83a")),
    k("beer", "c8701a", h=0.235, r=0.0310, body=0.58, neck=0.80, nr=0.0125, shape="slope", glass="b87a3a", fill=0.84, cap=("crown", 0.0155, 0.007, "c9a24a"),
      label=("oval", "f6e6b8", "7a3a14", 0.32, 0.030, 0.034, "wheat", "f7d88a", "d9a53c")),
    k("soda", "eef6f8", **dict(_fizz, cap=("crown", 0.0150, 0.007, "2f7ab8"), label=("rect", "f4f8f4", "2a6aa0", 0.33, 0.025, 0.028, "bubbles", "c8e4f0", "ffffff"))),
    k("tonic", "f2f6ee", **dict(_fizz, cap=("crown", 0.0150, 0.007, "e8b82c"), label=("rect", "fbf6dc", "1f6a5a", 0.33, 0.025, 0.028, "gentian", "f0eab0", "e8b82c"))),
    k("ginger_beer", "d8a04a", **dict(_fizz, r=0.0320, body=0.50, glass="b8783a", cap=("crown", 0.0150, 0.007, "8a3a1c"), label=("rect", "f7e6c0", "7a3414", 0.31, 0.027, 0.029, "burst", "f0c878", "c8702c"))),
    k("cola", "2a0c06", **dict(_fizz, waist=(0.42, -0.07), flute=(12, 0.0009, 0.08, 0.50), cap=("crown", 0.0150, 0.007, "c8b8a0"), label=("rect", "f5ead4", "4a2010", 0.32, 0.025, 0.020, "bubbles", "e8c8a0", "ffffff"))),
    k("lemonade", "f2ee9a", **dict(_fizz, milky=True, cap=("crown", 0.0150, 0.007, "f0c81c"), label=("rect", "fdf8dc", "a8860c", 0.33, 0.025, 0.028, "slice", "f7f0a8", "f0cc2c"))),
    k("syrup_cinnamon", "8c3c10", **dict(_syr, label=("rect", "f3dfb8", "6b2c10", 0.31, 0.026, 0.030, "spice", "eac890", "a8502a"))),
    k("syrup_vanilla", "d8a850", **dict(_syr, label=("rect", "fdf4dc", "6b4a1c", 0.31, 0.026, 0.030, "hibiscus", "f7e8b8", "fbf2d8"))),
    k("syrup_passion", "f09a14", **dict(_syr, milky=True, label=("rect", "fdf0cc", "6b1f4a", 0.31, 0.026, 0.030, "hibiscus", "f7d880", "a83c7a"))),
    k("syrup_raspberry", "cc1c40", **dict(_syr, label=("rect", "fdeade", "8a1430", 0.31, 0.026, 0.030, "berry", "fbd0c8", "d82c4c"))),
    k("syrup_ginger", "dcae58", **dict(_syr, label=("rect", "fbeecb", "8a4a14", 0.31, 0.026, 0.030, "burst", "f0d48a", "d8902c"))),
    k("syrup_maple", "7a3208", **dict(_syr, flat=0.75, r=0.040, label=("rect", "f3dfb0", "8a2c10", 0.31, 0.028, 0.030, "blossom", "f0c890", "d8502c"))),
    k("lime_cordial", "a8cc3c", **dict(_syr, h=0.27, cap=("screw", 0.0150, 0.026, "2f7a34"), label=("rect", "f7f6d8", "2f6a2c", 0.32, 0.026, 0.034, "slice", "e0ecb0", "7ab83a"))),
    k("jug_tomato", "d02c14", **_jug),
    k("jug_apple", "e0a83a", **dict(_jug, milky=False)),
    k("jug_other", "f0a848", **_jug),
    k("milk", "fbf8f0", h=0.225, r=0.0400, body=0.58, neck=0.78, nr=0.0210, shape="slope", milky=True, fill=0.86, cap=("screw", 0.0235, 0.014, "4a86b8"), label=None),
    k("water", "eef6f6", h=0.250, r=0.0430, body=0.56, neck=0.74, nr=0.0190, shape="slope", cap=("cork", 0.0215, 0.020, "a8763e"), label=None),
]
BY_NAME = {q["name"]: q for q in KINDS + WORK + PICTURED}
PICTURED.append(k("honey", "e08a0c", h=0.112, r=0.0430, body=0.74, neck=0.84, nr=0.0350, shape="square", foot=0.008, fill=0.74, poly=8, cap=("cork", 0.0375, 0.016, "9a6a34"),
                  label=("circle", "fbeecb", "4a2a10", 0.38, 0.026, 0.026, "bee", "f7dc98", "f0b02c")))
BY_NAME = {q["name"]: q for q in KINDS + WORK + PICTURED}
