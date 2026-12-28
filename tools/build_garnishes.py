# The garnish pieces that go on drinks: life size, front to -Y, each one mesh with its own name.
#   blender -b --factory-startup --python tools/build_garnishes.py        (after make_food_texture.py)
# Saves tools/garnishes.blend and exports models/garnishes.glb. Materials: "food" (closed skins) and "food_leaf" (single
# skins, both sides drawn), both on textures/food.png; scripts/looks.gd gives them their looks.
import bpy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tiki_shapes as S
import food_shapes as F

S.clear_scene()
# Slices and wedges: the origin is the inner end of their slot, which is open downward and 2.4 mm wide from left to right, so
# the glass's wall must run front to back (along Y) there: at the glass's side, or turn the piece to suit.
PIECES = [
    lambda: F.wheel("lime_wheel", "lime", 0.0255, 0.0055),
    lambda: F.wedge("lime_wedge", "lime"),
    lambda: F.lime_shell("lime_shell"),                      # dome up, its open edge on the drink at z 0
    lambda: F.wheel("lemon_wheel", "lemon", 0.028, 0.0055),
    lambda: F.twist("lemon_twist", "lemon"),                 # hangs from its origin, a quarter of it above
    lambda: F.wheel("orange_wheel", "orange", 0.036, 0.006),
    lambda: F.twist("orange_twist", "orange", wide=0.0105, rad=0.0082, high=0.056),
    lambda: F.wedge("grapefruit_wedge", "grapefruit", angle=42),
    lambda: F.pineapple_wedge("pineapple_wedge"),
    lambda: F.pineapple_leaves("pineapple_leaves"),          # goes in behind the wedge or the rim, 18 mm below its origin
    lambda: F.cherry("cherry"),                              # origin at its foot
    lambda: F.mint_sprig("mint_sprig"),                      # 22 mm of stem below its origin
    lambda: F.orchid("orchid"),                              # lies back on the rim or drink; 20 mm of stem behind
    lambda: F.cinnamon("cinnamon_stick"),                    # 30 mm of it below its origin
    lambda: F.olive("olive"),                                # origin in its middle
    lambda: F.wheel("cucumber_slice", "cucumber", 0.021, 0.004),
    lambda: F.cucumber_ribbon("cucumber_ribbon"),
    lambda: F.coffee_beans("coffee_beans"),                  # lies on the drink
    lambda: F.grated_nutmeg("grated_nutmeg"),                # lies on the drink
]
total = 0
for i, make in enumerate(PIECES):
    o = make()
    o.location = ((i % 7) * 0.12, -(i // 7) * 0.14, 0)      # spread out to look at; the game reads each at its own origin
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    total += n
    print("PIECE %-18s %4d triangles  %s mm" % (o.name, n, " x ".join("%.0f" % (d * 1000) for d in o.dimensions)))
print("TRIANGLES", total)
S.export(os.path.join(HERE, "garnishes.blend"), os.path.join(os.path.dirname(HERE), "models", "garnishes.glb"), join=False, images=False)
