# The cells of textures/bits.png: name: (column, row from the top, columns wide, rows high) on an 8 x 8 grid.
GRID = 8
_ones = ["steel", "steel_dark", "rubber", "float_blue", "float_green", "float_red", "float_amber", "black",
         "puffer", "puffer_eye", "shell_pink", "shell_cream", "lime", "orange", "lime_skin", "pineapple",
         "cherry", "mint", "ice", "paper", "parasol_red", "parasol_teal", "till_keys", "till_window",
         "drum_skin", "drum_side", "towel", "brass", "wood", "straw_red"]
CELLS = {n: (i % 8, i // 8, 1, 1) for i, n in enumerate(_ones)}
CELLS.update({"lantern_globe": (0, 4, 2, 2), "lantern_barrel": (2, 4, 2, 2), "fridge": (4, 4, 2, 2), "panel": (6, 4, 2, 4)})


def put(o, name, turn=False):
    """Lays the whole of a mesh's picture (whatever its range) into one cell, a little in from the cell's edge."""
    uv = o.data.uv_layers.active.data
    us, vs = [l.uv[0] for l in uv], [l.uv[1] for l in uv]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    c, r, w, h = CELLS[name]
    for l in uv:
        a = (l.uv[0] - u0) / max(u1 - u0, 1e-6)
        b = (l.uv[1] - v0) / max(v1 - v0, 1e-6)
        if turn:
            a, b = b, a
        e = 0.05 / w, 0.05 / h
        l.uv = ((c + (e[0] + a * (1 - 2 * e[0])) * w) / GRID, 1 - (r + h - (e[1] + b * (1 - 2 * e[1])) * h) / GRID)
    return o


def fold(objects, table):
    """Small parts in odd materials join the sheet, so they cost no draw of their own: {material: cell}."""
    import tiki_shapes as S
    for o in objects:
        if o.type == "MESH" and o.data.materials and o.data.materials[0].name in table:
            put(o, table[o.data.materials[0].name])
            o.data.materials[0] = S.mat("bits")
