# Tiki Bar (placeholder name)

A small 3D round tiki bar where Stewart keeps his favourite cocktails. Each saved cocktail is a drink in its glass on
the ring counter; go all the way round it and tap one for its card. Everybody sees the same
drinks; the site's admins change them. No scores.

On the arcade as the cart **Tiki Bar**, and at its own address, https://www.waysidestation.com/tiki-bar (the cart opens
that same page). The drinks are kept by the site's server, which lets its admins change
them and gives everybody else the drinks to look at.
Godot 4.8, GL Compatibility, phone portrait first, and it fills a full desktop browser page as well.
Public repo github.com/Sclondon/TikiBar; GitHub Pages serves `build/` at sclondon.github.io/TikiBar/build/.

## Using it

- Drag (one finger or the mouse) to go round the bar, all the way, no stops; up and down tilts; pinch or the mouse
  wheel to come closer.
- While it loads, a carved totem turns. Tap a drink: the room goes dim and a light falls on it, it floats out leaning toward you and turns slowly
  by itself (a drag turns it by hand), and a wooden menu card slides up under it (beside it on a wide screen) (name, glass, stars, ingredients with amounts, method,
  garnish, notes). Tap a star to rate it (tap the same star again to clear).
- Card buttons: pencil = edit, bin = delete (then tick to confirm, cross to keep), cross at the corner = close.
- The coral **+** adds a drink, on four tabs in any order: its name and ingredients (pick by picture, or type to find; then tap an amount; drag
  a line by its handle), its glass (26) and colour (ten), its ice, garnish and extras (see Dressing), its stars, method and notes. The tick saves; the
  cross leaves, and asks first if anything would be lost. The + greys out when all 56 places are full.
- Everything that changes a drink is for the site's admins: signed out, or anybody else, there is no +, pencil, bin or star to tap.
- A change is saved on the admin's device (in the browser that is IndexedDB) and sent to the site at once, which joins it to what
  others have changed. The desktop build edits a list of its own (`user://cocktails.json`).
  A first visit starts from six classics: Mai Tai, Zombie,
  Painkiller, Jungle Bird, Navy Grog, Daiquiri.
- The round button at the bottom left shows the mood that is on; tap it, or the jukebox, for the next: sunset lagoon, stormy
  night, deep sea. Light, the view outside, the hologram and the music change together. The speaker button turns the music
  off and on. Both choices are remembered on the device (`user://bar_room.cfg`). Sound starts with the first touch.
- Dev panel (light, backlight and mood colours, totems, the spotlight, lens, glass size, put the classics back): on when run from the editor, with `?dev` in
  the web address, `--dev` on the command line, or five quick taps in the top-left corner.

## Dressing

A drink dresses itself from its own words: "crushed ice", "blend", "mint sprig", "umbrella", "salt rim" in the method or
garnish. Nothing is saved for that. In the editor the sparkles mean "by its words"; choosing any ice, garnish or accessory
saves a choice made by hand (`dress` in the drink: `{ice, bits, umbrella}`), which then wins, even when it is nothing.
The words it knows are in `scripts/drink_dress.gd` (`_read_ice`, `_read_bits`), and so is where each piece goes.

## Layout

| Path | What |
| --- | --- |
| `main.tscn`, `scripts/main.gd` | The bar scene: loads the models, lights, places drinks, picks taps |
| `scripts/drink_book.gd` | The list: load, save, the six seed recipes, the glass and colour choices |
| `scripts/later.gd` | What the web build fetches just after opening: music, the other moods' views |
| `scripts/account_link.gd` | Messages with the site's page: fetches the drinks and whether this is an admin, sends their changes |
| `scripts/bar_room.gd` | The round room: stands totems, palms, jukebox and bottles on the model's marked places; lights |
| `scripts/looks.gd` | Shared look for each material name; melts many models into one draw a material |
| `scripts/outside_view.gd`, `scenes/outside/` | The slot for what is outside the portholes, and the scenes for it |
| `moods/`, `scripts/room_mood.gd`, `scripts/moods.gd` | One file a mood; what a mood holds; changing from one to the next |
| `scripts/hologram.gd`, `scripts/bar_sound.gd` | What stands over the jukebox; its music (`sounds/`) |
| `scripts/outside_scene.gd`, `scripts/outside/` | What the views outside share; each view |
| `shaders/` | The hologram look; everything solid outside the portholes; the totems and the jukebox body |
| `web/shell.html` | The page the web build opens in, with the turning totem while it loads (`tools/make_loading_sheet.sh`, `tests/loading.cjs`) |
| `scripts/orbit_cam.gd` | Goes round the bar, pinch / wheel, glides to a drink, overview that fits the screen's shape |
| `scripts/ui/` | `hud.gd` (screen layout), `drink_card.gd` (what is on the card), `drink_editor.gd` (making and changing a drink), `tiki_button.gd`, `tiki_icon.gd` (drawn symbols), `tiki_style.gd` (colours, fonts) |
| `scripts/drink_light.gd`, `scripts/menu_card.gd` | An open drink's light in the dimmed room; the recipe's card, how it moves and how touches reach it |
| `scripts/dev_panel.gd` | Testing knobs |
| `scripts/ingredient_match.gd`, `ui/ingredient_icon.gd` | The small picture beside each ingredient: finds it from the user's own words (a word list, never changes them) in `textures/ingredients.png`; `ingredient_cells.gd` is written by the render script |
| `models/` | From Blender, each with a `tools/<name>.blend`: `tiki_room` (shell, counter, back bar), `canopy` (thatch), `barware` (the working side and tools), `decor` (seating, palms, stools, lanterns, floats, mats), `bottles`, `garnish_bar` (fruit, syrups and juices on the working side); `totem_a..d`, `jukebox_carved`; `outside_sea`, `outside_reef`, `windows` (glass and daylight), `fish_a/b`, `holo_*`. Retired: `bar`, `round_bar`, `totem`, `palm`, `jukebox`, `blockout` |
| `textures/` | The tiling pictures every bar colour comes from (bamboo, thatch, planks, weave, carved wood, koa, glaze, coconut, rope, tapa) |
| `tools/` | Blender build scripts and checks (Godot ignores this folder) |
| `scripts/drink_models.gd`, `scripts/drink_shelf.gd` | The pieces of a drink and what they are made of; the counter's drinks melted into a few draws a quarter |
| `scripts/drink_dress.gd` | Ice, garnishes and accessories: read from the words or chosen, and set in the glass |
| `scripts/glass_kinds.gd`, `scripts/dress_shapes.gd` | Written by the build scripts: every glass's places and symbol, every garnish's symbol |
| `scripts/ui/drink_icon.gd`, `scripts/ui/symbol_strip.gd` | Those symbols drawn; a grid of them |
| `shaders/drink_glass`, `shaders/drink_sheen` | Clear glass; and the drink, ice, slush, metal and paper (they read a painted picture of the room, `textures/drink_shine.png`, instead of adding up the lamps) |
| `models/tiki_mugs`, `classic_glasses`, `dressing`, `garnishes` | The ten sculpted vessels, the sixteen glasses with every drink's liquid, the ice and accessories, the fruit. `<name>_lo` is the bar's light version. `glasses` is retired |
| `fonts/` | Kavoon (titles) and Fredoka (text), both SIL OFL, licences beside them |

## Commands

```sh
B="/c/Program Files/Blender Foundation/Blender 4.3/blender.exe"
G="/c/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe"
"$B" -b --factory-startup --python tools/make_textures.py     # paint textures/*.png
"$B" -b --factory-startup --python tools/make_round_textures.py   # brass and the dusk sea
"$B" -b --factory-startup --python tools/make_food_texture.py     # fruit, leaves and spices (textures/food.png)
"$B" -b --factory-startup --python tools/bake_bottles.py          # every bottle's picture, rendered from real glass models (GPU, 10 min); then build_bottles.py
"$B" -b --factory-startup --python tools/build_garnishes.py       # the pieces that go on drinks; build_garnish_bar.py: the tray, the board, the back bar
"$B" -b --factory-startup --python tools/render_ingredients.py    # the cards' ingredient pictures, one sheet (GPU, 5 min)
"$B" -b --factory-startup --python tools/make_room_textures.py    # leaves, wicker, cushion cloth, glow, the sheet of small pictures
"$B" -b --factory-startup --python tools/build_tiki_room.py       # the same for build_canopy, build_barware, build_decor,
                                   # build_bar_glow (the backlit counter), build_bottles, build_jukebox. Sizes they share: tools/room_shapes.py
"$B" -b tools/decor.blend --python tools/look_parts.py -- <full path to an out dir>   # every model of a library from four sides and above
"$B" -b --factory-startup --python tools/build_mugs.py -- make tiki_mug <full path for a picture>   # one sculpted vessel (tools/mug_designs.py), about 1 min; all ten, then:
"$B" -b --factory-startup --python tools/build_mugs.py -- join    # models/tiki_mugs.glb, its two pictures, tools/mug_places.json
"$B" -b --factory-startup --python tools/build_classics.py        # the classics, every liquid, scripts/glass_kinds.gd (run after join)
"$B" -b --factory-startup --python tools/build_menu_card.py      # the recipe card's board, poles and lashings
"$B" -b --factory-startup --python tools/build_dressing.py        # ice, umbrellas, straws..., light garnishes, scripts/dress_shapes.gd
"$B" -b tools/tiki_room.blend --python tools/inside_out.py          # every closed piece faces outward?
"$B" -b tools/tiki_room.blend --python tools/look.py -- <out dir> 0,0,2.2 8.5 wall,ceiling,porthole,rail   # four sides and top
"$B" -b --factory-startup --python tools/make_outside_textures.py # skies, sea, coral colours, rain
"$B" -b --factory-startup --python tools/build_outside.py         # everything outside the portholes; then tools/make_fish.gd
"$B" -b --factory-startup --python tools/build_holograms.py       # look: "$B" -b tools/holo_jelly.blend --python tools/look_holograms.py -- <out dir> jelly
node tools/make_music.js                                          # the three loops, with their numbers; plays nothing aloud
"$G" --headless --path . --import                              # after rebuilding a model
"$G" --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/shots.gd -- --out=tests/shots_1 --tag=phone
"$G" --headless --path . --audio-driver Dummy -s res://tests/save.gd   # the list's saving, on scratch files
sh tools/export_web.sh                                         # the whole web build: export, second file, patches
node tests/load_time.cjs build chrome 3 [mbps=20] [use]        # where the wait goes (also webkit)
node tests/same_picture.cjs <old build> build <out folder>     # do both draw the very same?
```

`build/` is recorded in git (~47 MB, mostly the engine), because GitHub Pages serves it to the site page `/tiki-bar`.
Always export with `tools/export_web.sh`: without its patches the page leaks memory and the first load takes about 25 s longer.

## Tests

- `tests/backlight.gd`: stills of the backlit counter close up, a clear, a dark and two mug drinks, in every mood.
- `tests/costs.gd`: what each thing in the opening view costs.
- `tests/save.gd`: 65 checks of saving and joining lists (starters, both sides edited, deletions, failed load, the first
  version's files, two accounts on one browser, visitors who may only look, damage, unknown glasses and fields) and of reading a drink's words. Run it after any change to `drink_book.gd` or `account_link.gd`.
- `tests/ingredients.gd`: about 430 ingredient names and the picture each must get. Run it after any change to `ingredient_match.gd`.
- `tests/cards.gd`: stills of the starters' cards and an awkward made-up drink (scratch list).
- `tests/totem_glow.gd`: the totems glowing beside plain, close and across the room, in each mood (scratch list).
- `tests/views.gd`: the room from round the bar, above, behind the counter and at a booth, with costs (scratch list).
- `tests/moods.gd`: stills and costs of every mood (scratch list). `tests/mood_cycle.gd`: round all the moods five times, one
  of them hurried, with the music on: nothing the game holds may grow.
- `tests/opening.gd`: opens and closes drinks from all round the ring and measures at every frame that card and drink never overlap (also `--slow`);
  every glass at rest; stills of the steps. `tests/menu.gd`: everything on the card by touch. Run both at 390x844, 844x390 and 1600x900.
- `tests/new_drink.gd`: a whole drink made by touch, its ingredients changed and undone, every drink saved unchanged the same to the letter; costs.
  `tests/editor_shots.gd`: stills of the editor's pages.
- `tests/focus.gd`: an open drink in every mood, its light and its turning, and that closing puts the light back (scratch list).
- `tests/taps.gd`: taps in a real window (every drink of a full counter, odd finger numbers, mouse, wobble, drags, pinch).
  Run it at 390x844, 844x390 and 1600x900 after any change to the input or picking code.
- `tests/shots.gd`: pictures (reads the saved list, changes nothing). `tests/attract.gd`: the arcade's preview film.

- `tests/glasses.gd`: line-ups, cards, dressed drinks, the editor and the cost of a full counter, on a scratch list; `--do=fit`
  checks that nothing in a clear glass comes through it.

Owed, to run together once the layout is set:

- Round bar: a fast fling and a slow drag go round both ways past the start; the camera never meets the wall, a palm or
  the thatch at any tilt or zoom; pinch at both ends; a drink on the far side cannot be picked by accident; turning a
  drink, then tapping another, rating it or closing the card; swapping the outside scene while running.
- Round bar in the browser: a web export, its size, first-frame freeze and frame rate on a phone (costs in CLAUDE.md; the shadow light is the first thing to drop if it is slow).
- Full counter: 56 drinks place without overlap, the + greys out, the 57th is refused.
- Phone sizes: 390x844, a short 720x1170-shaped frame and landscape 844x390, card text and fields fit; long names and
  long ingredient lists scroll.
- Web: typing on a real phone (Godot's virtual keyboard option is on), the save surviving a reload on the phone,
  load time and frame rate on a phone, the page in the site's iframe.
- Every mesh's winding checked in Godot as well as Blender (`inside_out.py` is the Blender check).
