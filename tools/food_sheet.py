# The cells of textures/food.png (2048 x 1024): name: (column, row from the top, wide, high) on a 16 x 8 grid of 128 pixels.
GX, GY = 16, 8
CELLS = {
    "lime_face": (0, 0, 2, 2), "lemon_face": (2, 0, 2, 2), "orange_face": (4, 0, 2, 2), "grapefruit_face": (6, 0, 2, 2),
    "cucumber_face": (8, 0, 2, 2), "pine_flesh": (10, 0, 2, 2), "mint_leaf": (12, 0, 2, 2), "orchid_petal": (14, 0, 1, 2),
    "orchid_lip": (15, 0, 1, 1), "lime_shell": (15, 1, 1, 1),
    "lime_long": (0, 2, 2, 2), "lemon_long": (2, 2, 2, 2), "grapefruit_long": (4, 2, 2, 2), "pine_skin": (6, 2, 2, 2),
    "pine_leaf": (8, 2, 1, 2), "cucumber_long": (9, 2, 1, 2),
    "lime_skin": (10, 2, 1, 1), "lemon_skin": (11, 2, 1, 1), "orange_skin": (12, 2, 1, 1), "grapefruit_skin": (13, 2, 1, 1),
    "cucumber_skin": (14, 2, 1, 1), "cinnamon_bark": (15, 2, 1, 1),
    "bean": (10, 3, 1, 1), "nutmeg": (11, 3, 1, 1), "cherry": (12, 3, 1, 1), "olive": (13, 3, 1, 1), "pith": (14, 3, 1, 1), "pimento": (15, 3, 1, 1),
    "stem_green": (0, 4, 1, 1), "stem_brown": (1, 4, 1, 1), "passion_face": (2, 4, 1, 1), "passion_skin": (3, 4, 1, 1),
    "coconut_husk": (4, 4, 1, 1), "coconut_meat": (5, 4, 1, 1), "bowl_wood": (6, 4, 1, 1), "ginger_skin": (7, 4, 1, 1),
    "ginger_cut": (8, 4, 1, 1), "sugar": (9, 4, 1, 1), "ice": (10, 4, 1, 1), "steel": (11, 4, 1, 1), "vanilla": (12, 4, 1, 1),
    "banana": (13, 4, 1, 1), "wax": (14, 4, 1, 1), "flesh_green": (15, 4, 1, 1),
}
# bottles that stand on the bar's working side: a cell each, 128 x 256 (tools/bake_bottles.py fills them)
BOTTLES = ["syrup_simple", "syrup_demerara", "syrup_grenadine", "syrup_orgeat", "juice_lime", "juice_orange", "juice_pineapple", "juice_cranberry",
           "bitters", "bitters_orange"]
for _i, _n in enumerate(BOTTLES):
    CELLS["bottle_" + _n] = (_i, 6, 1, 2)
for _new, _old in (("passion_long", "passion_skin"), ("coconut_skin", "coconut_husk"), ("coconut_face", "coconut_meat")):
    CELLS[_new] = CELLS[_old]
