# The ten tiki vessels, pressed in clay with sculpt.py (and, where a face runs round a mug, carved on a sheet with carve.py).
# Original designs in a general mid-century tiki bar manner. Sizes are the models' own: about 1.5 times life. Front = -Y.
# Each gives (clay, glaze, inside): glaze = how the kiln treated it, inside = what the drink needs to know:
#   drink = surface height, r = the vessel's inside radius there (rx, ry when not round), at = its middle, floor = lowest
#   inside, r0 = inside radius near the floor, rim = (height, radius) of the lip's middle, wall = the lip's thickness.
import numpy as np
from carve import Log, FAR as LFAR, smooth01 as s01
from totem_designs import nose, brows, mouth, eye
from sculpt import Clay, rgb, noise3, etch, smooth01, blur1, sheet_at

TAU = 2 * np.pi
K = .1  # a carved sheet is worked ten times over size


def sheet(L):
    """A finished Log as radii in metres, with its pale and smoked places."""
    def full(a):
        return np.concatenate([a[:, ::-1], a], 1)
    D = full(L.D - L.etch)
    D = blur1(blur1(D, .9, 0), .9, 1)
    return (L.prof[:, None] + D) * K, full(L.tint), full(L.dark)


def tone(clay, s, sh, colour, row, col):
    w = s01(sheet_at(blur1(blur1(sh, .7, 0), .7, 1), row, col) * 1.6 - .3)[..., None]
    C = clay.C[s]
    C[..., :3] += (rgb(colour) - C[..., :3]) * w


def from_log(L, lo, hi, colour, rough, pale, dark, cell):
    R, T, S = sheet(L)
    c = Clay(lo, hi, cell, colour, rough)
    s, d, (row, col) = c.round_log(R, L.tall * K)
    c.add((s, d))
    shape = np.broadcast_shapes(row.shape, col.shape)
    row, col = np.broadcast_to(row, shape), np.broadcast_to(col, shape)
    if pale:
        tone(c, s, T, pale, row, col)
    if dark:
        tone(c, s, S, dark, row, col)
    return c


def bore(prof, floor):
    """The inside of a turned vessel: (radius, height) points from the floor up."""
    return [(0, floor)] + list(prof) + [(prof[-1][0], prof[-1][1] + .05), (0, prof[-1][1] + .05)]


def facing(n):
    """A turning whose third way is n (the others lie flat to it)."""
    n = np.array(n, float)
    n /= np.linalg.norm(n)
    a = np.cross([0, 0, 1], n)
    a /= np.linalg.norm(a)
    return np.stack([a, np.cross(n, a), n], 1), n


# ------------------------------------------------------------------ 1: the snarler
def tiki_mug(cell):
    L = Log(2.0, .62, cols=1200, step=.0022)
    L.profile([(0, .575), (.09, .575), (.13, .545), (.5, .60), (1.0, .625), (1.5, .60), (1.72, .60), (1.80, .645), (2.0, .655)], .03)
    c = L.frame(0, 1, 0, 2)
    # the sides: stacked chevrons
    w = np.pi * .62
    x = np.abs(c.u - w * .80)
    m = np.maximum(x - w * .17, c.band(.24, 1.66))
    c.up(m, 0, .030, .03)
    t = np.abs(((c.v + x * .8) / .17) % 1 - .5) * .17
    c.cut(np.where(m < -.03, t, LFAR), .035, .045)
    # crown: a band of flutes under the lip
    b = c.band(1.60, 1.79)
    c.up(b, .0, .035, .03)
    c.cut(np.where(b < 0, c.slots_round(26), LFAR), .028, .05)
    # foot: a ring of teeth
    c.up(c.teeth_round(16, .10, .22), .0, .035, .025)
    f = L.frame(1.10, 1.34, -.86, .42)
    f.down(f.blob([(.045, -.03), (.09, .07), (.25, .14), (.42, .13), (.47, .02), (.40, -.10), (.24, -.135), (.10, -.12)]), -.060, 2.6)
    eye(f, [(.075, -.045), (.15, .035), (.27, .09), (.415, .115), (.40, .02), (.30, -.06), (.17, -.095)], .050, .074)
    white = f.blob([(.085, -.040), (.155, .03), (.27, .08), (.40, .10), (.385, .02), (.295, -.05), (.17, -.082)])
    f.T[...] = np.maximum(f.T, s01(-white / .008))
    pup = f.ell(.255, .005, .045, .050)
    f.down(pup, -.045, 4)
    f.T[...] = np.where(pup < .004, 0, f.T)
    f.smoke(pup, .012)
    brows(f, [(0, .015, .026), (.05, .05, .034), (.15, .135, .046), (.30, .20, .052), (.45, .185, .046), (.57, .10, .030),
              (.62, .02, .012)], .080, [(.115, .050, .82), (.215, .042, .74)])
    f.up(f.blob([(.13, -.17), (.24, -.17), (.42, -.13), (.51, -.22), (.47, -.36), (.32, -.34), (.18, -.31)]), .0, .060, .07)
    out = [(0, -.375), (.11, -.345), (.23, -.305), (.345, -.36), (.395, -.50), (.37, -.65), (.29, -.735), (.18, -.715), (0, -.66)]
    di = mouth(f, out, .058, .085, .075)
    mid = -.515 - .04 * (f.u / .35) ** 2
    f.tooth_row(di, True, mid, .094, .082, -.030, .062, .28, gap=.005)
    f.tooth_row(di, False, mid, .094, .072, -.034, .060, .29, gap=.005, split=True)
    nose(f, .10, -.335, .037, .145, .15)
    clay = from_log(L, (-.088, -.09, -.004), (.088, .088, .206), "1f8f7d", .16, "f0e4c0", "10201c", cell)
    clay.hollow(clay.lathe(bore([(.040, .024), (.048, .032), (.0505, .10), (.0555, .20)], .022)), 0.168, "efe3c4", .16, k=.004)
    return clay, dict(pool="06302f", edge="b98a4e", bare=.75, speck=.12), dict(
        drink=.180, r=.0545, floor=.024, r0=.047, rim=(.2, .0605), wall=.010)


# ------------------------------------------------------------------ 2: the long quiet face
def long_face_mug(cell):
    L = Log(2.36, .52, cols=1100, step=.0024)
    L.profile([(0, .50), (.10, .50), (.16, .47), (.5, .50), (1.3, .50), (1.9, .475), (2.02, .47), (2.10, .535), (2.36, .55)], .03)
    f = L.frame(1.50, 1.62, -.95, .40)
    # deep eye hollows under one straight shelf of brow
    f.down(f.blob([(.05, .03), (.12, .075), (.27, .075), (.36, .03), (.33, -.07), (.20, -.11), (.08, -.08)]), -.050, 2.4)
    e = f.blob([(.085, -.022), (.15, .018), (.24, .022), (.315, -.012), (.25, -.052), (.15, -.056)])
    f.over(e, -.050, .036, .03)
    f.cut(np.where(np.abs(f.u - .2) < .115, np.abs(f.v + .018 - .012 * np.cos((f.u - .2) * 14)), LFAR), .010, .024)
    brows(f, [(0, .085, .036), (.08, .095, .044), (.22, .110, .046), (.36, .085, .040), (.43, .02, .022)], .070, [(.105, .030, .7)])
    # cheeks fall straight; the jaw is square
    f.up(f.blob([(.10, -.16), (.24, -.13), (.37, -.09), (.41, -.30), (.38, -.56), (.24, -.50), (.13, -.36)]), .0, .038, .10)
    # lips: a pursed pair, and the chin
    f.up(f.blob([(0, -.565), (.05, -.545), (.13, -.565), (.205, -.600), (.12, -.618), (0, -.618)], mirror=True), .0, .068, .028)
    f.up(f.blob([(0, -.622), (.12, -.625), (.190, -.608), (.13, -.675), (.05, -.695), (0, -.697)], mirror=True), .0, .074, .032)
    f.cut(np.where(f.u < .2, np.abs(f.v + .620), LFAR), .010, .030)
    f.up(f.blob([(0, -.715), (.14, -.72), (.25, -.76), (.24, -.86), (.12, -.90), (0, -.905)], mirror=True), .0, .070, .06)
    nose(f, .10, -.475, .046, .135, .175, .060, .024)
    c = L.frame(0, 1, 0, 2.36)
    b = c.band(2.075, 2.30)  # a plaited band round the lip
    h = np.pi * .52 / 9
    x = np.abs(((c.u / h) % 1) - .5) * h
    c.cut(np.where(b < -.01, np.abs(((c.v + x * 1.0) / .085) % 1 - .5) * .085, LFAR), .022, .035)
    c.cut(np.abs(c.v - 2.075), .02, .03)
    c.cut(np.abs(c.v - 2.30), .016, .024)
    # the back: three tall tapering grooves each side
    for i in range(3):
        u0 = 1.18 + i * .16
        c.cut(c.stroke([(u0, .28 + i * .06, .006), (u0, 1.1, .022), (u0, 1.86 - i * .08, .006)]), .03, .05)
    c.cut(np.where(c.v < .13, c.slots_round(20), LFAR), .016, .026)
    clay = from_log(L, (-.078, -.082, -.004), (.078, .070, .242), "b9722b", .18, None, None, cell)
    for s in (-1, 1):  # long ears, standing clear of the head, with a plug in each lobe
        clay.add(clay.chain([(s * .046, -.010, .168, .006), (s * .0535, -.006, .164, .0095), (s * .0560, -.006, .140, .0085),
                             (s * .0570, -.008, .112, .0080), (s * .0575, -.010, .092, .0105)], flat=((s * .35, 1, 0), .8)), k=.004)
        clay.cut(clay.chain([(s * .0600, -.0145, .160, .0025), (s * .0625, -.0135, .140, .0032), (s * .0630, -.0155, .115, .0022)]), k=.002)
        clay.add(clay.ell((s * .0610, -.0170, .092), (.0062, .0040, .0062)), "e8d3a0", k=.001)
    clay.hollow(clay.lathe(bore([(.032, .026), (.038, .034), (.0385, .10), (.038, .19), (.0445, .236)], .024)), 0.200, "ecd9ad", .16, k=.004)
    return clay, dict(pool="4a1d0a", edge="efc98a", bare=.8, speck=.25), dict(
        drink=.212, r=.0410, floor=.026, r0=.037, rim=(.236, .049), wall=.010)


# ------------------------------------------------------------------ 3: the barrel
def barrel_mug(cell):
    L = Log(1.74, .56, cols=1200, step=.002)
    swell = lambda a: .505 + .085 * np.sin(np.pi * np.clip(a / 1.74, 0, 1)) ** .8
    L.profile([(a, swell(a)) for a in np.linspace(0, 1.74, 12)], .02)
    c = L.frame(0, 1, 0, 1.74)
    n = 15
    s = c.slots_round(n, .5)
    c.cut(s, .020, .034)
    c.D[...] += .018 * np.sqrt(np.clip(s / (np.pi * .56 / n), 0, 1))  # each stave a little round
    hoops = [(.10, .22), (.42, .54), (1.20, 1.32), (1.52, 1.64)]
    for a, b in hoops:
        c.over(c.band(a, b), .012, .030, .018)
        c.T[...] = np.where((c.v > a) & (c.v < b), 1, c.T)
    clay = from_log(L, (-.068, -.074, -.004), (.068, .068, .180), "9a5a28", .42, "3d4044", None, cell)
    for a, b in hoops:
        zz = (a + b) / 2
        R = swell(zz) * K + .0042
        for th in (.42, .62, 2.5, 4.3):
            clay.add(clay.ell((R * np.sin(th), -R * np.cos(th), zz * K), (.0026, .0026, .0026)), "55585c", k=.0006)
    clay.add(clay.ell((0, -.0590, .087), (.0115, .0060, .0115)), "c08a4c", k=.0006)  # the bung
    clay.cut(clay.ell((0, -.0650, .087), (.0045, .0022, .0045)), "4a2810", k=.001)

    def grain(p, col):
        th = np.arctan2(p[:, 0], -p[:, 1])
        q = np.stack([th * .056, th * 0, p[:, 2] * .10], 1)
        iron = np.any([(p[:, 2] > a * K - .0002) & (p[:, 2] < b * K + .0002) for a, b in hoops], 0)
        g = noise3(q, .0016, 3) * .6 + noise3(q, .0035, 4) * .6
        return np.where(iron, .00010 * noise3(p, .0025, 8), .00042 * g)
    etch(clay, grain)
    clay.hollow(clay.lathe(bore([(.030, .018), (.040, .026), (.0480, .087), (.0425, .166)], .016)), 0.140, "c99a5e", .35, k=.0025)
    return clay, dict(pool="2b1206", edge="d9a566", bare=.6, speck=.10, grain=1), dict(
        drink=.152, r=.0437, floor=.018, r0=.036, rim=(.174, .0465), wall=.007)


# ------------------------------------------------------------------ 4: the bamboo
def bamboo_mug(cell):
    R = .050
    prof = [(0, 0), (R - .003, 0), (R, .004)]
    for z in (.042, .128):
        prof += [(R - .0008, z - .012), (R + .0016, z - .003), (R + .0036, z), (R + .0034, z + .0016), (R + .0005, z + .003),
                 (R + .0024, z + .005), (R + .0002, z + .011), (R - .0012, z + .035)]
    prof += [(R, .200), (R, .206), (0, .206)]
    c = Clay((-.062, -.066, -.004), (.106, .062, .214), cell, "a9b04a", .26)
    c.add(c.lathe(prof))
    # a side shoot grown into a handle
    c.add(c.chain([(.040, .004, .044, .0070), (.064, .002, .042, .0082), (.084, 0, .056, .0086), (.0895, 0, .082, .0084),
                   (.087, 0, .108, .0082), (.070, .002, .126, .0078), (.040, .004, .129, .0066)]), "9aa644", k=.004)
    for q, r, d in (((.0800, 0, .0510), .0108, (.62, 0, .55)), ((.0895, 0, .083), .0104, (0, 0, 1)), ((.0815, 0, .1170), .0102, (-.62, 0, .6))):
        a = np.array(d) / np.linalg.norm(d) * .0011
        c.add(c.blade([(*(np.array(q) - a), r), (*(np.array(q) + a), r)], (0, 1, 0), r * .98, n=1), "7f8c36", k=.0015)

    # two sprays of leaves lying on the front, from the upper node
    def on(th, z, out):
        return ((R + out) * np.sin(th), -(R + out) * np.cos(th), z)
    # angles at stalk, middle and tip; heights at the same
    for j, (th0, th1, th2, za, zb, zc, w) in enumerate((
            (-.10, -.55, -1.00, .128, .112, .080, .0100), (-.06, -.22, -.50, .130, .098, .060, .0110),
            (.02, .16, .20, .130, .095, .052, .0112), (.10, .52, .86, .130, .118, .092, .0098),
            (-.12, -.58, -1.00, .134, .152, .160, .0088), (.10, .42, .78, .134, .154, .172, .0092))):
        mid = [(*on(th0, za, .002), .0012), (*on((th0 + th1) / 2, (za + zb) / 2, .0062), w * .85), (*on(th1, zb, .0068), w),
               (*on((th1 + th2) / 2, (zb + zc) / 2, .0062), w * .62), (*on(th2, zc, .0048), .0008)]
        sd = np.cross(np.array(on(th2, zc, 0)) - np.array(on(th0, za, 0)), (np.sin(th1), -np.cos(th1), 0))
        c.add(c.blade(mid, sd / np.linalg.norm(sd), .0024), "3f7a34" if j % 2 else "4f8a3a", .2, k=.0004)
        c.cut(c.chain([(p[0] * 1.052, p[1] * 1.052, p[2], .0007) for p in mid]), k=.0008)

    def grain(p, col):
        th = np.arctan2(p[:, 0], -p[:, 1])
        q = np.stack([th * .05, th * 0, p[:, 2] * .06], 1)
        return .00018 * noise3(q, .0011, 5) + .00014 * noise3(q, .0026, 6)
    etch(c, grain)
    c.hollow(c.lathe(bore([(.034, .020), (.0405, .028), (.0415, .12), (.0425, .206)], .018)), 0.174, "e9dcae", .2, k=.003)
    c.stain(c.lathe([(.0415, .2015), (.0485, .2015), (.0485, .215), (.0415, .215)]), "dccb8c", .45)  # the paler cut face
    return c, dict(pool="46521a", edge="e6dc92", bare=.55, speck=.06, streak=1), dict(
        drink=.186, r=.0420, floor=.020, r0=.039, rim=(.206, .0465), wall=.007)


# ------------------------------------------------------------------ 5: the coconut (a real one, sawn open)
def coconut(cell):
    c = Clay((-.092, -.096, -.004), (.092, .092, .134), cell, "6b4123", .85)
    c.add(c.ell((0, 0, .076), (.083, .083, .080)))
    s = c.all()
    x, y, z = c.grid(s)
    th = np.arctan2(x, -y)
    top = .1185 + .0013 * np.sin(th * 3 + 1) + .0008 * np.sin(th * 7)
    c.cut((s, np.broadcast_to(top - z, c.D.shape).astype(np.float32)), k=.0012)
    c.cut((s, np.broadcast_to(z - .0012, c.D.shape).astype(np.float32)))
    # its own three eyes: small round pits close together low on one side, one soft and pale, two hard and dark, with the
    # ridges of the shell running to them (one above two, off the middle: two above one read as a skull)
    eyes = []
    for a, h, soft in ((.62, .0530, True), (.50, .0330, False), (.74, .0345, False)):
        lat = np.arcsin((h - .076) / .080)
        out = np.array([np.cos(lat) * np.sin(a), -np.cos(lat) * np.cos(a), np.sin(lat)])
        q = np.array([0, 0, .076]) + out * (.083, .083, .080)
        R, nn = facing(out)
        c.add(c.ell(q - nn * .0012, (.0086, .0086, .0028), R), "7a4d2a", k=.004)
        c.cut(c.ell(q + nn * .0016, (.0056, .0056, .0030), R), "a87c4e" if soft else "4a2a16", .8, k=.0016)
        eyes.append(q)
    mid = np.mean(eyes, 0)
    for t in (.3, 2.4, 4.5):
        p = []
        for k in (.018, .034, .055, .080):
            v = mid - [0, 0, .076] + (np.array([np.cos(.62), np.sin(.62), 0]) * np.cos(t) + np.array([0, 0, 1]) * np.sin(t)) * k
            v = v / np.linalg.norm(v / (.083, .083, .080))
            p.append((*(np.array([0, 0, .076]) + v), .0024 * (1 - k / .10)))
        if max(q[2] for q in p[:3]) < .112:
            c.add(c.chain(p, pad=.003), k=.004)

    def husk(p, col):
        r = np.hypot(p[:, 0], p[:, 1])
        th = np.arctan2(p[:, 0], -p[:, 1]) + .35 * noise3(p, .035, 12)
        lat = np.arctan2(p[:, 2] - .076, r)
        q = np.stack([th * .083 * np.maximum(np.cos(lat), 0) ** .5, lat * .012, r * 0], 1)
        f = np.abs(noise3(q, .0022, 13))
        return .0009 * (1 - f) ** 3 + .0007 * noise3(q, .0042, 14) + .0005 * noise3(p, .006, 15)
    etch(c, husk, where=np.broadcast_to(z < .1165, c.D.shape))
    # loose hairs lying over it
    r = np.random.default_rng(5)
    for i in range(46):
        a, l0 = r.uniform(-np.pi, np.pi), r.uniform(-.75, .25)
        ln, sw = r.uniform(.25, .55), r.uniform(-.22, .22)
        pts = []
        for t in (0, .33, .66, 1):
            la, an = l0 + ln * (t - .5), a + sw * t + r.uniform(-.03, .03)
            q = 1.004 if t in (.33, .66) else .985
            pts.append((.083 * q * np.cos(la) * np.sin(an), -.083 * q * np.cos(la) * np.cos(an), .076 + .080 * q * np.sin(la), .0008))
        if max(p[2] for p in pts) < .115:
            c.add(c.chain(pts, n=4, pad=.003), "a87a48" if i % 3 else "8a5c32", k=.0006)
    # the white flesh, its thin brown skin, and the hollow
    c.stain(c.ell((0, 0, .076), (.0795, .0795, .0765)), "3b1f10", .7)
    c.stain(c.ell((0, 0, .076), (.0780, .0780, .0750)), "f6f0e0", .38)
    c.hollow(c.ell((0, 0, .080), (.0665, .0665, .0655)), .093, "f7f1e2", .38, k=.003)
    return c, dict(pool="2a1409", edge="b98a58", bare=.55, speck=0, dry=1), dict(
        drink=.105, r=.0610, floor=.018, r0=.038, rim=(.1185, .0605), wall=.012)


# ------------------------------------------------------------------ 6: the pineapple
def pineapple_mug(cell):
    c = Clay((-.090, -.090, -.004), (.090, .090, .222), cell, "e0a02c", .2)
    prof = [(0, 0), (.040, 0), (.0435, .003), (.0530, .022), (.0585, .050), (.0590, .080), (.0550, .112), (.0475, .137), (.0440, .148), (0, .148)]
    P = np.array(prof[1:-1])
    s, d = c.lathe(prof)
    x, y, z = c.grid(s)
    th = np.arctan2(x, -y)
    n, pitch = 11, .0142
    u, w = th / TAU * n, (z + .004) / pitch
    a, b = u + w * .5, u - w * .5
    fa, fb = np.abs(a - np.round(a)), np.abs(b - np.round(b))
    e = .5 - np.maximum(fa, fb)  # 0 at a scale's edge, .5 in its middle
    on = smooth01((z - .004) / .008) * smooth01((.146 - z) / .008)
    h = (.0052 * np.sqrt(np.clip(e * 2.6, 0, 1)) - .0036) * on
    d = ((d - h) * .8).astype(np.float32)
    c.add((s, d))
    c.stain((s, (np.broadcast_to(e, d.shape) - .085) * .05), "8a5a1a", .22)  # browner between the scales
    # the prickle at the middle of each scale, turned up
    for i in range(n):
        for j in range(12):  # each row half a scale round from the last
            zq = j * pitch - .004
            if not .010 < zq < .137:
                continue
            t = (i + (j % 2) * .5) / n * TAU
            R = np.interp(zq, P[:, 1], P[:, 0]) + .0012
            q = lambda out, up: ((R + out) * np.sin(t), -(R + out) * np.cos(t), zq + up)
            c.add(c.chain([(*q(-.001, -.004), .0030), (*q(.0012, .0010), .0020), (*q(.0030, .0052), .0006)], n=3), "f0c860", k=.002)
    # the crown: three rows of leaves round the lip
    rng = np.random.default_rng(3)
    for row, (cnt, r0, r1, r2, zt, wd, col) in enumerate(((9, .044, .066, .083, .176, .0110, "3f8a3f"), (9, .0425, .0560, .0660, .203, .0105, "4c9a44"),
                                                          (9, .0410, .0480, .0530, .215, .0095, "3a7f3c"))):
        for i in range(cnt):
            t = (i + (row % 2) * .5 + .25) / cnt * TAU
            zz = zt + rng.uniform(-.005, .004)
            q = lambda r, h: (r * np.sin(t), -r * np.cos(t), h)
            z0 = .138 + row * .004
            pts = [(*q(r0 - .001, z0 - .008), wd * .85), (*q(r0 + .003 + row * .001, z0 + (zz - z0) * .40), wd), (*q(r1, z0 + (zz - z0) * .80), wd * .66),
                   (*q(r2, zz + (0 if row else -.004)), .0009)]
            c.add(c.blade(pts, (np.cos(t), np.sin(t), 0), .0019, cup=.22), col, .24, k=.0015)
            c.cut(c.chain([(p[0] * 1.035, p[1] * 1.035, p[2], .0007) for p in pts[:3]]), k=.001)
    c.add(c.lathe([(.034, .138), (.0445, .138), (.0445, .162), (.0425, .165), (.034, .165)]), "4c9a44", k=.002)
    c.hollow(c.lathe(bore([(.030, .018), (.0420, .034), (.0480, .070), (.0440, .110), (.0372, .140), (.0372, .165)], .016)), 0.136, "f3e2ae", .16, k=.002)
    return c, dict(pool="7a3c0c", edge="ffe9a0", bare=.45, speck=.05), dict(
        drink=.148, r=.0372, floor=.018, r0=.034, rim=(.165, .0400), wall=.006, crown=.215)


# ------------------------------------------------------------------ 7: the puffer fish
def puffer_mug(cell):
    c = Clay((-.104, -.100, -.004), (.104, .108, .170), cell, "ecd9ae", .18)
    M = np.array([0, 0, .078])
    rad = np.array([.0760, .0740, .0660])
    c.add(c.ell(M, rad, pad=.012))
    c.add(c.lathe([(0, .10), (.056, .10), (.0515, .136), (.0500, .150), (0, .150)]), k=.010)  # the neck
    c.add(c.lathe([(0, 0), (.040, 0), (.0415, .003), (.036, .014), (.034, .03), (0, .03)]), k=.006)  # the foot
    # back and flanks dark, belly pale, with a wavy line between
    s = c.all()
    x, y, z = c.grid(s)
    th = np.arctan2(x, -y)
    line = .078 - .008 * np.cos(th) + .0035 * np.sin(th * 9)
    c.stain((s, np.broadcast_to(line - z, c.D.shape)), "2c7f86", .16, .004)
    r = np.random.default_rng(11)
    for i in range(34):
        a, h = r.uniform(-np.pi, np.pi), r.uniform(.092, .142)
        if abs(a) < .75 and h < .125:
            continue
        rr = .0740 * np.sqrt(max(0, 1 - ((h - .078) / .066) ** 2)) if h < .13 else .053
        q = r.uniform(.0030, .0062)
        c.stain(c.ell((rr * np.sin(a), -rr * np.cos(a), h), (q * 1.2, q * 1.2, q)), "12454f", .16, .0008)
    # spines, none on the eyes or mouth, all swept back a little
    g = np.pi * (3 - np.sqrt(5))
    N = 92
    for i in range(N):
        zz = 1 - 2 * (i + .5) / N
        a = i * g
        v = np.array([np.sqrt(1 - zz * zz) * np.sin(a), -np.sqrt(1 - zz * zz) * np.cos(a), zz])
        p = M + v * rad
        if not .030 < p[2] < .128:
            continue
        nn = v / rad
        nn /= np.linalg.norm(nn)
        if v[1] < -.55 and abs(v[0]) < .68 and v[2] > -.32:
            continue
        if abs(v[0]) > .8 and -.35 < v[2] < .30 and v[1] < .45:
            continue  # the side fins' place
        tip = p + (nn + np.array([0, .30, .12])) * .0105
        c.add(c.chain([(*(p - nn * .002), .0042), (*(p + nn * .003), .0026), (*tip, .0006)], n=3), "f7ecce", .18, k=.003)
    # the face
    for sx in (-1, 1):
        e = np.array([sx * .0430, -.0560, .0990])
        R, nn = facing((sx * .58, -.78, .22))
        c.add(c.ell(e - nn * .004, (.0205, .0205, .0120), R), "2c7f86", .16, k=.006)
        c.add(c.ell(e, (.0165, .0165, .0110), R), "f6e6b4", .1, k=.0005)
        c.stain(c.ell(e + nn * .010, (.0118, .0118, .010), R), "d98a24", .1, .0006)
        c.stain(c.ell(e + nn * .011 - np.array([sx * .001, 0, 0]), (.0082, .0082, .010), R), "0d1416", .08, .0005)
        c.stain(c.ell(e + nn * .011 + np.array([sx * -.0045, 0, .0048]), (.0024, .0024, .008), R), "ffffff", .08, .0004)
        for up in (-.70, -.35, 0, .35, .70):  # a fan of a fin
            a0 = np.array([sx * .070, .000, .074])
            tip = a0 + np.array([sx * .030 * np.cos(up), .012, .034 * np.sin(up)])
            c.add(c.blade([(*(a0 - np.array([sx * .006, 0, 0])), .0045), (*((a0 + tip) / 2), .0066), (*tip, .0034)], (0, .25, 1), .0022, n=4), "3f9a9a", .16, k=.002)
    m = np.array([0, -.0760, .0660])
    c.add(c.ell(m + [0, .004, 0], (.0170, .012, .0125)), "ecd9ae", k=.006)
    c.add(c.ell(m + [0, -.0045, .0046], (.0118, .0064, .0046)), "e08a78", .14, k=.0015)
    c.add(c.ell(m + [0, -.0040, -.0046], (.0108, .0062, .0044)), "e08a78", .14, k=.0015)
    c.cut(c.ell(m + [0, -.011, .0002], (.0072, .0085, .0021)), "3a1612", .3, k=.0015)
    for up in (-.8, -.4, 0, .4, .8):  # the tail
        a0 = np.array([0, .072, .082])
        tip = a0 + np.array([0, .031 * np.cos(up * .8), .036 * np.sin(up)])
        c.add(c.blade([(*(a0 - np.array([0, .008, 0])), .0050), (*((a0 + tip) / 2), .0068), (*tip, .0036)], (0, 0, 1), .0024, n=4), "3f9a9a", .16, k=.002)
    c.add(c.lathe([(.044, .146), (.0535, .146), (.0545, .150), (.0530, .154), (.044, .154)]), "2c7f86", .16, k=.002)  # the lip
    c.hollow(c.lathe(bore([(.030, .022), (.052, .044), (.0605, .078), (.0535, .112), (.0450, .134), (.0455, .154)], .020)), 0.126, "f4e8c8", .16, k=.0025)
    return c, dict(pool="0c3a44", edge="f2dcae", bare=.4, speck=.10, keep=1), dict(
        drink=.138, r=.0450, floor=.022, r0=.040, rim=(.154, .0495), wall=.008)


# ------------------------------------------------------------------ 8: the parrot
def parrot_mug(cell):
    c = Clay((-.078, -.096, -.004), (.078, .096, .224), cell, "c8281e", .18)
    c.add(c.lathe([(0, 0), (.054, 0), (.056, .003), (.055, .016), (.050, .020), (0, .020)]), "7a4a26", .4)  # a cut branch to stand on
    c.add(c.ell((0, .004, .078), (.0520, .0530, .0660), pad=.012), k=.004)
    c.add(c.ell((0, -.010, .092), (.0440, .0460, .0420)), k=.014)
    c.add(c.ell((0, -.004, .158), (.0480, .0500, .0420)), k=.018)
    c.add(c.lathe([(0, .16), (.0475, .16), (.0460, .190), (.0470, .205), (0, .205)], at=(0, -.001)), k=.010)

    def scales(p, col):  # breast feathers in rows
        red = (col[:, 0] > .6) & (col[:, 1] < .35)
        th = np.arctan2(p[:, 0], -p[:, 1])
        w = p[:, 2] / .0105
        j = np.floor(w)
        u = th * 26 / TAU + (j % 2) * .5
        f = np.abs(u - np.round(u)) * 2
        edge = w - j - .42 * f ** 2
        return np.where(red & (p[:, 2] > .028), .0007 * smooth01(np.where(edge > 0, 1 - edge * .9, .15 - edge * .3)) - .0005, 0)
    etch(c, scales)
    for sx in (-1, 1):  # face patch, eye
        R, nn = facing((sx * .80, -.58, .05))
        e = np.array([sx * .0385, -.0335, .163])
        c.add(c.ell(e - nn * .003, (.0165, .0190, .0060), R), "f3ead6", .2, k=.001)
        for i in range(4):  # fine lines under the eye
            zz = .154 - i * .0034
            c.cut(c.chain([(sx * .0300, -.0465, zz, .0004), (sx * .0405, -.0355, zz - .0015, .0006), (sx * .0465, -.0235, zz - .001, .0004)], n=5), "8c3a30", k=.0008)
        up = np.array([0, 0, .004])
        c.add(c.ell(e + nn * .0015 + up, (.0068, .0068, .0052), R), "f0c33c", .1, k=.0005)
        c.stain(c.ell(e + nn * .006 + up, (.0042, .0042, .006), R), "0e0c0c", .08, .0005)
        c.stain(c.ell(e + nn * .006 + [sx * -.0018, 0, .0064], (.0014, .0014, .005), R), "ffffff", .08, .0003)
    # the hooked beak
    c.add(c.chain([(0, -.0400, .166, .0170), (0, -.0580, .1665, .0170), (0, -.0720, .157, .0132), (0, -.0790, .142, .0082), (0, -.0785, .127, .0026)],
                  flat=((1, 0, 0), .86)), "efe0bd", .16, k=.002)
    c.add(c.chain([(0, -.0400, .146, .0120), (0, -.0560, .1430, .0110), (0, -.0660, .1370, .0066)]), "2a2320", .16, k=.001)
    c.cut(c.chain([(.0135, -.0540, .1510, .0008), (.0130, -.0610, .1505, .0010), (0, -.0720, .1440, .0010), (-.0130, -.0610, .1505, .0010),
                   (-.0135, -.0540, .1510, .0008)]), "1a1210", k=.001)
    for sx in (-1, 1):
        c.cut(c.ell((sx * .0085, -.0615, .1790), (.0022, .0026, .0020)), "2a1a14", k=.001)

    # wings: three rows of feathers, red to gold to blue, folded back over the flanks
    def flank(a, z, out):
        t = np.clip((z - .02) / .11, 0, 1)
        rx, ry = np.interp(t, [0, .5, 1], [.044, .0535, .047]), np.interp(t, [0, .5, 1], [.046, .0545, .050])
        return np.array([(rx + out) * np.sin(a), .002 - (ry + out) * np.cos(a), z])
    rows = (("2456b8", .078, .014, 7, .0084, .0050, 1.35, 2.55), ("e8b32a", .104, .058, 7, .0092, .0080, 1.25, 2.30), ("d8301f", .126, .088, 6, .0100, .0110, 1.20, 2.00))
    for sx in (-1, 1):
        c.add(c.chain([(sx * .040, .006, .112, .010), (sx * .046, .012, .085, .013), (sx * .042, .020, .050, .011), (sx * .034, .030, .026, .006)]), "a81e18", k=.006)
        c.add(c.chain([(sx * .036, -.004, .124, .012), (sx * .046, .008, .118, .0125), (sx * .042, .026, .110, .0125), (sx * .032, .038, .098, .011),
                       (sx * .030, .040, .070, .012), (sx * .026, .040, .042, .009)]), "c8281e", k=.010)  # shoulders, so no gap shows behind the wings
        for col, za, zb, n, w, out, a0, a1 in rows:
            for i in range(n):
                t = i / (n - 1)
                a = a0 + (a1 - a0) * t
                z1, z2 = za + .004 * np.sin(t * 3), zb + .010 * abs(t - .55) * 2
                p = [flank(a, z1, out - .003), flank(a + .08, z1 * .66 + z2 * .34, out + .0010), flank(a + .17, z1 * .3 + z2 * .7, out + .0010),
                     flank(a + .24, z2, out - .0010)]
                pts = [(sx * q[0], q[1], q[2], ww) for q, ww in zip(p, (w * .7, w, w * .95, w * .28))]
                m = a + .12
                c.add(c.blade(pts, (np.cos(m) * sx, np.sin(m), 0), .0018, n=5), col, .18, k=.0022)
                c.cut(c.chain([(sx * q[0] * 1.042, q[1] * 1.042, q[2], .0006) for q in p[:3]], n=4), k=.0008)
    for dx, col in ((-.013, "2456b8"), (.013, "2456b8"), (0, "c8281e")):  # tail down behind the branch
        c.add(c.blade([(dx * .5, .046, .070, .008), (dx, .062, .044, .0095), (dx * 1.2, .074, .022, .0088), (dx * 1.3, .083, .006, .0030)], (1, 0, 0), .0026), col, .18, k=.003)
    for sx in (-1, 1):  # toes over the branch
        for k in (-1, 0, 1):
            x0 = sx * .021 + k * .0085
            c.add(c.chain([(sx * .021, -.034, .030, .0060), (x0, -.0480, .0245, .0048), (x0 * 1.05, -.0575, .0165, .0040), (x0 * 1.05, -.0590, .0080, .0016)]), "5a5048", .3, k=.0015)
    for i in range(14):  # ruffled feathers round the lip
        t = (i + .5) / 14 * TAU
        q = lambda r, z: (r * np.sin(t), -.001 - r * np.cos(t), z)
        c.add(c.blade([(*q(.0460, .176), .0060), (*q(.0480, .186), .0098), (*q(.0490, .196), .0092), (*q(.0492, .2045), .0040)], (np.cos(t), np.sin(t), 0), .0018, n=5), "d8301f" if i % 2 else "c8281e", k=.0015)
    c.hollow(c.lathe(bore([(.028, .030), (.0400, .046), (.0420, .090), (.0350, .125), (.0385, .160), (.0410, .206)], .028)), 0.178, "f2e4c0", .16, k=.0025)
    return c, dict(pool="4a0d0a", edge="f4c9a0", bare=.35, speck=0, keep=1), dict(
        drink=.190, r=.0400, floor=.030, r0=.036, rim=(.2075, .0445), wall=.007)


# ------------------------------------------------------------------ 9: the conch
def conch_shell(cell):
    c = Clay((-.118, -.088, -.004), (.118, .080, .152), cell, "ecd0a4", .34)
    A = np.array([.96, 0, .20])  # the shell's own axis: the spire up to the right
    A /= np.linalg.norm(A)
    U = np.array([0, -1, 0.])
    V = np.cross(A, U)
    at0 = np.array([-.012, .006, .066])
    g = .52
    for i in range(112):
        t = i / 26
        k = g ** t
        ang = TAU * t + 2.3
        p = at0 + A * (.112 * (1 - k) - .010 * k) + (U * np.cos(ang) + V * np.sin(ang)) * .021 * k
        rr = .0475 * k
        c.add(c.ell(p, (rr * 1.10, rr, rr), pad=.004), k=.0025 * k)
    # the long canal at the other end
    c.add(c.chain([(*at0, .034), (*(at0 - A * .045), .023), (*(at0 - A * .078 + np.array([0, 0, .002])), .012), (*(at0 - A * .099 + np.array([0, 0, .006])), .006)]), k=.016)
    for i in range(26):  # knobs along each whorl's shoulder
        t = i / 8.0
        k = g ** t
        ang = TAU * t + 2.5
        c0 = at0 + A * (.112 * (1 - k) + .012 * k)
        out = U * np.cos(ang) + V * np.sin(ang)
        q = c0 + out * .058 * k
        if q[2] > .098 and q[0] < .035:  # none in the opening
            continue
        c.add(c.chain([(*(c0 + out * .044 * k), .0135 * k), (*q, .0085 * k), (*(q + (out + A * .4) * .013 * k), .0022 * k)], n=4), "f3dfba", k=.007 * k)

    def round_axis(p):
        q = p - at0
        a = q @ A
        rad = q - np.outer(a, A)
        return a, np.arctan2(rad @ V, rad @ U)

    def ridges(p, col):  # growth ridges
        a, th = round_axis(p)
        return .00045 * np.sin(a * 1900 + 2.5 * noise3(p, .03, 3)) + .00035 * np.sin(th * 34 + a * 60) + .0005 * noise3(p, .006, 5)
    etch(c, ridges)
    m = np.abs(c.D) < .006  # brown flames
    a, th = round_axis((np.argwhere(m) * c.cell + c.lo).astype(np.float32))
    f = noise3(np.stack([a, th * .010, th * 0], 1), (.012, .008, .01), 21) + .55 * np.sin(a * 420 + 2 * np.sin(th * 5))
    col = c.C[m]
    col[:, :3] += (rgb("b8743c") - col[:, :3]) * (smooth01((f - .15) / .5) * .62)[:, None]
    c.C[m] = col
    # the mouth, turned up to hold the drink, with a wide rolled lip
    mid = np.array([-.018, -.012])
    c.add(c.lathe([(0, .060), (.034, .060), (.043, .078), (.0485, .096), (.0535, .108), (.0600, .1170), (.0615, .1205), (.0580, .1235), (0, .1235)],
                  at=mid, squash=(1.0, .76)), k=.012)
    lip = []
    for i in range(41):  # higher at the back, by the spire
        t = i / 40 * TAU
        lip.append((mid[0] + .0590 * np.cos(t), mid[1] - .0448 * np.sin(t), .1200 + .0035 * np.cos(t - .8), .0046))
    c.add(c.chain(lip, n=1), "f7e3cf", .16, k=.005)
    # hollow: an oval well, pink inside
    c.hollow(c.lathe([(0, .036), (.026, .040), (.0360, .054), (.0425, .078), (.0465, .104), (.0510, .1180), (.0570, .128), (.0570, .17), (0, .17)],
                  at=mid, squash=(1.0, .74)), .096, "f09a86", .12, k=.004)
    # a lump of coral to stand on
    c.add(c.lathe([(0, 0), (.046, 0), (.049, .004), (.044, .012), (.036, .020), (.030, .034), (0, .034)], at=(-.006, .002), squash=(1.0, .82)), "f1e6d2", .4, k=.004)
    etch(c, lambda p, col: np.where(p[:, 2] < .024, .0012 * noise3(p, .0045, 17) + .0008 * noise3(p, .0022, 18), 0))
    c.cut((c.all(), np.broadcast_to(c.grid(c.all())[2], c.D.shape).astype(np.float32)))
    return c, dict(pool="8a4a2a", edge="fff3dc", bare=.5, speck=.0, keep=1), dict(
        drink=.108, rx=.0472, ry=.0350, r=.0350, at=[-.018, -.012], floor=.042, r0=.022, rim=(.1230, .0590), wall=.012)


# ------------------------------------------------------------------ 10: the volcano bowl, to share
def volcano_bowl(cell):
    L = Log(1.08, 1.0, cols=1800, step=.0022)
    L.profile([(0, .56), (.05, .565), (.10, .50), (.20, .46), (.30, .56), (.42, .76), (.56, .92), (.72, 1.0), (.96, 1.035), (1.08, 1.05)], .03)
    f = L.frame(.70, .60, -.62, .60)
    f.down(f.blob([(.05, -.02), (.10, .08), (.24, .125), (.38, .09), (.43, 0), (.36, -.10), (.22, -.12), (.10, -.09)]), -.05, 2.4)
    eye(f, [(.08, -.03), (.14, .05), (.25, .08), (.35, .055), (.40, -.02), (.30, -.075), (.17, -.075)], .045, .07, .02)
    p = f.ell(.235, 0, .036, .042)
    f.down(p, -.045, 4)
    f.smoke(p, .01)
    brows(f, [(0, .10, .030), (.06, .12, .034), (.17, .18, .042), (.30, .195, .044), (.43, .13, .038), (.52, .02, .022)], .075, [(.095, .045, .8)])
    out = [(0, -.34), (.13, -.325), (.29, -.275), (.41, -.20), (.42, -.31), (.34, -.45), (.17, -.53), (0, -.545)]
    di = mouth(f, out, .044, .075, .06)
    mid = -.44 + .16 * (f.u / .43) ** 2
    f.tooth_row(di, True, mid, .088, .075, -.025, .05, .38, gap=.005)
    f.tooth_row(di, False, mid, .088, .065, -.028, .05, .38, gap=.005, split=True)
    nose(f, .10, -.29, .040, .14, .14, .056, .024)
    c = L.frame(0, 1, 0, 1.08)
    side = np.abs(np.pi / 3 - c.u)  # 0 half way between two faces
    m = np.maximum(side - .30, c.band(.44, .90))
    c.up(m, 0, .028, .03)
    c.cut(np.where(m < -.03, np.abs(((c.v - side * .9) / .115) % 1 - .5) * .115, LFAR), .026, .036)
    c.up(c.band(.94, 1.06), .0, .03, .03)
    c.cut(np.where((c.v > .95) & (c.v < 1.05), c.slots_round(48), LFAR), .018, .024)
    c.cut(np.where(c.v < .10, c.slots_round(24), LFAR), .018, .03)
    R, T, S = sheet(L)
    W = R.shape[1]

    def three(a):  # three faces round: the front third, three times
        t = a[:, W // 2 - W // 6: W // 2 + W // 6]
        return np.concatenate([t, t, t], 1)
    clay = Clay((-.116, -.116, -.004), (.116, .116, .164), cell, "8a4a24", .2)
    s, d, (row, col) = clay.round_log(three(R), 1.08 * K)
    clay.add((s, d))
    shape = np.broadcast_shapes(row.shape, col.shape)
    row, col = np.broadcast_to(row, shape), np.broadcast_to(col, shape)
    tone(clay, s, three(T), "f0dcae", row, col)
    tone(clay, s, three(S), "1c0c06", row, col)
    clay.hollow(clay.lathe(bore([(.045, .044), (.070, .056), (.087, .075), (.0955, .108)], .042)), 0.080, "ead8ae", .16, k=.004)
    # the volcano
    clay.add(clay.lathe([(0, .036), (.044, .036), (.032, .060), (.0270, .085), (.0215, .112), (.0180, .144), (0, .144)]), "5a3a2c", .5, k=.008)

    def crags(p, col):
        r = np.hypot(p[:, 0], p[:, 1])
        th = np.arctan2(p[:, 0], -p[:, 1])
        on = smooth01((.048 - r) / .008) * smooth01((p[:, 2] - .044) / .006)
        return on * (.0016 * np.abs(noise3(np.stack([th * .022, p[:, 2] * .25, r * 0], 1), .006, 7)) + .0008 * noise3(p, .0035, 9))
    etch(clay, crags, .006)
    r = np.random.default_rng(2)
    rr = lambda z: np.interp(z, [.036, .060, .085, .112, .144], [.044, .032, .0270, .0215, .018]) + .0004
    for i in range(7):  # lava run down it
        a = i / 7 * TAU + r.uniform(-.2, .2)
        zb = r.uniform(.096, .118)
        pts = [(rr(z) * np.sin(a + .14 * np.sin(z * 200)), -rr(z) * np.cos(a + .14 * np.sin(z * 200)), z, w)
               for z, w in ((.143, .0052), (.131, .0040), ((zb + .131) / 2, .0036), (zb, .0046))]
        clay.add(clay.chain(pts), "e2481a", .12, k=.0018)
    clay.add(clay.lathe([(.0105, .139), (.0205, .139), (.0210, .1435), (.0190, .147), (.0120, .147)]), "ee5a1e", .12, k=.003)
    clay.cut(clay.lathe([(0, .1305), (.009, .1320), (.0125, .138), (.0135, .162), (0, .162)]), "f29a2c", .15, k=.002)
    return clay, dict(pool="2c0f06", edge="e0a868", bare=.7, speck=.12), dict(
        drink=.092, r=.0920, floor=.046, r0=.066, rim=(.108, .1005), wall=.010, cone=(.147, .0265), crater=(.132, .0125))


ALL = [tiki_mug, long_face_mug, barrel_mug, bamboo_mug, coconut, pineapple_mug, puffer_mug, parrot_mug, conch_shell, volcano_bowl]
