# Tiki Bar (placeholder name)

A small 3D tiki bar where Stewart keeps his favourite cocktails. Each saved cocktail is a drink in its glass on the
bar or the back shelves; tap one for its card. Just for him: one list, no scores, no sharing.

Going to be **a page on the Scareathon site (not a cart)**, embedded in an iframe: waysidestation.com/tiki-bar (live since 2026-12-26).
Godot 4.8, GL Compatibility, phone portrait first, and it fills a full desktop browser page as well.
Public repo github.com/Sclondon/TikiBar; GitHub Pages serves `build/` at sclondon.github.io/TikiBar/build/.

## Using it

- Drag (one finger or the mouse) to look round the bar (on a phone held upright it slides along the bar); pinch or
  the mouse wheel to come closer.
- Tap a drink: the camera glides to it and its card opens (name, glass, stars, ingredients with amounts, method,
  garnish, notes). Tap a star to rate it (tap the same star again to clear).
- Card buttons: pencil = edit, bin = delete (then tick to confirm, cross to keep), cross at the corner = close.
- The coral **+** adds a drink: name, glass (six), liquid colour (ten), stars, ingredient rows (+ adds a row, x drops
  one), method, garnish, notes; tick saves, cross cancels. The + greys out when all 28 places are full.
- Saved to `user://cocktails.json` (in the browser that is IndexedDB, so it stays between visits on that browser;
  checked in a headless Chrome inside an iframe). A first visit starts from six classics: Mai Tai, Zombie,
  Painkiller, Jungle Bird, Navy Grog, Daiquiri.
- Dev panel (light, exposure, lens, glass size, put the classics back): on when run from the editor, with `?dev` in
  the web address, `--dev` on the command line, or five quick taps in the top-left corner.

## Layout

| Path | What |
| --- | --- |
| `main.tscn`, `scripts/main.gd` | The bar scene: loads the models, lights, places drinks, picks taps |
| `scripts/drink_book.gd` | The list: load, save, the six seed recipes, the glass and colour choices |
| `scripts/orbit_cam.gd` | Drag / pinch / wheel camera, glide to a drink, overview that fits the screen's shape |
| `scripts/ui/` | `hud.gd` (screen layout), `drink_card.gd` (card: view and edit), `tiki_button.gd`, `tiki_icon.gd` (drawn symbols), `tiki_style.gd` (colours, fonts) |
| `scripts/dev_panel.gd` | Testing knobs |
| `models/bar.glb`, `models/glasses.glb` | Exported from Blender (editable `tools/bar.blend`, `tools/glasses.blend`) |
| `textures/` | The tiling pictures every bar colour comes from (bamboo, thatch, planks, weave, carved wood, koa, glaze, coconut, rope, tapa) |
| `tools/` | Blender build scripts and checks (Godot ignores this folder) |
| `fonts/` | Kavoon (titles) and Fredoka (text), both SIL OFL, licences beside them |

## Commands

```sh
B="/c/Program Files/Blender Foundation/Blender 4.3/blender.exe"
G="/c/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe"
"$B" -b --factory-startup --python tools/make_textures.py     # paint textures/*.png
"$B" -b --factory-startup --python tools/build_bar.py         # tools/bar.blend + models/bar.glb
"$B" -b --factory-startup --python tools/build_glasses.py     # tools/glasses.blend + models/glasses.glb
"$B" -b tools/bar.blend --python tools/inside_out.py          # every closed piece faces outward?
"$B" -b tools/bar.blend --python tools/look.py -- <out dir> 0,0.3,1.4 9 wall_   # four sides and top
"$G" --headless --path . --import                              # after rebuilding a model
"$G" --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/shots.gd -- --out=tests/shots_1 --tag=phone
"$G" --headless --path . --export-release "Web" build/index.html && node tools/patch_web_gl.js build/index.js
```

`build/` is recorded in git (~37 MB, mostly the engine), because GitHub Pages serves it to the site page `/tiki-bar`.
Always run `tools/patch_web_gl.js` on a new export (GameCommon's fix for the browser memory leak).

## Tests

Layout stage: only `tests/shots.gd` (pictures of the bar, a card, editing, a new drink; reads the saved list, changes
nothing). Owed, to run together once the layout is set:

- Smoke test (`tests/smoke.gd`): loads headless, adds, edits, rates and deletes a drink against a scratch save file,
  checks the JSON round trip (odd characters, empty rows, a damaged file falls back to the classics).
- Touch test in a real window: drag turns, pinch zooms, a tap picks the right drink (front row against shelf behind),
  a tap through the card or the + never picks a drink.
- Full shelves: 28 drinks place without overlap, the + greys out, the 29th is refused.
- Phone sizes: 390x844, a short 720x1170-shaped frame and landscape 844x390, card text and fields fit; long names and
  long ingredient lists scroll.
- Web: typing on a real phone (Godot's virtual keyboard option is on), the save surviving a reload on the phone,
  load time and frame rate on a phone, the page in the site's iframe.
- Every mesh's winding checked in Godot as well as Blender (`inside_out.py` is the Blender check).
- `tests/attract.gd` only if a preview film is ever wanted (a page, not a cart, so probably not).
