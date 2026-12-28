# The sixteen classic glasses, turned from their outlines, and the drink that fits inside every vessel (the tiki mugs' too).
#   blender -b --factory-startup --python tools/build_classics.py        (after build_mugs.py -- join)
# Saves tools/classic_glasses.blend; exports models/classic_glasses.glb: for each kind <kind> (the card) and <kind>_lo
# (the bar), and <kind>_drink, <kind>_drink_lo for all 26. Writes scripts/glass_kinds.gd: every kind's silhouette for the
# picker, and its places (the drink's height and width, the lip, the wall) for whatever stands in it.
#
# How a mesh tells the two drink shaders what it is (scripts/drink_looks.gd), in its UV (v is 1 minus this in Godot):
#   "drink_glass":  u = how thick the glass is there (0 a thin wall, 1 a solid base or stem)
#   "drink_sheen":  u = what it is: 0 drink, 1 slush, 2 ice, 3 clear ice, 4 metal, 5 dull (paper, wood), 6 shiny (plastic),
#                   7 crushed ice (v = how high in the heap in eighths, plus a splinter's own share of light)
#                   v = 0..1 up the side of the drink, 1..2 from the middle of its surface to the edge
#   vertex colour = its own colour (metal, paper...); the drink's kinds get the drink's colour in the game.
import bpy, bmesh, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import tiki_shapes as S
from sculpt import curve

DRINK, SLUSH, ICE, CLEAR, METAL, DULL, SHINY = range(7)
SILVER, COPPER, BRASS = (.90, .91, .93), (.98, .74, .58), (.93, .74, .42)


def sp(*pts, n=4):
    return [tuple(p) for p in curve(pts, n)]


def foot(R):
    return [(0, .0035), (R * .84, .0010), (R * .97, 0), (R, .0010), (R * .985, .0026)]


def lip(o, i):
    """Rounds the edge between the last outside point and the first inside one."""
    (a, h), (b, _) = o, i
    r = (a - b) / 2
    return [(a - r + r * math.cos(t), h + r * math.sin(t)) for t in (.6, 1.25, 1.9, 2.55)]


# out: outline up the outside; inn: down the inside; drink: how high it is filled
GLASSES = {
    "rocks": dict(out=[(0, .0035), (.044, .0020), (.0515, 0), (.0555, .0022), (.0568, .0060), "cuts", (.0614, .0880), (.0628, .1230)],
                  inn=[(.0596, .1230), (.0584, .0900), (.0535, .0340), (.0508, .0262), (.042, .0235), (0, .0225)], drink=.0930),
    "highball": dict(out=[(0, .0030), (.034, .0015), (.0395, 0), (.0425, .0025), (.0435, .0090), (.0475, .2000)],
                     inn=[(.0449, .2000), (.0410, .0320), (.0380, .0235), (.030, .0200), (0, .0190)], drink=.1640),
    "coupe": dict(out=foot(.0425) + sp((.030, .0046), (.012, .0085), (.0054, .016), (.0045, .036), (.0045, .078), (.0060, .097), (.014, .1065),
                                       (.035, .1155), (.058, .1320), (.0705, .1550), (.0738, .1780)),
                  inn=sp((.0718, .1780), (.0686, .1560), (.0560, .1345), (.0340, .1185), (.0140, .1118), (0, .1105)), drink=.1600),
    "hurricane": dict(out=foot(.0415) + sp((.030, .0050), (.0145, .0110), (.0098, .0200), (.0110, .0300), (.0230, .0430), (.0385, .0620), (.0482, .0900),
                                           (.0492, .1160), (.0430, .1500), (.0388, .1800), (.0418, .2150), (.0520, .2580)),
                      inn=sp((.0497, .2580), (.0394, .2150), (.0363, .1800), (.0404, .1500), (.0466, .1160), (.0456, .0900), (.0360, .0650), (.0200, .0490), (0, .0440)),
                      drink=.2150),
    "collins": dict(out=[(0, .0030), (.027, .0015), (.0315, 0), (.0342, .0025), (.0350, .0085), (.0366, .2420)],
                    inn=[(.0342, .2420), (.0326, .0300), (.0300, .0215), (.023, .0180), (0, .0170)], drink=.2020),
    "martini": dict(out=foot(.0430) + sp((.030, .0046), (.012, .0085), (.0052, .016), (.0044, .036), (.0044, .088), (.0052, .102), (.0080, .1080)) +
                    [(.0440, .1580), (.0800, .2080)],
                    inn=[(.0776, .2080), (.0420, .1590), (.0050, .1135), (0, .1115)], drink=.1820),
    "nick_nora": dict(out=foot(.0380) + sp((.028, .0044), (.011, .0080), (.0050, .015), (.0042, .036), (.0042, .096), (.0056, .110), (.0160, .1180),
                                           (.0350, .1330), (.0455, .1560), (.0480, .1800), (.0462, .2060)),
                      inn=sp((.0442, .2060), (.0459, .1800), (.0434, .1575), (.0330, .1360), (.0150, .1225), (0, .1190)), drink=.1840),
    "margarita": dict(out=foot(.0430) + sp((.030, .0046), (.012, .0085), (.0060, .015), (.0052, .030), (.0052, .062), (.0070, .0730), (.0200, .0830),
                                           (.0300, .0980), (.0335, .1120)) + sp((.0365, .1200), (.0560, .1290), (.0745, .1450), (.0835, .1680), (.0850, .1830)),
                      inn=sp((.0828, .1830), (.0812, .1690), (.0722, .1480), (.0540, .1325), (.0345, .1235)) + sp((.0310, .1130), (.0275, .1000), (.0185, .0880), (0, .0830)),
                      drink=.1660),
    "flute": dict(out=foot(.0365) + sp((.026, .0044), (.010, .0080), (.0048, .015), (.0040, .034), (.0040, .076), (.0052, .088), (.0110, .0990),
                                       (.0205, .1190), (.0275, .1500), (.0300, .1900), (.0290, .2300), (.0262, .2680)),
                  inn=sp((.0243, .2680), (.0270, .2300), (.0280, .1900), (.0255, .1510), (.0182, .1220), (.0080, .1050), (0, .1010)), drink=.2300),
    "wine": dict(out=foot(.0430) + sp((.030, .0046), (.012, .0085), (.0054, .016), (.0045, .036), (.0045, .088), (.0060, .1000), (.0170, .1075),
                                      (.0390, .1230), (.0530, .1500), (.0552, .1780), (.0505, .2120), (.0445, .2460)),
                 inn=sp((.0425, .2460), (.0485, .2120), (.0532, .1780), (.0510, .1510), (.0370, .1255), (.0160, .1120), (0, .1090)), drink=.1740),
    "snifter": dict(out=foot(.0415) + sp((.030, .0050), (.0140, .0100), (.0078, .0180), (.0078, .0300), (.0200, .0400), (.0470, .0580), (.0655, .0900),
                                         (.0668, .1180), (.0565, .1500), (.0460, .1790)),
                    inn=sp((.0438, .1790), (.0544, .1500), (.0646, .1180), (.0634, .0910), (.0450, .0615), (.0190, .0455), (0, .0420)), drink=.0990),
    "sour": dict(out=foot(.0365) + sp((.026, .0044), (.010, .0080), (.0056, .015), (.0050, .028), (.0050, .050), (.0066, .0600), (.0160, .0670),
                                      (.0300, .0840), (.0382, .1150), (.0412, .1500), (.0445, .1870)),
                 inn=sp((.0424, .1870), (.0391, .1500), (.0360, .1160), (.0276, .0870), (.0140, .0725), (0, .0690)), drink=.1580),
    "pilsner": dict(out=foot(.0375) + sp((.028, .0050), (.0150, .0105), (.0118, .0180), (.0170, .0270), (.0238, .0380)) +
                    [(.0262, .0440), (.0372, .1500), (.0478, .2600)],
                    inn=[(.0453, .2600), (.0347, .1500), (.0238, .0480), (.0205, .0400), (.012, .0360), (0, .0350)], drink=.2180),
    "shot": dict(out=[(0, .0030), (.020, .0015), (.0258, 0), (.0286, .0022), (.0295, .0060), (.0306, .0200), (.0318, .0420), (.0326, .0520), (.0346, .0960)],
                 inn=[(.0322, .0960), (.0290, .0400), (.0262, .0310), (.019, .0280), (0, .0270)], drink=.0760, flutes=(10, .0040, .0500)),
    "julep_cup": dict(metal=SILVER, out=[(0, .0030), (.038, .0020), (.0405, 0), (.0436, .0012), (.0442, .0042), (.0430, .0074), (.0416, .0090), (.0424, .0125),
                                         (.0530, .1400), (.0552, .1416), (.0562, .1446), (.0556, .1480), (.0540, .1500)],
                      inn=[(.0518, .1500), (.0508, .1380), (.0490, .1160), (.044, .1130), (0, .1130)], drink=.1280, beads=((.0436, .0442), (.0552, .0562, .0556))),
    "mule_mug": dict(metal=COPPER, out=[(0, .0030), (.043, .0020), (.0465, 0), (.0490, .0014)] +
                     sp((.0505, .0040), (.0560, .0260), (.0588, .0560), (.0580, .0880), (.0546, .1180), n=3) + [(.0556, .1204), (.0556, .1236)],
                     inn=[(.0530, .1236), (.0524, .1180), (.0545, .0920), (.050, .0885), (0, .0885)], drink=.1040, hammer=.0009),
}
TIKI = ["tiki_mug", "long_face_mug", "barrel_mug", "bamboo_mug", "coconut", "pineapple_mug", "puffer_mug", "parrot_mug", "conch_shell", "volcano_bowl"]
CLASSIC = ["rocks", "highball", "collins", "coupe", "martini", "nick_nora", "margarita", "hurricane", "flute", "wine", "snifter", "sour",
           "pilsner", "shot", "julep_cup", "mule_mug"]


class Mesh:
    """Rings of corners sewn into a skin, with what each corner tells the shader."""

    def __init__(self):
        self.v, self.f, self.uv, self.col, self.sharp = [], [], [], [], []

    def ring(self, pts, uv, col=(1, 1, 1)):
        a = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.uv += [uv] * len(pts)
        self.col += [col] * len(pts)
        return list(range(a, a + len(pts)))

    def sew(self, a, b):
        """Between two rings (or a ring and a point), b being further along the outline."""
        n = max(len(a), len(b))
        for i in range(n):
            j = (i + 1) % n
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            q = [x for k, x in enumerate(q) if x != q[k - 1]]
            if len(q) == 4:
                self.f += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
            else:
                self.f.append(tuple(q))

    def build(self, name, mat, angle=38, flat=()):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        uv = me.uv_layers.new(name="UVMap")
        for l in me.loops:
            uv.data[l.index].uv = self.uv[l.vertex_index]
        if any(c != (1, 1, 1) for c in self.col):  # only what has a colour of its own carries one
            co = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
            for i, c in enumerate(self.col):
                co.data[i].color = (*[x if x <= 0 else x ** 2.2 for x in c], 1)
            me.color_attributes.active_color = co
            me.color_attributes.render_color_index = 0
        me.materials.append(mat)
        bm = bmesh.new()
        bm.from_mesh(me)
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle):
                e.smooth = False
        if flat:
            for f in bm.faces:
                if all(v.index in flat for v in f.verts):
                    for e in f.edges:
                        e.smooth = False
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def circle(r, z, segs, mod=None, at=(0, 0), squash=(1, 1), phase=0.):
    out = []
    for i in range(segs):
        a = math.tau * (i + phase) / segs
        q = r if mod is None else mod(a, r, z)
        out.append((at[0] + q * math.sin(a) * squash[0], at[1] - q * math.cos(a) * squash[1], z))
    return out


def thin(prof, tol):
    """Drops the points of an outline that are nearly on the line between their neighbours."""
    if len(prof) < 3:
        return prof
    p = np.array([q for q in prof])
    a, b = p[0], p[-1]
    e = b - a
    L = np.linalg.norm(e) or 1e-9
    d = np.abs(e[0] * (p[:, 1] - a[1]) - e[1] * (p[:, 0] - a[0])) / L if np.linalg.norm(e) > 1e-9 else np.linalg.norm(p - a, axis=1)
    k = int(d.argmax())
    if d[k] < tol:
        return [prof[0], prof[-1]]
    return thin(prof[:k + 1], tol)[:-1] + thin(prof[k:], tol)


def vessel(kind, g, lo):
    m = Mesh()
    metal = g.get("metal")
    floor = g["inn"][-1][1]
    out, inn = [p for p in g["out"] if p != "cuts"], g["inn"]
    segs = 18 if lo else (72 if "beads" in g else 60 if "flutes" in g else 48 if "hammer" in g else 44)
    rim = lip(out[-1], inn[0])
    cut_ = "cuts" in g["out"]
    if lo:
        rim = rim[1:3]
        if not cut_:
            out = thin(out, .0014)
        inn = thin(inn, .0016)
    elif not metal and "flutes" not in g:
        out, inn = (out if cut_ else thin(out, .0005)), thin(inn, .0006)
    prof = [(p, "out") for p in out] + [(p, "rim") for p in rim] + [(p, "in") for p in inn]
    cuts_after = g["out"].index("cuts") if "cuts" in g["out"] else -1
    rng = np.random.default_rng(3)

    def thick(p, side):
        if metal:
            return METAL
        if side == "rim":
            return .55
        if side == "in":
            return .30 if p[1] < floor + .004 else .06
        return 1. if p[1] < floor - .0005 else max(.06, .6 - (p[1] - floor) / .012)
    last, flat = None, set()
    for i, (p, side) in enumerate(prof):
        if i == cuts_after:  # the band of cut diamonds
            N = 12 if not lo else 10
            rows, z0, z1 = 6, .0100, .0820
            grid = []
            for k in range(rows + 1):
                z = z0 + (z1 - z0) * k / rows
                R = .0572 + (.0612 - .0572) * k / rows
                t = 1. if z < floor else .5
                pts = []
                for j in range(2 * N):
                    a = math.tau * j / (2 * N)
                    r = R + .0012 if (j + k) % 2 else R - .0030
                    pts.append((r * math.sin(a), -r * math.cos(a), z))
                grid.append(m.ring(pts, (t, 0)))
            for q in grid:
                flat.update(q)
            r60 = m.ring(circle(.0560, .0085, 2 * N), (1., 0))
            # from the round foot up to the first row
            sew_uneven(m, last, r60)
            m.sew(r60, grid[0])
            for k in range(rows + 1):
                for j in range(2 * N):
                    if (j + k) % 2 == 0:
                        continue
                    c, L, Rr = grid[k][j], grid[k][j - 1], grid[k][(j + 1) % (2 * N)]
                    if k < rows:
                        U = grid[k + 1][j]
                        m.f += [(c, Rr, U), (c, U, L)]
                    if k > 0:
                        D = grid[k - 1][j]
                        m.f += [(c, L, D), (c, D, Rr)]
            last = m.ring(circle(.0612, .0845, 2 * N), (.22, 0))
            m.sew(grid[rows], last)
            up = m.ring(circle(.0613, .0855, segs), (.10, 0))
            sew_uneven(m, last, up)
            last = up
        t = thick(p, side)
        v = 0.
        if metal and side == "in":
            v = .6
        mod = None
        if g.get("beads") and any(abs(p[0] - b) < 1e-6 for bs in g["beads"] for b in bs) and not lo and side == "out":
            mod = lambda a, r, z: r - .0011 * abs(math.sin(a * 24))
        if g.get("flutes") and side == "out" and g["flutes"][1] < p[1] < g["flutes"][2]:
            n = g["flutes"][0]
            mod = lambda a, r, z: r - .0030 * math.sin(((a * n / math.tau) % 1) * math.pi) ** .8
        if g.get("hammer") and side == "out" and .003 < p[1] < .119:
            h = g["hammer"]
            table = rng.uniform(-1, .4, segs) * h
            mod = lambda a, r, z: r + table[int(round(a / math.tau * segs)) % segs]
        ring = m.ring([(0, 0, p[1])] if p[0] <= 1e-7 else circle(p[0], p[1], segs, mod), (t, 1 - v) if metal else (t, 0), metal or (1, 1, 1))
        if last is not None:
            m.sew(last, ring)
        last = ring
    if kind == "mule_mug":
        path = curve([(.0530, .1030), (.0720, .1060), (.0850, .0960), (.0870, .0700), (.0800, .0440), (.0660, .0300), (.0500, .0290)], 2 if lo else 5)
        n = 6 if lo else 12
        rings = []
        for i, (x, z) in enumerate(path):
            a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
            d = np.array([b[0] - a[0], b[1] - a[1]])
            d /= np.linalg.norm(d)
            nrm = np.array([-d[1], d[0]])
            pts = []
            for j in range(n):
                t = math.tau * j / n
                w, h = .0062, .0040
                pts.append((x + nrm[0] * math.sin(t) * h, math.cos(t) * w, z + nrm[1] * math.sin(t) * h))
            rings.append(m.ring(pts, (METAL, 1), BRASS))
        for a, b in zip(rings[:-1], rings[1:]):
            m.sew(a, b)
        for q, end in ((rings[0], False), (rings[-1], True)):
            c = m.ring([tuple(np.mean([m.v[i] for i in q], 0))], (METAL, 1), BRASS)
            m.sew(q, c) if end else m.sew(c, q)
    return m, flat


def sew_uneven(m, a, b):
    """Between two rings with different numbers of corners."""
    i = j = 0
    na, nb = len(a), len(b)
    while i < na or j < nb:
        if j >= nb or (i < na and (i + 1) / na <= (j + 1) / nb):
            m.f.append((a[i % na], a[(i + 1) % na], b[j % nb]))
            i += 1
        else:
            m.f.append((a[i % na], b[(j + 1) % nb], b[j % nb]))
            j += 1


def inside_at(inn, z):
    """Inside radius at a height."""
    p = sorted((q[1], q[0]) for q in inn)
    return float(np.interp(z, [q[0] for q in p], [q[1] for q in p]))


def drink(kind, place, inn, lo, seen):
    """The drink's own shape: its side if the glass is clear, and its top, which climbs a hair at the wall."""
    m = Mesh()
    z = place["drink"]
    segs = 18 if lo else 40
    at = place.get("at", (0, 0))
    r = place["r"]
    sq = (place["rx"] / r, place["ry"] / r) if "rx" in place else (1, 1)
    c = lambda q, h: circle(q, h, segs, None, at, sq)
    if seen:
        floor = min(q[1] for q in inn)
        pts = [(q[0] - .0005 if q[0] > .002 else 0, q[1] + .0005) for q in reversed(inn) if q[1] < z - .002]
        pts.append((inside_at(inn, z) - .0005, z))
        pts = thin(pts, .0016 if lo else .0009)
        last = None
        for q, h in pts:
            v = (h - floor) / (z - floor)
            ring = m.ring([(0, 0, h)] if q <= 1e-6 else c(q, h), (DRINK, v))
            if last is not None:
                m.sew(last, ring)
            last = ring
        r = pts[-1][0]
    else:
        r = r + .0012
        a = m.ring([(at[0], at[1], z - .008)], (DRINK, .5))
        last = m.ring(c(r, z - .008), (DRINK, .5))
        m.sew(a, last)
        b = m.ring(c(r, z), (DRINK, 1))
        m.sew(last, b)
        last = b
    for q, h, v in ((r - .0004, z + .0009, 1.98), (r - .0024, z + .0002, 1.90), (r * .62, z, 1.60), (r * .30, z, 1.30)) if not lo else ((r - .0024, z, 1.9),):
        ring = m.ring(c(q, h), (DRINK, v))
        m.sew(last, ring)
        last = ring
    m.sew(last, m.ring([(at[0], at[1], z)], (DRINK, 1.0)))
    return m


def silhouette(kind, g):
    """A glass's outline and its drink, as the picker draws them: x across, y down, 0..1."""
    out = [p for p in g["out"] if p != "cuts"]
    pts = thin(out[1:] if out[0][0] == 0 else out, .0012)
    H = max(p[1] for p in out)
    W = 2 * max(p[0] for p in out) + (.034 if kind == "mule_mug" else 0)
    k = 1 / (max(H, W) ** .6 * .245 ** .4)  # small ones look small, but not as small as they are
    dx = -.017 * k if kind == "mule_mug" else 0
    X = lambda x, z: [round(.5 + x * k + dx, 3), round(.5 + (H / 2 - z) * k, 3)]
    right = [X(x, z) for x, z in pts]
    body = right + [[round(1 - x + 2 * dx, 3), y] for x, y in reversed(right)]
    d = g["drink"]
    inn = [(q[0], q[1]) for q in reversed(g["inn"]) if q[1] < d] + [(inside_at(g["inn"], d), d)]
    inn = thin([(max(0, x - .003), z + (.003 if z < d else 0)) for x, z in inn], .0015)
    r = [X(x, z) for x, z in inn if x > 0]
    fill = [] if g.get("metal") else r + [[round(1 - x, 3), y] for x, y in reversed(r)]
    more = []
    if kind == "mule_mug":
        more = [[X(x, z) for x, z in curve([(.0560, .1030), (.0720, .1060), (.0850, .0960), (.0870, .0700), (.0800, .0440), (.0660, .0300), (.0560, .0290)], 3)]]
    return {"body": body, "fill": fill, "lines": more, "clear": not g.get("metal")}


def gd(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, dict):
        return "{" + ", ".join('"%s": %s' % (k, gd(x)) for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)):
        if v and isinstance(v[0], (list, tuple)) and len(v[0]) == 2 and not isinstance(v[0][0], (list, tuple)):
            return "[" + ", ".join("Vector2(%g, %g)" % tuple(p) for p in v) + "]"
        return "[" + ", ".join(gd(x) for x in v) + "]"
    if isinstance(v, str):
        return '"%s"' % v
    return "%g" % v


S.clear_scene()
S.MATS["drink_glass"] = (None, (.85, .95, .92), .05, .28, 0)
S.MATS["drink_sheen"] = (None, (.95, .55, .2), .15, 1, 0)
glass, sheen = S.mat("drink_glass"), S.mat("drink_sheen")
sheen.node_tree.nodes.new("ShaderNodeVertexColor")
mugs = json.load(open(os.path.join(HERE, "mug_places.json")))
places, shapes, made = {}, {}, []
for kind in TIKI:
    p = mugs[kind]
    shapes[kind] = p.pop("outline")
    places[kind] = p
    for lo in (False, True):
        made.append(drink(kind, p, None, lo, False).build(kind + "_drink" + ("_lo" if lo else ""), sheen))
for kind in CLASSIC:
    g = GLASSES[kind]
    out, inn = [p for p in g["out"] if p != "cuts"], g["inn"]
    z = g["drink"]
    floor = inn[-1][1]
    p = {"drink": z, "r": round(inside_at(inn, z), 5), "floor": floor, "r0": round(inside_at(inn, floor + .012), 5),
         "rim": [round(out[-1][1], 5), round((out[-1][0] + inn[0][0]) / 2, 5)], "wall": round(out[-1][0] - inn[0][0], 5)}
    if not g.get("metal"):
        p["clear"] = True
        p["inside"] = [[round(a, 5), b] for b, a in ((q[0], q[1]) for q in thin(list(reversed(inn)), .0004))]
    places[kind] = p
    shapes[kind] = silhouette(kind, g)
    for lo in (False, True):
        tag = "_lo" if lo else ""
        m, flat = vessel(kind, g, lo)
        o = m.build(kind + tag, sheen if g.get("metal") else glass, 60 if g.get("hammer") else 38, flat)
        made += [o, drink(kind, p, inn, lo, not g.get("metal")).build(kind + "_drink" + tag, sheen)]
        print("GLASS", o.name, len(o.data.polygons), "triangles; drink", len(made[-1].data.polygons))
for o in made:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", "classic_glasses.glb"), export_format="GLB", use_selection=True, export_yup=True,
                          export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
names = TIKI + CLASSIC
for o in made:
    k = o.name.replace("_drink", "").replace("_lo", "")
    o.location = (names.index(k) * .24, .4 if o.name.endswith("_lo") else 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "classic_glasses.blend"))
with open(os.path.join(ROOT, "scripts", "glass_kinds.gd"), "w", newline="\n") as f:
    f.write("class_name GlassKinds\nextends RefCounted\n## Made by tools/build_classics.py from the models themselves: do not edit by hand.\n"
            "## Every vessel, in the picker's order; SHAPES: its silhouette (x across, y down, 0..1: body, the drink in it, lines);\n"
            "## PLACES, in the model's own metres: drink = the surface's height, r = its radius (rx, ry when oval, at = its middle),\n"
            "## floor and r0 = the lowest inside, rim = [height, radius] of the lip's middle, wall = the lip's thickness,\n"
            "## inside = [height, radius] up the hollow of a clear glass, cone and crater = the volcano's.\n\n")
    f.write("const TIKI := %s\nconst CLASSIC := %s\n\n" % (gd(TIKI), gd(CLASSIC)))
    f.write("const PLACES := {\n" + "".join('\t"%s": %s,\n' % (k, gd(places[k])) for k in names) + "}\n\n")
    f.write("const SHAPES := {\n" + "".join('\t"%s": %s,\n' % (k, gd(shapes[k])) for k in names) + "}\n")
print("KINDS written")
