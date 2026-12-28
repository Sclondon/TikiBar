# The four totems' carving, drawn with carve.py. Original designs in a general mid-century tiki bar manner.
# Each face is laid out round its own middle: v = 0 at the eyes, half a face about 0.45 wide.
import numpy as np
from carve import Log, smooth01, FAR


def nose(f, top=0.08, foot=-0.30, bridge=0.036, wing=0.13, out=0.13, ball=0.055, hole=0.026):
    """A long bridge that swells to a ball between two flared, curled wings."""
    h = top - foot
    d = f.blob([(0, top), (bridge * 0.9, top - 0.01), (bridge, top - h * 0.45), (bridge * 1.25, foot + h * 0.32),
                (ball * 1.35, foot + h * 0.16), (ball * 1.2, foot + 0.025), (0, foot + 0.004)], mirror=True)
    ramp = np.clip((top - f.v) / h, 0, 1)
    f.up(d, 0.0 + (out - 0.05) * ramp ** 1.3, 0.05, 0.045)
    cu, cv = wing - 0.046, foot + 0.062
    w = f.ell(cu, cv, 0.062, 0.056, -20)
    f.up(w, 0.02, out * 0.62, 0.05)
    f.cut(np.where(w < 0.0, np.abs(f.ell(cu - 0.006, cv - 0.002, 0.030, 0.026, -20)), FAR), 0.008, 0.012)
    f.down(f.ell(cu - 0.022, foot + 0.020, hole, 0.017, 18), 0.0, 5.0)


def brows(f, line, h, rolls=(), lvl=0.02, soft=0.04):
    """The brow, and the ridges that echo it up the forehead: rolls = (how far up, height, width share)."""
    p = np.array(line, float)
    for up, hh, ws in rolls:
        q = p.copy()
        q[:, 1] += up
        q[:, 2] *= ws
        f.up(f.stroke(q), 0.0, hh, soft * ws)
    f.up(f.stroke(p), lvl, h, soft)


def mouth(f, outline, lip, lips_h, deep, soft=0.032):
    """Lips left standing round a deep hollow; gives the distance from the hollow's edge."""
    d = f.blob(outline, mirror=True)
    f.up(d, 0.005, lips_h, soft)
    f.cut(np.where(d < 0, d + lip * 0.42, FAR), 0.008, 0.011, fine=True)
    di = d + lip
    f.down(di, -deep, 8.0)
    f.smoke(di, .03)
    return di


def eye(f, pts, deep, dome, lid=0.02, dome_w=0.06):
    d = f.blob(pts)
    f.over(d, -deep, dome, dome_w)
    f.cut(np.where(d < 0.001, d + lid, FAR), 0.010, 0.020)
    return d


def swags(f, lines, lvl, h, w, splits=()):
    """Thick swags laid over each other from the top down, some split by an upright cut."""
    for ln in lines:
        d = f.stroke(ln)
        f.over(d, lvl, h, w)
        for s in splits:
            f.cut(np.where(d < -0.004, f.u - s[0] - s[1] * (f.v - ln[0][1]), FAR), 0.006, 0.014)


def sides(L, z0, z1):
    """What the sides and back carry where no face reaches: stacked chevrons in a long panel."""
    f = L.frame(0, 1, z0, z1)
    w = np.pi * L.r0
    x = np.abs(f.u - w * .74)
    m = np.maximum(x - w * .18, f.band(z0 + .02, z1 - .02))
    pitch = (z1 - z0) / max(3, round((z1 - z0) / .13))
    t = np.abs(((f.v + x * .8) / pitch) % 1.0 - .5) * pitch
    f.up(m, 0, .022, .02)
    f.cut(np.where(m < -.012, t, FAR), .020, .026, fine=True)


# ------------------------------------------------------------------ A: the snarler, over a sullen small face
def totem_a(**k):
    L = Log(3.2, 0.345, **k)
    L.profile([(0, .40), (.10, .40), (.12, .355), (.26, .345), (.95, .335), (1.05, .325), (1.45, .325), (1.6, .345),
               (2.2, .355), (2.6, .350), (2.78, .36), (3.0, .385), (3.2, .405)])
    sides(L, .30, 2.66)
    # ---- the crown: deep V flutes
    c = L.frame(2.78, 1, -.12, .5)
    for i in range(5):
        z = 0.02 + i * 0.105
        d = c.stroke([(0, z, .034), (.12, z + .085, .036), (.30, z + .21, .038), (.52, z + .34, .036)], smooth=False)
        c.up(d, .0, .038, .030)
    b = c.stroke([(.44, -.12, .03), (.50, .10, .06), (.62, .28, .07), (.66, .43, .06)])
    c.over(b, .02, .055, .05)
    c.cut(np.where((c.u > .66) & (c.v < .34) & (c.v > -.04), c.slots_round(20), FAR), .014, .022)
    # ---- the big face
    f = L.frame(2.33, 1.04, -.98, .5)
    f.down(f.blob([(.045, -.03), (.09, .07), (.25, .14), (.42, .13), (.47, .02), (.40, -.10), (.24, -.135), (.10, -.12)]), -.075, 2.6)
    eye(f, [(.075, -.045), (.15, .035), (.27, .09), (.415, .115), (.40, .02), (.30, -.06), (.17, -.095)], .062, .078)
    f.up(f.stroke([(.10, -.115, .012), (.20, -.145, .018), (.33, -.115, .018), (.43, -.03, .012)]), -.03, .04, .016)
    brows(f, [(0, .015, .026), (.05, .05, .034), (.15, .135, .046), (.30, .20, .052), (.45, .185, .046), (.57, .10, .030),
              (.62, .02, .012)], .085, [(.115, .050, .82), (.215, .042, .74), (.305, .034, .66)])
    f.up(f.blob([(.13, -.17), (.24, -.17), (.42, -.13), (.51, -.22), (.47, -.36), (.32, -.34), (.18, -.31)]), .0, .065, .07)
    f.up(f.stroke([(.50, -.02, .02), (.56, -.18, .035), (.555, -.40, .042), (.50, -.62, .036), (.40, -.78, .02)]), 0, .04, .035)
    out = [(0, -.375), (.11, -.345), (.23, -.305), (.335, -.36), (.375, -.50), (.36, -.66), (.29, -.755), (.18, -.72), (0, -.655)]
    di = mouth(f, out, .058, .085, .10)
    mid = -.515 - .04 * (f.u / .35) ** 2
    f.tooth_row(di, True, mid, .092, .080, -.045, .062, .28, gap=.003)
    f.tooth_row(di, False, mid, .092, .070, -.050, .060, .29, gap=.003, split=True)
    nose(f, .10, -.335, .037, .145, .15)
    f.up(f.blob([(0, -.70), (.12, -.745), (.20, -.79), (.10, -.90), (0, -.94)], mirror=True), .0, .07, .06)  # chin
    f.cut(np.where((f.v < -.74) & (f.v > -.90), f.u, FAR), .006, .012)
    # ---- swags at the throat
    g = L.frame(1.30, 1, -.35, .40)
    swags(g, [[(0, .10, .052), (.14, .15, .056), (.30, .245, .052), (.46, .30, .036), (.60, .30, .014)],
              [(0, -.02, .052), (.15, .035, .058), (.33, .135, .056), (.52, .20, .042), (.70, .21, .016)],
              [(0, -.14, .052), (.16, -.085, .058), (.36, .015, .058), (.58, .09, .046), (.80, .10, .018)]],
          .0, .062, .05, [(.17, .5), (.37, .7), (.55, .8)])
    # ---- the sullen face at the foot
    h = L.frame(.825, .93, -.75, .30)
    h.down(h.blob([(.04, 0), (.10, .09), (.27, .12), (.42, .06), (.42, -.06), (.27, -.11), (.10, -.09)]), -.065, 2.6)
    e = eye(h, [(.075, .01), (.16, .065), (.29, .065), (.40, -.005), (.32, -.065), (.18, -.07)], .055, .07)
    h.over(np.maximum(e, .012 - h.v), -.02, .05, .03)  # heavy lid
    brows(h, [(0, .05, .03), (.09, .095, .04), (.24, .145, .044), (.42, .12, .04), (.56, .0, .024)], .08, [(.10, .045, .8)])
    out = [(0, -.375), (.14, -.355), (.30, -.375), (.42, -.47), (.38, -.565), (.26, -.535), (.13, -.50), (0, -.495)]
    di = mouth(h, out, .036, .07, .05, .03)
    mid = -.435 - .08 * (h.u / .4) ** 2
    h.tooth_row(di, True, mid, .078, .052, -.02, .045, .35, gap=.003)
    h.tooth_row(di, False, mid, .078, .052, -.025, .045, .35, gap=.003, split=True)
    nose(h, .09, -.31, .04, .15, .13)
    h.up(h.stroke([(.17, -.22, .03), (.32, -.23, .055), (.50, -.33, .06), (.56, -.54, .04)]), 0, .055, .055)
    # ---- the foot: a ring of teeth
    b = L.frame(0, 1, 0, .4)
    b.up(b.teeth_round(18, .125, .235), 0, .035, .02)
    b.cut(np.where(b.v < .10, b.slots_round(18, .5), FAR), .010, .016)
    return L


# ------------------------------------------------------------------ B: the shouter below, a grinning little one on its head
def totem_b(**k):
    L = Log(3.05, 0.37, **k)
    L.profile([(0, .425), (.13, .425), (.16, .385), (.30, .385), (.6, .40), (1.5, .395), (1.80, .375), (1.90, .345), (1.98, .325),
               (2.6, .325), (2.68, .345), (2.85, .39), (3.05, .37)], .025)
    sides(L, .34, 1.80)
    sides(L, 1.98, 2.60)
    f = L.frame(1.45, 1, -1.2, .55)
    # round eyes in rings, drilled
    for r, lv, hh in ((.165, -.01, .055), (.118, -.02, .05)):
        f.over(f.ell(.225, .02, r, r * .95), lv, hh, .03)
    f.down(f.ell(.225, .02, .092, .088), -.05, 4)
    f.over(f.ell(.225, .02, .082, .078), -.055, .075, .075)
    f.down(f.ell(.215, .015, .030, .040), -.06, 3)
    f.smoke(f.ell(.215, .015, .034, .044), .01)
    brows(f, [(0, .12, .03), (.07, .15, .036), (.18, .235, .044), (.32, .25, .046), (.45, .17, .040), (.51, .04, .028), (.50, -.08, .012)],
          .08, [(.105, .05, .85), (.195, .04, .7)])
    f.up(f.blob([(.17, -.17), (.32, -.17), (.42, -.16), (.40, -.34), (.30, -.34), (.18, -.31)]), .0, .06, .07)
    # the shout: a tall oval, two rows of blocks and a tongue
    out = [(0, -.335), (.15, -.32), (.30, -.36), (.385, -.52), (.38, -.74), (.29, -.90), (.14, -.95), (0, -.955)]
    di = mouth(f, out, .066, .09, .13, .036)
    f.tooth_row(di, True, -.60, .092, .095, -.05, .065, .30, gap=.003)
    f.tooth_row(di, False, -.72, .092, .070, -.055, .06, .30, gap=.003, split=True)
    t = f.blob([(0, -.60), (.075, -.62), (.125, -.72), (.135, -.88), (.12, -1.02), (.06, -1.085), (0, -1.095)], mirror=True)
    f.over(t, -.03 + .095 * smooth01((-.60 - f.v) / .30), .05, .05)
    f.smoke(t, .01, 0)
    f.cut(np.where((t < -.02) & (f.v < -.68), f.u, FAR), .012, .026)
    nose(f, .10, -.30, .045, .165, .15, .065, .03)
    # cheek scrolls and the folds that fall from them
    f.scroll(.50, -.27, .115, .0, .06, 2.0, -1)
    f.up(f.stroke([(.46, -.42, .03), (.50, -.56, .058), (.50, -.76, .060), (.43, -.96, .046), (.30, -1.06, .022)]), 0, .055, .055)
    f.up(f.stroke([(.60, -.42, .02), (.625, -.60, .034), (.61, -.84, .034), (.52, -1.04, .02)]), 0, .035, .034)
    # ears: spools standing off the sides
    f.over(f.blob([(.60, .20), (.70, .24), (.80, .16), (.80, -.02), (.72, -.13), (.62, -.10), (.60, .04)]), .0, .055, .05)
    f.down(f.ell(.705, .06, .045, .085, 0), -.01, 3)
    f.over(f.ell(.71, .04, .026, .045), .0, .03, .03)
    # ---- the small one: a crescent grin, eyes shut tight with glee
    h = L.frame(2.41, .80, -.66, .36)
    h.down(h.blob([(.05, .0), (.12, .09), (.27, .11), (.41, .05), (.41, -.06), (.25, -.08), (.10, -.07)]), -.06, 2.6)
    for q, hh in ((0, .075), (-.055, .055)):
        h.up(h.stroke([(.08, -.045 + q, .016), (.16, .035 + q, .028), (.26, .055 + q, .030), (.36, .015 + q, .026), (.42, -.07 + q, .012)]),
             -.05, hh, .026)
    brows(h, [(0, .10, .034), (.10, .16, .042), (.26, .21, .046), (.42, .15, .04), (.52, .02, .02)], .08)
    out = [(0, -.42), (.14, -.40), (.30, -.33), (.43, -.21), (.49, -.24), (.44, -.42), (.28, -.565), (.12, -.62), (0, -.63)]
    di = mouth(h, out, .046, .08, .07, .03)
    mid = -.525 + .17 * (h.u / .40) ** 2
    h.tooth_row(di, True, mid, .080, .072, -.03, .055, .41, gap=.003)
    h.tooth_row(di, False, mid, .080, .066, -.035, .055, .41, gap=.003, split=True)
    h.up(h.ell(.34, -.19, .11, .07, 25), 0, .07, .07)
    nose(h, .09, -.33, .042, .155, .15)
    # its topknot: upright leaves round the head
    c = L.frame(2.665, 1, -.03, .40)
    n = 12
    x = c.slots_round(n, .5)
    w = 2 * np.pi * .37 / n / 2
    leaf = np.maximum(x - w * .95 * np.sqrt(np.clip((.365 - c.v) / .26, 0, 1)), c.band(.0, .365))
    c.up(leaf, .0, .045, .035)
    c.cut(np.where(leaf < -.012, x, FAR), .009, .018, fine=True)
    c.up(c.band(-.025, .05), .02, .05, .035)
    # foot: big half rounds
    b = L.frame(0, 1, 0, .4)
    x = b.slots_round(12)
    for r, lv, hh in ((.095, 0, .032), (.060, .02, .03)):
        b.up(np.maximum(np.hypot(x, b.v - .17) - r, .172 - b.v), lv, hh, .02)
    b.cut(np.where(b.v < .13, b.v - .065, FAR), .012, .018)
    return L


# ------------------------------------------------------------------ C: the tall dreamer, eyes half shut, long beard, folded hands
def totem_c(**k):
    L = Log(3.6, 0.30, **k)
    L.profile([(0, .37), (.09, .37), (.12, .32), (.24, .30), (.6, .305), (.95, .30), (1.3, .29), (1.6, .295), (2.0, .315),
               (2.5, .32), (2.72, .30), (2.80, .315), (3.05, .335), (3.35, .30), (3.6, .22)], .025)
    sides(L, .66, 2.66)
    f = L.frame(2.36, 1.08, -1.0, .40)
    f.down(f.blob([(.045, -.02), (.08, .06), (.20, .115), (.34, .08), (.40, -.03), (.33, -.12), (.20, -.15), (.08, -.11)]), -.07, 2.4)
    e = eye(f, [(.070, -.045), (.13, .02), (.22, .045), (.32, .005), (.365, -.065), (.27, -.105), (.15, -.105)], .055, .080, .5)
    lid = np.maximum(e - .004, (-.055 + .02 * np.cos((f.u - .21) * 12)) - f.v)
    f.over(lid, -.012, .05, .04)
    f.cut(np.where(lid < -.004, lid + .022, FAR), .006, .008)
    brows(f, [(0, .06, .024), (.05, .085, .030), (.14, .135, .036), (.26, .145, .038), (.38, .08, .034), (.46, -.03, .024),
              (.49, -.14, .010)], .075, [(.085, .045, .85), (.165, .038, .75), (.24, .03, .65)])
    nose(f, .11, -.43, .034, .125, .165, .05, .024)
    f.up(f.blob([(.12, -.19), (.24, -.18), (.38, -.14), (.42, -.30), (.34, -.50), (.22, -.46), (.13, -.33)]), .0, .05, .08)
    # long cheeks: two folds that run from the nose past the mouth
    f.up(f.stroke([(.13, -.30, .018), (.22, -.36, .034), (.285, -.50, .040), (.27, -.66, .034), (.20, -.76, .014)]), 0, .05, .036)
    f.up(f.stroke([(.40, -.14, .014), (.42, -.30, .034), (.415, -.50, .044), (.385, -.70, .038), (.32, -.84, .016)]), 0, .045, .04)
    # small calm mouth, two lips closed on a line
    f.up(f.blob([(0, -.535), (.045, -.505), (.11, -.525), (.185, -.585), (.10, -.605), (0, -.60)], mirror=True), .0, .07, .03)
    f.up(f.blob([(0, -.605), (.10, -.612), (.175, -.592), (.12, -.665), (.05, -.695), (0, -.698)], mirror=True), .0, .08, .035)
    f.cut(np.where(f.u < .20, f.v + .604 - .015 * np.cos(f.u * 40) * (f.u < .12), FAR), .010, .040)
    # the beard: hanging locks, longest in the middle
    b = L.frame(1.555, 1.06, -.62, .15)
    for j, (u0, z1, top) in enumerate(((.40, -.20, .11), (.315, -.31, .10), (.23, -.41, .08), (.15, -.49, .05),
                                       (.075, -.555, .04), (0, -.60, .03))):
        d = b.stroke([(u0, top, .040), (u0, top * .3 + z1 * .5, .044), (u0 * .86, z1 + .05, .034), (u0 * .70, z1, .008)])
        b.over(d, .004 * j, .055, .042)
        b.cut(np.where(d < -.012, d + .024, FAR), .006, .010, fine=True)
    # hands folded over the belly, below the beard
    h = L.frame(.83, 1, -.45, .4)
    h.over(h.stroke([(.66, .30, .05), (.62, .10, .075), (.50, -.03, .078), (.34, -.055, .07), (.20, -.03, .06)]), .0, .085, .07)
    h.cut(np.where((h.v < .06) & (h.v > -.14), np.abs(h.u - .36) - .012, FAR), .008, .016)
    for i in range(4):
        z = .045 - i * .056
        h.over(h.stroke([(.25, z - .012, .028), (.13, z + .004, .029), (.030 + .010 * i, z - .002, .026)]), .035, .065, .028)
    h.over(h.stroke([(.25, .06, .034), (.16, .115, .032), (.06, .135, .024)]), .03, .065, .03)  # thumb
    # skirt of long leaves, then the foot
    s = L.frame(.12, 1, 0, .75)
    n = 14
    w = np.pi * .30 / n
    for z0, z1, ph, lv in ((.24, .50, .5, 0), (.02, .30, 0, .012)):
        x = s.slots_round(n, .5 + ph)
        lf = np.maximum(x - w * .95 * np.sqrt(np.clip((s.v - z0) / .13, 0, 1)), s.band(z0, z1))
        s.up(lf, lv, .038, .026)
        s.cut(np.where(lf < -.008, x, FAR), .007, .014, fine=True)
    # ---- the tall headdress: an upright leaf at the front, plaited chevrons on the sides
    c = L.frame(2.76, 1, -.05, .90)
    c.up(c.band(-.03, .05), .01, .045, .025)
    c.cut(np.where(np.abs(c.v - .01) < .04, c.slots_round(22), FAR), .010, .022)
    lf = c.blob([(0, .80), (.055, .70), (.135, .50), (.165, .30), (.12, .13), (0, .075)], mirror=True)
    x2 = c.slots_round(10, .5)
    t = np.abs(((c.v - x2 * .9) / .10) % 1.0 - .5) * .10
    c.cut(np.where((lf > .02) & (c.v > .08) & (c.v < .72), t, FAR), .020, .030, fine=True)
    c.cut(np.where((lf > .02) & (c.v > .06) & (c.v < .74), c.slots_round(10), FAR), .014, .026, fine=True)
    c.over(lf, .015, .055, .04)
    c.cut(np.where(lf < -.012, c.u, FAR), .012, .026)
    vein = np.abs(((c.v - c.u * .9) / .085) % 1.0 - .5) * .085
    c.cut(np.where((lf < -.022) & (c.u > .012), vein, FAR), .011, .018, fine=True)
    c.up(c.band(.74, .84), .0, .02, .03)
    b = L.frame(0, 1, 0, .2)
    b.cut(np.where(b.v < .085, b.slots_round(20), FAR), .012, .022)
    return L


# ------------------------------------------------------------------ D: the grinner in a feather fan, hands on his belly
def totem_d(**k):
    L = Log(3.05, 0.35, **k)
    L.profile([(0, .42), (.10, .42), (.13, .36), (.34, .33), (.55, .345), (.85, .37), (1.10, .335), (1.32, .30), (1.42, .315),
               (1.6, .36), (1.95, .385), (2.25, .365), (2.42, .345), (2.52, .36), (2.85, .43), (2.96, .435), (3.05, .40)], .03)
    sides(L, .30, 1.24)
    sides(L, 1.46, 2.40)
    f = L.frame(2.12, 1.05, -.80, .45)
    f.down(f.blob([(.05, -.02), (.10, .08), (.24, .135), (.40, .10), (.45, .0), (.38, -.10), (.24, -.12), (.10, -.10)]), -.07, 2.6)
    # eyes: wide almonds with a deep cut slot for a pupil and doubled lids
    e = eye(f, [(.075, -.03), (.14, .055), (.25, .088), (.36, .06), (.43, -.02), (.32, -.075), (.18, -.08)], .06, .08, .020)
    p = np.where(e < -.024, np.abs(f.u - .245) - .020, FAR)
    f.down(p, -.05, 5)
    f.smoke(p, .008)
    brows(f, [(0, .115, .030), (.06, .13, .034), (.17, .195, .042), (.30, .215, .046), (.43, .15, .042), (.52, .03, .030),
              (.55, -.08, .012)], .075, [(.095, .045, .8)])
    # cheeks pushed up by the grin
    f.up(f.ell(.33, -.215, .15, .095, 22), .0, .085, .09)
    out = [(0, -.41), (.13, -.395), (.27, -.345), (.385, -.255), (.465, -.205), (.485, -.30), (.42, -.50), (.29, -.655),
           (.15, -.72), (0, -.735)]
    di = mouth(f, out, .052, .085, .10)
    mid = -.565 + .20 * (f.u / .43) ** 2
    f.tooth_row(di, True, mid, .094, .090, -.045, .064, .40, gap=.003)
    f.tooth_row(di, False, mid, .094, .080, -.050, .060, .40, gap=.003, split=True)
    nose(f, .12, -.345, .042, .16, .15, .062, .03)
    f.scroll(.70, .02, .115, .0, .055, 1.8, 1)  # ear scrolls
    f.up(f.stroke([(.665, -.13, .03), (.69, -.27, .042), (.64, -.42, .035), (.55, -.55, .014)]), 0, .04, .035)
    # ---- the fan: two rows of feathers
    c = L.frame(2.45, 1, -.08, .65)
    n = 12
    w = np.pi * .35 / n
    for z0, z1, ph, lv in ((.03, .56, 0., -.012), (.03, .35, .5, .018)):
        x = c.slots_round(n, .5 + ph)
        lf = np.maximum(x - w * .95 * np.sqrt(np.clip((z1 - c.v) / .13, 0, 1)), c.band(z0, z1))
        c.over(lf, lv, .045, .03)
        c.cut(np.where(lf < -.012, x, FAR), .009, .018, fine=True)
        q = np.abs(((c.v - x * 1.3) / .075) % 1.0 - .5) * .075
        c.cut(np.where((lf < -.014) & (x > .012), q, FAR), .012, .015, fine=True)
    c.over(c.band(-.03, .055), .015, .045, .028)
    c.up(c.teeth_round(24, -.025, .05), .045, .02, .012)
    # ---- the body: collar of points, hands on a scrolled belly
    b = L.frame(.86, 1, -.75, .62)
    b.over(b.band(.44, .52), .01, .045, .03)
    t = np.abs(((b.th / (2 * np.pi) * 16) % 1.0) - .5) * 2
    b.up(np.maximum((.30 + .14 * t - b.v) * .55, b.v - .435), 0, .04, .022)
    for i in range(3):  # ribs
        b.over(b.stroke([(0, .325 - .075 * i, .034), (.16, .345 - .075 * i, .036), (.34, .30 - .075 * i, .036), (.55, .20 - .08 * i, .02)]), .0, .045, .034)
    b.over(b.ell(0, -.03, .28, .245), .02, .09, .18)
    b.scroll(0, -.03, .175, .085, .035, 2.0, 1, .017, .032)
    b.over(b.stroke([(.58, .40, .07), (.72, .20, .085), (.66, .0, .085), (.50, -.10, .075), (.36, -.09, .062)]), .01, .095, .075)
    for i in range(4):
        b.over(b.stroke([(.38 - .01 * i, -.025 - .050 * i, .026), (.27 - .006 * i, -.005 - .054 * i, .027),
                         (.165 + .014 * i, -.015 - .052 * i, .023)]), .07, .055, .026)
    b.cut(np.where((np.abs(b.v + .09) < .10) & (b.u > .40) & (b.u < .54), np.abs(b.u - .47) - .018, FAR), .010, .020)
    # squat legs with toes on the foot ring
    b.over(b.stroke([(.13, -.31, .07), (.30, -.33, .105), (.37, -.45, .105), (.29, -.58, .095), (.25, -.70, .09)]), .0, .10, .09)
    b.cut(np.where((b.v < -.50) & (b.v > -.62), np.abs(b.v + .56) - .018, FAR), .008, .014)
    g = L.frame(0, 1, 0, .4)
    for i in range(4):
        g.over(g.ell(.115 + .078 * i, .115 - .004 * i, .038, .062), .0, .09 - .008 * i, .045)
    g.up(np.where(g.u > .43, g.teeth_round(18, .13, .235), FAR), 0, .032, .02)
    g.cut(np.where(g.v < .06, g.v - .048, FAR), .010, .016)
    return L


ALL = {"a": totem_a, "b": totem_b, "c": totem_c, "d": totem_d}
