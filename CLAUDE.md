# Tiki Bar: notes for Claude

Read `README.md` first (controls, layout, commands, tests owed). Placeholder name.

## The user's calls (2026-12-26, through the orchestrator)

- A small 3D tiki bar in Godot, like their other games, phone first; the list of cocktails is **just for them**.
- It will be **a page on the Scareathon site (not a cart)**, embedded in an iframe, so the web export must work and it
  must read well in a full desktop browser page as well as phone portrait. The orchestrator makes the site page; this
  project does not touch the site repo.
- Published 2026-12-26 on their "Push": public repo Sclondon/TikiBar (Pages serves `build/`), site page `/tiki-bar`. Bump `?v=` in the site's `src/pages/TikiBar/page.tsx` with each game push.
- Stage: layout. They are still shaping it, so no test suites yet (the owed list is in the README).

## The round bar (2026-12-26, branch `round-bar`, layout stage)

The user's words (through the orchestrator): "We'll need bottles for all the different types of alcohol to put on the
shelves, we need port hole windows that we can put different scenes in the window, and a hologram jukebox projector to
display different animated models that match the mood of the lighting, music, and outside scene. Then we need to be able
to click on cocktails to view the models and ingredients list. we should also make concept art for this. The totems need
proper high quality models as well as better thatching, indoor palms and other decorative elements. Rather than a
straight bar, it should be a circular bar you can go all the way around."

Claude's picks for it (change freely):
- Drinks stand only on the ring counter (28 places at r 1.5; the old shelves now hold bottles). They keep the list's
  order: the first six across the front, left to right, then on round to the right.
- The hologram jukebox crowns the bottle tower in the middle, so the hologram shows from every side and fills the tall
  phone screen. Four totems stand between the bottle bays, faces outward, and carry the canopy.
- The room is 15 m across so the camera never meets the wall. **Keep r 2.2 to 6.1 clear up to 4.4 m high**: the
  camera goes there. Tall things go at the wall (r 6.2+), at the tower, or overhead.
- The camera always looks inward at a point on the drinks' ring (`orbit_cam.gd`); yaw has no ends.
- With a card open, the chosen drink floats out over the counter's edge above (phone) or beside (wide) the card, the
  lamps drop back, and a drag turns it instead of the bar. It is the bar's own model, not a second view in the card:
  no extra viewport to draw.
- 28 bottle kinds (the asked-for ones, plus a second dasher bottle); 72 bottles on three shelves, opaque and painted
  (liquid, clear glass above it, label, cap in one picture), not see-through: 72 clear bottles would not sort and
  would cost a phone too much.
- Eight portholes, real holes in the wall. The outside is dusk over the sea for now, only to have something there.

How it is put together:
- `scripts/bar_room.gd` builds the room from `models/round_bar.glb` and stands separate models on its marked places
  (empties): `place_totem_0..3`, `place_palm_0..7`, `place_jukebox`, `place_hang_0..7` (canopy edge),
  `place_ceiling_0..7`, `drink_00..27`, `lamp_0..3`, `porthole_0..7`. `room.places("place_hang_")` gives them, turned
  to face outward (wall ones face the bar). `room.hologram` is where a hologram stands (0.8 m tall, 0.9 m wide).
- **Swapping a stand-in**: replace `models/totem.glb`, `models/palm.glb` or `models/jukebox.glb` (keep the foot at the
  origin and the front to Blender -Y; sizes in each build script's header). Copies are melted into one draw a material.
- **Outside scene**: `room.outside.scene = <PackedScene>` swaps it (`scripts/outside_view.gd`; examples in
  `scenes/outside/`).
- New models carry material names only; `scripts/looks.gd` gives each name its shared look, so a picture loads once. A
  name it does not know keeps the model's own material. (So the .glb looks plain in the editor's own preview.)
- Only the drinks and the carved wood of the counter cast shadows, from one light over the tower. If the shelves or
  thatch cast too, the drinks stand in the shadow of the top shelf.
- New bottle kind: add a row at the end of `tools/bottle_kinds.py`, then run `make_bottle_atlas.py` and
  `build_bottles.py`.
- Retired, kept in place, left out of the web export: `models/bar.glb`, `bar_*.png` and `tools/build_bar.py`.
- Stand-ins: totems (the first bar's), thatch (better shape, old picture), palm pots with no palms, jukebox and its
  beam, the outside scene, plain walls. Moods, music and holograms are not started.

## Claude's picks (not the user's: change freely if they say so)

- Seeding a first visit with six classics (Mai Tai, Zombie, Painkiller, Jungle Bird, Navy Grog, Daiquiri), specs
  from the usual published versions, ratings and notes left empty for the user.
- Which glass each seed sits in, the six glass kinds, the ten liquid colours, the 28 places, glasses at about 2x life size (models 1.5x, `glass_scale` 1.3) so they read on a phone.
- Woven walls, plank floor, bamboo front, koa tops, tapa cloth, warm lamp light with a faint teal fill.
- Fonts Kavoon (names) and Fredoka (text), both OFL.
- Data format (`user://cocktails.json`): `{version: 1, drinks: [{id, name, glass, colour "#rrggbb",
  ingredients [{amount, item}], method, garnish, notes, rating 0-5}]}`. Amounts are free text ("3/4 oz", "6 drops").

## UI concept (made before building, as the user asks for game UI)

A cream menu card in a lashed bamboo frame (drawn in code, `drink_card.gd`), round carved-coaster buttons (koa disc,
bamboo-gold rim, cream symbol; `tiki_button.gd`), one hibiscus-coral button for add and for confirming. Symbols
instead of words everywhere: section marks are a jigger (ingredients), a shaker (method), a lime wheel (garnish) and
a note (notes); buttons are pencil, bin, tick, cross, plus; glasses are picked by their silhouettes. The only words on
screen are the drinks' own text and two field hints ("Name", "1 oz"). Palette in `tiki_style.gd`: teak, koa, bamboo
gold, cream paper, ink brown, hibiscus coral, lagoon teal (amounts), star amber. Phone: the card is a bottom sheet
(60% of the height) and the camera puts the drink above it; wide screens: the card sits on the right and the drink
on the left.

## How it is built (follow this)

- Models are Blender scripts (`tools/build_*.py`, shared `tools/tiki_shapes.py`), saved as
  editable .blend with every part separate, then joined one mesh per material for the .glb (about 14 draws for the
  round room). UVs are laid in the scripts (round and along poles, flat per face elsewhere).
- All colour is in the tiling pictures in `textures/` (painted by `tools/make_textures.py`); no custom shaders at all.
  Godot draws everything with StandardMaterial3D: the imported ones, one shared glass material, one liquid material
  per colour, one unshaded material for the lantern glass.
- After any model change: `inside_out.py` and `look.py` from
  four sides and the top.
- Bamboo poles get a node bulge every 0.35 m and the picture's node ring is laid on each bulge.
- The bar's front faces Blender -Y, which is Godot +Z (toward the camera).
- Web: `textures/vram_compression/import_etc2_astc` is on (export refuses without it); patch `index.js` with
  `tools/patch_web_gl.js` after every export. Saving checked in headless Chrome inside an iframe: the file lands in
  IndexedDB (`/userfs/godot/app_userdata/Tiki Bar/cocktails.json`).

## Gotchas met here

- Godot 4.8 treats "variable type inferred from a Variant" as an error in this project's defaults: type the result of
  `Callable.call()` (`var body: PackedVector2Array = P.call(...)`).
- A prism's side faces must run against its front cap's edge order, or the inside-out check finds a third of them
  reversed (fixed in `tiki_shapes.prism`).
- `tests/shots.gd` reads the real save file (the user's list on this PC), so it must never write.

## State (2026-12-26)

First pass done: the bar, six classics, card view/edit/add/delete/rate, dev panel, web export checked in a browser.
Not yet: the owed tests (README), a real phone. The site page is live (site PR #331).
The straight bar is what is live. The round bar is on branch `round-bar` (worktree `TikiBar-round`), not merged or pushed.
